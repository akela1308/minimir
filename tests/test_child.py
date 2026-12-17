"""Опыт «защищённое детство» (17.12.2026): новое не трогает старое, защита
работает только на молодых, связанный контроль получает ту же энергию."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sim.engine import Engine                       # noqa: E402
from sim.protocol_b import config_b                 # noqa: E402
from sim import protocol_child as pc                # noqa: E402

SMALL = dict(grid_h=48, grid_w=48, init_pop=40, max_pop=600)


def test_off_by_default_is_bit_identical():
    a = Engine(config_b(7, "life", **SMALL)); a.run(400)
    b = Engine(config_b(7, "life", child_protect_ticks=0, **SMALL)); b.run(400)
    assert a.pop.count == b.pop.count
    assert np.array_equal(a.pop.E, b.pop.E)
    assert np.array_equal(a.world.resource, b.world.resource)
    assert a.child_injected == [] and a.yoked_given == []


def test_young_never_starve_old_can():
    cfg = config_b(7, "life", child_protect_ticks=50, child_floor=10.0, **SMALL)
    eng = Engine(cfg)
    for _ in range(300):
        eng.step()
        ids = eng.pop.ids()
        young = ids[eng.pop.age[ids] <= 50]
        assert (eng.pop.E[young] >= 10.0 - 1e-4).all()
    assert len(eng.child_injected) == 300


def test_yoked_gets_same_energy():
    rows = pc.measure_seed(11, conds=["C_L0.6", "Y_L0.6"], ticks=1400, shift=400, **SMALL)
    c, y = rows
    assert c["injected"] > 0
    assert abs(c["injected"] - y["yoked_given"]) / c["injected"] < 0.05


def test_forks_share_history():
    rows = pc.measure_seed(11, conds=["D_L0.3", "C_L0.3"], ticks=600, shift=400, **SMALL)
    assert rows[0]["shared"] == rows[1]["shared"]
