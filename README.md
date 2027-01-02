🌐 **Language:** **English** | [Deutsch](README.de.md)

# thomo.ART StudioCockpit (v5.29 - FLEXMOD Edition)

An all-in-one Windows desktop & web studio for AI image generation, media management, animated Discord GIFs, AI video production, and AI music creation — powered by **ComfyUI** and **TA-FLEXMOD-LLM** in the signature **thomo.ART** Studio UI design.

![thomo.ART StudioCockpit — Integrated Studio Modules Showcase](assets/hero-showcase.gif)

> **💬 Feedback & Community:** Have an idea, question, or bug report? Join **[GitHub Discussions](https://github.com/tmode-1960/TA-StudioCockpit/discussions)** or open an **[Issue](https://github.com/tmode-1960/TA-StudioCockpit/issues/new/choose)** — StudioCockpit is actively developed and early user feedback directly shapes new features!

---

## 🧩 Integrated Studio Modules

### 🎨 Image Studio
* **Model & LoRA Hub:** Select model presets (*ZImage*, *Qwen-Image 2.1*, *Krea2-Turbo*, *FLUX3-Klein*, *MOSS-Image*, *FLUX1-DEV-FP8*, *Minimax H3 Image*, etc.) with quick-access favorite pills, native themed Model & Sampler Preset Editors with drag-and-drop reordering, plus an integrated LoRA stack with live strength sliders and automatic trigger-word detection.
* **AI Prompt Engine (3-Way):** Switch between `🚫 Manual`, `✨ T2I Booster`, and `🖼️ I2I Analysis` (Vision-LLM + image upload) across `positive`, `additional`, and `negative` prompt channels using local LLMs (LM Studio, Ollama) or optional cloud providers (Gemini, OpenAI, OpenRouter, Groq).
* **Prompt Hub (`🎲 Prompts` & `🎨 Styles`, `🧩 Builder`, `🪄 Extract`, `✨ AI Pick`, `📚 / 🎨 Library`, `💾 Save`, `↺ Default`):** Roll subjects from **Database** (435+ curated prompts), offline **Wildcards**, or **AI (LLM)**, assemble structured prompts in the **Modular Prompt Builder** (`AND`/`OR`/`NOT` tag rules & **AI Extract** from text/images), get **AI Style Pick** suggestions, and load or blend up to 4 visual styles via the **Style Mixer** (`➕ Mix` with `0.4×–1.4×` weights, deterministic **🔗 Combine**, or LLM-powered **✨ AI Mix** with negative-prompt deduplication) from 274 built-in **Fooocus Styles** (GPL-3.0, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)) — with optional `Auto`-roll on generation, 1-click `↺ Default` reset, favorites, custom JSON packs, and JSON/CSV/TXT import & export.
* **Sampling, Upscaling & Overlays:** 1-click sampler & aspect-ratio presets (`16:9`, `1:1`, `9:16`, `4:3`, `21:9`), AI upscaling, sharpening, background removal, signature/text overlays with auto-contrast font color, and before/after comparison.
* **Studio Viewer & Session Filmstrip:** Review generations with 1-click actions (*Reuse Seed*, *Apply All Parameters*, *Send to DiscordGIF*, *Send to VideoMaker*).

![Image Studio — Model Presets, Prompt Hub & Live Preview](assets/Modul-Image-2.jpg)

<details>
<summary>Technical details & tabs (Image Studio)</summary>

