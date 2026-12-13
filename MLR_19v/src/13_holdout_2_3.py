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
CLASS_NAMES = ["sin_evento", "solo_gastrostomia", "solo_vni", "ambos", "muerte"]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def censoring_survival(train_landmarks):
    """Kaplan–Meier de la censura, estimado únicamente con pacientes de entrenamiento."""
    t = train_landmarks.s_evento.to_numpy(float)
    censored = train_landmarks.cod.to_numpy(int) == 0
    timeline = np.unique(t[censored])
    survival = 1.0
    after = {}
    for time in timeline:
        at_risk = int((t >= time).sum())
        d_censor = int(((t == time) & censored).sum())
        if at_risk:
            survival *= 1 - d_censor / at_risk
        after[float(time)] = survival

    def g(time, left=False):
        value = 1.0
        for knot in timeline:
            knot = float(knot)
            if knot < time or (not left and knot <= time):
                value = after[knot]
            else:
                break
        return value
    return g


def ipcw_weights(landmarks, horizon, g_censor):
    """Peso IPCW de la clase observada a H; censura anterior a H aporta peso cero."""
    time = landmarks.s_evento.to_numpy(float)
    code = landmarks.cod.to_numpy(int)
    event_by_h = (code > 0) & (time <= horizon)
    known = event_by_h | (time >= horizon)
    weights = np.zeros(len(landmarks), dtype=float)
    for i in np.flatnonzero(event_by_h):
        weights[i] = 1 / max(g_censor(time[i], left=True), 1e-6)
    for i in np.flatnonzero(~event_by_h & (time >= horizon)):
        weights[i] = 1 / max(g_censor(horizon), 1e-6)
    return known, weights, event_by_h


