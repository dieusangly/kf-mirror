"""Generate or audit a complete, resumable prompt × model comparison."""

import argparse
import gc
import json
import os
import re
import time
from pathlib import Path

from common import (
    ADAPTER_FILES, CHECKPOINTS, CONTEXT, END, EPOCHS, FILES, MAX_NEW, MODEL, PAD, RATES,
    RESULTS, REVISION, SEED, SPLITS, Chat, adapter_hash, checked, digest, encode, load_base,
    read_json, require, rows, sha, write_json,
)

BATCH = 3
DECODE = dict(max_new_tokens=MAX_NEW, do_sample=False, num_beams=1, use_cache=True,
              eos_token_id=END, pad_token_id=PAD, repetition_penalty=1.0)
SETTINGS = dict(model=MODEL, revision=REVISION, files=FILES, enable_thinking=False, seed=SEED,
                context=CONTEXT, batch=BATCH, padding="left", dtype="bfloat16", decoding=DECODE,
                source_sha256={name: sha(Path(__file__).with_name(name).read_bytes())
                               for name in ("common.py", "generate.py", "requirements.txt")})
BASE_HASH = digest([MODEL, REVISION])


def validation_models(root):
    training = read_json(root / "training.json")
    require(training["revision"] == REVISION and digest(training["splits"]) == digest(SPLITS)
            and set(training["trials"]) == set(RATES), "Incomplete or incompatible training run")
    models = {}
    for rate, lr in RATES.items():
        trial = training["trials"][rate]
        require(trial["lr"] == lr and [r["epoch"] for r in trial["epochs"]] == list(EPOCHS),
                "Missing or duplicate checkpoint")
        for row in trial["epochs"]:
            name = f"{rate}/epoch-{row['epoch']}"
            actual = adapter_hash(root / "checkpoints" / name)
            require(actual == row["adapter_sha256"] and actual not in models.values(), "Changed or repeated adapter")
            models[name] = actual
    return {"base": BASE_HASH, **models}


def test_inputs(folder):
    require({p.name for p in folder.iterdir()} == {"selection.json", "prompts.jsonl", "prompts.sha256", "adapter"},
            "Unexpected files in test input")
    selection = read_json(folder / "selection.json")
    require(set(selection) == {"checkpoint", "adapter_sha256", "settings_sha256"}
            and selection["checkpoint"] in CHECKPOINTS and selection["settings_sha256"] == digest(SETTINGS),
            "Expected one frozen checkpoint and matching decoding settings")
    adapter = folder / "adapter"
    require({p.name for p in adapter.iterdir()} == set(ADAPTER_FILES), "Expected one adapter pair")
    require(adapter_hash(adapter) == selection["adapter_sha256"], "Selected adapter mismatch")
    raw = checked(folder / "prompts.jsonl", (folder / "prompts.sha256").read_text().strip())
    inputs = []
    for line in raw.splitlines():
        obj = json.loads(line)
        require(set(obj) == {"id", "prompt"} and isinstance(obj["id"], str)
                and re.fullmatch("[0-9a-f]{32}", obj["id"]), "Expected opaque ID and prompt only")
        inputs.append((obj["id"], obj["prompt"]))
    require(len(inputs) == 100, "Expected 100 test prompts")
    return {"base": BASE_HASH, selection["checkpoint"]: selection["adapter_sha256"]}, inputs


def prepare(split, root, inputs, chat):
    if split == "validation":
        models = validation_models(root)
        prompts = [(f"v{i:03}", json.loads(line)["prompt"])
                   for i, line in enumerate(rows(inputs, split), start=1)]
    else:
        models, prompts = test_inputs(inputs)
    tokens = {key: chat.prompt(messages) for key, messages in prompts}
    hashes = {key: digest(ids) for key, ids in tokens.items()}
    require(len(prompts) == len(tokens) == len(set(hashes.values())), "Duplicate ID or prompt")
    plan = {"split": split, "models": models, "prompts": hashes,
            "settings": SETTINGS, "settings_sha256": digest(SETTINGS)}
    return plan, tokens


def inference_model(adapter):
    model = load_base()
    if adapter is not None:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, str(adapter), is_trainable=False, autocast_adapter_dtype=False)
    return model.eval()


def answer(chat, generated):
    if END in generated:
        n = generated.index(END) + 1
        require(all(v == PAD for v in generated[n:]), "Unexpected tokens after chat terminator")
        return {"answer": chat.decode(generated[:n-1]), "new_tokens": n, "stop": "im_end"}
    require(len(generated) == MAX_NEW, "Unexpected early stop")
    return {"answer": chat.decode(generated), "new_tokens": MAX_NEW, "stop": "length"}


