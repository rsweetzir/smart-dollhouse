# Hardware: carrier board v0.9

The carrier board holds plug-in modules and through-hole parts. Every connection to the house leaves from the **top edge**; only the power input (J1) is on the left edge. Nothing is surface-mount except D2, which has large hand-soldering pads.

- **Size:** 198 × 100 mm, 2 layers, 1.6 mm, ground poured on both sides
- **Mounting:** 4 × M3 holes in the corners
- **Input:** 12-24 V DC (VIN), up to 4 A (F1). A 12 V or 24 V supply of 5 A is a good match. Lights and strips on the VIN setting get the input voltage, so choose them for it
- **Silkscreen:** *Dollhouse Lighting Controller - 30th Anniversary Edition / Designed with love for KSG by JRS ♥ / CERN-OHL-S-2.0 - December 28th, 2026*, and **v0.9** in the bottom-left corner

![Carrier board v0.9](img/carrier_v0.9_front.png)

## Wire colours

The drawings in [circuits.md](circuits.md) use the same colours as the prototype's wiring:

| Colour | Meaning |
|---|---|
| Yellow | VIN (the 12-24 V input) |
| Red | 5 V |
| Orange | 3.3 V |
| Black | Ground |
| Purple | I²C SDA |
| Grey | I²C SCL |
| White | PCA9685 OE (output enable) |
| Blue | PWM channel |
| Brown | Light return, switched to ground by the driver chip |
| Green | Wall switch |
| Teal | Pixel data |
| Dark blue | Analog sense: the supply dividers and the thermistor |
| Cyan | Serial (RS-485 module) |

The power colours follow the PC power supply convention of Intel's ATX12V Power Supply Design Guide: yellow +12 V, red +5 V, orange +3.3 V, black ground. PWM is blue, as on 4-wire PC fans (Intel's 4-wire PWM fan specification). The analog sense lines (the supply dividers and the thermistor) are dark blue, as IEC 60204-1 recommends for DC control circuits. Green-and-yellow (protective earth) and light blue (neutral) are not used, so no wire can be mistaken for either.

## How the board works

```
VIN (J1) ─── F1 ─ D1 ─┬─ VIN bus ───┬─ JP1 ─ F4 ─ LIGHT1+ ─ rooms 1-4, RGB 1, U1 COM
                        │            ├─ JP2 ─ F5 ─ LIGHT2+ ─ rooms 5-8, RGB 2, U2 COM
                        │            ├─ JP3 ──────── PIX1+ ─ pixel strip 1 (J13)
                        │            └─ JP4 ──────── PIX2+ ─ pixel strip 2 (J24)
                        D4 (TVS), R21/R22 VIN meter (GPIO7)
                        └─ U6 LM2596 ─ F2 ─ +5V bus ─┬─ D2 ─ ESP32 5V ─ ESP32 3.3 V regulator ─ 3.3 V rail
                                          D3 (TVS) ──┤                                          (PCA9685, OLED,
                                                     ├─ U3 74AHCT125                             thermistor, R1)
                                                     ├─ F3 ─ USB-C out (J22)
                                                     ├─ R23/R24 5 V meter (GPIO9)
                                                     └─ 5V side of JP1-JP4

ESP32 ─ I²C ─ PCA9685 ─ 4 ribbons ─ U1, U2 TBD62003APG ─ room lights and RGB strips
ESP32 ─ GPIO38 ─ U3 ─ R3 ─ pixel data 1 (J13)
ESP32 ─ GPIO21 ─ U3 ─ R18 ─ pixel data 2 (J24)
Wall switches ─ R10-R17 ─ ESP32 GPIOs
```

