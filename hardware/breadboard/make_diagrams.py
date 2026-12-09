#!/usr/bin/env python3
# Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
"""Draws the breadboard wiring diagrams in hardware/breadboard/img/.

Wire colours match docs/img/make_circuits.py and the breadboard build:
  yellow 12 V, red 5 V, orange 3.3 V, black ground, purple SDA, grey SCL, white OE and thermistor,
  blue PWM channel, brown light return, teal pixel data, dark blue supply sense (analog).
Run:  python3 hardware/breadboard/make_diagrams.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent / "img"
OUT.mkdir(exist_ok=True)

V12, V5, V33, GND = "#eab308", "#dc2626", "#f97316", "#1f2328"
SDA, SCL, OE, PWM, RET, DATA, SENSE = "#7c3aed", "#6b7280", "#ffffff", "#2563eb", "#92400e", "#0d9488", "#1e3a8a"
DATA2 = "#f57c00"   # strip 2 data, so the two strips are easy to tell apart


class Svg:
    def __init__(self, w, h, title, sub=""):
        self.w, self.h, self.el = w, h, []
        self.t(40, 46, title, 24, bold=True)
        if sub:
            self.t(40, 74, sub, 15, "#444")

    def t(self, x, y, s, size=14, fill="#222", anchor="start", bold=False):
        s = str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        w = " font-weight='bold'" if bold else ""
        self.el.append(f"<text x='{x}' y='{y}' font-size='{size}' fill='{fill}' text-anchor='{anchor}'{w}>{s}</text>")

    def line(self, pts, col, w=4):
        p = " ".join(f"{x},{y}" for x, y in pts)
        if col == OE:   # white wire: dark outline so it shows on white
            self.el.append(f"<polyline points='{p}' fill='none' stroke='{GND}' stroke-width='{w + 3}' stroke-linejoin='round'/>")
        self.el.append(f"<polyline points='{p}' fill='none' stroke='{col}' stroke-width='{w}' stroke-linejoin='round'/>")

    def tag(self, x, y, s, bg, fg="#fff", w=None):
        w = w or (len(s) * 9 + 18)
        self.el.append(f"<rect x='{x - w / 2}' y='{y - 13}' width='{w}' height='26' rx='4' fill='{bg}'/>")
        self.t(x, y + 5, s, 14, fg, "middle", True)

    def dot(self, x, y, c):
        self.el.append(f"<circle cx='{x}' cy='{y}' r='6' fill='{c}' stroke='{GND}' stroke-width='1'/>")

    def res(self, x, y, label, col=SENSE, vertical=True, h=44):
        if vertical:
            self.el.append(f"<rect x='{x - 12}' y='{y}' width='24' height='{h}' rx='3' fill='#fff' stroke='{col}' stroke-width='3'/>")
            self.t(x + 20, y + h / 2 + 5, label, 13, "#333")
        else:
            self.el.append(f"<rect x='{x}' y='{y - 11}' width='{h}' height='22' rx='3' fill='#fff' stroke='{col}' stroke-width='3'/>")
            self.t(x + h / 2, y - 18, label, 13, "#333", "middle")

    def box(self, x, y, w, h, title, lines=(), fill="#f6f8fa", tcol="#222"):
        self.el.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='10' fill='{fill}' stroke='{GND}' stroke-width='2'/>")
        self.t(x + 14, y + 24, title, 16, tcol, bold=True)
        for i, s in enumerate(lines):
            self.t(x + 14, y + 46 + 19 * i, s, 13.5, "#444")

    def note(self, x, y, lines, size=13.5, fill="#444"):
        for i, s in enumerate(lines):
            self.t(x, y + i * (size + 5), s, size, fill)

    def save(self, name):
        svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{self.w}' height='{self.h}' viewBox='0 0 {self.w} {self.h}' "
               f"font-family='Helvetica, Arial, sans-serif'><rect width='{self.w}' height='{self.h}' fill='#fff'/>"
               + "\n".join(self.el) + "</svg>\n")
        (OUT / name).write_text(svg, encoding="utf-8")
        print("wrote", (OUT / name).name)


# ---- 1. Power --------------------------------------------------------------------------------------
d = Svg(1080, 660, "Breadboard power", "One 12 V supply feeds both breadboards. A 12 V → 5 V converter makes the 5 V; the ESP32 board makes 3.3 V.")
d.box(20, 110, 160, 74, "12 V supply", ["5 A, + and −"])
d.line([(180, 140), (240, 140)], V12, 5); d.dot(240, 140, V12)
d.line([(240, 140), (320, 140)], V12, 5)
d.box(320, 104, 330, 92, "Main breadboard: 12 V rail", ["Room lights +, RGB strips +", "ULN2003A COM (pin 9), bank dividers"])
d.line([(240, 140), (240, 260), (320, 260)], V12, 5)
d.box(320, 224, 330, 74, "Pixel breadboard: 12 V row", ["12 V pixel strips, strip 2 divider"])
d.line([(240, 260), (240, 384), (320, 384)], V12, 5)
d.box(320, 344, 200, 80, "12 V → 5 V converter", ["IN from 12 V, OUT 5 V", "5 A"])
d.line([(520, 384), (600, 384)], V5, 5); d.dot(600, 384, V5)
d.line([(600, 384), (680, 384)], V5, 5)
d.box(680, 340, 380, 92, "Main breadboard: 5 V rail", ["→ Schottky diode → ESP32 5V pin", "1000 µF across 5V and GND at the ESP32"])
d.line([(600, 384), (600, 500), (680, 500)], V5, 5)
d.box(680, 460, 380, 92, "Pixel breadboard: 5 V row", ["74AHCT125 pin 14, 5 V pixel strips", "Strip 1 divider"])
d.box(680, 104, 380, 196, "ESP32-S3 3V3 pin → 3.3 V", ["PCA9685 VCC", "OLED VCC", "Thermistor divider (100 kΩ)", "PCA9685 OE pull-up (10 kΩ)", "", "Never put 5 V or 12 V on 3.3 V parts."], fill="#fff7ed", tcol="#c2410c")
d.note(20, 470, ["One common ground:", "the supply −, the converter's IN− and", "OUT−, the ESP32, both breadboards.", "",
                 "Join the two breadboards' ground", "rails with a short, thick wire, near", "the ESP32, so the lights' return", "current doesn't shift the sense", "readings."])
d.save("bb_power.svg")

# ---- 2. Lights: PCA9685 -> 2 x ULN2003A -----------------------------------------------------------
d = Svg(1440, 1130, "Lights: PCA9685 → 2 × ULN2003A → rooms and RGB strips",
        "Channel numbers match the firmware. Each light: + to 12 V, − to a ULN2003A output, which switches it to ground.")
esp = [("GPIO42", 190, OE), ("GND", 230, GND), ("GPIO2", 270, SCL), ("GPIO1", 310, SDA), ("3V3", 350, V33)]
d.el.append(f"<rect x='40' y='120' width='170' height='300' rx='10' fill='#f6f8fa' stroke='{GND}' stroke-width='2'/>")
d.t(125, 146, "ESP32-S3", 17, anchor="middle", bold=True)
for n, y, c in esp:
    d.t(198, y + 5, n, 14, anchor="end", bold=True)
PX0, PX1 = 360, 590
d.el.append(f"<rect x='{PX0}' y='120' width='{PX1 - PX0}' height='930' rx='10' fill='#e8f5e9' stroke='{GND}' stroke-width='2'/>")
d.t((PX0 + PX1) / 2, 146, "PCA9685 module", 17, anchor="middle", bold=True)
d.t((PX0 + PX1) / 2, 166, "I²C address 0x40", 13, "#555", "middle")
for (n, y, c) in [("OE", 190, OE), ("GND", 230, GND), ("SCL", 270, SCL), ("SDA", 310, SDA), ("VCC", 350, V33)]:
    d.t(PX0 + 12, y + 5, n, 14, bold=True)
    d.line([(210, y), (PX0, y)], c, 4)
d.t(PX0 + 12, 395, "V+", 14, bold=True); d.t(PX0 + 40, 395, "empty", 13, "#999")
d.line([(285, 190), (285, 172)], V33, 3); d.dot(285, 190, GND)
d.res(285, 128, "10 kΩ", V33)
d.line([(285, 128), (285, 118)], V33, 3); d.tag(285, 106, "3V3", V33, w=48)
d.note(40, 446, ["OE is active low: the 10 kΩ pull-up keeps", "every light off until the firmware runs."], 13, "#555")
d.note(40, 492, ["VCC is 3.3 V, never 5 V or 12 V.", "Leave V+ empty."], 13, "#c62828")
d.note(40, 548, ["Each PCA channel has 3 pins", "(PWM, V+, GND): use only PWM."], 13, "#555")
UX0, UX1, SP = 700, 860, 44


def chip(y1, name, chans, rooms, bank, sense_gpio):
    ytop = y1 - 34
    d.el.append(f"<rect x='{UX0}' y='{ytop}' width='{UX1 - UX0}' height='{SP * 7 + 68}' rx='6' fill='#222'/>")
    d.el.append(f"<path d='M{(UX0 + UX1) / 2 - 18},{ytop} a18,18 0 0 0 36,0 z' fill='#fff'/>")
    d.t((UX0 + UX1) / 2, ytop - 10, f"{name} · ULN2003A", 15, "#222", "middle", True)
    for i in range(8):
        y, pl, pr = y1 + i * SP, i + 1, 16 - i
        d.el.append(f"<rect x='{UX0 - 14}' y='{y - 5}' width='14' height='10' fill='#bbb'/><rect x='{UX1}' y='{y - 5}' width='14' height='10' fill='#bbb'/>")
        d.t(UX0 + 8, y + 5, pl, 13, "#ffd54a", bold=True)
        d.t(UX1 - 8, y + 5, pr, 13, "#ffd54a", "end", True)
        d.t(UX0 + 30, y + 5, f"IN{pl}" if pl < 8 else "GND", 12, "#ccc")
        d.t(UX1 - 30, y + 5, f"OUT{pl}" if pl < 8 else "COM", 12, "#ccc", "end")
    for i, ch in enumerate(chans):
        y = y1 + i * SP
        d.t(PX1 - 12, y + 5, f"CH {ch}", 14, anchor="end", bold=True)
        d.line([(PX1, y), (UX0 - 14, y)], PWM)
    yg = y1 + 7 * SP
    d.line([(UX0 - 14, yg), (650, yg), (650, yg + 30)], GND); d.tag(650, yg + 42, "GND", GND, w=50)
    BUS, yb0 = 1150, y1 - 50
    d.line([(BUS, yb0), (BUS, yg)], V12, 5)
    d.tag(BUS, yb0 - 14, f"12 V · bank {bank}", V12, "#111", w=130)
    d.line([(UX1 + 14, yg), (BUS, yg)], V12); d.dot(BUS, yg, V12)
    d.t(UX1 + 30, yg - 8, "COM to the same 12 V (clamps switch-off spikes)", 12, "#555")
    LX0, LX1 = 930, 1090
    for i, room in enumerate(rooms):
        y = y1 + i * SP
        d.line([(UX1 + 14, y), (LX0, y)], RET)
        d.el.append(f"<rect x='{LX0}' y='{y - 14}' width='{LX1 - LX0}' height='28' rx='14' fill='#fff8e1' stroke='#b8860b' stroke-width='2'/>")
        d.t(LX0 + 10, y + 5, "−", 16, bold=True); d.t(LX1 - 10, y + 5, "+", 16, anchor="end", bold=True)
        d.t((LX0 + LX1) / 2, y + 5, room, 14, anchor="middle")
        d.line([(LX1, y), (BUS, y)], V12); d.dot(BUS, y, V12)
    yr = y1 + 4 * SP
    for k in range(3):
        d.line([(UX1 + 14, yr + k * SP), (LX0, yr + k * SP)], RET)
    d.el.append(f"<rect x='{LX0}' y='{yr - 16}' width='{LX1 - LX0}' height='{2 * SP + 32}' rx='6' fill='#fff' stroke='#555' stroke-width='2'/>")
    for k, cn in enumerate(["R−", "G−", "B−"]):
        d.t(LX0 + 8, yr + k * SP + 5, cn, 13, bold=True)
    d.t((LX0 + LX1) / 2 + 14, yr + SP - 8, f"RGB {bank} strip", 14, anchor="middle", bold=True)
    d.t((LX0 + LX1) / 2 + 14, yr + SP + 10, "common anode", 12, "#555", "middle")
    d.t(LX1 - 8, yr + SP + 30, "+12V", 13, anchor="end", bold=True)
    d.line([(LX1, yr + SP + 26), (BUS, yr + SP + 26)], V12); d.dot(BUS, yr + SP + 26, V12)
    ys = y1 + 10
    d.line([(BUS, ys), (1230, ys), (1230, ys + 20)], V12); d.dot(BUS, ys, V12)
    d.res(1230, ys + 20, "100 kΩ")
    d.line([(1230, ys + 64), (1230, ys + 110)], SENSE)
    d.line([(1230, ys + 87), (1290, ys + 87)], SENSE); d.tag(1340, ys + 87, sense_gpio, SENSE, w=86)
    d.res(1230, ys + 110, "10 kΩ")
    d.line([(1230, ys + 154), (1230, ys + 176)], GND); d.tag(1230, ys + 188, "GND", GND, w=50)
    d.t(1210, ys + 222, f"Bank {bank} sense", 13, "#555")


chip(240, "U1", [0, 1, 2, 3, 8, 9, 10], ["Room 1", "Room 2", "Room 3", "Room 4"], 1, "GPIO4")
chip(700, "U2", [4, 5, 6, 7, 11, 12, 13], ["Room 5", "Room 6", "Room 7", "Room 8"], 2, "GPIO5")
d.note(40, 1085, ["ULN2003A: notch at the top, pin 1 top-left. IN n drives OUT n straight across. Pin 8 to GND, pin 9 (COM) to the bank's 12 V. Keep each output under about 250 mA.",
                  "A TBD62003APG fits the same holes and handles about 0.5 A per output. Lights rated 5 V go on the 5 V rail instead, with COM on 5 V too."], 14, "#333")
d.save("bb_lights.svg")

# ---- 3. Supply sense dividers -------------------------------------------------------------------
d = Svg(1180, 520, "Supply sense dividers",
        "Each one divides its supply down to a safe voltage for an ESP32 analog pin. The big resistor always goes on the supply side.")
cols = [
    ("Bank 1", "12 V rail", V12, "100 kΩ", "10 kΩ", "GPIO4", "rooms 1-4, RGB 1"),
    ("Bank 2", "12 V rail", V12, "100 kΩ", "10 kΩ", "GPIO5", "rooms 5-8, RGB 2"),
    ("Pixels 1", "strip 1 supply", V5, "100 kΩ", "10 kΩ", "GPIO8", "pixel board 5 V row"),
    ("Pixels 2", "strip 2 supply", V12, "100 kΩ", "10 kΩ", "GPIO6", "5 V or 12 V row"),
    ("Input meter", "12 V input", V12, "100 kΩ", "10 kΩ", "GPIO7", "optional"),
    ("5 V meter", "5 V rail", V5, "22 kΩ", "10 kΩ", "GPIO9", "optional"),
]
for i, (name, src, col, top, bot, gp, use) in enumerate(cols):
    x = 110 + i * 190
    d.t(x, 120, name, 16, anchor="middle", bold=True)
    d.t(x, 140, use, 12.5, "#555", "middle")
    d.tag(x, 172, src, col, "#111" if col == V12 else "#fff", w=140)
    d.line([(x, 185), (x, 210)], col)
    d.res(x, 210, top)
    d.line([(x, 254), (x, 310)], SENSE); d.dot(x, 282, SENSE)
    d.line([(x, 282), (x + 30, 282)], SENSE); d.tag(x + 64, 282, gp, SENSE, w=70)
    d.res(x, 310, bot)
    d.line([(x, 354), (x, 376)], GND); d.tag(x, 390, "GND", GND, w=50)
d.note(40, 440, ["Readings: 5 V → 0.45 V at the pin, 12 V → 1.1 V, 24 V → 2.2 V (÷ 11). The 5 V meter divides by 3.2 (5 V → 1.56 V).",
                 "100 kΩ = brown-black-black-orange, 10 kΩ = brown-black-black-red (5-band). A swapped pair puts 4.5 V on the pin and can damage it.",
                 "Keep each sense wire, its 100 kΩ lead and its 10 kΩ lead in the same 5-hole row."], 14, "#333")
d.save("bb_sense.svg")

# ---- 4. Pixel driver ----------------------------------------------------------------------------
d = Svg(1200, 700, "Pixel driver: 74AHCT125, two strips (top view, notch on the left)",
        "Pin 1 is bottom-left, next to the notch. Pins count anticlockwise: 1-7 along the bottom, 8-14 back along the top.")
d.el.append("<rect x='250' y='270' width='420' height='130' rx='8' fill='#222'/>")
d.el.append("<path d='M250,310 a25,25 0 0 1 0,50 z' fill='#fff'/><circle cx='285' cy='375' r='7' fill='#666'/>")
d.t(460, 343, "74AHCT125", 22, "#eee", "middle", True)
bot = ["1OE", "1A", "1Y", "2OE", "2A", "2Y", "GND"]
top = ["VCC", "4OE", "4A", "4Y", "3OE", "3A", "3Y"]
for i in range(7):
    x = 290 + 57 * i
    d.el.append(f"<rect x='{x - 8}' y='400' width='16' height='22' fill='#bbb'/><rect x='{x - 8}' y='248' width='16' height='22' fill='#bbb'/>")
    d.t(x, 392, i + 1, 16, "#ffd54a", "middle", True); d.t(x, 292, 14 - i, 16, "#ffd54a", "middle", True)
    d.t(x, 442, bot[i], 13, "#333", "middle"); d.t(x, 238, top[i], 13, "#333", "middle")
for x, s, c in [(290, "5V", V5), (347, "5V", V5), (404, "GND", GND), (518, "5V", V5), (575, "GND", GND)]:
    d.line([(x, 222), (x, 180)], c, 5); d.tag(x, 167, s, c, w=48)
d.t(461, 200, "empty", 14, "#999", "middle"); d.t(632, 200, "empty", 14, "#999", "middle")
d.t(250, 130, "Buffers 3 and 4 unused: OE (10, 13) to 5V switches them off, inputs (9, 12) to GND", 14, "#555")
for x in (290, 461, 632):
    d.line([(x, 448), (x, 490)], GND, 5); d.tag(x, 503, "GND", GND, w=48)
d.note(40, 530, ["OE pins 1 and 4 on GND", "switch buffers 1 and 2 on"], 14, "#555")
d.line([(347, 448), (347, 530)], DATA, 5); d.tag(347, 544, "GPIO38", DATA, w=94)
d.line([(404, 448), (404, 650), (720, 650)], DATA, 5)
d.el.append(f"<rect x='720' y='638' width='70' height='24' rx='4' fill='#ccfbf1' stroke='{DATA}' stroke-width='2'/>"); d.t(755, 655, "330 Ω", 15, anchor="middle", bold=True)
d.line([(790, 650), (830, 650)], DATA, 5); d.tag(905, 650, "strip 1 DIN", DATA, w=150)
d.line([(518, 448), (518, 530)], DATA2, 5); d.tag(518, 544, "GPIO21", DATA2, w=94)
d.line([(575, 448), (575, 600), (720, 600)], DATA2, 5)
d.el.append(f"<rect x='720' y='588' width='70' height='24' rx='4' fill='#ffe0b2' stroke='{DATA2}' stroke-width='2'/>"); d.t(755, 605, "330 Ω", 15, anchor="middle", bold=True)
d.line([(790, 600), (830, 600)], DATA2, 5); d.tag(905, 600, "strip 2 DIN", DATA2, w=150)
d.note(40, 300, ["100 nF", "from pin 14 (5V)", "to pin 7 (GND),", "close to the chip"], 15)
d.box(820, 120, 350, 420, "Each strip's power", ["Strip + → its supply row:", "5 V for WS2812B / SK6812,", "12 V for WS2815.", "Strip GND → GND.", "",
                                                 "330-1000 µF across + and GND,", "stripe (−) to GND.", "",
                                                 "The supply dividers (bb_sense.svg)", "read each strip's supply on", "GPIO8 (strip 1) and GPIO6 (strip 2).", "",
                                                 "Set pixel1_supply / pixel2_supply", "in dollhouse.yaml to match."])
d.save("bb_pixels.svg")
