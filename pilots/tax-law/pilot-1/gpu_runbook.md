# Tax Law Pilot 1 · RunPod training

[Training plan and results](training_plan.md) · [All pilots](../../README.md#french-tax-law)

Train a BF16 LoRA adapter for Qwen3.5-9B using the [12-example T4 export](../../../artifacts/reasoning-foundry/tax-law/20261214-t4-export-001/sft.jsonl). Pilot 1 checks the training pipeline and adapter reload. [Pilot 1 training plan](training_plan.md#student-sft-contract)

Completed 15 December 2026 · [Run record](../../../artifacts/reasoning-foundry/tax-law/20261215-t5-finetune-001/run-details.txt) · [Installed packages](../../../artifacts/reasoning-foundry/tax-law/20261215-t5-finetune-001/requirements-runpod.txt)

## 1. Prepare the local record and deploy the pod

Before renting, run this from the repository root to create a private directory and [run record](../run-details-example.txt). Increment the final number for another rental on the same day. Keep the record local.

```bash
(
  set -eu
  umask 077
  out="artifacts/reasoning-foundry/tax-law/$(date +%Y%m%d)-t5-finetune-001"
  mkdir -m 700 "$out"
  cp pilots/tax-law/run-details-example.txt "$out/run-details.txt"
  printf 'Download to %s\n' "$PWD/$out"
)
```

Choose **Secure Cloud → On-Demand → 1 × A40 48 GB**. The [original approval](training_plan.md#t5-pilot-gate) covered Europe. Use the **Runpod PyTorch** template with **JupyterLab**, and select **Volume disk (Legacy), 60 GB** under Persistent storage. Confirm the price fits the approved **USD 10 total cap**. Use **Connect → JupyterLab (8888) → Terminal**. [Runpod storage options](https://docs.runpod.io/pods/storage/types)

## 2. Upload and install

In the Pod terminal, run:

```bash
mkdir -p /workspace/tax-law-t5
cd /workspace/tax-law-t5
export HF_HOME="$PWD/hf-cache"
python -m pip install unsloth
python -m pip freeze > requirements-runpod.txt
nvidia-smi > gpu.txt
```

Upload only `train.py` and the T4 `sft.jsonl` to that directory using JupyterLab. Keep the development and sealed benchmark files local.

## 3. Check, train, and verify

Run each command after the previous one succeeds. Keep the same terminal so the model cache is reused.

```bash
set -o pipefail
python -u train.py check
python -u train.py smoke 2>&1 | tee smoke.log
python -u train.py pilot 2>&1 | tee pilot.log
python -u train.py verify 2>&1 | tee verify.log
```

The check compares the export hash and verifies that the loss covers only the reviewed assistant answer and the chat terminator. The smoke test uses the shortest and longest rows. The pilot starts a fresh adapter and processes **19,449 tokens**. Verification reloads the saved adapter and checks that generation stops on `<|im_end|>`. If the smoke test runs out of GPU memory, preserve the 2,048-token limit so every row stays intact.

## 4. Download and record the cost

Package the outputs in the pod terminal.

```bash
tar -czf tax-law-t5-results.tar.gz \
  pilot smoke train.py smoke.log pilot.log verify.log \
  gpu.txt requirements-runpod.txt
sha256sum tax-law-t5-results.tar.gz
```

Enter the checksum of `tax-law-t5-results.tar.gz` from the pod terminal in **Return tar SHA-256**. Mark **Results inventory SHA-256** as None because this run produces no checksum list. Use **Input verification** for the uploaded file checks and mark **Input tar SHA-256** as None. Download the archive to the directory from step 1, compare its checksum locally and confirm it contains `pilot/adapter_model.safetensors` and `pilot/adapter_config.json`. Then terminate the pod and complete the record using the verified logs and [RunPod Billing Explorer](https://docs.runpod.io/accounts-billing/billing#view-spending-history).
