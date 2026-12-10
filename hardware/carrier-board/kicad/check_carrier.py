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
gpio = lambda g: ("U5", ESP[str(g)])

# PCA9685 channel -> (ribbon header, pin). Pin 1 of each header is the group's highest channel (module numbers right to left).
RIB = {}
for ref, top in [("J8", 15), ("J9", 11), ("J11", 7), ("J13", 3)]:
    for p in range(4):
        RIB[top - p] = (ref, p + 1)

ROOMS = ["J2", "J3", "J4", "J6", "J10", "J12", "J14", "J15"]          # rooms 1-8
GUARDS = ["R1", "R2", "R5", "R6", "R7", "R10", "R11", "R13"]  # switch guard resistors, rooms 1-8
ULN_OUT = [16, 15, 14, 13]                 # OUT1..OUT4; input is the pin opposite: 17 - out

# ---- rooms: light and switch ----------------------------------------------------------------------
for i in range(8):
    room, z = ROOMS[i], i + 1
    uln, fuse, jp = ("U2", "F3", "JP1") if i < 4 else ("U4", "F4", "JP2")
    out = ULN_OUT[i % 4]
    same((room, 2), (uln, out), f"room {z} light- to its ULN output")
    same((uln, 17 - out), RIB[chan[f"z{z}_out"]], f"room {z}: ULN input to PCA channel {chan[f'z{z}_out']} (firmware)")
    same((room, 1), (uln, 9), f"room {z} LIGHT+ to its ULN COM")
    same((room, 1), (fuse, 2), f"room {z} LIGHT+ through its bank fuse")
    same((room, 3), ("J1", 2), f"room {z} pin 3 is ground")
    rr = GUARDS[i]
    same((room, 4), (rr, 1), f"room {z} switch to its guard resistor")
    same((rr, 2), gpio(sub[f"sw{z}"]), f"room {z} guard resistor to GPIO{sub[f'sw{z}']} (firmware sw{z})")
    differ((room, 4), gpio(sub[f"sw{z}"]), f"room {z} switch must pass through its resistor")

# ---- RGB strips -----------------------------------------------------------------------------------
for k, (ref, uln, fuse) in {1: ("J7", "U2", "F3"), 2: ("J17", "U4", "F4")}.items():
    same((ref, 1), (uln, 9), f"RGB {k} LIGHT+ to its ULN COM")
    same((ref, 1), (fuse, 2), f"RGB {k} LIGHT+ through its bank fuse")
    for pin, colour, out in [(2, "red", 12), (3, "green", 11), (4, "blue", 10)]:   # OUT5, OUT6, OUT7
        same((ref, pin), (uln, out), f"RGB {k} {colour} to its ULN output")
        same((uln, 17 - out), RIB[rgb[(k, colour)]], f"RGB {k} {colour}: ULN input to PCA channel {rgb[(k, colour)]} (firmware)")

# ---- light-bank supply jumpers and fuses -----------------------------------------------------------
for jp, fuse, uln in [("JP1", "F3", "U2"), ("JP2", "F4", "U4")]:
    same((jp, 2), (fuse, 1), f"{jp} middle pin feeds {fuse}")
    same((jp, 1), ("R12", 2), f"{jp} pin 1 is VIN")
    same((jp, 3), ("F2", 2), f"{jp} pin 3 is +5V")
    on((uln, 8), net_of("J1", 2), f"{uln} pin 8 is ground")

# ---- PCA9685 control ribbon -----------------------------------------------------------------------
same(("J16", 1), ("J1", 2), "J16 pin 1 GND")
same(("J16", 2), gpio(sub["pca_oe"]), f"J16 OE to GPIO{sub['pca_oe']} (firmware pca_oe)")
same(("J16", 3), gpio(sub["i2c_scl"]), f"J16 SCL to GPIO{sub['i2c_scl']} (firmware)")
same(("J16", 4), gpio(sub["i2c_sda"]), f"J16 SDA to GPIO{sub['i2c_sda']} (firmware)")
same(("J16", 5), ("U5", ESP["3V3"]), "J16 VCC is 3V3 (never 5 V)")
same(("R18", 2), ("J16", 2), "R18 pulls OE")
same(("R18", 1), ("U5", ESP["3V3"]), "R18 pulls OE up to 3V3 (outputs off until the firmware enables them)")

# ---- OLED, thermistor ---------------------------------------------------------------------------
same(("J23", 1), ("J1", 2), "OLED GND"); same(("J23", 2), ("U5", ESP["3V3"]), "OLED VCC is 3V3")
same(("J23", 3), gpio(sub["i2c_scl"]), "OLED SCL"); same(("J23", 4), gpio(sub["i2c_sda"]), "OLED SDA")
same(("J22", 1), gpio(sub["thermistor_pin"]), f"thermistor to GPIO{sub['thermistor_pin']} (firmware)")
same(("J22", 2), ("J1", 2), "thermistor low side to ground")
same(("R27", 1), ("U5", ESP["3V3"]), "R27 from 3V3"); same(("R27", 2), ("J22", 1), "R27 to the thermistor junction")

