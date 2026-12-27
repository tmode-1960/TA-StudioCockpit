"""tA-MusicMaker - a local Windows desktop front end for the Plenio YuE2 song workflow.

Runs a small local web server (stdlib only), opens it in an app-style window and talks to a
ComfyUI instance in the background. The UI form is turned into the ComfyUI workflow
(YuE2-Song.json) on every run.

Usage:  python server.py [--no-window] [--port 8765]
"""

from __future__ import annotations

import argparse
import base64
import copy
import importlib
import json
import mimetypes
import os
import random
import re
import shlex
import shutil
import struct
import subprocess
import sys
import threading
import time
import traceback
from typing import Any
import urllib.parse
import urllib.request
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .comfy_client import ComfyClient, ComfyError
from .workflow_converter import ConversionError, WorkflowConverter, load_workflow
from . import srt_translate
from . import voice_swap

APP_VERSION = "1.32"
IS_FROZEN = getattr(sys, "frozen", False)
BUNDLE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP_DIR = BUNDLE_DIR
WEB_DIR = os.path.join(BUNDLE_DIR, "web", "music")
DATA_DIR = os.path.join(BUNDLE_DIR, "data", "music_maker")
RENDERS_DIR = os.path.join(DATA_DIR, "renders")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
HISTORY_PATH = os.path.join(DATA_DIR, "history.json")
LAST_SETTINGS_PATH = os.path.join(DATA_DIR, "last_settings.json")
PLENIO_TEMPLATES_PATH = os.path.join(BUNDLE_DIR, "data", "plenio_templates.json")
_GET_STUDIO_CONFIG = None


def _migrate_legacy_musicmaker_data() -> None:
    candidates = [
        os.path.join(APP_DIR, "..", "tA-MusicMaker", "data"),
    ]
    for cand in candidates:
        if not os.path.isdir(cand):
            continue
        for fname in ("config.json", "history.json", "last_settings.json", "plenio_templates.json"):
            src_f = os.path.join(cand, fname)
            dst_f = os.path.join(DATA_DIR, fname)
            if os.path.isfile(src_f) and not os.path.isfile(dst_f):
                try:
                    shutil.copy2(src_f, dst_f)
                except OSError:
                    pass
        break


_FORBIDDEN_LAUNCH_TOKENS = (";", "&&", "||", "|", "&", "`", "$(", "${", "<", ">")
_INLINE_EXEC_RE = re.compile(
    r"(?:^|\s)(?:eval|exec)\b|"
    r"\b(?:python\d*(?:\.\d+)?|bash|sh|zsh|dash|ksh|perl|ruby|node|php|pwsh|powershell)\b"
    r"[^\r\n]*\s-(?:[a-zA-Z]*c[a-zA-Z]*|-command|-encodedcommand)\b",
    re.IGNORECASE,
)


def _is_path_within(base_dir: str, target_path: str) -> bool:
    """Return True iff target_path resolves inside base_dir."""
    if not base_dir or not target_path:
        return False
    try:
        base_real = os.path.realpath(os.path.abspath(base_dir))
        target_real = os.path.realpath(os.path.abspath(target_path))
        return os.path.commonpath([base_real, target_real]) == base_real
    except (ValueError, OSError):
        return False


def _validate_http_url(url: str, field_name: str = "url") -> str:
    """Validate that a configured URL uses http:// or https:// without control characters."""
    val = str(url or "").strip()
    if not val:
        return ""
    if any(ch in val for ch in ("\r", "\n", "\x00")) or any(ch.isspace() for ch in val):
        raise ValueError(f"Invalid URL for {field_name}: whitespace or control characters are not allowed.")
    try:
        parsed = urllib.parse.urlparse(val)
    except Exception as exc:
        raise ValueError(f"Invalid URL for {field_name}: {exc}") from exc
    if parsed.scheme not in ("http", "https") or not parsed.netloc or not parsed.hostname:
        raise ValueError(f"Invalid URL for {field_name}: only http:// and https:// are allowed.")
    return val


def _validate_launch_command(cmd: str) -> str:
    """Reject control characters, shell injection operators, and inline code flags in launch commands."""
    val = str(cmd or "").strip()
    if not val:
        return ""
    if (
        any(ch in val for ch in ("\r", "\n", "\x00"))
        or any(tok in val for tok in _FORBIDDEN_LAUNCH_TOKENS)
        or _INLINE_EXEC_RE.search(val)
    ):
        raise ValueError(
            "Invalid characters or inline execution flags in start command (shell operators and -c/eval/exec are not allowed)."
        )
    return val


def init_module(data_root: str, bundle_dir: str, get_studio_config=None) -> None:
    global BUNDLE_DIR, APP_DIR, WEB_DIR, DATA_DIR, RENDERS_DIR
    global CONFIG_PATH, HISTORY_PATH, LAST_SETTINGS_PATH, PLENIO_TEMPLATES_PATH
    global _GET_STUDIO_CONFIG

    BUNDLE_DIR = bundle_dir
    APP_DIR = os.path.dirname(data_root) if data_root else bundle_dir
    WEB_DIR = os.path.join(bundle_dir, "web", "music")
    DATA_DIR = os.path.join(data_root, "music_maker")
    RENDERS_DIR = os.path.join(DATA_DIR, "renders")
    CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
    HISTORY_PATH = os.path.join(DATA_DIR, "history.json")
    LAST_SETTINGS_PATH = os.path.join(DATA_DIR, "last_settings.json")
    _GET_STUDIO_CONFIG = get_studio_config

    os.makedirs(RENDERS_DIR, exist_ok=True)
    _migrate_legacy_musicmaker_data()

    for c in (
        os.path.join(DATA_DIR, "plenio_templates.json"),
        os.path.join(data_root, "plenio_templates.json"),
        os.path.join(bundle_dir, "data", "plenio_templates.json"),
    ):
        if os.path.isfile(c):
            PLENIO_TEMPLATES_PATH = c
            break

    saved_cfg = load_json(CONFIG_PATH, {})
    if isinstance(saved_cfg, dict):
        STATE["config"].update(saved_cfg)
    if _GET_STUDIO_CONFIG:
        try:
            scfg = _GET_STUDIO_CONFIG() or {}
            if scfg.get("comfy_url"):
                STATE["config"]["comfy_url"] = scfg["comfy_url"]
            if scfg.get("language") and "language" not in saved_cfg:
                STATE["config"]["language"] = scfg["language"]
            if scfg.get("comfy_launch_cmd") and not STATE["config"].get("comfy_start_command"):
                STATE["config"]["comfy_start_command"] = scfg["comfy_launch_cmd"]
        except Exception:
            pass
    try:
        save_json(CONFIG_PATH, STATE["config"])
    except OSError:
        pass


DEFAULT_CONFIG = {
    "comfy_url": "http://127.0.0.1:8188",
    "workflow": "YuE2-Song.json",
    "comfy_dir": "",
    "comfy_start_command": "",
    "voice_models_dir": "",
    "theme": "dark",
    "language": "en",
    "song_subfolders": True,
}

# Node ids in YuE2-Song.json (top level defaults, updated dynamically if v1.3+ detected)
N_BRIEF, N_DRAFT_SEED, N_SHEET_TEXT, N_SHEET_SCORE, N_TAKE_SEED = 2, 5, 7, 13, 14
N_WRITER, N_PREVIEW, N_EXPORT = 4, 18, 19
N_PLAN = 8
N_WRITER_MODEL = 6
N_BEST_TAKE = 16
N_MASTER, N_MASTER_EQ, N_MASTER_LOUDNESS = 17, "17:405", "17:406"
N_COVER, N_COVER_PREVIEW, N_COVER_SEED = 21, 22, 23
N_HQ_MASTERING = 24
N_REFINE_MODEL, N_REFINE, N_STEMS = 13, 14, 1107
SHEET_KINDS = ("title", "style", "lyrics", "artwork_prompt")
EMPTY_SHEET_STATE = json.dumps({"schema": "plenio.sheet_state/1", "docs": {}}, separators=(",", ":"))
MODE_REVIEW, MODE_AUTO = "one song, stop to review", "new song every run"

PHASES = [
    ("3:", "phase.model"), ("4:", "phase.write"), ("7:", "phase.plan"), ("8:", "phase.plan"),
    ("11:", "phase.arrange"), ("15:", "phase.render"), ("16", "phase.best_take"), ("17:", "phase.master"),
    ("18", "phase.preview"), ("19", "phase.export"), ("21:", "phase.cover"),
    ("1107:", "phase.stems"), ("13", "phase.refine"), ("14", "phase.refine"),
    ("hq_stereo", "phase.master"), ("hq_sr_model", "phase.model"), ("hq_regen", "phase.refine"), ("hq_dereverb", "phase.master"),
]
AUDIO_EXT = {".flac", ".mp3", ".wav", ".ogg", ".opus", ".m4a"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}

_lock = threading.Lock()
JOBS: dict[str, dict] = {}
STATE = {"config": dict(DEFAULT_CONFIG), "last_ping": time.time(), "had_ping": False}


# ----------------------------------------------------------------- config / data

_file_io_lock = threading.Lock()
_history_lock = threading.Lock()


def load_json(path: str, default):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def save_json(path: str, data) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:6]}.tmp"
    with _file_io_lock:
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass


def config() -> dict:
    if _GET_STUDIO_CONFIG:
        try:
            scfg = _GET_STUDIO_CONFIG() or {}
            if scfg.get("comfy_url"):
                STATE["config"]["comfy_url"] = scfg["comfy_url"]
            if scfg.get("language"):
                STATE["config"]["language"] = scfg["language"]
            if scfg.get("comfy_launch_cmd") and not STATE["config"].get("comfy_start_command"):
                STATE["config"]["comfy_start_command"] = scfg["comfy_launch_cmd"]
        except Exception:
            pass
    return STATE["config"]


def _tr(en: str, de: str) -> str:
    return de if config().get("language") == "de" else en


def client() -> ComfyClient:
    return ComfyClient(config()["comfy_url"], lang=config().get("language", "en"))


def workflow_path() -> str:
    path = config()["workflow"]
    if os.path.isabs(path):
        return path
    for cand in (
        os.path.join(BUNDLE_DIR, "workflows", "music_maker", path),
        os.path.join(APP_DIR, "workflows", "music_maker", path),
        os.path.join(APP_DIR, path),
        os.path.join(BUNDLE_DIR, path),
    ):
        if os.path.isfile(cand):
            return cand
    return os.path.join(BUNDLE_DIR, "workflows", "music_maker", path)


def converter() -> WorkflowConverter:
    return WorkflowConverter(load_workflow(workflow_path()))


def get_workflow_nodes(conv: WorkflowConverter) -> dict[str, Any]:
    nodes = conv.top.nodes
    res = {
        "brief": 2, "draft_seed": 5, "writer": 4, "writer_model": 6,
        "sheet_text": 7, "plan": 8, "plan_seed": 9, "arrange": 11,
        "sheet_score": 13, "take_seed": 14, "render": 15, "best_take": 16,
        "master": 17, "master_eq": "17:405", "master_loudness": "17:406",
        "preview": 18, "export": 19, "cover": 21, "cover_preview": 22,
        "cover_seed": 23, "hq_mastering": 24, "preset": 25, "loras": 26,
        "composer": 27, "refine": 14, "refine_model": 13, "stems": 1107,
    }
    # Fallback to older 19-node layout if present
    if 19 not in nodes and 17 in nodes:
        res.update({
            "sheet_text": 6, "plan": 7, "sheet_score": 9, "take_seed": 10,
            "master": 15, "master_eq": "15:401", "master_loudness": "15:402",
            "preview": 16, "export": 17, "cover": 18, "cover_preview": 19,
        })
    for nid, node in nodes.items():
        ntype = str(node.get("type", ""))
        title = str(node.get("title", "")).lower()
        if ntype == "PlenioSongBrief":
            res["brief"] = nid
        elif ntype == "PlenioExportRelease":
            res["export"] = nid
        elif ntype == "PreviewAudio":
            res["preview"] = nid
        elif ntype == "PlenioBestTake":
            res["best_take"] = nid
        elif ntype == "PlenioWriterChoice":
            res["writer_model"] = nid
        elif ntype == "PlenioHQMastering":
            res["hq_mastering"] = nid
        elif ntype == "PlenioPreset":
            res["preset"] = nid
        elif ntype == "PlenioComposerChoice":
            res["composer"] = nid
        elif ntype == "PlenioLoras":
            res["loras"] = nid
        elif ntype == "PlenioSongSheet":
            if "score" in title:
                res["sheet_score"] = nid
            else:
                res["sheet_text"] = nid
        elif ntype in ("PlenioSeed", "SeedNode"):
            part = str(node.get("properties", {}).get("plenio_part", "")).lower()
            if "take" in part or "take" in title:
                res["take_seed"] = nid
            elif "draft" in part or "draft" in title:
                res["draft_seed"] = nid
            elif "plan" in part or "plan" in title:
                res["plan_seed"] = nid
            elif "cover" in part or "cover" in title:
                res["cover_seed"] = nid
    m_id = res["master"]
    if m_id == 15:
        res["master_eq"] = "15:401"
        res["master_loudness"] = "15:402"
    elif m_id == 17:
        res["master_eq"] = "17:405"
        res["master_loudness"] = "17:406"
    return res


# ------------------------------------------------------------------ defaults

def workflow_defaults() -> dict:
    conv = converter()
    wn = get_workflow_nodes(conv)
    brief = conv.widget_defaults(wn["brief"])
    brief.setdefault("creativity", 100)
    export = conv.widget_defaults(wn["export"])
    sheet = conv.widget_defaults(wn["sheet_text"])
    cover = conv.widget_defaults(wn["cover"])
    raw_writer = None
    writer_model = None
    if wn.get("writer_model") and wn["writer_model"] in conv.top.nodes:
        raw_writer = conv.widget_defaults(wn["writer_model"]).get("model")
        choices = get_field_choices("PlenioWriterChoice", "model")
        if choices:
            resolved = resolve_model_field_value("PlenioWriterChoice", "model", raw_writer)
            writer_model = resolved if resolved in choices else None
    elif wn.get("writer") and wn["writer"] in conv.top.nodes:
        raw_writer = conv.widget_defaults(wn["writer"]).get("clip_name")
        choices = get_field_choices("CLIPLoader", "clip_name")
        if choices:
            resolved = resolve_model_field_value("CLIPLoader", "clip_name", raw_writer)
            writer_model = resolved if resolved in choices else None
    return {
        "brief": brief,
        "draft_seed": conv.widget_defaults(wn["draft_seed"]).get("seed"),
        "export": {k: export.get(k) for k in ("folder", "naming", "collision", "flac", "mp3", "wav", "tags",
                                              "sheet_music", "sheet_music_size", "project_in_flac", "lyrics_srt",
                                              "lyrics_timing", "song_page")},
        "cover_size": cover.get("size", 1024),
        "writer_model": writer_model,
        "review": sheet.get("review"),
    }


DEFAULT_BRIEF_OPTIONS: dict[str, list[str]] = {
    "mode": [
        "new song every run",
        "one song, stop to review",
    ],
    "length": [
        "very short (about 1:00)",
        "short (about 1:30)",
        "about 2:00",
        "about 2:30",
        "standard (about 3:00)",
        "about 3:30",
        "about 4:00",
        "long (about 4:30)",
        "about 5:00",
        "very long (about 6:00)",
    ],
    "vocals": [
        "sung",
        "sparse vocals",
        "instrumental",
    ],
    "vocals.lyrics_from": [
        "written from the idea below",
        "my own, sung as written below",
    ],
    "lyrics_fidelity": [
        "standard",
        "high - best of 2 takes",
        "highest - best of 3 takes",
    ],
    "arrangement": [
        "off",
        "standard",
        "sterile",
        "unplugged",
        "varied",
        "call and response",
        "signature motif",
        "hypnotic",
        "breakdown",
        "dramatic",
        "many instruments",
        "jazz colours",
        "fantasy",
        "key change",
    ],
}


def _custom_templates_path() -> str:
    return os.path.join(DATA_DIR, "custom_templates.json")


def _load_merged_templates() -> dict:
    merged: dict = {}
    bundle_tmpls_path = os.path.join(BUNDLE_DIR, "data", "plenio_templates.json")
    for tp in (bundle_tmpls_path, PLENIO_TEMPLATES_PATH, _custom_templates_path()):
        if tp and os.path.isfile(tp):
            try:
                d = load_json(tp, {})
                if isinstance(d, dict):
                    merged.update(d)
            except Exception:
                pass
    return merged


def brief_options() -> dict:
    """Option lists for the brief's combo fields, read live from ComfyUI with offline fallbacks."""
    result: dict = {k: list(v) for k, v in DEFAULT_BRIEF_OPTIONS.items()}
    try:
        info = client().object_info("PlenioSongBrief").get("PlenioSongBrief", {})
    except ComfyError:
        info = {}
    inputs = info.get("input", {})
    if inputs:
        result["_live"] = True
    for section in ("required", "optional"):
        for name, spec in (inputs.get(section) or {}).items():
            opts = _extract_options(spec)
            if opts:
                result[name] = opts
    try:
        sr_info = client().object_info("PlenioAudioModelLoader").get("PlenioAudioModelLoader", {})
        kind_spec = (sr_info.get("input", {}).get("required") or {}).get("kind")
        if isinstance(kind_spec, list) and len(kind_spec) > 1 and isinstance(kind_spec[1], dict):
            for opt_entry in kind_spec[1].get("options") or []:
                if isinstance(opt_entry, dict) and opt_entry.get("key") == "super-resolution":
                    m_spec = (opt_entry.get("inputs", {}).get("required") or {}).get("model")
                    sr_opts = _extract_options(m_spec)
                    if sr_opts is not None:
                        result["_audio_sr_models"] = sr_opts
    except Exception:
        pass
    merged_tmpls = _load_merged_templates()
    if merged_tmpls:
        existing = list(result.get("template") or [])
        if not existing:
            result["template"] = ["none"] + sorted(merged_tmpls.keys())
        else:
            seen = set(existing)
            extras = sorted(k for k in merged_tmpls.keys() if k not in seen)
            if extras:
                # Insert custom local templates right after "none" (or at start) if not already in ComfyUI's list
                for k in extras:
                    existing.append(k)
                head = ["none"] if "none" in existing else []
                body = sorted(k for k in existing if k != "none")
                result["template"] = head + body
    return result


def _extract_options(spec):
    if not isinstance(spec, list) or not spec:
        return None
    head = spec[0]
    if isinstance(head, list):
        return [o for o in head if isinstance(o, (str, int, float))]
    if isinstance(spec[1:], list) and spec[1:] and isinstance(spec[1], dict):
        options = spec[1].get("options")
        if isinstance(options, list):
            out = []
            for o in options:
                if isinstance(o, dict) and "key" in o:
                    out.append(o["key"])
                elif isinstance(o, (str, int, float)):
                    out.append(o)
            return out
    return None


_OBJECT_INFO_CACHE: dict[str, tuple[float, dict]] = {}
CACHE_TTL = 30.0


def get_object_info(class_type: str) -> dict:
    now = time.time()
    if class_type in _OBJECT_INFO_CACHE:
        cached_time, cached_val = _OBJECT_INFO_CACHE[class_type]
        if now - cached_time < CACHE_TTL:
            return cached_val
    try:
        info = client().object_info(class_type).get(class_type, {})
        _OBJECT_INFO_CACHE[class_type] = (now, info)
        return info
    except Exception:
        if class_type in _OBJECT_INFO_CACHE:
            return _OBJECT_INFO_CACHE[class_type][1]
        return {}


def get_field_choices(class_type: str, field_name: str, node_inputs: dict | None = None) -> list[str] | None:
    info = get_object_info(class_type)
    if not info:
        return None

    req = info.get("input", {}).get("required", {})
    opt = info.get("input", {}).get("optional", {})
    spec = req.get(field_name) or opt.get(field_name)
    opts = _extract_options(spec)
    if opts is None and "." in field_name:
        parent, child = field_name.split(".", 1)
        p_spec = req.get(parent) or opt.get(parent)
        parent_val = node_inputs.get(parent) if isinstance(node_inputs, dict) else None
        if isinstance(p_spec, list) and len(p_spec) > 1 and isinstance(p_spec[1], dict):
            sub_opts: list = []
            matched_parent = False
            for o_entry in p_spec[1].get("options") or []:
                if isinstance(o_entry, dict):
                    if parent_val is not None and o_entry.get("key") != parent_val:
                        continue
                    c_spec = (o_entry.get("inputs", {}).get("required") or {}).get(child)
                    extracted = _extract_options(c_spec)
                    if extracted is not None:
                        matched_parent = True
                        sub_opts.extend(extracted)
            if matched_parent:
                opts = sub_opts
    if opts is None:
        return None
    return [str(x) for x in opts]


def _match_choice(choices: list[str], current_val: str) -> str | None:
    if not choices:
        return None

    # 1. Exact match
    if current_val in choices:
        return current_val

    norm_cur = current_val.replace("\\", "/").strip()
    norm_cur_lower = norm_cur.lower()
    base_cur = norm_cur.split("/")[-1]
    base_cur_lower = base_cur.lower()

    # 2. Path match ignoring slash direction and case
    for ch in choices:
        norm_ch = ch.replace("\\", "/").strip()
        if norm_ch.lower() == norm_cur_lower:
            return ch

    # 3. Match candidate ending with current_val
    for ch in choices:
        norm_ch = ch.replace("\\", "/").strip()
        if norm_ch.lower().endswith("/" + norm_cur_lower):
            return ch

    # 4. Basename exact match (case-sensitive)
    base_matches = []
    for ch in choices:
        norm_ch = ch.replace("\\", "/").strip()
        if norm_ch.split("/")[-1] == base_cur:
            base_matches.append(ch)

    if base_matches:
        cur_parts = norm_cur.split("/")
        if len(cur_parts) > 1:
            parent = cur_parts[-2].lower()
            for bm in base_matches:
                bm_norm = bm.replace("\\", "/").strip().lower()
                if f"/{parent}/" in f"/{bm_norm}":
                    return bm
        return base_matches[0]

    # 5. Basename case-insensitive match
    base_matches_ci = []
    for ch in choices:
        norm_ch = ch.replace("\\", "/").strip()
        if norm_ch.split("/")[-1].lower() == base_cur_lower:
            base_matches_ci.append(ch)

    if base_matches_ci:
        cur_parts = norm_cur.split("/")
        if len(cur_parts) > 1:
            parent = cur_parts[-2].lower()
            for bm in base_matches_ci:
                bm_norm = bm.replace("\\", "/").strip().lower()
                if f"/{parent}/" in f"/{bm_norm}":
                    return bm
        return base_matches_ci[0]

    return None


def resolve_model_field_value(class_type: str, field_name: str, current_val: Any,
                              node_inputs: dict | None = None) -> Any:
    if not isinstance(current_val, str) or not current_val:
        return current_val
    choices = get_field_choices(class_type, field_name, node_inputs)
    if choices:
        matched = _match_choice(choices, current_val)
        if matched is not None:
            return matched
        if class_type == "PlenioWriterChoice" and field_name == "model":
            if "auto" in current_val.lower() and current_val not in choices:
                for ch in choices:
                    if "gemma4" in ch.lower() or "e4b" in ch.lower():
                        print(f"[Model Resolver] PlenioWriterChoice fallback: '{current_val}' -> '{ch}'")
                        return ch
                if choices:
                    print(f"[Model Resolver] PlenioWriterChoice fallback: '{current_val}' -> '{choices[0]}'")
                    return choices[0]
    return current_val


def _resolved_yue2_checkpoint() -> str | None:
    """Returns the installed YuE2 checkpoint (preferring bf16 if present, else installed int8/other)."""
    candidates: list[str] = []
    for ct, field in (("PlenioModelChoice", "component.file"), ("PlenioYuE2Model", "checkpoint"), ("CheckpointLoaderSimple", "ckpt_name")):
        info = get_object_info(ct)
        req_in = (info.get("input") or {}).get("required") or {}
        opt_in = (info.get("input") or {}).get("optional") or {}
        spec = req_in.get(field) or opt_in.get(field)
        choices = spec[0] if isinstance(spec, (list, tuple)) and spec and isinstance(spec[0], list) else []
        for c in choices:
            if isinstance(c, str) and c.lower() != "auto" and "yue2" in c.lower():
                candidates.append(c)
        if candidates:
            break
    if not candidates:
        return None
    bf16 = next((c for c in candidates if "bf16" in c.lower()), None)
    return bf16 or candidates[0]


def resolve_prompt_models(prompt: dict) -> dict:
    """Inspects all nodes in the API prompt and resolves any model paths to the exact
    path format registered in the active ComfyUI instance (e.g. root vs subfolders)."""
    try:
        for node_id, node_data in prompt.items():
            if not isinstance(node_data, dict):
                continue
            class_type = node_data.get("class_type")
            inputs = node_data.get("inputs")
            if not class_type or not isinstance(inputs, dict):
                continue
            if class_type == "PlenioModelChoice" and inputs.get("component") == "yue2" and inputs.get("component.file") == "auto":
                preferred = _resolved_yue2_checkpoint()
                if preferred and "bf16" not in preferred.lower():
                    print(f"[Model Resolver] Node {node_id} (PlenioModelChoice.component.file): 'auto' -> '{preferred}'")
                    inputs["component.file"] = preferred
            if class_type == "PlenioYuE2Model" and inputs.get("checkpoint") == "auto":
                preferred = _resolved_yue2_checkpoint()
                if preferred and "bf16" not in preferred.lower():
                    print(f"[Model Resolver] Node {node_id} (PlenioYuE2Model.checkpoint): 'auto' -> '{preferred}'")
                    inputs["checkpoint"] = preferred
            for field_name, val in list(inputs.items()):
                if isinstance(val, str) and val.strip():
                    new_val = resolve_model_field_value(class_type, field_name, val, inputs)
                    if new_val != val:
                        print(f"[Model Resolver] Node {node_id} ({class_type}.{field_name}): '{val}' -> '{new_val}'")
                        inputs[field_name] = new_val
    except Exception as ex:
        print(f"[Model Resolver] Warning during model resolution: {ex}")
    return prompt


KNOWN_MODELS: dict[str, dict[str, str]] = {
    "pytorch_model.bin": {
        "name": "pytorch_model.bin",
        "url": "https://huggingface.co/woongzip1/universr-audio/resolve/main/pytorch_model.bin",
        "directory": "audio_sr",
    },
    "model_bs_roformer_ep_17_sdr_9.6568.ckpt": {
        "name": "model_bs_roformer_ep_17_sdr_9.6568.ckpt",
        "url": "https://github.com/ZFTurbo/Music-Source-Separation-Training/releases/download/v1.0.12/model_bs_roformer_ep_17_sdr_9.6568.ckpt",
        "directory": "audio_separation",
    },
    "yue2_3b_bf16.safetensors": {
        "name": "yue2_3b_bf16.safetensors",
        "url": "https://huggingface.co/Comfy-Org/YuE2/resolve/main/checkpoints/yue2_3b_bf16.safetensors",
        "directory": "checkpoints",
    },
    "yue2_3b_int8_convrot.safetensors": {
        "name": "yue2_3b_int8_convrot.safetensors",
        "url": "https://huggingface.co/Comfy-Org/YuE2/resolve/main/checkpoints/yue2_3b_int8_convrot.safetensors",
        "directory": "checkpoints",
    },
    "ar_lora_inst_v3abc_comfyui.safetensors": {
        "name": "ar_lora_inst_v3abc_comfyui.safetensors",
        "url": "https://huggingface.co/Mothersuperior/YuE2-instrumental-cot-full-loras/resolve/947f2f4b28978b2b6c3e316e6a87925c76bf3c4b/ar_lora_inst_v3abc_comfyui.safetensors",
        "directory": "loras",
    },
    "gemma4_e4b_it_fp8_scaled.safetensors": {
        "name": "gemma4_e4b_it_fp8_scaled.safetensors",
        "url": "https://huggingface.co/Comfy-Org/gemma-4/resolve/main/text_encoders/gemma4_e4b_it_fp8_scaled.safetensors",
        "directory": "text_encoders",
    },
    "gemma-4-12b-it-qat-ud-q4_k_xl.gguf": {
        "name": "gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",
        "url": "https://huggingface.co/unsloth/gemma-4-12B-it-qat-GGUF/resolve/main/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf",
        "directory": "LLM",
    },
    "gemma-4-12b-it-q6_k.gguf": {
        "name": "gemma-4-12b-it-Q6_K.gguf",
        "url": "https://huggingface.co/unsloth/gemma-4-12b-it-GGUF/resolve/main/gemma-4-12b-it-Q6_K.gguf",
        "directory": "LLM",
    },
    "flux-2-klein-4b.safetensors": {
        "name": "flux-2-klein-4b.safetensors",
        "url": "https://huggingface.co/Comfy-Org/flux2-klein/resolve/main/split_files/diffusion_models/flux-2-klein-4b.safetensors",
        "directory": "diffusion_models",
    },
    "qwen_3_4b.safetensors": {
        "name": "qwen_3_4b.safetensors",
        "url": "https://huggingface.co/Comfy-Org/flux2-klein/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors",
        "directory": "text_encoders",
    },
    "flux2-vae.safetensors": {
        "name": "flux2-vae.safetensors",
        "url": "https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors",
        "directory": "vae",
    },
}


