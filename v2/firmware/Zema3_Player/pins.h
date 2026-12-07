#pragma once
// Zema v3 board pin map (ESP32-WROOM-32E-N4). Matches pcb/kicad/ZemaV3.kicad_sch.

// Shared SPI bus: display + microSD
#define PIN_SPI_SCK    18
#define PIN_SPI_MOSI   23
#define PIN_SPI_MISO   19

// ST7789 2.0" 240x320 bare panel on J5
#define PIN_LCD_CS      5
#define PIN_LCD_DC     21
#define PIN_LCD_RST     4
#define PIN_LCD_BL      2   // gate of Q1 (low-side switch on LED-), 10k pull-down R31. HIGH = backlight on

// microSD (J6)
#define PIN_SD_CS      13
#define PIN_SD_DET     22   // card-detect switch, 10k pull-up R24

// PT8211 DAC (LSB-justified I2S)
#define PIN_I2S_BCK    26
#define PIN_I2S_WS     25
#define PIN_I2S_DOUT   27

// Analog inputs (ADC1 only, so they keep working while Bluetooth runs)
#define PIN_KEYS       36   // 5-key resistor ladder, 10k pull-up R25
#define PIN_BAT        34   // VSYS / 2 (R6/R7 100k/100k)
#define PIN_USB        35   // VBUS / 2 (R8/R9 100k/100k)
