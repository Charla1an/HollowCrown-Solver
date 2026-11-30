#!/usr/bin/env python3
"""
scramble.py -- make random scrambles for testing.

Default is all six faces (U D R L F B), for hand scrambling / testing.
Use --faces DRLFB for a scramble the 5-axis device can execute itself
(the solver can only turn D R L F B, no U).

    python3 scramble.py                     # one 25-move scramble, all 6 faces
    python3 scramble.py --count 10          # ten scrambles, one per line
    python3 scramble.py --moves 20 --seed 7 # reproducible scramble
    python3 scramble.py --faces DRLFB       # device-only: no U moves
    python3 scramble.py --facelets          # also print the 54-char facelet string
    python3 scramble.py --solve             # also print the solver's solution
    python3 scramble.py --json              # one JSON object per scramble (Pi-friendly)
    python3 scramble.py --uniform --count 5 # truly uniform random states
                                             # (slower: solves each state, then inverts it;
                                             #  the inverted solution is always 5-face,
                                             #  since the solver only uses D R L F B)

Two modes:
  * random walk (default): pick a random face, never the same face twice
    in a row, and never A B A where A and B are opposite faces (R L R is
    wasted motion). 25 moves of this is well mixed for testing, but it is
    not a perfectly uniform random cube.
  * --uniform: pick a uniformly random reachable state with
    gen_tables.random_cubie_state(), solve it with cube5_solver, and
    invert that solution. The inverted solution *is* a 5-face scramble
    that reaches exactly that state from solved. Slower (~300 ms each
    with the default --improve-ms 300), but the states are uniform.
"""
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tests"))
sys.path.insert(0, HERE)

import verify  # noqa: E402

SOLVER = os.path.join(HERE, "cube5_solver")
FIVE_FACES = "DRLFB"
SIX_FACES = "UDRLFB"
SUFFIXES = ["", "2", "'"]
OPPOSITE = {"R": "L", "L": "R", "F": "B", "B": "F", "U": "D", "D": "U"}


def invert_move(tok):
    """'R' -> \"R'\", \"R'\" -> 'R', 'R2' -> 'R2'."""
    if tok.endswith("'"):
        return tok[:-1]
    if tok.endswith("2"):
        return tok
    return tok + "'"


def invert_moves(moves):
    """Reverse a move list and invert every move."""
    if isinstance(moves, str):
        moves = moves.split()
    return [invert_move(t) for t in reversed(moves)]


def random_scramble(rng, n=25, faces=SIX_FACES):
    """Random-walk scramble: n moves, no face twice in a row, no A B A
    with A/B opposite faces. Returns a space-separated move string."""
    seq = []
    while len(seq) < n:
        f = rng.choice(faces)
        if seq and f == seq[-1][0]:
            continue
        if len(seq) >= 2 and f == seq[-2][0] and seq[-1][0] == OPPOSITE.get(f):
            continue  # A B A, e.g. R L R -- wasted motion
        seq.append(f + rng.choice(SUFFIXES))
    return " ".join(seq)


def uniform_scramble(rng, solver=SOLVER, improve_ms=300):
    """Uniformly random state, returned as a 5-face scramble that reaches
    it from solved. Returns (scramble, facelets)."""
    import gen_tables
    state = gen_tables.random_cubie_state(rng)
    facelets = gen_tables.cubie_to_facelet_string(state)
    p = subprocess.run([solver, "--json", "--improve-ms", str(improve_ms), facelets],
                       capture_output=True, text=True, timeout=120)
    try:
        result = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        raise RuntimeError("solver output was not JSON:\n%s\n%s" % (p.stdout, p.stderr))
    if result.get("error"):
        raise RuntimeError("solver rejected the uniform state: %s" % result["error"])
    return " ".join(invert_moves(result["moves"])), facelets


def make_scramble(rng, moves=25, faces=SIX_FACES, uniform=False, improve_ms=300):
    """Returns (scramble, facelets)."""
    if uniform:
        return uniform_scramble(rng, improve_ms=improve_ms)
    scramble = random_scramble(rng, moves, faces)
    return scramble, verify.scramble_to_facelets(scramble)


def solve_facelets(facelets, solver=SOLVER, improve_ms=300):
    """Solve with cube5_solver --json. Returns the parsed JSON result."""
    p = subprocess.run([solver, "--json", "--improve-ms", str(improve_ms), facelets],
                       capture_output=True, text=True, timeout=120)
    return json.loads(p.stdout.strip().splitlines()[-1])


def main(argv):
    moves, count, seed = 25, 1, None
    faces, uniform = SIX_FACES, False
    show_facelets, show_solve, as_json = False, False, False
    improve_ms = 300
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("-h", "--help"):
            print(__doc__)
            return 0
        elif a == "--moves" and i + 1 < len(argv):
            moves = int(argv[i + 1]); i += 2
        elif a == "--count" and i + 1 < len(argv):
            count = int(argv[i + 1]); i += 2
        elif a == "--seed" and i + 1 < len(argv):
            seed = int(argv[i + 1]); i += 2
        elif a == "--faces" and i + 1 < len(argv):
            v = argv[i + 1].lower()
            if v in ("all", "6", "six"):
                faces = SIX_FACES
            elif v in ("5", "five", "device"):
                faces = FIVE_FACES
            else:
                faces = argv[i + 1].upper()
            if not faces or any(f not in "UDRLFB" for f in faces):
                print("bad --faces value: use 'all', '5', or letters from U D R L F B")
                return 1
            i += 2
        elif a == "--uniform":
            uniform = True; i += 1
        elif a == "--facelets":
            show_facelets = True; i += 1
        elif a == "--solve":
            show_solve = True; i += 1
        elif a == "--json":
            as_json = True; i += 1
        elif a == "--improve-ms" and i + 1 < len(argv):
            improve_ms = int(argv[i + 1]); i += 2
        else:
            print("unknown argument %r (try --help)" % a)
            return 1
    if moves < 1 or count < 1:
        print("--moves and --count must be at least 1")
        return 1
    # --uniform ignores --faces: the scramble is an inverted solver
    # solution, so it is always 5-face (D R L F B) by construction.
    if uniform:
        faces = FIVE_FACES

    rng = random.Random(seed)
    for _ in range(count):
        scramble, facelets = make_scramble(rng, moves, faces, uniform, improve_ms)
        if as_json:
            row = {"scramble": scramble, "facelets": facelets, "faces": faces, "uniform": uniform}
            if show_solve:
                row["solution"] = solve_facelets(facelets, improve_ms=improve_ms)
            print(json.dumps(row))
        else:
            print(scramble)
            if show_facelets:
                print("  facelets: %s" % facelets)
            if show_solve:
                result = solve_facelets(facelets, improve_ms=improve_ms)
                if result.get("error"):
                    print("  solution: ERROR: %s" % result["error"])
                else:
                    print("  solution (%d moves): %s" % (result["length"], " ".join(result["moves"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
