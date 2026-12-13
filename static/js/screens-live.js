/* EasyConnect v3.0 - Screens: Screen (09), Open Apps (10), PC Camera (11), Files (12), Clipboard (13) */
(function () {
  const { state, vibrate, escapeHtml, showToast, sendWS, navigateTo, onMessage } = window.EC;

  let peerConnection = null;
  let isWebRTCActive = false;
  let webrtcTimer = null;
  let jpegTimer = null;
  let webcamTimer = null;
  let winStreamHwnd = null;
  let winStreamTimer = null;
  let cachedWindows = [];

  function setupScreenAndSubtabs() {
    document.querySelectorAll("[data-live-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        vibrate(10);
        const tgt = btn.dataset.liveTab;
        if (tgt === "desktop") navigateTo("screen", false);
        else if (tgt === "apps") navigateTo("open-apps", false);
        else if (tgt === "camera") navigateTo("camera", false);
      });
    });

    const btnShare = document.getElementById("btn-toggle-stream");
    const btnFs = document.getElementById("btn-screen-fs");
    const screenVideo = document.getElementById("screen-video");
    const screenImg = document.getElementById("screen-img");
    const placeholder = document.getElementById("screen-placeholder");
    const liveBadge = document.getElementById("screen-live-badge");
    const viewport = document.getElementById("screen-viewport");
    const ripple = document.getElementById("screen-touch-ripple");

    function updateShareBtn() {
      if (!btnShare) return;
      if (state.isScreenStreaming) {
        btnShare.textContent = "Stop sharing";
        btnShare.classList.add("danger-text");
        liveBadge?.classList.remove("hidden");
      } else {
        btnShare.textContent = "Start sharing";
        btnShare.classList.remove("danger-text");
        liveBadge?.classList.add("hidden");
      }
    }

    async function startScreen() {
      state.isScreenStreaming = true;
      updateShareBtn();
      if (!window.RTCPeerConnection) { startJpeg(); return; }
      try {
        if (peerConnection) { try { peerConnection.close(); } catch (e) {} }
        peerConnection = new RTCPeerConnection({ iceServers: [], bundlePolicy: "max-bundle", rtcpMuxPolicy: "require" });
        peerConnection.addTransceiver("video", { direction: "recvonly" });

        peerConnection.ontrack = (ev) => {
          clearTimeout(webrtcTimer);
          isWebRTCActive = true;
          screenVideo.srcObject = ev.streams[0];
          screenVideo.classList.remove("hidden");
          screenImg.classList.add("hidden");
          placeholder?.classList.add("hidden");
        };
        peerConnection.oniceconnectionstatechange = () => {
          if (peerConnection && ["failed", "disconnected"].includes(peerConnection.iceConnectionState)) {
            fallbackJpeg();
          }
        };

        const offer = await peerConnection.createOffer();
        await peerConnection.setLocalDescription(offer);
        if (peerConnection.iceGatheringState !== "complete") {
          await new Promise((resolve) => {
            const check = () => {
              if (peerConnection && peerConnection.iceGatheringState === "complete") {
                peerConnection.removeEventListener("icegatheringstatechange", check);
                resolve();
              }
            };
            peerConnection.addEventListener("icegatheringstatechange", check);
            setTimeout(resolve, 750);
          });
        }
        sendWS("webrtc:offer", { sdp: peerConnection.localDescription.sdp, type: peerConnection.localDescription.type, fps: 60, maxWidth: 1280 });
        webrtcTimer = setTimeout(() => { if (!isWebRTCActive && state.isScreenStreaming) fallbackJpeg(); }, 3500);
      } catch (e) {
        fallbackJpeg();
      }
    }

    function fallbackJpeg() {
      if (peerConnection) { try { peerConnection.close(); } catch (e) {} peerConnection = null; }
      isWebRTCActive = false;
      if (state.isScreenStreaming) startJpeg();
    }

    function startJpeg() {
      isWebRTCActive = false;
      screenVideo?.classList.add("hidden");
      screenImg?.classList.remove("hidden");
      placeholder?.classList.add("hidden");
      pullFrame();
    }

    function pullFrame() {
      if (state.isScreenStreaming && !isWebRTCActive && state.currentScreen === "screen") {
        sendWS("screen:frame", { quality: 55, maxWidth: 1080, monitor_id: state.selectedMonitorId });
      }
    }

    function stopScreen() {
      state.isScreenStreaming = false;
      clearTimeout(webrtcTimer);
      clearTimeout(jpegTimer);
      if (peerConnection) { try { peerConnection.close(); } catch (e) {} peerConnection = null; }
      isWebRTCActive = false;
      sendWS("webrtc:stop");
      if (screenVideo?.srcObject) {
        try { screenVideo.srcObject.getTracks().forEach((t) => t.stop()); } catch (e) {}
        screenVideo.srcObject = null;
      }
      screenVideo?.classList.add("hidden");
      screenImg?.classList.add("hidden");
      placeholder?.classList.remove("hidden");
      updateShareBtn();
    }

    btnShare?.addEventListener("click", () => {
      vibrate(15);
      if (state.isScreenStreaming) stopScreen();
      else startScreen();
    });

    btnFs?.addEventListener("click", () => {
      vibrate(12);
      if (!document.fullscreenElement) viewport?.requestFullscreen?.().catch(() => {});
      else document.exitFullscreen?.().catch(() => {});
    });

    function onScreenTap(e) {
      const el = !screenVideo.classList.contains("hidden") ? screenVideo : screenImg;
      const rect = el.getBoundingClientRect();
      if (!rect || !rect.width || !rect.height) return;
      const rx = (e.clientX - rect.left) / rect.width;
      const ry = (e.clientY - rect.top) / rect.height;
      if (ripple) {
        ripple.style.left = `${e.clientX - viewport.getBoundingClientRect().left}px`;
        ripple.style.top = `${e.clientY - viewport.getBoundingClientRect().top}px`;
        ripple.classList.remove("active");
        void ripple.offsetWidth;
        ripple.classList.add("active");
      }
      if (rx >= 0 && rx <= 1 && ry >= 0 && ry <= 1) {
        vibrate(18);
        sendWS("mouse:click_rel", { rel_x: rx, rel_y: ry, monitor_id: state.selectedMonitorId, button: "left" });
      }
    }

    screenVideo?.addEventListener("click", onScreenTap);
    screenImg?.addEventListener("click", onScreenTap);

    onMessage(async (event, data) => {
      if (event === "monitors:list_data" && data) {
        state.monitors = data.monitors || [];
        renderDisplays();
      } else if (event === "webrtc:answer" && peerConnection && data?.sdp) {
        try { await peerConnection.setRemoteDescription(new RTCSessionDescription({ sdp: data.sdp, type: data.type || "answer" })); }
        catch (e) { fallbackJpeg(); }
      } else if (event === "webrtc:error") {
        fallbackJpeg();
      } else if (event === "screen:frame_data" && data?.frame && !isWebRTCActive) {
        if (screenImg) screenImg.src = data.frame;
        if (state.isScreenStreaming && state.currentScreen === "screen") {
          clearTimeout(jpegTimer);
          jpegTimer = setTimeout(pullFrame, 20);
        }
      } else if (event === "navigate") {
        if (data.to === "screen") {
          sendWS("monitors:list");
          if (!state.isScreenStreaming) startScreen();
        } else if (data.from === "screen" && state.isScreenStreaming) {
          stopScreen();
        }
      }
    });
  }

  function renderDisplays() {
    const container = document.getElementById("displays-container");
    if (!container) return;
    const mons = state.monitors.length ? state.monitors : [{ id: 1, name: "Display 1" }];
    container.innerHTML = mons.map((m, idx) => `
      <button class="display-pill ${m.id === state.selectedMonitorId ? "active" : ""}" data-mon-id="${m.id}">
        Display ${idx + 1}
      </button>
    `).join("");
    container.querySelectorAll("[data-mon-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        vibrate(12);
        state.selectedMonitorId = parseInt(btn.dataset.monId, 10);
        sendWS("monitors:select", { monitor_id: state.selectedMonitorId });
        renderDisplays();
      });
    });
  }

  function setupOpenAppsScreen() {
    const container = document.getElementById("open-apps-list");
    const streamCard = document.getElementById("single-app-stream-card");
    const streamImg = document.getElementById("single-app-stream-img");
    const streamTitle = document.getElementById("single-app-stream-title");
    const btnStopApp = document.getElementById("btn-stop-single-app");

    function stopSingleAppStream() {
      winStreamHwnd = null;
      clearTimeout(winStreamTimer);
      streamCard?.classList.add("hidden");
      if (streamImg) streamImg.src = "";
    }

    btnStopApp?.addEventListener("click", stopSingleAppStream);

    function iconForApp(proc) {
      const p = String(proc || "").toLowerCase();
      if (p.includes("chrome") || p.includes("edge") || p.includes("firefox")) return window.EC.ICONS.globe;
      if (p.includes("code")) return window.EC.ICONS.code;
      if (p.includes("spotify") || p.includes("music") || p.includes("vlc")) return window.EC.ICONS.media;
      if (p.includes("explorer")) return window.EC.ICONS.folder;
      return window.EC.ICONS.screen;
    }

    function renderList(windows) {
      cachedWindows = windows || [];
      if (!container) return;
      if (!cachedWindows.length) {
        container.innerHTML = `<div class="list-row"><span class="list-row-sub">No open taskbar apps detected right now.</span></div>`;
        return;
      }
      container.innerHTML = cachedWindows.map((w) => {
        const proc = escapeHtml((w.process_name || "App").replace(/\.exe$/i, ""));
        const sub = escapeHtml(w.title || proc);
        return `
          <div class="list-row">
            <div class="list-row-left">
              <span class="icon-circle">${iconForApp(w.process_name)}</span>
              <div class="list-row-text">
                <div class="list-row-title bold">${proc}</div>
                <div class="list-row-sub">${sub}</div>
              </div>
            </div>
            <div style="display:flex; gap:6px; align-items:center;">
              <button class="btn-sm" style="background:var(--bg-subtle); color:var(--text-secondary);" data-app-stream="${w.hwnd}" title="Stream window">View</button>
              <button class="btn-pill-blue" data-app-open="${w.hwnd}">Open</button>
            </div>
          </div>
        `;
      }).join("");

      container.querySelectorAll("[data-app-open]").forEach((btn) => {
        btn.addEventListener("click", () => {
          vibrate(14);
          sendWS("windows:action", { hwnd: Number(btn.dataset.appOpen), action: "focus" });
          showToast("Brought window to front");
        });
      });

      container.querySelectorAll("[data-app-stream]").forEach((btn) => {
        btn.addEventListener("click", () => {
          vibrate(12);
          const hwnd = Number(btn.dataset.appStream);
          const win = cachedWindows.find((x) => x.hwnd == hwnd);
          winStreamHwnd = hwnd;
          if (streamTitle) streamTitle.textContent = win?.title || "App Window";
          streamCard?.classList.remove("hidden");
          sendWS("windows:frame", { hwnd, quality: 65, maxWidth: 960 });
        });
      });
    }

    onMessage((event, data) => {
      if (event === "navigate") {
        if (data.to === "open-apps") sendWS("windows:list");
        else if (data.from === "open-apps") stopSingleAppStream();
      }
      if ((event === "windows:list_data" || event === "windows:thumbnails_data") && data) {
        renderList(data.windows || []);
      }
      if (event === "windows:frame_data" && data && data.hwnd == winStreamHwnd && winStreamHwnd) {
        if (streamImg && data.frame) streamImg.src = data.frame;
        if (state.currentScreen === "open-apps") {
          clearTimeout(winStreamTimer);
          winStreamTimer = setTimeout(() => sendWS("windows:frame", { hwnd: winStreamHwnd, quality: 65, maxWidth: 960 }), 90);
        }
      }
    });
  }

  function setupCameraScreen() {
    const btnCam = document.getElementById("btn-toggle-camera");
    const camImg = document.getElementById("camera-stream-img");
    const camOff = document.getElementById("camera-off-state");
    const toggleAlert = document.getElementById("toggle-camera-movement");
    const recentGrid = document.getElementById("camera-recent-photos");

    function stopCam() {
      state.isWebcamStreaming = false;
      clearTimeout(webcamTimer);
      sendWS("webcam:stop");
      camImg?.classList.add("hidden");
      camOff?.classList.remove("hidden");
      if (btnCam) btnCam.textContent = "Start camera";
    }

    btnCam?.addEventListener("click", () => {
      vibrate(15);
      if (state.isWebcamStreaming) {
        stopCam();
      } else {
        state.isWebcamStreaming = true;
        if (btnCam) btnCam.textContent = "Stop camera";
        camImg?.classList.remove("hidden");
        camOff?.classList.add("hidden");
        sendWS("webcam:frame", { camera_id: 0, quality: 60 });
      }
    });

    toggleAlert?.addEventListener("change", () => {
      vibrate(15);
      sendWS("guard:toggle", { enabled: toggleAlert.checked });
    });

    function renderRecentPhotos(photos) {
      if (!recentGrid) return;
      const list = photos || [];
      if (!list.length) {
        recentGrid.innerHTML = ["10:42", "10:15", "09:58"].map((t) =>
          `<div class="photo-thumb-card" style="opacity:0.55;"><span>${t}</span></div>`
        ).join("");
        return;
      }
      recentGrid.innerHTML = list.slice(0, 6).map((p, idx) => `
        <button class="photo-thumb-card" data-photo-idx="${idx}" title="${escapeHtml(p.reason)}">
          <img src="${p.photo}" alt="${escapeHtml(p.reason)}">
          <span class="photo-thumb-time">${escapeHtml(p.time_str || "")}</span>
        </button>
      `).join("");
      recentGrid.querySelectorAll("[data-photo-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const item = list[Number(btn.dataset.photoIdx)];
          if (!item) return;
          const modal = document.getElementById("modal-photo-preview");
          const img = document.getElementById("modal-photo-img");
          const cap = document.getElementById("modal-photo-caption");
          if (img) img.src = item.photo;
          if (cap) cap.textContent = `${item.time_str} · ${item.reason}`;
          modal?.classList.remove("hidden");
        });
      });
    }

    document.getElementById("btn-close-photo-modal")?.addEventListener("click", () => {
      document.getElementById("modal-photo-preview")?.classList.add("hidden");
    });

    onMessage((event, data) => {
      if (event === "navigate") {
        if (data.to === "camera") {
          sendWS("webcam:recent_photos");
          sendWS("security:get_settings");
        } else if (data.from === "camera" && state.isWebcamStreaming) {
          stopCam();
        }
      }
      if (event === "webcam:frame_data" && data?.frame && state.isWebcamStreaming) {
        if (camImg) camImg.src = data.frame;
        if (state.currentScreen === "camera") {
          clearTimeout(webcamTimer);
          webcamTimer = setTimeout(() => sendWS("webcam:frame", { camera_id: 0, quality: 60 }), 75);
        }
      }
      if (event === "webcam:recent_photos" && data) {
        renderRecentPhotos(data.photos || []);
      }
      if (event === "security:settings" && data) {
        if (toggleAlert && data.guard_active !== undefined) toggleAlert.checked = !!data.guard_active;
        if (data.recent_photos) renderRecentPhotos(data.recent_photos);
      }
      if (event === "guard:status" && data) {
        if (toggleAlert) toggleAlert.checked = !!data.active;
      }
    });

    renderRecentPhotos([]);
  }

  function setupFilesScreen() {
    const fileInput = document.getElementById("file-upload-input");
    const progressCard = document.getElementById("file-transfer-card");
    const progTitle = document.getElementById("file-transfer-name");
    const progPct = document.getElementById("file-transfer-pct");
    const progBar = document.getElementById("file-transfer-bar");
    const progMeta = document.getElementById("file-transfer-meta");

    document.getElementById("btn-send-from-phone")?.addEventListener("click", () => {
      vibrate(10);
      fileInput?.click();
    });

    fileInput?.addEventListener("change", (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      progressCard?.classList.remove("hidden");
      if (progTitle) progTitle.textContent = `Sending ${file.name}`;
      if (progPct) progPct.textContent = "0%";
      if (progBar) progBar.style.width = "0%";

      const fd = new FormData();
      fd.append("file", file);
      const xhr = new XMLHttpRequest();
      const start = Date.now();

      xhr.upload.onprogress = (ev) => {
        if (!ev.lengthComputable) return;
        const pct = Math.round((ev.loaded / ev.total) * 100);
        const sec = Math.max(0.1, (Date.now() - start) / 1000);
        const mbps = (ev.loaded / (1024 * 1024)) / sec;
        const eta = Math.max(0, Math.round((ev.total - ev.loaded) / Math.max(1, mbps * 1024 * 1024)));
        if (progPct) progPct.textContent = `${pct}%`;
        if (progBar) progBar.style.width = `${pct}%`;
        if (progMeta) progMeta.textContent = `${mbps.toFixed(1)} MB/s · ${eta} sec left`;
      };
      xhr.onload = () => {
        progressCard?.classList.add("hidden");
        fileInput.value = "";
        if (xhr.status === 200) {
          showToast(`Sent ${file.name} to PC`, "success");
          sendWS("files:list", { path: state.currentBrowsePath });
        } else {
          showToast("Upload failed", "error");
        }
      };
      xhr.onerror = () => { progressCard?.classList.add("hidden"); showToast("Upload failed", "error"); };
      xhr.open("POST", `/api/files/upload?dir=${encodeURIComponent(state.currentBrowsePath || "")}`);
      xhr.setRequestHeader("X-Session-Token", state.sessionToken);
      xhr.send(fd);
    });

    function fmtSize(bytes) {
      if (!bytes) return "0 B";
      const units = ["B", "KB", "MB", "GB"];
      const i = Math.min(3, Math.floor(Math.log(bytes) / Math.log(1024)));
      return `${(bytes / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
    }

    function renderFiles(data) {
      state.currentBrowsePath = data.current_path || "";
      const crumb = document.getElementById("files-breadcrumb");
      const quickWrap = document.getElementById("files-quick-folders");
      const list = document.getElementById("files-list-container");

      if (crumb) {
        const parts = state.currentBrowsePath.split(/[\\/]+/).filter(Boolean);
        const tail = parts.slice(-2);
        crumb.innerHTML = `<span class="crumb-link">PC</span>` + tail.map((seg) => ` › <span class="crumb-link">${escapeHtml(seg)}</span>`).join("");
      }
      if (quickWrap && data.quick_folders) {
        quickWrap.innerHTML = data.quick_folders.map((f) => `
          <button class="folder-chip" data-f-path="${escapeHtml(f.path)}">${escapeHtml(f.name)}</button>
        `).join("");
        quickWrap.querySelectorAll("[data-f-path]").forEach((b) => {
          b.addEventListener("click", () => { vibrate(8); sendWS("files:list", { path: b.dataset.fPath }); });
        });
      }
      if (!list) return;
      const items = data.items || [];
      let html = "";
      if (data.parent_path) {
        html += `
          <button class="list-row" data-dir="${escapeHtml(data.parent_path)}">
            <div class="list-row-left">
              <span class="icon-circle">${window.EC.ICONS.folder}</span>
              <div class="list-row-text"><div class="list-row-title bold">.. Parent folder</div></div>
            </div>
            <span class="list-chevron">${window.EC.ICONS.chevronRight}</span>
          </button>`;
      }
      if (!items.length && !data.parent_path) {
        html = `<div class="list-row"><span class="list-row-sub">Folder is empty</span></div>`;
      } else {
        html += items.map((it) => {
          if (it.is_dir) {
            return `
              <button class="list-row" data-dir="${escapeHtml(it.path)}">
                <div class="list-row-left">
                  <span class="icon-circle">${window.EC.ICONS.folder}</span>
                  <div class="list-row-text">
                    <div class="list-row-title bold">${escapeHtml(it.name)}</div>
                    <div class="list-row-sub">Folder</div>
                  </div>
                </div>
                <span class="list-chevron">${window.EC.ICONS.chevronRight}</span>
              </button>`;
          }
          const dl = `/api/files/download?path=${encodeURIComponent(it.path)}&token=${encodeURIComponent(state.sessionToken)}`;
          return `
            <a class="list-row" href="${dl}" download style="text-decoration:none; color:inherit;">
              <div class="list-row-left">
                <span class="icon-circle">${window.EC.ICONS.file}</span>
                <div class="list-row-text">
                  <div class="list-row-title bold">${escapeHtml(it.name)}</div>
                  <div class="list-row-sub">${fmtSize(it.size)}</div>
                </div>
              </div>
              <span class="list-chevron">${window.EC.ICONS.chevronRight}</span>
            </a>`;
        }).join("");
      }
      list.innerHTML = html;
      list.querySelectorAll("[data-dir]").forEach((btn) => {
        btn.addEventListener("click", () => { vibrate(8); sendWS("files:list", { path: btn.dataset.dir }); });
      });
    }

    onMessage((event, data) => {
      if (event === "navigate" && data.to === "files") sendWS("files:list", { path: state.currentBrowsePath });
      if (event === "files:list_data" && data) renderFiles(data);
    });
  }

  function setupClipboardScreen() {
    const pcText = document.getElementById("clip-pc-preview");
    const phoneInput = document.getElementById("clip-phone-input");
    const recentList = document.getElementById("clip-recent-list");

    document.getElementById("btn-copy-to-phone")?.addEventListener("click", async () => {
      vibrate(12);
      const val = pcText?.textContent || "";
      if (val && val !== "Nothing copied on PC yet") {
        try {
          await navigator.clipboard.writeText(val);
          showToast("Copied to phone clipboard", "success");
        } catch (e) {
          showToast("Select text above or paste directly", "info");
        }
      }
      sendWS("clipboard:get");
    });

    document.getElementById("btn-send-to-pc-clip")?.addEventListener("click", () => {
      const txt = phoneInput?.value;
      if (!txt) return;
      vibrate(12);
      sendWS("clipboard:set", { text: txt });
      phoneInput.value = "";
    });

    onMessage((event, data) => {
      if (event === "navigate" && data.to === "clipboard") sendWS("clipboard:get");
      if (event === "clipboard:updated") {
        showToast("Sent to PC clipboard", "success");
        sendWS("clipboard:get");
      }
      if (event === "clipboard:data" && data) {
        if (pcText) pcText.textContent = data.text || "Nothing copied on PC yet";
        if (recentList) {
          const hist = data.history || [];
          recentList.innerHTML = hist.length
            ? hist.slice(0, 6).map((item) => `
                <button class="list-row" data-clip-item="${escapeHtml(item)}">
                  <div class="list-row-title">${escapeHtml(item)}</div>
                </button>`).join("")
            : `<div class="list-row"><span class="list-row-sub">No recent clipboard items</span></div>`;
          recentList.querySelectorAll("[data-clip-item]").forEach((b) => {
            b.addEventListener("click", () => {
              if (phoneInput) phoneInput.value = b.dataset.clipItem;
            });
          });
        }
      }
    });
  }

  window.addEventListener("DOMContentLoaded", () => {
    setupScreenAndSubtabs();
    setupOpenAppsScreen();
    setupCameraScreen();
    setupFilesScreen();
    setupClipboardScreen();
  });
})();
