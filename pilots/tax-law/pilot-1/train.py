"""Check and train the pinned Tax Law T5 pilot."""

import argparse
import hashlib
import json
import math
from pathlib import Path


MODEL = "Qwen/Qwen3.5-9B"
REVISION = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"
DATA_SHA256 = "f8048b7a8868d977d4acbb94aad2289ed789235bad015a9098941d6d2407590f"
LIMIT = 2048
CHAT_END = 248046
PAD = 248044


def render(tokenizer, messages, generation_prompt):
    text = tokenizer.apply_chat_template(
        messages, tokenize=False, enable_thinking=False,
        add_generation_prompt=generation_prompt,
    )
    return tokenizer.encode(text, add_special_tokens=False)


def prepare_examples(dataset):
    from transformers import AutoTokenizer, default_data_collator

    raw = dataset.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DATA_SHA256:
        raise ValueError(f"{dataset} does not match the pinned T4 export")
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    if tokenizer.convert_tokens_to_ids("<|im_end|>") != CHAT_END or tokenizer.pad_token_id != PAD:
        raise ValueError("Unexpected Qwen chat terminator or padding token")

    examples = []
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), start=1):
        row = json.loads(line)
        prefix = render(tokenizer, row["prompt"], True)
        ids = render(tokenizer, row["prompt"] + row["completion"], False)
        start = len(prefix)
        if ids[:start] != prefix or len(ids) > LIMIT:
            raise ValueError(f"Row {line_number} has a different prompt prefix or exceeds {LIMIT} tokens")
        end = ids.index(CHAT_END, start) + 1
        labels = [-100] * start + ids[start:end] + [-100] * (len(ids) - end)
        example = {"input_ids": ids, "attention_mask": [1] * len(ids), "labels": labels}
        batch_labels = default_data_collator([example])["labels"][0]
        scored = batch_labels[batch_labels != -100].tolist()
        decoded = tokenizer.decode(scored, clean_up_tokenization_spaces=False)
        if decoded != row["completion"][0]["content"] + "<|im_end|>":
            raise ValueError(f"Row {line_number} has an incomplete or incorrectly masked answer")
        examples.append(example)

    lengths = [len(example["input_ids"]) for example in examples]
    print(f"Label check passed on {len(examples)} rows: {min(lengths)}–{max(lengths)} tokens, {sum(lengths)} total.")
    return tokenizer, examples


def load_base(loader, dtype):
    model, _ = loader.from_pretrained(
        model_name=MODEL, revision=REVISION, use_exact_model_name=True,
        max_seq_length=LIMIT, dtype=dtype,
        load_in_4bit=False, load_in_16bit=True,
    )
    return model


def train(mode, dataset, loader, torch):
    from transformers import Trainer, TrainingArguments, default_data_collator

    if Path(mode).exists():
        raise FileExistsError(f"{mode}/ already exists. Move it before retrying.")
    tokenizer, examples = prepare_examples(dataset)
    if mode == "smoke":
        ordered = sorted(examples, key=lambda example: len(example["input_ids"]))
        examples = [ordered[0], ordered[-1]]

    model = loader.get_peft_model(
        load_base(loader, torch.bfloat16),
        r=16, lora_alpha=16, lora_dropout=0, bias="none",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth", random_state=3407,
    )
    model.peft_config["default"].revision = REVISION
    weights = [parameter for name, parameter in model.named_parameters() if "lora_B" in name]
    if not weights or any(torch.count_nonzero(weight).item() for weight in weights):
        raise RuntimeError("Expected new zero-initialized LoRA B weights")

    trainer = Trainer(
        model=model, train_dataset=examples, data_collator=default_data_collator,
        args=TrainingArguments(
            output_dir=mode, per_device_train_batch_size=1,
            gradient_accumulation_steps=1 if mode == "smoke" else 2,
            num_train_epochs=1, learning_rate=5e-5, lr_scheduler_type="constant",
            bf16=True, optim="adamw_torch", seed=3407, logging_steps=1,
            logging_nan_inf_filter=False, save_strategy="no", report_to="none",
            remove_unused_columns=False, label_names=["labels"],
        ),
    )
    result = trainer.train()
    losses = [log["loss"] for log in trainer.state.log_history if "loss" in log]
    if not all(math.isfinite(loss) for loss in [*losses, result.training_loss]):
        raise RuntimeError("Training returned a non-finite loss")
    if not any(torch.count_nonzero(weight).item() for weight in weights):
        raise RuntimeError("Training did not update LoRA weights")

    tokens = sum(len(example["input_ids"]) for example in examples)
    result.metrics["input_tokens"] = tokens
    result.metrics["input_tokens_per_second"] = tokens / result.metrics["train_runtime"]
    result.metrics["peak_vram_reserved_gib"] = round(torch.cuda.max_memory_reserved() / 2**30, 2)
    trainer.save_model(mode)
    tokenizer.save_pretrained(mode)
    trainer.save_metrics(mode, result.metrics)
    print(result.metrics)


def verify(loader, torch):
    from peft import PeftModel
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained("pilot")
    model = PeftModel.from_pretrained(load_base(loader, torch.bfloat16), "pilot")
    loader.for_inference(model)
    prompt = [{"role": "user", "content": "Répondez uniquement par le mot Bonjour."}]
    ids = torch.tensor([render(tokenizer, prompt, True)], device=model.device)
    with torch.inference_mode():
        output = model.generate(
            input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=64,
            do_sample=False, eos_token_id=CHAT_END, pad_token_id=PAD,
        )
    answer = output[0, ids.shape[1]:].tolist()
    if not answer or answer[-1] != CHAT_END:
        raise RuntimeError("Reloaded adapter did not generate <|im_end|> within 64 tokens")
    print("Adapter reloaded and stopped correctly:", tokenizer.decode(answer))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "smoke", "pilot", "verify"])
    parser.add_argument("--dataset", type=Path, default=Path("sft.jsonl"))
    args = parser.parse_args()
    if args.mode == "check":
        prepare_examples(args.dataset)
        return

    from unsloth import FastLanguageModel
    import torch

    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        parser.exit(1, "An NVIDIA CUDA GPU with BF16 support is required.\n")
    if args.mode == "verify":
        verify(FastLanguageModel, torch)
    else:
        train(args.mode, args.dataset, FastLanguageModel, torch)


if __name__ == "__main__":
    main()
