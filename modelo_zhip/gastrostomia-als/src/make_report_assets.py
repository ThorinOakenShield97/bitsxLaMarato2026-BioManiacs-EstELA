import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams

from config import ARTIFACT_DIR, FIGURE_DIR, CLASS_NAMES, STATE_NAMES
from predict import (
    load_models, load_calibrators, predict_curve, calibrate_curve,
    example_subjects, subject_visits,
)

rcParams.update({
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "figure.dpi": 160,
    "savefig.bbox": "tight",
})


def cohort_summary():
    lm = pd.read_parquet(ARTIFACT_DIR / "landmarks.parquet")
    ev = pd.read_parquet(ARTIFACT_DIR / "events.parquet")
    oof0 = pd.read_parquet(ARTIFACT_DIR / "oof_state0.parquet")
    out = {
        "joint_subjects": int(len(ev)),
        "landmarks": int(len(lm)),
        "landmark_subjects": int(lm["subject_id"].nunique()),
        "state_counts": {STATE_NAMES[s]: int((lm["state"] == s).sum()) for s in range(4)},
        "subjects_with_peg": int(np.isfinite(ev["t_peg"]).sum()),
        "subjects_with_niv": int(np.isfinite(ev["t_niv"]).sum()),
        "subjects_with_death": int(np.isfinite(ev["t_death"]).sum()),
        "median_followup_days": float(np.median(lm["t_censor"] - lm["t"])),
    }
    k = oof0[oof0["known"]]
    out["state0_6m_event_rate"] = {
        c: float(k[f"d_{c}"].mean()) for c in
        ["peg", "niv", "both", "death", "anypeg", "anyniv"]
    }
    with open(ARTIFACT_DIR / "cohort_summary.json", "w") as f:
        json.dump(out, f, indent=2)
    return out


def plot_state_distribution():
    lm = pd.read_parquet(ARTIFACT_DIR / "landmarks.parquet")
    counts = [int((lm["state"] == s).sum()) for s in range(4)]
    fig, ax = plt.subplots(figsize=(6, 3.2))
    bars = ax.bar([STATE_NAMES[s] for s in range(4)], counts,
                  color=["#4c78a8", "#d62728", "#1f77b4", "#9467bd"])
    for b, c in zip(bars, counts):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{c:,}",
                ha="center", va="bottom", fontsize=8)
    ax.set_ylabel("Landmarks")
    ax.set_title("Distribució de la cohort per estat clínic")
    ax.tick_params(axis="x", rotation=15)
    fig.savefig(FIGURE_DIR / "fig_state_distribution.png")
    plt.close(fig)


def plot_calibration_panels():
    specs = [
        ("state0_anypeg", "Calibratge · estat 0 · qualsevol PEG"),
        ("state1_next_niv", "Calibratge · estat 1 · proper esdeveniment NIV"),
        ("state2_next_peg", "Calibratge · estat 2 · proper esdeveniment PEG"),
        ("state3_next_death", "Calibratge · estat 3 · mort"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(8.5, 7))
    for ax, (stem, title) in zip(axes.ravel(), specs):
        p = ARTIFACT_DIR / f"calibration_{stem}_calibrated.csv"
        if not p.exists():
            ax.set_visible(False)
            continue
        t = pd.read_csv(p)
        ax.plot([0, 1], [0, 1], "--", color="#888", lw=1)
        ax.scatter(t["pred"], t["obs"], s=np.clip(t["n"] / 80, 8, 45),
                   color="#d62728", alpha=0.85, edgecolor="white", linewidth=0.4)
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("Risc predit")
        ax.set_ylabel("Risc observat (IPCW)")
    fig.suptitle("Calibratge per decils, validació creuada", y=1.01)
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "fig_calibration_panels.png")
    plt.close(fig)


def plot_importance():
    p = ARTIFACT_DIR / "models" / "feature_importance_state0.csv"
    if not p.exists():
        return
    d = pd.read_csv(p).head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ax.barh(d["feature"], d["gain"], color="#4c78a8")
    ax.set_xlabel("Gain")
    ax.set_title("Estat 0 · importància global de variables (top 15)")
    fig.savefig(FIGURE_DIR / "fig_importance_state0.png")
    plt.close(fig)


