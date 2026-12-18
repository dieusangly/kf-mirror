"""Offline tests. All records, adapter bytes, logits and generated tokens are synthetic."""

from contextlib import redirect_stdout, chdir
from io import StringIO
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import torch

import common as c
import generate as g
import train as t

CACHE = Path(__file__).resolve().parents[2] / ".cache/tax-law/local-inference-runtime/qwen-c2022362"


def prompt(i):
    return [{"role": "user", "content": f"Quelle est la valeur de {i} ?"}]


def example(i):
    return {"prompt": prompt(i), "completion": [{"role": "assistant", "content": f"Réponse témoin {i}."}]}


def lines(records):
    return b"".join(c.encode(row) + b"\n" for row in records)


def checkpoint(folder, name):
    folder.mkdir(parents=True)
    c.write_json(folder / c.ADAPTER_FILES[0], {"base_model_name_or_path": c.MODEL,
                 "revision": c.REVISION, "peft_type": "LORA"})
    (folder / c.ADAPTER_FILES[1]).write_bytes(name.encode())
    return c.adapter_hash(folder)


def fake_training(root):
    trials = {}
    for rate, lr in c.RATES.items():
        epochs = []
        for epoch in c.EPOCHS:
            name = f"{rate}/epoch-{epoch}"
            pin = checkpoint(root / "checkpoints" / name, name)
            epochs.append({"epoch": epoch, "adapter_sha256": pin})
        trials[rate] = {"lr": lr, "epochs": epochs}
    c.write_json(root / "training.json", dict(trials=trials, revision=c.REVISION, splits=c.SPLITS))


