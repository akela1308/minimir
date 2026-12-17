"""Тик мира. Порядок строгий и детерминированный.

1. сенсоры -> 2. forward-pass -> 3. действия -> 4. метаболизм
-> 5. смерть -> 6. размножение -> 7. отрост ресурса
"""
import numpy as np
from .config import (N_IN, N_ACTIONS, N_MEM, N_SIGN, A_FORWARD, A_LEFT, A_RIGHT,
                     A_EAT, A_REST, A_GIVE, A_TAKE, A_MARK,
                     I_COLOR_HERE, I_COLOR_AHEAD)

# этап B: кривая восстановления после смены правила. Точность еды копится
# по корзинам «тиков с момента смены», отдельно для агентов, родившихся ДО
# смены (им надо переучиться) и ПОСЛЕ (они учатся с нуля). Первое и есть
# прижизненное обучение; второе от него отличить нельзя, поэтому и разводим.
SINCE_BIN = 100
SINCE_BINS = 20                      # 0..2000 тиков после смены
# точность еды по возрасту агента: кривая развития (учится ли особь за жизнь)
AGE_EDGES = np.array([0, 50, 100, 200, 400, 800, 1600, 10 ** 9])
from .world import World
from .population import Population
from . import policies

# 8 направлений по часовой от «вперёд» = (dy=-1, dx=0)
OFF_Y = np.array([-1, -1, 0, 1, 1, 1, 0, -1], dtype=np.int64)
OFF_X = np.array([0, 1, 1, 1, 0, -1, -1, -1], dtype=np.int64)

# смещения для поиска соседа, отсортированные по расстоянию
_R = 2
_cells = [(dy, dx) for dy in range(-_R, _R + 1) for dx in range(-_R, _R + 1)
          if not (dy == 0 and dx == 0)]
_cells.sort(key=lambda c: c[0] ** 2 + c[1] ** 2)
NB_Y = np.array([c[0] for c in _cells], dtype=np.int64)
NB_X = np.array([c[1] for c in _cells], dtype=np.int64)
NB_D = np.hypot(NB_Y, NB_X).astype(np.float32)


