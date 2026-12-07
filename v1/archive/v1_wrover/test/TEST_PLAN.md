# Zema rev A: bring-up and test plan

Board: Zema PCB rev A · Firmware: Zema_Player 1.0 · Tester: ________ · Date: ________

Equipment: bench supply with current limit, multimeter, USB-C cable + 5 V USB meter, protected 18650 cell,
wired headphones, 16–32 GB microSD (FAT32), phone with Bluetooth, laptop with Arduino IDE.

Rules: fill every **Result** cell with the measured value, then mark PASS/FAIL. Do not move to the next block
while a block has a FAIL. Write what you changed in the Notes column.

---

## A. Bare board (before any soldering)

| # | Test | How | Expected | Result | P/F | Notes |
|---|---|---|---|---|---|---|
| A1 | Visual | Loupe over all pads, vias, silkscreen | No bridges, no missing mask, holes drilled | | | |
| A2 | VBUS–GND | Meter, ohms, J1 VBUS pad to GND | Open (> 1 MΩ) | | | |
| A3 | +3V3–GND | U4 pin 5 to GND | Open | | | |
| A4 | +3V3A–GND | U5 pin 5 to GND | Open | | | |
| A5 | BATP–BATN | BT1 + to BT1 − | Open | | | |

## B. Power stage (solder in this order: F1, J1, U2, R5, LEDs, U3, Q3, Q4, D3, SW1, U4, U5 + caps)

| # | Test | How | Expected | Result | P/F | Notes |
|---|---|---|---|---|---|---|
| B1 | USB inrush | Bench 5 V, limit 200 mA, into J1 (no cell) | < 30 mA, no heat | | | |
| B2 | VBUS_F | Meter at F1 pad 2 | 4.9–5.1 V | | | |
| B3 | SYS on USB | D3 cathode, SW1 on | 4.5–4.8 V (5 V − Schottky) | | | |
| B4 | +3V3 | U4 out | 3.25–3.35 V | | | |
| B5 | +3V3A | U5 out | 3.25–3.35 V | | | |
| B6 | Charge current | USB meter, cell at ~3.7 V inserted | 520–640 mA (set 580 mA by R5 = 2 kΩ) | | | |
| B7 | Charge LED | Cell charging / full | Red on while charging, green when full | | | |
| B8 | Charge end | Cell voltage at green LED | 4.15–4.21 V | | | |
| B9 | Load sharing | Unplug USB while measuring SYS | SYS switches to cell voltage, no reset | | | |
| B10 | Reverse leak | USB off, switch off, current from cell | < 10 µA | | | |
| B11 | Over-discharge | Bench supply as cell, ramp down | Output cuts at 2.3–2.5 V (DW01A) | | | |

## C. MCU and USB (solder U1, Q1, Q2, U6, R/C around them)

| # | Test | How | Expected | Result | P/F | Notes |
|---|---|---|---|---|---|---|
| C1 | USB enumerate | Plug into laptop | "USB-SERIAL CH340" port appears | | | |
| C2 | Auto-program | Upload Blink-style sketch, no buttons | Upload succeeds without holding BOOT | | | |
| C3 | Idle current | USB meter, blank sketch | 40–80 mA | | | |
| C4 | Reset button | Press SW2 | ESP32 reboots (serial banner) | | | |
| C5 | PSRAM | `ESP.getPsramSize()` | 8 388 608 bytes (4 MB usable in Arduino is fine) | | | |

## D. Inputs, sensing, display

| # | Test | How | Expected | Result | P/F | Notes |
|---|---|---|---|---|---|---|
| D1 | VBAT reading | Compare screen / serial vs meter at cell | Within ±30 mV after setting VBAT_CAL | | | |
| D2 | VBAT_CAL value | VBAT_CAL = meter ÷ reading | 0.95–1.05 | | | |
| D3 | USB_SENSE | Plug / unplug USB | "+" appears / disappears in battery icon | | | |
| D4 | Encoder | Turn 10 detents CW, then CCW | Volume +10 then −10, no skipped / double steps | | | |
| D5 | Encoder push | Press | Play / pause toggles | | | |
| D6 | PREV / NEXT | Press each | Previous / next track | | | |
| D7 | MODE | Hold 2 s | Reboots into next mode, mode saved after power cycle | | | |
| D8 | OLED | SH1106 on J2 | Text sharp, no missing rows | | | |
| D9 | TFT (option) | ST7789 on J3, `DISPLAY_ST7789` | Same UI, no flicker | | | |

