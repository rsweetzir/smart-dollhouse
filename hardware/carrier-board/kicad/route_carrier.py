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
    "Input": (1.8, ["VIN_IN", "VIN_F", "VIN"]),
    # 5 V supply paths (about 2 A) and the two light-bank supplies (2 A each, F4 / F5)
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