- The **ESP32-S3** runs the firmware. It reads the wall switches and the thermistor, and drives the PCA9685, the OLED and the two pixel strips.
- The **PCA9685** makes 16 PWM signals at 1 kHz. Channels 0-7 dim the rooms, 8-13 the RGB strips, 14-15 are spare.
- Two **TBD62003APG** driver chips switch each light's negative wire to ground in step with its PWM signal. The lights' positive wire stays on LIGHT+. Each channel handles up to 0.5 A: **6 W per light at 12 V, 12 W at 24 V**. The older ULN2003A fits the same sockets but runs hotter; with it, keep each channel under about 250 mA (3 W).
- **Jumpers JP1-JP4** choose VIN or 5 V for each light bank and each pixel strip.
- Two **meters** measure the 5 V buck module's input (VIN, on GPIO7) and output (5 V, on GPIO9).

## Modules

| Ref | Module | How it fits | Notes |
|---|---|---|---|
| U4 | Freenove ESP32-S3-WROOM (N8R8), 57 × 28 mm, 2 × 20 pins, rows 25.4 mm apart | Two 1×20 female headers | USB-C sockets face the right edge for flashing |
| U5 | PCA9685 16-channel PWM module (Adafruit layout) | 4 × M3 standoffs, 55.9 × 19 mm; connected by ribbons | Channel 0 at the right end. Its V+ terminal is not used |
| U6 | LM2596 adjustable buck module, 45 × 23 mm | Pads soldered through; 2 × M3 standoffs | **Set to 5.0 V before fitting.** IN end toward J1 |
| U1, U2 | TBD62003APG (or ULN2003A) | DIP-16 sockets | Notch toward the left |
| U3 | 74AHCT125 | DIP-14 socket | Must be the **AHCT** type (5 V supply, 3.3 V-compatible inputs) |

## Connectors

### J1: power input, 12-24 V (5.08 mm pluggable terminal, left edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | +VIN | Supply positive, 12-24 V. Goes through F1 and D1 to the VIN bus |
| 2 | GND | Supply negative, the board's ground |

### J3-J10: room connectors (JST-XH 4-pin, top edge)

One cable per room carries the light and the wall switch.

| Pin | Signal | What it does |
|---|---|---|
| 1 | LIGHT+ | Light positive: VIN or 5 V (set by JP1 or JP2), through F4 or F5 |
| 2 | LIGHT− | Light negative. The driver chip switches it to ground; PWM sets the brightness |
| 3 | GND | Ground for the wall switch |
| 4 | SW | Wall switch. The button shorts it to pin 3. Goes through a 4.7 kΩ resistor to the ESP32 |

Pin 1 (power) sits away from pins 3-4, so a slipped crimp can only turn a light on; it cannot short the supply.

| Connector | Room | PCA channel | Driver pins (in / out) | Switch GPIO | Resistor | Bank |
|---|---|---|---|---|---|---|
| J3 | 1 | 0 | U1 1 / 16 | GPIO11 | R10 | 1 |
| J4 | 2 | 1 | U1 2 / 15 | GPIO12 | R11 | 1 |
| J5 | 3 | 2 | U1 3 / 14 | GPIO13 | R12 | 1 |
| J6 | 4 | 3 | U1 4 / 13 | GPIO14 | R13 | 1 |
| J7 | 5 | 4 | U2 1 / 16 | GPIO15 | R14 | 2 |
| J8 | 6 | 5 | U2 2 / 15 | GPIO16 | R15 | 2 |
| J9 | 7 | 6 | U2 3 / 14 | GPIO17 | R16 | 2 |
| J10 | 8 | 7 | U2 4 / 13 | GPIO18 | R17 | 2 |

Top-edge order, left to right: rooms 1-4, RGB 1, rooms 5-8, RGB 2, pixels 1, pixels 2, thermistor, OLED.

### J17, J18: RGB strips (JST-XH 4-pin, top edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | LIGHT+ | Strip positive (its bank's LIGHT+) |
| 2 | R− | Red return, switched by the driver |
| 3 | G− | Green return |
| 4 | B− | Blue return |

