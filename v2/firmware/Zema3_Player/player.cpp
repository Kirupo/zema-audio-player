// Zema v3 player - main code (kept in a .cpp so every function is declared before use)
#include <Arduino.h>
#include <SPI.h>
#include <SD.h>
#include <Preferences.h>
#include <vector>
#include <algorithm>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include "AudioTools.h"
#include "AudioTools/AudioCodecs/CodecMP3Helix.h"
#include "AudioTools/Communication/A2DPStream.h"
#include "esp_sleep.h"

#include "pins.h"
#include "config.h"
#include "folder_source.h"

using namespace audio_tools;

// ------------------------------------------------------------------ hardware objects
Adafruit_ST7789 tft(&SPI, PIN_LCD_CS, PIN_LCD_DC, PIN_LCD_RST);
FolderSource source;
MP3DecoderHelix decoder;
I2SStream i2s;
A2DPStream a2dp;
AudioPlayer player;
Preferences prefs;

// ------------------------------------------------------------------ colours (RGB565)
#define C_BG      0x0000
#define C_FG      0xFFFF
#define C_DIM     0x8410
#define C_ACCENT  0xFD20   // amber
#define C_SEL     0x2965   // dark blue-grey row highlight
#define C_GOOD    0x07E0
#define C_WARN    0xF800
#define C_BAR     0x39E7

// ------------------------------------------------------------------ state
enum Output : uint8_t { OUT_WIRED = 0, OUT_BT = 1 };
enum Screen : uint8_t { SCR_BROWSE, SCR_PLAYING, SCR_NOCARD };
enum Key : int8_t { K_NONE = -1, K_PLAY = 0, K_VUP, K_VDN, K_PREV, K_NEXT };

struct Entry { String name; bool dir; };

Output outMode = OUT_WIRED;
Screen screen = SCR_NOCARD;
bool cardOk = false;
bool paused = true;
bool trackLoaded = false;
int volume = VOL_DEFAULT;
int blStep = BL_DEFAULT_STEP;
String btName = BT_DEFAULT_NAME;

String cwd = "/";
std::vector<Entry> entries;
int cursor = 0, topRow = 0;

const int ROW_H = 22, HEAD_H = 26, ROWS = (320 - HEAD_H - 20) / ROW_H;  // 12 rows
const uint8_t blLevels[] = BL_LEVELS;
const int NBL = sizeof(blLevels) / sizeof(blLevels[0]);

uint32_t lastKeyMs = 0;
float vbat = 4.0f;
bool usbIn = false;
int lowBatCount = 0;
bool btWasConnected = false;

// ------------------------------------------------------------------ helpers
static String ascii(const String &s, int maxLen) {
  // the built-in GFX font is ASCII only: show other bytes as '?', cut to the row width
  String out;
  for (unsigned i = 0; i < s.length() && (int)out.length() < maxLen; i++) {
    uint8_t c = s[i];
    if (c >= 0x80) {                       // skip the rest of a UTF-8 sequence
      out += '?';
      while (i + 1 < s.length() && ((uint8_t)s[i + 1] & 0xC0) == 0x80) i++;
    } else if (c >= 0x20) out += (char)c;
  }
  if ((int)s.length() > maxLen && (int)out.length() == maxLen) out[maxLen - 1] = '~';
  return out;
}

static bool isMp3(const String &n) {
  String l = n; l.toLowerCase();
  return l.endsWith(".mp3");
}

static String joinPath(const String &dir, const String &name) {
  return dir.endsWith("/") ? dir + name : dir + "/" + name;
}

static String parentOf(const String &dir) {
  if (dir == "/") return "/";
  int p = dir.lastIndexOf('/');
  return p <= 0 ? String("/") : dir.substring(0, p);
}

static int maxVolume() { return outMode == OUT_WIRED ? VOL_MAX_WIRED : VOL_STEPS; }

static void applyVolume() {
  volume = constrain(volume, 0, maxVolume());
  player.setVolume((float)volume / VOL_STEPS);
}

