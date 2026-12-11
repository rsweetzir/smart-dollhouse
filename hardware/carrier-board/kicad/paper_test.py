# Writes ../fabrication/carrier_v0.91_1to1_paper_test.pdf: pads (solder-mask openings), silkscreen and outline at 1:1,
# centred on an A4 landscape page with a 50 mm scale bar. It also prints correctly on Letter at 100 %.
# Run with KiCad's own Python after route_carrier.py. Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
import os, subprocess, tempfile
import pcbnew as P
HERE = os.path.dirname(os.path.abspath(__file__))
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
OUT = os.path.join(HERE, "..", "fabrication", "carrier_v0.91_1to1_paper_test.pdf")
mm = P.FromMM
b = P.LoadBoard(os.path.join(HERE, "carrier.kicad_pcb"))
off = P.VECTOR2I(mm(49.5), mm(48.0))
for fp in b.GetFootprints():
    fp.Move(off)
for d in b.GetDrawings():
    d.Move(off)
def note(s, x, y, sz=3.0):
    t = P.PCB_TEXT(b); t.SetText(s); t.SetLayer(P.F_SilkS); t.SetPosition(P.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(P.VECTOR2I(mm(sz), mm(sz))); t.SetTextThickness(mm(sz * 0.15)); b.Add(t)
note("CARRIER BOARD 1:1 PAPER TEST - PRINT AT 100% (ACTUAL SIZE), NOT FIT TO PAGE", 148.5, 20.0)
note("CHECK: THE BOARD OUTLINE MUST MEASURE 198.0 x 100.0 mm", 148.5, 27.0)
note("Push the real parts through the paper: ESP32, LM2596, PCA9685 holes, JSTs, sockets, polyfuses, terminals", 148.5, 160.0, 2.4)
note("Check the INA226 module: its pins in J5 and its two outer holes over H3, H4 (estimated positions)", 148.5, 165.0, 2.4)
for x0, x1, y0, y1 in [(123.5, 173.5, 175, 175), (123.5, 123.5, 172, 178), (173.5, 173.5, 172, 178)]:
    s = P.PCB_SHAPE(b); s.SetShape(P.SHAPE_T_SEGMENT); s.SetLayer(P.F_SilkS); s.SetWidth(mm(0.4))
    s.SetStart(P.VECTOR2I(mm(x0), mm(y0))); s.SetEnd(P.VECTOR2I(mm(x1), mm(y1))); b.Add(s)
note("50 mm SCALE BAR", 148.5, 181.0, 2.4)
tmp = os.path.join(tempfile.mkdtemp(), "paper.kicad_pcb")
P.SaveBoard(tmp, b)
subprocess.run([CLI, "pcb", "export", "pdf", "--mode-single", "--layers", "F.Mask,F.SilkS,Edge.Cuts",
                "--black-and-white", "--drill-shape-opt", "2", "--scale", "1", "--exclude-value", "-o", OUT, tmp], check=True)
print("wrote", os.path.normpath(OUT))
