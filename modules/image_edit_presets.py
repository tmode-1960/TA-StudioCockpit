"""thomo.ART StudioCockpit - Image Edit Presets Module

Provides separate persistent storage for reusable Image Edit prompts:
- Preset store: `data/image_edit_presets.json`
- Preview images: `data/image_edit_previews/<id>.webp` (max 512x512 px)
- HTTP endpoints under `/api/image_edit_presets/*`
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import threading
import time
import urllib.parse
import uuid
from typing import Any

try:
    from PIL import Image, ImageOps
except Exception:  # pragma: no cover
    Image = None
    ImageOps = None

DATA_ROOT = ""
_FILE_LOCK = threading.RLock()


def init_module(data_root: str) -> None:
    global DATA_ROOT
    DATA_ROOT = data_root
    os.makedirs(_previews_dir(), exist_ok=True)


def _data_dir() -> str:
    return os.path.join(DATA_ROOT or ".", "data")


def _store_path() -> str:
    return os.path.join(_data_dir(), "image_edit_presets.json")


def _previews_dir() -> str:
    return os.path.join(_data_dir(), "image_edit_previews")


def _safe_id(entry_id: str) -> str:
    s = str(entry_id or "").strip()
    if not s or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", s):
        return ""
    return s


def _preview_path(entry_id: str) -> str:
    sid = _safe_id(entry_id)
    if not sid:
        return ""
    return os.path.join(_previews_dir(), f"{sid}.webp")


def _read_json_safe(path: str, default: Any) -> Any:
    try:
        if not os.path.exists(path):
            return default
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


def _attach_preview_meta(entry: dict[str, Any]) -> dict[str, Any]:
    out = dict(entry)
    eid = str(out.get("id") or "")
    p = _preview_path(eid)
    if p and os.path.exists(p):
        try:
            mtime = int(os.path.getmtime(p))
        except Exception:
            mtime = 0
        out["has_preview"] = True
        out["preview_url"] = f"/api/image_edit_presets/preview/{urllib.parse.quote(eid, safe='')}?v={mtime}"
    else:
        out["has_preview"] = False
        out["preview_url"] = ""
    return out


def _normalize_entry(raw: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    prompt = str(raw.get("prompt") or "").strip()
    if not prompt:
        return None
    negative = str(raw.get("negative") or raw.get("neg_prompt") or "").strip()
    title = str(raw.get("title") or raw.get("name") or "").strip()
    if not title:
        title = (prompt[:44].rstrip(" ,.;:") + "...") if len(prompt) > 44 else prompt
    tags_raw = raw.get("tags") or []
    if isinstance(tags_raw, str):
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
    elif isinstance(tags_raw, list):
        tags = [str(t).strip() for t in tags_raw if str(t).strip()]
    else:
        tags = []
    entry_id = _safe_id(str(raw.get("id") or "")) or f"ie_preset_{uuid.uuid4().hex[:10]}"
    return {
        "id": entry_id,
        "title": title,
        "prompt": prompt,
        "negative": negative,
        "tags": tags[:12],
        "created_at": int(raw.get("created_at") or time.time()),
        "updated_at": int(raw.get("updated_at") or raw.get("created_at") or time.time()),
    }


def _load_store() -> dict[str, Any]:
    with _FILE_LOCK:
        raw = _read_json_safe(_store_path(), {"presets": [], "favorites": []})
        if isinstance(raw, list):
            return {"presets": raw, "favorites": []}
        if not isinstance(raw, dict):
            return {"presets": [], "favorites": []}
        return {
            "presets": raw.get("presets") if isinstance(raw.get("presets"), list) else [],
            "favorites": raw.get("favorites") if isinstance(raw.get("favorites"), list) else [],
        }


def _save_store(store: dict[str, Any]) -> None:
    with _FILE_LOCK:
        _write_json_atomic(_store_path(), store)


def load_all_presets() -> dict[str, Any]:
    store = _load_store()
    fav_set = {str(fid) for fid in (store.get("favorites") or []) if fid}
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in store.get("presets") or []:
        norm = _normalize_entry(raw)
        if not norm or norm["id"] in seen:
            continue
        seen.add(norm["id"])
        norm["is_favorite"] = norm["id"] in fav_set
        items.append(_attach_preview_meta(norm))
    return {
        "presets": items,
        "favorites": list(fav_set),
        "count": len(items),
    }


def handle_get(handler: Any, path: str, parsed: urllib.parse.ParseResult) -> bool:
    if path == "/api/image_edit_presets/list":
        handler.send_json(load_all_presets())
        return True

    if path.startswith("/api/image_edit_presets/preview/"):
        raw_id = urllib.parse.unquote(path[len("/api/image_edit_presets/preview/"):]).strip()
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

    if path == "/api/image_edit_presets/export":
        store = _load_store()
        exported: list[dict[str, Any]] = []
        for raw in store.get("presets") or []:
            norm = _normalize_entry(raw)
            if not norm:
                continue
            item = dict(norm)
            p = _preview_path(item["id"])
            if p and os.path.exists(p):
                try:
                    with open(p, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode("ascii")
                    item["preview_base64"] = f"data:image/webp;base64,{b64}"
                except Exception:
                    pass
            exported.append(item)
        payload: dict[str, Any] = {"version": 1, "presets": exported}
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Content-Disposition", 'attachment; filename="ta_image_edit_presets_export.json"')
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)
        return True

    return False


def handle_post(handler: Any, path: str, parsed: urllib.parse.ParseResult, post_body: bytes | None) -> bool:
    if not path.startswith("/api/image_edit_presets/"):
        return False

    try:
        payload = json.loads(post_body.decode("utf-8")) if post_body else {}
        if not isinstance(payload, dict):
            payload = {}
    except Exception:
        handler.send_json({"error": "Ungültiges JSON."}, status=400)
        return True

    if path == "/api/image_edit_presets/save":
        prompt = str(payload.get("prompt") or "").strip()
        if not prompt:
            handler.send_json({"error": "Edit-Prompt darf nicht leer sein."}, status=400)
            return True
        req_id = _safe_id(str(payload.get("id") or ""))
        now = int(time.time())
        entry = _normalize_entry({
            "id": req_id or f"ie_preset_{uuid.uuid4().hex[:10]}",
            "title": payload.get("title") or "",
            "prompt": prompt,
            "negative": payload.get("negative") or payload.get("neg_prompt") or "",
            "tags": payload.get("tags") or [],
            "created_at": now,
            "updated_at": now,
        })
        if not entry:
            handler.send_json({"error": "Ungültiger Preset-Eintrag."}, status=400)
            return True

        with _FILE_LOCK:
            store = _load_store()
            presets = list(store.get("presets") or [])
            replaced = False
            if req_id:
                for idx, ex in enumerate(presets):
                    if isinstance(ex, dict) and ex.get("id") == req_id:
                        entry["created_at"] = int(ex.get("created_at") or entry["created_at"])
                        presets[idx] = entry
                        replaced = True
                        break
            if not replaced:
                presets.insert(0, entry)
            store["presets"] = presets
            _save_store(store)

        if payload.get("remove_preview"):
            _delete_preview_file(entry["id"])
        elif payload.get("image_data"):
            raw_bytes = _decode_image_data(str(payload.get("image_data") or ""))
            if raw_bytes:
                _save_preview_bytes(entry["id"], raw_bytes)

        fav_set = {str(fid) for fid in (store.get("favorites") or []) if fid}
        out = _attach_preview_meta(entry)
        out["is_favorite"] = out["id"] in fav_set
        handler.send_json({"ok": True, "entry": out})
        return True

    if path == "/api/image_edit_presets/delete":
        entry_id = _safe_id(str(payload.get("id") or ""))
        if not entry_id:
            handler.send_json({"error": "ID fehlt oder ungültig."}, status=400)
            return True
        with _FILE_LOCK:
            store = _load_store()
            before = len(store.get("presets") or [])
            store["presets"] = [
                p for p in (store.get("presets") or [])
                if not (isinstance(p, dict) and p.get("id") == entry_id)
            ]
            store["favorites"] = [fid for fid in (store.get("favorites") or []) if fid != entry_id]
            _save_store(store)
        _delete_preview_file(entry_id)
        handler.send_json({"ok": True, "deleted": before - len(store["presets"])})
        return True

    if path == "/api/image_edit_presets/favorite":
        entry_id = _safe_id(str(payload.get("id") or ""))
        if not entry_id:
            handler.send_json({"error": "ID fehlt oder ungültig."}, status=400)
            return True
        with _FILE_LOCK:
            store = _load_store()
            favs = list(store.get("favorites") or [])
            if entry_id in favs:
                favs = [f for f in favs if f != entry_id]
                is_fav = False
            else:
                favs.append(entry_id)
                is_fav = True
            store["favorites"] = favs
            _save_store(store)
        handler.send_json({"ok": True, "id": entry_id, "is_favorite": is_fav})
        return True

    if path == "/api/image_edit_presets/preview":
        entry_id = _safe_id(str(payload.get("id") or ""))
        if not entry_id:
            handler.send_json({"error": "Ungültige Preset-ID."}, status=400)
            return True
        raw_bytes = _decode_image_data(str(payload.get("image_data") or ""))
        if not raw_bytes:
            handler.send_json({"error": "Ungültige oder zu große Bilddaten (max. 12 MB)."}, status=400)
            return True
        if not _save_preview_bytes(entry_id, raw_bytes):
            handler.send_json({"error": "Vorschau konnte nicht gespeichert werden."}, status=500)
            return True
        meta = _attach_preview_meta({"id": entry_id})
        handler.send_json({
            "ok": True,
            "id": entry_id,
            "has_preview": meta["has_preview"],
            "preview_url": meta["preview_url"],
        })
        return True

    if path == "/api/image_edit_presets/preview/delete":
        entry_id = _safe_id(str(payload.get("id") or ""))
        if not entry_id:
            handler.send_json({"error": "Ungültige Preset-ID."}, status=400)
            return True
        deleted = _delete_preview_file(entry_id)
        handler.send_json({"ok": True, "id": entry_id, "deleted": deleted})
        return True

    if path == "/api/image_edit_presets/import":
        content = str(payload.get("content") or "").strip()
        if not content:
            handler.send_json({"error": "Kein Inhalt zum Importieren."}, status=400)
            return True
        try:
            raw_json = json.loads(content)
        except Exception as exc:
            handler.send_json({"error": f"JSON-Parse-Fehler: {exc}"}, status=400)
            return True

        if isinstance(raw_json, dict):
            items = raw_json.get("presets") if isinstance(raw_json.get("presets"), list) else []
        elif isinstance(raw_json, list):
            items = raw_json
        else:
            items = []

        if not items:
            handler.send_json({"error": "Keine gültigen Presets im JSON gefunden."}, status=400)
            return True

        imported = 0
        skipped = 0
        previews_saved = 0
        pending_previews: list[tuple[str, bytes]] = []

        with _FILE_LOCK:
            store = _load_store()
            presets = list(store.get("presets") or [])
            existing_ids = {str(p.get("id") or "") for p in presets if isinstance(p, dict)}
            existing_keys: dict[tuple[str, str], str] = {}
            for p in presets:
                if not isinstance(p, dict):
                    continue
                k = (str(p.get("title") or "").strip().lower(), str(p.get("prompt") or "").strip().lower())
                existing_keys[k] = str(p.get("id") or "")

            now = int(time.time())
            for raw_item in items:
                if not isinstance(raw_item, dict):
                    skipped += 1
                    continue
                norm = _normalize_entry(raw_item)
                if not norm:
                    skipped += 1
                    continue
                key = (norm["title"].strip().lower(), norm["prompt"].strip().lower())
                raw_preview = str(raw_item.get("preview_base64") or raw_item.get("image_data") or "").strip()
                if key in existing_keys:
                    skipped += 1
                    ex_id = existing_keys[key]
                    if raw_preview and ex_id and not os.path.exists(_preview_path(ex_id)):
                        raw_bytes = _decode_image_data(raw_preview)
                        if raw_bytes:
                            pending_previews.append((ex_id, raw_bytes))
                    continue

                if norm["id"] in existing_ids:
                    norm["id"] = f"ie_preset_{uuid.uuid4().hex[:10]}"
                norm["created_at"] = int(raw_item.get("created_at") or now)
                norm["updated_at"] = int(raw_item.get("updated_at") or now)
                presets.insert(0, norm)
                existing_ids.add(norm["id"])
                existing_keys[key] = norm["id"]
                imported += 1
                if raw_preview:
                    raw_bytes = _decode_image_data(raw_preview)
                    if raw_bytes:
                        pending_previews.append((norm["id"], raw_bytes))

            store["presets"] = presets
            _save_store(store)

        for eid, raw_bytes in pending_previews:
            if _save_preview_bytes(eid, raw_bytes):
                previews_saved += 1

        handler.send_json({
            "ok": True,
            "imported": imported,
            "skipped": skipped,
            "previews": previews_saved,
        })
        return True

    return False
