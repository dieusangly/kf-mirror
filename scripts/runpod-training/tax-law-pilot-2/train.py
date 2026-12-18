"""Run the disposable smoke check, then both independent Pilot 2 trials."""

import gc
import hashlib
import random
import tempfile
import time
from pathlib import Path

import torch

from common import (
    EPOCHS, PAD, RATES, RESULTS, REVISION, SEED, SPLITS, Chat, adapter_hash,
    digest, encode, load_base, load_splits, require, write_json,
)

ACCUMULATION = 2
TARGETS = r"model\.language_model\.layers\.\d+\.(self_attn\.[qkvo]_proj|mlp\.(gate|up|down)_proj)"


def batch(example, width):
    ids, labels = example["input_ids"], example["labels"]
    pad = width - len(ids)
    require(pad >= 0, "Truncation forbidden")
    return {
        "input_ids": [ids + [PAD] * pad],
        "attention_mask": [[1] * len(ids) + [0] * pad],
        "labels": [labels + [-100] * pad],
    }


def targets(labels):
    # Logit at j predicts token j+1. Skip the entire prefix and masked suffix.
    positions = (labels[0, 1:] != -100).nonzero().flatten()
    return positions, labels[0, positions + 1]


def measure(logits, expected):
    loss = torch.nn.functional.cross_entropy(logits.float(), expected, reduction="sum")
    require(torch.isfinite(loss).item(), "Non-finite answer loss")
    return loss, (logits.argmax(-1) == expected).sum().item(), expected.numel()


def forward(model, example):
    inputs = {k: torch.tensor(v, device=model.device)
              for k, v in batch(example, len(example["input_ids"])).items()}
    positions, expected = targets(inputs.pop("labels"))
    logits = model(**inputs, logits_to_keep=positions, use_cache=False).logits[0]
    return measure(logits, expected)


def metrics(loss, correct, count):
    return {"loss": loss / count, "accuracy": correct / count, "tokens": count}


@torch.no_grad()
def score(model, examples):
    model.eval()
    total = correct = count = 0
    for ex in examples:
        loss, hits, size = forward(model, ex)
        total += loss.item()
        correct += hits
        count += size
    return metrics(total, correct, count)


def order(size, epoch):
    indices = list(range(size))
    random.Random(SEED + epoch).shuffle(indices)
    return indices


def fresh_trial(rate):
    from peft import LoraConfig, get_peft_model
    from transformers import set_seed

    base = load_base()
    base.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    config = LoraConfig(task_type="CAUSAL_LM", r=16, lora_alpha=16, lora_dropout=0,
                        bias="none", target_modules=TARGETS, revision=REVISION)
    set_seed(SEED)
    model = get_peft_model(base, config, autocast_adapter_dtype=False)
    model.peft_config["default"].revision = REVISION
    params = {name: p for name, p in model.named_parameters() if p.requires_grad}
    require(params and all("lora_" in n and p.dtype == torch.bfloat16 for n, p in params.items()),
            "Expected only BF16 LoRA parameters")
    b_weights = [p for n, p in params.items() if "lora_B" in n]
    require(b_weights and not any(p.count_nonzero().item() for p in b_weights), "LoRA was not fresh")
    initial = hashlib.sha256()
    for name, p in params.items():
        initial.update(name.encode())
        initial.update(p.detach().cpu().view(torch.uint8).numpy().tobytes())
    optimizer = torch.optim.AdamW(params.values(), lr=rate, weight_decay=0)
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda _: 1.0)
    return model, b_weights, initial.hexdigest(), optimizer, scheduler


def train_epoch(model, examples, indices, optimizer, scheduler, log):
    model.train()
    started = time.monotonic()
    total = tokens = inputs = 0
    for offset in range(0, len(indices), ACCUMULATION):
        pair = [examples[i] for i in indices[offset:offset + ACCUMULATION]]
        size = sum(v != -100 for ex in pair for v in ex["labels"])
        optimizer.zero_grad(set_to_none=True)
        step_loss = 0
        for ex in pair:
            loss, _, _ = forward(model, ex)
            (loss / size).backward()
            step_loss += loss.item()
            inputs += len(ex["input_ids"])
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
        scheduler.step()
        tokens += size
        total += step_loss
        log({"step": scheduler.last_epoch, "loss": step_loss / size, "tokens": size})
    torch.cuda.synchronize()
    elapsed = time.monotonic() - started
    return {"train_loss": total / tokens, "tokens": tokens, "seconds": elapsed,
            "input_tokens_per_second": inputs / elapsed,
            "peak_reserved_gib": torch.cuda.max_memory_reserved() / 2**30}