| Connector | Strip | PCA channels (R, G, B) | Driver pins (in / out) |
|---|---|---|---|
| J17 | RGB 1 | 8, 9, 10 | U1 5-7 / 12-10 |
| J18 | RGB 2 | 11, 12, 13 | U2 5-7 / 12-10 |

**Common-anode strips only** (pads marked 12V or 24V, R, G, B; match the strip to the input on the VIN setting). Keep each colour under 0.5 A (6 W at 12 V, 12 W at 24 V), or about 250 mA with a ULN2003A. **Pin 3 is not ground here**, unlike the room connectors.

### J13, J24: addressable pixel strips (JST-XH 3-pin, top edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | PIXn+ | Strip supply, VIN or 5 V, set by the strip's own jumper. A 330 µF capacitor absorbs the switch-on surge |
| 2 | DIN | Data, lifted to 5 V by U3, through a 330 Ω resistor |
| 3 | GND | Ground |

| Connector | Strip | Data | Jumper | Capacitor | 330 Ω | Supply divider |
|---|---|---|---|---|---|---|
| J13 | Pixels 1 | GPIO38 → U3 buffer 1 | JP3 | C4 | R3 | R4 / R5 → GPIO8 |
| J24 | Pixels 2 | GPIO21 → U3 buffer 2 | JP4 | C9 | R18 | R19 / R20 → GPIO6 |

Each divider lets the firmware tell 5 V, 12 V, 24 V and no jumper apart for its strip. The strips can be different types (one 5 V, one on VIN).


### J11: thermostat OLED (JST-XH 4-pin, top edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | GND | Ground |
| 2 | VCC | 3.3 V. **3.3 V only** |
| 3 | SCL | I²C clock (GPIO2), shared with the PCA9685 |
| 4 | SDA | I²C data (GPIO1), shared with the PCA9685 |

For a 0.91" SSD1306 OLED, 128 × 32, address 0x3C.

### J12: thermistor (JST-XH 2-pin, top edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | TEMP | Junction of R2 (100 kΩ to 3.3 V) and the thermistor; read on GPIO10 |
| 2 | GND | Thermistor low side |

For a 100 kΩ NTC thermistor, B = 3950: the common 3D-printer type, which usually comes with a JST-XH 2-pin plug that fits J12. Thermistors have no polarity.

### J14: PCA9685 control ribbon (1×5 header, beside the module)

| Pin | Signal | What it does |
|---|---|---|
| 5 (top) | VCC | 3.3 V for the PCA9685 chip |
| 4 | SDA | I²C data, GPIO1 |
| 3 | SCL | I²C clock, GPIO2 |
| 2 | OE | Output enable, GPIO42. Active low. R1 (10 kΩ) pulls it high, so all lights stay off until the firmware runs |
| 1 (bottom) | GND | Ground |

Same order as the module's own header, so a straight 5-wire ribbon fits. The module's **V+** terminal stays empty.

### J15, J16, J19, J20: PWM channel ribbons (1×4 headers, above the module)

Each takes a 4-wire ribbon from one group of the module's PWM pins (the yellow row). Pin 1 (left) is the group's highest channel, matching the module's right-to-left numbering.

| Header | Channels | Goes to |
|---|---|---|
| J15 | 0-3 | U1 IN1-IN4 (rooms 1-4) |
| J16 | 4-7 | U2 IN1-IN4 (rooms 5-8) |
| J19 | 8-11 | U1 IN5-IN7 (RGB 1), U2 IN5 (RGB 2 red) |
| J20 | 12-15 | U2 IN6-IN7 (RGB 2 green, blue); 14-15 spare |

### J21: spare GPIO (1×10 header, right edge)

