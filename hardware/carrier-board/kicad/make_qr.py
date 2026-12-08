# Writes qr_warranty.txt: the QR code printed on the carrier board's silkscreen, linking to WARRANTY.md.
# Needs the segno package (pip install segno) in any Python 3; build_carrier.py only reads the text file.
# Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
import os
import segno

URL = "https://github.com/rsweetzir/smart-dollhouse/blob/main/WARRANTY.md"
q = segno.make(URL, error="l", micro=False)
rows = ["".join("1" if m else "0" for m in row) for row in q.matrix]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qr_warranty.txt"), "w") as f:
    f.write(f"# {URL} (QR version {q.version}-{q.error}, 1 = dark module)\n" + "\n".join(rows) + "\n")
print("version", q.version, q.error, len(rows), "x", len(rows[0]))
