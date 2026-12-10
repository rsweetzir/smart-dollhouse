# Draws the carrier board's copper tracks as colour-coded line drawings for review, one per layer:
#   docs/img/traces_top.svg     front copper (F.Cu), seen from the front
#   docs/img/traces_bottom.svg  back copper (B.Cu), seen through the board from the front (not mirrored)
# Colours follow the breadboard wiring (docs/img/make_circuits.py). Lines are drawn at their real width; pads are
# grey outlines, vias black rings. The ground pour on both layers is left out so the ground tracks stay visible.
# Run with KiCad's own Python after route_carrier.py. Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
import os, re
import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "carrier.kicad_pcb")
OUTDIR = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "img"))
S = 8.0                       # pixels per mm
M = 20                        # margin, px

# (key, colour, dashed over this colour or None, legend text)
CATS = [
    ("VIN",   "#eab308", None,      "VIN, the 12-24 V input"),
    ("SEL",   "#dc2626", "#eab308", "Light / pixel supply: VIN or 5 V by jumper"),
    ("5V",    "#dc2626", None,      "5 V"),
    ("3V3",   "#f97316", None,      "3.3 V"),
    ("GND",   "#1f2328", None,      "Ground (tracks; the pour is not drawn)"),
    ("SDA",   "#7c3aed", None,      "I²C SDA"),
    ("SCL",   "#6b7280", None,      "I²C SCL"),
    ("OE",    "#ffffff", None,      "Output enable (PCA9685, pixel buffers 3-4)"),
    ("PWM",   "#2563eb", None,      "PWM channel to driver"),
    ("RET",   "#92400e", None,      "Light return (switched to ground)"),
    ("SW",    "#16a34a", None,      "Wall switch"),
    ("DATA",  "#0d9488", None,      "Pixel data"),
    ("UART",  "#0891b2", None,      "Serial (UART)"),
    ("SENSE", "#1e3a8a", "#ffffff", "Analog sense (supply dividers, thermistor)"),
    ("SPARE", "#94a3b8", None,      "Spare GPIO"),
]
COL = {k: (c, d) for k, c, d, _ in CATS}


def cat(net):
    if net in ("VIN_IN", "VIN_F", "VIN_D", "VIN"):
        return "VIN"
    if net in ("LIGHT1_J", "LIGHT2_J", "LIGHT1+", "LIGHT2+", "PIX1+", "PIX2+"):
        return "SEL"
    if net in ("5V_RAW", "+5V", "USB_5V", "ESP_5V"):
        return "5V"
    if net == "+3V3":
        return "3V3"
    if net == "GND":
        return "GND"
    if net in ("SDA", "SCL", "OE"):
        return net
    if net.startswith("PWM"):
        return "PWM"
    if re.fullmatch(r"LIGHT\d-", net) or net.startswith("RGB"):
        return "RET"
    if net.startswith("SW") or net in [f"GPIO{n}" for n in range(11, 19)]:
        return "SW"
    if net in ("OE3", "OE4"):
        return "OE"
    if net in ("GPIO38", "GPIO21", "GPIO39", "GPIO47") or re.fullmatch(r"PIX(_\dY|\d_DIN|\d_IN)", net):
        return "DATA"
    if net in ("GPIO40", "GPIO41", "GPIO43", "GPIO44"):
        return "UART"
    if net.endswith("_SENSE") or net in ("TEMP", "ISNS_P", "ISNS_N"):
        return "SENSE"
    return "SPARE"


b = P.LoadBoard(BOARD)
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = P.ToMM(bb.GetX()), P.ToMM(bb.GetY())
BW, BH = P.ToMM(bb.GetWidth()), P.ToMM(bb.GetHeight())
W = int(BW * S + 2 * M)
LEG_ROWS = (len(CATS) + 2) // 3
H = int(BH * S + 2 * M + 60 + LEG_ROWS * 22)


def px(v, axis):
    return round(M + (P.ToMM(v) - (X0 if axis == 0 else Y0)) * S, 2)