def plot_auc_comparison():
    m = json.load(open(ARTIFACT_DIR / "metrics.json"))
    specs = [
        ("0", "auc_peg_cc", "baseline_auc_peg_cc", "PEG primer (estat 0)"),
        ("0", "auc_niv_cc", "baseline_auc_niv_cc", "NIV primer (estat 0)"),
        ("1", "auc_next_niv_cc", "baseline_auc_next_niv_cc", "NIV (estat 1)"),
        ("1", "auc_next_death_cc", "baseline_auc_next_death_cc", "Mort (estat 1)"),
        ("2", "auc_next_peg_cc", "baseline_auc_next_peg_cc", "PEG (estat 2)"),
        ("2", "auc_next_death_cc", "baseline_auc_next_death_cc", "Mort (estat 2)"),
        ("3", "auc_next_death_cc", "baseline_auc_next_death_cc", "Mort (estat 3)"),
    ]
    labels, model, base = [], [], []
    for s, mk, bk, lab in specs:
        labels.append(lab)
        model.append(m[s].get(mk))
        base.append(m[s].get(bk))
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.bar(x - 0.2, model, 0.38, label="Model multistat", color="#1f77b4")
    ax.bar(x + 0.2, base, 0.38, label="Baseline logístic", color="#9aa0a6")
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=20, ha="right")
    ax.set_ylim(0.5, 0.9)
    ax.set_ylabel("AUC a 180 dies (casos complets)")
    ax.legend(frameon=False)
    ax.set_title("Discriminació: model vs baseline")
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "fig_auc_comparison.png")
    plt.close(fig)


def plot_examples():
    lm = pd.read_parquet(ARTIFACT_DIR / "landmarks.parquet")
    models = load_models(); cal = load_calibrators()
    picks = example_subjects(lm)
    wanted = [("PEG first", "PEG first"), ("NIV first", "NIV first"),
              ("No PEG / NIV / death observed", "Censored")]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    colors = {"PEG first": "#d62728", "NIV first": "#1f77b4", "Censored": "#2ca02c"}
    for label, short in wanted:
        if label not in picks:
            continue
        sid = picks[label]
        v = subject_visits(lm, sid)
        s0 = v[v["state"] == 0]
        if s0.empty:
            continue
        row = lm[(lm["subject_id"] == sid) & (lm["t"] == s0.iloc[0]["t"])].iloc[0]
        raw, _, _ = predict_curve(models[0], row, 0, months=24)
        c = calibrate_curve(raw, cal, 0)
        axes[0].plot(c["month"], c["cif_peg"], label=short, color=colors[short])
        axes[1].plot(c["month"], c["cif_niv"], label=short, color=colors[short])
    for ax, title in zip(axes, ["PEG acumulada", "NIV acumulada"]):
        ax.set_xlabel("Mesos des de la visita")
        ax.set_ylabel("Probabilitat acumulada")
        ax.set_ylim(0, 1)
        ax.set_title(title)
        ax.legend(frameon=False)
        ax.grid(alpha=0.25)
    fig.suptitle("Exemples dinàmics des de la primera visita en estat 0", y=1.02)
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "fig_example_trajectories.png")
    plt.close(fig)


def plot_subgroups():
    p = ARTIFACT_DIR / "subgroups_state0_anypeg_calibrated.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    d = d[d["subgroup"].isin(["onset_group", "sex_group", "age_group"])]
    labels = (d["subgroup"] + " · " + d["level"]).tolist()
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.bar(x - 0.2, 100 * d["predicted"], 0.38, label="Predit", color="#9aa0a6")
    ax.bar(x + 0.2, 100 * d["observed"], 0.38, label="Observat", color="#1f77b4")
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=25, ha="right")
    ax.set_ylabel("Risc de PEG a 6 mesos (%)")
    ax.set_title("Equitat: calibratge per subgrups (estat 0)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "fig_subgroups_state0.png")
    plt.close(fig)


def main():
    summary = cohort_summary()
    plot_state_distribution()
    plot_calibration_panels()
    plot_importance()
    plot_auc_comparison()
    plot_examples()
    plot_subgroups()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
