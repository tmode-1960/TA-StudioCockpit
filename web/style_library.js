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
  let stagedPreviewData = null;
  let stagedPreviewRemoved = false;
  let stagedPreviewExistingUrl = "";
  let mixedStyles = [];
  let isMixingStyles = false;
  const MAX_MIX_STYLES = 4;

  const I18N = {
    de: {
      btn_random: "🎨 Styles",
      btn_random_title: "Zufälligen Stil in Additional Prompt laden (Haupt-Prompt bleibt unverändert)",
      mode_title: "Stil-Kategorie für Zufalls-Stil",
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
      lbl_preview: "Vorschaubild (optional)",
      btn_preview_upload: "Vorschaubild hochladen",
      btn_preview_current: "Aktuelles Studio-Bild als Vorschau verwenden",
      btn_preview_remove: "Vorschaubild entfernen",
      preview_none: "Kein Bild hinterlegt",
      preview_set: "Vorschau ausgewählt",
      preview_removed_staged: "Wird beim Speichern entfernt",
      preview_no_current: "Kein aktuelles Bild im Studio-Viewer verfügbar.",
      preview_saved_toast: "Vorschaubild gespeichert.",
      preview_removed_toast: "Vorschaubild entfernt.",
      preview_err_toast: "Vorschaubild konnte nicht gespeichert werden.",
      preview_zoom_title: "Klicken zum Vergrößern",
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
      toast_import_previews: " ({count} Vorschaubilder wiederhergestellt)",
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
      btn_mix_add: "➕ Mix",
      btn_mix_added: "✓ Im Mix",
      btn_mix_title: "Style zum Style-Mixer hinzufügen/entfernen (bis zu 4 Styles kombinieren)",
      mixer_title: "🎨 Style Mixer ({count}/4)",
      mixer_combine: "🔗 Kombinieren",
      mixer_combine_title: "Ausgewählte Styles direkt (mit Gewichtung) zusammenfügen",
      mixer_ai: "✨ AI Mix",
      mixer_ai_title: "KI verschmilzt die ausgewählten Styles widerspruchsfrei zu einem Hybrid-Style",
      mixer_clear: "Leeren",
      mixer_need_two: "Bitte mindestens 2 Styles für den Mix auswählen.",
      mixer_max_reached: "Maximal 4 Styles gleichzeitig im Style Mixer möglich.",
      mixer_combined_toast: "{count} Styles kombiniert angewendet.",
      mixer_ai_loading: "⏳ Mixe…",
      mixer_ai_success: "✨ AI Mix ({model}) angewendet!",
      mixer_ai_fallback: "Kein LLM erreichbar – gewichtete Kombination angewendet.",
      mixer_ai_error: "Style Mix fehlgeschlagen.",
      mixer_llm_label: "🤖 LLM: {model}",
      mixer_llm_none: "🤖 LLM: Auto / Standard",
    },
    en: {
      btn_random: "🎨 Styles",
      btn_random_title: "Roll a random style into Additional Prompt (keeps Main Prompt untouched)",
      mode_title: "Style category for random roll",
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
      lbl_preview: "Preview image (optional)",
      btn_preview_upload: "Upload preview image",
      btn_preview_current: "Use current Studio image as preview",
      btn_preview_remove: "Remove preview image",
      preview_none: "No image attached",
      preview_set: "Preview selected",
      preview_removed_staged: "Will be removed on save",
      preview_no_current: "No current image available in the Studio viewer.",
      preview_saved_toast: "Preview image saved.",
      preview_removed_toast: "Preview image removed.",
      preview_err_toast: "Failed to save preview image.",
      preview_zoom_title: "Click to enlarge",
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
      toast_import_previews: " ({count} preview images restored)",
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
      btn_mix_add: "➕ Mix",
      btn_mix_added: "✓ Mixed",
      btn_mix_title: "Add/remove style in Style Mixer (combine up to 4 styles)",
      mixer_title: "🎨 Style Mixer ({count}/4)",
      mixer_combine: "🔗 Combine",
      mixer_combine_title: "Join selected styles directly (with weights)",
      mixer_ai: "✨ AI Mix",
      mixer_ai_title: "Let AI blend selected styles into one contradiction-free hybrid style",
      mixer_clear: "Clear",
      mixer_need_two: "Please select at least 2 styles to mix.",
      mixer_max_reached: "Maximum 4 styles allowed in Style Mixer.",
      mixer_combined_toast: "Applied {count} combined styles.",
      mixer_ai_loading: "⏳ Mixing…",
      mixer_ai_success: "✨ AI Mix ({model}) applied!",
      mixer_ai_fallback: "No LLM reachable – applied weighted combination.",
      mixer_ai_error: "Style Mix failed.",
      mixer_llm_label: "🤖 LLM: {model}",
      mixer_llm_none: "🤖 LLM: Auto / Default",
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
    const btn = $("btnRandomStyle");
    if (btn) btn.disabled = isRollingStyle;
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
    setTxt("lblSaveStylePreview", "lbl_preview");
    setTitle("btnSaveStylePreviewUpload", "btn_preview_upload");
    setTitle("btnSaveStylePreviewCurrent", "btn_preview_current");
    setTitle("btnSaveStylePreviewRemove", "btn_preview_remove");
    setTxt("btnStyleSaveCancel", "btn_cancel");
    setTxt("btnStyleSaveConfirm", "btn_confirm_save");

    setTxt("btnStyleMixCombine", "mixer_combine");
    setTitle("btnStyleMixCombine", "mixer_combine_title");
    if (!isMixingStyles) setTxt("btnStyleMixAi", "mixer_ai");
    setTitle("btnStyleMixAi", "mixer_ai_title");
    setTxt("btnStyleMixClear", "mixer_clear");
    renderStyleMixerBar();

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

  function mergeNegativePrompts(negatives) {
    const seen = new Set();
    const tokens = [];
    for (const neg of negatives) {
      for (const rawPart of String(neg || "").split(",")) {
        const tok = rawPart.trim();
        if (!tok) continue;
        const key = tok.toLowerCase();
        if (!seen.has(key)) {
          seen.add(key);
          tokens.push(tok);
        }
      }
    }
    return tokens.join(", ");
  }

  function renderStyleMixerBar() {
    const bar = $("styleMixerBar");
    const chipsEl = $("styleMixerChips");
    const titleEl = $("lblStyleMixerTitle");
    const combineBtn = $("btnStyleMixCombine");
    const aiBtn = $("btnStyleMixAi");
    const llmBadge = $("styleMixerLlmBadge");
    if (!bar || !chipsEl) return;

    if (!mixedStyles.length) {
      bar.style.display = "none";
      chipsEl.innerHTML = "";
      return;
    }

    bar.style.display = "flex";
    if (titleEl) titleEl.textContent = tr("mixer_title", { count: mixedStyles.length });
    if (llmBadge) {
      const modelLabel = ($("llmModelTriggerLabel")?.textContent || $("selLLMModel")?.value || "").trim();
      llmBadge.style.display = "inline-block";
      llmBadge.textContent = modelLabel ? tr("mixer_llm_label", { model: modelLabel }) : tr("mixer_llm_none");
      llmBadge.title = modelLabel || "";
    }
    if (combineBtn) combineBtn.disabled = mixedStyles.length < 2 || isMixingStyles;
    if (aiBtn) {
      aiBtn.disabled = mixedStyles.length < 2 || isMixingStyles;
      aiBtn.textContent = isMixingStyles ? tr("mixer_ai_loading") : tr("mixer_ai");
    }

    const WEIGHT_PRESETS = [0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0];
    const formatWeight = (w) => {
      const rounded = Math.round(w * 100) / 100;
      return String(rounded);
    };
    const parseWeight = (raw) => {
      const normalized = String(raw ?? "").trim().replace(",", ".");
      if (!normalized) return null;
      const val = Number(normalized);
      if (!Number.isFinite(val)) return null;
      return Math.round(Math.max(0.1, Math.min(2.0, val)) * 100) / 100;
    };

    chipsEl.innerHTML = "";
    for (const entry of mixedStyles) {
      const chip = document.createElement("div");
      chip.className = "style-mixer-chip";

      const nameSpan = document.createElement("span");
      nameSpan.textContent = entry.title || "Style";

      const weightWrap = document.createElement("div");
      weightWrap.className = "style-mixer-weight-wrap";

      const weightInput = document.createElement("input");
      weightInput.type = "text";
      weightInput.inputMode = "decimal";
      weightInput.className = "style-mixer-weight-input";
      weightInput.value = formatWeight(entry.weight || 1.0);
      weightInput.title = "0.1 – 2.0";

      const unitSpan = document.createElement("span");
      unitSpan.className = "style-mixer-weight-unit";
      unitSpan.textContent = "×";

      const toggleBtn = document.createElement("button");
      toggleBtn.type = "button";
      toggleBtn.className = "style-mixer-weight-toggle";
      toggleBtn.textContent = "▾";
      toggleBtn.setAttribute("aria-label", "Weight presets");

      const menu = document.createElement("div");
      menu.className = "style-mixer-weight-menu";
      menu.hidden = true;

      const syncMenuActive = () => {
        const cur = Number(entry.weight || 1.0);
        menu.querySelectorAll(".style-mixer-weight-option").forEach((btn) => {
          const w = Number(btn.dataset.weight);
          btn.classList.toggle("active", Math.abs(cur - w) < 0.005);
        });
      };

      for (const w of WEIGHT_PRESETS) {
        const optBtn = document.createElement("button");
        optBtn.type = "button";
        optBtn.className = "style-mixer-weight-option";
        optBtn.dataset.weight = String(w);
        optBtn.textContent = `${w}×`;
        optBtn.addEventListener("mousedown", (ev) => {
          ev.preventDefault();
          entry.weight = w;
          weightInput.value = formatWeight(w);
          syncMenuActive();
          menu.hidden = true;
        });
        menu.appendChild(optBtn);
      }
      syncMenuActive();

      weightInput.addEventListener("input", () => {
        const parsed = parseWeight(weightInput.value);
        if (parsed !== null) {
          entry.weight = parsed;
          syncMenuActive();
        }
      });

      const commitWeight = () => {
        const parsed = parseWeight(weightInput.value);
        if (parsed !== null) {
          entry.weight = parsed;
        }
        weightInput.value = formatWeight(entry.weight || 1.0);
        syncMenuActive();
      };

      weightInput.addEventListener("blur", () => {
        commitWeight();
        setTimeout(() => { menu.hidden = true; }, 120);
      });

      weightInput.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") {
          ev.preventDefault();
          commitWeight();
          menu.hidden = true;
          weightInput.blur();
        } else if (ev.key === "Escape") {
          menu.hidden = true;
        } else if (ev.key === "ArrowUp" || ev.key === "ArrowDown") {
          ev.preventDefault();
          const cur = Number(entry.weight || 1.0);
          const delta = ev.key === "ArrowUp" ? 0.1 : -0.1;
          const next = Math.round(Math.max(0.1, Math.min(2.0, cur + delta)) * 100) / 100;
          entry.weight = next;
          weightInput.value = formatWeight(next);
          syncMenuActive();
        }
      });

      toggleBtn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const willOpen = menu.hidden;
        chipsEl.querySelectorAll(".style-mixer-weight-menu").forEach((m) => {
          m.hidden = true;
        });
        if (willOpen) {
          syncMenuActive();
          menu.hidden = false;
        }
      });

      weightWrap.append(weightInput, unitSpan, toggleBtn, menu);

      const remBtn = document.createElement("button");
      remBtn.type = "button";
      remBtn.className = "style-mixer-chip-remove";
      remBtn.textContent = "✕";
      remBtn.addEventListener("click", () => {
        mixedStyles = mixedStyles.filter((s) => s.id !== entry.id);
        renderStyleMixerBar();
        renderStyleList();
      });

      chip.append(nameSpan, weightWrap, remBtn);
      chipsEl.appendChild(chip);
    }
  }

  function toggleMixStyle(item) {
    const idx = mixedStyles.findIndex((s) => s.id === item.id);
    if (idx >= 0) {
      mixedStyles.splice(idx, 1);
    } else {
      if (mixedStyles.length >= MAX_MIX_STYLES) {
        toast(tr("mixer_max_reached"), "info", 2600);
        return;
      }
      mixedStyles.push({
        id: item.id,
        title: item.title,
        additional: item.additional || "",
        negative: item.negative || "",
        weight: 1.0,
      });
    }
    renderStyleMixerBar();
    renderStyleList();
  }

  function clearMixedStyles() {
    mixedStyles = [];
    renderStyleMixerBar();
    renderStyleList();
  }

  function combineMixedStyles() {
    if (mixedStyles.length < 2) {
      toast(tr("mixer_need_two"), "info", 2400);
      return;
    }
    const parts = [];
    for (const s of mixedStyles) {
      const add = (s.additional || "").trim();
      if (!add) continue;
      const w = Math.round(Math.max(0.1, Math.min(2.0, Number(s.weight || 1.0))) * 100) / 100;
      if (Math.abs(w - 1.0) < 0.005) {
        parts.push(add);
      } else {
        parts.push(`(${add}:${w})`);
      }
    }
    const mergedNeg = mergeNegativePrompts(mixedStyles.map((s) => s.negative).filter(Boolean));
    applyStyleToHub({ additional: parts.join(", "), negative: mergedNeg });
    closeModal("styleDbModal");
    toast(tr("mixer_combined_toast", { count: mixedStyles.length }), "success", 2800);
  }

  async function aiMixSelectedStyles() {
    if (isMixingStyles) return;
    if (mixedStyles.length < 2) {
      toast(tr("mixer_need_two"), "info", 2400);
      return;
    }
    isMixingStyles = true;
    renderStyleMixerBar();
    try {
      const promptText = ($("txtPosPrompt")?.value || "").trim();
      const selectedModel = ($("selLLMModel")?.value || $("llmModelTriggerLabel")?.textContent || "").trim();
      const resp = await fetch("/api/styles/mix", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          styles: mixedStyles.map((s) => ({
            id: s.id,
            title: s.title,
            additional: s.additional,
            negative: s.negative,
            weight: s.weight,
          })),
          prompt: promptText,
          selected_model: selectedModel,
        }),
      });
      const data = await resp.json();
      if (!resp.ok || !data?.ok) {
        throw new Error(data?.error || tr("mixer_ai_error"));
      }
      applyStyleToHub({
        additional: data.additional || "",
        negative: data.negative || "",
      });
      closeModal("styleDbModal");
      if (data.fallback) {
        toast(tr("mixer_ai_fallback"), "info", 3500);
      } else {
        const msg = data.summary
          ? `${tr("mixer_ai_success", { model: data.model || "AI" })} ${data.summary}`
          : tr("mixer_ai_success", { model: data.model || "AI" });
        toast(msg, "success", 4200);
      }
    } catch (err) {
      toast(err.message || tr("mixer_ai_error"), "error");
    } finally {
      isMixingStyles = false;
      renderStyleMixerBar();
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
      const allOpt = document.createElement("option");
      allOpt.value = "all";
      allOpt.textContent = tr("mode_all");
      randSel.appendChild(allOpt);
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

    const prevScrollTop = listEl.scrollTop;
    listEl.innerHTML = "";
    if (!filtered.length) {
      const empty = document.createElement("div");
      empty.style.cssText = "padding: 28px; text-align: center; color: var(--mute); font-size: 13px;";
      empty.textContent = tr("empty_list");
      listEl.appendChild(empty);
      return;
    }

    const mixedIds = new Set(mixedStyles.map((s) => s.id));

    for (const item of filtered) {
      const isMixed = mixedIds.has(item.id);
      const card = document.createElement("div");
      card.className = isMixed ? "prompt-db-item is-mixed" : "prompt-db-item";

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
        mainCol.append(head, addEl);
        if (item.negative) {
          const negEl = document.createElement("div");
          negEl.className = "prompt-db-sub";
          negEl.textContent = `🚫 Negative: ${item.negative}`;
          mainCol.appendChild(negEl);
        }
        bodyRow.append(thumb, mainCol);
        card.appendChild(bodyRow);
      } else {
        card.append(head, addEl);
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

      const uploadBtn = makeIconBtn("upload", tr("btn_preview_upload"), "", () => {
        pickPreviewFile((dataUrl) => uploadStylePreview(item.id, dataUrl));
      });

      const currentBtn = makeIconBtn("image", tr("btn_preview_current"), "", async () => {
        const dataUrl = await grabCurrentStudioImageDataUrl();
        if (!dataUrl) {
          toast(tr("preview_no_current"), "info", 2800);
          return;
        }
        await uploadStylePreview(item.id, dataUrl);
      });

      pill.append(uploadBtn, currentBtn);

      if (item.has_preview) {
        const remPrevBtn = makeIconBtn("img-off", tr("btn_preview_remove"), "is-danger", () => {
          deleteStylePreview(item.id);
        });
        pill.appendChild(remPrevBtn);
      }

      if (item.source === "user") {
        const editBtn = makeIconBtn("edit", tr("btn_edit_title"), "", () => openEditStyleModal(item));

        const delBtn = makeIconBtn("trash", tr("btn_del_title"), "is-danger", async () => {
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

        pill.append(editBtn, delBtn);
      }

      actions.appendChild(pill);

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

      const mixBtn = document.createElement("button");
      mixBtn.type = "button";
      mixBtn.className = isMixed ? "btn-action prompt-tb-btn btn-mix-active" : "btn-action prompt-tb-btn";
      mixBtn.textContent = isMixed ? tr("btn_mix_added") : tr("btn_mix_add");
      mixBtn.title = tr("btn_mix_title");
      mixBtn.addEventListener("click", () => toggleMixStyle(item));

      const useBtn = document.createElement("button");
      useBtn.type = "button";
      useBtn.className = "btn-action prompt-tb-btn btn-accent";
      useBtn.textContent = tr("btn_use");
      useBtn.addEventListener("click", () => {
        applyStyleToHub(item);
        closeModal("styleDbModal");
        toast(tr("toast_applied", { title: item.title }), "success", 2400);
      });

      actions.append(favBtn, mixBtn, useBtn);

      card.appendChild(actions);
      listEl.appendChild(card);
    }
    listEl.scrollTop = prevScrollTop;
  }

  const SVG_ICONS = {
    upload: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>',
    image: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>',
    "img-off": '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="2" y1="2" x2="22" y2="22"/><path d="M10.41 10.41a2 2 0 1 1-2.83-2.83"/><line x1="13.5" y1="13.5" x2="6" y2="21"/><path d="M18 12l3 3"/><path d="M3.59 3.59A1.99 1.99 0 0 0 3 5v14a2 2 0 0 0 2 2h14c.55 0 1.05-.22 1.41-.59"/><path d="M21 15V5a2 2 0 0 0-2-2H9"/></svg>',
    edit: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>',
    trash: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>',
  };

  function makeIconBtn(iconName, title, extraClass, onClick) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = extraClass ? `style-icon-btn ${extraClass}` : "style-icon-btn";
    btn.title = title;
    btn.setAttribute("aria-label", title);
    btn.innerHTML = SVG_ICONS[iconName] || "";
    btn.addEventListener("click", (ev) => {
      ev.stopPropagation();
      onClick(ev);
    });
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

  async function grabCurrentStudioImageDataUrl() {
    const mp = $("mainPreview");
    if (!mp || !mp.src || mp.style.display === "none" || mp.src.includes("mockup")) {
      return null;
    }
    try {
      const resp = await fetch(mp.src);
      if (!resp.ok) return null;
      const blob = await resp.blob();
      if (!blob || !blob.size) return null;
      return await readFileAsDataUrl(blob);
    } catch (_) {
      return null;
    }
  }

  async function uploadStylePreview(styleId, imageDataUrl) {
    try {
      const res = await fetch("/api/styles/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: styleId, image_data: imageDataUrl }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error(data.error || tr("preview_err_toast"));
      const target = allStyles.find((s) => s.id === styleId);
      if (target) {
        target.has_preview = true;
        target.preview_url = data.preview_url;
      }
      renderStyleList();
      toast(tr("preview_saved_toast"), "success", 2200);
    } catch (err) {
      toast(err.message || tr("preview_err_toast"), "error");
    }
  }

  async function deleteStylePreview(styleId) {
    try {
      const res = await fetch("/api/styles/preview/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: styleId }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error(data.error || tr("preview_err_toast"));
      const target = allStyles.find((s) => s.id === styleId);
      if (target) {
        target.has_preview = false;
        target.preview_url = "";
      }
      renderStyleList();
      toast(tr("preview_removed_toast"), "info", 2200);
    } catch (err) {
      toast(err.message || tr("preview_err_toast"), "error");
    }
  }

  function refreshSaveModalPreviewUI() {
    const img = $("imgSaveStylePreview");
    const remBtn = $("btnSaveStylePreviewRemove");
    const st = $("txtSaveStylePreviewStatus");
    const displayUrl = stagedPreviewData || (!stagedPreviewRemoved ? stagedPreviewExistingUrl : "");
    if (img) {
      if (displayUrl) {
        img.src = displayUrl;
        img.style.display = "block";
      } else {
        img.src = "";
        img.style.display = "none";
      }
    }
    if (remBtn) {
      remBtn.style.display = displayUrl ? "inline-flex" : "none";
    }
    if (st) {
      if (stagedPreviewData) st.textContent = tr("preview_set");
      else if (stagedPreviewRemoved && stagedPreviewExistingUrl) st.textContent = tr("preview_removed_staged");
      else if (!displayUrl) st.textContent = tr("preview_none");
      else st.textContent = "";
    }
  }

  function openModal(id) { const el = $(id); if (el) el.style.display = "flex"; }
  function closeModal(id) {
    const el = $(id);
    if (el) el.style.display = "none";
    if (id === "styleSaveModal") {
      editingStyleId = null;
      stagedPreviewData = null;
      stagedPreviewRemoved = false;
      stagedPreviewExistingUrl = "";
    }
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
    stagedPreviewData = null;
    stagedPreviewRemoved = false;
    stagedPreviewExistingUrl = "";
    if (!allCategories.length) {
      try { await fetchStyleList(); } catch (_) {}
    }
    applyTranslations();
    refreshSaveModalPreviewUI();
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
    stagedPreviewData = null;
    stagedPreviewRemoved = false;
    stagedPreviewExistingUrl = item.has_preview ? (item.preview_url || "") : "";
    if (!allCategories.length) {
      try { await fetchStyleList(); } catch (_) {}
    }
    applyTranslations();
    refreshSaveModalPreviewUI();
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
      const savedId = data.entry?.id || editingStyleId;
      if (savedId && stagedPreviewData) {
        await fetch("/api/styles/preview", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: savedId, image_data: stagedPreviewData }),
        }).catch(() => {});
      } else if (savedId && stagedPreviewRemoved) {
        await fetch("/api/styles/preview/delete", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: savedId }),
        }).catch(() => {});
      }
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
      let msg = tr("toast_import_ok", { added: data.added, skipped: data.skipped });
      if (data.previews_restored > 0) {
        msg += tr("toast_import_previews", { count: data.previews_restored });
      }
      toast(msg, "success", 4200);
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
      if ($("chkAutoRandomStyle")?.checked) {
        const m = $("selRandomStyleCategory")?.value || "all";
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
    $("btnStyleMixCombine")?.addEventListener("click", combineMixedStyles);
    $("btnStyleMixAi")?.addEventListener("click", aiMixSelectedStyles);
    $("btnStyleMixClear")?.addEventListener("click", clearMixedStyles);
    $("selLLMModel")?.addEventListener("change", renderStyleMixerBar);
    document.addEventListener("click", (ev) => {
      if (!ev.target.closest?.(".style-mixer-weight-wrap")) {
        $("styleMixerChips")?.querySelectorAll(".style-mixer-weight-menu").forEach((m) => {
          m.hidden = true;
        });
      }
    });
    $("btnStyleSaveClose")?.addEventListener("click", () => closeModal("styleSaveModal"));
    $("btnStyleSaveCancel")?.addEventListener("click", () => closeModal("styleSaveModal"));
    $("btnStyleSaveConfirm")?.addEventListener("click", saveCurrentStyle);

    $("btnSaveStylePreviewUpload")?.addEventListener("click", () => {
      $("fileSaveStylePreview")?.click();
    });
    $("fileSaveStylePreview")?.addEventListener("change", async (e) => {
      const file = e.target.files?.[0];
      e.target.value = "";
      if (!file) return;
      try {
        stagedPreviewData = await readFileAsDataUrl(file);
        stagedPreviewRemoved = false;
        refreshSaveModalPreviewUI();
      } catch (_) {
        toast(tr("preview_err_toast"), "error");
      }
    });
    $("btnSaveStylePreviewCurrent")?.addEventListener("click", async () => {
      const dataUrl = await grabCurrentStudioImageDataUrl();
      if (!dataUrl) {
        toast(tr("preview_no_current"), "info", 2800);
        return;
      }
      stagedPreviewData = dataUrl;
      stagedPreviewRemoved = false;
      refreshSaveModalPreviewUI();
    });
    $("btnSaveStylePreviewRemove")?.addEventListener("click", () => {
      stagedPreviewData = null;
      stagedPreviewRemoved = true;
      refreshSaveModalPreviewUI();
    });
    $("imgSaveStylePreview")?.addEventListener("click", () => {
      const img = $("imgSaveStylePreview");
      if (img?.src) openPreviewLightbox(img.src, $("txtSaveStyleTitle")?.value || "");
    });
    $("btnStylePreviewLightboxClose")?.addEventListener("click", () => closeModal("stylePreviewLightbox"));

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

    for (const modalId of ["styleDbModal", "styleSaveModal", "styleAiPickModal", "stylePreviewLightbox"]) {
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
          applyBtn.className = "btn-action btn-accent";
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
