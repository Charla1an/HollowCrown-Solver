import serial
import subprocess
import json
import sys
import time

ready      = False
finished   = False
colour_inp = False
facelets   = ""

if len(sys.argv) > 1 and sys.argv[1] == "--scramble":
  scramble = subprocess.run(
    ["python3", "solver/scramble.py", "--faces", "DRLFB"],
    capture_output=True,
    text=True
  )
  
  moves = scramble.stdout.strip().split()
  print(" ".join(moves))
  arduino_json = json.dumps({"m": moves})

  with serial.Serial('/dev/ttyACM0', 115200, timeout=1) as ser:
    for i in range(0, 4):
      line = ser.readline()
      if line.strip()==b"READY":
        ready = True

    if ready==True:
      ser.write((arduino_json + "\n").encode())
      start = time.time()
      while finished==False:
        line2 = ser.readline()
        if time.time() - start > 60:
          print("Error:  Arduino did not reply DONE in 60 seconds")
          sys.exit(1)
        if line2.strip():
          print(line2.strip().decode())
        if line2.strip()==b"DONE" or line2.startswith(b"deserializeJson()") or line2.startswith(b"ERR"):
          finished=True
          if line2.strip()!=b"DONE":
            print(f"Error: Arduino replied {line2}")
            sys.exit(1)
    else:
      print(f"Error: Arduino did not reply READY - check the port and that it is plugged in.")
      sys.exit(1)
      

elif len(sys.argv) > 1 and sys.argv[1] == "--solve":
  user_input = input("Enter the cube state or scramble:")
  user_input = user_input.strip()

  is_face = len(user_input) == 54 and ' ' not in user_input and set(user_input) <= set("URFDLB")
  is_colour = len(user_input) == 54 and ' ' not in user_input and set(user_input) <= set("WYROGB")

  if is_face==False and is_colour==False:
    if " " in user_input:
      solution = subprocess.run(
        ["./solver/cube5_solver", "--json", "--scramble", user_input],
        capture_output=True,
        text=True
      )

  elif is_colour==True:
    mapping = {user_input[4]:"U", user_input[13]:"R", user_input[22]:"F", 
               user_input[31]:"D", user_input[40]:"L", user_input[49]:"B"}
    for ch in user_input:
      facelets += mapping[ch]
    colour_inp=True

  elif is_face==True:
    solution = subprocess.run(
      ["./solver/cube5_solver", "--json", user_input],
      capture_output=True,
      text=True
    )
    facelets = user_input

  if colour_inp==True:
    solution = subprocess.run(
      ["./solver/cube5_solver", "--json", facelets],
      capture_output=True,
      text=True
    )

  if is_face==False and is_colour==False and " " not in user_input:
    print(f"Error: invalid input '{user_input}' — not a scramble, facelets, or colour facelets. Enter 54 letters or a scramble with spaces.")
    sys.exit(1)

  if is_face==False and is_colour==False:
    facelets = subprocess.run(
      ["python3", "solver/tests/verify.py", "--scramble", user_input],
      capture_output=True,
      text=True
    ).stdout.strip()

  data = json.loads(solution.stdout)

  if data["error"] is not None:
    print(f"Error: solver failed: {data['error']}")
    sys.exit(1)

  moves = data["moves"]
  arduino_json = json.dumps({"m": moves})

  # VERIFICATION

  check = subprocess.run(
    ["python3", "solver/tests/verify.py", facelets, " ".join(moves)],
    capture_output=True,
    text=True
  )


  if check.stdout.strip()=="SOLVED":
    with serial.Serial('/dev/ttyACM0', 115200, timeout=1) as ser:
      for i in range(0, 4):
        line = ser.readline()
        if line.strip()==b"READY":
          ready = True

      if ready==True:
        ser.write((arduino_json + "\n").encode())
        start = time.time()
        while finished==False:
          line2 = ser.readline()
          if time.time() - start > 60:
            print("Error: Arduino did not reply DONE in 60 seconds.")
            sys.exit(1)
          if line2.strip():
            print(line2.strip().decode())
          if line2.strip()==b"DONE" or line2.startswith(b"deserializeJson()") or line2.startswith(b"ERR"):
            finished=True
            if line2.strip()!=b"DONE":
              print(f"Error: Arduino replied {line2}")
              sys.exit(1)
      else:
        print(f"Error: Arduino did not reply READY - check the port and that it is plugged in.")
        sys.exit(1)
  else:
    print("Error: verification failed — solution does not solve the cube, not sending.")
    sys.exit(1)