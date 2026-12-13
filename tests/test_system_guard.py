import sys
from pathlib import Path

STAGING_ROOT = Path(__file__).resolve().parent.parent
if str(STAGING_ROOT) not in sys.path:
    sys.path.insert(0, str(STAGING_ROOT))


def test_guard_selective_options_suppress_siren_and_photo(monkeypatch):
    import system_control

    sc = system_control.SystemController()
    sc._sentry_active = True
    sc._sentry_ringing = False
    sc._sentry_options = {"charger": True, "motion": False, "alarm": False, "photo": False}

    siren_called = []
    flash_called = []
    monkeypatch.setattr(sc, "_force_max_volume", lambda: siren_called.append("vol"))
    monkeypatch.setattr(sc, "_launch_flash_screen", lambda r: flash_called.append(r))

    events = []
    sc._sentry_callback = lambda d: events.append(d)
    sc.trigger_sentry_alarm("Charger unplugged", "Test")

    assert siren_called == []
    assert flash_called == []
    assert len(events) == 1
    assert events[0]["photo"] is None
    assert sc.get_recent_photos() == []
    sc.disarm_sentry("Test")


def test_recent_photos_rolling_history():
    import system_control

    sc = system_control.SystemController()
    for i in range(15):
        sc.record_camera_photo(f"data:image/jpeg;base64,{i}", f"Motion {i}")
    photos = sc.get_recent_photos()
    assert len(photos) == 12
    assert photos[0]["reason"] == "Motion 14"
    assert photos[-1]["reason"] == "Motion 3"


def test_frozen_sentry_subprocess_uses_flag(monkeypatch):
    import system_control

    sc = system_control.SystemController()
    spawned = []
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", "C:\\EasyConnect.exe")
    monkeypatch.setattr(system_control.subprocess, "Popen", lambda cmd, **kw: spawned.append(cmd))

    sc._launch_flash_screen("Moved")
    assert spawned == [["C:\\EasyConnect.exe", "--sentry-screen", "Moved"]]


def test_agent_cli_parses_overlay_flags(monkeypatch):
    import agent

    called = []
    monkeypatch.setattr(agent, "_dispatch_overlay_flag", lambda flag, reason: called.append((flag, reason)) or True)
    monkeypatch.setattr(sys, "argv", ["EasyConnect.exe", "--private-screen"])
    agent.main()
    assert called == [("private-screen", "")]