def extremes(examples):
    ordered = sorted(examples, key=lambda x: len(x["input_ids"]))
    return [ordered[0], ordered[-1]]


def run_trial(data, rate, folder, smoke=False, expected_initial=None):
    torch.cuda.reset_peak_memory_stats()
    model, weights, initial, optimizer, scheduler = fresh_trial(RATES[rate])
    require(expected_initial is None or initial == expected_initial, "Different initial LoRA weights")
    train, validation = data["train"], data["validation"]
    if smoke:
        train, validation = extremes(train), extremes(validation)
    folder.mkdir()
    record = {"lr": RATES[rate], "initial_sha256": initial, "epochs": []}
    record["before"] = score(model, validation)
    print(rate, "before", record["before"])
    with (folder / "steps.jsonl").open("xb") as steps:
        for epoch in ((1,) if smoke else EPOCHS):
            indices = order(len(train), epoch)

            def log(values):
                steps.write(encode({"epoch": epoch, **values}) + b"\n")
                steps.flush()
                if values["step"] % 10 == 0:
                    print(rate, epoch, values)

            result = train_epoch(model, train, indices, optimizer, scheduler, log)
            require(any(p.count_nonzero().item() for p in weights), "No LoRA update")
            require(all(torch.isfinite(p).all().item() for p in model.parameters() if p.requires_grad),
                    "Non-finite LoRA weights")
            checkpoint = folder / f"epoch-{epoch}"
            model.save_pretrained(checkpoint, safe_serialization=True, save_embedding_layers=False)
            result.update(epoch=epoch, order_sha256=digest(indices), adapter_sha256=adapter_hash(checkpoint),
                          validation=score(model, validation))
            print(rate, result)
            record["epochs"].append(result)
            write_json(folder / "metrics.json", record)
    return record


def release():
    gc.collect()
    torch.cuda.empty_cache()


def smoke_test(data, chat):
    from generate import BATCH, generate_batch, inference_model

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "smoke"
        smoke = run_trial(data, "5e-5", folder, smoke=True)
        release()
        model = inference_model(folder / "epoch-1")
        probe = chat.prompt([{"role": "user", "content": "Répondez uniquement par le mot Bonjour."}])
        require(generate_batch(model, chat, [probe])[0]["stop"] == "im_end", "Reload failed to terminate")
        # A disposable adapter times representative validation prompts without creating baseline records.
        examples = sorted(data["validation"], key=lambda ex: ex["prompt_length"])
        sample = [examples[i * (len(examples) - 1) // (BATCH - 1)] for i in range(BATCH)]
        prompts = [ex["input_ids"][:ex["prompt_length"]] for ex in sample]
        started = time.monotonic()
        answers = generate_batch(model, chat, prompts)
        smoke["seconds_per_answer"] = (time.monotonic() - started) / len(answers)
        smoke["generated_tokens"] = [a["new_tokens"] for a in answers]
        smoke["peak_reserved_gib"] = torch.cuda.max_memory_reserved() / 2**30
        print("Smoke including reload and stop passed", smoke)
        write_json(RESULTS / "smoke.json", smoke)


def main():
    require(not (RESULTS / "checkpoints").exists(), "Existing training run. Do not overwrite or resume trials.")
    chat = Chat()
    data = load_splits(Path("."), chat)
    smoke_test(data, chat)
    release()
    require(input("Check smoke timings and $20 combined budget. Type TRAIN to start BOTH trials: ") == "TRAIN",
            "Training cancelled")
    root = RESULTS / "checkpoints"
    root.mkdir()
    trials = {}
    initial = None
    for rate in RATES:
        trials[rate] = run_trial(data, rate, root / rate, expected_initial=initial)
        initial = trials[rate]["initial_sha256"]
        release()
    fingerprints = {tuple(row["order_sha256"] for row in trial["epochs"]) for trial in trials.values()}
    require(len(fingerprints) == 1, "Trial orders differ")
    write_json(RESULTS / "training.json", {
        "revision": REVISION, "splits": SPLITS, "seed": SEED, "micro_batch": 1,
        "accumulation": ACCUMULATION, "scheduler": "constant", "optimizer": "AdamW",
        "trials": trials,
    })
    print("Both trials complete. Run validation now.")


if __name__ == "__main__":
    main()
