import asyncio
import sys
import time
from pathlib import Path

STAGING_ROOT = Path(__file__).resolve().parent.parent
if str(STAGING_ROOT) not in sys.path:
    sys.path.insert(0, str(STAGING_ROOT))

from aiohttp.test_utils import TestClient, TestServer


def test_update_and_alerts_endpoints_require_auth():
    import network

    async def _run():
        srv = network.NetworkServer()
        async with TestClient(TestServer(srv.app)) as client:
            for path, method in [
                ("/api/update/status", "get"),
                ("/api/update/check", "post"),
                ("/api/update/apply", "post"),
                ("/api/alerts", "get"),
            ]:
                resp = await getattr(client, method)(path)
                assert resp.status == 401

            pair = await client.post("/api/pair", json={"pairing_token": "local"})
            assert pair.status == 200
            tok = (await pair.json())["session_token"]

            ok_up = await client.get("/api/update/status", headers={"X-Session-Token": tok})
            assert ok_up.status == 200
            up_body = await ok_up.json()
            assert up_body["current_version"] == "3.0.0"

            ok_al = await client.get("/api/alerts", headers={"X-Session-Token": tok})
            assert ok_al.status == 200
            al_body = await ok_al.json()
            assert "alerts" in al_body and "enabled" in al_body

    asyncio.run(_run())


def test_ws_releases_held_keys_and_audio_on_disconnect(monkeypatch):
    import network
    import keyboard_control
    import audio_controller

    released = []
    audio_stopped = []
    monkeypatch.setattr(keyboard_control.keyboard, "release_all_held_keys", lambda sid=None: released.append(sid) or 1)
    monkeypatch.setattr(audio_controller.audio_controller, "stop_loopback_stream", lambda: audio_stopped.append(1) or {"active": False})

    async def _run():
        srv = network.NetworkServer()
        async with TestClient(TestServer(srv.app)) as client:
            pair = await client.post("/api/pair", json={"pairing_token": "local"})
            tok = (await pair.json())["session_token"]
            async with client.ws_connect("/ws") as ws:
                await ws.send_json({"event": "auth", "data": {"session_token": tok}})
                first = await ws.receive_json()
                assert first["event"] == "auth_success"

                await ws.send_json({"event": "routines:list", "data": {}})
                found_routines = False
                for _ in range(12):
                    try:
                        msg = await ws.receive_json(timeout=1.5)
                    except asyncio.TimeoutError:
                        break
                    if msg["event"] == "routines:data":
                        found_routines = True
                        assert len(msg["data"]["routines"]) >= 4
                        break
                assert found_routines

        assert len(released) >= 1
        assert len(audio_stopped) >= 1

    asyncio.run(_run())


def test_autoupdater_non_frozen_and_error_progress(monkeypatch):
    import auto_updater

    events = []
    up = auto_updater.AutoUpdater()
    up.set_progress_callback(lambda d: events.append(d))

    monkeypatch.setattr(sys, "frozen", False, raising=False)
    res_src = up.apply_update("https://example.com/EasyConnect.exe")
    assert res_src["success"] is False
    assert res_src.get("source_mode") is True
    assert "source" in res_src["message"].lower()

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", "C:\\CustomDir\\MyAgent.exe")

    def boom(*a, **kw):
        raise RuntimeError("Network down")

    monkeypatch.setattr(auto_updater.urllib.request, "urlopen", boom)
    monkeypatch.setattr(auto_updater.time, "sleep", lambda s: None)

    res_err = up.apply_update(f"https://github.com/{up.github_repo}/releases/download/v3.0.0/EasyConnect.exe")
    assert res_err["success"] is True

    deadline = time.time() + 3.0
    while up._downloading and time.time() < deadline:
        time.sleep(0.05)

    assert up._downloading is False
    assert any(e.get("status") == "error" for e in events)
