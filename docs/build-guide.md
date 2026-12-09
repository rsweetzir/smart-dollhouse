# Building the board

> This is a hobbyist design with no warranty: build and use it at your own risk ([WARRANTY.md](../WARRANTY.md)).

## 1. Order the board

Upload [`hardware/carrier-board/fabrication/carrier_v0.9_gerbers.zip`](../hardware/carrier-board/fabrication) to any PCB maker (JLCPCB, PCBWay, OSH Park …):

- 2 layers, 198 × 100 mm, 1.6 mm, 1 oz copper
- Any solder-mask colour, HASL or ENIG finish

The zip has the copper, solder-mask, silkscreen and outline layers, and separate plated and non-plated drill files.

Order the parts from the bill of materials, [`carrier_v0.9_bom.csv`](../hardware/carrier-board/fabrication/carrier_v0.9_bom.csv): references, values, footprints and example part numbers (equivalents with the same ratings and lead spacing are fine).

## 2. Paper test first (recommended)

Print [`carrier_v0.9_1to1_paper_test.pdf`](../hardware/carrier-board/fabrication) at **100 % / actual size** and check the 50 mm scale bar. Tape it to cardboard and push the real parts through: the ESP32, the LM2596 module, the PCA9685's mounting holes, the JST connectors, sockets, polyfuses and terminals. A part that doesn't line up is cheaper to find on paper.

## 3. Prepare the LM2596 module

**Set it to 5.0 V before it goes anywhere near the board.** New modules often come set far higher.

1. Connect your supply (12 V or 24 V) to its IN+ and IN−.
2. Measure OUT+ to OUT− with a meter and turn the blue trimmer until it reads **5.0 V**.
3. Lock the trimmer with a dab of nail polish or glue.

## 4. Solder, lowest parts first

Every part's value or order number is printed on the silkscreen beside it. Every resistor lies flat on the board. R6-R17 have their legs 7.62 mm apart (bend them close to the body); the rest are 10.16 mm.

1. **D2** (SS34, surface-mount, band toward the ESP32's 5V pin)
2. **Resistors:** R1 (10 kΩ), R2 (100 kΩ), R3 (330 Ω), R18 (330 Ω), R4-R9 and R19-R24 (sense dividers and meters: 100 kΩ except R23, 22 kΩ; the 10 kΩ ones are marked on the silkscreen), R10-R17 (4.7 kΩ; any value from 3.3 kΩ to 10 kΩ works)
3. **Diodes:** D1 (SB540), D3 (SA5.0A), D4 (1.5KE30A). **Every band goes to the end marked K / the bar on the silkscreen.** D4 fitted backwards shorts the supply
4. **Ceramic capacitors** C5-C8 (100 nF, either way round)
5. **IC sockets** for U1, U2 (DIP-16) and U3 (DIP-14), notch matching the silkscreen
6. **Female headers** for the ESP32: two 1×20 rows. Plug the ESP32 in while soldering so they stay straight
7. **Pin headers:** J14, J15, J16, J19, J20, J21, J22, J23, JP1-JP4
8. **Polyfuses** F1 (4 A, 30 V), F4, F5 (2 A, 30 V), F2 (2 A), F3 (1 A)
9. **JST-XH connectors** J3-J13, J17, J18, J24, latches facing the silkscreen outline
10. **Terminal** J1 (12-24 V input)
11. **Electrolytic capacitors** C1-C4 and C9: the **+** lead goes to the + mark; the striped side is negative
12. **LM2596 module** (U6) on 2 × M3 standoffs, its four corner pads soldered through to the board, **IN end toward J1**
13. **PCA9685 module** (U5) on 4 × M3 standoffs, channel 0 at the right
14. **Ribbons:** a 5-wire ribbon from the module's control header to J14 (VCC at the top), and 4-wire ribbons from the PWM pins to J15, J16, J19 and J20
15. **XN005 USB-C breakout** onto J22, socket facing out of the board edge

## 5. Before the first power-up

- **Chips out:** leave U1, U2, U3 and the ESP32 out of their sockets.
- **Check for shorts** with a meter: VIN to GND, +5V to GND and 3V3 to GND must not beep.
- **Set the jumpers** JP1, JP2 (light banks), JP3 and JP4 (pixel strips 1 and 2) for the lights and strips you will use. **On the VIN setting, lights get the full input voltage: 5 V parts are destroyed, and so are 12 V parts with a 24 V supply.**

## 6. Power-up checks

1. Connect the supply to J1, with the chips still out. Measure: the **input voltage** at JP1 pin 1 (about 0.4 V less after D1) and **5.0 V** at JP1 pin 3.
2. Disconnect, then fit U1, U2, U3 (notch to the silkscreen) and the ESP32.
3. Flash the firmware over USB (see [firmware.md](firmware.md)), then reconnect the supply.
4. In the log, the controller should find the PCA9685 at **0x40** and the OLED at **0x3C**.
5. With a thermistor on J12, the temperature should read about room temperature.
6. Connect **one** light to room 1 and switch it on from the web page; then try its wall switch.
7. Add the other rooms one at a time.

## 7. Crimping the room cables

- Use XH crimp pins in XH housings (PH pins look similar but won't latch).
- Strip 2-3 mm of 22-26 AWG wire, crimp the conductor and the insulation tabs, and tug-test each wire before inserting it.
- At the room end: light **+** to pin 1, light **−** to pin 2, wall switch to pins 3 and 4.
