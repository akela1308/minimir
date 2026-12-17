#!/usr/bin/env python3
"""Пилот 3: защита (за счёт взрослых P, бесплатная C) на исследование молодых J.
Доля спасённых и взаимодействие на одних семенах. Только описание пилота."""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "pilot" / "pilot3.jsonl")
rows = [json.loads(l) for l in path.open() if l.strip()]
by = defaultdict(dict)
for r in rows:
    if r["label"] != "EXCLUDED":
        by[r["label"]][r["seed"]] = r
seeds = sorted({s for d in by.values() for s in d})
print(f"семян {len(seeds)}")
rng = np.random.default_rng(1)
for L in ["0.3", "0.6", "1"]:
    get = lambda k: np.array([float(by[f"{k}_L{L}"][s]["rescued"]) for s in seeds])
    D, J, P, PJ, C, CJ = (get(k) for k in ["D", "J", "P", "PJ", "C", "CJ"])
    print(f"\nдоза {L}: D {D.mean():.2f}  J {J.mean():.2f}  P {P.mean():.2f}  PJ {PJ.mean():.2f}  C {C.mean():.2f}  CJ {CJ.mean():.2f}")
    for name, x in [("исследование без защиты J-D", J - D),
                    ("исследование под защитой взрослых PJ-P", PJ - P),
                    ("взаимодействие (PJ-P)-(J-D)", (PJ - P) - (J - D)),
                    ("исследование под бесплатной защитой CJ-C", CJ - C),
                    ("взаимодействие бесплатное (CJ-C)-(J-D)", (CJ - C) - (J - D))]:
        b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(5000)]
        print(f"  {name:45s} {x.mean():+.3f} [{np.percentile(b,2.5):+.3f}; {np.percentile(b,97.5):+.3f}]")
