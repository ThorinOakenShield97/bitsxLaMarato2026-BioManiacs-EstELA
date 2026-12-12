import time
import numpy as np
import pandas as pd

from config import ARTIFACT_DIR, MODEL_FEATURES
from data import (
    load_alsfrs, load_death, load_static, derive_events, load_all_measurements,
)
from features import build_visits, build_landmarks, add_measurement_features, expand_landmarks


def main():
    t0 = time.time()
    print("Loading ALSFRS ...", flush=True)
    als = load_alsfrs()
    print("Loading death/static ...", flush=True)
    death = load_death()
    static = load_static()
    events = derive_events(als, death)
    print(f"ALSFRS rows={len(als):,} subjects={als.subject_id.nunique():,} "
          f"joint subjects={len(events):,}", flush=True)

    print("Loading measurements ...", flush=True)
    measures = load_all_measurements()
    print({k: len(v) for k, v in measures.items()}, flush=True)

    print("Building visit features ...", flush=True)
    visits = build_visits(als, static, events)
    visits = add_measurement_features(visits, measures)
    for c in MODEL_FEATURES:
        if c not in visits.columns:
            visits[c] = np.nan
        visits[c] = pd.to_numeric(visits[c], errors="coerce").astype(float)
    visits.to_parquet(ARTIFACT_DIR / "visits.parquet", index=False)
    events.to_parquet(ARTIFACT_DIR / "events.parquet")
    static.to_parquet(ARTIFACT_DIR / "static.parquet")
    print(f"visits={len(visits):,} saved ({time.time()-t0:.1f}s)", flush=True)

    lm = build_landmarks(visits)
    lm.to_parquet(ARTIFACT_DIR / "landmarks.parquet", index=False)
    print("landmark states:")
    print(lm["state"].value_counts().sort_index())
    print(f"landmarks={len(lm):,}", flush=True)

    for s in [0, 1, 2, 3]:
        pp = expand_landmarks(lm, s)
        pp.to_parquet(ARTIFACT_DIR / f"person_period_state{s}.parquet", index=False)
        print(f"state {s}: landmarks={int((lm['state']==s).sum()):,} "
              f"rows={len(pp):,} classes={pp['class_idx'].value_counts().sort_index().to_dict() if len(pp) else {}}",
              flush=True)
    print(f"Done in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
