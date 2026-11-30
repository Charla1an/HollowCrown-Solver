#!/usr/bin/env python3
"""
run_tests.py -- end-to-end verification of cube5_solver.

For every case: build a cube state, run the solver, then APPLY the returned
moves with the independent model in verify.py and confirm the cube is solved.
Also checks that U never appears and that phase 2 stays inside the 7-move subset.

    python3 tests/run_tests.py            # from the package root (builds the solver if needed)
    python3 tests/run_tests.py --quick    # fewer random cases
"""
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import verify  # noqa: E402
import gen_tables  # noqa: E402  (used only to *generate* random valid states)

SOLVER = os.path.join(ROOT, "cube5_solver")
ALLOWED_FACES = set("DRLFB")
PHASE2_SET = {"D", "D2", "D'", "R2", "L2", "F2", "B2"}
SIX = ["U", "D", "R", "L", "F", "B"]
SUFFIX = ["", "2", "'"]

failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)
        print("  FAIL:", msg)
    return cond


def build():
    src = os.path.join(ROOT, "src", "cube5_solver.cpp")
    hdr = os.path.join(ROOT, "src", "cubie_tables.h")
    if (not os.path.exists(SOLVER) or os.path.getmtime(SOLVER) < max(os.path.getmtime(src), os.path.getmtime(hdr))):
        print("building solver...")
        subprocess.check_call(["g++", "-O2", "-std=c++17", "-o", SOLVER, src])


def run_batch(facelet_list, extra=()):
    """Run the solver once on many inputs (batch mode). Returns (stdout_lines, stderr)."""
    p = subprocess.run([SOLVER, "-v", *extra], input="\n".join(facelet_list) + "\n",
                       capture_output=True, text=True, timeout=600)
    return p.stdout.split("\n")[:-1], p.stderr


def parse_phases(stderr):
    p1, p2 = [], []
    for line in stderr.splitlines():
        if line.startswith("# phase1:"):
            p1.append(line[len("# phase1:"):].split())
        elif line.startswith("# phase2:"):
            p2.append(line[len("# phase2:"):].split())
    return p1, p2


def check_solutions(label, facelets, outputs, stderr):
    ok = check(len(outputs) == len(facelets), "%s: expected %d output lines, got %d" % (label, len(facelets), len(outputs)))
    if not ok:
        return
    p1s, p2s = parse_phases(stderr)
    check(len(p1s) == len(facelets), "%s: missing phase details" % label)
    lengths = []
    for i, (f, out) in enumerate(zip(facelets, outputs)):
        if out.startswith("ERROR"):
            check(False, "%s #%d: solver error: %s" % (label, i, out))
            continue
        moves = out.split()
        lengths.append(len(moves))
        check(verify.is_solved(verify.apply_moves(f, moves)), "%s #%d: solution does not solve the cube" % (label, i))
        check(verify.faces_used(moves) <= ALLOWED_FACES, "%s #%d: output contains a face outside D/R/L/F/B" % (label, i))
        check(all(moves[j][0] != moves[j + 1][0] for j in range(len(moves) - 1)),
              "%s #%d: two consecutive moves on the same face (merge failed): %s" % (label, i, moves))
        if i < len(p1s) and i < len(p2s):
            check(p1s[i] + p2s[i] == moves, "%s #%d: phase1+phase2 != solution" % (label, i))
            check(all(m in PHASE2_SET for m in p2s[i]), "%s #%d: phase 2 left the 7-move subset: %s" % (label, i, p2s[i]))
    if lengths:
        print("  %-28s %4d cases  length min/mean/max = %d / %.1f / %d" %
              (label, len(lengths), min(lengths), sum(lengths) / len(lengths), max(lengths)))


def random_scramble(rng, n):
    seq, last = [], None
    while len(seq) < n:
        f = rng.choice(SIX)
        if f == last:
            continue
        seq.append(f + rng.choice(SUFFIX))
        last = f
    return " ".join(seq)


