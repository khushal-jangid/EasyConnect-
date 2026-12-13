"""
EasyConnect - Keyboard & System Shortcut Control
"""
import time
import sys
import threading
import pyautogui

# Disable pyautogui failsafe delay for snappy response
pyautogui.PAUSE = 0.01
pyautogui.FAILSAFE = False

KEY_MAP = {
    "enter": "enter",
    "return": "enter",
    "escape": "esc",
    "esc": "esc",
    "backspace": "backspace",
    "tab": "tab",
    "space": "space",
    " ": "space",
    "arrowup": "up",
    "up": "up",
    "arrowdown": "down",
    "down": "down",
    "arrowleft": "left",
    "left": "left",
    "arrowright": "right",
    "right": "right",
    "delete": "delete",
    "home": "home",
    "end": "end",
    "pageup": "pageup",
    "pagedown": "pagedown",
    "capslock": "capslock",
    "win": "win",
    "shift": "shift",
    "ctrl": "ctrl",
    "alt": "alt",
}


class KeyboardController:
    """Handles keyboard typing, special keys, per-session held keys, and system hotkeys."""

    def __init__(self):
        self._lock = threading.Lock()
        self._held_by_session = {}

    def type_text(self, text: str):
        """Type a full text string."""
        if not text:
            return
        try:
            pyautogui.write(text, interval=0.005)
        except Exception:
            # Fallback for unicode / non-ascii characters via clipboard
            import clipboard
            clipboard.clip.set_text(text)
            pyautogui.hotkey("ctrl", "v")

    def press_key(self, key_name: str):
        """Press a single key."""
        k = key_name.lower().strip()
        mapped = KEY_MAP.get(k, k)
        try:
            pyautogui.press(mapped)
        except Exception as e:
            print(f"[Keyboard] Key press error: {e}")

    def key_down(self, key_name: str, session_id: str = "default") -> bool:
        """Hold down a key cleanly per session until key_up or release_all_held_keys."""
        k = key_name.lower().strip()
        if not k:
            return False
        mapped = KEY_MAP.get(k, k)
        sid = session_id or "default"
        try:
            with self._lock:
                already_held = any(mapped in keys for keys in self._held_by_session.values())
                sess_keys = self._held_by_session.setdefault(sid, set())
                sess_keys.add(mapped)
                if not already_held:
                    pyautogui.keyDown(mapped)
            return True
        except Exception as e:
            print(f"[Keyboard] Key down error: {e}")
            return False

    def key_up(self, key_name: str, session_id: str = "default") -> bool:
        """Release a previously held key for a session (releases OS key if no session holds it)."""
        k = key_name.lower().strip()
        if not k:
            return False
        mapped = KEY_MAP.get(k, k)
        sid = session_id or "default"
        try:
            with self._lock:
                sess_keys = self._held_by_session.get(sid)
                if sess_keys:
                    sess_keys.discard(mapped)
                    if not sess_keys:
                        self._held_by_session.pop(sid, None)
                still_held = any(mapped in keys for keys in self._held_by_session.values())
                if not still_held:
                    pyautogui.keyUp(mapped)
            return True
        except Exception as e:
            print(f"[Keyboard] Key up error: {e}")
            return False

    def release_all_held_keys(self, session_id: str = None) -> int:
        """Release held keys for one session, or across all sessions when session_id is None."""
        keys_to_release = []
        with self._lock:
            if session_id is None:
                all_keys = set()
                for ks in self._held_by_session.values():
                    all_keys.update(ks)
                self._held_by_session.clear()
                keys_to_release = list(all_keys)
            else:
                removed = self._held_by_session.pop(session_id, set())
                for k in removed:
                    if not any(k in ks for ks in self._held_by_session.values()):
                        keys_to_release.append(k)
        released = 0
        for mapped in keys_to_release:
            try:
                pyautogui.keyUp(mapped)
                released += 1
            except Exception:
                pass
        return released

    def press_shortcut(self, shortcut: str):
        """
        Execute system shortcuts like:
        - 'ctrl+c', 'ctrl+v', 'ctrl+z', 'ctrl+a', 'ctrl+s', 'ctrl+w'
        - 'alt+tab', 'alt+f4'
        - 'win+d', 'win+e', 'win+l', 'win+r'
        - 'volume_up', 'volume_down', 'volume_mute', 'play_pause'
        """
        sc = shortcut.lower().strip()

        # Windows Media Keys
        if sc in ["play_pause", "play", "pause"]:
            pyautogui.press("playpause")
            return
        elif sc in ["volume_up", "vol_up"]:
            pyautogui.press("volumeup")
            return
        elif sc in ["volume_down", "vol_down"]:
            pyautogui.press("volumedown")
            return
        elif sc in ["volume_mute", "mute"]:
            pyautogui.press("volumemute")
            return
        elif sc in ["next_track", "next"]:
            pyautogui.press("nexttrack")
            return
        elif sc in ["prev_track", "prev"]:
            pyautogui.press("prevtrack")
            return

        # Handle Win key shortcuts specifically for Windows
        if sys.platform == "win32" and "win" in sc:
            parts = [p.strip() for p in sc.split("+")]
            if len(parts) == 1 and parts[0] == "win":
                pyautogui.press("win")
            else:
                pyautogui.hotkey(*parts)
            return

        # General combination hotkeys
        parts = sc.split("+")
        try:
            pyautogui.hotkey(*parts)
        except Exception as e:
            print(f"[Keyboard] Shortcut error: {e}")

# Global instance
keyboard = KeyboardController()
