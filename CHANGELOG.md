# Changelog

All notable changes to **thomo.ART StudioCockpit** are documented in this file.

## [v5.29] – 2027-01-02
### VideoMaker / RefPacks — Virtual Groups for Organizing Saved RefPacks
- **Backend & Storage (`modules/video_comfy.py`, `modules/video_maker.py`):**
  - Added virtual RefPack groups stored in `models/refpacks/refpack_groups.json` so `.safetensors` files stay in place and existing project references remain intact.
  - Extended `list_refpacks()` to return `groups` and `group_assignments`, migrated assignments automatically on rename, and cleaned them up on delete.
  - Added endpoints `POST /api/video/refpacks/groups/create`, `/rename`, `/delete`, and `/assign`, plus optional `group` assignment in `/api/video/refpacks/create`.
- **UI & Styling (`web/video_module.js`, `web/style.css`):**
  - Added a **`+ Group`** button, collapsible group sections with counters (`localStorage`-persisted), inline rename/delete controls, and a per-row group selector dropdown in *Saved RefPacks*.
  - Added an optional group selector when creating a new RefPack and `<optgroup>` grouping inside Storyboard, Quick, and Long RefPack dropdowns.

## [v5.28] – 2027-01-01
### VideoMaker / H3 Scene Manager — Multi-Select (`Ctrl+Click`) & Flexible Scene Selection Input
- **Single Scene List Input (`web/index.html`, `web/video_module.js`):**
  - Replaced the `From` / `to` numeric fields in the compact Scene Selection bar (`#vm_sceneCompactOverview`) with a single text input (`#vm_scRangeInput`, supports pressing `Enter`).
  - Accepts single scenes (`3`), ranges (`1-3`), comma/semicolon-separated lists (`1,5,9`), or combinations (`1, 3-5, 9`), parsed by `_parseSceneSelectionSpec()`.
  - **Apply** updates only the scene active selection (`sc.enabled`) and mirrors the selection highlight in the H3 Scene Manager without starting a render.
- **Multi-Select via `Ctrl+Click` / `Cmd+Click` (`web/video_module.js`):**
  - Added `_h3ScSelectedScenes` multi-selection support to H3 Scene Manager tiles (`[data-h3sc-card]`) via `handleH3SceneCardClick()`.
  - Holding `Ctrl` (or `Cmd`) while clicking toggles scenes in/out with a violet highlight border (without reloading the preview video); clicking normally clears multi-selection and loads the preview as before.
  - Pass 2 **Finalize** (`scope === "selected"`) now sends all multi-selected scene indices to `/api/video/h3_scenes/finalize`, and updates the dropdown label dynamically (`Selected (N)` / `Ausgewählte (N)`).

## [v5.27] – 2027-01-01
### UI — Extend Customizable Card Layout to MusicMaker & Models/Nodes
- **MusicMaker (`web/music/index.html`, `web/music/style.css`, `web/music/app.js`, `web/app.js`):**
  - Connected the embedded MusicMaker iframe (`#musicMakerFrame`) to the global header **🔒/🔓** layout toggle and `#layoutEditBar` via `postMessage` (`ta-layout-cmd`).
  - Made the 4 left-column cards (`mmCardMode`, `plenio2Card`, `mmCardBrief`, `mmCardSeeds`) freely reorderable via `⋮⋮` drag handles with `localStorage` persistence (`tAStudio.layout.music`).
  - Added an optional **`📌`** sticky pin button on the Sheet render action bar (`#sheetBox .actions-wrap`) so `#btnRender` / `#btnAuto` stay pinned to the bottom while scrolling.
- **Models & Nodes (`web/style.css`, `web/app.js`):**
  - Enabled dynamic drag-and-drop reordering of `.mm-card` cards inside `#mmContent` per sub-tab (`image`, `image-edit`, `video`, `music`, `nodes`) via a debounced `MutationObserver`, storing order independently under `tAStudio.layout.models.<tab>` and resetting only the active sub-tab on **↺ Default Layout**.

