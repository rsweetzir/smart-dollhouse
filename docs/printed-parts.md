# Printed parts

OpenSCAD sources and ready-made STLs, all at 1:12 (1 real inch = 2.117 mm). Dollhouse walls are assumed 10.32 mm thick.

## Wall switch

[`cad/wall-switch/decora_switch_1to12.scad`](../cad/wall-switch/decora_switch_1to12.scad)

A 1:12 Decora-style rocker that presses a 6 × 6 mm momentary tactile button hidden in the wall. Each switch connects to pins 3 and 4 of its room connector (see [circuits.md](circuits.md#4-one-zone-room-light-and-wall-switch)).

| STL | Part |
|---|---|
| `simplex_plate.stl` | Wall plate with its hidden back box, one paddle |
| `simplex_paddle.stl` | Rocker paddle |
| `simplex_pip.stl` | Simplex plate and paddle printed in place as one part (no assembly) |
| `duplex_plate.stl` | Wall plate for two stacked paddles |
| `duplex_paddle.stl` | Duplex paddle (print two) |

- **Plate:** print face down on the bed.
- **Paddle:** print with its flange (back) down.
- **Assembly:** drop the paddle into the back box from behind so its face pokes through the plate, then press the tactile button in behind it, button toward the paddle. The button springs the paddle forward against the plate.

In OpenSCAD, `part` chooses plate, paddle, assembly or print set, `style` chooses simplex or duplex, and `plate_size` picks a real Decora plate size (auto picks the smallest that hides the back box).

![Wall switch fronts](img/wall_switch_fronts.png)
![Paddle back](img/wall_switch_paddle_back.png)
![Sections](img/wall_switch_sections.png)
![Pip sections](img/wall_switch_pip_sections.png)

## Carving guide

[`cad/carving-guide/switch_carving_guide_1to12.scad`](../cad/carving-guide/switch_carving_guide_1to12.scad), STL `carving_guide_reversible.stl`

A template for cutting the wall pocket for a switch at the usual height beside a door:

- The bottom edge sits on the floor; a lip hooks around the door opening so it can't slide.
- The window is the exact pocket size (7.16 × 7.16 mm by default), 48" (real) above the floor.
- Reversible: stand it on the end marked **DOOR R** for a door to the right of the switch, or flip it end for end and use **DOOR L**.
- Scale ticks every 6" (real) up the side.
- Print front face down, lip up, no supports.

The placement settings (switch height, distance from the door, trim and floor thickness) are in real-world inches at the top of the file.

![Carving guide](img/carving_guide_views.png)