| Pin | Signal | Notes |
|---|---|---|
| 1 | 3V3 | |
| 2 | GND | |
| 3 | SDA (GPIO1) | I²C bus, for extra sensors |
| 4 | SCL (GPIO2) | |
| 5-6 | GPIO39, 47 | General purpose |
| 7 | TX (GPIO43) | Shared with the USB serial port used for flashing |
| 8 | RX (GPIO44) | |
| 9 | GND | |
| 10 | 5V | ESP32's 5 V (after D2), power only |

All signals are 3.3 V logic. Every analog pin that works with Wi-Fi on (GPIO1-10) is in use: GPIO1 and 2 carry I²C, GPIO4 and 5 read the light-bank supplies, GPIO8 and 6 the pixel supplies, GPIO7 and 9 the input and 5 V meters, GPIO10 the thermistor. For more analog inputs, add an I²C ADC (such as an ADS1115) on SDA/SCL. Left off on purpose: boot pins (0, 3, 45, 46), USB (19, 20), PSRAM (35-37) and the on-board LED (48).

### J22: USB-C power out (1×4 header, right edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | G | Ground |
| 2 | D+ | Not connected |
| 3 | D− | Not connected |
| 4 | V | 5 V through F3 (1 A) |

An XN005 USB-C socket breakout solders onto this header with its socket facing out of the board edge. It powers the [touch remote](remote.md).

### J23: RS-485 (1×4 header, right edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | 3V3 | Module supply |
| 2 | TX | GPIO40 (UART1 transmit) |
| 3 | RX | GPIO41 (UART1 receive) |
| 4 | GND | Ground |

For a 3.3 V, automatic-direction TTL-to-RS-485 module (header VCC, TXD, RXD, GND), mounted off-board on a short 4-wire lead. Reserved for a future wired link; v0.9 firmware does not use it.

## Jumpers

Fit a shunt on two adjacent pins. **Set them before connecting lights.** The firmware's [light guard](firmware.md#light-guard) keeps lights rated below their bank's supply switched off, but can't undo damage already done. 5 V lights on the VIN setting are destroyed, and so are 12 V lights on VIN with a 24 V supply.

| Jumper | Chooses the supply for | VIN side | 5V side |
|---|---|---|---|
| JP1 | Rooms 1-4 and RGB 1 (LIGHT1+) | Lights and strips made for the input voltage | 5 V lights |
| JP2 | Rooms 5-8 and RGB 2 (LIGHT2+) | as JP1 | as JP1 |
| JP3 | Pixel strip 1 (PIX1+) | WS2815, WS2814 (12 V input); 24 V strips (24 V input) | WS2812B, SK6812 |
| JP4 | Pixel strip 2 (PIX2+) | as JP3 | as JP3 |

The firmware measures all four supplies (after F4 and F5 for the banks) and shows the setting in Home Assistant, so a missing jumper or a tripped bank fuse is easy to spot.

## Protection

| Ref | Part | Protects against |
|---|---|---|
| F1 | 4 A polyfuse, 30 V | Any short on the board or in the house wiring |
| D1 | SB540 Schottky (5 A) | A supply connected backwards (costs about 0.4 V) |
| D4 | 1.5KE30A TVS (25.6 V stand-off) | Voltage spikes on the input, at 12 V or 24 V |
| F2 + D3 | 2 A polyfuse + SA5.0A TVS | U6 set too high: D3 conducts above about 6 V and F2 trips |
| D2 | SS34 Schottky | The board's 5 V feeding back into a computer on the ESP32's USB-C |
| F3 | 1 A polyfuse | A short on the USB-C power-out cable |
| F4, F5 | 2 A polyfuse each, 30 V | A short in a light bank's wiring (also the bank's limit: 24 W at 12 V, 48 W at 24 V) |
| R10-R17 | 4.7 kΩ (any 3.3-10 kΩ) | VIN reaching a switch wire (limits it to about 2 mA at 12 V, 4 mA at 24 V) and static |
| R1 | 10 kΩ | Lights flashing on at power-up before the firmware runs |
| R4 + R5, R19 + R20 | 100 kΩ / 10 kΩ dividers to GPIO8, GPIO6 | A pixel strip overloading the 5 V supply, or a strip on a higher voltage than it is made for: the firmware measures JP3's and JP4's settings, caps each strip and switches a mismatched one off |
| R6 + R7, R8 + R9 | 100 kΩ / 10 kΩ dividers to GPIO4, GPIO5 | Silent faults: each bank's supply is measured after its fuse, so a missing JP1/JP2 or a tripped F4/F5 shows in Home Assistant |
| R21 + R22, R23 + R24 | 100 kΩ / 10 kΩ and 22 kΩ / 10 kΩ meters to GPIO7, GPIO9 | Unnoticed supply problems: the input voltage and the 5 V module's output are shown in Home Assistant, and a 5 V rail below 4.6 V or above 5.4 V is flagged |
| Driver COM | Internal diodes | Switch-off spikes from the lights |

