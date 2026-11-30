#!/usr/bin/env python3
"""
enter_cube.py -- type a cube in by colour, get a cube5 solution out.

The solver only accepts a 54-character facelet string (letters U R F D L B),
which is easy to mistype. This helper asks for the cube face by face, in
colours (W Y R O G B) -- the way a person actually sees it -- and turns the
colours into facelets using the centre sticker of each face.

    python3 enter_cube.py                    # interactive, face by face
    python3 enter_cube.py --scramble "F R U' B2 L D' R2 U F' D2"
    python3 enter_cube.py --facelets UUUU...  # 54 facelet letters
    python3 enter_cube.py --colours WWWW...   # 54 colour letters, U R F D L B order
    echo "WWWWWWWWW RRR..." | python3 enter_cube.py --colours-from-stdin

Hold the cube with U on top and F in front, exactly as the README says.
Each face is entered row by row as seen from outside, with U at the top
(U face: B at the top; D face: F at the top) -- the same unfolded cross as
in the README:

              |U1 U2 U3|
              |U4 U5 U6|
              |U7 U8 U9|
     |L1 L2 L3|F1 F2 F3|R1 R2 R3|B1 B2 B3|
     |L4 L5 L6|F4 F5 F6|R4 R5 R6|B4 B5 B6|
     |L7 L8 L9|F7 F8 F9|R7 R8 R9|B7 B8 B9|
              |D1 D2 D3|
              |D4 D5 D6|
              |D7 D8 D9|

Type a face as 9 colour letters at once, spaces optional, e.g.  WWR WYW RWW,
or as 3 rows of 3 (top row, then middle, then bottom).
Type "redo" to re-enter the current face, "quit" to stop.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tests"))

FACES = "URFDLB"
COLOURS = "WYROGB"  # white yellow red orange green blue
FACE_NAMES = {"U": "top (U)", "R": "right (R)", "F": "front (F)",
              "D": "bottom (D)", "L": "left (L)", "B": "back (B)"}


def colour_to_facelet(colour_faces, colour):
    """colour_faces: face -> its centre colour. Return the face letter whose
    centre has this colour."""
    for face, centre in colour_faces.items():
        if centre == colour:
            return face
    raise ValueError("colour %r has no centre face" % colour)


def colours_to_facelets(faces_colours):
    """faces_colours: face -> 9 colour letters. Returns a 54-char facelet string."""
    centre = {f: faces_colours[f][4] for f in FACES}
    if len(set(centre.values())) != 6:
        raise ValueError("centres must be 6 different colours, got %s" % centre)
    counts = {c: 0 for c in COLOURS}
    for f in FACES:
        for ch in faces_colours[f]:
            counts[ch] += 1
    for c, n in counts.items():
        if n != 9:
            raise ValueError("colour %s appears %d times, expected 9" % (c, n))
    out = []
    for f in FACES:
        for ch in faces_colours[f]:
            out.append(colour_to_facelet(centre, ch))
    return "".join(out)


def parse_face_input(text):
    """9 colour letters (spaces allowed), or 9 facelet letters URFDLB.
    Returns the 9 letters as entered, or raises ValueError."""
    s = "".join(text.split()).upper()
    if len(s) != 9:
        raise ValueError("need 9 stickers, got %d" % len(s))
    if all(ch in COLOURS for ch in s):
        return s, "colour"
    if all(ch in FACES for ch in s):
        return s, "facelet"
    raise ValueError("use only colour letters %s (or face letters %s)" % (COLOURS, FACES))


def _chunk_kind(s):
    """'WWW' -> 'colour', 'URF' -> 'facelet', anything else -> None."""
    if len(s) == 3 and all(ch in COLOURS for ch in s):
        return "colour"
    if len(s) == 3 and all(ch in FACES for ch in s):
        return "facelet"
    return None


def read_face(face, input_fn=input):
    print("\n%s -- enter its 9 stickers as seen from outside:" % FACE_NAMES[face])
    print("  either 9 at once, e.g.  WWRWYW RWW, or 3 rows of 3, top row first")
    print("  (the middle sticker of the middle row is the centre)")
    collected, kind = "", None
    while len(collected) < 9:
        row = len(collected) // 3 + 1
        prompt = "  %s: " % face if not collected else "  %s row %d: " % (face, row)
        try:
            text = input_fn(prompt).strip()
        except EOFError:
            print("\ninput ended before the cube was complete")
            raise SystemExit(1)
        if text.lower() in ("quit", "exit"):
            raise SystemExit(0)
        if text.lower() == "redo":
            collected, kind = "", None
            continue
        s = "".join(text.split()).upper()
        if len(s) == 9 and not collected:
            try:
                letters, k = parse_face_input(text)
            except ValueError as e:
                print("  %s -- try again (or 'redo' / 'quit')" % e)
                continue
            if k == "facelet":
                print("  (read as facelet letters, not colours)")
            return letters, k
        chunk_kind = _chunk_kind(s)
        if chunk_kind is None:
            print("  need 3 stickers (one row) or 9 (the whole face), got %d -- try again" % len(s))
            continue
        if kind is not None and chunk_kind != kind:
            print("  don't mix colour and facelet letters on one face -- try again (or 'redo')")
            continue
        kind = chunk_kind
        collected += s
    if kind == "facelet":
        print("  (read as facelet letters, not colours)")
    return collected, kind


def colours_string_to_facelets(text):
    """54 colour letters (or 54 facelet letters) in U R F D L B order."""
    s = "".join(text.split()).upper()
    if len(s) != 54:
        raise ValueError("need 54 stickers, got %d" % len(s))
    if all(ch in COLOURS for ch in s):
        return colours_to_facelets({f: s[i * 9:(i + 1) * 9] for i, f in enumerate(FACES)})
    if all(ch in FACES for ch in s):
        return s
    raise ValueError("use only colour letters %s (or face letters %s)" % (COLOURS, FACES))


def solve(facelets, solver, improve_ms):
    cmd = [solver, "--json", "--improve-ms", str(improve_ms), facelets]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    try:
        result = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        print("solver output was not JSON:\n%s\n%s" % (p.stdout, p.stderr))
        return None
    if result.get("error"):
        print("solver rejected this cube: %s" % result["error"])
        print("(usually one sticker was misread -- re-enter the face it is on)")
        return None
    return result


def main(argv):
    solver = os.path.join(HERE, "cube5_solver")
    improve_ms = 300
    facelets = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--solver" and i + 1 < len(argv):
            solver = argv[i + 1]; i += 2
        elif a == "--improve-ms" and i + 1 < len(argv):
            improve_ms = int(argv[i + 1]); i += 2
        elif a == "--facelets" and i + 1 < len(argv):
            facelets = argv[i + 1].strip().upper(); i += 2
        elif a == "--colours" and i + 1 < len(argv):
            try:
                facelets = colours_string_to_facelets(argv[i + 1])
            except ValueError as e:
                print("%s" % e); return 1
            i += 2
        elif a == "--colours-from-stdin":
            try:
                facelets = colours_string_to_facelets(sys.stdin.read())
            except ValueError as e:
                print("%s" % e); return 1
            i += 1
        elif a == "--scramble" and i + 1 < len(argv):
            import verify
            facelets = verify.scramble_to_facelets(argv[i + 1]); i += 2
        elif a in ("-h", "--help"):
            print(__doc__); return 0
        else:
            print("unknown argument %r (try --help)" % a); return 1

    if facelets is None:
        print("Enter the cube face by face, U on top, F in front.")
        print("Colours: W white, Y yellow, R red, O orange, G green, B blue.")
        faces = {}
        kinds = {}
        for face in FACES:
            faces[face], kinds[face] = read_face(face)
        if all(k == "facelet" for k in kinds.values()):
            facelets = "".join(faces[f] for f in FACES)
        elif any(k == "facelet" for k in kinds.values()):
            print("\nMixed colour and facelet faces -- enter all faces the same way.")
            return 1
        else:
            try:
                facelets = colours_to_facelets(faces)
            except ValueError as e:
                print("\n%s" % e)
                print("Check the centres (each face's middle sticker) and re-enter.")
                return 1
        print("\nFacelets: %s" % facelets)

    result = solve(facelets, solver, improve_ms)
    if result is None:
        return 1
    moves = result["moves"]
    print("\nSolution (%d moves, %.1f ms): %s" % (result["length"], result["total_ms"], " ".join(moves) or "(already solved)"))
    print("Phase 1: %s" % " ".join(result["phase1"]))
    print("Phase 2: %s" % " ".join(result["phase2"]))
    try:
        import verify
        print("Verified: %s" % ("SOLVED" if verify.is_solved(verify.apply_moves(facelets, moves)) else "NOT SOLVED"))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
