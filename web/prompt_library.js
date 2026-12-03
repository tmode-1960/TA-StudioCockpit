/* thomo.ART StudioCockpit - Prompt Randomizer & Prompt Library UI */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);

  let allPrompts = [];
  let allCategories = [];
  let isGeneratingRandom = false;
  let isLLMAvailable = true;

  const I18N = {
    de: {
      btn_random: "🎲 Prompts",
      btn_random_title: "Zufälligen Prompt generieren oder aus Datenbank laden",
      mode_title: "Quelle für Zufalls-Prompt",
      mode_off: "Aus",
      mode_db: "Datenbank",
      mode_wildcard: "Bausteine",
      mode_llm: "KI (LLM)",
      mode_llm_offline: "KI (LLM) (Offline)",
      auto_title: "Bei jedem Klick auf GENERATE IMAGE automatisch einen neuen Zufallsprompt würfeln",
      btn_db: "📚 Datenbank",
      btn_db_title: "Prompt-Datenbank durchsuchen & verwalten",
      btn_save: "💾 Speichern",
      btn_save_title: "Aktuellen Prompt in der Datenbank speichern",
      db_modal_title: "Prompt-Datenbank",
      search_ph: "Suche nach Titel, Prompt oder Tag...",
      cat_all: "Alle Kategorien",
      cat_fav: "⭐ Favoriten",
      cat_user: "👤 Eigene",
      btn_db_random_title: "Zufälligen Prompt aus aktuellem Filter ziehen",
      btn_import: "📥 Import",
      btn_import_title: "JSON, CSV oder TXT-Wildcards importieren",
      btn_export: "📤 Export",
      btn_export_title: "Eigene Prompts als JSON exportieren",
      keep_empty: "Bestehendes Additional / Negative beibehalten, wenn der gewählte Prompt dort leer ist",
      import_run: "Importieren",
      import_ph: "Oder JSON / CSV / zeilenweise Prompts (.txt) direkt hier einfügen...",
      save_modal_title: "💾 Prompt in Datenbank speichern",
      lbl_title: "Titel",
      ph_title: "z. B. Neon Rain Street Portrait",
      lbl_category: "Kategorie",
      lbl_tags: "Tags (kommagetrennt, optional)",
      ph_tags: "z. B. 35mm, moody, portrait",
      btn_cancel: "Abbrechen",
      btn_confirm_save: "💾 Speichern",
      btn_use: "Übernehmen",
      btn_fav_title: "Favorit umschalten",
      btn_del_title: "Eigenen Prompt löschen",
      src_user: "Eigene",
      src_builtin: "Basis",
      empty_list: "Keine Prompts für diesen Filter gefunden.",
      untitled: "Ohne Titel",
      general: "Allgemein",
      empty_lbl: "leer",
      chars: "Zeichen",
      toast_load_err: "Prompt-Datenbank konnte nicht geladen werden.",
      toast_llm_fb: "Kein LLM erreichbar – Baustein-Zufallsgenerator genutzt.",
      toast_llm_ok: "KI-Zufallsprompt erstellt",
      toast_wc_ok: "Baustein-Prompt",
      toast_db_ok: "Datenbank-Prompt",
      toast_random_err: "Fehler beim Zufalls-Prompt",
      toast_fav_err: "Favorit konnte nicht gespeichert werden.",
      toast_applied: "Prompt „{title}“ übernommen.",
      toast_deleted: "Prompt gelöscht.",
      toast_del_err: "Löschen fehlgeschlagen.",
      toast_need_pos: "Bitte zuerst einen Positive Prompt eingeben.",
      toast_save_err: "Speichern fehlgeschlagen.",
      toast_saved: "Prompt „{title}“ gespeichert!",
      toast_import_empty: "Bitte zuerst eine Datei wählen oder Prompts einfügen.",
      toast_import_err: "Import fehlgeschlagen.",
      toast_import_ok: "Import abgeschlossen: {added} neu, {skipped} übersprungen.",
      toast_random_pick_err: "Zufallsauswahl fehlgeschlagen.",
      toast_wf_llm_off: "Workflow-LLM (T2I/I2I) auf Aus gesetzt, damit dein Prompt 1:1 verwendet wird.",
      loading_llm: "⏳ KI...",
      btn_builder: "🧩 Builder",
      btn_builder_title: "Modularer Prompt-Baukasten mit Kategorien & Tag-Regeln",
      btn_extract: "🪄 Extract",
      btn_extract_title: "Prompt-Text oder Bild per KI in Builder-Bausteine zerlegen",
      ext_panel_title: "🪄 KI-Baustein-Extraktion (Text oder Bild → Builder)",
      ext_analyze: "✨ Analysieren",
      ext_ph: "Prompt-Text hier einfügen (oder leer lassen und oben ein Bild wählen)...",
      ext_save_btn: "➕ Auswahl in Builder übernehmen",
      ext_need_input: "Bitte Prompt-Text einfügen oder ein Bild wählen.",
      ext_img_read_err: "Bild konnte nicht gelesen werden.",
      ext_analyzing_img: "Analysiere Bild mit Vision-LLM…",
      ext_analyzing_txt: "Zerlege Prompt mit KI…",
      ext_failed: "Extraktion fehlgeschlagen.",
      ext_none_found: "Keine Bausteine erkannt.",
      ext_found: "{count} Bausteine erkannt ({model}). Prüfen und übernehmen:",
      ext_error: "Fehler bei der KI-Extraktion.",
      ext_none_sel: "Keine Bausteine ausgewählt.",
      ext_saved: "{count} Bausteine in den Prompt Builder übernommen!",
      pb_modal_title: "Modularer Prompt-Baukasten",
      pb_search_ph: "Kategorien oder Bausteine filtern...",
      pb_hide_locked: "Gesperrte ausblenden",
      pb_add_cat: "➕ Kategorie",
      pb_add_cat_title: "Neue Kategorie anlegen",
      pb_merge_btn: "🔀 Merge JSON",
      pb_merge_title: "Builder-JSON oder kompatible JSON-Bibliothek zusammenführen",
      pb_export_title: "Builder als JSON exportieren",
      pb_clear_sel: "↺ Reset Auswahl",
      pb_clear_sel_title: "Aktuelle Auswahl zurücksetzen",
      pb_run_merge: "🔀 Zusammenführen",
      pb_reset_default: "♻️ Standard-Vorlage",
      pb_reset_default_title: "Auf Standard-Vorlage zurücksetzen",
      pb_merge_ph: "Eigenes Builder-JSON oder kompatible Kategorien-JSON-Bibliothek hier einfügen...",
      pb_preview_title: "Vorschau (Positive Prompt)",
      pb_preview_ph: "Wähle oben Bausteine aus...",
      pb_append_btn: "➕ Anhängen",
      pb_append_title: "An bestehenden Positive Prompt anhängen",
      pb_apply_btn: "✅ In Positive übernehmen",
      pb_words: "{count} Wörter",
      pb_active_tags: "Aktive Tags:",
      pb_no_tags: "keine (wähle Bausteine)",
      pb_active_count: "{count} aktiv",
      pb_add_opt: "+ Option",
      pb_del_cat_title: "Kategorie löschen",
      pb_del_cat_confirm: "Kategorie „{name}“ und alle Optionen darin löschen?",
      pb_edit_opt_title: "Option bearbeiten",
      pb_stats: "{cats} Kategorien · {opts} Bausteine",
      pb_save_err: "Builder konnte nicht gespeichert werden.",
      pb_load_err: "Builder konnte nicht geladen werden.",
      pb_cat_name_ph: "Kategorie-Name (z. B. Accessories)",
      pb_cat_tags_ph: "Vergibt Tags (optional, kommagetrennt)",
      pb_cat_need_name: "Bitte Kategorie-Namen eingeben.",
      pb_cat_exists: "Diese Kategorie-ID existiert bereits.",
      pb_opt_name_ph: "Options-Name",
      pb_opt_group_ph: "Untergruppe (optional)",
      pb_opt_prompt_ph: "Prompt-Text dieses Bausteins...",
      pb_opt_provides_ph: "Vergibt Tags (z.B. ADULT, SCIFI)",
      pb_opt_req_all_ph: "Erfordert ALLE (AND)",
      pb_opt_req_any_ph: "Erfordert EINS (OR)",
      pb_opt_excl_ph: "Verbietet (NOT)",
      pb_opt_del: "🗑 Löschen",
      pb_opt_need_fields: "Name und Prompt-Text erforderlich.",
      pb_merge_need_json: "Bitte JSON-Datei wählen oder einfügen.",
      pb_merge_err: "Merge fehlgeschlagen.",
      pb_merge_ok: "Merge OK: +{cats} Kategorien, +{opts} Bausteine",
      pb_reset_confirm: "Builder auf die Standard-Vorlage zurücksetzen?",
      pb_reset_ok: "Standard-Vorlage wiederhergestellt.",
      pb_need_sel: "Bitte zuerst Bausteine auswählen.",
    },
    en: {
      btn_random: "🎲 Prompts",
      btn_random_title: "Generate a random prompt or pick one from the database",
      mode_title: "Random prompt source",
      mode_off: "Off",
      mode_db: "Database",
      mode_wildcard: "Wildcards",
      mode_llm: "AI (LLM)",
      mode_llm_offline: "AI (LLM) (Offline)",
      auto_title: "Automatically roll a new random prompt on every GENERATE IMAGE click",
      btn_db: "📚 Library",
      btn_db_title: "Browse & manage prompt library",
      btn_save: "💾 Save",
      btn_save_title: "Save current prompt to library",
      db_modal_title: "Prompt Library",
      search_ph: "Search by title, prompt or tag...",
      cat_all: "All Categories",
      cat_fav: "⭐ Favorites",
      cat_user: "👤 Custom",
      btn_db_random_title: "Pick a random prompt from the current filter",
      btn_import: "📥 Import",
      btn_import_title: "Import JSON, CSV or TXT wildcards",
      btn_export: "📤 Export",
      btn_export_title: "Export custom prompts as JSON",
      keep_empty: "Keep existing Additional / Negative prompt when the selected entry leaves them empty",
      import_run: "Import",
      import_ph: "Or paste JSON / CSV / line-by-line prompts (.txt) directly here...",
      save_modal_title: "💾 Save Prompt to Library",
      lbl_title: "Title",
      ph_title: "e.g. Neon Rain Street Portrait",
      lbl_category: "Category",
      lbl_tags: "Tags (comma-separated, optional)",
      ph_tags: "e.g. 35mm, moody, portrait",
      btn_cancel: "Cancel",
      btn_confirm_save: "💾 Save",
      btn_use: "Use",
      btn_fav_title: "Toggle favorite",
      btn_del_title: "Delete custom prompt",
      src_user: "Custom",
      src_builtin: "Built-in",
      empty_list: "No prompts found for this filter.",
      untitled: "Untitled",
      general: "General",
      empty_lbl: "empty",
      chars: "chars",
      toast_load_err: "Failed to load prompt library.",
      toast_llm_fb: "No LLM reachable – used wildcard generator instead.",
      toast_llm_ok: "AI random prompt created",
      toast_wc_ok: "Wildcard prompt",
      toast_db_ok: "Library prompt",
      toast_random_err: "Random prompt failed",
      toast_fav_err: "Could not save favorite.",
      toast_applied: "Loaded prompt “{title}”.",
      toast_deleted: "Prompt deleted.",
      toast_del_err: "Delete failed.",
      toast_need_pos: "Please enter a Positive Prompt first.",
      toast_save_err: "Save failed.",
      toast_saved: "Saved prompt “{title}”!",
      toast_import_empty: "Please choose a file or paste prompts first.",
      toast_import_err: "Import failed.",
      toast_import_ok: "Import complete: {added} added, {skipped} skipped.",
      toast_random_pick_err: "Random selection failed.",
      toast_wf_llm_off: "Switched workflow LLM (T2I/I2I) to Off so your selected prompt is used as-is.",
      loading_llm: "⏳ AI...",
      btn_builder: "🧩 Builder",
      btn_builder_title: "Modular Prompt Builder with categories & tag rules",
      btn_extract: "🪄 Extract",
      btn_extract_title: "Decompose a prompt or image into Builder blocks via AI",
      ext_panel_title: "🪄 AI Block Extraction (Text or Image → Builder)",
      ext_analyze: "✨ Analyze",
      ext_ph: "Paste prompt text here (or leave empty and choose an image above)...",
      ext_save_btn: "➕ Add Selected to Builder",
      ext_need_input: "Please paste prompt text or choose an image.",
      ext_img_read_err: "Could not read image file.",
      ext_analyzing_img: "Analyzing image with Vision LLM…",
      ext_analyzing_txt: "Extracting building blocks with AI…",
      ext_failed: "Extraction failed.",
      ext_none_found: "No building blocks detected.",
      ext_found: "{count} blocks detected ({model}). Review and add:",
      ext_error: "Error during AI extraction.",
      ext_none_sel: "No blocks selected.",
      ext_saved: "Added {count} blocks to Prompt Builder!",
      pb_modal_title: "Modular Prompt Builder",
      pb_search_ph: "Filter categories or blocks...",
      pb_hide_locked: "Hide locked",
      pb_add_cat: "➕ Category",
      pb_add_cat_title: "Add new category",
      pb_merge_btn: "🔀 Merge JSON",
      pb_merge_title: "Merge Builder JSON or compatible JSON library",
      pb_export_title: "Export Builder as JSON",
      pb_clear_sel: "↺ Clear Selection",
      pb_clear_sel_title: "Clear current selection",
      pb_run_merge: "🔀 Merge",
      pb_reset_default: "♻️ Default Template",
      pb_reset_default_title: "Reset to default template",
      pb_merge_ph: "Paste custom Builder JSON or compatible category JSON library here...",
      pb_preview_title: "Preview (Positive Prompt)",
      pb_preview_ph: "Select building blocks above...",
      pb_append_btn: "➕ Append",
      pb_append_title: "Append to existing Positive Prompt",
      pb_apply_btn: "✅ Apply to Positive",
      pb_words: "{count} words",
      pb_active_tags: "Active Tags:",
      pb_no_tags: "none (select blocks)",
      pb_active_count: "{count} active",
      pb_add_opt: "+ Option",
      pb_del_cat_title: "Delete category",
      pb_del_cat_confirm: "Delete category “{name}” and all options inside it?",
      pb_edit_opt_title: "Edit option",
      pb_stats: "{cats} categories · {opts} blocks",
      pb_save_err: "Could not save Builder.",
      pb_load_err: "Could not load Builder.",
      pb_cat_name_ph: "Category name (e.g. Accessories)",
      pb_cat_tags_ph: "Provides tags (optional, comma-separated)",
      pb_cat_need_name: "Please enter a category name.",
      pb_cat_exists: "This category ID already exists.",
      pb_opt_name_ph: "Option name",
      pb_opt_group_ph: "Subgroup (optional)",
      pb_opt_prompt_ph: "Prompt text for this block...",
      pb_opt_provides_ph: "Provides tags (e.g. ADULT, SCIFI)",
      pb_opt_req_all_ph: "Requires ALL (AND)",
      pb_opt_req_any_ph: "Requires ANY (OR)",
      pb_opt_excl_ph: "Excludes (NOT)",
      pb_opt_del: "🗑 Delete",
      pb_opt_need_fields: "Name and prompt text are required.",
      pb_merge_need_json: "Please choose or paste a JSON file.",
      pb_merge_err: "Merge failed.",
      pb_merge_ok: "Merge OK: +{cats} categories, +{opts} blocks",
      pb_reset_confirm: "Reset Builder to the default template?",
      pb_reset_ok: "Restored default template.",
      pb_need_sel: "Please select blocks first.",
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

  function syncRandomControlsState() {
    const mode = $("selRandomPromptMode")?.value || "db";
    const isOff = mode === "off";
    const btn = $("btnRandomPrompt");
    const chk = $("chkAutoRandomPrompt");
    const lbl = $("lblAutoRandomPrompt");
    if (btn && !isGeneratingRandom) {
      btn.disabled = isOff;
    }
    if (chk) {
      chk.disabled = isOff;
    }
    if (lbl) {
      lbl.style.opacity = isOff ? "0.45" : "";
      lbl.style.pointerEvents = isOff ? "none" : "";
    }
  }

  function applyLLMStatusAvailability(detail) {
    if (!detail) return;
    isLLMAvailable = Boolean(detail.reachable);
    const modeSel = $("selRandomPromptMode");
    if (modeSel) {
      const llmOpt = [...modeSel.options].find((o) => o.value === "llm");
      if (llmOpt) {
        llmOpt.disabled = !isLLMAvailable;
        llmOpt.textContent = isLLMAvailable ? tr("mode_llm") : tr("mode_llm_offline");
      }
      if (!isLLMAvailable && modeSel.value === "llm") {
        modeSel.value = "db";
        localStorage.setItem("ta_random_prompt_mode", "db");
      }
    }
    syncRandomControlsState();
  }

  function applyTranslations() {
    const setTxt = (id, key) => {
      const el = $(id);
      if (el) el.textContent = tr(key);
    };
    const setTitle = (id, key) => {
      const el = $(id);
      if (el) el.title = tr(key);
    };
    const setPh = (id, key) => {
      const el = $(id);
      if (el) el.placeholder = tr(key);
    };

    if (!isGeneratingRandom) setTxt("btnRandomPrompt", "btn_random");
    setTitle("btnRandomPrompt", "btn_random_title");
    setTitle("selRandomPromptMode", "mode_title");
    const modeSel = $("selRandomPromptMode");
    if (modeSel) {
      for (const opt of modeSel.options) {
        if (opt.value === "off") opt.textContent = tr("mode_off");
        if (opt.value === "db") opt.textContent = tr("mode_db");
        if (opt.value === "wildcard") opt.textContent = tr("mode_wildcard");
        if (opt.value === "llm") {
          opt.disabled = !isLLMAvailable;
          opt.textContent = isLLMAvailable ? tr("mode_llm") : tr("mode_llm_offline");
        }
      }
    }
    syncRandomControlsState();
    setTxt("btnOpenPromptBuilder", "btn_builder");
    setTitle("btnOpenPromptBuilder", "btn_builder_title");
    setTxt("btnOpenPromptDb", "btn_db");
    setTitle("lblAutoRandomPrompt", "auto_title");
    setTitle("btnOpenPromptDb", "btn_db_title");
    setTxt("btnSavePromptToDb", "btn_save");
    setTitle("btnSavePromptToDb", "btn_save_title");

    // DB Modal
    const dbHeaderTitle = $("promptDbModal")?.querySelector(".modal-header h3 span:nth-child(2)");
    if (dbHeaderTitle) dbHeaderTitle.textContent = tr("db_modal_title");
    setPh("txtPromptDbSearch", "search_ph");
    setTxt("btnPromptDbRandomPick", "btn_random");
    setTitle("btnPromptDbRandomPick", "btn_db_random_title");
    setTxt("btnTogglePromptExtract", "btn_extract");
    setTitle("btnTogglePromptExtract", "btn_extract_title");
    setTxt("btnTogglePromptImport", "btn_import");
    setTitle("btnTogglePromptImport", "btn_import_title");
    setTxt("btnExportUserPrompts", "btn_export");
    setTitle("btnExportUserPrompts", "btn_export_title");

    // Extract Panel
    const extTitle = $("promptExtractPanel")?.querySelector("strong");
    if (extTitle) extTitle.textContent = tr("ext_panel_title");
    setTxt("btnRunPromptExtract", "ext_analyze");
    setTxt("btnExtractCancel", "btn_cancel");
    setPh("txtPromptExtractSource", "ext_ph");
    setTxt("btnExtractSaveToBuilder", "ext_save_btn");

    // Builder Modal
    setTxt("pbModalTitle", "pb_modal_title");
    setPh("txtPbSearch", "pb_search_ph");
    const hideLockedSpan = $("chkPbHideLocked")?.parentElement?.querySelector("span");
    if (hideLockedSpan) hideLockedSpan.textContent = tr("pb_hide_locked");
    setTxt("btnPbAddCategory", "pb_add_cat");
    setTitle("btnPbAddCategory", "pb_add_cat_title");
    setTxt("btnPbToggleMerge", "pb_merge_btn");
    setTitle("btnPbToggleMerge", "pb_merge_title");
    setTxt("btnPbExport", "btn_export");
    setTitle("btnPbExport", "pb_export_title");
    setTxt("btnPbClearSel", "pb_clear_sel");
    setTitle("btnPbClearSel", "pb_clear_sel_title");
    setTxt("btnPbRunMerge", "pb_run_merge");
    setTxt("btnPbCancelMerge", "btn_cancel");
    setTxt("btnPbResetDefault", "pb_reset_default");
    setTitle("btnPbResetDefault", "pb_reset_default_title");
    setPh("txtPbMergeContent", "pb_merge_ph");
    const pbPrevTitle = $("promptBuilderModal")?.querySelector(".pb-preview-box strong");
    if (pbPrevTitle) pbPrevTitle.textContent = tr("pb_preview_title");
    setPh("txtPbPreview", "pb_preview_ph");
    setTxt("btnPbAppendPositive", "pb_append_btn");
    setTitle("btnPbAppendPositive", "pb_append_title");
    setTxt("btnPbApplyPositive", "pb_apply_btn");
    if (builderDoc && $("promptBuilderModal")?.style.display !== "none") {
      renderBuilder();
    }

    const keepSpan = $("chkPromptKeepEmpty")?.parentElement?.querySelector("span");
    if (keepSpan) keepSpan.textContent = tr("keep_empty");
    setTxt("btnRunPromptImport", "import_run");
    setPh("txtPromptImportContent", "import_ph");

    // Save Modal
    const saveHeader = $("promptSaveModal")?.querySelector(".modal-header h3");
    if (saveHeader) saveHeader.textContent = tr("save_modal_title");
    const saveLabels = $("promptSaveModal")?.querySelectorAll(".field-label span");
    if (saveLabels && saveLabels.length >= 3) {
      saveLabels[0].textContent = tr("lbl_title");
      saveLabels[1].textContent = tr("lbl_category");
      saveLabels[2].textContent = tr("lbl_tags");
    }
    setPh("txtSavePromptTitle", "ph_title");
    setPh("txtSavePromptTags", "ph_tags");
    setTxt("btnPromptSaveCancel", "btn_cancel");
    setTxt("btnPromptSaveConfirm", "btn_confirm_save");

    populateCategorySelects();
    if ($("promptDbModal")?.style.display !== "none" && allPrompts.length) {
      renderPromptList();
    }
  }

  function toast(msg, type = "info", duration = 3500) {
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

  function ensureWorkflowLLMOff() {
    if (typeof window.taDisableWorkflowLLM === "function") {
      const changed = window.taDisableWorkflowLLM();
      if (changed) {
        toast(tr("toast_wf_llm_off"), "info", 3200);
      }
    }
  }

  function applyPromptToHub(entry) {
    const txtPos = $("txtPrompt");
    const txtAdd = $("txtAdditionalPrompt");
    const txtNeg = $("txtNegPrompt");
    if (!txtPos) return;

    ensureWorkflowLLMOff();
    const keepEmpty = $("chkPromptKeepEmpty") ? $("chkPromptKeepEmpty").checked : true;

    txtPos.value = entry.positive || "";
    txtPos.dispatchEvent(new Event("input", { bubbles: true }));

    if (txtAdd) {
      if (entry.additional || !keepEmpty) {
        txtAdd.value = entry.additional || "";
        txtAdd.dispatchEvent(new Event("input", { bubbles: true }));
      }
    }
    if (txtNeg) {
      if (entry.negative || !keepEmpty) {
        txtNeg.value = entry.negative || "";
        txtNeg.dispatchEvent(new Event("input", { bubbles: true }));
      }
    }
  }

  async function fetchPromptList() {
    const res = await fetch("/api/prompts/list");
    if (!res.ok) throw new Error(tr("toast_load_err"));
    const data = await res.json();
    allPrompts = Array.isArray(data.prompts) ? data.prompts : [];
    allCategories = Array.isArray(data.categories) ? data.categories : [];
    populateCategorySelects();
    return data;
  }

  function populateCategorySelects() {
    const filterSel = $("selPromptDbCategory");
    const saveSel = $("selSavePromptCategory");
    const importSel = $("selPromptImportCategory");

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

    for (const sel of [saveSel, importSel]) {
      if (!sel) continue;
      const prev = sel.value;
      sel.innerHTML = "";
      for (const cat of allCategories) {
        const opt = document.createElement("option");
        opt.value = cat;
        opt.textContent = cat;
        sel.appendChild(opt);
      }
      if (prev && [...sel.options].some((o) => o.value === prev)) {
        sel.value = prev;
      }
    }
  }

  async function triggerRandomPrompt(overrideCategory = "") {
    if (isGeneratingRandom) return;
    const modeSel = $("selRandomPromptMode");
    const mode = modeSel ? modeSel.value : "db";
    if (mode === "off") return;
    const btn = $("btnRandomPrompt");
    const category =
      overrideCategory ||
      ($("selPromptDbCategory") && $("promptDbModal")?.style.display !== "none"
        ? $("selPromptDbCategory").value
        : "");

    isGeneratingRandom = true;
    if (btn) {
      btn.disabled = true;
      btn.textContent = mode === "llm" ? tr("loading_llm") : "🎲 ...";
    }

    try {
      let data;
      if (mode === "llm") {
        const selectedModel =
          ($("selLLMModel")?.value || $("llmModelTriggerLabel")?.textContent || "").trim();
        const res = await fetch("/api/prompts/random_llm", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            category: category === "all" ? "" : category,
            selected_model: selectedModel,
          }),
        });
        data = await res.json();
        if (data.fallback) {
          toast(tr("toast_llm_fb"), "info", 3500);
        } else {
          toast(`${tr("toast_llm_ok")} (${data.model || "LLM"})`, "success", 2800);
        }
      } else {
        const qs = new URLSearchParams({ mode });
        if (category) qs.set("category", category);
        const res = await fetch(`/api/prompts/random?${qs.toString()}`);
        data = await res.json();
        if (mode === "wildcard") {
          toast(`${tr("toast_wc_ok")}: ${data.category || ""}`, "success", 2200);
        } else {
          toast(`${tr("toast_db_ok")}: ${data.title || ""}`, "success", 2200);
        }
      }

      if (data && data.positive) {
        applyPromptToHub(data);
      }
    } catch (err) {
      toast(`${tr("toast_random_err")}: ${err.message}`, "error");
    } finally {
      isGeneratingRandom = false;
      if (btn) {
        btn.disabled = false;
        btn.textContent = tr("btn_random");
      }
    }
  }

  function renderPromptList() {
    const listEl = $("promptDbList");
    const badgeEl = $("promptDbCountBadge");
    if (!listEl) return;

    const query = ($("txtPromptDbSearch")?.value || "").trim().toLowerCase();
    const cat = $("selPromptDbCategory")?.value || "all";

    const filtered = allPrompts.filter((p) => {
      if (cat === "favorites" && !p.is_favorite) return false;
      if (cat === "user" && p.source !== "user") return false;
      if (cat !== "all" && cat !== "favorites" && cat !== "user" && p.category !== cat) return false;
      if (!query) return true;
      const hay = `${p.title} ${p.positive} ${p.additional || ""} ${p.negative || ""} ${(p.tags || []).join(" ")}`.toLowerCase();
      return hay.includes(query);
    });

    if (badgeEl) {
      badgeEl.textContent = `${filtered.length} / ${allPrompts.length} Prompts`;
    }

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
      title.textContent = item.title || tr("untitled");

      const meta = document.createElement("div");
      meta.className = "prompt-db-item-meta";

      const catBadge = document.createElement("span");
      catBadge.className = "prompt-db-badge";
      catBadge.textContent = item.category || tr("general");
      meta.appendChild(catBadge);

      const srcBadge = document.createElement("span");
      srcBadge.className = `prompt-db-badge ${item.source === "user" ? "is-user" : ""}`;
      srcBadge.textContent =
        item.source === "user" ? tr("src_user") : item.source === "builtin" ? tr("src_builtin") : item.source;
      meta.appendChild(srcBadge);

      head.append(title, meta);

      const posEl = document.createElement("div");
      posEl.className = "prompt-db-text";
      posEl.textContent = item.positive;

      card.append(head, posEl);

      if (item.additional) {
        const addEl = document.createElement("div");
        addEl.className = "prompt-db-sub";
        addEl.textContent = `✨ Additional: ${item.additional}`;
        card.appendChild(addEl);
      }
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
          const res = await fetch("/api/prompts/favorite", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id: item.id }),
          });
          const data = await res.json();
          if (data.ok) {
            item.is_favorite = Boolean(data.is_favorite);
            renderPromptList();
          }
        } catch (e) {
          toast(tr("toast_fav_err"), "error");
        }
      });

      const useBtn = document.createElement("button");
      useBtn.type = "button";
      useBtn.className = "btn-action prompt-tb-btn";
      useBtn.style.cssText = "background:var(--accent); color:#fff; border-color:var(--accent);";
      useBtn.textContent = tr("btn_use");
      useBtn.addEventListener("click", () => {
        applyPromptToHub(item);
        closeModal("promptDbModal");
        toast(tr("toast_applied", { title: item.title }), "success", 2400);
      });

      actions.append(favBtn, useBtn);

      if (item.source === "user") {
        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn-action prompt-tb-btn";
        delBtn.style.color = "var(--danger, #f43f5e)";
        delBtn.textContent = "🗑️";
        delBtn.title = tr("btn_del_title");
        delBtn.addEventListener("click", async () => {
          try {
            const res = await fetch("/api/prompts/delete", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ id: item.id }),
            });
            const data = await res.json();
            if (data.ok) {
              await fetchPromptList();
              renderPromptList();
              toast(tr("toast_deleted"), "info", 2200);
            }
          } catch (e) {
            toast(tr("toast_del_err"), "error");
          }
        });
        actions.appendChild(delBtn);
      }

      card.appendChild(actions);
      listEl.appendChild(card);
    }
  }

  function openModal(id) {
    const el = $(id);
    if (el) el.style.display = "flex";
  }

  function closeModal(id) {
    const el = $(id);
    if (el) el.style.display = "none";
  }

  async function openPromptDbModal() {
    applyTranslations();
    openModal("promptDbModal");
    try {
      await fetchPromptList();
      renderPromptList();
    } catch (err) {
      toast(err.message, "error");
    }
  }

  async function openSavePromptModal() {
    const positive = ($("txtPrompt")?.value || "").trim();
    if (!positive) {
      toast(tr("toast_need_pos"), "error", 3000);
      return;
    }
    if (!allCategories.length) {
      try {
        await fetchPromptList();
      } catch (_) {}
    }
    applyTranslations();
    const additional = ($("txtAdditionalPrompt")?.value || "").trim();
    const negative = ($("txtNegPrompt")?.value || "").trim();
    if ($("txtSavePromptTitle")) {
      $("txtSavePromptTitle").value = positive.slice(0, 48).replace(/[,.;:]+$/, "");
    }
    if ($("txtSavePromptTags")) $("txtSavePromptTags").value = "";
    if ($("savePromptPreviewInfo")) {
      const c = tr("chars");
      const emp = tr("empty_lbl");
      const parts = [`Positive: ${positive.length} ${c}`];
      parts.push(additional ? `Additional: ${additional.length} ${c}` : `Additional: ${emp}`);
      parts.push(negative ? `Negative: ${negative.length} ${c}` : `Negative: ${emp}`);
      $("savePromptPreviewInfo").textContent = parts.join(" · ");
    }
    openModal("promptSaveModal");
  }

  async function saveCurrentPrompt() {
    const positive = ($("txtPrompt")?.value || "").trim();
    const additional = ($("txtAdditionalPrompt")?.value || "").trim();
    const negative = ($("txtNegPrompt")?.value || "").trim();
    const title = ($("txtSavePromptTitle")?.value || "").trim();
    const category = $("selSavePromptCategory")?.value || "Cinematic & Street";
    const tags = ($("txtSavePromptTags")?.value || "").trim();

    if (!positive) {
      toast(tr("toast_need_pos"), "error");
      return;
    }

    try {
      const res = await fetch("/api/prompts/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, category, tags, positive, additional, negative }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        throw new Error(data.error || tr("toast_save_err"));
      }
      closeModal("promptSaveModal");
      toast(tr("toast_saved", { title: data.entry.title }), "success");
    } catch (err) {
      toast(err.message, "error");
    }
  }

  async function runImport() {
    const content = ($("txtPromptImportContent")?.value || "").trim();
    const category = $("selPromptImportCategory")?.value || "Cinematic & Street";
    if (!content) {
      toast(tr("toast_import_empty"), "error");
      return;
    }
    try {
      const res = await fetch("/api/prompts/import", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format: "auto", content, category }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        throw new Error(data.error || tr("toast_import_err"));
      }
      if ($("txtPromptImportContent")) $("txtPromptImportContent").value = "";
      if ($("filePromptImport")) $("filePromptImport").value = "";
      if ($("promptImportPanel")) $("promptImportPanel").style.display = "none";
      await fetchPromptList();
      renderPromptList();
      toast(tr("toast_import_ok", { added: data.added, skipped: data.skipped }), "success", 4000);
    } catch (err) {
      toast(err.message, "error");
    }
  }

  function init() {
    const modeSel = $("selRandomPromptMode");
    if (modeSel) {
      const savedMode = localStorage.getItem("ta_random_prompt_mode");
      if (savedMode && [...modeSel.options].some((o) => o.value === savedMode)) {
        modeSel.value = savedMode;
      } else {
        modeSel.value = "db";
      }
      modeSel.addEventListener("change", () => {
        localStorage.setItem("ta_random_prompt_mode", modeSel.value);
        syncRandomControlsState();
        if (modeSel.value !== "off") {
          ensureWorkflowLLMOff();
        }
      });
    }

    window.taOnWorkflowLLMEnabled = () => {
      if (modeSel && modeSel.value !== "off") {
        modeSel.value = "off";
        localStorage.setItem("ta_random_prompt_mode", "off");
        syncRandomControlsState();
      }
    };

    const autoChk = $("chkAutoRandomPrompt");
    if (autoChk) {
      autoChk.checked = localStorage.getItem("ta_auto_random_prompt") === "1";
      autoChk.addEventListener("change", () => {
        localStorage.setItem("ta_auto_random_prompt", autoChk.checked ? "1" : "0");
      });
    }

    window.taMaybeAutoRollPrompt = async () => {
      const m = $("selRandomPromptMode")?.value || "off";
      if (m !== "off" && $("chkAutoRandomPrompt")?.checked) {
        await triggerRandomPrompt("");
      }
    };

    window.addEventListener("ta-llm-status", (e) => applyLLMStatusAvailability(e.detail));
    if (window.__taLastLLMStatus) {
      applyLLMStatusAvailability(window.__taLastLLMStatus);
    }

    $("btnRandomPrompt")?.addEventListener("click", () => triggerRandomPrompt(""));
    $("btnOpenPromptDb")?.addEventListener("click", openPromptDbModal);
    $("btnSavePromptToDb")?.addEventListener("click", openSavePromptModal);

    $("btnPromptDbClose")?.addEventListener("click", () => closeModal("promptDbModal"));
    $("btnPromptSaveClose")?.addEventListener("click", () => closeModal("promptSaveModal"));
    $("btnPromptSaveCancel")?.addEventListener("click", () => closeModal("promptSaveModal"));
    $("btnPromptSaveConfirm")?.addEventListener("click", saveCurrentPrompt);

    $("txtPromptDbSearch")?.addEventListener("input", renderPromptList);
    $("selPromptDbCategory")?.addEventListener("change", renderPromptList);

    $("btnPromptDbRandomPick")?.addEventListener("click", async () => {
      const cat = $("selPromptDbCategory")?.value || "all";
      const qs = new URLSearchParams({ mode: "db", category: cat });
      try {
        const res = await fetch(`/api/prompts/random?${qs.toString()}`);
        const data = await res.json();
        if (data && data.positive) {
          applyPromptToHub(data);
          closeModal("promptDbModal");
          toast(`${tr("toast_db_ok")}: ${data.title || ""}`, "success", 2500);
        }
      } catch (e) {
        toast(tr("toast_random_pick_err"), "error");
      }
    });

    $("btnTogglePromptImport")?.addEventListener("click", () => {
      const p = $("promptImportPanel");
      if (p) p.style.display = p.style.display === "none" ? "flex" : "none";
    });

    $("filePromptImport")?.addEventListener("change", async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const text = await file.text();
      if ($("txtPromptImportContent")) {
        $("txtPromptImportContent").value = text;
      }
    });

    $("btnRunPromptImport")?.addEventListener("click", runImport);

    $("btnExportUserPrompts")?.addEventListener("click", () => {
      window.location.href = "/api/prompts/export?scope=user";
    });

    for (const modalId of ["promptDbModal", "promptSaveModal", "promptBuilderModal"]) {
      $(modalId)?.addEventListener("click", (e) => {
        if (e.target && e.target.id === modalId) closeModal(modalId);
      });
    }

    initBuilderAndExtract();

    // Apply initial language and react immediately when <html lang="..."> changes
    applyTranslations();
    const obs = new MutationObserver(() => applyTranslations());
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  }

  // -------------------------------------------------------------------------
  // Modular Prompt Builder (Categories, Tag Rules, Merge) & AI Extraction
  // -------------------------------------------------------------------------
  let builderDoc = null;
  let builderSelections = {}; // { catId: [optName, ...] }
  let extractedDrafts = [];

  function parseTagList(str) {
    return [...new Set(
      String(str || "")
        .split(/[,;\n]+/)
        .map((t) => t.trim().toUpperCase().replace(/[^A-Z0-9_]+/g, "_").replace(/^_+|_+$/g, ""))
        .filter(Boolean)
    )];
  }

  function tagRuleAllows(opt, activeTags) {
    const reqAll = opt?.requires_all || [];
    const reqAny = opt?.requires_any || [];
    const excl = opt?.excludes || [];
    return (
      reqAll.every((t) => activeTags.has(t)) &&
      (!reqAny.length || reqAny.some((t) => activeTags.has(t))) &&
      !excl.some((t) => activeTags.has(t))
    );
  }

  function computeActiveTags() {
    const tags = new Set();
    if (!builderDoc) return tags;
    const cats = builderDoc.categories || [];
    const optsMap = builderDoc.options || {};
    let changed = true;
    let passes = 0;
    while (changed && passes++ < cats.length + 12) {
      changed = false;
      for (const cat of cats) {
        const selList = builderSelections[cat.id] || [];
        if (selList.length) {
          for (const t of cat.provides || []) {
            if (!tags.has(t)) { tags.add(t); changed = true; }
          }
        }
        for (const name of selList) {
          const opt = optsMap[cat.id]?.[name];
          if (!opt || !tagRuleAllows(opt, tags)) continue;
          for (const t of opt.provides || []) {
            if (!tags.has(t)) { tags.add(t); changed = true; }
          }
        }
      }
    }
    return tags;
  }

  function assembleBuilderPrompt() {
    if (!builderDoc) return "";
    const parts = [];
    for (const cat of builderDoc.categories || []) {
      for (const name of builderSelections[cat.id] || []) {
        const p = (builderDoc.options?.[cat.id]?.[name]?.prompt || "").trim();
        if (p) parts.push(p.replace(/[,\s]+$/, ""));
      }
    }
    return parts.join(", ");
  }

  function updateBuilderPreview() {
    const preview = $("txtPbPreview");
    const countEl = $("pbPreviewCount");
    if (!preview) return;
    const assembled = assembleBuilderPrompt();
    preview.value = assembled;
    const words = assembled ? assembled.split(/\s+/).filter(Boolean).length : 0;
    if (countEl) countEl.textContent = tr("pb_words", { count: words });
  }

  function renderBuilder() {
    if (!builderDoc) return;
    const activeTags = computeActiveTags();
    const query = ($("txtPbSearch")?.value || "").trim().toLowerCase();
    const hideLocked = !!$("chkPbHideLocked")?.checked;

    const tagsBar = $("pbActiveTagsBar");
    if (tagsBar) {
      tagsBar.replaceChildren();
      const lbl = document.createElement("span");
      lbl.textContent = tr("pb_active_tags");
      tagsBar.appendChild(lbl);
      if (!activeTags.size) {
        const none = document.createElement("span");
        none.textContent = tr("pb_no_tags");
        tagsBar.appendChild(none);
      } else {
        for (const t of activeTags) {
          const b = document.createElement("span");
          b.className = "pb-tag-badge";
          b.textContent = t;
          tagsBar.appendChild(b);
        }
      }
    }

    const cats = builderDoc.categories || [];
    let totalOpts = 0;
    const listEl = $("pbCategoriesList");
    if (!listEl) return;
    const openIds = new Set([...listEl.querySelectorAll("details.pb-cat-card[open]")].map((d) => d.dataset.catId));
    listEl.replaceChildren();

    for (const cat of cats) {
      const catOpts = builderDoc.options?.[cat.id] || {};
      const entries = Object.entries(catOpts);
      totalOpts += entries.length;

      const filtered = entries.filter(([name, opt]) => {
        const allowed = tagRuleAllows(opt, activeTags) || (builderSelections[cat.id] || []).includes(name);
        if (hideLocked && !allowed) return false;
        if (!query) return true;
        return (
          cat.name.toLowerCase().includes(query) ||
          name.toLowerCase().includes(query) ||
          (opt.prompt || "").toLowerCase().includes(query) ||
          (opt.group || "").toLowerCase().includes(query)
        );
      });

      if (query && !filtered.length && !cat.name.toLowerCase().includes(query)) continue;

      const details = document.createElement("details");
      details.className = "pb-cat-card";
      details.dataset.catId = cat.id;
      if (openIds.size ? openIds.has(cat.id) : true) details.open = true;

      const summary = document.createElement("summary");
      const titleSpan = document.createElement("span");
      const selCount = (builderSelections[cat.id] || []).length;
      titleSpan.textContent = `${cat.name} (${filtered.length})${selCount ? ` · ${tr("pb_active_count", { count: selCount })}` : ""}`;

      const actWrap = document.createElement("span");
      actWrap.className = "pb-cat-actions";
      const btnAddOpt = document.createElement("button");
      btnAddOpt.type = "button";
      btnAddOpt.className = "btn-action prompt-tb-btn";
      btnAddOpt.textContent = tr("pb_add_opt");
      btnAddOpt.addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        openPbOptionEditor(cat.id, null);
      });
      const btnDelCat = document.createElement("button");
      btnDelCat.type = "button";
      btnDelCat.className = "btn-action prompt-tb-btn";
      btnDelCat.textContent = "🗑";
      btnDelCat.title = tr("pb_del_cat_title");
      btnDelCat.addEventListener("click", async (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        if (!confirm(tr("pb_del_cat_confirm", { name: cat.name }))) return;
        builderDoc.categories = builderDoc.categories.filter((c) => c.id !== cat.id);
        delete builderDoc.options[cat.id];
        delete builderSelections[cat.id];
        await persistBuilderDoc();
        renderBuilder();
      });
      actWrap.append(btnAddOpt, btnDelCat);
      summary.append(titleSpan, actWrap);
      details.appendChild(summary);

      const grid = document.createElement("div");
      grid.className = "pb-options-grid";
      for (const [optName, opt] of filtered) {
        const isSel = (builderSelections[cat.id] || []).includes(optName);
        const allowed = tagRuleAllows(opt, activeTags) || isSel;

        const wrap = document.createElement("div");
        wrap.className = `pb-opt-chip-wrap${isSel ? " selected" : ""}${!allowed ? " locked" : ""}`;
        const rulesText = [
          opt.provides?.length ? `+${opt.provides.join(",")}` : "",
          opt.requires_all?.length ? `AND:${opt.requires_all.join(",")}` : "",
          opt.requires_any?.length ? `OR:${opt.requires_any.join(",")}` : "",
          opt.excludes?.length ? `NOT:${opt.excludes.join(",")}` : "",
        ].filter(Boolean).join(" | ");
        wrap.title = `${opt.prompt || ""}${rulesText ? `\n[${rulesText}]` : ""}`;

        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "pb-opt-chip-btn";
        btn.textContent = opt.group ? `${opt.group}: ${optName}` : optName;
        btn.disabled = !allowed;
        btn.addEventListener("click", () => {
          const cur = builderSelections[cat.id] || [];
          if (cur.includes(optName)) {
            builderSelections[cat.id] = cur.filter((x) => x !== optName);
          } else {
            builderSelections[cat.id] = [...cur, optName];
          }
          renderBuilder();
        });

        const editBtn = document.createElement("button");
        editBtn.type = "button";
        editBtn.className = "pb-opt-chip-edit";
        editBtn.textContent = "✎";
        editBtn.title = tr("pb_edit_opt_title");
        editBtn.addEventListener("click", () => openPbOptionEditor(cat.id, optName));

        wrap.append(btn, editBtn);
        grid.appendChild(wrap);
      }
      details.appendChild(grid);
      listEl.appendChild(details);
    }

    if ($("pbStatsBadge")) {
      $("pbStatsBadge").textContent = tr("pb_stats", { cats: cats.length, opts: totalOpts });
    }
    updateBuilderPreview();
  }

  async function persistBuilderDoc() {
    if (!builderDoc) return;
    try {
      const res = await fetch("/api/prompts/builder/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ doc: builderDoc }),
      });
      const data = await res.json();
      if (data?.ok && data.doc) builderDoc = data.doc;
    } catch (e) {
      toast(tr("pb_save_err"), "error");
    }
  }

  function openPbCategoryEditor() {
    const panel = $("pbEditorPanel");
    if (!panel) return;
    panel.style.display = "flex";
    panel.innerHTML = `
      <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
        <input type="text" id="txtPbNewCatName" placeholder="${esc(tr("pb_cat_name_ph"))}" style="flex:1; min-width:180px;">
        <input type="text" id="txtPbNewCatTags" placeholder="${esc(tr("pb_cat_tags_ph"))}" style="flex:1; min-width:180px;">
        <button type="button" class="btn-action" id="btnPbSaveNewCat" style="background:var(--accent); color:#fff; border-color:var(--accent);">${esc(tr("btn_confirm_save"))}</button>
        <button type="button" class="btn-action" id="btnPbCancelEdit">${esc(tr("btn_cancel"))}</button>
      </div>`;
    $("btnPbCancelEdit")?.addEventListener("click", () => { panel.style.display = "none"; });
    $("btnPbSaveNewCat")?.addEventListener("click", async () => {
      const name = ($("txtPbNewCatName")?.value || "").trim();
      if (!name) return toast(tr("pb_cat_need_name"), "error");
      const id = name.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || `cat_${Date.now()}`;
      if ((builderDoc.categories || []).some((c) => c.id === id)) {
        return toast(tr("pb_cat_exists"), "error");
      }
      builderDoc.categories.push({ id, name, provides: parseTagList($("txtPbNewCatTags")?.value) });
      builderDoc.options[id] = builderDoc.options[id] || {};
      panel.style.display = "none";
      await persistBuilderDoc();
      renderBuilder();
    });
  }

  function openPbOptionEditor(catId, existingName) {
    const panel = $("pbEditorPanel");
    if (!panel) return;
    const cur = existingName ? builderDoc.options?.[catId]?.[existingName] : null;
    panel.style.display = "flex";
    panel.innerHTML = `
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
        <input type="text" id="txtPbOptName" placeholder="${esc(tr("pb_opt_name_ph"))}" value="${esc(existingName || "")}">
        <input type="text" id="txtPbOptGroup" placeholder="${esc(tr("pb_opt_group_ph"))}" value="${esc(cur?.group || "")}">
      </div>
      <textarea id="txtPbOptPrompt" rows="2" placeholder="${esc(tr("pb_opt_prompt_ph"))}">${esc(cur?.prompt || "")}</textarea>
      <div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:6px;">
        <input type="text" id="txtPbOptProvides" placeholder="${esc(tr("pb_opt_provides_ph"))}" value="${esc((cur?.provides || []).join(", "))}">
        <input type="text" id="txtPbOptReqAll" placeholder="${esc(tr("pb_opt_req_all_ph"))}" value="${esc((cur?.requires_all || []).join(", "))}">
        <input type="text" id="txtPbOptReqAny" placeholder="${esc(tr("pb_opt_req_any_ph"))}" value="${esc((cur?.requires_any || []).join(", "))}">
        <input type="text" id="txtPbOptExcl" placeholder="${esc(tr("pb_opt_excl_ph"))}" value="${esc((cur?.excludes || []).join(", "))}">
      </div>
      <div style="display:flex; gap:8px; justify-content:flex-end;">
        ${existingName ? `<button type="button" class="btn-action" id="btnPbDelOpt" style="margin-right:auto;">${esc(tr("pb_opt_del"))}</button>` : ""}
        <button type="button" class="btn-action" id="btnPbCancelOpt">${esc(tr("btn_cancel"))}</button>
        <button type="button" class="btn-action" id="btnPbSaveOpt" style="background:var(--accent); color:#fff; border-color:var(--accent);">${esc(tr("btn_confirm_save"))}</button>
      </div>`;
    $("btnPbCancelOpt")?.addEventListener("click", () => { panel.style.display = "none"; });
    $("btnPbDelOpt")?.addEventListener("click", async () => {
      delete builderDoc.options[catId][existingName];
      builderSelections[catId] = (builderSelections[catId] || []).filter((x) => x !== existingName);
      panel.style.display = "none";
      await persistBuilderDoc();
      renderBuilder();
    });
    $("btnPbSaveOpt")?.addEventListener("click", async () => {
      const name = ($("txtPbOptName")?.value || "").trim();
      const prompt = ($("txtPbOptPrompt")?.value || "").trim();
      if (!name || !prompt) return toast(tr("pb_opt_need_fields"), "error");
      builderDoc.options[catId] = builderDoc.options[catId] || {};
      if (existingName && existingName !== name) delete builderDoc.options[catId][existingName];
      builderDoc.options[catId][name] = {
        prompt,
        group: ($("txtPbOptGroup")?.value || "").trim(),
        provides: parseTagList($("txtPbOptProvides")?.value),
        requires_all: parseTagList($("txtPbOptReqAll")?.value),
        requires_any: parseTagList($("txtPbOptReqAny")?.value),
        excludes: parseTagList($("txtPbOptExcl")?.value),
      };
      panel.style.display = "none";
      await persistBuilderDoc();
      renderBuilder();
    });
  }

  async function openBuilderModal() {
    openModal("promptBuilderModal");
    if (!builderDoc) {
      try {
        const res = await fetch("/api/prompts/builder");
        const data = await res.json();
        if (data?.ok && data.doc) builderDoc = data.doc;
      } catch (e) {
        toast(tr("pb_load_err"), "error");
      }
    }
    renderBuilder();
  }

  async function runPromptExtract() {
    const btn = $("btnRunPromptExtract");
    const status = $("promptExtractStatus");
    const resBox = $("promptExtractResults");
    const actBox = $("promptExtractActions");
    const text = ($("txtPromptExtractSource")?.value || "").trim();
    const imgFile = $("filePromptExtractImg")?.files?.[0];
    if (!text && !imgFile) {
      return toast(tr("ext_need_input"), "error");
    }
    let image_base64 = "";
    if (imgFile) {
      image_base64 = await new Promise((resolve, reject) => {
        const r = new FileReader();
        r.onload = () => resolve(String(r.result || ""));
        r.onerror = () => reject(new Error(tr("ext_img_read_err")));
        r.readAsDataURL(imgFile);
      });
    }
    if (btn) btn.disabled = true;
    if (status) status.textContent = imgFile ? tr("ext_analyzing_img") : tr("ext_analyzing_txt");
    if (resBox) { resBox.style.display = "none"; resBox.replaceChildren(); }
    if (actBox) actBox.style.display = "none";

    try {
      const selectedModel = ($("selLLMModel")?.value || $("llmModelTriggerLabel")?.textContent || "").trim();
      const resp = await fetch("/api/prompts/extract", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, image_base64, selected_model: selectedModel }),
      });
      const data = await resp.json();
      if (!resp.ok || !data?.ok) {
        if (status) status.textContent = data?.error || tr("ext_failed");
        return;
      }
      extractedDrafts = (data.options || []).map((o) => ({ ...o, checked: true }));
      if (!extractedDrafts.length) {
        if (status) status.textContent = tr("ext_none_found");
        return;
      }
      if (status) status.textContent = tr("ext_found", { count: extractedDrafts.length, model: data.model || "LLM" });
      if (resBox) {
        for (const item of extractedDrafts) {
          const row = document.createElement("label");
          row.className = "pb-extract-row";
          const chk = document.createElement("input");
          chk.type = "checkbox";
          chk.checked = true;
          chk.addEventListener("change", () => { item.checked = chk.checked; });
          const catEl = document.createElement("strong");
          catEl.textContent = item.category_id || "subject";
          const nameEl = document.createElement("span");
          nameEl.textContent = item.name;
          const promptEl = document.createElement("span");
          promptEl.style.color = "var(--mute)";
          promptEl.textContent = item.prompt;
          row.append(chk, catEl, nameEl, promptEl);
          resBox.appendChild(row);
        }
        resBox.style.display = "flex";
      }
      if (actBox) actBox.style.display = "flex";
    } catch (e) {
      if (status) status.textContent = tr("ext_error");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function saveExtractedToBuilder() {
    const chosen = extractedDrafts.filter((x) => x.checked);
    if (!chosen.length) return toast(tr("ext_none_sel"), "error");
    if (!builderDoc) {
      const r = await fetch("/api/prompts/builder");
      const d = await r.json();
      if (d?.doc) builderDoc = d.doc;
    }
    if (!builderDoc) return;
    let added = 0;
    for (const item of chosen) {
      const cid = item.category_id || builderDoc.categories[0]?.id || "subject";
      builderDoc.options[cid] = builderDoc.options[cid] || {};
      builderDoc.options[cid][item.name] = {
        prompt: item.prompt,
        group: item.group || "",
        provides: item.provides || [],
        requires_all: item.requires_all || [],
        requires_any: item.requires_any || [],
        excludes: item.excludes || [],
      };
      added++;
    }
    await persistBuilderDoc();
    toast(tr("ext_saved", { count: added }), "success");
    if ($("promptExtractPanel")) $("promptExtractPanel").style.display = "none";
  }

  function initBuilderAndExtract() {
    $("btnOpenPromptBuilder")?.addEventListener("click", openBuilderModal);
    $("btnPromptBuilderClose")?.addEventListener("click", () => closeModal("promptBuilderModal"));
    $("txtPbSearch")?.addEventListener("input", renderBuilder);
    $("chkPbHideLocked")?.addEventListener("change", renderBuilder);
    $("btnPbAddCategory")?.addEventListener("click", openPbCategoryEditor);
    $("btnPbClearSel")?.addEventListener("click", () => { builderSelections = {}; renderBuilder(); });
    $("btnPbToggleMerge")?.addEventListener("click", () => {
      const p = $("pbMergePanel");
      if (p) p.style.display = p.style.display === "none" ? "flex" : "none";
    });
    $("btnPbCancelMerge")?.addEventListener("click", () => {
      const p = $("pbMergePanel");
      if (p) p.style.display = "none";
    });
    $("filePbMerge")?.addEventListener("change", async (e) => {
      const f = e.target.files?.[0];
      if (f && $("txtPbMergeContent")) $("txtPbMergeContent").value = await f.text();
    });
    $("btnPbRunMerge")?.addEventListener("click", async () => {
      const content = ($("txtPbMergeContent")?.value || "").trim();
      if (!content) return toast(tr("pb_merge_need_json"), "error");
      const res = await fetch("/api/prompts/builder/merge", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
      });
      const data = await res.json();
      if (!res.ok || !data?.ok) return toast(data?.error || tr("pb_merge_err"), "error");
      builderDoc = data.doc;
      if ($("pbMergePanel")) $("pbMergePanel").style.display = "none";
      renderBuilder();
      toast(tr("pb_merge_ok", { cats: data.added_categories, opts: data.added_options }), "success");
    });
    $("btnPbResetDefault")?.addEventListener("click", async () => {
      if (!confirm(tr("pb_reset_confirm"))) return;
      const res = await fetch("/api/prompts/builder/reset", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      const data = await res.json();
      if (data?.ok) {
        builderDoc = data.doc;
        builderSelections = {};
        renderBuilder();
        toast(tr("pb_reset_ok"), "success");
      }
    });
    $("btnPbExport")?.addEventListener("click", () => {
      if (!builderDoc) return;
      const blob = new Blob([JSON.stringify(builderDoc, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "ta_prompt_builder.json";
      a.click();
    });
    $("btnPbApplyPositive")?.addEventListener("click", () => {
      const text = ($("txtPbPreview")?.value || "").trim();
      if (!text) return toast(tr("pb_need_sel"), "error");
      applyPromptToHub({ positive: text, title: "Builder" });
      closeModal("promptBuilderModal");
    });
    $("btnPbAppendPositive")?.addEventListener("click", () => {
      const text = ($("txtPbPreview")?.value || "").trim();
      if (!text) return toast(tr("pb_need_sel"), "error");
      const posEl = $("txtPrompt");
      const cur = (posEl?.value || "").trim().replace(/[,\s]+$/, "");
      const combined = cur ? `${cur}, ${text}` : text;
      applyPromptToHub({ positive: combined, title: "Builder" });
      closeModal("promptBuilderModal");
    });

    $("btnTogglePromptExtract")?.addEventListener("click", () => {
      const p = $("promptExtractPanel");
      if (!p) return;
      const show = p.style.display === "none";
      p.style.display = show ? "flex" : "none";
      if (show && $("txtPromptExtractSource") && !$("txtPromptExtractSource").value.trim()) {
        $("txtPromptExtractSource").value = ($("txtPrompt")?.value || "").trim();
      }
    });
    $("btnRunPromptExtract")?.addEventListener("click", runPromptExtract);
    $("btnExtractCancel")?.addEventListener("click", () => {
      if ($("promptExtractPanel")) $("promptExtractPanel").style.display = "none";
    });
    $("btnExtractSaveToBuilder")?.addEventListener("click", saveExtractedToBuilder);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