## Current budget

| Supply | Limit | Shared by |
|---|---|---|
| VIN input | 4 A (F1): 48 W at 12 V, 96 W at 24 V | Everything |
| Each light bank | 2 A (F4 / F5): 24 W at 12 V, 48 W at 24 V | 4 rooms + 1 RGB strip |
| Each driver channel | 0.5 A: 6 W at 12 V, 12 W at 24 V (TBD62003APG); about 250 mA with a ULN2003A | One room or one colour |

With every channel of a driver near 0.5 A at once, the chip runs hot. About 3-4 W per room is a comfortable everyday level, leaving 6 W for one or two brighter rooms. A bank's total stays under 2 A whatever the mix.
| 5 V bus | about 2 A (LM2596, F2) | ESP32 (about 0.3 A), USB-C out (up to 1 A), 5 V pixel strips, 5 V lights |

The firmware measures each strip's supply and caps its channels so the whole strip at full white stays inside its budget. The defaults split the spare 5 V (about 1.2 A) evenly: 600 mA per strip on 5 V, 750 mA on VIN. With 30 SK6812 pixels per strip on 5 V that is 25 %; give one strip more if the other is unused. Use a strip on VIN for long runs. See [firmware.md](firmware.md#pixel-supply-and-current-limit).

## Parts list

For ordering, the same parts are in a spreadsheet with example manufacturer part numbers: [`carrier_v0.9_bom.csv`](../hardware/carrier-board/fabrication/carrier_v0.9_bom.csv). It's generated from the board file by `kicad/make_bom.py`, which checks that every part on the board is listed.

