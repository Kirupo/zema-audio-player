# Zema Version 2: pocket music player with a 2.0" colour screen and Bluetooth

> This is **Version 2** of the repo (files keep the internal name `ZemaV3`). Version 1 is in [`../v1`](../v1/README.md).
> The FlatCAM `.nc` G-code is not included: re-run `pcb/flatcam/zema_v3_flatcam.FlatScript` in FlatCAM to generate it.


52 x 96 mm 2-layer board, chips soldered straight to the board in the same style as MediTracker v2: copper fill on both sides,
0805 parts, 3D models, and the lion + "K. GIRMA" mark. Plays MP3s from microSD to the 3.5 mm jack or to
Bluetooth headphones. Every part can be soldered by hand; the finest pitch is the 0.5 mm display FPC connector (drag-solder with flux).

**Cost-down revision (Dec 2026):** the ready-made display module was replaced by a bare panel on a 14-pin FPC connector (J5) with its own backlight switch (Q1, R30, R31), and the ESP32 is now the cheaper N4 (no PSRAM). Parts cost dropped from about $28 to $18 per unit at 10 pcs and from $19 to $13 at 100 pcs (see the cost table below). The microSD slot is unchanged: owners load their own music.

![PCB top](docs/ZemaV3_pcb_top.png)

| | Version 1, "Slim" (`../v1`) | **Version 2 (this folder)** |
|---|---|---|
| Screen | 0.96" mono OLED, about 15 % of the top | **2.0" IPS colour 240x320 bare panel (EastRising ER-TFT020-3) on a 14-pin FPC, about 45 % of the top** |
| Brain | XIAO ESP32C3 module | **ESP32-WROOM-32E-N4 on the board** (Bluetooth Classic, so A2DP works) |
| Audio | DFPlayer Mini module | **PT8211 I2S DAC + TDA1308 headphone amp** |
| Power | XIAO charger | **TP4056 (580 mA) + AP2112K 3.3 V**, USB-C (charging only) |
| Board | 80 x 50, modules on headers | **52 x 96, chips on the board, GND pour both sides** |
| Case | 83.8 x 53.8 x 15.8 | **55.8 x 106.8 x 15.4** (extra length houses the ESP32 antenna) |

## Status

| Item | State |
|---|---|
| Schematic (`pcb/kicad/ZemaV3.kicad_sch`) | Done. ERC 0. All 194 pin-to-net connections checked by script against the design |
| PCB | Re-routed for the cost-down revision (hand fan-out at the 0.5 mm FPC connector, the rest by Freerouting, CC1 by hand). **DRC 0 errors, 0 unconnected, schematic parity OK**, 6 warnings accepted (see below) |
| Gerbers | `pcb/kicad/ZemaV3_JLCPCB_gerbers.zip` (upload as-is), loose files + drill maps in `pcb/kicad/gerber/` |
| Enclosure | `cad/`: base, lid (now with a frame that holds the bare panel under the window), key cap, acrylic window (STEP + STL), assembly, fit check: 0 interferences |
| FlatCAM G-code | **Re-run the script** (`pcb/flatcam/zema_v3_flatcam.FlatScript`): the Gerbers and drill file next to it are new, the `.nc` files are from the old board |
| Firmware 3.0 | **Not written yet.** v2 firmware will not run on this board (different chip, display and audio) |

