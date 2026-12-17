#!/usr/bin/env python3
"""Проверка достижимости критериев опыта «защищённое детство» (правило П3).

Для каждой гипотезы: как часто критерий даёт «подтверждено» и «опровергнуто»
при N_CONFIRM семенах, если правда (а) эффект как в пилотах и (б) нуль по
построению. Мир в каждой симуляции собирается из совместных исходов пилотных
семян 701-721 (пилот 2: мир E, пилот 4: мир K, доза 0,3), выборкой с
возвращением. Нуль по построению: внутри каждого семени сравниваемые условия
меняются местами с вероятностью 1/2.

Вердикт: подтверждено, если нижняя граница 95% бутстреп-интервала средней
парной разницы выше 0; опровергнуто, если верхняя граница ниже DELTA;
иначе не определено.
"""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
DELTA = 0.05
SIMS, BOOT = 1000, 2000


def load(path, prefix):
    out = {}
    for l in open(path):
        r = json.loads(l)
        if r["label"].endswith("_L0.3"):
            out.setdefault(r["seed"], {})[prefix + r["label"].split("_")[0]] = float(r["rescued"])
    return out


E = load(ROOT / "pilot" / "pilot2.jsonl", "E_")
K = load(ROOT / "pilot" / "pilot4.jsonl", "K_")
seeds = sorted(set(E) & set(K))
M = np.array([[E[s]["E_D"], E[s]["E_C"], E[s]["E_Y"], E[s]["E_P"],
               K[s]["K_D"], K[s]["K_C"], K[s]["K_Y"], K[s]["K_P"]] for s in seeds])
ED, EC, EY, EP, KD, KC, KY, KP = range(8)
rng = np.random.default_rng(20261217)


def diff(X, h):
    if h == "H1": return X[:, KC] - X[:, KY]
    if h == "H2": return (X[:, KC] - X[:, KY]) - (X[:, EC] - X[:, EY])
    if h == "H3": return X[:, KP] - X[:, KD]


def null(X, h):
    X = X.copy()
    flip = rng.random(len(X)) < 0.5
    pairs = {"H1": [(KC, KY)], "H3": [(KP, KD)], "H2": [(KC, EC), (KY, EY)]}[h]
    for a, b in pairs:
        X[flip, a], X[flip, b] = X[flip, b], X[flip, a].copy()
    return X


def verdict(d):
    idx = rng.integers(0, len(d), (BOOT, len(d)))
    m = d[idx].mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return "yes" if lo > 0 else ("no" if hi < DELTA else "undet")


print(f"пилотных семян с обоими мирами: {len(seeds)}; N = {N}")
print("пилот, средние:", dict(zip(["E_D","E_C","E_Y","E_P","K_D","K_C","K_Y","K_P"], M.mean(0).round(3))))
for h in ["H1", "H2", "H3"]:
    print(f"{h}: эффект в пилоте {diff(M, h).mean():+.3f}")
    for scen in ["пилот", "нуль"]:
        cnt = {"yes": 0, "no": 0, "undet": 0}
        for _ in range(SIMS):
            X = M[rng.integers(0, len(M), N)]
            if scen == "нуль":
                X = null(X, h)
            cnt[verdict(diff(X, h))] += 1
        print(f"   {scen:6s} подтверждено {cnt['yes']/SIMS:.2f}  опровергнуто {cnt['no']/SIMS:.2f}  не определено {cnt['undet']/SIMS:.2f}")
