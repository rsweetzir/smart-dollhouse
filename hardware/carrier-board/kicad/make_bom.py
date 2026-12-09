#!/usr/bin/env python3
# Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
"""Writes the manufacturing bill of materials, fabrication/carrier_v0.9_bom.csv.

Reads every footprint's reference, value and package from carrier.kicad_pcb (plain text, no KiCad needed) and
joins it with the part data below. Fails if a part on the board is missing from PARTS, or listed but not on the board.
Part numbers are examples that fit the footprints; equivalents with the same ratings and lead spacing are fine.
Run:  python3 hardware/carrier-board/kicad/make_bom.py
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD = HERE / "carrier.kicad_pcb"
OUT = HERE.parent / "fabrication" / "carrier_v0.9_bom.csv"


def refs(spec):
    """'R10-R17, R21' -> ['R10', ..., 'R17', 'R21']"""
    out = []
    for part in spec.split(","):
        part = part.strip()
        m = re.fullmatch(r"([A-Z]+)(\d+)-\1?(\d+)", part)
        if m:
            out += [f"{m.group(1)}{n}" for n in range(int(m.group(2)), int(m.group(3)) + 1)]
        elif part:
            out.append(part)
    return out


# (references, value, description, manufacturer, example part number, notes)
PARTS = [
    # integrated circuits and modules
    ("U1, U2", "TBD62003APG", "7-channel low-side driver, 0.5 A per channel", "Toshiba", "TBD62003APG", "Fit in DIP-16 sockets. ULN2003A also fits, at about half the current"),
    ("U3", "74AHCT125", "Quad buffer, 5 V, TTL inputs", "Texas Instruments", "SN74AHCT125N", "Fit in a DIP-14 socket"),
    ("U4", "ESP32-S3 board", "Freenove ESP32-S3-WROOM board (N8R8)", "Freenove", "ESP32-S3-WROOM (N8R8)", "Plugs into 2 x 1x20 female headers"),
    ("U6", "LM2596 module", "LM2596 adjustable buck module, set to 5.0 V", "", "LM2596 DC-DC module", "About 43 x 21 mm; mounted on 2 x M3 standoffs, corner pads soldered"),
    # diodes
    ("D1", "SB540", "Schottky diode 5 A 40 V (reverse-polarity protection)", "Vishay", "SB540-E3/54", "DO-201AD"),
    ("D2", "SS34", "Schottky diode 3 A 40 V (USB back-feed)", "Vishay", "SS34-E3/57T", "SMA, surface mount"),
    ("D3", "SA5.0A", "TVS diode 5 V unidirectional (5 V rail)", "Littelfuse", "SA5.0A", "DO-15"),
    ("D4", "1.5KE30A", "TVS diode 25.6 V standoff, unidirectional (input)", "Littelfuse", "1.5KE30A", "DO-201; SA26A also fits"),
    # polyfuses
    ("F1", "4 A PTC 30 V", "Resettable fuse 4 A hold, 30 V (input)", "Bourns", "MF-R400", "5.1 mm lead spacing"),
    ("F2", "2 A PTC", "Resettable fuse 2 A hold, 16 V or more (5 V output)", "Bourns", "MF-RHT200", "5.1 mm lead spacing"),
    ("F3", "1 A PTC", "Resettable fuse 1 A hold (USB-C power out)", "Bourns", "MF-RHT100", "5.1 mm lead spacing"),
    ("F4, F5", "2 A PTC 30 V", "Resettable fuse 2 A hold, 30 V (light banks)", "Bourns", "MF-R200", "5.1 mm lead spacing"),
    # capacitors
    ("C1, C2", "1000 µF 25 V", "Electrolytic capacitor, low ESR, 105 °C", "", "", "Radial, 10 mm diameter, 5.0 mm lead spacing"),
    ("C3", "470 µF 16 V", "Electrolytic capacitor, low ESR, 105 °C", "", "", "Radial, 8 mm diameter, 3.5 mm lead spacing"),
    ("C4, C9", "330 µF 35 V", "Electrolytic capacitor, low ESR, 105 °C", "", "", "Radial, 8 mm diameter, 3.5 mm lead spacing; 35 V because a strip may be on VIN"),
    ("C5-C8", "100 nF 50 V", "Ceramic capacitor, X7R", "Vishay", "K104K15X7RF5TL2", "5.0 mm lead spacing"),
    # resistors: 1/4 W 1 % metal film
    ("R1, R5, R7, R9, R20, R22, R24", "10 kΩ", "Resistor 1/4 W 1 % metal film", "Yageo", "MFR-25FBF52-10K", "Brown-black-black-red-brown"),
    ("R2, R4, R6, R8, R19, R21", "100 kΩ", "Resistor 1/4 W 1 % metal film", "Yageo", "MFR-25FBF52-100K", "Brown-black-black-orange-brown"),
    ("R3, R18", "330 Ω", "Resistor 1/4 W 1 % metal film", "Yageo", "MFR-25FBF52-330R", "Orange-orange-black-black-brown"),
    ("R10-R17", "4.7 kΩ", "Resistor 1/4 W 1 % metal film", "Yageo", "MFR-25FBF52-4K7", "Wall-switch inputs; any 3.3-10 kΩ works. 7.62 mm spacing: bend the leads close to the body"),
    ("R23", "22 kΩ", "Resistor 1/4 W 1 % metal film", "Yageo", "MFR-25FBF52-22K", "Red-red-black-red-brown"),
    # connectors
    ("J1", "12-24 V DC in", "Pluggable terminal header, 2-pin, 5.08 mm", "Phoenix Contact", "1757242 (MSTBA 2,5/2-G-5,08)", "Mating plug: 1757019 (MSTB 2,5/2-ST-5,08)"),
    ("J3-J11, J17, J18", "JST-XH 4-pin", "Wire-to-board header, 4-pin, 2.50 mm, vertical", "JST", "B4B-XH-A", "Rooms 1-8, OLED, RGB strips 1-2"),
    ("J13, J24", "JST-XH 3-pin", "Wire-to-board header, 3-pin, 2.50 mm, vertical", "JST", "B3B-XH-A", "Pixel strips 1-2"),
    ("J12", "JST-XH 2-pin", "Wire-to-board header, 2-pin, 2.50 mm, vertical", "JST", "B2B-XH-A", "Thermistor"),
    ("J14", "1x5 header", "Pin header 1x5, 2.54 mm, vertical", "", "", "PCA9685 control ribbon"),
    ("J15, J16, J19, J20, J22, J23", "1x4 header", "Pin header 1x4, 2.54 mm, vertical", "", "", "PCA9685 channel ribbons, USB-C breakout, RS-485 module"),
    ("J21", "1x10 header", "Pin header 1x10, 2.54 mm, vertical", "", "", "Spare GPIO"),
    ("JP1-JP4", "1x3 header", "Pin header 1x3, 2.54 mm, vertical", "", "", "Supply jumpers; one shunt each (listed below)"),
    # mounting holes (no part; hardware listed below)
    ("H1-H4", "M3", "Board mounting hole, plated", "", "", "Hardware listed below"),
    ("H5-H8", "M3 standoff", "PCA9685 module standoff hole", "", "", "Hardware listed below"),
]

# Items that are not footprints on the board: (qty, value, description, manufacturer, part number, notes)
EXTRA = [
    (1, "PCB", "Carrier board v0.9, 198 x 100 mm, 2 layers, 1.6 mm, 1 oz", "", "carrier_v0.9_gerbers.zip", "Any PCB maker"),
    (1, "PCA9685 module", "PCA9685 16-channel 12-bit PWM module, I²C", "", "PCA9685 module (Adafruit 815 layout)", "Address 0x40; mounted on H5-H8"),
    (2, "DIP-16 socket", "IC socket, DIP-16, 2.54 mm, 7.62 mm row spacing", "", "", "For U1, U2"),
    (1, "DIP-14 socket", "IC socket, DIP-14, 2.54 mm, 7.62 mm row spacing", "", "", "For U3"),
    (2, "1x20 female header", "Female socket header 1x20, 2.54 mm", "", "", "For U4 (ESP32-S3)"),
    (4, "Shunt", "Jumper shunt, 2.54 mm", "", "", "JP1-JP4"),
    (1, "USB-C breakout", "XN005 USB-C socket breakout, 4-pin", "", "XN005", "On J22"),
    (4, "4-wire ribbon", "Dupont ribbon, 4-wire, female-female, 2.54 mm", "", "", "PCA9685 channels to J15, J16, J19, J20"),
    (1, "5-wire ribbon", "Dupont ribbon, 5-wire, female-female, 2.54 mm", "", "", "PCA9685 control header to J14"),
    (6, "M3 standoff", "M3 standoff, female-female, with 2 M3 screws each", "", "", "4 for the PCA9685 (H5-H8), 2 for the LM2596 module; tall enough to clear the parts below"),
    (4, "M3 screw", "M3 screw or standoff for board mounting", "", "", "H1-H4"),
    (1, "Thermistor", "100 k NTC thermistor, B 3950", "", "", "On J12, inside the dollhouse"),
    (1, "OLED", "SSD1306 OLED 0.91 in, 128 x 32, I²C", "", "", "On J11, the thermostat display"),
]


def board_parts():
    text = BOARD.read_text(encoding="utf-8")
    parts = {}
    for fp in re.split(r"\n\t\(footprint ", text)[1:]:
        ref = re.search(r'\(property "Reference" "([^"]*)"', fp).group(1)
        lib = fp.split('"')[1].split(":")[-1]
        parts[ref] = lib
    return parts


def main():
    board = board_parts()
    listed = [r for spec, *_ in PARTS for r in refs(spec)]
    missing = sorted(set(board) - set(listed))
    extra = sorted(set(listed) - set(board))
    dupes = sorted({r for r in listed if listed.count(r) > 1})
    if missing or extra or dupes:
        sys.exit(f"BoM does not match the board. Missing: {missing}  Not on board: {extra}  Listed twice: {dupes}")
    rows = []
    for spec, value, desc, mfr, mpn, notes in PARTS:
        rs = refs(spec)
        pkgs = sorted({board[r] for r in rs})
        rows.append([len(rs), ", ".join(rs), value, desc, " / ".join(pkgs), mfr, mpn, notes])
    for qty, value, desc, mfr, mpn, notes in EXTRA:
        rows.append([qty, "", value, desc, "", mfr, mpn, notes])
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Qty", "References", "Value", "Description", "Footprint", "Manufacturer", "Example part number", "Notes"])
        for i, row in enumerate(rows, 1):
            w.writerow([i] + row)
    print(f"wrote {OUT.relative_to(HERE.parents[2])}: {len(rows)} lines, {len(board)} board footprints matched")


if __name__ == "__main__":
    main()
