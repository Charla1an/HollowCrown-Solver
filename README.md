# HollowCrown Solver

A robot that scrambles and solves a 3x3 Rubik's cube using only five motors —
one each for **R, L, F, D and B**. The U face has no motor at all and stays
uncovered, so you can watch the top of the cube the whole time it's solving.

<!-- TODO: photo / video of the device here -->

This started as a way to learn electronics and build something real with it:
a 3D-printed frame, five stepper motors, and an Arduino Uno. V1 is assembled
and working — it scrambles a cube and solves it back.

> **Credit where it's due: I did not write the solving algorithm.** The
> solver in [`solver/`](solver/) (`cube5`) was made by Claude, from
> instructions I gave, specially for this project — a solver
> that is never allowed to turn the U face. The mechanical design and build,
> the firmware, and the sender script are mine, built while learning, with
> AI guidance and debugging help along the way. I don't want anyone reading
> this to think the algorithm is my work; it isn't.

## Why five faces?

Most cube robots turn all six faces, and a few turn four. I wanted to build
a five-face one and see how far I could push the solve times with that
restriction. The top face stays uncovered and visible, there's one less
motor and driver to wire up, and the cube sits in a single rigid structure
with the frame assembled around it.

The trade-off is longer solutions: with no U turns allowed, they come out at
about 26 moves on average. And to be clear about where this stands — the
times are long right now. V1 was built to work and to be ready for further
changes, not to be fast yet. Speed is what the next versions are for.

As said above, the solver that handles the no-U restriction was made for
this project by Claude, not by me; its own README in [`solver/`](solver/)
explains how the restricted search works.

## How it works

A laptop does the thinking and an Arduino does the turning:

1. You give the sender script a scramble, or type in the cube's state by
   facelets or colours. Usually the device scrambles the cube itself and
   prints the scramble, which you then feed back in to solve — since the
   cube lives in the frame, its state is known without scanning it.
2. The Claude-made solver — a two-phase search with all U moves removed —
   works out a solution using only D, R, L, F and B turns.
3. Before anything moves, the sender replays that solution through an
   independent cube model and refuses to send it if it doesn't actually
   solve the cube.
4. The whole solution goes to the Arduino as one JSON batch over USB serial.
   The firmware validates every move first, then steps the five motors
   through the sequence.

A few details I like:

- **One shared enable line, five separate step lines.** All five drivers hold
  the cube still during a solve, but only the motor being pulsed can turn.
  The drivers also stay disabled while the Arduino resets or is being
  flashed, thanks to pull-ups on the enable line, so the cube doesn't twitch
  every time you upload code.
- **The bottom gripper is the datum.** The cube seats on the D gripper,
  which keeps everything aligned, and each gripper arm is a single printed
  piece straight on the motor shaft.
- **Nothing moves on a bad batch.** If one move in the sequence is invalid,
  the firmware rejects the whole thing before any motor turns.

## Repository layout

```
sender.py      Python script that runs the solver and talks to the Arduino
src/main.cpp   Arduino Uno firmware (PlatformIO, config in platformio.ini)
solver/        cube5, the Claude-made five-face solver, plus its tools
hardware/      FreeCAD source, STEP exports, and the wiring schematic
```

---

## Building your own

Everything below this line is for people who want to build one themselves.
It describes this build as it stands — a working v1, not a polished kit.

### Parts

- 55 mm 3x3 cube (Cubelelo Drift 3M in this build)
- 5x NEMA 17 stepper motors, direct drive to the gripper arms
- 5x A4988 stepper drivers, each with a 100 µF capacitor across VMOT/GND.
  Current limit set with Vref ≈ 0.80 V (≈1.0 A with the R100 sense resistors
  on these boards — check your own boards before copying that number)
- Arduino Uno (an SMD clone with CH340G in this build)
- A laptop as host, over USB serial. This isn't meant to be portable,
  so there's no onboard computer — the laptop stays in the loop
- 12 V motor supply — an ATX PSU here — through a 5 A fuse and a TB-4506
  terminal block, separate from the 5 V logic supply
- 3D-printed frame and grippers: FreeCAD source and STEP files in
  [`hardware/`](hardware/)

### Wiring

![Wiring schematic](hardware/wiring.svg)

Notes that the schematic doesn't show:

- A4988 SLEEP and RESET must be tied together **and** to 5 V. Tying them
  only to each other leaves them floating and the driver disabled. Ask me
  how I know.
- Motor coil colours above are for these motors. Check your own coil pairs
  with a multimeter instead of trusting colours.
- The 12 V ground return is three parallel Dupont branches, because with a
  shared enable line all five motors draw holding current at once and one
  Dupont pin isn't enough.
- **Fun fact from this build:** plug those ground branches into the red 5 V
  rail instead of the blue GND rail and your 12 V supply magically becomes
  \~17 V, the motors stall and buzz, and you get to spend an evening
  debugging a power supply that was never broken. Check the ground return
  first.

### Software

Build the solver (needs a C++17 compiler and Python 3):

```
make -C solver
make -C solver test     # optional end-to-end tests
```

Flash the firmware (needs [PlatformIO](https://platformio.org/); the only
dependency, ArduinoJson, is declared in `platformio.ini`):

```
pio run -t upload
```

Run the sender from the repository root (needs Python 3 with `pyserial`;
the serial port is hardcoded to `/dev/ttyACM0` in `sender.py`):

```
python3 sender.py --scramble   # scramble the cube, prints the scramble
python3 sender.py --solve      # prompts for a scramble, facelets, or colours
```

### Serial protocol

One JSON batch per line at 115200 baud, containing the whole solution:

```json
{"m": ["R", "R'", "D", "F2", "B'"]}
```

Tokens are a face letter (`R L F B D`, never `U`) with an optional `'`
(counter-clockwise) or `2` (180°) suffix. The Arduino replies `READY` at
startup, then `RECEIVED`, `INITIALISING` and `DONE` for a good batch, or an
error line for a bad one. (The error messages themselves are due a cleanup.)

## Current state and what's next

Working now: scrambling, solving from a printed scramble / facelets /
colours, and solution verification before anything moves.

Known bugs:

- An empty move batch (`{"m": []}`, which is what an already-solved cube
  produces) never replies `DONE` and leaves the drivers enabled, so the
  sender times out. Fix planned.

Planned later:

- Acceleration ramping and faster move timing — this is the main direction
  now that v1 works (currently fixed-rate and deliberately conservative)
- A PCB instead of breadboard / Dupont wiring

100 stars and I'll try to make my own solving algorithm.