## Parts cost per unit (USD, Dec 2026, before shipping/duty/packaging)
| | @10 | @100 | @1000 |
|---|---|---|---|
| v3 before cost-down (module display, N8R2) | 28.32 | 19.03 | 17.06 |
| **v3 now (bare panel, N4)** | **~18.2** | **~13.0** | **~12.1** |
| Lite idea (ESP32-C3, 0.96" OLED, wired only) | ~15.5 | ~9.3 | ~8.7 |

ESP32-N4 and bare-panel prices are LCSC / BuyDisplay listings; battery, case, PCB and assembly are estimates. Get a real JLCPCB quote before you rely on them.

## Pin map (ESP32)
| Function | GPIO |
|---|---|
| SPI SCK / MOSI / MISO (display + microSD shared) | 18 / 23 / 19 |
| LCD CS / DC / RST / backlight PWM (through Q1) | 5 / 21 / 4 / 17 |
| SD CS / card detect | 13 / 22 |
| I2S BCK / WS / DATA to PT8211 | 26 / 25 / 27 |
| Keys (5 on one ADC ladder: 0 / 2.2k / 4.7k / 10k / 22k) | 36 (VP) |
| Battery voltage (VSYS / 2) / USB present (VBUS / 2) | 34 / 35 |
| Program header J3: GND 3V3 TX RX EN IO0 | use a 3.3 V USB-serial adapter; hold BOOT, tap RESET |

## Check against the handoff list and the FEDEVEL "How professionals use KiCad" video

| # | Check | Result | Note / fix |
|---|---|---|---|
| 1 | Ports line up with the case | PASS (model) | Case is generated from the PCB coordinates, so offsets are 0 by construction; fit check finds 0 interferences. **Panel size is from the ER-TFT020-3 datasheet; the slide-switch lever height is assumed: measure it** (numbers are at the top of `cad/source/zema_v3_cad.py`) |
| 2 | JLCPCB 2-layer limits | PASS | 0.2 mm clearance, 0.3 mm tracks (0.25 mm for the display/SPI nets, 0.2 mm only in the FPC fan-out), 0.8/0.4 and 0.6/0.3 mm vias, 0.22 mm copper-to-edge (JLC min 0.2) |
| 3 | IPC-2221 trace width for charge current | PASS | VBUS/VBAT/VSYS 0.8 mm; 580 mA needs about 0.25 mm on 1 oz outer copper for a 10 °C rise |
| 4 | Footprints from datasheets / IPC-7351 | PASS | KiCad library footprints, all "HandSolder" variants for 0805/SOT-23 |
| 5 | Hand-solderable | PASS (harder) | Hardest joint is now J5, the 0.5 mm FPC connector: drag-solder with flux and check for bridges with a loupe. Then the WROOM castellated pads (1.27 mm), microSD (1.1 mm) and the WROOM ground pad |
| 6 | Mill on the 3018 | **NO** | The 0.5 mm FPC pads (0.2 mm gaps) and the unplated vias make a milled board impractical. **Order the bare board from JLCPCB and hand-solder it.** The FlatCAM files are kept for practice boards only |
| 7 | Connectors at the board edge | PASS | USB-C, microSD, slide switch on the right edge, jack on top; WROOM antenna hangs off the bottom edge with no copper under it (Espressif guideline). Charge LEDs D1/D2 moved next to the USB-C port (lid pin-holes moved with them) |
| 8 | Audio ground | PASS (layout) | DAC + amp sit top-left, far from the ESP32 (bottom-right, back). DAC and amp each get their own ferrite-filtered supply. One solid GND plane (no split) |
| 9 | Decoupling at every IC | **FIX** | U1, U2, U4, U5, display and SD have caps next to the pins. **ESP32 C8/C9 sit at the LDO, about 20 mm from the module's 3V3 pin.** Fix: move one 10 µF + 100 nF next to U3 pin 2 and re-route that corner (waiting for your OK) |
| 10 | Mounting holes match the bosses | PASS | 3 x M2 (H1, H2, H3). H4 was removed because it hit the NEXT key |
| 11 | ERC / DRC / parity | PASS | ERC 0; DRC 0 errors / 0 unconnected; parity OK |
| V1 | Verified MPN for every part (video 01:35-02:00) | PARTIAL | MPNs are in `materials.txt`; not yet in the symbol fields. LCSC codes still to add |
| V2 | Project-local libraries (video 41:20) | PARTIAL | Custom symbols (PT8211, TDA1308) live in `ZemaV3.kicad_sym` (project table). Footprints still come from KiCad's global library |
| V3 | Jobset for outputs (video 43:30) | TODO | Gerbers were exported by script; a KiCad jobset (`.kicad_jobset`) would make it one click |

DRC warnings accepted: 4 x silkscreen at the board edge (edge-mounted USB-C, microSD, slide switch, jack, by design);
2 x "footprint differs from library" for U1 and U3, whose thermal-via drills were enlarged from 0.2 to 0.3 mm for JLCPCB (same as MediTracker).

## Files
```
v2/
├─ README.md, materials.txt
├─ pcb/kicad/   ZemaV3.kicad_pro/.sch/.pcb, ZemaV3.kicad_sym (project symbols), kg_lion.svg,
│               ZemaV3_JLCPCB_gerbers.zip, gerber/, drc_report.txt, routing/*.ses
├─ pcb/flatcam/ 3018 milling: zema_v3_flatcam.FlatScript (FlatCAM Evo 1.12) + G-code 1_top … 5_cutout.nc
├─ cad/         ZemaV3_PCB.step (KiCad export), step/ + stl/ (printed parts), source/zema_v3_cad.py, renders/
└─ docs/        ZemaV3_schematic.pdf, ZemaV3.glb (3D board), ZemaV3_pcb_top.png / _bottom.png
```
