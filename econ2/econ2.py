"""ECON-2: размер пособия и порог сбора в мире, где обмен может остановиться. Протокол ECON2-v1.

Модель кооператива нянь (Sweeney, Sweeney, 1977; Krugman, 1998) с разными жителями.
Каждый день житель с вероятностью p хочет получить услугу ценой 1. Он покупает её, только если
после оплаты у него останется его личный запас R_i (целое от 1 до 5). Оказать услугу согласен
житель, который сегодня сам не заказывает и у которого денег меньше личного насыщения
T_i = R_i + G_i (G_i целое от 4 до 10). Сделок в день не больше числа готовых заказчиков и
готовых исполнителей. В конце дня: сбор rate с суммы сверх theta, затем пособие до floor.
Условия: пособие floor и отношение k = theta / floor. Каждое условие считается с двух стартов:
1 и 40 единиц денег на жителя.
Запуск: python3 econ2.py pilot | confirm | sens
"""
import json, sys
import numpy as np

PROTOCOL = "ECON2-v1"
FLOORS = [2, 3, 4, 5, 6]
RATIOS = [1.5, 2, 3, 5]
STARTS = [1, 40]
CONTROLS = {"K0_bez_pravil": (None, None), "A_tolko_posobie_4": (4.0, None), "L_tolko_sbor_8": (None, 8.0)}

def run(seed, m0, floor, theta, N=200, days=1000, p=0.3, rate=0.10):
    rng = np.random.default_rng(seed)
    R = rng.integers(1, 6, N).astype(float); T = R + rng.integers(4, 11, N)
    w = np.full(N, float(m0)); half = days // 2
    want_tot = done = 0; levy_tot = 0.0; money = []; bought = np.zeros(N, bool)
    for d in range(days):
        want = rng.random(N) < p
        buyers = np.flatnonzero(want & (w - 1.0 >= R)); sellers = np.flatnonzero(~want & (w < T))
        k = min(len(buyers), len(sellers))
        if k:
            b = rng.permutation(buyers)[:k]; s = rng.permutation(sellers)[:k]
            w[b] -= 1.0; w[s] += 1.0
        levy = 0.0
        if theta is not None: lv = rate * np.maximum(w - theta, 0.0); w -= lv; levy = float(lv.sum())
        if floor is not None: w += np.maximum(floor - w, 0.0)
        if d >= half:
            want_tot += int(want.sum()); done += k; levy_tot += levy; money.append(w.mean())
            if k: bought[b] = True
    return dict(fulfil=done / max(want_tot, 1), money=float(np.mean(money)), levy_share=levy_tot / max(done, 1), never=float(1 - bought.mean()))

def cell(first, count, floor, theta, **kw):
    out = {}
    for m0 in STARTS:
        rows = [run(s, m0, floor, theta, **kw) for s in range(first, first + count)]
        out[str(m0)] = {k: dict(median=float(np.median([r[k] for r in rows])), lo=float(np.percentile([r[k] for r in rows], 2.5)), hi=float(np.percentile([r[k] for r in rows], 97.5))) for k in rows[0]}
    return out

def sweep(first, count, **kw):
    res = {name: cell(first, count, f, th, **kw) for name, (f, th) in CONTROLS.items()}
    for f in FLOORS:
        for k in RATIOS: res[f"P_f{f}_k{k}"] = cell(first, count, float(f), float(f) * k, **kw)
    return res

def show(res):
    for name in CONTROLS:
        print(f"{name:18s} " + "  ".join(f"старт {m}: выполнено {res[name][str(m)]['fulfil']['median']:.2f}, денег {res[name][str(m)]['money']['median']:.1f}" for m in STARTS))
    for key, title, fmt in [("fulfil", "доля исполненных желаний", "{:.2f}"), ("money", "денег на жителя", "{:.1f}"), ("levy_share", "сбор на одну услугу", "{:.2f}"), ("never", "доля ни разу не купивших", "{:.2f}")]:
        for m in STARTS:
            print(f"-- {title}, старт {m}; строки: пособие, столбцы: порог/пособие " + " ".join(str(k) for k in RATIOS))
            for f in FLOORS: print(f"   {f}: " + " ".join(fmt.format(res[f'P_f{f}_k{k}'][str(m)][key]['median']) for k in RATIOS))

def verdict(res):
    """Критерии раздела 4 предрегистрации, по медианам между семенами."""
    f = lambda name, m: res[name][str(m)]["fulfil"]["median"]
    v = {}
    v["proverka_koda"] = bool(f("K0_bez_pravil", 1) < 0.05 and f("K0_bez_pravil", 40) < 0.05)
    d = max(abs(f(f"P_f{fl}_k{k}", 1) - f(f"P_f{fl}_k{k}", 40)) for fl in FLOORS for k in (1.5, 2))
    v["G1_start_ne_vazhen_pri_tesnom_poroge"] = dict(passed=bool(d < 0.02), max_raznitsa=d)
    low = max(f(f"P_f{fl}_k5", 40) for fl in (3, 4, 5, 6)); gap = f("P_f3_k5", 1) - f("P_f3_k5", 40)
    v["G2_otnoshenie_5_hrupko"] = dict(passed=bool(low < 0.05 and gap > 0.5), max_pri_starte_40=low, razryv_pri_posobii_3=gap)
    cells = ["P_f4_k3", "P_f5_k2", "P_f6_k1.5"]
    mn = min(f(c, m) for c in cells for m in STARTS); lv = [res[c][str(m)]["levy_share"]["median"] for c in cells for m in STARTS]
    v["G3_rabochaya_zona_i_tsena"] = dict(passed=bool(mn >= 0.95 and min(lv) >= 0.03 and max(lv) <= 0.25), min_vypolneno=mn, sbor_min=min(lv), sbor_max=max(lv))
    return v

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "pilot"
    first, count = dict(pilot=(9000, 20), confirm=(20000, 100), sens=(30000, 20))[mode]
    res = sweep(first, count); show(res); v = verdict(res); print(json.dumps(v, ensure_ascii=False, indent=1))
    json.dump(dict(protocol=PROTOCOL, mode=mode, seeds=[first, first + count - 1], results=res, verdict=v), open(f"{mode}_{first}_{count}.json", "w"), ensure_ascii=False, indent=1)
