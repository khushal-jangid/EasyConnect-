import asyncio
import sys
from pathlib import Path

STAGING_ROOT = Path(__file__).resolve().parent.parent
if str(STAGING_ROOT) not in sys.path:
    sys.path.insert(0, str(STAGING_ROOT))

from aiohttp.test_utils import TestClient, TestServer


def test_routines_run_enforces_permissions(monkeypatch, tmp_path):
    import network
    import routines
    import system_control

    mgr = routines.RoutineManager(tmp_path / ".routines.json")
    mgr.save_routine({
        "id": "bad_shutdown",
        "name": "Bad Shutdown",
        "steps": [{"type": "power_action", "target": "shutdown"}],
    })
    monkeypatch.setattr(network, "routine_manager", mgr)

    called = []
    monkeypatch.setattr(system_control.system, "execute_power_action", lambda act, c: called.append(act) or {"success": True})

    async def _run():
        srv = network.NetworkServer()
        async with TestClient(TestServer(srv.app)) as client:
            pair = await client.post("/api/pair", json={"pairing_token": "local"})
            tok = (await pair.json())["session_token"]
            async with client.ws_connect("/ws") as ws:
                await ws.send_json({"event": "auth", "data": {"session_token": tok}})
                await ws.receive_json()
                await ws.send_json({"event": "routines:run", "data": {"id": "bad_shutdown"}})
                denied = False
                for _ in range(15):
                    try:
                        msg = await ws.receive_json(timeout=1.0)
                    except asyncio.TimeoutError:
                        break
                    if msg["event"] == "permission_denied":
                        denied = True
                        break
                assert denied is True
                assert called == []

    asyncio.run(_run())


def test_legacy_app_js_absent_and_docs_accurate():
    assert not (STAGING_ROOT / "static" / "app.js").exists()
    docs_html = (STAGING_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "Node.js" not in docs_html
    assert "1-Tap RAM" not in docs_html
    assert "16 FPS" not in docs_html


def test_autoupdater_rejects_untrusted_download_url(monkeypatch):
    import auto_updater

    up = auto_updater.AutoUpdater()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    res = up.apply_update("https://evil.example.com/payload.exe")
    assert res["success"] is False
    assert "invalid" in res["message"].lower()


def test_autoupdater_bat_uses_ping_retry_and_cleanup_on_error(monkeypatch, tmp_path):
    import auto_updater

    up = auto_updater.AutoUpdater()
    fake_exe = tmp_path / "EasyConnect.exe"
    fake_exe.write_bytes(b"old")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(fake_exe))

    partial = tmp_path / "EasyConnect_update.exe"
    partial.write_bytes(b"partial")

    def fail_open(*a, **kw):
        raise RuntimeError("boom")

    monkeypatch.setattr(auto_updater.urllib.request, "urlopen", fail_open)
    monkeypatch.setattr(auto_updater.time, "sleep", lambda s: None)
    res = up.apply_update(f"https://github.com/{up.github_repo}/releases/download/v3.0.0/EasyConnect.exe")
    assert res["success"] is True

    import time as _t
    deadline = _t.time() + 3.0
    while up._downloading and _t.time() < deadline:
        _t.sleep(0.05)
    assert not partial.exists()

    bat = up._build_updater_bat(partial, fake_exe)
    assert "timeout /t" not in bat.lower()
    assert "ping -n" in bat.lower()


def test_keyboard_per_session_scoping_on_disconnect(monkeypatch):
    import keyboard_control

    events = []
    monkeypatch.setattr(keyboard_control.pyautogui, "keyDown", lambda k: events.append(("down", k)))
    monkeypatch.setattr(keyboard_control.pyautogui, "keyUp", lambda k: events.append(("up", k)))

    kc = keyboard_control.KeyboardController()
    kc.key_down("w", session_id="s1")
    kc.key_down("a", session_id="s2")
    released = kc.release_all_held_keys(session_id="s1")
    assert released == 1
    assert ("up", "w") in events
    assert ("up", "a") not in events


def test_ws_rejects_commands_after_session_revoked():
    import network
    import authentication

    async def _run():
        srv = network.NetworkServer()
        async with TestClient(TestServer(srv.app)) as client:
            pair = await client.post("/api/pair", json={"pairing_token": "local"})
            tok = (await pair.json())["session_token"]
            async with client.ws_connect("/ws") as ws:
                await ws.send_json({"event": "auth", "data": {"session_token": tok}})
                msg = await ws.receive_json()
                assert msg["event"] == "auth_success"

                authentication.auth_manager.revoke_all_sessions()
                await ws.send_json({"event": "routines:list", "data": {}})
                got_auth_err = False
                for _ in range(15):
                    try:
                        m = await ws.receive_json(timeout=1.0)
                    except Exception:
                        break
                    if m.get("event") == "auth_error":
                        got_auth_err = True
                        break
                assert got_auth_err is True

    asyncio.run(_run())


def test_private_screen_detects_early_exit(monkeypatch):
    import private_screen

    class ExitedProc:
        def poll(self):
            return 2

        def terminate(self):
            pass

        def kill(self):
            pass

    ctrl = private_screen.PrivateScreenController()
    monkeypatch.setattr(ctrl, "_is_supported_os", lambda: True)
    monkeypatch.setattr(ctrl, "_spawn_overlay", lambda: ExitedProc())
    monkeypatch.setattr(private_screen.time, "sleep", lambda s: None)
    res = ctrl.enable("Phone")
    assert res["success"] is False
    assert res["active"] is False


def test_audio_downmix_multichannel_to_stereo():
    import struct
    import audio_controller

    # 1 frame of 4-channel int16: [1000, -1000, 500, -500]
    raw = struct.pack("<4h", 1000, -1000, 500, -500)
    stereo = audio_controller._downmix_pcm_int16(raw, in_channels=4, out_channels=2)
    l, r = struct.unpack("<2h", stereo)
    assert l == 750 and r == -750
