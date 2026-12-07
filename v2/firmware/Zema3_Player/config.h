#pragma once
// Zema v3 player - settings you may want to change

#define FW_VERSION       "3.0"

// ---- Display ----
#define LCD_ROTATION     2        // 180 deg: the FPC tail of the panel points to the top of the board
#define LCD_SPI_HZ       40000000
#define LCD_INVERT       1        // IPS panels need colour inversion on

// ---- Backlight (PWM on Q1) ----
#define BL_PWM_HZ        5000
#define BL_PWM_BITS      8
#define BL_LEVELS        {20, 60, 120, 200, 255}   // brightness steps, long-press VOL+ cycles them
#define BL_DEFAULT_STEP  2
#define BL_DIM_LEVEL     12
#define SCREEN_DIM_MS    20000    // dim after 20 s without a key press
#define SCREEN_OFF_MS    60000    // backlight off after 60 s (music keeps playing)

// ---- microSD ----
#define SD_SPI_HZ        20000000
#define SD_DET_ACTIVE_LOW 1       // card-detect pin reads LOW when a card is inserted
#define MAX_ENTRIES      200      // files + folders listed per folder

// ---- Audio ----
#define VOL_STEPS        20       // 0..20 on screen
#define VOL_DEFAULT      8
#define VOL_MAX_WIRED    16       // cap for 32-ohm earphones on the TDA1308 (hearing). Bluetooth uses the full range
#define BT_DEFAULT_NAME  ""       // name of your Bluetooth headphones. Empty = connect to the first headphones found

// ---- Battery (1S LiPo, read through VSYS/2) ----
#define VBAT_DIVIDER     2.0f
#define VBAT_CAL         1.000f   // trim with a meter: measured / shown
#define VBAT_EMPTY       3.40f
#define VBAT_FULL        4.15f
#define VBAT_SHUTDOWN    3.30f    // save state and go to deep sleep below this
#define USB_PRESENT_MV   1800     // VBUS/2 above this = charger plugged in

// ---- Keys: ADC millivolts at the KEYS node (10k pull-up to 3.3 V) ----
// PLAY 0R -> 0 mV, VOL+ 2.2k -> 595, VOL- 4.7k -> 1055, PREV 10k -> 1650, NEXT 22k -> 2270, none -> ~3300
// Window edges are the midpoints. If a key is misread, watch the "keys mV" line in the serial log.
#define KEY_EDGES        {300, 825, 1350, 1960, 2420}
#define KEY_DEBOUNCE_MS  40
#define LONG_PRESS_MS    800
#define POWER_OFF_MS     3000     // hold PLAY this long to switch off (deep sleep). Press PLAY to wake
