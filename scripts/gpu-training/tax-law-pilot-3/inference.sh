#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export HF_HOME="$PWD/hf-cache" HF_HUB_DISABLE_TELEMETRY=1 PYTHONHASHSEED=3407
export TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1
archive=pilot3-answers.tar.gz
[[ ! -e "$archive" && ! -e "$archive.sha256" ]] || { echo "Return already exists"; exit 1; }
(cd input && sha256sum --strict -c SHA256SUMS)
if [[ ! -e results ]]; then
  mkdir results
  cp input/SHA256SUMS results/input.sha256
fi
cmp input/SHA256SUMS results/input.sha256
py=.venv/bin/python
if [[ ! -f .venv/ready ]]; then
  python3.12 -m venv .venv
  "$py" -m pip install --no-cache-dir -r input/requirements.txt -r input/runtime.lock
  touch .venv/ready
fi
"$py" -m pip check
"$py" -m pip freeze > results/runtime.txt
cmp input/runtime.lock results/runtime.txt
nvidia-smi > results/gpu.txt
"$py" -c 'import sys, torch; print(sys.version, torch.__version__, torch.version.cuda)
if torch.version.cuda != "13.0": sys.exit("Expected PyTorch with CUDA 13.0")' | tee results/runtime.log
"$py" -u input/inference.py run 2>&1 | tee -a results/inference.log
(
  cd results
  find . -type f ! -name SHA256SUMS -printf '%P\0' | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
)
"$py" -B input/inference.py verify
tar -czf "$archive.tmp" results
mv "$archive.tmp" "$archive"
sha256sum "$archive" | tee "$archive.sha256"
