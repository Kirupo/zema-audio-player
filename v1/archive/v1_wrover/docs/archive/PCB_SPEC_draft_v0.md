# Zema pocket player: circuit spec (JLCPCB 2-layer or 4-layer, about 60 x 40 mm)

- **MCU:** ESP32-WROVER-E (8 MB PSRAM, Bluetooth Classic for A2DP), antenna over the edge. USB-C -> CH340C auto-program.
- **Power:** 1S Li-ion (flat LiPo 1000-2000 mAh, JST-PH) -> protection (DW01A + FS8205A) -> charger TP4056 or MCP73831 from USB-C (STAT -> GPIO35) -> TPS63001 3.3 V buck-boost. Slide power switch. VBAT divider 100k/100k -> GPIO34.
- **Audio:** I2S (BCLK 26, LRCK 25, DOUT 22) -> PCM5102A DAC -> TPA6132A2 headphone amp (EN GPIO21) -> 3.5 mm TRS jack with a detect switch -> GPIO39.
- **Storage:** microSD socket, SDMMC 1-bit (CLK 14, CMD 15, D0 2), 10k pull-ups.
- **Display:** 4-pin I2C header for a 1.3" SH1106 OLED (SDA 18, SCL 19) + 8-pin header for a Nokia 5110 alternative.
- **Controls:** rotary encoder (A 32, B 33, SW 27), PREV GPIO13 (pull-up), NEXT GPIO12 (button to 3V3, 10k pull-down, because it's a strapping pin), MODE = BOOT/GPIO0.
- **Layout:** analog section (DAC, amp, jack) over an unbroken ground region, away from the ESP32 RF and the buck-boost inductor.
