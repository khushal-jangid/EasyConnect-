"""
EasyConnect v3.0 - Windows CoreAudio Master Volume & WASAPI Loopback Audio Streamer
"""
import sys
import time
import array
import ctypes
import threading
from ctypes import wintypes
from typing import Any, Callable, Dict, Optional


def _downmix_pcm_int16(raw_bytes: bytes, in_channels: int, out_channels: int = 2) -> bytes:
    """Downmix >2 channel 16-bit PCM frames cleanly to stereo (or mono) using array slicing."""
    if not raw_bytes or in_channels <= out_channels or in_channels <= 0:
        return raw_bytes
    samples = array.array("h")
    samples.frombytes(raw_bytes)
    frame_count = len(samples) // in_channels
    if frame_count <= 0:
        return b""
    out = array.array("h")
    if out_channels == 2:
        for i in range(0, frame_count * in_channels, in_channels):
            # Average even/odd spatial channels into Left/Right safely within int16 bounds
            left_vals = samples[i:i + in_channels:2]
            right_vals = samples[i + 1:i + in_channels:2]
            l_avg = int(sum(left_vals) / max(1, len(left_vals)))
            r_avg = int(sum(right_vals) / max(1, len(right_vals))) if right_vals else l_avg
            out.append(max(-32768, min(32767, l_avg)))
            out.append(max(-32768, min(32767, r_avg)))
    else:
        for i in range(0, frame_count * in_channels, in_channels):
            mono = int(sum(samples[i:i + in_channels]) / in_channels)
            out.append(max(-32768, min(32767, mono)))
    return out.tobytes()

# Windows CoreAudio COM constants & GUIDs
CLSCTX_ALL = 0x17
E_RENDER = 0
E_CONSOLE = 0
COINIT_MULTITHREADED = 0x0
RPC_E_CHANGED_MODE = 0x80010106


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_string(cls, guid_str: str) -> "_GUID":
        import uuid
        u = uuid.UUID(guid_str)
        d4 = (ctypes.c_ubyte * 8)(*u.bytes[8:])
        return cls(u.time_low, u.time_mid, u.time_hi_version, d4)


