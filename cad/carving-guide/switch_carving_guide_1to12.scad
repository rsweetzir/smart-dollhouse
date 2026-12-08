// Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
// =====================================================================
//  1:12 carving guide for the Decora wall-switch pocket
//
//  - Bottom edge sits on the floor.
//  - A lip on the door-side edge hooks around the door opening
//    (the 90 degree corner), so the guide can't slide sideways.
//  - The window is the exact wall-pocket size for the switch
//    (7.16 x 7.16 mm by default) at code-typical height.
//  - Scale ruler ticks every 6" (real) up the side, labelled in feet.
//
//  REVERSIBLE: two pockets. Stand it on the end marked "DOOR R" for a
//  door to the right of the switch; flip it end-for-end (rotate 180 deg
//  in the wall plane) and stand it on "DOOR L" for a door on the left.
//  The lip swaps sides with the flip and still hooks the door opening.
//
//  Print FRONT FACE DOWN (lip up). No supports.
// =====================================================================

/* [Placement (real-world inches)] */
switch_ctr_in = 48;      // floor to switch centre (typical N. American)
door_off_in   = 6;       // door frame to switch...
door_off_to   = "centre";// [centre, plate_edge] ...centre or near plate edge
trim_in       = 0;       // door casing width you will add later (0 = none)
floor_in      = 0;       // finished flooring you will add later
guide_h_in    = 60;      // guide height (5')
model_scale   = 12;

/* [Pocket window (mm) - from decora_switch_1to12.scad] */
win_w     = 7.16;   // back-box width
win_h     = 7.16;   // back-box height
win_clr   = 0.05;   // extra per side so the knife has room
plate_w   = 7.41;   // jumbo plate width (for the plate_edge option)

/* [Guide body (mm)] */
guide_w   = 30;     // width away from the door
guide_t   = 2.4;    // thickness
lip_depth = 6;      // how far the lip reaches into the door opening
lip_t     = 2.0;
ruler     = true;
engrave   = 0.4;    // depth of ticks / text

/* [Hidden] */
$fn = 32;
S  = 25.4 / model_scale;          // mm per real inch
H  = guide_h_in * S;
cy = (switch_ctr_in + floor_in) * S;          // window centre height
// distance from the reference edge (opening edge) to window centre
cx = (trim_in + door_off_in) * S + (door_off_to == "plate_edge" ? plate_w/2 : 0);
ww = win_w + 2*win_clr;
// Text must read correctly from the room side AFTER the left/right mirror.
// text mirrored so it reads from the room side (front face is on the bed)
module glyph() { mirror([1, 0, 0]) children(); }
// a label that reads upright when end A (y=0) is down, or end B (rot=180)
module label(x, y, str_, rot = 0, size = 2.4, ha = "center", va = "center") {
    translate([x, y, -1]) linear_extrude(engrave + 1)
        rotate([0, 0, rot]) glyph() text(str_, size = size, halign = ha, valign = va);
}
wh = win_h + 2*win_clr;

echo(str("Window centre: ", cy, " mm above floor, ", cx, " mm from the door opening edge"));
assert(cx + ww/2 + 3 < guide_w, "guide_w too narrow for this offset");
assert(cy + wh/2 + 3 < H,       "guide too short for this height");
assert(H - cy + wh/2 < cy - wh/2 - 1, "the two pockets overlap - make the guide taller");

// Geometry: door-opening edge at x = 0, guide runs +x, lip on +z
// (wall side). Front face (room side) at z = 0 -> on the bed.
// End A (y = 0) down: door on the RIGHT of the switch (seen from the room).
// End B (y = H) down: door on the LEFT.
module pocket(x, y) {
    translate([x - ww/2, y - wh/2, -1]) cube([ww, wh, guide_t + 2]);
    for (a = [0, 90, 180, 270])          // centre-mark notches
        translate([x, y, -1]) rotate([0, 0, a])
            translate(a % 180 == 0 ? [ww/2, 0, 0] : [wh/2, 0, 0]) rotate([0, 0, 45])
                cube([0.8, 0.8, guide_t + 2]);
}

module guide() {
    difference() {
        union() {
            cube([guide_w, H, guide_t]);                       // body
            translate([-lip_t, 0, 0])                          // corner lip
                cube([lip_t, H, guide_t + lip_depth]);
        }
        pocket(cx, cy);         // used with end A down (door right)
        pocket(cx, H - cy);     // used with end B down (door left)

        if (ruler) {
            // ticks every 6" - symmetric, so valid from either end
            for (i = [1 : floor(guide_h_in / 6) - 1]) {
                y  = (i*6 + floor_in) * S;
                ft = i % 2 == 0;
                translate([guide_w - (ft ? 6 : 3), y - 0.2, -1])
                    cube([ft ? 7 : 4, 0.4, 1 + engrave]);
            }
            // foot labels: end-A set just above each tick, end-B set
            // (upside down) just below, so each reads correctly in use
            for (k = [1 : floor(guide_h_in / 12)]) {
                yA = (12*k + floor_in) * S;
                yB = H - yA;
                if (yA < H - 3) label(guide_w - 7.5, yA + 1.9, str(k, "'"), 0,   2.2, "center");
                if (yB > 3)     label(guide_w - 7.5, yB - 1.9, str(k, "'"), 180, 2.2, "center");
            }
        }
        // end markers
        label(guide_w/2, 5,     "DOOR R", 0,   2.6);
        label(guide_w/2, H - 5, "DOOR L", 180, 2.6);
        // centre spec label (vertical)
        label(guide_w/2 + 3, H/2, str(switch_ctr_in, "\" / ", door_off_in, "\""), 90, 2.4);
    }
}

guide();
