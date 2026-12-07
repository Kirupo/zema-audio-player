# Zema Slim: bring-up test plan

Board: ZemaSlim rev B · Firmware: ZemaSlim_Player 2.0 · Tester: ________ · Date: ________

Equipment: multimeter, USB-C cable + USB power meter, 32 Ω earphones, microSD with the `/MP3` folder, phone.
Fill every **Result** cell; don't start a block while the one before it has a FAIL.

## A. Bare board (no modules, no battery)

| # | Test | How | Expected | Result | P/F |
|---|---|---|---|---|---|
| A1 | VBAT–GND | Ohms, switch ON | > 100 kΩ | | |
| A2 | 3V3–GND | Ohms at the XIAO 3V3 hole | open | | |
| A3 | Key ladder | Ohms KEYS–GND pressing each key | 0 / 2.2k / 4.7k / 10k / 22k (≈ ‖ 10k pull-up) | | |
| A4 | Audio path | Ohms jack T–GND, R1–GND | ≈ 10 kΩ each | | |

## B. Power (modules fitted, battery on J1)

| # | Test | How | Expected | Result | P/F |
|---|---|---|---|---|---|
| B1 | Off current | Switch OFF | 0 mA from the battery | | |
| B2 | Idle current | Switch ON, paused, screen on | 40–70 mA | | |
| B3 | Battery reading | Serial log vs meter, set VBAT_CAL | within ± 30 mV | | |
| B4 | Charging | USB-C in, switch ON | XIAO charge LED on; cell voltage rises | | |

## C. Firmware

| # | Test | How | Expected | Result | P/F |
|---|---|---|---|---|---|
| C1 | Boot | Serial monitor | "Zema Slim FW 2.0 tracks N" with N = files on the card | | |
| C2 | Screen | Look | Title bar, battery %, "Press PLAY" | | |
| C3 | Keys | Press each; long-press PLAY, NEXT, PREV | Right action each time, no misreads in 50 presses | | |
| C4 | Sync | Hold PLAY → phone on "Zema-Sync" → 192.168.4.1 → upload playlist.csv | Titles shown after leaving sync | | |

## D. Audio and runtime

| # | Test | How | Expected | Result | P/F |
|---|---|---|---|---|---|
| D1 | Playback | PLAY with earphones | Clean stereo, both channels | | |
| D2 | Hum / hiss | Pause, volume 26 | No audible hum, faint hiss at most | | |
| D3 | Pop | Switch ON/OFF with earphones in | Small click only | | |
| D4 | Track change | NEXT ×10, PREV ×10 | Correct titles and numbers | | |
| D5 | Auto-advance | Let a song end | Next song starts, number +1 | | |
| D6 | Runtime | Full charge, play at volume 15, screen auto-off | Record hours (target ≥ 15 h) | | |

## E. Enclosure

| # | Test | How | Expected | Result | P/F |
|---|---|---|---|---|---|
| E1 | Fit | Close and screw | No rattle, PCB clamped, lid flush | | |
| E2 | Ports | Plug USB-C, earphones; swap the microSD | All reach without force | | |
| E3 | Keys | Press each cap | Clicks, returns, no sticking | | |
| E4 | Thickness | Calipers | ≤ 16 mm | | |

Signed off: ________ · Date: ________
