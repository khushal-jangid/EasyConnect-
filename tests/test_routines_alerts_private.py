import sys
from pathlib import Path

STAGING_ROOT = Path(__file__).resolve().parent.parent
if str(STAGING_ROOT) not in sys.path:
    sys.path.insert(0, str(STAGING_ROOT))


def test_routines_defaults_migration_and_run(tmp_path):
    import routines

    legacy = tmp_path / ".custom_remotes.json"
    legacy.write_text('[{"id":"c1","name":"Open Docs","icon":"globe","type":"app","target":"chrome"}]', encoding="utf-8")

    mgr = routines.RoutineManager(tmp_path / ".routines.json", legacy_file=legacy)
    items = mgr.list_routines()
    names = {r["name"] for r in items}
    assert {"Study mode", "Presentation", "Movie mode", "Lock everything", "Open Docs"} <= names

    ran = []
    res = mgr.run_routine("study_mode", "Phone", {
        "launch_app": lambda k, c: ran.append(("app", k, c)),
        "shortcut": lambda s: ran.append(("shortcut", s)),
    })
    assert res["success"] is True
    assert ("app", "vscode", "Phone") in ran
    assert any(x[0] == "shortcut" for x in ran)

    saved = mgr.save_routine({
        "name": "Focus Break",
        "subtitle": "Lock PC",
        "steps": [{"type": "power_action", "target": "lock"}],
    })
    assert saved["id"]
    assert mgr.delete_routine(saved["id"]) is True


def test_alerts_store_limit_and_toggle(tmp_path):
    import alerts

    pushed = []
    mgr = alerts.AlertsManager(tmp_path / ".alerts.json", max_entries=3)
    mgr.set_listener(lambda a: pushed.append(a))

    for i in range(5):
        mgr.add_alert("battery", f"Alert {i}", detail=f"Detail {i}", target_screen="pc-health")

    items = mgr.get_alerts()
    assert len(items) == 3
    assert items[0]["title"] == "Alert 4"
    assert items[0]["target_screen"] == "pc-health"
    assert len(pushed) == 5

    assert mgr.set_enabled(False) is False
    assert mgr.is_enabled() is False
    mgr.clear_alerts()
    assert mgr.get_alerts() == []


def test_private_screen_frozen_cmd_and_lifecycle(monkeypatch, tmp_path):
    import private_screen

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", "C:\\EasyConnect.exe")
    cmd = private_screen.build_subprocess_cmd("--private-screen", tmp_path / "private_screen.py")
    assert cmd == ["C:\\EasyConnect.exe", "--private-screen"]

    monkeypatch.setattr(sys, "frozen", False, raising=False)
    cmd_dev = private_screen.build_subprocess_cmd("--private-screen", tmp_path / "private_screen.py")
    assert cmd_dev == ["C:\\EasyConnect.exe", str(tmp_path / "private_screen.py")]

    class FakeProc:
        def poll(self):
            return None

        def terminate(self):
            pass

        def kill(self):
            pass

    ctrl = private_screen.PrivateScreenController()
    monkeypatch.setattr(ctrl, "_spawn_overlay", lambda: FakeProc())
    monkeypatch.setattr(ctrl, "_is_supported_os", lambda: True)
    st_on = ctrl.enable()
    assert st_on["active"] is True
    st_off = ctrl.disable()
    assert st_off["active"] is False
