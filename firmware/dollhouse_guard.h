// Copyright (c) 2026 JRS. GPL-3.0.
#pragma once
// Light guard: keeps each room light and RGB strip off while its bank's measured supply is higher than the
// light's rated voltage (for example 12 V LEDs on a bank set to VIN with a 24 V input), and applies an optional
// per-light brightness cap. Set up by dollhouse_light_guard.yaml; fed by dollhouse_bank_sense.yaml.
//
// - Locked: the light's PWM outputs are held at 0 (max_power 0), and any attempt to turn it on is undone and
//   logged. It unlocks by itself once the bank's supply matches.
// - Until a bank's supply has been measured, or while it has none, its lights stay locked.
// - The cap is the output's max_power, so 100 % brightness means `cap` duty.
// LEDs can be damaged in the moment before the firmware reacts: the jumpers still matter.
#include <string>
#include "esphome.h"

namespace dhg {

struct Chan : public esphome::light::LightRemoteValuesListener {
  esphome::light::LightState *light{nullptr};
  esphome::output::FloatOutput *out[3]{};
  int nout{0};
  int bank{1};
  int rated{12};          // the light's voltage: 5, 12 or 24
  float cap{1.0f};        // brightness cap, 0-1
  int got{-1};            // last measured bank supply: -1 unknown, 0 none, 5, 12, 24
  bool locked{true};

  void apply() {
    for (int i = 0; i < nout; i++)
      out[i]->set_max_power(locked ? 0.0f : cap);
  }
  void force_off() {
    auto call = light->make_call();
    call.set_state(false);
    call.set_transition_length(0);
    call.perform();
  }
  void on_light_remote_values_update() override {
    if (locked && light->remote_values.is_on()) {
      if (got > rated)
        ESP_LOGW("guard", "%s not switched on: its bank has %d V, the light is rated %d V", light->get_name().c_str(), got, rated);
      else
        ESP_LOGW("guard", "%s not switched on: its bank has no supply yet", light->get_name().c_str());
      force_off();
    }
  }
};

inline Chan chans[10];
inline int nchan = 0;

inline void add(esphome::light::LightState *light, int bank, int rated, float cap_percent,
                esphome::output::FloatOutput *a, esphome::output::FloatOutput *b = nullptr,
                esphome::output::FloatOutput *c = nullptr) {
  if (nchan >= 10)
    return;
  Chan &ch = chans[nchan++];
  ch.light = light;
  ch.bank = bank;
  ch.rated = rated;
  ch.cap = std::min(1.0f, std::max(0.0f, cap_percent / 100.0f));
  for (auto *o : {a, b, c})
    if (o)
      ch.out[ch.nout++] = o;
  ch.apply();
  light->add_remote_values_listener(&ch);
}

// Called by the bank sense every 0.5 s with the bank's supply sorted into 0 (none), 5, 12 or 24 V.
inline void bank_update(int bank, int got) {
  for (int i = 0; i < nchan; i++) {
    Chan &ch = chans[i];
    if (ch.bank != bank || ch.got == got)
      continue;
    ch.got = got;
    const bool lock = got == 0 || got > ch.rated;
    const char *name = ch.light->get_name().c_str();
    if (lock && !ch.locked) {
      if (got)
        ESP_LOGE("guard", "%s locked off: bank %d has %d V, the light is rated %d V. Check the bank's jumper", name, bank, got, ch.rated);
      ch.locked = true;
      ch.apply();
      if (ch.light->remote_values.is_on())
        ch.force_off();
    } else if (!lock && ch.locked) {
      ch.locked = false;
      ch.apply();
      ESP_LOGI("guard", "%s ready (bank %d, %d V)", name, bank, got);
    }
    if (got && got < ch.rated)
      ESP_LOGW("guard", "%s is rated %d V but bank %d has %d V: it will be dim or dark", name, ch.rated, bank, got);
  }
}

// Summary for the "Light guard" text sensor.
inline std::string status() {
  std::string over, under;
  for (int i = 0; i < nchan; i++) {
    const Chan &ch = chans[i];
    if (ch.got > ch.rated)
      over += (over.empty() ? "" : ", ") + ch.light->get_name();
    else if (ch.got > 0 && ch.got < ch.rated)
      under += (under.empty() ? "" : ", ") + ch.light->get_name();
  }
  if (!over.empty())
    return "Locked (supply too high): " + over;
  if (!under.empty())
    return "Supply below rating: " + under;
  return "OK";
}

}  // namespace dhg
