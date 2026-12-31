"""CPU-only fixtures for sealed preparation. No case files or model calls."""

import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import inference
from inference import c, g


class Chat:
    def prompt(self, messages):
        return [int(c.message(messages, "user"))]

    def decode(self, ids):
        return "".join(map(chr, ids))


class TestSealedInference(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.chat = Chat()
        self.rows = [{"id": f"{100-i:032x}", "prompt": [{"role": "user", "content": str(i)}]}
                     for i in range(100)]
        tokens = inference.read_prompts(self.encode(self.rows), self.chat)
        self.plan = dict(split="test", prompts={k: c.digest(v) for k, v in tokens.items()},
                         models={"D": inference.ADAPTER}, settings=g.SETTINGS, settings_sha256=inference.SETTINGS)
        self.answers = [{**g.identity(self.plan, "D", k), "batch_seconds": 1.0,
                         "token_ids": [65, c.END], "new_tokens": 2, "answer": "A", "stop": "im_end"}
                        for k in tokens]
        self.path = self.root / "answers.jsonl"

    def encode(self, rows):
        return b"".join(c.encode(r) + b"\n" for r in rows)

    def signed(self, rows):
        return self.encode([{**r, "sha256": c.digest(r)} for r in rows])

    def test_prompts(self):
        for bad in ({"completion": []}, {"id": "case"}, {"id": self.rows[1]["id"]},
                    {"prompt": self.rows[1]["prompt"]}):
            with self.assertRaises(ValueError):
                inference.read_prompts(self.encode([{**self.rows[0], **bad}, *self.rows[1:]]), self.chat)
        with self.assertRaises(ValueError):
            inference.read_prompts(self.encode(self.rows[:-1]), self.chat)

    def test_answers(self):
        self.path.write_bytes(self.signed(self.answers))
        self.assertEqual(inference.audit(self.path, self.plan, self.chat), 100)
        for bad in ({"model": "B"}, {"model_sha256": ""}, {"prompt_sha256": ""},
                    {"settings_sha256": ""}, {"answer": "B"}, {"stop": "length"}, {"id": "other"},
                    {"token_ids": [65]}, {"extra": True}, {"batch_seconds": 0}):
            self.path.write_bytes(self.signed([{**self.answers[0], **bad}, *self.answers[1:]]))
            with self.assertRaises(ValueError):
                inference.audit(self.path, self.plan, self.chat)
        for rows in (self.answers[:-1], self.answers[::-1], self.answers + self.answers[:1]):
            self.path.write_bytes(self.signed(rows))
            with self.assertRaises(ValueError):
                inference.audit(self.path, self.plan, self.chat)

    def test_resume(self):
        prefix = self.signed(self.answers[:4])
        self.path.write_bytes(prefix + b"{")
        self.assertEqual(inference.audit(self.path, self.plan, self.chat, resume=True), 4)
        self.assertEqual(self.path.read_bytes(), prefix)
        self.path.write_bytes(prefix.replace(b'"answer":"A"', b'"answer":"B"'))
        with self.assertRaises(ValueError):
            inference.audit(self.path, self.plan, self.chat, resume=True)

    def test_download(self):
        archive = self.root / inference.ARCHIVE
        values = {"input.sha256": b"fixture", "runtime.txt": b"lock", "gpu.txt": b"A40",
                  "runtime.log": b"3.12 2.14.1+cu130 13.0\n", "inference.log": b"complete",
                  "generation.json": c.encode(self.plan), "answers.jsonl": self.signed(self.answers)}
        values["SHA256SUMS"] = "".join(f"{c.sha(values[n])}  {n}\n" for n in sorted(values)).encode()
        (self.root / "SHA256SUMS").write_bytes(values["input.sha256"])

        def pack(files):
            with tarfile.open(archive, "w:gz") as tar:
                for name, data in files.items():
                    info = tarfile.TarInfo("results/" + name)
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
            pin = inference.sha(archive)
            archive.with_name(archive.name + ".sha256").write_text(f"{pin}  {archive.name}\n")
            return pin

        with patch.object(c, "INPUT", self.root), patch.object(inference, "LOCK", c.sha(b"lock")):
            for bad in ({"../outside": b"x"}, {"answers.jsonl": b"x"}, {"extra": b"x"}):
                with self.assertRaises(ValueError):
                    inference.download(archive, pack(values | bad), self.chat, self.plan)
                self.assertFalse((self.root / "results").exists())
            pin = pack(values)
            with self.assertRaises(ValueError):
                inference.download(archive, "0" * 64, self.chat, self.plan)
            inference.download(archive, pin, self.chat, self.plan)
            self.assertEqual(json.loads((self.root / "results/generation.json").read_bytes()), self.plan)
            with self.assertRaises(ValueError):
                inference.download(archive, pin, self.chat, self.plan)


if __name__ == "__main__":
    unittest.main()