# ---- pixels -----------------------------------------------------------------------------------------
on(("U6", 1), net_of("J1", 2), "74AHCT125 1OE grounded (buffer 1 on)")
on(("U6", 4), net_of("J1", 2), "74AHCT125 2OE grounded (buffer 2 on)")
same(("U6", 14), ("F2", 2), "74AHCT125 VCC is +5V (it makes the 5 V data level)")
on(("U6", 7), net_of("J1", 2), "74AHCT125 GND")
# v0.91: buffers 3 and 4 drive strips 3 and 4 (J19, J21), each with an enable jumper (GND = on, 5V = off),
# a data jumper from a spare GPIO, a 10k pull-down on its input and a 330R output resistor, and the supply of strip 1 / 2.
for k, oe, a_, y, jp_en, jp_d, g, rpd, rser, j, jup in ((3, 10, 9, 8, "JP8", "JP3", 39, "R19", "R25", "J19", "J18"),
                                                     (4, 13, 12, 11, "JP7", "JP4", 47, "R20", "R26", "J21", "J20")):
    same(("U6", oe), (jp_en, 2), f"{k}OE (pin {oe}) on the middle pin of {jp_en}")
    pins = (1, 3)
    nets = {net_of(jp_en, p_) for p_ in pins}
    if nets != {net_of("J1", 2), net_of("F2", 2)}:
        fails.append(f"{jp_en} outer pins must be GND and +5V")
    checks += 1
    same((jp_d, 1), gpio(g), f"{jp_d} pin 1 is GPIO{g} (spare GPIO, also on J24)")
    same((jp_d, 2), ("U6", a_), f"{jp_d} pin 2 to {k}A (pin {a_})")
    same((rpd, 1), ("U6", a_), f"{rpd} pull-down on {k}A"); same((rpd, 2), ("J1", 2), f"{rpd} to ground")
    same(("U6", y), (rser, 1), f"{k}Y to {rser}"); same((rser, 2), (j, 2), f"{rser} to strip {k} DIN")
    same((j, 1), (jup, 1), f"strip {k} shares its supply with {jup}"); same((j, 3), ("J1", 2), f"strip {k} GND")
# the two 5V pins of JP8 and JP7 face each other, so a stray shunt across the gap cannot join 5V to GND
same(("JP7", 3), ("JP8", 1), "JP7 pin 3 and JP8 pin 1 (adjacent) are both +5V")
for r_, oe in (("R21", 10), ("R22", 13)):
    same((r_, 1), ("U6", oe), f"{r_} pull-up on OE pin {oe}"); same((r_, 2), ("F2", 2), f"{r_} to +5V (no shunt = buffer off)")
for k, inp, out, r, j, jp, c, rt, rb in ((1, 2, 3, "R23", "J18", "JP5", "C6", "R28", "R29"),
                                         (2, 5, 6, "R24", "J20", "JP6", "C8", "R30", "R31")):
    pin = sub[f"pixel{k}_pin"]
    same(("U6", inp), gpio(pin), f"74AHCT125 {k}A from GPIO{pin} (firmware pixel{k}_pin)")
    same(("U6", out), (r, 1), f"{k}Y to {r}"); same((r, 2), (j, 2), f"{r} to strip {k} DIN")
    same((j, 1), (jp, 2), f"strip {k} PIX{k}+ from {jp}"); same((j, 3), ("J1", 2), f"strip {k} GND")
    same((jp, 1), ("R12", 2), f"{jp} pin 1 is VIN"); same((jp, 3), ("F2", 2), f"{jp} pin 3 is +5V")
    same((c, 1), (j, 1), f"{c} + on PIX{k}+"); same((c, 2), ("J1", 2), f"{c} - on ground")
    same((rt, 1), (j, 1), f"{rt} 100k from PIX{k}+"); same((rt, 2), (rb, 1), f"{rt}-{rb} sense junction")
    same((rb, 2), ("J1", 2), f"{rb} 10k to ground")
    sp = sub[f"pixel{k}_sense_pin"]
    same((rt, 2), gpio(sp), f"strip {k} sense to GPIO{sp} (firmware pixel{k}_sense_pin)")
