"""Common Pilot 3 contracts. Local checks never load the base model."""

import hashlib
import json
import random
from pathlib import Path

MODEL = "Qwen/Qwen3.5-9B"
REVISION = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"
FILES = {
    "tokenizer.json": "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42",
    "chat_template.jinja": "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715",
}
SPLITS = {
    "train-b": ("19c4059bb1997921e618a74ba55a2f2e9b03ded8295231277878cdc820793fca", 300),
    "train-c": ("d3fb8cc92024ccb5d63f2d9f0684fe44a4cc044874bece2ecc2c0617088b43ad", 600),
    "validation": ("5d0877fa92a773d20b04c043458b680b2852508d5d473bff80fc446bf98a84e6", 75),
}
A_HASH = "947360f8a746d4c9a75e37e0e9c2c21ec6809ee27508d45e39ef60fb583aacd9"
LIMIT, CONTEXT, MAX_NEW = 4096, 16384, 4096
END, PAD, SEED = 248046, 248044, 3407
INPUT = Path(__file__).resolve().parent
TRIALS = {"B": "train-b", "C": "train-c"}
LR, EPOCHS = 1e-4, (1, 2)
ACCUMULATION = 2
TARGETS = r"model\.language_model\.layers\.\d+\.(self_attn\.[qkvo]_proj|mlp\.(gate|up|down)_proj)"


TRAINING = dict(model=MODEL, revision=REVISION, splits=SPLITS, seed=SEED, micro_batch=1,
                accumulation=ACCUMULATION, scheduler="constant", optimizer="AdamW",
                weight_decay=0, clip_norm=1.0, dtype="bfloat16", packing=False,
                rank=16, alpha=16, dropout=0, targets=TARGETS, epochs=len(EPOCHS), lr=LR)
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
    lines = checked(root / f"{split}.jsonl", expected).splitlines(keepends=True)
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
    def __init__(self, folder):
        from jinja2.sandbox import SandboxedEnvironment
        from tokenizers import Tokenizer

        def asset(name):
            return checked(folder / name, FILES[name]).decode()

        self.template = SandboxedEnvironment().from_string(asset("chat_template.jinja"))
        self.tokenizer = Tokenizer.from_str(asset("tokenizer.json"))
        require(self.tokenizer.truncation is None and self.tokenizer.padding is None, "Implicit truncation or padding")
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


def batch(example, width):
    ids, labels = example["input_ids"], example["labels"]
    pad = width - len(ids)
    require(pad >= 0, "Truncation forbidden")
    return {
        "input_ids": [ids + [PAD] * pad],
        "attention_mask": [[1] * len(ids) + [0] * pad],
        "labels": [labels + [-100] * pad],
    }


def order(size, epoch):
    indices = list(range(size))
    random.Random(SEED + epoch).shuffle(indices)
    return indices


def counts(ex):
    return dict(prompt=ex["prompt_length"], full=len(ex["input_ids"]),
                target_with_end=sum(v != -100 for v in ex["labels"]))


def totals(examples):
    sizes = [counts(ex) for ex in examples]
    return {key: sum(row[key] for row in sizes) for key in sizes[0]}


def load_splits(root, chat):
    lines = {name: rows(root, name) for name in SPLITS}
    n = len(lines["train-b"])
    require(lines["train-b"] == lines["train-c"][:n], "B must be the exact prefix of C")
    seen, data = set(), {}
    for split, records in lines.items():
        data[split] = []
        for i, line in enumerate(records):
            row = json.loads(line)
            ex = chat.example(row)
            ids, start = ex["input_ids"], ex["prompt_length"]
            end = ids.index(END, start) + 1
            require(0 < end - start <= MAX_NEW, "Answer exceeds generation cap")
            padded = batch(ex, LIMIT)
            pad = LIMIT - len(ids)
            require(padded["input_ids"] == [ids + [PAD] * pad]
                    and padded["attention_mask"] == [[1] * len(ids) + [0] * pad]
                    and padded["labels"] == [[-100] * start + ids[start:end] + [-100] * (LIMIT - end)],
                    "Mask or padding mismatch")
            if split == "train-c" and i < n:
                require(ex == data["train-b"][i], "Changed B example")
            else:
                key = digest(ids[:start])
                require(key not in seen, "Duplicate prompt")
                seen.add(key)
            data[split].append(ex)
        print(split, len(records), "rows", totals(data[split]))
    return data


def adapter_hash(folder):
    config = read_json(folder / ADAPTER_FILES[0])
    require(config.get("base_model_name_or_path") == MODEL and config.get("revision") == REVISION
            and config.get("peft_type") == "LORA" and config["r"] == config["lora_alpha"] == 16
            and config["lora_dropout"] == 0 and config["target_modules"] == TARGETS
            and config["bias"] == "none", "Wrong adapter configuration")
    from safetensors import safe_open

    with safe_open(folder / ADAPTER_FILES[1], framework="numpy") as weights:
        schema = {k: [weights.get_slice(k).get_dtype(), weights.get_slice(k).get_shape()] for k in weights.keys()}
    # Same 256 BF16 LoRA tensors, shapes and targets as the selected T1 adapter.
    require(digest(schema) == "00f2debaeee01f4851662ea98ee0ca7aa8a6cb715ea8dfb4d455285d94715e93",
            "Wrong adapter tensors")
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
