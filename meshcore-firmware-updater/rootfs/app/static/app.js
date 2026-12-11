(() => {
  const $ = (id) => document.getElementById(id);

  const state = {
    source: "official",
    catalog: null,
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

  function fillManufacturers() {
    const sel = $("manufacturer");
    sel.innerHTML = "";
    for (const m of state.catalog.manufacturers) {
      const opt = document.createElement("option");
      opt.value = m.name;
      opt.textContent = `${m.name} (${m.devices.length})`;
      sel.appendChild(opt);
    }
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
      // Prefer flashable update .bin, then merged, then zip, then others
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

  async function loadCatalog(refresh = false) {
    setStatus(refresh ? "Refreshing catalog…" : "Loading catalog…");
    const q = refresh ? "api/catalog?refresh=true" : "api/catalog";
    state.catalog = await fetchJson(q);
    $("catalog-stats").textContent =
      `${state.catalog.manufacturer_count} manufacturers · ${state.catalog.device_count} devices · ${state.catalog.filter}`;
    fillManufacturers();
    setStatus("Catalog ready.");
  }

  function setSource(source) {
    state.source = source;
    document.querySelectorAll(".tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.source === source);
    });
    $("official-pane").classList.toggle("hidden", source !== "official");
    $("upload-pane").classList.toggle("hidden", source !== "upload");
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

  async function startFlash() {
    const port = $("port").value;
    if (!port) throw new Error("Select a serial port.");
    if (!$("confirm-pause").checked) throw new Error("Confirm MeshCore is paused.");
    if (!$("confirm-antenna").checked) throw new Error("Confirm antenna is attached.");

    const erase = $("erase").checked;
    const offset = $("offset").value.trim() || null;
    const payload = {
      port,
      source: state.source,
      erase,
      offset_override: offset,
      confirm_pause_meshcore: true,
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
    } else {
      if (!state.upload?.path) throw new Error("Upload a firmware file first.");
      payload.upload_path = state.upload.path;
      if ((state.upload.plan?.identity_risk || erase) && !payload.confirm_identity_risk) {
        throw new Error("Confirm identity risk for this image/erase.");
      }
    }

    logEl.textContent = "";
    setStatus("Flashing…");
    $("flash").disabled = true;

    await new Promise((resolve, reject) => {
      const ws = new WebSocket(wsUrl("api/flash"));
      ws.onopen = () => ws.send(JSON.stringify(payload));
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === "log") log(msg.line);
        else if (msg.type === "status") log(`[status] ${msg.message}\n`);
        else if (msg.type === "error") {
          log(`[error] ${msg.message}\n`);
          setStatus(msg.message);
        } else if (msg.type === "done") {
          setStatus(msg.ok ? "Flash finished." : "Flash failed.");
          resolve(msg);
        }
      };
      ws.onerror = () => reject(new Error("WebSocket error"));
      ws.onclose = () => resolve({ ok: false });
    });
  }

  // Events
  $("refresh-ports").addEventListener("click", () => {
    loadPorts().catch((e) => setStatus(e.message));
  });
  $("refresh-catalog").addEventListener("click", () => {
    loadCatalog(true).catch((e) => setStatus(e.message));
  });
  $("manufacturer").addEventListener("change", fillDevices);
  $("device").addEventListener("change", fillVersions);
  $("version").addEventListener("change", fillAssets);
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
  Promise.all([loadPorts(), loadCatalog()])
    .then(() => setStatus("Ready."))
    .catch((e) => setStatus(e.message));
})();
