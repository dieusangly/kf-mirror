# Tax Law Pilot 2 · private RunPod runbook

The owner runs **1 and 2 on one private pod**. Stop billing before offline grading. **3 is for a new private pod after selection**, with the sealed evaluator. [Plan and rights](../../../doc/tax-law-pilot-2-training-plan.md#rights-confirmation) · [T4 manifest](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/manifest.json)

## Before either rental

For each rental, including retries, open a fresh private download directory (mode 0700) in a local terminal. Use `artifacts/reasoning-foundry/tax-law-pilot-2/YYYYMMDD-t5-finetune-001/` for validation and increment the suffix for retries. For test inference, work only under seal. Set `REPO` to the absolute checkout path and copy the [run record](../run-details-example.txt) before renting.

```bash
(
  set -eu
  umask 077
  test ! -e run-details.txt
  cp "$REPO/scripts/gpu-training/run-details-example.txt" run-details.txt
)
```

1. Check the live regional quote and previous charges, including storage, setup, transfers and retries. See the [Pilot 2 cost records](../../../doc/tax-law-pilot-2-training-plan.md#time-cost-and-artifact-paths). Set an alarm before the shutdown deadline and leave time to download.
2. Use the RunPod website, private Secure Cloud on demand, **one A40 48 GB**. Choose a JupyterLab image with Python 3.12, venv and a CUDA 13.0 compatible driver. Use the same image for both rentals. Configure a **50 GB container disk and 60 GB pod-local volume disk**, as used for both Pilot 2 pods. Avoid shared or persistent network volumes. Use authenticated JupyterLab only. Keep the terminal attended at cost confirmation prompts.
3. In JupyterLab create a clean `/workspace/pilot2` and upload the following files with the exact names and subdirectories. Keep all other material local. Open a terminal. The commands install the [pinned packages](requirements.txt) in a private venv, check tool hashes and capture the runtime.

| Rental | Upload under `/workspace/pilot2/` |
| --- | --- |
| Both | `common.py`, `generate.py`, `run.sh`, `requirements.txt`, `tools.sha256` from this folder |
| T5.2 only | `train.py` and **only** [train/train.jsonl](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/train/train.jsonl) and [validation/validation.jsonl](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/validation/validation.jsonl) from T4 |
| T5.3 only | The five files under `test-input/` specified in step 3. No training or validation data. |

**Cost estimates.** At smoke, estimate training time as 2,296,098 / observed training tokens per second, plus scoring, reloads and transfer time. Add 525 × smoke seconds per answer. After the first batch of either generation run, multiply remaining answers by elapsed batch seconds / completed answers. Convert seconds to hours and multiply by the all-in hourly rate, adding remaining fixed charges. Monitor actual throughput, storage and billing throughout. If the projected time or cost is unacceptable, interrupt, preserve partial results privately and terminate the pod.

## 1 · Smoke and train both trials

```bash
cd /workspace/pilot2 && bash run.sh train
```

Compare the printed file hashes with the `files` entries in the [T4 manifest](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/manifest.json). Expect **300 train** (622–2,786 tokens) and **75 validation** (847–3,809). The script checks the pinned tokenizer and template, the complete decoded targets and the 4,096-token total limit. A disposable smoke adapter uses the shortest and longest training rows. It scores the validation extremes, checks loss and weight updates, reloads, verifies termination and times three validation prompts. Check peak memory and estimated cost, then type `TRAIN` once. There is no grading break.

Each trial reloads `Qwen/Qwen3.5-9B` at `c202236235762e1c871ad0ccb60c8ee5ba337b9a` with a fresh BF16 PEFT LoRA, AdamW and constant schedule. Rank and alpha 16, dropout 0, seed 3407, microbatch 1, accumulation 2, 150 updates per epoch, no packing. Only train rows update weights. Compare initial and epoch-order hashes in `results/training.json`. Check `results/checkpoints/{5e-5,1e-4}/` for `steps.jsonl`, `metrics.json` and `epoch-1` through `epoch-3`. Expect token-weighted validation loss and exact next-token accuracy before and after each epoch, including the answer terminator. Keep every adapter. If training fails, preserve logs and partial checkpoints. The command refuses to overwrite trials.

## 2 · Generate validation answers on the same pod

After the trainer exits and both trials succeed, run immediately.

```bash
cd /workspace/pilot2 && bash run.sh validation
```

The runner verifies all six adapter pairs, loads the base once and reloads a clean base for each adapter. IDs `v001`–`v075` follow validation file order. Only user prompts enter generation. Expect **525 unique pairs** (75 base and 450 adapter). Download, verify and terminate before selection.

**Both generation commands** use greedy decoding in batches of three, thinking disabled, no truncation. Each prompt must fit 16,384 tokens with 4,096 new tokens reserved. Length includes the stop token when present. A `length` stop marks a cap hit. At the first committed batch, review estimated remaining time and cost and type `CONTINUE`. Rerun the same generation command after interruption. It checks hashes, discards only an unfinished final line and fills missing pairs. Never run two writers. On a mismatch or duplicate, preserve the files and investigate before continuing. Never rerun training to resume generation.

## 3 · After selection only, on a separate private pod

Freeze the checkpoint and settings **before opening test inputs**. In the sealed workspace, prepare exactly these five files. Send no `test.jsonl`, references, rubrics, mappings, packets, reserves, other adapters or prior results. Inspect prompt content under seal. Schema checks alone cannot detect an answer embedded in user text.

- `test-input/selection.json` contains only `checkpoint` (for example `5e-5/epoch-2`), `adapter_sha256` (that key's value in `generation.json` → `models`) and `settings_sha256` from the same file. The adapter hash binds both filenames and their SHA-256 values.
- `test-input/adapter/adapter_config.json` and `test-input/adapter/adapter_model.safetensors` are the selected pair.
- `test-input/prompts.jsonl` contains 100 unique records shaped like `{"id":"0123456789abcdef0123456789abcdef","prompt":[{"role":"user","content":"…"}]}`. Use independent random 32-character lowercase hex IDs. Include only questions, facts and permitted evidence. Verify rendered lengths under seal with `common.Chat(...).prompt`.
- `test-input/prompts.sha256` contains just the verified hex digest of the prompt file. Keep the ID map sealed.

```bash
cd /workspace/pilot2 && bash run.sh test
```

Expect **200 unique pairs** (100 base and 100 selected). Return the archive and checksum **directly to the sealed workspace**. Keep the test record and case-level outputs there.

## Download, verify and shut down each pod

After the final count, download `pilot2-validation.tar.gz` or `pilot2-test.tar.gz` and its matching `.sha256` from JupyterLab. Save both files in the prepared local directory with mode 0600. Enter the archive checksum from the pod terminal in **Return tar SHA-256** and compare it with the sidecar. For individual uploads, use **Input verification** for file checks and mark **Input tar SHA-256** as None. From that directory, keep `REPO` set and point `QWEN_FILES` to the pinned local tokenizer folder. Use `SPLIT=validation` and `INPUTS` pointing to the T4 export root, or under seal `SPLIT=test` and `INPUTS` pointing to the prepared `test-input` directory. When verifying an older run, set `TOOL_PINS` to the independently retained original `tools.sha256` used for that rental.

```bash
(
  set -eu
  umask 077
  test -f run-details.txt
  archive="pilot2-${SPLIT}.tar.gz"
  sha256sum -c "$archive.sha256"
  test ! -e results
  tar -xzf "$archive"
  (cd results && sha256sum --quiet -c SHA256SUMS)
  cmp results/tools.sha256 "${TOOL_PINS:-$REPO/scripts/gpu-training/tax-law-pilot-2/tools.sha256}"
  (cd results/tools && sha256sum --quiet --ignore-missing -c ../tools.sha256)
  "$REPO/.venv/bin/python" -B "$REPO/scripts/gpu-training/tax-law-pilot-2/generate.py" "$SPLIT" --verify results \
    --inputs "$INPUTS" --qwen-files "$QWEN_FILES"
  sha256sum results/SHA256SUMS
)
```

Copy the checksum of `results/SHA256SUMS` into **Results inventory SHA-256**. Confirm the adapter pairs and metrics for T5.2, plus `answers.jsonl`, `generation.json`, logs and runtime for each rental. Keep the checksummed results unchanged. After verification remove remote inputs, outputs, archives and caches, empty JupyterLab trash and **terminate** the pod in the [console](https://docs.runpod.io/pods/manage-pods). Confirm deletion and no leftover [storage](https://docs.runpod.io/pods/storage/types). Stopped pods can still incur disk charges.

Complete `run-details.txt` from the logs and [billing history](https://docs.runpod.io/accounts-billing/billing#view-spending-history) or balance readings. In **Provider, region**, enter RunPod and add the region if known. Enter the amount in **Total USD** and the billing report or opening and closing balances in **Source**. Track cumulative spending across rentals against the pilot budget.

## T5.1 local replay

From the repository root, use `QWEN_FILES=.cache/tax-law/local-inference-runtime/qwen-c2022362` or an equivalent pinned folder. The first check reads only the two private splits and their manifests. Tests use synthetic records, tensors and adapter bytes. Neither command loads model weights.

```bash
export QWEN_FILES="$PWD/.cache/tax-law/local-inference-runtime/qwen-c2022362"
.venv/bin/python -B scripts/gpu-training/tax-law-pilot-2/common.py \
  artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001 "$QWEN_FILES"
.venv/bin/python -B scripts/gpu-training/tax-law-pilot-2/test_pilot.py -v
```

Local replay checks the inputs and scripts. For measured GPU performance, costs and evaluation results, see the [Pilot 2 training plan](../../../doc/tax-law-pilot-2-training-plan.md).
