# Routes carrier.kicad_pcb with Freerouting, then adds ground pours on both layers.
# Run with KiCad's own Python after build_carrier.py:
#   .../KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 route_carrier.py
# Freerouting CLI is expected at ~/.local/share/freerouting/freerouting-cli.
# Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
import os
import subprocess
import sys
import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "carrier.kicad_pcb")
DSN = os.path.join(HERE, "carrier.dsn")
SES = os.path.join(HERE, "carrier.ses")
FR = os.path.expanduser("~/.local/share/freerouting/freerouting-cli")
mm = P.FromMM

board = P.LoadBoard(PCB)

# ---- design rules and net classes ----------------------------------------------------------------
bds = board.GetDesignSettings()
ns = bds.m_NetSettings
default = ns.GetDefaultNetclass()
default.SetClearance(mm(0.25))
bds.m_CopperEdgeClearance = mm(0.35)   # JLCPCB allows 0.3 mm copper to a routed edge
bds.m_TrackMinWidth = mm(0.15)         # Freerouting necks a few signals to 0.15 mm between ESP32 pins; JLCPCB allows 0.127 mm
default.SetTrackWidth(mm(0.3))
default.SetViaDiameter(mm(0.9))
default.SetViaDrill(mm(0.45))
ns.ClearNetclassPatternAssignments()     # the project file keeps old assignments otherwise, and the first match wins
CLASSES = {
    # VIN input path (12-24 V): up to 4 A (F1), 1.8 mm on 1 oz copper (IPC-2221, about 10 C rise)
    "Input": (1.8, ["VIN_IN", "VIN_F", "VIN_D", "VIN"]),
    # 5 V supply paths (about 2 A) and the two light-bank supplies (2 A each, F3 / F4)
    "Power": (1.0, ["5V_RAW", "+5V", "PIX1+", "PIX2+", "USB_5V", "LIGHT1+", "LIGHT2+", "LIGHT1_J", "LIGHT2_J"]),
    # light returns (up to 0.5 A per channel), ground, the ESP32's 5 V feed
    "Light": (0.6, ["GND", "ESP_5V"] + [f"LIGHT{i}-" for i in range(1, 9)]
              + [f"RGB{k}_{c}" for k in (1, 2) for c in "RGB"]),
}
for name, (width, members) in CLASSES.items():
    nc = P.NETCLASS(name)
    nc.SetClearance(mm(0.3))
    nc.SetTrackWidth(mm(width))
    nc.SetViaDiameter(mm(1.2))
    nc.SetViaDrill(mm(0.6))
    ns.SetNetclass(name, nc)
    for m in members:
        ns.SetNetclassPatternAssignment(m, name)
ns.RecomputeEffectiveNetclasses()
for net in board.GetNetInfo().NetsByName().values():
    pass

# remove any earlier routing
for t in list(board.GetTracks()):
    board.Remove(t)
for z in list(board.Zones()):
    if not z.GetIsRuleArea():          # keep the standoff keepouts from build_carrier.py; only old pours go
        board.Remove(z)

# ---- Kelvin sense lines for the VIN shunt, drawn here and locked --------------------------------------------
# The shunt's sense tabs touch its lead pads (a net tie), which Freerouting sees as a short and will not route
# to. Each sense line runs from its tab to the INA226 socket: IN+ on the front (with a via to the back for its
# last leg), IN- on the front, both clear of the tracks that carry the board's current.
def pads_on(name):
    return [p_ for p_ in board.GetPads() if p_.GetNetname() == name]

def seg(a, b, layer, net):
    t = P.PCB_TRACK(board)
    t.SetStart(P.VECTOR2I(*a)); t.SetEnd(P.VECTOR2I(*b))
    t.SetLayer(layer); t.SetWidth(mm(0.3)); t.SetNet(board.FindNet(net)); t.SetLocked(True)
    board.Add(t)

def tab_and_pins(name):
    ps = pads_on(name)
    tab = [p_ for p_ in ps if p_.GetAttribute() == P.PAD_ATTRIB_SMD][0].GetPosition()
    pins = sorted((p_.GetPosition() for p_ in ps if p_.GetAttribute() == P.PAD_ATTRIB_PTH), key=lambda v: v.x)
    return (tab.x, tab.y), [(v.x, v.y) for v in pins]

(tp, (pp,)) = tab_and_pins("ISNS_P")                    # IN+: tab beside the D2-side lead, socket pin 8
yp = tp[1] + mm(2.0)
seg(tp, (tp[0], yp), P.F_Cu, "ISNS_P"); seg((tp[0], yp), (pp[0], yp), P.F_Cu, "ISNS_P")
v = P.PCB_VIA(board); v.SetPosition(P.VECTOR2I(pp[0], yp)); v.SetDrill(mm(0.4)); v.SetWidth(mm(0.8))
v.SetNet(board.FindNet("ISNS_P")); v.SetLocked(True); board.Add(v)
seg((pp[0], yp), pp, P.B_Cu, "ISNS_P")
(tn, pins_n) = tab_and_pins("ISNS_N")                   # IN- and VBS: tab beside the VIN-side lead, socket pins 6, 7
yn = tn[1] + mm(3.3)
seg(tn, (tn[0], yn), P.F_Cu, "ISNS_N"); seg((tn[0], yn), (pins_n[-1][0], yn), P.F_Cu, "ISNS_N")
seg((pins_n[-1][0], yn), pins_n[-1], P.F_Cu, "ISNS_N"); seg(pins_n[0], pins_n[-1], P.F_Cu, "ISNS_N")

