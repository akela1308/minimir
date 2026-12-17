#!/usr/bin/env python3
"""Подтверждающий прогон опыта «защищённое детство». Работает только после
заморозки: без файла PREREGISTRATION_CHILD.md отказывается писать.
Семена по порядку с SEED_FIRST, пока не наберётся N_CONFIRM годных.
Прогон возобновляемый.

  python runs/child_confirm.py --procs 4
"""
import argparse, json, multiprocessing as mp, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sim.protocol_child import measure_seed, SEED_FIRST, N_CONFIRM  # noqa: E402

OUT = ROOT / "runs" / "child" / "protocol_child.jsonl"
FROZEN = ROOT / "PREREGISTRATION_CHILD.md"


def commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT).decode().strip()
    except Exception:
        return None


def job(seed):
    t = time.time()
    return seed, measure_seed(seed, design=5), time.time() - t


def state():
    good, seen = set(), set()
    if OUT.exists():
        for l in OUT.open():
            if l.strip():
                r = json.loads(l)
                seen.add(r["seed"])
                if r["label"] != "EXCLUDED":
                    good.add(r["seed"])
    return good, seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    if not FROZEN.exists():
        sys.exit("Нет PREREGISTRATION_CHILD.md: подтверждающий прогон только после заморозки.")
    c = commit()
    good, seen = state()
    nxt = max(seen) + 1 if seen else SEED_FIRST
    with mp.Pool(a.procs) as pool, OUT.open("a") as f:
        while len(good) < N_CONFIRM:
            need = N_CONFIRM - len(good)
            batch = list(range(nxt, nxt + max(need, a.procs)))
            nxt = batch[-1] + 1
            for seed, rows, dt in pool.imap(job, batch):
                if len(good) >= N_CONFIRM:
                    break
                for r in rows:
                    r["commit"] = c
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush()
                if rows[0]["label"] != "EXCLUDED":
                    good.add(seed)
                print(seed, f"{dt:.0f}s", len(good), flush=True)


if __name__ == "__main__":
    main()
