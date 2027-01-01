/* =====================================================================
 * Gallery Module (Stufe 1 + 2 + 3A) for thomo.ART StudioCockpit
 * ===================================================================== */
(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  const GAL_I18N = {
    de: {
      sidebar_title: "📚 Bibliothek",
      btn_add_root: "+ Ordner",
      btn_add_root_title: "Weiteren Ordner einbinden",
      btn_remove_root_title: "Eingebundenen Ordner entfernen",
      btn_rescan_title: "Ordner neu scannen",
      sel_root_title: "Aktiver Root-Ordner",
      folder_filter_ph: "Ordner filtern...",
      scope_all: "Alle Medien",
      scope_fav: "Favoriten",
      scope_root: "(Stammordner)",
      scope_purgatory: "Purgatory",
      folders_header: "ORDNER",
      btn_new_folder: "+ Neu",
      btn_new_folder_title: "Neuen Unterordner anlegen",
      search_ph: "Prompt, Modell, Seed, Notiz oder Dateiname...",
      fmt_title: "Format",
      fmt_all: "Alle Formate",
      fmt_images: "🖼️ Nur Bilder",
      fmt_videos: "🎬 Nur Videos",
      fmt_audio: "🎵 Nur Musik",
      wf_title: "Workflow-Filter",
      wf_all: "Alle Workflows",
      wf_with: "✨ Mit Prompt/WF",
      wf_without: "📷 Ohne Prompt/WF",
      btn_filter_notes: "📝",
      btn_filter_notes_title: "Nur Medien mit persönlicher Notiz",
      sort_title: "Sortierung",
      sort_newest: "Neueste zuerst",
      sort_oldest: "Älteste zuerst",
      sort_name: "Name (A–Z)",
      mode_masonry: "Masonry",
      mode_masonry_title: "Masonry-Ansicht",
      mode_grid: "1:1 Raster",
      mode_grid_title: "1:1 Raster-Ansicht",
      mode_rows: "Explorer-Liste",
      mode_rows_title: "Explorer-Listenansicht",
      btn_select_mode: "☑ Auswahl (Strg+Klick)",
      btn_select_mode_title: "Mehrfachauswahl zum Verschieben / Kopieren / Löschen (oder Strg+Klick)",
      btn_duplicates: "👯 Duplikate",
      btn_duplicates_title: "Exakte Duplikate finden & bereinigen",
      batch_watermark: "💧 Wasserzeichen",
      dup_title: "👯 Duplikat-Finder",
      dup_select_all: "☑ Alle Duplikate (außer Älteste) wählen",
      dup_to_purgatory: "🕯️ Gewählte in Purgatory",
      dup_close: "Schließen",
      wm_title: "💧 Wasserzeichen-Studio",
      wm_preview_lbl: "Live-Vorschau (1. ausgewähltes Bild)",
      wm_mode_text: "📝 Text",
      wm_mode_logo: "🖼️ PNG-Logo",
      wm_text_lbl: "Text",
      wm_font_lbl: "Schriftart (Font)",
      font_caveat: "Caveat (Handschrift / Signatur)",
      font_roboto: "Roboto (Klar & Modern)",
      font_quicksand: "Quicksand (Bold & Rund)",
      font_young_serif: "Young Serif (Klassisch)",
      font_oswald: "Oswald (Kompakt / Bold)",
      font_impact: "Impact (Kräftig)",
      font_pixelify: "Pixelify (Retro Pixel)",
      wm_logo_lbl: "PNG / WebP Logo-Stempel",
      wm_pos_lbl: "Position",
      wm_color_lbl: "Farbe",
      wm_opacity_lbl: "Deckkraft",
      wm_scale_lbl: "Größe",
      wm_offset_x_lbl: "Versatz X",
      wm_offset_y_lbl: "Versatz Y",
      wm_offset_reset: "↺ 0",
      wm_keep_meta: "Prompt & Metadaten behalten (PNG/EXIF)",
      wm_cancel: "Abbrechen",
      wm_apply: "💧 Anwenden (Kopie)",
      btn_layout: "🎛️ Layout",
      btn_layout_title: "Layout- & Design-Regler ein-/ausblenden",
      batch_count: "{n} ausgewählt",
      batch_target_title: "Zielordner",
      batch_move: "📁 Verschieben",
      batch_copy: "📋 Kopieren",
      batch_rescue: "↩️ Wiederherstellen",
      batch_purgatory: "🕯️ Purgatory",
      batch_burn: "🔥 Endgültig löschen",
      batch_delete: "🗑️ Löschen",
      btn_shortcuts: "⌨️ Shortcuts",
      btn_shortcuts_title: "Aktive Tastenkürzel anzeigen",
      shortcuts_title: "Galerie-Tastenkürzel",
      shortcuts_close: "Schließen",
      shortcuts_grid: "Galerie-Raster",
      shortcuts_lb: "Lightbox (Einzelansicht)",
      sc_ctrl_click: "Strg + Klick",
      sc_ctrl_click_desc: "Bild auswählen / abwählen",
      sc_grid_purg: "X / Entf",
      sc_grid_purg_desc: "Ausgewählte in Purgatory verschieben (bzw. wiederherstellen)",
      sc_grid_burn: "Shift + X / Shift + Entf",
      sc_grid_burn_desc: "Ausgewählte endgültig von der Festplatte löschen",
      sc_lb_nav: "← / →",
      sc_lb_nav_desc: "Vorheriges / nächstes Bild",
      sc_lb_esc: "Esc",
      sc_lb_esc_desc: "Lightbox schließen (oder Pure View beenden)",
      sc_lb_zoom_fit: "0",
      sc_lb_zoom_fit_desc: "Zoom zurücksetzen (Einpassen)",
      sc_lb_zoom_11: "1",
      sc_lb_zoom_11_desc: "Originalgröße (1:1)",
      sc_lb_zoom_step: "+ / - / Mausrad",
      sc_lb_zoom_step_desc: "Hinein- / herauszoomen",
      sc_lb_pure: "H",
      sc_lb_pure_desc: "Pure View (Bedienelemente ausblenden)",
      sc_lb_strip: "T",
      sc_lb_strip_desc: "Filmstreifen ein-/ausblenden",
      sc_lb_purg: "X / Entf",
      sc_lb_purg_desc: "Bild in Purgatory verschieben (bzw. retten)",
      sc_lb_burn: "Shift + X / Shift + Entf",
      sc_lb_burn_desc: "Bild endgültig von der Festplatte löschen",
      batch_clear: "✕ Aufheben",
      empty_media: "Keine Medien gefunden.",
      load_more: "Mehr laden…",
      loading_text: "Bilder werden geladen...",
      tuning_title: "🎛️ Layout & Geometrie",
      btn_reset_layout_title: "Layout zurücksetzen",
      tune_cols: "Spalten",
      tune_width: "Canvas-Breite",
      tune_gap: "Abstand",
      tune_radius: "Eckenradius",
      tune_hover_info: "Hover-Infos auf Kacheln",
      lb_prev_title: "Vorheriges Bild (←)",
      lb_next_title: "Nächstes Bild (→)",
      lb_close_title: "Schließen (Esc)",
      lb_apply: "⚡ Parameter ins Images-Modul laden",
      lb_fav: "☆ Favorit",
      lb_fav_active: "★ Favorit",
      lb_to_t2i: "📝 Prompt → T2I",
      lb_to_t2i_title: "Nur den Prompt für T2I ins Image-Modul übernehmen",
      lb_to_i2i: "🖼️ Als I2I-Bild",
      lb_to_i2i_title: "Bild als I2I-Referenz ins Image-Modul übernehmen",
      lb_folder: "📁 Ordner",
      lb_folder_title: "Im Explorer zeigen",
      lb_clean_png: "🧼 Clean PNG",
      lb_clean_png_title: "Metadatenfreies PNG herunterladen",
      lb_rescue: "↩️",
      lb_rescue_title: "Aus Purgatory retten",
      lb_purgatory: "🕯️ Purgatory",
      lb_purgatory_title: "In Purgatory verschieben (X)",
      lb_burn: "🔥 Endgültig löschen",
      lb_burn_title: "Endgültig löschen (Shift+X)",
      lb_delete_title: "Löschen",
      lb_zoom_fit_title: "Einpassen (0)",
      lb_filmstrip_btn: "🎞️ Filmstrip",
      lb_filmstrip_title: "Filmstrip ein/aus (T)",
      tune_lb_effect: "Öffnen-Effekt",
      tune_lb_effect_duration: "Effekt-Dauer",
      lb_effect_none: "Aus",
      lb_effect_fadein: "Fade-In",
      lb_effect_flip: "Flip (3D)",
      lb_effect_zoom: "Zoom-In",
      lb_effect_slide: "Slide-Up",
      lb_slideshow_btn: "▶ Slideshow",
      lb_slideshow_stop_btn: "⏹ Stopp",
      lb_slideshow_title: "Slideshow starten/stoppen (S)",
      lb_pure_btn: "👁️ Vollbild",
      lb_pure_title: "Vollbild / Pure View (H)",
      lb_pure_exit_btn: "✕ Vollbild schließen",
      lb_pure_exit_title: "Vollbild schließen (H / Esc)",
      lb_model_seed: "Modell / Seed",
      lb_tech_details: "Technik & LoRAs",
      lb_file_info: "Datei & Format",
      lb_positive_prompt: "Positiver Prompt",
      lb_additional_prompt: "Zusatz-Prompt",
      lb_negative_prompt: "Negativer Prompt",
      lb_note: "Persönliche Notiz",
      lb_note_ph: "Notiz hinzufügen (suchbar)...",
      lb_note_saved: "Gespeichert",
      card_apply_title: "Parameter ins Images-Modul laden",
      card_fav_title: "Favorit umschalten",
      card_select_title: "Auswählen",
      wf_badge_yes_title: "ComfyUI-Workflow eingebettet",
      wf_badge_no_title: "Kein ComfyUI-Workflow eingebettet",
      primary_root_prefix: "ComfyUI-Ausgabe",
      all_roots: "🌐 Alle Ordner",
      root_offline: "(offline)",
      prompt_new_folder: "Name des neuen Unterordners:",
      prompt_add_root: "Ordnerpfad einbinden (z. B. F:\\Outputs\\Musik-AI):",
      err_add_root: "Ordner konnte nicht eingebunden werden.",
      confirm_delete_title: "Endgültig löschen?",
      confirm_cancel: "Abbrechen",
      confirm_delete_ok: "🔥 Löschen",
      confirm_batch_delete: "{n} ausgewählte Datei(en) endgültig von der Festplatte löschen?",
      confirm_single_delete: '"{name}" endgültig von der Festplatte löschen?',
      confirm_batch_purgatory: "{n} ausgewählte Datei(en) ins Purgatory verschieben?",
      confirm_single_purgatory: '"{name}" ins Purgatory verschieben?',
    },
    en: {
      sidebar_title: "📚 Library",
      btn_add_root: "+ Folder",
      btn_add_root_title: "Mount another folder",
      btn_remove_root_title: "Remove mounted folder",
      btn_rescan_title: "Rescan folder",
      sel_root_title: "Active root folder",
      folder_filter_ph: "Filter folders...",
      scope_all: "All Media",
      scope_fav: "Favorites",
      scope_root: "(Root)",
      scope_purgatory: "Purgatory",
      folders_header: "FOLDERS",
      btn_new_folder: "+ New",
      btn_new_folder_title: "Create new subfolder",
      search_ph: "Search prompt, model, seed, note or filename...",
      fmt_title: "Format",
      fmt_all: "All Formats",
      fmt_images: "🖼️ Images only",
      fmt_videos: "🎬 Videos only",
      fmt_audio: "🎵 Music only",
      wf_title: "Workflow Filter",
      wf_all: "All Workflows",
      wf_with: "✨ With Prompt/WF",
      wf_without: "📷 No Prompt/WF",
      btn_filter_notes: "📝",
      btn_filter_notes_title: "Only items with personal note",
      sort_title: "Sort order",
      sort_newest: "Newest first",
      sort_oldest: "Oldest first",
      sort_name: "Name (A–Z)",
      mode_masonry: "Masonry",
      mode_masonry_title: "Masonry View",
      mode_grid: "1:1 Grid",
      mode_grid_title: "1:1 Grid View",
      mode_rows: "Explorer Rows",
      mode_rows_title: "Explorer Rows View",
      btn_select_mode: "☑ Select (Ctrl+Click)",
      btn_select_mode_title: "Multi-select to move / copy / delete (or Ctrl+Click)",
      btn_duplicates: "👯 Duplicates",
      btn_duplicates_title: "Find & clean up exact duplicates",
      batch_watermark: "💧 Watermark",
      dup_title: "👯 Duplicate Finder",
      dup_select_all: "☑ Select all duplicates (keep oldest)",
      dup_to_purgatory: "🕯️ Move selected to Purgatory",
      dup_close: "Close",
      wm_title: "💧 Watermark Studio",
      wm_preview_lbl: "Live Preview (1st selected image)",
      wm_mode_text: "📝 Text",
      wm_mode_logo: "🖼️ PNG Logo",
      wm_text_lbl: "Text",
      wm_font_lbl: "Font (Typeface)",
      font_caveat: "Caveat (Handwriting / Signature)",
      font_roboto: "Roboto (Clean & Modern)",
      font_quicksand: "Quicksand (Bold & Rounded)",
      font_young_serif: "Young Serif (Classic)",
      font_oswald: "Oswald (Compact / Bold)",
      font_impact: "Impact (Heavy)",
      font_pixelify: "Pixelify (Retro Pixel)",
      wm_logo_lbl: "PNG / WebP Logo Stamp",
      wm_pos_lbl: "Position",
      wm_color_lbl: "Color",
      wm_opacity_lbl: "Opacity",
      wm_scale_lbl: "Size",
      wm_offset_x_lbl: "Offset X",
      wm_offset_y_lbl: "Offset Y",
      wm_offset_reset: "↺ 0",
      wm_keep_meta: "Keep prompt & metadata (PNG/EXIF)",
      wm_cancel: "Cancel",
      wm_apply: "💧 Apply (Copy)",
      btn_layout: "🎛️ Layout",
      btn_layout_title: "Show/hide layout & design controls",
      batch_count: "{n} selected",
      batch_target_title: "Target folder",
      batch_move: "📁 Move",
      batch_copy: "📋 Copy",
      batch_rescue: "↩️ Rescue",
      batch_purgatory: "🕯️ Purgatory",
      batch_burn: "🔥 Delete Permanently",
      batch_delete: "🗑️ Delete",
      btn_shortcuts: "⌨️ Shortcuts",
      btn_shortcuts_title: "Show active keyboard shortcuts",
      shortcuts_title: "Gallery Keyboard Shortcuts",
      shortcuts_close: "Close",
      shortcuts_grid: "Gallery Grid",
      shortcuts_lb: "Lightbox (Single View)",
      sc_ctrl_click: "Ctrl + Click",
      sc_ctrl_click_desc: "Select / deselect item",
      sc_grid_purg: "X / Del",
      sc_grid_purg_desc: "Move selected to Purgatory (or rescue)",
      sc_grid_burn: "Shift + X / Shift + Del",
      sc_grid_burn_desc: "Permanently delete selected from disk",
      sc_lb_nav: "← / →",
      sc_lb_nav_desc: "Previous / next image",
      sc_lb_esc: "Esc",
      sc_lb_esc_desc: "Close Lightbox (or exit Pure View)",
      sc_lb_zoom_fit: "0",
      sc_lb_zoom_fit_desc: "Reset zoom (Fit)",
      sc_lb_zoom_11: "1",
      sc_lb_zoom_11_desc: "Original size (1:1)",
      sc_lb_zoom_step: "+ / - / Wheel",
      sc_lb_zoom_step_desc: "Zoom in / out",
      sc_lb_pure: "H",
      sc_lb_pure_desc: "Pure View (hide UI)",
      sc_lb_strip: "T",
      sc_lb_strip_desc: "Toggle filmstrip",
      sc_lb_purg: "X / Del",
      sc_lb_purg_desc: "Move image to Purgatory (or rescue)",
      sc_lb_burn: "Shift + X / Shift + Del",
      sc_lb_burn_desc: "Permanently delete image from disk",
      batch_clear: "✕ Clear",
      empty_media: "No media found.",
      load_more: "Load more…",
      loading_text: "Loading images...",
      tuning_title: "🎛️ Layout & Geometry",
      btn_reset_layout_title: "Reset layout",
      tune_cols: "Columns",
      tune_width: "Canvas Width",
      tune_gap: "Card Gap",
      tune_radius: "Corner Radius",
      tune_hover_info: "Hover info on cards",
      lb_prev_title: "Previous image (←)",
      lb_next_title: "Next image (→)",
      lb_close_title: "Close (Esc)",
      lb_apply: "⚡ Load parameters into Images",
      lb_fav: "☆ Favorite",
      lb_fav_active: "★ Favorite",
      lb_to_t2i: "📝 Prompt → T2I",
      lb_to_t2i_title: "Send prompt only to Images module for T2I",
      lb_to_i2i: "🖼️ Use as I2I",
      lb_to_i2i_title: "Send image as I2I reference to Images module",
      lb_folder: "📁 Folder",
      lb_folder_title: "Show in Explorer",
      lb_clean_png: "🧼 Clean PNG",
      lb_clean_png_title: "Download metadata-stripped PNG",
      lb_rescue: "↩️",
      lb_rescue_title: "Rescue from Purgatory",
      lb_purgatory: "🕯️ Purgatory",
      lb_purgatory_title: "Move to Purgatory (X)",
      lb_burn: "🔥 Delete Permanently",
      lb_burn_title: "Delete permanently (Shift+X)",
      lb_delete_title: "Delete",
      lb_zoom_fit_title: "Fit to view (0)",
      lb_filmstrip_btn: "🎞️ Filmstrip",
      lb_filmstrip_title: "Toggle Filmstrip (T)",
      tune_lb_effect: "Open Effect",
      tune_lb_effect_duration: "Effect Duration",
      lb_effect_none: "Off",
      lb_effect_fadein: "Fade-In",
      lb_effect_flip: "Flip (3D)",
      lb_effect_zoom: "Zoom-In",
      lb_effect_slide: "Slide-Up",
      lb_slideshow_btn: "▶ Slideshow",
      lb_slideshow_stop_btn: "⏹ Stop",
      lb_slideshow_title: "Start/Stop Slideshow (S)",
      lb_pure_btn: "👁️ Full View",
      lb_pure_title: "Full View / Pure View (H)",
      lb_pure_exit_btn: "✕ Exit Full View",
      lb_pure_exit_title: "Exit Full View (H / Esc)",
      lb_model_seed: "Model / Seed",
      lb_tech_details: "Tech & LoRAs",
      lb_file_info: "File & Format",
      lb_positive_prompt: "Positive Prompt",
      lb_additional_prompt: "Additional Prompt",
      lb_negative_prompt: "Negative Prompt",
      lb_note: "Personal Note",
      lb_note_ph: "Add note (searchable)...",
      lb_note_saved: "Saved",
      card_apply_title: "Load parameters into Images",
      card_fav_title: "Toggle favorite",
      card_select_title: "Select",
      wf_badge_yes_title: "ComfyUI workflow embedded",
      wf_badge_no_title: "No ComfyUI workflow embedded",
      primary_root_prefix: "ComfyUI Output",
      all_roots: "🌐 All Folders",
      root_offline: "(offline)",
      prompt_new_folder: "New subfolder name:",
      prompt_add_root: "Mount folder path (e.g. F:\\Outputs\\Music-AI):",
      err_add_root: "Could not mount folder.",
      confirm_delete_title: "Permanently delete?",
      confirm_cancel: "Cancel",
      confirm_delete_ok: "🔥 Delete",
      confirm_batch_delete: "Permanently delete {n} selected file(s) from disk?",
      confirm_single_delete: 'Permanently delete "{name}" from disk?',
      confirm_batch_purgatory: "Move {n} selected file(s) to Purgatory?",
      confirm_single_purgatory: 'Move "{name}" to Purgatory?',
    },
  };

  function getLang() {
    if (document.documentElement.lang === "en") return "en";
    if (document.documentElement.lang === "de") return "de";
    try {
      return localStorage.getItem("tAStudio.language") === "de" ? "de" : "en";
    } catch (_) {
      return "en";
    }
  }

  function gt(key, vars = null) {
    const lang = getLang();
    let s = (GAL_I18N[lang] && GAL_I18N[lang][key] !== undefined)
      ? GAL_I18N[lang][key]
      : (GAL_I18N.de[key] !== undefined ? GAL_I18N.de[key] : key);
    if (vars && typeof vars === "object") {
      for (const [k, v] of Object.entries(vars)) {
        s = s.replaceAll(`{${k}}`, String(v));
      }
    }
    return s;
  }

  function applyGalleryLanguage() {
    document.querySelectorAll("[data-gal-i18n]").forEach((el) => {
      const key = el.getAttribute("data-gal-i18n");
      if (key) el.textContent = gt(key);
    });
    document.querySelectorAll("[data-gal-i18n-ph]").forEach((el) => {
      const key = el.getAttribute("data-gal-i18n-ph");
      if (key) el.placeholder = gt(key);
    });
    document.querySelectorAll("[data-gal-i18n-title]").forEach((el) => {
      const key = el.getAttribute("data-gal-i18n-title");
      if (key) el.title = gt(key);
    });

    if ($("galLoadingText")) $("galLoadingText").textContent = gt("loading_text");
    updateLbPureButton();
    updateBatchBar();
    renderBatchTargetFolders();
    renderRootsSelect();

    document.querySelectorAll("#galGrid .gal-card-apply, #galGrid .gal-row-apply").forEach((btn) => {
      btn.title = gt("card_apply_title");
    });
    document.querySelectorAll("#galGrid .gal-card-fav, #galGrid .gal-row-fav").forEach((btn) => {
      btn.title = gt("card_fav_title");
    });
    document.querySelectorAll("#galGrid .gal-card-select-dot").forEach((btn) => {
      btn.title = gt("card_select_title");
    });

    if (state.lbIndex >= 0 && state.items[state.lbIndex]) {
      const item = state.items[state.lbIndex];
      updateLightboxFavBtn(item);
      renderLbFileInfo(item);
    }
  }

  function openShortcutsModal() {
    const modal = $("galShortcutsModal");
    const body = $("galShortcutsBody");
    const titleEl = $("galShortcutsTitle");
    const okBtn = $("btnGalShortcutsOk");
    if (!modal || !body) return;
    if (titleEl) titleEl.textContent = gt("shortcuts_title");
    if (okBtn) okBtn.textContent = gt("shortcuts_close");

    const sections = [
      {
        heading: gt("shortcuts_grid"),
        rows: [
          [gt("sc_ctrl_click"), gt("sc_ctrl_click_desc")],
          [gt("sc_grid_purg"), gt("sc_grid_purg_desc")],
          [gt("sc_grid_burn"), gt("sc_grid_burn_desc")],
        ],
      },
      {
        heading: gt("shortcuts_lb"),
        rows: [
          [gt("sc_lb_nav"), gt("sc_lb_nav_desc")],
          [gt("sc_lb_esc"), gt("sc_lb_esc_desc")],
          [gt("sc_lb_zoom_fit"), gt("sc_lb_zoom_fit_desc")],
          [gt("sc_lb_zoom_11"), gt("sc_lb_zoom_11_desc")],
          [gt("sc_lb_zoom_step"), gt("sc_lb_zoom_step_desc")],
          [gt("sc_lb_pure"), gt("sc_lb_pure_desc")],
          [gt("sc_lb_strip"), gt("sc_lb_strip_desc")],
          [gt("sc_lb_purg"), gt("sc_lb_purg_desc")],
          [gt("sc_lb_burn"), gt("sc_lb_burn_desc")],
        ],
      },
    ];

    body.innerHTML = "";
    sections.forEach((sec) => {
      const wrap = document.createElement("div");
      wrap.className = "gal-shortcuts-group";
      const h = document.createElement("div");
      h.className = "gal-shortcuts-heading";
      h.textContent = sec.heading;
      wrap.appendChild(h);

      sec.rows.forEach(([keyLabel, desc]) => {
        const row = document.createElement("div");
        row.className = "gal-shortcuts-row";
        const d = document.createElement("span");
        d.className = "gal-shortcuts-desc";
        d.textContent = desc;
        const k = document.createElement("kbd");
        k.className = "gal-kbd";
        k.textContent = keyLabel;
        row.appendChild(d);
        row.appendChild(k);
        wrap.appendChild(row);
      });
      body.appendChild(wrap);
    });

    modal.style.display = "flex";
  }

  function closeShortcutsModal() {
    const modal = $("galShortcutsModal");
    if (modal) modal.style.display = "none";
  }

  function galConfirm(message) {
    const modal = $("galConfirmModal");
    if (!modal) return Promise.resolve(window.confirm(message));
    const titleEl = $("galConfirmTitle");
    const msgEl = $("galConfirmMessage");
    const btnOk = $("btnGalConfirmOk");
    const btnCancel = $("btnGalConfirmCancel");
    const btnClose = $("btnGalConfirmClose");
    if (titleEl) titleEl.textContent = gt("confirm_delete_title");
    if (msgEl) msgEl.textContent = message;
    if (btnCancel) btnCancel.textContent = gt("confirm_cancel");
    if (btnOk) btnOk.textContent = gt("confirm_delete_ok");

    modal.style.display = "flex";
    if (btnCancel) btnCancel.focus();

    return new Promise((resolve) => {
      const cleanup = (result) => {
        modal.style.display = "none";
        btnOk?.removeEventListener("click", onOk);
        btnCancel?.removeEventListener("click", onCancel);
        btnClose?.removeEventListener("click", onCancel);
        modal.removeEventListener("click", onBackdrop);
        document.removeEventListener("keydown", onKey, true);
        resolve(result);
      };
      const onOk = () => cleanup(true);
      const onCancel = () => cleanup(false);
      const onBackdrop = (e) => {
        if (e.target === modal) cleanup(false);
      };
      const onKey = (e) => {
        if (e.key === "Escape") {
          e.preventDefault();
          e.stopPropagation();
          cleanup(false);
        } else if (e.key === "Enter") {
          e.preventDefault();
          e.stopPropagation();
          cleanup(document.activeElement === btnOk);
        }
      };
      btnOk?.addEventListener("click", onOk);
      btnCancel?.addEventListener("click", onCancel);
      btnClose?.addEventListener("click", onCancel);
      modal.addEventListener("click", onBackdrop);
      document.addEventListener("keydown", onKey, true);
    });
  }

  const DEFAULT_LAYOUT = {
    mode: "masonry",
    cols: 5,
    width: 100,
    gap: 12,
    radius: 10,
    hoverInfo: true,
    lbEffect: "fadein",
    lbEffectDuration: 300,
    tuningOpen: true,
  };

  const FILTER_PREFS_KEY = "tAStudio.galleryFilters";

  function saveGalleryRootPref(rootId) {
    try {
      localStorage.setItem("tAStudio.galleryRoot", rootId || "primary");
    } catch (_) {}
  }

  function loadGalleryRootPref() {
    try {
      return localStorage.getItem("tAStudio.galleryRoot") || "primary";
    } catch (_) {
      return "primary";
    }
  }

  function saveGalleryFilterPrefs() {
    try {
      localStorage.setItem(FILTER_PREFS_KEY, JSON.stringify({
        fmt: state.fmt,
        hasWf: state.hasWf,
        sort: state.sort,
        hasNote: state.hasNote,
        folder: state.folder,
        favOnly: state.favOnly,
        purgatoryOnly: state.purgatoryOnly,
      }));
    } catch (_) {}
  }

  function loadFilterSettings() {
    let saved = null;
    try {
      const raw = localStorage.getItem(FILTER_PREFS_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object") saved = parsed;
      }
    } catch (_) {}

    if (saved) {
      const fmtSel = $("selGalFormat");
      if (typeof saved.fmt === "string" && saved.fmt) {
        if (fmtSel) {
          const hasOpt = Array.from(fmtSel.options).some((o) => o.value === saved.fmt);
          state.fmt = hasOpt ? saved.fmt : "all";
        } else {
          state.fmt = saved.fmt;
        }
      } else {
        state.fmt = "all";
      }
      state.hasWf = (saved.hasWf === "all" || saved.hasWf === "with_wf" || saved.hasWf === "no_wf") ? saved.hasWf : "all";
      state.sort = (saved.sort === "newest" || saved.sort === "oldest" || saved.sort === "name") ? saved.sort : "newest";
      state.hasNote = Boolean(saved.hasNote);
      state.purgatoryOnly = Boolean(saved.purgatoryOnly);
      state.favOnly = !state.purgatoryOnly && Boolean(saved.favOnly);
      state.folder = (!state.purgatoryOnly && !state.favOnly && typeof saved.folder === "string") ? saved.folder : "";
      if (state.root === "all" && state.folder && state.folder !== "__root__") {
        state.folder = "";
      }
    }

    state.search = "";
    if ($("inpGalSearch")) $("inpGalSearch").value = "";

    const fmtEl = $("selGalFormat");
    if (fmtEl) {
      fmtEl.value = state.fmt;
      if (fmtEl.value !== state.fmt) {
        state.fmt = "all";
        fmtEl.value = "all";
      }
    }
    if ($("selGalWorkflow")) $("selGalWorkflow").value = state.hasWf;
    if ($("selGalSort")) $("selGalSort").value = state.sort;
    $("btnGalFilterNotes")?.classList.toggle("active", state.hasNote);
  }

  const state = {
    initialized: false,
    root: loadGalleryRootPref(),
    roots: [],
    folder: "",
    favOnly: false,
    purgatoryOnly: false,
    search: "",
    fmt: "all",
    hasWf: "all",
    hasNote: false,
    sort: "newest",
    mode: "masonry",
    layout: { ...DEFAULT_LAYOUT },
    selectMode: false,
    selectedPaths: new Set(),
    offset: 0,
    limit: 120,
    totalFiltered: 0,
    items: [],
    folders: [],
    lbIndex: -1,
    lbZoom: 1,
    lbPanX: 0,
    lbPanY: 0,
    lbPure: false,
    lbFilmstrip: false,
    lbPanning: false,
    lbPanStartX: 0,
    lbPanStartY: 0,
    searchTimer: null,
    fetchSeq: 0,
  };

  function setLoadingOverlay(show) {
    const overlay = $("galLoadingOverlay");
    if (!overlay) return;
    if (show) {
      const txt = $("galLoadingText");
      if (txt) {
        txt.textContent = gt("loading_text");
      }
      overlay.classList.remove("is-hidden");
    } else {
      overlay.classList.add("is-hidden");
    }
  }

  function waitForInitialImages(imgs, timeoutMs = 1500) {
    const pending = imgs.slice(0, 8).filter((img) => img && !img.complete);
    if (pending.length === 0) return Promise.resolve();
    return new Promise((resolve) => {
      let remaining = pending.length;
      let done = false;
      const finish = () => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        resolve();
      };
      const onSettle = () => {
        remaining -= 1;
        if (remaining <= 0) finish();
      };
      const timer = setTimeout(finish, timeoutMs);
      pending.forEach((img) => {
        img.addEventListener("load", onSettle, { once: true });
        img.addEventListener("error", onSettle, { once: true });
      });
    });
  }

  function formatBytes(bytes) {
    if (!bytes) return "0 B";
    const units = ["B", "KB", "MB", "GB"];
    let i = 0;
    let val = bytes;
    while (val >= 1024 && i < units.length - 1) {
      val /= 1024;
      i++;
    }
    return `${val.toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
  }

  function formatDate(ts) {
    if (!ts) return "—";
    try {
      return new Date(ts * 1000).toLocaleString(getLang() === "en" ? "en-US" : "de-DE", {
        dateStyle: "medium",
        timeStyle: "short",
      });
    } catch (_) {
      return "—";
    }
  }

  async function fetchItems(append = false, existingReqId = null) {
    const reqId = existingReqId || ++state.fetchSeq;
    if (!append) {
      setLoadingOverlay(true);
      state.loadingMore = false;
    }

    if (!append) state.offset = 0;
    const params = new URLSearchParams({
      root: state.root,
      folder: state.folder,
      q: state.search,
      fav: state.favOnly ? "1" : "0",
      purgatory: state.purgatoryOnly ? "1" : "0",
      fmt: state.fmt,
      has_wf: state.hasWf,
      has_note: state.hasNote ? "1" : "0",
      sort: state.sort,
      offset: String(state.offset),
      limit: String(state.limit),
    });

    try {
      const resp = await fetch(`/api/gallery/items?${params.toString()}`);
      if (!resp.ok || reqId !== state.fetchSeq) return;
      const data = await resp.json();
      if (reqId !== state.fetchSeq) return;

      if (Array.isArray(data.roots)) {
        state.roots = data.roots;
        renderRootsSelect();
      }
      state.folders = data.folders || [];
      if (
        !append &&
        state.folder &&
        state.folder !== "__root__" &&
        state.root !== "all" &&
        !state.folders.some((f) => f.path === state.folder)
      ) {
        state.folder = "";
        saveGalleryFilterPrefs();
        return await fetchItems(false, reqId);
      }
      state.totalFiltered = data.total_filtered || 0;
      if (append) {
        state.items = state.items.concat(data.items || []);
      } else {
        state.items = data.items || [];
        state.selectedPaths.clear();
        updateBatchBar();
      }

      if ($("galCountAll")) $("galCountAll").textContent = String(data.total_all || 0);
      if ($("galCountFav")) $("galCountFav").textContent = String(data.favorites_count || 0);
      if ($("galCountRoot")) $("galCountRoot").textContent = String(data.root_count || 0);
      if ($("galCountPurgatory")) $("galCountPurgatory").textContent = String(data.purgatory_count || 0);
      if ($("galStatsBadge")) {
        $("galStatsBadge").textContent = `${state.items.length} / ${state.totalFiltered}`;
      }

      renderFolderTree();
      renderBatchTargetFolders();
      const renderedImgs = renderGrid(append, data.items || []);

      const loadMoreWrap = $("galLoadMoreWrap");
      if (loadMoreWrap) {
        loadMoreWrap.hidden = state.items.length >= state.totalFiltered;
      }

      if (!append) {
        await waitForInitialImages(renderedImgs);
      }
    } catch (err) {
      console.error("[Gallery] fetchItems error:", err);
    } finally {
      if (reqId === state.fetchSeq && !append) {
        setLoadingOverlay(false);
      }
    }
  }

  async function loadMoreItems() {
    if (state.loadingMore) return;
    if (state.items.length >= state.totalFiltered) return;
    state.loadingMore = true;
    const btn = $("btnGalLoadMore");
    if (btn) btn.disabled = true;
    state.offset = state.items.length;
    try {
      await fetchItems(true);
    } finally {
      state.loadingMore = false;
      if (btn) btn.disabled = false;
    }
  }

  function itemSelectionKey(item) {
    if (!item) return "";
    return state.root === "all" ? `${item.root || "primary"}::${item.path}` : item.path;
  }

  function decodeSelectionKey(key) {
    const s = String(key || "");
    if (state.root === "all") {
      const idx = s.indexOf("::");
      if (idx > 0) {
        return { root: s.slice(0, idx), path: s.slice(idx + 2) };
      }
    }
    return { root: state.root, path: s };
  }

  function groupKeysByRoot(keys) {
    const map = new Map();
    (keys || []).forEach((k) => {
      const { root, path } = decodeSelectionKey(k);
      if (!path) return;
      if (!map.has(root)) map.set(root, []);
      map.get(root).push(path);
    });
    return map;
  }

  function renderRootsSelect() {
    const sel = $("selGalRoot");
    const rmBtn = $("btnGalRemoveRoot");
    if (!sel) return;
    sel.innerHTML = "";
    const hasMulti = state.roots.length > 1;
    if (hasMulti) {
      const allOpt = document.createElement("option");
      allOpt.value = "all";
      allOpt.textContent = gt("all_roots");
      sel.appendChild(allOpt);
    }
    const sortedRoots = [...state.roots].sort((a, b) => {
      if (!!a.primary !== !!b.primary) return a.primary ? -1 : 1;
      return String(a.name || "").localeCompare(String(b.name || ""), undefined, {
        numeric: true,
        sensitivity: "base",
      });
    });
    sortedRoots.forEach((r) => {
      const opt = document.createElement("option");
      opt.value = r.id;
      const displayName = r.primary
        ? r.name.replace(/^(ComfyUI Output|ComfyUI-Ausgabe)\s*/, `${gt("primary_root_prefix")} `)
        : r.name;
      opt.textContent = r.primary ? `🏠 ${displayName}` : `📂 ${displayName}`;
      if (!r.exists) opt.textContent += ` ${gt("root_offline")}`;
      sel.appendChild(opt);
    });
    if ((state.root === "all" && hasMulti) || state.roots.some((r) => r.id === state.root)) {
      sel.value = state.root;
    } else if (state.roots.length > 0) {
      state.root = state.roots[0].id;
      sel.value = state.root;
      saveGalleryRootPref(state.root);
    }
    if (rmBtn) {
      rmBtn.hidden = state.root === "primary" || state.root === "all";
    }
    const isAll = state.root === "all";
    if ($("btnGalDuplicates")) $("btnGalDuplicates").hidden = isAll;
  }

  function renderBatchTargetFolders() {
    const sel = $("selGalBatchTarget");
    if (!sel) return;
    const prev = sel.value;
    sel.innerHTML = "";
    const rootOpt = document.createElement("option");
    rootOpt.value = "";
    rootOpt.textContent = gt("scope_root");
    sel.appendChild(rootOpt);
    state.folders.forEach((f) => {
      const opt = document.createElement("option");
      opt.value = f.path;
      opt.textContent = `📁 ${f.path}`;
      sel.appendChild(opt);
    });
    if (prev && Array.from(sel.options).some((o) => o.value === prev)) {
      sel.value = prev;
    }
  }

  function renderFolderTree() {
    const tree = $("galFolderTree");
    if (!tree) return;
    const filterTxt = ($("inpGalFolderFilter")?.value || "").trim().toLowerCase();
    const isAll = state.root === "all";
    const divider = $("btnGalNewFolder")?.closest(".gallery-tree-divider");
    if (divider) divider.style.display = isAll ? "none" : "flex";
    tree.style.display = isAll ? "none" : "";
    if ($("inpGalFolderFilter")) $("inpGalFolderFilter").style.display = isAll ? "none" : "";

    $("btnGalScopeAll")?.classList.toggle("active", !state.favOnly && !state.purgatoryOnly && state.folder === "");
    $("btnGalScopeFav")?.classList.toggle("active", state.favOnly && !state.purgatoryOnly);
    $("btnGalScopeRoot")?.classList.toggle("active", !state.favOnly && !state.purgatoryOnly && state.folder === "__root__");
    $("btnGalScopePurgatory")?.classList.toggle("active", state.purgatoryOnly);

    tree.innerHTML = "";
    if (isAll) return;
    state.folders.forEach((f) => {
      if (filterTxt && !f.path.toLowerCase().includes(filterTxt)) return;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "gallery-tree-item";
      if (!state.favOnly && state.folder === f.path) btn.classList.add("active");
      btn.style.paddingLeft = `${8 + f.depth * 14}px`;
      btn.title = f.path;

      const nameSpan = document.createElement("span");
      nameSpan.className = "gal-tree-name";
      nameSpan.textContent = `📁 ${f.name}`;

      const countSpan = document.createElement("span");
      countSpan.className = "gal-tree-count";
      countSpan.textContent = String(f.count);

      btn.appendChild(nameSpan);
      btn.appendChild(countSpan);
      btn.addEventListener("click", () => {
        state.favOnly = false;
        state.purgatoryOnly = false;
        state.folder = f.path;
        saveGalleryFilterPrefs();
        fetchItems(false);
      });
      tree.appendChild(btn);
    });
  }

  function updateBatchBar() {
    const bar = $("galBatchBar");
    const cnt = $("galBatchCount");
    const n = state.selectedPaths.size;
    if (bar) bar.hidden = n === 0;
    const isAll = state.root === "all";
    if ($("selGalBatchTarget")) $("selGalBatchTarget").hidden = isAll;
    if ($("btnGalBatchMove")) $("btnGalBatchMove").hidden = isAll;
    if ($("btnGalBatchCopy")) $("btnGalBatchCopy").hidden = isAll;
    if (cnt) {
      cnt.textContent = gt("batch_count", { n });
    }
    if ($("btnGalBatchRescue")) $("btnGalBatchRescue").hidden = !state.purgatoryOnly;
    if ($("btnGalBatchDelete")) $("btnGalBatchDelete").hidden = state.purgatoryOnly;
  }

  function toggleCardSelection(item, cardEl) {
    const key = itemSelectionKey(item);
    if (state.selectedPaths.has(key)) {
      state.selectedPaths.delete(key);
      cardEl.classList.remove("is-selected");
    } else {
      state.selectedPaths.add(key);
      cardEl.classList.add("is-selected");
    }
    updateBatchBar();
  }

  function createCardElement(item, index) {
    const card = document.createElement("div");
    card.className = "gal-card";
    if (state.selectedPaths.has(itemSelectionKey(item))) card.classList.add("is-selected");
    card.dataset.index = String(index);

    const isVideo = item.media_type === "video";
    const isAudio = item.media_type === "audio";

    const media = document.createElement("div");
    media.className = "gal-card-media" + (isAudio ? " is-audio" : "");

    const img = document.createElement("img");
    img.src = item.thumb_url;
    img.alt = item.name;
    img.loading = "lazy";
    img.decoding = "async";
    if (isVideo) {
      img.onerror = () => {
        const vid = document.createElement("video");
        vid.src = item.url;
        vid.preload = "metadata";
        vid.muted = true;
        vid.playsInline = true;
        img.replaceWith(vid);
      };
    } else if (isAudio) {
      img.onerror = () => {
        const art = document.createElement("div");
        art.className = "gal-audio-card-art";
        art.innerHTML = `<span class="gal-audio-icon">🎵</span><span class="gal-audio-ext">${escapeHtml((item.ext || "").toUpperCase())}</span>`;
        img.replaceWith(art);
      };
    }
    media.appendChild(img);

    const topBar = document.createElement("div");
    topBar.className = "gal-card-top-bar";

    if (isVideo) {
      const vBadge = document.createElement("span");
      vBadge.className = "gal-video-badge";
      vBadge.textContent = `🎬 ${(item.ext || "").toUpperCase()}`;
      media.appendChild(vBadge);
    } else if (isAudio) {
      const aBadge = document.createElement("span");
      aBadge.className = "gal-video-badge gal-audio-badge";
      aBadge.textContent = `🎵 ${(item.ext || "").toUpperCase()}`;
      media.appendChild(aBadge);
    } else {
      const applyBtn = document.createElement("button");
      applyBtn.type = "button";
      applyBtn.className = "gal-card-apply";
      applyBtn.textContent = "⚡";
      applyBtn.title = gt("card_apply_title");
      applyBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        if (typeof window.loadGalleryImageIntoCockpit === "function") {
          window.loadGalleryImageIntoCockpit(item.path, item.root);
        }
      });
      topBar.appendChild(applyBtn);
    }

    const wfBadge = document.createElement("span");
    wfBadge.className = "gal-card-wf-badge " + (item.has_workflow ? "has-wf" : "no-wf");
    wfBadge.textContent = item.has_workflow ? "WF ✓" : "WF ✕";
    wfBadge.title = gt(item.has_workflow ? "wf_badge_yes_title" : "wf_badge_no_title");
    topBar.appendChild(wfBadge);

    const favBtn = document.createElement("button");
    favBtn.type = "button";
    favBtn.className = "gal-card-fav" + (item.favorite ? " is-fav" : "");
    favBtn.textContent = item.favorite ? "★" : "☆";
    favBtn.title = gt("card_fav_title");
    favBtn.addEventListener("click", async (e) => {
      e.stopPropagation();
      await toggleFavorite(item, favBtn);
    });
    topBar.appendChild(favBtn);
    media.appendChild(topBar);

    const selDot = document.createElement("button");
    selDot.type = "button";
    selDot.className = "gal-card-select-dot";
    selDot.textContent = "✓";
    selDot.title = gt("card_select_title");
    selDot.addEventListener("click", (e) => {
      e.stopPropagation();
      toggleCardSelection(item, card);
    });
    media.appendChild(selDot);

    if (item.note) {
      const noteBadge = document.createElement("span");
      noteBadge.className = "gal-card-note-badge";
      noteBadge.textContent = "📝";
      noteBadge.title = item.note;
      media.appendChild(noteBadge);
    }

    const overlay = document.createElement("div");
    overlay.className = "gal-card-overlay";
    const nameEl = document.createElement("div");
    nameEl.className = "gal-card-name";
    nameEl.textContent = item.name;
    overlay.appendChild(nameEl);
    if (item.model) {
      const modelEl = document.createElement("div");
      modelEl.className = "gal-card-model";
      modelEl.textContent = item.model;
      overlay.appendChild(modelEl);
    }
    media.appendChild(overlay);
    card.appendChild(media);

    // Explorer Rows details & actions
    const rowInfo = document.createElement("div");
    rowInfo.className = "gal-row-info";
    const rowTop = document.createElement("div");
    rowTop.className = "gal-row-top";
    const rowName = document.createElement("span");
    rowName.className = "gal-row-name";
    rowName.textContent = isVideo ? `🎬 ${item.name}` : (isAudio ? `🎵 ${item.name}` : item.name);
    const rowWfBadge = document.createElement("span");
    rowWfBadge.className = "gal-row-wf-badge " + (item.has_workflow ? "has-wf" : "no-wf");
    rowWfBadge.textContent = item.has_workflow ? "WF ✓" : "WF ✕";
    rowWfBadge.title = gt(item.has_workflow ? "wf_badge_yes_title" : "wf_badge_no_title");
    const rowMeta = document.createElement("span");
    rowMeta.className = "gal-row-meta";
    const dims = item.width ? `${item.width}×${item.height} · ` : "";
    rowMeta.textContent = `${dims}${formatBytes(item.size)} · ${item.model || item.ext.toUpperCase()}`;
    rowTop.appendChild(rowName);
    rowTop.appendChild(rowWfBadge);
    rowTop.appendChild(rowMeta);
    const rowPrompt = document.createElement("div");
    rowPrompt.className = "gal-row-prompt";
    rowPrompt.textContent = item.prompt || (item.folder ? `📁 ${item.folder}` : "—");
    rowInfo.appendChild(rowTop);
    rowInfo.appendChild(rowPrompt);
    card.appendChild(rowInfo);

    const rowActions = document.createElement("div");
    rowActions.className = "gal-row-actions";
    if (!isVideo && !isAudio && item.root === "primary") {
      const rowApplyBtn = document.createElement("button");
      rowApplyBtn.type = "button";
      rowApplyBtn.className = "btn-action gal-row-apply";
      rowApplyBtn.style.cssText = "padding:4px 8px; font-size:11px;";
      rowApplyBtn.textContent = "⚡";
      rowApplyBtn.title = gt("card_apply_title");
      rowApplyBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        if (typeof window.loadGalleryImageIntoCockpit === "function") {
          window.loadGalleryImageIntoCockpit(item.path, item.root);
        }
      });
      rowActions.appendChild(rowApplyBtn);
    }
    const rowFavBtn = document.createElement("button");
    rowFavBtn.type = "button";
    rowFavBtn.className = "btn-action gal-row-fav";
    rowFavBtn.style.cssText = "padding:4px 8px; font-size:12px;";
    rowFavBtn.textContent = item.favorite ? "★" : "☆";
    rowFavBtn.title = gt("card_fav_title");
    if (item.favorite) rowFavBtn.style.color = "#fbbf24";
    rowFavBtn.addEventListener("click", async (e) => {
      e.stopPropagation();
      await toggleFavorite(item, favBtn);
      rowFavBtn.textContent = item.favorite ? "★" : "☆";
      rowFavBtn.style.color = item.favorite ? "#fbbf24" : "";
    });
    rowActions.appendChild(rowFavBtn);
    card.appendChild(rowActions);

    card.addEventListener("click", (e) => {
      if (state.selectMode || e.ctrlKey || e.metaKey) {
        toggleCardSelection(item, card);
        return;
      }
      openLightbox(index);
    });
    return card;
  }

  let masonryColHeights = [];

  function renderGrid(append, newItems) {
    const grid = $("galGrid");
    const empty = $("galEmpty");
    if (!grid) return [];

    const isMasonry = state.mode === "masonry";

    if (!append) {
      grid.innerHTML = "";
      masonryColHeights = [];
    }

    if (state.items.length === 0) {
      if (empty) empty.hidden = false;
      return [];
    }
    if (empty) empty.hidden = true;

    const startIdx = append ? state.items.length - newItems.length : 0;
    const listToRender = append ? newItems : state.items;

    if (isMasonry) {
      const colsCount = Math.max(1, parseInt(state.layout.cols, 10) || 5);
      let colEls = Array.from(grid.children).filter((el) => el.classList.contains("gal-masonry-col"));
      if (!append || colEls.length !== colsCount) {
        grid.innerHTML = "";
        colEls = [];
        masonryColHeights = new Array(colsCount).fill(0);
        for (let c = 0; c < colsCount; c++) {
          const col = document.createElement("div");
          col.className = "gal-masonry-col";
          grid.appendChild(col);
          colEls.push(col);
        }
        const frags = colEls.map(() => document.createDocumentFragment());
        state.items.forEach((item, idx) => {
          let targetCol = 0;
          if (idx < colsCount) {
            targetCol = idx;
          } else {
            for (let c = 1; c < colsCount; c++) {
              if (masonryColHeights[c] < masonryColHeights[targetCol]) targetCol = c;
            }
          }
          const ratio = item.width && item.height ? item.height / item.width : 1;
          masonryColHeights[targetCol] += ratio;
          frags[targetCol].appendChild(createCardElement(item, idx));
        });
        colEls.forEach((col, c) => col.appendChild(frags[c]));
        return [];
      }

      const frags = colEls.map(() => document.createDocumentFragment());
      listToRender.forEach((item, i) => {
        const idx = startIdx + i;
        let targetCol = 0;
        if (idx < colsCount) {
          targetCol = idx;
        } else {
          for (let c = 1; c < colsCount; c++) {
            if (masonryColHeights[c] < masonryColHeights[targetCol]) targetCol = c;
          }
        }
        const ratio = item.width && item.height ? item.height / item.width : 1;
        masonryColHeights[targetCol] += ratio;
        frags[targetCol].appendChild(createCardElement(item, idx));
      });
      colEls.forEach((col, c) => col.appendChild(frags[c]));
      return [];
    }

    const frag = document.createDocumentFragment();
    const imgs = [];
    listToRender.forEach((item, i) => {
      const card = createCardElement(item, startIdx + i);
      const img = card.querySelector("img");
      if (img) imgs.push(img);
      frag.appendChild(card);
    });
    grid.appendChild(frag);
    return imgs;
  }

  async function toggleFavorite(item, btnEl = null) {
    try {
      const resp = await fetch("/api/gallery/favorite", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: item.root || state.root, path: item.path }),
      });
      if (!resp.ok) return;
      const data = await resp.json();
      item.favorite = !!data.favorite;
      if (btnEl) {
        btnEl.classList.toggle("is-fav", item.favorite);
        btnEl.textContent = item.favorite ? "★" : "☆";
      }
      if (state.lbIndex >= 0 && state.items[state.lbIndex]?.path === item.path) {
        updateLightboxFavBtn(item);
      }
      const cntEl = $("galCountFav");
      if (cntEl) {
        const cur = parseInt(cntEl.textContent || "0", 10) || 0;
        cntEl.textContent = String(Math.max(0, cur + (item.favorite ? 1 : -1)));
      }
    } catch (_) {}
  }

  function updateLightboxFavBtn(item) {
    const btn = $("btnGalLbFav");
    if (!btn) return;
    btn.textContent = item.favorite ? gt("lb_fav_active") : gt("lb_fav");
    btn.style.color = item.favorite ? "#fbbf24" : "";
  }

  function applyLbTransform() {
    const canvas = $("galLbCanvas");
    if (!canvas) return;
    canvas.style.transform = `translate(${state.lbPanX}px, ${state.lbPanY}px) scale(${state.lbZoom})`;
    canvas.classList.toggle("is-zoomed", state.lbZoom > 1.01);
    const fitBtn = $("btnGalLbZoomFit");
    if (fitBtn) fitBtn.textContent = `${Math.round(state.lbZoom * 100)}%`;
  }

  function resetLbZoom() {
    state.lbZoom = 1;
    state.lbPanX = 0;
    state.lbPanY = 0;
    state.lbPanning = false;
    applyLbTransform();
  }

  function zoomLbAt(nextScale, clientX = null, clientY = null) {
    const clamped = Math.max(1, Math.min(8, nextScale));
    if (clamped <= 1.01) {
      resetLbZoom();
      return;
    }
    const stage = $("galLightboxStage");
    if (stage && clientX !== null && clientY !== null) {
      const rect = stage.getBoundingClientRect();
      const cx = clientX - (rect.left + rect.width / 2);
      const cy = clientY - (rect.top + rect.height / 2);
      const ratio = clamped / state.lbZoom;
      state.lbPanX = cx - (cx - state.lbPanX) * ratio;
      state.lbPanY = cy - (cy - state.lbPanY) * ratio;
    }
    state.lbZoom = clamped;
    applyLbTransform();
  }

  function setLbZoom11() {
    const imgEl = $("galLbImg");
    if (!imgEl || imgEl.hidden || !imgEl.naturalWidth) return;
    const rect = imgEl.getBoundingClientRect();
    const baseW = rect.width / (state.lbZoom || 1);
    if (baseW <= 0) return;
    const targetScale = Math.max(1, Math.min(8, imgEl.naturalWidth / baseW));
    state.lbZoom = targetScale;
    state.lbPanX = 0;
    state.lbPanY = 0;
    applyLbTransform();
  }

  function updateLbPureButton() {
    const btn = $("btnGalLbPure");
    if (!btn) return;
    btn.classList.toggle("active", state.lbPure);
    btn.textContent = gt(state.lbPure ? "lb_pure_exit_btn" : "lb_pure_btn");
    btn.title = gt(state.lbPure ? "lb_pure_exit_title" : "lb_pure_title");
  }

  function toggleLbPure(forceVal = null) {
    const lb = $("galLightbox");
    if (!lb) return;
    state.lbPure = forceVal !== null ? !!forceVal : !state.lbPure;
    lb.classList.toggle("pure-view", state.lbPure);
    updateLbPureButton();
  }

  function renderLbFilmstrip() {
    const strip = $("galLbFilmstrip");
    if (!strip) return;
    strip.hidden = !state.lbFilmstrip;
    $("btnGalLbFilmstrip")?.classList.toggle("active", state.lbFilmstrip);
    if (!state.lbFilmstrip) return;
    strip.innerHTML = "";
    state.items.forEach((it, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "gal-lb-film-item" + (idx === state.lbIndex ? " active" : "");
      btn.title = it.name;
      const im = document.createElement("img");
      im.src = it.thumb_url;
      im.alt = it.name;
      im.loading = "lazy";
      btn.appendChild(im);
      btn.addEventListener("click", () => openLightbox(idx));
      strip.appendChild(btn);
    });
    const activeBtn = strip.querySelector(".gal-lb-film-item.active");
    if (activeBtn) {
      activeBtn.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
    }
  }

  async function saveLbNote() {
    const item = state.items[state.lbIndex];
    const inp = $("galLbNoteInput");
    const statusEl = $("galLbNoteStatus");
    if (!item || !inp) return;
    const val = inp.value.trim();
    if (val === (item.note || "")) return;
    try {
      const resp = await fetch("/api/gallery/note", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: item.root || state.root, path: item.path, note: val }),
      });
      if (resp.ok) {
        const data = await resp.json();
        item.note = data.note || "";
        if (statusEl) {
          statusEl.textContent = gt("lb_note_saved");
          setTimeout(() => {
            if ($("galLbNoteStatus")) $("galLbNoteStatus").textContent = "";
          }, 1500);
        }
        renderGrid(false, state.items);
      }
    } catch (_) {}
  }

  async function stageOrRescuePurgatory(paths, action = "stage") {
    if (!paths || paths.length === 0) return false;
    try {
      const grouped = groupKeysByRoot(paths);
      for (const [rootId, rPaths] of grouped.entries()) {
        const resp = await fetch("/api/gallery/purgatory", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ root: rootId, paths: rPaths, action }),
        });
        if (!resp.ok) return false;
      }
      return true;
    } catch (_) {
      return false;
    }
  }

  async function burnItems(paths) {
    if (!paths || paths.length === 0) return false;
    try {
      const grouped = groupKeysByRoot(paths);
      for (const [rootId, rPaths] of grouped.entries()) {
        const resp = await fetch("/api/gallery/delete_items", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ root: rootId, paths: rPaths }),
        });
        if (!resp.ok) return false;
      }
      return true;
    } catch (_) {
      return false;
    }
  }

  function formatAspectRatio(w, h) {
    if (!w || !h) return "";
    const gcd = (a, b) => (b ? gcd(b, a % b) : a);
    const g = gcd(w, h);
    const rw = w / g;
    const rh = h / g;
    if (rw <= 25 && rh <= 25) return `${rw}:${rh}`;
    const target = w / h;
    const common = [
      [1, 1], [4, 5], [5, 4], [3, 4], [4, 3], [2, 3], [3, 2],
      [9, 16], [16, 9], [9, 21], [21, 9], [5, 7], [7, 5],
    ];
    let best = null;
    let bestDiff = Infinity;
    for (const [cw, ch] of common) {
      const diff = Math.abs(target - cw / ch) / target;
      if (diff < bestDiff) {
        bestDiff = diff;
        best = `${cw}:${ch}`;
      }
    }
    if (best && bestDiff < 0.025) return `~${best}`;
    return w >= h ? `${(w / h).toFixed(2)}:1` : `1:${(h / w).toFixed(2)}`;
  }

  function renderLbFileInfo(item) {
    const wrap = $("galLbFileInfoWrap");
    const chipsEl = $("galLbFileInfoChips");
    if (!wrap || !chipsEl || !item) return;
    chipsEl.innerHTML = "";
    const pills = [];
    if (item.width && item.height) {
      pills.push(`${item.width} × ${item.height}`);
      const mp = ((item.width * item.height) / 1e6).toFixed(2);
      pills.push(`${mp} MP`);
      const ratio = formatAspectRatio(item.width, item.height);
      if (ratio) pills.push(ratio);
    }
    if (item.size) pills.push(formatBytes(item.size));
    if (item.mtime) pills.push(formatDate(item.mtime));
    wrap.hidden = pills.length === 0;
    pills.forEach((text) => {
      const span = document.createElement("span");
      span.className = "gal-lb-tech-chip";
      span.textContent = text;
      chipsEl.appendChild(span);
    });
  }

  function openLightbox(index) {
    if (index < 0 || index >= state.items.length) return;
    state.lbIndex = index;
    const item = state.items[index];
    const lb = $("galLightbox");
    if (!lb) return;

    resetLbZoom();

    const isVideo = item.media_type === "video";
    const isAudio = item.media_type === "audio";
    const isNonImage = isVideo || isAudio;
    const imgEl = $("galLbImg");
    const vidEl = $("galLbVideo");
    const audioStage = $("galLbAudioStage");
    const audioEl = $("galLbAudio");

    if (isVideo) {
      if (imgEl) {
        imgEl.hidden = true;
        imgEl.src = "";
      }
      if (audioStage) audioStage.hidden = true;
      if (audioEl) {
        audioEl.pause();
        audioEl.removeAttribute("src");
      }
      if (vidEl) {
        vidEl.hidden = false;
        vidEl.src = item.url;
        vidEl.play().catch(() => {});
      }
    } else if (isAudio) {
      if (imgEl) {
        imgEl.hidden = true;
        imgEl.src = "";
      }
      if (vidEl) {
        vidEl.pause();
        vidEl.removeAttribute("src");
        vidEl.hidden = true;
      }
      if (audioStage) audioStage.hidden = false;
      if ($("galLbAudioTitle")) $("galLbAudioTitle").textContent = item.name.replace(/\.[^.]+$/, "");
      if ($("galLbAudioSub")) $("galLbAudioSub").textContent = `${item.ext.toUpperCase()} · ${formatBytes(item.size)}`;
      if ($("galLbAudioLiveLine")) {
        $("galLbAudioLiveLine").hidden = true;
        $("galLbAudioLiveLine").textContent = "";
      }
      const coverEl = $("galLbAudioCover");
      const discEl = $("galLbAudioDisc");
      if (coverEl && discEl) {
        coverEl.hidden = true;
        discEl.hidden = false;
        coverEl.onload = () => {
          coverEl.hidden = false;
          discEl.hidden = true;
        };
        coverEl.onerror = () => {
          coverEl.hidden = true;
          discEl.hidden = false;
        };
        coverEl.src = item.thumb_url;
      }
      if (audioEl) {
        audioEl.src = item.url;
        audioEl.load();
      }
      loadAudioLyrics(item);
    } else {
      if (vidEl) {
        vidEl.pause();
        vidEl.removeAttribute("src");
        vidEl.hidden = true;
      }
      if (audioStage) audioStage.hidden = true;
      if (audioEl) {
        audioEl.pause();
        audioEl.removeAttribute("src");
      }
      if (imgEl) {
        imgEl.hidden = false;
        imgEl.onload = null;
        imgEl.style.opacity = "";
        const effect = getLbEffect();
        if (effect !== "none") {
          clearLbEffect(imgEl);
          imgEl.style.opacity = "0";
          imgEl.onload = () => {
            imgEl.style.opacity = "";
            applyLbEffect(imgEl);
          };
        }
        imgEl.src = item.url;
        imgEl.alt = item.name;
        if (effect !== "none" && imgEl.complete) {
          imgEl.onload = null;
          imgEl.style.opacity = "";
          applyLbEffect(imgEl);
        }
      }
    }

    if ($("galLbLyricsWrap")) $("galLbLyricsWrap").hidden = !isAudio;
    if ($("galLbZoomBar")) $("galLbZoomBar").hidden = isNonImage;
    if ($("btnGalLbApply")) {
      $("btnGalLbApply").hidden = isNonImage;
    }
    if ($("btnGalLbToT2I")) {
      $("btnGalLbToT2I").hidden = !item.prompt;
    }
    if ($("btnGalLbToI2I")) {
      $("btnGalLbToI2I").hidden = isNonImage;
    }
    if ($("btnGalLbGif")) {
      $("btnGalLbGif").hidden = isNonImage;
    }
    if ($("btnGalLbVideoBtn")) {
      $("btnGalLbVideoBtn").hidden = isNonImage;
    }
    if ($("btnGalLbCleanPng")) {
      $("btnGalLbCleanPng").hidden = isNonImage;
    }
    if ($("btnGalLbRescue")) {
      $("btnGalLbRescue").hidden = !item.purgatory;
    }
    if ($("btnGalLbDelete")) {
      $("btnGalLbDelete").hidden = !!item.purgatory;
    }

    $("galLbFilename").textContent = item.name;
    renderLbFileInfo(item);
    $("galLbModelSeed").textContent = `${item.model || "—"}  |  Seed: ${item.seed ?? "—"}`;
    $("galLbPrompt").textContent = item.prompt || "—";

    const techWrap = $("galLbTechWrap");
    const techChips = $("galLbTechChips");
    if (techWrap && techChips) {
      techChips.innerHTML = "";
      const chips = [];
      if (item.sampler) chips.push({ text: `Sampler: ${item.sampler}`, lora: false });
      if (item.scheduler) chips.push({ text: `Sched: ${item.scheduler}`, lora: false });
      if (item.steps !== null && item.steps !== undefined) chips.push({ text: `Steps: ${item.steps}`, lora: false });
      if (item.cfg !== null && item.cfg !== undefined) chips.push({ text: `CFG: ${item.cfg}`, lora: false });
      if (item.vae) chips.push({ text: `VAE: ${item.vae}`, lora: false });
      if (Array.isArray(item.loras)) {
        item.loras.forEach((l) => {
          if (l && l.name) chips.push({ text: `LoRA: ${l.name} (${l.weight ?? 1})`, lora: true });
        });
      }
      techWrap.hidden = chips.length === 0;
      chips.forEach((c) => {
        const span = document.createElement("span");
        span.className = "gal-lb-tech-chip" + (c.lora ? " is-lora" : "");
        span.textContent = c.text;
        techChips.appendChild(span);
      });
    }

    const addWrap = $("galLbAddWrap");
    if (addWrap) {
      addWrap.hidden = !item.additional_prompt;
      $("galLbAddPrompt").textContent = item.additional_prompt || "";
    }
    const negWrap = $("galLbNegWrap");
    if (negWrap) {
      negWrap.hidden = !item.neg_prompt;
      $("galLbNegPrompt").textContent = item.neg_prompt || "";
    }
    if ($("galLbNoteInput")) {
      $("galLbNoteInput").value = item.note || "";
    }
    if ($("galLbNoteStatus")) {
      $("galLbNoteStatus").textContent = "";
    }

    const wasHidden = lb.hidden;
    updateLightboxFavBtn(item);
    renderLbFilmstrip();
    lb.hidden = false;
    if (wasHidden) {
      applyLbEffect(lb);
    }
  }

  // Extensible lightbox transition effects
  const LB_EFFECTS = ["none", "fadein", "flip", "zoom", "slide"];
  let lbSlideshowTimer = null;

  function toggleLbSlideshow(force) {
    const active = typeof force === "boolean" ? force : !lbSlideshowTimer;
    if (lbSlideshowTimer) {
      clearInterval(lbSlideshowTimer);
      lbSlideshowTimer = null;
    }
    if (active && state.items.length > 1) {
      const intervalMs = typeof window.getSlideshowIntervalMs === "function"
        ? window.getSlideshowIntervalMs()
        : 3500;
      lbSlideshowTimer = setInterval(() => {
        if ($("galLightbox")?.hidden) {
          toggleLbSlideshow(false);
          return;
        }
        const nextIdx = (state.lbIndex + 1) % state.items.length;
        openLightbox(nextIdx);
      }, intervalMs);
    }
    const ssBtn = $("btnGalLbSlideshow");
    if (ssBtn) {
      const isRunning = !!lbSlideshowTimer;
      ssBtn.classList.toggle("active", isRunning);
      ssBtn.textContent = gt(isRunning ? "lb_slideshow_stop_btn" : "lb_slideshow_btn");
    }
  }

  function getLbEffect() {
    const val = state.layout && state.layout.lbEffect;
    return val && LB_EFFECTS.includes(val) ? val : "fadein";
  }

  function clearLbEffect(el) {
    if (!el) return;
    LB_EFFECTS.forEach((fx) => {
      if (fx !== "none") el.classList.remove(`fx-${fx}`);
    });
  }

  function applyLbEffect(el) {
    if (!el) return;
    clearLbEffect(el);
    const effect = getLbEffect();
    if (effect !== "none") {
      void el.offsetWidth;
      el.classList.add(`fx-${effect}`);
    }
  }

  function closeLightbox() {
    toggleLbSlideshow(false);
    saveLbNote();
    toggleLbPure(false);
    resetLbZoom();
    const lb = $("galLightbox");
    if (lb) {
      clearLbEffect(lb);
      lb.hidden = true;
    }
    clearLbEffect($("galLbImg"));
    const vidEl = $("galLbVideo");
    if (vidEl) {
      vidEl.pause();
      vidEl.removeAttribute("src");
      vidEl.hidden = true;
    }
    const audioEl = $("galLbAudio");
    if (audioEl) {
      audioEl.pause();
      audioEl.removeAttribute("src");
    }
    const audioStage = $("galLbAudioStage");
    if (audioStage) audioStage.hidden = true;
    state.lbIndex = -1;
  }

  let _lbLyricsState = { cues: [], srt: "", itemKey: "" };

  function renderAudioLyricsCues(cues) {
    const cuesEl = $("galLbLyricsCues");
    if (!cuesEl) return;
    cuesEl.innerHTML = "";
    if (!Array.isArray(cues) || cues.length === 0) {
      cuesEl.hidden = true;
      return;
    }
    cuesEl.hidden = false;
    cues.forEach((cue, idx) => {
      const row = document.createElement("div");
      row.className = "gal-lb-lyric-cue";
      row.dataset.idx = String(idx);
      let startSec = Number(cue.start);
      if (!Number.isFinite(startSec) && typeof cue.time === "string") {
        const startPart = cue.time.split("-->")[0].trim().replace(",", ".");
        const segs = startPart.split(":").map(Number);
        if (segs.length === 3 && segs.every(Number.isFinite)) {
          startSec = segs[0] * 3600 + segs[1] * 60 + segs[2];
        } else if (segs.length === 2 && segs.every(Number.isFinite)) {
          startSec = segs[0] * 60 + segs[1];
        }
      }
      if (!Number.isFinite(startSec)) startSec = 0;
      const mins = Math.floor(startSec / 60);
      const secs = Math.floor(startSec % 60).toString().padStart(2, "0");
      row.innerHTML = `<span class="gal-lb-cue-ts">${mins}:${secs}</span><span class="gal-lb-cue-txt">${escapeHtml(cue.text || "")}</span>`;
      row.addEventListener("click", () => {
        const audioEl = $("galLbAudio");
        if (audioEl) {
          audioEl.currentTime = startSec;
          audioEl.play().catch(() => {});
        }
      });
      cuesEl.appendChild(row);
    });
  }

  function applyAudioLyricsPayload(data) {
    const srcEl = $("galLbLyricsSource");
    const statusEl = $("galLbLyricsStatus");
    const inpEl = $("galLbLyricsInput");
    const srcLabels = {
      sidecar_srt: "SRT Sidecar",
      sidecar_lrc: "LRC Sidecar",
      sidecar_txt: "TXT Sidecar",
      plenio_flac: "Plenio FLAC",
      audio_tag: "Audio-Tag",
      whisper: "Whisper (lokal)",
      none: "Keine",
    };
    if (srcEl) srcEl.textContent = srcLabels[data.source] || data.source || "";
    if (statusEl) {
      const meta = data.meta || {};
      const parts = [];
      if (meta.title) parts.push(`🎵 ${meta.title}`);
      if (meta.artist) parts.push(`👤 ${meta.artist}`);
      if (meta.style) parts.push(`🎨 ${meta.style}`);
      if (data.file) parts.push(`📄 ${data.file}`);
      statusEl.textContent = parts.join(" · ");
      if ($("galLbAudioSub") && parts.length) {
        $("galLbAudioSub").textContent = parts.slice(0, 2).join(" · ");
      }
    }
    _lbLyricsState.cues = Array.isArray(data.cues) ? data.cues : [];
    _lbLyricsState.srt = data.srt || "";
    renderAudioLyricsCues(_lbLyricsState.cues);
    if (inpEl) inpEl.value = data.lyrics || "";
  }

  async function loadAudioLyrics(item) {
    const key = `${item.root}::${item.path}`;
    _lbLyricsState = { cues: [], srt: "", itemKey: key };
    if ($("galLbLyricsSource")) $("galLbLyricsSource").textContent = "Lade...";
    if ($("galLbLyricsStatus")) $("galLbLyricsStatus").textContent = "";
    if ($("galLbLyricsCues")) {
      $("galLbLyricsCues").innerHTML = "";
      $("galLbLyricsCues").hidden = true;
    }
    if ($("galLbLyricsInput")) $("galLbLyricsInput").value = "";
    try {
      const resp = await fetch(`/api/gallery/audio_lyrics?root=${encodeURIComponent(item.root)}&path=${encodeURIComponent(item.path)}`);
      const data = await resp.json();
      if (_lbLyricsState.itemKey !== key) return;
      if (data && data.ok) {
        applyAudioLyricsPayload(data);
      }
    } catch (e) {
      if ($("galLbLyricsSource")) $("galLbLyricsSource").textContent = "Fehler";
    }
  }

  async function detectAudioLyricsWhisper() {
    const item = state.items[state.lbIndex];
    if (!item || item.media_type !== "audio") return;
    const btn = $("btnGalLbLyricsDetect");
    const statusEl = $("galLbLyricsStatus");
    if (btn) btn.disabled = true;
    if (statusEl) statusEl.textContent = "⏳ Whisper transkribiert Audio lokal (kann einen Moment dauern)...";
    try {
      const lang = ($("selGalLbLyricsLang")?.value || "").trim();
      const resp = await fetch("/api/gallery/audio_lyrics/detect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: item.root, path: item.path, language: lang }),
      });
      const data = await resp.json();
      if (data && data.ok) {
        applyAudioLyricsPayload(data);
        if (statusEl) statusEl.textContent = "✅ Lokal per Whisper erkannt (mit 💾 speichern, um es dauerhaft abzulegen).";
      } else {
        if (statusEl) statusEl.textContent = "⚠️ " + (data.error || "Erkennung fehlgeschlagen");
      }
    } catch (e) {
      if (statusEl) statusEl.textContent = "⚠️ Fehler bei der Whisper-Anfrage.";
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function saveAudioLyricsSidecar() {
    const item = state.items[state.lbIndex];
    if (!item || item.media_type !== "audio") return;
    const lyrics = ($("galLbLyricsInput")?.value || "").trim();
    const srt = _lbLyricsState.srt || "";
    const statusEl = $("galLbLyricsStatus");
    if (!lyrics && !srt) {
      if (statusEl) statusEl.textContent = "⚠️ Keine Lyrics zum Speichern vorhanden.";
      return;
    }
    try {
      const resp = await fetch("/api/gallery/audio_lyrics/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: item.root, path: item.path, lyrics, srt }),
      });
      const data = await resp.json();
      if (data && data.ok) {
        if (statusEl) statusEl.textContent = `💾 Gespeichert als ${data.saved_file}`;
      } else {
        if (statusEl) statusEl.textContent = "⚠️ " + (data.error || "Speichern fehlgeschlagen");
      }
    } catch (e) {
      if (statusEl) statusEl.textContent = "⚠️ Fehler beim Speichern.";
    }
  }

  function syncAudioLyricsTime() {
    const audioEl = $("galLbAudio");
    const liveEl = $("galLbAudioLiveLine");
    const cuesEl = $("galLbLyricsCues");
    if (!audioEl || !_lbLyricsState.cues.length) return;
    const t = audioEl.currentTime || 0;
    const activeIdx = _lbLyricsState.cues.findIndex((c) => t >= c.start && t <= c.end);
    if (liveEl) {
      if (activeIdx >= 0) {
        liveEl.textContent = _lbLyricsState.cues[activeIdx].text || "";
        liveEl.hidden = !liveEl.textContent;
      } else {
        liveEl.hidden = true;
      }
    }
    if (cuesEl) {
      cuesEl.querySelectorAll(".gal-lb-lyric-cue").forEach((el, idx) => {
        el.classList.toggle("is-active", idx === activeIdx);
      });
      const activeRow = cuesEl.querySelector(".gal-lb-lyric-cue.is-active");
      if (activeRow) {
        activeRow.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
    }
  }

  function bindEvents() {
    $("selGalRoot")?.addEventListener("change", (e) => {
      state.root = e.target.value;
      saveGalleryRootPref(state.root);
      state.folder = "";
      state.favOnly = false;
      state.purgatoryOnly = false;
      saveGalleryFilterPrefs();
      renderRootsSelect();
      fetchItems(false);
    });

    $("btnGalAddRoot")?.addEventListener("click", async () => {
      try {
        let folderPath = "";
        if (window.pywebview) {
          const bResp = await fetch("/api/browse_folder");
          if (bResp.ok) {
            const bData = await bResp.json();
            folderPath = (bData.path || "").trim();
          }
        } else {
          folderPath = (window.prompt(gt("prompt_add_root")) || "").trim().replace(/^["']|["']$/g, "");
        }
        if (!folderPath) return;
        const aResp = await fetch("/api/gallery/roots/add", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ path: folderPath }),
        });
        const aData = await aResp.json();
        if (!aResp.ok || !aData.ok) {
          window.alert((aData && aData.error) || gt("err_add_root"));
          return;
        }
        if (aData.id) {
          state.root = aData.id;
          saveGalleryRootPref(state.root);
          state.folder = "";
          state.favOnly = false;
          state.purgatoryOnly = false;
          saveGalleryFilterPrefs();
        }
        await fetchItems(false);
      } catch (_) {}
    });

    $("btnGalRemoveRoot")?.addEventListener("click", async () => {
      if (state.root === "primary" || state.root === "all") return;
      const resp = await fetch("/api/gallery/roots/remove", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: state.root }),
      });
      if (resp.ok) {
        state.root = "primary";
        saveGalleryRootPref(state.root);
        state.folder = "";
        saveGalleryFilterPrefs();
        await fetchItems(false);
      }
    });

    $("btnGalNewFolder")?.addEventListener("click", async () => {
      const promptTxt = gt("prompt_new_folder");
      const name = window.prompt(promptTxt);
      if (!name || !name.trim()) return;
      const parent = state.folder && state.folder !== "__root__" ? state.folder : "";
      const resp = await fetch("/api/gallery/create_folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: state.root, parent, name: name.trim() }),
      });
      if (resp.ok) {
        await fetchItems(false);
      }
    });

    $("btnGalRescan")?.addEventListener("click", async () => {
      const reqId = ++state.fetchSeq;
      setLoadingOverlay(true);
      try {
        await fetch("/api/gallery/rescan", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ root: state.root }),
        });
      } catch (_) {}
      if (reqId === state.fetchSeq) {
        await fetchItems(false, reqId);
      }
    });

    $("inpGalFolderFilter")?.addEventListener("input", () => renderFolderTree());

    $("btnGalScopeAll")?.addEventListener("click", () => {
      state.favOnly = false;
      state.purgatoryOnly = false;
      state.folder = "";
      saveGalleryFilterPrefs();
      fetchItems(false);
    });
    $("btnGalScopeFav")?.addEventListener("click", () => {
      state.favOnly = true;
      state.purgatoryOnly = false;
      state.folder = "";
      saveGalleryFilterPrefs();
      fetchItems(false);
    });
    $("btnGalScopeRoot")?.addEventListener("click", () => {
      state.favOnly = false;
      state.purgatoryOnly = false;
      state.folder = "__root__";
      saveGalleryFilterPrefs();
      fetchItems(false);
    });
    $("btnGalScopePurgatory")?.addEventListener("click", () => {
      state.favOnly = false;
      state.purgatoryOnly = true;
      state.folder = "";
      saveGalleryFilterPrefs();
      fetchItems(false);
    });

    $("inpGalSearch")?.addEventListener("input", (e) => {
      clearTimeout(state.searchTimer);
      state.searchTimer = setTimeout(() => {
        state.search = e.target.value;
        fetchItems(false);
      }, 220);
    });

    $("selGalFormat")?.addEventListener("change", (e) => {
      state.fmt = e.target.value;
      saveGalleryFilterPrefs();
      fetchItems(false);
    });
    $("selGalWorkflow")?.addEventListener("change", (e) => {
      state.hasWf = e.target.value;
      saveGalleryFilterPrefs();
      fetchItems(false);
    });
    $("btnGalFilterNotes")?.addEventListener("click", () => {
      state.hasNote = !state.hasNote;
      $("btnGalFilterNotes")?.classList.toggle("active", state.hasNote);
      saveGalleryFilterPrefs();
      fetchItems(false);
    });
    $("selGalSort")?.addEventListener("change", (e) => {
      state.sort = e.target.value;
      saveGalleryFilterPrefs();
      fetchItems(false);
    });

    $("btnGalModeMasonry")?.addEventListener("click", () => setViewMode("masonry"));
    $("btnGalModeGrid")?.addEventListener("click", () => setViewMode("grid"));
    $("btnGalModeRows")?.addEventListener("click", () => setViewMode("rows"));

    $("btnGalSelectMode")?.addEventListener("click", () => {
      state.selectMode = !state.selectMode;
      $("btnGalSelectMode")?.classList.toggle("active", state.selectMode);
      $("galGrid")?.classList.toggle("select-mode", state.selectMode);
      if (!state.selectMode) {
        state.selectedPaths.clear();
        document.querySelectorAll(".gal-card.is-selected").forEach((c) => c.classList.remove("is-selected"));
        updateBatchBar();
      }
    });

    $("btnGalBatchClear")?.addEventListener("click", () => {
      state.selectedPaths.clear();
      document.querySelectorAll(".gal-card.is-selected").forEach((c) => c.classList.remove("is-selected"));
      updateBatchBar();
    });

    $("btnGalBatchMove")?.addEventListener("click", async () => {
      if (state.selectedPaths.size === 0) return;
      const target = $("selGalBatchTarget")?.value || "";
      const resp = await fetch("/api/gallery/move_items", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: state.root, paths: Array.from(state.selectedPaths), target_folder: target }),
      });
      if (resp.ok) await fetchItems(false);
    });

    $("btnGalBatchCopy")?.addEventListener("click", async () => {
      if (state.selectedPaths.size === 0) return;
      const target = $("selGalBatchTarget")?.value || "";
      const resp = await fetch("/api/gallery/copy_items", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: state.root, paths: Array.from(state.selectedPaths), target_folder: target }),
      });
      if (resp.ok) {
        state.selectedPaths.clear();
        await fetchItems(false);
      }
    });

    // --- Watermark Studio ---
    const WM_PREFS_KEY = "ta_gal_wm_prefs_v1";
    let wmMode = "text";
    let wmLogoDataUrl = "";
    let wmLogoName = "";
    let wmLogoImg = null;
    let wmBaseImg = null;
    const saveWmPrefs = () => {
      try {
        localStorage.setItem(WM_PREFS_KEY, JSON.stringify({
          mode: wmMode,
          text: $("inpGalWmText")?.value ?? "© Studio Cockpit",
          font: $("selGalWmFont")?.value ?? "Roboto-Regular.ttf",
          pos: $("selGalWmPos")?.value ?? "bottom-right",
          color: $("inpGalWmColor")?.value ?? "#ffffff",
          opacity: $("rngGalWmOpacity")?.value ?? "55",
          scale: $("rngGalWmScale")?.value ?? "4",
          offsetX: $("rngGalWmOffsetX")?.value ?? "0",
          offsetY: $("rngGalWmOffsetY")?.value ?? "0",
          keepMeta: Boolean($("chkGalWmKeepMeta")?.checked),
          logoDataUrl: wmLogoDataUrl || "",
          logoName: wmLogoName || "",
        }));
      } catch (_) {}
    };
    const wmLoadedFonts = new Map();
    const WM_FONT_FALLBACKS = {
      "Caveat-VariableFont_wght.ttf": '"Caveat", "Segoe Script", cursive',
      "Roboto-Regular.ttf": '"Roboto", "Segoe UI", Arial, sans-serif',
      "Quicksand-Bold.ttf": '"Quicksand", "Segoe UI", sans-serif',
      "YoungSerif-Regular.ttf": '"Young Serif", Georgia, serif',
      "Oswald-Bold.ttf": '"Oswald", Impact, sans-serif',
      "impact.ttf": 'Impact, "Arial Black", sans-serif',
      "comic.ttf": '"Comic Sans MS", cursive',
      "PixelifySans-Bold.ttf": '"Pixelify Sans", monospace',
      "AlumniSansCollegiateOne-Regular.ttf": '"Alumni Sans Collegiate One", Impact, sans-serif',
    };

    const ensureWmFontLoaded = (fontFile) => {
      const f = String(fontFile || "").trim();
      const fallback = WM_FONT_FALLBACKS[f] || '"Segoe UI", Arial, sans-serif';
      if (!f) return fallback;
      const cached = wmLoadedFonts.get(f);
      if (cached && cached !== "loading") return `"${cached}", ${fallback}`;
      if (cached === "loading" || cached === null) return fallback;
      wmLoadedFonts.set(f, "loading");
      if (typeof FontFace !== "undefined") {
        const fam = "GalWmFont_" + f.replace(/[^A-Za-z0-9]/g, "_");
        const face = new FontFace(fam, `url(/api/gallery/font?name=${encodeURIComponent(f)})`);
        face.load().then((loaded) => {
          document.fonts.add(loaded);
          wmLoadedFonts.set(f, fam);
          renderWmPreview();
        }).catch(() => {
          wmLoadedFonts.set(f, null);
        });
      }
      return fallback;
    };

    const renderWmPreview = () => {
      const cnv = $("cnvGalWmPreview");
      if (!cnv || !wmBaseImg) return;
      const maxW = 420;
      const maxH = 340;
      const ratio = Math.min(maxW / wmBaseImg.naturalWidth, maxH / wmBaseImg.naturalHeight, 1);
      const cw = Math.max(1, Math.round(wmBaseImg.naturalWidth * ratio));
      const ch = Math.max(1, Math.round(wmBaseImg.naturalHeight * ratio));
      cnv.width = cw;
      cnv.height = ch;
      const ctx = cnv.getContext("2d");
      ctx.clearRect(0, 0, cw, ch);
      ctx.drawImage(wmBaseImg, 0, 0, cw, ch);

      const pos = $("selGalWmPos")?.value || "bottom-right";
      const op = (Number($("rngGalWmOpacity")?.value || 55)) / 100;
      const sc = (Number($("rngGalWmScale")?.value || 4)) / 100;
      const offX = Number($("rngGalWmOffsetX")?.value || 0);
      const offY = Number($("rngGalWmOffsetY")?.value || 0);
      const dx = Math.round(cw * (offX / 100));
      const dy = Math.round(ch * (offY / 100));
      const pad = Math.max(8, Math.round(cw * 0.025));

      const calcWmCoords = (iw, ih) => {
        let bx = pad, by = pad;
        if (pos === "top-right") { bx = Math.max(pad, cw - iw - pad); by = pad; }
        else if (pos === "bottom-left") { bx = pad; by = Math.max(pad, ch - ih - pad); }
        else if (pos === "center") { bx = Math.max(0, (cw - iw) / 2); by = Math.max(0, (ch - ih) / 2); }
        else if (pos === "bottom-right") { bx = Math.max(pad, cw - iw - pad); by = Math.max(pad, ch - ih - pad); }
        return [
          Math.max(0, Math.min(Math.max(0, cw - iw), bx + dx)),
          Math.max(0, Math.min(Math.max(0, ch - ih), by + dy)),
        ];
      };

      ctx.save();
      ctx.globalAlpha = op;

      if (wmMode === "logo" && wmLogoImg) {
        const lw = Math.max(12, Math.round(cw * sc));
        const lh = Math.max(8, Math.round(wmLogoImg.naturalHeight * (lw / Math.max(1, wmLogoImg.naturalWidth))));
        if (pos === "tile") {
          const stepX = Math.max(lw + pad * 2, Math.round(cw * 0.28));
          const stepY = Math.max(lh + pad * 2, Math.round(ch * 0.22));
          for (let yy = pad + dy; yy < ch; yy += stepY) {
            for (let xx = pad + dx; xx < cw; xx += stepX) {
              ctx.drawImage(wmLogoImg, xx, yy, lw, lh);
            }
          }
        } else {
          const [x, y] = calcWmCoords(lw, lh);
          ctx.drawImage(wmLogoImg, x, y, lw, lh);
        }
      } else if (wmMode === "text") {
        const text = ($("inpGalWmText")?.value || "").trim();
        if (text) {
          const fontSize = Math.max(9, Math.round(cw * sc));
          const fontFile = $("selGalWmFont")?.value || "";
          const fontFamily = ensureWmFontLoaded(fontFile);
          ctx.font = `${fontSize}px ${fontFamily}`;
          ctx.textBaseline = "top";
          const tw = ctx.measureText(text).width;
          const th = fontSize;
          const color = $("inpGalWmColor")?.value || "#ffffff";
          const drawTxt = (tx, ty) => {
            ctx.fillStyle = "rgba(0,0,0,0.6)";
            ctx.fillText(text, tx + 1, ty + 1);
            ctx.fillStyle = color;
            ctx.fillText(text, tx, ty);
          };
          if (pos === "tile") {
            const stepX = Math.max(tw + pad * 2, Math.round(cw * 0.28));
            const stepY = Math.max(th + pad * 2, Math.round(ch * 0.22));
            for (let yy = pad + dy; yy < ch; yy += stepY) {
              for (let xx = pad + dx; xx < cw; xx += stepX) {
                drawTxt(xx, yy);
              }
            }
          } else {
            const [x, y] = calcWmCoords(tw, th);
            drawTxt(x, y);
          }
        }
      }
      ctx.restore();
    };

    const setWmMode = (mode, skipSave = false) => {
      wmMode = mode;
      $("btnGalWmModeText")?.classList.toggle("active", mode === "text");
      $("btnGalWmModeLogo")?.classList.toggle("active", mode === "logo");
      const tg = $("galWmTextGroup");
      const lg = $("galWmLogoGroup");
      const cw = $("galWmColorWrap");
      if (tg) tg.style.display = mode === "text" ? "block" : "none";
      if (lg) lg.style.display = mode === "logo" ? "flex" : "none";
      if (cw) cw.style.display = mode === "text" ? "block" : "none";
      const rng = $("rngGalWmScale");
      const lbl = $("lblGalWmScale");
      if (rng && mode === "logo" && Number(rng.value) < 12) {
        rng.value = "18";
        if (lbl) lbl.textContent = "18%";
      } else if (rng && mode === "text" && Number(rng.value) > 12) {
        rng.value = "4";
        if (lbl) lbl.textContent = "4%";
      }
      if (!skipSave) saveWmPrefs();
      renderWmPreview();
    };

    $("btnGalWmModeText")?.addEventListener("click", () => setWmMode("text"));
    $("btnGalWmModeLogo")?.addEventListener("click", () => setWmMode("logo"));

    $("inpGalWmLogo")?.addEventListener("change", (e) => {
      const file = e.target?.files?.[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        wmLogoDataUrl = String(reader.result || "");
        wmLogoName = file.name;
        saveWmPrefs();
        const img = new Image();
        img.onload = () => {
          wmLogoImg = img;
          const st = $("galWmLogoStatus");
          if (st) st.textContent = `✅ ${file.name} (${img.naturalWidth}×${img.naturalHeight})`;
          renderWmPreview();
        };
        img.src = wmLogoDataUrl;
      };
      reader.readAsDataURL(file);
    });

    let wmTargetPaths = [];
    const openWatermarkModalForPaths = (paths) => {
      if (!paths || paths.length === 0) return;
      wmTargetPaths = paths.slice();
      const info = $("galWmCountInfo");
      if (info) {
        info.textContent = getLang() === "de"
          ? `${wmTargetPaths.length} Datei(en) ausgewählt (Originale bleiben unverändert)`
          : `${wmTargetPaths.length} file(s) selected (originals remain untouched)`;
      }
      const logoFile = $("inpGalWmLogo")?.files?.[0];
      if (logoFile && !wmLogoImg) {
        const reader = new FileReader();
        reader.onload = () => {
          wmLogoDataUrl = String(reader.result || "");
          const img = new Image();
          img.onload = () => {
            wmLogoImg = img;
            const st = $("galWmLogoStatus");
            if (st) st.textContent = `✅ ${logoFile.name} (${img.naturalWidth}×${img.naturalHeight})`;
            renderWmPreview();
          };
          img.src = wmLogoDataUrl;
        };
        reader.readAsDataURL(logoFile);
      }
      const firstRef = decodeSelectionKey(wmTargetPaths[0]);
      const baseImg = new Image();
      baseImg.onload = () => {
        wmBaseImg = baseImg;
        renderWmPreview();
      };
      baseImg.onerror = () => {
        if (!baseImg.dataset.fallback) {
          baseImg.dataset.fallback = "1";
          baseImg.src = `/api/gallery/media?root=${encodeURIComponent(firstRef.root)}&path=${encodeURIComponent(firstRef.path)}`;
        }
      };
      baseImg.src = `/api/gallery/thumb?root=${encodeURIComponent(firstRef.root)}&path=${encodeURIComponent(firstRef.path)}`;
      if (baseImg.complete && baseImg.naturalWidth > 0) {
        wmBaseImg = baseImg;
        renderWmPreview();
      }
      const m = $("galWatermarkModal");
      if (m) m.style.display = "flex";
    };

    const closeWmModal = () => {
      const m = $("galWatermarkModal");
      if (m) m.style.display = "none";
    };
    $("btnGalBatchWatermark")?.addEventListener("click", () => {
      openWatermarkModalForPaths(Array.from(state.selectedPaths));
    });
    $("btnGalLbWatermark")?.addEventListener("click", () => {
      const item = state.items[state.lbIndex];
      if (!item || !item.path) return;
      openWatermarkModalForPaths([itemSelectionKey(item)]);
    });
    $("btnGalWmClose")?.addEventListener("click", closeWmModal);
    $("btnGalWmCancel")?.addEventListener("click", closeWmModal);
    $("galWatermarkModal")?.addEventListener("click", (e) => {
      if (e.target?.id === "galWatermarkModal") closeWmModal();
    });
    $("inpGalWmText")?.addEventListener("input", () => { saveWmPrefs(); renderWmPreview(); });
    $("selGalWmFont")?.addEventListener("change", () => { saveWmPrefs(); renderWmPreview(); });
    $("selGalWmPos")?.addEventListener("change", () => { saveWmPrefs(); renderWmPreview(); });
    $("inpGalWmColor")?.addEventListener("input", () => { saveWmPrefs(); renderWmPreview(); });
    $("chkGalWmKeepMeta")?.addEventListener("change", saveWmPrefs);
    $("rngGalWmOpacity")?.addEventListener("input", (e) => {
      const lbl = $("lblGalWmOpacity");
      if (lbl) lbl.textContent = `${e.target.value}%`;
      saveWmPrefs();
      renderWmPreview();
    });
    const formatOffsetPct = (v) => {
      const n = Number(v) || 0;
      return n > 0 ? `+${n}%` : `${n}%`;
    };
    $("rngGalWmScale")?.addEventListener("input", (e) => {
      const lbl = $("lblGalWmScale");
      if (lbl) lbl.textContent = `${e.target.value}%`;
      saveWmPrefs();
      renderWmPreview();
    });
    $("rngGalWmOffsetX")?.addEventListener("input", (e) => {
      const lbl = $("lblGalWmOffsetX");
      if (lbl) lbl.textContent = formatOffsetPct(e.target.value);
      saveWmPrefs();
      renderWmPreview();
    });
    $("rngGalWmOffsetY")?.addEventListener("input", (e) => {
      const lbl = $("lblGalWmOffsetY");
      if (lbl) lbl.textContent = formatOffsetPct(e.target.value);
      saveWmPrefs();
      renderWmPreview();
    });
    $("btnGalWmOffsetReset")?.addEventListener("click", () => {
      if ($("rngGalWmOffsetX")) $("rngGalWmOffsetX").value = "0";
      if ($("rngGalWmOffsetY")) $("rngGalWmOffsetY").value = "0";
      if ($("lblGalWmOffsetX")) $("lblGalWmOffsetX").textContent = "0%";
      if ($("lblGalWmOffsetY")) $("lblGalWmOffsetY").textContent = "0%";
      saveWmPrefs();
      renderWmPreview();
    });

    // Restore persisted Watermark Studio settings & logo on startup
    try {
      const rawWm = localStorage.getItem(WM_PREFS_KEY);
      if (rawWm) {
        const p = JSON.parse(rawWm);
        if (p && typeof p === "object") {
          if (typeof p.text === "string" && $("inpGalWmText")) $("inpGalWmText").value = p.text;
          if (typeof p.font === "string" && $("selGalWmFont")) $("selGalWmFont").value = p.font;
          if (typeof p.pos === "string" && $("selGalWmPos")) $("selGalWmPos").value = p.pos;
          if (typeof p.color === "string" && $("inpGalWmColor")) $("inpGalWmColor").value = p.color;
          if (p.opacity !== undefined && $("rngGalWmOpacity")) {
            $("rngGalWmOpacity").value = String(p.opacity);
            if ($("lblGalWmOpacity")) $("lblGalWmOpacity").textContent = `${p.opacity}%`;
          }
          if ($("chkGalWmKeepMeta")) $("chkGalWmKeepMeta").checked = Boolean(p.keepMeta);
          if (typeof p.logoDataUrl === "string" && p.logoDataUrl) {
            wmLogoDataUrl = p.logoDataUrl;
            wmLogoName = String(p.logoName || "Logo");
            const img = new Image();
            img.onload = () => {
              wmLogoImg = img;
              const st = $("galWmLogoStatus");
              if (st) st.textContent = `✅ ${wmLogoName} (${img.naturalWidth}×${img.naturalHeight})`;
              renderWmPreview();
            };
            img.src = wmLogoDataUrl;
          }
          setWmMode(p.mode === "logo" ? "logo" : "text", true);
          if (p.scale !== undefined && $("rngGalWmScale")) {
            $("rngGalWmScale").value = String(p.scale);
            if ($("lblGalWmScale")) $("lblGalWmScale").textContent = `${p.scale}%`;
          }
          if (p.offsetX !== undefined && $("rngGalWmOffsetX")) {
            $("rngGalWmOffsetX").value = String(p.offsetX);
            if ($("lblGalWmOffsetX")) $("lblGalWmOffsetX").textContent = formatOffsetPct(p.offsetX);
          }
          if (p.offsetY !== undefined && $("rngGalWmOffsetY")) {
            $("rngGalWmOffsetY").value = String(p.offsetY);
            if ($("lblGalWmOffsetY")) $("lblGalWmOffsetY").textContent = formatOffsetPct(p.offsetY);
          }
        }
      }
    } catch (_) {}
    $("btnGalWmApply")?.addEventListener("click", async () => {
      if (wmTargetPaths.length === 0) return;
      if (wmMode === "logo" && !wmLogoDataUrl) {
        const st = $("galWmLogoStatus");
        if (st) st.textContent = getLang() === "de" ? "⚠️ Bitte zuerst ein PNG/WebP-Logo auswählen" : "⚠️ Please select a PNG/WebP logo first";
        return;
      }
      const btn = $("btnGalWmApply");
      const pWrap = $("galWmProgressWrap");
      const pBar = $("galWmProgressBar");
      const pText = $("galWmProgressText");
      const pPct = $("galWmProgressPct");
      const isDe = getLang() === "de";
      if (btn) btn.disabled = true;
      if (pWrap) pWrap.style.display = "flex";
      let doneCount = 0;
      const total = wmTargetPaths.length;
      const updateProg = (done, label) => {
        const pct = Math.round((done / Math.max(1, total)) * 100);
        if (pBar) pBar.style.width = `${pct}%`;
        if (pPct) pPct.textContent = `${pct}%`;
        if (pText) pText.textContent = label;
      };
      try {
        updateProg(0, isDe ? `Starte (0 / ${total})…` : `Starting (0 / ${total})…`);
        for (let i = 0; i < total; i++) {
          updateProg(i, isDe ? `Verarbeite Bild ${i + 1} / ${total}…` : `Processing image ${i + 1} / ${total}…`);
          const targetRef = decodeSelectionKey(wmTargetPaths[i]);
          const resp = await fetch("/api/gallery/watermark", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              root: targetRef.root,
              paths: [targetRef.path],
              mode: wmMode,
              text: $("inpGalWmText")?.value || "© Studio Cockpit",
              font_name: $("selGalWmFont")?.value || "",
              logo_data_url: wmMode === "logo" ? wmLogoDataUrl : "",
              position: $("selGalWmPos")?.value || "bottom-right",
              color: $("inpGalWmColor")?.value || "#ffffff",
              opacity: (Number($("rngGalWmOpacity")?.value || 55)) / 100,
              scale: (Number($("rngGalWmScale")?.value || 4)) / 100,
              offset_x: Number($("rngGalWmOffsetX")?.value || 0),
              offset_y: Number($("rngGalWmOffsetY")?.value || 0),
              keep_metadata: Boolean($("chkGalWmKeepMeta")?.checked),
            }),
          });
          if (resp.ok) doneCount++;
        }
        updateProg(total, isDe ? `✅ Fertig (${doneCount} / ${total})` : `✅ Done (${doneCount} / ${total})`);
        state.selectedPaths.clear();
        await fetchItems(false);
        setTimeout(() => {
          if (pWrap) pWrap.style.display = "none";
          closeWmModal();
        }, 450);
      } finally {
        if (btn) btn.disabled = false;
      }
    });

    // --- Duplicate Finder ---
    const closeDupModal = () => {
      const m = $("galDuplicatesModal");
      if (m) m.style.display = "none";
    };
    $("btnGalDupClose")?.addEventListener("click", closeDupModal);
    $("btnGalDupCancel")?.addEventListener("click", closeDupModal);
    $("galDuplicatesModal")?.addEventListener("click", (e) => {
      if (e.target?.id === "galDuplicatesModal") closeDupModal();
    });
    $("btnGalDuplicates")?.addEventListener("click", async () => {
      const m = $("galDuplicatesModal");
      const list = $("galDupList");
      const summary = $("galDupSummary");
      const btnSelAll = $("btnGalDupSelectAll");
      const btnPurg = $("btnGalDupPurgatory");
      if (!m || !list || !summary) return;
      m.style.display = "flex";
      if (btnSelAll) btnSelAll.style.display = "none";
      if (btnPurg) btnPurg.style.display = "none";
      summary.textContent = getLang() === "de" ? "🔍 Suche nach exakten Duplikaten…" : "🔍 Scanning for exact duplicates…";
      list.innerHTML = "";
      try {
        const resp = await fetch(`/api/gallery/duplicates?root=${encodeURIComponent(state.root)}`);
        const data = await resp.json();
        const groups = data.groups || [];
        const mb = ((data.total_wasted || 0) / (1024 * 1024)).toFixed(2);
        if (btnSelAll) btnSelAll.style.display = groups.length > 0 ? "inline-flex" : "none";
        if (btnPurg) btnPurg.style.display = groups.length > 0 ? "inline-flex" : "none";
        summary.textContent = groups.length === 0
          ? (getLang() === "de" ? "✅ Keine exakten Duplikate gefunden." : "✅ No exact duplicates found.")
          : (getLang() === "de"
              ? `${groups.length} Duplikat-Gruppe(n) gefunden (${mb} MB einsparbar)`
              : `${groups.length} duplicate group(s) found (${mb} MB reclaimable)`);
        const isDe = getLang() === "de";
        list.innerHTML = groups.map((g, gi) => `
          <div style="border:1px solid rgba(255,255,255,0.1); border-radius:8px; padding:10px; background:rgba(0,0,0,0.2);">
            <div style="font-size:12px; opacity:0.8; margin-bottom:8px;">#${gi + 1} · ${(g.size / 1024).toFixed(1)} KB · ${g.items.length} ${isDe ? "Dateien" : "files"}</div>
            <div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(240px, 1fr)); gap:10px;">
              ${g.items.map((it, idx) => `
                <label style="display:flex; flex-direction:column; gap:6px; font-size:12px; cursor:pointer; padding:6px; border-radius:6px; background:rgba(255,255,255,0.03);">
                  <div style="display:flex; align-items:center; gap:6px;">
                    <input type="checkbox" class="gal-dup-chk" data-path="${escapeHtml(it.path)}" ${idx > 0 ? "checked" : ""}>
                    <span style="opacity:${idx === 0 ? "1" : "0.75"}; font-weight:${idx === 0 ? "600" : "400"};">${idx === 0 ? "⭐ Original" : (isDe ? "Duplikat" : "Duplicate")}</span>
                  </div>
                  <img src="${escapeHtml(it.thumb_url || "")}" loading="lazy" style="width:100%; height:220px; object-fit:contain; background:rgba(0,0,0,0.35); border-radius:4px;">
                  <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${escapeHtml(it.path)}">${escapeHtml(it.name)}</span>
                </label>
              `).join("")}
            </div>
          </div>
        `).join("");
      } catch (err) {
        summary.textContent = `❌ ${err.message || err}`;
      }
    });
    $("btnGalDupSelectAll")?.addEventListener("click", () => {
      const chks = document.querySelectorAll("#galDupList .gal-dup-chk");
      chks.forEach((chk, i) => {
        // Keep first item of each group unchecked if possible, or check all non-originals
        const label = chk.closest("label");
        const isOrig = label?.textContent?.includes("⭐ Original");
        chk.checked = !isOrig;
      });
    });
    $("btnGalDupPurgatory")?.addEventListener("click", async () => {
      const paths = Array.from(document.querySelectorAll("#galDupList .gal-dup-chk:checked"))
        .map((el) => el.getAttribute("data-path"))
        .filter(Boolean);
      if (paths.length === 0) return;
      if (await stageOrRescuePurgatory(paths, "stage")) {
        closeDupModal();
        await fetchItems(false);
      }
    });

    $("btnGalBatchRescue")?.addEventListener("click", async () => {
      if (state.selectedPaths.size === 0) return;
      if (await stageOrRescuePurgatory(Array.from(state.selectedPaths), "rescue")) {
        await fetchItems(false);
      }
    });

    $("btnGalBatchDelete")?.addEventListener("click", async () => {
      const n = state.selectedPaths.size;
      if (n === 0) return;
      if (!(await galConfirm(gt("confirm_batch_purgatory", { n })))) return;
      if (await stageOrRescuePurgatory(Array.from(state.selectedPaths), "stage")) {
        await fetchItems(false);
      }
    });

    $("btnGalBatchBurn")?.addEventListener("click", async () => {
      const n = state.selectedPaths.size;
      if (n === 0) return;
      const msg = gt("confirm_batch_delete", { n });
      if (!(await galConfirm(msg))) return;
      if (await burnItems(Array.from(state.selectedPaths))) {
        await fetchItems(false);
      }
    });

    $("btnGalToggleTuning")?.addEventListener("click", () => {
      state.layout.tuningOpen = !state.layout.tuningOpen;
      applyLayoutToDOM(true);
    });
    $("btnGalShortcuts")?.addEventListener("click", () => openShortcutsModal());
    $("btnGalShortcutsClose")?.addEventListener("click", closeShortcutsModal);
    $("btnGalShortcutsOk")?.addEventListener("click", closeShortcutsModal);
    $("galShortcutsModal")?.addEventListener("click", (e) => {
      if (e.target === $("galShortcutsModal")) closeShortcutsModal();
    });
    $("btnGalResetLayout")?.addEventListener("click", () => {
      state.layout = { ...DEFAULT_LAYOUT, tuningOpen: state.layout.tuningOpen };
      setViewMode(state.layout.mode);
      applyLayoutToDOM(true);
    });
    $("rngGalCols")?.addEventListener("input", (e) => {
      state.layout.cols = parseInt(e.target.value, 10) || 5;
      applyLayoutToDOM(true);
      if (state.mode === "masonry") renderGrid(false, state.items);
    });
    $("rngGalWidth")?.addEventListener("input", (e) => {
      state.layout.width = parseInt(e.target.value, 10) || 100;
      applyLayoutToDOM(true);
    });
    $("rngGalGap")?.addEventListener("input", (e) => {
      state.layout.gap = parseInt(e.target.value, 10) || 12;
      applyLayoutToDOM(true);
    });
    $("rngGalRadius")?.addEventListener("input", (e) => {
      state.layout.radius = parseInt(e.target.value, 10);
      if (Number.isNaN(state.layout.radius)) state.layout.radius = 10;
      applyLayoutToDOM(true);
    });
    $("chkGalHoverInfo")?.addEventListener("change", (e) => {
      state.layout.hoverInfo = !!e.target.checked;
      applyLayoutToDOM(true);
    });
    $("selGalLbEffect")?.addEventListener("change", (e) => {
      state.layout.lbEffect = e.target.value || "none";
      applyLayoutToDOM(true);
    });
    $("rngGalLbEffectDuration")?.addEventListener("input", (e) => {
      const val = parseInt(e.target.value, 10);
      state.layout.lbEffectDuration = Number.isNaN(val) ? 300 : val;
      applyLayoutToDOM(true);
    });

    $("btnGalLoadMore")?.addEventListener("click", () => {
      loadMoreItems();
    });

    const loadMoreWrap = $("galLoadMoreWrap");
    const galStage = $("galStage");
    if (loadMoreWrap && galStage && typeof IntersectionObserver !== "undefined") {
      const io = new IntersectionObserver(
        (entries) => {
          if (entries.some((e) => e.isIntersecting)) {
            loadMoreItems();
          }
        },
        { root: galStage, rootMargin: "0px 0px 450px 0px", threshold: 0.01 }
      );
      io.observe(loadMoreWrap);
    }

    // Lightbox events
    $("btnGalLbClose")?.addEventListener("click", closeLightbox);
    $("btnGalLbLyricsDetect")?.addEventListener("click", detectAudioLyricsWhisper);
    $("btnGalLbLyricsSave")?.addEventListener("click", saveAudioLyricsSidecar);
    $("galLbAudio")?.addEventListener("timeupdate", syncAudioLyricsTime);
    $("galLightboxBackdrop")?.addEventListener("click", closeLightbox);
    $("btnGalLbPrev")?.addEventListener("click", () => {
      if (state.lbIndex > 0) openLightbox(state.lbIndex - 1);
    });
    $("btnGalLbNext")?.addEventListener("click", () => {
      if (state.lbIndex < state.items.length - 1) openLightbox(state.lbIndex + 1);
    });

    $("btnGalLbFav")?.addEventListener("click", async () => {
      const item = state.items[state.lbIndex];
      if (!item) return;
      const cardBtn = document.querySelector(`.gal-card[data-index="${state.lbIndex}"] .gal-card-fav`);
      await toggleFavorite(item, cardBtn);
    });

    $("btnGalLbFolder")?.addEventListener("click", async () => {
      const item = state.items[state.lbIndex];
      if (!item) return;
      await fetch("/api/gallery/open_folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root: item.root || state.root, path: item.path }),
      });
    });

    $("btnGalLbApply")?.addEventListener("click", () => {
      const item = state.items[state.lbIndex];
      if (!item || item.media_type === "video") return;
      closeLightbox();
      if (typeof window.loadGalleryImageIntoCockpit === "function") {
        window.loadGalleryImageIntoCockpit(item.path, item.root);
      }
    });

    $("btnGalLbToT2I")?.addEventListener("click", () => {
      const item = state.items[state.lbIndex];
      if (!item || !item.prompt) return;
      closeLightbox();
      if (typeof window.loadGalleryPromptForT2I === "function") {
        window.loadGalleryPromptForT2I(item.prompt, item.neg_prompt || "", item.additional_prompt || "");
      }
    });

    $("btnGalLbToI2I")?.addEventListener("click", async () => {
      const item = state.items[state.lbIndex];
      if (!item || item.media_type === "video") return;
      closeLightbox();
      if (typeof window.loadGalleryImageAsI2I === "function") {
        await window.loadGalleryImageAsI2I(item.url, item.name);
      }
    });

    $("btnGalLbGif")?.addEventListener("click", async () => {
      const item = state.items[state.lbIndex];
      if (!item || item.media_type === "video") return;
      try {
        const resp = await fetch(item.url);
        const blob = await resp.blob();
        const reader = new FileReader();
        reader.onload = async (e) => {
          closeLightbox();
          if (typeof window.sendImageToDiscordGif === "function") {
            await window.sendImageToDiscordGif(e.target.result);
          } else if (typeof window.switchStudioModule === "function") {
            window.switchStudioModule("gif");
          }
        };
        reader.readAsDataURL(blob);
      } catch (_) {}
    });

    $("btnGalLbVideoBtn")?.addEventListener("click", async () => {
      const item = state.items[state.lbIndex];
      if (!item || item.media_type === "video") return;
      closeLightbox();
      if (typeof window.sendImageToVideoMaker === "function") {
        await window.sendImageToVideoMaker(item.url || item.path, "quick");
      }
    });

    $("btnGalLbCleanPng")?.addEventListener("click", () => {
      const item = state.items[state.lbIndex];
      if (!item || item.media_type === "video") return;
      const rQ = encodeURIComponent(item.root || state.root);
      const pQ = encodeURIComponent(item.path);
      const a = document.createElement("a");
      a.href = `/api/gallery/clean_png?root=${rQ}&path=${pQ}`;
      a.download = "";
      document.body.appendChild(a);
      a.click();
      a.remove();
    });

    $("btnGalLbRescue")?.addEventListener("click", async () => {
      const item = state.items[state.lbIndex];
      if (!item) return;
      if (await stageOrRescuePurgatory([itemSelectionKey(item)], "rescue")) {
        closeLightbox();
        await fetchItems(false);
      }
    });

    $("btnGalLbDelete")?.addEventListener("click", async () => {
      const item = state.items[state.lbIndex];
      if (!item) return;
      const key = itemSelectionKey(item);
      const isBatch = state.selectedPaths.size > 1 && state.selectedPaths.has(key);
      const targets = isBatch ? Array.from(state.selectedPaths) : [key];
      const msg = isBatch
        ? gt("confirm_batch_purgatory", { n: targets.length })
        : gt("confirm_single_purgatory", { name: item.name });
      if (!(await galConfirm(msg))) return;
      if (await stageOrRescuePurgatory(targets, "stage")) {
        closeLightbox();
        await fetchItems(false);
      }
    });

    $("btnGalLbBurn")?.addEventListener("click", async () => {
      const item = state.items[state.lbIndex];
      if (!item) return;
      const key = itemSelectionKey(item);
      const isBatch = state.selectedPaths.size > 1 && state.selectedPaths.has(key);
      const targets = isBatch ? Array.from(state.selectedPaths) : [key];
      const msg = isBatch
        ? gt("confirm_batch_delete", { n: targets.length })
        : gt("confirm_single_delete", { name: item.name });
      if (!(await galConfirm(msg))) return;
      if (await burnItems(targets)) {
        closeLightbox();
        await fetchItems(false);
      }
    });

    $("galLbNoteInput")?.addEventListener("blur", () => saveLbNote());
    $("galLbNoteInput")?.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        saveLbNote();
      }
    });

    $("btnGalLbZoomIn")?.addEventListener("click", () => zoomLbAt(state.lbZoom * 1.35));
    $("btnGalLbZoomOut")?.addEventListener("click", () => zoomLbAt(state.lbZoom / 1.35));
    $("btnGalLbZoomFit")?.addEventListener("click", resetLbZoom);
    $("btnGalLbZoom11")?.addEventListener("click", setLbZoom11);
    $("btnGalLbPure")?.addEventListener("click", () => toggleLbPure());
    $("btnGalLbSlideshow")?.addEventListener("click", () => toggleLbSlideshow());
    const galSecInp = $("inpGalSlideshowSec");
    if (galSecInp) {
      if (typeof window.getSlideshowIntervalMs === "function") {
        galSecInp.value = String(window.getSlideshowIntervalMs() / 1000);
      }
      galSecInp.addEventListener("change", () => {
        if (typeof window.setSlideshowIntervalSec === "function") {
          window.setSlideshowIntervalSec(galSecInp.value);
        }
        if (lbSlideshowTimer) {
          toggleLbSlideshow(true);
        }
      });
      galSecInp.addEventListener("click", (e) => e.stopPropagation());
    }
    $("btnGalLbFilmstrip")?.addEventListener("click", () => {
      state.lbFilmstrip = !state.lbFilmstrip;
      renderLbFilmstrip();
    });

    const stage = $("galLightboxStage");
    const canvas = $("galLbCanvas");
    stage?.addEventListener("wheel", (e) => {
      const item = state.items[state.lbIndex];
      if (!item || item.media_type === "video") return;
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
      zoomLbAt(state.lbZoom * factor, e.clientX, e.clientY);
    }, { passive: false });

    canvas?.addEventListener("dblclick", (e) => {
      const item = state.items[state.lbIndex];
      if (!item || item.media_type === "video") return;
      if (state.lbZoom > 1.05) resetLbZoom();
      else zoomLbAt(2.5, e.clientX, e.clientY);
    });

    canvas?.addEventListener("mousedown", (e) => {
      if (e.button !== 0 || state.lbZoom <= 1.01) return;
      state.lbPanning = true;
      state.lbPanStartX = e.clientX - state.lbPanX;
      state.lbPanStartY = e.clientY - state.lbPanY;
      canvas.classList.add("is-panning");
      e.preventDefault();
    });

    window.addEventListener("mousemove", (e) => {
      if (!state.lbPanning) return;
      state.lbPanX = e.clientX - state.lbPanStartX;
      state.lbPanY = e.clientY - state.lbPanStartY;
      applyLbTransform();
    });

    window.addEventListener("mouseup", () => {
      if (!state.lbPanning) return;
      state.lbPanning = false;
      $("galLbCanvas")?.classList.remove("is-panning");
    });

    document.addEventListener("keydown", async (e) => {
      const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : "";
      if (tag === "input" || tag === "textarea" || tag === "select") return;

      const scModal = $("galShortcutsModal");
      if (scModal && scModal.style.display !== "none") {
        if (e.key === "Escape") closeShortcutsModal();
        return;
      }

      const lb = $("galLightbox");
      if (lb && !lb.hidden) {
        if (e.key === "Escape") {
          if (state.lbPure) toggleLbPure(false);
          else closeLightbox();
        } else if (e.key === "ArrowLeft" && state.lbIndex > 0) {
          openLightbox(state.lbIndex - 1);
        } else if (e.key === "ArrowRight" && state.lbIndex < state.items.length - 1) {
          openLightbox(state.lbIndex + 1);
        } else if (e.key === "0") {
          resetLbZoom();
        } else if (e.key === "1") {
          setLbZoom11();
        } else if (e.key === "+" || e.key === "=") {
          zoomLbAt(state.lbZoom * 1.35);
        } else if (e.key === "-") {
          zoomLbAt(state.lbZoom / 1.35);
        } else if (e.key === "h" || e.key === "H") {
          toggleLbPure();
        } else if (e.key === "t" || e.key === "T") {
          state.lbFilmstrip = !state.lbFilmstrip;
          renderLbFilmstrip();
        } else if (e.key === "s" || e.key === "S") {
          toggleLbSlideshow();
        } else if (e.key === "x" || e.key === "X" || e.key === "Delete") {
          const item = state.items[state.lbIndex];
          if (!item) return;
          if (e.shiftKey) {
            if (await galConfirm(gt("confirm_single_delete", { name: item.name }))) {
              if (await burnItems([item.path])) {
                closeLightbox();
                await fetchItems(false);
              }
            }
          } else {
            const act = item.purgatory ? "rescue" : "stage";
            if (act === "stage" && !(await galConfirm(gt("confirm_single_purgatory", { name: item.name })))) return;
            if (await stageOrRescuePurgatory([itemSelectionKey(item)], act)) {
              closeLightbox();
              await fetchItems(false);
            }
          }
        }
        return;
      }

      // Gallery grid shortcuts when gallery view is visible and items selected
      const galView = $("moduleGalleryView");
      if (galView && galView.style.display !== "none" && state.selectedPaths.size > 0) {
        if (e.key === "x" || e.key === "X" || e.key === "Delete") {
          const paths = Array.from(state.selectedPaths);
          if (e.shiftKey) {
            if (await galConfirm(gt("confirm_batch_delete", { n: paths.length }))) {
              if (await burnItems(paths)) await fetchItems(false);
            }
          } else {
            const act = state.purgatoryOnly ? "rescue" : "stage";
            if (act === "stage" && !(await galConfirm(gt("confirm_batch_purgatory", { n: paths.length })))) return;
            if (await stageOrRescuePurgatory(paths, act)) await fetchItems(false);
          }
        }
      }
    });
  }

  function loadLayoutSettings() {
    try {
      const saved = JSON.parse(localStorage.getItem("tAStudio.galleryLayout") || "null");
      if (saved && typeof saved === "object") {
        state.layout = { ...DEFAULT_LAYOUT, ...saved };
      }
    } catch (_) {}
    setViewMode(state.layout.mode || "masonry", false);
    applyLayoutToDOM(false);
  }

  function applyLayoutToDOM(persist = false) {
    const view = $("moduleGalleryView");
    const l = state.layout;
    if (view) {
      view.style.setProperty("--gal-cols", String(l.cols));
      view.style.setProperty("--gal-width", `${l.width}%`);
      view.style.setProperty("--gal-gap", `${l.gap}px`);
      view.style.setProperty("--gal-radius", `${l.radius}px`);
    }
    if ($("rngGalCols")) $("rngGalCols").value = String(l.cols);
    if ($("valGalCols")) $("valGalCols").textContent = String(l.cols);
    if ($("rngGalWidth")) $("rngGalWidth").value = String(l.width);
    if ($("valGalWidth")) $("valGalWidth").textContent = `${l.width}%`;
    if ($("rngGalGap")) $("rngGalGap").value = String(l.gap);
    if ($("valGalGap")) $("valGalGap").textContent = `${l.gap}px`;
    if ($("rngGalRadius")) $("rngGalRadius").value = String(l.radius);
    if ($("valGalRadius")) $("valGalRadius").textContent = `${l.radius}px`;
    if ($("chkGalHoverInfo")) $("chkGalHoverInfo").checked = !!l.hoverInfo;
    const effect = l.lbEffect || "fadein";
    const dur = Math.max(100, Math.min(1200, parseInt(l.lbEffectDuration, 10) || 300));
    if ($("selGalLbEffect")) $("selGalLbEffect").value = effect;
    if ($("rngGalLbEffectDuration")) $("rngGalLbEffectDuration").value = String(dur);
    if ($("valGalLbEffectDuration")) $("valGalLbEffectDuration").textContent = `${dur}ms`;
    if ($("galLbEffectDurationWrap")) $("galLbEffectDurationWrap").hidden = effect === "none";
    if ($("galLightbox")) $("galLightbox").style.setProperty("--gal-lb-fx-duration", `${dur}ms`);
    if ($("galGrid")) $("galGrid").classList.toggle("hide-hover-info", !l.hoverInfo);

    const sidebar = $("galTuningSidebar");
    const toggleBtn = $("btnGalToggleTuning");
    if (sidebar) sidebar.hidden = !l.tuningOpen;
    if (toggleBtn) toggleBtn.classList.toggle("active", !!l.tuningOpen);

    if (persist) {
      try {
        localStorage.setItem("tAStudio.galleryLayout", JSON.stringify(l));
      } catch (_) {}
    }
  }

  function setViewMode(mode, persist = true) {
    const valid = mode === "grid" || mode === "rows" ? mode : "masonry";
    state.mode = valid;
    state.layout.mode = valid;
    const grid = $("galGrid");
    if (grid) {
      grid.classList.toggle("mode-masonry", valid === "masonry");
      grid.classList.toggle("mode-grid", valid === "grid");
      grid.classList.toggle("mode-rows", valid === "rows");
    }
    $("btnGalModeMasonry")?.classList.toggle("active", valid === "masonry");
    $("btnGalModeGrid")?.classList.toggle("active", valid === "grid");
    $("btnGalModeRows")?.classList.toggle("active", valid === "rows");
    if (persist) {
      try {
        localStorage.setItem("tAStudio.galleryLayout", JSON.stringify(state.layout));
      } catch (_) {}
    }
    if (state.items.length > 0) {
      renderGrid(false, state.items);
    }
  }

  function initGallery() {
    if (!state.initialized) {
      state.initialized = true;
      loadLayoutSettings();
      loadFilterSettings();
      bindEvents();
    }
    applyGalleryLanguage();
    fetchItems(false);
  }

  window.addEventListener("studio-language-changed", () => applyGalleryLanguage());

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => applyGalleryLanguage());
  } else {
    applyGalleryLanguage();
  }

  window.addEventListener("studio-module-changed", (e) => {
    if (e.detail?.module === "gallery") {
      initGallery();
    }
  });
})();