def draw(layer, title, fname):
    el = [f"<rect width='{W}' height='{H}' fill='#ffffff'/>",
          f"<text x='{M}' y='{H - LEG_ROWS * 22 - 30}' font-size='16' font-weight='700'>{title}</text>"]
    # board outline
    el.append(f"<rect x='{M}' y='{M}' width='{BW * S:.1f}' height='{BH * S:.1f}' fill='none' stroke='#1f2328' stroke-width='1.5'/>")
    # pads as grey outlines, references in light grey
    for f in b.GetFootprints():
        for p in f.Pads():
            if not p.IsOnLayer(layer) and p.GetAttribute() != P.PAD_ATTRIB_NPTH:
                continue
            x, y = px(p.GetPosition().x, 0), px(p.GetPosition().y, 1)
            sx, sy = P.ToMM(p.GetSize(layer).x) * S / 2, P.ToMM(p.GetSize(layer).y) * S / 2
            if p.GetAttribute() == P.PAD_ATTRIB_NPTH or f.GetReference().startswith("H"):
                r = P.ToMM(p.GetDrillSize().x) * S / 2
                el.append(f"<circle cx='{x}' cy='{y}' r='{r:.1f}' fill='#eaeef2' stroke='#57606a' stroke-width='1'/>")
                if f.GetReference() in ("H5", "H7", "H6", "H8", "U1"):
                    el.append(f"<circle cx='{x}' cy='{y}' r='{3.5 * S:.1f}' fill='none' stroke='#8c959f' stroke-width='0.8' stroke-dasharray='3 3'/>")
            elif p.GetShape(layer) == P.PAD_SHAPE_CIRCLE:
                el.append(f"<circle cx='{x}' cy='{y}' r='{sx:.1f}' fill='none' stroke='#afb8c1' stroke-width='1'/>")
            else:
                ang = -p.GetOrientation().AsDegrees()
                el.append(f"<rect x='{x - sx:.1f}' y='{y - sy:.1f}' width='{2 * sx:.1f}' height='{2 * sy:.1f}' rx='1.5' fill='none' "
                          f"stroke='#afb8c1' stroke-width='1' transform='rotate({ang:.0f} {x} {y})'/>")
    # tracks: ground first, power last, so supply paths sit on top
    order = {k: i for i, (k, *_r) in enumerate(CATS)}
    tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetLayer() == layer]
    tracks.sort(key=lambda t: -order[cat(t.GetNetname())])
    for t in tracks:
        c, dash = COL[cat(t.GetNetname())]
        w = max(1.6, P.ToMM(t.GetWidth()) * S)
        x1, y1, x2, y2 = px(t.GetStart().x, 0), px(t.GetStart().y, 1), px(t.GetEnd().x, 0), px(t.GetEnd().y, 1)
        line = f"x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke-linecap='round'"
        if c == "#ffffff":
            el.append(f"<line {line} stroke='#1f2328' stroke-width='{w + 2:.1f}'/>")
        el.append(f"<line {line} stroke='{c}' stroke-width='{w:.1f}'/>")
        if dash:
            el.append(f"<line {line} stroke='{dash}' stroke-width='{w * 0.45:.1f}' stroke-dasharray='6 6'/>")
    # vias (they join both layers)
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA":
            x, y = px(v.GetPosition().x, 0), px(v.GetPosition().y, 1)
            r = P.ToMM(v.GetWidth(P.F_Cu)) * S / 2
            el.append(f"<circle cx='{x}' cy='{y}' r='{r:.1f}' fill='#ffffff' stroke='#1f2328' stroke-width='1.6'/>")
    # reference labels on top, small and grey
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref.startswith("H") or ref.startswith("REF") or not f.GetPadCount():
            continue
        x, y = px(f.GetBoundingBox(False).GetCenter().x, 0), px(f.GetBoundingBox(False).GetCenter().y, 1)
        el.append(f"<text x='{x}' y='{y + 4}' font-size='11' text-anchor='middle' fill='#57606a' "
                  f"stroke='#ffffff' stroke-width='3' paint-order='stroke'>{ref}</text>")
    # legend
    y0 = H - LEG_ROWS * 22 - 8
    for i, (k, c, dash, name) in enumerate(CATS):
        x, y = M + (i % 3) * (W - 2 * M) / 3, y0 + (i // 3) * 22
        el.append(f"<line x1='{x}' y1='{y}' x2='{x + 34}' y2='{y}' stroke='#1f2328' stroke-width='8' stroke-linecap='round'/>")
        el.append(f"<line x1='{x}' y1='{y}' x2='{x + 34}' y2='{y}' stroke='{c}' stroke-width='6' stroke-linecap='round'/>")
        if dash:
            el.append(f"<line x1='{x}' y1='{y}' x2='{x + 34}' y2='{y}' stroke='{dash}' stroke-width='2.7' stroke-dasharray='6 6'/>")
        el.append(f"<text x='{x + 44}' y='{y + 4}' font-size='12' fill='#3d444d'>{name}</text>")
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}' "
           f"font-family='Helvetica, Arial, sans-serif'>" + "".join(el) + "</svg>\n")
    path = os.path.join(OUTDIR, fname)
    with open(path, "w") as fh:
        fh.write(svg)
    print("wrote", path)


draw(P.F_Cu, "Carrier v0.9 - front copper (F.Cu), seen from the front. Dashed circles: 3.5 mm standoff keepouts", "traces_top.svg")
draw(P.B_Cu, "Carrier v0.9 - back copper (B.Cu), seen through the board from the front", "traces_bottom.svg")
