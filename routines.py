"""
EasyConnect v3.0 - Multi-Step Routines Engine & Legacy Custom Remote Migration
"""
import json
import time
import uuid
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import config
from activity_log import audit_log

DEFAULT_ROUTINES: List[Dict[str, Any]] = [
    {
        "id": "study_mode",
        "name": "Study mode",
        "subtitle": "VS Code + music",
        "icon": "code",
        "tone": "blue",
        "builtin": True,
        "steps": [
            {"type": "launch_app", "target": "vscode"},
            {"type": "shortcut", "target": "play_pause"},
        ],
    },
    {
        "id": "presentation",
        "name": "Presentation",
        "subtitle": "Slides + clicker",
        "icon": "screen",
        "tone": "blue",
        "builtin": True,
        "steps": [
            {"type": "key", "target": "f5"},
            {"type": "navigate", "target": "slides"},
        ],
    },
    {
        "id": "movie_mode",
        "name": "Movie mode",
        "subtitle": "Dim screen + VLC",
        "icon": "play",
        "tone": "blue",
        "builtin": True,
        "steps": [
            {"type": "brightness", "target": 35},
            {"type": "shortcut", "target": "play_pause"},
        ],
    },
    {
        "id": "lock_everything",
        "name": "Lock everything",
        "subtitle": "Close tabs and lock",
        "icon": "lock",
        "tone": "danger",
        "builtin": True,
        "steps": [
            {"type": "shortcut", "target": "ctrl+w"},
            {"type": "power_action", "target": "lock"},
        ],
    },
]


POWER_PERMS = {
    "lock": "power_lock",
    "sleep": "power_lock",
    "restart": "power_restart",
    "shutdown": "power_shutdown",
}

STEP_PERMS = {
    "launch_app": "app_launcher",
    "shortcut": "keyboard",
    "key": "keyboard",
    "volume": "media",
}


class RoutineManager:
    """Persists and executes multi-step PC automation routines."""

    def __init__(self, routines_file: Optional[Path] = None, legacy_file: Optional[Path] = None):
        self._lock = threading.Lock()
        self._file = Path(routines_file) if routines_file else Path(config.ROUTINES_FILE)
        self._legacy_file = Path(legacy_file) if legacy_file else Path(config.CUSTOM_REMOTES_FILE)
        self._routines: List[Dict[str, Any]] = []
        self._load()

    def _load(self):
        if self._file.exists():
            try:
                data = json.loads(self._file.read_text(encoding="utf-8"))
                if isinstance(data, list) and data:
                    self._routines = data
                    return
            except Exception:
                pass

        self._routines = [dict(r, steps=[dict(s) for s in r.get("steps", [])]) for r in DEFAULT_ROUTINES]
        self._migrate_legacy_custom_remotes()
        self._save()

    def _migrate_legacy_custom_remotes(self):
        if not self._legacy_file.exists():
            return
        try:
            legacy = json.loads(self._legacy_file.read_text(encoding="utf-8"))
            if not isinstance(legacy, list):
                return
            existing_names = {r.get("name", "").lower() for r in self._routines}
            for item in legacy:
                name = str(item.get("name", "")).strip()
                target = str(item.get("target", "")).strip()
                if not name or not target or name.lower() in existing_names:
                    continue
                act_type = item.get("type", "shortcut")
                step_type = "launch_app" if act_type == "app" else ("power_action" if act_type == "action" else "shortcut")
                self._routines.append({
                    "id": f"custom_{item.get('id') or uuid.uuid4().hex[:8]}",
                    "name": name,
                    "subtitle": f"Migrated · {target}",
                    "icon": "bolt",
                    "tone": "danger" if step_type == "power_action" else "blue",
                    "builtin": False,
                    "steps": [{"type": step_type, "target": target}],
                })
                existing_names.add(name.lower())
        except Exception:
            pass

    def _save(self):
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            self._file.write_text(json.dumps(self._routines, indent=2), encoding="utf-8")
        except Exception:
            pass

    def list_routines(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(r) for r in self._routines]

    def save_routine(self, routine: Dict[str, Any]) -> Dict[str, Any]:
        name = str(routine.get("name", "")).strip()
        if not name:
            raise ValueError("Routine name is required")
        steps = routine.get("steps") or []
        if not isinstance(steps, list) or not steps:
            raise ValueError("At least one step is required")

        with self._lock:
            r_id = str(routine.get("id") or f"r_{uuid.uuid4().hex[:8]}").strip()
            entry = {
                "id": r_id,
                "name": name,
                "subtitle": str(routine.get("subtitle") or f"{len(steps)} step(s)").strip(),
                "icon": str(routine.get("icon") or "bolt"),
                "tone": str(routine.get("tone") or "blue"),
                "builtin": bool(routine.get("builtin", False)),
                "steps": steps,
            }
            idx = next((i for i, item in enumerate(self._routines) if item.get("id") == r_id), None)
            if idx is not None:
                self._routines[idx] = entry
            else:
                self._routines.append(entry)
            self._save()
            return dict(entry)

    def delete_routine(self, routine_id: str) -> bool:
        with self._lock:
            before = len(self._routines)
            self._routines = [r for r in self._routines if r.get("id") != routine_id]
            if len(self._routines) != before:
                self._save()
                return True
            return False

    def run_routine(
        self,
        routine_id: str,
        client_name: str,
        handlers: Dict[str, Callable[..., Any]],
        permission_checker: Optional[Callable[[str], bool]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            routine = next((r for r in self._routines if r.get("id") == routine_id), None)
        if not routine:
            return {"success": False, "message": f"Routine '{routine_id}' not found"}

        if permission_checker is not None:
            for step in routine.get("steps", []):
                stype = str(step.get("type", "")).strip()
                target = str(step.get("target", "")).strip().lower()
                perm = POWER_PERMS.get(target, "power_lock") if stype == "power_action" else STEP_PERMS.get(stype)
                if perm and not permission_checker(perm):
                    return {
                        "success": False,
                        "permission_denied": perm,
                        "message": f"Action '{perm}' is disabled for this device.",
                    }

        navigate_to: Optional[str] = None
        executed = 0
        for step in routine.get("steps", []):
            stype = str(step.get("type", "")).strip()
            target = step.get("target")
            if stype == "launch_app" and "launch_app" in handlers:
                handlers["launch_app"](str(target), client_name)
                executed += 1
            elif stype == "shortcut" and "shortcut" in handlers:
                handlers["shortcut"](str(target))
                executed += 1
            elif stype == "key" and "key" in handlers:
                handlers["key"](str(target))
                executed += 1
            elif stype == "brightness" and "brightness" in handlers:
                handlers["brightness"](int(target))
                executed += 1
            elif stype == "volume" and "volume" in handlers:
                handlers["volume"](int(target))
                executed += 1
            elif stype == "power_action" and "power_action" in handlers:
                handlers["power_action"](str(target), client_name)
                executed += 1
            elif stype == "delay_ms":
                time.sleep(min(3.0, max(0.0, float(target or 0) / 1000.0)))
                executed += 1
            elif stype == "navigate":
                navigate_to = str(target)
                executed += 1

        audit_log.log("ROUTINE_RUN", f"Ran routine '{routine['name']}' ({executed} steps)", client_name)
        return {
            "success": True,
            "id": routine_id,
            "name": routine["name"],
            "executed": executed,
            "navigate_to": navigate_to,
            "message": f"Ran {routine['name']}",
        }


routine_manager = RoutineManager()
