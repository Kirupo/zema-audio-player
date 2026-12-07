// Zema v3 pocket music player - firmware 3.0
// Board: ESP32-WROOM-32E-N4 (no PSRAM), ST7789 2.0" 240x320, microSD, PT8211 DAC + TDA1308, 5-key ADC ladder.
//
// Arduino IDE: board "ESP32 Dev Module", Partition Scheme "Huge APP (3MB No OTA/1MB SPIFFS)".
// Libraries: Adafruit GFX, Adafruit ST7735 and ST7789, arduino-audio-tools, arduino-libhelix, ESP32-A2DP.
//
// Keys                 Browser                         Now playing
//   PLAY  short        open folder / play track        pause / resume
//   PLAY  long         go to Now playing               back to browser
//   PLAY  hold 3 s     switch off (press PLAY to wake)
//   PREV / NEXT short  move up / down                  previous / next track
//   PREV  long         parent folder                   restart track
//   NEXT  long         page down                       -
//   VOL+ / VOL- short  volume                          volume
//   VOL+  long         backlight brightness step
//   VOL-  long         switch output: headphone jack <-> Bluetooth (restarts the player)

// The code is in player.cpp, folder_source.h, pins.h and config.h (all in this folder).
// setup() and loop() are in player.cpp.
