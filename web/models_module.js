(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);

  const state = {
    activeSubTab: "image",
    initialized: false,
    hfPollTimer: null,
    platoPollTimer: null,
    iePollTimer: null,
    vmPollTimer: null,
    lastCatalog: null,
    lastPlato: null,
  };

  function isDe() {
    const l = (localStorage.getItem("tAStudio.language") || document.documentElement.lang || "en").toLowerCase();
    return l.startsWith("de");
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showRestartBanner(msgDe, msgEn) {
    const banner = $("mmRestartBanner");
    const textEl = $("mmRestartText");
    if (!banner) return;
    if (textEl) {
      textEl.textContent = isDe()
        ? (msgDe || "⚠️ ComfyUI-Neustart erforderlich, damit neue Modelle/Nodes geladen werden.")
        : (msgEn || "⚠️ ComfyUI restart required so newly downloaded models/nodes are loaded.");
    }
    banner.style.display = "flex";
  }

  function roleRank(role) {
    const r = String(role || "").toLowerCase();
    if (r === "model" || r === "diffusion_model" || r === "checkpoint" || r === "unet") return 1;
    if (r === "text_encoder" || r === "clip") return 2;
    if (r === "vae") return 3;
    if (r === "lora") return 4;
    return 5;
  }

  function roleLabel(role) {
    const de = isDe();
    const r = String(role || "").toLowerCase();
    if (r === "model" || r === "diffusion_model" || r === "checkpoint" || r === "unet") return de ? "Model" : "Model";
    if (r === "text_encoder" || r === "clip") return "Text-Encoder";
    if (r === "vae") return "VAE";
    if (r === "lora") return "LoRA";
    return role || "File";
  }

  function setProgress(active, pct, statusText, statsText, showCancel = false, cancelKind = "") {
    const wrap = $("mmDownloadProgressWrap");
    const bar = $("mmDownloadProgressBar");
    const st = $("mmDownloadStatusText");
    const stats = $("mmDownloadStatsText");
    const btnCancel = $("mmBtnCancelDownload");
    if (!wrap) return;
    wrap.style.display = active || statusText ? "flex" : "none";
    if (bar) bar.style.width = `${Math.max(0, Math.min(100, pct || 0))}%`;
    if (st) st.textContent = statusText || "";
    if (stats) stats.textContent = statsText || "";
    if (btnCancel) {
      btnCancel.style.display = active && showCancel ? "inline-flex" : "none";
      btnCancel.dataset.cancelKind = cancelKind;
    }
  }

  // ---------------------------------------------------------------------------
  // Plato's Keys & Custom Nodes Helper
  // ---------------------------------------------------------------------------
  async function fetchPlatoKeys() {
    try {
      const res = await fetch("/api/plato_keys");
      if (!res.ok) return null;
      const data = await res.json();
      state.lastPlato = data;
      return data;
    } catch (_) {
      return null;
    }
  }

  async function downloadPlatoKey(keyId, btnEl) {
    if (!keyId) return;
    const de = isDe();
    if (btnEl) btnEl.disabled = true;
    try {
      const res = await fetch("/api/plato_keys/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: keyId }),
      });
      const data = await res.json();
      if (!res.ok) {
        setProgress(false, 0, `✖ ${data.error || "Download error"}`, "");
        if (btnEl) btnEl.disabled = false;
        return;
      }
      if (state.platoPollTimer) clearInterval(state.platoPollTimer);
      state.platoPollTimer = setInterval(async () => {
        try {
          const sr = await fetch("/api/plato_keys/download_status");
          const st = await sr.json();
          if (st.status === "running") {
            const pct = st.total_bytes > 0 ? Math.round((st.downloaded_bytes / st.total_bytes) * 100) : 0;
            const mbDone = (st.downloaded_bytes / (1024 * 1024)).toFixed(1);
            const mbTot = st.total_bytes > 0 ? (st.total_bytes / (1024 * 1024)).toFixed(1) : "?";
            setProgress(true, pct, `${de ? "Lade Plato's Key" : "Downloading Plato's Key"}: ${st.filename || keyId}`, `${mbDone} / ${mbTot} MB (${pct}%)`);
          } else {
            clearInterval(state.platoPollTimer);
            state.platoPollTimer = null;
            if (btnEl) btnEl.disabled = false;
            if (st.status === "done") {
              setProgress(false, 100, `✓ ${de ? "Plato's Key heruntergeladen!" : "Plato's Key downloaded!"}`, "100%");
              showRestartBanner();
              if (typeof window.refreshPlatoKeysFromComfy === "function") {
                await window.refreshPlatoKeysFromComfy();
              }
              renderActiveSubTab();
            } else {
              setProgress(false, 0, `✖ ${st.error || "Download failed"}`, "");
            }
          }
        } catch (_) {}
      }, 450);
    } catch (e) {
      if (btnEl) btnEl.disabled = false;
      setProgress(false, 0, `✖ ${e.message || e}`, "");
    }
  }

  function renderPlatoSectionHtml(packFilter, titleText, nodeInfo) {
    const de = isDe();
    const plato = state.lastPlato || {};
    const catalog = Array.isArray(plato.catalog) ? plato.catalog.filter((c) => c.pack === packFilter) : [];
    const nodeInstalled = packFilter === "h3" ? Boolean(plato.h3_installed) : Boolean(plato.nynxz_installed);

    const rowsHtml = catalog.length
      ? catalog.map((it) => {
          const actionHtml = it.installed
            ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
            : `<button type="button" class="btn-action mm-plato-dl-btn" data-key-id="${escapeHtml(it.id)}" style="padding:4px 10px; font-size:11.5px;">⬇ ${de ? "Herunterladen" : "Download"}</button>`;
          return `
            <div class="mm-item-row ${it.installed ? "is-installed" : ""}">
              <div class="mm-item-main">
                <span class="mm-role-tag mm-role-key">Plato's Key</span>
                <span class="mm-item-label">${escapeHtml(it.label)}</span>
              </div>
              <div class="mm-item-meta">
                <span class="mm-subdir-tag">${escapeHtml(it.target_subdir || "")}</span>
                ${actionHtml}
              </div>
            </div>
          `;
        }).join("")
      : `<div style="font-size:12px; color:var(--mute); padding:8px;">${de ? "Katalog nicht verfügbar (ComfyUI prüfen)." : "Catalog unavailable."}</div>`;

    const nodeBadge = nodeInstalled
      ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
      : `<button type="button" class="btn-action mm-node-install-btn" data-node-id="${escapeHtml(nodeInfo.id)}" style="padding:4px 10px; font-size:11.5px;">📥 ${de ? "Node installieren" : "Install Node"}</button>`;

    return `
      <div class="mm-card" id="mmPlatoKeysSection">
        <div class="mm-card-hdr">
          <span>🔑 ${escapeHtml(titleText)}</span>
          <span class="mm-card-sub">${de ? "Kleinere Text-Encoder per Ridge/LoRA-Projektion" : "Smaller text encoders via Ridge/LoRA projection"}</span>
        </div>
        <div class="mm-sub-group-title">${de ? "Custom Node" : "Custom Node"}</div>
        <div class="mm-item-row">
          <div class="mm-item-main">
            <span class="mm-role-tag mm-role-node">Node</span>
            <span><strong>${escapeHtml(nodeInfo.id)}</strong> <span style="color:var(--mute); font-size:11.5px;">(${escapeHtml(nodeInfo.desc)})</span></span>
          </div>
          <div class="mm-item-meta">${nodeBadge}</div>
        </div>
        <div class="mm-sub-group-title" style="margin-top:8px;">${de ? "Plato's Keys (.safetensors)" : "Plato's Keys (.safetensors)"}</div>
        <div class="mm-items-list">${rowsHtml}</div>
      </div>
    `;
  }

  function bindPlatoAndNodeActions(container) {
    container.querySelectorAll(".mm-plato-dl-btn").forEach((btn) => {
      btn.addEventListener("click", () => downloadPlatoKey(btn.dataset.keyId, btn));
    });
    container.querySelectorAll(".mm-node-install-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const nodeId = btn.dataset.nodeId;
        if (typeof window.openOptionalPlatoNodeInstaller === "function") {
          window.openOptionalPlatoNodeInstaller([nodeId]);
        }
      });
    });
  }

  // ---------------------------------------------------------------------------
  // Sub-Tab 1: Image Studio
  // ---------------------------------------------------------------------------
  async function renderImageTab(container) {
    const de = isDe();
    container.innerHTML = `<div class="mm-loading">${de ? "Lade Image-Modelle & Plato's Keys…" : "Loading Image models & Plato's Keys…"}</div>`;

    const [catRes, platoData] = await Promise.all([
      fetch("/api/models/catalog").then((r) => r.json()).catch(() => null),
      fetchPlatoKeys(),
    ]);
    state.lastCatalog = catRes;

    const dirBadge = $("mmModelsDirBadge");
    if (dirBadge && catRes && catRes.models_dir) {
      dirBadge.textContent = `${de ? "Ziel" : "Target"}: ${catRes.models_dir}`;
    }

    const groups = (catRes && Array.isArray(catRes.catalog)) ? catRes.catalog : [];
    const groupsHtml = groups.map((group) => {
      const sortedItems = [...(group.items || [])].sort((a, b) => roleRank(a.role) - roleRank(b.role));
      const allInstalled = sortedItems.length > 0 && sortedItems.every((it) => it.installed);

      const itemsHtml = sortedItems.map((it) => {
        const metaRight = it.installed
          ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
          : `<span class="mm-size-tag">${escapeHtml(it.size || "")}</span><span class="mm-subdir-tag">${escapeHtml(it.subdir || "")}</span>`;
        return `
          <label class="mm-item-row ${it.installed ? "is-installed" : "is-clickable"}">
            <span class="mm-item-main">
              <input type="checkbox" class="mm-hf-chk" data-repo="${escapeHtml(it.repo)}" data-file="${escapeHtml(it.file)}" data-subdir="${escapeHtml(it.subdir)}" ${it.installed ? "disabled" : ""}>
              <span class="mm-role-tag mm-role-${escapeHtml(it.role)}">${escapeHtml(roleLabel(it.role))}</span>
              <span class="mm-item-label">${escapeHtml(it.label)}</span>
            </span>
            <span class="mm-item-meta">${metaRight}</span>
          </label>
        `;
      }).join("");

      return `
        <div class="mm-card">
          <div class="mm-card-hdr">
            <span><strong>${escapeHtml(group.name)}</strong> ${allInstalled ? `<span class="mm-badge-ok" style="margin-left:6px;">${de ? "✓ Komplett" : "✓ Ready"}</span>` : ""}</span>
            <span class="mm-card-sub">${escapeHtml(group.desc || "")}</span>
          </div>
          <div class="mm-items-list">${itemsHtml}</div>
        </div>
      `;
    }).join("");

    const platoHtml = renderPlatoSectionHtml(
      "nynxz",
      de ? "Plato's Keys & Custom Nodes (Image Studio)" : "Plato's Keys & Custom Nodes (Image Studio)",
      { id: "ComfyUI-PlatoKeys", desc: "Krea 2 / MOSS-Image / Z-Image" }
    );

    container.innerHTML = `
      <div class="mm-toolbar">
        <div class="mm-note">
          ℹ️ ${de
            ? "Sortiert nach Preset → <b>Models</b>, <b>Text-Encoder</b>, <b>VAE</b>. Bereits vorhandene Dateien werden automatisch erkannt."
            : "Sorted by preset → <b>Models</b>, <b>Text-Encoder</b>, <b>VAE</b>. Existing files are detected automatically."}
        </div>
        <button type="button" class="btn-primary" id="mmBtnStartHfDownload">⬇ ${de ? "Ausgewählte laden" : "Download Selected"}</button>
      </div>
      <div class="mm-grid">${groupsHtml}</div>
      ${platoHtml}
    `;

    bindPlatoAndNodeActions(container);

    const btnStart = $("mmBtnStartHfDownload");
    if (btnStart) {
      btnStart.addEventListener("click", async () => {
        const chks = Array.from(container.querySelectorAll(".mm-hf-chk:checked"));
        if (!chks.length) {
          alert(de ? "Bitte mindestens ein Modell/Datei auswählen." : "Please select at least one item to download.");
          return;
        }
        const items = chks.map((c) => ({ repo: c.dataset.repo, file: c.dataset.file, subdir: c.dataset.subdir }));
        const tokenInp = $("mmHfTokenInput");
        const token = tokenInp ? tokenInp.value.trim() : "";
        try {
          if (token) localStorage.setItem("tAStudio.hfToken", token);
        } catch (_) {}
        btnStart.disabled = true;
        try {
          const res = await fetch("/api/models/download", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ items, token }),
          });
          const data = await res.json();
          if (data.error) {
            alert(data.error);
            btnStart.disabled = false;
            return;
          }
          pollHfDownload();
        } catch (e) {
          alert("Download error: " + e);
          btnStart.disabled = false;
        }
      });
    }
  }

  function pollHfDownload() {
    const de = isDe();
    if (state.hfPollTimer) clearInterval(state.hfPollTimer);
    state.hfPollTimer = setInterval(async () => {
      try {
        const res = await fetch("/api/models/download/status");
        const st = await res.json();
        if (st.active) {
          setProgress(
            true,
            st.percent || 0,
            `${de ? "Lade" : "Downloading"} (${st.queue_index}/${st.queue_total}): ${st.current_file}`,
            `${st.downloaded_mb} / ${st.total_mb} MB (${st.percent}%) · ${st.speed_mb_s} MB/s`,
            true,
            "hf"
          );
        } else {
          clearInterval(state.hfPollTimer);
          state.hfPollTimer = null;
          const btnStart = $("mmBtnStartHfDownload");
          if (btnStart) btnStart.disabled = false;
          if (st.error) {
            setProgress(false, 0, `${de ? "Fehler" : "Error"}: ${st.error}`, "");
          } else if (st.done) {
            setProgress(false, 100, `✓ ${de ? "Download abgeschlossen!" : "Download complete!"}`, "100%");
            showRestartBanner();
            if (state.activeSubTab === "image") renderActiveSubTab();
          }
        }
      } catch (_) {}
    }, 600);
  }

  // ---------------------------------------------------------------------------
  // Sub-Tab 2: Image Edit
  // ---------------------------------------------------------------------------
  async function renderImageEditTab(container) {
    const de = isDe();
    const ieSel = $("selIeVersion");
    const version = (container.querySelector("#mmIeVersionSelect")?.value) || (ieSel ? ieSel.value : "2511");
    container.innerHTML = `<div class="mm-loading">${de ? "Prüfe Image-Edit-Modelle…" : "Checking Image Edit models…"}</div>`;

    let data = null;
    try {
      const resp = await fetch(`/api/image-edit/models/check?version=${encodeURIComponent(version)}`);
      data = await resp.json();
    } catch (_) {}

    if (!data || !data.ok) {
      container.innerHTML = `<div class="mm-card">${de ? "Fehler beim Prüfen der Image-Edit-Modelle." : "Failed to check Image Edit models."}</div>`;
      return;
    }

    const dirBadge = $("mmModelsDirBadge");
    if (dirBadge && data.models_root) {
      dirBadge.textContent = `${de ? "Ziel" : "Target"}: ${data.models_root}`;
    }

    const items = data.items || [];
    const reqItems = items.filter((it) => it.required);
    const optItems = items.filter((it) => !it.required);
    const missingReq = reqItems.filter((it) => !it.installed);

    const renderIeRow = (it) => `
      <div class="mm-item-row ${it.installed ? "is-installed" : ""}">
        <div class="mm-item-main">
          <span class="mm-role-tag">${escapeHtml(it.category || "Model")}</span>
          <span class="mm-item-label">${escapeHtml(it.name)}</span>
        </div>
        <div class="mm-item-meta">
          <span class="mm-size-tag">${escapeHtml(it.size || "")}</span>
          ${it.installed
            ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
            : `<button type="button" class="btn-action mm-ie-dl-one" data-key="${escapeHtml(it.key)}" style="padding:4px 10px; font-size:11.5px;">⬇ Download</button>`}
        </div>
      </div>
    `;

    const statusBanner = missingReq.length === 0
      ? `<div class="mm-status-ok">✅ ${de ? "Alle benötigten Image-Edit-Modelle sind vorhanden!" : "All required Image Edit models are installed!"}</div>`
      : `<div class="mm-status-warn">⚠️ ${de ? `${missingReq.length} von ${reqItems.length} benötigten Modellen fehlen.` : `${missingReq.length} of ${reqItems.length} required models are missing.`}</div>`;

    container.innerHTML = `
      <div class="mm-toolbar">
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <label style="font-size:12px; color:var(--mute);">${de ? "Edit-Version:" : "Edit Version:"}</label>
          <select id="mmIeVersionSelect" style="padding:5px 10px; border-radius:8px; background:var(--bg); border:1px solid var(--line); color:var(--text);">
            <option value="2511" ${version === "2511" ? "selected" : ""}>Qwen-Image-Edit 2511</option>
            <option value="2509" ${version === "2509" ? "selected" : ""}>Qwen-Image-Edit 2509</option>
          </select>
        </div>
        ${missingReq.length > 0 ? `<button type="button" class="btn-primary" id="mmBtnIeDlAll">⬇ ${de ? "Alle fehlenden laden" : "Download Missing"}</button>` : ""}
      </div>
      ${statusBanner}
      <div class="mm-card">
        <div class="mm-card-hdr"><span>✏️ ${de ? "Benötigte Modelle, Text-Encoder & VAE" : "Required Models, Text-Encoders & VAE"}</span></div>
        <div class="mm-items-list">${reqItems.map(renderIeRow).join("")}</div>
      </div>
      ${optItems.length ? `
        <div class="mm-card">
          <div class="mm-card-hdr"><span>🧩 ${de ? "Optionale Addons & LoRAs" : "Optional Addons & LoRAs"}</span></div>
          <div class="mm-items-list">${optItems.map(renderIeRow).join("")}</div>
        </div>
      ` : ""}
    `;

    const verSel = $("mmIeVersionSelect");
    if (verSel) {
      verSel.addEventListener("change", () => {
        if (ieSel) {
          ieSel.value = verSel.value;
          ieSel.dispatchEvent(new Event("change"));
        }
        renderImageEditTab(container);
      });
    }

    const startIeDl = async (keys, triggerBtn) => {
      if (triggerBtn) triggerBtn.disabled = true;
      try {
        const resp = await fetch("/api/image-edit/models/download", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ version, keys }),
        });
        const resData = await resp.json();
        if (!resp.ok || !resData.ok) throw new Error(resData.error || `HTTP ${resp.status}`);
        if (!resData.started) {
          renderImageEditTab(container);
          return;
        }
        if (state.iePollTimer) clearInterval(state.iePollTimer);
        state.iePollTimer = setInterval(async () => {
          try {
            const pr = await fetch("/api/image-edit/models/download_progress");
            const p = await pr.json();
            if (p.active) {
              setProgress(true, p.percent || 0, `${de ? "Lade" : "Downloading"}: ${p.current_file || "..."}`, `${p.percent || 0}%`);
            } else {
              clearInterval(state.iePollTimer);
              state.iePollTimer = null;
              if (triggerBtn) triggerBtn.disabled = false;
              if (p.error) {
                setProgress(false, 0, `✖ ${p.error}`, "");
              } else {
                setProgress(false, 100, `✓ ${de ? "Download abgeschlossen!" : "Download complete!"}`, "100%");
                showRestartBanner();
                renderImageEditTab(container);
              }
            }
          } catch (_) {}
        }, 600);
      } catch (e) {
        if (triggerBtn) triggerBtn.disabled = false;
        setProgress(false, 0, `✖ ${e.message || e}`, "");
      }
    };

    container.querySelectorAll(".mm-ie-dl-one").forEach((btn) => {
      btn.addEventListener("click", () => startIeDl([btn.dataset.key], btn));
    });
    const btnAll = $("mmBtnIeDlAll");
    if (btnAll) {
      btnAll.addEventListener("click", () => startIeDl(missingReq.map((m) => m.key), btnAll));
    }
  }

  // ---------------------------------------------------------------------------
  // Sub-Tab 3: VideoMaker
  // ---------------------------------------------------------------------------
  async function renderVideoTab(container) {
    const de = isDe();
    const vmSel = $("vm_modelTierSelect");
    const tier = (container.querySelector("#mmVmTierSelect")?.value) || (vmSel ? vmSel.value : "minimax_h3");
    container.innerHTML = `<div class="mm-loading">${de ? "Prüfe VideoMaker-Modelle & Plato's Keys…" : "Checking VideoMaker models & Plato's Keys…"}</div>`;

    const [vmData, _plato] = await Promise.all([
      fetch(`/api/video/models/check?tier=${encodeURIComponent(tier)}`).then((r) => r.json()).catch(() => null),
      fetchPlatoKeys(),
    ]);

    if (!vmData) {
      container.innerHTML = `<div class="mm-card">${de ? "Fehler beim Prüfen der VideoMaker-Modelle." : "Failed to check VideoMaker models."}</div>`;
      return;
    }

    const dirBadge = $("mmModelsDirBadge");
    if (dirBadge && vmData.target_dir) {
      dirBadge.textContent = `${de ? "Ziel" : "Target"}: ${vmData.target_dir}`;
    }

    const tierOptionsHtml = vmSel && vmSel.options.length
      ? Array.from(vmSel.options).map((o) => `<option value="${escapeHtml(o.value)}" ${o.value === tier ? "selected" : ""}>${escapeHtml(o.textContent)}</option>`).join("")
      : `<option value="minimax_h3" selected>MiniMax H3</option>`;

    const present = (vmData.present_models || []).map((m) => ({ ...m, installed: true }));
    const missing = (vmData.missing_models || []).map((m) => ({ ...m, installed: false }));
    const allReq = [...present, ...missing].sort((a, b) => roleRank(a.subdir || a.role) - roleRank(b.subdir || b.role));

    const optPresent = (vmData.optional_present_models || []).map((m) => ({ ...m, installed: true }));
    const optMissing = (vmData.optional_missing_models || []).map((m) => ({ ...m, installed: false }));
    const allOpt = [...optPresent, ...optMissing];

    const renderVmRow = (m, isOpt = false) => `
      <div class="mm-item-row ${m.installed ? "is-installed" : ""}">
        <div class="mm-item-main">
          <span class="mm-role-tag">${escapeHtml(roleLabel(m.subdir || (isOpt ? "lora" : "model")))}</span>
          <div>
            <div class="mm-item-label">${escapeHtml(m.title || m.name)}</div>
            ${m.description ? `<div style="font-size:11px; color:var(--mute);">${escapeHtml(m.description)}</div>` : ""}
          </div>
        </div>
        <div class="mm-item-meta">
          ${m.size_gb ? `<span class="mm-size-tag">${escapeHtml(m.size_gb)} GB</span>` : ""}
          ${m.installed
            ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
            : (isOpt
              ? `<button type="button" class="btn-action mm-vm-dl-opt" data-name="${escapeHtml(m.name)}" style="padding:4px 10px; font-size:11.5px;">⬇ Download</button>`
              : `<span style="color:var(--warn, #f59e0b); font-size:11.5px; font-weight:600;">${de ? "Fehlt" : "Missing"}</span>`)}
        </div>
      </div>
    `;

    const statusBanner = vmData.is_ready
      ? `<div class="mm-status-ok">✅ ${de ? "Alle benötigten VideoMaker-Modelle sind vorhanden!" : "All required VideoMaker models are installed!"}</div>`
      : `<div class="mm-status-warn">⚠️ ${de ? `${missing.length} benötigte Modelle fehlen (${vmData.total_missing_gb || "?"} GB).` : `${missing.length} required models missing (${vmData.total_missing_gb || "?"} GB).`}</div>`;

    const platoHtml = renderPlatoSectionHtml(
      "h3",
      de ? "Plato's Keys & Custom Nodes (MiniMax H3)" : "Plato's Keys & Custom Nodes (MiniMax H3)",
      { id: "ComfyUI-H3-Text-Encoders", desc: "MiniMax H3" }
    );

    container.innerHTML = `
      <div class="mm-toolbar">
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <label style="font-size:12px; color:var(--mute);">${de ? "Modell-Variante:" : "Model Tier:"}</label>
          <select id="mmVmTierSelect" style="padding:5px 10px; border-radius:8px; background:var(--bg); border:1px solid var(--line); color:var(--text);">
            ${tierOptionsHtml}
          </select>
        </div>
        ${missing.length > 0 ? `<button type="button" class="btn-primary" id="mmBtnVmDlAll">⬇ ${de ? "Fehlende Modelle laden" : "Download Missing Models"}</button>` : ""}
      </div>
      ${statusBanner}
      <div class="mm-card">
        <div class="mm-card-hdr"><span>🎬 ${de ? "Benötigte Modelle, Text-Encoder & VAE" : "Required Models, Text-Encoders & VAE"}</span></div>
        <div class="mm-items-list">${allReq.map((m) => renderVmRow(m, false)).join("")}</div>
      </div>
      ${allOpt.length ? `
        <div class="mm-card">
          <div class="mm-card-hdr"><span>🧩 ${de ? "Optionale Addons & LoRAs" : "Optional Addons & LoRAs"}</span></div>
          <div class="mm-items-list">${allOpt.map((m) => renderVmRow(m, true)).join("")}</div>
        </div>
      ` : ""}
      ${platoHtml}
    `;

    bindPlatoAndNodeActions(container);

    const tierSel = $("mmVmTierSelect");
    if (tierSel) {
      tierSel.addEventListener("change", () => {
        if (vmSel) {
          vmSel.value = tierSel.value;
          vmSel.dispatchEvent(new Event("change"));
        }
        renderVideoTab(container);
      });
    }

    const startVmDl = async (modelsToDl, btnEl) => {
      if (btnEl) btnEl.disabled = true;
      try {
        const res = await fetch("/api/video/models/download", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ models: modelsToDl, target_dir: vmData.target_dir || "" }),
        });
        const d = await res.json();
        if (!res.ok || d.error) throw new Error(d.error || `HTTP ${res.status}`);
        if (state.vmPollTimer) clearInterval(state.vmPollTimer);
        state.vmPollTimer = setInterval(async () => {
          try {
            const pr = await fetch("/api/video/models/download_progress");
            const p = await pr.json();
            if (p.active) {
              setProgress(true, p.percent || 0, `${de ? "Lade" : "Downloading"}: ${p.current_file || "..."}`, `${p.percent || 0}%`, true, "vm");
            } else {
              clearInterval(state.vmPollTimer);
              state.vmPollTimer = null;
              if (btnEl) btnEl.disabled = false;
              if (p.error) {
                setProgress(false, 0, `✖ ${p.error}`, "");
              } else {
                setProgress(false, 100, `✓ ${de ? "Download abgeschlossen!" : "Download complete!"}`, "100%");
                showRestartBanner();
                renderVideoTab(container);
              }
            }
          } catch (_) {}
        }, 650);
      } catch (e) {
        if (btnEl) btnEl.disabled = false;
        setProgress(false, 0, `✖ ${e.message || e}`, "");
      }
    };

    const btnAll = $("mmBtnVmDlAll");
    if (btnAll) {
      btnAll.addEventListener("click", () => startVmDl(missing.map((m) => m.name), btnAll));
    }
    container.querySelectorAll(".mm-vm-dl-opt").forEach((btn) => {
      btn.addEventListener("click", () => startVmDl([btn.dataset.name], btn));
    });
  }

  // ---------------------------------------------------------------------------
  // Tab Switching & Initialization
  // ---------------------------------------------------------------------------
  function renderActiveSubTab() {
    const content = $("mmContent");
    if (!content) return;
    document.querySelectorAll("#mmSubTabs .mm-subtab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.mmTab === state.activeSubTab);
    });
    if (state.activeSubTab === "image") renderImageTab(content);
    else if (state.activeSubTab === "image-edit") renderImageEditTab(content);
    else if (state.activeSubTab === "video") renderVideoTab(content);
  }

  function initModelsModule() {
    if (state.initialized) return;
    state.initialized = true;

    const tokInp = $("mmHfTokenInput");
    if (tokInp) {
      try {
        const saved = localStorage.getItem("tAStudio.hfToken");
        if (saved) tokInp.value = saved;
      } catch (_) {}
    }

    document.querySelectorAll("#mmSubTabs .mm-subtab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeSubTab = btn.dataset.mmTab || "image";
        renderActiveSubTab();
      });
    });

    $("mmBtnRefresh")?.addEventListener("click", renderActiveSubTab);

    $("mmBtnCancelDownload")?.addEventListener("click", async () => {
      const kind = $("mmBtnCancelDownload")?.dataset.cancelKind;
      if (kind === "hf") {
        await fetch("/api/models/download/cancel", { method: "POST" }).catch(() => {});
      } else if (kind === "vm") {
        await fetch("/api/video/models/download_cancel", { method: "POST" }).catch(() => {});
      }
    });

    $("mmBtnRestartComfy")?.addEventListener("click", async () => {
      const btn = $("mmBtnRestartComfy");
      const textEl = $("mmRestartText");
      if (typeof window.triggerComfyRestartFromBanner === "function") {
        window.triggerComfyRestartFromBanner(btn, textEl, $("mmRestartBanner"));
      } else {
        if (btn) btn.disabled = true;
        await fetch("/api/comfy/restart", { method: "POST" }).catch(() => {});
        setTimeout(() => {
          if (btn) btn.disabled = false;
          renderActiveSubTab();
        }, 4000);
      }
    });
  }

  window.openModelsManager = function (subTab = "image", focusSection = null) {
    initModelsModule();
    if (subTab) state.activeSubTab = subTab;
    if (typeof window.switchStudioModule === "function") {
      window.switchStudioModule("models");
    }
    renderActiveSubTab();
    if (focusSection === "plato") {
      setTimeout(() => {
        const el = $("mmPlatoKeysSection");
        if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
      }, 250);
    }
  };

  window.addEventListener("studio-module-changed", (e) => {
    if (e.detail && e.detail.module === "models") {
      initModelsModule();
      renderActiveSubTab();
    }
  });

  window.addEventListener("plato-keys-updated", (e) => {
    if (e.detail) state.lastPlato = e.detail;
    if (document.getElementById("moduleModelsView")?.style.display !== "none") {
      renderActiveSubTab();
    }
  });

  document.addEventListener("DOMContentLoaded", () => {
    initModelsModule();
    if (document.getElementById("moduleModelsView")?.style.display !== "none") {
      renderActiveSubTab();
    }
  });
})();
