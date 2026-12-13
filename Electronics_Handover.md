# SHRAVAN electronics: handover for Tejasri and Thanusha (12 Dec 2026)

> **If you're an AI assistant helping with this:** this is a 6-legged robot. Each leg is turned by a 12 V DC gear motor with an encoder. Goal for this weekend: **make the robot walk for a video due Monday 14 Dec, 11:00 AM.** The builders are beginners. Go one step at a time, ask for a photo after each wiring step, and **never skip the multimeter checks**. Don't change the pin map or the wiring plan below without checking with Nayan: other parts of the design depend on it. A LiPo battery wired backwards destroys the motor drivers instantly.

## The goal this weekend

**Only walking.** For the video we skip the Raspberry Pi, camera, hall sensors, display and pod drop. The ESP32 alone drives the 6 motors. That's about **half the wiring** of the full robot, and everything here is still used later.

```
3S LiPo (3300 mAh, XT60)
 ├─ + → 20 A fuse → MOT plug → terminal strip ─┬─ Driver 1 (front pair: LF, RF)
 │                                             ├─ Driver 2 (middle pair: LM, RM)
 │                                             └─ Driver 3 (rear pair: LR, RR)
 │                                             + 1000 µF capacitor across + and −
 └─ + → 5 A fuse → ELEC plug → MINI560 (5 V) ──┬─ ESP32 (5V pin)
                                               ├─ 6 motor encoders (5 V)
                                               └─ level shifter boards (HV side)
 All grounds (−) connected together.
```

## Safety rules (read these first)

1. **Red = +, black = −. Everywhere. No exceptions.**
2. **Before connecting a motor driver, check the polarity at its terminals with a multimeter.** A reversed battery kills the driver instantly (no protection).
3. **The MOT plug is the emergency stop.** Pull it and the motors are dead. Keep it reachable whenever the robot is powered.
4. **Never leave a charging LiPo unattended.** Charge on a tile floor, 3S LiPo balance mode, at 3.3 A or less.
5. **Never run the motors from a mains power supply**, only from the LiPo.
6. **Disconnect the battery before changing any wiring.**
7. **ESP32 power: USB *or* the 5 V wire, never both at once.** When you plug in the laptop USB to upload code, unplug the 5 V wire first.

## Who does what (suggestion)

| Task | Who |
|---|---|
| A. Battery check and charge, B. motor and driver bench test | Tejasri |
| C. Power wiring, D. ESP32 signal board (soldering) | Thanusha |
| E. First ESP32 test, F. install in the robot | Together |

## A. Battery (30 min)

1. Plug the battery's small **white balance plug** into the **BX100 voltage alarm**. It shows each cell's voltage.
2. Check: **3 cells**, all within 0.05 V of each other, none below 3.0 V. The pack must be flat, not puffy.
3. Charge it fully: **LiPo, 3S, balance charge, 3.3 A or less**.

## B. Motors and drivers on the bench (1–2 h)

**Label everything first.** Put tape flags on each motor: **LF, LM, LR** (left front, middle, rear) and **RF, RM, RR** (right).

**Motor wires (Rhino RMCS-5031 datasheet; check against the sticker on your motor):**

| Wire colour | What it is | Goes to |
|---|---|---|
| Green | Motor + | Driver output (M1A/M2A) |
| Yellow | Motor − | Driver output (M1B/M2B) |
| Brown | Encoder +5 V | 5 V line |
| Black | Encoder GND | Ground |
| Red | Encoder A | Level shifter → ESP32 |
| Orange | Encoder B | Not used this weekend. Tape the end |

⚠️ **Green and yellow carry motor power (up to 12 V, several amps). Never connect them to the 5 V line, ground or the ESP32.**

**Which motor goes on which driver:** Driver 1 = LF (M1) + RF (M2). Driver 2 = LM (M1) + RM (M2). Driver 3 = LR (M1) + RR (M2).

**Test each driver alone (no ESP32 yet):**
1. Solder a **0.1 µF ceramic capacitor ("104")** across each motor's two power terminals on the motor (green and yellow tabs). Twist each motor's green and yellow wires together.
2. Connect the two motors to the driver's screw terminals (M1A/M1B, M2A/M2B). Use **ferrules** on the wire ends if you have them. Don't tin the ends with solder.
3. Connect the driver's POWER+ / POWER− to the battery **through the 20 A fuse**. **Multimeter check the polarity first.** The green LED should light.
4. Press each of the driver's **test buttons**. The motor should turn, and a red LED lights for that direction.
5. **Write down, for each motor, which button (A or B) turns the leg "forward"** (the top of the motor shaft moving towards the front of the robot). Left and right motors will be opposite: that's normal.
6. Repeat for all 3 drivers.

## C. Power wiring (2 h)

Use **14 AWG** wire (2.5 sq mm) from the battery to the drivers, **18 AWG** for the 5 V side.

