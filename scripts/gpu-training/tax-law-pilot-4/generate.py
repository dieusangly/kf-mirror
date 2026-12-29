"""Generate or audit only Trial D epoch-2 validation."""

import gc
import json
import os
import time

from audit import validation_models
from common import (
    CONTEXT, END, FILES, INPUT, MAX_NEW, MODEL, PAD, RESULTS, REVISION, SEED, Chat, digest,
    encode, load_base, load_splits, read_json, require, rows, sha, write_json,
)

BATCH = 3
DECODE = dict(max_new_tokens=MAX_NEW, do_sample=False, num_beams=1, use_cache=True,
              eos_token_id=END, pad_token_id=PAD, repetition_penalty=1.0)
SETTINGS = dict(model=MODEL, revision=REVISION, files=FILES, enable_thinking=False, seed=SEED,
                context=CONTEXT, batch=BATCH, padding="left", dtype="bfloat16", decoding=DECODE,
                source_sha256={name: sha((INPUT / name).read_bytes())
                               for name in ("common.py", "generate.py", "requirements.txt")})


def prepare(root, inputs, chat, data):
    models = validation_models(root, data, inputs)
    prompts = [(f"v{i:03}", json.loads(line)["prompt"])
               for i, line in enumerate(rows(inputs, "validation"), start=1)]
    tokens = {key: chat.prompt(messages) for key, messages in prompts}
    hashes = {key: digest(ids) for key, ids in tokens.items()}
    require(len(prompts) == len(tokens) == len(set(hashes.values())), "Duplicate ID or prompt")
    plan = {"split": "validation", "models": models, "prompts": hashes,
            "settings": SETTINGS, "settings_sha256": digest(SETTINGS)}
    return plan, tokens


def inference_model(adapter):
    require(adapter == RESULTS / "checkpoints/D/epoch-2" or
            (adapter.name == "epoch-1" and adapter.parent.name == "smoke"), "Wrong checkpoint")
    from peft import PeftModel
    model = PeftModel.from_pretrained(load_base(), str(adapter), is_trainable=False, autocast_adapter_dtype=False)
    return model.eval()


def answer(chat, generated):
    if END in generated:
        n = generated.index(END) + 1
        require(all(v == PAD for v in generated[n:]), "Unexpected tokens after chat terminator")
        return {"answer": chat.decode(generated[:n-1]), "token_ids": generated[:n], "new_tokens": n, "stop": "im_end"}
    require(len(generated) == MAX_NEW, "Unexpected early stop")
    return {"answer": chat.decode(generated), "token_ids": generated, "new_tokens": MAX_NEW, "stop": "length"}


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


def audit(path, plan, chat, resume=False):
    require(list(plan["models"]) == ["D"] and list(plan["prompts"]) == [f"v{i:03}" for i in range(1, 76)],
            "Expected D validation in original order")
    ordered = [("D", key) for key in plan["prompts"]]
    expected = set(ordered)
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
            require(pair in expected and pair == ordered[len(ordered) - len(expected)], "Duplicate or unexpected answer")
            expected.remove(pair)
            fields = identity(plan, *pair)
            require(all(row[k] == v for k, v in fields.items()), "Stale result hashes")
            n = row["new_tokens"]
            ids = row["token_ids"]
            require(len(ids) == n and all(type(i) is int and i >= 0 for i in ids), "Invalid generated tokens")
            decoded = answer(chat, ids)
            require(all(row[k] == v for k, v in decoded.items()), "Decoded answer or stop mismatch")
            require(isinstance(row["answer"], str) and row["answer"].strip()
                    and 0 < row["batch_seconds"] < float("inf") and type(n) is int and 1 <= n <= MAX_NEW
                    and (row["stop"] == "im_end" or (row["stop"] == "length" and n == MAX_NEW)),
                    "Invalid stop or length")
    require(resume or not expected, f"Missing {len(expected)} answers")
    return expected


def run(root, plan, tokens, chat, load, generate, budget):
    index, output = root / "generation.json", root / "answers.jsonl"
    if index.exists():
        require(read_json(index) == plan, "Model, prompts or settings changed. Refusing resume.")
    else:
        require(not output.exists(), "Missing generation manifest")
        write_json(index, plan)
    missing = audit(output, plan, chat, resume=True)
    first = True
    with output.open("ab") as stream:
        for name in plan["models"]:
            keys = list(tokens)
            if not any((name, k) in missing for k in keys):
                continue
            model = load(name)
            for i in range(0, len(keys), BATCH):
                batch = keys[i:i+BATCH]
                # Preserve the original left-padding width even on a mid-batch restart.
                if not any((name, k) in missing for k in batch):
                    continue
                started = time.monotonic()
                replies = generate(model, [tokens[k] for k in batch])
                seconds = time.monotonic() - started
                for key, reply in zip(batch, replies, strict=True):
                    if (name, key) not in missing:
                        continue
                    row = {**identity(plan, name, key), "batch_seconds": seconds, **reply}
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
    audit(output, plan, chat)
    print("Verified", len(plan["models"]), "models ×", len(tokens), "prompts. No missing or duplicate answers.")


def budget_check():
    require(input("Recheck remaining cost and deadline. Type CONTINUE to proceed: ") == "CONTINUE",
            "Stopped after committing batch. Rerun generation to resume.")


def main():
    chat = Chat(INPUT / "pins")
    data = load_splits(INPUT, chat)
    plan, tokens = prepare(RESULTS, INPUT, chat, data)

    def load(name):
        require(name == "D", "Only Trial D is permitted")
        return inference_model(RESULTS / "checkpoints/D/epoch-2")

    run(RESULTS, plan, tokens, chat, load, lambda model, prompts: generate_batch(model, chat, prompts), budget_check)


if __name__ == "__main__":
    main()
