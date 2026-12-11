#!/usr/bin/env python3
# Writes the carrier's fabrication files from carrier.kicad_pcb: Gerbers (2 copper layers, both masks and
# silkscreens, outline), Excellon drills (PTH and NPTH apart) with Gerber drill maps and the Gerber job file into
# ../fabrication/gerbers/, then zips them as ../fabrication/carrier_v<VERSION>_gerbers.zip for the PCB maker.
# Run with plain python3 after route_carrier.py. Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
import glob, os, subprocess, sys, zipfile

VERSION = "0.91"
HERE = os.path.dirname(os.path.abspath(__file__))
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
PCB = os.path.join(HERE, "carrier.kicad_pcb")
FAB = os.path.normpath(os.path.join(HERE, "..", "fabrication"))
OUT = os.path.join(FAB, "gerbers")
ZIP = os.path.join(FAB, f"carrier_v{VERSION}_gerbers.zip")

os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, "*")):          # the folder only ever holds the current version's files
    os.remove(f)
layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts"
subprocess.run([CLI, "pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask", "--check-zones",
                "-o", OUT + "/", PCB], check=True, capture_output=True)
subprocess.run([CLI, "pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm",
                "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", "-o", OUT + "/", PCB],
               check=True, capture_output=True)
files = sorted(glob.glob(os.path.join(OUT, "*")))
expected = ["B_Cu.gbl", "B_Mask.gbs", "B_Silkscreen.gbo", "Edge_Cuts.gm1", "F_Cu.gtl", "F_Mask.gts",
            "F_Silkscreen.gto", "job.gbrjob", "NPTH.drl", "PTH.drl", "NPTH-drl_map.gbr", "PTH-drl_map.gbr"]
names = {os.path.basename(f) for f in files}
missing = [e for e in expected if f"carrier-{e}" not in names]
if missing:
    sys.exit(f"missing: {missing}")
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(f, os.path.basename(f))
print(f"wrote {len(files)} files to {os.path.relpath(OUT)} and {os.path.relpath(ZIP)}")
