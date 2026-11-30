#!/usr/bin/env python3
"""
verify.py -- independent facelet-level cube model for verifying solutions.

This file shares NO code with gen_tables.py or the C++ solver.  It models the
cube as 54 stickers and turns layers with plain vector geometry:

    a clockwise quarter turn of face X (looking at X from outside) is a
    rotation of the layer by -90 degrees about the outward normal of X.

Usable as a module or from the command line:

    python3 verify.py FACELETS "R2 D' L F2 ..."      # exit 0 if the cube ends solved
    python3 verify.py --scramble "R U R' U'"          # print the facelet string of that scramble

Facelet string order: U1..U9 R1..R9 F1..F9 D1..D9 L1..L9 B1..B9.
"""
import sys

ORDER = "URFDLB"
SOLVED = "".join(f * 9 for f in ORDER)
NORMAL = {"U": (0, 1, 0), "R": (1, 0, 0), "F": (0, 0, 1),
          "D": (0, -1, 0), "L": (-1, 0, 0), "B": (0, 0, -1)}


def _position(face, row, col):
    """3D position of the sticker at (row, col) of `face` when the cube is
    unfolded in the standard cross (U: B on top; R/F/L/B: U on top; D: F on top)."""
    return {
        "U": (-1 + col, 1, -1 + row),
        "R": (1, 1 - row, 1 - col),
        "F": (-1 + col, 1 - row, 1),
        "D": (-1 + col, -1, 1 - row),
        "L": (-1, 1 - row, -1 + col),
        "B": (1 - col, 1 - row, -1),
    }[face]


_STICKERS = [(_position(f, r, c), NORMAL[f]) for f in ORDER for r in range(3) for c in range(3)]
_INDEX = {s: i for i, s in enumerate(_STICKERS)}


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _turn(v, n, quarter_turns_cw):
    """Rotate v about unit axis n by -90 degrees (clockwise seen from +n) once per
    quarter turn (Rodrigues' formula specialised to 90 degrees)."""
    for _ in range(quarter_turns_cw):
        c = _cross(n, v)
        d = _dot(n, v)
        v = (-c[0] + n[0] * d, -c[1] + n[1] * d, -c[2] + n[2] * d)
    return v


def _perm(face, quarter_turns):
    n = NORMAL[face]
    perm = list(range(54))
    for i, (p, nrm) in enumerate(_STICKERS):
        if _dot(p, n) == 1:
            perm[i] = _INDEX[(_turn(p, n, quarter_turns), _turn(nrm, n, quarter_turns))]
    return perm


_PERMS = {(f, q): _perm(f, q) for f in ORDER for q in (1, 2, 3)}


def parse_move(tok):
    """'R' -> ('R',1), "R'" -> ('R',3), 'R2' -> ('R',2)."""
    if not tok or tok[0] not in ORDER or tok[1:] not in ("", "2", "'"):
        raise ValueError("bad move token %r" % tok)
    return tok[0], {"": 1, "2": 2, "'": 3}[tok[1:]]


def apply_move(state, tok):
    perm = _PERMS[parse_move(tok)]
    new = [None] * 54
    for i in range(54):
        new[perm[i]] = state[i]
    return new


def apply_moves(facelets, moves):
    """facelets: 54-char string; moves: string or list of tokens. Returns a string."""
    state = list(facelets)
    toks = moves.split() if isinstance(moves, str) else moves
    for t in toks:
        state = apply_move(state, t)
    return "".join(state)


def is_solved(facelets):
    return facelets == SOLVED


def scramble_to_facelets(scramble):
    return apply_moves(SOLVED, scramble)


def faces_used(moves):
    toks = moves.split() if isinstance(moves, str) else moves
    return {t[0] for t in toks}


def main(argv):
    if len(argv) == 3 and argv[1] == "--scramble":
        print(scramble_to_facelets(argv[2]))
        return 0
    if len(argv) != 3:
        print(__doc__)
        return 2
    final = apply_moves(argv[1], argv[2])
    print("SOLVED" if is_solved(final) else "NOT SOLVED")
    return 0 if is_solved(final) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