## E. Audio

| # | Test | How | Expected | Result | P/F | Notes |
|---|---|---|---|---|---|---|
| E1 | Jack detect | Plug / unplug headphones | JACK_DET HIGH with plug, "no headphones" shown without | | | |
| E2 | Amp mute | Meter on AMP_SD with no plug | 3.3 V (amp off) | | | |
| E3 | Amp on | Plug in, play | AMP_SD 0 V | | | |
| E4 | Unplug pause | Unplug during playback | Playback pauses, amp off | | | |
| E5 | Pop on plug-in | Listen at volume 10 | No loud click | | | |
| E6 | Noise floor | Volume 0, headphones in, quiet room | No audible hiss or Wi-Fi buzz | | | |
| E7 | Max level | 1 kHz 0 dBFS file, 32 Ω load, AC volts | 0.7–1.0 Vrms, no clipping | | | |
| E8 | Channel check | L / R test file | Left in left, right in right | | | |

## F. Firmware modes

| # | Test | How | Expected | Result | P/F | Notes |
|---|---|---|---|---|---|---|
| F1 | SD play | MP3, AAC, FLAC, WAV files on card | All four play, title shown | | | |
| F2 | Auto-advance | Let a track end | Next track starts | | | |
| F3 | Resume | Power off mid-album, power on | Resumes the saved track and volume | | | |
| F4 | BT pair | Phone pairs with "Zema" | Paired, audio in headphones | | | |
| F5 | Spotify | Play from Spotify app | Title and artist on screen | | | |
| F6 | BT controls | Encoder, PREV, NEXT | Volume, previous, next on phone | | | |
| F7 | Wi-Fi hotspot | Join "Zema-Sync", open 192.168.4.1 | Upload page loads | | | |
| F8 | Upload | Drop a 5 MB MP3 | File listed, plays in SD mode | | | |
| F9 | Upload speed | Time the 5 MB file | Record kB/s | | | |

## G. Battery life and protection

| # | Test | How | Expected | Result | P/F | Notes |
|---|---|---|---|---|---|---|
| G1 | Run time SD | Full cell, SD mode, volume 10, headphones | Record hours (target ≥ 10 h on 3000 mAh) | | | |
| G2 | Run time BT | Full cell, BT mode, volume 10 | Record hours (target ≥ 7 h) | | | |
| G3 | Low warning | Bench supply as cell, lower to 3.55 V | Battery icon blinks | | | |
| G4 | Cut-off | Lower to 3.40 V for 5 s | "Battery empty", screen off, current < 1 mA | | | |
| G5 | Wake | Press MODE, then plug USB | MODE: back to sleep if still low. USB: boots | | | |
| G6 | Temperature | Thermometer / finger on U2 at full charge current | U2 < 60 °C | | | |

## H. Enclosure fit

| # | Test | How | Expected | Result | P/F | Notes |
|---|---|---|---|---|---|---|
| H1 | Board fit | Drop PCB onto standoffs | All 4 screws go in without forcing | | | |
| H2 | Openings | USB-C plug, microSD, jack, slide switch | All insert / move freely | | | |
| H3 | Buttons | Press each cap | One clean click, no sticking | | | |
| H4 | Wi-Fi / BT range | Closed case, phone 5 m away | No dropouts in 5 min of BT audio | | | |

---

## Summary

| Block | PASS | FAIL | Fixed by |
|---|---|---|---|
| A Bare board | | | |
| B Power | | | |
| C MCU / USB | | | |
| D Inputs / display | | | |
| E Audio | | | |
| F Firmware | | | |
| G Battery | | | |
| H Enclosure | | | |

Signed off: ________ · Date: ________
