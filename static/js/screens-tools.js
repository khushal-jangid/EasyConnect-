/* EasyConnect v3.0 - Screens: App Remotes (06), PC Health (14), Guard (15), PC Sound (16), Routines (17), Private Screen (18), Alerts (19), More (20), Software Update (21), My PCs, Media Server & Voice */
(function () {
  const { ICONS, state, vibrate, escapeHtml, showToast, sendWS, navigateTo, clearSession, onMessage, onBinaryAudio } = window.EC;

  const APP_REMOTE_CONFIG = {
    youtube: {
      label: "YouTube is playing",
      rewind: { label: "−10s", shortcut: "j" },
      play: { shortcut: "k" },
      forward: { label: "+10s", shortcut: "l" },
      actions: [
        { label: "Full screen", shortcut: "f" },
        { label: "Mute", shortcut: "m" },
        { label: "Captions", shortcut: "c" },
        { label: "Speed 1.5x", shortcut: "shift+>" },
      ],
      primary: { label: "Next video", shortcut: "shift+n" },
    },
    netflix: {
      label: "Netflix is playing",
      rewind: { label: "−10s", shortcut: "left" },
      play: { shortcut: "space" },
      forward: { label: "+10s", shortcut: "right" },
      actions: [
        { label: "Full screen", shortcut: "f" },
        { label: "Mute", shortcut: "m" },
        { label: "Skip intro", shortcut: "s" },
        { label: "Exit full", shortcut: "escape" },
      ],
      primary: { label: "Pause / Resume", shortcut: "space" },
    },
    spotify: {
      label: "Spotify is playing",
      rewind: { label: "Prev", shortcut: "prev_track" },
      play: { shortcut: "play_pause" },
      forward: { label: "Next", shortcut: "next_track" },
      actions: [
        { label: "Shuffle", shortcut: "ctrl+s" },
        { label: "Mute", shortcut: "volume_mute" },
        { label: "Repeat", shortcut: "ctrl+r" },
        { label: "Volume +", shortcut: "volume_up" },
      ],
      primary: { label: "Next track", shortcut: "next_track" },
    },
    vlc: {
      label: "VLC is playing",
      rewind: { label: "−10s", shortcut: "alt+left" },
      play: { shortcut: "space" },
      forward: { label: "+10s", shortcut: "alt+right" },
      actions: [
        { label: "Full screen", shortcut: "f" },
        { label: "Mute", shortcut: "m" },
        { label: "Subtitles", shortcut: "v" },
        { label: "Speed +", shortcut: "]" },
      ],
      primary: { label: "Next file", shortcut: "n" },
    },
  };

  function setupAppRemotes() {
    let activeApp = "youtube";
    const tabs = document.querySelectorAll("[data-app-remote]");
    const statusLabel = document.getElementById("app-remote-status");
    const btnRew = document.getElementById("btn-remote-rew");
    const btnPlay = document.getElementById("btn-remote-play");
    const btnFwd = document.getElementById("btn-remote-fwd");
    const grid = document.getElementById("app-remote-grid");
    const btnPrimary = document.getElementById("btn-remote-primary");

    function render() {
      const cfg = APP_REMOTE_CONFIG[activeApp];
      if (statusLabel) statusLabel.textContent = cfg.label;
      if (btnRew) { btnRew.textContent = cfg.rewind.label; btnRew.onclick = () => { vibrate(12); sendWS("keyboard:shortcut", { shortcut: cfg.rewind.shortcut }); }; }
      if (btnPlay) { btnPlay.onclick = () => { vibrate(15); sendWS("keyboard:shortcut", { shortcut: cfg.play.shortcut }); }; }
      if (btnFwd) { btnFwd.textContent = cfg.forward.label; btnFwd.onclick = () => { vibrate(12); sendWS("keyboard:shortcut", { shortcut: cfg.forward.shortcut }); }; }
      if (btnPrimary) { btnPrimary.textContent = cfg.primary.label; btnPrimary.onclick = () => { vibrate(15); sendWS("keyboard:shortcut", { shortcut: cfg.primary.shortcut }); }; }
      if (grid) {
        grid.innerHTML = cfg.actions.map((a, i) => `
          <button class="shortcut-card" data-remote-act="${i}">${escapeHtml(a.label)}</button>
        `).join("");
        grid.querySelectorAll("[data-remote-act]").forEach((b) => {
          b.addEventListener("click", () => {
            vibrate(12);
            const item = cfg.actions[Number(b.dataset.remoteAct)];
            if (item) sendWS("keyboard:shortcut", { shortcut: item.shortcut });
          });
        });
      }
    }

    tabs.forEach((t) => {
      t.addEventListener("click", () => {
        vibrate(10);
        tabs.forEach((x) => x.classList.remove("active"));
        t.classList.add("active");
        activeApp = t.dataset.appRemote;
        render();
      });
    });
    render();
  }

  function setupPCHealth() {
    const powerToggleBtn = document.getElementById("btn-power-drawer-toggle");
    const powerDrawer = document.getElementById("power-drawer");

    powerToggleBtn?.addEventListener("click", () => {
      const hidden = powerDrawer?.classList.toggle("hidden");
      powerToggleBtn.textContent = hidden ? "Power options (Sleep / Restart) ▾" : "Hide power options ▴";
    });

    document.getElementById("btn-health-find-pc")?.addEventListener("click", () => {
      vibrate(20);
      sendWS(state.isFindPcRinging ? "find_pc:stop" : "find_pc:start");
    });

    document.querySelectorAll("[data-power-act]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const act = btn.dataset.powerAct;
        if (confirm(`Run ${act.toUpperCase()} on your PC?`)) {
          vibrate(25);
          sendWS("system:action", { action: act });
        }
      });
    });

    onMessage((event, data) => {
      if (event === "navigate" && data.to === "pc-health") sendWS("system:stats");
      if (event !== "system:stats_data" || !data) return;

      const cpu = Math.round(data.cpu_percent || 0);
      document.getElementById("health-cpu-val").textContent = `${cpu}%`;
      document.getElementById("health-cpu-bar").style.width = `${cpu}%`;

      if (data.memory) {
        document.getElementById("health-ram-val").textContent = `${data.memory.used_gb} GB`;
        document.getElementById("health-ram-bar").style.width = `${data.memory.percent || 0}%`;
      }
      if (data.disk) {
        document.getElementById("health-disk-val").textContent = `${data.disk.free_gb} GB free`;
        document.getElementById("health-disk-bar").style.width = `${data.disk.percent || 0}%`;
      }

      const batVal = document.getElementById("health-bat-val");
      const batBar = document.getElementById("health-bat-bar");
      const chgTitle = document.getElementById("health-charging-title");
      const chgSub = document.getElementById("health-charging-sub");

      if (data.battery) {
        const pct = data.battery.percent;
        batVal.textContent = `${pct}%`;
        batBar.style.width = `${pct}%`;
        chgTitle.textContent = data.battery.power_plugged ? "Charging" : "On battery";
        if (data.battery.secsleft && data.battery.secsleft > 0) {
          const hrs = Math.floor(data.battery.secsleft / 3600);
          const mins = Math.floor((data.battery.secsleft % 3600) / 60);
          chgSub.textContent = hrs > 0 ? `About ${hrs}h ${mins}m remaining` : `About ${mins} min remaining`;
        } else {
          chgSub.textContent = data.battery.power_plugged ? "AC power connected" : "Calculating time...";
        }
      } else {
        batVal.textContent = "AC";
        batBar.style.width = "100%";
        chgTitle.textContent = "Desktop power";
        chgSub.textContent = "AC connected";
      }
    });
  }

  function setupGuardMode() {
    const titleEl = document.getElementById("guard-hero-title");
    const subEl = document.getElementById("guard-hero-sub");
    const iconEl = document.getElementById("guard-hero-icon");
    const btnMain = document.getElementById("btn-guard-toggle");
    const chkCharger = document.getElementById("guard-opt-charger");
    const chkMotion = document.getElementById("guard-opt-motion");
    const chkAlarm = document.getElementById("guard-opt-alarm");
    const chkPhoto = document.getElementById("guard-opt-photo");

    let graceTimer = null;

    function getOptions() {
      return {
        charger: !!chkCharger?.checked,
        motion: !!chkMotion?.checked,
        alarm: !!chkAlarm?.checked,
        photo: !!chkPhoto?.checked,
      };
    }

    function renderGuard(s) {
      clearInterval(graceTimer);
      if (s.ringing) {
        iconEl.className = "icon-circle lg red";
        titleEl.textContent = "Guard triggered";
        subEl.textContent = "Tap below to silence alarm and disarm";
        btnMain.textContent = "Stop alarm & disarm";
      } else if (s.active && s.is_grace) {
        let left = s.grace_remaining || 10;
        iconEl.className = "icon-circle lg";
        titleEl.textContent = `Arming in ${left}s`;
        subEl.textContent = "Step away from your PC";
        btnMain.textContent = "Cancel";
        graceTimer = setInterval(() => {
          left--;
          if (left > 0) titleEl.textContent = `Arming in ${left}s`;
          else { clearInterval(graceTimer); sendWS("sentry:get_status"); }
        }, 1000);
      } else if (s.active) {
        iconEl.className = "icon-circle lg green";
        titleEl.textContent = "Guard is on";
        subEl.textContent = "Monitoring your PC sensors";
        btnMain.textContent = "Turn off guard";
      } else {
        iconEl.className = "icon-circle lg";
        titleEl.textContent = "Guard is off";
        subEl.textContent = "Turn on before you walk away";
        btnMain.textContent = "Turn on (10 sec delay)";
      }
      if (s.options) {
        if (chkCharger) chkCharger.checked = !!s.options.charger;
        if (chkMotion) chkMotion.checked = !!s.options.motion;
        if (chkAlarm) chkAlarm.checked = !!s.options.alarm;
        if (chkPhoto) chkPhoto.checked = !!s.options.photo;
      }
    }

    btnMain?.addEventListener("click", () => {
      vibrate(25);
      if (state.sentryState.active || state.sentryState.ringing) {
        sendWS("sentry:disarm");
      } else {
        sendWS("sentry:arm", { grace_seconds: 10, options: getOptions() });
      }
    });

    onMessage((event, data) => {
      if (event === "navigate" && data.to === "guard") sendWS("sentry:get_status");
      if (event === "sentry:status" && data) renderGuard(data);
      if (event === "sentry:triggered" && data) {
        vibrate([300, 120, 300]);
        showToast(data.reason || "Guard alert triggered!", "error");
        renderGuard({ ...state.sentryState, active: true, ringing: true });
      }
    });
  }

  function setupPCSound() {
    const titleEl = document.getElementById("sound-hero-title");
    const subEl = document.getElementById("sound-hero-sub");
    const iconEl = document.getElementById("sound-hero-icon");
    const btnToggle = document.getElementById("btn-sound-toggle");
    const slider = document.getElementById("earphone-vol-slider");
    const volLabel = document.getElementById("earphone-vol-val");
    const muteSwitch = document.getElementById("toggle-mute-pc-speakers");
    const muteNote = document.getElementById("sound-mute-note");

    let audioCtx = null;
    let gainNode = null;
    let nextTime = 0;
    let listening = false;
    let earphoneGain = 0.7;

    function updateSoundUI() {
      if (listening) {
        iconEl.className = "icon-circle lg green";
        titleEl.textContent = "Listening live";
        subEl.textContent = `Streaming ${state.audioStream.device_name || "PC audio"}`;
        btnToggle.textContent = "Stop listening";
      } else {
        iconEl.className = "icon-circle lg";
        titleEl.textContent = "Not listening";
        subEl.textContent = "Hear your PC on your earphones";
        btnToggle.textContent = "Start listening";
      }
    }

    function ensureAudioCtx() {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return null;
      if (!audioCtx || audioCtx.state === "closed") {
        try {
          audioCtx = new Ctx({ sampleRate: state.audioStream.sample_rate || 48000 });
        } catch (e) {
          audioCtx = new Ctx();
        }
        gainNode = audioCtx.createGain();
        gainNode.gain.value = earphoneGain;
        gainNode.connect(audioCtx.destination);
        nextTime = audioCtx.currentTime + 0.05;
      }
      if (audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
      return audioCtx;
    }

    onBinaryAudio((buf) => {
      if (!listening || !audioCtx || !gainNode) return;
      const channels = Math.max(1, state.audioStream.channels || 2);
      const rate = state.audioStream.sample_rate || 48000;
      const int16 = new Int16Array(buf);
      const frameCount = Math.floor(int16.length / channels);
      if (frameCount <= 0) return;

      const ab = audioCtx.createBuffer(channels, frameCount, rate);
      for (let ch = 0; ch < channels; ch++) {
        const chData = ab.getChannelData(ch);
        for (let i = 0; i < frameCount; i++) {
          chData[i] = int16[i * channels + ch] / 32768.0;
        }
      }
      const src = audioCtx.createBufferSource();
      src.buffer = ab;
      src.connect(gainNode);
      const now = audioCtx.currentTime;
      if (nextTime < now || nextTime - now > 0.35) nextTime = now + 0.05;
      src.start(nextTime);
      nextTime += ab.duration;
    });

    btnToggle?.addEventListener("click", () => {
      vibrate(15);
      if (listening) {
        listening = false;
        sendWS("audio_stream:stop");
        updateSoundUI();
      } else {
        ensureAudioCtx();
        listening = true;
        sendWS("audio_stream:start");
        updateSoundUI();
      }
    });

    slider?.addEventListener("input", () => {
      const pct = parseInt(slider.value, 10);
      earphoneGain = pct / 100;
      if (volLabel) volLabel.textContent = `${pct}%`;
      slider.style.setProperty("--pct", `${pct}%`);
      if (gainNode && audioCtx) gainNode.gain.setValueAtTime(earphoneGain, audioCtx.currentTime);
    });
    slider?.style.setProperty("--pct", "70%");

    muteSwitch?.addEventListener("change", () => {
      vibrate(12);
      sendWS("audio_stream:mute_pc", { muted: muteSwitch.checked });
    });

    onMessage((event, data) => {
      if (event === "audio_stream:status" && data) {
        if (!data.active && listening) {
          listening = false;
          if (data.error) showToast(data.error, "error");
        } else if (data.active && audioCtx && data.sample_rate && audioCtx.sampleRate !== data.sample_rate) {
          try { audioCtx.close(); } catch (e) {}
          audioCtx = null;
          ensureAudioCtx();
        }
        updateSoundUI();
      }
      if (event === "audio_stream:mute_result" && data) {
        if (muteNote) {
          if (data.mute_note) { muteNote.textContent = data.mute_note; muteNote.classList.remove("hidden"); }
          else muteNote.classList.add("hidden");
        }
      }
      if (event === "volume:status" && data && muteSwitch) {
        muteSwitch.checked = !!data.muted;
      }
    });
  }

  function setupRoutines() {
    const listEl = document.getElementById("routines-list");
    const modal = document.getElementById("modal-add-routine");
    const btnOpenAdd = document.getElementById("btn-open-add-routine");
    const btnCancel = document.getElementById("btn-cancel-routine");
    const btnSave = document.getElementById("btn-save-routine");

    function renderRoutines(items) {
      if (!listEl) return;
      listEl.innerHTML = (items || []).map((r) => {
        const iconSvg = ICONS[r.icon] || ICONS.bolt;
        const btnCls = r.tone === "danger" ? "btn-pill-danger-soft" : "btn-pill-blue";
        return `
          <div class="card" style="padding: 14px 16px; display:flex; align-items:center; justify-content:space-between; gap:12px;">
            <div class="list-row-left">
              <span class="icon-circle">${iconSvg}</span>
              <div class="list-row-text">
                <div class="list-row-title bold">${escapeHtml(r.name)}</div>
                <div class="list-row-sub">${escapeHtml(r.subtitle || "")}</div>
              </div>
            </div>
            <div style="display:flex; gap:8px; align-items:center;">
              ${r.builtin ? "" : `<button class="btn-sm" style="color:var(--text-muted);" data-del-routine="${escapeHtml(r.id)}" aria-label="Delete routine">✕</button>`}
              <button class="${btnCls}" data-run-routine="${escapeHtml(r.id)}">Run</button>
            </div>
          </div>
        `;
      }).join("");

      listEl.querySelectorAll("[data-run-routine]").forEach((b) => {
        b.addEventListener("click", () => {
          vibrate(18);
          sendWS("routines:run", { id: b.dataset.runRoutine });
        });
      });

      listEl.querySelectorAll("[data-del-routine]").forEach((b) => {
        b.addEventListener("click", () => {
          if (confirm("Delete this routine?")) {
            sendWS("routines:delete", { id: b.dataset.delRoutine });
          }
        });
      });
    }

    btnOpenAdd?.addEventListener("click", () => modal?.classList.remove("hidden"));
    btnCancel?.addEventListener("click", () => modal?.classList.add("hidden"));
    btnSave?.addEventListener("click", () => {
      const name = document.getElementById("routine-name-input").value.trim();
      const subtitle = document.getElementById("routine-sub-input").value.trim();
      const stepType = document.getElementById("routine-step-type").value;
      const target = document.getElementById("routine-step-target").value.trim();
      if (!name || !target) { showToast("Enter name and target", "error"); return; }
      sendWS("routines:save", {
        name,
        subtitle: subtitle || target,
        steps: [{ type: stepType, target: stepType === "brightness" || stepType === "volume" ? Number(target) : target }],
      });
      modal?.classList.add("hidden");
      document.getElementById("routine-name-input").value = "";
      document.getElementById("routine-sub-input").value = "";
      document.getElementById("routine-step-target").value = "";
    });

    onMessage((event, data) => {
      if (event === "navigate" && data.to === "routines") sendWS("routines:list");
      if (event === "routines:data" && data) renderRoutines(data.routines || []);
      if (event === "routines:run_result" && data) {
        showToast(data.message || "Routine ran", data.success ? "success" : "error");
        if (data.navigate_to) navigateTo(data.navigate_to);
      }
    });
  }

  function setupPrivateScreen() {
    const toggle = document.getElementById("toggle-private-screen");
    const sub = document.getElementById("private-toggle-sub");
    const pcVal = document.getElementById("private-pc-state");
    const btnAlt = document.getElementById("btn-private-alt");

    function render(st) {
      const active = !!st.active;
      if (toggle) toggle.checked = active;
      if (sub) sub.textContent = active ? "PC screen is black now" : "PC screen is visible";
      if (pcVal) pcVal.textContent = active ? "Black" : "Visible";
      if (btnAlt) btnAlt.textContent = active ? "Turn off private screen" : "Turn on private screen";
    }

    function setActive(val) {
      vibrate(18);
      sendWS(val ? "private_screen:enable" : "private_screen:disable");
    }

    toggle?.addEventListener("change", () => setActive(toggle.checked));
    btnAlt?.addEventListener("click", () => setActive(!state.privateScreen.active));

    onMessage((event, data) => {
      if (event === "navigate" && data.to === "private-screen") sendWS("private_screen:status");
      if (event === "private_screen:state" && data) {
        if (data.success === false && data.message) showToast(data.message, "error");
        render(data);
      }
    });
  }

  function setupAlerts() {
    const toggle = document.getElementById("toggle-alerts-phone");
    const listEl = document.getElementById("alerts-feed-list");
    const modalLogs = document.getElementById("modal-audit-logs");
    const logsBody = document.getElementById("audit-logs-body");

    function iconForCat(cat) {
      if (cat === "battery") return ICONS.battery;
      if (cat === "files") return ICONS.folder;
      if (cat === "guard" || cat === "camera") return ICONS.shield;
      if (cat === "update") return ICONS.update;
      return ICONS.lock;
    }

    function renderAlerts(st) {
      if (toggle) toggle.checked = !!st.enabled;
      if (!listEl) return;
      const items = st.alerts || [];
      if (!items.length) {
        listEl.innerHTML = `<div class="list-row"><span class="list-row-sub">No alerts today. Important events from your PC will appear here.</span></div>`;
        return;
      }
      listEl.innerHTML = items.map((a) => `
        <button class="list-row" data-alert-nav="${escapeHtml(a.target_screen || "home")}">
          <div class="list-row-left">
            <span class="icon-circle">${iconForCat(a.category)}</span>
            <div class="list-row-text">
              <div class="list-row-title bold">${escapeHtml(a.title)}</div>
              <div class="list-row-sub">${escapeHtml(a.time_str || "")}${a.detail ? ` · ${escapeHtml(a.detail)}` : ""}</div>
            </div>
          </div>
        </button>
      `).join("");
      listEl.querySelectorAll("[data-alert-nav]").forEach((b) => {
        b.addEventListener("click", () => {
          vibrate(10);
          navigateTo(b.dataset.alertNav || "home");
        });
      });
    }

    toggle?.addEventListener("change", () => {
      vibrate(10);
      sendWS("alerts:toggle", { enabled: toggle.checked });
    });

    document.getElementById("btn-open-audit-logs")?.addEventListener("click", () => {
      sendWS("security:logs");
      modalLogs?.classList.remove("hidden");
    });
    document.getElementById("btn-close-audit-logs")?.addEventListener("click", () => modalLogs?.classList.add("hidden"));
    document.getElementById("btn-clear-alerts")?.addEventListener("click", () => sendWS("alerts:clear"));

    onMessage((event, data) => {
      if (event === "navigate" && data.to === "alerts") sendWS("alerts:list");
      if (event === "alerts:data" && data) renderAlerts(data);
      if (event === "alerts:new") renderAlerts(state.alertsState);
      if (event === "security:logs_data" && data && logsBody) {
        const logs = data.logs || [];
        logsBody.innerHTML = logs.length
          ? logs.slice(0, 20).map((l) => `
              <div class="kv-row" style="padding:10px 0; flex-direction:column; align-items:flex-start; gap:2px;">
                <strong style="font-size:13px;">${escapeHtml(l.event_type || l.event)}</strong>
                <span style="font-size:12px; color:var(--text-secondary);">${escapeHtml(l.description || l.detail || "")} · ${escapeHtml(l.time_str || "")}</span>
              </div>`).join("")
          : `<p class="list-row-sub">No audit logs recorded yet.</p>`;
      }
    });
  }

  function setupMoreMyPCsAndUpdater() {
    const walkToggle = document.getElementById("toggle-secure-connection");
    walkToggle?.addEventListener("change", () => {
      vibrate(12);
      sendWS("settings:walkaway_lock", { enabled: walkToggle.checked });
    });

    // My PCs (Current PC + Paired Devices)
    document.getElementById("btn-switch-pc")?.addEventListener("click", () => {
      clearSession();
      try { state.ws?.close(); } catch (e) {}
      state.history = [];
      navigateTo("connect", false);
    });
    document.getElementById("btn-disconnect-all-devices")?.addEventListener("click", () => {
      if (confirm("Disconnect all paired devices from this PC?")) sendWS("devices:revoke_all");
    });

    // Quick Apps Modal
    const quickModal = document.getElementById("modal-quick-apps");
    document.getElementById("btn-close-quick-apps")?.addEventListener("click", () => quickModal?.classList.add("hidden"));

    // Software Update screen (21)
    const upHeroTitle = document.getElementById("update-hero-title");
    const upHeroSub = document.getElementById("update-hero-sub");
    const upNotesCard = document.getElementById("update-notes-card");
    const upNotesBody = document.getElementById("update-notes-body");
    const upProgCard = document.getElementById("update-progress-card");
    const upProgTitle = document.getElementById("update-progress-title");
    const upProgPct = document.getElementById("update-progress-pct");
    const upProgBar = document.getElementById("update-progress-bar");
    const upProgMsg = document.getElementById("update-progress-msg");
    const btnUpApply = document.getElementById("btn-update-apply");
    const btnUpCheck = document.getElementById("btn-update-check");
    const moreUpBadge = document.getElementById("more-update-badge");

    function renderUpdater(info) {
      const cur = info.current_version || state.pcVersion || "3.0.0";
      const latest = info.latest_version || cur;
      const prog = info.progress || {};
      if (moreUpBadge) {
        moreUpBadge.textContent = info.has_update ? `${latest} ready` : `v${cur}`;
        moreUpBadge.style.color = info.has_update ? "var(--blue)" : "var(--text-secondary)";
      }

      if (upHeroTitle) upHeroTitle.textContent = `EasyConnect v${cur}`;
      if (upHeroSub) {
        if (info.has_update) upHeroSub.textContent = `Update available: ${latest}${info.asset_size_mb ? ` (${info.asset_size_mb} MB)` : ""}`;
        else if (info.error) upHeroSub.textContent = `Checked offline / rate limited`;
        else upHeroSub.textContent = "Your PC agent is up to date";
      }

      if (info.release_notes && upNotesCard && upNotesBody) {
        upNotesCard.classList.remove("hidden");
        upNotesBody.textContent = info.release_notes;
      } else {
        upNotesCard?.classList.add("hidden");
      }

      const busy = prog.status === "starting" || prog.status === "downloading" || prog.status === "installing";
      if (prog.status && prog.status !== "idle") {
        upProgCard?.classList.remove("hidden");
        if (upProgTitle) upProgTitle.textContent = prog.status === "error" ? "Update notice" : (prog.status === "installing" ? "Restarting PC agent..." : "Downloading update");
        if (upProgPct) upProgPct.textContent = prog.status === "error" ? "" : `${prog.percent || 0}%`;
        if (upProgBar) upProgBar.style.width = `${prog.percent || 0}%`;
        if (upProgMsg) upProgMsg.textContent = prog.message || "";
      } else {
        upProgCard?.classList.add("hidden");
      }

      if (btnUpApply) {
        btnUpApply.classList.toggle("hidden", !info.has_update && !busy);
        btnUpApply.disabled = busy;
        btnUpApply.textContent = busy ? "Updating PC..." : (info.is_frozen ? `Install ${latest} & restart` : `Update PC (${latest})`);
      }
    }

    btnUpCheck?.addEventListener("click", () => {
      vibrate(12);
      btnUpCheck.disabled = true;
      btnUpCheck.textContent = "Checking...";
      sendWS("update:check");
      setTimeout(() => { btnUpCheck.disabled = false; btnUpCheck.textContent = "Check for updates"; }, 2500);
    });

    btnUpApply?.addEventListener("click", () => {
      vibrate(18);
      sendWS("update:apply");
    });

    onMessage((event, data) => {
      if (event === "security:settings" && data && walkToggle) walkToggle.checked = !!data.walkaway_enabled;
      if (event === "settings:walkaway_status" && data && walkToggle) walkToggle.checked = !!data.enabled;

      if (event === "navigate") {
        if (data.to === "my-pcs") {
          document.getElementById("mypcs-current-name").textContent = state.pcName;
          document.getElementById("mypcs-current-sub").textContent = `${state.pcOS} · EasyConnect v${state.pcVersion}`;
          sendWS("devices:list");
        }
        if (data.to === "software-update") renderUpdater(state.updateInfo);
        if (data.to === "more") renderUpdater(state.updateInfo);
      }

      if (event === "devices:list_data" && data) {
        const wrap = document.getElementById("paired-devices-list");
        if (!wrap) return;
        const devs = data.devices || [];
        wrap.innerHTML = devs.length
          ? devs.map((d) => `
              <div class="list-row">
                <div class="list-row-left">
                  <span class="status-dot ${d.is_online ? "" : "offline"}"></span>
                  <div class="list-row-text">
                    <div class="list-row-title bold">${escapeHtml(d.name)}</div>
                    <div class="list-row-sub">${escapeHtml(d.ip || "")} · ${escapeHtml(d.last_seen_str || "")}</div>
                  </div>
                </div>
                <button class="btn-pill-danger-soft" data-revoke-dev="${escapeHtml(d.device_id)}">Revoke</button>
              </div>`).join("")
          : `<div class="list-row"><span class="list-row-sub">No paired devices</span></div>`;
        wrap.querySelectorAll("[data-revoke-dev]").forEach((b) => {
          b.addEventListener("click", () => {
            if (confirm("Revoke this device?")) sendWS("devices:revoke", { device_id: b.dataset.revokeDev });
          });
        });
      }
      if (event === "devices:revoked") sendWS("devices:list");
      if (event === "devices:all_revoked") { clearSession(); window.location.reload(); }

      if (event === "app:list_data" && data) {
        const qaGrid = document.getElementById("quick-apps-grid");
        if (qaGrid) {
          qaGrid.innerHTML = (data.apps || []).map((a) => `
            <button class="shortcut-card" data-launch-app="${escapeHtml(a.key)}">${escapeHtml(a.name)}</button>
          `).join("");
          qaGrid.querySelectorAll("[data-launch-app]").forEach((b) => {
            b.addEventListener("click", () => {
              vibrate(12);
              sendWS("app:launch", { app_key: b.dataset.launchApp });
              quickModal?.classList.add("hidden");
            });
          });
        }
      }
      if (event === "app:launch_result" && data) showToast(data.message || "App launched");

      if (event === "system:update_info") {
        btnUpCheck.disabled = false;
        btnUpCheck.textContent = "Check for updates";
        renderUpdater(state.updateInfo);
      }
      if (event === "system:update_progress") renderUpdater(state.updateInfo);
      if (event === "system:update_result" && data) {
        if (data.source_mode && data.html_url) {
          const link = document.getElementById("update-release-link");
          if (link) { link.href = data.html_url; link.classList.remove("hidden"); }
        }
        showToast(data.message, data.success ? "success" : "info");
      }
    });

    document.getElementById("btn-open-quick-apps")?.addEventListener("click", () => quickModal?.classList.remove("hidden"));
  }

  function setupMediaServerAndVoice() {
    let mediaCat = "all";
    let mediaItems = [];
    let activeItem = null;
    const grid = document.getElementById("media-server-grid");
    const counts = document.getElementById("media-server-counts");
    const playerModal = document.getElementById("modal-media-player");
    const videoEl = document.getElementById("ms-video");
    const audioEl = document.getElementById("ms-audio");
    const imgEl = document.getElementById("ms-img");

    async function loadMedia() {
      if (!grid) return;
      grid.innerHTML = `<p class="list-row-sub" style="grid-column:1/-1; padding:20px 0; text-align:center;">Scanning PC media folders...</p>`;
      try {
        const q = new URLSearchParams({ category: mediaCat, token: state.sessionToken });
        const res = await fetch(`/api/media/library?${q.toString()}`, { headers: { "X-Session-Token": state.sessionToken } });
        const data = await res.json();
        mediaItems = data.items || [];
        if (counts && data.counts) counts.textContent = `${data.counts.video || 0} Videos · ${data.counts.audio || 0} Audio · ${data.counts.image || 0} Photos`;
        renderMedia(document.getElementById("media-server-search")?.value?.toLowerCase() || "");
      } catch (e) {
        grid.innerHTML = `<p class="list-row-sub" style="grid-column:1/-1;">Unable to load PC Media Server.</p>`;
      }
    }

    function renderMedia(filter) {
      if (!grid) return;
      const items = filter ? mediaItems.filter((i) => i.name.toLowerCase().includes(filter)) : mediaItems;
      if (!items.length) {
        grid.innerHTML = `<p class="list-row-sub" style="grid-column:1/-1; padding:20px 0; text-align:center;">No matching media files found.</p>`;
        return;
      }
      grid.innerHTML = items.slice(0, 60).map((it) => {
        const thumb = `/api/media/thumbnail?path=${encodeURIComponent(it.path)}&token=${encodeURIComponent(state.sessionToken)}`;
        return `
          <button class="media-item-card" data-media-id="${escapeHtml(it.id)}">
            <div class="media-thumb-box">
              <img src="${thumb}" alt="" loading="lazy" onerror="this.style.display='none'">
            </div>
            <div style="padding:10px;">
              <div class="list-row-title bold" style="font-size:13.5px;">${escapeHtml(it.title || it.name)}</div>
              <div class="list-row-sub" style="font-size:11.5px;">${escapeHtml(it.ext)} · ${escapeHtml(it.size_formatted)}</div>
            </div>
          </button>`;
      }).join("");
      grid.querySelectorAll("[data-media-id]").forEach((b) => {
        b.addEventListener("click", () => {
          activeItem = mediaItems.find((x) => x.id === b.dataset.mediaId);
          if (!activeItem) return;
          const url = `/api/media/stream?path=${encodeURIComponent(activeItem.path)}&token=${encodeURIComponent(state.sessionToken)}`;
          document.getElementById("ms-player-title").textContent = activeItem.name;
          document.getElementById("ms-download-link").href = url;
          videoEl.classList.add("hidden"); audioEl.classList.add("hidden"); imgEl.classList.add("hidden");
          videoEl.pause(); audioEl.pause();
          if (activeItem.type === "video") { videoEl.src = url; videoEl.classList.remove("hidden"); videoEl.play().catch(() => {}); }
          else if (activeItem.type === "audio") { audioEl.src = url; audioEl.classList.remove("hidden"); audioEl.play().catch(() => {}); }
          else { imgEl.src = url; imgEl.classList.remove("hidden"); }
          playerModal?.classList.remove("hidden");
        });
      });
    }

    document.querySelectorAll("[data-media-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("[data-media-cat]").forEach((x) => x.classList.remove("active"));
        btn.classList.add("active");
        mediaCat = btn.dataset.mediaCat;
        loadMedia();
      });
    });
    document.getElementById("media-server-search")?.addEventListener("input", (e) => renderMedia(e.target.value.toLowerCase()));
    document.getElementById("btn-ms-refresh")?.addEventListener("click", loadMedia);
    document.getElementById("btn-ms-close")?.addEventListener("click", () => {
      videoEl.pause(); audioEl.pause(); videoEl.src = ""; audioEl.src = "";
      playerModal?.classList.add("hidden");
    });
    document.getElementById("btn-ms-play-pc")?.addEventListener("click", async () => {
      if (!activeItem) return;
      const res = await fetch("/api/media/play_pc", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Session-Token": state.sessionToken },
        body: JSON.stringify({ path: activeItem.path }),
      });
      const j = await res.json();
      showToast(j.success ? `Playing ${j.filename} on PC` : (j.error || "Failed"));
    });

    // Voice modal
    const voiceModal = document.getElementById("modal-voice");
    const voiceStatus = document.getElementById("voice-status");
    const voiceTranscript = document.getElementById("voice-transcript");
    const btnVoiceListen = document.getElementById("btn-voice-listen");
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    let rec = null;
    let listening = false;

    function stopVoice() {
      listening = false;
      try { rec?.stop(); } catch (e) {}
      if (btnVoiceListen) btnVoiceListen.textContent = "Start listening";
    }

    document.getElementById("btn-open-voice")?.addEventListener("click", () => {
      voiceModal?.classList.remove("hidden");
      if (!window.isSecureContext || !SR) {
        if (voiceStatus) voiceStatus.textContent = "Browser mic requires HTTPS or localhost";
        if (voiceTranscript) voiceTranscript.textContent = "On local Wi-Fi HTTP, open Keyboard and tap your phone keyboard's built-in microphone button to dictate directly into your PC.";
      }
    });
    document.getElementById("btn-close-voice")?.addEventListener("click", () => { stopVoice(); voiceModal?.classList.add("hidden"); });

    btnVoiceListen?.addEventListener("click", () => {
      if (!SR || !window.isSecureContext) {
        voiceModal?.classList.add("hidden");
        navigateTo("keyboard");
        return;
      }
      if (listening) { stopVoice(); return; }
      rec = new SR();
      rec.lang = "en-IN";
      rec.interimResults = true;
      rec.onstart = () => { listening = true; btnVoiceListen.textContent = "Stop listening"; voiceStatus.textContent = "Listening..."; };
      rec.onresult = (ev) => {
        let fin = "", inter = "";
        for (let i = ev.resultIndex; i < ev.results.length; i++) {
          if (ev.results[i].isFinal) fin += ev.results[i][0].transcript;
          else inter += ev.results[i][0].transcript;
        }
        voiceTranscript.textContent = fin || inter;
        if (fin) {
          const low = fin.toLowerCase();
          if (low.includes("lock")) sendWS("system:action", { action: "lock" });
          else if (low.includes("mute")) sendWS("keyboard:shortcut", { shortcut: "volume_mute" });
          else sendWS("keyboard:type", { text: fin.trim() + " " });
        }
      };
      rec.onerror = () => { voiceStatus.textContent = "Mic blocked on HTTP — use Keyboard mic"; stopVoice(); };
      rec.onend = () => stopVoice();
      rec.start();
    });

    onMessage((event, data) => {
      if (event === "navigate" && data.to === "media-server") loadMedia();
    });
  }

  window.addEventListener("DOMContentLoaded", () => {
    setupAppRemotes();
    setupPCHealth();
    setupGuardMode();
    setupPCSound();
    setupRoutines();
    setupPrivateScreen();
    setupAlerts();
    setupMoreMyPCsAndUpdater();
    setupMediaServerAndVoice();
    window.EC.initSession();
  });
})();
