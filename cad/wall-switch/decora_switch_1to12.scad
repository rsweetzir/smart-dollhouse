// Copyright (c) 2026 JRS. CERN-OHL-S-2.0.
// =====================================================================
//  1:12 scale Decora-style wall switch for momentary tactile switches
//  Simplex (one paddle) and duplex (two stacked paddles)
//
//  Parts:
//    plate   - wall plate + integral hidden "back box" that holds the
//              tactile switch(es). Print FACE DOWN on the bed.
//    paddle  - the rocker paddle. Print flange (back) down.
//              Duplex: print two (they are identical, rotate 180 deg).
//
//  Assembly: drop the paddle(s) into the back box from behind, front
//  first, so the face pokes out through the plate opening. Press the
//  tactile switch in behind it, button toward the paddle. The switch
//  button springs the paddle forward against the back of the plate.
//  The switch is held by the floor of the wall pocket or a dab of glue.
//
//  Units: mm. Plate face sits at z = 0, the wall side is +z.
// =====================================================================

/* [What to render] */
part  = "assembly";  // [plate, paddle, assembly, print_set]
style = "simplex";   // [simplex, duplex]

/* [Plate size] */
// auto = smallest real Decora size that hides the back box
plate_size = "auto"; // [auto, standard, midway, jumbo, custom]
model_scale = 12;    // 1:12
// Used when plate_size = custom, or auto finds nothing that fits
custom_margin = 0.4; // extra plate beyond the back box on each side

/* [Tactile switch] */
sw_x      = 6.0;   // body width across the wall
sw_y      = 6.0;   // body height up the wall
sw_body_h = 3.0;   // body thickness without the button
btn_proud = 2.0;   // how far the button stands above the body at rest
btn_d     = 4.0;   // button diameter (for the assembly preview only)
// Leg notches at the back of the box (6x6 THT: legs on the X sides)
// Rotate the switch in the wall plane: 0 = legs exit the left/right sides,
// 90 = legs exit the top/bottom
sw_rot       = 90;    // [0, 90]
leg_notches  = true;
leg_y_offset = 2.25;  // legs at +/- this from switch centre (along the leg side)
leg_len      = 3.5;   // leg length behind the body (preview only)
leg_notch_w  = 1.0;
leg_notch_d  = 1.2;   // depth of the notch from the back of the box

/* [Fit and printing] */
plate_t   = 1.0;   // plate thickness = paddle guide length
bevel     = 0.3;   // chamfer on the plate face edge
wall      = 0.5;   // back-box wall
cav_clr   = 0.08;  // switch-in-cavity clearance per side
pad_clr   = 0.10;  // paddle-in-opening clearance per side
pad_proud = 0.4;   // paddle face stands this far proud of the plate
flange_t  = 0.6;   // paddle flange (retaining lip) thickness
preload   = 0.05;  // button pre-compression so the paddle doesn't rattle
divider   = 0.4;   // duplex: bar between the two paddles
div_recess= 0.2;   // duplex: bar sits this far behind the plate face
screw_dimples = false;
// Simplex: round pocket in the back of the paddle that seats the button
detent       = true;
detent_d     = 4.3;   // button dia + clearance
detent_depth = 0.3;   // must stay < flange_t; flange keeps flange_t - this // tiny cosmetic screw marks (need a 0.2 nozzle or resin)

/* [Print-in-place (simplex only)] */
// Paddle prints captive inside the plate, flush with the face.
// Installing the switch pushes it out to pip_proud.
print_in_place = true;
pip_proud    = 1.0;   // how far the paddle stands proud once the switch is in
pip_clr      = 0.20;  // gap paddle<->opening and cone<->funnel (print-in-place)
pip_side_clr = 0.25;  // gap flange<->back-box walls
pip_cap      = 0.5;   // flat thickness on top of the cone (holds the detent)
pip_top_w    = 4.0;   // width (X) of the top of the cone
cone_angle   = 55;    // cone face angle from vertical (45 = safest overhang)
face_chamfer = 0.30;  // 45 deg chamfer on the paddle face edge (first-layer gap)
open_chamfer = 0.30;  // 45 deg chamfer on the plate opening face edge
// first-layer gap = pip_clr + face_chamfer + open_chamfer

/* [Hidden] */
$fn = 48;
IN  = 25.4;
S   = 1 / model_scale;
eps = 0.01;

// Real Decora wallplate sizes, inches [W, H]
SIZES = [ ["standard", [2.75, 4.50]],
          ["midway",   [3.13, 4.88]],
          ["jumbo",    [3.50, 5.25]] ];
OPEN_IN    = [1.31, 2.63];   // Decora opening, inches
SCREW_C_IN = 3.8125;         // screw spacing, inches

n_sw = style == "duplex" ? 2 : 1;

ow = OPEN_IN[0] * IN * S;            // opening at scale
oh = OPEN_IN[1] * IN * S;

