#pragma once
// Zema pocket player - pin map for Zema PCB rev A (ESP32-WROVER-E, 8 MB PSRAM)
// Matches pcb/kicad/Zema.kicad_sch. IO16/IO17 are used by the PSRAM: do not use.

// ---- Audio: I2S -> PCM5102A -> TPA6111A2 -> SJ1-3525N jack
#define I2S_BCLK      26
#define I2S_LRCK      25
#define I2S_DOUT      22
#define AMP_SD        21   // TPA6111A2 SHUTDOWN: HIGH = amp off, LOW = amp on (10k pull-up on PCB)
#define JACK_DET      39   // jack TN switch: HIGH = plug inserted, LOW = no plug (100k pull-up)

// ---- microSD, SDMMC 1-bit (fixed ESP32 pins). D0 = IO2 is a strapping pin: its pull-up is DNP.
#define SD_CLK        14
#define SD_CMD        15
#define SD_D0          2

// ---- Display headers (shared bus)
//  J2  4-pin  SH1106 1.3" I2C OLED : GND VCC SCL SDA
//  J3  8-pin  ST7789 SPI TFT       : GND VCC SCK MOSI RST DC CS BL
#define DISP_SDA_MOSI 18
#define DISP_SCL_SCK  19
#define TFT_CS         5
#define TFT_DC         4
#define TFT_RST       23

// ---- Controls
#define ENC_A         32   // EC11 encoder, RC-filtered on PCB
#define ENC_B         33
#define ENC_SW        27   // push: play / pause
#define BTN_PREV      13   // active LOW (pull-up)
#define BTN_NEXT      12   // strapping pin: 10k pull-down on PCB, button pulls HIGH
#define BTN_MODE       0   // BOOT button = MODE (hold 2 s), active LOW

// ---- Power sensing (100k/100k dividers -> ADC1)
#define VBAT_ADC      34   // battery voltage / 2
#define USB_SENSE     35   // VBUS / 2: HIGH = USB power present
