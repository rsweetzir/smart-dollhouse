# Checks carrier.kicad_pcb against the firmware and the hardware pinouts, pad by pad.
# It reads the GPIO numbers from the ESPHome config and the PCA9685 channels from dollhouse_common.yaml,
# so a pin changed in the firmware but not on the board (or the reverse) shows up here.
# Run with KiCad's own Python:
#   .../KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 -I check_carrier.py
# Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
import os
import re
import sys
import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.normpath(os.path.join(HERE, "..", "..", "..", "firmware"))
board = P.LoadBoard(os.path.join(HERE, "carrier.kicad_pcb"))

# ---- what the board actually connects ----------------------------------------------------------
def net_of(ref, pad):
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        return None
    for p in fp.Pads():
        if p.GetNumber() == str(pad):
            n = p.GetNetname()
            return n or None
    return None

fails, checks = [], 0

def same(a, b, why):
    """a and b are (ref, pad); they must share a (non-empty) net."""
    global checks
    checks += 1
    na, nb = net_of(*a), net_of(*b)
    if na is None or na != nb:
        fails.append(f"{why}: {a[0]}.{a[1]} is on '{na}', {b[0]}.{b[1]} is on '{nb}'")

def differ(a, b, why):
    global checks
    checks += 1
    if net_of(*a) == net_of(*b):
        fails.append(f"{why}: {a[0]}.{a[1]} and {b[0]}.{b[1]} are both on '{net_of(*a)}'")

def on(a, name, why):
    global checks
    checks += 1
    if net_of(*a) != name:
        fails.append(f"{why}: {a[0]}.{a[1]} is on '{net_of(*a)}', expected '{name}'")

# ---- firmware -----------------------------------------------------------------------------------
sub = {}
for line in open(os.path.join(FW, "dollhouse.yaml")):
    m = re.match(r"\s+(\w+):\s*GPIO(\d+)", line)
    if m:
        sub[m.group(1)] = int(m.group(2))
chan = {}
for line in open(os.path.join(FW, "dollhouse_common.yaml")):
    m = re.search(r"id:\s*(\w+_out),.*channel:\s*(\d+)", line)
    if m:
        chan[m.group(1)] = int(m.group(2))
rgb = {}
cur = None
for line in open(os.path.join(FW, "dollhouse_aux_2rgb.yaml")):
    m = re.search(r'name:\s*"RGB strip (\d)"', line)
    if m:
        cur = int(m.group(1))
    m = re.match(r"\s+(red|green|blue):\s*(\w+)", line)
    if m and cur:
        rgb[(cur, m.group(1))] = chan[m.group(2)]
need = ["i2c_sda", "i2c_scl", "pca_oe", "pixel1_pin", "pixel1_sense_pin", "pixel2_pin", "pixel2_sense_pin", "bank1_sense_pin", "bank2_sense_pin", "vin_sense_pin", "v5_sense_pin", "thermistor_pin"] + [f"sw{i}" for i in range(1, 9)]
missing = [k for k in need if k not in sub] + [f"z{i}_out" for i in range(1, 9) if f"z{i}_out" not in chan]
if missing or len(rgb) != 6:
    sys.exit(f"could not read from the firmware: {missing or 'RGB strip colours'}")

