"""
EasyConnect v3.0 - High-Performance Async Network Server & Secure Protocol Engine
"""
import os
import re
import sys
import time
import json
import asyncio
from pathlib import Path
from aiohttp import web, WSMsgType

import config
from authentication import auth_manager
from mouse_control import mouse
from keyboard_control import keyboard
from screen_capture import screen
from webcam_capture import webcam
from clipboard import clip
from file_manager import files
from system_control import system
from window_monitor import window_monitor
from activity_log import audit_log
from auto_updater import auto_updater
from media_server import media_server
from audio_controller import audio_controller
from private_screen import private_screen
from routines import routine_manager
from alerts import alerts_manager

# Resolve asset directories for dev & PyInstaller bundles
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    _base = Path(sys._MEIPASS)
    _exe_parent = Path(sys.executable).resolve().parent
    STATIC_DIR = (_base / "static") if (_base / "static").exists() else (_exe_parent / "static")
    DOCS_DIR = (_base / "docs") if (_base / "docs").exists() else (_exe_parent / "docs")
else:
    STATIC_DIR = Path(__file__).resolve().parent / "static"
    DOCS_DIR = Path(__file__).resolve().parent / "docs"

GESTURE_MAP = {
    "task_view": "win+tab", "show_desktop": "win+d", "alt_tab": "alt+tab",
    "alt_shift_tab": "alt+shift+tab", "search": "win+s", "action_center": "win+a",
    "desktop_next": "ctrl+win+right", "desktop_prev": "ctrl+win+left",
}

POWER_PERMS = {
    "lock": "power_lock", "sleep": "power_lock",
    "restart": "power_restart", "shutdown": "power_shutdown",
}