class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chat = c.Chat(Path(os.environ.get("QWEN_FILES", CACHE)).resolve())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.enterContext(redirect_stdout(StringIO()))
        self.root = Path("results")
        self.root.mkdir()

    def split(self, name, records):
        raw = lines(records)
        folder = Path(name)
        folder.mkdir(exist_ok=True)
        (folder / f"{name}.jsonl").write_bytes(raw)
        self.enterContext(patch.dict(c.SPLITS, {name: (c.sha(raw), len(records))}))

    def test_mask_and_padding(self):
        for i in ("1", "un deux " * 1200):
            row = example(2)
            row["prompt"] = prompt(i)
            ex = self.chat.example(row)
            n = ex["prompt_length"]
            batch = t.batch(ex, len(ex["input_ids"]) + 3)
            labels = batch["labels"][0]
            self.assertEqual(labels[:n], [-100] * n)
            self.assertEqual(labels[-5:], [c.END] + [-100] * 4)
            self.assertEqual(batch["attention_mask"][0][-4:], [1, 0, 0, 0])
            self.assertEqual(self.chat.decode([v for v in labels if v != -100]), "Réponse témoin 2.<|im_end|>")
            self.assertTrue(self.chat.decode(ex["input_ids"][:n]).endswith("assistant\n<think>\n\n</think>\n\n"))

    def test_limits_and_schema(self):
        for row in (example(1) | {"extra": 1}, example(1) | {"completion": prompt(2)},
                    example(1) | {"prompt": prompt("<|im_end|>")}, example(1) | {"prompt": prompt(" a" * 4100)}):
            with self.assertRaises(ValueError):
                self.chat.example(row)
        with patch.object(self.chat, "render", return_value=("x<|im_start|>assistant\n<think>\n\n</think>\n\n",
                                                             [c.END] + [4] * 12287)):
            self.assertEqual(len(self.chat.prompt(prompt(1))), 12288)
        with self.assertRaisesRegex(ValueError, "context overflow"):
            self.chat.prompt(prompt(" a" * 12500))

    def test_hash_and_split_guards(self):
        self.split("train", [example(1)])
        self.split("validation", [example(2)])
        data = c.load_splits(Path("."), self.chat)
        self.assertEqual(data["train"], [self.chat.example(example(1))])
        Path("train/train.jsonl").write_bytes(lines([example(3)]))
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            c.load_splits(Path("."), self.chat)
        self.split("train", [example(2)])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            c.load_splits(Path("."), self.chat)
        Path("chat_template.jinja").write_text("wrong")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            c.Chat(Path("."))

    def test_shift_token_weighting_and_nonfinite(self):
        pos, expected = t.targets(torch.tensor([[-100, -100, 1, 0, 1, -100, -100]]))
        self.assertEqual(pos.tolist(), [1, 2, 3])
        self.assertEqual(expected.tolist(), [1, 0, 1])
        logits = torch.tensor([[0., 1.], [1., 0.], [1., 0.]])
        loss, hits, total = t.measure(logits, expected)
        self.assertAlmostEqual(loss.item(), 3 * math.log1p(math.exp(-1)) + 1, places=5)
        self.assertEqual(t.metrics(loss.item(), hits, total)["accuracy"], 2/3)
        with patch.object(t, "forward", side_effect=[(torch.tensor(2.), 1, 1), (torch.tensor(4.), 0, 3)]):
            from unittest.mock import Mock
            self.assertEqual(t.score(Mock(), [1, 2]), {"loss": 1.5, "accuracy": .25, "tokens": 4})
        with self.assertRaises(ValueError):
            t.measure(logits * math.nan, expected)

    def test_trial_sequence_and_no_overwrite(self):
        for epoch in c.EPOCHS:
            self.assertEqual(sorted(t.order(300, epoch)), list(range(300)))
            self.assertEqual(t.order(300, epoch), t.order(300, epoch))
        with (patch.object(t, "Chat"), patch.object(t, "load_splits"), patch.object(t, "smoke_test"),
              patch.object(t, "release"), patch("builtins.input", return_value="TRAIN"),
              patch.object(t, "run_trial", return_value={"initial_sha256": "same", "epochs": []}) as trial):
            t.main()
            self.assertEqual([call.args[1] for call in trial.call_args_list], ["5e-5", "1e-4"])
            self.assertEqual(trial.call_args.kwargs["expected_initial"], "same")
            with self.assertRaises(ValueError):
                t.main()

    def test_checkpoint_guards(self):
        fake_training(self.root)
        self.assertEqual(list(g.validation_models(self.root)), ["base", *c.CHECKPOINTS])
        file = self.root / "checkpoints" / c.CHECKPOINTS[-1] / c.ADAPTER_FILES[1]
        file.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Changed"):
            g.validation_models(self.root)
        file.unlink()
        with self.assertRaises(FileNotFoundError):
            g.validation_models(self.root)

    def test_generation_tensor_contract(self):
        class Fixture:
            device = "cpu"

            def generate(self, input_ids, attention_mask, generation_config):
                self.inputs = input_ids.tolist(), attention_mask.tolist(), generation_config
                return torch.cat([input_ids, torch.tensor([[32, c.END, c.PAD], [32, 33, c.END]])], dim=1)

        stub = Fixture()
        answers = g.generate_batch(stub, self.chat, [[1], [1, 2]])
        ids, mask, config = stub.inputs
        self.assertEqual((ids, mask), ([[c.PAD, 1], [1, 2]], [[0, 1], [1, 1]]))
        self.assertFalse(config.do_sample)
        self.assertEqual((config.max_new_tokens, config.eos_token_id), (4096, c.END))
        self.assertEqual([a["new_tokens"] for a in answers], [2, 3])
        self.assertEqual(g.answer(self.chat, [32] * 4096)["stop"], "length")
        with self.assertRaises(ValueError):
            g.answer(self.chat, [32])

    def command(self, split, fail_after=None):
        calls, loads = [], []

        def replies(_, chat, prompts):
            if fail_after is not None and len(calls) >= fail_after:
                raise InterruptedError
            calls.extend(prompts)
            return [g.answer(chat, [32, c.END]) for _ in prompts]

        with (patch("sys.argv", ["generate.py", split]), patch.object(g, "Chat", return_value=self.chat),
              patch.object(g, "inference_model", side_effect=loads.append), patch.object(g, "budget_check"),
              patch.object(g, "generate_batch", side_effect=replies)):
            g.main()
        return calls, loads

    def test_validation_restart_and_duplicates(self):
        self.split("validation", [example(i) for i in range(75)])
        fake_training(self.root)
        with self.assertRaises(InterruptedError):
            self.command("validation", 78)
        file = self.root / "answers.jsonl"
        with file.open("ab") as stream:
            stream.write(b'{"partial":')
        calls, loads = self.command("validation")
        self.assertEqual(len(calls), 447)
        self.assertEqual(len(loads), 6)
        self.assertEqual(calls[0], self.chat.prompt(prompt(3)))
        self.assertEqual(self.command("validation"), ([], []))
        raw = file.read_bytes()
        rows = [json.loads(line) for line in raw.splitlines()]
        self.assertEqual(len(rows), 525)
        self.assertEqual(sum(r["model"] == "base" for r in rows), 75)
        with patch.dict(g.SETTINGS, {"seed": 0}), self.assertRaisesRegex(ValueError, "Refusing resume"):
            self.command("validation")
        for field in ("prompt_sha256", "settings_sha256", "model_sha256"):
            row = rows[0].copy()
            del row["sha256"]
            row[field] = "stale"
            file.write_bytes(lines([{**row, "sha256": c.digest(row)}]))
            with self.assertRaisesRegex(ValueError, "Stale"):
                self.command("validation")
        file.write_bytes(raw + lines([rows[0]]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.command("validation")
        file.write_bytes(raw.replace(b'"answer":"A"', b'"answer":"B"', 1))
        with self.assertRaisesRegex(ValueError, "Damaged"):
            self.command("validation")

    def test_test_command_and_separation(self):
        folder = Path("test-input")
        name = c.CHECKPOINTS[4]
        pin = checkpoint(folder / "adapter", name)
        selection = dict(checkpoint=name, adapter_sha256=pin, settings_sha256=c.digest(g.SETTINGS))
        c.write_json(folder / "selection.json", selection)
        records = [dict(id=f"{i:032x}", prompt=prompt(i)) for i in range(100)]

        def save(items):
            raw = lines(items)
            (folder / "prompts.jsonl").write_bytes(raw)
            (folder / "prompts.sha256").write_text(c.sha(raw))

        for invalid in (records[:-1], records[:-1] + [records[0]],
                        records[:-1] + [records[-1] | {"completion": []}],
                        records[:-1] + [records[-1] | {"id": "case-name"}]):
            save(invalid)
            with self.assertRaises(ValueError):
                self.command("test")
        save(records)
        c.write_json(folder / "selection.json", selection | {"adapter_sha256": "wrong"})
        with self.assertRaises(ValueError):
            self.command("test")
        c.write_json(folder / "selection.json", selection)
        calls, loads = self.command("test")
        self.assertEqual(loads, [None, folder / "adapter"])
        self.assertEqual(len(calls), 200)
        self.assertEqual(calls[:100], calls[100:])
        self.assertEqual(self.command("test"), ([], []))


if __name__ == "__main__":
    unittest.main()
