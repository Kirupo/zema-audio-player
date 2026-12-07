/*
  Zema - pocket music player. Firmware 1.0 for Zema PCB rev A (ESP32-WROVER-E)
  ---------------------------------------------------------------------------
  Modes (hold MODE/BOOT 2 s to cycle; the ESP32 reboots so each mode gets all the RAM):
    1  SD PLAYER   MP3 / AAC / FLAC / WAV from microSD -> PCM5102A -> TPA6111A2 -> 3.5 mm jack
    2  BT SPEAKER  phone -> Zema over A2DP sink (Spotify etc.), title/artist from AVRCP
    3  WI-FI SYNC  drag-and-drop upload page at http://zema.local (or hotspot Zema-Sync)
  Output to Bluetooth earbuds (A2DP source) is planned for 1.1.

  Hardware behaviour handled here:
    - Volume: EC11 encoder (interrupt decoder), push = play/pause, PREV / NEXT buttons
    - Jack detect: amp is shut down whenever no plug is in; unplugging pauses playback
    - Battery %: 18650 open-circuit curve, filtered; charge icon from USB_SENSE
    - Low battery: below VBAT_CUTOFF for VBAT_CUTOFF_COUNT s -> save state, amp off, deep sleep.
      Wakes on MODE press or when USB power is plugged in.
    - Screen: SH1106 OLED (default) or ST7789 TFT, chosen in config.h

  Libraries: ESP32-audioI2S (schreibfaul1), ESP32-A2DP + arduino-audio-tools (pschatzmann),
             U8g2 (OLED) or Adafruit ST7735/ST7789 + Adafruit GFX (TFT),
             ESPAsyncWebServer + AsyncTCP.
  Board: "ESP32 Wrover Module", Partition "Huge APP (3MB No OTA/1MB SPIFFS)", PSRAM enabled.
*/
#include <Arduino.h>
#include <Preferences.h>
#include <SD_MMC.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <esp_sleep.h>
#include "pins.h"
#include "config.h"
#include "display.h"
#include "Audio.h"              // ESP32-audioI2S
#include "AudioTools.h"         // arduino-audio-tools
#include "BluetoothA2DPSink.h"  // ESP32-A2DP
#include <ESPAsyncWebServer.h>
#if __has_include("secrets.h")
#include "secrets.h"            // optional: #define WIFI_SSID / WIFI_PASS
#endif

enum Mode : uint8_t { M_SD = 0, M_BT = 1, M_WIFI = 2 };
const char *MODE_NAME[] = {"SD", "BT", "WIFI"};
Preferences prefs;
Mode mode;
uint8_t volume = VOL_DEFAULT;
Screen screen;

// ===================================================================== power: amp, jack, battery
bool ampOn = false;
void amp(bool on) {
  if (on == ampOn) return;
  if (on) delay(AMP_POP_MS);                 // let the DAC output settle first
  digitalWrite(AMP_SD, on ? LOW : HIGH);     // SHUTDOWN is active HIGH
  ampOn = on;
}
bool jackIn() { return digitalRead(JACK_DET) == HIGH; }
bool usbIn()  { return digitalRead(USB_SENSE) == HIGH; }

float vbat = 4.0f;            // filtered cell voltage
uint8_t battPct = 80;
uint8_t lowCount = 0;

float readVbat() {
  uint32_t mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(VBAT_ADC);
  return mv / 16.0f / 1000.0f * VBAT_DIVIDER * VBAT_CAL;
}
// 18650 resting-voltage curve (V -> %), linear between points
uint8_t pctFromV(float v) {
  static const float V[] = {3.40, 3.55, 3.65, 3.70, 3.75, 3.80, 3.85, 3.92, 4.00, 4.10, 4.20};
  static const uint8_t P[] = {0,   10,   20,   30,   40,   50,   60,   70,   80,   90,  100};
  if (v <= V[0]) return 0;
  for (int i = 1; i < 11; i++)
    if (v < V[i]) return P[i - 1] + (uint8_t)((v - V[i - 1]) / (V[i] - V[i - 1]) * (P[i] - P[i - 1]));
  return 100;
}
void saveState();
void sleepNow(const char *why) {
  amp(false);
  saveState();
  screen.clear(); screen.text(0, 30, 2, why); screen.text(0, 50, 1, "Charge via USB-C"); screen.show();
  delay(1500);
  screen.off();
  esp_sleep_enable_ext0_wakeup(GPIO_NUM_0, 0);                          // MODE button
  esp_sleep_enable_ext1_wakeup(1ULL << USB_SENSE, ESP_EXT1_WAKEUP_ANY_HIGH);  // charger plugged
  esp_deep_sleep_start();
}
void batteryTask() {                         // call once per second
  float v = readVbat();
  vbat = 0.8f * vbat + 0.2f * v;
  battPct = pctFromV(vbat);
  if (!usbIn() && vbat < VBAT_CUTOFF) { if (++lowCount >= VBAT_CUTOFF_COUNT) sleepNow("Battery empty"); }
  else lowCount = 0;
}

