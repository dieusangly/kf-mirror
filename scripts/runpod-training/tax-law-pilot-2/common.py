"""Common Pilot 2 contracts. Local checks need only Jinja2 and tokenizers."""

import hashlib
import json
from pathlib import Path

MODEL = "Qwen/Qwen3.5-9B"
REVISION = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"
FILES = {
    "tokenizer.json": "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42",
    "chat_template.jinja": "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715",
}
SPLITS = {
    "train": ("e478402aaa428bf81d4a401cdd09cbc3f96879fcaa831a7d2d52e667ef41e67d", 300),
    "validation": ("75af91e8a83ecff80e72c40fd2da3d52546b677464387c1fd710c30d5559e95d", 75),
}
LIMIT, CONTEXT, MAX_NEW = 4096, 16384, 4096
END, PAD, SEED = 248046, 248044, 3407
RATES = {"5e-5": 5e-5, "1e-4": 1e-4}
EPOCHS = (1, 2, 3)
CHECKPOINTS = [f"{rate}/epoch-{epoch}" for rate in RATES for epoch in EPOCHS]
RESULTS = Path("results")
ADAPTER_FILES = ("adapter_config.json", "adapter_model.safetensors")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def digest(obj):
    return sha(encode(obj))


def checked(path, expected):
    data = path.read_bytes()
    require(sha(data) == expected, f"SHA-256 mismatch: {path.name}")
    return data