P.SaveBoard(PCB, board)
assert P.ExportSpecctraDSN(board, DSN), "DSN export failed"
print("exported", DSN)

# ---- autoroute ------------------------------------------------------------------------------------
passes = sys.argv[1] if len(sys.argv) > 1 else "40"
r = subprocess.run([FR, "-de", DSN, "-do", SES, "-mp", passes, "-mt", "6"], capture_output=True, text=True, timeout=3600)
print(r.stdout[-3000:], r.stderr[-2000:])
assert os.path.exists(SES), "Freerouting wrote no session file"

board = P.LoadBoard(PCB)
ok = P.ImportSpecctraSES(board, SES)
print("imported session:", ok)

# ---- widen the router's neck-downs on power nets ---------------------------------------------------------
# Freerouting narrows a power track for a millimetre or two where it squeezes past a pad. Each narrowed run is
# put back to its class width, either where it is or as a short L-shaped detour between the same two ends,
# whichever clears every other net's copper (KiCad's own pad and track shapes) by the class clearance.
WIDTH = {n: w for w, members in CLASSES.values() for n in members}
CLEAR = mm(0.3)

def _clear(a, b, w, net, lay, skip):
    seg = P.SHAPE_SEGMENT(a, b, w)
    for o in board.GetTracks():
        if o in skip or o.GetNetCode() == net:
            continue
        if o.GetClass() == "PCB_TRACK" and o.GetLayer() != lay:
            continue
        if o.GetEffectiveShape(lay).Collide(seg, CLEAR):
            return False
    for f in board.GetFootprints():
        for pd in f.Pads():
            if pd.GetNetCode() != net and pd.IsOnLayer(lay) and pd.GetEffectiveShape(lay).Collide(seg, CLEAR):
                return False
            if pd.GetDrillSize().x and pd.GetNetCode() != net and pd.GetEffectiveHoleShape().Collide(seg, CLEAR):
                return False
    return True

def _runs():
    """Chains of connected narrow segments on power nets: (net, layer, [tracks], end A, end B)."""
    narrow = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() in WIDTH
              and P.ToMM(t.GetWidth()) < WIDTH[t.GetNetname()] - 0.001]
    out, used = [], set()
    for t in narrow:
        if id(t) in used:
            continue
        chain, ends = [t], [t.GetStart(), t.GetEnd()]
        used.add(id(t)); grown = True
        while grown:
            grown = False
            for o in narrow:
                if id(o) in used or o.GetNetCode() != t.GetNetCode() or o.GetLayer() != t.GetLayer():
                    continue
                for k in (0, 1):
                    if o.GetStart() == ends[k] or o.GetEnd() == ends[k]:
                        ends[k] = o.GetEnd() if o.GetStart() == ends[k] else o.GetStart()
                        chain.append(o); used.add(id(o)); grown = True
                        break
        out.append((t.GetNetname(), t.GetNetCode(), t.GetLayer(), chain, ends[0], ends[1]))
    return out

fixed, left = 0, []
for name, net, lay, chain, a, b in _runs():
    w = mm(WIDTH[name])
    for path in ([a, b], [a, P.VECTOR2I(a.x, b.y), b], [a, P.VECTOR2I(b.x, a.y), b]):
        legs = [(path[k], path[k + 1]) for k in range(len(path) - 1) if path[k] != path[k + 1]]
        if all(_clear(p, q, w, net, lay, chain) for p, q in legs):
            for t in chain:
                board.Remove(t)
            for p, q in legs:
                nt = P.PCB_TRACK(board)
                nt.SetStart(p); nt.SetEnd(q); nt.SetWidth(w); nt.SetLayer(lay); nt.SetNetCode(net)
                board.Add(nt)
            fixed += 1
            break
    else:
        left.append((name, round(sum(P.ToMM(t.GetLength()) for t in chain), 2)))
print("narrowed runs widened:", fixed, "left narrow:", left)

# ---- ground pours on both layers -----------------------------------------------------------------
gnd = board.FindNet("GND")
for layer in (P.F_Cu, P.B_Cu):
    z = P.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetLocalClearance(mm(0.4))
    z.SetMinThickness(mm(0.3))
    z.SetPadConnection(P.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.5))
    z.SetThermalReliefSpokeWidth(mm(0.5))
    z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for x, y in [(0.5, 0.5), (197.5, 0.5), (197.5, 99.5), (0.5, 99.5)]:
        o.Append(mm(x), mm(y))
    board.Add(z)
P.ZONE_FILLER(board).Fill(board.Zones())
P.SaveBoard(PCB, board)
print("tracks:", len(board.GetTracks()))
