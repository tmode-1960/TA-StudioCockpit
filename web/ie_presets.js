/* thomo.ART StudioCockpit - Image Edit Presets UI */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);

  let allPresets = [];
  let editingPresetId = null;
  let stagedPreviewData = null;
  let stagedPreviewRemoved = false;
  let stagedPreviewExistingUrl = "";

  const I18N = {
    de: {
      select_placeholder: "— Preset wählen —",
      select_title: "Gespeichertes Edit-Preset auswählen",
      btn_db: "Library",
      btn_db_title: "Gespeicherte Edit-Presets mit Vorschau durchsuchen",
      btn_save: "Speichern",
      btn_save_title: "Aktuellen positiven & negativen Edit-Prompt als Preset speichern",
      db_modal_title: "Edit-Preset-Bibliothek",
      search_ph: "Suche nach Name, Prompt oder Tag...",
      filter_all: "Alle Presets",
      filter_fav: "⭐ Favoriten",
      btn_new: "＋ Neu",
      btn_import: "📥 Import",
      btn_import_title: "Presets als JSON importieren (inkl. Vorschaubilder)",
      btn_export: "📤 Export",
      btn_export_title: "Alle Presets als JSON exportieren (inkl. Vorschaubilder)",
      import_run: "Importieren",
      import_ph: "Oder exportiertes Edit-Presets-JSON hier einfügen...",
      toast_import_empty: "Bitte zuerst eine JSON-Datei wählen oder JSON einfügen.",
      toast_import_ok: "{imported} Preset(s) importiert ({skipped} übersprungen, {previews} Vorschaubild(er)).",
      toast_import_err: "Import fehlgeschlagen.",
      toast_export_ok: "Presets exportiert.",
      save_modal_title: "💾 Edit-Preset speichern",
      edit_modal_title: "✏️ Edit-Preset bearbeiten",
      lbl_title: "Preset-Name",
      ph_title: "z. B. Comic Split-Screen",
      lbl_prompt: "Positiver Edit-Prompt",
      ph_prompt: "Edit-Anweisung eingeben...",
      lbl_negative: "Negativ-Prompt (optional)",
      ph_negative: "Optionaler Negativ-Prompt...",
      lbl_tags: "Tags (kommagetrennt, optional)",
      ph_tags: "z. B. comic, split, retusche",
      lbl_preview: "Vorschaubild (optional)",
      btn_preview_upload: "Vorschaubild hochladen",
      btn_preview_current: "Aktuelles Edit-Ergebnisbild als Vorschau verwenden",
      btn_preview_remove: "Vorschaubild entfernen",
      preview_none: "Kein Bild hinterlegt",
      preview_set: "Vorschau ausgewählt",
      preview_removed_staged: "Wird beim Speichern entfernt",
      preview_no_current: "Kein aktuelles Ergebnisbild im Image-Edit-Viewer verfügbar.",
      preview_saved_toast: "Vorschaubild gespeichert.",
      preview_removed_toast: "Vorschaubild entfernt.",
      preview_err_toast: "Vorschaubild konnte nicht gespeichert werden.",
      preview_zoom_title: "Klicken zum Vergrößern",
      btn_cancel: "Abbrechen",
      btn_confirm_save: "💾 Speichern",
      btn_use: "Übernehmen",
      btn_fav_title: "Favorit umschalten",
      btn_edit_title: "Preset bearbeiten",
      btn_del_title: "Preset löschen",
      empty_list: "Noch keine Edit-Presets gefunden.",
      toast_load_err: "Edit-Presets konnten nicht geladen werden.",
      toast_applied: "Preset „{title}“ geladen.",
      toast_saved: "Preset „{title}“ gespeichert.",
      toast_deleted: "Preset gelöscht.",
      toast_del_err: "Löschen fehlgeschlagen.",
      toast_need_prompt: "Bitte zuerst einen Edit-Prompt eingeben.",
      toast_save_err: "Speichern fehlgeschlagen.",
      confirm_delete: "Preset „{title}“ wirklich löschen?",
    },
    en: {
      select_placeholder: "— Select preset —",
      select_title: "Select a saved edit preset",
      btn_db: "Library",
      btn_db_title: "Browse saved edit presets with preview images",
      btn_save: "Save",
      btn_save_title: "Save current positive & negative edit prompt as a preset",
      db_modal_title: "Edit Preset Library",
      search_ph: "Search by name, prompt or tag...",
      filter_all: "All Presets",
      filter_fav: "⭐ Favorites",
      btn_new: "＋ New",
      btn_import: "📥 Import",
      btn_import_title: "Import presets from JSON (incl. previews)",
      btn_export: "📤 Export",
      btn_export_title: "Export all presets as JSON (incl. previews)",
      import_run: "Import",
      import_ph: "Or paste exported Edit Presets JSON here...",
      toast_import_empty: "Please choose a JSON file or paste JSON first.",
      toast_import_ok: "Imported {imported} preset(s) ({skipped} skipped, {previews} preview(s)).",
      toast_import_err: "Import failed.",
      toast_export_ok: "Presets exported.",
      save_modal_title: "💾 Save Edit Preset",
      edit_modal_title: "✏️ Edit Preset",
      lbl_title: "Preset Name",
      ph_title: "e.g. Comic Split-Screen",
      lbl_prompt: "Positive Edit Instruction",
      ph_prompt: "Enter edit instruction...",
      lbl_negative: "Negative Prompt (optional)",
      ph_negative: "Optional negative prompt...",
      lbl_tags: "Tags (comma-separated, optional)",
      ph_tags: "e.g. comic, split, retouch",
      lbl_preview: "Preview image (optional)",
      btn_preview_upload: "Upload preview image",
      btn_preview_current: "Use current Edit result image",
      btn_preview_remove: "Remove preview image",
      preview_none: "No image set",
      preview_set: "Preview selected",
      preview_removed_staged: "Will be removed on save",
      preview_no_current: "No current result image available in the Image Edit viewer.",
      preview_saved_toast: "Preview image saved.",
      preview_removed_toast: "Preview image removed.",
      preview_err_toast: "Failed to save preview image.",
      preview_zoom_title: "Click to enlarge",
      btn_cancel: "Cancel",
      btn_confirm_save: "💾 Save",
      btn_use: "Apply",
      btn_fav_title: "Toggle favorite",
      btn_edit_title: "Edit preset",
      btn_del_title: "Delete preset",
      empty_list: "No edit presets found yet.",
      toast_load_err: "Failed to load edit presets.",
      toast_applied: "Loaded preset \"{title}\".",
      toast_saved: "Saved preset \"{title}\".",
      toast_deleted: "Preset deleted.",
      toast_del_err: "Delete failed.",
      toast_need_prompt: "Please enter an edit instruction first.",
      toast_save_err: "Save failed.",
      confirm_delete: "Really delete preset \"{title}\"?",
    },
  };

  function getLang() {
    const htmlLang = (document.documentElement.lang || "").toLowerCase();
    if (htmlLang === "de" || htmlLang === "en") return htmlLang;
    try {
      const stored = localStorage.getItem("tAStudio.language");
      if (stored === "de" || stored === "en") return stored;
    } catch (_) {}
    return "en";
  }

  function tr(key, vars = null) {
    const lang = getLang();
    let str = (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
    if (vars) {
      for (const [k, v] of Object.entries(vars)) {
        str = str.replace(`{${k}}`, String(v));
      }
    }
    return str;
  }

  function toast(msg, type = "info", duration = 3200) {
    const container = $("toastContainer");
    if (!container) return;
    const el = document.createElement("div");
    el.className = `toast-msg ${type}`;
    const icon = type === "success" ? "✅" : type === "error" ? "❌" : "ℹ️";
    const s1 = document.createElement("span");
    s1.textContent = icon;
    const s2 = document.createElement("span");
    s2.textContent = String(msg || "");
    el.append(s1, s2);
    container.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transform = "translateY(8px)";
      setTimeout(() => el.remove(), 260);
    }, duration);
  }

  const ICON_PATHS = {
    upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>',
    "img-off": '<line x1="2" y1="2" x2="22" y2="22"/><path d="M10.41 10.41a2 2 0 1 1-2.83-2.83"/><line x1="13.5" y1="13.5" x2="6" y2="21"/><line x1="18" y1="12" x2="21" y2="15"/><path d="M3.59 3.59A1.99 1.99 0 0 0 3 5v14a2 2 0 0 0 2 2h14c.55 0 1.05-.22 1.41-.59"/><path d="M21 15V5a2 2 0 0 0-2-2H9"/>',
    edit: '<path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>',
    trash: '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',
  };

  function makeIconBtn(iconName, titleText, extraClass, onClick) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = extraClass ? `style-icon-btn ${extraClass}` : "style-icon-btn";
    btn.title = titleText;
    btn.setAttribute("aria-label", titleText);
    btn.innerHTML = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICON_PATHS[iconName] || ""}</svg>`;
    btn.addEventListener("click", onClick);
    return btn;
  }

  function openPreviewLightbox(url, titleText) {
    const lb = $("stylePreviewLightbox");
    const img = $("imgStylePreviewLightbox");
    const t = $("txtStylePreviewLightboxTitle");
    if (!lb || !img || !url) return;
    img.src = url;
    img.alt = titleText || "";
    if (t) t.textContent = titleText || "";
    lb.style.display = "flex";
  }

  function readFileAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ""));
      reader.onerror = () => reject(new Error("read failed"));
      reader.readAsDataURL(file);
    });
  }

  function pickPreviewFile(onDataUrl) {
    const inp = document.createElement("input");
    inp.type = "file";
    inp.accept = "image/png,image/jpeg,image/webp,image/gif";
    inp.style.display = "none";
    inp.addEventListener("change", async () => {
      const file = inp.files?.[0];
      inp.remove();
      if (!file) return;
      try {
        const dataUrl = await readFileAsDataUrl(file);
        if (dataUrl) onDataUrl(dataUrl);
      } catch (_) {
        toast(tr("preview_err_toast"), "error");
      }
    });
    document.body.appendChild(inp);
    inp.click();
  }

  async function grabCurrentEditImageDataUrl() {
    const img = $("ieResultImg");
    const src = img && img.style.display !== "none" ? img.currentSrc || img.src || "" : "";
    if (!src) return null;
    if (src.startsWith("data:")) return src;
    try {
      const res = await fetch(src);
      if (!res.ok) return null;
      const blob = await res.blob();
      return await readFileAsDataUrl(blob);
    } catch (_) {
      return null;
    }
  }

  function applyI18n() {
    const sel = $("iePresetSelect");
    if (sel) sel.title = tr("select_title");
    const btnDb = $("btnOpenIePresetDb");
    if (btnDb) btnDb.title = tr("btn_db_title");
    const lblDb = $("lblIePresetDbBtn");
    if (lblDb) lblDb.textContent = tr("btn_db");
    const btnSave = $("btnSaveIePreset");
    if (btnSave) btnSave.title = tr("btn_save_title");
    const lblSave = $("lblIePresetSaveBtn");
    if (lblSave) lblSave.textContent = tr("btn_save");

    const dbTitle = $("iePresetDbModalTitle");
    if (dbTitle) dbTitle.textContent = tr("db_modal_title");
    const search = $("txtIePresetDbSearch");
    if (search) search.placeholder = tr("search_ph");
    const filter = $("selIePresetDbFilter");
    if (filter) {
      const optAll = filter.querySelector('option[value="all"]');
      const optFav = filter.querySelector('option[value="favorites"]');
      if (optAll) optAll.textContent = tr("filter_all");
      if (optFav) optFav.textContent = tr("filter_fav");
    }
    const btnNew = $("btnIePresetDbNew");
    if (btnNew) btnNew.textContent = tr("btn_new");
    const btnImp = $("btnToggleIePresetImport");
    if (btnImp) {
      btnImp.textContent = tr("btn_import");
      btnImp.title = tr("btn_import_title");
    }
    const btnExp = $("btnExportIePresets");
    if (btnExp) {
      btnExp.textContent = tr("btn_export");
      btnExp.title = tr("btn_export_title");
    }
    const btnRunImp = $("btnRunIePresetImport");
    if (btnRunImp) btnRunImp.textContent = tr("import_run");
    const txtImp = $("txtIePresetImportContent");
    if (txtImp) txtImp.placeholder = tr("import_ph");

    const saveTitle = $("iePresetSaveModalTitle");
    if (saveTitle) saveTitle.textContent = editingPresetId ? tr("edit_modal_title") : tr("save_modal_title");
    if ($("lblSaveIePresetTitle")) $("lblSaveIePresetTitle").textContent = tr("lbl_title");
    if ($("txtSaveIePresetTitle")) $("txtSaveIePresetTitle").placeholder = tr("ph_title");
    if ($("lblSaveIePresetPrompt")) $("lblSaveIePresetPrompt").textContent = tr("lbl_prompt");
    if ($("txtSaveIePresetPrompt")) $("txtSaveIePresetPrompt").placeholder = tr("ph_prompt");
    if ($("lblSaveIePresetNegative")) $("lblSaveIePresetNegative").textContent = tr("lbl_negative");
    if ($("txtSaveIePresetNegative")) $("txtSaveIePresetNegative").placeholder = tr("ph_negative");
    if ($("lblSaveIePresetTags")) $("lblSaveIePresetTags").textContent = tr("lbl_tags");
    if ($("txtSaveIePresetTags")) $("txtSaveIePresetTags").placeholder = tr("ph_tags");
    if ($("lblSaveIePresetPreview")) $("lblSaveIePresetPreview").textContent = tr("lbl_preview");
    if ($("btnSaveIePresetPreviewUpload")) $("btnSaveIePresetPreviewUpload").title = tr("btn_preview_upload");
    if ($("btnSaveIePresetPreviewCurrent")) $("btnSaveIePresetPreviewCurrent").title = tr("btn_preview_current");
    if ($("btnSaveIePresetPreviewRemove")) $("btnSaveIePresetPreviewRemove").title = tr("btn_preview_remove");
    if ($("btnIePresetSaveCancel")) $("btnIePresetSaveCancel").textContent = tr("btn_cancel");
    if ($("btnIePresetSaveConfirm")) $("btnIePresetSaveConfirm").textContent = tr("btn_confirm_save");
  }

  function populateDropdown(keepValue = null) {
    const sel = $("iePresetSelect");
    if (!sel) return;
    const prev = keepValue !== null ? keepValue : sel.value;
    sel.innerHTML = "";
    const defOpt = document.createElement("option");
    defOpt.value = "";
    defOpt.textContent = tr("select_placeholder");
    sel.appendChild(defOpt);

    const sorted = [...allPresets].sort((a, b) => {
      if (!!a.is_favorite !== !!b.is_favorite) return a.is_favorite ? -1 : 1;
      return String(a.title || "").localeCompare(String(b.title || ""), getLang());
    });

    for (const item of sorted) {
      const opt = document.createElement("option");
      opt.value = item.id;
      opt.textContent = `${item.is_favorite ? "★ " : ""}${item.title}`;
      sel.appendChild(opt);
    }
    if (prev && allPresets.some((p) => p.id === prev)) {
      sel.value = prev;
    } else {
      sel.value = "";
    }
  }

  async function fetchPresetList(keepValue = null) {
    try {
      const res = await fetch("/api/image_edit_presets/list");
      const data = await res.json();
      allPresets = Array.isArray(data.presets) ? data.presets : [];
      populateDropdown(keepValue);
      return true;
    } catch (_) {
      toast(tr("toast_load_err"), "error");
      return false;
    }
  }

  function applyPreset(item) {
    if (!item) return;
    const pEl = $("iePrompt");
    const nEl = $("ieNegPrompt");
    if (pEl) {
      pEl.value = item.prompt || "";
      pEl.dispatchEvent(new Event("input", { bubbles: true }));
    }
    if (nEl) {
      nEl.value = item.negative || "";
      nEl.dispatchEvent(new Event("input", { bubbles: true }));
    }
    const sel = $("iePresetSelect");
    if (sel) sel.value = item.id;
    toast(tr("toast_applied", { title: item.title }), "success", 2200);
  }

  function updateSavePreviewUi() {
    const thumb = $("imgSaveIePresetPreview");
    const remBtn = $("btnSaveIePresetPreviewRemove");
    const status = $("txtSaveIePresetPreviewStatus");
    if (!thumb || !remBtn || !status) return;

    const url = stagedPreviewData || (!stagedPreviewRemoved ? stagedPreviewExistingUrl : "");
    if (url) {
      thumb.src = url;
      thumb.style.display = "block";
      remBtn.style.display = "inline-flex";
      status.textContent = stagedPreviewData ? tr("preview_set") : "";
    } else {
      thumb.src = "";
      thumb.style.display = "none";
      remBtn.style.display = "none";
      status.textContent = stagedPreviewRemoved ? tr("preview_removed_staged") : tr("preview_none");
    }
  }

  function openSaveModal(editItem = null) {
    applyI18n();
    editingPresetId = editItem ? editItem.id : null;
    stagedPreviewData = null;
    stagedPreviewRemoved = false;
    stagedPreviewExistingUrl = editItem && editItem.has_preview ? editItem.preview_url || "" : "";

    const promptVal = editItem ? editItem.prompt || "" : ($("iePrompt") || {}).value || "";
    const negVal = editItem ? editItem.negative || "" : ($("ieNegPrompt") || {}).value || "";

    if ($("iePresetSaveModalTitle")) {
      $("iePresetSaveModalTitle").textContent = editItem ? tr("edit_modal_title") : tr("save_modal_title");
    }
    if ($("txtSaveIePresetTitle")) $("txtSaveIePresetTitle").value = editItem ? editItem.title || "" : "";
    if ($("txtSaveIePresetPrompt")) $("txtSaveIePresetPrompt").value = promptVal;
    if ($("txtSaveIePresetNegative")) $("txtSaveIePresetNegative").value = negVal;
    if ($("txtSaveIePresetTags")) {
      $("txtSaveIePresetTags").value = editItem && Array.isArray(editItem.tags) ? editItem.tags.join(", ") : "";
    }

    updateSavePreviewUi();
    const modal = $("iePresetSaveModal");
    if (modal) modal.style.display = "flex";
    const titleInp = $("txtSaveIePresetTitle");
    if (titleInp) setTimeout(() => titleInp.focus(), 40);
  }

  function closeSaveModal() {
    const modal = $("iePresetSaveModal");
    if (modal) modal.style.display = "none";
    editingPresetId = null;
    stagedPreviewData = null;
    stagedPreviewRemoved = false;
    stagedPreviewExistingUrl = "";
  }

  async function savePresetFromModal() {
    const title = (($("txtSaveIePresetTitle") || {}).value || "").trim();
    const prompt = (($("txtSaveIePresetPrompt") || {}).value || "").trim();
    const negative = (($("txtSaveIePresetNegative") || {}).value || "").trim();
    const tags = (($("txtSaveIePresetTags") || {}).value || "").trim();

    if (!prompt) {
      toast(tr("toast_need_prompt"), "error");
      return;
    }

    const payload = {
      id: editingPresetId || "",
      title,
      prompt,
      negative,
      tags,
    };
    if (stagedPreviewRemoved) {
      payload.remove_preview = true;
    } else if (stagedPreviewData) {
      payload.image_data = stagedPreviewData;
    }

    try {
      const res = await fetch("/api/image_edit_presets/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!data.ok || !data.entry) {
        toast(data.error || tr("toast_save_err"), "error");
        return;
      }
      await fetchPresetList(data.entry.id);
      renderPresetList();
      closeSaveModal();
      toast(tr("toast_saved", { title: data.entry.title }), "success", 2400);
    } catch (_) {
      toast(tr("toast_save_err"), "error");
    }
  }

  async function uploadPresetPreview(presetId, dataUrl) {
    try {
      const res = await fetch("/api/image_edit_presets/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: presetId, image_data: dataUrl }),
      });
      const data = await res.json();
      if (data.ok) {
        await fetchPresetList();
        renderPresetList();
        toast(tr("preview_saved_toast"), "success", 2000);
      } else {
        toast(data.error || tr("preview_err_toast"), "error");
      }
    } catch (_) {
      toast(tr("preview_err_toast"), "error");
    }
  }

  async function deletePresetPreview(presetId) {
    try {
      const res = await fetch("/api/image_edit_presets/preview/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: presetId }),
      });
      const data = await res.json();
      if (data.ok) {
        await fetchPresetList();
        renderPresetList();
        toast(tr("preview_removed_toast"), "info", 2000);
      }
    } catch (_) {
      toast(tr("preview_err_toast"), "error");
    }
  }

  function renderPresetList() {
    const list = $("iePresetDbList");
    const badge = $("iePresetDbCountBadge");
    if (!list) return;

    const q = (($("txtIePresetDbSearch") || {}).value || "").trim().toLowerCase();
    const filter = (($("selIePresetDbFilter") || {}).value || "all");

    const filtered = allPresets.filter((item) => {
      if (filter === "favorites" && !item.is_favorite) return false;
      if (!q) return true;
      const hay = `${item.title || ""} ${item.prompt || ""} ${item.negative || ""} ${(item.tags || []).join(" ")}`.toLowerCase();
      return hay.includes(q);
    });

    filtered.sort((a, b) => {
      if (!!a.is_favorite !== !!b.is_favorite) return a.is_favorite ? -1 : 1;
      return (b.updated_at || 0) - (a.updated_at || 0);
    });

    if (badge) badge.textContent = `${filtered.length} Presets`;
    list.innerHTML = "";

    if (!filtered.length) {
      const empty = document.createElement("div");
      empty.className = "prompt-db-empty";
      empty.textContent = tr("empty_list");
      list.appendChild(empty);
      return;
    }

    for (const item of filtered) {
      const card = document.createElement("div");
      card.className = "prompt-db-item";

      const head = document.createElement("div");
      head.className = "prompt-db-item-head";

      const title = document.createElement("div");
      title.className = "prompt-db-item-title";
      title.textContent = item.title;

      const meta = document.createElement("div");
      meta.className = "prompt-db-item-meta";
      if (Array.isArray(item.tags)) {
        for (const tag of item.tags.slice(0, 4)) {
          const b = document.createElement("span");
          b.className = "prompt-db-badge";
          b.textContent = tag;
          meta.appendChild(b);
        }
      }
      head.append(title, meta);

      const promptEl = document.createElement("div");
      promptEl.className = "prompt-db-text";
      promptEl.textContent = item.prompt;

      if (item.has_preview && item.preview_url) {
        const bodyRow = document.createElement("div");
        bodyRow.className = "style-card-body";

        const thumb = document.createElement("img");
        thumb.className = "style-card-thumb";
        thumb.src = item.preview_url;
        thumb.alt = item.title;
        thumb.loading = "lazy";
        thumb.title = tr("preview_zoom_title");
        thumb.addEventListener("click", (ev) => {
          ev.stopPropagation();
          openPreviewLightbox(item.preview_url, item.title);
        });

        const mainCol = document.createElement("div");
        mainCol.className = "style-card-main";
        mainCol.append(head, promptEl);
        if (item.negative) {
          const negEl = document.createElement("div");
          negEl.className = "prompt-db-sub";
          negEl.textContent = `🚫 Negative: ${item.negative}`;
          mainCol.appendChild(negEl);
        }
        bodyRow.append(thumb, mainCol);
        card.appendChild(bodyRow);
      } else {
        card.append(head, promptEl);
        if (item.negative) {
          const negEl = document.createElement("div");
          negEl.className = "prompt-db-sub";
          negEl.textContent = `🚫 Negative: ${item.negative}`;
          card.appendChild(negEl);
        }
      }

      const actions = document.createElement("div");
      actions.className = "prompt-db-item-actions";

      const pill = document.createElement("div");
      pill.className = "style-icon-pill";

      pill.appendChild(
        makeIconBtn("upload", tr("btn_preview_upload"), "", () => {
          pickPreviewFile((dataUrl) => uploadPresetPreview(item.id, dataUrl));
        })
      );
      pill.appendChild(
        makeIconBtn("image", tr("btn_preview_current"), "", async () => {
          const dataUrl = await grabCurrentEditImageDataUrl();
          if (!dataUrl) {
            toast(tr("preview_no_current"), "info", 2800);
            return;
          }
          await uploadPresetPreview(item.id, dataUrl);
        })
      );
      if (item.has_preview) {
        pill.appendChild(
          makeIconBtn("img-off", tr("btn_preview_remove"), "is-danger", () => {
            deletePresetPreview(item.id);
          })
        );
      }
      pill.appendChild(makeIconBtn("edit", tr("btn_edit_title"), "", () => openSaveModal(item)));
      pill.appendChild(
        makeIconBtn("trash", tr("btn_del_title"), "is-danger", async () => {
          if (!window.confirm(tr("confirm_delete", { title: item.title }))) return;
          try {
            const res = await fetch("/api/image_edit_presets/delete", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ id: item.id }),
            });
            const data = await res.json();
            if (data.ok) {
              await fetchPresetList();
              renderPresetList();
              toast(tr("toast_deleted"), "info", 2200);
            } else {
              toast(data.error || tr("toast_del_err"), "error");
            }
          } catch (_) {
            toast(tr("toast_del_err"), "error");
          }
        })
      );
      actions.appendChild(pill);

      const favBtn = document.createElement("button");
      favBtn.type = "button";
      favBtn.className = "btn-action prompt-tb-btn";
      favBtn.textContent = item.is_favorite ? "⭐" : "☆";
      favBtn.title = tr("btn_fav_title");
      favBtn.addEventListener("click", async () => {
        try {
          const res = await fetch("/api/image_edit_presets/favorite", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id: item.id }),
          });
          const data = await res.json();
          if (data.ok) {
            await fetchPresetList();
            renderPresetList();
          }
        } catch (_) {}
      });

      const useBtn = document.createElement("button");
      useBtn.type = "button";
      useBtn.className = "btn-action btn-accent prompt-tb-btn";
      useBtn.textContent = tr("btn_use");
      useBtn.addEventListener("click", () => {
        applyPreset(item);
        const modal = $("iePresetDbModal");
        if (modal) modal.style.display = "none";
      });

      actions.append(favBtn, useBtn);
      card.appendChild(actions);
      list.appendChild(card);
    }
  }

  async function openDbModal() {
    applyI18n();
    const modal = $("iePresetDbModal");
    if (modal) modal.style.display = "flex";
    await fetchPresetList();
    renderPresetList();
    const search = $("txtIePresetDbSearch");
    if (search) setTimeout(() => search.focus(), 40);
  }

  function closeDbModal() {
    const modal = $("iePresetDbModal");
    if (modal) modal.style.display = "none";
  }

  function init() {
    if (!$("iePresetToolbar")) return;
    applyI18n();
    fetchPresetList();

    $("btnOpenIePresetDb")?.addEventListener("click", openDbModal);
    $("btnSaveIePreset")?.addEventListener("click", () => openSaveModal(null));
    $("btnIePresetDbClose")?.addEventListener("click", closeDbModal);
    $("btnIePresetDbNew")?.addEventListener("click", () => openSaveModal(null));
    $("btnToggleIePresetImport")?.addEventListener("click", () => {
      const panel = $("iePresetImportPanel");
      if (panel) panel.style.display = panel.style.display === "none" ? "flex" : "none";
    });
    $("btnExportIePresets")?.addEventListener("click", () => {
      const a = document.createElement("a");
      a.href = "/api/image_edit_presets/export";
      a.download = "ta_image_edit_presets_export.json";
      document.body.appendChild(a);
      a.click();
      a.remove();
      toast(tr("toast_export_ok"), "success", 2200);
    });
    $("fileIePresetImport")?.addEventListener("change", async (ev) => {
      const file = ev.target.files?.[0];
      if (!file) return;
      try {
        const text = await file.text();
        if ($("txtIePresetImportContent")) $("txtIePresetImportContent").value = text;
      } catch (_) {
        toast(tr("toast_import_err"), "error");
      }
    });
    $("btnRunIePresetImport")?.addEventListener("click", async () => {
      const content = (($("txtIePresetImportContent") || {}).value || "").trim();
      if (!content) {
        toast(tr("toast_import_empty"), "info", 2400);
        return;
      }
      try {
        const res = await fetch("/api/image_edit_presets/import", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ content }),
        });
        const data = await res.json();
        if (!data.ok) {
          toast(data.error || tr("toast_import_err"), "error");
          return;
        }
        if ($("txtIePresetImportContent")) $("txtIePresetImportContent").value = "";
        if ($("fileIePresetImport")) $("fileIePresetImport").value = "";
        if ($("iePresetImportPanel")) $("iePresetImportPanel").style.display = "none";
        await fetchPresetList();
        renderPresetList();
        toast(
          tr("toast_import_ok", {
            imported: data.imported || 0,
            skipped: data.skipped || 0,
            previews: data.previews || 0,
          }),
          "success",
          3200
        );
      } catch (_) {
        toast(tr("toast_import_err"), "error");
      }
    });
    $("txtIePresetDbSearch")?.addEventListener("input", renderPresetList);
    $("selIePresetDbFilter")?.addEventListener("change", renderPresetList);

    $("btnIePresetSaveClose")?.addEventListener("click", closeSaveModal);
    $("btnIePresetSaveCancel")?.addEventListener("click", closeSaveModal);
    $("btnIePresetSaveConfirm")?.addEventListener("click", savePresetFromModal);

    $("btnSaveIePresetPreviewUpload")?.addEventListener("click", () => {
      const inp = $("fileSaveIePresetPreview");
      if (inp) {
        inp.value = "";
        inp.click();
      }
    });
    $("fileSaveIePresetPreview")?.addEventListener("change", async (ev) => {
      const file = ev.target.files?.[0];
      if (!file) return;
      try {
        const dataUrl = await readFileAsDataUrl(file);
        if (dataUrl) {
          stagedPreviewData = dataUrl;
          stagedPreviewRemoved = false;
          updateSavePreviewUi();
        }
      } catch (_) {
        toast(tr("preview_err_toast"), "error");
      }
    });
    $("btnSaveIePresetPreviewCurrent")?.addEventListener("click", async () => {
      const dataUrl = await grabCurrentEditImageDataUrl();
      if (!dataUrl) {
        toast(tr("preview_no_current"), "info", 2800);
        return;
      }
      stagedPreviewData = dataUrl;
      stagedPreviewRemoved = false;
      updateSavePreviewUi();
    });
    $("btnSaveIePresetPreviewRemove")?.addEventListener("click", () => {
      stagedPreviewData = null;
      stagedPreviewRemoved = true;
      updateSavePreviewUi();
    });

    $("imgSaveIePresetPreview")?.addEventListener("click", () => {
      const src = $("imgSaveIePresetPreview")?.src || "";
      const title = (($("txtSaveIePresetTitle") || {}).value || "").trim();
      if (src) openPreviewLightbox(src, title);
    });

    $("iePresetDbModal")?.addEventListener("click", (ev) => {
      if (ev.target === $("iePresetDbModal")) closeDbModal();
    });
    $("iePresetSaveModal")?.addEventListener("click", (ev) => {
      if (ev.target === $("iePresetSaveModal")) closeSaveModal();
    });

    window.addEventListener("keydown", (ev) => {
      if (ev.key !== "Escape") return;
      if ($("iePresetSaveModal")?.style.display === "flex") {
        closeSaveModal();
      } else if ($("iePresetDbModal")?.style.display === "flex") {
        closeDbModal();
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