## [v5.26] – 2027-01-01
### UI — Global Customizable Card Layout & Sticky Render/Generate Bars Across Modules
- **Shared Config-Driven Layout Engine (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Generalized `initImageCustomLayout()` into `initGlobalCustomLayout()` so the compact **🔒/🔓** header toggle and `#layoutEditBar` now work across **Image Studio**, **Image Edit**, **DiscordGIF**, and **VideoMaker**.
  - **Image Studio (`#moduleImageView`):** Keeps full cross-column dragging and `tAStudio.imageLayout` storage (100% backwards-compatible with v5.25).
  - **Image Edit (`#moduleImageEditView`):** Reorderable cards (`ieCardModel`, `ieCardSampling`, `ieCardInput`, `ieCardPrompt`) within and across `#ieColSetup` / `#ieColPrompt` plus an optional **`📌`** sticky pin for `#ieBtnGenerate`.
  - **DiscordGIF (`#moduleGifView`):** Reorderable cards (`gifSourceCard`, `gifBehaviorCard`, `gifAddCard`, `gifAiSettingsCard`) inside `#gifColSetup`.
  - **VideoMaker (`#moduleVideoView`):** Reorderable left-column cards (`vmCardMode`, `vmCardResolution`, `vmCardSeeds`, `vm_cardEcoNotice`) inside `#vmColLeft` plus synchronized optional **`📌`** sticky pins on all 5 `.vm-render-action-wrap` bars (Storyboard, Quick Clip, Morph, Long Clip, Lipsync).
  - Saves each module's layout independently in `localStorage` (`tAStudio.layout.<module>`), resets only the active module on **↺ Default Layout**, and automatically exits Edit Mode when switching modules.
  - Hidden automatically on non-card views (`Gallery`, `MusicMaker`, `Models`).

## [v5.25] – 2027-01-01
### Image Studio — Customizable Drag-and-Drop Card Layout & Sticky Generate/Cancel Bar
*(Merged from `feat/custom-layout`)*
- **Lockable Layout Edit Mode (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Added a compact icon-only **Layout lock/unlock toggle** (`🔒` / `🔓`) in the top header next to Settings (visible only in the Image module) that reveals `#layoutEditBar` with **↺ Default Layout** and **✓ Done** controls.
  - When locked (default), the UI stays identical to before with no drag handles or accidental moves.
- **Free Cross-Column Reordering & Drag Handles (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Made all 7 Image Studio cards (`cardModel`, `cardSampler`, `cardLora`, `cardTuning`, `cardPrompt`, `cardPromptController`, `cardLLM`) and the Generate/Cancel bar (`#cardGenerateActions`) freely draggable within and across `#colSetup` and `#colPrompt` via dedicated `⋮⋮` drag handles (avoiding conflicts with sliders, inputs, or collapsible card headers).
- **Optional Sticky Pin (`📌`) for Generate/Cancel & Persistence (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Added a **`📌`** pin button inside `#cardGenerateActions` (in Edit Mode) to stick Generate/Cancel to the bottom of its column via `position: sticky` — ideal for smaller displays like `1680×1050` while remaining inline by default for larger monitors.
  - Persists column order and pin state in `localStorage` (`tAStudio.imageLayout`) with forward-compatible fallback for future cards and full DE/EN localization.

## [v5.24] – 2027-01-01
### Gallery / Library — Alphabetical Natural Sorting for Root Folders Dropdown
- **Natural Alphabetical Sort (`modules/gallery_indexer.py`, `web/gallery_module.js`):**
  - Sorted mounted root folders naturally and case-insensitively by name in `get_all_roots()` (keeping the primary ComfyUI Output folder first) so entries like `2025`, `2026`, `Musik`, `Videos` appear in predictable order.
  - Added locale-aware natural sorting (`localeCompare(..., { numeric: true, sensitivity: "base" })`) in `renderRootsSelect()` while keeping **All Folders** and the primary output folder pinned at the top.

## [v5.23] – 2027-01-01
### Bugfix — Fix Method Name in H3 Audio-Latent Auto-Align Retry (`stage_latent_to_comfy`)
- **Fix Retry Staging Call (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):**
  - Fixed `render_h3_scene_draft()` calling the nonexistent `_stage_latent_to_comfy_input()` during the `previous_av_latent audio temporal length` auto-align retry; now calls `self.stage_latent_to_comfy(..., configured_comfy_dir=configured_comfy_dir)` with a flat `tA_h3sc_..._aligned_<T>.audio.latent` filename.
  - Added end-to-end unit test `test_render_h3_scene_draft_retries_with_aligned_audio_latent` verifying the retry trims `859 -> 858` and stages the aligned latent.

## [v5.22] – 2027-01-01
### Bugfix — Auto-Align Predecessor H3 Audio Latent on Temporal Length Mismatch
- **Automatic Self-Heal & Retry for `MiniMaxH3GuidedContinuationWindow` (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):**
  - Added pure-stdlib helper `ComfyClient._align_h3_audio_latent_safetensors()` (`struct` + `json`, supports `F32` / `F16` / `BF16` / `F64`, preserves `__metadata__`) to trim or edge-pad the temporal axis of a saved `.audio.latent` safetensors file.
  - Updated `render_h3_scene_draft()` so when ComfyUI fails with `previous_av_latent audio temporal length must be <expected> for <frames> frames, got <got>` (delta `<= 8`, e.g. `859` vs `858` for `515` frames), the app automatically aligns a temporary copy, stages it into ComfyUI's input folder, and retries once — working even for already-saved predecessor scenes on disk.
  - Added unit test `test_align_h3_audio_latent_safetensors_trim_and_pad`.

## [v5.21] – 2027-01-01
### VideoMaker — SeedVR2 Performance, `H3 Causal` Upsampler & Optional `ReCaVSR`
*(Merged from `feature/seedvr2-perf`)*
- **SeedVR2 Performance & Direct-from-Latent Finalize (`modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`):**
  - Added VRAM-aware `batch_size` tiering (`4n+1` rule) with safe 24 GB defaults (`1080p`: `blocks_to_swap=8, batch_size=9`; `2K`: `blocks_to_swap=10, batch_size=9`; `4K`: `blocks_to_swap=15, batch_size=5`), a `Batch Size` override input, a live source-resolution double-upscale warning, and WebSocket keepalives (`ping_interval=30, ping_timeout=60`).
  - Added `build_h3_latent_seedvr2_workflow()` / `render_h3_latent_seedvr2_upscale()` (**`SeedVR2 (aus Latent)`** in H3 Scene Manager Finalize) bypassing heavy `4×4` H3 refiner sampling and intermediate draft compression, honoring the toolbar `1080p`/`2K` dropdown over per-scene `8+4` profiles, and showing a clean single-pass progress label.
- **Pass-2 Latent Upscaler Selector & `H3-Causal-Upsampler` (`modules/video_comfy.py`, `modules/video_models.py`, `modules/video_maker.py`, `server.py`, `web/models_module.js`, `web/index.html`, `web/video_module.js`):**
  - Added optional `H3-Causal-Upsampler` (`WillWu111/H3-Causal-Upsampler`, real node `H3CausalUpsampler`, model `yunfengWu/H3_Causal_Upsampler`) with `subdir` / `companion_files` download support and `model_key` propagation.
  - Added `latent_upscaler_engine` (`auto`, `native`, `causal`, `3d`, `latent_by`, `seedvr2`) selector dropdowns for A/B testing in H3 Scene Manager and H3 Two-Pass, locking scale to fixed `2×` for `H3 Causal`.
- **Optional `ReCaVSR` 1-Step Streaming Upscaler (`modules/video_comfy.py`, `modules/video_models.py`, `modules/video_maker.py`, `server.py`, `web/models_module.js`, `web/index.html`, `web/video_module.js`):**
  - Integrated `ComfyUI-ReCaVSR` (`PedroMarinhoDev/ComfyUI-ReCaVSR`, real V3 loader `ReCaVSRLoader` + `ReCaVSRUpscale`, model key `transformer_int8_convrot.safetensors` + companion files) into Nodes, Models → VideoMaker hub, Auto-Upscale, and Player-Tab Post-Upscaler.
  - Remuxed source audio into `ReCaVSR` outputs and widened skip tolerance to `40` px so `2560×1408` (`2K`) is kept without an unnecessary re-encode.
- **H3 Scene Manager Finalize & Models Hub Fixes (`modules/video_maker.py`, `modules/video_comfy.py`, `web/models_module.js`, `web/index.html`, `web/video_module.js`, `tests/test_h3_twopass.py`):**
  - Always honor explicit toolbar `CRF` (`0–51`) without silent `8+4` profile override.
  - Honor explicit `scene_durations` sent from the UI during `final_trimmed.mp4` trimming and persist `trim_duration` in scene metadata.
  - Ignore orphaned `latents/scene_XXX.final_trimmed.mp4` files without matching `finals/*.mp4` and skip continuous `master_audio` overlay across scene gaps.
  - Added `state.renderSeq` guard in `web/models_module.js` to prevent late async tab renders from overwriting the active Models Hub sub-tab.

## [v5.20] – 2027-01-01
### UI — Compact Topbar ComfyUI & Action Buttons
- **Save Horizontal Space in the Top Header (`web/index.html`, `web/app.js`):**
  - Shortened topbar button labels (DE & EN) to **`✓ ComfyUI ON`** / **`⚡ ComfyUI OFF`**, **`🔄 Restart`**, and **`🔄 Reload`** so the **`⚙️` Settings** button is no longer clipped off-screen on mid-wide viewports.
  - Preserved descriptive tooltips (`title` / `data-i18n-title`) on all buttons, including adding `btn_launch_comfy_title` to `#btnLaunchComfyFromPreset` in the Preset Editor modal.
### VideoMaker — Storage Paths Info Modal (`ℹ️`) in H3 Scene Manager
- **Inspect & Open All Project Folders (`web/index.html`, `web/video_module.js`, `modules/video_maker.py`):**
  - Added an **`ℹ️`** button next to **`Browse…`** in the H3 Scene Manager Project Folder bar that opens a compact modal listing all resolved storage paths for the current project: Project Folder (when configured), Draft Scenes & Draft Film (`<draft_chain_name>`), Final Scenes & Final Film (`<final_chain_name>`), AV-Latents, and Project Metadata.
  - Added a **📂 Open** button for each row backed by the new server-side `POST /api/video/h3_scenes/open_path` endpoint (resolving strictly via `_h3sc_paths` / `_h3sc_project_dir`) plus `GET /api/video/h3_scenes/paths` and `paths` included in `GET /api/video/h3_scenes/list`.

## [v5.19] – 2027-01-01
### UI — Smoother UI Zoom Slider (`web/index.html`, `web/app.js`)
- **Prevent Slider Jumping While Dragging (`web/index.html`, `web/app.js`):**
  - Changed `#inpZoomRange` from `step="5"` to `step="1"` for finer control.
  - Only preview the percentage label during `input` while dragging so changing `document.documentElement.style.zoom` no longer resizes/shifts the slider under the cursor, and apply + persist the zoom level on `change` (release).

## [v5.18] – 2027-01-01
### Bugfix — Defer Startup Video Model Check Until ComfyUI Is Online & Harden `extra_model_paths.yaml` Parsing
- **Avoid False Offline Model-Download Prompt (`web/video_module.js`):**
  - Updated `pollStatus()` so the automatic startup `checkModels(true)` check runs only once `data.comfy_alive` is `true` (instead of firing while ComfyUI is still offline and showing a false "Check Required AI Models" download modal when StudioCockpit is launched before ComfyUI).
  - Keeps `state.modelsCheckedOnStartup` false until ComfyUI actually connects, so the check runs automatically once ComfyUI is ready.
- **WSL & Subkey Support in Video Model Search Roots (`modules/video_comfy.py`):**
  - Updated `_get_all_model_search_roots()` to convert WSL paths in `extra_model_paths.yaml` via `_wsl_to_win_path` and to parse explicit per-category subkeys (`diffusion_models`, `unet`, `text_encoders`, `clip`, `vae`, `loras`, `lora`, `audio_encoders`, `checkpoints`).

## [v5.17] – 2026-12-31
### Bugfix — Fix `MiniMaxH3LatentTailGuide` Opening-Guide Conflict in H3 Scene Continuation
- **Drop Conflicting `first_frame` Opening Guides When `latent_tail_guide` Is Active (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):**
  - Fixed ComfyUI failing with `ValueError: positive already contains a MiniMax H3 guide inside the latent-tail overlap; disconnect first_frame and other opening guides` in `build_h3_scene_continuation_workflow()`.
  - When `will_use_tail_guide` is active (Scene > 1 with predecessor latent, overlap, and tail-guide nodes), omit `first_frame_path` from `_build_h3_twopass_conditioning_graph()` in non-reference I2V mode (keeping `ref_images.*` intact in `reference` mode) and skip the `MiniMaxH3AddGuide` `frame_idx=0` first-frame anchor for RefPacks.
  - Added unit tests `test_tail_guide_drops_first_frame_opening_guide_in_i2v_mode`, `test_tail_guide_skips_refpack_first_frame_add_guide`, and `test_tail_guide_keeps_reference_mode_images`.

## [v5.16] – 2026-12-31
### UI — Direct UI Zoom Control (`Ctrl + / - / 0`, `Ctrl + Wheel`, Header Popover)
- **Always-Accessible Zoom Badge & Popover (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Added a compact `100%` zoom badge next to the Theme picker in the topbar that opens a popover with `−` / `+` buttons, a `70%–150%` slider (step `5%`), shortcut hint, and a **Reset (100%)** button. Double-clicking the badge resets zoom immediately to `100%`.
  - Added global `Ctrl` / `Cmd` + `+` / `=` / `NumpadAdd` (`+10%`), `Ctrl` / `Cmd` + `-` / `NumpadSubtract` (`−10%`), `Ctrl` / `Cmd` + `0` / `Numpad0` (reset to `100%`), and `Ctrl` / `Cmd` + mouse wheel (`±5%`) handlers with `e.preventDefault()` so WebView2/browser zoom does not stack.
  - Persists the selected zoom level in `localStorage` (`ta_ui_zoom`) and includes full DE/EN localization keys and toast feedback.

## [v5.15] – 2026-12-31
### Bugfix — Automatic `PDD Acc` Trunk-Mismatch Retry (`FL2VA` ↔ `Ref2VA`)
- **Robust `MiniMaxH3PDDAccApply` Pairing (`modules/video_comfy.py`, `tests/test_h3_twopass.py`):**
  - Added optional `prefer_family` (`"fl2va"` / `"ref2va"`) to `resolve_obvpm_pdd_acc()`.
  - Added `_execute_with_pdd_acc_retry()` in `render_h3_twopass_draft()` and `render_h3_scene_draft()` so when ComfyUI reports a trunk mismatch (e.g. `Ref2VA-Acc-8Step` on an `fl2va` UNet whose filename lacks `fl2v` or contains `hybrid`), the app automatically swaps to the matching `PDD-Acc` file and retries once.
  - Added unit test `test_execute_with_pdd_acc_retry_swaps_ref2va_to_fl2va`.
## [v5.14] – 2026-12-30
### VideoMaker — Fix H3 Finalize Validation Error (`tp_concat_av` Missing)
- **Keep `tp_concat_av` When Referenced by `tp_add_guide_audio` (`modules/video_comfy.py`):**
  - Fixed a ComfyUI prompt validation failure during chunked Pass-2 H3 finalize (`Exception when validating inner node: 'tp_concat_av'` in `MiniMaxH3AddGuide tp_add_guide_audio`).
  - Only pop `tp_concat_av` in the chunked Pass-2 path when `tp_add_guide_audio` is not present in the workflow.

## [v5.13] – 2026-12-30
### VideoMaker — Auto-Reconnect Active H3 Scene Chain Render After Reload
- **Resume Progress Polling on Reload/Tab Switch (`web/video_module.js`):**
  - Added `_resumeH3SceneChainJobIfRunning()` (guarded against duplicate in-flight checks) and invoked it from `_initH3Sc()` on page load and when switching back to the VideoMaker tab.
  - When `GET /api/video/jobs/active` reports a running `h3sc_draft` or `h3sc_finalize` job, the UI automatically re-attaches `_pollH3SceneChainJob(...)`, restores the live status line and button progress bar, disables duplicate Start buttons, highlights the currently rendering scene card parsed from `job.stage`, and keeps auto-refreshing completed takes via `h3sc_rev`.

## [v5.12] – 2026-12-30
### VideoMaker — RefPack Thumbnail Previews & On-Demand VAE Decode
- **Sidecar Preview Thumbnails (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/style.css`):**
  - Automatically saves a JPEG sidecar preview (`<name>.preview.jpg`, single image up to `640×640` or aspect-ratio-preserving side-by-side contact sheet up to `1280×640`) next to new RefPacks inside `models/refpacks/` and keeps it in sync on **Rename** and **Delete**.
  - Added `GET /api/video/refpacks/preview` (with `Cache-Control: no-cache, must-revalidate` so regenerated previews never show stale images), `44×44 px` thumbnails left of each Saved RefPack name, and a click-to-enlarge **Lightbox** viewer (closeable via backdrop, `×`, or `Escape`) with an inline **Regenerate** button.
  - Removed the fixed `max-height:360px` scroll cap on the Saved RefPacks list so all packs are visible at once.
- **On-Demand Preview Generation (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`):**
  - Added `generate_refpack_preview()` (using `BExplainsInspectRefPacks` + H3 VAE + `PreviewImage`, handling both list and dict `wait_for_completion()` responses) and `POST /api/video/refpacks/preview/generate` so existing RefPacks without a preview can generate or regenerate one individually or in a single batch directly from the RefPacks Manager.

## [v5.11] – 2026-12-30
### VideoMaker — Stable `.tav.json` Save Filename & RefPack Rename
- **Overwrite Loaded Project File (`web/video_module.js`):**
  - Tracked `state.loadedProjectFilename` in `loadProjectFile()` and updated `saveProjectFile()` to overwrite the loaded `.tav.json` filename instead of appending a changing `YYYY-MM-DD` suffix.
  - New projects now save as `${safeTitle}.tav.json` without a date suffix, preventing duplicate project files across midnight rollovers.
- **RefPack Rename (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`):**
  - Added `rename_refpack()` and `POST /api/video/refpacks/rename` with path-safety validation, subfolder preservation, collision checks, and immediate catalog visibility without restarting ComfyUI.
  - Added a `✏️` rename button in the RefPacks Manager that renames the `.safetensors` file on disk and automatically updates matching active references across Quick Clip, Long Clip, Storyboard, and scene-level lists.

## [v5.10] – 2026-12-29
### VideoMaker — Move Whisper Timeline Button to Master Audio Card
- **Improved Placement (`web/index.html`, `web/video_module.js`):**
  - Moved the **`🎙 Timeline aus Audio` / `🎙 Timeline from Audio`** button into the **Master Audio** card directly beside **Choose audio** (removing the duplicate below the lyrics textarea).
  - Clicking it now automatically opens the H3 Scene Manager panel, scrolls smoothly to the timeline status/preview, and runs local `faster-whisper` analysis.

## [v5.09] – 2026-12-29
### VideoMaker — Local Whisper Audio Timeline & Active Render Card Highlight
- **Local Audio-to-Timeline via `faster-whisper` (`modules/video_maker.py`, `web/index.html`, `web/video_module.js`):**
  - Added read-only `build_whisper_audio_timeline()` and `POST /api/video/ai/timeline_from_whisper` plus the optional **`🎙 Aus Audio (Whisper)` / `🎙 From Audio (Whisper)`** button supporting MP3, WAV, FLAC, OGG, and M4A.
  - Detects exact vocal segment timings (splitting long segments cleanly by word boundaries) and fills instrumental pauses with B-Roll blocks inside `[min_dur, max_dur]`.
  - Updated `applyH3LyricsTimelineToStoryboard()` to default both vocal and B-Roll scenes to `from_prev: false` (`image_mode: "reference"`), round durations to `0.1 s`, and use expressive lip-sync placeholders (fully backwards-compatible with existing projects).
- **Theme-Aware Active Render Highlight (`web/video_module.js`):**
  - Added `_highlightH3RenderingCard()` using `var(--accent)` and `color-mix()` to visibly highlight the currently rendering scene card in the H3 Scene Manager grid during single rerolls and batch Pass 1 / Pass 2 renders, persisting across live refreshes.

## [v5.08] – 2026-12-29
### VideoMaker — Fix 1-Sample Audio-Latent Rounding Mismatch
- **Audio-Slice Rounding Margin (`modules/video_maker.py`):**
  - Added a `+5 ms` safety margin (`(_expected_aud_steps / 40.0) + 0.005`) to H3 Scene Manager audio slicing so FFmpeg/float rounding no longer causes `VAEEncodeAudio` to floor 1 step short (e.g., `291` instead of `292` for `175` frames) and crash `MiniMaxH3GuidedContinuationWindow`.

## [v5.07] – 2026-12-29
### VideoMaker — Smart RefPack Filtering & Per-Role Tag Renumbering
- **Exact Per-Scene RefPack Filtering (`modules/video_comfy.py`, `modules/video_maker.py`):**
  - Added `filter_and_renumber_refpacks_for_prompt()` so each scene passes **only** the RefPacks actually referenced in its prompt and internally renumbers matched tags `1..k` per role (e.g., if only `<Character 2>` is in a scene, only that RefPack is sent and `<Character 2>` is rewritten to `<Character 1>` for that render call — preventing duplicate/wrong characters and saving VRAM while keeping multi-character scenes like `<Character 1>` + `<Character 2>` intact).

## [v5.06] – 2026-12-29
### VideoMaker — Auto-Height H3 Scene Manager Grid
- **Auto-Expanding Scene List (`web/index.html`):**
  - Changed `#vm_h3ScListBox` from fixed `height:256px; max-height:900px; overflow-y:auto;` to `height:auto; overflow-y:visible;` so all scenes in longer music videos are visible by default without manual vertical resizing.

## [v5.05] – 2026-12-29
### VideoMaker — Fix RefPack Filtering for Higher Role Indices (`<Character 2>`, `<Item 2>`)
- **Preserved RefPack Role Indices (`modules/video_comfy.py`):**
  - Updated `filter_refpacks_for_prompt()` so that when a higher role index such as `<Character 2>` or `<Item 2>` is referenced without `<Character 1>` / `<Item 1>`, earlier entries of the same role bucket are kept in order instead of being dropped. Prevents `BExplainsRefPackToH3` `ValueError: Prompt refers to missing <Character 2>`.

## [v5.03] – 2026-12-29
### VideoMaker — H3 Scene Manager Reroll Queue
- **Reroll Queue under Preview Player (`web/index.html`, `web/video_module.js`):**
  - Added a compact queue bar (`#vm_h3ScRerollQueueWrap`) directly below the inline preview player (`#vm_h3ScInlinePlayerWrap`) inside a shared left column (`#vm_h3ScLeftCol`).
  - Clicking **Reroll** on additional scenes while a job is already running now queues them into `_h3ScRerollQueue` instead of colliding or failing, displays the running scene and pending scene chips with individual remove (`×`) and **Clear** actions, and automatically processes the next queued scene once the current job completes without error.

## [v5.01] – 2026-12-29
### VideoMaker — Language-Aware Storyboard Titles & Inline Title Editing
- **Language-Aware AI Storyboard Prompt & Fallbacks (`modules/video_maker.py`):**
  - Updated `_build_storyboard_llm_prompt()` to explicitly instruct the LLM to write `title` and `camera` in the active app language (`English` or `German`) without a redundant `Scene N:` prefix, while keeping `prompt` in English for video diffusion models.
  - Made fallback titles, default concept text, and phase camera descriptions in `_normalize_storyboard_scenes()` and `_generate_storyboard_template()` respect `get_server_lang()`.
- **Clean, Editable Scene Title Badge (`web/video_module.js`, `web/style.css`):**
  - Stripped redundant leading `Scene N:` / `Szene N:` prefixes inside `.scene-badge` (avoiding `#1 • Scene 1: ...`).
  - Made the scene title directly editable inline via `.scene-title-input` and `updateSceneTitle()`, keeping the compact H3 Scene Manager overview synced.

## [v5.00] – 2026-12-29
### Settings — Offline-Safe Ko-fi Support Badge
- **Ko-fi Badge in Settings Footer (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Added a Ko-fi support button linking to `https://ko-fi.com/thomoart` on the left side of the Settings modal footer next to the **Save** button.
  - Implemented with an inline SVG icon (100% offline-safe in WebView2 with no external image requests) and bilingual DE/EN localization (`settings_kofi_label`, `settings_kofi_title`).

## [v4.99] – 2026-12-29
### VideoMaker — Optional H3 D-Premium Two-Pass Pipeline, Sliding-Window Chunking & UI Polish
- **Optional H3 D-Premium Two-Pass Profiles (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `web/models_module.js`):**
  - Added optional **D-Premium** two-pass profiles with Pass 1/2 LoRA split, audio lock, bf16 upscaler, and CRF 15 output.
  - Kept `MiniMaxH3SigmaShift (12/3)` active in D-Premium Pass 1 & 2 and used `PDD Acc (euler)` for Pass 1 when selected (avoiding `ref2v_turbo` combing artifacts).
  - Added the **H3 D-Premium Upscaler & Refiner** tier and card under **Models → VideoMaker**.
  - Added `> 5s` Pass-2 sliding-window chunking (`LatentCut`/`LatentConcat`) with `chunking_min_seconds` tuned to `3.0s` so 5s scenes stay inside 24 GB VRAM, plus skipping heavy RefPack vision re-encoding in Pass 2 (`denoise <= 0.35`).
  - Added a per-scene **Pass-2 profile override** (`Auto`/`8+3`/`8+4`/`8+5`) in the H3 Scene Manager footer row.
  - Auto-normalized quiet H3 Two-Pass audio to `-16 LUFS` and guarded `get_h3_d_premium_profile` lookups for lightweight Comfy stubs.
- **UI, Persistence & Localization (`web/index.html`, `web/video_module.js`, `web/music/i18n.js`, `web/music/index.html`):**
  - Added Two-Pass enable checkbox (locking normal render buttons while active), persistent `localStorage` state for H3 Two-Pass / Scene Manager profiles, persistent **Project Folder** selector for Quick/Long/Morph H3 Two-Pass, and a persistent last render time badge.
  - Implemented monotonic window-aware Pass-2 progress bar (`Scene X / Window Y` vs. `Szene X / Fenster Y`) with DE/EN localization across tooltips, hints, and Two-Pass labels.
  - Refined compact responsive 2-column Quick Clip, Morph, and Long Clip layouts, aligned RefPacks beside Audio Track, and unified Scene Manager typography & button sizing (matching jump/seam buttons and showing scene duration).
  - Kept `PDD Acc` in the Scene Manager D-Premium preset, synced defaults on load, and disabled auto-jump to Player.
- **Fixes (`modules/video_maker.py`):**
  - Avoided undefined `eff_out_dir` in `_h3tp_redecode_worker`.
- **Docs & Credits (`README.md`, `README.de.md`):**
  - Clarified that third-party model weights are not bundled, credited `comfyui-vrgamedevgirl` as conceptual inspiration, and removed outdated Lantern House Edition / CodexMundi credits.

## [v4.98] – 2026-12-28
### Fix — Prevent HTTP 404 on Cached ComfyUI Artifact Re-Runs
- **Keep Cached ComfyUI Output Files Intact (`modules/video_comfy.py`):**
  - Removed the `os.remove(cand)` calls in `_download_comfy_artifact()` (both local-copy and HTTP-download paths). Previously, deleting ComfyUI's output file after copying caused subsequent identical runs (ComfyUI execution cache hits with the same prompt/seed) to return `HTTP Error 404: Not Found` when fetching artifacts via `/api/view`.

## [v4.97] – 2026-12-28
### Fix — Player Tab Upscale & Retake for H3 Scene Manager Custom Project Folders
- **Resolve `/api/video/h3_scenes/file?...` URLs (`modules/video_maker.py`, `web/video_module.js`):**
  - Added `_resolve_video_url_to_path()` supporting `/api/video/h3_scenes/file?project=...&kind=...&name=...`, `/api/video/output/*` (including subdirectories and ComfyUI's output folder), and full URLs with origin, with `os.path.commonpath` traversal protection.
  - Wired `_resolve_video_url_to_path()` into `/api/video/upscale`, `/api/video/retake`, and continuity prompt extraction.
  - Updated `btnRunPostUpscale` and `btnRunRetakeStitch` in `web/video_module.js` to preserve the query string for `/api/video/h3_scenes/file?...` URLs instead of stripping it with `.split("?")[0]`, fixing *"Source video not found."* / *"Quellvideo wurde nicht gefunden."* when opening an H3 **Full Video** or scene in the **Player** tab from a custom project folder.

## [v4.96] – 2026-12-28
### Fix — Exact 40 Hz Audio Slice Rounding for H3 Scene Continuation
- **Audio Slice Precision (`modules/video_maker.py`):**
  - Updated `slice_dur` in `_h3sc_render_draft_worker()` to `round(_h3_fr * 40 / fps) / 40.0` (instead of `_h3_fr / fps`). This fixes the remaining 1-step off-by-one error where `VAEEncodeAudio` floored `.667` durations (e.g., `13 s` → `328 fr` → `546.667` → `got 546` instead of `547`) while keeping `.000` and `.333` durations exact (e.g., `15 s` → `603 / 40 = 15.075 s`, `8 s` → `320 / 40 = 8.000 s`).

## [v4.95] – 2026-12-28
### Hotfix — Restore RefPacks List with `extra_model_paths.yaml` & Localize `Stitch Drafts`
- **RefPacks Listing Hotfix (`modules/video_comfy.py`):**
  - Fixed a `v4.94` regression where filtering ComfyUI's `/api/object_info/BExplainsLoadRefPack` entries strictly against `get_refpacks_dir()` hid saved RefPacks when ComfyUI stored `models/refpacks` elsewhere (e.g., via `extra_model_paths.yaml`).
  - Now tracks explicitly deleted RefPack filenames in `self._deleted_refpacks` (removing them on re-creation or if they reappear on disk) while preserving all other ComfyUI entries.
- **H3 Scene Manager `Stitch Drafts` Localization (`web/index.html`, `web/video_module.js`):**
  - Renamed and localized `#vm_btnH3ScRebuildDraft` (label, tooltip, and toasts) to **„Draft-Vorschau bauen“** (DE) / **„Stitch Drafts“** (EN) so its purpose is clear in both languages.

## [v4.94] – 2026-12-28
### Fix — H3 Scene Manager Single-Scene Guard, Project Folder Save & RefPack Ghost Cleanup
- **Disable Single-Scene Render Button in H3 Scene Manager (`web/video_module.js`):**
  - Disabled per-scene `#vm_btnRenderScene_<idx>` buttons whenever H3 Scene Manager is active (matching `#vm_btnRenderAll`), with a tooltip directing users to **Pass 1 / Reroll** inside the H3 Scene Manager so classic Storyboard rendering cannot bypass Master Audio slicing or RefPacks.
- **Save `.tav.json` Directly into `Project Folder` (`modules/video_maker.py`, `web/video_module.js`):**
  - Added `POST /api/video/project/save` and updated `saveProjectFile()` so clicking **Save** writes `<safeTitle>_<date>.tav.json` directly into the configured `Project Folder` (showing the saved path in the toast), falling back to a browser download only when no `Project Folder` is set.
- **Filter Stale RefPack Entries After Deletion (`modules/video_comfy.py`):**
  - Filtered ComfyUI `/api/object_info/BExplainsLoadRefPack` and `BExplainsLoadRefPacksReferences` listings against files that actually exist in `models/refpacks`, preventing deleted `.safetensors` packs from lingering as ghost entries.

## [v4.92] – 2026-12-27
### MusicMaker — Global Progress Bar & VideoMaker-Style Inline `✕` Cancel Button
- **Cross-Tab Job Progress Bar (`web/music/index.html`, `web/music/style.css`, `web/music/app.js`):**
  - Added `#mmGlobalJobBar` directly below the MusicMaker tab bar so running jobs (e.g., AI Cover, rendering) remain visible with live phase, percentage, elapsed time, and cancel button on every non-Sheet tab (`AI Cover`, `Mastering`, `Player`, `Results`, `History`).
  - Disabled `#btnRunCover` while a job is running.
- **VideoMaker-Style Inline Cancel Button (`web/music/index.html`, `web/music/style.css`):**
  - Replaced the full-width red `Cancel` button below the progress bar with the compact `40×38px` VideoMaker `.vm-btn-cancel-gen` button (red SVG `✕`) positioned directly beside the progress bar/button on both `#tab-sheet` and `#mmGlobalJobBar`.

## [v4.91] – 2026-12-27
### MusicMaker — Quality Presets for MiniMax Music 3 & ACE Flash
- **Backend Preset Wiring (`modules/music_maker/music_service.py`):**
  - Applied `PLENIO_QUALITY_PRESETS` in `_build_plenio_v2_song_fields()` so **MiniMax Music 3** (`minimax-song`) now honors `lyrics_fidelity` (`standard`, `high - best of 2 takes`, `highest - best of 3 takes`) and `finish.hq_mastering` (UniverSR HQ Mastering on `ultra`).
  - Added `ACE_FLASH_QUALITY_PRESETS` and wired it into `_build_ace_flash_prompt()` to control `KSampler.steps` and `loop_depth` on `AceMusicFlashGenerateABC` / `TextEncodeAceMusicFlash` (`draft`: 12 steps, 1/1; `standard`: 20 steps, 3/2; `high`: 32 steps, 4/3; `ultra`: 48 steps, 5/4).
- **Frontend UI & Tooltips (`web/music/app.js`):**
  - Kept `#qualityPresetField` visible across all Song Engines (`yue2`, `yue2_ace`, `minimax`, `ace_flash`).
  - Added `updateQualityPresetTooltips()` to show engine-specific tooltips describing what each preset adjusts.

## [v4.90] – 2026-12-27
### Models Manager — Add BExplains RefPacks to **Models → Nodes**
- **Optional Node Packs (`server.py`):**
  - Registered `ComfyUI-RefPacks` (`BExplains/ComfyUI-RefPacks`, checking `BExplainsLoadRefPack`) and `ComfyUI-MiniMax-H3-RefPacks` (`BExplains/ComfyUI-MiniMax-H3-RefPacks`, checking `BExplainsRefPackToH3`) in `OPTIONAL_NODE_PACKS`, so both RefPack extensions can now be detected and installed with one click directly from **Models → Nodes**.

## [v4.89] – 2026-12-27
### Fix — H3 Scene Manager Audio Latent Length Mismatch (`MiniMaxH3GuidedContinuationWindow`)
- **Audio Slice Grid Alignment (`modules/video_maker.py`):**
  - Aligned `slice_dur` in `_h3sc_render_draft_worker()` to MiniMax H3's `17k + 5` video frame grid (`max(duration, aligned_frames / fps)`) for non-continuation scenes (e.g., Scene #1) while keeping `audio_cursor_sec` advancing strictly by `duration`. This prevents `ValueError: previous_av_latent audio temporal length must be 603 for 362 frames, got 600` when `audio_latent_lock` replaces Scene #1's audio latent before Scene #2 runs `MiniMaxH3GuidedContinuationWindow`.
  - Updated `_slice_audio_segment()` to place `-t` after `-i` and apply `-af apad=whole_dur=...` so slices reaching the end of a track are padded with silence to the exact requested length.

## [v4.88] – 2026-12-27
### Fix — Always Refresh Sidebar `PDD Acc` & Temporal De-Smear Availability
- **VideoMaker Sidebar Status Refresh (`web/video_module.js`):**
  - Always called `refreshObvpmStatus()` on startup, on language change, and when ComfyUI transitions from offline to online (in `pollStatus()`), instead of only when the **OBVPM Timeline** checkbox is enabled. This fixes `Turbo (8 Steps — PDD Acc)` staying disabled with `"Node missing"` in the sidebar when **H3 Scene Manager** is active (default since `v4.80`).
  - Gated the OBVPM-specific `restartBanner` / `setComfyRestartNeeded` and `conflictBox` warnings on `chkObvpmEnabled` so users with OBVPM disabled do not see spurious OBVPM notices.

## [v4.87] – 2026-12-27
### Fix — H3 Scene Manager Master Audio Validation & Visible UI Warnings
- **Backend Validation & Warning Reporting (`modules/video_maker.py`):**
  - Added `_h3sc_validate_master_audio()` to check that any configured `master_audio` file exists (via `resolve_audio_file()`) and that FFmpeg is available before starting `POST /api/video/h3_scenes/render_draft`, `reroll_scene`, or `finalize` — returning HTTP `400` with a clear message instead of silently rendering without audio.
  - Added `active_job["warning"]` and `_h3sc_record_audio_warning()` so audio slicing and FFmpeg muxing errors during H3 Scene Manager draft/finalize workers are surfaced to the UI instead of only logged to the console.
- **Frontend Error & Warning Feedback (`web/video_module.js`):**
  - Added an `error` listener on `#vm_obvpmMasterAudioPreview` so missing/unreadable master audio files immediately display a warning in the Master Audio card instead of silently showing `0:00 / 0:00`.
  - Updated `_pollH3SceneChainJob()` to display `job.warning` in amber with a warning toast when a render finishes with audio slicing or muxing warnings.

## [v4.86] – 2026-12-27
### Fix — Master Audio Preview Preload & Legacy Eclipse Cleanup
- **VideoMaker Master Audio Preview (`web/index.html`, `web/video_module.js`):**
  - Added `preload="metadata"` to `#vm_obvpmMasterAudioPreview` and called `preview.load()` after setting `preview.src` in `updateObvpmAudioUi()`, so the `<audio>` player fetches duration metadata and becomes playable immediately instead of staying at `0:00 / 0:00`.
- **Legacy `ComfyUI_Eclipse` Cleanup (`README.md`, `README.de.md`, `modules/video_comfy.py`):**
  - Removed the remaining stale `ComfyUI_Eclipse` references from the VideoMaker overview, requirements, and Core Ecosystem & Backends sections of both READMEs, and cleaned up the outdated legacy `'eclipse'` fallback hint/docstring in `modules/video_comfy.py`.

## [v4.85] – 2026-12-27
### Fix — `ComfyUI-MiniMaxH3-Director` Detection & H3 Scene Manager Audio Muxing
- **Models & Missing-Nodes Detection (`server.py`):**
  - Fixed `handle_plato_keys()` checking the wrong node (`MiniMaxH3ChunkFeedForward`) for `h3_director_installed`; it now checks `NGContextConnector` (with `NGH3Director` fallback) so the **Models** view shows `✓ Installed` instead of falsely displaying **Install Node**.
  - Aligned `OPTIONAL_NODE_PACKS` for `ComfyUI-MiniMaxH3-Director` to check `["NGH3Director", "NGContextConnector"]` (matching `video_comfy.py`, since `MiniMaxH3RetakeStitchCS` is optional and not required across all versions/forks).
- **H3 Scene Manager Audio Muxing Reliability (`modules/video_maker.py`):**
  - Added legacy `/uploads/` prefix handling to `resolve_audio_file()` (matching `resolve_image_file()`).
  - Increased FFmpeg timeout in `mix_audio_to_quick_clip()` from `60s` to `300s` for longer stitched films and slower/network project folders.
  - Checked and logged `(ok_mix, mix_msg)` return values in `_h3sc_render_draft_worker()` and `_h3sc_finalize_worker()` (and logged unresolved `master_audio` references) instead of silently discarding errors.

## [v4.84] – 2026-12-27
### Fix — HTTP Range Support for Uploaded Audio/Media (`/api/video/uploads/`)
- **VideoMaker Uploads Endpoint (`modules/video_maker.py`):**
  - Switched `/api/video/uploads/` from a plain `200 OK` + `shutil.copyfileobj` response to `_serve_file_with_range()`, adding `Accept-Ranges: bytes` and `206 Partial Content` support so Chromium/WebView2 `<audio>` players (such as Master Audio) can load duration metadata, seek, and play properly instead of staying disabled at `0:00 / 0:00`.
  - Added `.flac` (`audio/flac`), `.ogg` (`audio/ogg`), and `.m4a` (`audio/mp4`) MIME types to `_serve_file_with_range()`.

## [v4.83] – 2026-12-27
### VideoMaker — Unified Frame Dropzones in RefPacks Studio
- **RefPacks Image Slots (`web/video_module.js`, `web/style.css`):**
  - Replaced the custom `.refpacks-dropzone` upload boxes in the **RefPacks Studio** tab with the same `.frame-slots` / `.frame-box` / `.frame-dropzone` (`220px` height, `has-image`, `dragover`, `.btn-remove-frame`, and `Browse` / `Durchsuchen` button) components used in **Quick Clip** and **Long Clip**, and removed the now-unused custom dropzone CSS rules.

## [v4.82] – 2026-12-27
### VideoMaker — Dedicated RefPacks Tab, Monochrome SVG Tab Bar & Storyboard Toolbar
- **Dedicated RefPacks Studio Tab (`web/index.html`, `web/video_module.js`, `web/style.css`):**
  - Added a dedicated **RefPacks** tab (`#vm_tabContentRefpacks`) centralizing RefPack creation (free main image + optional close-up drag & drop/file pickers, pack name, resolution selector, overwrite toggle) and library management (saved pack list with active tab usage badges and permanent delete with confirmation).
  - Streamlined the inline RefPacks panels inside **Storyboard**, **Quick**, and **Long** to assignment only (select existing pack + role, add/remove assignment, prompt chips, and a `Manage` shortcut that jumps to the RefPacks tab and pre-fills the current start frame when available).
- **Monochrome SVG VideoMaker Tab Bar with Responsive Dropdown (`web/index.html`, `web/video_module.js`, `web/style.css`):**
  - Replaced emoji tab labels in `#vm_tabs` with crisp monochrome outline SVG icons and compact labels (`Storyboard`, `Quick`, `Long`, `Lipsync`, `Morph`, `RefPacks`, `Player`) with full descriptions in hover tooltips (`data-video-i18n-title`).
  - Added automatic collapse to a themed dropdown menu (`#vm_tabsDropdownWrap`, reusing the main header dropdown styles) via `ResizeObserver` when the right column becomes too narrow.
- **Grouped Storyboard Action Toolbar (`web/index.html`, `web/video_module.js`, `web/style.css`):**
  - Upgraded `.storyboard-header` action buttons to monochrome outline SVG icons + short labels (`Save`, `Load`, `Scene`, `Reset`, `Clear` | `Animatic`, `Export`), visually grouped with a subtle divider, danger hover styling on `Clear`, accent styling on `Export`, and full DE/EN hover tooltips.

## [v4.81] – 2026-12-27
### VideoMaker — Prompt-Based RefPack Filtering in H3 Scene Manager
- **Per-Scene RefPack Filtering (`modules/video_comfy.py`, `modules/video_maker.py`, `tests/test_refpack_prompt_filter.py`):**
  - Added `filter_refpacks_for_prompt()` to pass only RefPacks whose `<role N>` tag (case-insensitive, 1-based per role with `character`/`subject` and `video`/`motion` aliases) actually appears in the scene prompt.
  - Wired filtering into both `_h3sc_render_draft_worker()` (including saved draft metadata and active-count logging) and `_h3sc_finalize_worker()`, preventing unused RefPacks from leaking into unrelated scenes.
  - Added 5 unit tests in `tests/test_refpack_prompt_filter.py`.

## [v4.80] – 2026-12-27
### VideoMaker — H3 Scene Manager Enabled by Default & Full DE/EN Bilingual Parity
- **H3 Scene Manager Default On (`web/index.html`, `web/video_module.js`):**
  - Enabled the **H3 Scene Manager** checkbox (`#vm_h3ScEnabled`) by default in markup and startup initialization (when `tavideomaker.h3ScEnabled` is unset in `localStorage` and OBVPM is not explicitly enabled).
  - Existing user choices (`"0"` / `"1"`) and explicit OBVPM setups continue to be respected.
- **Bilingual DE/EN Toast & Label Audit (`web/video_module.js`):**
  - Verified full 457/457 key parity across `I18N.en` and `I18N.de`.
  - Localized the remaining 15 hardcoded German toast/status strings in `startH3SceneChainDraft()`, `generateSceneContinuityPrompt()`, and `describeSceneReferenceImage()`, as well as the `Quality (20 Steps)` / `Qualität (20 Steps)` option in `applyH3ScAndCompactI18n()`.

## [v4.79] – 2026-12-27
### VideoMaker, MusicMaker & Core — H3 Two-Pass PDD Fallback, Scene Delete, RefPack Close-Up Encode, `/api/*` ComfyUI Prefix & Eclipse Removal
- **H3 Scene Continuation & Two-Pass Enhancements (`modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`, `tests/test_h3_twopass.py`, `tests/test_h3_scene_continuation.py`):**
  - Added H3 Two-Pass PDD fallback, `17k + 5` grid snapping, bulk approve, and finalize chain rebuild (with full unit test coverage in `tests/test_h3_twopass.py`).
  - Added `POST /api/video/h3_scenes/delete_scene` / `_h3sc_delete_scene()` to cleanly remove unapproved scenes along with associated latents, drafts, mirror metadata, and `h3sc_rev` revision tracking.
- **Improved RefPack Encoding (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `tests/test_refpacks_encode.py`):**
  - Raised default `reference_megapixels` from `0.3` to `1.0`, added UI controls for resolution selection and an optional second close-up image, and switched to `BExplainsH3EncodeImages`' separate sockets (`images`, `image_2`, `image_3`, ...) so mixed aspect ratios are preserved instead of cropped/stretched by `ImageBatch`.
- **ComfyUI `/api/*` Endpoint Prefix Migration (`comfy_client.py`, `server.py`, `modules/discord_gif.py`, `modules/prompt_library.py`, `modules/video_comfy.py`, `modules/music_maker/comfy_client.py`):**
  - Updated direct ComfyUI HTTP calls (`/system_stats`, `/prompt`, `/interrupt`, `/queue`, `/history`, `/upload/image`, `/object_info`, `/free`, `/view`, `/plenio/api/*`) to use the `/api/` prefix.
- **Removed Legacy `ComfyUI_Eclipse` Lipsync Backend (`StudioCockpit.spec`, `modules/video_comfy.py`, `modules/video_maker.py`, `server.py`, `web/index.html`, `web/video_module.js`, `tests/test_lipsync_compat.py`):**
  - Removed `media/minimaxH3Lipsync_v41.json` bundling, Eclipse node-pack registration, and legacy backend switcher/checkboxes (`Align Pauses`, `Demucs`) in favor of the native MiniMax H3 Lipsync pipeline.
- **MusicMaker Plenio Sample Previews & Timings (`web/music/app.js`, `web/music/i18n.js`, `web/music/style.css`, `modules/music_maker/music_service.py`, `modules/music_maker/srt_translate.py`, `tests/test_music_writer_model.py`):**
  - Added on-click 20 s Plenio style sample previews (loaded from Plenio GitHub Pages), a `buildTimingsSummary()` readout, and updated HQ Regen timing copy (`~2×` → `~1.5×`).
- **VideoMaker UI Polish (`web/style.css`):**
  - Switched `.studio-layout-video .ai-box textarea` to theme CSS variables (`--panel`, `--text`, `--line`).

## [v4.78] – 2026-12-26
### MusicMaker — Safe `writer.model` Validation for Plenio v2 & Clean HTTP Error Formatting
- **Removed Hardcoded Writer Fallback (`modules/music_maker/music_service.py`):**
  - Removed the hardcoded `"gemma4_e4b_it_fp8_scaled.safetensors"` fallback in `resolve_model_field_value()` when ComfyUI's `object_info` does not return a choice list for `PlenioWriterChoice.model`.
  - Updated `workflow_defaults()` to return `writer_model: None` whenever ComfyUI is offline or the workflow default does not match an actually installed choice, avoiding stale or invalid defaults on Windows Portable / GGUF-only setups.
  - Added a one-time refresh of `S.defaults` in `web/music/app.js` once ComfyUI comes online if `S.defaults?.writer_model` is still empty.
- **Plenio v2 `writer.model` Choice Validation & Retry (`modules/music_maker/music_service.py`):**
  - Added `_extract_plenio_v2_field_choices()` and updated `_build_plenio_v2_song_fields()` to validate `writer.model` against the `minimax-song` template metadata (skipping unresolved `"auto"` placeholders or unsupported models so Plenio uses its own configured default).
  - Added a single retry without `fields["writer.model"]` in `_start_minimax_render()` if Plenio v2 still rejects the field as not a valid choice (HTTP 400).
- **Clean HTTP Error Formatting (`modules/music_maker/comfy_client.py`):**
  - Updated `_format_http_error()` to omit `details` when it is `None` instead of appending a literal `"None"` to error messages.
- **Unit Tests (`tests/test_music_writer_model.py`):**
  - Added unit tests covering `None` detail stripping, empty choice fallback behavior, Plenio v2 field choice extraction (list and dict schemas), and `writer.model` filtering/normalization.

## [v4.77] – 2026-12-26
### VideoMaker — Clearer Master Audio Label, Dedicated Help Box & Full DE/EN Parity
- **Clearer Master Audio Final-Track Label & Tooltips (`web/index.html`, `web/video_module.js`):**
  - Renamed `Original-Audio am Ende unter das Video legen` / `Mux original audio onto final video` to **„Nach dem Rendern Original-Audio als Filmton setzen (ersetzt Szenen-Ton)“** / **„Set original audio as final track after rendering (replaces scene audio)“** to avoid confusion about audio being appended to the end of a film.
  - Added clear bilingual tooltips clarifying that enabling the option replaces generated per-scene audio across the entire film length after rendering, and should be unchecked to keep per-scene spoken dialogue.
  - Updated the audio-override hint text in `updateObvpmAudioUi()` to accurately note that final master audio replacement is skipped automatically in OBVPM mode.
- **Dedicated Master Audio Help & Updated Storyboard Help (`web/index.html`, `web/video_module.js`):**
  - Added a `?` help button and collapsible **`helpSbMasterAudio`** (`sbHelpMasterAudioHtml`, DE/EN) inside the Master Audio card covering auto-slicing, start offset, final track replacement vs. per-scene dialogue, scene audio overrides, and vocal isolation.
  - Updated `sbHelpMusicStyleHtml` (clarifying the difference from Master Audio), `sbHelpObvpmHtml` (matching current OBVPM checkboxes instead of the removed 4-Step Turbo checkbox), `sbHelpScenesHtml` (adding per-scene audio lipsync bullet), and localized remaining English terms in German `longHelpRefPacksHtml`.
- **Complete VideoMaker DE/EN I18N Parity (`web/index.html`, `web/video_module.js`):**
  - Added missing `resFormatHelpTitle` and `resFormatHelpHtml` entries in both DE and EN.
  - Replaced hardcoded tooltips/labels across the VideoMaker sidebar (CRF, sol-attn patches, Plato's Key dropdown/buttons, column resizer), Master Audio card, H3 Scene Manager (`Overlap`, `+ New`), and OBVPM bar (`Overlap`, `Reuse Scene 1 image`, `Net durations`, `Refresh`) with synchronized DE/EN strings.
  - Wired `window._vmApplyObvpmI18n` and Plato's Key label updates into `applyI18n()` so every language switch updates all panels consistently.

## [v4.76] – 2026-12-26
### VideoMaker — Portable H3 Scene Manager Metadata Mirroring & Auto-Discovery
- **Project Folder Metadata Sync (`modules/video_maker.py`):**
  - Mirrored `project_config.json` into `<Project Folder>\` and `scene_XXX.meta.json` into `<Project Folder>\latents\` whenever H3 Scene Manager metadata is saved, and added automatic backfill for existing projects whose `Project Folder` already exists on disk.
  - Added `_h3sc_sync_dir_to_local()` to discover and import H3 Scene Manager projects from a chosen `Project Folder` (checking both `latents\` and root for `scene_*.meta.json`, comparing `updated_at` timestamps, and relocating moved `pass1_latent` / `pass1_audio_latent` / `audio_slice_path` paths into `<Project Folder>\latents\` when needed).
  - Updated `GET /api/video/h3_scenes/list` (accepts optional `project_dir` query param) and `POST /api/video/h3_scenes/pick_folder` (returns `discovered_project` and `synced_scenes`).
- **UI Auto-Discovery & Project Switching (`web/video_module.js`):**
  - Passed `project_dir` when listing H3 scenes and restored `h3ScProjectDir` before refreshing the H3 Scene Manager dropdown/panel on `.tav.json` project load, automatically switching to the discovered project ID when present.
  - Updated `browseH3ScProjectDir()` to auto-select discovered projects immediately with scene count feedback, and updated `onH3ScProjectSelectChange()` to sync `h3ScProjectDir` to the selected project (clearing stale folder paths from other projects).

## [v4.75] – 2026-12-26
### VideoMaker — Native MiniMax H3 Lipsync, H3 Scene Continuation & Test-Build Update Guard
- **Native MiniMax H3 Lipsync Pipeline & Backend Selector (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/index.html`, `tests/test_lipsync_compat.py`):**
  - Added `build_native_lipsync_workflow()` using native ComfyUI MiniMax H3 nodes alongside the existing Eclipse pipeline, with backend selection (`auto` / `native` / `eclipse`) and SRT subtitle burning / FFmpeg escaping tests.
- **H3 Scene Manager / Scene Continuation (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `web/video_module.js`, `web/index.html`, `tests/test_h3_scene_continuation.py`):**
  - Added optional AV-latent tail continuation via `ComfyUI-Minimax-H3-Continuation` (`MiniMaxH3GuidedContinuationWindow`, `MiniMaxH3LatentTailGuide`, `MiniMaxH3AppendContinuation`) with `17k + 5` overlap / `17k` extension snapping, RefPacks anchoring, multi-take management, seam previews, exact draft-chain rebuild, lyrics timeline alignment, and continuation prompt helper.
  - Added optional vocal isolation via `ComfyUI-MelBandRoFormer` (`MelBandRoformer_fp16.safetensors`) for sharper lipsync guidance (with graceful fallback when absent) and registered both node packs and the model in **Models → Nodes / Models**.
- **Gallery Exclusions & UI Polish (`modules/gallery_indexer.py`, `server.py`, `web/app.js`, `web/models_module.js`, `web/style.css`):**
  - Excluded internal VideoMaker working subfolders (`ta_h3scenes`, `ta_videomaker`, `ta_lipsync`, `h3-director-resume`, `vrgdg_temp`) from gallery scans.
  - Unified cancel button SVG icon styling in Image Studio & Image Edit and compacted the missing-nodes counter in **Models → Nodes**.
- **Test-Build Auto-Update Protection (`modules/updater.py`, `build_dist.bat`, `tests/test_updater.py`):**
  - `build_dist.bat` automatically writes `.test_build` on non-`main`/`master` branches (or when passed `--test`), and `updater.py` disables update checks and installs when `.test_build` is present.

## [v4.74] – 2026-12-24
### Image Edit — Reusable Prompt Presets with Preview Images
- **Separate Preset Store & API (`modules/image_edit_presets.py`, `server.py`):**
  - Added `/api/image_edit_presets/*` endpoints (`list`, `save`, `delete`, `favorite`, `preview`, `preview/delete`, `export`, `import`) backed by separate persistent storage (`data/image_edit_presets.json` and WebP thumbnails under `data/image_edit_previews/`, max 512×512 px) so Image Edit presets remain cleanly separated from Image Studio Styles.
- **Image Edit Preset Bar & Modals (`web/index.html`, `web/ie_presets.js`, `web/style.css`, `StudioCockpit.spec`):**
  - Added a compact **Library** and **Save** bar directly inside the **Edit Instruction** card (matching the Image Studio Styles layout).
  - Added **Edit Preset Library** and **Save / Edit Preset** modals reusing the existing Styles UI/CSS and Lightbox (without AI Pick or Mix), supporting search, favorites, tags, editing/deleting, **JSON Import / Export** (including embedded WebP preview images as base64 with duplicate skipping), and optional preview images (file upload or grab directly from the current Image Edit result viewer).
  - Bundled `web/ie_presets.js` and `modules.image_edit_presets` in `StudioCockpit.spec`.

## [v4.73] – 2026-12-23
### Fix — Native Clipboard Paste Without Browser Permission Prompt
- **Silent Win32 Clipboard Read (`server.py`, `web/gif_module.js`, `web/music/app.js`):**
  - Added `POST /api/clipboard/read` in `server.py` reading plain UTF-16 text (`CF_UNICODETEXT`) directly from the local Windows clipboard via `ctypes` Win32 API (with retry handling when busy).
  - Updated the right-click **Paste** handlers in both `web/gif_module.js` (global Studio text fields) and `web/music/app.js` (MusicMaker iframe) to call `POST /api/clipboard/read` first, avoiding WebView2/Chromium's *"wants to see text and images copied to the clipboard"* permission prompt and working reliably even if browser clipboard permission was blocked.

## [v4.71] – 2026-12-23
### VideoMaker — Full Eclipse Lipsync Compatibility for `ComfyUI_Eclipse` v4.4.x+
- **On-the-Fly Core-Node Loader Patcher (`modules/video_comfy.py`):**
  - Added `ComfyClient._patch_retired_eclipse_loaders()` to replace the 4 retired `ComfyUI_Eclipse` v4.4.x+ nodes (`Smart Model Loader [Eclipse]`, `IO Checkpoint Loader [Eclipse]`, `Lora Stack [Eclipse]`, `Lora Stack apply [Eclipse]`) in the converted API prompt with stable ComfyUI core nodes (`UNETLoader`, `LoraLoaderModelOnly`, `CLIPLoader`, `VAELoader`) whenever those legacy nodes are missing.
  - Preserved the untouched legacy code path for existing users on older `ComfyUI_Eclipse` versions, kept full Eclipse Lipsync features (`MiniMax H3 Audio Timeline Planner V2 [Eclipse]`, Demucs, lyric captions) working on newer `tmode-1960/ComfyUI_Eclipse` releases, and kept `PlatosKeyPatchCLIP` chaining cleanly on both paths (`active_clip_ref`).
- **Automated Compatibility Tests (`tests/test_lipsync_compat.py`):**
  - Added unit tests covering legacy `ComfyUI_Eclipse` (unchanged path), modern `ComfyUI_Eclipse` v4.4.x+ (zero retired nodes, zero dangling links), and non-turbo patching (skips `LoraLoaderModelOnly`).

## [v4.70] – 2026-12-23
### Fix — Lipsync Fallback for Retired `ComfyUI_Eclipse` Nodes
- **VideoMaker Lipsync (`modules/video_comfy.py`, `server.py`):**
  - Updated `build_lipsync_workflow()` to verify all required nodes for `media/minimaxH3Lipsync_v41.json` (`MiniMax H3 Audio Timeline Planner V2 [Eclipse]`, `Smart Model Loader [Eclipse]`, `IO Checkpoint Loader [Eclipse]`, `Lora Stack [Eclipse]`, and `Lora Stack apply [Eclipse]`). If any retired node is absent in newer `tmode-1960/ComfyUI_Eclipse` releases (v4.4.x+), Lipsync now automatically falls back to the built-in **MiniMax H3 Director** workflow instead of failing with HTTP 400.
  - Removed the retired `Lora Stack apply [Eclipse]` node from the `ComfyUI_Eclipse` check in `OPTIONAL_NODE_PACKS` (`server.py`) so **Models → Nodes** accurately shows the pack as installed.

## [v4.69] – 2026-12-23
### Models Manager — Add `ComfyUI_Eclipse` Fork to Nodes Tab
- **Nodes Tab Integration (`server.py`):**
  - Registered the `tmode-1960/ComfyUI_Eclipse` fork (`https://github.com/tmode-1960/ComfyUI_Eclipse`) in `OPTIONAL_NODE_PACKS`, checking both `MiniMax H3 Audio Timeline Planner V2 [Eclipse]` and `Lora Stack apply [Eclipse]`, so users can detect and install/update it directly from **Models → Nodes**.

## [v4.68] – 2026-12-23
### Fix — Accurate Custom Node Pack Hint on ComfyUI `missing_node_type` Errors
- **VideoMaker Error Formatting (`modules/video_comfy.py`):**
  - Updated `_format_http_error()` to map missing ComfyUI custom node class names to their actual repository instead of always blaming `ComfyUI-MiniMaxH3-Director` (e.g. `[Eclipse]` → `ComfyUI_Eclipse`, `VHS_` → `ComfyUI-VideoHelperSuite`, `NGH3`/`NGContext`/`NGProject`/`RetakeStitch` → `ComfyUI-MiniMaxH3-Director`, `PlatosKey` → `ComfyUI-H3-Text-Encoders`, `BExplains`/`RefPack` → `ComfyUI-RefPacks`, `Plenio` → `Plenio-Music-Production-System`, `OBVPM`/`H3Timeline`/`H3MCtx`/`H3Trim` → `comfyui-obvpm-timeline`).
  - Returned a clean generic custom-node install/update message for unrecognized node classes.

## [v4.67] – 2026-12-22
### Summary of Changes (since v4.63: v4.64 – v4.67)

- **VideoMaker — Project-Wide BExplains RefPacks & `<Character n>` Chips in Storyboard Director (`web/index.html`, `web/video_module.js`, `modules/video_maker.py`, `modules/video_comfy.py`):**
  - Added a collapsible project-wide **RefPacks** panel (`#vm_storyboardRefPacksDetails`) directly in the Storyboard Director tab (matching Quick Clip and Long Clip), with add/remove/delete, create-from-first-scene-frame, Plato's Key vision hint, and DE/EN help text.
  - Added clickable `<Character n>` / role chips directly under every scene prompt textarea (and in the RefPacks panel summary row) to insert tags at the cursor position of the scene prompt.
  - Persisted `state.storyboardRefpacks` in UI state and `.tav.json` project files (`collectUiState` / `restoreUiState`) and passed active RefPacks in **Single Scene Render**, **Full Storyboard Render**, and **OBVPM Latent Chain** requests.
  - Updated `POST /api/video/render_storyboard` and `_render_storyboard_worker` to accept `refpacks`. When RefPacks are active, scenes render sequentially via `render_scene(..., refpacks=...)` (supporting `from_prev` frame extraction) and stitch via `concat_segments` + optional upscaling/LUT/BGM; when inactive, the existing `NGH3Director` workflow runs unchanged.
  - Updated `POST /api/video/render_obvpm_chain`, `_render_obvpm_chain_worker`, `render_obvpm_chain`, and `build_obvpm_timeline_clip_workflow` to accept and attach `refpacks` via `_attach_refpacks_to_h3_workflow` (allowing node-link `length` values like `["timeline", 1]`).
  - Added smart per-scene RefPack prompt filtering in `render_obvpm_chain()`: project-wide RefPacks are skipped on scenes whose prompt contains no `<Character n>` / role tag (unless explicit per-scene `refpacks` are set).

- **VideoMaker — Consolidated `Sampling / Steps` Dropdown (`web/index.html`, `web/video_module.js`, `modules/video_comfy.py`):**
  - Moved **Turbo (8 Steps — PDD Acc)** (`pdd_acc`) and **Turbo (4 Steps — Fast)** (`turbo_4step`) directly into the global `#vm_selTurboMode` dropdown and removed the duplicate OBVPM checkboxes (`vm_obvpmPrefer4Step`, `vm_obvpmPddAcc`).

- **MusicMaker — Custom Template (`music_maker/plenio_templates.json`):**
  - Added the `custom/glass-and-wind-ballad` (*Glass and Wind — Cinematic Ballad*) template.

## [v4.63] – 2026-12-22
### Image Studio — Fix Preview Image Restore for Existing Styles on Import
- **Style Library Import (`modules/style_library.py`):**
  - When importing a style export JSON that contains styles which already exist locally (matched by normalized `additional` prompt text), `POST /api/styles/import` still skips creating duplicates (`skipped += 1`) but now decodes and saves any embedded `preview_base64` image onto the existing style's ID (and counts it in `previews_restored`).

## [v4.62] – 2026-12-22
### Image Studio — Optional Preview Images for All Styles
- **All-Styles Preview Support (`modules/style_library.py`, `web/style_library.js`, `web/index.html`):**
  - Attached preview metadata (`has_preview`, `preview_url`) to built-in Fooocus styles as well (in addition to custom and pack styles), still storing **zero** image files unless a user explicitly assigns one.
  - Extended `/api/styles/export` (v2) to include a `style_previews` base64 map for any non-user (built-in / pack) styles with preview images, and updated `/api/styles/import` to restore them cleanly (`previews_restored` count shown in the import toast).
  - Rendered the compact outline-SVG preview icon pill (**Upload**, **Use current Studio image**, and **Remove preview** when present) on **all** style cards, while keeping **Edit** and **Delete** restricted to custom (`user`) styles.

## [v4.61] – 2026-12-22
### Image Studio — Custom Style Preview Images & Compact SVG Icon Toolbar
- **Custom Style Preview Storage & API (`modules/style_library.py`):**
  - Added per-style WebP preview storage under `data/style_previews/<id>.webp` (EXIF-transposed, resized to max 512×512, quality 84, atomic writes) with strict safe-ID validation to prevent path traversal.
  - Added `GET /api/styles/preview/<id>`, `POST /api/styles/preview`, and `POST /api/styles/preview/delete`, plus automatic preview file cleanup when deleting a custom style.
  - Embedded optional preview images as `preview_base64` data URIs in `/api/styles/export` (v2) and automatically restored them during JSON import in `/api/styles/import`.
  - Built-in Fooocus styles remain untouched with zero extra repository/release bloat or empty placeholders.
- **Compact Preview UI & Lightbox (`web/index.html`, `web/style_library.js`, `web/style.css`):**
  - Rendered lazy-loaded `82×82 px` thumbnails on style cards that have a preview image, with click-to-enlarge lightbox (`#stylePreviewLightbox`).
  - Added a compact monochrome outline-SVG pill toolbar (matching the Studio viewer toolbar) on custom style cards and in the Save/Edit Style modal for **Upload preview image**, **Use current Studio image**, **Remove preview image**, **Edit**, and **Delete** (with full DE/EN translations).

## [v4.60] – 2026-12-22
### VideoMaker — BExplains RefPacks `picture` Role & `<Reference n>` Tag Alignment
- **RefPacks Role & Prompt Tag Alignment (`modules/video_comfy.py`, `web/video_module.js`):**
  - Added the new image-only `picture` role (`<Picture n>`) to both backend `valid_roles` and the frontend `REFPACK_ROLES` / `REFPACK_TAG_PREFIX` maps (matching `BExplains/ComfyUI-RefPacks` **v1.4.2+** and `ComfyUI-MiniMax-H3-RefPacks` **v1.4.1+**).
  - Updated the `reference` role label and quick-chip prefix from `Picture` to `Reference` (`<Reference n>`) since `ComfyUI-MiniMax-H3-RefPacks` **v1.4.1+** now resolves `<Reference n>` to the actual Picture, Video, or Audio slots.
  - Added automatic capability detection via `/object_info/BExplainsAddRefPack` (`get_supported_refpack_roles()` / `supports_picture_role` in `list_refpacks()`): older `BExplains_RefPacks` installations (≤ 1.4.1) automatically hide `picture`, keep `Reference (<Picture n>)` chips/labels, and fall back unsupported roles to `reference` in the backend.

## [v4.59] – 2026-12-22
### VideoMaker — H3 Two-Pass Workflow, OBVPM Folder Grouping & Gallery Cleanup
- **MiniMax H3 Two-Pass (`Draft → Finalize / Redecode`):**
  - Merged the H3 Two-Pass workflow (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/index.html`, `tests/test_h3_twopass.py`) with side-by-side RefPacks / Two-Pass layout across Quick Clip, Morph, and Long Clip tabs, plus opt-in Fast Draft (480p + Turbo, default off).
  - Properly splits/concats MiniMax H3 joint AV `NestedTensor` latents with `LTXVSeparateAVLatent` / `LTXVConcatAVLatent` around `SaveLatent` / `LoadLatent`.
- **Long Clip UI Cleanup (`web/index.html`, `web/video_module.js`):**
  - Removed the redundant `Enable Turbo Sampling` checkbox (`vm_chkLongTurbo`) and its two-way sync in Long Clip; Long Clip now reads `isTurboMode()` / `getTurboMode()` directly from the global sidebar dropdown (preserving `Pika H3 Flex (6 Steps)`).
- **OBVPM & H3 Two-Pass Output Organization (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/gallery_indexer.py`, `server.py`):**
  - Grouped new OBVPM projects under `_obvpm/<project>` inside ComfyUI's output directory while keeping existing legacy top-level project folders working for Resume/Export.
  - Excluded `_obvpm` and `tA_H3TwoPass` folders from both `gallery_indexer.py` and the Image Studio gallery strip scanner in `server.py` so VHS preview thumbnails no longer appear among generated images.

## [v4.58] – 2026-12-21
### VideoMaker — Live Progress Bar for Single-Scene Storyboard Renders
- **Storyboard Single-Scene Render Progress (`modules/video_maker.py`, `web/video_module.js`):**
  - Updated `POST /api/video/render_scene` to register the render in `active_job` (`type="single_scene"`, guarded against concurrent jobs with `try ... finally` cleanup) and forward `progress_callback` / `cancel_check` to `render_scene()` and `render_wan22_video()` while keeping the existing synchronous JSON response contract intact.
  - Updated `renderSingleScene()` in `web/video_module.js` to drive `beginVmButtonProgress()` on the Storyboard controls bar and poll `/api/video/jobs/active` every second so single-scene renders now display the live progress bar fill, percentage, elapsed timer, active ComfyUI stage, and **Cancel Action** button.

## [v4.57] – 2026-12-21
### MusicMaker — Drag & Drop Song Import into History
- **History Song Import (`modules/music_maker/music_service.py`):**
  - Added `import_song_to_history()` and `POST /api/music/history/import` (raw binary upload with `X-File-Name`, max 500 MB) to re-import existing audio files (`.flac`, `.mp3`, `.wav`, `.ogg`, `.opus`, `.m4a`) into the configured MusicMaker output directory (respecting `song_subfolders` and avoiding filename collisions) and add them to `history.json`.
  - Automatically parses embedded Plenio `plenio.record/1` metadata (`PLNO` block) from `.flac` files via `extract_plenio_record_from_flac()` to restore **title**, **style**, **lyrics**, **artwork prompt**, and **score** into the history entry's `sheet` (so **Load into editor** restores all original song fields immediately).
- **Drag & Drop UI & Translations (`web/music/index.html`, `web/music/style.css`, `web/music/app.js`, `web/music/i18n.js`):**
  - Added a compact drag-and-drop / click-to-browse zone (`#historyDropZone`) at the top of the **History** tab supporting multiple audio files at once, drag-over highlighting, toast feedback listing the restored metadata fields, and an **Imported** / **Importiert** badge on imported history cards.
- **ACE Flash Filename Prefix (`modules/music_maker/music_service.py`):**
  - Used the sanitized song title (`sheet.title` / `brief.title` / `req.title`) instead of hardcoded `ace-song` as the ComfyUI `SaveAudioAdvanced` `filename_prefix` (falling back to `ace-song` only when no title is set), so generated audio and `.srt` subtitle files carry the song's name.

## [v4.56] – 2026-12-21
### Models Manager — Add MiniMax Music 3 Downloads
- **MusicMaker Catalog (`server.py`):**
  - Added the **MiniMax Music 3 (Plenio 2.0 / MusicMaker)** card to the **Models → MusicMaker** download catalog with direct Hugging Face downloads and target folder mapping for `minimax_music3_dit_fp16.safetensors` (`diffusion_models`, ~4.6 GB), `minimax_music3_text_encoder_pruned_int8_convrot.safetensors` (`text_encoders`, ~8.6 GB), and `minimax_music3_dav.safetensors` (`vae`, ~0.2 GB).

## [v4.55] – 2026-12-21
### Summary of Changes (since v4.52: v4.53 – v4.55)

- **Fix — MusicMaker UI Without Plenio (Studio Tools, Blank Sheet & Closing Dropdowns) (`web/music/app.js`):**
  - Scoped `#tabs button` click binding and active-state toggling in `showTab()` to `#tabs button[data-tab]` (with an early `if (!name) return;` guard) so clicking the embedded **Settings (`⚙️`)** button no longer invokes `showTab(undefined)`, activates the gear icon, and hides all tab panels (including **Song Sheet**).
  - Showed the **Studio Tools** card (`#plenio2Card`) whenever ComfyUI is online and either Plenio (`plenio_api` / `plenio_api_v2`) **or** `ACE Flash` (`ace_ready`) is available, and updated `#plenioVersionBadge` to display `Plenio missing` / `Plenio fehlt` in amber when Plenio is not installed instead of hiding the engine switcher completely.
  - Stopped `refreshStatus()` from rebuilding `#briefForm` via `buildForm()` every 6 seconds when `/api/music/options` returns non-live fallback options without Plenio — preventing **Template** and **Genre** dropdowns from closing automatically. Fallback options are now fetched once and automatically re-checked once Plenio comes online.

- **Models Manager — Add `Plenio-Music-Production-System` to Nodes Tab (`server.py`, `web/models_module.js`):**
  - Registered `Plenio-Music-Production-System` (`https://github.com/jplenio/Plenio-Music-Production-System`, nodes: `PlenioLoudness`, `PlenioSongBrief`, `PlenioEngine`, `PlenioAudioModelLoader`) in `OPTIONAL_NODE_PACKS` so it appears in the **Models → Nodes** tab with status detection and 1-click install.
  - Updated the **MusicMaker Engines** status row in **Models → MusicMaker** when the Plenio API is missing to show `Missing node: Plenio` together with an **Install in Nodes tab →** button instead of the vague `Check ComfyUI / Plenio` badge.

- **Fix — ComfyUI Restart on Windows & Port Conflict Guard (`server.py`):**
  - Updated `handle_restart_comfy()` to use the configured `comfy_url` (from `load_config()`) and try `POST` (with `data=b"{}"`) before `GET` against `/api/manager/reboot`, `/manager/reboot`, and `/manager/restart` (treating `RemoteDisconnected`, `ConnectionResetError`, and `ConnectionAbortedError` as success when ComfyUI-Manager restarts in place).
  - Hardened `_stop_comfy_on_port()` to return a `bool` indicating whether the port is actually free, check both IPv4 (`127.0.0.1`) and IPv6 (`::1`) via `_is_port_listening()`, re-query PIDs via `_find_windows_pids_on_port()` before escalating to `taskkill /PID ... /T /F`, and add a Windows PowerShell `Get-NetTCPConnection` + `Stop-Process -Force` fallback equivalent to WSL's `fuser -k -KILL`.
  - Prevented `handle_restart_comfy()` from opening a second terminal tab/window when the old ComfyUI port is still in use, returning HTTP `409` (`PORT_STILL_IN_USE`) with a clear message instead.

## [v4.52] – 2026-12-21
### Summary of Changes (since v4.44: v4.45 – v4.52)

- **VideoMaker — RefPacks Creation, Cache Bypass, Delete & Auto-Select (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`):**
  - Fixed the `NameError` (`500` / `Interner Serverfehler.`) when clicking **Create from Start Frame** by removing the undefined `plato_key=plato_key` argument from `self.resolve_minimax_models()` in `encode_image_refpack()`.
  - Verified on disk that the `.safetensors` file actually exists after `BExplainsSaveRefPack` finishes; if ComfyUI serves a stale execution-cache hit after deleting and re-creating a RefPack with identical inputs, automatically toggled `overwrite` to force a fresh write.
  - Auto-selected newly saved RefPacks in the dropdown after refreshing the catalog.
  - Added `delete_refpack()` (strict `models/refpacks` path-traversal validation and `.safetensors` check), `POST /api/video/refpacks/delete`, and a `🗑️` delete button in Quick Clip and Long Clip RefPacks panels using the themed in-app `showConfirm()` modal (`studioConfirmModal`, bilingual DE/EN, `danger: true`) that also removes deleted RefPacks from active selections and refreshes the catalog.

- **VideoMaker — Dynamic RefPack Tag Quick Chips (`web/index.html`, `web/video_module.js`, `web/style.css`):**
  - Added clickable, per-role numbered RefPack tag chips (`<Character 1>`, `<Outfit 1>`, `<Location 1>`, `<Style 1>`, `<Item 1>`, `<Subject 1>`, `<Motion 1>`, `<Picture 1>`) in the Quick Clip and Long Clip **Quick Chips** rows beside `@ref1 / <Picture 1>` (with filename tooltips).
  - Added `insertRefPackTagAtCursor()` and `mousedown` `preventDefault()` so clicking a RefPack tag chip inserts it directly at the active cursor position (with smart spacing) instead of appending it to the end of the prompt.

- **UI — Unified Theme Styling for Toasts, Modals & Centered RefPack Notifications (`web/style.css`, `web/video_module.js`):**
  - Unscoped `.studio-layout-video .toast-item` rules to global `.toast-item` and switched global `.toast-msg` from hardcoded colors to active theme variables (`var(--panel)`, thin `1px` theme-tinted borders, subtle glow, clean close button).
  - Added `.toast-container.toast-center` and `{ center: true }` + `group` replacement support in VideoMaker `showToast()` so RefPack notifications appear centered in the viewport and `RefPack saved` replaces `Encoding RefPack...` instead of stacking.
  - Added missing `.primary`, `.secondary`, and `.danger` button styles inside `.vm-modals-root` and aligned `.studio-alert-card` / `.studio-confirm-card` backgrounds with `var(--panel2)` so confirmation dialogs (including **Delete RefPack**) match the active app theme.

## [v4.44] – 2026-12-20
### Fix — Image Edit Qwen-Image 2.1 Default Steps & CFG Presets on Load
- **Image Edit Preset Sync (`web/app.js`):**
  - Changed `syncVersionUI(false)` to `syncVersionUI(true)` during initialization and history-parameter restore so saved/selected model versions (`2.1`, `2.1-turbo`, `2509`, `2511`) immediately apply their matching `Steps` and `CFG` defaults (`25 / 1.0` for `2.1`, `8 / 1.0` for `2.1-turbo`, `20 / 4.0` for `2509`/`2511`) instead of leaving `CFG 4.0` active on `2.1`/`2.1-turbo` (which caused heavy oversharpening, grain, and blotchy skin/backgrounds).
  - Guarded the `sc_ie_lora_mode` restore block with `!loraSel.disabled` so a previously saved LoRA mode (`none`) no longer overwrites the `2.1`/`2.1-turbo` slider presets on startup.

## [v4.43] – 2026-12-20
### VideoMaker — Complete OBVPM Timeline Integration (Master/Scene Audio, Temporal De-Smear v2 & 2-Column Storyboard Grid)
- **OBVPM Timeline Master & Scene Audio (`modules/video_maker.py`, `modules/video_comfy.py`, `server.py`, `web/index.html`, `web/video_module.js`, `web/style.css`):**
  - Integrated the remaining uncommitted `feature/obvpm-timeline` worktree changes into `main` while preserving all `v4.36`–`v4.42` features (Quick/Long Clip dialogue & audio modes, bilingual `?` inline help buttons, unified info-box styling, and phased progress bar).
  - Added OBVPM **Master audio (Multi-scene Lipsync / Music Video)** player with `Start (s)` offset, optional final audio muxing, per-scene **Scene audio (Lipsync)** hints, project metadata persistence, **Last render** duration badge, **PDD Acc 8-step** toggle, **Reuse Scene 1 image on extends**, and **Net durations (auto overlap)**.
- **Storyboard Layout & Video Quality (`web/index.html`, `web/style.css`, `web/video_module.js`):**
  - Restored the 2-column responsive scene-card grid (with container queries, per-scene **Render** enable/disable toggle, and resizable left sidebar), full-width **Render Full Storyboard (AI Film)** button, dedicated **Film title (.mp4)** row, `544p` resolution presets, and the **Video Quality (CRF)** slider (`12–24`).
- **H3 Temporal Upscaler v2 (De-Smear) & Node Pack Metadata (`modules/video_models.py`, `modules/video_comfy.py`, `server.py`, `web/models_module.js`, `web/app.js`):**
  - Added the optional **H3 Temporal De-Smear v2 (Motion Blur ↓)** checkbox with live `Ready`/`Missing` badge, registered `comfyui-obvpm` (auto-dependency for `comfyui-obvpm-timeline`), `Minimax-H3-Temporal-Latent-Upscaler`, and `ComfyUI-MiniMax-H3-PDD-Acc` in `OPTIONAL_NODE_PACKS`, added `latent_upscale_models` / `h3_temporal_models` / `pdd_acc` to `studio_extra_model_paths.yaml`, and improved `handle_check_nodes()` retry resilience and Models Manager presentation.

## [v4.42] – 2026-12-20
### Summary of Changes (since v4.37: v4.38 – v4.42)

- **VideoMaker — Storyboard Bilingual Inline Help & Unified Info Box Styling (`web/index.html`, `web/video_module.js`, `web/style.css`, `web/music/style.css`):**
  - Added bilingual (DE/EN) inline `?` help buttons (`.card-help-btn` / `.card-help-box`) to all five Storyboard sections: **AI Storyboard Assistant** (`helpSbAssistant`), **Timeline & Storyboard Controls** (`helpSbControls`), **Film Music Style / Atmosphere (H3)** (`helpSbMusicStyle`), **Seamless Latent Chain (OBVPM Timeline)** (`helpSbObvpm`), and **Scene Cards & Controls** (`helpSbScenes`).
  - Updated all help, info, notice, and tooltip boxes across Studio Cockpit and MusicMaker (`.card-help-box`, `.help-popover` + active `.help-circle-btn`, `.mm-top-notice`, `#vm_obvpmTipLine`, `.inline-help-box` / `.tooltip-popup` in both dark and light themes) to use the same layered theme-tinted background, accent border, and left accent bar as Image Studio.

- **VideoMaker — Quick Clip & Long Clip Dialogue, Audio Modes, Quick Chips & Help (`modules/video_maker.py`, `web/index.html`, `web/style.css`, `web/video_module.js`):**
  - Aligned **Long Clip** and **Quick Clip** with Storyboard Director (without modifying `render_scene()` or Storyboard): added `<Picture 1>` / `<Picture 2>` / `<Subject 1>` token pills, clickable camera/lighting quick chips, and a `.scene-h3-row` containing **Audio Mode**, **Dialogue** input (wrapped in protected `<d>[Language] ...</d>` tags via `format_h3_structured_prompt()`), and **Language** selector (`German`, `English`, `Auto`).
  - Supported audio modes: `native` (native H3 audio/dialogue), `reference` (audio as sync/reference in `MiniMaxH3ReferenceToVideo`; in Quick Clip safely routed via `render_long_clip_ai()` with FFmpeg post-mix fallback), `auto` (Quick Clip **Auto Sound** / `match_auto_soundscape()`), `bgm` (FFmpeg post-mixed background music without feeding into H3), and `mute` (silent MP4).
  - Updated audio upload cards to adapt hints/controls dynamically to the selected audio mode and language, persisted all new fields in UI state, added bilingual (DE/EN) inline `?` help buttons across all Long Clip and Quick Clip sections (moving RefPacks help outside `<details>`), and fixed a duplicate `helpLongFrames` element ID in Quick Clip (`helpQuickFrames`).

- **VideoMaker — Optional OBVPM Timeline Latent-Chained Storyboard Mode (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `server.py`, `web/index.html`, `web/video_module.js`, `web/style.css`):**
  - Merged `feature/obvpm-timeline`, adding an optional **OBVPM Timeline** latent-chained storyboard mode with `.mctx` latent sidecars (video + audio continuity, extend/resume/export, configurable overlap and start scene, optional 4-step turbo LoRA preference, and random-seed-per-scene toggle).
  - Registered optional node packs (`comfyui-obvpm-timeline`, `Comfyui_Minimax_h3_latent_Upscaler`, `ComfyUI-MiniMax-H3-Turbo`), fixed `ComfyUI-MiniMax-H3-Director` node detection, added read-only conflict detection (`ComfyUI-MiniMax-H3-Extend`, `ComfyUI_MiniMax_H3_Extender` restart guard), exposed the optional v1.0 768p 4-step turbo LoRA download, and fixed `get_available_models()` resolution.

- **Models Manager — Clear Restart Banners & Completed Download Bar (`web/models_module.js`, `web/app.js`):**
  - Cleared pending ComfyUI restart banners and completed download progress bars automatically after ComfyUI restarts.

- **Image Studio & Image Edit — Continuous Phased Progress Bar (`server.py`, `web/app.js`):**
  - Added `_PhasedProgressTracker` in `server.py` and wired ComfyUI `executing` + `progress` WebSocket events in both `watch_job()` and `watch_image_edit()` to map multi-node progress (`sampling`, `refine`, `upscale`, `decode`, `post`) into a single strictly monotonic `15% → 95%` progress bar instead of resetting per node.
  - Added phase labels (`Step`, `Refine`, `Upscale`, `Decode`, `Post`) to the generate button/status text and lowered the pre-progress fallback estimate in `web/app.js` to ease from `8% → 14%`.

- **Release Tooling & Tests (`build_dist.bat`, `tests/test_updater.py`, `tests/test_release_smoke.py`, `RELEASE_CHECKLIST.md`):**
  - Automated unittest execution and ZIP `data\config.json` safety checks during distribution builds, added release smoke tests and mandatory SHA-256 updater verification tests, and documented the pre-release checklist.

## [v4.37] – 2026-12-19
### Fix — Preserve `extra_model_paths.yaml` Indentation for Plato's Keys
- **Plato's Keys Target Directory & YAML Handling (`server.py`):**
  - Updated `_parse_extra_model_paths_yaml_text()` to capture each section's exact leading key indentation (`key_indent`) and advance `end_idx` across multi-line block values so newly added entries never split a multi-line mapping or misread deeper nested paths.
  - Updated `_resolve_plato_target_dir(..., ensure_yaml=True)` to insert `clip_projections` / `plato_keys` entries using the section's actual indentation instead of hardcoded 2 spaces (which caused `yaml.parser.ParserError` on startup when ComfyUI's `extra_model_paths.yaml` used 4 or 5 spaces).
  - Added optional `yaml.safe_load()` validation before writing back to `extra_model_paths.yaml` so invalid YAML (such as tab indentation) is never overwritten.

## [v4.36] – 2026-12-19
### Fix — DiscordGIF Native Folder Picker Dialog
- **DiscordGIF Folder Selection (`web/gif_module.js`, `modules/discord_gif.py`):**
  - Updated `#btnGifSelectFolder` (DiscordGIF tab) and `#btnBrowseGifDir` (Settings modal) to use the shared `GET /api/browse_folder` endpoint with the current path passed via `?initial=...` (matching all other Settings folder buttons).
  - Updated `select_folder_dialog()` in `modules/discord_gif.py` to prefer the native `pywebview` folder dialog (`create_file_dialog(FOLDER_DIALOG)`) and `tkinter.filedialog.askdirectory()` over the hidden PowerShell WinForms `FolderBrowserDialog`, keeping PowerShell only as a Windows last-resort fallback and logging errors instead of swallowing them silently.

## [v4.35] – 2026-12-18
### VideoMaker — Native Reference-to-Video (Ref2V) Mode for Character Sheets
- **Quick Clip & Long Clip (`modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`):**
  - Added an **Image mode** selector (`vm_quickImageMode`, `vm_longImageMode`) toggling between **Start / End Frame (I2V)** (`first_frame`, default) and **Character / Subject Reference (Ref2V)** (`reference`).
  - When `reference` is selected (without RefPacks), workflows switch directly to ComfyUI's native `MiniMaxH3ReferenceToVideo` node (`ref_images.ref_image_0` / `ref_image_1`, `ref_image_size="match"`) — even without an audio reference and without requiring the optional BExplains RefPacks extensions.
  - Skipped center-crop `ImageScale` in Ref2V mode so multi-view character sheets stay fully intact; added `_ensure_h3_ref_picture_tags()` to auto-prepend `<Picture 1>` (and `<Picture 2>`) when no explicit reference tag is present, and raised an explicit error if `MiniMaxH3ReferenceToVideo` is unavailable in ComfyUI.
- **Director / Storyboard (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`):**
  - Added a per-scene **Image mode** selector (`first_frame` vs. `reference`, disabled while `from_prev` is active) that switches `NGContextImage` (`content="character"`, `usage="reference"`) and `shot_media[].role` (`"reference"`) so the NextGen `NGH3Director` keeps character sheets as identity/style references instead of opening keyframes.
  - Updated `format_h3_structured_prompt()` with `is_reference_image=True` to format reference anchors cleanly without keyframe-transition phrasing, and persisted `image_mode` across Quick Clip, Long Clip, and Storyboard UI state (with full DE/EN localization and live `<Picture 1>`/`<Picture 2>` badges).

## [v4.34] – 2026-12-18
### Gallery — Persistent Filter & Scope Settings
- **Gallery Filter Persistence (`web/gallery_module.js`):**
  - Persisted **Format** (`selGalFormat`), **Workflow Filter** (`selGalWorkflow`), **Sort Order** (`selGalSort`), **Notes Filter** (`btnGalFilterNotes`), and **Scope / Subfolder** (`All`, `Favorites`, `Root`, `Purgatory`, or custom subfolder) in `localStorage` (`tAStudio.galleryFilters`), restoring them automatically on app startup while keeping the search input (`inpGalSearch`) empty.
  - Added graceful fallback in `fetchItems()` when a saved subfolder no longer exists (resets `folder` to `""`, updates `localStorage`, and reloads items).

## [v4.33] – 2026-12-18
### Hotfix — In-App Auto-Updater Install Endpoint
- **Updater POST Handler (`modules/updater.py`):**
  - Fixed `handle_post()` passing `status_code=code` instead of `status=code` to `handler.send_json()`, which caused `POST /api/update/install` ("Install now") to fail with `500 Internal Server Error`.
  - **Note for users on `v4.29` – `v4.32`:** If clicking **Install now** shows `Interner Serverfehler.`, please download `tA-Studio-Cockpit_v4.33_win64.zip` (or newer) once manually from GitHub Releases and extract it over your existing installation (your `data/` folder and settings remain preserved). Versions `<= v4.28` and `>= v4.33` are not affected.

## [v4.32] – 2026-12-18
### Hotfix — Gallery Filmstrip, Preview, Thumbnails & MusicMaker UI
- **Output Serving (`server.py`):**
  - Added the missing `import mimetypes` required by `handle_output_file()`, fixing `/output/` image and filmstrip thumbnail loading (`NameError`).
- **MusicMaker UI (`web/music/app.js`):**
  - Fixed a misplaced `finally` block in `pollJob()` that caused a `SyntaxError` and prevented `web/music/app.js` from initializing.
- **Gallery Thumbnails (`modules/gallery_indexer.py`):**
  - Restored `get_or_create_thumbnail()` audio cover handling so it writes and returns `thumb_path` (JPEG) instead of raw PNG `bytes`.

## [v4.31] – 2026-12-18
### Security, Stability, Performance & Models Manager Hardening (since v4.26)
- **Models Manager — Smoothed Download Speed Calculation (`modules/video_maker.py`):**
  - Replaced the unsmoothed `0.25 s` instantaneous throughput calculation in `_download_file_highspeed()` with a shared `_record_progress_locked()` helper using a `0.75 s` sampling window and an exponential moving average (`0.3 * instant + 0.7 * prev`) across multi-part and single-stream downloads, and reset the speed baseline after crediting resumed chunks.
- **Critical Crash & Security Fixes (`server.py`, `modules/`, `web/`):**
  - Fixed three `NameError` crashes in `music_service._view()` (`custom_music_dir`), `gallery_indexer.get_clean_png_bytes()` (audio cover PNG bytes via `io.BytesIO` / `tempfile.mkstemp`), and `server.py` VideoMaker Gemini key callback (`get_cloud_api_keys()`).
  - Added `_resolve_model_download_target()` with `_is_path_within()` validation to `/api/models/download`; hardened `_validate_launch_command()` and the WSL launcher against `${`, `eval`/`exec`, and inline `-c`/`--command` flags; restricted `install_extension()` in `video_comfy.py` to the curated `list_essential_extensions()` allowlist.
  - Blocked cross-site `/api/*` GET requests (`Origin` / `Sec-Fetch-Site`) in `StudioHandler.do_GET()` and validated `/api/gif/ai/status?url=...` hosts to prevent GET SSRF; escaped dynamic fields with `escapeHtml()` in `web/gallery_module.js` and `web/app.js`.
- **Stability, Performance & Concurrency (`server.py`, `modules/`, `web/`):**
  - Unified host/origin allowlisting in `_is_allowed_host()` so `--host 0.0.0.0` / `::` properly permits LAN access; added top-level `do_POST` error handling, `400` validation for `steps`/`cfg`/`seed`, `_IE_DL_LOCK` for Image Edit downloads, `_WSL_MODEL_DIRS_LOCK` for WSL model dir caching, `watch_job()` error state handling, and 64 KB chunked streaming for `/output/` and `/gifs/`.
  - Fixed `gallery_indexer.py` 2.5 s scan throttle order (ahead of `_scan_fast()`), switched `resolve_safe_path()` / `resolve_safe_folder()` to `os.path.realpath()` + `os.path.commonpath()`, and bounded `root="all"` per-root queries to `offset + limit`.
  - Synchronized `history.json` writes with `_history_lock`, added `JOBS` pruning and a 1800 s poll timeout in `_poll_plenio_v2_job()`, added `timeout=600` to `voice_swap.py`, cleaned up uncached `_vocals.wav` temp files in `wsl_vocal_align.py`, moved Gemini storyboard API key to `x-goog-api-key` header, cached `get_custom_nodes_path()`, sanitized `workflow_id` and masked Tenor keys in logs, and required SHA-256 checksum assets in `updater.py`.
  - Added `res.ok` handling in `web/gif_module.js`, polling reentrancy guards, `try/catch` around `localStorage.setItem`, `http(s):`/`/` URL scheme checks (`_safeHref`), and `CSS.escape()` for toolbar selector IDs.
- **Code Quality & Reliability Polish (`server.py`, `modules/`, `web/`, `watch_build.py`):**
  - Fixed ComfyUI `nodes.py` check (`isfile` instead of `isdir`), removed unreachable `return`/`break` statements, used `mimetypes.guess_type()` for `/output/`, switched `watch_build.py` to recursive `os.walk`, kept range-download files open per worker in `updater.py`, guarded empty `subject` in `prompt_library.py`, tightened `music_service._view()` fallback matching, and added `item.ext` / `x.name` null guards and `state.items.length` pagination offset in `gallery_module.js` and `video_module.js`.

## [v4.26] – 2026-12-18
### Models Manager — Fix VideoMaker & Plato's Key Text Encoder Downloads
- **Download Endpoint Multi-Model Support (`modules/video_maker.py`):**
  - Updated `/api/video/models/download` to accept `models` (list of model names sent by the Models Manager for single optional models and tier packages) in addition to `model_name` and `tier`, validating each entry against `KNOWN_VIDEO_MODELS` and checking cumulative free disk space.
- **Progress Polling & Size Label (`web/models_module.js`):**
  - Fixed `startVmDl()` polling `/api/video/models/download_progress` to read `is_downloading`, `progress_pct`, and `speed_mbps` instead of the non-existent `active` / `percent` fields, preventing the progress bar from jumping to `100%` after the first poll while no file was downloaded.
  - Updated the tier "Download Missing" button in `renderVideoTab()` to read `total_download_size_gb` (with `total_missing_gb` fallback).

## [v4.25] – 2026-12-17
### Style Mixer — Compact Weight Input & Enlarged Dropdown Arrow
- **CSS Specificity & Sizing (`web/style.css`):**
  - Scoped `.style-mixer-weight-wrap input.style-mixer-weight-input` so it cleanly overrides the global `input[type="text"]` padding, width, border, and focus-ring rules (`width: 32px`, `padding: 1px 0`, `font-size: 12px`).
  - Excluded `.style-mixer-weight-toggle`, `.style-mixer-weight-option`, and `.style-mixer-chip-remove` from the global Atelier button polish rules and enlarged `.style-mixer-weight-toggle` (`20×20px` hit area, `font-size: 15px` arrow) without pill borders.

## [v4.24] – 2026-12-17
### Style Mixer — Editable Weight Input & Expanded Range (0.2–2.0)
- **Editable Weight Combobox (`web/style_library.js`, `web/style.css`):**
  - Replaced the fixed `<select>` weight dropdown (`0.4×`–`1.4×`) in `renderStyleMixerBar()` with an editable `.style-mixer-weight-wrap` combobox supporting free decimal input (accepting `.` and `,`, clamped to `0.1–2.0`, `ArrowUp`/`ArrowDown` stepping) alongside a preset dropdown menu (`0.2×`, `0.4×`, `0.6×`, `0.8×`, `1×`, `1.2×`, `1.4×`, `1.6×`, `1.8×`, `2×`).
- **Backend Weight Range & Formatting (`modules/style_library.py`):**
  - Expanded weight clamping in `_combine_styles_deterministic()` and `mix_styles()` from `0.2–1.8` to `0.1–2.0`, tightened the `1.0` identity check to `< 0.005`, and added `_format_style_weight()` so custom 2-decimal weights (e.g. `1.25`) are preserved in deterministic Combine and AI Mix prompts.

## [v4.23] – 2026-12-17
### MusicMaker — Extensible Genre Multi-Select & Key Dropdown
- **Genre Multi-Select with Custom Genres (`web/music/app.js`, `web/music/style.css`):**
  - Replaced the free-text `Genre` field in Song Brief with a checkbox multi-select dropdown containing 25 common genres (`GENRE_DEFAULT_LIST`), comma-separated value serialization, and an inline input to add/remove custom genres persisted in `localStorage` (`ta_music_custom_genres`).
- **Musical Key Dropdown (`web/music/app.js`):**
  - Converted the `Key` field in Song Brief to a single-select dropdown (`KEY_FALLBACK`) offering `auto` plus all 12 Major and 12 Minor keys.

## [v4.22] – 2026-12-17
### MusicMaker — Plenio 2.5.1 Integration (Cohere Transcribe 2 & ACE Flash Creativity)
- **Cohere Transcribe 2 Default ASR (`workflows/music_maker/YuE2-Cover.json`, `modules/music_maker/music_service.py`):**
  - Updated `PlenioTranscribeLyrics` nodes (`13` and `25`) in `YuE2-Cover.json` to use Plenio 2.5.1's new **Cohere Transcribe 2** ASR engine by default, with an automatic fallback to `Qwen3-ASR 1.7B` in `_build_yue2_cover_prompt()` when connected to older Plenio installations.
- **ACE Flash Creativity Sampling (`modules/music_maker/music_service.py`):**
  - Added Plenio 2.5.1's `ace_plan`, `ace_score`, and `ace_take` sampling curves to `_CREATIVITY_ANCHORS` and wired `brief.creativity` (0–200) in `_build_ace_flash_prompt()` to `AceMusicFlashGenerateABC` (`plan_mode.plan_*`, `abc_*`) and `TextEncodeAceMusicFlash` (`abc_*`, `music_*`).
- **Dynamic Plenio Version Badge (`web/music/index.html`, `web/music/app.js`):**
  - Added `#plenioVersionBadge` (defaulting to `Plenio 2.5.1`) and updated `refreshStatus()` to display the live `plenio_version` reported by ComfyUI.

## [v4.21] – 2026-12-16
### MusicMaker — AI Cover Tab, Inline Help Boxes, Subfolders & Song Brief UX
- **AI Cover as Dedicated Main Tab (`web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`):**
  - Replaced `#dlgAiCover` modal with a full `#tab-cover` tab in the main MusicMaker tab bar (`btnAiCover`), including **📋 Use Song Brief** (`#btnCoverFromBrief`), **Create Cover** (`#btnRunCover`), and **Cancel** (`#btnCancelCover`), plus automatic `[Verse]` section-tag prefixing in `runPlenioV2Cover()` when custom lyrics lack section tags.
- **Inline Collapsible Help Boxes (`web/music/style.css`, `web/music/app.js`):**
  - Replaced floating hover tooltips on `.tip-icon` with clickable inline `.inline-help-box` panels (styled like Image Studio's `.card-help-box`), preventing tooltips from covering adjacent toolbar buttons.
- **Song Brief Copy & Global Right-Click Context Menu (`web/music/index.html`, `web/music/app.js`):**
  - Added `#btnCopyBrief` (`📋 Copy` / `📋 Kopieren`) in the **SONG BRIEF** toolbar and enabled `#editorContextMenu` (Copy/Cut/Paste/Select all) via event delegation on all text inputs and textareas.
- **History Playback & Subfolder Management (`web/music/app.js`, `modules/music_maker/music_service.py`):**
  - Preserved active `<audio>` playback in `#historyList` when switching tabs, enabled `"song_subfolders": True` by default, and updated `delete_history_item()` to delete the entire song subfolder via `shutil.rmtree()`.

## [v4.20] – 2026-12-16
### ComfyUI Connection Status — Prevent False Offline State During Busy / Cancelled Generations
- **Backend Status Check (`server.py`):**
  - Updated `handle_status()` so that when `/system_stats` times out (e.g., while ComfyUI's event loop is blocked during heavy Qwen-Image-2.1 steps, model loading, or interrupt/cleanup after cancellation), it checks whether ComfyUI's TCP port is still accepting connections via `socket.create_connection(..., timeout=1.5)` and returns `"online": true, "busy": true` instead of falsely reporting ComfyUI as offline.
- **Frontend Polling (`web/app.js`):**
  - Updated `checkComfyStatus()` with an in-flight guard (`comfyStatusInFlight`) and `data.busy` handling so transient ComfyUI stalls keep the green `✓ ComfyUI running` status and preserve the current GPU/version badges instead of flashing red (`Launch ComfyUI`) and `GPU: —`.

## [v4.19] – 2026-12-16
### MusicMaker — Plenio 2.5 Integration (YuE2 + ACE Score & Quality Presets)
- **Workflow & Backend (`workflows/music_maker/YuE2-Song.json`, `modules/music_maker/music_service.py`):**
  - Updated `YuE2-Song.json` to Plenio `2.5.0` (`1 · YuE2 · Song.json`), adding support for `PlenioComposerChoice` (node `27`) and `PlenioPreset` (node `25`) with automatic fallback/bypass on older ComfyUI/Plenio installations.
  - Added the `yue2_ace` engine mode (`ACE Music v1 Flash` writes the ABC score, `YuE2` performs and sings it) while keeping standalone `ACE Flash`, `YuE2`, and `MiniMax Music 3` modes intact.
  - Added `PLENIO_QUALITY_PRESETS` (`draft`, `standard`, `high`, `ultra`) mapping `abc_loop`, `yue2_steps`, `lyrics_fidelity`, and `hq_mastering` in `build_render_prompt()`.
- **Web UI (`web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`):**
  - Updated the Studio Tools badge to **Plenio 2.5**, added the **YuE2 + ACE Score** button (`data-engine="yue2_ace"`) to `#engineSeg`, and added the **Quality Preset** selector (`#qualityPresetSeg`) with EN/DE localization.

## [v4.18] – 2026-12-15
### Models & Nodes Overview — Add `ComfyUI-MiniMaxH3-Director`
- **Models & Nodes Overview (`server.py`, `web/models_module.js`):**
  - Added `ComfyUI-MiniMaxH3-Director` (`https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director`) to `OPTIONAL_NODE_PACKS`, added `h3_director_installed` detection via `MiniMaxH3ChunkFeedForward` in the Plato/Nodes status endpoint, and listed it in the **Plato's Keys & Custom Nodes (MiniMax H3)** section of the VideoMaker Models & Nodes overview with one-click install support.

## [v4.17] – 2026-12-15
### Image Studio — Fix "Load Parameters" Crash on Wired ComfyUI-Generated Images
- **Metadata Extraction (`server.py`):**
  - Updated `handle_extract_image_params()` to guard scalar `int`/`float` conversions with `_scalar_int()` / `_scalar_float()` so wired ComfyUI link values (`[node_id, slot]`) on nodes like `2121` (`EmptyLatentImage`), `2109`, `2122`, `1241`, `1983`, `1593`, `1595`, `1878`/`1879`, `1978`, and `1979` never raise `TypeError` (which previously caused a 500 response and a misleading `"Network error"` toast).
  - Added `2120` (`PixaromaResolution` `ResolutionState` / `resolution_ui` / workflow `properties.resolutionState`) fallback for `width`, `height`, and `batch_size` when `2121` inputs are wired.

## [v4.16] – 2026-12-15
### Image Studio — Fix "Load Parameters" Toolbar Button Label Overlap
- **Viewer Icon Toolbar (`web/app.js`):**
  - Updated `#btnApplyAllParams` click feedback to target `.btn-label` (`btnApplyAllParams.querySelector(".btn-label")`) instead of overwriting `btnApplyAllParams.textContent`, preserving the SVG icon and preventing the `"⚡ Load Parameters"` text from overflowing into adjacent toolbar buttons.

## [v4.14] – 2026-12-15
### Slideshow — Stop Icon & Inline Duration Controls
- **Slideshow Controls (`web/index.html`, `web/style.css`, `web/app.js`, `web/gallery_module.js`):**
  - Switched `#btnViewerFsSlideshow` and `#btnGalLbSlideshow` to display **⏹ Stop** / **⏹ Stopp** while a slideshow is running.
  - Moved the slideshow duration setting out of Settings and placed compact inline second inputs (`#inpViewerSlideshowSec` and `#inpGalSlideshowSec`, `1–60s`, default `3.5s`) directly beside the Slideshow buttons in both Image Studio Fullscreen and Gallery Lightbox, synced live via `localStorage`.

## [v4.13] – 2026-12-15
### Image Studio Fullscreen — Gallery-Style HUD, Slideshow & Interval Setting
- **Image Studio Fullscreen HUD (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Replaced the single exit icon with `#viewerFullscreenHud` (`.viewer-fs-hud`), matching Gallery Pure View's top-right pill bar with **▶ Slideshow** (`#btnViewerFsSlideshow`, cycling through `#filmstripGallery`) and **✕ Exit Full View** / **✕ Vollbild beenden** (`#btnExitFullscreen`).
- **Configurable Slideshow Interval (`server.py`, `web/index.html`, `web/app.js`, `web/gallery_module.js`):**
  - Added **Slideshow interval (seconds)** (`#inpSlideshowInterval` / `slideshow_interval_sec`, default `3.5s`, range `1–60s`) to Settings (`#settingsModal`) and wired `window.getSlideshowIntervalMs()` to both Image Studio Fullscreen Slideshow and Gallery Lightbox Slideshow.

## [v4.12] – 2026-12-15
### Image Studio — Exit Fullscreen Button
- **Image Viewer Fullscreen (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Added `#btnExitFullscreen` (`.viewer-exit-fullscreen`) in the top-right corner of `#viewerCanvas`, automatically shown when `.viewer-canvas:fullscreen` is active, with a shrink SVG icon, DE/EN tooltip (`btn_exit_fullscreen_title`), and `document.exitFullscreen()` click handler.

## [v4.11] – 2026-12-15
### Image Edit — Parameter Persistence & "Load Parameters"
- **Image Edit Metadata & Restore (`server.py`, `web/index.html`, `web/app.js`):**
  - Embedded `studio_image_edit` JSON metadata and the ComfyUI `prompt` chunk into saved Image Edit PNG outputs (`_extract_ie_params()` also parses ComfyUI `prompt` chunks as a fallback for existing ComfyUI-saved edits).
  - Added `#ieBtnApplyAllParams` (**Load Parameters** / **Parameter laden**) to the Image Edit gallery action bar to restore model version, prompt, negative prompt, steps, CFG, seed, Lightning LoRA, output size, signature toggle, and input images 1–4 from ComfyUI `input/`.

## [v4.10] – 2026-12-15
### Image Edit — Bottom Gallery Strip
- **Image Edit Gallery Bar (`server.py`, `web/index.html`, `web/app.js`):**
  - Added `/api/image-edit/history`, `/image-edit-output/<path>`, `/api/image-edit/delete_image`, and `/api/image-edit/open_folder` endpoints in `server.py` (using `image_edit_output_dir` when configured, or filtering the shared output directory to Image Edit outputs).
  - Added `#ieFilmstripGallery` and the matching `.viewer-actions-row` (`#ieBtnClearGallery`, `#ieBtnRefreshGallery`, `#ieBtnToggleGallery`, `#ieBtnOpenFolder`) below `#ieResultStage` in `web/index.html` and wired it in `web/app.js` with the same behavior as the Image Studio gallery bar.

## [v4.09] – 2026-12-14
### Gallery Full Screen View — Shrink / Exit Icon
- **Gallery Lightbox (`web/gallery_module.js`):**
  - Updated `updateLbPureButton()` so `#btnGalLbPure` displays a clean inward-pointing shrink SVG icon in the top-right corner when Full Screen / Pure View is active, making it immediately clear how to exit Full Screen View without accidentally clicking the window's close (`X`) button.

## [v4.08] – 2026-12-14
### Image2Prompt — Inactive Style Prompt Indicator
- **Image Studio (`web/index.html`, `web/app.js`):**
  - Dimmed `#additionalPromptGroup`, disabled `#txtAdditionalPrompt`, and updated `#badgeAdditionalPrompt` (`Inactive in Image2Prompt` / `Bei Image2Prompt inaktiv`) when `Image2Prompt (I2I)` mode is active in `updateLLMModeUI()`, making it clear that the Style Prompt is not applied in this mode so results stay faithful to the reference image.

## [v4.07] – 2026-12-14
### Models Tab i18n & Flat Theme-Tinted Card Surfaces
- **Models Tab & Plato's Key i18n (`web/index.html`, `web/app.js`):**
  - Added `data-i18n` / `data-i18n-placeholder` bindings for `#mmBtnRefresh` (`🔄 Check Status`), `#mmRestartText`, `#mmBtnRestartComfy`, `#mmDownloadStatusText`, `#mmBtnCancelDownload`, `#mmHfTokenInput`, `#platoKeyBadge`, and `#selPlatoKey`'s default option (`Off (Default Text Encoder)`), and updated `updatePlatoKeyBadge()` and `applyLanguage()` to localize dynamically.
- **Flat Theme-Tinted Card Surfaces (`web/style.css`, `web/music/style.css`):**
  - Replaced `linear-gradient(...)` card backgrounds on `.card`, `.studio-layout-video .card`, `.mm-card`, and MusicMaker `.card` with a subtle solid theme-matched `color-mix(in srgb, var(--accent) 6%, ...)` tint across all themes and modules.

## [v4.06] – 2026-12-14
### Consolidated Release (v3.96 – v4.06)
- **MusicMaker — ACE Flash Engine & FLAC/MP3/WAV Export (`modules/music_maker/music_service.py`, `workflows/music_maker/ace_flash_api.json`, `web/music/index.html`, `web/music/app.js`, `StudioCockpit.spec`):**
  - Added the **ACE Flash** engine (`ace_music_v1_flash_bf16.safetensors`) with `_check_ace_flash_model()`, `_build_ace_flash_prompt()`, and `ace_ready` / `ace_missing` status reporting in `/api/music/status`.
  - Added **FLAC**, **MP3** (`SaveAudioAdvanced` with `V0` quality), and **WAV** (FFmpeg `pcm_s16le` conversion in `_postprocess_song_results()`) export handling for ACE Flash renders, defaulting to FLAC when no format is selected and omitting intermediate `.flac` files when only WAV is requested.
  - Bundled all `workflows/music_maker/*.json` files in `StudioCockpit.spec` and unchecked `#coverArt` by default in the MusicMaker cover/enhance dialog.
- **Central `📦 Models` Tab — MusicMaker, Nodes & German Sync (`web/models_module.js`, `web/index.html`, `web/style.css`, `web/app.js`, `server.py`):**
  - Added **🎵 MusicMaker** (`ace_music_flash` in `MODEL_DOWNLOAD_CATALOG`) and **🧩 Nodes** (`all_packs` in `/api/check_nodes` + ACE Flash node status) sub-tabs to `#moduleModelsView`, removed redundant per-module `Models` tabs from VideoMaker, MusicMaker, and Image Edit, and called `refreshModelsModule()` after node installation.
  - Fixed German language synchronization (`isDe()` checking `document.documentElement.lang`, `updateTopNotice()`, and `studio-language-changed` listener) and updated `.mm-card` styling with `--glass-bg` glassmorphism across themes.
- **VideoMaker — Storyboard Handover & Auto-Renumbering (`web/index.html`, `web/video_module.js`):**
  - Added **➕ Add Clip to Storyboard** (`#vm_btnAddQuickToStoryboard`, `#vm_btnAddLongToStoryboard`) after rendering finishes in **Quick Clip** and **Long Clip** via shared `addClipToStoryboard()`.
  - Added `renumberScenes()` in `deleteScene()` and `renderScenes()` so scene IDs and `Scene <N>` title prefixes automatically renumber sequentially when preceding scenes are deleted.
- **Theme Alignment — Style Library, Prompt Library & Prompt Builder (`web/style.css`, `web/style_library.js`, `web/prompt_library.js`, `web/index.html`):**
  - Added `.btn-action.btn-accent` and replaced hardcoded violet/emerald colors and solid inline `var(--accent)` button overrides with dynamic `--accent` / `--accent-rgb` theme tokens across all modals.

## [v3.95] – 2026-12-13
### Central Models, Plato's Keys & Custom Nodes Tab, Model Detection & Responsive Header Dropdown (v3.93 – v3.95)
- **New Main Tab `📦 Models` (`web/models_module.js`, `web/index.html`, `web/style.css`, `web/gif_module.js`, `web/app.js`, `web/video_module.js`, `StudioCockpit.spec`):**
  - Consolidated model downloads, status checks, Plato's Keys, and optional ComfyUI Custom Node installers into a dedicated main navigation tab (`#moduleModelsView`), organized by module (**Image Studio**, **Image Edit**, **VideoMaker**) and sorted by role (**Models**, **Text-Encoder**, **VAE**, **Plato's Keys**, **Custom Nodes**).
  - Replaced VideoMaker's hidden `Model Tier` dropdown inside **📦 Models** with direct per-package cards (`MiniMax H3 Video`, `Morph & Transform LoRA`, `RelayVSR AI 2x Upscaler`, `Wan 2.2`, `Wan 2.1`) plus deduplicated optional donor encoders/LoRAs.
  - Added `Required` / `Variant` badges and automatic selection of missing required Text-Encoder & VAE files when checking an Image Studio model (with an inline warning if manually unchecked), plus a top notice that unlisted models, text encoders, and VAEs can still be installed directly in ComfyUI.
  - Linked module shortcuts (`⬇ Modelle`, `⬇️ Keys laden`, `vm_btnPlatoKeySettings`) directly to the corresponding module sub-tab and section, and streamlined the Settings modal (`#settingsPlatoKeysSection`) into a compact redirect button (`#btnOpenModelsFromSettings`).
- **Expanded Model Catalog, Aliases & Local Detection (`server.py`):**
  - Added **Ideogram 4.6 dev** (`ideogram-ai/Ideogram-4.6-dev-Comfy`, gated) to `MODEL_DOWNLOAD_CATALOG`, plus quantized/FP8/VAE aliases for **FLUX.1 Dev / Schnell** (`flux1-dev-fp8`, `FLUX_VAE`), **MOSS-Image** (`qwen3.5_9b_moss_image_sft_w4a8_gptq`, `int8_convrot`, `fp8_scaled`), **Qwen-Image 2.1** (`int8_convrot`, `fp8_scaled`, `w4a8_gptq`), and **Krea 2**.
  - Updated `_find_installed_model_file()` and `_scan_local_diffusion_models()` so installed items display their exact detected relative filename/path and local community fine-tunes (e.g. `Jib_Mix_Moss_V2_H_int8_00001_.safetensors`) are shown directly in their matching preset card.
- **Responsive Themed Header Navigation Dropdown (`web/index.html`, `web/style.css`, `web/gif_module.js`):**
  - Added a `ResizeObserver` overflow check across both `.studio-header` and `#studioNav` (`nav.scrollWidth > nav.clientWidth`) that automatically switches the top navigation into a custom theme-matched dropdown (`#studioNavDropdownBtn` / `#studioNavDropdownMenu`) when horizontal space runs out.
- **VideoMaker — Plato's Keys Donor Text Encoders & WSL / `extra_model_paths.yaml` Target Directory Fix (`modules/video_models.py`, `modules/video_comfy.py`, `modules/video_maker.py`):**
  - Added optional Plato's Keys donor text encoders (`Qwen 3.5 2B/4B/9B` and `Gemma 4 E4B` with quantized alternatives) to **Models & Status**, synced `extra_models_dir` into VideoMaker, and added WSL-to-Windows UNC path translation (`_wsl_to_win_path`) and `extra_model_paths.yaml` discovery across Windows and WSL.

## [v3.92] – 2026-12-13
### Gallery UI, HuggingFace Model Downloader & VideoMaker Plato's Keys Update (v3.88 – v3.92)
- **Gallery UI & Universal Windows DWM Titlebar Sync (`web/style.css`, `web/index.html`, `web/app.js`, `web/gallery_module.js`, `web/gif_module.js`, `server.py`):**
  - Updated **Obsidian** as default theme with distinct **Midnight** tokens, unified accent-tinted `.card` surfaces (`--panel2` + 7% accent gradient/border) across Image Studio and VideoMaker (`.studio-layout-video .card`), sleek scrollbars, draggable Gallery SVG icon pill bar for preview actions, grayed-out disabled toolbar icons, unified T2I/I2I active badge, standalone card-header titles with `?` at the end, Gallery & DiscordGIF UI polish, and adjusted `col-setup` / `col-prompt` column widths.
  - Updated `_THEME_TITLEBAR_COLORS`, `_apply_windows_titlebar_theme()`, and `applyTheme()` so the Windows DWM titlebar matches the tinted `--panel2` card background across **all** themes and custom accent colors, and restored explicit green (`is-online`) / red (`is-offline`) styling on `.btn-launch-comfy`.
- **HuggingFace Model, Text Encoder & VAE Downloader (`server.py`, `web/index.html`, `web/app.js`):**
  - Added the localized (DE/EN) HuggingFace Model Downloader modal (`#modelDownloaderModal`) with automatic `models` directory & `extra_model_paths.yaml` detection (including WSL UNC path translation), recursive subfolder scanning, basename matching for subfolder model presets, and support/aliases for MOSS-Image (`Comfy-Org/MOSS-Image`), Krea 2 (`sickOllie`), Qwen-Image 2.1, and Z-Image.
- **VideoMaker — Opt-In Plato's Keys (incl. Vision Keys) & Workflow Fixes (`modules/video_comfy.py`, `modules/video_maker.py`, `server.py`, `web/index.html`, `web/video_module.js`, `web/app.js`):**
  - Added opt-in `PlatosKeyPatchCLIP` (`ComfyUI-H3-Text-Encoders`) support across MiniMax H3 Director, Quick Clip, Long Clip, Retake Stitch, Lipsync, and MiniMax H3 Image workflows, resolving matching smaller donor encoders (`Qwen 3.5` / `Gemma 4`) in pre-flight checks and adding `#vm_selPlatoKey` with **Nodes installieren** / **Keys laden** shortcuts in VideoMaker.
  - Added `pk_lora_vision` keys (`Qwen 3.5 9B/4B/2B` and `Gemma 4 E4B` from `Alissonerdx/TE-PK-Minimax-H3`) to `PLATO_KEY_CATALOG` for Multi-Ref / RefPacks identity consistency, `Active (Vision)` / `Active (Text)` badge distinction, and an inline RefPacks tip when a text-only key is active.
  - Moved `_inject_h3_plato_key_patch()` **after** `LoraLoader` nodes (`1_lora` / `1_extra_lora`) in `build_native_minimax_workflow()` and `build_long_clip_workflow()` so `LoraLoader`'s internal `clip.clone()` no longer strips Plato's Key projection hooks (fixing `mat1 and mat2 shapes cannot be multiplied (1049x4096 and 5120x5376)`).
- **VideoMaker — Unified Button Progress & Red Cancel Controls (`web/index.html`, `web/video_module.js`):**
  - Unified all 5 VideoMaker render buttons (Director/Storyboard, Quick Clip, Morph & Transform, Long Clip, and Lipsync & Avatar) with Image-Module-style `.btn-generate` inline progress fill, percentage, elapsed timer, and stage text, paired with a red `.btn-cancel-gen` cancel button directly underneath.

## [v3.87] – 2026-12-13
### VideoMaker — Fix `SpokenLine` `schema_version` Error in MiniMax H3 Director
- **Director Storyboard Workflow (`modules/video_comfy.py`):**
  - Added `"schema_version": 1` to `spoken_entries` inside `build_director_storyboard_workflow()`, fixing `SchemaError: shots.shots[0].spoken[0].schema_version: expected 1, got None` in `ComfyUI-MiniMaxH3-Director` whenever scenes contain spoken dialogue.

## [v3.85] – 2026-12-12
### Header — Responsive Overflow Fix for Smaller Monitors (`<= 1680px`)
- **Top Bar Layout (`web/style.css`, `web/index.html`):**
  - Added `flex-shrink: 0` protection for `#themePickerWrap`, `#btnSettings`, `.hw-badge-wrap`, and header action buttons, plus `@media (max-width: 1760px)` and `@media (max-width: 1520px)` rules so `.studio-nav` scrolls horizontally instead of pushing `#btnSettings` (`⚙️`) off-screen and secondary action buttons (`#btnRestartComfy`, `#btnReloadApp`) switch to compact icon-only mode on narrower viewports.

## [v3.84] – 2026-12-12
### Image Edit — Prevent Model Downloader from Targeting Custom LoRA Folders
- **Model Root Detection (`server.py`):**
  - Updated `_candidate_model_base_dirs()` so `loras:` entries in `extra_model_paths.yaml` (including folders named `LORA` / `lora` instead of `loras`) are never added directly as a general `models_root` candidate.
  - Updated `_ie_check_models()` to exclude `lora` / `loras` directories when selecting `target_root` for Image Edit downloads (`diffusion_models`, `text_encoders`, `vae`, `loras`) and prefer directories that already contain `diffusion_models` / `text_encoders` / `vae` or are named `models`.

## [v3.82] – 2026-12-12
### Native File Picker — Fix Second Dialog Opening on Cancel
- **Browse Dialog (`server.py`):**
  - Updated `_pick_native_path()` to track whether `pywebview`'s `create_file_dialog()` ran cleanly (`webview_handled = True`), so cancelling the first native file/folder dialog no longer triggers the `tkinter` fallback dialog as a second window.

## [v3.81] – 2026-12-12
### Image Studio — Exclude Module Output Subfolders & Auto-Detected Output Dir Delete Fix
- **Filmstrip Gallery & Delete (`server.py`):**
  - Updated `scan_output_images()` to exclude dedicated module output directories (`image_edit_output_dir`, `video_output_dir`, `music_output_dir`) when configured as subfolders inside `output_dir`, preventing Image Edit / Video / Music outputs from appearing in the Image Studio filmstrip.
  - Updated `handle_delete_image()` (`POST /api/delete_image`) to use `get_output_dir()` (matching `handle_history()` with ComfyUI auto-detection fallback) instead of reading only `cfg["output_dir"]`.

## [v3.80] – 2026-12-12
### Image Studio — Subfolder Image Deletion Fix
- **Filmstrip Gallery Delete (`server.py`):**
  - Updated `handle_delete_image()` (`POST /api/delete_image`) to resolve relative subfolder paths inside `output_dir` (instead of stripping directories via `os.path.basename()`), so images located in subfolders such as `image-edit/` (shown by the recursive `scan_output_images()` history scan) can be deleted directly from the Image Studio filmstrip without returning `404 Datei nicht gefunden`.

## [v3.78] – 2026-12-12
### New Module — Image Edit (Qwen-Image-Edit 2509 / 2511 & Qwen-Image-2.1)
- **Dedicated Image Edit Tab (`web/index.html`, `web/app.js`, `server.py`, `StudioCockpit.spec`):**
  - Added the **✏️ Image Edit** module with model selector (`Qwen-Image-Edit-2509`, `Qwen-Image-Edit-2511`, `Qwen-Image-2.1`, and `Qwen-Image-2.1 Turbo`), 4 image input slots (drag & drop, file browse with last-folder memory, and **Send to Image Edit** from other modules), instruction & negative prompts, Lightning LoRA speed presets (4-step / 8-step / standard), Steps, CFG, Seed, and target output size controls.
  - Added dedicated backend endpoints (`/api/image-edit/run`, progress polling, cancel, and output folder configuration) using standalone workflows (`workflows/image_qwen_image_edit_2509.json`, `workflows/image_qwen_image_edit_2511.json`) and `TextEncodeQwenImage21` / `QwenImage21Cache` support.
  - Added optional signature/logo overlay (`auto` contrast color & Comfyroll font loading), mouse-wheel zoom & drag-pan in the result viewer with a `🔍 XXX% ✕` reset badge (min `100%`), and `localStorage` persistence for loaded input images and prompts.
- **Models & Status Tab (`web/index.html`, `web/app.js`, `server.py`):**
  - Added a **Models & Status** sub-tab with ComfyUI `object_info` / `extra_model_paths` checks, per-model Hugging Face download buttons with live progress/cancel, and a blinking **Restart ComfyUI** prompt after downloads.

## [v3.77] – 2026-12-12
### VideoMaker — `ComfyUI_Eclipse` Fork Migration
- **H3 Lipsync Dependency (`modules/video_comfy.py`):**
  - Switched the `ComfyUI_Eclipse` repository URL from the deprecated `r-vage/ComfyUI_Eclipse` to the maintained fork `tmode-1960/ComfyUI_Eclipse` (`https://github.com/tmode-1960/ComfyUI_Eclipse.git`) to ensure reliable H3 Lipsync installation.

## [v3.75] – 2026-12-11 (includes v3.72–v3.75)
### Image Studio — Ideogram 4.6 Dev Presets, Scheduler Controls & UI Polish
- **Ideogram 4.6 Dev Presets (`server.py`, `comfy_client.py`, `web/app.js`):**
  - Added `"Ideogram 4.6 Dev (BF16)"` (`[D] ideogram/ideogram_4.6_bf16.safetensors`, `ideogram/qwen3vl_8b_bf16.safetensors`, `clip_type="ideogram4"`, `ideogram/flux2-vae.safetensors`) to `DEFAULT_MODEL_PRESETS` alongside `"Ideogram 4.6 Dev"` (INT8), with matching `MODEL_META` and `SAMPLER_SUGGESTIONS` entries.
  - Added `"Ideogram 4.6 Dev (20 Steps)"` (`steps=20`, `cfg=1.0`, `euler`/`simple`) to `DEFAULT_SAMPLER_PRESETS`, `VALID_SAMPLER_PRESETS`, and `SAMPLER_META` while keeping the original `"Ideogram 4.6 Dev"` (`12` steps) preset intact.
- **Configurable `Ideogram4Scheduler` Parameters (`web/index.html`, `web/app.js`, `server.py`, `comfy_client.py`):**
  - Added an **Ideogram 4 Scheduler** section (`#ideogramSchedulerGroup` with `mu`, `std`, `alpha` inputs, defaults `1.25 / 2.25 / 0.25`, and a `.btn-action` `↺ Default` reset button) that appears only when an Ideogram model (`clip_type == "ideogram4"` or `"ideogram"` in name) is selected.
  - Persisted `ideogram_mu`, `ideogram_std`, and `ideogram_alpha` in UI state and wired them through `POST /api/generate` -> `build_flexmod_api_prompt()` into node `2146` (`Ideogram4Scheduler`).
- **Dark Theme Input Styling (`web/style.css`, `web/index.html`):**
  - Added `input[type="number"]` to the global dark-theme input rules (`--panel-alt` background, `--line` border, `--accent` focus ring) and switched `#ideogramSchedulerGroup` fields to `.overlay-mini-field`.
- **Documentation (`README.md`, `README.de.md`):**
  - Added a concise **GPL-3.0 Disclaimer / Haftungsausschluss** section covering as-is usage, user responsibility for AI-generated content, and third-party dependencies.
- **VideoMaker Model Download URLs (`modules/video_models.py`):**
  - Fixed 4 broken Hugging Face download URLs (`HTTP 404`) for `wan2.1_t2v_1.3b_bf16.safetensors`, `wan2.1_t2v_14B_bf16.safetensors`, `wan2.1_i2v_480p_14B_bf16.safetensors`, and `wan2.1_infiniteTalk_single_fp16.safetensors` by pointing them to the active `Comfy-Org/Wan-2.1` and `Comfy-Org/Wan_2.1_ComfyUI_repackaged` repositories.

## [v3.71] – 2026-12-11
### Workflow Layout Cleanup & Default Switch (`TA-FLEXMOD-LLM_v2.96.json`)
- **Cleaned Workflow & New Default (`workflows/TA-FLEXMOD-LLM_v2.96.json`, `server.py`, `StudioCockpit.spec`):**
  - Created `TA-FLEXMOD-LLM_v2.96.json` with all node and title-bar overlaps resolved across **Model Loader / Attention / LORA Manager**, **Prompting**, **SVE & KSampler & VAE Decode**, and **SeedVR2 Upscaler** while preserving all headers (`CRZLabel`), connections, values, and hidden `SetNode`/`GetNode` placements.
  - Aligned and recolored the copyright logo overlay nodes (`2131`–`2138`) to match `CR Overlay Text` / `CR Overlay Text (2)?`.
  - Set `workflows/TA-FLEXMOD-LLM_v2.96.json` as the active default workflow (`WORKFLOW_VERSION = "v2.96"`, `WORKFLOW_NAME = "TA-FLEXMOD-LLM v2.96"`) and removed the obsolete `v2.93`–`v2.95` workflow files.

## [v3.69] – 2026-12-10
### ComfyUI Restart Detection & Timeout Fix
- **Reliable Reboot Trigger & Longer Startup Wait (`modules/video_comfy.py`, `server.py`):**
  - Updated `VideoComfyClient.restart_comfyui()` and `POST /api/comfy/restart` to check `/api/manager/reboot`, `/manager/reboot`, and `/manager/restart` (treating `RemoteDisconnected`, `ConnectionResetError`, and `ConnectionAbortedError`—including when wrapped in `URLError`—as a successful reboot trigger).
  - Increased the post-reboot readiness wait from ~28s / ~38s to **120 seconds** (`120 × 1s` after the initial 3s pause) so slower ComfyUI restarts with many custom nodes no longer report false-positive timeout or "unreachable" errors.

## [v3.68] – 2026-12-10
### Single-Instance Lock
- **Prevent Multiple Running Instances (`server.py`):**
  - Added `_acquire_single_instance_lock()` using a Windows named mutex (`Local\tA-Studio-Cockpit-SingleInstance` via `CreateMutexW`, with an `fcntl.flock` fallback on non-Windows platforms) right at the start of `main()`.
  - If an instance is already running, a second launch immediately exits with a clear message (and a Windows warning dialog in the compiled `.exe`) instead of starting a duplicate process.

## [v3.67] – 2026-12-10
### Fast Startup, ComfyUI Status & `Image2Prompt` Upload Stability
- **Avoid Slow `/models/*` & Bulk `/object_info` Scans (`server.py`):**
  - Updated `_collect_installed_comfy_models()` to query fast `/object_info/{loader_node}` endpoints (`UNETLoader`, `UnetLoaderGGUF`, `CheckpointLoaderSimple`, `CheckpointLoader`, `DiffusionModelLoader`, ~5 ms each) **first**, only falling back to `/models/diffusion_models`, `/models/unet`, and `/models/checkpoints` if no models were found (on ComfyUI v0.19+, `/models/diffusion_models` and `/models/unet` can stall ComfyUI's event loop for >10s).
  - Updated `handle_generate()` VAE validation to check `/object_info/VAELoader` first before falling back to `/models/vae`.
  - Updated `handle_check_nodes()` to query individual `/object_info/{node}` endpoints (`max_workers=4`, `timeout=5.0`, 1 retry, indeterminate tracking) instead of the full `/object_info` dump, which can exceed 10 seconds and block ComfyUI's event loop (causing `POST /upload/image` for `Image2Prompt` to fail/time out).
- **Parallel Startup & Immediate ComfyUI Status (`web/app.js`):**
  - Updated `initApp()` to run `checkComfyStatus()`, `checkLLMStatus()`, `refreshPresetsFromComfy()`, `loadLLMModelsFromComfy()`, and `syncWorkflowLoras()` in parallel instead of waiting for presets, LLM models, LoRAs, and gallery history before checking ComfyUI status.

## [v3.65] – 2026-12-10
### ComfyUI Custom Node Check — Fix False-Positive Missing-Nodes Modal
- **Reliable `/api/check_nodes` Detection (`server.py`):**
  - Updated `handle_check_nodes()` to query `GET /object_info` in a single request (`timeout=8.0`) instead of firing 30+ concurrent `/object_info/{node}` requests with a 3-second timeout, preventing transient timeouts from falsely reporting installed nodes (such as `TAFastLaplacianSharpen` or `PixaromaResolution`) as missing.
  - Added a resilient per-node fallback (`max_workers=4`, `timeout=6.0`, 1 retry) that tracks indeterminate/timed-out checks separately so transient HTTP errors no longer trigger the **Missing ComfyUI Custom Nodes** modal.

## [v3.63] – 2026-12-10
### MusicMaker — `MelBandRoFormer` Download & Export Format Fix for `Enhance & Master`
- **`MelBandRoFormer_fp16.safetensors` in Models & Status (`modules/music_maker/music_service.py`, `web/music/i18n.js`):**
  - Added `melband-roformer-vocals` (`MelBandRoformer_fp16.safetensors`, `diffusion_models`) to `_plenio_models()` so users can download it directly from **Models & Status**.
  - When present in ComfyUI, `_run_plenio_comfy_stems_fallback()` automatically uses `MelBandRoFormerModelLoader` + `MelBandRoFormerSampler` for a cleaner `(vocals).flac` stem while keeping `drums`, `bass`, `other`, and `rest` from BS-RoFormer.
- **Respect Export Format Checkboxes in Plenio 2.0 (`web/music/app.js`, `modules/music_maker/music_service.py`):**
  - Updated `runPlenioV2Enhance()` and `runPlenioV2Cover()` to pass `release: { flac, mp3, wav }` from `#expFlac`, `#expMp3`, `#expWav`, and forwarded `release` in `start_plenio_v2_job()` so `.mp3` is no longer created when only **FLAC** is selected.

## [v3.62] – 2026-12-10
### MusicMaker — Mastered 48 kHz FLAC Input for `Enhance & Master` Stem Separation
- **Cleaner Stem Source (`modules/music_maker/music_service.py`):**
  - Updated `start_plenio_v2_job()` so the BS-RoFormer stem-separation fallback (`_run_plenio_comfy_stems_fallback()`) now uploads and separates the mastered 48 kHz `.flac` output from `enhance-master` (when available) instead of the original uploaded `.mp3`/source file, reducing compression artifacts and improving vocal/stem clarity.

## [v3.61] – 2026-12-10
### MusicMaker — BS-RoFormer Stem Fallback for Plenio 2.0 `Enhance & Master`
- **Automatic ComfyUI Stem Separation Fallback (`modules/music_maker/music_service.py`):**
  - Added `_run_plenio_comfy_stems_fallback()` to `start_plenio_v2_job()` when `template == "enhance-master"` and `stems == True`, because Plenio 2.0's `4 · Enhance & Master` workflow currently skips the top-level `PlenioStemMixer` when triggered via Song API v2.
  - When Plenio v2 returns no stem files, MusicMaker now runs Plenio's own `LoadAudio` → `PlenioAudioModelLoader` (separation / BS-RoFormer) → `PlenioSeparateStems` → `PlenioStemMixer` (`save_all: true`) → `PlenioExportRelease` pipeline via ComfyUI `/prompt`, saves the resulting stems (`vocals`, `drums`, `bass`, `other`, `rest` as `.flac`) into the active output folder (or song subfolder), and attaches them to the job result and history.

## [v3.60] – 2026-12-10
### MusicMaker — Optional Per-Song Subfolders
- **Per-Song Subfolder Option (`modules/music_maker/music_service.py`, `web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`):**
  - Added the `song_subfolders` config option (default `false`) and the **Create a subfolder per song** / **Unterverzeichnis pro Song erstellen** checkbox (`#cfgSongSubfolders`) in MusicMaker Settings.
  - When enabled, generated songs (audio, stems, cover art, subtitles, Voice Swap, and Plenio 2.0 Enhance & Master / AI Cover / MiniMax outputs) are saved into a sanitized `<song_title>/` subfolder inside `music_output_dir` or `RENDERS_DIR`.
  - Updated `/api/music/view` (`_view()`), `fetch_audio_to_file()`, `_move_media_to_custom_dir()`, `_get_history()`, and history deletion (`_delete_history_entry()`) to resolve, serve, and clean up files inside song subfolders while remaining backward-compatible with existing flat-directory entries.

## [v3.58] – 2026-12-10
### Header — Live ComfyUI Version Badge
- **ComfyUI Version Display (`server.py`, `web/index.html`, `web/style.css`, `web/app.js`):**
  - Extended `GET /api/status` (`handle_status()`) to read `system.comfyui_version` from ComfyUI `/system_stats` and return `comfyui_version`.
  - Added the `#brandComfy` (`.brand-badge-comfy`) badge directly after `#brandWf` (`WF vX.XX`) in the top header bar with bilingual `brand_comfy_title` tooltip (`Aktuelle ComfyUI-Version` / `Current ComfyUI Version`), automatically showing `ComfyUI vX.Y.Z` while connected and hiding when ComfyUI is offline.

## [v3.57] – 2026-12-10
### Image Studio — Inline Right-Aligned Multi-Prompt Controls
- **Prompt-Hub Header Layout (`web/index.html`, `web/style.css`):**
  - Fixed `#selMultiPromptSplit` (`width: auto !important`) and `.multi-prompt-controls` (`flex-wrap: nowrap; margin-left: auto`) so the split-mode selector, **`Multi · N`** toggle, and **`✕ Clear`** button stay compact on a single right-aligned row with **`✕ Clear`** placed directly after **`Multi`**.

## [v3.56] – 2026-12-10
### Image Studio — Multi-Prompt Mode (`Multi · N`), Split Modes & Clear Button
- **Multi-Prompt Queue in `TAPromptHub` (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Added a **Multi** toggle (`#btnMultiPromptToggle` showing live prompt count `✓ Multi · N`), split-mode selector (`#selMultiPromptSplit` for **Line** or **`---` / Block** separation), and **✕ Clear** button (`#btnClearPrompt`) directly in the Main Prompt header.
  - Refactored image generation into `runSingleGenerationJob()` so enabling Multi-Prompt processes all detected prompts sequentially (showing `[i/N]` progress on the Generate button, respecting **Cancel**, skipping Auto-Random Prompt overwrite while keeping Additional/Negative prompts, Batch, and LLM `Text2Prompt` / `Image2Prompt` nodes working per prompt), with full DE/EN i18n, Prompt-Hub help docs, and state persistence (`multi_prompt_enabled`, `multi_prompt_split`).

## [v3.55] – 2026-12-10 (includes v3.52 – v3.55)
### Image Studio — Ideogram 4.6 Dev Support (`TA-FLEXMOD-LLM v2.95`), LoRA Filtering & Preset Editor Parity
- **Native Ideogram 4.6 Workflow Branch (`workflows/TA-FLEXMOD-LLM_v2.95.json`, `comfy_client.py`, `server.py`, `StudioCockpit.spec`):**
  - Added `TA-FLEXMOD-LLM_v2.95.json` (preserving `v2.94`) with a parallel `LazySwitchKJ` (`2149`) sampling branch (`RandomNoise` `2144`, `KSamplerSelect` `2145`, `Ideogram4Scheduler` `2146` with `mu=1.25`, `std=2.25`, `alpha=0.25` and live `width`/`height` from `PixaromaResolution` `2120`, `BasicGuider` `2147`, and `SamplerCustomAdvanced` `2148`) routed into `VAEDecode` (`844`).
  - Updated `build_flexmod_api_prompt()` and `server.py` to activate the Ideogram branch automatically whenever an Ideogram preset (`"ideogram"` in name or `clip_type == "ideogram4"`) is selected, passing `sampler_steps`, `sampler_name`, and `seed`, and added default `Ideogram 4.6 Dev` model & sampler presets (`12` steps, `euler`, `CFG 1.0`).
- **Case-Sensitive `TASamplerPreset` Matching (`server.py`, `comfy_client.py`):**
  - Passed live ComfyUI `/ta_sampler_presets/list` keys via `valid_sampler_presets` into `build_flexmod_api_prompt()` so custom user casing (e.g., `Ideogram 4.6 DEV` vs `Ideogram 4.6 Dev`) is preserved instead of triggering `Value not in list` validation errors.
- **`ideogram` LoRA Category & `Match Model` Filtering (`server.py`, `web/app.js`, `web/index.html`):**
  - Added `"ideogram"` detection to `detect_lora_category()` in `handle_workflow_loras()` (checked before `"qwen"` so Ideogram Qwen3-VL LoRAs categorize as `"ideogram"`), added `ideogram` to `getModelCategoryMatch()` so **Match Model** excludes unrelated LoRAs (such as Z-Image) when an Ideogram preset is active, and added the `Ideogram` option to `#loraCategorySelect`.
- **Optional `Unconditional Model` Field in Model Preset Editor (`web/app.js`):**
  - Added the optional **Unconditional Model (optional)** (`unconditional_model`) dropdown to `renderNativeModelPresets()` (populated from `peModelOptions.models` with an empty `—` option, placed next to **Shift (ModelSamplingAuraFlow)**) and initialized `unconditional_model: ""` for new presets in `btnAddModelPreset`, matching `TA-ComfyUI-Nodes-Pack` v2.2.8 (`TAModelPreset`).

## [v3.50] – 2026-12-09
### VideoMaker — Fix `custom_nodes` Path Resolution & `comfy_dir` Config Shadowing
- **Global `comfy_dir` Precedence & Sync (`modules/video_maker.py`, `server.py`):**
  - Fixed `video_maker.load_config()` prioritizing stale `comfy_dir` values stored in `data/video_maker/config.json` over the global `comfy_dir` configured in **Settings & Connections** (`data/config.json`); `studio.get("comfy_dir")` now takes precedence, `POST /api/video/config` no longer copies `studio["comfy_dir"]` into `data/video_maker/config.json` when `comfy_dir` is not part of the request body, and `POST /api/config` syncs `comfy_dir` updates/clears to `data/video_maker/config.json`.
- **Launch Script & Output Directory Fallbacks (`modules/video_comfy.py`, `modules/video_maker.py`):**
  - Extended `ComfyClient` (`launch_cmd`, `output_dir`) and `ComfyClient.get_custom_nodes_path()` with `_check_dir_for_custom_nodes()` to sanitize quoted/file `configured_comfy_dir` inputs and fall back to the configured ComfyUI launch script directory and `output_dir` parent directories (resolving custom Easy-Install roots such as `C:\comfyui-easy-4000\...`).

## [v3.49] – 2026-12-09 (includes v3.42 – v3.49)
### Image Studio — MOSS / KROMOSS Support, `TA-FLEXMOD-LLM v2.94`, Pixaroma `Normal | Big` & Live `Model Shift`
- **MOSS / KROMOSS Workflow & Presets (`workflows/TA-FLEXMOD-LLM_v2.94.json`, `comfy_client.py`, `server.py`, `web/app.js`, `StudioCockpit.spec`):**
  - Added `TA-FLEXMOD-LLM_v2.94.json` (preserving `v2.93`) with a conditional `SkipLayerGuidanceDiTSimple` node (`single_layers="22"`, `0.0–0.5`) gated behind `LazySwitchKJ` (`2143`) before `TAKSampler`; `build_flexmod_api_prompt()` enables it automatically only for MOSS / KROMOSS models when `CFG > 1.0`.
  - Updated `KROMOSS` defaults (`SAMPLER_SUGGESTIONS["KROMOSS"]` → `"MOSS-Image SFT"` with `50 Steps · euler/sgm_uniform · CFG 3.0`, default `shift: 5` in `DEFAULT_MODEL_PRESETS`) and removed obsolete legacy `TA-FLEXMOD-LLM_v2.90.json`–`v2.92.json` workflows.
- **Pixaroma Resolution `Normal | Big` Toggle (`web/index.html`, `web/style.css`, `web/app.js`):**
  - Added the `Normal | Big` scale toggle (`#pixScaleSwitch`) and `PIXAROMA_BIG_SIZES` / `PIXAROMA_BIG_DEFAULTS` (4–17 MP presets across all 9 aspect ratios on the 32 px grid, e.g. `2560 × 1440` up to `5472 × 3072` for `16:9`) to the **Resolution Pixaroma** card with `pix_scale` persistence.
- **Live `Model Shift (AuraFlow)` Indicator (`web/index.html`, `web/app.js`):**
  - Added a live **Model Shift (AuraFlow)** indicator (`#modelShiftGroup`, `#modelShiftVal`, `#modelShiftHint`) directly below **Flux Guidance Gate** displaying the active `shift` value from `TAModelPreset` (`/api/presets`) for the selected model, with a click shortcut to open the Model Preset Editor.

## [v3.40] – 2026-12-09
### Auto-Updater — Periodic Background Check & Blinking Version Badge
- **Background Update Polling & Version Badge (`web/app.js`, `web/style.css`):**
  - Added a 30-minute background `setInterval` check (`checkUpdates(false, true)`) in `initUpdateChecker()` so running instances detect new GitHub releases without interrupting active work with a popup modal.
  - Added `.brand-badge.is-update-blink` (yellow `pulseRestartBtn` blink + update tooltip) on `#brandVersion` whenever `update_available` is true; clicking `#brandVersion` opens the update modal directly.

## [v3.39] – 2026-12-09
### VideoMaker — Extension Status Check Feedback & Cache-Busting
- **Check Status Again Button (`web/index.html`, `web/video_module.js`):**
  - Added loading state (`Checking...` / `Prüfe...`), toast confirmation, cache-busting (`?_=<timestamp>`, `cache: "no-store"`), and automatic `refreshRefPacksCatalog()` refresh to `loadExtensions(manual)` when clicking `#vm_btnCheckExtensions`.

## [v3.38] – 2026-12-09
### VideoMaker — Remove Redundant ComfyUI-MagCache from Optional Extensions
- **Optional Extensions Cleanup (`modules/video_comfy.py`):**
  - Removed `ComfyUI-MagCache` (`Zehong-Ma/ComfyUI-MagCache`) from `list_essential_extensions()`, as MiniMax H3 does not use `_apply_video_cache_node()` and current ComfyUI versions already include native `EasyCache` (which `auto` mode prefers first).

## [v3.37] – 2026-12-09
### VideoMaker — Remove Incompatible ComfyUI-TeaCache from Optional Extensions
- **Optional Extensions Cleanup (`modules/video_comfy.py`):**
  - Removed `ComfyUI-TeaCache` (`welltop-cn/ComfyUI-TeaCache`) from `list_essential_extensions()`, as it fails to import on current ComfyUI versions (`ImportError: cannot import name 'precompute_freqs_cis' from 'comfy.ldm.lightricks.model'`) and `_attach_cache_node()` already prefers native `EasyCache` and `ComfyUI-MagCache`.

## [v3.36] – 2026-12-09
### Settings — Explicit ComfyUI Folder Configuration
- **ComfyUI Folder Field (`web/index.html`, `web/app.js`, `server.py`):**
  - Added an explicit **ComfyUI Folder (optional)** (`#inpComfyDir` + `#btnBrowseComfyDir`) input with folder picker in **Settings & Connections** under **ComfyUI**, persisted to `data/config.json` (`comfy_dir`) and synced with the Missing Nodes dialog.
  - Updated `load_config()` to include `"comfy_dir": ""` by default and `_resolve_comfy_paths()` to honor `cfg["comfy_dir"]` in the WSL path resolution branch as well.

## [v3.34] – 2026-12-08
### Auto-Updater — Parallel Multi-Stream Range Downloads
- **Faster GitHub Release Downloads (`modules/updater.py`):**
  - Added `_download_update_archive()` and `_download_single_stream()` using up to 6 concurrent HTTP `Range` streams (`256 KB` buffer per read, pre-allocated target file, per-range retries, and automatic single-stream fallback) to bypass single-TCP-stream throttling on GitHub's asset CDN.

## [v3.33] – 2026-12-08
### MusicMaker — Move Music Outputs Without Duplicates
- **Custom Music Output Folder (`modules/music_maker/music_service.py`):**
  - Added `_move_file_clean()` and `_move_media_to_custom_dir()` so that when **Music Output Folder** (`music_output_dir`) is configured in Settings, generated audio files, sidecar `.srt` subtitles, and Plenio v2 / Voice Swap outputs are **moved** out of `ComfyUI/output/<subfolder>` and `data/music/renders` into `music_output_dir` instead of leaving duplicate copies behind (cleaning up temporary `render_<id>_*` files after metadata extraction).
  - Updated `_view()`, `fetch_audio_to_file()`, and `delete_history_item()` to resolve and delete files directly in `music_output_dir`.

## [v3.31] – 2026-12-08 *(includes v3.09 – v3.31)*
### VideoMaker — SeedVR2 2K/4K Upscaler, Unified UI, Persistence & Path/Dialog Fixes
- **SeedVR2 AI 2K/4K Video Upscaler (`modules/video_comfy.py`, `modules/video_stitcher.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`):**
  - Added `SeedVR2VideoUpscaler` support (`resolve_seedvr2_models()`, `upscale_video_seedvr2()`) and `1080p` / `2K (1440p QHD)` / `4K (2160p UHD)` target resolution support across Auto-Upscale (Storyboard, Quick Clip, Morph, Stitch) and FFmpeg Lanczos (`upscale_video_ffmpeg()`, fixing missing `upscale_video_1080p()`).
  - Added `POST /api/video/upscale` and `_upscale_video_worker()` plus a dedicated **💎 AI Video Upscaler (YouTube 2K / 4K)** card (`#vm_postUpscaleCard`) in the Studio Player & Edit tab to upscale existing videos without re-rendering.
  - Fixed `upscale_video_relayvsr()` referencing non-existent output index `["4", 2]` on `RelayVSRConditioning` (`[positive (0), latent (1)]`).
- **Clean Mode Switcher & Unified Auto-Upscale Controls (`web/style.css`, `web/index.html`, `web/video_module.js`):**
  - Converted `#vm_modeSeg` into a balanced 2-column grid with single-line labels.
  - Merged the redundant `Auto-upscale final video to 1080p+` checkbox into `#vm_selUpscaleTarget` (`Off (Keep Render Resolution)` / `1080p` / `2K` / `4K`) stacked directly above `#vm_upscaleEngineField` (auto-hidden when `Off` is selected), with legacy `ui_state` migration in `restoreUiState()`.
- **Sidebar & GPU Profile Persistence (`modules/video_maker.py`, `web/video_module.js`):**
  - Added `"ui_state"` to `DEFAULT_VIDEO_CONFIG` and `load_config()` so sidebar settings (`#vm_selProfile`, `#vm_selUpscaleEngine`, `#vm_selUpscaleTarget`) survive restarts.
  - Guarded `saveUiState()` with `_vmReadyForPersist` until `loadServerConfig()` + `restoreUiState()` finish, skipped saving during startup/language `renderScenes()` calls, and prevented `pollStatus()` from applying the offline `8.0 GB / eco` fallback before ComfyUI connects.
  - Fixed `handle_get()` / `handle_post()` returning `None` instead of `True` (eliminating trailing `404` responses after `200 OK` JSON replies).
- **`custom_nodes` Drive Detection & Download Dialog Feedback (`modules/video_comfy.py`, `web/video_module.js`):**
  - Updated `get_custom_nodes_path()` to tokenize process command lines via `shlex.split(..., posix=False)` and scan all existing Windows drive letters `C:`–`Z:` (instead of only `C:`–`G:`) so ComfyUI installations on secondary drives (e.g., `Q:`) are detected automatically.
  - Updated `checkModels(showModalIfMissing)` / `openDownloadModal()` to show a clear status toast when `data.is_ready` is already `true` or when the model check fails instead of silently doing nothing.

### MusicMaker — Live MiniMax Music 3 / Plenio v2 Progress, Editor Restoration & Viking Template
- **Live Progress Polling & Indeterminate Bar (`modules/music_maker/music_service.py`, `web/music/app.js`, `web/music/style.css`):**
  - Updated `_poll_plenio_v2_job()` to parse numeric `progress`, `percent`, `value`/`max`, and `step`/`total` fields as well as `stage` labels (`phase.queued` / `phase.render`) instead of stalling on `phase.preparing` at `0%`.
  - Added a smooth asymptotic `~XX%` progress fallback with `indeterminate: true` and an animated `#pBar.is-indeterminate` shimmer when Plenio v2 runs without intermediate step counts.
- **Editor State & Lyrics Restoration (`web/music/app.js`, `modules/music_maker/music_service.py`):**
  - Updated `loadSongIntoEditor()` to restore the active Song Engine (`YuE2` vs. `MiniMax Music 3`) from `songData.options.engine` and fall back to `songData.record` / `songData.brief["vocals.lyrics"]` for lyrics, title, style, and artwork prompt.
  - Populated `sheet` and `title` in `_postprocess_song_results()` from embedded FLAC `record` metadata, `brief["vocals.lyrics"]`, or output filenames for `auto` / `minimax` renders.
- **Cinematic Viking / Dark Nordic Template (`data/plenio_templates.json`, `web/music/app.js`, `modules/music_maker/music_service.py`):**
  - Added the `folk/viking-dark-nordic-vocal` (*Cinematic Viking / Dark Nordic*) template, merged local `plenio_templates.json` entries into live `options["template"]` / `/api/music/templates`, and mapped `_LOCAL_ONLY_TEMPLATES` to `"none"` in `_coerce_brief()`.

## [v3.08] – 2026-12-07
### Gallery — Skip Unused Inline `<lora:...>` Tags in ComfyUI Prompts
- **ComfyUI Prompt Filter (`server.py`, `modules/gallery_indexer.py`):**
  - Inline `<lora:...>` tags from `positive_prompt` (e.g., `TAPromptHub`) are now merged in `extract_image_metadata()` only for non-ComfyUI prompts (A1111/Forge) (`if meta["positive_prompt"] and not has_comfy_prompt:`), as ComfyUI does not load LoRAs from positive prompt text and only uses dedicated loader nodes (`LoraLoader`, `Power Lora Loader`, `Lora Loader (LoraManager)`).
  - Bumped `meta_v` in `modules/gallery_indexer.py` from `4` to `5` so affected gallery entries are automatically refreshed on the next scan.

## [v3.07] – 2026-12-07
### Gallery — Readable LoRA Chips & Active-Only Filtering
- **LoRA Chip Contrast (`web/style.css`):**
  - `.gal-lb-tech-chip.is-lora` mistakenly used `--accent-soft` (14% opacity background color) as its text color, making LoRA chips in the Lightbox Inspector unreadable. Updated to `color: var(--accent-bright, #c4b5fd)`, `background: var(--accent-soft)`, and `border-color: var(--accent-border)`.
- **Show Only Active LoRAs (`server.py`, `modules/gallery_indexer.py`):**
  - `extract_image_metadata()` now properly evaluates `Lora Loader (LoraManager)` (`inp["loras"]`, including the `{"__value__": [...]}` wrapper): disabled LoRAs (`active: false`) and zero-strength LoRAs (`LoraLoader`, `Power Lora Loader`, `LoraManager`, inline `<lora:...:0>`) are excluded and are no longer re-imported from the `text` field.
  - Bumped `meta_v` in `modules/gallery_indexer.py` from `3` to `4` so existing gallery entries are automatically cleaned up on the next scan.

## [v3.05] – 2026-12-06
### Gallery — Unified Cockpit Styling for `.btn-primary`
- **Button Styling (`web/style.css`):**
  - Styled `.btn-primary` (used by `#btnGalLbApply` "⚡ Load parameters into Images" and `#btnGalWmApply` "💧 Apply (Copy)") with the unified accent gradient matching `.btn-generate`, instead of falling back to the unstyled browser default button.

## [v3.04] – 2026-12-06
### Gallery → Images — Multi-Root Preview Fix & Button Rename
- **Preview Image on Load into Images (`web/app.js`):**
  - `extractAndApplyImageMetadata()` now loads `mainPreview.src` for gallery images via `/api/gallery/media?root=...&path=...` instead of `/output/<encoded_path>`, ensuring images from secondary roots (e.g., `2025`) and subfolders display properly in the preview.
- **Clearer Button Label (`web/index.html`, `web/gallery_module.js`):**
  - Renamed `⚡ Parameter ins Cockpit laden` / `⚡ Load parameters into Cockpit` to **`⚡ Parameter ins Images-Modul laden`** / **`⚡ Load parameters into Images`**.

## [v3.03] – 2026-12-06
### Gallery — Lightbox Audio-Stage Visibility Fix
- **CSS `[hidden]` Fix (`.gal-lb-audio-stage[hidden]` in `web/style.css`):**
  - Added `.gal-lb-audio-stage[hidden] { display: none !important; }` because `display: flex` on `.gal-lb-audio-stage` overrode the HTML `hidden` attribute, causing the audio player to remain visible when viewing images or videos in the Lightbox.

## [v3.02] – 2026-12-06
### Gallery — Audio Lyrics Viewer, Local Whisper (GPU) & Headless Folder Fallback
- **Audio Lyrics in Gallery Inspector (`modules/gallery_indexer.py`, `web/index.html`, `web/gallery_module.js`, `web/style.css`):**
  - Added a Lyrics panel in the Lightbox Inspector for audio files: reads embedded lyrics from `Plenio FLAC` metadata, audio tags, and `.srt`/`.lrc`/`.txt` sidecar files (`/api/gallery/audio_lyrics`) and renders clickable timestamp cues to seek directly in the audio player.
  - **Local Whisper Detection (`/api/gallery/audio_lyrics/detect`):** Transcribes songs without embedded lyrics locally via `faster-whisper` with language selection (`Auto / EN / DE / FR / ES`, `#selGalLbLyricsLang`) and **`💾 Save`** (`/api/gallery/audio_lyrics/save`) as `.srt`/`.txt` sidecars next to the audio file.
- **Whisper CUDA GPU Acceleration & Hallucination Filter (`modules/music_maker/srt_translate.py`):**
  - `_load_whisper_model()` automatically detects available CUDA GPUs and prefers loading `small` (fallback `base`) on `cuda` (`float16` / `int8_float16`) with CPU fallback (`base` / `tiny`, `int8`) plus in-memory model caching.
  - `_is_garbled_whisper_segment()` filters out instrumental hallucinations (`Music`, `You`, `Thank you`, etc.), low-confidence/silence segments, and garbled characters during instrumental passages.
- **Headless/Browser Fallback for `+ Folder` (`web/gallery_module.js`):**
  - When `window.pywebview` is unavailable (browser/headless mode), `#btnGalAddRoot` opens a `window.prompt` input dialog for the folder path instead of blocking on `/api/browse_folder`.
  - Added `escapeHtml()` and timestamp parsing (`cue.time` / `cue.start`) in `renderAudioLyricsCues()`.

## [v3.01] – 2026-12-06 *(includes v2.97 – v3.01)*
### Gallery — Workflow Badge, Hover Top Bar, Full-Viewport Lightbox & "File & Format" Chips
- **Workflow Status Badge & Single-Row Hover Top Bar (`web/gallery_module.js`, `web/style.css`):**
  - Each gallery card displays a compact status badge on hover inside a shared top bar (`.gal-card-top-bar`) alongside `⚡` (`.gal-card-apply`) and `★`/`☆` (`.gal-card-fav`): **green `WF ✓`** when an embedded ComfyUI workflow is present (`item.has_workflow`) or **red `WF ✕`** without an embedded workflow (with bilingual DE/EN tooltip).
  - In **Explorer Rows view (`mode-rows`)**, the badge is rendered inline next to the filename (`.gal-row-wf-badge`) to save space.
- **Maximized Lightbox Image Display (`web/style.css`):**
  - Removed the fixed `min(1320px, 96vw)` / `min(860px, 92vh)` cap on `.gal-lightbox-dialog` (`calc(100vw - 16px)` × `calc(100vh - 16px)`) and reduced outer/stage padding (`.gal-lightbox`, `.gal-lightbox-stage`) from `20px` to `8px` so opened images and videos fill nearly the entire viewport.
- **Lightbox Inspector: "File & Format" Chips (`web/index.html`, `web/gallery_module.js`):**
  - Replaced the previous `#galLbMetaRow` text line below the filename with a dedicated `.gal-lb-field` chip panel (`#galLbFileInfoWrap` / `#galLbFileInfoChips`, **File & Format**) directly below **Tech & LoRAs**.
  - Displays resolution (`1536 × 1920`), megapixels (`2.95 MP`), aspect ratio (`formatAspectRatio()`, e.g. `4:5`), file size (`3.7 MB`), and creation date as unified chips.

## [v2.96] – 2026-12-06
### VideoMaker — Model Download Progress & Size Fix
- **Accurate File Sizes & Progress Reporting (`modules/video_models.py`, `modules/video_maker.py`):**
  - Corrected `size_gb` for `minimax_h3_video_vae_fp16.safetensors` (`0.4` → `4.85` GB) and `minimax_h3_audio_vae_fp32.safetensors` (`0.3` → `0.56` GB) to match actual HuggingFace file sizes, preventing download progress from jumping to `100%` after ~750 MB.
  - `_download_worker()` cleanly resets `progress_pct`, `speed_mbps`, and `current_file` on start and probes exact `Content-Range`/`Content-Length` total sizes of all missing models upfront via `_probe_remote_size()`.
  - `download_chunk()` subtracts bytes already written during a failed attempt on chunk retries so retries do not artificially inflate the percentage.
- **Visible Progress Bar in Download Modal (`web/style.css`):**
  - Added `.vm-modals-root .progress-wrap` and `.vm-modals-root .progress-bar` styles so the progress bar renders properly in the model check modal (`#vm_modelModal`).

## [v2.95] – 2026-12-06
### Library — "🌐 All Folders" Overview (`root=all`)
- **Cross-Root Media View (`modules/gallery_indexer.py`, `web/gallery_module.js`):**
  - When multiple roots are mounted, the root dropdown (`#selGalRoot`) now includes **🌐 All Folders** (`root=all`) at the very top.
  - `/api/gallery/items` aggregates all existing roots when `root=all` (including search, filtering, sorting, pagination, and summed counts for `All Media`, `Favorites`, `(Root Folder)`, and `Purgatory`); `/api/gallery/rescan` rescans all roots in `all` mode.
  - Hides the folder tree (`#galFolderTree`), `+ New`, batch folder target selector, remove-root button, and duplicate finder in `all` mode; favorites, Purgatory, notes, delete, watermark, open-folder, and clean-PNG actions route to each item's `item.root`.

## [v2.94] – 2026-12-06
### Image Studio — Full-HD Layout Fixes (`<= 1920px`)
- **Prompt Hub & LoRA Stack Header (`web/style.css`):**
  - Under `@media (max-width: 1920px)`, `.prompt-hub-toolbar` (Prompt and Style rows in Prompt Hub) wraps cleanly into two lines so the mode/category `<select>` no longer collides with the `Auto` checkbox and `💾 Save` is no longer clipped on the right edge.
  - `#cardLora .card-header` remains single-line below `<= 1920px` (`flex-wrap: nowrap`) so the collapse chevron (`▾`) does not wrap onto a second line.
  - Larger monitors (`> 1920px`, e.g., `2560×1440`) remain completely unchanged.

## [v2.93] – 2026-12-06
### Watermark Studio — Fine-Tuning (Offset X/Y Sliders)
- **Position Fine-Tuning (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):**
  - Added two percentage sliders **Offset X** (`#rngGalWmOffsetX`, `-25%` to `+25%`, `0.5%` step) and **Offset Y** (`#rngGalWmOffsetY`, `-25%` to `+25%`, `0.5%` step) plus a **↺ 0** reset button (`#btnGalWmOffsetReset`) in Watermark Studio.
  - X/Y values render live in the canvas preview (`renderWmPreview()`), pass through `offset_x`/`offset_y` to `/api/gallery/watermark` and `watermark_items()` (both Text and Logo modes), and persist automatically in `localStorage` (`ta_gal_wm_prefs_v1`).

## [v2.92] – 2026-12-06
### Gallery — Stale Purgatory Cleanup & Watermark Visibility Fix
- **Purgatory Cleanup (`modules/gallery_indexer.py`):**
  - `scan_and_index()` now also prunes stale paths from `self._purgatory` (`purgatory.json`) when files no longer exist on disk, preventing newly generated files with the same filename (e.g., `*_wm.<ext>`) from automatically landing in Purgatory.
  - `watermark_items()` also explicitly removes newly created `outputs` paths from `self._purgatory` before running the rescan.

## [v2.91] – 2026-12-05
### VideoMaker — Storyboard Line-by-Line Split & LM Studio Support
- **Line-by-Line Scene Splitting (`modules/video_maker.py`):**
  - `_split_storyboard_lines()` detects multi-line input in the Storyboard Assistant (`vm_aiIdeaInput`) so each non-empty line is drafted as its own scene in chronological order instead of copying the entire text block into every scene (`_generate_storyboard_template()`, `_normalize_storyboard_scenes()`, `_build_storyboard_llm_prompt()`).
- **LM Studio (`lms`) Support (`modules/video_maker.py`):**
  - `query_lmstudio_storyboard()` and `generate_ai_storyboard_director()` now also support **LM Studio** directly (`lms_url`, e.g., `http://127.0.0.1:1234/v1` or `LMStudio/<model>`) via the OpenAI-compatible API alongside Ollama and Gemini.

## [v2.89] – 2026-12-05
### Watermark Studio — Persistent Logo & Settings
- **LocalStorage Persistence (`web/gallery_module.js`):**
  - The selected PNG/WebP logo (`logoDataUrl` + filename) and all Watermark Studio settings (mode, text, font, position, color, opacity, size, and "Keep prompt & metadata") are now persisted under `ta_gal_wm_prefs_v1` in `localStorage` and automatically restored on reload or restart.

## [v2.88] – 2026-12-05
### Watermark Studio — Optional Prompt & Metadata Preservation
- **Metadata Option (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):**
  - Added `#chkGalWmKeepMeta` checkbox ("Keep prompt & metadata (PNG/EXIF)", unchecked by default so exported copies strip prompts).
  - When enabled, `watermark_items()` copies existing `im.text` chunks (`PngImagePlugin.PngInfo`) for PNGs and `exif` data for JPEG/WebP into the generated `*_wm.<ext>` copy.

## [v2.87] – 2026-12-05
### Watermark Studio — Immediate Gallery Refresh
- **Gallery Index Fix (`modules/gallery_indexer.py`):**
  - Reset `self._last_scan_ts = 0.0` in `watermark_items()` before `self.scan_and_index(force=False)` so the 2.5-second scan cooldown no longer skips newly created `*_wm.<ext>` files, making them visible in the Gallery immediately after clicking **Apply (Copy)**.

## [v2.86] – 2026-12-05
### Watermark Studio — Font Selector in Text Mode
- **Font Selection (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):**
  - Added the `#selGalWmFont` dropdown in Watermark Studio (`#galWatermarkModal`) under **📝 Text** with the same 9 fonts as the Image module (`Caveat`, `Roboto`, `Quicksand`, `Young Serif`, `Oswald`, `Impact`, `Comic`, `Pixelify`, `Alumni Sans`).
  - Added `GET /api/gallery/font?name=...` and `_find_font_file()` in `modules/gallery_indexer.py` (searching Comfyroll, app, and Windows font directories) for live canvas preview (`FontFace`) and `ImageFont.truetype()` rendering in `watermark_items()`.

## [v2.85] – 2026-12-05 (includes v2.76 – v2.85)
### Galerie — Boolean Search, Duplicate Finder, Watermark Studio (Live-Vorschau & PNG-Logo) & UI/Docs
- **Boolean Search (`modules/gallery_indexer.py`):**
  - `_matches_boolean_query()` unterstützt `AND` (Leerzeichen/Komma), `OR` (`|` / `OR`), `"exakte Phrasen"` und `-Ausschlüsse` bei voller Rückwärtskompatibilität.
- **Duplicate Finder (`modules/gallery_indexer.py`, `web/index.html`, `web/gallery_module.js`):**
  - `GET /api/gallery/duplicates` (exakter Abgleich über Dateigröße + SHA-256) und zentriertes `👯 Duplikate`-Modal mit großen, unbeschnittenen Vorschaubildern (`220px`, `object-fit: contain`), 1-Klick-Auswahl (ältestes Original bleibt erhalten) und sicherem Verschieben in Purgatory.
- **Watermark Studio (`modules/gallery_indexer.py`, `web/index.html`, `web/gallery_module.js`):**
  - `POST /api/gallery/watermark` und `💧 Wasserzeichen`-Modal (sowohl über Mehrfachauswahl **`☑ Auswahl (Strg+Klick)`** als auch direkt in der **Lightbox**) mit Echtzeit-Canvas-Vorschau (`cnvGalWmPreview`), **📝 Text** & **🖼️ PNG/WebP/SVG-Logo-Stempel**, Position (inkl. `tile`), Deckkraft, Skalierung (`2%–40%`), Fortschrittsbalken und zerstörungsfreiem Export als `*_wm.<ext>`.
- **Galerie-UI & Dokumentation (`web/index.html`, `README.md`, `TODO.md`):**
  - `galStatsBadge` ans rechte Ende der Galerie-Toolbar verschoben, `gallery_module.js?v=6` Cache-Buster aktualisiert, **Wotan** bei *Special Thanks* und den Abschnitt **Safe Updates & Private Data (`data/`)** in `README.md` ergänzt sowie Music-Ideen (`LRC-Lyrics-Sync`, `Waveform-Scrubber`) in `TODO.md` vorgemerkt.

## [v2.75] – 2026-12-05
### VideoMaker — Single-Scene Resolution, FPS & Seed Fix
- **Element ID Fix (`web/video_module.js`):**
  - Fixed `renderSingleScene()` reading nonexistent DOM IDs (`selectResolution`, `selectFps`, `inputVideoSeed`) instead of `selResolution`, `selFps`, and `getEffectiveVideoSeed()`, so single-scene renders now honor the selected resolution/aspect ratio, FPS, and seed settings.

## [v2.74] – 2026-12-05
### MusicMaker — YuE2 Checkpoint Depth Check, Writable Folder Guard & `HF_ENDPOINT` Support (Plenio 2.0.4)
- **YuE2 Checkpoint Depth Inspection (`modules/music_maker/music_service.py`, `web/music/app.js`):**
  - Added `_inspect_yue2_checkpoint_depth()` and `_scan_yue2_checkpoint_depths()` to inspect `.safetensors` headers (without loading weights) for `model.layers.*` and `text_encoders.model.layers.*` counts.
  - Flags non-standard depths (e.g., 38-layer YuE2-4.6B checkpoints on ComfyUI versions that silently build 28 layers) as warnings in `⚙️ Models & Status` (`GET /api/music/plenio/models` → `yue2_depth_warnings`) and console logs, and blocks mismatched music/text halves (`severity == "error"`) in `start_render()`.
- **Writable Model Folder Verification & `HF_ENDPOINT` Mirror Support (`modules/music_maker/music_service.py`):**
  - Added `_is_dir_writable()` probe in `_resolve_writable_model_dir()` and `_resolve_comfy_model_dir()` so read-only model folders (e.g., shared mounts) are skipped cleanly with clear DE/EN error messages.
  - Added `_rewrite_hf_endpoint()` so `HF_ENDPOINT` is respected when downloading Hugging Face models via `_download_missing_model()` and `_start_plenio_download()`.
- **ToDo List Updated (`TODO.md`):**
  - Added optional Plenio 2.0+ follow-ups (SSE event stream replacing polling, AAC/M4A compact export, and `yue2-daw` template support in `start_plenio_v2_job()`).

## [v2.73] – 2026-12-05 *(includes v2.69 – v2.73)*
### VideoMaker — Storyboard Keyframes, UI Handler Exports, Browse Buttons & Scene Persistence
- **Director Storyboard Keyframe Fix (`modules/video_comfy.py`):**
  - Updated `build_director_storyboard_workflow()` to use `"content": "composition"` instead of `"scene"` on `NGContextImage` start/end keyframe nodes, resolving ComfyUI's `Value not in list: content: 'scene'` prompt validation failure when rendering scenes or storyboards with Start/End frames.
- **VideoMaker Inline UI Handler Exports (`web/video_module.js`):**
  - Exposed inline-called Storyboard & VideoMaker handlers (`deleteScene`, `renderSingleScene`, `retakeSingleScene`, `updateScenePrompt`, `updateSceneField`, `updateSceneDuration`, `updateSceneContinuity`, `removeSceneFrame`, `triggerSceneImageUpload`, `analyzeSceneStartImage`, `generateSceneStartImage`, `playClip`, `resetQuickFrame`, `resetLongFrame`, `resetLipsyncFrame`, `resetLipsyncAudio`, `downloadOptionalModel`, `restartComfyUI`, `cancelActiveRender`, `loadExtensions`) from the IIFE scope onto `window` so scene delete, single-scene render, click-to-upload frame slots, and cancel/reset controls work without `ReferenceError`s.
- **Compact Left-Aligned Browse Buttons (`web/index.html`, `web/video_module.js`):**
  - Added localized **📂 Browse / 📂 Durchsuchen** buttons (`btnBrowseImage` / `btnBrowseImageTip`) cleanly left-aligned directly below every VideoMaker image dropzone (Storyboard scenes, Quick Clip, Morph, Long Clip, and Lipsync) so Start/End frame boxes stay aligned while allowing file-dialog selection alongside drag-and-drop.
- **Reliable Storyboard Scene Persistence Across Restarts (`web/video_module.js`):**
  - Added `saved_at` timestamps to `collectUiState()` and updated `restoreUiState()` to prefer the newer state between `localStorage` and server `config.ui_state` (automatically syncing newer local state back to `/api/video/config`), plus `pagehide` `keepalive` flushing and immediate server saves on `deleteScene()`, `clearAllScenes()`, and `resetDefaultScenes()`.

## [v2.68] – 2026-12-05
### Stability, Range Streaming, Limits & Frontend Hardening
- **DiscordGIF & MusicMaker Stability (`modules/discord_gif.py`, `modules/music_maker/music_service.py`):**
  - Added a `600s` overall polling timeout in `discord_gif.py` so stalled ComfyUI jobs no longer leave `AI_STATE["busy"]` permanently locked.
  - Fixed HTTP `Range: bytes=-N` suffix range calculation in `music_service.py` (`_stream_local_file`), tightened local audio fallback filename matching (preventing empty-filename/substring mismatches), and guarded `HISTORY_PATH` read-modify-write updates with `_history_lock`.
- **VideoMaker, Comfy & Stitcher Limits (`modules/video_maker.py`, `modules/video_comfy.py`, `modules/video_stitcher.py`):**
  - Copied `active_job` before JSON serialization in `/api/video/jobs/active` to avoid concurrent dict-mutation errors.
  - Added frame-count/FPS bounds (`17..3600` frames) and ZIP extraction member/size limits (`512 MB`) in `video_comfy.py`, plus newline filtering in `video_stitcher.py` concat lists.
- **Updater, Whisper Cache & Cleanup (`modules/updater.py`, `modules/music_maker/srt_translate.py`, `modules/music_maker/wsl_vocal_align.py`):**
  - Added member-count and uncompressed-size limits (`2 GB`) in `updater._safe_extract_zip()`.
  - Bounded `_whisper_cache` in `srt_translate.py` to 32 entries and replaced `tempfile.mktemp` in `wsl_vocal_align.py` with `tempfile.NamedTemporaryFile`.
- **Frontend URL Encoding & Protocol Checks (`web/app.js`, `web/music/app.js`):**
  - Added `encodeURIComponent(promptId)` in `/api/poll_generation` polling (`web/app.js`) and `_safeHrefUrl()` protocol validation (`http:`/`https:`/`/`) for subtitle and video download links (`web/music/app.js`).

## [v2.67] – 2026-12-05
### Non-Breaking Security, Bug & Concurrency Hardening
- **MusicMaker & Core Runtime Fixes (`modules/music_maker/music_service.py`, `modules/video_maker.py`, `comfy_client.py`):**
  - Added missing `base64` and `copy` imports in `music_service.py` (fixing `NameError` in `start_plenio_v2_job()` and `new_take`).
  - Removed erroneous `super().do_GET()` call in `video_maker.handle_get()`.
  - Removed local `KNOWN_LORA_TRIGGERS` shadowing in `comfy_client.py` so the full module-level trigger mapping is used.
  - Replaced loose substring matching (`in sf`) when cleaning `uvr_stems/` with strict prefix/delimiter checks, and switched SRT file reads to `encoding="utf-8-sig"` to handle UTF-8 BOMs cleanly.
- **Write-Target Path Traversal Hardening (`modules/video_maker.py`, `modules/discord_gif.py`, `modules/updater.py`):**
  - Sanitized `output_name` (`os.path.basename` + `commonpath` check) and `scene_id` in `video_maker.py`, validated `folder_type` and `custom_filename` in `discord_gif.py`, and sanitized `asset_name` / `asset.size` parsing in `updater.py`.
- **Frontend XSS Hardening (`web/video_module.js`, `web/gif_module.js`):**
  - Added `vmEscHtml()` and `textContent` rendering in `showToast()` and `loadExtensions()` (replacing inline `onclick` handlers with `data-*` attributes + `addEventListener`), and applied `escHtml()` + URL scheme checks to Tenor/local card rendering in `gif_module.js`.
- **Process Safety, Concurrency & Portability (`modules/music_maker/voice_swap.py`, `modules/music_maker/srt_translate.py`, `server.py`, `modules/music_maker/music_service.py`):**
  - Passed RVC worker arguments via JSON `sys.argv[1]` instead of F-string interpolation into `python -c`.
  - Made WSL Python path configurable via `TA_WSL_PYTHON` with automatic detection and fallback in `srt_translate.py`.
  - Hardened atomic JSON writes in `server.py` (`save_config`) and `music_service.py` (`save_json`) with thread locking and unique PID/thread/UUID temp filenames.

## [v2.66] – 2026-12-04
### Style Mixer — Active LLM Badge
- **Style Mixer Header (`web/index.html`, `web/style_library.js`):** Added a live `#styleMixerLlmBadge` pill in `#styleMixerBar` showing the currently selected Cockpit LLM (`🤖 LLM: <model>` / `Auto / Default`) so users can see before clicking **✨ AI Mix** which model will be used, updating automatically when `#selLLMModel` changes.

## [v2.65] – 2026-12-04
### Style Library — Multi-Select Style Mixer & AI Blend
- **Non-Breaking Multi-Select Style Mixer (`web/index.html`, `web/style.css`, `web/style_library.js`):**
  - Added a **➕ Mix / ✓ Mixed** toggle button on every style card in the **Style Library** modal (preserving the single-click **Use** workflow unchanged).
  - Up to 4 styles can be added to the collapsible **🎨 Style Mixer** bar (`#styleMixerBar`), each with an individual weight selector (`0.4×` – `1.4×`) and remove button.
  - Added **🔗 Combine** (deterministic weighted join + case-insensitive Negative Prompt deduplication) and **✨ AI Mix** (calls `/api/styles/mix` to blend selected styles into one contradiction-free hybrid style prompt).
- **Backend Style Mix Endpoint (`modules/style_library.py`):**
  - Added `POST /api/styles/mix` (`mix_styles()`, `_combine_styles_deterministic()`, `_merge_negative_prompts()`) using the configured Cockpit LLM with automatic weighted/deduplicated fallback when no LLM is reachable.

## [v2.64] – 2026-12-04
### SHA-256 Checksum Documentation & Auto-Updater Verification
- **PowerShell SHA-256 Verification Guide (`README.md`):** Added a collapsible **Check SHA-256 in PowerShell** `<details>` section under *Option A: Standalone Windows Release* showing `Get-FileHash -Algorithm SHA256 -LiteralPath ".\tA-Studio-Cockpit_vX.XX_win64.zip"` and how to compare it against the `.sha256` release asset.
- **Automatic `.sha256` Checksum Verification (`modules/updater.py`):** Updated `check_for_updates()` and `_run_install_worker()` to locate the matching `<asset>.sha256` asset on GitHub Releases, download and parse the expected SHA-256 digest (`_pick_checksum_asset()`, `_parse_sha256_text()`, `_verify_file_sha256()`), and verify the downloaded update archive before extraction (aborting on mismatch, while remaining backward-compatible if older releases have no `.sha256` asset).

## [v2.63] – 2026-12-03
### Remove Redundant "Off" Mode from Prompt & Style Randomizers
- **Always-Enabled Randomizer Controls (`web/index.html`, `web/prompt_library.js`, `web/style_library.js`):**
  - Removed the `Off` / `Aus` option from `#selRandomPromptMode` and `#selRandomStyleCategory` so **🎲 Prompts**, **🎨 Styles**, and the **Auto** checkboxes are always directly usable and the dropdowns strictly select the source/category.
  - Updated `taOnWorkflowLLMEnabled()` and `prompt_library.js` auto-roll handlers so enabling Workflow-LLM only unchecks **Auto** (`#chkAutoRandomPrompt`) instead of disabling the randomizer dropdown, while clicking **🎲 Prompts** or enabling **Auto** disables Workflow-LLM (`ensureWorkflowLLMOff()`).

## [v2.62] – 2026-12-03
### Improve AI Style Pick Context Sizing, Keyword Scoring & Fallback Reporting
- **Compact Candidate Catalog & Whole-Word Scoring (`modules/style_library.py`):**
  - Replaced the unranked 350-style LLM catalog dump with `_build_candidate_catalog()` (up to 90 pre-scored and category-diverse styles) so **✨ AI Pick** fits comfortably inside smaller local LLM context windows (e.g. 4096 tokens).
  - Replaced substring matching (`w in hay`) with `_score_styles_by_keywords()` using whole-word tokenization, DE/EN + generic prompt stopword filtering, weighted `title`/`category`/`tags` matches, and capped `additional` description hits, plus case-insensitive ID/title matching and markdown fence stripping for LLM JSON replies.
- **Accurate Fallback Status (`modules/style_library.py`, `web/style_library.js`):** Returned `fallback_reason` (`no_llm` vs. `bad_response`) and `tried_model` so the modal distinguishes unreachable LLMs from invalid/unparseable LLM responses instead of always claiming `no LLM active`.

## [v2.61] – 2026-12-03
### Add Cancel Button to AI Extract Panel
- **AI Extract Panel (`web/index.html`, `web/prompt_library.js`):** Added a localized **Cancel / Abbrechen** button (`#btnExtractCancel`) in `#promptExtractPanel` to close the extraction panel directly.

## [v2.60] – 2026-12-03
### Fix LM Studio Model ID Resolution in AI Extract / AI Pick
- **LM Studio Live Model Matching (`modules/prompt_library.py`):** Added `_resolve_lmstudio_model()` inside `call_configured_llm()` to query LM Studio's `/v1/models` endpoint and match ComfyUI/Cockpit model names (including `/` vs `_` differences) against live model IDs instead of failing with `Kein LLM erreichbar` when a model ID format differs or no model is preloaded.

## [v2.59] – 2026-12-03 *(Consolidated v2.52 – v2.59)*
### LLM Model Persistence & Image2Prompt Vision Validation
- **Prevent Silent Model Overwrites (`web/app.js`):** Stopped `checkLLMStatus()`, `setLLMMode()`, and `loadLLMModelsFromComfy()` from overwriting the user's saved/remembered `t2i` and `i2i` models with cloud models (e.g. `Gemini/...`) or `data.models[0]` whenever the local LLM server is temporarily offline or busy.
- **Prefer Local & Vision-Capable Defaults (`web/app.js`):** Added `isLocalLLMModel()` and `findBestDefaultLLMModel()` so auto-selected defaults prefer local (`LMStudio/` / `Ollama/`) models over cloud providers, and `Image2Prompt (I2I)` only defaults to vision-capable models.
- **Restore State Ordering & Vision Badge Warning (`web/app.js`):** Seeded `llmModelsByMode[targetLLMMode]` from `s.llm_model` before calling `setLLMMode()` during state restore, and updated `updateLLMModelBadge()` to show an amber `⚠️ Kein Vision-Modell` / `⚠️ Not a Vision Model` warning in `Image2Prompt (I2I)` mode if a non-vision model is selected (instead of falsely displaying `● Vision Model (Online)`).
- **Local LLM Status Check Timeout (`server.py`):** Increased `handle_check_llm()` HTTP timeout for LM Studio and Ollama from `1.0s` to `2.0s` to reduce false-offline detections while large models are loading.

### Modular Prompt Builder, AI Option Extraction & AI Style Pick
- **Modular Prompt Builder (`modules/prompt_library.py`, `web/prompt_library.js`, `web/index.html`, `web/style.css`):**
  - Added **🧩 Builder** (`#promptBuilderModal`) to the Prompt Hub toolbar with customizable categories, option chips, live prompt assembly, and a rule-based tag dependency engine (`provides`, `requires_all` / AND, `requires_any` / OR, `excludes` / NOT) backed by `data/prompt_builder.json` (`GET /api/prompts/builder`, `POST /api/prompts/builder/save`, `POST /api/prompts/builder/reset`).
  - Added **🔀 Merge JSON** (`POST /api/prompts/builder/merge`) with a **Cancel / Abbrechen** button (`#btnPbCancelMerge`), supporting native Cockpit Builder JSONs and external `builderCategories` libraries, plus JSON export.
- **AI Option Extraction (`modules/prompt_library.py`, `web/prompt_library.js`, `web/index.html`):**
  - Added **🪄 Extract** inside the Prompt Library modal (`POST /api/prompts/extract`) using the Cockpit's configured LLM (LM Studio / Ollama / Gemini / OpenRouter, text or vision image) via a shared `call_configured_llm()` helper to decompose prompts or reference images into reviewable Builder building blocks.
- **AI Style Pick (`modules/style_library.py`, `web/style_library.js`, `web/index.html`, `server.py`):**
  - Added **✨ AI Pick** (`#styleAiPickModal`, `POST /api/styles/recommend`) to the Styles toolbar to recommend 3 matching styles from the loaded style catalog for the current positive prompt (with automatic offline keyword fallback).
  - Zero changes to `workflows/TA-FLEXMOD-LLM_v2.93.json` or existing Prompt/Style workflows.
- **Prompt Selector, Localization & Close Confirmation (`web/style_library.js`, `web/prompt_library.js`, `web/index.html`, `web/app.js`):**
  - Fixed `#txtPrompt` DOM lookup in **✨ AI Pick**, Builder **➕ Anhängen**, and **🪄 Extract**, added full DE/EN localization for all new Builder/Extract/AI Pick panels, and added a **"Remember this choice (don't ask again)"** checkbox (`#chkRememberAppClose`) in the Close Cockpit modal persisting `confirm_close: false` via `/api/config`.

## [v2.50] – 2026-12-02
### Style Library: Edit Custom Styles
- **Inline Edit Button & Modal (`web/style_library.js`, `web/index.html`, `modules/style_library.py`):**
  - Added a **`✏️` Edit** button next to `🗑️` Delete for custom (`user`) styles in the **Style Library** modal (`#styleDbModal`).
  - Extended `#styleSaveModal` with an edit mode allowing users to edit **Title**, **Style Text (Additional Prompt)**, **Negative Prompt**, **Category**, and **Tags**, and save changes in-place via `POST /api/styles/save` while preserving `created_at` ordering and refreshing the library list immediately.

## [v2.49] – 2026-12-02 *(Consolidated v2.39 – v2.49)*
### Image Studio: Civitai-Ready PNG Export & Drag-and-Drop Fix
- **Civitai-Ready PNG Export & Metadata Builder (`server.py`, `web/index.html`, `web/app.js`):**
  - Added a **🏷️ Civitai Export** button next to **Download** and an editable preview modal (`#civitaiExportModal`) powered by `GET /api/civitai_preview`, `GET /api/civitai_hash_status`, and `POST /api/civitai_export`.
  - Automatically builds an A1111-compatible `parameters` PNG chunk from `extract_image_metadata()` (resolving `TASamplerPreset` & `TAModelPreset` names/files, stripping `[D]`/`[U]`/`[C]` tags, supporting `Lora Loader (LoraManager)`, mapping ComfyUI samplers to A1111 names, and cleaning prompt commas).
  - Computes and caches AutoV2 SHA256 hashes (`data/civitai_hash_cache.json`) non-blockingly in the background with in-flight deduplication, native `wsl sha256sum` for `\\wsl.localhost\` paths, and automatic `comfy_root` / `extra_model_paths.yaml` detection for both native Windows and WSL setups.
  - Defaults **Keep ComfyUI workflow** to OFF, uses a native Save As dialog (`save_mode: "dialog"`) followed by a centered, theme-matched confirmation modal (`#civitaiSavedModal`) with **Show in Folder**, **Open File** (`POST /api/civitai_open_file`), and **Open Civitai Upload**, plus an **Auto-embed Civitai metadata into PNG** toggle (`civitai_auto_embed`) in the **💾 Export** tab and updated DE/EN `(?)` help.
- **Scoped Image Drop Overlay (`web/app.js`):** Restricted `#dropOverlay` drag & drop handlers to `#moduleImageView` and cleared overlay state on `drop` and `studio-module-changed` so dragging files in other modules never leaves the overlay stuck.

### VideoMaker: Opt-In Enhancements, Help Popover & Fixes
- **Opt-In Pika H3 Flex, `sol-attn` Patches & Retake Stitch (`modules/video_models.py`, `modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`):** Added optional **Pika H3 Flex (6-Step)** LoRA support with 8-step fallback, opt-in `ComfyUI-sol-attn` H3 memory patches (`MiniMaxH3ChunkFeedForward`, `MiniMaxH3FusedModulation`), and **✂️ Retake Range (MiniMax H3 Stitch)** (`POST /api/video/retake`).
- **Resolution & Format `?` Help & `To VideoMaker` Fix (`modules/video_maker.py`, `web/index.html`, `web/video_module.js`):** Added a DE/EN `?` help popover to the Resolution & Format card, fixed `/api/video/adopt_studio_image` to resolve Image Studio's `output_dir` (with client upload fallback), populated Quick Clip / Long Clip / Morph / Lipsync on **To VideoMaker**, and exposed `setMorphDuration`, `setMorphEndHold`, and `resetMorphFrame` on `window`.

## [v2.38] – 2026-12-01
### Remove In-App Changelog from MusicMaker
- **MusicMaker Settings Cleanup (`web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`, `modules/music_maker/music_service.py`):** Removed the collapsible Changelog / Version History section, its Markdown renderer, the DE/EN i18n keys, and the `/api/changelog` endpoint from the MusicMaker module, as release notes and the full changelog are maintained on GitHub.

## [v2.37] – 2026-12-01
### Fix MusicMaker Changelog Root Lookup
- **Root Path Lookup (`modules/music_maker/music_service.py`):** Added the project root directory (`os.path.dirname(os.path.dirname(APP_DIR))`) to `_get_changelog()` so `CHANGELOG.md` is found when running inside `tA-Studio-Cockpit` (superseded in v2.38 by removing the in-app changelog).

## [v2.36] – 2026-12-01
### Fix MusicMaker `?` Tooltips Behind `<dialog>` Modals & Clarify RVC/Applio Setup
- **Top-Layer Tooltips & Consistent Hover/Click (`web/music/app.js`, `web/music/style.css`):** Switched `#globalTooltip` to `popover="manual"` (`showPopover()`/`hidePopover()`, with an open-`<dialog>` parent fallback) so `?` tooltips always render in the browser Top Layer above open `<dialog>` modals (such as Settings) instead of behind them. Separated hover (`pointerover`/`pointerout`) from click-to-pin (`is-open` / Escape / outside-click) and aligned `.tip-icon` / `.tooltip-popup` styling with the Image module's `.help-circle-btn` / `.help-popover`.
- **RVC / Applio Path Hint (`web/music/i18n.js`):** Updated `tip_voice_swap` (DE/EN) to state that RVC voice conversion requires a local Applio installation in `%LOCALAPPDATA%\Applio` (or configured via `APPLIO_PATH`).

## [v2.35] – 2026-12-01
### Fix `"DISABLED"` Prompt Collision on `Load Parameters`
- **Status Node Filtering (`server.py`):** Fixed `handle_extract_image_params` so it specifically targets `ShowText|pysssss` node `1108` (`"Generated Prompt"`) and ignores `TA Smart LLM Status` nodes (`2115`, `2116` / `"DISABLED"`), follows `KSampler.inputs.positive`, and skips negative `CLIPTextEncode` nodes.

## [v2.34] – 2026-12-01
### Load Generated Image2Prompt / LLM Prompts into Prompt Hub on `Load Parameters`
- **Generated Prompt Priority (`server.py`):** Updated `handle_extract_image_params` so that when `TAPromptController` is not set to `Manual Only` (e.g. `Generated Only`) or `TASmartLLM` is active (`llm_enable`), **Load Parameters** prioritizes the actually generated prompt from `ShowText|pysssss`, sidecar `.txt`, or `CLIPTextEncode` instead of the stale `TAPromptHub.positive_prompt`.

## [v2.33] – 2026-11-30
### Fix `⭐` / `Use` / `🗑️` Action Buttons in Prompt & Style Library Modals
- **Scoped Toolbar Button Width (`web/style.css`):** Scoped `width: 100%` to `.prompt-hub-toolbar .prompt-tb-btn` so `.prompt-db-item-actions` buttons (`⭐`, `Use` / `Übernehmen`, `🗑️`) inside the Prompt Library and Style Library modals keep their compact auto width side-by-side instead of stretching to 100%.

## [v2.32] – 2026-11-30
### Disable Sidecar `.txt` Prompt File by Default
- **Default Off for `save_txt_main` (`web/index.html`, `web/app.js`, `server.py`, `comfy_client.py`):** Changed the **Save prompt as .txt file** (`#chkSaveTxtMain`) option to be unchecked / `False` by default for new setups and API requests (existing saved user preferences remain preserved).

## [v2.31] – 2026-11-30
### Consistent Explorer Ordering for Sidecar `.txt` Prompt Files
- **Sidecar `.txt` Timestamp Ordering (`server.py`):** Added `_sync_sidecar_txt_mtime()` when finalizing generated output images (including direct ComfyUI saves, cross-folder moves, extra-save outputs, SeedVR2 upscales, and in-place text overlays) to set each sidecar `.txt` file's `mtime` to `img_mtime + 0.1s` so Windows Explorer sorted by *Date modified (ascending)* consistently displays the image first followed by its `.txt` file.

## [v2.29] – 2026-11-30
### LoRA Stack Default, Additional Prompt Reset & Legacy `Load Parameters` Fixes
- **LoRA Stack & SeedVarianceEnhancer Defaults (`web/index.html`, `web/app.js`):** Set **Match Model** (`activeLoraFilter = "match"`) as the default active filter in `LORA STACK`, and automatically enable `Auto-preset per model (recommended)` when turning on `SeedVarianceEnhancer` (manual override remains possible afterward).
- **Additional Prompt Default & 1-Click Reset (`web/index.html`, `web/style_library.js`):** Added a compact **`↺ Default` / `↺ Standard`** button next to *Quality & Style* to restore `"This image is a masterpiece. The subject is sharply depicted with outstanding detail."` in 1 click after using the Styles tool (with `Shift+Click` to save a custom default).
- **Legacy Workflow Prompt Extraction & Naming Protection (`web/app.js`):** Extended `parsePngMetadataClientSide()` to follow intermediate conditioning/text nodes (`FluxGuidance`, `StringConcatenate.string_a`, `TAPromptController.manual_prompt`/`generated_prompt`), extract `KSampler.inputs.negative`, exclude `\bneg\b` nodes (e.g. `CLIP TE neg`) from the positive fallback, fall back to `/api/extract_image_params` if needed, and preserve the user's current `FILENAMES & FOLDERS` settings (`{ skipFilenames: true }`) during **Load Parameters**.
- **Asset Cleanup (`assets/`):** Removed unused `assets/Modul-Image-1.jpg`.

## [v2.22] – 2026-11-30
### Style Randomizer & Fooocus Style Library (274+ Styles, GPL-3.0) + UI Polish
- **Fooocus Style Library & Backend (`data/styles_builtin.json`, `modules/style_library.py`, `server.py`, `StudioCockpit.spec`, `THIRD_PARTY_NOTICES.md`):** Bundled 274 style definitions derived from `lllyasviel/Fooocus` (`sdxl_styles/*.json`, GNU GPL-3.0) across 6 categories (`Fooocus Core`, `SAI (Stability AI)`, `MRE Cinematic`, `Diva Aesthetics`, `Marc K3nt3l`, `Art & Photography`) with full GPL-3.0 attribution, `/api/styles/*` endpoints, persistent `data/user_styles.json` & `data/style_packs/*.json`, and Fooocus JSON / A1111 `styles.csv` / TXT import & JSON export.
- **Aligned Single-Line `🎲 Prompts` & `🎨 Styles` Toolbars (`web/index.html`, `web/style.css`, `web/prompt_library.js`, `web/style_library.js`, `web/app.js`):** Stacked both DE/EN-localized toolbars cleanly below `#txtNegPrompt` using a shared 5-column CSS Grid (`88px minmax(0, 1fr) auto 92px 76px`) with unified **`🎲 Prompts`** + **`📚 Library`** and **`🎨 Styles`** + **`🎨 Library`** + **`💾 Save`** controls, optional `Auto`-roll on `GENERATE IMAGE`, and optional Negative Prompt apply for styles.
- **Help & README Updates (`web/app.js`, `README.md`):** Updated the Prompt Hub `?` help (DE & EN) to clearly explain both **Random Prompt** and **Random Style**, and refreshed `README.md` (including `assets/Modul-Image-2.jpg`).

## [v2.18] – 2026-11-29
### Formatted Release Notes in Update Modal
- **Markdown-to-HTML Release Notes (`web/index.html`, `web/style.css`, `web/app.js`):** Replaced the plain `<pre>` release notes box with a styled `<div>` and XSS-safe Markdown formatter (`formatReleaseNotesHtml()`) rendering headings, bullet lists, bold/italic text, inline code pills, and blockquotes cleanly.

## [v2.17] – 2026-11-29
### Image Module: Random Prompt Generator & Prompt Library Database
- **Prompt-Hub Toolbar & Modals (`web/index.html`, `web/style.css`, `web/prompt_library.js`):** Added a DE/EN-localized toolbar directly below the Negative Prompt (`🎲 Random` with `Off / Database / Wildcards / AI (LLM)` modes, optional `Auto`-roll on `GENERATE IMAGE`, `📚 Library`, and `💾 Save`), searchable/filterable database browser modal (8 categories + *All*, *Favorites*, *Custom*, JSON/CSV/TXT import, JSON export), and an option to preserve existing Additional/Negative prompts when an entry leaves them empty.
- **435+ Curated Prompts & Wildcards (`data/prompts_builtin.json`, `data/prompt_packs/community_apache2.json`, `data/prompt_wildcards.json`, `modules/prompt_library.py`, `StudioCockpit.spec`):** Bundled 35 curated starter prompts plus 400 detailed Apache-2.0 community prompts (auto-categorized, cleaned, and content-filtered) alongside structured offline wildcard lists, persistent user prompts & favorites (`data/user_prompts.json`), and custom JSON pack loading (`data/prompt_packs/*.json`).
- **Smart `AI (LLM)` Integration & Workflow Safeguards (`modules/prompt_library.py`, `web/app.js`):** Automatically uses the exact model selected in `LLM (LOCAL / CLOUD)` (stripping UI tags like ` [Vision]` and normalizing LM Studio `/v1` URLs), unloads ComfyUI VRAM via `/free` before large local LLM calls (with `/no_think`, `<think>` stripping, `180s` timeout, and post-call LLM unload), greys out `AI (LLM)` when no backend is reachable, locks `GENERATE IMAGE` immediately during pre-flight steps, and mutually switches workflow `T2I`/`I2I` to `LLM Off` whenever Randomizer/Library prompts are used (and vice versa).
- **Updated Prompt Hub `?` Help (`web/app.js`):** Documented all new Random, Auto, Library, Save, and safeguard behaviors in both German and English.

## [v2.03] – 2026-11-29
### Auto-Updater Progress & Disconnect Handling Fix
> **Note for existing users (v1.94 – v2.01):** If the 1-click auto-updater hangs at `Installing… 0%`, click **Open on GitHub**, download `tA-Studio-Cockpit_v2.03_win64.zip`, and replace `StudioCockpit.exe` once manually (your `data/` folder and settings remain untouched). From `v2.03` onwards, this fix is active.
- **Synchronous Initial Download State (`modules/updater.py`):** Updated `start_install()` to set `_INSTALL_STATE` to `downloading` (`1%`, `"Starting download…"`) under `_INSTALL_LOCK` before spawning `_run_install_worker()`, eliminating the race condition where the first `/api/update/status` poll could see `idle` (`0%`) and display `"Installing… 0%"`.
- **Resilient Status Polling (`web/app.js`):** Updated `pollInstallStatus()` to track consecutive poll errors (`consecutivePollErrors`) and `lastPollStatus` instead of silently swallowing fetch errors: if the server disconnects during `applying`/`restarting` it displays the restarting state (`100%`), and if the connection drops earlier it stops polling, re-enables the modal buttons, and displays a localized connection-lost error (`update_connection_lost`).

## [v2.01] – 2026-11-29
### MusicMaker: MiniMax Music 3 Engine & `⚙️ Models & Status` Tab (Plenio 2.0)
- **MiniMax Music 3 Support (`modules/music_maker/comfy_client.py`, `modules/music_maker/music_service.py`):** Added `plenio_v2_approve_job()` and integrated Plenio 2.0's `minimax-song` template into `start_render()` (`review: []`, forwarding edited Song Sheet lyrics via `lyrics_from` + `lyrics` and keeping `YuE2-Song.json` as the default fallback), reusing existing RVC voice-swap, `.srt` alignment/translation, and history post-processing.
- **Song Engine Selector & Readiness Guard (`web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`):** Added the **Song Engine (`YuE2` | `MiniMax Music 3`)** toggle inside the Plenio 2.0 Studio Tools card (`#plenio2Card`) with persisted selection, DE/EN labels, direct ComfyUI model-folder verification (`_check_minimax_models()` against `/models/diffusion_models`, `/models/text_encoders`, `/models/vae`), and automatic disabling + missing-models tooltip + `YuE2` fallback until all 3 required `minimax_music3_*` weights are installed.
- **Dedicated `⚙️ Models & Status` Tab & 1-Click Downloader (`web/music/index.html`, `web/music/app.js`, `modules/music_maker/music_service.py`):** Moved the Plenio Model Check from Settings into a dedicated `⚙️ Models & Status` tab consistent with VideoMaker (with localized DE/EN `?` info tooltips via `modelTips`), added `POST /api/music/plenio/download` and `GET /api/music/plenio/download_status` with catalog-validated Hugging Face URLs, WSL/Windows ComfyUI destination resolution (`_resolve_comfy_model_dir()`), live progress bar, and automatic MiniMax Music 3 unlock on completion.
- **Clean Song-Title Output Filenames (`modules/music_maker/music_service.py`):** Updated `_download_plenio_v2_media()` to name rendered files using the Song Sheet title (`YYYY-MM-DD <title><stem-suffix><ext>`) without the `v2_<timestamp>_` prefix.

## [v1.94] – 2026-11-28
### Opt-In Plato's Keys Support (`TA-FLEXMOD-LLM v2.93`)
- **Workflow & `.exe` Bundle (`workflows/TA-FLEXMOD-LLM_v2.93.json`, `StudioCockpit.spec`):** Added opt-in `PlatosKeyPatchCLIP` (`ComfyUI-H3-Text-Encoders`) and `plato_keys.Load` / `plato_keys.PatchCLIP` (`ComfyUI-PlatoKeys`) nodes behind `TAModelPreset` (`2079`), bypassed (`MODE_BYPASS`) by default so existing setups experience zero breaking changes.
- **Discovery, Routing & Validation (`comfy_client.py`, `server.py`):** Added `plato_key` routing in `build_flexmod_api_prompt()`, `GET /api/plato_keys` (supporting both ComfyUI V1 and V3 `COMBO` `/object_info` schemas), pre-flight node & encoder compatibility checks (`clip_name_1` vs. donor encoder), runtime `PlatoKey` dimension-error translation, and Krea2 preset naming freedom when using donor encoders.
- **1-Click Node Installer & Key Downloader (`server.py`):** Added `OPTIONAL_NODE_PACKS` (`ComfyUI-H3-Text-Encoders`, `ComfyUI-PlatoKeys`) and a Hugging Face `.safetensors` key downloader (`POST /api/plato_keys/download`, `GET /api/plato_keys/download_status`) supporting both native Windows and WSL paths, `extra_models_dir`, and `extra_model_paths.yaml` (`clip_projections` / `plato_keys`).
- **UI & Localized Help (`web/index.html`, `web/app.js`):** Added the collapsible **🔑 Plato's Key (Opt-in)** selector (`#platoKeyGroup`, `#selPlatoKey`), contextual **Nodes installieren** / **Keys laden** actions, a **Plato's Keys** management section in Settings, amber ComfyUI restart banners after installs/downloads, and DE/EN `?` help documentation (`help_model_html`).

### Native Themed Preset Editors
- **Native Model & Sampler Preset Editors (`web/index.html`, `web/style.css`, `web/app.js`):** Replaced the ComfyUI `iframe` preset editors with native theme-aware modals (`#nativeModelPresetEditor`, `#nativeSamplerPresetEditor`) communicating directly with `/ta_model_presets/*` and `/ta_sampler_presets/*`, supporting drag-and-drop reordering, centered themed confirmation dialogs (`#cockpitConfirmModal`), explicit `ta_model_presets.json` / `ta_sampler_presets.json` save/restart hints, proper card scrolling (`.pe-scroll-list`), and an in-editor **Restart ComfyUI** button in the Model Preset Editor.
- **Permanent Default-Preset Deletion (`server.py`):** Tracked deleted default presets (`deleted_default_model_presets`, `deleted_default_sampler_presets` in `config.json`) so `_seed_or_repair_presets()` does not re-add intentionally deleted presets (like `KROMOSS`) on restart.

### ComfyUI Restart & UI Polish
- **ComfyUI Restart Button & Reboot Endpoints (`server.py`, `web/index.html`, `web/app.js`):** Added `#btnRestartComfy` (`POST /api/restart_comfy`) next to **ComfyUI running** as well as `POST /api/comfy/restart` + `GET /api/comfy/restart_status`, preferring ComfyUI-Manager's in-place `/api/manager/reboot` endpoint first and falling back to graceful `SIGTERM`/`taskkill` + relaunch on both Windows native and WSL.
- **Model Quick-Pill Highlight Fix (`web/app.js`):** Updated `updateModelSelection()` so fuzzy family matching only runs when no quick-pill matches the selected preset exactly.
- **Unified Collapsible Arrows (`web/style.css`):** Removed the `-90deg` rotation on collapsed `.card.collapsible` and `.field-collapsible` headers so all collapsible sections consistently display the downward `▾` arrow.

## [v1.74] – 2026-11-27
### Close Confirmation Modal UI Freeze Fix
- **Non-Blocking `on_closing()` Dispatch:** Dispatched `window.evaluate_js("window.__requestCloseConfirm ...")` via `threading.Timer(0.01, ...)` in `server.py` so `on_closing()` returns `False` immediately without deadlocking the WinForms/WebView2 UI thread, keeping the themed close confirmation modal responsive.

## [v1.73] – 2026-11-27
### Delimiter Label Collapse Arrow
- **Inline Collapse Arrow on Delimiter Label:** Moved the collapse/expand arrow (`▾`) from the Prompt Controller card header directly onto the **Delimiter** label (`.field-collapsible` in `web/index.html`, `web/style.css`, `web/app.js`), collapsed by default so clicking the label toggles `#inpDelimiter`.

## [v1.72] – 2026-11-27
### Themed App Close Confirmation Modal
- **Themed In-App Close Dialog:** Replaced the native Windows `MessageBoxW` close confirmation with a themed HTML modal (`#confirmAppCloseModal` in `web/index.html`, `web/app.js`) that matches the active Cockpit theme and UI language (`DE`/`EN`), triggered by `on_closing()` in `server.py` and confirmed via `POST /api/app/confirm_close`.

## [v1.71] – 2026-11-27
### Collapsible Prompt Controller Delimiter
- **Collapsible Delimiter Field:** Added `.card.collapsible-partial` with the standard header chevron (`▾`) to `#cardPromptController` (`web/index.html`, `web/style.css`, `web/app.js`) so the **Delimiter** field is collapsed by default while keeping **Controller Mode** visible, and can be expanded/collapsed by clicking the card header.

## [v1.70] – 2026-11-27
### Gallery Lightbox HUD Alignment
- **Stacked Right HUD Controls:** Arranged the **Filmstrip** and **Full View** buttons vertically (`.gal-lb-hud-right { flex-direction: column; align-items: stretch; }`) and aligned `.gal-lb-stage-hud` to `flex-start` (`web/style.css`).
- **Consistent Top-Right Exit Button:** Added `margin-left: auto` to `.gal-lb-hud-right` so **`✕ Vollbild schließen` / `✕ Exit Full View`** remains anchored at the top-right in Pure View when the left zoom bar is hidden.

## [v1.69] – 2026-11-27
### Gallery Pure View Buttons & Window Close Confirmation
- **Labeled Gallery Lightbox Controls:** Added localized DE/EN labels to the **Filmstrip** (`🎞️ Filmstrip`) and **Full View / Pure View** (`👁️ Vollbild` / `👁️ Full View`) HUD buttons (`web/index.html`, `web/gallery_module.js`, `web/style.css`).
- **Clear Exit Full View Button:** In active Pure View, the toggle button now clearly displays `✕ Vollbild schließen` / `✕ Exit Full View` at high visibility (`opacity: 0.92` instead of `0.35`) so users don't accidentally click the window close button. (`Esc` continues to exit Pure View first before closing the Lightbox.)
- **Configurable Close Confirmation (`confirm_close`):** Added a localized confirmation dialog when closing the Cockpit window in `server.py` (`on_closing`, bypassed automatically during auto-updater restarts) and a **Show confirmation dialog when closing Cockpit** checkbox in Settings (`web/index.html`, `web/app.js`, enabled by default).

## [v1.68] – 2026-11-27
### Gallery Lightbox Previous Button Fix
- **Fixed Left Navigation Button Hit Area (`.gal-lb-nav`):** Added `z-index: 6` to `.gal-lb-nav` in `web/style.css` so `.gal-lb-prev` (`‹`) renders and receives pointer events above `.gal-lb-canvas` (`will-change: transform`) across its entire button area instead of only at the far left edge.

## [v1.67] – 2026-11-27
### Clean Auto-Updater Disconnect Handling
- **Suppress `Failed to fetch` During Update Restart:** Updated the `Install now` click handler in `web/app.js` so connection-reset / disconnect errors (`Failed to fetch`, `NetworkError`, `Load failed`) during `/api/update/install` keep `window.__studioUpdating = true`, show a calm restarting status, and never flash a red `Failed to fetch` toast.
- **VideoMaker Toast Guard:** Updated `showToast()` in `web/video_module.js` to also respect `window.__studioUpdating` and suppress error toasts while an update restart is in progress.

## [v1.66] – 2026-11-27
### Pre-Flight VAE Check & Error Handling
- **Pre-Flight VAE Check & Clear Error Message:** Added a pre-generation check in `server.py` (`/api/generate`) verifying that the active `TAModelPreset` has a configured `vae_name` and that the VAE file exists in ComfyUI's `/models/vae`, plus a clear translation for `'NoneType' object has no attribute 'decode'` in `watch_job` so missing/invalid VAEs no longer surface as a cryptic Python error.

## [v1.65] – 2026-11-27
### Extra Models & LoRAs Folder Setting
- **Optional Extra Models & LoRAs Folder (`extra_models_dir`):** Added an optional **Extra Models & LoRAs Folder** input with **Browse / Durchsuchen** in the ComfyUI Settings section (`web/index.html`, `web/app.js`, `server.py`).
- **Safe Non-Destructive ComfyUI Config:** When configured, `handle_launch_comfy` in `server.py` generates a separate `data/studio_extra_model_paths.yaml` (translating Windows/WSL UNC paths to `/mnt/<drive>/...` or `/...` for WSL launches) and passes it via `--extra-model-paths-config` without touching or overwriting any existing user `extra_model_paths.yaml`.

## [v1.64] – 2026-11-27
### VideoMaker Models Folder Browser Fix
- **Fixed `/api/video/browse_folder`:** Implemented the missing `POST /api/video/browse_folder` endpoint in `modules/video_maker.py` (`_pick_folder_dialog`) so clicking **Browse / Durchsuchen** in VideoMaker's Models modal opens the native folder picker (supporting `pywebview`, Windows PowerShell `FolderBrowserDialog` in `--browser` mode, and `tkinter` fallback) and returns `path` + `free_space_gb` for custom model/LoRA drives and folders.

## [v1.62] – 2026-11-27
### Inline Card Help (`Prompt Controller` & `LLM`)
- **Inline Card Help (`Prompt Controller` & `LLM`):** Added `?` help toggle buttons and localized DE/EN `.card-help-box` explanations (`helpPromptController`, `helpLLM`) to `#cardPromptController` and `#cardLLM` in `web/index.html` and `web/app.js`.

## [v1.61] – 2026-11-27
### LLM Provider Status & Selection Fixes
- **Per-Provider LLM Status Check:** Updated `checkLLMStatus()` and `updateLLMModelBadge()` in `web/app.js` so the status badge validates the *currently selected model's provider* (`LM Studio`, `Ollama`, or specific cloud provider like `Gemini`) instead of showing `Online` whenever any unrelated provider is reachable.
- **Automatic Fallback & Offline Tagging:** Added automatic fallback to an available model (`findBestAvailableLLMModel`) when switching to `T2I`/`I2I` or on initial/inactive checks, and marked unreachable provider models with an `offline` badge in the model dropdown (`web/app.js`, `web/style.css`).
- **Pre-Generation Offline Guard:** `startGeneration()` now re-checks `/api/check_llm` when LLM mode is active and blocks submission with a clear error toast if the selected model's provider is offline.

## [v1.60] – 2026-11-26
### Windows Auto-Updater Fixes
- **Clean Process Exit on Update:** Fixed `_request_app_exit()` in `server.py` so the HTTP server and Python process always shut down (`httpd.shutdown()` + `os._exit(0)`) after destroying the WebView window.
- **Silent PowerShell Updater:** Replaced `cmd /c apply_update.bat` (`tasklist | find`) in `modules/updater.py` with a hidden PowerShell script (`apply_update.ps1` using `Wait-Process`, `Stop-Process`, `Copy-Item`, and `Start-Process`) launched with `DEVNULL` stdio and `SW_HIDE` so Windows 11 Terminal never pops up or hangs.
- **Clean PyInstaller Relaunch:** Stripped inherited `_MEIPASS*` and `_PYI_*` environment variables both in `subprocess.Popen` and inside `apply_update.ps1` so the updated `StudioCockpit.exe` unpacks its own temporary `_MEI` directory instead of failing with `Failed to load Python DLL`.
- **Suppress Restart Fetch Toasts:** Set `window.__studioUpdating = true` in `web/app.js` as soon as the user clicks **Install now** so transient `"Failed to fetch"` error toasts are suppressed during server shutdown.

## [v1.57] – 2026-11-26
### Antigravity Skill Packaging (`studio-cockpit`)
- **Updated Bundled `studio-cockpit` Skill:** Included the `video adopt-audio` command, `/api/video/upload_image` fallback in `video adopt`, and corrected `first_frame` / `audio_file` `/api/video/uploads/...` URL documentation in the release build (`dist\tA-Studio-Cockpit\antigravity\skills\studio-cockpit` and release `.zip`).

## [v1.56] – 2026-11-26
### Unified Antigravity Integration (`studio-cockpit` Skill)
- **All-in-One Studio Skill & CLI:** Added `.agents/skills/studio-cockpit/SKILL.md` and `.agents/skills/studio-cockpit/scripts/cockpit_client.py` to control **Image Studio**, **VideoMaker**, **MusicMaker**, and **DiscordGIF** directly via `/api/*` (including cross-module workflows such as Image → VideoMaker Quick Clip / AI GIF + MusicMaker soundtrack).
- **Release Packaging:** Updated `build_dist.bat` and `README.md` to bundle both `studio-cockpit` and `music-maker` skills into `antigravity\skills\` in the distribution folder and release `.zip`.

## [v1.55] – 2026-11-26
### Release Packaging & Documentation
- **Bundled Antigravity MusicMaker Skill:** Updated `build_dist.bat` to include `.agents/skills/music-maker/` under `antigravity\skills\music-maker` in both `dist\tA-Studio-Cockpit\` and the release `.zip`, and documented the one-step global install (`%USERPROFILE%\.gemini\config\skills\music-maker`) for `.exe` users in `README.md`.

## [v1.54] – 2026-11-26
### MusicMaker & Antigravity Integration
- **History Tab Auto-Refresh:** Switching to the **History** tab in `web/music/app.js` (`showTab`) now calls `loadHistory()` so songs rendered externally via `/api/music/render` appear immediately without a page reload.
- **MusicMaker Antigravity Skill:** Added `.agents/skills/music-maker/SKILL.md` and `.agents/skills/music-maker/scripts/music_client.py` to send song briefs, drafts, lyrics, and render jobs directly to Studio Cockpit's `/api/music/*` API.

## [v1.53] – 2026-11-26
### Image Studio UI
- **Upscale & FX Help Text:** Updated `help_tuning_html` (DE & EN) in `web/app.js` to reference **Upscale & FX** instead of **Upscale** and to mention SeedVR2 upscaling, sharpening, and film grain.

## [v1.52] – 2026-11-26
### VideoMaker UI
- **Consistent Tab Icons & Order:** Added matching icons to all VideoMaker tabs (`🎬`, `⚡`, `🎵`, `🗣️`, `🌀`, `🎞️`, `⚙️`) in `web/video_module.js` and moved **Morph & Transform** after **Lipsync Studio** in both `#vm_tabs` and `#vm_modeSeg` (`web/index.html`).

## [v1.51] – 2026-11-26
### UI & Gallery Fixes
- **Long Clip Start Frame Label Layout:** Allowed `.studio-layout-video .frame-box-label` in `web/style.css` to wrap cleanly so the Start Frame label sits on its own line above the `Image→Prompt` / `H3 Image` buttons instead of squeezing into 4 narrow lines.
- **Gallery → DiscordGIF AI GIF Tab:** Added `window.sendImageToDiscordGif` in `web/gif_module.js` and wired `btnGalLbGif` in `web/gallery_module.js` to initialize DiscordGIF, switch directly to the **AI GIF** tab, and load the image into the AI-GIF dropzone.

## [v1.50] – 2026-11-26
### VideoMaker
- **Quick Clip & Long Clip First Frame Sync:** Sending an image to VideoMaker (`sendImageToVideoMaker` in `web/video_module.js`) now populates both **Quick Clip** (`vm_quickFirstFrameDrop`) and **Long Clip** (`vm_longFirstFrameDrop`) first-frame slots simultaneously while opening the Quick Clip tab.

## [v1.49] – 2026-11-26
### VideoMaker / Gallery Fix
- **Auto-Switch to Quick Clip & Gallery Media Resolution:** Fixed `sendImageToVideoMaker` in `web/video_module.js` calling a non-existent `switchTab()` instead of clicking `#vm_tabs button[data-tab="quick"]`, switched Gallery's VideoMaker button (`web/gallery_module.js`) to pass `item.url || item.path`, and updated `/api/video/adopt_studio_image` in `modules/video_maker.py` to resolve `/api/gallery/media?root=...&path=...` and relative paths via `gallery_indexer`.

<details>
<summary>Older releases (v1.10 – v1.48)</summary>

## [v1.48] – 2026-11-26
### VideoMaker / Gallery Fix
- **Send Image to VideoMaker Preview:** Fixed `sendImageToVideoMaker` in `web/video_module.js` targeting non-existent `quickFirstPreview`/`lipsyncPortraitPreview` IDs instead of `vm_quickFirstFrameDrop`/`vm_lipsyncPortraitDrop`, so images sent from Gallery, Image Studio, or DiscordGIF now render immediately in the Quick Clip first-frame (and Lipsync portrait) dropzone.

## [v1.47] – 2026-11-26
### Branding & UI
- **Original Glassmorphic `tA` Logo:** Switched `app.ico`, `web/favicon.ico`, `web/logo.png`, and `assets/branding/logo_tA.png` to the original connected 3D glassmorphic `tA` squircle design.

## [v1.46] – 2026-11-25
### Branding & UI
- **New `tA` App Icon & Header Logo:** Replaced the placeholder palette emoji and legacy icon with a sharp, 3D glassmorphic `tA` squircle logo across `app.ico`, `web/favicon.ico`, `web/logo.png`, and the top navigation bar (`web/index.html`, `web/style.css`), and bundled `web/logo.png` in `StudioCockpit.spec` for the standalone `.exe`.

## [v1.44] – 2026-11-25
### VideoMaker (Optional RefPacks)
- **Optional BExplains RefPacks & MiniMax H3 RefPacks Support:** Added opt-in support for `ComfyUI-RefPacks` and `ComfyUI-MiniMax-H3-RefPacks` (`required: False` in Extensions, reusing existing MiniMax H3 models without extra AI weight downloads). Includes `/api/video/refpacks/list` & `/api/video/refpacks/create` endpoints, role-aware `<Character>`/`<Outfit>`/`<Location>`/`<Style>`/`<Item>`/`<Motion>` tag protection, optional RefPack workflow wiring in Quick Clip, Long Clip, Scene, and H3 Image workflows, and a collapsible RefPacks panel in Quick Clip & Long Clip (`modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`).

## [v1.43] – 2026-11-25
### Settings & Storage
- **Module Output Folders:** Added optional custom output folder settings for **VideoMaker** (`video_output_dir`) and **MusicMaker** (`music_output_dir`) in **Settings & Connections** (ordered **VideoMaker → MusicMaker → DiscordGIF**), falling back to the default ComfyUI / App output directories when left empty (`server.py`, `modules/music_maker/music_service.py`, `web/index.html`, `web/app.js`).

## [v1.42] – 2026-11-25
### UI / UX
- **Tab Naming:** Renamed the Image Studio **Upscale** tab to **Upscale & FX** (`web/index.html`, `web/app.js`) to better surface Laplacian Sharpness and Film Grain controls.

## [v1.41] – 2026-11-25
### Localization
- **Default Language (`en`):** Changed the default UI language from German (`de`) to English (`en`) in `server.py`, `web/app.js`, `web/gallery_module.js`, `web/gif_module.js`, and `web/video_module.js` (German can still be selected in Settings).

## [v1.40] – 2026-11-25
### UI Fix
- **Filmstrip Preview State:** Ensured `#emptyState` is hidden and `#mainPreview` is shown when loading an image from the session filmstrip/gallery (`web/app.js`).

## [v1.39] – 2026-11-25
### Release Defaults
- **Neutral Signature Defaults:** Unchecked `#chkOverlaySig` by default, cleared the prefilled `thomo.ART` signature text in `#txtOverlaySig`, and replaced the `"thomo.ART"` fallback label in `web/app.js` with localized `"Signatur"` (`web/index.html`, `web/app.js`).

## [v1.38] – 2026-11-25
### UI Fix
- **Initial Preview State:** Fixed a broken `Vorschau` image icon in the standalone `.exe` by displaying `#emptyState` on startup and hiding `#mainPreview` until an image is loaded or generated (`web/index.html`).

## [v1.37] – 2026-11-25
### License & Documentation
- **GNU GPL v3.0:** Switched project license from Apache 2.0 to **GNU General Public License v3.0** (`LICENSE`, `NOTICE`, `README.md`) while preserving `thomo.ART` / `StudioCockpit` trademark and brand asset notices.
- **Credits & Acknowledgements:** Added credits in `README.md` for `HammelArt-Atelier`, `Plenio Music Production System`, and VideoMaker workflow references (`minimaxH3Lipsync_v41.json`).

## [v1.36] – 2026-11-25
### Documentation
- **README overhaul:** Expanded the **Integrated Studio Modules** section in `README.md` with balanced, user-focused descriptions, collapsible `<details>` technical blocks, and a UI screenshot (`assets/screenshot.jpg`).

## [v1.35] – 2026-11-25
### Security, Release & Documentation
- **Updater hardening:** Restricted `modules/updater.py` download and redirect targets to official GitHub release domains (`github.com`, `*.githubusercontent.com`) and added a 512 MB archive size cap.
- **POST payload limit:** Added `Content-Length` validation and a 256 MB body limit (`HTTP 413`) in `server.py`.
- **Release tooling & repo hygiene:** Added `requirements.txt`, automatic `.sha256` checksum generation in `build_dist.bat`, `.github/ISSUE_TEMPLATE/bug_report.md`, and excluded local gallery cache/history files from Git.

## [v1.34] – 2026-11-25
### Gallery UX
- **Infinite scroll auto-loading:** Automatically loads additional gallery pages when scrolling near the bottom of the grid.

## [v1.33] – 2026-11-25
### Gallery Lightbox
- **Prompt to T2I:** Added a **Prompt to T2I** button in the Gallery Lightbox to send the image's prompt directly into the Image Studio.

## [v1.32] – 2026-11-25
### Gallery & Image Studio Handoff
- **Multi-root parameter reload:** Supported loading generation parameters from all configured gallery root folders.
- **Use as I2I:** Added a **Use as I2I** button in the Gallery Lightbox.

## [v1.31] – 2026-11-25
### Gallery Navigation
- **Persist gallery root:** Saved the selected gallery root folder across app restarts.

## [v1.30] – 2026-11-25
### Gallery Metadata
- **Deep node resolution:** Resolved wired text nodes and `UnetLoaderGGUF` entries when extracting ComfyUI metadata in the gallery indexer.

## [v1.29] – 2026-11-25
### Studio Navigation
- **Persist active module:** StudioCockpit now remembers the last opened module (`Images`, `Gallery`, `DiscordGIF`, `VideoMaker`, `MusicMaker`) across restarts via `localStorage`.

## [v1.28] – 2026-11-25
### Gallery UX & Discoverability
- **Explicit permanent delete buttons:** Labeled the permanent delete buttons clearly (`🔥 Endgültig löschen` / `🔥 Delete Permanently`) in both the Gallery batch bar and the Lightbox.
- **Shortcuts overview modal:** Added a `⌨️ Shortcuts` button in the Gallery toolbar that opens a themed modal listing all active Gallery Grid and Lightbox keyboard shortcuts.

## [v1.27] – 2026-11-25
### Gallery Dialogs
- **Themed confirmation modal:** Replaced native `window.confirm` delete dialogs with a centered, theme-matching `#galConfirmModal` supporting `Escape`/`Enter` and backdrop dismissal.

## [v1.26] – 2026-11-25
### Gallery Sidebar
- **User-created folders only:** Tracked folders created via `+ Neu` in `custom_folders.json` and filtered the sidebar `FOLDERS` list so auto-discovered or empty ComfyUI subfolders are no longer shown.

## [v1.25] – 2026-11-25
### Desktop Window & Selection
- **Text selection in prompt fields:** Enabled `text_select: True` in `pywebview.create_window` and added `user-select: text` on Lightbox prompt fields so prompt text can be selected and copied with the mouse.

## [v1.24] – 2026-11-25
### Gallery Metadata
- **LLM/I2I prompt extraction:** Updated `extract_image_metadata` to prefer the sidecar `.txt` prompt when `TAPromptController` is not in `Manual Only` mode or `TASmartLLM` is enabled, instead of showing the inactive `TAPromptHub` manual prompt. Bumped gallery index `meta_v` to `2` to refresh existing entries automatically.

## [v1.23] – 2026-11-25
### Text Overlays
- **Auto-contrast font color:** Added an auto-contrast black/white font color option for text overlays.

## [v1.22] – 2026-11-25
### Security & Repository Hygiene
- **Repository cleanup:** Reset personal/local paths in `data/gif_config.json` and `music_maker/config.json` to neutral defaults; removed internal analysis report.
- **VideoMaker endpoint hardening:**
  - Validated `comfy_url` in `/api/video/config` to allow only `http://` / `https://` URLs without control characters or whitespace.
  - Restricted `/api/video/open_output_folder` to `get_output_dir()`, `UPLOADS_DIR`, and `DATA_DIR`.
- **Download safety limits:** Added a 100 GB cap on sparse pre-allocation from `Content-Range` in `modules/video_maker.py` and a 2 GB cap in `ComfyClient.download_file` (`modules/video_comfy.py`).
- **DOM-XSS hardening:** Escaped dynamic image URLs with `escapeHtml(...)` in `web/video_module.js`.

## [v1.21] – 2026-11-25
### Security Hardening
- **Path traversal & Zip-Slip protection:**
  - Added `_is_path_within` checks for write paths in `handle_bg_remove`, `handle_delete_image`, `adopt_studio_image`, `resolve_image_file`, and `resolve_audio_file`.
  - Added Zip-Slip validation in `server.py` (`_install_single_pack`) and `modules/video_comfy.py` (`install_extension`), plus `repo_url` / `folder_name` validation and `--` argument separation for `git clone`.
- **Command & filter injection protection:**
  - Restricted `/api/open_file` and `/api/reveal_file` in `modules/music_maker/music_service.py` to allowed directories and blocked executable file extensions on `/api/open_file`.
  - Quoted WSL shell arguments with `shlex.quote` in `_install_single_pack`, hardened `_FORBIDDEN_LAUNCH_TOKENS` and WSL start commands, sanitized FFmpeg font/concat strings, and validated `f0_method` in `modules/music_maker/voice_swap.py`.
- **DNS rebinding & config protection:**
  - Added `Host` header validation (`_check_host_header`) for both `do_GET` and `do_POST` in `server.py`.
  - Added an explicit `ALLOWED_CONFIG_KEYS` whitelist to `save_config`.
- **Stability & DoS protection:**
  - Added `timeout=` parameters to FFmpeg/ffprobe/Demucs subprocess calls, capped WebSocket frame sizes to 16 MB in `modules/music_maker/comfy_client.py`, fixed `ACTIVE_JOBS` state updates to preserve existing fields, and fixed `rel_depth` off-by-one in `modules/video_models.py`.

## [v1.20] – 2026-11-24
- Added Apache License 2.0 (`LICENSE` and `NOTICE`).
- Added `TODO.md` with RVC voice conversion roadmap.
- Hid console windows when generating gallery video thumbnails with FFmpeg.

## [v1.19]
- Added Gallery Purgatory, Lightbox zoom/filmstrip/pure-view, deep metadata + Clean PNG, and notes/filters.

## [v1.18]
- Fixed VideoMaker duration preset button active highlight.

## [v1.17]
- Fixed VideoMaker column scrolling in grid layout.

## [v1.16]
- Added `mtime` cache-buster and `no-cache` headers to gallery `/output/` images.

## [v1.15]
- Fixed I2I upload status indicator and blocked I2I generation without an uploaded image.

## [v1.14]
- Added friendly ComfyUI-offline notice in the Preset Editor modal.

## [v1.13]
- Fixed core StudioCockpit DE/EN localization attributes and keys.

## [v1.12]
- Fixed VideoMaker DE/EN localization, i18n keys, and language sync.

## [v1.11]
- Fixed DiscordGIF DE/EN localization and `escHtml` scope.

## [v1.10]
- Fixed MusicMaker DE/EN localization and studio sync.

</details>
