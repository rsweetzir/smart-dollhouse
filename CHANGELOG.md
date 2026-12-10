# Changelog

## v0.91 (in progress)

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
