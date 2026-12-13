/* EasyConnect v3.0 - Screens: Connect (01), Home (02), Mouse (03), Keyboard (04), Media (05), Slides (07), Gamepad (08) */
(function () {
  const { state, vibrate, showToast, sendWS, navigateTo, pairWithToken, onMessage } = window.EC;

  function setupConnectScreen() {
    const digits = Array.from(document.querySelectorAll(".pin-digit"));
    const btnConnect = document.getElementById("btn-connect-submit");
    const feedback = document.getElementById("pair-feedback");
    const btnScanQr = document.getElementById("btn-scan-qr");
    const qrFileInput = document.getElementById("qr-photo-input");

    function setFeedback(kind, msg) {
      if (!feedback) return;
      feedback.textContent = msg || "";
      feedback.className = "pair-feedback" + (kind === "error" ? " error" : "");
      if (btnConnect) {
        btnConnect.disabled = kind === "loading";
        btnConnect.textContent = kind === "loading" ? "Connecting..." : "Connect";
      }
    }

    function readCode() {
      return digits.map((d) => (d.value || "").replace(/\D/g, "")).join("");
    }

    digits.forEach((box, idx) => {
      box.addEventListener("input", (e) => {
        const clean = e.target.value.replace(/\D/g, "");
        if (clean.length > 1) {
          clean.slice(0, 6).split("").forEach((ch, j) => {
            if (digits[j]) digits[j].value = ch;
          });
          const nextIdx = Math.min(5, clean.length - 1);
          digits[nextIdx]?.focus();
          if (readCode().length === 6) submitCode();
          return;
        }
        e.target.value = clean;
        if (clean && idx < 5) digits[idx + 1]?.focus();
        if (readCode().length === 6) submitCode();
      });

      box.addEventListener("keydown", (e) => {
        if (e.key === "Backspace" && !box.value && idx > 0) {
          digits[idx - 1].value = "";
          digits[idx - 1].focus();
        } else if (e.key === "Enter") {
          submitCode();
        }
      });

      box.addEventListener("paste", (e) => {
        const text = (e.clipboardData?.getData("text") || "").replace(/\D/g, "");
        if (!text) return;
        e.preventDefault();
        text.slice(0, 6).split("").forEach((ch, j) => {
          if (digits[j]) digits[j].value = ch;
        });
        digits[Math.min(5, text.length - 1)]?.focus();
        if (readCode().length === 6) submitCode();
      });
    });

    function submitCode() {
      const code = readCode();
      if (code.length < 6) {
        setFeedback("error", "Enter all 6 digits shown on your PC.");
        return;
      }
      vibrate(15);
      pairWithToken(code, setFeedback);
    }

    btnConnect?.addEventListener("click", submitCode);

    btnScanQr?.addEventListener("click", async () => {
      vibrate(10);
      if (window.isSecureContext && navigator.mediaDevices?.getUserMedia && "BarcodeDetector" in window) {
        openLiveQrScanner(setFeedback);
        return;
      }
      qrFileInput?.click();
    });

    qrFileInput?.addEventListener("change", async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      setFeedback("loading", "Reading QR code...");
      try {
        const fd = new FormData();
        fd.append("image", file);
        const res = await fetch("/api/qr/decode", { method: "POST", body: fd });
        const data = await res.json();
        if (data.success && data.pairing_token) {
          pairWithToken(data.pairing_token, setFeedback);
        } else {
          setFeedback("error", data.error || "Could not read QR. Point your phone Camera app at PC QR or enter 6 digits.");
        }
      } catch (err) {
        setFeedback("error", "QR decode failed. Enter the 6-digit code instead.");
      } finally {
        e.target.value = "";
      }
    });

    onMessage((event, data) => {
      if (event === "pair_status") setFeedback(data.kind, data.msg);
      if (event === "pair_error") {
        setFeedback("error", data);
        digits[0]?.focus();
      }
    });
  }

  function openLiveQrScanner(setFeedback) {
    const modal = document.getElementById("modal-qr-scanner");
    const video = document.getElementById("qr-video");
    const closeBtn = document.getElementById("btn-close-qr-modal");
    if (!modal || !video) return;

    let stream = null;
    let rafId = null;
    const detector = new window.BarcodeDetector({ formats: ["qr_code"] });

    function stop() {
      if (rafId) cancelAnimationFrame(rafId);
      if (stream) stream.getTracks().forEach((t) => t.stop());
      modal.classList.add("hidden");
    }

    closeBtn.onclick = stop;
    modal.classList.remove("hidden");

    navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } })
      .then((s) => {
        stream = s;
        video.srcObject = s;
        video.play();
        const scanLoop = async () => {
          if (modal.classList.contains("hidden")) return;
          try {
            const codes = await detector.detect(video);
            if (codes.length > 0) {
              const raw = codes[0].rawValue || "";
              const m = raw.match(/[?&]pair=([A-Za-z0-9_-]+)/);
              const tok = m ? m[1] : raw;
              stop();
              pairWithToken(tok, setFeedback);
              return;
            }
          } catch (e) {}
          rafId = requestAnimationFrame(scanLoop);
        };
        rafId = requestAnimationFrame(scanLoop);
      })
      .catch(() => {
        stop();
        document.getElementById("qr-photo-input")?.click();
      });
  }

  function setupHomeScreen() {
    document.querySelectorAll("[data-nav]").forEach((el) => {
      el.addEventListener("click", () => {
        vibrate(10);
        navigateTo(el.dataset.nav);
      });
    });

    document.querySelectorAll("[data-back]").forEach((btn) => {
      btn.addEventListener("click", () => {
        vibrate(8);
        window.EC.goBack();
      });
    });

    document.getElementById("btn-quick-lock")?.addEventListener("click", () => {
      vibrate(25);
      sendWS("system:action", { action: "lock" });
      showToast("Locking PC...");
    });

    document.getElementById("btn-quick-hide")?.addEventListener("click", () => {
      vibrate(25);
      sendWS("system:panic");
      showToast("Windows hidden & PC muted");
    });

    document.getElementById("btn-quick-find")?.addEventListener("click", () => {
      vibrate(20);
      sendWS(state.isFindPcRinging ? "find_pc:stop" : "find_pc:start");
    });

    function refreshHomeHeader() {
      const statusText = document.getElementById("home-status-text");
      const statusDot = document.getElementById("home-status-dot");
      const updateChip = document.getElementById("home-update-chip");
      if (statusText) {
        statusText.textContent = state.isConnected
          ? `Connected · ${state.pcName} (${state.pcOS})`
          : `Reconnecting · ${state.pcName}`;
      }
      if (statusDot) {
        statusDot.className = "status-dot" + (state.isConnected ? "" : " offline");
      }
      if (updateChip) {
        if (state.updateInfo?.has_update) {
          updateChip.textContent = `Update ${state.updateInfo.latest_version}`;
          updateChip.classList.remove("hidden");
        } else {
          updateChip.classList.add("hidden");
        }
      }
    }

    onMessage((event, data) => {
      if (event === "auth_success" || event === "system:update_info" || event === "navigate") {
        refreshHomeHeader();
      }
      if (event === "find_pc:status" && data) {
        const playing = String(data.message || "").toLowerCase().includes("playing");
        state.isFindPcRinging = playing;
        const sub = document.getElementById("home-find-sub");
        const healthSub = document.getElementById("health-find-label");
        if (sub) sub.textContent = playing ? "Ringing now — tap to stop" : "";
        if (healthSub) healthSub.textContent = playing ? "Stop Find my PC sound" : "Find my PC (play sound)";
        showToast(data.message || (playing ? "Playing sound on PC" : "Sound stopped"));
      }
    });
  }

  function setupMouseScreen() {
    const surface = document.getElementById("touch-surface");
    const gestureHud = document.getElementById("gesture-indicator");
    const speedBtns = document.querySelectorAll("[data-speed]");

    speedBtns.forEach((btn) => {
      const s = parseFloat(btn.dataset.speed || "1.2");
      if (Math.abs(s - state.sensitivity) < 0.15) btn.classList.add("active");
      btn.addEventListener("click", () => {
        vibrate(10);
        speedBtns.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.sensitivity = s;
        localStorage.setItem("easyconnect_sens", String(s));
      });
    });

    let hudTimer = null;
    function showGesture(text) {
      if (!gestureHud) return;
      gestureHud.textContent = text;
      gestureHud.classList.add("visible");
      clearTimeout(hudTimer);
      hudTimer = setTimeout(() => gestureHud.classList.remove("visible"), 750);
    }

    let touchStartTime = 0;
    let maxFingers = 0;
    let startCenter = { x: 0, y: 0 };
    let lastCenter = { x: 0, y: 0 };
    let initialPinchDist = 0;
    let lastPinchDist = 0;
    let pinchAccum = 0;
    let totalTravel = 0;
    let swipeTriggered = false;

    function centerOf(touches) {
      let x = 0, y = 0;
      for (let i = 0; i < touches.length; i++) {
        x += touches[i].clientX;
        y += touches[i].clientY;
      }
      return { x: x / touches.length, y: y / touches.length };
    }

    surface?.addEventListener("touchstart", (e) => {
      const c = e.touches.length;
      if (c === 1) {
        touchStartTime = Date.now();
        maxFingers = 1;
        totalTravel = 0;
        swipeTriggered = false;
        pinchAccum = 0;
        startCenter = { x: e.touches[0].clientX, y: e.touches[0].clientY };
        lastCenter = { ...startCenter };
      } else {
        maxFingers = Math.max(maxFingers, c);
        startCenter = centerOf(e.touches);
        lastCenter = { ...startCenter };
        if (c === 2) {
          initialPinchDist = Math.hypot(e.touches[1].clientX - e.touches[0].clientX, e.touches[1].clientY - e.touches[0].clientY);
          lastPinchDist = initialPinchDist;
          pinchAccum = 0;
        }
      }
    }, { passive: false });

    surface?.addEventListener("touchmove", (e) => {
      e.preventDefault();
      const c = e.touches.length;
      maxFingers = Math.max(maxFingers, c);
      if (c === 1 && maxFingers === 1) {
        const dx = e.touches[0].clientX - lastCenter.x;
        const dy = e.touches[0].clientY - lastCenter.y;
        totalTravel += Math.hypot(dx, dy);
        if (Math.abs(dx) > 0.35 || Math.abs(dy) > 0.35) {
          sendWS("mouse:move", { dx, dy, sensitivity: state.sensitivity });
        }
        lastCenter = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      } else if (c === 2) {
        const curDist = Math.hypot(e.touches[1].clientX - e.touches[0].clientX, e.touches[1].clientY - e.touches[0].clientY);
        const curCenter = centerOf(e.touches);
        const distDiff = curDist - lastPinchDist;
        totalTravel += Math.hypot(curCenter.x - lastCenter.x, curCenter.y - lastCenter.y) + Math.abs(distDiff);
        const pinchDelta = Math.abs(curDist - initialPinchDist);
        const scrollDelta = Math.hypot(curCenter.x - startCenter.x, curCenter.y - startCenter.y);

        if (pinchDelta > 16 && pinchDelta > scrollDelta * 0.65) {
          pinchAccum += distDiff;
          lastPinchDist = curDist;
          lastCenter = curCenter;
          if (pinchAccum >= 14) { sendWS("mouse:zoom", { delta: 1 }); showGesture("Zoom in"); pinchAccum = 0; }
          else if (pinchAccum <= -14) { sendWS("mouse:zoom", { delta: -1 }); showGesture("Zoom out"); pinchAccum = 0; }
        } else {
          lastPinchDist = curDist;
          const sdy = (curCenter.y - lastCenter.y) / 5.0;
          const sdx = (curCenter.x - lastCenter.x) / 5.0;
          if (Math.abs(sdy) > 0.15 || Math.abs(sdx) > 0.15) sendWS("mouse:scroll", { dy: sdy, dx: sdx });
          lastCenter = curCenter;
        }
      } else if (c >= 3 && !swipeTriggered) {
        const cur = centerOf(e.touches);
        const dx = cur.x - startCenter.x;
        const dy = cur.y - startCenter.y;
        if (Math.hypot(dx, dy) > 32) {
          swipeTriggered = true;
          if (c === 3) {
            if (Math.abs(dy) > Math.abs(dx)) {
              const g = dy < 0 ? "task_view" : "show_desktop";
              sendWS("touchpad:gesture", { gesture: g });
              showGesture(dy < 0 ? "Task View" : "Show Desktop");
            } else {
              const g = dx > 0 ? "alt_tab" : "alt_shift_tab";
              sendWS("touchpad:gesture", { gesture: g });
              showGesture("Switch App");
            }
          } else {
            const g = dx > 0 ? "desktop_next" : "desktop_prev";
            sendWS("touchpad:gesture", { gesture: g });
            showGesture("Switch Desktop");
          }
        }
      }
    }, { passive: false });

    surface?.addEventListener("touchend", (e) => {
      if (e.touches.length === 0) {
        const dur = Date.now() - touchStartTime;
        if (!swipeTriggered && dur < 350 && totalTravel < 22) {
          if (maxFingers === 1) { vibrate(12); sendWS("mouse:click", { button: "left" }); }
          else if (maxFingers === 2) { vibrate(20); sendWS("mouse:click", { button: "right" }); showGesture("Right click"); }
          else if (maxFingers === 3) { vibrate(20); sendWS("touchpad:gesture", { gesture: "search" }); showGesture("Search"); }
        }
        maxFingers = 0; totalTravel = 0; swipeTriggered = false; pinchAccum = 0;
      }
    });

    // Desktop mouse fallback for browser testing
    let dragging = false;
    let mLast = { x: 0, y: 0 };
    let mMoved = 0;
    surface?.addEventListener("mousedown", (e) => { dragging = true; mMoved = 0; mLast = { x: e.clientX, y: e.clientY }; });
    window.addEventListener("mousemove", (e) => {
      if (!dragging) return;
      const dx = e.clientX - mLast.x;
      const dy = e.clientY - mLast.y;
      mMoved += Math.hypot(dx, dy);
      if (Math.abs(dx) > 0.5 || Math.abs(dy) > 0.5) sendWS("mouse:move", { dx, dy, sensitivity: state.sensitivity });
      mLast = { x: e.clientX, y: e.clientY };
    });
    window.addEventListener("mouseup", () => {
      if (dragging && mMoved < 4) sendWS("mouse:click", { button: "left" });
      dragging = false;
    });

    document.getElementById("btn-left-click")?.addEventListener("click", () => { vibrate(12); sendWS("mouse:click", { button: "left" }); });
    document.getElementById("btn-right-click")?.addEventListener("click", () => { vibrate(15); sendWS("mouse:click", { button: "right" }); });
    document.getElementById("btn-scroll-up")?.addEventListener("click", () => { vibrate(10); sendWS("mouse:scroll", { dy: 2 }); });
    document.getElementById("btn-scroll-down")?.addEventListener("click", () => { vibrate(10); sendWS("mouse:scroll", { dy: -2 }); });
  }

  function setupKeyboardScreen() {
    const input = document.getElementById("kb-text-input");
    const btnSend = document.getElementById("btn-kb-send");
    const drawerBtn = document.getElementById("btn-kb-more-toggle");
    const drawer = document.getElementById("kb-more-drawer");

    function sendTyped() {
      const text = input?.value;
      if (!text) return;
      vibrate(12);
      sendWS("keyboard:type", { text });
      input.value = "";
      showToast("Sent to PC");
    }

    btnSend?.addEventListener("click", sendTyped);
    input?.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendTyped();
      }
    });

    drawerBtn?.addEventListener("click", () => {
      const hidden = drawer?.classList.toggle("hidden");
      drawerBtn.textContent = hidden ? "More keys & shortcuts ▾" : "Hide extra keys ▴";
    });

    document.querySelectorAll("[data-shortcut]").forEach((btn) => {
      btn.addEventListener("click", () => {
        vibrate(12);
        sendWS("keyboard:shortcut", { shortcut: btn.dataset.shortcut });
      });
    });

    document.querySelectorAll("[data-key]").forEach((btn) => {
      btn.addEventListener("click", () => {
        vibrate(12);
        sendWS("keyboard:key", { key: btn.dataset.key });
      });
    });
  }

  function setupMediaScreen() {
    const volSlider = document.getElementById("vol-slider");
    const volVal = document.getElementById("vol-val");
    const brightSlider = document.getElementById("bright-slider");
    const brightVal = document.getElementById("bright-val");
    const muteBtn = document.getElementById("btn-media-mute");
    const muteLabel = document.getElementById("media-mute-label");

    document.getElementById("btn-media-prev")?.addEventListener("click", () => { vibrate(15); sendWS("media:command", { command: "prev_track" }); });
    document.getElementById("btn-media-play")?.addEventListener("click", () => { vibrate(15); sendWS("media:command", { command: "play_pause" }); });
    document.getElementById("btn-media-next")?.addEventListener("click", () => { vibrate(15); sendWS("media:command", { command: "next_track" }); });

    function setSliderVisual(el, val) {
      if (!el) return;
      el.style.setProperty("--pct", `${Math.max(0, Math.min(100, val))}%`);
    }

    let volTimer = null;
    volSlider?.addEventListener("input", () => {
      const val = parseInt(volSlider.value, 10);
      if (volVal) volVal.textContent = `${val}%`;
      setSliderVisual(volSlider, val);
      clearTimeout(volTimer);
      volTimer = setTimeout(() => sendWS("volume:set", { level: val }), 80);
    });

    let brightTimer = null;
    function applyBrightness(val) {
      if (brightSlider && document.activeElement !== brightSlider) brightSlider.value = String(val);
      if (brightVal) brightVal.textContent = `${val}%`;
      setSliderVisual(brightSlider, val);
      document.querySelectorAll("[data-brightness]").forEach((c) => {
        c.classList.toggle("active", parseInt(c.dataset.brightness, 10) === val);
      });
    }

    brightSlider?.addEventListener("input", () => {
      const val = parseInt(brightSlider.value, 10);
      if (brightVal) brightVal.textContent = `${val}%`;
      setSliderVisual(brightSlider, val);
      document.querySelectorAll("[data-brightness]").forEach((c) => c.classList.toggle("active", parseInt(c.dataset.brightness, 10) === val));
      clearTimeout(brightTimer);
      brightTimer = setTimeout(() => sendWS("brightness:set", { level: val }), 90);
    });

    document.querySelectorAll("[data-brightness]").forEach((btn) => {
      btn.addEventListener("click", () => {
        vibrate(12);
        const val = parseInt(btn.dataset.brightness, 10);
        if (brightSlider) brightSlider.value = String(val);
        applyBrightness(val);
        sendWS("brightness:set", { level: val });
      });
    });

    muteBtn?.addEventListener("click", () => {
      vibrate(15);
      sendWS("volume:mute", { muted: !state.volumeState.muted });
    });

    onMessage((event, data) => {
      if (event === "volume:status" && data) {
        const lvl = typeof data.level === "number" ? data.level : state.volumeState.level;
        if (volSlider && document.activeElement !== volSlider) volSlider.value = String(lvl);
        if (volVal) volVal.textContent = `${lvl}%`;
        setSliderVisual(volSlider, lvl);
        if (muteLabel) muteLabel.textContent = data.muted ? "Unmute" : "Mute";
      }
      if (event === "system:stats_data" && data) {
        if (typeof data.brightness === "number") applyBrightness(data.brightness);
        if (data.volume && typeof data.volume.level === "number") {
          state.volumeState = data.volume;
          if (volSlider && document.activeElement !== volSlider) volSlider.value = String(data.volume.level);
          if (volVal) volVal.textContent = `${data.volume.level}%`;
          setSliderVisual(volSlider, data.volume.level);
          if (muteLabel) muteLabel.textContent = data.volume.muted ? "Unmute" : "Mute";
        }
      }
      if (event === "brightness:changed" && data) {
        applyBrightness(data.level);
      }
      if (event === "navigate" && data?.to === "media") {
        sendWS("volume:get");
        sendWS("system:stats");
      }
    });

    setSliderVisual(volSlider, 60);
    setSliderVisual(brightSlider, 80);
  }

  function setupGamepadScreen() {
    const activeReleasers = new Set();

    function releaseAllGamepadKeys() {
      activeReleasers.forEach((fn) => fn());
    }

    document.querySelectorAll("[data-hold-key]").forEach((btn) => {
      const key = btn.dataset.holdKey;
      let isHeld = false;

      function down(e) {
        e.preventDefault();
        if (isHeld) return;
        isHeld = true;
        btn.classList.add("held");
        vibrate(12);
        sendWS("keyboard:key_down", { key });
      }

      function up(e) {
        if (!isHeld) return;
        e?.preventDefault();
        isHeld = false;
        btn.classList.remove("held");
        sendWS("keyboard:key_up", { key });
      }

      activeReleasers.add(up);
      btn.addEventListener("pointerdown", down);
      btn.addEventListener("pointerup", up);
      btn.addEventListener("pointercancel", up);
      btn.addEventListener("pointerleave", up);
    });

    window.addEventListener("blur", releaseAllGamepadKeys);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) releaseAllGamepadKeys();
    });
    onMessage((event, data) => {
      if (event === "navigate" && data?.from === "gamepad") releaseAllGamepadKeys();
    });
  }

  window.addEventListener("DOMContentLoaded", () => {
    setupConnectScreen();
    setupHomeScreen();
    setupMouseScreen();
    setupKeyboardScreen();
    setupMediaScreen();
    setupGamepadScreen();
  });
})();
