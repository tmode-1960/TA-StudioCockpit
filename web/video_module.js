/* thomo.ART StudioCockpit - VideoMaker Module Controller */
(function () {
  "use strict";

  const _STUDIO_HEADER_IDS = new Set([
    "gpuText", "hwBadge", "comfyStatus", "comfyStatusText", "brandVersion", "btnSettings"
  ]);
  function vmEscHtml(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function vmGetEl(id) {
    const vmEl = document.getElementById("vm_" + id);
    if (vmEl) return vmEl;
    if (_STUDIO_HEADER_IDS.has(id)) return null;
    return document.getElementById(id);
  }

  // Sync language with StudioCockpit
  function syncStudioLang() {
    const l = (localStorage.getItem("studio_lang") || document.documentElement.lang || "de").toLowerCase();
    const nextLang = l.startsWith("en") ? "en" : "de";
    if (typeof currentLang !== "undefined" && currentLang !== nextLang) {
      currentLang = nextLang;
      localStorage.setItem("tavideomaker.lang", currentLang);
    }
    if (typeof applyI18n === "function") applyI18n();
    if (typeof renderScenes === "function" && typeof state !== "undefined" && Array.isArray(state.scenes)) {
      renderScenes(true);
    }
  }

/* thomo.ART VideoMaker Bilingual System (English [Default] & Deutsch) */

const I18N = {
  en: {
    // Header & Brand
    edition: "",
    connecting: "Connecting to ComfyUI...",
    comfyConnected: "ComfyUI Connected",
    comfyDisconnected: "ComfyUI Offline (Ready)",
    settings: "Settings",
    modelsTab: "Models & Status",

    // Hardware & Profil
    profileEco: "Eco (8 GB VRAM)",
    profileBalanced: "Balanced (12–16 GB)",
    profileUltra: "Ultra (24 GB+)",
    vramDetected: "GPU: {gpu} • VRAM: {vram} GB",
    ecoNotice: "8 GB VRAM detected: Optimized to 480p/512p with auto-upscaling to 1080p to prevent out-of-memory errors.",
    gpuOptimalNotice: "Detected Hardware: {gpu} ({vram} GB VRAM) • Optimal for MiniMax H3 ✅",

    // Modes
    mode: "Mode",
    modeDirector: "🎬 Storyboard Director",
    modeQuick: "⚡ Quick Clip",
    modeLongClip: "🎵 Long Clip",
    modeLipsync: "🗣️ Lipsync & Avatar",

    // Left Column Settings
    profileAndVram: "Profile & VRAM:",
    resolution: "Resolution & Format",
    optgroupLandscape: "Landscape (16:9)",
    optgroupPortrait: "Portrait (9:16 - Shorts / Reels / TikTok)",
    optgroupSquare: "Square (1:1)",
    resEco480: "480p Widescreen (854×480) [Recommended for 8 GB]",
    res544: "544p Widescreen (960×544) [OBVPM Sweet Spot]",
    res720: "720p HD (1280×720) [Standard]",
    res1080: "1080p Full HD (1920×1080) [Recommended for RTX 3090 / 24 GB]",
    resPortrait480: "480p Portrait (480×854) [Recommended for 8 GB]",
    resPortrait544: "544p Portrait (544×960) [OBVPM Sweet Spot]",
    resPortrait720: "720p HD Portrait (720×1280) [Standard]",
    resPortrait1080: "1080p Full HD Portrait (1080×1920) [Recommended for RTX 3090 / 24 GB]",
    resSquare512: "512×512 Square [Recommended for 8 GB]",
    fps: "Frame Rate (FPS)",
    fps16: "16 FPS (Fast & Fluid)",
    fps24: "24 FPS (Cinematic Standard)",
    fps30: "30 FPS (Smooth)",
    autoUpscale1080: "Auto-upscale final video to 1080p+",
    seeds: "Random Seeds",
    videoSeed: "Video Seed",
    randomize: "Random",
    vramOptimizationTitle: "💡 VRAM Optimization",

    // Tabs
    tabStoryboard: "Storyboard",
    tabQuick: "Quick",
    tabLongClip: "Long",
    tabLipsync: "Lipsync",
    tabMorph: "Morph",
    tabRefpacks: "RefPacks",
    tabPlayer: "Player",
    tabModels: "Models",
    tabStoryboardTip: "Director & Storyboard",
    tabQuickTip: "Quick Clip (5–15 sec)",
    tabLongClipTip: "Long Clip (continuous audio-synced)",
    tabLipsyncTip: "Lipsync Studio",
    tabMorphTip: "Morph & Transform",
    tabRefpacksTip: "RefPacks Manager & Creator",
    tabPlayerTip: "Studio Player & Edit",
    refpacksManagerTitle: "RefPacks Studio",
    refpacksRefreshBtn: "Refresh",

    // Storyboard
    storyboardTitle: "Timeline & Storyboard",
    storyboardFilmTitleLabel: "🎬 Film title (.mp4):",
    storyboardMusicStyleLabel: "🎵 Film Music Style / Atmosphere (H3):",
    storyboardAudioModeTip: "Choose whether MiniMax H3 generates native audio or strips the audio track completely (Mute)",
    storyboardMusicStylePlaceholder: "e.g. Slow acoustic guitar, warm ambient strings, 80 bpm, emotional cinematic (no vocals/dialogue)...",
    sceneDialoguePlaceholder: "Spoken dialogue <d>...</d> in this shot (optional)...",
    sceneSubjectPlaceholder: "Character name (<Subject 1>)...",
    aiAssistantTitle: "✨ AI Script Assistant",
    aiScenesCount: "Scenes:",
    aiIdeaPlaceholder: "Describe your video story or concept (e.g. 'A futuristic cyberpunk chase through neon-lit streets with flying vehicles')...",
    generateStoryboard: "Draft Storyboard Scenes",
    drafting: "Drafting...",
    addScene: "Scene",
    addSceneTip: "Add a new scene to the storyboard",
    saveProject: "Save",
    loadProject: "Load",
    projectSavedToast: "Project file saved successfully!",
    projectLoadedToast: "Project loaded successfully!",
    projectLoadError: "Failed to load project file: ",
    resetDefaultScenes: "Reset",
    clearAllScenes: "Clear",
    emptyStoryboardHint: "No scenes in storyboard. Click '+ Scene', 'Reset' or add clips from Lipsync Studio.",
    stitchAll: "Export",
    stitchAllTip: "Stitch All Scenes (Export Film)",
    btnAnimaticPreview: "Animatic",
    btnAnimaticPreviewTip: "Animatic Preview (Fast)",
    renderAll: "✨ Render Full Storyboard (AI Film)",
    renderScene: "Render Scene",
    btnRenderScene: "🎬 Render Scene",
    sceneRendered: "Scene rendered successfully!",
    fromPrevLabel: "Seamless continuity (link from previous shot)",
    firstFrameLabel: "Start Frame (Optional - empty for Text-to-Video):",
    lastFrameLabel: "End Frame (Optional):",
    dropImagePrompt: "+ Drop or Pick Image (Optional)",
    quickFramesHint: "💡 Text-to-Video: Leave image slots empty to generate purely from your prompt. Add an image for Image-to-Video.",
    quickFramesRefHint: "🧍 Reference-to-Video (Ref2V): Images (e.g. Character Sheets) are NOT used as the opening frame — they keep identity/style consistent via MiniMaxH3ReferenceToVideo (no RefPacks needed). Tip: Refer to them in your prompt as <Picture 1> (and optional <Picture 2>).",
    sceneFramesHint: "💡 Leave empty for pure Text-to-Video. Add start/end images for Image-to-Video (FL2VA).",
    sceneFramesRefHint: "🧍 Reference mode (Ref2V): The Director passes images as identity/style references (<Picture 1> / <Picture 2>) instead of as the opening frame — ideal for Character Sheets.",
    imageModeLabel: "Image mode:",
    imageModeFirstFrame: "🎬 Start / End Frame (I2V)",
    imageModeReference: "🧍 Character / Subject Reference (Ref2V)",
    refImage1Label: "Reference 1 (Character / Sheet):",
    refImage2Label: "Reference 2 (Optional):",
    autoLinkedBadge: "🔗 Auto: Last frame of previous shot",
    sceneDuration: "Duration (seconds)",
    scenePrompt: "Shot Prompt & Camera Direction",
    deleteScene: "Delete",

    // Quick Clip
    quickClipTitle: "⚡ Quick Single-Shot Clip",
    videoTitleLabel: "Video Title / Filename:",
    videoTitlePlaceholder: "e.g. Hedgehog_Feast (saved as Hedgehog_Feast.mp4)",
    elapsedTime: "Elapsed Time:",
    renderCompletedIn: "Generation completed in {time}!",
    quickPromptLabel: "Prompt / Visual Description:",
    quickPromptPlaceholder: "A majestic golden eagle soaring above misty alpine mountain lakes during sunset, photorealistic, 8k...",
    quickDurationLabel: "Duration (seconds):",
    quickAudioCheckbox: "🎵 Auto Sound (AI Scene-Matched)",
    quickAudioHint: "Automatically matches an atmospheric soundscape based on your video prompt.",
    quickAudioAutoBadge: "✨ Auto-Scene Sound",
    btnSelectQuickAudio: "📂 Custom Sound",
    btnPreviewAudioRange: "Preview",
    quickWaveformHint: "💡 Tip: Click or drag on the waveform with the mouse to move the audio selection window.",
    quickAudioStartLabel: "⏱️ Audio Start Time:",
    btnSyncAudioPos: "⏱️ From Player Position",
    quickAudioVolumePrefix: "🔊 Volume: {vol}%",
    btnRenderQuick: "🚀 Render Quick Clip",

    // Long Clip
    longClipTitle: "🎵 Long Clip (Continuous MiniMax H3 Take)",
    longClipSubtitle: "Generate continuous, cinematic long videos (10–30+ sec) with audio synchronization and turbo sampling.",
    longClipEngineBadge: "✨ MiniMax H3 Ref2Vid • Turbo",
    longFramesHint: "💡 The start frame sets the opening. With an optional end frame, MiniMax interpolates continuous motion towards the target frame.",
    longTitlePlaceholder: "Video Title (e.g. Cyberpunk Dance Video)",
    longPromptLabel: "Prompt & Scene Description",
    longPromptPlaceholder: "Describe motion, camera, and mood (e.g. High energy dance performance on a neon stage, fluid motion, dynamic camera pans)...",
    longDurationLabel: "Video Duration (Seconds):",
    longAudioHeading: "🎵 Audio Track & Music Synchronization",
    longAudioHint: "Upload a song or beat (MP3, WAV, FLAC). Video motion is generated in sync with the audio track.",
    longChipsLabel: "Quick Chips:",
    longTokenHintTip: "Use @ref1 / <Picture 1> for the start frame and the dialogue field for <d>...</d>",
    longAudioModeLabel: "Audio Mode",
    longAudioModeNative: "🎙️ Native H3 Audio / Dialogue",
    longAudioModeReference: "🎵 Audio as Sync / Reference",
    longAudioModeBgm: "🎶 Background Music (Post-Mix)",
    longAudioModeMute: "🔇 Mute / No Audio",
    longDialoguePlaceholder: "Spoken dialogue <d>...</d> in this take (optional)...",
    longAudioModeHintNative: "No upload needed. MiniMax H3 generates dialogue, ambience, and SFX natively from your prompt and dialogue field.",
    longAudioModeHintReference: "Upload a song or beat (MP3, WAV, FLAC). The track is fed into MiniMax H3 Reference-to-Video for synced motion.",
    longAudioModeHintBgm: "Upload a track (MP3, WAV, FLAC). It is NOT passed to H3 — instead it is cleanly mixed underneath after rendering via FFmpeg.",
    longAudioModeHintMute: "Any generated audio stream is stripped after rendering via FFmpeg (silent MP4).",
    helpBtnTitle: "Toggle help for this section",
    longAudioDialogueLabel: "Audio Mode & Dialogue",
    longHelpPromptHtml: "<p><strong>Prompt &amp; Quick Chips</strong></p><ul><li>Describe motion, camera movement, mood, and lighting for your continuous take.</li><li><strong>Quick Chips:</strong> Click a chip to append common camera or lighting cues without duplicating existing text.</li><li><strong>Reference tokens:</strong> Use <code>@ref1</code> or <code>&lt;Picture 1&gt;</code> to anchor the start frame (and <code>&lt;Picture 2&gt;</code> for the optional end/second frame).</li></ul>",
    longHelpDialogueHtml: "<p><strong>Audio Mode, Dialogue &amp; Language</strong></p><ul><li><strong>🎙️ Native H3 Audio / Dialogue:</strong> No audio upload required. MiniMax H3 generates speech, ambience, and SFX directly from your prompt and dialogue field.</li><li><strong>🎵 Audio as Sync / Reference:</strong> Passes the uploaded track into <code>MiniMaxH3ReferenceToVideo</code> so motion and rhythm follow the audio.</li><li><strong>🎶 Background Music (Post-Mix):</strong> Keeps the track out of H3 and mixes it underneath after rendering via FFmpeg using your start time &amp; volume.</li><li><strong>🔇 Mute / No Audio:</strong> Strips any generated audio stream via FFmpeg after rendering (silent MP4).</li><li><strong>Dialogue field:</strong> Optional spoken lines are automatically wrapped in protected <code>&lt;d&gt;[Language] ...&lt;/d&gt;</code> tags — no manual markup needed.</li></ul>",
    longHelpAudioHtml: "<p><strong>Audio Track &amp; Music Synchronization</strong></p><ul><li>Only needed for <strong>Audio as Sync / Reference</strong> and <strong>Background Music (Post-Mix)</strong>.</li><li>Click or drag on the waveform to pick the exact start offset matching your clip duration.</li><li>Adjust volume before rendering; the trimmed segment is applied automatically.</li></ul>",
    longFramesSectionLabel: "Start / End Frame & Image Mode",
    longHelpFramesHtml: "<p><strong>Start / End Frame &amp; Image Mode</strong></p><ul><li><strong>Start Frame (<code>&lt;Picture 1&gt;</code>):</strong> Optional — leave empty for pure Text-to-Video.</li><li><strong>End Frame (<code>&lt;Picture 2&gt;</code>):</strong> Optional target frame to interpolate motion toward (in I2V) or an extra visual reference (in Ref2V).</li><li><strong>Image Mode — I2V:</strong> Uses the image literally as the opening (and optional closing) frame.</li><li><strong>Image Mode — Ref2V:</strong> Uses the image uncropped as a character/subject reference via <code>MiniMaxH3ReferenceToVideo</code> (ideal for character sheets).</li><li><strong>Image→Prompt / H3 Image:</strong> Analyze the start frame with your LLM or generate a new start frame directly.</li></ul>",
    longHelpDurationHtml: "<p><strong>Video Duration (Seconds)</strong></p><ul><li>Sets the target length of the continuous take (5–60s; quick presets for 10s, 15s, 20s, 30s).</li><li>Longer clips require more VRAM and rendering time. For very long takes, start with 10–15s to test your prompt and motion.</li></ul>",
    longRefPacksHeading: "🧩 RefPacks (Optional — Character, Outfit, Style)",
    sbRefPacksHeading: "🧩 RefPacks (Project-wide — Character, Outfit, Style)",
    sbHelpRefPacksHtml: "<p><strong>Project-wide RefPacks (Storyboard Director)</strong></p><ul><li>Load saved <code>.safetensors</code> reference bundles (e.g. multiple characters, outfits, styles) once for the entire storyboard.</li><li>Click any <code>&lt;Character n&gt;</code> chip directly under a scene's prompt to insert the tag at the cursor position.</li><li>When active, RefPacks are sent with <strong>Single Scene Render</strong>, <strong>Full Storyboard Render</strong> (renders each scene with RefPacks and stitches them together), and <strong>OBVPM Latent Chain</strong>.</li><li>While <em>inactive</em>, the standard <code>NGH3Director</code> storyboard workflow is used unchanged.</li></ul>",
    longHelpRefPacksHtml: "<p><strong>RefPacks (Optional Reusable References)</strong></p><ul><li>Saved <code>.safetensors</code> reference bundles for reusing the same <strong>character</strong>, <strong>outfit</strong>, or <strong>style</strong> across multiple clips without re-uploading images.</li><li><strong>Create from Start Frame:</strong> Enter a name and save your current start frame as a new RefPack.</li><li><strong>+ Add:</strong> Pick a saved pack and assign its role (e.g. <code>Character</code>, <code>Outfit</code>, <code>Style</code>).</li><li>Completely optional — while <em>inactive</em>, the standard workflow is used. Requires the optional <code>BExplains_RefPacks</code> and <code>BExplains_H3_RefPacks</code> ComfyUI custom nodes.</li></ul>",
    quickAudioModeAuto: "✨ Auto Sound (Soundscape)",
    quickAudioModeHintAuto: "Automatically selects a matching atmospheric soundscape based on your prompt and mixes it via FFmpeg.",
    quickAudioModeHintBgm: "Upload a track (MP3, WAV, FLAC). It is cleanly mixed underneath after rendering via FFmpeg using your start time & volume.",
    quickHelpFramesHtml: "<p><strong>Start / End Frame &amp; Image Mode</strong></p><ul><li><strong>Start Frame (<code>&lt;Picture 1&gt;</code>):</strong> Optional — leave empty for pure Text-to-Video.</li><li><strong>End Frame (<code>&lt;Picture 2&gt;</code>):</strong> Optional target frame to interpolate motion toward (in I2V) or an extra visual reference (in Ref2V).</li><li><strong>Image Mode — I2V:</strong> Uses the image literally as the opening (and optional closing) frame.</li><li><strong>Image Mode — Ref2V:</strong> Uses the image uncropped as a character/subject reference via <code>MiniMaxH3ReferenceToVideo</code> (ideal for character sheets).</li></ul>",
    quickHelpDialogueHtml: "<p><strong>Audio Mode, Dialogue &amp; Language</strong></p><ul><li><strong>🎙️ Native H3 Audio / Dialogue:</strong> No audio upload required. MiniMax H3 generates speech, ambience, and SFX directly from your prompt and dialogue field.</li><li><strong>🎵 Audio as Sync / Reference:</strong> Passes the uploaded track into <code>MiniMaxH3ReferenceToVideo</code> (via the safe Long Clip path) so motion and rhythm follow the audio.</li><li><strong>✨ Auto Sound (Soundscape):</strong> Automatically picks a matching soundscape based on your prompt and mixes it via FFmpeg.</li><li><strong>🎶 Background Music (Post-Mix):</strong> Mixes your uploaded track underneath after rendering via FFmpeg using your start time &amp; volume.</li><li><strong>🔇 Mute / No Audio:</strong> Strips any generated audio stream via FFmpeg after rendering (silent MP4).</li><li><strong>Dialogue field:</strong> Optional spoken lines are automatically wrapped in protected <code>&lt;d&gt;[Language] ...&lt;/d&gt;</code> tags — no manual markup needed.</li></ul>",
    quickHelpDurationHtml: "<p><strong>Video Duration (Seconds)</strong></p><ul><li>Sets the length of your quick clip (2–60s; quick presets for 3s, 5s, 8s, 10s).</li><li>Shorter clips (3–5s) render fastest and are great for prompt tests or storyboard shots.</li></ul>",
    quickHelpAudioHtml: "<p><strong>Audio Track &amp; Music Synchronization</strong></p><ul><li>Custom upload is needed for <strong>Audio as Sync / Reference</strong> and <strong>Background Music (Post-Mix)</strong>.</li><li>Click or drag on the waveform to pick the exact start offset matching your clip duration.</li><li>Adjust volume before rendering; the trimmed segment is applied automatically.</li></ul>",
    sbScenesSectionLabel: "Scene Cards & Controls",
    sbHelpAssistantHtml: "<p><strong>AI Storyboard Assistant</strong></p><ul><li>Enter a short story or video idea (in English or German) and choose how many scenes to draft (<code>3</code>, <code>5</code>, <code>8</code>, or <code>12</code>).</li><li><strong>Draft Storyboard Scenes:</strong> Uses your configured LLM engine (e.g. local Ollama / OpenRouter) to automatically generate scene titles, visual prompts, camera presets, and continuity.</li><li>You can edit, reorder, expand, or delete any drafted scene afterwards.</li></ul>",
    sbHelpControlsHtml: "<p><strong>Timeline &amp; Storyboard Controls</strong></p><ul><li><strong>Video Title:</strong> File name used for the exported full film.</li><li><strong>Save / Load Project:</strong> Exports or restores your entire storyboard (scenes, prompts, music style, frames) as a <code>.json</code> / <code>.tav</code> file.</li><li><strong>+ Add Scene / Reset Defaults / Clear All:</strong> Add blank scenes, reload demo scenes, or empty the timeline.</li><li><strong>Animatic Preview:</strong> Quickly stitches a rough preview from existing images/clips (works even while ComfyUI is offline).</li><li><strong>Stitch All:</strong> Combines all already-rendered scene clips into one final film via FFmpeg without re-rendering.</li><li><strong>Render Full Storyboard:</strong> Renders every scene in sequence via ComfyUI (MiniMax H3) and stitches the final film.</li></ul>",
    sbHelpMusicStyleHtml: "<p><strong>Film Music Style / Atmosphere (H3)</strong></p><ul><li>Global soundtrack brief passed to MiniMax H3 so background music and ambience stay consistent across scenes.</li><li>Describe instruments, tempo (e.g. <code>80 bpm</code>), and mood (e.g. <em>slow acoustic guitar, warm ambient strings, cinematic</em>).</li><li>Keep this purely instrumental — put spoken lines into each scene's <strong>Dialogue</strong> field instead.</li><li><strong>Difference from Master Audio:</strong> This text only guides H3's generated sound. To sync to an existing MP3/WAV song, use the <strong>Master audio</strong> card below.</li></ul>",
    sbHelpMasterAudioHtml: "<p><strong>Master Audio (Multi-scene Lipsync / Music Video)</strong></p><ul><li>Upload a single continuous song or speech track (MP3, WAV, FLAC, OGG, M4A) that should run across multiple scenes.</li><li><strong>Auto-slicing:</strong> During rendering, the track is automatically sliced per scene via FFmpeg (including overlap offset) so characters lip-sync to the matching segment.</li><li><strong>Start (s):</strong> Offset in seconds where playback/slicing begins inside the master audio file.</li><li><strong>Set original audio as final track after rendering (replaces scene audio):</strong> Does <strong>NOT</strong> append audio to the end of the film! After all scenes finish rendering, FFmpeg places the clean original master audio track across the entire film length and <strong>replaces</strong> the generated scene audio. Keep this <strong>checked</strong> for music videos / continuous lipsync. <strong>Uncheck it</strong> (or leave Master Audio empty) if you want to keep spoken dialogue generated inside individual scenes.</li><li><strong>Scene audio override:</strong> In OBVPM mode, if at least one scene has its own per-scene audio file, final master audio replacement is skipped automatically so individual takes stay intact.</li><li><strong>Isolate vocals (lipsync guide):</strong> Separates vocals via ComfyUI (MelBandRoFormer / Demucs) for cleaner lipsync during generation while keeping the full master track as the final audio.</li></ul>",
    sbHelpObvpmHtml: "<p><strong>Seamless Latent Chain (OBVPM Timeline)</strong></p><ul><li>Optional mode for smooth, continuous transitions between storyboard scenes by carrying latent context (<code>.mctx</code>) forward.</li><li><strong>Project:</strong> Folder/name used inside ComfyUI's output directory to store source clips and latent context for Resume/Export.</li><li><strong>Overlap (Frames):</strong> Frames shared with the previous scene (e.g. <code>39 fr ≈ 1.6 s</code> overlap → an <code>8 s</code> render yields <code>~6.4 s</code> of new footage).</li><li><strong>Random seed per scene:</strong> Vary sampling seeds between shots.</li><li><strong>Reuse Scene 1 image on extends:</strong> When off, extend scenes without their own image continue purely via the <code>.mctx</code> latent (prevents snapping back to Scene 1's image).</li><li><strong>Net durations (auto overlap):</strong> Treats scene durations as net new footage and automatically adds the overlap from Scene 2 onward (e.g. <code>5 × 6 s → 30 s</code> film).</li><li><strong>Resume &amp; Start Scene:</strong> Continue rendering an existing OBVPM chain from a specific scene number instead of starting from scratch.</li><li><strong>Export / Refresh:</strong> Stitch the finished chain or reload project status. Requires the optional OBVPM ComfyUI custom nodes.</li></ul>",
    sbHelpScenesHtml: "<p><strong>Scene Cards &amp; Per-Scene Options</strong></p><ul><li><strong>Prompt:</strong> Visual action, environment, lighting, and motion for this shot.</li><li><strong>Subject / Character:</strong> Optional name or identifier to keep the main subject consistent (pairs with <code>&lt;Subject 1&gt;</code>).</li><li><strong>Dialogue:</strong> Optional spoken lines — automatically wrapped in protected H3 dialogue tags.</li><li><strong>Scene Audio (Lipsync):</strong> Optional audio file for just this scene (overrides Master Audio for this shot).</li><li><strong>Camera Preset:</strong> Quick camera movement (e.g. Slow Push-In, Subtle Orbit, Over-the-Shoulder, or Custom).</li><li><strong>Image Mode (I2V / Ref2V):</strong> Use start/end images literally as first/last frames (<code>I2V</code>) or uncropped as character/subject references (<code>Ref2V</code>).</li><li><strong>Frame Slots (✨ / 🎨 H3):</strong> Drag &amp; drop or browse images, analyze the start frame to generate a prompt (✨), or generate a fresh start image with H3 (🎨).</li><li><strong>Continue from previous scene:</strong> Automatically links the previous scene's final frame as this scene's start frame.</li><li><strong>Duration / Render / Retake:</strong> Set scene length (2–60s), render a single scene individually, or re-render an existing clip with a new seed (<strong>Retake</strong>).</li></ul>",
    btnSelectLongAudio: "📁 Choose Audio Track",
    turboModeLabel: "Sampling / Steps",
    turboMode8Steps: "⚡ Turbo (8 Steps — LoRA)",
    turboModePddAcc: "⚡ Turbo (8 Steps — PDD Acc)",
    turboMode4Steps: "⚡ Turbo (4 Steps — Fast)",
    turboModePikaFlex: "⚡ Pika H3 Flex (6 Steps — Optional)",
    h3ChunkFfnLabel: "H3 Chunk FeedForward (Peak-VRAM ↓)",
    h3FusedModLabel: "H3 Fused Modulation (Triton)",
    h3TemporalDesmearLabel: "H3 Temporal De-Smear v2 (Motion Blur ↓)",
    h3tpHeading: "🔁 H3 Two-Pass (Draft → Finalize / Redecode)",
    h3tpChecking: "Checking...",
    h3tpReady: "Ready",
    h3tpReadyUpscaler: "Ready · 3D Upscaler",
    h3tpOffline: "ComfyUI offline",
    h3tpMissingPrefix: "Missing:",
    h3tpProfileLabel: "Profile",
    h3ScProfileLabel: "Profile:",
    h3tpProjectDirLabel: "Project Folder:",
    h3tpProjectDirPlaceholder: "Default output folder (optional)",
    h3tpEnabledTip: "Enable Two-Pass (locks the normal render button)",
    h3tpActiveHintHtml: "🔁 <b>Two-Pass active:</b> The normal render button is locked and only shows progress. Start <b>Pass 1</b> with <b>Draft (Pass 1)</b> and then click <b>Finalize</b> on the finished draft.",
    h3tpScaleLabel: "Upscale (Pass 2)",
    h3tpScaleNone: "1.0× (refine only)",
    h3tpScaleNoUpscaler: "No latent upscaler node",
    h3tpDenoiseLabel: "Denoise (Pass 2)",
    h3tpStepsLabel: "Steps (optional)",
    h3tpStepsPlaceholder: "Auto",
    h3tpCrfLabel: "Export CRF",
    h3tpKeepDraftAudio: "Keep draft audio on finalize",
    h3tpFastDraftLabel: "⚡ Fast Draft (480p + Turbo)",
    h3tpFastDraftTip: "Overrides Draft (Pass 1) only to 480p (keeps aspect ratio) + Turbo without changing sidebar settings.",
    h3tpUseQuickPromptSeed: "Use Quick Clip prompt/seed for finalize",
    h3tpBtnDraft: "🧪 Draft (Pass 1)",
    h3tpBtnRefreshTip: "Refresh draft list",
    h3tpBtnCleanup: "🧹 Cleanup",
    h3tpBtnCleanupTip: "Clean up saved drafts",
    h3tpDeleteOutputs: "Also delete exported videos",
    h3tpCleanupKeep5: "Keep latest 5",
    h3tpCleanupAge7: "Older than 7 days",
    h3tpCleanupAge30: "Older than 30 days",
    h3tpCleanupAll: "Delete all drafts",
    h3tpNoDrafts: "No saved Pass-1 drafts yet.",
    h3tpBtnFinalize: "✨ Finalize",
    h3tpBtnRedecode: "◈ Redecode",
    h3tpBtnDeleteTip: "Delete draft & latent",
    h3tpConfirmDeleteTitle: "Delete Two-Pass Draft",
    h3tpConfirmDeleteMsg: "Delete draft '{id}' and its saved Pass-1 latent?",
    h3tpConfirmCleanupTitle: "Clean Up Draft Storage",
    h3tpConfirmCleanupMsg: "Run cleanup ({mode})?",
    h3tpPromptOrImageRequired: "Please enter a prompt or select a start frame first.",
    h3tpHelpHtml: "<p><strong>MiniMax H3 Two-Pass Workflow</strong></p><ul><li><strong>Draft (Pass 1):</strong> Samples once, stores the <code>pass1.latent</code> file locally, and exports a fast preview MP4.</li><li><strong>Finalize (Pass 2):</strong> Loads the saved latent, optionally upscales it, refines with the selected <code>Denoise</code>, and exports at your target <code>CRF</code>.</li><li><strong>Redecode:</strong> Runs VAE decode + MP4 export only (e.g. finer <code>CRF</code>) with <strong>no new sampling</strong>.</li><li><strong>Storage:</strong> Delete single drafts or clean up by age/count. Optionally delete associated video files too.</li></ul>",
    retakeTitle: "✂️ Retake Range (MiniMax H3 Stitch)",
    retakeBadge: "Opt-in • ComfyUI-MiniMaxH3-Director",
    retakeStartSec: "Start (sec)",
    retakeEndSec: "End (sec)",
    retakePromptLabel: "Retake Prompt (for this range)",
    retakePromptPlaceholder: "What should be regenerated in this section?",
    retakeKeepAudio: "Keep original audio",
    btnRunRetake: "🎬 Re-render Range (Retake)",
    turboMode20Steps: "🎬 Standard (20 Steps — Quality)",
    videoCrfLabel: "Video Quality (CRF)",
    videoCrfLabelTip: "H.264 compression: lower = sharper & larger file, higher = stronger compression",
    videoCrfSliderTip: "12–15: very sharp (high bitrate) · 16: recommended · 19+: smaller, softer",
    h3ChunkFfnTip: "ComfyUI-sol-attn: Chunked MLP activations (saves peak VRAM, works without Triton)",
    h3FusedModTip: "ComfyUI-sol-attn: Fused AdaLN modulation (requires Triton runtime)",
    platoKeySelectTip: "Optional: Project a smaller text encoder (Qwen 3.5 / Gemma 4) onto MiniMax H3 via Plato's Key",
    platoKeyInstallNodes: "📥 Install nodes",
    platoKeyInstallNodesTip: "Install optional ComfyUI-H3-Text-Encoders custom node",
    platoKeyDownloadBtn: "⬇️ Download keys",
    platoKeyDownloadTip: "Download Plato's Key .safetensors files from Hugging Face",
    colResizerTip: "Drag to resize · Double-click to reset",
    resFormatHelpTitle: "Resolution & Format Settings",
    resFormatHelpHtml: "<p><strong>Resolution &amp; Format</strong></p><ul><li><strong>Profile / VRAM:</strong> Presets tuned for your GPU memory (Eco, Balanced, Ultra).</li><li><strong>Resolution:</strong> Native render resolution in 16:9 landscape, 9:16 portrait, or 1:1 square.</li><li><strong>Auto-Upscale:</strong> Optional post-render upscale to 1080p, 2K, or 4K via FFmpeg, RelayVSR, or SeedVR2.</li><li><strong>Film LUT:</strong> Optional color grading look applied during export.</li><li><strong>Sampling / Steps:</strong> Switch between fast Turbo modes (4–8 steps) and 20-step Quality mode.</li><li><strong>CRF:</strong> Lower = sharper &amp; larger file (16 recommended).</li></ul>",
    modeMorph: "🌀 Morph & Transform",
    morphTitle: "🌀 Morph & Transformation",
    morphSubtitle: "Fluid, surreal morphing transitions between start and end frame (or purely from prompt).",
    morphPromptPlaceholder: "e.g. Seamless surreal morphing transformation, fluid environmental shift, dreamy evolving motion...",
    morphStrengthLabel: "Morph LoRA Strength",
    morphEndHoldLabel: "Hold End Frame (sec)",
    btnRenderMorph: "🌀 Generate Morph Clip",
    upscaleEngineLabel: "Upscale Engine",
    upscaleFfmpeg: "⚡ FFmpeg Lanczos (Fast)",
    upscaleRelayvsr: "✨ RelayVSR AI 2x (AI-HD)",
    upscaleSeedvr2: "💎 SeedVR2 AI (Diffusion 2K/4K)",
    upscaleTargetLabel: "Auto-Upscale (Target Resolution)",
    upscaleTargetOff: "Off (Keep Render Resolution)",
    upscaleTarget1080: "1080p Full HD (1920×1080 / 1080×1920)",
    upscaleTarget2k: "2K QHD / 1440p (2560×1440 / 1440×2560 — YouTube)",
    upscaleTarget4k: "4K UHD / 2160p (3840×2160 / 2160×3840)",
    postUpscaleTitle: "💎 AI Video Upscaler (YouTube 2K / 4K)",
    postUpscaleHint: "1440p (2K) unlocks YouTube VP9/AV1 High-Bitrate",
    btnRunPostUpscale: "✨ Upscale Video",
    filmLutLabel: "Film LUT (Color Look)",
    filmLutNone: "No LUT (Original)",
    btnRenderLong: "🎵 Generate Long Clip",

    // Lipsync Studio
    lipsyncTitle: "🗣️ Lipsync & Avatar Studio",
    lipsyncSubtitle: "Animate any portrait or character image with realistic lip movements synchronized to an audio file (.mp3, .wav, .flac) via MiniMax H3 + Wav2Vec2.",
    lipsyncEngineBadge: "MiniMax H3 + Wav2Vec2 + Demucs",
    lipsyncPortraitLabel: "Portrait / Character Image (Required):",
    lipsyncSecondFrameLabel: "2nd Pose / End Frame (Optional):",
    lipsyncAudioLabel: "Speech / Song Audio File:",
    dropAudioPrompt: "🎵 + Drop or Pick Audio (.mp3, .wav, .flac)",
    lipsyncStartSecLabel: "Audio Start (s):",
    lipsyncDurationSecLabel: "Clip Duration (s):",
    lipsyncStrengthLabel: "Visual Fidelity:",
    lipsyncPromptLabel: "Visual Scene & Expression Prompt:",
    lipsyncPromptPlaceholder: "e.g. A realistic woman speaking expressively into the camera with natural lip sync, subtle head movement, warm studio lighting...",
    lipsyncSubjectLabel: "Character / Subject (<Subject 1>):",
    lipsyncSubjectPlaceholder: "e.g. Elena (mapped to <Picture 1>)",
    lipsyncDialogueLangLabel: "Spoken Language:",
    langOptGerman: "Deutsch ([German])",
    langOptEnglish: "English ([English])",
    lipsyncDialogueLabel: "🗣️ Spoken Dialogue / Lyrics (<d>...</d> Tag):",
    lipsyncDialoguePlaceholder: "Enter exact spoken words or lyrics here — automatically wrapped in <Subject 1> says: <d>[Language] ...</d> for precise H3 lip sync...",
    btnTranscribeAudio: "🎙️ Recognize Text from Audio",
    transcribingAudio: "⏳ Recognizing speech...",
    lipsyncCameraPresetLabel: "🎥 Camera Direction Preset (H3 Guide):",
    camPresetSteadyCloseup: "Steady Close-Up Portrait (Recommended)",
    camPresetSlowPushIn: "Slow Push-In on Face",
    camPresetSubtleOrbit: "Subtle Half-Circle Orbit",
    camPresetSubtleTilt: "Gentle Vertical Tilt",
    camPresetOverShoulder: "Conversational Medium Shot",
    camPresetDynamicStage: "Music Video / Performance Beat",
    camPresetCustom: "Custom Camera Direction",
    lipsyncCutLabel: "Camera & Cut Direction:",
    lipsyncCutPlaceholder: "e.g. Medium close-up portrait shot, shallow depth of field, steady camera",
    lipsyncMusicStyleLabel: "🎵 Instrumental Background Style (music_style – Optional):",
    lipsyncMusicStylePlaceholder: "e.g. Warm cello, soft piano, slow tempo, 80 bpm (instrumental mood only, no vocals)...",
    lipsyncBgmLabel: "🎵 Optional Background Music (.mp3, .wav):",
    btnSelectBgm: "📂 Choose Music",
    bgmVolumePrefix: "🔊 Music Volume: {vol}%",
    lipsyncCaptionsLabel: "💬 Render Lyric / Speech Captions onto Video",
    lipsyncLyricsTextLabel: "Lyrics / Spoken Text (for on-screen captions):",
    lipsyncLyricsPlaceholder: "Paste spoken text or song lyrics here...",
    btnRenderLipsyncAi: "🚀 Render Lipsync Video (ComfyUI AI)",
    btnRenderLipsyncPreview: "🎬 Fast Audio Preview (FFmpeg)",
    btnAddLipsyncToStoryboard: "➕ Add Clip to Storyboard",
    btnAddClipToStoryboard: "➕ Add Clip to Storyboard",
    btnCancelRender: "✕ Cancel",
    cancelConfirmTitle: "Cancel Generation?",
    cancelConfirm: "Do you really want to cancel the running generation?",
    btnConfirmCancel: "✕ Yes, Cancel",
    btnKeepRunning: "Keep Running",
    cancelRequested: "Cancelling generation...",
    cancelledToast: "Generation cancelled.",

    // Studio Player
    playerTitle: "🎬 Film Player & Preview",
    bgmLabel: "Soundtrack (e.g. from tA-MusicMaker):",
    bgmPlaceholder: "Path to a .mp3 / .wav / .flac track...",
    btnReStitch: "Remix & Export",

    // Models Tab
    modelsTitle: "MiniMax H3 Models & Storage Location",
    btnCheckNow: "Check Status Again",
    btnOpenDownloadDialog: "Open Download Dialog",
    extensionsTitle: "🔌 ComfyUI Extensions & Nodes",
    extensionsSubtitle: "Essential custom node packs for video and audio processing:",
    installedBadge: "Installed ✅",
    missingBadge: "Not Installed ❌",
    btnInstallNode: "📥 Install in Background",
    installingNode: "⏳ Installing Git repo...",
    btnRestartComfy: "🔄 Restart ComfyUI",
    restartingComfy: "⏳ Restarting ComfyUI...",
    restartComfyNotice: "After installing new custom nodes, please click \"Restart ComfyUI\" in the top bar.",
    restartingComfySuccess: "ComfyUI successfully restarted! ✅",
    restartingComfyManualNotice: "Automatic restart unavailable. Please restart ComfyUI manually (close & reopen window).",
    folderOpened: "Folder opened:",
    errorOpeningFolder: "Error opening folder:",
    animaticOfflineNotice: "ComfyUI offline — generating Animatic Preview...",
    renderFailed: "Render failed:",
    extensionInstalled: "Extension successfully installed! Please restart ComfyUI.",
    extensionInstallError: "Installation error:",
    renderJobActiveError: "Another render job is currently running! Please wait or cancel it.",
    comfyOfflineError: "ComfyUI is not reachable at http://127.0.0.1:8188. Please start ComfyUI or choose Animatic Preview.",
    noScenesError: "No scenes found in the storyboard.",
    portraitRequiredError: "Please upload a portrait image (reference frame) first.",
    audioRequiredError: "Please upload an audio file (.mp3, .wav, .flac) first.",
    autoFixDirectorTitle: "Setting up Video Extension...",
    autoFixDirectorSuccess: "MiniMax H3 Director was automatically set up for you! ✅",
    directorNeedsRestartPrompt: "Extension installed! Please restart ComfyUI once (close & reopen window) to activate nodes.",
    directorMissingErrorPrompt: "ComfyUI extension 'ComfyUI-MiniMaxH3-Director' is missing. Please configure your ComfyUI path in Settings (⚙️) or install it into custom_nodes.",

    // Model Pre-Flight Dialog
    modelModalTitle: "Check Required AI Models",
    modelModalIntro: "The following model weights are required for MiniMax H3 video generation:",
    targetFolderLabel: "Target Models Directory (ComfyUI / Local):",
    btnBrowse: "📂 Browse...",
    modelsTip: "Tip: Usually the models folder of your ComfyUI installation (e.g. D:\\ComfyUI\\models or C:\\ComfyUI\\models)",
    modelSizeLabel: "Estimated Download & Storage size:",
    freeDiskLabel: "Available storage on target drive:",
    diskOk: "Sufficient free space ✅",
    diskWarning: "Warning: Low disk space on target drive!",
    btnDownloadNow: "Download Now",
    btnCancel: "Cancel",
    downloadInProgress: "Downloading models...",
    speed: "Speed",
    remainingTime: "Remaining",
    allModelsReady: "All required models are present and ready to render!",
    modelsPresentNotice: "All checkpoints are available in:",
    missingModelsNotice: "⚠️ Missing models ({missing} of {total})",

    // Settings Modal
    settingsTitle: "Settings",
    settingsInitialNoticeTitle: "👋 Welcome to thomo.ART VideoMaker!",
    settingsInitialNoticeText: "Please configure your ComfyUI installation or models and output folders first. AI models will only be checked or downloaded after you set your preferred directories.",
    cfgTheme: "Theme / Appearance",
    themeDark: "Dark (Dark Studio)",
    themeLight: "Light (Light Studio)",
    cfgLang: "Language / Sprache",
    cfgComfyUrl: "ComfyUI Server URL",
    cfgComfyDir: "ComfyUI Base Directory (optional)",
    cfgOutputDir: "Video Output Directory (e.g. F:\\Outputs\\... or D:\\...)",
    outputDirHint: "Directory where rendered scenes and finished films will be saved.",
    btnOpenOutputFolder: "Open Output Folder",
    cfgModelsDir: "Models Directory (e.g. D:\\ComfyUI\\models or C:\\ComfyUI\\models)",
    modelsDirHint: "Where MiniMax H3 checkpoints are stored and loaded.",
    cfgSave: "Save & Apply",
    cancel: "Cancel",
    cfgLlmProvider: "AI Storyboard Assistant (LLM Engine)",
    cfgOllamaUrl: "Ollama Server URL & Model",
    btnTestLlm: "Test Connection",
    cfgGeminiKey: "Gemini API Key & Model (Optional)",
    cfgTeaCacheLabel: "⚡ TeaCache Acceleration (1.5x-2x faster diffusion if node installed)",
    cfgSubtitlesLabel: "🗣️ Automatic .srt subtitle generation from audio transcription",
    lipsyncSrtLabel: "Generate subtitles / lyrics (.srt)",
    creditsTitle: "Copyright & Credits",
    creditsText: "",
    copyrightNotice: "© 2026 thomo.ART • VideoMaker",

    // Missing HTML / UI keys
    morphEngineBadge: "✨ AnimateDiff-Style H3 LoRA",
    startFrameOpt: "Start Frame (Optional)",
    endFrameOpt: "End Frame (Optional)",
    dropOrPickImage: "+ Drop or Pick Image",
    promptVisualLabel: "Prompt / Visual Description:",
    durationSecLabel: "Duration (Seconds):",
    progressRenderingScenes: "Rendering Scenes...",
    progressGeneratingClip: "Generating Clip...",
    progressGeneratingMorph: "Generating Morph Clip...",
    progressGeneratingLong: "Generating Long Clip...",
    progressRenderingLipsync: "Rendering Lipsync Video...",
    quickAudioVolumeDefault: "🔊 Volume: 100%",
    longAudioVolumeDefault: "🔊 Volume: 100%",
    bgmVolumeDefault: "🔊 Music Volume: 25%",
    btnImageToPrompt: "✨ Image→Prompt",
    btnBrowseImage: "📂 Browse",
    btnBrowseImageTip: "Select image file from disk",
    videoTitleTip: "Video title / filename for the exported movie",
    saveProjectTip: "Save project to file",
    loadProjectTip: "Load project from file",
    resetDefaultScenesTip: "Restore demo scenes",
    clearAllScenesTip: "Clear all scenes and leave one empty scene",
    btnCancelRenderTip: "Cancel",
    clearQuickAudioTip: "Reset to Auto-Sound",
    clearLongAudioTip: "Remove audio",
    removeBgmTip: "Remove",
    analyzeStartImageTip: "Analyze start image with VLM/Gemini and use as video prompt",
    genStartImageTip: "Generate start image with MiniMax H3 Image",
    genPortraitImageTip: "Generate portrait with MiniMax H3 Image",
    tierMinimaxH3: "MiniMax H3 Video (FL2VA / FastH3)",
    tierMorphLora: "🌀 Morph & Transform LoRA (AnimateDiff Style)",
    tierRelayVsr: "✨ RelayVSR AI 2x Upscaler (480p → 1080p)",
    tierH3DPremium: "💎 H3 D-Premium Upscaler & Refiner (2K Two-Pass)",
    tierMinimaxH3Image: "MiniMax H3 Image (Start Frame / Multi-Ref)",
    tierWan22: "Wan 2.2 (TI2V 5B / 14B MoE / LightX2V)",
    tierWan21: "Wan 2.1 (Legacy / InfiniteTalk)",
    detectingModels: "Detecting models...",
    detectingExtensions: "Detecting extensions...",
    detectingHardware: "Detecting hardware...",
    downloading: "Downloading...",
    initializing: "Initializing...",
    alertDefaultTitle: "Notification",
    alertDefaultMsg: "Message text here...",
    confirmDefaultTitle: "Confirmation",
    confirmDefaultMsg: "Are you sure?",
    toastClose: "Close",
    stopBtn: "Stop",
    startingStatus: "Starting...",
    aiDiffusionProgress: "AI Diffusion (ComfyUI)...",
    animaticProgress: "Generating Animatic Preview...",
    sceneAnalyzeTip: "Analyze start image and suggest prompt",
    sceneGenTip: "Generate start image with MiniMax H3 Image",
    projectSaveError: "Error saving project: ",
    invalidProjectFormat: "Invalid project format",
    downloadStartError: "Could not start download",
    modelDownloadedToast: "{model} downloaded!",
    downloadFailedToast: "Download failed: ",
    connectionError: "Connection error: ",
    imageUploadFailed: "Image upload failed: ",
    dropUploadFailed: "Drop upload failed: ",
    imageAnalysisFailed: "Image analysis failed",
    renderNetworkError: "Render network error: ",
    renderStartError: "Could not start render: ",
    renderingError: "Rendering error: ",
    renderRequestFailed: "Render request failed: ",
    stitchSuccess: "Film stitched successfully!",
    stitchFailed: "Stitch failed: ",
    stitchNetworkError: "Stitch network error: ",
    quickPromptRequired: "Please enter a prompt for the quick clip.",
    quickRenderFailed: "Quick clip render failed: ",
    quickRenderError: "Quick clip error: ",
    audioUploadFailed: "Audio upload failed: ",
    longRenderFailed: "Long clip render failed: ",
    longRenderError: "Long clip error: ",
    invalidAudioDrop: "Please drop a valid audio file (.mp3, .wav, .flac).",
    transcriptionFailed: "Transcription failed",
    transcriptionError: "Transcription error: ",
    bgmUploadFailed: "BGM upload failed: ",
    lipsyncStartFailed: "Lipsync start failed",
    lipsyncError: "Lipsync Error: ",
    lipsyncRequestError: "Lipsync request error: ",
    morphLoraMissing: "Morph LoRA missing — opening download dialog.",
    morphClipFailed: "Morph clip failed: ",
    morphClipError: "Morph clip error: ",
    imageAdoptFailed: "Could not adopt image.",
    imageTransferError: "Image transfer error: ",
  },
  de: {
    // Header & Brand
    edition: "",
    connecting: "Verbinde mit ComfyUI...",
    comfyConnected: "ComfyUI verbunden",
    comfyDisconnected: "ComfyUI offline (Bereit)",
    settings: "Einstellungen",
    modelsTab: "Modelle & Status",

    // Hardware & Profil
    profileEco: "Eco (8 GB VRAM)",
    profileBalanced: "Balanced (12–16 GB)",
    profileUltra: "Ultra (24 GB+)",
    vramDetected: "GPU: {gpu} • VRAM: {vram} GB",
    ecoNotice: "8 GB VRAM erkannt: Optimiert auf 480p/512p mit Auto-Upscaling auf 1080p zur Vermeidung von Speichermangel.",
    gpuOptimalNotice: "Erkannte Hardware: {gpu} ({vram} GB VRAM) • Optimal für MiniMax H3 ✅",

    // Modes
    mode: "Modus",
    modeDirector: "🎬 Storyboard Regie",
    modeQuick: "⚡ Quick Clip",
    modeLongClip: "🎵 Long Clip",
    modeLipsync: "🗣️ Lipsync & Avatar",

    // Left Column Settings
    profileAndVram: "Profil & VRAM:",
    resolution: "Auflösung & Format",
    optgroupLandscape: "Querformat (16:9)",
    optgroupPortrait: "Hochformat (9:16 - Shorts / Reels / TikTok)",
    optgroupSquare: "Quadratisch (1:1)",
    resEco480: "480p Breitbild (854×480) [Empfohlen für 8 GB]",
    res544: "544p Breitbild (960×544) [OBVPM-Sweet-Spot]",
    res720: "720p HD (1280×720) [Standard]",
    res1080: "1080p Full HD (1920×1080) [Empfohlen für RTX 3090 / 24 GB]",
    resPortrait480: "480p Hochkant (480×854) [Empfohlen für 8 GB]",
    resPortrait544: "544p Hochkant (544×960) [OBVPM-Sweet-Spot]",
    resPortrait720: "720p HD Hochkant (720×1280) [Standard]",
    resPortrait1080: "1080p Full HD Hochkant (1080×1920) [Empfohlen für RTX 3090 / 24 GB]",
    resSquare512: "512×512 Quadratisch [Empfohlen für 8 GB]",
    fps: "Bildwiederholrate (FPS)",
    fps16: "16 FPS (Schnell & Flüssig)",
    fps24: "24 FPS (Cinematic Standard)",
    fps30: "30 FPS (Flüssig)",
    autoUpscale1080: "Fertigen Film automatisch auf 1080p+ upscalen",
    seeds: "Zufalls-Samen (Seeds)",
    videoSeed: "Video Seed",
    randomize: "Zufällig",
    vramOptimizationTitle: "💡 VRAM Optimierung",

    // Tabs
    tabStoryboard: "Storyboard",
    tabQuick: "Quick",
    tabLongClip: "Long",
    tabLipsync: "Lipsync",
    tabMorph: "Morph",
    tabRefpacks: "RefPacks",
    tabPlayer: "Player",
    tabModels: "Modelle",
    tabStoryboardTip: "Regie & Storyboard",
    tabQuickTip: "Quick Clip (5–15 Sek.)",
    tabLongClipTip: "Long Clip (kontinuierlich mit Audio-Sync)",
    tabLipsyncTip: "Lipsync Studio",
    tabMorphTip: "Morph & Transform",
    tabRefpacksTip: "RefPacks verwalten & erstellen",
    tabPlayerTip: "Studio Player & Schnitt",
    refpacksManagerTitle: "RefPacks Studio",
    refpacksRefreshBtn: "Aktualisieren",

    // Storyboard
    storyboardTitle: "Szenen-Ablauf & Regieplan",
    storyboardFilmTitleLabel: "🎬 Filmtitel (.mp4):",
    storyboardMusicStyleLabel: "🎵 Filmmusik-Stil / Atmosphäre (H3):",
    storyboardAudioModeTip: "Wählen, ob MiniMax H3 nativen Ton erzeugt oder die Tonspur komplett entfernt (Stumm)",
    storyboardMusicStylePlaceholder: "z. B. Sanfte Akustikgitarre, warme Streicher, 80 bpm, filmisch-emotional (rein instrumental, ohne Gesang)...",
    sceneDialoguePlaceholder: "Gesprochener Dialog <d>...</d> in dieser Szene (optional)...",
    sceneSubjectPlaceholder: "Charaktername (<Subject 1>)...",
    aiAssistantTitle: "✨ KI-Drehbuch Assistent",
    aiScenesCount: "Szenen:",
    aiIdeaPlaceholder: "Beschreibe die Story oder Video-Idee (z. B. 'Eine Cyberpunk-Verfolgungsjagd durch nächtliche Straßen mit schwebenden Autos')...",
    generateStoryboard: "Szenen automatisch entwerfen",
    drafting: "Entwerfe...",
    addScene: "Szene",
    addSceneTip: "Neue Szene zum Storyboard hinzufügen",
    saveProject: "Speichern",
    loadProject: "Laden",
    projectSavedToast: "Projektdatei erfolgreich gespeichert!",
    projectLoadedToast: "Projekt erfolgreich geladen!",
    projectLoadError: "Fehler beim Laden der Projektdatei: ",
    resetDefaultScenes: "Standard",
    clearAllScenes: "Leeren",
    emptyStoryboardHint: "Keine Szenen im Storyboard. Klicke auf '+ Szene', 'Standard' oder füge Clips aus dem Lipsync Studio hinzu.",
    stitchAll: "Export",
    stitchAllTip: "Alle Szenen zusammenfügen (Film exportieren)",
    btnAnimaticPreview: "Animatic",
    btnAnimaticPreviewTip: "Animatic-Vorschau (Schnell)",
    renderAll: "✨ Storyboard KI-Rendern (ComfyUI)",
    renderScene: "Szene rendern",
    btnRenderScene: "🎬 Szene Rendern",
    sceneRendered: "Szene erfolgreich gerendert!",
    fromPrevLabel: "Nahtlos anschließen (Kontinuität von vorheriger Szene)",
    firstFrameLabel: "Startbild (Optional - leer für Text-zu-Video):",
    lastFrameLabel: "Endbild (Optional):",
    dropImagePrompt: "+ Bild ablegen oder wählen (Optional)",
    quickFramesHint: "💡 Text-to-Video: Bild-Slots einfach leer lassen, um rein aus dem Text-Prompt zu generieren. Mit Startbild wird das Bild animiert (Bild-zu-Video).",
    quickFramesRefHint: "🧍 Reference-to-Video (Ref2V): Bilder (z. B. Character Sheets) werden NICHT als Startbild angezeigt, sondern halten Figur/Stil per MiniMaxH3ReferenceToVideo konsistent (ohne RefPacks). Tipp: Im Prompt als <Picture 1> (und optional <Picture 2>) ansprechen.",
    sceneFramesHint: "💡 Leer lassen für reines Text-to-Video. Bilder hinzufügen für Bild-zu-Video (FL2VA-Führung).",
    sceneFramesRefHint: "🧍 Referenz-Modus (Ref2V): Der Director übergibt die Bilder als Identitäts-/Stil-Referenz (<Picture 1> / <Picture 2>) statt als erstes Einzelbild — ideal für Character Sheets.",
    imageModeLabel: "Bildmodus:",
    imageModeFirstFrame: "🎬 Start- / Endbild (I2V)",
    imageModeReference: "🧍 Charakter- / Motiv-Referenz (Ref2V)",
    refImage1Label: "Referenz 1 (Charakter / Sheet):",
    refImage2Label: "Referenz 2 (Optional):",
    autoLinkedBadge: "🔗 Auto: Endframe der vorherigen Szene",
    sceneDuration: "Dauer (Sekunden)",
    scenePrompt: "Szenen-Prompt & Kameraführung",
    deleteScene: "Löschen",

    // Quick Clip
    quickClipTitle: "⚡ Quick Single-Shot Clip",
    videoTitleLabel: "Videotitel / Dateiname:",
    videoTitlePlaceholder: "z. B. Igel_Abenteuer (wird als Igel_Abenteuer.mp4 gespeichert)",
    elapsedTime: "Verstrichene Zeit:",
    renderCompletedIn: "Generierung abgeschlossen in {time}!",
    quickPromptLabel: "Prompt / Bildbeschreibung:",
    quickPromptPlaceholder: "Ein majestätischer Adler gleitet über alpine Bergseen im goldenen Abendlicht, photorealistisch, 8k...",
    quickDurationLabel: "Dauer (Sekunden):",
    quickAudioCheckbox: "🎵 Auto Sound (automatisch passend zum Video)",
    quickAudioHint: "Wählt vollautomatisch eine passende Klangatmosphäre anhand deines Prompts.",
    quickAudioAutoBadge: "✨ Auto-Szene Sound",
    btnSelectQuickAudio: "📂 Eigener Sound",
    btnPreviewAudioRange: "Vorhören",
    quickWaveformHint: "💡 Tipp: Mit der Maus auf die Wellenform klicken oder ziehen, um den Bereich zu verschieben.",
    quickAudioStartLabel: "⏱️ Audio-Startzeit:",
    btnSyncAudioPos: "⏱️ Aus Player übernehmen",
    quickAudioVolumePrefix: "🔊 Lautstärke: {vol}%",
    btnRenderQuick: "🚀 Quick Clip Rendern",

    // Long Clip
    longClipTitle: "🎵 Long Clip (MiniMax H3 Continuous Take)",
    longClipSubtitle: "Erstelle lange, flüssige KI-Videos (10–30+ Sek.) mit musik-synchroner Bewegung und Turbo-Sampling.",
    longClipEngineBadge: "✨ MiniMax H3 Ref2Vid • Turbo",
    longFramesHint: "💡 Startbild definiert den Anfang des Takes. Mit optionalem Endbild interpoliert MiniMax die Bewegung kontinuierlich bis zum Zielbild.",
    longTitlePlaceholder: "Titel des Videos (z. B. Cyberpunk Dance Video)",
    longPromptLabel: "Prompt & Szenen-Beschreibung",
    longPromptPlaceholder: "Beschreibe Bewegung, Kamera und Atmosphäre (z. B. High energy dance performance auf Neon-Bühne, dynamische Kamerafahrten)...",
    longDurationLabel: "Dauer des Videos (Sekunden):",
    longAudioHeading: "🎵 Audio-Track & Musik-Synchronisation",
    longAudioHint: "Lade einen Song oder Beat (MP3, WAV, FLAC) hoch. Das Video wird synchron zur Musik generiert.",
    longChipsLabel: "Quick-Chips:",
    longTokenHintTip: "Nutze @ref1 / <Picture 1> für das Startbild und das Dialogfeld für <d>...</d>",
    longAudioModeLabel: "Audio-Modus",
    longAudioModeNative: "🎙️ Nativer H3-Ton / Dialog",
    longAudioModeReference: "🎵 Audio als Sync / Referenz",
    longAudioModeBgm: "🎶 Hintergrundmusik (Post-Mix)",
    longAudioModeMute: "🔇 Stumm / ohne Audio",
    longDialoguePlaceholder: "Gesprochener Dialog <d>...</d> in diesem Take (optional)...",
    longAudioModeHintNative: "Kein Upload nötig. MiniMax H3 erzeugt Dialog, Ambience und SFX nativ aus Prompt und Dialogfeld.",
    longAudioModeHintReference: "Lade einen Song oder Beat (MP3, WAV, FLAC) hoch. Der Track geht als Sync-Referenz in MiniMax H3 Reference-to-Video.",
    longAudioModeHintBgm: "Lade einen Track (MP3, WAV, FLAC) hoch. Er geht NICHT in H3, sondern wird erst nach dem Render per FFmpeg untergelegt.",
    longAudioModeHintMute: "Ein eventuell erzeugter Audiostream wird nach dem Render per FFmpeg entfernt (stummes MP4).",
    helpBtnTitle: "Hilfe zu diesem Bereich ein-/ausblenden",
    longAudioDialogueLabel: "Audio-Modus & Dialog",
    longHelpPromptHtml: "<p><strong>Prompt &amp; Quick-Chips</strong></p><ul><li>Beschreibe Bewegung, Kamerafahrt, Stimmung und Licht für deinen durchgehenden Take.</li><li><strong>Quick-Chips:</strong> Ein Klick hängt typische Kamera- oder Licht-Anweisungen direkt an (ohne Duplikate).</li><li><strong>Referenz-Tokens:</strong> Mit <code>@ref1</code> bzw. <code>&lt;Picture 1&gt;</code> beziehst du dich auf das Startbild (und mit <code>&lt;Picture 2&gt;</code> auf das optionale End-/Zweitbild).</li></ul>",
    longHelpDialogueHtml: "<p><strong>Audio-Modus, Dialog &amp; Sprache</strong></p><ul><li><strong>🎙️ Nativer H3-Ton / Dialog:</strong> Kein Upload nötig. MiniMax H3 erzeugt Sprache, Ambience und SFX direkt aus Prompt und Dialogfeld.</li><li><strong>🎵 Audio als Sync / Referenz:</strong> Übergibt den hochgeladenen Track an <code>MiniMaxH3ReferenceToVideo</code>, damit Bewegung und Rhythmus zur Musik passen.</li><li><strong>🎶 Hintergrundmusik (Post-Mix):</strong> Geht <em>nicht</em> in H3, sondern wird erst nach dem Render per FFmpeg mit Startzeit &amp; Lautstärke untergelegt.</li><li><strong>🔇 Stumm / ohne Audio:</strong> Entfernt nach dem Render einen eventuellen Audiostream per FFmpeg (stummes MP4).</li><li><strong>Dialog-Feld:</strong> Optionaler gesprochener Text wird automatisch in geschützte <code>&lt;d&gt;[Sprache] ...&lt;/d&gt;</code>-Tags verpackt – keine manuelle Syntax nötig.</li></ul>",
    longHelpAudioHtml: "<p><strong>Audio-Track &amp; Musik-Synchronisation</strong></p><ul><li>Wird nur bei <strong>Audio als Sync / Referenz</strong> und <strong>Hintergrundmusik (Post-Mix)</strong> benötigt.</li><li>Auf die Wellenform klicken oder ziehen, um den exakten Startbereich passend zur Clip-Länge zu wählen.</li><li>Die Lautstärke wird vor dem Rendern auf den zugeschnittenen Ausschnitt angewendet.</li></ul>",
    longFramesSectionLabel: "Start- / Endbild & Bildmodus",
    longHelpFramesHtml: "<p><strong>Start- / Endbild &amp; Bildmodus</strong></p><ul><li><strong>Startbild (<code>&lt;Picture 1&gt;</code>):</strong> Optional — leer lassen für reines Text-to-Video.</li><li><strong>Endbild (<code>&lt;Picture 2&gt;</code>):</strong> Optionales Zielbild für fließende Interpolation (bei I2V) oder zusätzliche visuelle Referenz (bei Ref2V).</li><li><strong>Bildmodus — I2V:</strong> Nutzt das Bild direkt als erstes (und optional letztes) Einzelbild.</li><li><strong>Bildmodus — Ref2V:</strong> Nutzt das Bild unbeschnitten als Charakter-/Motiv-Referenz über <code>MiniMaxH3ReferenceToVideo</code> (ideal für Character Sheets).</li><li><strong>Bild→Prompt / H3 Image:</strong> Analysiert das Startbild per LLM oder generiert direkt ein neues Startbild.</li></ul>",
    longHelpDurationHtml: "<p><strong>Video-Dauer (Sekunden)</strong></p><ul><li>Legt die Ziellänge des durchgehenden Takes fest (5–60s; Schnellwahl für 10s, 15s, 20s, 30s).</li><li>Längere Clips brauchen mehr VRAM und Renderzeit. Zum Testen von Prompt und Bewegung empfiehlt sich der Start mit 10–15s.</li></ul>",
    longRefPacksHeading: "🧩 RefPacks (Optional — Charakter, Outfit, Style)",
    sbRefPacksHeading: "🧩 RefPacks (Projektweit — Charakter, Outfit, Style)",
    sbHelpRefPacksHtml: "<p><strong>Projektweite RefPacks (Storyboard Director)</strong></p><ul><li>Lade gespeicherte <code>.safetensors</code>-Referenzen (z. B. mehrere Charaktere, Outfits, Styles) einmal zentral für das gesamte Storyboard.</li><li>Klicke direkt unter dem Prompt einer Szene auf einen <code>&lt;Character n&gt;</code>-Chip, um das Tag an der Cursorposition einzufügen.</li><li>Wenn aktiv, werden die RefPacks beim <strong>Einzelszenen-Render</strong>, beim <strong>kompletten Storyboard-Render</strong> (rendert jede Szene einzeln mit RefPacks und fügt sie zusammen) sowie in der <strong>OBVPM-Latent-Kette</strong> übergeben.</li><li>Solange <em>inaktiv</em>, läuft unverändert der Standard-<code>NGH3Director</code>-Storyboard-Workflow.</li></ul>",
    longHelpRefPacksHtml: "<p><strong>RefPacks (Optionale wiederverwendbare Referenzen)</strong></p><ul><li>Gespeicherte <code>.safetensors</code>-Referenzen, um denselben <strong>Charakter</strong>, dasselbe <strong>Outfit</strong> oder einen <strong>Style</strong> über mehrere Clips hinweg ohne erneuten Bild-Upload wiederzuverwenden.</li><li><strong>Aus Startbild erstellen:</strong> Namen eingeben und das aktuelle Startbild als neues RefPack speichern.</li><li><strong>+ Hinzufügen:</strong> Gespeichertes Pack wählen und Rolle zuweisen (z. B. <code>Character</code>, <code>Outfit</code>, <code>Style</code>).</li><li>Komplett optional — solange <em>inaktiv</em>, läuft der Standard-Workflow. Benötigt die optionalen ComfyUI-Custom-Nodes <code>BExplains_RefPacks</code> und <code>BExplains_H3_RefPacks</code>.</li></ul>",
    quickAudioModeAuto: "✨ Auto Sound (Soundscape)",
    quickAudioModeHintAuto: "Wählt vollautomatisch eine passende Klangatmosphäre anhand deines Prompts und mischt sie per FFmpeg unter.",
    quickAudioModeHintBgm: "Lade einen Track (MP3, WAV, FLAC) hoch. Er wird nach dem Render per FFmpeg mit Startzeit &amp; Lautstärke untergelegt.",
    quickHelpFramesHtml: "<p><strong>Start- / Endbild &amp; Bildmodus</strong></p><ul><li><strong>Startbild (<code>&lt;Picture 1&gt;</code>):</strong> Optional — leer lassen für reines Text-to-Video.</li><li><strong>Endbild (<code>&lt;Picture 2&gt;</code>):</strong> Optionales Zielbild für fließende Interpolation (bei I2V) oder zusätzliche visuelle Referenz (bei Ref2V).</li><li><strong>Bildmodus — I2V:</strong> Nutzt das Bild direkt als erstes (und optional letztes) Einzelbild.</li><li><strong>Bildmodus — Ref2V:</strong> Nutzt das Bild unbeschnitten als Charakter-/Motiv-Referenz über <code>MiniMaxH3ReferenceToVideo</code> (ideal für Character Sheets).</li></ul>",
    quickHelpDialogueHtml: "<p><strong>Audio-Modus, Dialog &amp; Sprache</strong></p><ul><li><strong>🎙️ Nativer H3-Ton / Dialog:</strong> Kein Upload nötig. MiniMax H3 erzeugt Sprache, Ambience und SFX direkt aus Prompt und Dialogfeld.</li><li><strong>🎵 Audio als Sync / Referenz:</strong> Übergibt den hochgeladenen Track über den sicheren Long-Clip-Pfad an <code>MiniMaxH3ReferenceToVideo</code>, damit Bewegung und Rhythmus zur Musik passen.</li><li><strong>✨ Auto Sound (Soundscape):</strong> Wählt automatisch eine passende Klangatmosphäre anhand deines Prompts und mischt sie per FFmpeg unter.</li><li><strong>🎶 Hintergrundmusik (Post-Mix):</strong> Legt deinen hochgeladenen Track nach dem Render per FFmpeg mit Startzeit &amp; Lautstärke unter.</li><li><strong>🔇 Stumm / ohne Audio:</strong> Entfernt nach dem Render einen eventuellen Audiostream per FFmpeg (stummes MP4).</li><li><strong>Dialog-Feld:</strong> Optionaler gesprochener Text wird automatisch in geschützte <code>&lt;d&gt;[Sprache] ...&lt;/d&gt;</code>-Tags verpackt – keine manuelle Syntax nötig.</li></ul>",
    quickHelpDurationHtml: "<p><strong>Video-Dauer (Sekunden)</strong></p><ul><li>Legt die Länge deines Quick Clips fest (2–60s; Schnellwahl für 3s, 5s, 8s, 10s).</li><li>Kürzere Clips (3–5s) rendern am schnellsten und eignen sich super zum Testen von Prompts oder als Storyboard-Shots.</li></ul>",
    quickHelpAudioHtml: "<p><strong>Audio-Track &amp; Musik-Synchronisation</strong></p><ul><li>Ein eigener Upload wird bei <strong>Audio als Sync / Referenz</strong> und <strong>Hintergrundmusik (Post-Mix)</strong> benötigt.</li><li>Auf die Wellenform klicken oder ziehen, um den exakten Startbereich passend zur Clip-Länge zu wählen.</li><li>Die Lautstärke wird vor dem Rendern auf den gewählten Ausschnitt angewendet.</li></ul>",
    sbScenesSectionLabel: "Szenen-Karten & Optionen",
    sbHelpAssistantHtml: "<p><strong>KI-Storyboard-Assistent</strong></p><ul><li>Gib eine kurze Film- oder Videoidee ein und wähle die gewünschte Szenenanzahl (<code>3</code>, <code>5</code>, <code>8</code> oder <code>12</code>).</li><li><strong>Szenen automatisch entwerfen:</strong> Nutzt deine konfigurierte LLM-Engine (z. B. lokales Ollama / OpenRouter), um Szenentitel, visuelle Prompts, Kamera-Presets und Anschlüsse automatisch zu erstellen.</li><li>Alle entworfenen Szenen lassen sich anschließend frei bearbeiten, ergänzen oder löschen.</li></ul>",
    sbHelpControlsHtml: "<p><strong>Szenen-Ablauf &amp; Steuerleiste</strong></p><ul><li><strong>Videotitel:</strong> Dateiname für den exportierten Gesamtfilm.</li><li><strong>Projekt speichern / laden:</strong> Exportiert oder lädt das komplette Storyboard (Szenen, Prompts, Musikstil, Bilder) als <code>.json</code> / <code>.tav</code>-Datei.</li><li><strong>+ Neue Szene / Standard / Alle leeren:</strong> Leere Szene anfügen, Demo-Szenen wiederherstellen oder das Storyboard komplett leeren.</li><li><strong>Animatic-Vorschau:</strong> Baut schnell eine grobe Vorschau aus vorhandenen Bildern/Clips (funktioniert auch wenn ComfyUI offline ist).</li><li><strong>Alle zusammenfügen (Stitch):</strong> Fügt alle bereits gerenderten Szenen per FFmpeg zu einem Gesamtfilm zusammen — ohne Neu-Rendering.</li><li><strong>Storyboard KI-Rendern:</strong> Rendert alle Szenen nacheinander über ComfyUI (MiniMax H3) und schneidet den fertigen Film zusammen.</li></ul>",
    sbHelpMusicStyleHtml: "<p><strong>Filmmusik-Stil / Atmosphäre (H3)</strong></p><ul><li>Globaler Soundtrack-Hinweis für MiniMax H3, damit Musik und Klangatmosphäre über alle Szenen hinweg zusammenpassen.</li><li>Beschreibe Instrumente, Tempo (z. B. <code>80 bpm</code>) und Stimmung (z. B. <em>sanfte Akustikgitarre, warme Streicher, filmisch-emotional</em>).</li><li>Am besten rein instrumental halten — gesprochener Text gehört in das <strong>Dialog</strong>-Feld der jeweiligen Szene.</li><li><strong>Unterschied zu Master-Audio:</strong> Dieses Feld beschreibt nur den von H3 erzeugten Klang. Für eine vorhandene MP3/WAV-Datei nutze die Karte <strong>Master-Audio</strong> darunter.</li></ul>",
    sbHelpMasterAudioHtml: "<p><strong>Master-Audio (Multi-Szene-Lipsync / Musikvideo)</strong></p><ul><li>Lade einen durchgehenden Song oder eine Sprachaufnahme (MP3, WAV, FLAC, OGG, M4A) hoch, die über mehrere Szenen hinweg laufen soll.</li><li><strong>Auto-Slicing:</strong> Beim Rendern wird die Datei automatisch per FFmpeg pro Szene passend zugeschnitten (inkl. Overlap-Offset), damit die Lippenbewegung exakt zur jeweiligen Stelle passt.</li><li><strong>Start (s):</strong> Startpunkt in Sekunden innerhalb der Master-Audiodatei.</li><li><strong>Nach dem Rendern Original-Audio als Filmton setzen (ersetzt Szenen-Ton):</strong> Hängt <strong>NICHTS</strong> hinten an den Film an! Nach dem Rendern aller Szenen legt FFmpeg die saubere Original-Audiodatei über die gesamte Filmlänge und <strong>ersetzt</strong> den generierten Ton der Einzelszenen. Für Musikvideos / durchgängiges Lipsync <strong>aktiv lassen</strong>. Wenn du hingegen gesprochenen Dialog pro Szene behalten willst, den Haken <strong>entfernen</strong> (oder Master-Audio leer lassen).</li><li><strong>Szenen-Audio-Override:</strong> Im OBVPM-Modus wird die Ersetzung nach dem Rendern automatisch übersprungen, sobald mindestens eine Szene ein eigenes Szenen-Audio hat, damit einzelne Takes erhalten bleiben.</li><li><strong>Vocals isolieren (Lipsync-Guide):</strong> Isoliert den Gesang/die Stimme via ComfyUI (MelBandRoFormer / Demucs) für klareres Lipsync während der Generierung; im fertigen Video bleibt der volle Master-Track.</li></ul>",
    sbHelpObvpmHtml: "<p><strong>Nahtlose Latent-Kette (OBVPM Timeline)</strong></p><ul><li>Optionaler Modus für flüssige, nahtlose Übergänge zwischen Storyboard-Szenen, indem der Latent-Kontext (<code>.mctx</code>) weitergegeben wird.</li><li><strong>Projekt:</strong> Ordner-/Projektname im ComfyUI-Output, in dem Quell-Clips und Latent-Kontext für Resume/Export gespeichert werden.</li><li><strong>Overlap (Frames):</strong> Überlappung zur vorherigen Szene (z. B. <code>39 fr ≈ 1,6 s</code> Overlap → <code>8 s</code> Render ergeben <code>~6,4 s</code> neues Material).</li><li><strong>Zufalls-Seed pro Szene:</strong> Variierende Seeds zwischen den Szenen verwenden.</li><li><strong>Szene-1-Bild in Extends wiederverwenden:</strong> Wenn deaktiviert, laufen Extend-Szenen ohne eigenes Bild rein über das <code>.mctx</code>-Latent weiter (verhindert Rücksprünge zum Szene-1-Bild).</li><li><strong>Netto-Dauer (Auto-Overlap):</strong> Behandelt Szenen-Dauern als netto neues Material und addiert den Overlap ab Szene 2 automatisch (z. B. <code>5 × 6 s → 30 s</code> Film).</li><li><strong>Fortsetzen (Resume) &amp; ab Szene:</strong> Setzt eine bestehende OBVPM-Kette ab einer bestimmten Szene fort, statt von vorn zu starten.</li><li><strong>Export / ↻:</strong> Exportiert die fertige Kette oder aktualisiert Status &amp; Projekte. Benötigt die optionalen OBVPM-ComfyUI-Custom-Nodes.</li></ul>",
    sbHelpScenesHtml: "<p><strong>Szenen-Karten &amp; Einzeloptionen</strong></p><ul><li><strong>Prompt:</strong> Bildinhalt, Handlung, Licht und Bewegung für genau diese Szene.</li><li><strong>Subjekt / Charakter:</strong> Optionaler Name zur Wiedererkennung der Hauptfigur (passend zu <code>&lt;Subject 1&gt;</code>).</li><li><strong>Dialog:</strong> Optionaler gesprochener Text — wird automatisch in geschützte H3-Dialog-Tags verpackt.</li><li><strong>Szenen-Audio (Lipsync):</strong> Optionale Audiodatei nur für diese Szene (überschreibt Master-Audio für diesen Shot).</li><li><strong>Kamera-Preset:</strong> Vordefinierte Kamerafahrt (z. B. Slow Push-In, Subtle Orbit, Over-the-Shoulder oder Custom).</li><li><strong>Bildmodus (I2V / Ref2V):</strong> Start-/Endbilder direkt als erstes/letztes Einzelbild nutzen (<code>I2V</code>) oder unbeschnitten als Charakter-/Motiv-Referenz (<code>Ref2V</code>).</li><li><strong>Bild-Slots (✨ / 🎨 H3):</strong> Bilder per Drag &amp; Drop oder Datei-Dialog wählen, Startbild per KI analysieren (✨) oder ein neues Startbild per H3 generieren (🎨).</li><li><strong>Nahtlos an vorherige Szene anknüpfen:</strong> Übernimmt automatisch das letzte Bild der vorherigen Szene als Startbild.</li><li><strong>Dauer / Rendern / Retake:</strong> Szenenlänge (2–60s) festlegen, eine einzelne Szene separat rendern oder einen vorhandenen Clip mit neuem Seed neu erzeugen (<strong>Retake</strong>).</li></ul>",
    btnSelectLongAudio: "📁 Audio-Track wählen",
    turboModeLabel: "Sampling / Steps",
    turboMode8Steps: "⚡ Turbo (8 Steps — LoRA)",
    turboModePddAcc: "⚡ Turbo (8 Steps — PDD Acc)",
    turboMode4Steps: "⚡ Turbo (4 Steps — Schnell)",
    turboModePikaFlex: "⚡ Pika H3 Flex (6 Steps — Optional)",
    h3ChunkFfnLabel: "H3 Chunk FeedForward (Peak-VRAM ↓)",
    h3FusedModLabel: "H3 Fused Modulation (Triton)",
    h3TemporalDesmearLabel: "H3 Temporal De-Smear v2 (Motion Blur ↓)",
    h3tpHeading: "🔁 H3 Two-Pass (Draft → Finalize / Redecode)",
    h3tpChecking: "Prüfe...",
    h3tpReady: "Bereit",
    h3tpReadyUpscaler: "Bereit · 3D Upscaler",
    h3tpOffline: "ComfyUI offline",
    h3tpMissingPrefix: "Fehlt:",
    h3tpProfileLabel: "Profil",
    h3ScProfileLabel: "Profil:",
    h3tpProjectDirLabel: "Projektordner:",
    h3tpProjectDirPlaceholder: "Standard Output-Ordner (optional)",
    h3tpEnabledTip: "Two-Pass aktivieren (deaktiviert den normalen Render-Button)",
    h3tpActiveHintHtml: "🔁 <b>Two-Pass aktiv:</b> Der normale Render-Button ist gesperrt und dient nur noch als Fortschrittsanzeige. Starte <b>Pass 1</b> über <b>Draft (Pass 1)</b> und danach <b>Pass 2</b> beim fertigen Draft.",
    h3tpScaleLabel: "Upscale (Pass 2)",
    h3tpScaleNone: "1.0× (nur Refine)",
    h3tpScaleNoUpscaler: "Kein Latent-Upscaler-Node",
    h3tpDenoiseLabel: "Denoise (Pass 2)",
    h3tpStepsLabel: "Steps (optional)",
    h3tpStepsPlaceholder: "Auto",
    h3tpCrfLabel: "Export-CRF",
    h3tpKeepDraftAudio: "Draft-Audio bei Finalize behalten",
    h3tpFastDraftLabel: "⚡ Fast-Draft (480p + Turbo)",
    h3tpFastDraftTip: "Überschreibt nur für Draft (Pass 1) automatisch auf 480p (passendes Seitenverhältnis) + Turbo, ohne die Sidebar umzustellen.",
    h3tpUseQuickPromptSeed: "Quick-Clip Prompt/Seed für Finalize nutzen",
    h3tpBtnDraft: "🧪 Draft (Pass 1)",
    h3tpBtnRefreshTip: "Draft-Liste aktualisieren",
    h3tpBtnCleanup: "🧹 Aufräumen",
    h3tpBtnCleanupTip: "Gespeicherte Drafts aufräumen",
    h3tpDeleteOutputs: "Videos beim Löschen mitentfernen",
    h3tpCleanupKeep5: "Neueste 5 behalten",
    h3tpCleanupAge7: "Älter als 7 Tage",
    h3tpCleanupAge30: "Älter als 30 Tage",
    h3tpCleanupAll: "Alle Drafts löschen",
    h3tpNoDrafts: "Noch keine gespeicherten Pass-1-Drafts.",
    h3tpBtnFinalize: "✨ Finalize",
    h3tpBtnRedecode: "◈ Redecode",
    h3tpBtnDeleteTip: "Draft & Latent löschen",
    h3tpConfirmDeleteTitle: "Two-Pass-Draft löschen",
    h3tpConfirmDeleteMsg: "Draft '{id}' inkl. gespeichertem Pass-1-Latent löschen?",
    h3tpConfirmCleanupTitle: "Latent-Speicher aufräumen",
    h3tpConfirmCleanupMsg: "Aufräumen ausführen ({mode})?",
    h3tpPromptOrImageRequired: "Bitte zuerst einen Prompt oder ein Startbild angeben.",
    h3tpHelpHtml: "<p><strong>MiniMax H3 Two-Pass-Workflow</strong></p><ul><li><strong>Draft (Pass 1):</strong> Sampelt einmal, speichert die <code>pass1.latent</code>-Datei lokal und exportiert ein schnelles Vorschau-MP4.</li><li><strong>Finalize (Pass 2):</strong> Lädt das gespeicherte Latent, skaliert optional hoch, verfeinert mit dem gewählten <code>Denoise</code> und exportiert mit deinem <code>CRF</code>.</li><li><strong>Redecode:</strong> Führt nur VAE-Decode + MP4-Export aus (z. B. feineres <code>CRF</code>) — <strong>ohne neues Sampling</strong>.</li><li><strong>Speicher:</strong> Einzelne Drafts löschen oder nach Anzahl/Alter aufräumen. Optional können die erzeugten Videos mitgelöscht werden.</li></ul>",
    retakeTitle: "✂️ Bereich neu rendern (MiniMax H3 Retake Stitch)",
    retakeBadge: "Opt-in • ComfyUI-MiniMaxH3-Director",
    retakeStartSec: "Start (Sek.)",
    retakeEndSec: "Ende (Sek.)",
    retakePromptLabel: "Retake-Prompt (für diesen Abschnitt)",
    retakePromptPlaceholder: "Was soll in diesem Abschnitt neu generiert werden?",
    retakeKeepAudio: "Original-Audio behalten",
    btnRunRetake: "🎬 Bereich neu rendern (Retake)",
    turboMode20Steps: "🎬 Standard (20 Steps — Qualität)",
    videoCrfLabel: "Video-Qualität (CRF)",
    videoCrfLabelTip: "H.264-Kompression: kleiner = schärfer & größere Datei, größer = stärker komprimiert",
    videoCrfSliderTip: "12–15: sehr scharf (hohe Bitrate) · 16: empfohlen · 19+: kleiner, weicher",
    h3ChunkFfnTip: "ComfyUI-sol-attn: Chunked MLP-Aktivierungen (spart Peak-VRAM, läuft ohne Triton)",
    h3FusedModTip: "ComfyUI-sol-attn: Fused AdaLN-Modulation (benötigt Triton-Runtime)",
    platoKeySelectTip: "Optional: Kleineren Text-Encoder (Qwen 3.5 / Gemma 4) per Plato's Key auf MiniMax H3 projizieren",
    platoKeyInstallNodes: "📥 Nodes installieren",
    platoKeyInstallNodesTip: "Optionale Node ComfyUI-H3-Text-Encoders installieren",
    platoKeyDownloadBtn: "⬇️ Keys laden",
    platoKeyDownloadTip: "Plato's Key .safetensors von Hugging Face herunterladen",
    colResizerTip: "Ziehen zum Ändern der Breite · Doppelklick zum Zurücksetzen",
    resFormatHelpTitle: "Auflösung & Format-Einstellungen",
    resFormatHelpHtml: "<p><strong>Auflösung &amp; Format</strong></p><ul><li><strong>Profil / VRAM:</strong> Presets passend zu deinem Grafikspeicher (Eco, Balanced, Ultra).</li><li><strong>Auflösung:</strong> Native Render-Auflösung in 16:9 Querformat, 9:16 Hochformat oder 1:1 Quadrat.</li><li><strong>Auto-Upscale:</strong> Optionales Post-Render-Upscale auf 1080p, 2K oder 4K per FFmpeg, RelayVSR oder SeedVR2.</li><li><strong>Film-LUT:</strong> Optionaler Farblook beim Export.</li><li><strong>Sampling / Steps:</strong> Wechsel zwischen schnellen Turbo-Modi (4–8 Steps) und 20-Step-Qualität.</li><li><strong>CRF:</strong> Kleiner = schärfer &amp; größere Datei (16 empfohlen).</li></ul>",
    modeMorph: "🌀 Morph & Transform",
    morphTitle: "🌀 Morph & Transformation",
    morphSubtitle: "Fließende, surreale Verwandlungen zwischen Start- und Zielbild (oder rein aus dem Prompt).",
    morphPromptPlaceholder: "z. B. Nahtlose surreale Morphing-Verwandlung, fließende Übergänge, traumartige Bewegung...",
    morphStrengthLabel: "Morph-LoRA Stärke",
    morphEndHoldLabel: "Endbild halten (Sek.)",
    btnRenderMorph: "🌀 Morph-Clip generieren",
    upscaleEngineLabel: "Upscale-Engine",
    upscaleFfmpeg: "⚡ FFmpeg Lanczos (Schnell)",
    upscaleRelayvsr: "✨ RelayVSR AI 2x (KI-HD)",
    upscaleSeedvr2: "💎 SeedVR2 AI (Diffusion 2K/4K)",
    upscaleTargetLabel: "Auto-Upscale (Zielauflösung)",
    upscaleTargetOff: "Aus (Render-Auflösung beibehalten)",
    upscaleTarget1080: "1080p Full HD (1920×1080 / 1080×1920)",
    upscaleTarget2k: "2K QHD / 1440p (2560×1440 / 1440×2560 — YouTube)",
    upscaleTarget4k: "4K UHD / 2160p (3840×2160 / 2160×3840)",
    postUpscaleTitle: "💎 KI Video-Upscaler (YouTube 2K / 4K)",
    postUpscaleHint: "1440p (2K) aktiviert YouTube VP9/AV1 High-Bitrate",
    btnRunPostUpscale: "✨ Video upscalen",
    filmLutLabel: "Film-LUT (Farblook)",
    filmLutNone: "Kein LUT (Original)",
    btnRenderLong: "🎵 Long Clip generieren",

    // Lipsync Studio
    lipsyncTitle: "🗣️ Lipsync & Avatar Studio",
    lipsyncSubtitle: "Animiere ein Porträt- oder Personenbild mit realistischen Lippenbewegungen synchron zu einer Audiodatei (.mp3, .wav, .flac) via MiniMax H3 + Wav2Vec2.",
    lipsyncEngineBadge: "MiniMax H3 + Wav2Vec2 + Demucs",
    lipsyncPortraitLabel: "Porträt / Personenbild (Erforderlich):",
    lipsyncSecondFrameLabel: "2. Pose / Endbild (Optional):",
    lipsyncAudioLabel: "Sprach- oder Gesangs-Audiodatei:",
    dropAudioPrompt: "🎵 + Audiodatei ablegen oder wählen (.mp3, .wav, .flac)",
    lipsyncStartSecLabel: "Audio-Start (s):",
    lipsyncDurationSecLabel: "Clip-Dauer (s):",
    lipsyncStrengthLabel: "Bildtreue:",
    lipsyncPromptLabel: "Visuelle Szene & Ausdrucks-Prompt:",
    lipsyncPromptPlaceholder: "z. B. Eine realistische Frau spricht oder singt ausdrucksstark in die Kamera, natürliche Lippenbewegung, sanfte Kopfbewegung, warmes Studiolicht...",
    lipsyncSubjectLabel: "Charakter / Subjekt (<Subject 1>):",
    lipsyncSubjectPlaceholder: "z. B. Elena (wird mit <Picture 1> verknüpft)",
    lipsyncDialogueLangLabel: "Gesprochene Sprache:",
    langOptGerman: "Deutsch ([German])",
    langOptEnglish: "Englisch ([English])",
    lipsyncDialogueLabel: "🗣️ Gesprochener Text / Dialog (<d>...</d> Tag):",
    lipsyncDialoguePlaceholder: "Gesprochenen Satz oder Liedtext hier eingeben — wird automatisch als <Subject 1> says: <d>[Language] ...</d> für präzise H3-Lippenbewegung formatiert...",
    btnTranscribeAudio: "🎙️ Text aus Audio erkennen",
    transcribingAudio: "⏳ Erkenne Sprache...",
    lipsyncCameraPresetLabel: "🎥 Kamera-Regie Preset (H3 Guide):",
    camPresetSteadyCloseup: "Ruhige Porträt-Einstellung (Steady Close-Up – Empfohlen)",
    camPresetSlowPushIn: "Langsamer Zoom auf das Gesicht (Slow Push-In)",
    camPresetSubtleOrbit: "Sanfter Halbkreis-Schwenk (Subtle Orbit)",
    camPresetSubtleTilt: "Sanfte Neigung (Subtle Vertical Tilt)",
    camPresetOverShoulder: "Dialog- / Halbtotale (Conversational Medium Shot)",
    camPresetDynamicStage: "Musikvideo / Performance-Dynamik (Rhythmic Stage)",
    camPresetCustom: "Eigene Kamera-Anweisung (Freitext)",
    lipsyncCutLabel: "Kamera- & Schnitt-Regie:",
    lipsyncCutPlaceholder: "z. B. Medium Close-Up Porträtaufnahme, geringe Tiefenschärfe, ruhige Kameraführung",
    lipsyncMusicStyleLabel: "🎵 Instrumentaler Musik-Stil / Atmosphäre (music_style – Optional):",
    lipsyncMusicStylePlaceholder: "z. B. Warmes Cello, sanftes Piano, 80 bpm (nur Instrumentierung & Stimmung, kein Gesang)...",
    lipsyncBgmLabel: "🎵 Optionale Hintergrundmusik (.mp3, .wav):",
    btnSelectBgm: "📂 Musik wählen",
    bgmVolumePrefix: "🔊 Musik-Lautstärke: {vol}%",
    lipsyncCaptionsLabel: "💬 Untertitel / Songtext ins Video einblenden",
    lipsyncLyricsTextLabel: "Songtext / Gesprochener Text (für Untertitel im Video):",
    lipsyncLyricsPlaceholder: "Gesprochenen Text oder Lyrics hier einfügen...",
    btnRenderLipsyncAi: "🚀 Lipsync-Video KI-Rendern (ComfyUI)",
    btnRenderLipsyncPreview: "🎬 Schnelle Audio-Vorschau (FFmpeg)",
    btnAddLipsyncToStoryboard: "➕ Zum Storyboard hinzufügen",
    btnAddClipToStoryboard: "➕ Zum Storyboard hinzufügen",
    btnCancelRender: "✕ Abbrechen",
    cancelConfirmTitle: "Generierung abbrechen?",
    cancelConfirm: "Möchtest du die laufende Generierung wirklich abbrechen?",
    btnConfirmCancel: "✕ Ja, abbrechen",
    btnKeepRunning: "Weiterlaufen lassen",
    cancelRequested: "Generierung wird abgebrochen...",
    cancelledToast: "Generierung wurde abgebrochen.",

    // Studio Player
    playerTitle: "🎬 Film-Player & Voransicht",
    bgmLabel: "Hintergrundmusik (z.B. aus tA-MusicMaker):",
    bgmPlaceholder: "Pfad zu einem .mp3 / .wav / .flac Song...",
    btnReStitch: "Neu Abmischen",

    // Models Tab
    modelsTitle: "MiniMax H3 Modelle & Speicherort",
    btnCheckNow: "Status neu prüfen",
    btnOpenDownloadDialog: "Download-Dialog öffnen",
    extensionsTitle: "🔌 ComfyUI Erweiterungen & Nodes",
    extensionsSubtitle: "Wichtige Custom-Node Pakete für Video- und Audioproduktion:",
    installedBadge: "Installiert ✅",
    missingBadge: "Nicht installiert ❌",
    btnInstallNode: "📥 Im Hintergrund installieren",
    installingNode: "⏳ Installiere Erweiterung...",
    btnRestartComfy: "🔄 ComfyUI neu starten",
    restartingComfy: "⏳ Starte ComfyUI neu...",
    restartComfyNotice: "Nach Installation neuer Custom Nodes bitte oben auf „ComfyUI neu starten“ klicken.",
    restartingComfySuccess: "ComfyUI erfolgreich neu gestartet! ✅",
    restartingComfyManualNotice: "Automatischer Neustart nicht möglich. Bitte ComfyUI kurz manuell neu starten.",
    folderOpened: "Ordner geöffnet:",
    errorOpeningFolder: "Fehler beim Öffnen des Ordners:",
    animaticOfflineNotice: "ComfyUI offline — erstelle Storyboard Animatic...",
    renderFailed: "Rendern fehlgeschlagen:",
    extensionInstalled: "Erweiterung erfolgreich installiert! Bitte ComfyUI neu starten.",
    extensionInstallError: "Installationsfehler:",
    renderJobActiveError: "Ein anderer Render-Job läuft bereits! Bitte warten oder abbrechen.",
    comfyOfflineError: "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188. Bitte starte ComfyUI oder wähle Animatic-Preview.",
    noScenesError: "Keine Szenen im Storyboard vorhanden.",
    portraitRequiredError: "Bitte zuerst ein Porträtbild (Referenzbild) hochladen.",
    audioRequiredError: "Bitte zuerst eine Audiodatei (.mp3, .wav, .flac) hochladen.",
    autoFixDirectorTitle: "Richte Video-Erweiterung ein...",
    autoFixDirectorSuccess: "MiniMax H3 Director wurde automatisch für dich eingerichtet! ✅",
    directorNeedsRestartPrompt: "Erweiterung installiert! Bitte ComfyUI kurz neu starten (Fenster schließen & öffnen), damit die Nodes aktiv werden.",
    directorMissingErrorPrompt: "Die ComfyUI-Erweiterung 'ComfyUI-MiniMaxH3-Director' fehlt. Bitte prüfe deinen ComfyUI-Pfad in den Einstellungen (⚙️) oder installiere sie in custom_nodes.",

    // Model Pre-Flight Dialog
    modelModalTitle: "Benötigte KI-Modelle überprüfen",
    modelModalIntro: "Für die Videogenerierung mit MiniMax H3 fehlen folgende Modelldateien auf Ihrem System:",
    targetFolderLabel: "Zielordner für Modelle (ComfyUI / Lokal):",
    btnBrowse: "📂 Durchsuchen...",
    modelsTip: "Tipp: Üblicherweise der models-Ordner Ihrer ComfyUI-Installation (z. B. D:\\ComfyUI\\models oder C:\\ComfyUI\\models)",
    modelSizeLabel: "Voraussichtlicher Download- & Speicherbedarf:",
    freeDiskLabel: "Verfügbarer Speicherplatz auf Ziellaufwerk:",
    diskOk: "Ausreichend Speicher frei ✅",
    diskWarning: "Warnung: Wenig freier Speicherplatz auf der Festplatte!",
    btnDownloadNow: "Jetzt herunterladen",
    btnCancel: "Abbrechen",
    downloadInProgress: "Lade Modelle herunter...",
    speed: "Geschwindigkeit",
    remainingTime: "Verbleibend",
    allModelsReady: "Alle benötigten Modelle sind installiert und einsatzbereit!",
    modelsPresentNotice: "Alle Checkpoints sind vorhanden in:",
    missingModelsNotice: "⚠️ Fehlende Modelle ({missing} von {total})",

    // Settings Modal
    settingsTitle: "Einstellungen",
    settingsInitialNoticeTitle: "👋 Willkommen bei thomo.ART VideoMaker!",
    settingsInitialNoticeText: "Bitte konfigurieren Sie zuerst die Pfade zu Ihrer ComfyUI-Installation oder dem gewünschten Modell- und Ausgabeordner. Erst danach werden benötigte KI-Modelle geprüft und bei Bedarf heruntergeladen.",
    cfgTheme: "Erscheinungsbild / Thema",
    themeDark: "Dunkel (Dark Studio)",
    themeLight: "Hell (Light Studio)",
    cfgLang: "Sprache (Language)",
    cfgComfyUrl: "ComfyUI Server URL",
    cfgComfyDir: "ComfyUI Basis-Pfad (optional)",
    cfgOutputDir: "Video-Ausgabeordner (z. B. F:\\Outputs\\... oder D:\\...)",
    outputDirHint: "Verzeichnis, in dem gerenderte Szenen und fertige Filme gespeichert werden.",
    btnOpenOutputFolder: "Ausgabeordner öffnen",
    cfgModelsDir: "Modell-Speicherort (z. B. D:\\ComfyUI\\models oder C:\\ComfyUI\\models)",
    modelsDirHint: "Hier werden die MiniMax H3 Checkpoints gesucht und abgelegt.",
    cfgSave: "Speichern & Übernehmen",
    cancel: "Abbrechen",
    cfgLlmProvider: "KI-Drehbuch Assistent (LLM Engine)",
    cfgOllamaUrl: "Ollama Server URL & Modell",
    btnTestLlm: "Verbindung testen",
    cfgGeminiKey: "Gemini API Key & Modell (optional)",
    cfgTeaCacheLabel: "⚡ TeaCache Beschleunigung (1.5x–2x Speedup bei Diffusion)",
    cfgSubtitlesLabel: "🗣️ Automatischer .srt Untertitel-Export bei Audiotranskription",
    lipsyncSrtLabel: "Untertitel / Karaoke (.srt) erzeugen",
    creditsTitle: "Copyright & Danksagung",
    creditsText: "",
    copyrightNotice: "© 2026 thomo.ART • VideoMaker",

    // Fehlende HTML- / UI-Keys
    morphEngineBadge: "✨ AnimateDiff-Stil H3 LoRA",
    startFrameOpt: "Startbild (Optional)",
    endFrameOpt: "Endbild (Optional)",
    dropOrPickImage: "+ Bild ablegen oder wählen",
    promptVisualLabel: "Prompt / Bildbeschreibung:",
    durationSecLabel: "Dauer (Sekunden):",
    progressRenderingScenes: "Rendere Szenen...",
    progressGeneratingClip: "Generiere Clip...",
    progressGeneratingMorph: "Generiere Morph-Clip...",
    progressGeneratingLong: "Generiere Long Clip...",
    progressRenderingLipsync: "Rendere Lipsync-Video...",
    quickAudioVolumeDefault: "🔊 Lautstärke: 100%",
    longAudioVolumeDefault: "🔊 Lautstärke: 100%",
    bgmVolumeDefault: "🔊 Musik-Lautstärke: 25%",
    btnImageToPrompt: "✨ Bild→Prompt",
    btnBrowseImage: "📂 Durchsuchen",
    btnBrowseImageTip: "Bilddatei von Festplatte auswählen",
    videoTitleTip: "Videotitel / Name für die Filmdatei",
    saveProjectTip: "Projekt als Datei speichern",
    loadProjectTip: "Projekt aus Datei laden",
    resetDefaultScenesTip: "Demo-Szenen wiederherstellen",
    clearAllScenesTip: "Alle Szenen leeren (1 leere Szene bleibt übrig)",
    btnCancelRenderTip: "Abbrechen",
    clearQuickAudioTip: "Auf Auto-Sound zurücksetzen",
    clearLongAudioTip: "Audio entfernen",
    removeBgmTip: "Entfernen",
    analyzeStartImageTip: "Startbild mit VLM/Gemini analysieren und als Video-Prompt übernehmen",
    genStartImageTip: "Startbild mit MiniMax H3 Image generieren",
    genPortraitImageTip: "Porträt mit MiniMax H3 Image generieren",
    tierMinimaxH3: "MiniMax H3 Video (FL2VA / FastH3)",
    tierMorphLora: "🌀 Morph & Transform LoRA (AnimateDiff Stil)",
    tierRelayVsr: "✨ RelayVSR AI 2x Upscaler (480p → 1080p)",
    tierH3DPremium: "💎 H3 D-Premium Upscaler & Refiner (2K Two-Pass)",
    tierMinimaxH3Image: "MiniMax H3 Image (Startbild / Multi-Ref)",
    tierWan22: "Wan 2.2 (TI2V 5B / 14B MoE / LightX2V)",
    tierWan21: "Wan 2.1 (Legacy / InfiniteTalk)",
    detectingModels: "Erkenne Modelle...",
    detectingExtensions: "Erkenne Erweiterungen...",
    detectingHardware: "Erkenne Hardware...",
    downloading: "Lade herunter...",
    initializing: "Initialisiere...",
    alertDefaultTitle: "Hinweis",
    alertDefaultMsg: "Nachrichtentext...",
    confirmDefaultTitle: "Bestätigung",
    confirmDefaultMsg: "Bist du sicher?",
    toastClose: "Schließen",
    stopBtn: "Stopp",
    startingStatus: "Starte...",
    aiDiffusionProgress: "KI-Diffusion (ComfyUI)...",
    animaticProgress: "Erstelle Animatic-Vorschau...",
    sceneAnalyzeTip: "Startbild analysieren und Prompt vorschlagen",
    sceneGenTip: "Startbild mit MiniMax H3 Image generieren",
    projectSaveError: "Fehler beim Speichern des Projekts: ",
    invalidProjectFormat: "Ungültiges Projektformat",
    downloadStartError: "Download konnte nicht gestartet werden",
    modelDownloadedToast: "{model} heruntergeladen!",
    downloadFailedToast: "Download fehlgeschlagen: ",
    connectionError: "Verbindungsfehler: ",
    imageUploadFailed: "Bild-Upload fehlgeschlagen: ",
    dropUploadFailed: "Drop-Upload fehlgeschlagen: ",
    imageAnalysisFailed: "Bildanalyse fehlgeschlagen",
    renderNetworkError: "Render-Netzwerkfehler: ",
    renderStartError: "Render konnte nicht gestartet werden: ",
    renderingError: "Render-Fehler: ",
    renderRequestFailed: "Render-Anfrage fehlgeschlagen: ",
    stitchSuccess: "Film erfolgreich zusammengefügt!",
    stitchFailed: "Zusammenfügen fehlgeschlagen: ",
    stitchNetworkError: "Netzwerkfehler beim Zusammenfügen: ",
    quickPromptRequired: "Bitte gib einen Prompt für den Quick Clip ein.",
    quickRenderFailed: "Quick-Clip-Render fehlgeschlagen: ",
    quickRenderError: "Quick-Clip-Fehler: ",
    audioUploadFailed: "Audio-Upload fehlgeschlagen: ",
    longRenderFailed: "Long-Clip-Render fehlgeschlagen: ",
    longRenderError: "Long-Clip-Fehler: ",
    invalidAudioDrop: "Bitte eine gültige Audiodatei (.mp3, .wav, .flac) ablegen.",
    transcriptionFailed: "Transkription fehlgeschlagen",
    transcriptionError: "Transkriptionsfehler: ",
    bgmUploadFailed: "BGM-Upload fehlgeschlagen: ",
    lipsyncStartFailed: "Lipsync-Start fehlgeschlagen",
    lipsyncError: "Lipsync-Fehler: ",
    lipsyncRequestError: "Lipsync-Anfragefehler: ",
    morphLoraMissing: "Morph LoRA fehlt – Download wird geöffnet.",
    morphClipFailed: "Morph-Clip fehlgeschlagen: ",
    morphClipError: "Morph-Clip-Fehler: ",
    imageAdoptFailed: "Bild konnte nicht übernommen werden.",
    imageTransferError: "Fehler bei Bildübergabe: ",
  }
};

// Default language synced from StudioCockpit
const _initStudioLang = (localStorage.getItem("studio_lang") || document.documentElement.lang || localStorage.getItem("tavideomaker.lang") || "en").toLowerCase();
let currentLang = _initStudioLang.startsWith("en") ? "en" : "de";

function t(key, vars = {}) {
  let str = (I18N[currentLang] && I18N[currentLang][key]) || (I18N["en"] && I18N["en"][key]) || (I18N["de"] && I18N["de"][key]) || key;
  for (const [k, v] of Object.entries(vars)) {
    str = str.replace(new RegExp(`\\{${k}\\}`, "g"), v);
  }
  return str;
}

function applyI18n() {
  document.querySelectorAll("[data-video-i18n]").forEach(el => {
    const key = el.getAttribute("data-video-i18n");
    el.textContent = t(key);
  });
  document.querySelectorAll("[data-video-i18n-label]").forEach(el => {
    const key = el.getAttribute("data-video-i18n-label");
    el.setAttribute("label", t(key));
  });
  document.querySelectorAll("[data-video-i18n-placeholder]").forEach(el => {
    const key = el.getAttribute("data-video-i18n-placeholder");
    el.setAttribute("placeholder", t(key));
  });
  document.querySelectorAll("[data-video-i18n-title]").forEach(el => {
    const key = el.getAttribute("data-video-i18n-title");
    el.setAttribute("title", t(key));
  });
  document.querySelectorAll("[data-video-i18n-html]").forEach(el => {
    const key = el.getAttribute("data-video-i18n-html");
    el.innerHTML = t(key);
  });
  if (typeof syncImageModeHints === "function") {
    syncImageModeHints("quick");
    syncImageModeHints("long");
  }
  if (typeof syncLongAudioModeUI === "function") {
    syncLongAudioModeUI();
  }
  if (typeof syncQuickAudioModeUI === "function") {
    syncQuickAudioModeUI();
  }
  if (typeof window._vmSyncTabsDropdown === "function") {
    window._vmSyncTabsDropdown();
  }
  if (typeof renderRefPacksManagerTab === "function") {
    renderRefPacksManagerTab();
  }
  if (typeof syncRenderAllButtonState === "function") {
    syncRenderAllButtonState();
  }
  if (typeof window._vmApplyObvpmI18n === "function") {
    window._vmApplyObvpmI18n();
  }
  if (typeof updateVmPlatoKeyBadge === "function") {
    const pkSel = vmGetEl("selPlatoKey");
    const pkFirst = pkSel?.querySelector('option[value=""]');
    if (pkFirst) pkFirst.textContent = currentLang === "en" ? "Off (default 32B encoder)" : "Aus (Standard 32B-Encoder)";
    updateVmPlatoKeyBadge();
  }
}


/* thomo.ART VideoMaker Web Frontend Application Logic */

function isTurboMode() {
  const sel = vmGetEl("selTurboMode");
  return sel ? sel.value !== "quality" : true;
}

function getTurboMode() {
  return vmGetEl("selTurboMode")?.value || "turbo";
}

function getH3PlatoKey() {
  return (vmGetEl("selPlatoKey")?.value || "").trim();
}

function updateVmPlatoKeyBadge() {
  const sel = vmGetEl("selPlatoKey");
  const badge = vmGetEl("platoKeyBadge");
  if (!sel || !badge) return;
  const val = (sel.value || "").trim();
  if (!val) {
    badge.textContent = currentLang === "de" ? "Aus" : "Off";
    badge.title = "";
  } else if (val.toLowerCase().includes("vision")) {
    badge.textContent = currentLang === "de" ? "Aktiv (Vision)" : "Active (Vision)";
    badge.title = currentLang === "de"
      ? "Vision-fähiger Plato's Key aktiv (optimal für Multi-Ref / RefPacks)."
      : "Vision-enabled Plato's Key active (optimal for Multi-Ref / RefPacks).";
  } else {
    badge.textContent = currentLang === "de" ? "Aktiv (Text)" : "Active (Text)";
    badge.title = currentLang === "de"
      ? "Text-only Key aktiv. Für Multi-Ref / RefPacks empfiehlt sich ein pk_lora_vision-Key oder der native Qwen3-VL-32B-Encoder."
      : "Text-only key active. For Multi-Ref / RefPacks, a pk_lora_vision key or native Qwen3-VL-32B encoder is recommended.";
  }
}

function applyVmPlatoKeysData(data) {
  if (!data || typeof data !== "object") return;
  const sel = vmGetEl("selPlatoKey");
  const btnInst = vmGetEl("btnInstallPlatoH3");
  const h3Inst = Boolean(data.h3_installed);
  if (btnInst) {
    btnInst.style.display = h3Inst ? "none" : "";
  }
  if (!sel) return;
  const target = sel.dataset.pendingValue ?? sel.value ?? "";
  const h3Keys = Array.isArray(data.h3_keys) ? data.h3_keys : [];
  const offLabel = currentLang === "en" ? "Off (default 32B encoder)" : "Aus (Standard 32B-Encoder)";
  sel.innerHTML = `<option value="">${offLabel}</option>`;
  if (h3Keys.length > 0) {
    const grp = document.createElement("optgroup");
    grp.label = "MiniMax H3 (ComfyUI-H3-Text-Encoders)";
    h3Keys.forEach((k) => {
      const opt = document.createElement("option");
      opt.value = `h3:${k}`;
      opt.textContent = k;
      if (opt.value === target) opt.selected = true;
      grp.appendChild(opt);
    });
    sel.appendChild(grp);
  }
  if (target && !Array.from(sel.options).some((o) => o.value === target)) {
    const opt = document.createElement("option");
    opt.value = target;
    opt.textContent = currentLang === "en" ? `${target} (not found)` : `${target} (nicht gefunden)`;
    opt.selected = true;
    sel.appendChild(opt);
  }
  updateVmPlatoKeyBadge();
}

async function refreshVmPlatoKeys() {
  try {
    const res = await fetch("/api/plato_keys");
    if (!res.ok) return;
    const data = await res.json();
    applyVmPlatoKeysData(data);
  } catch (e) {}
}

function getH3MemPatchFlags() {
  return {
    h3_chunk_ffn: !!vmGetEl("chkH3ChunkFfn")?.checked,
    h3_fused_mod: !!vmGetEl("chkH3FusedMod")?.checked,
    h3_temporal_desmear: !!vmGetEl("chkH3TemporalDesmear")?.checked,
    plato_key: getH3PlatoKey(),
  };
}

function autoMatchResolutionAspect(imgUrl) {
  const sel = vmGetEl("selResolution");
  if (!sel || !imgUrl) return;
  const probe = new Image();
  probe.onload = () => {
    const w = probe.naturalWidth || 0;
    const h = probe.naturalHeight || 0;
    if (!w || !h) return;
    const cur = sel.value || "720p";
    const isPortraitImg = h > w * 1.15;
    const isLandscapeImg = w > h * 1.15;
    const mapToPortrait = { "480p": "480p_portrait", "720p": "720p_portrait", "1080p": "1080p_portrait" };
    const mapToLandscape = { "480p_portrait": "480p", "720p_portrait": "720p", "1080p_portrait": "1080p" };
    if (isPortraitImg && mapToPortrait[cur]) {
      sel.value = mapToPortrait[cur];
      saveUiState();
      showToast(currentLang === "de" ? "Hochkant-Bild erkannt → Auflösung auf 9:16 umgestellt" : "Portrait image detected → Switched resolution to 9:16", "info", 3500);
    } else if (isLandscapeImg && mapToLandscape[cur]) {
      sel.value = mapToLandscape[cur];
      saveUiState();
      showToast(currentLang === "de" ? "Querformat-Bild erkannt → Auflösung auf 16:9 umgestellt" : "Landscape image detected → Switched resolution to 16:9", "info", 3500);
    }
  };
  probe.src = imgUrl;
}

const VM_CANCEL_ICON_SVG = '<svg class="vm-cancel-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" aria-hidden="true"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>';

function isH3SceneManagerActive() {
  return Boolean(vmGetEl("h3ScEnabled")?.checked);
}

function setObvpmEnabledState(on) {
  const obvpmEnabledEl = vmGetEl("obvpmEnabled");
  const obvpmOptsEl = vmGetEl("obvpmOptions");
  const active = Boolean(on);
  if (obvpmEnabledEl) obvpmEnabledEl.checked = active;
  if (obvpmOptsEl) obvpmOptsEl.style.display = active ? "flex" : "none";
  try { localStorage.setItem("tavideomaker.obvpmEnabled", active ? "1" : "0"); } catch (_) {}
  if (typeof updateAllSceneGrossHints === "function") updateAllSceneGrossHints();
  document.querySelectorAll(".btn-obvpm-from-here").forEach(btn => {
    btn.style.display = active ? "inline-flex" : "none";
  });
  document.querySelectorAll(".scene-standalone-clip-ui").forEach(el => {
    el.style.display = active ? "none" : "inline-flex";
  });
  if (active && typeof refreshObvpmStatus === "function") refreshObvpmStatus();
}

function onH3ScEnabledChange(enabled, options = {}) {
  const { skipSave = false, syncPanel = true } = options;
  const on = Boolean(enabled);
  const chk = vmGetEl("h3ScEnabled");
  const panel = vmGetEl("h3ContinuityPanel");
  if (chk) chk.checked = on;
  try { localStorage.setItem("tavideomaker.h3ScEnabled", on ? "1" : "0"); } catch (_) {}
  if (on) {
    if (vmGetEl("obvpmEnabled")?.checked) {
      setObvpmEnabledState(false);
    }
    if (syncPanel && panel) panel.open = true;
  } else {
    if (syncPanel && panel) panel.open = false;
  }
  syncRenderAllButtonState();
  if (!skipSave) saveUiState(true);
}

function syncRenderAllButtonState() {
  const btn = vmGetEl("btnRenderAll");
  const textEl = vmGetEl("btnRenderAllText");
  const h3Active = isH3SceneManagerActive();
  const en = currentLang === "en";

  const stitchBtn = vmGetEl("btnStitch");
  if (stitchBtn) {
    stitchBtn.disabled = h3Active;
    stitchBtn.classList.toggle("is-disabled", h3Active);
    stitchBtn.title = h3Active
      ? (en
          ? "H3 Scene Manager is active — export via Pass 2 / Finalize in the H3 Scene Manager (or uncheck it for classic stitching)."
          : "H3 Scene Manager ist aktiv — Export erfolgt über Pass 2 / Finalisieren im H3 Scene Manager (oder Haken entfernen für klassisches Stitching).")
      : t("stitchAllTip");
  }

  if (!btn || !textEl) return;
  if (btn.classList.contains("generating")) return;
  if (h3Active) {
    btn.disabled = true;
    btn.classList.add("h3sc-progress-only");
    textEl.textContent = en
      ? "🔗 H3 Scene Manager active — Progress Bar (start via Pass 1 / Pass 2)"
      : "🔗 H3 Scene Manager aktiv — Fortschrittsanzeige (Start über Pass 1 / Pass 2)";
    btn.title = en
      ? "Uncheck H3 Scene Manager to use classic Storyboard / OBVPM rendering."
      : "Haken bei „H3 Scene Manager“ entfernen, um klassisches Storyboard- / OBVPM-Rendering zu nutzen.";
  } else {
    btn.disabled = false;
    btn.classList.remove("h3sc-progress-only");
    textEl.textContent = t("renderAll") || "";
    btn.title = "";
  }
  document.querySelectorAll('[id^="vm_btnRenderScene_"], [id^="btnRenderScene_"]').forEach((scBtn) => {
    if (h3Active) {
      scBtn.disabled = true;
      scBtn.title = en
        ? "H3 Scene Manager is active — render via Pass 1 / Reroll inside the H3 Scene Manager."
        : "H3 Scene Manager ist aktiv — bitte über Pass 1 / Reroll im H3 Scene Manager rendern.";
    } else {
      scBtn.disabled = false;
      scBtn.title = "";
    }
  });
}

function beginVmButtonProgress({ btnId, fillId, textId, cancelId, labelKey, initialStage = "" }) {
  const btn = vmGetEl(btnId);
  const fill = vmGetEl(fillId);
  const textEl = vmGetEl(textId);
  const cancelBtn = vmGetEl(cancelId);
  let elapsed = 0;
  let lastPct = 5;
  let lastStage = initialStage || (currentLang === "de" ? "Starte..." : "Starting...");

  const renderLabel = () => {
    if (!textEl) return;
    const prefix = currentLang === "de" ? "Generiere..." : "Generating...";
    const stageStr = lastStage ? ` · ${formatJobStage(lastStage)}` : "";
    textEl.textContent = `${prefix} ${lastPct}% (⏱️ ${formatElapsed(elapsed)})${stageStr}`;
  };

  if (btn) {
    btn.disabled = true;
    btn.classList.add("generating");
  }
  if (fill) fill.style.width = `${lastPct}%`;
  if (cancelBtn) {
    const tip = t("btnCancelRenderTip") || (currentLang === "de" ? "Abbrechen" : "Cancel");
    cancelBtn.disabled = false;
    cancelBtn.classList.remove("is-cancelling");
    cancelBtn.innerHTML = VM_CANCEL_ICON_SVG;
    cancelBtn.setAttribute("title", tip);
    cancelBtn.setAttribute("aria-label", tip);
  }
  renderLabel();

  const timer = setInterval(() => {
    elapsed++;
    renderLabel();
  }, 1000);

  return {
    getElapsed: () => elapsed,
    update(pct, stage) {
      if (typeof pct === "number" && !Number.isNaN(pct)) {
        lastPct = Math.max(5, Math.min(99, Math.round(pct)));
        if (fill) fill.style.width = `${lastPct}%`;
      }
      if (stage) lastStage = stage;
      renderLabel();
    },
    setDone() {
      lastPct = 100;
      if (fill) fill.style.width = "100%";
      if (textEl) textEl.textContent = `100% · ✅ ${currentLang === "de" ? "Fertig!" : "Done!"}`;
    },
    stop() {
      clearInterval(timer);
      if (btn) btn.classList.remove("generating");
      if (fill) fill.style.width = "0%";
      if (btnId === "btnRenderAll") {
        syncRenderAllButtonState();
      } else {
        if (btn) btn.disabled = false;
        if (textEl) textEl.textContent = t(labelKey) || "";
      }
      if (cancelBtn) {
        cancelBtn.disabled = true;
        cancelBtn.classList.remove("is-cancelling");
        cancelBtn.innerHTML = VM_CANCEL_ICON_SVG;
      }
    },
  };
}

function startJobProgressPoller(pBar, pStats, pTitle, btnProg = null) {
  return setInterval(async () => {
    try {
      const jr = await fetch("/api/video/jobs/active");
      if (!jr.ok) return;
      const job = await jr.json();
      if (job && job.is_running) {
        const rawPct = typeof job.progress === "number" ? job.progress : job.progress_pct;
        let pct = null;
        if (typeof rawPct === "number") {
          pct = Math.max(5, Math.min(99, Math.round(rawPct)));
          if (pBar) pBar.style.width = `${pct}%`;
          if (pStats) pStats.textContent = `${pct}%`;
        }
        if (pTitle && job.stage) pTitle.textContent = job.stage;
        if (btnProg) btnProg.update(pct, job.stage);
      }
    } catch (e) {}
  }, 1500);
}

const DEFAULT_SCENES = [
  {
    id: 1,
    title: "Scene 1: Establishing Shot",
    prompt: "Cinematic wide-angle aerial shot of a neon-lit futuristic cyberpunk metropolis, rainy reflective skyscraper facades, 8k, anamorphic lens.",
    duration: 4.5,
    from_prev: false,
    first_frame: null,
    last_frame: null,
    status: "ready",
    video_url: null,
  },
  {
    id: 2,
    title: "Scene 2: Character in Focus",
    prompt: "Camera glides closer to a solitary protagonist in a dark high-tech trenchcoat on a rooftop terrace, visor reflections, dynamic wind.",
    duration: 4.0,
    from_prev: true,
    first_frame: null,
    last_frame: null,
    status: "ready",
    video_url: null,
  },
  {
    id: 3,
    title: "Scene 3: Climax & Motion",
    prompt: "A sleek hovering flying vehicle accelerates from the volumetric fog, headlights flaring dramatically, seamless continuous motion.",
    duration: 4.0,
    from_prev: true,
    first_frame: null,
    last_frame: null,
    status: "ready",
    video_url: null,
  }
];

let state = {
  comfyConnected: false,
  hardware: null,
  activeMode: "director",
  activeTab: "storyboard",
  config: {
    comfy_url: "http://127.0.0.1:8188",
    comfy_dir: "",
    models_dir: "",
    theme: "dark",
    language: "en",
  },
  scenes: JSON.parse(JSON.stringify(DEFAULT_SCENES)),
  storyboardRefpacks: [],
  obvpmAudio: {
    file: null,
    filename: "",
    startSec: "0",
    replaceFinal: true,
    isolateVocals: false,
  },
  quickClip: {
    first_frame: null,
    last_frame: null,
    image_mode: "first_frame",
    video_url: null,
    audio_file: null,
    audio_filename: "",
    audio_volume: 1.0,
    audio_mode: "native",
    dialogue_text: "",
    dialogue_lang: "German",
    refpacks: [],
  },
  morphClip: {
    first_frame: null,
    last_frame: null,
    video_url: null,
  },
  lipsync: {
    portrait_image: null,
    second_image: null,
    audio_file: null,
    audio_filename: "",
    bgm_file: null,
    bgm_filename: "",
    bgm_volume: 0.25,
    video_url: null,
  },
  longClip: {
    first_frame: null,
    last_frame: null,
    image_mode: "first_frame",
    video_url: null,
    audio_file: null,
    audio_filename: "",
    audio_volume: 1.0,
    audio_mode: "native",
    dialogue_text: "",
    dialogue_lang: "German",
    turbo: true,
    refpacks: [],
  },
  modelsCheckedOnStartup: false,
};

// --- Time Format Helpers ---
function formatElapsed(sec) {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

function formatDurationReadable(sec) {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  if (currentLang === "de") {
    if (m > 0) return `${m} Minute${m > 1 ? 'n' : ''} und ${s} Sekunde${s !== 1 ? 'n' : ''}`;
    return `${s} Sekunde${s !== 1 ? 'n' : ''}`;
  } else {
    if (m > 0) return `${m} minute${m > 1 ? 's' : ''} and ${s} second${s !== 1 ? 's' : ''}`;
    return `${s} second${s !== 1 ? 's' : ''}`;
  }
}

// --- Studio Toast & Custom Modal Notifications ---
function localizeErrorMessage(msg) {
  if (!msg) return msg || "";
  if (currentLang !== "en") return msg;

  let s = String(msg);
  // Missing custom node
  const missingNodeMatch = s.match(/ComfyUI Custom Node fehlt:\s*['"]?([^'"]+)['"]?/i);
  if (missingNodeMatch) {
    const nodeName = missingNodeMatch[1];
    return `ComfyUI Custom Node missing: '${nodeName}'. This extension is not installed in your ComfyUI setup. Please install 'ComfyUI-MiniMaxH3-Director' (https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director) into ComfyUI/custom_nodes/ and restart ComfyUI.`;
  }

  s = s.replace(/ComfyUI Prompt-Validierung fehlgeschlagen:\s*/gi, "ComfyUI prompt validation failed: ");
  s = s.replace(/ComfyUI Rendering fehlgeschlagen:\s*/gi, "ComfyUI rendering failed: ");
  s = s.replace(/ComfyUI Lipsync-Rendering fehlgeschlagen:\s*/gi, "ComfyUI lipsync rendering failed: ");
  s = s.replace(/ComfyUI ist nicht erreichbar unter http:\/\/127\.0\.0\.1:8188\. Bitte starte ComfyUI oder wähle Animatic-Preview\./gi,
    "ComfyUI is not reachable at http://127.0.0.1:8188. Please start ComfyUI or choose Animatic Preview.");
  s = s.replace(/ComfyUI ist nicht erreichbar unter http:\/\/127\.0\.0\.1:8188\. Bitte starte ComfyUI oder nutze Animatic-Vorschau\./gi,
    "ComfyUI is not reachable at http://127.0.0.1:8188. Please start ComfyUI or choose Animatic Preview.");
  s = s.replace(/ComfyUI ist nicht erreichbar\s*\(([^)]+)\):\s*/gi, "ComfyUI is not reachable ($1): ");
  s = s.replace(/Ein anderer Render-Job \(([^)]+)\) läuft bereits! Bitte warten oder abbrechen\./gi,
    "Another render job ($1) is currently running! Please wait or cancel it.");
  s = s.replace(/Ein Render-Job läuft bereits\./gi, "Another render job is already running.");
  s = s.replace(/Keine Szenen im Storyboard vorhanden\./gi, "No scenes found in the storyboard.");
  s = s.replace(/Bitte zuerst ein Porträtbild \(Referenzbild\) hochladen\./gi, "Please upload a portrait image (reference frame) first.");
  s = s.replace(/Bitte zuerst eine Audiodatei hochladen\./gi, "Please upload an audio file first.");
  s = s.replace(/Bitte zuerst eine Audiodatei \(\.mp3, \.wav, \.flac\) hochladen\./gi, "Please upload an audio file (.mp3, .wav, .flac) first.");
  s = s.replace(/Nicht genügend Speicherplatz auf ([^!]+)! Benötigt:\s*([\d.]+)\s*GB, frei:\s*([\d.]+)\s*GB\./gi,
    "Not enough disk space on $1! Required: $2 GB, free: $3 GB.");
  s = s.replace(/ComfyUI custom_nodes Verzeichnis konnte nicht lokalisiert werden\. Bitte ComfyUI-Pfad in den Einstellungen prüfen\./gi,
    "Could not locate ComfyUI custom_nodes directory. Please check ComfyUI path in Settings.");
  s = s.replace(/Erweiterung '([^']+)' ist bereits im custom_nodes Ordner vorhanden\./gi,
    "Extension '$1' is already present in your custom_nodes folder.");
  s = s.replace(/'([^']+)' erfolgreich installiert! Bitte ComfyUI neu starten\./gi,
    "'$1' successfully installed! Please restart ComfyUI.");
  s = s.replace(/'([^']+)' erfolgreich per Direkt-Download installiert! Bitte ComfyUI neu starten\./gi,
    "'$1' successfully installed via direct download! Please restart ComfyUI.");
  s = s.replace(/ComfyUI wurde erfolgreich neu gestartet!/gi, "ComfyUI was successfully restarted! ✅");
  s = s.replace(/Download des fertigen Films fehlgeschlagen:\s*/gi, "Download of finished film failed: ");
  s = s.replace(/Download des fertigen Lipsync-Videos fehlgeschlagen:\s*/gi, "Download of finished lipsync video failed: ");
  s = s.replace(/ComfyUI hat die Generierung beendet, aber keine Ausgabedatei erzeugt\./gi,
    "ComfyUI completed generation, but produced no output file.");
  s = s.replace(/Porträtbild nicht gefunden:\s*/gi, "Portrait image not found: ");
  s = s.replace(/Audiodatei nicht gefunden:\s*/gi, "Audio file not found: ");
  s = s.replace(/Fehler beim Öffnen:\s*/gi, "Error opening folder: ");
  s = s.replace(/Neustart fehlgeschlagen:\s*/gi, "Restart failed: ");
  s = s.replace(/Upload nach ComfyUI fehlgeschlagen:\s*/gi, "Upload to ComfyUI failed: ");
  s = s.replace(/Audio-Upload nach ComfyUI fehlgeschlagen:\s*/gi, "Audio upload to ComfyUI failed: ");

  return s;
}

function showToast(message, type = "info", durationMs = 4500, options = {}) {
  if (window.__studioUpdating && type === "error") return;
  message = localizeErrorMessage(message);
  let container = vmGetEl("toastContainer");
  if (options && options.center) {
    container = document.getElementById("toastContainerCenter");
    if (!container) {
      container = document.createElement("div");
      container.id = "toastContainerCenter";
      container.className = "toast-container toast-center";
      document.body.appendChild(container);
    }
  }
  if (!container) return;

  const normalizedType = type === "warning" ? "warn" : type;

  // Replace any active toast sharing the same group key (e.g. "refpack-status")
  if (options && options.group) {
    container.querySelectorAll(`.toast-item[data-toast-group="${options.group}"]`).forEach((el) => el.remove());
  }

  // Deduplicate identical active toasts
  const existing = Array.from(container.querySelectorAll(".toast-body")).find(el => el.textContent === message);
  if (existing) return;

  const toast = document.createElement("div");
  toast.className = `toast-item toast-${normalizedType}`;
  if (options && options.group) {
    toast.dataset.toastGroup = options.group;
  }

  const iconMap = {
    success: "✅",
    error: "⚠️",
    warn: "⚡",
    info: "🎬"
  };
  const icon = iconMap[normalizedType] || "🎬";

  toast.innerHTML = `
    <span class="toast-icon">${icon}</span>
    <span class="toast-body"></span>
    <button class="toast-close" title="${vmEscHtml(t("toastClose"))}">×</button>
  `;
  toast.querySelector(".toast-body").textContent = String(message ?? "");

  const closeBtn = toast.querySelector(".toast-close");
  const removeToast = () => {
    toast.classList.add("hiding");
    setTimeout(() => toast.remove(), 250);
  };

  closeBtn.addEventListener("click", removeToast);
  container.appendChild(toast);

  if (durationMs > 0) {
    setTimeout(removeToast, durationMs);
  }
}

function showNotice(title, message, type = "info") {
  title = localizeErrorMessage(title);
  message = localizeErrorMessage(message);
  const modal = vmGetEl("studioAlertModal");
  if (!modal) {
    showToast(`${title}: ${message}`, type);
    return;
  }
  const iconEl = vmGetEl("studioAlertIcon");
  const titleEl = vmGetEl("studioAlertTitle");
  const msgEl = vmGetEl("studioAlertMessage");
  const btnOk = vmGetEl("btnStudioAlertOk");

  const iconMap = {
    success: "✅",
    error: "⚠️",
    warn: "⚡",
    info: "🎬"
  };
  if (iconEl) iconEl.textContent = iconMap[type] || "🎬";
  if (titleEl) titleEl.textContent = title;
  if (msgEl) msgEl.textContent = message;

  modal.style.display = "flex";
  modal.classList.add("show");

  const close = () => {
    modal.classList.remove("show");
    modal.style.display = "none";
  };
  btnOk.onclick = close;
}

function showConfirm({
  title = "",
  message = "",
  confirmText = "",
  cancelText = "",
  danger = true,
  icon = "🛑"
} = {}) {
  return new Promise((resolve) => {
    const modal = vmGetEl("studioConfirmModal");
    if (!modal) {
      resolve(window.confirm(message || title));
      return;
    }

    const defaultTitle = currentLang === "de" ? "Bestätigung erforderlich" : "Confirmation Required";
    const defaultCancel = currentLang === "de" ? "Abbrechen" : "Cancel";
    const defaultConfirm = currentLang === "de" ? "Bestätigen" : "Confirm";

    const iconEl = vmGetEl("studioConfirmIcon");
    const titleEl = vmGetEl("studioConfirmTitle");
    const msgEl = vmGetEl("studioConfirmMessage");
    const btnCancel = vmGetEl("btnStudioConfirmCancel");
    const btnOk = vmGetEl("btnStudioConfirmOk");

    if (iconEl) iconEl.textContent = icon;
    if (titleEl) titleEl.textContent = title || defaultTitle;
    if (msgEl) msgEl.textContent = message;
    if (btnCancel) btnCancel.textContent = cancelText || defaultCancel;
    if (btnOk) {
      btnOk.textContent = confirmText || defaultConfirm;
      btnOk.className = danger ? "danger" : "primary";
    }
    const cardEl = modal.querySelector(".studio-confirm-card");
    if (cardEl) {
      cardEl.classList.toggle("is-danger", Boolean(danger));
      cardEl.classList.toggle("is-primary", !danger);
    }

    modal.style.display = "flex";
    requestAnimationFrame(() => {
      modal.classList.add("show");
    });

    let cleanedUp = false;
    let cleanup = () => {};

    const handleAction = (result) => {
      if (cleanedUp) return;
      cleanedUp = true;
      cleanup();
      modal.classList.remove("show");
      setTimeout(() => {
        modal.style.display = "none";
      }, 200);
      resolve(result);
    };

    const onKey = (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        handleAction(false);
      }
    };

    const onBackdrop = (e) => {
      if (e.target === modal) {
        handleAction(false);
      }
    };

    cleanup = () => {
      window.removeEventListener("keydown", onKey);
      modal.removeEventListener("click", onBackdrop);
      btnCancel.onclick = null;
      btnOk.onclick = null;
    };

    btnCancel.onclick = () => handleAction(false);
    btnOk.onclick = () => handleAction(true);
    modal.addEventListener("click", onBackdrop);
    window.addEventListener("keydown", onKey);

    setTimeout(() => {
      if (btnCancel) btnCancel.focus();
    }, 50);
  });
}

// Override standard browser alert with dark studio toast
window.alert = function(msg) {
  showToast(msg, "info");
};

// --- Initialization ---
let _vmInitialized = false;
let _vmReadyForPersist = false;
async function initVideoModuleOnce() {
  if (_vmInitialized) return;
  _vmInitialized = true;
  await loadServerConfig();
  applyI18n();
  initTabs();
  initModeSwitch();
  initEventListeners();
  initSettingsModal();
  restoreUiState();
  _vmReadyForPersist = true;
  updateLipsyncSegmentBadge();
  renderScenes(true);
  if (typeof window._vmRefreshRefPacks === "function") {
    window._vmRefreshRefPacks();
  }
  pollStatus();
  setInterval(pollStatus, 3000);
}

const H3_CAMERA_PRESET_TEXTS = {
  steady_closeup: "Medium close-up portrait shot, steady camera, natural eye contact and subtle expressive head movement.",
  slow_push_in: "Smooth slow camera push-in toward the subject's face, shallow depth of field, cinematic focus.",
  subtle_orbit: "Smooth subtle camera orbit and gentle tilt around the subject, volumetric rim lighting, seamless motion.",
  subtle_tilt: "Gentle vertical camera tilt following the subject's posture and gaze, natural cinematic framing.",
  over_shoulder: "Conversational medium portrait framing with subtle natural breathing motion and soft background bokeh.",
  dynamic_stage: "Expressive music video performance framing, rhythmic camera movement synchronized with the audio beat.",
};

function updateLipsyncSegmentBadge() {
  const badge = vmGetEl("lipsyncSegmentBadge");
  if (!badge) return;
  const dur = Math.max(1, parseFloat(vmGetEl("lipsyncDurationSec")?.value) || 10);
  const fps = parseInt(vmGetEl("selFps")?.value) || 24;
  const frames = Math.round(dur * fps);
  const segments = Math.max(1, Math.ceil(dur / 5.0));
  const hasP1 = !!state.lipsync.portrait_image;
  const hasP2 = !!state.lipsync.second_image;
  const refTokens = hasP1 ? (hasP2 ? "<Picture 1> + <Picture 2> (Transition)" : "<Picture 1> / <Subject 1>") : (currentLang === "de" ? "Kein Porträt geladen" : "No portrait loaded");
  if (currentLang === "de") {
    badge.innerHTML = `<span>📊 <b>${dur}s</b> @ ${fps} FPS = <b>${frames} Frames</b> (${segments} H3-${segments === 1 ? "Segment" : "Segmente"})</span><span>🔗 ${refTokens}</span>`;
  } else {
    badge.innerHTML = `<span>📊 <b>${dur}s</b> @ ${fps} FPS = <b>${frames} frames</b> (${segments} H3 ${segments === 1 ? "segment" : "segments"})</span><span>🔗 ${refTokens}</span>`;
  }
}

// --- UI State Persistence (Server config.json + localStorage) ---
let _saveUiTimer = null;

function getAutoUpscaleConfig() {
  const target = vmGetEl("selUpscaleTarget")?.value || "off";
  const enabled = target !== "off";
  return {
    enabled,
    engine: vmGetEl("selUpscaleEngine")?.value || "ffmpeg",
    target: enabled ? target : "1080p",
  };
}

function updateUpscaleEngineVisibility() {
  const field = vmGetEl("upscaleEngineField");
  const target = vmGetEl("selUpscaleTarget")?.value || "off";
  if (field) field.style.display = target !== "off" ? "" : "none";
}

function getVideoCrf() {
  const el = vmGetEl("videoCrf");
  const v = el ? parseInt(el.value, 10) : 16;
  return Number.isFinite(v) ? Math.max(12, Math.min(24, v)) : 16;
}

function collectUiState() {
  const upscaleCfg = getAutoUpscaleConfig();
  return {
    saved: true,
    saved_at: Date.now(),
    activeMode: state.activeMode || "director",
    activeTab: state.activeTab || "storyboard",
    profile: vmGetEl("selProfile")?.value || "ultra",
    resolution: vmGetEl("selResolution")?.value || "1080p",
    autoUpscale: upscaleCfg.enabled,
    upscaleEngine: upscaleCfg.engine,
    upscaleTarget: vmGetEl("selUpscaleTarget")?.value || "off",
    filmLut: vmGetEl("selFilmLut")?.value || "",
    fps: vmGetEl("selFps")?.value || "24",
    turboMode: vmGetEl("selTurboMode")?.value || "turbo",
    videoCrf: getVideoCrf(),
    h3ChunkFfn: !!vmGetEl("chkH3ChunkFfn")?.checked,
    h3FusedMod: !!vmGetEl("chkH3FusedMod")?.checked,
    h3TemporalDesmear: !!vmGetEl("chkH3TemporalDesmear")?.checked,
    h3PlatoKey: getH3PlatoKey(),
    videoSeed: vmGetEl("videoSeed")?.value || "424242",
    randomSeed: !!vmGetEl("chkRandomSeed")?.checked,
    storyboardTitle: vmGetEl("storyboardTitleInput")?.value || "",
    h3ScEnabled: Boolean(vmGetEl("h3ScEnabled")?.checked),
    obvpmEnabled: Boolean(vmGetEl("obvpmEnabled")?.checked),
    h3ScProjectId: String(state.h3ScProjectId || vmGetEl("h3ScProjectSelect")?.value || "").trim(),
    h3ScProjectDir: vmGetEl("h3ScProjectDir")?.value || state.h3ScProjectDir || "",
    h3ScProject: (() => {
      const inp = vmGetEl("h3ScProjectInput");
      if (inp && inp.style.display !== "none" && inp.value.trim()) return inp.value.trim();
      return vmGetEl("h3ScProjectSelect")?.value || "";
    })(),
    h3ScDraftRes: vmGetEl("h3ScDraftRes")?.value || "544p",
    h3ScDraftTurboMode: vmGetEl("h3ScDraftTurboMode")?.value || "pdd_acc",
    h3ScOverlap: vmGetEl("h3ScOverlap")?.value || "13",
    h3ScUpscaleScale: vmGetEl("h3ScUpscaleScale")?.value || "1.5",
    h3ScDenoise: vmGetEl("h3ScDenoise")?.value || "0.30",
    h3ScFinalCrf: vmGetEl("h3ScFinalCrf")?.value || "14",
    h3ScFinalExport: vmGetEl("h3ScFinalExport")?.value || "original",
    h3TlMinDur: vmGetEl("h3TlMinDur")?.value || "4.0",
    h3TlMaxDur: vmGetEl("h3TlMaxDur")?.value || "9.0",
    h3TlUseAudio: vmGetEl("h3TlUseAudio") ? !!vmGetEl("h3TlUseAudio").checked : true,
    h3TlLines: vmGetEl("h3TlLinesInput")?.value || "",
    storyboardAudioMode: vmGetEl("storyboardAudioMode")?.value || "native",
    storyboardMusicStyle: vmGetEl("storyboardMusicStyleInput")?.value || "",
    aiShotCount: vmGetEl("aiShotCount")?.value || "5",
    aiIdea: vmGetEl("aiIdeaInput")?.value || "",
    bgmPath: vmGetEl("bgmPath")?.value || "",
    scenes: state.scenes,
    storyboardRefpacks: Array.isArray(state.storyboardRefpacks) ? state.storyboardRefpacks : [],
    obvpmAudio: {
      file: state.obvpmAudio?.file || null,
      filename: state.obvpmAudio?.filename || "",
      startSec: vmGetEl("obvpmAudioStartInput")?.value || "0",
      replaceFinal: vmGetEl("obvpmAudioReplaceFinal") ? !!vmGetEl("obvpmAudioReplaceFinal").checked : true,
      isolateVocals: vmGetEl("obvpmAudioIsolateVocals") ? !!vmGetEl("obvpmAudioIsolateVocals").checked : false,
    },
    quickClip: {
      first_frame: state.quickClip.first_frame,
      last_frame: state.quickClip.last_frame,
      image_mode: state.quickClip.image_mode || "first_frame",
      video_url: state.quickClip.video_url,
      title: vmGetEl("quickTitleInput")?.value || "",
      prompt: vmGetEl("quickPrompt")?.value || "",
      duration: vmGetEl("quickDuration")?.value || "5",
      audio_enabled: vmGetEl("chkQuickAudio")?.checked || false,
      audio_file: state.quickClip.audio_file,
      audio_filename: state.quickClip.audio_filename,
      audio_start: vmGetEl("quickAudioStartSec")?.value || "0",
      audio_volume: state.quickClip.audio_volume ?? 1.0,
      audio_mode: state.quickClip.audio_mode || "native",
      dialogue_text: vmGetEl("quickDialogueInput")?.value || "",
      dialogue_lang: vmGetEl("selQuickDialogueLang")?.value || "German",
      refpacks: Array.isArray(state.quickClip.refpacks) ? state.quickClip.refpacks : [],
    },
    longClip: {
      first_frame: state.longClip.first_frame,
      last_frame: state.longClip.last_frame,
      image_mode: state.longClip.image_mode || "first_frame",
      video_url: state.longClip.video_url,
      title: vmGetEl("longTitleInput")?.value || "",
      prompt: vmGetEl("longPrompt")?.value || "",
      duration: vmGetEl("longDuration")?.value || "30",
      audio_file: state.longClip.audio_file,
      audio_filename: state.longClip.audio_filename,
      audio_start: vmGetEl("longAudioStartSec")?.value || "0",
      audio_volume: state.longClip.audio_volume ?? 1.0,
      audio_mode: state.longClip.audio_mode || "native",
      dialogue_text: vmGetEl("longDialogueInput")?.value || "",
      dialogue_lang: vmGetEl("selLongDialogueLang")?.value || "German",
      refpacks: Array.isArray(state.longClip.refpacks) ? state.longClip.refpacks : [],
    },
    lipsync: {
      portrait_image: state.lipsync.portrait_image,
      second_image: state.lipsync.second_image,
      audio_file: state.lipsync.audio_file,
      audio_filename: state.lipsync.audio_filename,
      bgm_file: state.lipsync.bgm_file,
      bgm_filename: state.lipsync.bgm_filename,
      bgm_volume: state.lipsync.bgm_volume ?? 0.25,
      video_url: state.lipsync.video_url,
      startSec: vmGetEl("lipsyncStartSec")?.value || "0",
      durationSec: vmGetEl("lipsyncDurationSec")?.value || "10",
      strength: vmGetEl("lipsyncStrength")?.value || "0.99",
      title: vmGetEl("lipsyncTitleInput")?.value || "",
      subjectName: vmGetEl("lipsyncSubjectInput")?.value || "",
      dialogueLang: vmGetEl("selLipsyncDialogueLang")?.value || "German",
      dialogueText: vmGetEl("lipsyncDialogueInput")?.value || "",
      prompt: vmGetEl("lipsyncPrompt")?.value || "",
      cameraPreset: vmGetEl("selLipsyncCameraPreset")?.value || "steady_closeup",
      cut: vmGetEl("lipsyncCutInput")?.value || "",
      musicStyle: vmGetEl("lipsyncMusicStyle")?.value || "",
      alignPauses: vmGetEl("chkLipsyncAlignPauses") ? !!vmGetEl("chkLipsyncAlignPauses").checked : true,
      useDemucs: !!vmGetEl("chkLipsyncDemucs")?.checked,
      useCaptions: !!vmGetEl("chkLipsyncCaptions")?.checked,
      captionsText: vmGetEl("lipsyncCaptionsText")?.value || "",
    },
  };
}

let _pendingServerUiSync = null;
function _flushServerUiState(keepalive = false) {
  if (!_pendingServerUiSync) return;
  const payload = _pendingServerUiSync;
  _pendingServerUiSync = null;
  if (_saveUiTimer) {
    clearTimeout(_saveUiTimer);
    _saveUiTimer = null;
  }
  try {
    fetch("/api/video/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ui_state: payload }),
      keepalive: !!keepalive,
    }).catch(() => {});
  } catch (e) {}
}

if (typeof window !== "undefined") {
  window.addEventListener("pagehide", () => _flushServerUiState(true));
}

function saveUiState(immediate = false) {
  if (state._restoringUi || !_vmReadyForPersist) return;
  const ui = collectUiState();
  state.config.ui_state = ui;
  _pendingServerUiSync = ui;
  try {
    localStorage.setItem("tavideomaker.ui_state", JSON.stringify(ui));
  } catch (e) {}

  if (_saveUiTimer) clearTimeout(_saveUiTimer);
  if (immediate) {
    _flushServerUiState(true);
    return;
  }
  _saveUiTimer = setTimeout(() => _flushServerUiState(false), 250);
}

function _normalizeLegacyMediaUrls(obj) {
  if (!obj || typeof obj !== "object") return;
  if (Array.isArray(obj)) {
    for (let i = 0; i < obj.length; i++) {
      if (typeof obj[i] === "string") {
        if (obj[i].startsWith("/uploads/") || obj[i].startsWith("/output/")) {
          obj[i] = "/api/video" + obj[i];
        }
      } else {
        _normalizeLegacyMediaUrls(obj[i]);
      }
    }
    return;
  }
  for (const k of Object.keys(obj)) {
    const v = obj[k];
    if (typeof v === "string") {
      if (v.startsWith("/uploads/") || v.startsWith("/output/")) {
        obj[k] = "/api/video" + v;
      }
    } else if (v && typeof v === "object") {
      _normalizeLegacyMediaUrls(v);
    }
  }
}

function restoreUiState(customUi = null) {
  let ui = customUi;
  let localIsNewer = false;
  if (!ui) {
    const serverUi = state.config?.ui_state;
    let localUi = null;
    try {
      const raw = localStorage.getItem("tavideomaker.ui_state");
      if (raw) localUi = JSON.parse(raw);
    } catch (e) {}
    if (localUi && localUi.saved && (!serverUi || !serverUi.saved || (Number(localUi.saved_at) || 0) > (Number(serverUi.saved_at) || 0))) {
      ui = localUi;
      localIsNewer = !!(serverUi && serverUi.saved);
    } else {
      ui = serverUi || localUi;
    }
  }
  if (!ui || !ui.saved) return;
  _normalizeLegacyMediaUrls(ui);

  state._restoringUi = true;
  state.hasRestoredUiState = true;

  try {
    // 1. Left column controls
    if (ui.profile && vmGetEl("selProfile")) {
      vmGetEl("selProfile").value = ui.profile;
      const notice = vmGetEl("cardEcoNotice");
      if (notice) notice.style.display = ui.profile === "eco" ? "block" : "none";
    }
    if (ui.resolution && vmGetEl("selResolution")) {
      vmGetEl("selResolution").value = ui.resolution;
    }
    if (ui.upscaleEngine && vmGetEl("selUpscaleEngine")) {
      vmGetEl("selUpscaleEngine").value = ui.upscaleEngine;
    }
    if (vmGetEl("selUpscaleTarget")) {
      // Migrate legacy checkbox state: if autoUpscale was explicitly false, keep target at "off"
      if (ui.autoUpscale === false) {
        vmGetEl("selUpscaleTarget").value = "off";
      } else if (ui.upscaleTarget) {
        vmGetEl("selUpscaleTarget").value = ui.upscaleTarget;
      }
      updateUpscaleEngineVisibility();
    }
    if (ui.filmLut !== undefined && vmGetEl("selFilmLut")) {
      vmGetEl("selFilmLut").dataset.pendingValue = ui.filmLut;
      vmGetEl("selFilmLut").value = ui.filmLut;
    }
    if (ui.fps && vmGetEl("selFps")) {
      vmGetEl("selFps").value = ui.fps;
    }
    if (ui.turboMode && vmGetEl("selTurboMode")) {
      vmGetEl("selTurboMode").value = ui.turboMode;
    }
    if (ui.videoCrf !== undefined && vmGetEl("videoCrf")) {
      const crfVal = Math.max(12, Math.min(24, parseInt(ui.videoCrf, 10) || 16));
      vmGetEl("videoCrf").value = String(crfVal);
      const crfBadge = vmGetEl("videoCrfVal");
      if (crfBadge) crfBadge.textContent = String(crfVal);
    }
    if (typeof ui.h3ChunkFfn === "boolean" && vmGetEl("chkH3ChunkFfn")) {
      vmGetEl("chkH3ChunkFfn").checked = ui.h3ChunkFfn;
    }
    if (typeof ui.h3FusedMod === "boolean" && vmGetEl("chkH3FusedMod")) {
      vmGetEl("chkH3FusedMod").checked = ui.h3FusedMod;
    }
    if (typeof ui.h3TemporalDesmear === "boolean" && vmGetEl("chkH3TemporalDesmear")) {
      vmGetEl("chkH3TemporalDesmear").checked = ui.h3TemporalDesmear;
    }
    if (typeof ui.h3PlatoKey === "string" && vmGetEl("selPlatoKey")) {
      const selPk = vmGetEl("selPlatoKey");
      selPk.dataset.pendingValue = ui.h3PlatoKey;
      const pkOpt = Array.from(selPk.options).find((o) => o.value === ui.h3PlatoKey);
      if (pkOpt) selPk.value = pkOpt.value;
      updateVmPlatoKeyBadge();
    }
    if (ui.videoSeed !== undefined && vmGetEl("videoSeed")) {
      vmGetEl("videoSeed").value = ui.videoSeed;
    }
    if (typeof ui.randomSeed === "boolean" && vmGetEl("chkRandomSeed")) {
      vmGetEl("chkRandomSeed").checked = ui.randomSeed;
    }

    // 2. Storyboard & AI Assistant
    if (ui.obvpmAudio && typeof ui.obvpmAudio === "object") {
      state.obvpmAudio = {
        file: ui.obvpmAudio.file || null,
        filename: ui.obvpmAudio.filename || "",
        startSec: ui.obvpmAudio.startSec !== undefined ? String(ui.obvpmAudio.startSec) : "0",
        replaceFinal: ui.obvpmAudio.replaceFinal !== undefined ? !!ui.obvpmAudio.replaceFinal : true,
        isolateVocals: ui.obvpmAudio.isolateVocals !== undefined ? !!ui.obvpmAudio.isolateVocals : false,
      };
      if (vmGetEl("obvpmAudioStartInput")) vmGetEl("obvpmAudioStartInput").value = state.obvpmAudio.startSec;
      if (vmGetEl("obvpmAudioReplaceFinal")) vmGetEl("obvpmAudioReplaceFinal").checked = state.obvpmAudio.replaceFinal;
      if (vmGetEl("obvpmAudioIsolateVocals")) vmGetEl("obvpmAudioIsolateVocals").checked = state.obvpmAudio.isolateVocals;
      if (typeof window._vmUpdateObvpmAudioUi === "function") window._vmUpdateObvpmAudioUi();
    }
    if (ui.storyboardTitle !== undefined && vmGetEl("storyboardTitleInput")) {
      vmGetEl("storyboardTitleInput").value = ui.storyboardTitle;
    }
    if (ui.h3ScEnabled !== undefined || ui.obvpmEnabled !== undefined) {
      const wantH3 = ui.h3ScEnabled !== undefined ? Boolean(ui.h3ScEnabled) : Boolean(vmGetEl("h3ScEnabled")?.checked);
      const wantObvpm = ui.obvpmEnabled !== undefined ? Boolean(ui.obvpmEnabled) : Boolean(vmGetEl("obvpmEnabled")?.checked);
      if (wantH3) {
        onH3ScEnabledChange(true, { skipSave: true, syncPanel: true });
      } else {
        onH3ScEnabledChange(false, { skipSave: true, syncPanel: true });
        setObvpmEnabledState(wantObvpm);
      }
    }
    if (ui.h3ScProjectDir !== undefined) {
      state.h3ScProjectDir = String(ui.h3ScProjectDir || "");
      if (vmGetEl("h3ScProjectDir")) vmGetEl("h3ScProjectDir").value = state.h3ScProjectDir;
    }
    if (ui.h3ScProjectId !== undefined) {
      state.h3ScProjectId = String(ui.h3ScProjectId || "").trim();
    }
    if (ui.h3ScProjectId || ui.h3ScProjectDir) {
      Promise.resolve(refreshH3ScProjectsDropdown(state.h3ScProjectId || ""))
        .then(() => refreshH3SceneChainPanel(false))
        .catch(() => {});
    }
    if (ui.h3ScProject) {
      const pSel = vmGetEl("h3ScProjectSelect");
      if (pSel) {
        pSel.dataset.pendingValue = String(ui.h3ScProject);
        const pOpt = Array.from(pSel.options).find((o) => o.value === String(ui.h3ScProject));
        if (pOpt) pSel.value = pOpt.value;
      }
    }
    if (ui.h3ScDraftRes && vmGetEl("h3ScDraftRes")) {
      vmGetEl("h3ScDraftRes").value = String(ui.h3ScDraftRes);
      if (typeof window.updateH3ScUpscaleLabels === "function") window.updateH3ScUpscaleLabels();
    }
    if (ui.h3ScDraftTurboMode && vmGetEl("h3ScDraftTurboMode")) {
      vmGetEl("h3ScDraftTurboMode").value = String(ui.h3ScDraftTurboMode);
    }
    if (ui.h3ScOverlap !== undefined && vmGetEl("h3ScOverlap")) {
      vmGetEl("h3ScOverlap").value = String(ui.h3ScOverlap);
    }
    if (ui.h3ScUpscaleScale && vmGetEl("h3ScUpscaleScale")) {
      vmGetEl("h3ScUpscaleScale").value = String(ui.h3ScUpscaleScale);
    }
    if (ui.h3ScDenoise !== undefined && vmGetEl("h3ScDenoise")) {
      vmGetEl("h3ScDenoise").value = String(ui.h3ScDenoise);
    }
    if (ui.h3ScFinalCrf !== undefined && vmGetEl("h3ScFinalCrf")) {
      vmGetEl("h3ScFinalCrf").value = String(ui.h3ScFinalCrf);
    }
    if (ui.h3ScFinalExport && vmGetEl("h3ScFinalExport")) {
      vmGetEl("h3ScFinalExport").value = String(ui.h3ScFinalExport);
    }
    if (ui.h3TlMinDur !== undefined && vmGetEl("h3TlMinDur")) {
      vmGetEl("h3TlMinDur").value = String(ui.h3TlMinDur);
    }
    if (ui.h3TlMaxDur !== undefined && vmGetEl("h3TlMaxDur")) {
      vmGetEl("h3TlMaxDur").value = String(ui.h3TlMaxDur);
    }
    if (typeof ui.h3TlUseAudio === "boolean" && vmGetEl("h3TlUseAudio")) {
      vmGetEl("h3TlUseAudio").checked = ui.h3TlUseAudio;
    }
    if (ui.h3TlLines !== undefined && vmGetEl("h3TlLinesInput")) {
      vmGetEl("h3TlLinesInput").value = String(ui.h3TlLines);
    }
    if (ui.storyboardAudioMode && vmGetEl("storyboardAudioMode")) {
      vmGetEl("storyboardAudioMode").value = ui.storyboardAudioMode === "mute" ? "mute" : "native";
    }
    if (typeof syncStoryboardAudioModeUI === "function") {
      syncStoryboardAudioModeUI();
    }
    if (ui.storyboardMusicStyle !== undefined && vmGetEl("storyboardMusicStyleInput")) {
      vmGetEl("storyboardMusicStyleInput").value = ui.storyboardMusicStyle;
    }
    if (ui.aiShotCount && vmGetEl("aiShotCount")) {
      vmGetEl("aiShotCount").value = ui.aiShotCount;
    }
    if (ui.aiIdea !== undefined && vmGetEl("aiIdeaInput")) {
      vmGetEl("aiIdeaInput").value = ui.aiIdea;
    }
    if (ui.bgmPath !== undefined && vmGetEl("bgmPath")) {
      vmGetEl("bgmPath").value = ui.bgmPath;
    }
    if (Array.isArray(ui.scenes)) {
      state.scenes = ui.scenes;
    }

    // 3. Quick Clip
    if (ui.quickClip) {
      const qc = ui.quickClip;
      if (qc.title !== undefined && vmGetEl("quickTitleInput")) {
        vmGetEl("quickTitleInput").value = qc.title;
      }
      if (qc.prompt !== undefined && vmGetEl("quickPrompt")) {
        vmGetEl("quickPrompt").value = qc.prompt;
      }
      if (qc.duration !== undefined && vmGetEl("quickDuration")) {
        vmGetEl("quickDuration").value = qc.duration;
        updateQuickDurationButtons(qc.duration);
      }
      if (qc.first_frame) {
        state.quickClip.first_frame = qc.first_frame;
        const qFirstDrop = vmGetEl("quickFirstFrameDrop");
        if (qFirstDrop) {
          qFirstDrop.classList.add("has-image");
          qFirstDrop.innerHTML = `<img src="${escapeHtml(qc.first_frame)}" onerror="this.onerror=null; resetQuickFrame('first')"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetQuickFrame('first')">×</button>`;
        }
      }
      if (qc.last_frame) {
        state.quickClip.last_frame = qc.last_frame;
        const qLastDrop = vmGetEl("quickLastFrameDrop");
        if (qLastDrop) {
          qLastDrop.classList.add("has-image");
          qLastDrop.innerHTML = `<img src="${escapeHtml(qc.last_frame)}" onerror="this.onerror=null; resetQuickFrame('last')"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetQuickFrame('last')">×</button>`;
        }
      }
      if (qc.audio_enabled !== undefined && vmGetEl("chkQuickAudio")) {
        vmGetEl("chkQuickAudio").checked = !!qc.audio_enabled;
      }
      if (qc.audio_mode && ["native", "auto", "reference", "bgm", "mute"].includes(qc.audio_mode)) {
        state.quickClip.audio_mode = qc.audio_mode;
      } else if (qc.audio_enabled && qc.audio_file) {
        state.quickClip.audio_mode = "bgm";
      } else if (qc.audio_enabled) {
        state.quickClip.audio_mode = "auto";
      } else {
        state.quickClip.audio_mode = "native";
      }
      if (vmGetEl("quickAudioMode")) vmGetEl("quickAudioMode").value = state.quickClip.audio_mode;
      if (qc.dialogue_text !== undefined && vmGetEl("quickDialogueInput")) {
        vmGetEl("quickDialogueInput").value = qc.dialogue_text;
        state.quickClip.dialogue_text = qc.dialogue_text;
      }
      if (qc.dialogue_lang && vmGetEl("selQuickDialogueLang")) {
        vmGetEl("selQuickDialogueLang").value = qc.dialogue_lang;
        state.quickClip.dialogue_lang = qc.dialogue_lang;
      }
      syncQuickAudioModeUI();
      if (qc.audio_start !== undefined && vmGetEl("quickAudioStartSec")) {
        vmGetEl("quickAudioStartSec").value = qc.audio_start;
      }
      if (qc.audio_file) {
        state.quickClip.audio_file = qc.audio_file;
        state.quickClip.audio_filename = qc.audio_filename || qc.audio_file.split("/").pop();
        state.quickClip.audio_volume = qc.audio_volume !== undefined ? parseFloat(qc.audio_volume) : 1.0;
        const badge = vmGetEl("quickAudioBadge");
        const clearBtn = vmGetEl("btnClearQuickAudio");
        const controls = vmGetEl("quickAudioControls");
        const volInput = vmGetEl("quickAudioVolume");
        if (badge) {
          badge.textContent = `🎵 ${state.quickClip.audio_filename}`;
          badge.style.display = "inline-block";
        }
        if (clearBtn) clearBtn.style.display = "inline-block";
        if (controls) controls.style.display = "block";
        if (volInput) {
          volInput.value = Math.round(state.quickClip.audio_volume * 100);
          updateQuickAudioVolumeDisplay(volInput.value);
        }
        loadQuickAudioWaveform(qc.audio_file);
      }
      state.quickClip.image_mode = qc.image_mode === "reference" ? "reference" : "first_frame";
      if (vmGetEl("quickImageMode")) vmGetEl("quickImageMode").value = state.quickClip.image_mode;
      syncImageModeHints("quick");
      state.quickClip.refpacks = Array.isArray(qc.refpacks) ? qc.refpacks : [];
      if (typeof window._vmRenderRefPacksPanel === "function") window._vmRenderRefPacksPanel("quick");
    }

    if (Array.isArray(ui.storyboardRefpacks)) {
      state.storyboardRefpacks = ui.storyboardRefpacks;
      if (typeof window._vmRenderRefPacksPanel === "function") window._vmRenderRefPacksPanel("storyboard");
    }

    // 3b. Long Clip
    if (ui.longClip) {
      const lc = ui.longClip;
      state.longClip.image_mode = lc.image_mode === "reference" ? "reference" : "first_frame";
      if (vmGetEl("longImageMode")) vmGetEl("longImageMode").value = state.longClip.image_mode;
      syncImageModeHints("long");
      state.longClip.refpacks = Array.isArray(lc.refpacks) ? lc.refpacks : [];
      if (typeof window._vmRenderRefPacksPanel === "function") window._vmRenderRefPacksPanel("long");
      if (lc.title !== undefined && vmGetEl("longTitleInput")) {
        vmGetEl("longTitleInput").value = lc.title;
      }
      if (lc.prompt !== undefined && vmGetEl("longPrompt")) {
        vmGetEl("longPrompt").value = lc.prompt;
      }
      if (lc.duration !== undefined && vmGetEl("longDuration")) {
        vmGetEl("longDuration").value = lc.duration;
        updateLongDurationButtons(lc.duration);
      }
      if (lc.audio_mode && ["native", "reference", "bgm", "mute"].includes(lc.audio_mode)) {
        state.longClip.audio_mode = lc.audio_mode;
      } else {
        state.longClip.audio_mode = lc.audio_file ? "reference" : "native";
      }
      if (vmGetEl("longAudioMode")) vmGetEl("longAudioMode").value = state.longClip.audio_mode;
      if (lc.dialogue_text !== undefined && vmGetEl("longDialogueInput")) {
        vmGetEl("longDialogueInput").value = lc.dialogue_text;
        state.longClip.dialogue_text = lc.dialogue_text;
      }
      if (lc.dialogue_lang && vmGetEl("selLongDialogueLang")) {
        vmGetEl("selLongDialogueLang").value = lc.dialogue_lang;
        state.longClip.dialogue_lang = lc.dialogue_lang;
      }
      syncLongAudioModeUI();
      if (lc.first_frame) {
        state.longClip.first_frame = lc.first_frame;
        const lFirstDrop = vmGetEl("longFirstFrameDrop");
        if (lFirstDrop) {
          lFirstDrop.classList.add("has-image");
          lFirstDrop.innerHTML = `<img src="${escapeHtml(lc.first_frame)}" onerror="this.onerror=null; resetLongFrame('first')"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLongFrame('first')">×</button>`;
        }
      }
      if (lc.last_frame) {
        state.longClip.last_frame = lc.last_frame;
        const lLastDrop = vmGetEl("longLastFrameDrop");
        if (lLastDrop) {
          lLastDrop.classList.add("has-image");
          lLastDrop.innerHTML = `<img src="${escapeHtml(lc.last_frame)}" onerror="this.onerror=null; resetLongFrame('last')"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLongFrame('last')">×</button>`;
        }
      }
      if (lc.audio_start !== undefined && vmGetEl("longAudioStartSec")) {
        vmGetEl("longAudioStartSec").value = lc.audio_start;
      }
      if (lc.audio_file) {
        state.longClip.audio_file = lc.audio_file;
        state.longClip.audio_filename = lc.audio_filename || lc.audio_file.split("/").pop();
        state.longClip.audio_volume = lc.audio_volume !== undefined ? parseFloat(lc.audio_volume) : 1.0;
        const badge = vmGetEl("longAudioBadge");
        const clearBtn = vmGetEl("btnClearLongAudio");
        const controls = vmGetEl("longAudioControls");
        const volInput = vmGetEl("longAudioVolume");
        if (badge) {
          badge.textContent = `🎵 ${state.longClip.audio_filename}`;
          badge.style.display = "inline-block";
        }
        if (clearBtn) clearBtn.style.display = "inline-block";
        if (controls) controls.style.display = "block";
        if (volInput) {
          volInput.value = Math.round(state.longClip.audio_volume * 100);
          updateLongAudioVolumeDisplay(volInput.value);
        }
        loadLongAudioWaveform(lc.audio_file);
      }
    }

    // 4. Lipsync Studio
    if (ui.lipsync) {
      const ls = ui.lipsync;
      if (ls.startSec !== undefined && vmGetEl("lipsyncStartSec")) {
        vmGetEl("lipsyncStartSec").value = ls.startSec;
      }
      if (ls.durationSec !== undefined && vmGetEl("lipsyncDurationSec")) {
        vmGetEl("lipsyncDurationSec").value = ls.durationSec;
      }
      if (ls.strength !== undefined && vmGetEl("lipsyncStrength")) {
        vmGetEl("lipsyncStrength").value = ls.strength;
      }
      if (ls.title !== undefined && vmGetEl("lipsyncTitleInput")) {
        vmGetEl("lipsyncTitleInput").value = ls.title;
      }
      if (ls.subjectName !== undefined && vmGetEl("lipsyncSubjectInput")) {
        vmGetEl("lipsyncSubjectInput").value = ls.subjectName;
      }
      if (ls.dialogueLang && vmGetEl("selLipsyncDialogueLang")) {
        vmGetEl("selLipsyncDialogueLang").value = ls.dialogueLang;
      }
      if (ls.dialogueText !== undefined && vmGetEl("lipsyncDialogueInput")) {
        vmGetEl("lipsyncDialogueInput").value = ls.dialogueText;
      }
      if (ls.prompt !== undefined && vmGetEl("lipsyncPrompt")) {
        vmGetEl("lipsyncPrompt").value = ls.prompt;
      }
      if (ls.cameraPreset && vmGetEl("selLipsyncCameraPreset")) {
        vmGetEl("selLipsyncCameraPreset").value = ls.cameraPreset;
      }
      if (ls.cut !== undefined && vmGetEl("lipsyncCutInput")) {
        vmGetEl("lipsyncCutInput").value = ls.cut;
      }
      if (ls.musicStyle !== undefined && vmGetEl("lipsyncMusicStyle")) {
        vmGetEl("lipsyncMusicStyle").value = ls.musicStyle;
      }
      if (typeof ls.alignPauses === "boolean" && vmGetEl("chkLipsyncAlignPauses")) {
        vmGetEl("chkLipsyncAlignPauses").checked = ls.alignPauses;
      }
      if (typeof ls.useDemucs === "boolean" && vmGetEl("chkLipsyncDemucs")) {
        vmGetEl("chkLipsyncDemucs").checked = ls.useDemucs;
      }
      if (typeof ls.useCaptions === "boolean" && vmGetEl("chkLipsyncCaptions")) {
        vmGetEl("chkLipsyncCaptions").checked = ls.useCaptions;
        const lsCaptionsBox = vmGetEl("lipsyncCaptionsBox");
        if (lsCaptionsBox) lsCaptionsBox.style.display = ls.useCaptions ? "flex" : "none";
      }
      if (ls.captionsText !== undefined && vmGetEl("lipsyncCaptionsText")) {
        vmGetEl("lipsyncCaptionsText").value = ls.captionsText;
      }
      if (ls.portrait_image) {
        state.lipsync.portrait_image = ls.portrait_image;
        const lsPortraitDrop = vmGetEl("lipsyncPortraitDrop");
        if (lsPortraitDrop) {
          lsPortraitDrop.classList.add("has-image");
          lsPortraitDrop.innerHTML = `<img src="${escapeHtml(ls.portrait_image)}" onerror="this.onerror=null; resetLipsyncFrame('portrait')"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncFrame('portrait')">×</button>`;
        }
      }
      if (ls.second_image) {
        state.lipsync.second_image = ls.second_image;
        const lsSecondDrop = vmGetEl("lipsyncSecondDrop");
        if (lsSecondDrop) {
          lsSecondDrop.classList.add("has-image");
          lsSecondDrop.innerHTML = `<img src="${escapeHtml(ls.second_image)}" onerror="this.onerror=null; resetLipsyncFrame('second')"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncFrame('second')">×</button>`;
        }
      }
      if (ls.audio_file) {
        state.lipsync.audio_file = ls.audio_file;
        state.lipsync.audio_filename = ls.audio_filename || ls.audio_file.split("/").pop();
        const drop = vmGetEl("lipsyncAudioDrop");
        const player = vmGetEl("lipsyncAudioPreview");
        if (drop) {
          drop.classList.add("has-audio");
          drop.innerHTML = `
            <span style="font-size:12px; color:var(--accent2); font-weight:600;">🎵 ${state.lipsync.audio_filename}</span>
            <button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncAudio()">×</button>
          `;
        }
        if (player) {
          player.src = ls.audio_file;
          player.style.display = "block";
        }
      }
      if (ls.bgm_file) {
        state.lipsync.bgm_file = ls.bgm_file;
        state.lipsync.bgm_filename = ls.bgm_filename || ls.bgm_file.split("/").pop();
        state.lipsync.bgm_volume = ls.bgm_volume !== undefined ? parseFloat(ls.bgm_volume) : 0.25;
        const badge = vmGetEl("lipsyncBgmBadge");
        const clearBtn = vmGetEl("btnClearLipsyncBgm");
        const controls = vmGetEl("lipsyncBgmControls");
        const player = vmGetEl("lipsyncBgmPreview");
        const volInput = vmGetEl("lipsyncBgmVolume");
        if (badge) {
          badge.textContent = `🎵 ${state.lipsync.bgm_filename}`;
          badge.style.display = "inline-block";
        }
        if (clearBtn) clearBtn.style.display = "inline-block";
        if (controls) controls.style.display = "flex";
        if (player) {
          player.src = ls.bgm_file;
          player.volume = state.lipsync.bgm_volume;
        }
        if (volInput) {
          volInput.value = Math.round(state.lipsync.bgm_volume * 100);
          updateBgmVolumeDisplay(volInput.value);
        }
      }
    }

    // 5. Active Tab & Mode
    // If the last active tab was player or models, restore the actual creative mode tab (quick, storyboard, lipsync)
    let targetTab = ui.activeTab;
    if (targetTab === "player" || targetTab === "models" || !targetTab) {
      const modeToTab = { director: "storyboard", quick: "quick", lipsync: "lipsync" };
      targetTab = modeToTab[ui.activeMode] || "quick";
    }
    const tabBtn = document.querySelector(`.tabs button[data-tab="${targetTab}"]`);
    if (tabBtn) {
      tabBtn.click();
    } else {
      document.querySelector('.tabs button[data-tab="quick"]')?.click();
    }
  } finally {
    state._restoringUi = false;
  }
  if (localIsNewer) {
    _pendingServerUiSync = ui;
    _flushServerUiState(false);
  }
}

// --- Project File Save & Load ---
async function saveProjectFile() {
  try {
    const projectData = {
      app: "tA-VideoMaker",
      format_version: "1.0",
      saved_at: new Date().toISOString(),
      ui_state: collectUiState()
    };
    const title = (vmGetEl("storyboardTitleInput")?.value || "").trim() ||
                  (vmGetEl("lipsyncTitleInput")?.value || "").trim() ||
                  (vmGetEl("quickTitleInput")?.value || "").trim() ||
                  "video_project";
    const safeTitle = title.replace(/[^a-zA-Z0-9_\-\u00C0-\u017F]+/g, "_").substring(0, 50);
    const loadedName = String(state.loadedProjectFilename || "").trim();
    const filename = (loadedName && loadedName.toLowerCase().endsWith(".tav.json"))
      ? loadedName
      : `${safeTitle}.tav.json`;
    state.loadedProjectFilename = filename;
    const projectDir = (vmGetEl("h3ScProjectDir")?.value || "").trim();

    if (projectDir) {
      try {
        const resp = await fetch("/api/video/project/save", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            project_dir: projectDir,
            filename,
            project_data: projectData,
          }),
        });
        const data = await resp.json();
        if (resp.ok && data && data.ok) {
          showToast(
            currentLang === "en"
              ? `Project saved to: ${data.path}`
              : `Projekt gespeichert unter: ${data.path}`,
            "success",
            5500
          );
          return;
        }
        showToast(
          (currentLang === "en" ? "Save to Project Folder failed (using browser download): " : "Speichern im Project Folder fehlgeschlagen (nutze Browser-Download): ") + (data?.error || ""),
          "warning",
          5500
        );
      } catch (_saveErr) {
        // Fall through to browser download fallback.
      }
    }

    const blob = new Blob([JSON.stringify(projectData, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }, 150);

    showToast(t("projectSavedToast"), "success");
  } catch (err) {
    showToast(t("projectSaveError") + err, "error");
  }
}

function loadProjectFile(file) {
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (e) => {
    try {
      const data = JSON.parse(e.target.result);
      const ui = data.ui_state || data;
      if (!ui || typeof ui !== "object") {
        throw new Error(t("invalidProjectFormat"));
      }
      ui.saved = true;
      state.loadedProjectFilename = String(file.name || "").trim();
      restoreUiState(ui);
      renderScenes();
      saveUiState();
      showToast(t("projectLoadedToast") || `Projekt '${file.name}' erfolgreich geladen!`, "success");
    } catch (err) {
      showToast((t("projectLoadError") || "Fehler beim Laden der Projektdatei: ") + err.message, "error");
    }
  };
  reader.readAsText(file);
}

// --- Config Handling ---
async function loadServerConfig() {
  try {
    const res = await fetch("/api/video/config");
    if (res.ok) {
      state.config = await res.json();
      const _cfgLang = (localStorage.getItem("studio_lang") || document.documentElement.lang || localStorage.getItem("tavideomaker.lang") || state.config.language || "de").toLowerCase();
      currentLang = _cfgLang.startsWith("en") ? "en" : "de";
      applyTheme(state.config.theme || "dark");
    }
  } catch (err) {
    console.warn("Could not load server config:", err);
  }
}

function applyTheme() {}

// --- Tab Switching ---
function initTabs() {
  document.querySelectorAll(".tabs button").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tabs button").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const tab = btn.getAttribute("data-tab");
      state.activeTab = tab;

      // Sync left mode switch highlight
      const modeMap = { storyboard: "director", quick: "quick", morph: "morph", longclip: "longclip", lipsync: "lipsync" };
      if (modeMap[tab]) {
        state.activeMode = modeMap[tab];
        document.querySelectorAll("#vm_modeSeg button").forEach(b => {
          b.classList.toggle("active", b.getAttribute("data-mode") === modeMap[tab]);
        });
      }

      document.querySelectorAll("#moduleVideoView .tab-pane").forEach(pane => pane.style.display = "none");
      const targetPane = vmGetEl("tabContent" + tab.charAt(0).toUpperCase() + tab.slice(1));
      if (targetPane) targetPane.style.display = "block";

      if (tab === "quick" || tab === "morph" || tab === "longclip") {
        if (typeof window.mountH3TwoPassForTab === "function") window.mountH3TwoPassForTab(tab);
      }

      if (tab === "quick") {
        setTimeout(() => {
          renderQuickWaveformCanvas();
        }, 50);
      }

      if (tab === "longclip") {
        setTimeout(() => {
          renderLongWaveformCanvas();
        }, 50);
      }

      if (tab === "player") {
        const player = vmGetEl("studioVideoPlayer");
        if (player && (!player.src || player.src.endsWith("/") || player.src === window.location.href)) {
          fetch("/api/video/media").then(r => r.json()).then(data => {
            if (data && data.items && data.items.length > 0) {
              const latest = data.items.find(x => {
                const n = (x && x.name) || "";
                return n.endsWith(".mp4") || n.endsWith(".webm");
              });
              if (latest) {
                player.src = latest.url;
              }
            }
          }).catch(() => {});
        }
      }

      if (tab === "refpacks") {
        if (typeof window._vmRefreshRefPacks === "function") {
          window._vmRefreshRefPacks();
        }
      }

      if (tab === "models") {
        checkModels(false);
        loadExtensions();
      }

      if (typeof syncVmTabsDropdownActive === "function") syncVmTabsDropdownActive();
      saveUiState();
    });
  });

  // Responsive dropdown fallback for #vm_tabs (mirrors main header dropdown)
  const tabsBar = vmGetEl("tabsBar");
  const tabsNav = vmGetEl("tabs");
  const ddWrap = vmGetEl("tabsDropdownWrap");
  const ddBtn = vmGetEl("tabsDropdownBtn");
  const ddMenu = vmGetEl("tabsDropdownMenu");
  const ddIcon = vmGetEl("tabsDropdownIcon");
  const ddLabel = vmGetEl("tabsDropdownLabel");

  function syncVmTabsDropdownActive() {
    if (!tabsNav) return;
    const activeBtn = tabsNav.querySelector("button.active");
    if (!activeBtn) return;
    const svg = activeBtn.querySelector("svg");
    const lbl = activeBtn.querySelector(".vm-tab-label") || activeBtn.querySelector("span");
    if (ddIcon) ddIcon.innerHTML = svg ? svg.outerHTML : "";
    if (ddLabel && lbl) ddLabel.textContent = lbl.textContent;
    if (ddMenu) {
      const activeTab = activeBtn.getAttribute("data-tab");
      ddMenu.querySelectorAll(".studio-nav-dropdown-item").forEach((item) => {
        item.classList.toggle("active", item.dataset.tab === activeTab);
      });
    }
  }

  function rebuildVmTabsDropdownMenu() {
    if (!ddMenu || !tabsNav) return;
    ddMenu.innerHTML = "";
    tabsNav.querySelectorAll("button[data-tab]").forEach((btn) => {
      const tabId = btn.getAttribute("data-tab");
      const item = document.createElement("button");
      item.type = "button";
      item.className = "studio-nav-dropdown-item" + (btn.classList.contains("active") ? " active" : "");
      item.dataset.tab = tabId;
      item.setAttribute("role", "option");
      const svg = btn.querySelector("svg");
      const lbl = btn.querySelector(".vm-tab-label") || btn.querySelector("span");
      item.innerHTML = `${svg ? svg.outerHTML : ""}<span>${lbl ? lbl.textContent : tabId}</span>`;
      item.title = btn.getAttribute("title") || "";
      item.addEventListener("click", () => {
        ddMenu.hidden = true;
        if (ddBtn) ddBtn.setAttribute("aria-expanded", "false");
        btn.click();
      });
      ddMenu.appendChild(item);
    });
    syncVmTabsDropdownActive();
  }

  if (ddBtn && ddMenu) {
    ddBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const open = ddMenu.hidden;
      if (open) rebuildVmTabsDropdownMenu();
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

  let _vmTabsFullWidth = 0;
  function updateVmTabsCompact() {
    if (!tabsBar || !tabsNav) return;
    const avail = tabsBar.clientWidth;
    if (!avail) return;
    const isCompact = tabsBar.classList.contains("is-tabs-compact");
    if (!isCompact) {
      const needed = tabsNav.scrollWidth;
      if (needed > avail + 1) {
        _vmTabsFullWidth = needed;
        tabsBar.classList.add("is-tabs-compact");
      }
    } else if (_vmTabsFullWidth === 0) {
      tabsBar.classList.remove("is-tabs-compact");
      const needed = tabsNav.scrollWidth;
      _vmTabsFullWidth = needed;
      if (needed > avail + 1) {
        tabsBar.classList.add("is-tabs-compact");
      }
    } else if (avail >= _vmTabsFullWidth + 8) {
      tabsBar.classList.remove("is-tabs-compact");
    }
    syncVmTabsDropdownActive();
  }

  window._vmSyncTabsDropdown = () => {
    _vmTabsFullWidth = 0;
    rebuildVmTabsDropdownMenu();
    updateVmTabsCompact();
  };

  rebuildVmTabsDropdownMenu();
  if (typeof ResizeObserver === "function" && tabsBar) {
    const ro = new ResizeObserver(() => updateVmTabsCompact());
    ro.observe(tabsBar);
  }
  window.addEventListener("resize", updateVmTabsCompact);
  setTimeout(updateVmTabsCompact, 80);
}

// --- Mode Switch ---
function initModeSwitch() {
  const segBtns = document.querySelectorAll("#vm_modeSeg button");
  segBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      segBtns.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const mode = btn.getAttribute("data-mode");
      state.activeMode = mode;
      
      if (mode === "quick") {
        document.querySelector('.tabs button[data-tab="quick"]').click();
      } else if (mode === "morph") {
        document.querySelector('.tabs button[data-tab="morph"]').click();
      } else if (mode === "longclip") {
        document.querySelector('.tabs button[data-tab="longclip"]').click();
      } else if (mode === "lipsync") {
        document.querySelector('.tabs button[data-tab="lipsync"]').click();
      } else {
        document.querySelector('.tabs button[data-tab="storyboard"]').click();
      }
      saveUiState();
    });
  });
}

// --- Status & Hardware Polling ---
function updateH3TemporalDesmearUi(desmearReady) {
  const de = currentLang !== "en";
  const ready = Boolean(desmearReady);
  const desmearBadge = vmGetEl("h3TemporalDesmearBadge");
  const desmearChk = vmGetEl("chkH3TemporalDesmear");
  const desmearLbl = vmGetEl("lblH3TemporalDesmear");
  if (desmearChk) {
    desmearChk.disabled = !ready;
    if (!ready) desmearChk.checked = false;
  }
  if (desmearLbl) {
    desmearLbl.style.opacity = ready ? "1" : "0.55";
    desmearLbl.style.cursor = ready ? "" : "not-allowed";
    desmearLbl.title = ready
      ? (de
        ? "Optional (HyRo34 Minimax-H3-Temporal-Latent-Upscaler): Reduziert Motion Blur & Ghosting bei schnellen Bewegungen. Für ruhige/Lipsync-Clips auslassen."
        : "Optional (HyRo34 Minimax-H3-Temporal-Latent-Upscaler): Reduces motion blur & ghosting on fast motion. Leave off for calm/lipsync clips.")
      : (de
        ? "Node fehlt — unter Models / Nodes per Klick installierbar (Minimax-H3-Temporal-Latent-Upscaler)."
        : "Node missing — install with one click under Models / Nodes (Minimax-H3-Temporal-Latent-Upscaler).");
  }
  if (desmearBadge) {
    if (ready) {
      desmearBadge.textContent = de ? "Bereit" : "Ready";
      desmearBadge.style.color = "#22c55e";
    } else {
      desmearBadge.textContent = de ? "Fehlt" : "Missing";
      desmearBadge.style.color = "var(--mute)";
    }
  }
}

let _pollStatusInFlight = false;
async function pollStatus() {
  if (_pollStatusInFlight) return;
  _pollStatusInFlight = true;
  try {
    const res = await fetch("/api/video/status");
    if (!res.ok) throw new Error("Status failed");
    const data = await res.json();
    const wasComfyConnected = Boolean(state.comfyConnected);
    
    state.comfyConnected = data.comfy_alive;
    state.hardware = data.hardware;
    if (data.comfy_alive && !wasComfyConnected && typeof window._vmRefreshObvpmStatus === "function") {
      window._vmRefreshObvpmStatus();
    }

    const statusEl = vmGetEl("comfyStatus");
    const statusTextEl = vmGetEl("comfyStatusText");
    const gpuTextEl = vmGetEl("gpuText");

    if (data.hardware) {
      if (gpuTextEl) {
        gpuTextEl.textContent = `GPU: ${data.hardware.gpu_name} • ${data.hardware.vram_gb} GB VRAM`;
      }
      
      // Only apply detected hardware profile when ComfyUI is actually connected (never the offline 8 GB eco fallback)
      if (!state.hasRestoredUiState && !state.hardwareProfileAutoApplied && data.hardware.connected && data.hardware.profile) {
        state.hardwareProfileAutoApplied = true;
        vmGetEl("selProfile").value = data.hardware.profile;
        applyHardwareProfile(data.hardware.profile);
      }

      if (!state.modelsCheckedOnStartup) {
        const hasPathsConfigured = Boolean(
          (state.config.models_dir && state.config.models_dir.trim()) ||
          (state.config.comfy_dir && state.config.comfy_dir.trim()) ||
          state.config.setup_completed
        );

        if (!hasPathsConfigured) {
          state.modelsCheckedOnStartup = true;
          openSettingsModal(true);
        } else if (data.comfy_alive) {
          // Only run the automatic model check once ComfyUI is actually online,
          // so users who open StudioCockpit before ComfyUI never get a false
          // missing-models / download prompt while offline.
          state.modelsCheckedOnStartup = true;
          checkModels(true);
        }
      }
    }

    if (data.comfy_alive) {
      if (statusEl) statusEl.className = "status ok";
      if (statusTextEl) statusTextEl.textContent = t("comfyConnected");
      state.directorNodeReady = Boolean(data.minimax_node_installed);
      const retakeCard = vmGetEl("retakeStitchCard");
      if (retakeCard) {
        retakeCard.style.display = data.has_retake_stitch ? "block" : "none";
      }
      if (typeof data.has_temporal_upscaler === "boolean") {
        updateH3TemporalDesmearUi(data.has_temporal_upscaler);
      }

      if (data.minimax_node_installed === false && !state.autoFixAttempted) {
        state.autoFixAttempted = true;
        fetch("/api/video/comfy/auto_fix_director", { method: "POST" })
          .then(r => r.json())
          .then(res => {
            if (res.node_ready) {
              state.directorNodeReady = true;
              showToast(t("autoFixDirectorSuccess"), "success", 5000);
            } else if (res.needs_restart) {
              showToast(t("directorNeedsRestartPrompt"), "warn", 9000);
            }
          })
          .catch(e => console.log("[AutoFix] Check error:", e));
      }
    } else {
      if (statusEl) statusEl.className = "status bad";
      if (statusTextEl) statusTextEl.textContent = t("comfyDisconnected");
    }
  } catch (err) {
    const statusEl = vmGetEl("comfyStatus");
    const statusTextEl = vmGetEl("comfyStatusText");
    if (statusEl) statusEl.className = "status bad";
    if (statusTextEl) statusTextEl.textContent = t("comfyDisconnected");
  } finally {
    _pollStatusInFlight = false;
  }
}

// --- Hardware Profile Adaptation ---
function applyHardwareProfile(profile) {
  const selRes = vmGetEl("selResolution");
  const notice = vmGetEl("cardEcoNotice");
  if (!selRes) return;
  const isPortrait = (selRes.value || "").includes("portrait");

  if (profile === "eco") {
    selRes.value = isPortrait ? "480p_portrait" : "480p";
    if (notice) notice.style.display = "block";
    const selTarget = vmGetEl("selUpscaleTarget");
    if (selTarget && selTarget.value === "off") {
      selTarget.value = "1080p";
      updateUpscaleEngineVisibility();
    }
  } else if (profile === "balanced") {
    selRes.value = isPortrait ? "720p_portrait" : "720p";
    if (notice) notice.style.display = "none";
  } else {
    // Ultra (e.g. RTX 3090 / 24 GB VRAM)
    selRes.value = isPortrait ? "1080p_portrait" : "1080p";
    if (notice) notice.style.display = "none";
  }
  saveUiState();
}

// --- Config Sync Helper ---
async function syncAndSaveModelsDir(newDir) {
  if (!newDir) return;
  state.config.models_dir = newDir;
  const cfgInput = vmGetEl("cfgModelsDir");
  if (cfgInput) cfgInput.value = newDir;
  try {
    await fetch("/api/video/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ models_dir: newDir })
    });
  } catch (e) {
    console.warn("Could not sync models_dir to config:", e);
  }
}

// --- Folder Browser Helper ---
async function handleBrowseFolder(inputElId, onSelectCallback = null) {
  const currentVal = vmGetEl(inputElId).value.trim();
  try {
    const res = await fetch("/api/video/browse_folder", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ initial_dir: currentVal })
    });
    if (!res.ok) return;
    const data = await res.json();
    if (data.ok && data.path) {
      vmGetEl(inputElId).value = data.path;
      if (onSelectCallback) onSelectCallback(data.path, data.free_space_gb);
    }
  } catch (err) {
    console.error("Browse folder failed:", err);
  }
}

// --- Pre-Flight Model Verification ---
function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function getSelectedModelTier() {
  const sel = vmGetEl("modelTierSelect");
  return (sel && sel.value) ? sel.value : "minimax_h3";
}

async function checkModels(showModalIfMissing = true, tierOverride = null) {
  try {
    const tier = tierOverride || getSelectedModelTier();
    const customDir = state.config.models_dir ? `&custom_dir=${encodeURIComponent(state.config.models_dir)}` : "";
    const res = await fetch(`/api/video/models/check?tier=${encodeURIComponent(tier)}${customDir}`);
    if (!res.ok) return;
    const data = await res.json();

    const container = vmGetEl("modelStatusContainer");
    const optMissing = data.optional_missing_models || [];
    const optPresent = data.optional_present_models || [];
    let optionalHtml = "";
    if (optMissing.length > 0 || optPresent.length > 0) {
      const optRows = [
        ...optPresent.map(m => `
          <div class="model-item">
            <div>
              <b>${escapeHtml(m.title)}</b><br>
              <span style="font-size:11px; color:var(--mute);">${escapeHtml(m.description || "")}</span>
            </div>
            <div style="display:flex; align-items:center; gap:8px;">
              <span class="model-size">${m.size_gb} GB</span>
              <span style="background:rgba(51,214,166,0.15); color:var(--accent2); padding:3px 8px; border-radius:4px; font-size:11px; font-weight:600; white-space:nowrap;">${t("installedBadge")}</span>
            </div>
          </div>
        `),
        ...optMissing.map(m => `
          <div class="model-item">
            <div>
              <b>${escapeHtml(m.title)}</b><br>
              <span style="font-size:11px; color:var(--mute);">${escapeHtml(m.description || "")}</span>
            </div>
            <div style="display:flex; align-items:center; gap:8px;">
              <span class="model-size">${m.size_gb} GB</span>
              <button class="secondary" style="padding:4px 10px; font-size:11px; white-space:nowrap;" onclick="downloadOptionalModel('${escapeHtml(m.model_key || m.name)}', this)">⬇ Download</button>
            </div>
          </div>
        `),
      ].join("");
      optionalHtml = `
        <div style="margin-top:14px; padding-top:12px; border-top:1px solid var(--border);">
          <div style="font-size:12px; font-weight:600; color:var(--text); margin-bottom:8px;">
            ${currentLang === "de" ? "Optionale Addons &amp; LoRAs" : "Optional Addons &amp; LoRAs"}
          </div>
          <div class="model-list">${optRows}</div>
        </div>
      `;
    }

    if (data.is_ready) {
      container.innerHTML = `
        <div style="color:var(--accent2); font-weight:600; padding:12px; background:rgba(51,214,166,0.1); border-radius:8px; border:1px solid var(--accent2);">
          ✅ ${t("allModelsReady")}
        </div>
        <p style="font-size:12px; color:var(--mute); margin-top:8px;">
          ${t("modelsPresentNotice")} <br><code>${data.target_dir}</code>
        </p>
        ${optionalHtml}
      `;
      if (showModalIfMissing) {
        showToast(`${t("allModelsReady")}${data.target_dir ? ` (${data.target_dir})` : ""}`, "success", 5000);
      }
    } else {
      let missingHtml = data.missing_models.map(m => `
        <div class="model-item">
          <div>
            <b>${m.title}</b><br>
            <span style="font-size:11px; color:var(--mute);">${m.description}</span>
          </div>
          <div class="model-size">${m.size_gb} GB</div>
        </div>
      `).join("");

      container.innerHTML = `
        <div style="color:var(--warn); margin-bottom:10px; font-weight:600;">
          ${t("missingModelsNotice", { missing: data.missing_count, total: data.total_models })}
        </div>
        <div class="model-list">${missingHtml}</div>
        <div style="margin-top:10px; font-size:13px;">
          ${t("targetFolderLabel")} <code>${data.target_dir}</code><br>
          ${t("modelSizeLabel")} <b>${data.total_download_size_gb} GB</b> • ${t("freeDiskLabel")} <b>${data.free_space_gb} GB</b>
        </div>
        <button class="primary" style="margin-top:12px;" onclick="window.vmOpenDownloadModal && window.vmOpenDownloadModal()">${t("btnOpenDownloadDialog")}</button>
        ${optionalHtml}
      `;

      if (showModalIfMissing && data.missing_models.length > 0) {
        showModelModal(data);
      } else if (showModalIfMissing) {
        showToast(t("allModelsReady"), "info", 4000);
      }
    }
  } catch (err) {
    console.error("Model check failed:", err);
    if (showModalIfMissing) {
      showToast((currentLang === "de" ? "Modellprüfung fehlgeschlagen: " : "Model check failed: ") + err, "error", 6000);
    }
  }
}

function showModelModal(data) {
  state.activeDownloadTier = data.tier || getSelectedModelTier();
  const modal = vmGetEl("modelModal");
  const list = vmGetEl("modalMissingList");
  
  const gpuNotice = vmGetEl("modalGpuNotice");
  if (state.hardware) {
    gpuNotice.textContent = t("gpuOptimalNotice", {
      gpu: state.hardware.gpu_name,
      vram: state.hardware.vram_gb
    });
  }

  vmGetEl("modalTargetDirInput").value = data.target_dir;

  list.innerHTML = data.missing_models.map(m => `
    <div class="model-item">
      <div>
        <b>${escapeHtml(m.title)}</b><br>
        <span style="font-size:11px; color:var(--mute);">${escapeHtml(m.name)}</span>
      </div>
      <div class="model-size">${escapeHtml(String(m.size_gb ?? ""))} GB</div>
    </div>
  `).join("");

  vmGetEl("modalTotalSize").textContent = `${data.total_download_size_gb} GB`;
  vmGetEl("modalFreeDisk").textContent = `${data.free_space_gb} GB`;

  const verdict = vmGetEl("modalSpaceVerdict");
  if (data.has_sufficient_space) {
    verdict.style.color = "var(--accent2)";
    verdict.textContent = t("diskOk");
    vmGetEl("btnConfirmDownload").disabled = false;
  } else {
    verdict.style.color = "var(--danger)";
    verdict.textContent = t("diskWarning");
    vmGetEl("btnConfirmDownload").disabled = true;
  }

  modal.classList.add("show");
}

function openDownloadModal() {
  checkModels(true);
}

async function downloadOptionalModel(modelName, btnEl) {
  const tier = getSelectedModelTier();
  const origText = btnEl ? btnEl.textContent : "";
  if (btnEl) {
    btnEl.disabled = true;
    btnEl.textContent = "⏳ 0%";
  }
  try {
    const res = await fetch("/api/video/models/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tier, model_name: modelName }),
    });
    const d = await res.json();
    if (!res.ok || !d.ok) {
      showToast(d.error || t("downloadStartError"), "error", 7000);
      if (btnEl) {
        btnEl.disabled = false;
        btnEl.textContent = origText;
      }
      return;
    }
    const timer = setInterval(async () => {
      try {
        const pRes = await fetch("/api/video/models/download_progress");
        if (!pRes.ok) return;
        const prog = await pRes.json();
        if (btnEl) btnEl.textContent = `⏳ ${prog.progress_pct}%`;
        if (prog.done) {
          clearInterval(timer);
          showToast(t("modelDownloadedToast", { model: modelName }), "success", 5000);
          checkModels(false);
        } else if (prog.error) {
          clearInterval(timer);
          showToast(prog.error, "error", 7000);
          if (btnEl) {
            btnEl.disabled = false;
            btnEl.textContent = origText;
          }
        }
      } catch (_) {}
    }, 1000);
  } catch (err) {
    showToast(t("downloadFailedToast") + err, "error", 7000);
    if (btnEl) {
      btnEl.disabled = false;
      btnEl.textContent = origText;
    }
  }
}

// --- ComfyUI Extensions & Nodes Management ---
async function loadExtensions(manual = false) {
  const container = vmGetEl("extensionListContainer");
  if (!container) return;

  const checkBtn = vmGetEl("btnCheckExtensions");
  const origBtnText = checkBtn ? checkBtn.textContent : "";
  if (checkBtn) {
    checkBtn.disabled = true;
    checkBtn.textContent = currentLang === "de" ? "Prüfe..." : "Checking...";
  }

  try {
    const res = await fetch(`/api/video/comfy/extensions?_=${Date.now()}`, { cache: "no-store" });
    if (!res.ok) throw new Error("Status failed");
    const data = await res.json();
    const exts = data.extensions || [];
    if (typeof window._vmRefreshRefPacks === "function") {
      window._vmRefreshRefPacks();
    }

    if (exts.length === 0) {
      container.innerHTML = `<span style="font-size:12px; color:var(--mute);">No extensions detected.</span>`;
      return;
    }

    const anyNeedsRestart = exts.some(e => e.needs_restart);
    if (typeof window.setComfyRestartNeeded === "function") {
      window.setComfyRestartNeeded(anyNeedsRestart, "video_ext");
    }
    const restartBtnHtml = `
      <div style="display:flex; justify-content:flex-start; align-items:center; margin-top:10px; padding-top:8px; border-top:1px solid var(--border);">
        <span style="font-size:11px; color:${anyNeedsRestart ? '#fbbf24' : 'var(--mute)'}; font-weight:${anyNeedsRestart ? '600' : '400'};">${anyNeedsRestart ? '⚠️ ' : ''}${t("restartComfyNotice")}</span>
      </div>
    `;

    container.innerHTML = exts.map((ext, idx) => {
      const isInstalled = ext.installed;
      const needsRestart = ext.needs_restart;
      const requiredBadge = ext.required
        ? `<span style="background:rgba(255,77,77,0.15); color:var(--danger); padding:2px 6px; border-radius:3px; font-size:10px; font-weight:700; margin-left:6px;">${currentLang === "de" ? "Erforderlich" : "Required"}</span>`
        : "";
      let statusBadge = "";
      if (isInstalled) {
        statusBadge = `<span style="background:rgba(51,214,166,0.15); color:var(--accent2); padding:3px 8px; border-radius:4px; font-size:11px; font-weight:600;">${t("installedBadge")}</span>`;
      } else if (needsRestart) {
        statusBadge = `<span style="background:rgba(245,158,11,0.15); color:#f59e0b; padding:3px 8px; border-radius:4px; font-size:11px; font-weight:600;" title="${currentLang === "de" ? "Dateien sind im custom_nodes Ordner vorhanden. Bitte ComfyUI neu starten!" : "Files present in custom_nodes folder. Please restart ComfyUI!"}">${currentLang === "de" ? "Neustart nötig 🔄" : "Restart needed 🔄"}</span>`;
      } else {
        statusBadge = `<button class="primary btn-install-ext" id="btnInstallExt_${idx}" data-repo="${vmEscHtml(ext.repo_url)}" data-folder="${vmEscHtml(ext.folder)}" style="padding:4px 10px; font-size:11px;">${vmEscHtml(t("btnInstallNode"))}</button>`;
      }

      return `
        <div style="background:var(--panel-bg); border:1px solid ${!isInstalled && ext.required ? 'var(--danger)' : 'var(--border)'}; border-radius:6px; padding:10px 14px; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center;">
          <div>
            <b style="font-size:13px; color:var(--text);">${vmEscHtml(ext.title)}</b>${requiredBadge}
            <span style="font-size:11px; color:var(--mute); margin-left:8px;">custom_nodes/${vmEscHtml(ext.folder)}</span>
            <div style="font-size:11px; color:var(--mute); margin-top:2px;">${vmEscHtml(ext.description)}</div>
          </div>
          <div>${statusBadge}</div>
        </div>
      `;
    }).join("") + restartBtnHtml;
    container.querySelectorAll(".btn-install-ext").forEach((btn) => {
      btn.addEventListener("click", () => {
        installExtension(btn.dataset.repo || "", btn.dataset.folder || "", btn.id);
      });
    });
    if (manual) {
      showToast(
        anyNeedsRestart
          ? (currentLang === "de" ? "Status aktualisiert — ComfyUI-Neustart noch ausstehend." : "Status updated — ComfyUI restart still needed.")
          : (currentLang === "de" ? "Extension-Status aktualisiert ✅" : "Extension status updated ✅"),
        anyNeedsRestart ? "warn" : "success",
        3000
      );
    }
  } catch (err) {
    container.innerHTML = "";
    const errEl = document.createElement("span");
    errEl.style.cssText = "font-size:12px; color:var(--danger);";
    errEl.textContent = `Error loading extensions: ${err}`;
    container.appendChild(errEl);
  } finally {
    if (checkBtn) {
      checkBtn.disabled = false;
      checkBtn.textContent = origBtnText || t("btnCheckNow");
    }
  }
}

async function restartComfyUI(btnId) {
  const btn = btnId ? vmGetEl(btnId) : null;
  if (btn) {
    btn.disabled = true;
    btn.textContent = t("restartingComfy");
  }
  showToast(t("restartingComfy"), "info", 5000);
  try {
    const res = await fetch("/api/video/comfy/restart", { method: "POST" });
    const data = await res.json();
    if (data.ok) {
      showToast(data.message || t("restartingComfySuccess") || "ComfyUI was successfully restarted! ✅", "success", 5000);
      loadExtensions();
      pollStatus();
    } else {
      showToast(data.message || t("restartingComfyManualNotice") || "Automatic restart unavailable. Please restart ComfyUI manually.", "warn", 7000);
    }
  } catch (err) {
    showToast((currentLang === "de" ? "Neustart fehlgeschlagen: " : "Restart failed: ") + err, "error");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = t("btnRestartComfy");
    }
  }
}

async function installExtension(repoUrl, folderName, btnId) {
  const btn = vmGetEl(btnId);
  if (btn) {
    btn.disabled = true;
    btn.textContent = t("installingNode");
  }

  try {
    const res = await fetch("/api/video/comfy/install_extension", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ repo_url: repoUrl, folder: folderName })
    });
    const data = await res.json();
    if (data.ok) {
      showToast(data.message || t("extensionInstalled"), "success", 6000);
      loadExtensions();
    } else {
      showToast(t("extensionInstallError") + " " + (data.error || ""), "error", 7000);
      if (btn) {
        btn.disabled = false;
        btn.textContent = t("btnInstallNode");
      }
    }
  } catch (err) {
    showToast(t("extensionInstallError") + " " + err, "error", 7000);
    if (btn) {
      btn.disabled = false;
      btn.textContent = t("btnInstallNode");
    }
  }
}

// --- Start Background Download ---
async function startModelDownload() {
  const targetDir = vmGetEl("modalTargetDirInput").value.trim();
  if (targetDir) {
    await syncAndSaveModelsDir(targetDir);
  }

  vmGetEl("btnConfirmDownload").disabled = true;
  vmGetEl("btnCancelModal").disabled = false;
  vmGetEl("modalDownloadProgressBox").style.display = "block";

  try {
    const tier = state.activeDownloadTier || getSelectedModelTier();
    const res = await fetch("/api/video/models/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tier, target_dir: targetDir })
    });
    if (!res.ok) {
      const err = await res.json();
      showToast(err.error || t("downloadStartError"), "error");
      vmGetEl("btnConfirmDownload").disabled = false;
      vmGetEl("btnCancelModal").disabled = false;
      return;
    }

    const timer = setInterval(async () => {
      const pRes = await fetch("/api/video/models/download_progress");
      if (!pRes.ok) return;
      const prog = await pRes.json();

      vmGetEl("dlProgressBar").style.width = prog.progress_pct + "%";
      vmGetEl("dlCurrentFile").textContent = prog.current_file || t("initializing");
      vmGetEl("dlStats").textContent = `${prog.progress_pct}% • ${prog.speed_mbps} MB/s`;

      if (prog.done) {
        clearInterval(timer);
        vmGetEl("modelModal").classList.remove("show");
        showToast(t("allModelsReady"), "success", 6000);
        checkModels(false);
      } else if (prog.error) {
        clearInterval(timer);
        showToast(prog.error, "error", 7000);
        vmGetEl("btnCancelModal").disabled = false;
      }
    }, 1000);

  } catch (err) {
    showToast(t("connectionError") + err, "error");
    vmGetEl("btnCancelModal").disabled = false;
  }
}

// --- Settings Dialog Logic ---
function openSettingsModal(isFirstRun = false) {
  if (isFirstRun) return;
  const btn = document.getElementById("btnSettings");
  if (btn) btn.click();
}

function initSettingsModal() {}

// --- Drag & Drop Helper ---
function attachDropHandler(element, onFileDropped) {
  if (!element) return;
  element.addEventListener("dragover", (e) => {
    e.preventDefault();
    e.stopPropagation();
    element.classList.add("dragover");
  });
  element.addEventListener("dragleave", (e) => {
    e.preventDefault();
    e.stopPropagation();
    element.classList.remove("dragover");
  });
  element.addEventListener("drop", async (e) => {
    e.preventDefault();
    e.stopPropagation();
    element.classList.remove("dragover");
    const files = e.dataTransfer.files;
    if (files && files.length > 0 && files[0].type.startsWith("image/")) {
      await onFileDropped(files[0]);
    }
  });
}

// --- Image Upload Helpers ---
async function uploadImageFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = async () => {
      try {
        const res = await fetch("/api/video/upload_image", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            filename: file.name,
            image_base64: reader.result,
          })
        });
        const data = await res.json();
        if (data.ok) resolve(data.url);
        else reject(data.error);
      } catch (err) {
        reject(err);
      }
    };
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

function triggerSceneImageUpload(idx, type) {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = "image/*";
  input.onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const url = await uploadImageFile(file);
      if (type === "first") {
        state.scenes[idx].first_frame = url;
      } else {
        state.scenes[idx].last_frame = url;
      }
      renderScenes();
    } catch (err) {
      showToast(t("imageUploadFailed") + err, "error");
    }
  };
  input.click();
}

function removeSceneFrame(idx, type) {
  if (type === "first") {
    state.scenes[idx].first_frame = null;
  } else {
    state.scenes[idx].last_frame = null;
  }
  renderScenes();
}

// --- Storyboard Rendering ---
function renderScenes(skipSave = false) {
  const container = vmGetEl("sceneList");
  container.innerHTML = "";

  if (!state.scenes || state.scenes.length === 0) {
    const emptyNotice = document.createElement("div");
    emptyNotice.className = "scene-empty-notice";
    emptyNotice.style.cssText = "padding:28px 16px; text-align:center; color:var(--mute); background:var(--panel-bg); border:1px dashed var(--border); border-radius:8px; font-size:13px; margin:10px 0;";
    emptyNotice.innerHTML = `<span>🎬 ${t("emptyStoryboardHint") || (currentLang === "de" ? "Keine Szenen im Storyboard. Klicke auf '+ Neue Szene', 'Standard wiederherstellen' oder füge Clips aus dem Lipsync Studio hinzu." : "No scenes in storyboard. Click '+ Add Scene', 'Reset Defaults' or add clips from Lipsync Studio.")}</span>`;
    container.appendChild(emptyNotice);
    saveUiState();
    return;
  }

  renumberScenes();

  state.scenes.forEach((sc, idx) => {
    const isEnabled = sc.enabled !== false;
    const card = document.createElement("div");
    card.className = "scene-card" + (sc.from_prev ? " connected" : "") + (isEnabled ? "" : " scene-disabled");
    card.setAttribute("data-scene-id", String(sc.id || (idx + 1)));
    
    // First frame block
    let firstFrameContent = "";
    if (sc.from_prev && idx > 0) {
      firstFrameContent = `<div class="frame-auto-badge">${t("autoLinkedBadge")}</div>`;
    } else if (sc.first_frame) {
      firstFrameContent = `<img src="${escapeHtml(sc.first_frame)}" onerror="this.onerror=null; removeSceneFrame(${idx}, 'first')"><button class="btn-remove-frame" onclick="event.stopPropagation(); removeSceneFrame(${idx}, 'first')">×</button>`;
    } else {
      firstFrameContent = `<span style="font-size:11px; color:var(--mute);">${t("dropImagePrompt")}</span>`;
    }

    // Last frame block
    let lastFrameContent = "";
    if (sc.last_frame) {
      lastFrameContent = `<img src="${escapeHtml(sc.last_frame)}" onerror="this.onerror=null; removeSceneFrame(${idx}, 'last')"><button class="btn-remove-frame" onclick="event.stopPropagation(); removeSceneFrame(${idx}, 'last')">×</button>`;
    } else {
      lastFrameContent = `<span style="font-size:11px; color:var(--mute);">${t("dropImagePrompt")}</span>`;
    }

    const isObvpmUi = Boolean(vmGetEl("obvpmEnabled")?.checked);
    const playBtnHtml = sc.video_url
      ? `<span class="scene-standalone-clip-ui" style="display:${isObvpmUi ? "none" : "inline-flex"}; align-items:center; gap:4px;">
           <button class="secondary" style="padding:4px 10px; font-size:11px;" onclick="playClip('${sc.video_url}', true)">▶ Play</button>
           <button class="btn-mini" style="padding:4px 6px; font-size:11px; color:var(--danger);" onclick="clearSceneVideo(${idx})" title="${currentLang === "en" ? "Clear linked clip preview from this scene" : "Verknüpfte Clip-Vorschau aus dieser Szene entfernen"}">✕</button>
         </span>`
      : "";

    const scIsRef = (sc.image_mode === "reference");
    const enableLabel = currentLang === "en" ? "Render" : "Rendern";
    const enableTip = currentLang === "en"
      ? "Include this scene when rendering the Storyboard / OBVPM chain"
      : "Diese Szene beim Rendern des Storyboards / der OBVPM-Kette berücksichtigen";
    const skippedSuffix = isEnabled ? "" : (currentLang === "en" ? " (skipped)" : " (deaktiviert)");
    const cleanTitle = String(sc.title || "").replace(/^(?:Scene|Szene)\s+\d+\s*:\s*/i, "").trim();
    const titlePlaceholder = currentLang === "en" ? "Scene title…" : "Szenentitel…";
    const titleTooltip = currentLang === "en" ? "Click to edit scene title" : "Klicken, um den Szenentitel zu bearbeiten";
    card.innerHTML = `
      <div class="scene-head">
        <span class="scene-badge">
          <span class="scene-badge-num">#${idx + 1} •</span>
          <input type="text" class="scene-title-input" value="${escapeHtml(cleanTitle)}" placeholder="${titlePlaceholder}" title="${titleTooltip}" onchange="updateSceneTitle(${idx}, this.value)" />
          ${skippedSuffix ? `<span class="scene-badge-suffix">${skippedSuffix}</span>` : ""}
        </span>
        <div class="scene-actions">
          <label class="check scene-enable-toggle" title="${enableTip}">
            <input type="checkbox" ${isEnabled ? "checked" : ""} onchange="updateSceneEnabled(${idx}, this.checked)">
            <span>${enableLabel}</span>
          </label>
          ${playBtnHtml}
          <button type="button" class="btn-mini" style="padding:2px 7px; font-size:10px; line-height:1.2; color:#f8fafc;" onclick="event.stopPropagation(); jumpToH3SceneManagerTile(${Number(sc.id || (idx + 1))})" title="${currentLang === "en" ? "Jump back up to this scene in the H3 Scene Manager" : "Zurück nach oben zur Szene im H3 Scene Manager springen"}">▲</button>
          <button class="btn-mini" onclick="deleteScene(${idx})">${t("deleteScene")}</button>
        </div>
      </div>
      <div class="field">
        <textarea id="vm_scenePrompt_${idx}" rows="8" onfocus="window._vmLastFocusedSceneIdx = ${idx}" oninput="state.scenes[${idx}].prompt = this.value" onchange="updateScenePrompt(${idx}, this.value)">${sc.prompt || ""}</textarea>
        <div class="h3-chip-row scene-refpack-chip-row" data-scene-idx="${idx}" style="margin-top:4px; margin-bottom:2px; min-height:0;">
          <span class="h3-refpack-chips" id="vm_sceneRefPackChips_${idx}"></span>
        </div>
      </div>

      <div class="scene-h3-row">
        <input type="text" value="${(sc.subject_name || "").replace(/"/g, "&quot;")}" placeholder="${t("sceneSubjectPlaceholder")}" style="padding:5px 8px; font-size:11px; border-radius:6px; background:var(--bg); border:1px solid var(--line); color:var(--text);" onchange="updateSceneField(${idx}, 'subject_name', this.value)">
        <input type="text" value="${(sc.dialogue || "").replace(/"/g, "&quot;")}" placeholder="${t("sceneDialoguePlaceholder")}" style="padding:5px 8px; font-size:11px; border-radius:6px; background:var(--bg); border:1px solid var(--line); color:var(--text);" onchange="updateSceneField(${idx}, 'dialogue', this.value)">
        <select style="padding:4px 6px; font-size:11px; border-radius:6px; background:var(--bg); border:1px solid var(--line); color:var(--text);" onchange="updateSceneField(${idx}, 'camera_preset', this.value)">
          <option value="steady_closeup" ${sc.camera_preset === "steady_closeup" ? "selected" : ""}>${t("camPresetSteadyCloseup")}</option>
          <option value="slow_push_in" ${sc.camera_preset === "slow_push_in" ? "selected" : ""}>${t("camPresetSlowPushIn")}</option>
          <option value="subtle_orbit" ${sc.camera_preset === "subtle_orbit" ? "selected" : ""}>${t("camPresetSubtleOrbit")}</option>
          <option value="subtle_tilt" ${sc.camera_preset === "subtle_tilt" ? "selected" : ""}>${t("camPresetSubtleTilt")}</option>
          <option value="over_shoulder" ${sc.camera_preset === "over_shoulder" ? "selected" : ""}>${t("camPresetOverShoulder")}</option>
          <option value="dynamic_stage" ${sc.camera_preset === "dynamic_stage" ? "selected" : ""}>${t("camPresetDynamicStage")}</option>
          <option value="custom" ${(!sc.camera_preset || sc.camera_preset === "custom") ? "selected" : ""}>${t("camPresetCustom")}</option>
        </select>
      </div>

      <div class="scene-mode-row">
        <div class="scene-mode-left">
          <span style="font-size:10.5px; color:var(--mute); white-space:nowrap;">${t("imageModeLabel")}</span>
          <select class="scene-mode-select" ${sc.from_prev && idx > 0 ? "disabled" : ""} onchange="updateSceneField(${idx}, 'image_mode', this.value); renderScenes();">
            <option value="first_frame" ${!scIsRef ? "selected" : ""}>${t("imageModeFirstFrame")}</option>
            <option value="reference" ${scIsRef ? "selected" : ""}>${t("imageModeReference")}</option>
          </select>
        </div>
        <div class="scene-mode-right">
          <button type="button" class="btn-mini" style="padding:3px 9px; font-size:10.5px; white-space:nowrap;" onclick="event.stopPropagation(); triggerSceneAudioUpload(${idx})" title="${currentLang === "en" ? "Optional audio override for this scene (Lipsync / Singing — overrides Master Audio)" : "Optionales Audio-Override für diese Szene (Lipsync / Gesang — überschreibt Master-Audio)"}">🎵 ${currentLang === "en" ? "Scene audio (Lipsync)" : "Szenen-Audio (Lipsync)"}</button>
          ${idx > 0 ? `<button type="button" class="btn-mini" style="padding:3px 9px; font-size:10.5px; white-space:nowrap;" onclick="event.stopPropagation(); generateSceneContinuityPrompt(${idx}, this)" title="${currentLang === "en" ? "Derive a seamless continuation prompt from the previous scene's last frame (preserves <Character 1> tags)" : "Erstellt aus dem letzten Frame der Vorgänger-Szene einen übergangssicheren Folge-Prompt (erhält <Character 1>-Tags)"}">🔗 Continuity</button>` : ""}
          ${sc.audio_file
            ? `<span style="font-size:10.5px; color:#4ade80; font-weight:600; max-width:200px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${escapeHtml(sc.audio_filename || sc.audio_file)}">${escapeHtml(sc.audio_filename || sc.audio_file.split('/').pop())}</span>
               <button type="button" class="btn-mini" style="padding:1px 6px; font-size:10px; color:var(--danger);" onclick="event.stopPropagation(); removeSceneAudio(${idx})" title="${currentLang === "en" ? "Remove scene audio" : "Szenen-Audio entfernen"}">✕</button>`
            : ""
          }
        </div>
      </div>

      <!-- Frame Reference Slots (FL2VA / Ref2VA) -->
      <div class="frame-slots">
        <div class="frame-box">
          <div class="frame-box-label">
            <span class="frame-box-title">${scIsRef ? t("refImage1Label") : t("firstFrameLabel")}</span>
            <div class="frame-box-actions">
              <button type="button" class="btn-mini" style="padding:2px 6px; font-size:10px;" onclick="event.stopPropagation(); analyzeSceneStartImage(${idx}, this)" title="${t("sceneAnalyzeTip")}">✨</button>
              <button type="button" class="btn-mini" style="padding:2px 6px; font-size:10px;" onclick="event.stopPropagation(); describeSceneReferenceImage(${idx}, this)" title="${currentLang === "en" ? "Generate compact reference description and copy to clipboard" : "Kompakte Referenz-Beschreibung erzeugen & kopieren"}">📋 Ref</button>
              <button type="button" class="btn-mini" style="padding:2px 6px; font-size:10px;" onclick="event.stopPropagation(); generateSceneStartImage(${idx}, this)" title="${t("sceneGenTip")}">🎨 H3</button>
            </div>
          </div>
          <div class="frame-box-sublabel">
            <span class="h3-token-pill">${scIsRef ? "Ref &lt;Picture 1&gt;" : "&lt;Picture 1&gt; / &lt;Subject 1&gt;"}</span>
          </div>
          <div class="frame-dropzone frame-first-drop ${sc.first_frame ? 'has-image' : ''}" onclick="${(!sc.from_prev || idx === 0) ? `triggerSceneImageUpload(${idx}, 'first')` : ''}">
            ${firstFrameContent}
          </div>
          <div class="frame-box-footer">
            <button type="button" class="btn-mini" style="padding:3px 9px; font-size:10.5px;" onclick="event.stopPropagation(); triggerSceneImageUpload(${idx}, 'first')" title="${t("btnBrowseImageTip")}" ${sc.from_prev && idx > 0 ? "disabled" : ""}>${t("btnBrowseImage")}</button>
          </div>
        </div>
        <div class="frame-box">
          <div class="frame-box-label">
            <span class="frame-box-title">${scIsRef ? t("refImage2Label") : t("lastFrameLabel")}</span>
          </div>
          <div class="frame-box-sublabel">
            <span class="h3-token-pill">${scIsRef ? "Ref &lt;Picture 2&gt;" : "&lt;Picture 2&gt;"}</span>
          </div>
          <div class="frame-dropzone frame-last-drop ${sc.last_frame ? 'has-image' : ''}" onclick="triggerSceneImageUpload(${idx}, 'last')">
            ${lastFrameContent}
          </div>
          <div class="frame-box-footer">
            <button type="button" class="btn-mini" style="padding:3px 9px; font-size:10.5px;" onclick="event.stopPropagation(); triggerSceneImageUpload(${idx}, 'last')" title="${t("btnBrowseImageTip")}">${t("btnBrowseImage")}</button>
          </div>
        </div>
      </div>
      <div style="font-size:10.5px; color:var(--mute); margin-top:-4px; margin-bottom:6px;">${scIsRef ? t("sceneFramesRefHint") : t("sceneFramesHint")}</div>

      <div class="scene-footer">
        <label class="check" style="font-size:12px;">
          <input type="checkbox" ${sc.from_prev ? "checked" : ""} ${idx === 0 ? "disabled" : ""} onchange="updateSceneContinuity(${idx}, this.checked)">
          <span>${t("fromPrevLabel")}</span>
        </label>
        <div class="scene-footer-controls">
          <span style="font-size:12px; color:var(--mute);">${t("sceneDuration")}:</span>
          <input type="number" min="2" max="60" step="0.5" value="${sc.duration}" style="width:65px; padding:3px 6px;" onchange="updateSceneDuration(${idx}, this.value)">
          <span id="sceneGrossHint_${idx}" class="scene-gross-hint" style="font-size:10.5px; color:var(--accent2); white-space:nowrap; display:${(idx > 0 && isObvpmNetDurationsActive()) ? "inline" : "none"};" title="${currentLang === "en" ? "Gross clip duration including OBVPM overlap" : "Brutto-Clipdauer inkl. OBVPM-Overlap"}">${idx > 0 ? formatSceneGrossHint(sc.duration) : ""}</span>
          ${sc.video_url ? `<button class="secondary scene-standalone-clip-ui" id="btnRetakeScene_${idx}" style="padding:4px 8px; font-size:11px; display:${isObvpmUi ? "none" : "inline-flex"};" onclick="retakeSingleScene(${idx})" title="Segment mit neuem Seed neu rendern">🔄 Retake</button>` : ""}
          ${idx > 0 ? `<button class="secondary btn-obvpm-from-here" id="btnFromHere_${idx}" style="padding:4px 8px; font-size:11px; display:${vmGetEl("obvpmEnabled")?.checked ? "inline-flex" : "none"};" onclick="resumeObvpmFromScene(${idx})" title="${currentLang === "en" ? `Re-render OBVPM chain from scene ${idx + 1} onward (scenes 1–${idx} stay intact)` : `OBVPM-Kette ab Szene ${idx + 1} neu rendern (Szenen 1–${idx} bleiben erhalten)`}">${currentLang === "en" ? "🔁 From here" : "🔁 Ab hier"}</button>` : ""}
          <button class="primary" id="btnRenderScene_${idx}" style="padding:4px 10px; font-size:11px;" ${isH3SceneManagerActive() ? `disabled title="${currentLang === "en" ? "H3 Scene Manager is active — render via Pass 1 / Reroll inside the H3 Scene Manager." : "H3 Scene Manager ist aktiv — bitte über Pass 1 / Reroll im H3 Scene Manager rendern."}"` : ""} onclick="renderSingleScene(${idx})">${sc.status === 'rendering' ? '⏳ Rendering...' : t("renderScene")}</button>
        </div>
      </div>
    `;

    // Attach drag & drop events to the scene dropzones
    const firstDropEl = card.querySelector(".frame-first-drop");
    const lastDropEl = card.querySelector(".frame-last-drop");
    if (firstDropEl && (!sc.from_prev || idx === 0)) {
      attachDropHandler(firstDropEl, async (file) => {
        try {
          const url = await uploadImageFile(file);
          state.scenes[idx].first_frame = url;
          renderScenes();
        } catch (err) {
          showToast(t("dropUploadFailed") + err, "error");
        }
      });
    }
    if (lastDropEl) {
      attachDropHandler(lastDropEl, async (file) => {
        try {
          const url = await uploadImageFile(file);
          state.scenes[idx].last_frame = url;
          renderScenes();
        } catch (err) {
          showToast(t("dropUploadFailed") + err, "error");
        }
      });
    }

    container.appendChild(card);
  });
  if (typeof window._vmRenderSceneRefPackChips === "function") {
    window._vmRenderSceneRefPackChips();
  }
  if (typeof renderSceneCompactOverview === "function") {
    renderSceneCompactOverview();
  }
  if (!skipSave) saveUiState();
}

function updateScenePrompt(idx, val) { state.scenes[idx].prompt = val; saveUiState(); }
function updateSceneTitle(idx, val) {
  if (!state.scenes[idx]) return;
  const cleaned = String(val || "").replace(/^(?:Scene|Szene)\s+\d+\s*:\s*/i, "").trim();
  state.scenes[idx].title = cleaned || `${currentLang === "en" ? "Scene" : "Szene"} ${idx + 1}`;
  saveUiState();
  if (typeof renderSceneCompactOverview === "function") renderSceneCompactOverview();
}
function updateSceneField(idx, field, val) { state.scenes[idx][field] = val; saveUiState(); }
function getObvpmOverlapSec() {
  const fr = Math.max(5, Math.min(97, parseInt(vmGetEl("obvpmOverlapInput")?.value, 10) || 39));
  const fps = Math.max(1, parseInt(vmGetEl("selFps")?.value, 10) || 24);
  return fr / fps;
}
function isObvpmNetDurationsActive() {
  return Boolean(vmGetEl("obvpmEnabled")?.checked) && Boolean(vmGetEl("obvpmNetDurations")?.checked);
}
function formatSceneGrossHint(netDur) {
  const gross = Math.min(20.0, (parseFloat(netDur) || 0) + getObvpmOverlapSec());
  const sep = currentLang === "en" ? "." : ",";
  return `(→ ${gross.toFixed(1).replace(".", sep)} s)`;
}
function updateAllSceneGrossHints() {
  const active = isObvpmNetDurationsActive();
  (state.scenes || []).forEach((sc, idx) => {
    const el = document.getElementById(`sceneGrossHint_${idx}`);
    if (!el) return;
    if (idx > 0 && active) {
      el.textContent = formatSceneGrossHint(sc.duration);
      el.style.display = "inline";
    } else {
      el.style.display = "none";
    }
  });
}
function updateSceneDuration(idx, val) {
  state.scenes[idx].duration = parseFloat(val) || 4.0;
  updateAllSceneGrossHints();
  saveUiState();
}
function updateSceneContinuity(idx, val) { 
  state.scenes[idx].from_prev = val; 
  renderScenes();
}
function updateSceneEnabled(idx, val) {
  state.scenes[idx].enabled = Boolean(val);
  renderScenes();
}
function renumberScenes() {
  if (!Array.isArray(state.scenes)) return;
  state.scenes.forEach((sc, idx) => {
    const num = idx + 1;
    sc.id = num;
    if (typeof sc.title === "string") {
      sc.title = sc.title.replace(/^Scene\s+\d+\b/i, `Scene ${num}`);
    }
  });
}

function deleteScene(idx) {
  state.scenes.splice(idx, 1);
  renumberScenes();
  renderScenes();
  saveUiState(true);
}

function resetDefaultScenes() {
  state.scenes = JSON.parse(JSON.stringify(DEFAULT_SCENES));
  renderScenes();
  saveUiState(true);
  showToast(currentLang === "de" ? "Standard-Szenen wiederhergestellt!" : "Default scenes restored!", "success");
}

function getStoryboardAudioMode() {
  const sel = vmGetEl("storyboardAudioMode");
  return sel && sel.value === "mute" ? "mute" : "native";
}

function syncStoryboardAudioModeUI() {
  const isMute = getStoryboardAudioMode() === "mute";
  const musicInput = vmGetEl("storyboardMusicStyleInput");
  if (musicInput) {
    musicInput.disabled = isMute;
    musicInput.style.opacity = isMute ? "0.45" : "1";
  }
}

async function clearAllScenes() {
  if (!state.scenes || state.scenes.length === 0) return;
  const count = state.scenes.length;
  const confirmed = await showConfirm({
    title: currentLang === "de" ? "Alle Szenen leeren?" : "Clear all scenes?",
    message: currentLang === "de"
      ? `Möchtest du wirklich alle ${count} Szenen im Storyboard entfernen? Es bleibt eine frische, leere Szene 1 zum direkten Loslegen übrig.`
      : `Do you really want to remove all ${count} scenes from the storyboard? One fresh, empty Scene 1 will remain so you can start right away.`,
    confirmText: currentLang === "de" ? "🗑️ Ja, alle leeren" : "🗑️ Yes, Clear All",
    cancelText: currentLang === "de" ? "Abbrechen" : "Cancel",
    danger: true,
    icon: "🗑️"
  });
  if (!confirmed) return;

  state.scenes = [{
    id: 1,
    title: "Scene 1",
    prompt: "",
    duration: 4.0,
    from_prev: false,
    first_frame: null,
    last_frame: null,
    status: "ready",
    video_url: null,
    enabled: true,
  }];
  renderScenes();
  saveUiState(true);
  showToast(
    currentLang === "de"
      ? "Alle Szenen geleert – eine leere Szene bereit."
      : "All scenes cleared – one empty scene ready.",
    "info"
  );
}

function playClip(url, autoplay = false) {
  const player = vmGetEl("studioVideoPlayer");
  if (player && url) {
    player.src = url;
    player.load();
    if (autoplay) {
      player.play().catch(() => {});
    } else {
      player.pause();
      player.currentTime = 0;
    }
    const playerTabBtn = document.querySelector('.tabs button[data-tab="player"]');
    if (playerTabBtn) playerTabBtn.click();
  }
}

function resetCancelButtons() {
  const cancelBtns = document.querySelectorAll(".btn-cancel-render");
  cancelBtns.forEach(b => {
    b.disabled = false;
    b.textContent = t("btnCancelRender") || (currentLang === "de" ? "✕ Abbrechen" : "✕ Cancel");
  });
  const tip = t("btnCancelRenderTip") || (currentLang === "de" ? "Abbrechen" : "Cancel");
  document.querySelectorAll(".vm-btn-cancel-gen").forEach(b => {
    b.disabled = true;
    b.classList.remove("is-cancelling");
    b.innerHTML = VM_CANCEL_ICON_SVG;
    b.setAttribute("title", tip);
    b.setAttribute("aria-label", tip);
  });
}

async function cancelActiveRender() {
  const confirmMsg = t("cancelConfirm") || (currentLang === "de"
    ? "Möchtest du die laufende Generierung wirklich abbrechen?"
    : "Do you really want to cancel the running generation?");

  const confirmed = await showConfirm({
    title: t("cancelConfirmTitle") || (currentLang === "de" ? "Generierung abbrechen?" : "Cancel Generation?"),
    message: confirmMsg,
    confirmText: t("btnConfirmCancel") || (currentLang === "de" ? "✕ Ja, abbrechen" : "✕ Yes, Cancel"),
    cancelText: t("btnKeepRunning") || (currentLang === "de" ? "Weiterlaufen lassen" : "Keep Running"),
    danger: true,
    icon: "🛑"
  });
  if (!confirmed) return;

  const cancelBtns = document.querySelectorAll(".btn-cancel-render");
  cancelBtns.forEach(b => {
    b.disabled = true;
    b.textContent = currentLang === "de" ? "⏳ Breche ab..." : "⏳ Cancelling...";
  });
  const activeVmCancelBtns = Array.from(document.querySelectorAll(".vm-btn-cancel-gen")).filter(b => !b.disabled);
  activeVmCancelBtns.forEach(b => {
    b.disabled = true;
    b.classList.add("is-cancelling");
    b.innerHTML = `<span style="font-size:14px; line-height:1;">⏳</span>`;
  });

  try {
    const res = await fetch("/api/video/cancel_render", {
      method: "POST",
      headers: { "Content-Type": "application/json" }
    });
    const data = await res.json();
    if (data.ok) {
      showToast(
        t("cancelRequested") || (currentLang === "de" ? "Generierung wird abgebrochen..." : "Cancelling generation..."),
        "info",
        3500
      );
    }
  } catch (err) {
    console.error("Cancel render error:", err);
    activeVmCancelBtns.forEach(b => {
      b.disabled = false;
      b.classList.remove("is-cancelling");
      b.innerHTML = VM_CANCEL_ICON_SVG;
    });
  }
}

function formatJobStage(stage) {
  if (!stage) return "";
  if (currentLang !== "en") return stage;

  let s = stage;
  s = s.replace(/ComfyUI generiert Frames\.\.\. \((\d+)s\)/gi, "ComfyUI generating frames... ($1s)");
  s = s.replace(/ComfyUI lädt Modell in VRAM \/ berechnet Frames\.\.\. \((\d+)s\)/gi, "ComfyUI loading model into VRAM / calculating frames... ($1s)");
  s = s.replace(/Starte MiniMax H3 Lipsync-Pipeline in ComfyUI\.\.\./gi, "Starting MiniMax H3 Lipsync pipeline in ComfyUI...");
  s = s.replace(/Initialisiere Lipsync Studio\.\.\./gi, "Initializing Lipsync Studio...");
  s = s.replace(/Lade Portr[äa]tbild & Audio in ComfyUI hoch\.\.\./gi, "Uploading portrait image & audio to ComfyUI...");
  s = s.replace(/Lade fertiges Lipsync-Video herunter\.\.\./gi, "Downloading finished lipsync video...");
  s = s.replace(/Erstelle schnelle Audio-Video-Vorschau \(FFmpeg\)\.\.\./gi, "Generating fast audio-video preview (FFmpeg)...");
  s = s.replace(/Initialisiere MiniMax H3 Director Storyboard\.\.\./gi, "Initializing MiniMax H3 Director Storyboard...");
  s = s.replace(/Reiht Film-Workflow in ComfyUI ein\.\.\./gi, "Queueing film workflow in ComfyUI...");
  s = s.replace(/Lade fertigen Film herunter\.\.\./gi, "Downloading finished film...");
  s = s.replace(/Post-Processing Film\.\.\./gi, "Post-processing film...");
  s = s.replace(/Szene (\d+) von (\d+) \(Animatic-Preview\)/gi, "Scene $1 of $2 (Animatic Preview)");
  s = s.replace(/Stitching Animatic Preview\.\.\./gi, "Stitching Animatic Preview...");
  s = s.replace(/Initialisiere\.\.\./gi, "Initializing...");
  s = s.replace(/Mische Hintergrundmusik hinzu\.\.\./gi, "Mixing background music...");
  s = s.replace(/Abbruch angefordert\.\.\./gi, "Cancelling generation...");
  s = s.replace(/Abgebrochen durch Benutzer/gi, "Cancelled by user");
  s = s.replace(/Vom Benutzer abgebrochen/gi, "Cancelled by user");
  return s;
}

// --- Auto-Check & Repair Missing Director Node ---
async function ensureDirectorReady() {
  if (!state.comfyConnected || state.directorNodeReady) return true;
  try {
    showToast(t("autoFixDirectorTitle") || "Richte Video-Erweiterung ein...", "info", 4000);
    const fixRes = await fetch("/api/video/comfy/auto_fix_director", { method: "POST" });
    const fixData = await fixRes.json();
    if (fixData.node_ready) {
      state.directorNodeReady = true;
      showToast(t("autoFixDirectorSuccess") || "MiniMax H3 Director einsatzbereit!", "success", 4000);
      return true;
    }
    if (fixData.needs_restart) {
      showToast(fixData.message || t("directorNeedsRestartPrompt"), "warn", 9000);
      return false;
    }
    showToast(fixData.message || t("directorMissingErrorPrompt") || "ComfyUI-MiniMaxH3-Director fehlt. Bitte ComfyUI-Pfad in den Einstellungen prüfen.", "error", 10000);
    return false;
  } catch (e) {
    console.log("[AutoFix] error:", e);
    showToast(t("directorMissingErrorPrompt") || "ComfyUI-MiniMaxH3-Director fehlt.", "error", 9000);
    return false;
  }
}

// --- Shared MiniMax H3 Start-Image Generator ---
async function generateH3StartImage(defaultPrompt, buttonEl, onImageUrl) {
  if (typeof window.switchStudioModule === "function") {
    const pos = document.getElementById("posPrompt");
    if (pos && defaultPrompt) pos.value = defaultPrompt;
    window.switchStudioModule("image");
    showToast(
      currentLang === "de"
        ? "Bitte Bild im Bilder-Studio generieren und dann auf '🎬 An VideoMaker' klicken."
        : "Generate an image in Image Studio, then click '🎬 Send to VideoMaker'.",
      "info",
      6000
    );
  }
}

function generateSceneStartImage(idx, btnEl) {
  const sc = state.scenes[idx];
  if (!sc) return;
  generateH3StartImage(sc.prompt || "", btnEl, (url) => {
    sc.from_prev = false;
    sc.first_frame = url;
    renderScenes();
  });
}

async function analyzeStartImageToPrompt(imageUrl, btnEl, onPrompt) {
  if (!imageUrl) {
    showToast(currentLang === "de" ? "Bitte zuerst ein Startbild hochladen oder generieren." : "Please upload or generate a start image first.", "error");
    return;
  }
  const origText = btnEl ? btnEl.textContent : "";
  if (btnEl) {
    btnEl.disabled = true;
    btnEl.textContent = "⏳";
  }
  try {
    const res = await fetch("/api/video/ai/analyze_image", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image_url: imageUrl }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showToast(data.error || t("imageAnalysisFailed"), "error", 6000);
      return;
    }
    onPrompt(data.prompt);
    saveUiState();
    showToast(currentLang === "de" ? `Prompt erstellt (${data.provider})` : `Prompt created (${data.provider})`, "success");
  } catch (err) {
    showToast(t("imageAnalysisFailed") + ": " + err, "error", 6000);
  } finally {
    if (btnEl) {
      btnEl.disabled = false;
      btnEl.textContent = origText;
    }
  }
}

function analyzeSceneStartImage(idx, btnEl) {
  const sc = state.scenes[idx];
  if (!sc) return;
  analyzeStartImageToPrompt(sc.first_frame, btnEl, (promptText) => {
    sc.prompt = promptText;
    renderScenes();
  });
}

function resumeObvpmFromScene(idx) {
  const obvpmChk = vmGetEl("obvpmEnabled");
  if (!obvpmChk || !obvpmChk.checked) {
    showToast(
      currentLang === "de"
        ? "Bitte zuerst 'Seamless Latent Chain (OBVPM)' aktivieren."
        : "Please enable 'Seamless Latent Chain (OBVPM)' first.",
      "warn",
      4000
    );
    return;
  }
  const startScene = Math.max(1, idx + 1);
  const resumeChk = vmGetEl("obvpmResume");
  const startInput = vmGetEl("obvpmStartSceneInput");
  if (resumeChk) resumeChk.checked = startScene > 1;
  if (startInput) startInput.value = String(startScene);
  renderAllScenes("comfyui");
}

function clearSceneVideo(idx) {
  const sc = state.scenes[idx];
  if (!sc) return;
  sc.video_url = null;
  if (sc.status === "done") sc.status = "ready";
  renderScenes();
  saveUiState(true);
}

function retakeSingleScene(idx) {
  const sc = state.scenes[idx];
  if (!sc) return;
  sc._retakeSeed = Math.floor(Math.random() * 2147483647);
  renderSingleScene(idx);
}

// --- Single Scene Render ---
async function renderSingleScene(idx) {
  const sc = state.scenes[idx];
  const btn = vmGetEl(`btnRenderScene_${idx}`);
  if (btn) {
    btn.disabled = true;
    btn.textContent = "⏳ Rendering...";
  }
  sc.status = "rendering";

  const engine = state.comfyConnected ? "comfyui" : "animatic";
  if (engine === "comfyui") {
    const isReady = await ensureDirectorReady();
    if (!isReady) {
      sc.status = "ready";
      if (btn) {
        btn.disabled = false;
        btn.textContent = t("btnRenderScene") || "🎬 Szene Rendern";
      }
      renderScenes();
      return;
    }
  }

  if (!state.comfyConnected) {
    showToast(t("animaticOfflineNotice") || (currentLang === "de" ? "ComfyUI offline — erstelle Storyboard Animatic..." : "ComfyUI offline — generating Animatic Preview..."), "info", 4000);
  }

  const resVal = vmGetEl("selResolution")?.value || "720p";
  const fpsVal = parseInt(vmGetEl("selFps")?.value || "24", 10);
  const seedVal = sc._retakeSeed ? sc._retakeSeed : getEffectiveVideoSeed();
  delete sc._retakeSeed;

  const sceneLabel = currentLang === "de" ? `Szene ${sc.id || (idx + 1)}` : `Scene ${sc.id || (idx + 1)}`;
  resetCancelButtons();
  const btnProg = beginVmButtonProgress({
    btnId: "btnRenderAll",
    fillId: "btnRenderAllFill",
    textId: "btnRenderAllText",
    cancelId: "btnCancelStoryboard",
    labelKey: "renderAll",
    initialStage: engine === "comfyui" ? `${sceneLabel} · ${t("aiDiffusionProgress")}` : `${sceneLabel} · ${t("animaticProgress")}`,
  });

  let pollDone = false;
  const pollTimer = setInterval(async () => {
    if (pollDone) return;
    try {
      const jobRes = await fetch("/api/video/jobs/active");
      if (!jobRes.ok || pollDone) return;
      const job = await jobRes.json();
      if (pollDone) return;
      btnProg.update(job.progress_pct || 0, job.stage || sceneLabel);
    } catch (_) {}
  }, 1000);

  try {
    const musicStyle = (vmGetEl("storyboardMusicStyleInput")?.value || "").trim();
    const res = await fetch("/api/video/render_scene", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scene_id: sc.id || (idx + 1),
        prompt: sc.prompt,
        duration: sc.duration,
        resolution: resVal,
        fps: fpsVal,
        seed: seedVal,
        engine: engine,
        first_frame: sc.first_frame,
        last_frame: sc.last_frame,
        image_mode: sc.image_mode || "first_frame",
        subject_name: sc.subject_name || "",
        dialogue: sc.dialogue || "",
        dialogue_lang: currentLang === "de" ? "German" : "English",
        camera_preset: sc.camera_preset || "",
        music_style: getStoryboardAudioMode() === "mute" ? "" : musicStyle,
        audio_mode: getStoryboardAudioMode(),
        turbo: isTurboMode(),
        refpacks: Array.isArray(state.storyboardRefpacks) ? state.storyboardRefpacks : [],
        ...getH3MemPatchFlags(),
      })
    });
    const data = await res.json();
    pollDone = true;
    clearInterval(pollTimer);
    if (data.ok && data.video_url) {
      btnProg.setDone();
      setTimeout(() => btnProg.stop(), 600);
      sc.video_url = data.video_url;
      sc.status = "done";
      renderScenes();
      showToast(t("sceneRendered"), "success");
      playClip(data.video_url, false);
    } else {
      btnProg.stop();
      showToast(t("renderFailed") + " " + (data.error || ""), "error");
      sc.status = "ready";
      renderScenes();
    }
  } catch (err) {
    pollDone = true;
    clearInterval(pollTimer);
    btnProg.stop();
    showToast(t("renderNetworkError") + err, "error");
    sc.status = "ready";
    renderScenes();
  }
}

// --- Render Full Storyboard ---
async function renderAllScenes(engine = "comfyui") {
  const btn = vmGetEl("btnRenderAll");
  const btnAnimatic = vmGetEl("btnAnimatic");
  const progressBox = vmGetEl("storyboardProgressBox");
  const progressBar = vmGetEl("sbProgressBar");
  const progressStats = vmGetEl("sbProgressStats");
  const progressTitle = vmGetEl("sbProgressTitle");

  if (!state.scenes || state.scenes.length === 0) return;

  if (engine === "comfyui" && isH3SceneManagerActive()) {
    syncRenderAllButtonState();
    showToast(
      currentLang === "de"
        ? "H3 Scene Manager ist aktiv — bitte über „Pass 1: Draft-Kette rendern“ oder „Pass 2: Finalize“ starten."
        : "H3 Scene Manager is active — please start via 'Pass 1: Render Draft Chain' or 'Pass 2: Finalize'.",
      "info",
      5000
    );
    return;
  }

  const activeEntries = [];
  state.scenes.forEach((sc, origIdx) => {
    if (sc.enabled !== false) activeEntries.push({ sc, origIdx });
  });
  const activeScenes = activeEntries.map(e => e.sc);
  if (activeScenes.length === 0) {
    showToast(
      currentLang === "de"
        ? "Keine aktive Szene ausgewählt. Aktiviere mindestens eine Szene mit „Rendern“."
        : "No active scene selected. Enable at least one scene with 'Render'.",
      "warn",
      5000
    );
    return;
  }

  const useObvpmEarly = engine === "comfyui" && Boolean(vmGetEl("obvpmEnabled")?.checked);
  const obvpmNetDurations = useObvpmEarly && Boolean(vmGetEl("obvpmNetDurations")?.checked);
  const rawMasterAudioStart = parseFloat(vmGetEl("obvpmAudioStartInput")?.value || "0") || 0;
  let effectiveMasterAudioStart = rawMasterAudioStart;
  let autoAudioOffsetApplied = false;

  const reuseScene1RefChecked = Boolean(vmGetEl("obvpmReuseScene1Ref")?.checked);
  const firstOrigScene = state.scenes[0];
  let reusedScene1RefFallback = false;
  const payloadScenes = activeScenes.map(sc => ({ ...sc }));
  if (
    firstOrigScene &&
    firstOrigScene.enabled === false &&
    reuseScene1RefChecked &&
    (firstOrigScene.first_frame || firstOrigScene.last_frame) &&
    !payloadScenes[0].first_frame &&
    !payloadScenes[0].last_frame
  ) {
    payloadScenes[0].first_frame = firstOrigScene.first_frame || null;
    payloadScenes[0].last_frame = firstOrigScene.last_frame || null;
    payloadScenes[0].image_mode = firstOrigScene.image_mode || "reference";
    reusedScene1RefFallback = true;
  }

  if (obvpmNetDurations) {
    const overlapSec = getObvpmOverlapSec();
    payloadScenes.forEach((sc, i) => {
      if (i > 0) {
        const net = parseFloat(sc.duration) || 8.0;
        sc.duration = Math.round(Math.min(20.0, net + overlapSec) * 1000) / 1000;
      }
    });
    const firstActiveOrigIdx = activeEntries[0].origIdx;
    if (firstActiveOrigIdx > 0 && rawMasterAudioStart === 0 && state.obvpmAudio?.file) {
      let netOffset = 0;
      for (let k = 0; k < firstActiveOrigIdx; k++) {
        netOffset += parseFloat(state.scenes[k].duration) || 0;
      }
      if (netOffset > 0) {
        effectiveMasterAudioStart = Math.round(netOffset * 1000) / 1000;
        autoAudioOffsetApplied = true;
      }
    }
  }

  if (engine === "comfyui" && !state.comfyConnected) {
    showToast(t("comfyOfflineError"), "warn", 6000);
    return;
  }

  const useObvpm = engine === "comfyui" && Boolean(vmGetEl("obvpmEnabled")?.checked);

  if (engine === "comfyui") {
    const modeLabelDe = useObvpm ? "als nahtlose OBVPM-Latent-Kette" : "über ComfyUI";
    const modeLabelEn = useObvpm ? "as a seamless OBVPM latent chain" : "via ComfyUI";
    const isPartial = activeScenes.length < state.scenes.length;
    const refNoteDe = reusedScene1RefFallback ? "\n\n(Referenzbild aus Szene 1 wird automatisch für diesen Testlauf übernommen.)" : "";
    const refNoteEn = reusedScene1RefFallback ? "\n\n(Reference image from Scene 1 will be reused automatically for this test run.)" : "";
    const netNoteDe = obvpmNetDurations ? `\n\n(Netto-Dauer aktiv: Overlap wird ab Szene 2 automatisch aufaddiert${autoAudioOffsetApplied ? `; Audio startet bei ${effectiveMasterAudioStart.toFixed(1).replace(".", ",")} s` : ""}.)` : "";
    const netNoteEn = obvpmNetDurations ? `\n\n(Net durations enabled: overlap is automatically added from Scene 2 onward${autoAudioOffsetApplied ? `; audio starts at ${effectiveMasterAudioStart.toFixed(1)} s` : ""}.)` : "";
    const obvpmResumeDlg = useObvpm && Boolean(vmGetEl("obvpmResume")?.checked);
    const obvpmStartDlg = Math.max(1, parseInt(vmGetEl("obvpmStartSceneInput")?.value, 10) || 1);
    const obvpmProjNameDlg = (vmGetEl("obvpmProjectInput")?.value || vmGetEl("storyboardTitleInput")?.value || "obvpm_film01").trim();
    const obvpmProjSelDlg = vmGetEl("obvpmProjectSelect");
    const obvpmExistingOpt = obvpmProjSelDlg
      ? Array.from(obvpmProjSelDlg.options).find(o => o.value === obvpmProjNameDlg)
      : null;
    const obvpmExistingClips = obvpmExistingOpt
      ? (parseInt(obvpmExistingOpt.getAttribute("data-done") || "0", 10) || 0)
      : 0;
    const willOverwriteObvpm = useObvpm && !obvpmResumeDlg && obvpmExistingClips > 0;
    const overwriteWarnDe = willOverwriteObvpm
      ? `\n\n⚠️ ACHTUNG: Das Projekt "${obvpmProjNameDlg}" enthält bereits ${obvpmExistingClips} Clip(s)! Ohne 'Resume' wird diese Kette ÜBERSCHRIEBEN. Für einen Testlauf besser einen neuen Projektnamen eintragen (z. B. "${obvpmProjNameDlg}_test").`
      : "";
    const overwriteWarnEn = willOverwriteObvpm
      ? `\n\n⚠️ WARNING: Project "${obvpmProjNameDlg}" already has ${obvpmExistingClips} clip(s)! Rendering without 'Resume' will OVERWRITE this chain. Consider using a new project name (e.g. "${obvpmProjNameDlg}_test") for testing.`
      : "";
    const isResumePartial = obvpmResumeDlg && obvpmStartDlg > 1 && obvpmStartDlg <= activeScenes.length;
    const msgDe = isResumePartial
      ? `Möchtest du die OBVPM-Kette ab Szene ${obvpmStartDlg} bis ${activeScenes.length} fortsetzen?\n\n(Bereits gerenderte Szenen 1–${obvpmStartDlg - 1} bleiben unverändert erhalten und werden beim Export wieder mit zusammengesetzt.)${netNoteDe}`
      : isPartial
        ? `Möchtest du die ${activeScenes.length} von ${state.scenes.length} aktiven Szenen ${modeLabelDe} rendern?${useObvpm ? "\n\n(Hinweis: Deaktivierte Szenen werden für diesen Testlauf übersprungen.)" : ""}${refNoteDe}${netNoteDe}${overwriteWarnDe}`
        : `Möchtest du alle ${activeScenes.length} Szenen des Storyboards ${modeLabelDe} rendern?${netNoteDe}${overwriteWarnDe}`;
    const msgEn = isResumePartial
      ? `Do you want to resume the OBVPM chain from scene ${obvpmStartDlg} through ${activeScenes.length}?\n\n(Existing scenes 1–${obvpmStartDlg - 1} stay untouched and will be included in the final export.)${netNoteEn}`
      : isPartial
        ? `Do you want to render the ${activeScenes.length} of ${state.scenes.length} active scenes ${modeLabelEn}?${useObvpm ? "\n\n(Note: Disabled scenes are skipped for this test run.)" : ""}${refNoteEn}${netNoteEn}${overwriteWarnEn}`
        : `Do you want to render all ${activeScenes.length} storyboard scenes ${modeLabelEn}?${netNoteEn}${overwriteWarnEn}`;
    const isConfirmed = await showConfirm({
      title: currentLang === "de"
        ? (isResumePartial ? "OBVPM-Kette fortsetzen?" : (useObvpm ? "OBVPM-Kette rendern?" : "Storyboard rendern?"))
        : (isResumePartial ? "Resume OBVPM Chain?" : (useObvpm ? "Render OBVPM Chain?" : "Render Storyboard?")),
      message: currentLang === "de" ? msgDe : msgEn,
      confirmText: currentLang === "de"
        ? (isResumePartial ? `🔗 Ja, ab Szene ${obvpmStartDlg} fortsetzen` : (willOverwriteObvpm ? "⚠️ Ja, Kette überschreiben" : (useObvpm ? "🔗 Ja, OBVPM-Kette rendern" : "✨ Ja, Storyboard rendern")))
        : (isResumePartial ? `🔗 Yes, Resume from Scene ${obvpmStartDlg}` : (willOverwriteObvpm ? "⚠️ Yes, Overwrite Chain" : (useObvpm ? "🔗 Yes, Render OBVPM Chain" : "✨ Yes, Render Storyboard"))),
      cancelText: currentLang === "de" ? "Abbrechen" : "Cancel",
      danger: willOverwriteObvpm,
      icon: willOverwriteObvpm ? "⚠️" : (useObvpm ? "🔗" : "🎬")
    });
    if (!isConfirmed) return;
  }

  if (engine === "comfyui" && !useObvpm) {
    const isReady = await ensureDirectorReady();
    if (!isReady) return;
  }

  if (btnAnimatic) btnAnimatic.disabled = true;
  resetCancelButtons();
  const btnProg = beginVmButtonProgress({
    btnId: "btnRenderAll",
    fillId: "btnRenderAllFill",
    textId: "btnRenderAllText",
    cancelId: "btnCancelStoryboard",
    labelKey: "renderAll",
    initialStage: engine === "comfyui" ? t("aiDiffusionProgress") : t("animaticProgress"),
  });

  const titleInput = vmGetEl("storyboardTitleInput");
  const filmTitle = titleInput ? titleInput.value.trim() : "";
  const sbDoneBadge = vmGetEl("sbDoneBadge");
  if (sbDoneBadge) sbDoneBadge.style.display = "none";

  const resVal = vmGetEl("selResolution").value;
  const fpsVal = parseInt(vmGetEl("selFps").value) || 24;
  const seedVal = getEffectiveVideoSeed();
  const upscaleCfg = getAutoUpscaleConfig();
  const bgmPath = vmGetEl("bgmPath").value.trim();
  const musicStyle = (vmGetEl("storyboardMusicStyleInput")?.value || "").trim();

  try {
    const obvpmProject = (vmGetEl("obvpmProjectInput")?.value || filmTitle || "obvpm_film01").trim();
    const obvpmOverlap = Math.max(5, Math.min(97, parseInt(vmGetEl("obvpmOverlapInput")?.value, 10) || 39));
    const obvpmResume = Boolean(vmGetEl("obvpmResume")?.checked);
    const obvpmStartScene = Math.max(1, parseInt(vmGetEl("obvpmStartSceneInput")?.value, 10) || 1);
    const endpoint = useObvpm ? "/api/video/render_obvpm_chain" : "/api/video/render_storyboard";
    const reqBody = useObvpm
      ? {
          project: obvpmProject,
          title: filmTitle || obvpmProject,
          scenes: payloadScenes,
          resolution: resVal,
          fps: fpsVal,
          seed: seedVal,
          randomize_seed: Boolean(vmGetEl("obvpmRandomSeed")?.checked),
          overlap_window: obvpmOverlap,
          default_duration: 8.0,
          resume: obvpmResume,
          start_scene: obvpmStartScene,
          auto_upscale: upscaleCfg.enabled,
          upscale_engine: upscaleCfg.engine,
          upscale_target: upscaleCfg.target,
          bgm_path: getStoryboardAudioMode() === "mute" ? "" : bgmPath,
          audio_mode: getStoryboardAudioMode(),
          turbo: isTurboMode(),
          turbo_mode: getTurboMode(),
          prefer_4step: getTurboMode() === "turbo_4step",
          use_pdd_acc: getTurboMode() === "pdd_acc",
          h3_temporal_desmear: Boolean(vmGetEl("chkH3TemporalDesmear")?.checked),
          reuse_scene1_ref: Boolean(vmGetEl("obvpmReuseScene1Ref")?.checked),
          lut: vmGetEl("selFilmLut")?.value || "",
          plato_key: getH3PlatoKey(),
          crf: getVideoCrf(),
          master_audio_file: state.obvpmAudio?.file || "",
          master_audio_start: effectiveMasterAudioStart,
          master_audio_replace_final: vmGetEl("obvpmAudioReplaceFinal") ? Boolean(vmGetEl("obvpmAudioReplaceFinal").checked) : true,
          master_audio_isolate_vocals: vmGetEl("obvpmAudioIsolateVocals") ? Boolean(vmGetEl("obvpmAudioIsolateVocals").checked) : !!state.obvpmAudio?.isolateVocals,
          project_dir: _getH3ScProjectDir(),
          refpacks: Array.isArray(state.storyboardRefpacks) ? state.storyboardRefpacks : [],
        }
      : {
          title: filmTitle,
          scenes: payloadScenes,
          resolution: resVal,
          fps: fpsVal,
          seed: seedVal,
          auto_upscale: upscaleCfg.enabled,
          upscale_engine: upscaleCfg.engine,
          upscale_target: upscaleCfg.target,
          bgm_path: getStoryboardAudioMode() === "mute" ? "" : bgmPath,
          music_style: getStoryboardAudioMode() === "mute" ? "" : musicStyle,
          audio_mode: getStoryboardAudioMode(),
          engine: engine,
          turbo: isTurboMode(),
          turbo_mode: getTurboMode(),
          lut: vmGetEl("selFilmLut")?.value || "",
          plato_key: getH3PlatoKey(),
          master_audio_file: state.obvpmAudio?.file || "",
          master_audio_start: rawMasterAudioStart,
          master_audio_replace_final: vmGetEl("obvpmAudioReplaceFinal") ? Boolean(vmGetEl("obvpmAudioReplaceFinal").checked) : true,
          master_audio_isolate_vocals: vmGetEl("obvpmAudioIsolateVocals") ? Boolean(vmGetEl("obvpmAudioIsolateVocals").checked) : !!state.obvpmAudio?.isolateVocals,
          project_dir: _getH3ScProjectDir(),
          refpacks: Array.isArray(state.storyboardRefpacks) ? state.storyboardRefpacks : [],
        };

    let res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reqBody)
    });
    let data = await res.json();
    if (!data.ok && useObvpm && data.code === "session_conflict_restart_required") {
      if (typeof window._vmRefreshObvpmStatus === "function") window._vmRefreshObvpmStatus();
      const de = currentLang !== "en";
      const nodesText = Array.isArray(data.matched_nodes) && data.matched_nodes.length
        ? data.matched_nodes.join(", ")
        : "ComfyUI_MiniMax_H3_Extender";
      const proceed = window.confirm(
        de
          ? `⚠️ ComfyUI muss neu gestartet werden!\n\nIn der aktuellen ComfyUI-Session lief bereits ein tritant-Extender-Workflow (${nodesText}). Mischen mit OBVPM Timeline kann Fehler oder kaputte Übergänge verursachen.\n\nAbbrechen = erst ComfyUI neu starten (empfohlen)\nOK = trotzdem auf eigenes Risiko starten`
          : `⚠️ ComfyUI restart required!\n\nA tritant extender workflow (${nodesText}) already ran in the current ComfyUI session. Mixing it with OBVPM Timeline may cause errors or broken joins.\n\nCancel = restart ComfyUI first (recommended)\nOK = start anyway at your own risk`
      );
      if (proceed) {
        reqBody.ignore_session_conflict = true;
        res = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(reqBody)
        });
        data = await res.json();
      } else {
        btnProg.stop();
        showToast(data.error, "warning", 7000);
        if (btnAnimatic) btnAnimatic.disabled = false;
        return;
      }
    }
    if (!data.ok) {
      btnProg.stop();
      showToast(t("renderStartError") + data.error, "error", 6000);
      if (btnAnimatic) btnAnimatic.disabled = false;
      return;
    }

    // Poll active job
    let pollDone = false;
    const pollTimer = setInterval(async () => {
      if (pollDone) return;
      try {
        const jobRes = await fetch("/api/video/jobs/active");
        if (!jobRes.ok || pollDone) return;
        const job = await jobRes.json();
        if (pollDone) return;

        btnProg.update(job.progress_pct || 0, job.stage);

        if (job.stage === "done" && job.output_file) {
          pollDone = true;
          clearInterval(pollTimer);
          btnProg.setDone();
          const durationFormatted = job.duration_formatted || formatDurationReadable(btnProg.getElapsed());
          if (typeof window._vmSetLastRenderPill === "function") {
            window._vmSetLastRenderPill(
              job.elapsed_sec ?? btnProg.getElapsed(),
              durationFormatted,
              useObvpm ? (vmGetEl("obvpmProjectInput")?.value || "").trim() : ""
            );
          }
          if (sbDoneBadge) {
            sbDoneBadge.style.display = "block";
            sbDoneBadge.textContent = currentLang === "de"
              ? `✅ Fertiggestellt in ${durationFormatted}!`
              : `✅ Completed in ${durationFormatted}!`;
          }
          const successToast = currentLang === "de"
            ? `Film fertig in ${durationFormatted}!`
            : `Storyboard film finished in ${durationFormatted}!`;
          showToast(successToast, "success", 8000);
          if (useObvpm && !obvpmResume && Array.isArray(state.scenes)) {
            let clearedAny = false;
            state.scenes.forEach(s => {
              if (s && s.video_url) {
                s.video_url = null;
                if (s.status === "done") s.status = "ready";
                clearedAny = true;
              }
            });
            if (clearedAny) {
              renderScenes();
              saveUiState(true);
            }
          }
          if (useObvpm && typeof window._vmRefreshObvpmStatus === "function") window._vmRefreshObvpmStatus();

          setTimeout(() => {
            btnProg.stop();
            if (btnAnimatic) btnAnimatic.disabled = false;
            playClip(job.output_file, false);
          }, 1200);
        } else if (job.stage === "cancelled" || job.cancel_requested) {
          pollDone = true;
          clearInterval(pollTimer);
          btnProg.stop();
          if (btnAnimatic) btnAnimatic.disabled = false;
          if (useObvpm && typeof window._vmRefreshObvpmStatus === "function") window._vmRefreshObvpmStatus();
          showToast(t("cancelledToast") || (currentLang === "de" ? "Generierung wurde abgebrochen." : "Generation cancelled."), "info", 5000);
        } else if (job.stage === "error") {
          pollDone = true;
          clearInterval(pollTimer);
          btnProg.stop();
          if (btnAnimatic) btnAnimatic.disabled = false;
          if (useObvpm && typeof window._vmRefreshObvpmStatus === "function") window._vmRefreshObvpmStatus();
          showToast(t("renderingError") + job.error, "error", 8000);
        }
      } catch (e) {
        console.warn("Polling active job error:", e);
      }
    }, 1000);

  } catch (err) {
    btnProg.stop();
    showToast(t("renderRequestFailed") + err, "error");
    if (btnAnimatic) btnAnimatic.disabled = false;
  }
}

// --- Stitch Scenes ---
async function stitchAllScenes() {
  const useObvpm = Boolean(vmGetEl("obvpmEnabled")?.checked);
  const obvpmProj = (vmGetEl("obvpmProjectInput")?.value || vmGetEl("obvpmProjectSelect")?.value || "").trim();
  const clips = state.scenes.map(s => s.video_url).filter(Boolean);
  const activeCount = state.scenes.filter(s => s.enabled !== false).length;

  // When Seamless Latent Chain (OBVPM) is active, always export the OBVPM chain directly
  // instead of falling back to standalone /api/video/stitch (which fails on missing segment files).
  if (useObvpm) {
    if (!obvpmProj) {
      showToast(
        currentLang === "de"
          ? "Bitte zuerst einen OBVPM-Projektnamen angeben oder ein Projekt auswählen."
          : "Please enter or select an OBVPM project name first.",
        "warn",
        5000
      );
      return;
    }
    const obvpmSel = vmGetEl("obvpmProjectSelect");
    const obvpmOpt = obvpmSel ? Array.from(obvpmSel.options).find(o => o.value === obvpmProj) : null;
    const obvpmClipCount = obvpmOpt ? (parseInt(obvpmOpt.getAttribute("data-done") || "0", 10) || 0) : 0;
    try {
      const res = await fetch("/api/video/obvpm/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: obvpmProj,
          title: (vmGetEl("storyboardTitleInput")?.value || obvpmProj).trim(),
          crf: getVideoCrf(),
        }),
      });
      const data = await res.json();
      if (data.ok && data.video_url) {
        const countSuffix = obvpmClipCount > 0 ? ` (${obvpmClipCount} Clip(s))` : "";
        showToast(
          currentLang === "de"
            ? `✅ OBVPM-Kette "${obvpmProj}" exportiert${countSuffix}.`
            : `✅ OBVPM chain "${obvpmProj}" exported${countSuffix}.`,
          "success",
          5000
        );
        playClip(data.video_url, false);
      } else {
        showToast((currentLang === "de" ? "OBVPM Export fehlgeschlagen: " : "OBVPM export failed: ") + (data.error || ""), "error", 6000);
      }
    } catch (err) {
      showToast(t("stitchNetworkError") + err, "error");
    }
    return;
  }

  if (clips.length === 0) {
    showToast(
      currentLang === "de"
        ? "Keine gerenderten Szenen vorhanden. Bitte zuerst Szenen rendern."
        : "No rendered scenes found. Please render storyboard scenes first.",
      "warn",
      5000
    );
    return;
  }
  const upscaleCfg = getAutoUpscaleConfig();
  const bgmPath = vmGetEl("bgmPath").value.trim();
  const lutVal = vmGetEl("selFilmLut")?.value || "";

  try {
    const res = await fetch("/api/video/stitch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        clips: clips,
        upscale_1080p: upscaleCfg.enabled,
        upscale_target: upscaleCfg.target,
        bgm_path: getStoryboardAudioMode() === "mute" ? "" : bgmPath,
        lut: lutVal,
        audio_mode: getStoryboardAudioMode(),
      })
    });
    const data = await res.json();
    if (data.ok && data.output_file) {
      showToast(t("stitchSuccess"), "success");
      playClip(data.output_file, false);
    } else {
      const errText = data.error || "";
      const missingSeg = errText.includes("Keine der angegebenen Segment-Dateien");
      if (missingSeg && currentLang === "de") {
        showToast(
          "Die verknüpften Einzelclips existieren nicht mehr auf der Festplatte (alte Vorschau-Links mit ✕ entfernen oder Szenen neu rendern).",
          "error",
          7000
        );
      } else {
        showToast(t("stitchFailed") + errText, "error");
      }
    }
  } catch (err) {
    showToast(t("stitchNetworkError") + err, "error");
  }
}

function getEffectiveVideoSeed() {
  const input = vmGetEl("videoSeed");
  if (vmGetEl("chkRandomSeed")?.checked) {
    const rnd = Math.floor(100000 + Math.random() * 900000000);
    if (input) input.value = rnd;
    return rnd;
  }
  return parseInt(input?.value, 10) || 424242;
}

// --- Quick Clip Render ---
async function renderQuickClip() {
  const prompt = vmGetEl("quickPrompt").value.trim();
  if (!prompt) {
    showToast(t("quickPromptRequired"), "warn");
    return;
  }

  // Pre-check if another job is already rendering
  try {
    const jobRes = await fetch("/api/video/jobs/active");
    if (jobRes.ok) {
      const active = await jobRes.json();
      if (active && active.is_running) {
        showToast(
          currentLang === "de"
            ? `Ein anderer Render-Job (${active.type || "Job"}) läuft bereits! Bitte warten oder abbrechen.`
            : `Another render job (${active.type || "job"}) is currently active! Please wait or cancel it.`,
          "warn",
          6000
        );
        return;
      }
    }
  } catch (e) {}

  const titleInput = vmGetEl("quickTitleInput");
  const clipTitle = titleInput ? titleInput.value.trim() : "";
  const duration = parseFloat(vmGetEl("quickDuration").value) || 5.0;
  const resVal = vmGetEl("selResolution").value;
  const fpsVal = parseInt(vmGetEl("selFps").value) || 24;

  if (state.comfyConnected) {
    const isReady = await ensureDirectorReady();
    if (!isReady) return;
  }

  const pDoneBadge = vmGetEl("quickDoneBadge");
  const btnAddQuickSb = vmGetEl("btnAddQuickToStoryboard");
  resetCancelButtons();
  if (pDoneBadge) pDoneBadge.style.display = "none";
  if (btnAddQuickSb) btnAddQuickSb.style.display = "none";

  const btnProg = beginVmButtonProgress({
    btnId: "btnRenderQuick",
    fillId: "btnRenderQuickFill",
    textId: "btnRenderQuickText",
    cancelId: "btnCancelQuick",
    labelKey: "btnRenderQuick",
    initialStage: t("progressGeneratingClip"),
  });

  const pollInterval = startJobProgressPoller(null, null, null, btnProg);

  try {
    const quickAudioModeVal = vmGetEl("quickAudioMode")?.value || state.quickClip.audio_mode || "native";
    const quickDialogueVal = (vmGetEl("quickDialogueInput")?.value || "").trim();
    const quickDialogueLangVal = vmGetEl("selQuickDialogueLang")?.value || "German";
    const res = await fetch("/api/video/render_quick", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: clipTitle,
        prompt,
        dialogue_text: quickDialogueVal,
        dialogue_lang: quickDialogueLangVal,
        audio_mode: quickAudioModeVal,
        duration,
        resolution: resVal,
        fps: fpsVal,
        seed: getEffectiveVideoSeed(),
        first_frame: state.quickClip.first_frame,
        last_frame: state.quickClip.last_frame,
        image_mode: state.quickClip.image_mode || "first_frame",
        auto_sound: quickAudioModeVal === "auto" || quickAudioModeVal === "bgm",
        audio_file: state.quickClip.audio_file,
        audio_start: parseFloat(vmGetEl("quickAudioStartSec")?.value) || 0.0,
        audio_volume: state.quickClip.audio_volume ?? 1.0,
        turbo: isTurboMode(),
        turbo_mode: getTurboMode(),
        auto_upscale: getAutoUpscaleConfig().enabled,
        upscale_engine: getAutoUpscaleConfig().engine,
        upscale_target: getAutoUpscaleConfig().target,
        refpacks: Array.isArray(state.quickClip.refpacks) ? state.quickClip.refpacks : [],
        ...getH3MemPatchFlags(),
      })
    });
    const data = await res.json();
    clearInterval(pollInterval);

    if (data.ok && data.video_url) {
      btnProg.setDone();
      state.quickClip.video_url = data.video_url;
      if (btnAddQuickSb) btnAddQuickSb.style.display = "inline-flex";

      const durationFormatted = data.duration_formatted || formatDurationReadable(btnProg.getElapsed());
      const soundInfo = data.sound_track ? ` • 🎵 ${data.sound_track}` : "";
      if (pDoneBadge) {
        pDoneBadge.style.display = "block";
        pDoneBadge.textContent = (currentLang === "de"
          ? `✅ Fertiggestellt in ${durationFormatted}`
          : `✅ Completed in ${durationFormatted}`) + soundInfo;
      }
      const successToast = (currentLang === "de"
        ? `Quick Clip fertig in ${durationFormatted}!`
        : `Quick Clip rendered in ${durationFormatted}!`) + soundInfo;
      showToast(successToast, "success", 7000);

      setTimeout(() => {
        btnProg.stop();
        playClip(data.video_url, false);
      }, 1200);
    } else {
      showToast(t("quickRenderFailed") + (data.error || ""), "error");
      btnProg.stop();
    }
  } catch (err) {
    clearInterval(pollInterval);
    showToast(t("quickRenderError") + err, "error");
    btnProg.stop();
  }
}

// --- AI Storyboard Generator ---
async function generateAiStoryboard() {
  const idea = vmGetEl("aiIdeaInput").value;
  const count = vmGetEl("aiShotCount").value;
  const btn = vmGetEl("btnAiDraft");

  btn.disabled = true;
  btn.textContent = t("drafting");

  try {
    const res = await fetch("/api/video/ai/storyboard_assistant", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ idea, shot_count: count, vibe: "cinematic" })
    });
    if (!res.ok) throw new Error("AI Assistant failed");
    const data = await res.json();
    if (data.storyboard) {
      state.scenes = data.storyboard;
      renderScenes();
      const badge = vmGetEl("aiDirectorBadge");
      if (badge && data.provider) {
        badge.textContent = "Director: " + data.provider;
        badge.style.display = "inline";
      }
      showToast(currentLang === "de" ? `Storyboard erfolgreich mit ${data.provider || "AI"} generiert!` : `Storyboard generated successfully with ${data.provider || "AI"}!`, "success");
    }
  } catch (err) {
    showToast("Error drafting storyboard: " + err, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = t("generateStoryboard");
  }
}

// --- Quick Frame Reset ---
function resetQuickFrame(type) {
  if (type === "first") {
    state.quickClip.first_frame = null;
    const drop = vmGetEl("quickFirstFrameDrop");
    if (drop) {
      drop.classList.remove("has-image");
      drop.innerHTML = `<span style="font-size:11px; color:var(--mute);">${t("dropImagePrompt")}</span>`;
    }
  } else {
    state.quickClip.last_frame = null;
    const drop = vmGetEl("quickLastFrameDrop");
    if (drop) {
      drop.classList.remove("has-image");
      drop.innerHTML = `<span style="font-size:11px; color:var(--mute);">${t("dropImagePrompt")}</span>`;
    }
  }
  saveUiState();
}

// --- Long Clip Frame Reset ---
function resetLongFrame(type) {
  if (type === "first") {
    state.longClip.first_frame = null;
    const drop = vmGetEl("longFirstFrameDrop");
    if (drop) {
      drop.classList.remove("has-image");
      drop.innerHTML = `<span style="font-size:11px; color:var(--mute);">${t("dropImagePrompt")}</span>`;
    }
  } else {
    state.longClip.last_frame = null;
    const drop = vmGetEl("longLastFrameDrop");
    if (drop) {
      drop.classList.remove("has-image");
      drop.innerHTML = `<span style="font-size:11px; color:var(--mute);">${t("dropImagePrompt")}</span>`;
    }
  }
  saveUiState();
}

// --- Quick Clip Audio & Waveform Handling ---
let quickAudioData = {
  totalDuration: 0,
  peaks: null,
};
let quickAudioPreviewEl = null;
let quickAudioPreviewRaf = null;
let isQuickWaveformDragging = false;
let quickWaveformDragMode = null;
let quickDragMoveOffset = 0;
const _quickAudioPeakCache = new Map();

function formatTimeSec(sec) {
  if (isNaN(sec) || sec < 0) sec = 0;
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  const ms = Math.floor((sec % 1) * 10);
  return `${m}:${s.toString().padStart(2, "0")}.${ms}`;
}

// --- Quick Clip Duration Preset Helper ---
function updateQuickDurationButtons(sec) {
  const val = parseFloat(sec);
  document.querySelectorAll("#vm_quickDurationPresets .duration-preset-btn").forEach(btn => {
    const bDur = parseFloat(btn.getAttribute("data-dur"));
    btn.classList.toggle("active", bDur === val);
  });
}

window.setQuickDuration = function(sec) {
  const el = vmGetEl("quickDuration");
  if (el) {
    el.value = sec;
  }
  updateQuickDurationButtons(sec);
  updateQuickWaveformUI();
  renderQuickWaveformCanvas();
  saveUiState();
};

function getQuickAudioClipDuration() {
  const durInput = vmGetEl("quickDuration");
  return parseFloat(durInput ? durInput.value : 5.0) || 5.0;
}

function getQuickAudioStartSec() {
  const inp = vmGetEl("quickAudioStartSec");
  return parseFloat(inp ? inp.value : 0.0) || 0.0;
}

function setQuickAudioStartSec(val) {
  const inp = vmGetEl("quickAudioStartSec");
  const total = quickAudioData.totalDuration || 0;
  const clipDur = getQuickAudioClipDuration();
  const maxStart = Math.max(0, total - clipDur);
  const clamped = Math.max(0, Math.min(maxStart, val));
  if (inp && document.activeElement !== inp) {
    inp.value = clamped.toFixed(1);
  }
  updateQuickWaveformUI();
  renderQuickWaveformCanvas();
  saveUiState();
}

function updateQuickWaveformUI() {
  const total = quickAudioData.totalDuration || 0;
  const clipDur = getQuickAudioClipDuration();
  const start = getQuickAudioStartSec();
  const endSec = Math.min(total, start + clipDur);

  const infoLbl = vmGetEl("quickWaveformInfo");
  if (infoLbl) {
    if (total > 0) {
      infoLbl.textContent = `${formatTimeSec(start)} - ${formatTimeSec(endSec)} (${clipDur.toFixed(1)}s)`;
    } else {
      infoLbl.textContent = `0:00.0 - ${formatTimeSec(clipDur)} (${clipDur.toFixed(1)}s)`;
    }
  }

  const durInfo = vmGetEl("quickAudioDurationInfo");
  if (durInfo && total > 0) {
    durInfo.textContent = currentLang === "de"
      ? `Gesamtlänge: ${formatTimeSec(total)}`
      : `Total: ${formatTimeSec(total)}`;
  }
}

async function loadQuickAudioWaveform(url) {
  if (!url) return;
  if (_quickAudioPeakCache.has(url)) {
    quickAudioData = _quickAudioPeakCache.get(url);
    initQuickWaveformMouseEvents();
    updateQuickWaveformUI();
    renderQuickWaveformCanvas();
    return;
  }
  try {
    const resp = await fetch(url);
    const ab = await resp.arrayBuffer();
    const AC = window.AudioContext || window.webkitAudioContext;
    const ctx = new AC();
    const audioBuf = await ctx.decodeAudioData(ab);
    const totalDuration = audioBuf.duration;
    const channelData = audioBuf.getChannelData(0);
    const numBars = 220;
    const blockSize = Math.max(1, Math.floor(channelData.length / numBars));
    const peaks = new Float32Array(numBars);
    let maxPeak = 0.001;
    for (let i = 0; i < numBars; i++) {
      const start = i * blockSize;
      let sum = 0;
      const step = Math.max(1, Math.floor(blockSize / 32));
      for (let j = 0; j < blockSize; j += step) {
        const v = Math.abs(channelData[start + j] || 0);
        if (v > sum) sum = v;
      }
      peaks[i] = sum;
      if (sum > maxPeak) maxPeak = sum;
    }
    for (let i = 0; i < numBars; i++) {
      peaks[i] = Math.min(1.0, peaks[i] / maxPeak);
    }
    try { ctx.close(); } catch (_) {}
    quickAudioData = { totalDuration, peaks };
    _quickAudioPeakCache.set(url, quickAudioData);
    initQuickWaveformMouseEvents();
    updateQuickWaveformUI();
    renderQuickWaveformCanvas();
  } catch (err) {
    console.error("Waveform load error:", err);
  }
}

function renderQuickWaveformCanvas() {
  const canvas = vmGetEl("quickWaveformCanvas");
  if (!canvas) return;
  const wrap = vmGetEl("quickWaveformWrap");
  if (wrap) {
    const rect = wrap.getBoundingClientRect();
    if (rect.width > 0 && (canvas.width !== Math.floor(rect.width) || canvas.height !== Math.floor(rect.height))) {
      canvas.width = Math.floor(rect.width);
      canvas.height = Math.floor(rect.height);
    }
  }

  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  const peaks = quickAudioData.peaks;
  const total = quickAudioData.totalDuration || 0;
  const clipDur = getQuickAudioClipDuration();
  const startSec = getQuickAudioStartSec();

  const startFrac = total > 0 ? Math.max(0, Math.min(1, startSec / total)) : 0;
  const endFrac = total > 0 ? Math.max(0, Math.min(1, (startSec + clipDur) / total)) : Math.min(1, clipDur / 30);
  const selX1 = startFrac * w;
  const selX2 = endFrac * w;

  ctx.fillStyle = "rgba(246, 103, 68, 0.18)";
  ctx.fillRect(selX1, 0, Math.max(2, selX2 - selX1), h);

  ctx.strokeStyle = "#f66744";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(selX1, 0); ctx.lineTo(selX1, h);
  ctx.moveTo(selX2, 0); ctx.lineTo(selX2, h);
  ctx.stroke();

  if (peaks && peaks.length > 0) {
    const barWidth = Math.max(1, (w / peaks.length) - 1);
    for (let i = 0; i < peaks.length; i++) {
      const bx = (i / peaks.length) * w;
      const barHeight = Math.max(2, peaks[i] * (h - 8));
      const by = (h - barHeight) / 2;
      const inSelection = bx >= selX1 && bx <= selX2;
      ctx.fillStyle = inSelection ? "#f66744" : "#4a5568";
      ctx.fillRect(bx, by, barWidth, barHeight);
    }
  } else {
    ctx.fillStyle = "rgba(255, 255, 255, 0.25)";
    ctx.font = "11px Inter, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(currentLang === "de" ? "Keine Audiodaten geladen" : "No audio loaded", w / 2, h / 2 + 4);
  }

  if (quickAudioPreviewEl && !quickAudioPreviewEl.paused && total > 0) {
    const playFrac = quickAudioPreviewEl.currentTime / total;
    const playX = playFrac * w;
    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(playX, 0); ctx.lineTo(playX, h);
    ctx.stroke();
  }
}

function initQuickWaveformMouseEvents() {
  const wrap = vmGetEl("quickWaveformWrap");
  if (!wrap || wrap._mouseInited) return;
  wrap._mouseInited = true;

  let isDragging = false;
  const updateFromPointer = (e) => {
    const rect = wrap.getBoundingClientRect();
    const x = Math.max(0, Math.min(rect.width, e.clientX - rect.left));
    const total = quickAudioData.totalDuration || 0;
    if (total <= 0) return;
    const frac = Math.max(0, Math.min(1, x / rect.width));
    const clickSec = frac * total;
    setQuickAudioStartSec(clickSec);
  };

  wrap.addEventListener("mousedown", (e) => {
    if (e.button !== 0) return;
    isDragging = true;
    if (quickAudioPreviewEl && !quickAudioPreviewEl.paused) stopQuickAudioPreview();
    updateFromPointer(e);
  });
  window.addEventListener("mousemove", (e) => {
    if (isDragging) updateFromPointer(e);
  });
  window.addEventListener("mouseup", () => {
    if (isDragging) isDragging = false;
  });
  window.addEventListener("resize", () => {
    if (wrap.offsetParent) {
      renderQuickWaveformCanvas();
    }
  });
}

function toggleQuickAudioPreview() {
  if (quickAudioPreviewEl && !quickAudioPreviewEl.paused) {
    stopQuickAudioPreview();
  } else {
    playQuickAudioRange();
  }
}

function playQuickAudioRange() {
  if (!state.quickClip.audio_file) return;
  const start = getQuickAudioStartSec();
  const clipDur = getQuickAudioClipDuration();
  const endSec = start + clipDur;

  if (!quickAudioPreviewEl) {
    quickAudioPreviewEl = new Audio();
  }
  quickAudioPreviewEl.src = state.quickClip.audio_file;
  quickAudioPreviewEl.volume = state.quickClip.audio_volume ?? 1.0;
  quickAudioPreviewEl.currentTime = start;

  const btnIco = vmGetEl("icoPreviewQuickAudio");
  const btnTxt = vmGetEl("txtPreviewQuickAudio");
  if (btnIco) btnIco.textContent = "⏹";
  if (btnTxt) btnTxt.textContent = t("stopBtn");

  quickAudioPreviewEl.play().catch(e => console.error("Preview play failed:", e));

  const checkEnd = () => {
    if (!quickAudioPreviewEl || quickAudioPreviewEl.paused) return;
    if (quickAudioPreviewEl.currentTime >= endSec || quickAudioPreviewEl.ended) {
      stopQuickAudioPreview();
      return;
    }
    renderQuickWaveformCanvas();
    quickAudioPreviewRaf = requestAnimationFrame(checkEnd);
  };
  quickAudioPreviewRaf = requestAnimationFrame(checkEnd);
}

function stopQuickAudioPreview() {
  if (quickAudioPreviewRaf) {
    cancelAnimationFrame(quickAudioPreviewRaf);
    quickAudioPreviewRaf = null;
  }
  if (quickAudioPreviewEl) {
    quickAudioPreviewEl.pause();
  }
  const btnIco = vmGetEl("icoPreviewQuickAudio");
  const btnTxt = vmGetEl("txtPreviewQuickAudio");
  if (btnIco) btnIco.textContent = "▶";
  if (btnTxt) btnTxt.textContent = t("btnPreviewAudioRange") || (currentLang === "de" ? "Vorhören" : "Preview");
  renderQuickWaveformCanvas();
}

function syncQuickAudioModeUI() {
  const modeSel = vmGetEl("quickAudioMode");
  const mode = (modeSel ? modeSel.value : state.quickClip.audio_mode) || "native";
  state.quickClip.audio_mode = mode;

  const chk = vmGetEl("chkQuickAudio");
  if (chk) chk.checked = (mode === "auto" || mode === "bgm");

  const hintEl = vmGetEl("quickAudioModeHint");
  const uploadActions = vmGetEl("quickAudioUploadActions");
  const controls = vmGetEl("quickAudioControls");

  if (hintEl) {
    if (mode === "reference") hintEl.textContent = t("longAudioModeHintReference");
    else if (mode === "auto") hintEl.textContent = t("quickAudioModeHintAuto");
    else if (mode === "bgm") hintEl.textContent = t("quickAudioModeHintBgm");
    else if (mode === "mute") hintEl.textContent = t("longAudioModeHintMute");
    else hintEl.textContent = t("longAudioModeHintNative");
  }

  const needsUpload = mode === "reference" || mode === "bgm";
  if (uploadActions) uploadActions.style.display = needsUpload ? "flex" : "none";
  if (controls) controls.style.display = (needsUpload && state.quickClip.audio_file) ? "block" : "none";
}

function appendQuickPromptChip(chipText) {
  const promptEl = vmGetEl("quickPrompt");
  if (!promptEl || !chipText) return;
  const cur = promptEl.value.trim();
  if (cur.toLowerCase().includes(chipText.toLowerCase())) {
    promptEl.focus();
    return;
  }
  if (!cur) {
    promptEl.value = chipText;
  } else {
    const sep = cur.endsWith(",") || cur.endsWith(".") ? " " : ", ";
    promptEl.value = cur + sep + chipText;
  }
  promptEl.focus();
  saveUiState();
}

async function handleQuickAudioSelected(file) {
  try {
    const data = await uploadAudioFile(file);
    state.quickClip.audio_file = data.url;
    state.quickClip.audio_filename = data.filename || file.name;
    if (state.quickClip.audio_mode !== "bgm") {
      state.quickClip.audio_mode = "reference";
      if (vmGetEl("quickAudioMode")) vmGetEl("quickAudioMode").value = "reference";
    }

    const chk = vmGetEl("chkQuickAudio");
    const badge = vmGetEl("quickAudioBadge");
    const clearBtn = vmGetEl("btnClearQuickAudio");
    const controls = vmGetEl("quickAudioControls");
    const volInput = vmGetEl("quickAudioVolume");

    if (chk) chk.checked = true;
    if (badge) {
      badge.textContent = `🎵 ${state.quickClip.audio_filename}`;
      badge.style.display = "inline-block";
    }
    if (clearBtn) clearBtn.style.display = "inline-block";
    if (controls) controls.style.display = "block";
    if (volInput) {
      volInput.value = Math.round((state.quickClip.audio_volume ?? 1.0) * 100);
      updateQuickAudioVolumeDisplay(volInput.value);
    }
    loadQuickAudioWaveform(data.url);
    syncQuickAudioModeUI();
    saveUiState();
    showToast(currentLang === "de" ? "Sound für Quick Clip geladen!" : "Audio track loaded for Quick Clip!", "success");
  } catch (err) {
    showToast(t("audioUploadFailed") + err, "error");
  }
}

function resetQuickAudio() {
  stopQuickAudioPreview();
  state.quickClip.audio_file = null;
  state.quickClip.audio_filename = "";
  quickAudioData = { totalDuration: 0, peaks: null };

  const badge = vmGetEl("quickAudioBadge");
  const clearBtn = vmGetEl("btnClearQuickAudio");
  const controls = vmGetEl("quickAudioControls");
  const fileInput = vmGetEl("quickAudioFileInput");
  const info = vmGetEl("quickAudioDurationInfo");

  if (badge) badge.style.display = "none";
  if (clearBtn) clearBtn.style.display = "none";
  if (controls) controls.style.display = "none";
  if (info) info.textContent = "";
  if (fileInput) fileInput.value = "";
  saveUiState();
}

// --- Long Clip Duration Preset Helper ---
function updateLongDurationButtons(sec) {
  const val = parseFloat(sec);
  document.querySelectorAll("#vm_longDurationPresets .duration-preset-btn").forEach(btn => {
    const bDur = parseFloat(btn.getAttribute("data-dur"));
    btn.classList.toggle("active", bDur === val);
  });
}

window.setLongDuration = function(sec) {
  const el = vmGetEl("longDuration");
  if (el) {
    el.value = sec;
  }
  updateLongDurationButtons(sec);
  updateLongWaveformUI();
  renderLongWaveformCanvas();
  saveUiState();
};

// --- Long Clip Audio & Waveform Handling ---
let longAudioData = {
  totalDuration: 0,
  peaks: null,
};
let longAudioPreviewEl = null;
let longAudioPreviewRaf = null;

function getLongAudioClipDuration() {
  const durInput = vmGetEl("longDuration");
  return Math.max(5.0, parseFloat(durInput ? durInput.value : 30.0) || 30.0);
}

function getLongAudioStartSec() {
  const inp = vmGetEl("longAudioStartSec");
  return parseFloat(inp ? inp.value : 0.0) || 0.0;
}

function setLongAudioStartSec(val) {
  const inp = vmGetEl("longAudioStartSec");
  const total = longAudioData.totalDuration || 0;
  const clipDur = getLongAudioClipDuration();
  const maxStart = Math.max(0, total - clipDur);
  const clamped = Math.max(0, Math.min(maxStart, val));
  if (inp && document.activeElement !== inp) {
    inp.value = clamped.toFixed(1);
  }
  updateLongWaveformUI();
  renderLongWaveformCanvas();
  saveUiState();
}

function updateLongWaveformUI() {
  const total = longAudioData.totalDuration || 0;
  const clipDur = getLongAudioClipDuration();
  const start = getLongAudioStartSec();
  const endSec = Math.min(total, start + clipDur);

  const infoLbl = vmGetEl("longWaveformInfo");
  if (infoLbl) {
    if (total > 0) {
      infoLbl.textContent = `${formatTimeSec(start)} - ${formatTimeSec(endSec)} (${clipDur.toFixed(1)}s)`;
    } else {
      infoLbl.textContent = `0:00.0 - ${formatTimeSec(clipDur)} (${clipDur.toFixed(1)}s)`;
    }
  }

  const durInfo = vmGetEl("longAudioDurationInfo");
  if (durInfo && total > 0) {
    durInfo.textContent = currentLang === "de"
      ? `Gesamtlänge: ${formatTimeSec(total)}`
      : `Total: ${formatTimeSec(total)}`;
  }
}

async function loadLongAudioWaveform(url) {
  if (!url) {
    longAudioData.peaks = null;
    longAudioData.totalDuration = 0;
    updateLongWaveformUI();
    renderLongWaveformCanvas();
    return;
  }
  try {
    const resp = await fetch(url);
    const ab = await resp.arrayBuffer();
    const AC = window.AudioContext || window.webkitAudioContext;
    const ctx = new AC();
    const audioBuf = await ctx.decodeAudioData(ab);
    const totalDuration = audioBuf.duration;
    const channelData = audioBuf.getChannelData(0);
    const numBars = 220;
    const blockSize = Math.max(1, Math.floor(channelData.length / numBars));
    const peaks = new Float32Array(numBars);
    let maxPeak = 0.001;
    for (let i = 0; i < numBars; i++) {
      const start = i * blockSize;
      let sum = 0;
      const step = Math.max(1, Math.floor(blockSize / 32));
      for (let j = 0; j < blockSize; j += step) {
        const v = Math.abs(channelData[start + j] || 0);
        if (v > sum) sum = v;
      }
      peaks[i] = sum;
      if (sum > maxPeak) maxPeak = sum;
    }
    for (let i = 0; i < numBars; i++) {
      peaks[i] = peaks[i] / maxPeak;
    }
    longAudioData.peaks = peaks;
    longAudioData.totalDuration = totalDuration;
    try { ctx.close(); } catch (e) {}

    updateLongWaveformUI();
    renderLongWaveformCanvas();
  } catch (err) {
    console.error("Long waveform load error:", err);
  }
}

function renderLongWaveformCanvas() {
  const canvas = vmGetEl("longWaveformCanvas");
  if (!canvas) return;
  const wrap = vmGetEl("longWaveformWrap");
  if (wrap) {
    const rect = wrap.getBoundingClientRect();
    if (rect.width > 0 && (canvas.width !== Math.floor(rect.width) || canvas.height !== Math.floor(rect.height))) {
      canvas.width = Math.floor(rect.width);
      canvas.height = Math.floor(rect.height);
    }
  }

  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  const peaks = longAudioData.peaks;
  const total = longAudioData.totalDuration || 0;
  const clipDur = getLongAudioClipDuration();
  const startSec = getLongAudioStartSec();

  const startFrac = total > 0 ? Math.max(0, Math.min(1, startSec / total)) : 0;
  const endFrac = total > 0 ? Math.max(0, Math.min(1, (startSec + clipDur) / total)) : Math.min(1, clipDur / 30);
  const selX1 = startFrac * w;
  const selX2 = endFrac * w;

  ctx.fillStyle = "rgba(246, 103, 68, 0.18)";
  ctx.fillRect(selX1, 0, Math.max(2, selX2 - selX1), h);

  ctx.strokeStyle = "#f66744";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(selX1, 0); ctx.lineTo(selX1, h);
  ctx.moveTo(selX2, 0); ctx.lineTo(selX2, h);
  ctx.stroke();

  if (peaks && peaks.length > 0) {
    const barWidth = Math.max(1, (w / peaks.length) - 1);
    for (let i = 0; i < peaks.length; i++) {
      const bx = (i / peaks.length) * w;
      const barHeight = Math.max(2, peaks[i] * (h - 8));
      const by = (h - barHeight) / 2;
      const inSelection = bx >= selX1 && bx <= selX2;
      ctx.fillStyle = inSelection ? "#f66744" : "#4a5568";
      ctx.fillRect(bx, by, barWidth, barHeight);
    }
  } else {
    ctx.fillStyle = "rgba(255, 255, 255, 0.25)";
    ctx.font = "11px Inter, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(currentLang === "de" ? "Keine Audiodaten geladen" : "No audio loaded", w / 2, h / 2 + 4);
  }

  if (longAudioPreviewEl && !longAudioPreviewEl.paused && total > 0) {
    const playFrac = longAudioPreviewEl.currentTime / total;
    const playX = playFrac * w;
    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(playX, 0); ctx.lineTo(playX, h);
    ctx.stroke();
  }
}

function initLongWaveformInteractions() {
  const wrap = vmGetEl("longWaveformWrap");
  if (!wrap) return;

  let isDragging = false;
  const updateFromPointer = (e) => {
    const rect = wrap.getBoundingClientRect();
    const x = Math.max(0, Math.min(rect.width, e.clientX - rect.left));
    const total = longAudioData.totalDuration || 0;
    if (total <= 0) return;
    const frac = Math.max(0, Math.min(1, x / rect.width));
    const clickSec = frac * total;
    setLongAudioStartSec(clickSec);
  };

  wrap.addEventListener("mousedown", (e) => {
    isDragging = true;
    updateFromPointer(e);
  });
  window.addEventListener("mousemove", (e) => {
    if (isDragging) updateFromPointer(e);
  });
  window.addEventListener("mouseup", () => {
    if (isDragging) isDragging = false;
  });
}

function updateLongAudioVolumeDisplay(val) {
  const txt = vmGetEl("longAudioVolumeText");
  if (txt) {
    const pattern = t("quickAudioVolumePrefix") || (currentLang === "de" ? "🔊 Lautstärke: {vol}%" : "🔊 Volume: {vol}%");
    txt.textContent = pattern.replace("{vol}", val);
  }
}

function togglePreviewLongAudioRange() {
  if (longAudioPreviewEl && !longAudioPreviewEl.paused) {
    stopLongAudioPreview();
  } else {
    playLongAudioRange();
  }
}

function playLongAudioRange() {
  if (!state.longClip.audio_file) return;
  const start = getLongAudioStartSec();
  const clipDur = getLongAudioClipDuration();
  const endSec = start + clipDur;

  if (!longAudioPreviewEl) {
    longAudioPreviewEl = new Audio();
  }
  longAudioPreviewEl.src = state.longClip.audio_file;
  longAudioPreviewEl.volume = state.longClip.audio_volume ?? 1.0;
  longAudioPreviewEl.currentTime = start;

  const btnIco = vmGetEl("icoPreviewLongAudio");
  const btnTxt = vmGetEl("txtPreviewLongAudio");
  if (btnIco) btnIco.textContent = "⏸";
  if (btnTxt) btnTxt.textContent = currentLang === "de" ? "Stopp" : "Stop";

  longAudioPreviewEl.play().catch(e => console.error("Preview play failed:", e));

  const checkEnd = () => {
    if (!longAudioPreviewEl || longAudioPreviewEl.paused) return;
    if (longAudioPreviewEl.currentTime >= endSec || longAudioPreviewEl.ended) {
      stopLongAudioPreview();
      return;
    }
    renderLongWaveformCanvas();
    longAudioPreviewRaf = requestAnimationFrame(checkEnd);
  };
  longAudioPreviewRaf = requestAnimationFrame(checkEnd);
}

function stopLongAudioPreview() {
  if (longAudioPreviewRaf) {
    cancelAnimationFrame(longAudioPreviewRaf);
    longAudioPreviewRaf = null;
  }
  if (longAudioPreviewEl) {
    longAudioPreviewEl.pause();
  }
  const btnIco = vmGetEl("icoPreviewLongAudio");
  const btnTxt = vmGetEl("txtPreviewLongAudio");
  if (btnIco) btnIco.textContent = "▶";
  if (btnTxt) btnTxt.textContent = t("btnPreviewAudioRange") || (currentLang === "de" ? "Vorhören" : "Preview");
  renderLongWaveformCanvas();
}

function syncLongAudioModeUI() {
  const modeSel = vmGetEl("longAudioMode");
  const mode = (modeSel ? modeSel.value : state.longClip.audio_mode) || "native";
  state.longClip.audio_mode = mode;

  const hintEl = vmGetEl("longAudioModeHint");
  const uploadActions = vmGetEl("longAudioUploadActions");
  const controls = vmGetEl("longAudioControls");

  if (hintEl) {
    if (mode === "reference") hintEl.textContent = t("longAudioModeHintReference");
    else if (mode === "bgm") hintEl.textContent = t("longAudioModeHintBgm");
    else if (mode === "mute") hintEl.textContent = t("longAudioModeHintMute");
    else hintEl.textContent = t("longAudioModeHintNative");
  }

  const needsUpload = mode === "reference" || mode === "bgm";
  if (uploadActions) uploadActions.style.display = needsUpload ? "flex" : "none";
  if (controls) controls.style.display = (needsUpload && state.longClip.audio_file) ? "block" : "none";
}

function appendLongPromptChip(chipText) {
  const promptEl = vmGetEl("longPrompt");
  if (!promptEl || !chipText) return;
  const cur = promptEl.value.trim();
  if (cur.toLowerCase().includes(chipText.toLowerCase())) {
    promptEl.focus();
    return;
  }
  if (!cur) {
    promptEl.value = chipText;
  } else {
    const sep = cur.endsWith(",") || cur.endsWith(".") ? " " : ", ";
    promptEl.value = cur + sep + chipText;
  }
  promptEl.focus();
  saveUiState();
}

async function handleLongAudioSelected(file) {
  try {
    const data = await uploadAudioFile(file);
    state.longClip.audio_file = data.url;
    state.longClip.audio_filename = data.filename || file.name;
    if (!state.longClip.audio_mode || state.longClip.audio_mode === "native" || state.longClip.audio_mode === "mute") {
      state.longClip.audio_mode = "reference";
      if (vmGetEl("longAudioMode")) vmGetEl("longAudioMode").value = "reference";
    }

    const badge = vmGetEl("longAudioBadge");
    const clearBtn = vmGetEl("btnClearLongAudio");
    const controls = vmGetEl("longAudioControls");
    const volInput = vmGetEl("longAudioVolume");

    if (badge) {
      badge.textContent = `🎵 ${state.longClip.audio_filename}`;
      badge.style.display = "inline-block";
    }
    if (clearBtn) clearBtn.style.display = "inline-block";
    if (controls) controls.style.display = "block";
    if (volInput) {
      volInput.value = Math.round((state.longClip.audio_volume ?? 1.0) * 100);
      updateLongAudioVolumeDisplay(volInput.value);
    }
    loadLongAudioWaveform(data.url);
    syncLongAudioModeUI();
    saveUiState();
    showToast(currentLang === "de" ? `Audiospur "${file.name}" geladen!` : `Audio track "${file.name}" loaded!`, "success");
  } catch (err) {
    showToast(t("audioUploadFailed") + err, "error");
  }
}

function clearLongAudio() {
  stopLongAudioPreview();
  state.longClip.audio_file = null;
  state.longClip.audio_filename = "";
  longAudioData = { totalDuration: 0, peaks: null };

  const badge = vmGetEl("longAudioBadge");
  const clearBtn = vmGetEl("btnClearLongAudio");
  const controls = vmGetEl("longAudioControls");
  const fileInput = vmGetEl("longAudioFileInput");
  const info = vmGetEl("longAudioDurationInfo");

  if (badge) badge.style.display = "none";
  if (clearBtn) clearBtn.style.display = "none";
  if (controls) controls.style.display = "none";
  if (info) info.textContent = "";
  if (fileInput) fileInput.value = "";
  updateLongWaveformUI();
  renderLongWaveformCanvas();
  saveUiState();
}

// --- Long Clip Render ---
async function renderLongClip() {
  const prompt = vmGetEl("longPrompt").value.trim();
  if (!prompt) {
    showToast(currentLang === "de" ? "Bitte gib einen Prompt für den Long Clip ein." : "Please enter a prompt for the long clip.", "warn");
    return;
  }

  try {
    const jobRes = await fetch("/api/video/jobs/active");
    if (jobRes.ok) {
      const active = await jobRes.json();
      if (active && active.is_running) {
        showToast(
          currentLang === "de"
            ? `Ein anderer Render-Job (${active.type || "Job"}) läuft bereits! Bitte warten oder abbrechen.`
            : `Another render job (${active.type || "job"}) is currently active! Please wait or cancel it.`,
          "warn",
          6000
        );
        return;
      }
    }
  } catch (e) {}

  const titleInput = vmGetEl("longTitleInput");
  const clipTitle = titleInput ? titleInput.value.trim() : "";
  const duration = parseFloat(vmGetEl("longDuration").value) || 30.0;
  const resVal = vmGetEl("selResolution").value;
  const fpsVal = parseInt(vmGetEl("selFps").value) || 24;
  const turbo = isTurboMode();

  if (state.comfyConnected) {
    const isReady = await ensureDirectorReady();
    if (!isReady) return;
  }

  const pDoneBadge = vmGetEl("longDoneBadge");
  const btnAddLongSb = vmGetEl("btnAddLongToStoryboard");
  resetCancelButtons();
  if (pDoneBadge) pDoneBadge.style.display = "none";
  if (btnAddLongSb) btnAddLongSb.style.display = "none";

  const btnProg = beginVmButtonProgress({
    btnId: "btnRenderLong",
    fillId: "btnRenderLongFill",
    textId: "btnRenderLongText",
    cancelId: "btnCancelLong",
    labelKey: "btnRenderLong",
    initialStage: t("progressGeneratingLong"),
  });

  const pollInterval = startJobProgressPoller(null, null, null, btnProg);

  try {
    const longAudioModeVal = vmGetEl("longAudioMode")?.value || state.longClip.audio_mode || "native";
    const longDialogueVal = (vmGetEl("longDialogueInput")?.value || "").trim();
    const longDialogueLangVal = vmGetEl("selLongDialogueLang")?.value || "German";
    const res = await fetch("/api/video/render_long_clip", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: clipTitle,
        prompt,
        dialogue_text: longDialogueVal,
        dialogue_lang: longDialogueLangVal,
        audio_mode: longAudioModeVal,
        duration,
        resolution: resVal,
        fps: fpsVal,
        seed: getEffectiveVideoSeed(),
        first_frame: state.longClip.first_frame,
        last_frame: state.longClip.last_frame,
        image_mode: state.longClip.image_mode || "first_frame",
        audio_file: state.longClip.audio_file,
        audio_start: parseFloat(vmGetEl("longAudioStartSec")?.value) || 0.0,
        audio_volume: state.longClip.audio_volume ?? 1.0,
        turbo: turbo,
        turbo_mode: getTurboMode(),
        refpacks: Array.isArray(state.longClip.refpacks) ? state.longClip.refpacks : [],
        ...getH3MemPatchFlags(),
      })
    });
    const data = await res.json();
    clearInterval(pollInterval);

    if (data.ok && data.video_url) {
      state.longClip.video_url = data.video_url;
      btnProg.setDone();
      if (btnAddLongSb) btnAddLongSb.style.display = "inline-flex";
      const durationFormatted = data.duration_formatted || `${data.elapsed_sec}s`;
      const soundInfo = data.sound_track ? ` • 🎵 ${data.sound_track}` : "";

      if (pDoneBadge) {
        pDoneBadge.style.display = "block";
        pDoneBadge.textContent = (currentLang === "de"
          ? `✅ Fertiggestellt in ${durationFormatted}`
          : `✅ Completed in ${durationFormatted}`) + soundInfo;
      }
      const successToast = (currentLang === "de"
        ? `Long Clip fertig in ${durationFormatted}!`
        : `Long Clip rendered in ${durationFormatted}!`) + soundInfo;
      showToast(successToast, "success", 8000);

      setTimeout(() => {
        btnProg.stop();
        playClip(data.video_url, false);
      }, 1200);
    } else {
      showToast(t("longRenderFailed") + (data.error || ""), "error");
      btnProg.stop();
    }
  } catch (err) {
    clearInterval(pollInterval);
    showToast(t("longRenderError") + err, "error");
    btnProg.stop();
  }
}

function updateQuickAudioVolumeDisplay(val) {
  const volText = vmGetEl("quickAudioVolumeText");
  if (volText) {
    const pattern = t("quickAudioVolumePrefix") || (currentLang === "de" ? "🔊 Lautstärke: {vol}%" : "🔊 Volume: {vol}%");
    volText.textContent = pattern.replace("{vol}", val);
  }
}

// --- Lipsync & Avatar Studio Logic ---
async function uploadAudioFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = async () => {
      try {
        const res = await fetch("/api/video/upload_audio", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            filename: file.name,
            audio_base64: reader.result,
          })
        });
        const data = await res.json();
        if (data.ok) resolve(data);
        else reject(data.error);
      } catch (err) {
        reject(err);
      }
    };
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

function attachAudioDropHandler(element, onFileDropped) {
  if (!element) return;
  element.addEventListener("dragover", (e) => {
    e.preventDefault();
    e.stopPropagation();
    element.classList.add("dragover");
  });
  element.addEventListener("dragleave", (e) => {
    e.preventDefault();
    e.stopPropagation();
    element.classList.remove("dragover");
  });
  element.addEventListener("drop", async (e) => {
    e.preventDefault();
    e.stopPropagation();
    element.classList.remove("dragover");
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      const f = files[0];
      if (f.type.startsWith("audio/") || /\.(mp3|wav|flac|ogg|m4a)$/i.test(f.name)) {
        await onFileDropped(f);
      } else {
        showToast(t("invalidAudioDrop"), "warn");
      }
    }
  });
}

function resetLipsyncFrame(type) {
  if (type === "portrait") {
    state.lipsync.portrait_image = null;
    const drop = vmGetEl("lipsyncPortraitDrop");
    if (drop) {
      drop.classList.remove("has-image");
      drop.innerHTML = `<span style="font-size:11px; color:var(--mute);">${t("dropImagePrompt")}</span>`;
    }
  } else {
    state.lipsync.second_image = null;
    const drop = vmGetEl("lipsyncSecondDrop");
    if (drop) {
      drop.classList.remove("has-image");
      drop.innerHTML = `<span style="font-size:11px; color:var(--mute);">${t("dropImagePrompt")}</span>`;
    }
  }
  updateLipsyncSegmentBadge();
  saveUiState();
}

async function transcribeLipsyncAudio() {
  if (!state.lipsync.audio_file) {
    showToast(
      currentLang === "de"
        ? "Bitte zuerst eine Audiodatei (.mp3, .wav, .flac) hochladen."
        : "Please upload an audio file first.",
      "warn"
    );
    return;
  }
  const btn = vmGetEl("btnTranscribeAudio");
  const origText = btn ? btn.textContent : "";
  if (btn) {
    btn.disabled = true;
    btn.textContent = t("transcribingAudio");
  }
  const startSec = parseFloat(vmGetEl("lipsyncStartSec")?.value) || 0.0;
  const durSec = parseFloat(vmGetEl("lipsyncDurationSec")?.value) || 15.0;
  const langVal = vmGetEl("selLipsyncDialogueLang")?.value || "German";

  try {
    const res = await fetch("/api/video/transcribe_audio", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        audio_file: state.lipsync.audio_file,
        start_time: startSec,
        duration: durSec,
        language: langVal,
      }),
    });
    const data = await res.json();
    if (data.ok && data.text) {
      const dlgEl = vmGetEl("lipsyncDialogueInput");
      if (dlgEl) dlgEl.value = data.text;
      const capEl = vmGetEl("lipsyncCaptionsText");
      if (capEl && !capEl.value.trim()) capEl.value = data.text;
      saveUiState();
      showToast(
        currentLang === "de"
          ? "Sprache erfolgreich erkannt und als <d>...</d> Dialog übernommen!"
          : "Speech recognized and inserted into <d>...</d> dialogue!",
        "success"
      );
    } else {
      showToast(data.error || t("transcriptionFailed"), "warn", 6000);
    }
  } catch (err) {
    showToast(t("transcriptionError") + err, "error");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = origText || t("btnTranscribeAudio");
    }
  }
}

function resetLipsyncAudio() {
  state.lipsync.audio_file = null;
  state.lipsync.audio_filename = "";
  const drop = vmGetEl("lipsyncAudioDrop");
  const badge = vmGetEl("lipsyncAudioNameBadge");
  const player = vmGetEl("lipsyncAudioPreview");
  if (drop) {
    drop.classList.remove("has-audio");
    drop.innerHTML = `<span id="lipsyncAudioDropText" style="font-size:12px; color:var(--mute);">${t("dropAudioPrompt")}</span>`;
  }
  if (badge) badge.textContent = "";
  if (player) {
    player.pause();
    player.removeAttribute("src");
    player.style.display = "none";
  }
  saveUiState();
}

async function handleLipsyncAudioSelected(file) {
  try {
    const data = await uploadAudioFile(file);
    state.lipsync.audio_file = data.url;
    state.lipsync.audio_filename = data.filename || file.name;

    const drop = vmGetEl("lipsyncAudioDrop");
    const badge = vmGetEl("lipsyncAudioNameBadge");
    const player = vmGetEl("lipsyncAudioPreview");
    if (drop) {
      drop.classList.add("has-audio");
      drop.innerHTML = `
        <span style="font-size:12px; color:var(--accent2); font-weight:600;">🎵 ${state.lipsync.audio_filename}</span>
        <button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncAudio()">×</button>
      `;
    }
    if (badge) badge.textContent = "";
    if (player) {
      player.src = data.url;
      player.style.display = "block";
      player.onloadedmetadata = () => {
        if (player.duration && isFinite(player.duration)) {
          const durInput = vmGetEl("lipsyncDurationSec");
          if (durInput) {
            const suggested = Math.min(20, Math.max(2, Math.round(player.duration * 2) / 2));
            durInput.value = suggested;
            saveUiState();
          }
        }
      };
    }
    saveUiState();
  } catch (err) {
    showToast(t("audioUploadFailed") + err, "error");
  }
}

async function handleLipsyncBgmSelected(file) {
  try {
    const data = await uploadAudioFile(file);
    state.lipsync.bgm_file = data.url;
    state.lipsync.bgm_filename = data.filename || file.name;

    const badge = vmGetEl("lipsyncBgmBadge");
    const clearBtn = vmGetEl("btnClearLipsyncBgm");
    const controls = vmGetEl("lipsyncBgmControls");
    const player = vmGetEl("lipsyncBgmPreview");
    const volInput = vmGetEl("lipsyncBgmVolume");

    if (badge) {
      badge.textContent = `🎵 ${state.lipsync.bgm_filename}`;
      badge.style.display = "inline-block";
    }
    if (clearBtn) clearBtn.style.display = "inline-block";
    if (controls) controls.style.display = "flex";
    if (player) {
      player.src = data.url;
      player.volume = (state.lipsync.bgm_volume ?? 0.25);
    }
    if (volInput) {
      volInput.value = Math.round((state.lipsync.bgm_volume ?? 0.25) * 100);
      updateBgmVolumeDisplay(volInput.value);
    }
    saveUiState();
  } catch (err) {
    showToast(t("bgmUploadFailed") + err, "error");
  }
}

function resetLipsyncBgm() {
  state.lipsync.bgm_file = null;
  state.lipsync.bgm_filename = "";
  const badge = vmGetEl("lipsyncBgmBadge");
  const clearBtn = vmGetEl("btnClearLipsyncBgm");
  const controls = vmGetEl("lipsyncBgmControls");
  const player = vmGetEl("lipsyncBgmPreview");
  const fileInput = vmGetEl("lipsyncBgmFileInput");
  if (badge) badge.style.display = "none";
  if (clearBtn) clearBtn.style.display = "none";
  if (controls) controls.style.display = "none";
  if (player) {
    player.pause();
    player.src = "";
  }
  if (fileInput) fileInput.value = "";
  saveUiState();
}

function updateBgmVolumeDisplay(val) {
  const volText = vmGetEl("lipsyncBgmVolumeText");
  if (volText) {
    const pattern = t("bgmVolumePrefix") || (currentLang === "de" ? "🔊 Musik-Lautstärke: {vol}%" : "🔊 Music Volume: {vol}%");
    volText.textContent = pattern.replace("{vol}", val);
  }
}

async function renderLipsyncVideo(engine = "comfyui") {
  if (!state.lipsync.portrait_image) {
    showToast(
      currentLang === "de"
        ? "Bitte zuerst ein Porträtbild (Referenzbild) hochladen."
        : "Please upload a portrait / character image first.",
      "warn"
    );
    return;
  }
  if (!state.lipsync.audio_file) {
    showToast(
      currentLang === "de"
        ? "Bitte zuerst eine Audiodatei (.mp3, .wav, .flac) hochladen."
        : "Please upload an audio file (.mp3, .wav, .flac) first.",
      "warn"
    );
    return;
  }

  if (engine === "comfyui" && !state.comfyConnected) {
    showToast(
      currentLang === "de"
        ? "ComfyUI ist nicht verbunden. Bitte ComfyUI starten oder 'Schnelle Audio-Vorschau (FFmpeg)' wählen."
        : "ComfyUI is offline. Please start ComfyUI or choose 'Fast Audio Preview (FFmpeg)'.",
      "warn",
      6000
    );
    return;
  }

  const btnPrev = vmGetEl("btnRenderLipsyncPreview");
  const btnAddSb = vmGetEl("btnAddLipsyncToStoryboard");
  const pDone = vmGetEl("lipsyncDoneBadge");

  if (btnPrev) btnPrev.disabled = true;
  if (btnAddSb) btnAddSb.style.display = "none";
  resetCancelButtons();
  if (pDone) pDone.style.display = "none";

  const btnProg = beginVmButtonProgress({
    btnId: "btnRenderLipsyncAi",
    fillId: "btnRenderLipsyncAiFill",
    textId: "btnRenderLipsyncAiText",
    cancelId: "btnCancelLipsync",
    labelKey: "btnRenderLipsyncAi",
    initialStage: engine === "comfyui" ? "MiniMax H3 Lipsync (ComfyUI)..." : "FFmpeg Audio-Preview...",
  });

  const titleVal = (vmGetEl("lipsyncTitleInput")?.value || "").trim();
  const subjectVal = (vmGetEl("lipsyncSubjectInput")?.value || "").trim();
  const dialogueLangVal = vmGetEl("selLipsyncDialogueLang")?.value || "German";
  const dialogueTextVal = (vmGetEl("lipsyncDialogueInput")?.value || "").trim();
  const promptVal = (vmGetEl("lipsyncPrompt")?.value || "").trim();
  const camPresetVal = vmGetEl("selLipsyncCameraPreset")?.value || "steady_closeup";
  const cutVal = (vmGetEl("lipsyncCutInput")?.value || "").trim();
  const musicStyleVal = (vmGetEl("lipsyncMusicStyle")?.value || "").trim();
  const startSec = parseFloat(vmGetEl("lipsyncStartSec")?.value) || 0.0;
  const durSec = parseFloat(vmGetEl("lipsyncDurationSec")?.value) || 10.0;
  const strengthVal = parseFloat(vmGetEl("lipsyncStrength")?.value) || 0.99;
  const alignPauses = vmGetEl("chkLipsyncAlignPauses") ? !!vmGetEl("chkLipsyncAlignPauses").checked : true;
  const useDemucs = !!vmGetEl("chkLipsyncDemucs")?.checked;
  const useCaptions = !!vmGetEl("chkLipsyncCaptions")?.checked;
  const captionsText = (vmGetEl("lipsyncCaptionsText")?.value || "").trim();
  const lipsyncBackend = "native";

  const resVal = vmGetEl("selResolution").value;
  const fpsVal = parseInt(vmGetEl("selFps").value) || 24;
  const seedVal = getEffectiveVideoSeed();

  try {
    const res = await fetch("/api/video/render_lipsync", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        portrait_image: state.lipsync.portrait_image,
        second_image: state.lipsync.second_image,
        audio_file: state.lipsync.audio_file,
        title: titleVal,
        subject_name: subjectVal,
        dialogue_lang: dialogueLangVal,
        dialogue_text: dialogueTextVal,
        prompt: promptVal,
        camera_preset: camPresetVal,
        cut_instruction: cutVal,
        music_style: musicStyleVal,
        start_time: startSec,
        duration: durSec,
        resolution: resVal,
        fps: fpsVal,
        seed: seedVal,
        visual_strength: strengthVal,
        align_to_activity_gap: alignPauses,
        use_demucs: useDemucs,
        use_captions: useCaptions,
        captions_text: captionsText,
        bgm_file: state.lipsync.bgm_file,
        bgm_volume: state.lipsync.bgm_volume ?? 0.25,
        turbo: isTurboMode(),
        engine: engine,
        lipsync_backend: lipsyncBackend,
        plato_key: getH3PlatoKey(),
      })
    });
    const data = await res.json();
    if (!data.ok) {
      btnProg.stop();
      showToast(data.error || t("lipsyncStartFailed"), "error", 6000);
      if (btnPrev) btnPrev.disabled = false;
      return;
    }

    let pollDone = false;
    const pollTimer = setInterval(async () => {
      if (pollDone) return;
      try {
        const jobRes = await fetch("/api/video/jobs/active");
        if (!jobRes.ok || pollDone) return;
        const job = await jobRes.json();
        if (pollDone) return;

        btnProg.update(job.progress_pct || 0, job.stage);

        if (job.stage === "done" && job.output_file) {
          pollDone = true;
          clearInterval(pollTimer);
          btnProg.setDone();
          state.lipsync.video_url = job.output_file;

          const durationFormatted = job.duration_formatted || formatDurationReadable(btnProg.getElapsed());
          if (pDone) {
            pDone.style.display = "block";
            pDone.textContent = currentLang === "de"
              ? `✅ Lipsync-Video fertiggestellt in ${durationFormatted}!`
              : `✅ Lipsync video completed in ${durationFormatted}!`;
          }
          if (btnAddSb) btnAddSb.style.display = "inline-flex";

          showToast(
            currentLang === "de"
              ? `Lipsync-Video fertig in ${durationFormatted}!`
              : `Lipsync video finished in ${durationFormatted}!`,
            "success",
            8000
          );

          setTimeout(() => {
            btnProg.stop();
            if (btnPrev) btnPrev.disabled = false;
            playClip(job.output_file, false);
          }, 1200);
        } else if (job.stage === "cancelled" || job.cancel_requested) {
          pollDone = true;
          clearInterval(pollTimer);
          btnProg.stop();
          if (btnPrev) btnPrev.disabled = false;
          showToast(t("cancelledToast") || (currentLang === "de" ? "Lipsync-Generierung wurde abgebrochen." : "Lipsync generation cancelled."), "info", 5000);
          return;
        } else if (job.stage === "error") {
          pollDone = true;
          clearInterval(pollTimer);
          btnProg.stop();
          if (btnPrev) btnPrev.disabled = false;
          showToast(t("lipsyncError") + (job.error || ""), "error", 8000);
        }
      } catch (e) {
        console.warn("Polling lipsync job error:", e);
      }
    }, 1000);
  } catch (err) {
    btnProg.stop();
    showToast(t("lipsyncRequestError") + err, "error");
    if (btnPrev) btnPrev.disabled = false;
  }
}

function addClipToStoryboard({ videoUrl, duration, prompt, titleLabel, firstFrame = null, lastFrame = null, deLabel = "Clip", enLabel = "Clip" }) {
  if (!videoUrl) return;
  const newIdx = state.scenes.length + 1;
  state.scenes.push({
    id: newIdx,
    title: `Scene ${newIdx}: ${titleLabel}`,
    prompt,
    duration,
    from_prev: false,
    first_frame: firstFrame,
    last_frame: lastFrame,
    status: "done",
    video_url: videoUrl,
  });
  renderScenes();
  showToast(
    currentLang === "de"
      ? `${deLabel} als Szene #${newIdx} zum Storyboard hinzugefügt!`
      : `${enLabel} added to Storyboard as Scene #${newIdx}!`,
    "success"
  );
  document.querySelector('.tabs button[data-tab="storyboard"]')?.click();
}

function addQuickClipToStoryboard() {
  const clipTitle = (vmGetEl("quickTitleInput")?.value || "").trim();
  const promptVal = (vmGetEl("quickPrompt")?.value || "").trim() || "Quick Clip Shot";
  const durSec = parseFloat(vmGetEl("quickDuration")?.value) || 5.0;
  addClipToStoryboard({
    videoUrl: state.quickClip.video_url,
    duration: durSec,
    prompt: promptVal,
    titleLabel: clipTitle || "Quick Clip",
    firstFrame: state.quickClip.first_frame,
    lastFrame: state.quickClip.last_frame,
    deLabel: "Quick Clip",
    enLabel: "Quick Clip",
  });
}

function addLongClipToStoryboard() {
  const clipTitle = (vmGetEl("longTitleInput")?.value || "").trim();
  const promptVal = (vmGetEl("longPrompt")?.value || "").trim() || "Long Clip Shot";
  const durSec = parseFloat(vmGetEl("longDuration")?.value) || 30.0;
  addClipToStoryboard({
    videoUrl: state.longClip.video_url,
    duration: durSec,
    prompt: promptVal,
    titleLabel: clipTitle || "Long Clip",
    firstFrame: state.longClip.first_frame,
    lastFrame: state.longClip.last_frame,
    deLabel: "Long Clip",
    enLabel: "Long Clip",
  });
}

function addLipsyncClipToStoryboard() {
  const durSec = parseFloat(vmGetEl("lipsyncDurationSec")?.value) || 10.0;
  const promptVal = (vmGetEl("lipsyncPrompt")?.value || "").trim() || "Lipsync Avatar Shot";
  addClipToStoryboard({
    videoUrl: state.lipsync.video_url,
    duration: durSec,
    prompt: promptVal,
    titleLabel: "Lipsync Shot",
    firstFrame: state.lipsync.portrait_image,
    lastFrame: state.lipsync.second_image,
    deLabel: "Lipsync-Clip",
    enLabel: "Lipsync clip",
  });
}

function initEventListeners() {
  vmGetEl("btnAddScene").addEventListener("click", () => {
    state.scenes.push({
      id: state.scenes.length + 1,
      title: `Scene ${state.scenes.length + 1}: Connecting Shot`,
      prompt: "The action intensifies, subtle cinematic lighting with deep depth of field.",
      duration: 4.0,
      from_prev: true,
      first_frame: null,
      last_frame: null,
      status: "ready",
      video_url: null,
    });
    renderScenes();
  });

  const btnReset = vmGetEl("btnResetScenes");
  if (btnReset) btnReset.addEventListener("click", resetDefaultScenes);

  const btnClear = vmGetEl("btnClearScenes");
  if (btnClear) btnClear.addEventListener("click", clearAllScenes);

  const sbAudioModeSel = vmGetEl("storyboardAudioMode");
  if (sbAudioModeSel) {
    sbAudioModeSel.addEventListener("change", () => {
      syncStoryboardAudioModeUI();
      saveUiState();
    });
  }
  syncStoryboardAudioModeUI();

  const btnSaveProj = vmGetEl("btnSaveProject");
  if (btnSaveProj) btnSaveProj.addEventListener("click", saveProjectFile);

  const btnLoadProj = vmGetEl("btnLoadProject");
  const projectFileInput = vmGetEl("projectFileInput");
  if (btnLoadProj && projectFileInput) {
    btnLoadProj.addEventListener("click", () => projectFileInput.click());
    projectFileInput.addEventListener("change", (e) => {
      const file = e.target.files && e.target.files[0];
      if (file) {
        loadProjectFile(file);
        projectFileInput.value = "";
      }
    });
  }

  vmGetEl("btnRenderAll").addEventListener("click", () => renderAllScenes("comfyui"));
  const btnAnimatic = vmGetEl("btnAnimatic");
  if (btnAnimatic) {
    btnAnimatic.addEventListener("click", () => renderAllScenes("animatic"));
  }
  vmGetEl("btnStitch").addEventListener("click", stitchAllScenes);
  vmGetEl("btnReStitch").addEventListener("click", stitchAllScenes);
  const selPostUpscaleEngine = vmGetEl("selPostUpscaleEngine");
  const postSeedVR2Options = vmGetEl("postSeedVR2Options");
  const chkPostSeedVR2Cache = vmGetEl("chkPostSeedVR2Cache");
  const chkPostSeedVR2Compile = vmGetEl("chkPostSeedVR2Compile");
  const selPostSeedVR2CompileMode = vmGetEl("selPostSeedVR2CompileMode");
  const inpPostSeedVR2BatchSize = vmGetEl("inpPostSeedVR2BatchSize");
  const inpPostSeedVR2Blocks = vmGetEl("inpPostSeedVR2Blocks");
  function syncPostSeedVR2OptionsUI() {
    const isSeedVR2 = (selPostUpscaleEngine?.value || "seedvr2") === "seedvr2";
    if (postSeedVR2Options) postSeedVR2Options.style.display = isSeedVR2 ? "flex" : "none";
    if (selPostSeedVR2CompileMode) {
      selPostSeedVR2CompileMode.style.display = (isSeedVR2 && chkPostSeedVR2Compile?.checked) ? "inline-block" : "none";
    }
  }
  if (selPostUpscaleEngine) selPostUpscaleEngine.addEventListener("change", syncPostSeedVR2OptionsUI);
  if (chkPostSeedVR2Compile) chkPostSeedVR2Compile.addEventListener("change", syncPostSeedVR2OptionsUI);
  syncPostSeedVR2OptionsUI();

  const postUpscaleSourceInfo = vmGetEl("postUpscaleSourceInfo");
  const postUpscaleSourceLabel = vmGetEl("postUpscaleSourceLabel");
  const postUpscaleSourceWarn = vmGetEl("postUpscaleSourceWarn");
  const selPostUpscaleTarget = vmGetEl("selPostUpscaleTarget");
  function _extractPlayerFileName(src) {
    if (!src) return "";
    try {
      const u = new URL(src, window.location.origin);
      if (u.pathname === "/api/video/h3_scenes/file") {
        const n = u.searchParams.get("name") || "";
        return decodeURIComponent(n);
      }
      const parts = u.pathname.split("/").filter(Boolean);
      return parts.length ? decodeURIComponent(parts[parts.length - 1]) : "";
    } catch (_) {
      const clean = String(src).split("?")[0];
      const parts = clean.split("/").filter(Boolean);
      return parts.length ? parts[parts.length - 1] : clean;
    }
  }
  function syncPostUpscaleSourceUI() {
    if (!postUpscaleSourceLabel) return;
    const player = vmGetEl("studioVideoPlayer");
    const src = player?.getAttribute("src") || player?.currentSrc || "";
    if (!src) {
      postUpscaleSourceLabel.textContent = currentLang === "de"
        ? "Quelle: kein Video im Player geladen"
        : "Source: no video loaded in player";
      if (postUpscaleSourceWarn) {
        postUpscaleSourceWarn.style.display = "none";
        postUpscaleSourceWarn.textContent = "";
      }
      if (postUpscaleSourceInfo) postUpscaleSourceInfo.style.borderColor = "var(--line)";
      return;
    }
    const fname = _extractPlayerFileName(src) || src;
    const vw = player?.videoWidth || 0;
    const vh = player?.videoHeight || 0;
    const resTxt = (vw > 0 && vh > 0) ? ` (${vw}×${vh})` : "";
    postUpscaleSourceLabel.textContent = (currentLang === "de" ? "Quelle: " : "Source: ") + fname + resTxt;

    const targetVal = selPostUpscaleTarget?.value || "2k";
    const targetShort = targetVal === "4k" ? 2160 : (targetVal === "2k" ? 1440 : 1080);
    const shortEdge = (vw > 0 && vh > 0) ? Math.min(vw, vh) : 0;
    const hasUpscaleTag = /_(1080P|2K|4K)(?:_\d+)?\./i.test(fname);
    const alreadyTargetOrHigher = shortEdge > 0 && shortEdge >= (targetShort - 16);

    if (postUpscaleSourceWarn) {
      if (hasUpscaleTag || alreadyTargetOrHigher) {
        const msg = alreadyTargetOrHigher
          ? (currentLang === "de"
            ? `⚠ Bereits ${shortEdge}p — Doppel-Upscale vermeiden!`
            : `⚠ Already ${shortEdge}p — avoid double upscale!`)
          : (currentLang === "de"
            ? "⚠ Datei wirkt bereits hochskaliert (Doppel-Upscale?)"
            : "⚠ File looks already upscaled (double upscale?)");
        postUpscaleSourceWarn.textContent = msg;
        postUpscaleSourceWarn.style.display = "inline";
        if (postUpscaleSourceInfo) postUpscaleSourceInfo.style.borderColor = "rgba(245, 158, 11, 0.55)";
      } else {
        postUpscaleSourceWarn.style.display = "none";
        postUpscaleSourceWarn.textContent = "";
        if (postUpscaleSourceInfo) postUpscaleSourceInfo.style.borderColor = "var(--line)";
      }
    }
  }
  const _postUpscalePlayer = vmGetEl("studioVideoPlayer");
  if (_postUpscalePlayer) {
    _postUpscalePlayer.addEventListener("loadedmetadata", syncPostUpscaleSourceUI);
    _postUpscalePlayer.addEventListener("loadstart", syncPostUpscaleSourceUI);
    _postUpscalePlayer.addEventListener("emptied", syncPostUpscaleSourceUI);
  }
  if (selPostUpscaleTarget) selPostUpscaleTarget.addEventListener("change", syncPostUpscaleSourceUI);
  syncPostUpscaleSourceUI();

  const btnRunPostUpscale = vmGetEl("btnRunPostUpscale");
  if (btnRunPostUpscale) {
    btnRunPostUpscale.addEventListener("click", async () => {
      const player = vmGetEl("studioVideoPlayer");
      const src = player?.getAttribute("src") || player?.currentSrc || "";
      if (!src) {
        showToast(currentLang === "de" ? "Bitte zuerst ein Video im Player laden." : "Please load a video in the player first.", "warning");
        return;
      }
      const upscaleTarget = vmGetEl("selPostUpscaleTarget")?.value || "2k";
      const upscaleEngine = selPostUpscaleEngine?.value || "seedvr2";
      const rawBatchSize = inpPostSeedVR2BatchSize ? String(inpPostSeedVR2BatchSize.value || "").trim() : "";
      const rawBlocks = inpPostSeedVR2Blocks ? String(inpPostSeedVR2Blocks.value || "").trim() : "";
      const payload = {
        video_url: "",
        upscale_engine: upscaleEngine,
        upscale_target: upscaleTarget,
      };
      if (upscaleEngine === "seedvr2") {
        payload.cache_model = Boolean(chkPostSeedVR2Cache?.checked);
        payload.torch_compile = Boolean(chkPostSeedVR2Compile?.checked);
        payload.torch_compile_mode = selPostSeedVR2CompileMode?.value || "default";
        if (rawBatchSize !== "") {
          const parsedBatch = parseInt(rawBatchSize, 10);
          if (!Number.isNaN(parsedBatch)) payload.batch_size = Math.max(1, Math.min(65, parsedBatch));
        }
        if (rawBlocks !== "") {
          const parsedBlocks = parseInt(rawBlocks, 10);
          if (!Number.isNaN(parsedBlocks)) payload.blocks_to_swap = Math.max(0, Math.min(36, parsedBlocks));
        }
      }
      const pBox = vmGetEl("postUpscaleProgressBox");
      const pBar = vmGetEl("postUpscaleProgressBar");
      const pStage = vmGetEl("postUpscaleStage");
      const pStats = vmGetEl("postUpscaleStats");
      const pTimer = vmGetEl("postUpscaleTimer");

      btnRunPostUpscale.disabled = true;
      resetCancelButtons();
      if (pBox) pBox.style.display = "block";
      if (pBar) pBar.style.width = "2%";
      if (pStats) pStats.textContent = "2%";
      if (pStage) pStage.textContent = currentLang === "de" ? `Starte ${upscaleEngine.toUpperCase()} (${upscaleTarget.toUpperCase()})...` : `Starting ${upscaleEngine.toUpperCase()} (${upscaleTarget.toUpperCase()})...`;

      let elapsedSec = 0;
      if (pTimer) pTimer.textContent = "⏱️ 00:00";
      const timerInterval = setInterval(() => {
        elapsedSec++;
        const m = String(Math.floor(elapsedSec / 60)).padStart(2, "0");
        const s = String(elapsedSec % 60).padStart(2, "0");
        if (pTimer) pTimer.textContent = `⏱️ ${m}:${s}`;
      }, 1000);

      try {
        const rawVideoUrl = src.replace(window.location.origin, "");
        payload.video_url = rawVideoUrl.includes("/api/video/h3_scenes/file?")
          ? rawVideoUrl
          : rawVideoUrl.split("?")[0];
        const res = await fetch("/api/video/upscale", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!data.ok) {
          clearInterval(timerInterval);
          if (pBox) pBox.style.display = "none";
          btnRunPostUpscale.disabled = false;
          showToast(data.error || "Upscale failed", "error", 6000);
          return;
        }

        const pollInterval = setInterval(async () => {
          try {
            const stRes = await fetch("/api/video/jobs/active");
            const st = await stRes.json();
            const pct = Math.max(2, Math.min(100, parseInt(st.progress_pct || 0, 10)));
            if (pBar) pBar.style.width = `${pct}%`;
            if (pStats) pStats.textContent = `${pct}%`;
            if (pStage && st.stage) pStage.textContent = st.stage;

            if (!st.is_running) {
              clearInterval(pollInterval);
              clearInterval(timerInterval);
              btnRunPostUpscale.disabled = false;
              resetCancelButtons();
              if (st.stage === "done" && st.output_file) {
                if (pBar) pBar.style.width = "100%";
                if (pStats) pStats.textContent = "100%";
                playClip(`${st.output_file}?t=${Date.now()}`, false);
                showToast(
                  currentLang === "de"
                    ? `Video erfolgreich auf ${upscaleTarget.toUpperCase()} upscaled!`
                    : `Video upscaled to ${upscaleTarget.toUpperCase()}!`,
                  "success",
                  7000
                );
                setTimeout(() => {
                  if (pBox) pBox.style.display = "none";
                }, 2000);
              } else if (st.stage === "cancelled") {
                if (pBox) pBox.style.display = "none";
                showToast(currentLang === "de" ? "Upscaling abgebrochen." : "Upscaling cancelled.", "warning");
              } else {
                if (pBox) pBox.style.display = "none";
                showToast(st.error || "Upscaling failed", "error", 7000);
              }
            }
          } catch (_) {}
        }, 1000);
      } catch (err) {
        clearInterval(timerInterval);
        if (pBox) pBox.style.display = "none";
        btnRunPostUpscale.disabled = false;
        showToast(String(err), "error");
      }
    });
  }
  const btnRunRetakeStitch = vmGetEl("btnRunRetakeStitch");
  if (btnRunRetakeStitch) {
    btnRunRetakeStitch.addEventListener("click", async () => {
      const player = vmGetEl("studioVideoPlayer");
      const src = player?.getAttribute("src") || player?.currentSrc || "";
      if (!src) {
        showToast(currentLang === "de" ? "Bitte zuerst ein Video im Player laden." : "Please load a video in the player first.", "warning");
        return;
      }
      const startSec = parseFloat(vmGetEl("retakeStartSec")?.value) || 0;
      const endSec = parseFloat(vmGetEl("retakeEndSec")?.value) || 3;
      const prompt = (vmGetEl("retakePrompt")?.value || "").trim();
      const keepAudio = !!vmGetEl("chkRetakeKeepAudio")?.checked;
      const statusEl = vmGetEl("retakeStatus");
      if (endSec <= startSec + 0.5) {
        showToast(currentLang === "de" ? "Ende muss mindestens 0.5s nach Start liegen." : "End must be at least 0.5s after Start.", "warning");
        return;
      }
      btnRunRetakeStitch.disabled = true;
      if (statusEl) {
        statusEl.style.display = "block";
        statusEl.textContent = currentLang === "de" ? "⏳ Retake Stitch läuft..." : "⏳ Running Retake Stitch...";
      }
      try {
        const rawVideoUrl = src.replace(window.location.origin, "");
        const videoUrlForApi = rawVideoUrl.includes("/api/video/h3_scenes/file?")
          ? rawVideoUrl
          : rawVideoUrl.split("?")[0];
        const res = await fetch("/api/video/retake", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            video_url: videoUrlForApi,
            start_sec: startSec,
            end_sec: endSec,
            prompt,
            resolution: vmGetEl("selResolution")?.value || "720p",
            fps: parseInt(vmGetEl("selFps")?.value || "24", 10),
            seed: getEffectiveVideoSeed(),
            turbo: isTurboMode(),
            turbo_mode: getTurboMode(),
            keep_base_audio: keepAudio,
            ...getH3MemPatchFlags(),
          }),
        });
        const data = await res.json();
        if (data.ok && data.video_url) {
          if (player) {
            player.src = `${data.video_url}?t=${Date.now()}`;
            player.load();
          }
          if (statusEl) {
            statusEl.textContent = currentLang === "de" ? "✅ Retake Stitch abgeschlossen!" : "✅ Retake Stitch completed!";
          }
          showToast(currentLang === "de" ? "Retake Stitch abgeschlossen!" : "Retake Stitch completed!", "success");
        } else {
          if (statusEl) statusEl.textContent = `❌ ${data.error || "Retake failed"}`;
          showToast(data.error || "Retake failed", "error");
        }
      } catch (err) {
        if (statusEl) statusEl.textContent = `❌ ${err}`;
        showToast(String(err), "error");
      } finally {
        btnRunRetakeStitch.disabled = false;
      }
    });
  }
  const btnOpenOutputFolderPlayer = vmGetEl("btnOpenOutputFolderPlayer");
  if (btnOpenOutputFolderPlayer) {
    btnOpenOutputFolderPlayer.addEventListener("click", async () => {
      try {
        const res = await fetch("/api/video/open_output_folder", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
        });
        const data = await res.json();
        if (!res.ok || !data.ok) {
          showToast(`${t("errorOpeningFolder")} ${data.error || res.statusText}`, "error");
        }
      } catch (err) {
        showToast(`${t("errorOpeningFolder")} ${err.message || err}`, "error");
      }
    });
  }
  vmGetEl("btnRenderQuick").addEventListener("click", renderQuickClip);
  vmGetEl("btnAiDraft").addEventListener("click", generateAiStoryboard);
  vmGetEl("btnCancelModal").addEventListener("click", async () => {
    try {
      await fetch("/api/video/models/download_cancel", { method: "POST" });
    } catch (e) {}
    vmGetEl("modelModal").classList.remove("show");
    vmGetEl("btnConfirmDownload").disabled = false;
  });

  // Quick clip first frame upload & drop
  const qFirstDrop = vmGetEl("quickFirstFrameDrop");
  const qFirstInput = vmGetEl("quickFirstFileInput");
  if (qFirstDrop && qFirstInput) {
    qFirstDrop.addEventListener("click", () => qFirstInput.click());
    qFirstInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const url = await uploadImageFile(file);
        state.quickClip.first_frame = url;
        qFirstDrop.classList.add("has-image");
        qFirstDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetQuickFrame('first')">×</button>`;
        autoMatchResolutionAspect(url);
        saveUiState();
      } catch (err) {
        showToast(t("imageUploadFailed") + err, "error");
      }
    });
    attachDropHandler(qFirstDrop, async (file) => {
      try {
        const url = await uploadImageFile(file);
        state.quickClip.first_frame = url;
        qFirstDrop.classList.add("has-image");
        qFirstDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetQuickFrame('first')">×</button>`;
        autoMatchResolutionAspect(url);
        saveUiState();
      } catch (err) {
        showToast(t("dropUploadFailed") + err, "error");
      }
    });
  }

  // Quick clip last frame upload & drop
  const qLastDrop = vmGetEl("quickLastFrameDrop");
  const qLastInput = vmGetEl("quickLastFileInput");
  if (qLastDrop && qLastInput) {
    qLastDrop.addEventListener("click", () => qLastInput.click());
    qLastInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const url = await uploadImageFile(file);
        state.quickClip.last_frame = url;
        qLastDrop.classList.add("has-image");
        qLastDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetQuickFrame('last')">×</button>`;
        saveUiState();
      } catch (err) {
        showToast(t("imageUploadFailed") + err, "error");
      }
    });
    attachDropHandler(qLastDrop, async (file) => {
      try {
        const url = await uploadImageFile(file);
        state.quickClip.last_frame = url;
        qLastDrop.classList.add("has-image");
        qLastDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetQuickFrame('last')">×</button>`;
        saveUiState();
      } catch (err) {
        showToast(t("dropUploadFailed") + err, "error");
      }
    });
  }

  // Quick clip audio upload, clear, sync & volume
  const btnSelQuickAudio = vmGetEl("btnSelectQuickAudio");
  const quickAudioInput = vmGetEl("quickAudioFileInput");
  const btnClearQuickAudio = vmGetEl("btnClearQuickAudio");
  const quickAudioVol = vmGetEl("quickAudioVolume");
  const quickAudioPlayer = vmGetEl("quickAudioPreview");
  const chkQuickAudio = vmGetEl("chkQuickAudio");
  const quickAudioModeEl = vmGetEl("quickAudioMode");
  const quickDialogueEl = vmGetEl("quickDialogueInput");
  const quickDialogueLangEl = vmGetEl("selQuickDialogueLang");

  if (quickAudioModeEl) {
    quickAudioModeEl.addEventListener("change", () => {
      syncQuickAudioModeUI();
      saveUiState();
    });
    syncQuickAudioModeUI();
  }
  if (quickDialogueEl) {
    quickDialogueEl.addEventListener("change", () => {
      state.quickClip.dialogue_text = quickDialogueEl.value;
      saveUiState();
    });
  }
  if (quickDialogueLangEl) {
    quickDialogueLangEl.addEventListener("change", () => {
      state.quickClip.dialogue_lang = quickDialogueLangEl.value;
      saveUiState();
    });
  }

  if (btnSelQuickAudio && quickAudioInput) {
    btnSelQuickAudio.addEventListener("click", () => quickAudioInput.click());
    quickAudioInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      await handleQuickAudioSelected(file);
    });
  }

  if (btnClearQuickAudio) {
    btnClearQuickAudio.addEventListener("click", resetQuickAudio);
  }

  if (quickAudioVol) {
    quickAudioVol.addEventListener("input", (e) => {
      const val = parseInt(e.target.value) || 0;
      state.quickClip.audio_volume = val / 100;
      updateQuickAudioVolumeDisplay(val);
      if (quickAudioPreviewEl) quickAudioPreviewEl.volume = state.quickClip.audio_volume;
    });
    quickAudioVol.addEventListener("change", () => saveUiState());
  }

  const btnPreviewQuickRange = vmGetEl("btnPreviewQuickAudioRange");
  if (btnPreviewQuickRange) {
    btnPreviewQuickRange.addEventListener("click", toggleQuickAudioPreview);
  }

  const quickDurInput = vmGetEl("quickDuration");
  if (quickDurInput) {
    quickDurInput.addEventListener("input", () => {
      updateQuickDurationButtons(quickDurInput.value);
      updateQuickWaveformUI();
      renderQuickWaveformCanvas();
    });
    quickDurInput.addEventListener("change", () => {
      updateQuickDurationButtons(quickDurInput.value);
      updateQuickWaveformUI();
      renderQuickWaveformCanvas();
      saveUiState();
    });
  }

  const quickStartInput = vmGetEl("quickAudioStartSec");
  if (quickStartInput) {
    quickStartInput.addEventListener("input", () => {
      setQuickAudioStartSec(parseFloat(quickStartInput.value) || 0);
    });
  }

  if (chkQuickAudio) {
    chkQuickAudio.addEventListener("change", () => saveUiState());
  }

  // Long clip render button
  const btnRenderLong = vmGetEl("btnRenderLong");
  if (btnRenderLong) {
    btnRenderLong.addEventListener("click", renderLongClip);
  }

  // Long clip first frame upload & drop
  const lFirstDrop = vmGetEl("longFirstFrameDrop");
  const lFirstInput = vmGetEl("longFirstFileInput");
  if (lFirstDrop && lFirstInput) {
    lFirstDrop.addEventListener("click", () => lFirstInput.click());
    lFirstInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const url = await uploadImageFile(file);
        state.longClip.first_frame = url;
        lFirstDrop.classList.add("has-image");
        lFirstDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLongFrame('first')">×</button>`;
        saveUiState();
      } catch (err) {
        showToast(t("imageUploadFailed") + err, "error");
      }
    });
    attachDropHandler(lFirstDrop, async (file) => {
      try {
        const url = await uploadImageFile(file);
        state.longClip.first_frame = url;
        lFirstDrop.classList.add("has-image");
        lFirstDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLongFrame('first')">×</button>`;
        saveUiState();
      } catch (err) {
        showToast(t("dropUploadFailed") + err, "error");
      }
    });
  }

  const btnGenLongStart = vmGetEl("btnGenLongStartImage");
  if (btnGenLongStart && lFirstDrop) {
    btnGenLongStart.addEventListener("click", () => {
      const promptEl = vmGetEl("longPrompt");
      generateH3StartImage(promptEl ? promptEl.value : "", btnGenLongStart, (url) => {
        state.longClip.first_frame = url;
        lFirstDrop.classList.add("has-image");
        lFirstDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLongFrame('first')">×</button>`;
      });
    });
  }

  const btnAnalyzeLongStart = vmGetEl("btnAnalyzeLongStartImage");
  if (btnAnalyzeLongStart) {
    btnAnalyzeLongStart.addEventListener("click", () => {
      analyzeStartImageToPrompt(state.longClip.first_frame, btnAnalyzeLongStart, (promptText) => {
        const promptEl = vmGetEl("longPrompt");
        if (promptEl) promptEl.value = promptText;
      });
    });
  }

  // Long clip last frame upload & drop
  const lLastDrop = vmGetEl("longLastFrameDrop");
  const lLastInput = vmGetEl("longLastFileInput");
  if (lLastDrop && lLastInput) {
    lLastDrop.addEventListener("click", () => lLastInput.click());
    lLastInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const url = await uploadImageFile(file);
        state.longClip.last_frame = url;
        lLastDrop.classList.add("has-image");
        lLastDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLongFrame('last')">×</button>`;
        saveUiState();
      } catch (err) {
        showToast(t("imageUploadFailed") + err, "error");
      }
    });
    attachDropHandler(lLastDrop, async (file) => {
      try {
        const url = await uploadImageFile(file);
        state.longClip.last_frame = url;
        lLastDrop.classList.add("has-image");
        lLastDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLongFrame('last')">×</button>`;
        saveUiState();
      } catch (err) {
        showToast(t("dropUploadFailed") + err, "error");
      }
    });
  }

  // Long clip audio upload, clear & volume
  const btnSelLongAudio = vmGetEl("btnSelectLongAudio");
  const longAudioInput = vmGetEl("longAudioFileInput");
  const btnClearLongAudio = vmGetEl("btnClearLongAudio");
  const longAudioVol = vmGetEl("longAudioVolume");
  const longAudioModeEl = vmGetEl("longAudioMode");
  const longDialogueEl = vmGetEl("longDialogueInput");
  const longDialogueLangEl = vmGetEl("selLongDialogueLang");

  if (longAudioModeEl) {
    longAudioModeEl.addEventListener("change", () => {
      syncLongAudioModeUI();
      saveUiState();
    });
    syncLongAudioModeUI();
  }
  if (longDialogueEl) {
    longDialogueEl.addEventListener("change", () => {
      state.longClip.dialogue_text = longDialogueEl.value;
      saveUiState();
    });
  }
  if (longDialogueLangEl) {
    longDialogueLangEl.addEventListener("change", () => {
      state.longClip.dialogue_lang = longDialogueLangEl.value;
      saveUiState();
    });
  }

  if (btnSelLongAudio && longAudioInput) {
    btnSelLongAudio.addEventListener("click", () => longAudioInput.click());
    longAudioInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      await handleLongAudioSelected(file);
    });
  }

  if (btnClearLongAudio) {
    btnClearLongAudio.addEventListener("click", clearLongAudio);
  }

  if (longAudioVol) {
    longAudioVol.addEventListener("input", (e) => {
      const val = parseInt(e.target.value) || 0;
      state.longClip.audio_volume = val / 100;
      updateLongAudioVolumeDisplay(val);
      if (longAudioPreviewEl) longAudioPreviewEl.volume = state.longClip.audio_volume;
    });
    longAudioVol.addEventListener("change", () => saveUiState());
  }

  const btnPreviewLongRange = vmGetEl("btnPreviewLongAudioRange");
  if (btnPreviewLongRange) {
    btnPreviewLongRange.addEventListener("click", togglePreviewLongAudioRange);
  }

  const longDurInput = vmGetEl("longDuration");
  if (longDurInput) {
    longDurInput.addEventListener("input", () => {
      updateLongDurationButtons(longDurInput.value);
      updateLongWaveformUI();
      renderLongWaveformCanvas();
    });
    longDurInput.addEventListener("change", () => {
      updateLongDurationButtons(longDurInput.value);
      updateLongWaveformUI();
      renderLongWaveformCanvas();
      saveUiState();
    });
  }

  const longStartInput = vmGetEl("longAudioStartSec");
  if (longStartInput) {
    longStartInput.addEventListener("input", () => {
      setLongAudioStartSec(parseFloat(longStartInput.value) || 0);
    });
  }

  initQuickWaveformMouseEvents();
  initLongWaveformInteractions();

  // Lipsync Portrait upload & drop
  const lsPortraitDrop = vmGetEl("lipsyncPortraitDrop");
  const lsPortraitInput = vmGetEl("lipsyncPortraitFileInput");
  if (lsPortraitDrop && lsPortraitInput) {
    lsPortraitDrop.addEventListener("click", () => lsPortraitInput.click());
    lsPortraitInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const url = await uploadImageFile(file);
        state.lipsync.portrait_image = url;
        lsPortraitDrop.classList.add("has-image");
        lsPortraitDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncFrame('portrait')">×</button>`;
        updateLipsyncSegmentBadge();
        saveUiState();
      } catch (err) {
        showToast(t("imageUploadFailed") + err, "error");
      }
    });
    attachDropHandler(lsPortraitDrop, async (file) => {
      try {
        const url = await uploadImageFile(file);
        state.lipsync.portrait_image = url;
        lsPortraitDrop.classList.add("has-image");
        lsPortraitDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncFrame('portrait')">×</button>`;
        updateLipsyncSegmentBadge();
        saveUiState();
      } catch (err) {
        showToast(t("dropUploadFailed") + err, "error");
      }
    });
  }

  const btnGenLsStart = vmGetEl("btnGenLipsyncStartImage");
  if (btnGenLsStart && lsPortraitDrop) {
    btnGenLsStart.addEventListener("click", () => {
      const lsPromptEl = vmGetEl("lipsyncPromptInput");
      generateH3StartImage(lsPromptEl ? lsPromptEl.value : "", btnGenLsStart, (url) => {
        state.lipsync.portrait_image = url;
        lsPortraitDrop.classList.add("has-image");
        lsPortraitDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncFrame('portrait')">×</button>`;
        updateLipsyncSegmentBadge();
      });
    });
  }

  // Lipsync 2nd Frame upload & drop
  const lsSecondDrop = vmGetEl("lipsyncSecondDrop");
  const lsSecondInput = vmGetEl("lipsyncSecondFileInput");
  if (lsSecondDrop && lsSecondInput) {
    lsSecondDrop.addEventListener("click", () => lsSecondInput.click());
    lsSecondInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        const url = await uploadImageFile(file);
        state.lipsync.second_image = url;
        lsSecondDrop.classList.add("has-image");
        lsSecondDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncFrame('second')">×</button>`;
        updateLipsyncSegmentBadge();
        saveUiState();
      } catch (err) {
        showToast(t("imageUploadFailed") + err, "error");
      }
    });
    attachDropHandler(lsSecondDrop, async (file) => {
      try {
        const url = await uploadImageFile(file);
        state.lipsync.second_image = url;
        lsSecondDrop.classList.add("has-image");
        lsSecondDrop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetLipsyncFrame('second')">×</button>`;
        updateLipsyncSegmentBadge();
        saveUiState();
      } catch (err) {
        showToast(t("dropUploadFailed") + err, "error");
      }
    });
  }

  // Lipsync Audio upload & drop
  const lsAudioDrop = vmGetEl("lipsyncAudioDrop");
  const lsAudioInput = vmGetEl("lipsyncAudioFileInput");
  if (lsAudioDrop && lsAudioInput) {
    lsAudioDrop.addEventListener("click", () => lsAudioInput.click());
    lsAudioInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      await handleLipsyncAudioSelected(file);
    });
    attachAudioDropHandler(lsAudioDrop, async (file) => {
      await handleLipsyncAudioSelected(file);
    });
  }

  // Lipsync BGM upload, clear & volume
  const btnSelBgm = vmGetEl("btnSelectLipsyncBgm");
  const bgmInput = vmGetEl("lipsyncBgmFileInput");
  const btnClearBgm = vmGetEl("btnClearLipsyncBgm");
  const bgmVol = vmGetEl("lipsyncBgmVolume");
  const bgmPlayer = vmGetEl("lipsyncBgmPreview");

  if (btnSelBgm && bgmInput) {
    btnSelBgm.addEventListener("click", () => bgmInput.click());
    bgmInput.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      await handleLipsyncBgmSelected(file);
    });
  }

  if (btnClearBgm) {
    btnClearBgm.addEventListener("click", resetLipsyncBgm);
  }

  if (bgmVol) {
    bgmVol.addEventListener("input", (e) => {
      const val = parseInt(e.target.value);
      state.lipsync.bgm_volume = val / 100;
      updateBgmVolumeDisplay(val);
      if (bgmPlayer) bgmPlayer.volume = state.lipsync.bgm_volume;
    });
    bgmVol.addEventListener("change", () => saveUiState());
  }

  // Lipsync Captions checkbox toggle
  const chkLsCaptions = vmGetEl("chkLipsyncCaptions");
  const lsCaptionsBox = vmGetEl("lipsyncCaptionsBox");
  if (chkLsCaptions && lsCaptionsBox) {
    chkLsCaptions.addEventListener("change", (e) => {
      lsCaptionsBox.style.display = e.target.checked ? "flex" : "none";
      saveUiState();
    });
  }

  // Lipsync Action Buttons & Camera Presets
  const btnLsAi = vmGetEl("btnRenderLipsyncAi");
  if (btnLsAi) btnLsAi.addEventListener("click", () => renderLipsyncVideo("comfyui"));

  const btnLsPrev = vmGetEl("btnRenderLipsyncPreview");
  if (btnLsPrev) btnLsPrev.addEventListener("click", () => renderLipsyncVideo("animatic"));

  const btnQuickAddSb = vmGetEl("btnAddQuickToStoryboard");
  if (btnQuickAddSb) btnQuickAddSb.addEventListener("click", addQuickClipToStoryboard);

  const btnLongAddSb = vmGetEl("btnAddLongToStoryboard");
  if (btnLongAddSb) btnLongAddSb.addEventListener("click", addLongClipToStoryboard);

  const btnLsAddSb = vmGetEl("btnAddLipsyncToStoryboard");
  if (btnLsAddSb) btnLsAddSb.addEventListener("click", addLipsyncClipToStoryboard);

  const btnTranscribe = vmGetEl("btnTranscribeAudio");
  if (btnTranscribe) btnTranscribe.addEventListener("click", transcribeLipsyncAudio);

  const selCamPreset = vmGetEl("selLipsyncCameraPreset");
  const cutInputEl = vmGetEl("lipsyncCutInput");
  if (selCamPreset && cutInputEl) {
    if (!cutInputEl.value.trim()) {
      cutInputEl.value = H3_CAMERA_PRESET_TEXTS[selCamPreset.value] || H3_CAMERA_PRESET_TEXTS.steady_closeup;
    }
    selCamPreset.addEventListener("change", (e) => {
      const presetKey = e.target.value;
      if (H3_CAMERA_PRESET_TEXTS[presetKey]) {
        cutInputEl.value = H3_CAMERA_PRESET_TEXTS[presetKey];
      }
      saveUiState();
    });
  }

  ["lipsyncDurationSec", "selFps"].forEach(id => {
    const el = vmGetEl(id);
    if (el) {
      el.addEventListener("input", updateLipsyncSegmentBadge);
      el.addEventListener("change", updateLipsyncSegmentBadge);
    }
  });

  vmGetEl("btnConfirmDownload").addEventListener("click", startModelDownload);
  vmGetEl("btnBrowseModalDir").addEventListener("click", () => {
    handleBrowseFolder("modalTargetDirInput", async (newPath, freeGb) => {
      if (freeGb !== undefined) {
        vmGetEl("modalFreeDisk").textContent = `${freeGb} GB`;
      }
      if (newPath) {
        await syncAndSaveModelsDir(newPath);
      }
    });
  });

  vmGetEl("modalTargetDirInput").addEventListener("change", async (e) => {
    const val = e.target.value.trim();
    if (val) {
      await syncAndSaveModelsDir(val);
    }
  });
  vmGetEl("btnManualModelCheck").addEventListener("click", () => checkModels(false));
  const modelTierSelect = vmGetEl("modelTierSelect");
  if (modelTierSelect) {
    modelTierSelect.addEventListener("change", () => checkModels(false));
  }

  vmGetEl("selProfile").addEventListener("change", (e) => {
    applyHardwareProfile(e.target.value);
    saveUiState(true);
  });

  // Load built-in .cube film LUTs
  (async function loadFilmLuts() {
    const sel = vmGetEl("selFilmLut");
    if (!sel) return;
    try {
      const res = await fetch("/api/video/luts");
      const data = await res.json();
      if (data.ok && Array.isArray(data.luts)) {
        const pending = sel.dataset.pendingValue || sel.value || "";
        while (sel.options.length > 1) sel.remove(1);
        data.luts.forEach(item => {
          const opt = document.createElement("option");
          opt.value = item.id;
          opt.textContent = "🎨 " + item.label;
          sel.appendChild(opt);
        });
        if (pending) sel.value = pending;
      }
    } catch (_) { /* optional */ }
  })();

  const selTurboMode = vmGetEl("selTurboMode");
  const btnResFormatHelp = vmGetEl("btnResFormatHelp");
  const resFormatHelpWrap = vmGetEl("resFormatHelpWrap");
  if (btnResFormatHelp && resFormatHelpWrap) {
    btnResFormatHelp.addEventListener("click", (e) => {
      e.stopPropagation();
      resFormatHelpWrap.classList.toggle("is-open");
    });
    document.addEventListener("click", (e) => {
      if (!resFormatHelpWrap.contains(e.target)) {
        resFormatHelpWrap.classList.remove("is-open");
      }
    });
  }

  // Persist all UI control changes automatically
  const persistedIds = [
    "selResolution",
    "selUpscaleEngine",
    "selUpscaleTarget",
    "selFilmLut",
    "selFps",
    "selTurboMode",
    "chkH3ChunkFfn",
    "chkH3FusedMod",
    "chkH3TemporalDesmear",
    "selPlatoKey",
    "videoSeed",
    "chkRandomSeed",
    "storyboardTitleInput",
    "storyboardAudioMode",
    "storyboardMusicStyleInput",
    "aiShotCount",
    "aiIdeaInput",
    "bgmPath",
    "quickTitleInput",
    "quickPrompt",
    "quickDuration",
    "chkQuickAudio",
    "quickAudioStartSec",
    "lipsyncStartSec",
    "lipsyncDurationSec",
    "lipsyncStrength",
    "lipsyncTitleInput",
    "lipsyncSubjectInput",
    "selLipsyncDialogueLang",
    "lipsyncDialogueInput",
    "lipsyncPrompt",
    "selLipsyncCameraPreset",
    "lipsyncCutInput",
    "lipsyncMusicStyle",
    "chkLipsyncAlignPauses",
    "chkLipsyncDemucs",
    "lipsyncCaptionsText",
  ];
  persistedIds.forEach(id => {
    const el = vmGetEl(id);
    if (el) {
      el.addEventListener("change", saveUiState);
      if (el.tagName === "INPUT" || el.tagName === "TEXTAREA") {
        el.addEventListener("input", saveUiState);
      }
    }
  });

  const selUpscaleTarget = vmGetEl("selUpscaleTarget");
  if (selUpscaleTarget) {
    selUpscaleTarget.addEventListener("change", updateUpscaleEngineVisibility);
    updateUpscaleEngineVisibility();
  }

  const selUpscaleEngine = vmGetEl("selUpscaleEngine");
  if (selUpscaleEngine) {
    selUpscaleEngine.addEventListener("change", () => {
      if (selUpscaleEngine.value === "relayvsr") {
        checkModels(true, "relayvsr");
      } else if (selUpscaleEngine.value === "recavsr") {
        checkModels(true, "recavsr");
      }
    });
  }

  initMorphClipHandlers();
}

window.setMorphDuration = function(sec) {
  const inp = vmGetEl("morphDuration");
  if (inp) {
    inp.value = sec;
    saveUiState();
  }
};

window.setMorphEndHold = function(sec) {
  const inp = vmGetEl("morphEndHold");
  if (inp) {
    inp.value = sec;
    saveUiState();
  }
};

window.resetMorphFrame = function(type) {
  const isFirst = type === "first";
  if (isFirst) state.morphClip.first_frame = null;
  else state.morphClip.last_frame = null;
  const drop = vmGetEl(isFirst ? "morphFirstFrameDrop" : "morphLastFrameDrop");
  if (drop) {
    drop.classList.remove("has-image");
    drop.innerHTML = `<span class="frame-placeholder">${t("dropOrPickImage")}</span>`;
  }
  saveUiState();
};

function _bindMorphDropzone(dropId, frameKey, browseBtnId) {
  const drop = vmGetEl(dropId);
  if (!drop) return;
  const input = document.createElement("input");
  input.type = "file";
  input.accept = "image/*";
  input.style.display = "none";
  document.body.appendChild(input);

  const handleFile = async (file) => {
    if (!file) return;
    try {
      const url = await uploadImageFile(file);
      state.morphClip[frameKey] = url;
      drop.classList.add("has-image");
      drop.innerHTML = `<img src="${escapeHtml(url)}"><button class="btn-remove-frame" onclick="event.stopPropagation(); resetMorphFrame('${frameKey === "first_frame" ? "first" : "last"}')">×</button>`;
      if (frameKey === "first_frame") autoMatchResolutionAspect(url);
      saveUiState();
    } catch (err) {
      showToast(t("imageUploadFailed") + err, "error");
    }
  };

  drop.addEventListener("click", () => input.click());
  if (browseBtnId) {
    const browseBtn = vmGetEl(browseBtnId);
    if (browseBtn) browseBtn.addEventListener("click", (e) => { e.stopPropagation(); input.click(); });
  }
  input.addEventListener("change", (e) => handleFile(e.target.files[0]));
  attachDropHandler(drop, handleFile);
}

function initMorphClipHandlers() {
  _bindMorphDropzone("morphFirstFrameDrop", "first_frame", "btnBrowseMorphFirst");
  _bindMorphDropzone("morphLastFrameDrop", "last_frame", "btnBrowseMorphLast");

  const slider = vmGetEl("morphLoraStrength");
  const valEl = vmGetEl("morphStrengthVal");
  if (slider && valEl) {
    slider.addEventListener("input", () => {
      valEl.textContent = parseFloat(slider.value).toFixed(2);
    });
  }

  const btn = vmGetEl("btnRenderMorph");
  if (btn) btn.addEventListener("click", renderMorphClip);
}

async function renderMorphClip() {
  const prompt = (vmGetEl("morphPromptInput")?.value || "").trim();
  const title = (vmGetEl("morphTitleInput")?.value || "").trim();
  const duration = parseFloat(vmGetEl("morphDuration")?.value) || 5.0;
  const loraStrength = parseFloat(vmGetEl("morphLoraStrength")?.value) || 0.85;
  const resVal = vmGetEl("selResolution")?.value || "720p";
  const fpsVal = parseInt(vmGetEl("selFps")?.value) || 24;

  if (!prompt && !state.morphClip.first_frame) {
    showToast(currentLang === "de" ? "Bitte gib einen Morph-Prompt ein oder wähle ein Startbild." : "Please enter a morph prompt or pick a start frame.", "warn");
    return;
  }

  if (state.comfyConnected) {
    const isReady = await ensureDirectorReady();
    if (!isReady) return;
  }

  const pDoneBadge = vmGetEl("morphDoneBadge");
  resetCancelButtons();
  if (pDoneBadge) pDoneBadge.style.display = "none";

  const btnProg = beginVmButtonProgress({
    btnId: "btnRenderMorph",
    fillId: "btnRenderMorphFill",
    textId: "btnRenderMorphText",
    cancelId: "btnCancelMorph",
    labelKey: "btnRenderMorph",
    initialStage: t("progressGeneratingMorph"),
  });
  const pollInterval = startJobProgressPoller(null, null, null, btnProg);

  try {
    const res = await fetch("/api/video/render_quick", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title,
        prompt: prompt || "Seamless surreal morphing transformation, fluid motion",
        duration,
        resolution: resVal,
        fps: fpsVal,
        seed: getEffectiveVideoSeed(),
        first_frame: state.morphClip.first_frame,
        last_frame: state.morphClip.last_frame,
        auto_sound: !!vmGetEl("chkMorphAudio")?.checked,
        turbo: isTurboMode(),
        turbo_mode: getTurboMode(),
        morph_mode: true,
        lora_strength: loraStrength,
        end_hold: parseFloat(vmGetEl("morphEndHold")?.value) || 0,
        auto_upscale: getAutoUpscaleConfig().enabled,
        upscale_engine: getAutoUpscaleConfig().engine,
        upscale_target: getAutoUpscaleConfig().target,
        ...getH3MemPatchFlags(),
      }),
    });
    const data = await res.json();
    clearInterval(pollInterval);

    if (data.ok && data.video_url) {
      btnProg.setDone();
      state.morphClip.video_url = data.video_url;
      const durFmt = data.duration_formatted || formatDurationReadable(btnProg.getElapsed());
      if (pDoneBadge) {
        pDoneBadge.style.display = "block";
        pDoneBadge.textContent = currentLang === "de" ? `✅ Fertiggestellt in ${durFmt}` : `✅ Completed in ${durFmt}`;
      }
      showToast(currentLang === "de" ? `Morph Clip fertig in ${durFmt}!` : `Morph Clip rendered in ${durFmt}!`, "success", 7000);
      setTimeout(() => {
        btnProg.stop();
        playClip(data.video_url, false);
      }, 1200);
    } else {
      btnProg.stop();
      if (data.missing_tier === "morph_lora") {
        showToast(data.error || t("morphLoraMissing"), "warn", 5000);
        checkModels(true, "morph_lora");
      } else {
        showToast(t("morphClipFailed") + (data.error || ""), "error");
      }
    }
  } catch (err) {
    clearInterval(pollInterval);
    showToast(t("morphClipError") + err, "error");
    btnProg.stop();
  }
}


  window.vmOpenDownloadModal = function () {
    if (typeof openDownloadModal === "function") openDownloadModal();
  };

  window.sendImageToVideoMaker = async function (urlOrPath, targetMode) {
    try {
      if (typeof window.switchStudioModule === "function") {
        window.switchStudioModule("video");
      }
      await initVideoModuleOnce();

      let adoptedUrl = null;
      const rawRef = String(urlOrPath || "").trim();
      if (rawRef && !rawRef.startsWith("blob:") && !rawRef.startsWith("data:")) {
        try {
          const res = await fetch("/api/video/adopt_studio_image", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url: rawRef }),
          });
          const data = await res.json();
          if (res.ok && data.ok && data.url) {
            adoptedUrl = data.url;
          }
        } catch (_) {}
      }

      if (!adoptedUrl && rawRef) {
        const imgResp = await fetch(rawRef);
        if (!imgResp.ok) throw new Error(`HTTP ${imgResp.status}`);
        const blob = await imgResp.blob();
        const ext = (blob.type && blob.type.split("/")[1]) || "png";
        const file = new File([blob], `studio_image.${ext.replace("jpeg", "jpg")}`, { type: blob.type || "image/png" });
        adoptedUrl = await uploadImageFile(file);
      }

      if (!adoptedUrl) {
        showToast(t("imageAdoptFailed"), "error");
        return;
      }

      const mode = targetMode || "quick";
      const targetTab = mode === "lipsync" ? "lipsync" : "quick";
      const tabBtn = document.querySelector(`#vm_tabs button[data-tab="${targetTab}"]`);
      if (tabBtn) tabBtn.click();

      const setFrameDropzone = (dropId, url, resetCall) => {
        const drop = vmGetEl(dropId);
        if (!drop) return;
        drop.classList.add("has-image");
        drop.innerHTML = `<img src="${escapeHtml(url)}" onerror="this.onerror=null; ${resetCall}"><button class="btn-remove-frame" onclick="event.stopPropagation(); ${resetCall}">×</button>`;
      };

      state.quickClip.first_frame = adoptedUrl;
      setFrameDropzone("quickFirstFrameDrop", adoptedUrl, "resetQuickFrame('first')");
      state.longClip.first_frame = adoptedUrl;
      setFrameDropzone("longFirstFrameDrop", adoptedUrl, "resetLongFrame('first')");
      state.morphClip.first_frame = adoptedUrl;
      setFrameDropzone("morphFirstFrameDrop", adoptedUrl, "resetMorphFrame('first')");
      state.lipsync.portrait_image = adoptedUrl;
      setFrameDropzone("lipsyncPortraitDrop", adoptedUrl, "resetLipsyncFrame('portrait')");
      if (typeof updateLipsyncSegmentBadge === "function") updateLipsyncSegmentBadge();
      if (typeof autoMatchResolutionAspect === "function") autoMatchResolutionAspect(adoptedUrl);
      if (typeof saveUiState === "function") saveUiState();
      showToast(
        currentLang === "de" ? "Bild an VideoMaker übergeben!" : "Image sent to VideoMaker!",
        "success"
      );
    } catch (err) {
      showToast(t("imageTransferError") + err, "error");
    }
  };

  // =========================================================================
  // Optional BExplains RefPacks UI (Quick Clip & Long Clip)
  // =========================================================================
  const REFPACK_ROLES = [
    { id: "character", labelDe: "Character (<Character n>)", labelEn: "Character (<Character n>)" },
    { id: "outfit", labelDe: "Outfit (<Outfit n>)", labelEn: "Outfit (<Outfit n>)" },
    { id: "location", labelDe: "Location (<Location n>)", labelEn: "Location (<Location n>)" },
    { id: "style", labelDe: "Style (<Style n>)", labelEn: "Style (<Style n>)" },
    { id: "item", labelDe: "Item (<Item n>)", labelEn: "Item (<Item n>)" },
    { id: "subject", labelDe: "Subject (<Subject n>)", labelEn: "Subject (<Subject n>)" },
    { id: "motion", labelDe: "Motion (<Motion n>)", labelEn: "Motion (<Motion n>)" },
    { id: "picture", labelDe: "Picture (<Picture n>)", labelEn: "Picture (<Picture n>)" },
    { id: "reference", labelDe: "Reference (<Reference n>)", labelEn: "Reference (<Reference n>)" },
    { id: "audio", labelDe: "Audio (<Audio n>)", labelEn: "Audio (<Audio n>)" },
  ];
  let _refPacksCatalog = {
    installed: false,
    refpacks: [],
    bundles: [],
    previews: {},
    groups: [],
    group_assignments: {},
    supported_roles: [],
    supports_picture_role: false,
    loaded: false,
  };

  const REFPACK_COLLAPSED_KEY = "vm_refpack_collapsed_groups";
  function _getCollapsedRefPackGroups() {
    try {
      const raw = localStorage.getItem(REFPACK_COLLAPSED_KEY);
      const arr = raw ? JSON.parse(raw) : [];
      return new Set(Array.isArray(arr) ? arr.map(String) : []);
    } catch (_) {
      return new Set();
    }
  }
  function _saveCollapsedRefPackGroups(setObj) {
    try {
      localStorage.setItem(REFPACK_COLLAPSED_KEY, JSON.stringify(Array.from(setObj)));
    } catch (_) {}
  }

  function _refPacksSupportsPicture() {
    return !!_refPacksCatalog.supports_picture_role;
  }

  async function refreshRefPacksCatalog() {
    try {
      const res = await fetch("/api/video/refpacks/list");
      const data = await res.json();
      if (data && data.ok) {
        const supportedRoles = Array.isArray(data.supported_roles)
          ? data.supported_roles.map((r) => String(r).toLowerCase())
          : [];
        _refPacksCatalog = {
          installed: !!data.installed,
          refpacks: Array.isArray(data.refpacks) ? data.refpacks : [],
          bundles: Array.isArray(data.bundles) ? data.bundles : [],
          previews: data.previews && typeof data.previews === "object" ? data.previews : {},
          groups: Array.isArray(data.groups) ? data.groups : [],
          group_assignments: data.group_assignments && typeof data.group_assignments === "object" ? data.group_assignments : {},
          supported_roles: supportedRoles,
          supports_picture_role: Boolean(data.supports_picture_role) || supportedRoles.includes("picture"),
          loaded: true,
        };
      }
    } catch (_) {
      _refPacksCatalog.loaded = true;
    }
    renderRefPacksPanel("quick");
    renderRefPacksPanel("long");
    renderRefPacksPanel("storyboard");
    renderRefPacksManagerTab();
  }

  function _getRefPackTargetState(target) {
    if (target === "long") return state.longClip;
    if (target === "storyboard") {
      if (!Array.isArray(state.storyboardRefpacks)) state.storyboardRefpacks = [];
      const firstSceneImg = (Array.isArray(state.scenes)
        ? (state.scenes.find((s) => s && s.first_frame)?.first_frame || "")
        : "");
      return {
        get refpacks() { return state.storyboardRefpacks; },
        set refpacks(val) { state.storyboardRefpacks = Array.isArray(val) ? val : []; },
        get first_frame() { return firstSceneImg; },
      };
    }
    return state.quickClip;
  }

  function _getRefPackElId(target, suffix) {
    if (target === "long") return `long${suffix}`;
    if (target === "storyboard") return `storyboard${suffix}`;
    return `quick${suffix}`;
  }

  const REFPACK_TAG_PREFIX = {
    character: "Character",
    outfit: "Outfit",
    location: "Location",
    style: "Style",
    item: "Item",
    subject: "Subject",
    motion: "Motion",
    picture: "Picture",
    reference: "Reference",
  };

  function _insertTagIntoTextarea(promptEl, tag, onAfter) {
    if (!promptEl || !tag) return;
    const val = promptEl.value || "";
    const hasSelection = typeof promptEl.selectionStart === "number" && typeof promptEl.selectionEnd === "number";
    const start = hasSelection ? promptEl.selectionStart : val.length;
    const end = hasSelection ? promptEl.selectionEnd : val.length;
    const before = val.slice(0, start);
    const after = val.slice(end);
    const needLeadingSpace = before.length > 0 && !/[\s([{"'„‚]$/.test(before);
    const needTrailingSpace = after.length > 0 && !/^[\s.,;:!?)\]}"']/.test(after);
    const insertion = `${needLeadingSpace ? " " : ""}${tag}${needTrailingSpace ? " " : ""}`;
    promptEl.value = before + insertion + after;
    const newPos = before.length + insertion.length;
    promptEl.focus();
    try {
      promptEl.setSelectionRange(newPos, newPos);
    } catch (_) {}
    if (typeof onAfter === "function") onAfter(promptEl.value);
    promptEl.dispatchEvent(new Event("input", { bubbles: true }));
    saveUiState();
  }

  function insertRefPackTagAtCursor(target, tag, sceneIdx) {
    if (target === "storyboard") {
      const idx = (typeof sceneIdx === "number" && sceneIdx >= 0)
        ? sceneIdx
        : (typeof window._vmLastFocusedSceneIdx === "number" && window._vmLastFocusedSceneIdx >= 0
          ? window._vmLastFocusedSceneIdx
          : 0);
      const promptEl = vmGetEl(`scenePrompt_${idx}`);
      if (!promptEl || !state.scenes[idx]) return;
      _insertTagIntoTextarea(promptEl, tag, (v) => { state.scenes[idx].prompt = v; });
      return;
    }
    const promptEl = vmGetEl(target === "long" ? "longPrompt" : "quickPrompt");
    _insertTagIntoTextarea(promptEl, tag, (v) => {
      if (target === "long") state.longClip.prompt = v;
      else state.quickClip.prompt = v;
    });
  }

  function _buildRefPackChipsHtml(activeList) {
    if (!Array.isArray(activeList) || activeList.length === 0) return "";
    const supportsPic = _refPacksSupportsPicture();
    const counts = {};
    return activeList.map((item) => {
      const roleKey = String(item.role || "character").toLowerCase();
      let prefix = REFPACK_TAG_PREFIX[roleKey] || "Character";
      if (roleKey === "reference" && !supportsPic) prefix = "Picture";
      counts[prefix] = (counts[prefix] || 0) + 1;
      const tag = `<${prefix} ${counts[prefix]}>`;
      const fn = item.filename || "";
      const tip = fn ? `${fn} → ${tag}` : tag;
      return `<button type="button" class="h3-quick-chip h3-refpack-chip" title="${escapeHtml(tip)}" data-rp-tag="${escapeHtml(tag)}">${escapeHtml(tag)}</button>`;
    }).join("");
  }

  function renderSceneRefPackChips() {
    const activeList = Array.isArray(state.storyboardRefpacks) ? state.storyboardRefpacks : [];
    const html = _buildRefPackChipsHtml(activeList);
    document.querySelectorAll(".scene-refpack-chip-row").forEach((row) => {
      const idx = parseInt(row.dataset.sceneIdx, 10);
      const host = row.querySelector(".h3-refpack-chips");
      if (!host) return;
      if (!html) {
        host.innerHTML = "";
        row.style.display = "none";
        return;
      }
      row.style.display = "flex";
      host.innerHTML = html;
      host.querySelectorAll(".h3-refpack-chip").forEach((btn) => {
        btn.addEventListener("mousedown", (e) => e.preventDefault());
        btn.addEventListener("click", () => {
          insertRefPackTagAtCursor("storyboard", btn.dataset.rpTag || "", idx);
        });
      });
    });
  }
  window._vmRenderSceneRefPackChips = renderSceneRefPackChips;

  function renderRefPackPromptChips(target, activeList) {
    const host = vmGetEl(_getRefPackElId(target, "RefPackChips"));
    if (!host) return;
    const html = _buildRefPackChipsHtml(activeList);
    if (!html) {
      host.innerHTML = "";
      return;
    }
    host.innerHTML = html;
    host.querySelectorAll(".h3-refpack-chip").forEach((btn) => {
      btn.addEventListener("mousedown", (e) => e.preventDefault());
      btn.addEventListener("click", () => {
        const tag = btn.dataset.rpTag || "";
        insertRefPackTagAtCursor(target, tag);
      });
    });
  }

  const REFPACK_MP_OPTIONS = [
    { value: 0.3, labelDe: "0.3 MP (kompakt)", labelEn: "0.3 MP (compact)" },
    { value: 0.6, labelDe: "0.6 MP (mittel)", labelEn: "0.6 MP (medium)" },
    { value: 1.0, labelDe: "1.0 MP (scharf ★)", labelEn: "1.0 MP (sharp ★)" },
    { value: 1.2, labelDe: "1.2 MP", labelEn: "1.2 MP" },
    { value: 1.5, labelDe: "1.5 MP (max Detail)", labelEn: "1.5 MP (max detail)" },
  ];
  const _refPackCreateState = {
    quick: { mp: 1.0, detailUrl: "", detailName: "" },
    long: { mp: 1.0, detailUrl: "", detailName: "" },
    storyboard: { mp: 1.0, detailUrl: "", detailName: "" },
  };
  function _getRefPackCreateState(target) {
    if (!_refPackCreateState[target]) {
      _refPackCreateState[target] = { mp: 1.0, detailUrl: "", detailName: "" };
    }
    return _refPackCreateState[target];
  }

  const _refPackManagerState = {
    mp: 1.0,
    mainUrl: "",
    mainName: "",
    detailUrl: "",
    detailName: "",
    name: "",
    group: "",
    overwrite: false,
  };

  function _getRefPackUsageLabels(fname) {
    const used = [];
    if (Array.isArray(state.storyboardRefpacks) && state.storyboardRefpacks.some((i) => i && i.filename === fname)) {
      used.push("Storyboard");
    }
    if (Array.isArray(state.quickClip?.refpacks) && state.quickClip.refpacks.some((i) => i && i.filename === fname)) {
      used.push("Quick");
    }
    if (Array.isArray(state.longClip?.refpacks) && state.longClip.refpacks.some((i) => i && i.filename === fname)) {
      used.push("Long");
    }
    return used;
  }

  function renderRefPacksManagerTab() {
    const body = vmGetEl("refpacksManagerBody");
    const badge = vmGetEl("refpacksTabCountBadge");
    if (!body) return;
    if (badge) {
      badge.textContent = _refPacksCatalog.loaded ? String(_refPacksCatalog.refpacks.length) : "…";
    }
    if (!_refPacksCatalog.loaded) {
      body.innerHTML = `<div style="font-size:12px; color:var(--mute);">${currentLang === "de" ? "Prüfe RefPacks-Status..." : "Checking RefPacks status..."}</div>`;
      return;
    }
    if (!_refPacksCatalog.installed) {
      body.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
          <span style="font-size:12px; color:var(--mute); line-height:1.45;">
            ${currentLang === "de"
              ? "Optional: Installiere <b>BExplains RefPacks</b> &amp; <b>BExplains MiniMax H3 RefPacks</b> im Tab <i>Models &amp; Status → Extensions</i> (nutzt vorhandene H3-Modelle, keine neuen KI-Modelle nötig)."
              : "Optional: Install <b>BExplains RefPacks</b> &amp; <b>BExplains MiniMax H3 RefPacks</b> in <i>Models &amp; Status → Extensions</i> (uses existing H3 models, no extra AI weights needed)."}
          </span>
          <button type="button" class="btn-mini" onclick="window._vmRefreshRefPacks()">↻ ${currentLang === "de" ? "Prüfen" : "Refresh"}</button>
        </div>
      `;
      return;
    }

    const mpOptions = REFPACK_MP_OPTIONS.map((opt) => {
      const lbl = currentLang === "de" ? opt.labelDe : opt.labelEn;
      const sel = Math.abs(Number(_refPackManagerState.mp) - opt.value) < 0.01 ? " selected" : "";
      return `<option value="${opt.value}"${sel}>${escapeHtml(lbl)}</option>`;
    }).join("");

    const dropPrompt = escapeHtml(t("dropImagePrompt") || (currentLang === "de" ? "Bild hier ablegen" : "Drop image here"));
    const browseLabel = escapeHtml(t("btnBrowseImage") || (currentLang === "de" ? "📂 Durchsuchen" : "📂 Browse"));
    const browseTip = escapeHtml(t("btnBrowseImageTip") || (currentLang === "de" ? "Bilddatei von Festplatte auswählen" : "Select an image file from disk"));

    const mainZoneHtml = `
      <div class="frame-box">
        <div class="frame-box-label">
          <span>${currentLang === "de" ? "Hauptbild *" : "Main image *"}</span>
        </div>
        <div class="frame-dropzone${_refPackManagerState.mainUrl ? " has-image" : ""}" id="vm_refpacksMainDrop" style="height:220px;" title="${escapeHtml(_refPackManagerState.mainName || (currentLang === "de" ? "Hauptbild" : "Main image"))}">
          ${_refPackManagerState.mainUrl
            ? `<img src="${escapeHtml(_refPackManagerState.mainUrl)}" alt="">
               <button type="button" class="btn-remove-frame" onclick="event.stopPropagation(); window._vmClearRefPackTabImage('main')" title="${currentLang === "de" ? "Entfernen" : "Remove"}">✕</button>`
            : `<span style="font-size:11px; color:var(--mute);">${dropPrompt}</span>`}
        </div>
        <button type="button" class="btn-mini" style="margin-top:6px; align-self:flex-start; padding:3px 10px; font-size:11px;" onclick="window._vmPickRefPackTabImage('main')" title="${browseTip}">${browseLabel}</button>
      </div>`;

    const detailZoneHtml = `
      <div class="frame-box">
        <div class="frame-box-label">
          <span>${currentLang === "de" ? "Close-up (optional)" : "Close-up (optional)"}</span>
        </div>
        <div class="frame-dropzone${_refPackManagerState.detailUrl ? " has-image" : ""}" id="vm_refpacksDetailDrop" style="height:220px;" title="${escapeHtml(_refPackManagerState.detailName || (currentLang === "de" ? "Close-up (optional)" : "Close-up (optional)"))}">
          ${_refPackManagerState.detailUrl
            ? `<img src="${escapeHtml(_refPackManagerState.detailUrl)}" alt="">
               <button type="button" class="btn-remove-frame" onclick="event.stopPropagation(); window._vmClearRefPackTabImage('detail')" title="${currentLang === "de" ? "Entfernen" : "Remove"}">✕</button>`
            : `<span style="font-size:11px; color:var(--mute);">${dropPrompt}</span>`}
        </div>
        <button type="button" class="btn-mini" style="margin-top:6px; align-self:flex-start; padding:3px 10px; font-size:11px;" onclick="window._vmPickRefPackTabImage('detail')" title="${browseTip}">${browseLabel}</button>
      </div>`;

    const previewsMap = _refPacksCatalog.previews || {};
    const groups = Array.isArray(_refPacksCatalog.groups) ? _refPacksCatalog.groups : [];
    const assignments = _refPacksCatalog.group_assignments && typeof _refPacksCatalog.group_assignments === "object"
      ? _refPacksCatalog.group_assignments
      : {};
    if (_refPackManagerState.group && !groups.includes(_refPackManagerState.group)) {
      _refPackManagerState.group = "";
    }
    const collapsedGroups = _getCollapsedRefPackGroups();
    const ungroupedLabel = currentLang === "de" ? "Ohne Gruppe" : "Ungrouped";
    const missingPreviews = _refPacksCatalog.refpacks.filter((fn) => !previewsMap[fn]);

    const buildRefPackRow = (fname) => {
      const used = _getRefPackUsageLabels(fname);
      const usageHtml = used.map((u) => `<span class="refpacks-lib-usage">${escapeHtml(u)}</span>`).join("");
      const encoded = escapeHtml(fname).replace(/'/g, "&#39;");
      const previewVer = previewsMap[fname];
      const previewUrl = previewVer
        ? `/api/video/refpacks/preview?filename=${encodeURIComponent(fname)}&v=${encodeURIComponent(previewVer)}`
        : "";
      const thumbHtml = previewUrl
        ? `<img src="${escapeHtml(previewUrl)}" class="refpack-thumb" alt="${escapeHtml(fname)}" onclick="window._vmOpenRefPackPreview('${encoded}', '${escapeHtml(previewUrl).replace(/'/g, "&#39;")}')" title="${currentLang === "de" ? "Vorschau vergrößern" : "Enlarge preview"}">`
        : `<button type="button" class="refpack-thumb refpack-thumb-empty" onclick="window._vmGenerateRefPackPreview('${encoded}')" title="${currentLang === "de" ? "Vorschau aus RefPack via ComfyUI erzeugen" : "Generate preview from RefPack via ComfyUI"}">🖼</button>`;
      const currentGroup = (assignments[fname] && groups.includes(assignments[fname])) ? assignments[fname] : "";
      const groupSelectHtml = groups.length > 0
        ? `<select class="refpacks-group-select" data-filename="${escapeHtml(fname)}" onchange="window._vmAssignRefPackGroup('${encoded}', this.value)" title="${currentLang === "de" ? "Gruppe zuordnen" : "Assign group"}">
            <option value=""${currentGroup === "" ? " selected" : ""}>${escapeHtml(ungroupedLabel)}</option>
            ${groups.map((g) => `<option value="${escapeHtml(g)}"${currentGroup === g ? " selected" : ""}>${escapeHtml(g)}</option>`).join("")}
          </select>`
        : "";
      return `
        <div class="refpacks-lib-row">
          <div style="display:flex; align-items:center; gap:10px; min-width:0; flex:1;">
            ${thumbHtml}
            <div style="display:flex; align-items:center; gap:6px; min-width:0; flex:1; flex-wrap:wrap;">
              <span style="font-family:Consolas, monospace; color:var(--text); overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escapeHtml(fname)}</span>
              ${usageHtml}
            </div>
          </div>
          <div style="display:flex; align-items:center; gap:4px; flex-shrink:0;">
            ${groupSelectHtml}
            <button type="button" class="btn-mini" onclick="window._vmRenameRefPackByName('${encoded}')" title="${currentLang === "de" ? "RefPack umbenennen" : "Rename RefPack"}">✏️</button>
            <button type="button" class="btn-mini" style="color:var(--danger);" onclick="window._vmDeleteRefPackByName('${encoded}')" title="${currentLang === "de" ? "Dauerhaft von der Festplatte löschen" : "Permanently delete from disk"}">🗑️</button>
          </div>
        </div>
      `;
    };

    let libRowsHtml = "";
    if (_refPacksCatalog.refpacks.length === 0 && groups.length === 0) {
      libRowsHtml = `<div style="font-size:11.5px; color:var(--mute); padding:10px 0;">${currentLang === "de" ? "Noch keine RefPacks in models/refpacks gespeichert." : "No RefPacks saved in models/refpacks yet."}</div>`;
    } else if (groups.length === 0) {
      libRowsHtml = _refPacksCatalog.refpacks.map(buildRefPackRow).join("");
    } else {
      const groupedMap = new Map();
      groups.forEach((g) => groupedMap.set(g, []));
      const ungrouped = [];
      _refPacksCatalog.refpacks.forEach((fname) => {
        const g = assignments[fname];
        if (g && groupedMap.has(g)) {
          groupedMap.get(g).push(fname);
        } else {
          ungrouped.push(fname);
        }
      });

      const sections = groups.map((g) => {
        const items = groupedMap.get(g) || [];
        const isCollapsed = collapsedGroups.has(g);
        const encG = escapeHtml(g).replace(/'/g, "&#39;");
        const itemsHtml = items.length > 0
          ? items.map(buildRefPackRow).join("")
          : `<div class="refpacks-group-empty">${currentLang === "de" ? "Keine RefPacks in dieser Gruppe." : "No RefPacks in this group."}</div>`;
        return `
          <div class="refpacks-group">
            <div class="refpacks-group-header">
              <button type="button" class="refpacks-group-toggle" onclick="window._vmToggleRefPackGroup('${encG}')">
                <span class="refpacks-group-chevron">${isCollapsed ? "▸" : "▾"}</span>
                <span class="refpacks-group-name">${escapeHtml(g)}</span>
                <span class="refpacks-group-count">${items.length}</span>
              </button>
              <div style="display:flex; align-items:center; gap:4px; flex-shrink:0;">
                <button type="button" class="btn-mini" onclick="window._vmRenameRefPackGroup('${encG}')" title="${currentLang === "de" ? "Gruppe umbenennen" : "Rename group"}">✏️</button>
                <button type="button" class="btn-mini" style="color:var(--danger);" onclick="window._vmDeleteRefPackGroup('${encG}')" title="${currentLang === "de" ? "Gruppe entfernen (RefPacks bleiben erhalten)" : "Delete group (RefPacks are kept)"}">🗑️</button>
              </div>
            </div>
            ${isCollapsed ? "" : `<div class="refpacks-group-list">${itemsHtml}</div>`}
          </div>
        `;
      });

      if (ungrouped.length > 0) {
        const isCollapsed = collapsedGroups.has("__ungrouped__");
        sections.push(`
          <div class="refpacks-group refpacks-group-ungrouped">
            <div class="refpacks-group-header">
              <button type="button" class="refpacks-group-toggle" onclick="window._vmToggleRefPackGroup('__ungrouped__')">
                <span class="refpacks-group-chevron">${isCollapsed ? "▸" : "▾"}</span>
                <span class="refpacks-group-name">${escapeHtml(ungroupedLabel)}</span>
                <span class="refpacks-group-count">${ungrouped.length}</span>
              </button>
            </div>
            ${isCollapsed ? "" : `<div class="refpacks-group-list">${ungrouped.map(buildRefPackRow).join("")}</div>`}
          </div>
        `);
      }
      libRowsHtml = sections.join("");
    }

    const createGroupSelectHtml = groups.length > 0
      ? `<select id="vm_refpacksNewGroup" style="flex:1; min-width:130px; font-size:12px; padding:6px 8px;" title="${currentLang === "de" ? "Gruppe für neues RefPack (optional)" : "Group for new RefPack (optional)"}">
          <option value=""${_refPackManagerState.group === "" ? " selected" : ""}>${escapeHtml(ungroupedLabel)}</option>
          ${groups.map((g) => `<option value="${escapeHtml(g)}"${_refPackManagerState.group === g ? " selected" : ""}>${escapeHtml(g)}</option>`).join("")}
        </select>`
      : "";

    body.innerHTML = `
      <div class="refpacks-mgr-grid">
        <div class="refpacks-mgr-section">
          <div style="font-size:12px; font-weight:700; color:var(--text);">${currentLang === "de" ? "Neues RefPack erstellen" : "Create New RefPack"}</div>
          <div class="frame-slots" style="max-width:540px;">
            ${mainZoneHtml}
            ${detailZoneHtml}
          </div>
          <input type="file" id="vm_refpacksMainInput" accept="image/*" style="display:none;">
          <input type="file" id="vm_refpacksDetailInput" accept="image/*" style="display:none;">
          <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
            <input type="text" id="vm_refpacksNewName" value="${escapeHtml(_refPackManagerState.name)}" placeholder="${currentLang === "de" ? "Pack-Name (z.B. elena_look)" : "Pack name (e.g. elena_look)"}" style="flex:2; min-width:150px; font-size:12px; padding:6px 10px;">
            <select id="vm_refpacksMp" style="flex:0 0 auto; font-size:12px; padding:6px 8px;" title="${currentLang === "de" ? "Encoding-Auflösung (reference_megapixels)" : "Encoding resolution (reference_megapixels)"}">${mpOptions}</select>
            ${createGroupSelectHtml}
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
            <label style="display:inline-flex; align-items:center; gap:6px; font-size:11.5px; color:var(--mute); cursor:pointer;">
              <input type="checkbox" id="vm_refpacksOverwrite" ${_refPackManagerState.overwrite ? "checked" : ""}>
              <span>${currentLang === "de" ? "Vorhandenes überschreiben" : "Overwrite existing"}</span>
            </label>
            <button type="button" class="primary" style="padding:7px 14px; font-size:12px;" onclick="window._vmCreateRefPackStandalone()">
              ${currentLang === "de" ? "RefPack erstellen" : "Create RefPack"}
            </button>
          </div>
        </div>

        <div class="refpacks-mgr-section">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
            <span style="font-size:12px; font-weight:700; color:var(--text);">${currentLang === "de" ? "Gespeicherte RefPacks" : "Saved RefPacks"}</span>
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
              <button type="button" class="btn-mini" onclick="window._vmCreateRefPackGroup()" title="${currentLang === "de" ? "Neue virtuelle Gruppe zum Sortieren anlegen" : "Create a new virtual group for sorting"}">+ ${currentLang === "de" ? "Gruppe" : "Group"}</button>
              ${missingPreviews.length > 0
                ? `<button type="button" class="btn-mini" onclick="window._vmGenerateMissingRefPackPreviews()" title="${currentLang === "de" ? "Fehlende Vorschauen über ComfyUI VAE-Decode erzeugen" : "Generate missing previews via ComfyUI VAE decode"}">🖼 ${currentLang === "de" ? `Vorschauen (${missingPreviews.length})` : `Previews (${missingPreviews.length})`}</button>`
                : ""}
              <span style="font-size:11px; color:var(--mute);">models/refpacks</span>
            </div>
          </div>
          <div style="display:flex; flex-direction:column; gap:8px;">
            ${libRowsHtml}
          </div>
          <div style="font-size:11px; color:var(--mute); line-height:1.4; margin-top:2px;">
            ${currentLang === "de"
              ? "Tipp: Weise deine erstellten RefPacks in <b>Storyboard</b>, <b>Quick</b> oder <b>Long</b> über das jeweilige RefPacks-Panel einer Rolle (Character, Outfit, Location, …) zu."
              : "Tip: Assign saved RefPacks inside <b>Storyboard</b>, <b>Quick</b>, or <b>Long</b> via their RefPacks panel to a role (Character, Outfit, Location, …)."}
          </div>
        </div>
      </div>
    `;

    const nameEl = vmGetEl("refpacksNewName");
    if (nameEl) {
      nameEl.addEventListener("input", () => { _refPackManagerState.name = nameEl.value; });
    }
    const mpEl = vmGetEl("refpacksMp");
    if (mpEl) {
      mpEl.addEventListener("change", () => { _refPackManagerState.mp = parseFloat(mpEl.value) || 1.0; });
    }
    const newGroupEl = vmGetEl("refpacksNewGroup");
    if (newGroupEl) {
      newGroupEl.addEventListener("change", () => { _refPackManagerState.group = newGroupEl.value; });
    }
    const owEl = vmGetEl("refpacksOverwrite");
    if (owEl) {
      owEl.addEventListener("change", () => { _refPackManagerState.overwrite = !!owEl.checked; });
    }
    ["main", "detail"].forEach((slot) => {
      const inp = vmGetEl(slot === "main" ? "refpacksMainInput" : "refpacksDetailInput");
      if (inp) {
        inp.addEventListener("change", async () => {
          const file = inp.files?.[0];
          inp.value = "";
          if (file) await _handleRefPackTabFile(slot, file);
        });
      }
      const dz = vmGetEl(slot === "main" ? "refpacksMainDrop" : "refpacksDetailDrop");
      if (dz) {
        dz.addEventListener("click", (ev) => {
          if (ev.target && ev.target.closest(".btn-remove-frame")) return;
          window._vmPickRefPackTabImage(slot);
        });
        dz.addEventListener("dragover", (ev) => {
          ev.preventDefault();
          dz.classList.add("dragover");
        });
        dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
        dz.addEventListener("drop", async (ev) => {
          ev.preventDefault();
          dz.classList.remove("dragover");
          const file = ev.dataTransfer?.files?.[0];
          if (file) await _handleRefPackTabFile(slot, file);
        });
      }
    });
  }

  async function _handleRefPackTabFile(slot, file) {
    if (!file || !String(file.type || "").startsWith("image/")) {
      showToast(currentLang === "de" ? "Bitte eine gültige Bilddatei wählen." : "Please select a valid image file.", "warning", 4000, { center: true });
      return;
    }
    try {
      const url = await uploadImageFile(file);
      if (slot === "main") {
        _refPackManagerState.mainUrl = url;
        _refPackManagerState.mainName = file.name || "image.png";
      } else {
        _refPackManagerState.detailUrl = url;
        _refPackManagerState.detailName = file.name || "closeup.png";
      }
      renderRefPacksManagerTab();
    } catch (err) {
      showToast(String(err || "Upload fehlgeschlagen"), "error", 5000, { center: true });
    }
  }

  window._vmPickRefPackTabImage = function (slot) {
    const inp = vmGetEl(slot === "main" ? "refpacksMainInput" : "refpacksDetailInput");
    if (inp) inp.click();
  };

  window._vmClearRefPackTabImage = function (slot) {
    if (slot === "main") {
      _refPackManagerState.mainUrl = "";
      _refPackManagerState.mainName = "";
    } else {
      _refPackManagerState.detailUrl = "";
      _refPackManagerState.detailName = "";
    }
    renderRefPacksManagerTab();
  };

  window._vmOpenRefPacksTabWithFrame = function (target) {
    const targetState = _getRefPackTargetState(target);
    if (targetState?.first_frame) {
      _refPackManagerState.mainUrl = targetState.first_frame;
      _refPackManagerState.mainName = currentLang === "de" ? `Startbild (${target})` : `Start frame (${target})`;
    }
    const tabBtn = document.querySelector('#vm_tabs button[data-tab="refpacks"]');
    if (tabBtn) tabBtn.click();
    renderRefPacksManagerTab();
  };

  window._vmOpenRefPackPreview = function (fname, previewUrl) {
    if (!previewUrl) return;
    const existing = document.getElementById("vm_refpackLightbox");
    if (existing) existing.remove();
    const wrap = document.createElement("div");
    wrap.id = "vm_refpackLightbox";
    wrap.className = "refpack-lightbox-backdrop";
    wrap.innerHTML = `
      <div class="refpack-lightbox-card" onclick="event.stopPropagation()">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:12px;">
          <span style="font-family:Consolas, monospace; font-size:12px; color:var(--text);">${escapeHtml(fname || "")}</span>
          <div style="display:flex; align-items:center; gap:6px; flex-shrink:0;">
            <button type="button" class="btn-mini" id="vm_refpackLightboxRegen" title="${currentLang === "de" ? "Vorschau über ComfyUI neu erzeugen" : "Regenerate preview via ComfyUI"}">↺ ${currentLang === "de" ? "Neu erzeugen" : "Regenerate"}</button>
            <button type="button" class="btn-mini" id="vm_refpackLightboxClose">✕</button>
          </div>
        </div>
        <img id="vm_refpackLightboxImg" src="${escapeHtml(previewUrl)}" alt="${escapeHtml(fname || "")}">
      </div>
    `;
    const close = () => {
      document.removeEventListener("keydown", onKey);
      wrap.remove();
    };
    const onKey = (ev) => {
      if (ev.key === "Escape") close();
    };
    wrap.addEventListener("click", close);
    wrap.querySelector("#vm_refpackLightboxClose").addEventListener("click", close);
    const regenBtn = wrap.querySelector("#vm_refpackLightboxRegen");
    if (regenBtn && fname) {
      regenBtn.addEventListener("click", async () => {
        regenBtn.disabled = true;
        const ok = await window._vmGenerateRefPackPreview(fname);
        regenBtn.disabled = false;
        if (ok) {
          const imgEl = wrap.querySelector("#vm_refpackLightboxImg");
          if (imgEl) {
            imgEl.src = `/api/video/refpacks/preview?filename=${encodeURIComponent(fname)}&v=${Date.now()}`;
          }
        }
      });
    }
    document.addEventListener("keydown", onKey);
    document.body.appendChild(wrap);
  };

  window._vmGenerateRefPackPreview = async function (fname) {
    const clean = String(fname || "").trim();
    if (!clean) return false;
    showToast(
      currentLang === "de"
        ? `Erzeuge Vorschau für '${clean}' via ComfyUI …`
        : `Generating preview for '${clean}' via ComfyUI …`,
      "info",
      4000,
      { center: true }
    );
    try {
      const res = await fetch("/api/video/refpacks/preview/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: clean }),
      });
      const data = await res.json();
      if (data.ok) {
        showToast(
          currentLang === "de" ? `Vorschau gespeichert: ${clean}` : `Preview saved: ${clean}`,
          "success",
          4000,
          { center: true }
        );
        await refreshRefPacksCatalog();
        return true;
      } else {
        showToast(
          data.error || (currentLang === "de" ? "Vorschau konnte nicht erzeugt werden." : "Failed to generate preview."),
          "error",
          6000,
          { center: true }
        );
        return false;
      }
    } catch (err) {
      showToast(String(err), "error", 6000, { center: true });
      return false;
    }
  };

  window._vmGenerateMissingRefPackPreviews = async function () {
    const previewsMap = _refPacksCatalog.previews || {};
    const missing = (_refPacksCatalog.refpacks || []).filter((fn) => !previewsMap[fn]);
    if (!missing.length) return;
    showToast(
      currentLang === "de"
        ? `Erzeuge ${missing.length} fehlende Vorschau(en) via ComfyUI …`
        : `Generating ${missing.length} missing preview(s) via ComfyUI …`,
      "info",
      5000,
      { center: true }
    );
    try {
      const res = await fetch("/api/video/refpacks/preview/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filenames: missing }),
      });
      const data = await res.json();
      const okCount = Array.isArray(data.generated) ? data.generated.length : 0;
      const failCount = Array.isArray(data.failed) ? data.failed.length : 0;
      if (okCount > 0) {
        showToast(
          currentLang === "de"
            ? `${okCount} Vorschau(en) erzeugt${failCount > 0 ? `, ${failCount} fehlgeschlagen` : ""}.`
            : `Generated ${okCount} preview(s)${failCount > 0 ? `, ${failCount} failed` : ""}.`,
          failCount > 0 ? "info" : "success",
          5500,
          { center: true }
        );
        await refreshRefPacksCatalog();
      } else {
        showToast(
          data.error || (currentLang === "de" ? "Keine Vorschauen konnten erzeugt werden." : "Failed to generate previews."),
          "error",
          6000,
          { center: true }
        );
      }
    } catch (err) {
      showToast(String(err), "error", 6000, { center: true });
    }
  };

  window._vmRenameRefPackByName = async function (fname) {
    const clean = String(fname || "").trim();
    if (!clean) return;
    const baseStem = clean.split("/").pop().replace(/\.safetensors$/i, "");
    const entered = window.prompt(
      currentLang === "de"
        ? `Neuen Namen für '${clean}' eingeben (ohne .safetensors):`
        : `Enter a new name for '${clean}' (without .safetensors):`,
      baseStem
    );
    if (entered === null) return;
    const trimmed = entered.trim();
    if (!trimmed || trimmed === baseStem) return;
    try {
      const res = await fetch("/api/video/refpacks/rename", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: clean, new_name: trimmed }),
      });
      const data = await res.json();
      if (data.ok && data.filename) {
        const nextName = data.filename;
        let updatedCount = 0;
        ["quick", "long", "storyboard"].forEach((t) => {
          const st = _getRefPackTargetState(t);
          if (Array.isArray(st.refpacks)) {
            st.refpacks.forEach((item) => {
              if (item && item.filename === clean) {
                item.filename = nextName;
                updatedCount++;
              }
            });
          }
        });
        if (Array.isArray(state.scenes)) {
          state.scenes.forEach((sc) => {
            if (sc && Array.isArray(sc.refpacks)) {
              sc.refpacks.forEach((item) => {
                if (item && item.filename === clean) {
                  item.filename = nextName;
                  updatedCount++;
                }
              });
            }
          });
        }
        saveUiState();
        const extra = updatedCount > 0
          ? (currentLang === "de" ? ` (${updatedCount} aktive Referenz(en) aktualisiert)` : ` (${updatedCount} active reference(s) updated)`)
          : "";
        showToast(
          currentLang === "de"
            ? `RefPack umbenannt: ${clean} → ${nextName}${extra}`
            : `RefPack renamed: ${clean} → ${nextName}${extra}`,
          "success",
          5000,
          { center: true }
        );
        await refreshRefPacksCatalog();
      } else {
        showToast(data.error || (currentLang === "de" ? "RefPack konnte nicht umbenannt werden." : "Failed to rename RefPack."), "error", 5500, { center: true });
      }
    } catch (err) {
      showToast(String(err), "error", 5500, { center: true });
    }
  };

  window._vmDeleteRefPackByName = async function (fname) {
    const clean = String(fname || "").trim();
    if (!clean) return;
    const confirmed = await showConfirm({
      title: currentLang === "de" ? "RefPack löschen" : "Delete RefPack",
      message: currentLang === "de"
        ? `RefPack '${clean}' wirklich dauerhaft von der Festplatte löschen?`
        : `Permanently delete RefPack '${clean}' from disk?`,
      confirmText: currentLang === "de" ? "Löschen" : "Delete",
      cancelText: currentLang === "de" ? "Abbrechen" : "Cancel",
      danger: true,
      icon: "🗑️",
    });
    if (!confirmed) return;
    try {
      const res = await fetch("/api/video/refpacks/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: clean }),
      });
      const data = await res.json();
      if (data.ok) {
        ["quick", "long", "storyboard"].forEach((t) => {
          const st = _getRefPackTargetState(t);
          if (Array.isArray(st.refpacks)) {
            st.refpacks = st.refpacks.filter((item) => item.filename !== clean);
          }
        });
        saveUiState();
        showToast(currentLang === "de" ? `RefPack gelöscht: ${clean}` : `RefPack deleted: ${clean}`, "success", 4500, { center: true });
        await refreshRefPacksCatalog();
      } else {
        showToast(data.error || (currentLang === "de" ? "RefPack konnte nicht gelöscht werden." : "Failed to delete RefPack."), "error", 5500, { center: true });
      }
    } catch (err) {
      showToast(String(err), "error", 5500, { center: true });
    }
  };

  window._vmToggleRefPackGroup = function (groupKey) {
    const collapsed = _getCollapsedRefPackGroups();
    if (collapsed.has(groupKey)) collapsed.delete(groupKey);
    else collapsed.add(groupKey);
    _saveCollapsedRefPackGroups(collapsed);
    renderRefPacksManagerTab();
  };

  window._vmCreateRefPackGroup = async function () {
    const entered = window.prompt(
      currentLang === "de"
        ? "Name der neuen Gruppe (z. B. Runa Realistisch, Runa Woodcut):"
        : "Name of the new group (e.g. Runa Realistic, Runa Woodcut):",
      ""
    );
    if (entered === null) return;
    const name = entered.trim();
    if (!name) return;
    try {
      const res = await fetch("/api/video/refpacks/groups/create", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      const data = await res.json();
      if (data.ok) {
        _refPacksCatalog.groups = Array.isArray(data.groups) ? data.groups : _refPacksCatalog.groups;
        _refPacksCatalog.group_assignments = data.group_assignments && typeof data.group_assignments === "object"
          ? data.group_assignments : _refPacksCatalog.group_assignments;
        showToast(
          currentLang === "de" ? `Gruppe erstellt: ${name}` : `Group created: ${name}`,
          "success",
          3500,
          { center: true }
        );
        renderRefPacksManagerTab();
        renderRefPacksPanel("quick");
        renderRefPacksPanel("long");
        renderRefPacksPanel("storyboard");
      } else {
        showToast(data.error || (currentLang === "de" ? "Gruppe konnte nicht erstellt werden." : "Failed to create group."), "error", 5000, { center: true });
      }
    } catch (err) {
      showToast(String(err), "error", 5000, { center: true });
    }
  };

  window._vmRenameRefPackGroup = async function (oldName) {
    const cleanOld = String(oldName || "").trim();
    if (!cleanOld) return;
    const entered = window.prompt(
      currentLang === "de"
        ? `Neuen Namen für Gruppe '${cleanOld}' eingeben:`
        : `Enter a new name for group '${cleanOld}':`,
      cleanOld
    );
    if (entered === null) return;
    const newName = entered.trim();
    if (!newName || newName === cleanOld) return;
    try {
      const res = await fetch("/api/video/refpacks/groups/rename", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ old_name: cleanOld, new_name: newName }),
      });
      const data = await res.json();
      if (data.ok) {
        const collapsed = _getCollapsedRefPackGroups();
        if (collapsed.has(cleanOld)) {
          collapsed.delete(cleanOld);
          collapsed.add(newName);
          _saveCollapsedRefPackGroups(collapsed);
        }
        if (_refPackManagerState.group === cleanOld) _refPackManagerState.group = newName;
        _refPacksCatalog.groups = Array.isArray(data.groups) ? data.groups : _refPacksCatalog.groups;
        _refPacksCatalog.group_assignments = data.group_assignments && typeof data.group_assignments === "object"
          ? data.group_assignments : _refPacksCatalog.group_assignments;
        showToast(
          currentLang === "de" ? `Gruppe umbenannt: ${cleanOld} → ${newName}` : `Group renamed: ${cleanOld} → ${newName}`,
          "success",
          3500,
          { center: true }
        );
        renderRefPacksManagerTab();
        renderRefPacksPanel("quick");
        renderRefPacksPanel("long");
        renderRefPacksPanel("storyboard");
      } else {
        showToast(data.error || (currentLang === "de" ? "Gruppe konnte nicht umbenannt werden." : "Failed to rename group."), "error", 5000, { center: true });
      }
    } catch (err) {
      showToast(String(err), "error", 5000, { center: true });
    }
  };

  window._vmDeleteRefPackGroup = async function (groupName) {
    const clean = String(groupName || "").trim();
    if (!clean) return;
    const confirmed = await showConfirm({
      title: currentLang === "de" ? "Gruppe entfernen" : "Delete Group",
      message: currentLang === "de"
        ? `Gruppe '${clean}' entfernen? Die RefPacks selbst bleiben erhalten und landen unter 'Ohne Gruppe'.`
        : `Delete group '${clean}'? The RefPacks themselves are kept and moved to 'Ungrouped'.`,
      confirmText: currentLang === "de" ? "Entfernen" : "Delete",
      cancelText: currentLang === "de" ? "Abbrechen" : "Cancel",
      danger: true,
      icon: "🗑️",
    });
    if (!confirmed) return;
    try {
      const res = await fetch("/api/video/refpacks/groups/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: clean }),
      });
      const data = await res.json();
      if (data.ok) {
        const collapsed = _getCollapsedRefPackGroups();
        if (collapsed.delete(clean)) _saveCollapsedRefPackGroups(collapsed);
        if (_refPackManagerState.group === clean) _refPackManagerState.group = "";
        _refPacksCatalog.groups = Array.isArray(data.groups) ? data.groups : _refPacksCatalog.groups;
        _refPacksCatalog.group_assignments = data.group_assignments && typeof data.group_assignments === "object"
          ? data.group_assignments : _refPacksCatalog.group_assignments;
        showToast(
          currentLang === "de" ? `Gruppe entfernt: ${clean}` : `Group removed: ${clean}`,
          "success",
          3500,
          { center: true }
        );
        renderRefPacksManagerTab();
        renderRefPacksPanel("quick");
        renderRefPacksPanel("long");
        renderRefPacksPanel("storyboard");
      } else {
        showToast(data.error || (currentLang === "de" ? "Gruppe konnte nicht entfernt werden." : "Failed to remove group."), "error", 5000, { center: true });
      }
    } catch (err) {
      showToast(String(err), "error", 5000, { center: true });
    }
  };

  window._vmAssignRefPackGroup = async function (fname, groupName) {
    const cleanFile = String(fname || "").trim();
    const cleanGroup = String(groupName || "").trim();
    if (!cleanFile) return;
    try {
      const res = await fetch("/api/video/refpacks/groups/assign", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: cleanFile, group: cleanGroup }),
      });
      const data = await res.json();
      if (data.ok) {
        _refPacksCatalog.groups = Array.isArray(data.groups) ? data.groups : _refPacksCatalog.groups;
        _refPacksCatalog.group_assignments = data.group_assignments && typeof data.group_assignments === "object"
          ? data.group_assignments : _refPacksCatalog.group_assignments;
        renderRefPacksManagerTab();
        renderRefPacksPanel("quick");
        renderRefPacksPanel("long");
        renderRefPacksPanel("storyboard");
      } else {
        showToast(data.error || (currentLang === "de" ? "Zuordnung fehlgeschlagen." : "Failed to assign group."), "error", 5000, { center: true });
        renderRefPacksManagerTab();
      }
    } catch (err) {
      showToast(String(err), "error", 5000, { center: true });
      renderRefPacksManagerTab();
    }
  };

  window._vmCreateRefPackStandalone = async function () {
    const imgUrl = _refPackManagerState.mainUrl;
    if (!imgUrl) {
      showToast(currentLang === "de" ? "Bitte zuerst ein Hauptbild auswählen oder ablegen." : "Please select or drop a main image first.", "warning", 4500, { center: true });
      return;
    }
    const mp = parseFloat(_refPackManagerState.mp) || 1.0;
    const images = [imgUrl];
    if (_refPackManagerState.detailUrl) images.push(_refPackManagerState.detailUrl);
    const name = (_refPackManagerState.name || "").trim() || `refpack_${Date.now()}`;
    const group = (_refPackManagerState.group || "").trim();
    showToast(
      currentLang === "de"
        ? `Erstelle RefPack '${name}' (${mp} MP${images.length > 1 ? `, ${images.length} Bilder` : ""})...`
        : `Encoding RefPack '${name}' (${mp} MP${images.length > 1 ? `, ${images.length} images` : ""})...`,
      "info",
      0,
      { center: true, group: "refpack-status" }
    );
    try {
      const res = await fetch("/api/video/refpacks/create", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, image: imgUrl, images, reference_megapixels: mp, overwrite: !!_refPackManagerState.overwrite, group }),
      });
      const data = await res.json();
      if (data.ok && data.filename) {
        showToast(currentLang === "de" ? `RefPack gespeichert: ${data.filename}` : `RefPack saved: ${data.filename}`, "success", 4000, { center: true, group: "refpack-status" });
        _refPackManagerState.name = "";
        await refreshRefPacksCatalog();
      } else {
        showToast(data.error || "RefPack-Erstellung fehlgeschlagen", "error", 5500, { center: true, group: "refpack-status" });
      }
    } catch (err) {
      showToast(String(err), "error", 5500, { center: true, group: "refpack-status" });
    }
  };

  function renderRefPacksPanel(target) {
    const body = vmGetEl(_getRefPackElId(target, "RefPacksBody"));
    const badge = vmGetEl(_getRefPackElId(target, "RefPacksCountBadge"));
    if (!body) return;

    const targetState = _getRefPackTargetState(target);
    if (!Array.isArray(targetState.refpacks)) targetState.refpacks = [];
    const activeList = targetState.refpacks;
    renderRefPackPromptChips(target, activeList);
    if (target === "storyboard") renderSceneRefPackChips();

    if (badge) {
      badge.textContent = activeList.length > 0
        ? (currentLang === "de" ? `${activeList.length} aktiv` : `${activeList.length} active`)
        : (currentLang === "de" ? "inaktiv" : "inactive");
    }

    if (!_refPacksCatalog.loaded) {
      body.innerHTML = `<div style="font-size:11px; color:var(--mute);">${currentLang === "de" ? "Prüfe RefPacks-Status..." : "Checking RefPacks status..."}</div>`;
      return;
    }

    if (!_refPacksCatalog.installed) {
      body.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
          <span style="font-size:11px; color:var(--mute);">
            ${currentLang === "de"
              ? "Optional: Installiere <b>BExplains RefPacks</b> &amp; <b>BExplains MiniMax H3 RefPacks</b> im Tab <i>Models &amp; Status → Extensions</i>."
              : "Optional: Install <b>BExplains RefPacks</b> &amp; <b>BExplains MiniMax H3 RefPacks</b> in <i>Models &amp; Status → Extensions</i>."}
          </span>
          <button type="button" class="btn-mini" onclick="window._vmRefreshRefPacks()">↻ ${currentLang === "de" ? "Prüfen" : "Refresh"}</button>
        </div>
      `;
      return;
    }

    let packOptions = `<option value="">${currentLang === "de" ? "(Noch keine RefPacks)" : "(No RefPacks yet)"}</option>`;
    if (_refPacksCatalog.refpacks.length > 0) {
      const groups = Array.isArray(_refPacksCatalog.groups) ? _refPacksCatalog.groups : [];
      const assignments = _refPacksCatalog.group_assignments && typeof _refPacksCatalog.group_assignments === "object"
        ? _refPacksCatalog.group_assignments
        : {};
      if (groups.length > 0) {
        const grouped = new Map();
        groups.forEach((g) => grouped.set(g, []));
        const ungrouped = [];
        _refPacksCatalog.refpacks.forEach((p) => {
          const g = assignments[p];
          if (g && grouped.has(g)) grouped.get(g).push(p);
          else ungrouped.push(p);
        });
        const optgroups = [];
        groups.forEach((g) => {
          const list = grouped.get(g) || [];
          if (list.length > 0) {
            optgroups.push(`<optgroup label="${escapeHtml(g)}">${list.map((p) => `<option value="${escapeHtml(p)}">${escapeHtml(p)}</option>`).join("")}</optgroup>`);
          }
        });
        if (ungrouped.length > 0) {
          const lbl = currentLang === "de" ? "Ohne Gruppe" : "Ungrouped";
          optgroups.push(`<optgroup label="${escapeHtml(lbl)}">${ungrouped.map((p) => `<option value="${escapeHtml(p)}">${escapeHtml(p)}</option>`).join("")}</optgroup>`);
        }
        packOptions = optgroups.join("");
      } else {
        packOptions = _refPacksCatalog.refpacks.map((p) => `<option value="${escapeHtml(p)}">${escapeHtml(p)}</option>`).join("");
      }
    }

    const supportsPic = _refPacksSupportsPicture();
    const roleOptions = REFPACK_ROLES
      .filter(r => r.id !== "picture" || supportsPic)
      .map(r => {
        const label = (r.id === "reference" && !supportsPic)
          ? "Reference (<Picture n>)"
          : (currentLang === "de" ? r.labelDe : r.labelEn);
        return `<option value="${r.id}">${escapeHtml(label)}</option>`;
      }).join("");

    const activeHtml = activeList.length > 0
      ? activeList.map((item, idx) => `
          <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(255,255,255,0.03); border:1px solid var(--line); border-radius:6px; padding:5px 8px; margin-top:6px; font-size:11px;">
            <div>
              <span style="background:rgba(99,102,241,0.18); color:var(--accent); padding:1px 6px; border-radius:4px; font-weight:600; margin-right:6px;">${escapeHtml(item.role)}</span>
              <span style="color:var(--text); font-family:Consolas, monospace;">${escapeHtml(item.filename)}</span>
            </div>
            <button type="button" class="btn-mini" style="color:var(--danger);" onclick="window._vmRemoveRefPack('${target}', ${idx})" title="${currentLang === "de" ? "Zuweisung entfernen" : "Remove assignment"}">✕</button>
          </div>
        `).join("")
      : `<div style="font-size:11px; color:var(--mute); margin-top:6px;">${currentLang === "de" ? "Keine RefPacks aktiv — Standard-Workflow wird genutzt." : "No RefPacks active — using standard workflow."}</div>`;

    const pkVal = getH3PlatoKey().toLowerCase();
    const visionHintHtml = (pkVal && !pkVal.includes("vision"))
      ? `<div style="margin-top:8px; padding:6px 8px; border-radius:6px; background:rgba(245,158,11,0.10); border:1px solid rgba(245,158,11,0.28); font-size:11px; color:#fcd34d; line-height:1.35;">${
          currentLang === "de"
            ? "💡 Hinweis: Für Multi-Ref / RefPacks sorgt ein vision-fähiger Plato's Key (z. B. <b>pk_lora_vision</b> v0.4.0+) oder der native <b>Qwen3-VL-32B</b>-Encoder für noch bessere Identitätstreue."
            : "💡 Tip: For Multi-Ref / RefPacks, a vision-enabled Plato's Key (e.g. <b>pk_lora_vision</b> v0.4.0+) or the native <b>Qwen3-VL-32B</b> encoder improves identity consistency."
        }</div>`
      : "";

    body.innerHTML = `
      <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
        <select id="vm_${target}RefPackSelect" style="flex:2; min-width:150px; font-size:11px; padding:5px 8px;">${packOptions}</select>
        <select id="vm_${target}RefPackRole" style="flex:1; min-width:130px; font-size:11px; padding:5px 8px;">${roleOptions}</select>
        <button type="button" class="btn-mini" onclick="window._vmAddRefPack('${target}')">+ ${currentLang === "de" ? "Hinzufügen" : "Add"}</button>
        <button type="button" class="btn-mini" onclick="window._vmRefreshRefPacks()" title="Refresh">↻</button>
        <button type="button" class="btn-mini" style="margin-left:auto;" onclick="window._vmOpenRefPacksTabWithFrame('${target}')" title="${currentLang === "de" ? "Im RefPacks-Tab verwalten oder neues RefPack erstellen" : "Manage or create RefPacks in the RefPacks tab"}">＋ ${currentLang === "de" ? "Verwalten" : "Manage"}</button>
      </div>
      ${activeHtml}
      ${visionHintHtml}
    `;
  }

  async function _handleRefPackDetailFile(target, file) {
    if (!file || !String(file.type || "").startsWith("image/")) {
      showToast(currentLang === "de" ? "Bitte eine gültige Bilddatei wählen." : "Please select a valid image file.", "warning", 4000, { center: true });
      return;
    }
    try {
      const url = await uploadImageFile(file);
      const createState = _getRefPackCreateState(target);
      createState.detailUrl = url;
      createState.detailName = file.name || "closeup.png";
      renderRefPacksPanel(target);
    } catch (err) {
      showToast(String(err || "Upload fehlgeschlagen"), "error", 5000, { center: true });
    }
  }

  window._vmPickRefPackDetailImage = function (target) {
    const inp = vmGetEl(_getRefPackElId(target, "RefPackDetailInput"));
    if (inp) inp.click();
  };

  window._vmClearRefPackDetailImage = function (target) {
    const createState = _getRefPackCreateState(target);
    createState.detailUrl = "";
    createState.detailName = "";
    renderRefPacksPanel(target);
  };

  window._vmRefreshRefPacks = refreshRefPacksCatalog;
  window._vmRenderRefPacksPanel = renderRefPacksPanel;

  ["quickRefPacksDetails", "longRefPacksDetails", "storyboardRefPacksDetails"].forEach((id) => {
    const det = vmGetEl(id);
    if (det) {
      det.addEventListener("toggle", () => {
        if (det.open && (!_refPacksCatalog.loaded || !_refPacksCatalog.installed || _refPacksCatalog.refpacks.length === 0)) {
          refreshRefPacksCatalog();
        }
      });
    }
  });

  window._vmAddRefPack = function (target) {
    const sel = vmGetEl(_getRefPackElId(target, "RefPackSelect"));
    const roleSel = vmGetEl(_getRefPackElId(target, "RefPackRole"));
    const fname = sel?.value?.trim();
    if (!fname) {
      showToast(currentLang === "de" ? "Bitte zuerst ein RefPack erstellen oder auswählen." : "Please create or select a RefPack first.", "warning", 4500, { center: true });
      return;
    }
    const role = roleSel?.value || "character";
    const targetState = _getRefPackTargetState(target);
    if (!Array.isArray(targetState.refpacks)) targetState.refpacks = [];
    targetState.refpacks.push({ filename: fname, role });
    saveUiState();
    renderRefPacksPanel(target);
  };

  window._vmRemoveRefPack = function (target, idx) {
    const targetState = _getRefPackTargetState(target);
    if (Array.isArray(targetState.refpacks)) {
      targetState.refpacks.splice(idx, 1);
      saveUiState();
      renderRefPacksPanel(target);
    }
  };

  window._vmDeleteRefPack = async function (target) {
    const sel = vmGetEl(_getRefPackElId(target, "RefPackSelect"));
    const fname = sel?.value?.trim();
    if (!fname) {
      showToast(currentLang === "de" ? "Bitte zuerst ein RefPack auswählen." : "Please select a RefPack first.", "warning", 4500, { center: true });
      return;
    }
    const confirmed = await showConfirm({
      title: currentLang === "de" ? "RefPack löschen" : "Delete RefPack",
      message: currentLang === "de"
        ? `RefPack '${fname}' wirklich dauerhaft von der Festplatte löschen?`
        : `Permanently delete RefPack '${fname}' from disk?`,
      confirmText: currentLang === "de" ? "Löschen" : "Delete",
      cancelText: currentLang === "de" ? "Abbrechen" : "Cancel",
      danger: true,
      icon: "🗑️",
    });
    if (!confirmed) return;
    try {
      const res = await fetch("/api/video/refpacks/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: fname }),
      });
      const data = await res.json();
      if (data.ok) {
        ["quick", "long", "storyboard"].forEach((t) => {
          const st = _getRefPackTargetState(t);
          if (Array.isArray(st.refpacks)) {
            st.refpacks = st.refpacks.filter((item) => item.filename !== fname);
          }
        });
        saveUiState();
        showToast(currentLang === "de" ? `RefPack gelöscht: ${fname}` : `RefPack deleted: ${fname}`, "success", 4500, { center: true });
        await refreshRefPacksCatalog();
      } else {
        showToast(data.error || (currentLang === "de" ? "RefPack konnte nicht gelöscht werden." : "Failed to delete RefPack."), "error", 5500, { center: true });
      }
    } catch (err) {
      showToast(String(err), "error", 5500, { center: true });
    }
  };

  window._vmCreateRefPackFromFrame = async function (target) {
    const targetState = _getRefPackTargetState(target);
    const imgUrl = targetState.first_frame;
    if (!imgUrl) {
      showToast(currentLang === "de" ? "Bitte zuerst ein Startbild ablegen oder hochladen." : "Please drop or upload a Start Frame first.", "warning", 4500, { center: true });
      return;
    }
    const createState = _getRefPackCreateState(target);
    const mpSel = vmGetEl(_getRefPackElId(target, "RefPackMp"));
    const mp = parseFloat(mpSel?.value ?? createState.mp) || 1.0;
    createState.mp = mp;
    const images = [imgUrl];
    if (createState.detailUrl) images.push(createState.detailUrl);
    const nameInput = vmGetEl(_getRefPackElId(target, "NewRefPackName"));
    const name = (nameInput?.value || "").trim() || `refpack_${Date.now()}`;
    showToast(
      currentLang === "de"
        ? `Erstelle RefPack '${name}' (${mp} MP${images.length > 1 ? `, ${images.length} Bilder` : ""})...`
        : `Encoding RefPack '${name}' (${mp} MP${images.length > 1 ? `, ${images.length} images` : ""})...`,
      "info",
      0,
      { center: true, group: "refpack-status" }
    );
    try {
      const res = await fetch("/api/video/refpacks/create", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, image: imgUrl, images, reference_megapixels: mp, overwrite: false }),
      });
      const data = await res.json();
      if (data.ok && data.filename) {
        showToast(currentLang === "de" ? `RefPack gespeichert: ${data.filename}` : `RefPack saved: ${data.filename}`, "success", 4000, { center: true, group: "refpack-status" });
        if (nameInput) nameInput.value = "";
        await refreshRefPacksCatalog();
        const sel = vmGetEl(_getRefPackElId(target, "RefPackSelect"));
        if (sel && Array.from(sel.options).some((o) => o.value === data.filename)) {
          sel.value = data.filename;
        }
      } else {
        showToast(data.error || "RefPack-Erstellung fehlgeschlagen", "error", 5500, { center: true, group: "refpack-status" });
      }
    } catch (err) {
      showToast(String(err), "error", 5500, { center: true, group: "refpack-status" });
    }
  };

  function syncImageModeHints(target) {
    const isLong = target === "long";
    const sel = vmGetEl(isLong ? "longImageMode" : "quickImageMode");
    const hint = vmGetEl(isLong ? "longImageModeHint" : "quickImageModeHint");
    const mode = (sel?.value || (isLong ? state.longClip.image_mode : state.quickClip.image_mode) || "first_frame");
    if (isLong) state.longClip.image_mode = mode === "reference" ? "reference" : "first_frame";
    else state.quickClip.image_mode = mode === "reference" ? "reference" : "first_frame";
    if (hint) {
      hint.textContent = mode === "reference"
        ? t("quickFramesRefHint")
        : t(isLong ? "longFramesHint" : "quickFramesHint");
    }
  }
  ["quick", "long"].forEach((target) => {
    const sel = vmGetEl(target === "long" ? "longImageMode" : "quickImageMode");
    if (sel) {
      sel.addEventListener("change", () => {
        syncImageModeHints(target);
        saveUiState();
      });
    }
  });
  syncImageModeHints("quick");
  syncImageModeHints("long");

  window.addEventListener("studio-module-changed", (ev) => {
    if (ev?.detail?.module === "video") {
      initVideoModuleOnce();
      syncStudioLang();
      refreshRefPacksCatalog();
      refreshVmPlatoKeys();
    }
  });

  if (vmGetEl("selPlatoKey")) {
    vmGetEl("selPlatoKey").addEventListener("change", () => {
      vmGetEl("selPlatoKey").dataset.pendingValue = vmGetEl("selPlatoKey").value;
      updateVmPlatoKeyBadge();
      if (typeof renderRefPacksPanel === "function") {
        renderRefPacksPanel("quick");
        renderRefPacksPanel("long");
        renderRefPacksPanel("storyboard");
      }
    });
  }
  if (vmGetEl("btnInstallPlatoH3")) {
    vmGetEl("btnInstallPlatoH3").addEventListener("click", () => {
      document.getElementById("btnInstallH3Node")?.click();
    });
  }
  if (vmGetEl("btnPlatoKeySettings")) {
    vmGetEl("btnPlatoKeySettings").addEventListener("click", () => {
      if (typeof window.openModelsManager === "function") {
        window.openModelsManager("video", "plato");
      } else {
        document.getElementById("btnOpenPlatoKeySettings")?.click();
      }
    });
  }
  window.addEventListener("plato-keys-updated", (ev) => {
    applyVmPlatoKeysData(ev?.detail);
  });
  refreshVmPlatoKeys();

  // --- OBVPM Timeline Bar (Seamless Latent-Chained Storyboard) ---
  function updateObvpmLastRenderPill(sec, formatted, projectName, modeLabel = "") {
    const pill = vmGetEl("obvpmLastRenderBadge");
    if (!pill) return;
    const de = currentLang !== "en";
    const text = (formatted || "").trim() || (sec > 0 ? formatDurationReadable(sec) : "");
    if (!text) {
      pill.style.display = "none";
      pill.textContent = "";
      pill.title = "";
      return;
    }
    const modeSuffix = modeLabel ? ` · ${modeLabel}` : "";
    pill.style.display = "inline-flex";
    pill.textContent = de ? `⏱️ Letzter Render: ${text}${modeSuffix}` : `⏱️ Last render: ${text}${modeSuffix}`;
    pill.title = projectName
      ? (de ? `Effektive Renderzeit für Projekt „${projectName}“` : `Effective render time for project "${projectName}"`)
      : (de ? "Effektive Dauer des letzten abgeschlossenen Renderings" : "Effective duration of the last completed render");
    try {
      localStorage.setItem("tavideomaker.lastRenderInfo", JSON.stringify({
        sec: Number(sec) || 0,
        formatted: text,
        project: projectName || "",
        mode: modeLabel || "",
      }));
    } catch (_) {}
  }
  window._vmSetLastRenderPill = updateObvpmLastRenderPill;

  function loadSavedLastRenderPill() {
    try {
      const raw = localStorage.getItem("tavideomaker.lastRenderInfo");
      if (!raw) return;
      const info = JSON.parse(raw);
      if (info && (info.formatted || info.sec > 0)) {
        updateObvpmLastRenderPill(info.sec, info.formatted, info.project || "", info.mode || "");
      }
    } catch (_) {}
  }

  async function refreshObvpmStatus() {
    const badge = vmGetEl("obvpmStatusBadge");
    const openBtn = vmGetEl("btnObvpmOpenNodes");
    const restartBanner = vmGetEl("obvpmRestartBanner");
    const conflictBox = vmGetEl("obvpmConflictBox");
    const projSel = vmGetEl("obvpmProjectSelect");
    const de = currentLang !== "en";
    try {
      const r = await fetch("/api/video/obvpm/status");
      if (!r.ok) return;
      const d = await r.json();
      const obvpmOn = Boolean(vmGetEl("chkObvpmEnabled")?.checked);
      const sc = d.session_conflict || {};
      const restartReq = Boolean(obvpmOn && d.comfy_online && sc.restart_required);
      if (typeof window.setComfyRestartNeeded === "function") {
        window.setComfyRestartNeeded(restartReq, "video_obvpm");
      }
      if (restartBanner) {
        if (restartReq) {
          const nodesStr = Array.isArray(sc.matched_nodes) && sc.matched_nodes.length
            ? sc.matched_nodes.join(", ")
            : "ComfyUI_MiniMax_H3_Extender";
          restartBanner.style.display = "flex";
          restartBanner.innerHTML = de
            ? `<span class="obvpm-restart-dot"></span><span><strong>ComfyUI bitte neu starten:</strong> In dieser laufenden Session lief bereits ein tritant-Extender-Workflow (<code>${escapeHtml(nodesStr)}</code>). Mischen mit OBVPM Timeline kann Fehler oder kaputte Übergänge verursachen.</span>`
            : `<span class="obvpm-restart-dot"></span><span><strong>Please restart ComfyUI:</strong> A tritant extender workflow (<code>${escapeHtml(nodesStr)}</code>) already ran in this session. Mixing it with OBVPM Timeline may cause errors or broken joins.</span>`;
        } else {
          restartBanner.style.display = "none";
          restartBanner.innerHTML = "";
        }
      }
      const desmearBadge = vmGetEl("h3TemporalDesmearBadge");
      const desmearChk = vmGetEl("chkH3TemporalDesmear");
      const desmearLbl = vmGetEl("lblH3TemporalDesmear");
      const desmearReady = !!d.has_temporal_upscaler;
      if (desmearChk) {
        desmearChk.disabled = !desmearReady;
        if (!desmearReady) desmearChk.checked = false;
      }
      if (desmearLbl) {
        desmearLbl.style.opacity = desmearReady ? "1" : "0.55";
        desmearLbl.style.cursor = desmearReady ? "" : "not-allowed";
        desmearLbl.title = desmearReady
          ? (de
            ? "Optional (HyRo34 Minimax-H3-Temporal-Latent-Upscaler): Reduziert Motion Blur & Ghosting bei schnellen Bewegungen. Für ruhige/Lipsync-Clips auslassen."
            : "Optional (HyRo34 Minimax-H3-Temporal-Latent-Upscaler): Reduces motion blur & ghosting on fast motion. Leave off for calm/lipsync clips.")
          : (de
            ? "Node fehlt — unter Models / Nodes per Klick installierbar (Minimax-H3-Temporal-Latent-Upscaler)."
            : "Node missing — install with one click under Models / Nodes (Minimax-H3-Temporal-Latent-Upscaler).");
      }
      if (desmearBadge) {
        if (desmearReady) {
          desmearBadge.textContent = de ? "Bereit" : "Ready";
          desmearBadge.style.color = "#22c55e";
        } else {
          desmearBadge.textContent = de ? "Fehlt" : "Missing";
          desmearBadge.style.color = "var(--mute)";
        }
      }
      const turboSel = vmGetEl("selTurboMode");
      const pddOpt = turboSel ? turboSel.querySelector('option[value="pdd_acc"]') : null;
      const pddReady = Boolean(d.has_pdd_acc);
      const pddFiles = Array.isArray(d.pdd_acc_files) ? d.pdd_acc_files : [];
      const pddUsable = pddReady && pddFiles.length > 0;
      if (pddOpt) {
        pddOpt.disabled = !pddUsable;
        if (!pddUsable && turboSel && turboSel.value === "pdd_acc") {
          turboSel.value = "turbo";
        }
        if (!pddReady) {
          pddOpt.title = de
            ? "Node fehlt — unter Models / Nodes per Klick installierbar (ComfyUI-MiniMax-H3-PDD-Acc)."
            : "Node missing — install with one click under Models / Nodes (ComfyUI-MiniMax-H3-PDD-Acc).";
        } else if (pddUsable) {
          pddOpt.title = de
            ? `Offizielle Alibaba-PAI 8-Step PDD-Acc LoRA aktivieren (gefunden: ${pddFiles.join(", ")}). Ersetzt Standard-LoRA & Scheduler.`
            : `Enable official Alibaba-PAI 8-step PDD-Acc LoRA (found: ${pddFiles.join(", ")}). Replaces standard LoRA & scheduler.`;
        } else {
          pddOpt.title = de
            ? "Node bereit, aber keine Datei in ComfyUI/models/pdd_acc/ gefunden — deaktiviert, um stillen Fallback auf 20 Steps zu verhindern (Dateien unter Models → Video herunterladen)."
            : "Node ready, but no file found in ComfyUI/models/pdd_acc/ — disabled to prevent silent fallback to 20 steps (download weights under Models → Video).";
        }
      }
      if (badge) {
        if (!d.comfy_online) {
          badge.textContent = de ? "⚪ ComfyUI offline" : "⚪ ComfyUI offline";
          badge.style.color = "var(--mute)";
          if (openBtn) openBtn.style.display = "none";
        } else if (restartReq) {
          badge.textContent = de ? "🔴 ComfyUI-Neustart nötig" : "🔴 Restart ComfyUI";
          badge.style.color = "#ef4444";
          if (openBtn) openBtn.style.display = "none";
        } else if (d.ok) {
          badge.textContent = de ? "✅ Nodes bereit" : "✅ Nodes ready";
          badge.style.color = "#22c55e";
          if (openBtn) openBtn.style.display = "none";
        } else {
          const missList = Array.isArray(d.missing_packs) && d.missing_packs.length
            ? d.missing_packs
            : (d.missing_nodes || []);
          badge.textContent = de
            ? `⚠️ Fehlt: ${missList.slice(0, 2).join(", ")}`
            : `⚠️ Missing: ${missList.slice(0, 2).join(", ")}`;
          badge.style.color = "#f59e0b";
          if (openBtn) openBtn.style.display = "inline-flex";
        }
      }
      if (conflictBox) {
        if (!obvpmOn) {
          conflictBox.style.display = "none";
          conflictBox.innerHTML = "";
        } else {
        let dismissed = [];
        try {
          const raw = localStorage.getItem("tavideomaker.dismissedObvpmNotices");
          dismissed = raw ? JSON.parse(raw) : [];
          if (!Array.isArray(dismissed)) dismissed = [];
        } catch (_) {
          dismissed = [];
        }
        const rawList = Array.isArray(d.conflicts) ? d.conflicts : [];
        const visibleList = rawList.filter((c) => {
          if (c.severity === "error") return true;
          const key = String(c.folder || c.title || "").toLowerCase();
          return !dismissed.includes(key);
        });
        if (visibleList.length) {
          const hasError = visibleList.some((c) => c.severity === "error");
          conflictBox.style.display = "block";
          conflictBox.style.borderColor = hasError ? "rgba(239,68,68,0.45)" : "rgba(148,163,184,0.35)";
          conflictBox.style.background = hasError ? "rgba(239,68,68,0.08)" : "rgba(148,163,184,0.08)";
          conflictBox.innerHTML = visibleList.map((c) => {
            const isErr = c.severity === "error";
            const icon = isErr ? "⛔" : "ℹ️";
            const key = String(c.folder || c.title || "").toLowerCase();
            const dismissBtn = isErr
              ? ""
              : `<button type="button" class="obvpm-notice-dismiss" data-key="${escapeHtml(key)}" title="${de ? "Hinweis ausblenden" : "Dismiss notice"}" style="margin-left:auto; flex-shrink:0; border:1px solid var(--line); background:transparent; color:var(--mute); border-radius:4px; padding:1px 7px; font-size:11px; cursor:pointer;">${de ? "Ausblenden" : "Dismiss"}</button>`;
            return `<div style="display:flex; align-items:flex-start; gap:8px;"><span>${icon} <strong>${escapeHtml(c.title || c.folder)}:</strong> ${escapeHtml(c.message || "")}</span>${dismissBtn}</div>`;
          }).join("");
          conflictBox.querySelectorAll(".obvpm-notice-dismiss").forEach((btn) => {
            btn.addEventListener("click", () => {
              const key = btn.getAttribute("data-key") || "";
              if (key && !dismissed.includes(key)) {
                dismissed.push(key);
                try {
                  localStorage.setItem("tavideomaker.dismissedObvpmNotices", JSON.stringify(dismissed));
                } catch (_) {}
              }
              refreshObvpmStatus();
            });
          });
        } else {
          conflictBox.style.display = "none";
          conflictBox.innerHTML = "";
        }
        }
      }
      if (projSel) {
        const projects = Array.isArray(d.projects) ? d.projects : [];
        const prev = projSel.value;
        projSel.innerHTML = `<option value="">${de ? "Gespeicherte Projekte…" : "Saved projects…"}</option>` +
          projects.map((p) => {
            const n = Array.isArray(p.sequence) ? p.sequence.length : (p.completed_scenes || 0);
            const rSec = p.last_render_sec != null ? Number(p.last_render_sec) : "";
            const rFmt = p.last_render_formatted ? String(p.last_render_formatted) : "";
            return `<option value="${escapeHtml(p.project)}" data-done="${n}" data-render-sec="${escapeHtml(String(rSec))}" data-render-fmt="${escapeHtml(rFmt)}">${escapeHtml(p.project)} (${n} Clips)</option>`;
          }).join("");
        if (prev && projects.some((p) => p.project === prev)) projSel.value = prev;
        const activeName = (vmGetEl("obvpmProjectInput")?.value || projSel.value || "").trim();
        const activeProj = activeName ? projects.find((p) => p.project === activeName) : null;
        if (activeProj && (activeProj.last_render_formatted || activeProj.last_render_sec > 0)) {
          updateObvpmLastRenderPill(activeProj.last_render_sec, activeProj.last_render_formatted, activeProj.project);
        } else {
          loadSavedLastRenderPill();
        }
      }
    } catch (_) {}
  }
  window._vmRefreshObvpmStatus = refreshObvpmStatus;
  refreshObvpmStatus();

  function applyObvpmI18n() {
    const de = currentLang !== "en";
    const setTxt = (id, text) => { const el = vmGetEl(id); if (el) el.textContent = text; };
    const setTitle = (id, text) => { const el = vmGetEl(id); if (el) el.title = text; };
    setTxt("obvpmToggleLabel", de ? "🔗 Nahtlose Latent-Kette (OBVPM Timeline)" : "🔗 Seamless Latent Chain (OBVPM Timeline)");
    setTxt("obvpmProjectLabel", de ? "Projekt:" : "Project:");
    setTxt("obvpmRandomSeedLabel", de ? "Zufalls-Seed pro Szene" : "Random seed per scene");
    setTxt("obvpmReuseScene1RefLabel", de ? "Szene-1-Bild in Extends wiederverwenden" : "Reuse Scene 1 image on extends");
    setTxt("obvpmNetDurationsLabel", de ? "Netto-Dauer (Auto-Overlap)" : "Net durations (auto overlap)");
    setTxt("obvpmResumeLabel", de ? "Fortsetzen (Resume)" : "Resume");
    setTxt("obvpmStartSceneLabel", de ? "ab Szene:" : "from scene:");
    setTxt("obvpmMasterAudioLabel", de ? "🎵 Master-Audio (Multi-Szene-Lipsync / Musikvideo):" : "🎵 Master audio (Multi-scene Lipsync / Music Video):");
    setTxt("vm_btnSelectObvpmAudio", de ? "📂 Audio wählen" : "📂 Choose audio");
    setTxt("btnSelectObvpmAudio", de ? "📂 Audio wählen" : "📂 Choose audio");
    setTitle("btnClearObvpmAudio", de ? "Master-Audio entfernen" : "Remove master audio");
    setTxt("obvpmAudioStartLabel", de ? "Start (s):" : "Start (s):");
    setTitle("obvpmAudioStartWrap", de
      ? "Startzeit (in Sekunden) innerhalb der Master-Audiodatei."
      : "Start offset (in seconds) inside the master audio file.");
    setTxt("obvpmAudioReplaceFinalLabel", de
      ? "Nach dem Rendern Original-Audio als Filmton setzen (ersetzt Szenen-Ton)"
      : "Set original audio as final track after rendering (replaces scene audio)");
    setTitle("obvpmAudioReplaceFinalWrap", de
      ? "Hängt nichts hinten an! Legt nach dem Rendern die originale Master-Audiospur über die gesamte Filmlänge und ersetzt dabei den generierten Ton der Einzelszenen. Nur für Musikvideos / durchgängiges Lipsync aktiv lassen — bei gesprochenem Dialog pro Szene den Haken entfernen."
      : "Does NOT append audio to the end! After rendering, places the original master audio track across the full film length and replaces the generated scene audio. Keep enabled only for music videos / continuous lipsync — uncheck to preserve per-scene dialogue.");
    setTxt("obvpmAudioIsolateVocalsLabel", de ? "🎤 Vocals isolieren (Lipsync-Guide)" : "🎤 Isolate vocals (lipsync guide)");
    setTitle("obvpmAudioIsolateVocalsWrap", de
      ? "Isoliert Vocals via ComfyUI (MelBandRoFormer / Demucs) für klareres Lipsync; im finalen Video bleibt der volle Master-Track."
      : "Isolates vocals via ComfyUI (MelBandRoFormer / Demucs) for cleaner lipsync; the full master track is kept in the final video.");
    setTitle("obvpmOverlapWrap", de
      ? "39 Frames ≈ 1,6 s Overlap → 8 s ergeben ~6,4 s neues Material"
      : "39 frames ≈ 1.6 s overlap → 8 s yields ~6.4 s of new footage");
    setTitle("obvpmReuseScene1RefWrap", de
      ? "Wenn aus, laufen Extend-Szenen ohne eigenes Bild rein über das .mctx-Latent weiter (verhindert Rücksprünge zum Szene-1-Bild)."
      : "When off, extend scenes without their own image continue purely via the .mctx latent (prevents snapping back to Scene 1's image).");
    setTitle("obvpmNetDurationsWrap", de
      ? "Szenen-Dauern als Netto-Dauer behandeln: ab Szene 2 wird der Overlap automatisch addiert (z. B. 5 × 6 s → 30 s Film)."
      : "Treat scene durations as net footage: from Scene 2 onward the overlap is added automatically (e.g. 5 × 6 s → 30 s film).");
    setTitle("btnObvpmRefresh", de ? "Status & Projekte neu laden" : "Reload status & projects");
    if (typeof updateObvpmAudioUi === "function") updateObvpmAudioUi();
    if (typeof loadSavedLastRenderPill === "function") loadSavedLastRenderPill();
    if (typeof applyH3ScAndCompactI18n === "function") {
      try { applyH3ScAndCompactI18n(); } catch (e) { console.warn("[H3SC] i18n deferred:", e); }
    }
    setTxt("obvpmTipLine", de
      ? "💡 Tipp: 8 s Extend liefert ~6,4 s neues Material (ideal für 11–16 Wörter Dialog). Für Multi-Szene-Lipsync / Gesang einfach hier Master-Audio oder pro Szene ‚Szenen-Audio (Lipsync)‘ nutzen — kein Wechsel ins Lipsync-Tab nötig. Quell-Clips & .mctx bleiben für Resume/Export im ComfyUI-Output erhalten."
      : "💡 Tip: An 8 s extend keeps ~6.4 s of new footage (fits 11–16 spoken words). For multi-scene lipsync / singing, just use Master audio or per-scene 'Scene audio (Lipsync)' right here — no need to switch to the Lipsync tab. Source clips & .mctx stay in ComfyUI output for resume/export.");
  }
  window._vmApplyObvpmI18n = applyObvpmI18n;

  const obvpmEnabledEl = vmGetEl("obvpmEnabled");
  const obvpmOptsEl = vmGetEl("obvpmOptions");
  loadSavedLastRenderPill();
  if (obvpmEnabledEl && obvpmOptsEl) {
    const savedObvpmOn = localStorage.getItem("tavideomaker.obvpmEnabled") === "1";
    const savedH3Raw = localStorage.getItem("tavideomaker.h3ScEnabled");
    const savedH3On = savedH3Raw === null ? !savedObvpmOn : savedH3Raw === "1";
    if (savedH3On) {
      onH3ScEnabledChange(true, { skipSave: true, syncPanel: true });
    } else {
      setObvpmEnabledState(savedObvpmOn);
      onH3ScEnabledChange(false, { skipSave: true, syncPanel: true });
    }
    obvpmEnabledEl.addEventListener("change", () => {
      const on = Boolean(obvpmEnabledEl.checked);
      if (on && vmGetEl("h3ScEnabled")?.checked) {
        onH3ScEnabledChange(false, { skipSave: true, syncPanel: true });
      }
      setObvpmEnabledState(on);
      saveUiState(true);
    });
  }
  const obvpmOverlapEl = vmGetEl("obvpmOverlapInput");
  if (obvpmOverlapEl) {
    obvpmOverlapEl.addEventListener("input", () => {
      const fr = Math.max(5, parseInt(obvpmOverlapEl.value, 10) || 39);
      const hint = vmGetEl("obvpmOverlapHint");
      if (hint) hint.textContent = `fr (~${(fr / 24).toFixed(1).replace(".", currentLang === "en" ? "." : ",")} s)`;
      updateAllSceneGrossHints();
    });
  }
  const obvpmNetDurEl = vmGetEl("obvpmNetDurations");
  if (obvpmNetDurEl) {
    obvpmNetDurEl.checked = localStorage.getItem("tavideomaker.obvpmNetDurations") === "1";
    obvpmNetDurEl.addEventListener("change", () => {
      localStorage.setItem("tavideomaker.obvpmNetDurations", obvpmNetDurEl.checked ? "1" : "0");
      updateAllSceneGrossHints();
    });
  }
  if (obvpmEnabledEl) {
    // Handled above via setObvpmEnabledState
  }
  vmGetEl("btnObvpmRefresh")?.addEventListener("click", refreshObvpmStatus);
  vmGetEl("btnObvpmOpenNodes")?.addEventListener("click", () => {
    if (typeof window.openModelsManager === "function") {
      window.openModelsManager("nodes");
    }
  });
  vmGetEl("obvpmProjectSelect")?.addEventListener("change", (ev) => {
    const sel = ev.currentTarget;
    const opt = sel.options[sel.selectedIndex];
    if (!opt || !opt.value) return;
    const pIn = vmGetEl("obvpmProjectInput");
    const sIn = vmGetEl("obvpmStartSceneInput");
    const rChk = vmGetEl("obvpmResume");
    if (pIn) pIn.value = opt.value;
    const done = parseInt(opt.getAttribute("data-done") || "0", 10) || 0;
    if (sIn) sIn.value = String(done + 1);
    if (rChk) rChk.checked = done > 0;
    const rSec = parseFloat(opt.getAttribute("data-render-sec") || "0") || 0;
    const rFmt = opt.getAttribute("data-render-fmt") || "";
    if (rFmt || rSec > 0) {
      updateObvpmLastRenderPill(rSec, rFmt, opt.value);
    }
  });
  vmGetEl("btnObvpmExport")?.addEventListener("click", async () => {
    const proj = (vmGetEl("obvpmProjectInput")?.value || vmGetEl("obvpmProjectSelect")?.value || "").trim();
    if (!proj) {
      showToast(currentLang === "de" ? "Bitte Projektname angeben oder Projekt auswählen." : "Please enter or select a project name.", "warn", 4000);
      return;
    }
    try {
      const res = await fetch("/api/video/obvpm/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: proj,
          title: (vmGetEl("storyboardTitleInput")?.value || proj).trim(),
          crf: getVideoCrf(),
        }),
      });
      const data = await res.json();
      if (!data.ok) {
        showToast((currentLang === "de" ? "OBVPM Export fehlgeschlagen: " : "OBVPM export failed: ") + (data.error || ""), "error", 6000);
        return;
      }
      showToast(currentLang === "de" ? "✅ OBVPM-Sequenz exportiert!" : "✅ OBVPM sequence exported!", "success", 5000);
      if (data.video_url) playClip(data.video_url, false);
    } catch (err) {
      showToast(String(err), "error", 5000);
    }
  });
  applyObvpmI18n();
  vmGetEl("videoCrf")?.addEventListener("input", () => {
    const badge = vmGetEl("videoCrfVal");
    if (badge) badge.textContent = String(getVideoCrf());
  });
  vmGetEl("videoCrf")?.addEventListener("change", () => {
    const badge = vmGetEl("videoCrfVal");
    if (badge) badge.textContent = String(getVideoCrf());
    if (typeof saveUiState === "function") saveUiState();
  });

  // --- Draggable Split Column Resizer (VideoMaker) ---
  (function initVideoColResizer() {
    const layoutEl = document.getElementById("moduleVideoView");
    const resizerEl = document.getElementById("vm_colResizer");
    if (!layoutEl || !resizerEl) return;

    const STORAGE_KEY = "tavideomaker.leftColWidth";
    const DEFAULT_W = 360;
    const MIN_W = 260;
    const MAX_W = 680;
    const MIN_RIGHT_W = 420;

    function clampWidth(rawW) {
      const containerW = layoutEl.clientWidth || window.innerWidth;
      const dynMax = Math.max(MIN_W, Math.min(MAX_W, Math.floor(containerW - MIN_RIGHT_W - 46)));
      const num = parseInt(rawW, 10);
      if (Number.isNaN(num)) return DEFAULT_W;
      return Math.max(MIN_W, Math.min(dynMax, num));
    }

    function applyWidth(w, persist) {
      if (window.innerWidth <= 1020) return;
      const clamped = clampWidth(w);
      layoutEl.style.setProperty("--vm-left-col-w", `${clamped}px`);
      if (persist) {
        try { localStorage.setItem(STORAGE_KEY, String(clamped)); } catch (_) {}
      }
    }

    function restoreWidth() {
      if (window.innerWidth <= 1020) return;
      let saved = null;
      try { saved = localStorage.getItem(STORAGE_KEY); } catch (_) {}
      applyWidth(saved !== null ? saved : DEFAULT_W, false);
    }

    function updateResizerTooltip() {
      resizerEl.title = currentLang === "en"
        ? "Drag to resize · Double-click to reset"
        : "Ziehen zum Anpassen · Doppelklick für Standard";
    }

    let dragging = false;
    let startX = 0;
    let startW = DEFAULT_W;

    resizerEl.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || window.innerWidth <= 1020) return;
      e.preventDefault();
      dragging = true;
      startX = e.clientX;
      const cur = layoutEl.querySelector(".col.left")?.getBoundingClientRect().width;
      startW = cur ? Math.round(cur) : DEFAULT_W;
      resizerEl.classList.add("is-dragging");
      document.body.classList.add("is-resizing-cols");
    });

    window.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      applyWidth(startW + (e.clientX - startX), false);
    });

    function endDrag() {
      if (!dragging) return;
      dragging = false;
      resizerEl.classList.remove("is-dragging");
      document.body.classList.remove("is-resizing-cols");
      const cur = layoutEl.querySelector(".col.left")?.getBoundingClientRect().width;
      if (cur) {
        try { localStorage.setItem(STORAGE_KEY, String(Math.round(cur))); } catch (_) {}
      }
    }

    window.addEventListener("pointerup", endDrag);
    window.addEventListener("pointercancel", endDrag);

    resizerEl.addEventListener("dblclick", () => {
      if (window.innerWidth <= 1020) return;
      try { localStorage.removeItem(STORAGE_KEY); } catch (_) {}
      applyWidth(DEFAULT_W, false);
    });

    updateResizerTooltip();
    restoreWidth();
    window.addEventListener("resize", restoreWidth);
    window.addEventListener("studio-language-changed", updateResizerTooltip);
  })();

  function updateObvpmAudioUi() {
    const de = currentLang !== "en";
    const aud = state.obvpmAudio || {};
    const badge = vmGetEl("obvpmMasterAudioBadge");
    const clearBtn = vmGetEl("btnClearObvpmAudio");
    const controls = vmGetEl("obvpmMasterAudioControls");
    const preview = vmGetEl("obvpmMasterAudioPreview");
    const hint = vmGetEl("obvpmMasterAudioHint");
    const hasMaster = Boolean(aud.file);
    const hasOverride = Array.isArray(state.scenes) && state.scenes.some((s) => Boolean(s && s.audio_file));

    if (badge) {
      badge.style.display = hasMaster ? "inline-flex" : "none";
      badge.textContent = aud.filename || (aud.file ? aud.file.split("/").pop() : "");
    }
    if (clearBtn) clearBtn.style.display = hasMaster ? "inline-flex" : "none";
    if (controls) controls.style.display = hasMaster ? "flex" : "none";
    if (preview) {
      if (!preview.dataset.audioErrBound) {
        preview.dataset.audioErrBound = "1";
        preview.addEventListener("error", () => {
          const curAud = state.obvpmAudio || {};
          if (!curAud.file) return;
          const h = vmGetEl("obvpmMasterAudioHint");
          if (h) {
            h.style.display = "block";
            h.style.color = "var(--danger, #f87171)";
            h.textContent = currentLang !== "en"
              ? "⚠️ Master-Audio-Datei konnte nicht geladen werden (0:00 / 0:00) — bitte über 'Audio wählen' neu auswählen."
              : "⚠️ Master audio file could not be loaded (0:00 / 0:00) — please re-select it via 'Choose audio'.";
          }
        });
      }
      if (hasMaster && preview.getAttribute("src") !== aud.file) {
        preview.src = aud.file;
        try { preview.load(); } catch (_) {}
      } else if (!hasMaster) {
        preview.removeAttribute("src");
        try { preview.load(); } catch (_) {}
      }
    }
    if (hint) {
      if (hasMaster) {
        hint.style.display = "block";
        const scCount = Array.isArray(state.scenes) ? state.scenes.length : 0;
        if (hasOverride) {
          hint.style.color = "#f59e0b";
          hint.textContent = de
            ? "ℹ️ Mindestens eine Szene hat ein eigenes Audio-Override — im OBVPM-Modus wird die Original-Audio-Ersetzung nach dem Rendern automatisch übersprungen, damit einzelne Takes erhalten bleiben."
            : "ℹ️ At least one scene has a custom audio override — in OBVPM mode, final master audio replacement after rendering is skipped automatically to preserve per-scene takes.";
        } else {
          hint.style.color = "var(--mute)";
          hint.textContent = de
            ? `Auto-Slicing per FFmpeg über ${scCount} Szene(n) inkl. Overlap-Offset (für OBVPM ref_audio_0).`
            : `Auto-slicing via FFmpeg across ${scCount} scene(s) including overlap offset (for OBVPM ref_audio_0).`;
        }
      } else {
        hint.style.display = "none";
        hint.textContent = "";
      }
    }
  }
  window._vmUpdateObvpmAudioUi = updateObvpmAudioUi;

  function triggerSceneAudioUpload(idx) {
    const inp = document.createElement("input");
    inp.type = "file";
    inp.accept = "audio/*,.mp3,.wav,.flac,.ogg,.m4a";
    inp.onchange = async () => {
      const file = inp.files?.[0];
      if (!file) return;
      try {
        const up = await uploadAudioFile(file);
        if (state.scenes[idx]) {
          state.scenes[idx].audio_file = up.url;
          state.scenes[idx].audio_filename = up.filename || file.name;
          renderScenes();
          updateObvpmAudioUi();
          showToast(currentLang === "en" ? "Scene audio attached." : "Szenen-Audio zugewiesen.", "success", 3000);
        }
      } catch (err) {
        showToast((currentLang === "en" ? "Audio upload failed: " : "Audio-Upload fehlgeschlagen: ") + err, "error", 5000);
      }
    };
    inp.click();
  }

  function removeSceneAudio(idx) {
    if (state.scenes[idx]) {
      state.scenes[idx].audio_file = null;
      state.scenes[idx].audio_filename = "";
      renderScenes();
      updateObvpmAudioUi();
    }
  }

  vmGetEl("btnSelectObvpmAudio")?.addEventListener("click", () => {
    vmGetEl("obvpmMasterAudioInput")?.click();
  });
  vmGetEl("obvpmMasterAudioInput")?.addEventListener("change", async (ev) => {
    const file = ev.target?.files?.[0];
    if (!file) return;
    try {
      const up = await uploadAudioFile(file);
      state.obvpmAudio = {
        file: up.url,
        filename: up.filename || file.name,
        startSec: vmGetEl("obvpmAudioStartInput")?.value || "0",
        replaceFinal: vmGetEl("obvpmAudioReplaceFinal") ? Boolean(vmGetEl("obvpmAudioReplaceFinal").checked) : true,
        isolateVocals: vmGetEl("obvpmAudioIsolateVocals") ? Boolean(vmGetEl("obvpmAudioIsolateVocals").checked) : false,
      };
      updateObvpmAudioUi();
      saveUiState();
      showToast(currentLang === "en" ? "Master audio loaded." : "Master-Audio geladen.", "success", 3000);
    } catch (err) {
      showToast((currentLang === "en" ? "Audio upload failed: " : "Audio-Upload fehlgeschlagen: ") + err, "error", 5000);
    } finally {
      ev.target.value = "";
    }
  });
  vmGetEl("btnClearObvpmAudio")?.addEventListener("click", () => {
    state.obvpmAudio = {
      file: null,
      filename: "",
      startSec: "0",
      replaceFinal: true,
      isolateVocals: false,
    };
    if (vmGetEl("obvpmAudioStartInput")) vmGetEl("obvpmAudioStartInput").value = "0";
    if (vmGetEl("obvpmAudioReplaceFinal")) vmGetEl("obvpmAudioReplaceFinal").checked = true;
    if (vmGetEl("obvpmAudioIsolateVocals")) vmGetEl("obvpmAudioIsolateVocals").checked = false;
    updateObvpmAudioUi();
    saveUiState();
  });
  vmGetEl("obvpmAudioStartInput")?.addEventListener("change", () => {
    if (state.obvpmAudio) state.obvpmAudio.startSec = vmGetEl("obvpmAudioStartInput").value || "0";
    saveUiState();
  });
  vmGetEl("obvpmAudioReplaceFinal")?.addEventListener("change", () => {
    if (state.obvpmAudio) state.obvpmAudio.replaceFinal = Boolean(vmGetEl("obvpmAudioReplaceFinal").checked);
    saveUiState();
  });
  vmGetEl("obvpmAudioIsolateVocals")?.addEventListener("change", async () => {
    const enabled = Boolean(vmGetEl("obvpmAudioIsolateVocals").checked);
    if (state.obvpmAudio) state.obvpmAudio.isolateVocals = enabled;
    saveUiState();
    if (enabled) {
      try {
        const resp = await fetch("/api/video/h3_scenes/vocal_isolation_status");
        const st = await resp.json();
        if (st && st.ready) {
          showToast(
            currentLang === "en"
              ? `Vocal isolation ready: ${st.message || st.backend}`
              : `Vocal-Isolation bereit: ${st.message || st.backend}`,
            "success",
            4500
          );
        } else {
          showToast(
            (currentLang === "en" ? "Vocal isolation not ready: " : "Vocal-Isolation nicht bereit: ") +
              (st?.message || "ComfyUI-MelBandRoFormer / MelBandRoformer_fp16.safetensors missing."),
            "warning",
            8000
          );
        }
      } catch (_e) {
        // Ignore probe errors; render worker falls back gracefully.
      }
    }
  });
  updateObvpmAudioUi();

  window.addEventListener("studio-language-changed", (ev) => {
    const l = (ev?.detail?.lang || localStorage.getItem("studio_lang") || "de").toLowerCase();
    currentLang = l.startsWith("en") ? "en" : "de";
    localStorage.setItem("tavideomaker.lang", currentLang);
    applyI18n();
    applyObvpmI18n();
    refreshObvpmStatus();
    if (typeof renderScenes === "function" && typeof state !== "undefined" && Array.isArray(state.scenes)) {
      renderScenes(true);
    }
  });

  // -------------------------------------------------------------------------
  // Clean-Room MiniMax H3 Two-Pass (Draft -> Finalize / Redecode) UI Logic
  // -------------------------------------------------------------------------
  let _h3tpStatus = null;
  let _h3tpDrafts = [];
  let _h3tpPollTimer = null;
  let _h3tpBusy = false;

  function _h3tpSetStatusLine(msg, isError = false) {
    const el = vmGetEl("h3tpStatusLine");
    if (!el) return;
    if (!msg) {
      el.style.display = "none";
      el.textContent = "";
      return;
    }
    el.style.display = "block";
    el.style.color = isError ? "var(--danger, #f87171)" : "var(--accent2, #4ade80)";
    el.textContent = msg;
  }

  function _h3tpSetBusy(busy) {
    _h3tpBusy = Boolean(busy);
    const btnDraft = vmGetEl("btnH3tpDraft");
    const btnCleanup = vmGetEl("btnH3tpCleanup");
    const cfg = _h3tpGetTabRenderBtnConfig(_h3tpActiveTab);
    const btnCancel = vmGetEl(cfg.cancelId);
    if (btnDraft) btnDraft.disabled = _h3tpBusy;
    if (btnCleanup) btnCleanup.disabled = _h3tpBusy;
    if (btnCancel) {
      btnCancel.disabled = !_h3tpBusy;
      if (!_h3tpBusy) {
        btnCancel.classList.remove("is-cancelling");
        btnCancel.innerHTML = VM_CANCEL_ICON_SVG;
      }
    }
    document.querySelectorAll("#vm_h3tpDraftList .h3tp-action-btn").forEach((b) => {
      b.disabled = _h3tpBusy;
    });
  }

  function _h3tpUpdateNodeBadge() {
    const badge = vmGetEl("h3tpNodeBadge");
    const scaleSel = vmGetEl("h3tpScale");
    const sData = _h3tpStatus;
    if (!sData) return;

    const hasUpscaler = Boolean(sData.has_latent_upscaler || sData.has_latent_upscale_by);
    if (scaleSel) {
      Array.from(scaleSel.options).forEach((opt) => {
        const val = parseFloat(opt.value || "1.0");
        if (val > 1.01) {
          opt.disabled = sData.comfy_online ? !hasUpscaler : false;
          opt.title = (!hasUpscaler && sData.comfy_online) ? t("h3tpScaleNoUpscaler") : "";
        }
      });
      if (sData.comfy_online && !hasUpscaler && parseFloat(scaleSel.value || "1.0") > 1.01) {
        scaleSel.value = "1.0";
      }
    }
    _h3tpUpdateScaleTargetLabel();

    if (!badge) return;
    if (!sData.comfy_online) {
      badge.textContent = t("h3tpOffline");
      badge.style.color = "var(--mute)";
      badge.style.background = "rgba(148,163,184,0.16)";
    } else if (sData.ok) {
      badge.textContent = sData.has_latent_upscaler ? t("h3tpReadyUpscaler") : t("h3tpReady");
      badge.style.color = "#4ade80";
      badge.style.background = "rgba(34,197,94,0.14)";
    } else {
      badge.textContent = `${t("h3tpMissingPrefix")} ${(sData.missing_nodes || []).join(", ")}`;
      badge.style.color = "#f87171";
      badge.style.background = "rgba(239,68,68,0.15)";
    }
  }

  const _H3TP_RES_MAP = {
    "480p": [832, 480],
    "512x512": [512, 512],
    "720p": [1280, 704],
    "1080p": [1920, 1088],
    "480p_portrait": [480, 832],
    "720p_portrait": [704, 1280],
    "1080p_portrait": [1088, 1920],
    "480x832": [480, 832],
    "720x1280": [704, 1280],
    "544p": [960, 544],
    "544p_portrait": [544, 960],
  };

  function _h3tpCalcTargetDims(baseW, baseH, scale) {
    const s = Math.max(1.0, Math.min(2.0, Number(scale) || 1.0));
    const w = s > 1.01
      ? Math.max(64, Math.floor(Math.round(baseW * s) / 32) * 32)
      : Math.max(64, Math.floor(baseW / 32) * 32);
    const h = s > 1.01
      ? Math.max(64, Math.floor(Math.round(baseH * s) / 32) * 32)
      : Math.max(64, Math.floor(baseH / 32) * 32);
    return [w, h];
  }

  function _h3tpUpdateScaleTargetLabel(rerenderDrafts = false) {
    const targetEl = vmGetEl("h3tpScaleTarget");
    if (targetEl) {
      const rawResVal = String(vmGetEl("selResolution")?.value || "480p").trim().toLowerCase();
      const useFastDraft = !!vmGetEl("h3tpFastDraft")?.checked;
      let effResKey = rawResVal;
      if (useFastDraft) {
        if (rawResVal.includes("portrait")) effResKey = "480p_portrait";
        else if (rawResVal === "512x512") effResKey = "512x512";
        else effResKey = "480p";
      }
      const [baseW, baseH] = _H3TP_RES_MAP[effResKey] || [832, 480];
      const scale = Math.max(1.0, Math.min(2.0, parseFloat(vmGetEl("h3tpScale")?.value || "1.0") || 1.0));
      const [effW, effH] = _h3tpCalcTargetDims(baseW, baseH, scale);
      const enLbl = (typeof _h3ScIsEn === "function") ? _h3ScIsEn() : String(window.currentLang || "de").toLowerCase().startsWith("en");
      targetEl.textContent = scale > 1.01 ? `${enLbl ? "New" : "Neu"}: ${effW}×${effH}` : `${enLbl ? "New" : "Neu"}: ${baseW}×${baseH}`;
      targetEl.title = enLbl
        ? `New draft: ${baseW}×${baseH} × ${scale.toFixed(2).replace(/\.00$/, "")} = ${effW}×${effH} (saved drafts show their own target directly in each row)`
        : `Neuer Draft: ${baseW}×${baseH} × ${scale.toFixed(2).replace(/\.00$/, "")} = ${effW}×${effH} (gespeicherte Drafts zeigen ihr eigenes Ziel direkt in der Zeile)`;
    }
    if (rerenderDrafts) _h3tpRenderDrafts();
  }

  function _h3tpOpenInPlayer(url, label) {
    if (!url) return;
    try {
      playClip(url, label || "Two-Pass");
    } catch (_) {
      window.open(url, "_blank", "noopener");
    }
  }

  function _h3tpRenderDrafts() {
    const listEl = vmGetEl("h3tpDraftList");
    const badgeEl = vmGetEl("h3tpStorageBadge");
    if (badgeEl) {
      const cnt = _h3tpDrafts.length;
      const totalMb = _h3tpDrafts.reduce((acc, d) => acc + (Number(d.total_size_mb) || 0), 0);
      badgeEl.textContent = `${cnt} Draft${cnt === 1 ? "" : "s"} · ${totalMb.toFixed(1)} MB`;
    }
    if (!listEl) return;
    if (!_h3tpDrafts.length) {
      listEl.innerHTML = `<div style="font-size:11px; color:var(--mute); padding:6px 4px;">${vmEscHtml(t("h3tpNoDrafts"))}</div>`;
      return;
    }
    const disAttr = _h3tpBusy ? " disabled" : "";
    const curScale = Math.max(1.0, Math.min(2.0, parseFloat(vmGetEl("h3tpScale")?.value || "1.0") || 1.0));
    listEl.innerHTML = _h3tpDrafts.map((d) => {
      const id = vmEscHtml(d.id);
      const title = vmEscHtml(d.title || d.id);
      const fallbackDims = _H3TP_RES_MAP[String(d.resolution || "").trim().toLowerCase()] || [832, 480];
      const dW = Number(d.width) > 0 ? Number(d.width) : fallbackDims[0];
      const dH = Number(d.height) > 0 ? Number(d.height) : fallbackDims[1];
      const [finW, finH] = _h3tpCalcTargetDims(dW, dH, curScale);
      const resLabel = vmEscHtml(`${d.resolution || `${dW}×${dH}`} (${dW}×${dH})`);
      const finalTargetTitle = `${dW}×${dH} × ${curScale.toFixed(2).replace(/\.00$/, "")} = ${finW}×${finH}`;
      const finalTargetPill = `<span style="font-size:10px; color:#6ee7b7; font-weight:600; font-variant-numeric:tabular-nums;" title="${vmEscHtml(finalTargetTitle)}">→ Final: ${finW}×${finH}</span>`;
      const dur = d.duration ? `${d.duration}s` : "";
      const mb = (Number(d.latent_size_mb) || 0).toFixed(1);
      const dt = d.updated_at ? new Date(d.updated_at * 1000).toLocaleString() : "";
      const stages = Array.isArray(d.stages) ? d.stages.join(" → ") : "draft";
      const srcMode = String(d.source_mode || "quick").toLowerCase();
      const modeLabel = srcMode === "morph" ? "Morph" : (srcMode === "longclip" ? "Long" : "Quick");
      const modeColor = srcMode === "morph" ? "#c084fc" : (srcMode === "longclip" ? "#38bdf8" : "#94a3b8");
      const modePill = `<span style="font-size:9.5px; padding:1px 5px; border-radius:6px; border:1px solid ${modeColor}; color:${modeColor}; margin-left:5px; font-weight:500;">${modeLabel}</span>`;
      const previewBtn = d.preview_url
        ? `<button type="button" class="btn-mini" style="font-size:10px; padding:1px 6px; color:var(--accent2);" onclick="h3tpOpenInPlayer('${vmEscHtml(d.preview_url)}', '${title} (Preview)')">▶ Preview</button>`
        : "";
      const finalBtn = d.last_final_url
        ? `<button type="button" class="btn-mini" style="font-size:10px; padding:1px 6px; color:#60a5fa;" onclick="h3tpOpenInPlayer('${vmEscHtml(d.last_final_url)}', '${title} (Final)')">★ Final</button>`
        : "";
      const redecodeBtn = d.last_redecode_url
        ? `<button type="button" class="btn-mini" style="font-size:10px; padding:1px 6px; color:#c084fc;" onclick="h3tpOpenInPlayer('${vmEscHtml(d.last_redecode_url)}', '${title} (Redecode)')">◈ Redecode</button>`
        : "";
      return `
        <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; padding:7px 9px; border-radius:8px; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.06); flex-wrap:wrap;">
          <div style="display:flex; flex-direction:column; gap:3px; min-width:160px; flex:1;">
            <div style="font-size:12px; font-weight:600; color:var(--fg);">${title}${modePill}</div>
            <div style="font-size:10.5px; color:var(--mute);">${resLabel} · ${dur} · ${mb} MB Latent · ${vmEscHtml(stages)}${dt ? " · " + vmEscHtml(dt) : ""}</div>
            <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">${previewBtn}${finalBtn}${redecodeBtn}</div>
          </div>
          <div style="display:flex; align-items:center; gap:5px; flex-wrap:wrap;">
            ${finalTargetPill}
            <button type="button" class="btn-mini h3tp-action-btn" style="font-size:10.5px; padding:3px 7px;" onclick="h3tpRunFinalize('${id}')" title="Finalize → ${finW}×${finH}"${disAttr}>${vmEscHtml(t("h3tpBtnFinalize"))}</button>
            <button type="button" class="btn-mini h3tp-action-btn" style="font-size:10.5px; padding:3px 7px;" onclick="h3tpRunRedecode('${id}')"${disAttr}>${vmEscHtml(t("h3tpBtnRedecode"))}</button>
            <button type="button" class="btn-mini h3tp-action-btn" style="font-size:10.5px; padding:3px 7px; color:var(--danger, #f87171);" onclick="h3tpDeleteDraft('${id}')" title="${vmEscHtml(t("h3tpBtnDeleteTip"))}"${disAttr}>🗑</button>
          </div>
        </div>
      `;
    }).join("");
  }

  async function refreshH3TwoPass() {
    try {
      const [sRes, dRes] = await Promise.all([
        fetch("/api/video/h3_twopass/status"),
        fetch("/api/video/h3_twopass/drafts"),
      ]);
      const sData = await sRes.json();
      const dData = await dRes.json();
      _h3tpStatus = sData;
      _h3tpDrafts = Array.isArray(dData.drafts) ? dData.drafts : [];
      _h3tpUpdateNodeBadge();
      _h3tpRenderDrafts();
    } catch (ex) {
      _h3tpSetStatusLine(`Two-Pass: ${ex.message || ex}`, true);
    }
  }

  function _h3tpGetTabRenderBtnConfig(mode) {
    if (mode === "morph") {
      return {
        btnId: "btnRenderMorph",
        fillId: "btnRenderMorphFill",
        textId: "btnRenderMorphText",
        cancelId: "btnCancelMorph",
        labelKey: "btnRenderMorph",
        pBoxId: "morphProgressBox",
        pBarId: "morphProgressBar",
        pTitleId: "morphProgressTitle",
        pStatsId: "morphProgressStats",
      };
    }
    if (mode === "longclip") {
      return {
        btnId: "btnRenderLong",
        fillId: "btnRenderLongFill",
        textId: "btnRenderLongText",
        cancelId: "btnCancelLong",
        labelKey: "btnRenderLong",
        pBoxId: "longProgressBox",
        pBarId: "longProgressBar",
        pTitleId: "longProgressTitle",
        pStatsId: "longProgressStats",
      };
    }
    return {
      btnId: "btnRenderQuick",
      fillId: "btnRenderQuickFill",
      textId: "btnRenderQuickText",
      cancelId: "btnCancelQuick",
      labelKey: "btnRenderQuick",
      pBoxId: "quickProgressBox",
      pBarId: "quickProgressBar",
      pTitleId: "quickProgressTitle",
      pStatsId: "quickProgressStats",
    };
  }

  let _h3tpActiveBtnProg = null;

  function _h3tpStartJobPoll(label) {
    if (_h3tpPollTimer) clearInterval(_h3tpPollTimer);
    if (_h3tpActiveBtnProg) {
      try { _h3tpActiveBtnProg.stop(); } catch (_) {}
      _h3tpActiveBtnProg = null;
    }
    const cfg = _h3tpGetTabRenderBtnConfig(_h3tpActiveTab);
    const pBox = vmGetEl(cfg.pBoxId);
    const pBar = vmGetEl(cfg.pBarId);
    const pTitle = vmGetEl(cfg.pTitleId);
    const pStats = vmGetEl(cfg.pStatsId);
    if (pBox) pBox.style.display = "none";
    if (pTitle) pTitle.textContent = label;
    if (typeof beginVmButtonProgress === "function") {
      _h3tpActiveBtnProg = beginVmButtonProgress({
        btnId: cfg.btnId,
        fillId: cfg.fillId,
        textId: cfg.textId,
        cancelId: cfg.cancelId,
        labelKey: cfg.labelKey,
        initialStage: label,
      });
    }
    _h3tpSetBusy(true);
    _h3tpSetStatusLine(`${label}...`);

    _h3tpPollTimer = setInterval(async () => {
      try {
        const jr = await fetch("/api/video/jobs/active");
        const j = await jr.json();
        const pct = Math.max(0, Math.min(100, Number(j.progress_pct || 0)));
        const stageText = j.stage ? `${label} · ${j.stage}` : label;
        if (pBar) pBar.style.width = `${pct}%`;
        if (pStats) pStats.textContent = `${pct}% · ${j.stage || ""}`;
        if (_h3tpActiveBtnProg) _h3tpActiveBtnProg.update(pct, stageText);
        if (!j.is_running) {
          clearInterval(_h3tpPollTimer);
          _h3tpPollTimer = null;
          _h3tpSetBusy(false);
          const doneProg = _h3tpActiveBtnProg;
          _h3tpActiveBtnProg = null;
          if (j.error) {
            if (doneProg) doneProg.stop();
            _h3tpSetStatusLine(`${j.error}`, true);
            showToast(j.error, "error");
          } else {
            const doneSuffix = j.duration_formatted ? ` (${j.duration_formatted})` : "";
            if (doneProg) {
              doneProg.setDone();
              setTimeout(() => { try { doneProg.stop(); } catch (_) {} }, 1800);
            }
            if (j.duration_formatted) {
              const txt = `⏱️ ${j.duration_formatted}`;
              const badge = vmGetEl("h3tpLastRenderBadge");
              if (badge) {
                badge.textContent = txt;
                badge.title = label;
                badge.style.display = "inline-flex";
              }
              try {
                localStorage.setItem("ta_h3tp_last_render_v1", JSON.stringify({ text: txt, label }));
              } catch (_) {}
            }
            _h3tpSetStatusLine(`${label} ✓${doneSuffix}`);
            showToast(`${label} ✓${doneSuffix}`, "success");
          }
          refreshH3TwoPass();
        }
      } catch (_) {}
    }, 1200);
  }

  let _h3tpActiveTab = "quick";

  function mountH3TwoPassForTab(tab) {
    const mode = (tab === "morph" || tab === "longclip") ? tab : "quick";
    _h3tpActiveTab = mode;
    const slotId = mode === "morph" ? "h3tpSlotMorph" : (mode === "longclip" ? "h3tpSlotLong" : "h3tpSlotQuick");
    const slot = vmGetEl(slotId);
    const details = vmGetEl("quickTwoPassDetails");
    const helpBox = document.getElementById("helpQuickTwoPass");
    if (slot && details && details.parentElement !== slot) {
      slot.appendChild(details);
      if (helpBox) slot.appendChild(helpBox);
    }
    refreshH3TwoPass();
  }

  function _h3tpBuildDraftPayload() {
    const rawResVal = vmGetEl("selResolution")?.value || "480p";
    const useFastDraft = !!vmGetEl("h3tpFastDraft")?.checked;
    let resVal = rawResVal;
    let turboVal = typeof isTurboMode === "function" ? isTurboMode() : true;
    let turboModeVal = typeof getTurboMode === "function" ? getTurboMode() : "";
    if (useFastDraft) {
      if (rawResVal.includes("portrait")) resVal = "480p_portrait";
      else if (rawResVal === "512x512") resVal = "512x512";
      else resVal = "480p";
      turboVal = true;
      if (!turboModeVal || turboModeVal === "standard" || turboModeVal === "20steps") {
        turboModeVal = "turbo8";
      }
    }
    const fpsVal = parseInt(vmGetEl("selFps")?.value || "24", 10) || 24;
    const stepsRaw = parseInt(vmGetEl("h3tpSteps")?.value || "0", 10);
    const base = {
      source_mode: _h3tpActiveTab,
      resolution: resVal,
      fps: fpsVal,
      seed: typeof getEffectiveVideoSeed === "function" ? getEffectiveVideoSeed() : 424242,
      turbo: turboVal,
      turbo_mode: turboModeVal,
      plato_key: typeof getH3PlatoKey === "function" ? getH3PlatoKey() : "",
      steps: stepsRaw > 0 ? stepsRaw : null,
      preview_crf: 26,
      ...(typeof getH3MemPatchFlags === "function" ? getH3MemPatchFlags() : {}),
    };

    if (_h3tpActiveTab === "morph") {
      return {
        ...base,
        title: (vmGetEl("morphTitleInput")?.value || "").trim() || `h3tp_morph_${Date.now()}`,
        prompt: (vmGetEl("morphPromptInput")?.value || "").trim(),
        duration: parseFloat(vmGetEl("morphDuration")?.value || "5") || 5.0,
        first_frame: state?.morphClip?.first_frame || null,
        last_frame: state?.morphClip?.last_frame || null,
        image_mode: "first_frame",
        morph_mode: true,
        lora_strength: parseFloat(vmGetEl("morphLoraStrength")?.value || "0.85") || 0.85,
        end_hold: parseFloat(vmGetEl("morphEndHold")?.value || "0") || 0.0,
        refpacks: [],
      };
    }

    if (_h3tpActiveTab === "longclip") {
      return {
        ...base,
        title: (vmGetEl("longTitleInput")?.value || "").trim() || `h3tp_long_${Date.now()}`,
        prompt: (vmGetEl("longPrompt")?.value || "").trim(),
        dialogue_text: (vmGetEl("longDialogueInput")?.value || "").trim(),
        dialogue_lang: vmGetEl("selLongDialogueLang")?.value || "German",
        duration: parseFloat(vmGetEl("longDuration")?.value || "15") || 15.0,
        first_frame: state?.longClip?.first_frame || null,
        last_frame: state?.longClip?.last_frame || null,
        image_mode: state?.longClip?.image_mode || "first_frame",
        refpacks: Array.isArray(state?.longClip?.refpacks) ? state.longClip.refpacks : [],
        audio_mode: (vmGetEl("longAudioMode")?.value || "native").toLowerCase(),
        audio_file: state?.longClip?.audio_file || "",
        audio_start: parseFloat(vmGetEl("longAudioStartSec")?.value || "0") || 0.0,
        audio_volume: state?.longClip?.audio_volume ?? 1.0,
      };
    }

    return {
      ...base,
      title: (vmGetEl("quickTitleInput")?.value || "").trim() || `h3tp_${Date.now()}`,
      prompt: (vmGetEl("quickPrompt")?.value || "").trim(),
      dialogue_text: (vmGetEl("quickDialogueInput")?.value || "").trim(),
      dialogue_lang: vmGetEl("selQuickDialogueLang")?.value || "German",
      duration: parseFloat(vmGetEl("quickDuration")?.value || "4") || 4.0,
      first_frame: state?.quickClip?.first_frame || null,
      last_frame: state?.quickClip?.last_frame || null,
      image_mode: state?.quickClip?.image_mode || "first_frame",
      refpacks: Array.isArray(state?.quickClip?.refpacks) ? state.quickClip.refpacks : [],
    };
  }

  const _H3_DP_PRESETS = {
    d_premium: { pass1Steps: 8, pass2Steps: 3, denoise: 0.20, crf: 15, scale: "2.0" },
    d_premium_plus: { pass1Steps: 8, pass2Steps: 4, denoise: 0.25, crf: 15, scale: "2.0" },
    d_premium_detail: { pass1Steps: 8, pass2Steps: 5, denoise: 0.30, crf: 15, scale: "2.0" },
  };

  const _H3TP_SETTINGS_KEY = "ta_h3tp_settings_v1";
  const _H3SC_PROFILE_KEY = "ta_h3sc_profile_v1";

  function _saveH3tpSettings() {
    try {
      const payload = {
        enabled: Boolean(vmGetEl("h3tpEnabled")?.checked),
        profile: String(vmGetEl("h3tpProfile")?.value || ""),
        scale: String(vmGetEl("h3tpScale")?.value || "1.0"),
        denoise: String(vmGetEl("h3tpDenoise")?.value || "0.45"),
        steps: String(vmGetEl("h3tpSteps")?.value || ""),
        crf: String(vmGetEl("h3tpCrf")?.value || "18"),
        fastDraft: Boolean(vmGetEl("h3tpFastDraft")?.checked),
        keepDraftAudio: Boolean(vmGetEl("h3tpKeepDraftAudio")?.checked),
        useQuickPromptSeed: Boolean(vmGetEl("h3tpUseQuickPromptSeed")?.checked),
        projectDir: String(vmGetEl("h3tpProjectDir")?.value || "").trim(),
        panelOpen: Boolean(vmGetEl("quickTwoPassDetails")?.open),
      };
      localStorage.setItem(_H3TP_SETTINGS_KEY, JSON.stringify(payload));
    } catch (_) {}
  }

  function _loadH3tpSettings() {
    try {
      const raw = localStorage.getItem(_H3TP_SETTINGS_KEY);
      if (raw) {
        const s = JSON.parse(raw);
        if (s && typeof s === "object") {
          if (vmGetEl("h3tpProfile") && s.profile !== undefined) vmGetEl("h3tpProfile").value = String(s.profile);
          if (vmGetEl("h3tpScale") && s.scale !== undefined) vmGetEl("h3tpScale").value = String(s.scale);
          if (vmGetEl("h3tpDenoise") && s.denoise !== undefined) vmGetEl("h3tpDenoise").value = String(s.denoise);
          if (vmGetEl("h3tpSteps") && s.steps !== undefined) vmGetEl("h3tpSteps").value = String(s.steps);
          if (vmGetEl("h3tpCrf") && s.crf !== undefined) vmGetEl("h3tpCrf").value = String(s.crf);
          if (vmGetEl("h3tpFastDraft") && s.fastDraft !== undefined) vmGetEl("h3tpFastDraft").checked = Boolean(s.fastDraft);
          if (vmGetEl("h3tpKeepDraftAudio") && s.keepDraftAudio !== undefined) vmGetEl("h3tpKeepDraftAudio").checked = Boolean(s.keepDraftAudio);
          if (vmGetEl("h3tpUseQuickPromptSeed") && s.useQuickPromptSeed !== undefined) vmGetEl("h3tpUseQuickPromptSeed").checked = Boolean(s.useQuickPromptSeed);
          if (vmGetEl("h3tpProjectDir") && s.projectDir !== undefined) vmGetEl("h3tpProjectDir").value = String(s.projectDir);
          if (vmGetEl("h3tpEnabled") && s.enabled !== undefined) vmGetEl("h3tpEnabled").checked = Boolean(s.enabled);
          if (vmGetEl("quickTwoPassDetails") && s.panelOpen) vmGetEl("quickTwoPassDetails").open = true;
          onH3tpEnabledChange();
        }
      }
      const scProf = localStorage.getItem(_H3SC_PROFILE_KEY);
      if (scProf !== null && vmGetEl("h3ScProfile")) {
        vmGetEl("h3ScProfile").value = scProf;
      }
      const lastRendRaw = localStorage.getItem("ta_h3tp_last_render_v1");
      if (lastRendRaw) {
        const lr = JSON.parse(lastRendRaw);
        const badge = vmGetEl("h3tpLastRenderBadge");
        if (badge && lr && lr.text) {
          badge.textContent = String(lr.text);
          badge.title = String(lr.label || "");
          badge.style.display = "inline-flex";
        }
      }
    } catch (_) {}
  }

  function onH3tpEnabledChange() {
    const enabled = Boolean(vmGetEl("h3tpEnabled")?.checked);
    const hint = vmGetEl("h3tpActiveHint");
    if (hint) hint.style.display = enabled ? "block" : "none";
    const en = (typeof _h3ScIsEn === "function") ? _h3ScIsEn() : String(window.currentLang || "de").toLowerCase().startsWith("en");
    const renderBtnPairs = [
      ["btnRenderQuick", "btnRenderQuickText"],
      ["btnRenderMorph", "btnRenderMorphText"],
      ["btnRenderLong", "btnRenderLongText"],
    ];
    for (const [btnId, txtId] of renderBtnPairs) {
      const btn = vmGetEl(btnId);
      const txt = vmGetEl(txtId);
      if (!btn) continue;
      if (enabled) {
        if (txt && !txt.dataset.origH3tpText) {
          txt.dataset.origH3tpText = txt.textContent || "";
        }
        if (!_h3tpBusy) {
          btn.disabled = true;
          btn.style.opacity = "0.55";
          btn.style.cursor = "not-allowed";
          btn.title = en
            ? "Two-Pass is active — use 'Draft (Pass 1)' and 'Finalize (Pass 2)'"
            : "Two-Pass ist aktiv — bitte 'Draft (Pass 1)' und 'Finalize (Pass 2)' nutzen";
          if (txt) {
            txt.textContent = en
              ? "Two-Pass active — use Draft (Pass 1) → Finalize (Pass 2)"
              : "Two-Pass aktiv — bitte Draft (Pass 1) → Finalize (Pass 2) nutzen";
          }
        }
      } else {
        if (!_h3tpBusy) {
          btn.disabled = false;
          btn.style.opacity = "";
          btn.style.cursor = "";
          btn.title = "";
          if (txt && txt.dataset.origH3tpText !== undefined) {
            txt.textContent = txt.dataset.origH3tpText;
            delete txt.dataset.origH3tpText;
          }
        }
      }
    }
    if (enabled) {
      const det = vmGetEl("quickTwoPassDetails");
      if (det) det.open = true;
    }
    _saveH3tpSettings();
  }
  window.onH3tpEnabledChange = onH3tpEnabledChange;

  function onH3tpProfileChange() {
    const key = String(vmGetEl("h3tpProfile")?.value || "");
    const p = _H3_DP_PRESETS[key];
    if (!p) return;
    const enChk = vmGetEl("h3tpEnabled");
    if (enChk && !enChk.checked) {
      enChk.checked = true;
      onH3tpEnabledChange();
    }
    const scaleEl = vmGetEl("h3tpScale");
    if (scaleEl) scaleEl.value = p.scale;
    const denEl = vmGetEl("h3tpDenoise");
    if (denEl) denEl.value = p.denoise.toFixed(2);
    const stepsEl = vmGetEl("h3tpSteps");
    if (stepsEl) stepsEl.value = String(p.pass2Steps);
    const crfEl = vmGetEl("h3tpCrf");
    if (crfEl) crfEl.value = String(p.crf);
    const keepAudEl = vmGetEl("h3tpKeepDraftAudio");
    if (keepAudEl) keepAudEl.checked = true;
    _h3tpUpdateScaleTargetLabel(true);
    _saveH3tpSettings();
  }
  window.onH3tpProfileChange = onH3tpProfileChange;

  function onH3ScProfileChange() {
    const key = String(vmGetEl("h3ScProfile")?.value || "");
    try { localStorage.setItem(_H3SC_PROFILE_KEY, key); } catch (_) {}
    const p = _H3_DP_PRESETS[key];
    if (!p) return;
    const resEl = vmGetEl("h3ScDraftRes");
    if (resEl) resEl.value = "544p";
    const turboEl = vmGetEl("h3ScDraftTurboMode");
    if (turboEl) turboEl.value = "pdd_acc";
    const scaleEl = vmGetEl("h3ScUpscaleScale");
    if (scaleEl) scaleEl.value = p.scale;
    const denEl = vmGetEl("h3ScDenoise");
    if (denEl) denEl.value = p.denoise.toFixed(2);
    const crfEl = vmGetEl("h3ScFinalCrf");
    if (crfEl) crfEl.value = String(p.crf);
    if (typeof updateH3ScUpscaleLabels === "function") updateH3ScUpscaleLabels();
  }
  window.onH3ScProfileChange = onH3ScProfileChange;

  async function pickH3tpProjectFolder() {
    try {
      const current = String(vmGetEl("h3tpProjectDir")?.value || "").trim();
      const resp = await fetch("/api/video/h3_scenes/pick_folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ initial_dir: current }),
      });
      const res = await resp.json();
      if (res?.ok && res.path) {
        const el = vmGetEl("h3tpProjectDir");
        if (el) el.value = String(res.path);
        _saveH3tpSettings();
      }
    } catch (_) {}
  }
  window.pickH3tpProjectFolder = pickH3tpProjectFolder;

  function clearH3tpProjectFolder() {
    const el = vmGetEl("h3tpProjectDir");
    if (el) el.value = "";
    _saveH3tpSettings();
  }
  window.clearH3tpProjectFolder = clearH3tpProjectFolder;
  window._saveH3tpSettings = _saveH3tpSettings;

  async function h3tpRunDraft() {
    if (_h3tpBusy) return;
    const payload = _h3tpBuildDraftPayload();
    const profileKey = String(vmGetEl("h3tpProfile")?.value || "");
    if (profileKey) payload.profile = profileKey;
    const projDir = String(vmGetEl("h3tpProjectDir")?.value || "").trim();
    if (projDir) payload.project_dir = projDir;
    if (!payload.prompt && !payload.first_frame) {
      showToast(t("h3tpPromptOrImageRequired"), "warning");
      return;
    }
    try {
      const r = await fetch("/api/video/h3_twopass/draft", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const d = await r.json();
      if (!r.ok || !d.ok) {
        _h3tpSetStatusLine(d.error || "Draft error", true);
        return;
      }
      _h3tpStartJobPoll(`Two-Pass Draft (${d.draft_id})`);
    } catch (ex) {
      _h3tpSetStatusLine(String(ex.message || ex), true);
    }
  }

  async function h3tpRunFinalize(draftId) {
    if (_h3tpBusy) return;
    const scale = parseFloat(vmGetEl("h3tpScale")?.value || "1.0") || 1.0;
    const denoise = parseFloat(vmGetEl("h3tpDenoise")?.value || "0.45") || 0.45;
    const stepsRaw = parseInt(vmGetEl("h3tpSteps")?.value || "0", 10);
    const crf = parseInt(vmGetEl("h3tpCrf")?.value || "18", 10);
    const keepDraftAudio = !!vmGetEl("h3tpKeepDraftAudio")?.checked;
    const useQuickOverrides = !!vmGetEl("h3tpUseQuickPromptSeed")?.checked;
    const profileKey = String(vmGetEl("h3tpProfile")?.value || "");
    const bodyPayload = {
      draft_id: draftId,
      upscale_scale: scale,
      denoise,
      steps: stepsRaw > 0 ? stepsRaw : null,
      crf: Number.isFinite(crf) ? crf : 18,
      keep_draft_audio: keepDraftAudio,
      use_latent_upscaler: true,
      latent_upscaler_engine: String(vmGetEl("h3tpUpscalerEngine")?.value || "auto"),
      profile: profileKey,
      project_dir: String(vmGetEl("h3tpProjectDir")?.value || "").trim(),
    };
    if (useQuickOverrides) {
      const qPrompt = (vmGetEl("quickPrompt")?.value || "").trim();
      if (qPrompt) bodyPayload.prompt = qPrompt;
      if (typeof getEffectiveVideoSeed === "function") bodyPayload.seed = getEffectiveVideoSeed();
    }
    try {
      const r = await fetch("/api/video/h3_twopass/finalize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyPayload),
      });
      const d = await r.json();
      if (!r.ok || !d.ok) {
        _h3tpSetStatusLine(d.error || "Finalize error", true);
        return;
      }
      _h3tpStartJobPoll(`Two-Pass Finalize (${draftId})`);
    } catch (ex) {
      _h3tpSetStatusLine(String(ex.message || ex), true);
    }
  }

  async function h3tpRunRedecode(draftId) {
    if (_h3tpBusy) return;
    const crf = parseInt(vmGetEl("h3tpCrf")?.value || "16", 10);
    try {
      const r = await fetch("/api/video/h3_twopass/redecode", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          draft_id: draftId,
          crf: Number.isFinite(crf) ? crf : 16,
        }),
      });
      const d = await r.json();
      if (!r.ok || !d.ok) {
        _h3tpSetStatusLine(d.error || "Redecode error", true);
        return;
      }
      _h3tpStartJobPoll(`Two-Pass Redecode (${draftId})`);
    } catch (ex) {
      _h3tpSetStatusLine(String(ex.message || ex), true);
    }
  }

  async function h3tpDeleteDraft(draftId) {
    if (_h3tpBusy) return;
    const deleteOutputs = !!vmGetEl("h3tpDeleteOutputs")?.checked;
    const confirmed = typeof showConfirm === "function"
      ? await showConfirm({
          title: t("h3tpConfirmDeleteTitle"),
          message: t("h3tpConfirmDeleteMsg", { id: draftId }),
        })
      : true;
    if (!confirmed) return;
    try {
      const r = await fetch("/api/video/h3_twopass/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ draft_id: draftId, delete_outputs: deleteOutputs }),
      });
      const d = await r.json();
      if (!r.ok || !d.ok) {
        _h3tpSetStatusLine(d.error || "Delete error", true);
        return;
      }
      _h3tpSetStatusLine(`Draft '${draftId}' removed.`);
      refreshH3TwoPass();
    } catch (ex) {
      _h3tpSetStatusLine(String(ex.message || ex), true);
    }
  }

  async function h3tpCleanupDrafts() {
    if (_h3tpBusy) return;
    const modeSel = vmGetEl("h3tpCleanupMode");
    const mode = modeSel?.value || "keep_5";
    const modeLabel = modeSel?.selectedOptions?.[0]?.textContent || mode;
    const confirmed = typeof showConfirm === "function"
      ? await showConfirm({
          title: t("h3tpConfirmCleanupTitle"),
          message: t("h3tpConfirmCleanupMsg", { mode: modeLabel }),
        })
      : true;
    if (!confirmed) return;

    let payload = { keep_latest: 5 };
    if (mode === "age_7") payload = { max_age_days: 7 };
    else if (mode === "age_30") payload = { max_age_days: 30 };
    else if (mode === "all") payload = { delete_all: true };

    try {
      const r = await fetch("/api/video/h3_twopass/cleanup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const d = await r.json();
      if (!r.ok || !d.ok) {
        _h3tpSetStatusLine(d.error || "Cleanup error", true);
        return;
      }
      _h3tpSetStatusLine(`${d.deleted_count || 0} draft(s) removed (${d.freed_mb || 0} MB freed).`);
      refreshH3TwoPass();
    } catch (ex) {
      _h3tpSetStatusLine(String(ex.message || ex), true);
    }
  }

  // Bind H3 Two-Pass buttons lazily when DOM is ready
  const _bindH3tp = () => {
    vmGetEl("btnH3tpDraft")?.addEventListener("click", h3tpRunDraft);
    vmGetEl("btnH3tpRefresh")?.addEventListener("click", refreshH3TwoPass);
    vmGetEl("btnH3tpCleanup")?.addEventListener("click", h3tpCleanupDrafts);
    vmGetEl("h3tpScale")?.addEventListener("change", () => { _h3tpUpdateScaleTargetLabel(true); _saveH3tpSettings(); });
    vmGetEl("h3tpFastDraft")?.addEventListener("change", () => { _h3tpUpdateScaleTargetLabel(false); _saveH3tpSettings(); });
    vmGetEl("h3tpDenoise")?.addEventListener("change", _saveH3tpSettings);
    vmGetEl("h3tpSteps")?.addEventListener("change", _saveH3tpSettings);
    vmGetEl("h3tpCrf")?.addEventListener("change", _saveH3tpSettings);
    vmGetEl("h3tpKeepDraftAudio")?.addEventListener("change", _saveH3tpSettings);
    vmGetEl("h3tpUseQuickPromptSeed")?.addEventListener("change", _saveH3tpSettings);
    vmGetEl("h3tpProfile")?.addEventListener("change", _saveH3tpSettings);
    vmGetEl("selResolution")?.addEventListener("change", () => _h3tpUpdateScaleTargetLabel(false));
    _loadH3tpSettings();
    onH3ScProfileChange();
    _h3tpUpdateScaleTargetLabel(false);
    vmGetEl("quickTwoPassDetails")?.addEventListener("toggle", (ev) => {
      _saveH3tpSettings();
      if (ev.target && ev.target.open) refreshH3TwoPass();
    });
    setTimeout(refreshH3TwoPass, 800);
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", _bindH3tp);
  } else {
    _bindH3tp();
  }

  // =========================================================================
  // Clean-Room H3 Per-Scene Continuation, Continuity Prompt & Lyrics Helpers
  // (Additive & non-breaking; existing OBVPM / H3 Two-Pass handlers unchanged)
  // =========================================================================

  async function h3ScenesList(projectId = "default", projectDir = "") {
    const q = encodeURIComponent(String(projectId || "default"));
    const d = String(projectDir || "").trim();
    const dq = d ? `&project_dir=${encodeURIComponent(d)}` : "";
    const resp = await fetch(`/api/video/h3_scenes/list?project=${q}${dq}`);
    return await resp.json();
  }

  async function h3ScenesCheckPredecessor(projectId, sceneIndex) {
    const resp = await fetch("/api/video/h3_scenes/check_predecessor", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ project: projectId || "default", scene_index: Number(sceneIndex || 1) }),
    });
    return await resp.json();
  }

  async function h3ScenesSaveMeta(projectId, sceneIndex, meta) {
    const resp = await fetch("/api/video/h3_scenes/save_meta", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project: projectId || "default",
        scene_index: Number(sceneIndex || 1),
        meta: meta || {},
      }),
    });
    return await resp.json();
  }

  async function aiContinuityPromptFromLastFrame({
    videoUrl = "",
    imageUrl = "",
    nextScenePrompt = "",
    holdSeconds = 0.5,
  } = {}) {
    const resp = await fetch("/api/video/ai/continuity_prompt", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        video_url: videoUrl,
        image_url: imageUrl,
        next_scene_prompt: nextScenePrompt,
        hold_seconds: holdSeconds,
      }),
    });
    return await resp.json();
  }

  async function aiReferenceDescribe(imageUrl) {
    const resp = await fetch("/api/video/ai/reference_describe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image_url: imageUrl || "" }),
    });
    return await resp.json();
  }

  async function aiTimelineFromLines({
    lines = [],
    audioFile = "",
    audioDuration = null,
    minDuration = 3.5,
    maxDuration = 10.0,
  } = {}) {
    const resp = await fetch("/api/video/ai/timeline_from_lines", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        lines,
        audio_file: audioFile,
        audio_duration: audioDuration,
        min_duration: minDuration,
        max_duration: maxDuration,
      }),
    });
    return await resp.json();
  }

  let _h3LastTimeline = [];

  var _H3SC_RES_MAP = {
    "480p": [832, 480],
    "544p": [960, 544],
    "720p": [1280, 704],
  };

  function _h3ScIsEn() {
    return currentLang === "en";
  }

  function _h3ScAlign32(val) {
    return Math.max(64, Math.floor(Math.round(val) / 32) * 32);
  }

  function updateH3ScUpscaleLabels(resOverride = "") {
    const sel = vmGetEl("h3ScUpscaleScale");
    if (!sel) return;
    const eng = String(vmGetEl("h3ScUpscalerEngine")?.value || "auto").toLowerCase();
    const resMap = _H3SC_RES_MAP || { "480p": [832, 480], "544p": [960, 544], "720p": [1280, 704] };
    const resKey = String(resOverride || vmGetEl("h3ScDraftRes")?.value || "480p").toLowerCase();
    const [w, h] = resMap[resKey] || [832, 480];
    const en = _h3ScIsEn();
    let curVal = sel.value || "1.5";
    let opts;
    if (eng === "causal") {
      curVal = "2.0";
      opts = [
        { v: "2.0", lbl: en ? `2.0× (fixed 2× — ${_h3ScAlign32(w * 2.0)}×${_h3ScAlign32(h * 2.0)})` : `2.0× (immer 2× — ${_h3ScAlign32(w * 2.0)}×${_h3ScAlign32(h * 2.0)})` },
      ];
      sel.title = en ? "H3 Causal always upscales by a fixed 2× factor." : "H3 Causal skaliert immer fest 2×.";
    } else if (eng === "seedvr2") {
      if (curVal !== "1.5" && curVal !== "2.0") curVal = "1.5";
      opts = [
        { v: "1.5", lbl: "1080p (SeedVR2)" },
        { v: "2.0", lbl: "2K (SeedVR2)" },
      ];
      sel.title = en ? "Direct SeedVR2 pixel upscale from lossless Pass-1 latent." : "Direktes SeedVR2-Pixel-Upscaling aus dem verlustfreien Pass-1-Latent.";
    } else {
      opts = [
        { v: "1.0", lbl: en ? `1.0× (Refine — ${w}×${h})` : `1.0× (Refine — ${w}×${h})` },
        { v: "1.5", lbl: `1.5× (HD — ${_h3ScAlign32(w * 1.5)}×${_h3ScAlign32(h * 1.5)})` },
        { v: "2.0", lbl: `2.0× (HD+ — ${_h3ScAlign32(w * 2.0)}×${_h3ScAlign32(h * 2.0)})` },
      ];
      sel.title = "";
    }
    sel.innerHTML = opts.map((o) => `<option value="${o.v}"${o.v === curVal ? " selected" : ""}>${o.lbl}</option>`).join("");
    sel.value = curVal;
  }

  function syncH3tpUpscaleScaleForEngine() {
    const eng = String(vmGetEl("h3tpUpscalerEngine")?.value || "auto").toLowerCase();
    const sel = vmGetEl("h3tpScale");
    if (!sel) return;
    const isCausal = eng === "causal";
    Array.from(sel.options).forEach((opt) => {
      const hide = isCausal && opt.value !== "2.0";
      opt.hidden = hide;
      opt.disabled = hide;
    });
    if (isCausal) {
      sel.value = "2.0";
      sel.title = _h3ScIsEn() ? "H3 Causal always upscales by a fixed 2× factor." : "H3 Causal skaliert immer fest 2×.";
    } else {
      sel.title = "";
    }
  }

  function applyH3ScAndCompactI18n() {
    const en = _h3ScIsEn();
    const setTxt = (id, text) => { const el = vmGetEl(id); if (el) el.textContent = text; };
    setTxt("h3ScHeading", en
      ? "🔗 H3 Scene Manager — Two-Pass (Pass 1 Draft → Pass 2 Latent Upscale)"
      : "🔗 H3 Scene Manager — Two-Pass (Pass 1 Draft → Pass 2 Latent Upscale)");
    setTxt("h3ScProjectLabel", en ? "Chain Project:" : "Ketten-Projekt:");
    setTxt("btnH3ScNewProject", en ? "+ New" : "+ Neu");
    const newBtn = vmGetEl("btnH3ScNewProject");
    if (newBtn) newBtn.title = en ? "Create new chain project" : "Neues Ketten-Projekt anlegen";
    const delBtn = vmGetEl("btnH3ScDeleteProject");
    if (delBtn) delBtn.title = en ? "Delete selected chain project" : "Ausgewähltes Ketten-Projekt löschen";
    setTxt("h3ScDraftResLabel", en ? "Draft Res:" : "Draft-Res:");
    setTxt("h3ScDraftTurboLabel", en ? "Steps:" : "Steps:");
    setTxt("h3ScOverlapLabel", en ? "Overlap (fr):" : "Overlap (fr):");
    const scOvWrap = vmGetEl("h3ScOverlapWrap");
    if (scOvWrap) scOvWrap.title = en
      ? "17k+5 grid for ComfyUI-Minimax-H3-Continuation: 5, 22, 39, 56"
      : "17k+5 Raster für ComfyUI-Minimax-H3-Continuation: 5, 22, 39, 56";
    setTxt("btnH3ScRefresh", en ? "🔄 Status" : "🔄 Status");
    const noticeTxt = vmGetEl("h3ScNodeNoticeText");
    if (noticeTxt) {
      noticeTxt.innerHTML = en
        ? `ℹ️ Seamless AV latent continuation available: <b>ComfyUI-Minimax-H3-Continuation</b> (MIT) is not installed — using anchor fallback.`
        : `ℹ️ Nahtlose AV-Latent-Continuation verfügbar: <b>ComfyUI-Minimax-H3-Continuation</b> (MIT) ist nicht installiert — aktuell wird der Anchor-Fallback genutzt.`;
    }
    setTxt("btnH3ScInstallNode", en ? "📦 Install in Models / Nodes" : "📦 In Modelle / Nodes installieren");
    setTxt("h3ScInlineEnlargeBtn", en ? "⛶ Enlarge" : "⛶ Vergrößern");
    const enlargeBtn = vmGetEl("h3ScInlineEnlargeBtn");
    if (enlargeBtn) enlargeBtn.title = en ? "Enlarge inside the app (no fullscreen trap)" : "In der App vergrößern (ohne Vollbild-Falle)";
    setTxt("h3ScInlineOpenTab", en ? "⤢ Player Tab" : "⤢ Player-Tab");
    const openTabBtn = vmGetEl("h3ScInlineOpenTab");
    if (openTabBtn) openTabBtn.title = en ? "Open in large Player tab" : "Im großen Player-Tab öffnen";
    setTxt("h3ScLightboxMinimizeBtn", en ? "🗗 Minimize" : "🗗 Verkleinern");
    setTxt("h3ScLightboxCloseBtn", en ? "✕ Close" : "✕ Schließen");
    setTxt("vm_h3ScProjectDirLabel", en ? "Project Folder:" : "Projektordner:");
    setTxt("h3ScProjectDirLabel", en ? "Project Folder:" : "Projektordner:");
    const pDirInp = vmGetEl("h3ScProjectDir");
    if (pDirInp) pDirInp.placeholder = en
      ? "Optional — stores scenes/, drafts/, finals/ & latents/ here"
      : "Optional — speichert scenes/, drafts/, finals/ & latents/ hier";
    setTxt("btnH3ScBrowseDir", en ? "📂 Browse…" : "📂 Durchsuchen…");
    const clrDirBtn = vmGetEl("btnH3ScClearDir");
    if (clrDirBtn) clrDirBtn.title = en ? "Reset to global output folder" : "Auf globalen Output-Ordner zurücksetzen";
    setTxt("btnH3ScRenderDraft", en ? "🧪 Pass 1: Render Draft Chain" : "🧪 Pass 1: Draft-Kette rendern");
    setTxt("h3ScUpscaleLabel", en ? "Upscale:" : "Upscale:");
    setTxt("h3ScFinalExportLabel", en ? "Final Export:" : "Final-Export:");
    setTxt("h3ScFinalizeScopeLabel", en ? "Scenes:" : "Szenen:");
    setTxt("btnH3ScFinalize", en ? "✨ Pass 2: Finalize (Latent Upscale)" : "✨ Pass 2: Finalize (Latent Upscale)");
    setTxt("h3TlHeading", en ? "🎵 Lyrics → Storyboard Timeline (3.5–10 s)" : "🎵 Lyrics → Storyboard-Timeline (3,5–10 s)");
    setTxt("h3TlMinLabel", en ? "Min (s):" : "Min (s):");
    setTxt("h3TlMaxLabel", en ? "Max (s):" : "Max (s):");
    setTxt("h3TlUseAudioLabel", en ? "Use audio length" : "Audio-Länge nutzen");
    const tlTa = vmGetEl("h3TlLinesInput");
    if (tlTa) tlTa.placeholder = en
      ? "For new songs only: paste one lyric line per line..."
      : "Nur für neue Songs: Eine Gesangszeile pro Zeile einfügen...";
    setTxt("btnH3TlBuild", en ? "⏱ Build Timeline" : "⏱ Timeline berechnen");
    setTxt("btnH3TlWhisper", en ? "🎙 Timeline from Audio" : "🎙 Timeline aus Audio");
    setTxt("btnH3TlApply", en ? "➕ Add as Scenes" : "➕ Als Szenen übernehmen");

    const drSel = vmGetEl("h3ScDraftRes");
    if (drSel && drSel.options.length >= 3) {
      drSel.options[0].textContent = en ? "480p (Fast · 832×480)" : "480p (Schnell · 832×480)";
      drSel.options[1].textContent = en ? "544p (Balanced · 960×544)" : "544p (Balance · 960×544)";
      drSel.options[2].textContent = en ? "720p (High · 1280×704)" : "720p (Hoch · 1280×704)";
    }
    const dtSel = vmGetEl("h3ScDraftTurboMode");
    if (dtSel && dtSel.options.length >= 3) {
      dtSel.options[0].textContent = "PDD Acc (8 Steps)";
      dtSel.options[1].textContent = "Turbo (8 Steps LoRA)";
      dtSel.options[2].textContent = en ? "Quality (20 Steps)" : "Qualität (20 Steps)";
    }
    const feSel = vmGetEl("h3ScFinalExport");
    if (feSel && feSel.options.length >= 2) {
      feSel.options[0].textContent = en ? "Original (Pass 2 res)" : "Original (Pass-2-Auflösung)";
      feSel.options[1].textContent = "1080p (1920×1080) FFmpeg";
    }
    const engSel = vmGetEl("h3ScUpscalerEngine");
    if (engSel && !engSel.dataset.bound) {
      engSel.dataset.bound = "1";
      engSel.addEventListener("change", () => updateH3ScUpscaleLabels());
    }
    const tpEngSel = vmGetEl("h3tpUpscalerEngine");
    if (tpEngSel && !tpEngSel.dataset.bound) {
      tpEngSel.dataset.bound = "1";
      tpEngSel.addEventListener("change", () => syncH3tpUpscaleScaleForEngine());
    }
    if (typeof _updateH3ScFinalizeScopeLabels === "function") _updateH3ScFinalizeScopeLabels();
    updateH3ScUpscaleLabels();
    syncH3tpUpscaleScaleForEngine();

    setTxt("btnScBulkAll", en ? "All" : "Alle");
    setTxt("btnScBulkNone", en ? "None" : "Keine");
    setTxt("btnScBulkOpen", en ? "Open only" : "Nur offene");
    setTxt("scRangeLabel", en ? "Scenes" : "Szenen");
    const scRangeInp = vmGetEl("scRangeInput");
    if (scRangeInp) {
      scRangeInp.placeholder = en ? "e.g. 3, 1-3, 1,5,9" : "z. B. 3, 1-3, 1,5,9";
      scRangeInp.title = en
        ? "Single number (3), range (1-3), or comma-separated list (1,5,9)"
        : "Einzelne Zahl (3), Bereich (1-3) oder Liste (1,5,9)";
    }
    setTxt("btnScRangeApply", en ? "Apply" : "Übernehmen");
    setTxt("h3ScApproveBarLabel", en ? "Approve:" : "Freigabe:");
    setTxt("btnH3ScApproveAll", en ? "All" : "Alle");
    setTxt("btnH3ScApproveNone", en ? "None" : "Keine");
    setTxt("h3ScApproveFromLabel", en ? "From" : "Von");
    setTxt("h3ScApproveToLabel", en ? "to" : "bis");
    setTxt("btnH3ScApproveApply", en ? "Apply" : "Übernehmen");
    setTxt("btnH3ScRebuildDraft", en ? "🎞️ Stitch Drafts" : "🎞️ Draft-Vorschau bauen");
    setTitle("btnH3ScRebuildDraft", en
      ? "Rebuild the combined draft preview video (draft_chain.mp4) from the currently active takes"
      : "Draft-Gesamtvideo (draft_chain.mp4) aus den aktuell gewählten Takes neu zusammenfügen");
    if (typeof syncRenderAllButtonState === "function") syncRenderAllButtonState();
    if (typeof renderSceneCompactOverview === "function") renderSceneCompactOverview();
  }

  let _h3ScProjectsCache = [];
  let _h3ScScenesCache = [];

  function _updateH3ScFinalizeScopeLabels() {
    const sel = vmGetEl("h3ScFinalizeScope");
    if (!sel || sel.options.length < 3) return;
    const en = _h3ScIsEn();
    const list = Array.isArray(_h3ScScenesCache) ? _h3ScScenesCache : [];
    const draftList = list.filter((m) => !!m.pass1_latent);
    const appCnt = draftList.filter((m) => !!m.approved).length;
    const allCnt = draftList.length;
    const multiIds = _h3ScSelectedScenes.size
      ? Array.from(_h3ScSelectedScenes).filter((n) => n > 0).sort((a, b) => a - b)
      : [];
    const multiDraftCnt = multiIds.filter((id) => draftList.some((m) => Number(m.scene_index || 0) === id)).length;
    const actIdx = Number(_h3ScActivePreviewScene || 0);
    const hasAct = actIdx > 0 && draftList.some((m) => Number(m.scene_index || 0) === actIdx);
    sel.options[0].textContent = en ? `Approved (${appCnt} ✅)` : `Freigegebene (${appCnt} ✅)`;
    if (multiIds.length > 0) {
      sel.options[1].textContent = en
        ? `Selected (${multiDraftCnt})`
        : `Ausgewählte (${multiDraftCnt})`;
    } else {
      sel.options[1].textContent = en
        ? (hasAct ? `Active scene (#${actIdx})` : "Active scene")
        : (hasAct ? `Aktive Szene (#${actIdx})` : "Aktive Szene");
    }
    sel.options[2].textContent = en ? `All drafts (${allCnt})` : `Alle Drafts (${allCnt})`;
  }

  async function refreshH3ScProjectsDropdown(preferredProject = "") {
    const sel = vmGetEl("h3ScProjectSelect");
    const en = _h3ScIsEn();
    if (!sel) return;
    try {
      const resp = await fetch("/api/video/h3_scenes/projects");
      const res = await resp.json();
      _h3ScProjectsCache = Array.isArray(res?.projects) ? res.projects : [];
    } catch (_e) {
      _h3ScProjectsCache = [];
    }
    const titleFallback = (vmGetEl("storyboardTitleInput")?.value || "default")
      .trim().replace(/[^A-Za-z0-9_-]+/g, "_").replace(/^_+|_+$/g, "") || "default";
    const curSelected = (preferredProject || state.h3ScProjectId || sel.value || titleFallback).trim();

    const opts = [];
    const seen = new Set();
    _h3ScProjectsCache.forEach((p) => {
      seen.add(p.project);
      const label = en
        ? `${p.project} (${p.draft_count} draft${p.draft_count === 1 ? "" : "s"}${p.final_count ? ` · ${p.final_count} final` : ""})`
        : `${p.project} (${p.draft_count} Draft${p.draft_count === 1 ? "" : "s"}${p.final_count ? ` · ${p.final_count} Final` : ""})`;
      opts.push(`<option value="${escapeHtml(p.project)}">${escapeHtml(label)}</option>`);
    });
    if (!seen.has(titleFallback)) {
      const newLbl = en ? `${titleFallback} (new from Film Title)` : `${titleFallback} (neu aus Film-Titel)`;
      opts.unshift(`<option value="${escapeHtml(titleFallback)}">${escapeHtml(newLbl)}</option>`);
    }
    sel.innerHTML = opts.join("");
    if (curSelected && Array.from(sel.options).some((o) => o.value === curSelected)) {
      sel.value = curSelected;
    } else if (sel.options.length > 0) {
      sel.selectedIndex = 0;
    }
    const matched = _h3ScProjectsCache.find((p) => p.project === sel.value);
    if (matched?.resolution) {
      updateH3ScUpscaleLabels(matched.resolution);
    }
  }

  function toggleH3ScNewProjectInput() {
    const inp = vmGetEl("h3ScProjectInput");
    const sel = vmGetEl("h3ScProjectSelect");
    const btn = vmGetEl("btnH3ScNewProject");
    const en = _h3ScIsEn();
    if (!inp || !sel) return;
    const enteringEdit = inp.style.display === "none";
    if (enteringEdit) {
      sel.style.display = "none";
      inp.style.display = "inline-block";
      if (btn) btn.textContent = en ? "✓ OK" : "✓ OK";
      inp.focus();
      inp.select();
    } else {
      const raw = inp.value.trim();
      inp.style.display = "none";
      sel.style.display = "inline-block";
      if (btn) btn.textContent = en ? "+ New" : "+ Neu";
      if (raw) {
        const clean = raw.replace(/[^A-Za-z0-9_-]+/g, "_").replace(/^_+|_+$/g, "") || "default";
        if (!Array.from(sel.options).some((o) => o.value === clean)) {
          const opt = document.createElement("option");
          opt.value = clean;
          opt.textContent = en ? `${clean} (new)` : `${clean} (neu)`;
          sel.insertBefore(opt, sel.firstChild);
        }
        sel.value = clean;
        state.h3ScProjectId = clean;
        saveUiState();
        inp.value = "";
        refreshH3SceneChainPanel(false);
      }
    }
  }

  async function deleteH3ScProject() {
    const en = _h3ScIsEn();
    const projectId = _getH3ScProjectId();
    const meta = _h3ScProjectsCache.find((p) => p.project === projectId);
    if (!meta) {
      showToast(
        en
          ? `Project '${projectId}' has no saved latents to delete.`
          : `Projekt '${projectId}' hat noch keine gespeicherten Latents zum Löschen.`,
        "info"
      );
      return;
    }
    const titleTxt = en ? `Delete "${projectId}"?` : `"${projectId}" löschen?`;
    const msg = en
      ? `All ${meta.draft_count} draft(s) and ${meta.final_count} final meta/pass1.latent file(s) for this chain project will be permanently removed.\nExported MP4 files in your output folder will remain.`
      : `Alle ${meta.draft_count} Draft(s) und ${meta.final_count} Final-Metadaten / pass1.latent-Dateien dieses Ketten-Projekts werden dauerhaft entfernt.\nExportierte MP4-Dateien im Output-Ordner bleiben erhalten.`;
    const ok = await showConfirm({
      icon: "🗑️",
      title: titleTxt,
      message: msg,
      confirmText: en ? "Delete Project" : "Projekt löschen",
      cancelText: en ? "Cancel" : "Abbrechen",
      danger: true,
    });
    if (!ok) return;
    try {
      const resp = await fetch("/api/video/h3_scenes/delete_project", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project: projectId }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((en ? "Delete failed: " : "Löschen fehlgeschlagen: ") + (res?.error || ""), "error");
        return;
      }
      showToast(
        en ? `Chain project '${projectId}' deleted.` : `Ketten-Projekt '${projectId}' gelöscht.`,
        "success"
      );
      await refreshH3ScProjectsDropdown();
      await refreshH3SceneChainPanel(false);
    } catch (err) {
      showToast((en ? "Delete error: " : "Löschfehler: ") + String(err), "error");
    }
  }

  function onH3ScProjectSelectChange() {
    const inp = vmGetEl("h3ScProjectInput");
    if (inp) {
      inp.value = "";
      inp.style.display = "none";
    }
    const sel = vmGetEl("h3ScProjectSelect");
    state.h3ScProjectId = String(sel?.value || "").trim();
    const matched = _h3ScProjectsCache.find((p) => p.project === sel?.value);
    const dirInp = vmGetEl("h3ScProjectDir");
    if (matched) {
      const nextDir = String(matched.project_dir || "").trim();
      state.h3ScProjectDir = nextDir;
      if (dirInp) dirInp.value = nextDir;
    } else if (dirInp && _h3ScProjectsCache.some((p) => p.project_dir && p.project_dir.toLowerCase() === String(dirInp.value || "").trim().toLowerCase())) {
      state.h3ScProjectDir = "";
      dirInp.value = "";
    }
    saveUiState();
    if (matched?.resolution) updateH3ScUpscaleLabels(matched.resolution);
    refreshH3SceneChainPanel(false);
  }

  async function browseH3ScProjectDir() {
    const inp = vmGetEl("h3ScProjectDir");
    const en = _h3ScIsEn();
    try {
      const resp = await fetch("/api/video/h3_scenes/pick_folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ initial: inp?.value || "" }),
      });
      const res = await resp.json();
      if (res?.ok && res.path) {
        if (inp) inp.value = res.path;
        state.h3ScProjectDir = res.path;
        if (res.discovered_project) {
          state.h3ScProjectId = String(res.discovered_project).trim();
          saveUiState();
          await refreshH3ScProjectsDropdown(state.h3ScProjectId);
          await refreshH3SceneChainPanel(false);
          const cnt = Number(res.synced_scenes || 0);
          showToast(
            en
              ? `Project folder set — detected '${state.h3ScProjectId}' (${cnt} scene${cnt === 1 ? "" : "s"}).`
              : `Projektordner gesetzt — '${state.h3ScProjectId}' erkannt (${cnt} Szene${cnt === 1 ? "" : "n"}).`,
            "success"
          );
        } else {
          saveUiState();
          showToast(en ? `Project folder set: ${res.path}` : `Projektordner gesetzt: ${res.path}`, "success");
        }
      }
    } catch (err) {
      showToast((en ? "Folder picker error: " : "Ordner-Dialog-Fehler: ") + String(err), "error");
    }
  }

  function clearH3ScProjectDir() {
    const inp = vmGetEl("h3ScProjectDir");
    if (inp) inp.value = "";
    state.h3ScProjectDir = "";
    saveUiState();
  }

  function closeH3ScPathsModal() {
    const modal = vmGetEl("h3ScPathsModal");
    if (modal) modal.style.display = "none";
  }

  async function openH3ScFolder(kind) {
    const en = _h3ScIsEn();
    try {
      const resp = await fetch("/api/video/h3_scenes/open_path", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: _getH3ScProjectId(),
          project_dir: _getH3ScProjectDir(),
          kind: String(kind || "root"),
        }),
      });
      const res = await resp.json();
      if (!resp.ok || !res?.ok) {
        showToast(res?.error || (en ? "Could not open folder." : "Ordner konnte nicht geöffnet werden."), "error");
      }
    } catch (err) {
      showToast((en ? "Open folder error: " : "Fehler beim Öffnen: ") + String(err), "error");
    }
  }

  async function openH3ScPathsModal() {
    const modal = vmGetEl("vm_h3ScPathsModal") || document.getElementById("vm_h3ScPathsModal");
    const body = document.getElementById("vm_h3ScPathsModalBody");
    const titleEl = document.getElementById("vm_h3ScPathsModalTitle");
    if (!modal || !body) return;
    const en = _h3ScIsEn();
    const projectId = _getH3ScProjectId();
    const projectDir = _getH3ScProjectDir();
    if (titleEl) {
      titleEl.textContent = en
        ? `📁 Storage paths — ${projectId}`
        : `📁 Speicherorte — ${projectId}`;
    }
    body.innerHTML = `<div style="color:var(--mute); padding:6px 0;">${en ? "Loading paths…" : "Lade Pfade…"}</div>`;
    modal.style.display = "flex";
    try {
      const qs = new URLSearchParams({ project: projectId });
      if (projectDir) qs.set("project_dir", projectDir);
      const resp = await fetch(`/api/video/h3_scenes/paths?${qs.toString()}`);
      const res = await resp.json();
      if (!resp.ok || !res?.ok || !res.paths) {
        throw new Error(res?.error || "Failed to load paths");
      }
      const p = res.paths;
      const rows = [];
      if (p.custom) {
        rows.push({
          kind: "root",
          label: en ? "Project Folder" : "Projektordner",
          hint: en ? "Base folder for this project" : "Hauptordner dieses Projekts",
          path: p.root,
        });
      }
      rows.push(
        {
          kind: "drafts",
          label: en ? "Draft Scenes & Draft Film" : "Draft-Szenen & Draft-Film",
          hint: p.draft_chain_name ? `${en ? "Full film:" : "Ganzer Film:"} ${p.draft_chain_name}` : "",
          path: p.drafts,
        },
        {
          kind: "finals",
          label: en ? "Final Scenes & Final Film" : "Finale Szenen & Final-Film",
          hint: p.final_chain_name ? `${en ? "Full film:" : "Ganzer Film:"} ${p.final_chain_name}` : "",
          path: p.finals,
        },
        {
          kind: "latents",
          label: en ? "AV-Latents" : "AV-Latents",
          hint: en ? "Used for seamless scene continuation" : "Für nahtlose Szenen-Fortsetzung",
          path: p.latents,
        },
        {
          kind: "meta",
          label: en ? "Project Metadata" : "Projekt-Metadaten",
          hint: en ? "scene_XXX.meta.json & project config" : "scene_XXX.meta.json & Projekt-Konfiguration",
          path: p.meta,
        }
      );
      const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
      const openLbl = en ? "📂 Open" : "📂 Öffnen";
      body.innerHTML = rows.map((r) => `
        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; padding:8px 10px; border-radius:8px; background:var(--bg); border:1px solid var(--line);">
          <div style="min-width:0; flex:1;">
            <div style="font-weight:600; color:var(--text);">${esc(r.label)}</div>
            <div style="font-family:ui-monospace,Consolas,monospace; font-size:11px; color:var(--accent2); word-break:break-all; margin-top:2px;">${esc(r.path)}</div>
            ${r.hint ? `<div style="font-size:10.5px; color:var(--mute); margin-top:2px;">${esc(r.hint)}</div>` : ""}
          </div>
          <button type="button" class="btn-mini" onclick="openH3ScFolder('${esc(r.kind)}')" style="padding:5px 10px; font-size:11.5px; white-space:nowrap; flex-shrink:0;">${openLbl}</button>
        </div>
      `).join("");
    } catch (err) {
      body.innerHTML = `<div style="color:var(--danger);">${en ? "Error loading paths:" : "Fehler beim Laden der Pfade:"} ${String(err)}</div>`;
    }
  }

  function _getH3ScProjectDir() {
    return String(vmGetEl("h3ScProjectDir")?.value || state.h3ScProjectDir || "").trim();
  }

  function _getH3ScProjectId() {
    const inp = vmGetEl("h3ScProjectInput");
    const sel = vmGetEl("h3ScProjectSelect");
    const raw = (
      (inp && inp.style.display !== "none" && inp.value.trim()) ||
      (sel && sel.value.trim()) ||
      vmGetEl("storyboardTitleInput")?.value ||
      "default"
    ).trim();
    const cleaned = raw.replace(/[^A-Za-z0-9_-]+/g, "_").replace(/^_+|_+$/g, "") || "default";
    return cleaned;
  }

  let _h3ScPollTimer = null;
  let _h3ScBtnProg = null;
  const _h3ScRerollQueue = [];
  let _h3ScActiveRerollScene = 0;

  function _renderH3RerollQueue() {
    const wrap = vmGetEl("h3ScRerollQueueWrap");
    const title = vmGetEl("h3ScRerollQueueTitle");
    const list = vmGetEl("h3ScRerollQueueList");
    const clearBtn = vmGetEl("btnH3ScClearQueue");
    if (!wrap || !list) return;
    const en = _h3ScIsEn();
    const hasActive = _h3ScActiveRerollScene > 0 && _h3ScPollTimer !== null;
    const pendingCount = _h3ScRerollQueue.length;
    if (!hasActive && pendingCount === 0) {
      wrap.style.display = "none";
      list.innerHTML = "";
      return;
    }
    wrap.style.display = "block";
    if (title) {
      title.textContent = en
        ? `⏳ Reroll Queue (${pendingCount} waiting)`
        : `⏳ Reroll-Warteschlange (${pendingCount} wartend)`;
    }
    if (clearBtn) {
      clearBtn.textContent = en ? "Clear" : "Leeren";
      clearBtn.style.display = pendingCount > 0 ? "inline-flex" : "none";
    }
    const chips = [];
    if (hasActive) {
      chips.push(
        `<span style="display:inline-flex;align-items:center;gap:4px;padding:2px 7px;border-radius:999px;border:1px solid rgba(74,222,128,0.5);background:rgba(74,222,128,0.14);color:#86efac;font-size:10.5px;">🔄 #${_h3ScActiveRerollScene} ${en ? "running" : "läuft"}</span>`
      );
    }
    _h3ScRerollQueue.forEach((item) => {
      chips.push(
        `<span style="display:inline-flex;align-items:center;gap:4px;padding:2px 6px;border-radius:999px;border:1px solid rgba(168,85,247,0.45);background:rgba(168,85,247,0.16);color:#e9d5ff;font-size:10.5px;">#${item.sceneIndex} <button type="button" onclick="removeH3RerollQueueItem(${item.sceneIndex})" style="border:none;background:transparent;color:#fca5a5;cursor:pointer;padding:0 2px;font-size:11px;line-height:1;" title="${escapeHtml(en ? "Remove from queue" : "Aus Warteschlange entfernen")}">×</button></span>`
      );
    });
    list.innerHTML = chips.join("");
  }

  function removeH3RerollQueueItem(sceneIndex) {
    const targetIdx = Math.max(1, parseInt(sceneIndex, 10) || 1);
    const pos = _h3ScRerollQueue.findIndex((x) => x.sceneIndex === targetIdx);
    if (pos >= 0) {
      _h3ScRerollQueue.splice(pos, 1);
      _renderH3RerollQueue();
    }
  }

  function clearH3RerollQueue() {
    _h3ScRerollQueue.length = 0;
    _renderH3RerollQueue();
  }

  let _h3ScActiveRenderingScene = 0;

  function _applyH3CardSelectionStyles() {
    const box = vmGetEl("h3ScListBox");
    if (!box) return;
    box.querySelectorAll("[data-h3sc-card]").forEach((el) => {
      const cid = parseInt(el.getAttribute("data-h3sc-card"), 10) || 0;
      const isRendering = _h3ScActiveRenderingScene > 0 && cid === _h3ScActiveRenderingScene;
      const isMulti = cid > 0 && _h3ScSelectedScenes.has(cid);
      const isAct = cid === _h3ScActivePreviewScene;
      if (isRendering) {
        el.style.borderColor = "var(--accent)";
        el.style.boxShadow = "0 0 0 1px var(--accent), 0 0 14px color-mix(in srgb, var(--accent) 45%, transparent)";
        el.style.background = "color-mix(in srgb, var(--accent) 14%, transparent)";
      } else if (isMulti) {
        el.style.borderColor = "#a855f7";
        el.style.boxShadow = "0 0 0 1px rgba(168,85,247,0.75)";
        el.style.background = "rgba(168,85,247,0.16)";
      } else if (isAct) {
        el.style.borderColor = "var(--accent2)";
        el.style.boxShadow = "";
        el.style.background = "rgba(74,222,128,0.08)";
      } else if (el.dataset.h3scBaseBorder) {
        el.style.borderColor = el.dataset.h3scBaseBorder;
        el.style.boxShadow = "";
        el.style.background = el.dataset.h3scBaseBg || "";
      } else {
        el.style.borderColor = "rgba(255,255,255,0.09)";
        el.style.boxShadow = "";
        el.style.background = "rgba(255,255,255,0.03)";
      }
    });
  }

  function _highlightH3RenderingCard(sceneIndex) {
    const idx = Math.max(0, parseInt(sceneIndex, 10) || 0);
    _h3ScActiveRenderingScene = idx;
    _applyH3CardSelectionStyles();
  }

  function _processNextH3RerollQueueItem() {
    if (_h3ScPollTimer !== null) return;
    if (!_h3ScRerollQueue.length) {
      _renderH3RerollQueue();
      return;
    }
    const next = _h3ScRerollQueue.shift();
    _renderH3RerollQueue();
    if (next && next.sceneIndex > 0) {
      _startH3SceneRerollNow(next.sceneIndex);
    }
  }

  function _pollH3SceneChainJob(label = "H3 Scene Manager", focusSceneIndex = 0) {
    if (_h3ScPollTimer) clearInterval(_h3ScPollTimer);
    if (_h3ScBtnProg) {
      try { _h3ScBtnProg.stop(); } catch (_) {}
      _h3ScBtnProg = null;
    }
    const runStatus = vmGetEl("h3ScRunStatus");
    const btnDraft = vmGetEl("btnH3ScRenderDraft");
    const btnFin = vmGetEl("btnH3ScFinalize");
    if (runStatus) {
      runStatus.style.display = "block";
      runStatus.style.color = "var(--accent2)";
      runStatus.textContent = `⏳ ${label}...`;
    }
    if (btnDraft) btnDraft.disabled = true;
    if (btnFin) btnFin.disabled = true;
    if (typeof beginVmButtonProgress === "function") {
      _h3ScBtnProg = beginVmButtonProgress({
        btnId: "btnRenderAll",
        fillId: "btnRenderAllFill",
        textId: "btnRenderAllText",
        cancelId: "btnCancelStoryboard",
        labelKey: "renderAll",
        initialStage: label,
      });
    }

    let lastH3ScRev = null;
    let lastStageSceneIdx = null;
    let h3ScAutoRefreshing = false;
    const _triggerLiveH3Refresh = () => {
      if (h3ScAutoRefreshing) return;
      h3ScAutoRefreshing = true;
      Promise.resolve(refreshH3SceneChainPanel(false))
        .then(() => { if (_h3ScActiveRenderingScene > 0) _highlightH3RenderingCard(_h3ScActiveRenderingScene); })
        .catch(() => {})
        .finally(() => { h3ScAutoRefreshing = false; });
    };

    if (focusSceneIndex > 0) {
      _highlightH3RenderingCard(focusSceneIndex);
    }

    _h3ScPollTimer = setInterval(async () => {
      try {
        const resp = await fetch("/api/video/jobs/active");
        const job = await resp.json();
        const pct = Math.max(0, Math.min(100, Number(job.progress_pct || 0)));
        const stageText = job.stage ? `${label} · ${job.stage}` : label;
        if (_h3ScBtnProg) _h3ScBtnProg.update(pct, stageText);
        if (job.is_running) {
          const mCur = String(job.stage || "").match(/(?:Szene|Scene)\s+#(\d+)/i);
          if (mCur) {
            _highlightH3RenderingCard(Number(mCur[1]));
          } else if (_h3ScActiveRerollScene > 0) {
            _highlightH3RenderingCard(_h3ScActiveRerollScene);
          }
        }
        if (runStatus) {
          if (job.is_running) {
            runStatus.style.color = "var(--accent2)";
            runStatus.textContent = `⏳ ${pct}% · ${job.stage || "Rendere..."}`;
            if (typeof job.h3sc_rev === "number") {
              if (lastH3ScRev === null) {
                lastH3ScRev = job.h3sc_rev;
              } else if (job.h3sc_rev !== lastH3ScRev) {
                lastH3ScRev = job.h3sc_rev;
                _triggerLiveH3Refresh();
              }
            } else {
              const mStage = String(job.stage || "").match(/Szene\s+#(\d+)/i);
              if (mStage) {
                const curIdx = Number(mStage[1]);
                if (lastStageSceneIdx === null) {
                  lastStageSceneIdx = curIdx;
                } else if (curIdx !== lastStageSceneIdx) {
                  lastStageSceneIdx = curIdx;
                  _triggerLiveH3Refresh();
                }
              }
            }
          } else if (job.error) {
            runStatus.style.color = "var(--danger)";
            runStatus.textContent = `❌ ${job.error}`;
          } else {
            const en = _h3ScIsEn();
            if (typeof window._vmSetLastRenderPill === "function" && (job.elapsed_sec > 0 || job.duration_formatted)) {
              const modeTag = job.mode === "h3sc_draft"
                ? "Pass 1 Draft"
                : (job.mode === "h3sc_finalize" ? "Pass 2 Final" : "H3 Chain");
              window._vmSetLastRenderPill(job.elapsed_sec || 0, job.duration_formatted || "", _getH3ScProjectId(), modeTag);
            }
            runStatus.style.color = "#4ade80";
            const outUrl = job.output_file ? String(job.output_file) : "";
            const outLink = outUrl
              ? ` · <a href="${escapeHtml(outUrl)}" target="_blank" style="color:var(--accent2);">${en ? "Open video" : "Film öffnen"}</a> · <a href="#" onclick="playClip(${escapeHtml(JSON.stringify(outUrl))}, true); return false;" style="color:#4ade80;">🎬 ${en ? "Play in Player" : "Im Player"}</a>`
              : "";
            const warnText = job.warning ? String(job.warning).trim() : "";
            if (warnText) {
              runStatus.style.color = "#f59e0b";
              runStatus.innerHTML = `⚠️ ${en ? "Done with audio warning" : "Fertig mit Audio-Warnung"}${job.duration_formatted ? ` (${escapeHtml(job.duration_formatted)})` : ""}${outLink}<br><span style="font-size:11px; color:#fbbf24;">${escapeHtml(warnText)}</span>`;
              showToast(warnText, "warning", 9000);
            } else {
              runStatus.style.color = "#4ade80";
              runStatus.innerHTML = `✅ ${en ? "Done" : "Fertig"}${job.duration_formatted ? ` (${escapeHtml(job.duration_formatted)})` : ""}${outLink}`;
            }
            if (outUrl) {
              const player = vmGetEl("studioVideoPlayer");
              if (player) {
                player.src = outUrl;
                player.load();
              }
            }
          }
        }
        if (!job.is_running) {
          clearInterval(_h3ScPollTimer);
          _h3ScPollTimer = null;
          _h3ScActiveRerollScene = 0;
          _highlightH3RenderingCard(0);
          if (_h3ScBtnProg) {
            try { _h3ScBtnProg.stop(); } catch (_) {}
            _h3ScBtnProg = null;
          }
          if (btnDraft) btnDraft.disabled = false;
          if (btnFin) btnFin.disabled = false;
          await refreshH3SceneChainPanel(false, (!job.error && focusSceneIndex > 0) ? focusSceneIndex : 0);
          _renderH3RerollQueue();
          if (!job.error && _h3ScRerollQueue.length > 0) {
            setTimeout(() => _processNextH3RerollQueueItem(), 250);
          }
        }
      } catch (_e) {}
    }, 1500);
  }

  let _h3ScResumeInFlight = false;
  async function _resumeH3SceneChainJobIfRunning() {
    if (_h3ScPollTimer !== null || _h3ScResumeInFlight) return;
    _h3ScResumeInFlight = true;
    try {
      const resp = await fetch("/api/video/jobs/active");
      if (!resp.ok) return;
      const job = await resp.json();
      if (!job || !job.is_running) return;
      const mode = String(job.mode || "");
      if (mode !== "h3sc_draft" && mode !== "h3sc_finalize") return;
      if (_h3ScPollTimer !== null) return;
      const label = mode === "h3sc_finalize" ? "Pass 2 Finalize" : "Pass 1 Draft";
      const mCur = String(job.stage || "").match(/(?:Szene|Scene)\s+#(\d+)/i);
      const focusIdx = mCur ? Number(mCur[1]) : 0;
      _pollH3SceneChainJob(label, focusIdx);
      const runStatus = vmGetEl("h3ScRunStatus");
      const pct = Math.max(0, Math.min(100, Number(job.progress_pct || 0)));
      if (runStatus) {
        runStatus.style.display = "block";
        runStatus.style.color = "var(--accent2)";
        runStatus.textContent = `⏳ ${pct}% · ${job.stage || label}`;
      }
      if (_h3ScBtnProg) {
        const stageText = job.stage ? `${label} · ${job.stage}` : label;
        _h3ScBtnProg.update(pct, stageText);
      }
    } catch (_e) {
    } finally {
      _h3ScResumeInFlight = false;
    }
  }

  async function startH3SceneChainDraft() {
    const projectId = _getH3ScProjectId();
    const audioBaseStart = parseFloat(state.obvpmAudio?.startSec || "0") || 0;
    let runningAudioSec = audioBaseStart;
    const enabledScenes = (state.scenes || [])
      .map((sc, i) => {
        const dur = Math.max(1.0, Math.min(60.0, parseFloat(sc.duration || 5.0) || 5.0));
        const scAudioStart = Math.round(runningAudioSec * 1000) / 1000;
        runningAudioSec += dur;
        return { ...sc, scene_index: Number(sc.id || (i + 1)), audio_start: scAudioStart };
      })
      .filter((sc) => sc.enabled !== false && String(sc.prompt || "").trim());
    if (!enabledScenes.length) {
      showToast(
        _h3ScIsEn()
          ? "No enabled scenes with a prompt found."
          : "Keine aktivierten Szenen mit Prompt gefunden.",
        "warning"
      );
      return;
    }
    const resolution = String(vmGetEl("h3ScDraftRes")?.value || "480p");
    const draftTurboMode = String(vmGetEl("h3ScDraftTurboMode")?.value || "pdd_acc");
    const overlapFrames = parseInt(vmGetEl("h3ScOverlap")?.value || "13", 10);
    const fps = parseInt(vmGetEl("selFps")?.value || "24", 10) || 24;
    const baseSeed = parseInt(vmGetEl("videoSeed")?.value || "424242", 10) || 424242;
    const randomSeed = !!vmGetEl("chkRandomSeed")?.checked;
    const platoKey = getH3PlatoKey();
    const h3ChunkFfn = !!vmGetEl("chkH3ChunkFfn")?.checked;
    const h3FusedMod = !!vmGetEl("chkH3FusedMod")?.checked;
    const refpacks = Array.isArray(state.storyboardRefpacks) ? state.storyboardRefpacks : [];

    try {
      const resp = await fetch("/api/video/h3_scenes/render_draft", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          scenes: enabledScenes,
          resolution,
          fps,
          turbo_mode: draftTurboMode,
          seed: baseSeed,
          random_seed: randomSeed,
          overlap_frames: Number.isFinite(overlapFrames) ? overlapFrames : 13,
          preview_crf: 24,
          plato_key: platoKey,
          h3_chunk_ffn: h3ChunkFfn,
          h3_fused_mod: h3FusedMod,
          refpacks,
          stitch_preview: true,
          profile: String(vmGetEl("h3ScProfile")?.value || ""),
          master_audio: state.obvpmAudio?.replaceFinal ? String(state.obvpmAudio?.file || "") : "",
          master_audio_start: parseFloat(state.obvpmAudio?.startSec || "0") || 0,
          master_audio_isolate_vocals: vmGetEl("obvpmAudioIsolateVocals") ? Boolean(vmGetEl("obvpmAudioIsolateVocals").checked) : !!state.obvpmAudio?.isolateVocals,
          project_dir: _getH3ScProjectDir(),
        }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast(
          (_h3ScIsEn() ? "Pass 1 Draft failed: " : "Pass 1 Draft fehlgeschlagen: ") + (res?.error || (_h3ScIsEn() ? "Unknown error" : "Unbekannter Fehler")),
          "error"
        );
        return;
      }
      showToast(
        _h3ScIsEn()
          ? `Pass 1 Draft started (${enabledScenes.length} scenes, ${resolution}).`
          : `Pass 1 Draft gestartet (${enabledScenes.length} Szenen, ${resolution}).`,
        "success"
      );
      _pollH3SceneChainJob(`Pass 1 Draft (${enabledScenes.length} ${_h3ScIsEn() ? "scenes" : "Szenen"} · ${resolution})`);
    } catch (err) {
      showToast((_h3ScIsEn() ? "Pass 1 error: " : "Pass 1 Fehler: ") + String(err), "error");
    }
  }

  async function startH3SceneChainFinalize() {
    const projectId = _getH3ScProjectId();
    const upscaleScale = parseFloat(vmGetEl("h3ScUpscaleScale")?.value || "1.5") || 1.5;
    const denoise = parseFloat(vmGetEl("h3ScDenoise")?.value || "0.45") || 0.45;
    const crf = parseInt(vmGetEl("h3ScFinalCrf")?.value || "14", 10) || 14;
    const finalExport = String(vmGetEl("h3ScFinalExport")?.value || "original");
    const scope = String(vmGetEl("h3ScFinalizeScope")?.value || "approved").trim().toLowerCase();
    const en = _h3ScIsEn();
    const platoKey = getH3PlatoKey();
    const masterAudio = state.obvpmAudio?.replaceFinal ? String(state.obvpmAudio?.file || "") : "";
    const masterAudioStart = parseFloat(state.obvpmAudio?.startSec || "0") || 0;

    const draftScenes = (Array.isArray(_h3ScScenesCache) ? _h3ScScenesCache : []).filter((m) => !!m.pass1_latent);
    let sceneIndices = [];
    if (scope === "approved") {
      sceneIndices = draftScenes
        .filter((m) => !!m.approved)
        .map((m) => Number(m.scene_index || 0))
        .filter((n) => n > 0);
      if (!sceneIndices.length) {
        showToast(
          en
            ? "No approved (✅) scenes with a Pass-1 latent found. Approve scenes first or switch the Scenes selector."
            : "Keine freigegebenen (✅) Szenen mit Pass-1-Latent gefunden. Erst Szenen freigeben oder die Szenen-Auswahl umstellen.",
          "warning"
        );
        return;
      }
    } else if (scope === "selected") {
      if (_h3ScSelectedScenes.size > 0) {
        const wanted = Array.from(_h3ScSelectedScenes).filter((n) => n > 0).sort((a, b) => a - b);
        sceneIndices = wanted.filter((id) => draftScenes.some((m) => Number(m.scene_index || 0) === id));
        if (!sceneIndices.length) {
          showToast(
            en
              ? "None of the selected scenes have a Pass-1 latent yet."
              : "Keine der ausgewählten Szenen hat bereits ein Pass-1-Latent.",
            "warning"
          );
          return;
        }
      } else {
        const actIdx = Number(_h3ScActivePreviewScene || 0);
        const exists = actIdx > 0 && draftScenes.some((m) => Number(m.scene_index || 0) === actIdx);
        if (!exists) {
          showToast(
            en
              ? "Click a scene card first (or Ctrl+Click multiple) to select scenes for Pass 2."
              : "Klicke zuerst eine Szenen-Karte an (oder STRG+Klick für mehrere), um Szenen für Pass 2 auszuwählen.",
            "warning"
          );
          return;
        }
        sceneIndices = [actIdx];
      }
    }

    try {
      const sceneDurations = {};
      if (Array.isArray(state.scenes)) {
        state.scenes.forEach((sc, i) => {
          const d = parseFloat(sc?.duration);
          if (Number.isFinite(d) && d > 0) {
            sceneDurations[String(i + 1)] = d;
          }
        });
      }
      const payload = {
        project: projectId,
        upscale_scale: upscaleScale,
        denoise,
        crf,
        final_export: finalExport,
        use_latent_upscaler: true,
        latent_upscaler_engine: String(vmGetEl("h3ScUpscalerEngine")?.value || "auto"),
        keep_draft_audio: true,
        plato_key: platoKey,
        refpacks: Array.isArray(state.storyboardRefpacks) ? state.storyboardRefpacks : [],
        master_audio: masterAudio,
        master_audio_start: masterAudioStart,
        project_dir: _getH3ScProjectDir(),
        profile: String(vmGetEl("h3ScProfile")?.value || ""),
        scene_durations: sceneDurations,
      };
      if (sceneIndices.length) {
        payload.scene_indices = sceneIndices;
      }
      const resp = await fetch("/api/video/h3_scenes/finalize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((_h3ScIsEn() ? "Pass 2 Finalize failed: " : "Pass 2 Finalize fehlgeschlagen: ") + (res?.error || ""), "error");
        return;
      }
      const expTag = finalExport === "1080p" ? " → 1080p" : "";
      showToast(
        _h3ScIsEn()
          ? `Pass 2 Finalize started (${res.count} scenes, ${upscaleScale}×${expTag}).`
          : `Pass 2 Finalize gestartet (${res.count} Szenen, ${upscaleScale}×${expTag}).`,
        "success"
      );
      _pollH3SceneChainJob(`Pass 2 Finalize (${res.count} ${_h3ScIsEn() ? "scenes" : "Szenen"} · ${upscaleScale}×${expTag})`);
    } catch (err) {
      showToast((_h3ScIsEn() ? "Pass 2 error: " : "Pass 2 Fehler: ") + String(err), "error");
    }
  }

  let _h3ScActivePreviewScene = 0;
  const _h3ScSelectedScenes = new Set();

  function handleH3SceneCardClick(event, sceneIndex, url, label) {
    const idx = Number(sceneIndex || 0);
    if (idx > 0 && event && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      event.stopPropagation();
      if (_h3ScSelectedScenes.size === 0 && _h3ScActivePreviewScene > 0) {
        _h3ScSelectedScenes.add(_h3ScActivePreviewScene);
      }
      if (_h3ScSelectedScenes.has(idx)) {
        _h3ScSelectedScenes.delete(idx);
      } else {
        _h3ScSelectedScenes.add(idx);
      }
      _applyH3CardSelectionStyles();
      _updateH3ScFinalizeScopeLabels();
      return;
    }
    if (_h3ScSelectedScenes.size > 0) {
      _h3ScSelectedScenes.clear();
    }
    if (url) {
      previewH3SceneInline(idx, url, label, false);
    } else {
      _applyH3CardSelectionStyles();
      _updateH3ScFinalizeScopeLabels();
    }
  }

  function openH3SceneLightbox() {
    const inlineVid = vmGetEl("h3ScInlineVideo");
    const inlineLbl = vmGetEl("h3ScInlineLabel");
    const modal = vmGetEl("h3ScLightbox");
    const modalVid = vmGetEl("h3ScLightboxVideo");
    const modalLbl = vmGetEl("h3ScLightboxLabel");
    if (!modal || !modalVid || !inlineVid) return;
    const src = inlineVid.currentSrc || inlineVid.getAttribute("src") || "";
    if (!src) return;
    const t = Number.isFinite(inlineVid.currentTime) ? inlineVid.currentTime : 0;
    const wasPlaying = !inlineVid.paused && !inlineVid.ended;
    inlineVid.pause();
    if (modalLbl) modalLbl.textContent = inlineLbl ? inlineLbl.textContent : "Preview";
    modalVid.src = src;
    modalVid.load();
    modalVid.addEventListener("loadedmetadata", () => {
      try { modalVid.currentTime = t; } catch (_) {}
      if (wasPlaying) modalVid.play().catch(() => {});
    }, { once: true });
    modal.style.display = "flex";
    if (!modal.dataset.escBound) {
      modal.dataset.escBound = "1";
      document.addEventListener("keydown", (ev) => {
        if (ev.key === "Escape" && modal.style.display !== "none") {
          closeH3SceneLightbox();
        }
      });
    }
  }

  function closeH3SceneLightbox() {
    const inlineVid = vmGetEl("h3ScInlineVideo");
    const modal = vmGetEl("h3ScLightbox");
    const modalVid = vmGetEl("h3ScLightboxVideo");
    if (!modal || !modalVid) return;
    const t = Number.isFinite(modalVid.currentTime) ? modalVid.currentTime : 0;
    modalVid.pause();
    modalVid.removeAttribute("src");
    modalVid.load();
    modal.style.display = "none";
    if (inlineVid && inlineVid.getAttribute("src")) {
      try { inlineVid.currentTime = t; } catch (_) {}
    }
  }

  function previewH3SceneInline(sceneIndex, url, label = "", autoplay = false) {
    const wrap = vmGetEl("h3ScInlinePlayerWrap");
    const vid = vmGetEl("h3ScInlineVideo");
    const lbl = vmGetEl("h3ScInlineLabel");
    const openTab = vmGetEl("h3ScInlineOpenTab");
    if (!wrap || !vid || !url) return;
    const en = _h3ScIsEn();
    _h3ScActivePreviewScene = Number(sceneIndex || 0);
    _updateH3ScFinalizeScopeLabels();
    wrap.style.display = "block";
    if (lbl) lbl.textContent = label || `${en ? "Scene" : "Szene"} #${_h3ScActivePreviewScene}`;
    if (openTab) openTab.dataset.url = String(url);
    if (vid.getAttribute("src") !== String(url)) {
      vid.src = String(url);
      vid.load();
    }
    if (autoplay) {
      vid.play().catch(() => {});
    }
    _applyH3CardSelectionStyles();
  }

  async function toggleH3SceneApproved(sceneIndex, nextApproved) {
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    try {
      const resp = await fetch("/api/video/h3_scenes/set_approved", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          scene_index: Number(sceneIndex),
          approved: Boolean(nextApproved),
        }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((en ? "Approve update failed: " : "Freigabe fehlgeschlagen: ") + (res?.error || ""), "error");
        return;
      }
      showToast(
        nextApproved
          ? (en ? `Scene #${sceneIndex} approved & locked.` : `Szene #${sceneIndex} freigegeben & gesperrt.`)
          : (en ? `Scene #${sceneIndex} unlocked.` : `Szene #${sceneIndex} wieder entsperrt.`),
        "success"
      );
      await refreshH3SceneChainPanel(false);
    } catch (err) {
      showToast((en ? "Approve error: " : "Freigabe-Fehler: ") + String(err), "error");
    }
  }

  async function setH3ScenesApprovedBulk(mode) {
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    const normMode = String(mode || "").trim().toLowerCase();
    if (normMode !== "all" && normMode !== "none") return;
    try {
      const resp = await fetch("/api/video/h3_scenes/set_approved", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          mode: normMode,
        }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((en ? "Approve update failed: " : "Freigabe fehlgeschlagen: ") + (res?.error || ""), "error");
        return;
      }
      showToast(
        normMode === "all"
          ? (en ? `All ${res.total} scenes approved & locked.` : `Alle ${res.total} Szenen freigegeben & gesperrt.`)
          : (en ? `All ${res.total} scenes unlocked.` : `Alle ${res.total} Szenen entsperrt.`),
        "success"
      );
      await refreshH3SceneChainPanel(false);
    } catch (err) {
      showToast((en ? "Approve error: " : "Freigabe-Fehler: ") + String(err), "error");
    }
  }

  async function applyH3SceneApproveRange() {
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    const fromVal = Math.max(1, parseInt(vmGetEl("h3ScApproveFrom")?.value || "1", 10) || 1);
    const toVal = Math.max(fromVal, parseInt(vmGetEl("h3ScApproveTo")?.value || String(fromVal), 10) || fromVal);
    try {
      const resp = await fetch("/api/video/h3_scenes/set_approved", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          mode: "range",
          from_scene: fromVal,
          to_scene: toVal,
        }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((en ? "Approve range failed: " : "Freigabe-Bereich fehlgeschlagen: ") + (res?.error || ""), "error");
        return;
      }
      showToast(
        en
          ? `Approved scenes set to #${fromVal}–#${toVal} (${res.approved_count} ✅).`
          : `Freigabe auf Szenen #${fromVal}–#${toVal} gesetzt (${res.approved_count} ✅).`,
        "success"
      );
      await refreshH3SceneChainPanel(false);
    } catch (err) {
      showToast((en ? "Approve error: " : "Freigabe-Fehler: ") + String(err), "error");
    }
  }

  async function setH3SceneProfile(sceneIndex, val) {
    const projectId = _getH3ScProjectId();
    const prof = String(val || "").trim().toLowerCase();
    try {
      const resp = await fetch("/api/video/h3_scenes/save_meta", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          scene_index: Number(sceneIndex),
          meta: { d_premium_profile: prof },
        }),
      });
      const res = await resp.json();
      if (res?.ok && Array.isArray(_h3ScScenesCache)) {
        const hit = _h3ScScenesCache.find((x) => Number(x.scene_index) === Number(sceneIndex));
        if (hit) hit.d_premium_profile = prof;
      }
    } catch (_) {}
  }
  window.setH3SceneProfile = setH3SceneProfile;

  async function previewH3SceneSeam(sceneIndex) {
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    const idx = Math.max(2, parseInt(sceneIndex, 10) || 2);
    try {
      showToast(
        en ? `Building 3 s seam preview #${idx - 1} → #${idx}...` : `Erstelle 3-s-Übergang #${idx - 1} → #${idx}...`,
        "info"
      );
      const resp = await fetch("/api/video/h3_scenes/seam_preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          scene_index: idx,
          half_sec: 1.5,
        }),
      });
      const res = await resp.json();
      if (!res?.ok || !res.url) {
        showToast((en ? "Seam preview failed: " : "Übergangs-Vorschau fehlgeschlagen: ") + (res?.error || ""), "error");
        return;
      }
      previewH3SceneInline(
        idx,
        res.url,
        en ? `Seam #${res.scene_from} → #${res.scene_to} (${res.duration} s)` : `Übergang #${res.scene_from} → #${res.scene_to} (${res.duration} s)`,
        false
      );
    } catch (err) {
      showToast((en ? "Seam preview error: " : "Übergangs-Fehler: ") + String(err), "error");
    }
  }

  async function selectH3SceneTake(sceneIndex, takeId) {
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    const tid = parseInt(takeId, 10);
    if (!Number.isFinite(tid) || tid <= 0) return;
    try {
      const resp = await fetch("/api/video/h3_scenes/select_take", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          scene_index: Number(sceneIndex),
          take_id: tid,
        }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((en ? "Could not switch take: " : "Take-Wechsel fehlgeschlagen: ") + (res?.error || ""), "error");
        return;
      }
      const prevUrl = res.meta?.preview_url || "";
      if (prevUrl) {
        previewH3SceneInline(
          sceneIndex,
          prevUrl,
          `${en ? "Scene" : "Szene"} #${sceneIndex} · Take ${tid} · Draft`,
          false
        );
      }
      showToast(
        en ? `Scene #${sceneIndex}: Take ${tid} active.` : `Szene #${sceneIndex}: Take ${tid} aktiv.`,
        "success"
      );
      await refreshH3SceneChainPanel(false);
    } catch (err) {
      showToast((en ? "Take switch error: " : "Take-Wechsel-Fehler: ") + String(err), "error");
    }
  }

  async function deleteH3SceneTake(sceneIndex, takeId) {
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    const tid = parseInt(takeId, 10);
    if (!Number.isFinite(tid) || tid <= 0) return;
    const msg = en
      ? `Delete Take ${tid} of Scene #${sceneIndex} permanently (including latent & draft video)?`
      : `Take ${tid} von Szene #${sceneIndex} endgültig löschen (inkl. Latent & Draft-Video)?`;
    if (!window.confirm(msg)) return;
    try {
      const resp = await fetch("/api/video/h3_scenes/delete_take", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          scene_index: Number(sceneIndex),
          take_id: tid,
        }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((en ? "Could not delete take: " : "Take konnte nicht gelöscht werden: ") + (res?.error || ""), "error");
        return;
      }
      const nextTake = Number(res.active_take || 0);
      const prevUrl = res.meta?.preview_url || "";
      if (prevUrl && _h3ScActivePreviewScene === Number(sceneIndex)) {
        previewH3SceneInline(
          sceneIndex,
          prevUrl,
          `${en ? "Scene" : "Szene"} #${sceneIndex}${nextTake ? ` · Take ${nextTake}` : ""} · Draft`,
          false
        );
      }
      showToast(
        en ? `Scene #${sceneIndex}: Take ${tid} deleted.` : `Szene #${sceneIndex}: Take ${tid} gelöscht.`,
        "success"
      );
      await refreshH3SceneChainPanel(false);
    } catch (err) {
      showToast((en ? "Delete take error: " : "Fehler beim Löschen des Takes: ") + String(err), "error");
    }
  }

  async function deleteH3Scene(sceneIndex) {
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    const idx = Math.max(1, parseInt(sceneIndex, 10) || 0);
    if (idx <= 0) return;
    const ok = await showConfirm({
      icon: "🗑️",
      title: en ? `Delete Scene #${idx}?` : `Szene #${idx} löschen?`,
      message: en
        ? `Scene #${idx} in '${projectId}' will be permanently deleted (including all takes, latents, and draft videos).`
        : `Szene #${idx} in '${projectId}' wird endgültig gelöscht (inkl. aller Takes, Latents und Draft-Videos).`,
      confirmText: en ? "Delete Scene" : "Szene löschen",
      cancelText: en ? "Cancel" : "Abbrechen",
      danger: true,
    });
    if (!ok) return;
    try {
      const resp = await fetch("/api/video/h3_scenes/delete_scene", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          scene_index: idx,
        }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((en ? "Could not delete scene: " : "Szene konnte nicht gelöscht werden: ") + (res?.error || ""), "error");
        return;
      }
      if (_h3ScActivePreviewScene === idx) {
        _h3ScActivePreviewScene = 0;
        const vid = vmGetEl("h3ScInlineVideo");
        if (vid) {
          vid.pause();
          vid.removeAttribute("src");
          vid.load();
        }
      }
      showToast(
        en ? `Scene #${idx} deleted.` : `Szene #${idx} gelöscht.`,
        "success"
      );
      await refreshH3ScProjectsDropdown();
      await refreshH3SceneChainPanel(false);
    } catch (err) {
      showToast((en ? "Delete scene error: " : "Fehler beim Löschen der Szene: ") + String(err), "error");
    }
  }

  async function rerollH3SceneTake(sceneIndex) {
    const en = _h3ScIsEn();
    const targetIdx = Math.max(1, parseInt(sceneIndex, 10) || 1);
    if (_h3ScPollTimer !== null) {
      if (targetIdx === _h3ScActiveRerollScene) {
        showToast(
          en ? `Scene #${targetIdx} is already rerolling.` : `Szene #${targetIdx} wird gerade gerendert.`,
          "info"
        );
        return;
      }
      if (_h3ScRerollQueue.some((x) => x.sceneIndex === targetIdx)) {
        showToast(
          en ? `Scene #${targetIdx} is already in the queue.` : `Szene #${targetIdx} steht bereits in der Warteschlange.`,
          "info"
        );
        return;
      }
      _h3ScRerollQueue.push({
        sceneIndex: targetIdx,
        projectId: _getH3ScProjectId(),
        projectDir: _getH3ScProjectDir(),
      });
      _renderH3RerollQueue();
      showToast(
        en
          ? `Added Scene #${targetIdx} to reroll queue (#${_h3ScRerollQueue.length}).`
          : `Szene #${targetIdx} in die Reroll-Warteschlange eingereiht (#${_h3ScRerollQueue.length}).`,
        "success"
      );
      return;
    }
    await _startH3SceneRerollNow(targetIdx);
  }

  async function _startH3SceneRerollNow(sceneIndex) {
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    const targetIdx = Math.max(1, parseInt(sceneIndex, 10) || 1);
    const audioBaseStart = parseFloat(state.obvpmAudio?.startSec || "0") || 0;
    let runningAudioSec = audioBaseStart;
    let liveScene = null;
    for (let i = 0; i < (state.scenes || []).length; i++) {
      const sc = state.scenes[i];
      const dur = Math.max(1.0, Math.min(60.0, parseFloat(sc.duration || 5.0) || 5.0));
      const scIdx = Number(sc.id || (i + 1));
      if (scIdx === targetIdx) {
        liveScene = { ...sc, scene_index: scIdx, audio_start: Math.round(runningAudioSec * 1000) / 1000 };
        break;
      }
      runningAudioSec += dur;
    }

    const resolution = String(vmGetEl("h3ScDraftRes")?.value || "480p");
    const draftTurboMode = String(vmGetEl("h3ScDraftTurboMode")?.value || "pdd_acc");
    const overlapFrames = parseInt(vmGetEl("h3ScOverlap")?.value || "13", 10);
    const fps = parseInt(vmGetEl("selFps")?.value || "24", 10) || 24;
    const platoKey = getH3PlatoKey();
    const h3ChunkFfn = !!vmGetEl("chkH3ChunkFfn")?.checked;
    const h3FusedMod = !!vmGetEl("chkH3FusedMod")?.checked;
    const refpacks = Array.isArray(state.storyboardRefpacks) ? state.storyboardRefpacks : [];

    try {
      const resp = await fetch("/api/video/h3_scenes/reroll_scene", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project: projectId,
          scene_index: targetIdx,
          scene: liveScene || undefined,
          resolution,
          fps,
          turbo_mode: draftTurboMode,
          random_seed: true,
          overlap_frames: Number.isFinite(overlapFrames) ? overlapFrames : 13,
          preview_crf: 24,
          plato_key: platoKey,
          h3_chunk_ffn: h3ChunkFfn,
          h3_fused_mod: h3FusedMod,
          refpacks,
          profile: String(vmGetEl("h3ScProfile")?.value || ""),
          master_audio: state.obvpmAudio?.replaceFinal ? String(state.obvpmAudio?.file || "") : "",
          master_audio_start: parseFloat(state.obvpmAudio?.startSec || "0") || 0,
          master_audio_isolate_vocals: vmGetEl("obvpmAudioIsolateVocals") ? Boolean(vmGetEl("obvpmAudioIsolateVocals").checked) : !!state.obvpmAudio?.isolateVocals,
          project_dir: _getH3ScProjectDir(),
        }),
      });
      const res = await resp.json();
      if (!res?.ok) {
        showToast((en ? "Reroll failed: " : "Reroll fehlgeschlagen: ") + (res?.error || ""), "error");
        return;
      }
      _h3ScActiveRerollScene = targetIdx;
      _renderH3RerollQueue();
      showToast(
        en ? `Rerolling Scene #${targetIdx} as new take...` : `Rerolle Szene #${targetIdx} als neuen Take...`,
        "success"
      );
      _pollH3SceneChainJob(en ? `Reroll Scene #${targetIdx}` : `Reroll Szene #${targetIdx}`, targetIdx);
    } catch (err) {
      showToast((en ? "Reroll error: " : "Reroll-Fehler: ") + String(err), "error");
    }
  }

  async function refreshH3SceneChainPanel(reloadProjects = false, forcePreviewSceneIndex = 0) {
    if (reloadProjects) {
      await refreshH3ScProjectsDropdown(_getH3ScProjectId());
    }
    const badge = vmGetEl("h3ScStatusBadge");
    const box = vmGetEl("h3ScListBox");
    const projectId = _getH3ScProjectId();
    const en = _h3ScIsEn();
    if (badge) badge.textContent = en ? "⏳ Checking..." : "⏳ Prüfe...";
    try {
      const res = await h3ScenesList(projectId, _getH3ScProjectDir());
      if (!res?.ok) {
        if (badge) badge.textContent = en ? "⚠️ Error" : "⚠️ Fehler";
        if (box) box.textContent = res?.error || (en ? "Failed to load chain status." : "Konnte Ketten-Status nicht laden.");
        return;
      }
      if (res.project && res.project !== projectId) {
        state.h3ScProjectId = String(res.project).trim();
        await refreshH3ScProjectsDropdown(state.h3ScProjectId);
        saveUiState();
      }
      if (typeof res.project_dir === "string" && res.project_dir) {
        const pDirInp = vmGetEl("h3ScProjectDir");
        if (pDirInp && !pDirInp.value.trim()) {
          pDirInp.value = res.project_dir;
          state.h3ScProjectDir = res.project_dir;
        }
      }
      const list = Array.isArray(res.scenes) ? res.scenes : [];
      _h3ScScenesCache = list;
      _updateH3ScFinalizeScopeLabels();
      const approveBar = vmGetEl("h3ScApproveBar");
      if (approveBar) {
        approveBar.style.display = list.length ? "flex" : "none";
      }
      const nodeNotice = vmGetEl("h3ScNodeNotice");
      if (nodeNotice) {
        const missing = res.tail_guide_ready === false;
        nodeNotice.style.display = missing ? "flex" : "none";
        if (missing) {
          if (!state._h3ScNodeRecheckTimer) {
            state._h3ScNodeRecheckTimer = setInterval(() => {
              const noticeEl = vmGetEl("h3ScNodeNotice");
              if (!noticeEl || noticeEl.style.display === "none") {
                clearInterval(state._h3ScNodeRecheckTimer);
                state._h3ScNodeRecheckTimer = null;
                return;
              }
              refreshH3SceneChainPanel(false);
            }, 8000);
          }
        } else if (state._h3ScNodeRecheckTimer) {
          clearInterval(state._h3ScNodeRecheckTimer);
          state._h3ScNodeRecheckTimer = null;
        }
      }
      if (list.length && list[0]?.resolution) {
        updateH3ScUpscaleLabels(list[0].resolution);
      }
      if (badge) {
        const draftCnt = list.filter((m) => !!m.pass1_latent).length;
        const finCnt = list.filter((m) => m.status === "finalized").length;
        const appCnt = list.filter((m) => !!m.approved).length;
        badge.textContent = list.length
          ? `${draftCnt} Draft${draftCnt === 1 ? "" : "s"} · ${appCnt} ✅ · ${finCnt} Final · '${res.project}'`
          : (en ? `No latents yet for '${res.project}'` : `Noch keine Latents für '${res.project}'`);
      }
      if (box) {
        if (!list.length) {
          const wrap = vmGetEl("h3ScInlinePlayerWrap");
          if (wrap) wrap.style.display = "none";
          box.innerHTML = en
            ? `<span style="color:var(--mute);">No saved per-scene latents under <code>${escapeHtml(res.project)}</code>. Click <b>Pass 1: Render Draft Chain</b> above.</span>`
            : `<span style="color:var(--mute);">Keine gespeicherten Per-Scene-Latents unter <code>${escapeHtml(res.project)}</code>. Klicke oben auf <b>Pass 1: Draft-Kette rendern</b>.</span>`;
        } else {
          const resolveScenePreview = (m) => {
            const idx = Number(m?.scene_index || 0);
            const activeTake = Number(m?.active_take || 0);
            const isFinalCurrent = !!(m?.final_url && m?.status === "finalized");
            const finTakeId = Number(m?.final_take_id || 0);
            const draftLbl = `${en ? "Scene" : "Szene"} #${idx}${activeTake ? ` · Take ${activeTake}` : ""} · Draft`;
            const finLbl = isFinalCurrent
              ? `${en ? "Scene" : "Szene"} #${idx}${activeTake ? ` · Take ${activeTake}` : ""} · Final`
              : `${en ? "Scene" : "Szene"} #${idx}${finTakeId ? ` · Take ${finTakeId}` : ""} · ${en ? "Final (old)" : "Final (alt)"}`;
            const primaryUrl = isFinalCurrent ? m.final_url : (m?.preview_url || m?.final_url || "");
            const primaryLbl = isFinalCurrent ? finLbl : (m?.preview_url ? draftLbl : finLbl);
            return { isFinalCurrent, draftLbl, finLbl, primaryUrl, primaryLbl };
          };
          const cards = list.map((m) => {
            const idx = Number(m.scene_index || 0);
            const ok = m.predecessor_ok !== false;
            const approved = !!m.approved;
            const icon = m.status === "finalized" ? "💎" : (ok ? (approved ? "🔒" : "●") : "⚠️");
            const takes = Array.isArray(m.takes) ? m.takes : [];
            const activeTake = Number(m.active_take || 0);
            const isAct = idx === _h3ScActivePreviewScene;
            const borderCol = isAct ? "var(--accent2)" : (approved ? "rgba(74,222,128,0.38)" : "rgba(255,255,255,0.09)");
            const bgCol = isAct ? "rgba(74,222,128,0.08)" : (approved ? "rgba(74,222,128,0.03)" : "rgba(255,255,255,0.03)");
            const { isFinalCurrent, draftLbl, finLbl, primaryUrl, primaryLbl } = resolveScenePreview(m);
            const approveTitle = approved
              ? (en ? "Approved & locked — click to unlock" : "Freigegeben & gesperrt — klicken zum Entsperren")
              : (en ? "Approve scene & lock against accidental reroll" : "Szene freigeben & vor versehentlichem Reroll schützen");
            const approveBtn = `<button type="button" onclick="event.stopPropagation(); toggleH3SceneApproved(${idx}, ${!approved})" style="flex:0 0 auto;font-size:11px;padding:1px 5px;margin:0;border-radius:4px;border:1px solid ${approved ? "rgba(74,222,128,0.55)" : "rgba(255,255,255,0.18)"};background:${approved ? "rgba(74,222,128,0.18)" : "rgba(0,0,0,0.22)"};color:${approved ? "#86efac" : "var(--mute)"};cursor:pointer;" title="${escapeHtml(approveTitle)}">${approved ? "✅" : "⬜"}</button>`;
            const jumpBtn = `<button type="button" onclick="event.stopPropagation(); jumpToStoryboardScenePrompt(${idx})" style="flex:0 0 26px;width:26px;height:22px;display:inline-flex;align-items:center;justify-content:center;font-size:11px;padding:0;margin:0;border-radius:5px;border:1px solid rgba(255,255,255,0.22);background:rgba(255,255,255,0.06);color:#f8fafc;cursor:pointer;line-height:1;" title="${escapeHtml(en ? `Jump to Scene #${idx} prompt below` : `Direkt zum Prompt von Szene #${idx} springen`)}">▼</button>`;
            const seamBtn = idx >= 2
              ? `<button type="button" onclick="event.stopPropagation(); previewH3SceneSeam(${idx})" style="flex:0 0 26px;width:26px;height:22px;display:inline-flex;align-items:center;justify-content:center;font-size:11px;padding:0;margin:0;border-radius:5px;border:1px solid rgba(56,189,248,0.45);background:rgba(56,189,248,0.14);color:#bae6fd;cursor:pointer;white-space:nowrap;line-height:1;" title="${escapeHtml(en ? `Load 3 s seam preview (#${idx - 1} → #${idx})` : `3-s-Übergang in Vorschau laden (#${idx - 1} → #${idx})`)}">⟐</button>`
              : `<span aria-hidden="true" style="flex:0 0 26px;width:26px;height:22px;display:inline-block;"></span>`;
            let takeSel = "";
            const deleteWholeScene = !(takes.length > 1 && activeTake > 0);
            const canDel = !approved;
            const delTitle = approved
              ? (en ? "Unlock scene first to delete" : "Szene erst entsperren, um zu löschen")
              : (deleteWholeScene
                ? (en ? `Delete Scene #${idx}` : `Szene #${idx} löschen`)
                : (en ? `Delete Take ${activeTake}` : `Take ${activeTake} löschen`));
            const delAction = deleteWholeScene
              ? `deleteH3Scene(${idx})`
              : `deleteH3SceneTake(${idx}, ${activeTake})`;
            if (takes.length > 0) {
              const opts = takes.map((t) => {
                const tid = Number(t.take_id || 0);
                const sel = tid === activeTake ? " selected" : "";
                const seedHint = t.seed != null ? ` (Seed ${t.seed})` : "";
                return `<option value="${tid}"${sel} title="${escapeHtml(`Take ${tid}${seedHint}`)}">Take ${tid}</option>`;
              }).join("");
              takeSel = `<select onclick="event.stopPropagation();" onchange="selectH3SceneTake(${idx}, this.value)" style="width:auto;min-width:74px;max-width:110px;flex:0 0 auto;font-size:11px;padding:2px 6px;margin:0;border-radius:5px;border:1px solid rgba(255,255,255,0.2);background:rgba(0,0,0,0.32);color:var(--text);cursor:pointer;" title="${escapeHtml(en ? "Select active take for this scene" : "Aktiven Take für diese Szene wählen")}">${opts}</select>`;
            }
            takeSel += `<button type="button"${canDel ? "" : " disabled"} onclick="event.stopPropagation(); ${delAction}" style="flex:0 0 auto;font-size:11px;padding:2px 5px;margin:0;border-radius:5px;border:1px solid rgba(248,113,113,0.4);background:rgba(248,113,113,0.12);color:#fca5a5;cursor:${canDel ? "pointer" : "not-allowed"};opacity:${canDel ? "1" : "0.4"};line-height:1.2;" title="${escapeHtml(delTitle)}">🗑️</button>`;
            const curScProf = String(m.d_premium_profile || "").trim().toLowerCase();
            const profSel = `<select onclick="event.stopPropagation();" onchange="setH3SceneProfile(${idx}, this.value)" style="width:auto;min-width:62px;flex:0 0 auto;font-size:10.5px;padding:2px 5px;margin:0;border-radius:5px;border:1px solid rgba(255,255,255,0.18);background:rgba(0,0,0,0.28);color:${curScProf ? "#c4b5fd" : "var(--mute)"};cursor:pointer;" title="${escapeHtml(en ? "Per-scene Pass 2 profile (Auto = use global profile)" : "Pass-2-Profil nur für diese Szene (Auto = globales Profil)")}">` +
              `<option value=""${curScProf === "" ? " selected" : ""}>Auto</option>` +
              `<option value="d_premium"${curScProf === "d_premium" ? " selected" : ""}>8+3</option>` +
              `<option value="d_premium_plus"${curScProf === "d_premium_plus" ? " selected" : ""}>8+4</option>` +
              `<option value="d_premium_detail"${curScProf === "d_premium_detail" ? " selected" : ""}>8+5</option>` +
            `</select>`;
            const rerollTitle = approved
              ? (en ? "Unlock scene first to reroll" : "Szene erst entsperren, um neu zu rendern")
              : (en ? "Render a new take for this scene only (keeps previous takes)" : "Nur diese Szene als neuen Take rendern (alte Takes bleiben erhalten)");
            const rerollBtn = `<button type="button"${approved ? " disabled" : ""} onclick="event.stopPropagation(); rerollH3SceneTake(${idx})" style="flex:0 0 auto;font-size:11px;padding:2px 7px;margin:0;border-radius:5px;border:1px solid rgba(168,85,247,0.45);background:rgba(168,85,247,0.16);color:var(--text);cursor:${approved ? "not-allowed" : "pointer"};opacity:${approved ? "0.45" : "1"};white-space:nowrap;" title="${escapeHtml(rerollTitle)}">🔄 Reroll</button>`;
            const draftLink = m.preview_url ? `<a href="#" onclick="event.stopPropagation(); previewH3SceneInline(${idx}, ${escapeHtml(JSON.stringify(m.preview_url))}, ${escapeHtml(JSON.stringify(draftLbl))}, false); return false;" style="color:var(--accent);text-decoration:none;white-space:nowrap;" title="${escapeHtml(en ? "Load draft take in preview" : "Draft-Take in Vorschau laden")}">Draft</a>` : "";
            const finLinkTitle = isFinalCurrent
              ? (en ? "Load final clip in preview" : "Final-Clip in Vorschau laden")
              : (en ? "Load previous final clip (outdated after take change/reroll)" : "Alten Final-Clip laden (veraltet nach Take-Wechsel/Reroll)");
            const finLinkStyle = isFinalCurrent
              ? "color:var(--accent2);text-decoration:none;white-space:nowrap;"
              : "color:var(--mute);text-decoration:none;white-space:nowrap;opacity:0.7;";
            const finLink = m.final_url ? `<a href="#" onclick="event.stopPropagation(); previewH3SceneInline(${idx}, ${escapeHtml(JSON.stringify(m.final_url))}, ${escapeHtml(JSON.stringify(finLbl))}, false); return false;" style="${finLinkStyle}" title="${escapeHtml(finLinkTitle)}">Final</a>` : "";
            const cardClick = ` onclick="handleH3SceneCardClick(event, ${idx}, ${escapeHtml(JSON.stringify(primaryUrl || ""))}, ${escapeHtml(JSON.stringify(primaryLbl || ""))})"`;
            const err = ok ? "" : `<div style="width:100%;font-size:10px;color:#fbbf24;margin-top:2px;">${escapeHtml(m.predecessor_error || (en ? "predecessor missing" : "Vorgänger fehlt"))}</div>`;
            const statusCol = m.status === "finalized" ? "#4ade80" : (approved ? "#86efac" : "var(--mute)");
            const durNum = Number(m.duration || 0);
            const durLbl = durNum > 0 ? `${Number.isInteger(durNum) ? durNum : durNum.toFixed(1)}s` : "";
            const durSpan = durLbl ? ` <span style="color:var(--mute);font-size:11px;font-variant-numeric:tabular-nums;">${durLbl}</span>` : "";
            return `<div data-h3sc-card="${idx}" data-h3sc-base-border="${escapeHtml(borderCol)}" data-h3sc-base-bg="${escapeHtml(bgCol)}"${cardClick} style="display:flex;flex-direction:column;justify-content:space-between;gap:6px;padding:7px 9px;border-radius:6px;border:1px solid ${borderCol};background:${bgCol};min-width:0;cursor:pointer;">` +
              `<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;">` +
                `<span style="display:flex;align-items:center;gap:5px;white-space:nowrap;min-width:0;">${approveBtn}<span style="width:16px;flex:0 0 16px;display:inline-flex;align-items:center;justify-content:center;">${icon}</span><b style="color:var(--text);min-width:24px;">#${idx}</b> <span style="color:var(--mute);font-size:11px;">${escapeHtml(m.resolution || "?")}</span>${durSpan} <span style="color:${statusCol};font-size:11px;">${escapeHtml(m.status || "draft")}</span></span>` +
                `<span style="display:flex;align-items:center;gap:8px;white-space:nowrap;font-size:11px;">${draftLink}${finLink}</span>` +
              `</div>` +
              `<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;">` +
                `<span style="display:flex;align-items:center;gap:5px;flex-wrap:nowrap;">${takeSel}</span>` +
                `<span style="display:flex;align-items:center;gap:5px;flex-wrap:nowrap;margin-left:auto;">${jumpBtn}${seamBtn}${rerollBtn}</span>` +
              `</div>` +
              `<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;padding-top:4px;border-top:1px dashed rgba(255,255,255,0.08);min-width:0;">` +
                `<span style="font-size:10.5px;color:var(--mute);white-space:nowrap;">${en ? "Pass 2 Profile:" : "Pass-2-Profil:"}</span>` +
                `${profSel}` +
              `</div>` +
              `${err}</div>`;
          }).join("");
          const fullDraftUrl = String(res.draft_chain_url || "");
          const fullFinalUrl = String(res.final_chain_url || "");
          const fullPrimaryUrl = fullFinalUrl || fullDraftUrl;
          const hasFull = !!fullPrimaryUrl;
          const fullTitle = en ? "Full Video" : "Gesamtvideo";
          const fullDraftLbl = `${fullTitle} · Draft`;
          const fullFinalLbl = `${fullTitle} · Final`;
          const fullPrimaryLbl = fullFinalUrl ? fullFinalLbl : fullDraftLbl;
          const isFullAct = hasFull && _h3ScActivePreviewScene === 0;
          const fullBorder = isFullAct ? "var(--accent2)" : (hasFull ? "rgba(56,189,248,0.35)" : "rgba(255,255,255,0.08)");
          const fullBg = isFullAct ? "rgba(74,222,128,0.08)" : (hasFull ? "rgba(56,189,248,0.06)" : "rgba(255,255,255,0.02)");
          const fullOpacity = hasFull ? "1" : "0.42";
          const fullCursor = hasFull ? "pointer" : "not-allowed";
          const fullTip = hasFull
            ? (en ? "Load stitched full video into mini-player" : "Zusammengesetztes Gesamtvideo in den Miniplayer laden")
            : (en ? "No stitched full video available yet" : "Noch kein zusammengesetztes Gesamtvideo vorhanden");
          const fullDraftLink = fullDraftUrl ? `<a href="#" onclick="event.stopPropagation(); previewH3SceneInline(0, ${escapeHtml(JSON.stringify(fullDraftUrl))}, ${escapeHtml(JSON.stringify(fullDraftLbl))}, false); return false;" style="color:var(--accent);text-decoration:none;white-space:nowrap;" title="${escapeHtml(en ? "Load full draft chain" : "Gesamte Draft-Kette laden")}">Draft</a>` : "";
          const fullFinalLink = fullFinalUrl ? `<a href="#" onclick="event.stopPropagation(); previewH3SceneInline(0, ${escapeHtml(JSON.stringify(fullFinalUrl))}, ${escapeHtml(JSON.stringify(fullFinalLbl))}, false); return false;" style="color:var(--accent2);text-decoration:none;white-space:nowrap;" title="${escapeHtml(en ? "Load full final chain" : "Gesamte Final-Kette laden")}">Final</a>` : "";
          const fullClick = hasFull ? ` onclick="previewH3SceneInline(0, ${escapeHtml(JSON.stringify(fullPrimaryUrl))}, ${escapeHtml(JSON.stringify(fullPrimaryLbl))}, false)"` : "";
          const fullCard = `<div data-h3sc-card="0"${fullClick} title="${escapeHtml(fullTip)}" style="display:flex;flex-direction:column;justify-content:space-between;gap:6px;padding:7px 9px;border-radius:6px;border:1px solid ${fullBorder};background:${fullBg};opacity:${fullOpacity};min-width:0;cursor:${fullCursor};">` +
            `<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;">` +
              `<span style="display:flex;align-items:center;gap:5px;white-space:nowrap;min-width:0;"><span style="width:16px;flex:0 0 16px;display:inline-flex;align-items:center;justify-content:center;">🎬</span><b style="color:var(--text);">${escapeHtml(fullTitle)}</b></span>` +
              `<span style="display:flex;align-items:center;gap:8px;white-space:nowrap;font-size:11px;">${hasFull ? (fullDraftLink + fullFinalLink) : `<span style="color:var(--mute);">—</span>`}</span>` +
            `</div>` +
            `<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;font-size:11px;color:var(--mute);">` +
              `<span>${hasFull ? (en ? `${list.length} scene${list.length === 1 ? "" : "s"}` : `${list.length} Szene${list.length === 1 ? "" : "n"}`) : (en ? "Not rendered yet" : "Noch nicht vorhanden")}</span>` +
              `<span style="color:${fullFinalUrl ? "#4ade80" : "var(--mute)"};font-size:10px;">${fullFinalUrl ? "final" : (fullDraftUrl ? "draft" : "")}</span>` +
            `</div>` +
          `</div>`;

          box.innerHTML = `<div style="display:grid;grid-template-columns:repeat(auto-fill, minmax(260px, 1fr));gap:6px;padding-right:4px;">${fullCard}${cards}</div>`;
          _applyH3CardSelectionStyles();

          // Force-load newly rerolled scene, or auto-load first available clip on initial open
          const vid = vmGetEl("h3ScInlineVideo");
          const forcedIdx = Number(forcePreviewSceneIndex || 0);
          const forcedScene = forcedIdx > 0
            ? list.find((m) => Number(m.scene_index || 0) === forcedIdx && (m.final_url || m.preview_url))
            : null;
          if (forcedScene) {
            const fIdx = Number(forcedScene.scene_index || 0);
            const fPrev = resolveScenePreview(forcedScene);
            previewH3SceneInline(
              fIdx,
              fPrev.primaryUrl,
              fPrev.primaryLbl,
              false
            );
          } else {
            const currentActive = list.find((m) => Number(m.scene_index || 0) === _h3ScActivePreviewScene && (m.final_url || m.preview_url));
            const firstAvail = currentActive || list.find((m) => m.final_url || m.preview_url);
            if (firstAvail && (!vid || !vid.getAttribute("src"))) {
              const fIdx = Number(firstAvail.scene_index || 0);
              const fPrev = resolveScenePreview(firstAvail);
              previewH3SceneInline(
                fIdx,
                fPrev.primaryUrl,
                fPrev.primaryLbl,
                false
              );
            }
          }
        }
      }
    } catch (err) {
      if (badge) badge.textContent = en ? "⚠️ Error" : "⚠️ Fehler";
      if (box) box.textContent = String(err);
    }
  }

  async function buildH3LyricsTimelinePreview() {
    const ta = vmGetEl("h3TlLinesInput");
    const status = vmGetEl("h3TlStatus");
    const preview = vmGetEl("h3TlPreview");
    const applyBtn = vmGetEl("btnH3TlApply");
    const lines = String(ta?.value || "").split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
    if (!lines.length) {
      if (status) status.textContent = _h3ScIsEn() ? "Please enter at least one line." : "Bitte mindestens eine Zeile einfügen.";
      return;
    }
    const minDuration = parseFloat(vmGetEl("h3TlMinDur")?.value || "4.0") || 4.0;
    const maxDuration = parseFloat(vmGetEl("h3TlMaxDur")?.value || "9.0") || 9.0;
    const useAudio = !!vmGetEl("h3TlUseAudio")?.checked;
    const audioFile = useAudio ? String(state.obvpmAudio?.file || "") : "";
    if (status) status.textContent = _h3ScIsEn() ? "⏳ Building timeline..." : "⏳ Berechne Timeline...";
    try {
      const res = await aiTimelineFromLines({ lines, audioFile, minDuration, maxDuration });
      if (!res?.ok || !Array.isArray(res.timeline)) {
        if (status) status.textContent = "⚠️ " + (res?.error || (_h3ScIsEn() ? "Timeline error." : "Fehler bei Timeline-Berechnung."));
        if (applyBtn) applyBtn.style.display = "none";
        return;
      }
      _h3LastTimeline = res.timeline;
      if (status) status.textContent = _h3ScIsEn()
        ? `✅ ${res.timeline.length} scenes · ${res.total_duration} s total`
        : `✅ ${res.timeline.length} Szenen · ${res.total_duration} s gesamt`;
      if (applyBtn) applyBtn.style.display = res.timeline.length ? "inline-flex" : "none";
      if (preview) {
        preview.innerHTML = res.timeline.map((item) =>
          `<div style="padding:2px 0;"><b>#${String(item.scene_index).padStart(2, "0")}</b> · ${Number(item.start).toFixed(1)}–${Number(item.end).toFixed(1)} s (${Number(item.duration).toFixed(1)} s) — ${escapeHtml(item.text)}</div>`
        ).join("");
      }
    } catch (err) {
      if (status) status.textContent = "⚠️ " + String(err);
    }
  }

  async function buildH3WhisperTimelinePreview() {
    const status = vmGetEl("h3TlStatus");
    const preview = vmGetEl("h3TlPreview");
    const applyBtn = vmGetEl("btnH3TlApply");
    const btn = vmGetEl("btnH3TlWhisper");
    const en = _h3ScIsEn();
    const audioFile = String(state.obvpmAudio?.file || "");
    const panel = vmGetEl("h3ContinuityPanel");
    if (panel) panel.open = true;
    if (!audioFile) {
      if (status) status.textContent = en ? "Please load a Master Audio file first." : "Bitte zuerst eine Master-Audio-Datei laden.";
      if (typeof showToast === "function") {
        showToast(en ? "Please load a Master Audio file first." : "Bitte zuerst eine Master-Audio-Datei laden.", "warning");
      }
      return;
    }
    const minDuration = parseFloat(vmGetEl("h3TlMinDur")?.value || "4.0") || 4.0;
    const maxDuration = parseFloat(vmGetEl("h3TlMaxDur")?.value || "9.0") || 9.0;
    if (btn) btn.disabled = true;
    if (status) {
      status.textContent = en ? "⏳ Analyzing audio locally with Whisper..." : "⏳ Analysiere Audio lokal mit Whisper...";
      status.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    try {
      const resp = await fetch("/api/video/ai/timeline_from_whisper", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audio_file: audioFile, min_duration: minDuration, max_duration: maxDuration }),
      });
      const res = await resp.json();
      if (!res?.ok || !Array.isArray(res.timeline)) {
        if (status) status.textContent = "⚠️ " + (res?.error || (en ? "Whisper error." : "Whisper-Fehler."));
        if (applyBtn) applyBtn.style.display = "none";
        return;
      }
      _h3LastTimeline = res.timeline;
      if (status) status.textContent = en
        ? `✅ ${res.timeline.length} scenes · ${res.total_duration} s (Whisper exact)`
        : `✅ ${res.timeline.length} Szenen · ${res.total_duration} s (Whisper exakt)`;
      if (applyBtn) applyBtn.style.display = res.timeline.length ? "inline-flex" : "none";
      if (preview) {
        preview.innerHTML = res.timeline.map((item) => {
          const tag = item.is_broll ? "B-Roll" : "Vocal";
          return `<div style="padding:2px 0;"><b>#${String(item.scene_index).padStart(2, "0")}</b> [${tag}] · ${Number(item.start).toFixed(1)}–${Number(item.end).toFixed(1)} s (${Number(item.duration).toFixed(1)} s) — ${escapeHtml(item.text)}</div>`;
        }).join("");
      }
    } catch (err) {
      if (status) status.textContent = "⚠️ " + String(err);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function applyH3LyricsTimelineToStoryboard() {
    if (!Array.isArray(_h3LastTimeline) || !_h3LastTimeline.length) return;
    const newScenes = _h3LastTimeline.map((item, i) => {
      const isBroll = Boolean(item.is_broll);
      const idxNum = state.scenes.length + i + 1;
      const dur = Math.max(1.5, Math.min(60, Math.round(Number(item.duration || 5) * 10) / 10));
      return {
        id: idxNum,
        title: isBroll ? `Scene ${idxNum}: B-Roll` : `Scene ${idxNum}: Lyrics`,
        prompt: isBroll
          ? `Cinematic widescreen 16:9 atmospheric B-roll shot matching the music mood. Photorealistic 35mm film grain, no lip-sync, no cuts, no text, no watermark.`
          : `Cinematic widescreen 16:9 steady medium close-up. From the very first frame, the exact same <Character 1> sings with natural organic blinking, expressive facial acting, and crisp accurate lip-sync: "${item.text}" Photorealistic 35mm film grain, no cuts, no text, no watermark.`,
        duration: dur,
        from_prev: false,
        first_frame: null,
        last_frame: null,
        status: "ready",
        video_url: null,
        image_mode: "reference",
        enabled: true,
      };
    });
    state.scenes.push(...newScenes);
    renderScenes();
    showToast(
      _h3ScIsEn()
        ? `${newScenes.length} scenes added from Timeline.`
        : `${newScenes.length} Szenen aus der Timeline übernommen.`,
      "success"
    );
    const status = vmGetEl("h3TlStatus");
    if (status) status.textContent = _h3ScIsEn()
      ? `✅ ${newScenes.length} scenes appended`
      : `✅ ${newScenes.length} Szenen angehängt`;
  }

  async function generateSceneContinuityPrompt(idx, btnEl) {
    const sc = state.scenes[idx];
    const prev = idx > 0 ? state.scenes[idx - 1] : null;
    if (!sc || !prev) {
      showToast(
        _h3ScIsEn()
          ? "A previous scene is required for continuity."
          : "Für Continuity wird eine Vorgänger-Szene benötigt.",
        "warning"
      );
      return;
    }
    const videoUrl = prev.video_url || "";
    const imageUrl = (!videoUrl && (prev.last_frame || prev.first_frame)) ? (prev.last_frame || prev.first_frame) : "";
    if (!videoUrl && !imageUrl) {
      showToast(
        _h3ScIsEn()
          ? "Previous scene has no video or reference image yet."
          : "Vorgänger-Szene hat noch kein Video und kein Referenzbild.",
        "warning"
      );
      return;
    }
    const orig = btnEl ? btnEl.textContent : "";
    if (btnEl) {
      btnEl.disabled = true;
      btnEl.textContent = "⏳...";
    }
    try {
      const res = await aiContinuityPromptFromLastFrame({
        videoUrl,
        imageUrl,
        nextScenePrompt: sc.prompt || "",
        holdSeconds: 0.5,
      });
      if (!res?.ok || !res.prompt) {
        showToast(
          (_h3ScIsEn() ? "Continuity prompt failed: " : "Continuity-Prompt fehlgeschlagen: ") + (res?.error || (_h3ScIsEn() ? "No Vision LLM available" : "Kein Vision-LLM verfügbar")),
          "error"
        );
        return;
      }
      sc.prompt = res.prompt;
      sc.from_prev = true;
      renderScenes();
      const tagNote = _h3ScIsEn()
        ? (res.tag_preservation?.preserved ? "tags preserved" : "tags checked")
        : (res.tag_preservation?.preserved ? "Tags erhalten" : "Tags geprüft");
      showToast(
        _h3ScIsEn()
          ? `Continuity prompt created (${res.provider || "Vision"}, ${tagNote}).`
          : `Continuity-Prompt erstellt (${res.provider || "Vision"}, ${tagNote}).`,
        "success"
      );
    } catch (err) {
      showToast((_h3ScIsEn() ? "Continuity error: " : "Continuity-Fehler: ") + String(err), "error");
    } finally {
      if (btnEl) {
        btnEl.disabled = false;
        btnEl.textContent = orig || "🔗 Continuity";
      }
    }
  }

  async function describeSceneReferenceImage(idx, btnEl) {
    const sc = state.scenes[idx];
    if (!sc || !sc.first_frame) {
      showToast(
        _h3ScIsEn()
          ? "Please load a start/reference image for this scene first."
          : "Bitte zuerst ein Start-/Referenzbild für diese Szene laden.",
        "warning"
      );
      return;
    }
    const orig = btnEl ? btnEl.textContent : "";
    if (btnEl) {
      btnEl.disabled = true;
      btnEl.textContent = "⏳";
    }
    try {
      const res = await aiReferenceDescribe(sc.first_frame);
      if (!res?.ok || !res.description) {
        showToast(
          (_h3ScIsEn() ? "Reference description failed: " : "Referenz-Beschreibung fehlgeschlagen: ") + (res?.error || (_h3ScIsEn() ? "No Vision LLM available" : "Kein Vision-LLM verfügbar")),
          "error"
        );
        return;
      }
      try {
        if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(res.description);
      } catch (_e) {}
      showToast(
        _h3ScIsEn()
          ? `Reference description copied (${res.provider || "Vision"}).`
          : `Referenz-Beschreibung kopiert (${res.provider || "Vision"}).`,
        "success"
      );
    } catch (err) {
      showToast((_h3ScIsEn() ? "Reference error: " : "Referenz-Fehler: ") + String(err), "error");
    } finally {
      if (btnEl) {
        btnEl.disabled = false;
        btnEl.textContent = orig || "📋 Ref";
      }
    }
  }

  function renderSceneCompactOverview() {
    const summaryEl = vmGetEl("sceneCompactSummary");
    const gridEl = vmGetEl("sceneCompactGrid");
    const scenes = Array.isArray(state.scenes) ? state.scenes : [];
    const enabledCount = scenes.filter((s) => s.enabled !== false).length;
    const enabledSec = scenes
      .filter((s) => s.enabled !== false)
      .reduce((acc, s) => acc + (parseFloat(s.duration) || 0), 0);
    if (summaryEl) {
      summaryEl.textContent = _h3ScIsEn()
        ? `📋 Scene Selection: ${enabledCount} / ${scenes.length} active (~${Math.round(enabledSec)} s)`
        : `📋 Szenen-Auswahl: ${enabledCount} / ${scenes.length} aktiv (~${Math.round(enabledSec)} s)`;
    }
    if (!gridEl) return;
    if (!scenes.length) {
      gridEl.innerHTML = `<span style="font-size:11px; color:var(--mute);">${_h3ScIsEn() ? "No scenes yet." : "Keine Szenen vorhanden."}</span>`;
      return;
    }
    gridEl.innerHTML = scenes.map((sc, idx) => {
      const checked = sc.enabled !== false;
      const num = String(sc.id || (idx + 1)).padStart(2, "0");
      const rawTitle = String(sc.title || `Scene ${idx + 1}`).replace(/^Scene\s+\d+\s*:\s*/i, "").trim();
      const shortTitle = rawTitle.length > 26 ? rawTitle.slice(0, 25) + "…" : rawTitle;
      const dur = Number(sc.duration || 0);
      const isDone = !!(sc.video_url || sc.status === "done");
      const statusDot = isDone
        ? `<span title="Fertig" style="color:#4ade80;">●</span>`
        : (sc.status === "rendering" ? `<span title="Rendert" style="color:var(--accent2);">●</span>` : `<span title="Offen" style="color:var(--mute);">○</span>`);
      return `<div style="display:flex; align-items:center; gap:6px; padding:4px 7px; border-radius:6px; background:${checked ? "rgba(139,92,246,0.12)" : "rgba(255,255,255,0.03)"}; border:1px solid ${checked ? "rgba(139,92,246,0.45)" : "rgba(255,255,255,0.08)"}; font-size:11px;">
        <input type="checkbox" ${checked ? "checked" : ""} style="accent-color:var(--accent); cursor:pointer; margin:0;" onchange="updateSceneEnabled(${idx}, this.checked); renderSceneCompactOverview();">
        <span style="flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; cursor:pointer; color:${checked ? "var(--text)" : "var(--mute)"};" title="${escapeHtml(sc.title || `Scene ${idx + 1}`)}" onclick="scrollToSceneCard(${idx})">${statusDot} <b>#${num}</b> · ${escapeHtml(shortTitle)}</span>
        <span style="font-size:10px; color:var(--mute); white-space:nowrap;">${dur}s</span>
      </div>`;
    }).join("");
  }

  function setScenesEnabledBulk(mode) {
    const scenes = Array.isArray(state.scenes) ? state.scenes : [];
    scenes.forEach((sc) => {
      if (mode === "all") sc.enabled = true;
      else if (mode === "none") sc.enabled = false;
      else if (mode === "open") sc.enabled = !(sc.video_url || sc.status === "done");
    });
    renderScenes();
  }

  function _parseSceneSelectionSpec(rawText, maxCount) {
    const cleaned = String(rawText || "").trim();
    if (!cleaned) return [];
    const selected = new Set();
    const parts = cleaned.split(/[,;]+/).map((p) => p.trim()).filter(Boolean);
    for (const part of parts) {
      const rangeMatch = part.match(/^(\d+)\s*(?:-|\u2013|\u2014|\.\.)\s*(\d+)$/);
      if (rangeMatch) {
        const a = parseInt(rangeMatch[1], 10);
        const b = parseInt(rangeMatch[2], 10);
        if (!Number.isFinite(a) || !Number.isFinite(b)) continue;
        const start = Math.max(1, Math.min(a, b));
        const end = maxCount > 0 ? Math.min(maxCount, Math.max(a, b)) : Math.max(a, b);
        for (let n = start; n <= end; n++) selected.add(n);
      } else if (/^\d+$/.test(part)) {
        const n = parseInt(part, 10);
        if (n >= 1 && (maxCount === 0 || n <= maxCount)) selected.add(n);
      }
    }
    return Array.from(selected).sort((a, b) => a - b);
  }

  function applySceneRangeSelection() {
    const scenes = Array.isArray(state.scenes) ? state.scenes : [];
    const raw = String(vmGetEl("scRangeInput")?.value || "").trim();
    const chosen = _parseSceneSelectionSpec(raw, scenes.length);
    if (!chosen.length) {
      showToast(
        _h3ScIsEn()
          ? `Invalid scene selection "${raw}". Examples: 3, 1-3, 1,5,9`
          : `Ungültige Szenen-Auswahl „${raw}“. Beispiele: 3, 1-3, 1,5,9`,
        "warning"
      );
      return;
    }
    const chosenSet = new Set(chosen);
    scenes.forEach((sc, idx) => {
      sc.enabled = chosenSet.has(idx + 1);
    });
    _h3ScSelectedScenes.clear();
    chosen.forEach((n) => _h3ScSelectedScenes.add(n));
    renderScenes();
    _applyH3CardSelectionStyles();
    _updateH3ScFinalizeScopeLabels();
    const label = chosen.length <= 8
      ? chosen.map((n) => `#${n}`).join(", ")
      : `${chosen.length} ${_h3ScIsEn() ? "scenes" : "Szenen"}`;
    showToast(
      _h3ScIsEn()
        ? `Render selection set to: ${label}.`
        : `Render-Auswahl gesetzt auf: ${label}.`,
      "info"
    );
  }

  function scrollToSceneCard(idx) {
    const cards = document.querySelectorAll("#vm_sceneList .scene-card");
    const target = cards && cards[idx];
    if (target) {
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function jumpToStoryboardScenePrompt(sceneIndex) {
    const id = Math.max(1, parseInt(sceneIndex, 10) || 1);
    let target = document.querySelector(`#vm_sceneList .scene-card[data-scene-id="${id}"]`);
    if (!target) {
      const cards = document.querySelectorAll("#vm_sceneList .scene-card");
      target = cards && cards[id - 1];
    }
    if (!target) {
      showToast(_h3ScIsEn() ? `Scene #${id} not found in Storyboard.` : `Szene #${id} im Storyboard nicht gefunden.`, "warning");
      return;
    }
    target.scrollIntoView({ behavior: "smooth", block: "center" });
    const ta = target.querySelector("textarea");
    if (ta) {
      setTimeout(() => {
        try { ta.focus({ preventScroll: true }); } catch (_) { ta.focus(); }
      }, 280);
    }
    const prevOutline = target.style.outline;
    const prevOffset = target.style.outlineOffset;
    target.style.outline = "2px solid var(--accent2)";
    target.style.outlineOffset = "2px";
    setTimeout(() => {
      target.style.outline = prevOutline;
      target.style.outlineOffset = prevOffset;
    }, 1500);
  }

  function jumpToH3SceneManagerTile(sceneIndex) {
    const id = Math.max(1, parseInt(sceneIndex, 10) || 1);
    const panel = vmGetEl("h3ContinuityPanel");
    if (panel && !panel.open) {
      panel.open = true;
    }
    const anchor = panel || vmGetEl("h3ScListBox");
    if (anchor) {
      anchor.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    setTimeout(() => {
      const box = vmGetEl("h3ScListBox");
      const tile = box?.querySelector(`[data-h3sc-card="${id}"]`);
      if (tile && box) {
        const boxRect = box.getBoundingClientRect();
        const tileRect = tile.getBoundingClientRect();
        if (tileRect.top < boxRect.top || tileRect.bottom > boxRect.bottom) {
          box.scrollTop += (tileRect.top - boxRect.top) - Math.max(0, (box.clientHeight - tileRect.height) / 2);
        }
        const prevOutline = tile.style.outline;
        const prevOffset = tile.style.outlineOffset;
        tile.style.outline = "2px solid var(--accent2)";
        tile.style.outlineOffset = "1px";
        setTimeout(() => {
          tile.style.outline = prevOutline;
          tile.style.outlineOffset = prevOffset;
        }, 1500);
      }
    }, 280);
  }

  const _initH3Sc = () => {
    try { applyH3ScAndCompactI18n(); } catch (e) { console.warn("[H3SC] i18n init:", e); }
    try {
      const videoNavBtn = document.querySelector('.studio-nav-btn[data-module="video"]');
      if (videoNavBtn && !videoNavBtn.dataset.h3scBound) {
        videoNavBtn.dataset.h3scBound = "1";
        videoNavBtn.addEventListener("click", () => {
          setTimeout(() => {
            const panel = vmGetEl("h3ContinuityPanel");
            if (panel?.open) refreshH3SceneChainPanel(false);
            _resumeH3SceneChainJobIfRunning();
          }, 150);
        });
      }
    } catch (e) { console.warn("[H3SC] nav bind:", e); }
    try {
      Promise.resolve(refreshH3ScProjectsDropdown(state.h3ScProjectId || ""))
        .then(() => {
          const panel = vmGetEl("h3ContinuityPanel");
          if (panel?.open) return refreshH3SceneChainPanel(false);
        })
        .finally(() => {
          _resumeH3SceneChainJobIfRunning();
        })
        .catch(() => {});
    } catch (e) { console.warn("[H3SC] dropdown init:", e); }
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => setTimeout(_initH3Sc, 200));
  } else {
    setTimeout(_initH3Sc, 250);
  }
  setTimeout(_initH3Sc, 1200);

  async function rebuildH3SceneDraftChain() {
    const project = (vmGetEl("h3ScProject")?.value || vmGetEl("h3ScProjectSelect")?.value || "").trim();
    if (!project) {
      showToast(currentLang === "en" ? "Please select or enter a chain project." : "Bitte zuerst ein Chain-Projekt auswählen oder eingeben.", "warn", 4000);
      return;
    }
    const btn = vmGetEl("btnH3ScRebuildDraft");
    if (btn) btn.disabled = true;
    try {
      const res = await fetch("/api/video/h3_scenes/rebuild_draft_chain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project,
          master_audio: state.obvpmAudio?.file || "",
          master_audio_start: parseFloat(vmGetEl("obvpmAudioStartInput")?.value || "0") || 0,
        }),
      });
      const data = await res.json();
      if (!data.ok) {
        showToast(
          data.error || (currentLang === "en" ? "Could not rebuild draft preview." : "Draft-Vorschau konnte nicht gebaut werden."),
          "error",
          5000
        );
        return;
      }
      showToast(
        currentLang === "en" ? "Draft preview rebuilt from active takes." : "Draft-Vorschau aus den aktiven Takes neu zusammengefügt.",
        "success",
        4000
      );
      if (typeof refreshH3SceneChainPanel === "function") await refreshH3SceneChainPanel(true);
      if (data.draft_chain_url) playClip(data.draft_chain_url, false);
    } catch (err) {
      showToast(String(err), "error", 5000);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  // Expose inline HTML onclick/onchange handlers from IIFE scope to window
  Object.assign(window, {
    onH3ScEnabledChange,
    rebuildH3SceneDraftChain,
    syncRenderAllButtonState,
    deleteScene,
    clearSceneVideo,
    resumeObvpmFromScene,
    renderSingleScene,
    retakeSingleScene,
    updateScenePrompt,
    updateSceneTitle,
    updateSceneField,
    updateSceneDuration,
    updateSceneContinuity,
    updateSceneEnabled,
    removeSceneFrame,
    triggerSceneImageUpload,
    triggerSceneAudioUpload,
    removeSceneAudio,
    analyzeSceneStartImage,
    generateSceneStartImage,
    playClip,
    resetQuickFrame,
    resetLongFrame,
    resetLipsyncFrame,
    resetLipsyncAudio,
    downloadOptionalModel,
    restartComfyUI,
    cancelActiveRender,
    loadExtensions,
    h3tpRunFinalize,
    h3tpRunRedecode,
    h3tpDeleteDraft,
    h3tpOpenInPlayer: _h3tpOpenInPlayer,
    mountH3TwoPassForTab,
    refreshH3TwoPass,
    h3ScenesList,
    h3ScenesCheckPredecessor,
    h3ScenesSaveMeta,
    aiContinuityPromptFromLastFrame,
    aiReferenceDescribe,
    aiTimelineFromLines,
    refreshH3SceneChainPanel,
    refreshH3ScProjectsDropdown,
    onH3ScProjectSelectChange,
    toggleH3ScNewProjectInput,
    deleteH3ScProject,
    browseH3ScProjectDir,
    clearH3ScProjectDir,
    openH3ScPathsModal,
    closeH3ScPathsModal,
    openH3ScFolder,
    updateH3ScUpscaleLabels,
    applyH3ScAndCompactI18n,
    startH3SceneChainDraft,
    startH3SceneChainFinalize,
    previewH3SceneInline,
    handleH3SceneCardClick,
    openH3SceneLightbox,
    closeH3SceneLightbox,
    selectH3SceneTake,
    deleteH3SceneTake,
    deleteH3Scene,
    rerollH3SceneTake,
    removeH3RerollQueueItem,
    clearH3RerollQueue,
    toggleH3SceneApproved,
    setH3ScenesApprovedBulk,
    applyH3SceneApproveRange,
    previewH3SceneSeam,
    buildH3LyricsTimelinePreview,
    buildH3WhisperTimelinePreview,
    applyH3LyricsTimelineToStoryboard,
    generateSceneContinuityPrompt,
    describeSceneReferenceImage,
    renderSceneCompactOverview,
    setScenesEnabledBulk,
    applySceneRangeSelection,
    scrollToSceneCard,
    jumpToStoryboardScenePrompt,
    jumpToH3SceneManagerTile,
  });
})();
