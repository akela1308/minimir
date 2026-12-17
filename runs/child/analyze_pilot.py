#!/usr/bin/env python3
"""Сводка пилота «защищённое детство»: доля спасённых по условиям и парные
сравнения на одних семенах (C против D, C против Y). Только описание пилота."""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "pilot" / "pilot2.jsonl")
rows = [json.loads(l) for l in path.open() if l.strip()]
ok = [r for r in rows if r["label"] != "EXCLUDED"]
excl = sorted({r["seed"] for r in rows if r["label"] == "EXCLUDED"})
by = defaultdict(dict)
for r in ok:
    by[r["label"]][r["seed"]] = r
seeds = sorted({r["seed"] for r in ok})
print(f"семян годных {len(seeds)}, исключено {len(excl)} {excl}")
doses = sorted({k.split("_L")[1] for k in by}, key=float)
order = [f"{k}_L{L}" for L in doses for k in "DCYP"] + ["CF_L1"]
for k in order:
    d = by.get(k, {})
    if not d: continue
    resc = [d[s]["rescued"] for s in seeds if s in d]
    inj = [d[s].get("injected") or d[s].get("yoked_given") or 0 for s in seeds if s in d]
    mp = [d[s]["min_pop"] for s in seeds if s in d]
    print(f"{k:12s} спасено {sum(resc):2d}/{len(resc)} = {np.mean(resc):.2f}   энергия добавлена (медиана) {np.median(inj):8.0f}   мин. численность (медиана) {np.median(mp):.0f}")
print()
def pair(a, b):
    A, B = by.get(a, {}), by.get(b, {})
    both = [s for s in seeds if s in A and s in B]
    ab = sum(A[s]["rescued"] and not B[s]["rescued"] for s in both)
    ba = sum(B[s]["rescued"] and not A[s]["rescued"] for s in both)
    return ab, ba, len(both)
for L in doses:
    for a, b in [("C","D"),("C","Y"),("Y","D"),("P","D")]:
        ab, ba, n = pair(f"{a}_L{L}", f"{b}_L{L}")
        print(f"L={L:4s} {a} спасся, {b} нет: {ab:2d};  {b} спасся, {a} нет: {ba:2d}  (n={n})")
