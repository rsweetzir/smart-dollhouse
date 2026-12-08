# Builds the carrier board's KiCad PCB (placement + nets) from code.
# Run with KiCad's own Python:
#   /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 build_carrier.py
# Writes carrier.kicad_pcb next to this script. Positions follow the silkscreen drawing in
# ../carrier_board.html (5.5 px per mm there). Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
import os
import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
OUT = os.path.join(HERE, "carrier.kicad_pcb")
W, H = 198.0, 100.0          # board size, mm

mm = P.FromMM
board = P.BOARD()
nets = {}


def net(name):
    if name not in nets:
        n = P.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def load(lib, name):
    fp = P.FootprintLoad(os.path.join(LIB, lib + ".pretty"), name)
    assert fp is not None, (lib, name)
    fp.SetFPID(P.LIB_ID(lib, name))
    return fp


def place(fp, ref, value, pad1_xy, rot=0, padnets=None, pin1="1"):
    """Rotate fp, then move it so pad `pin1` sits at pad1_xy (mm). padnets: {pad number: net name}."""
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    ps = [p for p in fp.Pads() if p.GetNumber() == pin1] or list(fp.Pads())
    p1 = ps[0].GetPosition()
    fp.Move(P.VECTOR2I(mm(pad1_xy[0]) - p1.x, mm(pad1_xy[1]) - p1.y))
    for pad in fp.Pads():
        n = (padnets or {}).get(pad.GetNumber())
        if n:
            pad.SetNet(net(n))
    fp.Value().SetVisible(False)
    return fp


def custom(ref, value, pads, holes=(), outline=None, label=None):
    """A footprint drawn here: pads = [(number, x, y, drill, size, square)], holes = [(x, y, d)] (mm, board coordinates)."""
    fp = P.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetFPID(P.LIB_ID("carrier", value))
    board.Add(fp)
    for num, x, y, drill, size, sq in pads:
        pad = P.PAD(fp)
        pad.SetNumber(str(num))
        pad.SetAttribute(P.PAD_ATTRIB_PTH)
        pad.SetShape(P.PAD_SHAPE_RECT if sq else P.PAD_SHAPE_CIRCLE)
        pad.SetSize(P.VECTOR2I(mm(size), mm(size)))
        pad.SetDrillSize(P.VECTOR2I(mm(drill), mm(drill)))
        pad.SetLayerSet(P.PAD.PTHMask())
        pad.SetPosition(P.VECTOR2I(mm(x), mm(y)))
        fp.Add(pad)
    for x, y, d in holes:
        pad = P.PAD(fp)
        pad.SetNumber("")
        pad.SetAttribute(P.PAD_ATTRIB_NPTH)
        pad.SetShape(P.PAD_SHAPE_CIRCLE)
        pad.SetSize(P.VECTOR2I(mm(d), mm(d)))
        pad.SetDrillSize(P.VECTOR2I(mm(d), mm(d)))
        pad.SetLayerSet(P.PAD.UnplatedHoleMask())
        pad.SetPosition(P.VECTOR2I(mm(x), mm(y)))
        fp.Add(pad)
    if outline:
        x0, y0, x1, y1 = outline
        for lay in (P.F_SilkS, P.F_CrtYd):
            r = P.PCB_SHAPE(fp, P.SHAPE_T_RECT)
            m = 0.25 if lay == P.F_CrtYd else 0
            r.SetStart(P.VECTOR2I(mm(x0 - m), mm(y0 - m)))
            r.SetEnd(P.VECTOR2I(mm(x1 + m), mm(y1 + m)))
            r.SetLayer(lay)
            r.SetWidth(mm(0.15 if lay == P.F_SilkS else 0.05))
            fp.Add(r)
    fp.Reference().SetPosition(P.VECTOR2I(mm(label[0]), mm(label[1])) if label else fp.GetPosition())
    fp.Value().SetVisible(False)
    return fp


