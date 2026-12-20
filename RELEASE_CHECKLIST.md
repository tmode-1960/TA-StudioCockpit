# Release-Checkliste (Smoke-Test) — tA-Studio-Cockpit

Kurzer 2–5-Minuten-Check vor jedem Release, um Regressionen in bestehenden Modulen zu vermeiden.

**Release:** `v____` · **Datum:** `____-__-__` · **Tester:** `________`

---

## 1. Build & Sauberes Archiv
- [ ] Bestehende Tests laufen durch: `python -m unittest discover -s tests`
- [ ] `build_dist.bat` läuft ohne Fehler durch (`dist\tA-Studio-Cockpit_v*_win64.zip` + `.sha256` erzeugt)
- [ ] Im Release-ZIP liegt **keine** persönliche `data\config.json` und kein WebView-Cache — nur `data\config.example.json`
- [ ] Versionsnummer in `version.txt`, App-Titel und Release-ZIP stimmt überein

## 2. Start & Grundfunktionen
- [ ] App startet sauber aus `dist\tA-Studio-Cockpit\StudioCockpit.exe` ohne Konsolen-/Trace-Fehler
- [ ] ComfyUI-Verbindung und Statusanzeige funktionieren (Port `8095` lokal erreichbar)
- [ ] Alle 6 Module lassen sich ohne JS-Fehler in der UI öffnen:
  - Image Studio · Image Edit · Gallery · DiscordGIF · VideoMaker · MusicMaker
- [ ] Update-Prüfung (`updater`) bricht nicht ab (auch ohne Netzwerk sauberer Fallback)

## 3. API-Keys & Einstellungen
- [ ] Bestehende `data\config.json` bleibt beim Update erhalten und wird nicht überschrieben
- [ ] Cloud-LLM-API-Keys (Gemini, OpenAI, OpenRouter, Groq — Windows DPAPI) werden nach Neustart korrekt geladen und gespeichert
- [ ] Lokale LLM-Endpunkte (LM Studio / Ollama) und Modellpfade bleiben erhalten
- [ ] Bei leerer/neuer `config.json` startet die App sauber ohne Absturz (Fallback auf Defaults)

## 4. Kernfunktionen & Export je Modul
- [ ] **Image Studio:** 1 Bild generieren → Anzeige im Viewer → Export (PNG & Civitai-Export mit Metadaten)
- [ ] **Image Edit:** Basisbild + Edit-Anweisung testen → Ergebnis sichtbar & *Show in Folder* öffnet Ausgabeordner
- [ ] **Gallery:** Ordner-Index lädt Thumbnails, Lightbox zeigt Metadaten, *Parameter laden* springt zurück ins Image Studio
- [ ] **DiscordGIF:** Lokale GIF-Liste lädt, *An DiscordGIF senden* aus Gallery/Image Studio funktioniert, Quick-Paste (`Alt+G`) klappt
- [ ] **VideoMaker:** Tab-Wechsel & Pre-Flight-Check in *Models* ok, 1 kurzer Clip / Stitcher-Export erzeugt abspielbare Datei
- [ ] **MusicMaker:** *Lyrics & Sheet*, *Player*, *History* & *Models & Status* laden; Export von Audio, Cover & `.srt` in *Results* funktioniert

## 5. Modul-Übergaben
- [ ] Image Studio / Gallery → *An DiscordGIF senden*
- [ ] Image Studio / Gallery → *An VideoMaker senden*
- [ ] Antigravity-Skills (`antigravity\skills\`) im Release-ZIP aktuell (falls API geändert)

---

### Notizen / Bekannte Einschränkungen
- 
