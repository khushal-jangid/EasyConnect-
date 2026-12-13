# ⚡ EasyConnect v3.0.0 — Local Wi-Fi PC Remote Control

[![GitHub Release](https://img.shields.io/github/v/release/khushal-jangid/EasyConnect-?color=1d61f2&style=flat-square)](https://github.com/khushal-jangid/EasyConnect-/releases)
[![Build & Release](https://img.shields.io/github/actions/workflow/status/khushal-jangid/EasyConnect-/release.yml?branch=master&label=Windows%20EXE%20CI&style=flat-square)](https://github.com/khushal-jangid/EasyConnect-/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0284c7.svg?style=flat-square)](https://github.com/khushal-jangid/EasyConnect-)
[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-5F7FFF?style=flat-square&logo=buy-me-a-coffee&logoColor=white)](https://www.buymeacoffee.com/khushaljangid)

> **EasyConnect** turns any smartphone browser on your local Wi-Fi into a clean, zero-install PC remote control hub. Control your mouse, keyboard, media & app remotes, live 60 FPS desktop screen, private black-screen mode, live PC audio streaming, anti-theft guard, files, and multi-step routines with **zero cloud dependencies**.

---

## 📱 Mobile UI Preview

| Connect (6-Digit PIN & QR) | Home Dashboard | Live Screen Mirror | Media & Brightness | Guard Mode |
| :---: | :---: | :---: | :---: | :---: |
| <img src="assets/ui-01-connect.png" width="180" alt="Connect Screen" /> | <img src="assets/ui-02-home.png" width="180" alt="Home Screen" /> | <img src="assets/ui-03-screen.png" width="180" alt="Live Screen Mirror" /> | <img src="assets/ui-04-media.png" width="180" alt="Media & Brightness Control" /> | <img src="assets/ui-05-guard.png" width="180" alt="Guard Mode" /> |

---

## 🚀 Key Features (v3.0.0)

- 📱 **Clean Light-Mode Mobile SPA:** Zero-install browser interface with 6-digit PIN boxes, QR pairing (including HTTP photo QR fallback), and `< Back` screen navigation.
- 🖱️ **Precision Touchpad & Gamepad:** Multi-touch trackpad (2-finger scroll, pinch zoom, 3-finger gestures) plus hold-capable WASD `Gamepad`.
- 📺 **Live Screen, Open Apps & Private Screen:** 60 FPS WebRTC / JPEG screen mirror with touch-to-click, taskbar app switcher, and capture-excluded **Private Screen** (keeps your physical PC monitor black while you view and control everything on your phone).
- 🎧 **Live PC Sound Streaming:** Stream Windows WASAPI loopback audio directly to your phone earphones with gain control and speaker mute.
- 🎵 **Media, Exact Volume & App Remotes:** Windows CoreAudio volume slider, screen brightness presets, Slides presenter, and dedicated YouTube / Netflix / Spotify / VLC remotes.
- 🛡️ **Configurable Guard Mode & Camera History:** Independent toggles for charger unplug, laptop movement, police siren, and stealth photo capture with rolling snapshot gallery.
- ⚡ **Multi-Step Routines & Alerts Feed:** Run one-tap workflows (`Study mode`, `Presentation`, `Movie mode`, `Lock everything`) or build custom routines; view real-time battery, file, guard, and update alerts.
- 🔄 **In-App Live Software Updater & CI Releases:** Dedicated `More → Settings → Software update` page with live download progress (`%` / MB) backed by automated GitHub Actions `EasyConnect.exe` builds.
- 🎬 **PC Media Server & Quick Tools:** Browse and stream PC videos, music, and photos directly to your phone or launch on PC, plus universal Clipboard Sync & File Transfer.

---

## ⚡ Quick Start (Standalone Executable)

1. Download **`EasyConnect.exe`** from [Releases](https://github.com/khushal-jangid/EasyConnect-/releases/latest).
2. Double-click **`EasyConnect.exe`** to start the local Wi-Fi PC agent.
3. Scan the QR code with your phone camera or open the printed URL and enter the **6-digit code**.

---

## 🛠️ Running from Source

```bash
# Clone the repository
git clone https://github.com/khushal-jangid/EasyConnect-.git
cd EasyConnect-

# Install dependencies
pip install -r requirements.txt

# Run Agent
python agent.py
```

### Automated Builds & Tests

```bash
python -m pytest tests/ -v
python build_exe.py
```

Pushing a tag (`v*`) triggers [`.github/workflows/release.yml`](.github/workflows/release.yml) on `windows-latest` to run tests, build `EasyConnect.exe`, and attach it to the GitHub Release automatically.

---

## ☕ Support the Project

If you enjoy using **EasyConnect**, buying me a coffee helps keep development going!

<div align="center">

<a href="https://www.buymeacoffee.com/khushaljangid"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=khushaljangid&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a coffee" /></a>

<a href="https://www.buymeacoffee.com/khushaljangid"><img src="assets/bmc-qr.png" width="200" alt="Buy Me A Coffee QR code" /></a>

*Scan the QR code or click the button above.*

</div>

---

## 📄 License
Distributed under the MIT License. Created by [Khushal Jangid](https://github.com/khushal-jangid).
