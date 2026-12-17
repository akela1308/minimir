#!/usr/bin/env python3
"""Чтение подтверждающего прогона опыта «защищённое детство». Одно чтение на
N_CONFIRM годных семенах (правило П6). Вердикты по правилу из предрегистрации:
подтверждено, если нижняя граница 95% бутстреп-интервала средней парной
разницы выше 0; опровергнуто, если верхняя граница ниже DELTA; иначе не
определено. 10 000 бутстреп-повторов, генератор с фиксированным зерном."""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from sim.protocol_child import N_CONFIRM  # noqa: E402

DELTA = 0.05
path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "runs" / "child" / "protocol_child.jsonl"
by = {}
for l in path.open():
    r = json.loads(l)
    if r["label"] != "EXCLUDED":
        by.setdefault(r["seed"], {})[r["label"]] = float(r["rescued"])
seeds = sorted(by)[:N_CONFIRM]
X = {k: np.array([by[s][k] for s in seeds]) for k in ["E_D", "E_C", "E_Y", "E_P", "K_D", "K_C", "K_Y", "K_P"]}
rng = np.random.default_rng(20261217)
H = {
    "H1 в мире K защита молодых лучше той же энергии всем (K_C - K_Y)": X["K_C"] - X["K_Y"],
    "H2 выигрыш от адресности больше в мире K ((K_C-K_Y) - (E_C-E_Y))": (X["K_C"] - X["K_Y"]) - (X["E_C"] - X["E_Y"]),
    "H3 в мире K детство за счёт взрослых спасает (K_P - K_D)": X["K_P"] - X["K_D"],
}
out = dict(n=len(seeds), rates={k: float(v.mean()) for k, v in X.items()}, verdicts={})
print(f"семян {len(seeds)}")
for k, v in X.items():
    print(f"  {k}: {v.mean():.3f}")
for name, d in H.items():
    m = d[rng.integers(0, len(d), (10000, len(d)))].mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    v = "подтверждено" if lo > 0 else ("опровергнуто" if hi < DELTA else "не определено")
    out["verdicts"][name] = dict(mean=float(d.mean()), lo=float(lo), hi=float(hi), verdict=v)
    print(f"{name}: {d.mean():+.3f} [{lo:+.3f}; {hi:+.3f}] -> {v}")
(path.parent / "verdicts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
