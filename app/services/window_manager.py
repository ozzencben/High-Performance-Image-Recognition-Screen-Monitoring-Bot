import cv2
import time
import ctypes
import win32gui
import win32con
import numpy as np
from mss import mss
import pygetwindow as gw
from typing import Optional, Dict, Any
from app.core.config import settings


class WindowManager:
    def __init__(self) -> None:
        self.window_title = settings.window.TITLE
        self.window: Optional[gw.Win32Window] = None
        self.target_width = settings.window.TARGET_WIDTH
        self.target_height = settings.window.TARGET_HEIGHT

    def set_dpi_awareness(self) -> None:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                ctypes.windll.user32.SetProcessDPIAware()

    def get_emulator_window(self) -> Dict[str, Any]:
        self.set_dpi_awareness()
        windows = [
            w
            for w in gw.getAllWindows()
            if self.window_title.lower() in str(w.title).lower()
        ]

        if not windows:
            return {
                "success": False,
                "msg": f"'{self.window_title}' penceresi bulunamadı.",
            }

        win = windows[0]
        self.window = win

        if win is not None:
            if win.isMinimized:
                win.restore()
                time.sleep(0.5)

            try:
                win.activate()
            except Exception as e:
                print(f"[UYARI] Pencere öne getirilemedi: {e}")

            curr_left = win.left
            curr_top = win.top
            hwnd = win._hWnd

            win32gui.SetWindowPos(
                hwnd,
                win32con.HWND_TOP,
                curr_left,
                curr_top,
                self.target_width,
                self.target_height,
                0,
            )
            time.sleep(0.5)

            return {
                "success": True,
                "size_data": {
                    "top": int(win.top),
                    "left": int(win.left),
                    "width": int(win.width),
                    "height": int(win.height),
                },
            }

        return {"success": False, "msg": "Beklenmeyen hata: Pencere nesnesi None."}

    def capture_snapshot(self) -> Optional[np.ndarray]:
        if not self.window:
            return None

        hwnd = self.window._hWnd
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        width = right - left
        height = bottom - top

        if width != self.target_width or height != self.target_height:
            print("\n[!] Pencere boyutu değiştirildi! Oto-tamir uygulanıyor...")
            self.get_emulator_window()
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            width = right - left
            height = bottom - top

        monitor = {"top": top, "left": left, "width": width, "height": height}

        try:
            with mss() as sct:
                sct_img = sct.grab(monitor)
                img = np.array(sct_img)
                return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        except Exception as e:
            print(f"[UYARI] Ekran yakalama hatası: {e}")
            return None
