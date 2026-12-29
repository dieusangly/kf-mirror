# Tax Law Pilot 4 · private RunPod runbook

## T4 training and validation

Use one private A40 48 GB for a fresh Trial D run and its epoch-2 validation. Keep all data and returns under the private Pilot 4 artifact tree. Stop on any mismatch or hold.

[Training plan and rights](../../../doc/tax-law-pilot-4-training-plan.md#rights-confirmation) · [Fixed settings](../../../doc/tax-law-pilot-4-training-plan.md#t4--fine-tuning-and-validation) · [Local replay](#local-replay)

### 1 · Local preflight before rental

Run once per rental from the repository root in Bash with project Python 3.12. Use the actual rental date and increment the directory suffix for a retry. Compare the printed inventory hash with [Status](../../../doc/tax-law-pilot-4-training-plan.md#status). Keep the printed download path for step 5.

```bash
(
  set -euo pipefail
  umask 077
  pilot="$PWD/artifacts/reasoning-foundry/tax-law-pilot-4"
  prep="$pilot/20261229-t4-preparation-001"
  pin=$(awk -F'`' '/^The \[T4 inventory\]/{print $2}' doc/tax-law-pilot-4-training-plan.md)
  [[ $pin =~ ^[0-9a-f]{64}$ ]]
  (cd "$prep" && printf '%s  SHA256SUMS\n' "$pin" | sha256sum --strict -c - && sha256sum --strict --quiet -c SHA256SUMS)
  .venv/bin/python -IB scripts/gpu-training/tax-law-pilot-4/prepare.py
  out="$pilot/$(date +%Y%m%d)-t4-validation-001"
  mkdir -m 700 "$out"
  cp "$prep/run-details-example.txt" "$out/run-details.txt"
  printf 'Upload only %s\nDownload into %s\n' "$prep/pilot4-t4.tar" "$out"
)
```

### 2 · Prepare the pod

Set the browser to download directly into the private return folder outside cloud sync. Record the quote, opening balance, region, pod ID and start time in `run-details.txt`. Set a shutdown alarm allowing time for downloads. Use private on-demand RunPod Secure Cloud, authenticated JupyterLab, Python 3.12 with venv and a CUDA 13.0-compatible driver. Allow 50 GB container disk and 60 GB disposable pod-local storage. Avoid shared volumes, public endpoints and persistent network storage.

In a fresh pod terminal, confirm one A40 48 GB, Python and disk space before upload.

```bash
(
  set -euo pipefail
  umask 077
  nvidia-smi
  python3.12 --version
  df -h /workspace
  mkdir -m 700 /workspace/pilot4
)
```

Upload **only** [pilot4-t4.tar](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001/pilot4-t4.tar) into that empty directory through the private file browser. Use the same pod throughout.

### 3 · Verify, smoke and train

Run this block in the pod terminal and stay for the **TRAIN** prompt. The wrapper checks the T1 dependency lock and requires one BF16 A40 before loading the pinned Qwen revision.

```bash
(
  set -euo pipefail
  umask 077
  cd /workspace/pilot4
  echo 'b3fb8bd7f0f5eaec01966433ca8c1f13d13c710ce6ee17d0df4886a1bb2a717f  pilot4-t4.tar' | sha256sum --strict -c -
  test ! -e input
  tar -xf pilot4-t4.tar
  (cd input && sha256sum --strict -c SHA256SUMS)
  bash input/run.sh train
)
```

Before typing **TRAIN**, check `results/train.log` and `results/smoke.json` for the following.

- 300 training and 75 validation rows.
- One disposable update on training rows 238 and 4 (685 and 2,840 tokens), with scores on validation rows 1 and 50 (464 and 2,763 tokens).
- Finite losses, changed finite LoRA weights and peak reserved memory below capacity.
- A successful checkpoint reload and three nonempty synthetic replies ending at `im_end`.

The smoke weights are discarded before the prompt. Type **TRAIN** to start D from the same seeded initialization with a fresh optimizer and scheduler. Expect 406,070 input and 62,055 supervised tokens per epoch, 150 updates per epoch and 300 total excluding smoke. Check validation scores before training and after each epoch. Require `results/training.json`, `results/checkpoints/D/{metrics.json,steps.jsonl}` and both `epoch-1/` and `epoch-2/` there, each with `adapter_config.json` and `adapter_model.safetensors`. Never resume or overwrite training.

### 4 · Validate epoch 2

Run `cd /workspace/pilot4 && bash input/run.sh validation` in the same pod terminal. The audit checks both checkpoints, all steps, shuffles, losses and token totals before loading D epoch 2. Expect 25 left-padded batches of three, IDs `v001` through `v075` in imported order. Use greedy decoding, thinking off, one beam, repetition penalty 1 and up to 4,096 new tokens within 16,384. Keep length-capped answers as returned.

At the first batch, check remaining time and charges using seconds per answer. Type **CONTINUE**. If interrupted during generation, ensure no other writer and rerun only the validation command. It checks all committed rows, discards only an unfinished trailing fragment and restores original batches. On a failed check or failed training, save partial logs and checkpoints privately, mark the run incomplete and proceed to cleanup. Do not retry training or change pins.

### 5 · Verify the return locally

Wait for the pod verifier to pass. Copy the printed archive SHA-256 independently from the terminal. Download both `pilot4-validation.tar.gz` and `pilot4-validation.tar.gz.sha256` from `/workspace/pilot4` directly into the private return folder from step 1. Use the local repository root in Bash and paste the absolute folder path and the 64 hex digits when prompted.

```bash
(
  set -euo pipefail
  umask 077
  repo="$PWD"
  prep="$repo/artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001"
  pin=$(awk -F'`' '/^The \[T4 inventory\]/{print $2}' doc/tax-law-pilot-4-training-plan.md)
  [[ $pin =~ ^[0-9a-f]{64}$ ]]
  (cd "$prep" && printf '%s  SHA256SUMS\n' "$pin" | sha256sum --strict -c - && sha256sum --strict --quiet -c SHA256SUMS)
  read -r -p 'Local download directory > ' out
  cd -- "${out:?}"
  test -f run-details.txt
  chmod 600 pilot4-validation.tar.gz pilot4-validation.tar.gz.sha256
  read -r -p 'Pod SHA-256 > ' digest
  [[ $digest =~ ^[0-9a-f]{64}$ ]]
  "$repo/.venv/bin/python" -B "$prep/input/verify.py" --download pilot4-validation.tar.gz --sha256 "$digest"
  (cd results && sha256sum --strict --quiet -c SHA256SUMS)
  sha256sum results/SHA256SUMS
)
```

Require a local pass for the terminal digest, sidecar, member allowlist, extracted hashes, input inventory, runtime, logs, metrics, 300 updates, both adapter pairs and 75 ordered D answers. The verifier checks IDs, prompt token hashes, epoch-2 and settings hashes, decoded text and stops without running downloaded code. Preserve the verified return unchanged. For transfer damage, retry the download before cleanup. If unresolved, preserve diagnostics and mark incomplete.

### 6 · Terminate and record actual cost

Close kernels and terminals. Delete the dedicated remote `/workspace/pilot4` tree including caches, inputs, outputs and archives, then empty remote trash. **Terminate** the pod, remove any remaining rental storage and confirm no compute or storage remains billable. Follow this cleanup on failure too.

Complete the separate local `run-details.txt` from the [T1 template](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001/run-details-example.txt). Replace examples with Pilot 4 T4 values. Record hardware, driver, runtime, model revision, both archive hashes (64 hex digits followed by a period), input and return verification, results inventory hash, smoke, timings, throughput, interruptions, cleanup and termination. Enter actual **Total USD** and **Source** from billing or opening and closing balances. Keep the verified return and completed record together for offline evaluation.

### Local replay

From the repository root, run `.venv/bin/python -IB scripts/gpu-training/tax-law-pilot-4/prepare.py` with the project Python 3.12 environment and private Pilot 4 artifacts. This CPU-only check leaves the rental directory untouched.

[prepare.py](prepare.py) replays T3, rebuilds the upload in a temporary directory, compares it byte for byte with the [frozen package](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001/checks.json) and runs the [offline tests](test_pilot.py). Step 5 uses the packaged copy of [verify.py](verify.py) beside the original inputs.
