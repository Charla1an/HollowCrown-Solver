#!/usr/bin/env python3
"""
gen_tables.py -- cubie-table generator for the D/R/L/F/B reference solver.

Derives every table the C++ solver needs from ONE source of truth: a 3D
sticker model of the cube.  Writes src/cubie_tables.h.

    python3 gen_tables.py            # regenerate src/cubie_tables.h and self-check
    python3 gen_tables.py --check    # self-check only, do not write

What is generated
  * 15 cubie-level move tables (the solver's allowed moves: D R L F B,
    each as X, X2, X')
  * facelet <-> cubie lookup tables for parsing a 54-character facelet string
    (Kociemba "URFDLB" order)

Conventions (all standard)
  * Axes: +x = R, +y = U, +z = F  (right-handed).
  * Move "X"  = 90 degrees clockwise looking AT face X from outside the cube.
    "X'" = counter-clockwise, "X2" = 180 degrees.
  * Facelet string order: U1..U9 R1..R9 F1..F9 D1..D9 L1..L9 B1..B9; each face
    is numbered row-major as seen when the cube is unfolded in the usual cross
    (U with B on top; R, F, L, B with U on top; D with F on top).
  * Cubie state: cp[slot] = cubie id in that slot, co[slot] = twist (0..2),
    ep[slot] = cubie id, eo[slot] = flip (0..1).
    Edge slots 0..7 are the U/D-layer edges, slots 8..11 are the four
    "slice" edges (those between U and D) -- the solver's phase 2 relies on it.
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "src", "cubie_tables.h")

COLOR_ORDER = "URFDLB"  # facelet string order == colour letters == face letters
FACE_NORMAL = {"U": (0, 1, 0), "R": (1, 0, 0), "F": (0, 0, 1),
               "D": (0, -1, 0), "L": (-1, 0, 0), "B": (0, 0, -1)}
NORMAL_FACE = {v: k for k, v in FACE_NORMAL.items()}

# ----------------------------------------------------------------------------
# 3D sticker model
# ----------------------------------------------------------------------------


def facelet_pos(face, r, c):
    """Cubie position (x,y,z) of the sticker at row r, column c of a face."""
    if face == "U":
        return (-1 + c, 1, -1 + r)
    if face == "R":
        return (1, 1 - r, 1 - c)
    if face == "F":
        return (-1 + c, 1 - r, 1)
    if face == "D":
        return (-1 + c, -1, 1 - r)
    if face == "L":
        return (-1, 1 - r, -1 + c)
    if face == "B":
        return (1 - c, 1 - r, -1)
    raise ValueError(face)


# FACELETS[i] = (cubie position, outward sticker normal) for facelet index i
FACELETS = [(facelet_pos(f, r, c), FACE_NORMAL[f])
            for f in COLOR_ORDER for r in range(3) for c in range(3)]
FIDX = {s: i for i, s in enumerate(FACELETS)}


def rot(v, ax):
    """One 90-degree right-handed rotation of v about the +axis."""
    x, y, z = v
    return [(x, -z, y), (z, y, -x), (-y, x, z)][ax]


def rotk(v, ax, k):
    for _ in range(k):
        v = rot(v, ax)
    return v


# Face -> (axis index, side).  Looking at face X from outside, "clockwise" is a
# -90 degree turn about the outward normal for side=+1 faces (k=3 right-handed
# quarter turns) and +90 degrees (k=1) for side=-1 faces.
FACE_AXIS_SIDE = {"U": (1, 1), "R": (0, 1), "F": (2, 1),
                  "D": (1, -1), "L": (0, -1), "B": (2, -1)}


def k_clockwise(face):
    return 3 if FACE_AXIS_SIDE[face][1] > 0 else 1


# The solver's moves.  Index = 3*face_index + power_index.
SOLVER_FACES = "DRLFB"
POWER_SUFFIX = ["", "2", "'"]            # X, X2, X'
MOVES = []                                # (name, face, k)
for _f in SOLVER_FACES:
    kc = k_clockwise(_f)
    for _p, _k in zip(POWER_SUFFIX, (kc, 2, 4 - kc)):
        MOVES.append((_f + _p, _f, _k))
assert len(MOVES) == 15

# ----------------------------------------------------------------------------
# Cubie slots
# ----------------------------------------------------------------------------
CORNER_POS = [(1, 1, 1), (-1, 1, 1), (-1, 1, -1), (1, 1, -1),
              (1, -1, 1), (-1, -1, 1), (-1, -1, -1), (1, -1, -1)]
EDGE_POS = [(1, 1, 0), (0, 1, 1), (-1, 1, 0), (0, 1, -1),       # UR UF UL UB
            (1, -1, 0), (0, -1, 1), (-1, -1, 0), (0, -1, -1),   # DR DF DL DB
            (1, 0, 1), (-1, 0, 1), (-1, 0, -1), (1, 0, -1)]     # FR FL BL BR
CIDX = {p: i for i, p in enumerate(CORNER_POS)}
EIDX = {p: i for i, p in enumerate(EDGE_POS)}


def corner_name(p):
    return ("U" if p[1] > 0 else "D") + ("R" if p[0] > 0 else "L") + \
           ("F" if p[2] > 0 else "B")


def edge_name(p):
    x = ("R" if p[0] > 0 else "L") if p[0] else ""
    y = ("U" if p[1] > 0 else "D") if p[1] else ""
    z = ("F" if p[2] > 0 else "B") if p[2] else ""
    return y + x + z if p[1] else z + x


def corner_axes(p):
    """Axis order of the three stickers of a corner slot (k = 0,1,2).
    Starts with the U/D sticker and runs clockwise around the corner."""
    return [1, 0, 2] if p[0] * p[1] * p[2] > 0 else [1, 2, 0]


def edge_ref_axis(p):
    """Reference sticker axis of an edge: y for U/D edges, z for slice edges."""
    return 1 if p[1] != 0 else 2


def unit(axis, sign):
    v = [0, 0, 0]
    v[axis] = sign
    return tuple(v)


def axis_of(v):
    return [i for i in range(3) if v[i] != 0][0]


# ----------------------------------------------------------------------------
# Cubie move tables, derived geometrically
# ----------------------------------------------------------------------------


def build_move(face, k):
    ax, side = FACE_AXIS_SIDE[face]

    def r(v):
        return rotk(v, ax, k)

    src_c, d_c = [0] * 8, [0] * 8
    for i, p in enumerate(CORNER_POS):
        p2 = r(p) if p[ax] == side else p
        j = CIDX[p2]
        src_c[j] = i                       # cubie now in slot j came from slot i
        deltas = set()
        for o in range(3):
            a = corner_axes(p)[o]
            n = unit(a, p[a])
            n2 = r(n) if p[ax] == side else n
            a2 = axis_of(n2)
            assert n2[a2] == p2[a2]
            deltas.add((corner_axes(p2).index(a2) - o) % 3)
        assert len(deltas) == 1
        d_c[j] = deltas.pop()
    src_e, d_e = [0] * 12, [0] * 12
    for i, p in enumerate(EDGE_POS):
        p2 = r(p) if p[ax] == side else p
        j = EIDX[p2]
        src_e[j] = i
        nz = [a for a in range(3) if p[a] != 0]
        deltas = set()
        for o in range(2):
            g = edge_ref_axis(p)
            a = g if o == 0 else [x for x in nz if x != g][0]
            n = unit(a, p[a])
            n2 = r(n) if p[ax] == side else n
            a2 = axis_of(n2)
            assert n2[a2] == p2[a2]
            o2 = 0 if a2 == edge_ref_axis(p2) else 1
            deltas.add((o2 - o) % 2)
        assert len(deltas) == 1
        d_e[j] = deltas.pop()
    return src_c, d_c, src_e, d_e


MOVE_TABLES = {}
for _name, _face, _k in MOVES:
    t = build_move(_face, _k)
    assert sum(t[1]) % 3 == 0 and sum(t[3]) % 2 == 0
    MOVE_TABLES[_name] = t

# ----------------------------------------------------------------------------
# Facelet <-> cubie tables
# ----------------------------------------------------------------------------
CORNER_FACELET = [[FIDX[(p, unit(a, p[a]))] for a in corner_axes(p)]
                  for p in CORNER_POS]
CORNER_COLOR = [[COLOR_ORDER.index(NORMAL_FACE[unit(a, h[a])])
                 for a in corner_axes(h)] for h in CORNER_POS]
EDGE_FACELET, EDGE_COLOR = [], []
for _p in EDGE_POS:
    _g = edge_ref_axis(_p)
    _o = [x for x in range(3) if _p[x] != 0 and x != _g][0]
    EDGE_FACELET.append([FIDX[(_p, unit(_g, _p[_g]))], FIDX[(_p, unit(_o, _p[_o]))]])
    EDGE_COLOR.append([COLOR_ORDER.index(NORMAL_FACE[unit(_g, _p[_g])]),
                       COLOR_ORDER.index(NORMAL_FACE[unit(_o, _p[_o])])])

SOLVED_FACELETS = [i // 9 for i in range(54)]


def apply_cubie_move(c, name):
    cp, co, ep, eo = c
    sc, dc, se, de = MOVE_TABLES[name]
    return ([cp[sc[j]] for j in range(8)],
            [(co[sc[j]] + dc[j]) % 3 for j in range(8)],
            [ep[se[j]] for j in range(12)],
            [(eo[se[j]] + de[j]) & 1 for j in range(12)])


SOLVED_CUBIE = (list(range(8)), [0] * 8, list(range(12)), [0] * 12)


def cubie_to_facelets(c):
    """Cubie state -> list of 54 colour indices (0..5 = U,R,F,D,L,B)."""
    cp, co, ep, eo = c
    s = [None] * 54
    for f in range(6):
        s[9 * f + 4] = f
    for j in range(8):
        for k in range(3):
            s[CORNER_FACELET[j][(k + co[j]) % 3]] = CORNER_COLOR[cp[j]][k]
    for j in range(12):
        for k in range(2):
            s[EDGE_FACELET[j][(k + eo[j]) % 2]] = EDGE_COLOR[ep[j]][k]
    assert None not in s
    return s


def cubie_to_facelet_string(c):
    return "".join(COLOR_ORDER[x] for x in cubie_to_facelets(c))


def random_cubie_state(rng):
    """Uniformly random reachable state (parity and orientation constraints)."""
    def parity(v):
        return sum(1 for i in range(len(v)) for j in range(i + 1, len(v))
                   if v[i] > v[j]) & 1
    cp = list(range(8))
    ep = list(range(12))
    rng.shuffle(cp)
    rng.shuffle(ep)
    if parity(cp) != parity(ep):
        ep[0], ep[1] = ep[1], ep[0]
    co = [rng.randrange(3) for _ in range(7)]
    co.append((-sum(co)) % 3)
    eo = [rng.randrange(2) for _ in range(11)]
    eo.append(sum(eo) & 1)
    return (cp, co, ep, eo)


# ----------------------------------------------------------------------------
# Pure facelet-level model of the same 15 moves (used only for self-checking)
# ----------------------------------------------------------------------------


def facelet_move_perm(face, k):
    ax, side = FACE_AXIS_SIDE[face]
    perm = list(range(54))
    for i, (p, n) in enumerate(FACELETS):
        if p[ax] == side:
            perm[i] = FIDX[(rotk(p, ax, k), rotk(n, ax, k))]
    return perm


def self_check(trials=300, seed=1):
    rng = random.Random(seed)
    perms = {name: facelet_move_perm(face, k) for name, face, k in MOVES}
    assert cubie_to_facelets(SOLVED_CUBIE) == SOLVED_FACELETS
    names = [m[0] for m in MOVES]
    for t in range(trials):
        c = SOLVED_CUBIE
        s = list(SOLVED_FACELETS)
        for _ in range(rng.randint(1, 40)):
            nm = rng.choice(names)
            c = apply_cubie_move(c, nm)
            new = [0] * 54
            for i in range(54):
                new[perms[nm][i]] = s[i]
            s = new
        assert cubie_to_facelets(c) == s, "cubie/facelet mismatch (trial %d)" % t
    # X then X' and X2 twice must be identity
    for f in SOLVER_FACES:
        c = apply_cubie_move(apply_cubie_move(SOLVED_CUBIE, f), f + "'")
        assert c == SOLVED_CUBIE
        c = apply_cubie_move(apply_cubie_move(SOLVED_CUBIE, f + "2"), f + "2")
        assert c == SOLVED_CUBIE
    return trials


# ----------------------------------------------------------------------------
# Header writer
# ----------------------------------------------------------------------------


def c_array(name, rows, ctype="int"):
    if isinstance(rows[0], (list, tuple)):
        dims = "[%d][%d]" % (len(rows), len(rows[0]))
        body = ",\n".join("    {" + ", ".join(str(x) for x in r) + "}" for r in rows)
    else:
        dims = "[%d]" % len(rows)
        body = "    " + ", ".join(str(x) for x in rows)
    return "static const %s %s%s = {\n%s\n};\n" % (ctype, name, dims, body)


def write_header(path):
    out = []
    out.append("// AUTO-GENERATED by gen_tables.py -- DO NOT EDIT.\n"
               "// Regenerate with:  python3 gen_tables.py\n//\n")
    out.append("// Corner slots (index: name): " + ", ".join(
        "%d:%s" % (i, corner_name(p)) for i, p in enumerate(CORNER_POS)) + "\n")
    out.append("// Edge slots   (index: name): " + ", ".join(
        "%d:%s" % (i, edge_name(p)) for i, p in enumerate(EDGE_POS)) + "\n")
    out.append("// Edge slots 8..11 are the four slice (middle-layer) edges.\n")
    out.append("// Colour/face index order: 0=U 1=R 2=F 3=D 4=L 5=B (facelet string order).\n")
    out.append("// Move index m = 3*face + power, face order D,R,L,F,B; power 0=X, 1=X2, 2=X'.\n\n")
    out.append("static const char* const MOVE_NAMES[15] = {" +
               ", ".join('"%s"' % m[0] for m in MOVES) + "};\n\n")
    out.append("// SRC_*[m][slot]: slot the piece now in `slot` came from.\n"
               "// DL_*[m][slot]: orientation change added to that piece.\n")
    out.append(c_array("SRC_C", [MOVE_TABLES[m[0]][0] for m in MOVES]) + "\n")
    out.append(c_array("DL_C", [MOVE_TABLES[m[0]][1] for m in MOVES]) + "\n")
    out.append(c_array("SRC_E", [MOVE_TABLES[m[0]][2] for m in MOVES]) + "\n")
    out.append(c_array("DL_E", [MOVE_TABLES[m[0]][3] for m in MOVES]) + "\n")
    out.append("// Facelet parsing: slot -> facelet indices (in sticker order k), and\n"
               "// cubie id -> colours (in sticker order k).\n")
    out.append(c_array("CORNER_FACELET", CORNER_FACELET) + "\n")
    out.append(c_array("CORNER_COLOR", CORNER_COLOR) + "\n")
    out.append(c_array("EDGE_FACELET", EDGE_FACELET) + "\n")
    out.append(c_array("EDGE_COLOR", EDGE_COLOR))
    with open(path, "w") as f:
        f.write("".join(out))


def main():
    n = self_check()
    print("self-check OK: cubie move tables match the facelet-level model "
          "on %d random 15-move sequences" % n)
    if "--check" in sys.argv:
        return
    write_header(OUT_PATH)
    print("wrote", OUT_PATH)


if __name__ == "__main__":
    main()
