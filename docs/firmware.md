# Firmware

Both boards run [ESPHome](https://esphome.io) (2026.10 or later) on the ESP-IDF framework.

## Files

| File | What it is |
|---|---|
| `dollhouse.yaml` | **The controller.** Pin assignments for the carrier board, and the packages below |
| `dollhouse_common.yaml` | Shared logic: Wi-Fi, web server, I²C, PCA9685, the 8 zones, the pixel strip, the 8 wall switches, "All off" |
| `dollhouse_aux_2rgb.yaml` | The two RGB strips on PCA channels 8-13 |
| `dollhouse_thermostat.yaml` | Thermistor, temperature, set point and the OLED thermostat display |
| `dollhouse_remote_link.yaml` | The controller's side of the link to the touch remote |
| `dollhouse_pixel_power.yaml` | Measures the pixel supply and limits the strip's current |
| `dollhouse_bank_sense.yaml` | Measures one light bank's supply (JP1/JP2 setting, tripped fuse); included once per bank |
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
| `pixel_pin` | GPIO38 | Pixel data |
| `num_pixels` | 30 | Pixel count |
| `pixel_sense_pin` | GPIO8 | Pixel supply divider (R4, R5) |
| `bank1_sense_pin`, `bank2_sense_pin` | GPIO4, GPIO5 | Light-bank supply dividers (R6/R7, R8/R9) |
| `bank1_sense_ratio`, `bank2_sense_ratio`, `pixel_sense_ratio` | 5.7 | Each divider's (top + bottom) / bottom. Change it if you fit other resistor values |
| `pixel_supply` | 5V | The fitted strip's voltage: `5V` or `12V` |
| `pixel_max_ma` | 80 | One pixel at full white: SK6812 RGBW 80, WS2812B 60, WS2815 15 |
| `pixel_budget_5v_ma`, `pixel_budget_12v_ma` | 1200, 1500 | Current allowed for the strip on each supply |
| `sw1` … `sw8` | GPIO11-18 | Wall switches 1-8 (internal pull-ups on). Digital-only pins, so the analog pins stay free |
| `thermistor_pin` | GPIO10 | Thermistor divider |
| `thermistor_fixed` | 100 kΩ | Value of R2 |
| `thermistor_nominal` | 100 kΩ | The thermistor's resistance at 25 °C (B 3950). For a 10 k NTC, set this and R2 to 10 kΩ |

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

Every light starts **off**. R1 keeps the PCA9685's outputs disabled until the firmware has started, then the firmware enables them.

### Pixel supply and current limit

Every 2 s the controller measures PIX+ through R4 and R5, and compares it with `pixel_supply`:

| Measured | `pixel_supply` | Result |
|---|---|---|
| about 5 V | 5V | Normal. Limit from the 5 V budget |
| about 12 V | 12V | Normal. Limit from the 12 V budget |
| about 5 V | 12V | Warning (strip will be dim). 5 V budget used |
| about 12 V | 5V | **Error:** the strip is switched off and the log says to unplug it and move JP3. A 5 V strip on 12 V is likely already damaged; the firmware can't prevent that |
| 0 V | either | "No supply": JP3 missing or no 12 V input |

The limit is the budget divided by `num_pixels × pixel_max_ma`, applied to every colour channel. With the defaults (30 SK6812 pixels on 5 V) every channel tops out at 50 %, so the whole strip at full white draws about 1.2 A. Single colours are limited the same way, which errs on the safe side.

### Light-bank supplies

Every 2 s the controller also measures LIGHT1+ and LIGHT2+, after each bank's jumper and fuse. About 12 V or 5 V shows the jumper setting; anything below 3.5 V means **No supply** (with no 12 V input, a couple of volts can leak back onto the rail): the jumper is missing, the 12 V input is off, or the bank's fuse (F4 or F5) has tripped on a short. The log names the bank and what to check. Nothing is switched off: the fuse has already done that.

### Thermostat display

The OLED (128 × 32, mounted upright) shows the temperature, **HEAT** if it is below the set point (21 °C by default) or **COOL** above it, and a grid with a square for each lit zone around a small house icon. It is decoration: nothing is heated or cooled.

## Home Assistant entities

| Entity | Type |
|---|---|
| Zone 1 … Zone 8 | Light, dimmable |
| RGB strip 1, RGB strip 2 | Light, RGB |
| RGB 1 Red / Green / Blue, RGB 2 Red / Green / Blue | Number, 0-100 % per channel |
| Pixels (all) | Light, RGBW |
| Pixels Red / Green / Blue / White | Number, 0-100 % per channel |
| Switch 1 … Switch 8 | Binary sensor (the wall switches) |
| Dollhouse temperature | Sensor, °C |
| Thermostat set point | Number, 15-28 °C |
| All off | Button |
| Pixel supply | Sensor, V (diagnostic) |
| Pixel supply setting | Text: 5V, 12V, No supply, or a warning (diagnostic) |
| Light bank 1 supply, Light bank 2 supply | Sensor, V (diagnostic) |
| Light bank 1 setting, Light bank 2 setting | Text: 12V, 5V, or No supply (diagnostic) |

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