| Ref | Value | Package | Qty |
|---|---|---|---|
| U4 | Freenove ESP32-S3-WROOM N8R8 | 2 × 1×20 female header 2.54 mm | 1 |
| U5 | PCA9685 16-channel PWM module | 4 × M3 standoffs + screws | 1 |
| U6 | LM2596 buck module, set to 5.0 V | 2 × M3 standoffs | 1 |
| U1, U2 | TBD62003APG (ULN2003A fits, at lower current) | DIP-16 + socket | 2 |
| U3 | 74AHCT125 | DIP-14 + socket | 1 |
| J1 | Pluggable terminal, 2-pin, 5.08 mm (Phoenix MSTBA or compatible) | through-hole | 1 |
| J13, J24 | JST-XH 3-pin vertical (B3B-XH-A) | through-hole | 2 |
| J3-J11, J17, J18 | JST-XH 4-pin vertical (B4B-XH-A) | through-hole | 11 |
| J12 | JST-XH 2-pin vertical (B2B-XH-A) | through-hole | 1 |
| J14 | Pin header 1×5, 2.54 mm | through-hole | 1 |
| J15, J16, J19, J20, J22, J23 | Pin header 1×4, 2.54 mm | through-hole | 6 |
| J21 | Pin header 1×10, 2.54 mm | through-hole | 1 |
| JP1-JP4 | Pin header 1×3 + shunt | through-hole | 4 |
| F1 | Polyfuse 4 A hold, **30 V** (Bourns MF-R400 or similar, 5.1 mm leads) | radial | 1 |
| F2 | Polyfuse 2 A, 16 V or more (MF-RHT200; on 5 V) | radial | 1 |
| F3 | Polyfuse 1 A (MF-RHT100) | radial | 1 |
| F4, F5 | Polyfuse 2 A hold, **30 V** (Bourns MF-R200 or similar, 5.1 mm leads) | radial | 2 |
| D1 | SB540 (5 A, 40 V Schottky) | DO-201AD | 1 |
| D2 | SS34 | SMA | 1 |
| D3 | SA5.0A | DO-15 | 1 |
| D4 | 1.5KE30A (or SA26A) | DO-201 | 1 |
| C1, C2 | 1000 µF 25 V electrolytic | radial 10 mm | 2 |
| C3 | 470 µF 16 V electrolytic | radial 8 mm | 1 |
| C4, C9 | 330 µF **35 V** electrolytic | radial 8 mm | 2 |
| C5-C8 | 100 nF ceramic, 50 V | disc, 5 mm | 4 |
| R1 | 10 kΩ | axial | 1 |
| R2 | 100 kΩ | axial | 1 |
| R3 | 330 Ω | axial | 1 |
| R18 | 330 Ω | axial, flat | 1 |
| R4, R19 | 100 kΩ | axial, flat | 2 |
| R5, R20 | 10 kΩ | axial, flat | 2 |
| R6, R8 | 100 kΩ | axial, flat, 7.62 mm pitch | 2 |
| R7, R9 | 10 kΩ | axial, flat, 7.62 mm pitch | 2 |
| R10-R17 | 4.7 kΩ (any 3.3-10 kΩ) | axial, flat | 8 |
| R21 | 100 kΩ | axial, flat | 1 |
| R22, R24 | 10 kΩ | axial, flat | 2 |
| R23 | 22 kΩ | axial, flat | 1 |
| | 4-wire ribbon (×4) and 5-wire ribbon (×1), female-female | | 5 |
| | XN005 USB-C socket breakout (for J22) | | 1 |

**Bypass capacitors:** C5 and C6 sit on LIGHT1+ and LIGHT2+ beside the drivers, C7 on U3's 5 V supply, C8 on the 5 V bus.

## Design files

The board is generated by scripts, so every change is repeatable. Run them with KiCad 10's own Python (`/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3` on macOS):

| Script | What it does |
|---|---|
| `kicad/build_carrier.py` | Places every part, assigns every connection and draws the silkscreen |
| `kicad/route_carrier.py` | Sets the track widths (1.8 mm input, 1.0 mm power, 0.6 mm lights and ground, 0.3 mm signals), routes with the [Freerouting](https://github.com/freerouting/freerouting) CLI and pours ground on both layers |
| `kicad/check_carrier.py` | Checks every pad's connection against the firmware's pin map, the chip pinouts, polarity and rail separation (238 checks) |
| `kicad/paper_test.py` | Writes the 1:1 paper-test PDF |
| `kicad/trace_map.py` | Draws the colour-coded trace maps below |
| `kicad/make_bom.py` | Writes the bill of materials (`fabrication/carrier_v0.9_bom.csv`) from the board file |

KiCad's design-rule check passes with no errors. The only warnings are cosmetic: a few ground pads with fewer pour spokes than KiCad prefers (traces also connect them).

No track or via comes within 3.5 mm of the PCA9685 and LM2596 standoff holes, so a metal standoff or washer can't short one through a scratched solder mask (keepouts set in `build_carrier.py`).

### Trace maps

Every track, coloured by what it carries (the same colours as the wiring drawings), at its real width. The ground pour on both layers is left out so the ground tracks show.

![Front copper](img/traces_top.svg)

![Back copper](img/traces_bottom.svg)