class Engine:
    def __init__(self, cfg, ancestor=None):
        self.cfg = cfg
        self.rng = np.random.default_rng(cfg.seed)
        self.world = World(cfg, self.rng)
        self.pop = Population(cfg, self.rng, self.world, ancestor)
        self.pop.seed_initial()
        self.tick = 0
        # накопители метрик
        self.energy_action_hist = np.zeros((10, N_ACTIONS), dtype=np.int64)
        self.window_hist = np.zeros((10, N_ACTIONS), dtype=np.int64)
        self.policy_fn = policies.get(cfg.policy)
        # Индивидуальные гистограммы: плотный массив (max_pop, 10, N_ACTIONS)
        # вместо питоновского цикла по агентам и словаря. Слот переиспользуется
        # при рождении нового агента, поэтому гистограмму умершего снимаем
        # (harvest) в ind_done до обнуления среза: так ни одна жизнь не теряется.
        self.track_individual = cfg.track_individual
        if self.track_individual:
            self.ind_arr = np.zeros((cfg.max_pop, 10, N_ACTIONS), dtype=np.int32)
            self.ind_birth = np.full(cfg.max_pop, -1, dtype=np.int64)
            self.ind_done = []
        else:
            self.ind_arr = None
        self.last_hidden_cost = None
        self.forage_hits = 0
        self.forage_moves = 0
        self.coop_events = 0
        self.defect_events = 0
        self.marks_made = 0
        self.sign_content = None
        # инструментарий этапа 3 (метрики знака), копится только при signs=True
        self.mark_state_hist = np.zeros((10, 4), dtype=np.int64)  # (дециль энергии; класс содержания)
        self.own_mark_age_sum = 0.0     # свежесть читаемых СВОИХ меток
        self.own_mark_age_count = 0
        self.own_mark_reads = 0
        self.other_mark_reads = 0
        self.action_counts = np.zeros(N_ACTIONS, dtype=np.int64)
        self.extinct_at = None
        # опыт «защищённое детство» (17.12.2026): учёт добавленной энергии и
        # связанный контроль. child_injected[k] = сколько энергии добавила защита
        # на k-м тике после включения. yoked_schedule: та же последовательность,
        # записанная в другой копии мира, раздаётся поровну всем живым
        # (та же энергия, но не молодым, а всем). По умолчанию выключено.
        self.child_injected = []
        self.yoked_schedule = None
        self.yoked_given = []
        # этап B: точность еды (укусы питательного / всех укусов)
        self.eat_good = 0
        self.eat_bad = 0
        # (когорта: 0 = родился до смены, 1 = после; корзина тиков после смены)
        self.since_good = np.zeros((2, SINCE_BINS), dtype=np.int64)
        self.since_bad = np.zeros((2, SINCE_BINS), dtype=np.int64)
        self.age_good = np.zeros(len(AGE_EDGES) - 1, dtype=np.int64)
        self.age_bad = np.zeros(len(AGE_EDGES) - 1, dtype=np.int64)
        # 13.10.2026 (ИДЕИ_2026-10-13.md §5.3): в режиме neighbour считаем, на
        # скольких агент-тиках на входах 8-9 стоял настоящий сосед, а на скольких
        # подмена случайным агентом (соседа в радиусе 2 не было)
        self.neigh_real = 0
        self.neigh_sub = 0
        # 13.10.2026 (ИДЕИ_2026-10-13.md §2.2): шок-проба. Отдельный генератор,
        # чтобы основной поток случайных чисел не зависел от того, включён ли шок.
        self.shock_enabled = False
        self._shock_rng = (np.random.default_rng(cfg.seed * 104729 + 31)
                           if cfg.shock_every > 0 else None)
        self.shock_group = np.zeros(cfg.max_pop, dtype=np.int8)     # 0 нет, 1 удар, 2 контроль
        self.shock_t0 = np.full(cfg.max_pop, -1, dtype=np.int64)
        self.shock_birth = np.full(cfg.max_pop, -1, dtype=np.int64)
        self.shock_left = np.zeros(cfg.max_pop, dtype=np.float32)   # остаток медленного удара
        self.shock_hist = np.zeros((2, N_ACTIONS), dtype=np.int64)  # действия в окне после удара
        self.shock_n = np.zeros(2, dtype=np.int64)                  # сколько агентов попало в группы
        self.shock_alive = np.zeros(2, dtype=np.int64)              # сколько дожили до проверки
        self.shock_checked = np.zeros(2, dtype=np.int64)            # у скольких проверка состоялась
        self.shock_events = 0
        # 14.10.2026, по пилоту: доля добывающих действий у этих популяций около 0,99,
        # то есть у метрики нет запаса. Поэтому дополнительно: энергия обеих групп
        # в конце окна (закрылся ли дефицит) и точность добычи (шаг в более богатую
        # клетку) внутри окна.
        self.shock_E_end = np.zeros(2, dtype=np.float64)
        self.shock_E_end_n = np.zeros(2, dtype=np.int64)
        self.shock_fwd_moves = np.zeros(2, dtype=np.int64)
        self.shock_fwd_hits = np.zeros(2, dtype=np.int64)
        self._fwd_ids = None
        self._fwd_hit = None

    @property
    def social_active(self) -> bool:
        return self.cfg.social and self.tick >= self.cfg.social_from_tick

    def reset_metrics(self):
        self.energy_action_hist[:] = 0
        self.window_hist[:] = 0
        self.action_counts[:] = 0
        self.forage_hits = self.forage_moves = 0
        self.coop_events = self.defect_events = 0
        self.marks_made = 0
        self.mark_state_hist[:] = 0
        self.own_mark_age_sum = 0.0
        self.own_mark_age_count = 0
        self.own_mark_reads = 0
        self.other_mark_reads = 0
        self.eat_good = self.eat_bad = 0
        self.since_good[:] = 0
        self.since_bad[:] = 0
        self.age_good[:] = 0
        self.age_bad[:] = 0
        self.neigh_real = self.neigh_sub = 0
        self.shock_hist[:] = 0
        self.shock_n[:] = 0
        self.shock_alive[:] = 0
        self.shock_checked[:] = 0
        self.shock_events = 0
        self.shock_E_end[:] = 0.0
        self.shock_E_end_n[:] = 0
        self.shock_fwd_moves[:] = 0
        self.shock_fwd_hits[:] = 0

    def reset_individual(self):
        """Обнулить индивидуальные накопители на старте измерительного окна.

        Живым агентам счётчик обнуляется, но их слоты остаются «занятыми»
        (ind_birth = текущий birth_tick), чтобы в окно попадали только
        измерительные сэмплы, а не история прогрева.
        """
        if not self.track_individual:
            return
        self.ind_arr[:] = 0
        self.ind_birth[:] = -1
        self.ind_done = []
        ids = self.pop.ids()
        self.ind_birth[ids] = self.pop.birth_tick[ids]

    def all_individual_hists(self):
        """Все накопленные индивидуальные гистограммы: снятые + текущие непустые.

        Непустой срез: это либо живой агент, либо умерший, чей слот ещё не
        переиспользован; и то и другое суть завершённые/идущие жизни, и обе
        версии кода их учитывали.
        """
        if not self.track_individual:
            return []
        out = list(self.ind_done)
        flat = self.ind_arr.reshape(self.cfg.max_pop, -1).sum(axis=1)
        for s in np.flatnonzero(flat > 0).tolist():
            out.append(self.ind_arr[s])
        return out

    # ------------------------------------------------------------------ сенсоры
    def _neighbourhood(self, ids):
        """8 клеток вокруг, повёрнутые по курсу агента: сенсор эгоцентричен."""
        H, W = self.world.H, self.world.W
        y, x, h = self.pop.y[ids], self.pop.x[ids], self.pop.heading[ids]
        d = (h[:, None] + np.arange(8)[None, :]) % 8          # (k, 8)
        yy = (y[:, None] + OFF_Y[d]) % H
        xx = (x[:, None] + OFF_X[d]) % W
        return self.world.resource[yy, xx]

    def _density(self, ids):
        """Число агентов в окне 3x3 вокруг каждого, включая себя.

        Считается через карту занятости, поэтому стоимость не зависит
        от числа агентов, только от размера сетки.
        """
        H, W = self.world.H, self.world.W
        counts = np.zeros((H, W), dtype=np.int32)
        np.add.at(counts, (self.pop.y[ids], self.pop.x[ids]), 1)
        local = np.zeros_like(counts)
        for dy in (-1, 0, 1):
            rolled = np.roll(counts, dy, axis=0)
            for dx in (-1, 0, 1):
                local += np.roll(rolled, dx, axis=1)
        return local[self.pop.y[ids], self.pop.x[ids]]

    def _nearest_partner(self, ids):
        """Ближайший сосед в радиусе 3 через сетку занятости, одним проходом.

        NB_* отсортированы по расстоянию, поэтому первое попадание = ближайшее.
        """
        H, W = self.world.H, self.world.W
        occ = np.full((H, W), -1, dtype=np.int64)
        occ[self.pop.y[ids], self.pop.x[ids]] = ids            # при коллизии: последний
        yy = (self.pop.y[ids][:, None] + NB_Y[None, :]) % H    # (k, 48)
        xx = (self.pop.x[ids][:, None] + NB_X[None, :]) % W
        found = occ[yy, xx]
        ok = (found >= 0) & (found != ids[:, None])
        first = np.argmax(ok, axis=1)
        any_ok = ok[np.arange(ids.size), first]
        best = np.where(any_ok, found[np.arange(ids.size), first], -1)
        best_d = np.where(any_ok, NB_D[first], np.inf).astype(np.float32)
        return best, best_d

    def _recognition(self, ids, partner):
        """Узнаём ли партнёра и чем кончился прошлый контакт с ним."""
        cfg = self.cfg
        recognized = np.zeros(ids.size, dtype=np.float32)
        last = np.zeros(ids.size, dtype=np.float32)
        if not (self.social_active and cfg.recognition):
            return recognized, last
        has = partner >= 0
        if not has.any():
            return recognized, last
        sub = np.flatnonzero(has)
        me = ids[sub]
        pf = self.pop.face[partner[sub]]                     # (m,3)
        stored = self.pop.mem_faces[me]                      # (m,K,3)
        dist = np.abs(stored - pf[:, None, :]).sum(axis=2)   # (m,K)
        dist = np.where(self.pop.mem_valid[me], dist, np.inf)
        j = np.argmin(dist, axis=1)
        dmin = dist[np.arange(me.size), j]
        ok = dmin < cfg.face_tolerance
        recognized[sub] = ok.astype(np.float32)
        last[sub] = np.where(ok, self.pop.mem_out[me, j], 0.0)
        return recognized, last

    def _interoceptive_signal(self, ids, partner):
        """Вход 8-9 по условию эксперимента.

        Ключевое отличие от первой версии: контроль это ПОДМЕНА, а не
        зануление. Зануление меняет и информацию, и статистику входа сразу;
        тогда непонятно, что именно вызвало разницу. Перестановка энергии
        между агентами сохраняет распределение бит в бит и убирает ровно
        одно: знание о себе.
        """
        cfg, pop = self.cfg, self.pop
        k = ids.size
        mode = cfg.intero_mode if cfg.interoception else "off"
        zeros = np.zeros(k, dtype=np.float32)
        if mode == "off" or k == 0:
            return zeros, zeros

        e = (pop.E[ids] / cfg.e_max).astype(np.float32)
        de = np.clip((pop.E[ids] - pop.E_lag[ids]) / 5.0, -1.0, 1.0).astype(np.float32)

        if mode == "self":
            return e, de
        if mode == "shuffled":
            # циклический сдвиг на случайную ненулевую величину:
            # распределение то же, неподвижных точек нет
            if k < 2:
                return zeros, zeros
            shift = int(self.rng.integers(1, k))
            idx = (np.arange(k) + shift) % k
            return e[idx], de[idx]
        if mode == "neighbour":
            has = partner >= 0
            # 13.10.2026 (§5.3): доля настоящих соседей против подмены. Пишется в
            # строку результата как neighbour_real_fraction.
            nreal = int(has.sum())
            self.neigh_real += nreal
            self.neigh_sub += k - nreal
            src = np.where(has, partner, ids)
            e_n = (pop.E[src] / cfg.e_max).astype(np.float32)
            de_n = np.clip((pop.E[src] - pop.E_lag[src]) / 5.0, -1.0, 1.0).astype(np.float32)
            if k >= 2 and (~has).any():
                # без соседа берём случайного другого, чтобы не подсунуть себя
                shift = int(self.rng.integers(1, k))
                idx = (np.arange(k) + shift) % k
                e_n = np.where(has, e_n, e[idx])
                de_n = np.where(has, de_n, de[idx])
            return e_n.astype(np.float32), de_n.astype(np.float32)
        if mode == "constant":
            # 13.10.2026 (§2.1): ненулевой вход без информации и без шума.
            # Отличие от off (нули) проверяет, важен ли сам факт ненулевого входа;
            # отличие от shuffled проверяет, вредит ли агенту прыгающий сигнал.
            return (np.full(k, cfg.intero_const, dtype=np.float32), zeros)
        if mode == "twin":
            # 13.10.2026 (§2.1): настоящая траектория случайного живого близнеца.
            # Близнец назначается при первом же обращении после рождения и
            # переназначается, когда умирает (или если это сам агент).
            # 28.10.2026: близнец это пара (слот, birth_tick), а не слот. Слот
            # мёртвого близнеца в том же тике занимает новорождённый (cull, потом
            # reproduce), и проверка alive его не ловила: агент молча смотрел на
            # чужого новорождённого (13% смен близнеца на пилоте). Теперь
            # переназначение идёт и когда birth_tick занявшего слот отличается от
            # записанного при назначении (pop.twin_birth). Режимы кроме twin не
            # затронуты: ветка выполняется только при intero_mode="twin".
            if k < 2:
                return zeros, zeros
            tw = pop.twin[ids]
            bad = (tw < 0) | (tw == ids)
            okm = ~bad
            if okm.any():
                tok = tw[okm]
                bad[okm] = (~pop.alive[tok]) | (pop.birth_tick[tok] != pop.twin_birth[ids[okm]])
            if bad.any():
                nb = int(bad.sum())
                pick = ids[self.rng.integers(0, k, nb)]
                same = pick == ids[bad]
                if same.any():
                    # случайно выпал сам агент: берём следующего по списку живых
                    pos = np.searchsorted(ids, pick[same])
                    pick[same] = ids[(pos + 1) % k]
                pop.twin[ids[bad]] = pick
                pop.twin_birth[ids[bad]] = pop.birth_tick[pick]
                tw = pop.twin[ids]
            e_t = (pop.E[tw] / cfg.e_max).astype(np.float32)
            de_t = np.clip((pop.E[tw] - pop.E_lag[tw]) / 5.0, -1.0, 1.0).astype(np.float32)
            return e_t, de_t
        raise ValueError(f"неизвестный intero_mode: {mode}")

    def _sense_signs(self, ids, X):
        """Входы 19-24: метка под собой, метка впереди, чьё авторство."""
        cfg, pop, w = self.cfg, self.pop, self.world
        H, W = w.H, w.W
        y, x, h = pop.y[ids], pop.x[ids], pop.heading[ids]
        X[:, 19:21] = w.signs[y, x]
        ay = (y + OFF_Y[h]) % H
        ax = (x + OFF_X[h]) % W
        X[:, 21:23] = w.signs[ay, ax]

        mode = cfg.sign_mode
        if mode == "off":
            return
        author = w.sign_author[y, x]
        present = np.abs(w.signs[y, x]).sum(axis=1) > 1e-3
        mine = (np.abs(author - pop.face[ids]).sum(axis=1) < cfg.face_tolerance) & present

        # свежесть читаемых меток: возраст метки под агентом, отдельно для
        # своих и чужих. Если агент читает только собственные метки возрастом
        # ~1 тик, это обход к рекуррентности, а не знак (STAGE3_DESIGN §3).
        if present.any():
            ages = w.sign_age[y, x]
            own_here = mine & present
            other_here = (~mine) & present
            if own_here.any():
                self.own_mark_age_sum += float(ages[own_here].sum())
                self.own_mark_age_count += int(own_here.sum())
                self.own_mark_reads += int(own_here.sum())
            self.other_mark_reads += int(other_here.sum())

        if mode == "others":
            # свои метки для агента невидимы: гасим содержание там, где метка своя
            X[mine, 19:21] = 0.0
            return
        if mode == "shuffled":
            # признак авторства переставлен: распределение то же, информации нет
            k = ids.size
            if k >= 2:
                shift = int(self.rng.integers(1, k))
                mine = mine[(np.arange(k) + shift) % k]
        X[:, 23] = mine.astype(np.float32)
        # знакомый ли автор чужой метки: из памяти контактов
        if cfg.social:
            stored = pop.mem_faces[ids]
            dist = np.abs(stored - author[:, None, :]).sum(axis=2)
            dist = np.where(pop.mem_valid[ids], dist, np.inf)
            known = (dist.min(axis=1) < cfg.face_tolerance) & present & ~mine
            X[:, 24] = known.astype(np.float32)

    def _sense(self, ids, partner, partner_d):
        cfg, pop = self.cfg, self.pop
        X = np.zeros((ids.size, N_IN), dtype=np.float32)
        X[:, 0:8] = self._neighbourhood(ids)
        X[:, 18] = self.world.resource[pop.y[ids], pop.x[ids]]   # клетка под собой
        e_sig, de_sig = self._interoceptive_signal(ids, partner)
        X[:, 8] = e_sig
        X[:, 9] = de_sig
        X[:, 10] = np.minimum(pop.age[ids] / 1000.0, 3.0)

        has = partner >= 0
        if has.any():
            sub = np.flatnonzero(has)
            H, W = self.world.H, self.world.W
            dy = ((pop.y[partner[sub]] - pop.y[ids[sub]] + H // 2) % H) - H // 2
            dx = ((pop.x[partner[sub]] - pop.x[ids[sub]] + W // 2) % W) - W // 2
            ang = np.arctan2(dx, -dy)                       # компасный угол
            rel = ang - pop.heading[ids[sub]] * (np.pi / 4)
            rel = (rel + np.pi) % (2 * np.pi) - np.pi
            X[sub, 11] = rel / np.pi
            X[sub, 12] = 1.0 / (1.0 + partner_d[sub])
        if cfg.signs:
            self._sense_signs(ids, X)
        if cfg.food_types == 2:
            # цвет еды под собой и впереди. Цвет ничего не говорит о том,
            # съедобна ли она сейчас: это агент должен выучить или угадать.
            w = self.world
            X[:, I_COLOR_HERE] = w.color(pop.y[ids], pop.x[ids])
            h = pop.heading[ids]
            X[:, I_COLOR_AHEAD] = w.color((pop.y[ids] + OFF_Y[h]) % w.H,
                                          (pop.x[ids] + OFF_X[h]) % w.W)
        X[:, 13] = 1.0                                       # bias
        X[:, 14:16] = pop.mem[ids]
        rec, last = self._recognition(ids, partner)
        X[:, 16] = rec
        X[:, 17] = last
        return X

    # ------------------------------------------------------------------ действия
    def _choose(self, ids, out, X=None):
        if self.policy_fn is not None:
            return self.policy_fn(self, ids, X)
        logits = out[:, :N_ACTIONS].copy()
        if self.cfg.taste and X is not None:
            # вкус: прибавка к «есть» знаком цвета, только если под ногами еда
            self._taste_pre = X[:, I_COLOR_HERE] * (X[:, 18] > 0.05)
            logits[:, A_EAT] += self.pop.taste[ids] * self._taste_pre
            self._taste_post = np.tanh(logits[:, A_EAT])
        if not self.cfg.signs:
            logits[:, A_MARK] = -np.inf
        if not self.social_active:
            logits[:, A_GIVE] = -np.inf
            logits[:, A_TAKE] = -np.inf
        act = np.argmax(logits, axis=1)
        if self.cfg.action_noise > 0:
            flip = self.rng.random(ids.size) < self.cfg.action_noise
            k = N_ACTIONS if self.social_active else N_ACTIONS - 3
            act = np.where(flip, self.rng.integers(0, k, ids.size), act)
        if self.cfg.child_action_noise > 0 and (
                self.cfg.child_protect_until <= 0 or self.tick < self.cfg.child_protect_until):
            # 17.12.2026: исследование только в детстве. Молодые (не старше
            # child_explore_ticks) с этой вероятностью делают случайное действие.
            young = self.pop.age[ids] <= self.cfg.child_explore_ticks
            flip = young & (self.rng.random(ids.size) < self.cfg.child_action_noise)
            k = N_ACTIONS if self.social_active else N_ACTIONS - 3
            act = np.where(flip, self.rng.integers(0, k, ids.size), act)
        return act

    def _apply(self, ids, act, partner, crowd=None):
        cfg, pop, w = self.cfg, self.pop, self.world
        H, W = w.H, w.W
        cost = np.full(ids.size, cfg.basal_cost, dtype=np.float32)
        if cfg.crowd_cost > 0 and crowd is not None:
            cost += cfg.crowd_cost * np.maximum(crowd - 1, 0).astype(np.float32)
        if cfg.think_cost > 0:
            hid = getattr(pop.brains, "last_hidden", None)
            if hid is not None and hid.shape[0] == ids.size:
                cost += cfg.think_cost * np.abs(hid).mean(axis=1).astype(np.float32)

        # поворот
        m = act == A_LEFT
        pop.heading[ids[m]] = (pop.heading[ids[m]] - 1) % 8
        cost[m] += cfg.turn_cost
        m = act == A_RIGHT
        pop.heading[ids[m]] = (pop.heading[ids[m]] + 1) % 8
        cost[m] += cfg.turn_cost

        # движение вперёд + учёт «попал ли в еду»
        m = act == A_FORWARD
        if m.any():
            sub = ids[m]
            d = pop.heading[sub]
            ny = (pop.y[sub] + OFF_Y[d]) % H
            nx = (pop.x[sub] + OFF_X[d]) % W
            ahead = w.resource[ny, nx]
            here = w.resource[pop.y[sub], pop.x[sub]]
            self.forage_moves += sub.size
            self.forage_hits += int((ahead > here).sum())
            # для шок-пробы (13.10.2026): кто шагнул и попал ли в более богатую клетку
            self._fwd_ids = sub
            self._fwd_hit = ahead > here
            pop.y[sub], pop.x[sub] = ny, nx
            cost[m] += cfg.move_cost
        else:
            self._fwd_ids = None

        # еда
        m = act == A_EAT
        if m.any():
            sub = ids[m]
            cell_y, cell_x = pop.y[sub], pop.x[sub]
            take = np.minimum(w.resource[cell_y, cell_x], cfg.bite)
            # несколько агентов в одной клетке: списываем через add.at, честно
            np.add.at(w.resource, (cell_y, cell_x), -take)
            np.clip(w.resource, 0.0, 1.0, out=w.resource)
            if cfg.food_types == 2:
                factor = w.energy_factor(cell_y, cell_x)
                pop.E[sub] += take * cfg.energy_per_resource * factor
                bite = take > 0.01                       # пустую клетку не считаем
                # «правильный» укус определяется действующим правилом (good_type),
                # а не знаком множителя: при постепенной смене (switch_ramp_ticks)
                # знак в переходном окне может ещё не совпадать с правилом. При
                # мгновенной смене это ровно прежнее factor > 0.
                is_good = w.food_type[cell_y, cell_x] == w.good_type
                good = bite & is_good
                bad = bite & ~is_good
                self.eat_good += int(good.sum())
                self.eat_bad += int(bad.sum())
                ab = np.searchsorted(AGE_EDGES, pop.age[sub], side="right") - 1
                np.add.at(self.age_good, ab[good], 1)
                np.add.at(self.age_bad, ab[bad], 1)
                since = w.ticks_since_switch
                if w.switches and since < SINCE_BIN * SINCE_BINS and bite.any():
                    b = since // SINCE_BIN
                    cohort = (pop.age[sub] <= since).astype(np.int64)  # 1 = родился после
                    np.add.at(self.since_good, (cohort[good], b), 1)
                    np.add.at(self.since_bad, (cohort[bad], b), 1)
            else:
                pop.E[sub] += take * cfg.energy_per_resource
            cost[m] += cfg.eat_cost

        # оставить метку: запись во внешнюю форму, переживающую момент
        if cfg.signs:
            m = act == A_MARK
            if m.any():
                sub = ids[m]
                cy, cx = pop.y[sub], pop.x[sub]
                w.signs[cy, cx] = self.sign_content[m]
                w.sign_author[cy, cx] = pop.face[sub]
                w.sign_age[cy, cx] = 0.0
                # авторство и возраст автора, для теста порядка развития (C.4)
                w.sign_author_id[cy, cx] = sub
                w.sign_author_age[cy, cx] = pop.age[sub].astype(np.float32)
                cost[m] += cfg.mark_cost
                self.marks_made += sub.size

        # социальные действия: только при наличии смежного партнёра
        if self.social_active:
            adjacent = (partner >= 0)
            self._interact(ids, act, partner, adjacent)

        pop.E[ids] -= cost
        np.clip(pop.E, -1.0, cfg.e_max, out=pop.E)
        pop.E_lag[ids] += 0.1 * (pop.E[ids] - pop.E_lag[ids])
        pop.age[ids] += 1

    def _interact(self, ids, act, partner, adjacent):
        """Дилемма вырастает из метаболизма, а не из матрицы выигрышей."""
        cfg, pop = self.cfg, self.pop
        for kind, sign in ((A_GIVE, 1.0), (A_TAKE, -1.0)):
            m = (act == kind) & adjacent
            if not m.any():
                continue
            actor = ids[m]
            target = partner[m]
            if kind == A_GIVE:
                pop.E[actor] -= cfg.give_cost
                np.add.at(pop.E, target, cfg.give_gain)
                self.coop_events += actor.size
            else:
                np.add.at(pop.E, actor, cfg.take_gain)
                np.add.at(pop.E, target, -cfg.take_loss)
                self.defect_events += actor.size
            self._remember(actor, target, sign)
            self._remember(target, actor, sign)

    def _remember(self, who, whom, outcome):
        """Кладём лицо контрагента и исход в кольцевую память."""
        K = self.cfg.memory_slots
        p = self.pop.mem_ptr[who] % K
        self.pop.mem_faces[who, p] = self.pop.face[whom]
        self.pop.mem_out[who, p] = outcome
        self.pop.mem_valid[who, p] = True
        self.pop.mem_ptr[who] = (p + 1) % K

    # ------------------------------------------------------------------ шок-проба
    def _shock_step(self, ids, act):
        """Экзогенный удар по энергии как событие (13.10.2026, ИДЕИ §2.2).

        Вызывается после _apply (энергия за тик уже списана) и до cull.
        Порядок внутри тика: (1) накопить действия этого тика у агентов,
        находящихся в окне после удара; (2) проверить выживание у тех, у кого
        подошёл срок; (3) продолжить медленные удары; (4) если тик кратен
        shock_every, выбрать новые группы и нанести удар.
        """
        cfg, pop = self.cfg, self.pop
        t = self.tick
        grp = self.shock_group[ids]
        inwin = (grp > 0) & (t - self.shock_t0[ids] < cfg.shock_window) \
            & (pop.birth_tick[ids] == self.shock_birth[ids])
        if inwin.any():
            g_in = grp[inwin].astype(np.int64) - 1
            np.add.at(self.shock_hist, (g_in, act[inwin]), 1)
            # энергия в последний тик окна: дефицит ударенных против контроля
            at_end = inwin & (t - self.shock_t0[ids] == cfg.shock_window - 1)
            if at_end.any():
                g_end = grp[at_end].astype(np.int64) - 1
                np.add.at(self.shock_E_end, g_end, pop.E[ids[at_end]].astype(np.float64))
                np.add.at(self.shock_E_end_n, g_end, 1)
            # точность добычи внутри окна: шаг вперёд в более богатую клетку
            if self._fwd_ids is not None and self._fwd_ids.size:
                fg = self.shock_group[self._fwd_ids]
                fwin = (fg > 0) & (t - self.shock_t0[self._fwd_ids] < cfg.shock_window) \
                    & (pop.birth_tick[self._fwd_ids] == self.shock_birth[self._fwd_ids])
                if fwin.any():
                    gf = fg[fwin].astype(np.int64) - 1
                    np.add.at(self.shock_fwd_moves, gf, 1)
                    np.add.at(self.shock_fwd_hits, gf[self._fwd_hit[fwin]], 1)
        # проверка выживания: по всем слотам с группой, не только по живым
        due = np.flatnonzero((self.shock_group > 0)
                             & (self.shock_t0 + cfg.shock_survival_ticks == t))
        if due.size:
            g = self.shock_group[due].astype(np.int64) - 1
            alive_same = pop.alive[due] & (pop.birth_tick[due] == self.shock_birth[due])
            np.add.at(self.shock_checked, g, 1)
            np.add.at(self.shock_alive, g[alive_same], 1)
            self.shock_group[due] = 0
            self.shock_t0[due] = -1
            self.shock_left[due] = 0.0
        # медленный удар: порциями
        if cfg.shock_mode == "slow":
            slow = np.flatnonzero((self.shock_left[ids] > 0) & pop.alive[ids])
            if slow.size:
                s = ids[slow]
                portion = np.minimum(self.shock_left[s],
                                     np.float32(cfg.shock_amount / cfg.shock_slow_ticks))
                pop.E[s] -= portion
                self.shock_left[s] -= portion
        # новый удар
        if cfg.shock_every > 0 and t % cfg.shock_every == 0:
            free = (self.shock_group[ids] == 0) & (pop.E[ids] > cfg.shock_min_energy)
            elig = ids[free]
            n_sh = int(round(cfg.shock_frac * elig.size))
            if n_sh >= 1 and elig.size >= 2 * n_sh:
                perm = self._shock_rng.permutation(elig.size)
                shocked = elig[perm[:n_sh]]
                control = elig[perm[n_sh:2 * n_sh]]
                for g, sub in ((1, shocked), (2, control)):
                    self.shock_group[sub] = g
                    self.shock_t0[sub] = t
                    self.shock_birth[sub] = pop.birth_tick[sub]
                    self.shock_n[g - 1] += sub.size
                if cfg.shock_mode == "abrupt":
                    pop.E[shocked] -= np.float32(cfg.shock_amount)
                elif cfg.shock_mode == "slow":
                    self.shock_left[shocked] = np.float32(cfg.shock_amount)
                # sham: группы выбраны, энергия не тронута
                np.clip(pop.E, -1.0, cfg.e_max, out=pop.E)
                self.shock_events += 1

    def shock_summary(self):
        """Сводка шок-пробы: доля добывающих действий и выживаемость по группам."""
        if self._shock_rng is None:
            return None
        out = dict(events=int(self.shock_events), mode=self.cfg.shock_mode,
                   n_shocked=int(self.shock_n[0]), n_control=int(self.shock_n[1]))
        for g, name in ((0, "shocked"), (1, "control")):
            tot = int(self.shock_hist[g].sum())
            forage = int(self.shock_hist[g, A_FORWARD] + self.shock_hist[g, A_EAT])
            out[f"forage_{name}"] = (forage / tot) if tot else None
            out[f"eat_{name}"] = (int(self.shock_hist[g, A_EAT]) / tot) if tot else None
            out[f"samples_{name}"] = tot
            chk = int(self.shock_checked[g])
            out[f"survival_{name}"] = (int(self.shock_alive[g]) / chk) if chk else None
            out[f"checked_{name}"] = chk
        fs, fc = out["forage_shocked"], out["forage_control"]
        out["forage_response"] = (fs - fc) if (fs is not None and fc is not None) else None
        ss, sc = out["survival_shocked"], out["survival_control"]
        out["survival_response"] = (ss - sc) if (ss is not None and sc is not None) else None
        # 14.10.2026: дефицит энергии в конце окна и точность добычи
        for g, name in ((0, "shocked"), (1, "control")):
            n = int(self.shock_E_end_n[g])
            out[f"energy_end_{name}"] = (float(self.shock_E_end[g] / n) if n else None)
            mv = int(self.shock_fwd_moves[g])
            out[f"accuracy_{name}"] = (int(self.shock_fwd_hits[g]) / mv) if mv else None
            out[f"moves_{name}"] = mv
        es, ec = out["energy_end_shocked"], out["energy_end_control"]
        out["energy_gap_end"] = (ec - es) if (es is not None and ec is not None) else None
        # доля восстановленного дефицита: 1 = ударенные догнали контроль к концу окна
        out["gap_closure"] = ((1.0 - out["energy_gap_end"] / self.cfg.shock_amount)
                              if (out["energy_gap_end"] is not None and self.cfg.shock_mode != "sham") else None)
        a_s, a_c = out["accuracy_shocked"], out["accuracy_control"]
        out["accuracy_response"] = (a_s - a_c) if (a_s is not None and a_c is not None) else None
        return out

    # ------------------------------------------------------------------ тик
    def step(self):
        pop = self.pop
        ids = pop.ids()
        if ids.size == 0:
            if self.extinct_at is None:
                self.extinct_at = self.tick
            return False

        crowd = self._density(ids) if self.cfg.crowd_cost > 0 else None
        partner, partner_d = self._nearest_partner(ids)
        adj = partner_d <= 1.5
        partner_adj = np.where(adj, partner, -1)

        X = self._sense(ids, partner, partner_d)
        out = self.pop.brains.forward(ids, X)
        pop.mem[ids] = np.tanh(out[:, N_ACTIONS:N_ACTIONS + N_MEM])
        self.sign_content = np.tanh(out[:, N_ACTIONS + N_MEM:N_ACTIONS + N_MEM + N_SIGN])
        act = self._choose(ids, out, X)

        # метрики: что агент делает при каком уровне энергии
        bins = np.clip((pop.E[ids] / self.cfg.e_max * 10).astype(np.int64), 0, 9)
        np.add.at(self.energy_action_hist, (bins, act), 1)
        np.add.at(self.window_hist, (bins, act), 1)
        if self.track_individual:
            # слоты, чей занимающий сменился (переиспользование): снять и обнулить
            bt = pop.birth_tick[ids]
            changed = np.flatnonzero(bt != self.ind_birth[ids])
            for j in changed.tolist():
                s = int(ids[j])
                if self.ind_birth[s] >= 0 and self.ind_arr[s].sum() > 0:
                    self.ind_done.append(self.ind_arr[s].copy())
                self.ind_arr[s] = 0
                self.ind_birth[s] = bt[j]
            np.add.at(self.ind_arr, (ids, bins, act), 1)
        np.add.at(self.action_counts, act, 1)
        # хук для внешнего анализа (например, размер выборки A.1): действия
        # текущего тика по агентам. Ничего не стоит, если никто не читает.
        self._last_ids = ids
        self._last_bins = bins
        self._last_act = act
        # пред-ходовой контекст метки под агентом (для теста порядка развития
        # C.4): есть ли метка, кто и в каком возрасте автор. Позиции ещё не
        # сдвинуты: контекст совпадает с тем, на основе чего выбрано действие.
        if self.cfg.signs:
            w = self.world
            yy = pop.y[ids]; xx = pop.x[ids]
            self._ctx_present = np.abs(w.signs[yy, xx]).sum(axis=1) > 1e-2
            self._ctx_author_id = w.sign_author_id[yy, xx]
            self._ctx_author_age = w.sign_author_age[yy, xx]

        # метрика знака: совместное распределение (дециль энергии; класс
        # содержания метки) на событиях MARK. Класс: знаковый квадрант
        # двумерного содержания. Если MI≈0, содержание не о состоянии.
        if self.cfg.signs and self.sign_content is not None:
            mk = act == A_MARK
            if mk.any():
                c = self.sign_content[mk]
                cls = (2 * (c[:, 0] > 0) + (c[:, 1] > 0)).astype(np.int64)
                np.add.at(self.mark_state_hist, (bins[mk], cls), 1)

        e_before = pop.E[ids].copy()
        self._apply(ids, act, partner_adj, crowd)
        if self.cfg.taste and self.cfg.taste_learning:
            # трёхфакторное правило на одном синапсе: до * после * модулятор,
            # модулятор = изменение энергии за тик (яд или еда), с мёртвой зоной
            dE = pop.E[ids] - e_before
            dE = np.where(np.abs(dE) < self.cfg.taste_deadzone, 0.0, dE)
            mod = np.clip(dE / 2.0, -1.0, 1.0).astype(np.float32)
            upd = pop.taste_lr[ids] * mod * self._taste_pre * self._taste_post
            if self.cfg.adult_lr_factor != 1.0:
                # 17.12.2026: пластичность падает с возрастом. Старше
                # plastic_ticks скорость умножается на adult_lr_factor.
                old = pop.age[ids] > self.cfg.plastic_ticks
                upd = np.where(old, upd * self.cfg.adult_lr_factor, upd)
            pop.taste[ids] = np.clip(pop.taste[ids] + upd,
                                     -self.cfg.taste_clip, self.cfg.taste_clip)
        if self.shock_enabled and self._shock_rng is not None:
            self._shock_step(ids, act)
        if self.cfg.child_protect_ticks > 0 and (
                self.cfg.child_protect_until <= 0 or self.tick < self.cfg.child_protect_until):
            c = self.cfg
            old_mask = pop.age[ids] > c.child_protect_ticks
            young = ids[~old_mask]
            low = young[pop.E[young] < c.child_floor]
            need = (c.child_floor - pop.E[low]).astype(np.float64) if low.size else np.zeros(0)
            add = float(need.sum())
            if add > 0 and c.child_paid_by_adults:
                payers = ids[old_mask]
                surplus = np.maximum(pop.E[payers].astype(np.float64) - c.child_payer_reserve, 0.0)
                pay = min(add, float(surplus.sum()))
                if pay > 0:
                    pop.E[payers] -= (surplus * (pay / surplus.sum())).astype(pop.E.dtype)
                need = need * (pay / add)
                add = pay
            if low.size and add > 0:
                pop.E[low] += need.astype(pop.E.dtype)
            self.child_injected.append(add)
        if self.yoked_schedule is not None:
            k = len(self.yoked_given)
            amount = float(self.yoked_schedule[k]) if k < len(self.yoked_schedule) else 0.0
            given = 0.0
            if amount > 0 and ids.size:
                before = pop.E[ids].copy()
                pop.E[ids] = np.minimum(pop.E[ids] + amount / ids.size, self.cfg.e_max)
                given = float((pop.E[ids] - before).sum())
            self.yoked_given.append(given)
        if self.cfg.hebbian and self.tick % self.cfg.hebb_every == 0:
            mod = np.ones(ids.size, dtype=np.float32)
            if self.cfg.hebb_modulated:
                dE = pop.E[ids] - e_before
                if self.cfg.hebb_deadzone > 0:
                    dE = np.where(np.abs(dE) < self.cfg.hebb_deadzone, 0.0, dE)
                mod = np.clip(dE / 2.0, -1.0, 1.0).astype(np.float32)
            pop.brains.hebbian_update(ids, mod)
        pop.cull()
        pop.reproduce(self.tick)
        self.world.step()
        self.tick += 1
        return True

    def run(self, ticks, on_log=None):
        for _ in range(ticks):
            if not self.step():
                break
            if on_log and self.tick % self.cfg.log_every == 0:
                on_log(self)
        return self

    # ------------------------------------------------------------------ сводка
    def stats(self):
        ids = self.pop.ids()
        n = ids.size
        coop_total = self.coop_events + self.defect_events
        return dict(
            tick=self.tick,
            pop=n,
            mean_E=float(self.pop.E[ids].mean()) if n else 0.0,
            mean_age=float(self.pop.age[ids].mean()) if n else 0.0,
            max_age=int(self.pop.age[ids].max()) if n else 0,
            births=self.pop.births,
            deaths=self.pop.deaths,
            resource=self.world.total_resource(),
            lineages=int(np.unique(self.pop.lineage[ids]).size) if n else 0,
            forage_accuracy=(self.forage_hits / self.forage_moves) if self.forage_moves else 0.0,
            coop_rate=(self.coop_events / coop_total) if coop_total else None,
            eat_accuracy=(self.eat_good / (self.eat_good + self.eat_bad))
            if (self.eat_good + self.eat_bad) else None,
            **self.pop.brains.rate_summary(ids),
            learned_drift=self.pop.brains.learned_drift(ids) if n else None,
            taste_mean=float(self.pop.taste[ids].mean()) if (n and self.cfg.taste) else None,
            taste_g_mean=float(self.pop.taste_g[ids].mean()) if (n and self.cfg.taste) else None,
            taste_lr_mean=float(self.pop.taste_lr[ids].mean()) if (n and self.cfg.taste) else None,
            taste_lr_median=float(np.median(self.pop.taste_lr[ids])) if (n and self.cfg.taste) else None,
            switches=len(self.world.switches),
            **self._marker_stats(ids),
        )

    def _marker_stats(self, ids):
        """Нейтральный маркерный ген (13.10.2026, ИДЕИ §2.5): медиана, квартили
        и медиана log10(lr / marker) по живым агентам с положительными обоими."""
        if not self.cfg.marker_gene or ids.size == 0:
            return dict(marker_median=None, marker_q25=None, marker_q75=None,
                        lr_over_marker_median=None)
        m = self.pop.marker[ids]
        out = dict(marker_median=float(np.median(m)),
                   marker_q25=float(np.percentile(m, 25)),
                   marker_q75=float(np.percentile(m, 75)))
        lr = self.pop.taste_lr[ids]
        ok = (lr > 0) & (m > 0)
        out["lr_over_marker_median"] = (float(10 ** np.median(np.log10(lr[ok] / m[ok])))
                                        if ok.any() else None)
        return out

    def recovery_curve(self):
        """Точность еды по корзинам тиков после смены правила, по когортам.

        Возвращает списки длины SINCE_BINS (None там, где укусов < 50).
        """
        out = {}
        for c, name in ((0, "born_before"), (1, "born_after")):
            g, b = self.since_good[c], self.since_bad[c]
            tot = g + b
            out[name] = [float(g[i] / tot[i]) if tot[i] >= 50 else None
                         for i in range(SINCE_BINS)]
            out[name + "_n"] = tot.tolist()
        out["bin_ticks"] = SINCE_BIN
        return out

    def age_curve(self):
        """Точность еды по возрастным корзинам (None, где укусов < 50)."""
        tot = self.age_good + self.age_bad
        return dict(edges=AGE_EDGES[:-1].tolist(),
                    accuracy=[float(self.age_good[i] / tot[i]) if tot[i] >= 50 else None
                              for i in range(len(tot))],
                    n=tot.tolist())
