# Zema: pocket music player (ESP32 + I2S DAC + headphone amp)

Zema plays music three ways:
1. **SD player:** MP3/AAC/FLAC/WAV from a microSD card to the 3.5 mm jack.
2. **Bluetooth speaker mode:** pair your phone with "Zema" and play **Spotify** (or anything) through Zema's headphone jack. The track title shows on the screen.
3. **Wi-Fi sync:** open http://zema.local (or join the "Zema-Sync" hotspot) and drag songs onto the card from a phone or laptop.

Why not Spotify directly on the device: Spotify only licenses its on-device SDK to certified manufacturers,
so Bluetooth is the legal way to get Spotify onto DIY hardware. It works with free and premium accounts.

## Hardware (PCB in `pcb/`)
ESP32-WROVER-E (8 MB PSRAM, Bluetooth Classic), PCM5102A DAC -> TPA6132A2 headphone amp -> 3.5 mm jack with plug
detect, microSD, 1S Li-ion with USB-C charging and protection, 3.3 V buck-boost, rotary encoder (volume) + 3 buttons,
display header for a 1.3" I2C OLED (or a Nokia 5110 via SPI).

## Firmware
`firmware/Zema_Player/` (Arduino, board "ESP32 Wrover Module", partition "Huge APP", PSRAM on).
Libraries: ESP32-audioI2S, ESP32-A2DP + arduino-audio-tools, U8g2, ESPAsyncWebServer + AsyncTCP.
Hold MODE (BOOT) for 2 s to switch modes. v0.2 will add output to Bluetooth earbuds.
