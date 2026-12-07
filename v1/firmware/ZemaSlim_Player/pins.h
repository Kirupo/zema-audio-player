#pragma once
// Zema Slim - pin map (matches pcb/kicad/ZemaSlim.kicad_sch). Board: Seeed XIAO ESP32C3.
#define PIN_VBAT   2   // D0  VBAT/2 (100k/100k + 100nF); also holds strap GPIO2 high
#define PIN_KEYS   3   // D1  5-button resistor ladder (10k pull-up, 100nF)
#define PIN_BUSY   4   // D2  DFPlayer BUSY, LOW while playing
#define PIN_SDA    6   // D4  OLED
#define PIN_SCL    7   // D5  OLED
#define PIN_DF_TX 21   // D6  XIAO TX -> 1k -> DFPlayer RX
#define PIN_DF_RX 20   // D7  XIAO RX <- DFPlayer TX
