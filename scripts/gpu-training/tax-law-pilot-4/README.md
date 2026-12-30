# Tax Law Pilot 4 · private RunPod runbook

Both rentals finished on 30 December 2026. See the [results](../../../doc/tax-law-pilot-4-training-plan.md#t5-test-results) and [rental records](../../../doc/tax-law-pilot-4-training-plan.md#rental-records). Use the local replay instructions to verify the completed pilot without renting a pod.

- [T4 training and validation](#t4-training-and-validation) · [Local replay](#local-replay)
- [T5 sealed inference](#t5-sealed-inference) · [Evaluator replay](#evaluator-replay)

For each rental, use a fresh private pod and a new [run record](../run-details-example.txt). Record the billed amount and source when available. If using opening and closing balances, label the difference as an estimate.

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
  cp scripts/gpu-training/run-details-example.txt "$out/run-details.txt"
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

Upload **only** [pilot4-t4.tar](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001/pilot4-t4.tar) into that empty directory through the private file browser. Use the same pod throughout. Inspect logs from the terminal. Opening files in JupyterLab can create `.ipynb_checkpoints` entries that fail return verification.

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

After local verification passes, or after saving diagnostics and checkpoints for a failed run, close the kernels and all but one terminal. In the **RunPod terminal**, delete the pilot directory, including caches, inputs, outputs and archives.

```sh
cd /workspace && rm -rf -- /workspace/pilot4
```

Close the terminal and empty the remote trash. **Terminate** the pod, remove any remaining rental storage and confirm no compute or storage remains billable.

Complete the local `run-details.txt` from step 1, including smoke results, both archive hashes, the results inventory hash, **Total USD** and **Source**. Keep the verified return and completed record together for offline evaluation.

### Local replay

From the repository root, run `.venv/bin/python -IB scripts/gpu-training/tax-law-pilot-4/prepare.py` with the project Python 3.12 environment and private Pilot 4 artifacts. This CPU-only check leaves the rental directory untouched.

[prepare.py](prepare.py) replays T3, rebuilds the upload in a temporary directory, compares it byte for byte with the [frozen package](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001/checks.json) and runs the [offline tests](test_pilot.py). Follow the [validation replay](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/README.md#read-only-replay) to verify the extracted return, grades and paired results.

## T5 sealed inference

After T4 passes, use one new private RunPod pod to generate exactly 100 ordered answers with D epoch 2. Upload only the verified [pilot4-t5.tar](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-preparation-001/pilot4-t5.tar). Keep references, mappings, historical answers and grading materials with the evaluator. Avoid previews, notebooks and chat for individual records. Stop on any mismatch. [Standing authorization](../../../doc/tax-law-pilot-4-training-plan.md#rights-confirmation)

### 1 · Arrange the sealed transfer

The evaluator runs this Bash block from the repository root on the private workstation, outside file sync. Use a fresh suffix if the return path exists. Give the owner only the verified input archive and its digest. Agree on an authenticated transfer directly into the evaluator’s sealed folder before renting.

```bash
(
  set -euo pipefail
  umask 077
  pilot="$PWD/artifacts/reasoning-foundry/tax-law-pilot-4"
  prep="$pilot/20261230-t5-preparation-001"
  (cd "$prep"
   echo '33ef30ae38712af005b38ef79a554f548573680923b95874411e2a8e67684a12  SHA256SUMS' | sha256sum --strict -c -
   sha256sum --strict --quiet -c SHA256SUMS
   sha256sum --strict -c pilot4-t5.tar.sha256)
  .venv/bin/python -B "$prep/input/inference.py" check
  out="$pilot/$(date +%Y%m%d)-t5-return-001"
  mkdir -m 700 "$out" "$out/sealed-evaluation"
  cp scripts/gpu-training/run-details-example.txt "$out/run-details.txt"
  printf 'Upload only %s\nEvaluator destination %s\n' "$prep/pilot4-t5.tar" "$out/sealed-evaluation"
)
```

Record the quote, opening balance, pod ID, region and start time. Use one A40 48 GB on Secure Cloud with Python 3.12 and venv, a CUDA 13.0-compatible driver, Bash, GNU tools and `flock`. Allow 50 GB container disk and 60 GB disposable pod-local storage. Use authenticated access and avoid shared volumes, persistent network disks and public file links. Keep the pod attended.

### 2 · Verify and run on the new pod

In the pod terminal, check `nvidia-smi`, `python3.12 --version` and `df -h /workspace`. Create an empty directory with `mkdir -m 700 /workspace/pilot4-t5` and transfer only `pilot4-t5.tar` into it. Run the following in Bash.

```bash
(
  set -euo pipefail
  umask 077
  cd /workspace/pilot4-t5
  echo '648be87dd57c7fb7106d987279dbfb5b2db6621ef5941d29e1e960591a42320a  pilot4-t5.tar' | sha256sum --strict -c -
  test ! -e input && test ! -L input || exit 1
  tar -xf pilot4-t5.tar
  (cd input && sha256sum --strict -c SHA256SUMS)
  bash input/inference.sh
)
```

The wrapper verifies the dependency lock, runtime, adapter and [frozen T4 settings](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/pins.json). It loads `Qwen/Qwen3.5-9B` at `c202236235762e1c871ad0ccb60c8ee5ba337b9a` and generates only D’s test answers. It uses BF16, SDPA, seed 3407, greedy decoding, thinking off, one beam, repetition penalty 1 and at most 4,096 new tokens within 16,384. Expect 33 left-padded batches of three and one final prompt in the imported order. Keep capped answers.

Resume only after a generation interruption and after the writer exits. Recheck the archive checksum and compare the extracted files using `tar -df pilot4-t5.tar`. If both pass and neither a results inventory nor a return archive exists, rerun `bash input/inference.sh` in the same directory. The wrapper validates committed records, drops only an unfinished final fragment and restores original batch padding. On any failed check, preserve partial evidence with the evaluator, mark the rental incomplete and proceed to cleanup.

### 3 · Return directly to the evaluator

Wait for the verifier to confirm all 100 ordered D answers. Record the SHA-256 values for the archive and `results/SHA256SUMS` directly from the pod terminal. Transfer only `pilot4-answers.tar.gz` and its `.sha256` sidecar into the evaluator’s sealed folder over authenticated SSH or an authenticated download on the evaluator workstation.

The evaluator runs this Bash block from the local repository root before cleanup. Enter the absolute sealed directory from step 1 and the two terminal digests.

```bash
(
  set -euo pipefail
  umask 077
  repo="$PWD"
  prep="$repo/artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-preparation-001"
  (cd "$prep"
   echo '33ef30ae38712af005b38ef79a554f548573680923b95874411e2a8e67684a12  SHA256SUMS' | sha256sum --strict -c -
   sha256sum --strict --quiet -c SHA256SUMS)
  read -r -p 'Sealed destination > ' dest
  cd -- "${dest:?}"
  test -f ../run-details.txt
  chmod 600 pilot4-answers.tar.gz pilot4-answers.tar.gz.sha256
  read -r -p 'Pod archive SHA-256 > ' pin
  read -r -p 'Pod results inventory SHA-256 > ' sums
  [[ $pin =~ ^[0-9a-f]{64}$ && $sums =~ ^[0-9a-f]{64}$ ]]
  "$repo/.venv/bin/python" -B "$prep/input/inference.py" download --sha256 "$pin"
  (cd results
   printf '%s  SHA256SUMS\n' "$sums" | sha256sum --strict -c -
   sha256sum --strict --quiet -c SHA256SUMS)
)
```

Require a local pass for both digests, the sidecar, archive contents, extracted checksums, frozen input, runtime, logs, manifest and all 100 ordered answers. Retry a damaged download into a fresh sealed folder. The evaluator shares only aggregate confirmation with the owner and keeps grading under seal.

### 4 · Terminate and record actual cost

Stop the run processes and remove `/workspace/pilot4-t5`, including the inputs, outputs, archives and cache. Clear the trash and remove any other rental copies. **Terminate** the pod, verify that compute and storage billing have ended, and record anything unconfirmed.

Complete `run-details.txt` alongside `sealed-evaluation/`. Include both archive hashes, the results inventory hash, answer and cap counts, and generation time. Mark smoke as inapplicable. Keep the verified return under seal for evaluation.

### Evaluator replay

Run these checks from the repository root with the private artifacts in place. The first command rebuilds the T5 package in a temporary directory. The second verifies the retained extraction using the packaged verifier.

```bash
(
  set -euo pipefail
  py="$PWD/.venv/bin/python"
  pilot="$PWD/artifacts/reasoning-foundry/tax-law-pilot-4"
  prep="$pilot/20261230-t5-preparation-001"
  "$py" -IB "$prep/replay.py"
  cd "$pilot/20261230-t5-return-001/sealed-evaluation"
  "$py" -B "$prep/input/inference.py" verify
)
```

Follow the [sealed evaluation replay](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-evaluation-001/sealed-evaluation/README.md) to verify the frozen grades and reproduce the paired results.
