"""Offline regression checks with synthetic records, tensors and return files. No model calls."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import torch

import audit
import common as c
import generate as g
import prepare
import train
import verify


def record(i):
    return {"prompt": [{"role": "user", "content": f"Question {i} ?"}],
            "completion": [{"role": "assistant", "content": f"Réponse {i}."}]}


def lines(records):
    return b"".join(c.encode(row) + b"\n" for row in records)


def fake_adapter(folder):
    return c.A_HASH if folder.name == "a" else verify.file_hash(folder / c.ADAPTER_FILES[1])


class TestPilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chat = c.Chat(prepare.T1 / "pins")

    def setUp(self):
        self.enterContext(redirect_stdout(StringIO()))
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.inputs = Path(temp) / "input"
        self.inputs.mkdir()
        self.root = Path(temp) / "results"
        self.root.mkdir()
        self.enterContext(patch.dict(c.SPLITS, {}))
        self.split("train-b", range(2))
        self.split("train-c", range(4))
        self.split("validation", range(4, 79))
        self.data = c.load_splits(self.inputs, self.chat)

    def split(self, name, indices):
        raw = lines(record(i) for i in indices)
        (self.inputs / f"{name}.jsonl").write_bytes(raw)
        c.SPLITS[name] = c.sha(raw), len(indices)

    def test_mask_and_shift(self):
        ex = self.data["train-b"][0]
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
        (self.inputs / "train-c.jsonl").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            c.load_splits(self.inputs, self.chat)
        for indices in ([1, 0, 2, 3], [0, 1, 0, 3], [0, 1, 4, 3]):
            self.split("train-c", indices)
            with self.assertRaises(ValueError):
                c.load_splits(self.inputs, self.chat)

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
        c.write_json(self.root / "references.json", dict(base=score(validation), A=score(validation)))
        trials = {}
        for trial, split in c.TRIALS.items():
            folder = self.root / "checkpoints" / trial
            examples = self.data[split]
            steps, epochs = [], []
            for epoch in c.EPOCHS:
                indices = c.order(len(examples), epoch)
                for i in range(0, len(indices), 2):
                    size = sum(c.counts(examples[j])["target_with_end"] for j in indices[i:i+2])
                    steps.append(dict(epoch=epoch, step=len(steps)+1, tokens=size, loss=1))
                sizes = c.totals(examples)
                epochs.append(dict(epoch=epoch, order_sha256=c.digest(indices), input_tokens=sizes["full"],
                                   updates=len(indices)//2, tokens=sizes["target_with_end"], train_loss=1.,
                                   seconds=1., input_tokens_per_second=sizes["full"], peak_reserved_gib=1.,
                                   validation=score(validation), adapter_sha256=fake_adapter(folder / f"epoch-{epoch}")))
            trials[trial] = dict(lr=c.LR, split=split, initial_sha256="0"*64, epochs=epochs, before=score(validation))
            c.write_json(folder / "metrics.json", trials[trial])
            (folder / "steps.jsonl").write_bytes(lines(steps))
        c.write_json(self.root / "training.json", {**c.TRAINING, "trials": trials})
        sizes = c.totals(audit.extremes(self.data["train-c"]))
        probe = score(audit.extremes(validation))
        epoch = dict(trials["B"]["epochs"][0], adapter_sha256="1"*64, validation=probe,
                     input_tokens=sizes["full"], input_tokens_per_second=sizes["full"], tokens=sizes["target_with_end"])
        c.write_json(self.root / "smoke.json", dict(trials["C"], epochs=[epoch], before=probe,
                     generated_tokens=[1, 2, 3], peak_reserved_gib=1, seconds_per_answer=1))
        plan, tokens = g.prepare(self.root, self.inputs, self.chat, self.data)
        self.assertEqual(list(plan["models"]), ["base", "A", "B", "C"])
        for trial in c.TRIALS:
            self.assertEqual(plan["models"][trial], trials[trial]["epochs"][1]["adapter_sha256"])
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
        self.assertEqual(len(calls), 100)
        self.assertEqual([x[1] for x in calls], [x[1] for x in calls[:25]] * 4)
        path = self.root / "answers.jsonl"
        rows = [json.loads(line) for line in path.read_bytes().splitlines()]
        self.assertEqual(len(rows), 300)
        path.write_bytes(lines(rows[:-1]) + b'{"partial":')
        run()
        self.assertEqual(calls[-1], calls[-2])
        run()
        self.assertEqual(len(calls), 101)
        for records in (rows[:-1], rows + rows[:1], [rows[0] | {"answer": "changed"}] + rows[1:]):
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
        folder = self.root / "checkpoints/B"
        for name in ("epoch-1/adapter_model.safetensors", "epoch-2/adapter_model.safetensors", "steps.jsonl"):
            path = folder / name
            original = path.read_bytes()
            path.write_bytes(b"")
            with self.assertRaises(ValueError):
                audit.validation_models(self.root, self.data, self.inputs)
            path.write_bytes(original)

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
