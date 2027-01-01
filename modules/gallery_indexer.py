"""Gallery Indexer, Multi-Root Manager, Video Support & File Operations for thomo.ART StudioCockpit.

Adapted from HammelArt Gallery's zero-pollution incremental os.scandir indexer:
- Never writes cache or thumbnail files into the user's media folders.
- Stores index, favorites, mounted roots, and JPEG thumbnails under data/gallery_cache/.
- Supports images (.png, .jpg, .jpeg, .webp) and videos (.mp4, .webm, .mov, via ffmpeg thumbnails + Range streaming).
"""

from __future__ import annotations

import hashlib
import io
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from PIL import Image, ImageOps

SUPPORTED_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif")
SUPPORTED_VIDEO_EXTS = (".mp4", ".webm", ".mov")
SUPPORTED_AUDIO_EXTS = (".mp3", ".flac", ".wav", ".ogg", ".opus", ".m4a")
SUPPORTED_EXTS = SUPPORTED_IMAGE_EXTS + SUPPORTED_VIDEO_EXTS + SUPPORTED_AUDIO_EXTS

_DATA_ROOT = ""
_GET_OUTPUT_DIR: Optional[Callable[[], str]] = None
_EXTRACT_META: Optional[Callable[[str], dict]] = None
_GET_CONFIG: Optional[Callable[[], dict]] = None
_INDEXER_LOCK = threading.Lock()
_NO_WINDOW_FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
_INDEXERS: Dict[str, "GalleryIndexer"] = {}


def init_module(
    data_root: str,
    get_output_dir_fn: Callable[[], str],
    extract_meta_fn: Callable[[str], dict],
    get_config_fn: Optional[Callable[[], dict]] = None,
) -> None:
    global _DATA_ROOT, _GET_OUTPUT_DIR, _EXTRACT_META, _GET_CONFIG
    _DATA_ROOT = os.path.abspath(data_root)
    _GET_OUTPUT_DIR = get_output_dir_fn
    _EXTRACT_META = extract_meta_fn
    _GET_CONFIG = get_config_fn


def _find_font_file(font_name: str) -> Optional[str]:
    """Locate a TrueType/OpenType font file across Comfyroll, app, and Windows font dirs."""
    fname = os.path.basename(str(font_name or "").strip())
    if not fname:
        return None
    search_dirs: List[str] = []

    if _GET_CONFIG is not None:
        try:
            cfg = _GET_CONFIG() or {}
            cmd = (cfg.get("comfy_launch_cmd") or "").strip()
            if cmd:
                if cmd.startswith('"'):
                    end_q = cmd.find('"', 1)
                    script_path = cmd[1:end_q] if end_q > 1 else cmd.strip('"')
                else:
                    script_path = cmd if os.path.exists(cmd) else cmd.split()[0]
                if script_path and os.path.exists(script_path):
                    base = script_path if os.path.isdir(script_path) else os.path.dirname(os.path.abspath(script_path))
                    for root in (base, os.path.join(base, "ComfyUI"), os.path.join(os.path.dirname(base), "ComfyUI")):
                        search_dirs.append(os.path.join(root, "custom_nodes", "ComfyUI_Comfyroll_CustomNodes", "fonts"))
        except Exception:
            pass

    if _GET_OUTPUT_DIR is not None:
        try:
            out_dir = _GET_OUTPUT_DIR()
            if out_dir:
                comfy_root = os.path.dirname(os.path.abspath(out_dir))
                search_dirs.append(os.path.join(comfy_root, "custom_nodes", "ComfyUI_Comfyroll_CustomNodes", "fonts"))
        except Exception:
            pass

    app_base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    search_dirs.extend([
        os.path.join(app_base, "web", "music", "fonts"),
        os.path.join(app_base, "fonts"),
        os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"),
    ])

    for d in search_dirs:
        candidate = os.path.join(d, fname)
        if os.path.isfile(candidate):
            return candidate
    return None


def _matches_boolean_query(hay: str, query: str) -> bool:
    """Evaluate a boolean search query with AND (space/comma), OR (| / OR), \"exact phrases\", and -exclusions."""
    q = (query or "").strip()
    if not q:
        return True
    # Split top-level OR branches on | or standalone OR (outside quotes)
    or_branches: List[str] = []
    cur: List[str] = []
    in_quotes = False
    i = 0
    n = len(q)
    while i < n:
        ch = q[i]
        if ch == '"':
            in_quotes = not in_quotes
            cur.append(ch)
            i += 1
        elif not in_quotes and ch == "|":
            or_branches.append("".join(cur))
            cur = []
            i += 1
        elif not in_quotes and q[i : i + 2] == "OR" and (i == 0 or q[i - 1].isspace()) and (i + 2 == n or q[i + 2].isspace()):
            or_branches.append("".join(cur))
            cur = []
            i += 2
        else:
            cur.append(ch)
            i += 1
    or_branches.append("".join(cur))

    for branch in or_branches:
        branch = branch.strip()
        if not branch:
            continue
        # Tokenize branch into terms (respecting quotes and -exclusions)
        tokens: List[str] = []
        tok: List[str] = []
        b_quotes = False
        for ch in branch:
            if ch == '"':
                b_quotes = not b_quotes
                tok.append(ch)
            elif not b_quotes and (ch.isspace() or ch == ","):
                if tok:
                    tokens.append("".join(tok))
                    tok = []
            else:
                tok.append(ch)
        if tok:
            tokens.append("".join(tok))

        if not tokens:
            continue
        branch_ok = True
        for t in tokens:
            if t.upper() == "AND":
                continue
            neg = False
            if t.startswith("-") and len(t) > 1:
                neg = True
                t = t[1:]
            if len(t) >= 2 and t.startswith('"') and t.endswith('"'):
                t = t[1:-1]
            t_low = t.lower().strip()
            if not t_low:
                continue
            found = t_low in hay
            if (neg and found) or (not neg and not found):
                branch_ok = False
                break
        if branch_ok:
            return True
    return False


def _tr(de: str, en: str) -> str:
    try:
        cfg = _GET_CONFIG() if _GET_CONFIG else {}
        lang = str((cfg or {}).get("language") or "de").strip().lower()
        return en if lang.startswith("en") else de
    except Exception:
        return de


def _roots_file() -> str:
    return os.path.join(_DATA_ROOT, "data", "gallery_roots.json")


