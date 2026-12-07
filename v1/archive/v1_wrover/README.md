# Zema: pocket music player (ESP32-WROVER-E · PCM5102A · TPA6111A2 · 18650)

Custom 2-layer PCB and firmware for a hand-soldered pocket player with three modes:

1. **SD player:** MP3 / AAC / FLAC / WAV from microSD to the 3.5 mm jack.
2. **Bluetooth speaker:** pair a phone with "Zema" and play Spotify (or any app) through the headphone output, title and artist on screen.
3. **Wi-Fi sync:** drag-and-drop songs onto the card from a phone or laptop at http://zema.local (or the "Zema-Sync" hotspot).

Spotify is reached over Bluetooth because its on-device SDK is licensed only to certified manufacturers.

## Status

| Item | State |
|---|---|
| Schematic | Done, ERC 0 |
| PCB rev A | Routed, DRC 0 errors, JLCPCB Gerbers in `pcb/kicad/` |
| Firmware 1.0 | Written, syntax-checked for both display options; not yet run on hardware |
| Enclosure | Parametric CAD done: 6 STEP parts + reference assembly, 0 interferences (`cad/`, see `cad/ASSEMBLY_GUIDE.md`) |
| Build and test | Pending, follow `test/TEST_PLAN.md` |

## Folder map

```
06_zema-audio-player/
├─ README.md                 this file
├─ materials.txt             parts list, have / buy
├─ pcb/
│  ├─ PCB_SPEC.md            circuit, power-chain decisions, pin map
│  └─ kicad/                 Zema.kicad_pro/.sch/.pcb, custom symbols, Gerber zip, DRC report
├─ firmware/Zema_Player/     Zema_Player.ino, pins.h, config.h, display.h
├─ cad/                      step/ parts + assembly, renders/, source/zema_cad.py, ASSEMBLY_GUIDE.md
├─ docs/                     schematic PDF, board renders
└─ test/TEST_PLAN.md         bring-up checklist with blank result fields
```

## Hardware summary

- ESP32-WROVER-E (8 MB PSRAM, Bluetooth Classic) on the WROOM-32E land pattern, antenna over the board edge.
- USB-C (5.1 kΩ CC) → 0.5 A polyfuse → CH340C with DTR/RTS auto-program.
- 18650 protected cell, TP4056 at 580 mA, DW01A + FS8205A protection, AO3401A + SS14 load sharing.
- Two AP2112K-3.3 LDOs: one digital, one audio-only.
- PCM5102A → RC filter → TPA6111A2 (SOIC-8) → 220 µF → CUI SJ1-3525N jack with plug detect (amp is shut down with no plug).
- microSD (SDMMC 1-bit), EC11 volume encoder, PREV / NEXT / MODE buttons, slide power switch.
- Display: 1.3" SH1106 I2C OLED (default) or 1.3" ST7789 SPI TFT, lid-mounted on a short cable.

Everything is 0805 or a leaded package, so the whole board can be hand-soldered. See `pcb/PCB_SPEC.md`.

## Firmware

Arduino IDE, board "ESP32 Wrover Module", partition "Huge APP (3MB No OTA/1MB SPIFFS)", PSRAM enabled.

Libraries: ESP32-audioI2S (schreibfaul1), ESP32-A2DP and arduino-audio-tools (pschatzmann),
U8g2 (OLED) or Adafruit ST7735 and ST7789 + Adafruit GFX (TFT), ESPAsyncWebServer + AsyncTCP.

Set options in `config.h`: display type, battery calibration and cut-off, hotspot password. Optional
`secrets.h` with `WIFI_SSID` / `WIFI_PASS` lets Wi-Fi sync join your router (it is gitignored).

Controls: encoder = volume, push = play/pause, PREV / NEXT = tracks, hold MODE 2 s = next mode.
Battery: % from the 18650 curve, "+" while on USB, blink below 3.55 V, deep sleep below 3.40 V
(wakes on MODE or when USB is plugged in). Unplugging the headphones pauses and mutes the amp.

Planned 1.1: output to Bluetooth earbuds (A2DP source).
