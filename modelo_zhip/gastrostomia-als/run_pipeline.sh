#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH=src
python3 src/build_dataset.py
python3 src/train.py --states 0,1,2,3 --rounds 100 --rounds0 100 --splits 5
LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-/home/zhipeng/anaconda3/lib} python3 src/make_report_assets.py