def get_known_models() -> dict[str, dict[str, str]]:
    out = {k.lower(): dict(v) for k, v in KNOWN_MODELS.items()}
    try:
        wf = converter().workflow
        all_nodes = list(wf.get("nodes") or [])
        for sub in (wf.get("definitions", {}).get("subgraphs") or []):
            if isinstance(sub, dict):
                all_nodes.extend(sub.get("nodes") or [])
        for n in all_nodes:
            if not isinstance(n, dict):
                continue
            for m in (n.get("properties", {}).get("models") or []):
                if isinstance(m, dict) and m.get("name") and m.get("url") and m.get("directory"):
                    base = str(m["name"]).replace("\\", "/").strip().split("/")[-1]
                    out[base.lower()] = {
                        "name": base,
                        "url": str(m["url"]).strip(),
                        "directory": str(m["directory"]).strip(),
                    }
    except Exception:
        pass
    return out


_WSL_DISTROS_CACHE: list[str] | None = None


def _get_wsl_distros() -> list[str]:
    global _WSL_DISTROS_CACHE
    if _WSL_DISTROS_CACHE is not None:
        return _WSL_DISTROS_CACHE
    if os.name != "nt":
        _WSL_DISTROS_CACHE = []
        return _WSL_DISTROS_CACHE
    try:
        flags = 0x08000000  # CREATE_NO_WINDOW
        res = subprocess.run(["wsl", "-l", "-q"], capture_output=True, timeout=5, creationflags=flags)
        raw = res.stdout.replace(b"\x00", b"").decode("utf-8", errors="ignore")
        _WSL_DISTROS_CACHE = [line.strip() for line in raw.splitlines() if line.strip()]
    except Exception:
        _WSL_DISTROS_CACHE = []
    return _WSL_DISTROS_CACHE


def _to_local_windows_path(raw_path: str) -> str | None:
    if not raw_path or not isinstance(raw_path, str):
        return None
    p = raw_path.strip()
    if not p:
        return None

    # 1. Native Windows path or UNC path
    if (len(p) >= 2 and p[1] == ":") or p.startswith("\\\\"):
        norm = os.path.normpath(p)
        if os.path.isdir(norm) or os.path.isdir(os.path.dirname(norm)):
            return norm

    # 2. WSL /mnt/<drive>/... path
    if p.startswith("/mnt/") and len(p) >= 7 and p[6] == "/":
        drive = p[5].upper()
        rest = p[7:].replace("/", "\\")
        norm = os.path.normpath(f"{drive}:\\{rest}")
        if os.path.isdir(norm) or os.path.isdir(os.path.dirname(norm)):
            return norm

    # 3. Linux path inside WSL -> \\wsl.localhost\<distro>\...
    if p.startswith("/"):
        for distro in _get_wsl_distros():
            unc = os.path.normpath(f"\\\\wsl.localhost\\{distro}" + p.replace("/", "\\"))
            if os.path.isdir(unc) or os.path.isdir(os.path.dirname(unc)):
                return unc

    return None


def _rewrite_hf_endpoint(url: str) -> str:
    """Rewrites huggingface.co URLs to HF_ENDPOINT when configured."""
    endpoint = (os.environ.get("HF_ENDPOINT") or "").strip().rstrip("/")
    if (
        endpoint
        and endpoint.startswith(("https://", "http://"))
        and url.startswith("https://huggingface.co/")
    ):
        return endpoint + url[len("https://huggingface.co"):]
    return url


def _is_dir_writable(path: str) -> bool:
    """Reliably tests whether a directory (including WSL UNC shares) is writable."""
    if not path or not os.path.isdir(path):
        return False
    probe = os.path.join(path, f".ta_write_probe_{os.getpid()}_{threading.get_ident()}.tmp")
    try:
        with open(probe, "wb") as f:
            f.write(b"")
        return True
    except OSError:
        return False
    finally:
        try:
            if os.path.exists(probe):
                os.remove(probe)
        except OSError:
            pass


_YUE2_STANDARD_LAYERS = 28
_YUE2_MUSIC_LAYER_RE = re.compile(r"^model\.layers\.(\d+)\.")
_YUE2_TEXT_LAYER_RE = re.compile(r"^text_encoders\.model\.layers\.(\d+)\.")


def _inspect_yue2_checkpoint_depth(path: str) -> dict[str, Any] | None:
    """Reads a .safetensors header to detect YuE2 layer counts without loading weights."""
    if not path or not path.lower().endswith(".safetensors") or not os.path.isfile(path):
        return None
    try:
        with open(path, "rb") as f:
            raw_len = f.read(8)
            if len(raw_len) < 8:
                return None
            header_len = struct.unpack("<Q", raw_len)[0]
            if header_len == 0 or header_len > 32 * 1024 * 1024:
                return None
            header_bytes = f.read(header_len)
        header = json.loads(header_bytes.decode("utf-8"))
    except Exception:
        return None

    if not isinstance(header, dict):
        return None

    max_music = -1
    max_text = -1
    for key in header.keys():
        if key == "__metadata__":
            continue
        m_music = _YUE2_MUSIC_LAYER_RE.match(key)
        if m_music:
            idx = int(m_music.group(1))
            if idx > max_music:
                max_music = idx
            continue
        m_text = _YUE2_TEXT_LAYER_RE.match(key)
        if m_text:
            idx = int(m_text.group(1))
            if idx > max_text:
                max_text = idx

    music_layers = max_music + 1 if max_music >= 0 else 0
    text_layers = max_text + 1 if max_text >= 0 else 0
    if music_layers == 0 and text_layers == 0:
        return None

    fname = os.path.basename(path)
    warning = ""
    severity = "ok"
    if music_layers > 0 and text_layers > 0 and music_layers != text_layers:
        severity = "error"
        warning = _tr(
            f"{fname}: music side has {music_layers} layers, text side has {text_layers} layers (mismatched YuE2 checkpoint).",
            f"{fname}: Musik-Teil hat {music_layers} Layer, Text-Teil hat {text_layers} Layer (inkonsistenter YuE2-Checkpoint).",
        )
    elif music_layers > _YUE2_STANDARD_LAYERS:
        severity = "warning"
        warning = _tr(
            f"{fname}: {music_layers} layers detected (e.g. YuE2-4.6B). ComfyUI up to 0.47 only builds {_YUE2_STANDARD_LAYERS} layers and silently drops the rest unless Plenio 2.0.4+ / depth-aware ComfyUI is used.",
            f"{fname}: {music_layers} Layer erkannt (z. B. YuE2-4.6B). ComfyUI bis 0.47 baut standardmäßig nur {_YUE2_STANDARD_LAYERS} Layer auf und verwirft die übrigen stillschweigend, sofern kein Plenio 2.0.4+ / tiefenfähiges ComfyUI genutzt wird.",
        )
    elif 0 < music_layers < _YUE2_STANDARD_LAYERS:
        severity = "warning"
        warning = _tr(
            f"{fname}: only {music_layers} layers detected (expected {_YUE2_STANDARD_LAYERS} for YuE2-3B).",
            f"{fname}: nur {music_layers} Layer erkannt (erwartet {_YUE2_STANDARD_LAYERS} für YuE2-3B).",
        )

    return {
        "file": fname,
        "music_layers": music_layers,
        "text_layers": text_layers,
        "severity": severity,
        "message": warning,
    }


def _scan_yue2_checkpoint_depths() -> list[dict[str, Any]]:
    """Scans local ComfyUI checkpoints folders for YuE2 checkpoints with non-standard layer depths."""
    warnings: list[dict[str, Any]] = []
    seen_files: set[str] = set()
    dirs: list[str] = []
    try:
        fp = client().folder_paths()
        if isinstance(fp, dict):
            for raw in (fp.get("checkpoints") or []):
                win = _to_local_windows_path(str(raw))
                if win and os.path.isdir(win) and win not in dirs:
                    dirs.append(win)
    except Exception:
        pass
    comfy_dir = (config().get("comfy_dir") or "").strip()
    if comfy_dir:
        for sub in (os.path.join(comfy_dir, "models", "checkpoints"), os.path.join(comfy_dir, "ComfyUI", "models", "checkpoints")):
            if os.path.isdir(sub) and sub not in dirs:
                dirs.append(sub)

    for d in dirs:
        try:
            for entry in os.scandir(d):
                if not entry.is_file():
                    continue
                low = entry.name.lower()
                if not low.endswith(".safetensors") or "yue2" not in low or low in seen_files:
                    continue
                seen_files.add(low)
                info = _inspect_yue2_checkpoint_depth(entry.path)
                if info and info.get("message"):
                    warnings.append(info)
        except OSError:
            continue
    return warnings


def _resolve_writable_model_dir(category: str) -> str | None:
    candidates: list[str] = []
    try:
        fp = client().folder_paths()
        if isinstance(fp, dict):
            cat_paths = fp.get(category)
            if isinstance(cat_paths, list):
                candidates.extend(str(x) for x in cat_paths if x)
            for ckpt_dir in (fp.get("checkpoints") or []):
                if isinstance(ckpt_dir, str) and ckpt_dir.strip():
                    parent = ckpt_dir.rstrip("/\\").rsplit("/", 1)[0].rsplit("\\", 1)[0]
                    if parent:
                        sep = "/" if "/" in ckpt_dir else "\\"
                        candidates.append(f"{parent}{sep}{category}")
    except Exception:
        pass

    comfy_dir = (config().get("comfy_dir") or "").strip()
    if comfy_dir:
        candidates.append(os.path.join(comfy_dir, "models", category))
        candidates.append(os.path.join(comfy_dir, "ComfyUI", "models", category))

    for cand in candidates:
        win_dir = _to_local_windows_path(cand)
        if win_dir:
            try:
                os.makedirs(win_dir, exist_ok=True)
                if _is_dir_writable(win_dir):
                    return win_dir
            except OSError:
                continue
    return None


