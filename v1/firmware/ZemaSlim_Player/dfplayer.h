#pragma once
// Minimal DFPlayer Mini driver (YX5200/MH2024K serial protocol, 9600 8N1). No library needed.
#include <Arduino.h>

namespace df {
HardwareSerial *port;

inline void cmd(uint8_t c, uint16_t p = 0, bool ack = false) {
  uint8_t f[10] = {0x7E, 0xFF, 0x06, c, (uint8_t)ack, (uint8_t)(p >> 8), (uint8_t)p, 0, 0, 0xEF};
  int16_t sum = 0; for (int i = 1; i < 7; i++) sum -= f[i];
  f[7] = (uint8_t)(sum >> 8); f[8] = (uint8_t)sum;
  port->write(f, 10);
  delay(20);                                  // module needs a gap between frames
}
inline void begin(HardwareSerial &s, int rx, int tx) { port = &s; s.begin(9600, SERIAL_8N1, rx, tx); delay(600); cmd(0x09, 2); }  // source = TF card
inline void playMp3Folder(uint16_t n) { cmd(0x12, n); }   // plays /MP3/nnnn.mp3 by file NAME, not copy order
inline void pause()  { cmd(0x0E); }
inline void resume() { cmd(0x0D); }
inline void volume(uint8_t v) { cmd(0x06, v); }
inline void eq(uint8_t e) { cmd(0x07, e); }               // 0 normal, 1 pop, 2 rock, 3 jazz, 4 classic, 5 bass
inline void queryCount() { cmd(0x48); }                    // reply 0x48: files on the TF card

// Reply parser: returns the command byte of a complete frame (0 if none), value in *val.
// 0x3D = track finished (TF), 0x48 = file count, 0x40 = error, 0x3A/0x3B = card in/out.
inline uint8_t poll(uint16_t *val) {
  static uint8_t b[10]; static uint8_t n = 0;
  while (port->available()) {
    uint8_t c = port->read();
    if (n == 0 && c != 0x7E) continue;
    b[n++] = c;
    if (n == 10) {
      n = 0;
      if (b[9] != 0xEF) continue;
      *val = (b[5] << 8) | b[6];
      return b[3];
    }
  }
  return 0;
}
}  // namespace df