def _load_mounted_roots() -> List[Dict[str, str]]:
    rf = _roots_file()
    if os.path.isfile(rf):
        try:
            with open(rf, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return [
                    {"id": str(r.get("id", "")), "name": str(r.get("name", "")), "path": str(r.get("path", ""))}
                    for r in data
                    if isinstance(r, dict) and r.get("id") and r.get("path")
                ]
        except Exception:
            pass
    return []


def _save_mounted_roots(roots: List[Dict[str, str]]) -> None:
    rf = _roots_file()
    os.makedirs(os.path.dirname(rf), exist_ok=True)
    tmp = f"{rf}.{uuid.uuid4().hex[:6]}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(roots, f, ensure_ascii=False, indent=2)
    os.replace(tmp, rf)


def get_all_roots() -> List[Dict[str, Any]]:
    roots: List[Dict[str, Any]] = []
    primary_dir = _GET_OUTPUT_DIR() if _GET_OUTPUT_DIR else ""
    if primary_dir:
        base_name = os.path.basename(primary_dir.rstrip(os.sep)) or primary_dir
        roots.append({
            "id": "primary",
            "name": _tr(f"ComfyUI-Ausgabe ({base_name})", f"ComfyUI Output ({base_name})"),
            "path": os.path.abspath(primary_dir),
            "primary": True,
            "exists": os.path.isdir(primary_dir),
        })
    mounted: List[Dict[str, Any]] = []
    for r in _load_mounted_roots():
        p = os.path.abspath(r["path"])
        mounted.append({
            "id": r["id"],
            "name": r["name"] or os.path.basename(p.rstrip(os.sep)) or p,
            "path": p,
            "primary": False,
            "exists": os.path.isdir(p),
        })
    mounted.sort(
        key=lambda item: [
            (0, int(part)) if part.isdigit() else (1, part.casefold())
            for part in re.split(r"(\d+)", str(item.get("name", "")))
        ]
    )
    roots.extend(mounted)
    return roots


def _get_indexer(root_id: str = "primary") -> Optional["GalleryIndexer"]:
    roots = get_all_roots()
    target = next((r for r in roots if r["id"] == root_id), None)
    if target is None and roots:
        target = roots[0]
    if target is None or not target.get("exists"):
        return None
    out_dir = target["path"]
    norm = os.path.normcase(os.path.abspath(out_dir))
    with _INDEXER_LOCK:
        idx = _INDEXERS.get(norm)
        if idx is None:
            cache_root = os.path.join(_DATA_ROOT, "data", "gallery_cache")
            idx = GalleryIndexer(out_dir, cache_root, root_id=target["id"])
            _INDEXERS[norm] = idx
        else:
            idx.root_id = target["id"]
        return idx


def _find_ffmpeg() -> Optional[str]:
    return shutil.which("ffmpeg")


class GalleryIndexer:
    def __init__(self, output_dir: str, cache_root: str, root_id: str = "primary") -> None:
        self.output_dir = os.path.abspath(output_dir)
        self.root_id = root_id
        dir_hash = hashlib.md5(self.output_dir.lower().encode("utf-8")).hexdigest()[:10]
        self.storage_dir = os.path.join(cache_root, f"workspace_{dir_hash}")
        self.thumb_dir = os.path.join(self.storage_dir, "thumbnails")
        self.index_file = os.path.join(self.storage_dir, "gallery_index.json")
        self.favorites_file = os.path.join(self.storage_dir, "favorites.json")
        self.purgatory_file = os.path.join(self.storage_dir, "purgatory.json")
        self.notes_file = os.path.join(self.storage_dir, "notes.json")
        self.custom_folders_file = os.path.join(self.storage_dir, "custom_folders.json")
        os.makedirs(self.thumb_dir, exist_ok=True)

        self._lock = threading.Lock()
        self._last_scan_ts = 0.0
        self._index: Dict[str, Dict[str, Any]] = self._load_json(self.index_file, {})
        self._favorites: Set[str] = set(self._load_json(self.favorites_file, []))
        self._purgatory: Set[str] = set(self._load_json(self.purgatory_file, []))
        raw_notes = self._load_json(self.notes_file, {})
        self._notes: Dict[str, str] = raw_notes if isinstance(raw_notes, dict) else {}
        raw_cf = self._load_json(self.custom_folders_file, [])
        self._custom_folders: Set[str] = set(raw_cf) if isinstance(raw_cf, list) else set()

    @staticmethod
    def _load_json(path: str, default: Any) -> Any:
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return default
        return default

    @staticmethod
    def _save_json(path: str, data: Any) -> None:
        tmp_path = f"{path}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp_path, path)
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

    def resolve_safe_path(self, rel_path: str) -> Optional[str]:
        clean = (rel_path or "").replace("\\", "/").lstrip("/")
        if not clean:
            return None
        base = os.path.realpath(os.path.abspath(self.output_dir))
        full = os.path.realpath(os.path.abspath(os.path.join(base, clean.replace("/", os.sep))))
        try:
            if os.path.commonpath([base, full]) != base:
                return None
        except ValueError:
            return None
        return full

    def resolve_safe_folder(self, rel_folder: str) -> Optional[str]:
        clean = (rel_folder or "").replace("\\", "/").strip("/")
        base = os.path.realpath(os.path.abspath(self.output_dir))
        if not clean:
            return base
        full = os.path.realpath(os.path.abspath(os.path.join(base, clean.replace("/", os.sep))))
        try:
            if os.path.commonpath([base, full]) != base:
                return None
        except ValueError:
            return None
        return full

    def _scan_fast(self) -> Tuple[List[Tuple[str, str, str, float, int]], Set[str]]:
        found: List[Tuple[str, str, str, float, int]] = []
        dirs_seen: Set[str] = set()

        excluded_names = {
            "__pycache__",
            "_obvpm",
            "ta_h3twopass",
            "ta_h3scenes",
            "ta_videomaker",
            "ta_lipsync",
            "h3-director-resume",
            "vrgdg_temp",
        }

        def _walk(curr: str, prefix: str) -> None:
            try:
                with os.scandir(curr) as it:
                    for entry in it:
                        name = entry.name
                        if name.startswith(".") or name.lower() in excluded_names:
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            sub = f"{prefix}/{name}" if prefix else name
                            dirs_seen.add(sub)
                            _walk(entry.path, sub)
                        elif entry.is_file(follow_symlinks=False):
                            if name.lower().endswith(SUPPORTED_EXTS):
                                try:
                                    st = entry.stat(follow_symlinks=False)
                                    rel = f"{prefix}/{name}" if prefix else name
                                    found.append((rel, prefix, entry.path, st.st_mtime, st.st_size))
                                except OSError:
                                    pass
            except OSError:
                pass

        _walk(self.output_dir, "")
        return found, dirs_seen

    def scan_and_index(self, force: bool = False) -> Set[str]:
        now = time.time()
        with self._lock:
            if not force and (now - self._last_scan_ts) < 2.5 and self._index:
                return set(getattr(self, "_last_dirs_seen", set()))
        scanned, dirs_seen = self._scan_fast()
        with self._lock:
            self._last_dirs_seen = set(dirs_seen)

        seen_keys: Set[str] = set()
        dirty = False

        with self._lock:
            for rel, folder, full_path, mtime, size in scanned:
                seen_keys.add(rel)
                existing = self._index.get(rel)
                if (
                    not force
                    and existing is not None
                    and abs(existing.get("mtime", 0) - mtime) < 0.01
                    and existing.get("size", 0) == size
                    and "media_type" in existing
                    and "has_workflow" in existing
                    and existing.get("meta_v") == 5
                ):
                    continue

                is_video = rel.lower().endswith(SUPPORTED_VIDEO_EXTS)
                is_audio = rel.lower().endswith(SUPPORTED_AUDIO_EXTS)
                media_type = "video" if is_video else ("audio" if is_audio else "image")
                w, h = 0, 0
                meta: dict = {}
                if not is_video and not is_audio:
                    try:
                        with Image.open(full_path) as im:
                            w, h = im.size
                    except Exception:
                        pass
                    meta = _EXTRACT_META(full_path) if _EXTRACT_META else {}

                ext = os.path.splitext(rel)[1].lstrip(".").lower()
                self._index[rel] = {
                    "path": rel,
                    "name": os.path.basename(rel),
                    "folder": folder,
                    "ext": ext,
                    "media_type": media_type,
                    "mtime": mtime,
                    "size": size,
                    "width": w,
                    "height": h,
                    "prompt": meta.get("positive_prompt", ""),
                    "additional_prompt": meta.get("additional_prompt", ""),
                    "neg_prompt": meta.get("negative_prompt", ""),
                    "model": meta.get("model", ""),
                    "seed": meta.get("seed"),
                    "sampler": meta.get("sampler", ""),
                    "scheduler": meta.get("scheduler", ""),
                    "steps": meta.get("steps"),
                    "cfg": meta.get("cfg"),
                    "vae": meta.get("vae", ""),
                    "loras": meta.get("loras", []),
                    "has_workflow": bool(meta.get("has_workflow", False)),
                    "meta_v": 5,
                }
                dirty = True

            stale = [k for k in self._index if k not in seen_keys]
            if stale:
                for k in stale:
                    del self._index[k]
                dirty = True

            stale_purg = [p for p in self._purgatory if p not in seen_keys]
            if stale_purg:
                for p in stale_purg:
                    self._purgatory.discard(p)
                self._save_json(self.purgatory_file, sorted(self._purgatory))

            self._last_scan_ts = time.time()
            if dirty:
                self._save_json(self.index_file, self._index)
        return dirs_seen

    def get_items(
        self,
        folder: str = "",
        search: str = "",
        fav_only: bool = False,
        purgatory_only: bool = False,
        fmt: str = "all",
        has_wf: str = "all",
        has_note: bool = False,
        sort: str = "newest",
        offset: int = 0,
        limit: int = 120,
    ) -> Dict[str, Any]:
        dirs_seen = self.scan_and_index(force=False)

        with self._lock:
            all_items = list(self._index.values())
            favs = set(self._favorites)
            purg = set(self._purgatory)
            notes = dict(self._notes)
            custom_folders = set(self._custom_folders)

        folder_counts: Dict[str, int] = {d: 0 for d in dirs_seen}
        root_count = 0
        total_active = 0
        fav_active_count = 0
        purg_count = 0
        for item in all_items:
            rel = item["path"]
            if rel in purg:
                purg_count += 1
                continue
            total_active += 1
            if rel in favs:
                fav_active_count += 1
            fld = item.get("folder", "")
            if not fld:
                root_count += 1
            else:
                parts = fld.split("/")
                for i in range(1, len(parts) + 1):
                    prefix = "/".join(parts[:i])
                    folder_counts[prefix] = folder_counts.get(prefix, 0) + 1

        folders_list = [
            {"path": k, "name": k.split("/")[-1], "depth": k.count("/"), "count": folder_counts[k]}
            for k in sorted(folder_counts.keys(), key=lambda s: s.lower())
            if k in custom_folders
        ]

        q = (search or "").strip().lower()
        fmt_l = (fmt or "all").strip().lower()
        wf_l = (has_wf or "all").strip().lower()
        fld_filter = (folder or "").strip().strip("/")
        r_q = urllib.parse.quote(self.root_id, safe="")

        filtered: List[Dict[str, Any]] = []
        for item in all_items:
            rel = item["path"]
            in_purg = rel in purg
            if purgatory_only:
                if not in_purg:
                    continue
            else:
                if in_purg:
                    continue

            is_fav = rel in favs
            note_text = notes.get(rel, "")
            mtype = item.get("media_type", "image")

            if fav_only and not is_fav:
                continue
            if has_note and not note_text.strip():
                continue
            if wf_l == "with_wf" and not item.get("has_workflow"):
                continue
            if wf_l == "no_wf" and item.get("has_workflow"):
                continue
            if not purgatory_only:
                if fld_filter == "__root__":
                    if item.get("folder", "") != "":
                        continue
                elif fld_filter:
                    item_fld = item.get("folder", "")
                    if item_fld != fld_filter and not item_fld.startswith(fld_filter + "/"):
                        continue
            if fmt_l != "all":
                ext = item.get("ext", "")
                if fmt_l == "video":
                    if mtype != "video":
                        continue
                elif fmt_l == "audio":
                    if mtype != "audio":
                        continue
                elif fmt_l == "image":
                    if mtype != "image":
                        continue
                elif fmt_l == "jpg":
                    if ext not in ("jpg", "jpeg"):
                        continue
                elif ext != fmt_l:
                    continue
            if q:
                lora_names = " ".join(
                    str(l.get("name", "")) for l in (item.get("loras") or []) if isinstance(l, dict)
                )
                hay = " ".join(
                    [
                        item.get("name", ""),
                        item.get("folder", ""),
                        item.get("prompt", ""),
                        item.get("additional_prompt", ""),
                        item.get("model", ""),
                        item.get("sampler", ""),
                        lora_names,
                        note_text,
                        str(item.get("seed") or ""),
                    ]
                ).lower()
                if not _matches_boolean_query(hay, search):
                    continue

            enriched = dict(item)
            enriched["root"] = self.root_id
            enriched["favorite"] = is_fav
            enriched["purgatory"] = in_purg
            enriched["note"] = note_text
            p_q = urllib.parse.quote(rel, safe="")
            enriched["url"] = f"/api/gallery/media?root={r_q}&path={p_q}"
            enriched["thumb_url"] = f"/api/gallery/thumb?root={r_q}&path={p_q}&t={int(item.get('mtime', 0))}"
            filtered.append(enriched)

        if sort == "oldest":
            filtered.sort(key=lambda x: x.get("mtime", 0))
        elif sort == "name":
            filtered.sort(key=lambda x: x.get("name", "").lower())
        else:
            filtered.sort(key=lambda x: x.get("mtime", 0), reverse=True)

        total_filtered = len(filtered)
        page = filtered[offset : offset + limit]

        return {
            "root": self.root_id,
            "output_dir": self.output_dir,
            "total_all": total_active,
            "root_count": root_count,
            "favorites_count": fav_active_count,
            "purgatory_count": purg_count,
            "total_filtered": total_filtered,
            "folders": folders_list,
            "items": page,
            "offset": offset,
            "limit": limit,
        }

    def get_or_create_thumbnail(self, rel_path: str, max_edge: int = 560) -> Optional[str]:
        full = self.resolve_safe_path(rel_path)
        if not full or not os.path.isfile(full):
            return None
        try:
            mtime = int(os.path.getmtime(full))
        except OSError:
            return None

        key_hash = hashlib.md5(f"{rel_path}|{mtime}|{max_edge}".encode("utf-8")).hexdigest()[:16]
        thumb_path = os.path.join(self.thumb_dir, f"{key_hash}.jpg")
        if os.path.isfile(thumb_path):
            return thumb_path

        if full.lower().endswith(SUPPORTED_AUDIO_EXTS):
            stem = os.path.splitext(full)[0]
            for img_ext in (".png", ".jpg", ".jpeg", ".webp"):
                side_img = stem + img_ext
                if os.path.isfile(side_img):
                    try:
                        with Image.open(side_img) as im:
                            im = ImageOps.exif_transpose(im)
                            if im.mode in ("RGBA", "LA", "P"):
                                im = im.convert("RGB")
                            im.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
                            im.save(thumb_path, format="JPEG", quality=86)
                            return thumb_path
                    except Exception:
                        pass
            ffmpeg = _find_ffmpeg()
            if ffmpeg:
                tmp = f"{thumb_path}.{uuid.uuid4().hex[:6]}.jpg"
                try:
                    cmd = [
                        ffmpeg, "-y", "-i", full, "-an", "-vframes", "1",
                        "-vf", f"scale='min({max_edge},iw)':'min({max_edge},ih)':force_original_aspect_ratio=decrease",
                        "-q:v", "3", tmp,
                    ]
                    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8, creationflags=_NO_WINDOW_FLAGS)
                    if res.returncode == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 0:
                        os.replace(tmp, thumb_path)
                        return thumb_path
                except Exception:
                    pass
                finally:
                    if os.path.isfile(tmp):
                        try:
                            os.remove(tmp)
                        except Exception:
                            pass
            return None

        if full.lower().endswith(SUPPORTED_VIDEO_EXTS):
            ffmpeg = _find_ffmpeg()
            if not ffmpeg:
                return None
            tmp = f"{thumb_path}.{uuid.uuid4().hex[:6]}.jpg"
            for seek in ("0.5", "0"):
                try:
                    cmd = [
                        ffmpeg,
                        "-y",
                        "-ss",
                        seek,
                        "-i",
                        full,
                        "-vframes",
                        "1",
                        "-vf",
                        f"scale='min({max_edge},iw)':'min({max_edge},ih)':force_original_aspect_ratio=decrease",
                        "-q:v",
                        "3",
                        tmp,
                    ]
                    res = subprocess.run(
                        cmd,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=12,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                    if res.returncode == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 0:
                        os.replace(tmp, thumb_path)
                        return thumb_path
                except Exception:
                    pass
                finally:
                    if os.path.isfile(tmp):
                        try:
                            os.remove(tmp)
                        except Exception:
                            pass
            return None

        try:
            with Image.open(full) as im:
                im = ImageOps.exif_transpose(im)
                if im.mode in ("RGBA", "LA", "P"):
                    bg = Image.new("RGB", im.size, (18, 20, 28))
                    if im.mode == "P":
                        im = im.convert("RGBA")
                    bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
                    im = bg
                elif im.mode != "RGB":
                    im = im.convert("RGB")
                im.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
                tmp = f"{thumb_path}.{uuid.uuid4().hex[:6]}.tmp"
                im.save(tmp, "JPEG", quality=85, optimize=True)
                os.replace(tmp, thumb_path)
            return thumb_path
        except Exception:
            return None

    def toggle_favorite(self, rel_path: str) -> bool:
        with self._lock:
            if rel_path in self._favorites:
                self._favorites.remove(rel_path)
                state = False
            else:
                self._favorites.add(rel_path)
                state = True
            self._save_json(self.favorites_file, sorted(self._favorites))
            return state

    def set_purgatory(self, rel_paths: List[str], action: str = "stage") -> int:
        changed = 0
        with self._lock:
            for rel in rel_paths:
                if not rel or rel not in self._index:
                    continue
                if action == "rescue":
                    if rel in self._purgatory:
                        self._purgatory.discard(rel)
                        changed += 1
                elif action == "toggle":
                    if rel in self._purgatory:
                        self._purgatory.discard(rel)
                    else:
                        self._purgatory.add(rel)
                    changed += 1
                else:
                    if rel not in self._purgatory:
                        self._purgatory.add(rel)
                        changed += 1
            if changed:
                self._save_json(self.purgatory_file, sorted(self._purgatory))
        return changed

    def set_note(self, rel_path: str, note: str) -> str:
        clean = (note or "").strip()
        with self._lock:
            if clean:
                self._notes[rel_path] = clean
            else:
                self._notes.pop(rel_path, None)
            self._save_json(self.notes_file, self._notes)
        return clean

    def get_clean_png_bytes(self, rel_path: str) -> Optional[bytes]:
        full = self.resolve_safe_path(rel_path)
        if not full or not os.path.isfile(full):
            return None
        if full.lower().endswith(SUPPORTED_AUDIO_EXTS):
            stem = os.path.splitext(full)[0]
            for img_ext in (".png", ".jpg", ".jpeg", ".webp"):
                side_img = stem + img_ext
                if os.path.isfile(side_img):
                    try:
                        with Image.open(side_img) as im:
                            im = ImageOps.exif_transpose(im)
                            if im.mode not in ("RGB", "RGBA"):
                                im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
                            buf = io.BytesIO()
                            im.save(buf, format="PNG")
                            return buf.getvalue()
                    except Exception:
                        pass
            ffmpeg = _find_ffmpeg()
            if ffmpeg:
                tmp_fd, tmp = tempfile.mkstemp(suffix=".png")
                os.close(tmp_fd)
                try:
                    cmd = [
                        ffmpeg, "-y", "-i", full, "-an", "-vframes", "1",
                        tmp,
                    ]
                    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8, creationflags=_NO_WINDOW_FLAGS)
                    if res.returncode == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 0:
                        with open(tmp, "rb") as tf:
                            return tf.read()
                except Exception:
                    pass
                finally:
                    if os.path.isfile(tmp):
                        try:
                            os.remove(tmp)
                        except Exception:
                            pass
            return None

        if full.lower().endswith(SUPPORTED_VIDEO_EXTS):
            return None
        try:
            with Image.open(full) as im:
                im = ImageOps.exif_transpose(im)
                if im.mode not in ("RGB", "RGBA"):
                    im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
                buf = io.BytesIO()
                im.save(buf, format="PNG")
                return buf.getvalue()
        except Exception:
            return None

    def create_folder(self, parent_rel: str, folder_name: str) -> Tuple[bool, str]:
        clean_name = re.sub(r'[<>:"/\\|?*]', "_", (folder_name or "").strip()).strip(". ")
        if not clean_name:
            return False, _tr("Ungültiger Ordnername", "Invalid folder name")
        parent_dir = self.resolve_safe_folder(parent_rel)
        if not parent_dir or not os.path.isdir(parent_dir):
            return False, _tr("Zielordner nicht gefunden", "Target folder not found")
        new_dir = os.path.join(parent_dir, clean_name)
        try:
            os.makedirs(new_dir, exist_ok=True)
            rel = os.path.relpath(new_dir, self.output_dir).replace("\\", "/")
            with self._lock:
                self._custom_folders.add(rel)
                self._save_json(self.custom_folders_file, sorted(self._custom_folders))
            return True, rel
        except Exception as e:
            return False, str(e)

    def _unique_dest(self, dest_dir: str, filename: str) -> str:
        candidate = os.path.join(dest_dir, filename)
        if not os.path.exists(candidate):
            return candidate
        stem, ext = os.path.splitext(filename)
        i = 1
        while True:
            cand = os.path.join(dest_dir, f"{stem}_{i}{ext}")
            if not os.path.exists(cand):
                return cand
            i += 1

    def transfer_items(self, rel_paths: List[str], target_folder: str, move: bool = True) -> int:
        dest_dir = self.resolve_safe_folder(target_folder)
        if not dest_dir or not os.path.isdir(dest_dir):
            return 0
        count = 0
        for rel in rel_paths:
            src = self.resolve_safe_path(rel)
            if not src or not os.path.isfile(src):
                continue
            if os.path.normcase(os.path.dirname(src)) == os.path.normcase(dest_dir):
                continue
            dst = self._unique_dest(dest_dir, os.path.basename(src))
            try:
                if move:
                    shutil.move(src, dst)
                    new_rel = os.path.relpath(dst, self.output_dir).replace("\\", "/")
                    with self._lock:
                        if rel in self._favorites:
                            self._favorites.discard(rel)
                            self._favorites.add(new_rel)
                            self._save_json(self.favorites_file, sorted(self._favorites))
                        if rel in self._purgatory:
                            self._purgatory.discard(rel)
                            self._purgatory.add(new_rel)
                            self._save_json(self.purgatory_file, sorted(self._purgatory))
                        if rel in self._notes:
                            self._notes[new_rel] = self._notes.pop(rel)
                            self._save_json(self.notes_file, self._notes)
                else:
                    shutil.copy2(src, dst)
                count += 1
            except Exception:
                pass
        if count:
            self.scan_and_index(force=True)
        return count

    def find_duplicates(self) -> Dict[str, Any]:
        """Find exact duplicate files (by size + SHA-256) among non-purgatory items."""
        import hashlib

        self.scan_and_index(force=False)
        with self._lock:
            all_items = list(self._index.values())
            purg = set(self._purgatory)

        by_size: Dict[int, List[Dict[str, Any]]] = {}
        for item in all_items:
            rel = item["path"]
            if rel in purg:
                continue
            sz = int(item.get("size") or 0)
            if sz <= 0:
                continue
            by_size.setdefault(sz, []).append(item)

        r_q = urllib.parse.quote(self.root_id, safe="")
        groups: List[Dict[str, Any]] = []
        total_wasted = 0

        for sz, candidates in by_size.items():
            if len(candidates) < 2:
                continue
            by_hash: Dict[str, List[Dict[str, Any]]] = {}
            for item in candidates:
                full_path = self.resolve_safe_path(item["path"])
                if not full_path or not os.path.isfile(full_path):
                    continue
                try:
                    h = hashlib.sha256()
                    with open(full_path, "rb") as f:
                        while True:
                            chunk = f.read(65536)
                            if not chunk:
                                break
                            h.update(chunk)
                    digest = h.hexdigest()
                    by_hash.setdefault(digest, []).append(item)
                except Exception:
                    continue

            for digest, dupes in by_hash.items():
                if len(dupes) < 2:
                    continue
                dupes_sorted = sorted(dupes, key=lambda x: (float(x.get("mtime") or 0), x["path"]))
                wasted = sz * (len(dupes_sorted) - 1)
                total_wasted += wasted
                groups.append(
                    {
                        "hash": digest[:16],
                        "size": sz,
                        "wasted": wasted,
                        "items": [
                            {
                                "path": it["path"],
                                "name": it.get("name", ""),
                                "folder": it.get("folder", ""),
                                "size": sz,
                                "mtime": it.get("mtime", 0),
                                "width": it.get("width", 0),
                                "height": it.get("height", 0),
                                "media_type": it.get("media_type", "image"),
                                "thumb_url": f"/api/gallery/thumb?root={r_q}&path={urllib.parse.quote(it['path'], safe='')}",
                            }
                            for it in dupes_sorted
                        ],
                    }
                )

        groups.sort(key=lambda g: g["wasted"], reverse=True)
        return {"groups": groups, "total_groups": len(groups), "total_wasted": total_wasted}

    def watermark_items(
        self,
        rel_paths: List[str],
        mode: str = "text",
        text: str = "© Studio Cockpit",
        logo_data_url: str = "",
        position: str = "bottom-right",
        opacity: float = 0.55,
        scale: float = 0.04,
        color: str = "#ffffff",
        font_name: str = "",
        keep_metadata: bool = False,
        offset_x: float = 0.0,
        offset_y: float = 0.0,
    ) -> Dict[str, Any]:
        """Non-destructively apply a text or PNG-logo watermark to image items, saving *_wm.<ext> copies."""
        import base64
        import io
        from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

        mode = (mode or "text").strip().lower()
        op = max(0.05, min(1.0, float(opacity)))
        sc = max(0.015, min(0.50, float(scale)))
        off_x = max(-50.0, min(50.0, float(offset_x)))
        off_y = max(-50.0, min(50.0, float(offset_y)))
        alpha = int(round(op * 255))

        def _calc_pos(w: int, h: int, iw: int, ih: int, pad: int) -> Tuple[int, int]:
            if position == "top-left":
                bx, by = pad, pad
            elif position == "top-right":
                bx, by = max(pad, w - iw - pad), pad
            elif position == "bottom-left":
                bx, by = pad, max(pad, h - ih - pad)
            elif position == "center":
                bx, by = max(0, (w - iw) // 2), max(0, (h - ih) // 2)
            else:  # bottom-right
                bx, by = max(pad, w - iw - pad), max(pad, h - ih - pad)
            dx = int(round(w * (off_x / 100.0)))
            dy = int(round(h * (off_y / 100.0)))
            x = max(0, min(max(0, w - iw), bx + dx))
            y = max(0, min(max(0, h - ih), by + dy))
            return x, y

        logo_img: Optional[Image.Image] = None
        if mode == "logo":
            raw_b64 = (logo_data_url or "").strip()
            if "," in raw_b64:
                raw_b64 = raw_b64.split(",", 1)[1]
            if not raw_b64:
                return {"count": 0, "outputs": []}
            try:
                logo_bytes = base64.b64decode(raw_b64)
                logo_img = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
            except Exception:
                return {"count": 0, "outputs": []}
        else:
            text = (text or "").strip()
            if not text:
                return {"count": 0, "outputs": []}

        col_hex = (color or "#ffffff").strip().lstrip("#")
        if len(col_hex) == 6:
            r, g, b = int(col_hex[0:2], 16), int(col_hex[2:4], 16), int(col_hex[4:6], 16)
        else:
            r, g, b = 255, 255, 255

        outputs: List[str] = []
        for rel in rel_paths:
            full_path = self.resolve_safe_path(rel)
            if not full_path or not os.path.isfile(full_path):
                continue
            ext = os.path.splitext(full_path)[1].lower()
            if ext not in (".png", ".jpg", ".jpeg", ".webp"):
                continue
            try:
                with Image.open(full_path) as im:
                    base = im.convert("RGBA")
                    w, h = base.size
                    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                    pad = max(16, int(round(w * 0.025)))

                    if mode == "logo" and logo_img is not None:
                        target_lw = max(24, int(round(w * sc)))
                        lw, lh = logo_img.size
                        target_lh = max(16, int(round(lh * (target_lw / max(1, lw)))))
                        stamp = logo_img.resize((target_lw, target_lh), Image.Resampling.LANCZOS)
                        if op < 0.999:
                            r_c, g_c, b_c, a_c = stamp.split()
                            a_c = a_c.point(lambda px: int(px * op))
                            stamp = Image.merge("RGBA", (r_c, g_c, b_c, a_c))

                        if position == "tile":
                            step_x = max(target_lw + pad * 2, int(w * 0.28))
                            step_y = max(target_lh + pad * 2, int(h * 0.22))
                            dx = int(round(w * (off_x / 100.0)))
                            dy = int(round(h * (off_y / 100.0)))
                            for yy in range(pad + dy, h, step_y):
                                for xx in range(pad + dx, w, step_x):
                                    overlay.paste(stamp, (xx, yy), stamp)
                        else:
                            x, y = _calc_pos(w, h, target_lw, target_lh, pad)
                            overlay.paste(stamp, (x, y), stamp)
                    else:
                        font_size = max(14, int(round(w * sc)))
                        font = None
                        resolved_fp = _find_font_file(font_name)
                        if resolved_fp:
                            try:
                                font = ImageFont.truetype(resolved_fp, font_size)
                            except Exception:
                                font = None
                        if font is None:
                            for fp in ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeui.ttf", "arial.ttf"):
                                if os.path.isfile(fp):
                                    try:
                                        font = ImageFont.truetype(fp, font_size)
                                        break
                                    except Exception:
                                        pass
                        if font is None:
                            font = ImageFont.load_default()

                        draw = ImageDraw.Draw(overlay)
                        bbox = draw.textbbox((0, 0), text, font=font)
                        tw = bbox[2] - bbox[0]
                        th = bbox[3] - bbox[1]

                        if position == "tile":
                            step_x = max(tw + pad * 2, int(w * 0.28))
                            step_y = max(th + pad * 2, int(h * 0.22))
                            dx = int(round(w * (off_x / 100.0)))
                            dy = int(round(h * (off_y / 100.0)))
                            for yy in range(pad + dy, h, step_y):
                                for xx in range(pad + dx, w, step_x):
                                    draw.text((xx + 1, yy + 1), text, font=font, fill=(0, 0, 0, int(alpha * 0.6)))
                                    draw.text((xx, yy), text, font=font, fill=(r, g, b, alpha))
                        else:
                            x, y = _calc_pos(w, h, tw, th, pad)
                            draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, int(alpha * 0.6)))
                            draw.text((x, y), text, font=font, fill=(r, g, b, alpha))

                    merged = Image.alpha_composite(base, overlay)
                    parent_dir = os.path.dirname(full_path)
                    stem, orig_ext = os.path.splitext(os.path.basename(full_path))
                    dest_path = self._unique_dest(parent_dir, f"{stem}_wm{orig_ext}")
                    ext_l = orig_ext.lower()
                    if ext_l in (".jpg", ".jpeg"):
                        save_kw: Dict[str, Any] = {"quality": 95}
                        if keep_metadata and im.info.get("exif"):
                            save_kw["exif"] = im.info["exif"]
                        merged.convert("RGB").save(dest_path, **save_kw)
                    elif ext_l == ".png":
                        save_kw = {}
                        if keep_metadata:
                            raw_text = getattr(im, "text", None) or {}
                            if raw_text:
                                png_info = PngImagePlugin.PngInfo()
                                for k, v in raw_text.items():
                                    if isinstance(k, str) and isinstance(v, str):
                                        png_info.add_text(k, v)
                                save_kw["pnginfo"] = png_info
                        merged.save(dest_path, **save_kw)
                    else:
                        save_kw = {}
                        if keep_metadata and im.info.get("exif"):
                            save_kw["exif"] = im.info["exif"]
                        merged.save(dest_path, **save_kw)
                    outputs.append(os.path.relpath(dest_path, self.output_dir).replace("\\", "/"))
            except Exception:
                continue

        if outputs:
            with self._lock:
                purg_changed = False
                for rel_out in outputs:
                    if rel_out in self._purgatory:
                        self._purgatory.discard(rel_out)
                        purg_changed = True
                if purg_changed:
                    self._save_json(self.purgatory_file, sorted(self._purgatory))
            print(f"[Gallery] Watermarked {len(outputs)} file(s): {outputs[0]}{' ...' if len(outputs) > 1 else ''}")
            self._last_scan_ts = 0.0
            self.scan_and_index(force=False)
        return {"count": len(outputs), "outputs": outputs}

    def delete_items(self, rel_paths: List[str]) -> int:
        count = 0
        for rel in rel_paths:
            full = self.resolve_safe_path(rel)
            if not full or not os.path.isfile(full):
                continue
            try:
                os.remove(full)
                count += 1
                with self._lock:
                    self._index.pop(rel, None)
                    self._favorites.discard(rel)
                    self._purgatory.discard(rel)
                    self._notes.pop(rel, None)
            except Exception:
                pass
        if count:
            with self._lock:
                self._save_json(self.favorites_file, sorted(self._favorites))
                self._save_json(self.purgatory_file, sorted(self._purgatory))
                self._save_json(self.notes_file, self._notes)
                self._save_json(self.index_file, self._index)
        return count