for top, bot, bank, ref_plus, k in (("R14", "R15", 1, ("J2", 1), "bank1_sense_pin"), ("R16", "R17", 2, ("J10", 1), "bank2_sense_pin")):
    same((top, 1), ref_plus, f"{top} 100k from LIGHT{bank}+ (after the bank fuse)")
    same((top, 2), (bot, 1), f"{top}-{bot} bank {bank} sense junction")
    same((bot, 2), ("J1", 2), f"{bot} 10k to ground")
    same((top, 2), gpio(sub[k]), f"bank {bank} sense to GPIO{sub[k]} (firmware {k})")
# supply meters: the buck module's input (VIN) and output (+5V)
for top, bot, src, name, k in (("R3", "R4", ("R12", 2), "VIN", "vin_sense_pin"), ("R8", "R9", ("F2", 2), "+5V", "v5_sense_pin")):
    same((top, 1), src, f"{top} from {name}")
    same((top, 2), (bot, 1), f"{top}-{bot} {name} meter junction")
    same((bot, 2), ("J1", 2), f"{bot} 10k to ground")
    same((top, 2), gpio(sub[k]), f"{name} meter to GPIO{sub[k]} (firmware {k})")

# ---- power path -------------------------------------------------------------------------------------
same(("J1", 1), ("F1", 1), "VIN input to F1")
same(("F1", 2), ("D2", 2), "F1 to D2 anode")
same(("D2", 1), ("R12", 1), "D2 cathode to the VIN shunt R12")
same(("R12", 2), ("U1", "IN+"), "VIN (after the shunt R12) to the buck module IN+")
differ(("R12", 1), ("R12", 2), "R12 shunt has VIN_D on one side, VIN on the other")
# optional INA226 on J5: senses across R12's two lead pads, I2C on the PCA9685's bus
same(("J5", 8), ("R12", 3), "J5 IN+ on R12's sense tab, D2 side")
differ(("R12", 3), ("R12", 1), "IN+ sense is its own net (Kelvin, net tie at the pad)")
same(("J5", 7), ("R12", 4), "J5 IN- on R12's sense tab, VIN side")
differ(("R12", 4), ("R12", 2), "IN- sense is its own net (Kelvin, net tie at the pad)")
same(("J5", 6), ("R12", 4), "J5 VBS reads VIN at the shunt")
same(("J5", 1), ("U5", ESP["3V3"]), "J5 VCC is 3V3"); same(("J5", 2), ("J1", 2), "J5 GND")
same(("J5", 3), gpio(sub["i2c_sda"]), "J5 SDA"); same(("J5", 4), gpio(sub["i2c_scl"]), "J5 SCL")
on(("J5", 5), None, "J5 ALE (alert) not connected")
same(("U1", "IN-"), ("J1", 2), "buck IN- ground"); same(("U1", "OUT-"), ("J1", 2), "buck OUT- ground")
same(("U1", "OUT+"), ("F2", 1), "buck OUT+ to F2")
same(("D1", 1), ("F2", 2), "5 V TVS cathode on +5V"); same(("D1", 2), ("J1", 2), "5 V TVS anode on ground")
same(("D3", 1), ("D2", 1), "VIN TVS cathode on D2 cathode (before the shunt)"); same(("D3", 2), ("J1", 2), "VIN TVS anode on ground")
same(("D4", 2), ("F2", 2), "D4 anode on +5V"); same(("D4", 1), ("U5", ESP["5V"]), "D4 cathode to the ESP32 5V pin")
same(("C9", 1), ("U5", ESP["5V"]), "C9 + at the ESP32 5V pin")
for c in ("C2", "C3"):
    same((c, 1), ("F2", 2), f"{c} + on +5V"); same((c, 2), ("J1", 2), f"{c} - on ground")
same(("F5", 1), ("F2", 2), "F5 from +5V"); same(("F5", 2), ("J26", 4), "F5 to USB-C V")
same(("J26", 1), ("J1", 2), "USB-C G is ground")
for gnd in ("GND",):
    same(("U5", ESP[gnd]), ("J1", 2), "ESP32 GND pin to ground")

# ---- spare headers --------------------------------------------------------------------------------
J24 = ["3V3", "GND", "1", "2", "39", "47", "TX", "RX", "GND", "5V"]
for i, n in enumerate(J24):
    target = ("J1", 2) if n == "GND" else ("U5", ESP[n])
    same(("J24", i + 1), target, f"J24 pin {i+1} ({n})")
for i, n in enumerate(["3V3", "40", "41", "GND"]):
    target = ("J1", 2) if n == "GND" else ("U5", ESP[n])
    same(("J25", i + 1), target, f"J25 RS-485 pin {i+1} ({n})")

# ---- things that must never touch ----------------------------------------------------------------
rails = {"VIN": ("R12", 2), "+5V": ("F2", 2), "3V3": ("U5", ESP["3V3"]), "GND": ("J1", 2), "ESP 5V": ("U5", ESP["5V"])}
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
