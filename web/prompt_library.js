/* thomo.ART StudioCockpit - Prompt Randomizer & Prompt Library UI */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);

  let allPrompts = [];
  let allCategories = [];
  let isGeneratingRandom = false;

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

  function applyPromptToHub(entry) {
    const txtPos = $("txtPrompt");
    const txtAdd = $("txtAdditionalPrompt");
    const txtNeg = $("txtNegPrompt");
    if (!txtPos) return;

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
    if (!res.ok) throw new Error("Prompt-Datenbank konnte nicht geladen werden.");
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
      filterSel.innerHTML =
        '<option value="all">Alle Kategorien</option>' +
        '<option value="favorites">⭐ Favoriten</option>' +
        '<option value="user">👤 Eigene</option>';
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
    const btn = $("btnRandomPrompt");
    const category = overrideCategory || ($("selPromptDbCategory") && $("promptDbModal")?.style.display !== "none" ? $("selPromptDbCategory").value : "");

    isGeneratingRandom = true;
    const origText = btn ? btn.textContent : "🎲 Zufall";
    if (btn) {
      btn.disabled = true;
      btn.textContent = mode === "llm" ? "⏳ KI..." : "🎲 ...";
    }

    try {
      let data;
      if (mode === "llm") {
        const res = await fetch("/api/prompts/random_llm", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ category: category === "all" ? "" : category }),
        });
        data = await res.json();
        if (data.fallback) {
          toast("Kein LLM erreichbar – Baustein-Zufallsgenerator genutzt.", "info", 3500);
        } else {
          toast(`KI-Zufallsprompt erstellt (${data.model || "LLM"})`, "success", 2800);
        }
      } else {
        const qs = new URLSearchParams({ mode });
        if (category) qs.set("category", category);
        const res = await fetch(`/api/prompts/random?${qs.toString()}`);
        data = await res.json();
        if (mode === "wildcard") {
          toast(`Baustein-Prompt: ${data.category || "Zufall"}`, "success", 2200);
        } else {
          toast(`Datenbank-Prompt: ${data.title || "Zufall"}`, "success", 2200);
        }
      }

      if (data && data.positive) {
        applyPromptToHub(data);
      }
    } catch (err) {
      toast(`Fehler beim Zufalls-Prompt: ${err.message}`, "error");
    } finally {
      isGeneratingRandom = false;
      if (btn) {
        btn.disabled = false;
        btn.textContent = origText;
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
      empty.textContent = "Keine Prompts für diesen Filter gefunden.";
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
      title.textContent = item.title || "Ohne Titel";

      const meta = document.createElement("div");
      meta.className = "prompt-db-item-meta";

      const catBadge = document.createElement("span");
      catBadge.className = "prompt-db-badge";
      catBadge.textContent = item.category || "Allgemein";
      meta.appendChild(catBadge);

      const srcBadge = document.createElement("span");
      srcBadge.className = `prompt-db-badge ${item.source === "user" ? "is-user" : ""}`;
      srcBadge.textContent = item.source === "user" ? "Eigene" : item.source === "builtin" ? "Basis" : item.source;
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
      favBtn.title = "Favorit umschalten";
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
          toast("Favorit konnte nicht gespeichert werden.", "error");
        }
      });

      const useBtn = document.createElement("button");
      useBtn.type = "button";
      useBtn.className = "btn-action prompt-tb-btn";
      useBtn.style.cssText = "background:var(--accent); color:#fff; border-color:var(--accent);";
      useBtn.textContent = "Übernehmen";
      useBtn.addEventListener("click", () => {
        applyPromptToHub(item);
        closeModal("promptDbModal");
        toast(`Prompt „${item.title}“ übernommen.`, "success", 2400);
      });

      actions.append(favBtn, useBtn);

      if (item.source === "user") {
        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn-action prompt-tb-btn";
        delBtn.style.color = "var(--danger, #f43f5e)";
        delBtn.textContent = "🗑️";
        delBtn.title = "Eigenen Prompt löschen";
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
              toast("Prompt gelöscht.", "info", 2200);
            }
          } catch (e) {
            toast("Löschen fehlgeschlagen.", "error");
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
      toast("Bitte zuerst einen Positive Prompt eingeben.", "error", 3000);
      return;
    }
    if (!allCategories.length) {
      try {
        await fetchPromptList();
      } catch (_) {}
    }
    const additional = ($("txtAdditionalPrompt")?.value || "").trim();
    const negative = ($("txtNegPrompt")?.value || "").trim();
    if ($("txtSavePromptTitle")) {
      $("txtSavePromptTitle").value = positive.slice(0, 48).replace(/[,.;:]+$/, "");
    }
    if ($("txtSavePromptTags")) $("txtSavePromptTags").value = "";
    if ($("savePromptPreviewInfo")) {
      const parts = [`Positive: ${positive.length} Zeichen`];
      parts.push(additional ? `Additional: ${additional.length} Zeichen` : "Additional: leer");
      parts.push(negative ? `Negative: ${negative.length} Zeichen` : "Negative: leer");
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
      toast("Positive Prompt darf nicht leer sein.", "error");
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
        throw new Error(data.error || "Speichern fehlgeschlagen.");
      }
      closeModal("promptSaveModal");
      toast(`Prompt „${data.entry.title}“ gespeichert!`, "success");
    } catch (err) {
      toast(err.message, "error");
    }
  }

  async function runImport() {
    const content = ($("txtPromptImportContent")?.value || "").trim();
    const category = $("selPromptImportCategory")?.value || "Cinematic & Street";
    if (!content) {
      toast("Bitte zuerst eine Datei wählen oder Prompts einfügen.", "error");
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
        throw new Error(data.error || "Import fehlgeschlagen.");
      }
      if ($("txtPromptImportContent")) $("txtPromptImportContent").value = "";
      if ($("filePromptImport")) $("filePromptImport").value = "";
      if ($("promptImportPanel")) $("promptImportPanel").style.display = "none";
      await fetchPromptList();
      renderPromptList();
      toast(`Import abgeschlossen: ${data.added} neu, ${data.skipped} übersprungen.`, "success", 4000);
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
      }
      modeSel.addEventListener("change", () => {
        localStorage.setItem("ta_random_prompt_mode", modeSel.value);
      });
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
          toast(`Zufalls-Prompt: ${data.title || "Geladen"}`, "success", 2500);
        }
      } catch (e) {
        toast("Zufallsauswahl fehlgeschlagen.", "error");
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
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
