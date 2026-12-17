"""Опыт «защищённое детство» (черновик, 17.12.2026). Пилот, не чтение.

Вопрос. Помогает ли защищённое детство обучению окупиться? Гопник: одна и та
же сеть не может одновременно хорошо исследовать мир и использовать то, что
уже умеет; у людей это решено детством, когда за ошибку не умирают, а взрослые
кормят и страхуют. В B1 и N4 обучение было смертельно на смене правила как раз
потому, что защиты не было ни у кого.

Мир и развилка как в N4 (sim/protocol_n4.py): мир B, одна смена правила на
тике SHIFT, общий прогрев до SHIFT - 1, затем копии с одним вмешательством.
Всем живым на развилке ставится одна скорость обучения L, ген скорости не
мутирует.

Условия на каждую дозу L:
  D   без детства (как часть D в N4);
  C   защищённое детство: особь не старше T тиков не умирает от голода
      (энергия поднимается до пола после того, как яд уже научил);
  Y   связанный контроль: та же энергия, которую защита добавила в копии C
      того же семени и той же дозы, тик в тик, но поровну всем живым, а не
      молодым. Отличает «защиту тех, кто учится» от «в мир пришло больше еды».
Плюс:
  CF  детство без обучения: защита есть, обучение после развилки выключено.
      Если детство спасает и здесь, спасает сама защита, а не обучение под ней.
  P   детство за счёт взрослых: та же защита, но добавку молодым оплачивают
      взрослые из своего запаса, энергия в мире не прибавляется. Ближе всего
      к Гопник (взрослые кормят) и не требует связанного контроля.
Защита и связанная раздача действуют WINDOW тиков после смены, потом
снимаются: спасённым считается мир, который дожил до конца уже без помощи.
"""
import numpy as np

from . import protocol_n4 as n4

PROTOCOL = "CHILD-pilot2"
SHIFT = n4.SHIFT
HORIZON = n4.HORIZON
TICKS = n4.TICKS

T_CHILD = 300          # длина детства в тиках (жизнь до 3000, переучивание
                       # в B1 у эволюционировавшей популяции около 150 тиков)
FLOOR = 10.0           # пол энергии для защищённых
WINDOW = 2000          # защита действует 2000 тиков после смены, потом снимается:
                       # спасённым считается мир, доживший до конца без помощи.
                       # Пилот 0 (без срока) показал, что бессрочная защита
                       # кормит мир вечно, около 40 единиц энергии за тик.
DOSES = [0.1, 0.3, 0.6, 1.0]
CF_DOSE = 1.0


def conditions():
    """Имя -> описание. Порядок важен: копия C каждой дозы считается раньше
    связанной копии Y."""
    c = {}
    for L in DOSES:
        c[f"D_L{L:g}"] = dict(kind="D", dose=L, T=0, learning=True)
        c[f"C_L{L:g}"] = dict(kind="C", dose=L, T=T_CHILD, learning=True)
        c[f"Y_L{L:g}"] = dict(kind="Y", dose=L, T=0, learning=True, yoke=f"C_L{L:g}")
        c[f"P_L{L:g}"] = dict(kind="P", dose=L, T=T_CHILD, learning=True)
    c[f"CF_L{CF_DOSE:g}"] = dict(kind="CF", dose=CF_DOSE, T=T_CHILD, learning=False)
    return c


# Пилот 3: детство как защита плюс исследование (Гопник). Решётка 2 на 2:
# защита за счёт взрослых {нет, есть} на исследование молодых {нет, есть}.
# Исследование: доля случайных действий у молодых; действует столько же, сколько
# защита (WINDOW тиков после смены). Плюс бесплатная защита с исследованием.
J_NOISE = 0.10
DOSES3 = [0.3, 0.6, 1.0]


def conditions3():
    c = {}
    for L in DOSES3:
        c[f"D_L{L:g}"] = dict(kind="D", dose=L, T=0, learning=True)
        c[f"J_L{L:g}"] = dict(kind="J", dose=L, T=0, learning=True, explore=True)
        c[f"P_L{L:g}"] = dict(kind="P", dose=L, T=T_CHILD, learning=True)
        c[f"PJ_L{L:g}"] = dict(kind="P", dose=L, T=T_CHILD, learning=True, explore=True)
        c[f"C_L{L:g}"] = dict(kind="C", dose=L, T=T_CHILD, learning=True)
        c[f"CJ_L{L:g}"] = dict(kind="C", dose=L, T=T_CHILD, learning=True, explore=True)
    return c


# Пилот 4: мир с критическим периодом. Пилоты 2 и 3 показали, что в мире, где
# молодые и взрослые учатся одинаково, защита молодых помогает не больше, чем та
# же энергия, розданная всем. По Гопник детство ценно потому, что учатся именно
# молодые. Здесь после развилки у особей старше T_CHILD правило вкуса работает
# со скоростью, умноженной на ADULT_FACTOR, во всех условиях одинаково.
ADULT_FACTOR = 0.1
DOSES4 = [0.3, 0.6]              # пилот 4а на дозах 1,0; 2,5; 4,0 упёрся в потолок (7 семян)


