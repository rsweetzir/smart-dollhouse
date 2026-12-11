# Building the board

> This is a hobbyist design with no warranty: build and use it at your own risk ([WARRANTY.md](../WARRANTY.md)).

## 1. Order the board

Upload [`hardware/carrier-board/fabrication/carrier_v0.91_gerbers.zip`](../hardware/carrier-board/fabrication) to any PCB maker (JLCPCB, PCBWay, OSH Park …):

- 2 layers, 198 × 100 mm, 1.6 mm, 1 oz copper
- Any solder-mask colour, HASL or ENIG finish

The zip has the copper, solder-mask, silkscreen and outline layers, and separate plated and non-plated drill files.

Order the parts from the bill of materials, [`carrier_v0.9_bom.csv`](../hardware/carrier-board/fabrication/carrier_v0.9_bom.csv): references, values, footprints and example part numbers (equivalents with the same ratings and lead spacing are fine).

## 2. Paper test first (recommended)

Print [`carrier_v0.91_1to1_paper_test.pdf`](../hardware/carrier-board/fabrication) at **100 % / actual size** and check the 50 mm scale bar. Tape it to cardboard and push the real parts through: the ESP32, the LM2596 module, the PCA9685's mounting holes, the JST connectors, sockets, polyfuses and terminals. A part that doesn't line up is cheaper to find on paper.

## 3. Prepare the LM2596 module

**Set it to 5.0 V before it goes anywhere near the board.** New modules often come set far higher.

1. Connect your supply (12 V or 24 V) to its IN+ and IN−.
2. Measure OUT+ to OUT− with a meter and turn the blue trimmer until it reads **5.0 V**.
3. Lock the trimmer with a dab of nail polish or glue.

## 4. Solder, lowest parts first

Every part's value or order number is printed on the silkscreen beside it. Every resistor lies flat on the board. R1-R11, R13-R17 and R19-R26 have their legs 7.62 mm apart (bend them close to the body); R12, the 0.01 Ω shunt, 15.24 mm; R18 and R27-R31 10.16 mm.

1. **Resistors** (each value is printed on the silkscreen):
   - R12: 0.01 Ω 1 W shunt, either way round. It carries the whole board's current: solder both leads fully
   - R1, R2, R5-R7, R10, R11, R13: 4.7 kΩ switch guards (any value from 3.3 kΩ to 10 kΩ works)
   - R3, R4, R8, R9, R14-R17, R28-R31: sense dividers and meters, 100 kΩ / 10 kΩ, except R8 (22 kΩ)
   - R18: 10 kΩ, the PCA9685 OE pull-up
   - R19, R20: 10 kΩ pull-downs; R21, R22: 10 kΩ pull-ups (pixel strips 3 and 4)
   - R23-R26: 330 Ω, pixel data, strips 1-4 top to bottom
   - R27: 100 kΩ, the thermistor divider
2. **Diodes:** D1 (SA5.0A), D2 (SB540), D3 (P6KE30A), D4 (1N5819, band toward the ESP32's 5V pin). **Every band goes to the end marked K / the bar on the silkscreen.** D3 fitted backwards shorts the supply
3. **Ceramic capacitors** C1, C4, C5, C7 (100 nF, either way round)
4. **IC sockets** for U2, U4 (DIP-16) and U6 (DIP-14), notch matching the silkscreen
5. **Female headers** for the ESP32: two 1×20 rows. Plug the ESP32 in while soldering so they stay straight. J5 (1×8, optional INA226 module) too, if used; its module goes on last, on two M2.5 × 11 mm standoffs in H3, H4
6. **Pin headers:** J8, J9, J11, J13, J16, J24-J26, JP1-JP8
7. **Polyfuses** F1 (4 A, 30 V), F2 (2 A), F3, F4 (2 A, 30 V), F5 (1 A)
8. **JST-XH connectors** J2, J3, J4, J6, J7, J10, J12, J14, J15, J17-J23, latches facing the silkscreen outline
9. **Terminal** J1 (12-24 V input)
10. **Electrolytic capacitors** C2, C3, C6, C8 and C9: the **+** lead goes to the + mark; the striped side is negative
11. **LM2596 module** (U1) on 2 × M3 standoffs, its four corner pads soldered through to the board, **IN end toward J1**
12. **PCA9685 module** (U3) on 4 × M3 standoffs, channel 0 at the right
13. **Ribbons:** a 5-wire ribbon from the module's control header to J16 (VCC at the top), and 4-wire ribbons from the PWM pins to J8, J9, J11 and J13
14. **XN005 USB-C breakout** onto J26, socket facing out of the board edge

## 5. Before the first power-up

- **Chips out:** leave U2, U4, U6 and the ESP32 out of their sockets.
- **Check for shorts** with a meter: VIN to GND, +5V to GND and 3V3 to GND must not beep.
- **Set the jumpers** JP1, JP2 (light banks), JP5 and JP6 (pixel strips 1 and 2) for the lights and strips you will use. Leave JP3, JP4 (data) and JP7, JP8 (enable) empty unless you use pixel strips 3 and 4. **On the VIN setting, lights get the full input voltage: 5 V parts are destroyed, and so are 12 V parts with a 24 V supply.**

## 6. Power-up checks

1. Connect the supply to J1, with the chips still out. Measure: the **input voltage** at JP1 pin 1 (about 0.4 V less after D2) and **5.0 V** at JP1 pin 3.
2. Disconnect, then fit U2, U4, U6 (notch to the silkscreen) and the ESP32.
3. Flash the firmware over USB (see [firmware.md](firmware.md)), then reconnect the supply.
4. In the log, the controller should find the PCA9685 at **0x40** and the OLED at **0x3C**.
5. With a thermistor on J22, the temperature should read about room temperature.
6. Connect **one** light to room 1 and switch it on from the web page; then try its wall switch.
7. Add the other rooms one at a time.

## 7. Crimping the room cables

- Use XH crimp pins in XH housings (PH pins look similar but won't latch).
- Strip 2-3 mm of 22-26 AWG wire, crimp the conductor and the insulation tabs, and tug-test each wire before inserting it.
- At the room end: light **+** to pin 1, light **−** to pin 2, wall switch to pins 3 and 4.
