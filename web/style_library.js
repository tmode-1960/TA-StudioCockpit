/* thomo.ART StudioCockpit - Style Randomizer & Fooocus Style Library UI */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);

  const DEFAULT_ADDITIONAL_PROMPT =
    "This image is a masterpiece. The subject is sharply depicted with outstanding detail.";
  const LS_DEFAULT_ADD_KEY = "ta_default_additional_prompt";

  let allStyles = [];
  let allCategories = [];
  let isRollingStyle = false;
  let editingStyleId = null;

  const I18N = {
    de: {
      btn_random: "🎨 Styles",
      btn_random_title: "Zufälligen Stil in Additional Prompt laden (Haupt-Prompt bleibt unverändert)",
      mode_title: "Stil-Kategorie oder Aus",
      mode_off: "Aus",
      mode_all: "Alle Styles",
      auto_title: "Bei jedem Klick auf BILD GENERIEREN automatisch einen neuen Stil würfeln",
      btn_db: "🎨 Library",
      btn_reset_add: "↺ Standard",
      btn_reset_add_title: "Standard-Zusatzprompt wiederherstellen (Shift+Klick: aktuellen Text als Standard speichern)",
      toast_add_reset: "Standard-Zusatzprompt wiederhergestellt.",
      toast_add_default_saved: "Aktueller Zusatzprompt als neuer Standard gespeichert.",
      btn_db_title: "Fooocus & eigene Styles durchsuchen",
      btn_save: "💾 Speichern",
      btn_save_title: "Aktuellen Additional Prompt als Style speichern",
      db_modal_title: "Style-Bibliothek",
      search_ph: "Suche nach Style-Name, Beschreibung oder Tag...",
      cat_all: "Alle Kategorien",
      cat_fav: "⭐ Favoriten",
      cat_user: "👤 Eigene",
      btn_db_random_title: "Zufälligen Style aus aktuellem Filter wählen",
      btn_import: "📥 Import",
      btn_import_title: "Fooocus JSON, A1111 CSV oder TXT-Styles importieren",
      btn_export: "📤 Export",
      btn_export_title: "Eigene Styles als JSON exportieren",
      apply_neg: "Negativ-Prompt des Styles ebenfalls übernehmen (falls nicht leer)",
      import_run: "Importieren",
      import_ph: "Oder Fooocus JSON / A1111 styles.csv / zeilenweise Styles (.txt) hier einfügen...",
      license_notice: "⚖️ Mitgelieferte Styles basieren auf <strong>lllyasviel/Fooocus</strong> (<code>sdxl_styles/*.json</code>), lizenziert unter <strong>GNU GPL-3.0</strong>.",
      save_modal_title: "💾 Style in Bibliothek speichern",
      edit_modal_title: "✏️ Style bearbeiten",
      lbl_title: "Style-Name",
      ph_title: "z. B. Moody 35mm Analog",
      lbl_additional: "Style-Text (Additional Prompt)",
      ph_additional: "Style-Prompt eingeben...",
      lbl_negative: "Negativ-Prompt (optional)",
      ph_negative: "Optionaler Negativ-Prompt...",
      lbl_category: "Kategorie",
      lbl_tags: "Tags (kommagetrennt, optional)",
      ph_tags: "z. B. film, moody, 35mm",
      btn_cancel: "Abbrechen",
      btn_confirm_save: "💾 Speichern",
      btn_use: "Übernehmen",
      btn_fav_title: "Favorit umschalten",
      btn_edit_title: "Eigenen Style bearbeiten",
      btn_del_title: "Eigenen Style löschen",
      src_user: "Eigene",
      src_fooocus: "Fooocus (GPL-3.0)",
      empty_list: "Keine Styles für diesen Filter gefunden.",
      chars: "Zeichen",
      empty_lbl: "leer",
      toast_load_err: "Style-Bibliothek konnte nicht geladen werden.",
      toast_applied: "Style „{title}“ angewendet.",
      toast_deleted: "Style gelöscht.",
      toast_del_err: "Löschen fehlgeschlagen.",
      toast_need_add: "Bitte zuerst einen Additional Prompt / Style eingeben.",
      toast_save_err: "Speichern fehlgeschlagen.",
      toast_saved: "Style „{title}“ gespeichert!",
      toast_updated: "Style „{title}“ aktualisiert!",
      toast_import_empty: "Bitte zuerst eine Datei wählen oder Styles einfügen.",
      toast_import_err: "Import fehlgeschlagen.",
      toast_import_ok: "Import abgeschlossen: {added} neu, {skipped} übersprungen.",
      btn_ai_pick: "✨ AI Pick",
      btn_ai_pick_title: "KI schlägt 3 passende Styles zu deinem Motiv vor",
      ai_pick_title: "KI-Style-Empfehlung",
      ai_need_pos: "Bitte zuerst eine Haupt-Bildidee (Positive Prompt) eingeben.",
      ai_loading: "⏳ Suche 3 passende Styles zu deinem Motiv…",
      ai_none: "Keine Empfehlung verfügbar.",
      ai_fallback: "Kein LLM erreichbar – Keyword-Fallback:",
      ai_fallback_bad: "LLM ({model}) lieferte keine gültige Auswahl – Keyword-Fallback:",
      ai_recommended_by: "Empfohlen von {model}:",
      ai_error: "Fehler beim Laden der Style-Empfehlungen.",
    },
    en: {
      btn_random: "🎨 Styles",
      btn_random_title: "Roll a random style into Additional Prompt (keeps Main Prompt untouched)",
      mode_title: "Style category or Off",
      mode_off: "Off",
      mode_all: "All Styles",
      auto_title: "Automatically roll a new random style on every GENERATE IMAGE click",
      btn_db: "🎨 Library",
      btn_reset_add: "↺ Default",
      btn_reset_add_title: "Restore default Additional Prompt (Shift+Click: save current text as default)",
      toast_add_reset: "Restored default Additional Prompt.",
      toast_add_default_saved: "Saved current Additional Prompt as your default.",
      btn_db_title: "Browse Fooocus & custom styles",
      btn_save: "💾 Save",
      btn_save_title: "Save current Additional Prompt as a style",
      db_modal_title: "Style Library",
      search_ph: "Search by style name, booster or tag...",
      cat_all: "All Categories",
      cat_fav: "⭐ Favorites",
      cat_user: "👤 Custom",
      btn_db_random_title: "Pick a random style from current filter",
      btn_import: "📥 Import",
      btn_import_title: "Import Fooocus JSON, A1111 CSV or TXT styles",
      btn_export: "📤 Export",
      btn_export_title: "Export custom styles as JSON",
      apply_neg: "Also apply style's Negative Prompt (if non-empty)",
      import_run: "Import",
      import_ph: "Or paste Fooocus JSON / A1111 styles.csv / line-by-line styles (.txt) here...",
      license_notice: "⚖️ Built-in styles derived from <strong>lllyasviel/Fooocus</strong> (<code>sdxl_styles/*.json</code>), licensed under <strong>GNU GPL-3.0</strong>.",
      save_modal_title: "💾 Save Style to Library",
      edit_modal_title: "✏️ Edit Style",
      lbl_title: "Style Name",
      ph_title: "e.g. Moody 35mm Analog",
      lbl_additional: "Style Text (Additional Prompt)",
      ph_additional: "Enter style prompt...",
      lbl_negative: "Negative Prompt (optional)",
      ph_negative: "Optional negative prompt...",
      lbl_category: "Category",
      lbl_tags: "Tags (comma-separated, optional)",
      ph_tags: "e.g. film, moody, 35mm",
      btn_cancel: "Cancel",
      btn_confirm_save: "💾 Save",
      btn_use: "Use",
      btn_fav_title: "Toggle favorite",
      btn_edit_title: "Edit custom style",
      btn_del_title: "Delete custom style",
      src_user: "Custom",
      src_fooocus: "Fooocus (GPL-3.0)",
      empty_list: "No styles found for this filter.",
      chars: "chars",
      empty_lbl: "empty",
      toast_load_err: "Failed to load style library.",
      toast_applied: "Applied style “{title}”.",
      toast_deleted: "Style deleted.",
      toast_del_err: "Delete failed.",
      toast_need_add: "Please enter an Additional Prompt / Style first.",
      toast_save_err: "Save failed.",
      toast_saved: "Saved style “{title}”!",
      toast_updated: "Updated style “{title}”!",
      toast_import_empty: "Please choose a file or paste styles first.",
      toast_import_err: "Import failed.",
      toast_import_ok: "Import complete: {added} added, {skipped} skipped.",
      btn_ai_pick: "✨ AI Pick",
      btn_ai_pick_title: "Let AI suggest 3 matching styles for your prompt",
      ai_pick_title: "AI Style Recommendations",
      ai_need_pos: "Please enter a Main Image Idea (Positive Prompt) first.",
      ai_loading: "⏳ Finding 3 matching styles for your prompt…",
      ai_none: "No recommendations available.",
      ai_fallback: "No LLM reachable – keyword fallback:",
      ai_fallback_bad: "LLM ({model}) returned an invalid selection – keyword fallback:",
      ai_recommended_by: "Recommended by {model}:",
      ai_error: "Failed to load style recommendations.",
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
      el.style.transform = "translateY(10px)";
      setTimeout(() => el.remove(), 350);
    }, duration);
  }

  function syncStyleControlsState() {
    const mode = $("selRandomStyleCategory")?.value || "all";
    const isOff = mode === "off";
    const btn = $("btnRandomStyle");
    const chk = $("chkAutoRandomStyle");
    const lbl = $("lblAutoRandomStyle");
    if (btn && !isRollingStyle) btn.disabled = isOff;
    if (chk) chk.disabled = isOff;
    if (lbl) {
      lbl.style.opacity = isOff ? "0.45" : "";
      lbl.style.pointerEvents = isOff ? "none" : "";
    }
  }

  function applyTranslations() {
    const setTxt = (id, key) => { const el = $(id); if (el) el.textContent = tr(key); };
    const setTitle = (id, key) => { const el = $(id); if (el) el.title = tr(key); };
    const setPh = (id, key) => { const el = $(id); if (el) el.placeholder = tr(key); };

    if (!isRollingStyle) setTxt("btnRandomStyle", "btn_random");
    setTitle("btnRandomStyle", "btn_random_title");
    setTitle("selRandomStyleCategory", "mode_title");
    setTitle("lblAutoRandomStyle", "auto_title");
    setTxt("btnOpenStyleDb", "btn_db");
    setTitle("btnOpenStyleDb", "btn_db_title");
    setTxt("btnAiPickStyle", "btn_ai_pick");
    setTitle("btnAiPickStyle", "btn_ai_pick_title");
    setTxt("styleAiPickTitle", "ai_pick_title");
    setTxt("btnResetAdditionalPrompt", "btn_reset_add");
    setTitle("btnResetAdditionalPrompt", "btn_reset_add_title");
    setTxt("btnSaveStyleToDb", "btn_save");
    setTitle("btnSaveStyleToDb", "btn_save_title");

    setTxt("styleDbModalTitle", "db_modal_title");
    setPh("txtStyleDbSearch", "search_ph");
    setTxt("btnStyleDbRandomPick", "btn_random");
    setTitle("btnStyleDbRandomPick", "btn_db_random_title");
    setTxt("btnToggleStyleImport", "btn_import");
    setTitle("btnToggleStyleImport", "btn_import_title");
    setTxt("btnExportUserStyles", "btn_export");
    setTitle("btnExportUserStyles", "btn_export_title");
    setTxt("lblStyleApplyNeg", "apply_neg");
    setTxt("btnRunStyleImport", "import_run");
    setPh("txtStyleImportContent", "import_ph");
    const lic = $("styleLicenseNotice");
    if (lic) lic.innerHTML = tr("license_notice");

    setTxt("styleSaveModalTitle", editingStyleId ? "edit_modal_title" : "save_modal_title");
    setTxt("lblSaveStyleTitle", "lbl_title");
    setPh("txtSaveStyleTitle", "ph_title");
    setTxt("lblSaveStyleAdditional", "lbl_additional");
    setPh("txtSaveStyleAdditional", "ph_additional");
    setTxt("lblSaveStyleNegative", "lbl_negative");
    setPh("txtSaveStyleNegative", "ph_negative");
    setTxt("lblSaveStyleCategory", "lbl_category");
    setTxt("lblSaveStyleTags", "lbl_tags");
    setPh("txtSaveStyleTags", "ph_tags");
    setTxt("btnStyleSaveCancel", "btn_cancel");
    setTxt("btnStyleSaveConfirm", "btn_confirm_save");

    populateCategorySelects();
    syncStyleControlsState();
    if ($("styleDbModal")?.style.display !== "none" && allStyles.length) {
      renderStyleList();
    }
  }

  function applyStyleToHub(entry) {
    const txtAdd = $("txtAdditionalPrompt");
    const txtNeg = $("txtNegPrompt");
    if (!txtAdd) return;

    if (typeof window.taDisableWorkflowLLM === "function") {
      window.taDisableWorkflowLLM();
    }

    txtAdd.value = entry.additional || "";
    txtAdd.dispatchEvent(new Event("input", { bubbles: true }));

    const applyNeg = $("chkStyleApplyNeg") ? $("chkStyleApplyNeg").checked : false;
    if (applyNeg && txtNeg && entry.negative) {
      txtNeg.value = entry.negative;
      txtNeg.dispatchEvent(new Event("input", { bubbles: true }));
    }
  }

  async function fetchStyleList() {
    const res = await fetch("/api/styles/list");
    if (!res.ok) throw new Error(tr("toast_load_err"));
    const data = await res.json();
    allStyles = Array.isArray(data.styles) ? data.styles : [];
    allCategories = Array.isArray(data.categories) ? data.categories : [];
    populateCategorySelects();
    return data;
  }

  function populateCategorySelects() {
    const randSel = $("selRandomStyleCategory");
    if (randSel) {
      const prev = randSel.value || localStorage.getItem("ta_random_style_cat") || "all";
      randSel.innerHTML = "";
      for (const [val, label] of [["off", tr("mode_off")], ["all", tr("mode_all")]]) {
        const opt = document.createElement("option");
        opt.value = val;
        opt.textContent = label;
        randSel.appendChild(opt);
      }
      for (const cat of allCategories) {
        const opt = document.createElement("option");
        opt.value = cat;
        opt.textContent = cat;
        randSel.appendChild(opt);
      }
      randSel.value = [...randSel.options].some((o) => o.value === prev) ? prev : "all";
    }

    const filterSel = $("selStyleDbCategory");
    if (filterSel) {
      const prev = filterSel.value || "all";
      filterSel.innerHTML = "";
      for (const [val, label] of [
        ["all", tr("cat_all")],
        ["favorites", tr("cat_fav")],
        ["user", tr("cat_user")],
      ]) {
        const opt = document.createElement("option");
        opt.value = val;
        opt.textContent = label;
        filterSel.appendChild(opt);
      }
      for (const cat of allCategories) {
        const opt = document.createElement("option");
        opt.value = cat;
        opt.textContent = cat;
        filterSel.appendChild(opt);
      }
      filterSel.value = [...filterSel.options].some((o) => o.value === prev) ? prev : "all";
    }

    for (const sel of [$("selSaveStyleCategory"), $("selStyleImportCategory")]) {
      if (!sel) continue;
      const prev = sel.value;
      sel.innerHTML = "";
      const cats = ["Custom Styles", ...allCategories.filter((c) => c !== "Custom Styles")];
      for (const cat of cats) {
        const opt = document.createElement("option");
        opt.value = cat;
        opt.textContent = cat;
        sel.appendChild(opt);
      }
      if (prev && [...sel.options].some((o) => o.value === prev)) sel.value = prev;
    }
  }

  async function triggerRandomStyle(overrideCategory = "") {
    if (isRollingStyle) return;
    const cat = overrideCategory || ($("selRandomStyleCategory")?.value || "all");
    if (cat === "off") return;

    const btn = $("btnRandomStyle");
    isRollingStyle = true;
    if (btn) {
      btn.disabled = true;
      btn.textContent = "🎨 ...";
    }

    try {
      const qs = new URLSearchParams({ category: cat });
      const res = await fetch(`/api/styles/random?${qs.toString()}`);
      const data = await res.json();
      if (data && data.additional) {
        applyStyleToHub(data);
        toast(tr("toast_applied", { title: data.title }), "success", 2200);
      }
    } catch (err) {
      toast(`${tr("toast_load_err")}: ${err.message}`, "error");
    } finally {
      isRollingStyle = false;
      if (btn) btn.textContent = tr("btn_random");
      syncStyleControlsState();
    }
  }

  function renderStyleList() {
    const listEl = $("styleDbList");
    const badgeEl = $("styleDbCountBadge");
    if (!listEl) return;

    const query = ($("txtStyleDbSearch")?.value || "").trim().toLowerCase();
    const cat = $("selStyleDbCategory")?.value || "all";

    const filtered = allStyles.filter((s) => {
      if (cat === "favorites" && !s.is_favorite) return false;
      if (cat === "user" && s.source !== "user") return false;
      if (cat !== "all" && cat !== "favorites" && cat !== "user" && s.category !== cat) return false;
      if (!query) return true;
      const hay = `${s.title} ${s.additional} ${s.negative || ""} ${(s.tags || []).join(" ")}`.toLowerCase();
      return hay.includes(query);
    });

    if (badgeEl) badgeEl.textContent = `${filtered.length} / ${allStyles.length} Styles`;

    listEl.innerHTML = "";
    if (!filtered.length) {
      const empty = document.createElement("div");
      empty.style.cssText = "padding: 28px; text-align: center; color: var(--mute); font-size: 13px;";
      empty.textContent = tr("empty_list");
      listEl.appendChild(empty);
      return;
    }

    for (const item of filtered) {
      const card = document.createElement("div");
      card.className = "prompt-db-item";

      const head = document.createElement("div");
      head.className = "prompt-db-item-head";

      const title = document.createElement("span");
      title.className = "prompt-db-item-title";
      title.textContent = item.title;

      const meta = document.createElement("div");
      meta.className = "prompt-db-item-meta";

      const catBadge = document.createElement("span");
      catBadge.className = "prompt-db-badge";
      catBadge.textContent = item.category;
      meta.appendChild(catBadge);

      const srcBadge = document.createElement("span");
      srcBadge.className = `prompt-db-badge ${item.source === "user" ? "is-user" : ""}`;
      srcBadge.textContent = item.source === "user" ? tr("src_user") : item.source === "fooocus" ? tr("src_fooocus") : item.source;
      meta.appendChild(srcBadge);

      head.append(title, meta);

      const addEl = document.createElement("div");
      addEl.className = "prompt-db-text";
      addEl.textContent = item.additional;

      card.append(head, addEl);

      if (item.negative) {
        const negEl = document.createElement("div");
        negEl.className = "prompt-db-sub";
        negEl.textContent = `🚫 Negative: ${item.negative}`;
        card.appendChild(negEl);
      }

      const actions = document.createElement("div");
      actions.className = "prompt-db-item-actions";

      const favBtn = document.createElement("button");
      favBtn.type = "button";
      favBtn.className = "btn-action prompt-tb-btn";
      favBtn.textContent = item.is_favorite ? "⭐" : "☆";
      favBtn.title = tr("btn_fav_title");
      favBtn.addEventListener("click", async () => {
        try {
          const res = await fetch("/api/styles/favorite", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id: item.id }),
          });
          const data = await res.json();
          if (data.ok) {
            item.is_favorite = Boolean(data.is_favorite);
            renderStyleList();
          }
        } catch (_) {}
      });

      const useBtn = document.createElement("button");
      useBtn.type = "button";
      useBtn.className = "btn-action prompt-tb-btn";
      useBtn.style.cssText = "background:var(--accent); color:#fff; border-color:var(--accent);";
      useBtn.textContent = tr("btn_use");
      useBtn.addEventListener("click", () => {
        applyStyleToHub(item);
        closeModal("styleDbModal");
        toast(tr("toast_applied", { title: item.title }), "success", 2400);
      });

      actions.append(favBtn, useBtn);

      if (item.source === "user") {
        const editBtn = document.createElement("button");
        editBtn.type = "button";
        editBtn.className = "btn-action prompt-tb-btn";
        editBtn.textContent = "✏️";
        editBtn.title = tr("btn_edit_title");
        editBtn.addEventListener("click", () => openEditStyleModal(item));

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn-action prompt-tb-btn";
        delBtn.style.color = "var(--danger, #f43f5e)";
        delBtn.textContent = "🗑️";
        delBtn.title = tr("btn_del_title");
        delBtn.addEventListener("click", async () => {
          try {
            const res = await fetch("/api/styles/delete", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ id: item.id }),
            });
            const data = await res.json();
            if (data.ok) {
              await fetchStyleList();
              renderStyleList();
              toast(tr("toast_deleted"), "info", 2200);
            }
          } catch (_) {
            toast(tr("toast_del_err"), "error");
          }
        });
        actions.append(editBtn, delBtn);
      }

      card.appendChild(actions);
      listEl.appendChild(card);
    }
  }

  function openModal(id) { const el = $(id); if (el) el.style.display = "flex"; }
  function closeModal(id) {
    const el = $(id);
    if (el) el.style.display = "none";
    if (id === "styleSaveModal") editingStyleId = null;
  }

  async function openStyleDbModal() {
    applyTranslations();
    openModal("styleDbModal");
    try {
      await fetchStyleList();
      renderStyleList();
    } catch (err) {
      toast(err.message, "error");
    }
  }

  async function openSaveStyleModal() {
    const additional = ($("txtAdditionalPrompt")?.value || "").trim();
    if (!additional) {
      toast(tr("toast_need_add"), "error", 3000);
      return;
    }
    editingStyleId = null;
    if (!allCategories.length) {
      try { await fetchStyleList(); } catch (_) {}
    }
    applyTranslations();
    const negative = ($("txtNegPrompt")?.value || "").trim();
    if ($("txtSaveStyleTitle")) $("txtSaveStyleTitle").value = additional.slice(0, 44).replace(/[,.;:]+$/, "");
    if ($("txtSaveStyleTags")) $("txtSaveStyleTags").value = "";
    if ($("fieldSaveStyleAdditional")) $("fieldSaveStyleAdditional").style.display = "none";
    if ($("fieldSaveStyleNegative")) $("fieldSaveStyleNegative").style.display = "none";
    if ($("saveStylePreviewInfo")) {
      $("saveStylePreviewInfo").style.display = "";
      const c = tr("chars");
      const emp = tr("empty_lbl");
      $("saveStylePreviewInfo").textContent = `Additional: ${additional.length} ${c} · Negative: ${negative ? `${negative.length} ${c}` : emp}`;
    }
    openModal("styleSaveModal");
  }

  async function openEditStyleModal(item) {
    if (!item || !item.id) return;
    editingStyleId = item.id;
    if (!allCategories.length) {
      try { await fetchStyleList(); } catch (_) {}
    }
    applyTranslations();
    if ($("txtSaveStyleTitle")) $("txtSaveStyleTitle").value = item.title || "";
    if ($("txtSaveStyleAdditional")) $("txtSaveStyleAdditional").value = item.additional || "";
    if ($("txtSaveStyleNegative")) $("txtSaveStyleNegative").value = item.negative || "";
    if ($("txtSaveStyleTags")) $("txtSaveStyleTags").value = Array.isArray(item.tags) ? item.tags.join(", ") : "";
    const catSel = $("selSaveStyleCategory");
    if (catSel && item.category) {
      if (![...catSel.options].some((o) => o.value === item.category)) {
        const opt = document.createElement("option");
        opt.value = item.category;
        opt.textContent = item.category;
        catSel.appendChild(opt);
      }
      catSel.value = item.category;
    }
    if ($("fieldSaveStyleAdditional")) $("fieldSaveStyleAdditional").style.display = "";
    if ($("fieldSaveStyleNegative")) $("fieldSaveStyleNegative").style.display = "";
    if ($("saveStylePreviewInfo")) $("saveStylePreviewInfo").style.display = "none";
    openModal("styleSaveModal");
  }

  async function saveCurrentStyle() {
    const isEditing = Boolean(editingStyleId);
    const additional = ((isEditing ? $("txtSaveStyleAdditional")?.value : $("txtAdditionalPrompt")?.value) || "").trim();
    const negative = ((isEditing ? $("txtSaveStyleNegative")?.value : $("txtNegPrompt")?.value) || "").trim();
    const title = ($("txtSaveStyleTitle")?.value || "").trim();
    const category = $("selSaveStyleCategory")?.value || "Custom Styles";
    const tags = ($("txtSaveStyleTags")?.value || "").trim();

    if (!additional) {
      toast(tr("toast_need_add"), "error");
      return;
    }

    const payload = { title, category, tags, additional, negative };
    if (isEditing) payload.id = editingStyleId;

    try {
      const res = await fetch("/api/styles/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error(data.error || tr("toast_save_err"));
      closeModal("styleSaveModal");
      await fetchStyleList();
      if ($("styleDbModal")?.style.display !== "none") {
        renderStyleList();
      }
      toast(tr(isEditing ? "toast_updated" : "toast_saved", { title: data.entry.title }), "success");
    } catch (err) {
      toast(err.message, "error");
    }
  }

  async function runImport() {
    const content = ($("txtStyleImportContent")?.value || "").trim();
    const category = $("selStyleImportCategory")?.value || "Custom Styles";
    if (!content) {
      toast(tr("toast_import_empty"), "error");
      return;
    }
    try {
      const res = await fetch("/api/styles/import", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format: "auto", content, category }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error(data.error || tr("toast_import_err"));
      if ($("txtStyleImportContent")) $("txtStyleImportContent").value = "";
      if ($("fileStyleImport")) $("fileStyleImport").value = "";
      if ($("styleImportPanel")) $("styleImportPanel").style.display = "none";
      await fetchStyleList();
      renderStyleList();
      toast(tr("toast_import_ok", { added: data.added, skipped: data.skipped }), "success", 4000);
    } catch (err) {
      toast(err.message, "error");
    }
  }

  function init() {
    const randSel = $("selRandomStyleCategory");
    if (randSel) {
      randSel.addEventListener("change", () => {
        localStorage.setItem("ta_random_style_cat", randSel.value);
        syncStyleControlsState();
      });
    }

    const autoChk = $("chkAutoRandomStyle");
    if (autoChk) {
      autoChk.checked = localStorage.getItem("ta_auto_random_style") === "1";
      autoChk.addEventListener("change", () => {
        localStorage.setItem("ta_auto_random_style", autoChk.checked ? "1" : "0");
      });
    }

    const applyNegChk = $("chkStyleApplyNeg");
    if (applyNegChk) {
      applyNegChk.checked = localStorage.getItem("ta_style_apply_neg") === "1";
      applyNegChk.addEventListener("change", () => {
        localStorage.setItem("ta_style_apply_neg", applyNegChk.checked ? "1" : "0");
      });
    }

    window.taMaybeAutoRollStyle = async () => {
      const m = $("selRandomStyleCategory")?.value || "off";
      if (m !== "off" && $("chkAutoRandomStyle")?.checked) {
        await triggerRandomStyle(m);
      }
    };

    $("btnRandomStyle")?.addEventListener("click", () => triggerRandomStyle(""));
    $("btnOpenStyleDb")?.addEventListener("click", openStyleDbModal);
    $("btnSaveStyleToDb")?.addEventListener("click", openSaveStyleModal);

    $("btnResetAdditionalPrompt")?.addEventListener("click", (e) => {
      const txtAdd = $("txtAdditionalPrompt");
      if (!txtAdd) return;
      if (e.shiftKey) {
        const cur = txtAdd.value.trim();
        if (cur) {
          localStorage.setItem(LS_DEFAULT_ADD_KEY, cur);
          toast(tr("toast_add_default_saved"), "success", 2400);
        }
        return;
      }
      const defVal = localStorage.getItem(LS_DEFAULT_ADD_KEY) || DEFAULT_ADDITIONAL_PROMPT;
      txtAdd.value = defVal;
      txtAdd.dispatchEvent(new Event("input", { bubbles: true }));
      toast(tr("toast_add_reset"), "info", 2200);
    });

    $("btnStyleDbClose")?.addEventListener("click", () => closeModal("styleDbModal"));
    $("btnStyleSaveClose")?.addEventListener("click", () => closeModal("styleSaveModal"));
    $("btnStyleSaveCancel")?.addEventListener("click", () => closeModal("styleSaveModal"));
    $("btnStyleSaveConfirm")?.addEventListener("click", saveCurrentStyle);

    $("txtStyleDbSearch")?.addEventListener("input", renderStyleList);
    $("selStyleDbCategory")?.addEventListener("change", renderStyleList);

    $("btnStyleDbRandomPick")?.addEventListener("click", async () => {
      const cat = $("selStyleDbCategory")?.value || "all";
      await triggerRandomStyle(cat);
      closeModal("styleDbModal");
    });

    $("btnToggleStyleImport")?.addEventListener("click", () => {
      const p = $("styleImportPanel");
      if (p) p.style.display = p.style.display === "none" ? "flex" : "none";
    });

    $("fileStyleImport")?.addEventListener("change", async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const text = await file.text();
      if ($("txtStyleImportContent")) $("txtStyleImportContent").value = text;
    });

    $("btnRunStyleImport")?.addEventListener("click", runImport);
    $("btnExportUserStyles")?.addEventListener("click", () => {
      window.location.href = "/api/styles/export";
    });

    for (const modalId of ["styleDbModal", "styleSaveModal", "styleAiPickModal"]) {
      $(modalId)?.addEventListener("click", (e) => {
        if (e.target && e.target.id === modalId) closeModal(modalId);
      });
    }

    $("btnAiPickStyle")?.addEventListener("click", openAiStylePick);
    $("btnStyleAiPickClose")?.addEventListener("click", () => closeModal("styleAiPickModal"));

    fetchStyleList().then(() => applyTranslations()).catch(() => applyTranslations());
    const obs = new MutationObserver(() => applyTranslations());
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  }

  async function openAiStylePick() {
    const promptText = ($("txtPrompt")?.value || "").trim();
    if (!promptText) {
      return toast(tr("ai_need_pos"), "error");
    }
    openModal("styleAiPickModal");
    const status = $("styleAiPickStatus");
    const results = $("styleAiPickResults");
    if (status) status.textContent = tr("ai_loading");
    if (results) results.replaceChildren();

    try {
      const selectedModel = ($("selLLMModel")?.value || $("llmModelTriggerLabel")?.textContent || "").trim();
      const resp = await fetch("/api/styles/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: promptText, selected_model: selectedModel }),
      });
      const data = await resp.json();
      if (!resp.ok || !data?.ok) {
        if (status) status.textContent = data?.error || tr("ai_none");
        return;
      }
      if (status) {
        if (data.fallback) {
          status.textContent = data.fallback_reason === "bad_response"
            ? tr("ai_fallback_bad", { model: data.tried_model || "LLM" })
            : tr("ai_fallback");
        } else {
          status.textContent = tr("ai_recommended_by", { model: data.model || "AI" });
        }
      }
      if (results) {
        for (const st of data.picks || []) {
          const card = document.createElement("div");
          card.className = "ai-style-pick-card";
          const head = document.createElement("div");
          head.style.cssText = "display:flex; justify-content:space-between; align-items:center; gap:8px;";
          const title = document.createElement("strong");
          title.textContent = `${st.title} (${st.category || ""})`;
          const applyBtn = document.createElement("button");
          applyBtn.type = "button";
          applyBtn.className = "btn-action";
          applyBtn.style.cssText = "background:var(--accent); color:#fff; border-color:var(--accent);";
          applyBtn.textContent = tr("btn_use");
          applyBtn.addEventListener("click", () => {
            applyStyleToHub(st);
            closeModal("styleAiPickModal");
            toast(tr("toast_applied", { title: st.title || "" }), "success");
          });
          head.append(title, applyBtn);

          const reason = document.createElement("div");
          reason.style.cssText = "font-size:12px; color:var(--text);";
          reason.textContent = st.reason || "";

          const prev = document.createElement("div");
          prev.style.cssText = "font-size:11px; color:var(--mute);";
          prev.textContent = st.additional || "";

          card.append(head, reason, prev);
          results.appendChild(card);
        }
      }
    } catch (e) {
      if (status) status.textContent = tr("ai_error");
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
