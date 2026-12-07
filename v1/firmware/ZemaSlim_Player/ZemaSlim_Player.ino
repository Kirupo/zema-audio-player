/*
  Zema Slim - pocket music player. Firmware 2.0
  ---------------------------------------------------------------------------
  Seeed XIAO ESP32C3 + DFPlayer Mini (microSD, MP3 decode, 24-bit DAC) + 0.96" SSD1306 OLED,
  5 keys on one ADC pin, 1S LiPo charged over the XIAO USB-C. Every part is sold by Vector4 Engineering.

  Songs:   microSD, folder /MP3, files 0001.mp3, 0002.mp3 ... (tools/make_playlist.py prepares them)
  Titles:  /playlist.csv in the XIAO flash ("0001,Artist - Title"), uploaded in sync mode.
  Keys:    PLAY play/pause · hold PLAY = sync mode on/off · VOL+ / VOL- · PREV / NEXT
           hold NEXT = shuffle on/off · hold PREV = EQ preset
  Sync:    phone joins Wi-Fi "Zema-Sync", opens http://192.168.4.1, uploads playlist.csv.
           Wi-Fi is off the rest of the time (saves ~70 mA).

  Board: "XIAO_ESP32C3" (Arduino-ESP32 core 3.x). Library: U8g2. LittleFS + WebServer are built in.
  v1.0 (archive/v1_wrover) used a custom ESP32-WROVER + PCM5102A + TPA6111A2 board; those parts are
  not sold in Ethiopia, so v2 moves decoding into the DFPlayer and keeps the UI on the XIAO.
*/
#include <Arduino.h>
#include <Wire.h>
#include <U8g2lib.h>
#include <WiFi.h>
#include <WebServer.h>
#include <LittleFS.h>
#include <Preferences.h>
#include "pins.h"
#include "config.h"
#include "dfplayer.h"

U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);
WebServer web(80);
Preferences prefs;

// ---------------------------------------------------------------- state
uint16_t trackCount = 0, track = 1;
uint8_t  vol = VOL_DEFAULT, eqMode = 0;
bool     playing = false, shuffle = false, syncMode = false;
float    vbat = 4.0f;
uint32_t lastKeyMs = 0, playStartMs = 0;
String   title = "";

void startSync(); void stopSync();

const char *EQ_NAME[] = {"Normal", "Pop", "Rock", "Jazz", "Classic", "Bass"};

// ---------------------------------------------------------------- playlist (flash)
String titleFor(uint16_t n) {
  File f = LittleFS.open("/playlist.csv", "r");
  char key[6]; snprintf(key, sizeof key, "%04u,", n);
  if (f) {
    while (f.available()) {
      String line = f.readStringUntil('\n');
      if (line.startsWith(key)) { f.close(); line.trim(); return line.substring(5); }
    }
    f.close();
  }
  char t[16]; snprintf(t, sizeof t, "Track %u", n); return String(t);
}
uint16_t playlistLength() {
  File f = LittleFS.open("/playlist.csv", "r"); if (!f) return 0;
  uint16_t n = 0; while (f.available()) if (f.readStringUntil('\n').length() > 5) n++;
  f.close(); return n;
}

// ---------------------------------------------------------------- player
void playTrack(uint16_t n) {
  if (trackCount == 0) return;
  if (n < 1) n = trackCount;
  if (n > trackCount) n = 1;
  track = n; title = titleFor(n);
  df::playMp3Folder(n);
  playing = true; playStartMs = millis();
  prefs.putUShort("track", track);
}
void nextTrack() { playTrack(shuffle ? (uint16_t)random(1, trackCount + 1) : track + 1); }
void prevTrack() { playTrack(millis() - playStartMs > 3000 ? track : track - 1); }   // >3 s in: restart song
void togglePlay() {
  if (playing) { df::pause(); playing = false; }
  else if (millis() - playStartMs < 500 || title == "") playTrack(track);
  else { df::resume(); playing = true; }
}
void setVol(int v) { vol = constrain(v, 0, VOL_MAX); df::volume(vol); prefs.putUChar("vol", vol); }

// ---------------------------------------------------------------- battery
void readBattery() {
  uint32_t mv = 0; for (int i = 0; i < 8; i++) mv += analogReadMilliVolts(PIN_VBAT);
  float v = mv / 8.0f / 1000.0f * VBAT_DIVIDER * VBAT_CAL;
  vbat = 0.9f * vbat + 0.1f * v;
}
int batteryPct() { return constrain((int)((vbat - VBAT_EMPTY) / (VBAT_FULL - VBAT_EMPTY) * 100), 0, 100); }

