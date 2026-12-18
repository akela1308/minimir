"""ECON-1: распределение денег при правилах искр PHOTON. Версия протокола ECON1-v1.

Модель: обмен "гаражная распродажа" (yard-sale, Chakraborti 2002; Boghosian 2014).
На каждом шаге жители случайно разбиваются на пары. Ставка сделки равна beta от
баланса более бедного в паре, честная монета решает, кто её получает.
Раз в игровой день применяются правила мира:
  none      ничего (проверка кода: неравенство обязано расти к пределу)
  flat      плоское перераспределение Богосяна: каждый сдвигается к среднему на chi
  photon    сбор rate с суммы сверх theta, затем пособие до floor (как ECONOMY в PHOTON)
  levy      только сбор
  allowance только пособие
Никаких языковых моделей.

Запуск:
  python3 econ1.py pilot      семена 9000-9019 (уже прочитаны до заморозки)
  python3 econ1.py confirm    семена 20000-20099, подтверждающий прогон, читается один раз
  python3 econ1.py sens       семена 30000-30019, объявленная чувствительность, без вердикта
"""
import json, sys
import numpy as np

PROTOCOL = "ECON1-v1"

def gini(w):
    w = np.sort(w); n = len(w); s = w.sum()
    return 0.0 if s <= 0 else float((2 * np.arange(1, n + 1) - n - 1).dot(w) / (n * s))

