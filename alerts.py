"""
EasyConnect v3.0 - Real-Time Alerts Feed & Notification Center
"""
import json
import time
import uuid
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import config


class AlertsManager:
    """Thread-safe alerts history store with push listener and toggle state."""

    def __init__(self, alerts_file: Optional[Path] = None, max_entries: int = 100):
        self._lock = threading.Lock()
        self._file = Path(alerts_file) if alerts_file else Path(config.ALERTS_FILE)
        self._max_entries = max_entries
        self._enabled = True
        self._alerts: List[Dict[str, Any]] = []
        self._listener: Optional[Callable[[Dict[str, Any]], None]] = None
        self._load()

    def _load(self):
        if not self._file.exists():
            return
        try:
            data = json.loads(self._file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._enabled = bool(data.get("enabled", True))
                raw = data.get("alerts", [])
                if isinstance(raw, list):
                    self._alerts = raw[: self._max_entries]
        except Exception:
            pass

    def _save(self):
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            payload = {"enabled": self._enabled, "alerts": self._alerts}
            self._file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def set_listener(self, listener: Optional[Callable[[Dict[str, Any]], None]]):
        with self._lock:
            self._listener = listener

    def set_enabled(self, enabled: bool) -> bool:
        with self._lock:
            self._enabled = bool(enabled)
            self._save()
            return self._enabled

    def is_enabled(self) -> bool:
        with self._lock:
            return self._enabled

    def add_alert(
        self,
        category: str,
        title: str,
        detail: str = "",
        target_screen: str = "home",
    ) -> Dict[str, Any]:
        """Record a new user-facing alert and notify active listeners if enabled."""
        now = time.time()
        entry = {
            "id": uuid.uuid4().hex[:10],
            "category": str(category),
            "title": str(title),
            "detail": str(detail),
            "target_screen": str(target_screen),
            "timestamp": int(now),
            "time_str": time.strftime("%I:%M %p", time.localtime(now)).lstrip("0"),
        }
        listener = None
        enabled = True
        with self._lock:
            self._alerts.insert(0, entry)
            if len(self._alerts) > self._max_entries:
                self._alerts = self._alerts[: self._max_entries]
            self._save()
            listener = self._listener
            enabled = self._enabled

        if listener and enabled:
            try:
                listener(entry)
            except Exception:
                pass
        return entry

    def get_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(a) for a in self._alerts[:limit]]

    def clear_alerts(self):
        with self._lock:
            self._alerts.clear()
            self._save()

    def get_state(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "enabled": self._enabled,
                "alerts": [dict(a) for a in self._alerts[:50]],
            }


alerts_manager = AlertsManager()
