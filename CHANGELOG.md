# Changelog

## v0.91 (in progress)

### Hardware: carrier board
- Pixel strips 3 and 4 (J19 below J18, J21 below J20) on U6's spare buffers 3 and 4. Each has an enable jumper beside its OE pin (JP8, JP7: GND on, 5V off; 10 kΩ pull-ups R21, R22 make "no shunt" off), a data jumper from a spare GPIO (JP3: GPIO39, JP4: GPIO47), a 10 kΩ input pull-down (R19, R20) and a 330 Ω output resistor (R25, R26). Strip 3 shares strip 1's supply, strip 4 strip 2's
- Pixel jumpers JP5 and JP6, U6 and the pixel sense resistors moved to make room; rerouted; silkscreen v0.91
- Bill of materials `carrier_v0.91_bom.csv` (v0.9's stays as ordered)
- Part references renumbered by position: per letter, left to right, top to bottom within each column. `build_carrier.py` assigns them as its last step and writes the old-to-new list to `refs_by_position.txt`; the docs, drawings, BoM and checks use the new numbers
- Pixel sense labels read PIX 1 & 3 and PIX 2 & 4 (each divider measures a shared supply)
- Optional INA226 module on J5 for input voltage, current and power: a 0.01 Ω 1 W through-hole shunt (R12) in the VIN line after D2, sensed by its own tracks from copper tabs on its lead pads; the module lies flat on two M2.5 standoffs (H3, H4) so the board can hang upside down; firmware package `dollhouse_vin_current.yaml` (commented out by default)
- Every part through-hole: D4 is now a 1N5819 (DO-41) instead of the surface-mount SS34
- Smaller input parts in a tidy row: D2 (SB540) on 12.7 mm leads; the input TVS D3 is a P6KE30A (DO-15, 600 W) instead of a 1.5KE30A
- Silkscreen names each function's GPIO; supply parts grouped in columns (C2, F2, D1, VIN meter; C3, 5V meter); bank fuses F3, F4 centred above their drivers

### Documentation
- Breadboard build guide (`hardware/breadboard/`): parts, layout, power, pin map, light drivers, supply sense dividers, pixel driver and first power-up, with generated wiring diagrams
- Bill of materials for manufacturing (`hardware/carrier-board/fabrication/carrier_v0.9_bom.csv`), generated from the board file by `make_bom.py`
- Wire colours: analog sense lines (supply dividers and thermistor) are dark blue; references to the ATX power supply colours, the PWM fan spec and IEC 60204-1 (drawings, breadboard diagrams, trace maps and colour tables)

## v0.9 (December 2026): 30th Anniversary Edition

First published version.

### Hardware: carrier board
- 198 × 100 mm, 2 layers, through-hole; generated, routed and checked by scripts (`hardware/carrier-board/kicad/`)
- Freenove ESP32-S3 in sockets; PCA9685 module on standoffs with ribbon connections; LM2596 5 V module
- 8 room connectors (JST-XH 4-pin: light and wall switch on one cable), 2 RGB-strip connectors, 2 pixel-strip connectors (JST-XH 3-pin), OLED and thermistor connectors, all on the top edge
- Two TBD62003APG drivers (ULN2003A-compatible sockets), up to 0.5 A / 6 W per light at 12 V; 12-24 V input; per-bank VIN / 5 V jumpers (JP1, JP2) and a supply jumper for each pixel strip (JP3, JP4)
- Protection: input polyfuse, reverse-polarity diode, TVS diodes on the input (1.5KE30A) and 5 V, 30 V polyfuses on the input side, per-bank 2 A polyfuses (24 W per bank), 4 A input fuse with 1.8 mm input traces, 4.7 kΩ series resistors on every switch line (any 3.3-10 kΩ works), USB back-feed diode, OE pull-up
- USB-C power out for the touch remote (J22), RS-485 module header (J23), 10-pin spare GPIO header (J21)
- Supply meters on the 5 V buck module's input (GPIO7) and output (GPIO9)
- Every resistor lies flat (no upright parts), each labelled with its reference and value on the silkscreen
- No tracks or vias within 3.5 mm of the module standoff holes; colour-coded trace maps for review (`docs/img/traces_*.svg`)
- Light guard: a rated voltage and brightness cap per room and RGB strip; lights on a higher supply than their rating are locked off
- Part values and order numbers on the silkscreen; no-warranty notice with a QR code linking to WARRANTY.md
- Supply sense dividers: each pixel strip's supply (R4/R5 to GPIO8, R19/R20 to GPIO6) and each light bank after its fuse (R6-R9 to GPIO4, GPIO5)
- Wall switches on digital-only pins (GPIO11-18), keeping the analog pins free

### Firmware
- 8 dimmable zones; wall switches with tap, double-click and hold-to-dim
- Two RGB strips with per-channel levels; two addressable pixel strips, each with a current limit set by its measured supply (JP3, JP4)
- Thermostat display (SSD1306 OLED) with thermistor temperature
- Custom web page with the house drawing, accent faders and built-in documentation
- Touch remote (ILI9341 + XPT2046) linked by ESP-NOW and UDP broadcast, with boot-time touch calibration

### Printed parts
- 1:12 Decora-style wall switch (simplex and duplex) for 6 × 6 mm tactile buttons
- Reversible wall carving guide