// ===================================================================== UI
String line1 = "Zema", line2 = "", line3 = "";
void draw() {
  char buf[32];
  screen.clear();
  snprintf(buf, sizeof buf, "%s  vol %d", MODE_NAME[mode], volume);
  screen.text(0, 10, 1, buf);
  // battery icon top right: 18x8 frame, fill by %, '+' while on USB
  bool blink = vbat < VBAT_LOW_WARN && !usbIn() && (millis() / 500) % 2;
  if (!blink) { screen.frame(104, 2, 18, 8); screen.box(122, 4, 2, 4); screen.box(106, 4, (battPct * 14) / 100, 4); }
  snprintf(buf, sizeof buf, "%s%d", usbIn() ? "+" : "", battPct);
  screen.text(usbIn() ? 76 : 82, 10, 1, buf);
  screen.hline(0, 13, 128);
  screen.text(0, 32, 2, line1.substring(0, 18).c_str());
  screen.text(0, 48, 1, line2.substring(0, 21).c_str());
  screen.text(0, 62, 1, (jackIn() ? line3 : String("no headphones")).substring(0, 21).c_str());
  screen.show();
}

// ===================================================================== inputs
volatile int encSteps = 0;
void IRAM_ATTR encISR() {                    // full quadrature table, one step per detent
  static uint8_t prev = 3; static int8_t acc = 0;
  static const int8_t T[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};
  uint8_t s = (digitalRead(ENC_A) << 1) | digitalRead(ENC_B);
  acc += T[(prev << 2) | s]; prev = s;
  if (s == 3 && acc) { encSteps += acc > 0 ? 1 : -1; acc = 0; }   // EC11 rests at 11
}
int encDelta() { noInterrupts(); int d = encSteps; encSteps = 0; interrupts(); return d; }

bool pressed(int pin, bool activeHigh = false) {
  static uint32_t lastMs[40]; static bool lastSt[40];
  bool st = digitalRead(pin) == (activeHigh ? HIGH : LOW);
  bool edge = st && !lastSt[pin] && millis() - lastMs[pin] > 40;
  if (st != lastSt[pin]) lastMs[pin] = millis();
  lastSt[pin] = st; return edge;
}
void checkModeButton() {
  static uint32_t downAt = 0;
  if (digitalRead(BTN_MODE) == LOW) {
    if (!downAt) downAt = millis();
    if (millis() - downAt > 2000) {
      amp(false);
      prefs.putUChar("mode", (mode + 1) % 3);
      line1 = "Switching mode"; line2 = "..."; draw(); delay(300); ESP.restart();
    }
  } else downAt = 0;
}

// ===================================================================== MODE 1: SD player
Audio audio;
std::vector<String> playlist; int track = 0;
bool paused = false;

void scanSongs(fs::FS &fs, const char *dir, int depth = 0) {
  File root = fs.open(dir); if (!root || depth > 3) return;
  for (File f = root.openNextFile(); f; f = root.openNextFile()) {
    String n = f.path();
    if (f.isDirectory()) scanSongs(fs, n.c_str(), depth + 1);
    else { String l = n; l.toLowerCase();
      if (l.endsWith(".mp3") || l.endsWith(".m4a") || l.endsWith(".aac") || l.endsWith(".flac") || l.endsWith(".wav"))
        playlist.push_back(n); }
  }
}
void playTrack(int i) {
  if (playlist.empty()) { line1 = "No songs"; line2 = "Use Wi-Fi sync"; draw(); return; }
  track = (i % (int)playlist.size() + playlist.size()) % playlist.size();
  audio.connecttoFS(SD_MMC, playlist[track].c_str());
  paused = false;
  String n = playlist[track]; line1 = n.substring(n.lastIndexOf('/') + 1);
  line2 = String(track + 1) + "/" + playlist.size(); line3 = ""; draw();
}
void audio_eof_mp3(const char *) { playTrack(track + 1); }
void audio_id3data(const char *info) { if (!strncmp(info, "Artist: ", 8)) { line3 = info + 8; draw(); } }

