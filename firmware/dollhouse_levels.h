// Copyright (c) 2026 JRS. GPL-3.0.
#pragma once
// Per-channel levels (0-100 %) for RGBW lights, used by the "<name> Red/Green/Blue/White"
// number entities in dollhouse_common.yaml. ESPHome's light API takes a brightness plus a
// normalised colour, so set each channel independently through color_brightness and white.
#include <algorithm>
#include "esphome.h"

inline void dh_apply_levels(esphome::light::LightState *light, float r, float g, float b, float w) {
  const float mx = std::max(std::max(r, g), std::max(b, w));
  auto call = light->make_call();
  if (mx <= 0.0f) {
    call.set_state(false);
    call.perform();
    return;
  }
  const float rgb = std::max(r, std::max(g, b));
  call.set_state(true);
  call.set_brightness(mx / 100.0f);
  if (rgb > 0.0f) {
    call.set_rgb(r / rgb, g / rgb, b / rgb);
    call.set_color_brightness(rgb / mx);
  } else {
    call.set_color_brightness(0.0f);
  }
  call.set_white(w / mx);
  call.set_transition_length(150);
  call.perform();
}

// Same for an RGB light (no white channel): r, g, b are 0-100 %.
inline void dh_apply_rgb(esphome::light::LightState *light, float r, float g, float b) {
  const float mx = std::max(r, std::max(g, b));
  auto call = light->make_call();
  if (mx <= 0.0f) {
    call.set_state(false);
    call.perform();
    return;
  }
  call.set_state(true);
  call.set_brightness(mx / 100.0f);
  call.set_rgb(r / mx, g / mx, b / mx);
  call.set_transition_length(150);
  call.perform();
}

// Target levels (0-100 %) of an RGBW light; all zero while it is off.
inline void dh_read_levels(esphome::light::LightState *light, float *out) {
  const auto &v = light->remote_values;
  if (!v.is_on()) {
    out[0] = out[1] = out[2] = out[3] = 0.0f;
    return;
  }
  const float br = v.get_brightness();
  const float cb = v.get_color_brightness();
  out[0] = roundf(br * cb * v.get_red() * 100.0f);
  out[1] = roundf(br * cb * v.get_green() * 100.0f);
  out[2] = roundf(br * cb * v.get_blue() * 100.0f);
  out[3] = roundf(br * v.get_white() * 100.0f);
}

// ---- Wall-switch dimming (Switch N -> zone N) -------------------------------------------------
// Hold: ramp the zone up or down while the switch is held, opposite to the last hold (up from off,
// down from full). Double click: fade to 100 %, or to off if it is already at 100 %.
namespace dh {
constexpr int ZONES = 8;
constexpr float RAMP_STEP = 0.02f;   // per tick of the 50 ms interval: 0 -> 100 % in about 2.5 s
constexpr float RAMP_MIN = 0.02f;    // a hold never switches the light off
struct Ramp { bool active = false; int8_t dir = 1; };
static Ramp ramps[ZONES];

inline float target_level(esphome::light::LightState *l) {
  const auto &v = l->remote_values;
  return v.is_on() ? v.get_brightness() : 0.0f;
}
inline void hold_start(int i, esphome::light::LightState *l) {
  Ramp &r = ramps[i];
  const float b = target_level(l);
  if (b <= RAMP_MIN) r.dir = 1;
  else if (b >= 0.99f) r.dir = -1;
  else r.dir = -r.dir;
  r.active = true;
}
inline void hold_end(int i) { ramps[i].active = false; }
inline void ramp_tick(esphome::light::LightState *const *lights) {
  for (int i = 0; i < ZONES; i++) {
    if (!ramps[i].active) continue;
    const float b = std::min(1.0f, std::max(RAMP_MIN, target_level(lights[i]) + ramps[i].dir * RAMP_STEP));
    auto call = lights[i]->make_call();
    call.set_state(true);
    call.set_brightness(b);
    call.set_transition_length(50);
    call.perform();
  }
}
inline void double_click(esphome::light::LightState *l) {
  auto call = l->make_call();
  if (target_level(l) >= 0.99f) call.set_state(false);
  else { call.set_state(true); call.set_brightness(1.0f); }
  call.set_transition_length(1000);
  call.perform();
}
}  // namespace dh
