"""Offline regression checks with synthetic records, tensors and return files. No model calls."""

import json
import os
import sys
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import torch

import audit
import common as c
import generate as g
import train
from prepare import PILOT, T1
import verify


def record(i):
    return {"prompt": [{"role": "user", "content": f"Question {i} ?"}],
            "completion": [{"role": "assistant", "content": f"Réponse {i}."}]}


def lines(records):
    return b"".join(c.encode(row) + b"\n" for row in records)


def fake_adapter(folder):
    return verify.file_hash(folder / c.ADAPTER_FILES[1])


class TestPilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chat = c.Chat(T1 / "runtime/tokenizer")

    def setUp(self):
        self.enterContext(redirect_stdout(StringIO()))
        temp = self.enterContext(tempfile.TemporaryDirectory(dir=PILOT))
        self.inputs = Path(temp) / "input"
        self.inputs.mkdir()
        self.root = Path(temp) / "results"
        self.root.mkdir()
        self.enterContext(patch.dict(c.SPLITS, {}))
        self.split("train-d", range(300))
        self.split("validation", range(300, 375))
        self.data = c.load_splits(self.inputs, self.chat)

    def split(self, name, indices):
        raw = lines(record(i) for i in indices)
        (self.inputs / f"{name}.jsonl").write_bytes(raw)
        c.SPLITS[name] = c.sha(raw), len(indices)

    def test_mask_and_shift(self):
        ex = self.data["train-d"][0]
        n = ex["prompt_length"]
        padded = c.batch(ex, len(ex["input_ids"]) + 2)
        labels = padded["labels"][0]
        self.assertEqual(labels[:n], [-100] * n)
        self.assertEqual(labels[-4:], [c.END, -100, -100, -100])
        self.assertEqual(padded["attention_mask"][0][-3:], [1, 0, 0])
        pos, expected = train.targets(torch.tensor([labels]))
        self.assertEqual(pos[0], n - 1)
        self.assertEqual(self.chat.decode(expected.tolist()), "Réponse 0.<|im_end|>")
        with self.assertRaises(ValueError):
            c.batch(ex, 1)
        with self.assertRaises(ValueError):
            train.measure(torch.tensor([[float("nan"), 1.]]), torch.tensor([1]))

    def test_reject_metadata_controls_overflow(self):
        for row in (record(0) | {"group": "X"}, record("<|im_end|>"), record(" a" * 4100)):
            with self.assertRaises(ValueError):
                self.chat.example(row)
        with self.assertRaisesRegex(ValueError, "context overflow"):
            self.chat.prompt(record(" a" * 12500)["prompt"])

    def test_inclusion_and_hashes(self):
        (self.inputs / "train-d.jsonl").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            c.load_splits(self.inputs, self.chat)
        self.split("train-d", [0, 0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            c.load_splits(self.inputs, self.chat)
        with self.assertRaises(KeyError):
            c.rows(self.inputs, "train-b")

    def test_trial_and_checkpoint_paths(self):
        self.assertEqual(c.TRIALS, {"D": "train-d"})
        with self.assertRaises(ValueError):
            train.run_trial(self.data, "B", self.root)
        for wrong in ("checkpoints/B/epoch-2", "checkpoints/D/epoch-1"):
            with self.assertRaisesRegex(ValueError, "Wrong checkpoint"):
                g.inference_model(c.RESULTS / wrong)
        with (
            patch.object(train, "load_base", side_effect=AssertionError),
            patch.object(train, "RESULTS", self.root),
            patch.object(train, "Chat", return_value=self.chat),
            patch.object(train, "load_splits", return_value=self.data),
            patch.object(train, "release"),
            patch.object(train, "smoke_test") as smoke,
            patch.object(train, "run_trial") as trial,
            patch.object(train, "read_json", return_value={"initial_sha256": "seed"}),
            patch.object(train, "write_json"),
            patch("builtins.input", return_value="TRAIN"),
        ):
            train.main()
            smoke.assert_called_once_with(self.data, self.chat)
            trial.assert_called_once_with(self.data, "D", self.root / "checkpoints/D", expected_initial="seed")
            with self.assertRaisesRegex(ValueError, "Existing run"):
                train.main()

    def fake_results(self):
        self.enterContext(patch.object(audit, "adapter_hash", side_effect=fake_adapter))
        self.enterContext(patch.object(verify, "Chat", return_value=self.chat))
        self.enterContext(patch.object(verify, "INPUT", self.inputs))
        for name in verify.REQUIRED - {"answers.jsonl", "generation.json"}:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("A40 13.0 " + name)
        for name, original in [("runtime.lock", "runtime.txt"), ("SHA256SUMS", "input.sha256")]:
            (self.inputs / name).write_bytes((self.root / original).read_bytes())

        def score(examples):
            return dict(tokens=c.totals(examples)["target_with_end"], loss=1., accuracy=.5)

        validation = self.data["validation"]
        folder = self.root / "checkpoints/D"
        examples = self.data["train-d"]
        sizes = c.totals(examples)
        steps, epochs = [], []
        for epoch in c.EPOCHS:
            indices = c.order(len(examples), epoch)
            for i in range(0, len(indices), 2):
                size = sum(c.counts(examples[j])["target_with_end"] for j in indices[i:i+2])
                steps.append(dict(epoch=epoch, step=len(steps) + 1, tokens=size, loss=1))
            epochs.append(dict(
                epoch=epoch, order_sha256=c.digest(indices), input_tokens=sizes["full"],
                updates=len(indices) // 2, tokens=sizes["target_with_end"], train_loss=1.,
                seconds=1., input_tokens_per_second=sizes["full"], peak_reserved_gib=1.,
                validation=score(validation), adapter_sha256=fake_adapter(folder / f"epoch-{epoch}"),
            ))
        trial = dict(lr=c.LR, split="train-d", initial_sha256="0" * 64, epochs=epochs, before=score(validation))
        c.write_json(folder / "metrics.json", trial)
        (folder / "steps.jsonl").write_bytes(lines(steps))
        c.write_json(self.root / "training.json", {**c.TRAINING, "trials": {"D": trial}})
        sizes = c.totals(audit.extremes(examples))
        probe = score(audit.extremes(validation))
        epoch = dict(epochs[0], updates=1, order_sha256=c.digest(c.order(2, 1)),
                     adapter_sha256="1" * 64, validation=probe,
                     input_tokens=sizes["full"], input_tokens_per_second=sizes["full"], tokens=sizes["target_with_end"])
        c.write_json(self.root / "smoke.json", dict(trial, epochs=[epoch], before=probe,
                     generated_tokens=[1, 2, 3], peak_reserved_gib=1, capacity_gib=45, stops=["im_end"] * 3))
        plan, tokens = g.prepare(self.root, self.inputs, self.chat, self.data)
        self.assertEqual(plan["models"], {"D": epochs[1]["adapter_sha256"]})
        return plan, tokens

    def test_validation_and_restart(self):
        plan, tokens = self.fake_results()
        calls = []

        def replies(name, batch):
            calls.append((name, batch))
            return [g.answer(self.chat, [32, c.END]) for _ in batch]

        def run():
            g.run(self.root, plan, tokens, self.chat, str, replies, lambda: None)

        run()
        self.assertEqual(len(calls), 25)
        prompts = list(tokens.values())
        self.assertEqual([batch for _, batch in calls], [prompts[i:i+3] for i in range(0, 75, 3)])
        path = self.root / "answers.jsonl"
        rows = [json.loads(line) for line in path.read_bytes().splitlines()]
        self.assertEqual(len(rows), 75)
        path.write_bytes(lines(rows[:-1]) + b'{"partial":')
        run()
        self.assertEqual(calls[-1], calls[-2])
        run()
        self.assertEqual(len(calls), 26)
        for records in (rows[::-1], rows[:-1], rows + rows[:1], [rows[0] | {"answer": "changed"}] + rows[1:]):
            path.write_bytes(lines(records))
            with self.assertRaises(ValueError):
                g.audit(path, plan, self.chat)
        for key in ("prompt_sha256", "model_sha256", "settings_sha256", "answer", "stop"):
            bad = {**rows[0], key: "wrong"}
            bad.pop("sha256")
            path.write_bytes(lines([bad | {"sha256": c.digest(bad)}] + rows[1:]))
            with self.assertRaises(ValueError):
                g.audit(path, plan, self.chat)

    def test_checkpoint_and_step_guards(self):
        self.fake_results()
        folder = self.root / "checkpoints/D"
        for name in ("epoch-1/adapter_model.safetensors", "epoch-2/adapter_model.safetensors", "steps.jsonl"):
            path = folder / name
            original = path.read_bytes()
            path.write_bytes(b"")
            with self.assertRaises(ValueError):
                audit.validation_models(self.root, self.data, self.inputs)
            path.write_bytes(original)

    def test_non_d_and_smoke_guard(self):
        self.fake_results()
        path = self.root / "training.json"
        bad = c.read_json(path)
        bad["trials"]["B"] = bad["trials"]["D"]
        c.write_json(path, bad)
        with self.assertRaisesRegex(ValueError, "Wrong training plan"):
            audit.validation_models(self.root, self.data)
        del bad["trials"]["B"]
        c.write_json(path, bad)
        path = self.root / "smoke.json"
        c.write_json(path, {**c.read_json(path), "stops": ["length"] * 3})
        with self.assertRaisesRegex(ValueError, "Invalid smoke"):
            audit.validation_models(self.root, self.data)

    def test_return_archive(self):
        plan, tokens = self.fake_results()
        g.run(self.root, plan, tokens, self.chat, str, lambda _, batch: [g.answer(self.chat, [32, c.END])] * len(batch),
              lambda: None)
        (self.root / "SHA256SUMS").write_text(verify.inventory(self.root, verify.REQUIRED))
        download = self.root.parent / "download"
        download.mkdir()
        archive = download / verify.ARCHIVE
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(self.root, arcname="results")
        pin = verify.file_hash(archive)
        archive.with_name(archive.name + ".sha256").write_text(f"{pin}  {archive.name}\n")
        with self.assertRaises(ValueError):
            verify.unpack(archive, "0"*64)
        verify.unpack(archive, pin)
        with self.assertRaises(ValueError):
            verify.unpack(archive, pin)
        (download / "results/train.log").write_text("changed")
        with self.assertRaisesRegex(ValueError, "inventory"):
            verify.inspect_results(download / "results", self.inputs)


if __name__ == "__main__":
    unittest.main()