def text(s, x, y, size=1.0, bold=False, rot=0, layer=P.F_SilkS, just=0):
    size = max(size, 0.8)          # board makers need silkscreen text at least 0.8 mm tall
    t = P.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(P.VECTOR2I(mm(x), mm(y)))
    t.SetLayer(layer)
    t.SetTextSize(P.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(rot)
    if just < 0:
        t.SetHorizJustify(P.GR_TEXT_H_ALIGN_LEFT)
    elif just > 0:
        t.SetHorizJustify(P.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(t)
    return t


# ---- board outline and mounting holes ----------------------------------------------------------
r = P.PCB_SHAPE(board, P.SHAPE_T_RECT)
r.SetStart(P.VECTOR2I(0, 0))
r.SetEnd(P.VECTOR2I(mm(W), mm(H)))
r.SetLayer(P.Edge_Cuts)
r.SetWidth(mm(0.1))
board.Add(r)
for i, (x, y) in enumerate([(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)]):
    place(load("MountingHole", "MountingHole_3.2mm_M3_Pad"), f"H{i+1}", "M3", (x, y), padnets={"1": "GND"})

# ---- power entry: J1 (12-24 V) -> F1 (polyfuse) -> D1 (reverse protection) -> VIN --------------------------
place(load("Connector_Phoenix_MSTB", "PhoenixContact_MSTBA_2,5_2-G-5,08_1x02_P5.08mm_Horizontal"),
      "J1", "12-24V DC in", (11.5, 77.5), rot=-90, padnets={"1": "VIN_IN", "2": "GND"})
place(load("Fuse", "Fuse_Bourns_MF-RHT400"), "F1", "4A PTC 30V", (18.0, 80.0), padnets={"1": "VIN_IN", "2": "VIN_F"})
place(load("Diode_THT", "D_DO-201AD_P15.24mm_Horizontal"), "D1", "SB540", (44.0, 80.0), rot=180,
      padnets={"1": "VIN", "2": "VIN_F"})          # pad 1 = cathode
# TVS across VIN (1.5KE30A, 25.6 V stand-off): safe on 12 V or 24 V, clamps plug-in and switch-off spikes
# DO-201 pads (1.2 mm holes, 15.24 mm) take a 1.5KE30A (DO-201) or an SA26A (DO-15, bend the leads)
place(load("Diode_THT", "D_DO-201AD_P15.24mm_Horizontal"), "D4", "1.5KE30A", (48.0, 80.0),
      padnets={"1": "VIN", "2": "GND"})             # pad 1 = cathode

# ---- U6 LM2596 module (45 x 23 mm), vertical, 5 V out at the top --------------------------------
custom("U6", "LM2596_module_5V", [
    ("OUT+", 7.64, 17.45, 1.3, 2.4, True), ("OUT-", 25.09, 17.45, 1.3, 2.4, False),
    ("IN+", 7.64, 57.45, 1.3, 2.4, True), ("IN-", 25.09, 57.45, 1.3, 2.4, False)],
    holes=[(24.6, 22.45, 3.2), (8.1, 52.45, 3.2)], outline=(4.86, 14.95, 27.86, 59.95), label=(16.4, 37.4))
for pad in board.FindFootprintByReference("U6").Pads():
    if pad.GetNumber():
        pad.SetNet(net({"OUT+": "5V_RAW", "OUT-": "GND", "IN+": "VIN", "IN-": "GND"}[pad.GetNumber()]))

# 5 V protection and bulk capacitance
place(load("Fuse", "Fuse_Bourns_MF-RHT200"), "F2", "2A PTC", (32.5, 52.5), padnets={"1": "5V_RAW", "2": "+5V"})
place(load("Diode_THT", "D_DO-15_P10.16mm_Horizontal"), "D3", "SA5.0A", (52.5, 52.5), rot=180,
      padnets={"1": "+5V", "2": "GND"})
place(load("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm"), "C1", "1000uF 25V", (33.9, 37.5), padnets={"1": "+5V", "2": "GND"})
place(load("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm"), "C2", "1000uF 25V", (45.4, 37.5), padnets={"1": "+5V", "2": "GND"})

# ---- top edge: rooms J3-J6, RGB J17, rooms J7-J10, RGB J18, pixels J13 and J24, thermistor J12, OLED J11 -------
XH4, XH3, XH2 = ("JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
                 "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical")
TOP = 6.0
SW = ["GPIO11", "GPIO12", "GPIO13", "GPIO14", "GPIO15", "GPIO16", "GPIO17", "GPIO18"]
# top-edge slots, 13.6 mm apart: rooms 1-4, RGB 1, rooms 5-8, RGB 2, so each ULN bank's connectors sit together
SLOT = lambda n: 10.5 + 13.6 * n
ROOM_SLOT = [0, 1, 2, 3, 5, 6, 7, 8]
RGB_SLOT = [4, 9]
for i in range(8):
    bank = "LIGHT1+" if i < 4 else "LIGHT2+"
    place(load("Connector_JST", XH4), f"J{3+i}", f"Room {i+1}", (SLOT(ROOM_SLOT[i]), TOP),
          padnets={"1": bank, "2": f"LIGHT{i+1}-", "3": "GND", "4": f"SW{i+1}_EXT"})
for k in range(2):
    bank = "LIGHT1+" if k == 0 else "LIGHT2+"
    place(load("Connector_JST", XH4), f"J{17+k}", f"RGB strip {k+1}", (SLOT(RGB_SLOT[k]), TOP),
          padnets={"1": bank, "2": f"RGB{k+1}_R", "3": f"RGB{k+1}_G", "4": f"RGB{k+1}_B"})
place(load("Connector_JST", XH4), "J11", "OLED", (177.3, TOP), padnets={"1": "GND", "2": "+3V3", "3": "SCL", "4": "SDA"})
place(load("Connector_JST", XH2), "J12", "Thermistor", (168.7, TOP), padnets={"1": "TEMP", "2": "GND"})
# two pixel strips on 3-pin JST-XH (1 PIXn+, 2 DIN, 3 GND), each with its own VIN/5V jumper (JP3, JP4)
place(load("Connector_JST", XH3), "J13", "Pixels 1", (146.5, TOP), padnets={"1": "PIX1+", "2": "PIX1_DIN", "3": "GND"})
place(load("Connector_JST", XH3), "J24", "Pixels 2", (157.6, TOP), padnets={"1": "PIX2+", "2": "PIX2_DIN", "3": "GND"})
place(load("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm"), "C4", "330uF 35V", (139.8, 22.75), rot=90,
      padnets={"1": "PIX1+", "2": "GND"})
place(load("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm"), "C9", "330uF 35V", (179.0, 22.75), rot=90,
      padnets={"1": "PIX2+", "2": "GND"})

# ---- PCA9685 module on 4 x M3 standoffs (55.9 x 19 mm), ribbon headers ------------------------------
for i, (dx, dy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
    place(load("MountingHole", "MountingHole_3.2mm_M3"), f"H{5+i}", "M3 standoff", (85.8 + dx * 27.95, 37.45 + dy * 9.5))
# Channel headers: a straight ribbon from each group of four on the module. Channel numbers run right to
# left on the module (assumed), so each header's pin 1 (left) is the group's highest channel.
for ref, top, x in [("J20", 15, 62.9), ("J19", 11, 75.6), ("J16", 7, 88.4), ("J15", 3, 101.1)]:
    place(load("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"), ref, f"CH {top-3}-{top}",
          (x, 21.45), rot=90, padnets={str(p + 1): f"PWM{top - p}" for p in range(4)})
place(load("Connector_PinHeader_2.54mm", "PinHeader_1x05_P2.54mm_Vertical"), "J14", "PCA CTRL",
      (122.4, 42.6), rot=180, padnets={"1": "GND", "2": "OE", "3": "SCL", "4": "SDA", "5": "+3V3"})

# ---- driver banks (TBD62003APG, or ULN2003A) and light-supply jumpers-----------------------------------------------------
# U1: zones 1-4 + RGB strip 1; U2: zones 5-8 + RGB strip 2. DIP rows horizontal, notch (pin 1) at the left.
uln = {
    "U1": ("LIGHT1+", ["PWM0", "PWM1", "PWM2", "PWM3", "PWM8", "PWM9", "PWM10"],
           ["LIGHT1-", "LIGHT2-", "LIGHT3-", "LIGHT4-", "RGB1_R", "RGB1_G", "RGB1_B"], 64.7),
    "U2": ("LIGHT2+", ["PWM4", "PWM5", "PWM6", "PWM7", "PWM11", "PWM12", "PWM13"],
           ["LIGHT5-", "LIGHT6-", "LIGHT7-", "LIGHT8-", "RGB2_R", "RGB2_G", "RGB2_B"], 89.1),
}
for ref, (com, ins, outs, x) in uln.items():
    pn = {str(i + 1): ins[i] for i in range(7)}
    pn.update({str(16 - i): outs[i] for i in range(7)})
    pn.update({"8": "GND", "9": com})
    place(load("Package_DIP", "DIP-16_W7.62mm_Socket"), ref, "TBD62003APG", (x, 62.3), rot=90, padnets=pn)
for ref, x, bank in [("JP1", 59.3, "LIGHT1_J"), ("JP2", 112.4, "LIGHT2_J")]:
    place(load("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical"), ref, "VIN / 5V",
          (x, 56.0), padnets={"1": "VIN", "2": bank, "3": "+5V"})
# one 2 A polyfuse per light bank (24 W at 12 V, 48 W at 24 V), so a short in a room's wiring trips it before the driver or the wire overheats
place(load("Fuse", "Fuse_Bourns_MF-RHT200"), "F4", "2A PTC 30V", (44.0, 47.0), padnets={"1": "LIGHT1_J", "2": "LIGHT1+"})
place(load("Fuse", "Fuse_Bourns_MF-RHT200"), "F5", "2A PTC 30V", (100.0, 50.0), padnets={"1": "LIGHT2_J", "2": "LIGHT2+"})
# series resistors on the switch lines: a pinched room cable can put VIN (pin 1) on the switch wire (pin 4);
# 4.7k (any 3.3k-10k works) limits that to about 2 mA into the ESP32's clamp diodes, and slows static from small fingers
for j in range(8):
    place(load("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"), f"R{10+j}", "4.7k",
          (32.0 + 3.6 * j, 15.4), rot=-90, padnets={"1": f"SW{j+1}_EXT", "2": SW[j]})
place(load("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm"), "C5", "100nF", (68.0, 70.0), padnets={"1": "LIGHT1+", "2": "GND"})
place(load("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm"), "C6", "100nF", (92.4, 70.0), padnets={"1": "LIGHT2+", "2": "GND"})
place(load("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm"), "C8", "100nF", (30.5, 63.5), padnets={"1": "+5V", "2": "GND"})

# ---- pixel path: JP3, U3 74AHCT125, R3; thermistor R2; OE pull-up R1 ---------------------------------
place(load("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical"), "JP3", "VIN / 5V",
      (146.46, 21.45), rot=90, padnets={"1": "VIN", "2": "PIX1+", "3": "+5V"})
place(load("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical"), "JP4", "VIN / 5V",
      (157.56, 21.45), rot=90, padnets={"1": "VIN", "2": "PIX2+", "3": "+5V"})
# 74AHCT125: buffer 1 (GPIO38) drives strip 1, buffer 2 (GPIO21) strip 2; buffers 3 and 4 are off with inputs grounded
u3 = {"14": "+5V", "7": "GND", "1": "GND", "2": "GPIO38", "3": "PIX_1Y",
      "4": "GND", "5": "GPIO21", "6": "PIX_2Y", "10": "+5V", "13": "+5V", "9": "GND", "12": "GND"}
place(load("Package_DIP", "DIP-14_W7.62mm_Socket"), "U3", "74AHCT125", (149.69, 29.9), padnets=u3)
place(load("Capacitor_THT", "C_Disc_D5.0mm_W2.5mm_P5.00mm"), "C7", "100nF", (149.0, 52.0), padnets={"1": "+5V", "2": "GND"})
R = "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
place(load("Resistor_THT", R), "R2", "100k", (165.25, 32.4), rot=-90, padnets={"1": "+3V3", "2": "TEMP"})
place(load("Resistor_THT", R), "R3", "330R", (149.0, 48.6), padnets={"1": "PIX_1Y", "2": "PIX1_DIN"})
place(load("Resistor_THT", R), "R1", "10k", (129.5, 32.4), rot=-90, padnets={"1": "+3V3", "2": "OE"})
# pixel-supply sense: PIX1+ -> R4 100k -> PIX1_SENSE -> R5 10k -> GND, read on GPIO8 (ADC1). 24 V gives 2.2 V,
# 12 V 1.1 V, 5 V 0.45 V, no jumper 0 V, so the firmware knows where JP3 is and caps 5 V pixels.
RV = R   # every resistor lies flat
RS = "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"   # short-pitch flat, where space is tight
place(load("Resistor_THT", RV), "R4", "100k", (168.75, 32.4), rot=-90, padnets={"1": "PIX1+", "2": "PIX1_SENSE"})
place(load("Resistor_THT", RV), "R5", "10k", (172.25, 32.4), rot=-90, padnets={"1": "PIX1_SENSE", "2": "GND"})
# strip 2: R18 330R on buffer 2's output, and its supply divider R19/R20 on GPIO6 (ADC1)
place(load("Resistor_THT", RV), "R18", "330R", (156.6, 52.0), padnets={"1": "PIX_2Y", "2": "PIX2_DIN"})
place(load("Resistor_THT", RV), "R19", "100k", (175.75, 32.4), rot=-90, padnets={"1": "PIX2+", "2": "PIX2_SENSE"})
place(load("Resistor_THT", RV), "R20", "10k", (179.25, 32.4), rot=-90, padnets={"1": "PIX2_SENSE", "2": "GND"})
# light-bank supply sense, same divider: LIGHTn+ (after JPn and its fuse) -> 100k -> BANKn_SENSE -> 10k -> GND,
# read on GPIO4 / GPIO5 (ADC1). Shows each bank's VIN/5V jumper setting and a tripped F4 / F5.
place(load("Resistor_THT", RS), "R6", "100k", (75.8, 69.0), padnets={"1": "LIGHT1+", "2": "BANK1_SENSE"})
place(load("Resistor_THT", RS), "R7", "10k", (75.8, 72.0), padnets={"1": "BANK1_SENSE", "2": "GND"})
place(load("Resistor_THT", RS), "R8", "100k", (99.8, 69.0), padnets={"1": "LIGHT2+", "2": "BANK2_SENSE"})
place(load("Resistor_THT", RS), "R9", "10k", (99.8, 72.0), padnets={"1": "BANK2_SENSE", "2": "GND"})
# supply meters on the last two ADC1 pins: the 5 V buck module's input (VIN) and output (+5V)
#   VIN -> R21 100k -> VIN_SENSE (GPIO7) -> R22 10k -> GND     24 V gives 2.2 V, 12 V 1.1 V
#   +5V -> R23 22k  -> V5_SENSE (GPIO9)  -> R24 10k -> GND     5.0 V gives 1.56 V; a module set too high reads up to 9 V
place(load("Resistor_THT", RV), "R21", "100k", (38.2, 65.5), padnets={"1": "VIN", "2": "VIN_SENSE"})
place(load("Resistor_THT", RV), "R22", "10k", (38.2, 68.5), padnets={"1": "VIN_SENSE", "2": "GND"})
place(load("Resistor_THT", RV), "R23", "22k", (50.8, 65.5), padnets={"1": "+5V", "2": "V5_SENSE"})
place(load("Resistor_THT", RV), "R24", "10k", (50.8, 68.5), padnets={"1": "V5_SENSE", "2": "GND"})

# ---- U4 Freenove ESP32-S3 socket: 2 x 20, 2.54 mm, rows 25.4 mm apart (1"), USB at the right ---------
TOPROW = ["TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "GND"]
BOTROW = ["3V3", "EN", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V"]
x0, ytop, ybot = 125.0, 67.5, 92.9
pads, padnet = [], {}
for i, n in enumerate(BOTROW):
    pads.append((i + 1, x0 + 2.54 * i, ybot, 1.0, 1.7, i == 0))
    padnet[str(i + 1)] = {"3V3": "+3V3", "5V": "ESP_5V", "EN": None}.get(n, f"GPIO{n}")
for i, n in enumerate(TOPROW):
    pads.append((21 + i, x0 + 2.54 * i, ytop, 1.0, 1.7, False))
    padnet[str(21 + i)] = {"TX": "GPIO43", "RX": "GPIO44", "GND": "GND"}.get(n, f"GPIO{n}")
custom("U4", "Freenove_ESP32-S3_socket", pads, outline=(x0 - 3.9, 66.2, x0 + 2.54 * 19 + 4.0, 94.2), label=(150.0, 80.2))
for pad in board.FindFootprintByReference("U4").Pads():
    n = padnet[pad.GetNumber()]
    if n:
        pad.SetNet(net(n))
# I2C and OE on the ESP's pins: GPIO1 = SDA, GPIO2 = SCL, GPIO42 = OE
for pad in board.FindFootprintByReference("U4").Pads():
    alias = {"GPIO1": "SDA", "GPIO2": "SCL", "GPIO42": "OE", "GPIO10": "TEMP", "GPIO8": "PIX1_SENSE", "GPIO6": "PIX2_SENSE", "GPIO4": "BANK1_SENSE", "GPIO5": "BANK2_SENSE", "GPIO7": "VIN_SENSE", "GPIO9": "V5_SENSE"}.get(pad.GetNetname())
    if alias:
        pad.SetNet(net(alias))
place(load("Diode_SMD", "D_SMA_Handsoldering"), "D2", "SS34", (174.5, 97.2), rot=180, padnets={"1": "ESP_5V", "2": "+5V"})
place(load("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm"), "C3", "470uF 16V", (181.25, 87.5), padnets={"1": "ESP_5V", "2": "GND"})

# ---- J22 USB-C power out for the touch remote: an XN005 USB-C socket breakout (pads G, D+, D-, V)
# soldered onto a 1x4 header at the right edge, socket facing out; 5 V through F3, a 1 A polyfuse.
place(load("Fuse", "Fuse_Bourns_MF-RHT100"), "F3", "1A PTC", (178.0, 61.8), padnets={"1": "+5V", "2": "USB_5V"})
place(load("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"), "J22", "USB-C power out",
      (195.0, 78.2), padnets={"1": "GND", "4": "USB_5V"})   # same column as J21 and J23

# ---- J23 RS-485: 4-pin header for a 3.3 V auto-direction TTL-to-RS-485 module, on UART1 (GPIO40 TX, GPIO41 RX).
# Not on GPIO43/44: those are UART0, shared with the USB serial port used for flashing and logs.
place(load("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"), "J23", "RS-485 module",
      (195.0, 66.5), padnets={"1": "+3V3", "2": "GPIO40", "3": "GPIO41", "4": "GND"})
for j, lab in enumerate(["3V3", "TX 40", "RX 41", "GND"]):
    text(lab, 193.3, 66.5 + 2.54 * j, 0.8, bold=True, just=1)

# ---- J21 spare GPIO, vertical on the right edge, pin 1 (3V3) at the top -------------------------------
J21 = ["+3V3", "GND", "SDA", "SCL",
       "GPIO39", "GPIO47", "GPIO43", "GPIO44", "GND", "ESP_5V"]
J21L = ["3V3", "GND", "SDA 1", "SCL 2", "39", "47",
        "TX 43", "RX 44", "GND", "5V"]
place(load("Connector_PinHeader_2.54mm", "PinHeader_1x10_P2.54mm_Vertical"), "J21", "Spare GPIO", (195.0, 22.0),
      padnets={str(i + 1): n for i, n in enumerate(J21)})
for i, lab in enumerate(J21L):
    text(lab, 193.3, 22.0 + 2.54 * i, 0.8, bold=not lab[0].isdigit(), just=1)

# ---- silkscreen labels ---------------------------------------------------------------------------------
def ref_at(ref, x, y, size=0.9):
    f = board.FindFootprintByReference(ref).Reference()
    f.SetPosition(P.VECTOR2I(mm(x), mm(y)))
    f.SetTextSize(P.VECTOR2I(mm(size), mm(size)))
    f.SetTextThickness(mm(size * 0.15))
    f.SetTextAngleDegrees(0)

for i in range(8):
    x = SLOT(ROOM_SLOT[i]) + 3.75
    ref_at(f"J{3+i}", x, 11.0)
    text(f"ROOM {i+1}", x, 12.4, 0.9, bold=True)
for j in range(8):
    board.FindFootprintByReference(f"R{10+j}").Reference().SetVisible(False)
    text(f"R{10+j} {j+1}", 32.0 + 3.6 * j, 19.21, 0.65, bold=True, rot=90)
text("SWITCH GUARD 4.7k (ANY 3.3k-10k)", 44.6, 25.6, 0.75, bold=True)
for first in (0, 5):          # one pin legend under each group of four rooms
    text("1 LIGHT+  2 LIGHT-  3 GND  4 SW", (SLOT(first) + SLOT(first + 3)) / 2 + 3.75, 14.0, 0.9)
for k in range(2):
    x = SLOT(RGB_SLOT[k]) + 3.75
    ref_at(f"J{17+k}", x, 11.0)
    text(f"RGB {k+1}", x, 12.4, 0.9, bold=True)
    text("1 LIGHT+  2 R-", x, 14.0, 0.8)
    text("3 G-  4 B-", x, 15.3, 0.8)
ref_at("J11", 181.05, 11.0); text("OLED", 181.05, 12.4, 0.9, bold=True); text("GND VCC SCL SDA", 181.05, 13.8, 0.65); text("3V3 ONLY", 181.05, 15.0, 0.7, bold=True)
ref_at("J12", 169.95, 11.0); text("TEMP", 169.95, 12.4, 0.9, bold=True); text("NTC 100k", 169.95, 13.8, 0.65)
for ref, jp, x, k in [("J13", "JP3", 146.5, 1), ("J24", "JP4", 157.6, 2)]:
    ref_at(ref, x + 2.5, 11.0); text(f"PIXELS {k}", x + 2.5, 12.4, 0.9, bold=True); text("+ DIN GND", x + 2.5, 13.8, 0.65)
    jx = x - 0.04                  # jumper centred under its connector
    ref_at(jp, jx + 2.54, 17.4, 0.8)
    text("VIN", jx, 19.3, 0.7, bold=True); text("5V", jx + 5.08, 19.3, 0.7, bold=True)
for ref, x, lab in [("J20", 62.9, "CH 12-15"), ("J19", 75.6, "CH 8-11"), ("J16", 88.4, "CH 4-7"), ("J15", 101.1, "CH 0-3")]:
    ref_at(ref, x + 3.81, 17.6, 0.8)
    text(lab, x + 3.81, 18.9, 0.65)
text("U5 PCA9685 MODULE", 85.8, 36.8, 1.1, bold=True)
text("ON M3 STANDOFFS - CHANNEL RIBBONS UP", 85.8, 38.6, 0.7)
ref_at("J14", 122.4, 45.0)
for i, n in enumerate(["GND", "OE", "SCL", "SDA", "VCC"]):
    text(n, 124.0, 42.6 - 2.54 * i, 0.7, bold=(n in ("GND", "VCC")), just=-1)
text("PCA CTRL", 122.4, 46.3, 0.7, bold=True); text("3V3 ONLY", 122.4, 47.5, 0.65, bold=True)
board.FindFootprintByReference("U6").Reference().SetVisible(False)
for h in ("H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8"):
    board.FindFootprintByReference(h).Reference().SetVisible(False)
ref_at("D2", 165.0, 97.2, 0.8)
text("U6 LM2596 5V MODULE", 13.4, 37.45, 1.0, bold=True, rot=90)
text("SET TO 5.0 V BEFORE FITTING", 16.4, 37.45, 0.8, bold=True, rot=90)
text("OUT+", 9.6, 17.45, 0.65, just=-1); text("OUT-", 23.1, 17.45, 0.65, just=1)
text("IN+", 9.6, 57.45, 0.65, just=-1); text("IN-", 23.1, 57.45, 0.65, just=1)
text("2 x M3 STANDOFFS", 16.4, 61.2, 0.65)
for ref, x in [("JP1", 59.3), ("JP2", 112.4)]:
    ref_at(ref, x, 52.8, 0.8)
    side = -1 if ref == "JP1" else 1
    for j, lab in enumerate(["VIN", "LIGHT+", "5V"]):
        text(lab, x + side * 2.0, 56.0 + 2.54 * j, 0.6, bold=lab != "LIGHT+", just=-side)
text("SET JP1/JP2 BEFORE FITTING LIGHTS", 110.5, 63.8, 0.6, just=-1)
text("ZONES 1-4", 73.6, 65.2, 0.8, bold=True)
text("RGB 1", 73.6, 66.5, 0.8)
ref_at("C5", 66.0, 70.0, 0.8)
text("ZONES 5-8", 98.0, 65.2, 0.8, bold=True)
text("RGB 2", 98.0, 66.5, 0.8)
ref_at("C6", 90.4, 70.0, 0.8)
ref_at("J1", 7.0, 74.6); text("1 +VIN  2 GND", 7.6, 88.8, 0.8, bold=True); text("12-24 V DC", 7.6, 90.2, 0.8, bold=True)
text("U4 ESP32-S3 (FREENOVE)", 150.0, 79.2, 1.1, bold=True)
text("57 x 28 mm - rows 1in apart - USB ->", 150.0, 81.0, 0.65)
for i, n in enumerate(TOPROW):
    text(n, x0 + 2.54 * i, 69.6, 0.55, just=0)
for i, n in enumerate(BOTROW):
    text(n, x0 + 2.54 * i, 90.8, 0.55, just=0)
ref_at("U4", 128.0, 79.2, 0.9)
text("J21 SPARE GPIO", 187.8, 33.4, 0.8, bold=True, rot=90)
text("3V3 LOGIC", 188.4, 56.0, 0.8, rot=90)
text("J23 RS-485", 188.6, 70.3, 0.8, bold=True, rot=90)
board.FindFootprintByReference("J23").Reference().SetVisible(False)
board.FindFootprintByReference("J22").Reference().SetVisible(False)
text("J22 USB-C", 188.6, 82.0, 0.8, bold=True, rot=90)
for j, lab in enumerate(["G", "D+", "D-", "V"]):
    text(lab, 193.3, 78.2 + 2.54 * j, 0.8, bold=True, just=1)
text("USB-C 5V 1A", 197.2, 88.3, 0.8, bold=True, just=1)
text("REMOTE ONLY", 197.2, 89.6, 0.8, just=1)
ref_at("F3", 180.55, 58.9, 0.8)
ref_at("R3", 146.6, 48.6, 0.8)
for r_ in ("R4", "R5", "R19", "R20", "R18"):
    board.FindFootprintByReference(r_).Reference().SetVisible(False)
for r in ("R6", "R7", "R8", "R9"):
    board.FindFootprintByReference(r).Reference().SetVisible(False)
text("BANK 1 SENSE", 79.61, 74.6, 0.8, bold=True)
text("BANK 2 SENSE", 103.61, 74.6, 0.8, bold=True)
text("PIX1", 170.5, 44.6, 0.7, bold=True); text("SENSE", 170.5, 45.8, 0.6)
text("PIX2", 177.5, 44.6, 0.7, bold=True); text("SENSE", 177.5, 45.8, 0.6)
board.FindFootprintByReference("R2").Reference().SetVisible(False)
for ref_, val_, x_, y_ in (("R4", "100k", 168.75, 32.4), ("R5", "10k", 172.25, 32.4), ("R19", "100k", 175.75, 32.4),
                           ("R20", "10k", 179.25, 32.4), ("R18", "330R", 156.6, 52.0), ("R6", "100k", 75.8, 69.0),
                           ("R7", "10k", 75.8, 72.0), ("R8", "100k", 99.8, 69.0), ("R9", "10k", 99.8, 72.0),
                           ("R21", "100k", 38.2, 65.5), ("R22", "10k", 38.2, 68.5), ("R23", "22k", 50.8, 65.5),
                           ("R24", "10k", 50.8, 68.5)):
    if ref_ in ("R4", "R5", "R19", "R20"):                        # standing in a row beside R2, read bottom to top
        text(f"{ref_} {val_}", x_, y_ + 5.08, 0.6, bold=True, rot=90)
    else:
        text(f"{ref_} {val_}", x_ + (3.81 if ref_ in ("R6", "R7", "R8", "R9") else 5.08), y_, 0.6, bold=True)       # inside the resistor's outline
for r_ in ("R21", "R22", "R23", "R24"):
    board.FindFootprintByReference(r_).Reference().SetVisible(False)
text("VIN METER", 43.28, 70.6, 0.8, bold=True)
text("5V METER", 55.88, 70.6, 0.8, bold=True)
ref_at("C9", 179.0, 27.6, 0.8)
ref_at("R1", 132.6, 37.5, 0.8)
ref_at("C7", 146.6, 52.0, 0.8)
# part values and order numbers, so the board can be assembled from the silkscreen alone
VALUES = [  # (text, x, y, rotation)
    ("MF-R400 4A 30V", 20.6, 83.6, 0), ("MF-RHT200 2A", 35.0, 56.1, 0), ("MF-RHT100 1A", 180.6, 65.4, 0),
    ("MF-R200 2A 30V", 36.0, 47.6, 0), ("MF-R200 2A 30V", 102.5, 46.8, 0),
    ("SB540", 36.4, 85.0, 0), ("1.5KE30A", 55.6, 84.2, 0), ("SA5.0A", 47.4, 56.7, 0), ("SS34", 165.0, 98.5, 0),
    ("1000uF 25V", 36.4, 29.9, 0), ("1000uF 25V", 47.9, 29.9, 0), ("330uF 35V", 133.2, 21.0, 90),
    ("470uF 16V", 183.0, 93.1, 0),
    ("100nF", 70.5, 72.6, 0), ("100nF", 94.9, 72.6, 0), ("100nF", 151.5, 54.6, 0), ("100nF", 33.0, 66.1, 0),
    ("TBD62003APG", 73.6, 58.5, 0), ("TBD62003APG", 98.0, 58.5, 0), ("74AHCT125", 153.5, 37.5, 90),
    ("330uF 35V", 184.6, 21.0, 90),
    ("10k", 129.5, 37.5, 90), ("330R", 154.1, 48.6, 0),
]
for t, x, y, r in VALUES:
    text(t, x, y, 0.8, rot=r)
text("R2 100k", 165.25, 37.48, 0.6, bold=True, rot=90)   # styled like R4, R5, R19, R20 beside it

# board name, dedication (with a heart drawn as a silkscreen shape) and licence: three lines centred on one axis
import math
CX = 62.0
text("Dollhouse Lighting Controller - 30th Anniversary Edition", CX, 91.4, 1.2, bold=True)
ded = text("Designed with love for KSG by JRS", 0.0, 94.0, 0.9, just=-1)
s = 0.42                                        # heart scale: about 0.92 mm wide
hw, gap = 2 * s * 1.1, 0.7
w = P.ToMM(ded.GetBoundingBox().GetWidth())
x0 = CX - (w + gap + hw) / 2                    # centre the dedication and its heart together
ded.SetPosition(P.VECTOR2I(mm(x0), mm(94.0)))
hx, hy = x0 + w + gap + hw / 2, 93.85
text("CERN-OHL-S-2.0 - December 28th, 2026", CX, 96.4, 0.9)
text("v0.9", 16.0, 96.4, 1.0, bold=True)          # board version, bottom-left corner beside H3
pts = [(hx + s * 16 * math.sin(t) ** 3 / 16 * 1.1, hy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16 * 1.1)
       for t in [2 * math.pi * k / 40 for k in range(40)]]
heart = P.PCB_SHAPE(board, P.SHAPE_T_POLY)
heart.SetPolyPoints([P.VECTOR2I(mm(x), mm(y)) for x, y in pts])
heart.SetLayer(P.F_SilkS)
heart.SetFilled(True)
heart.SetWidth(mm(0.1))
board.Add(heart)

# ---- no-warranty notice with a QR code linking to WARRANTY.md (qr_warranty.txt, from make_qr.py) --------------
# Printed as a negative: silkscreen fills the light modules and a 2-module quiet zone, so the board's
# solder mask shows through as the dark modules, like a normal black-on-white QR code.
with open(os.path.join(HERE, "qr_warranty.txt")) as fh:
    QR = [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]
QM, QQ = 0.29, 2                                   # module size (mm) and quiet zone (modules)
QN = len(QR) + 2 * QQ
QX0, QY0 = 115.0 - QN * QM / 2, 66.6               # top-left of the quiet zone
def silk_rect(x0, y0, x1, y1):
    r = P.PCB_SHAPE(board, P.SHAPE_T_RECT)
    r.SetStart(P.VECTOR2I(mm(x0), mm(y0))); r.SetEnd(P.VECTOR2I(mm(x1), mm(y1)))
    r.SetLayer(P.F_SilkS); r.SetFilled(True); r.SetWidth(0)
    board.Add(r)
for ry in range(QN):
    row = ("0" * QQ + QR[ry - QQ] + "0" * QQ) if QQ <= ry < QN - QQ else "0" * QN
    cx = 0
    while cx < QN:                                  # one rectangle per run of light modules
        if row[cx] == "0":
            start = cx
            while cx < QN and row[cx] == "0":
                cx += 1
            silk_rect(QX0 + start * QM, QY0 + ry * QM, QX0 + cx * QM, QY0 + (ry + 1) * QM)
        else:
            cx += 1
QB = QY0 + QN * QM
for i, line in enumerate(["HOBBYIST DESIGN", "MADE WITH CLAUDE", "NO WARRANTY", "USE AT YOUR", "OWN RISK"]):
    text(line, 115.0, QB + 1.4 + 1.3 * i, 0.8, bold=i == 2)
text("github.com/rsweetzir/smart-dollhouse/blob/main/WARRANTY.md", 101.0, 97.6, 0.8, just=-1)

board.SetCopperLayerCount(2)
# ---- no tracks or vias under the metal standoffs and screw heads ------------------------------------------
# M3 standoffs (5.5 mm across flats) and washers (7 mm) sit on both faces at the PCA9685 and LM2596 holes: keep
# every track and via at least 3.5 mm from those hole centres, so a scratched mask can't short one to a standoff.
# The ground pour may still fill there.
import math as _m
def standoff_keepout(x, y, r=3.5):
    z = P.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = P.LSET(); ls.AddLayer(P.F_Cu); ls.AddLayer(P.B_Cu); z.SetLayerSet(ls)
    ol = z.Outline(); ol.NewOutline()
    for k in range(24):
        a = 2 * _m.pi * k / 24
        ol.Append(mm(x + r * _m.cos(a)), mm(y + r * _m.sin(a)))
    board.Add(z)
for h in ("H5", "H6", "H7", "H8"):
    c = board.FindFootprintByReference(h).GetPosition()
    standoff_keepout(P.ToMM(c.x), P.ToMM(c.y))
for pad in board.FindFootprintByReference("U6").Pads():
    if pad.GetAttribute() == P.PAD_ATTRIB_NPTH:
        standoff_keepout(P.ToMM(pad.GetPosition().x), P.ToMM(pad.GetPosition().y))

P.SaveBoard(OUT, board)
print("wrote", OUT, "footprints:", len(board.GetFootprints()), "nets:", len(nets))
