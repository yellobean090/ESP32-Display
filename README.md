# ESP32 Mini Second Display

Turn a cheap ESP32-WROOM-32 + 1.8" ST7735 TFT into a tiny extra "monitor" for
your Windows PC. A software-only virtual display gets created, its contents
are captured, compressed, and streamed over USB serial to the ESP32, which
decodes and draws the frames live.

Also included: a small standalone "Mini TV" app that turns the same TFT
into a media player, drag-and-drop images/video, YouTube links, play/pause
from the keyboard, synced audio through your PC speakers.

## What this actually is (and isn't)

The ESP32-WROOM-32 has no native USB and no video output, so it can **never**
register itself as a real Windows display. What this project does instead:

1. A virtual display driver makes Windows believe an extra monitor exists.
2. A Python script captures that virtual monitor, resizes it to the TFT's
   resolution, and streams it as JPEG frames over USB serial.
3. The ESP32 decodes each frame and draws it.

So it behaves like a second screen you can drag windows onto, but it's a
one-way video mirror, not a real display adapter.

## Hardware

| Part | Notes |
|---|---|
| ESP32-WROOM-32 dev board | Any generic one works |
| 1.8" TFT, ST7735 driver, 128x160, 4-wire SPI | No touch needed |
| USB cable | Data-capable, not charge-only |
| Jumper wires + breadboard | For prototyping |

### Wiring

| TFT pin | ESP32 pin |
|---|---|
| VCC | 3.3V |
| GND | GND |
| SCL / SCK | GPIO 18 |
| SDA / MOSI | GPIO 23 |
| RES / RST | GPIO 17 |
| DC / A0 | GPIO 16 |
| CS | GPIO 5 |
| BL / LED | 3.3V |

## Repo contents

- `esp32_display.ino` — ESP32 firmware. Reads JPEG frames over serial and
  draws them with `TFT_eSPI` + `TJpg_Decoder`.
- `sender.py` / `sender_original.py` — Python script that captures a chosen
  monitor (ideally the virtual one) and streams it to the ESP32.
- `tv_window.py` — standalone "Mini TV" app: a small always-on-top window
  for playing local media or YouTube links on the TFT, independent of the
  screen-mirroring scripts above.
- `install_autostart.ps1` — optional helper that adds Mini TV to Windows
  Startup after it's packaged with PyInstaller.

## Setup

### 1. Flash the firmware

1. Install the **esp32** board package and the **TFT_eSPI** and
   **TJpg_Decoder** libraries in Arduino IDE.
2. Configure `TFT_eSPI`'s `User_Setup.h` for an ST7735, 128x160, with the
   pins above.
3. Upload `esp32_display.ino`. The TFT should show "ESP32 DISPLAY / Waiting
   for PC...".

### 2. Install a virtual display

This project uses the **Virtual Display Driver** by **itsmikethetech**
(an open-source indirect display driver for Windows):
https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/download/25.7.23/VDD.Control.25.7.23.zip

Install it, add a resolution close to the TFT's aspect ratio if you like,
and set the new display to **Extend** in Windows display settings.

### 3. Run the Python side

```
pip install mss pyserial pillow
python sender.py --list                     # find your virtual monitor's index
python sender.py --port COM5 --monitor 2    # start streaming
```

Drag any window onto the virtual monitor and it mirrors to the TFT.

### 4. (Optional) Mini TV app

```
pip install PyQt5 opencv-python pillow pyserial keyboard python-vlc yt-dlp
python tv_window.py
```

- `Ctrl+Alt+T` — show/hide the window
- `Space` — play/pause (window must be focused)
- `Y` — paste a YouTube link
- Drag a video/image file onto it to play it
- Right-click the tray icon to quit

Don't run `sender.py` and `tv_window.py` at the same time, only one program
can hold the serial port.

## Known limitations

- One-way video only, there's no touch or return channel.
- Frame rate is capped by serial bandwidth and JPEG size, expect roughly
  10-30 fps depending on baud rate and content.
- Exclusive-fullscreen apps (some games, some video players) can kick
  themselves off a virtual display, use windowed/maximized mode instead.

## Credits & acknowledgements

- **[Virtual Display Driver](https://github.com/itsmikethetech/Virtual-Display-Driver)**
  by itsmikethetech — the indirect display driver that makes Windows treat
  a software-only screen as real. This project would not be possible without it.
- **[TFT_eSPI](https://github.com/Bodmer/TFT_eSPI)** and
  **[TJpg_Decoder](https://github.com/Bodmer/TJpg_Decoder)** by Bodmer —
  the display driver and JPEG decoder libraries used in the firmware.
- **[mss](https://github.com/BoboTiG/python-mss)** — fast cross-platform
  screen capture for Python.
- **[python-vlc](https://github.com/oaubert/python-vlc)** — Python bindings
  to VLC, used for audio playback in Mini TV.
- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** — used to resolve YouTube
  links to playable stream URLs.
- **[keyboard](https://github.com/boppreh/keyboard)** — global hotkey
  support for Mini TV.
- Pillow, PySerial, OpenCV, and PyQt5 — standard libraries doing the image
  handling, serial I/O, video decoding, and UI respectively.

If you fork or reuse this, please keep this credits section, the virtual
display driver project in particular deserves the attribution.

## License

This repo's own code (the `.ino` and `.py` files) is MIT licensed, see
[`LICENSE`](./LICENSE). The third-party projects listed above under Credits
keep their own separate licenses, check their repos before redistributing
them.
