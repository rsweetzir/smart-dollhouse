# Touch remote

A 2.8" touch screen showing the same house drawing as the web page. Tap a window, the porch or the door to switch that room; drag up or down on it to dim. The bottom bar has **Bathroom** (a room not visible in the drawing) and **All off**; the header shows the dollhouse temperature and a status dot (green when the controller is heard).

## Hardware

| Part | Notes |
|---|---|
| Freenove ESP32-S3-WROOM (N8R8) | The same board as the controller |
| 2.8" SPI TFT, ILI9341, 240 × 320, with XPT2046 resistive touch | The common red "2.8 TFT SPI 240x320" module |

Power comes from the carrier board's **J26** USB-C socket: a USB-C cable from J26 to the remote ESP32's USB-C socket. J26 supplies 5 V up to 1 A; the remote uses about 0.3 A.

### Wiring

All display pins go to the ESP32's 3V3-side header. The display and touch controller share the SPI bus.

| Display pin | ESP32 pin | Wire |
|---|---|---|
| VCC | 5V | red |
| GND | GND | black |
| CS | GPIO10 | |
| RESET | GPIO14 | |
| D/C | GPIO9 | |
| SDI (MOSI) | GPIO11 | also to T_DIN |
| SCK | GPIO12 | also to T_CLK |
| LED (backlight) | GPIO17 | dimmable from Home Assistant |
| SDO (MISO) | GPIO13 | also to T_OUT |
| T_CS | GPIO15 | |
| T_IRQ | GPIO16 | |

Mount it with the pin header at the top (the firmware rotates the image 180°).

## Firmware

`firmware/dollhouse_remote_s3.yaml`:

```sh
cd firmware
esphome run dollhouse_remote_s3.yaml
```

It starts its own setup hotspot, **Dollhouse Remote Setup**, the first time. Its log goes to the ESP32's **COM** USB-C socket. Opening that serial port restarts the board, as on most ESP32 boards with an auto-reset circuit.

### Touch calibration

Every start begins with a calibration screen: tap the centre of each of the four crosses, firmly, with a fingernail or stylus. The result is saved. If nobody taps within 10 s, the saved calibration is kept. Taps that look wrong (for example all in one corner) are ignored and the saved calibration is kept.

### Touch handling

Resistive screens are noisy, so the firmware:

- acts on a tap when the finger lifts, at the average of the first few readings;
- needs about 22 pixels of movement before a touch counts as a drag (dimming);
- ignores contacts shorter than 40 ms;
- redraws at most about 8 times a second while dragging, and only the pixels that changed.

### Link to the controller

See [firmware.md](firmware.md#link-to-the-touch-remote). The "Main board link" entity in Home Assistant shows whether the remote hears the controller.
