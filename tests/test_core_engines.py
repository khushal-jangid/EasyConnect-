import sys
from pathlib import Path

STAGING_ROOT = Path(__file__).resolve().parent.parent
if str(STAGING_ROOT) not in sys.path:
    sys.path.insert(0, str(STAGING_ROOT))


def test_config_version_is_3_0_0():
    import config

    assert config.APP_VERSION == "3.0.0"
    assert config.SERVER_NAME == "EasyConnect Agent v3.0"
    assert hasattr(config, "ROUTINES_FILE")
    assert hasattr(config, "ALERTS_FILE")


def test_requirements_contains_pyaudiowpatch():
    req_text = (STAGING_ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "pyaudiowpatch" in req_text.lower()


def test_keyboard_hold_and_release_all(monkeypatch):
    import keyboard_control

    calls = []
    monkeypatch.setattr(keyboard_control.pyautogui, "keyDown", lambda k: calls.append(("down", k)))
    monkeypatch.setattr(keyboard_control.pyautogui, "keyUp", lambda k: calls.append(("up", k)))

    kc = keyboard_control.KeyboardController()
    assert kc.key_down("w") is True
    assert kc.key_down("shift") is True
    assert kc.key_up("w") is True
    assert ("up", "w") in calls

    assert kc.key_down("w") is True
    released = kc.release_all_held_keys()
    assert released == 2
    assert calls.count(("up", "w")) == 2
    assert ("up", "shift") in calls
    assert kc.release_all_held_keys() == 0


def test_audio_volume_clamping_and_missing_loopback(monkeypatch):
    import audio_controller

    ac = audio_controller.AudioController()
    monkeypatch.setattr(ac, "_probe_wasapi_loopback", lambda: None)
    res = ac.start_loopback_stream(lambda chunk: None)
    assert res["active"] is False
    assert res["supported"] is False

    written_scalars = []
    written_mutes = []
    monkeypatch.setattr(ac, "_set_endpoint_volume_scalar", lambda s: written_scalars.append(s) or True)
    monkeypatch.setattr(ac, "_set_endpoint_mute", lambda m: written_mutes.append(m) or True)

    out_high = ac.set_master_volume(145)
    assert out_high["success"] is True
    assert out_high["level"] == 100
    assert written_scalars[-1] == 1.0

    out_low = ac.set_master_volume(-10)
    assert out_low["level"] == 0
    assert written_scalars[-1] == 0.0

    mute_res = ac.set_master_mute(True)
    assert mute_res["success"] is True
    assert mute_res["muted"] is True
    assert written_mutes[-1] is True
