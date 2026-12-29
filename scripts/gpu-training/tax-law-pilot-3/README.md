# Tax Law Pilot 3 · private RunPod runbook

Use a separate private pod and a fresh local [run record](../run-details-example.txt) for each rental. Both stages finished on 28 December 2026.

- [T4 training and validation](#t4-training-and-validation) · [Validation results](../../../doc/tax-law-pilot-3-training-plan.md#validation-results) · [Local replay](#local-replay)
- [T5 sealed inference](#t5-sealed-inference) · [Sealed results and replay](../../../doc/tax-law-pilot-3-training-plan.md#t5--sealed-evaluation)

## T4 training and validation

Use a private JupyterLab pod. Keep T5 materials in the evaluator’s workspace. [Training plan and rights](../../../doc/tax-law-pilot-3-training-plan.md#rights-confirmation)

### 1 · Local preflight before rental

Run from the repository root in your local Bash or Zsh terminal. Use the actual rental date. For a retry, increment the final directory number. Check the live quote and set a shutdown alarm with time for downloads.

```bash
(
  set -euo pipefail
  umask 077
  repo="$PWD"
  pilot="$repo/artifacts/reasoning-foundry/tax-law-pilot-3"
  t4="$pilot/20261228-t4-training-001"
  out="$pilot/$(date +%Y%m%d)-t4-validation-001"
  (
    cd "$t4"
    echo '47e932a4b25fa680fe8434f4d9eb09bfa3cde947841b1070e93815b16b69708a  SHA256SUMS' | sha256sum -c -
    sha256sum --strict --quiet -c SHA256SUMS
  )
  mkdir -m 700 "$out"
  cp "$repo/scripts/gpu-training/run-details-example.txt" "$out/run-details.txt"
  printf 'Upload only %s\nSave downloads in %s\n' "$t4/pilot3-t4.tar" "$out"
)
```

### 2 · Private pod and GPU smoke

Use one **A40 48 GB** on private Secure Cloud, on demand. Choose a JupyterLab image with Python 3.12, venv and a CUDA 13.0 compatible driver. Select a 50 GB container disk and 60 GB pod-local volume. Use authenticated JupyterLab only, with no shared or network volume. Allow time for transfers and attend both prompts. In a JupyterLab terminal create the empty working directory.

```bash
umask 077
mkdir -m 700 /workspace/pilot3
```

In the file browser open `/workspace/pilot3` and upload **only** [pilot3-t4.tar](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-training-001/pilot3-t4.tar). Keep the surrounding directories, audit records, mappings, qualification packets and reserves local. Run in the pod terminal.

```bash
(
  set -euo pipefail
  umask 077
  cd /workspace/pilot3
  echo '383ceb02883f16219a6839796766d953bad63cf55da58e06122c90038dd24ac5  pilot3-t4.tar' | sha256sum -c -
  test ! -e input
  tar -xf pilot3-t4.tar
  (cd input && sha256sum --strict -c SHA256SUMS)
  python3.12 --version
  nvidia-smi
  bash input/run.sh train
)
```

Enter the verified training archive digest in **Input tar SHA-256**. For T4 replay, end both tar hashes with a period. Check the pinned installation, 300/600/75 rows, disposable update on the training extremes, validation extremes, finite loss, changed weights, reload, chat stop, peak memory and three timed prompts. Estimate seconds as 2,319,180 divided by observed input tokens/s plus 300 times seconds/answer. Add setup, scoring, reloads and downloads. Recheck projected charges and shutdown time. Type **TRAIN** only after smoke passes.

Check the base and A scores, matching initial adapter hashes for B and C, two checkpoints per trial, and validation loss and accuracy. Compare the recorded token and update counts with the [expected work](#expected-work).

### 3 · Validation on the same pod

After both trials finish, run the following in the pod terminal.

```bash
cd /workspace/pilot3 && bash input/run.sh validation
```

At the first batch, update cost and time from the remaining count and measured seconds/answer. Type **CONTINUE**. Expect 300 answers, 75 per model. After interruption, rerun only this validation command with no other writer. On mismatches or failed training, preserve partial logs and checkpoints privately and terminate the rental. Never overwrite a trial.

### 4 · Download and verify locally

Wait for the pod verifier to pass. Copy the archive checksum from the pod terminal into **Return tar SHA-256**. In JupyterLab, right-click and **Download** both `pilot3-validation.tar.gz` and `pilot3-validation.tar.gz.sha256` from `/workspace/pilot3` into the private directory printed by step 1. Run the following from the repository root in a **local** terminal. Paste the full download directory path and the 64 hex digits from the pod at the prompts.

```bash
(
  set -euo pipefail
  umask 077
  repo="$PWD"
  t4="$repo/artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-training-001"
  printf 'Local download directory > '
  IFS= read -r download_dir
  cd -- "${download_dir:?Enter the download directory printed by step 1}"
  chmod 600 pilot3-validation.tar.gz pilot3-validation.tar.gz.sha256
  printf 'Pod SHA-256 > '
  IFS= read -r pin
  (cd "$t4" && sha256sum --strict --quiet -c SHA256SUMS)
  "$repo/.venv/bin/python" -B "$t4/input/verify.py" --download pilot3-validation.tar.gz --sha256 "$pin"
  (cd results && sha256sum --strict --quiet -c SHA256SUMS)
  sha256sum results/SHA256SUMS
)
```

Copy the checksum of `results/SHA256SUMS` into **Results inventory SHA-256**. Require a local pass for the terminal and file hashes, runtime, logs, scores, steps, four adapter pairs and 300 unique answers. Preserve `results/` unchanged. Retry a damaged transfer before cleanup. If verification remains blocked, retain private copies and diagnostics, mark the run incomplete and end billing.

### 5 · Terminate and record actual cost

After verified download, close pod terminals and kernels, delete the dedicated `/workspace/pilot3` folder including caches and archives in JupyterLab and empty its trash. In the RunPod console choose **Terminate** for this pod and confirm deletion. Verify no remaining pod or storage charges are accruing. Stopping alone can leave billable disks.

Complete `run-details.txt` from the logs and billing history or balance readings. Enter the amount in **Total USD** and the billing report or opening and closing balances in **Source**. Keep both archive hashes in the record for replay. Hand the verified local directory and record to offline T4 evaluation for blind grading and freezing. Keep T5 closed until the T4 gate passes.

### Expected work

[Checks and order hashes](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-training-001/checks.json) count full unpadded sequences and supervised targets including the end token. Training totals exclude the disposable smoke update, scoring and generation.

| Split | Rows | Input / pass | Supervised / pass | Updates / epoch | Input / 2 epochs | Supervised / 2 epochs | Total updates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B | 300 | 409,215 | 65,200 | 150 | 818,430 | 130,400 | 300 |
| C | 600 | 750,375 | 138,617 | 300 | 1,500,750 | 277,234 | 600 |
| Validation | 75 | 94,544 | 21,067 | 0 | — | — | 0 |

[Training](train.py) starts each trial from `Qwen/Qwen3.5-9B` at revision `c202236235762e1c871ad0ccb60c8ee5ba337b9a`, checking the same initial LoRA bytes and zero B matrices. BF16, SDPA, gradient checkpointing, rank and alpha 16, dropout 0, no bias, attention q/k/v/o and MLP gate/up/down projections, seed 3407, AdamW with zero decay, constant 1e-4 for two epochs, gradient norm cap 1, microbatch 1 and accumulation 2. No packing. Each epoch shuffles its own row indices using seed + epoch. Loss is weighted by supervised tokens. Scores cover base and A, plus B and C before training and after each epoch. Accuracy measures exact next-token matches.

Training and validation scoring allow **4,096 total tokens** per full row, including the answer and end token. The longest frozen training row is 2,888 tokens and the longest validation row is 2,763. All fit without truncation.

[Generation](generate.py) uses the same 75 validation user prompts for each model, in file order.

| Model | Checkpoint |
| --- | --- |
| Base | Pinned Qwen3.5-9B without an adapter |
| A | Pilot 2's selected adapter, trained on the original 300 cases |
| B | Pilot 3 epoch-2 adapter, trained on those same 300 cases with enriched answers |
| C | Pilot 3 epoch-2 adapter, trained on B's 300 rows plus 300 new cases |

All four use greedy decoding, batch 3, left padding, thinking off, one beam, no repetition penalty and the same **4,096 new-token cap** within a 16,384-token context. A length stop records a cap hit. Length includes the terminator when present. A restart validates committed lines and restores the original batch composition, discarding only a final fragment without a newline.

[Offline verification](verify.py) checks the terminal digest, sidecar, allowed return files, every checksum, input inventory, runtime, logs, [scores and step counts](audit.py), all four checkpoint pairs, the generation plan and 300 unique model–prompt pairs. It re-decodes generated token IDs and checks stop reasons. It never runs downloaded code. Keep the verified results immutable for offline blind grading.

### Local replay

From the repository root, use the project Python 3.12 environment and `pdftotext`. These checks reproduce the training package without loading Qwen. The [private T4 replay](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/README.md) verifies the retained results and grades.

```bash
set -e
tools=scripts/gpu-training/tax-law-pilot-3
bash -n "$tools/run.sh"
.venv/bin/python -B "$tools/test_pilot.py" -v
.venv/bin/python -B "$tools/prepare.py"
```

[prepare.py](prepare.py) verifies the anchored T3 inventory and runs its private replay, including the evaluator aggregate. It verifies T1's selected adapter, tokenizer, template, [direct pins](requirements.txt), [full runtime](runtime.lock) and archived scripts. It rebuilds from an explicit list in a temporary private directory and compares the entire [handoff](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-training-001/SHA256SUMS) byte for byte. Only initial creation uses `--build`, which refuses to replace an existing run. Preserve the frozen input directory for offline verification.

## T5 sealed inference

The original return archive was removed after verification. Its sidecar, run record and verified contents remain under seal.

Start only after T4 passes and the comparison settings are frozen. Use a **fresh private pod**. The only upload is [pilot3-t5.tar](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-inference-001/pilot3-t5.tar). It contains the inference runtime, tokenizer and template, three adapter pairs, checksums and 100 shuffled user prompts with random IDs. Keep the evaluator directories, mappings, references, review materials, reserves and all T4 data local. Save downloads directly under seal. [Rights](../../../doc/tax-law-pilot-3-training-plan.md#rights-confirmation) · [Preparation checks](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-inference-001/checks.json)

### 1 · Sealed preflight before rental

From the repository root in Bash or Zsh, check the frozen files and create a private destination. Increment the final attempt number for a retry. Configure the browser to ask where to save each download. Keep the destination outside cloud sync.

```bash
(
  set -euo pipefail
  umask 077
  pilot="$PWD/artifacts/reasoning-foundry/tax-law-pilot-3"
  prep="$pilot/20261228-t5-inference-001"
  (
    cd "$prep"
    echo 'ae3fe4e6fae9f08f6f882a61b40f711869f58b478b3247f49066c57396efb85a  SHA256SUMS' | sha256sum -c -
    sha256sum --strict --quiet -c SHA256SUMS
  )
  .venv/bin/python -B "$prep/input/inference.py" check
  run="$pilot/$(date +%Y%m%d)-t5-return-001"
  mkdir -m 700 "$run" "$run/sealed-evaluation"
  out="$run/sealed-evaluation"
  cp "$PWD/scripts/gpu-training/run-details-example.txt" "$out/run-details.txt"
  printf 'Upload only %s\nDownload directly to %s\n' "$prep/pilot3-t5.tar" "$out"
)
```

Expect four model identities, 100 prompts and a maximum length of 1,618. Enter the verified inference archive digest in **Input tar SHA-256**. Stop on any failed check. Check the live quote and set a shutdown alarm with time for downloads.

### 2 · Separate RunPod session

Use one on-demand A40 48 GB on Secure Cloud with authenticated JupyterLab, Python 3.12, venv and a CUDA 13.0 compatible driver. Use a 50 GB container disk and 60 GB pod-local volume. Avoid public endpoints, shared volumes and other workloads. Open a pod terminal.

```bash
umask 077
mkdir -m 700 /workspace/pilot3-t5
```

Upload only the archive printed in step 1 into this empty directory using JupyterLab. In the pod terminal run the following.

```bash
(
  set -euo pipefail
  umask 077
  cd /workspace/pilot3-t5
  echo '1663849e24893f9d2655a25c5392c890c46860d3d3a41284bcbfb36ad718f946  pilot3-t5.tar' | sha256sum -c -
  test ! -e input
  tar -xf pilot3-t5.tar
  (cd input && sha256sum --strict -c SHA256SUMS)
  python3.12 --version
  nvidia-smi
  bash input/inference.sh
)
```

The [runner](inference.sh) checks the runtime, then loads the pinned Qwen base and runs base, A, epoch-2 B and epoch-2 C in that order. Each uses the same prompt order and [T4 settings](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/pins.json). Greedy BF16 decoding uses left-padded batches of three, thinking off and up to 4,096 new tokens in a 16,384-token context. Each model has 33 full batches and one single prompt. Keep length stops as returned.

After the first batch, recheck time and cost against the shutdown alarm. Allow for model reloads and downloads. Type **CONTINUE** to proceed. For an interrupted generation, confirm the prior writer has exited and rerun `cd /workspace/pilot3-t5 && bash input/inference.sh` on the same pod. The frozen generator validates committed rows and restores batch composition. Record interruptions. Never edit answers, change pins or combine attempts.

### 3 · Return directly under seal

Wait for the pod verifier to confirm 4 × 100 answers. Copy the archive checksum from the pod terminal into **Return tar SHA-256**. Download **both** `pilot3-answers.tar.gz` and `pilot3-answers.tar.gz.sha256` from the pod working directory directly to the destination printed in step 1. From the **local repository root**, paste that absolute destination and the terminal digest when prompted.

```bash
(
  set -euo pipefail
  umask 077
  repo="$PWD"
  prep="$repo/artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-inference-001"
  (cd "$prep" &&
    echo 'ae3fe4e6fae9f08f6f882a61b40f711869f58b478b3247f49066c57396efb85a  SHA256SUMS' | sha256sum -c - &&
    sha256sum --strict --quiet -c SHA256SUMS)
  printf 'Sealed download directory > '
  IFS= read -r out
  cd -- "${out:?Enter the sealed destination}"
  test -f run-details.txt
  chmod 600 pilot3-answers.tar.gz pilot3-answers.tar.gz.sha256
  printf 'Pod SHA-256 > '
  IFS= read -r pin
  "$repo/.venv/bin/python" -B "$prep/input/inference.py" download --sha256 "$pin"
  (cd results && sha256sum --strict --quiet -c SHA256SUMS)
  sha256sum results/SHA256SUMS
)
```

Copy the checksum of `results/SHA256SUMS` into **Results inventory SHA-256**. Sealed replay checks both the checksum list and the original archive digest.

The [local verifier](inference.py) checks the terminal digest and sidecar, accepts only the expected files, verifies inventories and runtime, reconstructs the generation plan and checks every model–prompt pair, token decode, stop and timing. It runs only local code. Preserve the archive, sidecar and verified results unchanged. Retry a damaged download before cleanup. If blocked, keep available diagnostics under seal, mark the attempt incomplete and end billing.

### 4 · Cleanup and handoff

Close other terminals and kernels. Delete the dedicated pod directory including caches, archives and results, empty JupyterLab trash, then **terminate** the pod and confirm no storage remains billable. Complete `run-details.txt` under seal using the logs and billing history or balance readings. Enter the amount in **Total USD** and the billing report or opening and closing balances in **Source**. Give the evaluator the local path and terminal digest. Update [Status and Next action](../../../doc/tax-law-pilot-3-training-plan.md#status) with aggregate evidence only. Leave case-level review and grading under seal.

### Evaluator-only package replay

From the repository root, use the project environment and `pdftotext`. The [builder](prepare_inference.py) gates access on T4 replay and pins, replays the sealed T3 export and reproduces the package using the retained mapping. Run without `--build` to preserve the original draw. The tests use synthetic records. None of these commands loads a model.

```bash
tools=scripts/gpu-training/tax-law-pilot-3
bash -n "$tools/inference.sh" &&
  .venv/bin/python -B "$tools/test_inference.py" -v &&
  .venv/bin/python -B "$tools/prepare_inference.py"
```
