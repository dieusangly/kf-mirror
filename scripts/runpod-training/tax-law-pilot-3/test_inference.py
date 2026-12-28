"""Offline T5 checks with synthetic prompts and return records only."""

import tarfile
import tempfile
import unittest
from pathlib import Path

import common as c
import generate as g
import inference as t5
from prepare import T4


def lines(records):
    return b"".join(c.encode(row) + b"\n" for row in records)


class TestInference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = T4 / "input"
        cls.chat = c.Chat(cls.inputs / "pins")
        cls.rows = [{"id": f"{i:032x}", "prompt": [{"role": "user", "content": f"Question {i} ?"}]}
                    for i in range(100)]
        tokens = t5.read_prompts(lines(cls.rows), cls.chat)
        cls.plan = dict(split="test", models=t5.MODELS, settings=g.SETTINGS, settings_sha256=t5.SETTINGS_SHA,
                        prompts={k: c.digest(v) for k, v in tokens.items()})

    def test_prompt_contract(self):
        first = self.rows[0]
        for extra in ({"completion": []}, {"id": "test-001"}, {"id": self.rows[1]["id"]},
                      {"prompt": self.rows[1]["prompt"]}, {"prompt": [dict(first["prompt"][0], case="private")]},
                      {"prompt": [{"role": "assistant", "content": "Answer"}]}):
            with self.assertRaises(ValueError):
                t5.read_prompts(lines([first | extra, *self.rows[1:]]), self.chat)
        with self.assertRaises(ValueError):
            t5.read_prompts(lines(self.rows[:-1]), self.chat)

    def test_return(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        root = tmp / "source"
        root.mkdir()
        (root / "input.sha256").write_bytes((self.inputs / "SHA256SUMS").read_bytes())
        (root / "runtime.txt").write_bytes((self.inputs / "runtime.lock").read_bytes())
        (root / "gpu.txt").write_text("A40")
        (root / "runtime.log").write_text("13.0")
        (root / "inference.log").write_text("synthetic")
        c.write_json(root / "generation.json", self.plan)
        answers = []
        for model in self.plan["models"]:
            for key in self.plan["prompts"]:
                row = dict(g.identity(self.plan, model, key), batch_seconds=1.0,
                           **g.answer(self.chat, [32, c.END]))
                answers.append(row | {"sha256": c.digest(row)})

        archive = tmp / t5.ARCHIVE

        def pack(records):
            (root / "answers.jsonl").write_bytes(lines(records))
            (root / "SHA256SUMS").write_text(t5.inventory(root, t5.OUTPUTS))
            with tarfile.open(archive, "w:gz") as tar:
                tar.add(root, arcname="results")
            pin = t5.file_hash(archive)
            archive.with_name(archive.name + ".sha256").write_text(f"{pin}  {archive.name}\n")
            return pin

        def check(pin):
            t5.download(archive, pin, self.inputs, self.chat, self.plan)

        bad = dict(answers[0], prompt_sha256="0"*64)
        del bad["sha256"]
        bad["sha256"] = c.digest(bad)
        for records in (answers[:-1], answers + answers[:1], [bad, *answers[1:]]):
            with self.assertRaises(ValueError):
                check(pack(records))
        (root / "extra").write_text("unexpected")
        with self.assertRaisesRegex(ValueError, "member"):
            check(pack(answers))
        (root / "extra").unlink()
        pin = pack(answers)
        with self.assertRaisesRegex(ValueError, "terminal"):
            check("0"*64)
        check(pin)
        self.assertEqual((tmp / "results/answers.jsonl").read_bytes(), lines(answers))
        with self.assertRaisesRegex(ValueError, "Existing"):
            check(pin)


if __name__ == "__main__":
    unittest.main()
