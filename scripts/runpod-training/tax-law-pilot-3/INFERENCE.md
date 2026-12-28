# Tax Law Pilot 3 · T5 private inference

The sealed benchmark is complete. Use the [retained-results replay](../../../doc/tax-law-pilot-3-training-plan.md#t5--sealed-evaluation) to verify it offline. The original return archive was removed after verification. Its sidecar, run record and verified contents remain under seal.

For a new attempt, use a **fresh private pod**. The only upload is [pilot3-t5.tar](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-inference-001/pilot3-t5.tar). It contains the inference runtime, tokenizer and template, three adapter pairs, checksums and 100 shuffled user prompts with random IDs. Keep the evaluator directories, mappings, references, review materials, reserves and all T4 data local. Save downloads directly under seal. [Rights](../../../doc/tax-law-pilot-3-training-plan.md#rights-confirmation) · [Preparation checks](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-inference-001/checks.json)

## 1 · Local preflight before rental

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
  cat > "$out/run-details.txt" <<'RECORD'
Rental ID, region, GPU, VRAM, image, driver, Python, disks and quoted rates =
UTC start, shutdown alarm and projected USD after first batch =
Input tar SHA-256 and verification =
Interruptions, retries, cap hits and exceptions =
Return tar SHA-256 from pod, local verification UTC and 400 answers confirmed =
Remote deletion, trash cleared, termination UTC and remaining storage check =
Elapsed and billed time, billing source, window and checked UTC =
GPU, storage, transfer, other charges and credits in USD =
Actual USD for this attempt and all T5 attempts =
RECORD
  printf 'Upload only %s\nDownload directly to %s\n' "$prep/pilot3-t5.tar" "$out"
)
```

Expect four model identities, 100 prompts and a maximum length of 1,618. Record the quote, region, configuration, UTC start and shutdown alarm in the local run record. Stop on any failed check.

## 2 · Separate RunPod session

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

## 3 · Return directly under seal

Wait for the pod verifier to confirm 4 × 100 answers. Copy the terminal SHA-256 into the local run record. Download **both** `pilot3-answers.tar.gz` and `pilot3-answers.tar.gz.sha256` from the pod working directory directly to the destination printed in step 1. From the **local repository root**, paste that absolute destination and the terminal digest when prompted.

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
)
```

The [local verifier](inference.py) checks the terminal digest and sidecar, accepts only the expected files, verifies inventories and runtime, reconstructs the generation plan and checks every model–prompt pair, token decode, stop and timing. It runs only local code. Preserve the archive, sidecar and verified results unchanged. Retry a damaged download before cleanup. If blocked, keep available diagnostics under seal, mark the attempt incomplete and end billing.

## 4 · Cleanup and handoff

Close other terminals and kernels. Delete the dedicated pod directory including caches, archives and results, empty JupyterLab trash, then **terminate** the pod and confirm no storage remains billable. Record cleanup and actual charges, including retries. Mark unavailable details explicitly. Keep the run record with the sealed return. Give the evaluator the local path and terminal digest. Update [Status and Next action](../../../doc/tax-law-pilot-3-training-plan.md#status) with aggregate evidence only. Leave case-level review and grading under seal.

## Evaluator-only package replay

From the repository root, use the project environment and `pdftotext`. The [builder](prepare_inference.py) gates access on T4 replay and pins, replays the sealed T3 export and reproduces the package using the retained mapping. Run without `--build` to preserve the original draw. The tests use synthetic records. None of these commands loads a model.

```bash
tools=scripts/runpod-training/tax-law-pilot-3
bash -n "$tools/inference.sh" &&
  .venv/bin/python -B "$tools/test_inference.py" -v &&
  .venv/bin/python -B "$tools/prepare_inference.py"
```