// ------------------------------------------------------------------ backlight
static uint8_t blNow = 0;
static void backlight(uint8_t level) {
  if (level == blNow) return;
  blNow = level;
  ledcWrite(0, level);
}

static void wakeScreen() {
  lastKeyMs = millis();
  backlight(blLevels[blStep]);
}

static void updateBacklight() {
  uint32_t idle = millis() - lastKeyMs;
  if (idle > SCREEN_OFF_MS) backlight(0);
  else if (idle > SCREEN_DIM_MS) backlight(min<uint8_t>(BL_DIM_LEVEL, blLevels[blStep]));
  else backlight(blLevels[blStep]);
}

// ------------------------------------------------------------------ battery / USB
static void readPower() {
  float v = analogReadMilliVolts(PIN_BAT) / 1000.0f * VBAT_DIVIDER * VBAT_CAL;
  vbat = vbat * 0.8f + v * 0.2f;                 // light smoothing, read once a second
  usbIn = analogReadMilliVolts(PIN_USB) > USB_PRESENT_MV;
}

static int batPercent() {
  float p = (vbat - VBAT_EMPTY) / (VBAT_FULL - VBAT_EMPTY);
  return constrain((int)(p * 100 + 0.5f), 0, 100);
}

// ------------------------------------------------------------------ keys
static Key classify(int mv) {
  static const int edges[] = KEY_EDGES;
  for (int i = 0; i < 5; i++) if (mv < edges[i]) return (Key)i;
  return K_NONE;
}

struct KeyEvent { Key key; bool isLong; bool powerOff; };

static bool pollKeys(KeyEvent &ev) {
  static Key stable = K_NONE, candidate = K_NONE;
  static uint32_t candSince = 0, pressSince = 0;
  static bool longSent = false;
  static uint32_t lastLog = 0;

  int mv = analogReadMilliVolts(PIN_KEYS);
  if (millis() - lastLog > 2000) { lastLog = millis(); Serial.printf("keys mV %d  vbat %.2f  usb %d\n", mv, vbat, usbIn); }
  Key k = classify(mv);
  uint32_t now = millis();
  if (k != candidate) { candidate = k; candSince = now; }
  if (now - candSince < KEY_DEBOUNCE_MS) return false;

  if (candidate != stable) {                     // edge
    Key released = stable;
    uint32_t held = now - pressSince;
    stable = candidate;
    if (stable != K_NONE) { pressSince = now; longSent = false; return false; }
    // released
    if (released == K_NONE || longSent) return false;
    ev = { released, released == K_PLAY && held >= LONG_PRESS_MS, false };
    return true;
  }
  if (stable == K_NONE || longSent) return false;
  uint32_t held = now - pressSince;
  if (stable == K_PLAY) {                        // PLAY: long acts on release, power-off while held
    if (held >= POWER_OFF_MS) { longSent = true; ev = { K_PLAY, true, true }; return true; }
    return false;
  }
  if (held >= LONG_PRESS_MS) { longSent = true; ev = { stable, true, false }; return true; }
  return false;
}

// ------------------------------------------------------------------ status bar
static void drawStatus() {
  tft.fillRect(0, 0, 240, HEAD_H - 4, C_BG);
  tft.setTextSize(1);
  tft.setTextColor(C_DIM, C_BG);
  tft.setCursor(4, 7);
  if (outMode == OUT_BT) {
    bool c = a2dp.source().is_connected();
    tft.setTextColor(c ? 0x041F : C_DIM, C_BG);
    tft.print(c ? "BT" : "BT...");
  } else {
    tft.print("JACK");
  }
  tft.setTextColor(C_DIM, C_BG);
  tft.setCursor(52, 7);
  tft.printf("VOL %2d", volume);

  // battery icon
  int pct = batPercent();
  uint16_t col = pct < 15 ? C_WARN : (usbIn ? C_GOOD : C_FG);
  tft.drawRect(196, 5, 30, 13, col);
  tft.fillRect(226, 9, 3, 5, col);
  tft.fillRect(198, 7, 26 * pct / 100, 9, col);
  tft.setCursor(usbIn ? 150 : 166, 7);
  tft.setTextColor(col, C_BG);
  if (usbIn) tft.print("USB ");
  tft.printf("%3d%%", pct);
  tft.drawFastHLine(0, HEAD_H - 4, 240, C_BAR);
}

