#!/usr/bin/env python3
# Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
"""Draws the simplified circuit diagrams in docs/img/ (circuit_*.svg).

Wire colours follow the breadboard build:
  yellow VIN (the 12-24 V input), red 5 V, orange 3.3 V, black ground, purple SDA, grey SCL, white OE,
  blue PWM channel, brown light return, green wall switch, teal pixel data, cyan serial,
  dark blue analog sense (supply dividers and thermistor).
Run:  python3 docs/img/make_circuits.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent
COL = {
    "12V": "#eab308", "5V": "#dc2626", "3V3": "#f97316", "GND": "#1f2328",
    "SDA": "#7c3aed", "SCL": "#6b7280", "OE": "#ffffff", "PWM": "#2563eb",
    "RET": "#92400e", "SW": "#16a34a", "DATA": "#0d9488", "UART": "#0891b2", "SENSE": "#1e3a8a", "TEMP": "#1e3a8a",
}
NAME = {
    "12V": "VIN (12-24 V input)", "5V": "5 V", "3V3": "3.3 V", "GND": "Ground", "SDA": "I²C SDA", "SCL": "I²C SCL",
    "OE": "PCA9685 OE", "PWM": "PWM channel", "RET": "Light return (switched to ground)", "SW": "Wall switch",
    "DATA": "Pixel data", "UART": "Serial (UART)", "SENSE": "Analog sense (supply divider)", "TEMP": "Analog sense (thermistor)",
}
FONT = "font-family='Helvetica, Arial, sans-serif'"


class D:
    def __init__(self, w, h, title, sub=""):
        self.w, self.h, self.el, self.used = w, h + 46, [], []
        self.text(16, 26, title, 17, weight="700")
        if sub:
            self.text(16, 45, sub, 12, fill="#57606a")

    def use(self, c):
        if c not in self.used:
            self.used.append(c)

    def text(self, x, y, s, size=12, anchor="start", weight="400", fill="#1f2328"):
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.el.append(f"<text x='{x}' y='{y}' {FONT} font-size='{size}' font-weight='{weight}' "
                       f"text-anchor='{anchor}' fill='{fill}'>{s}</text>")

    def wire(self, pts, c, label=None, at=0, dx=0, dy=-6):
        self.use(c)
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        if COL[c] == "#ffffff":                           # white wire: thin black outline
            self.el.append(f"<path d='{d}' fill='none' stroke='#1f2328' stroke-width='6' stroke-linejoin='round' stroke-linecap='round'/>")
            self.el.append(f"<path d='{d}' fill='none' stroke='#ffffff' stroke-width='3.6' stroke-linejoin='round' stroke-linecap='round'/>")
        else:
            self.el.append(f"<path d='{d}' fill='none' stroke='{COL[c]}' stroke-width='4' stroke-linejoin='round' stroke-linecap='round'/>")
        if label:
            (x1, y1), (x2, y2) = pts[at], pts[at + 1]
            self.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, label, 11, "middle", "600", "#3d444d")

    def dot(self, x, y, c):
        self.el.append(f"<circle cx='{x}' cy='{y}' r='4.5' fill='{COL[c]}' stroke='#1f2328' stroke-width='1'/>")

    def box(self, x, y, w, h, title, sub="", fill="#f6f8fa"):
        self.el.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='6' fill='{fill}' stroke='#1f2328' stroke-width='1.5'/>")
        self.text(x + w / 2, y + 17, title, 12.5, "middle", "700")
        if sub:
            for i, line in enumerate(sub.split("\n")):
                self.text(x + w / 2, y + 32 + 13 * i, line, 10.5, "middle", fill="#57606a")

    def pin(self, x, y, label, side="l"):
        """A pin name just inside a box edge at (x, y)."""
        self.el.append(f"<circle cx='{x}' cy='{y}' r='3' fill='#1f2328'/>")
        if side == "l":
            self.text(x + 7, y + 4, label, 10.5, "start", "600")
        elif side == "r":
            self.text(x - 7, y + 4, label, 10.5, "end", "600")
        elif side == "t":
            self.text(x, y + 15, label, 10.5, "middle", "600")
        else:
            self.text(x, y - 8, label, 10.5, "middle", "600")

    def part(self, x, y, kind, ref, val, vertical=False, flip=False):
        """Two-terminal part centred on (x, y), 50 px long. Returns its two ends."""
        a, b = ((x, y - 25), (x, y + 25)) if vertical else ((x - 25, y), (x + 25, y))
        g = f"<g transform='translate({x},{y}) rotate({90 if vertical else 0}) rotate({180 if flip else 0})'>"
        s = "stroke='#1f2328' stroke-width='1.6'"
        if kind == "R":
            body = f"<rect x='-16' y='-6' width='32' height='12' fill='#fff' {s}/>"
        elif kind == "F":
            body = f"<rect x='-16' y='-6' width='32' height='12' fill='#fff' {s}/><line x1='-16' y1='0' x2='16' y2='0' {s}/>"
        elif kind in ("Dio", "TVS"):                      # anode on the left, cathode (bar) on the right
            body = f"<polygon points='-10,-9 -10,9 8,0' fill='#fff' {s}/><line x1='8' y1='-9' x2='8' y2='9' {s}/>"
            if kind == "TVS":
                body += f"<line x1='8' y1='-9' x2='12' y2='-12' {s}/><line x1='8' y1='9' x2='4' y2='12' {s}/>"
        elif kind == "C":
            body = f"<line x1='-4' y1='-11' x2='-4' y2='11' {s}/><line x1='4' y1='-11' x2='4' y2='11' {s}/>"
        elif kind == "CP":                                # + on the left plate
            body = (f"<line x1='-4' y1='-11' x2='-4' y2='11' {s}/><path d='M5,-11 Q1,0 5,11' fill='none' {s}/>"
                    f"<text x='-13' y='-6' {FONT} font-size='11' text-anchor='middle'>+</text>")
        elif kind == "NTC":
            body = (f"<rect x='-16' y='-6' width='32' height='12' fill='#fff' {s}/>"
                    f"<line x1='-18' y1='10' x2='18' y2='-10' {s}/>")
        lead = f"<line x1='-25' y1='0' x2='{-16 if kind in ('R', 'F', 'NTC') else -10 if kind in ('Dio', 'TVS') else -4}' y2='0' {s}/>" \
               f"<line x1='{16 if kind in ('R', 'F', 'NTC') else 8 if kind in ('Dio', 'TVS') else 4}' y1='0' x2='25' y2='0' {s}/>"
        self.el.append(g + lead + body + "</g>")
        if vertical:
            self.text(x + 18, y - 2, ref, 11, "start", "700")
            self.text(x + 18, y + 11, val, 10.5, "start", fill="#57606a")
        else:
            self.text(x, y - 15, ref, 11, "middle", "700")
            self.text(x, y + 24, val, 10.5, "middle", fill="#57606a")
        return (b, a) if flip else (a, b)

    def gnd(self, x, y):
        self.use("GND")
        self.el.append(f"<g stroke='#1f2328' stroke-width='2'><line x1='{x}' y1='{y}' x2='{x}' y2='{y + 8}'/>"
                       f"<line x1='{x - 10}' y1='{y + 8}' x2='{x + 10}' y2='{y + 8}'/>"
                       f"<line x1='{x - 6}' y1='{y + 12}' x2='{x + 6}' y2='{y + 12}'/>"
                       f"<line x1='{x - 2}' y1='{y + 16}' x2='{x + 2}' y2='{y + 16}'/></g>")

    def note(self, x, y, lines, size=11):
        for i, line in enumerate(lines):
            self.text(x, y + i * (size + 4), line, size, fill="#3d444d")

    def save(self, name):
        y = self.h - 22
        x = 16
        self.el.append(f"<line x1='12' y1='{y - 18}' x2='{self.w - 12}' y2='{y - 18}' stroke='#d0d7de'/>")
        for c in self.used:
            if COL[c] == "#ffffff":
                self.el.append(f"<rect x='{x}' y='{y - 7}' width='22' height='6' fill='#fff' stroke='#1f2328' stroke-width='1.2'/>")
            else:
                self.el.append(f"<rect x='{x}' y='{y - 7}' width='22' height='6' fill='{COL[c]}'/>")
            self.text(x + 28, y, NAME[c], 11, fill="#3d444d")
            x += 40 + 6.2 * len(NAME[c])
        svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {self.w} {self.h}' width='{self.w}' height='{self.h}'>"
               f"<rect width='100%' height='100%' fill='#ffffff'/>" + "".join(self.el) + "</svg>\n")
        (OUT / name).write_text(svg, encoding="utf-8")
        print("wrote", name)


# ---- 1. 12 V input --------------------------------------------------------------------------------
d = D(820, 360, "VIN input: J1, F1, D2, D3 and the VIN meter", "One 12-24 V DC supply feeds the whole board. Lights on the VIN setting run directly from it.")
d.box(20, 90, 120, 105, "J1", "12-24 V DC in")
d.pin(140, 140, "1 +VIN", "r"); d.pin(140, 175, "2 GND", "r")
f1 = d.part(220, 140, "F", "F1", "4 A polyfuse")
d.wire([(140, 140), f1[0]], "12V")
d1 = d.part(340, 140, "Dio", "D2", "SB540")
d.wire([f1[1], d1[0]], "12V")
d.wire([d1[1], (660, 140)], "12V", "VIN bus", 0, 60)
d.text(668, 136, "to U1 (5 V buck),", 11); d.text(668, 150, "JP1, JP2, JP5", 11)
d.dot(450, 140, "12V")
t = d.part(450, 190, "TVS", "D3", "P6KE30A", vertical=True, flip=True)
d.wire([(450, 140), t[1]], "12V"); d.wire([t[0], (450, 225)], "GND"); d.gnd(450, 225)
d.wire([(140, 175), (170, 175), (170, 225)], "GND"); d.gnd(170, 225)
# VIN meter: R3 100k / R4 10k to GPIO7
d.dot(580, 140, "12V")
r21 = d.part(580, 195, "R", "R3", "100 kΩ", vertical=True)
d.wire([(580, 140), r21[0]], "12V"); d.wire([r21[1], (580, 255)], "SENSE"); d.dot(580, 255, "SENSE")
r22 = d.part(580, 305, "R", "R4", "10 kΩ", vertical=True)
d.wire([(580, 255), r22[0]], "SENSE"); d.wire([r22[1], (580, 350)], "GND"); d.gnd(580, 350)
d.wire([(580, 255), (720, 255)], "SENSE", "to GPIO7", 0)
d.note(20, 275, ["F1 trips on a short anywhere on the board.", "D2 blocks a supply connected backwards.",
                 "D3 (25.6 V stand-off) clamps spikes when the", "supply is plugged in or switched off.",
                 "R3 / R4 divide VIN by 11 for the ESP32:", "12 V reads 1.1 V, 24 V reads 2.2 V."])
d.save("circuit_12v_input.svg")

# ---- 2. 5 V supply --------------------------------------------------------------------------------
d = D(840, 385, "5 V supply: U1 buck module, F2, D1, C2, C3 and the 5 V meter", "An LM2596 module makes 5 V from the VIN bus. Set it to 5.0 V before fitting.")
d.wire([(20, 140), (120, 140)], "12V", "VIN", 0)
d.box(120, 80, 150, 125, "U1 LM2596", "buck module, 5.0 V")
d.pin(120, 140, "IN+", "l"); d.pin(120, 180, "IN-", "l"); d.pin(270, 140, "OUT+", "r"); d.pin(270, 180, "OUT-", "r")
d.wire([(120, 180), (90, 180), (90, 225)], "GND"); d.gnd(90, 225)
d.wire([(270, 180), (300, 180), (300, 225)], "GND"); d.gnd(300, 225)
f2 = d.part(360, 140, "F", "F2", "2 A polyfuse")
d.wire([(270, 140), f2[0]], "5V")
d.wire([f2[1], (800, 140)], "5V", "+5V bus", 0, 150)
for x, ref, val, kind in [(450, "D1", "SA5.0A", "TVS"), (540, "C2", "1000 µF", "CP"), (630, "C3", "1000 µF", "CP")]:
    d.dot(x, 140, "5V")
    p = d.part(x, 190, kind, ref, val, vertical=True, flip=(kind == "TVS"))
    d.wire([(x, 140), p[1] if kind == "TVS" else p[0]], "5V")
    d.wire([p[0] if kind == "TVS" else p[1], (x, 228)], "GND"); d.gnd(x, 228)
# 5 V meter: R8 22k / R9 10k to GPIO9
d.dot(720, 140, "5V")
r23 = d.part(720, 195, "R", "R8", "22 kΩ", vertical=True)
d.wire([(720, 140), r23[0]], "5V"); d.wire([r23[1], (720, 275)], "SENSE"); d.dot(720, 275, "SENSE")
r24 = d.part(720, 320, "R", "R9", "10 kΩ", vertical=True)
d.wire([(720, 275), r24[0]], "SENSE"); d.wire([r24[1], (720, 365)], "GND"); d.gnd(720, 365)
d.wire([(720, 275), (590, 275)], "SENSE", "to GPIO9", 0)
d.note(20, 300, ["+5V feeds the ESP32 (D4), the 74AHCT125, JP1, JP2, JP5, JP6 and USB-C out (J26).",
                 "If U1 is ever set too high, D1 conducts above about 6 V and F2 trips, so the 5 V parts are protected.",
                 "R8 / R9 divide +5V by 3.2: 5.0 V reads 1.56 V. The firmware flags it below 4.6 V or above 5.4 V."])
d.save("circuit_5v_supply.svg")

# ---- 3. ESP32 power and 3.3 V -----------------------------------------------------------------------
d = D(840, 280, "ESP32 power and the 3.3 V rail: D4, C9", "The ESP32 runs from the 5 V bus or from its own USB-C socket, whichever is higher.")
d.wire([(20, 130), (110, 130)], "5V", "+5V bus", 0)
d2 = d.part(160, 130, "Dio", "D4", "1N5819 Schottky")
d.wire([(110, 130), d2[0]], "5V")
d.wire([d2[1], (380, 130)], "5V", "ESP 5V", 0, 30)
d.dot(270, 130, "5V")
c3 = d.part(270, 180, "CP", "C9", "470 µF", vertical=True)
d.wire([(270, 130), c3[0]], "5V"); d.wire([c3[1], (270, 218)], "GND"); d.gnd(270, 218)
d.box(380, 80, 170, 140, "U5 ESP32-S3", "Freenove WROOM N8R8")
d.pin(380, 130, "5V", "l"); d.pin(380, 195, "GND", "l"); d.pin(550, 130, "3V3 out", "r")
d.text(465, 175, "USB-C for flashing", 10.5, "middle", fill="#57606a")
d.wire([(380, 195), (345, 195), (345, 225)], "GND"); d.gnd(345, 225)
d.wire([(550, 130), (820, 130)], "3V3", "3.3 V rail", 0, 70)
d.note(565, 160, ["The ESP32's own regulator makes 3.3 V for", "the PCA9685 (J16 VCC), OLED (J23),", "thermistor divider (R27), OE pull-up (R18)",
                  "and the 3V3 pins of J24 and J25.", "Nothing above 3.3 V may reach these."])
d.note(20, 268, ["D4 stops the board's 5 V flowing back into a computer plugged into the ESP32's USB-C.",
                 "On USB alone, the ESP32, PCA9685 and OLED run; the lights need the 12 V supply."])
d.save("circuit_esp32_power.svg")

# ---- 4. One zone (room) -----------------------------------------------------------------------------
d = D(900, 515, "One zone: light and wall switch (room 1 shown; all eight are the same)",
      "Room connector J2: 1 LIGHT+, 2 LIGHT−, 3 GND, 4 SW. The other rooms are listed in docs/circuits.md.")
d.box(20, 80, 150, 100, "U3 PCA9685", "16-channel PWM")
d.pin(170, 150, "CH 0", "r")
d.box(260, 80, 120, 100, "J13", "ribbon CH 0-3")
d.pin(260, 150, "pin 4", "l")
d.wire([(170, 150), (260, 150)], "PWM", "ribbon", 0)
d.box(470, 80, 150, 150, "U2 TBD62003APG", "zones 1-4, RGB 1")
d.pin(470, 150, "1 IN1", "l"); d.pin(620, 150, "16 OUT1", "r"); d.pin(470, 205, "8 GND", "l"); d.pin(620, 205, "9 COM", "r")
d.wire([(380, 150), (470, 150)], "PWM", "PWM", 0)
d.wire([(470, 205), (440, 205), (440, 235)], "GND"); d.gnd(440, 235)
d.box(730, 80, 150, 300, "J2  ROOM 1", "JST-XH 4-pin")
d.pin(730, 130, "2 LIGHT−", "l"); d.pin(730, 175, "1 LIGHT+", "l"); d.pin(730, 290, "4 SW", "l"); d.pin(730, 345, "3 GND", "l")
d.wire([(620, 150), (680, 150), (680, 130), (730, 130)], "RET")
d.wire([(620, 205), (660, 205), (660, 175), (730, 175)], "12V")
d.dot(660, 205, "12V")
fz = d.part(570, 285, "F", "F3", "2 A polyfuse")
d.wire([fz[1], (660, 285), (660, 205)], "12V")
d.box(400, 255, 90, 60, "JP1", "VIN / 5V")
d.wire([(490, 285), fz[0]], "12V")
d.wire([(350, 270), (400, 270)], "12V", "VIN", 0); d.wire([(350, 300), (400, 300)], "5V", "+5V", 0, 0, 16)
r = d.part(570, 350, "R", "R1", "4.7 kΩ")
d.wire([(730, 290), (700, 290), (700, 350), r[1]], "SW")
d.wire([r[0], (330, 350)], "SW", "to ESP32 GPIO11 (switch 1)", 0, -40)
d.wire([(730, 345), (712, 345), (712, 385)], "GND"); d.gnd(712, 385)
d.note(20, 215, ["The firmware sets PCA channel 0's duty", "cycle (0-100 %, 1 kHz). The driver", "switches LIGHT− to ground with it,",
                 "so the light dims smoothly.", "COM (pin 9) protects the driver from", "the light's switch-off spikes."], 10.5)
d.note(20, 398, ["Wall switch: the tactile button joins SW and GND. The ESP32's internal pull-up holds the pin high and a press",
                 "pulls it low. R1 limits the current if VIN ever reaches the switch wire."], 10.5)
# bank supply sense, once per bank
d.wire([(230, 450), (405, 450)], "12V", "LIGHT1+ (after F3)", 0)
r6 = d.part(430, 450, "R", "R14", "100 kΩ")
d.wire([r6[1], (560, 450)], "SENSE"); d.dot(500, 450, "SENSE")
r7 = d.part(585, 450, "R", "R15", "10 kΩ")
d.wire([r7[1], (640, 450), (640, 470)], "GND"); d.gnd(640, 470)
d.wire([(500, 450), (500, 492), (330, 492)], "SENSE", "to ESP32 GPIO4 (bank 1 sense)", 1, 0, 14)
d.note(680, 440, ["Bank sense, one per bank (bank 2:", "R16, R17 on GPIO5): reads VIN, 5 V,", "or 0 V for a missing JP1 / tripped F3."], 10.5)
d.save("circuit_zone.svg")

# ---- 5. RGB strip --------------------------------------------------------------------------------
d = D(1080, 470, "RGB strip (RGB 1 shown; RGB 2 is the same on U4, PCA channels 11-13, JP2, F4 and J17)",
      "J7: 1 LIGHT+, 2 R−, 3 G−, 4 B−. Common-anode strips only (pads marked 12V, R, G, B).")
d.box(20, 80, 150, 190, "U3 PCA9685", "ribbon J9 (CH 8-11)")
d.box(400, 80, 170, 230, "U2 TBD62003APG", "outputs 5-7")
d.box(690, 80, 110, 230, "J7  RGB 1", "JST-XH 4-pin")
d.box(900, 80, 160, 230, "RGB LED strip", "common anode")
for i, (ch, out, pin, lab, led) in enumerate([(8, "12 OUT5", "2 R−", "red", "R"), (9, "11 OUT6", "3 G−", "green", "G"), (10, "10 OUT7", "4 B−", "blue", "B")]):
    y = 135 + 40 * i
    d.pin(170, y, f"CH {ch}", "r")
    d.wire([(170, y), (400, y)], "PWM", lab, 0)
    d.pin(400, y, f"{5 + i} IN{5 + i}", "l"); d.pin(570, y, out, "r")
    d.wire([(570, y), (690, y)], "RET")
    d.pin(690, y, pin, "l"); d.pin(800, y, pin.split()[1], "r")
    d.wire([(800, y), (900, y)], "RET")
    d.pin(900, y, led, "l")
d.pin(400, 270, "8 GND", "l"); d.wire([(400, 270), (370, 270), (370, 300)], "GND"); d.gnd(370, 300)
d.pin(570, 270, "9 COM", "r")
d.pin(690, 270, "1 LIGHT+", "l"); d.pin(800, 270, "LIGHT+", "r")
d.pin(900, 270, "12V", "l")
d.wire([(570, 270), (690, 270)], "12V"); d.dot(640, 270, "12V")
d.wire([(800, 270), (900, 270)], "12V", "cable", 0, -6)
d.text(980, 205, "R, G and B LEDs", 11, "middle"); d.text(980, 221, "share the 12V pad", 11, "middle")
d.box(380, 335, 90, 50, "JP1", "VIN / 5V")
d.wire([(330, 350), (380, 350)], "12V", "VIN", 0); d.wire([(330, 372), (380, 372)], "5V", "+5V", 0, 0, 16)
fz = d.part(560, 360, "F", "F3", "2 A polyfuse")
d.wire([(470, 360), fz[0]], "12V")
d.wire([fz[1], (640, 360), (640, 270)], "12V", "LIGHT1+", 0, 0, 16)
d.note(20, 418, ["Each colour is one driver channel switching that colour's return to ground, so the strip's 12V pad stays on LIGHT1+ and the",
                 "firmware's colour picker sets the three PWM channels. LIGHT1+ follows JP1 (VIN or 5 V) and shares F3 (2 A) with rooms 1-4.",
                 "Keep each colour under 0.5 A (6 W at 12 V, 12 W at 24 V), or about 250 mA with a ULN2003A."], 11)
d.save("circuit_rgb_strip.svg")

# ---- 6. PCA9685 control -----------------------------------------------------------------------------
d = D(820, 375, "PCA9685 control: J16 ribbon, R18", "Five wires from J16 to the module's control header. The module's V+ terminal stays empty.")
d.box(20, 80, 170, 210, "U5 ESP32-S3")
d.box(600, 80, 200, 210, "U3 PCA9685", "control header via J16")
rows = [("3V3", "3V3", "VCC", 125), ("SDA", "GPIO1", "SDA", 165), ("SCL", "GPIO2", "SCL", 205), ("OE", "GPIO42", "OE", 245)]
for c, a, b, y in rows:
    d.pin(190, y, a, "r"); d.pin(600, y, b, "l")
    d.wire([(190, y), (600, y)], c)
d.pin(600, 275, "GND", "l"); d.wire([(600, 275), (565, 275), (565, 300)], "GND"); d.gnd(565, 300)
d.dot(420, 245, "OE")
r1 = d.part(420, 290, "R", "R18", "10 kΩ", vertical=True)
d.wire([(420, 245), r1[0]], "OE"); d.wire([r1[1], (420, 330), (470, 330)], "3V3"); d.text(476, 334, "3V3", 11, "start", "600")
d.note(20, 360, ["OE is active low. R18 holds it high, so every light stays off until the firmware starts and pulls GPIO42 low."], 10.5)
d.save("circuit_pca9685.svg")

# ---- 7. Pixels -------------------------------------------------------------------------------------
d = D(860, 470, "Pixel strip 1: U6 74AHCT125, R23, JP5, C6, J18, R28, R29",
      "Strip 2 is the same: GPIO21, U6 buffer 2 (pins 5, 6, OE pin 4), R24, JP6, C8, J20, R30, R31 on GPIO6.")
d.box(20, 80, 130, 90, "U5 ESP32-S3")
d.pin(150, 140, "GPIO38", "r")
d.box(280, 80, 150, 100, "U6 74AHCT125", "buffer 1, VCC 5 V")
d.pin(280, 140, "2 1A", "l"); d.pin(430, 140, "3 1Y", "r")
d.wire([(150, 140), (280, 140)], "DATA", "3.3 V data", 0)
r3 = d.part(500, 140, "R", "R23", "330 Ω")
d.wire([(430, 140), r3[0]], "DATA"); d.wire([r3[1], (700, 140)], "DATA", "5 V data", 0)
d.box(700, 80, 140, 220, "J18  PIXELS 1", "JST-XH 3-pin")
d.pin(700, 140, "2 DIN", "l"); d.pin(700, 215, "1 PIX+", "l"); d.pin(700, 270, "3 GND", "l")
d.box(380, 195, 90, 60, "JP5", "VIN / 5V")
d.wire([(330, 210), (380, 210)], "12V", "VIN", 0); d.wire([(330, 240), (380, 240)], "5V", "+5V", 0, 0, 16)
d.wire([(470, 215), (700, 215)], "12V", "PIX+", 0, 60)
d.dot(600, 215, "12V"); d.dot(520, 215, "12V")
r4 = d.part(520, 290, "R", "R28", "100 kΩ", vertical=True)
d.wire([(520, 215), r4[0]], "12V"); d.wire([r4[1], (520, 345)], "SENSE"); d.dot(520, 345, "SENSE")
r5 = d.part(520, 395, "R", "R29", "10 kΩ", vertical=True)
d.wire([(520, 345), r5[0]], "SENSE"); d.wire([r5[1], (520, 440)], "GND"); d.gnd(520, 440)
d.wire([(520, 345), (290, 345)], "SENSE", "to ESP32 GPIO8 (pixel sense)", 0)
c4 = d.part(600, 260, "CP", "C6", "330 µF 35 V", vertical=True)
d.wire([(600, 215), c4[0]], "12V"); d.wire([c4[1], (600, 295)], "GND"); d.gnd(600, 295)
d.wire([(700, 270), (685, 270), (685, 300)], "GND"); d.gnd(685, 300)
d.note(20, 200, ["Buffer 2 drives strip 2. Unused buffers 3, 4:", "OE pins 10, 13 to 5 V (off), inputs 9, 12 to GND.", "",
                 "5V setting: WS2812B / SK6812.", "VIN setting: a strip made for the input", "voltage (WS2815 on 12 V, 24 V strips on 24 V).", "Set JP5 / JP6 before connecting a strip."], 10.5)
d.note(20, 395, ["R28 and R29 let the ESP32 measure PIX+: 0.45 V on GPIO8", "means 5 V, 1.1 V 12 V, 2.2 V 24 V, 0 V means JP5", "is missing. The firmware limits 5 V strips to the", "LM2596's budget and warns if JP5 doesn't match."], 10.5)
d.save("circuit_pixels.svg")

# ---- 8. OLED and thermistor -----------------------------------------------------------------------
d = D(860, 320, "Thermostat display and temperature: J23, J22, R27",
      "The OLED shares the I²C bus with the PCA9685. The thermistor forms a divider read on GPIO10.")
d.box(20, 80, 150, 210, "U5 ESP32-S3")
d.box(380, 80, 160, 170, "J23  OLED", "SSD1306, 128 x 32")
for c, a, b, y in [("3V3", "3V3", "2 VCC", 130), ("SDA", "GPIO1", "4 SDA", 165), ("SCL", "GPIO2", "3 SCL", 200)]:
    d.pin(170, y, a, "r"); d.pin(380, y, b, "l"); d.wire([(170, y), (380, y)], c)
d.pin(380, 235, "1 GND", "l"); d.wire([(380, 235), (350, 235), (350, 250)], "GND"); d.gnd(350, 250)
d.pin(170, 270, "GPIO10", "r")
d.wire([(170, 270), (640, 270)], "TEMP", "TEMP", 0, -170)
d.dot(640, 270, "TEMP")
r2 = d.part(640, 200, "R", "R27", "100 kΩ", vertical=True)
d.wire([r2[1], (640, 270)], "TEMP"); d.wire([r2[0], (640, 130), (600, 130)], "3V3"); d.text(596, 134, "3V3", 11, "end", "600")
d.box(700, 225, 140, 95, "J22  TEMP", "100 k NTC, B 3950")
d.pin(700, 270, "1", "l"); d.pin(700, 300, "2", "l")
d.wire([(640, 270), (700, 270)], "TEMP")
d.wire([(700, 300), (675, 300), (675, 318)], "GND"); d.gnd(675, 318)
d.save("circuit_thermostat.svg")

# ---- 9. USB-C out, RS-485, spare GPIO ------------------------------------------------------------
d = D(860, 320, "Expansion: J26 USB-C power out, J25 RS-485, J24 spare GPIO",
      "J26 powers the touch remote. J25 takes a 3.3 V auto-direction TTL-to-RS-485 module.")
d.wire([(20, 130), (120, 130)], "5V", "+5V bus", 0)
f3 = d.part(170, 130, "F", "F5", "1 A polyfuse")
d.wire([(120, 130), f3[0]], "5V"); d.wire([f3[1], (300, 130)], "5V")
d.box(300, 80, 160, 120, "J26  USB-C", "XN005, 5 V out only")
d.pin(300, 130, "4 V", "l"); d.pin(300, 175, "1 G", "l")
d.wire([(300, 175), (270, 175), (270, 205)], "GND"); d.gnd(270, 205)
d.text(380, 222, "D+, D− (pins 2, 3) not connected", 10.5, "middle", fill="#57606a")
d.box(520, 80, 130, 170, "U5 ESP32-S3")
d.box(720, 80, 120, 170, "J25  RS-485", "to the module")
for c, a, b, y in [("3V3", "3V3", "1 3V3", 125), ("UART", "GPIO40 TX", "2 TX", 160), ("UART", "GPIO41 RX", "3 RX", 195)]:
    d.pin(650, y, a, "r"); d.pin(720, y, b, "l"); d.wire([(650, y), (720, y)], c)
d.pin(720, 230, "4 GND", "l"); d.wire([(720, 230), (700, 230), (700, 255)], "GND"); d.gnd(700, 255)
d.note(20, 285, ["J24 (10 pins, 3.3 V logic): 3V3, GND, SDA 1, SCL 2, 39, 47, "
                 "TX 43, RX 44, GND, 5V. TX 43 / RX 44 share the USB serial port used for flashing. Boot pins (0, 3, 45, 46),",
                 "USB (19, 20), PSRAM (35-37) and the on-board LED (48) are left off."], 11)
d.save("circuit_expansion.svg")