def _parse_lrc_cues(lrc_text: str) -> List[Dict[str, Any]]:
    cues: List[Dict[str, Any]] = []
    ts_re = re.compile(r"\[(\d{1,3}):(\d{2})(?:[.:](\d{1,3}))?\]")
    for raw_line in lrc_text.splitlines():
        matches = list(ts_re.finditer(raw_line))
        if not matches:
            continue
        text = ts_re.sub("", raw_line).strip()
        for m in matches:
            mins = int(m.group(1))
            secs = int(m.group(2))
            frac = m.group(3) or "0"
            ms = int(frac.ljust(3, "0")[:3])
            start = mins * 60.0 + secs + ms / 1000.0
            cues.append({"start": start, "end": start + 4.0, "text": text})
    cues.sort(key=lambda c: c["start"])
    for i in range(len(cues) - 1):
        cues[i]["end"] = max(cues[i]["start"] + 0.3, cues[i + 1]["start"])
    return cues


def _extract_audio_lyrics(full_path: str) -> Dict[str, Any]:
    stem = os.path.splitext(full_path)[0]
    meta: Dict[str, Any] = {}

    try:
        from modules.music_maker import srt_translate
    except Exception:
        srt_translate = None  # type: ignore

    # 1. Sidecar .srt / .lrc / .txt next to audio file
    for ext, src_name in ((".srt", "sidecar_srt"), (".lrc", "sidecar_lrc"), (".txt", "sidecar_txt")):
        cand = stem + ext
        if os.path.isfile(cand):
            try:
                with open(cand, "r", encoding="utf-8-sig", errors="replace") as f:
                    raw = f.read().strip()
                if raw:
                    cues: List[Dict[str, Any]] = []
                    lyrics_text = raw
                    if ext == ".srt" and srt_translate is not None:
                        cues = srt_translate.parse_srt(raw)
                        lyrics_text = "\n".join(c["text"] for c in cues if c.get("text"))
                    elif ext == ".lrc":
                        cues = _parse_lrc_cues(raw)
                        if cues:
                            lyrics_text = "\n".join(c["text"] for c in cues if c.get("text"))
                    return {
                        "ok": True,
                        "source": src_name,
                        "file": os.path.basename(cand),
                        "lyrics": lyrics_text,
                        "srt": raw if ext == ".srt" else "",
                        "cues": cues,
                        "meta": meta,
                    }
            except Exception:
                pass

    # 2. Plenio FLAC embedded record
    if full_path.lower().endswith(".flac") and srt_translate is not None:
        try:
            rec = srt_translate.extract_plenio_record_from_flac(full_path)
            if isinstance(rec, dict):
                if rec.get("title"):
                    meta["title"] = rec["title"]
                if rec.get("style"):
                    meta["style"] = rec["style"]
                lyr = str(rec.get("lyrics") or "").strip()
                if lyr:
                    return {
                        "ok": True,
                        "source": "plenio_flac",
                        "lyrics": lyr,
                        "srt": "",
                        "cues": [],
                        "meta": meta,
                    }
        except Exception:
            pass

    # 3. Embedded audio tags via ffprobe
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        try:
            out = subprocess.check_output(
                [ffprobe, "-v", "quiet", "-print_format", "json", "-show_format", full_path],
                timeout=10,
                creationflags=_NO_WINDOW_FLAGS,
            )
            fmt = json.loads(out).get("format") or {}
            tags = fmt.get("tags") or {}
            if fmt.get("duration"):
                try:
                    meta["duration"] = round(float(fmt["duration"]), 1)
                except Exception:
                    pass
            for k, v in tags.items():
                kl = str(k).lower()
                if kl in ("title", "artist", "album", "genre", "date") and v:
                    meta[kl] = str(v).strip()
            for k, v in tags.items():
                kl = str(k).lower()
                if (kl == "lyrics" or kl.startswith("lyrics") or kl == "unsyncedlyrics") and str(v).strip():
                    return {
                        "ok": True,
                        "source": "audio_tag",
                        "lyrics": str(v).strip(),
                        "srt": "",
                        "cues": [],
                        "meta": meta,
                    }
        except Exception:
            pass

    return {
        "ok": True,
        "source": "none",
        "lyrics": "",
        "srt": "",
        "cues": [],
        "meta": meta,
    }


