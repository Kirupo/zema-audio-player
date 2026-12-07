#pragma once
// Thin screen driver: same calls for the SH1106 OLED and the ST7789 TFT.
// The UI is laid out on a 128x64 grid; the TFT scales it x SCALE.
#include "config.h"
#include "pins.h"

#if defined(DISPLAY_SH1106)
#include <Wire.h>
#include <U8g2lib.h>
class Screen {
  U8G2_SH1106_128X64_NONAME_F_HW_I2C d{U8G2_R0, U8X8_PIN_NONE, DISP_SCL_SCK, DISP_SDA_MOSI};
 public:
  void begin() { d.begin(); d.setContrast(160); }
  void clear() { d.clearBuffer(); }
  // size 1 = small (6x12), size 2 = title (7x14 bold)
  void text(int x, int y, uint8_t size, const char *s) {
    d.setFont(size == 2 ? u8g2_font_7x14B_tf : u8g2_font_6x12_tf);
    d.setCursor(x, y); d.print(s);
  }
  void hline(int x, int y, int w) { d.drawHLine(x, y, w); }
  void frame(int x, int y, int w, int h) { d.drawFrame(x, y, w, h); }
  void box(int x, int y, int w, int h) { d.drawBox(x, y, w, h); }
  void show() { d.sendBuffer(); }
  void off() { d.setPowerSave(1); }
};

#elif defined(DISPLAY_ST7789)
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
class Screen {
  Adafruit_ST7789 *d = nullptr;
  GFXcanvas16 *c = nullptr;           // full frame in PSRAM: no flicker
  static constexpr int SCALE = TFT_W / 128;
  uint16_t fg = 0xFFFF, bg = 0x0000;
 public:
  void begin() {
    SPI.begin(DISP_SCL_SCK, -1, DISP_SDA_MOSI, TFT_CS);
    d = new Adafruit_ST7789(&SPI, TFT_CS, TFT_DC, TFT_RST);
    d->init(TFT_W, TFT_H);
    d->setRotation(0);
    d->fillScreen(bg);
    c = new GFXcanvas16(TFT_W, TFT_H);
  }
  void clear() { c->fillScreen(bg); }
  void text(int x, int y, uint8_t size, const char *s) {
    c->setTextColor(size == 2 ? 0xFE60 : fg);    // title in amber
    c->setTextSize(size == 2 ? SCALE + 1 : SCALE);
    c->setCursor(x * SCALE, (y - (size == 2 ? 12 : 9)) * SCALE);   // U8g2 uses baseline y
    c->print(s);
  }
  void hline(int x, int y, int w) { c->drawFastHLine(x * SCALE, y * SCALE, w * SCALE, 0x7BEF); }
  void frame(int x, int y, int w, int h) { c->drawRect(x * SCALE, y * SCALE, w * SCALE, h * SCALE, fg); }
  void box(int x, int y, int w, int h) { c->fillRect(x * SCALE, y * SCALE, w * SCALE, h * SCALE, fg); }
  void show() { d->drawRGBBitmap(0, 0, c->getBuffer(), TFT_W, TFT_H); }
  void off() { d->enableSleep(true); }
};
#else
#error "Pick DISPLAY_SH1106 or DISPLAY_ST7789 in config.h"
#endif
