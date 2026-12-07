> This is **Version 1** of the repo. The newer design is in [`../v2`](../v2/README.md). Older prototype (ESP32-WROVER) kept in `archive/v1_wrover/`.

# Zema - Version 1 (internal name: "Slim"): credit-card-size pocket music player

83.8 × 53.8 × 15.8 mm (a bank card footprint), 0.96" OLED, five-key cross, 3.5 mm stereo out, microSD,
1200 mAh LiPo charged over USB-C. Custom 2-layer PCB, firmware and 3D-printed enclosure.
**Every part is sold by Vector4 Engineering, Addis Ababa** (`materials.txt`).

## Version history

| Version | Hardware | Why it changed |
|---|---|---|
| v1 (Nov 2026, `archive/v1_wrover/`) | Custom ESP32-WROVER board: PCM5102A DAC, TPA6111A2 headphone amp, CH340C, TP4056 + DW01A, 18650 cell, rotary encoder. Bluetooth-speaker mode + Wi-Fi sync. 104 × 78 × 38.6 mm case | Too thick for a pocket (the 18650 sets the height), and the DAC, amp, USB and charger chips are not sold in Ethiopia |
| **Slim (this folder, Version 1 of this repo)** | XIAO ESP32C3 (UI, charger, USB-C) + DFPlayer Mini (microSD, MP3 decode, 24-bit DAC) + SSD1306 OLED + flat 1200 mAh LiPo | 2.4× thinner, 60 % smaller footprint, all parts local. Bluetooth-speaker mode dropped: no module with Bluetooth Classic is in stock locally |

## Status

| Item | State |
|---|---|
| Schematic | Done, ERC 0 |
| PCB rev B (80 × 50 mm, 2 layers, all through-hole) | Routed, DRC 0 errors, schematic parity OK. Gerbers + drill: `pcb/kicad/ZemaSlim_JLCPCB_gerbers.zip` |
| Firmware 2.0 | Written, syntax-checked; not yet run on hardware |
| Enclosure | Base, lid, 5 key caps, 1 mm acrylic window: STEP + assembly, 0 interferences (`cad/`) |
| Build / test | Pending: `cad/ASSEMBLY_GUIDE.md`, `test/TEST_PLAN.md` |

## Folder map

```
06_zema-audio-player/
├─ README.md, materials.txt
├─ pcb/kicad/          ZemaSlim.kicad_pro/.sch/.pcb, ZemaSlim.pretty (XIAO, DFPlayer, OLED, switch), gerber/, DRC report
├─ firmware/           ZemaSlim_Player/ (.ino, pins.h, config.h, dfplayer.h) · tools/make_playlist.py
├─ cad/                step/ (parts + assembly), renders/, laser/ (window DXF), source/ (CadQuery), ASSEMBLY_GUIDE.md
├─ docs/               schematic PDF, PCB render
├─ test/TEST_PLAN.md
└─ archive/v1_wrover/  previous version, complete
```

## Design

| Block | Choice | Why |
|---|---|---|
| UI controller | Seeed XIAO ESP32C3: OLED, keys, battery gauge, playlist titles, Wi-Fi sync page | Charger, USB-C and 3.3 V regulator are built in, so the PCB has no SMD power parts |
| Audio | DFPlayer Mini over UART (9600 baud, raw frame protocol in `dfplayer.h`, no library); plays `/MP3/nnnn.mp3` by file name | Hardware MP3 decode + 24-bit DAC in 20 × 20 mm |
| Output | DAC L/R → 100 µF → TRRS jack (PJ-320E), 10 kΩ bleeders; R2 and sleeve tied to ground so TRS and TRRS plugs both work | DC-blocks the DAC; no pop from a floating cap |
| Keys | 5 keys on one ADC pin: 10 kΩ pull-up, 0 / 2.2 / 4.7 / 10 / 22 kΩ to ground (0 / 0.60 / 1.06 / 1.65 / 2.27 V), 100 nF | Frees GPIOs; windows ≥ 450 mV wide |
| Titles | DFPlayer cannot read file names, so `make_playlist.py` numbers the files and writes `playlist.csv`, uploaded to the XIAO flash in sync mode | |
| Power | 1S 1200 mAh LiPo → SS12D00 switch → VBAT (DFPlayer and XIAO BAT pads); VBAT/2 on ADC | Hard power switch: the DFPlayer idles at ~20 mA, so it cannot be "soft off" |
| Enclosure | Two-part PETG/PLA shell split at the PCB top; 4 × M2 screws from below clamp base, PCB and lid; laser-cut 1 mm acrylic window | 15.8 mm total: floor 1.0, LiPo 5.0, PCB 1.6, parts ≤ 5.0, lid 1.2 |

Estimated runtime: DFPlayer ~25 mA + XIAO ~20 mA (Wi-Fi off) + OLED ~8 mA → about 20 h on 1200 mAh (measured in test D).

## Use

1. Laptop: `python firmware/tools/make_playlist.py "C:/Music" E:/` (E: = the microSD card).
2. Flash `firmware/ZemaSlim_Player` (Arduino IDE, board "XIAO_ESP32C3", library U8g2).
3. Hold PLAY 1.5 s → sync mode → phone joins "Zema-Sync" → http://192.168.4.1 → upload `playlist.csv`.
4. Keys: PLAY play/pause · VOL+ / VOL- · PREV / NEXT · hold NEXT shuffle · hold PREV EQ preset.
