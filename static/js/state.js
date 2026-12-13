/* EasyConnect v3.0 - Core State, Inline SVG Icons, WebSocket & Navigation */
(function () {
  const ICONS = {
    back: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>`,
    chevronRight: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>`,
    qr: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1d61f2" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 14v3h-3M14 20h7"/></svg>`,
    mouse: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="3" width="12" height="18" rx="6"/><line x1="12" y1="7" x2="12" y2="11"/></svg>`,
    keyboard: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/></svg>`,
    media: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><polygon points="10 8 16 12 10 16 10 8"/></svg>`,
    screen: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="12" rx="2"/><line x1="8" y1="20" x2="16" y2="20"/><line x1="12" y1="16" x2="12" y2="20"/></svg>`,
    folder: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>`,
    file: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>`,
    lock: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>`,
    eyeOff: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.94 10.94 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>`,
    bell: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>`,
    grid: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/></svg>`,
    globe: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="3" y1="12" x2="21" y2="12"/><path d="M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18z"/></svg>`,
    headphones: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3z"/><path d="M3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/></svg>`,
    camera: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>`,
    shield: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
    list: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg>`,
    wifi: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg>`,
    code: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polyline points="8 7 3 12 8 17"/><polyline points="16 7 21 12 16 17"/></svg>`,
    bolt: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>`,
    speaker: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>`,
    speakerMute: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="22" y1="9" x2="16" y2="15"/><line x1="16" y1="9" x2="22" y2="15"/></svg>`,
    sun: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>`,
    cpu: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#1d61f2" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/></svg>`,
    ram: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#1d61f2" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="7" width="18" height="8" rx="1"/><path d="M7 15v3M11 15v3M15 15v3M19 15v3"/></svg>`,
    disk: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#1d61f2" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 1.66 3.58 3 8 3s8-1.34 8-3V6"/></svg>`,
    battery: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#1d61f2" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="17" height="10" rx="2"/><line x1="22" y1="11" x2="22" y2="13"/></svg>`,
    clipboard: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/></svg>`,
    gamepad: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="4"/><path d="M8 10v4M6 12h4M16 11h.01M18 13h.01"/></svg>`,
    mic: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="2" width="6" height="11" rx="3"/><path d="M5 10a7 7 0 0 0 14 0"/><line x1="12" y1="17" x2="12" y2="21"/></svg>`,
    film: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="7" y1="4" x2="7" y2="20"/><line x1="17" y1="4" x2="17" y2="20"/></svg>`,
    update: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><polyline points="21 3 21 9 15 9"/></svg>`,
    upload: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>`,
    play: `<svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor"><polygon points="7 4 20 12 7 20 7 4"/></svg>`,
    prev: `<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><rect x="4" y="5" width="2.5" height="14"/><polygon points="19 5 9 12 19 19 19 5"/></svg>`,
    next: `<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><polygon points="5 5 15 12 5 19 5 5"/><rect x="17.5" y="5" width="2.5" height="14"/></svg>`,
    chevUp: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>`,
    chevDown: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>`,
    arrowRight: `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>`,
    plus: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`,
  };

  const state = {
    ws: null,
    sessionToken: localStorage.getItem("easyconnect_session_token") || localStorage.getItem("pulse_session_token") || "",
    isConnected: false,
    pcName: "Windows PC",
    pcOS: "Windows 11",
    pcVersion: "3.0.0",
    currentScreen: "connect",
    history: [],
    sensitivity: parseFloat(localStorage.getItem("easyconnect_sens") || "1.2"),
    monitors: [],
    selectedMonitorId: 1,
    isScreenStreaming: false,
    isWebcamStreaming: false,
    isFindPcRinging: false,
    currentBrowsePath: "",
    updateInfo: { current_version: "3.0.0", latest_version: "3.0.0", has_update: false, progress: { status: "idle", percent: 0 } },
    alertsState: { enabled: true, alerts: [] },
    sentryState: { active: false, ringing: false, is_grace: false, grace_remaining: 0, options: { charger: true, motion: true, alarm: true, photo: true } },
    privateScreen: { active: false, supported: true },
    audioStream: { active: false, supported: true, sample_rate: 48000, channels: 2 },
    volumeState: { level: 60, muted: false },
    recentPhotos: [],
    routines: [],
    listeners: new Set(),
    binaryAudioListeners: new Set(),
  };

  let reconnectAttempts = 0;
  let proximityPingTimer = null;
  let healthPollTimer = null;
  let authWatchdog = null;

  function vibrate(ms = 12) {
    if (navigator.vibrate) {
      try { navigator.vibrate(ms); } catch (e) {}
    }
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function showToast(msg, type = "info") {
    let container = document.getElementById("toast-container");
    if (!container) {
      container = document.createElement("div");
      container.id = "toast-container";
      container.className = "toast-container";
      document.body.appendChild(container);
    }
    const item = document.createElement("div");
    item.className = `toast-item ${type}`;
    item.textContent = msg;
    container.appendChild(item);
    setTimeout(() => item.remove(), 2800);
  }

  function clearSession() {
    localStorage.removeItem("easyconnect_session_token");
    localStorage.removeItem("pulse_session_token");
    state.sessionToken = "";
  }

  function sendWS(event, data = {}) {
    if (state.ws && state.ws.readyState === WebSocket.OPEN) {
      state.ws.send(JSON.stringify({ event, data }));
      return true;
    }
    return false;
  }

  function navigateTo(screenId, pushHistory = true) {
    if (state.currentScreen === screenId) return;
    const prev = state.currentScreen;
    if (pushHistory && prev && prev !== "connect") {
      state.history.push(prev);
    }
    document.querySelectorAll(".screen").forEach((el) => el.classList.remove("active"));
    const nextEl = document.getElementById(`screen-${screenId}`);
    if (nextEl) {
      nextEl.classList.add("active");
      state.currentScreen = screenId;
      window.scrollTo(0, 0);
      emit("navigate", { from: prev, to: screenId });
    }
  }

  function goBack() {
    const prev = state.history.pop() || "home";
    navigateTo(prev, false);
  }

  function onMessage(fn) { state.listeners.add(fn); }
  function onBinaryAudio(fn) { state.binaryAudioListeners.add(fn); }

  function emit(event, data) {
    state.listeners.forEach((fn) => {
      try { fn(event, data); } catch (e) {}
    });
  }

  async function pairWithToken(token, onFeedback) {
    if (!token) return false;
    onFeedback?.("loading", "Connecting to PC...");
    try {
      const res = await fetch("/api/pair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          pairing_token: token,
          device_id: "phone-" + Math.random().toString(36).slice(2, 8),
          name: /iPhone|iPad/i.test(navigator.userAgent)
            ? "iPhone"
            : (/Android/i.test(navigator.userAgent) ? "Android Phone" : "Browser Client"),
        }),
      });
      const data = await res.json();
      if (data.success && data.session_token) {
        state.sessionToken = data.session_token;
        localStorage.setItem("easyconnect_session_token", state.sessionToken);
        state.pcName = data.device_name || "Windows PC";
        state.pcOS = data.os || "Windows";
        state.pcVersion = data.version || "3.0.0";
        window.history.replaceState({}, document.title, window.location.pathname);
        connectWS();
        return true;
      }
      clearSession();
      onFeedback?.("error", data.error || "Invalid or expired 6-digit code.");
      return false;
    } catch (err) {
      onFeedback?.("error", "Cannot reach PC. Ensure phone and PC are on the same Wi-Fi.");
      return false;
    }
  }

  function connectWS() {
    if (state.ws && state.ws.readyState === WebSocket.OPEN) {
      try { state.ws.close(); } catch (e) {}
    }
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${proto}//${window.location.host}/ws`);
    ws.binaryType = "arraybuffer";
    state.ws = ws;

    ws.onopen = () => {
      reconnectAttempts = 0;
      ws.send(JSON.stringify({ event: "auth", data: { session_token: state.sessionToken } }));
      if (proximityPingTimer) clearInterval(proximityPingTimer);
      proximityPingTimer = setInterval(() => {
        if (state.isConnected) sendWS("ping:proximity");
      }, 3000);
    };

    ws.onmessage = (e) => {
      if (e.data instanceof ArrayBuffer) {
        state.binaryAudioListeners.forEach((fn) => { try { fn(e.data); } catch (err) {} });
        return;
      }
      try {
        const msg = JSON.parse(e.data);
        handleServerEvent(msg.event, msg.data);
      } catch (err) {}
    };

    ws.onclose = () => {
      state.isConnected = false;
      if (proximityPingTimer) { clearInterval(proximityPingTimer); proximityPingTimer = null; }
      if (!state.sessionToken) return;
      reconnectAttempts++;
      if (reconnectAttempts > 3) {
        clearSession();
        state.history = [];
        navigateTo("connect", false);
        emit("pair_error", "Session ended. Enter the 6-digit code from your PC.");
        return;
      }
      setTimeout(() => { if (state.sessionToken) connectWS(); }, Math.min(3000, 900 * reconnectAttempts));
    };

    ws.onerror = () => { try { ws.close(); } catch (e) {} };
  }

  function handleServerEvent(event, data) {
    if (event === "auth_success") {
      if (authWatchdog) { clearTimeout(authWatchdog); authWatchdog = null; }
      state.isConnected = true;
      state.pcName = data.device_name || "Windows PC";
      state.pcOS = data.os || "Windows";
      state.pcVersion = data.version || "3.0.0";
      if (state.currentScreen === "connect") {
        state.history = [];
        navigateTo("home", false);
      }
      sendWS("monitors:list");
      sendWS("system:stats");
      sendWS("routines:list");
      sendWS("app:list");
      if (healthPollTimer) clearInterval(healthPollTimer);
      healthPollTimer = setInterval(() => {
        if (state.isConnected && (state.currentScreen === "pc-health" || state.currentScreen === "home" || state.currentScreen === "media")) {
          sendWS("system:stats");
        }
      }, 2000);
    } else if (event === "auth_error") {
      if (authWatchdog) { clearTimeout(authWatchdog); authWatchdog = null; }
      clearSession();
      state.history = [];
      navigateTo("connect", false);
      emit("pair_error", "Code expired or session invalidated. Enter 6-digit code.");
    } else if (event === "system:update_info") {
      state.updateInfo = { ...state.updateInfo, ...data };
    } else if (event === "system:update_progress") {
      state.updateInfo = { ...state.updateInfo, progress: data };
    } else if (event === "alerts:data") {
      state.alertsState = data || { enabled: true, alerts: [] };
    } else if (event === "alerts:new") {
      if (data) {
        state.alertsState.alerts = [data, ...(state.alertsState.alerts || [])].slice(0, 100);
        if (state.alertsState.enabled) {
          vibrate([80, 40, 80]);
          showToast(data.title);
        }
      }
    } else if (event === "sentry:status") {
      state.sentryState = { ...state.sentryState, ...data };
    } else if (event === "private_screen:state") {
      state.privateScreen = { ...state.privateScreen, ...data };
    } else if (event === "volume:status") {
      state.volumeState = { ...state.volumeState, ...data };
    } else if (event === "audio_stream:status") {
      state.audioStream = { ...state.audioStream, ...data };
    } else if (event === "routines:data") {
      state.routines = (data && data.routines) || [];
    } else if (event === "webcam:recent_photos") {
      state.recentPhotos = (data && data.photos) || [];
    } else if (event === "security:settings" && data && data.recent_photos) {
      state.recentPhotos = data.recent_photos;
    } else if (event === "permission_denied") {
      showToast(data.message || "Permission denied", "error");
    }
    emit(event, data);
  }

  function initSession() {
    const params = new URLSearchParams(window.location.search);
    const pairToken = params.get("pair");
    const isLoopback = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
    if (pairToken) {
      pairWithToken(pairToken, (kind, msg) => emit("pair_status", { kind, msg }));
    } else if (state.sessionToken) {
      emit("pair_status", { kind: "loading", msg: "Reconnecting to your PC..." });
      authWatchdog = setTimeout(() => {
        if (!state.isConnected) {
          clearSession();
          try { state.ws?.close(); } catch (e) {}
          emit("pair_error", "Session expired. Enter 6-digit code from PC.");
        }
      }, 3200);
      connectWS();
    } else if (isLoopback) {
      pairWithToken("local", (kind, msg) => emit("pair_status", { kind, msg }));
    }
  }

  window.addEventListener("pagehide", () => { try { state.ws?.close(); } catch (e) {} });

  window.EC = {
    ICONS,
    state,
    vibrate,
    escapeHtml,
    showToast,
    sendWS,
    navigateTo,
    goBack,
    pairWithToken,
    clearSession,
    onMessage,
    onBinaryAudio,
    initSession,
  };
})();