def _serve_file_with_range(handler: Any, filepath: str) -> None:
    size = os.path.getsize(filepath)
    ctype, _ = mimetypes.guess_type(filepath)
    if not ctype:
        ext = os.path.splitext(filepath)[1].lower()
        ctype = {
            ".mp4": "video/mp4",
            ".webm": "video/webm",
            ".mov": "video/quicktime",
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".flac": "audio/flac",
            ".ogg": "audio/ogg",
            ".opus": "audio/opus",
            ".m4a": "audio/mp4",
            ".webp": "image/webp",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
        }.get(ext, "application/octet-stream")

    range_hdr = handler.headers.get("Range")
    if range_hdr and range_hdr.startswith("bytes="):
        try:
            spec = range_hdr[6:].split(",")[0].strip()
            start_s, end_s = spec.split("-", 1)
            start = int(start_s) if start_s else 0
            end = int(end_s) if end_s else size - 1
            start = max(0, min(start, size - 1))
            end = max(start, min(end, size - 1))
            length = end - start + 1
            handler.send_response(206)
            handler.send_header("Content-Type", ctype)
            handler.send_header("Accept-Ranges", "bytes")
            handler.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            handler.send_header("Content-Length", str(length))
            handler.end_headers()
            with open(filepath, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(65536, remaining))
                    if not chunk:
                        break
                    handler.wfile.write(chunk)
                    remaining -= len(chunk)
            return
        except Exception:
            pass

    handler.send_response(200)
    handler.send_header("Content-Type", ctype)
    handler.send_header("Accept-Ranges", "bytes")
    handler.send_header("Content-Length", str(size))
    handler.end_headers()
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            handler.wfile.write(chunk)


