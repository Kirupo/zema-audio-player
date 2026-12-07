#pragma once
// Zema Slim - settings

#define SYNC_SSID      "Zema-Sync"
#define SYNC_PASS      "zemazema"      // 8+ characters, change it

#define VOL_DEFAULT    15              // DFPlayer volume 0..30
#define VOL_MAX        26              // cap for 32-ohm earphones (hearing)
#define SCREEN_DIM_MS  20000           // OLED dims after 20 s without a key press
#define SCREEN_OFF_MS  60000           // and turns off after 60 s

// Battery (1S LiPo through VBAT/2)
#define VBAT_DIVIDER   2.0f
#define VBAT_CAL       1.000f          // trim with a meter (test plan B3)
#define VBAT_EMPTY     3.45f           // "empty" on the gauge; DFPlayer stops near 3.2 V
#define VBAT_FULL      4.15f

// Key ladder: ADC millivolts at the KEYS node (10k pull-up to 3.3 V).
// PLAY 0R -> 0 mV, VOL+ 2.2k -> 595, VOL- 4.7k -> 1055, PREV 10k -> 1650, NEXT 22k -> 2270, none -> ~3300 (clips at ~2500)
// Window edges are the midpoints. Re-measure with the KEYS line in the serial log if a key is misread.
#define KEY_EDGES      {300, 825, 1350, 1960, 2420}
#define LONG_PRESS_MS  1500