R90 = sw_rot == 90;
ex = R90 ? sw_y : sw_x;              // switch footprint as installed
ey = R90 ? sw_x : sw_y;
cw = ex + 2*cav_clr;                 // cavity
ch = n_sw*ey + 2*cav_clr;
bw = cw + 2*wall;                    // back box outside
bh = ch + 2*wall;
use_detent = detent && n_sw == 1;
det_z = use_detent ? detent_depth : 0;
PIP = print_in_place && n_sw == 1;

// print-in-place geometry
p_bw  = ow - 2*pip_clr;              // paddle body
p_bh  = oh - 2*pip_clr;
p_fw  = min(pip_top_w, cw - 2*pip_side_clr);   // top of cone
p_fh  = ch - 2*pip_side_clr;
p_chx = (p_fw - p_bw)/2 / tan(cone_angle);   // cone height
p_drop     = pip_clr / tan(cone_angle);      // extra drop to close the side gap
p_z0_rest  = plate_t - p_drop;       // cone start when seated (switch installed)
p_lift     = pip_proud - p_drop;     // printed position is this much higher
p_z0_print = plate_t + p_lift;
p_len      = p_z0_rest + pip_proud;  // face to cone start

box_d = PIP
    ? (p_z0_rest + p_chx + pip_cap - det_z - preload + btn_proud + sw_body_h) - plate_t
    : flange_t - det_z - preload + btn_proud + sw_body_h;   // depth behind the plate

function scaled(s) = [s[0]*IN*S, s[1]*IN*S];
function fits(p)   = p[0] >= bw + 0.2 && p[1] >= bh + 0.2;

auto_pick =
    fits(scaled(SIZES[0][1])) ? SIZES[0] :
    fits(scaled(SIZES[1][1])) ? SIZES[1] :
    fits(scaled(SIZES[2][1])) ? SIZES[2] :
    ["custom", [ (bw + 2*custom_margin)/(IN*S), (bh + 2*custom_margin)/(IN*S) ]];

pick =
    plate_size == "auto"   ? auto_pick :
    plate_size == "custom" ? ["custom", [(bw+2*custom_margin)/(IN*S), (bh+2*custom_margin)/(IN*S)]] :
    [ for (s = SIZES) if (s[0] == plate_size) s ][0];

pw = scaled(pick[1])[0];
ph = scaled(pick[1])[1];

sw_centres = n_sw == 1 ? [0] : [ ey/2, -ey/2 ];

echo(str("PLATE: ", pick[0], "  ", pw, " x ", ph, " mm  (real ",
         pick[1][0], "\" x ", pick[1][1], "\")"));
echo(str("BACK BOX: ", bw, " x ", bh, " mm, ", box_d, " mm deep -> cut the wall pocket to this"));
echo(str("MARGIN plate beyond box: x ", (pw-bw)/2, "  y ", (ph-bh)/2));
if (pw < bw || ph < bh)
    echo("WARNING: plate is smaller than the back box - the wall pocket will show.");

// ---------------------------------------------------------------------
module rect(w, h, z0, z1) { translate([-w/2, -h/2, z0]) cube([w, h, z1 - z0]); }
module rect_y(x0, x1, y0, y1, z0, z1) {
    translate([x0, y0, z0]) cube([x1-x0, y1-y0, z1-z0]);
}

// ----------------------------- plate ---------------------------------
module plate() {
    difference() {
        union() {
            // bevelled plate
            hull() {
                rect(pw - 2*bevel, ph - 2*bevel, 0, eps);
                rect(pw, ph, bevel, plate_t);
            }
            // hidden back box
            rect(bw, bh, plate_t - eps, plate_t + box_d);
        }
        // switch / flange cavity
        rect(cw, ch, plate_t, plate_t + box_d + 1);
        // Decora opening
        rect(ow, oh, -1, plate_t + eps);
        // chamfer the opening's face edge (keeps the first layer apart)
        if (open_chamfer > 0)
            hull() {
                rect(ow + 2*open_chamfer + 2, oh + 2*open_chamfer + 2, -1, -1 + eps);
                rect(ow, oh, open_chamfer, open_chamfer + eps);
            }
        // leg notches
        if (leg_notches)
            for (yc = sw_centres, sy = [-1, 1], sx = [-1, 1])
                if (R90)   // legs exit top/bottom walls
                    translate([sx*leg_y_offset, yc + sy*(ey/2 + cav_clr + wall/2), plate_t + box_d - leg_notch_d/2 + 0.5])
                        cube([leg_notch_w, wall + 0.4, leg_notch_d + 1], center = true);
                else       // legs exit left/right walls
                    translate([sx*(cw/2 + wall/2), yc + sy*leg_y_offset, plate_t + box_d - leg_notch_d/2 + 0.5])
                        cube([wall + 0.4, leg_notch_w, leg_notch_d + 1], center = true);
        // cosmetic screw dimples
        if (screw_dimples)
            for (sy = [-1, 1])
                translate([0, sy*SCREW_C_IN*IN*S/2, -1])
                    cylinder(d = 0.15*IN*S*2, h = 1.15);
    }
    // duplex divider bar across the opening
    if (n_sw == 2)
        rect(ow + eps, divider, div_recess, plate_t);
    // print-in-place: 45 deg funnel seat at the bottom of the back box
    if (PIP)
        difference() {
            rect(cw + eps, ch + eps, plate_t - eps, plate_t + p_chx);
            hull() {
                rect(ow, oh, plate_t - 2*eps, plate_t - eps);
                rect(p_fw + 2*pip_clr, p_fh + 2*pip_clr, plate_t + p_chx, plate_t + p_chx + eps);
            }
        }
}

