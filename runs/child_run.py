#!/usr/bin/env python3
"""Пилот опыта «защищённое детство» (17.12.2026). Только пилот: свои семена,
своя папка, ни одно число отсюда в подтверждающие данные не переносится.

  python runs/child_run.py --seeds 701-730 --procs 2
"""
import argparse, json, multiprocessing as mp, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sim.protocol_child import measure_seed  # noqa: E402

OUT = ROOT / "runs" / "child" / "pilot" / "pilot2.jsonl"


def parse(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out.extend(range(int(a), int(b or a) + 1))
    return out


DESIGN = 2


def job(seed):
    t = time.time()
    return seed, measure_seed(seed, design=DESIGN), time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--design", type=int, default=2)
    a = ap.parse_args()
    global DESIGN
    DESIGN = a.design
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {json.loads(l)["seed"] for l in out.open() if l.strip()}
    seeds = [s for s in parse(a.seeds) if s not in done]
    with mp.Pool(a.procs) as pool, out.open("a") as f:
        for seed, rows, dt in pool.imap_unordered(job, seeds):
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            res = {r["label"]: r.get("rescued") for r in rows}
            print(seed, f"{dt:.0f}s", res, flush=True)


if __name__ == "__main__":
    main()
