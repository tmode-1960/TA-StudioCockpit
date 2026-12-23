/* thomo.ART StudioCockpit - DiscordGIF Module Controller */
(() => {
  "use strict";

  const state = {
    initialized: false,
    activeModule: "image",
    source: "local", // local | tenor | ai
    filter: "all",
    gifs: [],
    tenorGifs: [],
    pendingFileBase64: null,
    aiImageBase64: null,
    aiResultGif: null,
    aiPollTimer: null,
    aiStatus: null,
    settings: {},
  };

  const $ = (id) => document.getElementById(id);

  const escHtml = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const GIF_I18N = {
    de: {
      nav_gif: "DiscordGIF",
      btn_send_to_gif: "👾 Als Discord-GIF",
      btn_send_to_gif_title: "Aktuelles Bild im DiscordGIF AI-Studio animieren",
      tab_local: "📁 Meine GIFs",
      tab_tenor: "🌐 Tenor",
      tab_ai: "✨ AI-GIF",
      search_ph: "Suche nach Name, Tag oder Tenor...",
      filter_all: "Alle",
      filter_fav: "⭐ Favoriten",
      card_behavior: "Discord-Einfügen",
      paste_mode: "Einfüge-Modus",
      paste_file: "Datei (Clip)",
      paste_url: "Link (URL)",
      auto_send: "Sofort mit Enter absenden",
      hotkey_tip: "💡 Drücke Alt + G in Discord, klicke ein GIF an – es wird direkt eingefügt!",
      btn_gif_folder: "📁 GIF-Ordner",
      btn_reload: "🔄 Neu laden",
      card_add: "GIF hinzufügen",
      drop_gif: "📁 GIF hierher ziehen oder klicken",
      or_url: "Oder Web-URL",
      title_tags: "Titel & Tags",
      title_ph: "Titel (optional)",
      tags_ph: "Tags (kommagetrennt)",
      btn_save_gif: "💾 GIF speichern",
      card_ai_params: "AI-GIF Parameter",
      ai_model: "AI-Modell / Workflow",
      opt_minimax: "MiniMax H3 (Hailuo) • Action & Mimik",
      opt_ltx: "LTX-Video 2B • Schnelle Action",
      opt_svd: "SVD-XT • Sanfte Animation",
      ai_res: "Auflösung & VRAM",
      opt_res_high: "Hoch (576×576 • 16 GB+)",
      opt_res_standard: "Standard (512×512 • 8–12 GB)",
      opt_res_fast: "Schnell / Eco (480×272 • 6–8 GB)",
      ai_motion: "Motion-Intensität",
      ai_frames: "Frames",
      ai_pingpong: "Nahtloser Ping-Pong Loop",
      ai_reverse: "Rückwärts abspielen",
      gallery_title: "GIF-Sammlung",
      gallery_tenor: "Discord / Tenor Suche",
      ai_studio_title: "AI Image-to-GIF Studio",
      ai_source_img: "Ausgangsbild (PNG/JPG/WebP)",
      ai_drop_img: "Bild hierher ziehen oder klicken",
      ai_drop_sub: "Oder direkt aus dem Bilder-Studio senden",
      btn_remove: "✕ Entfernen",
      ai_motion_prompt: "Bewegungs-Prompt (Action)",
      ai_prompt_ph: "z. B. eating popcorn, chewing, smiling...",
      idea_popcorn: "🍿 Popcorn",
      idea_laugh: "😂 Lachen",
      idea_wave: "👋 Winken",
      idea_clap: "👏 Klatschen",
      idea_dance: "💃 Tanzen",
      ai_title_opt: "Titel (optional)",
      ai_title_ph: "z. B. Popcorn Snack",
      ai_overlay: "Text-Overlay hinzufügen",
      ov_bottom: "Unten",
      ov_top: "Oben",
      ov_fade: "✨ Fade-In",
      ov_delayed: "⏳ Verzögert",
      ov_static: "Statisch",
      ov_text_ph: "Text für Overlay...",
      btn_ai_generate: "🚀 Discord-GIF generieren",
      btn_cancel: "Abbrechen",
      ai_generating: "Generiere...",
      ai_working: "Arbeite...",
      ai_result_done: "✅ Discord-GIF erstellt!",
      btn_send_discord: "💬 In Discord einfügen",
      btn_to_collection: "📁 Zur Sammlung",
      settings_gif_dir: "Lokaler GIF-Ordner (eigene GIFs)",
      settings_gif_dir_ph: "z. B. D:\\Bilder\\MyGIFs",
      btn_browse: "📁 Durchsuchen",
      discord_checking: "Discord: Prüfe...",
      discord_connected: "Discord: Verbunden",
      discord_offline: "Discord: Nicht offen",
      comfy_online: "ComfyUI: Online",
      comfy_offline: "ComfyUI: Offline",
      models_ok: "✅ Alle benötigten Modelle installiert",
      models_missing: "⚠️ Fehlende ComfyUI-Modelle:",
      btn_download: "Herunterladen",
      url_ph: "https://.../beispiel.gif",
      alt_preview: "Vorschau",
      alt_result: "Ergebnis",
      card_save_title: "In Sammlung speichern",
      card_fav_title: "Favorit",
      card_del_title: "Löschen",
      folder_default: "Standard-Sammlung (lokal)",
      folder_prefix: "Ordner:",
      no_gifs: "Keine GIFs gefunden.",
      searching_tenor: "Suche auf Tenor...",
      tenor_err: "Tenor-Suche fehlgeschlagen.",
      msg_need_img: "Bitte zuerst ein Ausgangsbild wählen.",
      msg_gif_done: "Discord-GIF erfolgreich generiert!",
      msg_gif_saved: "GIF gespeichert!",
      msg_gif_deleted: "GIF gelöscht",
      msg_gif_dl: "GIF heruntergeladen!",
      msg_folder_upd: "GIF-Ordner aktualisiert",
      msg_copied: "In Zwischenablage kopiert!",
      msg_need_file_url: "Bitte eine GIF-Datei oder URL angeben.",
      msg_adopted: "Bild an DiscordGIF AI-Studio übergeben!",
      msg_no_viewer_img: "Kein Bild im Viewer ausgewählt.",
      adopted_label: "Übernommen aus Bilder-Studio",
      err_load_gifs: "Fehler beim Laden der GIFs",
      err_dl_failed: "Download fehlgeschlagen",
      err_send_failed: "Senden fehlgeschlagen",
      err_send_discord: "Fehler beim Senden an Discord",
      err_start_failed: "Start fehlgeschlagen",
      err_adopt_img: "Bild konnte nicht übernommen werden.",
    },
    en: {
      nav_gif: "DiscordGIF",
      btn_send_to_gif: "👾 To Discord GIF",
      btn_send_to_gif_title: "Animate current image in DiscordGIF AI Studio",
      tab_local: "📁 My GIFs",
      tab_tenor: "🌐 Tenor",
      tab_ai: "✨ AI GIF",
      search_ph: "Search by name, tag or Tenor...",
      filter_all: "All",
      filter_fav: "⭐ Favorites",
      card_behavior: "Discord Insert",
      paste_mode: "Paste Mode",
      paste_file: "File (Clip)",
      paste_url: "Link (URL)",
      auto_send: "Auto-send with Enter",
      hotkey_tip: "💡 Press Alt + G in Discord, click a GIF – it pastes right in!",
      btn_gif_folder: "📁 GIF Folder",
      btn_reload: "🔄 Reload",
      card_add: "Add GIF",
      drop_gif: "📁 Drop GIF here or click",
      or_url: "Or Web URL",
      title_tags: "Title & Tags",
      title_ph: "Title (optional)",
      tags_ph: "Tags (comma-separated)",
      btn_save_gif: "💾 Save GIF",
      card_ai_params: "AI GIF Parameters",
      ai_model: "AI Model / Workflow",
      opt_minimax: "MiniMax H3 (Hailuo) • Action & Expressions",
      opt_ltx: "LTX-Video 2B • Fast Action",
      opt_svd: "SVD-XT • Gentle Animation",
      ai_res: "Resolution & VRAM",
      opt_res_high: "High (576×576 • 16 GB+)",
      opt_res_standard: "Standard (512×512 • 8–12 GB)",
      opt_res_fast: "Fast / Eco (480×272 • 6–8 GB)",
      ai_motion: "Motion Intensity",
      ai_frames: "Frames",
      ai_pingpong: "Seamless Ping-Pong Loop",
      ai_reverse: "Play in Reverse",
      gallery_title: "GIF Collection",
      gallery_tenor: "Discord / Tenor Search",
      ai_studio_title: "AI Image-to-GIF Studio",
      ai_source_img: "Source Image (PNG/JPG/WebP)",
      ai_drop_img: "Drop image here or click",
      ai_drop_sub: "Or send directly from Image Studio",
      btn_remove: "✕ Remove",
      ai_motion_prompt: "Motion Prompt (Action)",
      ai_prompt_ph: "e.g. eating popcorn, chewing, smiling...",
      idea_popcorn: "🍿 Popcorn",
      idea_laugh: "😂 Laugh",
      idea_wave: "👋 Wave",
      idea_clap: "👏 Clap",
      idea_dance: "💃 Dance",
      ai_title_opt: "Title (optional)",
      ai_title_ph: "e.g. Popcorn Snack",
      ai_overlay: "Add Text Overlay",
      ov_bottom: "Bottom",
      ov_top: "Top",
      ov_fade: "✨ Fade-In",
      ov_delayed: "⏳ Delayed",
      ov_static: "Static",
      ov_text_ph: "Overlay text...",
      btn_ai_generate: "🚀 Generate Discord GIF",
      btn_cancel: "Cancel",
      ai_generating: "Generating...",
      ai_working: "Working...",
      ai_result_done: "✅ Discord GIF created!",
      btn_send_discord: "💬 Paste to Discord",
      btn_to_collection: "📁 To Collection",
      settings_gif_dir: "Local GIF Folder (custom GIFs)",
      settings_gif_dir_ph: "e.g. D:\\Images\\MyGIFs",
      btn_browse: "📁 Browse",
      discord_checking: "Discord: Checking...",
      discord_connected: "Discord: Connected",
      discord_offline: "Discord: Not open",
      comfy_online: "ComfyUI: Online",
      comfy_offline: "ComfyUI: Offline",
      models_ok: "✅ All required models installed",
      models_missing: "⚠️ Missing ComfyUI models:",
      btn_download: "Download",
      url_ph: "https://.../example.gif",
      alt_preview: "Preview",
      alt_result: "Result",
      card_save_title: "Save to collection",
      card_fav_title: "Favorite",
      card_del_title: "Delete",
      folder_default: "Default collection (local)",
      folder_prefix: "Folder:",
      no_gifs: "No GIFs found.",
      searching_tenor: "Searching Tenor...",
      tenor_err: "Tenor search failed.",
      msg_need_img: "Please select a source image first.",
      msg_gif_done: "Discord GIF generated successfully!",
      msg_gif_saved: "GIF saved!",
      msg_gif_deleted: "GIF deleted",
      msg_gif_dl: "GIF downloaded!",
      msg_folder_upd: "GIF folder updated",
      msg_copied: "Copied to clipboard!",
      msg_need_file_url: "Please provide a GIF file or URL.",
      msg_adopted: "Image sent to DiscordGIF AI Studio!",
      msg_no_viewer_img: "No image selected in viewer.",
      adopted_label: "Sent from Image Studio",
      err_load_gifs: "Failed to load GIFs",
      err_dl_failed: "Download failed",
      err_send_failed: "Send failed",
      err_send_discord: "Error sending to Discord",
      err_start_failed: "Failed to start",
      err_adopt_img: "Could not adopt image.",
    },
  };

  function getLang() {
    let l = (document.documentElement.lang || "").toLowerCase();
    if (l !== "en" && l !== "de") {
      try { l = (localStorage.getItem("tAStudio.language") || "en").toLowerCase(); } catch (_) { l = "en"; }
    }
    return l.startsWith("en") ? "en" : "de";
  }

  function gt(key) {
    const lang = getLang();
    return (GIF_I18N[lang] && GIF_I18N[lang][key]) || GIF_I18N.de[key] || key;
  }

  function applyGifLanguage() {
    document.querySelectorAll("[data-gif-i18n]").forEach((el) => {
      if (el.id === "gifDropPrompt" && state.pendingFileBase64) return;
      if (el.id === "gifAiProgressText" && $("gifAiProgressBox")?.style.display === "block") return;
      const k = el.getAttribute("data-gif-i18n");
      if (k) el.textContent = gt(k);
    });
    document.querySelectorAll("[data-gif-i18n-ph]").forEach((el) => {
      const k = el.getAttribute("data-gif-i18n-ph");
      if (k) el.placeholder = gt(k);
    });
    document.querySelectorAll("[data-gif-i18n-title]").forEach((el) => {
      const k = el.getAttribute("data-gif-i18n-title");
      if (k) el.title = gt(k);
    });
    document.querySelectorAll("[data-gif-i18n-alt]").forEach((el) => {
      const k = el.getAttribute("data-gif-i18n-alt");
      if (k) el.alt = gt(k);
    });
    if ($("gifGalleryTitle")) {
      $("gifGalleryTitle").textContent = gt(state.source === "tenor" ? "gallery_tenor" : "gallery_title");
    }
    if ($("gifFolderHint")) {
      $("gifFolderHint").textContent = state.settings?.gif_dir
        ? `${gt("folder_prefix")} ${state.settings.gif_dir}`
        : gt("folder_default");
    }
    const aiInfo = $("gifAiImageInfo");
    if (aiInfo && aiInfo.dataset.i18nKey) {
      aiInfo.textContent = gt(aiInfo.dataset.i18nKey);
    }
    if (!state.initialized && $("gifDiscordStatusBadge")) {
      $("gifDiscordStatusBadge").textContent = gt("discord_checking");
    }
    if (state.initialized) {
      renderCategoryPills();
      if (state.source !== "ai") renderGifGrid();
      refreshGifStatus();
      if (state.source === "ai") refreshAiStatus();
    }
  }

  function notify(msg, type = "info") {
    if (typeof window.showToast === "function") {
      window.showToast(msg, type);
      return;
    }
    const container = $("toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = msg;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3500);
  }

  async function _parseApiResponse(res) {
    const text = await res.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : {};
    } catch (_) {
      data = null;
    }
    if (!res.ok) {
      return { ok: false, error: (data && data.error) || `HTTP ${res.status}` };
    }
    return data ?? { ok: true };
  }

  async function apiGet(url) {
    const res = await fetch(url);
    return _parseApiResponse(res);
  }

  async function apiPost(url, payload = {}) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    return _parseApiResponse(res);
  }

  // -------------------------------------------------------------------------
  // Studio Header Module Switcher (Image is ALWAYS default on startup)
  // -------------------------------------------------------------------------
  function syncMusicMakerFrame() {
    const frame = $("musicMakerFrame");
    if (!frame || !frame.contentWindow) return;
    try {
      const themeBase = localStorage.getItem("tAStudio.themeBase") || "midnight";
      const themeAccent = localStorage.getItem("tAStudio.themeAccent") || "violet";
      const customAccent = localStorage.getItem("tAStudio.themeCustomAccent") || "";
      const lang = document.documentElement.lang || "de";
      frame.contentWindow.postMessage({
        type: "studio-sync",
        themeBase,
        themeAccent,
        customAccent,
        lang,
      }, "*");
    } catch (_) {}
  }
  window.syncMusicMakerFrame = syncMusicMakerFrame;

  function switchStudioModule(moduleName) {
    state.activeModule = moduleName;
    try {
      localStorage.setItem("tAStudio.activeModule", moduleName);
    } catch (_) {}
    const imgView = $("moduleImageView");
    const imgEditView = $("moduleImageEditView");
    const gifView = $("moduleGifView");
    const galView = $("moduleGalleryView");
    const videoView = $("moduleVideoView");
    const musicView = $("moduleMusicView");
    const modelsView = $("moduleModelsView");
    if (imgView) imgView.style.display = moduleName === "image" ? "" : "none";
    if (imgEditView) imgEditView.style.display = moduleName === "image-edit" ? "" : "none";
    if (gifView) gifView.style.display = moduleName === "gif" ? "flex" : "none";
    if (galView) galView.style.display = moduleName === "gallery" ? "flex" : "none";
    if (videoView) videoView.style.display = moduleName === "video" ? "grid" : "none";
    if (musicView) musicView.style.display = moduleName === "music" ? "flex" : "none";
    if (modelsView) modelsView.style.display = moduleName === "models" ? "flex" : "none";

    document.querySelectorAll("#studioNav .studio-nav-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.module === moduleName);
    });
    const ddIcon = $("studioNavDropdownIcon");
    const ddLabel = $("studioNavDropdownLabel");
    const ddMenu = $("studioNavDropdownMenu");
    const activeBtn = document.querySelector(`#studioNav .studio-nav-btn[data-module="${moduleName}"]`);
    if (activeBtn) {
      const svg = activeBtn.querySelector("svg");
      const txt = activeBtn.querySelector("span");
      if (ddIcon) ddIcon.innerHTML = svg ? svg.outerHTML : "";
      if (ddLabel && txt) ddLabel.textContent = txt.textContent;
    }
    if (ddMenu) {
      ddMenu.querySelectorAll(".studio-nav-dropdown-item").forEach((item) => {
        item.classList.toggle("active", item.dataset.module === moduleName);
      });
    }

    if (moduleName === "gif") {
      initGifModule();
    } else if (moduleName === "music") {
      const frame = $("musicMakerFrame");
      if (frame) {
        if (!frame.getAttribute("src") && frame.dataset.src) {
          frame.addEventListener("load", syncMusicMakerFrame, { once: true });
          frame.setAttribute("src", frame.dataset.src);
        } else {
          syncMusicMakerFrame();
        }
      }
    }
    window.dispatchEvent(new CustomEvent("studio-module-changed", { detail: { module: moduleName } }));
  }
  window.switchStudioModule = switchStudioModule;

  // -------------------------------------------------------------------------
  // DiscordGIF Module Init & Data Loading
  // -------------------------------------------------------------------------
  async function initGifModule() {
    if (!state.initialized) {
      state.initialized = true;
      bindGifEvents();
    }
    await Promise.all([loadGifSettings(), refreshGifStatus(), loadLocalGifs()]);
  }

  async function refreshGifStatus() {
    try {
      const st = await apiGet("/api/gif/status");
      const badge = $("gifDiscordStatusBadge");
      if (badge) {
        badge.textContent = st.discord_found ? gt("discord_connected") : gt("discord_offline");
        badge.style.color = st.discord_found ? "var(--accent2)" : "var(--mute)";
      }
    } catch (_) {}
  }

  function renderAiModelStatusHint() {
    const hint = $("gifAiModelStatusHint");
    if (!hint) return;
    const st = state.aiStatus;
    if (!st || !st.online) {
      hint.style.display = "none";
      return;
    }
    const wfId = $("gifAiModelSelect")?.value || "minimax_h3";
    const wf = (st.workflows || []).find((w) => w.id === wfId);
    const reqs = wf?.required_files || [];
    if (!reqs.length) {
      hint.style.display = "none";
      return;
    }
    const byFolder = st.models_by_folder || {};
    const allModels = st.installed_models || [];
    const missing = [];
    for (const req of reqs) {
      const folder = req.folder_type || "";
      const pool = folder && byFolder[folder] ? byFolder[folder] : allModels;
      const cands = [req.filename || "", ...(req.alternatives || [])]
        .filter(Boolean)
        .map((c) => c.toLowerCase().replace(/\\/g, "/"));
      const found = pool.some((m) => {
        const ml = String(m).toLowerCase().replace(/\\/g, "/");
        return cands.some((c) => ml === c || ml.endsWith("/" + c));
      });
      if (!found) missing.push(req);
    }

    hint.style.display = "block";
    if (!missing.length) {
      hint.style.borderColor = "var(--accent2)";
      hint.style.color = "var(--accent2)";
      hint.textContent = gt("models_ok");
    } else {
      hint.style.borderColor = "var(--danger)";
      hint.style.color = "var(--text)";
      const itemsHtml = missing
        .map((mf) => {
          const fname = escHtml(mf.filename || mf.name || "?");
          const folder = escHtml(mf.folder_type || "checkpoints");
          const size = mf.size_str ? ` (${escHtml(mf.size_str)})` : "";
          const dl = mf.url
            ? ` · <a href="${escHtml(mf.url)}" target="_blank" rel="noopener" style="color:var(--accent); text-decoration:underline;">${escHtml(gt("btn_download"))}</a>`
            : "";
          return `<div style="margin-top:4px;">• <code>${fname}</code>${size}<br><span style="color:var(--mute);">→ ComfyUI/models/${folder}/</span>${dl}</div>`;
        })
        .join("");
      hint.innerHTML = `<div style="color:var(--danger); font-weight:600;">${escHtml(gt("models_missing"))}</div>${itemsHtml}`;
    }
  }

  async function refreshAiStatus() {
    try {
      const st = await apiGet("/api/gif/ai/status");
      state.aiStatus = st;
      const badge = $("gifAiStatusBadge");
      if (badge) {
        badge.textContent = st.online ? gt("comfy_online") : gt("comfy_offline");
        badge.style.color = st.online ? "var(--accent2)" : "var(--danger)";
      }
      renderAiModelStatusHint();
    } catch (_) {}
  }

  async function loadGifSettings() {
    try {
      const res = await apiGet("/api/gif/settings");
      if (res.ok && res.settings) {
        state.settings = res.settings;
        const mode = res.settings.paste_mode || "file";
        document.querySelectorAll("#gifPasteModeSeg button").forEach((b) => {
          b.classList.toggle("active", b.dataset.mode === mode);
        });
        const chkAuto = $("chkGifAutoSend");
        if (chkAuto) chkAuto.checked = Boolean(res.settings.auto_send);
        const hint = $("gifFolderHint");
        if (hint) {
          hint.textContent = res.settings.gif_dir ? `${gt("folder_prefix")} ${res.settings.gif_dir}` : gt("folder_default");
        }
      }
    } catch (_) {
    } finally {
      _aiPollInFlight = false;
    }
  }

  async function loadLocalGifs() {
    try {
      const res = await apiGet("/api/gif/list");
      if (res.ok) {
        state.gifs = res.gifs || [];
        renderCategoryPills();
        if (state.source === "local") renderGifGrid();
      }
    } catch (ex) {
      notify(gt("err_load_gifs"), "error");
    }
  }

  async function searchTenor(query = "") {
    const grid = $("gifGrid");
    if (grid) grid.innerHTML = `<div style="color:var(--mute); padding:16px;">${gt("searching_tenor")}</div>`;
    try {
      const res = await apiGet(`/api/gif/tenor/search?q=${encodeURIComponent(query)}&limit=32`);
      state.tenorGifs = res.gifs || [];
      if (state.source === "tenor") renderGifGrid();
    } catch (_) {
      if (grid) grid.innerHTML = `<div style="color:var(--danger); padding:16px;">${gt("tenor_err")}</div>`;
    }
  }

  function renderCategoryPills() {
    const wrap = $("gifCategoryPills");
    if (!wrap) return;
    const cats = new Set();
    state.gifs.forEach((g) => {
      if (g.category) cats.add(g.category);
    });
    const base = [
      { key: "all", label: gt("filter_all") },
      { key: "fav", label: gt("filter_fav") },
      ...Array.from(cats).map((c) => ({ key: `cat:${c}`, label: c })),
    ];
    wrap.innerHTML = "";
    base.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "pill-btn" + (state.filter === item.key ? " active" : "");
      btn.textContent = item.label;
      btn.onclick = () => {
        state.filter = item.key;
        renderCategoryPills();
        renderGifGrid();
      };
      wrap.appendChild(btn);
    });
  }

  function renderGifGrid() {
    const grid = $("gifGrid");
    const countBadge = $("gifCountBadge");
    if (!grid) return;

    const query = ($("gifSearchInput")?.value || "").trim().toLowerCase();
    let list = state.source === "tenor" ? state.tenorGifs : state.gifs;

    if (state.source === "local") {
      list = list.filter((g) => {
        if (state.filter === "fav" && !g.favorite) return false;
        if (state.filter.startsWith("cat:") && g.category !== state.filter.slice(4)) return false;
        if (!query) return true;
        const hay = `${g.title || ""} ${(g.tags || []).join(" ")} ${g.category || ""}`.toLowerCase();
        return hay.includes(query);
      });
    }

    if (countBadge) countBadge.textContent = `${list.length} GIFs`;
    if (!list.length) {
      grid.innerHTML = `<div style="color:var(--mute); padding:18px;">${gt("no_gifs")}</div>`;
      return;
    }

    grid.innerHTML = "";
    list.forEach((item) => {
      const card = document.createElement("div");
      card.className = "gif-card";
      const rawThumb = String(item.preview_url || item.url || "").trim();
      const thumbUrl = /^(https?:\/\/|\/)/i.test(rawThumb) ? escHtml(rawThumb) : "";
      const tagsText = Array.isArray(item.tags) ? item.tags.slice(0, 3).join(", ") : "";
      const safeTitle = escHtml(item.title || "GIF");
      const safeTagsOrCat = escHtml(tagsText || item.category || "Discord GIF");

      const saveTitle = escHtml(gt("card_save_title"));
      const favTitle = escHtml(gt("card_fav_title"));
      const delTitle = escHtml(gt("card_del_title"));

      card.innerHTML = `
        <div class="gif-card-thumb">
          <img src="${thumbUrl}" alt="${safeTitle}" loading="lazy">
          <div class="gif-card-overlay">
            ${
              state.source === "tenor"
                ? `<button type="button" class="gif-card-icon-btn" data-act="download" title="${saveTitle}">⬇️</button>`
                : `<button type="button" class="gif-card-icon-btn ${item.favorite ? "fav-active" : ""}" data-act="fav" title="${favTitle}">⭐</button>
                   <button type="button" class="gif-card-icon-btn" data-act="del" title="${delTitle}">🗑️</button>`
            }
          </div>
        </div>
        <div class="gif-card-meta">
          <div class="gif-card-title">${safeTitle}</div>
          <div class="gif-card-tags">${safeTagsOrCat}</div>
        </div>
      `;

      card.addEventListener("click", async (ev) => {
        const actBtn = ev.target.closest("[data-act]");
        if (actBtn) {
          ev.stopPropagation();
          const act = actBtn.dataset.act;
          if (act === "fav") {
            await apiPost("/api/gif/update", { id: item.id, favorite: !item.favorite });
            item.favorite = !item.favorite;
            renderGifGrid();
          } else if (act === "del") {
            const res = await apiPost("/api/gif/delete", { id: item.id });
            if (res.ok) {
              notify(gt("msg_gif_deleted"), "info");
              await loadLocalGifs();
            }
          } else if (act === "download") {
            const res = await apiPost("/api/gif/tenor/download", { url: item.url, title: item.title });
            if (res.ok) {
              notify(gt("msg_gif_dl"), "success");
              await loadLocalGifs();
            } else {
              notify(res.error || gt("err_dl_failed"), "error");
            }
          }
          return;
        }
        await sendGifToDiscord(item.id);
      });

      grid.appendChild(card);
    });
  }

  async function sendGifToDiscord(gifId) {
    try {
      const res = await apiPost("/api/gif/send", { id: gifId });
      if (res.ok) {
        notify(res.warning || res.message || gt("msg_copied"), res.warning ? "warn" : "success");
      } else {
        notify(res.error || gt("err_send_failed"), "error");
      }
    } catch (_) {
      notify(gt("err_send_discord"), "error");
    }
  }

  function switchGifSource(source) {
    state.source = source;
    document.querySelectorAll("#gifSourceSeg button").forEach((b) => {
      b.classList.toggle("active", b.dataset.source === source);
    });

    const isAi = source === "ai";
    const isLocal = source === "local";
    if ($("gifAddCard")) $("gifAddCard").style.display = isLocal ? "" : "none";
    if ($("gifBehaviorCard")) $("gifBehaviorCard").style.display = isAi ? "none" : "";
    if ($("gifAiSettingsCard")) $("gifAiSettingsCard").style.display = isAi ? "" : "none";
    if ($("gifCategoryPills")) $("gifCategoryPills").style.display = isLocal ? "" : "none";
    if ($("gifSearchBox")) $("gifSearchBox").style.display = isAi ? "none" : "";
    if ($("gifGalleryCard")) $("gifGalleryCard").style.display = isAi ? "none" : "flex";
    if ($("gifAiCard")) $("gifAiCard").style.display = isAi ? "flex" : "none";
    if ($("gifGalleryTitle")) {
      $("gifGalleryTitle").textContent = gt(source === "tenor" ? "gallery_tenor" : "gallery_title");
    }

    if (source === "tenor") {
      searchTenor($("gifSearchInput")?.value || "");
    } else if (source === "ai") {
      refreshAiStatus();
    } else {
      renderGifGrid();
    }
  }

  function setAiSourceImage(dataUrl, infoText = "", i18nKey = "") {
    state.aiImageBase64 = dataUrl;
    const prev = $("gifAiSourcePreview");
    const ph = $("gifAiDropPlaceholder");
    const btnClr = $("btnGifAiClearImg");
    const info = $("gifAiImageInfo");
    if (prev) {
      prev.src = dataUrl || "";
      prev.style.display = dataUrl ? "block" : "none";
    }
    if (ph) ph.style.display = dataUrl ? "none" : "";
    if (btnClr) btnClr.style.display = dataUrl ? "" : "none";
    if (info) {
      if (i18nKey) {
        info.dataset.i18nKey = i18nKey;
        info.textContent = gt(i18nKey);
      } else {
        delete info.dataset.i18nKey;
        info.textContent = infoText;
      }
    }
  }

  function readFileAsDataUrl(file, cb) {
    const reader = new FileReader();
    reader.onload = (e) => cb(e.target.result);
    reader.readAsDataURL(file);
  }

  async function startAiGifGeneration() {
    if (!state.aiImageBase64) {
      notify(gt("msg_need_img"), "warn");
      return;
    }
    const resMap = {
      high: [576, 576],
      standard: [512, 512],
      fast: [480, 272],
    };
    const [width, height] = resMap[$("gifAiResSelect")?.value || "high"] || [512, 512];

    const payload = {
      image_data: state.aiImageBase64,
      workflow_id: $("gifAiModelSelect")?.value || "minimax_h3",
      width,
      height,
      motion_bucket: parseInt($("gifAiMotionRange")?.value || "100", 10),
      frames: parseInt($("gifAiFramesSelect")?.value || "44", 10),
      fps: parseInt($("gifAiFpsSelect")?.value || "12", 10),
      loop_mode: $("chkGifAiPingPong")?.checked ? "pingpong" : "normal",
      reverse: Boolean($("chkGifAiReverse")?.checked),
      prompt: $("gifAiPromptInput")?.value || "",
      title: $("gifAiTitleInput")?.value || "",
      overlay_enabled: Boolean($("chkGifAiOverlay")?.checked),
      overlay_text: $("gifAiOverlayText")?.value || "",
      overlay_position: $("gifAiOverlayPos")?.value || "bottom",
      overlay_effect: $("gifAiOverlayEff")?.value || "fade_in",
    };

    const res = await apiPost("/api/gif/ai/generate", payload);
    if (!res.ok) {
      notify(res.error || gt("err_start_failed"), "error");
      return;
    }

    if ($("gifAiProgressText")) $("gifAiProgressText").textContent = gt("ai_generating");
    if ($("gifAiProgressBox")) $("gifAiProgressBox").style.display = "block";
    if ($("gifAiResultBox")) $("gifAiResultBox").style.display = "none";
    if ($("btnGifAiGenerate")) $("btnGifAiGenerate").disabled = true;
    if ($("btnGifAiCancel")) $("btnGifAiCancel").style.display = "";

    clearInterval(state.aiPollTimer);
    state.aiPollTimer = setInterval(pollAiGifProgress, 700);
  }

  let _aiPollInFlight = false;
  async function pollAiGifProgress() {
    if (_aiPollInFlight) return;
    _aiPollInFlight = true;
    try {
      const st = await apiGet("/api/gif/ai/progress");
      if ($("gifAiProgressText")) $("gifAiProgressText").textContent = st.status_text || gt("ai_working");
      if ($("gifAiProgressPct")) $("gifAiProgressPct").textContent = `${st.progress || 0}%`;
      if ($("gifAiProgressBar")) $("gifAiProgressBar").style.width = `${st.progress || 0}%`;

      if (!st.busy) {
        clearInterval(state.aiPollTimer);
        if ($("btnGifAiGenerate")) $("btnGifAiGenerate").disabled = false;
        if ($("btnGifAiCancel")) $("btnGifAiCancel").style.display = "none";

        if (st.error) {
          notify(st.error, "error");
        } else if (st.current_gif) {
          state.aiResultGif = st.current_gif;
          if ($("gifAiResultImg")) $("gifAiResultImg").src = st.current_gif.url;
          if ($("gifAiResultBox")) $("gifAiResultBox").style.display = "flex";
          notify(gt("msg_gif_done"), "success");
          await loadLocalGifs();
        }
      }
    } catch (_) {
    } finally {
      _aiPollInFlight = false;
    }
  }

  function bindGifEvents() {
    document.querySelectorAll("#gifSourceSeg button").forEach((btn) => {
      btn.addEventListener("click", () => switchGifSource(btn.dataset.source));
    });

    document.querySelectorAll("#gifPasteModeSeg button").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const mode = btn.dataset.mode;
        document.querySelectorAll("#gifPasteModeSeg button").forEach((b) => b.classList.toggle("active", b === btn));
        await apiPost("/api/gif/settings", { paste_mode: mode });
      });
    });

    $("chkGifAutoSend")?.addEventListener("change", async (e) => {
      await apiPost("/api/gif/settings", { auto_send: e.target.checked });
    });

    let searchTimer = null;
    $("gifSearchInput")?.addEventListener("input", () => {
      if (state.source === "tenor") {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => searchTenor($("gifSearchInput").value), 450);
      } else {
        renderGifGrid();
      }
    });

    $("btnGifReload")?.addEventListener("click", () => {
      refreshGifStatus();
      if (state.source === "tenor") searchTenor($("gifSearchInput")?.value || "");
      else loadLocalGifs();
    });

    $("btnGifSelectFolder")?.addEventListener("click", async () => {
      const btn = $("btnGifSelectFolder");
      if (btn) btn.disabled = true;
      try {
        const currentVal = String(state.settings?.gif_dir || "").trim();
        const url = currentVal ? `/api/browse_folder?initial=${encodeURIComponent(currentVal)}` : "/api/browse_folder";
        const res = await fetch(url);
        if (res.ok) {
          const data = await res.json();
          if (data.path) {
            await apiPost("/api/gif/settings", { gif_dir: data.path });
            await loadGifSettings();
            await loadLocalGifs();
            notify(gt("msg_folder_upd"), "success");
          }
        }
      } catch (e) {
        console.warn("GIF folder browse failed:", e);
      } finally {
        if (btn) btn.disabled = false;
      }
    });

    // Local GIF upload dropzone
    const drop = $("gifDropZone");
    const fileIn = $("gifFileInput");
    drop?.addEventListener("click", () => fileIn?.click());
    drop?.addEventListener("dragover", (e) => {
      e.preventDefault();
      drop.classList.add("dragover");
    });
    drop?.addEventListener("dragleave", () => drop.classList.remove("dragover"));
    drop?.addEventListener("drop", (e) => {
      e.preventDefault();
      drop.classList.remove("dragover");
      const f = e.dataTransfer?.files?.[0];
      if (f) {
        readFileAsDataUrl(f, (url) => {
          state.pendingFileBase64 = url;
          if ($("gifDropPrompt")) $("gifDropPrompt").textContent = `✅ ${f.name}`;
        });
      }
    });
    fileIn?.addEventListener("change", (e) => {
      const f = e.target.files?.[0];
      if (f) {
        readFileAsDataUrl(f, (url) => {
          state.pendingFileBase64 = url;
          if ($("gifDropPrompt")) $("gifDropPrompt").textContent = `✅ ${f.name}`;
        });
      }
    });

    $("btnGifSave")?.addEventListener("click", async () => {
      const url = ($("gifInputUrl")?.value || "").trim();
      if (!state.pendingFileBase64 && !url) {
        notify(gt("msg_need_file_url"), "warn");
        return;
      }
      const res = await apiPost("/api/gif/add", {
        data: state.pendingFileBase64,
        url,
        title: $("gifInputTitle")?.value || "",
        tags: $("gifInputTags")?.value || "",
      });
      if (res.ok) {
        state.pendingFileBase64 = null;
        if ($("gifDropPrompt")) $("gifDropPrompt").textContent = gt("drop_gif");
        if ($("gifInputUrl")) $("gifInputUrl").value = "";
        if ($("gifInputTitle")) $("gifInputTitle").value = "";
        if ($("gifInputTags")) $("gifInputTags").value = "";
        notify(gt("msg_gif_saved"), "success");
        await loadLocalGifs();
      }
    });

    // AI Studio events
    $("gifAiMotionRange")?.addEventListener("input", (e) => {
      if ($("gifAiMotionVal")) $("gifAiMotionVal").textContent = e.target.value;
    });

    const aiDrop = $("gifAiDropZone");
    const aiFile = $("gifAiFileInput");
    aiDrop?.addEventListener("click", () => aiFile?.click());
    aiDrop?.addEventListener("dragover", (e) => {
      e.preventDefault();
      aiDrop.classList.add("dragover");
    });
    aiDrop?.addEventListener("dragleave", () => aiDrop.classList.remove("dragover"));
    aiDrop?.addEventListener("drop", (e) => {
      e.preventDefault();
      aiDrop.classList.remove("dragover");
      const f = e.dataTransfer?.files?.[0];
      if (f) readFileAsDataUrl(f, (url) => setAiSourceImage(url, f.name));
    });
    aiFile?.addEventListener("change", (e) => {
      const f = e.target.files?.[0];
      if (f) readFileAsDataUrl(f, (url) => setAiSourceImage(url, f.name));
    });
    $("btnGifAiClearImg")?.addEventListener("click", () => setAiSourceImage(null, ""));

    document.querySelectorAll("#gifAiPromptPills .pill-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        if ($("gifAiPromptInput")) $("gifAiPromptInput").value = btn.dataset.prompt || "";
      });
    });

    $("chkGifAiOverlay")?.addEventListener("change", (e) => {
      const show = e.target.checked ? "" : "none";
      if ($("gifAiOverlayPos")) $("gifAiOverlayPos").style.display = show;
      if ($("gifAiOverlayEff")) $("gifAiOverlayEff").style.display = show;
      if ($("gifAiOverlayText")) $("gifAiOverlayText").style.display = show;
    });

    $("btnGifAiGenerate")?.addEventListener("click", startAiGifGeneration);
    $("gifAiModelSelect")?.addEventListener("change", () => {
      if (state.aiStatus) renderAiModelStatusHint();
      else refreshAiStatus();
    });
    $("btnGifAiCancel")?.addEventListener("click", async () => {
      await apiPost("/api/gif/ai/cancel", {});
    });
    $("btnGifAiSendResult")?.addEventListener("click", () => {
      if (state.aiResultGif?.id) sendGifToDiscord(state.aiResultGif.id);
    });
    $("btnGifAiOpenCollection")?.addEventListener("click", () => switchGifSource("local"));
  }

  // -------------------------------------------------------------------------
  // Bootstrap Header Navigation & Cross-Module Bridge (Image -> DiscordGIF)
  // -------------------------------------------------------------------------
  window.openDiscordGifFromHotkey = () => {
    switchStudioModule("gif");
  };

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("#studioNav .studio-nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchStudioModule(btn.dataset.module));
    });

    // Build & wire themed module dropdown menu from #studioNav buttons
    const ddWrap = $("studioNavDropdownWrap");
    const ddBtn = $("studioNavDropdownBtn");
    const ddMenu = $("studioNavDropdownMenu");
    function rebuildNavDropdownMenu() {
      if (!ddMenu) return;
      ddMenu.innerHTML = "";
      document.querySelectorAll("#studioNav .studio-nav-btn").forEach((btn) => {
        const mod = btn.dataset.module;
        const item = document.createElement("button");
        item.type = "button";
        item.className = "studio-nav-dropdown-item" + (btn.classList.contains("active") ? " active" : "");
        item.dataset.module = mod;
        item.setAttribute("role", "option");
        const svg = btn.querySelector("svg");
        const txt = btn.querySelector("span");
        item.innerHTML = `${svg ? svg.outerHTML : ""}<span>${txt ? txt.textContent : mod}</span>`;
        item.addEventListener("click", () => {
          ddMenu.hidden = true;
          if (ddBtn) ddBtn.setAttribute("aria-expanded", "false");
          switchStudioModule(mod);
        });
        ddMenu.appendChild(item);
      });
      const activeBtn = document.querySelector("#studioNav .studio-nav-btn.active");
      if (activeBtn) {
        const ddIcon = $("studioNavDropdownIcon");
        const ddLabel = $("studioNavDropdownLabel");
        const svg = activeBtn.querySelector("svg");
        const txt = activeBtn.querySelector("span");
        if (ddIcon) ddIcon.innerHTML = svg ? svg.outerHTML : "";
        if (ddLabel && txt) ddLabel.textContent = txt.textContent;
      }
    }
    rebuildNavDropdownMenu();
    if (ddBtn && ddMenu) {
      ddBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        const open = ddMenu.hidden;
        if (open) rebuildNavDropdownMenu();
        ddMenu.hidden = !open;
        ddBtn.setAttribute("aria-expanded", open ? "true" : "false");
      });
      document.addEventListener("click", (e) => {
        if (!ddMenu.hidden && ddWrap && !ddWrap.contains(e.target)) {
          ddMenu.hidden = true;
          ddBtn.setAttribute("aria-expanded", "false");
        }
      });
    }

    // Responsive header nav: switch to dropdown when tabs would overflow/scroll or collide
    (function initResponsiveStudioNav() {
      const header = document.querySelector("header");
      const nav = $("studioNav");
      if (!header || !nav) return;
      let neededWidth = 0;
      const measureOverflow = () => {
        const headerOver = Math.max(0, header.scrollWidth - header.clientWidth);
        const navOver = Math.max(0, nav.scrollWidth - nav.clientWidth);
        return headerOver + navOver;
      };
      const checkOverflow = () => {
        const isCompact = header.classList.contains("is-nav-compact");
        if (!isCompact) {
          const over = measureOverflow();
          if (over > 2) {
            neededWidth = header.clientWidth + over;
            header.classList.add("is-nav-compact");
          }
        } else if (neededWidth > 0 && header.clientWidth >= neededWidth + 20) {
          header.classList.remove("is-nav-compact");
          const over = measureOverflow();
          if (over > 2) {
            neededWidth = header.clientWidth + over;
            header.classList.add("is-nav-compact");
          }
        }
      };
      if (typeof ResizeObserver === "function") {
        const ro = new ResizeObserver(() => requestAnimationFrame(checkOverflow));
        ro.observe(header);
        ro.observe(nav);
      } else {
        window.addEventListener("resize", () => requestAnimationFrame(checkOverflow));
      }
      window.addEventListener("load", () => requestAnimationFrame(checkOverflow));
      window.addEventListener("studio-language-changed", () => {
        header.classList.remove("is-nav-compact");
        neededWidth = 0;
        rebuildNavDropdownMenu();
        requestAnimationFrame(checkOverflow);
      });
      requestAnimationFrame(checkOverflow);
    })();

    try {
      const savedMod = localStorage.getItem("tAStudio.activeModule");
      if (savedMod && savedMod !== "image" && ["image-edit", "gallery", "gif", "video", "music", "models"].includes(savedMod)) {
        setTimeout(() => switchStudioModule(savedMod), 0);
      }
    } catch (_) {}

    // Settings modal integration for GIF directory
    $("btnSettings")?.addEventListener("click", async () => {
      try {
        const res = await apiGet("/api/gif/settings");
        if (res.ok && res.settings && $("inpGifDir")) {
          $("inpGifDir").value = res.settings.gif_dir || "";
        }
      } catch (_) {}
    });

    $("btnBrowseGifDir")?.addEventListener("click", async () => {
      const btn = $("btnBrowseGifDir");
      const inp = $("inpGifDir");
      if (btn) btn.disabled = true;
      try {
        const currentVal = inp ? inp.value.trim() : "";
        const url = currentVal ? `/api/browse_folder?initial=${encodeURIComponent(currentVal)}` : "/api/browse_folder";
        const res = await fetch(url);
        if (res.ok) {
          const data = await res.json();
          if (data.path && inp) {
            inp.value = data.path;
            inp.dispatchEvent(new Event("change", { bubbles: true }));
          }
        }
      } catch (e) {
        console.warn("GIF settings folder browse failed:", e);
      } finally {
        if (btn) btn.disabled = false;
      }
    });

    $("btnSaveSettings")?.addEventListener("click", async () => {
      const inp = $("inpGifDir");
      if (!inp) return;
      try {
        await apiPost("/api/gif/settings", { gif_dir: inp.value.trim() });
        if (state.initialized) {
          await loadGifSettings();
          await loadLocalGifs();
        }
      } catch (_) {}
    });

    window.sendImageToDiscordGif = async function (dataUrl) {
      if (!dataUrl) return;
      if (typeof window.switchStudioModule === "function") {
        window.switchStudioModule("gif");
      }
      await initGifModule();
      switchGifSource("ai");
      setAiSourceImage(dataUrl, "", "adopted_label");
      notify(gt("msg_adopted"), "success");
    };

    $("btnSendToDiscordGif")?.addEventListener("click", async () => {
      const mainImg = $("mainPreview");
      const cmpImg = $("compareAfterImg");
      const imgEl = (mainImg && mainImg.style.display !== "none" && mainImg.src) ? mainImg : cmpImg;
      const src = imgEl?.src;
      if (!src) {
        notify(gt("msg_no_viewer_img"), "warn");
        return;
      }
      try {
        const resp = await fetch(src);
        const blob = await resp.blob();
        const reader = new FileReader();
        reader.onload = async (e) => {
          await window.sendImageToDiscordGif(e.target.result);
        };
        reader.readAsDataURL(blob);
      } catch (_) {
        notify(gt("err_adopt_img"), "error");
      }
    });

    $("btnSendToVideoMaker")?.addEventListener("click", async () => {
      const mainImg = $("mainPreview");
      const cmpImg = $("compareAfterImg");
      const imgEl = (mainImg && mainImg.style.display !== "none" && mainImg.src) ? mainImg : cmpImg;
      const src = imgEl?.src;
      if (!src) {
        notify(gt("msg_no_viewer_img"), "warn");
        return;
      }
      if (typeof window.sendImageToVideoMaker === "function") {
        await window.sendImageToVideoMaker(src, "quick");
      }
    });

    // Global right-click context menu for text selection & input/textarea fields
    initStudioTextContextMenu();

    // Sync language initially & on Studio language change
    applyGifLanguage();
    window.addEventListener("studio-language-changed", () => applyGifLanguage());
  });

  function initStudioTextContextMenu() {
    const menu = $("studioContextMenu");
    if (!menu) return;

    let ctxTarget = null;
    let ctxSelectedText = "";

    const hideMenu = () => {
      menu.style.display = "none";
    };

    const isEditableField = (el) => {
      if (!el) return false;
      if (el.tagName === "TEXTAREA") return !el.readOnly && !el.disabled;
      if (el.tagName === "INPUT") {
        const t = (el.type || "text").toLowerCase();
        return ["text", "search", "url", "email", "password", "number"].includes(t) && !el.readOnly && !el.disabled;
      }
      return Boolean(el.isContentEditable);
    };

    const isTextField = (el) =>
      Boolean(el && (el.tagName === "TEXTAREA" || (el.tagName === "INPUT" && ["text", "search", "url", "email", "password", "number"].includes((el.type || "text").toLowerCase()))));

    document.addEventListener("contextmenu", (ev) => {
      const target = ev.target;
      const editable = isEditableField(target);
      const textField = isTextField(target);

      let selText = "";
      if (textField && typeof target.selectionStart === "number") {
        selText = target.value.slice(target.selectionStart, target.selectionEnd);
      } else {
        selText = window.getSelection()?.toString() || "";
      }

      if (!selText && !textField) {
        hideMenu();
        return;
      }

      ev.preventDefault();
      ctxTarget = target;
      ctxSelectedText = selText;

      const copyBtn = menu.querySelector('[data-ctx="copy"]');
      const cutBtn = menu.querySelector('[data-ctx="cut"]');
      const pasteBtn = menu.querySelector('[data-ctx="paste"]');
      const selAllBtn = menu.querySelector('[data-ctx="selectAll"]');

      if (copyBtn) copyBtn.disabled = !selText;
      if (cutBtn) cutBtn.disabled = !editable || !selText;
      if (pasteBtn) pasteBtn.disabled = !editable;
      if (selAllBtn) selAllBtn.disabled = !textField;

      menu.style.display = "flex";
      const mw = menu.offsetWidth || 180;
      const mh = menu.offsetHeight || 140;
      const x = Math.min(ev.clientX, window.innerWidth - mw - 8);
      const y = Math.min(ev.clientY, window.innerHeight - mh - 8);
      menu.style.left = `${Math.max(6, x)}px`;
      menu.style.top = `${Math.max(6, y)}px`;
    });

    document.addEventListener("click", (ev) => {
      if (!menu.contains(ev.target)) hideMenu();
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") hideMenu();
    });

    menu.addEventListener("click", async (ev) => {
      const btn = ev.target.closest("[data-ctx]");
      if (!btn || btn.disabled) return;
      const act = btn.dataset.ctx;
      hideMenu();

      if (act === "copy") {
        try {
          await navigator.clipboard.writeText(ctxSelectedText);
        } catch (_) {
          document.execCommand("copy");
        }
      } else if (act === "cut" && isEditableField(ctxTarget)) {
        try {
          await navigator.clipboard.writeText(ctxSelectedText);
        } catch (_) {
          document.execCommand("copy");
        }
        if (typeof ctxTarget.selectionStart === "number") {
          const s = ctxTarget.selectionStart;
          const e = ctxTarget.selectionEnd;
          ctxTarget.setRangeText("", s, e, "end");
          ctxTarget.dispatchEvent(new Event("input", { bubbles: true }));
        }
      } else if (act === "paste" && isEditableField(ctxTarget)) {
        let clipText = null;
        try {
          const r = await fetch("/api/clipboard/read", { method: "POST" });
          if (r.ok) {
            const d = await r.json();
            if (d && d.ok && typeof d.text === "string") clipText = d.text;
          }
        } catch (_) {}
        if (clipText !== null) {
          if (typeof ctxTarget.selectionStart === "number") {
            const s = ctxTarget.selectionStart;
            const e = ctxTarget.selectionEnd;
            ctxTarget.setRangeText(clipText, s, e, "end");
            ctxTarget.dispatchEvent(new Event("input", { bubbles: true }));
          }
        } else {
          try {
            const fallbackText = await navigator.clipboard.readText();
            if (typeof ctxTarget.selectionStart === "number") {
              const s = ctxTarget.selectionStart;
              const e = ctxTarget.selectionEnd;
              ctxTarget.setRangeText(fallbackText, s, e, "end");
              ctxTarget.dispatchEvent(new Event("input", { bubbles: true }));
            }
          } catch (_) {
            ctxTarget.focus();
            document.execCommand("paste");
          }
        }
      } else if (act === "selectAll" && isTextField(ctxTarget)) {
        ctxTarget.focus();
        ctxTarget.select();
      }
    });
  }
})();
