"""Reconcile checkpoint files, validation scores and updates without loading a model."""

import json
import math
import re

from common import (
    ACCUMULATION, A_HASH, EPOCHS, INPUT, LR, MAX_NEW, MODEL, REVISION, TRAINING, TRIALS,
    adapter_hash, counts, digest, order, read_json, require, totals,
)


def score_check(score, tokens):
    require(score["tokens"] == tokens and 0 <= score["accuracy"] <= 1
            and math.isfinite(score["loss"]) and score["loss"] >= 0, "Invalid validation metrics")


def positive(value):
    return math.isfinite(value) and value > 0


def check_epoch(row, epoch, train, validation_tokens):
    indices = order(len(train), epoch)
    sizes = totals(train)
    require(row["epoch"] == epoch and row["order_sha256"] == digest(indices)
            and row["tokens"] == sizes["target_with_end"] and row["input_tokens"] == sizes["full"]
            and row["updates"] * ACCUMULATION == len(train), "Wrong epoch, order, tokens or updates")
    require(math.isfinite(row["train_loss"]) and row["train_loss"] >= 0
            and positive(row["seconds"]) and positive(row["peak_reserved_gib"])
            and math.isclose(row["input_tokens_per_second"], sizes["full"] / row["seconds"]),
            "Invalid training measurements")
    score_check(row["validation"], validation_tokens)
    return indices


def extremes(examples):
    ordered = sorted(examples, key=lambda x: len(x["input_ids"]))
    return [ordered[0], ordered[-1]]


def validation_models(root, data, inputs=INPUT):
    training = read_json(root / "training.json")
    trials = training.pop("trials")
    require(digest(training) == digest(TRAINING) and set(trials) == set(TRIALS), "Wrong training plan")
    require(adapter_hash(inputs / "a") == A_HASH, "Wrong Trial A")
    smoke = read_json(root / "smoke.json")
    initial = smoke["initial_sha256"]
    require(re.fullmatch("[a-f0-9]{64}", initial) and smoke["lr"] == LR and smoke["split"] == "train-c"
            and positive(smoke["seconds_per_answer"]) and positive(smoke["peak_reserved_gib"])
            and len(smoke["generated_tokens"]) == 3 and all(0 < n <= MAX_NEW for n in smoke["generated_tokens"]),
            "Invalid smoke test")
    probe_tokens = totals(extremes(data["validation"]))["target_with_end"]
    score_check(smoke["before"], probe_tokens)
    probe, = smoke["epochs"]
    check_epoch(probe, 1, extremes(data["train-c"]), probe_tokens)

    models = {"base": digest([MODEL, REVISION]), "A": A_HASH}
    seen = {A_HASH, probe["adapter_sha256"]}
    validation_tokens = totals(data["validation"])["target_with_end"]
    references = read_json(root / "references.json")
    require(set(references) == set(models), "Missing reference scores")
    for score in references.values():
        score_check(score, validation_tokens)
    for name, split in TRIALS.items():
        trial = trials[name]
        folder = root / "checkpoints" / name
        require(trial == read_json(folder / "metrics.json") and trial["initial_sha256"] == initial
                and trial["lr"] == LR and trial["split"] == split, "Trial mismatch")
        score_check(trial["before"], validation_tokens)
        steps = [json.loads(line) for line in (folder / "steps.jsonl").read_bytes().splitlines()]
        train = data[split]
        sizes = [counts(ex)["target_with_end"] for ex in train]
        require(len(steps) * ACCUMULATION == len(train) * len(EPOCHS), "Wrong update count")
        step = 0
        for epoch, row in zip(EPOCHS, trial["epochs"], strict=True):
            indices = check_epoch(row, epoch, train, validation_tokens)
            loss = 0
            for i in range(0, len(train), ACCUMULATION):
                item = steps[step]
                step += 1
                tokens = sum(sizes[j] for j in indices[i:i+ACCUMULATION])
                require(item["step"] == step and item["epoch"] == epoch and item["tokens"] == tokens
                        and math.isfinite(item["loss"]) and item["loss"] >= 0, "Bad step log")
                loss += item["loss"] * tokens
            require(math.isclose(loss / row["tokens"], row["train_loss"]), "Training loss mismatch")
            pin = adapter_hash(folder / f"epoch-{epoch}")
            require(pin == row["adapter_sha256"] and pin not in seen, "Changed or repeated checkpoint")
            seen.add(pin)
            if epoch == 2:
                models[name] = pin
    return models