bool sdBegin() {
  return SD_MMC.setPins(SD_CLK, SD_CMD, SD_D0) && SD_MMC.begin("/sdcard", true);   // 1-bit
}
void setupSD() {
  if (!sdBegin()) { line1 = "SD card?"; line2 = "insert + restart"; draw(); return; }
  scanSongs(SD_MMC, "/");
  audio.setPinout(I2S_BCLK, I2S_LRCK, I2S_DOUT);
  audio.setVolume(volume);
  playTrack(prefs.getInt("track", 0));
}
void setPaused(bool p) {
  if (p == paused) return;
  audio.pauseResume(); paused = p;
  line3 = p ? "paused" : ""; draw();
}
void loopSD() {
  audio.loop();
  int d = encDelta();
  if (d) { volume = constrain(volume + d, 0, VOL_MAX); audio.setVolume(volume); draw(); }
  if (pressed(ENC_SW)) setPaused(!paused);
  if (pressed(BTN_NEXT, true)) playTrack(track + 1);
  if (pressed(BTN_PREV)) playTrack(track - 1);
  static bool lastJack = jackIn(); bool j = jackIn();
  if (lastJack && !j) setPaused(true);           // unplug -> pause, like a phone
  lastJack = j;
  amp(j && !paused && audio.isRunning());        // amp only draws current with a plug in
}

// ===================================================================== MODE 2: Bluetooth speaker
I2SStream *i2sOut = nullptr;
BluetoothA2DPSink *sink = nullptr;
bool btPlaying = false;
void avrcMeta(uint8_t id, const uint8_t *text) {
  if (id == ESP_AVRC_MD_ATTR_TITLE)  { line1 = (const char *)text; draw(); }
  if (id == ESP_AVRC_MD_ATTR_ARTIST) { line2 = (const char *)text; draw(); }
}
void btState(esp_a2d_audio_state_t s, void *) { btPlaying = (s == ESP_A2D_AUDIO_STATE_STARTED); }
void setupBT() {
  i2sOut = new I2SStream();
  auto cfg = i2sOut->defaultConfig();
  cfg.pin_bck = I2S_BCLK; cfg.pin_ws = I2S_LRCK; cfg.pin_data = I2S_DOUT;
  i2sOut->begin(cfg);
  sink = new BluetoothA2DPSink(*i2sOut);
  sink->set_avrc_metadata_callback(avrcMeta);
  sink->set_on_audio_state_changed(btState);
  sink->start("Zema");
  sink->set_volume(volume * 127 / VOL_MAX);
  line1 = "Pair with 'Zema'"; line2 = "then play Spotify"; draw();
}
void loopBT() {
  int d = encDelta();
  if (d) { volume = constrain(volume + d, 0, VOL_MAX); sink->set_volume(volume * 127 / VOL_MAX); draw(); }
  if (pressed(ENC_SW)) { btPlaying ? sink->pause() : sink->play(); }
  if (pressed(BTN_NEXT, true)) sink->next();
  if (pressed(BTN_PREV)) sink->previous();
  static bool lastJack = jackIn(); bool j = jackIn();
  if (lastJack && !j && btPlaying) sink->pause();
  lastJack = j;
  amp(j && btPlaying);
}

// ===================================================================== MODE 3: Wi-Fi sync
AsyncWebServer server(80);
File upFile;
const char PAGE[] PROGMEM = R"HTML(<!doctype html><meta name=viewport content="width=device-width">
<title>Zema sync</title><style>body{font-family:sans-serif;max-width:520px;margin:2em auto}
#d{border:2px dashed #888;padding:3em;text-align:center;border-radius:12px}</style>
<h2>Zema: add songs</h2><div id=d>Drop MP3 / M4A / FLAC files here<br><input type=file multiple id=f></div>
<p id=s></p><h3>On the card</h3><ul id=l></ul><script>
const s=document.getElementById('s');
async function up(files){for(const f of files){s.textContent='Uploading '+f.name+'...';
 const b=new FormData();b.append('file',f,f.name);await fetch('/upload',{method:'POST',body:b});}
 s.textContent='Done';list();}