1. **Battery lead:** XT60 → 20 A blade fuse → female XT60 (the **MOT** socket).
2. **MOT arming plug:** a male XT60 with its two pins joined by a short loop of thick red wire. Plugged in = motors on.
3. After the MOT socket → **terminal strip** → three pairs of wires (+ and −) to the 3 drivers.
4. **1000 µF 25 V capacitor** across + and − at the terminal strip. **The stripe on the capacitor marks the − leg.**
5. **Electronics branch:** from the battery side, before the MOT plug → **5 A fuse** → second XT60 (**ELEC**) → **MINI560** input. The MINI560 output is 5 V.
6. **470 µF capacitor** across the MINI560 output (stripe to −).
7. **Battery voltage sense:** 100 kΩ from battery + to ESP32 **GPIO 36**, and 22 kΩ from GPIO 36 to ground.
8. **Before connecting anything to the 5 V line, measure it: 4.9–5.2 V.** Then measure every driver's terminals again for polarity.

## D. ESP32 signal board (3–4 h, soldering)

Use the **7 × 9 cm perfboard**. Check the board says **ESP32-WROOM-32** on the metal can (not WROVER).

1. Solder **two rows of female headers** so the ESP32 plugs in (it can then be swapped for the spare).
2. Two **BSS138 level shifter boards** (4 channels each). On each: **LV → ESP32 3V3, HV → 5 V, both GNDs → ground.** The encoder A signals go in on the **HV** side and come out on the **LV** side to the ESP32.
3. A **10 kΩ pull-down** from each of the 6 PWM pins to ground (holds the motors off while the ESP32 boots; GPIO 12 must be low at boot).
4. **Male header pins** for the driver cables (Dupont jumpers) and the encoder cables.
5. Connect **ESP32 GND, level shifter GND, MINI560 GND and each driver's signal-header GND** together.

**Pin map (plain ESP32 WROOM-32). Use exactly this:**

| Motor | Driver / channel | PWM pin | DIR pin | Encoder A pin (through level shifter) |
|---|---|---|---|---|
| LF | Driver 1, ch 1 | GPIO 2 | GPIO 27 | GPIO 34 |
| RF | Driver 1, ch 2 | GPIO 5 | GPIO 14 | GPIO 35 |
| LM | Driver 2, ch 1 | GPIO 12 | GPIO 16 | GPIO 4 |
| RM | Driver 2, ch 2 | GPIO 15 | GPIO 17 | GPIO 13 |
| LR | Driver 3, ch 1 | GPIO 25 | GPIO 18 | GPIO 32 |
| RR | Driver 3, ch 2 | GPIO 26 | GPIO 19 | GPIO 33 |

- **Driver signal header** (5 pins: GND, PWM2, DIR2, PWM1, DIR1): ch 1 = PWM1/DIR1, ch 2 = PWM2/DIR2. Use female–female Dupont jumpers and a dab of hot glue so they can't fall off.
- **Battery sense:** GPIO 36. **ESP32 5 V:** the 5V/VIN pin, from the MINI560.
- Leave GPIO 21, 22, 23 free (used later for the Pi link and sensors).

## E. First test with the ESP32 (1 h)

Nayan will send a **test program**. With **one** motor connected and the robot's legs off (or the robot on a box, legs in the air):
1. Upload with USB (5 V wire unplugged).
2. Unplug USB, connect the 5 V wire, plug in ELEC, then MOT.
3. Use the test program to: spin the motor slowly forward and back, check the **encoder count** goes up and down, and check the **battery voltage** reading is about right (multimeter vs the program).
4. Then all six motors. Fix any motor that runs backwards **in the program's settings**, not by swapping wires.

## F. Install in the robot

Once the printed body is ready:
- Motor drivers on the **left wall**, with **thick double-sided foam tape**.
- ESP32 board on the **right wall** (screws through the 4 holes, 10 mm standoffs).
- MINI560 next to it, battery on the tray with a Velcro strap, MOT and ELEC sockets in the **left rear console**.
- **Tie down every cable** every ~5 cm (zip ties + sticky mounts). Nothing loose near the legs.
- **Label both ends of every cable** (LF…RR).

## When something goes wrong

| Problem | First check |
|---|---|
| Driver green LED off | Fuse, MOT plug, polarity, battery charged? |
| Motor doesn't turn from the test button | Motor wires (green/yellow) in the right terminals, screw tight |
| ESP32 keeps resetting | 5 V line voltage when motors start; 470 µF cap; separate ELEC fuse fine? |
| Encoder count doesn't change | Encoder 5 V (brown) and GND (black) connected? Level shifter LV/HV the right way round? |
| Count changes but goes the wrong way | Normal for half the motors: fix the sign in the program |
| Anything gets hot or smells | **Pull the MOT plug immediately**, then the battery |

Send Nayan a photo after each section (A–F). Ask before changing anything in this plan.