// ------------------------------------------------------------------ microSD browser
static void loadDir(const String &dir) {
  entries.clear();
  File d = SD.open(dir);
  if (!d || !d.isDirectory()) { cwd = "/"; d = SD.open("/"); }
  else cwd = dir;
  for (File f = d.openNextFile(); f && (int)entries.size() < MAX_ENTRIES; f = d.openNextFile()) {
    String n = f.name();
    int s = n.lastIndexOf('/');
    if (s >= 0) n = n.substring(s + 1);
    bool isDir = f.isDirectory();
    f.close();
    if (n.startsWith(".") || n == "System Volume Information") continue;
    if (isDir || isMp3(n)) entries.push_back({ n, isDir });
  }
  d.close();
  std::sort(entries.begin(), entries.end(), [](const Entry &a, const Entry &b) {
    if (a.dir != b.dir) return a.dir;                 // folders first
    return strcasecmp(a.name.c_str(), b.name.c_str()) < 0;
  });
  if (cwd != "/") entries.insert(entries.begin(), { "..", true });
  cursor = 0; topRow = 0;
}

static void drawRow(int i) {
  int r = i - topRow;
  if (r < 0 || r >= ROWS) return;
  int y = HEAD_H + r * ROW_H;
  bool sel = i == cursor;
  uint16_t bg = sel ? C_SEL : C_BG;
  tft.fillRect(0, y, 240, ROW_H, bg);
  if (i >= (int)entries.size()) return;
  const Entry &e = entries[i];
  tft.setTextSize(2);
  bool playingHere = trackLoaded && !e.dir && cwd == source.folderPath() && e.name == source.title();
  tft.setTextColor(e.dir ? C_ACCENT : (playingHere ? C_GOOD : C_FG), bg);
  tft.setCursor(4, y + 3);
  tft.print(e.dir ? (e.name == ".." ? "<" : ">") : (playingHere ? "*" : " "));
  tft.setCursor(20, y + 3);
  String n = e.name;
  if (!e.dir && isMp3(n)) n = n.substring(0, n.length() - 4);
  tft.print(ascii(n, 18));
}

static void drawBrowser() {
  tft.fillScreen(C_BG);
  drawStatus();
  if (entries.empty()) {
    tft.setTextSize(2); tft.setTextColor(C_DIM, C_BG);
    tft.setCursor(10, 120); tft.print("No MP3 files here");
  }
  for (int i = topRow; i < topRow + ROWS; i++) drawRow(i);
  tft.fillRect(0, 300, 240, 20, C_BG);
  tft.setTextSize(1); tft.setTextColor(C_DIM, C_BG);
  tft.setCursor(4, 306);
  tft.print(ascii(cwd, 38));
}

static void moveCursor(int delta) {
  if (entries.empty()) return;
  int old = cursor, oldTop = topRow;
  cursor = constrain(cursor + delta, 0, (int)entries.size() - 1);
  if (cursor < topRow) topRow = cursor;
  if (cursor >= topRow + ROWS) topRow = cursor - ROWS + 1;
  if (topRow != oldTop) { for (int i = topRow; i < topRow + ROWS; i++) drawRow(i); }
  else { drawRow(old); drawRow(cursor); }
}