CLSID_MMDeviceEnumerator = _GUID.from_string("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
IID_IMMDeviceEnumerator = _GUID.from_string("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
IID_IAudioEndpointVolume = _GUID.from_string("{5CDF2C82-841E-4546-9722-0CF74078229A}")


def _com_method(obj_ptr: ctypes.c_void_p, index: int, restype, *argtypes):
    vtable = ctypes.cast(obj_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    fn_type = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
    return fn_type(vtable[index])


class AudioController:
    """Manages Windows master volume/mute via CoreAudio COM and live WASAPI loopback capture."""

    def __init__(self):
        self._lock = threading.Lock()
        self._cached_level = 60
        self._cached_muted = False
        self._streaming = False
        self._stop_event = threading.Event()
        self._stream_thread: Optional[threading.Thread] = None
        self._stream_meta: Dict[str, Any] = {
            "active": False,
            "supported": True,
            "sample_rate": 48000,
            "channels": 2,
            "sample_width": 2,
            "device_name": "",
            "error": "",
        }

    def _with_endpoint_volume(self, fn: Callable[[ctypes.c_void_p], Any]) -> Any:
        """Acquire IAudioEndpointVolume on default render device and invoke callback."""
        if sys.platform != "win32":
            return None

        ole32 = ctypes.windll.ole32
        ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
        ole32.CoInitializeEx.restype = ctypes.c_long
        ole32.CoCreateInstance.argtypes = [
            ctypes.POINTER(_GUID), ctypes.c_void_p, wintypes.DWORD,
            ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p),
        ]
        ole32.CoCreateInstance.restype = ctypes.c_long

        hr_init = ole32.CoInitializeEx(None, COINIT_MULTITHREADED)
        need_uninit = hr_init in (0, 1)
        if hr_init not in (0, 1) and (hr_init & 0xFFFFFFFF) != RPC_E_CHANGED_MODE:
            return None

        enum_ptr = ctypes.c_void_p()
        dev_ptr = ctypes.c_void_p()
        vol_ptr = ctypes.c_void_p()
        try:
            hr = ole32.CoCreateInstance(
                ctypes.byref(CLSID_MMDeviceEnumerator), None, CLSCTX_ALL,
                ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(enum_ptr)
            )
            if hr != 0 or not enum_ptr.value:
                return None

            get_default = _com_method(
                enum_ptr, 4, ctypes.c_long,
                wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p)
            )
            if get_default(enum_ptr, E_RENDER, E_CONSOLE, ctypes.byref(dev_ptr)) != 0 or not dev_ptr.value:
                return None

            activate = _com_method(
                dev_ptr, 3, ctypes.c_long,
                ctypes.POINTER(_GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)
            )
            if activate(dev_ptr, ctypes.byref(IID_IAudioEndpointVolume), CLSCTX_ALL, None, ctypes.byref(vol_ptr)) != 0 or not vol_ptr.value:
                return None

            return fn(vol_ptr)
        except Exception:
            return None
        finally:
            for ptr in (vol_ptr, dev_ptr, enum_ptr):
                if ptr.value:
                    try:
                        _com_method(ptr, 2, wintypes.ULONG)(ptr)
                    except Exception:
                        pass
            if need_uninit:
                try:
                    ole32.CoUninitialize()
                except Exception:
                    pass

    def _get_endpoint_volume_scalar(self) -> Optional[float]:
        def _read(vol_ptr):
            val = ctypes.c_float()
            fn = _com_method(vol_ptr, 9, ctypes.c_long, ctypes.POINTER(ctypes.c_float))
            if fn(vol_ptr, ctypes.byref(val)) == 0:
                return float(val.value)
            return None
        return self._with_endpoint_volume(_read)

    def _set_endpoint_volume_scalar(self, scalar: float) -> bool:
        def _write(vol_ptr):
            fn = _com_method(vol_ptr, 7, ctypes.c_long, ctypes.c_float, ctypes.c_void_p)
            return fn(vol_ptr, ctypes.c_float(scalar), None) == 0
        return bool(self._with_endpoint_volume(_write))

    def _get_endpoint_mute(self) -> Optional[bool]:
        def _read(vol_ptr):
            muted = wintypes.BOOL()
            fn = _com_method(vol_ptr, 15, ctypes.c_long, ctypes.POINTER(wintypes.BOOL))
            if fn(vol_ptr, ctypes.byref(muted)) == 0:
                return bool(muted.value)
            return None
        return self._with_endpoint_volume(_read)

    def _set_endpoint_mute(self, muted: bool) -> bool:
        def _write(vol_ptr):
            fn = _com_method(vol_ptr, 14, ctypes.c_long, wintypes.BOOL, ctypes.c_void_p)
            return fn(vol_ptr, wintypes.BOOL(1 if muted else 0), None) == 0
        return bool(self._with_endpoint_volume(_write))

    def get_volume_state(self) -> Dict[str, Any]:
        """Read current Windows master volume (0-100) and mute state."""
        scalar = self._get_endpoint_volume_scalar()
        muted = self._get_endpoint_mute()
        if scalar is not None:
            self._cached_level = max(0, min(100, int(round(scalar * 100))))
        if muted is not None:
            self._cached_muted = muted
        return {
            "level": self._cached_level,
            "muted": self._cached_muted,
            "supported": scalar is not None,
        }

    def set_master_volume(self, level: int) -> Dict[str, Any]:
        """Set Windows master volume percentage (0-100)."""
        clamped = max(0, min(100, int(level)))
        ok = self._set_endpoint_volume_scalar(clamped / 100.0)
        if ok:
            self._cached_level = clamped
        return {
            "success": ok,
            "level": self._cached_level if ok else clamped,
            "muted": self._cached_muted,
        }

    def set_master_mute(self, muted: bool) -> Dict[str, Any]:
        """Mute or unmute the Windows default render endpoint."""
        target = bool(muted)
        ok = self._set_endpoint_mute(target)
        if ok:
            self._cached_muted = target
        res: Dict[str, Any] = {
            "success": ok,
            "muted": self._cached_muted if ok else target,
            "level": self._cached_level,
        }
        if ok and target and self._streaming:
            res["mute_note"] = (
                "Muting Windows speakers can silence WASAPI loopback on hardware outputs "
                "unless a virtual audio device is active."
            )
        return res

    def _probe_wasapi_loopback(self) -> Optional[Dict[str, Any]]:
        """Discover the default WASAPI loopback input device via pyaudiowpatch."""
        if sys.platform != "win32":
            return None
        try:
            import pyaudiowpatch as pyaudio
        except ImportError:
            return None

        p = None
        try:
            p = pyaudio.PyAudio()
            wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
            default_speakers = p.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
            if default_speakers.get("isLoopbackDevice"):
                return default_speakers
            for loopback in p.get_loopback_device_info_generator():
                if default_speakers["name"] in loopback["name"]:
                    return loopback
            return None
        except Exception:
            return None
        finally:
            if p is not None:
                try:
                    p.terminate()
                except Exception:
                    pass

    def start_loopback_stream(
        self,
        on_chunk: Callable[[bytes], None],
        on_status_change: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Dict[str, Any]:
        """Start streaming live Windows PC loopback PCM audio chunks."""
        with self._lock:
            if self._streaming:
                return dict(self._stream_meta)

            device = self._probe_wasapi_loopback()
            if not device:
                self._stream_meta = {
                    "active": False,
                    "supported": False,
                    "sample_rate": 48000,
                    "channels": 2,
                    "sample_width": 2,
                    "device_name": "",
                    "error": "WASAPI loopback device unavailable (install pyaudiowpatch on Windows).",
                }
                return dict(self._stream_meta)

            sample_rate = int(device.get("defaultSampleRate", 48000))
            in_channels = max(1, int(device.get("maxInputChannels", 2)))
            out_channels = min(2, in_channels)
            self._stop_event.clear()
            self._streaming = True
            self._stream_meta = {
                "active": True,
                "supported": True,
                "sample_rate": sample_rate,
                "channels": out_channels,
                "sample_width": 2,
                "device_name": device.get("name", "PC Audio"),
                "error": "",
            }

            def _capture_loop():
                import pyaudiowpatch as pyaudio
                p = None
                stream = None
                read_errors = 0
                try:
                    p = pyaudio.PyAudio()
                    frames_per_buffer = max(512, int(sample_rate * 0.04))
                    stream = p.open(
                        format=pyaudio.paInt16,
                        channels=in_channels,
                        rate=sample_rate,
                        frames_per_buffer=frames_per_buffer,
                        input=True,
                        input_device_index=device["index"],
                    )
                    while not self._stop_event.is_set():
                        with self._lock:
                            if not self._streaming:
                                break
                        try:
                            data = stream.read(frames_per_buffer, exception_on_overflow=False)
                            read_errors = 0
                            if data:
                                if in_channels > out_channels:
                                    data = _downmix_pcm_int16(data, in_channels, out_channels)
                                on_chunk(data)
                        except Exception as read_err:
                            read_errors += 1
                            if read_errors >= 10:
                                with self._lock:
                                    self._stream_meta["error"] = f"Audio device interrupted: {read_err}"
                                break
                            time.sleep(0.02)
                except Exception as err:
                    with self._lock:
                        self._stream_meta["error"] = str(err)
                finally:
                    with self._lock:
                        self._streaming = False
                        self._stream_meta["active"] = False
                        snapshot = dict(self._stream_meta)
                    if stream is not None:
                        try:
                            stream.stop_stream()
                            stream.close()
                        except Exception:
                            pass
                    if p is not None:
                        try:
                            p.terminate()
                        except Exception:
                            pass
                    if on_status_change and not self._stop_event.is_set():
                        try:
                            on_status_change(snapshot)
                        except Exception:
                            pass

            self._stream_thread = threading.Thread(target=_capture_loop, daemon=True)
            self._stream_thread.start()
            return dict(self._stream_meta)

    def stop_loopback_stream(self) -> Dict[str, Any]:
        """Stop active WASAPI loopback audio streaming."""
        with self._lock:
            self._streaming = False
            self._stop_event.set()
            self._stream_meta["active"] = False
            return dict(self._stream_meta)

    def get_stream_status(self) -> Dict[str, Any]:
        """Return current audio stream state and master volume status."""
        with self._lock:
            meta = dict(self._stream_meta)
        meta["volume"] = self.get_volume_state()
        return meta


audio_controller = AudioController()
