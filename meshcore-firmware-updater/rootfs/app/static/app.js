(() => {
  const $ = (id) => document.getElementById(id);

  const state = {
    source: "official",
    catalog: null,
    custom: null,
    upload: null,
  };

  const logEl = $("log");
  const statusEl = $("status");

  function log(line) {
    logEl.textContent += line.endsWith("\n") ? line : `${line}\n`;
    logEl.scrollTop = logEl.scrollHeight;
  }

  function setStatus(text) {
    statusEl.textContent = text;
  }

  function apiUrl(path) {
    // Relative URLs work under HA ingress prefixes
    return path.replace(/^\//, "");
  }

  async function fetchJson(path, options) {
    const res = await fetch(apiUrl(path), options);
    if (!res.ok) {
      let detail = res.statusText;
      try {
        const body = await res.json();
        detail = body.detail || JSON.stringify(body);
      } catch (_) { /* ignore */ }
      throw new Error(detail);
    }
    return res.json();
  }

  function syncPauseUi() {
    const auto = $("auto-pause").checked;
    $("manual-pause-wrap").classList.toggle("hidden", auto);
    if (auto) $("confirm-pause").checked = false;
  }

  async function loadMeshcoreStatus() {
    const el = $("meshcore-status");
    try {
      const data = await fetchJson("api/meshcore/status");
      if (!data.ha_available) {
        el.textContent = data.message || "Home Assistant API not available.";
        return;
      }
      if (!data.ok) {
        el.textContent = `MeshCore status error: ${data.message}`;
        return;
      }
      const enabled = (data.entries || []).filter((e) => !e.disabled_by);
      const disabled = (data.entries || []).filter((e) => e.disabled_by);
      el.textContent =
        `${data.entries.length} MeshCore entry(ies): ${enabled.length} enabled, ${disabled.length} disabled.`;
    } catch (e) {
      el.textContent = `Could not query MeshCore: ${e.message}`;
    }
  }

  async function loadPorts() {
    const data = await fetchJson("api/ports");
    const sel = $("port");
    const prev = sel.value;
    sel.innerHTML = "";
    if (!data.ports.length) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "No serial ports found";
      sel.appendChild(opt);
      return;
    }
    for (const p of data.ports) {
      const opt = document.createElement("option");
      opt.value = p.device;
      opt.textContent = p.by_id
        ? `${p.description}`
        : `${p.device} — ${p.description}`;
      sel.appendChild(opt);
    }
    if (prev) sel.value = prev;
  }

  function currentManufacturer() {
    const name = $("manufacturer").value;
    return (state.catalog?.manufacturers || []).find((m) => m.name === name);
  }

  function currentDevice() {
    const m = currentManufacturer();
    const id = $("device").value;
    return (m?.devices || []).find((d) => d.id === id);
  }

  function currentVersion() {
    const d = currentDevice();
    const tag = $("version").value;
    return (d?.versions || []).find((v) => v.tag === tag);
  }

  function currentCustomVersion() {
    const tag = $("custom-version").value;
    return (state.custom?.device?.versions || []).find((v) => v.tag === tag);
  }

  function fillManufacturers() {
    const sel = $("manufacturer");
    sel.innerHTML = "";
    for (const m of state.catalog.manufacturers) {
      const opt = document.createElement("option");
      opt.value = m.name;
      opt.textContent = `${m.name} (${m.devices.length})`;
      sel.appendChild(opt);
    }
    // Prefer Heltec when present
    const heltec = state.catalog.manufacturers.find((m) => m.name === "Heltec");
    if (heltec) sel.value = heltec.name;
    fillDevices();
  }

  function fillDevices() {
    const m = currentManufacturer();
    const sel = $("device");
    sel.innerHTML = "";
    for (const d of m?.devices || []) {
      const opt = document.createElement("option");
      opt.value = d.id;
      opt.textContent = d.name;
      sel.appendChild(opt);
    }
    // Prefer Heltec V4 OLED if present
    const prefer = (m?.devices || []).find((d) => d.id === "heltec_v4");
    if (prefer) sel.value = prefer.id;
    fillVersions();
  }

  function fillVersions() {
    const d = currentDevice();
    const sel = $("version");
    sel.innerHTML = "";
    for (const v of d?.versions || []) {
      const opt = document.createElement("option");
      opt.value = v.tag;
      opt.textContent = v.label || v.tag;
      sel.appendChild(opt);
    }
    fillAssets();
    updateDeviceMeta();
  }

  function fillAssets() {
    const v = currentVersion();
    const sel = $("asset");
    sel.innerHTML = "";
    const assets = [...(v?.assets || [])].sort((a, b) => {
      const rank = (x) => {
        if (x.kind === "update" && x.flashable) return 0;
        if (x.kind === "merged" && x.flashable) return 1;
        if (x.kind === "dfu_zip" && x.flashable) return 2;
        if (x.flashable) return 3;
        return 9;
      };
      return rank(a) - rank(b) || a.name.localeCompare(b.name);
    });
    for (const a of assets) {
      const opt = document.createElement("option");
      opt.value = a.name;
      const sizeKb = Math.round((a.size || 0) / 1024);
      const flag = a.flashable ? "" : " [manual/limited]";
      opt.textContent = `${a.kind}: ${a.name} (${sizeKb} KiB)${flag}`;
      sel.appendChild(opt);
    }
  }

  function updateDeviceMeta() {
    const d = currentDevice();
    const el = $("device-meta");
    if (!d) {
      el.textContent = "";
      return;
    }
    el.textContent = `Chip: ${d.chip} · Method: ${d.flash_method} · App offset: ${d.app_offset} · Merged: ${d.merged_offset}${d.notes ? ` · ${d.notes}` : ""}`;
  }

  function fillCustomVersions() {
    const sel = $("custom-version");
    sel.innerHTML = "";
    const versions = state.custom?.device?.versions || [];
    if (!versions.length) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "No custom versions found";
      sel.appendChild(opt);
      fillCustomAssets();
      return;
    }
    for (const v of versions) {
      const opt = document.createElement("option");
      opt.value = v.tag;
      opt.textContent = v.label || v.tag;
      sel.appendChild(opt);
    }
    fillCustomAssets();
  }

  function fillCustomAssets() {
    const v = currentCustomVersion();
    const sel = $("custom-asset");
    sel.innerHTML = "";
    const assets = [...(v?.assets || [])].sort((a, b) => {
      const rank = (x) => {
        if (x.kind === "update" && x.flashable) return 0;
        if (x.kind === "merged" && x.flashable) return 1;
        if (x.flashable) return 3;
        return 9;
      };
      return rank(a) - rank(b) || a.name.localeCompare(b.name);
    });
    if (!assets.length) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "No assets";
      sel.appendChild(opt);
      return;
    }
    for (const a of assets) {
      const opt = document.createElement("option");
      opt.value = a.name;
      const sizeKb = Math.round((a.size || 0) / 1024);
      opt.textContent = `${a.kind}: ${a.name} (${sizeKb} KiB)`;
      sel.appendChild(opt);
    }
  }

  function updateCustomMeta() {
    const d = state.custom?.device;
    const el = $("custom-meta");
    if (!d) {
      el.textContent = "";
      return;
    }
    el.textContent = `Chip: ${d.chip} · Method: ${d.flash_method} · App offset: ${d.app_offset} · ${d.notes || ""}`;
  }

  async function loadCatalog(refresh = false) {
    setStatus(refresh ? "Refreshing catalog…" : "Loading catalog…");
    const q = refresh ? "api/catalog?refresh=true" : "api/catalog";
    state.catalog = await fetchJson(q);
    $("catalog-stats").textContent =
      `${state.catalog.manufacturer_count} manufacturers · ${state.catalog.device_count} devices · ${state.catalog.filter}`;
    fillManufacturers();
    setStatus("Catalog ready.");
  }

  async function loadCustomCatalog(refresh = false) {
    setStatus(refresh ? "Refreshing custom channel…" : "Loading custom channel…");
    const q = refresh ? "api/catalog/custom?refresh=true" : "api/catalog/custom";
    state.custom = await fetchJson(q);
    const d = state.custom.device;
    if (d?.name) $("custom-device").value = d.name;
    updateCustomMeta();
    fillCustomVersions();
    const bits = [
      state.custom.configured ? `repo ${state.custom.repo}` : "repo not configured",
      `${state.custom.version_count || 0} version(s)`,
      `${state.custom.asset_count || 0} asset(s)`,
      state.custom.filter || "",
    ];
    $("custom-stats").textContent = bits.filter(Boolean).join(" · ");
    if (state.custom.message) {
      setStatus(state.custom.message);
    } else {
      setStatus("Custom channel ready.");
    }
  }

  function setSource(source) {
    state.source = source;
    document.querySelectorAll(".tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.source === source);
    });
    $("official-pane").classList.toggle("hidden", source !== "official");
    $("custom-pane").classList.toggle("hidden", source !== "custom");
    $("upload-pane").classList.toggle("hidden", source !== "upload");
    if (source === "custom" && !state.custom) {
      loadCustomCatalog().catch((e) => setStatus(e.message));
    }
  }

  async function onUpload(file) {
    if (!file) return;
    setStatus("Uploading…");
    const body = new FormData();
    body.append("file", file);
    const res = await fetch(apiUrl("api/upload"), { method: "POST", body });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || res.statusText);
    }
    state.upload = await res.json();
    const m = state.upload.meta;
    const p = state.upload.plan;
    $("upload-meta").textContent =
      `${file.name} · ${state.upload.size} bytes · ${m.manufacturer} / ${m.display_name} · ${m.chip} / ${m.flash_method}` +
      (p.ok ? ` · flashable @ ${p.offset || p.kind}` : ` · NOT auto-flashable: ${p.notes}`);
    setStatus("Upload ready.");
  }

  function wsUrl(path) {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const base = location.pathname.replace(/\/?$/, "/");
    return `${proto}//${location.host}${base}${path.replace(/^\//, "")}`;
  }

  function buildPayload({ forceContinue = false } = {}) {
    const port = $("port").value;
    if (!port) throw new Error("Select a serial port.");
    const autoPause = $("auto-pause").checked;
    if (!autoPause && !$("confirm-pause").checked) {
      throw new Error("Confirm MeshCore is paused, or enable automatic pause.");
    }
    if (!$("confirm-antenna").checked) throw new Error("Confirm antenna is attached.");

    const erase = $("erase").checked;
    const offset = $("offset").value.trim() || null;
    const payload = {
      port,
      source: state.source,
      erase,
      offset_override: offset,
      auto_pause_meshcore: autoPause,
      force_continue_without_pause: forceContinue,
      confirm_pause_meshcore: autoPause || $("confirm-pause").checked,
      confirm_antenna: true,
      confirm_identity_risk: $("confirm-identity").checked,
    };

    if (state.source === "official") {
      const asset = $("asset").value;
      if (!asset) throw new Error("Select an image asset.");
      payload.manufacturer = $("manufacturer").value;
      payload.device_id = $("device").value;
      payload.tag = $("version").value;
      payload.asset_name = asset;
      if ((asset.includes("merged") || erase) && !payload.confirm_identity_risk) {
        throw new Error("Confirm identity risk for merged image or erase.");
      }
    } else if (state.source === "custom") {
      const asset = $("custom-asset").value;
      if (!asset) throw new Error("Select a custom HA Display image.");
      payload.manufacturer = "Heltec";
      payload.device_id = state.custom?.device?.id || "heltec_v4";
      payload.tag = $("custom-version").value;
      payload.asset_name = asset;
      if ((asset.includes("merged") || erase) && !payload.confirm_identity_risk) {
        throw new Error("Confirm identity risk for merged image or erase.");
      }
    } else {
      if (!state.upload?.path) throw new Error("Upload a firmware file first.");
      payload.upload_path = state.upload.path;
      if ((state.upload.plan?.identity_risk || erase) && !payload.confirm_identity_risk) {
        throw new Error("Confirm identity risk for this image/erase.");
      }
    }
    return payload;
  }

  function runFlashWs(payload) {
    return new Promise((resolve, reject) => {
      const ws = new WebSocket(wsUrl("api/flash"));
      let settled = false;
      let pauseFailed = null;

      const finish = (result) => {
        if (settled) return;
        settled = true;
        resolve(result);
      };

      ws.onopen = () => ws.send(JSON.stringify(payload));
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === "log") {
          log(msg.line);
        } else if (msg.type === "status") {
          setStatus(msg.message);
          log(`[status] ${msg.message}\n`);
        } else if (msg.type === "pause_failed") {
          pauseFailed = msg;
          log(`[pause_failed] ${msg.message}\n`);
        } else if (msg.type === "error") {
          log(`[error] ${msg.message}\n`);
          setStatus(msg.message);
        } else if (msg.type === "done") {
          setStatus(msg.ok ? "Flash finished." : "Flash failed.");
          finish({ ...msg, pauseFailed });
        }
      };
      ws.onerror = () => {
        if (!settled) reject(new Error("WebSocket error"));
      };
      ws.onclose = () => finish({ ok: false, pauseFailed });
    });
  }

  async function startFlash() {
    let payload = buildPayload();
    logEl.textContent = "";
    setStatus(payload.auto_pause_meshcore ? "Stopping MeshCore…" : "Flashing…");
    $("flash").disabled = true;

    let result = await runFlashWs(payload);
    if (
      result.pauseFailed &&
      result.pauseFailed.can_force &&
      !payload.force_continue_without_pause &&
      !result.ok
    ) {
      const proceed = window.confirm(
        `Could not automatically pause MeshCore:\n\n${result.pauseFailed.message}\n\n` +
          "Force continue and flash anyway? The serial port may still be busy."
      );
      if (proceed) {
        log("[ui] User confirmed force continue without pause.\n");
        payload = buildPayload({ forceContinue: true });
        setStatus("Flashing (force continue)…");
        result = await runFlashWs(payload);
      }
    }
    await loadMeshcoreStatus();
    return result;
  }

  // Events
  $("refresh-ports").addEventListener("click", () => {
    loadPorts().catch((e) => setStatus(e.message));
  });
  $("refresh-catalog").addEventListener("click", () => {
    loadCatalog(true).catch((e) => setStatus(e.message));
  });
  $("refresh-custom").addEventListener("click", () => {
    loadCustomCatalog(true).catch((e) => setStatus(e.message));
  });
  $("manufacturer").addEventListener("change", fillDevices);
  $("device").addEventListener("change", fillVersions);
  $("version").addEventListener("change", fillAssets);
  $("custom-version").addEventListener("change", fillCustomAssets);
  $("auto-pause").addEventListener("change", syncPauseUi);
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => setSource(btn.dataset.source));
  });
  $("file").addEventListener("change", (ev) => {
    const file = ev.target.files?.[0];
    onUpload(file).catch((e) => setStatus(e.message));
  });
  $("flash").addEventListener("click", () => {
    startFlash()
      .catch((e) => {
        setStatus(e.message);
        log(`[error] ${e.message}\n`);
      })
      .finally(() => {
        $("flash").disabled = false;
      });
  });

  // Init
  syncPauseUi();
  Promise.all([loadPorts(), loadCatalog(), loadCustomCatalog(), loadMeshcoreStatus()])
    .then(() => setStatus("Ready."))
    .catch((e) => setStatus(e.message));
})();
