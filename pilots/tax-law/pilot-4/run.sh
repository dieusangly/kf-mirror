#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
[[ $# == 1 ]] || exit 2
case "$1" in
  train) [[ ! -e results && ! -L results ]] || { echo "Existing run. Never resume training."; exit 1; } ;;
  validation) [[ -s results/training.json && ! -e pilot4-validation.tar.gz && ! -e results/SHA256SUMS ]] || { echo "Need completed D and no finalized results."; exit 1; } ;;
  *) echo "Use bash input/run.sh train|validation" >&2; exit 2 ;;
esac
export HF_HOME="$PWD/hf-cache" HF_HUB_DISABLE_TELEMETRY=1 PYTHONHASHSEED=3407
export TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1
(cd input && sha256sum --strict -c SHA256SUMS)
mkdir -p results
if [[ $1 == train ]]; then cp input/SHA256SUMS results/input.sha256; fi
cmp input/SHA256SUMS results/input.sha256
py=.venv/bin/python
if [[ ! -f .venv/ready ]]; then
  python3.12 -m venv .venv
  "$py" -m pip install --no-cache-dir -r input/requirements.txt -r input/runtime.lock
  touch .venv/ready
fi
"$py" -m pip check
"$py" -m pip freeze > runtime.txt
cmp input/runtime.lock runtime.txt
if [[ $1 == train ]]; then cp runtime.txt results/; fi
cmp results/runtime.txt runtime.txt
nvidia-smi > "results/gpu-$1.txt"
"$py" -c 'import sys, torch; print(sys.version, torch.__version__, torch.version.cuda)
if sys.version_info[:2] != (3, 12) or torch.version.cuda != "13.0": sys.exit("Expected PyTorch with CUDA 13.0")' | tee "results/runtime-$1.log"
if [[ $1 == train ]]; then
  "$py" -u input/train.py 2>&1 | tee -a results/train.log
  exit 0
fi
"$py" -u input/generate.py 2>&1 | tee -a results/validation.log
(
  cd results
  find . -type f ! -name SHA256SUMS -printf '%P\0' | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
  sha256sum --quiet -c SHA256SUMS
)
"$py" -B input/verify.py
archive=pilot4-validation.tar.gz
tar -czf "$archive" results
sha256sum "$archive" | tee "$archive.sha256"
