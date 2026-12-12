"""Capture only visible Protégé windows using existing Pillow and Win32 APIs."""
import ctypes
from ctypes import wintypes
import json
from pathlib import Path

from PIL import ImageGrab

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/screenshots/stage11"


def windows():
    user = ctypes.windll.user32
    found = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback
    def collect(hwnd, _):
        text = ctypes.create_unicode_buffer(2048)
        user.GetWindowTextW(hwnd, text, len(text))
        if user.IsWindowVisible(hwnd) and "https://example.org/infectious-disease-expert-system/ontology" in text.value:
            found.append((hwnd, text.value))
        return True
    user.EnumWindows(collect, 0)
    return found


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    user = ctypes.windll.user32
    user.SetProcessDPIAware()
    report = []
    for index, (hwnd, title) in enumerate(windows()):
        user.ShowWindow(hwnd, 9)
        user.SetForegroundWindow(hwnd)
        rect = wintypes.RECT()
        user.GetWindowRect(hwnd, ctypes.byref(rect))
        target = OUT / f"protege-{index + 1}.png"
        ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True).save(target)
        report.append({"title": title, "screenshot": target.name, "hwnd": hwnd})
    print(json.dumps(report, ensure_ascii=False, indent=2))
    (OUT / "protege-windows.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