def handle_get(handler: Any, path: str, parsed: urllib.parse.ParseResult) -> bool:
    if path == "/api/gallery/font":
        qs = urllib.parse.parse_qs(parsed.query)
        font_name = (qs.get("name", [""])[0] or "").strip()
        fp = _find_font_file(font_name)
        if not fp or not os.path.isfile(fp):
            handler.send_response(404)
            handler.end_headers()
            return True
        try:
            with open(fp, "rb") as f:
                data = f.read()
            ext = os.path.splitext(fp)[1].lower()
            ctype = "font/otf" if ext == ".otf" else "font/ttf"
            handler.send_response(200)
            handler.send_header("Content-Type", ctype)
            handler.send_header("Content-Length", str(len(data)))
            handler.send_header("Cache-Control", "public, max-age=86400")
            handler.end_headers()
            handler.wfile.write(data)
        except Exception:
            pass
        return True

    if path == "/api/gallery/roots":
        handler.send_json({"roots": get_all_roots()})
        return True

    if path == "/api/gallery/duplicates":
        qs = urllib.parse.parse_qs(parsed.query)
        root_id = (qs.get("root", ["primary"])[0] or "primary").strip()
        idx = _get_indexer(root_id)
        if idx is None:
            handler.send_json({"error": _tr("Kein Ausgabeordner konfiguriert", "No output directory configured"), "groups": [], "total_groups": 0, "total_wasted": 0})
            return True
        handler.send_json(idx.find_duplicates())
        return True

    if path == "/api/gallery/items":
        qs = urllib.parse.parse_qs(parsed.query)
        root_id = qs.get("root", ["primary"])[0]
        folder = qs.get("folder", [""])[0]
        search = qs.get("q", [""])[0]
        fav_only = qs.get("fav", ["0"])[0] in ("1", "true", "yes")
        purgatory_only = qs.get("purgatory", ["0"])[0] in ("1", "true", "yes")
        fmt = qs.get("fmt", ["all"])[0]
        has_wf = qs.get("has_wf", ["all"])[0]
        has_note = qs.get("has_note", ["0"])[0] in ("1", "true", "yes")
        sort = qs.get("sort", ["newest"])[0]
        try:
            offset = max(0, int(qs.get("offset", ["0"])[0]))
        except ValueError:
            offset = 0
        try:
            limit = max(1, min(300, int(qs.get("limit", ["120"])[0])))
        except ValueError:
            limit = 120
        all_roots = get_all_roots()
        if root_id == "all":
            total_all = 0
            root_count = 0
            favorites_count = 0
            purgatory_count = 0
            combined_items: List[Dict[str, Any]] = []
            for r in all_roots:
                if not r.get("exists"):
                    continue
                r_idx = _get_indexer(r["id"])
                if r_idx is None:
                    continue
                r_data = r_idx.get_items(
                    folder=folder,
                    search=search,
                    fav_only=fav_only,
                    purgatory_only=purgatory_only,
                    fmt=fmt,
                    has_wf=has_wf,
                    has_note=has_note,
                    sort=sort,
                    offset=0,
                    limit=offset + limit,
                )
                total_all += r_data.get("total_all", 0)
                root_count += r_data.get("root_count", 0)
                favorites_count += r_data.get("favorites_count", 0)
                purgatory_count += r_data.get("purgatory_count", 0)
                combined_items.extend(r_data.get("items") or [])
            if sort == "oldest":
                combined_items.sort(key=lambda x: x.get("mtime", 0))
            elif sort == "name":
                combined_items.sort(key=lambda x: x.get("name", "").lower())
            else:
                combined_items.sort(key=lambda x: x.get("mtime", 0), reverse=True)
            total_filtered = len(combined_items)
            page = combined_items[offset : offset + limit]
            handler.send_json({
                "root": "all",
                "output_dir": "",
                "total_all": total_all,
                "root_count": root_count,
                "favorites_count": favorites_count,
                "purgatory_count": purgatory_count,
                "total_filtered": total_filtered,
                "folders": [],
                "items": page,
                "offset": offset,
                "limit": limit,
                "roots": all_roots,
            })
            return True
        idx = _get_indexer(root_id)
        if idx is None:
            handler.send_json({"error": _tr("Kein Ausgabeordner konfiguriert", "No output directory configured"), "items": [], "folders": [], "total_all": 0, "total_filtered": 0, "roots": all_roots})
            return True
        data = idx.get_items(
            folder=folder,
            search=search,
            fav_only=fav_only,
            purgatory_only=purgatory_only,
            fmt=fmt,
            has_wf=has_wf,
            has_note=has_note,
            sort=sort,
            offset=offset,
            limit=limit,
        )
        data["roots"] = all_roots
        handler.send_json(data)
        return True

    if path == "/api/gallery/thumb":
        qs = urllib.parse.parse_qs(parsed.query)
        root_id = qs.get("root", ["primary"])[0]
        rel_path = qs.get("path", [""])[0]
        idx = _get_indexer(root_id)
        if idx is None:
            handler.send_response(404)
            handler.end_headers()
            return True
        thumb_path = idx.get_or_create_thumbnail(rel_path)
        if not thumb_path or not os.path.isfile(thumb_path):
            handler.send_response(404)
            handler.end_headers()
            return True
        try:
            size = os.path.getsize(thumb_path)
            handler.send_response(200)
            handler.send_header("Content-Type", "image/jpeg")
            handler.send_header("Cache-Control", "public, max-age=86400")
            handler.send_header("Content-Length", str(size))
            handler.end_headers()
            with open(thumb_path, "rb") as f:
                handler.wfile.write(f.read())
        except Exception:
            pass
        return True

    if path == "/api/gallery/media":
        qs = urllib.parse.parse_qs(parsed.query)
        root_id = qs.get("root", ["primary"])[0]
        rel_path = qs.get("path", [""])[0]
        idx = _get_indexer(root_id)
        if idx is None:
            handler.send_response(404)
            handler.end_headers()
            return True
        full = idx.resolve_safe_path(rel_path)
        if not full or not os.path.isfile(full):
            handler.send_response(404)
            handler.end_headers()
            return True
        try:
            _serve_file_with_range(handler, full)
        except Exception:
            pass
        return True

    if path == "/api/gallery/audio_lyrics":
        qs = urllib.parse.parse_qs(parsed.query)
        root_id = qs.get("root", ["primary"])[0]
        rel_path = qs.get("path", [""])[0]
        idx = _get_indexer(root_id)
        if idx is None:
            handler.send_json({"ok": False, "error": "Root not found"}, status=404)
            return True
        full = idx.resolve_safe_path(rel_path)
        if not full or not os.path.isfile(full):
            handler.send_json({"ok": False, "error": "File not found"}, status=404)
            return True
        handler.send_json(_extract_audio_lyrics(full))
        return True

    if path == "/api/gallery/clean_png":
        qs = urllib.parse.parse_qs(parsed.query)
        root_id = qs.get("root", ["primary"])[0]
        rel_path = qs.get("path", [""])[0]
        inline = qs.get("inline", ["0"])[0] in ("1", "true", "yes")
        idx = _get_indexer(root_id)
        if idx is None:
            handler.send_response(404)
            handler.end_headers()
            return True
        png_bytes = idx.get_clean_png_bytes(rel_path)
        if not png_bytes:
            handler.send_response(404)
            handler.end_headers()
            return True
        try:
            stem = os.path.splitext(os.path.basename(rel_path))[0] or "image"
            safe_name = re.sub(r'[^A-Za-z0-9._-]', "_", stem) + "_clean.png"
            handler.send_response(200)
            handler.send_header("Content-Type", "image/png")
            if not inline:
                handler.send_header("Content-Disposition", f'attachment; filename="{safe_name}"')
            handler.send_header("Content-Length", str(len(png_bytes)))
            handler.end_headers()
            handler.wfile.write(png_bytes)
        except Exception:
            pass
        return True

    return False


