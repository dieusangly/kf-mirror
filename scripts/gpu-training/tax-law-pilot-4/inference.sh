#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export HF_HOME="$PWD/hf-cache" HF_HUB_DISABLE_TELEMETRY=1 PYTHONHASHSEED=3407
export TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1
archive=pilot4-answers.tar.gz
[[ ! -e "$archive" && ! -e "$archive.sha256" && ! -e results/SHA256SUMS ]] || exit 1
exec 9>.inference.lock
flock -n 9 || { echo "Another writer is active"; exit 1; }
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
"$py" -m pip freeze > runtime.txt
cmp input/runtime.lock runtime.txt
cp runtime.txt results/runtime.txt
nvidia-smi > results/gpu.txt
"$py" -c 'import sys, torch
print("%d.%d" % sys.version_info[:2], torch.__version__, torch.version.cuda)' > results/runtime.log
grep -Fx '3.12 2.14.1+cu130 13.0' results/runtime.log
"$py" -u input/inference.py run 2>&1 | tee -a results/inference.log
files=(answers.jsonl generation.json gpu.txt inference.log input.sha256 runtime.log runtime.txt)
(cd results && sha256sum "${files[@]}" > SHA256SUMS && sha256sum --strict --quiet -c SHA256SUMS)
"$py" input/inference.py verify
tar -czf "$archive.tmp" results/SHA256SUMS "${files[@]/#/results/}"
mv "$archive.tmp" "$archive"
sha256sum "$archive" | tee "$archive.sha256"
sha256sum results/SHA256SUMS