// ---------------------------------------------------------------- keys (one ADC pin)
enum Key { K_NONE, K_PLAY, K_UP, K_DN, K_PREV, K_NEXT };
Key readKeyRaw() {
  const int edges[] = KEY_EDGES;
  int mv = analogReadMilliVolts(PIN_KEYS);
  for (int i = 0; i < 5; i++) if (mv < edges[i]) return (Key)(i + 1);
  return K_NONE;
}
void handleKeys() {
  static Key held = K_NONE; static uint32_t t0 = 0; static bool longDone = false;
  static Key last = K_NONE; static uint32_t tStable = 0;
  Key k = readKeyRaw();
  if (k != last) { last = k; tStable = millis(); return; }
  if (millis() - tStable < 30) return;                                    // 30 ms debounce
  uint32_t now = millis();
  if (k != K_NONE && held == K_NONE) { held = k; t0 = now; longDone = false; lastKeyMs = now; return; }
  if (k != K_NONE && k == held && !longDone && now - t0 > LONG_PRESS_MS) {      // long press
    longDone = true; lastKeyMs = now;
    if (k == K_PLAY) { syncMode = !syncMode; syncMode ? startSync() : stopSync(); }
    if (k == K_NEXT) shuffle = !shuffle;
    if (k == K_PREV) { eqMode = (eqMode + 1) % 6; df::eq(eqMode); prefs.putUChar("eq", eqMode); }
    if (k == K_UP || k == K_DN) longDone = false, t0 = now - LONG_PRESS_MS + 150;  // auto-repeat volume
    if (k == K_UP) setVol(vol + 1);
    if (k == K_DN) setVol(vol - 1);
    return;
  }
  if (k == K_NONE && held != K_NONE) {                                    // release = short press
    if (!longDone && !syncMode) switch (held) {
      case K_PLAY: togglePlay(); break;
      case K_UP:   setVol(vol + 1); break;
      case K_DN:   setVol(vol - 1); break;
      case K_PREV: prevTrack(); break;
      case K_NEXT: nextTrack(); break;
      default: break;
    }
    held = K_NONE;
  }
}

// ---------------------------------------------------------------- sync mode (Wi-Fi AP, upload playlist.csv)
const char PAGE[] PROGMEM = R"HTML(<!doctype html><meta name=viewport content="width=device-width">
<title>Zema</title><body style="font-family:sans-serif;max-width:420px;margin:24px auto">
<h2>Zema Slim</h2><p>Songs go on the microSD in <b>/MP3</b> as 0001.mp3, 0002.mp3 ... Run
<code>tools/make_playlist.py</code> on your laptop, copy the MP3 folder to the card, then upload the
<b>playlist.csv</b> it made:</p>
<form method=POST action=/upload enctype=multipart/form-data><input type=file name=f accept=.csv>
<button>Upload</button></form><p><a href=/playlist.csv>Current playlist</a></p></body>)HTML";
File upFile;
void startSync() {
  if (playing) togglePlay();
  WiFi.mode(WIFI_AP); WiFi.softAP(SYNC_SSID, SYNC_PASS);
  web.on("/", [] { web.send_P(200, "text/html", PAGE); });
  web.on("/playlist.csv", [] { File f = LittleFS.open("/playlist.csv", "r");
    if (!f) { web.send(404, "text/plain", "none"); return; } web.streamFile(f, "text/csv"); f.close(); });
  web.on("/upload", HTTP_POST, [] { web.send(200, "text/html", "Saved. Hold PLAY to leave sync mode.");
    trackCount = max(trackCount, playlistLength()); },
    [] { HTTPUpload &u = web.upload();
      if (u.status == UPLOAD_FILE_START) upFile = LittleFS.open("/playlist.csv", "w");
      else if (u.status == UPLOAD_FILE_WRITE && upFile) upFile.write(u.buf, u.currentSize);
      else if (u.status == UPLOAD_FILE_END && upFile) upFile.close(); });
  web.begin();
}
void stopSync() { web.stop(); WiFi.softAPdisconnect(true); WiFi.mode(WIFI_OFF); title = titleFor(track); }