def _download_missing_model(model_info: dict[str, str], job: dict) -> str:
    filename = model_info["name"]
    raw_url = model_info["url"]
    url = _rewrite_hf_endpoint(raw_url)
    category = model_info["directory"]

    target_dir = _resolve_writable_model_dir(category)
    if not target_dir:
        raise ComfyError(_tr(
            f"Required model '{filename}' is missing in ComfyUI (models/{category}) and no writable local folder was found (read-only mount or inaccessible). Please download it from: {url}",
            f"Das benötigte Modell „{filename}“ fehlt in ComfyUI (models/{category}) und es wurde kein beschreibbarer lokaler Ordner gefunden (Schreibschutz oder nicht erreichbar). Bitte manuell herunterladen von: {url}",
        ))

    dest_path = os.path.join(target_dir, filename)
    if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
        return dest_path

    part_path = dest_path + ".part"
    prev_phase = job.get("phase", "phase.preparing")
    job["phase"] = "phase.downloading_model"
    job["detail"] = f"{filename} (0 MB)"
    print(f"[Model Downloader] Downloading '{filename}' from {url} -> {dest_path}")

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "tA-MusicMaker/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            total_bytes = int(resp.headers.get("Content-Length") or 0)
            bytes_done = 0
            with open(part_path, "wb") as f:
                while True:
                    if job.get("cancel"):
                        raise ComfyError(_tr("Cancelled.", "Abgebrochen."))
                    chunk = resp.read(256 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    bytes_done += len(chunk)
                    mb_done = bytes_done / (1024 * 1024)
                    if total_bytes > 0:
                        mb_total = total_bytes / (1024 * 1024)
                        pct = int((bytes_done / total_bytes) * 100)
                        job["detail"] = f"{filename} ({mb_done:.0f} / {mb_total:.0f} MB · {pct}%)"
                        job["progress"] = round(min(bytes_done / total_bytes, 0.99), 4)
                    else:
                        job["detail"] = f"{filename} ({mb_done:.1f} MB)"
        os.replace(part_path, dest_path)
        print(f"[Model Downloader] Successfully downloaded '{filename}' ({bytes_done} bytes).")
    except ComfyError:
        try:
            if os.path.exists(part_path):
                os.remove(part_path)
        except OSError:
            pass
        raise
    except Exception as err:
        try:
            if os.path.exists(part_path):
                os.remove(part_path)
        except OSError:
            pass
        raise ComfyError(_tr(
            f"Failed to download model '{filename}': {err}",
            f"Fehler beim automatischen Herunterladen von „{filename}“: {err}",
        )) from err
    finally:
        job["detail"] = ""
        job["phase"] = prev_phase

    return dest_path


def ensure_prompt_models(prompt: dict, job: dict) -> None:
    """Checks if any model required by the prompt is missing in ComfyUI and automatically
    downloads it into the appropriate ComfyUI models/<category> directory before execution."""
    known = get_known_models()
    downloaded_any = False

    for node_id, node_data in prompt.items():
        if not isinstance(node_data, dict):
            continue
        class_type = node_data.get("class_type")
        inputs = node_data.get("inputs")
        if not class_type or not isinstance(inputs, dict):
            continue

        for field_name, val in list(inputs.items()):
            if not isinstance(val, str) or not val.strip():
                continue
            base_lower = val.replace("\\", "/").strip().split("/")[-1].lower()
            if base_lower not in known:
                continue

            choices = get_field_choices(class_type, field_name, inputs)
            if choices is not None and _match_choice(choices, val) is None:
                # Re-check with fresh object_info in case the file was just placed there
                _OBJECT_INFO_CACHE.pop(class_type, None)
                choices = get_field_choices(class_type, field_name, inputs)
                if choices is not None and _match_choice(choices, val) is None:
                    model_info = known[base_lower]
                    _download_missing_model(model_info, job)
                    downloaded_any = True
                    _OBJECT_INFO_CACHE.pop(class_type, None)
                    fresh_choices = get_field_choices(class_type, field_name, inputs) or []
                    matched = _match_choice(fresh_choices, val) or _match_choice(fresh_choices, model_info["name"])
                    inputs[field_name] = matched if matched is not None else model_info["name"]

    if downloaded_any:
        _OBJECT_INFO_CACHE.clear()


# --------------------------------------------------------------- prompt building

_CREATIVITY_ANCHORS: dict[str, dict[int, tuple[float, float, int]]] = {
    "writer": {
        0: (0.60, 0.95, 64),
        50: (0.80, 0.95, 64),
        100: (1.00, 0.95, 64),
        200: (1.10, 0.95, 64),
    },
    "arrangement": {
        0: (0.55, 0.95, 64),
        50: (0.70, 0.95, 64),
        100: (0.90, 0.95, 64),
        200: (1.00, 0.95, 64),
    },
    "plan": {
        0: (0.55, 0.85, 20),
        50: (0.70, 0.90, 30),
        100: (0.92, 0.95, 50),
        200: (1.00, 0.96, 64),
    },
    "take": {
        0: (0.90, 0.92, 60),
        50: (1.00, 0.95, 100),
        100: (1.10, 0.97, 150),
        200: (1.15, 0.98, 200),
    },
    "ace_score": {
        0: (0.55, 0.85, 20),
        50: (0.70, 0.90, 30),
        100: (0.85, 0.94, 45),
        200: (0.95, 0.955, 60),
    },
    "ace_plan": {
        0: (0.80, 0.85, 20),
        50: (1.00, 0.90, 30),
        100: (1.05, 0.92, 40),
        200: (1.10, 0.94, 50),
    },
    "ace_take": {
        0: (0.85, 0.92, 60),
        50: (1.00, 0.95, 100),
        100: (1.07, 0.965, 130),
        200: (1.12, 0.975, 170),
    },
}


def _extract_creativity(brief: dict | None) -> int:
    if not isinstance(brief, dict):
        return 100
    val = brief.get("creativity")
    if val is None or str(val).strip() == "":
        return 100
    try:
        return max(0, min(200, round(float(val))))
    except (TypeError, ValueError):
        return 100


def _creativity_sampling(creativity: int, stage: str) -> tuple[float, float, int]:
    val = max(0, min(200, int(creativity)))
    anchors = _CREATIVITY_ANCHORS.get(stage) or _CREATIVITY_ANCHORS["take"]
    points = sorted(anchors)
    low = max(p for p in points[:-1] if p <= val)
    high = points[points.index(low) + 1]
    share = (val - low) / (high - low)
    a_t, a_p, a_k = anchors[low]
    b_t, b_p, b_k = anchors[high]
    return (
        round(a_t + (b_t - a_t) * share, 3),
        round(a_p + (b_p - a_p) * share, 3),
        round(a_k + (b_k - a_k) * share),
    )


def _brief_supports_creativity() -> bool:
    info = get_object_info("PlenioSongBrief")
    if not info:
        return False
    inp = info.get("input") or {}
    return "creativity" in (inp.get("required") or {}) or "creativity" in (inp.get("optional") or {})


_LOCAL_ONLY_TEMPLATES = {"folk/viking-dark-nordic-vocal"}

PLENIO_QUALITY_PRESETS: dict[str, dict[str, Any]] = {
    "draft": {"abc_loop": 1, "yue2_steps": 16, "lyrics_fidelity": "standard", "hq_mastering": False},
    "standard": {"abc_loop": 3, "yue2_steps": 32, "lyrics_fidelity": "standard", "hq_mastering": False},
    "high": {"abc_loop": 3, "yue2_steps": 48, "lyrics_fidelity": "high - best of 2 takes", "hq_mastering": False},
    "ultra": {"abc_loop": 4, "yue2_steps": 64, "lyrics_fidelity": "highest - best of 3 takes", "hq_mastering": True},
}

ACE_FLASH_QUALITY_PRESETS: dict[str, dict[str, int]] = {
    "draft": {"steps": 12, "abc_loop_depth": 1, "enc_loop_depth": 1},
    "standard": {"steps": 20, "abc_loop_depth": 3, "enc_loop_depth": 2},
    "high": {"steps": 32, "abc_loop_depth": 4, "enc_loop_depth": 3},
    "ultra": {"steps": 48, "abc_loop_depth": 5, "enc_loop_depth": 4},
}


def _coerce_brief(brief: dict) -> dict:
    out = {}
    supports_creativity = _brief_supports_creativity()
    for key, value in (brief or {}).items():
        if value is None:
            continue
        if key == "template" and (value in _LOCAL_ONLY_TEMPLATES or value in load_json(_custom_templates_path(), {})):
            value = "none"
        if key == "creativity":
            if not supports_creativity:
                continue
            try:
                value = max(0, min(200, int(round(float(value)))))
            except (TypeError, ValueError):
                continue
        if key == "genre_closeness":
            try:
                value = int(value)
            except (TypeError, ValueError):
                continue
        if key == "abc_loop":
            try:
                value = max(1, min(10, int(value)))
            except (TypeError, ValueError):
                continue
        if key == "yue2_steps":
            try:
                value = max(4, min(128, int(value)))
            except (TypeError, ValueError):
                continue
        if key == "lines_under_singing":
            value = bool(value)
        if key in (
            "tempo", "description", "genre", "mood", "key", "meter",
            "vocals.theme", "vocals.language", "vocals.voice",
            "vocals.lyrics_from", "vocals.lyrics", "lyrics_fidelity", "vocals"
        ) and not isinstance(value, str):
            value = str(value)
        out[key] = value
    return out


def _inject_audio_hq_nodes(prompt: dict, hq_cfg: dict, options: dict) -> None:
    """Dynamically wires Plenio Audio HQ stages (HQ 1 Stereo Cleanup, HQ 2 Regenerate Highs,
    HQ 3 De-Reverb) before Mastering when supported by the connected ComfyUI installation."""
    if not hq_cfg:
        return
    stereo_on = bool(hq_cfg.get("stereo_enabled", False))
    regen_on = bool(hq_cfg.get("regen_enabled", False))
    derev_on = bool(hq_cfg.get("dereverb_enabled", False))
    if not (stereo_on or regen_on or derev_on):
        return

    # Check if modern Plenio 1.3 subgraph Master nodes (17:401, 17:403, 17:404) are already present
    if "17:401" in prompt and "17:403" in prompt:
        if stereo_on:
            st_preset = hq_cfg.get("stereo_preset") or "auto - from the song's genre"
            prompt["17:401"]["inputs"]["preset"] = st_preset
            if st_preset.startswith("custom"):
                prompt["17:401"]["inputs"]["preset.side_highcut_hz"] = float(hq_cfg.get("stereo_highcut_hz", 10500.0))
                prompt["17:401"]["inputs"]["preset.side_cleanup"] = float(hq_cfg.get("stereo_cleanup", 0.65))
                prompt["17:401"]["inputs"]["preset.warmth"] = float(hq_cfg.get("stereo_warmth", 0.18))
        if regen_on:
            rg_preset = hq_cfg.get("regen_preset") or "auto - from the song's genre"
            prompt["17:403"]["inputs"]["preset"] = rg_preset
            prompt["17:403"]["inputs"]["seed"] = int(hq_cfg.get("regen_seed", 0))
            prompt["17:403"]["inputs"]["model_steps"] = int(hq_cfg.get("regen_steps", 4))
            if rg_preset.startswith("custom"):
                prompt["17:403"]["inputs"]["preset.from_hz"] = float(hq_cfg.get("regen_from_hz", 8200.0))
                prompt["17:403"]["inputs"]["preset.new_share"] = float(hq_cfg.get("regen_new_share", 0.85))
                prompt["17:403"]["inputs"]["preset.level_match"] = float(hq_cfg.get("regen_level_match", 0.90))
        if derev_on and "17:404" in prompt:
            dr_preset = hq_cfg.get("dereverb_preset") or "auto - from the song's genre"
            prompt["17:404"]["inputs"]["preset"] = dr_preset
            if dr_preset.startswith("custom"):
                prompt["17:404"]["inputs"]["preset.dereverb"] = float(hq_cfg.get("dereverb_amount", 0.35))
                prompt["17:404"]["inputs"]["preset.phase_lock"] = float(hq_cfg.get("dereverb_phase_lock", 0.35))
        return

    # Fallback for older workflows: dynamically inject top-level HQ nodes before Mastering / Export
    target_eq = "15:401" if "15:401" in prompt else "17:405"
    if target_eq in prompt and "audio" in prompt[target_eq].get("inputs", {}):
        cur_audio = prompt[target_eq]["inputs"]["audio"]
        downstream = [(target_eq, "audio")]
    elif "17" in prompt and "audio" in prompt["17"].get("inputs", {}):
        cur_audio = prompt["17"]["inputs"]["audio"]
        downstream = [("17", "audio")]
        if "16" in prompt and "audio" in prompt["16"].get("inputs", {}):
            downstream.append(("16", "audio"))
    elif "19" in prompt and "audio" in prompt["19"].get("inputs", {}):
        cur_audio = prompt["19"]["inputs"]["audio"]
        downstream = [("19", "audio")]
        if "18" in prompt and "audio" in prompt["18"].get("inputs", {}):
            downstream.append(("18", "audio"))
    else:
        return

    brief_nid = "2"
    if stereo_on and get_object_info("PlenioHQStereoCleanup"):
        st_preset = hq_cfg.get("stereo_preset") or "auto - from the song's genre"
        st_inputs: dict[str, Any] = {
            "audio": cur_audio,
            "brief": [brief_nid, 0],
            "preset": st_preset,
        }
        if st_preset.startswith("custom"):
            st_inputs["preset.side_highcut_hz"] = float(hq_cfg.get("stereo_highcut_hz", 10500.0))
            st_inputs["preset.side_cleanup"] = float(hq_cfg.get("stereo_cleanup", 0.65))
            st_inputs["preset.warmth"] = float(hq_cfg.get("stereo_warmth", 0.18))
        prompt["hq_stereo"] = {"class_type": "PlenioHQStereoCleanup", "inputs": st_inputs}
        cur_audio = ["hq_stereo", 0]

    if regen_on and get_object_info("PlenioHQRegenerateHighs"):
        sr_model = (options.get("refine_cfg") or {}).get("model") or "pytorch_model.bin"
        prompt["hq_sr_model"] = {
            "class_type": "PlenioAudioModelLoader",
            "inputs": {"kind": "super-resolution", "kind.model": sr_model},
        }
        rg_preset = hq_cfg.get("regen_preset") or "auto - from the song's genre"
        rg_inputs: dict[str, Any] = {
            "audio": cur_audio,
            "hq_mastering": True,
            "model": ["hq_sr_model", 0],
            "brief": [brief_nid, 0],
            "preset": rg_preset,
            "seed": int(hq_cfg.get("regen_seed", 0)),
            "model_steps": int(hq_cfg.get("regen_steps", 4)),
        }
        if rg_preset.startswith("custom"):
            rg_inputs["preset.from_hz"] = float(hq_cfg.get("regen_from_hz", 8200.0))
            rg_inputs["preset.new_share"] = float(hq_cfg.get("regen_new_share", 0.85))
            rg_inputs["preset.level_match"] = float(hq_cfg.get("regen_level_match", 0.90))
        prompt["hq_regen"] = {"class_type": "PlenioHQRegenerateHighs", "inputs": rg_inputs}
        cur_audio = ["hq_regen", 0]

    if derev_on and get_object_info("PlenioHQDeReverb"):
        dr_preset = hq_cfg.get("dereverb_preset") or "auto - from the song's genre"
        dr_inputs: dict[str, Any] = {
            "audio": cur_audio,
            "brief": [brief_nid, 0],
            "preset": dr_preset,
        }
        if dr_preset.startswith("custom"):
            dr_inputs["preset.dereverb"] = float(hq_cfg.get("dereverb_amount", 0.35))
            dr_inputs["preset.phase_lock"] = float(hq_cfg.get("dereverb_phase_lock", 0.35))
        prompt["hq_dereverb"] = {"class_type": "PlenioHQDeReverb", "inputs": dr_inputs}
        cur_audio = ["hq_dereverb", 0]

    for nid, inp_name in downstream:
        prompt[nid]["inputs"][inp_name] = cur_audio


def build_render_prompt(conv: WorkflowConverter, req: dict, auto: bool) -> dict:
    wn = get_workflow_nodes(conv)
    options = req.get("options") or {}
    raw_brief = req.get("brief") or {}
    creativity = _extract_creativity(raw_brief)
    brief = _coerce_brief(raw_brief)
    brief["mode"] = MODE_AUTO if auto else brief.get("mode") or MODE_REVIEW

    quality_preset = str(options.get("quality_preset") or "").strip().lower()
    preset_cfg = PLENIO_QUALITY_PRESETS.get(quality_preset)
    if preset_cfg:
        brief["abc_loop"] = preset_cfg["abc_loop"]
        brief["yue2_steps"] = preset_cfg["yue2_steps"]
        brief["lyrics_fidelity"] = preset_cfg["lyrics_fidelity"]

    sheet = req.get("sheet") or {}
    rnd = lambda: random.randint(1, 2**53 - 1)  # noqa: E731

    w_temp, w_top_p, w_top_k = _creativity_sampling(creativity, "writer")
    p_temp, p_top_p, p_top_k = _creativity_sampling(creativity, "plan")
    t_temp, t_top_p, t_top_k = _creativity_sampling(creativity, "take")

    overrides: dict = {
        wn["brief"]: brief,
        "4:503": {"sampling_mode.temperature": w_temp, "sampling_mode.top_p": w_top_p, "sampling_mode.top_k": w_top_k},
        "7:701": {"temperature": p_temp, "top_p": p_top_p, "top_k": p_top_k},
        "8:701": {"temperature": p_temp, "top_p": p_top_p, "top_k": p_top_k},
        "11:801": {"temperature": t_temp, "top_p": t_top_p, "top_k": t_top_k},
        "15:801": {"temperature": t_temp, "top_p": t_top_p, "top_k": t_top_k},
    }
    draft_seed = req.get("draft_seed")
    overrides[wn["draft_seed"]] = {"seed": rnd() if (auto or draft_seed in (None, "")) else int(draft_seed)}
    take_seed = req.get("take_seed")
    overrides[wn["take_seed"]] = {"seed": rnd() if take_seed in (None, "") else int(take_seed)}

    unlinks: dict = {}
    score_doc = str(sheet.get("score") or "").strip()
    if score_doc:
        overrides[wn["sheet_score"]] = {
            "review": "continue",
            "sheet_state": json.dumps({"schema": "plenio.sheet_state/1", "docs": {"score": {"state": "manual", "text": score_doc}}}, ensure_ascii=False, separators=(",", ":")),
        }
        unlinks[wn["sheet_score"]] = ["score"]
    else:
        overrides[wn["sheet_score"]] = {"review": "continue", "sheet_state": EMPTY_SHEET_STATE}

    plan_ov: dict[str, Any] = {}
    plan_seed = req.get("plan_seed")
    if auto or "plan_seed" in req:
        seed_val = int(plan_seed) if (plan_seed not in (None, "") and not auto) else rnd()
        plan_ov["seed"] = seed_val
        if wn.get("plan_seed") and wn["plan_seed"] in conv.top.nodes:
            overrides[wn["plan_seed"]] = {"seed": seed_val}

    engine_opt = str(options.get("engine") or "yue2")
    abc_composer = "ACE Music v1 Flash" if engine_opt == "yue2_ace" else "YuE2"
    if abc_composer == "ACE Music v1 Flash" and not _check_ace_flash_model()[0]:
        abc_composer = "YuE2"
    plan_ov["composer"] = abc_composer
    if preset_cfg:
        plan_ov["abc_loop"] = preset_cfg["abc_loop"]
        overrides[wn["render"]] = {"steps": preset_cfg["yue2_steps"]}
    if plan_ov:
        overrides[wn["plan"]] = plan_ov

    sheet_states = req.get("sheet_states")
    if isinstance(sheet_states, dict):
        docs: dict = {}
        for kind in SHEET_KINDS:
            st = sheet_states.get(kind, "auto")
            txt = str(sheet.get(kind) or "").strip()
            if st == "manual":
                if not auto and kind in ("title", "style", "lyrics") and not txt:
                    raise ConversionError(_tr(
                        f"Manual field '{kind}' is empty. Enter text or switch it back to auto.",
                        f"Das manuelle Feld „{kind}“ ist leer. Bitte Text eingeben oder zurück auf Auto stellen.",
                    ))
                if txt or not auto:
                    docs[kind] = {"state": "manual", "text": txt}
            elif not auto and txt:
                # Draft already present in the editor: freeze it for this render so the writer need not run twice.
                docs[kind] = {"state": "manual", "text": txt}
        overrides[wn["sheet_text"]] = {
            "review": "continue",
            "sheet_state": json.dumps({"schema": "plenio.sheet_state/1", "docs": docs}, ensure_ascii=False,
                                      separators=(",", ":")),
        }
        if docs:
            unlinks[wn["sheet_text"]] = list(docs.keys())
    elif auto:
        overrides[wn["sheet_text"]] = {"review": "continue", "sheet_state": EMPTY_SHEET_STATE}
    else:
        docs = {kind: {"state": "manual", "text": str(sheet.get(kind) or "")} for kind in SHEET_KINDS
                if kind in sheet}
        if not sheet.get("title") or not sheet.get("lyrics") or not sheet.get("style"):
            raise ConversionError(_tr(
                "Title, style, and lyrics must be filled in before rendering.",
                "Titel, Stil und Songtext müssen ausgefüllt sein, bevor gerendert wird.",
            ))
        overrides[wn["sheet_text"]] = {
            "review": "continue",
            "sheet_state": json.dumps({"schema": "plenio.sheet_state/1", "docs": docs}, ensure_ascii=False,
                                      separators=(",", ":")),
        }
        unlinks[wn["sheet_text"]] = [k for k in docs]

    export = {k: v for k, v in (options.get("export") or {}).items() if v is not None}
    for key in ("flac", "mp3", "wav", "project_in_flac", "lyrics_srt", "song_page"):
        if key in export:
            export[key] = bool(export[key])
    if "lyrics_timing" not in export:
        export["lyrics_timing"] = "the song"
    if "song_page" not in export:
        export["song_page"] = False
    overrides[wn["export"]] = export

    if options.get("writer_model"):
        if wn.get("writer_model") and wn["writer_model"] in conv.top.nodes:
            overrides[wn["writer_model"]] = {"model": options["writer_model"]}
        overrides[wn["writer"]] = {"clip_name": options["writer_model"]}

    outputs = [wn["preview"], wn["export"]]
    modes: dict = {}
    if options.get("cover"):
        modes[wn["cover"]] = 0
        modes[wn["cover_preview"]] = 0
        outputs.append(wn["cover_preview"])
        cover = {"noise_seed": rnd()}
        if options.get("cover_size"):
            cover["size"] = int(options["cover_size"])
        overrides[wn["cover"]] = cover
    else:
        if wn.get("cover"):
            modes[wn["cover"]] = 2
        if wn.get("cover_preview"):
            modes[wn["cover_preview"]] = 2
        if wn.get("export"):
            unlinks.setdefault(wn["export"], []).append("cover")

    loras_nid = wn.get("loras")
    if loras_nid is None:
        for nid, node in conv.top.nodes.items():
            if node.get("type") == "PlenioLoras":
                loras_nid = nid
                break
    if loras_nid is not None and loras_nid in conv.top.nodes:
        # Fallback for ComfyUI installations with older Plenio versions missing PlenioLoras:
        # If PlenioLoras is not registered in ComfyUI, bypass it (mode 4) so MODEL and CLIP
        # pass through cleanly from the YuE2 Model Loader without triggering HTTP 400.
        if not bool(get_object_info("PlenioLoras")):
            modes[loras_nid] = 4
    if wn.get("composer") and wn["composer"] in conv.top.nodes:
        if get_object_info("PlenioComposerChoice"):
            overrides[wn["composer"]] = {"composer": abc_composer}
        else:
            modes[wn["composer"]] = 4
            unlinks.setdefault(wn["plan"], []).append("composer")
    if wn.get("preset") and wn["preset"] in conv.top.nodes:
        if get_object_info("PlenioPreset"):
            overrides[wn["preset"]] = {"preset": quality_preset or "standard"}
        else:
            modes[wn["preset"]] = 2
    if options.get("stems") and wn.get("stems") in conv.top.nodes:
        modes[wn["stems"]] = 0

    if wn.get("hq_mastering") and wn["hq_mastering"] in conv.top.nodes:
        hq_on = bool(options.get("audio_hq", {}).get("enabled") or options.get("mastering", {}).get("enabled", True))
        if preset_cfg and preset_cfg.get("hq_mastering"):
            hq_on = True
        overrides[wn["hq_mastering"]] = {
            "hq_mastering": hq_on
        }

    mst = options.get("mastering") or {}
    if mst.get("enabled") is False:
        modes[wn["master"]] = 4
    elif mst:
        srate = mst.get("sample_rate") or "keep"
        overrides[wn["master"]] = {"sample_rate": srate}

        eq_mode = mst.get("eq_mode") or "match preset"
        master_eq = wn["master_eq"]
        if eq_mode == "flat":
            overrides[master_eq] = {"mode": "flat"}
            unlinks[master_eq] = ["mode.preset"]
        elif eq_mode == "custom match":
            overrides[master_eq] = {
                "mode": "custom match",
                "mode.target": mst.get("eq_target") or "warm",
                "mode.strength": float(mst.get("eq_strength", 0.35)),
                "mode.max_gain_db": float(mst.get("eq_max_gain_db", 2.0)),
                "mode.max_bands": int(mst.get("eq_max_bands", 4)),
                "mode.min_hz": float(mst.get("eq_min_hz", 40.0)),
                "mode.max_hz": float(mst.get("eq_max_hz", 16000.0)),
            }
            unlinks[master_eq] = ["mode.preset"]
        else:
            overrides[master_eq] = {
                "mode": "match preset",
                "mode.preset": mst.get("eq_preset") or "Warm - gentle (workflow default)",
            }

        loud_target = mst.get("loudness_target") or "streaming (-14 LUFS, -1 dBTP)"
        comp = mst.get("compression") or "Balanced - gentle glue"
        loud_ov: dict = {"target": loud_target, "compression": comp}
        if loud_target == "custom":
            loud_ov["target.lufs"] = float(mst.get("custom_lufs", -14.0))
            loud_ov["target.ceiling_dbtp"] = float(mst.get("custom_ceiling", -1.0))
        if comp == "custom":
            loud_ov["compression.threshold_db"] = float(mst.get("comp_threshold", -18.0))
            loud_ov["compression.ratio"] = float(mst.get("comp_ratio", 1.5))
            loud_ov["compression.knee_db"] = float(mst.get("comp_knee", 6.0))
            loud_ov["compression.attack_ms"] = float(mst.get("comp_attack", 20.0))
            loud_ov["compression.release_ms"] = float(mst.get("comp_release", 150.0))
            loud_ov["compression.sidechain_hz"] = float(mst.get("comp_sidechain", 80.0))
            loud_ov["compression.detector"] = mst.get("comp_detector") or "RMS"
        overrides[wn["master_loudness"]] = loud_ov

    hq_cfg = options.get("audio_hq") or {}
    hq_regen_fallback = bool(hq_cfg.get("regen_enabled")) and not bool(get_object_info("PlenioHQRegenerateHighs"))

    if (options.get("refine") or hq_regen_fallback) and wn.get("refine") in conv.top.nodes:
        ref_cfg = options.get("refine_cfg") or {}
        engine = "model" if hq_regen_fallback else (ref_cfg.get("engine") or "resample only")
        modes[wn["refine"]] = 0
        overrides[wn["refine"]] = {
            "engine": engine,
            "preset": ref_cfg.get("preset") or "custom - the three fields below",
            "sr_gain": float(hq_cfg.get("regen_new_share", 0.85) if hq_regen_fallback else ref_cfg.get("sr_gain", 1.0)),
            "crossover_hz": float(hq_cfg.get("regen_from_hz", 8200.0) if hq_regen_fallback else ref_cfg.get("crossover_hz", 0.0)),
            "pre_hz": float(ref_cfg.get("pre_hz", 0.0)),
            "post_hz": float(ref_cfg.get("post_hz", 0.0)),
            "seed": int(hq_cfg.get("regen_seed", 0) if hq_regen_fallback else ref_cfg.get("seed", 0)),
        }
        if engine == "model" and wn.get("refine_model") in conv.top.nodes:
            modes[wn["refine_model"]] = 0
            sr_model = ref_cfg.get("model") or "pytorch_model.bin"
            overrides[wn["refine_model"]] = {"kind": "super-resolution", "kind.model": sr_model}
        else:
            unlinks[wn["refine"]] = ["model"]
    prompt = conv.convert(outputs, overrides=overrides, modes=modes, unlinks=unlinks)
    _inject_audio_hq_nodes(prompt, hq_cfg, options)
    return resolve_prompt_models(prompt)


def build_draft_prompt(conv: WorkflowConverter, req: dict) -> dict:
    wn = get_workflow_nodes(conv)
    raw_brief = req.get("brief") or {}
    creativity = _extract_creativity(raw_brief)
    w_temp, w_top_p, w_top_k = _creativity_sampling(creativity, "writer")
    brief = _coerce_brief(raw_brief)
    brief["mode"] = brief.get("mode") or MODE_REVIEW
    seed = req.get("draft_seed")
    overrides: dict = {
        wn["brief"]: brief,
        wn["draft_seed"]: {"seed": random.randint(1, 2**53 - 1) if seed in (None, "") else int(seed)},
        "4:503": {"sampling_mode.temperature": w_temp, "sampling_mode.top_p": w_top_p, "sampling_mode.top_k": w_top_k},
    }
    if (req.get("options") or {}).get("writer_model"):
        if wn.get("writer_model") and wn["writer_model"] in conv.top.nodes:
            overrides[wn["writer_model"]] = {"model": req["options"]["writer_model"]}
        overrides[wn["writer"]] = {"clip_name": req["options"]["writer_model"]}
    sources = {"d_title": (wn["writer"], 0), "d_style": (wn["writer"], 1), "d_lyrics": (wn["writer"], 2),
               "d_artwork": (wn["writer"], 3)}
    prompt = conv.convert([], overrides=overrides, extra_sources=sources)
    return resolve_prompt_models(prompt)


# -------------------------------------------------------------------- jobs

def new_job(kind: str, total: int = 1) -> dict:
    now = time.time()
    job = {"id": uuid.uuid4().hex[:10], "kind": kind, "status": "queued", "phase": "phase.waiting", "progress": 0.0,
           "run": 1, "runs": total, "error": None, "results": [], "cancel": False, "started": now,
           "log": []}
    with _lock:
        if len(JOBS) > 100:
            terminal = ("done", "error", "cancelled")
            removable = [
                jid for jid, jb in JOBS.items()
                if jb.get("status") in terminal and (now - float(jb.get("started") or 0)) > 3600
            ]
            for jid in removable:
                JOBS.pop(jid, None)
        JOBS[job["id"]] = job
    return job


def public_job(job: dict) -> dict:
    return {k: v for k, v in job.items() if k != "cancel"}


def _phase_for(node_id: str) -> str:
    for prefix, text in PHASES:
        if node_id == prefix or (prefix.endswith(":") and node_id.startswith(prefix)):
            return text
    return "phase.preparing"


def _progress_handler(job: dict, prompt: dict):
    state = {"done": 0, "node_frac": 0.0}
    total = max(len(prompt), 1)

    def handler(event: dict):
        kind = event.get("type")
        if kind == "execution_cached":
            state["done"] += len(event.get("nodes", []))
        elif kind == "executing":
            node = event.get("node")
            if node is not None:
                if state.get("current") != node:
                    if state.get("current") is not None:
                        state["done"] += 1
                    state["current"] = node
                    state["node_frac"] = 0.0
                job["phase"] = _phase_for(str(node))
        elif kind == "progress":
            if event.get("max"):
                state["node_frac"] = event["value"] / event["max"]
                job["detail"] = f"{event['value']}/{event['max']}"
        elif kind == "queued":
            job["phase"] = "phase.queued"
        done = min(state["done"] + state["node_frac"], total)
        base = (job["run"] - 1) / job["runs"]
        job["progress"] = round(min(base + (done / total) / job["runs"], 0.999), 4)

    return handler


def collect_outputs(entry: dict) -> dict:
    media, texts, raw = [], [], entry.get("outputs", {})
    for node_id, out in raw.items():
        for key, values in out.items():
            if not isinstance(values, list):
                continue
            for value in values:
                if isinstance(value, dict) and "filename" in value:
                    ext = os.path.splitext(value["filename"])[1].lower()
                    kind = "audio" if ext in AUDIO_EXT else "image" if ext in IMAGE_EXT else "file"
                    qs = urllib.parse.urlencode({"filename": value["filename"], "subfolder": value.get("subfolder", ""),
                                                 "type": value.get("type", "output")})
                    media.append({"node": node_id, "kind": kind, "name": value["filename"], "url": "/api/music/view?" + qs,
                                  "temp": value.get("type") == "temp"})
                elif isinstance(value, str):
                    texts.append({"node": node_id, "key": key, "text": value})
    if any(m["kind"] == "audio" and not m["temp"] for m in media):
        media = [m for m in media if not (m["kind"] == "audio" and m["temp"])]
    return {"media": media, "texts": texts}


def _is_best_take_asr_dataclass_error(err: Exception) -> bool:
    """Detect the Plenio Best-Take Qwen3-ASR dataclass/@strict mismatch on older transformers."""
    msg = str(err).lower()
    return "must be a dataclass before applying @strict" in msg and (
        "qwen3asr" in msg or "plenio.workers.asr" in msg or "best take" in msg
    )


def _downgrade_prompt_to_standard_fidelity(prompt: dict) -> bool:
    """Switch lyrics_fidelity in a ComfyUI prompt to 'standard' so Best Take skips ASR."""
    changed = False
    for node in prompt.values():
        if not isinstance(node, dict):
            continue
        inputs = node.get("inputs")
        if isinstance(inputs, dict) and "lyrics_fidelity" in inputs:
            if inputs["lyrics_fidelity"] != "standard":
                inputs["lyrics_fidelity"] = "standard"
                changed = True
    return changed


def run_job(job: dict, prompts: list[dict], req: dict, finish) -> None:
    job["status"] = "running"
    try:
        for index, prompt in enumerate(prompts):
            job["run"] = index + 1
            ensure_prompt_models(prompt, job)
            resolve_prompt_models(prompt)
            try:
                entry = client().run_prompt(prompt, _progress_handler(job, prompt), lambda: job["cancel"])
            except ComfyError as err:
                if (
                    not job["cancel"]
                    and _is_best_take_asr_dataclass_error(err)
                    and _downgrade_prompt_to_standard_fidelity(prompt)
                ):
                    job["phase"] = "phase.render"
                    job["detail"] = _tr(
                        "Best-take ASR incompatible in ComfyUI — retrying with standard fidelity…",
                        "Textprüfung in ComfyUI veraltet — rendere automatisch im Standard-Modus…",
                    )
                    entry = client().run_prompt(prompt, _progress_handler(job, prompt), lambda: job["cancel"])
                else:
                    raise
            job["results"].append({"run": index + 1, **collect_outputs(entry), "raw": entry.get("outputs", {})})
        job["progress"] = 1.0
        job["phase"] = "phase.done"
        finish(job)
        job["status"] = "done"
    except (ComfyError, ConversionError) as err:
        job["status"] = "cancelled" if job["cancel"] else "error"
        job["error"] = str(err)
    except Exception as err:  # noqa: BLE001 - surface unexpected failures in the UI
        traceback.print_exc()
        job["status"] = "error"
        job["error"] = _tr(f"Internal error: {err}", f"Interner Fehler: {err}")


def start_draft(req: dict) -> dict:
    job = new_job("draft")
    prompt = build_draft_prompt(converter(), req)

    def finish(j):
        raw = j["results"][-1]["raw"]
        pick = lambda nid: ((raw.get(nid) or {}).get("text") or [""])[0]  # noqa: E731
        lyrics_text = pick("d_lyrics")
        raw_brief = req.get("brief") or {}
        if raw_brief.get("vocals.lyrics_from") == "my own, sung as written below" and raw_brief.get("vocals.lyrics"):
            lyrics_text = raw_brief["vocals.lyrics"].strip()
        j["draft"] = {"title": pick("d_title"), "style": pick("d_style"), "lyrics": lyrics_text,
                      "artwork_prompt": pick("d_artwork")}
        if not j["draft"]["lyrics"]:
            raise ComfyError(_tr(
                "The writer model did not return any lyrics. Please try again.",
                "Das Textmodell hat keinen Songtext geliefert. Bitte erneut versuchen.",
            ))

    threading.Thread(target=run_job, args=(job, [prompt], req, finish), daemon=True).start()
    return job


def fetch_audio_to_file(url: str, dest_path: str):
    parsed = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(parsed.query)
    filename = qs.get("filename", [""])[0]
    base_name = os.path.basename(filename)
    sub = qs.get("subfolder", [""])[0]

    # Search candidates across all local directories first (including song subfolder if any)
    resolved_local = _resolve_local_file(base_name, sub)
    if resolved_local and os.path.isfile(resolved_local):
        if os.path.abspath(resolved_local) != os.path.abspath(dest_path):
            shutil.copy2(resolved_local, dest_path)
        return

    candidates = []
    comfy_out = _resolve_comfy_output_dir(sub)
    if comfy_out:
        candidates.append(os.path.join(comfy_out, base_name))

    for cand in candidates:
        if os.path.isfile(cand):
            if os.path.abspath(cand) != os.path.abspath(dest_path):
                shutil.copy2(cand, dest_path)
            return

    # Check if a render_* prefixed or suffix-matching file exists in RENDERS_DIR
    if base_name and os.path.isdir(RENDERS_DIR):
        for f in os.listdir(RENDERS_DIR):
            if f == base_name or f.endswith(f"_{base_name}") or f.endswith(base_name):
                cand = os.path.join(RENDERS_DIR, f)
                if os.path.isfile(cand):
                    if os.path.abspath(cand) != os.path.abspath(dest_path):
                        shutil.copy2(cand, dest_path)
                    return

    if qs.get("source") == ["local"]:
        if os.path.isfile(base_name):
            if os.path.abspath(base_name) != os.path.abspath(dest_path):
                shutil.copy2(base_name, dest_path)
            return
        raise FileNotFoundError(f"Local file not found: {filename}")

    # Fallback to ComfyUI client
    tp = qs.get("type", ["output"])[0]
    data, _ = client().view(filename, sub, tp)
    with open(dest_path, "wb") as fh:
        fh.write(data)


def _get_custom_music_output_dir() -> str | None:
    """Return the user-configured MusicMaker output directory if set in StudioCockpit config."""
    if not _GET_STUDIO_CONFIG:
        return None
    try:
        studio_cfg = _GET_STUDIO_CONFIG() or {}
        custom = str(studio_cfg.get("music_output_dir") or "").strip()
        if custom:
            os.makedirs(custom, exist_ok=True)
            return custom
    except Exception:
        pass
    return None


_WIN_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def _song_subfolders_enabled() -> bool:
    """Return True when each generated song should be stored in its own subfolder."""
    return bool(config().get("song_subfolders", False))


def _sanitize_song_folder_name(title: str, fallback: str = "Song") -> str:
    """Create a filesystem-safe folder name from a song title."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f\u2600-\u27bf\ufe0f\u200d\U00010000-\U0010ffff]', "", str(title or ""))
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if not cleaned or cleaned in (".", ".."):
        cleaned = fallback
    if cleaned.upper() in _WIN_RESERVED_NAMES:
        cleaned = f"{cleaned}_song"
    if len(cleaned) > 80:
        cleaned = cleaned[:80].rstrip(" .")
    return cleaned or fallback


def _safe_rel_subpath(sub: str) -> str:
    """Sanitize a relative subfolder path for local media lookup, rejecting traversal."""
    raw = str(sub or "").replace("\\", "/").strip().strip("/")
    if not raw or "\x00" in raw or ":" in raw:
        return ""
    parts = [p.strip() for p in raw.split("/") if p.strip() and p.strip() != "."]
    if not parts or any(p == ".." for p in parts):
        return ""
    return "/".join(parts)


def _build_local_view_url(filename: str, subfolder: str = "", download: bool = False) -> str:
    """Build a /api/music/view URL for a local file, optionally inside a song subfolder."""
    base_fn = os.path.basename(filename)
    url = f"/api/music/view?filename={urllib.parse.quote(base_fn)}&source=local"
    safe_sub = _safe_rel_subpath(subfolder)
    if safe_sub:
        url += f"&subfolder={urllib.parse.quote(safe_sub)}"
    if download:
        url += "&download=1"
    return url


def _candidate_music_base_dirs() -> list[str]:
    """Return ordered list of local base directories where rendered music files may reside."""
    custom_music_dir = _get_custom_music_output_dir()
    dirs = [RENDERS_DIR]
    if custom_music_dir:
        dirs.append(custom_music_dir)
    dirs.extend([
        DATA_DIR,
        os.path.join(APP_DIR, "data", "renders"),
        os.path.join(APP_DIR, "media"),
        os.path.join(APP_DIR, "dist", "data", "renders"),
        os.path.join(os.path.dirname(APP_DIR), "data", "renders"),
        os.path.join(os.path.dirname(APP_DIR), "media"),
        os.path.join(os.path.dirname(APP_DIR), "dist", "data", "renders"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\tA-MusicMaker\data\renders"),
    ])
    return dirs


def _resolve_local_file(filename: str, subfolder: str = "") -> str | None:
    """Resolve a local music/subtitle/image file across candidate directories (including subfolder)."""
    fname = os.path.basename(str(filename or ""))
    if not fname:
        return None
    safe_sub = _safe_rel_subpath(subfolder)
    rel_parts = safe_sub.split("/") if safe_sub else []
    for base in _candidate_music_base_dirs():
        if not base:
            continue
        if rel_parts:
            cand_sub = os.path.join(base, *rel_parts, fname)
            if _is_path_within(base, cand_sub) and os.path.isfile(cand_sub):
                return cand_sub
        cand = os.path.join(base, fname)
        if _is_path_within(base, cand) and os.path.isfile(cand):
            return cand
    return None


def _resolve_comfy_output_dir(subfolder: str = "") -> str | None:
    """Find the local Windows filesystem path to ComfyUI's output directory if accessible."""
    try:
        stats = client().system_stats()
        argv = stats.get("system", {}).get("argv", [])
        for i, arg in enumerate(argv):
            if arg == "--output-directory" and i + 1 < len(argv):
                win_base = _to_local_windows_path(argv[i + 1])
                if win_base:
                    out = os.path.join(win_base, subfolder) if subfolder else win_base
                    os.makedirs(out, exist_ok=True)
                    return out
    except Exception:
        pass
    cdir = config().get("comfy_dir")
    if cdir:
        cand = os.path.join(cdir, "output", subfolder) if subfolder else os.path.join(cdir, "output")
        win_c = _to_local_windows_path(cand)
        if win_c and os.path.isdir(win_c):
            return win_c
    return None


def build_subtitles_for_audio(audio_url: str, local_audio_path: str | None = None, target_lang: str | None = "en", fallback_lyrics: str | None = None, source_lang: str | None = None) -> list[dict]:
    """Extract or fetch the song's `.srt` subtitles and create translated `.en.srt` and `.bilingual-en.srt` files.
    Also copies the resulting .srt files directly to ComfyUI's output directory alongside the song FLAC."""
    importlib.reload(srt_translate)
    srt_text = None
    sung_srt_text = None
    base_path = local_audio_path

    # 1. Try reading embedded Plenio timing directly from the local FLAC file
    if local_audio_path and os.path.isfile(local_audio_path):
        srt_text = srt_translate.extract_srt_from_flac(local_audio_path, fallback_lyrics=fallback_lyrics)
        sung_srt_text = srt_translate.extract_sung_srt_from_flac(local_audio_path, language=source_lang)

    # 2. Inspect audio_url and resolve ComfyUI output directory
    parsed = urllib.parse.urlparse(audio_url or "")
    qs = urllib.parse.parse_qs(parsed.query)
    sub = qs.get("subfolder", [""])[0] or "plenio"
    extra_out_dir = _get_custom_music_output_dir() or _resolve_comfy_output_dir(sub)

    fn = qs.get("filename", [""])[0]
    raw_name = fn or (os.path.basename(local_audio_path) if local_audio_path else "song.flac")
    base_path = base_path or os.path.join(RENDERS_DIR, os.path.basename(raw_name))

    if extra_out_dir and fn:
        direct_file = os.path.join(extra_out_dir, os.path.basename(fn))
        if os.path.isfile(direct_file):
            if not srt_text:
                srt_text = srt_translate.extract_srt_from_flac(direct_file, fallback_lyrics=fallback_lyrics)
            if not sung_srt_text:
                sung_srt_text = srt_translate.extract_sung_srt_from_flac(direct_file, language=source_lang)

    if qs.get("source") == ["local"]:
        fname = os.path.basename(fn)
        loc_sub = _safe_rel_subpath(qs.get("subfolder", [""])[0])
        loc = _resolve_local_file(fname, loc_sub) or os.path.join(RENDERS_DIR, fname)
        base_path = base_path or loc
        if os.path.isfile(loc):
            if not srt_text:
                srt_text = srt_translate.extract_srt_from_flac(loc, fallback_lyrics=fallback_lyrics)
            if not sung_srt_text:
                sung_srt_text = srt_translate.extract_sung_srt_from_flac(loc, language=source_lang)
            stem = os.path.splitext(loc)[0]
            if not srt_text:
                for cand in (f"{stem} (lines).srt", re.sub(r"_[^_]+_final$", "", stem) + " (lines).srt"):
                    if os.path.isfile(cand):
                        with open(cand, "r", encoding="utf-8-sig") as fh:
                            srt_text = fh.read()
                        break
            if not sung_srt_text:
                for cand in (f"{stem} (sung).srt", re.sub(r"_[^_]+_final$", "", stem) + " (sung).srt"):
                    if os.path.isfile(cand):
                        with open(cand, "r", encoding="utf-8-sig") as fh:
                            sung_srt_text = fh.read()
                        break
    else:
        tp = qs.get("type", ["output"])[0]
        stem = os.path.splitext(fn)[0]
        base_path = base_path or os.path.join(RENDERS_DIR, os.path.basename(fn))
        # Try fetching `<stem> (sung).srt` and `<stem> (lines).srt` directly from ComfyUI output
        if not sung_srt_text:
            try:
                raw_sung, _ = client().view(f"{stem} (sung).srt", sub, tp)
                sung_srt_text = raw_sung.decode("utf-8", errors="replace")
            except Exception:
                pass
        if sung_srt_text and fallback_lyrics and not srt_text:
            try:
                parsed_sung = []
                for cue in srt_translate.parse_srt(sung_srt_text):
                    parts = str(cue.get("time") or "").split("-->")
                    if len(parts) == 2:
                        parsed_sung.append({
                            "start": srt_translate.parse_srt_timestamp(parts[0]),
                            "end": srt_translate.parse_srt_timestamp(parts[1]),
                            "text": str(cue.get("text") or "").replace("\n", " ").strip(),
                        })
                all_lines = [
                    ln.strip() for ln in fallback_lyrics.splitlines()
                    if ln.strip() and not (ln.strip().startswith("[") and ln.strip().endswith("]"))
                ]
                if parsed_sung and all_lines:
                    srt_text = srt_translate._build_sung_corrected_srt(parsed_sung, all_lines)
            except Exception:
                pass
        if not srt_text:
            # Prefer vocal-isolated Forced Alignment from the actual audio file + known lyrics
            try:
                if not os.path.isfile(base_path):
                    fetch_audio_to_file(audio_url, base_path)
                srt_text = srt_translate.extract_srt_from_flac(base_path, fallback_lyrics=fallback_lyrics)
                if not sung_srt_text:
                    sung_srt_text = srt_translate.extract_sung_srt_from_flac(base_path, language=source_lang)
            except Exception:
                pass
        if not srt_text:
            try:
                raw_srt, _ = client().view(f"{stem} (lines).srt", sub, tp)
                srt_text = raw_srt.decode("utf-8", errors="replace")
            except Exception:
                pass

    if not srt_text and sung_srt_text:
        srt_text = sung_srt_text

    # Validate srt_text alignment: if the first cue is suspiciously delayed (> 38s) or misaligned,
    # trigger local Whisper alignment on the actual audio file to ensure lyrics sync properly in the player.
    if srt_text and base_path and os.path.isfile(base_path):
        try:
            cues = srt_translate.parse_srt(srt_text)
            if cues:
                t0_str = cues[0]["time"].split("-->")[0].strip()
                t0 = srt_translate.parse_srt_timestamp(t0_str)
                if t0 > 38.0 and len(cues) > 3:
                    print(f"[Subtitles] Note: ComfyUI SRT cue begins late ({t0:.1f}s), re-aligning with local Whisper...")
                    w_srt = srt_translate.align_lyrics_with_whisper(base_path, fallback_lyrics=fallback_lyrics)
                    if w_srt:
                        srt_text = w_srt
        except Exception as ex:
            print(f"[Subtitles] Note: SRT validation check skipped: {ex}")

    if not srt_text or not base_path:
        return []

    resolve_srt_text = None
    try:
        if base_path and os.path.isfile(base_path):
            resolve_srt_text = srt_translate.extract_srt_from_flac(base_path, fallback_lyrics=fallback_lyrics, resolve_mode=True)
    except Exception as ex:
        print("[Subtitles] Resolve cut-exact extraction note:", ex)

    if target_lang == "auto":
        target_lang = srt_translate.get_auto_translation_target(fallback_lyrics or srt_text or "")

    srt_extra_dir = None if _song_subfolders_enabled() else extra_out_dir
    out = srt_translate.generate_translated_srt_files(
        srt_text, base_path, target_lang=target_lang, extra_output_dir=srt_extra_dir,
        resolve_srt_text=resolve_srt_text
    )
    # Determine clean language flags
    orig_lang = srt_translate.detect_lyrics_language(fallback_lyrics or srt_text)
    orig_label = "🇩🇪 Original (.srt)" if orig_lang == "de" else "🇬🇧 Original (.srt)"

    items = []
    # 1. DaVinci Resolve (cut-exact, zero-overlap)
    if out.get("resolve_srt") and os.path.isfile(out["resolve_srt"]):
        bn = os.path.basename(out["resolve_srt"])
        items.append({
            "node": "srt", "kind": "subtitle", "role": "resolve",
            "label": "🎬 DaVinci Resolve (.resolve.srt)", "name": bn,
            "url": f"/api/music/view?filename={urllib.parse.quote(bn)}&source=local&download=1",
            "temp": False,
        })

    # 2. Original language reading version
    if out.get("orig_srt") and os.path.isfile(out["orig_srt"]):
        bn = os.path.basename(out["orig_srt"])
        items.append({
            "node": "srt", "kind": "subtitle", "role": "orig",
            "label": orig_label, "name": bn,
            "url": f"/api/music/view?filename={urllib.parse.quote(bn)}&source=local&download=1",
            "temp": False,
        })

    # 3. Optional single translation
    if out.get("trans_srt") and os.path.isfile(out["trans_srt"]):
        t_lang = out.get("target_lang", "en")
        t_label = "🇬🇧 English (.srt)" if t_lang == "en" else ("🇩🇪 Deutsch (.srt)" if t_lang == "de" else f"🌐 {t_lang.upper()} (.srt)")
        bn = os.path.basename(out["trans_srt"])
        items.append({
            "node": "srt", "kind": "subtitle", "role": "trans",
            "label": t_label, "name": bn,
            "url": f"/api/music/view?filename={urllib.parse.quote(bn)}&source=local&download=1",
            "temp": False,
        })

    return items


def start_voice_swap(req: dict) -> dict:
    job = new_job("voice_swap")
    audio_url = req.get("audio_url", "")
    filename = req.get("filename") or "song.flac"
    model_name = req.get("model")
    pitch = int(req.get("pitch", 0))
    index_rate = float(req.get("index_rate", 0.75))
    title = req.get("title") or os.path.splitext(os.path.basename(filename))[0]

    def worker():
        job["status"] = "running"
        try:
            if not IS_FROZEN:
                importlib.reload(voice_swap)
            clean_name = re.sub(r"^\[[^\]]+\]\s*", "", os.path.basename(filename))
            temp_in = os.path.join(RENDERS_DIR, f"input_{job['id']}_{clean_name}")
            fetch_audio_to_file(audio_url, temp_in)

            def on_status(ph, pr):
                job["phase"] = ph
                job["progress"] = pr

            res = voice_swap.voice_swap_pipeline(
                song_input_path=temp_in,
                output_dir=RENDERS_DIR,
                model_name=model_name,
                pitch=pitch,
                index_rate=index_rate,
                status_cb=on_status,
                models_dir=config().get("voice_models_dir"),
            )

            final_name = os.path.basename(res["final_song"])
            disp_title = f"[{res['model']}] {title}"
            media_item = {
                "node": "voice_swap",
                "kind": "audio",
                "name": final_name,
                "url": f"/api/music/view?filename={urllib.parse.quote(final_name)}&source=local",
                "temp": False,
            }
            sub_items = []
            try:
                sub_items = build_subtitles_for_audio(media_item["url"], res["final_song"])
            except Exception as ex:
                print("Subtitle generation during voice swap failed:", ex)

            all_media = [media_item, *sub_items]
            song_sub = _sanitize_song_folder_name(title) if _song_subfolders_enabled() else ""
            custom_music_dir = _get_custom_music_output_dir()
            if custom_music_dir or song_sub:
                _move_media_to_custom_dir(all_media, custom_music_dir or RENDERS_DIR, song_subfolder=song_sub)
            job["results"] = [{
                "run": 1,
                "media": all_media,
                "texts": [{"node": "voice_swap", "key": "status", "text": f"Voice swapped to {res['model']}"}],
                "raw": {},
            }]
            job["progress"] = 1.0
            job["phase"] = "phase.done"
            job["status"] = "done"

            with _history_lock:
                history = load_json(HISTORY_PATH, [])
                history.insert(0, {
                    "id": uuid.uuid4().hex[:10],
                    "ts": int(time.time()),
                    "title": disp_title,
                    "brief": None,
                    "sheet": None,
                    "options": {"voice_swap": True, "model": res["model"], "pitch": pitch, "index_rate": index_rate},
                    "media": all_media,
                    "texts": [],
                    "auto": False,
                })
                save_json(HISTORY_PATH, history[:200])

        except Exception as err:
            traceback.print_exc()
            job["status"] = "error"
            job["error"] = str(err)

    threading.Thread(target=worker, daemon=True).start()
    return job


def _require_plenio_v2() -> dict:
    if not client().is_alive() or not client().plenio_v2_info():
        raise ComfyError(_tr(
            "Plenio 2.0 Song API v2 is required for this feature.",
            "Für diese Funktion wird Plenio 2.0 (Song API v2) in ComfyUI benötigt.",
        ))
    return client().plenio_v2_info() or {}


def _extract_plenio_v2_field_choices(v2_info: dict | None, template_id: str, field_name: str) -> list[str] | None:
    """Extracts valid string choices for a field from Plenio Song API v2 template metadata."""
    if not isinstance(v2_info, dict):
        return None
    for tmpl in (v2_info.get("templates") or []):
        if not isinstance(tmpl, dict) or tmpl.get("id") != template_id:
            continue
        fields = tmpl.get("fields")
        spec = None
        if isinstance(fields, dict):
            spec = fields.get(field_name)
        elif isinstance(fields, list):
            for entry in fields:
                if isinstance(entry, dict) and (
                    entry.get("name") == field_name
                    or entry.get("id") == field_name
                    or entry.get("key") == field_name
                ):
                    spec = entry
                    break
        if isinstance(spec, dict):
            for key in ("choices", "options", "enum", "values"):
                vals = spec.get(key)
                if isinstance(vals, list) and vals:
                    out: list[str] = []
                    for v in vals:
                        if isinstance(v, str):
                            out.append(v)
                        elif isinstance(v, dict):
                            val = v.get("value") if v.get("value") is not None else v.get("id")
                            if isinstance(val, str):
                                out.append(val)
                    if out:
                        return out
    return None


def _build_plenio_v2_song_fields(req: dict) -> dict:
    """Maps MusicMaker brief + options to Plenio Song API v2 fields for minimax-song."""
    raw_brief = _coerce_brief(req.get("brief") or {})
    options = req.get("options") or {}
    audio_hq = options.get("audio_hq") or {}

    direct_keys = (
        "template", "description", "genre", "mood", "tempo", "length",
        "vocals", "melody", "lead_instrument", "key", "meter",
        "arrangement", "genre_closeness", "lines_under_singing",
        "creativity", "lyrics_fidelity",
    )
    fields: dict[str, Any] = {}
    for k in direct_keys:
        val = raw_brief.get(k)
        if val not in (None, ""):
            fields[k] = val

    # MusicMaker stores vocal fields with a "vocals." prefix; Plenio v2 uses bare names.
    for brief_key, v2_key in (
        ("vocals.language", "language"),
        ("vocals.voice", "voice"),
        ("vocals.theme", "theme"),
        ("vocals.lyrics_from", "lyrics_from"),
        ("vocals.lyrics", "lyrics"),
    ):
        val = raw_brief.get(brief_key)
        if val not in (None, ""):
            fields[v2_key] = val

    quality_preset = str(options.get("quality_preset") or "").strip().lower()
    preset_cfg = PLENIO_QUALITY_PRESETS.get(quality_preset)
    if preset_cfg:
        fields["lyrics_fidelity"] = preset_cfg["lyrics_fidelity"]

    fields["finish.cover_art"] = bool(options.get("cover", True))
    fields["finish.hq_mastering"] = bool(
        audio_hq.get("regen_enabled")
        or options.get("refine", False)
        or (preset_cfg and preset_cfg.get("hq_mastering", False))
    )
    writer_model = options.get("writer_model")
    if isinstance(writer_model, str) and writer_model.strip():
        writer_model = writer_model.strip()
        if "auto" not in writer_model.lower():
            try:
                v2_info = client().plenio_v2_info()
            except Exception:
                v2_info = None
            choices = _extract_plenio_v2_field_choices(v2_info, "minimax-song", "writer.model")
            if choices is not None:
                matched = _match_choice(choices, writer_model)
                if matched:
                    fields["writer.model"] = matched
                else:
                    print(f"[Plenio v2] Skipping unsupported writer.model '{writer_model}' (not in minimax-song choices).")
            else:
                fields["writer.model"] = writer_model
    return fields


def _poll_plenio_v2_job(job: dict, v2_id: str, stop_on_review: bool = False, max_wait_s: float = 1800.0) -> dict:
    """Polls a Plenio v2 job until it succeeds or stops for review, updating MusicMaker job state."""
    poll_start = time.time()
    while True:
        if (time.time() - poll_start) > max_wait_s:
            raise ComfyError(_tr(
                f"Plenio v2 job timed out after {int(max_wait_s)}s",
                f"Plenio v2 Job nach {int(max_wait_s)}s abgelaufen",
            ))
        if job.get("cancel"):
            client().plenio_v2_cancel_job(v2_id)
            job["status"] = "cancelled"
            job["indeterminate"] = False
            return {"status": "cancelled"}
        cur = client().plenio_v2_get_job(v2_id)
        st = cur.get("status")
        prog = cur.get("progress")
        frac = None
        detail_msg = ""
        if isinstance(prog, (int, float)):
            frac = float(prog)
        elif isinstance(prog, dict):
            if isinstance(prog.get("fraction"), (int, float)):
                frac = float(prog["fraction"])
            elif isinstance(prog.get("percent"), (int, float)):
                frac = float(prog["percent"]) / 100.0
            elif isinstance(prog.get("value"), (int, float)) and isinstance(prog.get("max"), (int, float)) and prog["max"] > 0:
                frac = float(prog["value"]) / float(prog["max"])
            elif isinstance(prog.get("step"), (int, float)) and isinstance(prog.get("total"), (int, float)) and prog["total"] > 0:
                frac = float(prog["step"]) / float(prog["total"])
                detail_msg = f"{int(prog['step'])}/{int(prog['total'])}"
            if not detail_msg and isinstance(prog.get("label"), str) and prog.get("label"):
                detail_msg = prog["label"]
            elif not detail_msg and isinstance(prog.get("message"), str) and prog.get("message"):
                detail_msg = prog["message"]

        if frac is not None and frac > 0:
            job["progress"] = max(0.05, min(0.95, frac))
            job["indeterminate"] = False
            job["detail"] = detail_msg or f"{int(round(job['progress'] * 100))}%"
        elif st in ("running", "queued"):
            elapsed = max(0.0, time.time() - float(job.get("started") or poll_start))
            est = 0.04 + 0.86 * (elapsed / (elapsed + 180.0))
            job["progress"] = round(est, 4)
            job["indeterminate"] = True
            job["detail"] = detail_msg or f"~{int(round(est * 100))}%"

        stage = cur.get("stage")
        stage_label = ""
        if isinstance(stage, dict) and stage.get("label"):
            stage_label = str(stage["label"])
        elif isinstance(stage, str) and stage:
            stage_label = stage

        if stage_label:
            job["phase"] = stage_label
        elif st == "queued":
            job["phase"] = "phase.queued"
        elif st == "running" and job.get("phase") in (None, "", "phase.preparing", "phase.queued"):
            job["phase"] = "phase.render"

        if st == "waiting_for_review":
            job["indeterminate"] = False
            if stop_on_review:
                return cur
            client().plenio_v2_approve_job(v2_id)
        elif st == "succeeded":
            job["indeterminate"] = False
            return cur
        elif st in ("failed", "cancelled"):
            job["indeterminate"] = False
            err = cur.get("error") or {}
            msg = err.get("message") if isinstance(err, dict) else str(err)
            if st == "cancelled":
                job["status"] = "cancelled"
                return cur
            raise ComfyError(msg or _tr(f"Plenio v2 job {st}", f"Plenio v2 Job {st}"))
        time.sleep(1.5)


def _download_plenio_v2_media(v2_id: str, files: list, title_hint: str = "", subfolder: str = "") -> list[dict]:
    """Downloads result files from a Plenio v2 job into RENDERS_DIR (or subfolder) and returns media descriptors."""
    safe_sub = _safe_rel_subpath(subfolder)
    target_dir = os.path.join(RENDERS_DIR, *safe_sub.split("/")) if safe_sub else RENDERS_DIR
    os.makedirs(target_dir, exist_ok=True)
    media: list[dict] = []
    ts_tag = int(time.time())
    clean_title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", str(title_hint or "")).strip().rstrip(".")
    date_prefix = time.strftime("%Y-%m-%d")
    for f in files:
        fname = f.get("name")
        if not fname:
            continue
        data = client().plenio_v2_download_file(v2_id, fname)
        orig_base = os.path.basename(fname)
        stem_part, ext = os.path.splitext(orig_base)
        if clean_title:
            stem_info = _detect_stem_role_label(orig_base)
            suffix = f" ({stem_info[0]})" if stem_info else ""
            candidate = f"{date_prefix} {clean_title}{suffix}{ext}"
        else:
            candidate = orig_base
        safe_name = candidate
        out_path = os.path.join(target_dir, safe_name)
        if os.path.exists(out_path):
            c_stem, c_ext = os.path.splitext(candidate)
            safe_name = f"{c_stem}_{ts_tag}{c_ext}"
            out_path = os.path.join(target_dir, safe_name)
        with open(out_path, "wb") as fh:
            fh.write(data)
        ext = ext.lower()
        kind = "audio" if ext in AUDIO_EXT else ("image" if ext in IMAGE_EXT else ("subtitle" if ext == ".srt" else "other"))
        if kind in ("audio", "image", "subtitle"):
            item = {
                "node": "plenio_v2",
                "kind": kind,
                "name": safe_name,
                "url": _build_local_view_url(safe_name, subfolder=safe_sub, download=(kind == "subtitle")),
                "temp": False,
            }
            if safe_sub:
                item["subfolder"] = safe_sub
            stem_info = _detect_stem_role_label(safe_name) if kind == "audio" else None
            if stem_info:
                item["role"], item["label"] = stem_info
            media.append(item)
    return media


def _run_plenio_comfy_stems_fallback(
    job: dict,
    uploaded_audio_name: str,
    title_hint: str,
    dest_dir: str,
    song_sub: str = "",
) -> list[dict]:
    """Run Plenio's BS-RoFormer stem separation via ComfyUI /prompt when enhance-master v2 omits stems."""
    job["phase"] = "phase.stems"
    job["progress"] = max(float(job.get("progress") or 0.5), 0.72)

    sep_model = "model_bs_roformer_ep_17_sdr_9.6568.ckpt"
    try:
        oi = client().object_info("PlenioAudioModelLoader").get("PlenioAudioModelLoader", {})
        kind_spec = (oi.get("input", {}).get("required", {}).get("kind") or [])
        if len(kind_spec) > 1 and isinstance(kind_spec[1], dict):
            for opt in kind_spec[1].get("options") or []:
                if isinstance(opt, dict) and opt.get("key") == "separation":
                    m_spec = opt.get("inputs", {}).get("required", {}).get("model") or []
                    if len(m_spec) > 1 and isinstance(m_spec[1], dict):
                        opts = m_spec[1].get("options") or []
                        if opts:
                            sep_model = opts[0]
                    break
    except Exception:
        pass

    clean_naming = _sanitize_song_folder_name(title_hint, fallback="Song")
    tmp_rel_folder = f"plenio/stems_{job['id']}"
    stem_mix = json.dumps({"schema": "plenio.stem_mix/1", "save_all": True, "strips": {}}, sort_keys=True)
    melband_model = next(
        (m for m in client().list_models("diffusion_models") if "melband" in m.lower() and "roformer" in m.lower()),
        None,
    )
    stem_prompt = {
        "1": {
            "class_type": "LoadAudio",
            "inputs": {"audio": uploaded_audio_name},
        },
        "2": {
            "class_type": "PlenioAudioModelLoader",
            "inputs": {"kind": "separation", "kind.model": sep_model},
        },
        "3": {
            "class_type": "PlenioSeparateStems",
            "inputs": {"audio": ["1", 0], "model": ["2", 0]},
        },
        "4": {
            "class_type": "PlenioStemMixer",
            "inputs": {"stems": ["3", 0], "mix": stem_mix},
        },
        "5": {
            "class_type": "PlenioExportRelease",
            "inputs": {
                "audio": ["4", 0],
                "folder": tmp_rel_folder,
                "naming": clean_naming,
                "collision": "overwrite",
                "flac": True,
                "mp3": False,
                "wav": False,
                "sheet_music": "off",
                "project_in_flac": False,
                "lyrics_srt": False,
                "song_page": False,
                "reports.report_0": ["4", 1],
            },
        },
    }
    melband_naming = f"{clean_naming}_melband_vocals"
    if melband_model:
        stem_prompt["6"] = {
            "class_type": "MelBandRoFormerModelLoader",
            "inputs": {"model_name": melband_model},
        }
        stem_prompt["7"] = {
            "class_type": "MelBandRoFormerSampler",
            "inputs": {"model": ["6", 0], "audio": ["1", 0]},
        }
        stem_prompt["8"] = {
            "class_type": "PlenioExportRelease",
            "inputs": {
                "audio": ["7", 0],
                "folder": tmp_rel_folder,
                "naming": melband_naming,
                "collision": "overwrite",
                "flac": True,
                "mp3": False,
                "wav": False,
                "sheet_music": "off",
                "project_in_flac": False,
                "lyrics_srt": False,
                "song_page": False,
            },
        }

    def _on_ev(ev: dict) -> None:
        if ev.get("type") == "progress":
            val = ev.get("data", {}).get("value") or 0
            mx = ev.get("data", {}).get("max") or 1
            if mx:
                job["progress"] = min(0.96, 0.72 + 0.22 * (float(val) / float(mx)))

    client().run_prompt(stem_prompt, _on_ev, lambda: bool(job.get("cancel")))
    if job.get("cancel"):
        return []

    os.makedirs(dest_dir, exist_ok=True)
    stem_media: list[dict] = []
    tmp_out_dir = _resolve_comfy_output_dir(tmp_rel_folder)
    if not tmp_out_dir or not os.path.isdir(tmp_out_dir):
        return []

    try:
        stems_subdir = os.path.join(tmp_out_dir, f"{clean_naming}-stems")
        if os.path.isdir(stems_subdir):
            for fname in sorted(os.listdir(stems_subdir)):
                src_p = os.path.join(stems_subdir, fname)
                if not os.path.isfile(src_p):
                    continue
                stem_base, ext = os.path.splitext(fname)
                if ext.lower() not in AUDIO_EXT:
                    continue
                out_name = f"{clean_naming} ({stem_base}){ext.lower()}"
                dst_p = os.path.join(dest_dir, out_name)
                if _move_file_clean(src_p, dst_p):
                    item: dict[str, Any] = {
                        "node": "plenio_stems",
                        "kind": "audio",
                        "name": out_name,
                        "url": _build_local_view_url(out_name, subfolder=song_sub),
                        "temp": False,
                    }
                    if song_sub:
                        item["subfolder"] = song_sub
                    stem_info = _detect_stem_role_label(out_name)
                    if stem_info:
                        item["role"], item["label"] = stem_info
                    stem_media.append(item)
        if melband_model:
            mb_src = os.path.join(tmp_out_dir, f"{melband_naming}.flac")
            if os.path.isfile(mb_src):
                voc_name = f"{clean_naming} (vocals).flac"
                voc_dst = os.path.join(dest_dir, voc_name)
                if _move_file_clean(mb_src, voc_dst):
                    if not any(m.get("name") == voc_name for m in stem_media):
                        v_item: dict[str, Any] = {
                            "node": "melband_roformer",
                            "kind": "audio",
                            "name": voc_name,
                            "url": _build_local_view_url(voc_name, subfolder=song_sub),
                            "temp": False,
                            "role": "stem_vocals",
                            "label": "🎤 Vocals",
                        }
                        if song_sub:
                            v_item["subfolder"] = song_sub
                        stem_media.append(v_item)
    finally:
        try:
            shutil.rmtree(tmp_out_dir, ignore_errors=True)
        except OSError:
            pass
    return stem_media


def _cover_workflow_path() -> str:
    for p in (
        os.path.join(BUNDLE_DIR, "workflows", "music_maker", "YuE2-Cover.json"),
        os.path.join(APP_DIR, "workflows", "music_maker", "YuE2-Cover.json"),
    ):
        if os.path.isfile(p):
            return p
    return os.path.join(BUNDLE_DIR, "workflows", "music_maker", "YuE2-Cover.json")


def _build_yue2_cover_prompt(uploaded_audio: str, req: dict) -> dict:
    wf_file = _cover_workflow_path()
    if not os.path.isfile(wf_file):
        raise FileNotFoundError(f"YuE2-Cover workflow not found: {wf_file}")
    conv = WorkflowConverter(load_json(wf_file, {}))
    fields = dict(req.get("fields") or {})
    vocals = fields.get("vocals") or "original lyrics"
    if vocals == "sung":
        vocals = "new lyrics" if str(fields.get("lyrics") or "").strip() else "original lyrics"

    brief_ov: dict[str, Any] = {
        "mode": "new cover every run",
        "vocals": vocals,
        "original_notes": int(fields.get("original_notes", 50)),
    }
    if vocals == "new lyrics":
        brief_ov["creativity"] = int(fields.get("creativity", 50))
        brief_ov["vocals.theme"] = str(fields.get("vocals.theme") or "")
        brief_ov["vocals.phrasing_reference"] = bool(fields.get("vocals.phrasing_reference", False))
        if fields.get("vocals.language"):
            brief_ov["vocals.language"] = str(fields["vocals.language"])
        elif re.search(r"[äöüßÄÖÜ]", str(fields.get("lyrics") or "")):
            brief_ov["vocals.language"] = "German"

    quality_preset = str(req.get("quality_preset") or "").strip().lower()
    preset_cfg = PLENIO_QUALITY_PRESETS.get(quality_preset)
    if preset_cfg:
        brief_ov["yue2_steps"] = preset_cfg["yue2_steps"]
        brief_ov["lyrics_fidelity"] = preset_cfg["lyrics_fidelity"]

    for k in ("genre", "mood", "description"):
        if fields.get(k):
            brief_ov[k] = str(fields[k])
    if vocals != "instrumental" and "vocals.voice" in fields:
        brief_ov["vocals.voice"] = str(fields.get("vocals.voice") or "")

    hq_on = bool(fields.get("finish.hq_mastering", True))
    if preset_cfg and preset_cfg.get("hq_mastering"):
        hq_on = True

    overrides: dict[Any, Any] = {
        2: {"audio": uploaded_audio},
        4: brief_ov,
        10: {"review": "continue"},
        20: {"review": "continue"},
        35: {"hq_mastering": hq_on},
    }
    if 36 in conv.top.nodes and get_object_info("PlenioPreset"):
        overrides[36] = {"preset": quality_preset or "standard"}
    asr_info = get_object_info("PlenioTranscribeLyrics")
    asr_req = (asr_info.get("input") or {}).get("required") or {}
    asr_spec = asr_req.get("engine")
    asr_choices = asr_spec[0] if isinstance(asr_spec, (list, tuple)) and asr_spec and isinstance(asr_spec[0], list) else []
    if asr_choices and "Cohere Transcribe 2" not in asr_choices:
        overrides[13] = {"engine": "Qwen3-ASR 1.7B"}
        overrides[25] = {"engine": "Qwen3-ASR 1.7B"}
    lyrics_txt = str(fields.get("lyrics") or "").strip()
    unlinks: dict[Any, list[str]] = {}
    if lyrics_txt:
        overrides[20]["sheet_state"] = json.dumps(
            {"schema": "plenio.sheet_state/1", "docs": {"lyrics": {"state": "manual", "text": lyrics_txt}}},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        unlinks[20] = ["lyrics"]

    rel = req.get("release") or {}
    overrides[29] = {
        "flac": bool(rel.get("flac", True)),
        "mp3": bool(rel.get("mp3", False)),
        "wav": bool(rel.get("wav", False)),
        "song_page": bool(rel.get("song_page", False)),
    }

    modes: dict[int, int] = {}
    outputs = [28, 29]
    if fields.get("finish.cover_art"):
        modes[31] = 0
        modes[32] = 0
        outputs.append(32)
        overrides[31] = {"noise_seed": random.randint(1, 2**53 - 1)}
    else:
        modes[31] = 2
        modes[32] = 2
        unlinks.setdefault(29, []).append("cover")

    if vocals != "instrumental":
        lora_info = get_object_info("LoraLoader")
        req_l = (lora_info.get("input") or {}).get("required") or {}
        l_spec = req_l.get("lora_name")
        l_choices = l_spec[0] if isinstance(l_spec, (list, tuple)) and l_spec and isinstance(l_spec[0], list) else []
        if not any("ar_lora_inst_v3abc_comfyui" in str(c).lower() for c in l_choices):
            modes[6] = 4

    prompt = conv.convert(outputs, overrides=overrides, modes=modes, unlinks=unlinks)
    return resolve_prompt_models(prompt)


def start_plenio_v2_job(req: dict) -> dict:
    """Runs an Enhance & Master or YuE2 Cover job."""
    template = (req.get("template") or "").strip()
    if template not in ("enhance-master", "yue2-cover"):
        raise ValueError(f"Unsupported Plenio v2 template: {template}")
    if template == "enhance-master":
        _require_plenio_v2()
    audio_b64 = req.get("audio_b64") or ""
    audio_name = os.path.basename(req.get("audio_name") or "source.mp3")
    if not audio_b64:
        raise ValueError(_tr("No audio file provided.", "Keine Audiodatei ausgewählt."))
    if "," in audio_b64 and audio_b64.startswith("data:"):
        audio_b64 = audio_b64.split(",", 1)[1]
    raw_bytes = base64.b64decode(audio_b64)

    if template == "yue2-cover" and os.path.isfile(_cover_workflow_path()):
        job = new_job("render", 1)
        title_hint = (req.get("title") or os.path.splitext(audio_name)[0] or "Cover").strip()

        def cover_worker():
            try:
                job["status"] = "running"
                job["phase"] = "phase.preparing"
                job["progress"] = 0.05
                upload_name = audio_name
                upload_bytes = raw_bytes
                ffmpeg_bin = shutil.which("ffmpeg")
                if ffmpeg_bin and os.path.splitext(audio_name)[1].lower() not in (".wav",):
                    tmp_in = os.path.join(RENDERS_DIR, f"_cov_in_{uuid.uuid4().hex[:8]}{os.path.splitext(audio_name)[1] or '.mp3'}")
                    tmp_out = os.path.join(RENDERS_DIR, f"_cov_clean_{uuid.uuid4().hex[:8]}.flac")
                    try:
                        with open(tmp_in, "wb") as tf:
                            tf.write(raw_bytes)
                        subprocess.run(
                            [ffmpeg_bin, "-y", "-i", tmp_in, "-vn", "-map_metadata", "-1", "-c:a", "flac", tmp_out],
                            check=True,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        )
                        with open(tmp_out, "rb") as tf:
                            upload_bytes = tf.read()
                        upload_name = (os.path.splitext(audio_name)[0] or "source") + ".flac"
                    except Exception as conv_err:
                        print("[AI Cover] ffmpeg pre-clean skipped:", conv_err)
                    finally:
                        for tp in (tmp_in, tmp_out):
                            try:
                                if os.path.isfile(tp):
                                    os.remove(tp)
                            except OSError:
                                pass
                up_name = client().upload_input_file(upload_name, upload_bytes)
                prompt = _build_yue2_cover_prompt(up_name, req)
                cover_req = {
                    "mode": "review",
                    "brief": {"vocals": (req.get("fields") or {}).get("vocals", "original lyrics")},
                    "sheet": {
                        "title": title_hint,
                        "style": str((req.get("fields") or {}).get("description") or (req.get("fields") or {}).get("genre") or "").strip(),
                        "lyrics": str((req.get("fields") or {}).get("lyrics") or "").strip(),
                    },
                    "options": {
                        "engine": "yue2",
                        "cover": bool((req.get("fields") or {}).get("finish.cover_art")),
                        "export": {"song_page": bool((req.get("release") or {}).get("song_page", False))},
                    },
                }

                def finish_cover(j):
                    _postprocess_song_results(j, cover_req, False)

                run_job(job, [prompt], cover_req, finish_cover)
            except Exception as err:  # noqa: BLE001
                traceback.print_exc()
                job["status"] = "error"
                job["error"] = str(err)

        threading.Thread(target=cover_worker, daemon=True).start()
        return job

    job = new_job(f"v2_{template}", 1)
    fields = dict(req.get("fields") or {})
    if template == "yue2-cover" and fields.get("vocals") == "sung":
        fields["vocals"] = "new lyrics" if str(fields.get("lyrics") or "").strip() else "original lyrics"
    stems = bool(req.get("stems", False))
    title_hint = (req.get("title") or os.path.splitext(audio_name)[0] or template).strip()

    def worker():
        try:
            job["status"] = "running"
            job["phase"] = "phase.preparing"
            job["progress"] = 0.05
            up = client().plenio_v2_upload(audio_name, raw_bytes)
            fields["source.audio"] = up.get("name") or audio_name
            payload: dict[str, Any] = {"template": template, "fields": fields, "stems": stems}
            if isinstance(req.get("release"), dict):
                payload["release"] = req["release"]
            v2_job = client().plenio_v2_create_job(payload)
            v2_id = v2_job.get("id")
            if not v2_id:
                raise ComfyError(_tr(f"Plenio v2 did not return job id: {v2_job}", f"Plenio v2 hat keine Job-ID zurückgegeben: {v2_job}"))

            cur = _poll_plenio_v2_job(job, v2_id)
            if cur.get("status") == "cancelled":
                return

            files = (cur.get("result") or {}).get("files") or []
            song_sub = _sanitize_song_folder_name(title_hint, fallback=v2_id[:8]) if _song_subfolders_enabled() else ""
            media = _download_plenio_v2_media(v2_id, files, subfolder=song_sub)
            if not any(m["kind"] == "audio" for m in media):
                raise ComfyError(_tr("No audio returned by Plenio v2.", "Plenio v2 hat keine Audiodatei geliefert."))
            custom_music_dir = _get_custom_music_output_dir()
            if custom_music_dir:
                _move_media_to_custom_dir(media, custom_music_dir, song_subfolder=song_sub)

            has_sep_stems = any(
                m.get("role") in ("stem_vocals", "stem_drums", "stem_bass", "stem_other")
                for m in media
            )
            if template == "enhance-master" and stems and not has_sep_stems and not job.get("cancel"):
                target_base = custom_music_dir or RENDERS_DIR
                dest_dir = os.path.join(target_base, *song_sub.split("/")) if song_sub else target_base
                try:
                    uploaded_name = up.get("name") or audio_name
                    mastered_item = next(
                        (
                            m for m in media
                            if m.get("kind") == "audio"
                            and m.get("role") != "stem_raw"
                            and str(m.get("name") or "").lower().endswith(".flac")
                        ),
                        None,
                    ) or next(
                        (
                            m for m in media
                            if m.get("kind") == "audio" and m.get("role") != "stem_raw"
                        ),
                        None,
                    )
                    if mastered_item:
                        mastered_path = os.path.join(dest_dir, os.path.basename(mastered_item.get("name") or ""))
                        if os.path.isfile(mastered_path):
                            with open(mastered_path, "rb") as m_fh:
                                m_up = client().plenio_v2_upload(os.path.basename(mastered_path), m_fh.read())
                            if m_up.get("name"):
                                uploaded_name = m_up["name"]
                    extra_stems = _run_plenio_comfy_stems_fallback(
                        job, uploaded_name, title_hint, dest_dir, song_sub=song_sub
                    )
                    media.extend(extra_stems)
                except Exception as stem_err:
                    print("Plenio BS-RoFormer stems fallback failed:", stem_err)
                    traceback.print_exc()

            job["results"] = [{"media": media, "texts": [], "record": None}]
            job["progress"] = 1.0
            job["phase"] = "phase.done"
            job["status"] = "done"

            with _history_lock:
                history = load_json(HISTORY_PATH, [])
                prefix = "✨ " if template == "enhance-master" else "🎤 "
                history.insert(0, {
                    "id": uuid.uuid4().hex[:10],
                    "ts": int(time.time()),
                    "title": f"{prefix}{title_hint}",
                    "brief": fields if template == "yue2-cover" else None,
                    "sheet": None,
                    "options": {"plenio_v2": template, "stems": stems},
                    "media": media,
                    "texts": [],
                    "auto": False,
                })
                save_json(HISTORY_PATH, history[:200])
        except Exception as err:  # noqa: BLE001
            traceback.print_exc()
            job["status"] = "error"
            job["error"] = str(err)

    threading.Thread(target=worker, daemon=True).start()
    return job


def _move_file_clean(src: str, dst: str) -> bool:
    """Move src to dst, falling back to copy+remove if cross-device move fails."""
    if not src or not os.path.isfile(src):
        return False
    if os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(dst)):
        return True
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        return True
    except Exception:
        try:
            shutil.copy2(src, dst)
            os.remove(src)
            return True
        except Exception:
            return False


def _move_media_to_custom_dir(
    media_items: list[dict],
    custom_music_dir: str,
    tmp_song: str | None = None,
    song_subfolder: str = "",
) -> None:
    """Move generated audio/subtitle/image files from ComfyUI output or RENDERS_DIR into custom_music_dir (and optional song_subfolder)."""
    if not custom_music_dir:
        return
    safe_sub = _safe_rel_subpath(song_subfolder)
    dest_dir = os.path.join(custom_music_dir, *safe_sub.split("/")) if safe_sub else custom_music_dir
    os.makedirs(dest_dir, exist_ok=True)
    for m_item in media_items:
        m_url = m_item.get("url") or ""
        m_qs = urllib.parse.parse_qs(urllib.parse.urlparse(m_url).query)
        m_fn = os.path.basename((m_qs.get("filename") or [""])[0] or m_item.get("name") or "")
        if not m_fn:
            continue
        is_local = m_qs.get("source") == ["local"]
        is_sub = m_item.get("kind") == "subtitle"
        old_sub = _safe_rel_subpath((m_qs.get("subfolder") or [""])[0] or m_item.get("subfolder") or "")
        src_local_dir = os.path.join(RENDERS_DIR, *old_sub.split("/")) if old_sub else RENDERS_DIR

        if is_sub:
            clean_fn = re.sub(r"^render_[a-f0-9]+_", "", m_fn)
            src_local = os.path.join(src_local_dir, m_fn)
            dst_clean = os.path.join(dest_dir, clean_fn)
            if os.path.isfile(dst_clean):
                if os.path.isfile(src_local) and os.path.normcase(os.path.abspath(src_local)) != os.path.normcase(os.path.abspath(dst_clean)):
                    try:
                        os.remove(src_local)
                    except OSError:
                        pass
                m_item["name"] = clean_fn
                m_item["url"] = _build_local_view_url(clean_fn, subfolder=safe_sub, download=True)
                if safe_sub:
                    m_item["subfolder"] = safe_sub
            elif os.path.isfile(src_local):
                if _move_file_clean(src_local, dst_clean):
                    m_item["name"] = clean_fn
                    m_item["url"] = _build_local_view_url(clean_fn, subfolder=safe_sub, download=True)
                    if safe_sub:
                        m_item["subfolder"] = safe_sub
            continue

        if is_local:
            src_local = os.path.join(src_local_dir, m_fn)
            dst_file = os.path.join(dest_dir, m_fn)
            if os.path.normcase(os.path.abspath(src_local)) != os.path.normcase(os.path.abspath(dst_file)):
                _move_file_clean(src_local, dst_file)
            m_item["url"] = _build_local_view_url(m_fn, subfolder=safe_sub)
            if safe_sub:
                m_item["subfolder"] = safe_sub
            continue

        # ComfyUI output item: move directly from ComfyUI's output subfolder to dest_dir
        sub = (m_qs.get("subfolder") or [""])[0]
        comfy_out = _resolve_comfy_output_dir(sub)
        comfy_src = os.path.join(comfy_out, m_fn) if comfy_out else ""
        dst_file = os.path.join(dest_dir, m_fn)
        moved = False
        if comfy_src and os.path.isfile(comfy_src):
            moved = _move_file_clean(comfy_src, dst_file)
            if moved and comfy_out:
                # Clean up any sidecar SRTs ComfyUI wrote alongside the audio
                stem = os.path.splitext(m_fn)[0]
                for suffix in (" (lines).srt", " (sung).srt"):
                    sc_src = os.path.join(comfy_out, f"{stem}{suffix}")
                    if os.path.isfile(sc_src):
                        sc_dst = os.path.join(dest_dir, f"{stem}{suffix}")
                        if os.path.isfile(sc_dst):
                            try:
                                os.remove(sc_src)
                            except OSError:
                                pass
                        else:
                            _move_file_clean(sc_src, sc_dst)
        elif tmp_song and os.path.isfile(tmp_song) and m_item.get("kind") == "audio":
            moved = _move_file_clean(tmp_song, dst_file)

        if moved:
            m_item["url"] = _build_local_view_url(m_fn, subfolder=safe_sub)
            if safe_sub:
                m_item["subfolder"] = safe_sub


def _postprocess_song_results(j: dict, req: dict, auto: bool) -> None:
    """Runs voice swap, SRT generation/translation, custom output copy, and history saving."""
    has_any_audio = any(m.get("kind") == "audio" for res in j["results"] for m in res.get("media", []))
    if not has_any_audio:
        raise ComfyError(_tr(
            "ComfyUI did not produce an audio output. Please check the workflow or ComfyUI logs.",
            "ComfyUI hat keine Audiodatei erzeugt. Bitte den Workflow oder die ComfyUI-Logs prüfen.",
        ))
    new_history_entries = []
    options = req.get("options") or {}
    is_ace_flash = options.get("engine") == "ace_flash"
    vswap = options.get("voice_swap")
    export_opts = options.get("export") or {}
    want_srt = export_opts.get("lyrics_srt", True)
    if str((req.get("brief") or {}).get("vocals") or "").strip().lower() == "instrumental":
        want_srt = False
    want_srt_en = bool(options.get("srt_en", True))
    ace_want_flac = bool(export_opts.get("flac"))
    ace_want_mp3 = bool(export_opts.get("mp3"))
    ace_want_wav = bool(export_opts.get("wav"))
    if is_ace_flash and not (ace_want_flac or ace_want_mp3 or ace_want_wav):
        ace_want_flac = True
    for res in j["results"]:
        audio = [m for m in res["media"] if m["kind"] == "audio"]
        tmp_song = None
        if audio:
            first_audio = audio[0]
            song_name = first_audio["name"]
            if vswap or want_srt or (is_ace_flash and ace_want_wav):
                try:
                    tmp_song = os.path.join(RENDERS_DIR, f"render_{j['id']}_{os.path.basename(song_name)}")
                    fetch_audio_to_file(first_audio["url"], tmp_song)
                except Exception as ex:
                    print("Fetching rendered audio failed:", ex)

        if vswap and audio and tmp_song and os.path.isfile(tmp_song):
            try:
                if not IS_FROZEN:
                    importlib.reload(voice_swap)
                j["phase"] = "phase.converting_voice"
                first_audio = audio[0]
                song_name = first_audio["name"]
                v_res = voice_swap.voice_swap_pipeline(
                    song_input_path=tmp_song,
                    output_dir=RENDERS_DIR,
                    model_name=options.get("voice_model"),
                    pitch=int(options.get("voice_pitch", 0)),
                    index_rate=float(options.get("voice_index_rate", 0.75)),
                    models_dir=config().get("voice_models_dir"),
                )
                final_name = os.path.basename(v_res["final_song"])
                swapped_media = {
                    "node": "voice_swap",
                    "kind": "audio",
                    "name": f"[{v_res['model']}] {song_name}",
                    "url": f"/api/music/view?filename={urllib.parse.quote(final_name)}&source=local",
                    "temp": False,
                }
                res["media"].insert(0, swapped_media)
                audio.insert(0, swapped_media)
            except Exception as ex:
                print("Auto voice swap failed:", ex)
                traceback.print_exc()

        sub_items = []
        if want_srt and audio:
            try:
                j["phase"] = "phase.translating_srt"
                req_lyrics = (req.get("sheet") or {}).get("lyrics")
                t_lang = srt_translate.get_auto_translation_target(req_lyrics or "") if want_srt_en else None
                src_lang = srt_translate.normalize_whisper_lang((req.get("brief") or {}).get("vocals.language"))
                sub_items = build_subtitles_for_audio(audio[0]["url"], tmp_song, target_lang=t_lang, fallback_lyrics=req_lyrics, source_lang=src_lang)
                res["media"].extend(sub_items)
            except Exception as ex:
                print("Auto SRT generation/translation failed:", ex)
                traceback.print_exc()

        rec = None
        if tmp_song and os.path.isfile(tmp_song):
            try:
                rec = srt_translate.extract_plenio_record_from_flac(tmp_song)
            except Exception:
                pass
        if isinstance(rec, dict):
            res["record"] = rec

        if is_ace_flash and ace_want_wav and tmp_song and os.path.isfile(tmp_song):
            ffmpeg_bin = shutil.which("ffmpeg")
            if ffmpeg_bin:
                try:
                    base_wav_name = os.path.splitext(os.path.basename(audio[0]["name"]))[0] + ".wav"
                    wav_local_path = os.path.join(RENDERS_DIR, base_wav_name)
                    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                    subprocess.run(
                        [ffmpeg_bin, "-y", "-i", tmp_song, "-c:a", "pcm_s16le", wav_local_path],
                        check=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE,
                        creationflags=flags,
                    )
                    wav_media = {
                        "node": "ace_wav_export",
                        "kind": "audio",
                        "name": base_wav_name,
                        "url": _build_local_view_url(base_wav_name),
                        "temp": False,
                    }
                    audio.append(wav_media)
                    res["media"].append(wav_media)
                    if not ace_want_flac:
                        audio = [m for m in audio if not str(m.get("name", "")).lower().endswith(".flac")]
                except Exception as ex:
                    print("ACE Flash WAV export failed:", ex)

        extra_exports: list[dict] = []
        if (options.get("export") or {}).get("song_page") and audio:
            html_items = [m for m in (res.get("media") or []) if str(m.get("name", "")).lower().endswith(".html")]
            if html_items:
                extra_exports.extend(html_items)
            else:
                src_a = next((m for m in audio if not m.get("temp")), audio[0])
                stem_a = os.path.splitext(os.path.basename(src_a.get("name") or ""))[0]
                sub_a = src_a.get("subfolder", "")
                exp_folder = str((options.get("export") or {}).get("folder") or "plenio").strip("/")
                if stem_a:
                    cands = (f"{stem_a}.html", re.sub(r"_[^_]+_final$", "", stem_a) + ".html")
                    locs = [(sub_a, "temp" if src_a.get("temp") else "output")]
                    if (exp_folder, "output") not in locs:
                        locs.append((exp_folder, "output"))
                    found_html = False
                    for cand_html in cands:
                        if found_html:
                            break
                        for try_sub, try_tp in locs:
                            try:
                                raw_html, _ = client().view(cand_html, try_sub, try_tp)
                                if raw_html:
                                    local_html = os.path.join(RENDERS_DIR, os.path.basename(cand_html))
                                    with open(local_html, "wb") as hf:
                                        hf.write(raw_html)
                                    hm = {
                                        "node": "song_page_html",
                                        "kind": "other",
                                        "name": os.path.basename(cand_html),
                                        "url": _build_local_view_url(os.path.basename(cand_html)),
                                        "temp": False,
                                    }
                                    extra_exports.append(hm)
                                    res["media"].append(hm)
                                    found_html = True
                                    break
                            except Exception:
                                pass

        kept_media = (audio if is_ace_flash else (audio[:2] if vswap else audio[:1])) + sub_items + extra_exports
        req_sheet = dict(req.get("sheet") or {})
        req_brief = req.get("brief") or {}
        if isinstance(rec, dict):
            for k in ("title", "style", "lyrics", "artwork_prompt"):
                if not req_sheet.get(k) and rec.get(k):
                    req_sheet[k] = rec[k]
        if not req_sheet.get("lyrics") and req_brief.get("vocals.lyrics"):
            req_sheet["lyrics"] = req_brief.get("vocals.lyrics")
        if not req_sheet.get("title") and audio:
            base_audio_title = os.path.splitext(os.path.basename(audio[0].get("name") or ""))[0]
            m_date = re.match(r"^\d{4}-\d{2}-\d{2}\s+(.+)$", base_audio_title)
            req_sheet["title"] = m_date.group(1) if m_date else base_audio_title
        saved_title = req_sheet.get("title") or (req.get("sheet", {}).get("title") if not auto else "")
        song_sub = _sanitize_song_folder_name(saved_title, fallback=j["id"][:8]) if _song_subfolders_enabled() else ""
        custom_music_dir = _get_custom_music_output_dir()
        if custom_music_dir or song_sub:
            _move_media_to_custom_dir(kept_media, custom_music_dir or RENDERS_DIR, tmp_song=tmp_song, song_subfolder=song_sub)
            if tmp_song and os.path.isfile(tmp_song):
                try:
                    os.remove(tmp_song)
                except OSError:
                    pass
        new_history_entries.append({
            "id": uuid.uuid4().hex[:10], "ts": int(time.time()), "title": saved_title,
            "brief": req.get("brief"), "sheet": req_sheet or req.get("sheet"),
            "options": req.get("options"), "record": rec, "media": kept_media, "texts": res.get("texts", []), "auto": auto,
        })
    if new_history_entries:
        with _history_lock:
            history = load_json(HISTORY_PATH, [])
            if not isinstance(history, list):
                history = []
            for entry in reversed(new_history_entries):
                history.insert(0, entry)
            save_json(HISTORY_PATH, history[:200])


def _start_minimax_render(req: dict, auto: bool, count: int) -> dict:
    """Renders 1..count songs using MiniMax Music 3 via Plenio Song API v2."""
    _require_plenio_v2()
    job = new_job("render", count)
    fields = _build_plenio_v2_song_fields(req)
    options = req.get("options") or {}
    stems = bool(options.get("stems", False))
    sheet = req.get("sheet") or {}
    if not auto:
        sheet_lyrics = str(sheet.get("lyrics") or "").strip()
        if sheet_lyrics:
            fields["lyrics_from"] = "my own, sung as written below"
            fields["lyrics"] = sheet_lyrics
        sheet_style = str(sheet.get("style") or "").strip()
        if sheet_style and not fields.get("description"):
            fields["description"] = sheet_style

    def worker():
        try:
            job["status"] = "running"
            results = []
            for idx in range(count):
                if job.get("cancel"):
                    job["status"] = "cancelled"
                    return
                job["index"] = idx
                job["phase"] = "phase.preparing"
                payload: dict[str, Any] = {
                    "template": "minimax-song",
                    "fields": fields,
                    "stems": stems,
                    "review": [],
                }
                try:
                    v2_job = client().plenio_v2_create_job(payload)
                except ComfyError as err:
                    err_low = str(err).lower()
                    if "writer.model" in err_low and "not a choice" in err_low and "writer.model" in fields:
                        print(f"[Plenio v2] Retrying minimax-song without invalid writer.model '{fields['writer.model']}'")
                        fields.pop("writer.model", None)
                        payload["fields"] = fields
                        v2_job = client().plenio_v2_create_job(payload)
                    else:
                        raise
                v2_id = v2_job.get("id")
                if not v2_id:
                    raise ComfyError(_tr(f"Plenio v2 did not return job id: {v2_job}", f"Plenio v2 hat keine Job-ID zurückgegeben: {v2_job}"))

                cur = _poll_plenio_v2_job(job, v2_id, stop_on_review=False)
                if cur.get("status") == "cancelled":
                    return

                files = (cur.get("result") or {}).get("files") or []
                sheet_title = "" if auto else str(sheet.get("title") or "").strip()
                media = _download_plenio_v2_media(v2_id, files, title_hint=sheet_title)
                results.append({"media": media, "texts": [], "record": None})

            job["results"] = results
            _postprocess_song_results(job, req, auto)
            job["progress"] = 1.0
            job["phase"] = "phase.done"
            job["status"] = "done"
        except Exception as err:  # noqa: BLE001
            traceback.print_exc()
            job["status"] = "error"
            job["error"] = str(err)

    threading.Thread(target=worker, daemon=True).start()
    return job


def _ace_flash_workflow_path() -> str:
    for cand in (
        os.path.join(BUNDLE_DIR, "workflows", "music_maker", "ace_flash_api.json"),
        os.path.join(APP_DIR, "workflows", "music_maker", "ace_flash_api.json"),
    ):
        if os.path.isfile(cand):
            return cand
    return os.path.join(BUNDLE_DIR, "workflows", "music_maker", "ace_flash_api.json")


def _check_ace_flash_model() -> tuple[bool, list[str]]:
    """Checks whether ace_music_v1_flash_bf16.safetensors and AceMusicFlash nodes are present in ComfyUI."""
    target = "ace_music_v1_flash_bf16.safetensors"
    missing: list[str] = []
    ckpt_found = False
    nodes_found = False
    try:
        ckpts = client().object_info("CheckpointLoaderSimple")
        choices = (
            ckpts.get("CheckpointLoaderSimple", {})
            .get("input", {})
            .get("required", {})
            .get("ckpt_name", [[]])[0]
        )
        if any(os.path.basename(str(c)) == target for c in (choices or [])):
            ckpt_found = True
    except Exception:
        pass
    if not ckpt_found:
        comfy_dir = config().get("comfy_dir") or ""
        if comfy_dir and os.path.isfile(os.path.join(comfy_dir, "models", "checkpoints", target)):
            ckpt_found = True
    if not ckpt_found:
        missing.append(target)

    try:
        ace_info = client().object_info("AceMusicFlashGenerateABC")
        if isinstance(ace_info, dict) and "AceMusicFlashGenerateABC" in ace_info:
            nodes_found = True
    except Exception:
        pass
    if not nodes_found:
        missing.append("ComfyUI ≥ 0.48.0 (AceMusicFlashGenerateABC)")

    return (ckpt_found and nodes_found), missing


def _build_ace_flash_prompt(req: dict, auto: bool) -> dict:
    """Builds a ComfyUI API prompt for ACE Music V1 Flash from a MusicMaker request."""
    wf_file = _ace_flash_workflow_path()
    if not os.path.isfile(wf_file):
        raise ComfyError(f"ACE Flash workflow not found: {wf_file}")
    with open(wf_file, "r", encoding="utf-8") as f:
        prompt = json.load(f)

    brief = req.get("brief") or {}
    sheet = req.get("sheet") or {}
    options = req.get("options") or {}

    parts = []
    for k in ("genre", "mood", "tempo", "description"):
        val = str(brief.get(k) or "").strip()
        if val:
            parts.append(val)
    voice_val = str(brief.get("vocals.voice") or brief.get("voice") or "").strip()
    if voice_val and str(brief.get("vocals") or "").strip().lower() != "instrumental":
        parts.append(voice_val)
    if not auto and str(sheet.get("style") or "").strip():
        parts.append(str(sheet.get("style")).strip())
    caption = ", ".join(parts) if parts else "upbeat modern pop song"

    is_inst = str(brief.get("vocals") or "").strip().lower() == "instrumental"
    lyrics = ""
    if not is_inst:
        if not auto:
            lyrics = str(sheet.get("lyrics") or "").strip()
        if not lyrics:
            lyrics = str(brief.get("vocals.lyrics") or brief.get("lyrics") or "").strip()

    length_str = str(brief.get("length") or "").lower()
    duration = 120.0
    if "1:" in length_str or "short" in length_str:
        duration = 60.0
    elif "2:" in length_str:
        duration = 120.0
    elif "3:" in length_str:
        duration = 180.0
    elif "4:" in length_str:
        duration = 240.0
    elif "5:" in length_str or "long" in length_str:
        duration = 300.0
    if options.get("duration"):
        try:
            duration = max(15.0, min(600.0, float(options["duration"])))
        except (TypeError, ValueError):
            pass

    seed = int(options.get("seed") or random.randint(1, 2**31 - 1))
    if seed <= 0:
        seed = random.randint(1, 2**31 - 1)

    creativity = _extract_creativity(brief)
    ap_temp, ap_top_p, ap_top_k = _creativity_sampling(creativity, "ace_plan")
    as_temp, as_top_p, as_top_k = _creativity_sampling(creativity, "ace_score")
    at_temp, at_top_p, at_top_k = _creativity_sampling(creativity, "ace_take")

    prompt["2"]["inputs"]["caption"] = caption
    prompt["2"]["inputs"]["lyrics"] = lyrics
    prompt["2"]["inputs"]["duration"] = duration
    prompt["2"]["inputs"]["seed"] = seed
    prompt["2"]["inputs"]["plan_mode.plan_temperature"] = ap_temp
    prompt["2"]["inputs"]["plan_mode.plan_top_p"] = ap_top_p
    prompt["2"]["inputs"]["plan_mode.plan_top_k"] = ap_top_k
    prompt["2"]["inputs"]["abc_temperature"] = as_temp
    prompt["2"]["inputs"]["abc_top_p"] = as_top_p
    prompt["2"]["inputs"]["abc_top_k"] = as_top_k

    prompt["3"]["inputs"]["caption"] = caption
    prompt["3"]["inputs"]["lyrics"] = lyrics
    prompt["3"]["inputs"]["duration"] = duration
    prompt["3"]["inputs"]["seed"] = seed
    prompt["3"]["inputs"]["abc_temperature"] = as_temp
    prompt["3"]["inputs"]["abc_top_p"] = as_top_p
    prompt["3"]["inputs"]["abc_top_k"] = as_top_k
    prompt["3"]["inputs"]["music_temperature"] = at_temp
    prompt["3"]["inputs"]["music_top_p"] = at_top_p
    prompt["3"]["inputs"]["music_top_k"] = at_top_k

    prompt["4"]["inputs"]["seconds"] = duration
    prompt["6"]["inputs"]["seed"] = seed

    quality_preset = str(options.get("quality_preset") or "").strip().lower()
    ace_preset = ACE_FLASH_QUALITY_PRESETS.get(quality_preset)
    if ace_preset:
        prompt["2"]["inputs"]["loop_depth"] = ace_preset["abc_loop_depth"]
        prompt["3"]["inputs"]["loop_depth"] = ace_preset["enc_loop_depth"]
        prompt["6"]["inputs"]["steps"] = ace_preset["steps"]

    export_opts = options.get("export") or {}
    want_flac = bool(export_opts.get("flac"))
    want_mp3 = bool(export_opts.get("mp3"))
    want_wav = bool(export_opts.get("wav"))
    if not (want_flac or want_mp3 or want_wav):
        want_flac = True

    raw_title = (
        str(sheet.get("title") or "").strip()
        or str(brief.get("title") or "").strip()
        or str(req.get("title") or "").strip()
    )
    safe_title = _sanitize_song_folder_name(raw_title, fallback="ace-song") if raw_title else "ace-song"
    export_folder = _safe_rel_subpath(export_opts.get("folder") or "") or "audio"
    filename_prefix = f"{export_folder}/{safe_title}"
    save_node = prompt.get("8")
    if isinstance(save_node, dict) and isinstance(save_node.get("inputs"), dict):
        save_node["inputs"]["filename_prefix"] = filename_prefix
        if want_flac or want_wav:
            save_node["inputs"]["format"] = "flac"
            save_node["inputs"].pop("format.quality", None)
            if want_mp3:
                prompt["9"] = {
                    "class_type": "SaveAudioAdvanced",
                    "inputs": {
                        "audio": list(save_node["inputs"].get("audio", ["7", 0])),
                        "filename_prefix": filename_prefix,
                        "format": "mp3",
                        "format.quality": "V0",
                    },
                }
        else:
            save_node["inputs"]["format"] = "mp3"
            save_node["inputs"]["format.quality"] = "V0"

    return prompt


def start_render(req: dict) -> dict:
    auto = req.get("mode") == "auto"
    count = max(1, min(int(req.get("count") or 1), 50)) if auto else 1
    engine = (req.get("options") or {}).get("engine")
    if engine == "minimax":
        return _start_minimax_render(req, auto, count)
    if engine == "ace_flash":
        prompts = [_build_ace_flash_prompt(req, auto) for _ in range(count)]
        job = new_job("render", count)

        def finish_ace(j):
            _postprocess_song_results(j, req, auto)

        threading.Thread(target=run_job, args=(job, prompts, req, finish_ace), daemon=True).start()
        return job
    conv = converter()
    prompts = [build_render_prompt(conv, req, auto) for _ in range(count)]
    if prompts:
        ckpt_names = {
            os.path.basename(str(node.get("inputs", {}).get("ckpt_name") or ""))
            for node in prompts[0].values()
            if isinstance(node, dict) and isinstance(node.get("inputs"), dict) and node["inputs"].get("ckpt_name")
        }
        for warn in _scan_yue2_checkpoint_depths():
            if not ckpt_names or warn["file"] in ckpt_names:
                if warn.get("severity") == "error":
                    raise ComfyError(warn["message"])
                print(f"[YuE2 Depth Check] WARNING: {warn['message']}")
    job = new_job("render", count)

    def finish(j):
        _postprocess_song_results(j, req, auto)

    threading.Thread(target=run_job, args=(job, prompts, req, finish), daemon=True).start()
    return job


def start_new_take(req: dict) -> dict:
    """Renders a fresh vocal/instrumental take of an existing song, preserving melody/score, lyrics and brief."""
    hist_id = req.get("id")
    history = load_json(HISTORY_PATH, [])
    found = None
    if hist_id:
        for h in history:
            if h.get("id") == hist_id:
                found = h
                break
    if not found and history:
        found = history[0]

    if not found:
        raise ValueError(_tr("No song found to create a new take from.", "Kein Song gefunden, um einen neuen Take zu erzeugen."))

    rec = found.get("record")
    flac_path = None
    for m in (found.get("media") or []):
        if m.get("kind") == "audio" and str(m.get("name", "")).endswith(".flac"):
            candidates = [
                os.path.join(RENDERS_DIR, m["name"]),
                os.path.join(DATA_DIR, m["name"]),
                os.path.join(APP_DIR, "data", "renders", m["name"]),
            ]
            comfy_out = _resolve_comfy_output_dir("plenio")
            if comfy_out:
                candidates.append(os.path.join(comfy_out, m["name"]))
            for cand in candidates:
                if os.path.isfile(cand):
                    flac_path = cand
                    break
            if flac_path:
                break

    if not rec and flac_path and os.path.isfile(flac_path):
        rec = srt_translate.extract_plenio_record_from_flac(flac_path)

    brief = dict(found.get("brief") or {})
    options = copy.deepcopy(found.get("options") or {})
    sheet = dict(found.get("sheet") or {})

    if rec and isinstance(rec.get("documents"), dict):
        docs = rec["documents"]
        for k in ("title", "style", "lyrics", "score", "artwork_prompt"):
            if docs.get(k):
                sheet[k] = docs[k]

    new_render_req = {
        "mode": "review",
        "brief": brief,
        "sheet": sheet,
        "options": options,
        "take_seed": random.randint(1, 2**53 - 1),
        "sheet_states": {
            "title": "manual",
            "style": "manual",
            "lyrics": "manual",
            "artwork_prompt": "manual" if sheet.get("artwork_prompt") else "auto",
        },
    }
    return start_render(new_render_req)


def find_plenio_player_bat() -> str | None:
    cdir = config().get("comfy_dir")
    if cdir:
        cand = os.path.join(cdir, "custom_nodes", "Plenio-Music-Production-System", "Plenio Player.bat")
        if os.path.isfile(cand):
            return cand
    return None


_WINDOWS_FONTS_CACHE: dict[str, str] | None = None


def get_windows_fonts() -> dict[str, str]:
    global _WINDOWS_FONTS_CACHE
    if _WINDOWS_FONTS_CACHE is not None:
        return _WINDOWS_FONTS_CACHE

    fonts: dict[str, str] = {}
    try:
        import winreg
    except ImportError:
        winreg = None

    if winreg:
        keys = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"),
        ]
        windir = os.environ.get("WINDIR", r"C:\Windows")
        sys_fonts_dir = os.path.join(windir, "Fonts")
        local_appdata = os.environ.get("LOCALAPPDATA", "")
        user_fonts_dir = os.path.join(local_appdata, r"Microsoft\Windows\Fonts") if local_appdata else ""

        for root_hkey, subkey in keys:
            try:
                with winreg.OpenKey(root_hkey, subkey) as key:
                    count = winreg.QueryInfoKey(key)[1]
                    for i in range(count):
                        try:
                            name, val, _ = winreg.EnumValue(key, i)
                            clean_name = name.split(" (")[0].strip()
                            if not clean_name:
                                continue
                            if os.path.isabs(val):
                                font_path = val
                            else:
                                cand = os.path.join(sys_fonts_dir, val)
                                if os.path.exists(cand):
                                    font_path = cand
                                elif user_fonts_dir and os.path.exists(os.path.join(user_fonts_dir, val)):
                                    font_path = os.path.join(user_fonts_dir, val)
                                else:
                                    font_path = cand
                            if clean_name not in fonts and os.path.exists(font_path):
                                fonts[clean_name] = font_path
                        except OSError:
                            pass
            except OSError:
                pass

    if not fonts:
        for std in ("Impact", "Arial", "Segoe UI", "Tahoma", "Verdana", "Georgia", "Comic Sans MS", "Trebuchet MS", "Times New Roman"):
            fonts[std] = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", f"{std.lower().replace(' ', '')}.ttf")

    _WINDOWS_FONTS_CACHE = fonts
    return fonts


