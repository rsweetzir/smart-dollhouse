# Hardware: carrier board v0.91

> Part references are numbered by position (left to right, top to bottom in each column) from v0.91. For a v0.9 board, use the docs at the [`v0.9` tag](https://github.com/rsweetzir/smart-dollhouse/tree/v0.9).

The carrier board holds plug-in modules and through-hole parts. Every connection to the house leaves from the **top edge**; only the power input (J1) is on the left edge. Every part is through-hole: nothing is surface-mount.

- **Size:** 198 × 100 mm, 2 layers, 1.6 mm, ground poured on both sides
- **Mounting:** 4 × M3 holes in the corners
- **Input:** 12-24 V DC (VIN), up to 4 A (F1). A 12 V or 24 V supply of 5 A is a good match. Lights and strips on the VIN setting get the input voltage, so choose them for it
- **Silkscreen:** *Dollhouse Lighting Controller - 30th Anniversary Edition / Designed with love for KSG by JRS ♥ / CERN-OHL-S-2.0 - December 28th, 2026*, and **v0.91** in the bottom-left corner

![Carrier board v0.91](img/carrier_v0.91_front.png)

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
VIN (J1) ─ F1 ─ D2 ─R12┬─ VIN bus ───┬─ JP1 ─ F3 ─ LIGHT1+ ─ rooms 1-4, RGB 1, U2 COM
                        │            ├─ JP2 ─ F4 ─ LIGHT2+ ─ rooms 5-8, RGB 2, U4 COM
                        │            ├─ JP5 ──────── PIX1+ ─ pixel strip 1 (J18)
                        │            └─ JP6 ──────── PIX2+ ─ pixel strip 2 (J20)
                        D3 (TVS), R3/R4 VIN meter (GPIO7), J5 INA226 across R12 (option)
                        └─ U1 LM2596 ─ F2 ─ +5V bus ─┬─ D4 ─ ESP32 5V ─ ESP32 3.3 V regulator ─ 3.3 V rail
                                          D1 (TVS) ──┤                                          (PCA9685, OLED,
                                                     ├─ U6 74AHCT125                             thermistor, R18)
                                                     ├─ F5 ─ USB-C out (J26)
                                                     ├─ R8/R9 5 V meter (GPIO9)
                                                     └─ 5V side of JP1, JP2, JP5, JP6

ESP32 ─ I²C ─ PCA9685 ─ 4 ribbons ─ U2, U4 TBD62003APG ─ room lights and RGB strips
ESP32 ─ GPIO38 ─ U6 ─ R23 ─ pixel data 1 (J18)
ESP32 ─ GPIO21 ─ U6 ─ R24 ─ pixel data 2 (J20)
ESP32 ─ GPIO39 ─ JP3 ─ U6 ─ R25 ─ pixel data 3 (J19), on pixel 1's supply
ESP32 ─ GPIO47 ─ JP4 ─ U6 ─ R26 ─ pixel data 4 (J21), on pixel 2's supply
Wall switches ─ R1, R2, R5-R7, R10, R11, R13 ─ ESP32 GPIOs
```

- The **ESP32-S3** runs the firmware. It reads the wall switches and the thermistor, and drives the PCA9685, the OLED and the two pixel strips.
- The **PCA9685** makes 16 PWM signals at 1 kHz. Channels 0-7 dim the rooms, 8-13 the RGB strips, 14-15 are spare.
- Two **TBD62003APG** driver chips switch each light's negative wire to ground in step with its PWM signal. The lights' positive wire stays on LIGHT+. Each channel handles up to 0.5 A: **6 W per light at 12 V, 12 W at 24 V**. The older ULN2003A fits the same sockets but runs hotter; with it, keep each channel under about 250 mA (3 W).
- **Jumpers JP1, JP2, JP5, JP6** choose VIN or 5 V for each light bank and each pixel strip.
- Two **meters** measure the 5 V buck module's input (VIN, on GPIO7) and output (5 V, on GPIO9).

## Modules

| Ref | Module | How it fits | Notes |
|---|---|---|---|
| U5 | Freenove ESP32-S3-WROOM (N8R8), 57 × 28 mm, 2 × 20 pins, rows 25.4 mm apart | Two 1×20 female headers | USB-C sockets face the right edge for flashing |
| U3 | PCA9685 16-channel PWM module (Adafruit layout) | 4 × M3 standoffs, 55.9 × 19 mm; connected by ribbons | Channel 0 at the right end. Its V+ terminal is not used |
| U1 | LM2596 adjustable buck module, 45 × 23 mm | Pads soldered through; 2 × M3 standoffs | **Set to 5.0 V before fitting.** IN end toward J1 |
| U2, U4 | TBD62003APG (or ULN2003A) | DIP-16 sockets | Notch toward the left |
| U6 | 74AHCT125 | DIP-14 socket | Must be the **AHCT** type (5 V supply, 3.3 V-compatible inputs) |

## Connectors

### J1: power input, 12-24 V (5.08 mm pluggable terminal, left edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | +VIN | Supply positive, 12-24 V. Goes through F1, D2 and the shunt R12 to the VIN bus |
| 2 | GND | Supply negative, the board's ground |

### J2, J3, J4, J6, J10, J12, J14, J15: room connectors (JST-XH 4-pin, top edge)

One cable per room carries the light and the wall switch.

| Pin | Signal | What it does |
|---|---|---|
| 1 | LIGHT+ | Light positive: VIN or 5 V (set by JP1 or JP2), through F3 or F4 |
| 2 | LIGHT− | Light negative. The driver chip switches it to ground; PWM sets the brightness |
| 3 | GND | Ground for the wall switch |
| 4 | SW | Wall switch. The button shorts it to pin 3. Goes through a 4.7 kΩ resistor to the ESP32 |

Pin 1 (power) sits away from pins 3-4, so a slipped crimp can only turn a light on; it cannot short the supply.

| Connector | Room | PCA channel | Driver pins (in / out) | Switch GPIO | Resistor | Bank |
|---|---|---|---|---|---|---|
| J2 | 1 | 0 | U2 1 / 16 | GPIO11 | R1 | 1 |
| J3 | 2 | 1 | U2 2 / 15 | GPIO12 | R2 | 1 |
| J4 | 3 | 2 | U2 3 / 14 | GPIO13 | R5 | 1 |
| J6 | 4 | 3 | U2 4 / 13 | GPIO14 | R6 | 1 |
| J10 | 5 | 4 | U4 1 / 16 | GPIO15 | R7 | 2 |
| J12 | 6 | 5 | U4 2 / 15 | GPIO16 | R10 | 2 |
| J14 | 7 | 6 | U4 3 / 14 | GPIO17 | R11 | 2 |
| J15 | 8 | 7 | U4 4 / 13 | GPIO18 | R13 | 2 |

Top-edge order, left to right: rooms 1-4, RGB 1, rooms 5-8, RGB 2, pixels 1, pixels 2, thermistor, OLED.

### J5: optional INA226 module (1×8 socket, below D2 and R12)

For the input voltage, the whole board's current and its power, read over I²C. R12, a 0.01 Ω through-hole shunt, sits in the VIN line after D2 and always carries the board's current. J5 reads the voltage across it through two sense tracks that start at small copper tabs joined to R12's own lead pads, so the copper carrying the current adds nothing to the reading. Without a module the board works the same.

| Pin | Signal | Notes |
|---|---|---|
| 1 | VCC | 3.3 V |
| 2 | GND | |
| 3 | SDA (GPIO1) | The PCA9685's I²C bus |
| 4 | SCL (GPIO2) | |
| 5 | ALE | Not connected |
| 6 | VBS | VIN at the shunt: the bus voltage |
| 7 | IN− | R12, VIN side |
| 8 | IN+ | R12, D2 side |

- **Module:** an INA226 board with this pin order (CJMCU-226, GY-INA226). It lies flat, components up, over D2 and R12, its pins down into J5 and its pin labels matching the silkscreen. Two M2.5 × 11 mm standoffs in its outer holes (the board's H3, H4) hold it, so the board can be mounted upside down. The hole positions are estimated from the module's pin pitch: check them against your module before ordering.
- **Remove the module's own shunt** (the 0.1 Ω part marked R100) before fitting. Left on, it carries part of the current through the socket contacts and the readings come out wrong.
- **Address 0x41:** bridge the module's A0 pad to VCC. Its default, 0x40, is the PCA9685's.
- **Range:** about 8 A (81.92 mV across 0.01 Ω); F1 limits the board to 4 A. At 4 A the shunt drops 40 mV.
- **Firmware:** uncomment the `vin_current` package in `dollhouse.yaml` ([Firmware](firmware.md#supply-meters)).

### J7, J17: RGB strips (JST-XH 4-pin, top edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | LIGHT+ | Strip positive (its bank's LIGHT+) |
| 2 | R− | Red return, switched by the driver |
| 3 | G− | Green return |
| 4 | B− | Blue return |

| Connector | Strip | PCA channels (R, G, B) | Driver pins (in / out) |
|---|---|---|---|
| J7 | RGB 1 | 8, 9, 10 | U2 5-7 / 12-10 |
| J17 | RGB 2 | 11, 12, 13 | U4 5-7 / 12-10 |

**Common-anode strips only** (pads marked 12V or 24V, R, G, B; match the strip to the input on the VIN setting). Keep each colour under 0.5 A (6 W at 12 V, 12 W at 24 V), or about 250 mA with a ULN2003A. **Pin 3 is not ground here**, unlike the room connectors.

### J18, J20: addressable pixel strips (JST-XH 3-pin, top edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | PIXn+ | Strip supply, VIN or 5 V, set by the strip's own jumper. A 330 µF capacitor absorbs the switch-on surge |
| 2 | DIN | Data, lifted to 5 V by U6, through a 330 Ω resistor |
| 3 | GND | Ground |

| Connector | Strip | Data | Jumper | Capacitor | 330 Ω | Supply divider |
|---|---|---|---|---|---|---|
| J18 | Pixels 1 | GPIO38 → U6 buffer 1 | JP5 | C6 | R23 | R28 / R29 → GPIO8 |
| J20 | Pixels 2 | GPIO21 → U6 buffer 2 | JP6 | C8 | R24 | R30 / R31 → GPIO6 |

Each divider lets the firmware tell 5 V, 12 V, 24 V and no jumper apart for its strip. The strips can be different types (one 5 V, one on VIN).

### J19, J21: pixel strips 3 and 4 (new in v0.91)

Two more strips, driven by U6's buffers 3 and 4 (unused on v0.9).

| Connector | Strip | Data | Enable | Pull-down | 330 Ω | Supply |
|---|---|---|---|---|---|---|
| J19 (below J18) | Pixels 3 | GPIO39 → JP3 → U6 buffer 3 | JP8 | R19 | R25 | Shared with pixels 1 (JP5, C6, R28 / R29) |
| J21 (below J20) | Pixels 4 | GPIO47 → JP4 → U6 buffer 4 | JP7 | R20 | R26 | Shared with pixels 2 (JP6, C8, R30 / R31) |

- **Enable jumpers JP7 (pixels 4) and JP8 (pixels 3)** sit beside the buffer's OE pins, labelled ON (GND), PIX4 / PIX3, OFF (5V). A 10 kΩ pull-up (R22, R21) holds OE high, so **no shunt = off**: fit a shunt on ON only for a strip in use. The two 5V pins face each other, so a shunt across the gap joins 5V to 5V.
- **Data jumpers JP3, JP4** ("connect to enable pixels 3 / 4") link the spare GPIO39 / GPIO47 to the buffer input. With no shunt, the 10 kΩ pull-down holds the input low, so the buffer never floats. GPIO39 and GPIO47 stay on J24 too: leave the shunt off to use them there.
- **Shared supply:** strips 3 and 4 run at their partner's voltage and share its current budget.
- **Firmware:** uncomment `pixels3` / `pixels4` in `dollhouse.yaml` ([Firmware: pixel strips 3 and 4](firmware.md#pixel-strips-3-and-4-v091-board)).
- With both shunts off, the board behaves exactly like v0.9.

### J23: thermostat OLED (JST-XH 4-pin, top edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | GND | Ground |
| 2 | VCC | 3.3 V. **3.3 V only** |
| 3 | SCL | I²C clock (GPIO2), shared with the PCA9685 |
| 4 | SDA | I²C data (GPIO1), shared with the PCA9685 |

For a 0.91" SSD1306 OLED, 128 × 32, address 0x3C.

### J22: thermistor (JST-XH 2-pin, top edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | TEMP | Junction of R27 (100 kΩ to 3.3 V) and the thermistor; read on GPIO10 |
| 2 | GND | Thermistor low side |

For a 100 kΩ NTC thermistor, B = 3950: the common 3D-printer type, which usually comes with a JST-XH 2-pin plug that fits J22. Thermistors have no polarity.

### J16: PCA9685 control ribbon (1×5 header, beside the module)

| Pin | Signal | What it does |
|---|---|---|
| 5 (top) | VCC | 3.3 V for the PCA9685 chip |
| 4 | SDA | I²C data, GPIO1 |
| 3 | SCL | I²C clock, GPIO2 |
| 2 | OE | Output enable, GPIO42. Active low. R18 (10 kΩ) pulls it high, so all lights stay off until the firmware runs |
| 1 (bottom) | GND | Ground |

Same order as the module's own header, so a straight 5-wire ribbon fits. The module's **V+** terminal stays empty.

### J8, J9, J11, J13: PWM channel ribbons (1×4 headers, above the module)

Each takes a 4-wire ribbon from one group of the module's PWM pins (the yellow row). Pin 1 (left) is the group's highest channel, matching the module's right-to-left numbering.

| Header | Channels | Goes to |
|---|---|---|
| J13 | 0-3 | U2 IN1-IN4 (rooms 1-4) |
| J11 | 4-7 | U4 IN1-IN4 (rooms 5-8) |
| J9 | 8-11 | U2 IN5-IN7 (RGB 1), U4 IN5 (RGB 2 red) |
| J8 | 12-15 | U4 IN6-IN7 (RGB 2 green, blue); 14-15 spare |

### J24: spare GPIO (1×10 header, right edge)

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
| 10 | 5V | ESP32's 5 V (after D4), power only: up to about 0.5 A |

All signals are 3.3 V logic. Every analog pin that works with Wi-Fi on (GPIO1-10) is in use: GPIO1 and 2 carry I²C, GPIO4 and 5 read the light-bank supplies, GPIO8 and 6 the pixel supplies, GPIO7 and 9 the input and 5 V meters, GPIO10 the thermistor. For more analog inputs, add an I²C ADC (such as an ADS1115) on SDA/SCL. Left off on purpose: boot pins (0, 3, 45, 46), USB (19, 20), PSRAM (35-37) and the on-board LED (48).

### J26: USB-C power out (1×4 header, right edge)

| Pin | Signal | What it does |
|---|---|---|
| 1 | G | Ground |
| 2 | D+ | Not connected |
| 3 | D− | Not connected |
| 4 | V | 5 V through F5 (1 A) |

An XN005 USB-C socket breakout solders onto this header with its socket facing out of the board edge. It powers the [touch remote](remote.md).

### J25: RS-485 (1×4 header, right edge)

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
| JP5 | Pixel strip 1 (PIX1+) | WS2815, WS2814 (12 V input); 24 V strips (24 V input) | WS2812B, SK6812 |
| JP6 | Pixel strip 2 (PIX2+) | as JP5 | as JP5 |

The firmware measures all four supplies (after F3 and F4 for the banks) and shows the setting in Home Assistant, so a missing jumper or a tripped bank fuse is easy to spot.

## Protection

| Ref | Part | Protects against |
|---|---|---|
| F1 | 4 A polyfuse, 30 V | Any short on the board or in the house wiring |
| D2 | SB540 Schottky (5 A) | A supply connected backwards (costs about 0.4 V) |
| D3 | P6KE30A TVS (600 W, 25.6 V stand-off) | Voltage spikes on the input, at 12 V or 24 V |
| F2 + D1 | 2 A polyfuse + SA5.0A TVS | U1 set too high: D1 conducts above about 6 V and F2 trips |
| D4 | 1N5819 Schottky | The board's 5 V feeding back into a computer on the ESP32's USB-C |
| F5 | 1 A polyfuse | A short on the USB-C power-out cable |
| F3, F4 | 2 A polyfuse each, 30 V | A short in a light bank's wiring (also the bank's limit: 24 W at 12 V, 48 W at 24 V) |
| R1, R2, R5-R7, R10, R11, R13 | 4.7 kΩ (any 3.3-10 kΩ) | VIN reaching a switch wire (limits it to about 2 mA at 12 V, 4 mA at 24 V) and static |
| R18 | 10 kΩ | Lights flashing on at power-up before the firmware runs |
| R28 + R29, R30 + R31 | 100 kΩ / 10 kΩ dividers to GPIO8, GPIO6 | A pixel strip overloading the 5 V supply, or a strip on a higher voltage than it is made for: the firmware measures JP5's and JP6's settings, caps each strip and switches a mismatched one off |
| R14 + R15, R16 + R17 | 100 kΩ / 10 kΩ dividers to GPIO4, GPIO5 | Silent faults: each bank's supply is measured after its fuse, so a missing JP1/JP2 or a tripped F3/F4 shows in Home Assistant |
| R3 + R4, R8 + R9 | 100 kΩ / 10 kΩ and 22 kΩ / 10 kΩ meters to GPIO7, GPIO9 | Unnoticed supply problems: the input voltage and the 5 V module's output are shown in Home Assistant, and a 5 V rail below 4.6 V or above 5.4 V is flagged |
| Driver COM | Internal diodes | Switch-off spikes from the lights |

## Current budget

| Supply | Limit | Shared by |
|---|---|---|
| VIN input | 4 A (F1): 48 W at 12 V, 96 W at 24 V | Everything |
| Each light bank | 2 A (F3 / F4): 24 W at 12 V, 48 W at 24 V | 4 rooms + 1 RGB strip |
| Each driver channel | 0.5 A: 6 W at 12 V, 12 W at 24 V (TBD62003APG); about 250 mA with a ULN2003A | One room or one colour |

With every channel of a driver near 0.5 A at once, the chip runs hot. About 3-4 W per room is a comfortable everyday level, leaving 6 W for one or two brighter rooms. A bank's total stays under 2 A whatever the mix.
| 5 V bus | about 2 A (LM2596, F2) | ESP32 (about 0.3 A), USB-C out (up to 1 A), 5 V pixel strips, 5 V lights |

The firmware measures each strip's supply and caps its channels so the whole strip at full white stays inside its budget. The defaults split the spare 5 V (about 1.2 A) evenly: 600 mA per strip on 5 V, 750 mA on VIN. With 30 SK6812 pixels per strip on 5 V that is 25 %; give one strip more if the other is unused. Use a strip on VIN for long runs. See [firmware.md](firmware.md#pixel-supply-and-current-limit).

## Parts list

For ordering, the same parts are in a spreadsheet with example manufacturer part numbers: [`carrier_v0.91_bom.csv`](../hardware/carrier-board/fabrication/carrier_v0.91_bom.csv) (v0.9: [`carrier_v0.9_bom.csv`](../hardware/carrier-board/fabrication/carrier_v0.9_bom.csv), with v0.9 references). It's generated from the board file by `kicad/make_bom.py`, which checks that every part on the board is listed.

| Ref | Value | Package | Qty |
|---|---|---|---|
| U1 | LM2596 buck module, set to 5.0 V | 2 × M3 standoffs | 1 |
| U2, U4 | TBD62003APG (ULN2003A fits, at lower current) | DIP-16 + socket | 2 |
| U3 | PCA9685 16-channel PWM module | 4 × M3 standoffs + screws | 1 |
| U5 | Freenove ESP32-S3-WROOM N8R8 | 2 × 1×20 female header 2.54 mm | 1 |
| U6 | 74AHCT125 | DIP-14 + socket | 1 |
| J1 | Pluggable terminal, 2-pin, 5.08 mm (Phoenix MSTBA or compatible) | through-hole | 1 |
| J2, J3, J4, J6, J7, J10, J12, J14, J15, J17, J23 | JST-XH 4-pin vertical (B4B-XH-A) | through-hole | 11 |
| J8, J9, J11, J13, J25, J26 | Pin header 1×4, 2.54 mm | through-hole | 6 |
| J16 | Pin header 1×5, 2.54 mm | through-hole | 1 |
| J18-J21 | JST-XH 3-pin vertical (B3B-XH-A) | through-hole | 4 |
| J22 | JST-XH 2-pin vertical (B2B-XH-A) | through-hole | 1 |
| J24 | Pin header 1×10, 2.54 mm | through-hole | 1 |
| J5 | Female socket 1×8, 2.54 mm (optional INA226) | through-hole | 1 |
| JP1, JP2, JP5-JP8 | Pin header 1×3 + shunt | through-hole | 6 |
| JP3, JP4 | Pin header 1×2 + shunt | through-hole | 2 |
| F1 | Polyfuse 4 A hold, **30 V** (Bourns MF-R400 or similar, 5.1 mm leads) | radial | 1 |
| F2 | Polyfuse 2 A, 16 V or more (MF-RHT200; on 5 V) | radial | 1 |
| F3, F4 | Polyfuse 2 A hold, **30 V** (Bourns MF-R200 or similar, 5.1 mm leads) | radial | 2 |
| F5 | Polyfuse 1 A (MF-RHT100) | radial | 1 |
| D1 | SA5.0A | DO-15 | 1 |
| D2 | SB540 (5 A, 40 V Schottky) | DO-201AD | 1 |
| D3 | P6KE30A (or SA26A) | DO-15 | 1 |
| D4 | 1N5819 (1 A, 40 V Schottky) | DO-41 | 1 |
| C1, C4, C5, C7 | 100 nF ceramic, 50 V | disc, 5 mm | 4 |
| C2, C3 | 1000 µF 25 V electrolytic | radial 10 mm | 2 |
| C6, C8 | 330 µF **35 V** electrolytic | radial 8 mm | 2 |
| C9 | 470 µF 16 V electrolytic | radial 8 mm | 1 |
| R1, R2, R5-R7, R10, R11, R13 | 4.7 kΩ (any 3.3-10 kΩ) | axial, flat, 7.62 mm pitch | 8 |
| R3 | 100 kΩ (VIN meter) | axial, flat, 7.62 mm pitch | 1 |
| R4, R9 | 10 kΩ (VIN and 5 V meters) | axial, flat, 7.62 mm pitch | 2 |
| R8 | 22 kΩ (5 V meter) | axial, flat, 7.62 mm pitch | 1 |
| R12 | 0.01 Ω 1 % 1 W current shunt (Vishay LVR01R0100FE70) | axial, flat, 15.24 mm pitch | 1 |
| H3, H4 | M2.5 holes for the INA226 module's standoffs (optional: 2 × M2.5 × 11 mm) | unplated | 2 |
| R14, R16 | 100 kΩ | axial, flat, 7.62 mm pitch | 2 |
| R15, R17 | 10 kΩ | axial, flat, 7.62 mm pitch | 2 |
| R18 | 10 kΩ (PCA9685 OE pull-up) | axial, flat | 1 |
| R19-R22 | 10 kΩ (pixel 3/4 pull-downs and pull-ups) | axial, flat, 7.62 mm pitch | 4 |
| R23-R26 | 330 Ω (pixel data 1-4) | axial, flat, 7.62 mm pitch | 4 |
| R27 | 100 kΩ (thermistor divider) | axial, flat | 1 |
| R28, R30 | 100 kΩ (pixel sense) | axial, flat | 2 |
| R29, R31 | 10 kΩ (pixel sense) | axial, flat | 2 |
| | 4-wire ribbon (×4) and 5-wire ribbon (×1), female-female | | 5 |
| | XN005 USB-C socket breakout (for J26) | | 1 |

**Bypass capacitors:** C4 and C5 sit on LIGHT1+ and LIGHT2+ beside the drivers, C7 on U6's 5 V supply, C1 on the 5 V bus.

## Design files

The board is generated by scripts, so every change is repeatable. Run them with KiCad 10's own Python (`/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3` on macOS):

| Script | What it does |
|---|---|
| `kicad/build_carrier.py` | Places every part, assigns every connection and draws the silkscreen |
| `kicad/route_carrier.py` | Sets the track widths (1.8 mm input, 1.0 mm power, 0.6 mm lights and ground, 0.3 mm signals), routes with the [Freerouting](https://github.com/freerouting/freerouting) CLI and pours ground on both layers |
| `kicad/check_carrier.py` | Checks every pad's connection against the firmware's pin map, the chip pinouts, polarity and rail separation (271 checks) |
| `kicad/paper_test.py` | Writes the 1:1 paper-test PDF |
| `kicad/trace_map.py` | Draws the colour-coded trace maps below |
| `kicad/make_bom.py` | Writes the bill of materials (`fabrication/carrier_v0.91_bom.csv`) from the board file |
| `kicad/make_gerbers.py` | Writes the Gerbers and drill files (`fabrication/gerbers/`) and zips them as `fabrication/carrier_v0.91_gerbers.zip` (plain `python3`) |

KiCad's design-rule check passes with no errors. The only warnings are cosmetic: a few ground pads with fewer pour spokes than KiCad prefers (traces also connect them).

No track or via comes within 3.5 mm of the PCA9685 and LM2596 standoff holes (3 mm of the INA226's), so a metal standoff or washer can't short one through a scratched solder mask (keepouts set in `build_carrier.py`).

### Trace maps

Every track, coloured by what it carries (the same colours as the wiring drawings), at its real width. The ground pour on both layers is left out so the ground tracks show.

![Front copper](img/traces_top.svg)

![Back copper](img/traces_bottom.svg)