// --------------------- print-in-place paddle --------------------------
// z0 = height where the cone starts (p_z0_rest or p_z0_print)
module paddle_pip(z0) {
    face = z0 - p_len;
    difference() {
        union() {
            hull() {   // body with chamfered face edge
                rect(p_bw - 2*face_chamfer, p_bh - 2*face_chamfer, face, face + eps);
                rect(p_bw, p_bh, face + face_chamfer, z0 + eps);
            }
            hull() {   // 45 deg cone
                rect(p_bw, p_bh, z0, z0 + eps);
                rect(p_fw, p_fh, z0 + p_chx, z0 + p_chx + eps);
            }
            rect(p_fw, p_fh, z0 + p_chx, z0 + p_chx + pip_cap);   // cap
        }
        if (use_detent)
            translate([0, 0, z0 + p_chx + pip_cap - detent_depth])
                cylinder(d = detent_d, h = detent_depth + 1);
    }
}

// ----------------------------- paddle --------------------------------
// In assembly coordinates; for duplex this is the TOP paddle.
module paddle_assy() {
    if (n_sw == 1) {
        difference() {
            union() {
                rect(ow - 2*pad_clr, oh - 2*pad_clr, -pad_proud, plate_t + eps);
                rect(cw - 2*0.12,  ch - 2*0.12,  plate_t, plate_t + flange_t);
            }
            if (use_detent)
                translate([0, 0, plate_t + flange_t - detent_depth])
                    cylinder(d = detent_d, h = detent_depth + 1);
        }
    } else {
        // face: upper half of the opening above the divider
        rect_y(-ow/2 + pad_clr, ow/2 - pad_clr,
               divider/2 + pad_clr, oh/2 - pad_clr,
               -pad_proud, plate_t + eps);
        // flange: upper half of the cavity, laps the divider bar
        rect_y(-cw/2 + 0.12, cw/2 - 0.12,
               0.075, ch/2 - 0.12,
               plate_t, plate_t + flange_t);
    }
}

// print orientation: flange on the bed
module paddle_print() {
    translate([0, 0, plate_t + flange_t]) mirror([0, 0, 1]) paddle_assy();
}

// --------------------------- switch ghost -----------------------------
module tact_switch(yc) {
    zb = PIP ? p_z0_rest + p_chx + pip_cap - det_z - preload
             : plate_t + flange_t - det_z - preload;      // top of button
    color("dimgray")
        translate([0, yc, 0]) rect(ex, ey, zb + btn_proud, zb + btn_proud + sw_body_h);
    // legs (6x6 THT style): out of the body sides, then bent back into the wall
    zl = zb + btn_proud + sw_body_h;
    color("silver") translate([0, yc, 0]) rotate([0, 0, sw_rot])
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx*(sw_x/2 + 0.25), sy*leg_y_offset, zl - 0.6 + leg_len/2])
                cube([0.3, 0.7, leg_len + 0.6], center = true);
    color("black")
        translate([0, yc, zb]) cylinder(d = btn_d, h = btn_proud);
}

// ------------------------------ output --------------------------------
if (PIP && (part == "plate" || part == "print_set")) {
    // one-piece print: plate face down, paddle captive and flush
    plate();
    paddle_pip(p_z0_print);
} else if (PIP && part == "paddle") {
    echo("Print-in-place: the paddle is part of the plate print.");
} else if (PIP && part == "pip_printed") {   // cutaway of the as-printed state
    difference() {
        union() { color("ivory") plate(); color("white") paddle_pip(p_z0_print); }
        translate([0, -50, -50]) cube(100);
    }
} else if (part == "plate") {
    plate();
} else if (part == "paddle") {
    paddle_print();
} else if (part == "print_set") {
    plate();
    for (i = [0 : n_sw - 1])
        translate([pw/2 + 3 + i*(cw + 2), 0, 0])
            rotate([0, 0, i*180]) paddle_print();
} else {  // assembly, cut away on one side so you can see inside
    difference() {
        union() {
            color("ivory") plate();
            if (PIP) color("white") paddle_pip(p_z0_rest);
            else     color("white") paddle_assy();
            if (n_sw == 2) color("white") mirror([0, 1, 0]) paddle_assy();
            for (yc = sw_centres) tact_switch(yc);
        }
        translate([0, -50, -50]) cube(100);   // section view
    }
}
