#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
case "${1:-}" in
  train|validation) tools="common.py generate.py requirements.txt run.sh train.py" ;;
  test) tools="common.py generate.py requirements.txt run.sh" ;;
  *) echo "Usage: bash run.sh train|validation|test" >&2; exit 2 ;;
esac
export HF_HOME="$PWD/hf-cache" HF_HUB_DISABLE_TELEMETRY=1 PYTHONHASHSEED=3407
export TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1
# Verify the uploaded code, including every required file for this pod.
for tool in $tools; do
  grep "  ${tool}$" tools.sha256 | sha256sum --check -
done
if [[ $1 == test ]]; then
  [[ ! -e train && ! -e validation && ! -e results/training.json && ! -e results/checkpoints ]]
else
  [[ ! -e test-input ]]
fi
if [[ $1 == train && -e results/checkpoints ]]; then
  echo "Existing checkpoints. Preserve this run and use validation only after both trials finish." >&2
  exit 1
fi
if [[ $1 == validation && ! -f results/training.json ]]; then
  echo "Both completed trials are required." >&2
  exit 1
fi
mkdir -p results/tools
if [[ ! -f results/tools.sha256 ]]; then
  cp $tools results/tools/
  cp tools.sha256 results/
  cp run-details.txt results/
else
  cmp tools.sha256 results/tools.sha256
fi
if [[ ! -f .venv/ready ]]; then
  python3.12 -m venv .venv
  .venv/bin/python -m pip install --no-cache-dir -r requirements.txt
  .venv/bin/python -m pip check
  touch .venv/ready
fi
py=.venv/bin/python
"$py" -m pip freeze > runtime.txt
if [[ -f results/runtime.txt ]]; then cmp runtime.txt results/runtime.txt; else cp runtime.txt results/; fi
nvidia-smi > "results/gpu-$1.txt"
"$py" -c 'import sys, torch; print(sys.version, torch.__version__, torch.version.cuda)
if torch.version.cuda != "13.0": sys.exit("Expected PyTorch with CUDA 13.0")' | tee "results/runtime-$1.log"
if [[ $1 == train ]]; then
  "$py" -u train.py 2>&1 | tee -a results/train.log
  exit 0
fi
"$py" -u generate.py "$1" 2>&1 | tee -a "results/$1.log"
(
  cd results
  find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
  sha256sum --quiet -c SHA256SUMS
)
archive="pilot2-$1.tar.gz"
tar -czf "$archive" results
sha256sum "$archive" | tee "$archive.sha256"