d.ondragover=e=>e.preventDefault();d.ondrop=e=>{e.preventDefault();up(e.dataTransfer.files)};
f.onchange=()=>up(f.files);
async function list(){const r=await fetch('/list');l.innerHTML=(await r.text()).split('\n').filter(x=>x).map(x=>'<li>'+x).join('')}
list();</script>)HTML";

void setupWiFi() {
  amp(false);
  if (!sdBegin()) { line1 = "SD card?"; draw(); return; }
  if (!SD_MMC.exists("/music")) SD_MMC.mkdir("/music");
  bool joined = false;
#ifdef WIFI_SSID
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(250);
  joined = WiFi.status() == WL_CONNECTED;
#endif
  if (!joined) WiFi.softAP(AP_SSID, AP_PASS);
  MDNS.begin("zema");
  server.on("/", HTTP_GET, [](AsyncWebServerRequest *r) { r->send(200, "text/html", PAGE); });
  server.on("/list", HTTP_GET, [](AsyncWebServerRequest *r) {
    String out; File d = SD_MMC.open("/music");
    for (File f = d.openNextFile(); f; f = d.openNextFile()) out += String(f.name()) + "  (" + f.size() / 1024 + " kB)\n";
    r->send(200, "text/plain", out); });
  server.on("/upload", HTTP_POST, [](AsyncWebServerRequest *r) { r->send(200); },
    [](AsyncWebServerRequest *r, String name, size_t index, uint8_t *data, size_t len, bool final) {
      if (name.indexOf('/') >= 0 || name.indexOf("..") >= 0) return;      // no path tricks
      if (!index) { line2 = name; draw(); upFile = SD_MMC.open("/music/" + name, FILE_WRITE); }
      if (upFile) upFile.write(data, len);
      if (final && upFile) { upFile.close(); line3 = "saved"; draw(); }
    });
  server.begin();
  line1 = joined ? "http://zema.local" : "Wi-Fi: " AP_SSID;
  line2 = joined ? WiFi.localIP().toString() : "pass " AP_PASS;
  line3 = joined ? "" : "-> 192.168.4.1";
  draw();
}

// ===================================================================== setup / loop
void saveState() {
  prefs.putUChar("vol", volume);
  if (mode == M_SD) prefs.putInt("track", track);
}
void setup() {
  pinMode(AMP_SD, OUTPUT); digitalWrite(AMP_SD, HIGH);     // amp off before anything else
  Serial.begin(115200);
  pinMode(JACK_DET, INPUT); pinMode(USB_SENSE, INPUT);     // input-only pins, external resistors
  pinMode(ENC_A, INPUT_PULLUP); pinMode(ENC_B, INPUT_PULLUP); pinMode(ENC_SW, INPUT_PULLUP);
  pinMode(BTN_PREV, INPUT_PULLUP); pinMode(BTN_NEXT, INPUT); pinMode(BTN_MODE, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(ENC_A), encISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_B), encISR, CHANGE);
  analogSetPinAttenuation(VBAT_ADC, ADC_11db);
  screen.begin();
  vbat = readVbat(); battPct = pctFromV(vbat);
  if (!usbIn() && vbat < VBAT_CUTOFF) sleepNow("Battery empty");   // woke on a low cell
  prefs.begin("zema", false);
  mode = (Mode)(prefs.getUChar("mode", M_SD) % 3);
  volume = min<uint8_t>(prefs.getUChar("vol", VOL_DEFAULT), VOL_MAX);
  if (mode == M_SD) setupSD(); else if (mode == M_BT) setupBT(); else setupWiFi();
}

void loop() {
  checkModeButton();
  if (mode == M_SD) loopSD(); else if (mode == M_BT) loopBT();
  static uint32_t tBatt = 0, tSave = 0, tDraw = 0;
  uint32_t now = millis();
  if (now - tBatt > 1000) { tBatt = now; batteryTask(); }
  if (now - tDraw > (vbat < VBAT_LOW_WARN ? 500u : 3000u)) { tDraw = now; draw(); }
  if (now - tSave > 30000) { tSave = now; saveState(); }   // flash wear: every 30 s at most
}