def get_fonts_payload() -> dict:
    fmap = get_windows_fonts()
    sorted_names = sorted(fmap.keys(), key=lambda s: s.lower())
    default_font = "Impact" if "Impact" in fmap else ("Arial" if "Arial" in fmap else (sorted_names[0] if sorted_names else "Impact"))
    return {
        "fonts": sorted_names,
        "default": default_font,
    }


def render_video_ffmpeg(audio_url: str, title: str = "Song", aspect: str = "16:9",
                         cover_url: str | None = None, srt_url: str | None = None,
                         style: str = "retro", bg_video_url: str | None = None,
                         duration_mode: str = "audio",
                         subtitle_font: str = "Impact",
                         include_subtitles: bool = True,
                         subtitle_offset: float = 0.0,
                         subtitle_speed: float = 1.0,
                         audio_start: float = 0.0,
                         audio_duration: float | None = None) -> dict:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise ValueError(_tr("FFmpeg is not installed on this system.", "FFmpeg ist auf diesem System nicht installiert."))

    ts = int(time.time())
    safe_title = re.sub(r'[\s<>:"/\\|?*]+', "_", title).strip("_")[:60] or "song"
    audio_tmp = os.path.join(RENDERS_DIR, f"temp_vid_{ts}.flac")
    fetch_audio_to_file(audio_url, audio_tmp)

    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    # Trim audio if a specific clip / range is requested
    if (audio_start > 0.001 or (audio_duration is not None and audio_duration > 0.001)) and os.path.isfile(audio_tmp):
        cut_tmp = os.path.join(RENDERS_DIR, f"temp_vid_cut_{ts}.flac")
        cut_cmd = [ffmpeg_bin, "-y"]
        if audio_start > 0.001:
            cut_cmd.extend(["-ss", f"{audio_start:.3f}"])
        cut_cmd.extend(["-i", audio_tmp])
        if audio_duration is not None and audio_duration > 0.001:
            cut_cmd.extend(["-t", f"{audio_duration:.3f}"])
        cut_cmd.extend(["-c:a", "flac", cut_tmp])
        proc_cut = subprocess.run(cut_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180, creationflags=flags)
        if proc_cut.returncode == 0 and os.path.isfile(cut_tmp):
            try:
                os.remove(audio_tmp)
            except OSError:
                pass
            audio_tmp = cut_tmp
        else:
            print(f"[Video Render] Audio cut failed: {proc_cut.stderr.decode('utf-8', 'replace')[-200:]}")

    bg_video_tmp = None
    is_custom_image = style == "custom_image"
    if bg_video_url:
        try:
            url_path = urllib.parse.urlparse(bg_video_url).path
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(bg_video_url).query)
            fn = qs.get("filename", [""])[0] or url_path
            ext = os.path.splitext(fn)[1].lower() or (".png" if is_custom_image else ".mp4")
            if ext in (".png", ".jpg", ".jpeg", ".webp"):
                is_custom_image = True
            bg_video_tmp = os.path.join(RENDERS_DIR, f"temp_vid_bg_{ts}{ext}")
            fetch_audio_to_file(bg_video_url, bg_video_tmp)
        except Exception as ex:
            print(f"[Video Render] Error fetching custom background media: {ex}")
            bg_video_tmp = None

    cover_tmp = None
    if cover_url:
        try:
            cover_tmp = os.path.join(RENDERS_DIR, f"temp_vid_cov_{ts}.png")
            fetch_audio_to_file(cover_url, cover_tmp)
        except Exception:
            cover_tmp = None

    srt_tmp = None
    is_temp_srt = False
    is_translated_srt = bool(srt_url and re.search(r"\([a-z]{2}\)\.srt|\.[a-z]{2}\.srt", srt_url, re.IGNORECASE))
    if include_subtitles and audio_tmp and os.path.isfile(audio_tmp) and not is_translated_srt:
        # Always prefer vocal-isolated Forced Alignment from the actual audio file + lyrics
        try:
            auto_srt = srt_translate.extract_srt_from_flac(audio_tmp)
            if auto_srt:
                srt_tmp = os.path.join(RENDERS_DIR, f"temp_vid_sub_{ts}.srt")
                with open(srt_tmp, "w", encoding="utf-8") as sfh:
                    sfh.write(auto_srt)
                is_temp_srt = True
        except Exception as ex:
            print(f"[Video Render] Auto-extract subtitles from audio FLAC skipped: {ex}")

    if srt_url and not (srt_tmp and os.path.isfile(srt_tmp)):
        try:
            srt_tmp = os.path.join(RENDERS_DIR, f"temp_vid_sub_{ts}.srt")
            fetch_audio_to_file(srt_url, srt_tmp)
            is_temp_srt = True
        except Exception:
            srt_tmp = None

    if include_subtitles and not (srt_tmp and os.path.isfile(srt_tmp)):
        # Auto-extract synchronized subtitles directly from FLAC or match in RENDERS_DIR
        if audio_tmp and os.path.isfile(audio_tmp):
            try:
                auto_srt = srt_translate.extract_srt_from_flac(audio_tmp)
                if auto_srt:
                    srt_tmp = os.path.join(RENDERS_DIR, f"temp_vid_sub_{ts}.srt")
                    with open(srt_tmp, "w", encoding="utf-8") as sfh:
                        sfh.write(auto_srt)
                    is_temp_srt = True
            except Exception as ex:
                print(f"[Video Render] Auto-extract subtitles from audio FLAC skipped: {ex}")

        if not (srt_tmp and os.path.isfile(srt_tmp)):
            safe_query = re.sub(r'[\s_]+', '.*', re.escape(safe_title[:30]))
            for fname in os.listdir(RENDERS_DIR) if os.path.isdir(RENDERS_DIR) else []:
                if fname.lower().endswith(".srt") and re.search(safe_query, fname, re.IGNORECASE):
                    cand = os.path.join(RENDERS_DIR, fname)
                    if os.path.isfile(cand):
                        srt_tmp = cand
                        is_temp_srt = False
                        break

    if include_subtitles and srt_tmp and os.path.isfile(srt_tmp):
        if abs(subtitle_offset) > 0.001 or abs(subtitle_speed - 1.0) > 0.001 or audio_start > 0.001 or (audio_duration is not None and audio_duration > 0.001):
            try:
                with open(srt_tmp, "r", encoding="utf-8-sig") as sfh:
                    raw_sub = sfh.read()
                adj_sub = srt_translate.adjust_srt_timing(
                    raw_sub,
                    offset_sec=subtitle_offset,
                    speed_factor=subtitle_speed,
                    clip_start=audio_start,
                    clip_duration=audio_duration
                )
                adj_tmp = os.path.join(RENDERS_DIR, f"temp_vid_sub_adj_{ts}.srt")
                with open(adj_tmp, "w", encoding="utf-8") as sfh:
                    sfh.write(adj_sub)
                if is_temp_srt and srt_tmp != adj_tmp:
                    try:
                        os.remove(srt_tmp)
                    except OSError:
                        pass
                srt_tmp = adj_tmp
                is_temp_srt = True
            except Exception as ex:
                print(f"[Video Render] Adjust SRT timing failed: {ex}")

    out_name = f"video_{safe_title}_{ts}.mp4"
    out_path = os.path.join(RENDERS_DIR, out_name)

    is_portrait = aspect == "9:16"
    w, h = (1080, 1920) if is_portrait else (1920, 1080)
    wave_w, wave_h = (920, 160) if is_portrait else (1280, 140)
    fg_w, fg_h = (880, 880) if is_portrait else (680, 680)

    cmd = [ffmpeg_bin, "-y"]
    has_bg_media = bool(bg_video_tmp and os.path.isfile(bg_video_tmp))
    has_cover = bool(cover_tmp and os.path.isfile(cover_tmp))

    if has_bg_media:
        if is_custom_image:
            # Custom static image looped for the full duration
            cmd.extend(["-loop", "1", "-i", bg_video_tmp])
            cmd.extend(["-i", audio_tmp])
        elif duration_mode == "video":
            # Video plays once and dictates duration; audio loops if shorter or cuts if longer
            cmd.extend(["-i", bg_video_tmp])
            cmd.extend(["-stream_loop", "-1", "-i", audio_tmp])
        else:
            # Song dictates duration; video loops seamlessly (strip audio from bg video so it doesn't limit length)
            cmd.extend(["-stream_loop", "-1", "-an", "-i", bg_video_tmp])
            cmd.extend(["-i", audio_tmp])
    elif has_cover:
        cmd.extend(["-loop", "1", "-i", cover_tmp])
        cmd.extend(["-i", audio_tmp])
    else:
        bg_col = "0x0b0420" if style == "retro" else "0x050811" if style == "stars" else "0x0f1117"
        cmd.extend(["-f", "lavfi", "-i", f"color=c={bg_col}:s={w}x{h}:r=30"])
        cmd.extend(["-i", audio_tmp])

    # If both custom background media AND cover are present, cover is input 2
    if has_bg_media and has_cover and not is_custom_image:
        cmd.extend(["-loop", "1", "-i", cover_tmp])

    # Audio wave generator filter based on style
    if style == "bars":
        audio_filter = f"[1:a]showfreqs=s={wave_w}x{wave_h}:mode=bar:colors=0x7c5cff|0x33d6a6:scale=log[wave]"
    elif style == "scope":
        audio_filter = f"[1:a]showwaves=s={wave_w}x{wave_h}:mode=line:colors=0x33d6a6[wave]"
    elif style == "radial":
        audio_filter = f"[1:a]avectorscope=s={wave_w}x{wave_h}:m=lissajous:draw=line:rc=124:gc=92:bc=255[wave]"
    elif style == "stars":
        audio_filter = f"[1:a]showwaves=s={wave_w}x{wave_h}:mode=p2p:colors=0xffffff|0x33d6a6[wave]"
    elif style == "retro":
        audio_filter = f"[1:a]showwaves=s={wave_w}x{wave_h}:mode=cline:colors=0xff007f|0x33d6a6[wave]"
    else:  # blur / custom / custom_image
        audio_filter = f"[1:a]showwaves=s={wave_w}x{wave_h}:mode=cline:colors=0x33d6a6|0x7c5cff[wave]"

    filters = []
    if has_bg_media:
        # Keep custom media pure: no waveform overlay, no extra elements unless subtitles are present
        filters.append(f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[v2]")
    elif has_cover:
        filters.append(f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},gblur=sigma=22[bg]")
        filters.append(f"[0:v]scale={fg_w}:{fg_h}:force_original_aspect_ratio=decrease[fg]")
        if is_portrait:
            filters.append(f"[bg][fg]overlay=(W-w)/2:200[v1]")
            filters.append(audio_filter)
            filters.append(f"[v1][wave]overlay=(W-w)/2:H-480[v2]")
        else:
            filters.append(f"[bg][fg]overlay=(W-w)/2:(H-h)/2-50[v1]")
            filters.append(audio_filter)
            filters.append(f"[v1][wave]overlay=(W-w)/2:H-160[v2]")
    else:
        filters.append("[0:v]null[v1]")
        filters.append(audio_filter)
        filters.append(f"[v1][wave]overlay=(W-w)/2:(H-h)/2[v2]")

    last_v = "v2"
    if include_subtitles and srt_tmp and os.path.isfile(srt_tmp):
        escaped_srt = srt_tmp.replace("\\", "/").replace(":", r"\:")
        fsize = 38 if is_portrait else 34
        font_map = get_windows_fonts()
        chosen_font = (subtitle_font or "Impact").strip()
        font_path = font_map.get(chosen_font)
        windir = os.environ.get("WINDIR", r"C:\Windows")
        default_sys_fonts = os.path.join(windir, "Fonts")
        font_dir = os.path.dirname(font_path) if font_path and os.path.isfile(font_path) else default_sys_fonts
        font_dir_escaped = font_dir.replace("\\", "/").replace(":", r"\:")
        safe_font = re.sub(r"['\",:;=\[\]\\/]", "", chosen_font).strip() or "Impact"
        filters.append(f"[{last_v}]subtitles=filename='{escaped_srt}':fontsdir='{font_dir_escaped}':force_style='Fontname={safe_font},FontSize={fsize},PrimaryColour=&H00ffffff,OutlineColour=&HB0000000,BorderStyle=1,Outline=3.0,Shadow=1.5,Alignment=2,MarginV=45'[vout]")
        last_v = "vout"

    cmd.extend(["-filter_complex", ";".join(filters)])
    cmd.extend(["-map", f"[{last_v}]", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out_path])

    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600, creationflags=flags)

    # Clean up temp inputs
    for tmp in (audio_tmp, cover_tmp, bg_video_tmp):
        if tmp and os.path.isfile(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    if is_temp_srt and srt_tmp and os.path.isfile(srt_tmp):
        try:
            os.remove(srt_tmp)
        except OSError:
            pass

    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace")[-500:]
        raise ValueError(f"FFmpeg error: {err}")

    return {
        "ok": True,
        "name": out_name,
        "url": f"/api/music/view?filename={urllib.parse.quote(out_name)}&source=local",
        "download_url": f"/api/music/view?filename={urllib.parse.quote(out_name)}&source=local&download=1",
    }


def import_song_to_history(filename: str, raw_bytes: bytes) -> dict:
    """Import an audio file into the MusicMaker history and restore embedded Plenio metadata."""
    if not raw_bytes:
        raise ValueError("Empty audio file")
    if len(raw_bytes) > 500 * 1024 * 1024:
        raise ValueError("Invalid file size (max 500 MB)")

    raw_base = os.path.basename(str(filename or "imported.flac")).strip()
    raw_base = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", raw_base) or "imported.flac"
    stem, ext = os.path.splitext(raw_base)
    ext = ext.lower()
    if ext not in AUDIO_EXT:
        raise ValueError(f"Unsupported audio format: {ext or 'unknown'}")

    # Write to a temp path first so we can inspect embedded Plenio metadata (.flac)
    tmp_name = f"import_tmp_{uuid.uuid4().hex[:8]}{ext}"
    tmp_path = os.path.join(RENDERS_DIR, tmp_name)
    os.makedirs(RENDERS_DIR, exist_ok=True)
    with open(tmp_path, "wb") as f_out:
        f_out.write(raw_bytes)

    rec = None
    try:
        if ext == ".flac":
            rec = srt_translate.extract_plenio_record_from_flac(tmp_path)

        docs = (rec.get("documents") or {}) if isinstance(rec, dict) else {}

        def _doc_text(key: str) -> str:
            val = docs.get(key)
            if isinstance(val, dict):
                return str(val.get("text") or "").strip()
            return str(val or "").strip()

        clean_stem = re.sub(r"^\d{4}-\d{2}-\d{2}[\s_-]+", "", stem).strip() or stem
        title = _doc_text("title") or (str(rec.get("title") or "").strip() if isinstance(rec, dict) else "") or clean_stem
        style = _doc_text("style")
        lyrics = _doc_text("lyrics")
        artwork_prompt = _doc_text("artwork_prompt")
        score = _doc_text("score")

        sheet = {
            "title": title,
            "style": style,
            "lyrics": lyrics,
            "artwork_prompt": artwork_prompt,
            "score": score,
        }
        has_plenio = bool(isinstance(rec, dict) and rec)
        has_sheet = any((style, lyrics, artwork_prompt, score))

        dest_root = _get_custom_music_output_dir() or RENDERS_DIR
        song_sub = _sanitize_song_folder_name(title) if _song_subfolders_enabled() else ""
        dest_dir = os.path.join(dest_root, song_sub) if song_sub else dest_root
        os.makedirs(dest_dir, exist_ok=True)

        final_name = f"{stem}{ext}"
        final_path = os.path.join(dest_dir, final_name)
        counter = 1
        while os.path.exists(final_path):
            final_name = f"{stem}_{counter}{ext}"
            final_path = os.path.join(dest_dir, final_name)
            counter += 1

        shutil.move(tmp_path, final_path)
        tmp_path = ""

        url_qs = f"filename={urllib.parse.quote(final_name)}"
        if song_sub:
            url_qs += f"&subfolder={urllib.parse.quote(song_sub)}"
        url_qs += "&source=local"
        audio_url = f"/api/music/view?{url_qs}"

        media_item = {
            "node": "import",
            "kind": "audio",
            "name": final_name,
            "url": audio_url,
            "temp": False,
        }
        if song_sub:
            media_item["subfolder"] = song_sub

        entry = {
            "id": uuid.uuid4().hex[:10],
            "ts": int(time.time()),
            "title": title,
            "brief": None,
            "sheet": sheet if has_sheet else None,
            "options": {
                "imported": True,
                "engine": "yue2",
                "plenio_record": has_plenio,
                "original_created": rec.get("created") if isinstance(rec, dict) else None,
            },
            "media": [media_item],
            "texts": [],
            "auto": False,
        }
        if isinstance(rec, dict) and isinstance(rec.get("timings"), dict):
            entry["record"] = {"timings": rec["timings"]}

        with _history_lock:
            history = load_json(HISTORY_PATH, [])
            if not isinstance(history, list):
                history = []
            history.insert(0, entry)
            save_json(HISTORY_PATH, history[:200])

        return {
            "ok": True,
            "entry": entry,
            "has_plenio": has_plenio,
            "has_lyrics": bool(lyrics),
            "has_style": bool(style),
            "has_artwork_prompt": bool(artwork_prompt),
            "has_score": bool(score),
        }
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def delete_history_item(del_id: str) -> dict:
    """Permanently delete a history item and all associated media files from disk."""
    if not del_id:
        return {"ok": False, "error": "No ID provided"}

    known_h_candidates = [
        HISTORY_PATH,
        os.path.join(DATA_DIR, "history.json"),
        os.path.join(APP_DIR, "data", "history.json"),
        os.path.join(APP_DIR, "dist", "data", "history.json"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\tA-MusicMaker\data\history.json"),
    ]
    candidate_renders_dirs = [
        RENDERS_DIR,
        os.path.join(DATA_DIR, "renders"),
        os.path.join(APP_DIR, "data", "renders"),
        os.path.join(APP_DIR, "dist", "data", "renders"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\tA-MusicMaker\data\renders"),
    ]
    custom_music_dir = _get_custom_music_output_dir()
    if custom_music_dir:
        candidate_renders_dirs.insert(0, custom_music_dir)

    files_to_delete = set()
    job_prefixes = set()
    base_stems = set()
    song_subfolders = set()

    # 1. Collect target file names, job prefixes, and base names across history candidates
    for cand_h in known_h_candidates:
        if os.path.isfile(cand_h):
            try:
                h_list = load_json(cand_h, [])
                if isinstance(h_list, list):
                    for h in h_list:
                        if h.get("id") == del_id:
                            for m in (h.get("media") or []):
                                u = m.get("url") or ""
                                m_sub = _safe_rel_subpath(m.get("subfolder") or "")
                                if m_sub:
                                    song_subfolders.add(m_sub)
                                if "filename=" in u:
                                    qs = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
                                    fn = qs.get("filename", [""])[0]
                                    u_sub = _safe_rel_subpath(qs.get("subfolder", [""])[0])
                                    if u_sub and qs.get("source") == ["local"]:
                                        song_subfolders.add(u_sub)
                                    if fn:
                                        bfn = os.path.basename(fn)
                                        files_to_delete.add(bfn)
                                        base_stems.add(os.path.splitext(bfn)[0])
                                n = m.get("name") or ""
                                clean_n = re.sub(r"^\[.*?\]\s*", "", n).strip()
                                if clean_n:
                                    bcn = os.path.basename(clean_n)
                                    files_to_delete.add(bcn)
                                    base_stems.add(os.path.splitext(bcn)[0])
            except Exception as ex:
                print(f"[History Delete] Error inspecting {cand_h}: {ex}")

    # Extract job prefixes like render_1234567890_ or input_1234567890_
    for fn in list(files_to_delete):
        m = re.match(r"^(?:render|input)_([a-f0-9]{8,16})_", fn)
        if m:
            job_id = m.group(1)
            job_prefixes.add(f"render_{job_id}_")
            job_prefixes.add(f"input_{job_id}_")

    def _safe_remove(fpath: str) -> bool:
        if not os.path.isfile(fpath):
            return False
        for _ in range(4):
            try:
                os.remove(fpath)
                return True
            except PermissionError:
                time.sleep(0.06)
            except OSError:
                break
        return False

    deleted_files = []

    # 2. Delete matched files from all candidate renders directories (and song subfolders)
    for r_dir in candidate_renders_dirs:
        if not os.path.isdir(r_dir):
            continue

        scan_dirs = [("", r_dir)]
        for s_sub in song_subfolders:
            sub_path = os.path.join(r_dir, *s_sub.split("/"))
            if _is_path_within(r_dir, sub_path) and os.path.isdir(sub_path):
                scan_dirs.append((s_sub, sub_path))

        for s_label, cur_dir in scan_dirs:
            # Exact filenames
            for fn in list(files_to_delete):
                full_p = os.path.join(cur_dir, fn)
                if _safe_remove(full_p):
                    deleted_files.append(f"{s_label}/{fn}" if s_label else fn)

            # Prefix matches and associated SRTs/videos
            try:
                for entry in os.listdir(cur_dir):
                    entry_p = os.path.join(cur_dir, entry)
                    if not os.path.isfile(entry_p):
                        continue
                    should_del = False
                    for pref in job_prefixes:
                        if entry.startswith(pref):
                            should_del = True
                            break
                    if not should_del and base_stems:
                        for stem in base_stems:
                            if stem and (entry == f"{stem}.flac" or entry.startswith(f"{stem} (lines)") or entry.startswith(f"{stem}.bilingual") or entry.startswith(f"{stem}.en") or entry.startswith(f"{stem}.srt")):
                                should_del = True
                                break
                    if should_del:
                        if _safe_remove(entry_p):
                            deleted_files.append(f"{s_label}/{entry}" if s_label else entry)
            except OSError:
                pass

            if s_label:
                try:
                    shutil.rmtree(cur_dir, ignore_errors=True)
                except OSError:
                    pass

        # Also check stems in uvr_stems subdirectory
        uvr_dir = os.path.join(r_dir, "uvr_stems")
        if os.path.isdir(uvr_dir):
            try:
                for sf in os.listdir(uvr_dir):
                    sfp = os.path.join(uvr_dir, sf)
                    if not os.path.isfile(sfp):
                        continue
                    should_del = False
                    for pref in job_prefixes:
                        if pref and (sf.startswith(pref) or f"_{pref}" in sf):
                            should_del = True
                            break
                    for stem in base_stems:
                        if stem and (sf.startswith(f"{stem}_") or sf.startswith(f"{stem}.") or sf.startswith(f"{stem} ")):
                            should_del = True
                            break
                    if should_del:
                        if _safe_remove(sfp):
                            deleted_files.append(f"uvr_stems/{sf}")
            except OSError:
                pass

    # 3. Remove entry from all history.json candidates (and purge duplicate entries referencing the deleted audio)
    for cand_h in known_h_candidates:
        if os.path.isfile(cand_h):
            try:
                h_list = load_json(cand_h, [])
                if isinstance(h_list, list):
                    new_list = []
                    for h in h_list:
                        if h.get("id") == del_id:
                            continue
                        audio_names = [os.path.basename(m.get("name") or "") for m in (h.get("media") or []) if m.get("kind") == "audio"]
                        audio_urls = [os.path.basename(urllib.parse.parse_qs(urllib.parse.urlparse(m.get("url") or "").query).get("filename", [""])[0]) for m in (h.get("media") or []) if m.get("kind") == "audio"]
                        if any(an in deleted_files for an in audio_names if an) or any(au in deleted_files for au in audio_urls if au):
                            continue
                        new_list.append(h)
                    save_json(cand_h, new_list)
            except Exception as ex:
                print(f"[History Delete] Error saving {cand_h}: {ex}")

    return {"ok": True, "id": del_id, "deleted_files": list(set(deleted_files))}


# --------------------------------------------------------------------- HTTP

def _detect_stem_role_label(name: str) -> tuple[str, str] | None:
    fn = name.lower()
    if "(vocals)" in fn or fn.endswith("vocals.flac") or fn.endswith("vocals.wav"):
        return "stem_vocals", "🎤 Vocals"
    if "(drums)" in fn or fn.endswith("drums.flac") or fn.endswith("drums.wav"):
        return "stem_drums", "🥁 Drums"
    if "(bass)" in fn or fn.endswith("bass.flac") or fn.endswith("bass.wav"):
        return "stem_bass", "🎸 Bass"
    if "(other)" in fn or "(rest)" in fn or fn.endswith("other.flac") or fn.endswith("other.wav"):
        return "stem_other", "🎹 Other"
    if "(instrumental)" in fn or fn.endswith("instrumental.flac") or fn.endswith("instrumental.wav"):
        return "stem_instrumental", "🎼 Instrumental"
    if "(original)" in fn or "(raw)" in fn:
        return "stem_raw", "📼 Take (Raw)"
    return None


def _clean_song_base(name: str) -> str:
    clean = re.sub(r"^render_[a-f0-9]+_", "", name.lower())
    clean = re.sub(r"^input_[a-f0-9]+_", "", clean)
    clean = re.sub(r"\.(flac|mp3|wav|ogg|m4a)$", "", clean)
    clean = re.sub(r"\s*\((vocals|drums|bass|other|rest|original|raw|instrumental)\)$", "", clean, flags=re.I).strip()
    return clean


_MINIMAX_REQUIRED_MODELS = (
    (
        "diffusion_models",
        "minimax_music3_dit_fp16.safetensors",
        "dit",
        4914197682,
        "https://huggingface.co/Comfy-Org/MiniMax-Music-3/resolve/9e364ccd290a401561091fb441ed19cd7de92550/diffusion_models/minimax_music3_dit_fp16.safetensors",
        "MiniMax Music 3 diffusion model (fp16)",
    ),
    (
        "text_encoders",
        "minimax_music3_text_encoder_pruned_int8_convrot.safetensors",
        "text_encoder",
        9196611886,
        "https://huggingface.co/Comfy-Org/MiniMax-Music-3/resolve/9e364ccd290a401561091fb441ed19cd7de92550/text_encoders/minimax_music3_text_encoder_pruned_int8_convrot.safetensors",
        "MiniMax Music 3 text encoder (pruned, int8)",
    ),
    (
        "vae",
        "minimax_music3_dav.safetensors",
        "dav",
        216696128,
        "https://huggingface.co/Comfy-Org/MiniMax-Music-3/resolve/9e364ccd290a401561091fb441ed19cd7de92550/vae/minimax_music3_dav.safetensors",
        "MiniMax Music 3 audio VAE",
    ),
)

MODEL_DOWNLOAD_STATE: dict[str, Any] = {
    "status": "idle",
    "model_id": "",
    "file": "",
    "dest_dir": "",
    "downloaded": 0,
    "total": 0,
    "percent": 0.0,
    "error": "",
}
_MODEL_DOWNLOAD_LOCK = threading.Lock()


def _resolve_comfy_model_dir(folder: str) -> str | None:
    """Resolve a writable local Windows path for a ComfyUI models subfolder."""
    clean_folder = os.path.basename(str(folder or "").strip())
    if not clean_folder:
        return None
    candidates: list[str] = []
    try:
        fp = client().folder_paths()
        raw_list = fp.get(clean_folder) or []
        # Prefer exact subfolder name match (e.g. diffusion_models over unet)
        ordered = sorted(raw_list, key=lambda p: 0 if os.path.basename(str(p).rstrip("/\\")) == clean_folder else 1)
        candidates.extend(str(p) for p in ordered)
    except Exception:
        pass
    cdir = config().get("comfy_dir")
    if cdir:
        candidates.append(os.path.join(cdir, "models", clean_folder))
    for cand in candidates:
        win_path = _to_local_windows_path(cand)
        if not win_path:
            continue
        if _is_dir_writable(win_path):
            return win_path
    for cand in candidates:
        win_path = _to_local_windows_path(cand)
        if win_path:
            try:
                os.makedirs(win_path, exist_ok=True)
                if _is_dir_writable(win_path):
                    return win_path
            except OSError:
                continue
    return None


def _check_minimax_models() -> tuple[bool, list[str], list[dict]]:
    """Checks ComfyUI model folders for required MiniMax Music 3 weights."""
    missing: list[str] = []
    entries: list[dict] = []
    for folder, default_file, token, size_bytes, url, role in _MINIMAX_REQUIRED_MODELS:
        files = [f.lower() for f in client().list_models(folder)]
        found = any("minimax_music3" in f and token in f for f in files)
        if not found:
            missing.append(default_file)
        entries.append({
            "id": f"minimax-music3-{token}",
            "file": default_file,
            "folder": folder,
            "url": url,
            "bytes": size_bytes,
            "role": role,
            "status": "installed" if found else "missing",
            "templates": ["minimax-song"],
        })
    return len(missing) == 0, missing, entries


class _MusicHandlerProxy:
    def __init__(self, http_handler, post_body: bytes | None = None):
        self._h = http_handler
        self._post_body = post_body

    @property
    def headers(self):
        return self._h.headers

    def send_response(self, code):
        self._h.send_response(code)

    def send_header(self, k, v):
        self._h.send_header(k, v)

    def end_headers(self):
        self._h.end_headers()

    @property
    def wfile(self):
        return self._h.wfile

    # helpers
    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        if self._post_body is not None:
            return json.loads(self._post_body.decode("utf-8"))
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        return json.loads(self._h.rfile.read(length).decode("utf-8"))

    def _fail(self, message: str, status=400):
        self._json({"error": message}, status)

    # routing
    def do_GET(self, path: str, parsed):
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if path == "/api/ping":
                STATE["last_ping"], STATE["had_ping"] = time.time(), True
                return self._json({"ok": True})
            if path == "/api/status":
                return self._json(self._status())
            if path == "/api/defaults":
                return self._json(workflow_defaults())
            if path == "/api/options":
                return self._json(brief_options())
            if path == "/api/templates":
                return self._json(_load_merged_templates())
            if path == "/api/last_settings":
                return self._json(load_json(LAST_SETTINGS_PATH, {}))
            if path == "/api/config":
                return self._json(config())
            if path == "/api/voice_models":
                models_dir = config().get("voice_models_dir")
                return self._json({
                    "available": voice_swap.get_applio_paths()["available"],
                    "models": voice_swap.list_voice_models(models_dir, lang=config().get("language", "en")),
                })
            if path == "/api/plenio/models":
                return self._json(self._plenio_models())
            if path == "/api/plenio/download_status":
                with _MODEL_DOWNLOAD_LOCK:
                    return self._json(dict(MODEL_DOWNLOAD_STATE))
            if path == "/api/plenio/presets":
                return self._json(self._plenio_presets())
            if path.startswith("/api/job/"):
                job = JOBS.get(path.rsplit("/", 1)[1])
                return self._json(public_job(job)) if job else self._fail("Unknown job", 404)
            if path == "/api/history":
                return self._json(self._get_history())
            if path == "/api/fonts":
                return self._json(get_fonts_payload())
            if path == "/api/last_saved":
                return self._json({"path": STATE.get("last_saved_path", ""), "ts": STATE.get("last_saved_ts", 0)})
            if path == "/api/font_file":
                return self._font_file(query)
            if path == "/api/view":
                return self._view(query)
            return self._static(path)
        except Exception as err:  # noqa: BLE001
            traceback.print_exc()
            self._fail(str(err), 500)

    def do_POST(self, path: str, parsed):
        try:
            if path == "/api/history/import":
                raw = self._post_body or b""
                if not raw or len(raw) > 500 * 1024 * 1024:
                    return self._fail("Invalid file size (max 500 MB)", 400)
                raw_name = self.headers.get("X-File-Name", "")
                try:
                    fname = urllib.parse.unquote(raw_name) if raw_name else "imported.flac"
                except Exception:
                    fname = "imported.flac"
                return self._json(import_song_to_history(fname, raw))

            if path == "/api/video/upload_bg":
                raw = self._post_body or b""
                if not raw or len(raw) > 500 * 1024 * 1024:
                    return self._fail("Invalid file size (max 500 MB)", 400)
                ext = self.headers.get("X-File-Ext", "mp4").strip(".").lower()
                if ext not in ("mp4", "webm", "mov", "mkv", "avi", "png", "jpg", "jpeg", "webp"):
                    ext = "mp4"
                bg_name = f"bg_{int(time.time())}_{uuid.uuid4().hex[:6]}.{ext}"
                bg_path = os.path.join(RENDERS_DIR, bg_name)
                with open(bg_path, "wb") as f_out:
                    f_out.write(raw)
                return self._json({
                    "ok": True,
                    "name": bg_name,
                    "url": f"/api/music/view?filename={urllib.parse.quote(bg_name)}&source=local",
                })

            body = self._body()
            if path == "/api/templates":
                cpath = _custom_templates_path()
                custom = load_json(cpath, {})
                if not isinstance(custom, dict):
                    custom = {}
                action = str(body.get("action") or "save").strip().lower()
                raw_name = str(body.get("name") or "").strip()
                if action == "delete":
                    if raw_name in custom:
                        del custom[raw_name]
                        save_json(cpath, custom)
                    return self._json({"ok": True, "templates": _load_merged_templates()})
                if not raw_name:
                    return self._fail("Template name required", 400)
                slug = re.sub(r"[^a-zA-Z0-9_/-]+", "-", raw_name).strip("-/")
                if not slug:
                    return self._fail("Invalid template name", 400)
                key = slug if "/" in slug else f"custom/{slug}"
                fields = body.get("fields")
                if not isinstance(fields, dict):
                    return self._fail("Invalid template fields", 400)
                custom[key] = {k: v for k, v in fields.items() if k != "template" and v is not None}
                save_json(cpath, custom)
                return self._json({"ok": True, "name": key, "templates": _load_merged_templates()})
            if path in ("/api/draft", "/api/render"):
                try:
                    save_json(LAST_SETTINGS_PATH, {
                        "brief": body.get("brief", {}),
                        "opts": body.get("options", {}),
                    })
                except Exception:
                    pass
            if path == "/api/draft":
                return self._json(public_job(start_draft(body)))
            if path == "/api/render":
                return self._json(public_job(start_render(body)))
            if path == "/api/song/new_take":
                return self._json(public_job(start_new_take(body)))
            if path == "/api/voice_swap":
                return self._json(public_job(start_voice_swap(body)))
            if path == "/api/plenio/v2/job":
                return self._json(public_job(start_plenio_v2_job(body)))
            if path == "/api/plenio/download":
                return self._json(self._start_plenio_download(body))
            if path == "/api/translate_srt":
                return self._json(self._translate_srt(body))
            if path == "/api/cancel":
                job = JOBS.get(body.get("id"))
                if job:
                    job["cancel"] = True
                try:
                    client().interrupt()
                except ComfyError:
                    pass
                return self._json({"ok": True})
            if path == "/api/last_settings":
                save_json(LAST_SETTINGS_PATH, body if isinstance(body, dict) else {})
                return self._json({"ok": True})
            if path == "/api/config":
                updates = {k: v for k, v in body.items() if k in DEFAULT_CONFIG}
                if "comfy_url" in updates:
                    raw_u = str(updates.get("comfy_url") or "").strip()
                    updates["comfy_url"] = _validate_http_url(raw_u, "comfy_url") if raw_u else ""
                if "comfy_start_command" in updates:
                    updates["comfy_start_command"] = _validate_launch_command(
                        str(updates.get("comfy_start_command") or "")
                    )
                config().update(updates)
                save_json(CONFIG_PATH, config())
                return self._json(config())
            if path == "/api/comfy/start":
                return self._json(self._start_comfy())
            if path == "/api/browse_start_cmd":
                return self._json(self._browse_start_cmd(body))
            if path == "/api/comfy/fix_transformers":
                return self._json(self._fix_comfy_transformers())
            if path == "/api/reveal_file" or path == "/api/open_file":
                fpath = str(body.get("path") or "").strip()
                studio_cfg = _GET_STUDIO_CONFIG() if _GET_STUDIO_CONFIG else {}
                allowed_dirs = [
                    d for d in (
                        RENDERS_DIR,
                        DATA_DIR,
                        os.path.join(APP_DIR, "data"),
                        str(studio_cfg.get("output_dir") or "").strip(),
                        str(studio_cfg.get("music_output_dir") or "").strip(),
                        os.path.expandvars(r"%LOCALAPPDATA%\Programs\tA-MusicMaker\data\renders"),
                    )
                    if d
                ]
                if not fpath or not any(_is_path_within(base, fpath) for base in allowed_dirs):
                    return self._json({"ok": False, "error": _tr("Access denied (outside allowed folders)", "Zugriff verweigert (außerhalb erlaubter Ordner)")}, status=403)
                norm_fpath = os.path.realpath(os.path.normpath(fpath))
                if path == "/api/reveal_file":
                    if not os.path.exists(norm_fpath):
                        return self._json({"ok": False, "error": _tr("File not found", "Datei nicht gefunden")})
                    subprocess.Popen(["explorer", "/select,", norm_fpath])
                    return self._json({"ok": True})
                if not os.path.isfile(norm_fpath):
                    return self._json({"ok": False, "error": _tr("File not found", "Datei nicht gefunden")})
                blocked_exts = {".exe", ".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".msi", ".scr", ".com", ".pif"}
                if os.path.splitext(norm_fpath)[1].lower() in blocked_exts:
                    return self._json({"ok": False, "error": _tr("Executable file type not allowed", "Ausführbarer Dateityp nicht erlaubt")}, status=403)
                os.startfile(norm_fpath)  # type: ignore[attr-defined]
                return self._json({"ok": True})
            if path == "/api/plenio_player/launch":
                return self._json(self._launch_plenio_player())
            if path == "/api/video/render":
                try:
                    a_start = float(body.get("audio_start") or 0.0)
                except (ValueError, TypeError):
                    a_start = 0.0
                try:
                    a_dur = float(body.get("audio_duration") or 0.0)
                except (ValueError, TypeError):
                    a_dur = 0.0
                return self._json(render_video_ffmpeg(
                    body.get("audio_url") or "",
                    title=body.get("title") or "Song",
                    aspect=body.get("aspect") or "16:9",
                    cover_url=body.get("cover_url"),
                    srt_url=body.get("srt_url"),
                    style=body.get("style") or "retro",
                    bg_video_url=body.get("bg_video_url"),
                    duration_mode=body.get("duration_mode") or "audio",
                    subtitle_font=body.get("subtitle_font") or "Impact",
                    include_subtitles=bool(body.get("include_subtitles", True)),
                    subtitle_offset=float(body.get("subtitle_offset", 0.0) or 0.0),
                    subtitle_speed=float(body.get("subtitle_speed", 1.0) or 1.0),
                    audio_start=a_start,
                    audio_duration=a_dur if a_dur > 0.001 else None,
                ))
            if path == "/api/history/delete":
                del_id = body.get("id")
                return self._json(delete_history_item(del_id))
            self._fail("Unknown endpoint", 404)
        except (ConversionError, ComfyError, KeyError, ValueError, OSError) as err:
            self._fail(str(err), 400)
        except Exception as err:  # noqa: BLE001
            traceback.print_exc()
            self._fail(str(err), 500)

    # handlers
    def _plenio_models(self) -> dict:
        if not client().is_alive():
            return {"supported": False, "reason": "offline", "models": []}
        res = client().plenio_models()
        if isinstance(res, dict) and isinstance(res.get("models"), list):
            models = list(res["models"])
            if client().plenio_v2_info():
                _, _, mm_entries = _check_minimax_models()
                existing_files = {str(m.get("file") or "").lower() for m in models}
                for entry in mm_entries:
                    if entry["file"].lower() not in existing_files:
                        models.append(entry)
            mb_files = [f.lower() for f in client().list_models("diffusion_models")]
            mb_found = any("melband" in f and "roformer" in f for f in mb_files)
            if "melbandroformer_fp16.safetensors" not in existing_files:
                models.append({
                    "id": "melband-roformer-vocals",
                    "file": "MelBandRoformer_fp16.safetensors",
                    "folder": "diffusion_models",
                    "url": "https://huggingface.co/Kijai/MelBandRoFormer_comfy/resolve/main/MelBandRoformer_fp16.safetensors",
                    "bytes": 456479072,
                    "role": "melband-roformer-vocals",
                    "status": "installed" if mb_found else "missing",
                    "templates": ["enhance-master"],
                })
            return {
                "supported": True,
                "models": models,
                "yue2_depth_warnings": _scan_yue2_checkpoint_depths(),
            }
        return {"supported": False, "reason": "unsupported", "models": []}

    def _start_plenio_download(self, body: dict) -> dict:
        model_id = str(body.get("id") or "").strip()
        catalog = self._plenio_models().get("models") or []
        target = next((m for m in catalog if m.get("id") == model_id or m.get("file") == model_id), None)
        if not target:
            raise ValueError(_tr(f"Unknown model: {model_id}", f"Unbekanntes Modell: {model_id}"))
        raw_url = str(target.get("url") or "").strip()
        if not raw_url.startswith("https://huggingface.co/"):
            raise ValueError(_tr("Model has no valid Hugging Face download URL.", "Modell hat keine gültige Hugging-Face-URL."))
        url = _rewrite_hf_endpoint(raw_url)
        folder = str(target.get("folder") or "").strip()
        fname = os.path.basename(str(target.get("file") or ""))
        if not fname:
            raise ValueError(_tr("Invalid model filename.", "Ungültiger Model-Dateiname."))
        dest_dir = _resolve_comfy_model_dir(folder)
        if not dest_dir:
            raise OSError(_tr(
                f"ComfyUI may not write into models/{folder} (no writable local folder found). Grant write access or place {fname} manually.",
                f"ComfyUI darf nicht in models/{folder} schreiben (kein beschreibbarer lokaler Ordner gefunden). Schreibrechte erteilen oder {fname} manuell ablegen.",
            ))

        with _MODEL_DOWNLOAD_LOCK:
            if MODEL_DOWNLOAD_STATE.get("status") == "downloading":
                raise ValueError(_tr("Another model download is already in progress.", "Es läuft bereits ein Modell-Download."))
            MODEL_DOWNLOAD_STATE.update({
                "status": "downloading",
                "model_id": target.get("id") or fname,
                "file": fname,
                "dest_dir": dest_dir,
                "downloaded": 0,
                "total": int(target.get("bytes") or 0),
                "percent": 0.0,
                "error": "",
            })

        def worker():
            part_path = os.path.join(dest_dir, fname + ".part")
            final_path = os.path.join(dest_dir, fname)
            try:
                req_dl = urllib.request.Request(url, headers={"User-Agent": "tA-Studio-Cockpit/1.0"})
                with urllib.request.urlopen(req_dl, timeout=60) as resp:
                    total = int(resp.headers.get("Content-Length") or target.get("bytes") or 0)
                    downloaded = 0
                    with _MODEL_DOWNLOAD_LOCK:
                        MODEL_DOWNLOAD_STATE["total"] = total
                    with open(part_path, "wb") as out_f:
                        while True:
                            chunk = resp.read(1024 * 1024)
                            if not chunk:
                                break
                            out_f.write(chunk)
                            downloaded += len(chunk)
                            pct = (downloaded / total * 100.0) if total > 0 else 0.0
                            with _MODEL_DOWNLOAD_LOCK:
                                MODEL_DOWNLOAD_STATE["downloaded"] = downloaded
                                MODEL_DOWNLOAD_STATE["percent"] = round(pct, 1)
                os.replace(part_path, final_path)
                with _MODEL_DOWNLOAD_LOCK:
                    MODEL_DOWNLOAD_STATE["status"] = "done"
                    MODEL_DOWNLOAD_STATE["percent"] = 100.0
            except Exception as err:  # noqa: BLE001
                try:
                    if os.path.exists(part_path):
                        os.remove(part_path)
                except OSError:
                    pass
                with _MODEL_DOWNLOAD_LOCK:
                    MODEL_DOWNLOAD_STATE["status"] = "error"
                    MODEL_DOWNLOAD_STATE["error"] = str(err)

        threading.Thread(target=worker, daemon=True).start()
        with _MODEL_DOWNLOAD_LOCK:
            return dict(MODEL_DOWNLOAD_STATE)

    def _plenio_presets(self) -> dict:
        builtin = [
            {"id": "sketch", "name": "Quick sketch", "text": "About 1:00, no cover art - fastest way to hear an idea",
             "fields": {"finish.hq_mastering": False, "finish.cover_art": False, "lyrics_fidelity": "standard", "length": "very short (about 1:00)"}},
            {"id": "party", "name": "Party - fast", "text": "About 1:30 with cover art, ready in a few minutes",
             "fields": {"finish.hq_mastering": False, "finish.cover_art": True, "lyrics_fidelity": "standard", "length": "short (about 1:30)"}},
            {"id": "full", "name": "Full song", "text": "About 3:00, HQ mastering, cover art, better of two takes",
             "fields": {"finish.hq_mastering": True, "finish.cover_art": True, "lyrics_fidelity": "high - best of 2 takes", "length": "standard (about 3:00)"}},
            {"id": "best", "name": "Best quality", "text": "HQ mastering, cover art, best of three takes - takes longest",
             "fields": {"finish.hq_mastering": True, "finish.cover_art": True, "lyrics_fidelity": "highest - best of 3 takes"}},
            {"id": "instrumental", "name": "Instrumental", "text": "No singing - for background, video or game",
             "fields": {"finish.cover_art": True, "vocals": "instrumental"}},
        ]
        if client().is_alive():
            live = client().plenio_presets()
            if live:
                return {"source": "plenio", "presets": live}
        return {"source": "builtin", "presets": builtin}

    def _status(self) -> dict:
        alive = client().is_alive()
        wf_ok = os.path.exists(workflow_path())
        plenio_api = False
        plenio_api_v2 = False
        plenio_ver = None
        minimax_ready = False
        minimax_missing: list[str] = []
        ace_ready = False
        ace_missing: list[str] = []
        if alive:
            ace_ready, ace_missing = _check_ace_flash_model()
            try:
                p_info = client().plenio_info()
                if isinstance(p_info, dict):
                    plenio_api = True
                    plenio_ver = p_info.get("plenio")
                    if plenio_ver and str(plenio_ver).startswith("2."):
                        v2_info = client().plenio_v2_info()
                        if isinstance(v2_info, dict):
                            plenio_api_v2 = True
                            has_mm = any(
                                isinstance(t, dict) and t.get("id") == "minimax-song"
                                for t in (v2_info.get("templates") or [])
                            )
                            if has_mm:
                                minimax_ready, minimax_missing, _ = _check_minimax_models()
            except Exception:
                plenio_api = bool(client().has_plenio_api())
        info = {"version": APP_VERSION, "comfy": alive, "workflow": wf_ok, "workflow_path": workflow_path(), "comfy_url": config()["comfy_url"],
                "can_start": bool(config().get("comfy_start_command")), "plenio_player": bool(find_plenio_player_bat()),
                "plenio_api": plenio_api, "plenio_api_v2": plenio_api_v2, "plenio_version": plenio_ver,
                "minimax_ready": minimax_ready, "minimax_missing": minimax_missing,
                "ace_ready": ace_ready, "ace_missing": ace_missing,
                "yue2_checkpoint": _resolved_yue2_checkpoint() if alive else None,
                "ffmpeg": bool(shutil.which("ffmpeg"))}
        if alive:
            try:
                dev = client().system_stats().get("devices", [{}])[0]
                info["gpu"] = dev.get("name")
                info["vram_free"] = dev.get("vram_free")
                info["vram_total"] = dev.get("vram_total")
            except (ComfyError, IndexError):
                pass
        return info

    def _get_history(self) -> list:
        items = load_json(HISTORY_PATH, [])
        if not isinstance(items, list):
            items = []
        changed = False

        # 1. Scan active renders directory files (top-level and 1-level song subfolders)
        renders_files = []
        all_local_files_map = {}
        by_basename_map = {}
        custom_music_dir = _get_custom_music_output_dir()
        candidate_renders_dirs = [
            RENDERS_DIR,
            *( [custom_music_dir] if custom_music_dir else [] ),
            os.path.join(APP_DIR, "data", "renders"),
            os.path.join(APP_DIR, "media"),
            os.path.join(os.path.dirname(APP_DIR), "media"),
            os.path.join(APP_DIR, "dist", "data", "renders"),
            os.path.join(os.path.dirname(APP_DIR), "dist", "data", "renders"),
        ]
        for r_dir in candidate_renders_dirs:
            if not os.path.isdir(r_dir):
                continue
            for rf in os.listdir(r_dir):
                full_p = os.path.join(r_dir, rf)
                if os.path.isfile(full_p):
                    if rf not in all_local_files_map:
                        all_local_files_map[rf] = full_p
                        renders_files.append(rf)
                        by_basename_map.setdefault(rf, []).append(rf)
                elif os.path.isdir(full_p) and rf != "uvr_stems":
                    try:
                        for sub_f in os.listdir(full_p):
                            sub_p = os.path.join(full_p, sub_f)
                            if os.path.isfile(sub_p):
                                rel_key = f"{rf}/{sub_f}"
                                if rel_key not in all_local_files_map:
                                    all_local_files_map[rel_key] = sub_p
                                    renders_files.append(rel_key)
                                    by_basename_map.setdefault(sub_f, []).append(rel_key)
                    except OSError:
                        pass

        # 2. Filter out orphaned items whose audio file no longer exists on disk
        valid_items = []
        for h in items:
            media = h.get("media") or []
            audio_items = [m for m in media if m.get("kind") == "audio"]
            if not audio_items:
                changed = True
                continue

            has_existing_audio = False
            for m in audio_items:
                m_name = m.get("name") or ""
                clean_m = re.sub(r"^\[.*?\]\s*", "", m_name)
                m_sub = _safe_rel_subpath(m.get("subfolder") or "")
                if not m_sub and "subfolder=" in (m.get("url") or ""):
                    m_qs = urllib.parse.parse_qs(urllib.parse.urlparse(m.get("url") or "").query)
                    if m_qs.get("source") == ["local"]:
                        m_sub = _safe_rel_subpath((m_qs.get("subfolder") or [""])[0])
                matched_rf = None
                if m_sub and f"{m_sub}/{m_name}" in all_local_files_map:
                    matched_rf = f"{m_sub}/{m_name}"
                elif m_sub and f"{m_sub}/{clean_m}" in all_local_files_map:
                    matched_rf = f"{m_sub}/{clean_m}"
                elif m_name in all_local_files_map:
                    matched_rf = m_name
                elif clean_m in all_local_files_map:
                    matched_rf = clean_m
                elif m_name in by_basename_map:
                    matched_rf = by_basename_map[m_name][0]
                elif clean_m in by_basename_map:
                    matched_rf = by_basename_map[clean_m][0]
                else:
                    for rf in renders_files:
                        bf = os.path.basename(rf)
                        if bf.endswith(clean_m) or clean_m in bf:
                            matched_rf = rf
                            break
                if matched_rf:
                    has_existing_audio = True
                    rel_sub = os.path.dirname(matched_rf).replace("\\", "/")
                    loc_url = _build_local_view_url(os.path.basename(matched_rf), subfolder=rel_sub)
                    if m.get("url") != loc_url and "source=local" not in (m.get("url") or ""):
                        m["url"] = loc_url
                        if rel_sub:
                            m["subfolder"] = rel_sub
                        changed = True

            if has_existing_audio:
                valid_items.append(h)
            else:
                changed = True

        items = valid_items

        # 3. Update existing items' subtitle URLs to point to local files if present
        for h in items:
            media = h.get("media") or []
            has_sub = any(m.get("kind") == "subtitle" for m in media)
            # Deduplicate subtitles if any
            sub_roles = {}
            cleaned_media = []
            for m in media:
                if m.get("kind") == "subtitle":
                    r = m.get("role") or "orig"
                    if r not in sub_roles:
                        sub_roles[r] = m
                        cleaned_media.append(m)
                    else:
                        changed = True
                else:
                    cleaned_media.append(m)
            media = cleaned_media
            h["media"] = media
            if not has_sub:
                audio_items = [m for m in media if m.get("kind") == "audio"]
                if audio_items:
                    a_name = audio_items[0].get("name", "")
                    title = h.get("title", "")
                    clean_t = re.sub(r'[\s_]+', '.*', re.escape(title[:25])) if title else ""
                    matched_srts = {}
                    for rf in renders_files:
                        if not rf.lower().endswith(".srt"):
                            continue
                        if (clean_t and re.search(clean_t, rf, re.IGNORECASE)) or (a_name and (rf in a_name or a_name in rf or os.path.splitext(a_name)[0] in rf)):
                            if rf.endswith(".bilingual-en.srt"):
                                matched_srts["bilingual"] = rf
                            elif rf.endswith(".en.srt"):
                                matched_srts["en"] = rf
                            elif "(sung)" in rf.lower() or rf.endswith(".sung.srt"):
                                matched_srts["sung"] = rf
                            elif rf.endswith(".srt"):
                                matched_srts["orig"] = rf

                    if matched_srts:
                        for role, label, key in (
                            ("sung", "🎤 Wie gesungen (.srt)", "sung"),
                            ("en", "🇬🇧 English (.srt)", "en"),
                            ("bilingual", "🇩🇪+🇬🇧 Bilingual (.srt)", "bilingual"),
                            ("orig", "🇩🇪 Original (.srt)", "orig"),
                        ):
                            rf = matched_srts.get(key)
                            if rf:
                                s_sub = os.path.dirname(rf).replace("\\", "/")
                                s_bn = os.path.basename(rf)
                                s_item = {
                                    "node": "srt",
                                    "kind": "subtitle",
                                    "role": role,
                                    "label": label,
                                    "name": s_bn,
                                    "url": _build_local_view_url(s_bn, subfolder=s_sub, download=True),
                                    "temp": False,
                                }
                                if s_sub:
                                    s_item["subfolder"] = s_sub
                                media.append(s_item)
                                changed = True
                        h["media"] = media

            # Attach any existing stems for this song from all_local_files_map
            audio_items = [m for m in (h.get("media") or []) if m.get("kind") == "audio"]
            if audio_items:
                root_base = _clean_song_base(audio_items[0].get("name", ""))
                existing_names = {m.get("name", "").lower() for m in audio_items}
                for rf in renders_files:
                    if not rf.lower().endswith(tuple(AUDIO_EXT)):
                        continue
                    s_bn = os.path.basename(rf)
                    if s_bn.lower() in existing_names or rf.lower() in existing_names:
                        continue
                    if _clean_song_base(s_bn) == root_base:
                        stem_info = _detect_stem_role_label(s_bn)
                        if stem_info:
                            role, label = stem_info
                            s_sub = os.path.dirname(rf).replace("\\", "/")
                            st_item = {
                                "node": "audio",
                                "kind": "audio",
                                "role": role,
                                "label": label,
                                "name": s_bn,
                                "url": _build_local_view_url(s_bn, subfolder=s_sub),
                                "temp": False,
                            }
                            if s_sub:
                                st_item["subfolder"] = s_sub
                            h.setdefault("media", []).append(st_item)
                            existing_names.add(s_bn.lower())
                            changed = True

        # 4. Auto-recover any uncataloged FLAC files from renders directory
        known_audio_names = set()
        for h in items:
            for m in (h.get("media") or []):
                if m.get("kind") == "audio":
                    known_audio_names.add(m.get("name", "").lower())
                    u = m.get("url", "")
                    if "filename=" in u:
                        fn = urllib.parse.parse_qs(urllib.parse.urlparse(u).query).get("filename", [""])[0]
                        known_audio_names.add(fn.lower())

        for rf, flac_full in list(all_local_files_map.items()):
            if rf.lower().endswith(".flac") and not rf.lower().startswith("temp_vid_"):
                rf_lower = rf.lower()
                clean_rf = re.sub(r"^render_[a-f0-9]+_", "", rf_lower)
                clean_rf = re.sub(r"^input_[a-f0-9]+_", "", clean_rf)
                song_base = re.sub(r"\.flac$", "", clean_rf)
                stem_base = _clean_song_base(clean_rf)
                stem_info = _detect_stem_role_label(clean_rf)

                # If this file is a stem of an existing song item, attach it rather than creating a duplicate card
                if stem_info:
                    parent_item = None
                    for existing_h in items:
                        for existing_m in (existing_h.get("media") or []):
                            if existing_m.get("kind") == "audio":
                                if _clean_song_base(existing_m.get("name", "")) == stem_base:
                                    parent_item = existing_h
                                    break
                        if parent_item:
                            break
                    if parent_item:
                        existing_names = {m.get("name", "").lower() for m in (parent_item.get("media") or [])}
                        if rf_lower not in existing_names:
                            role, label = stem_info
                            parent_item.setdefault("media", []).append({
                                "node": "audio",
                                "kind": "audio",
                                "role": role,
                                "label": label,
                                "name": rf,
                                "url": f"/api/music/view?filename={urllib.parse.quote(rf)}&source=local",
                                "temp": False,
                            })
                            changed = True
                        known_audio_names.add(rf_lower)
                        continue

                if rf_lower not in known_audio_names and clean_rf not in known_audio_names:
                    try:
                        rec = srt_translate.extract_plenio_record_from_flac(flac_full)
                    except Exception:
                        rec = None
                    docs = (rec.get("documents") or {}) if rec else {}
                    title = (rec.get("title") or (rec.get("audio", {}).get("tags", {}).get("title") if rec else "")) if rec else ""
                    if not title:
                        title = os.path.splitext(clean_rf)[0]
                        title = re.sub(r"^\d{4}-\d{2}-\d{2}\s*", "", title)
                    lyrics = (docs.get("lyrics") or {}).get("text") or ""
                    style_text = (docs.get("style") or {}).get("text") or ""
                    art_text = (docs.get("artwork_prompt") or {}).get("text") or ""
                    flac_mtime = int(os.path.getmtime(flac_full))
                    flac_media = [{
                        "node": "audio",
                        "kind": "audio",
                        "name": rf,
                        "url": f"/api/music/view?filename={urllib.parse.quote(rf)}&source=local",
                        "temp": False,
                    }]
                    for srf in renders_files:
                        if srf.lower().endswith(".srt") and song_base in srf.lower():
                            role = "bilingual" if ".bilingual-en" in srf else ("en" if ".en" in srf else ("sung" if "(sung)" in srf.lower() or srf.endswith(".sung.srt") else "orig"))
                            flac_media.append({
                                "node": "srt",
                                "kind": "subtitle",
                                "role": role,
                                "label": "🇬🇧 English (.srt)" if role == "en" else ("🇩🇪+🇬🇧 Bilingual (.srt)" if role == "bilingual" else ("🎤 Wie gesungen (.srt)" if role == "sung" else "🇩🇪 Original (.srt)")),
                                "name": srf,
                                "url": f"/api/music/view?filename={urllib.parse.quote(srf)}&source=local&download=1",
                                "temp": False,
                            })
                    items.append({
                        "id": uuid.uuid4().hex[:10],
                        "ts": flac_mtime,
                        "title": title or "Song",
                        "brief": None,
                        "sheet": {
                            "title": title,
                            "style": style_text,
                            "lyrics": lyrics,
                            "artwork_prompt": art_text,
                        },
                        "options": {},
                        "media": flac_media,
                        "texts": [],
                        "auto": False,
                    })
                    known_audio_names.add(rf_lower)
                    changed = True

        items.sort(key=lambda x: x.get("ts", 0), reverse=True)
        if changed:
            try:
                save_json(HISTORY_PATH, items)
            except Exception:
                pass
        return items

    @staticmethod
    def _get_wt_wsl_profile() -> str | None:
        """Finds the WSL Ubuntu profile name configured in Windows Terminal settings."""
        try:
            local_app_data = os.environ.get("LOCALAPPDATA", "")
            settings_path = os.path.join(
                local_app_data, "Packages", "Microsoft.WindowsTerminal_8wekyb3d8bbwe", "LocalState", "settings.json"
            )
            if os.path.isfile(settings_path):
                with open(settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                profiles = data.get("profiles", {}).get("list", [])
                for p in profiles:
                    if p.get("source") == "Microsoft.WSL" and "26.04" in p.get("name", ""):
                        return p.get("name")
                for p in profiles:
                    if p.get("source") == "Microsoft.WSL":
                        return p.get("name")
                for p in profiles:
                    if "ubuntu" in p.get("name", "").lower():
                        return p.get("name")
        except Exception:
            pass
        return None

    def _start_comfy(self) -> dict:
        cmd = _validate_launch_command(config().get("comfy_start_command") or "")
        if not cmd:
            raise ValueError(_tr(
                "No start command configured for ComfyUI in settings.",
                "In den Einstellungen ist kein Startbefehl für ComfyUI hinterlegt.",
            ))
        cwd = (config().get("comfy_dir") or "").strip() or None
        if cwd and not os.path.isdir(cwd):
            cwd = None

        wt_used = False
        is_wsl = cmd.startswith("wsl") or "~/" in cmd or ".sh" in cmd
        wsl_argv: list[str] = []
        if is_wsl:
            clean_subcmd = cmd
            if clean_subcmd.startswith("wsl"):
                clean_subcmd = clean_subcmd[3:].strip()
            if clean_subcmd.startswith("bash"):
                clean_subcmd = clean_subcmd[4:].strip()
            if not clean_subcmd:
                raise ValueError(_tr(
                    "Incomplete WSL start command. Please provide the script path.",
                    "Unvollständiger WSL-Start-Befehl. Bitte Skriptpfad angeben.",
                ))
            _validate_launch_command(clean_subcmd)
            wsl_argv = ["wsl", "--cd", "~", "bash", "-l", "-c", clean_subcmd]

        if sys.platform == "win32":
            wt_exe = shutil.which("wt") or shutil.which("wt.exe")
            if not wt_exe:
                local_app_data = os.environ.get("LOCALAPPDATA", "")
                cand = os.path.join(local_app_data, "Microsoft", "WindowsApps", "wt.exe")
                if os.path.isfile(cand):
                    wt_exe = cand

            if wt_exe:
                wt_used = True
                profile = self._get_wt_wsl_profile() if is_wsl else None
                if is_wsl:
                    argv = [wt_exe, "-w", "0", "new-tab"]
                    if profile:
                        argv.extend(["-p", profile])
                    argv.extend(["--title", "ComfyUI (WSL)"])
                    argv.extend(wsl_argv)
                else:
                    unquoted = cmd.strip().strip('"')
                    if unquoted.lower().endswith((".bat", ".cmd")):
                        argv = [wt_exe, "-w", "0", "new-tab", "--title", "ComfyUI", "cmd.exe", "/k", unquoted]
                    else:
                        parts = [p.strip('"') for p in shlex.split(cmd, posix=False) if p.strip('"')]
                        if not parts:
                            raise ValueError(_tr("Invalid start command.", "Ungültiger Startbefehl."))
                        argv = [wt_exe, "-w", "0", "new-tab", "--title", "ComfyUI", *parts]
                subprocess.Popen(argv, cwd=cwd)
            else:
                flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
                if is_wsl:
                    subprocess.Popen(wsl_argv, cwd=cwd, creationflags=flags)
                else:
                    unquoted = cmd.strip().strip('"')
                    if unquoted.lower().endswith((".bat", ".cmd")):
                        subprocess.Popen(["cmd.exe", "/k", unquoted], cwd=cwd, creationflags=flags)
                    elif os.path.isfile(unquoted):
                        subprocess.Popen([unquoted], cwd=cwd, creationflags=flags)
                    else:
                        parts = [p.strip('"') for p in shlex.split(cmd, posix=False) if p.strip('"')]
                        if not parts:
                            raise ValueError(_tr("Invalid start command.", "Ungültiger Startbefehl."))
                        subprocess.Popen(["cmd.exe", "/k", *parts], cwd=cwd, creationflags=flags)
        else:
            parts = shlex.split(cmd, posix=True)
            if not parts:
                raise ValueError(_tr("Invalid start command.", "Ungültiger Startbefehl."))
            subprocess.Popen(parts, cwd=cwd)

        return {"started": True, "status": "launched", "terminal": "wt" if wt_used else "classic"}

    def _browse_start_cmd(self, body: dict | None = None) -> dict:
        initial_dir = ""
        if isinstance(body, dict):
            cand = str(body.get("initial_dir") or "").strip()
            if cand:
                if os.path.isfile(cand):
                    initial_dir = os.path.dirname(cand)
                elif os.path.isdir(cand):
                    initial_dir = cand
        if not initial_dir:
            cdir = (config().get("comfy_dir") or "").strip()
            if cdir and os.path.isdir(cdir):
                initial_dir = cdir

        # 1. Try pywebview native file dialog when running as desktop app
        try:
            import webview  # type: ignore
            if getattr(webview, "windows", None):
                res = webview.windows[0].create_file_dialog(
                    webview.OPEN_DIALOG,
                    directory=initial_dir or "",
                    allow_multiple=False,
                    file_types=(
                        "ComfyUI Start Scripts (*.bat;*.cmd;*.exe;*.sh)",
                        "All files (*.*)",
                    ),
                )
                if res and len(res) > 0:
                    return {"path": str(res[0])}
                return {"path": ""}
        except Exception:
            pass

        # 2. Fallback on Windows (browser mode): PowerShell WinForms OpenFileDialog
        if sys.platform == "win32":
            env = os.environ.copy()
            env["TA_INIT_DIR"] = initial_dir if (initial_dir and os.path.isdir(initial_dir)) else ""
            ps_script = (
                "Add-Type -AssemblyName System.Windows.Forms; "
                "$d = New-Object System.Windows.Forms.OpenFileDialog; "
                f"$d.Title = '{_tr('Select ComfyUI start script', 'ComfyUI Start-Skript auswählen')}'; "
                f"$d.Filter = '{_tr('Start scripts (*.bat;*.cmd;*.exe;*.sh)|*.bat;*.cmd;*.exe;*.sh|All files (*.*)|*.*', 'Start-Skripte (*.bat;*.cmd;*.exe;*.sh)|*.bat;*.cmd;*.exe;*.sh|Alle Dateien (*.*)|*.*')}'; "
                "if ($env:TA_INIT_DIR -and (Test-Path -LiteralPath $env:TA_INIT_DIR)) { $d.InitialDirectory = $env:TA_INIT_DIR; } "
                "if ($d.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $d.FileName }"
            )
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-STA", "-Command", ps_script],
                capture_output=True,
                text=True,
                env=env,
                creationflags=flags,
            )
            selected = (proc.stdout or "").strip()
            return {"path": selected}

        return {"path": ""}

    def _find_comfy_python(self) -> str | None:
        cdir = (config().get("comfy_dir") or "").strip()
        if not cdir:
            return None
        win_cdir = _to_local_windows_path(cdir)
        roots = [win_cdir, os.path.dirname(win_cdir)]
        rels = [
            os.path.join("python_embeded", "python.exe"),
            os.path.join("venv", "Scripts", "python.exe"),
            os.path.join(".venv", "Scripts", "python.exe"),
            os.path.join("python_embeded", "bin", "python3"),
            os.path.join("venv", "bin", "python3"),
        ]
        for root in roots:
            if not root:
                continue
            for rel in rels:
                cand = os.path.join(root, rel)
                if os.path.isfile(cand):
                    return cand
        return None

    def _fix_comfy_transformers(self) -> dict:
        py_exe = self._find_comfy_python()
        if not py_exe:
            return {
                "ok": False,
                "error": _tr(
                    "ComfyUI Python not found. Please set the ComfyUI folder in Settings first.",
                    "ComfyUI-Python wurde nicht gefunden. Bitte zuerst den ComfyUI-Ordner in den Einstellungen angeben.",
                ),
            }
        try:
            proc = subprocess.run(
                [py_exe, "-m", "pip", "install", "-U", "transformers"],
                capture_output=True,
                text=True,
                timeout=300,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception as ex:  # noqa: BLE001
            return {"ok": False, "error": str(ex)}
        if proc.returncode != 0:
            err_tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-3:]
            return {"ok": False, "error": "\n".join(err_tail) or f"pip exited with {proc.returncode}"}
        return {
            "ok": True,
            "message": _tr(
                "transformers updated! Please restart ComfyUI once if it is currently running.",
                "transformers wurde aktualisiert! Bitte ComfyUI einmal kurz neu starten, falls es gerade läuft.",
            ),
        }

    def _launch_plenio_player(self) -> dict:
        bat = find_plenio_player_bat()
        if not bat:
            raise ValueError(_tr("Plenio Player was not found.", "Plenio Player.bat wurde nicht gefunden."))
        cwd = os.path.dirname(bat)
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        comspec = os.environ.get("ComSpec") or "cmd.exe"
        subprocess.Popen([comspec, "/c", bat, "--port", "8766"], cwd=cwd, shell=False, creationflags=flags)
        return {"started": True, "port": 8766}

    def _translate_srt(self, body: dict) -> dict:
        audio_url = body.get("audio_url") or ""
        target_lang = body.get("target_lang")
        fallback_lyrics = None
        history = load_json(HISTORY_PATH, [])
        for h in history:
            media = h.get("media") or []
            if any(m.get("url") == audio_url for m in media):
                fallback_lyrics = (h.get("sheet") or {}).get("lyrics")
                break
        if not target_lang or target_lang == "auto":
            target_lang = srt_translate.get_auto_translation_target(fallback_lyrics or "")
        items = build_subtitles_for_audio(audio_url, target_lang=target_lang, fallback_lyrics=fallback_lyrics)
        if not items:
            raise ValueError(_tr(
                "No subtitles (.srt) found for this song.",
                "Für diesen Song wurden keine Untertitel (.srt) gefunden.",
            ))
        # Also attach to matching history entry if present
        history = load_json(HISTORY_PATH, [])
        changed = False
        for h in history:
            media = h.get("media") or []
            if any(m.get("url") == audio_url for m in media):
                kept = [m for m in media if m.get("kind") != "subtitle"]
                h["media"] = kept + items
                changed = True
        if changed:
            save_json(HISTORY_PATH, history[:200])
        return {"subtitles": items}

    def _font_file(self, query):
        name = query.get("name", [""])[0]
        if not name:
            return self._fail("Font name required", 400)
        fonts = get_windows_fonts()
        font_path = fonts.get(name)
        if not font_path or not os.path.isfile(font_path):
            return self._fail(f"Font file for '{name}' not found", 404)
        try:
            with open(font_path, "rb") as fh:
                data = fh.read()
            ext = os.path.splitext(font_path)[1].lower()
            if ext == ".ttf":
                ctype = "font/ttf"
            elif ext == ".otf":
                ctype = "font/otf"
            elif ext == ".woff2":
                ctype = "font/woff2"
            elif ext == ".woff":
                ctype = "font/woff"
            else:
                ctype = "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            if hasattr(self._h, "_send_cors_origin_header"):
                self._h._send_cors_origin_header()
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(data)
        except OSError as ex:
            return self._fail(str(ex), 500)

    def _stream_local_file(self, full: str, fname: str, query: dict):
        file_size = os.path.getsize(full)
        if fname.lower().endswith(".srt"):
            ctype = "text/plain; charset=utf-8"
        else:
            ctype = mimetypes.guess_type(fname)[0] or "audio/flac"

        range_header = self.headers.get("Range")
        start = 0
        end = file_size - 1
        status = 200

        if range_header and range_header.startswith("bytes="):
            ranges = range_header[6:].split("-")
            try:
                if not ranges[0] and len(ranges) > 1 and ranges[1]:
                    suffix_len = int(ranges[1])
                    if suffix_len > 0:
                        start = max(0, file_size - suffix_len)
                        end = file_size - 1
                    else:
                        start = file_size
                else:
                    if ranges[0]:
                        start = int(ranges[0])
                    if len(ranges) > 1 and ranges[1]:
                        end = int(ranges[1])
                    end = min(end, file_size - 1)
                if 0 <= start <= end and start < file_size:
                    status = 206
                else:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{file_size}")
                    self.end_headers()
                    return
            except ValueError:
                pass

        content_length = end - start + 1
        with open(full, "rb") as fh:
            fh.seek(start)
            data = fh.read(content_length)

        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(content_length))
        self.send_header("Accept-Ranges", "bytes")
        if hasattr(self._h, "_send_cors_origin_header"):
            self._h._send_cors_origin_header()
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
        if query.get("download") == ["1"] or query.get("dl") == ["1"]:
            safe_ascii = re.sub(r'[^a-zA-Z0-9_.-]', '_', fname)
            safe_disp = urllib.parse.quote(fname)
            self.send_header("Content-Disposition", f'attachment; filename="{safe_ascii}"; filename*=UTF-8\'\'{safe_disp}')
        self.end_headers()
        self.wfile.write(data)

    def _view(self, query):
        if query.get("source") == ["local"]:
            fname = os.path.basename(query.get("filename", [""])[0])
            sub = _safe_rel_subpath(query.get("subfolder", [""])[0])
            full = _resolve_local_file(fname, sub)
            if not full or not os.path.isfile(full):
                return self._fail("Local file not found", 404)
            return self._stream_local_file(full, fname, query)

        try:
            data, headers = client().view(query["filename"][0], query.get("subfolder", [""])[0],
                                          query.get("type", ["output"])[0], self.headers.get("Range"))
            fname = os.path.basename(query.get("filename", [""])[0])
            ctype = headers.get("Content-Type") or (mimetypes.guess_type(fname)[0] if fname else None) or "application/octet-stream"
            status = 206 if headers.get("Content-Range") else 200
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Accept-Ranges", "bytes")
            if hasattr(self._h, "_send_cors_origin_header"):
                self._h._send_cors_origin_header()
            if headers.get("Content-Range"):
                self.send_header("Content-Range", headers["Content-Range"])
            if query.get("download") == ["1"] or query.get("dl") == ["1"]:
                if fname:
                    safe_ascii = re.sub(r'[^a-zA-Z0-9_.-]', '_', fname)
                    safe_disp = urllib.parse.quote(fname)
                    self.send_header("Content-Disposition", f'attachment; filename="{safe_ascii}"; filename*=UTF-8\'\'{safe_disp}')
            self.end_headers()
            self.wfile.write(data)
            return
        except Exception:
            # Fallback to local renders if ComfyUI is offline or file is local
            target_fn = os.path.basename(query.get("filename", [""])[0])
            if target_fn:
                custom_music_dir = _get_custom_music_output_dir()
                fallback_dirs = [RENDERS_DIR]
                if custom_music_dir:
                    fallback_dirs.insert(0, custom_music_dir)
                fallback_dirs.extend([
                    DATA_DIR,
                    os.path.join(APP_DIR, "data", "renders"),
                    os.path.join(APP_DIR, "dist", "data", "renders"),
                    os.path.join(os.path.dirname(APP_DIR), "data", "renders"),
                    os.path.join(os.path.dirname(APP_DIR), "dist", "data", "renders"),
                    os.path.expandvars(r"%LOCALAPPDATA%\Programs\tA-MusicMaker\data\renders"),
                ])
                for cand_dir in fallback_dirs:
                    if os.path.isdir(cand_dir):
                        cand_path = os.path.join(cand_dir, target_fn)
                        if os.path.isfile(cand_path):
                            return self._stream_local_file(cand_path, target_fn, query)
                        for rf in os.listdir(cand_dir):
                            if rf == target_fn or rf.endswith(f"_{target_fn}"):
                                cand_path = os.path.join(cand_dir, rf)
                                if os.path.isfile(cand_path):
                                    return self._stream_local_file(cand_path, rf, query)
            return self._fail(_tr("File not found locally or in ComfyUI", "Datei weder lokal noch in ComfyUI gefunden"), 404)
        self.end_headers()
        self.wfile.write(data)

    def _static(self, path: str):
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        full = os.path.normpath(os.path.join(WEB_DIR, rel))
        if not _is_path_within(WEB_DIR, full) or not os.path.isfile(full):
            return self._fail("Not found", 404)
        with open(full, "rb") as fh:
            data = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", (mimetypes.guess_type(full)[0] or "application/octet-stream") +
                         ("; charset=utf-8" if full.endswith((".html", ".js", ".css")) else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)




def handle_get(http_handler, path: str, parsed) -> bool:
    if not path.startswith("/api/music/"):
        return False
    sub_path = "/api/" + path[len("/api/music/"):]
    _MusicHandlerProxy(http_handler).do_GET(sub_path, parsed)
    return True


def handle_post(http_handler, path: str, parsed, post_body: bytes | None) -> bool:
    if not path.startswith("/api/music/"):
        return False
    sub_path = "/api/" + path[len("/api/music/"):]
    _MusicHandlerProxy(http_handler, post_body=post_body).do_POST(sub_path, parsed)
    return True