* **ComfyUI / FLEXMOD Nodes ([TA-ComfyUI-Nodes-Pack](https://github.com/tmode-1960/TA-ComfyUI-Nodes-Pack)):** Powered by `TAModelPreset`, `TASamplerPreset`, `TASmartLLM`, `TAPromptHub`, `TAPromptController`, `TASeedVR2Gate`, and `TAFastLaplacianSharpen`.
* **Opt-In Plato's Keys:** Supports `PlatosKeyPatchCLIP` (`ComfyUI-H3-Text-Encoders`) and `ComfyUI-PlatoKeys` with ComfyUI key discovery, encoder compatibility checks, and a built-in Hugging Face `.safetensors` key downloader.
* **Right-Panel Tabs:** Organized into **Sampling** (seed mode, sampler presets, dimensions), **Upscale & FX** (SeedVR2, sharpening & film grain), **Export** (lossless PNG, **🏷️ Civitai Export** with A1111 `parameters` & AutoV2 hashing, plus output options), and **Signature** (signature & text overlays).
* **Security:** Cloud LLM API keys are stored encrypted via Windows DPAPI (`CryptProtectData`).

</details>

### ✏️ Image Edit
* **Multi-Image Input (Up to 4 Images):** Upload or drag-and-drop 1 required base image plus up to 3 optional reference images (`PNG`, `JPG`, `WEBP`) for targeted edits and multi-image composition.
* **Natural-Language Edit Instructions & Presets:** Describe the desired changes in plain text under **Edit Instruction** with an optional **Negative Prompt** to exclude unwanted elements. Save, reload, **Import & Export** (JSON incl. preview images) reusable positive + negative prompt pairs via **Library** and **Save** (stored separately from Image Studio Styles).
* **Result Viewer & Session Gallery:** Inspect generated edits in the main **Result** viewport with a collapsible bottom session gallery, **Reload**, **Clear Gallery**, and 1-click **Show in Folder**.

![Image Edit — Multi-Image Input, Edit Instructions & Result Viewer](assets/Modul-Image-Edit-1.jpg)

<details>
<summary>Technical details (Image Edit)</summary>

* **Workflow & Backends:** Runs dedicated ComfyUI image-editing workflows with 1–4 image inputs and instruction-driven conditioning.
* **Quick Access:** Supports drag-and-drop or file browser selection per image slot and stores outputs directly in your configured output directory.

</details>

### 🖼️ Gallery
* **Fast Multi-Root Indexer:** Browse local images and videos (`.png`, `.jpg`, `.webp`, `.mp4`, `.webm`, `.mov`) across multiple persisted root folders with a persistent JPEG/FFmpeg thumbnail cache and infinite scroll auto-loading.
* **Flexible Views & Organization:** Switch between **Masonry**, **1:1 Grid**, and **Explorer Rows** with live layout tuning, custom user folders, favorites, search/filtering, and a personal-notes filter.
* **Lightbox Inspector & 1-Click Reuse:** Inspect zoomable media with a bottom filmstrip, personal notes, and embedded generation metadata — and jump straight back into **Image Studio** via **Reload Parameters**, **Prompt to T2I**, or **Use as I2I**, or hand off directly to **DiscordGIF** / **VideoMaker**.
* **Batch Actions & Safe Delete:** Multi-select items to move, copy, stage in **Purgatory** (with 1-click rescue), or permanently delete (with themed confirmation modal) plus a built-in keyboard shortcuts modal.

![Gallery — Multi-Root Media Indexer & Layout Controls](assets/Modul-Gallery-2.jpg)

![Gallery — Full-Viewport Lightbox, Workflow Inspector & File/Format Chips](assets/Modul-Gallery-3.jpg)

<details>
<summary>Metadata & workflow details (Gallery)</summary>

* **Metadata Extraction:** Resolves wired text nodes, `UnetLoaderGGUF` checkpoints, and LLM/I2I sidecar prompts directly from generated files.
* **Pure View & Zoom:** Supports 1:1 pixel zoom, fit-to-screen, and distraction-free pure mode in the Lightbox.

</details>

### 👾 DiscordGIF
* **Local Library & Tenor Search:** Manage your local animated GIF collection, browse category pills, organize favorites, and search/download GIFs directly from Tenor.
* **AI Image-to-GIF:** Animate any uploaded image — or an image sent directly from **Image Studio** or **Gallery** — using ComfyUI animation workflows.
* **Discord Quick-Paste (`Alt+G`):** Send or copy GIFs straight into Discord via Win32 clipboard/file-drop integration with optional auto-paste and a configurable global hotkey.

![DiscordGIF — Local GIF Collection & Discord Quick-Paste](assets/Modul-DiscordGIF-1.jpg)

<details>
<summary>Workflow & configuration details (DiscordGIF)</summary>

* **Direct Cross-Module Handoff:** Both the Image Studio viewer and Gallery Lightbox include a 1-click *Send to DiscordGIF* action that preloads the image into the AI GIF generator.
* **Custom GIF Folder:** Configure and rescan any local folder as your active GIF collection.

</details>

### 🎬 VideoMaker
* **Complete MiniMax H3 / Wan 2.2 Suite:** Integrated 7-tab ComfyUI video production workspace directly inside StudioCockpit:
  * **Storyboard & Director:** Multi-shot sequences with FL2V continuity (`from_prev`) and an integrated AI Storyboard Assistant.
  * **Quick Clip, Morph & Transform, Long Clip:** Fast single takes, frame-to-frame morphing, and extended multi-segment clips (with optional **BExplains RefPacks** for reusable VAE-cached character, outfit, location, and style references).
  * **Lipsync & Avatar Studio:** Audio-driven portrait animation (MiniMax H3 + Wav2Vec2) with optional Demucs vocal isolation and captions.
  * **Player & FFmpeg Stitcher:** Combine scenes, apply bundled film LUTs (`.cube`), add auto-matched soundscapes, and upscale Eco renders to 1080p.
  * **Models:** Pre-flight checkpoint verification, disk-space checks, and a resumable multi-part downloader.
* **Project & Cross-Module Handoff:** Save/load entire video projects and send images straight from **Image Studio** or **Gallery** into VideoMaker.

![VideoMaker — Storyboard Director, Quick Clip & Lipsync Studio](assets/Modul-VideoMaker-1.png)

<details>
<summary>Hardware & setup details (VideoMaker)</summary>

* **Hardware Profiles & Turbo Mode:** Adapts resolution/preset defaults to your GPU profile and tracks live ComfyUI render progress with cancel support.
* **Extensions & ComfyUI Control:** Built-in extension status check, installer, and ComfyUI restart trigger (including optional `BExplains RefPacks` + `MiniMax H3 RefPacks`, reusing existing H3 weights with no extra AI model downloads).

</details>

### 🎵 MusicMaker
* **AI Song Generation (`YuE2-Song` & `MiniMax Music 3`):** Create full songs with selectable `YuE2` or `MiniMax Music 3` (Plenio 2.0) engines from style prompts, **Lyrics & Song Sheet** structures, and Plenio templates, complete with generated cover artwork and a persistent **History** tab.
* **Mastering, Refine & Voice Swap:** Optional 48 kHz audio refinement (`Refine`) and custom voice conversion (**RVC**) via a local Applio backend with selectable voice models.
* **Subtitles & Translation:** Automatic `.srt` lyric alignment via `faster-whisper`, bidirectional **EN ↔ DE** `.srt` translation, and DaVinci Resolve-ready subtitle export.
* **Integrated Player, Results & Models:** Preview tracks with synchronized lyrics in the **Player** tab, download audio, cover artwork, and `.srt` files from **Results**, and verify or download weights in **Models & Status**.

![MusicMaker — AI Song Generation, Lyrics & Song Sheet](assets/Modul-MusicMaker-1.png)

<details>
<summary>Tab structure & audio backends (MusicMaker)</summary>

* **6 Tabs:** **Lyrics & Sheet**, **Mastering & Refine**, **Player**, **Results**, **History**, and **Models & Status** (ComfyUI model readiness check & 1-click Hugging Face downloader).
* **Optional RVC Setup:** Configure a custom voice models directory (or use the Applio default) in MusicMaker settings; includes a reference voice-recording guide (`Stimmaufnahme-Vorlage-RVC.pdf`).
* **Antigravity Skills (`.exe` & Repo):** Repo users get both `studio-cockpit` (all 4 modules + cross-module pipelines) and `music-maker` automatically from `.agents/skills/`. Standalone `.exe` / release-ZIP users can copy `antigravity\skills\*` into `%USERPROFILE%\.gemini\config\skills\` (requires Python 3 and a running Studio Cockpit on port `8095`) to control Image Studio, VideoMaker, MusicMaker, and DiscordGIF directly from Antigravity.

</details>

---

## ⚙️ Platform & Desktop Features
* **Native Desktop App (`pywebview` / Edge WebView2):** Runs as a standalone Windows app (`StudioCockpit.exe`) or in any browser via `--browser` on port `8095`.
* **Themes & Localization:** Multiple dark/light studio themes + accent colors, bilingual UI (**Deutsch / English**), and persisted active module across restarts.
* **Hardware & ComfyUI Control:** Live GPU/VRAM monitoring, ComfyUI launcher, **Restart ComfyUI** control & status indicator (port `8188`), optional **Extra Models & LoRAs Folder**, and built-in GitHub release updater with formatted HTML release notes.

---

## 📋 Requirements & Setup

> **GPU Compatibility:** **NVIDIA RTX GPUs (CUDA)** are recommended for full feature support (including `SageAttention`, `Kitchen INT8`, `SeedVR2`, and **VideoMaker** / **MusicMaker**). **AMD GPUs** are supported via ComfyUI (best under **WSL2 + ROCm**, or Windows ZLUDA/DirectML) — in **Image Studio**, switch **Fine-Tuning & Finish → Attention Engine** to **Standard** and disable **Kitchen INT8**; CUDA-specific optimizations and some Video/Audio nodes may be unavailable or limited.

### Option A: Standalone Windows Release (`StudioCockpit.exe`)
1. Download the latest `tA-Studio-Cockpit_vX.XX_win64.zip` from [GitHub Releases](https://github.com/tmode-1960/TA-StudioCockpit/releases) and extract it.
2. Start **ComfyUI** (`http://127.0.0.1:8188`) — or configure the ComfyUI launcher inside StudioCockpit.
3. Run **`StudioCockpit.exe`** (or **`start.bat`** when running from source). The desktop window opens automatically (browser fallback: `http://127.0.0.1:8095`).

> **Note on Windows SmartScreen:** `StudioCockpit.exe` is unsigned, so Windows may show an *"Unknown publisher"* prompt on first launch — click *More info → Run anyway*.

<details>
<summary>Check SHA-256 in PowerShell</summary>

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath ".\tA-Studio-Cockpit_vX.XX_win64.zip"
```

Compare the output hash with the corresponding `.sha256` file attached to the release on [GitHub Releases](https://github.com/tmode-1960/TA-StudioCockpit/releases). The built-in auto-updater also verifies `.sha256` checksums automatically when present.

</details>

### Option B: Running from Python Source
1. Python **3.11+** (Windows) and Git.
2. Clone the repository:
   ```bash
   git clone https://github.com/tmode-1960/TA-StudioCockpit.git
   cd TA-StudioCockpit
   ```
3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the app:
   ```bash
   python server.py
   ```
   Use `python server.py --browser` to open in your default web browser instead of the desktop window.

### Required External Backends & ComfyUI Nodes
* **ComfyUI (`http://127.0.0.1:8188`):** Required backend for **Image Studio**, **VideoMaker**, **MusicMaker**, and **DiscordGIF** (AI Image-to-GIF; local GIF library, Tenor search, and Quick-Paste work standalone).
* **Image Studio Core Nodes ([TA-ComfyUI-Nodes-Pack](https://github.com/tmode-1960/TA-ComfyUI-Nodes-Pack)):** **Required** for image generation in **Image Studio** (`TA-FLEXMOD-LLM` & `TA-*` nodes in ComfyUI `custom_nodes`).
* **Module-Specific ComfyUI Nodes:** Required only when using those modules — e.g., MiniMax H3 / Wan 2.2 / VHS (for **VideoMaker**), `SeedVR2` / background-removal (for **Upscale & FX** / **BG-Remover**), or `YuE2` (for **MusicMaker**).

### Optional External Tools & Backends
* **FFmpeg (`ffmpeg` / `ffprobe` in `PATH`):** Required for video stitching, LUT grading, GIF compilation, and gallery video thumbnails.
* **LM Studio / Ollama:** Optional local LLM backends for prompt boosting and I2I image analysis.
* **Applio (RVC):** Optional local installation for voice conversion in MusicMaker.
* **BExplains RefPacks (`ComfyUI-RefPacks` + `ComfyUI-MiniMax-H3-RefPacks`):** Optional extensions for reusable VAE-cached reference packs in **VideoMaker** (installable from the Extensions tab; no extra AI model weights required).

---

## 🛡️ Safe Updates & Private Data (`data/`)
* **In-App Auto-Updater:** StudioCockpit checks GitHub Releases automatically, displays formatted release notes, verifies the matching `.sha256` checksum when present, and updates safely without touching `data/`.
* **Manual / Git Updates:** Replacing `StudioCockpit.exe` from a new release ZIP (or running `git pull --ff-only` when running from Python source) preserves all settings and personal libraries.

Everything personal is stored strictly inside the gitignored `data/` folder:
* `data/config.json` — ComfyUI paths, encrypted API keys, and UI/module settings
* `data/gallery_cache/` — Non-destructive gallery index, thumbnails, favorites, Purgatory, notes, and mounted folder roots
* `data/user_prompts.json` & `data/user_styles.json` — Personal prompts, favorites, and custom styles
* `data/gif_config.json` & `data/gif_library.json` — DiscordGIF settings and saved GIF collection
* `data/webview/` — Desktop WebView profile and window state

Nothing is written into your media directories unless you explicitly trigger an action (moving, copying, deleting, or exporting watermarked copies).

---

## 🔒 Security Notes
* **Local-only by default:** StudioCockpit binds to `127.0.0.1:8095` and validates `Host` and `Origin` / `Sec-Fetch-Site` headers to protect against DNS rebinding and cross-site requests.
* **Encrypted API keys:** Cloud LLM API keys are encrypted at rest via Windows DPAPI (`CryptProtectData`) and never sent unmasked to the browser.
* **Network exposure (`--host 0.0.0.0`):** StudioCockpit currently has **no built-in user authentication**. Do **not** expose `--host 0.0.0.0` on untrusted or public networks.

---

## 📝 Recent Changes (Changelog)

* **v5.29:**
  * **VideoMaker / RefPacks — Virtual Groups for Organizing Saved RefPacks (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/style.css`):** Added virtual groups stored in `models/refpacks/refpack_groups.json` (no `.safetensors` files are moved, keeping existing project references intact) with collapsible group sections, rename/delete/assign controls, optional group assignment on creation, and `<optgroup>` grouping in Storyboard, Quick, and Long dropdowns.

* **v5.28:**
  * **VideoMaker / H3 Scene Manager — `Ctrl+Click` Multi-Select & Flexible Scene List Input (`web/index.html`, `web/video_module.js`):** Replaced the `From`/`to` fields in the compact Scene Selection bar with a single input (`#vm_scRangeInput`, supporting `3`, `1-3`, `1,5,9`, or `1, 3-5, 9` plus `Enter` to apply), and added **`Ctrl+Click` / `Cmd+Click`** multi-selection on H3 Scene Manager tiles (highlighted in violet) wired directly into Pass 2 **Finalize** (`Selected (N)`).

* **v5.27:**
  * **UI — Customizable Card Layout in MusicMaker & Models/Nodes (`web/music/index.html`, `web/music/style.css`, `web/music/app.js`, `web/style.css`, `web/app.js`):** Extended the global **🔒/🔓** layout toggle to **MusicMaker** (reorderable left-column cards + **`📌`** sticky pin on `#sheetBox .actions-wrap` via `postMessage`) and **Models & Nodes** (dynamic per-tab `.mm-card` reordering across `image`, `image-edit`, `video`, `music`, `nodes`).

* **v5.26:**
  * **UI — Global Customizable Card Layout & Sticky Render/Generate Bars (`web/index.html`, `web/style.css`, `web/app.js`):** Extended the **🔒/🔓** layout toggle and edit bar from Image Studio to **Image Edit** (cross-column + sticky Generate), **DiscordGIF** (reorderable sidebar cards), and **VideoMaker** (reorderable left-column cards + synchronized **`📌`** sticky pins on all 5 tab Render/Cancel bars), with independent per-module `localStorage` persistence and active-module reset.

* **v5.25:**
  * **Image Studio — Customizable Card Layout & Sticky Generate/Cancel Bar (`web/index.html`, `web/style.css`, `web/app.js`):** Added a compact icon-only **🔒/🔓** layout toggle in the header (Image module only) with an edit bar (**↺ Default Layout** / **✓ Done**), dedicated `⋮⋮` drag handles to freely reorder all 7 cards and the Generate/Cancel block within and across columns, an optional **`📌`** sticky pin for Generate/Cancel (great for `1680×1050` screens), and `localStorage` persistence (`tAStudio.imageLayout`, DE/EN).

<details>
<summary>Older releases (v1.21 – v5.24)</summary>

* **v5.24:**
  * **Gallery / Library — Natural Alphabetical Folder Sorting (`modules/gallery_indexer.py`, `web/gallery_module.js`):** Sorts mounted root folders in the Library dropdown naturally and case-insensitively by name (e.g. `2025`, `2026`, `Musik`, `Videos`) while keeping **All Folders** and the primary ComfyUI Output folder pinned at the top.

* **v5.23:**
  * **Bugfix — Fix H3 Audio-Latent Auto-Align Retry Staging (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):** Replaced the invalid `_stage_latent_to_comfy_input()` call in `render_h3_scene_draft()` with `self.stage_latent_to_comfy(..., configured_comfy_dir=configured_comfy_dir)` and added end-to-end test `test_render_h3_scene_draft_retries_with_aligned_audio_latent`.

* **v5.22:**
  * **Bugfix — Auto-Align H3 Audio Latent Mismatch (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):** Automatically trims or edge-pads a temporary copy of `predecessor_audio_latent` and retries once when `MiniMaxH3GuidedContinuationWindow` reports a small temporal length mismatch (e.g. `got 859` instead of `858` for `515` frames), including for already-saved predecessor scenes.

* **v5.21:**
  * **VideoMaker — SeedVR2 Performance, `H3 Causal` Upsampler & Optional `ReCaVSR` (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `web/models_module.js`, `web/video_module.js`):** Added VRAM-aware SeedVR2 batching + **`SeedVR2 (from Latent)`** finalize mode, optional `H3-Causal-Upsampler` and `ReCaVSR` integrations, Pass-2 `latent_upscaler_engine` selector, and H3 Scene Manager finalize/Models Hub fixes.

* **v5.20:**
  * **UI — Compact Topbar Buttons (`web/index.html`, `web/app.js`):** Shortened header button labels (DE & EN) to **`✓ ComfyUI ON`** / **`⚡ ComfyUI OFF`**, **`🔄 Restart`**, and **`🔄 Reload`** (keeping descriptive tooltips) so the **`⚙️` Settings** button stays visible instead of getting clipped.
  * **VideoMaker — Storage Paths Info Modal (`ℹ️`) (`web/index.html`, `web/video_module.js`, `modules/video_maker.py`):** Added an **`ℹ️`** button beside **`Browse…`** in the H3 Scene Manager Project Folder bar that shows all live storage paths (Project Folder, Drafts & Draft Film, Finals & Final Film, AV-Latents, Metadata) with a **📂 Open** button for each folder (`GET /api/video/h3_scenes/paths`, `POST /api/video/h3_scenes/open_path`).

* **v5.19:**
  * **UI — Smoother UI Zoom Slider (`web/index.html`, `web/app.js`):** Changed `#inpZoomRange` to `step="1"` and now only previews the percentage while dragging (applying `style.zoom` on release) so the slider no longer shifts or jumps under the cursor.

* **v5.18:**
  * **Bugfix — Defer Startup Video Model Check Until ComfyUI Is Online (`web/video_module.js`, `modules/video_comfy.py`):** Only run the automatic startup `checkModels(true)` prompt once ComfyUI is actually online (no false missing-models / download modal when launching StudioCockpit before ComfyUI), and extend `_get_all_model_search_roots()` to convert WSL paths and parse explicit per-category subkeys in `extra_model_paths.yaml`.

* **v5.17:**
  * **Bugfix — Fix `MiniMaxH3LatentTailGuide` Opening-Guide Conflict (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):** Drops conflicting `first_frame` opening guides in `build_h3_scene_continuation_workflow()` when `latent_tail_guide` owns the overlap (both `MiniMaxH3ImageToVideo.first_frame` in I2V mode and `MiniMaxH3AddGuide` at `frame_idx=0` for RefPacks), while preserving `ref_images.*` in `reference` mode.

* **v5.16:**
  * **UI — Direct UI Zoom Control (`web/index.html`, `web/style.css`, `web/app.js`):** Added a compact `100%` zoom badge with popover slider (`70%–150%`, `−` / `+`, **Reset**, double-click to reset) in the topbar next to the Theme picker, plus global `Ctrl + / − / 0` (`±10%` / reset) and `Ctrl + mouse wheel` (`±5%`) shortcuts persisted in `localStorage` (`ta_ui_zoom`) with DE/EN tooltips and toast feedback.

* **v5.15:**
  * **Bugfix — Automatic `PDD Acc` Trunk-Mismatch Retry (`modules/video_comfy.py`, `tests/test_h3_twopass.py`):** Added `prefer_family` (`fl2va` / `ref2va`) to `resolve_obvpm_pdd_acc()` and `_execute_with_pdd_acc_retry()` in `render_h3_twopass_draft()` and `render_h3_scene_draft()` to automatically swap to the matching `PDD-Acc` file and retry once if ComfyUI reports a trunk mismatch.

* **v5.14:**
  * **VideoMaker — Fix H3 Finalize Validation Error (`modules/video_comfy.py`):** Only remove `tp_concat_av` in the chunked Pass-2 path when `tp_add_guide_audio` is not present, fixing ComfyUI validation errors (`'tp_concat_av'`) during finalize with an audio reference.

* **v5.13:**
  * **VideoMaker — Auto-Reconnect Active H3 Scene Chain Render (`web/video_module.js`):** Added `_resumeH3SceneChainJobIfRunning()` so after a WebView2 crash, reload, or tab switch the UI automatically re-attaches to running `h3sc_draft` / `h3sc_finalize` jobs from `/api/video/jobs/active` (restoring status text, button progress, active scene card highlight, and live take refreshes via `h3sc_rev`).

* **v5.12:**
  * **VideoMaker — RefPack Thumbnail Previews & On-Demand VAE Decode (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/style.css`):** Saves automatic `.preview.jpg` sidecar thumbnails (single image or aspect-ratio-preserving contact sheet) for new RefPacks inside `models/refpacks/`, keeps them synced on **Rename** and **Delete**, displays `44×44 px` thumbnails with a click-to-enlarge **Lightbox** (including an inline **Regenerate** button and `no-cache` preview headers) in the expanded **Saved RefPacks** list, and adds on-demand preview generation (`BExplainsInspectRefPacks` + H3 VAE) per item or in batch for existing packs.

* **v5.11:**
  * **VideoMaker — Stable `.tav.json` Save Filename & RefPack Rename (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`):** Loaded projects now overwrite their existing `.tav.json` filename (new projects save without a changing date suffix). Added `rename_refpack()`, `POST /api/video/refpacks/rename`, and a `✏️` rename button in the RefPacks Manager that safely renames `.safetensors` files on disk, shows the new name immediately without restarting ComfyUI, and updates active references in open tabs and scenes.

* **v5.10:**
  * **VideoMaker — Move Whisper Timeline Button to Master Audio Card (`web/index.html`, `web/video_module.js`):** Moved the **`🎙 Timeline aus Audio` / `🎙 Timeline from Audio`** button into the **Master Audio** card directly beside **Choose audio** (removing the duplicate below the lyrics textarea). Clicking it automatically opens the H3 Scene Manager panel, scrolls smoothly to the timeline status/preview, and runs local `faster-whisper` analysis.

* **v5.09:**

* **v5.08:**
  * **VideoMaker — Fix 1-Sample Audio-Latent Rounding Mismatch (`modules/video_maker.py`):** Added a `+5 ms` safety margin (`(_expected_aud_steps / 40.0) + 0.005`) to H3 Scene Manager audio slicing so FFmpeg/float rounding no longer causes `VAEEncodeAudio` to floor 1 step short and crash `MiniMaxH3GuidedContinuationWindow`.

* **v5.07:**
  * **VideoMaker — Smart RefPack Filtering & Per-Role Tag Renumbering (`modules/video_comfy.py`, `modules/video_maker.py`):** Added `filter_and_renumber_refpacks_for_prompt()` so each scene passes only the RefPacks actually referenced in its prompt and internally renumbers matched tags `1..k` per role (preventing duplicate/wrong characters and saving VRAM while keeping multi-character scenes intact).

* **v5.06:**
  * **VideoMaker — Auto-Height H3 Scene Manager Grid (`web/index.html`):** Changed `#vm_h3ScListBox` from fixed `height:256px; max-height:900px; overflow-y:auto;` to `height:auto; overflow-y:visible;` so all scenes in longer music videos are visible by default without manual vertical resizing.

* **v5.05:**
  * **VideoMaker — Fix RefPack Filtering for Higher Role Indices (`modules/video_comfy.py`):** Updated `filter_refpacks_for_prompt()` so that when a higher role index such as `<Character 2>` or `<Item 2>` is referenced without `<Character 1>` / `<Item 1>`, earlier entries of the same role bucket are kept in order instead of being dropped.

* **v5.03:**
  * **VideoMaker — H3 Scene Manager Reroll Queue (`web/index.html`, `web/video_module.js`):** Added a compact queue bar (`#vm_h3ScRerollQueueWrap`) below the inline preview player (`#vm_h3ScInlinePlayerWrap`). Clicking **Reroll** on additional scenes while a job is already running queues them into `_h3ScRerollQueue` with individual remove (`×`) and **Clear** actions.

* **v5.01:**
  * **VideoMaker — Language-Aware Storyboard Titles & Inline Title Editing (`modules/video_maker.py`, `web/video_module.js`, `web/style.css`):** Updated `_build_storyboard_llm_prompt()` to request `title` and `camera` in the active app language (English or German, without a `Scene N:` prefix) while keeping `prompt` in English. Made fallback titles and template phases in `_normalize_storyboard_scenes()` / `_generate_storyboard_template()` respect `get_server_lang()`. Stripped duplicate `Scene N:` / `Szene N:` prefixes from `.scene-badge` and made scene titles editable inline (synced with the H3 Scene Manager overview).

* **v5.00:**
  * **Settings — Offline-Safe Ko-fi Support Badge (`web/index.html`, `web/style.css`, `web/app.js`):** Added a Ko-fi support button (`https://ko-fi.com/thomoart`) on the left side of the Settings modal footer next to **Save**, rendered with an inline SVG icon (offline-safe in WebView2) and DE/EN localization.

* **v4.99:**
  * **VideoMaker — Optional H3 D-Premium Two-Pass Pipeline, Sliding-Window Chunking & UI Polish (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `web/video_module.js`, `web/index.html`, `web/models_module.js`):** Added optional **D-Premium** two-pass profiles (Pass 1/2 LoRA split, audio lock, bf16 upscaler, CRF 15, `MiniMaxH3SigmaShift (12/3)`, `PDD Acc` Pass 1 support), the **H3 D-Premium** card under **Models → VideoMaker**, `> 5s` sliding-window Pass-2 chunking (`chunking_min_seconds = 3.0s` for 24 GB VRAM), RefPack vision re-encoding skip in Pass 2 (`denoise <= 0.35`), per-scene Pass-2 profile override (`Auto`/`8+3`/`8+4`/`8+5`), `-16 LUFS` audio normalization, monotonic window-aware Pass-2 progress (`Scene`/`Window`), persistent Project Folder & `localStorage` settings, last render time badge, responsive Quick/Long/Morph layouts, and DE/EN localization fixes.
  * **Docs & Credits (`README.md`, `README.de.md`):** Clarified that third-party model weights are not bundled, credited `comfyui-vrgamedevgirl` as conceptual inspiration, and removed outdated Lantern House Edition / CodexMundi credits.

* **v4.98:**
  * **Fix — Prevent HTTP 404 on Cached ComfyUI Artifact Re-Runs (`modules/video_comfy.py`):** Removed `os.remove(cand)` from `_download_comfy_artifact()` so ComfyUI execution cache hits (re-running with identical prompt/seed) can still serve their cached output files instead of failing with `HTTP Error 404: Not Found`.

* **v4.97:**
  * **Fix — Player Tab Upscale & Retake for H3 Scene Manager Custom Project Folders (`modules/video_maker.py`, `web/video_module.js`):** Added `_resolve_video_url_to_path()` to resolve `/api/video/h3_scenes/file?project=...&kind=...&name=...` (with path-traversal protection) alongside `/api/video/output/*` and full URLs in `/api/video/upscale`, `/api/video/retake`, and continuity prompt extraction. Preserved the query string for `/api/video/h3_scenes/file?...` in `btnRunPostUpscale` and `btnRunRetakeStitch` instead of stripping it with `.split("?")[0]`, fixing *"Source video not found."* when upscaling H3 **Full Video** / scenes from the **Player** tab.

* **v4.96:**
  * **Fix — Exact 40 Hz Audio Slice Rounding for H3 Scene Continuation (`modules/video_maker.py`):** Changed `slice_dur` in `_h3sc_render_draft_worker()` to `round(_h3_fr * 40 / fps) / 40.0`, fixing the 1-step off-by-one error on `.667` durations (e.g. `13 s` → `328 fr` → `got 546` instead of `547`) caused by `VAEEncodeAudio` flooring while keeping `.000` and `.333` durations exact.

* **v4.95:**
  * **Hotfix — Restore RefPacks List & Localize `Stitch Drafts` (`modules/video_comfy.py`, `web/index.html`, `web/video_module.js`):** Fixed a `v4.94` regression where filtering `list_refpacks()` strictly against `get_refpacks_dir()` could hide RefPacks located via `extra_model_paths.yaml`; `delete_refpack()` now suppresses only explicitly deleted filenames via `self._deleted_refpacks`. Renamed and localized `#vm_btnH3ScRebuildDraft` to **„Stitch Drafts“** / **„Draft-Vorschau bauen“** (label, tooltip, and toasts).

* **v4.94:**

* **v4.92:**
  * **MusicMaker — Global Progress Bar & VideoMaker-Style Inline `✕` Cancel Button (`web/music/index.html`, `web/music/style.css`, `web/music/app.js`):** Added `#mmGlobalJobBar` below the MusicMaker tab bar so active jobs remain visible on **AI Cover** and all other tabs (and disables `#btnRunCover` while running). Replaced the full-width red `Cancel` button below the bar with the compact VideoMaker-style `.vm-btn-cancel-gen` (`✕`) button placed directly beside the progress bar.

* **v4.91:**
  * **MusicMaker — Quality Presets for MiniMax Music 3 & ACE Flash (`modules/music_maker/music_service.py`, `web/music/app.js`):** Wired `PLENIO_QUALITY_PRESETS` into `_build_plenio_v2_song_fields()` so MiniMax Music 3 honors `lyrics_fidelity` (best of 2/3 takes on `high`/`ultra`) and `finish.hq_mastering` (UniverSR on `ultra`). Added `ACE_FLASH_QUALITY_PRESETS` in `_build_ace_flash_prompt()` to control `KSampler.steps` and `loop_depth` (`draft`: 12/1+1, `standard`: 20/3+2, `high`: 32/4+3, `ultra`: 48/5+4). Re-enabled `#qualityPresetField` for all Song Engines with dynamic engine-specific tooltips.

* **v4.90:**
  * **Models Manager — Add BExplains RefPacks to Models → Nodes (`server.py`):** Registered `ComfyUI-RefPacks` (`BExplainsLoadRefPack`) and `ComfyUI-MiniMax-H3-RefPacks` (`BExplainsRefPackToH3`) in `OPTIONAL_NODE_PACKS` for 1-click detection and installation directly under **Models → Nodes**.

* **v4.89:**
  * **Fix — H3 Scene Manager Audio Latent Length Mismatch (`modules/video_maker.py`):** Aligned `slice_dur` in `_h3sc_render_draft_worker()` to MiniMax H3's `17k + 5` frame grid for non-continuation scenes (while keeping `audio_cursor_sec` advancing by `duration`) and padded slices in `_slice_audio_segment()` with `-af apad=whole_dur=...`. Fixes `MiniMaxH3GuidedContinuationWindow` failing on Scene #2 with `previous_av_latent audio temporal length must be 603 for 362 frames, got 600` for non-8s durations (e.g., `5s`, `10s`, `15s`) with Master Audio enabled.

* **v4.88:**
  * **Fix — Always Refresh Sidebar `PDD Acc` & Temporal De-Smear Availability (`web/video_module.js`):** Always calls `refreshObvpmStatus()` on startup, on language change, and when ComfyUI transitions online in `pollStatus()` (instead of only when OBVPM is checked), fixing `Turbo (8 Steps — PDD Acc)` staying stuck on `disabled` / `"Node missing"` in the sidebar under the default H3 Scene Manager. Keeps OBVPM-only `restartBanner` and `conflictBox` notices gated on `chkObvpmEnabled`.

* **v4.87:**
  * **Fix — H3 Scene Manager Master Audio Validation & UI Warnings (`modules/video_maker.py`, `web/video_module.js`):** Added `_h3sc_validate_master_audio()` on H3 Scene Manager `render_draft`, `reroll_scene`, and `finalize` endpoints to fail fast (HTTP `400`) when a configured master audio file is missing or FFmpeg is unavailable, instead of silently rendering without audio. Added `active_job["warning"]` / `_h3sc_record_audio_warning()` and surfaced audio warnings in `_pollH3SceneChainJob()` (amber status + toast), plus an `error` listener on `#vm_obvpmMasterAudioPreview` so unreadable/missing master audio files warn immediately instead of sitting silently at `0:00 / 0:00`.

* **v4.86:**
  * **Fix — Master Audio Preview Preload & Legacy Eclipse Cleanup (`web/index.html`, `web/video_module.js`, `modules/video_comfy.py`, `README.md`, `README.de.md`):** Added `preload="metadata"` to `#vm_obvpmMasterAudioPreview` and triggered `preview.load()` after setting `preview.src` in `updateObvpmAudioUi()` so the Master Audio player loads duration immediately instead of staying at `0:00 / 0:00`. Removed the remaining stale `ComfyUI_Eclipse` references from both READMEs and cleaned up the outdated legacy `'eclipse'` hint/docstring in `modules/video_comfy.py`.

* **v4.85:**
  * **Fix — `ComfyUI-MiniMaxH3-Director` Detection & H3 Audio Muxing (`server.py`, `modules/video_maker.py`):** Fixed `handle_plato_keys()` checking `MiniMaxH3ChunkFeedForward` instead of `NGContextConnector` / `NGH3Director` (so the **Models** view no longer shows **Install Node** when already installed) and aligned `OPTIONAL_NODE_PACKS` to `["NGH3Director", "NGContextConnector"]`. Added legacy `/uploads/` support to `resolve_audio_file()`, raised the `mix_audio_to_quick_clip()` FFmpeg timeout from `60s` to `300s`, and logged audio mux failures/unresolved `master_audio` paths in H3 Scene Manager workers instead of silently ignoring them.

* **v4.84:**
  * **Fix — HTTP Range Support for Uploaded Audio/Media (`modules/video_maker.py`):** Switched `/api/video/uploads/` to `_serve_file_with_range()` (adding `Accept-Ranges: bytes` and `206 Partial Content` responses) and added `.flac`, `.ogg`, and `.m4a` MIME types so `<audio>` players like Master Audio load duration, seek, and play properly in Chromium/WebView2 instead of staying greyed out at `0:00 / 0:00`.

* **v4.83:**
  * **VideoMaker — Unified Frame Dropzones in RefPacks Studio (`web/video_module.js`, `web/style.css`):** Replaced the custom upload boxes in the **RefPacks Studio** tab with the exact same `.frame-slots` / `.frame-box` / `.frame-dropzone` (`220px` height, `btn-remove-frame`, and `Browse` button) components used in **Quick Clip** and **Long Clip**, and removed the unused custom dropzone CSS.

* **v4.82:**
  * **VideoMaker — Dedicated RefPacks Tab, SVG Tab Bar & Storyboard Toolbar (`web/index.html`, `web/video_module.js`, `web/style.css`):** Added a dedicated **RefPacks** tab centralizing RefPack creation (main image + optional close-up dropzones, pack name, resolution, overwrite) and library management (usage badges + permanent delete), while slimming down inline panels in **Storyboard**, **Quick**, and **Long** to assignment + prompt chips + a `Manage` shortcut. Upgraded `#vm_tabs` to monochrome outline SVG icons with short labels (`Storyboard`, `Quick`, `Long`, `Lipsync`, `Morph`, `RefPacks`, `Player`), hover tooltips, and automatic collapse into a themed dropdown on narrow widths. Upgraded the **Timeline & Storyboard** action bar to grouped monochrome SVG icon buttons (`Save`, `Load`, `Scene`, `Reset`, `Clear` | `Animatic`, `Export`).

* **v4.81:**
  * **VideoMaker — Prompt-Based RefPack Filtering in H3 Scene Manager (`modules/video_comfy.py`, `modules/video_maker.py`, `tests/test_refpack_prompt_filter.py`):** Added `filter_refpacks_for_prompt()` and wired it into both `_h3sc_render_draft_worker()` and `_h3sc_finalize_worker()` so each scene only receives RefPacks whose `<role N>` tag (case-insensitive, incl. `character`/`subject` and `video`/`motion` aliases) actually appears in its prompt. Covered by 5 unit tests.

* **v4.80:**
  * **VideoMaker — H3 Scene Manager Default On & Full DE/EN Parity (`web/index.html`, `web/video_module.js`):** Enabled the **H3 Scene Manager** checkbox by default when no preference is stored (and OBVPM is not explicitly active), verified 457/457 `I18N` key parity, localized the `Quality`/`Qualität` draft step option, and translated the remaining 15 hardcoded German toast/status messages in H3 Scene Manager (`startH3SceneChainDraft`, `generateSceneContinuityPrompt`, `describeSceneReferenceImage`).

* **v4.79:**
  * **VideoMaker — H3 Two-Pass, Scene Delete & RefPack Close-Up Encode (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/index.html`, `tests/test_h3_twopass.py`, `tests/test_refpacks_encode.py`):** Added H3 Two-Pass PDD fallback, `17k + 5` grid snap, bulk approve, finalize chain rebuild, `POST /api/video/h3_scenes/delete_scene`, default RefPack `reference_megapixels = 1.0`, optional close-up image encoding via separate `BExplainsH3EncodeImages` sockets, and themed textarea styling.
  * **Core — ComfyUI `/api/*` Prefix & Eclipse Legacy Removal (`comfy_client.py`, `server.py`, `modules/discord_gif.py`, `modules/prompt_library.py`, `modules/video_comfy.py`, `modules/music_maker/comfy_client.py`, `StudioCockpit.spec`, `tests/test_lipsync_compat.py`):** Migrated direct ComfyUI HTTP calls to the `/api/` prefix and removed the retired legacy `ComfyUI_Eclipse` lipsync backend (`minimaxH3Lipsync_v41.json`, backend switcher, and legacy checkboxes).
  * **MusicMaker — Plenio Style Previews & Timings (`web/music/app.js`, `web/music/i18n.js`, `web/music/style.css`, `modules/music_maker/music_service.py`, `modules/music_maker/srt_translate.py`, `tests/test_music_writer_model.py`):** Added on-click 20 s Plenio style sample previews and a `buildTimingsSummary()` readout.

* **v4.78:**
  * **Fix — MusicMaker `writer.model` Validation & Clean HTTP Errors (`modules/music_maker/music_service.py`, `modules/music_maker/comfy_client.py`, `web/music/app.js`, `tests/test_music_writer_model.py`):** Removed the hardcoded `"gemma4_e4b_it_fp8_scaled.safetensors"` fallback when `PlenioWriterChoice` choices are unavailable (returning `None` in `workflow_defaults()` and refreshing `S.defaults` once ComfyUI comes online). Validated `writer.model` against Plenio v2 `minimax-song` field choices (with a one-time retry without `writer.model` if rejected) so GGUF-only / Windows Portable setups no longer hit HTTP 400 errors, and omitted literal `"None"` details in `_format_http_error()`.

* **v4.77:**
  * **VideoMaker — Clearer Master Audio Label, Help & DE/EN Parity (`web/index.html`, `web/video_module.js`):** Renamed the Master Audio checkbox to **„Set original audio as final track after rendering (replaces scene audio)“** / **„Nach dem Rendern Original-Audio als Filmton setzen (ersetzt Szenen-Ton)“** with clear tooltips, added a collapsible **`?` Master Audio help box** (`sbHelpMasterAudioHtml`), refreshed Storyboard/OBVPM/RefPacks help texts, added the missing `resFormatHelpTitle` / `resFormatHelpHtml` keys, localized all remaining hardcoded tooltips/labels in the sidebar, Master Audio card, H3 Scene Manager, and OBVPM bar, and synced `applyObvpmI18n()` + Plato's Key defaults into `applyI18n()`.

* **v4.76:**
  * **VideoMaker — Portable H3 Scene Manager Metadata & Auto-Discovery (`modules/video_maker.py`, `web/video_module.js`):** Mirrored `project_config.json` to `<Project Folder>\` and `scene_XXX.meta.json` to `<Project Folder>\latents\` (with automatic backfill for existing projects and path relocation if a folder is moved). `GET /api/video/h3_scenes/list` and `POST /api/video/h3_scenes/pick_folder` now automatically discover and import H3 scene chain projects from a selected `Project Folder` or loaded `.tav.json` file, and switching projects keeps `Project Folder` in sync.

* **v4.75:**
  * **VideoMaker — Native MiniMax H3 Lipsync & Backend Selector (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/index.html`, `tests/test_lipsync_compat.py`):** Added `build_native_lipsync_workflow()` with `auto` / `native` / `eclipse` backend selection alongside SRT subtitle rendering and expanded compatibility tests.
  * **VideoMaker — H3 Scene Manager / Scene Continuation (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `web/video_module.js`, `web/index.html`, `tests/test_h3_scene_continuation.py`):** Added optional AV-latent tail continuation (`ComfyUI-Minimax-H3-Continuation`, `17k + 5` / `17k` grid snapping), multi-take management, seam preview, lyrics timeline alignment, optional vocal isolation (`ComfyUI-MelBandRoFormer` / `MelBandRoformer_fp16.safetensors`), and gallery folder exclusions.
  * **Test-Build Auto-Update Protection (`modules/updater.py`, `build_dist.bat`, `tests/test_updater.py`):** Automatically marks builds from non-`main`/`master` branches (or `--test`) with `.test_build`, disabling auto-update checks and installs.

* **v4.74:**
  * **Image Edit — Reusable Prompt Presets with Preview Images (`modules/image_edit_presets.py`, `server.py`, `web/index.html`, `web/ie_presets.js`, `web/style.css`, `StudioCockpit.spec`):** Added a separate preset store (`data/image_edit_presets.json` + `data/image_edit_previews/` WebP thumbnails) with `/api/image_edit_presets/*` endpoints (incl. **JSON Import & Export** with embedded previews) and a compact **Library** + **Save** bar inside **Edit Instruction** (**Library** modal in the Styles layout without AI/Mix, plus **Save/Edit** modal with image upload or grab from the current Edit result viewer).

* **v4.73:**
  * **Fix — Native Clipboard Paste Without Browser Permission Prompt (`server.py`, `web/gif_module.js`, `web/music/app.js`):** Added `POST /api/clipboard/read` using native Win32 `CF_UNICODETEXT` clipboard reading via `ctypes` and updated the right-click **Paste** handlers in both Studio and MusicMaker to use it first, eliminating WebView2/Chromium's clipboard permission prompt.

* **v4.71:**
  * **VideoMaker — Full Eclipse Lipsync Compatibility for `ComfyUI_Eclipse` v4.4.x+ (`modules/video_comfy.py`, `tests/test_lipsync_compat.py`):** Added `_patch_retired_eclipse_loaders()` to replace the 4 retired Eclipse loader/LoRA nodes (`Smart Model Loader`, `IO Checkpoint Loader`, `Lora Stack`, `Lora Stack apply`) with standard ComfyUI core nodes (`UNETLoader`, `LoraLoaderModelOnly`, `CLIPLoader`, `VAELoader`) when absent, keeping full Eclipse Lipsync and `PlatosKeyPatchCLIP` working on newer `tmode-1960/ComfyUI_Eclipse` releases without altering legacy setups. Covered by new unit tests in `tests/test_lipsync_compat.py`.

* **v4.70:**
  * **Fix — Lipsync Fallback for Retired `ComfyUI_Eclipse` Nodes (`modules/video_comfy.py`, `server.py`):** Checked all required Eclipse template nodes (`Smart Model Loader [Eclipse]`, `IO Checkpoint Loader [Eclipse]`, `Lora Stack [Eclipse]`, `Lora Stack apply [Eclipse]`) before using `minimaxH3Lipsync_v41.json`, falling back automatically to the **MiniMax H3 Director** Lipsync workflow on newer `tmode-1960/ComfyUI_Eclipse` versions (v4.4.x+), and removed the retired `Lora Stack apply [Eclipse]` from the `OPTIONAL_NODE_PACKS` check in **Models → Nodes**.

* **v4.69:**
  * **Models Manager — Add `ComfyUI_Eclipse` Fork to Nodes Tab (`server.py`):** Registered `tmode-1960/ComfyUI_Eclipse` in `OPTIONAL_NODE_PACKS` (checking both `MiniMax H3 Audio Timeline Planner V2 [Eclipse]` and `Lora Stack apply [Eclipse]`) so it can be detected and installed/updated directly from **Models → Nodes**.

* **v4.68:**
  * **Fix — Accurate Custom Node Pack Hint on ComfyUI `missing_node_type` Errors (`modules/video_comfy.py`):** Mapped missing node class names in `_format_http_error()` to their actual repository (`[Eclipse]` → `ComfyUI_Eclipse`, `VHS_` → `ComfyUI-VideoHelperSuite`, `PlatosKey` → `ComfyUI-H3-Text-Encoders`, `BExplains`/`RefPack` → `ComfyUI-RefPacks`, `Plenio` → `Plenio-Music-Production-System`, `OBVPM`/`H3Timeline` → `comfyui-obvpm-timeline`, `NGH3`/`NGContext` → `ComfyUI-MiniMaxH3-Director`) with a generic fallback instead of always blaming `ComfyUI-MiniMaxH3-Director`.

* **v4.67 (Summary since v4.63: v4.64 – v4.67):**
  * **VideoMaker — Project-Wide BExplains RefPacks & `<Character n>` Chips in Storyboard Director (`web/index.html`, `web/video_module.js`, `modules/video_maker.py`, `modules/video_comfy.py`):** Added a collapsible project-wide **RefPacks** panel and clickable `<Character n>` / role chips directly under every scene prompt in the Storyboard Director (persisted in UI state & `.tav.json` project files). Active RefPacks now work in **Single Scene Render**, **Full Storyboard Render**, and **OBVPM Latent Chain** (with smart per-scene tag filtering so RefPacks are skipped when a scene prompt contains no RefPack tag).
  * **VideoMaker — Consolidated `Sampling / Steps` Dropdown (`web/index.html`, `web/video_module.js`, `modules/video_comfy.py`):** Moved `pdd_acc` (**8 Steps — PDD Acc**) and `turbo_4step` (**4 Steps — Fast**) directly into `#vm_selTurboMode` and removed the redundant OBVPM checkboxes.
  * **MusicMaker — Custom Template (`music_maker/plenio_templates.json`):** Added `custom/glass-and-wind-ballad` (*Glass and Wind — Cinematic Ballad*).

* **v4.63:**
  * **Image Studio — Fix Preview Image Restore for Existing Styles on Import (`modules/style_library.py`):** When importing a JSON export containing styles that already exist locally, `POST /api/styles/import` now restores their embedded `preview_base64` image onto the existing style ID (without creating duplicates) and includes it in `previews_restored`.

* **v4.62:**
  * **Image Studio — Optional Preview Images for All Styles (`modules/style_library.py`, `web/style_library.js`, `web/index.html`):** Extended optional WebP preview images to **all** styles (built-in Fooocus, packs, and custom) with zero extra app/release size when no image is attached. `/api/styles/export` now includes a `style_previews` map for built-in/pack previews and `/api/styles/import` restores them (`previews_restored` shown in the toast). The compact SVG pill (**Upload**, **Use current Studio image**, **Remove preview**) now appears on every style card, while **Edit** and **Delete** stay on custom styles.

* **v4.61:**
  * **Image Studio — Custom Style Preview Images & Compact SVG Icon Toolbar (`modules/style_library.py`, `web/index.html`, `web/style_library.js`, `web/style.css`):** Added optional WebP preview images (`data/style_previews/<id>.webp`, max 512×512) for custom styles with `GET /api/styles/preview/<id>`, `POST /api/styles/preview`, `POST /api/styles/preview/delete`, automatic cleanup on delete, and full round-trip support in JSON **Export** (`preview_base64`, v2) and **Import**. Cards with a preview show a lazy-loaded `82×82 px` click-to-enlarge lightbox thumbnail (built-in styles stay compact with no placeholder). Added a compact outline-SVG pill toolbar on custom style cards and in the Save/Edit modal for **Upload**, **Use current Studio image**, **Remove preview**, **Edit**, and **Delete** (DE/EN).

* **v4.60:**
  * **VideoMaker — BExplains RefPacks `picture` Role & `<Reference n>` Tag Alignment (`modules/video_comfy.py`, `web/video_module.js`):** Added the `picture` role (`<Picture n>`) to `valid_roles`, `REFPACK_ROLES`, and `REFPACK_TAG_PREFIX`, and updated the `reference` role label and quick-chip prefix to `<Reference n>`. Automatically checks `/object_info/BExplainsAddRefPack` so older `BExplains_RefPacks` versions (≤ 1.4.1) hide `picture`, keep `Reference (<Picture n>)` labels/chips, and safely fall back to `reference`.

* **v4.59:**
  * **VideoMaker — MiniMax H3 Two-Pass Workflow (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/index.html`, `tests/test_h3_twopass.py`):** Merged the H3 Two-Pass workflow (`Draft → Finalize / Redecode`) with side-by-side RefPacks / Two-Pass layout across Quick Clip, Morph, and Long Clip, plus opt-in Fast Draft (480p + Turbo, default off). Properly splits/concats joint AV `NestedTensor` latents via `LTXVSeparateAVLatent` / `LTXVConcatAVLatent` around `SaveLatent` / `LoadLatent`.
  * **VideoMaker — Long Clip UI Cleanup (`web/index.html`, `web/video_module.js`):** Removed the redundant `Enable Turbo Sampling` checkbox (`vm_chkLongTurbo`) and its two-way sync; Long Clip now reads `isTurboMode()` / `getTurboMode()` directly from the global sidebar dropdown (preserving `Pika H3 Flex (6 Steps)`).
  * **OBVPM & H3 Two-Pass Output Organization (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/gallery_indexer.py`, `server.py`):** Grouped new OBVPM projects under `_obvpm/<project>` inside ComfyUI's output directory (keeping legacy top-level folders working for Resume/Export) and excluded `_obvpm` and `tA_H3TwoPass` folders from `gallery_indexer.py` and the Image Studio gallery strip scanner so VHS previews no longer appear among generated images.

* **v4.58:**
  * **VideoMaker — Live Progress Bar for Single-Scene Storyboard Renders (`modules/video_maker.py`, `web/video_module.js`):** Registered `POST /api/video/render_scene` in `active_job` with `progress_callback` / `cancel_check` (keeping its synchronous response) and wired `renderSingleScene()` to `beginVmButtonProgress()` + `/api/video/jobs/active` polling so rendering a single Storyboard scene now shows the live progress bar, percentage, elapsed timer, stage label, and **Cancel Action** button.

* **v4.57:**
  * **MusicMaker — Drag & Drop Song Import into History (`modules/music_maker/music_service.py`, `web/music/index.html`, `web/music/style.css`, `web/music/app.js`, `web/music/i18n.js`):** Added `POST /api/music/history/import` and a drag-and-drop / click-to-browse zone in the **History** tab to re-import `.flac`, `.mp3`, `.wav`, `.ogg`, `.opus`, and `.m4a` files (supporting multiple files at once). For Plenio `.flac` files, embedded `plenio.record/1` metadata (`PLNO` block) is automatically restored (**title**, **style**, **lyrics**, **artwork prompt**, and **score**) so **Load into editor** brings back all original fields immediately.
  * **MusicMaker — ACE Flash Song Title Filename Prefix (`modules/music_maker/music_service.py`):** Used the sanitized song title instead of hardcoded `ace-song` for the `SaveAudioAdvanced` `filename_prefix` (falling back to `ace-song` when empty), so ACE Flash audio and `.srt` files use the song's name.

* **v4.56:**
  * **Models Manager — Add MiniMax Music 3 Downloads (`server.py`):** Added the **MiniMax Music 3 (Plenio 2.0 / MusicMaker)** card to **Models → MusicMaker** with 1-click Hugging Face downloads and target folders for `minimax_music3_dit_fp16.safetensors` (`diffusion_models`), `minimax_music3_text_encoder_pruned_int8_convrot.safetensors` (`text_encoders`), and `minimax_music3_dav.safetensors` (`vae`).

* **v4.55 (Summary since v4.52: v4.53 – v4.55):**
  * **Fix — MusicMaker UI Without Plenio (`web/music/app.js`):** Scoped `#tabs button` handlers and `showTab()` to `[data-tab]` (with `if (!name) return;`) so clicking the embedded **Settings (`⚙️`)** button no longer blanks out the **Song Sheet** panel; showed **Studio Tools** (`#plenio2Card`) whenever Plenio or `ACE Flash` is available (with an amber `Plenio missing` badge if Plenio is not installed); and prevented `refreshStatus()` from rebuilding `#briefForm` every 6 seconds on fallback options so **Template** and **Genre** dropdowns stay open.
  * **Models Manager — Add `Plenio-Music-Production-System` to Nodes Tab (`server.py`, `web/models_module.js`):** Registered `Plenio-Music-Production-System` (`PlenioLoudness`, `PlenioSongBrief`, `PlenioEngine`, `PlenioAudioModelLoader`) in `OPTIONAL_NODE_PACKS` for detection and 1-click install in the **Nodes** tab, and replaced the vague `Check ComfyUI / Plenio` badge in **MusicMaker Engines** with `Missing node: Plenio` and a direct **Install in Nodes tab →** button.
  * **Fix — ComfyUI Restart on Windows & Port Conflict Guard (`server.py`):** Updated `handle_restart_comfy()` to read `comfy_url` from config and try `POST` before `GET` on `/api/manager/reboot`, `/manager/reboot`, and `/manager/restart` (handling immediate disconnect on reboot). Hardened `_stop_comfy_on_port()` to check both IPv4 and IPv6 listeners, return whether the port is actually free, re-query Windows PIDs before `taskkill /T /F`, and add a PowerShell `Stop-Process -Force` fallback. Prevented opening a new terminal when the old port is still occupied (returns HTTP `409` `PORT_STILL_IN_USE`).

* **v4.52 (Summary since v4.44: v4.45 – v4.52):**
  * **VideoMaker — RefPacks Creation, Cache Bypass, Delete & Auto-Select (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`):** Fixed the `NameError` (`500`) on **Create from Start Frame**, verified `.safetensors` output on disk with automatic `overwrite` retry on stale ComfyUI cache hits after deletion, auto-selected newly created RefPacks, and added `POST /api/video/refpacks/delete` + `🗑️` delete button using the themed in-app `showConfirm()` modal (cleaning up active selections and refreshing the catalog).
  * **VideoMaker — Dynamic RefPack Tag Quick Chips (`web/index.html`, `web/video_module.js`, `web/style.css`):** Added clickable per-role numbered RefPack tag chips (`<Character 1>`, `<Outfit 1>`, `<Style 1>`, etc.) beside `@ref1 / <Picture 1>` in Quick Clip and Long Clip, inserting directly at the cursor position with smart spacing via `insertRefPackTagAtCursor()`.
  * **UI — Unified Theme Styling for Toasts, Modals & Centered RefPack Notifications (`web/style.css`, `web/video_module.js`):** Unscoped `.toast-item` globally and updated `.toast-msg`/`.toast-item` to the app's quiet `var(--panel)` card styling with thin `1px` theme borders; added `.toast-container.toast-center` + `group` replacement so RefPack notifications appear centered without stacking; and styled `.primary` / `.secondary` / `.danger` buttons and cards inside `.vm-modals-root`.

* **v4.44:**
  * **Fix — Image Edit Qwen-Image 2.1 Presets on Load (`web/app.js`):** Applied `syncVersionUI(true)` on init and history restore so saved `2.1` / `2.1-turbo` selections immediately get their proper `Steps` / `CFG` defaults (`25 / 1.0` or `8 / 1.0`) instead of leaving `CFG 4.0` active (which caused severe oversharpening and noise), and guarded `sc_ie_lora_mode` restoration with `!loraSel.disabled` so it never overwrites 2.1 presets.

* **v4.43:**
  * **VideoMaker — Complete OBVPM Timeline Integration (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `server.py`, `web/index.html`, `web/style.css`, `web/video_module.js`, `web/models_module.js`, `web/app.js`):** Integrated the remaining `feature/obvpm-timeline` worktree changes while preserving all `v4.36`–`v4.42` features: **Master audio (Lipsync)** player with `Start (s)` and final muxing, **Scene audio (Lipsync)**, **PDD Acc 8-step**, **Reuse Scene 1 image on extends**, **Net durations (auto overlap)**, **Last render** badge, 2-column responsive scene-card grid with per-scene **Render** toggle, resizable left sidebar, dedicated **Film title (.mp4)** row, full-width **Render Full Storyboard** button, `544p` presets, **Video Quality (CRF)** slider, and optional **H3 Temporal De-Smear v2 (Motion Blur ↓)** toggle with `comfyui-obvpm`, `Minimax-H3-Temporal-Latent-Upscaler`, and `ComfyUI-MiniMax-H3-PDD-Acc` node-pack registration.

* **v4.42 (Summary since v4.37: v4.38 – v4.42):**
  * **VideoMaker — Storyboard Bilingual Inline Help & Unified Info Boxes (`web/index.html`, `web/video_module.js`, `web/style.css`, `web/music/style.css`):** Added bilingual (DE/EN) inline `?` help buttons across all five Storyboard sections and unified all help, info, notice, and tooltip boxes across Studio Cockpit and MusicMaker (dark & light themes) to match Image Studio.
  * **VideoMaker — Quick Clip & Long Clip Dialogue, Audio Modes, Quick Chips & Help (`modules/video_maker.py`, `web/index.html`, `web/style.css`, `web/video_module.js`):** Aligned Long Clip and Quick Clip with Storyboard Director (token pills, quick chips, `<d>[Language] ...</d>` dialogue field, audio modes `native`/`reference`/`auto`/`bgm`/`mute` with safe `render_long_clip_ai()` routing on Quick Clip, dynamic hints, persisted UI state, bilingual `?` help buttons, and fixed duplicate `helpLongFrames` ID).
  * **VideoMaker — Optional OBVPM Timeline Mode & Models Manager Restart Fix (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `server.py`, `web/app.js`, `web/models_module.js`, `web/video_module.js`, `build_dist.bat`):** Merged `feature/obvpm-timeline` (latent-chained MiniMax H3 storyboard mode with `.mctx` sidecars, extend/resume/export, overlap, optional 4-step turbo LoRA, conflict guards, and fixed Director node checks), cleared restart banners/completed bars after ComfyUI restart, and automated smoke + SHA-256 updater tests and ZIP `data\config.json` checks in `build_dist.bat`.
  * **Image Studio & Image Edit — Continuous Phased Progress Bar (`server.py`, `web/app.js`):** Added `_PhasedProgressTracker` using ComfyUI `executing` + `progress` WebSocket events to map multi-node runs onto one strictly monotonic `15% → 95%` bar with phase labels and an `8% → 14%` pre-progress fallback.

* **v4.37:**
  * **Fix — Preserve `extra_model_paths.yaml` Indentation for Plato's Keys (`server.py`):** Captured each section's actual key indentation (`key_indent`) and full multi-line block bounds in `_parse_extra_model_paths_yaml_text()`, used that indentation instead of hardcoded 2 spaces when adding `clip_projections` / `plato_keys` in `_resolve_plato_target_dir(..., ensure_yaml=True)` (fixing ComfyUI startup `ParserError`s on 4-/5-space configs), and added optional `yaml.safe_load()` validation before writing.

* **v4.36:**
  * **Fix — DiscordGIF Native Folder Picker Dialog (`web/gif_module.js`, `modules/discord_gif.py`):** Switched both `#btnGifSelectFolder` (GIF tab) and `#btnBrowseGifDir` (Settings) to the shared `GET /api/browse_folder` endpoint with `?initial=...` (matching all other Settings folder pickers), and updated `select_folder_dialog()` to prefer native `pywebview` / `tkinter` dialogs over the hidden PowerShell WinForms `FolderBrowserDialog` (now a last-resort fallback with error logging).

* **v4.35:**
  * **VideoMaker — Native Reference-to-Video (Ref2V) Mode for Character Sheets (`modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`):** Added an **Image mode** selector (**Start / End Frame (I2V)** vs. **Character / Subject Reference (Ref2V)**) in Quick Clip, Long Clip, and per scene in Director / Storyboard. Ref2V routes images uncropped into native `MiniMaxH3ReferenceToVideo` (even without audio or RefPacks) and sets `NGContextImage` / `shot_media` to `usage="reference"` / `role="reference"` in the Director so character sheets no longer appear as the opening frame. Persisted `image_mode` in UI state with DE/EN labels, hints, and live `<Picture 1>`/`<Picture 2>` tags.

* **v4.34:**
  * **Gallery — Persistent Filter & Scope Settings (`web/gallery_module.js`):** Persisted Gallery **Format**, **Workflow Filter**, **Sort Order**, **Notes Filter**, and **Scope / Subfolder** selections in `localStorage` (`tAStudio.galleryFilters`) across restarts (keeping the search field empty on startup), with automatic fallback if a previously selected subfolder no longer exists.

* **v4.33:**
  * **Hotfix — In-App Auto-Updater Install Endpoint (`modules/updater.py`):** Fixed `handle_post()` passing `status_code=code` instead of `status=code` to `handler.send_json()`, resolving the `500` error when clicking **Install now**.
  * **Note for users on `v4.29` – `v4.32`:** If **Install now** fails with `Interner Serverfehler.`, please download `tA-Studio-Cockpit_v4.33_win64.zip` (or newer) once manually from [GitHub Releases](https://github.com/tmode-1960/TA-StudioCockpit/releases/latest) and extract it over your existing folder (your `data/` directory and settings stay intact). Versions `<= v4.28` and `>= v4.33` update normally.

* **v4.32:**
  * **Hotfix — Gallery Filmstrip, Preview, Thumbnails & MusicMaker UI (`server.py`, `web/music/app.js`, `modules/gallery_indexer.py`):** Added missing `import mimetypes` for `/output/` serving, fixed a misplaced `finally` block in `pollJob()` (`SyntaxError`), and restored `get_or_create_thumbnail()` JPEG file caching for audio covers.

* **v4.31:**
  * **Security, Stability, Performance & Models Manager Hardening (since v4.26) (`server.py`, `modules/`, `web/`, `watch_build.py`):** Smoothed Models Manager download speed via EMA and resume baseline reset (`video_maker.py`); fixed three `NameError` crashes (`music_service._view()`, `gallery_indexer.get_clean_png_bytes()`, `server.py` `get_cloud_api_keys()`); hardened `/api/models/download` path traversal, WSL launch commands, `install_extension()` allowlist, GET SSRF (`Origin`/`Sec-Fetch-Site` + `/api/gif/ai/status`), and XSS `escapeHtml()` escaping; fixed `--host 0.0.0.0` LAN allowlisting, `do_POST` error handling, `watch_job()` error state, 64 KB `/output/` & `/gifs/` streaming, `gallery_indexer.py` scan throttle/`realpath`/`root="all"` limits, `_history_lock`, `JOBS` pruning, poll/subprocess timeouts, `wsl_vocal_align.py` temp cleanup, header-based Gemini auth, mandatory SHA-256 update verification, `watch_build.py` recursive `os.walk`, and frontend `res.ok`, `localStorage`, URL-scheme, `CSS.escape()`, null-guard, and polling reentrancy protections.

* **v4.26:**
  * **Models Manager — Fix VideoMaker & Plato's Key Text Encoder Downloads (`modules/video_maker.py`, `web/models_module.js`):** Updated `/api/video/models/download` to accept `models` arrays alongside `model_name` and `tier` (with cumulative disk-space checks), fixed `startVmDl()` progress polling to read `is_downloading`, `progress_pct`, and `speed_mbps` instead of `active`/`percent`, and wired the missing-size button label to `total_download_size_gb`.

* **v4.25:**
  * **Style Mixer — Compact Weight Input & Enlarged Dropdown Arrow (`web/style.css`):** Scoped `.style-mixer-weight-wrap input.style-mixer-weight-input` to override global `input[type="text"]` sizing/padding (`width: 32px`, `font-size: 12px`), excluded `.style-mixer-weight-toggle`, `.style-mixer-weight-option`, and `.style-mixer-chip-remove` from global Atelier button pill borders, and enlarged the dropdown arrow button (`20×20px`, `font-size: 15px`).

* **v4.24:**
  * **Style Mixer — Editable Weight Input & Expanded Range (`web/style_library.js`, `web/style.css`, `modules/style_library.py`):** Replaced the fixed `0.4×–1.4×` weight `<select>` with a freely editable combobox (`0.1–2.0`, `.` / `,` decimal support, `↑`/`↓` stepping) plus preset menu (`0.2×` through `2×`), and updated backend clamping and formatting in `_combine_styles_deterministic()` and `mix_styles()` to `0.1–2.0` with full 2-decimal precision.

* **v4.23:**
  * **MusicMaker — Extensible Genre Multi-Select & Key Dropdown (`web/music/app.js`, `web/music/style.css`):** Replaced the free-text `Genre` field in Song Brief with a checkbox multi-select dropdown containing 25 common genres and an inline input to add/remove custom genres persisted in `localStorage`; converted `Key` to a single-select dropdown with `auto` plus all 12 Major and 12 Minor keys.

* **v4.22:**
  * **MusicMaker — Plenio 2.5.1 Integration (`workflows/music_maker/YuE2-Cover.json`, `modules/music_maker/music_service.py`, `web/music/`):** Updated `PlenioTranscribeLyrics` in `YuE2-Cover.json` to Plenio 2.5.1's **Cohere Transcribe 2** ASR with automatic `Qwen3-ASR 1.7B` fallback for older Plenio versions; wired `creativity` (0–200) into standalone **ACE Flash** (`ace_plan`, `ace_score`, `ace_take` sampling curves); added dynamic `#plenioVersionBadge` updated from ComfyUI's live `plenio_version`.

* **v4.21:**
  * **MusicMaker — AI Cover Tab, Inline Help Boxes, Subfolders & Song Brief UX (`web/music/`, `modules/music_maker/music_service.py`):** Moved AI Cover from a modal dialog into a dedicated `#tab-cover` main tab with **📋 Use Song Brief** and automatic `[Verse]` tag fallback; replaced floating `.tip-icon` hover tooltips with clickable inline `.inline-help-box` panels; added `#btnCopyBrief` and global right-click Copy/Cut/Paste on all text inputs; preserved playing History audio across tab switches; enabled `song_subfolders` by default and deleted full song subfolders via `shutil.rmtree()` on History delete.

* **v4.20:**
  * **ComfyUI Connection Status — Prevent False Offline State (`server.py`, `web/app.js`):** Updated `handle_status()` to verify ComfyUI's TCP port when `/system_stats` times out during heavy sampling or interrupt/cleanup (e.g., cancelling Image Edit) and return `"online": true, "busy": true`, and updated `checkComfyStatus()` to preserve the green status and GPU/version badges while `busy` is set.

* **v4.19:**
  * **MusicMaker — Plenio 2.5 Integration (`workflows/music_maker/YuE2-Song.json`, `modules/music_maker/music_service.py`, `web/music/`):** Updated `YuE2-Song.json` to Plenio 2.5.0, added the **YuE2 + ACE Score** (`yue2_ace`) hybrid mode where ACE Music v1 Flash composes the ABC score and YuE2 performs it (while keeping standalone ACE Flash, YuE2, and MiniMax Music 3 intact), and added **Quality Presets** (`Draft`, `Standard`, `High Quality`, `Ultra`) controlling `abc_loop`, `yue2_steps`, `lyrics_fidelity`, and `hq_mastering`.

* **v4.18:**
  * **Models & Nodes Overview — Add `ComfyUI-MiniMaxH3-Director` (`server.py`, `web/models_module.js`):** Added `ComfyUI-MiniMaxH3-Director` to `OPTIONAL_NODE_PACKS`, added `h3_director_installed` detection via `MiniMaxH3ChunkFeedForward`, and listed it in the **Plato's Keys & Custom Nodes (MiniMax H3)** section of the VideoMaker Models & Nodes overview with one-click install support.

* **v4.17:**
  * **Image Studio — Fix "Load Parameters" on Wired ComfyUI Images (`server.py`):** Added `_scalar_int()` / `_scalar_float()` guards and node `2120` (`ResolutionState`) fallback in `handle_extract_image_params()` so wired `[node_id, slot]` inputs (e.g. `width`/`height`/`batch_size` on `2121` in ComfyUI-generated PNGs) no longer raise `TypeError` and trigger a false `"Network error"` toast.

* **v4.16:**
  * **Image Studio — Fix "Load Parameters" Toolbar Button Overlap (`web/app.js`):** Updated `#btnApplyAllParams` click feedback to update `.btn-label` instead of overwriting `btnApplyAllParams.textContent`, preserving the SVG icon and preventing `"⚡ Load Parameters"` text from overlapping adjacent toolbar icons.

* **v4.14:**
  * **Slideshow — Stop Icon & Inline Duration Controls (`web/index.html`, `web/style.css`, `web/app.js`, `web/gallery_module.js`):** Updated `#btnViewerFsSlideshow` and `#btnGalLbSlideshow` to switch to **⏹ Stop** while running, and moved the slideshow duration input (`#inpViewerSlideshowSec` / `#inpGalSlideshowSec`, `1–60s`) out of Settings directly beside the Slideshow buttons in both Image Studio Fullscreen and Gallery Lightbox.

* **v4.13:**
  * **Image Studio Fullscreen — Gallery-Style HUD, Slideshow & Interval Setting (`server.py`, `web/index.html`, `web/style.css`, `web/app.js`, `web/gallery_module.js`):** Updated `#viewerFullscreenHud` to match Gallery Pure View's top-right pill bar (**▶ Slideshow** + **✕ Exit Full View**), added a configurable **Slideshow interval (seconds)** (`#inpSlideshowInterval` / `slideshow_interval_sec`, default `3.5s`) in Settings, and connected it to both Image Studio Fullscreen and Gallery Lightbox slideshows.

* **v4.12:**
  * **Image Studio — Exit Fullscreen Button (`web/index.html`, `web/style.css`, `web/app.js`):** Added `#btnExitFullscreen` (`.viewer-exit-fullscreen`) in the top-right corner of `#viewerCanvas`, visible when `.viewer-canvas:fullscreen` is active, with a shrink SVG icon and DE/EN tooltip (`btn_exit_fullscreen_title`).

* **v4.11:**
  * **Image Edit — Parameter Persistence & "Load Parameters" (`server.py`, `web/index.html`, `web/app.js`):** Embedded `studio_image_edit` + ComfyUI `prompt` PNG metadata into saved Image Edit outputs (with ComfyUI `prompt` fallback in `_extract_ie_params()`) and added `#ieBtnApplyAllParams` (**Load Parameters**) to restore prompt, negative prompt, model version, sampling settings, and input images 1–4.

* **v4.10:**
  * **Image Edit — Bottom Gallery Strip (`server.py`, `web/index.html`, `web/app.js`):** Added `#ieFilmstripGallery` and the matching `.viewer-actions-row` (*Clear Gallery*, *Reload*, *Collapse Gallery*, *Show in Folder*) below `#ieResultStage`, backed by `/api/image-edit/history`, `/image-edit-output/`, `/api/image-edit/delete_image`, and `/api/image-edit/open_folder` (scoped to Image Edit outputs) with the same behavior as the Image Studio gallery bar.

* **v4.09:**
  * **Gallery Full Screen View — Shrink Icon (`web/gallery_module.js`):** Updated `updateLbPureButton()` so `#btnGalLbPure` displays a clean inward-pointing shrink SVG icon in the top-right corner when Full Screen / Pure View is active.

* **v4.08:**
  * **Image2Prompt — Inactive Style Prompt Indicator (`web/index.html`, `web/app.js`):** Dimmed `#additionalPromptGroup`, disabled `#txtAdditionalPrompt`, and updated `#badgeAdditionalPrompt` (`Inactive in Image2Prompt`) when `Image2Prompt (I2I)` mode is active so it is immediately clear that the Style Prompt is not applied in this mode.

* **v4.07:**
  * **Models Tab & Plato's Key i18n (`web/index.html`, `web/app.js`):** Added full English/German i18n bindings for `#mmBtnRefresh` (`🔄 Check Status`), `#mmRestartText`, `#mmBtnRestartComfy`, `#mmDownloadStatusText`, `#mmBtnCancelDownload`, `#platoKeyBadge`, and `#selPlatoKey`'s default option.
  * **Flat Theme-Tinted Card Surfaces (`web/style.css`, `web/music/style.css`):** Replaced `linear-gradient(...)` card backgrounds across all modules (`.card`, `.studio-layout-video .card`, `.mm-card`, and MusicMaker `.card`) with a subtle solid `color-mix(in srgb, var(--accent) 6%, ...)` theme tint.

* **v4.06 (v3.96 – v4.06):**
  * **MusicMaker — ACE Flash Engine & FLAC/MP3/WAV Export (`modules/music_maker/music_service.py`, `workflows/music_maker/ace_flash_api.json`, `web/music/index.html`, `web/music/app.js`, `StudioCockpit.spec`):** Added the **ACE Flash** engine (`ace_music_v1_flash_bf16.safetensors`) with `ace_ready` / `ace_missing` detection, selectable **FLAC**, **MP3** (`SaveAudioAdvanced` `V0`), and **WAV** (FFmpeg `pcm_s16le`) export handling (defaulting to FLAC when no format is selected and omitting intermediate `.flac` files when only WAV is requested), and bundled all `workflows/music_maker/*.json` workflows.
  * **Models Tab — MusicMaker, Nodes & German Sync (`web/models_module.js`, `web/index.html`, `web/style.css`, `web/app.js`, `server.py`):** Added **🎵 MusicMaker** (`ace_music_flash` in `MODEL_DOWNLOAD_CATALOG`) and **🧩 Nodes** (`all_packs` in `/api/check_nodes`) sub-tabs to **📦 Models**, removed redundant per-module `Models` tabs from VideoMaker, MusicMaker, and Image Edit, fixed German language synchronization (`studio-language-changed`), and added `--glass-bg` glassmorphism to `.mm-card`.
  * **VideoMaker & Theme Alignment (`web/video_module.js`, `web/style.css`, `web/style_library.js`, `web/prompt_library.js`, `web/index.html`):** Added **➕ Add Clip to Storyboard** to **Quick Clip** and **Long Clip** via `addClipToStoryboard()`, automatic `Scene <N>` renumbering on delete/render (`renumberScenes()`), and dynamic `--accent` / `--accent-rgb` theme tokens across Style Library, Prompt Library, and Prompt Builder.

* **v3.95 (v3.93 – v3.95):**
  * **Central `📦 Models` Tab, Model Detection & Responsive Themed Header Dropdown (`web/models_module.js`, `web/index.html`, `web/style.css`, `web/gif_module.js`, `web/app.js`, `web/video_module.js`, `server.py`, `StudioCockpit.spec`):** Consolidated all model downloads, status checks, Plato's Keys, and optional Custom Node installers into a dedicated main tab (`#moduleModelsView`) separated by module (**Image Studio**, **Image Edit**, **VideoMaker**) with per-package VideoMaker cards, `Required` / `Variant` badges + auto-selected dependencies, **Ideogram 4.6 dev** + quantized/FP8 aliases (FLUX, MOSS, Qwen 2.1, Krea 2), exact matched-filename & local fine-tune detection, a custom theme-matched header dropdown (`#studioNavDropdownMenu`) on overflow, and WSL / `extra_model_paths.yaml` VideoMaker target directory resolution.

* **v3.92 (v3.88 – v3.92):**
  * **Gallery UI, Universal DWM Titlebar & ComfyUI Status Colors (`web/style.css`, `web/index.html`, `web/app.js`, `web/gallery_module.js`, `web/gif_module.js`, `server.py`):** Set Obsidian as default theme, unified accent-tinted `.card` surfaces across Image Studio & VideoMaker, universal Windows DWM titlebar sync matching `--panel2` + accent across all themes, draggable Gallery preview pill bar, and restored green/red ComfyUI header status colors.
  * **HuggingFace Model Downloader (`server.py`, `web/index.html`, `web/app.js`):** Added the DE/EN HuggingFace Model, Text Encoder & VAE Downloader with `extra_model_paths.yaml` / WSL UNC path detection and MOSS-Image / Krea 2 / Qwen-Image 2.1 / Z-Image aliases.
  * **VideoMaker — Plato's Keys (incl. Vision), `LoraLoader` Fix & Unified Button Progress (`modules/video_comfy.py`, `modules/video_maker.py`, `server.py`, `web/index.html`, `web/video_module.js`):** Added opt-in `PlatosKeyPatchCLIP` support (including `pk_lora_vision` keys for Multi-Ref/RefPacks), moved `PlatosKeyPatchCLIP` after `LoraLoader` so `clip.clone()` no longer drops projection hooks, and unified all 5 VideoMaker render buttons with inline `.btn-generate` progress and a red `.btn-cancel-gen` button underneath.

* **v3.87:**
  * **VideoMaker — Fix `SpokenLine` `schema_version` Error (`modules/video_comfy.py`):** Added `"schema_version": 1` to `spoken_entries` in `build_director_storyboard_workflow()`, fixing `SchemaError: shots.shots[0].spoken[0].schema_version: expected 1, got None` in `ComfyUI-MiniMaxH3-Director` when scenes include spoken dialogue.

* **v3.85:**
  * **Header — Responsive Overflow Fix (`web/style.css`, `web/index.html`):** Added responsive header rules (`<= 1760px` / `<= 1520px`) and `flex-shrink: 0` protection so `#btnSettings` (`⚙️`) and `#btnThemePicker` (`🎨`) are never pushed off-screen on `1680×1050` or scaled displays, with compact icon-only fallback for `#btnRestartComfy` / `#btnReloadApp` and horizontal scroll on `.studio-nav` on narrower viewports.

* **v3.84:**
  * **Image Edit — Prevent Model Downloader from Targeting Custom LoRA Folders (`server.py`):** Updated `_candidate_model_base_dirs()` and `_ie_check_models()` so custom `loras:` folders (e.g. `LORA`) from `extra_model_paths.yaml` or `extra_models_dir` are never selected as `models_root` for Image Edit downloads (`diffusion_models`, `text_encoders`, `vae`, `loras`).

* **v3.82:**
  * **Native File Picker — Fix Second Dialog on Cancel (`server.py`):** Updated `_pick_native_path()` so cancelling `pywebview`'s `create_file_dialog()` no longer falls through to the `tkinter` fallback and opens a second file dialog.

* **v3.81:**
  * **Image Studio — Exclude Module Subfolders & Auto-Detected Output Dir Delete Fix (`server.py`):** Updated `scan_output_images()` to skip dedicated `image_edit_output_dir`, `video_output_dir`, and `music_output_dir` subfolders inside `output_dir` so Image Edit images no longer appear in the Image Studio filmstrip, and updated `handle_delete_image()` to use `get_output_dir()` (including ComfyUI auto-detection).

* **v3.80:**
  * **Image Studio — Subfolder Image Deletion Fix (`server.py`):** Updated `handle_delete_image()` (`POST /api/delete_image`) to resolve relative subfolder paths within `output_dir` instead of stripping directory names via `os.path.basename()`, allowing images in subfolders (such as `image-edit/`) shown in the filmstrip gallery to be deleted without a `404 Datei nicht gefunden` error.

* **v3.78:**
  * **New Module — Image Edit (`web/index.html`, `web/app.js`, `server.py`, `workflows/image_qwen_image_edit_*.json`):** Added the **✏️ Image Edit** module supporting `Qwen-Image-Edit-2509`, `Qwen-Image-Edit-2511`, `Qwen-Image-2.1`, and `Qwen-Image-2.1 Turbo` with 4 image slots, Lightning LoRA presets (4/8 steps), optional signature overlay, zoom/pan viewer with `🔍 XXX% ✕` reset badge, `localStorage` persistence for images & prompts, and a **Models & Status** tab with Hugging Face model downloads.

* **v3.77:**
  * **VideoMaker — `ComfyUI_Eclipse` Fork Migration (`modules/video_comfy.py`):** Switched the `ComfyUI_Eclipse` dependency URL from the deprecated `r-vage/ComfyUI_Eclipse` repository to `tmode-1960/ComfyUI_Eclipse` to ensure reliable H3 Lipsync installation.

* **v3.75:**
  * **UI Polish — `↺ Default` Button for Ideogram 4 Scheduler (`web/index.html`):** Replaced the `Reset` badge in **Ideogram 4 Scheduler** with a `.btn-action` `↺ Default` button matching `Additional Prompt / Style Booster` to restore `1.25 / 2.25 / 0.25`.
  * **VideoMaker Model Download URLs (`modules/video_models.py`):** Fixed 4 broken Hugging Face download URLs (`HTTP 404`) for `wan2.1_t2v_1.3b_bf16.safetensors`, `wan2.1_t2v_14B_bf16.safetensors`, `wan2.1_i2v_480p_14B_bf16.safetensors`, and `wan2.1_infiniteTalk_single_fp16.safetensors` by pointing them to the active `Comfy-Org` repositories.

* **v3.74:**
  * **Image Studio — `Ideogram 4.6 Dev (BF16)` Model Preset Template (`server.py`, `web/app.js`):** Added `"Ideogram 4.6 Dev (BF16)"` (`ideogram/ideogram_4.6_bf16.safetensors`, `ideogram/qwen3vl_8b_bf16.safetensors`, `clip_type="ideogram4"`, `ideogram/flux2-vae.safetensors`) alongside the existing INT8 `"Ideogram 4.6 Dev"` preset.

* **v3.73:**
  * **UI Fix — Dark Theme Styling for Number Inputs & Ideogram 4 Scheduler (`web/style.css`, `web/index.html`):** Added `input[type="number"]` to the global dark-theme input styling (`--panel-alt`, `--line`, `--accent` focus) and applied `.overlay-mini-field` to the **Ideogram 4 Scheduler** fields (`mu`, `std`, `alpha`).

* **v3.72:**
  * **Image Studio — Ideogram 4.6 Dev (20 Steps) Preset & Scheduler Controls (`server.py`, `comfy_client.py`, `web/index.html`, `web/app.js`):** Added `"Ideogram 4.6 Dev (20 Steps)"` (`20` steps, `euler`/`simple`, `CFG 1.0`) alongside the existing `12`-step `"Ideogram 4.6 Dev"` preset, and added an Ideogram-only **Ideogram 4 Scheduler** UI control (`mu`, `std`, `alpha` with defaults `1.25 / 2.25 / 0.25` and Reset) wired to `Ideogram4Scheduler` (`2146`).

* **v3.71:**
  * **Workflow Layout Cleanup & New Default (`workflows/TA-FLEXMOD-LLM_v2.96.json`, `server.py`, `StudioCockpit.spec`):** Created `TA-FLEXMOD-LLM_v2.96.json` with all node and title-bar overlaps resolved across **Model Loader / Attention / LORA Manager**, **Prompting**, **SVE & KSampler & VAE Decode**, and **SeedVR2 Upscaler** while preserving all headers, connections, values, and hidden `SetNode`/`GetNode` placements; aligned and recolored the copyright logo overlay nodes (`2131`–`2138`) to match `CR Overlay Text`, set `v2.96` as the active default workflow (`WORKFLOW_VERSION = "v2.96"`), and removed the obsolete `v2.93`–`v2.95` workflow files.

* **v3.69:**
  * **ComfyUI Restart Detection & Timeout Fix (`modules/video_comfy.py`, `server.py`):** Updated `VideoComfyClient.restart_comfyui()` and `POST /api/comfy/restart` to try `/api/manager/reboot`, `/manager/reboot`, and `/manager/restart`, recognize `RemoteDisconnected` / `ConnectionResetError` / `ConnectionAbortedError` (even when wrapped in `URLError`) as a valid reboot trigger, and wait up to **120 seconds** for ComfyUI to come back online so slower startups with many custom nodes no longer fail prematurely.

* **v3.68:**
  * **Single-Instance Lock (`server.py`):** Added `_acquire_single_instance_lock()` using a Windows named mutex (`Local\tA-Studio-Cockpit-SingleInstance`, with an `fcntl.flock` fallback on non-Windows platforms) at the start of `main()` so only one StudioCockpit instance can run at a time; a second launch immediately exits with a clear warning message.

* **v3.67:**
  * **Fast Startup, ComfyUI Status & `Image2Prompt` Upload Stability (`server.py`, `web/app.js`):** Updated `_collect_installed_comfy_models()` and `handle_generate()` VAE validation to query fast `/object_info/{loader_node}` endpoints first (falling back to `/models/*` only when needed), switched `handle_check_nodes()` to bounded per-node `/object_info/{node}` checks with retry/indeterminate tracking instead of the slow bulk `/object_info` dump (preventing >10s ComfyUI event-loop stalls on ComfyUI v0.19+ that broke `/upload/image` for `Image2Prompt`), and parallelized `checkComfyStatus()`, `checkLLMStatus()`, `refreshPresetsFromComfy()`, `loadLLMModelsFromComfy()`, and `syncWorkflowLoras()` in `initApp()`.

* **v3.65:**
  * **ComfyUI Custom Node Check — Fix False-Positive Missing-Nodes Modal (`server.py`):** Updated `handle_check_nodes()` to query `GET /object_info` in a single request (`timeout=8.0`) instead of 30+ concurrent `/object_info/{node}` requests with 3s timeouts, and added a retrying fallback that ignores transient HTTP timeouts so already-installed nodes (e.g., `TAFastLaplacianSharpen`, `PixaromaResolution`) are no longer falsely reported as missing.

* **v3.63:**
  * **MusicMaker — `MelBandRoFormer` Download & Export Format Fix (`modules/music_maker/music_service.py`, `web/music/app.js`, `web/music/i18n.js`):** Added `MelBandRoformer_fp16.safetensors` (`melband-roformer-vocals`) to **Models & Status** and automatically use `MelBandRoFormerSampler` for cleaner `(vocals).flac` stems in `Enhance & Master` when installed; also forwarded `release` (`flac`, `mp3`, `wav`) in `runPlenioV2Enhance()` / `runPlenioV2Cover()` and `start_plenio_v2_job()` so `.mp3` is no longer exported when only **FLAC** is checked.

* **v3.62:**
  * **MusicMaker — Mastered 48 kHz FLAC Input for `Enhance & Master` Stems (`modules/music_maker/music_service.py`):** Updated `start_plenio_v2_job()` so `_run_plenio_comfy_stems_fallback()` separates the mastered 48 kHz `.flac` output instead of the raw uploaded `.mp3`, reducing compression artifacts in the resulting stems.

* **v3.61:**
  * **MusicMaker — BS-RoFormer Stem Fallback for `Enhance & Master` (`modules/music_maker/music_service.py`):** Added `_run_plenio_comfy_stems_fallback()` to `start_plenio_v2_job()` so checking **Export Stems** in **Enhance & Master (Plenio 2.0)** runs Plenio's `PlenioSeparateStems` + `PlenioStemMixer` (BS-RoFormer) nodes via ComfyUI `/prompt` whenever Plenio v2 omits stems, saving `vocals`, `drums`, `bass`, `other`, and `rest` `.flac` files into the song's output folder.

* **v3.60:**
  * **MusicMaker — Optional Per-Song Subfolders (`modules/music_maker/music_service.py`, `web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`):** Added the `song_subfolders` setting (**Create a subfolder per song**) so generated songs (audio, stems, cover art, subtitles, Voice Swap, and Plenio 2.0 outputs) can optionally be stored in their own `<song_title>/` subfolder, with full support in `/api/music/view`, history indexing, and deletion.

* **v3.58:**
  * **Header — Live ComfyUI Version Badge (`server.py`, `web/index.html`, `web/style.css`, `web/app.js`):** Extended `GET /api/status` (`handle_status()`) to include `system.comfyui_version` from ComfyUI `/system_stats` and added the `#brandComfy` (`.brand-badge-comfy`) badge directly after the workflow badge (`WF vX.XX`) in the header bar, displaying `ComfyUI vX.Y.Z` while connected and hiding automatically when offline.

* **v3.57:**
  * **Image Studio — Inline Right-Aligned Multi-Prompt Controls (`web/index.html`, `web/style.css`):** Kept the split-mode selector, **`Multi · N`** toggle, and **`✕ Clear`** button on a single compact right-aligned row in **Prompt-Hub** with **`✕ Clear`** positioned directly after **`Multi`**.

* **v3.56:**
  * **Image Studio — Multi-Prompt Mode (`Multi · N`), Split Modes & Clear Button (`web/index.html`, `web/style.css`, `web/app.js`):** Added a **Multi** toggle (`#btnMultiPromptToggle` showing live count `✓ Multi · N`), split-mode selector (**Line** or **`---` / Block**), and **✕ Clear** button in **Prompt-Hub** (`TAPromptHub`); clicking Generate runs all entered prompts sequentially with `[i/N]` progress and Cancel support while preserving Additional/Negative prompts, Batch, and LLM `Text2Prompt` / `Image2Prompt` workflows.

* **v3.55 (includes v3.52 – v3.55):**
  * **Image Studio — Ideogram 4.6 Dev Support & `TA-FLEXMOD-LLM v2.95` (`workflows/TA-FLEXMOD-LLM_v2.95.json`, `comfy_client.py`, `server.py`, `StudioCockpit.spec`):** Added `TA-FLEXMOD-LLM_v2.95.json` (keeping `v2.94` intact) with a parallel `LazySwitchKJ` (`2149`) sampling branch using `Ideogram4Scheduler` (`mu=1.25`, `std=2.25`, `alpha=0.25`, `width`/`height` from `PixaromaResolution`), `BasicGuider`, and `SamplerCustomAdvanced`; `build_flexmod_api_prompt()` enables it automatically for Ideogram presets (`clip_type == "ideogram4"` or `"ideogram"` in name), preserves live `/ta_sampler_presets/list` casing via `valid_sampler_presets` (avoiding `Value not in list` errors), and adds default `Ideogram 4.6 Dev` model & sampler presets (`12` steps, `euler`, `CFG 1.0`).
  * **Image Studio — `ideogram` LoRA Category & `Match Model` Filtering (`server.py`, `web/app.js`, `web/index.html`):** Added `ideogram` category detection in `detect_lora_category()` and `getModelCategoryMatch()` plus the `Ideogram` option in `#loraCategorySelect`, preventing unrelated LoRAs (e.g., Z-Image) from appearing under **Match Model** when an Ideogram preset is active.
  * **Image Studio — Optional `Unconditional Model` Field in Model Preset Editor (`web/app.js`):** Added the optional **Unconditional Model (optional)** (`unconditional_model`) selector to the Model Preset Editor (`renderNativeModelPresets()` and `btnAddModelPreset`), matching `TA-ComfyUI-Nodes-Pack` v2.2.8 (`TAModelPreset`).

* **v3.50:**
  * **VideoMaker — Fix `custom_nodes` Path Resolution & `comfy_dir` Config Shadowing (`modules/video_maker.py`, `modules/video_comfy.py`, `server.py`):** Fixed `video_maker.load_config()` letting stale `comfy_dir` entries in `data/video_maker/config.json` shadow **Settings & Connections** (`data/config.json`), stopped `POST /api/video/config` from freezing global `comfy_dir` into the module config, synced `POST /api/config` `comfy_dir` updates, and added `comfy_launch_cmd` and `output_dir` fallbacks to `ComfyClient.get_custom_nodes_path()` for custom install locations.

* **v3.49 (includes v3.42 – v3.49):**
  * **Image Studio — MOSS / KROMOSS Support & `TA-FLEXMOD-LLM v2.94` (`workflows/TA-FLEXMOD-LLM_v2.94.json`, `comfy_client.py`, `server.py`, `web/app.js`, `StudioCockpit.spec`):** Added `TA-FLEXMOD-LLM_v2.94.json` (keeping `v2.93` intact) with `SkipLayerGuidanceDiTSimple` (`single_layers="22"`, `0.0–0.5`) gated behind `LazySwitchKJ` (`2143`) and enabled automatically for MOSS / KROMOSS models at `CFG > 1.0`; updated `KROMOSS` defaults (`MOSS-Image SFT` sampler preset, default `shift: 5`); and removed obsolete `v2.90`–`v2.92` workflow files.
  * **Image Studio — Pixaroma Resolution `Normal | Big` Toggle (`web/index.html`, `web/style.css`, `web/app.js`):** Added the `Normal | Big` toggle (`#pixScaleSwitch`) and `PIXAROMA_BIG_SIZES` / `PIXAROMA_BIG_DEFAULTS` (4–17 MP presets across all 9 aspect ratios, e.g. `2560 × 1440` up to `5472 × 3072` for `16:9`) to the **Resolution Pixaroma** card with `pix_scale` state persistence.
  * **Image Studio — Live `Model Shift (AuraFlow)` Indicator (`web/index.html`, `web/app.js`):** Added a live **Model Shift (AuraFlow)** indicator (`#modelShiftGroup`) directly below **Flux Guidance Gate** showing the active `shift` value from `TAModelPreset` for the selected model, with click-to-open access to the Model Preset Editor.

* **v3.40:**
  * **Auto-Updater — Periodic Background Check & Blinking Version Badge (`web/app.js`, `web/style.css`):** Added a 30-minute background `setInterval` check (`checkUpdates(false, true)`) in `initUpdateChecker()` so running instances detect new GitHub releases without popping up the modal mid-work, and added `.brand-badge.is-update-blink` (yellow blink + update tooltip) on `#brandVersion` when an update is available.

* **v3.39:**
  * **VideoMaker — Extension Status Check Feedback & Cache-Busting (`web/index.html`, `web/video_module.js`):** Added loading state (`Checking...` / `Prüfe...`), toast confirmation, `no-store` cache-busting, and automatic `refreshRefPacksCatalog()` refresh to `loadExtensions(manual)` on `#vm_btnCheckExtensions`.

* **v3.38:**
  * **VideoMaker — Remove Redundant ComfyUI-MagCache (`modules/video_comfy.py`):** Removed `ComfyUI-MagCache` (`Zehong-Ma/ComfyUI-MagCache`) from the optional extensions list in `list_essential_extensions()`, as MiniMax H3 does not use `_apply_video_cache_node()` and current ComfyUI versions already include native `EasyCache` (preferred by `auto` mode).

* **v3.37:**
  * **VideoMaker — Remove Incompatible ComfyUI-TeaCache (`modules/video_comfy.py`):** Removed `ComfyUI-TeaCache` (`welltop-cn/ComfyUI-TeaCache`) from the optional extensions list in `list_essential_extensions()`, as it fails to import on current ComfyUI versions (`precompute_freqs_cis` removed from `comfy.ldm.lightricks.model`) and `_attach_cache_node()` already prefers native `EasyCache` and `ComfyUI-MagCache`.

* **v3.36:**
  * **Settings — Explicit ComfyUI Folder Configuration (`web/index.html`, `web/app.js`, `server.py`):** Added an explicit **ComfyUI Folder (optional)** (`#inpComfyDir` + `#btnBrowseComfyDir`) input with folder browser in **Settings & Connections**, persisted to `comfy_dir` in `data/config.json`, synced with the Missing Nodes dialog, and honored by `_resolve_comfy_paths()` in WSL mode as well.

* **v3.36:**
  * **Settings — Explicit ComfyUI Folder Configuration (`web/index.html`, `web/app.js`, `server.py`):** Added an explicit **ComfyUI Folder (optional)** (`#inpComfyDir` + `#btnBrowseComfyDir`) input with folder browser in **Settings & Connections**, persisted to `comfy_dir` in `data/config.json`, synced with the Missing Nodes dialog, and honored by `_resolve_comfy_paths()` in WSL mode as well.

* **v3.34:**
  * **Auto-Updater — Parallel Multi-Stream Range Downloads (`modules/updater.py`):** Added `_download_update_archive()` and `_download_single_stream()` using up to 6 concurrent HTTP `Range` streams (`256 KB` buffer, pre-allocated target file, per-range retries, and automatic single-stream fallback) to avoid slow single-stream throttling on GitHub's asset CDN.

* **v3.33:**
  * **MusicMaker — Move Music Outputs Without Duplicates (`modules/music_maker/music_service.py`):** Added `_move_file_clean()` and `_move_media_to_custom_dir()` so that when a **Music Output Folder** (`music_output_dir`) is configured in Settings, generated audio files, sidecar `.srt` subtitles, and Plenio v2 / Voice Swap outputs are **moved** from `ComfyUI/output/<subfolder>` and `data/music/renders` into `music_output_dir` instead of leaving duplicate copies behind; updated `_view()`, `fetch_audio_to_file()`, and `delete_history_item()` to resolve and delete files directly in `music_output_dir`.

* **v3.31 (includes v3.09 – v3.31):**
  * **VideoMaker — SeedVR2 2K/4K Upscaler, Unified UI, Persistence & Path/Dialog Fixes (`modules/video_comfy.py`, `modules/video_stitcher.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`, `web/style.css`):** Added `SeedVR2VideoUpscaler` (`1080p` / `2K` / `4K`) and FFmpeg Lanczos upscaling plus `POST /api/video/upscale` and the **💎 AI Video Upscaler (YouTube 2K / 4K)** Studio Player card; fixed `RelayVSRConditioning` output index `["4", 2]`; converted `#vm_modeSeg` into a balanced 2-column grid and merged Auto-Upscale + target resolution into `#vm_selUpscaleTarget`; persisted `ui_state` / GPU profile across restarts and fixed `handle_get()` / `handle_post()` returning `None`; updated `get_custom_nodes_path()` to tokenize process command lines via `shlex.split` and scan all Windows drives `C:`–`Z:`; and added clear toast feedback in `checkModels()` / `openDownloadModal()` when all models are already ready or a check fails.
  * **MusicMaker — Live MiniMax Music 3 / Plenio v2 Progress, Editor Restoration & Viking Template (`modules/music_maker/music_service.py`, `web/music/app.js`, `web/music/style.css`, `data/plenio_templates.json`):** Updated `_poll_plenio_v2_job()` to parse numeric progress and `stage` labels with a smooth `~XX%` fallback + `#pBar.is-indeterminate` shimmer; restored Song Engine (`YuE2` vs. `MiniMax Music 3`) and `record` / `brief["vocals.lyrics"]` metadata in `loadSongIntoEditor()` and `_postprocess_song_results()`; and added the `folk/viking-dark-nordic-vocal` (*Cinematic Viking / Dark Nordic*) template.

* **v3.08:**
  * **Gallery — Skip Unused Inline `<lora:...>` Prompt Tags in ComfyUI Workflows (`server.py`, `modules/gallery_indexer.py`):** Stopped `extract_image_metadata()` from merging inline `<lora:...>` tags found in `positive_prompt` (e.g. `TAPromptHub`) when `has_comfy_prompt` is true (ComfyUI only loads LoRAs via dedicated loader nodes, not from prompt text), and bumped `meta_v` (`4` → `5`) so cached entries refresh automatically.

* **v3.07:**
  * **Gallery — Readable LoRA Chips & Active-Only Filtering (`web/style.css`, `server.py`, `modules/gallery_indexer.py`):** Fixed `.gal-lb-tech-chip.is-lora` using `--accent-soft` (14% opacity) as text color instead of `--accent-bright` (`#c4b5fd`), making LoRA chips in the Lightbox Inspector crisp and readable; fixed `extract_image_metadata()` to unwrap `Lora Loader (LoraManager)`'s `{"__value__": [...]}` payload, exclude `active: false` and zero-strength LoRAs across all loader nodes instead of re-importing them from the raw `text` field, and bumped `meta_v` (`3` → `4`) so cached gallery items refresh automatically.

* **v3.05:**
  * **Gallery — Unified Cockpit Styling for `.btn-primary` (`web/style.css`):** Styled `.btn-primary` (used by `#btnGalLbApply` *Load parameters into Images* and `#btnGalWmApply` *Apply (Copy)*) with the signature Cockpit accent gradient matching `.btn-generate`, replacing the unstyled browser default button.

* **v3.04:**
  * **Gallery → Images Preview Fix & Button Rename (`web/app.js`, `web/index.html`, `web/gallery_module.js`):** Fixed `extractAndApplyImageMetadata()` to load `mainPreview.src` via `/api/gallery/media?root=...&path=...` when adopting images from secondary Gallery roots or subfolders (fixing the broken preview icon), and renamed `Load parameters into Cockpit` to **Load parameters into Images**.

* **v3.03:**
  * **Gallery — Lightbox Audio-Stage Visibility Fix (`web/style.css`):** Added `.gal-lb-audio-stage[hidden] { display: none !important; }` so `display: flex` no longer overrides the `hidden` attribute and hides the audio player properly when viewing images or videos in the Lightbox.

* **v3.02:**
  * **Gallery — Audio Lyrics Viewer, Local Whisper (GPU) & Headless Folder Fallback (`modules/gallery_indexer.py`, `modules/music_maker/srt_translate.py`, `web/index.html`, `web/gallery_module.js`, `web/style.css`):** Added an Audio Lyrics panel in the Gallery Lightbox Inspector reading embedded `Plenio FLAC` metadata, audio tags, and `.srt`/`.lrc`/`.txt` sidecars with clickable seekable cues; added local `faster-whisper` transcription (`/api/gallery/audio_lyrics/detect`) with a language selector (`Auto / EN / DE / FR / ES`) and sidecar saving (`/api/gallery/audio_lyrics/save`); enabled automatic CUDA GPU detection (`small` → `base` on `float16` with CPU fallback), model caching, and instrumental hallucination filtering in `srt_translate.py`; and added a `window.prompt` folder-path fallback for `+ Folder` in browser/headless mode.

* **v3.01 (includes v2.97 – v3.01):**
  * **Gallery — Workflow Badge, Hover Top Bar, Full-Viewport Lightbox & File/Format Chips (`web/index.html`, `web/gallery_module.js`, `web/style.css`):** Added hover-only `WF ✓` / `WF ✕` badges on gallery cards (and inline `.gal-row-wf-badge` in `mode-rows`) grouped with `⚡` and `★`/`☆` in a single `.gal-card-top-bar` row; expanded `.gal-lightbox-dialog` to `calc(100vw - 16px)` × `calc(100vh - 16px)` with `8px` padding so opened images fill nearly the entire window; and replaced `#galLbMetaRow` with a dedicated **Datei & Format / File & Format** chip box (`#galLbFileInfoWrap`) below **Tech & LoRAs** showing resolution, `MP`, aspect ratio (`formatAspectRatio()`, e.g. `4:5`), file size, and date.

* **v2.96:**
  * **VideoMaker — Model Download Progress & Size Fix (`modules/video_models.py`, `modules/video_maker.py`, `web/style.css`):** Fixed `size_gb` for `minimax_h3_video_vae_fp16.safetensors` (`0.4` → `4.85` GB) and `minimax_h3_audio_vae_fp32.safetensors` (`0.3` → `0.56` GB), added upfront `_probe_remote_size()` total-byte probing, state reset, and retry byte rollback in `_download_worker()` / `download_chunk()` so download progress no longer jumps to `100%` early, and styled `.vm-modals-root .progress-wrap` / `.progress-bar` so the modal progress bar is visible.

* **v2.95:**
  * **Library — „🌐 All Folders“ Overview (`modules/gallery_indexer.py`, `web/gallery_module.js`):** Added a virtual **🌐 Alle Ordner / 🌐 All Folders** (`root=all`) option at the top of `#selGalRoot` when multiple roots are mounted, aggregating items, counts, filtering, sorting, pagination, and rescans across all roots while hiding the folder tree and routing per-item actions (favorites, Purgatory, notes, delete, watermark, open folder, clean PNG) to each item's `root`.

* **v2.94:**
  * **Image Studio — Full-HD Layout Fixes (`web/style.css`):** Scoped under `@media (max-width: 1920px)` (leaving `> 1920px` monitors untouched), `.prompt-hub-toolbar` wraps cleanly into two rows so the mode/category `<select>` no longer overlaps the `Auto` checkbox and `💾 Speichern` is no longer clipped, and `#cardLora .card-header` stays on a single line so the collapse chevron (`▾`) no longer wraps.

* **v2.93:**
  * **Watermark Studio — X/Y Position Fine-Tuning (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):** Added percentage **Offset X** and **Offset Y** sliders (`-25%` to `+25%`, `0.5%` step) plus a `↺ 0` reset button, with live canvas preview, `localStorage` persistence (`ta_gal_wm_prefs_v1`), and matching backend placement in `watermark_items()` for both text and logo modes.

* **v2.92:**
  * **Gallery — Stale Purgatory Cleanup & Watermark Visibility Fix (`modules/gallery_indexer.py`):** `scan_and_index()` now prunes stale paths from `self._purgatory` (`purgatory.json`) when files no longer exist on disk, and `watermark_items()` explicitly removes newly created `*_wm.<ext>` outputs from `self._purgatory` so recreated watermark files are never hidden in Purgatory.

* **v2.91:**
  * **VideoMaker — Line-by-Line Storyboard & LM Studio Support (`modules/video_maker.py`):** Multi-line instructions in the Storyboard Assistant (`vm_aiIdeaInput`) are now split into one scene per non-empty line instead of duplicating the entire text block into every scene; added **LM Studio** (`lms_url` / `LMStudio/...`) support to `generate_ai_storyboard_director()` alongside Ollama and Gemini.

* **v2.89:**
  * **Watermark Studio — Persistent Logo & Settings (`web/gallery_module.js`):** Persisted the selected PNG/WebP logo (`logoDataUrl` + filename) and all Watermark Studio settings (mode, text, font, position, color, opacity, size, and keep-metadata toggle) in `localStorage` (`ta_gal_wm_prefs_v1`) so they survive reloads and restarts.

* **v2.88:**
  * **Watermark Studio — Optional Prompt & Metadata Preservation (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):** Added a `#chkGalWmKeepMeta` checkbox (unchecked by default so exported `*_wm` copies strip prompts/metadata unless opted in); when enabled, PNG text chunks (`PngInfo`) and JPEG/WebP `exif` data are preserved.

* **v2.87:**
  * **Watermark Studio — Immediate Gallery Refresh (`modules/gallery_indexer.py`):** Reset `self._last_scan_ts = 0.0` in `watermark_items()` before `self.scan_and_index(force=False)` so the 2.5s scan cooldown no longer skips newly created `*_wm.<ext>` copies, making them appear in the Gallery immediately after clicking **Apply (Copy)**.

* **v2.86:**
  * **Watermark Studio — Text Font Selector (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):** Added the Image module's 9-font selector (`#selGalWmFont`: Caveat, Roboto, Quicksand, Young Serif, Oswald, Impact, Comic, Pixelify, Alumni Sans) to Watermark Studio's **📝 Text** tab, backed by `GET /api/gallery/font` (`FontFace` live canvas preview) and `_find_font_file()` / `ImageFont.truetype()` in `watermark_items()`.

* **v2.85 (includes v2.76 – v2.85):**
  * **Gallery — Boolean Search, Duplicate Finder, Watermark Studio (Live Preview & PNG Logo) & UI/Docs (`modules/gallery_indexer.py`, `web/index.html`, `web/gallery_module.js`, `README.md`, `TODO.md`):** Added Boolean Search (`AND`, `OR`/`|`, `"exact phrases"`, `-exclusions`), exact SHA-256 **Duplicate Finder** (`👯 Duplicates`) with uncropped `220px` previews and Purgatory cleanup, non-destructive **Watermark Studio** (`💧 Watermark` via **`☑ Select (Ctrl+Click)`** or directly inside the **Lightbox**) with live canvas preview, **Text** & **PNG/WebP/SVG Logo Stamp** modes, progress bar, and fast incremental indexing; moved `galStatsBadge` to the right end of the toolbar, credited **Wotan** in *Special Thanks*, and added the **Safe Updates & Private Data (`data/`)** section to `README.md`.

* **v2.75:**
  * **VideoMaker — Single-Scene Resolution, FPS & Seed Fix (`web/video_module.js`):** Fixed `renderSingleScene()` to read `selResolution`, `selFps`, and `getEffectiveVideoSeed()` instead of nonexistent element IDs (`selectResolution`/`selectFps`/`inputVideoSeed`), ensuring single-scene renders honor the chosen format, FPS, and seed.

* **v2.74:**
  * **MusicMaker — YuE2 Checkpoint Depth Check, Writable Folder Guard & `HF_ENDPOINT` Support (`modules/music_maker/music_service.py`, `web/music/app.js`, `TODO.md`):** Added safetensors header inspection for YuE2 checkpoint layer counts (warning on >28-layer checkpoints like 4.6B and blocking mismatched music/text halves), added reliable `_is_dir_writable()` probing to skip read-only ComfyUI model folders with clear error messages, added `HF_ENDPOINT` mirror support for Hugging Face model downloads, and added optional Plenio 2.0+ items (SSE stream, AAC/M4A export, `yue2-daw`) to `TODO.md`.

* **v2.73 (includes v2.69 – v2.73):**
  * **VideoMaker — Storyboard Keyframes, UI Handler Exports, Browse Buttons & Scene Persistence (`modules/video_comfy.py`, `web/index.html`, `web/video_module.js`):** Fixed `NGContextImage` prompt validation errors (`"content": "composition"` instead of `"scene"`), exported inline-called Storyboard/VideoMaker handlers (`deleteScene`, `renderSingleScene`, `triggerSceneImageUpload`, `removeSceneFrame`, `cancelActiveRender`, etc.) from the IIFE onto `window`, added compact left-aligned **📂 Browse / 📂 Durchsuchen** buttons directly below all VideoMaker image dropzones, and added `saved_at` timestamp sync + `pagehide` `keepalive` flushing so deleted/edited scenes persist reliably across restarts.

* **v2.68:**
  * **Stability, Range Streaming, Limits & Frontend Hardening (`modules/discord_gif.py`, `modules/music_maker/`, `modules/video_*.py`, `modules/updater.py`, `web/`):** Added a `600s` ComfyUI polling timeout in DiscordGIF, fixed HTTP `bytes=-N` suffix ranges, tightened local audio fallback matching, and added `_history_lock` in MusicMaker; added frame/FPS & ZIP extraction limits in `video_comfy.py` and `updater.py`, newline filtering in `video_stitcher.py`, bounded `_whisper_cache` (32 entries), replaced `mktemp` in `wsl_vocal_align.py`, and added `encodeURIComponent` + `_safeHrefUrl()` in the frontend.

* **v2.67:**
  * **Non-Breaking Security, Bug & Concurrency Hardening (`server.py`, `comfy_client.py`, `modules/`, `web/video_module.js`, `web/gif_module.js`):** Fixed missing `base64`/`copy` imports and `uvr_stems/` stem-deletion matching + `utf-8-sig` SRT reads in MusicMaker, removed stray `super().do_GET()` in `video_maker.py` and `KNOWN_LORA_TRIGGERS` shadowing in `comfy_client.py`, hardened write-target filenames against path traversal (`video_maker.py`, `discord_gif.py`, `updater.py`), escaped extension/Tenor card DOM output (XSS), switched `voice_swap.py` worker args to JSON `sys.argv`, added `TA_WSL_PYTHON`/auto-detection in `srt_translate.py`, and secured atomic JSON writes with unique temp filenames and locks.

* **v2.66:**
  * **Style Mixer — Active LLM Badge (`web/index.html`, `web/style_library.js`):** Added a live `#styleMixerLlmBadge` pill in the **🎨 Style Mixer** bar displaying the currently selected Cockpit LLM before clicking **✨ AI Mix**, syncing automatically on `#selLLMModel` changes.

* **v2.65:**
  * **Style Library — Multi-Select Style Mixer & AI Blend (`modules/style_library.py`, `web/style_library.js`, `web/index.html`, `web/style.css`):** Added a non-breaking **➕ Mix** toggle on style cards (up to 4 styles) with per-style weight selectors (`0.4×`–`1.4×`), **🔗 Combine** (weighted join + deduplicated Negative Prompts), and **✨ AI Mix** (`POST /api/styles/mix` to blend styles into a contradiction-free hybrid prompt with offline fallback).

* **v2.64:**
  * **SHA-256 Checksum Docs & Auto-Updater Verification (`README.md`, `modules/updater.py`):** Added a collapsible **Check SHA-256 in PowerShell** (`Get-FileHash`) guide under *Option A: Standalone Windows Release*, and updated the built-in GitHub auto-updater to automatically download and verify the matching `.sha256` release asset before extracting updates.

* **v2.63:**
  * **Prompt & Style Randomizers — Remove Redundant "Off" Mode (`web/index.html`, `web/prompt_library.js`, `web/style_library.js`):** Removed the `Off`/`Aus` option from `#selRandomPromptMode` and `#selRandomStyleCategory` so **🎲 Prompts**, **🎨 Styles**, and **Auto** are always directly usable; enabling Workflow-LLM now simply unchecks **Auto** instead of locking the prompt randomizer.

* **v2.62:**
  * **AI Style Pick Improvements (`modules/style_library.py`, `web/style_library.js`):** Reduced the LLM candidate catalog to a compact, pre-scored & category-diverse subset (max 90 styles) for smaller local context windows, replaced naive substring fallback matching with stopword-filtered whole-word scoring (`title`/`category`/`tags` weighted higher than `additional`), and distinguished `no_llm` vs. `bad_response` (`tried_model`) in the status header.

* **v2.61:**
  * **AI Extract Cancel Button (`web/index.html`, `web/prompt_library.js`):** Added a localized **Cancel / Abbrechen** button (`#btnExtractCancel`) inside `#promptExtractPanel` to close the panel directly.

* **v2.60:**
  * **LM Studio Model ID Resolution (`modules/prompt_library.py`):** Added `_resolve_lmstudio_model()` in `call_configured_llm()` to match Cockpit/ComfyUI model names against LM Studio's live `/v1/models` IDs (handling `/` vs `_` differences and JIT model loading) for **🪄 Extract** and **✨ AI Pick**.

* **v2.59 (includes v2.52 – v2.59):**
  * **LLM Model Persistence & Vision Validation (`web/app.js`, `server.py`):** Prevented `checkLLMStatus()`, `setLLMMode()`, and `loadLLMModelsFromComfy()` from overwriting saved local `T2I`/`I2I` models with cloud models (e.g. `Gemini/...`) or `data.models[0]` during transient local server timeouts, preferred local/vision defaults, fixed `restoreState` ordering, added a `⚠️ Not a Vision Model` badge warning in `I2I` mode when a non-vision model is selected, and increased the local LLM health-check timeout to `2.0s`.
  * **Modular Prompt Builder, AI Extract & AI Style Pick (`modules/prompt_library.py`, `modules/style_library.py`, `web/prompt_library.js`, `web/style_library.js`, `web/index.html`, `server.py`):** Added **🧩 Builder** (categories, option chips, `AND`/`OR`/`NOT` tag rules, JSON merge/export with Cancel button), **🪄 Extract** (text/image → Builder blocks via configured Cockpit LLM), **✨ AI Pick** (top-3 matching style recommendations with offline fallback), full DE/EN localization, `#txtPrompt` selector fix, and a **"Remember this choice"** checkbox (`confirm_close: false` via `/api/config`) in the Close Cockpit modal.

* **v2.50:**
  * **Style Library — Edit Custom Styles (`web/style_library.js`, `web/index.html`, `modules/style_library.py`):** Added a **`✏️` Edit** button for custom styles in the **Style Library** modal to edit title, style text (Additional Prompt), Negative Prompt, category, and tags and save changes in-place while preserving list order.

* **v2.49 (includes v2.39 – v2.49):**
  * **Image Studio — Civitai-Ready PNG Export & Drop Fix (`server.py`, `web/index.html`, `web/app.js`):** Added **🏷️ Civitai Export** (editable A1111 `parameters` modal, `TASamplerPreset`/`TAModelPreset`/`LoraManager` resolution, non-blocking AutoV2 SHA256 hashing with native WSL/Windows `comfy_root` detection, **Keep ComfyUI workflow** off by default, native Save As + centered theme-matched saved dialog) and **Auto-embed Civitai metadata** in **💾 Export** (with DE/EN `(?)` help), plus scoped `#dropOverlay` handlers to `#moduleImageView`.
  * **VideoMaker — Opt-In Enhancements & Fixes (`modules/video_models.py`, `modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`):** Added optional **Pika H3 Flex (6-Step)** LoRA, opt-in `ComfyUI-sol-attn` H3 memory patches, **Retake Range (MiniMax H3 Stitch)**, Resolution & Format `?` help popover, `To VideoMaker` image adoption fix, and Morph duration/reset global handlers.

* **v2.38:**
  * **Remove In-App Changelog from MusicMaker (`web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`, `modules/music_maker/music_service.py`):** Removed the collapsible Changelog / Version History box, Markdown renderer, i18n strings, and `/api/changelog` endpoint from MusicMaker Settings (changelog and release notes are maintained on GitHub).

* **v2.37:**

* **v2.36:**
  * **MusicMaker Top-Layer `?` Tooltips & RVC/Applio Hint (`web/music/app.js`, `web/music/style.css`, `web/music/i18n.js`):** Switched `#globalTooltip` to `popover="manual"` so `?` tooltips render above open `<dialog>` modals (e.g. Settings), added hover + click-to-pin behavior matching the Image module's `.help-popover`, and clarified in `tip_voice_swap` that Applio is expected at `%LOCALAPPDATA%\Applio` (or `APPLIO_PATH`).

* **v2.35:**
  * **Fix `"DISABLED"` Prompt Collision (`server.py`):** Filtered out `TA Smart LLM Status` `ShowText|pysssss` nodes (`2115`, `2116` / `"DISABLED"`) in `handle_extract_image_params`, targeting node `1108` (`"Generated Prompt"`), following `KSampler.inputs.positive`, and skipping negative `CLIPTextEncode` nodes.

* **v2.34:**
  * **Load Generated Image2Prompt / LLM Prompts (`server.py`):** Updated `handle_extract_image_params` so **Load Parameters** prioritizes the generated prompt (`ShowText|pysssss`, sidecar `.txt`, or `CLIPTextEncode`) over `TAPromptHub` whenever `TAPromptController` is not `Manual Only` or `TASmartLLM` is enabled.

* **v2.33:**
  * **Library Modal Action Buttons Fix (`web/style.css`):** Scoped `width: 100%` to `.prompt-hub-toolbar .prompt-tb-btn` so `⭐`, `Use`, and `🗑️` buttons in the Prompt & Style Library modals stay compact and visible side-by-side.
* **v2.32:**
  * **Sidecar `.txt` Prompt File Off by Default (`web/index.html`, `web/app.js`, `server.py`, `comfy_client.py`):** Disabled **Save prompt as .txt file** (`save_txt_main`) by default for new setups and API calls (existing saved user preferences are preserved).

* **v2.31:**
  * **Consistent Sidecar `.txt` Explorer Ordering (`server.py`):** Set each generated sidecar `.txt` prompt file's modification timestamp to `img_mtime + 0.1s` after image saving/syncing/overlays so Windows Explorer sorted by *Date modified (ascending)* always lists the image first followed by its `.txt` file.

* **v2.29:**
  * **LoRA Stack & SeedVarianceEnhancer Defaults (`web/index.html`, `web/app.js`):** Set **Match Model** as the default filter in **LoRA Stack**, and automatically enable **Auto-preset per model** when activating **SeedVarianceEnhancer**.
  * **Additional Prompt Default & 1-Click Reset (`web/index.html`, `web/style_library.js`):** Added **`↺ Default` / `↺ Standard`** next to *Quality & Style* to restore `"This image is a masterpiece. The subject is sharply depicted with outstanding detail."` in 1 click (with `Shift+Click` for custom defaults).
  * **Legacy Workflow `Load Parameters` Fixes & Cleanup (`web/app.js`, `assets/`):** Improved client-side PNG prompt extraction for older workflows (`FluxGuidance`, `StringConcatenate`, `TAPromptController`, `CLIP TE neg`), preserved your current `FILENAMES & FOLDERS` settings on **Load Parameters**, and removed unused `assets/Modul-Image-1.jpg`.

* **v2.22:**
  * **Style Randomizer & Fooocus Style Library (`modules/style_library.py`, `web/style_library.js`, `data/styles_builtin.json`, `THIRD_PARTY_NOTICES.md`):** Added 274 built-in styles derived from `lllyasviel/Fooocus` (`sdxl_styles/*.json`, GNU GPL-3.0) with full attribution, persistent `data/user_styles.json`, and Fooocus JSON / A1111 CSV / TXT import.
  * **Grid-Aligned `🎲 Prompts` & `🎨 Styles` Toolbars (`web/index.html`, `web/style.css`, `web/prompt_library.js`, `web/style_library.js`, `web/app.js`):** Stacked both single-line toolbars below `#txtNegPrompt` using a shared 5-column CSS Grid (`🎲 Prompts` + `📚 Library` and `🎨 Styles` + `🎨 Library` + `💾 Save`, each with optional `Auto`-roll), updated the DE/EN `?` help box, and refreshed `README.md` (`assets/Modul-Image-2.jpg`).
* **v2.18:**
  * **Formatted Update Release Notes (`web/index.html`, `web/style.css`, `web/app.js`):** Rendered GitHub release notes in the Update modal as clean, XSS-safe formatted HTML (headings, bullet lists, bold/italic, code pills, blockquotes) instead of raw Markdown text.

* **v2.17:**
  * **Image Module: Random Prompt Generator & Prompt Library (`modules/prompt_library.py`, `web/prompt_library.js`, `data/prompts_builtin.json`, `data/prompt_packs/community_apache2.json`, `data/prompt_wildcards.json`):** Added a DE/EN-localized toolbar below the Negative Prompt (`🎲 Random` with `Off / Database / Wildcards / AI (LLM)` modes, optional `Auto`-roll on `GENERATE IMAGE`, `📚 Library`, and `💾 Save`), 435+ curated prompts across 8 categories (35 built-in + 400 Apache-2.0 community prompts), offline wildcards, persistent `data/user_prompts.json` + favorites, JSON/CSV/TXT import, JSON export, and an option to preserve existing Additional/Negative prompts.
  * **Smart `AI (LLM)` & Safeguards (`modules/prompt_library.py`, `web/app.js`):** `AI (LLM)` uses the exact model selected in `LLM (LOCAL / CLOUD)` (stripping ` [Vision]` tags, freeing ComfyUI VRAM via `/free` before local calls, `/no_think`, `180s` timeout, and unloading local LLMs afterward), is greyed out when offline, locks `GENERATE IMAGE` immediately on click, and mutually sets workflow `T2I`/`I2I` to `LLM Off` when Randomizer/Library prompts are used (plus updated `?` help in DE & EN).

* **v2.03:**
  * **Auto-Updater Progress & Disconnect Handling Fix (`modules/updater.py`, `web/app.js`):** Fixed a race condition in `start_install()` that could cause the first `/api/update/status` poll to return `idle` (`0%`), and updated `pollInstallStatus()` to surface server disconnects (`update_connection_lost`) or restart transitions instead of silently hanging at `0%`.
  * **Note for existing users (v1.94 – v2.01):** If the 1-click auto-updater hangs at `Installing… 0%`, click **Open on GitHub**, download `tA-Studio-Cockpit_v2.03_win64.zip`, and replace `StudioCockpit.exe` once manually (`data/` and settings are preserved).

* **v2.01:**
  * **MusicMaker: MiniMax Music 3 Engine (Plenio 2.0):** Added opt-in **MiniMax Music 3** (`minimax-song` via Plenio Song API v2, `review: []` with Song Sheet `lyrics_from` + `lyrics` forwarding and `YuE2-Song.json` fallback) in MusicMaker (`modules/music_maker/comfy_client.py`, `modules/music_maker/music_service.py`), with a **Song Engine (`YuE2` | `MiniMax Music 3`)** selector in `#plenio2Card` (`web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`).
  * **MusicMaker: `⚙️ Models & Status` Tab & 1-Click Downloader:** Moved the Plenio Model Check from Settings into a dedicated `⚙️ Models & Status` tab with localized DE/EN `?` model tooltips (`modelTips`), direct ComfyUI model-folder readiness verification (`/models/diffusion_models`, `/models/text_encoders`, `/models/vae`) that disables **MiniMax Music 3** until all 3 weights are installed, and 1-click Hugging Face downloads (`POST /api/music/plenio/download`, `GET /api/music/plenio/download_status`) with WSL/Windows path resolution and automatic engine unlock on completion.
  * **MusicMaker: Clean Song-Title Filenames:** Updated Plenio v2 / MiniMax Music 3 downloads (`_download_plenio_v2_media()`) to use the Song Sheet title (`YYYY-MM-DD <title>.<ext>`) without the `v2_<timestamp>_` prefix.
* **v1.94:**
  * **Opt-In Plato's Keys Support (`TA-FLEXMOD-LLM_v2.93.json`):** Added opt-in `PlatosKeyPatchCLIP` (`ComfyUI-H3-Text-Encoders`) and `plato_keys.Load` / `plato_keys.PatchCLIP` (`ComfyUI-PlatoKeys`) workflow integration (bypassed by default for zero breaking changes, bundled in `StudioCockpit.spec`), ComfyUI V1/V3 `COMBO` key discovery (`GET /api/plato_keys`), pre-flight encoder compatibility checks & dimension-error translation, 1-click optional node installation, Hugging Face `.safetensors` key downloader (`POST /api/plato_keys/download`) with native Windows + WSL + `extra_model_paths.yaml` support, collapsible **🔑 Plato's Key (Opt-in)** UI + Settings manager, DE/EN `?` help, and amber restart banners.
  * **Native Themed Preset Editors:** Replaced the `iframe` Model & Sampler Preset Editors with native theme-aware StudioCockpit modals (`#nativeModelPresetEditor`, `#nativeSamplerPresetEditor`) supporting drag-and-drop reordering, centered themed confirmation dialogs (`#cockpitConfirmModal`), explicit JSON save/restart hints, proper card scrolling, an in-editor **Restart ComfyUI** button in the Model Preset Editor, and persistent tracking of deleted default presets (`deleted_default_model_presets`, `deleted_default_sampler_presets` in `server.py`).
  * **ComfyUI Restart & UI Polish:** Added a **Restart ComfyUI** toolbar button (`#btnRestartComfy`, `POST /api/restart_comfy`) and `POST /api/comfy/restart` preferring ComfyUI-Manager's `/api/manager/reboot` with graceful `SIGTERM`/`taskkill` + relaunch fallback (Windows & WSL), exact-first model quick-pill highlighting, and unified downward `▾` collapsible arrows (`web/style.css`).

* **v1.74:** Fixed a WinForms/WebView2 UI thread deadlock in `on_closing()` (`server.py`) by dispatching `window.__requestCloseConfirm()` asynchronously via `threading.Timer` so the themed close confirmation modal remains fully clickable.
* **v1.73:** Moved the collapse/expand arrow (`▾`) from the Prompt Controller card header directly onto the **Delimiter** label (`.field-collapsible` in `web/index.html`, `web/style.css`, `web/app.js`), collapsed by default.
* **v1.72:** Replaced the native Windows close confirmation dialog with a themed in-app modal (`#confirmAppCloseModal` in `web/index.html`, `web/app.js`, `POST /api/app/confirm_close` in `server.py`) matching the active Cockpit theme and DE/EN UI language.
* **v1.71:** Made the **Prompt Controller** **Delimiter** field collapsible via the standard header chevron (`▾`, collapsed by default while keeping **Controller Mode** visible) in `web/index.html`, `web/style.css`, and `web/app.js`.
* **v1.70:** Stacked the Gallery Lightbox **Filmstrip** and **Full View** buttons vertically and anchored `.gal-lb-hud-right` with `margin-left: auto` (`web/style.css`) so **`✕ Vollbild schließen` / `✕ Exit Full View`** stays consistently at the top-right in Pure View.

* **v1.69:** Added labeled DE/EN **Filmstrip** and **Full View / Pure View** buttons in the Gallery Lightbox with a clearly visible **`✕ Vollbild schließen` / `✕ Exit Full View`** state (`web/index.html`, `web/style.css`, `web/gallery_module.js`), plus a configurable **Close Confirmation** dialog (`confirm_close`, enabled by default) in Settings and `server.py` (`on_closing`).
* **v1.68:** Fixed the Gallery Lightbox left navigation button (`.gal-lb-prev`) hit area in `web/style.css` by adding `z-index: 6` to `.gal-lb-nav` so `.gal-lb-canvas` no longer overlaps it.
* **v1.67:** Suppressed transient `Failed to fetch` / disconnect error toasts during the auto-updater restart (`web/app.js`, `web/video_module.js`), keeping the progress/restarting state visible while `window.__studioUpdating` is active.
* **v1.66:** Added a pre-flight VAE check in `/api/generate` (`server.py`) verifying `vae_name` and `/models/vae` availability for the active `TAModelPreset`, plus a clear error translation for `'NoneType' object has no attribute 'decode'` when a preset's VAE is missing or invalid.
* **v1.65:** Added an optional **Extra Models & LoRAs Folder** (`extra_models_dir`) with **Browse / Durchsuchen** in ComfyUI Settings (`web/index.html`, `web/app.js`, `server.py`), generating a separate `data/studio_extra_model_paths.yaml` passed via `--extra-model-paths-config` on launch (supporting Windows & WSL paths without overwriting existing `extra_model_paths.yaml` files).
* **v1.64:** Fixed the **Browse / Durchsuchen** button in VideoMaker's Models modal by implementing `POST /api/video/browse_folder` in `modules/video_maker.py` (`_pick_folder_dialog` with `pywebview`, PowerShell `FolderBrowserDialog`, and `tkinter` fallbacks) so users can select custom model/LoRA folders on any drive.
* **v1.62:** Added inline `?` help toggle buttons and localized DE/EN help boxes (`helpPromptController`, `helpLLM`) to **Prompt Controller** and **LLM (Local / Cloud) – T2I & I2I** (`web/index.html`, `web/app.js`).
* **v1.61:** Fixed per-provider LLM availability checks in `web/app.js` (`checkLLMStatus`, `updateLLMModelBadge`), added automatic fallback to an available model, marked unreachable provider models as `offline` in the dropdown (`web/style.css`), and blocked generation with a clear toast if the selected LLM provider is offline.
* **v1.60:** Fixed the Windows auto-updater (`server.py`, `modules/updater.py`, `web/app.js`) to cleanly terminate the app process, run a silent PowerShell update script without opening Windows Terminal, strip inherited PyInstaller `_MEIPASS*`/`_PYI_*` variables on relaunch, and suppress transient `"Failed to fetch"` toasts during restart.
* **v1.57:** Rebuilt the distribution package with the updated **`studio-cockpit`** skill (`video adopt-audio`, `video adopt` upload fallback, and corrected `first_frame` / `audio_file` `/api/video/uploads/...` URL docs).
* **v1.56:** Added the unified **`studio-cockpit`** Antigravity skill (`.agents/skills/studio-cockpit/`) covering **Image Studio**, **VideoMaker**, **MusicMaker**, and **DiscordGIF** (including cross-module pipelines), and bundled it into `dist\tA-Studio-Cockpit\antigravity\skills\` and the release ZIP (`build_dist.bat`).
* **v1.55:** Bundled the `music-maker` Antigravity skill into `dist\tA-Studio-Cockpit\antigravity\skills\music-maker` and the release ZIP (`build_dist.bat`), with setup instructions in `README.md` for standalone `.exe` users.
* **v1.54:** Switching to the **History** tab in **MusicMaker** (`web/music/app.js`) now automatically refreshes the song list (`loadHistory()`), and added the `.agents/skills/music-maker/` skill + CLI client for direct `/api/music/*` integration.
* **v1.53:** Updated the **Fine-Tuning & Finish** help text (`help_tuning_html` in `web/app.js`, DE & EN) to match the **Upscale & FX** tab and cover SeedVR2 upscaling, sharpening, and film grain.
* **v1.52:** Added consistent icons to all VideoMaker tabs (`web/video_module.js`) and moved **Morph & Transform** after **Lipsync Studio** (`web/index.html`).
* **v1.51:** Fixed `.frame-box-label` wrapping for VideoMaker's Start Frame label (`web/style.css`) and wired Gallery's **DiscordGIF** button (`web/gallery_module.js`, `web/gif_module.js`) to open the **AI GIF** tab with the selected image loaded.
* **v1.50:** `sendImageToVideoMaker` (`web/video_module.js`) now populates both the **Quick Clip** and **Long Clip** first-frame slots simultaneously when sending an image to VideoMaker.
* **v1.49:** Fixed `sendImageToVideoMaker` not switching to the **Quick Clip** tab (`#vm_tabs button[data-tab="quick"]`) and updated `/api/video/adopt_studio_image` + Gallery Lightbox (`web/gallery_module.js`, `modules/video_maker.py`) to resolve `/api/gallery/media?root=...&path=...` and relative gallery paths.

* **v1.48:** Fixed `sendImageToVideoMaker` in `web/video_module.js` so images sent from Gallery, Image Studio, or DiscordGIF render immediately in the **Quick Clip** first-frame (and **Lipsync** portrait) dropzone.
* **v1.47:** Switched `app.ico`, `web/favicon.ico`, `web/logo.png`, and `assets/branding/logo_tA.png` to the original connected 3D glassmorphic **`tA` squircle logo**.
* **v1.46:** Replaced the placeholder palette emoji and legacy icon with the new sharp 3D glassmorphic **`tA` App Logo** (`app.ico`, `web/favicon.ico`, `web/logo.png`, `web/index.html`, `web/style.css`, bundled in `StudioCockpit.spec`).
* **v1.44:** Added optional **BExplains RefPacks / MiniMax H3 RefPacks** support in **VideoMaker** (opt-in, reuses existing H3 models without extra AI downloads; Quick Clip & Long Clip UI + `/api/video/refpacks/*` endpoints).
* **v1.43:** Added optional custom output folder settings for **VideoMaker** and **MusicMaker** (ordered **VideoMaker → MusicMaker → DiscordGIF** in Settings).
* **v1.42:** Renamed the Image Studio **Upscale** tab to **Upscale & FX** so users immediately see where SeedVR2, sharpness, and film grain live (`web/index.html`, `web/app.js`).
* **v1.41:** Changed default application language to **English (`en`)** across all modules (German remains selectable in Settings).
* **v1.40:** Hid `#emptyState` and showed `#mainPreview` when loading an image from the session filmstrip/gallery (`web/app.js`).
* **v1.39:** Disabled artist signature overlay by default and removed the prefilled `thomo.ART` signature text (`web/index.html`, `web/app.js`).
* **v1.38:** Fixed broken initial preview image icon in the standalone `.exe` by showing the empty-state prompt canvas on startup (`web/index.html`).
* **v1.37:** Switched project license to **GNU GPL v3.0** (`LICENSE`, `NOTICE`, `README.md`) and added the **Credits & Acknowledgements** section (`HammelArt-Atelier`, `Plenio Music Production System`, VideoMaker workflow references).
* **v1.36:** Expanded the **Integrated Studio Modules** documentation in `README.md` with balanced module overviews, collapsible `<details>` sections, and a live UI screenshot (`assets/screenshot.jpg`).
* **v1.35:** Hardened updater download URLs to official GitHub domains, added 256 MB `do_POST` payload cap (`HTTP 413`), added `requirements.txt`, automatic `.sha256` checksums in `build_dist.bat`, and GitHub bug report template.
* **v1.34:** Added infinite scroll auto-loading to Gallery.
* **v1.33:** Added **Prompt to T2I** button in Gallery Lightbox.
* **v1.32:** Added multi-root parameter loading and **Use as I2I** button in Gallery Lightbox.
* **v1.31:** Persisted selected gallery root folder across restarts.
* **v1.30:** Resolved wired text nodes and `UnetLoaderGGUF` in gallery metadata.
* **v1.23–v1.29:** Persisted active studio module, explicit permanent delete buttons, gallery shortcuts modal, themed delete confirmation modal, user-only custom folders in sidebar, selectable Lightbox prompt text, LLM/I2I sidecar prompt extraction, and auto-contrast text overlays.
* **v1.21–v1.22:** Security hardening (path traversal, Zip-Slip, command/filter injection, `Host`/`Origin` validation, `ALLOWED_CONFIG_KEYS` whitelist, download caps) and repository cleanup.

</details>

👉 Detailed release notes: [CHANGELOG.md](CHANGELOG.md)

---

## 💬 Feedback, Feature Requests & Bug Reports

StudioCockpit is actively developed — your feedback, workflow ideas, and bug reports help decide what gets built next!

* **💡 Ideas, Questions & Showcases:** Start a thread in **[GitHub Discussions](https://github.com/tmode-1960/TA-StudioCockpit/discussions)** to share feedback, ask setup questions, or show what you created.
* **✨ Feature Requests:** Have a concrete feature or ComfyUI workflow in mind? Open a **[Feature Request](https://github.com/tmode-1960/TA-StudioCockpit/issues/new?template=feature_request.yml)**.
* **🐛 Bug Reports:** Found a bug or unexpected behavior? Submit a **[Bug Report](https://github.com/tmode-1960/TA-StudioCockpit/issues/new?template=bug_report.yml)** (console logs and module info help us fix it fast).

---

## 🙏 Credits & Acknowledgements

* **Integrated Concepts & Workflow References:**
  * **[HammelArt-Atelier](https://github.com/HammelArt/HammelArt-Atelier)** — Inspiration and feature concepts behind the **Gallery** module.
  * **[Plenio Music Production System](https://github.com/jplenio/Plenio-Music-Production-System)** — Reference templates and concepts behind the **MusicMaker** module.
  * **VideoMaker Workflow Base:** Built around ComfyUI **MiniMax H3 / Wan 2.2** video & lipsync workflows (including `minimaxH3Lipsync_v41.json` as reference).
  * **[BExplains ComfyUI-RefPacks](https://github.com/BExplains/ComfyUI-RefPacks) & [ComfyUI-MiniMax-H3-RefPacks](https://github.com/BExplains/ComfyUI-MiniMax-H3-RefPacks):** Optional reusable VAE-cached reference packs & role-aware MiniMax H3 prompting support in VideoMaker.
  * **VideoMaker H3 Extensions:** **[ComfyUI-MiniMaxH3-Director](https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director)**, **[comfyui-obvpm](https://github.com/chanon/comfyui-obvpm) / [comfyui-obvpm-timeline](https://github.com/chanon/comfyui-obvpm-timeline)**, and **[ComfyUI-Minimax-H3-Continuation](https://github.com/ttulttul/ComfyUI-Minimax-H3-Continuation)** (MIT).
  * **[comfyui-vrgamedevgirl](https://github.com/vrgamegirl19/comfyui-vrgamedevgirl)** — Conceptual inspiration for the H3 Two-Pass workflow (no code copied).
  * **CEA808 (Prompt Creator):** Inspiration behind the **Modular Prompt Builder**, rule-based tag dependency system (`AND`/`OR`/`NOT`), **AI Block Extraction**, and **AI Style Pick** concepts.
* **Bundled Prompt & Style Datasets:** **[lllyasviel/Fooocus](https://github.com/lllyasviel/Fooocus)** (274 built-in styles, GPL-3.0) and **[groloch/stable_diffusion_prompts_instruct](https://huggingface.co/datasets/groloch/stable_diffusion_prompts_instruct)** (400 community prompts, Apache-2.0) — see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
* **Core Ecosystem & Backends:** ComfyUI, MiniMax H3, Wan 2.2, Wav2Vec2, Demucs, `YuE2-Song`, `faster-whisper`, Applio (RVC), FFmpeg, and the integrated community ComfyUI node packs (full list with repository links in the **Models → Nodes** tab).
* **Special Thanks:** **Wotan** for extensive testing, bug reports, and valuable feedback.

---

## 📄 License

Copyright © 2026 Thomas Möhrling (thomo.ART)  
Licensed under the **GNU General Public License v3.0 (GPL-3.0)** — see [LICENSE](LICENSE) and [NOTICE](NOTICE) for details.  
`thomo.ART`, `StudioCockpit`, logos, and application icons remain reserved brand assets of **Thomas Möhrling (thomo.ART)**.  
No third-party AI model weights are bundled with this software; optional downloads (e.g. MiniMax H3, 3D Latent Upscaler, Refiner/Turbo LoRAs) are subject to their respective upstream licenses (such as **Apache 2.0** or the **MiniMax H3 Community License**).

---

## ⚠️ Disclaimer

* **Use at Your Own Risk:** In accordance with the **GPL-3.0** license, this software is provided *"as is"* without warranty of any kind. Running local AI workflows involves high GPU/VRAM load, file operations, and a local HTTP server — you use it at your own risk.
* **AI-Generated Content:** You are solely responsible for all images, videos, audio, and other content you generate or process with StudioCockpit, including compliance with applicable laws, copyright, and the license terms of the underlying AI models.
* **Third-Party Components:** StudioCockpit integrates with external tools and backends (such as ComfyUI, FFmpeg, local AI models, and optional cloud APIs). No liability is assumed for their availability, changes, or licensing terms.

---

## Links

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/thomoart)