class NetworkServer:
    """Asynchronous HTTP and WebSocket server for EasyConnect v3.0."""

    def __init__(self, on_device_connected=None, on_device_disconnected=None):
        self.app = web.Application(client_max_size=config.MAX_UPLOAD_SIZE)
        self.runner = None
        self.site = None
        self.loop = None
        self.active_ws_connections = set()
        self._audio_clients = set()
        self.on_device_connected = on_device_connected
        self.on_device_disconnected = on_device_disconnected
        self._last_client_ping = time.time()
        self._client_had_ping = False
        self._watchdog_task = None
        self._active_peer_connections = set()
        self._ws_peers = {}
        self._authenticated_ws = set()
        self._last_battery_alert_state = None
        self._setup_routes()

    def _setup_routes(self):
        """Register REST APIs, static files, and download routes."""
        self.app.router.add_post("/api/pair", self.handle_pair)
        self.app.router.add_post("/api/qr/decode", self.handle_qr_decode)
        self.app.router.add_get("/api/status", self.handle_status)
        self.app.router.add_get("/api/files/download", self.handle_file_download)
        self.app.router.add_post("/api/files/upload", self.handle_file_upload)
        self.app.router.add_get("/api/security/logs", self.handle_security_logs)

        # Software Update & Alerts REST Routes
        self.app.router.add_get("/api/update/status", self.handle_update_status)
        self.app.router.add_post("/api/update/check", self.handle_update_check)
        self.app.router.add_post("/api/update/apply", self.handle_update_apply)
        self.app.router.add_get("/api/alerts", self.handle_alerts_list)

        # Media Server Streaming & Management Routes
        self.app.router.add_get("/api/media/library", self.handle_media_library)
        self.app.router.add_get("/api/media/stream", self.handle_media_stream)
        self.app.router.add_get("/api/media/thumbnail", self.handle_media_thumbnail)
        self.app.router.add_post("/api/media/play_pc", self.handle_media_play_pc)
        self.app.router.add_post("/api/media/folders/add", self.handle_media_add_folder)
        self.app.router.add_post("/api/media/folders/remove", self.handle_media_remove_folder)

        self.app.router.add_get("/ws", self.handle_websocket)

        # Web Client
        self.app.router.add_get("/", self.handle_index)
        self.app.router.add_static("/static", path=str(STATIC_DIR), name="static")

        # Official Download / Landing Page
        if DOCS_DIR.exists():
            self.app.router.add_get("/download", self.handle_download_page)
            self.app.router.add_get("/download/", self.handle_download_page)
            self.app.router.add_get("/download/style.css", self._serve_docs_asset("style.css"))
            self.app.router.add_get("/download/script.js", self._serve_docs_asset("script.js"))
            self.app.router.add_static("/docs", path=str(DOCS_DIR), name="docs")

    def _serve_docs_asset(self, filename: str):
        async def handler(request):
            f = DOCS_DIR / filename
            return web.FileResponse(f) if f.exists() else web.Response(status=404)
        return handler

    def _extract_session_token(self, request) -> str:
        return request.headers.get("X-Session-Token") or request.query.get("token") or ""

    async def handle_download_page(self, request):
        docs_file = DOCS_DIR / "index.html"
        if docs_file.exists():
            return web.FileResponse(docs_file, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
        return web.Response(text="EasyConnect Download page loading...", content_type="text/html")

    async def handle_index(self, request):
        index_file = STATIC_DIR / "index.html"
        if index_file.exists():
            return web.FileResponse(
                index_file,
                headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"},
            )
        return web.Response(text="EasyConnect Web Client starting...", content_type="text/html")

    async def handle_status(self, request):
        return web.json_response({
            "status": "online",
            "version": config.APP_VERSION,
            "device_id": config.DEVICE_ID,
            "device_name": config.DEVICE_NAME,
            "os": config.DEVICE_OS,
            "active_sessions": len(auth_manager.get_active_sessions()),
            "private_screen": private_screen.get_status(),
            "update": auto_updater.get_update_info(),
        })

    async def handle_qr_decode(self, request):
        """Decode QR pairing photo uploaded from mobile browsers on plain HTTP LAN."""
        try:
            reader = await request.multipart()
            field = await reader.next()
            if not field:
                return web.json_response({"error": "No image provided"}, status=400)
            raw = await field.read()
            if not raw:
                return web.json_response({"error": "Empty image"}, status=400)

            def _decode(img_bytes: bytes) -> str:
                import numpy as np
                import cv2
                arr = np.frombuffer(img_bytes, dtype=np.uint8)
                frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if frame is None:
                    return ""
                detector = cv2.QRCodeDetector()
                val, _, _ = detector.detectAndDecode(frame)
                return (val or "").strip()

            decoded = await asyncio.to_thread(_decode, raw)
            if not decoded:
                return web.json_response({"error": "Could not detect a QR code in that photo"}, status=400)

            match = re.search(r"[?&]pair=([A-Za-z0-9_-]+)", decoded)
            token = match.group(1) if match else decoded
            return web.json_response({"success": True, "pairing_token": token, "raw": decoded})
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    async def handle_update_status(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.json_response({"error": "Unauthorized"}, status=401)
        return web.json_response(auto_updater.get_update_info())

    async def handle_update_check(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.json_response({"error": "Unauthorized"}, status=401)
        info = await asyncio.to_thread(auto_updater.check_for_updates)
        self.broadcast_event("system:update_info", info)
        if info.get("has_update"):
            alerts_manager.add_alert(
                "update",
                f"Update {info.get('latest_version')} available",
                info.get("release_name", "Tap to update your PC agent"),
                target_screen="software-update",
            )
        return web.json_response(info)

    async def handle_update_apply(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.json_response({"error": "Unauthorized"}, status=401)
        download_url = None
        try:
            if request.can_read_body:
                body = await request.json()
                download_url = body.get("download_url")
        except Exception:
            pass
        res = auto_updater.apply_update(download_url)
        return web.json_response(res)

    async def handle_alerts_list(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.json_response({"error": "Unauthorized"}, status=401)
        return web.json_response(alerts_manager.get_state())

    async def handle_security_logs(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.json_response({"error": "Unauthorized"}, status=401)
        return web.json_response({"logs": audit_log.get_logs()})

    async def handle_pair(self, request):
        try:
            data = await request.json()
            token = data.get("pairing_token")
            if not token:
                return web.json_response({"error": "Missing pairing_token"}, status=400)

            is_loopback = request.remote in ("127.0.0.1", "::1", "localhost")
            client_info = {
                "device_id": data.get("device_id", "phone"),
                "name": data.get("name", "Local PC Browser" if is_loopback else "Smartphone"),
                "ip": request.remote,
            }
            if is_loopback and str(token).lower() in ("local", "localhost", "auto"):
                session_token = auth_manager.create_local_session(client_info)
            else:
                session_token = auth_manager.validate_and_consume_pairing_token(token, client_info)
            if not session_token:
                return web.json_response({"error": "Invalid or expired pairing token"}, status=401)

            if self.on_device_connected:
                self.on_device_connected(client_info)

            return web.json_response({
                "success": True,
                "session_token": session_token,
                "device_id": config.DEVICE_ID,
                "device_name": config.DEVICE_NAME,
                "os": config.DEVICE_OS,
                "version": config.APP_VERSION,
                "permissions": auth_manager.validate_session(session_token).get("permissions", {}),
            })
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    async def handle_file_download(self, request):
        token = request.query.get("token")
        if not auth_manager.check_permission(token, "files"):
            return web.Response(text="Unauthorized / Permission Denied", status=403)

        file_path = request.query.get("path")
        if not file_path or not os.path.exists(file_path) or not os.path.isfile(file_path):
            return web.Response(text="File not found", status=404)

        fname = os.path.basename(file_path)
        session_info = auth_manager.validate_session(token)
        audit_log.log("FILE_DOWNLOAD", f"Downloaded '{fname}'", session_info.get("client_name", "Device") if session_info else "Device")
        alerts_manager.add_alert("files", "Download finished", fname, target_screen="files")
        return web.FileResponse(file_path)

    async def handle_file_upload(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.check_permission(token, "files"):
            return web.json_response({"error": "Permission Denied: File transfers disabled for this device."}, status=403)

        reader = await request.multipart()
        field = await reader.next()
        dest_dir = request.query.get("dir") or str(Path.home() / "Downloads")

        if field and field.filename:
            file_data = await field.read()
            res = files.save_uploaded_file(dest_dir, field.filename, file_data)
            session_info = auth_manager.validate_session(token)
            audit_log.log("FILE_UPLOAD", f"Uploaded '{res['filename']}' ({res['size']} bytes)", session_info.get("client_name", "Device") if session_info else "Device")
            alerts_manager.add_alert("files", "File received on PC", res["filename"], target_screen="files")
            return web.json_response(res)

        return web.json_response({"error": "No file uploaded"}, status=400)

    async def handle_media_library(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.json_response({"error": "Unauthorized"}, status=401)
        category = request.query.get("category", "all")
        target_path = request.query.get("path")
        data = await asyncio.to_thread(media_server.scan_library, category, target_path)
        return web.json_response(data)

    async def handle_media_stream(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.Response(text="Unauthorized", status=401)
        file_path = request.query.get("path")
        if not file_path or not os.path.isfile(file_path):
            return web.Response(text="Media file not found", status=404)
        return web.FileResponse(file_path)

    async def handle_media_thumbnail(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.Response(text="Unauthorized", status=401)
        file_path = request.query.get("path")
        if not file_path or not os.path.isfile(file_path):
            return web.Response(status=404)
        thumb = await asyncio.to_thread(media_server.get_or_create_thumbnail, file_path)
        if thumb and thumb.exists():
            return web.FileResponse(thumb)
        return web.Response(status=404)

    async def handle_media_play_pc(self, request):
        token = self._extract_session_token(request)
        session_info = auth_manager.validate_session(token)
        if not session_info:
            return web.json_response({"error": "Unauthorized"}, status=401)
        try:
            data = await request.json()
            file_path = data.get("path")
            client_name = session_info.get("client_name", "Smartphone")
            res = media_server.play_on_pc(file_path, client_name)
            return web.json_response(res)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    async def handle_media_add_folder(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.json_response({"error": "Unauthorized"}, status=401)
        try:
            data = await request.json()
            folder = data.get("path", "")
            return web.json_response(media_server.add_custom_folder(folder))
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    async def handle_media_remove_folder(self, request):
        token = self._extract_session_token(request)
        if not auth_manager.validate_session(token):
            return web.json_response({"error": "Unauthorized"}, status=401)
        try:
            data = await request.json()
            folder = data.get("path", "")
            return web.json_response(media_server.remove_custom_folder(folder))
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    def broadcast_event(self, event: str, data: dict):
        """Thread-safe event broadcast to all active WebSocket clients."""
        if self.loop is None or self.loop.is_closed():
            return
        for conn in list(self.active_ws_connections):
            if not conn.closed:
                try:
                    asyncio.run_coroutine_threadsafe(conn.send_json({"event": event, "data": data}), self.loop)
                except Exception:
                    pass

    def _broadcast_audio_chunk(self, chunk: bytes):
        """Thread-safe PCM audio frame push to listening audio WebSocket clients."""
        if self.loop is None or self.loop.is_closed() or not chunk:
            return
        for conn in list(self._audio_clients):
            if conn.closed:
                self._audio_clients.discard(conn)
                continue
            try:
                fut = asyncio.run_coroutine_threadsafe(conn.send_bytes(chunk), self.loop)
                fut.add_done_callback(lambda f, c=conn: self._audio_clients.discard(c) if f.exception() else None)
            except Exception:
                self._audio_clients.discard(conn)

    async def _require_perm(self, ws, token: str, perm: str) -> bool:
        """Check device permission and send failure event if denied."""
        if not auth_manager.check_permission(token, perm):
            await ws.send_json({
                "event": "permission_denied",
                "data": {"permission": perm, "message": f"Action '{perm}' is disabled for this device."},
            })
            return False
        return True

    def _maybe_record_battery_alert(self, stats: dict):
        bat = stats.get("battery")
        if not isinstance(bat, dict):
            return
        pct = bat.get("percent", 100)
        plugged = bat.get("power_plugged", True)
        if pct <= 20 and not plugged and self._last_battery_alert_state != "low":
            self._last_battery_alert_state = "low"
            alerts_manager.add_alert("battery", f"Battery is low ({pct}%)", "Connect charger soon", target_screen="pc-health")
        elif pct >= 99 and plugged and self._last_battery_alert_state != "full":
            self._last_battery_alert_state = "full"
            alerts_manager.add_alert("battery", f"Battery is full ({pct}%)", "Unplug charger if desired", target_screen="pc-health")
        elif 25 < pct < 95:
            self._last_battery_alert_state = None

    async def handle_websocket(self, request):
        """Real-time bidirectional WebSocket handler with clean event routing."""
        ws = web.WebSocketResponse(heartbeat=25.0, max_msg_size=16 * 1024 * 1024)
        await ws.prepare(request)
        self.active_ws_connections.add(ws)

        authenticated = False
        session_token = None
        client_name = "Phone"
        ws_session_id = str(id(ws))
        self._ws_peers[ws] = set()

        try:
            async for msg in ws:
                if msg.type != WSMsgType.TEXT:
                    continue
                try:
                    data = json.loads(msg.data)
                    event = data.get("event")
                    payload = data.get("data", {})

                    if event == "auth":
                        session_token = payload.get("session_token")
                        session_info = auth_manager.validate_session(session_token)
                        if session_info:
                            authenticated = True
                            self._authenticated_ws.add(ws)
                            client_name = session_info.get("client_name", "Phone")
                            audit_log.log("DEVICE_CONNECTED", f"Device '{client_name}' connected", client_name, request.remote)
                            await ws.send_json({
                                "event": "auth_success",
                                "data": {
                                    "device_name": config.DEVICE_NAME,
                                    "device_id": config.DEVICE_ID,
                                    "os": config.DEVICE_OS,
                                    "version": config.APP_VERSION,
                                    "permissions": session_info.get("permissions", {}),
                                },
                            })
                            await ws.send_json({"event": "sentry:status", "data": system.get_sentry_status()})
                            await ws.send_json({"event": "security:settings", "data": system.get_security_settings()})
                            await ws.send_json({"event": "system:update_info", "data": auto_updater.get_update_info()})
                            await ws.send_json({"event": "private_screen:state", "data": private_screen.get_status()})
                            await ws.send_json({"event": "volume:status", "data": audio_controller.get_volume_state()})
                            await ws.send_json({"event": "audio_stream:status", "data": audio_controller.get_stream_status()})
                            await ws.send_json({"event": "alerts:data", "data": alerts_manager.get_state()})
                            if self.on_device_connected:
                                self.on_device_connected(client_name)
                        else:
                            await ws.send_json({"event": "auth_error", "data": {"error": "Invalid session token"}})
                            await ws.close()
                            break
                        continue

                    if not authenticated:
                        await ws.send_json({"event": "auth_required", "data": {}})
                        continue

                    if not auth_manager.validate_session(session_token):
                        authenticated = False
                        self._authenticated_ws.discard(ws)
                        await ws.send_json({"event": "auth_error", "data": {"error": "Session revoked or expired"}})
                        await ws.close()
                        break

                    await self._dispatch_event(ws, event, payload, client_name, session_token, ws_session_id)

                except Exception as cmd_err:
                    print(f"[WS Command Error]: {cmd_err}")
        finally:
            self.active_ws_connections.discard(ws)
            self._authenticated_ws.discard(ws)
            self._audio_clients.discard(ws)
            if not self._audio_clients:
                audio_controller.stop_loopback_stream()
            keyboard.release_all_held_keys(ws_session_id)

            peers = self._ws_peers.pop(ws, set())
            for pc in list(peers):
                self._active_peer_connections.discard(pc)
                try:
                    asyncio.create_task(pc.close())
                except Exception:
                    pass

            active_auth_live = [c for c in self._authenticated_ws if not c.closed]
            if not active_auth_live:
                webcam.release()
            if authenticated:
                audit_log.log("DEVICE_DISCONNECTED", f"Device '{client_name}' disconnected", client_name)
            if self.on_device_disconnected and not active_auth_live:
                self.on_device_disconnected()
            if authenticated and not active_auth_live and system.is_walkaway_lock_enabled():
                print("[Security] Walk-Away Auto-Lock triggered: Device disconnected!", flush=True)
                alerts_manager.add_alert("security", "PC locked when you left", "Walk-Away Auto-Lock", target_screen="more")
                system.execute_power_action("lock", "WalkAway_AutoLock")

        return ws

    async def _dispatch_event(self, ws, event: str, payload: dict, client_name: str, session_token: str, ws_session_id: str = "default"):
        """Clean modular dispatcher: all commands mapped in compact blocks."""
        # 1. Mouse & Touchpad Gestures
        if event == "mouse:move":
            if await self._require_perm(ws, session_token, "mouse"):
                mouse.move(payload.get("dx", 0), payload.get("dy", 0), payload.get("sensitivity", 1.0))

        elif event == "mouse:click":
            if await self._require_perm(ws, session_token, "mouse"):
                mouse.click(payload.get("button", "left"), payload.get("double", False))

        elif event == "mouse:down":
            if await self._require_perm(ws, session_token, "mouse"):
                mouse.mouse_down(payload.get("button", "left"))

        elif event == "mouse:up":
            if await self._require_perm(ws, session_token, "mouse"):
                mouse.mouse_up(payload.get("button", "left"))

        elif event == "mouse:scroll":
            if await self._require_perm(ws, session_token, "mouse"):
                mouse.scroll(payload.get("dy", 0), payload.get("dx", 0))

        elif event == "mouse:zoom":
            if await self._require_perm(ws, session_token, "mouse"):
                mouse.zoom(payload.get("delta", 0))

        elif event == "touchpad:gesture":
            if await self._require_perm(ws, session_token, "keyboard"):
                shortcut = GESTURE_MAP.get(payload.get("gesture", ""))
                if shortcut:
                    keyboard.press_shortcut(shortcut)

        elif event == "mouse:click_rel":
            if await self._require_perm(ws, session_token, "mouse"):
                abs_x, abs_y = screen.map_relative_to_screen(payload.get("rel_x", 0), payload.get("rel_y", 0), payload.get("monitor_id"))
                mouse.set_position(abs_x, abs_y)
                mouse.click(payload.get("button", "left"))

        # 2. Keyboard, Hold Keys & Shortcuts
        elif event == "keyboard:type":
            if await self._require_perm(ws, session_token, "keyboard"):
                keyboard.type_text(payload.get("text", ""))

        elif event == "keyboard:key":
            if await self._require_perm(ws, session_token, "keyboard"):
                keyboard.press_key(payload.get("key", ""))

        elif event == "keyboard:key_down":
            if await self._require_perm(ws, session_token, "keyboard"):
                keyboard.key_down(payload.get("key", ""), ws_session_id)

        elif event == "keyboard:key_up":
            if await self._require_perm(ws, session_token, "keyboard"):
                keyboard.key_up(payload.get("key", ""), ws_session_id)

        elif event == "keyboard:shortcut":
            if await self._require_perm(ws, session_token, "keyboard"):
                keyboard.press_shortcut(payload.get("shortcut", ""))

        elif event == "media:command":
            if await self._require_perm(ws, session_token, "media"):
                keyboard.press_shortcut(payload.get("command", ""))

        # 3. Screen Mirroring & Monitors
        elif event == "monitors:list":
            await ws.send_json({"event": "monitors:list_data", "data": {"monitors": screen.get_monitors_list()}})

        elif event == "monitors:select":
            mon_id = payload.get("monitor_id", 1)
            screen.select_monitor(mon_id)
            audit_log.log("MONITOR_SWITCHED", f"Switched to Monitor {mon_id}", client_name)
            await ws.send_json({"event": "monitors:selected", "data": {"monitor_id": mon_id}})

        elif event == "screen:frame":
            if await self._require_perm(ws, session_token, "screen"):
                frame_b64 = screen.capture_frame_base64(
                    quality=payload.get("quality", config.SCREEN_JPEG_QUALITY),
                    max_width=payload.get("maxWidth", 1280),
                    monitor_id=payload.get("monitor_id"),
                )
                await ws.send_json({"event": "screen:frame_data", "data": {"frame": frame_b64}})

        elif event == "webrtc:offer":
            if await self._require_perm(ws, session_token, "screen"):
                try:
                    from aiortc import RTCPeerConnection, RTCSessionDescription
                    from screen_capture import ScreenStreamTrack, HAS_WEBRTC

                    if not HAS_WEBRTC:
                        await ws.send_json({"event": "webrtc:error", "data": {"error": "WebRTC not available on host"}})
                    else:
                        sdp = payload.get("sdp")
                        sdp_type = payload.get("type", "offer")
                        if sdp:
                            pc = RTCPeerConnection()
                            self._active_peer_connections.add(pc)
                            self._ws_peers.setdefault(ws, set()).add(pc)
                            fps = min(60, max(15, int(payload.get("fps", 60))))
                            max_w = min(1920, max(640, int(payload.get("maxWidth", 1280))))
                            track = ScreenStreamTrack(fps=fps, max_width=max_w)
                            pc.addTrack(track)

                            @pc.on("connectionstatechange")
                            async def on_state_change():
                                if pc.connectionState in ["failed", "closed"]:
                                    self._active_peer_connections.discard(pc)
                                    self._ws_peers.get(ws, set()).discard(pc)
                                    try:
                                        await pc.close()
                                    except Exception:
                                        pass

                            await pc.setRemoteDescription(RTCSessionDescription(sdp=sdp, type=sdp_type))
                            answer = await pc.createAnswer()
                            await pc.setLocalDescription(answer)

                            await ws.send_json({
                                "event": "webrtc:answer",
                                "data": {
                                    "sdp": pc.localDescription.sdp,
                                    "type": pc.localDescription.type,
                                    "fps": fps,
                                },
                            })
                except Exception as rtc_err:
                    print(f"[WebRTC Offer Error]: {rtc_err}")
                    await ws.send_json({"event": "webrtc:error", "data": {"error": str(rtc_err)}})

        elif event == "webrtc:stop":
            for pc in list(self._ws_peers.get(ws, set())):
                self._active_peer_connections.discard(pc)
                try:
                    asyncio.create_task(pc.close())
                except Exception:
                    pass
            self._ws_peers[ws] = set()

        # 4. Webcam & Recent Photos
        elif event == "webcam:list":
            if await self._require_perm(ws, session_token, "webcam"):
                await ws.send_json({"event": "webcam:list_data", "data": {"cameras": webcam.get_available_cameras()}})

        elif event == "webcam:frame":
            if await self._require_perm(ws, session_token, "webcam"):
                frame_b64 = webcam.capture_frame_base64(
                    cam_id=payload.get("camera_id", 0),
                    quality=payload.get("quality", config.WEBCAM_JPEG_QUALITY),
                )
                await ws.send_json({"event": "webcam:frame_data", "data": {"frame": frame_b64}})

        elif event == "webcam:snapshot":
            if await self._require_perm(ws, session_token, "webcam"):
                photo_b64 = webcam.capture_snapshot_base64(cam_id=payload.get("camera_id", 0), quality=70)
                system.record_camera_photo(photo_b64, "Manual snapshot")
                await ws.send_json({"event": "webcam:recent_photos", "data": {"photos": system.get_recent_photos()}})

        elif event == "webcam:recent_photos":
            await ws.send_json({"event": "webcam:recent_photos", "data": {"photos": system.get_recent_photos()}})

        elif event == "webcam:stop":
            webcam.release()

        # 5. Taskbar App Windows Live Monitor & Controls
        elif event == "windows:list":
            await ws.send_json({"event": "windows:list_data", "data": {"windows": window_monitor.get_open_windows()}})

        elif event == "windows:thumbnails":
            await ws.send_json({"event": "windows:thumbnails_data", "data": {"windows": window_monitor.get_windows_with_thumbnails()}})

        elif event == "windows:frame":
            hwnd = payload.get("hwnd")
            frame_b64 = window_monitor.capture_window_base64(int(hwnd), quality=payload.get("quality", 65), max_width=payload.get("maxWidth", 960)) if hwnd else ""
            await ws.send_json({"event": "windows:frame_data", "data": {"hwnd": hwnd, "frame": frame_b64}})

        elif event == "windows:action":
            hwnd, act = payload.get("hwnd"), payload.get("action", "focus")
            fn = getattr(window_monitor, f"{act}_window", None)
            success = fn(int(hwnd), client_name) if fn and hwnd else False
            await ws.send_json({"event": "windows:action_result", "data": {"hwnd": hwnd, "action": act, "success": success}})

        # 6. Allowlisted App Launcher & Find My PC
        elif event == "app:list":
            await ws.send_json({"event": "app:list_data", "data": {"apps": system.get_allowlisted_apps_list()}})

        elif event == "app:launch":
            if await self._require_perm(ws, session_token, "app_launcher"):
                res = system.launch_allowlisted_app(payload.get("app_key", ""), client_name)
                await ws.send_json({"event": "app:launch_result", "data": res})

        elif event == "find_pc:start":
            await ws.send_json({"event": "find_pc:status", "data": system.start_find_pc(client_name)})

        elif event == "find_pc:stop":
            await ws.send_json({"event": "find_pc:status", "data": system.stop_find_pc(client_name)})

        # 7. Clipboard Sync & History
        elif event == "clipboard:get":
            if await self._require_perm(ws, session_token, "clipboard"):
                await ws.send_json({"event": "clipboard:data", "data": {"text": clip.get_text(), "history": clip.get_history()}})

        elif event == "clipboard:set":
            if await self._require_perm(ws, session_token, "clipboard"):
                clip.set_text(payload.get("text", ""), client_name)
                await ws.send_json({"event": "clipboard:updated", "data": {"success": True}})

        elif event == "clipboard:clear":
            if await self._require_perm(ws, session_token, "clipboard"):
                clip.clear_clipboard()
                audit_log.log("CLIPBOARD_CLEARED", "PC clipboard cleared", client_name)
                await ws.send_json({"event": "clipboard:cleared", "data": {"success": True}})

        # 8. System Diagnostics, Power, Brightness & Volume
        elif event == "system:stats":
            stats = system.get_system_stats()
            stats["volume"] = audio_controller.get_volume_state()
            stats["private_screen"] = private_screen.get_status()
            self._maybe_record_battery_alert(stats)
            await ws.send_json({"event": "system:stats_data", "data": stats})

        elif event == "system:action":
            act = payload.get("action", "")
            perm = POWER_PERMS.get(act, "power_lock")
            if await self._require_perm(ws, session_token, perm):
                res = system.execute_power_action(act, client_name)
                await ws.send_json({"event": "system:action_result", "data": res})

        elif event == "system:panic":
            await ws.send_json({"event": "system:panic_result", "data": system.trigger_panic_mode(client_name)})

        elif event == "brightness:set":
            level = payload.get("level", 100)
            await ws.send_json({"event": "brightness:changed", "data": {"level": level, "success": system.set_brightness(level)}})

        elif event == "volume:get":
            await ws.send_json({"event": "volume:status", "data": audio_controller.get_volume_state()})

        elif event == "volume:set":
            if await self._require_perm(ws, session_token, "media"):
                res = audio_controller.set_master_volume(payload.get("level", 60))
                await ws.send_json({"event": "volume:status", "data": res})

        elif event == "volume:mute":
            if await self._require_perm(ws, session_token, "media"):
                res = audio_controller.set_master_mute(payload.get("muted", True))
                await ws.send_json({"event": "volume:status", "data": res})

        # 9. Remote File Manager
        elif event == "files:list":
            if await self._require_perm(ws, session_token, "files"):
                await ws.send_json({"event": "files:list_data", "data": files.list_directory(payload.get("path"))})

        # 10. Device Permissions & Pairing
        elif event == "devices:list":
            await ws.send_json({"event": "devices:list_data", "data": {"devices": auth_manager.get_paired_devices()}})

        elif event == "devices:update_perms":
            tgt, perms = payload.get("device_id"), payload.get("permissions", {})
            success = auth_manager.update_device_permissions(tgt, perms) if tgt and perms else False
            await ws.send_json({"event": "devices:perms_updated", "data": {"success": success}})

        elif event == "devices:revoke":
            tgt = payload.get("device_id")
            success = auth_manager.revoke_device(tgt) if tgt else False
            await ws.send_json({"event": "devices:revoked", "data": {"success": success, "device_id": tgt}})

        elif event == "devices:revoke_all":
            await ws.send_json({"event": "devices:all_revoked", "data": {"count": auth_manager.revoke_all_sessions()}})

        # 11. Security Audit Logs & Settings
        elif event == "security:logs":
            await ws.send_json({"event": "security:logs_data", "data": {"logs": audit_log.get_logs()}})

        elif event == "security:get_settings":
            await ws.send_json({"event": "security:settings", "data": system.get_security_settings()})

        # 12. Multi-Step Routines & Legacy Custom Remotes Compatibility
        elif event == "routines:list":
            await ws.send_json({"event": "routines:data", "data": {"routines": routine_manager.list_routines()}})

        elif event == "routines:save":
            try:
                saved = routine_manager.save_routine(payload)
                self.broadcast_event("routines:data", {"routines": routine_manager.list_routines()})
                await ws.send_json({"event": "routines:saved", "data": {"success": True, "routine": saved}})
            except Exception as err:
                await ws.send_json({"event": "routines:saved", "data": {"success": False, "error": str(err)}})

        elif event == "routines:delete":
            ok = routine_manager.delete_routine(payload.get("id", ""))
            self.broadcast_event("routines:data", {"routines": routine_manager.list_routines()})
            await ws.send_json({"event": "routines:deleted", "data": {"success": ok}})

        elif event == "routines:run":
            res = await asyncio.to_thread(
                routine_manager.run_routine,
                payload.get("id", ""),
                client_name,
                {
                    "launch_app": system.launch_allowlisted_app,
                    "shortcut": keyboard.press_shortcut,
                    "key": keyboard.press_key,
                    "brightness": system.set_brightness,
                    "volume": audio_controller.set_master_volume,
                    "power_action": system.execute_power_action,
                },
                lambda perm: auth_manager.check_permission(session_token, perm),
            )
            if res.get("permission_denied"):
                await ws.send_json({
                    "event": "permission_denied",
                    "data": {"permission": res["permission_denied"], "message": res.get("message", "Permission denied")},
                })
            await ws.send_json({"event": "routines:run_result", "data": res})

        elif event == "custom_remotes:get":
            remotes = []
            if config.CUSTOM_REMOTES_FILE.exists():
                try:
                    remotes = json.loads(config.CUSTOM_REMOTES_FILE.read_text(encoding="utf-8"))
                except Exception:
                    pass
            await ws.send_json({"event": "custom_remotes:data", "data": {"remotes": remotes}})

        elif event == "custom_remotes:save":
            remotes = payload.get("remotes", [])
            try:
                config.CUSTOM_REMOTES_FILE.write_text(json.dumps(remotes, indent=2), encoding="utf-8")
                audit_log.log("CUSTOM_REMOTES_SAVED", f"Saved {len(remotes)} custom remote(s)", client_name)
                await ws.send_json({"event": "custom_remotes:saved", "data": {"success": True}})
            except Exception as e:
                await ws.send_json({"event": "custom_remotes:saved", "data": {"success": False, "error": str(e)}})

        # 13. Proximity Auto-Lock & Ping
        elif event == "ping:proximity":
            self._last_client_ping = time.time()
            self._client_had_ping = True
            await ws.send_json({"event": "pong:proximity", "data": {"time": time.time()}})

        elif event == "settings:walkaway_lock":
            enabled = payload.get("enabled", False)
            self._last_client_ping = time.time()
            self._client_had_ping = enabled
            res = system.set_walkaway_lock(enabled, client_name)
            self.broadcast_event("settings:walkaway_status", res)

        # 14. Guard Mode & Sentry Anti-Theft
        elif event == "guard:toggle":
            enabled = payload.get("enabled", False)
            if enabled:
                def _on_guard(data):
                    alerts_manager.add_alert(
                        "camera",
                        "Movement detected on PC",
                        data.get("reason", "Captured snapshot"),
                        target_screen="camera",
                    )
                    self.broadcast_event("guard:intruder_alert", data)
                    self.broadcast_event("webcam:recent_photos", {"photos": system.get_recent_photos()})
                res = system.start_guard_mode(_on_guard, client_name)
            else:
                res = system.stop_guard_mode(client_name)
            self.broadcast_event("guard:status", res)

        elif event == "sentry:arm":
            def _on_sentry(data):
                alerts_manager.add_alert(
                    "guard",
                    f"Guard: {data.get('reason', 'Tripwire triggered')}",
                    data.get("time", ""),
                    target_screen="guard",
                )
                self.broadcast_event("sentry:triggered", data)
                self.broadcast_event("webcam:recent_photos", {"photos": system.get_recent_photos()})

            res = system.arm_sentry(
                _on_sentry,
                client_name,
                grace_seconds=payload.get("grace_seconds", 10),
                options=payload.get("options"),
            )
            self.broadcast_event("sentry:status", system.get_sentry_status())

        elif event == "sentry:disarm":
            system.disarm_sentry(client_name)
            self.broadcast_event("sentry:status", system.get_sentry_status())

        elif event == "sentry:get_status":
            await ws.send_json({"event": "sentry:status", "data": system.get_sentry_status()})

        # 15. Software Updates (Non-blocking + Live Progress)
        elif event == "update:check":
            info = await asyncio.to_thread(auto_updater.check_for_updates)
            await ws.send_json({"event": "system:update_info", "data": info})
            if info.get("has_update"):
                alerts_manager.add_alert(
                    "update",
                    f"Update {info.get('latest_version')} available",
                    info.get("release_name", "Tap to update EasyConnect"),
                    target_screen="software-update",
                )

        elif event == "update:apply":
            res = auto_updater.apply_update(payload.get("download_url"))
            await ws.send_json({"event": "system:update_result", "data": res})

        # 16. Media Server Library & Remote PC Play
        elif event == "media_server:library":
            data = media_server.scan_library(
                category=payload.get("category", "all"),
                target_path=payload.get("path"),
            )
            await ws.send_json({"event": "media_server:library_data", "data": data})

        elif event == "media_server:play_pc":
            res = media_server.play_on_pc(payload.get("path", ""), client_name)
            await ws.send_json({"event": "media_server:play_pc_result", "data": res})

        # 17. Live PC Audio Loopback Streaming (16 · PC sound)
        elif event == "audio_stream:start":
            if await self._require_perm(ws, session_token, "media"):
                self._audio_clients.add(ws)
                res = audio_controller.start_loopback_stream(
                    self._broadcast_audio_chunk,
                    on_status_change=lambda st: self.broadcast_event("audio_stream:status", st),
                )
                if not res.get("active"):
                    self._audio_clients.discard(ws)
                await ws.send_json({"event": "audio_stream:status", "data": res})

        elif event == "audio_stream:stop":
            self._audio_clients.discard(ws)
            if not self._audio_clients:
                res = audio_controller.stop_loopback_stream()
            else:
                res = audio_controller.get_stream_status()
            await ws.send_json({"event": "audio_stream:status", "data": res})

        elif event == "audio_stream:mute_pc":
            if await self._require_perm(ws, session_token, "media"):
                res = audio_controller.set_master_mute(payload.get("muted", True))
                await ws.send_json({"event": "audio_stream:mute_result", "data": res})
                await ws.send_json({"event": "volume:status", "data": res})

        # 18. Private Screen (18 · Private screen)
        elif event == "private_screen:enable":
            if await self._require_perm(ws, session_token, "screen"):
                res = private_screen.enable(client_name)
                self.broadcast_event("private_screen:state", res)

        elif event == "private_screen:disable":
            res = private_screen.disable(client_name)
            self.broadcast_event("private_screen:state", res)

        elif event == "private_screen:status":
            await ws.send_json({"event": "private_screen:state", "data": private_screen.get_status()})

        # 19. Alerts Center (19 · Alerts)
        elif event == "alerts:list":
            await ws.send_json({"event": "alerts:data", "data": alerts_manager.get_state()})

        elif event == "alerts:clear":
            alerts_manager.clear_alerts()
            self.broadcast_event("alerts:data", alerts_manager.get_state())

        elif event == "alerts:toggle":
            alerts_manager.set_enabled(payload.get("enabled", True))
            self.broadcast_event("alerts:data", alerts_manager.get_state())

    async def _walkaway_watchdog(self):
        """Active proximity watcher: Locks PC if client heartbeat stops for > 8 seconds."""
        while True:
            await asyncio.sleep(2.0)
            try:
                if system.is_walkaway_lock_enabled():
                    active_live = [c for c in self.active_ws_connections if not c.closed]
                    if self._client_had_ping and (time.time() - self._last_client_ping > 8.0) and active_live:
                        print("[Security] Walk-Away Watchdog: Phone out of Wi-Fi range. Locking PC!", flush=True)
                        self._client_had_ping = False
                        alerts_manager.add_alert("security", "PC locked when you left", "Wi-Fi out of range", target_screen="more")
                        system.execute_power_action("lock", "WalkAway_Watchdog")
            except Exception:
                pass

    async def start(self, host: str = config.HOST, port: int = config.PORT):
        """Start aiohttp web server."""
        self.loop = asyncio.get_running_loop()
        auto_updater.set_progress_callback(lambda info: self.broadcast_event("system:update_progress", info))
        alerts_manager.set_listener(lambda alert: self.broadcast_event("alerts:new", alert))
        private_screen.set_exit_callback(lambda st: self.broadcast_event("private_screen:state", st))
        auto_updater.start_background_check()
        system.set_sentry_status_listener(lambda: self.broadcast_event("sentry:status", system.get_sentry_status()))
        self._watchdog_task = asyncio.create_task(self._walkaway_watchdog())
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, host, port)
        await self.site.start()
        print(f"[*] EasyConnect v3.0 Server running on http://{host}:{port}")

    async def stop(self):
        """Stop server gracefully."""
        audio_controller.stop_loopback_stream()
        private_screen.disable("ServerStop")
        keyboard.release_all_held_keys()
        webcam.release()
        for pc in list(self._active_peer_connections):
            try:
                await pc.close()
            except Exception:
                pass
        self._active_peer_connections.clear()
        if self.runner:
            await self.runner.cleanup()