# ---- Freenove ESP32-S3 header, socket pad numbers (from the board's own silkscreen) ---------------
TOPROW = ["TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "GND"]
BOTROW = ["3V3", "EN", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V"]
ESP = {n: i + 1 for i, n in enumerate(BOTROW)}
ESP.update({n: 21 + i for i, n in enumerate(TOPROW)})
gpio = lambda g: ("U4", ESP[str(g)])

# PCA9685 channel -> (ribbon header, pin). Pin 1 of each header is the group's highest channel (module numbers right to left).
RIB = {}
for ref, top in [("J20", 15), ("J19", 11), ("J16", 7), ("J15", 3)]:
    for p in range(4):
        RIB[top - p] = (ref, p + 1)

ROOMS = [f"J{3+i}" for i in range(8)]
ULN_OUT = [16, 15, 14, 13]                 # OUT1..OUT4; input is the pin opposite: 17 - out

# ---- rooms: light and switch ----------------------------------------------------------------------
for i in range(8):
    room, z = ROOMS[i], i + 1
    uln, fuse, jp = ("U1", "F4", "JP1") if i < 4 else ("U2", "F5", "JP2")
    out = ULN_OUT[i % 4]
    same((room, 2), (uln, out), f"room {z} light- to its ULN output")
    same((uln, 17 - out), RIB[chan[f"z{z}_out"]], f"room {z}: ULN input to PCA channel {chan[f'z{z}_out']} (firmware)")
    same((room, 1), (uln, 9), f"room {z} LIGHT+ to its ULN COM")
    same((room, 1), (fuse, 2), f"room {z} LIGHT+ through its bank fuse")
    same((room, 3), ("J1", 2), f"room {z} pin 3 is ground")
    rr = f"R{9+z}"
    same((room, 4), (rr, 1), f"room {z} switch to its guard resistor")
    same((rr, 2), gpio(sub[f"sw{z}"]), f"room {z} guard resistor to GPIO{sub[f'sw{z}']} (firmware sw{z})")
    differ((room, 4), gpio(sub[f"sw{z}"]), f"room {z} switch must pass through its resistor")

# ---- RGB strips -----------------------------------------------------------------------------------
for k, (ref, uln, fuse) in {1: ("J17", "U1", "F4"), 2: ("J18", "U2", "F5")}.items():
    same((ref, 1), (uln, 9), f"RGB {k} LIGHT+ to its ULN COM")
    same((ref, 1), (fuse, 2), f"RGB {k} LIGHT+ through its bank fuse")
    for pin, colour, out in [(2, "red", 12), (3, "green", 11), (4, "blue", 10)]:   # OUT5, OUT6, OUT7
        same((ref, pin), (uln, out), f"RGB {k} {colour} to its ULN output")
        same((uln, 17 - out), RIB[rgb[(k, colour)]], f"RGB {k} {colour}: ULN input to PCA channel {rgb[(k, colour)]} (firmware)")

# ---- light-bank supply jumpers and fuses -----------------------------------------------------------
for jp, fuse, uln in [("JP1", "F4", "U1"), ("JP2", "F5", "U2")]:
    same((jp, 2), (fuse, 1), f"{jp} middle pin feeds {fuse}")
    same((jp, 1), ("D1", 1), f"{jp} pin 1 is VIN")
    same((jp, 3), ("F2", 2), f"{jp} pin 3 is +5V")
    on((uln, 8), net_of("J1", 2), f"{uln} pin 8 is ground")

# ---- PCA9685 control ribbon -----------------------------------------------------------------------
same(("J14", 1), ("J1", 2), "J14 pin 1 GND")
same(("J14", 2), gpio(sub["pca_oe"]), f"J14 OE to GPIO{sub['pca_oe']} (firmware pca_oe)")
same(("J14", 3), gpio(sub["i2c_scl"]), f"J14 SCL to GPIO{sub['i2c_scl']} (firmware)")
same(("J14", 4), gpio(sub["i2c_sda"]), f"J14 SDA to GPIO{sub['i2c_sda']} (firmware)")
same(("J14", 5), ("U4", ESP["3V3"]), "J14 VCC is 3V3 (never 5 V)")
same(("R1", 2), ("J14", 2), "R1 pulls OE")
same(("R1", 1), ("U4", ESP["3V3"]), "R1 pulls OE up to 3V3 (outputs off until the firmware enables them)")

# ---- OLED, thermistor ---------------------------------------------------------------------------
same(("J11", 1), ("J1", 2), "OLED GND"); same(("J11", 2), ("U4", ESP["3V3"]), "OLED VCC is 3V3")
same(("J11", 3), gpio(sub["i2c_scl"]), "OLED SCL"); same(("J11", 4), gpio(sub["i2c_sda"]), "OLED SDA")
same(("J12", 1), gpio(sub["thermistor_pin"]), f"thermistor to GPIO{sub['thermistor_pin']} (firmware)")
same(("J12", 2), ("J1", 2), "thermistor low side to ground")
same(("R2", 1), ("U4", ESP["3V3"]), "R2 from 3V3"); same(("R2", 2), ("J12", 1), "R2 to the thermistor junction")

# ---- pixels -----------------------------------------------------------------------------------------
on(("U3", 1), net_of("J1", 2), "74AHCT125 1OE grounded (buffer 1 on)")
on(("U3", 4), net_of("J1", 2), "74AHCT125 2OE grounded (buffer 2 on)")
same(("U3", 14), ("F2", 2), "74AHCT125 VCC is +5V (it makes the 5 V data level)")
on(("U3", 7), net_of("J1", 2), "74AHCT125 GND")
for oe in (10, 13):
    same(("U3", oe), ("F2", 2), f"74AHCT125 pin {oe} (unused OE) high")
for a in (9, 12):
    on(("U3", a), net_of("J1", 2), f"74AHCT125 pin {a} (unused input) grounded")
for k, inp, out, r, j, jp, c, rt, rb in ((1, 2, 3, "R3", "J13", "JP3", "C4", "R4", "R5"),
                                         (2, 5, 6, "R18", "J24", "JP4", "C9", "R19", "R20")):
    pin = sub[f"pixel{k}_pin"]
    same(("U3", inp), gpio(pin), f"74AHCT125 {k}A from GPIO{pin} (firmware pixel{k}_pin)")
    same(("U3", out), (r, 1), f"{k}Y to {r}"); same((r, 2), (j, 2), f"{r} to strip {k} DIN")
    same((j, 1), (jp, 2), f"strip {k} PIX{k}+ from {jp}"); same((j, 3), ("J1", 2), f"strip {k} GND")
    same((jp, 1), ("D1", 1), f"{jp} pin 1 is VIN"); same((jp, 3), ("F2", 2), f"{jp} pin 3 is +5V")
    same((c, 1), (j, 1), f"{c} + on PIX{k}+"); same((c, 2), ("J1", 2), f"{c} - on ground")
    same((rt, 1), (j, 1), f"{rt} 100k from PIX{k}+"); same((rt, 2), (rb, 1), f"{rt}-{rb} sense junction")
    same((rb, 2), ("J1", 2), f"{rb} 10k to ground")
    sp = sub[f"pixel{k}_sense_pin"]
    same((rt, 2), gpio(sp), f"strip {k} sense to GPIO{sp} (firmware pixel{k}_sense_pin)")
for top, bot, bank, ref_plus, k in (("R6", "R7", 1, ("J3", 1), "bank1_sense_pin"), ("R8", "R9", 2, ("J7", 1), "bank2_sense_pin")):
    same((top, 1), ref_plus, f"{top} 100k from LIGHT{bank}+ (after the bank fuse)")
    same((top, 2), (bot, 1), f"{top}-{bot} bank {bank} sense junction")
    same((bot, 2), ("J1", 2), f"{bot} 10k to ground")
    same((top, 2), gpio(sub[k]), f"bank {bank} sense to GPIO{sub[k]} (firmware {k})")
# supply meters: the buck module's input (VIN) and output (+5V)
for top, bot, src, name, k in (("R21", "R22", ("D1", 1), "VIN", "vin_sense_pin"), ("R23", "R24", ("F2", 2), "+5V", "v5_sense_pin")):
    same((top, 1), src, f"{top} from {name}")
    same((top, 2), (bot, 1), f"{top}-{bot} {name} meter junction")
    same((bot, 2), ("J1", 2), f"{bot} 10k to ground")
    same((top, 2), gpio(sub[k]), f"{name} meter to GPIO{sub[k]} (firmware {k})")

# ---- power path -------------------------------------------------------------------------------------
same(("J1", 1), ("F1", 1), "VIN input to F1")
same(("F1", 2), ("D1", 2), "F1 to D1 anode")
same(("D1", 1), ("U6", "IN+"), "D1 cathode (VIN) to the buck module IN+")
same(("U6", "IN-"), ("J1", 2), "buck IN- ground"); same(("U6", "OUT-"), ("J1", 2), "buck OUT- ground")
same(("U6", "OUT+"), ("F2", 1), "buck OUT+ to F2")
same(("D3", 1), ("F2", 2), "5 V TVS cathode on +5V"); same(("D3", 2), ("J1", 2), "5 V TVS anode on ground")
same(("D4", 1), ("D1", 1), "VIN TVS cathode on VIN"); same(("D4", 2), ("J1", 2), "VIN TVS anode on ground")
same(("D2", 2), ("F2", 2), "D2 anode on +5V"); same(("D2", 1), ("U4", ESP["5V"]), "D2 cathode to the ESP32 5V pin")
same(("C3", 1), ("U4", ESP["5V"]), "C3 + at the ESP32 5V pin")
for c in ("C1", "C2"):
    same((c, 1), ("F2", 2), f"{c} + on +5V"); same((c, 2), ("J1", 2), f"{c} - on ground")
same(("F3", 1), ("F2", 2), "F3 from +5V"); same(("F3", 2), ("J22", 4), "F3 to USB-C V")
same(("J22", 1), ("J1", 2), "USB-C G is ground")
for gnd in ("GND",):
    same(("U4", ESP[gnd]), ("J1", 2), "ESP32 GND pin to ground")

# ---- spare headers --------------------------------------------------------------------------------
J21 = ["3V3", "GND", "1", "2", "39", "47", "TX", "RX", "GND", "5V"]
for i, n in enumerate(J21):
    target = ("J1", 2) if n == "GND" else ("U4", ESP[n])
    same(("J21", i + 1), target, f"J21 pin {i+1} ({n})")
for i, n in enumerate(["3V3", "40", "41", "GND"]):
    target = ("J1", 2) if n == "GND" else ("U4", ESP[n])
    same(("J23", i + 1), target, f"J23 RS-485 pin {i+1} ({n})")

# ---- things that must never touch ----------------------------------------------------------------
rails = {"VIN": ("D1", 1), "+5V": ("F2", 2), "3V3": ("U4", ESP["3V3"]), "GND": ("J1", 2), "ESP 5V": ("U4", ESP["5V"])}
names = list(rails)
for a in range(len(names)):
    for b in range(a + 1, len(names)):
        differ(rails[names[a]], rails[names[b]], f"{names[a]} and {names[b]} must be separate")
for g in list(sub.values()):
    for r in ("VIN", "+5V"):
        differ(gpio(g), rails[r], f"GPIO{g} must not be on {r}")
# no firmware GPIO is used twice on the board
used = {}
for k, g in sub.items():
    used.setdefault(g, []).append(k)
for g, ks in used.items():
    if len(ks) > 1:
        fails.append(f"GPIO{g} is used by more than one function in the firmware: {ks}")

print(f"{checks} checks, {len(fails)} failed")
for f in fails:
    print("  FAIL", f)
sys.exit(1 if fails else 0)
