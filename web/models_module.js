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
    renderSeq: 0,
  };

  function isDe() {
    const l = (document.documentElement.lang || localStorage.getItem("tAStudio.language") || "en").toLowerCase();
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
    window.__ieNeedsRestart = true;
    if (typeof window.setComfyRestartNeeded === "function") {
      window.setComfyRestartNeeded(true, "models");
    }
    if (typeof window.checkIeModels === "function") window.checkIeModels();
    const banner = $("mmRestartBanner");
    const textEl = $("mmRestartText");
    if (!banner) return;
    if (textEl) {
      textEl.textContent = isDe()
        ? (msgDe || "⚠️ ComfyUI-Neustart erforderlich, damit neue Modelle/Nodes geladen werden. Bitte oben auf „ComfyUI neu starten“ klicken.")
        : (msgEn || "⚠️ ComfyUI restart required so newly downloaded models/nodes are loaded. Please click \"Restart ComfyUI\" in the top bar.");
    }
    banner.style.display = "flex";
  }

  function roleRank(role) {
    const r = String(role || "").toLowerCase();
    if (r === "model" || r === "diffusion_model" || r === "diffusion_models" || r === "checkpoint" || r === "checkpoints" || r === "unet") return 1;
    if (r === "text_encoder" || r === "text_encoders" || r === "clip" || r === "clip_vision") return 2;
    if (r === "vae") return 3;
    if (r === "lora" || r === "loras") return 4;
    if (r === "upscale_models") return 5;
    return 6;
  }

  function roleLabel(role) {
    const r = String(role || "").toLowerCase();
    if (r === "model" || r === "diffusion_model" || r === "diffusion_models" || r === "checkpoint" || r === "checkpoints" || r === "unet") return "Model";
    if (r === "text_encoder" || r === "text_encoders" || r === "clip") return "Text-Encoder";
    if (r === "clip_vision") return "CLIP Vision";
    if (r === "vae") return "VAE";
    if (r === "lora" || r === "loras") return "LoRA";
    if (r === "upscale_models") return "Upscaler";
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

    const nodeList = Array.isArray(nodeInfo) ? nodeInfo : [nodeInfo];
    const nodeRowsHtml = nodeList.map((ni) => {
      const isInst = ni.installed !== undefined ? Boolean(ni.installed) : nodeInstalled;
      const badge = isInst
        ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
        : `<button type="button" class="btn-action mm-node-install-btn" data-node-id="${escapeHtml(ni.id)}" style="padding:4px 10px; font-size:11.5px;">📥 ${de ? "Node installieren" : "Install Node"}</button>`;
      return `
        <div class="mm-item-row">
          <div class="mm-item-main">
            <span class="mm-role-tag mm-role-node">Node</span>
            <span><strong>${escapeHtml(ni.id)}</strong> <span style="color:var(--mute); font-size:11.5px;">(${escapeHtml(ni.desc)})</span></span>
          </div>
          <div class="mm-item-meta">${badge}</div>
        </div>
      `;
    }).join("");

    return `
      <div class="mm-card" id="mmPlatoKeysSection">
        <div class="mm-card-hdr">
          <span>🔑 ${escapeHtml(titleText)}</span>
          <span class="mm-card-sub">${de ? "Kleinere Text-Encoder per Ridge/LoRA-Projektion" : "Smaller text encoders via Ridge/LoRA projection"}</span>
        </div>
        <div class="mm-sub-group-title">${de ? "Custom Node" : "Custom Node"}</div>
        ${nodeRowsHtml}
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
  async function renderImageTab(container, seq) {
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

    const groups = ((catRes && Array.isArray(catRes.catalog)) ? catRes.catalog : []).filter((g) => g.category !== "music");
    const groupsHtml = groups.map((group) => {
      const sortedItems = [...(group.items || [])].sort((a, b) => roleRank(a.role) - roleRank(b.role));
      const extraInstalled = Array.isArray(group.extra_installed) ? group.extra_installed : [];
      const hasAnyModel = sortedItems.some((it) => it.role === "model" && it.installed) || extraInstalled.length > 0;
      const depsInstalled = sortedItems.filter((it) => it.role !== "model").every((it) => it.installed);
      const allInstalled = sortedItems.length > 0 && hasAnyModel && depsInstalled;
      const modelCount = sortedItems.filter((it) => it.role === "model").length;

      const itemsHtml = sortedItems.map((it) => {
        const reqBadge = it.installed
          ? ""
          : (it.role === "model" && modelCount > 1
            ? `<span class="mm-var-tag">${de ? "Variante" : "Variant"}</span>`
            : `<span class="mm-req-tag">${de ? "Pflicht" : "Required"}</span>`);
        const matchedHtml = it.installed && it.matched_file
          ? `<span class="mm-matched-file" title="${escapeHtml(it.matched_file)}">${escapeHtml(it.matched_file)}</span>`
          : "";
        const metaRight = it.installed
          ? `${matchedHtml}<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
          : `${reqBadge}<span class="mm-size-tag">${escapeHtml(it.size || "")}</span><span class="mm-subdir-tag">${escapeHtml(it.subdir || "")}</span>`;
        return `
          <label class="mm-item-row ${it.installed ? "is-installed" : "is-clickable"}">
            <span class="mm-item-main">
              <input type="checkbox" class="mm-hf-chk" data-role="${escapeHtml(it.role)}" data-repo="${escapeHtml(it.repo)}" data-file="${escapeHtml(it.file)}" data-subdir="${escapeHtml(it.subdir)}" ${it.installed ? "disabled" : ""}>
              <span class="mm-role-tag mm-role-${escapeHtml(it.role)}">${escapeHtml(roleLabel(it.role))}</span>
              <span class="mm-item-label">${escapeHtml(it.label)}</span>
            </span>
            <span class="mm-item-meta">${metaRight}</span>
          </label>
        `;
      }).join("");

      const extraHtml = extraInstalled.map((rel) => `
        <div class="mm-item-row is-installed">
          <span class="mm-item-main">
            <span class="mm-role-tag mm-role-model">Model</span>
            <span class="mm-item-label" title="${escapeHtml(rel)}">${escapeHtml(rel)}</span>
          </span>
          <span class="mm-item-meta">
            <span class="mm-badge-ok">${de ? "✓ Lokal installiert" : "✓ Installed locally"}</span>
          </span>
        </div>
      `).join("");

      return `
        <div class="mm-card">
          <div class="mm-card-hdr">
            <span><strong>${escapeHtml(group.name)}</strong> ${allInstalled ? `<span class="mm-badge-ok" style="margin-left:6px;">${de ? "✓ Komplett" : "✓ Ready"}</span>` : ""}</span>
            <span class="mm-card-sub">${escapeHtml(group.desc || "")}</span>
          </div>
          <div class="mm-items-list">${extraHtml}${itemsHtml}</div>
          <div class="mm-card-hint" style="display:none;"></div>
        </div>
      `;
    }).join("");

    const platoHtml = renderPlatoSectionHtml(
      "nynxz",
      de ? "Plato's Keys & Custom Nodes (Image Studio)" : "Plato's Keys & Custom Nodes (Image Studio)",
      { id: "ComfyUI-PlatoKeys", desc: "Krea 2 / MOSS-Image / Z-Image" }
    );

    if (seq !== undefined && seq !== state.renderSeq) return;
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

    container.querySelectorAll(".mm-card").forEach((card) => {
      const hintEl = card.querySelector(".mm-card-hint");
      const chks = Array.from(card.querySelectorAll(".mm-hf-chk"));
      if (!chks.length) return;

      const updateHint = (autoSelected = false) => {
        if (!hintEl) return;
        const anyModelChecked = chks.some((c) => c.dataset.role === "model" && c.checked);
        const missingDeps = chks.filter((c) => !c.disabled && (c.dataset.role === "text_encoder" || c.dataset.role === "vae") && !c.checked);
        if (anyModelChecked && missingDeps.length > 0) {
          hintEl.className = "mm-card-hint";
          hintEl.textContent = de
            ? "⚠️ Zugehöriger Text-Encoder / VAE ist noch nicht installiert und nicht ausgewählt (außer du nutzt Plato's Key)."
            : "⚠️ Required Text-Encoder / VAE is not installed and unchecked (unless using Plato's Key).";
          hintEl.style.display = "block";
        } else if (autoSelected) {
          hintEl.className = "mm-card-hint is-info";
          hintEl.textContent = de
            ? "ℹ️ Fehlender Text-Encoder & VAE wurden automatisch mit ausgewählt."
            : "ℹ️ Missing required Text-Encoder & VAE were auto-selected.";
          hintEl.style.display = "block";
        } else {
          hintEl.style.display = "none";
        }
      };

      chks.forEach((chk) => {
        chk.addEventListener("change", () => {
          let autoSelected = false;
          if (chk.checked && chk.dataset.role === "model") {
            chks.forEach((dep) => {
              if (!dep.disabled && (dep.dataset.role === "text_encoder" || dep.dataset.role === "vae") && !dep.checked) {
                dep.checked = true;
                autoSelected = true;
              }
            });
          }
          updateHint(autoSelected);
        });
      });
    });

    const btnStart = $("mmBtnStartHfDownload");
    if (btnStart) {
      btnStart.addEventListener("click", () => {
        const chks = Array.from(container.querySelectorAll(".mm-hf-chk:checked"));
        startHfCatalogDownload(chks, btnStart);
      });
    }
  }

  async function startHfCatalogDownload(chks, btnEl) {
    const de = isDe();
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
    if (btnEl) btnEl.disabled = true;
    try {
      const res = await fetch("/api/models/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items, token }),
      });
      const data = await res.json();
      if (data.error) {
        alert(data.error);
        if (btnEl) btnEl.disabled = false;
        return;
      }
      pollHfDownload();
    } catch (e) {
      alert("Download error: " + e);
      if (btnEl) btnEl.disabled = false;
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
          const btnMusic = $("mmMusicDlBtn");
          if (btnMusic) btnMusic.disabled = false;
          if (st.error) {
            setProgress(false, 0, `${de ? "Fehler" : "Error"}: ${st.error}`, "");
          } else if (st.done) {
            setProgress(false, 100, `✓ ${de ? "Download abgeschlossen!" : "Download complete!"}`, "100%");
            showRestartBanner();
            if (state.activeSubTab === "image" || state.activeSubTab === "music") renderActiveSubTab();
          }
        }
      } catch (_) {}
    }, 600);
  }

  // ---------------------------------------------------------------------------
  // Sub-Tab 2: Image Edit
  // ---------------------------------------------------------------------------
  async function renderImageEditTab(container, seq) {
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

    if (seq !== undefined && seq !== state.renderSeq) return;
    container.innerHTML = `
      <div class="mm-toolbar">
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <label style="font-size:12px; color:var(--mute);">${de ? "Edit-Version:" : "Edit Version:"}</label>
          <select id="mmIeVersionSelect" style="padding:5px 10px; border-radius:8px; background:var(--bg); border:1px solid var(--line); color:var(--text);">
            <option value="2511" ${version === "2511" ? "selected" : ""}>Qwen-Image-Edit 2511</option>
            <option value="2509" ${version === "2509" ? "selected" : ""}>Qwen-Image-Edit 2509</option>
            <option value="2.1" ${version === "2.1" ? "selected" : ""}>Qwen-Image 2.1</option>
            <option value="2.1-turbo" ${version === "2.1-turbo" ? "selected" : ""}>Qwen-Image 2.1 Turbo</option>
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
  // Sub-Tab 3: VideoMaker (all VideoMaker packages as cards, no dropdown)
  // ---------------------------------------------------------------------------
  async function renderVideoTab(container, seq) {
    const de = isDe();
    container.innerHTML = `<div class="mm-loading">${de ? "Prüfe VideoMaker-Modelle & Plato's Keys…" : "Checking VideoMaker models & Plato's Keys…"}</div>`;

    const videoTiers = [
      { id: "minimax_h3", title: "MiniMax H3 Video (FL2VA / FastH3)", desc: de ? "Standard Video-Workflows (Director, Quick Clip, Long Clip, Lipsync)" : "Standard video workflows (Director, Quick Clip, Long Clip, Lipsync)" },
      { id: "morph_lora", title: "🌀 Morph & Transform LoRA", desc: de ? "AnimateDiff-Stil Übergänge" : "AnimateDiff-style transitions" },
      { id: "relayvsr", title: "✨ RelayVSR AI 2x Upscaler", desc: "480p → 1080p AI Upscaling" },
      { id: "recavsr", title: "⚡ ReCaVSR AI Streaming Upscaler", desc: de ? "1-Step Streaming-Upscaler (INT8 + FlashDecoder)" : "1-step streaming upscaler (INT8 + FlashDecoder)" },
      { id: "h3_d_premium", title: "💎 H3 D-Premium Upscaler & Refiner", desc: de ? "2K Two-Pass (960×544 → 1920×1088, Pass 1/2 LoRAs & BF16-Upscaler)" : "2K Two-Pass (960×544 → 1920×1088, Pass 1/2 LoRAs & BF16 upscaler)" },
      { id: "wan_2.2", title: "Wan 2.2 (TI2V 5B / 14B MoE / LightX2V)", desc: de ? "Alternative Video-Pipeline" : "Alternative video pipeline" },
      { id: "wan_2.1", title: "Wan 2.1 (Legacy / InfiniteTalk)", desc: de ? "Legacy & InfiniteTalk Workflows" : "Legacy & InfiniteTalk workflows" },
    ];

    const results = await Promise.all([
      ...videoTiers.map((t) =>
        fetch(`/api/video/models/check?tier=${encodeURIComponent(t.id)}`)
          .then((r) => r.json())
          .catch(() => null)
      ),
      fetchPlatoKeys(),
      fetch("/api/video/obvpm/status")
        .then((r) => r.json())
        .catch(() => null),
    ]);

    const tierResults = results.slice(0, videoTiers.length);
    const obvpmSt = results[videoTiers.length + 1] || {};
    const primaryData = tierResults.find((d) => d && d.target_dir) || {};
    const targetDir = primaryData.target_dir || "";

    const dirBadge = $("mmModelsDirBadge");
    if (dirBadge && targetDir) {
      dirBadge.textContent = `${de ? "Ziel" : "Target"}: ${targetDir}`;
    }

    const renderVmRow = (m, isOpt = false) => `
      <div class="mm-item-row ${m.installed ? "is-installed" : ""}" data-installed="${m.installed ? "1" : "0"}" data-search="${escapeHtml(`${m.title || ""} ${m.name || ""} ${m.description || ""}`.toLowerCase())}">
        <div class="mm-item-main">
          <span class="mm-role-tag mm-role-${escapeHtml(String(m.subdir || (isOpt ? "lora" : "model")).replace(/s$/, ""))}">${escapeHtml(roleLabel(m.subdir || (isOpt ? "lora" : "model")))}</span>
          <div>
            <div class="mm-item-label">${escapeHtml(m.title || m.name)}</div>
            ${m.description ? `<div style="font-size:11px; color:var(--mute);">${escapeHtml(m.description)}</div>` : ""}
          </div>
        </div>
        <div class="mm-item-meta">
          ${m.size_gb ? `<span class="mm-size-tag">${escapeHtml(m.size_gb)} GB</span>` : ""}
          ${m.installed
            ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
            : `<button type="button" class="btn-action mm-vm-dl-one" data-name="${escapeHtml(m.model_key || m.name)}" style="padding:4px 10px; font-size:11.5px;">⬇ Download</button>`}
        </div>
      </div>
    `;

    const optionalMap = new Map();
    const cardsHtml = videoTiers.map((tierDef, idx) => {
      const d = tierResults[idx];
      if (!d) return "";
      const present = (d.present_models || []).map((m) => ({ ...m, installed: true }));
      const missing = (d.missing_models || []).map((m) => ({ ...m, installed: false }));
      const allReq = [...present, ...missing].sort((a, b) => roleRank(a.subdir || a.role) - roleRank(b.subdir || b.role));

      (d.optional_present_models || []).forEach((m) => {
        const key = m.model_key || m.name;
        if (!optionalMap.has(key)) optionalMap.set(key, { ...m, installed: true });
      });
      (d.optional_missing_models || []).forEach((m) => {
        const key = m.model_key || m.name;
        if (!optionalMap.has(key)) optionalMap.set(key, { ...m, installed: false });
      });

      const missingNames = missing.map((m) => m.model_key || m.name);
      const missingSizeGb = d.total_download_size_gb ?? d.total_missing_gb ?? "?";
      const hdrRight = missing.length === 0
        ? `<span class="mm-badge-ok">${de ? "✓ Komplett" : "✓ Ready"}</span>`
        : `<button type="button" class="btn-action mm-vm-dl-tier" data-models="${escapeHtml(JSON.stringify(missingNames))}" style="padding:4px 10px; font-size:11.5px;">⬇ ${de ? `Fehlende laden (${missingSizeGb} GB)` : `Download Missing (${missingSizeGb} GB)`}</button>`;

      return `
        <div class="mm-card">
          <div class="mm-card-hdr">
            <div>
              <strong>${escapeHtml(tierDef.title)}</strong>
              <div class="mm-card-sub">${escapeHtml(tierDef.desc)}</div>
            </div>
            ${hdrRight}
          </div>
          <div class="mm-items-list">${allReq.map((m) => renderVmRow(m, false)).join("")}</div>
        </div>
      `;
    }).join("");

    const allOpt = Array.from(optionalMap.values()).sort((a, b) => roleRank(a.subdir || "lora") - roleRank(b.subdir || "lora"));

    const classifyOptGroup = (m) => {
      const txt = `${m.name || ""} ${m.title || ""} ${m.description || ""}`.toLowerCase();
      if (txt.includes("pdd-acc") || txt.includes("pdd_acc") || txt.includes("acc-8step")) return "pdd_acc";
      if (txt.includes("plato") || txt.includes("qwen 3.5") || txt.includes("gemma 4") || txt.includes("donor")) return "plato";
      if (txt.includes("wav2vec") || txt.includes("mmaudio") || txt.includes("lipsync") || txt.includes("foley")) return "audio";
      if (txt.includes("upscal") || txt.includes("de-smear") || txt.includes("temporal")) return "upscale";
      if (txt.includes("wan 2.2") || txt.includes("wan2.2") || txt.includes("wan_2.2") || txt.includes("wan 2.1") || txt.includes("wan2.1") || txt.includes("infinitetalk")) return "wan";
      return "h3_extra";
    };

    const optGroupDefs = [
      {
        id: "pdd_acc",
        icon: "⚡",
        title: de ? "PDD Acc 8-Step (Alibaba-PAI)" : "PDD Acc 8-Step (Alibaba-PAI)",
        desc: de ? "Offizielle 8-Step-Beschleunigung für MiniMax H3 (Ordner models/pdd_acc/ + Node ComfyUI-MiniMax-H3-PDD-Acc)" : "Official 8-step acceleration for MiniMax H3 (folder models/pdd_acc/ + node ComfyUI-MiniMax-H3-PDD-Acc)",
        defaultOpen: true,
      },
      {
        id: "plato",
        icon: "🔑",
        title: de ? "Plato's Keys (Donor Text-Encoder)" : "Plato's Keys (Donor Text Encoders)",
        desc: de ? "Ersetzt den großen 32B-Encoder durch Qwen 3.5 / Gemma 4 (Node ComfyUI-H3-Text-Encoders)" : "Replaces the large 32B encoder with Qwen 3.5 / Gemma 4 (node ComfyUI-H3-Text-Encoders)",
        defaultOpen: true,
      },
      {
        id: "audio",
        icon: "🎙️",
        title: de ? "Lipsync & Audio" : "Lipsync & Audio",
        desc: de ? "Sprachanalyse (Wav2Vec 2.0) & Video-to-Audio Foley (MMAudio)" : "Speech analysis (Wav2Vec 2.0) & video-to-audio foley (MMAudio)",
        defaultOpen: true,
      },
      {
        id: "upscale",
        icon: "✨",
        title: de ? "Upscaling & De-Smear (MiniMax H3)" : "Upscaling & De-Smear (MiniMax H3)",
        desc: de ? "3D Latent Upscaler & Temporal Upscaler v2 (gegen Motion Blur / Ghosting)" : "3D Latent Upscaler & Temporal Upscaler v2 (reduces motion blur / ghosting)",
        defaultOpen: true,
      },
      {
        id: "h3_extra",
        icon: "🎬",
        title: de ? "MiniMax H3 Turbo & Style-LoRAs" : "MiniMax H3 Turbo & Style LoRAs",
        desc: de ? "4-Step Turbo, Pika H3 Flex & optionale Stil-Adapter" : "4-step turbo, Pika H3 Flex & optional style adapters",
        defaultOpen: true,
      },
      {
        id: "wan",
        icon: "🎞️",
        title: de ? "Wan 2.2 / Wan 2.1 (Alternative Engine)" : "Wan 2.2 / Wan 2.1 (Alternative Engine)",
        desc: de ? "Separate Modelle — für MiniMax H3 / OBVPM Timeline nicht erforderlich" : "Separate models — not required for MiniMax H3 / OBVPM Timeline",
        defaultOpen: false,
      },
    ];

    const groupedBuckets = {};
    optGroupDefs.forEach((g) => { groupedBuckets[g.id] = []; });
    allOpt.forEach((m) => {
      groupedBuckets[classifyOptGroup(m)].push(m);
    });

    const pddNodeReady = Boolean(obvpmSt.has_pdd_acc);
    const pddLoadedFiles = Array.isArray(obvpmSt.pdd_acc_files) ? obvpmSt.pdd_acc_files : [];

    const optGroupsHtml = optGroupDefs.map((g) => {
      const list = groupedBuckets[g.id] || [];
      if (!list.length) return "";
      const instCount = list.filter((m) => m.installed).length;
      const shouldOpen = g.defaultOpen || instCount > 0;
      let statusPill = `<span class="mm-size-tag">${instCount}/${list.length} ${de ? "installiert" : "installed"}</span>`;
      if (g.id === "pdd_acc") {
        if (instCount > 0 && pddNodeReady && pddLoadedFiles.length === 0) {
          statusPill = `<span class="mm-role-badge" style="background:rgba(245,158,11,0.16);color:#f59e0b;border-color:rgba(245,158,11,0.45);">🔄 ${de ? "ComfyUI-Neustart nötig" : "Restart ComfyUI"}</span>`;
        } else if (instCount > 0 && !pddNodeReady) {
          statusPill = `<span class="mm-role-badge" style="background:rgba(245,158,11,0.16);color:#f59e0b;border-color:rgba(245,158,11,0.45);">⚠️ ${de ? "Node fehlt (Models → Nodes)" : "Node missing (Models → Nodes)"}</span>`;
        } else if (instCount === list.length && pddNodeReady && pddLoadedFiles.length > 0) {
          statusPill = `<span class="mm-badge-ok">✓ ${de ? "Einsatzbereit" : "Ready"} (${instCount}/${list.length})</span>`;
        }
      } else if (instCount === list.length) {
        statusPill = `<span class="mm-badge-ok">✓ ${instCount}/${list.length}</span>`;
      }
      return `
        <details class="mm-card mm-opt-group" data-group="${escapeHtml(g.id)}" ${shouldOpen ? "open" : ""} style="margin-bottom:8px;">
          <summary class="mm-card-hdr" style="cursor:pointer; list-style:none; user-select:none;">
            <div>
              <strong>${g.icon} ${escapeHtml(g.title)}</strong>
              <div class="mm-card-sub">${escapeHtml(g.desc)}</div>
            </div>
            <div style="display:flex; align-items:center; gap:8px;">
              ${statusPill}
            </div>
          </summary>
          <div class="mm-items-list">${list.map((m) => renderVmRow(m, true)).join("")}</div>
        </details>
      `;
    }).join("");

    const optHtml = allOpt.length ? `
      <div style="margin-top:12px;">
        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-bottom:8px;">
          <div>
            <strong style="font-size:13.5px;">🧩 ${de ? "Optionale Erweiterungen (nach Feature gruppiert)" : "Optional Extensions (grouped by feature)"}</strong>
          </div>
          <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">
            <button type="button" class="secondary mm-opt-filter-btn active" data-filter="all" style="padding:3px 9px; font-size:11px;">${de ? "Alle" : "All"}</button>
            <button type="button" class="secondary mm-opt-filter-btn" data-filter="missing" style="padding:3px 9px; font-size:11px;">${de ? "Fehlt" : "Missing"}</button>
            <button type="button" class="secondary mm-opt-filter-btn" data-filter="installed" style="padding:3px 9px; font-size:11px;">${de ? "Installiert" : "Installed"}</button>
            <input type="text" id="mmOptSearchInput" placeholder="${de ? "Suchen (z.B. pdd, wan)…" : "Search (e.g. pdd, wan)…"}" style="width:170px; padding:3px 8px; font-size:11.5px; border-radius:6px; background:var(--bg); border:1px solid var(--line); color:var(--text);">
          </div>
        </div>
        <div id="mmOptGroupsWrap">${optGroupsHtml}</div>
      </div>
    ` : "";

    const platoHtml = renderPlatoSectionHtml(
      "h3",
      de ? "Plato's Keys & Custom Nodes (MiniMax H3)" : "Plato's Keys & Custom Nodes (MiniMax H3)",
      [
        { id: "ComfyUI-H3-Text-Encoders", desc: "MiniMax H3", installed: Boolean((state.lastPlato || {}).h3_installed) },
        { id: "ComfyUI-MiniMaxH3-Director", desc: de ? "MiniMax H3 Lipsync & Director" : "MiniMax H3 Lipsync & Director", installed: Boolean((state.lastPlato || {}).h3_director_installed) },
      ]
    );

    if (seq !== undefined && seq !== state.renderSeq) return;
    container.innerHTML = `
      <div class="mm-toolbar">
        <div class="mm-note">
          ℹ️ ${de
            ? "Alle VideoMaker-Pakete im Überblick — jeweils sortiert nach <b>Models</b>, <b>Text-Encoder</b>, <b>VAE</b> &amp; <b>LoRA</b>."
            : "All VideoMaker packages at a glance — sorted by <b>Models</b>, <b>Text-Encoder</b>, <b>VAE</b> &amp; <b>LoRA</b>."}
        </div>
      </div>
      <div class="mm-grid">${cardsHtml}</div>
      ${optHtml}
      ${platoHtml}
    `;

    bindPlatoAndNodeActions(container);

    const optWrap = container.querySelector("#mmOptGroupsWrap");
    if (optWrap) {
      let curFilter = "all";
      const searchIn = container.querySelector("#mmOptSearchInput");
      const filterBtns = Array.from(container.querySelectorAll(".mm-opt-filter-btn"));
      const applyOptFilter = () => {
        const q = (searchIn?.value || "").trim().toLowerCase();
        optWrap.querySelectorAll(".mm-opt-group").forEach((grp) => {
          let visibleInGrp = 0;
          grp.querySelectorAll(".mm-item-row").forEach((row) => {
            const isInst = row.dataset.installed === "1";
            const matchFilter = curFilter === "all" || (curFilter === "installed" && isInst) || (curFilter === "missing" && !isInst);
            const matchSearch = !q || (row.dataset.search || "").includes(q);
            const show = matchFilter && matchSearch;
            row.style.display = show ? "" : "none";
            if (show) visibleInGrp++;
          });
          grp.style.display = visibleInGrp > 0 ? "" : "none";
          if ((q || curFilter !== "all") && visibleInGrp > 0) grp.open = true;
        });
      };
      filterBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
          curFilter = btn.dataset.filter || "all";
          filterBtns.forEach((b) => b.classList.toggle("active", b === btn));
          applyOptFilter();
        });
      });
      if (searchIn) searchIn.addEventListener("input", applyOptFilter);
    }

    container.querySelectorAll(".mm-card").forEach((card) => {
      const hintEl = card.querySelector(".mm-card-hint");
      const chks = Array.from(card.querySelectorAll(".mm-hf-chk"));
      if (!chks.length) return;

      const updateHint = (autoSelected = false) => {
        if (!hintEl) return;
        const anyModelChecked = chks.some((c) => c.dataset.role === "model" && c.checked);
        const missingDeps = chks.filter((c) => !c.disabled && (c.dataset.role === "text_encoder" || c.dataset.role === "vae") && !c.checked);
        if (anyModelChecked && missingDeps.length > 0) {
          hintEl.className = "mm-card-hint";
          hintEl.textContent = de
            ? "⚠️ Zugehöriger Text-Encoder / VAE ist noch nicht installiert und nicht ausgewählt (außer du nutzt Plato's Key)."
            : "⚠️ Required Text-Encoder / VAE is not installed and unchecked (unless using Plato's Key).";
          hintEl.style.display = "block";
        } else if (autoSelected) {
          hintEl.className = "mm-card-hint is-info";
          hintEl.textContent = de
            ? "ℹ️ Fehlender Text-Encoder & VAE wurden automatisch mit ausgewählt."
            : "ℹ️ Missing required Text-Encoder & VAE were auto-selected.";
          hintEl.style.display = "block";
        } else {
          hintEl.style.display = "none";
        }
      };

      chks.forEach((chk) => {
        chk.addEventListener("change", () => {
          let autoSelected = false;
          if (chk.checked && chk.dataset.role === "model") {
            chks.forEach((dep) => {
              if (!dep.disabled && (dep.dataset.role === "text_encoder" || dep.dataset.role === "vae") && !dep.checked) {
                dep.checked = true;
                autoSelected = true;
              }
            });
          }
          updateHint(autoSelected);
        });
      });
    });

    const startVmDl = async (modelsToDl, btnEl) => {
      if (!modelsToDl || !modelsToDl.length) return;
      if (btnEl) btnEl.disabled = true;
      setProgress(true, 0, de ? `Starte Download (${modelsToDl[0]})…` : `Starting download (${modelsToDl[0]})…`, "0%", true, "vm");
      try {
        const res = await fetch("/api/video/models/download", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ models: modelsToDl, target_dir: targetDir }),
        });
        const d = await res.json();
        if (!res.ok || d.error) throw new Error(d.error || `HTTP ${res.status}`);
        if (state.vmPollTimer) clearInterval(state.vmPollTimer);
        state.vmPollTimer = setInterval(async () => {
          try {
            const pr = await fetch("/api/video/models/download_progress");
            const p = await pr.json();
            const isDownloading = Boolean(p.is_downloading ?? p.active);
            const pct = Number(p.progress_pct ?? p.percent ?? 0);
            if (isDownloading && !p.done && !p.error) {
              const stats = p.speed_mbps ? `${pct}% • ${p.speed_mbps} MB/s` : `${pct}%`;
              setProgress(true, pct, `${de ? "Lade" : "Downloading"}: ${p.current_file || "..."}`, stats, true, "vm");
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

    container.querySelectorAll(".mm-vm-dl-tier").forEach((btn) => {
      btn.addEventListener("click", () => {
        try {
          const list = JSON.parse(btn.dataset.models || "[]");
          startVmDl(list, btn);
        } catch (_) {}
      });
    });
    container.querySelectorAll(".mm-vm-dl-one").forEach((btn) => {
      btn.addEventListener("click", () => startVmDl([btn.dataset.name], btn));
    });
  }

  // ---------------------------------------------------------------------------
  // Tab Switching & Initialization
  // ---------------------------------------------------------------------------
  function renderActiveSubTab() {
    const content = $("mmContent");
    if (!content) return;
    const seq = ++state.renderSeq;
    document.querySelectorAll("#mmSubTabs .mm-subtab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.mmTab === state.activeSubTab);
    });
    if (state.activeSubTab === "image") renderImageTab(content, seq);
    else if (state.activeSubTab === "image-edit") renderImageEditTab(content, seq);
    else if (state.activeSubTab === "video") renderVideoTab(content, seq);
    else if (state.activeSubTab === "music") renderMusicTab(content, seq);
    else if (state.activeSubTab === "nodes") renderNodesTab(content, seq);
  }

  async function renderNodesTab(container, seq) {
    const de = isDe();
    container.innerHTML = `<div class="mm-loading">${de ? "Prüfe ComfyUI Custom Nodes…" : "Checking ComfyUI custom nodes…"}</div>`;
    try {
      const musicTimeout = new Promise((resolve) => setTimeout(() => resolve(null), 3000));
      const [nodesRes, musicSt] = await Promise.all([
        fetch("/api/check_nodes")
          .then(async (r) => {
            if (!r.ok) return { _httpError: r.status };
            return r.json();
          })
          .catch(() => null),
        Promise.race([fetch("/api/music/status").then((r) => r.json()).catch(() => null), musicTimeout]),
      ]);
      if (nodesRes && nodesRes._httpError) {
        container.innerHTML = `<div class="mm-card"><div class="mm-card-hdr"><span>🧩 ComfyUI Nodes</span></div><div style="font-size:12.5px;color:var(--mute);padding:4px 0;">${de ? `Fehler beim Prüfen der Nodes (HTTP ${nodesRes._httpError}).` : `Failed to check nodes (HTTP ${nodesRes._httpError}).`} <button type="button" class="btn-action" id="mmBtnNodesRetry" style="margin-left:8px;padding:3px 10px;font-size:11.5px;">↻ ${de ? "Erneut prüfen" : "Retry"}</button></div></div>`;
        container.querySelector("#mmBtnNodesRetry")?.addEventListener("click", () => renderActiveSubTab());
        return;
      }
      if (!nodesRes || !nodesRes.comfy_online) {
        container.innerHTML = `<div class="mm-card"><div class="mm-card-hdr"><span>🧩 ComfyUI Nodes</span></div><div style="font-size:12.5px;color:var(--mute);padding:4px 0;">${de ? "ComfyUI ist nicht erreichbar. Bitte ComfyUI starten und Status prüfen." : "ComfyUI is offline. Please start ComfyUI and refresh."} <button type="button" class="btn-action" id="mmBtnNodesRetry" style="margin-left:8px;padding:3px 10px;font-size:11.5px;">↻ ${de ? "Erneut prüfen" : "Retry"}</button></div></div>`;
        container.querySelector("#mmBtnNodesRetry")?.addEventListener("click", () => renderActiveSubTab());
        if (state.nodesRetryTimer) clearTimeout(state.nodesRetryTimer);
        state.nodesRetryTimer = setTimeout(() => {
          if (state.activeSubTab === "nodes" && document.getElementById("moduleModelsView")?.style.display !== "none") {
            renderNodesTab(container);
          }
        }, 3000);
        return;
      }
      if (state.nodesRetryTimer) {
        clearTimeout(state.nodesRetryTimer);
        state.nodesRetryTimer = null;
      }
      const packs = Array.isArray(nodesRes.all_packs) ? nodesRes.all_packs : [];
      const optPacks = Array.isArray(nodesRes.optional_packs) ? nodesRes.optional_packs : [];
      const allKnownPacks = packs.concat(optPacks);
      if (Array.isArray(state.pendingInstalledPackIds) && state.pendingInstalledPackIds.length > 0) {
        const allLoadedNow = state.pendingInstalledPackIds.every((pid) => {
          const found = allKnownPacks.find((p) => p.id === pid);
          return found && found.installed;
        });
        if (allLoadedNow) {
          state.pendingInstalledPackIds = [];
          const rb = $("mmRestartBanner");
          if (rb) rb.style.display = "none";
          if (typeof window.setComfyRestartNeeded === "function") {
            window.setComfyRestartNeeded(false, "models");
          }
          setProgress(false, 0, "", "");
        }
      }
      const conflicts = Array.isArray(nodesRes.node_conflicts) ? nodesRes.node_conflicts : [];
      const missingIds = packs.filter((p) => !p.installed).map((p) => p.id);
      const renderPackRow = (p) => {
        const desc = de ? (p.description_de || "") : (p.description_en || "");
        const reqFor = de ? (p.required_for_de || "") : (p.required_for_en || "");
        const featureTag = de ? (p.feature_de || "") : (p.feature_en || "");
        const badge = p.installed
          ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
          : `<button type="button" class="btn-action mm-node-install-one" data-id="${escapeHtml(p.id)}" style="padding:4px 10px;font-size:11.5px;">⬇ ${de ? "Installieren" : "Install"}</button>`;
        const missText = !p.installed && Array.isArray(p.missing_nodes) && p.missing_nodes.length
          ? `<span class="mm-item-size" style="color:var(--warn,#f59e0b);white-space:nowrap;" title="${escapeHtml(`${de ? "Fehlt" : "Missing"}: ${p.missing_nodes.join(", ")}`)}">${p.missing_nodes.length}/${p.total_nodes || p.missing_nodes.length} ${de ? "fehlen" : "missing"}</span>`
          : `<span class="mm-item-size" style="white-space:nowrap;">${p.total_nodes || 0} Nodes</span>`;
        const hintHtml = desc
          ? `<div style="font-size:11px;color:var(--mute);margin-top:2px;">${escapeHtml(desc)}</div>`
          : "";
        const roleBadge = p.required
          ? `<span class="mm-role-badge" style="background:rgba(245,158,11,0.16);color:#f59e0b;border-color:rgba(245,158,11,0.45);">${de ? "Pflicht" : "Required"}</span>`
          : reqFor
            ? `<span class="mm-role-badge" style="background:rgba(167,139,250,0.16);color:#c4b5fd;border-color:rgba(167,139,250,0.45);">${escapeHtml(reqFor)}</span>`
            : `<span class="mm-role-badge">Optional</span>`;
        const featurePill = featureTag
          ? `<span class="mm-role-badge" style="background:rgba(56,189,248,0.10);color:#7dd3fc;border-color:rgba(56,189,248,0.28);font-weight:500;">${escapeHtml(featureTag)}</span>`
          : "";
        return `
          <div class="mm-item-row ${p.installed ? "installed" : ""}">
            <div class="mm-item-left" style="flex-direction:column;align-items:flex-start;gap:2px;">
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                ${roleBadge}
                ${featurePill}
                <span class="mm-item-name" title="${escapeHtml(desc)}">${escapeHtml(p.name)}</span>
              </div>
              ${hintHtml}
            </div>
            <div class="mm-item-right" style="justify-content:flex-end;align-items:center;gap:10px;flex-wrap:nowrap;margin-left:auto;flex-shrink:0;">
              ${missText}
              ${badge}
            </div>
          </div>`;
      };
      const packRows = packs.map(renderPackRow).join("");
      const optPackRows = optPacks.map(renderPackRow).join("");
      const optSectionHtml = optPacks.length ? `
        <div class="mm-card">
          <div class="mm-card-hdr"><span>🎬 ${de ? "Optionale Node-Pakete (Video / OBVPM Timeline / Plato's Keys)" : "Optional Node Packs (Video / OBVPM Timeline / Plato's Keys)"}</span><span style="font-size:12px;color:var(--mute);font-weight:400">${de ? "1-Klick-Installation (WSL & natives Windows)" : "1-click install (WSL & native Windows)"}</span></div>
          <div class="mm-items-list">${optPackRows}</div>
        </div>` : "";
      const conflictHtml = conflicts.length ? `
        <div class="mm-card" style="border-color: rgba(245, 158, 11, 0.45);">
          <div class="mm-card-hdr"><span>⚠️ ${de ? "Kompatibilitäts-Hinweise (MiniMax H3)" : "Compatibility Notices (MiniMax H3)"}</span></div>
          <div class="mm-items-list">
            ${conflicts.map((c) => {
              const color = c.severity === "error" ? "#ef4444" : "#f59e0b";
              const msg = de ? (c.message_de || "") : (c.message_en || "");
              return `<div class="mm-item-row" style="border-left:3px solid ${color};">
                <div class="mm-item-left" style="flex-direction:column;align-items:flex-start;gap:3px;">
                  <div style="display:flex;align-items:center;gap:8px;">
                    <span class="mm-role-badge" style="background:${color}22;color:${color};border-color:${color}55;">${c.severity === "error" ? (de ? "Konflikt" : "Conflict") : (de ? "Hinweis" : "Notice")}</span>
                    <span class="mm-item-name">${escapeHtml(c.title || c.id)}</span>
                  </div>
                  <div style="font-size:11.5px;color:var(--mute);">${escapeHtml(msg)}</div>
                </div>
              </div>`;
            }).join("")}
          </div>
        </div>` : "";

      const aceMissing = Array.isArray(musicSt?.ace_missing) ? musicSt.ace_missing : [];
      const aceNodeMissing = aceMissing.some((m) => String(m).includes("AceMusicFlashGenerateABC"));
      const aceCoreHtml = `
        <div class="mm-card">
          <div class="mm-card-hdr"><span>⚡ ComfyUI Core-Nodes (ACE Music V1 Flash)</span><span style="font-size:12px;color:var(--mute);font-weight:400">${de ? "Im ComfyUI-Core enthalten (ab v0.48.0)" : "Built into ComfyUI core (≥ v0.48.0)"}</span></div>
          <div class="mm-items-list">
            <div class="mm-item-row ${!aceNodeMissing ? "installed" : ""}">
              <div class="mm-item-left">
                <span class="mm-role-badge">Core</span>
                <span class="mm-item-name">AceMusicFlashGenerateABC · TextEncodeAceMusicFlash · EmptyAceMusicFlashLatentAudio</span>
              </div>
              <div class="mm-item-right">
                ${!aceNodeMissing
                  ? `<span class="mm-badge-ok">${de ? "✓ Vorhanden" : "✓ Available"}</span>`
                  : `<span class="mm-badge-req">${de ? "ComfyUI-Update nötig (≥ 0.48.0)" : "ComfyUI update required (≥ 0.48.0)"}</span>`}
              </div>
            </div>
          </div>
        </div>`;

      if (seq !== undefined && seq !== state.renderSeq) return;
      container.innerHTML = `
        <div class="mm-toolbar">
          <span style="font-size:12.5px;color:var(--mute);">${missingIds.length === 0 ? (de ? "✅ Alle erforderlichen Custom-Node-Pakete sind installiert." : "✅ All required custom node packs are installed.") : (de ? `⚠️ ${missingIds.length} Node-Paket(e) fehlen.` : `⚠️ ${missingIds.length} node pack(s) missing.`)}</span>
          ${missingIds.length > 0 ? `<button type="button" class="btn-primary" id="mmBtnNodesInstallAll">⬇ ${de ? "Alle fehlenden installieren" : "Install Missing"}</button>` : ""}
        </div>
        ${conflictHtml}
        <div class="mm-card">
          <div class="mm-card-hdr"><span>🧩 ${de ? "App Custom-Node-Pakete" : "App Custom Node Packs"}</span><span style="font-size:12px;color:var(--mute);font-weight:400">${escapeHtml(nodesRes.paths?.custom_nodes_dir || "")}</span></div>
          <div class="mm-items-list">${packRows}</div>
        </div>
        ${optSectionHtml}
        ${aceCoreHtml}`;

      async function runNodeInstall(packIds, btnEl) {
        if (!packIds.length) return;
        if (btnEl) btnEl.disabled = true;
        try {
          const res = await fetch("/api/install_nodes", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ pack_ids: packIds, lang: de ? "de" : "en" }),
          });
          const data = await res.json();
          if (!res.ok || data.error) {
            alert(data.error || "Install failed");
            if (btnEl) btnEl.disabled = false;
            return;
          }
          const timer = setInterval(async () => {
            try {
              const sr = await fetch("/api/install_nodes_status");
              const st = await sr.json();
              if (st.status === "running") {
                setProgress(true, 50, `${de ? "Installiere Nodes" : "Installing nodes"}: ${st.current_pack || ""}`, `${st.done_count || 0} / ${st.total || packIds.length}`, false, "nodes");
              } else {
                clearInterval(timer);
                if (btnEl) btnEl.disabled = false;
                if (st.status === "done") {
                  state.pendingInstalledPackIds = Array.from(
                    new Set([...(state.pendingInstalledPackIds || []), ...packIds])
                  );
                  setProgress(false, 100, `✓ ${de ? "Nodes installiert!" : "Nodes installed!"}`, "100%");
                  showRestartBanner();
                  renderActiveSubTab();
                } else {
                  setProgress(false, 0, `✖ ${st.error || "Node install failed"}`, "");
                }
              }
            } catch (_) {}
          }, 700);
        } catch (err) {
          alert("Install error: " + err);
          if (btnEl) btnEl.disabled = false;
        }
      }

      container.querySelector("#mmBtnNodesInstallAll")?.addEventListener("click", (ev) => runNodeInstall(missingIds, ev.currentTarget));
      container.querySelectorAll(".mm-node-install-one").forEach((btn) => {
        btn.addEventListener("click", () => runNodeInstall([btn.dataset.id], btn));
      });
    } catch (err) {
      console.error("[Models NodesTab]", err);
      container.innerHTML = `<div class="mm-card"><div class="mm-card-hdr">${de ? "Fehler beim Prüfen der Nodes." : "Failed to check nodes."}</div></div>`;
    }
  }

  async function renderMusicTab(container, seq) {
    const de = isDe();
    container.innerHTML = `<div class="mm-loading">${de ? "Lade MusicMaker-Modelle…" : "Loading MusicMaker models…"}</div>`;
    try {
      const musicTimeout = new Promise((resolve) => setTimeout(() => resolve(null), 3000));
      const [catRes, musicSt] = await Promise.all([
        fetch("/api/models/catalog").then((r) => r.json()).catch(() => null),
        Promise.race([fetch("/api/music/status").then((r) => r.json()).catch(() => null), musicTimeout]),
      ]);
      state.lastCatalog = catRes;
      const groups = ((catRes && Array.isArray(catRes.catalog)) ? catRes.catalog : []).filter((g) => g.category === "music");
      const groupsHtml = groups.map((group) => {
        const rowsHtml = (group.items || []).map((it) => `
          <div class="mm-item-row ${it.installed ? "installed" : ""}">
            <div class="mm-item-left">
              <input type="checkbox" class="mm-dl-chk" data-group="${escapeHtml(group.id)}" data-repo="${escapeHtml(it.repo)}" data-file="${escapeHtml(it.file)}" data-subdir="${escapeHtml(it.subdir)}" data-gated="${group.gated ? "1" : "0"}" ${it.installed ? "disabled" : "checked"}>
              <span class="mm-role-badge">${escapeHtml(it.role || "model")}</span>
              <span class="mm-item-name">${escapeHtml(it.label)}</span>
            </div>
            <div class="mm-item-right">
              ${it.size ? `<span class="mm-item-size">~${escapeHtml(it.size)}</span>` : ""}
              <span class="mm-item-size">${escapeHtml(it.subdir || "")}</span>
              ${it.installed
                ? `<span class="mm-badge-ok">${de ? "✓ Installiert" : "✓ Installed"}</span>`
                : `<span class="mm-badge-req">${de ? "Erforderlich" : "Required"}</span>`}
            </div>
          </div>
        `).join("");
        return `
          <div class="mm-card">
            <div class="mm-card-hdr"><span>🎵 ${escapeHtml(group.name)}</span><span style="font-size:12px;color:var(--mute);font-weight:400">${escapeHtml(group.desc || "")}</span></div>
            <div class="mm-items-list">${rowsHtml}</div>
          </div>`;
      }).join("");

      const mmReady = !!(musicSt && musicSt.minimax_ready);
      const mmMissing = Array.isArray(musicSt?.minimax_missing) ? musicSt.minimax_missing : [];
      const plenioOk = !!(musicSt && musicSt.plenio_api);
      const aceReady = !!(musicSt && musicSt.ace_ready);
      const enginesHtml = `
        <div class="mm-card">
          <div class="mm-card-hdr"><span>🎼 MusicMaker Engines</span><span style="font-size:12px;color:var(--mute);font-weight:400">${de ? "Status der verfügbaren Musik-Engines" : "Available music engine status"}</span></div>
          <div class="mm-items-list">
            <div class="mm-item-row ${plenioOk ? "installed" : ""}">
              <div class="mm-item-left">
                <span class="mm-role-badge">Engine</span>
                <span class="mm-item-name">YuE2 · Plenio API</span>
              </div>
              <div class="mm-item-right">
                ${plenioOk
                  ? `<span class="mm-badge-ok">${de ? "✓ Bereit" : "✓ Ready"}</span>`
                  : `<span class="mm-badge-req">${de ? "Node fehlt: Plenio" : "Missing node: Plenio"}</span><button type="button" class="btn-secondary mm-btn-goto-nodes" id="mmBtnGotoNodesForPlenio" style="margin-left:8px;padding:3px 8px;font-size:11px;" title="https://github.com/jplenio/Plenio-Music-Production-System">${de ? "Im Tab „Nodes“ installieren →" : "Install in Nodes tab →"}</button>`}
              </div>
            </div>
            <div class="mm-item-row ${mmReady ? "installed" : ""}">
              <div class="mm-item-left">
                <span class="mm-role-badge">Engine</span>
                <span class="mm-item-name">MiniMax Music 3</span>
              </div>
              <div class="mm-item-right">
                ${mmReady
                  ? `<span class="mm-badge-ok">${de ? "✓ Bereit" : "✓ Ready"}</span>`
                  : `<span class="mm-badge-req">${mmMissing.length ? `${de ? "Fehlt" : "Missing"}: ${escapeHtml(mmMissing.join(", "))}` : (de ? "Nicht bereit" : "Not ready")}</span>`}
              </div>
            </div>
            <div class="mm-item-row ${aceReady ? "installed" : ""}">
              <div class="mm-item-left">
                <span class="mm-role-badge">Engine</span>
                <span class="mm-item-name">ACE Music V1 Flash (ComfyUI)</span>
              </div>
              <div class="mm-item-right">
                ${aceReady
                  ? `<span class="mm-badge-ok">${de ? "✓ Bereit" : "✓ Ready"}</span>`
                  : `<span class="mm-badge-req">${Array.isArray(musicSt?.ace_missing) && musicSt.ace_missing.length ? escapeHtml(musicSt.ace_missing.join(", ")) : (de ? "Checkpoint fehlt" : "Checkpoint missing")}</span>`}
              </div>
            </div>
          </div>
        </div>`;

      if (seq !== undefined && seq !== state.renderSeq) return;
      container.innerHTML = `
        <div class="mm-toolbar">
          <button type="button" class="btn-primary mm-btn-dl-sel" id="mmMusicDlBtn">⬇ ${de ? "Ausgewählte herunterladen" : "Download Selected"}</button>
        </div>
        ${groupsHtml}
        ${enginesHtml}`;

      container.querySelector("#mmMusicDlBtn")?.addEventListener("click", (ev) => {
        const checked = [...container.querySelectorAll(".mm-dl-chk:checked:not(:disabled)")];
        startHfCatalogDownload(checked, ev.currentTarget);
      });
      container.querySelector("#mmBtnGotoNodesForPlenio")?.addEventListener("click", () => {
        state.activeSubTab = "nodes";
        renderActiveSubTab();
      });
    } catch (err) {
      console.error("[Models MusicTab]", err);
      container.innerHTML = `<div class="mm-card"><div class="mm-card-hdr">${de ? "Fehler beim Laden der MusicMaker-Modelle." : "Failed to load MusicMaker models."}</div></div>`;
    }
  }

  function updateTopNotice() {
    const topNotice = $("mmTopNotice");
    if (topNotice) {
      topNotice.innerHTML = isDe()
        ? "ℹ️ <b>Hinweis:</b> Modelle, Text-Encoder und VAEs, die hier nicht aufgeführt sind (z. B. eigene Checkpoints oder Community-Finetunes), können natürlich wie gewohnt direkt in den entsprechenden ComfyUI-Ordnern installiert werden."
        : "ℹ️ <b>Note:</b> Models, Text Encoders, and VAEs not listed here (such as custom checkpoints or community fine-tunes) can of course still be placed directly in your ComfyUI folders as usual.";
    }
  }

  function initModelsModule() {
    if (state.initialized) return;
    state.initialized = true;

    updateTopNotice();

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

  window.refreshModelsModule = () => {
    if (state.initialized) renderActiveSubTab();
  };

  window.clearModelsRestartState = () => {
    state.pendingInstalledPackIds = [];
    if (state.nodesRetryTimer) {
      clearTimeout(state.nodesRetryTimer);
      state.nodesRetryTimer = null;
    }
    ["mmRestartBanner", "nodesRestartBanner", "platoRestartBanner"].forEach((bid) => {
      const b = $(bid);
      if (b) b.style.display = "none";
    });
    const hasActivePoll = Boolean(state.hfPollTimer || state.platoPollTimer || state.iePollTimer || state.vmPollTimer);
    if (!hasActivePoll) {
      setProgress(false, 0, "", "");
    }
    if (typeof window.setComfyRestartNeeded === "function") {
      window.setComfyRestartNeeded(false, "models");
    }
    if (state.initialized) renderActiveSubTab();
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

  window.addEventListener("studio-language-changed", () => {
    updateTopNotice();
    if (state.initialized && document.getElementById("moduleModelsView")?.style.display !== "none") {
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