def main():
    quick = "--quick" in sys.argv
    n_walk, n_uniform = (40, 40) if quick else (300, 300)
    build()
    rng = random.Random(12345)
    print("cube5_solver verification")

    # 1. already solved -> empty solution
    out, err = run_batch([verify.SOLVED])
    check(out == [""], "solved cube must give an empty line, got %r" % out)
    print("  solved cube -> empty solution:", "ok" if out == [""] else "FAIL")

    # 2. README example (scramble contains U moves; uses both phases)
    example_scramble = "F R U' B2 L D' R2 U F' D2"
    ex = verify.scramble_to_facelets(example_scramble)
    out, err = run_batch([ex])
    check_solutions("README example", [ex], out, err)

    # 3. special states (U is NOT available to the solver, these need D/R/L/F/B only)
    special = {"U": "U", "U'": "U'", "U2": "U2",
               "superflip": "U R2 F B R B2 R U2 L B2 R U' D' R2 F R' L B2 U2 F2"}
    sp = [verify.scramble_to_facelets(s) for s in special.values()]
    out, err = run_batch(sp)
    check_solutions("special (U turns, superflip)", sp, out, err)

    # 4. random scrambles built from all six faces
    walk = [verify.scramble_to_facelets(random_scramble(rng, 30)) for _ in range(n_walk)]
    out, err = run_batch(walk)
    check_solutions("random 30-move scrambles", walk, out, err)

    # 5. uniformly random valid states
    uni = [gen_tables.cubie_to_facelet_string(gen_tables.random_cubie_state(rng)) for _ in range(n_uniform)]
    out, err = run_batch(uni)
    check_solutions("uniformly random states", uni, out, err)

    # 6. --improve-ms still returns valid solutions (and not longer than first-solution mode)
    few = uni[:10]
    out_first, _ = run_batch(few)
    out_imp, err = run_batch(few, ("--improve-ms", "300"))
    check_solutions("improve-ms 300", few, out_imp, err)
    check(all(len(b.split()) <= len(a.split()) for a, b in zip(out_first, out_imp)),
          "--improve-ms returned a longer solution than first-solution mode")

    # 7. invalid / unsolvable input must be rejected with an error line, never solved
    s = list(verify.SOLVED)
    twist = s[:]
    twist[8], twist[9], twist[20] = s[9], s[20], s[8]          # URF corner twisted
    flip = s[:]
    flip[7], flip[19] = s[19], s[7]                            # UF edge flipped
    swap = s[:]
    swap[5], swap[10], swap[7], swap[19] = s[7], s[19], s[5], s[10]  # UR <-> UF edges swapped
    bad = {"too short": verify.SOLVED[:53],
           "bad character": verify.SOLVED[:10] + "X" + verify.SOLVED[11:],
           "wrong colour counts": "R" + verify.SOLVED[1:],           # a U sticker replaced by R
           "twisted corner": "".join(twist),
           "flipped edge": "".join(flip),
           "two swapped edges": "".join(swap)}
    out, _ = run_batch(list(bad.values()))
    print("  invalid inputs rejected:")
    for (name, _), line in zip(bad.items(), out):
        good = line.startswith("ERROR")
        check(good, "invalid input '%s' was not rejected: %r" % (name, line))
        print("    %-20s -> %s" % (name, line))

    # 8. single-input mode: exit codes
    p = subprocess.run([SOLVER, ex], capture_output=True, text=True)
    check(p.returncode == 0 and verify.is_solved(verify.apply_moves(ex, p.stdout.split())), "single mode exit 0 + valid solution")
    p = subprocess.run([SOLVER, "".join(twist)], capture_output=True, text=True)
    check(p.returncode == 2, "single mode: invalid input must exit with status 2")

    # 9. --json, --scramble, merger, and enter_cube.py
    p = subprocess.run([SOLVER, "--json", ex], capture_output=True, text=True)
    try:
        row = json.loads(p.stdout.strip())
        check(p.returncode == 0 and row["error"] is None and row["phase1"] + row["phase2"] == row["moves"]
              and verify.is_solved(verify.apply_moves(ex, row["moves"])),
              "--json: bad JSON result %r" % p.stdout[:200])
    except Exception as e:
        check(False, "--json: unparseable output: %s" % e)
    p = subprocess.run([SOLVER, "--json", "".join(twist)], capture_output=True, text=True)
    try:
        row = json.loads(p.stdout.strip())
        check(p.returncode == 2 and row["moves"] is None and row["error"],
              "--json: invalid input must give moves=null + error, got %r" % p.stdout[:200])
    except Exception as e:
        check(False, "--json error: unparseable output: %s" % e)
    p = subprocess.run([SOLVER, "--json", "--scramble", ""], capture_output=True, text=True)
    check(p.returncode == 2, "empty --scramble must exit 2, got %d" % p.returncode)
    p = subprocess.run([SOLVER, "--scramble", example_scramble], capture_output=True, text=True)
    check(p.returncode == 0 and verify.is_solved(verify.apply_moves(ex, p.stdout.split())),
          "--scramble must solve the same cube as its facelets")
    # README example: F (end of phase 1) + F2 (start of phase 2) merged to F'
    out, err = run_batch([ex])
    check(len(out[0].split()) == 26, "README example must be 26 moves after merging, got %d" % len(out[0].split()))
    print("  --json / --scramble / merge: ok")
    sys.path.insert(0, ROOT)
    import enter_cube  # noqa: E402
    colour_map = {"U": "W", "R": "R", "F": "G", "D": "Y", "L": "O", "B": "B"}
    colours = "".join(colour_map[ch] for ch in ex)
    check(enter_cube.colours_string_to_facelets(colours) == ex,
          "enter_cube: colour string did not round-trip to the README facelets")
    solved_colours = "W" * 9 + "R" * 9 + "G" * 9 + "Y" * 9 + "O" * 9 + "B" * 9
    check(enter_cube.colours_string_to_facelets(solved_colours) == verify.SOLVED,
          "enter_cube: solved colour string did not round-trip")
    faces = {f: colours[i * 9:(i + 1) * 9] for i, f in enumerate("URFDLB")}
    check(enter_cube.colours_to_facelets(faces) == ex, "enter_cube.colours_to_facelets mismatch")
    print("  enter_cube colour mapping: ok")

    print()
    if failures:
        print("FAILED: %d check(s)" % len(failures))
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
