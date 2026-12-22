"""thomo.ART StudioCockpit - Style Library & Random Style Generator Module

Provides:
- Curated built-in Fooocus style library (`data/styles_builtin.json`, GPL-3.0)
- Persistent user styles & favorites (`data/user_styles.json`)
- Auto-loaded custom JSON style packs (`data/style_packs/*.json`)
- Import (Fooocus/SDXL JSON, A1111 styles.csv, TXT) & Export (JSON) under `/api/styles/*`
"""

from __future__ import annotations

import base64
import csv
import glob
import io
import json
import os
import random
import re
import threading
import time
import urllib.parse
import uuid
from typing import Any, Callable

try:
    from PIL import Image, ImageOps
except Exception:  # pragma: no cover
    Image = None
    ImageOps = None

DATA_ROOT = ""
BUNDLE_DIR = ""
_LLM_CALL_FN: Callable[..., tuple[str | None, str]] | None = None
_FILE_LOCK = threading.RLock()


def init_module(
    data_root: str,
    bundle_dir: str,
    llm_call_fn: Callable[..., tuple[str | None, str]] | None = None,
) -> None:
    global DATA_ROOT, BUNDLE_DIR, _LLM_CALL_FN
    DATA_ROOT = data_root
    BUNDLE_DIR = bundle_dir
    _LLM_CALL_FN = llm_call_fn
    os.makedirs(_packs_dir(), exist_ok=True)
    os.makedirs(_previews_dir(), exist_ok=True)


def _data_dir() -> str:
    return os.path.join(DATA_ROOT or ".", "data")


def _packs_dir() -> str:
    return os.path.join(_data_dir(), "style_packs")


def _previews_dir() -> str:
    return os.path.join(_data_dir(), "style_previews")


def _safe_preview_id(entry_id: str) -> str:
    s = str(entry_id or "").strip()
    if not s or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", s):
        return ""
    return s


def _preview_path(entry_id: str) -> str:
    sid = _safe_preview_id(entry_id)
    if not sid:
        return ""
    return os.path.join(_previews_dir(), f"{sid}.webp")


def _decode_image_data(image_data: str) -> bytes | None:
    s = str(image_data or "").strip()
    if not s:
        return None
    if "," in s and s.lower().startswith("data:"):
        s = s.split(",", 1)[1].strip()
    try:
        raw = base64.b64decode(s, validate=False)
    except Exception:
        return None
    if not raw or len(raw) > 12 * 1024 * 1024:
        return None
    return raw