def write_json(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(encode(obj) + b"\n")
    tmp.replace(path)


def read_json(path):
    return json.loads(path.read_bytes())


def rows(root, split):
    expected, count = SPLITS[split]
    lines = checked(root / split / f"{split}.jsonl", expected).splitlines(keepends=True)
    require(len(lines) == count, f"Incorrect {split} count")
    return lines


def message(messages, role):
    require(isinstance(messages, list) and len(messages) == 1, "Expected one message")
    item = messages[0]
    require(isinstance(item, dict) and set(item) == {"role", "content"} and item["role"] == role
            and isinstance(item["content"], str) and item["content"].strip(), f"Invalid {role} message")
    require("<|" not in item["content"], "Unexpected chat control token")
    return item["content"]


class Chat:
    def __init__(self, folder=None):
        from jinja2.sandbox import SandboxedEnvironment
        from tokenizers import Tokenizer

        def asset(name):
            if folder is not None:
                path = folder / name
            else:
                from huggingface_hub import hf_hub_download
                path = Path(hf_hub_download(MODEL, name, revision=REVISION))
            return checked(path, FILES[name]).decode()

        self.template = SandboxedEnvironment().from_string(asset("chat_template.jinja"))
        self.tokenizer = Tokenizer.from_str(asset("tokenizer.json"))
        require(self.tokenizer.id_to_token(END) == "<|im_end|>"
                and self.tokenizer.id_to_token(PAD) == "<|endoftext|>", "Unexpected special IDs")

    def render(self, messages, generation):
        text = self.template.render(messages=messages, add_generation_prompt=generation, enable_thinking=False)
        return text, self.tokenizer.encode(text, add_special_tokens=False).ids

    def decode(self, ids):
        return self.tokenizer.decode(ids, skip_special_tokens=False)

    def prompt(self, messages):
        message(messages, "user")
        text, ids = self.render(messages, True)
        require(text.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n")
                and ids.count(END) == 1, "Invalid generation prefix")
        require(len(ids) + MAX_NEW <= CONTEXT, "Inference context overflow")
        return ids

    def example(self, row):
        require(set(row) == {"prompt", "completion"}, "Unexpected example fields")
        prefix = self.prompt(row["prompt"])
        answer = message(row["completion"], "assistant")
        _, ids = self.render(row["prompt"] + row["completion"], False)
        start = len(prefix)
        require(len(ids) <= LIMIT, "Training or scoring sequence exceeds 4096")
        require(ids[:start] == prefix and ids.count(END) == 2, "Prefix or end mismatch")
        end = ids.index(END, start) + 1
        labels = [-100] * start + ids[start:end] + [-100] * (len(ids) - end)
        require(self.decode([v for v in labels if v != -100]) == answer + "<|im_end|>"
                and self.decode(ids[end:]) == "\n", "Incomplete answer or separator mismatch")
        return {"input_ids": ids, "labels": labels, "prompt_length": start}


def load_splits(root, chat, manifest=None):
    seen, groups, data = set(), set(), {}
    if manifest:
        student = manifest["student"]
        require(manifest["release"] == "accepted" and student["model"] == MODEL
                and student["revision"] == REVISION and student["file_sha256"] == FILES
                and student["enable_thinking"] is False and student["end_id"] == END, "Wrong release")
    for split, (expected, count) in SPLITS.items():
        lines = rows(root, split)
        if manifest:
            summary = manifest["splits"][split]
            require(expected == manifest["files"][f"{split}/{split}.jsonl"] == summary["jsonl_sha256"]
                    and count == summary["rows"], "Split pin mismatch")
            meta = json.loads(checked(root / split / "manifest.json", summary["manifest_sha256"]))
            pins = {r["case"]: r for r in manifest["rows"] if r["split"] == split}
            families = {r["group"] for r in meta["rows"]}
            require(meta["split"] == split and len(meta["rows"]) == count == len(pins)
                    and not groups.intersection(families), "Split metadata or family overlap")
            groups.update(families)
        data[split] = []
        for i, line in enumerate(lines):
            ex = chat.example(json.loads(line))
            length = ex["prompt_length"]
            key = digest(ex["input_ids"][:length])
            require(key not in seen, "Duplicate prompt within or across splits")
            seen.add(key)
            if manifest:
                row = meta["rows"][i]
                pin = pins.pop(row["case"])
                tokens = dict(prompt=length, full=len(ex["input_ids"]),
                              target_with_end=sum(v != -100 for v in ex["labels"]))
                require(row["jsonl_line_sha256"] == sha(line) and row["tokens"] == tokens == pin["tokens"]
                        and row["group"] == pin["group"] and pin["eligible"], f"{split} row {i+1} mismatch")
            data[split].append(ex)
        sizes = [len(ex["input_ids"]) for ex in data[split]]
        print(split, expected, count, "rows, tokens min/max/sum", min(sizes), max(sizes), sum(sizes))
    return data


def adapter_hash(folder):
    config = read_json(folder / ADAPTER_FILES[0])
    require(config.get("base_model_name_or_path") == MODEL and config.get("revision") == REVISION
            and config.get("peft_type") == "LORA", "Wrong adapter base or revision")
    require((folder / ADAPTER_FILES[1]).stat().st_size > 0, "Empty adapter")
    return digest({name: sha((folder / name).read_bytes()) for name in ADAPTER_FILES})


def load_base():
    import torch
    from transformers import Qwen3_5ForConditionalGeneration, set_seed

    require(torch.cuda.device_count() == 1 and torch.cuda.is_bf16_supported()
            and "A40" in torch.cuda.get_device_name() and torch.cuda.get_device_properties(0).total_memory > 44 * 2**30,
            "Expected one BF16 A40 48 GB")
    set_seed(SEED)
    model = Qwen3_5ForConditionalGeneration.from_pretrained(
        MODEL, revision=REVISION, dtype=torch.bfloat16, device_map={"": 0},
        attn_implementation="sdpa", use_safetensors=True,
    )
    require(model.config.text_config.max_position_embeddings >= CONTEXT, "Insufficient base context")
    return model


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Check private T4 files locally without model weights")
    parser.add_argument("release", type=Path)
    parser.add_argument("qwen_files", type=Path)
    args = parser.parse_args()
    load_splits(args.release, Chat(args.qwen_files), read_json(args.release / "manifest.json"))
