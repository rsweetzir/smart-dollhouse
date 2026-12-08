// Copyright (c) 2026 JRS. GPL-3.0.
// Touch remote state and helpers (included by dollhouse_remote_s3.yaml).
// Talks to the main board over ESP-NOW broadcasts (see dollhouse_remote_link.yaml):
//   main -> remote  "DHS,b1,...,b8,temp,setp"   zone brightness 0-100, temperatures in °C
//   remote -> main  "DHT,z" toggle zone z, "DHL,z,l" set zone z to l % (0 = off), "DHA" all off
#pragma once
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include "remote_art.h"

namespace rmt {

static const int HOUSE_Y = 28;                 // top of the house image on the screen
static const int BAR_Y = 288;                  // top of the bottom bar
static const char *NAMES[8] = {"Upper Bedroom 1", "Upper Bedroom 2", "Porch", "Kitchen",
                               "Dining room", "Living room", "Bathroom", "Zone 8"};

static int level[8] = {0, 0, 0, 0, 0, 0, 0, 0};   // 0-100, 0 = off
static float temp = NAN, setp = 21.0f;
static uint32_t last_ok = 0, hold_until = 0, last_send = 0;
static int drag_zone = 0, start_y = 0, start_level = 0, shown_zone = 0;
static bool dragged = false;
// Touch filtering for the resistive panel: the first readings of a press are often off, so a press is
// placed by averaging its first few samples, and only acted on at release.
static const int TAP_SAMPLES = 3;       // samples averaged to place a press
static const int DRAG_PX = 22;          // movement before a press becomes a drag (resistive jitter is ~10 px)
static const uint32_t MIN_PRESS_MS = 40, REDRAW_MS = 120;
static bool pressing = false, placed = false;
static int press_n = 0, press_sx = 0, press_sy = 0, press_x = 0, press_y = 0;
static uint32_t press_ms = 0, last_draw = 0;

inline bool in(int x, int y, int x0, int y0, int x1, int y1) { return x >= x0 && x < x1 && y >= y0 && y < y1; }

// Buttons in the bottom bar
inline bool on_bath(int x, int y) { return in(x, y, 136, BAR_Y + 2, 182, 320); }
inline bool on_alloff(int x, int y) { return in(x, y, 184, BAR_Y + 2, 240, 320); }

// Zone (1-8) under a screen point on the house drawing, 0 if none. Windows win over the porch.
inline int hit_zone(int x, int y) {
  for (int i = REMOTE_PIECES - 1; i >= 0; i--) {
    const RemotePiece &p = REMOTE_PIECE[i];
    if (in(x, y - HOUSE_Y, p.hx0 - 3, p.hy0 - 3, p.hx1 + 3, p.hy1 + 3)) return p.zone;
  }
  return 0;
}

// Which of the four lit renders to draw for a level (0 = none)
inline int art_level(int l) { return l <= 0 ? 0 : (l < 38 ? 1 : (l < 63 ? 2 : (l < 88 ? 3 : 4))); }

inline std::string cmd_toggle(int zone) { return "DHT," + std::to_string(zone); }
inline std::string cmd_level(int zone, int l) { return "DHL," + std::to_string(zone) + "," + std::to_string(l); }
static const char *CMD_ALL_OFF = "DHA";

// The main board broadcasts about 4 times a second; offline after 3 s of silence
inline bool online(uint32_t now) { return last_ok != 0 && now - last_ok < 3000; }

// Parse a state broadcast "DHS,b1,...,b8,temp,setp". Returns true if anything on screen changed.
inline bool parse(const uint8_t *data, uint16_t size, uint32_t now) {
  if (size < 4 || size > 120 || memcmp(data, "DHS,", 4) != 0) return false;
  std::string s((const char *) data + 4, size - 4);
  int b[8];
  char t[16] = "", sp[16] = "";
  int n = sscanf(s.c_str(), "%d,%d,%d,%d,%d,%d,%d,%d,%15[^,],%15s", &b[0], &b[1], &b[2], &b[3], &b[4], &b[5], &b[6],
                 &b[7], t, sp);
  if (n < 8) return false;
  const bool was_online = online(now);
  bool changed = !was_online;
  if (drag_zone == 0 && now > hold_until)
    for (int i = 0; i < 8; i++)
      if (level[i] != b[i]) { level[i] = b[i]; changed = true; }
  const float nt = n >= 9 ? strtof(t, nullptr) : NAN;
  if (!(std::isnan(nt) && std::isnan(temp)) && lroundf(nt) != lroundf(temp)) changed = true;
  temp = nt;
  if (n >= 10) setp = strtof(sp, nullptr);
  last_ok = now;
  return changed;
}

// ---- Touch calibration at boot --------------------------------------------------------------
// Four targets, clockwise from the top left, 14 px in from the corners. Tapping all four sets the
// calibration (and saves it); with no tap for 10 s the saved calibration is kept.
static const int CAL_IN = 14;
static const int CAL_X[4] = {CAL_IN, 240 - CAL_IN, 240 - CAL_IN, CAL_IN};
static const int CAL_Y[4] = {CAL_IN, CAL_IN, 320 - CAL_IN, 320 - CAL_IN};
static int cal_step = 0;            // 1-4 = waiting for that target, 0 = done
static int cal_rx[4], cal_ry[4];
static uint32_t cal_started = 0, cal_last = 0;
static bool cal_down = false;      // finger on the screen during calibration
static long cal_sx = 0, cal_sy = 0; static int cal_n = 0;   // raw readings averaged while held

// Work out the raw readings at the screen edges from the four taps. Returns false if they look wrong.
// Raw x falls from left to right on this panel and raw y rises from top to bottom; the yaml's
// mirror_x and rotation handle the directions, so only the end values change here.
inline bool cal_solve(int &x_min, int &x_max, int &y_min, int &y_max) {
  const float left = (cal_rx[0] + cal_rx[3]) / 2.0f, right = (cal_rx[1] + cal_rx[2]) / 2.0f;
  const float top = (cal_ry[0] + cal_ry[1]) / 2.0f, bottom = (cal_ry[2] + cal_ry[3]) / 2.0f;
  if (left - right < 1000 || bottom - top < 1000) return false;
  const float kx = (left - right) / (240 - 2 * CAL_IN), ky = (bottom - top) / (320 - 2 * CAL_IN);
  x_max = (int) lroundf(left + CAL_IN * kx);
  x_min = (int) lroundf(right - CAL_IN * kx);
  y_min = (int) lroundf(top - CAL_IN * ky);
  y_max = (int) lroundf(bottom + CAL_IN * ky);
  return true;
}

}  // namespace rmt
