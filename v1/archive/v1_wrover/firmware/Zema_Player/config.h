#pragma once
// Zema build options. Change here, not in the main sketch.

// ---- Screen: pick ONE
#define DISPLAY_SH1106      // 1.3" 128x64 I2C OLED on J2 (default, U8g2)
// #define DISPLAY_ST7789   // 240x240 / 240x135 SPI TFT on J3 (Adafruit ST7735 and ST7789 library)
#define TFT_W 240
#define TFT_H 240

// ---- Battery (single 18650, protected). Volts at the cell.
// The AP2112K LDO drops ~0.25 V at 250 mA, and the ESP32 is stable to ~3.0 V,
// so usable energy ends near 3.3 V. Cut off before that.
#define VBAT_DIVIDER      2.0f    // 100k / 100k
#define VBAT_CAL          1.000f  // trim after measuring with a meter (test plan T4)
#define VBAT_LOW_WARN     3.55f   // show "LOW" and blink the icon
#define VBAT_CUTOFF       3.40f   // amp off, save state, deep sleep
#define VBAT_CUTOFF_COUNT 5       // consecutive 1 s readings below cutoff before sleeping

// ---- Audio
#define VOL_MAX           21      // ESP32-audioI2S volume scale
#define VOL_DEFAULT       10
#define AMP_POP_MS        40      // settle time between DAC start and amp enable

// ---- Wi-Fi sync fallback hotspot
#define AP_SSID  "Zema-Sync"
#define AP_PASS  "zema1234"       // change before you show it to anyone