// ------------------------------------------------------------------ now playing
static void drawPlayingStatic() {
  tft.fillScreen(C_BG);
  drawStatus();
  tft.setTextSize(1); tft.setTextColor(C_DIM, C_BG);
  tft.setCursor(8, 40); tft.print(ascii(source.folderPath(), 37));

  // title, up to 3 lines of 18 characters
  String t = source.title();
  if (isMp3(t)) t = t.substring(0, t.length() - 4);
  t = ascii(t, 54);
  tft.setTextSize(2); tft.setTextColor(C_FG, C_BG);
  for (int line = 0; line < 3 && line * 18 < (int)t.length(); line++) {
    tft.setCursor(8, 70 + line * 24);
    tft.print(t.substring(line * 18, min((int)t.length(), line * 18 + 18)));
  }
  tft.setTextSize(1); tft.setTextColor(C_DIM, C_BG);
  tft.setCursor(8, 150);
  tft.printf("Track %d of %d", source.index() + 1, source.count());
  tft.drawRect(8, 190, 224, 10, C_BAR);
}

static int lastW = -1, lastState = -1;   // what drawPlayingDynamic() last drew
static void drawPlayingDynamic() {
  int w = (int)(source.progress() * 220);
  if (w != lastW) {
    tft.fillRect(10, 192, 220, 6, C_BG);
    tft.fillRect(10, 192, w, 6, C_ACCENT);
    lastW = w;
  }
  bool btWait = outMode == OUT_BT && !a2dp.source().is_connected();
  int state = btWait ? 2 : (paused ? 1 : 0);
  if (state != lastState) {
    lastState = state;
    tft.fillRect(0, 220, 240, 40, C_BG);
    tft.setTextSize(3);
    tft.setCursor(8, 226);
    if (state == 2) { tft.setTextSize(2); tft.setTextColor(C_DIM, C_BG); tft.print("Waiting for BT..."); }
    else if (state == 1) { tft.setTextColor(C_DIM, C_BG); tft.print("PAUSED"); }
    else { tft.setTextColor(C_GOOD, C_BG); tft.print("PLAYING"); }
  }
}

static void forcePlayingRedraw() {
  drawPlayingStatic();
  lastW = -1; lastState = -1;
  drawPlayingDynamic();
}

// ------------------------------------------------------------------ playback control
static void startTrack(int index) {
  // playlist = every MP3 in the current folder
  std::vector<String> tracks;
  int target = 0;
  for (int i = 0; i < (int)entries.size(); i++) {
    if (entries[i].dir) continue;
    if (i == index) target = tracks.size();
    tracks.push_back(entries[i].name);
  }
  if (tracks.empty()) return;
  source.setFolder(cwd, tracks);
  trackLoaded = player.setIndex(target);
  paused = !trackLoaded;
  if (trackLoaded) player.play();
  prefs.putString("dir", cwd);
  prefs.putInt("track", target);
}

static void onStreamChange(Stream *, void *) {
  if (screen == SCR_PLAYING) forcePlayingRedraw();
  prefs.putInt("track", source.index());
}

static void togglePause() {
  if (!trackLoaded) return;
  paused = !paused;
  if (paused) player.stop(); else player.play();
}

// ------------------------------------------------------------------ power
static void powerOff(const char *why) {
  Serial.printf("power off: %s\n", why);
  prefs.putInt("vol", volume);
  prefs.putInt("bl", blStep);
  player.stop();
  tft.fillScreen(C_BG);
  tft.setTextSize(2); tft.setTextColor(C_DIM, C_BG);
  tft.setCursor(40, 150); tft.print(why);
  delay(800);
  backlight(0);
  tft.enableSleep(true);
  while (analogReadMilliVolts(PIN_KEYS) < 300) delay(20);   // wait for PLAY to be released
  delay(100);
  esp_sleep_enable_ext0_wakeup(GPIO_NUM_36, 0);              // PLAY pulls the KEYS node to 0 V
  esp_deep_sleep_start();
}

static void switchOutput() {
  outMode = outMode == OUT_WIRED ? OUT_BT : OUT_WIRED;
  prefs.putUChar("out", outMode);
  prefs.putInt("vol", volume);
  tft.fillScreen(C_BG);
  tft.setTextSize(2); tft.setTextColor(C_FG, C_BG);
  tft.setCursor(20, 150);
  tft.print(outMode == OUT_BT ? "Bluetooth output" : "Headphone jack");
  delay(800);
  ESP.restart();   // Bluetooth and I2S are set up once at boot
}

