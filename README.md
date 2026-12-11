# Smart Dollhouse

Lighting control for a 1:12 scale dollhouse: eight dimmable rooms with working wall switches, two RGB accent strips, two addressable pixel outputs, a pretend thermostat, and a touch-screen remote. Everything runs on an ESP32-S3 with [ESPHome](https://esphome.io), and works with Home Assistant, from its own web page, or with no network at all.

**Version 0.9: the 30th Anniversary Edition carrier board.**

![Carrier board v0.91, top side](docs/img/carrier_v0.91_front.png)

> **No warranty.** This is a hobbyist design, made with Claude (an AI assistant). It is provided as is, with no warranty and no expectation of fitness for any purpose. Use it at your own risk. See [WARRANTY.md](WARRANTY.md).

## What it does

- **8 room lights (zones):** lights at the input voltage (12 V or 24 V) or 5 V, up to 6 W each on 12 V (12 W on 24 V), dimmed smoothly by PWM. Each room has a 1:12 Decora-style wall switch: tap to toggle, double-click for full brightness, hold to dim up or down.
- **2 RGB strips:** common-anode strips at the input voltage or 5 V, with a colour picker.
- **Addressable pixels:** two strips, each WS2812B / SK6812 (5 V), or a strip made for the input voltage (WS2815 on 12 V), with its own supply jumper.
- **Thermostat display:** a tiny OLED inside the house shows the real dollhouse temperature, HEAT or COOL, and which rooms are lit.
- **Touch remote:** a 2.8" touch screen showing a drawing of the house; tap a window to switch that room, drag to dim. It links to the controller by broadcast (ESP-NOW and UDP), so it also works at shows with no Wi-Fi.
- **Web page:** the controller serves its own page with the same house drawing, accent-light faders and this documentation.
- **Runs from one 12 V or 24 V supply.** The board makes its own 5 V and 3.3 V, and meters both the input and its 5 V.

## Repository layout

| Folder | Contents |
|---|---|
| [`firmware/`](firmware) | ESPHome configs for the controller (`dollhouse.yaml`) and the touch remote (`dollhouse_remote_s3.yaml`), the custom web page and the remote's artwork |
| [`hardware/carrier-board/`](hardware/carrier-board) | KiCad board, the scripts that build, route and check it, Gerbers and a 1:1 paper test |
| [`hardware/breadboard/`](hardware/breadboard) | The same circuit on two breadboards: wiring guide and diagrams |
| [`cad/`](cad) | OpenSCAD sources and STLs for the 1:12 wall switch and the wall carving guide |
| [`docs/`](docs) | Everything below |

## Documentation

1. [Hardware](docs/hardware.md): the carrier board, every connector and pin, jumpers, protection, parts list
2. [Circuits](docs/circuits.md): each circuit as a simple colour-coded drawing, with what every connection does
3. [Firmware](docs/firmware.md): configs, building and flashing, switch behaviour, web page, Home Assistant entities
4. [Touch remote](docs/remote.md): hardware, wiring, calibration and the link to the controller
5. [Building the board](docs/build-guide.md): ordering, soldering, setting up and testing
6. [Printed parts](docs/printed-parts.md): wall switch and carving guide
7. [Breadboard build](hardware/breadboard/README.md): the whole controller on two breadboards, with wiring diagrams

## Quick start

1. Order the board from [`hardware/carrier-board/fabrication/carrier_v0.91_gerbers.zip`](hardware/carrier-board/fabrication) (2 layers, 198 × 100 mm, 1.6 mm).
2. Build it with [Building the board](docs/build-guide.md). **Set the LM2596 module to 5.0 V and the three voltage jumpers before connecting any lights.**
3. Flash the controller:
   ```sh
   cd firmware
   python3 web/build.py
   esphome run dollhouse.yaml
   ```
4. Join the **Dollhouse Setup** Wi-Fi hotspot and enter your network. The controller then appears in Home Assistant and at `http://smart-dollhouse.local`.

## Status

Version 0.9 is the first published version. The firmware runs on a working prototype of the same circuit; the v0.9 carrier board itself is not yet built. See [CHANGELOG.md](CHANGELOG.md).

## Licence

- **Firmware and software** (`firmware/`, the Python scripts): [GPL-3.0](LICENSE)
- **Hardware** (`hardware/`, `cad/`, the circuit drawings): [CERN-OHL-S-2.0](LICENSE-HARDWARE)

Copyright (c) 2026 JRS.

*Designed with love for KSG by JRS ♥*
