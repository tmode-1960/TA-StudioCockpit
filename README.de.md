🌐 **Sprache:** [English](README.md) | **Deutsch**

# thomo.ART StudioCockpit (v5.29 - FLEXMOD Edition)

Ein All-in-One Windows-Desktop- & Web-Studio für KI-Bildgenerierung, Medienverwaltung, animierte Discord-GIFs, KI-Videoproduktion und KI-Musikerstellung — angetrieben von **ComfyUI** und **TA-FLEXMOD-LLM** im charakteristischen **thomo.ART** Studio-UI-Design.

![thomo.ART StudioCockpit — Integrierte Studio-Module im Überblick](assets/hero-showcase.gif)

> **💬 Feedback & Community:** Du hast eine Idee, Frage oder einen Bugreport? Mach mit bei den **[GitHub Discussions](https://github.com/tmode-1960/TA-StudioCockpit/discussions)** oder erstelle ein **[Issue](https://github.com/tmode-1960/TA-StudioCockpit/issues/new/choose)** — StudioCockpit wird aktiv weiterentwickelt und frühes Nutzer-Feedback fließt direkt in neue Features ein!

---

## 🧩 Integrierte Studio-Module

### 🎨 Image Studio
* **Model & LoRA Hub:** Wähle Modell-Presets (*ZImage*, *Qwen-Image 2.1*, *Krea2-Turbo*, *FLUX3-Klein*, *MOSS-Image*, *FLUX1-DEV-FP8*, *Minimax H3 Image* usw.) mit Schnellzugriff-Favoriten-Pills, nativen Themed-Editoren für Model- & Sampler-Presets inkl. Drag-and-Drop-Sortierung sowie einem integrierten LoRA-Stack mit Live-Stärkereglern und automatischer Trigger-Word-Erkennung.
* **KI-Prompt-Engine (3-Wege):** Wechsle zwischen `🚫 Manual`, `✨ T2I Booster` und `🖼️ I2I Analysis` (Vision-LLM + Bildupload) für `positive`, `additional` und `negative` Prompt-Kanäle mit lokalen LLMs (LM Studio, Ollama) oder optionalen Cloud-Providern (Gemini, OpenAI, OpenRouter, Groq).
* **Prompt Hub (`🎲 Prompts` & `🎨 Styles`, `🧩 Builder`, `🪄 Extract`, `✨ AI Pick`, `📚 / 🎨 Library`, `💾 Save`, `↺ Default`):** Würfle Motive aus der **Datenbank** (435+ kuratierte Prompts), Offline-**Wildcards** oder per **KI (LLM)**, baue strukturierte Prompts im **Modular Prompt Builder** (`AND`/`OR`/`NOT`-Tag-Regeln & **AI Extract** aus Text/Bildern), erhalte **AI Style Pick**-Vorschläge und lade oder mische bis zu 4 visuelle Stile über den **Style Mixer** (`➕ Mix` mit `0.4×–1.4×` Gewichtung, deterministisches **🔗 Combine** oder LLM-gestütztes **✨ AI Mix** mit Negative-Prompt-Deduplizierung) aus 274 integrierten **Fooocus Styles** (GPL-3.0, siehe [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)) — mit optionalem `Auto`-Roll bei Generierung, 1-Klick-Reset `↺ Default`, Favoriten, eigenen JSON-Packs sowie JSON/CSV/TXT-Import & -Export.
* **Sampling, Upscaling & Overlays:** 1-Klick-Sampler- & Seitenverhältnis-Presets (`16:9`, `1:1`, `9:16`, `4:3`, `21:9`), KI-Upscaling, Schärfen, Hintergrundentfernung, Signatur-/Text-Overlays mit Auto-Kontrast-Schriftfarbe und Vorher/Nachher-Vergleich.
* **Studio Viewer & Session Filmstrip:** Prüfe Generierungen mit 1-Klick-Aktionen (*Seed wiederverwenden*, *Alle Parameter übernehmen*, *An DiscordGIF senden*, *An VideoMaker senden*).

![Image Studio — Model Presets, Prompt Hub & Live Preview](assets/Modul-Image-2.jpg)

<details>
<summary>Technische Details & Tabs (Image Studio)</summary>

* **ComfyUI / FLEXMOD Nodes ([TA-ComfyUI-Nodes-Pack](https://github.com/tmode-1960/TA-ComfyUI-Nodes-Pack)):** Angetrieben von `TAModelPreset`, `TASamplerPreset`, `TASmartLLM`, `TAPromptHub`, `TAPromptController`, `TASeedVR2Gate` und `TAFastLaplacianSharpen`.
* **Opt-In Plato's Keys:** Unterstützt `PlatosKeyPatchCLIP` (`ComfyUI-H3-Text-Encoders`) und `ComfyUI-PlatoKeys` mit ComfyUI-Key-Erkennung, Encoder-Kompatibilitätsprüfung und integriertem Hugging-Face-`.safetensors`-Key-Downloader.
* **Rechte Panel-Tabs:** Aufgeteilt in **Sampling** (Seed-Modus, Sampler-Presets, Dimensionen), **Upscale & FX** (SeedVR2, Schärfen & Filmkorn), **Export** (verlustfreies PNG, **🏷️ Civitai Export** mit A1111-`parameters` & AutoV2-Hashing sowie Ausgabeoptionen) und **Signature** (Signatur- & Text-Overlays).
* **Sicherheit:** Cloud-LLM-API-Keys werden verschlüsselt per Windows DPAPI (`CryptProtectData`) gespeichert.

</details>

### ✏️ Image Edit
* **Multi-Image-Input (bis zu 4 Bilder):** Lade 1 erforderliches Basisbild sowie bis zu 3 optionale Referenzbilder (`PNG`, `JPG`, `WEBP`) per Klick oder Drag-and-Drop für gezielte Bearbeitungen und Multi-Image-Kompositionen.
* **Natürliche Edit-Anweisungen & Presets:** Beschreibe gewünschte Änderungen im Klartext unter **Edit Instruction**, ergänzt durch einen optionalen **Negative Prompt** zum Ausschließen unerwünschter Elemente. Speichere, lade, **importiere & exportiere** (JSON inkl. Vorschaubilder) wiederkehrende Positiv-+Negativ-Prompt-Paare über **Library** und **Speichern** (sauber getrennt von den Image-Studio-Styles).
* **Result-Viewer & Session-Galerie:** Prüfe Ergebnisse direkt im **Result**-Viewport inklusive einklappbarer Session-Galerie, **Reload**, **Clear Gallery** und 1-Klick **Show in Folder**.

![Image Edit — Multi-Image-Input, Edit-Anweisungen & Result-Viewer](assets/Modul-Image-Edit-1.jpg)

<details>
<summary>Technische Details (Image Edit)</summary>

* **Workflow & Backends:** Nutzt dedizierte ComfyUI-Image-Editing-Workflows mit 1–4 Bildeingängen und anweisungsbasiertem Conditioning.
* **Schnellzugriff:** Unterstützt Drag-and-Drop oder Dateiauswahl pro Bild-Slot und speichert Ergebnisse direkt im konfigurierten Ausgabeordner.

</details>

### 🖼️ Gallery
* **Schneller Multi-Root-Indexer:** Durchsuche lokale Bilder und Videos (`.png`, `.jpg`, `.webp`, `.mp4`, `.webm`, `.mov`) über mehrere gespeicherte Root-Ordner hinweg mit persistentem JPEG/FFmpeg-Thumbnail-Cache und automatischem Nachladen per Infinite Scroll.
* **Flexible Ansichten & Organisation:** Wechsle zwischen **Masonry**, **1:1 Grid** und **Explorer Rows** mit Live-Layout-Anpassung, eigenen Benutzerordnern, Favoriten, Suche/Filterung und einem Filter für persönliche Notizen.
* **Lightbox-Inspektor & 1-Klick-Wiederverwendung:** Inspiziere zoombare Medien mit unterem Filmstreifen, persönlichen Notizen und eingebetteten Generierungs-Metadaten — und springe per **Parameter laden**, **Prompt → T2I** oder **Als I2I nutzen** direkt zurück ins **Image Studio** oder übergebe direkt an **DiscordGIF** / **VideoMaker**.
* **Batch-Aktionen & sicheres Löschen:** Wähle mehrere Elemente zum Verschieben, Kopieren, Vormerken in **Purgatory** (mit 1-Klick-Rettung) oder endgültigen Löschen (mit themed Bestätigungsdialog) sowie integriertem Tastenkürzel-Modal.

![Gallery — Multi-Root Media Indexer & Layout Controls](assets/Modul-Gallery-2.jpg)

![Gallery — Full-Viewport Lightbox, Workflow Inspector & File/Format Chips](assets/Modul-Gallery-3.jpg)

<details>
<summary>Metadaten- & Workflow-Details (Gallery)</summary>

* **Metadaten-Extraktion:** Löst verkabelte Text-Nodes, `UnetLoaderGGUF`-Checkpoints sowie LLM-/I2I-Sidecar-Prompts direkt aus generierten Dateien auf.
* **Pure View & Zoom:** Unterstützt 1:1-Pixel-Zoom, Anpassen an Bildschirmgröße und ablenkungsfreien Pure-Modus in der Lightbox.

</details>

### 👾 DiscordGIF
* **Lokale Bibliothek & Tenor-Suche:** Verwalte deine lokale Sammlung animierter GIFs, filtere über Kategorie-Pills, organisiere Favoriten und suche/lade GIFs direkt von Tenor herunter.
* **KI Image-to-GIF:** Animiere jedes hochgeladene Bild — oder ein direkt aus **Image Studio** oder **Gallery** gesendetes Bild — mit ComfyUI-Animations-Workflows.
* **Discord Quick-Paste (`Alt+G`):** Sende oder kopiere GIFs direkt nach Discord über Win32-Zwischenablage/File-Drop-Integration mit optionalem Auto-Paste und konfigurierbarem globalem Hotkey.

![DiscordGIF — Local GIF Collection & Discord Quick-Paste](assets/Modul-DiscordGIF-1.jpg)

<details>
<summary>Workflow- & Konfigurationsdetails (DiscordGIF)</summary>

* **Direkte Modul-Übergabe:** Sowohl der Image-Studio-Viewer als auch die Gallery-Lightbox enthalten eine 1-Klick-Aktion *An DiscordGIF senden*, die das Bild direkt in den KI-GIF-Generator lädt.
* **Eigener GIF-Ordner:** Konfiguriere und scanne beliebige lokale Ordner als aktive GIF-Sammlung.

</details>

### 🎬 VideoMaker
* **Komplette MiniMax H3 / Wan 2.2 Suite:** Integrierter 7-Tab-ComfyUI-Videoproduktions-Workspace direkt in StudioCockpit:
  * **Storyboard & Director:** Multi-Shot-Sequenzen mit FL2V-Kontinuität (`from_prev`) und integriertem KI-Storyboard-Assistenten.
  * **Quick Clip, Morph & Transform, Long Clip:** Schnelle Einzel-Takes, Frame-zu-Frame-Morphing und längere Multi-Segment-Clips (mit optionalen **BExplains RefPacks** für wiederverwendbare VAE-gecachte Charakter-, Outfit-, Location- und Stil-Referenzen).
  * **Lipsync & Avatar Studio:** Audiogesteuerte Portrait-Animation (MiniMax H3 + Wav2Vec2) mit optionaler Demucs-Stimmisolation und Untertiteln.
  * **Player & FFmpeg Stitcher:** Kombiniere Szenen, wende mitgelieferte Film-LUTs (`.cube`) an, füge automatisch passende Soundscapes hinzu und skaliere Eco-Renders auf 1080p hoch.
  * **Models:** Pre-Flight-Checkpoint-Prüfung, Speicherplatz-Check und fortsetzbarer Multi-Part-Downloader.
* **Projekt- & Modul-Übergabe:** Speichere/lade komplette Videoprojekte und sende Bilder direkt aus **Image Studio** oder **Gallery** in den VideoMaker.

![VideoMaker — Storyboard Director, Quick Clip & Lipsync Studio](assets/Modul-VideoMaker-1.png)

<details>
<summary>Hardware- & Setup-Details (VideoMaker)</summary>

* **Hardware-Profile & Turbo-Modus:** Passt Auflösungs-/Preset-Standardwerte an dein GPU-Profil an und verfolgt den Live-ComfyUI-Renderfortschritt inklusive Abbruch-Unterstützung.
* **Extensions & ComfyUI-Steuerung:** Integrierte Extension-Statusprüfung, Installer und ComfyUI-Neustart-Button (inklusive optionalem `BExplains RefPacks` + `MiniMax H3 RefPacks`, die bestehende H3-Gewichte ohne zusätzliche KI-Modelldownloads wiederverwenden).

</details>

### 🎵 MusicMaker
* **KI-Songgenerierung (`YuE2-Song` & `MiniMax Music 3`):** Erstelle komplette Songs mit wählbarer `YuE2`- oder `MiniMax Music 3` (Plenio 2.0)-Engine aus Stil-Prompts, **Lyrics & Song Sheet**-Strukturen und Plenio-Vorlagen — inklusive generiertem Cover-Artwork und persistentem **History**-Tab.
* **Mastering, Refine & Voice Swap:** Optionale 48-kHz-Audioveredelung (`Refine`) und eigene Stimmkonvertierung (**RVC**) über ein lokales Applio-Backend mit wählbaren Stimmmodellen.
* **Untertitel & Übersetzung:** Automatische `.srt`-Lyric-Ausrichtung via `faster-whisper`, bidirektionale **EN ↔ DE** `.srt`-Übersetzung und DaVinci-Resolve-fertiger Untertitel-Export.
* **Integrierter Player, Results & Models:** Höre Tracks mit synchronisierten Lyrics im **Player**-Tab, lade Audio, Cover-Artwork und `.srt`-Dateien unter **Results** herunter und prüfe oder lade Modellgewichte unter **Models & Status**.

![MusicMaker — AI Song Generation, Lyrics & Song Sheet](assets/Modul-MusicMaker-1.png)

<details>
<summary>Tab-Struktur & Audio-Backends (MusicMaker)</summary>

* **6 Tabs:** **Lyrics & Sheet**, **Mastering & Refine**, **Player**, **Results**, **History** und **Models & Status** (ComfyUI-Modellprüfung & 1-Klick-Hugging-Face-Downloader).
* **Optionales RVC-Setup:** Konfiguriere ein eigenes Stimmmodell-Verzeichnis (oder nutze den Applio-Standard) in den MusicMaker-Einstellungen; enthält eine Anleitung für Referenz-Stimmaufnahmen (`Stimmaufnahme-Vorlage-RVC.pdf`).
* **Antigravity Skills (`.exe` & Repo):** Repo-Nutzer erhalten sowohl `studio-cockpit` (alle 4 Module + modulübergreifende Pipelines) als auch `music-maker` automatisch aus `.agents/skills/`. Standalone-`.exe`- / Release-ZIP-Nutzer können `antigravity\skills\*` nach `%USERPROFILE%\.gemini\config\skills\` kopieren (erfordert Python 3 und ein laufendes Studio Cockpit auf Port `8095`), um Image Studio, VideoMaker, MusicMaker und DiscordGIF direkt aus Antigravity heraus zu steuern.

</details>

---

## ⚙️ Plattform- & Desktop-Funktionen
* **Native Desktop-App (`pywebview` / Edge WebView2):** Läuft als eigenständige Windows-App (`StudioCockpit.exe`) oder über `--browser` in jedem Browser auf Port `8095`.
* **Themes & Lokalisierung:** Mehrere Dark-/Light-Studio-Themes + Akzentfarben, zweisprachige UI (**Deutsch / English**) und über Neustarts hinweg gemerktes aktives Modul.
* **Hardware- & ComfyUI-Steuerung:** Live-GPU-/VRAM-Überwachung, ComfyUI-Launcher, **Restart ComfyUI**-Steuerung & Statusanzeige (Port `8188`), optionaler **Extra Models & LoRAs Folder** sowie integrierter GitHub-Release-Updater mit formatierten HTML-Release-Notes.

---

## 📋 Voraussetzungen & Einrichtung

> **GPU-Kompatibilität:** **NVIDIA RTX GPUs (CUDA)** werden für volle Feature-Unterstützung empfohlen (inklusive `SageAttention`, `Kitchen INT8`, `SeedVR2` und **VideoMaker** / **MusicMaker**). **AMD GPUs** werden über ComfyUI unterstützt (am besten unter **WSL2 + ROCm** oder Windows ZLUDA/DirectML) — stelle dazu in **Image Studio** unter **Fine-Tuning & Finish → Attention Engine** auf **Standard** um und deaktiviere **Kitchen INT8**; CUDA-spezifische Optimierungen und einige Video-/Audio-Nodes stehen ggf. nicht oder nur eingeschränkt zur Verfügung.

### Option A: Standalone Windows-Release (`StudioCockpit.exe`)
1. Lade die neueste `tA-Studio-Cockpit_vX.XX_win64.zip` von den [GitHub Releases](https://github.com/tmode-1960/TA-StudioCockpit/releases) herunter und entpacke sie.
2. Starte **ComfyUI** (`http://127.0.0.1:8188`) — oder konfiguriere den ComfyUI-Launcher direkt in StudioCockpit.
3. Starte **`StudioCockpit.exe`** (oder **`start.bat`** beim Betrieb aus den Quellen). Das Desktop-Fenster öffnet sich automatisch (Browser-Fallback: `http://127.0.0.1:8095`).

> **Hinweis zu Windows SmartScreen:** `StudioCockpit.exe` ist nicht digital signiert, daher zeigt Windows beim ersten Start ggf. eine Meldung *„Unbekannter Herausgeber“* — klicke auf *Weitere Informationen → Trotzdem ausführen*.

<details>
<summary>SHA-256 in PowerShell prüfen</summary>

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath ".\tA-Studio-Cockpit_vX.XX_win64.zip"
```

Vergleiche den ausgegebenen Hash mit der zugehörigen `.sha256`-Datei beim jeweiligen Release unter [GitHub Releases](https://github.com/tmode-1960/TA-StudioCockpit/releases). Der integrierte Auto-Updater prüft `.sha256`-Prüfsummen ebenfalls automatisch, sofern vorhanden.

</details>

### Option B: Start aus Python-Quellcode
1. Python **3.11+** (Windows) und Git.
2. Repository klonen:
   ```bash
   git clone https://github.com/tmode-1960/TA-StudioCockpit.git
   cd TA-StudioCockpit
   ```
3. Python-Abhängigkeiten installieren:
   ```bash
   pip install -r requirements.txt
   ```
4. App starten:
   ```bash
   python server.py
   ```
   Nutze `python server.py --browser`, um die Oberfläche im Standardbrowser statt im Desktop-Fenster zu öffnen.

### Erforderliche externe Backends & ComfyUI Nodes
* **ComfyUI (`http://127.0.0.1:8188`):** Erforderliches Backend für **Image Studio**, **VideoMaker**, **MusicMaker** und **DiscordGIF** (KI Image-to-GIF; lokale GIF-Bibliothek, Tenor-Suche und Quick-Paste funktionieren eigenständig).
* **Image Studio Core Nodes ([TA-ComfyUI-Nodes-Pack](https://github.com/tmode-1960/TA-ComfyUI-Nodes-Pack)):** **Erforderlich** für die Bildgenerierung in **Image Studio** (`TA-FLEXMOD-LLM` & `TA-*` Nodes in ComfyUI `custom_nodes`).
* **Modulspezifische ComfyUI Nodes:** Nur erforderlich, wenn die jeweiligen Module genutzt werden — z. B. MiniMax H3 / Wan 2.2 / VHS (für **VideoMaker**), `SeedVR2` / Background-Removal (für **Upscale & FX** / **BG-Remover**) oder `YuE2` (für **MusicMaker**).

### Optionale externe Tools & Backends
* **FFmpeg (`ffmpeg` / `ffprobe` im `PATH`):** Erforderlich für Video-Stitching, LUT-Grading, GIF-Erstellung und Video-Thumbnails in der Gallery.
* **LM Studio / Ollama:** Optionale lokale LLM-Backends für Prompt-Boosting und I2I-Bildanalyse.
* **Applio (RVC):** Optionale lokale Installation für Stimmkonvertierung in MusicMaker.
* **BExplains RefPacks (`ComfyUI-RefPacks` + `ComfyUI-MiniMax-H3-RefPacks`):** Optionale Erweiterungen für wiederverwendbare VAE-gecachte Referenzpakete in **VideoMaker** (über den Extensions-Tab installierbar; keine zusätzlichen KI-Modellgewichte erforderlich).

---

## 🛡️ Sichere Updates & private Daten (`data/`)
* **In-App Auto-Updater:** StudioCockpit prüft automatisch GitHub Releases, zeigt formatierte Release-Notes an, verifiziert die zugehörige `.sha256`-Prüfsumme (falls vorhanden) und aktualisiert sicher, ohne `data/` anzutasten.
* **Manuelle / Git-Updates:** Das Ersetzen der `StudioCockpit.exe` aus einem neuen Release-ZIP (oder `git pull --ff-only` beim Betrieb aus den Quellen) erhält alle Einstellungen und persönlichen Bibliotheken.

Alle persönlichen Daten liegen strikt im per `.gitignore` ausgeschlossenen Ordner `data/`:
* `data/config.json` — ComfyUI-Pfade, verschlüsselte API-Keys und UI-/Moduleinstellungen
* `data/gallery_cache/` — Nicht-destruktiver Galerie-Index, Thumbnails, Favoriten, Purgatory, Notizen und eingebundene Root-Ordner
* `data/user_prompts.json` & `data/user_styles.json` — Persönliche Prompts, Favoriten und eigene Styles
* `data/gif_config.json` & `data/gif_library.json` — DiscordGIF-Einstellungen und gespeicherte GIF-Sammlung
* `data/webview/` — Desktop-WebView-Profil und Fensterzustand

In deine Medienverzeichnisse wird nichts geschrieben, solange du nicht ausdrücklich eine Aktion auslöst (Verschieben, Kopieren, Löschen oder Exportieren von Kopien mit Wasserzeichen).

---

## 🔒 Sicherheitshinweise
* **Standardmäßig nur lokal:** StudioCockpit bindet an `127.0.0.1:8095` und validiert `Host`- sowie `Origin`- / `Sec-Fetch-Site`-Header zum Schutz vor DNS-Rebinding und Cross-Site-Anfragen.
* **Verschlüsselte API-Keys:** Cloud-LLM-API-Keys werden im Ruhezustand per Windows DPAPI (`CryptProtectData`) verschlüsselt und niemals unmaskiert an den Browser gesendet.
* **Netzwerkfreigabe (`--host 0.0.0.0`):** StudioCockpit besitzt derzeit **keine integrierte Benutzerauthentifizierung**. Gib `--host 0.0.0.0` **nicht** in nicht vertrauenswürdigen oder öffentlichen Netzwerken frei.

---

## 📝 Letzte Änderungen (Changelog)

* **v5.29:**
  * **VideoMaker / RefPacks — Virtuelle Gruppen zum Sortieren gespeicherter RefPacks (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/style.css`):** Ergänzt virtuelle Gruppen in `models/refpacks/refpack_groups.json` (keine `.safetensors`-Dateien werden verschoben, bestehende Projekt-Referenzen bleiben intakt) mit einklappbaren Gruppen-Abschnitten, Umbenennen-/Löschen-/Zuordnen-Steuerung, optionaler Gruppenzuordnung beim Erstellen sowie `<optgroup>`-Gliederung in den Dropdowns von Storyboard, Quick und Long.

* **v5.28:**
  * **VideoMaker / H3 Scene Manager — Mehrfachauswahl (`STRG+Klick`) & flexibles Szenen-Eingabefeld (`web/index.html`, `web/video_module.js`):** Ersetzt die `Von`/`bis`-Felder in der kompakten Szenen-Auswahl durch ein einzelnes Eingabefeld (`#vm_scRangeInput`, unterstützt `3`, `1-3`, `1,5,9` sowie `1, 3-5, 9` und `Enter` zum Übernehmen) und ergänzt **`STRG+Klick` / `Cmd+Klick`**-Mehrfachauswahl auf den H3-Scene-Manager-Kacheln (violett markiert) inkl. Anbindung an Pass 2 **Finalize** (`Ausgewählte (N)`).

* **v5.27:**
  * **UI — Anpassbares Kachel-Layout in MusicMaker & Models/Nodes (`web/music/index.html`, `web/music/style.css`, `web/music/app.js`, `web/style.css`, `web/app.js`):** Erweitert den globalen **🔒/🔓**-Layout-Toggle auf **MusicMaker** (sortierbare linke Kacheln + **`📌`**-Sticky-Pin an `#sheetBox .actions-wrap` per `postMessage`) und **Models & Nodes** (dynamische `.mm-card`-Sortierung pro Sub-Tab: `image`, `image-edit`, `video`, `music`, `nodes`).

* **v5.26:**
  * **UI — Globales anpassbares Kachel-Layout & Sticky Render/Generate-Leisten (`web/index.html`, `web/style.css`, `web/app.js`):** Erweitert den **🔒/🔓**-Layout-Toggle und die Bearbeitungsleiste über Image Studio hinaus auf **Image Edit** (spaltenübergreifend + Sticky-Generate), **DiscordGIF** (sortierbare Sidebar-Kacheln) und **VideoMaker** (sortierbare Kacheln links + synchronisierte **`📌`**-Sticky-Pins auf allen 5 Tab-Render/Cancel-Leisten), jeweils mit eigener `localStorage`-Speicherung und Reset nur für das aktive Modul.

* **v5.25:**
  * **Image Studio — Anpassbares Kachel-Layout & Sticky Generate/Cancel-Leiste (`web/index.html`, `web/style.css`, `web/app.js`):** Ergänzt einen kompakten **🔒/🔓**-Layout-Toggle als Icon im Header (nur Image-Modul) mit Bearbeitungsleiste (**↺ Standard-Layout** / **✓ Fertig**), `⋮⋮`-Griffen zum freien Umsortieren aller 7 Kacheln und des Generate/Cancel-Blocks innerhalb und zwischen den Spalten, optionalem **`📌`**-Sticky-Pin für Generate/Cancel (ideal für `1680×1050`-Monitore) sowie `localStorage`-Speicherung (`tAStudio.imageLayout`, DE/EN).

<details>
<summary>Ältere Releases (v1.21 – v5.24)</summary>

* **v5.24:**
  * **Gallery / Library — Natürliche alphabetische Ordnersortierung (`modules/gallery_indexer.py`, `web/gallery_module.js`):** Sortiert eingebundene Root-Ordner im Library-Dropdown natürlich und unabhängig von Groß-/Kleinschreibung nach Name (z. B. `2025`, `2026`, `Musik`, `Videos`), während **All Folders** und der primäre ComfyUI-Ausgabeordner oben angeheftet bleiben.

* **v5.23:**
  * **Bugfix — Staging-Aufruf beim H3-Audio-Latent-Auto-Align-Retry behoben (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):** Ersetzt den fehlerhaften `_stage_latent_to_comfy_input()`-Aufruf in `render_h3_scene_draft()` durch `self.stage_latent_to_comfy(..., configured_comfy_dir=configured_comfy_dir)` und ergänzt den End-to-End-Test `test_render_h3_scene_draft_retries_with_aligned_audio_latent`.

* **v5.22:**
  * **Bugfix — Automatisches Auto-Align für H3-Audio-Latents (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):** Kürzt oder polstert automatisch eine temporäre Kopie des `predecessor_audio_latent` und startet einmalig neu, wenn `MiniMaxH3GuidedContinuationWindow` eine kleine Längenabweichung meldet (z. B. `859` statt `858` bei `515` Frames) – auch bei bereits gespeicherten Vorgänger-Szenen.

* **v5.21:**
  * **VideoMaker — SeedVR2-Performance, `H3 Causal`-Upsampler & optionales `ReCaVSR` (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `web/models_module.js`, `web/video_module.js`):** Ergänzt VRAM-bewusstes SeedVR2-Batching + **`SeedVR2 (aus Latent)`**-Finalize, optionale Integration von `H3-Causal-Upsampler` und `ReCaVSR`, Pass-2-`latent_upscaler_engine`-Auswahl sowie Fixes im H3 Scene Manager Finalize und Models Hub.

* **v5.20:**
  * **UI — Kompaktere Topbar-Buttons (`web/index.html`, `web/app.js`):** Verkürzt die Header-Button-Beschriftungen (DE & EN) auf **`✓ ComfyUI ON`** / **`⚡ ComfyUI OFF`**, **`🔄 Restart`** und **`🔄 Reload`** (mit aussagekräftigen Tooltips), damit der **`⚙️` Einstellungen**-Button rechts nicht mehr abgeschnitten wird.
  * **VideoMaker — Speicherorte-Info-Modal (`ℹ️`) (`web/index.html`, `web/video_module.js`, `modules/video_maker.py`):** Ergänzt einen **`ℹ️`**-Button neben **`Browse…`** in der Projektordner-Leiste des H3 Scene Managers, der alle aktuellen Speicherorte (Projektordner, Drafts & Draft-Film, Finals & Final-Film, AV-Latents, Metadaten) jeweils mit einem **📂 Öffnen**-Button anzeigt (`GET /api/video/h3_scenes/paths`, `POST /api/video/h3_scenes/open_path`).

* **v5.19:**
  * **UI — Sanfterer UI-Zoom-Schieberegler (`web/index.html`, `web/app.js`):** Setzt `#inpZoomRange` auf `step="1"` und zeigt beim Ziehen nur eine Vorschau des Prozentwerts an (erst beim Loslassen wird `style.zoom` angewendet), sodass der Regler unter dem Mauszeiger nicht mehr springt.

* **v5.18:**
  * **Bugfix — Video-Modellprüfung erst bei laufendem ComfyUI (`web/video_module.js`, `modules/video_comfy.py`):** Führt den automatischen `checkModels(true)`-Check beim Start erst aus, sobald ComfyUI tatsächlich online ist (kein falsches Download-Modal mehr, wenn StudioCockpit vor ComfyUI gestartet wird), und erweitert `_get_all_model_search_roots()` um WSL-Pfadkonvertierung sowie explizite Kategorie-Subkeys in `extra_model_paths.yaml`.

* **v5.17:**
  * **Bugfix — `MiniMaxH3LatentTailGuide`-Konflikt mit Opening Guide behoben (`modules/video_comfy.py`, `tests/test_h3_scene_continuation.py`):** Entfernt kollidierende `first_frame`-Opening-Guides in `build_h3_scene_continuation_workflow()`, sobald `latent_tail_guide` den Overlap übernimmt (sowohl `MiniMaxH3ImageToVideo.first_frame` im I2V-Modus als auch `MiniMaxH3AddGuide` bei `frame_idx=0` mit RefPacks), während `ref_images.*` im `reference`-Modus erhalten bleiben.

* **v5.16:**
  * **UI — Direkte UI-Zoom-Steuerung (`web/index.html`, `web/style.css`, `web/app.js`):** Ergänzt ein kompaktes `100%`-Zoom-Badge mit Popover-Regler (`70 %–150 %`, `−` / `+`, **Zurücksetzen**, Doppelklick für `100 %`) in der Topbar neben dem Theme-Picker sowie globale Shortcuts `Strg + / − / 0` (`±10 %` / Reset) und `Strg + Mausrad` (`±5 %`). Der Zoom-Wert wird in `localStorage` (`ta_ui_zoom`) gespeichert (inkl. DE/EN-Tooltips und Toast-Feedback).

* **v5.15:**
  * **Bugfix — Automatischer `PDD Acc`-Trunk-Mismatch-Retry (`modules/video_comfy.py`, `tests/test_h3_twopass.py`):** Ergänzt `prefer_family` (`fl2va` / `ref2va`) in `resolve_obvpm_pdd_acc()` sowie `_execute_with_pdd_acc_retry()` in `render_h3_twopass_draft()` und `render_h3_scene_draft()`, um bei einem Trunk-Mismatch in ComfyUI automatisch auf die passende `PDD-Acc`-Datei zu wechseln und einmalig erneut zu versuchen.

* **v5.14:**
  * **VideoMaker — H3-Finalize-Validierungsfehler behoben (`modules/video_comfy.py`):** Entfernt `tp_concat_av` im chunked Pass-2-Pfad nur noch dann, wenn `tp_add_guide_audio` nicht im Workflow enthalten ist. Behebt ComfyUI-Validierungsfehler (`'tp_concat_av'`) beim Finalize mit Audio-Referenz.

* **v5.13:**
  * **VideoMaker — Auto-Reconnect für laufende H3-Scene-Chain-Renders (`web/video_module.js`):** Ergänzt `_resumeH3SceneChainJobIfRunning()`, sodass sich die UI nach einem WebView2-Crash, Reload oder Tab-Wechsel automatisch wieder an laufende `h3sc_draft`- / `h3sc_finalize`-Jobs aus `/api/video/jobs/active` hängt (inkl. Statuszeile, Button-Fortschritt, Hervorhebung der aktiven Szenenkarte und Live-Aktualisierung fertiger Takes über `h3sc_rev`).

* **v5.12:**
  * **VideoMaker — RefPack-Vorschaubilder & On-Demand-VAE-Decode (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/style.css`):** Speichert automatisch `.preview.jpg`-Sidecar-Thumbnails (Einzelbild oder seitenverhältnistreues Contact-Sheet) für neue RefPacks in `models/refpacks/`, zieht sie beim **Umbenennen** und **Löschen** automatisch mit, zeigt `44×44 px`-Thumbnails mit **Lightbox**-Vergrößerung (inkl. **Neu erzeugen**-Button und `no-cache`-Header) in der vollständig sichtbaren **Gespeicherte RefPacks**-Liste und ergänzt die nachträgliche Vorschau-Erzeugung (`BExplainsInspectRefPacks` + H3-VAE) einzeln oder gesammelt für bestehende Packs.

* **v5.11:**
  * **VideoMaker — Stabiler `.tav.json`-Dateiname & RefPack umbenennen (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`):** Geladene Projekte überschreiben nun ihren bestehenden `.tav.json`-Dateinamen (neue Projekte speichern ohne wechselndes Datumssuffix). Ergänzt `rename_refpack()`, `POST /api/video/refpacks/rename` und einen `✏️`-Umbenennen-Button im RefPacks-Manager, der `.safetensors`-Dateien sicher auf der Festplatte umbenennt, den neuen Namen sofort ohne ComfyUI-Neustart anzeigt und aktive Referenzen in offenen Tabs und Szenen automatisch aktualisiert.

* **v5.10:**
  * **VideoMaker — Whisper-Timeline-Button in der Master-Audio-Karte (`web/index.html`, `web/video_module.js`):** Der Button **`🎙 Timeline aus Audio` / `🎙 Timeline from Audio`** wurde in die **Master Audio**-Karte direkt neben **Choose audio** verschoben (Duplikat unter dem Lyrics-Textfeld entfernt). Ein Klick öffnet automatisch das H3-Scene-Manager-Panel, scrollt weich zur Timeline-Status-/Vorschauanzeige und startet die lokale `faster-whisper`-Analyse.

* **v5.09:**

* **v5.08:**
  * **VideoMaker — 1-Sample-Audio-Latent-Rundungsfehler behoben (`modules/video_maker.py`):** Ergänzt einen `+5 ms`-Sicherheitspuffer (`(_expected_aud_steps / 40.0) + 0.005`) beim Audio-Slicing im H3 Scene Manager, damit FFmpeg-/Float-Rundung nicht mehr dazu führt, dass `VAEEncodeAudio` 1 Schritt zu kurz rundet und `MiniMaxH3GuidedContinuationWindow` abstürzt.

* **v5.07:**
  * **VideoMaker — Smartes RefPack-Filtering & Rollen-Renumbering (`modules/video_comfy.py`, `modules/video_maker.py`):** Ergänzt `filter_and_renumber_refpacks_for_prompt()`, sodass jede Szene nur die tatsächlich im Prompt referenzierten RefPacks übergibt und erkannte Tags intern pro Rolle auf `1..k` umnummeriert (verhindert doppelte/falsche Charaktere und spart VRAM, während Multi-Charakter-Szenen erhalten bleiben).

* **v5.06:**
  * **VideoMaker — Auto-Höhe für das H3-Scene-Manager-Raster (`web/index.html`):** `#vm_h3ScListBox` wurde von fester `height:256px; max-height:900px; overflow-y:auto;` auf `height:auto; overflow-y:visible;` geändert, damit alle Szenen in längeren Musikvideos ohne manuelles Vergrößern sichtbar sind.

* **v5.05:**
  * **VideoMaker — RefPack-Filtering für höhere Rollen-Indizes behoben (`modules/video_comfy.py`):** `filter_refpacks_for_prompt()` behält nun frühere Einträge desselben Rollen-Buckets in Reihenfolge bei, wenn ein höherer Index wie `<Character 2>` oder `<Item 2>` ohne `<Character 1>` / `<Item 1>` referenziert wird.

* **v5.03:**
  * **VideoMaker — H3-Scene-Manager-Reroll-Warteschlange (`web/index.html`, `web/video_module.js`):** Ergänzt eine kompakte Warteschlangen-Leiste (`#vm_h3ScRerollQueueWrap`) unter dem Inline-Vorschauplayer (`#vm_h3ScInlinePlayerWrap`). Ein Klick auf **Reroll** während eines laufenden Jobs reiht zusätzliche Szenen in `_h3ScRerollQueue` ein – mit einzelnen Entfernen-Buttons (`×`) und **Clear**.

* **v5.01:**
  * **VideoMaker — Sprachabhängige Storyboard-Titel & Inline-Bearbeitung (`modules/video_maker.py`, `web/video_module.js`, `web/style.css`):** `_build_storyboard_llm_prompt()` fordert `title` und `camera` nun explizit in der aktiven App-Sprache (Englisch oder Deutsch, ohne `Scene N:`-Präfix) an, während `prompt` auf Englisch bleibt. Fallback-Titel und Template-Phasen in `_normalize_storyboard_scenes()` / `_generate_storyboard_template()` beachten nun `get_server_lang()`. Doppelte `Scene N:` / `Szene N:`-Präfixe werden in `.scene-badge` ausgeblendet und Szenentitel sind direkt inline editierbar (inkl. Sync mit dem H3 Scene Manager).

* **v5.00:**
  * **Einstellungen — Offline-sicherer Ko-fi-Support-Badge (`web/index.html`, `web/style.css`, `web/app.js`):** Ergänzt einen Ko-fi-Button (`https://ko-fi.com/thomoart`) links im Footer der Einstellungen neben **Speichern** – umgesetzt als Inline-SVG (offline-sicher in WebView2) mit DE/EN-Übersetzung.

* **v4.99:**
  * **VideoMaker — Optionale H3 D-Premium Two-Pass-Pipeline, Sliding-Window-Chunking & UI-Feinschliff (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `web/video_module.js`, `web/index.html`, `web/models_module.js`):** Ergänzt optionale **D-Premium** Two-Pass-Profile (Pass-1/2-LoRA-Split, Audio-Lock, bf16-Upscaler, CRF 15, `MiniMaxH3SigmaShift (12/3)`, `PDD Acc`-Pass-1-Unterstützung), die **H3 D-Premium**-Karte unter **Modelle → VideoMaker**, `> 5s` Sliding-Window-Chunking in Pass 2 (`chunking_min_seconds = 3.0s` für 24 GB VRAM), übersprungene RefPack-Vision-Re-Codierung in Pass 2 (`denoise <= 0.35`), Pass-2-Profil-Auswahl pro Szene (`Auto`/`8+3`/`8+4`/`8+5`), `-16 LUFS`-Audio-Normalisierung, monotonen Fenster-Fortschrittsbalken in Pass 2 (`Szene`/`Fenster`), persistente `Project Folder`- und `localStorage`-Einstellungen, Badge für letzte Renderzeit, responsive Quick-/Long-/Morph-Layouts sowie DE/EN-Lokalisierungs-Fixes.
  * **Doku & Credits (`README.md`, `README.de.md`):** Klargestellt, dass Drittanbieter-Modellgewichte nicht mitgeliefert werden, `comfyui-vrgamedevgirl` als konzeptionelle Inspiration genannt und veraltete Credits (Lantern House Edition / CodexMundi) entfernt.

* **v4.98:**
  * **Fix — HTTP-404 bei wiederholten ComfyUI-Cache-Läufen behoben (`modules/video_comfy.py`):** Entfernt `os.remove(cand)` aus `_download_comfy_artifact()`, damit ComfyUI-Cache-Treffer (erneuter Lauf mit gleichem Prompt/Seed) weiterhin auf ihre gespeicherten Output-Dateien zugreifen können statt mit `HTTP Error 404: Not Found` abzubrechen.

* **v4.97:**
  * **Fix — Player-Tab-Upscale & Retake für benutzerdefinierte H3-Scene-Manager-Projektordner (`modules/video_maker.py`, `web/video_module.js`):** Ergänzt `_resolve_video_url_to_path()`, um neben `/api/video/output/*` und vollständigen URLs nun auch `/api/video/h3_scenes/file?project=...&kind=...&name=...` (inkl. Path-Traversal-Schutz) in `/api/video/upscale`, `/api/video/retake` und der Continuity-Prompt-Extraktion aufzulösen. Behält in `btnRunPostUpscale` und `btnRunRetakeStitch` den Query-String für `/api/video/h3_scenes/file?...` bei, statt ihn per `.split("?")[0]` abzuschneiden. Behebt *„Quellvideo wurde nicht gefunden.“* beim Upscalen von H3-**Full-Video** / Szenen im **Player**-Tab.

* **v4.96:**
  * **Fix — Exakte 40-Hz-Rundung beim Audio-Slice für H3 Scene Continuation (`modules/video_maker.py`):** Setzt `slice_dur` in `_h3sc_render_draft_worker()` nun exakt auf `round(_h3_fr * 40 / fps) / 40.0` und behebt den letzten 1-Schritt-Rundungsfehler bei `.667`-Dauern (z. B. `13 s` → `328 fr` → `got 546` statt `547`), weil `VAEEncodeAudio` abrundet, während `.000`- und `.333`-Dauern exakt bleiben.

* **v4.95:**
  * **Hotfix — RefPacks-Anzeige wiederhergestellt & `Draft-Vorschau bauen` lokalisiert (`modules/video_comfy.py`, `web/index.html`, `web/video_module.js`):** Behebt eine `v4.94`-Regression, bei der der strenge Abgleich von `list_refpacks()` gegen `get_refpacks_dir()` RefPacks ausblendete, wenn `models/refpacks` über `extra_model_paths.yaml` anderswo liegt; `delete_refpack()` blendet nun gezielt nur gelöschte Dateinamen über `self._deleted_refpacks` aus. `#vm_btnH3ScRebuildDraft` wurde zweisprachig in **„Draft-Vorschau bauen“** / **„Stitch Drafts“** umbenannt (inkl. Tooltip und Toasts).

* **v4.94:**

* **v4.92:**
  * **MusicMaker — Globaler Fortschrittsbalken & `✕`-Abbrechen-Button im VideoMaker-Stil (`web/music/index.html`, `web/music/style.css`, `web/music/app.js`):** Ergänzt `#mmGlobalJobBar` direkt unter der MusicMaker-Tab-Leiste, damit laufende Jobs auch in **AI Cover** und allen anderen Tabs sichtbar bleiben (`#btnRunCover` wird währenddessen deaktiviert). Ersetzt den breiten roten `Cancel`-Button darunter durch den kompakten `.vm-btn-cancel-gen`-Button (`✕`) im VideoMaker-Stil direkt rechts neben dem Fortschrittsbalken.

* **v4.91:**
  * **MusicMaker — Quality Presets für MiniMax Music 3 & ACE Flash (`modules/music_maker/music_service.py`, `web/music/app.js`):** Bindet `PLENIO_QUALITY_PRESETS` in `_build_plenio_v2_song_fields()` ein, sodass MiniMax Music 3 nun `lyrics_fidelity` (Best of 2/3 Takes bei `high`/`ultra`) und `finish.hq_mastering` (UniverSR bei `ultra`) übernimmt. Ergänzt `ACE_FLASH_QUALITY_PRESETS` in `_build_ace_flash_prompt()` zur Steuerung von `KSampler.steps` und `loop_depth` (`draft`: 12/1+1, `standard`: 20/3+2, `high`: 32/4+3, `ultra`: 48/5+4). Blendet `#qualityPresetField` wieder für alle Song-Engines ein, inkl. dynamischer Engine-spezifischer Tooltips.

* **v4.90:**
  * **Modelle-Manager — BExplains RefPacks in *Modelle → Nodes* ergänzt (`server.py`):** `ComfyUI-RefPacks` (`BExplainsLoadRefPack`) und `ComfyUI-MiniMax-H3-RefPacks` (`BExplainsRefPackToH3`) in `OPTIONAL_NODE_PACKS` aufgenommen, sodass beide Packs jetzt direkt unter **Modelle → Nodes** erkannt und per 1-Klick installiert werden können.

* **v4.89:**
  * **Fix — H3 Scene Manager: Audio-Latent-Längenkonflikt behoben (`modules/video_maker.py`):** Richtet `slice_dur` in `_h3sc_render_draft_worker()` bei Szenen ohne Continuation auf das MiniMax-H3-`17k + 5`-Raster aus (`audio_cursor_sec` läuft weiter um `duration` mit) und polstert Slices in `_slice_audio_segment()` per `-af apad=whole_dur=...` exakt auf Länge auf. Behebt den Fehler `previous_av_latent audio temporal length must be 603 for 362 frames, got 600` in `MiniMaxH3GuidedContinuationWindow` bei Szenendauern ungleich `8 s` (z. B. `5 s`, `10 s`, `15 s`) mit Master-Audio.

* **v4.88:**
  * **Fix — Seitenleisten-Status für `PDD Acc` & Temporal De-Smear immer aktualisieren (`web/video_module.js`):** Ruft `refreshObvpmStatus()` nun beim Start, bei Sprachwechsel sowie beim Wechsel von ComfyUI auf online in `pollStatus()` immer auf (statt nur bei aktivierter OBVPM-Checkbox). Behebt, dass `Turbo (8 Steps — PDD Acc)` in der Seitenleiste unter dem standardmäßig aktiven H3 Scene Manager fälschlich auf `disabled` / „Node fehlt“ stehen blieb. OBVPM-spezifische Hinweise (`restartBanner` und `conflictBox`) bleiben auf `chkObvpmEnabled` begrenzt.

* **v4.87:**
  * **Fix — H3 Scene Manager: Master-Audio-Validierung & sichtbare UI-Warnungen (`modules/video_maker.py`, `web/video_module.js`):** `_h3sc_validate_master_audio()` prüft in den H3-Scene-Manager-Endpoints `render_draft`, `reroll_scene` und `finalize` nun vor dem Start, ob die gesetzte Master-Audio-Datei existiert und FFmpeg verfügbar ist (HTTP `400` mit klarer Meldung statt leisem Render ohne Ton). Über `active_job["warning"]` / `_h3sc_record_audio_warning()` werden Audio-Slicing- und Muxing-Fehler in `_pollH3SceneChainJob()` sichtbar als Warnung + Toast angezeigt; ein `error`-Listener auf `#vm_obvpmMasterAudioPreview` warnt zudem sofort, falls eine Master-Audio-Datei nicht geladen werden kann (`0:00 / 0:00`).

* **v4.86:**
  * **Fix — Master-Audio-Vorschau-Preload & Bereinigung alter Eclipse-Reste (`web/index.html`, `web/video_module.js`, `modules/video_comfy.py`, `README.md`, `README.de.md`):** Ergänzt `preload="metadata"` an `#vm_obvpmMasterAudioPreview` und ruft `preview.load()` nach dem Setzen von `preview.src` in `updateObvpmAudioUi()` auf, damit der Master-Audio-Player die Dauer direkt lädt statt bei `0:00 / 0:00` stehen zu bleiben. Entfernt die letzten veralteten `ComfyUI_Eclipse`-Verweise aus beiden READMEs sowie den alten `'eclipse'`-Fallback-Hinweis/Docstring in `modules/video_comfy.py`.

* **v4.85:**
  * **Fix — `ComfyUI-MiniMaxH3-Director`-Erkennung & H3-Audio-Muxing (`server.py`, `modules/video_maker.py`):** Korrigiert `handle_plato_keys()`, das fälschlich auf `MiniMaxH3ChunkFeedForward` statt `NGContextConnector` / `NGH3Director` prüfte (sodass die **Modelle**-Seite bei installiertem Pack nicht mehr **Install Node** anzeigt), und gleicht `OPTIONAL_NODE_PACKS` auf `["NGH3Director", "NGContextConnector"]` an. Ergänzt `/uploads/`-Legacy-Unterstützung in `resolve_audio_file()`, erhöht das FFmpeg-Timeout in `mix_audio_to_quick_clip()` von `60s` auf `300s` und loggt Audio-Mux-Fehler sowie nicht aufgelöste `master_audio`-Pfade in den H3-Scene-Manager-Workern statt sie still zu ignorieren.

* **v4.84:**
  * **Fix — HTTP-Range-Unterstützung für hochgeladene Audio-/Mediendateien (`modules/video_maker.py`):** Stellt `/api/video/uploads/` auf `_serve_file_with_range()` um (`Accept-Ranges: bytes` und `206 Partial Content`) und ergänzt die MIME-Types `.flac`, `.ogg` und `.m4a`, damit `<audio>`-Player wie das Master-Audio in Chromium/WebView2 Dauer, Seeking und Wiedergabe sauber laden statt ausgegraut bei `0:00 / 0:00` stehen zu bleiben.

* **v4.83:**
  * **VideoMaker — Einheitliche Frame-Dropzones im RefPacks Studio (`web/video_module.js`, `web/style.css`):** Die eigenen Upload-Felder im **RefPacks Studio**-Tab wurden durch exakt dieselben `.frame-slots`- / `.frame-box`- / `.frame-dropzone`-Komponenten (`220px` Höhe, `btn-remove-frame` und `Durchsuchen`-Button) wie in **Quick Clip** und **Long Clip** ersetzt; das nicht mehr benötigte Dropzone-CSS wurde entfernt.

* **v4.82:**
  * **VideoMaker — Eigener RefPacks-Tab, SVG-Tab-Leiste & Storyboard-Aktionsleiste (`web/index.html`, `web/video_module.js`, `web/style.css`):** Neuer zentraler **RefPacks**-Tab für Erstellung (Hauptbild + optionales Close-up per Drag & Drop, Pack-Name, Auflösung, Überschreiben) und Bibliotheksverwaltung (Nutzungs-Badges + dauerhaftes Löschen); die Inline-Panels in **Storyboard**, **Quick** und **Long** enthalten nur noch Zuweisung, Prompt-Chips und einen `Verwalten`-Sprungbutton. `#vm_tabs` wurde auf monochrome Outline-SVG-Icons mit Kurzlabels (`Storyboard`, `Quick`, `Long`, `Lipsync`, `Morph`, `RefPacks`, `Player`), Hover-Tooltips und automatisches Einklappen in ein themed Dropdown bei schmaler Spalte umgestellt. Die **Timeline-&-Storyboard**-Aktionsleiste nutzt nun gruppierte monochrome SVG-Icon-Buttons (`Speichern`, `Laden`, `Szene`, `Standard`, `Leeren` | `Animatic`, `Export`).

* **v4.81:**
  * **VideoMaker — Prompt-basierte RefPack-Filterung im H3 Scene Manager (`modules/video_comfy.py`, `modules/video_maker.py`, `tests/test_refpack_prompt_filter.py`):** `filter_refpacks_for_prompt()` ergänzt und in `_h3sc_render_draft_worker()` sowie `_h3sc_finalize_worker()` eingebunden, sodass jede Szene nur noch RefPacks erhält, deren `<role N>`-Tag (Groß-/Kleinschreibung egal, inkl. `character`/`subject`- und `video`/`motion`-Aliase) tatsächlich im Prompt vorkommt. Abgesichert durch 5 Unit-Tests.

* **v4.80:**
  * **VideoMaker — H3 Scene Manager standardmäßig aktiv & volle DE/EN-Parität (`web/index.html`, `web/video_module.js`):** Aktiviert die Checkbox **H3 Scene Manager** standardmäßig, sofern noch keine Präferenz gespeichert ist (und OBVPM nicht explizit aktiv ist), bestätigt 457/457 synchrone `I18N`-Keys, übersetzt die Option `Qualität`/`Quality` im Draft-Steps-Menü sowie die verbleibenden 15 fest verdrahteten deutschen Toast-/Statusmeldungen im H3 Scene Manager (`startH3SceneChainDraft`, `generateSceneContinuityPrompt`, `describeSceneReferenceImage`).

* **v4.79:**
  * **VideoMaker — H3 Two-Pass, Szene löschen & RefPack-Close-up-Encoding (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/index.html`, `tests/test_h3_twopass.py`, `tests/test_refpacks_encode.py`):** Ergänzt H3 Two-Pass PDD-Fallback, `17k + 5`-Raster-Snap, Bulk-Approve, Finalize-Chain-Rebuild, `POST /api/video/h3_scenes/delete_scene`, Standard-RefPack-Auflösung `reference_megapixels = 1.0`, optionales Close-up-Bild über separate `BExplainsH3EncodeImages`-Sockets sowie Theme-Variablen für Textareas.
  * **Core — ComfyUI-`/api/*`-Präfix & Entfernung des Eclipse-Legacy-Backends (`comfy_client.py`, `server.py`, `modules/discord_gif.py`, `modules/prompt_library.py`, `modules/video_comfy.py`, `modules/music_maker/comfy_client.py`, `StudioCockpit.spec`, `tests/test_lipsync_compat.py`):** Stellt direkte ComfyUI-HTTP-Aufrufe auf den `/api/`-Präfix um und entfernt das veraltete Legacy-Backend `ComfyUI_Eclipse` (`minimaxH3Lipsync_v41.json`, Backend-Umschalter und Legacy-Checkboxen).
  * **MusicMaker — Plenio-Hörproben & Timings (`web/music/app.js`, `web/music/i18n.js`, `web/music/style.css`, `modules/music_maker/music_service.py`, `modules/music_maker/srt_translate.py`, `tests/test_music_writer_model.py`):** Ergänzt 20-s-Stil-Hörproben auf Klick (von Plenio GitHub Pages) sowie eine `buildTimingsSummary()`-Anzeige.

* **v4.78:**
  * **Fix — MusicMaker `writer.model`-Validierung & saubere HTTP-Fehlermeldungen (`modules/music_maker/music_service.py`, `modules/music_maker/comfy_client.py`, `web/music/app.js`, `tests/test_music_writer_model.py`):** Der harte Fallback `"gemma4_e4b_it_fp8_scaled.safetensors"` bei nicht verfügbaren `PlenioWriterChoice`-Choices wurde entfernt (`workflow_defaults()` liefert dann `None` und `S.defaults` wird einmalig nachgeladen, sobald ComfyUI online geht). Zudem wird `writer.model` gegen die Plenio-v2-`minimax-song`-Feldauswahl validiert (inkl. einmaligem Retry ohne `writer.model` bei Ablehnung), damit reine GGUF-/Windows-Portable-Setups keinen HTTP-400-Fehler mehr bekommen; in `_format_http_error()` entfällt außerdem das angehängte `"None"` bei fehlenden Details.

* **v4.77:**
  * **VideoMaker — Klarere Master-Audio-Beschriftung, Hilfe & DE/EN-Vollständigkeit (`web/index.html`, `web/video_module.js`):** Checkbox in **„Nach dem Rendern Original-Audio als Filmton setzen (ersetzt Szenen-Ton)“** / **„Set original audio as final track after rendering (replaces scene audio)“** samt klaren Tooltips umbenannt, aufklappbare **`?`-Hilfe-Box für Master-Audio** (`sbHelpMasterAudioHtml`) ergänzt, Storyboard-/OBVPM-/RefPacks-Hilfetexte aktualisiert, fehlende `resFormatHelpTitle`-/`resFormatHelpHtml`-Keys ergänzt, verbleibende fest verdrahtete Tooltips/Labels in Seitenleiste, Master-Audio-Karte, H3 Scene Manager und OBVPM-Leiste zweisprachig gemacht und `applyObvpmI18n()` sowie Plato's-Key-Standardtexte in `applyI18n()` eingebunden.

* **v4.76:**
  * **VideoMaker — Portable H3-Scene-Manager-Metadaten & Auto-Erkennung (`modules/video_maker.py`, `web/video_module.js`):** Spiegelt `project_config.json` nach `<Projektordner>\` und `scene_XXX.meta.json` nach `<Projektordner>\latents\` (inkl. automatischem Backfill für bestehende Projekte sowie Pfad-Korrektur beim Verschieben von Projektordnern). `GET /api/video/h3_scenes/list` und `POST /api/video/h3_scenes/pick_folder` erkennen und importieren H3-Szenenketten jetzt automatisch aus einem gewählten Projektordner oder einer geladenen `.tav.json`-Datei; beim Projektwechsel bleibt der Projektordner synchron.

* **v4.75:**
  * **VideoMaker — Natives MiniMax-H3-Lipsync & Backend-Auswahl (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/index.html`, `tests/test_lipsync_compat.py`):** Neue native Pipeline (`build_native_lipsync_workflow()`) mit Backend-Auswahl (`auto` / `native` / `eclipse`), SRT-Untertitel-Rendering und erweiterten Kompatibilitätstests.
  * **VideoMaker — H3 Scene Manager / Scene Continuation (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `web/video_module.js`, `web/index.html`, `tests/test_h3_scene_continuation.py`):** Optionale AV-Latent-Tail-Continuation (`ComfyUI-Minimax-H3-Continuation`, `17k + 5` / `17k`-Raster), Multi-Take-Verwaltung, Seam-Preview, Lyrics-Timeline-Abgleich, optionale Vocal-Isolation (`ComfyUI-MelBandRoFormer` / `MelBandRoformer_fp16.safetensors`) sowie Galerie-Ordner-Ausschlüsse.
  * **Test-Build Auto-Update-Schutz (`modules/updater.py`, `build_dist.bat`, `tests/test_updater.py`):** Markiert Builds aus Nicht-`main`/`master`-Branches (oder mit `--test`) automatisch per `.test_build` und deaktiviert Auto-Update-Checks und Installationen.

* **v4.74:**
  * **Image Edit — Wiederverwendbare Prompt-Presets mit Vorschaubildern (`modules/image_edit_presets.py`, `server.py`, `web/index.html`, `web/ie_presets.js`, `web/style.css`, `StudioCockpit.spec`):** Getrennte Preset-Ablage (`data/image_edit_presets.json` + WebP-Vorschaubilder in `data/image_edit_previews/`) mit `/api/image_edit_presets/*`-Endpoints (inkl. **JSON-Import & -Export** mit eingebetteten Vorschaubildern) und kompakter **Library**- & **Speichern**-Leiste direkt in **Edit-Anweisung** (**Library**-Modal im Styles-Design ohne AI/Mix sowie **Speichern/Bearbeiten**-Modal mit Bildupload oder Übernahme aus dem aktuellen Edit-Ergebnisviewer).

* **v4.73:**
  * **Fix — Natives Einfügen aus der Zwischenablage ohne Browser-Abfrage (`server.py`, `web/gif_module.js`, `web/music/app.js`):** `POST /api/clipboard/read` liest UTF-16-Text (`CF_UNICODETEXT`) unter Windows direkt per Win32-API (`ctypes`) aus; die Rechtsklick-**Einfügen**-Handler im Studio und MusicMaker nutzen ihn zuerst, sodass die WebView2-/Chromium-Berechtigungsabfrage entfällt.

* **v4.71:**
  * **VideoMaker — Volle Eclipse-Lipsync-Kompatibilität für `ComfyUI_Eclipse` v4.4.x+ (`modules/video_comfy.py`, `tests/test_lipsync_compat.py`):** `_patch_retired_eclipse_loaders()` ersetzt die 4 entfernten Eclipse-Loader-/LoRA-Nodes (`Smart Model Loader`, `IO Checkpoint Loader`, `Lora Stack`, `Lora Stack apply`) bei Bedarf automatisch durch ComfyUI-Core-Nodes (`UNETLoader`, `LoraLoaderModelOnly`, `CLIPLoader`, `VAELoader`). Dadurch laufen volles Eclipse-Lipsync und `PlatosKeyPatchCLIP` auch mit aktuellem `tmode-1960/ComfyUI_Eclipse`, ohne ältere Installationen anzutasten. Abgesichert durch neue Unit-Tests in `tests/test_lipsync_compat.py`.

* **v4.70:**
  * **Fix — Lipsync-Fallback bei entfernten `ComfyUI_Eclipse`-Nodes (`modules/video_comfy.py`, `server.py`):** `build_lipsync_workflow()` prüft nun alle für `minimaxH3Lipsync_v41.json` benötigten Eclipse-Nodes (`Smart Model Loader [Eclipse]`, `IO Checkpoint Loader [Eclipse]`, `Lora Stack [Eclipse]`, `Lora Stack apply [Eclipse]`) und fällt bei neueren `tmode-1960/ComfyUI_Eclipse`-Versionen (v4.4.x+) automatisch auf den **MiniMax-H3-Director-Fallback** zurück; zudem wurde das entfernte `Lora Stack apply [Eclipse]` aus dem `OPTIONAL_NODE_PACKS`-Check im **Modelle → Nodes**-Tab entfernt.

* **v4.69:**
  * **Modelle-Manager — `ComfyUI_Eclipse`-Fork im Nodes-Tab ergänzt (`server.py`):** `tmode-1960/ComfyUI_Eclipse` in `OPTIONAL_NODE_PACKS` eingetragen (prüft `MiniMax H3 Audio Timeline Planner V2 [Eclipse]` und `Lora Stack apply [Eclipse]`), sodass das Pack direkt unter **Modelle → Nodes** erkannt und per 1-Klick installiert/aktualisiert werden kann.

* **v4.68:**
  * **Fix — Passender Custom-Node-Pack-Hinweis bei ComfyUI-`missing_node_type`-Fehlern (`modules/video_comfy.py`):** `_format_http_error()` ordnet fehlende Nodes nun dem tatsächlichen Repository zu (`[Eclipse]` → `ComfyUI_Eclipse`, `VHS_` → `ComfyUI-VideoHelperSuite`, `PlatosKey` → `ComfyUI-H3-Text-Encoders`, `BExplains`/`RefPack` → `ComfyUI-RefPacks`, `Plenio` → `Plenio-Music-Production-System`, `OBVPM`/`H3Timeline` → `comfyui-obvpm-timeline`, `NGH3`/`NGContext` → `ComfyUI-MiniMaxH3-Director`) und nutzt sonst einen neutralen Hinweis statt pauschal `ComfyUI-MiniMaxH3-Director` zu nennen.

* **v4.67 (Zusammenfassung seit v4.63: v4.64 – v4.67):**
  * **VideoMaker — Projektweite BExplains RefPacks & `<Character n>`-Chips im Storyboard Director (`web/index.html`, `web/video_module.js`, `modules/video_maker.py`, `modules/video_comfy.py`):** Einklappbares projektweites **RefPacks**-Panel und klickbare `<Character n>`- / Rollen-Chips direkt unter jedem Szenen-Prompt im Storyboard Director ergänzt (gespeichert im UI-State & in `.tav.json`-Projektdateien). Aktive RefPacks funktionieren nun im **Einzelszenen-Render**, im **kompletten Storyboard-Render** und in der **OBVPM-Latent-Kette** (inkl. automatischer Tag-Filterung pro Szene, sodass RefPacks ohne Tag im Prompt übersprungen werden).
  * **VideoMaker — Vereinheitlichtes `Sampling / Steps`-Dropdown (`web/index.html`, `web/video_module.js`, `modules/video_comfy.py`):** `pdd_acc` (**8 Steps — PDD Acc**) und `turbo_4step` (**4 Steps — Schnell**) direkt in `#vm_selTurboMode` integriert und die doppelten OBVPM-Checkboxen entfernt.
  * **MusicMaker — Eigene Vorlage (`music_maker/plenio_templates.json`):** Vorlage `custom/glass-and-wind-ballad` (*Glass and Wind — Cinematic Ballad*) ergänzt.

* **v4.63:**
  * **Image Studio — Fix: Vorschaubilder beim Import bereits vorhandener Styles wiederherstellen (`modules/style_library.py`):** Beim Import einer JSON-Exportdatei mit Styles, die lokal bereits existieren, überspringt `POST /api/styles/import` weiterhin das Duplikat, speichert ein mitgeliefertes `preview_base64`-Bild jetzt aber unter der vorhandenen Style-ID (inkl. Zähler in `previews_restored`).

* **v4.62:**
  * **Image Studio — Optionale Vorschaubilder für alle Styles (`modules/style_library.py`, `web/style_library.js`, `web/index.html`):** Optionale WebP-Vorschaubilder auf **alle** Styles (Built-in Fooocus, Packs und Custom) ausgeweitet – ohne zugewiesenes Bild bleibt die App-/Release-Größe unverändert. `/api/styles/export` enthält nun zusätzlich eine `style_previews`-Map für Built-in-/Pack-Vorschaubilder, und `/api/styles/import` stellt sie wieder her (`previews_restored` im Toast). Die kompakte SVG-Pill (**Hochladen**, **Aktuelles Studio-Bild verwenden**, **Vorschau entfernen**) erscheint nun auf jeder Style-Karte, während **Bearbeiten** und **Löschen** bei Custom Styles bleiben.

* **v4.61:**
  * **Image Studio — Vorschaubilder für Custom Styles & kompakte SVG-Icon-Leiste (`modules/style_library.py`, `web/index.html`, `web/style_library.js`, `web/style.css`):** Optionale WebP-Vorschaubilder (`data/style_previews/<id>.webp`, max. 512×512) für eigene Styles ergänzt — inkl. `GET /api/styles/preview/<id>`, `POST /api/styles/preview`, `POST /api/styles/preview/delete`, automatischem Löschen beim Entfernen eines Styles sowie vollständiger Einbindung in JSON-**Export** (`preview_base64`, v2) und **Import**. Karten mit Bild zeigen links ein lazy-geladenes `82×82 px`-Vorschaubild mit Klick-Lightbox (Built-in-Styles bleiben kompakt ohne Platzhalter). Neue kompakte Outline-SVG-Pill-Leiste auf eigenen Style-Karten und im Speichern/Bearbeiten-Dialog für **Hochladen**, **Aktuelles Studio-Bild verwenden**, **Vorschau entfernen**, **Bearbeiten** und **Löschen** (DE/EN).

* **v4.60:**
  * **VideoMaker — BExplains RefPacks `picture`-Rolle & `<Reference n>`-Tags (`modules/video_comfy.py`, `web/video_module.js`):** Rolle `picture` (`<Picture n>`) in `valid_roles`, `REFPACK_ROLES` und `REFPACK_TAG_PREFIX` ergänzt und Label sowie Quick-Chip-Präfix von `reference` auf `<Reference n>` umgestellt. Prüft automatisch `/object_info/BExplainsAddRefPack`, sodass ältere `BExplains_RefPacks`-Versionen (≤ 1.4.1) `picture` ausblenden, `Reference (<Picture n>)`-Labels/Chips behalten und im Backend sicher auf `reference` zurückfallen.

* **v4.59:**
  * **VideoMaker — MiniMax H3 Two-Pass Workflow (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`, `web/index.html`, `tests/test_h3_twopass.py`):** H3-Two-Pass-Workflow (`Draft → Finalize / Redecode`) mit nebeneinanderliegendem RefPacks-/Two-Pass-Layout in Quick Clip, Morph und Long Clip sowie optionalem Fast Draft (480p + Turbo, standardmäßig aus) gemerged. Trennt bzw. verkettet kombinierte AV-`NestedTensor`-Latents korrekt per `LTXVSeparateAVLatent` / `LTXVConcatAVLatent` um `SaveLatent` / `LoadLatent`.
  * **VideoMaker — Long-Clip-UI aufgeräumt (`web/index.html`, `web/video_module.js`):** Redundante Checkbox `Enable Turbo Sampling` (`vm_chkLongTurbo`) und deren Zwei-Wege-Sync in Long Clip entfernt; Long Clip liest `isTurboMode()` / `getTurboMode()` jetzt direkt aus dem globalen Seitenleisten-Dropdown (`Pika H3 Flex (6 Steps)` bleibt erhalten).
  * **OBVPM- & H3-Two-Pass-Ausgabeordner (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/gallery_indexer.py`, `server.py`):** Neue OBVPM-Projekte werden unter `_obvpm/<projekt>` im ComfyUI-Output-Ordner gruppiert (bestehende Top-Level-Ordner funktionieren weiter für Resume/Export). `_obvpm` und `tA_H3TwoPass` sind sowohl in `gallery_indexer.py` als auch im Galerie-Strip-Scanner in `server.py` ausgeschlossen, damit VHS-Vorschaubilder nicht mehr zwischen generierten Bildern auftauchen.

* **v4.58:**
  * **VideoMaker — Live-Renderbalken für einzelne Storyboard-Szenen (`modules/video_maker.py`, `web/video_module.js`):** `POST /api/video/render_scene` in `active_job` samt `progress_callback` / `cancel_check` eingebunden (synchroner Antwortvertrag bleibt erhalten) und `renderSingleScene()` an `beginVmButtonProgress()` + `/api/video/jobs/active`-Polling angebunden, sodass auch beim Rendern einzelner Szenen im Storyboard Fortschrittsbalken, Prozentzahl, Laufzeit, Phase und **Aktion abbrechen**-Button angezeigt werden.

* **v4.57:**
  * **MusicMaker — Song-Import per Drag & Drop in die History (`modules/music_maker/music_service.py`, `web/music/index.html`, `web/music/style.css`, `web/music/app.js`, `web/music/i18n.js`):** Neuer Endpunkt `POST /api/music/history/import` und kompakte Drag-&-Drop- / Dateiauswahl-Zone im **History**-Tab zum erneuten Importieren von `.flac`-, `.mp3`-, `.wav`-, `.ogg`-, `.opus`- und `.m4a`-Dateien (auch mehrere auf einmal). Bei Plenio-`.flac`-Dateien werden eingebettete `plenio.record/1`-Metadaten (`PLNO`-Block) automatisch ausgelesen (**Titel**, **Style**, **Lyrics**, **Artwork-Prompt** und **Score**), sodass **In Editor laden** alle Originalfelder sofort wiederherstellt.
  * **MusicMaker — ACE-Flash-Dateiname mit Song-Titel (`modules/music_maker/music_service.py`):** Verwendet für das `SaveAudioAdvanced`-`filename_prefix` nun den bereinigten Song-Titel statt fest `ace-song` (Fallback `ace-song`, falls kein Titel angegeben ist), sodass Audio- und `.srt`-Dateien den vergebenen Songnamen tragen.

* **v4.56:**
  * **Modelle-Manager — MiniMax-Music-3-Downloads ergänzt (`server.py`):** Karte **MiniMax Music 3 (Plenio 2.0 / MusicMaker)** mit 1-Klick-Hugging-Face-Downloads und Zielordnern für `minimax_music3_dit_fp16.safetensors` (`diffusion_models`), `minimax_music3_text_encoder_pruned_int8_convrot.safetensors` (`text_encoders`) und `minimax_music3_dav.safetensors` (`vae`) in **Modelle → MusicMaker** ergänzt.

* **v4.55 (Zusammenfassung seit v4.52: v4.53 – v4.55):**
  * **Fix — MusicMaker-UI ohne Plenio (`web/music/app.js`):** `#tabs button`-Handler und `showTab()` auf `[data-tab]` eingeschränkt (inkl. `if (!name) return;`), damit ein Klick auf **Einstellungen (`⚙️`)** nicht mehr den **Songtext**-Bereich ausblendet; **Studio Tools** (`#plenio2Card`) werden nun auch bei verfügbarem `ACE Flash` angezeigt (inkl. amber `Plenio fehlt`-Badge ohne Plenio); und `refreshStatus()` baut `#briefForm` bei Fallback-Optionen nicht mehr alle 6 Sekunden neu auf, sodass **Vorlage**- und **Genre**-Dropdowns offen bleiben.
  * **Modelle-Manager — `Plenio-Music-Production-System` im Nodes-Tab (`server.py`, `web/models_module.js`):** `Plenio-Music-Production-System` (`PlenioLoudness`, `PlenioSongBrief`, `PlenioEngine`, `PlenioAudioModelLoader`) in `OPTIONAL_NODE_PACKS` eingetragen, sodass es im **Nodes**-Tab erkannt und per 1-Klick installiert werden kann; den Hinweis **„ComfyUI / Plenio prüfen“** unter **MusicMaker Engines** durch **„Node fehlt: Plenio“** inkl. Button **„Im Tab „Nodes“ installieren →“** ersetzt.
  * **Fix — ComfyUI-Neustart unter Windows & Port-Konflikt-Schutz (`server.py`):** `handle_restart_comfy()` nutzt nun die konfigurierte `comfy_url` und probiert `POST` vor `GET` gegen `/api/manager/reboot`, `/manager/reboot` und `/manager/restart` (inkl. Erkennung sofortiger Verbindungsabbrüche beim In-Place-Neustart). `_stop_comfy_on_port()` prüft IPv4 und IPv6, gibt zurück, ob der Port tatsächlich frei ist, ermittelt Windows-PIDs vor `taskkill /T /F` erneut und ergänzt einen PowerShell-Fallback (`Stop-Process -Force`). Verhindert das Öffnen eines zweiten Terminals, solange der alte Port noch belegt ist (liefert stattdessen HTTP `409` `PORT_STILL_IN_USE`).

* **v4.52 (Zusammenfassung seit v4.44: v4.45 – v4.52):**
  * **VideoMaker — RefPacks-Erstellung, Cache-Bypass, Löschen & Auto-Auswahl (`modules/video_comfy.py`, `modules/video_maker.py`, `web/video_module.js`):** `NameError` (`500`) bei **Create from Start Frame** behoben, `.safetensors`-Datei nach dem Speichern geprüft und bei veraltetem ComfyUI-Cache-Treffer nach dem Löschen per `overwrite`-Umschaltung automatisch neu geschrieben, neu erstellte RefPacks direkt im Dropdown ausgewählt sowie `POST /api/video/refpacks/delete` + `🗑️`-Lösch-Button mit app-eigenem `showConfirm()`-Modal ergänzt (inkl. Bereinigung aktiver Auswahlen und Katalog-Refresh).
  * **VideoMaker — Dynamische RefPack-Tag-Quick-Chips (`web/index.html`, `web/video_module.js`, `web/style.css`):** Klickbare, pro Rolle durchnummerierte RefPack-Tag-Chips (`<Character 1>`, `<Outfit 1>`, `<Style 1>` usw.) neben `@ref1 / <Picture 1>` in Quick Clip und Long Clip ergänzt — mit `insertRefPackTagAtCursor()` zum Einfügen direkt an der Cursor-Position samt passenden Leerzeichen.
  * **UI — Einheitliches Theme für Toasts, Modals & zentrierte RefPack-Meldungen (`web/style.css`, `web/video_module.js`):** `.toast-item` global freigegeben und `.toast-msg`/`.toast-item` auf den ruhigen `var(--panel)`-Kartenstil mit feinem `1px`-Theme-Rahmen umgestellt; `.toast-container.toast-center` + `group`-Ersetzung ergänzt (RefPack-Meldungen erscheinen mittig ohne Doppel-Stapel); sowie `.primary`-, `.secondary`- und `.danger`-Buttons und Karten in `.vm-modals-root` ans aktive Theme angepasst.

* **v4.44:**
  * **Fix — Image Edit: Qwen-Image 2.1 Presets beim Laden (`web/app.js`):** `syncVersionUI(true)` beim Start und beim Wiederherstellen aus der History aufgerufen, damit gespeicherte `2.1`- / `2.1-turbo`-Modelle sofort ihre passenden `Steps`-/ `CFG`-Defaults (`25 / 1.0` bzw. `8 / 1.0`) statt `CFG 4.0` erhalten (verhindert starke Überschärfung und Rauschen). Zudem wird `sc_ie_lora_mode` nur noch bei aktivem Dropdown (`!loraSel.disabled`) wiederhergestellt, damit 2.1-Presets nicht überschrieben werden.

* **v4.43:**
  * **VideoMaker — Vollständige OBVPM-Timeline-Integration (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `server.py`, `web/index.html`, `web/style.css`, `web/video_module.js`, `web/models_module.js`, `web/app.js`):** Verbleibende Änderungen aus dem `feature/obvpm-timeline`-Worktree integriert (alle `v4.36`–`v4.42`-Features bleiben erhalten): **Master-Audio (Lipsync)**-Player mit `Start (s)` und finalem Audio-Muxing, **Scene audio (Lipsync)**, **PDD Acc 8-Step**, **Szene-1-Bild in Extends wiederverwenden**, **Netto-Dauer (Auto-Overlap)**, **Last render**-Badge, 2-spaltiges responsives Szenenkarten-Grid mit **Render**-Checkbox pro Szene, verschiebbare linke Seitenleiste, eigene **Filmtitel (.mp4)**-Zeile, breiter **Render Full Storyboard**-Button, `544p`-Presets, **Video-Qualität (CRF)**-Slider sowie optionale **H3 Temporal De-Smear v2 (Motion Blur ↓)**-Option inkl. `comfyui-obvpm`, `Minimax-H3-Temporal-Latent-Upscaler` und `ComfyUI-MiniMax-H3-PDD-Acc` Node-Pack-Registrierung.

* **v4.42 (Zusammenfassung seit v4.37: v4.38 – v4.42):**
  * **VideoMaker — Storyboard: Zweisprachige Inline-Hilfe & einheitliche Info-Boxen (`web/index.html`, `web/video_module.js`, `web/style.css`, `web/music/style.css`):** Zweisprachige `?`-Hilfe-Buttons (DE/EN) in allen fünf Storyboard-Bereichen ergänzt und alle Hilfe-, Info-, Hinweis- und Tooltip-Boxen im gesamten Studio Cockpit und MusicMaker (Dark & Light Theme) optisch an Image Studio angeglichen.
  * **VideoMaker — Quick Clip & Long Clip: Dialog-Feld, Audio-Modi, Quick-Chips & Hilfe (`modules/video_maker.py`, `web/index.html`, `web/style.css`, `web/video_module.js`):** Long Clip und Quick Clip am Storyboard Director ausgerichtet (Token-Pills, Quick-Chips, `<d>[Sprache] ...</d>`-Dialogfeld, Audio-Modi `native`/`reference`/`auto`/`bgm`/`mute` mit sicherem `render_long_clip_ai()`-Pfad in Quick Clip, dynamische Hinweise, UI-State-Persistenz, zweisprachige `?`-Hilfe-Buttons sowie Fix der doppelten `helpLongFrames`-ID).
  * **VideoMaker — Optionaler OBVPM-Timeline-Modus & Modelle-Manager-Restart-Fix (`modules/video_comfy.py`, `modules/video_maker.py`, `modules/video_models.py`, `server.py`, `web/app.js`, `web/models_module.js`, `web/video_module.js`, `build_dist.bat`):** `feature/obvpm-timeline` gemerged (Latent-verketteter MiniMax-H3-Storyboard-Modus mit `.mctx`-Sidecars, Extend/Resume/Export, Overlap, optionalem 4-Step-Turbo-LoRA, Konflikt-Hinweisen und korrigierter Director-Node-Prüfung), Restart-Banner/abgeschlossene Download-Balken nach ComfyUI-Neustart bereinigt sowie automatische Smoke-/SHA-256-Updater-Tests und ZIP-`data\config.json`-Prüfung in `build_dist.bat` ergänzt.
  * **Image Studio & Image Edit — Durchgängiger Phasen-Fortschrittsbalken (`server.py`, `web/app.js`):** `_PhasedProgressTracker` nutzt ComfyUIs `executing`- und `progress`-WebSocket-Events für einen strikt monoton steigenden `15% → 95%`-Balken inkl. Phasen-Labels und auf `8% → 14%` gedeckelter Fallback-Schätzung vor dem ersten `progress`-Event.

* **v4.37:**
  * **Fix — Einrückung in `extra_model_paths.yaml` bei Plato's Keys erhalten (`server.py`):** `_parse_extra_model_paths_yaml_text()` erfasst nun die tatsächliche Einrückung (`key_indent`) und vollständige Mehrzeilen-Blöcke jeder Sektion; `_resolve_plato_target_dir(..., ensure_yaml=True)` fügt `clip_projections` / `plato_keys` mit genau dieser Einrückung statt hartkodierter 2 Leerzeichen ein (behebt ComfyUI-Start-`ParserError` bei 4-/5-Leerzeichen-Konfigurationen) und prüft das Ergebnis vor dem Speichern optional per `yaml.safe_load()`.

* **v4.36:**
  * **Fix — Nativer Ordner-Auswahldialog in DiscordGIF (`web/gif_module.js`, `modules/discord_gif.py`):** Beide DiscordGIF-Buttons (`#btnGifSelectFolder` im GIF-Tab und `#btnBrowseGifDir` in den Einstellungen) auf den gemeinsamen Endpunkt `GET /api/browse_folder` (inkl. `?initial=...`) umgestellt — identisch zu allen anderen Ordner-Einstellungen. Zudem nutzt `select_folder_dialog()` nun bevorzugt die nativen `pywebview`-/ `tkinter`-Dialoge statt des versteckten PowerShell-WinForms-Dialogs (`FolderBrowserDialog` nur noch als letzter Fallback mit Fehlerprotokollierung).

* **v4.35:**
  * **VideoMaker — Nativer Reference-to-Video (Ref2V)-Modus für Character Sheets (`modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`):** Neuen **Bildmodus**-Umschalter (**Start- / Endbild (I2V)** vs. **Charakter- / Motiv-Referenz (Ref2V)**) in Quick Clip, Long Clip sowie pro Szene im Director / Storyboard ergänzt. Ref2V übergibt Bilder unbeschnitten direkt an `MiniMaxH3ReferenceToVideo` (auch ohne Audio oder RefPacks) und setzt im Director `NGContextImage` / `shot_media` auf `usage="reference"` / `role="reference"`, sodass Character Sheets nicht mehr als erstes Einzelbild erscheinen. `image_mode` wird im UI-Status gespeichert (inkl. DE/EN-Texten, Hinweisen und Live-`<Picture 1>`/`<Picture 2>`-Badges).

* **v4.34:**
  * **Gallery — Persistente Filter- & Bereichseinstellungen (`web/gallery_module.js`):** Die Galerie-Einstellungen für **Format**, **Workflow-Filter**, **Sortierung**, **Notiz-Filter** sowie **Scope / Unterordner** werden nun in `localStorage` (`tAStudio.galleryFilters`) über Neustarts hinweg gespeichert (das Suchfeld bleibt beim Start leer), inklusive automatischem Fallback, falls ein gespeicherter Unterordner nicht mehr existiert.

* **v4.33:**
  * **Hotfix — In-App-Auto-Updater-Installations-Endpunkt (`modules/updater.py`):** Aufruf in `handle_post()` von `status_code=code` auf `status=code` für `handler.send_json()` korrigiert, wodurch **Install now** (`POST /api/update/install`) nicht mehr mit `500` abbricht.
  * **Hinweis für Nutzer von `v4.29` – `v4.32`:** Falls beim Klick auf **Install now** `Interner Serverfehler.` erscheint, bitte einmalig `tA-Studio-Cockpit_v4.33_win64.zip` (oder neuer) manuell von den [GitHub Releases](https://github.com/tmode-1960/TA-StudioCockpit/releases/latest) herunterladen und über den bestehenden Programmordner entpacken (der Ordner `data/` sowie alle Einstellungen bleiben erhalten). Versionen `<= v4.28` und `>= v4.33` sind nicht betroffen.

* **v4.32:**
  * **Hotfix — Galerie-Balken, Vorschau, Thumbnails & MusicMaker-UI (`server.py`, `web/music/app.js`, `modules/gallery_indexer.py`):** Fehlendes `import mimetypes` für `/output/` ergänzt, falsch platzierten `finally`-Block in `pollJob()` (`SyntaxError`) korrigiert und `get_or_create_thumbnail()` für Audio-Cover wiederhergestellt.

* **v4.31:**
  * **Sicherheits-, Stabilitäts-, Performance- & Modelle-Manager-Härtung (seit v4.26) (`server.py`, `modules/`, `web/`, `watch_build.py`):** Geglättete Download-Geschwindigkeitsanzeige per EMA & Resume-Baseline-Reset (`video_maker.py`); drei `NameError`-Abstürze behoben (`music_service._view()`, `gallery_indexer.get_clean_png_bytes()`, `server.py` `get_cloud_api_keys()`); `/api/models/download` per `_is_path_within()`, WSL-Startbefehle, `install_extension()`-Allowlist, GET-SSRF (`Origin`/`Sec-Fetch-Site` + `/api/gif/ai/status`) und XSS-Escaping (`escapeHtml()`) gehärtet; `--host 0.0.0.0`-LAN-Allowlist, Top-Level-`do_POST`-Fehlerfang, `watch_job()`-Fehlerstatus, 64-KB-Streaming für `/output/` & `/gifs/`, `gallery_indexer.py`-Throttle/`realpath`/`root="all"`-Limit, `_history_lock`, `JOBS`-Bereinigung, Poll-/Subprozess-Timeouts, `wsl_vocal_align.py`-Temp-Cleanup, Header-basierte Gemini-Auth, verpflichtende SHA-256-Update-Prüfung, rekursives `os.walk` in `watch_build.py` sowie Frontend-Guards (`res.ok`, `localStorage`, URL-Schema, `CSS.escape()`, Null-Guards, Polling-Reentrancy) ergänzt.

* **v4.26:**
  * **Modelle-Manager — VideoMaker- & Plato's-Key-Text-Encoder-Downloads behoben (`modules/video_maker.py`, `web/models_module.js`):** `/api/video/models/download` unterstützt nun neben `model_name` und `tier` auch `models`-Listen (inkl. kumulierter Speicherplatzprüfung); das Fortschritts-Polling in `startVmDl()` liest jetzt `is_downloading`, `progress_pct` und `speed_mbps` statt `active`/`percent`, und der „Fehlende laden“-Button nutzt `total_download_size_gb`.

* **v4.25:**
  * **Style Mixer — Kompaktes Eingabefeld & größerer Dropdown-Pfeil (`web/style.css`):** `.style-mixer-weight-wrap input.style-mixer-weight-input` gezielt gegen die globalen `input[type="text"]`-Größen- und Padding-Regeln abgegrenzt (`width: 32px`, `font-size: 12px`), `.style-mixer-weight-toggle`, `.style-mixer-weight-option` und `.style-mixer-chip-remove` von der globalen Atelier-Button-Umrandung ausgenommen sowie den Dropdown-Pfeil vergrößert (`20×20px`, `font-size: 15px`).

* **v4.24:**
  * **Style Mixer — Frei editierbare Gewichtung & erweiterter Bereich (`web/style_library.js`, `web/style.css`, `modules/style_library.py`):** Das feste `0.4×–1.4×`-Gewichtungs-`<select>` durch eine frei editierbare Combobox (`0.1–2.0`, `.`-/`,-`Dezimalunterstützung, `↑`/`↓`-Schritte) samt Preset-Menü (`0.2×` bis `2×`) ersetzt sowie das Backend-Clamping und die Formatierung in `_combine_styles_deterministic()` und `mix_styles()` auf `0.1–2.0` mit 2-Nachkommastellen-Genauigkeit erweitert.

* **v4.23:**
  * **MusicMaker — Erweiterbares Genre-Multi-Select & Key-Dropdown (`web/music/app.js`, `web/music/style.css`):** Das Freitextfeld `Genre` im Song Brief durch ein Checkbox-Multi-Select-Dropdown mit 25 gängigen Genres und Inline-Eingabe für eigene, per `localStorage` gespeicherte Genres ersetzt; `Key` als Single-Select-Dropdown mit `auto` sowie allen 12 Dur- und 12 Moll-Tonarten umgesetzt.

* **v4.22:**
  * **MusicMaker — Plenio-2.5.1-Integration (`workflows/music_maker/YuE2-Cover.json`, `modules/music_maker/music_service.py`, `web/music/`):** `PlenioTranscribeLyrics` in `YuE2-Cover.json` auf Plenio 2.5.1s **Cohere Transcribe 2** umgestellt (mit automatischem Fallback auf `Qwen3-ASR 1.7B` für ältere Plenio-Versionen); `creativity` (0–200) im Standalone-**ACE Flash**-Modus über die Sampling-Kurven `ace_plan`, `ace_score` und `ace_take` angebunden; dynamisches `#plenioVersionBadge` ergänzt, das die von ComfyUI gemeldete `plenio_version` live anzeigt.

* **v4.21:**
  * **MusicMaker — AI-Cover-Tab, Inline-Hilfeboxen, Unterordner & Song-Brief-UX (`web/music/`, `modules/music_maker/music_service.py`):** AI Cover vom kleinen Modal-Fenster in einen eigenen `#tab-cover`-Haupttab mit **📋 Aus Song Brief übernehmen** und automatischem `[Verse]`-Tag-Fallback verschoben; schwebende `.tip-icon`-Hover-Tooltips durch anklickbare Inline-`.inline-help-box`-Panels ersetzt; `#btnCopyBrief` sowie Rechtsklick-Kopieren/Einfügen in allen Textfeldern ergänzt; laufendes History-Audio beim Tab-Wechsel erhalten; `song_subfolders` standardmäßig aktiviert und beim Löschen aus der History den gesamten Song-Unterordner per `shutil.rmtree()` entfernt.

* **v4.20:**
  * **ComfyUI-Verbindungsstatus — Falschen Offline-Status verhindern (`server.py`, `web/app.js`):** `handle_status()` prüft bei Timeouts von `/system_stats` (z. B. während aufwendiger Sampling-Schritte oder beim Abbruch/Cleanup von Image Edit) nun zuerst per TCP-Connect, ob der ComfyUI-Port noch erreichbar ist, und liefert `"online": true, "busy": true`; `checkComfyStatus()` behält im `busy`-Zustand den grünen Status sowie GPU-/Versions-Badges bei.

* **v4.19:**
  * **MusicMaker — Plenio-2.5-Integration (`workflows/music_maker/YuE2-Song.json`, `modules/music_maker/music_service.py`, `web/music/`):** `YuE2-Song.json` auf Plenio 2.5.0 aktualisiert, den Hybrid-Modus **YuE2 + ACE Score** (`yue2_ace`) ergänzt (ACE Music v1 Flash schreibt den ABC-Score, YuE2 singt/rendert ihn – reine ACE-Flash-, YuE2- und MiniMax-Music-3-Modi bleiben erhalten) sowie **Qualitäts-Presets** (`Entwurf`, `Standard`, `Hohe Qualität`, `Ultra`) für `abc_loop`, `yue2_steps`, `lyrics_fidelity` und `hq_mastering` hinzugefügt.

* **v4.18:**
  * **Modelle- & Nodes-Übersicht — `ComfyUI-MiniMaxH3-Director` ergänzt (`server.py`, `web/models_module.js`):** `ComfyUI-MiniMaxH3-Director` zu `OPTIONAL_NODE_PACKS` hinzugefügt, `h3_director_installed`-Prüfung über `MiniMaxH3ChunkFeedForward` ergänzt und den Node im Bereich **Plato's Keys & Custom Nodes (MiniMax H3)** der VideoMaker-Modelle-Übersicht mit Ein-Klick-Installation gelistet.

* **v4.17:**
  * **Image Studio — „Parameter laden“ bei verdrahteten ComfyUI-Bildern behoben (`server.py`):** `_scalar_int()` / `_scalar_float()` sowie ein Fallback auf Node `2120` (`ResolutionState`) in `handle_extract_image_params()` ergänzt, damit verdrahtete `[node_id, slot]`-Eingänge (z. B. `width`/`height`/`batch_size` an Node `2121` bei direkt in ComfyUI erzeugten PNGs) keinen `TypeError` und keine falsche „Netzwerkfehler“-Meldung mehr auslösen.

* **v4.16:**
  * **Image Studio — Überlappung bei „Parameter laden“ behoben (`web/app.js`):** Klick-Feedback von `#btnApplyAllParams` aktualisiert nun gezielt `.btn-label` statt `btnApplyAllParams.textContent` zu überschreiben, sodass das SVG-Icon erhalten bleibt und der Text `„⚡ Load Parameters“` nicht mehr über benachbarte Toolbar-Icons hinausragt.

* **v4.14:**
  * **Slideshow — Stopp-Icon & direkte Dauer-Steuerung (`web/index.html`, `web/style.css`, `web/app.js`, `web/gallery_module.js`):** `#btnViewerFsSlideshow` und `#btnGalLbSlideshow` wechseln während einer laufenden Slideshow auf **⏹ Stopp** / **⏹ Stop**; die Anzeigedauer (`#inpViewerSlideshowSec` / `#inpGalSlideshowSec`, `1–60s`) wurde aus den Settings entfernt und direkt neben den Slideshow-Buttons in Image-Studio-Vollbild und Galerie-Lightbox platziert.

* **v4.13:**
  * **Image Studio Vollbild — Galerie-HUD, Slideshow & Anzeigedauer-Einstellung (`server.py`, `web/index.html`, `web/style.css`, `web/app.js`, `web/gallery_module.js`):** `#viewerFullscreenHud` im Stil der Galerie-Pure-View-Leiste oben rechts umgesetzt (**▶ Slideshow** + **✕ Vollbild beenden**), eine einstellbare **Slideshow-Anzeigedauer (Sekunden)** (`#inpSlideshowInterval` / `slideshow_interval_sec`, Standard `3.5s`) in den Einstellungen ergänzt und sowohl für Image Studio als auch für die Galerie-Slideshow angebunden.

* **v4.12:**
  * **Image Studio — Vollbild-Beenden-Button (`web/index.html`, `web/style.css`, `web/app.js`):** `#btnExitFullscreen` (`.viewer-exit-fullscreen`) oben rechts in `#viewerCanvas` ergänzt; wird automatisch im Zustand `.viewer-canvas:fullscreen` mit Verkleinern-SVG-Icon und DE/EN-Tooltip (`btn_exit_fullscreen_title`) eingeblendet.

* **v4.11:**
  * **Image Edit — Parameter-Speicherung & „Parameter laden“ (`server.py`, `web/index.html`, `web/app.js`):** `studio_image_edit`-Metadaten und ComfyUI-`prompt`-Chunks werden jetzt in gespeicherten Image-Edit-PNGs eingebettet (inkl. ComfyUI-`prompt`-Fallback in `_extract_ie_params()`). Über den neuen Button `#ieBtnApplyAllParams` (**Parameter laden**) lassen sich Prompt, Negativ-Prompt, Modellversion, Sampling-Werte und Input-Bilder 1–4 wiederherstellen.

* **v4.10:**
  * **Image Edit — Untere Galerieleiste (`server.py`, `web/index.html`, `web/app.js`):** `#ieFilmstripGallery` sowie die passende `.viewer-actions-row` (*Galerie leeren*, *Neu laden*, *Galerie einklappen*, *Im Ordner zeigen*) unterhalb von `#ieResultStage` ergänzt, angebunden an `/api/image-edit/history`, `/image-edit-output/`, `/api/image-edit/delete_image` und `/api/image-edit/open_folder` (nur Image-Edit-Ergebnisse) mit identischem Verhalten wie im Image-Modul.

* **v4.09:**
  * **Galerie Full Screen View — Verkleinern-Icon (`web/gallery_module.js`):** `updateLbPureButton()` zeigt im aktiven Full-Screen-/Pure-View-Modus nun ein klares Verkleinern-SVG-Icon oben rechts auf `#btnGalLbPure` an.

* **v4.08:**
  * **Image2Prompt — Hinweis für inaktiven Style-Prompt (`web/index.html`, `web/app.js`):** `#additionalPromptGroup` wird im `Image2Prompt (I2I)`-Modus abgeblendet, `#txtAdditionalPrompt` deaktiviert und `#badgeAdditionalPrompt` auf `Bei Image2Prompt inaktiv` gesetzt, damit sofort erkennbar ist, dass der Style-Prompt in diesem Modus nicht angewendet wird.

* **v4.07:**
  * **Modelle-Tab & Plato's Key i18n (`web/index.html`, `web/app.js`):** Vollständige DE/EN-Übersetzungsanbindung für `#mmBtnRefresh` (`🔄 Status prüfen` / `🔄 Check Status`), `#mmRestartText`, `#mmBtnRestartComfy`, `#mmDownloadStatusText`, `#mmBtnCancelDownload`, `#platoKeyBadge` und die Standardoption von `#selPlatoKey` ergänzt.
  * **Flache Theme-getönte Kartenflächen (`web/style.css`, `web/music/style.css`):** `linear-gradient(...)`-Hintergründe bei allen Modulkarten (`.card`, `.studio-layout-video .card`, `.mm-card` sowie MusicMaker `.card`) durch eine dezente, einheitliche `color-mix(in srgb, var(--accent) 6%, ...)`-Theme-Farbe ersetzt.

* **v4.06 (v3.96 – v4.06):**
  * **MusicMaker — ACE-Flash-Engine & FLAC/MP3/WAV-Export (`modules/music_maker/music_service.py`, `workflows/music_maker/ace_flash_api.json`, `web/music/index.html`, `web/music/app.js`, `StudioCockpit.spec`):** Neue **ACE Flash**-Engine (`ace_music_v1_flash_bf16.safetensors`) mit `ace_ready`-/`ace_missing`-Prüfung, wählbarem **FLAC**-, **MP3**- (`SaveAudioAdvanced` `V0`) und **WAV**-Export (FFmpeg `pcm_s16le`, standardmäßig FLAC falls kein Format gewählt ist und ohne Zwischen-`.flac` bei reinem WAV-Export) sowie Bündelung aller `workflows/music_maker/*.json`-Workflows.
  * **Modelle-Tab — MusicMaker, Nodes & deutsche Synchronisation (`web/models_module.js`, `web/index.html`, `web/style.css`, `web/app.js`, `server.py`):** Untertabs **🎵 MusicMaker** (`ace_music_flash` in `MODEL_DOWNLOAD_CATALOG`) und **🧩 Nodes** (`all_packs` in `/api/check_nodes`) in **📦 Modelle** ergänzt, redundante `Models`-Tabs in VideoMaker, MusicMaker und Image Edit entfernt, deutsche Sprachsynchronisation (`studio-language-changed`) korrigiert und `.mm-card` mit `--glass-bg`-Glassmorphismus versehen.
  * **VideoMaker & Theme-Anpassung (`web/video_module.js`, `web/style.css`, `web/style_library.js`, `web/prompt_library.js`, `web/index.html`):** **➕ Zum Storyboard hinzufügen** in **Quick Clip** und **Long Clip** über `addClipToStoryboard()` ergänzt, automatische `Scene <N>`-Neunummerierung beim Löschen/Rendern (`renumberScenes()`) hinzugefügt und Style Library, Prompt-Datenbank sowie Prompt Builder auf dynamische `--accent`-/`--accent-rgb`-Theme-Variablen umgestellt.

* **v3.95 (v3.93 – v3.95):**
  * **Zentraler `📦 Modelle`-Tab, Modellerkennung & thematisiertes Header-Dropdown (`web/models_module.js`, `web/index.html`, `web/style.css`, `web/gif_module.js`, `web/app.js`, `web/video_module.js`, `server.py`, `StudioCockpit.spec`):** Alle Modell-Downloads, Status-Prüfungen, Plato's Keys und optionalen Custom-Node-Installer in einem eigenen Haupt-Tab (`#moduleModelsView`) nach Modulen (**Image Studio**, **Image Edit**, **VideoMaker**) gebündelt — inkl. direkter VideoMaker-Paketkarten, `Pflicht`-/Variante-Badges mit automatischer Abhängigkeits-Auswahl, **Ideogram 4.6 dev** + quantisierten/FP8-Aliasen (FLUX, MOSS, Qwen 2.1, Krea 2), Anzeige gefundener Dateinamen & lokaler Finetunes, eigenem Theme-Dropdown (`#studioNavDropdownMenu`) bei Überlauf sowie WSL-/`extra_model_paths.yaml`-Zielordnererkennung im VideoMaker.

* **v3.92 (v3.88 – v3.92):**
  * **Gallery-UI, universeller DWM-Titelleisten-Sync & ComfyUI-Statusfarben (`web/style.css`, `web/index.html`, `web/app.js`, `web/gallery_module.js`, `web/gif_module.js`, `server.py`):** Obsidian-Standardtheme aktiviert, einheitliche akzentgetönte `.card`-Oberflächen in Image Studio & VideoMaker, universelle Windows-DWM-Titelleiste passend zu `--panel2` + Akzent in allen Themes, verschiebbare Gallery-Preview-Leiste und grüne/rote ComfyUI-Statusfarben im Header wiederhergestellt.
  * **HuggingFace-Modell-Downloader (`server.py`, `web/index.html`, `web/app.js`):** DE/EN HuggingFace-Modell-, Text-Encoder- & VAE-Downloader mit `extra_model_paths.yaml`-/WSL-UNC-Pfaderkennung sowie MOSS-Image-, Krea-2-, Qwen-Image-2.1- und Z-Image-Aliasen ergänzt.
  * **VideoMaker — Plato's Keys (inkl. Vision), `LoraLoader`-Fix & Button-Fortschritt (`modules/video_comfy.py`, `modules/video_maker.py`, `server.py`, `web/index.html`, `web/video_module.js`):** Opt-In-Support für `PlatosKeyPatchCLIP` (inkl. `pk_lora_vision`-Keys für Multi-Ref/RefPacks) ergänzt, `PlatosKeyPatchCLIP` hinter `LoraLoader` verschoben (damit `clip.clone()` die Projektions-Hooks nicht verwirft) und alle 5 VideoMaker-Render-Buttons auf den Inline-Fortschritt im `.btn-generate`-Button mit rotem `.btn-cancel-gen`-Button darunter umgestellt.

* **v3.87:**
  * **VideoMaker — `SpokenLine`-`schema_version`-Fehler behoben (`modules/video_comfy.py`):** `"schema_version": 1` in `spoken_entries` innerhalb von `build_director_storyboard_workflow()` ergänzt, um `SchemaError: shots.shots[0].spoken[0].schema_version: expected 1, got None` in `ComfyUI-MiniMaxH3-Director` bei Szenen mit gesprochenem Dialog zu beheben.

* **v3.85:**
  * **Header — Responsiver Überlaufschutz (`web/style.css`, `web/index.html`):** Responsive Header-Regeln (`<= 1760px` / `<= 1520px`) und `flex-shrink: 0`-Schutz ergänzt, sodass `#btnSettings` (`⚙️`) und `#btnThemePicker` (`🎨`) auf `1680×1050`-Monitoren oder bei aktiver Skalierung nicht mehr aus dem sichtbaren Bereich rutschen (kompakter Icon-Modus für `#btnRestartComfy` / `#btnReloadApp` und horizontales Scrollen für `.studio-nav` bei schmaleren Fenstern).

* **v3.84:**
  * **Image Edit — Modell-Downloader vor benutzerdefinierten LoRA-Ordnern schützen (`server.py`):** `_candidate_model_base_dirs()` und `_ie_check_models()` so angepasst, dass eigene `loras:`-Ordner (z. B. `LORA`) aus `extra_model_paths.yaml` oder `extra_models_dir` beim Image-Edit-Download (`diffusion_models`, `text_encoders`, `vae`, `loras`) nicht mehr als `models_root` gewählt werden.

* **v3.82:**
  * **Nativer Datei-Dialog — Zweites Fenster beim Abbrechen behoben (`server.py`):** `_pick_native_path()` prüft nun, ob `pywebview.windows[0].create_file_dialog()` ausgeführt wurde, sodass beim Klick auf **Abbrechen** kein zweiter `tkinter`-Fallback-Dialog mehr geöffnet wird.

* **v3.81:**
  * **Image Studio — Modul-Unterordner ausblenden & Lösch-Fix bei auto-erkanntem Ausgabeordner (`server.py`):** `scan_output_images()` überspringt nun konfigurierte `image_edit_output_dir`-, `video_output_dir`- und `music_output_dir`-Unterordner innerhalb von `output_dir`, sodass Image-Edit-Bilder nicht mehr im Image-Studio-Filmstreifen erscheinen; zudem verwendet `handle_delete_image()` jetzt `get_output_dir()` (inkl. ComfyUI-Auto-Erkennung).

* **v3.80:**
  * **Image Studio — Fix für das Löschen von Bildern in Unterordnern (`server.py`):** `handle_delete_image()` (`POST /api/delete_image`) so angepasst, dass relative Unterordner-Pfade innerhalb von `output_dir` aufgelöst werden statt Verzeichnisnamen per `os.path.basename()` abzuschneiden – dadurch lassen sich Bilder aus Unterordnern (z. B. `image-edit/`), die im Filmstreifen angezeigt werden, direkt löschen statt `404 Datei nicht gefunden` zu melden.

* **v3.78:**
  * **Neues Modul — Image Edit (`web/index.html`, `web/app.js`, `server.py`, `workflows/image_qwen_image_edit_*.json`):** Neues **✏️ Image Edit**-Modul für `Qwen-Image-Edit-2509`, `Qwen-Image-Edit-2511`, `Qwen-Image-2.1` und `Qwen-Image-2.1 Turbo` mit 4 Bild-Slots, Lightning-LoRA-Presets (4/8 Steps), optionalem Signatur-Overlay, Zoom-/Pan-Viewer mit `🔍 XXX% ✕`-Reset-Badge, `localStorage`-Speicherung für Bilder & Prompts sowie **Models & Status**-Tab mit Hugging-Face-Modell-Downloads.

* **v3.77:**
  * **VideoMaker — `ComfyUI_Eclipse`-Fork-Migration (`modules/video_comfy.py`):** Die `ComfyUI_Eclipse`-Abhängigkeits-URL vom veralteten Repository `r-vage/ComfyUI_Eclipse` auf den Fork `tmode-1960/ComfyUI_Eclipse` umgestellt, um eine zuverlässige H3-Lipsync-Installation sicherzustellen.

* **v3.75:**
  * **UI-Feinschliff — `↺ Default`-Button für `Ideogram 4 Scheduler` (`web/index.html`):** Das `Reset`-Badge im **Ideogram 4 Scheduler** durch einen `.btn-action`-Button `↺ Default` im Stil von `Additional Prompt / Style Booster` ersetzt, um `1.25 / 2.25 / 0.25` wiederherzustellen.
  * **VideoMaker Modell-Download-URLs (`modules/video_models.py`):** 4 defekte Hugging-Face-Download-URLs (`HTTP 404`) für `wan2.1_t2v_1.3b_bf16.safetensors`, `wan2.1_t2v_14B_bf16.safetensors`, `wan2.1_i2v_480p_14B_bf16.safetensors` und `wan2.1_infiniteTalk_single_fp16.safetensors` auf die aktiven `Comfy-Org`-Repositories umgestellt.

* **v3.74:**
  * **Image Studio — `Ideogram 4.6 Dev (BF16)`-Preset-Vorlage (`server.py`, `web/app.js`):** `"Ideogram 4.6 Dev (BF16)"` (`ideogram/ideogram_4.6_bf16.safetensors`, `ideogram/qwen3vl_8b_bf16.safetensors`, `clip_type="ideogram4"`, `ideogram/flux2-vae.safetensors`) als BF16-Vorlage neben dem bestehenden INT8-Preset `"Ideogram 4.6 Dev"` ergänzt.

* **v3.73:**
  * **UI-Fix — Dark-Theme-Styling für Zahlenfelder & `Ideogram 4 Scheduler` (`web/style.css`, `web/index.html`):** `input[type="number"]` in die globalen Dark-Theme-Eingaberegeln (`--panel-alt`, `--line`, `--accent`-Fokus) aufgenommen und die **Ideogram 4 Scheduler**-Felder (`mu`, `std`, `alpha`) auf `.overlay-mini-field` umgestellt.

* **v3.72:**
  * **Image Studio — `Ideogram 4.6 Dev (20 Steps)`-Preset & Scheduler-Steuerung (`server.py`, `comfy_client.py`, `web/index.html`, `web/app.js`):** Zusätzliches Sampler-Preset `"Ideogram 4.6 Dev (20 Steps)"` (`20` Steps, `euler`/`simple`, `CFG 1.0`) neben dem bestehenden 12-Step-Preset ergänzt sowie einen nur bei Ideogram-Modellen sichtbaren **Ideogram 4 Scheduler**-Bereich (`mu`, `std`, `alpha` mit Defaults `1.25 / 2.25 / 0.25` und Reset) für `Ideogram4Scheduler` (`2146`) eingebaut.

* **v3.71:**
  * **Workflow-Layout-Bereinigung & neuer Standard (`workflows/TA-FLEXMOD-LLM_v2.96.json`, `server.py`, `StudioCockpit.spec`):** `TA-FLEXMOD-LLM_v2.96.json` erstellt – alle Node- und Titelleisten-Überlappungen in **Model Loader / Attention / LORA Manager**, **Prompting**, **SVE & KSampler & VAE Decode** sowie **SeedVR2 Upscaler** behoben (bei unveränderten Überschriften, Verbindungen, Werten und versteckten `SetNode`/`GetNode`-Positionen), die Copyright-Logo-Overlay-Nodes (`2131`–`2138`) bündig ausgerichtet und farblich an `CR Overlay Text` angeglichen, `v2.96` als neuen Standard-Workflow (`WORKFLOW_VERSION = "v2.96"`) aktiviert und die veralteten Workflow-Dateien `v2.93`–`v2.95` entfernt.

* **v3.69:**
  * **ComfyUI-Neustart-Erkennung & längeres Timeout (`modules/video_comfy.py`, `server.py`):** `VideoComfyClient.restart_comfyui()` und `POST /api/comfy/restart` prüfen nun `/api/manager/reboot`, `/manager/reboot` und `/manager/restart`, erkennen `RemoteDisconnected` / `ConnectionResetError` / `ConnectionAbortedError` (auch verpackt in `URLError`) zuverlässig als ausgelösten Neustart und warten bis zu **120 Sekunden** auf die Rückmeldung von ComfyUI, damit langsamere Neustarts mit vielen Custom Nodes nicht mehr vorzeitig als Fehler gemeldet werden.

* **v3.68:**
  * **Single-Instance-Prüfung (`server.py`):** `_acquire_single_instance_lock()` mit einem Windows Named Mutex (`Local\tA-Studio-Cockpit-SingleInstance`, sowie `fcntl.flock`-Fallback auf Nicht-Windows-Systemen) direkt am Anfang von `main()` ergänzt, sodass nur noch eine StudioCockpit-Instanz gleichzeitig laufen kann; ein zweiter Start beendet sich sofort mit einer klaren Hinweismeldung.

* **v3.67:**
  * **Schneller Start, ComfyUI-Status & stabile `Image2Prompt`-Uploads (`server.py`, `web/app.js`):** `_collect_installed_comfy_models()` sowie die VAE-Prüfung in `handle_generate()` fragen nun zuerst die schnellen `/object_info/{loader_node}`-Endpunkte ab (und nutzen `/models/*` nur noch als Fallback); `handle_check_nodes()` verwendet wieder begrenzte Einzelabfragen `/object_info/{node}` mit Retry/Indeterminate-Tracking statt des langsamen Gesamt-`/object_info`-Dumps (verhindert >10s-Blockaden des ComfyUI-Event-Loops unter ComfyUI v0.19+, die `/upload/image` für `Image2Prompt` abbrechen ließen), und `initApp()` führt `checkComfyStatus()`, `checkLLMStatus()`, `refreshPresetsFromComfy()`, `loadLLMModelsFromComfy()` sowie `syncWorkflowLoras()` nun parallel aus.

* **v3.65:**
  * **ComfyUI Custom-Node-Check — Fehlalarm „Missing ComfyUI Custom Nodes“ behoben (`server.py`):** `handle_check_nodes()` fragt nun zuerst `GET /object_info` als einzelne Anfrage (`timeout=8.0`) statt über 30 paralleler `/object_info/{node}`-Requests mit 3s-Timeout ab; zudem unterscheidet der Fallback (mit Retry) nun echte fehlende Nodes von kurzzeitigen Timeouts, sodass bereits installierte Nodes (z. B. `TAFastLaplacianSharpen`, `PixaromaResolution`) nicht mehr fälschlich als fehlend gemeldet werden.

* **v3.63:**
  * **MusicMaker — `MelBandRoFormer`-Download & Export-Format-Fix (`modules/music_maker/music_service.py`, `web/music/app.js`, `web/music/i18n.js`):** `MelBandRoformer_fp16.safetensors` (`melband-roformer-vocals`) unter **Models & Status** zum Download ergänzt und bei Vorhandensein automatisch für sauberere `(vocals).flac`-Stems in `Enhance & Master` genutzt; zudem wird `release` (`flac`, `mp3`, `wav`) in `runPlenioV2Enhance()` / `runPlenioV2Cover()` und `start_plenio_v2_job()` übergeben, sodass keine `.mp3` mehr erzeugt wird, wenn nur **FLAC** angehakt ist.

* **v3.62:**
  * **MusicMaker — Gemasterte 48-kHz-FLAC als Quelle für `Enhance & Master`-Stems (`modules/music_maker/music_service.py`):** `start_plenio_v2_job()` so angepasst, dass `_run_plenio_comfy_stems_fallback()` die gemasterte 48-kHz-`.flac` statt der ursprünglichen `.mp3`-Quelldatei trennt – das reduziert Kompressionsartefakte in den erzeugten Stems (insbesondere bei `(vocals)`).

* **v3.61:**
  * **MusicMaker — BS-RoFormer-Stem-Fallback für `Enhance & Master` (`modules/music_maker/music_service.py`):** `_run_plenio_comfy_stems_fallback()` in `start_plenio_v2_job()` ergänzt, sodass bei gesetztem **Stems exportieren**-Haken unter **Enhance & Master (Plenio 2.0)** automatisch Plenios eigene Nodes `PlenioSeparateStems` + `PlenioStemMixer` (BS-RoFormer) über ComfyUI `/prompt` ausgeführt werden, solange Plenio v2 keine Stems liefert; speichert `vocals`, `drums`, `bass`, `other` und `rest` als `.flac` direkt im Ausgabe- bzw. Song-Unterordner.

* **v3.60:**
  * **MusicMaker — Optionales Unterverzeichnis pro Song (`modules/music_maker/music_service.py`, `web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`):** Neue Einstellung `song_subfolders` (**Unterverzeichnis pro Song erstellen**), mit der generierte Songs (Audio, Stems, Cover, Untertitel, Voice Swap und Plenio-2.0-Ausgaben) optional in einem eigenen `<Songname>/`-Unterordner abgelegt werden – inkl. Unterstützung in `/api/music/view`, History-Scan und Löschung.

* **v3.58:**
  * **Header — Live-Anzeige der ComfyUI-Version (`server.py`, `web/index.html`, `web/style.css`, `web/app.js`):** `GET /api/status` (`handle_status()`) um `comfyui_version` aus ComfyUI `/system_stats` erweitert und das Badge `#brandComfy` (`.brand-badge-comfy`) direkt hinter der Workflow-Version (`WF vX.XX`) im Header ergänzt; zeigt bei verbundenem ComfyUI `ComfyUI vX.Y.Z` an und blendet sich im Offline-Zustand automatisch aus.

* **v3.57:**
  * **Image Studio — Multi-Prompt-Buttons rechtsbündig in einer Zeile (`web/index.html`, `web/style.css`):** Trennmodus-Auswahl, **`Multi · N`**-Schalter und **`✕ Clear`**-Button im **Prompt-Hub** kompakt rechtsbündig in einer Zeile angeordnet, mit **`✕ Clear`** direkt hinter **`Multi`**.

* **v3.56:**
  * **Image Studio — Multi-Prompt-Modus (`Multi · N`), Trennmodi & Clear-Button (`web/index.html`, `web/style.css`, `web/app.js`):** Neuer **Multi**-Schalter (`#btnMultiPromptToggle` mit Live-Zähler `✓ Multi · N`), Trennmodus-Auswahl (**Zeile** oder **`---` / Block**) und **✕ Clear**-Button direkt im **Prompt-Hub** (`TAPromptHub`); beim Generieren werden alle erkannten Prompts automatisch nacheinander mit `[i/N]`-Fortschritt und Abbruch-Unterstützung abgearbeitet – inklusive Zusatz-/Negativ-Prompt, Batch und LLM `Text2Prompt` / `Image2Prompt`-Workflows.

* **v3.55 (umfasst v3.52 – v3.55):**
  * **Image Studio — Ideogram 4.6 Dev Unterstützung & `TA-FLEXMOD-LLM v2.95` (`workflows/TA-FLEXMOD-LLM_v2.95.json`, `comfy_client.py`, `server.py`, `StudioCockpit.spec`):** `TA-FLEXMOD-LLM_v2.95.json` neu angelegt (`v2.94` bleibt erhalten) mit parallelem `LazySwitchKJ`-Zweig (`2149`) für `Ideogram4Scheduler` (`mu=1.25`, `std=2.25`, `alpha=0.25`, `width`/`height` aus `PixaromaResolution`), `BasicGuider` und `SamplerCustomAdvanced`; `build_flexmod_api_prompt()` aktiviert diesen Zweig automatisch bei Ideogram-Presets (`clip_type == "ideogram4"` oder `"ideogram"` im Namen), übernimmt Live-Keys aus `/ta_sampler_presets/list` per `valid_sampler_presets` (vermeidet `Value not in list`-Fehler bei individueller Groß-/Kleinschreibung) und ergänzt passende `Ideogram 4.6 Dev` Default-Presets (`12` Steps, `euler`, `CFG 1.0`).
  * **Image Studio — `ideogram`-LoRA-Kategorie & `Match Model`-Filter (`server.py`, `web/app.js`, `web/index.html`):** `ideogram`-Erkennung in `detect_lora_category()` und `getModelCategoryMatch()` sowie Option `Ideogram` in `#loraCategorySelect` ergänzt, damit bei aktivem Ideogram-Preset unter **Passend zum Modell** keine fremden LoRAs (z. B. Z-Image) mehr angezeigt werden.
  * **Image Studio — Optionales Feld `Unconditional Model` im Model-Preset-Editor (`web/app.js`):** Optionales Auswahlfeld **Unconditional Model (optional)** (`unconditional_model`) im Model-Preset-Editor (`renderNativeModelPresets()` und `btnAddModelPreset`) passend zu `TA-ComfyUI-Nodes-Pack` v2.2.8 (`TAModelPreset`) ergänzt.

* **v3.50:**
  * **VideoMaker — Fix für `custom_nodes`-Pfaderkennung & `comfy_dir`-Überschattung (`modules/video_maker.py`, `modules/video_comfy.py`, `server.py`):** Behoben, dass ein veralteter `comfy_dir`-Eintrag in `data/video_maker/config.json` den globalen Pfad aus **Einstellungen & Verbindungen** (`data/config.json`) in `video_maker.load_config()` überschattet hat; `POST /api/video/config` friert `comfy_dir` nicht mehr ungewollt in der Modul-Config ein, `POST /api/config` synchronisiert `comfy_dir`-Änderungen, und `ComfyClient.get_custom_nodes_path()` nutzt nun auch `comfy_launch_cmd` sowie `output_dir` als Fallback für individuelle Installationspfade.

* **v3.49 (umfasst v3.42 – v3.49):**
  * **Image Studio — MOSS / KROMOSS Unterstützung & `TA-FLEXMOD-LLM v2.94` (`workflows/TA-FLEXMOD-LLM_v2.94.json`, `comfy_client.py`, `server.py`, `web/app.js`, `StudioCockpit.spec`):** `TA-FLEXMOD-LLM_v2.94.json` neu angelegt (`v2.93` bleibt erhalten) mit `SkipLayerGuidanceDiTSimple` (`single_layers="22"`, `0.0–0.5`) hinter `LazySwitchKJ` (`2143`), automatisch aktiviert für MOSS- / KROMOSS-Modelle bei `CFG > 1.0`; `KROMOSS`-Defaults auf `MOSS-Image SFT` und `shift: 5` aktualisiert sowie veraltete `v2.90`–`v2.92`-Workflows entfernt.
  * **Image Studio — Pixaroma Resolution `Normal | Big`-Schalter (`web/index.html`, `web/style.css`, `web/app.js`):** Umschalter `Normal | Big` (`#pixScaleSwitch`) sowie `PIXAROMA_BIG_SIZES` / `PIXAROMA_BIG_DEFAULTS` (4–17-MP-Presets für alle 9 Seitenverhältnisse, z. B. `2560 × 1440` bis `5472 × 3072` bei `16:9`) in der **Resolution Pixaroma**-Karte inkl. `pix_scale`-Persistenz ergänzt.
  * **Image Studio — Live-Anzeige für `Model Shift (AuraFlow)` (`web/index.html`, `web/app.js`):** Live-Indikator **Model Shift (AuraFlow)** (`#modelShiftGroup`) direkt unter **Flux-Guidance Gate** ergänzt, der den aktiven `shift`-Wert aus `TAModelPreset` für das gewählte Modell anzeigt (inkl. Klick-Verknüpfung zum Model Preset Editor).

* **v3.40:**
  * **Auto-Updater — Periodische Hintergrundprüfung & blinkendes Versions-Badge (`web/app.js`, `web/style.css`):** 30-Minuten-Hintergrund-Polling (`checkUpdates(false, true)`) in `initUpdateChecker()` ergänzt, damit laufende Instanzen neue GitHub-Releases erkennen, ohne die Arbeit durch ein Popup zu unterbrechen; zudem blinkt `#brandVersion` per `.brand-badge.is-update-blink` gelb inkl. Update-Tooltip, sobald ein Update verfügbar ist.

* **v3.39:**
  * **VideoMaker — Feedback & Cache-Busting beim Extension-Status-Check (`web/index.html`, `web/video_module.js`):** Ladezustand (`Prüfe...` / `Checking...`), Toast-Bestätigung, `no-store` Cache-Busting und automatisches `refreshRefPacksCatalog()` beim Klick auf `#vm_btnCheckExtensions` in `loadExtensions(manual)` ergänzt.

* **v3.38:**
  * **VideoMaker — Überflüssiges ComfyUI-MagCache entfernt (`modules/video_comfy.py`):** `ComfyUI-MagCache` (`Zehong-Ma/ComfyUI-MagCache`) aus der Liste der optionalen Extensions in `list_essential_extensions()` entfernt, da MiniMax H3 `_apply_video_cache_node()` nicht nutzt und aktuelle ComfyUI-Versionen bereits natives `EasyCache` mitbringen (das im `auto`-Modus bevorzugt wird).

* **v3.37:**
  * **VideoMaker — Inkompatibles ComfyUI-TeaCache entfernt (`modules/video_comfy.py`):** `ComfyUI-TeaCache` (`welltop-cn/ComfyUI-TeaCache`) aus der Liste der optionalen Extensions in `list_essential_extensions()` entfernt, da es mit aktuellen ComfyUI-Versionen einen Import-Fehler auslöst (`precompute_freqs_cis` in `comfy.ldm.lightricks.model` entfernt) und `_attach_cache_node()` ohnehin natives `EasyCache` sowie `ComfyUI-MagCache` bevorzugt.

* **v3.36:**
  * **Einstellungen — Explizite ComfyUI-Ordner-Auswahl (`web/index.html`, `web/app.js`, `server.py`):** Neues Feld **ComfyUI-Ordner (optional)** (`#inpComfyDir` + `#btnBrowseComfyDir`) mit Ordnerauswahl direkt unter **Settings & Connections → ComfyUI** ergänzt, dauerhaft in `data/config.json` (`comfy_dir`) gespeichert, mit dem Missing-Nodes-Dialog synchronisiert und in `_resolve_comfy_paths()` auch für den WSL-Modus berücksichtigt.

* **v3.34:**
  * **Auto-Updater — Parallele Multi-Stream-Range-Downloads (`modules/updater.py`):** `_download_update_archive()` und `_download_single_stream()` mit bis zu 6 parallelen HTTP-`Range`-Streams (`256 KB`-Puffer, vorallokierte Zieldatei, Retries pro Range und automatischem Single-Stream-Fallback) ergänzt, um langsame Single-Stream-Drosselungen am GitHub-Asset-CDN zu umgehen.

* **v3.33:**
  * **MusicMaker — Musik-Ausgaben ohne Duplikate verschieben (`modules/music_maker/music_service.py`):** `_move_file_clean()` und `_move_media_to_custom_dir()` ergänzt, sodass bei gesetztem **Musik-Ausgabeordner** (`music_output_dir`) in den Einstellungen erzeugte Audiodateien, Sidecar-`.srt`-Untertitel sowie Plenio-v2-/Voice-Swap-Ausgaben direkt aus `ComfyUI/output/<Unterordner>` und `data/music/renders` in den `music_output_dir` **verschoben** werden, statt doppelte Kopien zu hinterlassen; `_view()`, `fetch_audio_to_file()` und `delete_history_item()` auf direktes Auflösen und Löschen im `music_output_dir` erweitert.

* **v3.31 (umfasst v3.09 – v3.31):**
  * **VideoMaker — SeedVR2 2K/4K-Upscaler, vereinheitlichtes UI, Persistenz & Pfad-/Dialog-Fixes (`modules/video_comfy.py`, `modules/video_stitcher.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`, `web/style.css`):** `SeedVR2VideoUpscaler` (`1080p` / `2K` / `4K`) und FFmpeg-Lanczos-Upscaling inkl. `POST /api/video/upscale` und **💎 KI Video-Upscaler (YouTube 2K / 4K)**-Karte im Studio-Player ergänzt; Ausgangsindex `["4", 2]` bei `RelayVSRConditioning` korrigiert; `#vm_modeSeg` als ruhiges 2-Spalten-Raster umgebaut und Auto-Upscale + Zielauflösung in `#vm_selUpscaleTarget` zusammengeführt; `ui_state` / GPU-Profil dauerhaft über Neustarts persistiert und `None`-Rückgaben in `handle_get()` / `handle_post()` behoben; `get_custom_nodes_path()` auf `shlex.split` sowie alle Windows-Laufwerke `C:`–`Z:` erweitert; und klares Toast-Feedback in `checkModels()` / `openDownloadModal()` ergänzt, wenn bereits alle Modelle vorliegen oder die Prüfung fehlschlägt.
  * **MusicMaker — Live-Fortschritt für MiniMax Music 3 / Plenio v2, Editor-Wiederherstellung & Viking-Template (`modules/music_maker/music_service.py`, `web/music/app.js`, `web/music/style.css`, `data/plenio_templates.json`):** `_poll_plenio_v2_job()` wertet numerischen Fortschritt sowie `stage`-Labels mit laufender `~XX %`-Schätzung und `#pBar.is-indeterminate`-Animation aus; `loadSongIntoEditor()` und `_postprocess_song_results()` stellen Song-Engine (`YuE2` vs. `MiniMax Music 3`) sowie `record`-/Lyrics-Metadaten wieder her; und die neue Vorlage `folk/viking-dark-nordic-vocal` (*Cinematic Viking / Dark Nordic*) wurde ergänzt.

* **v3.08:**
  * **Gallery — Ungenutzte Inline-`<lora:...>`-Prompt-Tags in ComfyUI-Workflows ignorieren (`server.py`, `modules/gallery_indexer.py`):** `extract_image_metadata()` übernimmt Inline-`<lora:...>`-Tags aus `positive_prompt` (z. B. `TAPromptHub`) nicht mehr, wenn `has_comfy_prompt` wahr ist (ComfyUI lädt LoRAs nur über dedizierte Loader-Nodes, nicht aus dem Prompt-Text), und erhöht `meta_v` (`4` → `5`), sodass gecachte Einträge automatisch aktualisiert werden.

* **v3.07:**
  * **Gallery — Lesbare LoRA-Chips & Filterung aktiver LoRAs (`web/style.css`, `server.py`, `modules/gallery_indexer.py`):** `.gal-lb-tech-chip.is-lora` nutzt nun `--accent-bright` (`#c4b5fd`) statt `--accent-soft` (14 % Deckkraft) als Textfarbe, wodurch LoRA-Chips im Lightbox-Inspektor klar lesbar sind; `extract_image_metadata()` entpackt nun `{"__value__": [...]}` in `Lora Loader (LoraManager)`, schließt `active: false` sowie LoRAs mit Stärke `0` über alle Loader-Nodes hinweg aus (ohne sie nachträglich aus `text` zu importieren) und erhöht `meta_v` (`3` → `4`), damit gecachte Galerie-Einträge automatisch bereinigt werden.

* **v3.05:**
  * **Gallery — Einheitliches Cockpit-Styling für `.btn-primary` (`web/style.css`):** `.btn-primary` (genutzt von `#btnGalLbApply` *Parameter ins Images-Modul laden* und `#btnGalWmApply` *Anwenden (Kopie)*) im einheitlichen Akzent-Gradient-Design analog zu `.btn-generate` gestaltet statt des ungestylten Browser-Standardbuttons.

* **v3.04:**
  * **Gallery → Images — Vorschau-Fix & Button-Umbenennung (`web/app.js`, `web/index.html`, `web/gallery_module.js`):** `extractAndApplyImageMetadata()` lädt `mainPreview.src` beim Übernehmen von Bildern aus sekundären Gallery-Roots oder Unterordnern nun über `/api/gallery/media?root=...&path=...` (behebt das defekte Vorschau-Icon) und benennt `Parameter ins Cockpit laden` in **Parameter ins Images-Modul laden** um.

* **v3.03:**
  * **Gallery — Lightbox Audio-Stage Sichtbarkeits-Fix (`web/style.css`):** `.gal-lb-audio-stage[hidden] { display: none !important; }` ergänzt, damit `display: flex` das `hidden`-Attribut nicht mehr überschreibt und der Audio-Player bei Bildern oder Videos in der Lightbox ausgeblendet bleibt.

* **v3.02:**
  * **Gallery — Audio-Lyrics-Viewer, lokales Whisper (GPU) & Headless-Ordner-Fallback (`modules/gallery_indexer.py`, `modules/music_maker/srt_translate.py`, `web/index.html`, `web/gallery_module.js`, `web/style.css`):** Audio-Lyrics-Bereich im Gallery Lightbox-Inspektor zum Auslesen eingebetteter `Plenio FLAC`-Metadaten, Audio-Tags und `.srt`/`.lrc`/`.txt`-Sidecars mit klickbaren Cues; lokale `faster-whisper`-Transkription (`/api/gallery/audio_lyrics/detect`) mit Sprachauswahl (`Auto / EN / DE / FR / ES`) und Sidecar-Speicherung (`/api/gallery/audio_lyrics/save`); automatische CUDA-GPU-Erkennung (`small` → `base` auf `float16` mit CPU-Fallback), Modell-Caching und Halluzinationsfilter in `srt_translate.py`; sowie `window.prompt`-Ordnerpfad-Fallback für `+ Ordner` im Browser-/Headless-Modus.

* **v3.01 (umfasst v2.97 – v3.01):**
  * **Gallery — Workflow-Badge, Hover-Topbar, bildschirmfüllende Lightbox & Datei-/Format-Chips (`web/index.html`, `web/gallery_module.js`, `web/style.css`):** Hover-`WF ✓` / `WF ✕`-Badges auf Galerie-Karten (und inline `.gal-row-wf-badge` in `mode-rows`) zusammen mit `⚡` und `★`/`☆` in einer gemeinsamen `.gal-card-top-bar`-Zeile; `.gal-lightbox-dialog` auf `calc(100vw - 16px)` × `calc(100vh - 16px)` mit `8px` Padding erweitert; und `#galLbMetaRow` durch ein eigenes **Datei & Format / File & Format**-Chip-Panel (`#galLbFileInfoWrap`) unter **Technik & LoRAs** ersetzt (Auflösung, `MP`, Seitenverhältnis via `formatAspectRatio()`, Dateigröße, Datum).

* **v2.96:**
  * **VideoMaker — Modell-Download-Fortschritt & Größen-Fix (`modules/video_models.py`, `modules/video_maker.py`, `web/style.css`):** `size_gb` für `minimax_h3_video_vae_fp16.safetensors` (`0.4` → `4.85` GB) und `minimax_h3_audio_vae_fp32.safetensors` (`0.3` → `0.56` GB) korrigiert, Vorab-Gesamtgrößenprüfung per `_probe_remote_size()`, Status-Reset und Byte-Rollback bei Retries in `_download_worker()` / `download_chunk()` ergänzt sowie `.vm-modals-root .progress-wrap` / `.progress-bar` sichtbar gestylt.

* **v2.95:**
  * **Library — „🌐 Alle Ordner“ Gesamtübersicht (`modules/gallery_indexer.py`, `web/gallery_module.js`):** Virtuellen Eintrag **🌐 Alle Ordner / 🌐 All Folders** (`root=all`) oben in `#selGalRoot` bei mehreren Roots ergänzt; aggregiert Einträge, Zähler, Suche, Filter, Sortierung, Pagination und Rescans über alle Roots und leitet Einzelaktionen (Favoriten, Purgatory, Notizen, Löschen, Wasserzeichen, Ordner öffnen, Clean PNG) an das jeweilige `item.root` weiter.

* **v2.94:**
  * **Image Studio — Full-HD-Layout-Fixes (`web/style.css`):** Unter `@media (max-width: 1920px)` (ohne Änderung für `> 1920px`-Monitore) bricht `.prompt-hub-toolbar` sauber zweizeilig um, damit `<select>` nicht mehr mit `Auto` überlappt und `💾 Speichern` nicht abgeschnitten wird; `#cardLora .card-header` bleibt einzeilig.

* **v2.93:**
  * **Watermark Studio — X/Y-Positions-Feinjustierung (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):** Prozentuale Slider **Versatz X** und **Versatz Y** (`-25%` bis `+25%`, `0.5%` Schritt) sowie `↺ 0`-Reset-Button mit Live-Canvas-Vorschau, `localStorage`-Persistenz (`ta_gal_wm_prefs_v1`) und passender Backend-Platzierung in `watermark_items()` für Text und Logo ergänzt.

* **v2.92:**
  * **Gallery — Verwaiste Purgatory-Einträge bereinigen & Wasserzeichen-Sichtbarkeit (`modules/gallery_indexer.py`):** `scan_and_index()` entfernt nicht mehr existierende Pfade aus `self._purgatory` (`purgatory.json`) und `watermark_items()` entfernt neu erzeugte `*_wm.<ext>`-Ausgaben explizit aus `self._purgatory`.

* **v2.91:**
  * **VideoMaker — Zeilenweises Storyboard & LM-Studio-Support (`modules/video_maker.py`):** Mehrzeilige Eingaben im Storyboard-Assistenten (`vm_aiIdeaInput`) werden zeilenweise in einzelne Szenen aufgeteilt; **LM Studio** (`lms_url` / `LMStudio/...`) zusätzlich zu Ollama und Gemini in `generate_ai_storyboard_director()` ergänzt.

* **v2.89:**
  * **Watermark Studio — Persistentes Logo & Einstellungen (`web/gallery_module.js`):** Ausgewähltes PNG/WebP-Logo (`logoDataUrl` + Dateiname) sowie alle Watermark-Studio-Einstellungen werden in `localStorage` (`ta_gal_wm_prefs_v1`) gespeichert.

* **v2.88:**
  * **Watermark Studio — Optionale Prompt- & Metadaten-Übernahme (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):** Checkbox `#chkGalWmKeepMeta` ergänzt (standardmäßig aus, sodass `*_wm`-Kopien ohne Prompts/Metadaten exportiert werden); bei Aktivierung bleiben PNG-Chunks (`PngInfo`) und JPEG/WebP-`exif`-Daten erhalten.

* **v2.87:**
  * **Watermark Studio — Sofortige Galerie-Aktualisierung (`modules/gallery_indexer.py`):** `self._last_scan_ts = 0.0` in `watermark_items()` vor `self.scan_and_index(force=False)` zurückgesetzt, sodass neu erzeugte `*_wm.<ext>`-Kopien sofort nach **Anwenden (Kopie)** in der Galerie erscheinen.

* **v2.86:**
  * **Watermark Studio — Text-Schriftartauswahl (`web/index.html`, `web/gallery_module.js`, `modules/gallery_indexer.py`):** 9-Schriftarten-Auswahl des Image-Moduls (`#selGalWmFont`) im **📝 Text**-Tab des Watermark Studios ergänzt, unterstützt durch `GET /api/gallery/font` (`FontFace`-Live-Vorschau) und `_find_font_file()` / `ImageFont.truetype()`.

* **v2.85 (umfasst v2.76 – v2.85):**
  * **Gallery — Boolesche Suche, Duplikat-Finder, Watermark Studio (Live-Vorschau & PNG-Logo) & UI/Docs (`modules/gallery_indexer.py`, `web/index.html`, `web/gallery_module.js`, `README.md`, `TODO.md`):** Boolesche Suche (`AND`, `OR`/`|`, `"exakte Phrasen"`, `-Ausschlüsse`), exakter SHA-256-**Duplikat-Finder** (`👯 Duplikate`) mit unbeschnittenen `220px`-Vorschauen und Purgatory-Bereinigung, nicht-destruktives **Watermark Studio** (`💧 Wasserzeichen` via **`☑ Auswählen (Strg+Klick)`** oder direkt in der **Lightbox**) mit Live-Canvas-Vorschau, **Text**- & **PNG/WebP/SVG-Logo-Stempel**-Modi, Fortschrittsbalken und schneller inkrementeller Indexierung; `galStatsBadge` an das rechte Ende der Toolbar verschoben, **Wotan** unter *Besonderer Dank* erwähnt und den Abschnitt **Sichere Updates & private Daten (`data/`)** in `README.md` ergänzt.

* **v2.75:**
  * **VideoMaker — Einzel-Szenen-Auflösung, FPS & Seed-Fix (`web/video_module.js`):** `renderSingleScene()` liest nun `selResolution`, `selFps` und `getEffectiveVideoSeed()` statt nicht existierender Element-IDs (`selectResolution`/`selectFps`/`inputVideoSeed`), sodass Einzel-Szenen-Renders Format, FPS und Seed korrekt übernehmen.

* **v2.74:**
  * **MusicMaker — YuE2-Checkpoint-Tiefenprüfung, Schreibschutz-Prüfung & `HF_ENDPOINT`-Support (`modules/music_maker/music_service.py`, `web/music/app.js`, `TODO.md`):** Safetensors-Header-Prüfung für YuE2-Checkpoint-Layer-Anzahl (Warnung bei >28-Layer-Checkpoints wie 4.6B und Blockieren gemischter Music/Text-Hälften), zuverlässige `_is_dir_writable()`-Prüfung zum Überspringen schreibgeschützter ComfyUI-Modellordner, `HF_ENDPOINT`-Mirror-Support für Hugging-Face-Downloads und optionale Plenio 2.0+-Punkte in `TODO.md` ergänzt.

* **v2.73 (umfasst v2.69 – v2.73):**
  * **VideoMaker — Storyboard-Keyframes, UI-Handler-Exporte, Durchsuchen-Buttons & Szenen-Persistenz (`modules/video_comfy.py`, `web/index.html`, `web/video_module.js`):** `NGContextImage`-Validierungsfehler behoben (`"content": "composition"` statt `"scene"`), inline aufgerufene Storyboard-/VideoMaker-Handler (`deleteScene`, `renderSingleScene`, `triggerSceneImageUpload`, `removeSceneFrame`, `cancelActiveRender`, etc.) aus der IIFE auf `window` exportiert, kompakte linksbündige **📂 Browse / 📂 Durchsuchen**-Buttons unter allen VideoMaker-Dropzones ergänzt und `saved_at`-Zeitstempel-Sync + `pagehide` `keepalive`-Speicherung für zuverlässige Szenen-Persistenz hinzugefügt.

* **v2.68:**
  * **Stabilität, Range-Streaming, Limits & Frontend-Hardening (`modules/discord_gif.py`, `modules/music_maker/`, `modules/video_*.py`, `modules/updater.py`, `web/`):** `600s`-ComfyUI-Polling-Timeout in DiscordGIF, HTTP-`bytes=-N`-Suffix-Ranges korrigiert, lokales Audio-Fallback-Matching verschärft und `_history_lock` in MusicMaker ergänzt; Frame-/FPS- & ZIP-Entpack-Limits in `video_comfy.py` und `updater.py`, Newline-Filterung in `video_stitcher.py`, begrenzter `_whisper_cache` (32 Einträge), `mktemp` in `wsl_vocal_align.py` ersetzt sowie `encodeURIComponent` + `_safeHrefUrl()` im Frontend ergänzt.

* **v2.67:**
  * **Nicht-brechendes Sicherheits-, Bug- & Concurrency-Hardening (`server.py`, `comfy_client.py`, `modules/`, `web/video_module.js`, `web/gif_module.js`):** Fehlende `base64`/`copy`-Imports sowie `uvr_stems/`-Stem-Löschung + `utf-8-sig`-SRT-Lesen in MusicMaker korrigiert, überflüssiges `super().do_GET()` in `video_maker.py` und `KNOWN_LORA_TRIGGERS`-Shadowing in `comfy_client.py` entfernt, Schreibziel-Dateinamen gegen Path Traversal gehärtet (`video_maker.py`, `discord_gif.py`, `updater.py`), Extension-/Tenor-DOM-Ausgaben gegen XSS escaped, `voice_swap.py`-Worker-Args auf JSON-`sys.argv` umgestellt, `TA_WSL_PYTHON`/Auto-Erkennung in `srt_translate.py` ergänzt und atomare JSON-Schreibvorgänge mit eindeutigen Temp-Dateinamen und Locks abgesichert.

* **v2.66:**
  * **Style Mixer — Aktives LLM-Badge (`web/index.html`, `web/style_library.js`):** Live-Badge `#styleMixerLlmBadge` in der **🎨 Style Mixer**-Leiste ergänzt, das vor dem Klick auf **✨ AI Mix** das aktuell gewählte Cockpit-LLM anzeigt und sich bei `#selLLMModel`-Änderungen automatisch synchronisiert.

* **v2.65:**
  * **Style Library — Multi-Select Style Mixer & AI Blend (`modules/style_library.py`, `web/style_library.js`, `web/index.html`, `web/style.css`):** Nicht-brechendes **➕ Mix**-Toggle auf Style-Karten (bis zu 4 Stile) mit Gewichtungsauswahl (`0.4×`–`1.4×`), **🔗 Combine** (gewichtetes Zusammenführen + deduplizierte Negative Prompts) und **✨ AI Mix** (`POST /api/styles/mix` für widerspruchsfreie Hybrid-Prompts mit Offline-Fallback).

* **v2.64:**
  * **SHA-256-Prüfsummen-Doku & Auto-Updater-Verifizierung (`README.md`, `modules/updater.py`):** Einklappbare **SHA-256 in PowerShell prüfen** (`Get-FileHash`)-Anleitung unter *Option A: Standalone Windows-Release* ergänzt und den integrierten GitHub-Auto-Updater so erweitert, dass er automatisch das passende `.sha256`-Asset herunterlädt und vor dem Entpacken verifiziert.

* **v2.63:**
  * **Prompt- & Style-Randomizer — Redundanten „Aus“-Modus entfernt (`web/index.html`, `web/prompt_library.js`, `web/style_library.js`):** Die Option `Off`/`Aus` aus `#selRandomPromptMode` und `#selRandomStyleCategory` entfernt, sodass **🎲 Prompts**, **🎨 Styles** und **Auto** immer direkt nutzbar sind; das Aktivieren des Workflow-LLM deaktiviert nun einfach **Auto**, statt den Prompt-Randomizer zu sperren.

* **v2.62:**
  * **AI Style Pick Verbesserungen (`modules/style_library.py`, `web/style_library.js`):** LLM-Kandidatenkatalog auf eine kompakte, vorbewertete & kategoriediverse Teilmenge (max. 90 Styles) für kleinere lokale Kontextfenster reduziert, naive Teilstring-Fallback-Suche durch Stoppwort-gefiltertes Ganzwort-Scoring ersetzt und `no_llm` vs. `bad_response` (`tried_model`) im Status-Header unterschieden.

* **v2.61:**
  * **AI Extract Abbrechen-Button (`web/index.html`, `web/prompt_library.js`):** Lokalisierten **Abbrechen / Cancel**-Button (`#btnExtractCancel`) in `#promptExtractPanel` ergänzt, um das Panel direkt zu schließen.

* **v2.60:**
  * **LM Studio Modell-ID-Auflösung (`modules/prompt_library.py`):** `_resolve_lmstudio_model()` in `call_configured_llm()` ergänzt, um Cockpit-/ComfyUI-Modellnamen gegen LM Studios Live-`/v1/models`-IDs (inkl. `/` vs. `_` und JIT-Laden) für **🪄 Extract** und **✨ AI Pick** aufzulösen.

* **v2.59 (umfasst v2.52 – v2.59):**
  * **LLM-Modell-Persistenz & Vision-Validierung (`web/app.js`, `server.py`):** Verhindert, dass `checkLLMStatus()`, `setLLMMode()` und `loadLLMModelsFromComfy()` gespeicherte lokale `T2I`/`I2I`-Modelle bei kurzen lokalen Timeouts mit Cloud-Modellen überschreiben; lokale/Vision-Defaults bevorzugt, `restoreState`-Reihenfolge korrigiert, Warnbadge `⚠️ Kein Vision-Modell` im `I2I`-Modus ergänzt und Health-Check-Timeout auf `2.0s` erhöht.
  * **Modular Prompt Builder, AI Extract & AI Style Pick (`modules/prompt_library.py`, `modules/style_library.py`, `web/prompt_library.js`, `web/style_library.js`, `web/index.html`, `server.py`):** **🧩 Builder** (Kategorien, Options-Chips, `AND`/`OR`/`NOT`-Tag-Regeln, JSON-Merge/-Export mit Abbrechen-Button), **🪄 Extract** (Text/Bild → Builder-Blöcke über konfiguriertes Cockpit-LLM), **✨ AI Pick** (Top-3-Stilempfehlungen mit Offline-Fallback), vollständige DE/EN-Lokalisierung, `#txtPrompt`-Selektor-Fix und **„Auswahl merken“**-Checkbox (`confirm_close: false` über `/api/config`) im Schließen-Dialog ergänzt.

* **v2.50:**
  * **Style Library — Eigene Styles bearbeiten (`web/style_library.js`, `web/index.html`, `modules/style_library.py`):** **`✏️` Bearbeiten**-Button für eigene Styles im **Style Library**-Modal ergänzt, um Titel, Style-Text (Additional Prompt), Negative Prompt, Kategorie und Tags direkt an Ort und Stelle zu ändern.

* **v2.49 (umfasst v2.39 – v2.49):**
  * **Image Studio — Civitai-fertiger PNG-Export & Drop-Fix (`server.py`, `web/index.html`, `web/app.js`):** **🏷️ Civitai Export** (editierbares A1111-`parameters`-Modal, `TASamplerPreset`/`TAModelPreset`/`LoraManager`-Auflösung, nicht-blockierendes AutoV2-SHA256-Hashing mit nativer WSL/Windows-`comfy_root`-Erkennung, **ComfyUI-Workflow behalten** standardmäßig aus, nativer Speichern-unter-Dialog) und **Civitai-Metadaten automatisch einbetten** unter **💾 Export** (mit DE/EN-`(?)`-Hilfe) ergänzt sowie `#dropOverlay`-Handler auf `#moduleImageView` begrenzt.
  * **VideoMaker — Opt-In-Erweiterungen & Fixes (`modules/video_models.py`, `modules/video_comfy.py`, `modules/video_maker.py`, `web/index.html`, `web/video_module.js`):** Optionales **Pika H3 Flex (6-Step)** LoRA, Opt-In `ComfyUI-sol-attn` H3-Memory-Patches, **Retake Range (MiniMax H3 Stitch)**, Auflösung & Format `?`-Hilfe-Popover, `To VideoMaker`-Bildübernahme-Fix und globale Morph-Dauer-/Reset-Handler ergänzt.

* **v2.38:**
  * **In-App-Changelog aus MusicMaker entfernt (`web/music/index.html`, `web/music/app.js`, `web/music/i18n.js`, `modules/music_maker/music_service.py`):** Einklappbare Changelog-/Versionshistorie-Box, Markdown-Renderer, i18n-Strings und `/api/changelog`-Endpunkt aus den MusicMaker-Einstellungen entfernt (Changelog und Release-Notes werden auf GitHub gepflegt).

* **v2.37:**

* **v2.36:**
  * **MusicMaker Top-Layer-`?`-Tooltips & RVC/Applio-Hinweis (`web/music/app.js`, `web/music/style.css`, `web/music/i18n.js`):** `#globalTooltip` auf `popover="manual"` umgestellt, sodass `?`-Tooltips über offenen `<dialog>`-Modals erscheinen, Hover- + Klick-zum-Anpinnen analog zu `.help-popover` ergänzt und in `tip_voice_swap` klargestellt, dass Applio unter `%LOCALAPPDATA%\Applio` (oder `APPLIO_PATH`) erwartet wird.

* **v2.35:**
  * **„DISABLED“-Prompt-Kollision behoben (`server.py`):** `TA Smart LLM Status` `ShowText|pysssss`-Nodes (`2115`, `2116` / `"DISABLED"`) in `handle_extract_image_params` herausgefiltert, gezielt Node `1108` (`"Generated Prompt"`) ausgelesen, `KSampler.inputs.positive` verfolgt und negative `CLIPTextEncode`-Nodes übersprungen.

* **v2.34:**
  * **Generierte Image2Prompt-/LLM-Prompts laden (`server.py`):** `handle_extract_image_params` priorisiert bei **Parameter laden** den generierten Prompt (`ShowText|pysssss`, Sidecar-`.txt` oder `CLIPTextEncode`) vor `TAPromptHub`, sobald `TAPromptController` nicht auf `Manual Only` steht oder `TASmartLLM` aktiv ist.

* **v2.33:**
  * **Library-Modal-Aktionsbuttons Fix (`web/style.css`):** `width: 100%` auf `.prompt-hub-toolbar .prompt-tb-btn` begrenzt, damit `⭐`, `Use` und `🗑️` in den Prompt- & Style-Library-Modals kompakt nebeneinander sichtbar bleiben.
* **v2.32:**
  * **Sidecar-`.txt`-Promptdatei standardmäßig aus (`web/index.html`, `web/app.js`, `server.py`, `comfy_client.py`):** **Prompt als .txt-Datei speichern** (`save_txt_main`) für neue Setups und API-Aufrufe standardmäßig deaktiviert (bestehende gespeicherte Nutzereinstellungen bleiben erhalten).

* **v2.31:**
  * **Konsistente Sidecar-`.txt`-Sortierung im Explorer (`server.py`):** Änderungszeitstempel generierter Sidecar-`.txt`-Promptdateien nach Bildspeicherung/-Sync/Overlays auf `img_mtime + 0.1s` gesetzt, damit der Windows Explorer bei *Änderungsdatum (aufsteigend)* stets zuerst das Bild und direkt danach die `.txt`-Datei listet.

* **v2.29:**
  * **LoRA-Stack & SeedVarianceEnhancer-Standards (`web/index.html`, `web/app.js`):** **Match Model** als Standardfilter im **LoRA-Stack** gesetzt und **Auto-Preset pro Modell** beim Aktivieren von **SeedVarianceEnhancer** automatisch aktiviert.
  * **Additional Prompt Standard & 1-Klick-Reset (`web/index.html`, `web/style_library.js`):** **`↺ Default` / `↺ Standard`** neben *Quality & Style* ergänzt, um `"This image is a masterpiece. The subject is sharply depicted with outstanding detail."` per 1 Klick wiederherzustellen (`Shift+Klick` für eigene Defaults).
  * **Legacy-Workflow `Parameter laden`-Fixes & Cleanup (`web/app.js`, `assets/`):** Clientseitige PNG-Prompt-Extraktion für ältere Workflows (`FluxGuidance`, `StringConcatenate`, `TAPromptController`, `CLIP TE neg`) verbessert, aktuelle `FILENAMES & FOLDERS`-Einstellungen beim Laden erhalten und ungenutztes `assets/Modul-Image-1.jpg` entfernt.

* **v2.22:**
  * **Style Randomizer & Fooocus Style Library (`modules/style_library.py`, `web/style_library.js`, `data/styles_builtin.json`, `THIRD_PARTY_NOTICES.md`):** 274 integrierte Stile basierend auf `lllyasviel/Fooocus` (`sdxl_styles/*.json`, GNU GPL-3.0) mit vollständiger Quellenangabe, persistentem `data/user_styles.json` sowie Fooocus-JSON- / A1111-CSV- / TXT-Import ergänzt.
  * **Grid-ausgerichtete `🎲 Prompts` & `🎨 Styles`-Toolbars (`web/index.html`, `web/style.css`, `web/prompt_library.js`, `web/style_library.js`, `web/app.js`):** Beide einzeiligen Toolbars unter `#txtNegPrompt` in einem gemeinsamen 5-spaltigen CSS-Grid gestapelt, DE/EN-`?`-Hilfebox aktualisiert und `README.md` (`assets/Modul-Image-2.jpg`) aufgefrischt.
* **v2.18:**
  * **Formatierte Update-Release-Notes (`web/index.html`, `web/style.css`, `web/app.js`):** GitHub-Release-Notes im Update-Modal als sauberes, XSS-sicheres formatiertes HTML statt rohem Markdown dargestellt.

* **v2.17:**
  * **Image-Modul: Random Prompt Generator & Prompt Library (`modules/prompt_library.py`, `web/prompt_library.js`, `data/prompts_builtin.json`, `data/prompt_packs/community_apache2.json`, `data/prompt_wildcards.json`):** DE/EN-lokalisierte Toolbar unter dem Negative Prompt (`🎲 Random` mit `Off / Database / Wildcards / AI (LLM)`, optionalem `Auto`-Roll bei `GENERATE IMAGE`, `📚 Library` und `💾 Save`), 435+ kuratierte Prompts über 8 Kategorien (35 integriert + 400 Apache-2.0-Community-Prompts), Offline-Wildcards, persistentes `data/user_prompts.json` + Favoriten, JSON/CSV/TXT-Import, JSON-Export und Option zum Erhalten bestehender Additional-/Negative-Prompts.
  * **Smartes `AI (LLM)` & Schutzmechanismen (`modules/prompt_library.py`, `web/app.js`):** `AI (LLM)` nutzt exakt das in `LLM (LOCAL / CLOUD)` gewählte Modell (inkl. `/free`-VRAM-Freigabe, `/no_think`, `180s`-Timeout und anschließendem Entladen lokaler LLMs), ist offline ausgegraut, sperrt `GENERATE IMAGE` beim Klick und setzt Workflow-`T2I`/`I2I` auf `LLM Off` bei Nutzung von Randomizer/Library.

* **v2.03:**
  * **Auto-Updater-Fortschritt & Verbindungsabbruch-Fix (`modules/updater.py`, `web/app.js`):** Race Condition in `start_install()` behoben und `pollInstallStatus()` so erweitert, dass Server-Disconnects (`update_connection_lost`) oder Neustart-Übergänge sauber gemeldet werden, statt still bei `0%` zu hängen.
  * **Hinweis für bestehende Nutzer (v1.94 – v2.01):** Falls der 1-Klick-Auto-Updater bei `Installing… 0%` hängt, auf **Auf GitHub öffnen** klicken, `tA-Studio-Cockpit_v2.03_win64.zip` herunterladen und `StudioCockpit.exe` einmal manuell ersetzen (`data/` und Einstellungen bleiben erhalten).

* **v2.01:**
  * **MusicMaker: MiniMax Music 3 Engine (Plenio 2.0):** Opt-In **MiniMax Music 3** (`minimax-song` über Plenio Song API v2) in MusicMaker ergänzt, inklusive **Song Engine (`YuE2` | `MiniMax Music 3`)**-Auswahl in `#plenio2Card`.
  * **MusicMaker: `⚙️ Models & Status`-Tab & 1-Klick-Downloader:** Plenio-Modellprüfung in eigenen `⚙️ Models & Status`-Tab mit DE/EN-`?`-Tooltips, Ordnerprüfung (`/models/diffusion_models`, `/models/text_encoders`, `/models/vae`) und 1-Klick-Hugging-Face-Downloads verschoben.
  * **MusicMaker: Saubere Songtitel-Dateinamen:** Plenio-v2-/MiniMax-Music-3-Downloads nutzen den Song-Sheet-Titel (`YYYY-MM-DD <title>.<ext>`) ohne `v2_<timestamp>_`-Präfix.
* **v1.94:**
  * **Opt-In Plato's Keys Support (`TA-FLEXMOD-LLM_v2.93.json`):** Opt-In-Integration für `PlatosKeyPatchCLIP` und `plato_keys.Load` / `plato_keys.PatchCLIP`, `COMBO`-Key-Erkennung, Encoder-Kompatibilitätsprüfung, 1-Klick-Node-Installation, Hugging-Face-Downloader und UI/Settings-Manager.
  * **Native Themed Preset-Editoren:** `iframe`-Editoren für Model- & Sampler-Presets durch native StudioCockpit-Modals mit Drag-and-Drop-Sortierung, **Restart ComfyUI**-Button und Tracking gelöschter Standard-Presets ersetzt.
  * **ComfyUI-Neustart & UI-Feinschliff:** Toolbar-Button **Restart ComfyUI**, exakte Modell-Quick-Pill-Hervorhebung und einheitliche `▾`-Pfeile.

* **v1.74:** WinForms/WebView2-UI-Thread-Deadlock in `on_closing()` (`server.py`) durch asynchrones `threading.Timer`-Dispatching von `window.__requestCloseConfirm()` behoben.
* **v1.73:** Einklapp-Pfeil (`▾`) vom Prompt-Controller-Header direkt auf das **Delimiter**-Label verschoben (standardmäßig eingeklappt).
* **v1.72:** Nativen Windows-Schließen-Dialog durch ein themed In-App-Modal (`#confirmAppCloseModal`) passend zu Theme und DE/EN-Sprache ersetzt.
* **v1.71:** **Delimiter**-Feld im **Prompt Controller** über Header-Chevron (`▾`) einklappbar gemacht.
* **v1.70:** Gallery Lightbox **Filmstrip**- und **Vollbild**-Buttons vertikal gestapelt und `.gal-lb-hud-right` rechts verankert, damit **`✕ Vollbild schließen`** konsistent oben rechts bleibt.

* **v1.69:** Beschriftete DE/EN-Buttons **Filmstrip** und **Vollbild / Pure View** in der Gallery-Lightbox sowie konfigurierbaren **Schließen-Bestätigungsdialog** (`confirm_close`) in Settings und `server.py` ergänzt.
* **v1.68:** Klickfläche des linken Gallery-Lightbox-Navigationsbuttons (`.gal-lb-prev`) durch `z-index: 6` auf `.gal-lb-nav` korrigiert.
* **v1.67:** Temporäre `Failed to fetch`-Fehlertoasts während des Auto-Updater-Neustarts unterdrückt (`window.__studioUpdating`).
* **v1.66:** Pre-Flight-VAE-Prüfung in `/api/generate` (`server.py`) sowie verständliche Fehlerübersetzung für fehlende Preset-VAEs ergänzt.
* **v1.65:** Optionalen **Extra Models & LoRAs Folder** (`extra_models_dir`) in den ComfyUI-Einstellungen ergänzt, erzeugt separates `data/studio_extra_model_paths.yaml` für `--extra-model-paths-config`.
* **v1.64:** **Durchsuchen**-Button im Models-Modal von VideoMaker durch `POST /api/video/browse_folder` in `modules/video_maker.py` korrigiert.
* **v1.62:** Inline-`?`-Hilfebuttons und DE/EN-Hilfeboxen für **Prompt Controller** und **LLM (Local / Cloud) – T2I & I2I** ergänzt.
* **v1.61:** Provider-spezifische LLM-Verfügbarkeitsprüfung, automatischen Fallback, `offline`-Markierung im Dropdown und Generierungs-Sperre bei Offline-Provider ergänzt.
* **v1.60:** Windows-Auto-Updater (`server.py`, `modules/updater.py`, `web/app.js`) so korrigiert, dass der App-Prozess sauber beendet wird, das stille PowerShell-Update ohne Windows Terminal läuft und PyInstaller-`_MEIPASS*`-Variablen beim Neustart bereinigt werden.
* **v1.57:** Distributionspaket mit aktualisiertem **`studio-cockpit`**-Skill neu gebaut (`video adopt-audio`, `video adopt` Upload-Fallback, korrigierte URL-Doku).
* **v1.56:** Vereinheitlichten **`studio-cockpit`**-Antigravity-Skill (`.agents/skills/studio-cockpit/`) für alle 4 Module inklusive Cross-Module-Pipelines ergänzt und in `dist\` / Release-ZIP gebündelt.
* **v1.55:** `music-maker`-Antigravity-Skill in `dist\` und Release-ZIP gebündelt inklusive Setup-Anleitung in der README.
* **v1.54:** Wechsel auf den **History**-Tab in **MusicMaker** aktualisiert automatisch die Songliste (`loadHistory()`); `.agents/skills/music-maker/`-Skill + CLI-Client ergänzt.
* **v1.53:** Hilfetext zu **Fine-Tuning & Finish** (`help_tuning_html`, DE & EN) an den **Upscale & FX**-Tab angepasst.
* **v1.52:** Einheitliche Icons für alle VideoMaker-Tabs ergänzt und **Morph & Transform** hinter **Lipsync Studio** platziert.
* **v1.51:** `.frame-box-label`-Umbruch in VideoMaker korrigiert und Gallery-**DiscordGIF**-Button direkt mit dem **AI GIF**-Tab verdrahtet.
* **v1.50:** `sendImageToVideoMaker` befüllt beim Senden eines Bildes gleichzeitig die **Quick Clip**- und **Long Clip**-Startframe-Slots.
* **v1.49:** Tab-Wechsel in `sendImageToVideoMaker` auf **Quick Clip** korrigiert und `/api/video/adopt_studio_image` für `/api/gallery/media?...` und relative Galerie-Pfade erweitert.

* **v1.48:** `sendImageToVideoMaker` rendert gesendete Bilder aus Gallery, Image Studio oder DiscordGIF sofort in der **Quick Clip**- (und **Lipsync**-)Dropzone.
* **v1.47:** `app.ico`, `web/favicon.ico`, `web/logo.png` und `assets/branding/logo_tA.png` auf das verbundene 3D-Glassmorphism-**`tA`-Squircle-Logo** umgestellt.
* **v1.46:** Platzhalter-Emoji durch das neue 3D-Glassmorphism-**`tA`-App-Logo** ersetzt (`StudioCockpit.spec`).
* **v1.44:** Optionale **BExplains RefPacks / MiniMax H3 RefPacks**-Unterstützung in **VideoMaker** ergänzt.
* **v1.43:** Optionale eigene Ausgabeordner für **VideoMaker** und **MusicMaker** in den Einstellungen ergänzt.
* **v1.42:** Tab **Upscale** in Image Studio in **Upscale & FX** umbenannt.
* **v1.41:** Standard-App-Sprache über alle Module hinweg auf **Englisch (`en`)** gestellt (Deutsch bleibt in den Einstellungen wählbar).
* **v1.40:** `#emptyState` ausgeblendet und `#mainPreview` beim Laden eines Bildes aus Filmstrip/Gallery angezeigt.
* **v1.39:** Signatur-Overlay standardmäßig deaktiviert und vorbelegten `thomo.ART`-Signaturtext entfernt.
* **v1.38:** Defektes Initial-Vorschaubild-Icon in der Standalone-`.exe` behoben.
* **v1.37:** Projektlizenz auf **GNU GPL v3.0** (`LICENSE`, `NOTICE`, `README.md`) umgestellt und **Credits & Acknowledgements** ergänzt.
* **v1.36:** Dokumentation der **Integrierten Studio-Module** ausgebaut.
* **v1.35:** Updater-Download-URLs auf offizielle GitHub-Domains beschränkt, 256-MB-`do_POST`-Limit (`HTTP 413`), `requirements.txt`, automatische `.sha256`-Prüfsummen in `build_dist.bat` und GitHub-Bug-Report-Vorlage ergänzt.
* **v1.34:** Automatisches Nachladen per Infinite Scroll in der Gallery ergänzt.
* **v1.33:** Button **Prompt → T2I** in der Gallery-Lightbox ergänzt.
* **v1.32:** Multi-Root-Parameterübernahme und Button **Als I2I nutzen** in der Gallery-Lightbox ergänzt.
* **v1.31:** Ausgewählten Gallery-Root-Ordner über Neustarts hinweg gespeichert.
* **v1.30:** Verkabelte Text-Nodes und `UnetLoaderGGUF` in den Gallery-Metadaten aufgelöst.
* **v1.23–v1.29:** Aktives Studio-Modul gemerkt, explizite endgültige Löschbuttons, Gallery-Shortcuts-Modal, themed Lösch-Bestätigungsmodal, eigene Benutzerordner in der Sidebar, markierbarer Lightbox-Prompttext, LLM-/I2I-Sidecar-Prompt-Extraktion und Auto-Kontrast-Text-Overlays.
* **v1.21–v1.22:** Sicherheits-Hardening (Path Traversal, Zip-Slip, Command-/Filter-Injection, `Host`/`Origin`-Validierung, `ALLOWED_CONFIG_KEYS`-Whitelist, Download-Limits) und Repository-Bereinigung.

</details>

👉 Ausführliche Release-Notes: [CHANGELOG.md](CHANGELOG.md)

---

## 💬 Feedback, Feature-Wünsche & Bugreports

StudioCockpit wird aktiv weiterentwickelt — dein Feedback, deine Workflow-Ideen und Bugreports helfen dabei zu entscheiden, was als Nächstes gebaut wird!

* **💡 Ideen, Fragen & Showcases:** Starte einen Thread in den **[GitHub Discussions](https://github.com/tmode-1960/TA-StudioCockpit/discussions)**, um Feedback zu teilen, Setup-Fragen zu stellen oder Ergebnisse zu zeigen.
* **✨ Feature-Wünsche:** Du hast ein konkretes Feature oder einen ComfyUI-Workflow im Kopf? Öffne einen **[Feature Request](https://github.com/tmode-1960/TA-StudioCockpit/issues/new?template=feature_request.yml)**.
* **🐛 Bugreports:** Fehler oder unerwartetes Verhalten gefunden? Reiche einen **[Bug Report](https://github.com/tmode-1960/TA-StudioCockpit/issues/new?template=bug_report.yml)** ein (Konsolen-Logs und Modul-Infos helfen bei der schnellen Behebung).

---

## 🙏 Danksagungen & Referenzen

* **Integrierte Konzepte & Workflow-Referenzen:**
  * **[HammelArt-Atelier](https://github.com/HammelArt/HammelArt-Atelier)** — Inspiration und Feature-Konzepte hinter dem **Gallery**-Modul.
  * **[Plenio Music Production System](https://github.com/jplenio/Plenio-Music-Production-System)** — Referenz-Templates und Konzepte hinter dem **MusicMaker**-Modul.
  * **VideoMaker-Workflow-Basis:** Aufgebaut auf ComfyUI **MiniMax H3 / Wan 2.2** Video- & Lipsync-Workflows (inkl. `minimaxH3Lipsync_v41.json` als Referenz).
  * **[BExplains ComfyUI-RefPacks](https://github.com/BExplains/ComfyUI-RefPacks) & [ComfyUI-MiniMax-H3-RefPacks](https://github.com/BExplains/ComfyUI-MiniMax-H3-RefPacks):** Optionale wiederverwendbare VAE-gecachte Referenzpakete & rollenbewusstes MiniMax-H3-Prompting in VideoMaker.
  * **VideoMaker-H3-Erweiterungen:** **[ComfyUI-MiniMaxH3-Director](https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director)**, **[comfyui-obvpm](https://github.com/chanon/comfyui-obvpm) / [comfyui-obvpm-timeline](https://github.com/chanon/comfyui-obvpm-timeline)** und **[ComfyUI-Minimax-H3-Continuation](https://github.com/ttulttul/ComfyUI-Minimax-H3-Continuation)** (MIT).
  * **[comfyui-vrgamedevgirl](https://github.com/vrgamegirl19/comfyui-vrgamedevgirl)** — Konzeptuelle Inspiration für den H3-Two-Pass-Workflow (kein Code übernommen).
  * **CEA808 (Prompt Creator):** Inspiration hinter dem **Modular Prompt Builder**, dem regelbasierten Tag-Abhängigkeitssystem (`AND`/`OR`/`NOT`), **AI Block Extraction** und **AI Style Pick**.
* **Enthaltene Prompt- & Stil-Datensätze:** **[lllyasviel/Fooocus](https://github.com/lllyasviel/Fooocus)** (274 integrierte Stile, GPL-3.0) und **[groloch/stable_diffusion_prompts_instruct](https://huggingface.co/datasets/groloch/stable_diffusion_prompts_instruct)** (400 Community-Prompts, Apache-2.0) — siehe [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
* **Kern-Ökosystem & Backends:** ComfyUI, MiniMax H3, Wan 2.2, Wav2Vec2, Demucs, `YuE2-Song`, `faster-whisper`, Applio (RVC), FFmpeg sowie die integrierten Community-ComfyUI-Node-Packs (vollständige Liste mit Repo-Links im Tab **Models → Nodes**).
* **Besonderer Dank:** **Wotan** für ausführliches Testen, Bugreports und wertvolles Feedback.

---

## 📄 Lizenz

Copyright © 2026 Thomas Möhrling (thomo.ART)  
Lizenziert unter der **GNU General Public License v3.0 (GPL-3.0)** — Details siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).  
`thomo.ART`, `StudioCockpit`, Logos und Anwendungs-Icons bleiben vorbehaltene Marken-Assets von **Thomas Möhrling (thomo.ART)**.  
Diese Software liefert keine KI-Modellgewichte von Drittanbietern mit; optionale Downloads (z. B. MiniMax H3, 3D Latent Upscaler, Refiner-/Turbo-LoRAs) unterliegen jeweils den Lizenzen der ursprünglichen Anbieter (z. B. **Apache 2.0** oder **MiniMax H3 Community License**).

---

## ⚠️ Haftungsausschluss

* **Nutzung auf eigenes Risiko:** Gemäß der **GPL-3.0**-Lizenz wird diese Software *„wie besehen“* (*as is*) ohne jegliche Gewährleistung bereitgestellt. Der Betrieb lokaler KI-Workflows ist mit hoher GPU-/VRAM-Auslastung, Dateioperationen und einem lokalen HTTP-Server verbunden – die Nutzung erfolgt auf eigene Verantwortung.
* **KI-generierte Inhalte:** Für alle mit StudioCockpit erzeugten oder bearbeiteten Bilder, Videos, Audiodateien und sonstigen Inhalte bist du selbst verantwortlich – einschließlich der Einhaltung geltender Gesetze, des Urheberrechts sowie der Lizenzbedingungen der verwendeten KI-Modelle.
* **Drittanbieter-Komponenten:** StudioCockpit bindet externe Tools und Backends (wie ComfyUI, FFmpeg, lokale KI-Modelle sowie optionale Cloud-APIs) ein. Für deren Verfügbarkeit, Änderungen oder Lizenzbedingungen wird keine Haftung übernommen.

---

## Links

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/thomoart)
