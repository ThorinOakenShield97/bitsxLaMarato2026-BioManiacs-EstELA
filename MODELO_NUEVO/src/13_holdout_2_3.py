#!/usr/bin/env python3
"""Holdout único por paciente: 2/3 entrenamiento, 1/3 validación.

Reutiliza el diseño y motor estadístico de src/03_modelo_landmark.py. El conjunto de
validación se mantiene fuera de imputación y ajuste. AUC a 6 y 12 meses en la primera
visita de cada paciente de test; IC95% bootstrap por paciente.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PROC = ROOT / "data/processed"
RES = ROOT / "results"
SEED = 42
N_BOOT = 1000


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main():
    lm = load_module("landmark_model", SRC / "03_modelo_landmark.py")
    model_json = json.loads((RES / "modelo_coeficientes.json").read_text(encoding="utf-8"))
    form = model_json["forma_horizonte"]
    rows = pd.read_parquet(PROC / "landmarks.parquet")
    L = (rows.drop_duplicates("landmark_id").sort_values("landmark_id")
         .reset_index(drop=True).drop(columns=["s", "y"]))
    ids = np.sort(L.subject_id.unique())
    train_ids, test_ids = train_test_split(ids, test_size=1/3, random_state=SEED, shuffle=True)
    train_set, test_set = set(train_ids), set(test_ids)

    L_train = L[L.subject_id.isin(train_set)].copy()
    rows_train = rows[rows.subject_id.isin(train_set)].copy()
    L_test = L[L.subject_id.isin(test_set) & (L.primera_visita == 1)].copy().reset_index(drop=True)
    if L_test.empty:
        raise ValueError("El conjunto de validación no contiene primeras visitas evaluables.")
    if train_set & test_set:
        raise AssertionError("Fuga de pacientes entre entrenamiento y validación.")

    par = lm.aprender(L_train, form)
    fitted, _ = lm.ajustar(rows_train, par)
    cif = lm.predecir_cif(fitted, par, L_test)
    results = []
    rng = np.random.default_rng(SEED)
    for horizon in lm.HORIZONTES_EVAL:
        for outcome, codes in lm.CAUSAS.items():
            cases, controls = lm.casos_controles(L_test, horizon, codes)
            evaluable = cases | controls
            y = cases[evaluable].astype(int)
            score = cif[evaluable, horizon - 1][:, codes].sum(axis=1)
            auc = float(roc_auc_score(y, score)) if y.any() and (~y.astype(bool)).any() else None
            boot = []
            # Una fila por paciente: bootstrap de filas equivale a bootstrap por paciente.
            if auc is not None:
                for _ in range(N_BOOT):
                    idx = rng.integers(0, len(y), len(y))
                    yb = y[idx]
                    if yb.any() and (~yb.astype(bool)).any():
                        boot.append(float(roc_auc_score(yb, score[idx])))
            results.append({
                "horizonte_meses": int(horizon), "desenlace": outcome,
                "n_test": int(len(L_test)), "n_evaluables": int(evaluable.sum()),
                "casos": int(y.sum()), "controles": int((~y.astype(bool)).sum()),
                "auc": auc,
                "ic95_bootstrap_paciente": ([float(np.percentile(boot, 2.5)),
                    float(np.percentile(boot, 97.5))] if boot else None),
                "replicas_bootstrap_validas": len(boot),
            })

    output = {
        "metodo": "holdout aleatorio por paciente; ajuste 2/3, validación 1/3",
        "semilla": SEED, "n_pacientes": int(len(ids)),
        "n_train": int(len(train_ids)), "n_test": int(len(test_ids)),
        "forma_horizonte": form,
        "landmark_evaluado": "primera visita de cada paciente del conjunto de validación",
        "definicion_auc": "ROC AUC acumulativa a H meses; casos = evento objetivo antes o en H; controles = otro evento competitivo antes/en H o seguimiento sin evento hasta H; censurados antes de H excluidos",
        "resultados": results,
    }
    RES.mkdir(exist_ok=True)
    (RES / "holdout_2_3_auc.json").write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = ["# Holdout por paciente: entrenamiento 2/3, validación 1/3", "",
             f"Semilla: {SEED}. Pacientes: {len(ids):,} (train {len(train_ids):,}; test {len(test_ids):,}).",
             "El modelo se ajusta con los landmarks de los pacientes de entrenamiento. La evaluación usa únicamente la primera visita de cada paciente reservado para test.",
             "", "Casos: evento objetivo antes o en el horizonte. Controles: otro evento competitivo antes/en el horizonte o seguimiento sin evento hasta el horizonte. Se excluyen censurados antes del horizonte.",
             "AUC con IC95% percentil por bootstrap de pacientes (1.000 réplicas). Es una sola partición aleatoria: la estimación depende de la semilla y no sustituye validación externa.", "",
             "| Horizonte | Desenlace | N evaluable | Casos | Controles | ROC AUC (IC95%) |", "|---:|---|---:|---:|---:|---:|"]
    for row in results:
        interval = row["ic95_bootstrap_paciente"]
        auc = "No estimable" if row["auc"] is None else f"{row['auc']:.3f} ({interval[0]:.3f}–{interval[1]:.3f})"
        lines.append(f"| {row['horizonte_meses']} meses | {row['desenlace']} | {row['n_evaluables']:,} | {row['casos']:,} | {row['controles']:,} | {auc} |")
    lines += ["", "## Interpretación", "", "Este resultado estima discriminación en el tercio reservado de pacientes. No demuestra por sí solo calibración ni generalización a otros hospitales. Los pacientes censurados antes del horizonte no entran en el AUC; por eso hay que informar los tamaños de casos, controles y evaluables junto con cada cifra.", ""]
    (RES / "holdout_2_3_auc.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Guardado: {RES / 'holdout_2_3_auc.md'} y holdout_2_3_auc.json")


if __name__ == "__main__":
    main()