// ------------------------------------------------------------------ microSD
static bool cardPresent() {
  bool det = digitalRead(PIN_SD_DET);
  return SD_DET_ACTIVE_LOW ? !det : det;
}

static bool mountCard() {
  SD.end();
  if (!cardPresent()) return false;
  return SD.begin(PIN_SD_CS, SPI, SD_SPI_HZ);
}

static void showNoCard() {
  screen = SCR_NOCARD;
  tft.fillScreen(C_BG);
  drawStatus();
  tft.setTextSize(2); tft.setTextColor(C_FG, C_BG);
  tft.setCursor(20, 130); tft.print("Insert a microSD");
  tft.setCursor(20, 156); tft.print("card with MP3s");
}

// ------------------------------------------------------------------ key handling
static void handleKey(const KeyEvent &ev) {
  bool wasOff = blNow == 0;
  wakeScreen();
  if (wasOff && !ev.powerOff) return;              // first press only wakes the screen

  if (ev.powerOff) { powerOff("Bye"); return; }

  if (ev.key == K_VUP && !ev.isLong) { volume++; applyVolume(); drawStatus(); prefs.putInt("vol", volume); return; }
  if (ev.key == K_VDN && !ev.isLong) { volume--; applyVolume(); drawStatus(); prefs.putInt("vol", volume); return; }
  if (ev.key == K_VUP && ev.isLong)  { blStep = (blStep + 1) % NBL; backlight(blLevels[blStep]); prefs.putInt("bl", blStep); return; }
  if (ev.key == K_VDN && ev.isLong)  { switchOutput(); return; }

  if (screen == SCR_BROWSE) {
    switch (ev.key) {
      case K_PREV: if (ev.isLong) { String up = parentOf(cwd); if (up != cwd) { loadDir(up); drawBrowser(); } } else moveCursor(-1); break;
      case K_NEXT: moveCursor(ev.isLong ? ROWS : 1); break;
      case K_PLAY:
        if (ev.isLong) { if (trackLoaded) { screen = SCR_PLAYING; forcePlayingRedraw(); } break; }
        if (entries.empty()) break;
        if (entries[cursor].dir) {
          String next = entries[cursor].name == ".." ? parentOf(cwd) : joinPath(cwd, entries[cursor].name);
          loadDir(next); drawBrowser();
        } else {
          startTrack(cursor);
          screen = SCR_PLAYING; forcePlayingRedraw();
        }
        break;
      default: break;
    }
  } else if (screen == SCR_PLAYING) {
    switch (ev.key) {
      case K_PLAY:
        if (ev.isLong) { screen = SCR_BROWSE; drawBrowser(); }
        else { togglePause(); }
        break;
      case K_NEXT: if (!ev.isLong && trackLoaded) { player.next(); paused = false; } break;
      case K_PREV:
        if (!trackLoaded) break;
        if (ev.isLong) player.setIndex(source.index()); else player.previous();
        paused = false;
        break;
      default: break;
    }
  }
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  Serial.printf("\nZema v3 firmware %s\n", FW_VERSION);

  analogSetAttenuation(ADC_11db);
  pinMode(PIN_SD_DET, INPUT);       // external 10k pull-up
  ledcSetup(0, BL_PWM_HZ, BL_PWM_BITS);
  ledcAttachPin(PIN_LCD_BL, 0);
  ledcWrite(0, 0);

  prefs.begin("zema", false);
  outMode = (Output)prefs.getUChar("out", OUT_WIRED);
  volume = prefs.getInt("vol", VOL_DEFAULT);
  blStep = constrain(prefs.getInt("bl", BL_DEFAULT_STEP), 0, NBL - 1);
  btName = prefs.getString("btname", BT_DEFAULT_NAME);

  // display
  SPI.begin(PIN_SPI_SCK, PIN_SPI_MISO, PIN_SPI_MOSI);
  tft.init(240, 320);
  tft.setSPISpeed(LCD_SPI_HZ);
  tft.setRotation(LCD_ROTATION);
  tft.invertDisplay(LCD_INVERT);
  tft.fillScreen(C_BG);
  tft.setTextSize(3); tft.setTextColor(C_ACCENT, C_BG);
  tft.setCursor(60, 130); tft.print("ZEMA");
  tft.setTextSize(1); tft.setTextColor(C_DIM, C_BG);
  tft.setCursor(60, 165); tft.printf("v3  firmware %s", FW_VERSION);
  wakeScreen();
  readPower(); for (int i = 0; i < 8; i++) readPower();

  // audio output
  if (outMode == OUT_BT) {
    auto cfg = a2dp.defaultConfig(TX_MODE);
    cfg.name = btName.length() ? btName.c_str() : "[Unknown]";   // [Unknown] = first headphones found
    cfg.auto_reconnect = true;
    cfg.wait_for_connection = false;
    cfg.silence_on_nodata = true;
    a2dp.begin(cfg);
    player.setOutput(a2dp);
  } else {
    auto cfg = i2s.defaultConfig(TX_MODE);
    cfg.pin_bck = PIN_I2S_BCK;
    cfg.pin_ws = PIN_I2S_WS;
    cfg.pin_data = PIN_I2S_DOUT;
    cfg.i2s_format = I2S_LSB_FORMAT;   // PT8211 is LSB-justified
    cfg.bits_per_sample = 16;
    cfg.channels = 2;
    cfg.sample_rate = 44100;
    i2s.begin(cfg);
    player.setOutput(i2s);
  }
  player.setAudioSource(source);
  player.setDecoder(decoder);
  player.setReference(nullptr);
  player.setOnStreamChangeCallback(onStreamChange);
  player.begin(-1, false);   // nothing selected yet
  applyVolume();

  // microSD + resume where we stopped (paused)
  cardOk = mountCard();
  if (!cardOk) { showNoCard(); return; }
  String dir = prefs.getString("dir", "/");
  loadDir(dir);
  int track = prefs.getInt("track", -1);
  int seen = 0;
  for (int i = 0; i < (int)entries.size() && track >= 0; i++) {
    if (entries[i].dir) continue;
    if (seen++ == track) { cursor = i; startTrack(i); player.stop(); paused = true; break; }
  }
  if (cursor >= ROWS) topRow = cursor - ROWS + 1;
  screen = trackLoaded ? SCR_PLAYING : SCR_BROWSE;
  if (screen == SCR_PLAYING) forcePlayingRedraw(); else drawBrowser();
}

