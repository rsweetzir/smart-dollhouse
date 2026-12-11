# Firmware

Both boards run [ESPHome](https://esphome.io) (2026.10 or later) on the ESP-IDF framework.

## Files

| File | What it is |
|---|---|
| `dollhouse.yaml` | **The controller.** Pin assignments for the carrier board, and the packages below |
| `dollhouse_common.yaml` | Shared logic: Wi-Fi, web server, I²C, PCA9685, the 8 zones, the 8 wall switches, "All off" |
| `dollhouse_aux_2rgb.yaml` | The two RGB strips on PCA channels 8-13 |
| `dollhouse_thermostat.yaml` | Thermistor, temperature, set point and the OLED thermostat display |
| `dollhouse_remote_link.yaml` | The controller's side of the link to the touch remote |
| `dollhouse_pixel_strip.yaml` | Pixel strip 1 or 2: supply check and current limit; included once per strip |
| `dollhouse_pixel_strip_shared.yaml` | Optional pixel strip 3 or 4 (v0.91 board): reads its partner's supply and shares its budget; commented out until fitted |
| `dollhouse_pixel_light.yaml` | One pixel strip's light and colour faders, used by both of the above |
| `dollhouse_bank_sense.yaml` | Measures one light bank's supply (JP1/JP2 setting, tripped fuse); included once per bank |
| `dollhouse_supply_meter.yaml` | The input (VIN) and 5 V meters on the buck module |
| `dollhouse_vin_current.yaml` | Optional: an INA226 module on J5 for input voltage, current and power (commented out in `dollhouse.yaml`) |
| `dollhouse_light_guard.yaml`, `dollhouse_guard.h` | The light guard: each light's rated voltage and brightness cap |
| `dollhouse_levels.h` | C++ helpers: per-channel colour levels, and the wall-switch hold-to-dim and double-click logic |
| `dollhouse_remote_s3.yaml` | **The touch remote** (see [remote.md](remote.md)) |
| `remote/` | The remote's touch and calibration code, and its house artwork (generated) |
| `web/` | The controller's custom web page: `src/app.js` and `dollhouse.css`, bundled by `build.py` |

No Wi-Fi credentials or other secrets are stored in any file.

## Building and flashing

```sh
cd firmware
python3 web/build.py                 # bundles the web page and these docs into web/dollhouse.js
esphome config dollhouse.yaml        # check the configuration
esphome run dollhouse.yaml           # compile and flash: USB the first time, then over Wi-Fi
```

The first flash goes over USB to the ESP32's **COM** USB-C socket. Afterwards, `esphome run` offers the network.

If the house drawing in `web/src/app.js` changes, rebuild the remote's artwork too:

```sh
python3 remote/build_remote_art.py
```

### First start

1. With no known Wi-Fi, the controller starts a hotspot called **Dollhouse Setup** (the remote: **Dollhouse Remote Setup**).
2. Join it from a phone; a page opens where you choose your network and enter its password.
3. The controller then joins your network as `smart-dollhouse.local`. Home Assistant finds it automatically.

## Pin assignments

Set as substitutions in `dollhouse.yaml`. [`check_carrier.py`](../hardware/carrier-board/kicad/check_carrier.py) reads them and checks the board against them.

| Substitution | Pin | Used for |
|---|---|---|
| `i2c_sda`, `i2c_scl` | GPIO1, GPIO2 | I²C bus (PCA9685 at 0x40, OLED at 0x3C), 400 kHz |
| `pca_oe` | GPIO42 | PCA9685 output enable (active low) |
| `pixel1_pin`, `pixel2_pin` | GPIO38, GPIO21 | Pixel data, through U6 buffers 1 and 2 |
| `pixel1_sense_pin`, `pixel2_sense_pin` | GPIO8, GPIO6 | Pixel supply dividers (R28/R29, R30/R31) |
| `bank1_sense_pin`, `bank2_sense_pin` | GPIO4, GPIO5 | Light-bank supply dividers (R14/R15, R16/R17) |
| `vin_sense_pin`, `v5_sense_pin` | GPIO7, GPIO9 | Input and 5 V meters (R3/R4, R8/R9) |
| `bank1_sense_ratio`, `bank2_sense_ratio`, `pixel1_sense_ratio`, `pixel2_sense_ratio`, `vin_sense_ratio` | 11.0 | Each divider's (top + bottom) / bottom: (100k + 10k) / 10k. Change it if you fit other resistor values |
| `v5_sense_ratio` | 3.2 | The 5 V meter: (22k + 10k) / 10k |
| `pixel3_pin`, `pixel4_pin` | GPIO39, GPIO47 | Pixel data for the optional strips 3 and 4, through JP3 / JP4 and U6 buffers 3 and 4 |
| `pixelN_num` | 30 | Pixel count of strip N (1-4) |
| `pixelN_chipset`, `pixelN_rgbw`, `pixelN_order` | SK6812, true, GRB | The strip type |
| `pixelN_supply` | 5V | The fitted strip's voltage: `5V`, `12V` or `24V` |
| `pixelN_max_ma` | 80 | One pixel at full white: SK6812 RGBW 80, WS2812B 60, WS2815 15 |
| `pixelN_budget_5v_ma`, `pixelN_budget_vin_ma` | 600, 750 | Strips 1 and 2: current allowed on 5 V and on VIN. Both share the 5 V spare (about 1200 mA), so keep the two 5 V budgets within it. Strip 3 shares strip 1's budget and strip 4 strip 2's: there are no separate budgets for 3 and 4 |
| `sw1` … `sw8` | GPIO11-18 | Wall switches 1-8 (internal pull-ups on). Digital-only pins, so the analog pins stay free |
| `z1_volts` … `z8_volts`, `rgb1_volts`, `rgb2_volts` | 12 | Each room light's and RGB strip's rated voltage: `5`, `12` or `24` ([light guard](#light-guard)) |
| `z1_max` … `z8_max`, `rgb1_max`, `rgb2_max` | 100 | Brightness cap in %: 100 % brightness drives the light at this duty |
| `thermistor_pin` | GPIO10 | Thermistor divider |
| `thermistor_fixed` | 100 kΩ | Value of R27 |
| `thermistor_nominal` | 100 kΩ | The thermistor's resistance at 25 °C (B 3950). For a 10 k NTC, set this and R27 to 10 kΩ |

PCA9685 channels: 0-7 zones 1-8; 8, 9, 10 RGB strip 1 (red, green, blue); 11, 12, 13 RGB strip 2; 14-15 spare. PWM frequency 1 kHz.

## Behaviour

### Wall switches

| Action | Result |
|---|---|
| Tap | Toggle the room |
| Double-click | Fade to 100 %, or to off if it is already at 100 % |
| Hold | Dim up or down while held, the opposite way to the last hold (up from off, down from full). 0 to 100 % takes about 2.5 s. A hold never switches the light off |

Switches are debounced (20 ms). The same gestures work on the web page's switch plates.

### Power-up

Every light starts **off**. R18 keeps the PCA9685's outputs disabled until the firmware has started, then the firmware enables them.

### Pixel supply and current limit

Every 0.5 s the controller measures each strip's supply (PIX1+ through R28/R29, PIX2+ through R30/R31) and compares it with that strip's `pixelN_supply`:

| Measured | `pixelN_supply` | Result |
|---|---|---|
| The same as `pixelN_supply` (5, 12 or 24 V) | | Normal. Limit from the 5 V budget, or the VIN budget for 12 V and 24 V |
| Lower than `pixelN_supply` | | Warning (strip will be dim) |
| Higher than `pixelN_supply` | | **Error:** the strip is switched off and the log says to unplug it and check its jumper (JP5 or JP6). A strip on too high a voltage is likely already damaged; the firmware can't prevent that |
| below 3.5 V | | "No supply": jumper missing or no input |

The measured supply is sorted into 5 V (3.5-8 V), 12 V (8-18 V) or 24 V (above 18 V).

The limit is the strip's budget divided by `pixelN_num × pixelN_max_ma`, applied to every colour channel. With the defaults (30 SK6812 pixels on 5 V, 600 mA) every channel tops out at 25 %, so each strip at full white draws about 0.6 A. With only one strip fitted, raise its 5 V budget to 1200. Single colours are limited the same way, which errs on the safe side.

### Pixel strips 3 and 4 (v0.91 board)

Strips 3 (J19, GPIO39) and 4 (J21, GPIO47) are optional. To use one:

1. **Board:** fit a shunt on its data jumper (JP3 for strip 3, JP4 for strip 4) and on its enable jumper at **ON** (JP8 for strip 3, JP7 for strip 4).
2. **Firmware:** in `dollhouse.yaml`, set the strip's `pixel3_…` or `pixel4_…` substitutions and uncomment its three `pixels3:` or `pixels4:` lines under `packages`.

Strip 3 runs on strip 1's supply (PIX1+, set by JP5) and strip 4 on strip 2's (JP6), so each must be made for its partner's voltage. It has no divider of its own: it reads its partner's supply and gets the same checks (a too-high supply switches it off). The partner's budget covers both strips: the limit is that budget divided by both strips' full-white current, `(pixel1_num × pixel1_max_ma) + (pixel3_num × pixel3_max_ma)`, and both strips get it. With the defaults (two 30-pixel SK6812 strips on 600 mA) each channel tops out at 12.5 %.

Each strip has 48 of the ESP32-S3's 192 RMT transmit symbols, so all four can run at once.

### Light-bank supplies

Every 0.5 s the controller also measures LIGHT1+ and LIGHT2+, after each bank's jumper and fuse. 5V, 12V (VIN) or 24V (VIN) shows the jumper setting; anything below 3.5 V means **No supply** (with no input, a couple of volts can leak back onto the rail): the jumper is missing, the input is off, or the bank's fuse (F3 or F4) has tripped on a short. The log names the bank and what to check. Nothing is switched off: the fuse has already done that.

### Light guard

Every room light and RGB strip has a rated voltage (`zN_volts`, `rgbN_volts`). Each time a bank's supply is measured, the controller compares it with the rating of every light on that bank:

| Bank supply | Result |
|---|---|
| Same as the rating | Normal |
| Lower (a 12 V light on the 5V setting) | Allowed; the log warns it will be dim or dark |
| Higher (12 V LEDs on VIN with a 24 V input, 5 V LEDs on VIN) | **Locked off:** its PWM outputs are held at zero, any attempt to switch it on is undone, and the log says why. It unlocks by itself once the supply matches |
| None yet (just started, no input, tripped fuse) | Locked until a supply is measured |

**Light guard** in Home Assistant shows OK, or which lights are locked or under-supplied. With LEDs, a lower PWM cap does not make a higher voltage safe: each pulse still drives the full voltage through the LED. The guard is a safeguard, not a guarantee: it reacts within about a second of a supply change, and an LED can be damaged in that moment, so set the jumpers before connecting lights.

`zN_max` and `rgbN_max` cap a light's brightness, for LEDs that are too bright at 1:12 scale. The web page, wall switches and Home Assistant still show 0-100 %; 100 % then means the cap.

### Supply meters

Every 0.5 s the controller measures the buck module's input (**Input supply**, VIN after D2, so about 0.4 V below the supply) and its output (**5V supply**). **5V supply status** reads OK between 4.6 V and 5.4 V, otherwise Low or High, and the log says what to check. Nothing is switched off: F2 and D1 protect the 5 V parts.

With an INA226 module on J5 ([Hardware: J5](hardware.md)), uncomment `vin_current` in `dollhouse.yaml`: it adds **Input voltage (INA226)**, **Input current** and **Input power**, the whole board's draw, every second at address 0x41.

### Thermostat display

The OLED (128 × 32, mounted upright) shows the temperature, **HEAT** if it is below the set point (21 °C by default) or **COOL** above it, and a grid with a square for each lit zone around a small house icon. It is decoration: nothing is heated or cooled.

## Home Assistant entities

| Entity | Type |
|---|---|
| Zone 1 … Zone 8 | Light, dimmable |
| RGB strip 1, RGB strip 2 | Light, RGB |
| RGB 1 Red / Green / Blue, RGB 2 Red / Green / Blue | Number, 0-100 % per channel |
| Pixels 1, Pixels 2 (Pixels 3, Pixels 4 when fitted) | Light, RGBW |
| Pixels 1 Red / Green / Blue / White, Pixels 2 … | Number, 0-100 % per channel |
| Switch 1 … Switch 8 | Binary sensor (the wall switches) |
| Dollhouse temperature | Sensor, °C |
| Thermostat set point | Number, 15-28 °C |
| All off | Button |
| Pixels 1 supply, Pixels 2 supply | Sensor, V (diagnostic) |
| Pixels 1 supply setting … Pixels 4 supply setting | Text: 5V, 12V, 24V, No supply, or a warning (diagnostic) |
| Light bank 1 supply, Light bank 2 supply | Sensor, V (diagnostic) |
| Light bank 1 setting, Light bank 2 setting | Text: 5V, 12V (VIN), 24V (VIN), or No supply (diagnostic) |
| Input supply, 5V supply | Sensor, V (diagnostic) |
| Light guard | Text: OK, or the lights locked or under-supplied (diagnostic) |
| 5V supply status | Text: OK, Low or High (diagnostic) |

## Web page

Browse to `http://smart-dollhouse.local`. The page replaces ESPHome's standard one:

- **House:** a drawing of the dollhouse. Tap a window to switch its room, drag up or down on it to dim. The wall switch plates underneath work like the real switches.
- **Accents:** the RGB strips and pixels, with on/off and a fader per colour.
- **Docs:** this documentation, built into the firmware by `web/build.py`.

Room names and which drawn window belongs to which zone are set at the top of `web/src/app.js` (`LABELS` and the window map). Run `web/build.py` after editing.

## Link to the touch remote

Neither board needs the other's address: every message is broadcast twice.

| Path | Works when |
|---|---|
| ESP-NOW (radio, no router) | Both boards are on the same Wi-Fi channel, including at shows with no network |
| UDP broadcast, port 18520 | Both boards are on the home network, even on different access points |

With no known Wi-Fi, both boards start their hotspots on channel 6 after 30 s, and find each other there by ESP-NOW.

| Message | Direction | Meaning |
|---|---|---|
| `DHS,b1,…,b8,temp,setp` | controller → remote | Zone brightness 0-100 (0 = off), temperature and set point in °C. Sent on any change and at least once a second |
| `DHT,seq,z` | remote → controller | Toggle zone z |
| `DHL,seq,z,l` | remote → controller | Set zone z to l % (0 = off) |
| `DHA,seq` | remote → controller | All off |

`seq` numbers each command, so the copy that arrives by the second path is ignored.
