"""
Stream one Windows monitor (e.g. a virtual display) to an ESP32 + TFT over USB serial.

Setup:
    pip install mss pyserial pillow

Usage:
    python sender.py --list                       # show monitors mss can see
    python sender.py --port COM5 --monitor 2      # start streaming monitor #2
"""
import argparse
import ctypes
import io
import struct
import time

import mss
import serial
from PIL import Image, ImageDraw, ImageFilter

W, H = 160, 128          # TFT in landscape
MAX_JPEG = 24000         # must match the firmware
HEADER = b"\xAA\x55"
RESAMPLE = Image.Resampling.LANCZOS   # sharper downscale than BOX
SHARPEN = ImageFilter.UnsharpMask(radius=1.0, percent=70, threshold=2)  # crisp up edges/text


def list_monitors():
    with mss.mss() as sct:
        for i, m in enumerate(sct.monitors):
            tag = "  (all screens combined)" if i == 0 else ""
            print(f"{i}: {m['width']}x{m['height']} at ({m['left']}, {m['top']}){tag}")


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def draw_cursor(img, mon):
    """Screen capture leaves out the mouse pointer, so draw a big arrow where it is."""
    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    x = pt.x - mon["left"]
    y = pt.y - mon["top"]
    if not (0 <= x < img.width and 0 <= y < img.height):
        return                      # pointer is on another monitor
    s = max(20, img.width // 16)    # arrow size in source pixels (stays visible after downscale)
    arrow = [
        (0, 0), (0, 1.0), (0.26, 0.78), (0.46, 1.2),
        (0.62, 1.1), (0.43, 0.72), (0.78, 0.72),
    ]
    pts = [(x + px * s, y + py * s) for px, py in arrow]
    ImageDraw.Draw(img).polygon(pts, fill=(255, 255, 255), outline=(0, 0, 0))


def swap_rb(img):
    """This TFT shows red and blue swapped, so swap them back before sending."""
    r, g, b = img.split()
    return Image.merge("RGB", (b, g, r))


def fit(img):
    """Scale to fit inside WxH keeping aspect ratio, pad with black bars."""
    img = img.copy()
    img.thumbnail((W, H), RESAMPLE)
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(img, ((W - img.width) // 2, (H - img.height) // 2))
    return canvas


def encode(img, quality):
    while True:
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=quality, subsampling=0)  # 4:4:4, no colour smearing
        data = buf.getvalue()
        if len(data) <= MAX_JPEG or quality <= 20:
            return data
        quality -= 10


def wait_ready(ser, timeout=1.0):
    end = time.time() + timeout
    while time.time() < end:
        if ser.read(1) == b"R":
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", help="serial port, e.g. COM5")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--monitor", type=int, default=2, help="mss monitor index")
    ap.add_argument("--quality", type=int, default=85)
    ap.add_argument("--fps", type=float, default=15)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list:
        list_monitors()
        return
    if not args.port:
        ap.error("--port is required (e.g. --port COM5)")

    ser = serial.Serial(args.port, args.baud, timeout=0.05)
    time.sleep(2)                 # the ESP32 resets when the port opens
    ser.reset_input_buffer()

    interval = 1.0 / args.fps
    last = b""
    print("Streaming... Ctrl+C to stop")

    with mss.mss() as sct:
        mon = sct.monitors[args.monitor]
        try:
            while True:
                t0 = time.time()
                shot = sct.grab(mon)
                img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                draw_cursor(img, mon)
                frame = fit(img).filter(SHARPEN)
                data = encode(swap_rb(frame), args.quality)

                if data != last:  # skip identical frames to save bandwidth
                    ser.write(HEADER + struct.pack("<H", len(data)) + data)
                    wait_ready(ser)
                    last = data

                delay = interval - (time.time() - t0)
                if delay > 0:
                    time.sleep(delay)
        except KeyboardInterrupt:
            print("\nStopped.")
        finally:
            ser.close()


if __name__ == "__main__":
    main()