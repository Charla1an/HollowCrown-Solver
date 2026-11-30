#!/usr/bin/env python3
"""
bench.py -- measure cube5_solver on this machine (run it on the Pi to get
Pi numbers: table-build time, cached-startup time, solve time and lengths).

    python3 bench.py            # 100 random states
    python3 bench.py --quick    # 20 random states
    make bench                   # same as --quick

Prints CPU info, cold vs cached startup, and solve length/time for the
default first-solution mode and for --improve-ms 300 (the prototype default
suggested in the README). Solutions are re-checked with tests/verify.py.
"""
import json
import os
import platform
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tests"))
sys.path.insert(0, HERE)

import gen_tables  # noqa: E402
import verify  # noqa: E402

SOLVER = os.path.join(HERE, "cube5_solver")


def cpu_info():
    model = platform.processor() or platform.machine()
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    model = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    return "%s, %s cores" % (model, os.cpu_count())


def timed_run(args, inp=None):
    t0 = time.perf_counter()
    p = subprocess.run([SOLVER, *args], input=inp, capture_output=True, text=True, timeout=600)
    return time.perf_counter() - t0, p


def main():
    quick = "--quick" in sys.argv
    n = 20 if quick else 100
    rng = random.Random(12345)
    states = [gen_tables.cubie_to_facelet_string(gen_tables.random_cubie_state(rng)) for _ in range(n)]

    print("cube5 bench -- %s / %s" % (platform.system(), cpu_info()))
    # Cold start: no cache. Cached start: default cache file (created on first run).
    _, p = timed_run(["--no-cache", "-v", verify.SOLVED])
    cold = [l for l in p.stderr.splitlines() if "tables built in" in l]
    print("  cold start (tables rebuilt): %s" % (cold[0].strip() if cold else "?"))
    dt, p = timed_run(["-v", verify.SOLVED])
    cached = [l for l in p.stderr.splitlines() if "tables built in" in l]
    print("  cached start:                %s" % (cached[0].strip() if cached else "?"))

    for label, extra in (("first solution (default)", ()),
                         ("--improve-ms 300", ("--improve-ms", "300"))):
        dt, p = timed_run(["--json", *extra], inp="\n".join(states) + "\n")
        rows = [json.loads(line) for line in p.stdout.splitlines()]
        assert len(rows) == n and all(r["error"] is None for r in rows), p.stdout[:500]
        for r, s in zip(rows, states):
            assert verify.is_solved(verify.apply_moves(s, r["moves"])), "bad solution"
        lengths = [r["length"] for r in rows]
        times = [r["total_ms"] for r in rows]
        print("  %-28s %3d cases  length mean/max = %.1f / %d   solve mean/max = %.1f / %.1f ms"
              % (label, n, sum(lengths) / n, max(lengths), sum(times) / n, max(times)))
        print("    batch wall time (incl. table build): %.2f s for %d cases" % (dt, n))
    print("  (all solutions re-verified with tests/verify.py)")


if __name__ == "__main__":
    main()
