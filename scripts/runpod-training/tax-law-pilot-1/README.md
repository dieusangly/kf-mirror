# Tax Law Pilot 1 · RunPod training

Train a BF16 LoRA adapter for Qwen3.5-9B using the [12-example T4 export](../../../artifacts/reasoning-foundry/tax-law/20261214-t4-export-001/sft.jsonl). Pilot 1 checks the training pipeline and adapter reload. [Pilot 1 training plan](../../../doc/tax-law-pilot-1-training-plan.md#student-sft-contract)

Completed 15 December 2026 · [Run record](../../../artifacts/reasoning-foundry/tax-law/20261215-t5-finetune-001/run-details.txt) · [Installed packages](../../../artifacts/reasoning-foundry/tax-law/20261215-t5-finetune-001/requirements-runpod.txt)

## 1. Deploy the Pod

Choose **Secure Cloud → On-Demand → 1 × A40 48 GB** in Europe. Use the **Runpod PyTorch** template with **JupyterLab**, and select **Volume disk (Legacy), 60 GB** under Persistent storage. Confirm the price fits the approved **USD 10 total cap**. Use **Connect → JupyterLab (8888) → Terminal**. [Runpod storage options](https://docs.runpod.io/pods/storage/types)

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

Upload `train.py`, `run-details-example.txt`, and the T4 `sft.jsonl` to that directory using JupyterLab. Keep the development and sealed benchmark files local. Copy the example to `run-details.txt` and fill in the Pod ID, datacenter, image tag, and pricing from the console.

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

Fill in the results in `run-details.txt`, then package the outputs:

```bash
tar -czf tax-law-t5-results.tar.gz \
  pilot smoke train.py run-details.txt smoke.log pilot.log verify.log \
  gpu.txt requirements-runpod.txt
sha256sum tax-law-t5-results.tar.gz
```

Download the archive, compare its checksum locally, and confirm it contains `pilot/adapter_model.safetensors` and `pilot/adapter_config.json`. Then terminate the Pod. After termination, fill the billing section in your local `run-details.txt` using [Runpod Billing Explorer](https://docs.runpod.io/accounts-billing/billing#view-spending-history). Once the checksum matches, you can retain the extracted results folder.