def generate_batch(model, chat, prompts):
    import torch
    from transformers import GenerationConfig

    width = max(map(len, prompts))
    require(width + MAX_NEW <= CONTEXT, "Inference context overflow")
    ids = torch.tensor([[PAD] * (width - len(p)) + p for p in prompts], device=model.device)
    mask = torch.tensor([[0] * (width - len(p)) + [1] * len(p) for p in prompts], device=model.device)
    with torch.inference_mode():
        output = model.generate(input_ids=ids, attention_mask=mask, generation_config=GenerationConfig(**DECODE))
    require(torch.equal(output[:, :width], ids) and output.size(1) <= width + MAX_NEW, "Changed prompt or cap")
    return [answer(chat, tail) for tail in output[:, width:].tolist()]


def identity(plan, name, key):
    return {"split": plan["split"], "model": name, "model_sha256": plan["models"][name],
            "id": key, "prompt_sha256": plan["prompts"][key], "settings_sha256": plan["settings_sha256"]}


def audit(path, plan, resume=False):
    expected = {(m, k) for m in plan["models"] for k in plan["prompts"]}
    if not path.exists() and resume:
        return expected
    with path.open("rb+" if resume else "rb") as stream:
        while line := stream.readline():
            if not line.endswith(b"\n") and resume:
                # The newline commits one record. Only an uncommitted final fragment can be discarded.
                stream.truncate(stream.tell() - len(line))
                break
            row = json.loads(line)
            require(line.endswith(b"\n") and row.pop("sha256") == digest(row), "Damaged result")
            pair = row["model"], row["id"]
            require(pair in expected, "Duplicate or unexpected answer")
            expected.remove(pair)
            fields = identity(plan, *pair)
            require(all(row[k] == v for k, v in fields.items()), "Stale result hashes")
            n = row["new_tokens"]
            require(isinstance(row["answer"], str) and type(n) is int and 1 <= n <= MAX_NEW
                    and (row["stop"] == "im_end" or (row["stop"] == "length" and n == MAX_NEW)),
                    "Invalid stop or length")
    require(resume or not expected, f"Missing {len(expected)} answers")
    return expected


def run(root, plan, tokens, load, generate, budget):
    index, output = root / "generation.json", root / "answers.jsonl"
    if index.exists():
        require(read_json(index) == plan, "Model, prompts or settings changed. Refusing resume.")
    else:
        require(not output.exists(), "Missing generation manifest")
        write_json(index, plan)
    missing = audit(output, plan, resume=True)
    first = True
    with output.open("ab") as stream:
        for name in plan["models"]:
            keys = [k for k in tokens if (name, k) in missing]
            if not keys:
                continue
            model = load(name)
            for i in range(0, len(keys), BATCH):
                batch = keys[i:i+BATCH]
                started = time.monotonic()
                replies = generate(model, [tokens[k] for k in batch])
                seconds = time.monotonic() - started
                for key, reply in zip(batch, replies, strict=True):
                    row = {**identity(plan, name, key), **reply}
                    stream.write(encode({**row, "sha256": digest(row)}) + b"\n")
                    missing.remove((name, key))
                stream.flush()
                os.fsync(stream.fileno())
                print(name, len(batch), "answers,", round(seconds / len(batch), 3),
                      "s/answer,", len(missing), "remaining")
                if first and missing:
                    budget()
                    first = False
            del model
            gc.collect()
    audit(output, plan)
    print("Verified", len(plan["models"]), "models ×", len(tokens), "prompts. No missing or duplicate answers.")


def budget_check():
    require(input("Recheck remaining cost and deadline. Type CONTINUE to proceed: ") == "CONTINUE",
            "Stopped after committing batch. Rerun generation to resume.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["validation", "test"])
    parser.add_argument("--verify", type=Path, help="Downloaded results directory (offline audit only)")
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--qwen-files", type=Path)
    args = parser.parse_args()
    test = args.split == "test"
    root = args.verify or RESULTS
    inputs = args.inputs or (Path("test-input") if test else Path("."))
    if args.verify:
        require(args.qwen_files, "Offline verification requires local tokenizer files")
    else:
        require(not args.inputs and not args.qwen_files, "Use fixed pod paths")
        if test:
            require(not any(p.exists() for p in [Path("train"), Path("validation"), root / "checkpoints",
                                                  root / "training.json"]), "Use a separate private inference pod")
    chat = Chat(args.qwen_files)
    plan, tokens = prepare(args.split, root, inputs, chat)
    if args.verify:
        require(read_json(root / "generation.json") == plan, "Generation manifest mismatch")
        audit(root / "answers.jsonl", plan)
        print("Verified", len(plan["models"]) * len(tokens), "unique answers")
        return

    def load(name):
        adapter = inputs / "adapter" if test else root / "checkpoints" / name
        return inference_model(None if name == "base" else adapter)

    run(root, plan, tokens, load, lambda model, prompts: generate_batch(model, chat, prompts), budget_check)


if __name__ == "__main__":
    main()