def conditions4():
    c = {}
    for L in DOSES4:
        for k, T in [("D", 0), ("C", T_CHILD), ("P", T_CHILD)]:
            c[f"{k}_L{L:g}"] = dict(kind=k, dose=L, T=T, learning=True, critical=True)
        c[f"Y_L{L:g}"] = dict(kind="Y", dose=L, T=0, learning=True, critical=True,
                              yoke=f"C_L{L:g}")
    return c


# Подтверждающий прогон (черновик, не заморожен). По итогам пилотов 2 и 4:
# два мира на одной развилке. E: молодые и взрослые учатся одинаково (как в N4).
# K: критический период, взрослые учатся в ADULT_FACTOR раз медленнее. В каждом
# мире D, C, Y, P при одной дозе CONFIRM_DOSE. Y связан с C своего мира.
CONFIRM_DOSE = 0.3
SEED_FIRST = 801       # пилоты шли на 701-730
N_CONFIRM = 500       # годных семян; правило годности как в N4 (предок найден,
                      # к развилке не меньше MIN_FORK_POP особей); проверка
                      # достижимости: runs/child/attainability_check.py


def conditions_confirm():
    c = {}
    for w, crit in [("E", False), ("K", True)]:
        for k, T in [("D", 0), ("C", T_CHILD), ("P", T_CHILD)]:
            c[f"{w}_{k}"] = dict(kind=k, dose=CONFIRM_DOSE, T=T, learning=True, critical=crit)
        c[f"{w}_Y"] = dict(kind="Y", dose=CONFIRM_DOSE, T=0, learning=True, critical=crit,
                           yoke=f"{w}_C")
    return c


def fork_child(eng, spec, schedule=None):
    clone, before = n4.fork(eng, n4._spec("C", dose=spec["dose"], learning=spec["learning"]))
    clone.cfg.child_protect_ticks = spec["T"]
    clone.cfg.child_floor = FLOOR
    clone.cfg.child_protect_until = clone.tick + 1 + WINDOW
    clone.cfg.child_paid_by_adults = spec["kind"] == "P"
    if spec.get("critical"):
        clone.cfg.adult_lr_factor = ADULT_FACTOR
        clone.cfg.plastic_ticks = T_CHILD
    if spec.get("explore"):
        clone.cfg.child_action_noise = J_NOISE
        clone.cfg.child_explore_ticks = T_CHILD
        clone.cfg.child_protect_until = clone.tick + 1 + WINDOW
    if spec["kind"] == "Y":
        clone.yoked_schedule = list(schedule or [])
    return clone, before


def measure_seed(seed, conds=None, ticks=TICKS, shift=SHIFT, design=2, **overrides):
    allc = {2: conditions, 3: conditions3, 4: conditions4, 5: conditions_confirm}[design]()
    names = list(allc) if conds is None else list(conds)
    try:
        eng = n4.warmup(seed, shift=shift, **overrides)
    except RuntimeError as e:
        return [dict(key=f"EXCLUDED|seed{seed}", label="EXCLUDED", seed=seed,
                     protocol=PROTOCOL, reason=f"нет предка: {e}", rescued=None)]
    ids = eng.pop.ids()
    shared = dict(tick=eng.tick, n=int(ids.size),
                  age_median=(float(np.median(eng.pop.age[ids])) if ids.size else None),
                  young_share=(float((eng.pop.age[ids] <= T_CHILD).mean()) if ids.size else None))
    if ids.size < n4.MIN_FORK_POP:
        return [dict(key=f"EXCLUDED|seed{seed}", label="EXCLUDED", seed=seed,
                     protocol=PROTOCOL, reason=f"к развилке {ids.size} особей",
                     shared=shared, rescued=None)]
    schedules, rows = {}, []
    for name in names:
        spec = allc[name]
        sched = None
        if spec["kind"] == "Y":
            sched = schedules.get(spec["yoke"])
            if sched is None:                       # копия C не считалась: досчитать
                cc, _ = fork_child(eng, allc[spec["yoke"]])
                n4.run_fork(cc, ticks)
                sched = schedules[spec["yoke"]] = list(cc.child_injected)
        clone, before = fork_child(eng, spec, sched)
        res = n4.run_fork(clone, ticks)
        if spec["kind"] in ("C", "CF"):
            schedules[name] = list(clone.child_injected)
        inj = float(sum(clone.child_injected)) if spec["kind"] in ("C", "CF", "P") else None
        given = float(sum(clone.yoked_given)) if spec["kind"] == "Y" else None
        res.pop("curve", None)
        rows.append(dict(key=f"{name}|seed{seed}", label=name, kind=spec["kind"], seed=seed,
                         protocol=("CHILD-v1" if design == 5 else f"CHILD-pilot{design}"),
                         critical=bool(spec.get("critical")),
                         ticks=ticks, shift=shift, dose=spec["dose"],
                         explore=bool(spec.get("explore")),
                         T=spec["T"], learning=spec["learning"], floor=FLOOR,
                         injected=inj, yoked_given=given, shared=shared,
                         before=dict(n=before.get("n")), **res))
    return rows
