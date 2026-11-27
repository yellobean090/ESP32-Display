/*
  ESP32 mini second-display receiver
  ----------------------------------
  Receives JPEG frames from the PC over USB serial and draws them on a
  1.8" ST7735 TFT (128x160) using TFT_eSPI + TJpg_Decoder.

  Frame protocol (PC -> ESP32):
    0xAA 0x55 | len_lo len_hi | <len bytes of baseline JPEG>

  After each frame is drawn the ESP32 sends the single byte 'R' (ready),
  so the PC never sends faster than the board can decode.

  Libraries (Library Manager): TFT_eSPI, TJpg_Decoder
  Board: "ESP32 Dev Module"
*/

#include <TFT_eSPI.h>
#include <TJpg_Decoder.h>

#define BAUD_RATE 921600
#define MAX_JPEG  24000          // must match MAX_JPEG in sender.py

TFT_eSPI tft = TFT_eSPI();
static uint8_t jpgBuf[MAX_JPEG];

// Called by TJpg_Decoder for every decoded block
bool tftOutput(int16_t x, int16_t y, uint16_t w, uint16_t h, uint16_t *bitmap) {
  if (y >= tft.height()) return false;
  tft.pushImage(x, y, w, h, bitmap);
  return true;
}

void showStatus(const char *line1, const char *line2) {
  tft.fillScreen(TFT_BLACK);
  tft.setTextColor(TFT_CYAN, TFT_BLACK);
  tft.setTextSize(1);
  tft.setCursor(8, 44);
  tft.println(line1);
  tft.setCursor(8, 60);
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.println(line2);
}

void setup() {
  Serial.setRxBufferSize(8192);  // must be called before begin()
  Serial.begin(BAUD_RATE);
  Serial.setTimeout(200);

  tft.init();
  tft.setRotation(3);            // landscape, reversed: 160 x 128
  tft.setSwapBytes(true);        // colour byte order for pushImage
  tft.fillScreen(TFT_BLACK);

  TJpgDec.setJpgScale(1);
  TJpgDec.setCallback(tftOutput);

  showStatus("ESP32 DISPLAY", "Waiting for PC...");
}

void loop() {
  // Need at least the 4-byte header
  if (Serial.available() < 4) return;

  // Resync: discard bytes until we see the start marker
  if (Serial.peek() != 0xAA) {
    Serial.read();
    return;
  }

  uint8_t hdr[4];
  Serial.readBytes(hdr, 4);
  if (hdr[1] != 0x55) return;

  uint16_t len = hdr[2] | (hdr[3] << 8);
  if (len == 0 || len > MAX_JPEG) return;

  size_t got = Serial.readBytes(jpgBuf, len);
  if (got != len) return;        // incomplete frame, drop it

  TJpgDec.drawJpg(0, 0, jpgBuf, len);
  Serial.write('R');             // tell the PC we're ready for the next frame
}