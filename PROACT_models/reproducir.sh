#!/usr/bin/env bash
# Crea el entorno, ajusta los cuatro modelos y verifica que coinciden con los de referencia.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3.14}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1
if [ ! -d .venv ]; then
    "$PY" -m venv .venv
    .venv/bin/pip install --quiet -r requirements.txt
fi
.venv/bin/python modelos.py
.venv/bin/python verificar.py
