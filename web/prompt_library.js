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
    setTxt("btnTogglePromptImport", "btn_import");
    setTitle("btnTogglePromptImport", "btn_import_title");
    setTxt("btnExportUserPrompts", "btn_export");
    setTitle("btnExportUserPrompts", "btn_export_title");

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

    for (const modalId of ["promptDbModal", "promptSaveModal"]) {
      $(modalId)?.addEventListener("click", (e) => {
        if (e.target && e.target.id === modalId) closeModal(modalId);
      });
    }

    // Apply initial language and react immediately when <html lang="..."> changes
    applyTranslations();
    const obs = new MutationObserver(() => applyTranslations());
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