// ---------------------------------------------------------------- screen
void draw() {
  uint32_t idle = millis() - lastKeyMs;
  if (idle > SCREEN_OFF_MS && !syncMode) { oled.setPowerSave(1); return; }
  oled.setPowerSave(0);
  oled.setContrast(idle > SCREEN_DIM_MS && !syncMode ? 10 : 200);
  oled.clearBuffer();
  // top bar (yellow band on yellow-blue panels): battery, volume, flags
  oled.setFont(u8g2_font_5x8_tr);
  char top[32]; snprintf(top, sizeof top, "%3d%%  vol %2d  %s%s", batteryPct(), vol, shuffle ? "SHF " : "", eqMode ? EQ_NAME[eqMode] : "");
  oled.drawStr(0, 8, top);
  oled.drawFrame(112, 1, 14, 7); oled.drawBox(113, 2, 12 * batteryPct() / 100, 5);
  if (syncMode) {
    oled.setFont(u8g2_font_7x13B_tr); oled.drawStr(0, 30, "SYNC MODE");
    oled.setFont(u8g2_font_5x8_tr);
    oled.drawStr(0, 44, "Wi-Fi: " SYNC_SSID); oled.drawStr(0, 54, "http://192.168.4.1"); oled.drawStr(0, 63, "hold PLAY to exit");
  } else {
    oled.setFont(u8g2_font_7x13_tr);
    String t = title.length() ? title : String("Press PLAY");
    int w = oled.getStrWidth(t.c_str());
    static int scroll = 0; if (w > 128) { scroll = (scroll + 2) % (w + 30); } else scroll = 0;
    oled.drawStr(-scroll, 34, t.c_str()); if (w > 128) oled.drawStr(w + 30 - scroll, 34, t.c_str());
    oled.setFont(u8g2_font_5x8_tr);
    char info[32]; snprintf(info, sizeof info, "%s  %u / %u", playing ? "> playing" : "|| paused", track, trackCount);
    oled.drawStr(0, 50, info);
    if (playing) { uint32_t s = (millis() - playStartMs) / 1000; char tm[12]; snprintf(tm, sizeof tm, "%u:%02u", (unsigned)(s / 60), (unsigned)(s % 60)); oled.drawStr(100, 50, tm); }
    if (vbat < VBAT_EMPTY + 0.05f && (millis() / 500) % 2) oled.drawStr(0, 63, "LOW BATTERY - charge");
  }
  oled.sendBuffer();
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUSY, INPUT_PULLUP);
  analogSetPinAttenuation(PIN_VBAT, ADC_11db); analogSetPinAttenuation(PIN_KEYS, ADC_11db);
  WiFi.mode(WIFI_OFF);
  LittleFS.begin(true);
  prefs.begin("zema");
  vol = prefs.getUChar("vol", VOL_DEFAULT); eqMode = prefs.getUChar("eq", 0); track = prefs.getUShort("track", 1);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  oled.begin(); oled.setFont(u8g2_font_7x13B_tr); oled.drawStr(30, 36, "ZEMA SLIM"); oled.sendBuffer();
  df::begin(Serial1, PIN_DF_RX, PIN_DF_TX);
  df::volume(vol); df::eq(eqMode); df::queryCount();
  uint32_t t = millis(); uint16_t v;
  while (millis() - t < 1500) if (df::poll(&v) == 0x48) { trackCount = v; break; }
  if (trackCount == 0) trackCount = playlistLength();     // fall back to the playlist length
  randomSeed(esp_random());
  for (int i = 0; i < 16; i++) readBattery();
  title = titleFor(track); lastKeyMs = millis();
  Serial.printf("Zema Slim FW 2.0  tracks %u  vbat %.2f\n", trackCount, vbat);
}

void loop() {
  static uint32_t tDraw = 0, tBat = 0;
  handleKeys();
  if (syncMode) web.handleClient();
  uint16_t v; uint8_t ev = df::poll(&v);
  static uint32_t tLastEnd = 0;
  if (ev == 0x3D && millis() - tLastEnd > 1000) { tLastEnd = millis(); if (playing) nextTrack(); }  // reply comes twice
  if (ev == 0x3A) { df::queryCount(); }                                    // card inserted
  if (ev == 0x3B) { playing = false; trackCount = 0; title = "No card"; } // card removed
  if (ev == 0x48) trackCount = v;
  if (millis() - tBat > 1000) { tBat = millis(); readBattery(); }
  if (millis() - tDraw > 100) { tDraw = millis(); draw(); }
  delay(5);
}
