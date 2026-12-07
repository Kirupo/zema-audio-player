# Zema rev A: circuit and PCB specification

2-layer FR-4, 1.6 mm, 1 oz, 92 × 72 mm, r 4 mm corners. JLCPCB standard rules: 0.2 mm track / 0.2 mm clearance
(USB 0.2 / 0.15), 0.6 / 0.3 mm vias. ERC 0, DRC 0 errors. Every part is hand-solderable: 0805 passives,
SOIC / TSSOP / SOT / ESOP packages, no QFN. Exposed pads (TP4056, ESP32) are soldered from the back through
0.3 mm thermal vias.

## Block diagram

```
USB-C ─ F1 500 mA ─ VBUS_F ─┬─ CH340C ── auto-program (Q1/Q2) ── ESP32-WROVER-E
                            ├─ TP4056 (580 mA) ─ BATP ─ 18650 ─ DW01A + FS8205A (low side)
                            └─ SS14 ─┐
                       BATP ─ AO3401A ┴─ SYS ─ slide switch ─ VSW ─┬─ AP2112K-3.3 → +3V3  (digital)
                                                                  └─ AP2112K-3.3 → +3V3A (audio)
ESP32 I2S ─ PCM5102A ─ RC 470 Ω / 2.2 nF ─ 1 µF ─ TPA6111A2 (gain 0.34) ─ 220 µF ─ SJ1-3525N jack
```

## Power chain decisions

| Choice | Why |
|---|---|
| 18650 protected cell, PCB holder | 3000 mAh class for ~10 h playback, cheap and replaceable locally. Holder on the bottom side keeps the top free for controls. |
| TP4056, PROG 2 kΩ (580 mA) | ~0.2 C charge for a 3000 mAh cell keeps the ESOP-8 under 60 °C on a 2-layer board. |
| DW01A + FS8205A | Over-charge, over-discharge (~2.4 V) and short-circuit protection on the low side, on top of the cell's own protection. |
| AO3401A + SS14 load sharing | With USB in, SYS runs from VBUS through the Schottky and the P-FET disconnects the cell, so the charger sees a clean CV/CC load and terminates correctly. |
| Two AP2112K-3.3 LDOs instead of a buck-boost | The QFN buck-boost (TPS63001) is not hand-solderable. The ESP32 runs to ~3.0 V and the LDO drops ~0.25 V, so the cell is usable to ~3.3 V; firmware cuts off at 3.40 V. Lost capacity is under 5 % of a Li-ion discharge curve. A separate +3V3A rail keeps Wi-Fi/BT current spikes out of the DAC and amp. |
| Slide switch after load sharing | Hard off for storage; charging still works with the switch off. |

## Pin map (ESP32-WROVER-E)

| Function | GPIO | Notes |
|---|---|---|
| I2S BCLK / LRCK / DOUT | 26 / 25 / 22 | to PCM5102A |
| AMP_SD | 21 | TPA6111A2 SHUTDOWN, HIGH = off, 10 kΩ pull-up |
| JACK_DET | 39 | HIGH = plug in (TN switch opens), 100 kΩ pull-up |
| SD CLK / CMD / D0 | 14 / 15 / 2 | SDMMC 1-bit; D0 pull-up DNP (IO2 is a strapping pin) |
| Display SDA-MOSI / SCL-SCK | 18 / 19 | J2 SH1106 I2C (4-pin) or J3 ST7789 SPI (8-pin) |
| TFT CS / DC / RST | 5 / 4 / 23 | J3 only |
| Encoder A / B / SW | 32 / 33 / 27 | RC debounce |
| PREV / NEXT / MODE | 13 / 12 / 0 | NEXT has a pull-down (strapping pin), MODE = BOOT |
| VBAT_SENSE / USB_SENSE | 34 / 35 | 100k/100k dividers |
| IO16 / IO17 | NC | used by PSRAM |

## Layout

- ESP32 antenna overhangs the right edge; no copper under it, no screws or metal within 10 mm.
- Audio (U7, U8, J5) sits bottom right on its own LDO and a solid ground pour, away from the CH340 and USB.
- USB-C fan-out is hand-routed (D+/D− pairs joined on opposite layers, 0.2 mm, CC to 5.1 kΩ).
- Power nets 0.6 mm, 3.3 V rails 0.4 mm, signals 0.25 mm, GND pours on both layers with stitching.
- WROVER-E uses the WROOM-32E land pattern (identical pads; 8 MB PSRAM module is taller, 3.2 mm).

## Display options

| Option | Header | Firmware |
|---|---|---|
| SH1106 1.3" 128×64 I2C OLED (default) | J2: GND VCC SCL SDA | `DISPLAY_SH1106` |
| ST7789 1.3" 240×240 SPI TFT | J3: GND VCC SCK MOSI RST DC CS BL | `DISPLAY_ST7789` |

A salvaged phone screen is not supported: phone panels use MIPI-DSI, which the ESP32 has no hardware for.
