"""
EasyConnect v3.0 - Non-Blocking Auto-Update Notification & Live-Progress Updater Engine
"""
import os
import sys
import re
import json
import time
import urllib.request
import threading
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import config
from activity_log import audit_log


def parse_version(v_str: str) -> tuple:
    """Extract integer version components from version strings like 'v3.0.0' -> (3, 0, 0)."""
    nums = re.findall(r"\d+", str(v_str))
    return tuple(map(int, nums)) if nums else (0, 0, 0)


class AutoUpdater:
    """Background update checker and live-progress executable updater."""

    def __init__(self):
        self.current_version = getattr(config, "APP_VERSION", "3.0.0")
        self.github_repo = getattr(config, "GITHUB_REPO", "khushal-jangid/EasyConnect-")
        self.api_url = f"https://api.github.com/repos/{self.github_repo}/releases/latest"

        self._update_info: Dict[str, Any] = {
            "has_update": False,
            "checked": False,
            "current_version": self.current_version,
            "latest_version": self.current_version,
            "release_name": "",
            "release_notes": "",
            "download_url": "",
            "asset_size_mb": 0.0,
            "published_at": "",
            "html_url": f"https://github.com/{self.github_repo}/releases",
            "is_frozen": bool(getattr(sys, "frozen", False)),
            "error": "",
        }
        self._progress: Dict[str, Any] = {
            "status": "idle",
            "percent": 0,
            "downloaded_mb": 0.0,
            "total_mb": 0.0,
            "message": "",
        }
        self._lock = threading.Lock()
        self._downloading = False
        self._progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None

    def set_progress_callback(self, callback: Optional[Callable[[Dict[str, Any]], None]]):
        """Register callback invoked on live update download/install state transitions."""
        with self._lock:
            self._progress_callback = callback

    def _emit_progress(
        self,
        status: str,
        percent: int = 0,
        downloaded_mb: float = 0.0,
        total_mb: float = 0.0,
        message: str = "",
    ):
        payload = {
            "status": status,
            "percent": max(0, min(100, int(percent))),
            "downloaded_mb": round(float(downloaded_mb), 2),
            "total_mb": round(float(total_mb), 2),
            "message": message,
        }
        cb = None
        with self._lock:
            self._progress = payload
            cb = self._progress_callback
        if cb:
            try:
                cb(dict(payload))
            except Exception:
                pass

    def check_for_updates(self, timeout: float = 4.0) -> Dict[str, Any]:
        """Query GitHub Releases API for the latest version tag."""
        req = urllib.request.Request(
            self.api_url,
            headers={
                "User-Agent": f"EasyConnect-AutoUpdater/{self.current_version}",
                "Accept": "application/vnd.github.v3+json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    latest_tag = data.get("tag_name", "").strip()
                    current_v = parse_version(self.current_version)
                    latest_v = parse_version(latest_tag)
                    has_update = latest_v > current_v

                    download_url = ""
                    asset_size_mb = 0.0
                    for asset in data.get("assets", []):
                        if asset.get("name", "").lower().endswith(".exe"):
                            download_url = asset.get("browser_download_url", "")
                            asset_size_mb = round(asset.get("size", 0) / (1024 * 1024), 1)
                            break
                    if not download_url:
                        download_url = f"https://github.com/{self.github_repo}/releases/latest/download/EasyConnect.exe"

                    with self._lock:
                        self._update_info = {
                            "has_update": has_update,
                            "checked": True,
                            "current_version": self.current_version,
                            "latest_version": latest_tag or self.current_version,
                            "release_name": data.get("name", latest_tag),
                            "release_notes": (data.get("body") or "")[:1500],
                            "download_url": download_url,
                            "asset_size_mb": asset_size_mb,
                            "published_at": data.get("published_at", ""),
                            "html_url": data.get("html_url", f"https://github.com/{self.github_repo}/releases"),
                            "is_frozen": bool(getattr(sys, "frozen", False)),
                            "error": "",
                        }
                    if has_update:
                        print(f"\n\033[93m✨ [UPDATE AVAILABLE] New version {latest_tag} is ready! (Current: {self.current_version})\033[0m")
                        print(f"\033[93m👉 Download: {download_url}\033[0m\n", flush=True)
                        audit_log.log("UPDATE_AVAILABLE", f"New version {latest_tag} available", "AutoUpdater")
        except Exception as err:
            with self._lock:
                self._update_info["checked"] = True
                self._update_info["is_frozen"] = bool(getattr(sys, "frozen", False))
                self._update_info["error"] = str(err)

        return self.get_update_info()

    def get_update_info(self) -> Dict[str, Any]:
        """Get cached update status and progress dictionary."""
        with self._lock:
            info = dict(self._update_info)
            info["is_frozen"] = bool(getattr(sys, "frozen", False))
            info["downloading"] = self._downloading
            info["progress"] = dict(self._progress)
            return info

    def start_background_check(self):
        """Spawn background worker to check for updates without delaying startup."""
        thread = threading.Thread(target=self.check_for_updates, daemon=True)
        thread.start()

    def _is_valid_download_url(self, url: Optional[str]) -> bool:
        if not url or not isinstance(url, str):
            return False
        return url.startswith(f"https://github.com/{self.github_repo}/releases/")

    def _build_updater_bat(self, temp_exe: Path, target_exe: Path) -> str:
        """Build self-deleting batch script with ping retry loop safe under CREATE_NO_WINDOW."""
        return f"""@echo off
for /L %%i in (1,1,10) do (
    ping -n 2 127.0.0.1 > nul
    if exist "{temp_exe}" (
        move /y "{temp_exe}" "{target_exe}" > nul 2>&1
    )
    if not exist "{temp_exe}" goto done
)
:done
start "" "{target_exe}"
del "%~f0"
"""

    def apply_update(self, download_url: Optional[str] = None) -> Dict[str, Any]:
        """Download latest executable with live progress and schedule seamless in-place replacement."""
        html_url = self._update_info.get("html_url", f"https://github.com/{self.github_repo}/releases")
        if not getattr(sys, "frozen", False):
            msg = (
                f"Running from Python source (v{self.current_version}). "
                "Download EasyConnect.exe from Releases or run 'git pull' to update."
            )
            self._emit_progress("error", 0, 0.0, 0.0, msg)
            return {
                "success": False,
                "source_mode": True,
                "html_url": html_url,
                "message": msg,
            }

        with self._lock:
            if self._downloading:
                return {"success": False, "message": "Update download is already in progress"}
            url = download_url or self._update_info.get("download_url")
            if not url:
                msg = "No download URL available. Run 'Check for updates' first."
                self._progress = {"status": "error", "percent": 0, "downloaded_mb": 0.0, "total_mb": 0.0, "message": msg}
                return {"success": False, "message": msg}
            if not self._is_valid_download_url(url):
                msg = "Invalid update download URL rejected."
                self._progress = {"status": "error", "percent": 0, "downloaded_mb": 0.0, "total_mb": 0.0, "message": msg}
                return {"success": False, "message": msg}
            self._downloading = True

        self._emit_progress("starting", 0, 0.0, 0.0, "Connecting to GitHub Releases...")

        def _do_update():
            temp_exe = None
            try:
                target_exe = Path(sys.executable).resolve()
                base_dir = target_exe.parent
                temp_exe = base_dir / f"{target_exe.stem}_update.exe"
                updater_bat = base_dir / "_apply_update.bat"

                print(f"[*] Downloading new version from {url}...")
                headers = {
                    "User-Agent": f"EasyConnect-AutoUpdater/{self.current_version}",
                    "Accept": "*/*",
                }

                download_ok = False
                last_err = None
                for attempt in range(1, 4):
                    try:
                        req = urllib.request.Request(url, headers=headers)
                        with urllib.request.urlopen(req, timeout=60) as resp, open(temp_exe, "wb") as f:
                            total = int(resp.headers.get("content-length", 0) or 0)
                            total_mb = total / (1024 * 1024) if total > 0 else 0.0
                            done = 0
                            last_emit = 0.0
                            while True:
                                chunk = resp.read(128 * 1024)
                                if not chunk:
                                    break
                                f.write(chunk)
                                done += len(chunk)
                                now = time.time()
                                if now - last_emit >= 0.4:
                                    done_mb = done / (1024 * 1024)
                                    pct = int((done / total) * 100) if total > 0 else 0
                                    self._emit_progress(
                                        "downloading",
                                        pct,
                                        done_mb,
                                        total_mb,
                                        f"Downloading {done_mb:.1f} MB" + (f" / {total_mb:.1f} MB" if total_mb else ""),
                                    )
                                    last_emit = now
                            done_mb = done / (1024 * 1024)
                            self._emit_progress("downloading", 100, done_mb, total_mb or done_mb, "Download complete")
                        download_ok = True
                        break
                    except Exception as err:
                        last_err = err
                        print(f"[*] Download attempt {attempt}/3 failed ({err}). Retrying...", flush=True)
                        time.sleep(2)

                if not download_ok:
                    raise last_err

                self._emit_progress("installing", 100, 0.0, 0.0, "Installing update and restarting PC agent...")
                print("[*] Update downloaded successfully (100%). Spawning restart script...")
                audit_log.log("UPDATE_DOWNLOADED", "New version downloaded, restarting application", "AutoUpdater")

                # Clean up overlays, held keys, and active audio/sentry before replacing EXE
                try:
                    from private_screen import private_screen
                    from system_control import system
                    from keyboard_control import keyboard
                    from audio_controller import audio_controller
                    private_screen.disable("AutoUpdater")
                    system.disarm_sentry("AutoUpdater")
                    keyboard.release_all_held_keys()
                    audio_controller.stop_loopback_stream()
                except Exception:
                    pass

                bat_script = self._build_updater_bat(temp_exe, target_exe)
                updater_bat.write_text(bat_script, encoding="utf-8")
                subprocess.Popen(
                    ["cmd.exe", "/c", str(updater_bat)],
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                )

                time.sleep(0.5)
                os._exit(0)
            except Exception as e:
                print(f"[Update Error]: {e}")
                if temp_exe and temp_exe.exists():
                    try:
                        temp_exe.unlink()
                    except Exception:
                        pass
                with self._lock:
                    self._downloading = False
                self._emit_progress("error", 0, 0.0, 0.0, f"Update failed: {e}")

        thread = threading.Thread(target=_do_update, daemon=True)
        thread.start()
        return {"success": True, "message": "Downloading update on PC. Progress will appear here."}


# Global auto-updater instance
auto_updater = AutoUpdater()