def handle_post(handler: Any, path: str, parsed: urllib.parse.ParseResult, post_body: Optional[bytes]) -> bool:
    try:
        payload = json.loads((post_body or b"{}").decode("utf-8"))
    except Exception:
        payload = {}

    if path == "/api/gallery/roots/add":
        folder_path = str(payload.get("path") or "").strip()
        if not folder_path or not os.path.isdir(folder_path):
            handler.send_json({"ok": False, "error": _tr("Ordner existiert nicht.", "Folder does not exist.")}, status=400)
            return True
        abs_p = os.path.abspath(folder_path)
        existing = get_all_roots()
        if any(os.path.normcase(r["path"]) == os.path.normcase(abs_p) for r in existing):
            handler.send_json({"ok": True, "roots": existing})
            return True
        mounted = _load_mounted_roots()
        new_id = f"root_{uuid.uuid4().hex[:8]}"
        mounted.append({
            "id": new_id,
            "name": os.path.basename(abs_p.rstrip(os.sep)) or abs_p,
            "path": abs_p,
        })
        _save_mounted_roots(mounted)
        handler.send_json({"ok": True, "id": new_id, "roots": get_all_roots()})
        return True

    if path == "/api/gallery/roots/remove":
        root_id = str(payload.get("id") or "").strip()
        if not root_id or root_id == "primary":
            handler.send_json({"ok": False, "error": _tr("Primärer Ordner kann nicht entfernt werden.", "Primary folder cannot be removed.")}, status=400)
            return True
        mounted = [r for r in _load_mounted_roots() if r.get("id") != root_id]
        _save_mounted_roots(mounted)
        handler.send_json({"ok": True, "roots": get_all_roots()})
        return True

    root_id = str(payload.get("root") or "primary").strip()
    idx = _get_indexer(root_id)

    if path == "/api/gallery/rescan":
        if root_id == "all":
            for r in get_all_roots():
                if not r.get("exists"):
                    continue
                r_idx = _get_indexer(r["id"])
                if r_idx is not None:
                    r_idx.scan_and_index(force=True)
            handler.send_json({"ok": True})
            return True
        if idx is None:
            handler.send_json({"ok": False, "error": _tr("Kein Ausgabeordner konfiguriert", "No output directory configured")}, status=400)
            return True
        idx.scan_and_index(force=True)
        handler.send_json({"ok": True})
        return True

    if path == "/api/gallery/favorite":
        if idx is None:
            handler.send_json({"ok": False, "error": _tr("Kein Ausgabeordner konfiguriert", "No output directory configured")}, status=400)
            return True
        rel_path = str(payload.get("path") or "").strip()
        if not rel_path:
            handler.send_json({"ok": False, "error": _tr("Pfad fehlt", "Missing path")}, status=400)
            return True
        fav = idx.toggle_favorite(rel_path)
        handler.send_json({"ok": True, "path": rel_path, "favorite": fav})
        return True

    if path == "/api/gallery/open_folder":
        if idx is None:
            handler.send_json({"ok": False}, status=400)
            return True
        rel_path = str(payload.get("path") or "").strip()
        full = idx.resolve_safe_path(rel_path)
        if full and os.path.isfile(full):
            try:
                subprocess.Popen(["explorer", "/select,", full])
                handler.send_json({"ok": True})
                return True
            except Exception:
                pass
        handler.send_json({"ok": False}, status=404)
        return True

    if path == "/api/gallery/create_folder":
        if idx is None:
            handler.send_json({"ok": False}, status=400)
            return True
        ok, res = idx.create_folder(str(payload.get("parent") or ""), str(payload.get("name") or ""))
        handler.send_json({"ok": ok, "folder": res if ok else "", "error": "" if ok else res}, status=200 if ok else 400)
        return True

    if path in ("/api/gallery/move_items", "/api/gallery/copy_items"):
        if idx is None:
            handler.send_json({"ok": False}, status=400)
            return True
        paths = payload.get("paths") or []
        target_folder = str(payload.get("target_folder") or "")
        move = path.endswith("move_items")
        cnt = idx.transfer_items([str(p) for p in paths], target_folder, move=move)
        handler.send_json({"ok": True, "count": cnt})
        return True

    if path == "/api/gallery/delete_items":
        if idx is None:
            handler.send_json({"ok": False}, status=400)
            return True
        paths = payload.get("paths") or []
        cnt = idx.delete_items([str(p) for p in paths])
        handler.send_json({"ok": True, "count": cnt})
        return True

    if path == "/api/gallery/purgatory":
        if idx is None:
            handler.send_json({"ok": False}, status=400)
            return True
        paths = payload.get("paths") or []
        action = str(payload.get("action") or "stage").strip().lower()
        cnt = idx.set_purgatory([str(p) for p in paths], action=action)
        handler.send_json({"ok": True, "count": cnt})
        return True

    if path == "/api/gallery/note":
        if idx is None:
            handler.send_json({"ok": False}, status=400)
            return True
        rel_path = str(payload.get("path") or "").strip()
        if not rel_path:
            handler.send_json({"ok": False, "error": _tr("Pfad fehlt", "Missing path")}, status=400)
            return True
        saved = idx.set_note(rel_path, str(payload.get("note") or ""))
        handler.send_json({"ok": True, "path": rel_path, "note": saved})
        return True

    if path == "/api/gallery/watermark":
        if idx is None:
            handler.send_json({"ok": False}, status=400)
            return True
        paths = [str(p) for p in (payload.get("paths") or []) if str(p).strip()]
        if not paths:
            handler.send_json({"ok": False, "error": _tr("Keine Dateien gewählt", "No files selected")}, status=400)
            return True
        res = idx.watermark_items(
            paths,
            mode=str(payload.get("mode") or "text"),
            text=str(payload.get("text") or "© Studio Cockpit"),
            logo_data_url=str(payload.get("logo_data_url") or ""),
            position=str(payload.get("position") or "bottom-right"),
            opacity=float(payload.get("opacity", 0.55)),
            scale=float(payload.get("scale", 0.04)),
            color=str(payload.get("color") or "#ffffff"),
            font_name=str(payload.get("font_name") or ""),
            keep_metadata=bool(payload.get("keep_metadata", False)),
            offset_x=float(payload.get("offset_x", 0.0)),
            offset_y=float(payload.get("offset_y", 0.0)),
        )
        handler.send_json({"ok": True, **res})
        return True

    if path == "/api/gallery/audio_lyrics/detect":
        root_id = str(payload.get("root") or "primary")
        rel_path = str(payload.get("path") or "").strip()
        idx = _get_indexer(root_id)
        if idx is None:
            handler.send_json({"ok": False, "error": "Root not found"}, status=404)
            return True
        full = idx.resolve_safe_path(rel_path)
        if not full or not os.path.isfile(full):
            handler.send_json({"ok": False, "error": "File not found"}, status=404)
            return True
        try:
            from modules.music_maker import srt_translate
            lang = str(payload.get("language") or "").strip().lower()
            if lang == "auto":
                lang = ""
            srt_text = srt_translate.transcribe_sung_with_whisper(full, language=lang or None)
            if not srt_text or not srt_text.strip():
                handler.send_json({
                    "ok": False,
                    "error": _tr(
                        "Whisper konnte keinen Gesang/Text erkennen (evtl. rein instrumental oder Modell fehlt).",
                        "Whisper could not detect vocals/lyrics (instrumental or missing model).",
                    ),
                }, status=200)
                return True
            cues = srt_translate.parse_srt(srt_text)
            lyrics_text = "\n".join(c["text"] for c in cues if c.get("text"))
            handler.send_json({
                "ok": True,
                "source": "whisper",
                "srt": srt_text,
                "lyrics": lyrics_text,
                "cues": cues,
            })
        except Exception as ex:
            handler.send_json({"ok": False, "error": str(ex)}, status=500)
        return True

    if path == "/api/gallery/audio_lyrics/save":
        root_id = str(payload.get("root") or "primary")
        rel_path = str(payload.get("path") or "").strip()
        srt_text = str(payload.get("srt") or "").strip()
        lyrics_text = str(payload.get("lyrics") or "").strip()
        idx = _get_indexer(root_id)
        if idx is None:
            handler.send_json({"ok": False, "error": "Root not found"}, status=404)
            return True
        full = idx.resolve_safe_path(rel_path)
        if not full or not os.path.isfile(full):
            handler.send_json({"ok": False, "error": "File not found"}, status=404)
            return True
        stem = os.path.splitext(full)[0]
        if srt_text:
            target = stem + ".srt"
            content = srt_text + "\n"
        elif lyrics_text:
            target = stem + ".txt"
            content = lyrics_text + "\n"
        else:
            handler.send_json({"ok": False, "error": _tr("Keine Lyrics zum Speichern.", "No lyrics to save.")}, status=400)
            return True
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        handler.send_json({"ok": True, "saved_file": os.path.basename(target)})
        return True

    return False