def confusion_metrics(y_true, y_pred, weights, n_classes=5):
    cm = np.zeros((n_classes, n_classes), dtype=float)
    np.add.at(cm, (y_true, y_pred), weights)
    tp = np.diag(cm)
    precision = np.divide(tp, cm.sum(axis=0), out=np.zeros(n_classes), where=cm.sum(axis=0) > 0)
    recall = np.divide(tp, cm.sum(axis=1), out=np.zeros(n_classes), where=cm.sum(axis=1) > 0)
    f1 = np.divide(2 * precision * recall, precision + recall,
                   out=np.zeros(n_classes), where=(precision + recall) > 0)
    support = cm.sum(axis=1)
    weighted_f1 = float(np.average(f1, weights=support)) if support.sum() else None
    return cm, precision, recall, f1, weighted_f1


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

    # Calibración por Aalen–Johansen y error Brier con IPCW por causa.
    calibration_rows, _ = lm.evaluar(L_test, cif)
    calibration = []
    brier_ipcw = []
    g_censor = censoring_survival(L_train[L_train.primera_visita == 1])
    class_results = []
    for horizon in lm.HORIZONTES_EVAL:
        known, ipcw, event_by_h = ipcw_weights(L_test, horizon, g_censor)
        actual = np.where(event_by_h, L_test.cod.to_numpy(int), 0)
        # Regla de clasificación fijada a priori: categoría CIF/supervivencia con mayor probabilidad.
        probabilities = np.column_stack([cif[:, horizon - 1, 0], cif[:, horizon - 1, 1:5]])
        predicted = probabilities.argmax(axis=1)
        cm, precision, recall, f1, weighted_f1 = confusion_metrics(
            actual[known], predicted[known], ipcw[known])
        macro_event_f1 = float(np.mean(f1[1:]))
        bootstrap_f1 = {name: [] for name in CLASS_NAMES}
        bootstrap_macro = []
        idx_known = np.flatnonzero(known)
        for _ in range(N_BOOT):
            sample = rng.integers(0, len(idx_known), len(idx_known))
            selected = idx_known[sample]
            _, _, _, f1b, _ = confusion_metrics(actual[selected], predicted[selected], ipcw[selected])
            bootstrap_macro.append(float(np.mean(f1b[1:])))
            for class_id, name in enumerate(CLASS_NAMES):
                bootstrap_f1[name].append(float(f1b[class_id]))
        class_results.append({
            "horizonte_meses": int(horizon), "regla": "argmax CIF y supervivencia; regla fijada antes de evaluar test",
            "n_test": int(len(L_test)), "n_clasificables": int(known.sum()),
            "censurados_antes_del_horizonte": int((~known).sum()),
            "clases": [{
                "clase": name, "precision_ipcw": float(precision[i]), "recall_ipcw": float(recall[i]),
                "f1_ipcw": float(f1[i]),
                "ic95_bootstrap_paciente": [float(np.percentile(bootstrap_f1[name], 2.5)),
                                              float(np.percentile(bootstrap_f1[name], 97.5))],
                "soporte_ipcw": float(cm[i].sum()),
            } for i, name in enumerate(CLASS_NAMES)],
            "matriz_confusion_ipcw": cm.tolist(),
            "macro_f1_eventos_ipcw": macro_event_f1,
            "ic95_macro_f1_eventos": [float(np.percentile(bootstrap_macro, 2.5)),
                                        float(np.percentile(bootstrap_macro, 97.5))],
            "f1_ponderado_5_clases_ipcw": weighted_f1,
        })

        for _, row in calibration_rows[calibration_rows.H == horizon].iterrows():
            calibration.append({
                "horizonte_meses": int(horizon), "desenlace": row.causa,
                "predicho_medio": float(row.pred), "observado_aalen_johansen": float(row.obs),
                "error_calibracion_deciles_ici": float(row.ici),
            })
        for outcome, codes in lm.CAUSAS.items():
            y = np.isin(actual, codes).astype(float)
            risk = cif[:, horizon - 1][:, codes].sum(axis=1)
            brier = float(np.sum(ipcw * (y - risk) ** 2) / len(L_test))
            brier_ipcw.append({"horizonte_meses": int(horizon), "desenlace": outcome,
                               "brier_ipcw": brier, "n_test": int(len(L_test)),
                               "censurados_antes_del_horizonte": int((~known).sum())})

    output = {
        "metodo": "holdout aleatorio por paciente; ajuste 2/3, validación 1/3",
        "semilla": SEED, "n_pacientes": int(len(ids)),
        "n_train": int(len(train_ids)), "n_test": int(len(test_ids)),
        "forma_horizonte": form,
        "landmark_evaluado": "primera visita de cada paciente del conjunto de validación",
        "definicion_auc": "ROC AUC acumulativa a H meses; casos = evento objetivo antes o en H; controles = otro evento competitivo antes/en H o seguimiento sin evento hasta H; censurados antes de H excluidos",
        "regla_clasificacion": "argmax entre supervivencia sin evento y las CIF de los cuatro primeros eventos; fijada antes de evaluar test",
        "metodo_censura": "Kaplan-Meier de la censura estimado en la primera visita de train; IPCW evaluado en test; censurados antes de H excluidos de matrices/F1 y peso cero en Brier",
        "resultados": results,
        "calibracion": calibration,
        "brier_ipcw": brier_ipcw,
        "clasificacion": class_results,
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
    lines += ["", "## Calibración", "", "Observado por Aalen–Johansen, considerando los riesgos competitivos; ICI = error absoluto medio entre deciles.", "",
              "| Horizonte | Desenlace | Riesgo medio predicho | Incidencia observada | ICI |", "|---:|---|---:|---:|---:|"]
    for row in calibration:
        lines.append(f"| {row['horizonte_meses']} meses | {row['desenlace']} | {row['predicho_medio']:.3f} | {row['observado_aalen_johansen']:.3f} | {row['error_calibracion_deciles_ici']:.3f} |")
    lines += ["", "## Brier con IPCW", "", "Menor es mejor; el peso de censura se estima solo en entrenamiento.", "",
              "| Horizonte | Desenlace | Brier IPCW |", "|---:|---|---:|"]
    for row in brier_ipcw:
        lines.append(f"| {row['horizonte_meses']} meses | {row['desenlace']} | {row['brier_ipcw']:.4f} |")
    lines += ["", "## Clasificación: matriz de confusión y F1", "",
              "Regla fijada antes de abrir el test: asignar la clase con mayor probabilidad entre supervivencia sin evento y las cuatro CIF. Las matrices muestran conteos IPCW (pueden ser decimales). La fila es la clase observada y la columna la predicha. Se excluyen de estas métricas los censurados antes de H; los IC95% se obtienen por bootstrap de pacientes.", ""]
    for item in class_results:
        lines += [f"### {item['horizonte_meses']} meses", "",
                  f"Clasificables: {item['n_clasificables']:,}/{item['n_test']:,}; censurados antes del horizonte: {item['censurados_antes_del_horizonte']:,}. Macro-F1 eventos: {item['macro_f1_eventos_ipcw']:.3f} (IC95% {item['ic95_macro_f1_eventos'][0]:.3f}–{item['ic95_macro_f1_eventos'][1]:.3f}).", "",
                  "| Clase | Precisión IPCW | Sensibilidad IPCW | F1 IPCW (IC95%) | Soporte IPCW |", "|---|---:|---:|---:|---:|"]
        for cls in item['clases']:
            ci = cls['ic95_bootstrap_paciente']
            lines.append(f"| {cls['clase']} | {cls['precision_ipcw']:.3f} | {cls['recall_ipcw']:.3f} | {cls['f1_ipcw']:.3f} ({ci[0]:.3f}–{ci[1]:.3f}) | {cls['soporte_ipcw']:.1f} |")
        lines += ["", "| Observada \\ Predicha | " + " | ".join(CLASS_NAMES) + " |",
                  "|---|" + "---:|" * len(CLASS_NAMES)]
        for label, values in zip(CLASS_NAMES, item['matriz_confusion_ipcw']):
            lines.append("| " + label + " | " + " | ".join(f"{value:.1f}" for value in values) + " |")
        lines.append("")
    lines += ["## Interpretación y límites", "",
              "Este análisis evalúa discriminación, calibración y clasificación en un único tercio reservado; no demuestra generalización a otros hospitales. AUC y calibración evalúan propiedades distintas. F1 depende de la regla argmax fijada aquí y no representa una recomendación clínica. Los censurados antes del horizonte no se etiquetan como ‘sin evento’; se excluyen de clasificación y reciben peso cero en Brier.", ""]
    (RES / "holdout_2_3_auc.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Guardado: {RES / 'holdout_2_3_auc.md'} y holdout_2_3_auc.json")


if __name__ == "__main__":
    main()
