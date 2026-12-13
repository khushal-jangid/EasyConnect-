"""
EasyConnect v3.0 - Private Screen (Capture-Excluded Black PC Monitor Overlay)
"""
import sys
import time
import ctypes
import subprocess
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from activity_log import audit_log

WDA_EXCLUDEFROMCAPTURE = 0x00000011
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
LWA_ALPHA = 0x00000002
HWND_TOPMOST = -1
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
VK_ESCAPE = 0x1B


def build_subprocess_cmd(flag: str, script_path: Path, *args: str) -> List[str]:
    """Build subprocess command safe for both Python source and frozen PyInstaller EXE."""
    if getattr(sys, "frozen", False):
        return [sys.executable, flag, *args]
    return [sys.executable, str(script_path), *args]


def _get_windows_build() -> int:
    if sys.platform != "win32":
        return 0
    try:
        return sys.getwindowsversion().build
    except Exception:
        return 0


def run_private_screen_overlay():
    """Run click-through capture-excluded fullscreen black overlay (Esc exits on PC)."""
    if sys.platform != "win32":
        return

    try:
        import tkinter as tk
    except ImportError:
        return

    user32 = ctypes.windll.user32
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass

    vx = user32.GetSystemMetrics(76)  # SM_XVIRTUALSCREEN
    vy = user32.GetSystemMetrics(77)  # SM_YVIRTUALSCREEN
    vw = user32.GetSystemMetrics(78) or user32.GetSystemMetrics(0)
    vh = user32.GetSystemMetrics(79) or user32.GetSystemMetrics(1)

    root = tk.Tk()
    root.title("EasyConnect Private Screen")
    root.configure(bg="#000000")
    root.overrideredirect(True)
    root.geometry(f"{vw}x{vh}+{vx}+{vy}")
    root.attributes("-topmost", True)
    root.update_idletasks()

    hwnd = user32.GetParent(root.winfo_id()) or root.winfo_id()

    ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    new_style = ex_style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
    user32.SetLayeredWindowAttributes(hwnd, 0, 255, LWA_ALPHA)
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    ok = user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
    if not ok:
        root.destroy()
        sys.exit(2)

    def check_escape():
        try:
            if user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000:
                root.destroy()
                return
            user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
            root.after(120, check_escape)
        except Exception:
            pass

    root.bind("<Escape>", lambda _e: root.destroy())
    root.after(120, check_escape)
    root.mainloop()


class PrivateScreenController:
    """Lifecycle controller for the capture-excluded black screen overlay."""

    def __init__(self):
        self._lock = threading.Lock()
        self._proc: Optional[Any] = None
        self._exit_callback: Optional[Callable[[Dict[str, Any]], None]] = None

    def set_exit_callback(self, callback: Optional[Callable[[Dict[str, Any]], None]]):
        with self._lock:
            self._exit_callback = callback

    def _is_supported_os(self) -> bool:
        return sys.platform == "win32" and _get_windows_build() >= 19041

    def _spawn_overlay(self):
        cmd = build_subprocess_cmd("--private-screen", Path(__file__).resolve())
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        return subprocess.Popen(cmd, creationflags=creationflags)

    def is_active(self) -> bool:
        with self._lock:
            if self._proc is None:
                return False
            if self._proc.poll() is not None:
                self._proc = None
                return False
            return True

    def enable(self, client_name: str = "Device") -> Dict[str, Any]:
        if not self._is_supported_os():
            return {
                "success": False,
                "active": False,
                "supported": False,
                "message": "Private screen requires Windows 10 (2004+) or Windows 11.",
            }
        proc = None
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                self._proc = self._spawn_overlay()
            proc = self._proc

        time.sleep(0.15)
        if proc is not None and proc.poll() is not None:
            with self._lock:
                self._proc = None
            return {
                "success": False,
                "active": False,
                "supported": False,
                "message": "Private screen overlay could not stay active on this display.",
            }

        def _watch_exit(p):
            try:
                if hasattr(p, "wait"):
                    p.wait()
            except Exception:
                return
            cb = None
            with self._lock:
                if self._proc is p:
                    self._proc = None
                    cb = self._exit_callback
            if cb:
                try:
                    cb({"success": True, "active": False, "supported": self._is_supported_os(), "message": "Private screen closed on PC"})
                except Exception:
                    pass

        if proc is not None and hasattr(proc, "wait"):
            threading.Thread(target=_watch_exit, args=(proc,), daemon=True).start()

        audit_log.log("PRIVATE_SCREEN_ON", "Private black screen overlay enabled", client_name)
        return {
            "success": True,
            "active": True,
            "supported": True,
            "message": "PC screen is black now (Esc on PC exits)",
        }

    def disable(self, client_name: str = "Device") -> Dict[str, Any]:
        with self._lock:
            if self._proc is not None:
                try:
                    self._proc.terminate()
                    self._proc.kill()
                except Exception:
                    pass
                self._proc = None
        audit_log.log("PRIVATE_SCREEN_OFF", "Private black screen overlay disabled", client_name)
        return {
            "success": True,
            "active": False,
            "supported": self._is_supported_os(),
            "message": "Private screen turned off",
        }

    def get_status(self) -> Dict[str, Any]:
        return {
            "active": self.is_active(),
            "supported": self._is_supported_os(),
        }


private_screen = PrivateScreenController()

if __name__ == "__main__":
    run_private_screen_overlay()