def run(seed, cond, N=200, W0=20.0, days=1000, trades_per_day=5, beta=0.1):
    rng = np.random.default_rng(seed)
    w = np.full(N, W0)
    half = N // 2
    g = np.empty(days); m = np.empty(days); top = np.empty(days); atfloor = np.empty(days)
    kind = cond["kind"]
    for d in range(days):
        for _ in range(trades_per_day):
            p = rng.permutation(N); a = p[:half]; b = p[half:2 * half]
            stake = beta * np.minimum(w[a], w[b])
            delta = np.where(rng.random(half) < 0.5, stake, -stake)
            w[a] += delta; w[b] -= delta
        if kind in ("photon", "levy"):
            w -= cond["rate"] * np.maximum(w - cond["theta"], 0.0)
        if kind in ("photon", "allowance"):
            w += np.maximum(cond["floor"] - w, 0.0)
        if kind == "flat":
            w += cond["chi"] * (w.mean() - w)
        g[d] = gini(w); m[d] = w.mean()
        k = max(1, N // 100); top[d] = np.sort(w)[-k:].sum() / w.sum()
        atfloor[d] = float(np.mean(w <= cond.get("floor", 0.0) + 1e-9)) if kind in ("photon", "allowance") else 0.0
    tail = slice(int(days * 0.9), days); mid = slice(int(days * 0.45), int(days * 0.55))
    return dict(gini_end=float(g[tail].mean()), gini_mid=float(g[mid].mean()),
                top1_end=float(top[tail].mean()), money_end=float(m[tail].mean()),
                money_mid=float(m[mid].mean()), atfloor_end=float(atfloor[tail].mean()))

CONDITIONS = {
    "K0_nichego":         dict(kind="none"),
    "K1_ploskoe_chi0.01": dict(kind="flat", chi=0.01),
    "A_tolko_posobie":    dict(kind="allowance", floor=12.0),
    "L_tolko_sbor_60":    dict(kind="levy", rate=0.10, theta=60.0),
    "P_porog_200":        dict(kind="photon", rate=0.10, theta=200.0, floor=12.0),
    "P_porog_100":        dict(kind="photon", rate=0.10, theta=100.0, floor=12.0),
    "P_porog_60_seychas": dict(kind="photon", rate=0.10, theta=60.0, floor=12.0),
    "P_porog_40":         dict(kind="photon", rate=0.10, theta=40.0, floor=12.0),
    "P_porog_20":         dict(kind="photon", rate=0.10, theta=20.0, floor=12.0),
}
LADDER = ["P_porog_20", "P_porog_40", "P_porog_60_seychas", "P_porog_100", "P_porog_200"]

def summarize(rows):
    out = {}
    for key in rows[0]:
        v = np.array([r[key] for r in rows])
        out[key] = dict(median=float(np.median(v)), lo=float(np.percentile(v, 2.5)), hi=float(np.percentile(v, 97.5)))
    return out

def sweep(first, count, **kw):
    res = {}
    for name, cond in CONDITIONS.items():
        res[name] = summarize([run(s, cond, **kw) for s in range(first, first + count)])
    return res

def show(res):
    for name, r in res.items():
        print(f"{name:22s} Джини сер {r['gini_mid']['median']:.3f} кон {r['gini_end']['median']:.3f} "
              f"[{r['gini_end']['lo']:.3f};{r['gini_end']['hi']:.3f}]  топ1% {r['top1_end']['median']:.3f}  "
              f"искр на жителя сер {r['money_mid']['median']:.1f} кон {r['money_end']['median']:.1f}  на минимуме {r['atfloor_end']['median']:.2f}")

def verdict(res):
    """Критерии раздела 4 предрегистрации. Считаются по медианам между семенами."""
    med = lambda c, k: res[c][k]["median"]
    v = {}
    k0 = "K0_nichego"
    v["proverka_koda"] = bool(med(k0, "gini_end") > 0.9 and med(k0, "gini_end") > med(k0, "gini_mid"))
    p = "P_porog_60_seychas"
    d_gini = abs(med(p, "gini_end") - med(p, "gini_mid"))
    d_money = abs(med(p, "money_end") / med(p, "money_mid") - 1.0)
    v["G1_stabilnost"] = dict(passed=bool(d_gini < 0.01 and d_money < 0.02), d_gini=d_gini, d_money=d_money)
    a, l = "A_tolko_posobie", "L_tolko_sbor_60"
    ra = med(a, "money_end") / med(a, "money_mid"); rl = med(l, "money_end") / med(l, "money_mid")
    v["G2_oba_pravila"] = dict(passed=bool(ra > 1.2 and rl < 0.8 and med(l, "gini_end") > 0.8),
                               rost_deneg_A=ra, padenie_deneg_L=rl, gini_L=med(l, "gini_end"))
    order = all(med(LADDER[i], "gini_end") < med(LADDER[i + 1], "gini_end") for i in range(len(LADDER) - 1))
    gaps = all(res[LADDER[i]]["gini_end"]["hi"] < res[LADDER[i + 1]]["gini_end"]["lo"] for i in range(len(LADDER) - 1))
    v["G3_porog"] = dict(passed=bool(order and gaps), poryadok=bool(order), intervaly_ne_peresekayutsya=bool(gaps))
    return v

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "pilot"
    if mode == "pilot":
        res = sweep(9000, 20); show(res)
        json.dump(dict(protocol=PROTOCOL, mode=mode, seeds=[9000, 9019], results=res), open("pilot_9000_20_1000.json", "w"), ensure_ascii=False, indent=1)
    elif mode == "confirm":
        res = sweep(20000, 100); show(res); v = verdict(res)
        print(json.dumps(v, ensure_ascii=False, indent=1))
        json.dump(dict(protocol=PROTOCOL, mode=mode, seeds=[20000, 20099], results=res, verdict=v), open("confirm_20000_100_1000.json", "w"), ensure_ascii=False, indent=1)
    elif mode == "sens":
        p = CONDITIONS["P_porog_60_seychas"]; out = {}
        variants = {"baza": {}, "stavka_5%": dict(beta=0.05), "stavka_25%": dict(beta=0.25),
                    "1_raund_v_den": dict(trades_per_day=1), "20_raundov_v_den": dict(trades_per_day=20),
                    "40_zhiteley": dict(N=40), "1000_zhiteley": dict(N=1000)}
        for name, kw in variants.items():
            r = summarize([run(s, p, **kw) for s in range(30000, 30020)]); out[name] = r
            print(f"{name:18s} Джини сер {r['gini_mid']['median']:.3f} кон {r['gini_end']['median']:.3f}  "
                  f"искр на жителя сер {r['money_mid']['median']:.1f} кон {r['money_end']['median']:.1f}  на минимуме {r['atfloor_end']['median']:.2f}")
        json.dump(dict(protocol=PROTOCOL, mode=mode, seeds=[30000, 30019], results=out), open("sens_30000_20_1000.json", "w"), ensure_ascii=False, indent=1)
