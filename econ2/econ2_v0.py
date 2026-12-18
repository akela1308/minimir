"""ECON-2: сколько денег нужно миру, чтобы обмен услугами не останавливался.

Модель кооператива нянь (Sweeney, Sweeney, 1977; Krugman, 1998). Каждый день житель с вероятностью
p хочет получить услугу ценой 1. Он покупает её, только если после оплаты у него останется запас R.
Оказать услугу согласен житель, который сегодня сам ничего не заказывает и у которого денег меньше T
(насыщение). Сделок в день: не больше числа готовых заказчиков и числа готовых исполнителей.
В конце дня применяется правило мира: сбор rate с суммы сверх theta и пособие до floor.
Запуск: python3 econ2.py pilot | confirm | sens
"""
import json, sys
import numpy as np

PROTOCOL = "ECON2-v1"
M0 = [1, 2, 4, 6, 8, 12, 16, 24, 40]
RULES = {
    "K0_bez_pravil":  dict(floor=None, theta=None),
    "A_posobie":      dict(floor=4.0, theta=None),
    "L_sbor":         dict(floor=None, theta=8.0),
    "P_oba_pravila":  dict(floor=4.0, theta=8.0),
}

def run(seed, m0, rule, N=200, days=1000, p=0.3, R=3.0, T=10.0, rate=0.10):
    rng = np.random.default_rng(seed)
    w = np.full(N, float(m0)); want_tot = 0; done_tot = 0; money = []
    half = days // 2
    for d in range(days):
        want = rng.random(N) < p
        buyers = np.flatnonzero(want & (w - 1.0 >= R))
        sellers = np.flatnonzero(~want & (w < T))
        k = min(len(buyers), len(sellers))
        if k:
            b = rng.permutation(buyers)[:k]; s = rng.permutation(sellers)[:k]
            w[b] -= 1.0; w[s] += 1.0
        if rule["theta"] is not None: w -= rate * np.maximum(w - rule["theta"], 0.0)
        if rule["floor"] is not None: w += np.maximum(rule["floor"] - w, 0.0)
        if d >= half: want_tot += int(want.sum()); done_tot += k; money.append(w.mean())
    return dict(fulfil=done_tot / max(want_tot, 1), money=float(np.mean(money)))

def sweep(first, count, **kw):
    res = {}
    for name, rule in RULES.items():
        res[name] = {}
        for m0 in M0:
            rows = [run(s, m0, rule, **kw) for s in range(first, first + count)]
            f = np.array([r["fulfil"] for r in rows]); m = np.array([r["money"] for r in rows])
            res[name][str(m0)] = dict(fulfil=float(np.median(f)), lo=float(np.percentile(f, 2.5)), hi=float(np.percentile(f, 97.5)), money=float(np.median(m)))
    return res

def show(res):
    print("денег на жителя в начале: " + " ".join(f"{m:>5}" for m in M0))
    for name, r in res.items():
        print(f"{name:15s} выполнено: " + " ".join(f"{r[str(m)]['fulfil']:5.2f}" for m in M0))
        print(f"{'':15s} денег в конце: " + " ".join(f"{r[str(m)]['money']:5.1f}" for m in M0))

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "pilot"
    first, count = dict(pilot=(9000, 20), confirm=(20000, 100), sens=(30000, 20))[mode]
    res = sweep(first, count); show(res)
    json.dump(dict(protocol=PROTOCOL, mode=mode, seeds=[first, first + count - 1], results=res), open(f"{mode}_{first}_{count}.json", "w"), ensure_ascii=False, indent=1)