def _save_preview_bytes(entry_id: str, raw_bytes: bytes) -> bool:
    path = _preview_path(entry_id)
    if not path or not raw_bytes:
        return False
    os.makedirs(_previews_dir(), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        if Image is not None:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                if ImageOps is not None:
                    img = ImageOps.exif_transpose(img)
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
                img.thumbnail((512, 512), Image.Resampling.LANCZOS)
                img.save(tmp, format="WEBP", quality=84, method=4)
        else:
            with open(tmp, "wb") as f:
                f.write(raw_bytes)
        os.replace(tmp, path)
        return True
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass
        return False


def _delete_preview_file(entry_id: str) -> bool:
    path = _preview_path(entry_id)
    if not path or not os.path.exists(path):
        return False
    try:
        os.remove(path)
        return True
    except Exception:
        return False


def _attach_preview_meta(entry: dict) -> dict:
    p = _preview_path(entry.get("id", ""))
    if p and os.path.exists(p):
        try:
            mtime = int(os.path.getmtime(p))
        except Exception:
            mtime = 0
        entry["has_preview"] = True
        entry["preview_url"] = f"/api/styles/preview/{urllib.parse.quote(entry['id'])}?t={mtime}"
    else:
        entry["has_preview"] = False
        entry["preview_url"] = ""
    return entry


def _user_styles_path() -> str:
    return os.path.join(_data_dir(), "user_styles.json")


def _builtin_styles_path() -> str:
    p_bundle = os.path.join(BUNDLE_DIR or ".", "data", "styles_builtin.json")
    if os.path.exists(p_bundle):
        return p_bundle
    return os.path.join(_data_dir(), "styles_builtin.json")


def _read_json_safe(path: str, default: Any) -> Any:
    if not path or not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write_json_atomic(path: str, data: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _clean_style_text(raw: str) -> str:
    s = str(raw or "").replace("{prompt}", " ")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*,\s*", ", ", s)
    s = re.sub(r"(,\s*){2,}", ", ", s)
    return s.strip(" ,.")


def _normalize_entry(raw: dict, default_source: str = "user") -> dict | None:
    if not isinstance(raw, dict):
        return None
    additional = _clean_style_text(raw.get("additional") or raw.get("prompt") or raw.get("style") or "")
    if not additional:
        return None
    negative = str(raw.get("negative") or raw.get("negative_prompt") or "").strip()
    title = str(raw.get("title") or raw.get("name") or "").strip()
    if not title:
        title = (additional[:44].rstrip(" ,.;:") + "...") if len(additional) > 44 else additional
    category = str(raw.get("category") or "Custom Styles").strip() or "Custom Styles"
    tags_raw = raw.get("tags") or []
    if isinstance(tags_raw, str):
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
    elif isinstance(tags_raw, list):
        tags = [str(t).strip() for t in tags_raw if str(t).strip()]
    else:
        tags = []
    entry_id = str(raw.get("id") or "").strip() or f"{default_source}_{uuid.uuid4().hex[:10]}"
    return {
        "id": entry_id,
        "title": title,
        "category": category,
        "tags": tags[:12],
        "additional": additional,
        "negative": negative,
        "source": str(raw.get("source") or default_source),
        "created_at": raw.get("created_at") or 0,
    }


def _load_user_store() -> dict:
    with _FILE_LOCK:
        raw = _read_json_safe(_user_styles_path(), {"styles": [], "favorites": []})
        if isinstance(raw, list):
            return {"styles": raw, "favorites": []}
        if not isinstance(raw, dict):
            return {"styles": [], "favorites": []}
        styles = raw.get("styles") if isinstance(raw.get("styles"), list) else []
        favorites = raw.get("favorites") if isinstance(raw.get("favorites"), list) else []
        return {"styles": styles, "favorites": [str(x) for x in favorites if x]}


def _save_user_store(store: dict) -> None:
    with _FILE_LOCK:
        _write_json_atomic(_user_styles_path(), store)


def load_all_styles() -> dict:
    user_store = _load_user_store()
    fav_set = set(user_store.get("favorites") or [])

    entries: list[dict] = []
    seen_ids: set[str] = set()
    categories_set: list[str] = []

    def _add_cat(cat: str) -> None:
        if cat and cat not in categories_set:
            categories_set.append(cat)

    # 1. User styles first
    user_entries: list[dict] = []
    for raw in user_store.get("styles", []):
        e = _normalize_entry(raw, default_source="user")
        if e and e["id"] not in seen_ids:
            e["is_favorite"] = e["id"] in fav_set
            _attach_preview_meta(e)
            seen_ids.add(e["id"])
            _add_cat(e["category"])
            user_entries.append(e)
    user_entries.sort(key=lambda x: x.get("created_at") or 0, reverse=True)
    entries.extend(user_entries)

    # 2. Custom packs in data/style_packs/*.json (DATA_ROOT + BUNDLE_DIR)
    pack_files: list[str] = sorted(glob.glob(os.path.join(_packs_dir(), "*.json")))
    bundle_packs_dir = os.path.join(BUNDLE_DIR or ".", "data", "style_packs")
    if os.path.abspath(bundle_packs_dir) != os.path.abspath(_packs_dir()):
        pack_files.extend(sorted(glob.glob(os.path.join(bundle_packs_dir, "*.json"))))

    for pack_file in pack_files:
        pack_name = os.path.splitext(os.path.basename(pack_file))[0]
        pack_data = _read_json_safe(pack_file, [])
        pack_list = pack_data.get("styles", []) if isinstance(pack_data, dict) else (pack_data if isinstance(pack_data, list) else [])
        for raw in pack_list:
            e = _normalize_entry(raw, default_source=f"pack:{pack_name}")
            if e and e["id"] not in seen_ids:
                e["is_favorite"] = e["id"] in fav_set
                _attach_preview_meta(e)
                seen_ids.add(e["id"])
                _add_cat(e["category"])
                entries.append(e)

    # 3. Built-in Fooocus styles (GPL-3.0)
    builtin_data = _read_json_safe(_builtin_styles_path(), {})
    builtin_list = builtin_data.get("styles", []) if isinstance(builtin_data, dict) else []
    attribution = str(builtin_data.get("attribution") or "") if isinstance(builtin_data, dict) else ""
    for raw in builtin_list:
        e = _normalize_entry(raw, default_source="fooocus")
        if e and e["id"] not in seen_ids:
            e["is_favorite"] = e["id"] in fav_set
            _attach_preview_meta(e)
            seen_ids.add(e["id"])
            _add_cat(e["category"])
            entries.append(e)

    return {
        "styles": entries,
        "categories": categories_set,
        "favorites": sorted(fav_set),
        "total": len(entries),
        "attribution": attribution,
    }


def handle_get(handler: Any, path: str, parsed: urllib.parse.ParseResult) -> bool:
    if path == "/api/styles/list":
        handler.send_json(load_all_styles())
        return True

    if path == "/api/styles/random":
        qs = urllib.parse.parse_qs(parsed.query or "")
        category = (qs.get("category", [""])[0] or "").strip()
        data = load_all_styles()
        pool = data["styles"]
        if category == "favorites":
            pool = [s for s in pool if s.get("is_favorite")]
        elif category == "user":
            pool = [s for s in pool if s.get("source") == "user"]
        elif category and category not in ("all", "off"):
            pool = [s for s in pool if s.get("category") == category]
        if not pool:
            pool = data["styles"]
        if not pool:
            handler.send_json({"error": "Keine Styles verfügbar."}, status=404)
            return True
        handler.send_json(random.choice(pool))
        return True

    if path.startswith("/api/styles/preview/"):
        raw_id = urllib.parse.unquote(path[len("/api/styles/preview/"):]).strip()
        p = _preview_path(raw_id)
        if not p or not os.path.exists(p):
            handler.send_json({"error": "Vorschau nicht gefunden."}, status=404)
            return True
        try:
            with open(p, "rb") as f:
                body = f.read()
            handler.send_response(200)
            handler.send_header("Content-Type", "image/webp")
            handler.send_header("Cache-Control", "public, max-age=3600")
            handler.send_header("Content-Length", str(len(body)))
            handler.end_headers()
            handler.wfile.write(body)
        except Exception as exc:
            handler.send_json({"error": str(exc)}, status=500)
        return True

    if path == "/api/styles/export":
        store = _load_user_store()
        exported_styles = []
        user_ids: set[str] = set()
        for raw in store.get("styles", []):
            if not isinstance(raw, dict):
                continue
            item = dict(raw)
            sid = str(item.get("id") or "")
            if sid:
                user_ids.add(sid)
            p = _preview_path(sid)
            if p and os.path.exists(p):
                try:
                    with open(p, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode("ascii")
                    item["preview_base64"] = f"data:image/webp;base64,{b64}"
                except Exception:
                    pass
            exported_styles.append(item)

        # Include preview images attached to built-in / pack styles
        extra_previews: dict[str, str] = {}
        previews_dir = _previews_dir()
        if os.path.isdir(previews_dir):
            for fname in sorted(os.listdir(previews_dir)):
                if not fname.lower().endswith(".webp"):
                    continue
                sid = _safe_preview_id(os.path.splitext(fname)[0])
                if not sid or sid in user_ids:
                    continue
                fpath = os.path.join(previews_dir, fname)
                if not os.path.isfile(fpath):
                    continue
                try:
                    with open(fpath, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode("ascii")
                    extra_previews[sid] = f"data:image/webp;base64,{b64}"
                except Exception:
                    pass

        payload: dict[str, Any] = {"version": 2, "styles": exported_styles}
        if extra_previews:
            payload["style_previews"] = extra_previews
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Content-Disposition", 'attachment; filename="ta_styles_export.json"')
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)
        return True

    return False


def handle_post(handler: Any, path: str, parsed: urllib.parse.ParseResult, post_body: bytes | None) -> bool:
    if not path.startswith("/api/styles/"):
        return False

    try:
        payload = json.loads(post_body.decode("utf-8")) if post_body else {}
        if not isinstance(payload, dict):
            payload = {}
    except Exception:
        handler.send_json({"error": "Ungültiges JSON."}, status=400)
        return True

    if path == "/api/styles/save":
        additional = _clean_style_text(payload.get("additional") or "")
        if not additional:
            handler.send_json({"error": "Style / Additional Prompt darf nicht leer sein."}, status=400)
            return True
        entry_id = str(payload.get("id") or "").strip()
        store = _load_user_store()
        styles = list(store.get("styles") or [])
        entry = _normalize_entry({
            "id": entry_id or f"user_style_{uuid.uuid4().hex[:10]}",
            "title": payload.get("title") or "",
            "category": payload.get("category") or "Custom Styles",
            "tags": payload.get("tags") or [],
            "additional": additional,
            "negative": payload.get("negative") or "",
            "source": "user",
            "created_at": int(time.time()),
        }, default_source="user")

        replaced = False
        if entry_id:
            for idx, ex in enumerate(styles):
                if isinstance(ex, dict) and ex.get("id") == entry_id:
                    entry["created_at"] = ex.get("created_at") or entry["created_at"]
                    styles[idx] = entry
                    replaced = True
                    break
        if not replaced:
            styles.insert(0, entry)
        store["styles"] = styles
        _save_user_store(store)
        handler.send_json({"ok": True, "entry": entry})
        return True

    if path == "/api/styles/delete":
        entry_id = str(payload.get("id") or "").strip()
        if not entry_id:
            handler.send_json({"error": "ID fehlt."}, status=400)
            return True
        store = _load_user_store()
        before = len(store.get("styles") or [])
        store["styles"] = [s for s in (store.get("styles") or []) if not (isinstance(s, dict) and s.get("id") == entry_id)]
        store["favorites"] = [fid for fid in (store.get("favorites") or []) if fid != entry_id]
        _save_user_store(store)
        _delete_preview_file(entry_id)
        handler.send_json({"ok": True, "deleted": before - len(store["styles"])})
        return True

    if path == "/api/styles/preview":
        entry_id = _safe_preview_id(payload.get("id") or "")
        if not entry_id:
            handler.send_json({"error": "Ungültige Style-ID."}, status=400)
            return True
        raw_bytes = _decode_image_data(payload.get("image_data") or "")
        if not raw_bytes:
            handler.send_json({"error": "Ungültige oder zu große Bilddaten (max. 12 MB)."}, status=400)
            return True
        if not _save_preview_bytes(entry_id, raw_bytes):
            handler.send_json({"error": "Vorschau konnte nicht gespeichert werden."}, status=500)
            return True
        meta = _attach_preview_meta({"id": entry_id})
        handler.send_json({"ok": True, "id": entry_id, "has_preview": meta["has_preview"], "preview_url": meta["preview_url"]})
        return True

    if path == "/api/styles/preview/delete":
        entry_id = _safe_preview_id(payload.get("id") or "")
        if not entry_id:
            handler.send_json({"error": "Ungültige Style-ID."}, status=400)
            return True
        deleted = _delete_preview_file(entry_id)
        handler.send_json({"ok": True, "id": entry_id, "deleted": deleted})
        return True

    if path == "/api/styles/favorite":
        entry_id = str(payload.get("id") or "").strip()
        if not entry_id:
            handler.send_json({"error": "ID fehlt."}, status=400)
            return True
        store = _load_user_store()
        favs = list(store.get("favorites") or [])
        if entry_id in favs:
            favs = [f for f in favs if f != entry_id]
            is_fav = False
        else:
            favs.append(entry_id)
            is_fav = True
        store["favorites"] = favs
        _save_user_store(store)
        handler.send_json({"ok": True, "id": entry_id, "is_favorite": is_fav})
        return True

    if path == "/api/styles/import":
        fmt = str(payload.get("format") or "auto").strip().lower()
        content = str(payload.get("content") or "")
        default_cat = str(payload.get("category") or "Custom Styles").strip() or "Custom Styles"
        if not content.strip():
            handler.send_json({"error": "Kein Inhalt zum Importieren."}, status=400)
            return True

        if fmt == "auto":
            stripped = content.lstrip()
            if stripped.startswith("[") or stripped.startswith("{"):
                fmt = "json"
            elif "," in stripped.splitlines()[0] and any(k in stripped.splitlines()[0].lower() for k in ("name", "prompt", "style")):
                fmt = "csv"
            else:
                fmt = "txt"

        parsed_rows: list[dict] = []
        imported_extra_previews: dict[str, str] = {}
        if fmt == "json":
            try:
                raw_json = json.loads(content)
                if isinstance(raw_json, dict) and isinstance(raw_json.get("style_previews"), dict):
                    imported_extra_previews = {
                        str(k): str(v) for k, v in raw_json["style_previews"].items()
                        if isinstance(k, str) and isinstance(v, str)
                    }
                items = raw_json.get("styles", []) if isinstance(raw_json, dict) else (raw_json if isinstance(raw_json, list) else [])
                for item in items:
                    if isinstance(item, str):
                        parsed_rows.append({"additional": item, "category": default_cat})
                    elif isinstance(item, dict):
                        if not item.get("category"):
                            item["category"] = default_cat
                        parsed_rows.append(item)
            except Exception as exc:
                handler.send_json({"error": f"JSON-Parse-Fehler: {exc}"}, status=400)
                return True
        elif fmt == "csv":
            try:
                reader = csv.DictReader(io.StringIO(content))
                for row in reader:
                    low = {str(k).strip().lower(): (v or "").strip() for k, v in row.items() if k}
                    add = low.get("additional") or low.get("prompt") or low.get("style") or ""
                    if not add:
                        continue
                    parsed_rows.append({
                        "title": low.get("title") or low.get("name") or "",
                        "category": low.get("category") or default_cat,
                        "additional": add,
                        "negative": low.get("negative") or low.get("negative_prompt") or "",
                    })
            except Exception as exc:
                handler.send_json({"error": f"CSV-Parse-Fehler: {exc}"}, status=400)
                return True
        else:
            for line in content.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parsed_rows.append({"additional": line, "category": default_cat})

        existing_all = load_all_styles()["styles"]
        existing_by_text: dict[str, str] = {}
        for s in existing_all:
            k = s["additional"].strip().lower()
            if k not in existing_by_text:
                existing_by_text[k] = s["id"]

        store = _load_user_store()
        user_styles = list(store.get("styles") or [])
        added = 0
        skipped = 0
        previews_restored = 0
        now_ts = int(time.time())

        for row in parsed_rows:
            norm = _normalize_entry(row, default_source="user")
            if not norm:
                continue
            key = norm["additional"].strip().lower()
            preview_b64 = row.get("preview_base64") or row.get("preview") or ""
            has_preview_b64 = isinstance(preview_b64, str) and bool(preview_b64.strip())
            if key in existing_by_text:
                if has_preview_b64:
                    raw_img = _decode_image_data(preview_b64)
                    if raw_img and _save_preview_bytes(existing_by_text[key], raw_img):
                        previews_restored += 1
                skipped += 1
                continue
            norm["id"] = f"user_style_{uuid.uuid4().hex[:10]}"
            norm["created_at"] = now_ts
            existing_by_text[key] = norm["id"]
            if has_preview_b64:
                raw_img = _decode_image_data(preview_b64)
                if raw_img and _save_preview_bytes(norm["id"], raw_img):
                    previews_restored += 1
            user_styles.insert(0, norm)
            added += 1

        for raw_id, b64_val in imported_extra_previews.items():
            sid = _safe_preview_id(raw_id)
            if not sid:
                continue
            raw_img = _decode_image_data(b64_val)
            if raw_img and _save_preview_bytes(sid, raw_img):
                previews_restored += 1

        store["styles"] = user_styles
        _save_user_store(store)
        handler.send_json({
            "ok": True,
            "added": added,
            "skipped": skipped,
            "previews_restored": previews_restored,
            "format": fmt,
        })
        return True

    if path == "/api/styles/recommend":
        prompt_text = str(payload.get("prompt") or "").strip()
        if not prompt_text:
            handler.send_json({"ok": False, "error": "Bitte zuerst ein Motiv / Positive Prompt eingeben."}, status=400)
            return True
        selected_model = str(payload.get("selected_model") or "").strip()
        handler.send_json(recommend_styles(prompt_text, selected_model=selected_model))
        return True

    if path == "/api/styles/mix":
        raw_styles = payload.get("styles")
        if not isinstance(raw_styles, list) or len(raw_styles) < 2:
            handler.send_json({"ok": False, "error": "Bitte mindestens 2 Styles zum Mixen auswählen."}, status=400)
            return True
        prompt_text = str(payload.get("prompt") or "").strip()
        selected_model = str(payload.get("selected_model") or "").strip()
        handler.send_json(mix_styles(raw_styles[:4], prompt_text=prompt_text, selected_model=selected_model))
        return True

    return False


_STYLE_STOPWORDS = frozenset({
    # English & German function words
    "the", "and", "with", "for", "from", "that", "this", "into", "onto", "against",
    "above", "below", "her", "his", "she", "they", "their", "are", "was", "were",
    "has", "have", "had", "very", "more", "some", "most", "also", "just", "only",
    "like", "such", "over", "under", "around", "between", "through", "across",
    "without", "while", "where", "when", "which", "what", "not", "but", "out",
    "der", "die", "das", "und", "mit", "für", "von", "aus", "ein", "eine",
    "einer", "einem", "einen", "auf", "bei", "nach", "über", "unter", "vor",
    "hinter", "neben", "zwischen", "durch", "ohne", "gegen", "bis", "zum", "zur",
    "vom", "ins", "ans", "sehr",
    # Generic prompt / style filler words that match almost every style description
    "background", "style", "art", "image", "illustration", "detailed", "ultra",
    "hyper", "high", "quality", "resolution", "color", "colors", "light", "lights",
    "lighting", "dark", "bright", "soft", "dramatic", "cinematic", "scene", "shot",
    "view", "portrait", "character", "subject", "woman", "man", "girl", "boy",
    "person", "young", "long", "short", "eyes", "hair", "white", "black", "blue",
    "red", "green", "yellow", "orange", "purple", "pink", "gold", "silver",
    "glowing", "luminous", "vibrant", "intricate", "patterns", "pattern", "line",
    "lines", "textures", "texture", "rendering", "effect", "effects", "mood",
    "atmosphere", "composition", "frame", "framing", "aesthetic", "look", "theme",
    "elements", "wears", "wearing", "floating", "head", "bild", "stil",
    "hintergrund", "licht", "dunkel", "hell", "farben", "farbe",
})


def _tokenize_words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zA-Z0-9]{3,}", (text or "").lower())]


def _score_styles_by_keywords(prompt_text: str, all_styles: list[dict[str, Any]]) -> list[tuple[int, int, dict[str, Any]]]:
    """Score styles by whole-word keyword overlap, prioritizing title/category over long descriptions."""
    raw_words = _tokenize_words(prompt_text)
    words = {w for w in raw_words if w not in _STYLE_STOPWORDS}
    if not words:
        words = set(raw_words)
    if not words:
        return []

    scored: list[tuple[int, int, dict[str, Any]]] = []
    for s in all_styles:
        title_words = set(_tokenize_words(str(s.get("title") or "")))
        cat_words = set(_tokenize_words(str(s.get("category") or "")))
        tag_words = set(_tokenize_words(" ".join(s.get("tags") or [])))
        add_words = set(_tokenize_words(str(s.get("additional") or "")))

        title_hits = len(words & title_words)
        cat_hits = len(words & (cat_words | tag_words))
        add_hits = min(len(words & add_words), 4)  # Cap description hits so long styles don't dominate

        score = title_hits * 6 + cat_hits * 4 + add_hits
        if score > 0:
            # Secondary sort key favors title/category hits over pure description hits
            scored.append((score, title_hits + cat_hits, s))

    scored.sort(key=lambda x: (x[0], x[1], -len(str(x[2].get("additional") or ""))), reverse=True)
    return scored


def _build_candidate_catalog(
    all_styles: list[dict[str, Any]],
    scored: list[tuple[int, int, dict[str, Any]]],
    max_candidates: int = 90,
) -> list[dict[str, Any]]:
    """Select a compact, diverse subset of styles so the prompt fits comfortably in local LLM context windows."""
    candidates: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for _, _, s in scored[:60]:
        sid = s.get("id")
        if sid and sid not in seen_ids:
            seen_ids.add(sid)
            candidates.append(s)

    # Round-robin across categories for diversity up to max_candidates
    by_cat: dict[str, list[dict[str, Any]]] = {}
    for s in all_styles:
        sid = s.get("id")
        if sid and sid not in seen_ids:
            cat = str(s.get("category") or "Other")
            by_cat.setdefault(cat, []).append(s)

    cat_queues = list(by_cat.values())
    idx = 0
    while len(candidates) < max_candidates and cat_queues:
        next_queues: list[list[dict[str, Any]]] = []
        for q in cat_queues:
            if idx < len(q) and len(candidates) < max_candidates:
                s = q[idx]
                sid = s.get("id")
                if sid and sid not in seen_ids:
                    seen_ids.add(sid)
                    candidates.append(s)
                if idx + 1 < len(q):
                    next_queues.append(q)
        cat_queues = next_queues
        idx += 1

    return candidates


def recommend_styles(prompt_text: str, selected_model: str = "", limit: int = 3) -> dict[str, Any]:
    """Recommend top N matching styles from the loaded style catalog using the configured LLM (with keyword fallback)."""
    all_styles = load_all_styles().get("styles") or []
    if not all_styles:
        return {"ok": False, "error": "Keine Styles geladen."}

    by_id = {s["id"]: s for s in all_styles if s.get("id")}
    by_id_lower = {s["id"].lower(): s for s in all_styles if s.get("id")}
    by_title_lower = {str(s.get("title") or "").strip().lower(): s for s in all_styles if s.get("title")}

    scored = _score_styles_by_keywords(prompt_text, all_styles)
    candidates = _build_candidate_catalog(all_styles, scored, max_candidates=90)
    catalog_lines = "\n".join(
        f"{s['id']} | {s.get('category', '')} | {s.get('title', '')}"
        for s in candidates
    )

    fallback_reason = "no_llm"
    tried_model = ""

    if callable(_LLM_CALL_FN):
        system_msg = (
            "/no_think\n"
            "You recommend visual styles from a style catalog to match a user's image prompt. "
            "Pick 3 distinct, complementary styles from the catalog. "
            'Return ONLY valid JSON: {"picks":[{"id":"exact_style_id","reason":"short 1-sentence reason"}]}.'
        )
        user_msg = (
            f"Image prompt:\n{prompt_text}\n\n"
            f"Available styles (id | category | title):\n{catalog_lines}\n\n"
            "Choose 3 exact style IDs from the list above."
        )
        raw_reply, used_model = _LLM_CALL_FN(
            system_msg,
            user_msg,
            selected_model=selected_model,
            temperature=0.35,
            max_tokens=500,
        )
        tried_model = used_model or ""
        if raw_reply:
            fallback_reason = "bad_response"
            cleaned = re.sub(r"<think>[\s\S]*?</think>", "", raw_reply, flags=re.IGNORECASE).strip()
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
            m = re.search(r"\{[\s\S]*\}", cleaned)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                    picks_out: list[dict[str, Any]] = []
                    seen_ids: set[str] = set()
                    for item in (parsed.get("picks") or []):
                        if not isinstance(item, dict):
                            continue
                        raw_id = str(item.get("id") or "").strip()
                        matched = (
                            by_id.get(raw_id)
                            or by_id_lower.get(raw_id.lower())
                            or by_title_lower.get(raw_id.lower())
                        )
                        if matched and matched["id"] not in seen_ids:
                            seen_ids.add(matched["id"])
                            picks_out.append({**matched, "reason": str(item.get("reason") or "").strip()})
                        if len(picks_out) >= limit:
                            break
                    if picks_out:
                        return {"ok": True, "picks": picks_out, "model": used_model, "fallback": False}
                except Exception:
                    pass

    picks = [{**s, "reason": "Keyword-Treffer (Fallback)"} for _, _, s in scored[:limit]]
    if len(picks) < limit:
        pool = [s for s in all_styles if s["id"] not in {p["id"] for p in picks}]
        for s in random.sample(pool, min(limit - len(picks), len(pool))):
            picks.append({**s, "reason": "Zufallsvorschlag (Fallback)"})
    return {
        "ok": True,
        "picks": picks,
        "model": "Offline-Fallback",
        "fallback": True,
        "fallback_reason": fallback_reason,
        "tried_model": tried_model,
    }


def _merge_negative_prompts(negatives: list[str]) -> str:
    """Merge comma-separated negative prompts while preserving order and removing duplicates."""
    seen: set[str] = set()
    tokens: list[str] = []
    for neg in negatives:
        for part in str(neg or "").split(","):
            tok = part.strip()
            if not tok:
                continue
            key = tok.lower()
            if key not in seen:
                seen.add(key)
                tokens.append(tok)
    return ", ".join(tokens)


def _format_style_weight(weight: float) -> str:
    """Format a style weight up to 2 decimal places without trailing zeros."""
    return f"{round(weight, 2):.2f}".rstrip("0").rstrip(".")


def _combine_styles_deterministic(items: list[dict[str, Any]]) -> str:
    """Combine multiple style texts deterministically with optional ComfyUI/A1111 weight syntax."""
    parts: list[str] = []
    for item in items:
        add = _clean_style_text(str(item.get("additional") or ""))
        if not add:
            continue
        try:
            weight = float(item.get("weight", 1.0))
        except (TypeError, ValueError):
            weight = 1.0
        weight = max(0.1, min(2.0, weight))
        if abs(weight - 1.0) < 0.005:
            parts.append(add)
        else:
            parts.append(f"({add}:{_format_style_weight(weight)})")
    return ", ".join(parts)


def mix_styles(
    raw_styles: list[dict[str, Any]],
    prompt_text: str = "",
    selected_model: str = "",
) -> dict[str, Any]:
    """Blend 2-4 selected styles into a cohesive hybrid style prompt using the configured LLM (with deterministic fallback)."""
    all_styles = load_all_styles().get("styles") or []
    by_id = {s["id"]: s for s in all_styles if s.get("id")}

    resolved: list[dict[str, Any]] = []
    for item in raw_styles:
        if not isinstance(item, dict):
            continue
        sid = str(item.get("id") or "").strip()
        base = by_id.get(sid) if sid else None
        title = str(item.get("title") or (base.get("title") if base else "") or "Style").strip()
        additional = _clean_style_text(str(item.get("additional") or (base.get("additional") if base else "") or ""))
        negative = _clean_style_text(str(item.get("negative") or (base.get("negative") if base else "") or ""))
        try:
            weight = float(item.get("weight", 1.0))
        except (TypeError, ValueError):
            weight = 1.0
        weight = max(0.1, min(2.0, weight))
        if additional:
            resolved.append({
                "id": sid,
                "title": title,
                "additional": additional,
                "negative": negative,
                "weight": weight,
            })

    if len(resolved) < 2:
        return {"ok": False, "error": "Mindestens 2 gültige Styles mit Text erforderlich."}

    merged_neg = _merge_negative_prompts([s["negative"] for s in resolved if s.get("negative")])
    fallback_additional = _combine_styles_deterministic(resolved)
    fallback_reason = "no_llm"
    tried_model = ""

    if callable(_LLM_CALL_FN):
        style_blocks = "\n\n".join(
            f"- Style {idx + 1}: {s['title']} (weight: {_format_style_weight(s['weight'])})\n  Text: {s['additional']}"
            for idx, s in enumerate(resolved)
        )
        subject_ctx = f"\n\nMain subject context (for harmony only, do NOT include the subject in the output):\n{prompt_text}" if prompt_text else ""
        system_msg = (
            "/no_think\n"
            "You are an expert AI image prompt engineer. Blend the given visual styles into ONE cohesive, "
            "contradiction-free Additional Prompt style description. "
            "Respect each style's relative weight (higher weight = stronger influence, lower weight = subtle accent). "
            "Resolve direct contradictions (e.g. 'zero colors' vs 'vibrant neon colors') creatively and harmoniously "
            "instead of repeating conflicting rules. Keep the result concise (around 40-90 words), descriptive, "
            "ready to append to a main subject prompt. "
            'Return ONLY valid JSON: {"additional":"blended style prompt","summary":"short 1-sentence note on the blend"}.'
        )
        user_msg = f"Blend these {len(resolved)} styles:\n\n{style_blocks}{subject_ctx}"
        raw_reply, used_model = _LLM_CALL_FN(
            system_msg,
            user_msg,
            selected_model=selected_model,
            temperature=0.45,
            max_tokens=450,
        )
        tried_model = used_model or ""
        if raw_reply:
            fallback_reason = "bad_response"
            cleaned = re.sub(r"<think>[\s\S]*?</think>", "", raw_reply, flags=re.IGNORECASE).strip()
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
            m = re.search(r"\{[\s\S]*\}", cleaned)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                    blended = _clean_style_text(str(parsed.get("additional") or ""))
                    summary = str(parsed.get("summary") or "").strip()
                    if blended:
                        return {
                            "ok": True,
                            "additional": blended,
                            "negative": merged_neg,
                            "summary": summary,
                            "model": used_model,
                            "fallback": False,
                        }
                except Exception:
                    pass

    return {
        "ok": True,
        "additional": fallback_additional,
        "negative": merged_neg,
        "summary": "",
        "model": "Offline-Fallback",
        "fallback": True,
        "fallback_reason": fallback_reason,
        "tried_model": tried_model,
    }