void loop() {
  // audio first: keep the output buffers full
  bool canPlay = outMode == OUT_WIRED || a2dp.source().is_connected();
  if (canPlay) player.copy();
  else delay(5);

  static uint32_t tKeys = 0, tUi = 0, tPower = 0, tCard = 0;
  uint32_t now = millis();

  if (now - tKeys >= 10) {
    tKeys = now;
    KeyEvent ev;
    if (pollKeys(ev)) handleKey(ev);
    updateBacklight();
  }

  if (now - tUi >= 500) {
    tUi = now;
    if (outMode == OUT_BT) {
      bool c = a2dp.source().is_connected();
      if (c != btWasConnected) { btWasConnected = c; drawStatus(); }
    }
    if (screen == SCR_PLAYING) drawPlayingDynamic();
  }

  if (now - tPower >= 1000) {
    tPower = now;
    readPower();
    if (screen != SCR_NOCARD) drawStatus();
    if (!usbIn && vbat < VBAT_SHUTDOWN) { if (++lowBatCount >= 10) powerOff("Battery low"); }
    else lowBatCount = 0;
  }

  // card removed / inserted
  if (now - tCard >= 1000) {
    tCard = now;
    bool present = cardPresent();
    if (cardOk && !present) {
      player.stop(); paused = true; trackLoaded = false; cardOk = false;
      source.setFolder("/", {});
      showNoCard();
    } else if (!cardOk && present) {
      cardOk = mountCard();
      if (cardOk) { loadDir("/"); screen = SCR_BROWSE; drawBrowser(); }
    }
  }
}
