"""thomo.ART StudioCockpit - Local Backend Server and Desktop App

Lightweight HTTP server and native desktop wrapper interfacing with ComfyUI.
Features:
- Native Windows desktop app window via pywebview (Edge WebView2)
- Zero CORS/Origin proxy forwarding to ComfyUI (eliminates ComfyUI 403 warnings)
- Direct output folder integration (configurable local ComfyUI output directory)
- Support for ComfyUI in WSL, native Windows, or remote networks
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import glob
import hashlib
import http.server
import io
import json
import mimetypes
import os
import random
import re
import shlex
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
import zipfile
from typing import Any
from PIL import Image, ImageDraw, ImageFont, ImageStat, PngImagePlugin

import comfy_client
from comfy_client import ComfyClient, build_flexmod_api_prompt, KNOWN_LORA_TRIGGERS
from modules import discord_gif, gallery_indexer, image_edit_presets, music_maker, prompt_library, style_library, updater, video_maker

APP_VERSION = "5.25"
BIND_HOST = "127.0.0.1"
PORT = 8095
COMFY_URL = "http://127.0.0.1:8188"
OUTPUT_DIR = ""
LMS_URL = "http://127.0.0.1:1234"
OLLAMA_URL = "http://127.0.0.1:11434"

if getattr(sys, "frozen", False):
    BUNDLE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
    DATA_ROOT = os.path.dirname(os.path.abspath(sys.executable))
else:
    BUNDLE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_ROOT = BUNDLE_DIR

BASE_DIR = DATA_ROOT
WEB_DIR = os.path.join(BUNDLE_DIR, "web")
CONFIG_PATH = os.path.join(DATA_ROOT, "data", "config.json")
WORKFLOW_PATH = os.path.join(BUNDLE_DIR, "workflows", "TA-FLEXMOD-LLM_v2.97.json")
WORKFLOW_VERSION = "v2.97"
WORKFLOW_NAME = "TA-FLEXMOD-LLM v2.97"

# In-memory job state
ACTIVE_JOBS: dict[str, dict] = {}
ACTIVE_JOBS_LOCK = threading.Lock()
_ACTIVE_JOBS_TTL_SEC = 1800
_ACTIVE_JOBS_MAX_ENTRIES = 200


DEFAULT_LAUNCH_CMD = ""
CONFIG_LOCK = threading.Lock()
_NO_WINDOW_FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
_FORBIDDEN_LAUNCH_TOKENS = (";", "&&", "||", "|", "&", "`", "$(", "<", ">", "^", "\r", "\n")
_MAX_POST_BODY_BYTES = 256 * 1024 * 1024  # 256 MB safety cap for POST payloads


def _prune_active_jobs_locked(now: float | None = None) -> None:
    """Prune expired or excess completed entries in ACTIVE_JOBS (caller must hold ACTIVE_JOBS_LOCK)."""
    ts = now if now is not None else time.time()
    cutoff = ts - _ACTIVE_JOBS_TTL_SEC
    terminal_statuses = ("done", "error", "cancelled", "interrupted")
    expired = [
        pid for pid, job in ACTIVE_JOBS.items()
        if job.get("status") in terminal_statuses
        and (job.get("finished_at") or job.get("start_time") or 0) < cutoff
    ]
    for pid in expired:
        ACTIVE_JOBS.pop(pid, None)
    if len(ACTIVE_JOBS) > _ACTIVE_JOBS_MAX_ENTRIES:
        removable = sorted(
            (job.get("finished_at") or job.get("start_time") or 0, pid)
            for pid, job in ACTIVE_JOBS.items()
            if job.get("status") != "running"
        )
        excess = len(ACTIVE_JOBS) - _ACTIVE_JOBS_MAX_ENTRIES
        for _, pid in removable[:excess]:
            ACTIVE_JOBS.pop(pid, None)


class _PhasedProgressTracker:
    """Tracks ComfyUI WebSocket progress events across multiple nodes as one monotonic bar (15..95%)."""

    def __init__(self, node_classes: dict[str, str] | None = None, has_upscale: bool = False):
        self.node_classes: dict[str, str] = {str(k): str(v) for k, v in (node_classes or {}).items()}
        self.has_upscale: bool = bool(has_upscale) or any(
            tok in cls.lower()
            for cls in self.node_classes.values()
            for tok in ("seedvr", "upscale", "esrgan")
        )
        self.current_node: str = ""
        self.seen_nodes: list[str] = []
        self.node_ranges: dict[str, tuple[int, int, str]] = {}
        self.max_pct: int = 0

    def on_executing(self, node_id) -> None:
        if node_id is not None and str(node_id).strip():
            self.current_node = str(node_id).strip()

    def _classify_phase(self, node_id: str, is_first: bool) -> str:
        nt = self.node_classes.get(node_id, "").lower()
        if "vae" in nt and "decode" in nt:
            return "decode"
        if any(tok in nt for tok in ("seedvr", "upscale", "esrgan")):
            return "upscale"
        if "sampler" in nt:
            return "sampling" if is_first else "refine"
        return "sampling" if is_first else "post"

    def update(self, val, max_val, event_node=None) -> dict:
        try:
            v_num = float(val)
            m_num = float(max_val)
        except Exception:
            v_num, m_num = 0.0, 0.0
        node_id = str(event_node if event_node not in (None, "") else (self.current_node or f"anon_{len(self.seen_nodes)}"))
        if node_id not in self.node_ranges:
            is_first = not self.seen_nodes
            phase = self._classify_phase(node_id, is_first)
            if is_first:
                start_pct = 15
                end_pct = 72 if self.has_upscale else 92
            else:
                start_pct = max(self.max_pct, 15)
                if phase == "upscale":
                    end_pct = 92
                elif phase == "decode":
                    end_pct = 95
                elif phase == "refine":
                    end_pct = 90
                else:
                    end_pct = 94 if start_pct < 85 else 95
            self.seen_nodes.append(node_id)
            self.node_ranges[node_id] = (start_pct, end_pct, phase)

        start_pct, end_pct, phase = self.node_ranges[node_id]
        ratio = max(0.0, min(1.0, v_num / m_num)) if m_num > 0 else 0.0
        pct = int(round(start_pct + ratio * (end_pct - start_pct)))
        pct = max(self.max_pct, min(95, pct))
        self.max_pct = pct
        return {
            "value": val,
            "max": max_val,
            "node": node_id,
            "phase": phase,
            "phase_idx": self.seen_nodes.index(node_id) + 1,
            "pct": pct,
        }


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


def _is_allowed_host(hostname: str) -> bool:
    """Return True if hostname is permitted by the current BIND_HOST policy."""
    host = (hostname or "").strip().lower()
    if not host or any(ch.isspace() for ch in host):
        return False
    if BIND_HOST in ("0.0.0.0", "::"):
        return True
    allowed_hosts = {"127.0.0.1", "localhost", "::1"}
    if BIND_HOST:
        allowed_hosts.add(BIND_HOST.lower())
    return host in allowed_hosts


def _is_allowed_origin(origin: str) -> bool:
    """Return True if Origin is empty or matches the local Cockpit host and port."""
    if not origin:
        return True
    if origin.strip().lower() == "null":
        return False
    try:
        parsed = urllib.parse.urlparse(origin)
    except Exception:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    if not _is_allowed_host(parsed.hostname or ""):
        return False
    port = parsed.port
    if port is None:
        return (parsed.scheme == "http" and PORT == 80) or (parsed.scheme == "https" and PORT == 443)
    return port == PORT


def _validate_http_url(url: str, field_name: str = "url") -> str:
    """Validate that a configured service URL uses http:// or https:// without control characters."""
    val = str(url or "").strip()
    if not val:
        return ""
    if any(ch in val for ch in ("\r", "\n", "\x00")) or any(ch.isspace() for ch in val):
        raise ValueError(f"Ungültige URL für {field_name}: Steuer- oder Leerzeichen nicht erlaubt.")
    try:
        parsed = urllib.parse.urlparse(val)
    except Exception as exc:
        raise ValueError(f"Ungültige URL für {field_name}: {exc}") from exc
    if parsed.scheme not in ("http", "https") or not parsed.netloc or not parsed.hostname:
        raise ValueError(f"Ungültige URL für {field_name}: nur http:// und https:// erlaubt.")
    return val


def _validate_launch_command(cmd: str) -> str:
    """Reject control characters and shell injection operators in configured launch commands."""
    val = str(cmd or "").strip()
    if not val:
        return ""
    if any(ch in val for ch in ("\r", "\n", "\x00")) or any(tok in val for tok in _FORBIDDEN_LAUNCH_TOKENS):
        raise ValueError(
            "Ungültige Zeichen im Start-Befehl (Shell-Operatoren wie ; & | < > ` $() sind nicht erlaubt)."
        )
    return val

DEFAULT_MODEL_PRESETS = [
    {"name": "ZImage (BF16)", "model_file": "[D] zimage/z_image_turbo_bf16.safetensors", "clip_name_1": "zimage/qwen_3_4b_bf16.safetensors", "clip_name_2": "", "clip_type": "lumina2", "clip_device": "default", "vae_name": "zimage/zImage_vae.safetensors", "shift": 3, "weight_dtype": "auto"},
    {"name": "Qwen-Image 2.1", "model_file": "[D] qwen/qwen_image_2.1_int8_convrot.safetensors", "clip_name_1": "qwen/qwen3vl_8b_int8_convrot.safetensors", "clip_name_2": "", "clip_type": "qwen_image", "clip_device": "default", "vae_name": "qwen/qwen_image_2.1_vae_bf16.safetensors", "weight_dtype": "auto", "shift": ""},
    {"name": "Qwen-Image 2.1 Turbo", "model_file": "[D] qwen/qwen_image_2.1_turbo_bf16.safetensors", "clip_name_1": "qwen/qwen3vl_8b_bf16.safetensors", "clip_name_2": "", "clip_type": "qwen_image", "clip_device": "default", "vae_name": "qwen/qwen_image_2.1_vae_bf16.safetensors", "weight_dtype": "auto", "shift": ""},
    {"name": "Krea2-Turbo", "model_file": "[D] krea2/sickOllie_krea2_full_bf16.safetensors", "clip_name_1": "krea2/qwen3vl_4b_fp8_scaled.safetensors", "clip_name_2": "", "clip_type": "krea2", "clip_device": "default", "vae_name": "krea2/qwen_image_vae.safetensors", "weight_dtype": "auto", "shift": "1.0"},
    {"name": "FLUX3-Klein-Image", "model_file": "[D] flux3/flux3_image_klein_bf16.safetensors", "clip_name_1": "flux3/qwen3vl_4b_bf16.safetensors", "clip_name_2": "", "clip_type": "flux3", "clip_device": "default", "vae_name": "flux3/flux2-vae.safetensors", "weight_dtype": "auto", "shift": ""},
    {"name": "MOSS-Image JIB", "model_file": "[D] moss/Jib_Mix_Moss_V2_H_int8_00001_.safetensors", "clip_name_1": "moss/qwen3.5_9b_moss_image_sft_w4a8_gptq.safetensors", "clip_name_2": "", "clip_type": "moss_image", "clip_device": "default", "vae_name": "moss/moss_image_vae_bf16.safetensors", "weight_dtype": "auto", "shift": ""},
    {"name": "MOSS-Image 8 Step", "model_file": "[D] moss/moss_image_sft_turbo_int8_convrot.safetensors", "clip_name_1": "moss/qwen3.5_9b_moss_image_sft_w4a8_gptq.safetensors", "clip_name_2": "", "clip_type": "moss_image", "clip_device": "default", "vae_name": "moss/moss_image_vae_bf16.safetensors", "weight_dtype": "auto", "shift": ""},
    {"name": "FLUX1-DEV-FP8", "model_file": "[D] flux/flux1-dev-fp8.safetensors", "clip_name_1": "FLUX/clip_l.safetensors", "clip_name_2": "flux/t5xxl_fp16.safetensors", "clip_type": "flux", "clip_device": "default", "vae_name": "flux/FLUX_VAE.safetensors", "weight_dtype": "auto", "shift": ""},
    {"name": "KROMOSS", "model_file": "[D] moss/kromoss_int8_convrot.safetensors", "clip_name_1": "moss/qwen3.5_9b_moss_image_sft_w4a8_gptq.safetensors", "clip_name_2": "", "clip_type": "moss_image", "clip_device": "default", "vae_name": "moss/moss_image_vae_bf16.safetensors", "weight_dtype": "auto", "shift": 5},
    {"name": "Minimax H3 Image", "model_file": "[D] minimax_h3_image/minimax_h3_image_pruned_int8_convrot.safetensors", "clip_name_1": "minimax_h3/qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "clip_name_2": "", "clip_type": "auto", "clip_device": "default", "vae_name": "minimax_h3_image/minimax_h3_image_vae_fp16.safetensors", "weight_dtype": "auto", "shift": ""},
    {"name": "Ideogram 4.6 Dev", "model_file": "[D] ideogram/ideogram_4.6_int8_convrot.safetensors", "clip_name_1": "ideogram/qwen3vl_8b_int8_convrot.safetensors", "clip_name_2": "", "clip_type": "ideogram4", "clip_device": "default", "vae_name": "ideogram/flux2-vae.safetensors", "weight_dtype": "auto", "shift": "", "unconditional_model": ""},
    {"name": "Ideogram 4.6 Dev (BF16)", "model_file": "[D] ideogram/ideogram_4.6_bf16.safetensors", "clip_name_1": "ideogram/qwen3vl_8b_bf16.safetensors", "clip_name_2": "", "clip_type": "ideogram4", "clip_device": "default", "vae_name": "ideogram/flux2-vae.safetensors", "weight_dtype": "auto", "shift": "", "unconditional_model": ""},
]

DEFAULT_SAMPLER_PRESETS = {
    "Z-Image Turbo": {"steps": 9, "cfg": 1.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "beta"},
    "Qwen-Image 2.1": {"steps": 25, "cfg": 1.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "simple"},
    "Qwen-Image 2.1 Turbo": {"steps": 8, "cfg": 1.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "normal"},
    "Krea2-Turbo": {"steps": 9, "cfg": 1.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "beta"},
    "FLUX3-Klein-Image": {"steps": 25, "cfg": 3.5, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "normal"},
    "MOSS-Image SFT": {"steps": 50, "cfg": 3.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "sgm_uniform"},
    "MOSS-Image 8 Step": {"steps": 8, "cfg": 2.5, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "er_sde", "scheduler": "simple"},
    "FLUX1-DEV-FP8": {"steps": 20, "cfg": 1.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "simple"},
    "Minimax H3 Image": {"steps": 6, "cfg": 1.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "simple"},
    "Ideogram 4.6 Dev": {"steps": 12, "cfg": 1.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "simple"},
    "Ideogram 4.6 Dev (20 Steps)": {"steps": 20, "cfg": 1.0, "start_at_step": 0, "end_at_step": 9999, "sampler_name": "euler", "scheduler": "simple"},
}


def load_config() -> dict:
    global COMFY_URL, OUTPUT_DIR, LMS_URL, OLLAMA_URL
    cfg = {
        "comfy_url": COMFY_URL,
        "comfy_dir": "",
        "comfy_launch_cmd": DEFAULT_LAUNCH_CMD,
        "extra_models_dir": "",
        "output_dir": OUTPUT_DIR,
        "lms_url": LMS_URL,
        "ollama_url": OLLAMA_URL,
        "language": "en",
        "confirm_close": True,
        "civitai_auto_embed": False,
        "deleted_default_model_presets": [],
        "deleted_default_sampler_presets": [],
    }
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
                cfg.update(saved)
                COMFY_URL = cfg.get("comfy_url", COMFY_URL)
                OUTPUT_DIR = cfg.get("output_dir", OUTPUT_DIR)
                LMS_URL = cfg.get("lms_url", LMS_URL)
                OLLAMA_URL = cfg.get("ollama_url", OLLAMA_URL)
        except Exception:
            pass

    # Authoritative constants always override stale values from JSON
    cfg["app_version"] = APP_VERSION
    cfg["workflow_version"] = WORKFLOW_VERSION
    cfg["workflow_name"] = WORKFLOW_NAME
    return cfg


CLOUD_API_KEY_FIELDS = {
    "gemini_api_key": ("Gemini", "GEMINI_API_KEY"),
    "openai_api_key": ("OpenAI", "OPENAI_API_KEY"),
    "openrouter_api_key": ("OpenRouter", "OPENROUTER_API_KEY"),
    "groq_api_key": ("Groq", "GROQ_API_KEY"),
}


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", ctypes.c_uint32),
        ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
    ]


def _dpapi_encrypt(plaintext: str) -> str:
    """Encrypt a secret string with Windows DPAPI (CurrentUser scope)."""
    if not plaintext:
        return ""
    if plaintext.startswith("dpapi:") or plaintext.startswith("plain:"):
        return plaintext
    if sys.platform != "win32":
        return f"plain:{base64.b64encode(plaintext.encode('utf-8')).decode('ascii')}"
    raw = plaintext.encode("utf-8")
    in_buf = (ctypes.c_ubyte * len(raw)).from_buffer_copy(raw)
    blob_in = _DATA_BLOB(len(raw), in_buf)
    blob_out = _DATA_BLOB()
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    if not crypt32.CryptProtectData(
        ctypes.byref(blob_in), None, None, None, None, 0x01, ctypes.byref(blob_out)
    ):
        raise OSError("Windows DPAPI CryptProtectData failed")
    try:
        encrypted = ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)
    return "dpapi:" + base64.b64encode(encrypted).decode("ascii")


def _dpapi_decrypt(token: str) -> str:
    """Decrypt a DPAPI-protected secret string stored in config.json."""
    if not token or not isinstance(token, str):
        return ""
    current = token.strip()
    for _ in range(5):
        if current.startswith("plain:"):
            try:
                current = base64.b64decode(current[6:].encode("ascii")).decode("utf-8").strip()
            except Exception:
                return ""
            continue
        if not current.startswith("dpapi:"):
            return current
        if sys.platform != "win32":
            return ""
        try:
            raw = base64.b64decode(current[6:].encode("ascii"))
        except Exception:
            return ""
        if not raw:
            return ""
        in_buf = (ctypes.c_ubyte * len(raw)).from_buffer_copy(raw)
        blob_in = _DATA_BLOB(len(raw), in_buf)
        blob_out = _DATA_BLOB()
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        if not crypt32.CryptUnprotectData(
            ctypes.byref(blob_in), None, None, None, None, 0x01, ctypes.byref(blob_out)
        ):
            return ""
        try:
            decrypted = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            kernel32.LocalFree(blob_out.pbData)
        current = decrypted.decode("utf-8", errors="ignore").strip()
    return "" if (current.startswith("dpapi:") or current.startswith("plain:")) else current


def get_cloud_api_keys(cfg: dict | None = None) -> dict[str, str]:
    """Return decrypted {ENV_VAR: key} for all configured cloud LLM providers."""
    if cfg is None:
        cfg = load_config()
    result: dict[str, str] = {}
    for field, (_provider, env_var) in CLOUD_API_KEY_FIELDS.items():
        val = _dpapi_decrypt(cfg.get(field, ""))
        if val:
            result[env_var] = val
    return result


def _mask_api_key(secret: str) -> str:
    if not secret:
        return ""
    if len(secret) > 6:
        return f"••••{secret[-4:]}"
    return "••••"


def sanitize_config_for_client(cfg: dict) -> dict:
    """Return a copy of cfg safe to send to the browser (never exposes raw API keys)."""
    safe = dict(cfg)
    status: dict[str, dict] = {}
    for field, (_provider, env_var) in CLOUD_API_KEY_FIELDS.items():
        raw_token = safe.pop(field, "")
        studio_val = _dpapi_decrypt(raw_token)
        env_val = os.environ.get(env_var, "").strip()
        effective = studio_val or env_val
        source = "studio" if studio_val else ("env" if env_val else "none")
        status[field] = {
            "configured": bool(effective),
            "source": source,
            "masked": _mask_api_key(effective),
        }
    safe["cloud_api_keys_status"] = status
    return safe


ALLOWED_CONFIG_KEYS = {
    "comfy_url", "comfy_launch_cmd", "extra_models_dir", "output_dir", "video_output_dir", "music_output_dir", "image_edit_output_dir",
    "lms_url", "ollama_url",
    "language", "theme_base", "theme_accent", "theme_custom_accent", "confirm_close",
    "deleted_default_model_presets", "deleted_default_sampler_presets",
    "custom_res_presets", "ui_state", "comfy_dir", "last_i2i_dir", "window",
    "llm_provider", "ollama_model", "gemini_model", "civitai_auto_embed", "slideshow_interval_sec",
}


def save_config(updates: dict) -> None:
    global COMFY_URL, OUTPUT_DIR, LMS_URL, OLLAMA_URL
    with CONFIG_LOCK:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        current = load_config()
        updates_copy = {k: v for k, v in dict(updates).items() if k in ALLOWED_CONFIG_KEYS or k in CLOUD_API_KEY_FIELDS or k == "cloud_api_keys_updates"}
        key_updates = updates_copy.pop("cloud_api_keys_updates", None)
        # Never persist raw API key fields directly from unencrypted payloads
        for field in CLOUD_API_KEY_FIELDS:
            if field in updates_copy:
                raw_val = str(updates_copy.pop(field) or "").strip()
                if raw_val:
                    current[field] = _dpapi_encrypt(raw_val)
                else:
                    current.pop(field, None)
        if isinstance(key_updates, dict):
            for field, op in key_updates.items():
                if field not in CLOUD_API_KEY_FIELDS or not isinstance(op, dict):
                    continue
                action = op.get("action")
                if action == "clear":
                    current.pop(field, None)
                elif action == "set":
                    val = str(op.get("value") or "").strip()
                    if val:
                        current[field] = _dpapi_encrypt(val)
        current.update(updates_copy)
        for url_field in ("comfy_url", "lms_url", "ollama_url"):
            if url_field in updates_copy:
                raw_url = str(updates_copy.get(url_field) or "").strip()
                if raw_url:
                    current[url_field] = _validate_http_url(raw_url, url_field)
                else:
                    current[url_field] = ""
        if "comfy_launch_cmd" in updates_copy:
            current["comfy_launch_cmd"] = _validate_launch_command(
                str(updates_copy.get("comfy_launch_cmd") or "")
            )
        # Don't persist runtime version constants into config.json
        current.pop("app_version", None)
        current.pop("workflow_version", None)
        current.pop("workflow_name", None)
        current.pop("cloud_api_keys_status", None)
        COMFY_URL = current.get("comfy_url", COMFY_URL)
        OUTPUT_DIR = current.get("output_dir", OUTPUT_DIR)
        LMS_URL = current.get("lms_url", LMS_URL)
        OLLAMA_URL = current.get("ollama_url", OLLAMA_URL)
        tmp_path = f"{CONFIG_PATH}.{os.getpid()}.{threading.get_ident()}.tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(current, f, indent=2)
            os.replace(tmp_path, CONFIG_PATH)
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass


load_config()


IMAGE_EXTENSIONS = (".png", ".webp", ".jpg", ".jpeg")

REQUIRED_NODE_PACKS = [
    {
        "id": "TA-ComfyUI-Nodes-Pack",
        "name": "TA-ComfyUI-Nodes-Pack",
        "repo": "https://github.com/tmode-1960/TA-ComfyUI-Nodes-Pack",
        "required": True,
        "description_de": "Kern-Nodes für Presets, SmartLLM, PromptHub, KSampler & Export",
        "description_en": "Core nodes for Presets, SmartLLM, PromptHub, KSampler & Export",
        "nodes": [
            "TAModelPreset", "TASamplerPreset", "TAKSampler", "TASmartLLM",
            "TAPromptHub", "TAPromptController", "TA_LLM_PromptSelector",
            "TASageAttentionToggler", "TAFastLaplacianSharpen", "TAFilenameGenerator",
            "TAFluxGuidanceGate", "TASaveImageWithPrompt", "TASaveImageOptional",
            "TASeedVR2Gate", "TACleanupSwitch", "TAFilmGrain",
        ],
    },
    {
        "id": "ComfyUI-GGUF",
        "name": "ComfyUI-GGUF",
        "repo": "https://github.com/city96/ComfyUI-GGUF",
        "required": True,
        "description_de": "GGUF-Loader für quantisierte Flux/Z-Image/Qwen-Modelle",
        "description_en": "GGUF loader for quantized Flux/Z-Image/Qwen models",
        "nodes": ["UnetLoaderGGUF", "CLIPLoaderGGUF"],
    },
    {
        "id": "ComfyUI-Lora-Manager",
        "name": "ComfyUI-Lora-Manager",
        "repo": "https://github.com/willmiao/ComfyUI-Lora-Manager",
        "required": True,
        "description_de": "LoRA-Loader, Trigger-Words und integrierter LoRA-Manager",
        "description_en": "LoRA loader, trigger words and integrated LoRA Manager",
        "nodes": ["Lora Loader (LoraManager)", "TriggerWord Toggle (LoraManager)"],
    },
    {
        "id": "ComfyUI-Pixaroma",
        "name": "ComfyUI-Pixaroma",
        "repo": "https://github.com/pixaroma/ComfyUI-Pixaroma",
        "required": True,
        "description_de": "Seitenverhältnis- & Auflösungs-Auswahl (PixaromaResolution)",
        "description_en": "Aspect ratio & resolution selector (PixaromaResolution)",
        "nodes": ["PixaromaResolution", "PixaromaRunTimer"],
    },
    {
        "id": "SeedVarianceEnhancer",
        "name": "SeedVarianceEnhancer",
        "repo": "https://github.com/ChangeTheConstants/SeedVarianceEnhancer",
        "required": True,
        "description_de": "Mehr Bildvariation bei Turbo-/Distilled-Modellen",
        "description_en": "Enhanced seed variance for turbo/distilled models",
        "nodes": ["SeedVarianceEnhancer"],
    },
    {
        "id": "ComfyUI-Easy-Use",
        "name": "ComfyUI-Easy-Use",
        "repo": "https://github.com/yolain/ComfyUI-Easy-Use",
        "required": True,
        "description_de": "Seed-Steuerung und Hilfs-Nodes (easy seed)",
        "description_en": "Seed control and utility nodes (easy seed)",
        "nodes": ["easy seed", "easy showAnything"],
    },
    {
        "id": "ComfyUI-KJNodes",
        "name": "ComfyUI-KJNodes",
        "repo": "https://github.com/kijai/ComfyUI-KJNodes",
        "required": True,
        "description_de": "Workflow-Weichen & String-Hilfsnodes (LazySwitchKJ)",
        "description_en": "Workflow switches & string utilities (LazySwitchKJ)",
        "nodes": ["LazySwitchKJ", "StringConstant"],
    },
    {
        "id": "ComfyUI-Custom-Scripts",
        "name": "ComfyUI-Custom-Scripts",
        "repo": "https://github.com/pythongosssss/ComfyUI-Custom-Scripts",
        "required": True,
        "description_de": "Mathematik- & Textanzeige-Nodes (pysssss)",
        "description_en": "Math expression & text display nodes (pysssss)",
        "nodes": ["MathExpression|pysssss", "ShowText|pysssss"],
    },
    {
        "id": "ComfyUI_Comfyroll_CustomNodes",
        "name": "ComfyUI_Comfyroll_CustomNodes",
        "repo": "https://github.com/Suzie1/ComfyUI_Comfyroll_CustomNodes",
        "required": True,
        "description_de": "Text- & Bild-Overlay für Signatur, Logo & KI-Hinweis (CR Overlay Text / Transparent Image)",
        "description_en": "Text & image overlay for signature, logo & AI disclaimer (CR Overlay Text / Transparent Image)",
        "nodes": ["CR Overlay Text", "CR Overlay Transparent Image"],
    },
    {
        "id": "ComfyUI-SeedVR2_VideoUpscaler",
        "name": "ComfyUI-SeedVR2_VideoUpscaler",
        "repo": "https://github.com/ainvfx/ComfyUI-SeedVR2_VideoUpscaler",
        "required": False,
        "description_de": "Optional für das integrierte SeedVR2-Detail-Upscaling",
        "description_en": "Optional for integrated SeedVR2 detail upscaling",
        "nodes": ["SeedVR2LoadDiTModel", "SeedVR2LoadVAEModel", "SeedVR2VideoUpscaler"],
    },
    {
        "id": "rgthree-comfy",
        "name": "rgthree-comfy",
        "repo": "https://github.com/rgthree/rgthree-comfy",
        "required": False,
        "description_de": "Optional für Vorher/Nachher-Vergleich im ComfyUI-Graph",
        "description_en": "Optional for before/after image comparer in ComfyUI graph",
        "nodes": ["Image Comparer (rgthree)"],
    },
]

NODE_INSTALL_LOCK = threading.Lock()
NODE_INSTALL_JOB: dict = {
    "status": "idle",
    "current_pack": "",
    "completed": 0,
    "total": 0,
    "logs": [],
    "results": {},
    "error": "",
}

OPTIONAL_NODE_PACKS = [
    {
        "id": "ComfyUI-H3-Text-Encoders",
        "name": "ComfyUI-H3-Text-Encoders",
        "repo": "https://github.com/alisson-anjos/ComfyUI-H3-Text-Encoders",
        "required": False,
        "feature_de": "Video · Plato's Keys",
        "feature_en": "Video · Plato's Keys",
        "description_de": "Optional für Plato's Keys mit MiniMax H3 (Qwen 3.5 / Gemma 4 statt 32B-Encoder)",
        "description_en": "Optional for Plato's Keys with MiniMax H3 (Qwen 3.5 / Gemma 4 instead of 32B encoder)",
        "nodes": ["PlatosKeyPatchCLIP"],
    },
    {
        "id": "ComfyUI-MiniMaxH3-Director",
        "name": "ComfyUI-MiniMaxH3-Director",
        "repo": "https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director",
        "required": False,
        "feature_de": "Video · Lipsync / Director",
        "feature_en": "Video · Lipsync / Director",
        "description_de": "Optional für MiniMax H3 Lipsync, Director (NGH3Director / NGContextConnector) & RetakeStitch",
        "description_en": "Optional for MiniMax H3 Lipsync, Director (NGH3Director / NGContextConnector) & RetakeStitch",
        "nodes": ["NGH3Director", "NGContextConnector"],
    },
    {
        "id": "ComfyUI-PlatoKeys",
        "name": "ComfyUI-PlatoKeys",
        "repo": "https://github.com/Nynxz/ComfyUI-PlatoKeys",
        "required": False,
        "feature_de": "Images · Plato's Keys",
        "feature_en": "Images · Plato's Keys",
        "description_de": "Optional für Plato's Keys mit Krea 2, MOSS-Image & Z-Image",
        "description_en": "Optional for Plato's Keys with Krea 2, MOSS-Image & Z-Image",
        "nodes": ["plato_keys.Load", "plato_keys.PatchCLIP"],
    },
    {
        "id": "comfyui-obvpm",
        "name": "comfyui-obvpm (OBVPM Base)",
        "repo": "https://github.com/chanon/comfyui-obvpm",
        "required": False,
        "required_for_de": "Pflicht für OBVPM Timeline",
        "required_for_en": "Required for OBVPM Timeline",
        "feature_de": "Video · OBVPM Timeline",
        "feature_en": "Video · OBVPM Timeline",
        "description_de": "Basis-Pack (Gates, Bundles, Presets), wird von comfyui-obvpm-timeline über compat.require() zwingend benötigt (keine extra pip-Installs)",
        "description_en": "Base pack (gates, bundles, presets) required by comfyui-obvpm-timeline via compat.require() (no extra pip installs)",
        "nodes": ["ImageOptionalGate (obvpm)", "VideoOptionalGate (obvpm)", "AudioOptionalGate (obvpm)"],
    },
    {
        "id": "comfyui-obvpm-timeline",
        "name": "comfyui-obvpm-timeline (OBVPM H3 Timeline)",
        "repo": "https://github.com/chanon/comfyui-obvpm-timeline",
        "required": False,
        "depends_on": ["comfyui-obvpm"],
        "required_for_de": "Pflicht für OBVPM Timeline",
        "required_for_en": "Required for OBVPM Timeline",
        "feature_de": "Video · OBVPM Timeline",
        "feature_en": "Video · OBVPM Timeline",
        "description_de": "Nahtlose MiniMax-H3-Szenenketten mit .mctx-Latent-Sidecars (benötigt & installiert automatisch comfyui-obvpm)",
        "description_en": "Seamless MiniMax H3 scene chains with .mctx latent sidecars (requires & auto-installs comfyui-obvpm)",
        "nodes": ["H3Timeline", "H3MCtxApplyPins", "H3TrimAndSaveVideoWithMCtx", "H3ResultPreview"],
    },
    {
        "id": "ComfyUI-Minimax-H3-Continuation",
        "name": "ComfyUI-Minimax-H3-Continuation (AV-Latent Tail Guide · MIT)",
        "repo": "https://github.com/ttulttul/ComfyUI-Minimax-H3-Continuation",
        "required": False,
        "feature_de": "Video · H3 Scene Manager",
        "feature_en": "Video · H3 Scene Manager",
        "description_de": "Optional (MIT-Lizenz): Nahtlose AV-Latent-Tail-Continuation für den H3 Scene Manager ohne VAE-Roundtrip (Bewegung, Licht & Audio bleiben über die Schnittstelle erhalten)",
        "description_en": "Optional (MIT License): Seamless AV latent tail continuation for H3 Scene Manager without VAE round-trip (preserves motion, lighting & audio across cuts)",
        "nodes": ["MiniMaxH3GuidedContinuationWindow", "MiniMaxH3LatentTailGuide", "MiniMaxH3AppendContinuation"],
    },
    {
        "id": "Comfyui_Minimax_h3_latent_Upscaler",
        "name": "Comfyui_Minimax_h3_latent_Upscaler (Original)",
        "repo": "https://github.com/LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler",
        "required": False,
        "feature_de": "Video · 3D-Latent-Upscaler",
        "feature_en": "Video · 3D Latent Upscaler",
        "description_de": "Optionaler 3D-Latent-Upscaler für MiniMax H3 (Original-Pack, nicht der -Plus-Fork)",
        "description_en": "Optional 3D latent upscaler for MiniMax H3 (original pack, not the -Plus fork)",
        "nodes": ["MinimaxH3LatentUpscaler3D"],
    },
    {
        "id": "H3-Causal-Upsampler",
        "name": "H3-Causal-Upsampler (HQ Pass 2)",
        "repo": "https://github.com/WillWu111/H3-Causal-Upsampler",
        "required": False,
        "feature_de": "Video · HQ Pass 2",
        "feature_en": "Video · HQ Pass 2",
        "description_de": "Optionaler kausaler, streamfähiger Latent-Upscaler für MiniMax H3 Pass 2 (VRGDG HQ-Option; benötigt yunfengWu/H3_Causal_Upsampler-Modell)",
        "description_en": "Optional causal streaming latent upscaler for MiniMax H3 Pass 2 (VRGDG HQ option; requires yunfengWu/H3_Causal_Upsampler model)",
        "nodes": ["H3CausalUpsampler"],
    },
    {
        "id": "ComfyUI-ReCaVSR",
        "name": "ComfyUI-ReCaVSR (1-Step Streaming VSR)",
        "repo": "https://github.com/PedroMarinhoDev/ComfyUI-ReCaVSR",
        "required": False,
        "feature_de": "Video · ReCaVSR Upscaler",
        "feature_en": "Video · ReCaVSR Upscaler",
        "description_de": "Optionaler 1-Step-Streaming-Video-Upscaler (Wan2.2 TI2V-5B + FlashDecoder + INT8 ConvRot; Modelle nach models/recavsr/)",
        "description_en": "Optional 1-step streaming video super-resolution upscaler (Wan2.2 TI2V-5B + FlashDecoder + INT8 ConvRot; models in models/recavsr/)",
        "nodes": ["ReCaVSRModelLoader", "ReCaVSRUpscale"],
    },
    {
        "id": "Minimax-H3-Temporal-Latent-Upscaler",
        "name": "Minimax-H3-Temporal-Latent-Upscaler (v2 De-Smear)",
        "repo": "https://github.com/HyRo34/Minimax-H3-Temporal-Latent-Upscaler",
        "required": False,
        "feature_de": "Video · De-Smear v2",
        "feature_en": "Video · De-Smear v2",
        "description_de": "Optionaler temporaler Latent-Upscaler v2 für MiniMax H3 (gegen Motion Blur & Ghosting bei schnellen Bewegungen)",
        "description_en": "Optional temporal latent upscaler v2 for MiniMax H3 (reduces motion blur & ghosting on fast motion)",
        "nodes": ["MiniMaxH3TemporalUpscaler", "MiniMaxH3CropMotionWindow", "MiniMaxH3MergeMotionWindow"],
    },
    {
        "id": "ComfyUI-MiniMax-H3-Turbo",
        "name": "ComfyUI-MiniMax-H3-Turbo (Larryvrh)",
        "repo": "https://github.com/Larryvrh/ComfyUI-MiniMax-H3-Turbo",
        "required": False,
        "feature_de": "Video · Turbo LoRA",
        "feature_en": "Video · Turbo LoRA",
        "description_de": "Optionaler Turbo-LoRA-Loader (low_vram) für Larryvrh H3 Turbo-LoRAs",
        "description_en": "Optional turbo LoRA loader (low_vram) for Larryvrh H3 turbo LoRAs",
        "nodes": ["MiniMaxH3TurboLoRA"],
    },
    {
        "id": "ComfyUI-MiniMax-H3-PDD-Acc",
        "name": "ComfyUI-MiniMax-H3-PDD-Acc (Alibaba-PAI 8-Step)",
        "repo": "https://github.com/Jalen-Brunson/ComfyUI-MiniMax-H3-PDD-Acc",
        "required": False,
        "feature_de": "Video · PDD Acc 8-Step",
        "feature_en": "Video · PDD Acc 8-Step",
        "description_de": "Optionaler PDD-Acc-Loader für offizielle Alibaba-PAI MiniMax-H3 8-Step LoRAs (FL2VA & Ref2VA inkl. Head-Bank; Dateien unter ComfyUI/models/pdd_acc/)",
        "description_en": "Optional PDD-Acc loader for official Alibaba-PAI MiniMax-H3 8-step LoRAs (FL2VA & Ref2VA incl. head bank; files under ComfyUI/models/pdd_acc/)",
        "nodes": ["MiniMaxH3PDDAccApply"],
    },
    {
        "id": "ComfyUI-RefPacks",
        "name": "BExplains RefPacks (Optional Core)",
        "repo": "https://github.com/BExplains/ComfyUI-RefPacks",
        "required": False,
        "feature_de": "Video · RefPacks (Core)",
        "feature_en": "Video · RefPacks (Core)",
        "description_de": "Optional: VAE-gecachte Charakter-, Outfit-, Location- & Stil-Packs (.safetensors) speichern und wiederverwenden",
        "description_en": "Optional: Save & reuse VAE-cached character, outfit, location and style packs (.safetensors)",
        "nodes": ["BExplainsLoadRefPack"],
    },
    {
        "id": "ComfyUI-MiniMax-H3-RefPacks",
        "name": "BExplains MiniMax H3 RefPacks (Optional)",
        "repo": "https://github.com/BExplains/ComfyUI-MiniMax-H3-RefPacks",
        "required": False,
        "feature_de": "Video · MiniMax H3 RefPacks",
        "feature_en": "Video · MiniMax H3 RefPacks",
        "description_de": "Optional: Rollenbasiertes <Character>/<Outfit>/<Style>-Prompting & RefPack-Conditioning für vorhandene MiniMax-H3-Modelle",
        "description_en": "Optional: Role-aware <Character>/<Outfit>/<Style> prompting & RefPack conditioning for existing MiniMax H3 models",
        "nodes": ["BExplainsRefPackToH3"],
    },
    {
        "id": "Plenio-Music-Production-System",
        "name": "Plenio-Music-Production-System (MusicMaker)",
        "repo": "https://github.com/jplenio/Plenio-Music-Production-System",
        "required": False,
        "required_for_de": "Pflicht für MusicMaker (YuE2 / AI Cover)",
        "required_for_en": "Required for MusicMaker (YuE2 / AI Cover)",
        "feature_de": "MusicMaker · YuE2 / Plenio",
        "feature_en": "MusicMaker · YuE2 / Plenio",
        "description_de": "Custom Nodes & API für MusicMaker (YuE2-Song, AI Cover, PlenioLoudness, Mastering & Stems)",
        "description_en": "Custom nodes & API for MusicMaker (YuE2-Song, AI Cover, PlenioLoudness, mastering & stems)",
        "nodes": ["PlenioLoudness", "PlenioSongBrief", "PlenioEngine", "PlenioAudioModelLoader"],
    },
    {
        "id": "ComfyUI-MelBandRoFormer",
        "name": "ComfyUI-MelBandRoFormer (Vocal-Isolation · Lipsync-Guide)",
        "repo": "https://github.com/kijai/ComfyUI-MelBandRoFormer",
        "required": False,
        "required_for_de": "Optional für klareres H3-Scene-Continuation-Lipsync (Vocals isolieren)",
        "required_for_en": "Optional for sharper H3 Scene Continuation lipsync (isolate vocals)",
        "feature_de": "Video · Vocal-Isolation (Lipsync)",
        "feature_en": "Video · Vocal Isolation (Lipsync)",
        "description_de": "Isoliert Gesang/Sprache aus Musik-Tracks für präziseres MiniMax-H3-Lipsync (Modell: MelBandRoformer_fp16.safetensors in models/diffusion_models/)",
        "description_en": "Isolates vocals/speech from music tracks for sharper MiniMax H3 lipsync (model: MelBandRoformer_fp16.safetensors in models/diffusion_models/)",
        "nodes": ["MelBandRoFormerModelLoader", "MelBandRoFormerSampler"],
    },
]

# Known packs that patch MiniMax H3 core functions and can conflict with obvpm-timeline.
# Read-only detection only — we never modify or patch third-party custom nodes.
CONFLICTING_NODE_PACKS = [
    {
        "id": "ComfyUI-MiniMax-H3-Extend",
        "aliases": ["ComfyUI-MiniMax-H3-Extend", "comfyui-minimax-h3-extend"],
        "severity": "error",
        "title": "ComfyUI-MiniMax-H3-Extend (kat3ri)",
        "message_de": "Konflikt mit OBVPM Timeline: Patcht MiniMax-H3-Core-Funktionen und verwirft Extend-Masken (Farbsprünge an Übergängen). Bitte deaktivieren, falls du OBVPM Timeline nutzt.",
        "message_en": "Conflict with OBVPM Timeline: Patches MiniMax H3 core functions and drops extend masks (color shifts at joins). Please disable when using OBVPM Timeline.",
    },
    {
        "id": "ComfyUI_MiniMax_H3_Extender",
        "aliases": ["ComfyUI_MiniMax_H3_Extender", "comfyui_minimax_h3_extender"],
        "severity": "warning",
        "title": "ComfyUI_MiniMax_H3_Extender (tritant)",
        "message_de": "Hinweis: tA-Studio-Cockpit nutzt dieses Pack selbst nicht. Nur relevant, wenn du es direkt in ComfyUI ausführst — danach vor OBVPM Timeline bitte ComfyUI neu starten (es patcht MiniMax H3 extra_conds/PackedLayout im RAM).",
        "message_en": "Note: tA-Studio-Cockpit does not use this pack itself. Only relevant if you run it directly in ComfyUI — please restart ComfyUI before using OBVPM Timeline afterwards (it patches MiniMax H3 extra_conds/PackedLayout in RAM).",
    },
]

PLATO_KEY_CATALOG = [
    {
        "id": "h3_qwen35_9b_vision",
        "pack": "h3",
        "label": "MiniMax H3 ← Qwen 3.5 9B (pk_lora Vision, für Multi-Ref/RefPacks)",
        "target_subdir": "clip_projections",
        "filename": "minimax_h3_32b_pk_lora_vision_qwen3.5_9b.safetensors",
        "url": "https://huggingface.co/Alissonerdx/TE-PK-Minimax-H3/resolve/main/qwen3.5/minimax_h3_32b_pk_lora_vision_qwen3.5_9b.safetensors",
    },
    {
        "id": "h3_qwen35_4b_vision",
        "pack": "h3",
        "label": "MiniMax H3 ← Qwen 3.5 4B (pk_lora Vision, für Multi-Ref/RefPacks)",
        "target_subdir": "clip_projections",
        "filename": "minimax_h3_32b_pk_lora_vision_qwen3.5_4b.safetensors",
        "url": "https://huggingface.co/Alissonerdx/TE-PK-Minimax-H3/resolve/main/qwen3.5/minimax_h3_32b_pk_lora_vision_qwen3.5_4b.safetensors",
    },
    {
        "id": "h3_qwen35_2b_vision",
        "pack": "h3",
        "label": "MiniMax H3 ← Qwen 3.5 2B (pk_lora Vision, Low-VRAM + RefPacks)",
        "target_subdir": "clip_projections",
        "filename": "minimax_h3_32b_pk_lora_vision_qwen3.5_2b.safetensors",
        "url": "https://huggingface.co/Alissonerdx/TE-PK-Minimax-H3/resolve/main/qwen3.5/minimax_h3_32b_pk_lora_vision_qwen3.5_2b.safetensors",
    },
    {
        "id": "h3_gemma4_e4b_vision",
        "pack": "h3",
        "label": "MiniMax H3 ← Gemma 4 E4B (pk_lora Vision, für Multi-Ref/RefPacks)",
        "target_subdir": "clip_projections",
        "filename": "minimax_h3_32b_pk_lora_vision_gemma4_e4b.safetensors",
        "url": "https://huggingface.co/Alissonerdx/TE-PK-Minimax-H3/resolve/main/gemma4/minimax_h3_32b_pk_lora_vision_gemma4_e4b.safetensors",
    },
    {
        "id": "h3_qwen35_9b",
        "pack": "h3",
        "label": "MiniMax H3 ← Qwen 3.5 9B (pk_lora, Text-Only)",
        "target_subdir": "clip_projections",
        "filename": "minimax_h3_32b_pk_lora_qwen3.5_9b.safetensors",
        "url": "https://huggingface.co/Alissonerdx/TE-PK-Minimax-H3/resolve/main/qwen3.5/minimax_h3_32b_pk_lora_qwen3.5_9b.safetensors",
    },
    {
        "id": "h3_qwen35_4b",
        "pack": "h3",
        "label": "MiniMax H3 ← Qwen 3.5 4B (pk_lora)",
        "target_subdir": "clip_projections",
        "filename": "minimax_h3_32b_pk_lora_qwen3.5_4b.safetensors",
        "url": "https://huggingface.co/Alissonerdx/TE-PK-Minimax-H3/resolve/main/qwen3.5/minimax_h3_32b_pk_lora_qwen3.5_4b.safetensors",
    },
    {
        "id": "h3_qwen35_2b",
        "pack": "h3",
        "label": "MiniMax H3 ← Qwen 3.5 2B (pk_lora, Low-VRAM)",
        "target_subdir": "clip_projections",
        "filename": "minimax_h3_32b_pk_lora_qwen3.5_2b.safetensors",
        "url": "https://huggingface.co/Alissonerdx/TE-PK-Minimax-H3/resolve/main/qwen3.5/minimax_h3_32b_pk_lora_qwen3.5_2b.safetensors",
    },
    {
        "id": "h3_gemma4_e4b",
        "pack": "h3",
        "label": "MiniMax H3 ← Gemma 4 E4B (pk_lora)",
        "target_subdir": "clip_projections",
        "filename": "minimax_h3_32b_pk_lora_gemma4_e4b.safetensors",
        "url": "https://huggingface.co/Alissonerdx/TE-PK-Minimax-H3/resolve/main/gemma4/minimax_h3_32b_pk_lora_gemma4_e4b.safetensors",
    },
    {
        "id": "nynxz_krea2_2b",
        "pack": "nynxz",
        "label": "Krea 2 ← Qwen 3.5 2B (schneller / kleiner)",
        "target_subdir": "plato_keys",
        "filename": "krea2/qwen35_2b_to_qwen3vl_4b_krea2_ridge.safetensors",
        "url": "https://huggingface.co/nynxz/PlatoKeys/resolve/main/krea2/qwen35_2b_to_qwen3vl_4b_krea2_ridge.safetensors",
    },
    {
        "id": "nynxz_krea2_9b",
        "pack": "nynxz",
        "label": "Krea 2 ← Qwen 3.5 9B (stärkerer Encoder)",
        "target_subdir": "plato_keys",
        "filename": "krea2/qwen35_9b_to_qwen3vl_4b_krea2_ridge.safetensors",
        "url": "https://huggingface.co/nynxz/PlatoKeys/resolve/main/krea2/qwen35_9b_to_qwen3vl_4b_krea2_ridge.safetensors",
    },
    {
        "id": "nynxz_moss_2b",
        "pack": "nynxz",
        "label": "MOSS-Image ← Qwen 3.5 2B (statt 9B)",
        "target_subdir": "plato_keys",
        "filename": "moss_image/qwen35_2b_to_qwen35_9b_moss_image_ridge.safetensors",
        "url": "https://huggingface.co/nynxz/PlatoKeys/resolve/main/moss_image/qwen35_2b_to_qwen35_9b_moss_image_ridge.safetensors",
    },
    {
        "id": "nynxz_zimage_vl4b",
        "pack": "nynxz",
        "label": "Z-Image ← Qwen3-VL 4B (Vision-Support)",
        "target_subdir": "plato_keys",
        "filename": "z_image/qwen3vl_4b_to_zimage_qwen3_4b_ridge.safetensors",
        "url": "https://huggingface.co/nynxz/PlatoKeys/resolve/main/z_image/qwen3vl_4b_to_zimage_qwen3_4b_ridge.safetensors",
    },
]

PLATO_DOWNLOAD_LOCK = threading.Lock()
PLATO_DOWNLOAD_JOB: dict = {
    "status": "idle",
    "id": "",
    "filename": "",
    "downloaded_bytes": 0,
    "total_bytes": 0,
    "error": "",
}

COMFY_RESTART_LOCK = threading.Lock()
COMFY_RESTART_JOB: dict = {
    "status": "idle",
    "message": "",
    "error": "",
}


def _detect_comfy_output_dir(cfg: dict | None = None) -> str:
    """Infer ComfyUI's local output directory from comfy_launch_cmd when available."""
    if cfg is None:
        cfg = load_config()
    cmd = (cfg.get("comfy_launch_cmd") or "").strip()
    if not cmd:
        return ""
    # Extract script/executable path (handles quoted paths or plain paths)
    if cmd.startswith('"'):
        end_q = cmd.find('"', 1)
        script_path = cmd[1:end_q] if end_q > 1 else cmd.strip('"')
    else:
        script_path = cmd
        if not os.path.exists(script_path):
            script_path = cmd.split()[0]
    if not script_path or not os.path.exists(script_path):
        return ""
    base = script_path if os.path.isdir(script_path) else os.path.dirname(os.path.abspath(script_path))
    for candidate in (
        os.path.join(base, "ComfyUI", "output"),
        os.path.join(base, "output"),
        os.path.join(os.path.dirname(base), "ComfyUI", "output"),
    ):
        if os.path.isdir(candidate):
            return candidate
    return ""


def get_output_dir() -> str:
    """Return the configured output directory, or auto-detected ComfyUI output dir if unset."""
    cfg = load_config()
    configured = (cfg.get("output_dir") or "").strip()
    if configured:
        return configured
    return _detect_comfy_output_dir(cfg)


def get_video_output_dir() -> str:
    """Return the configured VideoMaker output directory, falling back to the main output dir."""
    cfg = load_config()
    configured = (cfg.get("video_output_dir") or "").strip()
    if configured:
        try:
            os.makedirs(configured, exist_ok=True)
        except Exception:
            pass
        return configured
    return get_output_dir()


def _resolve_overlay_font(font_name: str, font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Find and load a TrueType font matching ComfyUI Comfyroll's font_name."""
    size = max(8, int(font_size))
    fname = os.path.basename(str(font_name or "").strip())
    search_dirs: list[str] = []

    cfg = load_config()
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

    out_dir = get_output_dir()
    if out_dir:
        comfy_root = os.path.dirname(os.path.abspath(out_dir))
        search_dirs.append(os.path.join(comfy_root, "custom_nodes", "ComfyUI_Comfyroll_CustomNodes", "fonts"))

    app_base = os.path.dirname(os.path.abspath(__file__))
    search_dirs.extend([
        os.path.join(app_base, "web", "music", "fonts"),
        os.path.join(app_base, "fonts"),
        os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"),
    ])

    if fname:
        for d in search_dirs:
            candidate = os.path.join(d, fname)
            if os.path.isfile(candidate):
                try:
                    return ImageFont.truetype(candidate, size=size)
                except Exception:
                    pass

    for fallback in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(fallback, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def _pick_auto_contrast_rgba(img: Image.Image, box: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Return pure black or pure white RGBA based on average WCAG luminance in box."""
    w, h = img.size
    x0 = max(0, min(w, int(box[0])))
    y0 = max(0, min(h, int(box[1])))
    x1 = max(0, min(w, int(box[2])))
    y1 = max(0, min(h, int(box[3])))
    if x1 <= x0 or y1 <= y0:
        return (255, 255, 255, 255)
    crop = img.convert("RGB").crop((x0, y0, x1, y1))
    r, g, b = ImageStat.Stat(crop).mean[:3]
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return (0, 0, 0, 255) if luminance >= 128.0 else (255, 255, 255, 255)


def _draw_auto_contrast_text(img: Image.Image, spec: dict) -> Image.Image:
    """Render a single text overlay onto img using automatic black/white contrast."""
    text = str(spec.get("text") or "")
    if not text.strip():
        return img

    w, h = img.size
    font = _resolve_overlay_font(str(spec.get("font_name", "")), int(spec.get("font_size", 14)))
    probe_draw = ImageDraw.Draw(img)
    bbox = probe_draw.textbbox((0, 0), text, font=font)
    ox, oy = bbox[0], bbox[1]
    tw = max(1, bbox[2] - bbox[0])
    th = max(1, bbox[3] - bbox[1])

    margins = max(0, int(spec.get("margins", 0)))
    pos_x = int(spec.get("position_x", 0))
    pos_y = int(spec.get("position_y", 0))
    justify = str(spec.get("justify", "right")).lower()
    align = str(spec.get("align", "bottom")).lower()
    angle = float(spec.get("rotation_angle", 0.0))

    if justify == "left":
        x = float(margins + pos_x)
    elif justify == "center":
        x = (w - tw) / 2.0 + pos_x
    else:  # right
        x = float(w - tw - margins + pos_x)

    if align == "top":
        y = float(margins + pos_y)
    elif align == "center":
        y = (h - th) / 2.0 + pos_y
    else:  # bottom
        y = float(h - th - margins + pos_y)

    base_rgba = img.convert("RGBA")
    if abs(angle) < 0.01:
        fill_rgba = _pick_auto_contrast_rgba(base_rgba, (int(x), int(y), int(x + tw), int(y + th)))
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        draw.text((x - ox, y - oy), text, font=font, fill=fill_rgba)
        composed = Image.alpha_composite(base_rgba, overlay)
    else:
        pad = 4
        # Determine bounding box after rotation by rotating a dummy mask
        tmp_sz = (tw + pad * 2, th + pad * 2)
        rot_probe = Image.new("RGBA", tmp_sz, (0, 0, 0, 0)).rotate(-angle, expand=True, resample=Image.BICUBIC)
        rw, rh = rot_probe.size
        cx = x + tw / 2.0
        cy = y + th / 2.0
        px = int(round(cx - rw / 2.0))
        py = int(round(cy - rh / 2.0))
        fill_rgba = _pick_auto_contrast_rgba(base_rgba, (px, py, px + rw, py + rh))

        stamp = Image.new("RGBA", tmp_sz, (0, 0, 0, 0))
        ImageDraw.Draw(stamp).text((pad - ox, pad - oy), text, font=font, fill=fill_rgba)
        rotated = stamp.rotate(-angle, expand=True, resample=Image.BICUBIC)
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        overlay.paste(rotated, (px, py), rotated)
        composed = Image.alpha_composite(base_rgba, overlay)

    return composed if img.mode == "RGBA" else composed.convert(img.mode)


def _apply_auto_text_overlays(file_paths: list[str], params: dict) -> None:
    """Apply auto-contrast black/white text overlays to generated output files when color == 'auto'."""
    specs: list[dict] = []
    if bool(params.get("overlay_ai_enabled", False)) and str(params.get("overlay_ai_color", "white")).lower() == "auto":
        specs.append({
            "text": params.get("overlay_ai_text", "Created with AI '26"),
            "font_name": params.get("overlay_ai_font", "Caveat-VariableFont_wght.ttf"),
            "font_size": int(params.get("overlay_ai_size", 14)),
            "align": params.get("overlay_ai_align", "bottom"),
            "justify": params.get("overlay_ai_justify", "left"),
            "position_x": int(params.get("overlay_ai_pos_x", 10)),
            "position_y": int(params.get("overlay_ai_pos_y", -15)),
            "rotation_angle": float(params.get("overlay_ai_rotation", 0)),
            "margins": int(params.get("overlay_ai_margins", 0)),
        })
    if bool(params.get("overlay_sig_enabled", True)) and str(params.get("overlay_sig_color", "white")).lower() == "auto":
        specs.append({
            "text": params.get("overlay_sig_text", "thomo.ART"),
            "font_name": params.get("overlay_sig_font", "Caveat-VariableFont_wght.ttf"),
            "font_size": int(params.get("overlay_sig_size", 14)),
            "align": params.get("overlay_sig_align", "bottom"),
            "justify": params.get("overlay_sig_justify", "right"),
            "position_x": int(params.get("overlay_sig_pos_x", -15)),
            "position_y": int(params.get("overlay_sig_pos_y", -15)),
            "rotation_angle": float(params.get("overlay_sig_rotation", 0)),
            "margins": int(params.get("overlay_sig_margins", 0)),
        })
    if not specs:
        return

    seen: set[str] = set()
    for raw_path in file_paths:
        if not raw_path:
            continue
        fpath = os.path.abspath(raw_path)
        if fpath in seen or not os.path.isfile(fpath):
            continue
        seen.add(fpath)
        try:
            with Image.open(fpath) as src:
                fmt = (src.format or "").upper()
                png_info = None
                if fmt == "PNG" and src.info:
                    png_info = PngImagePlugin.PngInfo()
                    for k, v in src.info.items():
                        if isinstance(k, str) and isinstance(v, str):
                            png_info.add_text(k, v)
                out_img = src.copy()

            for spec in specs:
                out_img = _draw_auto_contrast_text(out_img, spec)

            save_kwargs: dict[str, Any] = {}
            if fmt == "PNG":
                if png_info is not None:
                    save_kwargs["pnginfo"] = png_info
            elif fmt in ("JPEG", "JPG"):
                if out_img.mode not in ("RGB", "L"):
                    out_img = out_img.convert("RGB")
                save_kwargs["quality"] = int(params.get("extra_save_quality", 95) or 95)
            elif fmt == "WEBP":
                save_kwargs["quality"] = int(params.get("extra_save_quality", 95) or 95)

            out_img.save(fpath, format=fmt or None, **save_kwargs)
        except Exception as exc:
            print(f"[AutoOverlay] Failed for {fpath}: {exc}")


def scan_output_images(out_dir: str) -> list[tuple[float, str, str]]:
    """Recursively scan out_dir for generated image files.

    Returns a list of (mtime, rel_path_unix, full_path) sorted newest-first.
    """
    results: list[tuple[float, str, str]] = []
    if not out_dir or not os.path.isdir(out_dir):
        return results
    abs_out = os.path.normcase(os.path.abspath(out_dir))
    excluded_dirs: set[str] = set()
    try:
        cfg = load_config()
        for key in ("image_edit_output_dir", "video_output_dir", "music_output_dir"):
            sub = str(cfg.get(key) or "").strip()
            if not sub:
                continue
            abs_sub = os.path.normcase(os.path.abspath(sub))
            if abs_sub != abs_out and _is_path_within(out_dir, sub):
                excluded_dirs.add(abs_sub)
    except Exception:
        pass
    excluded_names = {
        "_obvpm",
        "ta_h3twopass",
        "ta_h3scenes",
        "ta_videomaker",
        "ta_lipsync",
        "h3-director-resume",
        "vrgdg_temp",
        "__pycache__",
    }
    for root, dirs, filenames in os.walk(out_dir):
        dirs[:] = [
            d for d in dirs
            if not d.startswith(".")
            and d.lower() not in excluded_names
            and os.path.normcase(os.path.abspath(os.path.join(root, d))) not in excluded_dirs
        ]
        for name in filenames:
            if name.lower().endswith(IMAGE_EXTENSIONS):
                full_path = os.path.join(root, name)
                try:
                    mtime = os.path.getmtime(full_path)
                    rel_path = os.path.relpath(full_path, out_dir).replace("\\", "/")
                    results.append((mtime, rel_path, full_path))
                except Exception:
                    pass
    results.sort(key=lambda x: x[0], reverse=True)
    return results


def _clean_asset_basename(val: Any) -> str:
    if not isinstance(val, str):
        return ""
    s = val.replace("\\", "/").strip()
    if not s:
        return ""
    s = s.split("/")[-1]
    return os.path.splitext(s)[0]


def _extract_inline_loras(text: str) -> list[dict]:
    if not text:
        return []
    out = []
    seen = set()
    for m in re.finditer(r"<lora:([^:>]+)(?::([^:>]+))?(?::[^>]+)?>", text, re.IGNORECASE):
        name = _clean_asset_basename(m.group(1))
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        try:
            w = round(float(m.group(2)), 2) if m.group(2) is not None else 1.0
        except Exception:
            w = 1.0
        if w == 0.0:
            continue
        out.append({"name": name, "weight": w})
    return out


def _resolve_text_input(pdata: dict, val, depth: int = 0, visited: set | None = None) -> str:
    """Recursively resolve a ComfyUI API prompt text input or wire [node_id, slot]."""
    if depth > 10:
        return ""
    if isinstance(val, str):
        return val.strip()
    if not (isinstance(val, list) and len(val) >= 1):
        return ""
    nid = str(val[0])
    if visited is None:
        visited = set()
    if nid in visited:
        return ""
    visited.add(nid)
    node = pdata.get(nid)
    if not isinstance(node, dict):
        return ""
    ct = node.get("class_type", "")
    inp = node.get("inputs", {})
    if ct in ("PrimitiveStringMultiline", "PrimitiveString", "String"):
        v = inp.get("value", inp.get("text", inp.get("string", "")))
        return v.strip() if isinstance(v, str) else ""
    if ct == "Text Concatenate":
        delim = inp.get("delimiter", ", ")
        if not isinstance(delim, str):
            delim = ", "
        parts = []
        for key in sorted(k for k in inp if k.startswith("text_")):
            part = _resolve_text_input(pdata, inp[key], depth + 1, set(visited))
            if part:
                parts.append(part)
        return delim.join(parts).strip()
    if ct == "ShowText|pysssss":
        for key in ("text_0", "text"):
            if key in inp:
                res = _resolve_text_input(pdata, inp[key], depth + 1, set(visited))
                if res:
                    return res
        return ""
    for key in ("text", "string", "value", "positive_prompt"):
        if key in inp:
            res = _resolve_text_input(pdata, inp[key], depth + 1, set(visited))
            if res:
                return res
    return ""


def extract_image_metadata(img_path: str) -> dict:
    meta = {
        "positive_prompt": "",
        "additional_prompt": "",
        "negative_prompt": "",
        "seed": None,
        "model": "",
        "sampler": "",
        "scheduler": "",
        "steps": None,
        "cfg": None,
        "vae": "",
        "loras": [],
        "has_workflow": False,
    }
    is_generated_only = False
    prefer_sidecar_pos = False
    hub_pos = ""
    has_comfy_prompt = False
    inactive_loras: set[str] = set()
    # 1. Prioritize embedded PNG/WebP metadata (contains clean TAPromptHub inputs without concatenated tags)
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageStat, PngImagePlugin
        with Image.open(img_path) as im:
            raw_prompt = im.info.get("prompt")
            raw_workflow = im.info.get("workflow")
            raw_params = im.info.get("parameters")
            if raw_prompt or raw_workflow or raw_params:
                meta["has_workflow"] = True

            if raw_prompt and isinstance(raw_prompt, str):
                pdata = json.loads(raw_prompt)
                has_comfy_prompt = isinstance(pdata, dict)
                ctrl_mode = ""
                llm_active = False
                for n in pdata.values():
                    if not isinstance(n, dict):
                        continue
                    ct = n.get("class_type")
                    if ct == "TAPromptController":
                        ctrl_mode = str(n.get("inputs", {}).get("mode", "")).strip()
                    elif ct == "TASmartLLM" and bool(n.get("inputs", {}).get("llm_enable")):
                        llm_active = True

                is_generated_only = (ctrl_mode == "Generated Only") or (llm_active and ctrl_mode != "Manual Only")
                prefer_sidecar_pos = bool((ctrl_mode and ctrl_mode != "Manual Only") or llm_active)
                hub_pos = ""

                for n in pdata.values():
                    if isinstance(n, dict) and n.get("class_type") == "TAPromptHub":
                        inp = n.get("inputs", {})
                        pos = inp.get("positive_prompt")
                        add_p = inp.get("additional_prompt")
                        neg = inp.get("negative_prompt")
                        if isinstance(pos, str) and pos.strip():
                            hub_pos = pos.strip()
                        if isinstance(add_p, str) and add_p.strip():
                            meta["additional_prompt"] = add_p.strip()
                        if isinstance(neg, str) and neg.strip():
                            meta["negative_prompt"] = neg.strip()
                        break

                if not prefer_sidecar_pos and hub_pos:
                    meta["positive_prompt"] = hub_pos

                if not prefer_sidecar_pos and not meta["positive_prompt"]:
                    # Prefer KSampler positive/negative conditioning links when available
                    for n in pdata.values():
                        if not isinstance(n, dict):
                            continue
                        ct = n.get("class_type", "")
                        if "KSampler" in ct or ct in ("SamplerCustom", "SamplerCustomAdvanced"):
                            inp = n.get("inputs", {})
                            for cond_key, meta_key in (("positive", "positive_prompt"), ("negative", "negative_prompt")):
                                if meta[meta_key]:
                                    continue
                                ref = inp.get(cond_key)
                                if isinstance(ref, list) and len(ref) >= 1:
                                    cn = pdata.get(str(ref[0]))
                                    if isinstance(cn, dict) and "text" in cn.get("inputs", {}):
                                        resolved = _resolve_text_input(pdata, cn["inputs"]["text"])
                                        if resolved:
                                            meta[meta_key] = resolved
                            if meta["positive_prompt"]:
                                break

                if not prefer_sidecar_pos and not meta["positive_prompt"]:
                    for n in pdata.values():
                        if isinstance(n, dict) and n.get("class_type") == "CLIPTextEncode":
                            txt = _resolve_text_input(pdata, n.get("inputs", {}).get("text"))
                            if txt:
                                meta["positive_prompt"] = txt
                                break

                # Extract seed (prefer easy seed node or any integer seed)
                for nid, n in pdata.items():
                    if n.get("class_type") == "easy seed":
                        s = n.get("inputs", {}).get("seed")
                        if isinstance(s, (int, float)):
                            meta["seed"] = int(s)
                            break
                if meta["seed"] is None:
                    for nid, n in pdata.items():
                        inp = n.get("inputs", {})
                        s = inp.get("seed") if "seed" in inp else inp.get("noise_seed")
                        if isinstance(s, (int, float)):
                            meta["seed"] = int(s)
                            break

                # Extract model (prefer TAModelPreset, fallback to CheckpointLoader/UNETLoader)
                for nid, n in pdata.items():
                    if n.get("class_type") == "TAModelPreset":
                        meta["model"] = n.get("inputs", {}).get("preset", "")
                        break
                if not meta["model"]:
                    for nid, n in pdata.items():
                        ct = n.get("class_type", "")
                        inp = n.get("inputs", {})
                        if ct in ("CheckpointLoaderSimple", "CheckpointLoader", "UNETLoader", "UnetLoaderGGUF", "CheckpointLoaderNF4", "DiffusionModelLoader"):
                            cand = inp.get("ckpt_name") or inp.get("unet_name") or ""
                            if isinstance(cand, str) and cand.strip():
                                meta["model"] = _clean_asset_basename(cand)
                                break

                # Extract sampler, scheduler, steps, cfg
                for nid, n in pdata.items():
                    ct = n.get("class_type", "")
                    inp = n.get("inputs", {})
                    if "KSampler" in ct or ct in ("SamplerCustom", "SamplerCustomAdvanced"):
                        if not meta["sampler"] and isinstance(inp.get("sampler_name"), str):
                            meta["sampler"] = inp["sampler_name"]
                        if not meta["scheduler"] and isinstance(inp.get("scheduler"), str):
                            meta["scheduler"] = inp["scheduler"]
                        if meta["steps"] is None and isinstance(inp.get("steps"), (int, float)):
                            meta["steps"] = int(inp["steps"])
                        if meta["cfg"] is None and isinstance(inp.get("cfg"), (int, float)):
                            meta["cfg"] = round(float(inp["cfg"]), 2)
                        if meta["sampler"] or meta["steps"] is not None:
                            break

                # Fallback: resolve TASamplerPreset when KSampler/TAKSampler links to a preset node
                if meta["steps"] is None or not meta["sampler"] or meta["cfg"] is None:
                    preset_name = ""
                    for nid, n in pdata.items():
                        if isinstance(n, dict) and n.get("class_type") == "TASamplerPreset":
                            preset_name = str(n.get("inputs", {}).get("preset", "") or "").strip()
                            if preset_name:
                                break
                    if preset_name:
                        sp_data = None
                        try:
                            with urllib.request.urlopen(f"{COMFY_URL.rstrip('/')}/api/ta_sampler_presets/list", timeout=1.5) as resp:
                                sp_list = json.loads(resp.read().decode("utf-8"))
                            if isinstance(sp_list, list):
                                for sp in sp_list:
                                    if isinstance(sp, dict) and str(sp.get("name", "")).strip().lower() == preset_name.lower():
                                        sp_data = sp
                                        break
                        except Exception:
                            pass
                        if sp_data is None:
                            for k_sp, v_sp in DEFAULT_SAMPLER_PRESETS.items():
                                if k_sp.strip().lower() == preset_name.lower():
                                    sp_data = v_sp
                                    break
                        if isinstance(sp_data, dict):
                            if not meta["sampler"] and isinstance(sp_data.get("sampler_name"), str):
                                meta["sampler"] = sp_data["sampler_name"]
                            if not meta["scheduler"] and isinstance(sp_data.get("scheduler"), str):
                                meta["scheduler"] = sp_data["scheduler"]
                            if meta["steps"] is None and isinstance(sp_data.get("steps"), (int, float)):
                                meta["steps"] = int(sp_data["steps"])
                            if meta["cfg"] is None and isinstance(sp_data.get("cfg"), (int, float)):
                                meta["cfg"] = round(float(sp_data["cfg"]), 2)

                # Extract VAE
                for nid, n in pdata.items():
                    if n.get("class_type") == "VAELoader":
                        v = n.get("inputs", {}).get("vae_name")
                        if isinstance(v, str) and v.strip():
                            meta["vae"] = _clean_asset_basename(v)
                            break

                # Extract LoRAs from loader nodes
                seen_loras = set()
                for nid, n in pdata.items():
                    ct = n.get("class_type", "")
                    inp = n.get("inputs", {})
                    if "LoraLoader" in ct:
                        lname = _clean_asset_basename(inp.get("lora_name", ""))
                        w = inp.get("strength_model", inp.get("strength", 1.0))
                        wc = inp.get("strength_clip", w)
                        try:
                            wf = round(float(w), 2)
                        except Exception:
                            wf = 1.0
                        try:
                            wcf = round(float(wc), 2)
                        except Exception:
                            wcf = wf
                        if wf == 0.0 and wcf == 0.0:
                            if lname:
                                inactive_loras.add(lname.lower())
                            continue
                        if lname and lname.lower() not in seen_loras:
                            seen_loras.add(lname.lower())
                            meta["loras"].append({"name": lname, "weight": wf})
                    elif "Power Lora Loader" in ct:
                        for k, v in inp.items():
                            if k.startswith("lora_") and isinstance(v, dict):
                                lname = _clean_asset_basename(v.get("lora", ""))
                                try:
                                    wf = round(float(v.get("strength", 1.0)), 2)
                                except Exception:
                                    wf = 1.0
                                try:
                                    w2 = round(float(v.get("strengthTwo", wf)), 2)
                                except Exception:
                                    w2 = wf
                                if not v.get("on", True) or (wf == 0.0 and w2 == 0.0):
                                    if lname:
                                        inactive_loras.add(lname.lower())
                                    continue
                                if lname and lname.lower() not in seen_loras:
                                    seen_loras.add(lname.lower())
                                    meta["loras"].append({"name": lname, "weight": wf})
                    elif "Lora Loader (LoraManager)" in ct:
                        l_list = inp.get("loras")
                        if isinstance(l_list, dict) and "__value__" in l_list:
                            l_list = l_list["__value__"]
                        if isinstance(l_list, list):
                            for v in l_list:
                                if not isinstance(v, dict):
                                    continue
                                lname = _clean_asset_basename(v.get("name", "") or v.get("lora", ""))
                                if not lname:
                                    continue
                                try:
                                    wf = round(float(v.get("strength", 1.0)), 2)
                                except Exception:
                                    wf = 1.0
                                try:
                                    wcf = round(float(v.get("clipStrength", wf)), 2)
                                except Exception:
                                    wcf = wf
                                if not v.get("active", True) or (wf == 0.0 and wcf == 0.0):
                                    inactive_loras.add(lname.lower())
                                    continue
                                if lname.lower() not in seen_loras:
                                    seen_loras.add(lname.lower())
                                    meta["loras"].append({"name": lname, "weight": wf})
                        else:
                            l_txt = inp.get("text")
                            if isinstance(l_txt, str) and "<lora:" in l_txt:
                                for il in _extract_inline_loras(l_txt):
                                    if il["name"].lower() not in seen_loras and il["name"].lower() not in inactive_loras:
                                        seen_loras.add(il["name"].lower())
                                        meta["loras"].append(il)

            elif raw_params and isinstance(raw_params, str):
                # Fallback: A1111 / Forge parameters text
                lines = raw_params.strip().splitlines()
                neg_idx = next((i for i, l in enumerate(lines) if l.startswith("Negative prompt:")), None)
                steps_idx = next((i for i, l in enumerate(lines) if "Steps:" in l and ("Sampler:" in l or "Seed:" in l)), None)
                pos_end = neg_idx if neg_idx is not None else (steps_idx if steps_idx is not None else len(lines))
                meta["positive_prompt"] = "\n".join(lines[:pos_end]).strip()
                if neg_idx is not None:
                    neg_end = steps_idx if steps_idx is not None else len(lines)
                    neg_text = "\n".join(lines[neg_idx:neg_end]).replace("Negative prompt:", "", 1).strip()
                    meta["negative_prompt"] = neg_text
                if steps_idx is not None:
                    kv_line = lines[steps_idx]
                    m = re.search(r"Steps:\s*(\d+)", kv_line)
                    if m:
                        meta["steps"] = int(m.group(1))
                    m = re.search(r"Sampler:\s*([^,]+)", kv_line)
                    if m:
                        meta["sampler"] = m.group(1).strip()
                    m = re.search(r"Schedule type:\s*([^,]+)", kv_line)
                    if m:
                        meta["scheduler"] = m.group(1).strip()
                    m = re.search(r"CFG scale:\s*([\d.]+)", kv_line)
                    if m:
                        meta["cfg"] = round(float(m.group(1)), 2)
                    m = re.search(r"Seed:\s*(\d+)", kv_line)
                    if m:
                        meta["seed"] = int(m.group(1))
                    m = re.search(r"Model:\s*([^,]+)", kv_line)
                    if m:
                        meta["model"] = m.group(1).strip()
    except Exception:
        pass

    # 2. Read sidecar .txt file (standard for TASaveImageWithPrompt) when LLM/Generated prompt is active or positive_prompt is missing
    if prefer_sidecar_pos or not meta["positive_prompt"]:
        txt_path = os.path.splitext(img_path)[0] + ".txt"
        if os.path.isfile(txt_path):
            try:
                with open(txt_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                m_pos = re.search(r"POSITIVE PROMPT:\s*\n(.*?)(?=\nNEGATIVE PROMPT:|\n=+|\Z)", content, re.DOTALL)
                if m_pos:
                    raw_pos = m_pos.group(1).strip()
                    # Clean out workflow-added additional_prompt or boilerplate if present
                    if meta["additional_prompt"] and raw_pos.endswith(meta["additional_prompt"]):
                        raw_pos = raw_pos[: -len(meta["additional_prompt"])].strip()
                    raw_pos = re.sub(r",\s*This image is a masterpiece\. The subject is sharply depicted with outstanding detail\.?", "", raw_pos, flags=re.IGNORECASE)
                    meta["positive_prompt"] = raw_pos.strip(" ,")
                    meta["has_workflow"] = True
                if not meta["negative_prompt"]:
                    m_neg = re.search(r"NEGATIVE PROMPT:\s*\n(.*?)(?=\n=+|\Z)", content, re.DOTALL)
                    if m_neg:
                        meta["negative_prompt"] = m_neg.group(1).strip()
            except Exception:
                pass

    # If Prompt Controller is in a combined mode without a sidecar .txt, fall back to TAPromptHub
    if not meta["positive_prompt"] and hub_pos and not is_generated_only:
        meta["positive_prompt"] = hub_pos

    # Merge inline <lora:...> tags only for non-ComfyUI prompts (e.g. A1111/Forge);
    # ComfyUI does not execute <lora:...> tags inside positive_prompt / TAPromptHub.
    if meta["positive_prompt"] and not has_comfy_prompt:
        existing_l = {l["name"].lower() for l in meta["loras"]}
        for il in _extract_inline_loras(meta["positive_prompt"]):
            if il["name"].lower() not in existing_l and il["name"].lower() not in inactive_loras:
                meta["loras"].append(il)
                existing_l.add(il["name"].lower())

    return meta


_CIVITAI_HASH_LOCK = threading.Lock()
_CIVITAI_HASH_INFLIGHT: set[str] = set()
_EXPORTED_CIVITAI_PATHS: set[str] = set()
_LAST_CIVITAI_EXPORT_DIR: str = ""
_COMFY_TO_A1111_SAMPLERS = {
    "euler": "Euler",
    "euler_ancestral": "Euler a",
    "heun": "Heun",
    "heunpp2": "HeunPP2",
    "dpm_2": "DPM2",
    "dpm_2_ancestral": "DPM2 a",
    "lms": "LMS",
    "dpm_fast": "DPM fast",
    "dpm_adaptive": "DPM adaptive",
    "dpmpp_2s_ancestral": "DPM++ 2S a",
    "dpmpp_sde": "DPM++ SDE",
    "dpmpp_sde_gpu": "DPM++ SDE",
    "dpmpp_2m": "DPM++ 2M",
    "dpmpp_2m_sde": "DPM++ 2M SDE",
    "dpmpp_2m_sde_gpu": "DPM++ 2M SDE",
    "dpmpp_3m_sde": "DPM++ 3M SDE",
    "dpmpp_3m_sde_gpu": "DPM++ 3M SDE",
    "ddim": "DDIM",
    "uni_pc": "UniPC",
    "uni_pc_bh2": "UniPC",
    "lcm": "LCM",
    "ipndm": "IPNDM",
    "deis": "DEIS",
    "res_multistep": "RES Multistep",
    "er_sde": "ER SDE",
}


_WSL_MODEL_DIRS_LOCK = threading.Lock()
_WSL_MODEL_DIRS_CACHE: tuple[float, list[str]] = (0.0, [])


def _candidate_model_base_dirs() -> list[str]:
    """Return candidate local directories containing ComfyUI model subfolders."""
    global _WSL_MODEL_DIRS_CACHE
    cfg = load_config()
    bases: list[str] = []

    def _add_base(path_str: str):
        p = str(path_str or "").strip()
        if not p or not os.path.isdir(p):
            return
        norm = os.path.normpath(p)
        # Never scan a filesystem/drive root (e.g. "E:\" or "/")
        _, tail = os.path.splitdrive(norm)
        if tail in ("", "\\", "/"):
            return
        if norm not in bases:
            bases.append(norm)

    extra_dir = str(cfg.get("extra_models_dir", "") or "").strip()
    if extra_dir:
        _add_base(os.path.join(extra_dir, "models"))
        _add_base(extra_dir)

    comfy_dir = str(cfg.get("comfy_dir", "") or "").strip()
    if comfy_dir:
        _add_base(os.path.join(comfy_dir, "models"))
        _add_base(comfy_dir)

    out_dir = get_output_dir()
    if out_dir and os.path.isdir(out_dir):
        comfy_root = os.path.dirname(os.path.abspath(out_dir))
        _add_base(os.path.join(comfy_root, "models"))

    def _wsl_to_win_path(p_str: str) -> str:
        s = str(p_str or "").strip()
        if not s:
            return ""
        m = re.match(r"^/mnt/([a-zA-Z])/(.*)$", s)
        if m:
            return f"{m.group(1).upper()}:\\{m.group(2).replace('/', os.sep)}"
        if s.startswith("/") and sys.platform == "win32":
            try:
                res = subprocess.run(
                    ["wsl", "wslpath", "-w", s],
                    capture_output=True, text=True, timeout=3, creationflags=_NO_WINDOW_FLAGS,
                )
                if res.returncode == 0 and res.stdout.strip():
                    return res.stdout.strip()
            except Exception:
                pass
        return s

    def _ingest_yaml_text(yaml_text: str, is_wsl_yaml: bool) -> list[str]:
        found: list[str] = []
        if not yaml_text:
            return found
        sections = StudioHandler._parse_extra_model_paths_yaml_text(yaml_text)
        for sec in sections:
            bp_raw = sec.get("base_path", "")
            bp = _wsl_to_win_path(bp_raw) if (is_wsl_yaml or bp_raw.startswith("/")) else bp_raw
            if bp:
                found.extend([os.path.join(bp, "models"), bp])
            for k, v in (sec.get("keys") or {}).items():
                if k in ("checkpoints", "unet", "diffusion_models", "loras"):
                    for line in str(v or "").splitlines():
                        sub = line.strip()
                        if not sub:
                            continue
                        p_win = _wsl_to_win_path(sub) if sub.startswith("/") else (
                            os.path.normpath(os.path.join(bp, sub)) if bp else ""
                        )
                        if not p_win:
                            continue
                        base_lower = os.path.basename(p_win).lower()
                        if base_lower == k or (k == "loras" and base_lower == "lora"):
                            found.append(os.path.dirname(p_win))
                        elif k != "loras":
                            found.append(p_win)
        return found

    if comfy_dir:
        yc = os.path.join(comfy_dir, "extra_model_paths.yaml")
        if os.path.isfile(yc):
            try:
                with open(yc, "r", encoding="utf-8") as f:
                    for p in _ingest_yaml_text(f.read(), False):
                        _add_base(p)
            except Exception:
                pass

    # Auto-detect running ComfyUI root (Windows or WSL) using StudioHandler._resolve_comfy_paths
    now = time.time()
    with _WSL_MODEL_DIRS_LOCK:
        cached_ts, cached_wsl_dirs = _WSL_MODEL_DIRS_CACHE
    if (now - cached_ts) < 60.0 and cached_wsl_dirs:
        for p in cached_wsl_dirs:
            _add_base(p)
        return bases

    detected_extra: list[str] = []
    try:
        paths = StudioHandler._resolve_comfy_paths(cfg)
        c_root = str(paths.get("comfy_root", "") or "").strip()
        is_wsl = bool(paths.get("is_wsl"))
        if c_root:
            if is_wsl and sys.platform == "win32":
                win_models = _wsl_to_win_path(f"{c_root.rstrip('/')}/models")
                if win_models:
                    detected_extra.append(win_models)
                wsl_yaml = f"{c_root.rstrip('/')}/extra_model_paths.yaml"
                res = subprocess.run(
                    ["wsl", "bash", "-c", f"test -f {shlex.quote(wsl_yaml)} && cat {shlex.quote(wsl_yaml)}"],
                    capture_output=True, text=True, timeout=4, creationflags=_NO_WINDOW_FLAGS,
                )
                if res.returncode == 0 and res.stdout:
                    detected_extra.extend(_ingest_yaml_text(res.stdout, True))
            else:
                detected_extra.append(os.path.join(c_root, "models"))
                win_yaml = os.path.join(c_root, "extra_model_paths.yaml")
                if os.path.isfile(win_yaml):
                    with open(win_yaml, "r", encoding="utf-8") as f:
                        detected_extra.extend(_ingest_yaml_text(f.read(), False))
        elif is_wsl and sys.platform == "win32":
            # Fallback if ComfyUI is not currently running: inspect common WSL ComfyUI paths
            res = subprocess.run(
                ["wsl", "bash", "-c", "for d in ~/ComfyUI ~/comfyui; do test -f \"$d/extra_model_paths.yaml\" && cat \"$d/extra_model_paths.yaml\" && break; done"],
                capture_output=True, text=True, timeout=4, creationflags=_NO_WINDOW_FLAGS,
            )
            if res.returncode == 0 and res.stdout:
                detected_extra.extend(_ingest_yaml_text(res.stdout, True))
    except Exception:
        pass

    valid_extra: list[str] = []
    for p in detected_extra:
        if p and os.path.isdir(p):
            norm = os.path.normpath(p)
            if norm not in valid_extra:
                valid_extra.append(norm)
            _add_base(norm)
    with _WSL_MODEL_DIRS_LOCK:
        _WSL_MODEL_DIRS_CACHE = (now, valid_extra)

    return bases


def _find_local_asset_file(asset_name: str, subdirs: tuple[str, ...]) -> str | None:
    """Locate a local model/LoRA file by name across known model directories."""
    raw = str(asset_name or "").strip().replace("\\", "/")
    if not raw:
        return None
    base_name = raw.split("/")[-1]
    stem = os.path.splitext(base_name)[0].lower()
    exts = (".safetensors", ".ckpt", ".pt", ".gguf", ".sft", ".bin")

    for base_dir in _candidate_model_base_dirs():
        for sub in subdirs:
            sub_dir = os.path.join(base_dir, sub)
            if not os.path.isdir(sub_dir):
                continue
            direct = os.path.normpath(os.path.join(sub_dir, raw.replace("/", os.sep)))
            if os.path.isfile(direct):
                return direct
            if not os.path.splitext(direct)[1]:
                for ext in exts:
                    if os.path.isfile(direct + ext):
                        return direct + ext
            base_depth = sub_dir.rstrip(os.sep).count(os.sep)
            seen_count = 0
            for root, dirs, files in os.walk(sub_dir, followlinks=False):
                if root.rstrip(os.sep).count(os.sep) - base_depth >= 3:
                    dirs[:] = []
                for fname in files:
                    seen_count += 1
                    fl = fname.lower()
                    if fl == base_name.lower() or os.path.splitext(fl)[0] == stem:
                        return os.path.join(root, fname)
                    if seen_count >= 5000:
                        break
                if seen_count >= 5000:
                    break
    return None


def _get_autov2_hash(file_path: str | None, cache_only: bool = False) -> str:
    """Compute (and cache) the 10-char AutoV2 SHA256 hash used by Civitai."""
    if not file_path or not os.path.isfile(file_path):
        return ""
    try:
        st = os.stat(file_path)
    except OSError:
        return ""
    norm_key = os.path.normcase(os.path.abspath(file_path))
    cache_path = os.path.join(DATA_ROOT, "civitai_hash_cache.json")

    with _CIVITAI_HASH_LOCK:
        cache: dict[str, Any] = {}
        if os.path.isfile(cache_path):
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        cache = loaded
            except Exception:
                cache = {}
        entry = cache.get(norm_key)
        if isinstance(entry, dict) and entry.get("size") == st.st_size and entry.get("mtime_ns") == st.st_mtime_ns:
            cached_hash = str(entry.get("autov2", "") or "")
            if cached_hash:
                return cached_hash

    if cache_only:
        return ""

    with _CIVITAI_HASH_LOCK:
        if norm_key in _CIVITAI_HASH_INFLIGHT:
            return ""
        _CIVITAI_HASH_INFLIGHT.add(norm_key)

    autov2 = ""
    try:
        # If file resides inside WSL (\\wsl.localhost\...), native `wsl sha256sum` is orders of magnitude faster than 9P
        if sys.platform == "win32" and (file_path.startswith("\\\\wsl.localhost\\") or file_path.startswith("\\\\wsl$\\")):
            parts = file_path.split("\\")
            if len(parts) > 4:
                linux_path = "/" + "/".join(parts[4:])
                try:
                    res = subprocess.run(
                        ["wsl", "sha256sum", linux_path],
                        capture_output=True, text=True, timeout=300, creationflags=_NO_WINDOW_FLAGS,
                    )
                    if res.returncode == 0 and res.stdout.strip():
                        autov2 = res.stdout.strip().split()[0][:10]
                except Exception:
                    autov2 = ""

        if not autov2:
            h = hashlib.sha256()
            with open(file_path, "rb") as f:
                while True:
                    chunk = f.read(16 * 1024 * 1024)
                    if not chunk:
                        break
                    h.update(chunk)
            autov2 = h.hexdigest()[:10]
    except OSError:
        autov2 = ""
    finally:
        with _CIVITAI_HASH_LOCK:
            _CIVITAI_HASH_INFLIGHT.discard(norm_key)

    if not autov2:
        return ""

    with _CIVITAI_HASH_LOCK:
        cache = {}
        if os.path.isfile(cache_path):
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        cache = loaded
            except Exception:
                cache = {}
        cache[norm_key] = {"size": st.st_size, "mtime_ns": st.st_mtime_ns, "autov2": autov2}
        try:
            os.makedirs(DATA_ROOT, exist_ok=True)
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(cache, f, indent=2)
        except Exception:
            pass
    return autov2


def _resolve_model_filename_from_image(img_path: str, meta: dict) -> str:
    """Resolve the underlying checkpoint/unet filename from embedded prompt JSON or presets."""
    try:
        with Image.open(img_path) as im:
            raw_prompt = im.info.get("prompt")
        if raw_prompt and isinstance(raw_prompt, str):
            pdata = json.loads(raw_prompt)
            for n in pdata.values():
                if not isinstance(n, dict):
                    continue
                ct = n.get("class_type", "")
                inp = n.get("inputs", {})
                if ct in ("CheckpointLoaderSimple", "CheckpointLoader", "UNETLoader", "UnetLoaderGGUF", "CheckpointLoaderNF4", "DiffusionModelLoader"):
                    cand = inp.get("ckpt_name") or inp.get("unet_name") or inp.get("model_name") or inp.get("gguf_name") or ""
                    if isinstance(cand, str) and cand.strip():
                        return cand.strip()
    except Exception:
        pass

    model_name = str(meta.get("model", "") or "").strip()
    if model_name:
        def _extract_from_preset_list(plist: list) -> str:
            for p in plist:
                if isinstance(p, dict) and str(p.get("name", "")).strip().lower() == model_name.lower():
                    for k in ("model_file", "unet_name", "ckpt_name", "model_name", "gguf_name", "diffusion_model", "file"):
                        v = p.get(k)
                        if isinstance(v, str) and v.strip():
                            return re.sub(r"^\[[A-Za-z0-9_]+\]\s*", "", v.strip())
            return ""

        try:
            with urllib.request.urlopen(f"{COMFY_URL.rstrip('/')}/api/ta_model_presets/list", timeout=1.5) as resp:
                live_list = json.loads(resp.read().decode("utf-8"))
            if isinstance(live_list, list):
                hit = _extract_from_preset_list(live_list)
                if hit:
                    return hit
        except Exception:
            pass

        presets_cache = os.path.join(DATA_ROOT, "model_presets_cache.json")
        if os.path.isfile(presets_cache):
            try:
                with open(presets_cache, "r", encoding="utf-8") as f:
                    plist = json.load(f)
                if isinstance(plist, list):
                    hit = _extract_from_preset_list(plist)
                    if hit:
                        return hit
            except Exception:
                pass

        hit = _extract_from_preset_list(DEFAULT_MODEL_PRESETS)
        if hit:
            return hit
    return re.sub(r"^\[[A-Za-z0-9_]+\]\s*", "", model_name)


def build_civitai_parameters_text(
    img_path: str,
    meta: dict | None = None,
    compute_hashes: bool = True,
    cached_hashes_only: bool = False,
) -> dict:
    """Build an AUTOMATIC1111-compatible parameters string for Civitai metadata ingestion."""
    if meta is None:
        meta = extract_image_metadata(img_path)

    width, height = 0, 0
    try:
        with Image.open(img_path) as im:
            width, height = im.size
    except Exception:
        pass

    pos_parts: list[str] = []
    pos = str(meta.get("positive_prompt", "") or "").strip().rstrip(" ,")
    add_p = str(meta.get("additional_prompt", "") or "").strip().lstrip(" ,")
    if pos:
        pos_parts.append(pos)
    if add_p and add_p not in pos:
        pos_parts.append(add_p)
    pos_text = ", ".join(pos_parts)

    loras = meta.get("loras") or []
    lora_hashes: dict[str, str] = {}
    hash_pending = False
    for l_item in loras:
        if not isinstance(l_item, dict):
            continue
        lname = str(l_item.get("name", "") or "").strip()
        if not lname:
            continue
        lstem = os.path.splitext(os.path.basename(lname.replace("\\", "/")))[0]
        weight = l_item.get("weight", 1.0)
        if f"<lora:{lstem}:" not in pos_text.lower() and f"<lora:{lname}:" not in pos_text.lower():
            pos_text = f"{pos_text} <lora:{lstem}:{weight}>".strip()
        if compute_hashes:
            lfile = _find_local_asset_file(lname, ("loras",))
            if lfile:
                lhash = _get_autov2_hash(lfile, cache_only=cached_hashes_only)
                if lhash:
                    lora_hashes[lstem] = lhash
                elif cached_hashes_only:
                    hash_pending = True

    neg_text = str(meta.get("negative_prompt", "") or "").strip()

    model_display = str(meta.get("model", "") or "").strip()
    model_file = _resolve_model_filename_from_image(img_path, meta)
    model_stem = os.path.splitext(os.path.basename(model_file.replace("\\", "/")))[0] if model_file else model_display
    model_hash = ""
    if compute_hashes and model_file:
        mpath = _find_local_asset_file(model_file, ("checkpoints", "unet", "diffusion_models"))
        if mpath:
            model_hash = _get_autov2_hash(mpath, cache_only=cached_hashes_only)
            if not model_hash and cached_hashes_only:
                hash_pending = True

    kv_parts: list[str] = []
    if meta.get("steps") is not None:
        kv_parts.append(f"Steps: {int(meta['steps'])}")
    sampler_raw = str(meta.get("sampler", "") or "").strip()
    if sampler_raw:
        sampler_disp = _COMFY_TO_A1111_SAMPLERS.get(sampler_raw.lower(), sampler_raw)
        kv_parts.append(f"Sampler: {sampler_disp}")
    scheduler_raw = str(meta.get("scheduler", "") or "").strip()
    if scheduler_raw:
        kv_parts.append(f"Schedule type: {scheduler_raw}")
    if meta.get("cfg") is not None:
        kv_parts.append(f"CFG scale: {meta['cfg']}")
    if meta.get("seed") is not None:
        kv_parts.append(f"Seed: {int(meta['seed'])}")
    if width and height:
        kv_parts.append(f"Size: {width}x{height}")
    if model_hash:
        kv_parts.append(f"Model hash: {model_hash}")
    if model_stem or model_display:
        kv_parts.append(f"Model: {model_stem or model_display}")
    if lora_hashes:
        lh_str = ", ".join(f"{k}: {v}" for k, v in lora_hashes.items())
        kv_parts.append(f'Lora hashes: "{lh_str}"')
    kv_parts.append(f"Version: tA-Studio-Cockpit {APP_VERSION}")

    lines: list[str] = [pos_text] if pos_text else []
    if neg_text:
        lines.append(f"Negative prompt: {neg_text}")
    if kv_parts:
        lines.append(", ".join(kv_parts))

    return {
        "parameters": "\n".join(lines).strip(),
        "meta": meta,
        "width": width,
        "height": height,
        "model_name": model_stem or model_display,
        "model_file": model_file,
        "model_hash": model_hash,
        "lora_hashes": lora_hashes,
        "hash_pending": hash_pending,
        "has_workflow": bool(meta.get("has_workflow")),
    }


def embed_civitai_parameters_in_png(
    src_path: str,
    parameters_text: str,
    keep_workflow: bool = True,
    dst_path: str | None = None,
) -> bytes:
    """Write A1111 parameters text into a PNG (preserving ComfyUI chunks if keep_workflow=True)."""
    with Image.open(src_path) as src:
        fmt = (src.format or "").upper()
        png_info = PngImagePlugin.PngInfo()
        if keep_workflow and fmt == "PNG" and src.info:
            for k, v in src.info.items():
                if isinstance(k, str) and isinstance(v, str) and k != "parameters":
                    png_info.add_text(k, v)
        if parameters_text:
            png_info.add_text("parameters", parameters_text)
        out_img = src.copy()
        if out_img.mode not in ("RGB", "RGBA", "L", "LA"):
            out_img = out_img.convert("RGBA" if "A" in out_img.getbands() else "RGB")

    buf = io.BytesIO()
    out_img.save(buf, format="PNG", pnginfo=png_info)
    png_bytes = buf.getvalue()
    if dst_path:
        with open(dst_path, "wb") as f:
            f.write(png_bytes)
    return png_bytes


def _apply_civitai_metadata_to_files(file_paths: list[str], params: dict) -> None:
    """Optionally embed Civitai A1111 parameters into newly generated PNG files."""
    if not (bool(params.get("civitai_auto_embed", False)) or bool(load_config().get("civitai_auto_embed", False))):
        return
    for raw_path in dict.fromkeys(file_paths):
        if not raw_path:
            continue
        fpath = os.path.abspath(raw_path)
        if not fpath.lower().endswith(".png") or not os.path.isfile(fpath):
            continue
        try:
            info = build_civitai_parameters_text(fpath, compute_hashes=True)
            params_txt = info.get("parameters", "")
            if params_txt:
                embed_civitai_parameters_in_png(fpath, params_txt, keep_workflow=True, dst_path=fpath)
        except Exception as exc:
            print(f"[CivitaiMeta] Failed for {fpath}: {exc}")


def get_wt_wsl_profile() -> str | None:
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


class StudioHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def _send_cors_origin_header(self):
        origin = self.headers.get("Origin", "").strip()
        if origin and _is_allowed_origin(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _check_host_header(self) -> bool:
        host_hdr = self.headers.get("Host", "").strip()
        if not host_hdr:
            return True
        try:
            parsed = urllib.parse.urlparse(f"http://{host_hdr}")
        except Exception:
            self.send_json({"error": "Ungültiger Host-Header."}, status=403)
            return False
        if not _is_allowed_host(parsed.hostname or ""):
            self.send_json({"error": "Ungültiger Host-Header."}, status=403)
            return False
        if parsed.port is not None and parsed.port != PORT:
            self.send_json({"error": "Ungültiger Host-Port."}, status=403)
            return False
        return True

    def _check_post_origin(self) -> bool:
        if not self._check_host_header():
            return False
        origin = self.headers.get("Origin", "").strip()
        sec_fetch_site = self.headers.get("Sec-Fetch-Site", "").strip().lower()
        if (origin and not _is_allowed_origin(origin)) or sec_fetch_site == "cross-site":
            self.send_json({"error": "Cross-Origin-Anfrage blockiert."}, status=403)
            return False
        return True

    def do_OPTIONS(self):
        origin = self.headers.get("Origin", "").strip()
        if origin and not _is_allowed_origin(origin):
            self.send_response(403)
            self.end_headers()
            return
        self.send_response(200)
        self._send_cors_origin_header()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Requested-With")
        self.end_headers()

    def do_GET(self):
        if not self._check_host_header():
            return
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/api/"):
            origin = self.headers.get("Origin", "").strip()
            sec_fetch_site = self.headers.get("Sec-Fetch-Site", "").strip().lower()
            if (origin and not _is_allowed_origin(origin)) or sec_fetch_site == "cross-site":
                self.send_json({"error": "Cross-Origin-Anfrage blockiert."}, status=403)
                return

        if path == "/api/status":
            self.handle_status()
            return
        elif path == "/api/hw_monitor":
            self.handle_hw_monitor()
            return
        elif path == "/api/config":
            self.send_json(sanitize_config_for_client(load_config()))
            return
        elif path == "/api/image-edit/models/check":
            self.handle_ie_models_check(urllib.parse.parse_qs(parsed.query))
            return
        elif path == "/api/image-edit/models/download_progress":
            self.handle_ie_models_progress()
            return
        elif path == "/api/history":
            self.handle_history()
            return
        elif path == "/api/image-edit/history":
            self.handle_image_edit_history()
            return
        elif path.startswith("/image-edit-output/"):
            self.handle_image_edit_output_file(path[len("/image-edit-output/"):])
            return
        elif path == "/api/poll_generation":
            query_params = urllib.parse.parse_qs(parsed.query)
            pid = query_params.get("prompt_id", [""])[0]
            with ACTIVE_JOBS_LOCK:
                job = dict(ACTIVE_JOBS.get(pid, {"status": "unknown"}))
            self.send_json(job)
            return
        elif path.startswith("/output/"):
            self.handle_output_file(path[len("/output/"):])
            return
        elif path.startswith("/proxy/comfy/"):
            self.forward_to_comfy("GET", path[len("/proxy/comfy/"):], parsed.query, None)
            return
        elif path.startswith("/ta_model_presets/") or path.startswith("/ta_sampler_presets/"):
            self.forward_to_comfy("GET", path, parsed.query, None)
            return
        elif path == "/api/presets":
            self.handle_presets()
            return
        elif path == "/api/models/catalog":
            _handle_models_catalog(self)
            return
        elif path == "/api/models/download/status":
            _handle_models_download_status(self)
            return
        elif path == "/api/plato_keys":
            self.handle_plato_keys()
            return
        elif path == "/api/plato_keys/download_status":
            self.handle_plato_key_download_status()
            return
        elif path == "/api/comfy/restart_status":
            self.handle_comfy_restart_status()
            return
        elif path == "/api/llm_models":
            self.handle_llm_models()
            return
        elif path == "/api/llm_defaults":
            self.handle_llm_defaults()
            return
        elif path == "/api/check_llm":
            self.handle_check_llm()
            return
        elif path == "/api/check_nodes":
            self.handle_check_nodes()
            return
        elif path == "/api/bg_remove/status":
            self.handle_bg_remove_status()
            return
        elif path == "/api/install_nodes_status":
            self.handle_install_nodes_status()
            return
        elif path == "/api/browse_folder":
            self.handle_browse_folder(parsed.query)
            return
        elif path == "/api/browse_file":
            self.handle_browse_file(parsed.query)
            return
        elif path == "/api/browse_i2i_image":
            self.handle_browse_i2i_image()
            return
        elif path in ("/api/workflow/loras", "/api/loras"):
            self.handle_workflow_loras()
            return
        elif path == "/api/civitai_preview":
            self.handle_civitai_preview(parsed.query)
            return
        elif path == "/api/civitai_hash_status":
            self.handle_civitai_hash_status(parsed.query)
            return
        elif path.startswith("/view"):
            self.forward_to_comfy("GET", "view", parsed.query, None)
            return
        elif discord_gif.handle_get(self, path, parsed):
            return
        elif video_maker.handle_get(self, path, parsed):
            return
        elif gallery_indexer.handle_get(self, path, parsed):
            return
        elif updater.handle_get(self, path, parsed):
            return
        elif music_maker.handle_get(self, path, parsed):
            return
        elif prompt_library.handle_get(self, path, parsed):
            return
        elif style_library.handle_get(self, path, parsed):
            return
        elif image_edit_presets.handle_get(self, path, parsed):
            return

        super().do_GET()

    def do_POST(self):
        if not self._check_post_origin():
            return
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            content_length = int(self.headers.get("Content-Length", 0))
        except (TypeError, ValueError):
            self.send_json({"error": "Ungültiger Content-Length-Header."}, status=400)
            return
        if content_length < 0:
            self.send_json({"error": "Ungültiger Content-Length-Header."}, status=400)
            return
        if content_length > _MAX_POST_BODY_BYTES:
            self.send_json(
                {"error": f"Payload zu groß (max. {_MAX_POST_BODY_BYTES // (1024 * 1024)} MB)."},
                status=413,
            )
            return
        post_body = self.rfile.read(content_length) if content_length > 0 else None

        try:
            self._dispatch_post(path, parsed, post_body)
        except Exception as exc:
            print(f"[POST ERROR] {path}: {exc}")
            try:
                self.send_json({"error": "Interner Serverfehler."}, status=500)
            except Exception:
                pass

    def _dispatch_post(self, path: str, parsed, post_body: bytes | None):

        if path == "/api/config":
            try:
                data = json.loads(post_body.decode("utf-8"))
                save_config(data)
                if "comfy_dir" in data and video_maker.CONFIG_FILE:
                    video_maker.save_config({"comfy_dir": str(load_config().get("comfy_dir") or "").strip()})
                self.send_json({"status": "saved", "config": sanitize_config_for_client(load_config())})
            except Exception as e:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(str(e).encode("utf-8"))
            return
        elif path == "/api/generate":
            self.handle_generate(post_body)
            return
        elif path == "/api/models/download":
            _handle_models_download(self, post_body)
            return
        elif path == "/api/models/download/cancel":
            _handle_models_download_cancel(self)
            return
        elif path == "/api/ui/titlebar_theme":
            try:
                data = json.loads((post_body or b"{}").decode("utf-8"))
                _apply_windows_titlebar_theme(
                    str(data.get("theme") or "obsidian"),
                    str(data.get("accent_rgb") or ""),
                )
                self.send_json({"status": "ok"})
            except Exception as e:
                self.send_json({"error": str(e)}, status=400)
            return
        elif path == "/api/image-edit/run":
            self.handle_image_edit_run(post_body)
            return
        elif path == "/api/image-edit/models/download":
            self.handle_ie_models_download(post_body)
            return
        elif path == "/api/image-edit/delete_image":
            self.handle_image_edit_delete_image(post_body)
            return
        elif path == "/api/image-edit/open_folder":
            self.handle_image_edit_open_folder()
            return
        elif path == "/api/cancel_generation":
            self.handle_cancel_generation()
            return
        elif path == "/api/civitai_export":
            self.handle_civitai_export(post_body)
            return
        elif path == "/api/civitai_open_file":
            self.handle_civitai_open_file(post_body)
            return
        elif path == "/api/free_vram":
            self.handle_free_vram()
            return
        elif path == "/api/app/confirm_close":
            self.send_json({"ok": True})
            cb = getattr(self.server, "_confirm_close_cb", None)
            if callable(cb):
                threading.Timer(0.05, cb).start()
            return
        elif path == "/api/delete_image":
            self.handle_delete_image(post_body)
            return
        elif path == "/api/extract_image_params":
            self.handle_extract_image_params(post_body)
            return
        elif path == "/api/open_folder":
            self.handle_open_folder()
            return
        elif path == "/api/launch_comfy":
            self.handle_launch_comfy(post_body)
            return
        elif path == "/api/restart_comfy":
            self.handle_restart_comfy(post_body)
            return
        elif path == "/api/comfy/restart":
            self.handle_comfy_restart()
            return
        elif path == "/api/clipboard/read":
            self.handle_clipboard_read()
            return
        elif path == "/api/install_nodes":
            self.handle_install_nodes(post_body)
            return
        elif path == "/api/plato_keys/download":
            self.handle_plato_key_download(post_body)
            return
        elif path == "/api/bg_remove":
            self.handle_bg_remove(post_body)
            return
        elif path in ("/upload/image", "/api/upload_image"):
            self.forward_to_comfy("POST", "upload/image", parsed.query, post_body)
            return
        elif path.startswith("/proxy/comfy/"):
            self.forward_to_comfy("POST", path[len("/proxy/comfy/"):], parsed.query, post_body)
            return
        elif path.startswith("/ta_model_presets/") or path.startswith("/ta_sampler_presets/"):
            try:
                if path == "/ta_model_presets/save" and post_body:
                    payload = json.loads(post_body.decode("utf-8"))
                    if isinstance(payload, dict) and isinstance(payload.get("presets"), list):
                        kept = {str(p.get("name", "")).strip().lower() for p in payload["presets"] if isinstance(p, dict)}
                        deleted_defaults = [
                            dm["name"] for dm in DEFAULT_MODEL_PRESETS
                            if dm["name"].strip().lower() not in kept
                        ]
                        save_config({"deleted_default_model_presets": deleted_defaults})
                elif path == "/ta_sampler_presets/delete" and post_body:
                    payload = json.loads(post_body.decode("utf-8"))
                    del_name = str(payload.get("name", "") or "").strip() if isinstance(payload, dict) else ""
                    if del_name:
                        cfg_cur = load_config()
                        cur_del = list(cfg_cur.get("deleted_default_sampler_presets") or [])
                        if del_name.lower() in {k.lower() for k in DEFAULT_SAMPLER_PRESETS} and del_name.lower() not in {x.lower() for x in cur_del}:
                            cur_del.append(del_name)
                            save_config({"deleted_default_sampler_presets": cur_del})
                elif path == "/ta_sampler_presets/save" and post_body:
                    payload = json.loads(post_body.decode("utf-8"))
                    save_name = str(payload.get("name", "") or "").strip().lower() if isinstance(payload, dict) else ""
                    if save_name:
                        cfg_cur = load_config()
                        cur_del = [x for x in (cfg_cur.get("deleted_default_sampler_presets") or []) if str(x).strip().lower() != save_name]
                        save_config({"deleted_default_sampler_presets": cur_del})
            except Exception:
                pass
            self.forward_to_comfy("POST", path, parsed.query, post_body)
            return
        elif discord_gif.handle_post(self, path, parsed, post_body):
            return
        elif video_maker.handle_post(self, path, parsed, post_body):
            return
        elif gallery_indexer.handle_post(self, path, parsed, post_body):
            return
        elif updater.handle_post(self, path, parsed, post_body):
            return
        elif music_maker.handle_post(self, path, parsed, post_body):
            return
        elif prompt_library.handle_post(self, path, parsed, post_body):
            return
        elif style_library.handle_post(self, path, parsed, post_body):
            return
        elif image_edit_presets.handle_post(self, path, parsed, post_body):
            return

        self.send_response(404)
        self.end_headers()

    def handle_cancel_generation(self):
        try:
            client = ComfyClient(COMFY_URL)
            int_ok = client.interrupt()
            q_ok = client.clear_queue()
            now = time.time()
            with ACTIVE_JOBS_LOCK:
                for pid, job in list(ACTIVE_JOBS.items()):
                    if job.get("status") == "running":
                        job["status"] = "cancelled"
                        job["finished_at"] = now
            self.send_json({"status": "cancelled", "interrupt": int_ok, "queue_cleared": q_ok})
        except Exception as e:
            self.send_json({"error": str(e)}, status=500)

    def handle_delete_image(self, post_body: bytes | None):
        if not post_body:
            self.send_json({"error": "Keine Daten empfangen."}, status=400)
            return
        try:
            data = json.loads(post_body.decode("utf-8"))
            fname = data.get("filename")
            if not fname:
                self.send_json({"error": "Kein Dateiname angegeben."}, status=400)
                return
            out_dir = get_output_dir()
            if not out_dir or not os.path.isdir(out_dir):
                self.send_json({"error": "Ausgabeordner nicht konfiguriert."}, status=400)
                return
            clean = urllib.parse.unquote(str(fname)).split("?", 1)[0]
            if clean.startswith("/output/"):
                clean = clean[len("/output/"):]
            rel = clean.lstrip("/\\").replace("/", os.sep).replace("\\", os.sep)
            if not rel:
                self.send_json({"error": "Kein Dateiname angegeben."}, status=400)
                return
            target = os.path.normpath(os.path.join(out_dir, rel))
            if not _is_path_within(out_dir, target):
                self.send_json({"error": "Ungültiger Dateipfad."}, status=403)
                return
            bname = rel.replace("\\", "/")
            deleted = False
            if os.path.isfile(target):
                os.remove(target)
                deleted = True

            # Also delete associated .txt prompt file if present
            base_no_ext = os.path.splitext(target)[0]
            txt_file = base_no_ext + ".txt"
            if os.path.isfile(txt_file):
                try:
                    os.remove(txt_file)
                except Exception:
                    pass

            if deleted:
                self.send_json({"success": True, "filename": bname})
            else:
                self.send_json({"error": f"Datei nicht gefunden: {bname}"}, status=404)
        except Exception as e:
            self.send_json({"error": str(e)}, status=500)

    def handle_llm_defaults(self):
        defaults = {"t2i": {}, "i2i": {}}
        try:
            with open(WORKFLOW_PATH, "r", encoding="utf-8") as f:
                wf = json.load(f)
            for n in wf.get("nodes", []):
                nid = n.get("id")
                w = n.get("widgets_values_named")
                if not isinstance(w, dict):
                    continue
                if nid == 1878:
                    defaults["t2i"] = {
                        "model": w.get("model", ""),
                        "system_prompt": w.get("system_prompt", ""),
                        "temperature": float(w.get("temperature", 0.7)),
                        "max_tokens": int(w.get("max_tokens", 2048)),
                        "request_timeout": int(w.get("request_timeout", 120)),
                        "thinking_mode": bool(w.get("thinking_mode", False)),
                        "unload_image_models_first": bool(w.get("unload_image_models_first", True)),
                        "unload_llm_after": bool(w.get("unload_llm_after", True)),
                    }
                elif nid == 1879:
                    defaults["i2i"] = {
                        "model": w.get("model", ""),
                        "user_prompt": w.get("user_prompt", ""),
                        "system_prompt": w.get("system_prompt", ""),
                        "temperature": float(w.get("temperature", 0.3)),
                        "max_tokens": int(w.get("max_tokens", 1024)),
                        "request_timeout": int(w.get("request_timeout", 120)),
                        "thinking_mode": bool(w.get("thinking_mode", False)),
                        "unload_image_models_first": bool(w.get("unload_image_models_first", True)),
                        "unload_llm_after": bool(w.get("unload_llm_after", True)),
                    }
        except Exception:
            pass
        self.send_json(defaults)

    def _fetch_comfy_json(self, url, timeout=2.5):
        req = urllib.request.Request(url, headers={"User-Agent": "tA-StudioCockpit"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
        return None

    def _sanitize_smart_llm_nodes(self, prompt_dict: dict) -> None:
        """Ensure TASmartLLM (1878/1879) model inputs match ComfyUI's live enum list."""
        try:
            data = self._fetch_comfy_json(f"{COMFY_URL}/api/object_info/TASmartLLM", timeout=2.5)
        except Exception:
            return
        if not isinstance(data, dict):
            return
        model_spec = data.get("TASmartLLM", {}).get("input", {}).get("required", {}).get("model")
        if not isinstance(model_spec, list) or not model_spec or not isinstance(model_spec[0], list):
            return
        valid_models = model_spec[0]

        if valid_models:
            for nid in ("1878", "1879"):
                node = prompt_dict.get(nid)
                if not isinstance(node, dict):
                    continue
                inputs = node.get("inputs")
                if not isinstance(inputs, dict):
                    continue
                if inputs.get("model") not in valid_models:
                    # Disabled nodes only need a valid enum entry to pass ComfyUI validation;
                    # enabled nodes with a stale/missing model also fall back to the first available entry.
                    inputs["model"] = valid_models[0]
        else:
            # If ComfyUI reports an empty model list (e.g. LLM server offline), prune disabled
            # TASmartLLM nodes and replace their STRING wire outputs with "".
            disabled_nids = [
                nid for nid in ("1878", "1879")
                if isinstance(prompt_dict.get(nid), dict)
                and not prompt_dict[nid].get("inputs", {}).get("llm_enable", False)
            ]
            if disabled_nids:
                disabled_set = set(disabled_nids)
                for node in prompt_dict.values():
                    inputs = node.get("inputs") if isinstance(node, dict) else None
                    if not isinstance(inputs, dict):
                        continue
                    for k, v in list(inputs.items()):
                        if isinstance(v, list) and len(v) == 2 and str(v[0]) in disabled_set:
                            inputs[k] = ""
                for nid in disabled_nids:
                    prompt_dict.pop(nid, None)

    @staticmethod
    def _detect_model_family(name: str) -> str:
        n = (name or "").lower()
        if "zimage" in n or "z-image" in n or "zit" in n or "wan" in n:
            return "zimage"
        if "krea" in n:
            return "krea2"
        if "moss" in n or "kromoss" in n:
            return "moss"
        if "minimax" in n:
            return "minimax"
        if "qwen" in n:
            return "qwen"
        if "flux" in n:
            return "flux"
        return ""

    def _collect_installed_comfy_models(self, comfy_url: str):
        """Query ComfyUI /models/* and /object_info/* for installed UNet/Checkpoint/GGUF files (includes extra_model_paths.yaml)."""
        installed_paths = set()
        installed_basenames = set()

        def _add_entry(entry: str):
            if not isinstance(entry, str):
                return
            cleaned = re.sub(r"^\[[A-Za-z0-9_]+\]\s*", "", entry.strip())
            if not cleaned:
                return
            norm = cleaned.lower().replace("\\", "/")
            installed_paths.add(norm)
            installed_basenames.add(norm.split("/")[-1])

        # 1. Query fast /object_info/{loader_node} endpoints first (~5ms each; covers UNet, GGUF, Checkpoint & extra_model_paths.yaml)
        loader_nodes = (
            "UNETLoader",
            "UnetLoaderGGUF",
            "CheckpointLoaderSimple",
            "CheckpointLoader",
            "DiffusionModelLoader",
        )
        file_keys = ("unet_name", "ckpt_name", "model_name", "gguf_name", "diffusion_model")
        for node_name in loader_nodes:
            try:
                data = self._fetch_comfy_json(f"{comfy_url}/api/object_info/{node_name}", timeout=2.5)
                if not isinstance(data, dict):
                    continue
                node_info = data.get(node_name, {}).get("input", {})
                for section in ("required", "optional"):
                    sec_dict = node_info.get(section, {})
                    if not isinstance(sec_dict, dict):
                        continue
                    for fk in file_keys:
                        spec = sec_dict.get(fk)
                        if isinstance(spec, list) and spec and isinstance(spec[0], list):
                            for entry in spec[0]:
                                _add_entry(entry)
            except Exception:
                continue

        # 2. Fallback to /models/{folder} only if loader node queries yielded nothing
        # (In ComfyUI v0.19+, /models/diffusion_models & /models/unet can stall ComfyUI's event loop for >10s)
        if not installed_paths:
            for folder in ("diffusion_models", "unet", "checkpoints"):
                try:
                    data = self._fetch_comfy_json(f"{comfy_url}/api/models/{folder}", timeout=2.5)
                    if isinstance(data, list):
                        for entry in data:
                            _add_entry(entry)
                except Exception:
                    continue
        return installed_paths, installed_basenames

    @staticmethod
    def _extract_model_refs(preset: dict) -> list[str]:
        """Extract candidate model filenames referenced by a TAModelPreset entry."""
        if not isinstance(preset, dict):
            return []
        preset_name = str(preset.get("name", "")).strip()
        model_keys = (
            "unet_name", "ckpt_name", "model_name", "diffusion_model",
            "model_file", "model_path", "unet_path", "ckpt_path", "filename",
            "unet", "checkpoint", "gguf_name", "file", "model",
        )
        containers = [preset]
        for sub in ("inputs", "config", "params", "settings"):
            if isinstance(preset.get(sub), dict):
                containers.append(preset[sub])
        refs = []
        for c in containers:
            for k in model_keys:
                val = c.get(k)
                if isinstance(val, str):
                    v = re.sub(r"^\[[A-Za-z0-9_]+\]\s*", "", val.strip())
                    if not v or v.lower() in ("none", "null"):
                        continue
                    # Ignore if `model` just repeats the preset display name without a file extension/path
                    if k in ("model", "model_name") and v == preset_name and "." not in v and "/" not in v and "\\" not in v:
                        continue
                    refs.append(v)

        # Fallback: scan string values for model file extensions if no known key matched
        if not refs:
            model_exts = (".safetensors", ".gguf", ".ckpt", ".pt", ".bin", ".sft")
            ignore_key_parts = ("clip", "vae", "lora", "text_encoder", "t5")
            for c in containers:
                for k, val in c.items():
                    if not isinstance(val, str):
                        continue
                    kl = str(k).lower()
                    if any(p in kl for p in ignore_key_parts):
                        continue
                    v = re.sub(r"^\[[A-Za-z0-9_]+\]\s*", "", val.strip())
                    if v.lower().endswith(model_exts):
                        refs.append(v)
        return refs

    def _post_comfy_json(self, url: str, payload: dict, timeout: float = 3.0):
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "tA-StudioCockpit"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
        return None

    def _check_krea2_support(self, comfy_url: str) -> tuple[bool | None, bool | None, list[str]]:
        """Verify whether ComfyUI CLIPLoader and TA-ComfyUI-Nodes-Pack support clip_type 'krea2'."""
        comfy_ok: bool | None = None
        nodes_ok: bool | None = None
        warnings: list[str] = []
        try:
            cl = self._fetch_comfy_json(f"{comfy_url}/api/object_info/CLIPLoader", timeout=2.5)
            types = cl.get("CLIPLoader", {}).get("input", {}).get("required", {}).get("type", [[]])[0] if isinstance(cl, dict) else None
            if isinstance(types, list) and types:
                comfy_ok = "krea2" in types
                if not comfy_ok:
                    warnings.append("ComfyUI ist für Krea2 zu alt (CLIPLoader-Typ 'krea2' fehlt). Bitte ComfyUI aktualisieren.")
        except Exception:
            pass
        try:
            opts = self._fetch_comfy_json(f"{comfy_url}/api/ta_model_presets/options", timeout=2.5)
            ct = opts.get("clip_types") if isinstance(opts, dict) else None
            if isinstance(ct, list) and ct:
                nodes_ok = "krea2" in ct
                if not nodes_ok:
                    warnings.append("TA-ComfyUI-Nodes-Pack ist für Krea2 zu alt (clip_type 'krea2' fehlt). Bitte in den Settings aktualisieren.")
        except Exception:
            pass
        return comfy_ok, nodes_ok, warnings

    def _is_preset_installed(self, preset: dict, installed_paths: set, installed_basenames: set) -> bool:
        """Return True if any model file referenced by preset exists in ComfyUI's installed models."""
        if not installed_paths and not installed_basenames:
            return False
        refs = self._extract_model_refs(preset)
        if not refs:
            return False
        return any(
            ((norm := r.lower().replace("\\", "/")) in installed_paths)
            or (norm.split("/")[-1] in installed_basenames)
            for r in refs
        )

    def _seed_or_repair_presets(
        self,
        comfy_url: str,
        raw_models: list,
        raw_samplers: dict,
        installed_paths: set,
        installed_basenames: set,
    ):
        """Adopt missing default presets when their models exist locally, without overwriting user presets."""
        models_list = list(raw_models) if isinstance(raw_models, list) else []
        samplers_dict = dict(raw_samplers) if isinstance(raw_samplers, dict) else {}
        models_dirty = False
        warnings: list[str] = []

        cfg_presets = load_config()
        deleted_model_names = {str(x).strip().lower() for x in (cfg_presets.get("deleted_default_model_presets") or [])}
        deleted_sampler_names = {str(x).strip().lower() for x in (cfg_presets.get("deleted_default_sampler_presets") or [])}

        existing_model_names = {
            str(m.get("name", "")).strip().lower()
            for m in models_list if isinstance(m, dict)
        }
        for dm in DEFAULT_MODEL_PRESETS:
            dm_low = dm["name"].strip().lower()
            if dm_low in existing_model_names or dm_low in deleted_model_names:
                continue
            if self._is_preset_installed(dm, installed_paths, installed_basenames):
                models_list.append(dict(dm))
                models_dirty = True

        existing_sampler_names = {k.strip().lower() for k in samplers_dict}
        for s_name, s_data in DEFAULT_SAMPLER_PRESETS.items():
            s_low = s_name.strip().lower()
            if s_low in existing_sampler_names or s_low in deleted_sampler_names:
                continue
            try:
                self._post_comfy_json(
                    f"{comfy_url}/api/ta_sampler_presets/save",
                    {"name": s_name, "data": dict(s_data)},
                )
                samplers_dict[s_name] = dict(s_data)
            except Exception as exc:
                warnings.append(f"Sampler-Preset '{s_name}' konnte nicht gespeichert werden: {exc}")

        # Always ensure standard Krea2 presets (using Qwen3-VL) use clip_type 'krea2';
        # leave custom/Plato's Keys donor encoders (e.g. Qwen 3.5 / Gemma with qwen_image) untouched.
        for m in models_list:
            if isinstance(m, dict) and "krea2" in str(m.get("name", "")).strip().lower():
                c1 = str(m.get("clip_name_1", "")).lower()
                if (not c1 or "qwen3vl" in c1 or "qwen_3_vl" in c1) and m.get("clip_type") != "krea2":
                    m["clip_type"] = "krea2"
                    models_dirty = True

        if models_dirty:
            try:
                res = self._post_comfy_json(
                    f"{comfy_url}/api/ta_model_presets/save",
                    {"presets": models_list},
                )
                if isinstance(res, dict) and res.get("ok") is False:
                    warnings.append(f"Model-Presets konnten nicht gespeichert werden: {res.get('error', 'Unbekannter Fehler')}")
            except Exception as exc:
                warnings.append(f"Model-Presets konnten nicht gespeichert werden: {exc}")

        return models_list, samplers_dict, warnings

    @staticmethod
    def _parse_extra_model_paths_yaml_text(yaml_text: str) -> list[dict]:
        """Parse top-level sections with base_path and keys from ComfyUI extra_model_paths.yaml."""
        sections: list[dict] = []
        cur: dict | None = None
        lines = yaml_text.splitlines()
        for idx, raw_line in enumerate(lines):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw_line) - len(raw_line.lstrip(" \t"))
            if indent == 0 and stripped.endswith(":"):
                if cur is not None:
                    sections.append(cur)
                cur = {"name": stripped[:-1].strip(), "start_idx": idx, "end_idx": idx, "base_path": "", "key_indent": "", "keys": {}}
            elif cur is not None and indent > 0:
                cur["end_idx"] = idx
                if ":" in stripped:
                    indent_str = raw_line[:indent]
                    k, v = stripped.split(":", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if "#" in v and not v.startswith("/"):
                        v = v.split("#", 1)[0].strip()
                    if k == "base_path":
                        cur["base_path"] = v
                        cur["key_indent"] = indent_str
                    elif not cur["key_indent"] or indent < len(cur["key_indent"]):
                        cur["key_indent"] = indent_str
                        cur["keys"][k] = v
                    elif indent == len(cur["key_indent"]) and indent_str == cur["key_indent"]:
                        cur["keys"][k] = v
        if cur is not None:
            sections.append(cur)
        return sections

    def _resolve_plato_target_dir(self, cfg: dict, paths: dict, target_subdir: str, ensure_yaml: bool = False) -> str:
        """Resolve destination directory for a Plato's Key subdir (supports extra_model_paths.yaml on Windows & WSL)."""
        comfy_root = paths.get("comfy_root", "")
        is_wsl = bool(paths.get("is_wsl"))

        # 1. Explicit StudioCockpit extra_models_dir
        extra_dir = str(cfg.get("extra_models_dir", "")).strip()
        if extra_dir:
            if is_wsl:
                wsl_extra = self._to_wsl_path(extra_dir).rstrip("/")
                return f"{wsl_extra}/{target_subdir}"
            base = extra_dir
            nested = os.path.join(extra_dir, "models")
            if os.path.isdir(nested) and not os.path.isdir(os.path.join(extra_dir, "checkpoints")):
                base = nested
            return os.path.normpath(os.path.join(base, target_subdir))

        # 2. ComfyUI's own extra_model_paths.yaml (native Windows or WSL)
        yaml_text = ""
        yaml_exists = False
        win_yaml_path = os.path.join(comfy_root, "extra_model_paths.yaml") if (comfy_root and not is_wsl) else ""
        wsl_yaml_path = f"{comfy_root.rstrip('/')}/extra_model_paths.yaml" if (comfy_root and is_wsl and comfy_root.startswith("/")) else ""

        if win_yaml_path and os.path.isfile(win_yaml_path):
            yaml_exists = True
            try:
                with open(win_yaml_path, "r", encoding="utf-8") as f:
                    yaml_text = f.read()
            except Exception:
                yaml_text = ""
        elif wsl_yaml_path:
            try:
                import shlex
                res = subprocess.run(
                    ["wsl", "bash", "-c", f"test -f {shlex.quote(wsl_yaml_path)} && cat {shlex.quote(wsl_yaml_path)}"],
                    capture_output=True, text=True, timeout=4, creationflags=_NO_WINDOW_FLAGS,
                )
                if res.returncode == 0 and res.stdout:
                    yaml_exists = True
                    yaml_text = res.stdout
            except Exception:
                pass

        if yaml_exists and yaml_text:
            sections = self._parse_extra_model_paths_yaml_text(yaml_text)
            active_sec = next((s for s in sections if s.get("base_path") and target_subdir in s["keys"]), None)
            if active_sec is None:
                active_sec = next((s for s in sections if s.get("base_path")), None)
            if active_sec is not None:
                bp = active_sec["base_path"]
                sub_val = active_sec["keys"].get(target_subdir, "").strip()
                if not sub_val:
                    sub_val = target_subdir
                    if ensure_yaml:
                        lines = yaml_text.splitlines()
                        insert_at = active_sec["end_idx"] + 1
                        key_indent = active_sec.get("key_indent") or "    "
                        lines.insert(insert_at, f"{key_indent}{target_subdir}: {target_subdir}")
                        new_yaml = "\n".join(lines) + ("\n" if yaml_text.endswith("\n") else "")
                        yaml_valid = True
                        try:
                            import yaml as _yaml  # type: ignore
                            _yaml.safe_load(new_yaml)
                        except ImportError:
                            yaml_valid = True
                        except Exception as _ye:
                            yaml_valid = False
                            print(f"[WARN] Refusing to update extra_model_paths.yaml (YAML validation failed): {_ye}")
                        if yaml_valid and win_yaml_path:
                            with open(win_yaml_path, "w", encoding="utf-8") as f:
                                f.write(new_yaml)
                        elif yaml_valid and wsl_yaml_path:
                            import shlex
                            tmp_yaml = os.path.join(os.path.dirname(CONFIG_PATH), f"_emp_{os.getpid()}.tmp")
                            try:
                                with open(tmp_yaml, "w", encoding="utf-8", newline="\n") as f:
                                    f.write(new_yaml)
                                wsl_src = self._to_wsl_path(tmp_yaml)
                                subprocess.run(
                                    ["wsl", "bash", "-c", f"mv -f {shlex.quote(wsl_src)} {shlex.quote(wsl_yaml_path)}"],
                                    capture_output=True, text=True, timeout=10, creationflags=_NO_WINDOW_FLAGS,
                                )
                            finally:
                                if os.path.isfile(tmp_yaml):
                                    try:
                                        os.remove(tmp_yaml)
                                    except Exception:
                                        pass
                # Take first line/path if multi-line; join with base_path
                first_sub = sub_val.splitlines()[0].strip()
                if is_wsl:
                    bp_norm = self._to_wsl_path(bp).rstrip("/")
                    return first_sub if first_sub.startswith("/") else f"{bp_norm}/{first_sub.lstrip('/')}"
                return os.path.normpath(first_sub if os.path.isabs(first_sub) else os.path.join(bp, first_sub))

        # 3. Default ComfyUI models/<target_subdir>
        if is_wsl:
            return f"{comfy_root.rstrip('/')}/models/{target_subdir}"
        return os.path.normpath(os.path.join(comfy_root, "models", target_subdir)) if comfy_root else ""

    @staticmethod
    def _extract_combo_options(spec) -> list[str]:
        """Extract option strings from either ComfyUI V1 (list) or V3 ('COMBO', {'options': [...]}) input specs."""
        raw_opts = []
        if isinstance(spec, list) and spec:
            if isinstance(spec[0], list):
                raw_opts = spec[0]
            elif spec[0] == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
                opts = spec[1].get("options", [])
                if isinstance(opts, list):
                    raw_opts = opts
        return [
            str(k) for k in raw_opts
            if isinstance(k, str) and k.strip() and not k.strip().startswith("(")
        ]

    def handle_plato_keys(self):
        """Query ComfyUI for installed Plato's Keys custom nodes and available .safetensors keys."""
        cfg = load_config()
        comfy_url = cfg.get("comfy_url", COMFY_URL).rstrip("/")
        h3_installed = False
        h3_director_installed = False
        h3_keys: list[str] = []
        nynxz_installed = False
        nynxz_keys: list[str] = []

        try:
            h3_info = self._fetch_comfy_json(f"{comfy_url}/api/object_info/PlatosKeyPatchCLIP", timeout=2.5)
            if isinstance(h3_info, dict) and "PlatosKeyPatchCLIP" in h3_info:
                h3_installed = True
                req = h3_info["PlatosKeyPatchCLIP"].get("input", {}).get("required", {})
                h3_keys = self._extract_combo_options(req.get("key_file"))
        except Exception:
            pass

        try:
            for _dir_node in ("NGContextConnector", "NGH3Director"):
                h3_dir_info = self._fetch_comfy_json(f"{comfy_url}/api/object_info/{_dir_node}", timeout=2.5)
                if isinstance(h3_dir_info, dict) and _dir_node in h3_dir_info:
                    h3_director_installed = True
                    break
        except Exception:
            pass

        try:
            nynxz_info = self._fetch_comfy_json(f"{comfy_url}/api/object_info/plato_keys.Load", timeout=2.5)
            if isinstance(nynxz_info, dict) and "plato_keys.Load" in nynxz_info:
                nynxz_installed = True
                req = nynxz_info["plato_keys.Load"].get("input", {}).get("required", {})
                nynxz_keys = self._extract_combo_options(req.get("key_name"))
        except Exception:
            pass

        paths = self._resolve_comfy_paths(cfg)
        comfy_root = paths.get("comfy_root", "")
        is_wsl = bool(paths.get("is_wsl"))
        h3_set = {k.replace("\\", "/") for k in h3_keys}
        nynxz_set = {k.replace("\\", "/") for k in nynxz_keys}

        wsl_found_ids: set[str] = set()
        resolved_dirs = {
            sub: self._resolve_plato_target_dir(cfg, paths, sub, ensure_yaml=False)
            for sub in ("clip_projections", "plato_keys")
        }
        if is_wsl and comfy_root.startswith("/"):
            try:
                import shlex
                checks = " && ".join(
                    f'(test -f {shlex.quote(resolved_dirs[it["target_subdir"]].rstrip("/") + "/" + it["filename"].replace(chr(92), "/"))} && echo {shlex.quote(it["id"])} || true)'
                    for it in PLATO_KEY_CATALOG if resolved_dirs.get(it["target_subdir"])
                )
                if checks:
                    chk = subprocess.run(
                        ["wsl", "bash", "-c", checks],
                        capture_output=True, text=True, timeout=4,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                    if chk.returncode == 0 and chk.stdout:
                        wsl_found_ids = {ln.strip() for ln in chk.stdout.splitlines() if ln.strip()}
            except Exception:
                pass

        catalog_out = []
        for item in PLATO_KEY_CATALOG:
            fn = item["filename"].replace("\\", "/")
            in_comfy = (fn in h3_set) if item["pack"] == "h3" else (fn in nynxz_set)
            on_disk = item["id"] in wsl_found_ids
            if not on_disk and not is_wsl:
                tdir = resolved_dirs.get(item["target_subdir"], "")
                if tdir and os.path.isdir(tdir):
                    on_disk = os.path.isfile(os.path.join(tdir, *fn.split("/")))
            catalog_out.append({
                "id": item["id"],
                "pack": item["pack"],
                "label": item["label"],
                "filename": fn,
                "target_subdir": item["target_subdir"],
                "installed": bool(in_comfy or on_disk),
            })

        self.send_json({
            "h3_installed": h3_installed,
            "h3_director_installed": h3_director_installed,
            "h3_keys": sorted(h3_keys),
            "nynxz_installed": nynxz_installed,
            "nynxz_keys": sorted(nynxz_keys),
            "catalog": catalog_out,
            "paths": {
                "comfy_root": comfy_root,
                "is_remote": bool(paths.get("is_remote")),
                "is_wsl": is_wsl,
            },
        })

    def handle_plato_key_download_status(self):
        with PLATO_DOWNLOAD_LOCK:
            self.send_json(dict(PLATO_DOWNLOAD_JOB))

    def handle_clipboard_read(self):
        """Reads plain UTF-16 text from the local Windows clipboard via Win32 API (avoids browser permission prompts)."""
        if sys.platform != "win32":
            self.send_json({"ok": False, "text": "", "error": "Clipboard API only supported on Windows"}, status=501)
            return
        try:
            import ctypes
            from ctypes import wintypes

            CF_UNICODETEXT = 13
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            user32.OpenClipboard.argtypes = [wintypes.HWND]
            user32.OpenClipboard.restype = wintypes.BOOL
            user32.GetClipboardData.argtypes = [wintypes.UINT]
            user32.GetClipboardData.restype = wintypes.HANDLE
            user32.CloseClipboard.argtypes = []
            user32.CloseClipboard.restype = wintypes.BOOL
            kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
            kernel32.GlobalLock.restype = ctypes.c_void_p
            kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
            kernel32.GlobalUnlock.restype = wintypes.BOOL

            opened = False
            for _ in range(5):
                if user32.OpenClipboard(None):
                    opened = True
                    break
                time.sleep(0.02)
            if not opened:
                self.send_json({"ok": False, "text": "", "error": "Clipboard busy"}, status=503)
                return

            text = ""
            try:
                handle = user32.GetClipboardData(CF_UNICODETEXT)
                if handle:
                    ptr = kernel32.GlobalLock(handle)
                    if ptr:
                        try:
                            text = ctypes.wstring_at(ptr)
                        finally:
                            kernel32.GlobalUnlock(handle)
            finally:
                user32.CloseClipboard()

            self.send_json({"ok": True, "text": text})
        except Exception as e:
            self.send_json({"ok": False, "text": "", "error": str(e)}, status=500)

    def handle_comfy_restart_status(self):
        with COMFY_RESTART_LOCK:
            self.send_json(dict(COMFY_RESTART_JOB))

    def handle_comfy_restart(self):
        with COMFY_RESTART_LOCK:
            if COMFY_RESTART_JOB.get("status") == "running":
                self.send_json({"error": "ComfyUI-Neustart läuft bereits."}, status=409)
                return
            COMFY_RESTART_JOB.update({
                "status": "running",
                "message": "Sende Neustart-Signal an ComfyUI…",
                "error": "",
            })

        cfg = load_config()
        comfy_url = cfg.get("comfy_url", COMFY_URL).rstrip("/")

        def _worker():
            import http.client
            rebooted = False
            for ep in ("/api/manager/reboot", "/manager/reboot", "/manager/restart"):
                try:
                    req = urllib.request.Request(f"{comfy_url}{ep}", data=b"{}", method="POST", headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=5.0) as resp:
                        if resp.status < 400:
                            rebooted = True
                            break
                except (http.client.RemoteDisconnected, ConnectionResetError, ConnectionAbortedError):
                    rebooted = True
                    break
                except urllib.error.HTTPError as he:
                    if he.code in (404, 405):
                        continue
                except urllib.error.URLError as ue:
                    if isinstance(getattr(ue, "reason", None), (http.client.RemoteDisconnected, ConnectionResetError, ConnectionAbortedError)):
                        rebooted = True
                        break
                    continue
                except Exception:
                    continue

            if not rebooted:
                with COMFY_RESTART_LOCK:
                    COMFY_RESTART_JOB.update({
                        "status": "error",
                        "message": "",
                        "error": "ComfyUI-Manager (/manager/reboot) nicht erreichbar. Bitte ComfyUI im Terminal manuell neu starten.",
                    })
                return

            with COMFY_RESTART_LOCK:
                COMFY_RESTART_JOB["message"] = "ComfyUI startet neu – warte auf Verbindung…"

            time.sleep(3.0)
            for _ in range(120):
                time.sleep(1.0)
                try:
                    stats = self._fetch_comfy_json(f"{comfy_url}/api/system_stats", timeout=2.0)
                    if isinstance(stats, dict):
                        time.sleep(1.0)
                        with COMFY_RESTART_LOCK:
                            COMFY_RESTART_JOB.update({
                                "status": "done",
                                "message": "ComfyUI wurde erfolgreich neu gestartet!",
                                "error": "",
                            })
                        return
                except Exception:
                    pass

            with COMFY_RESTART_LOCK:
                COMFY_RESTART_JOB.update({
                    "status": "error",
                    "message": "",
                    "error": "Zeitüberschreitung beim Warten auf ComfyUI-Neustart. Bitte kurz warten oder Terminal prüfen.",
                })

        threading.Thread(target=_worker, daemon=True).start()
        self.send_json({"ok": True, "status": "running"})

    def handle_plato_key_download(self, post_body: bytes | None):
        with PLATO_DOWNLOAD_LOCK:
            if PLATO_DOWNLOAD_JOB.get("status") == "running":
                self.send_json({"error": "Ein Key-Download läuft bereits."}, status=409)
                return

        payload = {}
        if post_body:
            try:
                payload = json.loads(post_body.decode("utf-8"))
            except Exception:
                pass

        key_id = str(payload.get("id", "")).strip()
        item = next((c for c in PLATO_KEY_CATALOG if c["id"] == key_id), None)
        if not item:
            self.send_json({"error": "Unbekannter Plato's Key."}, status=400)
            return

        cfg = load_config()
        paths = self._resolve_comfy_paths(cfg)
        if paths.get("is_remote"):
            self.send_json({"error": "ComfyUI läuft auf einem Remote-Rechner. Bitte Key dort manuell ablegen."}, status=400)
            return

        comfy_root = paths.get("comfy_root", "")
        is_wsl = bool(paths.get("is_wsl"))
        dir_ok = bool(comfy_root) and (
            (is_wsl and comfy_root.startswith("/")) or os.path.isdir(comfy_root)
        )
        if not dir_ok:
            self.send_json({
                "code": "NO_COMFY_DIR",
                "error": "Der ComfyUI-Ordner konnte nicht automatisch gefunden werden. Bitte in den Settings unter 'ComfyUI-Startbefehl / Pfad' konfigurieren."
            }, status=400)
            return

        rel_fn = item["filename"].replace("\\", "/").lstrip("/")
        if ".." in rel_fn.split("/"):
            self.send_json({"error": "Ungültiger Zielpfad."}, status=400)
            return

        if is_wsl and comfy_root.startswith("/"):
            import posixpath
            wsl_base = posixpath.normpath(self._resolve_plato_target_dir(cfg, paths, item["target_subdir"], ensure_yaml=True))
            wsl_dest = posixpath.normpath(posixpath.join(wsl_base, rel_fn))
            if not (wsl_dest == wsl_base or wsl_dest.startswith(wsl_base + "/")):
                self.send_json({"error": "Ungültiger Zielpfad."}, status=400)
                return
            dest_path = wsl_dest
            win_tmp_dir = os.path.join(os.path.dirname(CONFIG_PATH))
            tmp_path = os.path.join(win_tmp_dir, f"_plato_dl_{os.getpid()}.tmp")
        else:
            target_base = os.path.normpath(self._resolve_plato_target_dir(cfg, paths, item["target_subdir"], ensure_yaml=True))
            dest_path = os.path.normpath(os.path.join(target_base, *rel_fn.split("/")))
            if not _is_path_within(target_base, dest_path):
                self.send_json({"error": "Ungültiger Zielpfad."}, status=400)
                return
            tmp_path = dest_path + ".tmp"

        with PLATO_DOWNLOAD_LOCK:
            PLATO_DOWNLOAD_JOB.update({
                "status": "running",
                "id": item["id"],
                "filename": item["filename"],
                "downloaded_bytes": 0,
                "total_bytes": 0,
                "error": "",
            })

        def _worker():
            try:
                os.makedirs(os.path.dirname(tmp_path), exist_ok=True)
                req = urllib.request.Request(item["url"], headers={"User-Agent": "tA-StudioCockpit"})
                with urllib.request.urlopen(req, timeout=60.0) as resp:
                    total = int(resp.headers.get("Content-Length") or 0)
                    with PLATO_DOWNLOAD_LOCK:
                        PLATO_DOWNLOAD_JOB["total_bytes"] = total
                    downloaded = 0
                    with open(tmp_path, "wb") as out_f:
                        while True:
                            chunk = resp.read(262144)
                            if not chunk:
                                break
                            out_f.write(chunk)
                            downloaded += len(chunk)
                            with PLATO_DOWNLOAD_LOCK:
                                PLATO_DOWNLOAD_JOB["downloaded_bytes"] = downloaded
                if is_wsl and comfy_root.startswith("/"):
                    import posixpath, shlex
                    wsl_src = self._to_wsl_path(tmp_path)
                    wsl_dir = posixpath.dirname(dest_path)
                    mv_cmd = f"mkdir -p {shlex.quote(wsl_dir)} && mv -f {shlex.quote(wsl_src)} {shlex.quote(dest_path)}"
                    mv = subprocess.run(
                        ["wsl", "bash", "-c", mv_cmd],
                        capture_output=True, text=True, timeout=30,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                    if mv.returncode != 0:
                        raise RuntimeError(mv.stderr.strip() or "WSL move failed")
                else:
                    os.replace(tmp_path, dest_path)
                with PLATO_DOWNLOAD_LOCK:
                    PLATO_DOWNLOAD_JOB["status"] = "done"
            except Exception as exc:
                try:
                    if os.path.isfile(tmp_path):
                        os.remove(tmp_path)
                except Exception:
                    pass
                with PLATO_DOWNLOAD_LOCK:
                    PLATO_DOWNLOAD_JOB["status"] = "error"
                    PLATO_DOWNLOAD_JOB["error"] = str(exc)

        threading.Thread(target=_worker, daemon=True).start()
        self.send_json({"ok": True, "status": "running", "filename": item["filename"]})

    def handle_presets(self):
        cfg = load_config()
        comfy_url = cfg.get("comfy_url", COMFY_URL).rstrip("/")
        comfy_online = False
        raw_models = []
        raw_samplers = {}

        try:
            m_data = self._fetch_comfy_json(f"{comfy_url}/api/ta_model_presets/list", timeout=3.0)
            if m_data is not None:
                comfy_online = True
                raw_models = m_data if isinstance(m_data, list) else m_data.get("presets", [])
        except Exception:
            pass

        try:
            s_data = self._fetch_comfy_json(f"{comfy_url}/api/ta_sampler_presets/list", timeout=3.0)
            if isinstance(s_data, dict):
                comfy_online = True
                raw_samplers = s_data
        except Exception:
            pass

        installed_paths, installed_basenames = (set(), set())
        warnings: list[str] = []
        if comfy_online:
            installed_paths, installed_basenames = self._collect_installed_comfy_models(comfy_url)
            raw_models, raw_samplers, seed_warnings = self._seed_or_repair_presets(
                comfy_url, raw_models, raw_samplers, installed_paths, installed_basenames
            )
            warnings.extend(seed_warnings)
            _, _, krea2_warnings = self._check_krea2_support(comfy_url)
            warnings.extend(krea2_warnings)

        models_out = []
        available_families = set()
        for m in (raw_models or []):
            if not isinstance(m, dict) or not m.get("name"):
                continue
            m_copy = dict(m)
            is_installed = True
            refs = self._extract_model_refs(m) if installed_paths else []
            if refs:
                is_installed = any(
                    ((norm := r.lower().replace("\\", "/")) in installed_paths)
                    or (os.path.basename(norm) in installed_basenames)
                    for r in refs
                )
            elif m.get("available") is False or m.get("installed") is False:
                is_installed = False
            m_copy["installed"] = is_installed
            models_out.append(m_copy)
            if is_installed:
                fam = self._detect_model_family(str(m_copy.get("name", "")))
                if fam:
                    available_families.add(fam)

        filtered_samplers = {}
        for s_name, s_val in (raw_samplers or {}).items():
            if not isinstance(s_val, dict):
                continue
            # Only filter samplers if we actually have an installed model preset list to filter against
            if comfy_online and available_families:
                s_fam = self._detect_model_family(
                    str(s_val.get("model_preset") or s_val.get("model") or s_val.get("category") or s_name)
                )
                if s_fam and s_fam not in available_families:
                    continue
            filtered_samplers[s_name] = s_val

        self.send_json({
            "comfy_online": comfy_online,
            "models": models_out,
            "samplers": filtered_samplers,
            "total_models": len(raw_models or []),
            "total_samplers": len(raw_samplers or {}),
            "warnings": warnings,
        })

    GEMINI_SKIP_SUBSTRINGS = (
        "gemini-1.",
        "gemini-2.0",
        "gemini-2.5",
        "-image",
        "native-audio",
        "computer-use",
        "deep-research",
        "antigravity",
        "lyria",
        "nano-banana",
        "robotics",
        "-live",
        "transcribe",
        "translate",
        "customtools",
        "decision-",
    )

    @classmethod
    def _filter_llm_models(cls, models: list[str]) -> list[str]:
        filtered = []
        for m in models:
            if not isinstance(m, str):
                continue
            low = m.lower()
            if "text-embedding" in low or "nomic-embed" in low:
                continue
            if m.startswith("Gemini/"):
                if any(skip in low for skip in cls.GEMINI_SKIP_SUBSTRINGS):
                    continue
            filtered.append(m)
        return filtered if filtered else models

    def handle_llm_models(self):
        models = [
            "LMStudio/cognitivecomputations_dolphin-mistral-24b-venice-edition",
            "LMStudio/huihui-qwen3-vl-8b-instruct-abliterated [Vision]",
            "LMStudio/llama-3.1-unhinged-vision-8b [Vision]",
            "LMStudio/qwen3-vl-8b-instruct [Vision]",
            "LMStudio/ministral-3-14b-reasoning-2512",
            "LMStudio/qwen3-coder-30b-a3b-instruct",
            "LMStudio/qwen3.8-27b",
        ]
        try:
            req = urllib.request.Request(f"{COMFY_URL}/api/object_info/TASmartLLM", headers={"User-Agent": "tA-StudioCockpit"})
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    fetched = data.get("TASmartLLM", {}).get("input", {}).get("required", {}).get("model", [[]])[0]
                    if fetched and isinstance(fetched, list):
                        models = self._filter_llm_models(fetched)
        except Exception:
            pass
        self.send_json({"models": models})

    CLOUD_LLM_PROVIDERS = {
        "Gemini": "GEMINI_API_KEY",
        "OpenAI": "OPENAI_API_KEY",
        "OpenRouter": "OPENROUTER_API_KEY",
        "Groq": "GROQ_API_KEY",
    }

    def handle_check_llm(self):
        cfg = load_config()
        lms_url = cfg.get("lms_url", LMS_URL)
        ollama_url = cfg.get("ollama_url", OLLAMA_URL)
        comfy_url = cfg.get("comfy_url", COMFY_URL).rstrip("/")
        lms_ok = False
        ollama_ok = False
        studio_keys = get_cloud_api_keys(cfg)
        cloud_providers = {
            name for name, env_var in self.CLOUD_LLM_PROVIDERS.items()
            if os.environ.get(env_var, "").strip() or studio_keys.get(env_var, "").strip()
        }

        try:
            req = urllib.request.Request(f"{lms_url}/v1/models", headers={"User-Agent": "tA-StudioCockpit"})
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                if resp.status == 200:
                    lms_ok = True
        except Exception:
            pass

        try:
            req = urllib.request.Request(f"{ollama_url}/api/tags", headers={"User-Agent": "tA-StudioCockpit"})
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                if resp.status == 200:
                    ollama_ok = True
        except Exception:
            pass

        try:
            data = self._fetch_comfy_json(f"{comfy_url}/api/object_info/TASmartLLM", timeout=1.5)
            if isinstance(data, dict):
                fetched = data.get("TASmartLLM", {}).get("input", {}).get("required", {}).get("model", [[]])[0]
                if isinstance(fetched, list):
                    for model_name in fetched:
                        if not isinstance(model_name, str):
                            continue
                        for provider in self.CLOUD_LLM_PROVIDERS:
                            if model_name.startswith(f"{provider}/"):
                                cloud_providers.add(provider)
        except Exception:
            pass

        cloud_ok = bool(cloud_providers)
        self.send_json({
            "lm_studio": lms_ok,
            "ollama": ollama_ok,
            "cloud": cloud_ok,
            "cloud_providers": sorted(cloud_providers),
            "reachable": bool(lms_ok or ollama_ok or cloud_ok),
        })

    def handle_workflow_loras(self):
        try:
            cfg = load_config()
            comfy_url = cfg.get("comfy_url", COMFY_URL).rstrip("/")
            loras = []
            trigger_map = dict(getattr(comfy_client, "KNOWN_LORA_TRIGGERS", {}))

            KNOWN_LORA_CATEGORIES = {
                "cm_scandes": "krea2",
                "duffyart_v1": "moss",
                "blurred_moss_v1_moss": "moss",
                "mtg_style_moss_v1_moss_copy": "moss",
            }

            def detect_lora_category(name: str) -> str:
                n = name.lower().replace("\\", "/").replace(".safetensors", "")
                for k, v in KNOWN_LORA_CATEGORIES.items():
                    if k in n or n in k:
                        return v
                if n.startswith("zimage/") or "zimage" in n or "zit" in n:
                    return "zimage"
                if n.startswith("krea2/") or "krea2" in n or "krea" in n:
                    return "krea2"
                if n.startswith("moss/") or "moss" in n:
                    return "moss"
                if n.startswith("minimax") or "minimax" in n:
                    return "minimax"
                if n.startswith("ideogram/") or "ideogram" in n:
                    return "ideogram"
                if n.startswith("qwen/") or "qwen" in n:
                    return "qwen"
                if n.startswith("flux/") or "flux" in n:
                    return "flux"
                return "other"

            if os.path.isfile(WORKFLOW_PATH):
                with open(WORKFLOW_PATH, "r", encoding="utf-8") as fh:
                    wf = json.load(fh)

                # 1. Check Node 1517 for trigger words
                for n in wf.get("nodes", []):
                    if n.get("id") == 1517:
                        tw = n.get("widgets_values_named", {}).get("toggle_trigger_words", [])
                        if not tw and len(n.get("widgets_values", [])) > 3:
                            tw = n.get("widgets_values", [])[3]
                        if isinstance(tw, list):
                            for item in tw:
                                if isinstance(item, dict) and item.get("text"):
                                    t_text = item["text"].strip()
                                    trigger_map[t_text.lower()] = t_text

                # 2. Extract base configured LoRAs from Node 1518
                for n in wf.get("nodes", []):
                    if n.get("id") == 1518:
                        raw = n.get("widgets_values_named", {}).get("loras", [])
                        if not raw and len(n.get("widgets_values", [])) > 2:
                            raw = n.get("widgets_values", [])[2]
                        if isinstance(raw, list):
                            for l in raw:
                                if isinstance(l, dict) and l.get("name"):
                                    name = l["name"]
                                    norm = name.lower().replace("\\", "/").replace(".safetensors", "")
                                    bare_norm = norm.split("/")[-1]
                                    trig = ""
                                    for k, v in trigger_map.items():
                                        if k in norm or norm in k or k in bare_norm or bare_norm in k:
                                            trig = v
                                            break
                                    loras.append({
                                        "name": name,
                                        "strength": float(l.get("strength", 1.0)),
                                        "clipStrength": float(l.get("clipStrength", l.get("strength", 1.0))),
                                        "active": bool(l.get("active", False)),
                                        "trigger": trig,
                                        "category": detect_lora_category(name),
                                    })
                        break

            # 3. Query live ComfyUI instance for all installed LoRAs on disk
            existing_map = {}
            for item in loras:
                norm = item["name"].lower().replace("\\", "/").replace(".safetensors", "")
                existing_map[norm] = item
                existing_map[norm.split("/")[-1]] = item

            comfy_loras = []
            node_candidates = ("LoraLoader", "LoraLoaderModelOnly", "CR Load LoRA", "Lora Loader (LoraManager)")
            for nc in node_candidates:
                try:
                    req = urllib.request.Request(
                        f"{comfy_url}/api/object_info/{nc}",
                        headers={"User-Agent": "tA-StudioCockpit"}
                    )
                    with urllib.request.urlopen(req, timeout=2.5) as resp:
                        if resp.status == 200:
                            data = json.loads(resp.read().decode("utf-8"))
                            raw_names = data.get(nc, {}).get("input", {}).get("required", {}).get("lora_name", [[]])[0]
                            if raw_names and isinstance(raw_names, list) and len(raw_names) > 0:
                                comfy_loras = raw_names
                                break
                except Exception:
                    pass

            for cl in comfy_loras:
                if not isinstance(cl, str):
                    continue
                cl_clean = cl.strip()
                if not cl_clean:
                    continue
                norm = cl_clean.lower().replace("\\", "/").replace(".safetensors", "")
                bare_norm = norm.split("/")[-1]
                if norm not in existing_map and bare_norm not in existing_map:
                    trig = ""
                    for k, v in trigger_map.items():
                        if k in norm or norm in k or k in bare_norm or bare_norm in k:
                            trig = v
                            break
                    new_item = {
                        "name": cl_clean,
                        "strength": 1.0,
                        "clipStrength": 1.0,
                        "active": False,
                        "trigger": trig,
                        "category": detect_lora_category(cl_clean),
                    }
                    loras.append(new_item)
                    existing_map[norm] = new_item
                    existing_map[bare_norm] = new_item

            # Fallback to loras_cache.json if ComfyUI returned nothing
            cache_file = os.path.join(BASE_DIR, "data", "loras_cache.json")
            if not comfy_loras and os.path.isfile(cache_file):
                try:
                    with open(cache_file, "r", encoding="utf-8") as cf:
                        cached = json.load(cf)
                        cached_list = cached.get("loras", [])
                        for cl in cached_list:
                            if isinstance(cl, dict) and cl.get("name"):
                                norm = cl["name"].lower().replace("\\", "/").replace(".safetensors", "")
                                bare_norm = norm.split("/")[-1]
                                if norm not in existing_map and bare_norm not in existing_map:
                                    loras.append(cl)
                                    existing_map[norm] = cl
                                    existing_map[bare_norm] = cl
                except Exception:
                    pass
            elif comfy_loras and len(loras) > 0:
                try:
                    with open(cache_file, "w", encoding="utf-8") as cf:
                        json.dump({"loras": loras}, cf, indent=2)
                except Exception:
                    pass

            # 4. Merge previously saved user state from data/config.json
            saved_loras = cfg.get("ui_state", {}).get("loras", [])
            if isinstance(saved_loras, list):
                saved_map = {}
                for sl in saved_loras:
                    if isinstance(sl, dict) and sl.get("name"):
                        s_norm = sl["name"].lower().replace("\\", "/").replace(".safetensors", "")
                        saved_map[s_norm] = sl
                        saved_map[s_norm.split("/")[-1]] = sl
                for l in loras:
                    l_norm = l["name"].lower().replace("\\", "/").replace(".safetensors", "")
                    l_bare = l_norm.split("/")[-1]
                    s_item = saved_map.get(l_norm) or saved_map.get(l_bare)
                    if s_item:
                        l["active"] = bool(s_item.get("active", False))
                        if s_item.get("strength") is not None:
                            l["strength"] = float(s_item["strength"])
                        if s_item.get("clipStrength") is not None:
                            l["clipStrength"] = float(s_item["clipStrength"])
                        if s_item.get("trigger"):
                            l["trigger"] = s_item["trigger"]

            self.send_json({
                "success": True,
                "loras": loras,
                "count": len(loras),
                "comfy_url": comfy_url,
                "lora_manager_url": f"{comfy_url}/loras",
            })
        except Exception as e:
            self.send_json({"success": False, "error": str(e), "loras": []}, status=500)

    _IE_DL_LOCK = threading.Lock()
    _IE_DL_STATE = {"active": False, "current_file": "", "percent": 0, "done": False, "error": ""}

    def _ie_lora_filename(self, version: str, lora_mode: str) -> str:
        v = "2509" if str(version) == "2509" else "2511"
        steps_tag = "8steps" if str(lora_mode) == "8steps" else "4steps"
        return f"Qwen-Image-Edit-{v}-Lightning-{steps_tag}-V1.0-bf16.safetensors"

    def _ie_lora_url(self, version: str, lora_file: str) -> str:
        v = "2509" if str(version) == "2509" else "2511"
        if v == "2509":
            return f"https://huggingface.co/lightx2v/Qwen-Image-Lightning/resolve/main/Qwen-Image-Edit-2509/{lora_file}"
        return f"https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning/resolve/main/{lora_file}"

    def _ie_model_specs(self, version: str) -> list[dict]:
        raw_v = str(version or "2511")
        if raw_v in ("2.1", "2.1-turbo"):
            unet_file = (
                "qwen_image_2.1_turbo_int8_convrot.safetensors"
                if raw_v == "2.1-turbo"
                else "qwen_image_2.1_int8_convrot.safetensors"
            )
            return [
                {
                    "key": "unet",
                    "category": "Model (UNET)",
                    "name": unet_file,
                    "subdir": "diffusion_models",
                    "required": True,
                    "size": "~7.5 GB",
                    "url": f"https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/diffusion_models/{unet_file}",
                },
                {
                    "key": "clip",
                    "category": "Text Encoder",
                    "name": "qwen3vl_8b_int8_convrot.safetensors",
                    "subdir": "text_encoders",
                    "required": True,
                    "size": "~8.5 GB",
                    "url": "https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/text_encoders/qwen3vl_8b_int8_convrot.safetensors",
                },
                {
                    "key": "vae",
                    "category": "VAE",
                    "name": "qwen_image_2.1_vae_bf16.safetensors",
                    "subdir": "vae",
                    "required": True,
                    "size": "~254 MB",
                    "url": "https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/vae/qwen_image_2.1_vae_bf16.safetensors",
                },
            ]
        v = "2509" if raw_v == "2509" else "2511"
        unet_file = "qwen_image_edit_2509_fp8_e4m3fn.safetensors" if v == "2509" else "qwen_image_edit_2511_fp8mixed.safetensors"
        lora_4_file = self._ie_lora_filename(v, "4steps")
        lora_8_file = self._ie_lora_filename(v, "8steps")
        return [
            {
                "key": "unet",
                "category": "Model (UNET)",
                "name": unet_file,
                "subdir": "diffusion_models",
                "required": True,
                "size": "~20.4 GB",
                "url": f"https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI/resolve/main/split_files/diffusion_models/{unet_file}",
            },
            {
                "key": "clip",
                "category": "Text Encoder",
                "name": "qwen_2.5_vl_7b_fp8_scaled.safetensors",
                "subdir": "text_encoders",
                "required": True,
                "size": "~9.4 GB",
                "url": "https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors",
            },
            {
                "key": "vae",
                "category": "VAE",
                "name": "qwen_image_vae.safetensors",
                "subdir": "vae",
                "required": True,
                "size": "~254 MB",
                "url": "https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/vae/qwen_image_vae.safetensors",
            },
            {
                "key": "lora",
                "category": "LoRA (Optional 4-Step)",
                "name": lora_4_file,
                "subdir": "loras",
                "required": False,
                "size": "~850 MB",
                "url": self._ie_lora_url(v, lora_4_file),
            },
            {
                "key": "lora8",
                "category": "LoRA (Optional 8-Step)",
                "name": lora_8_file,
                "subdir": "loras",
                "required": False,
                "size": "~850 MB",
                "url": self._ie_lora_url(v, lora_8_file),
            },
        ]

    def _ie_find_models_roots(self) -> list[str]:
        return _candidate_model_base_dirs()

    def _ie_comfy_available_files(self) -> tuple[dict[str, set[str]], dict[str, dict[str, str]], bool]:
        """Query ComfyUI /object_info for installed UNET, CLIP, VAE and LoRA filenames."""
        found: dict[str, set[str]] = {"diffusion_models": set(), "text_encoders": set(), "vae": set(), "loras": set()}
        exact_paths: dict[str, dict[str, str]] = {"diffusion_models": {}, "text_encoders": {}, "vae": {}, "loras": {}}
        checked = True
        try:
            cfg_data = load_config()
            comfy_url = str(cfg_data.get("comfy_url") or "http://127.0.0.1:8188").rstrip("/")
            mapping = [
                ("UNETLoader", "unet_name", "diffusion_models"),
                ("CLIPLoader", "clip_name", "text_encoders"),
                ("VAELoader", "vae_name", "vae"),
                ("LoraLoaderModelOnly", "lora_name", "loras"),
            ]
            for node_name, field_name, subdir in mapping:
                req = urllib.request.Request(f"{comfy_url}/api/object_info/{node_name}")
                with urllib.request.urlopen(req, timeout=5.0) as resp:
                    info = json.loads(resp.read().decode("utf-8"))
                vals = (
                    info.get(node_name, {})
                    .get("input", {})
                    .get("required", {})
                    .get(field_name, [[]])[0]
                )
                if isinstance(vals, list):
                    for v in vals:
                        raw_v = str(v)
                        base = os.path.basename(raw_v.replace("\\", "/"))
                        found[subdir].add(base)
                        if base not in exact_paths[subdir] or raw_v == base:
                            exact_paths[subdir][base] = raw_v
        except Exception:
            checked = False
        return found, exact_paths, checked

    def _ie_check_models(self, version: str) -> tuple[list[dict], str, bool]:
        roots = self._ie_find_models_roots()
        comfy_files, exact_paths, comfy_checked = self._ie_comfy_available_files()
        specs = self._ie_model_specs(version)
        for item in specs:
            in_comfy = item["name"] in comfy_files.get(item["subdir"], set())
            found = in_comfy
            if not found:
                for r in roots:
                    if os.path.isfile(os.path.join(r, item["subdir"], item["name"])):
                        found = True
                        break
            item["installed"] = found
            item["in_comfy"] = in_comfy
            item["comfy_name"] = exact_paths.get(item["subdir"], {}).get(item["name"], item["name"])
        def _is_lora_dir(p: str) -> bool:
            b = os.path.basename(os.path.normpath(p)).lower()
            return b in ("lora", "loras") or b.endswith("_lora") or b.endswith("_loras")

        dl_roots = [r for r in roots if not _is_lora_dir(r)]
        target_root = ""
        for r in reversed(dl_roots):
            if any(os.path.isdir(os.path.join(r, sub)) for sub in ("diffusion_models", "text_encoders", "vae")):
                target_root = r
                break
        if not target_root:
            for r in dl_roots:
                if os.path.basename(os.path.normpath(r)).lower() == "models":
                    target_root = r
                    break
        if not target_root and dl_roots:
            target_root = dl_roots[0]
        return specs, target_root, comfy_checked

    def handle_ie_models_check(self, query_params: dict):
        version = (query_params.get("version") or ["2511"])[0]
        items, models_root, comfy_checked = self._ie_check_models(version)
        self.send_json({
            "ok": True,
            "version": version,
            "models_root": models_root,
            "comfy_checked": comfy_checked,
            "items": items,
        })

    def handle_ie_models_progress(self):
        with self._IE_DL_LOCK:
            self.send_json({"ok": True, **self._IE_DL_STATE})

    def handle_ie_models_download(self, post_body: bytes | None):
        with self._IE_DL_LOCK:
            if self._IE_DL_STATE.get("active"):
                self.send_json({"ok": False, "error": "Download läuft bereits."}, status=409)
                return
            try:
                data = json.loads((post_body or b"{}").decode("utf-8"))
            except Exception as e:
                self.send_json({"ok": False, "error": str(e)}, status=400)
                return
            version = str(data.get("version") or "2511")
            keys = set(data.get("keys") or [])
            items, models_root, _comfy_checked = self._ie_check_models(version)
            if not models_root:
                self.send_json({"ok": False, "error": "ComfyUI-Ordner (comfy_dir) ist in den Einstellungen nicht konfiguriert."}, status=400)
                return
            targets = [it for it in items if (not keys or it["key"] in keys) and not it["installed"]]
            if not targets:
                self._IE_DL_STATE.update({"active": False, "current_file": "", "percent": 100, "done": True, "error": ""})
                self.send_json({"ok": True, "message": "Alle ausgewählten Modelle sind bereits vorhanden."})
                return

            self._IE_DL_STATE.update({"active": True, "current_file": targets[0]["name"], "percent": 0, "done": False, "error": ""})

        def _worker():
            import urllib.request
            try:
                for idx, it in enumerate(targets):
                    dest_dir = os.path.join(models_root, it["subdir"])
                    os.makedirs(dest_dir, exist_ok=True)
                    dest = os.path.join(dest_dir, it["name"])
                    part = dest + ".part"
                    self._IE_DL_STATE["current_file"] = f"({idx + 1}/{len(targets)}) {it['name']}"
                    self._IE_DL_STATE["percent"] = 0
                    req = urllib.request.Request(it["url"], headers={"User-Agent": "tA-Studio-Cockpit"})
                    with urllib.request.urlopen(req, timeout=60) as resp:
                        total = int(resp.headers.get("Content-Length") or 0)
                        read_bytes = 0
                        with open(part, "wb") as f:
                            while True:
                                chunk = resp.read(1024 * 512)
                                if not chunk:
                                    break
                                f.write(chunk)
                                read_bytes += len(chunk)
                                if total > 0:
                                    with self._IE_DL_LOCK:
                                        self._IE_DL_STATE["percent"] = min(99, int(read_bytes * 100 / total))
                    os.replace(part, dest)
                with self._IE_DL_LOCK:
                    self._IE_DL_STATE.update({"active": False, "percent": 100, "done": True, "error": ""})
            except Exception as ex:
                with self._IE_DL_LOCK:
                    self._IE_DL_STATE.update({"active": False, "done": False, "error": str(ex)})

        threading.Thread(target=_worker, daemon=True).start()
        self.send_json({"ok": True, "started": len(targets)})

    def handle_image_edit_run(self, post_body: bytes | None):
        """Run Qwen-Image-Edit (2509 or 2511) workflow via ComfyUI."""
        try:
            data = json.loads((post_body or b"{}").decode("utf-8"))
        except Exception as e:
            self.send_json({"ok": False, "error": f"Invalid JSON: {e}"}, status=400)
            return

        raw_version = str(data.get("version") or "2511")
        version = raw_version if raw_version in ("2509", "2511", "2.1", "2.1-turbo") else "2511"
        signature_overlays = data.get("signature") if isinstance(data.get("signature"), list) else []
        lora_mode = str(data.get("lora_mode") or "none").strip()
        if lora_mode not in ("none", "4steps", "8steps"):
            lora_mode = "none"
        prompt_text = str(data.get("prompt") or "").strip()
        neg_text = str(data.get("neg_prompt") or "").strip()
        try:
            steps = int(data.get("steps") or 20)
            cfg = float(data.get("cfg") or 4.0)
            seed = int(data.get("seed") if data.get("seed") is not None else -1)
        except (TypeError, ValueError):
            self.send_json({"ok": False, "error": "Ungültige numerische Parameter (steps/cfg/seed)."}, status=400)
            return
        if seed < 0:
            import random
            seed = random.randint(0, 2**32 - 1)

        img1_b64 = str(data.get("image1_b64") or "").strip()
        img2_b64 = str(data.get("image2_b64") or "").strip()
        img3_b64 = str(data.get("image3_b64") or "").strip()
        img4_b64 = str(data.get("image4_b64") or "").strip()
        target_size = str(data.get("target_size") or "original").strip()
        if not img1_b64:
            self.send_json({"ok": False, "error": "Kein Eingabebild ausgewählt."}, status=400)
            return

        items, _root, _comfy_checked = self._ie_check_models(version)
        missing_req = [it["name"] for it in items if it["required"] and not it["installed"]]
        if lora_mode in ("4steps", "8steps"):
            lora_key = "lora" if lora_mode == "4steps" else "lora8"
            for it in items:
                if it["key"] == lora_key and not it["installed"]:
                    missing_req.append(it["name"])
        if missing_req:
            self.send_json({
                "ok": False,
                "missing_models": True,
                "missing": missing_req,
                "error": "Fehlende Modelle: " + ", ".join(missing_req),
            }, status=400)
            return

        cfg_data = load_config()
        comfy_url = str(cfg_data.get("comfy_url") or "http://127.0.0.1:8188").rstrip("/")
        comfy = comfy_client.ComfyClient(comfy_url)
        if not comfy.check_online(retries=1, timeout=2.5):
            self.send_json({"ok": False, "error": "ComfyUI ist nicht erreichbar."}, status=503)
            return

        def _upload_b64(b64_str: str, name_prefix: str) -> str:
            import base64
            import uuid
            import urllib.request
            raw_b64 = b64_str.split(",", 1)[1] if "," in b64_str else b64_str
            img_bytes = base64.b64decode(raw_b64)
            filename = f"{name_prefix}_{uuid.uuid4().hex[:8]}.png"
            boundary = f"----WebKitFormBoundary{uuid.uuid4().hex[:12]}"
            body = (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'
                f"Content-Type: image/png\r\n\r\n"
            ).encode("utf-8") + img_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
            req = urllib.request.Request(
                f"{comfy_url}/api/upload/image",
                data=body,
                headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                return res.get("name") or filename

        try:
            uploaded_1 = _upload_b64(img1_b64, "ie_in1")
            uploaded_2 = _upload_b64(img2_b64, "ie_in2") if img2_b64 else None
            uploaded_3 = _upload_b64(img3_b64, "ie_in3") if img3_b64 else None
            uploaded_4 = _upload_b64(img4_b64, "ie_in4") if img4_b64 else None

            comfy_names = {it["key"]: (it.get("comfy_name") or it["name"]) for it in items}
            if version in ("2.1", "2.1-turbo"):
                default_unet = (
                    "qwen_image_2.1_turbo_int8_convrot.safetensors"
                    if version == "2.1-turbo"
                    else "qwen_image_2.1_int8_convrot.safetensors"
                )
                unet_name = comfy_names.get("unet") or default_unet
                clip_name = comfy_names.get("clip") or "qwen3vl_8b_int8_convrot.safetensors"
                vae_name = comfy_names.get("vae") or "qwen_image_2.1_vae_bf16.safetensors"
                save_prefix = f"Qwen_Edit_{version.replace('.', '_')}"
                ie_out_dir = str(cfg_data.get("image_edit_output_dir") or "").strip()
                output_node = (
                    {"class_type": "PreviewImage", "inputs": {"images": ["12", 0]}}
                    if ie_out_dir
                    else {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": save_prefix}}
                )
                encode_inputs: dict = {
                    "clip": ["2", 0],
                    "vae": ["3", 0],
                    "prompt": prompt_text,
                    "negative_prompt": neg_text,
                    "resolution": 0,
                    "images.image_1": ["4", 0],
                }
                api_prompt = {
                    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": unet_name, "weight_dtype": "default"}},
                    "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip_name, "type": "qwen_image", "device": "default"}},
                    "3": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
                    "4": {"class_type": "LoadImage", "inputs": {"image": uploaded_1}},
                    "20": {"class_type": "QwenImage21Cache", "inputs": {"model": ["1", 0], "device": "auto", "dtype": "default"}},
                    "21": {"class_type": "ModelAttentionBackend", "inputs": {"model": ["20", 0], "attention": "comfy kitchen attention"}},
                    "7": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["21", 0], "shift": 3.1}},
                    "8": {"class_type": "CFGNorm", "inputs": {"model": ["7", 0], "strength": 1.0}},
                    "9": {"class_type": "TextEncodeQwenImage21", "inputs": encode_inputs},
                    "11": {
                        "class_type": "KSampler",
                        "inputs": {
                            "model": ["8", 0],
                            "positive": ["9", 0],
                            "negative": ["9", 1],
                            "latent_image": ["9", 2],
                            "seed": seed,
                            "steps": steps,
                            "cfg": cfg,
                            "sampler_name": "euler",
                            "scheduler": "simple",
                            "denoise": 1.0,
                        },
                    },
                    "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}},
                    "13": output_node,
                }
                if uploaded_2:
                    api_prompt["14"] = {"class_type": "LoadImage", "inputs": {"image": uploaded_2}}
                    api_prompt["9"]["inputs"]["images.image_2"] = ["14", 0]
                if uploaded_3:
                    api_prompt["15"] = {"class_type": "LoadImage", "inputs": {"image": uploaded_3}}
                    api_prompt["9"]["inputs"]["images.image_3"] = ["15", 0]
                if uploaded_4:
                    api_prompt["16"] = {"class_type": "LoadImage", "inputs": {"image": uploaded_4}}
                    api_prompt["9"]["inputs"]["images.image_4"] = ["16", 0]
                if target_size and target_size != "original" and "x" in target_size:
                    try:
                        tw_s, th_s = target_size.lower().split("x", 1)
                        tw, th = int(tw_s), int(th_s)
                        if tw >= 256 and th >= 256:
                            api_prompt["19"] = {"class_type": "EmptyLatentImage", "inputs": {"width": tw, "height": th, "batch_size": 1}}
                            api_prompt["11"]["inputs"]["latent_image"] = ["19", 0]
                    except Exception:
                        pass
            else:
                unet_name = comfy_names.get("unet") or ("qwen_image_edit_2509_fp8_e4m3fn.safetensors" if version == "2509" else "qwen_image_edit_2511_fp8mixed.safetensors")
                clip_name = comfy_names.get("clip") or "qwen_2.5_vl_7b_fp8_scaled.safetensors"
                vae_name = comfy_names.get("vae") or "qwen_image_vae.safetensors"
                shift_val = 3.0 if version == "2509" else 3.1
                save_prefix = f"Qwen_Edit_{version}"
                ie_out_dir = str(cfg_data.get("image_edit_output_dir") or "").strip()
                # Use PreviewImage when a dedicated image_edit_output_dir is configured so ComfyUI
                # does not also write an unsigned duplicate into its default output/ directory.
                output_node = (
                    {"class_type": "PreviewImage", "inputs": {"images": ["12", 0]}}
                    if ie_out_dir
                    else {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": save_prefix}}
                )

                api_prompt = {
                    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": unet_name, "weight_dtype": "default"}},
                    "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip_name, "type": "qwen_image", "device": "default"}},
                    "3": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
                    "4": {"class_type": "LoadImage", "inputs": {"image": uploaded_1}},
                    "5": {"class_type": "FluxKontextImageScale", "inputs": {"image": ["4", 0]}},
                    "6": {"class_type": "VAEEncode", "inputs": {"pixels": ["5", 0], "vae": ["3", 0]}},
                    "7": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": shift_val}},
                    "8": {"class_type": "CFGNorm", "inputs": {"model": ["7", 0], "strength": 1.0}},
                    "9": {
                        "class_type": "TextEncodeQwenImageEditPlus",
                        "inputs": {"clip": ["2", 0], "vae": ["3", 0], "image1": ["5", 0], "prompt": prompt_text},
                    },
                    "10": {
                        "class_type": "TextEncodeQwenImageEditPlus",
                        "inputs": {"clip": ["2", 0], "vae": ["3", 0], "image1": ["5", 0], "prompt": neg_text},
                    },
                    "11": {
                        "class_type": "KSampler",
                        "inputs": {
                            "model": ["8", 0],
                            "positive": ["9", 0],
                            "negative": ["10", 0],
                            "latent_image": ["6", 0],
                            "seed": seed,
                            "steps": steps,
                            "cfg": cfg,
                            "sampler_name": "euler",
                            "scheduler": "simple",
                            "denoise": 1.0,
                        },
                    },
                    "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}},
                    "13": output_node,
                }
                if uploaded_2:
                    api_prompt["14"] = {"class_type": "LoadImage", "inputs": {"image": uploaded_2}}
                    api_prompt["9"]["inputs"]["image2"] = ["14", 0]
                    api_prompt["10"]["inputs"]["image2"] = ["14", 0]
                if version == "2511":
                    # Qwen-Image-Edit-2511 uses index_timestep_zero for multi-reference latent alignment
                    api_prompt["17"] = {
                        "class_type": "FluxKontextMultiReferenceLatentMethod",
                        "inputs": {"conditioning": ["9", 0], "reference_latents_method": "index_timestep_zero"},
                    }
                    api_prompt["18"] = {
                        "class_type": "FluxKontextMultiReferenceLatentMethod",
                        "inputs": {"conditioning": ["10", 0], "reference_latents_method": "index_timestep_zero"},
                    }
                    api_prompt["11"]["inputs"]["positive"] = ["17", 0]
                    api_prompt["11"]["inputs"]["negative"] = ["18", 0]
                if lora_mode in ("4steps", "8steps"):
                    lora_key = "lora" if lora_mode == "4steps" else "lora8"
                    lora_file = comfy_names.get(lora_key) or self._ie_lora_filename(version, lora_mode)
                    api_prompt["15"] = {
                        "class_type": "LoraLoaderModelOnly",
                        "inputs": {"model": ["1", 0], "lora_name": lora_file, "strength_model": 1.0},
                    }
                    api_prompt["7"]["inputs"]["model"] = ["15", 0]

            prompt_id = comfy.queue_prompt(api_prompt)
            if not prompt_id:
                self.send_json({"ok": False, "error": "ComfyUI hat keine prompt_id zurückgegeben."}, status=500)
                return

            ie_meta = {
                "version": version,
                "prompt": prompt_text,
                "negative_prompt": neg_text,
                "steps": steps,
                "cfg": cfg,
                "seed": seed,
                "lora_mode": lora_mode,
                "target_size": target_size,
                "with_signature": bool(signature_overlays),
                "input_images": [x for x in (uploaded_1, uploaded_2, uploaded_3, uploaded_4) if x],
            }

            with ACTIVE_JOBS_LOCK:
                _prune_active_jobs_locked()
                ACTIVE_JOBS[prompt_id] = {
                    "status": "running",
                    "prompt_id": prompt_id,
                    "type": "image_edit",
                    "start_time": time.time(),
                    "ie_params": ie_meta,
                }

            def _apply_signature(img_bytes: bytes, overlays: list[dict]) -> bytes:
                if not overlays:
                    return img_bytes
                try:
                    import io
                    from PIL import Image, ImageDraw, ImageFont
                    im = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
                    w, h = im.size
                    font_dirs = [
                        os.path.join(BASE_DIR, "web", "fonts"),
                        os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"),
                    ]
                    comfy_dir = str(cfg_data.get("comfy_dir") or "").strip()
                    if comfy_dir:
                        font_dirs.insert(0, os.path.join(comfy_dir, "custom_nodes", "ComfyUI_Comfyroll_CustomNodes", "fonts"))
                    for model_root in _candidate_model_base_dirs():
                        cn_fonts = os.path.join(os.path.dirname(model_root), "custom_nodes", "ComfyUI_Comfyroll_CustomNodes", "fonts")
                        if cn_fonts not in font_dirs and os.path.isdir(cn_fonts):
                            font_dirs.insert(0, cn_fonts)
                    for ov in overlays:
                        if ov.get("type") == "image":
                            logo_fn = str(ov.get("filename") or "").strip()
                            if not logo_fn:
                                continue
                            try:
                                import urllib.parse
                                import urllib.request
                                lqs = urllib.parse.urlencode({"filename": logo_fn, "type": "input"})
                                with urllib.request.urlopen(f"{comfy_url}/api/view?{lqs}", timeout=10) as lresp:
                                    logo_bytes = lresp.read()
                                logo_im = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
                                scale = max(0.05, min(0.50, float(ov.get("scale") or 0.25)))
                                nw = max(1, int(logo_im.width * scale))
                                nh = max(1, int(logo_im.height * scale))
                                logo_im = logo_im.resize((nw, nh), Image.Resampling.LANCZOS)
                                lx = int(ov.get("pos_x") or 0)
                                ly = int(ov.get("pos_y") or 0)
                                layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
                                layer.paste(logo_im, (lx, ly), logo_im)
                                im = Image.alpha_composite(im, layer)
                            except Exception:
                                pass
                            continue
                        txt = str(ov.get("text") or "").strip()
                        if not txt:
                            continue
                        font_size = max(8, int(ov.get("font_size") or 18))
                        font_name = str(ov.get("font_name") or "").strip()
                        font_obj = None
                        for fd in font_dirs:
                            cand = os.path.join(fd, font_name) if font_name else ""
                            if cand and os.path.isfile(cand):
                                try:
                                    font_obj = ImageFont.truetype(cand, font_size)
                                    break
                                except Exception:
                                    pass
                        if font_obj is None:
                            for fallback in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
                                for fd in font_dirs:
                                    cand = os.path.join(fd, fallback)
                                    if os.path.isfile(cand):
                                        try:
                                            font_obj = ImageFont.truetype(cand, font_size)
                                            break
                                        except Exception:
                                            pass
                                if font_obj is not None:
                                    break
                        if font_obj is None:
                            font_obj = ImageFont.load_default()
                        color_str = str(ov.get("font_color") or "white").strip()
                        align = str(ov.get("align") or "bottom").lower()
                        justify = str(ov.get("justify") or "right").lower()
                        margins = max(0, int(ov.get("margins") or 0))
                        pos_x = int(ov.get("pos_x") or 0)
                        pos_y = int(ov.get("pos_y") or 0)

                        tmp_draw = ImageDraw.Draw(im)
                        bbox = tmp_draw.textbbox((0, 0), txt, font=font_obj)
                        tw = bbox[2] - bbox[0]
                        th = bbox[3] - bbox[1]

                        if justify == "left":
                            x = margins + pos_x
                        elif justify == "center":
                            x = (w - tw) // 2 + pos_x
                        else:
                            x = w - tw - margins + pos_x

                        if align == "top":
                            y = margins + pos_y
                        elif align == "middle" or align == "center":
                            y = (h - th) // 2 + pos_y
                        else:
                            y = h - th - margins + pos_y

                        overlay_layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
                        odraw = ImageDraw.Draw(overlay_layer)
                        if color_str.lower() == "auto":
                            rx0 = max(0, min(w - 1, x))
                            ry0 = max(0, min(h - 1, y))
                            rx1 = max(rx0 + 1, min(w, x + max(1, tw)))
                            ry1 = max(ry0 + 1, min(h, y + max(1, th)))
                            region = im.crop((rx0, ry0, rx1, ry1)).convert("L")
                            px = list(region.getdata())
                            avg_lum = (sum(px) / len(px)) if px else 0
                            color_str = "black" if avg_lum > 140 else "white"
                        shadow_col = (255, 255, 255, 140) if color_str.lower() == "black" else (0, 0, 0, 140)
                        try:
                            odraw.text((x + 1, y + 1), txt, font=font_obj, fill=shadow_col)
                            odraw.text((x, y), txt, font=font_obj, fill=color_str)
                        except Exception:
                            odraw.text((x + 1, y + 1), txt, font=font_obj, fill=(0, 0, 0, 140))
                            odraw.text((x, y), txt, font=font_obj, fill="white")
                        im = Image.alpha_composite(im, overlay_layer)

                    out_buf = io.BytesIO()
                    im.convert("RGB").save(out_buf, format="PNG")
                    return out_buf.getvalue()
                except Exception:
                    return img_bytes

            def watch_image_edit(pid: str, cid: str):
                ws_url = comfy_url.replace("http://", "ws://").replace("https://", "wss://").rstrip("/") + f"/ws?clientId={cid}"
                prog_tracker = _PhasedProgressTracker()
                try:
                    from websockets.sync.client import connect
                    with connect(ws_url, close_timeout=2) as ws:
                        start_ts = time.time()
                        while time.time() - start_ts < 240.0:
                            with ACTIVE_JOBS_LOCK:
                                if ACTIVE_JOBS.get(pid, {}).get("status") in ("cancelled", "interrupted"):
                                    return
                            try:
                                raw = ws.recv(timeout=0.8)
                            except TimeoutError:
                                continue
                            except Exception:
                                break
                            if not isinstance(raw, str):
                                continue
                            try:
                                msg = json.loads(raw)
                            except Exception:
                                continue
                            m_type = msg.get("type")
                            m_data = msg.get("data", {})
                            m_pid = m_data.get("prompt_id")
                            if m_type == "executing" and (m_pid == pid or not m_pid):
                                prog_tracker.on_executing(m_data.get("node"))
                            elif m_type == "progress" and (m_pid == pid or not m_pid):
                                val = m_data.get("value")
                                max_val = m_data.get("max")
                                if val is not None and max_val is not None:
                                    prog_payload = prog_tracker.update(val, max_val, m_data.get("node"))
                                    with ACTIVE_JOBS_LOCK:
                                        if pid in ACTIVE_JOBS:
                                            ACTIVE_JOBS[pid]["progress"] = prog_payload
                            elif m_type == "execution_interrupted" and (m_pid == pid or not m_pid):
                                with ACTIVE_JOBS_LOCK:
                                    if pid in ACTIVE_JOBS:
                                        ACTIVE_JOBS[pid]["status"] = "interrupted"
                                        ACTIVE_JOBS[pid]["finished_at"] = time.time()
                                return
                            elif m_type == "execution_error" and (m_pid == pid or not m_pid):
                                err_msg = str(m_data.get("exception_message") or "ComfyUI Fehler").strip()
                                with ACTIVE_JOBS_LOCK:
                                    if pid in ACTIVE_JOBS:
                                        ACTIVE_JOBS[pid]["status"] = "error"
                                        ACTIVE_JOBS[pid]["error"] = err_msg
                                        ACTIVE_JOBS[pid]["finished_at"] = time.time()
                                return
                            elif m_type == "execution_success" and (m_pid == pid or not m_pid):
                                break
                except Exception:
                    pass

                try:
                    history = comfy.get_history(pid, timeout=180.0)
                    status_obj = history.get("status") or {}
                    if status_obj.get("status_str") == "error":
                        err_msg = "ComfyUI Fehler bei Image Edit."
                        for msg_item in status_obj.get("messages") or []:
                            if isinstance(msg_item, list) and len(msg_item) >= 2 and msg_item[0] == "execution_error":
                                if isinstance(msg_item[1], dict) and msg_item[1].get("exception_message"):
                                    err_msg = str(msg_item[1]["exception_message"]).strip()
                                    break
                        with ACTIVE_JOBS_LOCK:
                            if pid in ACTIVE_JOBS:
                                ACTIVE_JOBS[pid]["status"] = "error"
                                ACTIVE_JOBS[pid]["error"] = err_msg
                                ACTIVE_JOBS[pid]["finished_at"] = time.time()
                        return

                    outputs = history.get("outputs", {})
                    for _nid, out in outputs.items():
                        imgs = out.get("images") or []
                        if imgs:
                            info = imgs[0]
                            import urllib.parse
                            import urllib.request
                            import base64
                            qs = urllib.parse.urlencode({
                                "filename": info["filename"],
                                "subfolder": info.get("subfolder", ""),
                                "type": info.get("type", "output"),
                            })
                            with urllib.request.urlopen(f"{comfy_url}/api/view?{qs}", timeout=20) as resp:
                                out_bytes = resp.read()
                            if signature_overlays:
                                out_bytes = _apply_signature(out_bytes, signature_overlays)
                            try:
                                import io
                                from PIL import Image, PngImagePlugin
                                pil_img = Image.open(io.BytesIO(out_bytes))
                                png_info = PngImagePlugin.PngInfo()
                                for k, v in (pil_img.info or {}).items():
                                    if isinstance(v, str):
                                        png_info.add_text(k, v)
                                png_info.add_text("studio_image_edit", json.dumps(ie_meta, ensure_ascii=False))
                                png_info.add_text("prompt", json.dumps(api_prompt, ensure_ascii=False))
                                buf = io.BytesIO()
                                pil_img.save(buf, format="PNG", pnginfo=png_info)
                                out_bytes = buf.getvalue()
                            except Exception:
                                pass
                            saved_filename = info["filename"]
                            if ie_out_dir:
                                if info.get("type") == "temp" or saved_filename.startswith("ComfyUI_temp_"):
                                    saved_filename = f"{save_prefix}_{time.strftime('%Y%m%d_%H%M%S')}_{seed}.png"
                                os.makedirs(ie_out_dir, exist_ok=True)
                                with open(os.path.join(ie_out_dir, saved_filename), "wb") as out_f:
                                    out_f.write(out_bytes)
                            out_b64 = base64.b64encode(out_bytes).decode("ascii")
                            with ACTIVE_JOBS_LOCK:
                                if pid in ACTIVE_JOBS and ACTIVE_JOBS[pid].get("status") not in ("cancelled", "interrupted"):
                                    ACTIVE_JOBS[pid]["image_url"] = f"data:image/png;base64,{out_b64}"
                                    ACTIVE_JOBS[pid]["filename"] = saved_filename
                                    ACTIVE_JOBS[pid]["status"] = "done"
                                    ACTIVE_JOBS[pid]["finished_at"] = time.time()
                            return

                    with ACTIVE_JOBS_LOCK:
                        if pid in ACTIVE_JOBS and ACTIVE_JOBS[pid].get("status") not in ("cancelled", "interrupted"):
                            ACTIVE_JOBS[pid]["status"] = "error"
                            ACTIVE_JOBS[pid]["error"] = "Kein Ausgabebild von ComfyUI erhalten."
                            ACTIVE_JOBS[pid]["finished_at"] = time.time()
                except Exception as exc:
                    with ACTIVE_JOBS_LOCK:
                        if pid in ACTIVE_JOBS and ACTIVE_JOBS[pid].get("status") not in ("cancelled", "interrupted"):
                            ACTIVE_JOBS[pid]["status"] = "error"
                            ACTIVE_JOBS[pid]["error"] = str(exc)
                            ACTIVE_JOBS[pid]["finished_at"] = time.time()

            threading.Thread(target=watch_image_edit, args=(prompt_id, comfy.client_id), daemon=True).start()
            self.send_json({"ok": True, "prompt_id": prompt_id})
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)}, status=500)

    def handle_generate(self, post_body: bytes | None):
        if not post_body:
            self.send_json({"error": "No body provided"}, status=400)
            return

        try:
            params = json.loads(post_body.decode("utf-8"))
        except Exception as e:
            self.send_json({"error": f"Invalid JSON: {e}"}, status=400)
            return

        # 1. Persist the UI state in config.json
        cfg = load_config()
        cfg["ui_state"] = params
        save_config(cfg)

        # 2. Build the ComfyUI API prompt
        try:
            job_client_id = str(uuid.uuid4())
            client = ComfyClient(COMFY_URL, client_id=job_client_id)
            if not client.check_online():
                self.send_json({"error": f"ComfyUI ist nicht erreichbar unter {COMFY_URL}!"}, status=503)
                return

            # Snapshot existing output files
            out_dir = get_output_dir()
            existing_files = {rel for _, rel, _ in scan_output_images(out_dir)}

            seed_val = int(params.get("seed", 0))
            if params.get("seedMode") == "randomize" or seed_val == 0:
                seed_val = random.randint(100000000000, 999999999999999)

            sampler_preset_name = params.get("sampler_preset", "Minimax H3 Image")
            resolved_sampler_cfg = None
            resolved_sampler_steps = None
            resolved_sampler_name = None
            live_sampler_names: list[str] = []
            if params.get("sampler_cfg") is not None:
                try:
                    resolved_sampler_cfg = float(params["sampler_cfg"])
                except (TypeError, ValueError):
                    resolved_sampler_cfg = None
            sampler_map = dict(DEFAULT_SAMPLER_PRESETS)
            try:
                live_samplers = self._fetch_comfy_json(f"{COMFY_URL}/api/ta_sampler_presets/list", timeout=1.5)
                if isinstance(live_samplers, dict) and live_samplers:
                    sampler_map.update(live_samplers)
                    live_sampler_names = [str(k) for k in live_samplers.keys()]
            except Exception:
                pass
            norm_target = re.sub(r"[^a-z0-9]", "", str(sampler_preset_name).lower())
            for s_key, s_val in sampler_map.items():
                if isinstance(s_val, dict) and (
                    s_key == sampler_preset_name
                    or re.sub(r"[^a-z0-9]", "", s_key.lower()) == norm_target
                ):
                    if s_key in live_sampler_names:
                        sampler_preset_name = s_key
                    if resolved_sampler_cfg is None and s_val.get("cfg") is not None:
                        try:
                            resolved_sampler_cfg = float(s_val["cfg"])
                        except (TypeError, ValueError):
                            pass
                    if s_val.get("steps") is not None:
                        try:
                            resolved_sampler_steps = int(s_val["steps"])
                        except (TypeError, ValueError):
                            pass
                    if s_val.get("sampler_name"):
                        resolved_sampler_name = str(s_val["sampler_name"])
                    break

            sel_model_name = params.get("model_preset", "Minimax H3 Image")
            is_ideogram_preset = "ideogram" in str(sel_model_name).lower()
            if not is_ideogram_preset:
                try:
                    m_data = self._fetch_comfy_json(f"{COMFY_URL}/api/ta_model_presets/list", timeout=1.5)
                    m_list = m_data if isinstance(m_data, list) else (m_data.get("presets", []) if isinstance(m_data, dict) else [])
                    for mp in m_list:
                        if isinstance(mp, dict) and mp.get("name") == sel_model_name:
                            if str(mp.get("clip_type", "")).lower() == "ideogram4":
                                is_ideogram_preset = True
                            break
                except Exception:
                    pass

            prompt_dict = build_flexmod_api_prompt(
                wf_path=WORKFLOW_PATH,
                model_preset=sel_model_name,
                sampler_preset=sampler_preset_name,
                prompt=params.get("prompt", ""),
                additional_prompt=params.get("additional_prompt", ""),
                neg_prompt=params.get("neg_prompt", ""),
                width=int(params.get("width", 1920)),
                height=int(params.get("height", 1088)),
                aspect_ratio=params.get("aspect_ratio", "16:9"),
                snap=int(params.get("snap", 16)),
                batch_size=int(params.get("batch_size", 1)),
                smart_llm=bool(params.get("smart_llm", False)),
                llm_mode=params.get("llm_mode", "t2i" if params.get("smart_llm") else "off"),
                llm_model=params.get("llm_model", ""),
                llm_system_prompt=str(params.get("llm_system_prompt", "")),
                llm_user_prompt=str(params.get("llm_user_prompt", "")),
                llm_temperature=float(params["llm_temperature"]) if params.get("llm_temperature") is not None else None,
                llm_max_tokens=int(params["llm_max_tokens"]) if params.get("llm_max_tokens") is not None else None,
                llm_request_timeout=int(params["llm_request_timeout"]) if params.get("llm_request_timeout") is not None else None,
                llm_thinking_mode=bool(params.get("llm_thinking_mode", False)),
                llm_unload_image_models_first=bool(params.get("llm_unload_image_models_first", True)),
                llm_unload_llm_after=bool(params.get("llm_unload_llm_after", True)),
                llm_controller_mode=params.get("llm_controller_mode", "Generated Only"),
                prompt_controller_mode=params.get("prompt_controller_mode", params.get("llm_controller_mode", "Manual Only")),
                delimiter=params.get("delimiter", ", "),
                i2i_image=params.get("i2i_image", ""),
                seed=seed_val,
                flux_guidance=float(params.get("flux_guidance", 3.5)),
                sharpen_enabled=bool(params.get("sharpen_enabled", True)),
                sharpen=float(params.get("sharpen", 0.26)),
                sve_enabled=bool(params.get("sve_enabled", False)),
                sve_auto=bool(params.get("sve_auto", True)),
                sve_strength=float(params.get("sve_strength", 25.0)),
                sve_randomize_percent=float(params.get("sve_randomize_percent", 60.0)),
                sve_noise_insert=str(params.get("sve_noise_insert", "noise on beginning steps")),
                sve_steps_switchover_percent=float(params.get("sve_steps_switchover_percent", 20.0)),
                sve_mask_starts_at=str(params.get("sve_mask_starts_at", "beginning")),
                sve_mask_percent=float(params.get("sve_mask_percent", 0.0)),
                film_grain_enabled=bool(params.get("film_grain_enabled", False)),
                film_grain_gray_scale=bool(params.get("film_grain_gray_scale", False)),
                film_grain_type=str(params.get("film_grain_type", "Fine")),
                film_grain_sat=float(params.get("film_grain_sat", 0.15)),
                film_grain_power=float(params.get("film_grain_power", 0.40)),
                film_grain_shadows=float(params.get("film_grain_shadows", 0.20)),
                film_grain_highs=float(params.get("film_grain_highs", 0.20)),
                film_grain_scale=float(params.get("film_grain_scale", 0.65)),
                film_grain_sharpen=int(params.get("film_grain_sharpen", 0)),
                film_grain_src_gamma=float(params.get("film_grain_src_gamma", 1.0)),
                use_seed_vr2=bool(params.get("use_seed_vr2", False)),
                seedvr2_model=str(params.get("seedvr2_model", "seedvr2_ema_7b_fp16.safetensors")),
                seedvr2_resolution=int(params.get("seedvr2_resolution", 3840)),
                seedvr2_max_resolution=int(params.get("seedvr2_max_resolution", 3840)),
                seedvr2_color_correction=str(params.get("seedvr2_color_correction", "lab")),
                seedvr2_blocks_to_swap=int(params.get("seedvr2_blocks_to_swap", 4)),
                seedvr2_attention_mode=str(params.get("seedvr2_attention_mode", "sageattn_2")),
                seedvr2_input_noise_scale=float(params.get("seedvr2_input_noise_scale", 0.0)),
                seedvr2_latent_noise_scale=float(params.get("seedvr2_latent_noise_scale", 0.0)),
                seedvr2_tiled=bool(params.get("seedvr2_tiled", True)),
                seedvr2_cache_model=bool(params.get("seedvr2_cache_model", False)),
                seedvr2_torch_compile=bool(params.get("seedvr2_torch_compile", False)),
                seedvr2_compile_mode=str(params.get("seedvr2_compile_mode", "default")),
                save_format=params.get("save_format", "webp"),
                save_txt_main=bool(params.get("save_txt_main", False)),
                extra_save_enabled=bool(params.get("extra_save_enabled", False)),
                extra_save_format=str(params.get("extra_save_format", "webp")),
                extra_save_quality=str(params.get("extra_save_quality", "95")),
                extra_save_txt=bool(params.get("extra_save_txt", False)),
                fn_output_folder=str(params.get("fn_output_folder", "")),
                fn_subfolder=str(params.get("fn_subfolder", "")),
                fn_extra_subfolder=str(params.get("fn_extra_subfolder", "JPEG")),
                fn_name_prefix=str(params.get("fn_name_prefix", "")),
                fn_wf_version=str(params.get("fn_wf_version", "TA-FLEXMOD")),
                fn_upscaled_suffix=str(params.get("fn_upscaled_suffix", "UPSCALED")),
                fn_delimiter=str(params.get("fn_delimiter", "-")),
                fn_date_format=str(params.get("fn_date_format", "%Y%m%d%H%M")),
                overlay_ai_enabled=bool(params.get("overlay_ai_enabled", False)),
                overlay_ai_text=str(params.get("overlay_ai_text", "Created with AI '26")),
                overlay_ai_font=str(params.get("overlay_ai_font", "Caveat-VariableFont_wght.ttf")),
                overlay_ai_size=int(params.get("overlay_ai_size", 14)),
                overlay_ai_color=str(params.get("overlay_ai_color", "white")),
                overlay_ai_align=str(params.get("overlay_ai_align", "bottom")),
                overlay_ai_justify=str(params.get("overlay_ai_justify", "left")),
                overlay_ai_pos_x=int(params.get("overlay_ai_pos_x", 10)),
                overlay_ai_pos_y=int(params.get("overlay_ai_pos_y", -15)),
                overlay_ai_rotation=float(params.get("overlay_ai_rotation", 0)),
                overlay_ai_margins=int(params.get("overlay_ai_margins", 0)),
                overlay_sig_enabled=bool(params.get("overlay_sig_enabled", True)),
                overlay_sig_text=str(params.get("overlay_sig_text", "thomo.ART")),
                overlay_sig_font=str(params.get("overlay_sig_font", "Caveat-VariableFont_wght.ttf")),
                overlay_sig_size=int(params.get("overlay_sig_size", 14)),
                overlay_sig_color=str(params.get("overlay_sig_color", "white")),
                overlay_sig_align=str(params.get("overlay_sig_align", "bottom")),
                overlay_sig_justify=str(params.get("overlay_sig_justify", "right")),
                overlay_sig_pos_x=int(params.get("overlay_sig_pos_x", -15)),
                overlay_sig_pos_y=int(params.get("overlay_sig_pos_y", -15)),
                overlay_sig_rotation=float(params.get("overlay_sig_rotation", 0)),
                overlay_sig_margins=int(params.get("overlay_sig_margins", 0)),
                overlay_img_enabled=bool(params.get("overlay_img_enabled", False)),
                overlay_img_file=str(params.get("overlay_img_file", "")),
                overlay_img_pos_x=int(params.get("overlay_img_pos_x", 0)),
                overlay_img_pos_y=int(params.get("overlay_img_pos_y", 0)),
                overlay_img_scale=float(params.get("overlay_img_scale", 1.0)),
                overlay_img_opacity=float(params.get("overlay_img_opacity", 100.0)),
                overlay_img_rotation=float(params.get("overlay_img_rotation", 0)),
                sage_enable=bool(params.get("sage_enable", False)),
                torch_enable=bool(params.get("torch_enable", False)),
                sage_mode=str(params.get("sage_mode", "sageattn_qk_int8_pv_fp16_cuda")),
                kitchen_enable=bool(params.get("kitchen_enable", True)),
                loras=params.get("loras", []),
                sampler_cfg=resolved_sampler_cfg,
                sampler_steps=resolved_sampler_steps,
                sampler_name=resolved_sampler_name,
                valid_sampler_presets=live_sampler_names or None,
                is_ideogram=is_ideogram_preset,
                ideogram_mu=float(params.get("ideogram_mu", 1.25)),
                ideogram_std=float(params.get("ideogram_std", 2.25)),
                ideogram_alpha=float(params.get("ideogram_alpha", 0.25)),
                plato_key=str(params.get("plato_key", "") or "").strip(),
            )

            with open(WORKFLOW_PATH, "r", encoding="utf-8") as wf_f:
                wf_data = json.load(wf_f)

            # Sync Pixaroma Node 2120 and EmptyLatentImage Node 2121 into workflow metadata
            res_obj = {
                "mode": params.get("pix_mode", "preset"),
                "ratio": params.get("aspect_ratio", "16:9"),
                "w": int(params.get("width", 1920)),
                "h": int(params.get("height", 1088)),
                "custom_w": int(params.get("width", 1920)),
                "custom_h": int(params.get("height", 1088)),
                "custom_ratio_w": int(params.get("custom_ratio_w", 16)),
                "custom_ratio_h": int(params.get("custom_ratio_h", 9)),
                "snap": int(params.get("snap", 16)),
                "batch": int(params.get("batch_size", 1)),
            }
            for n in wf_data.get("nodes", []):
                if n.get("id") == 2120:
                    if "properties" in n:
                        n["properties"]["resolutionState"] = json.dumps(res_obj)
                    if "widgets_values" in n and n["widgets_values"]:
                        n["widgets_values"][0] = res_obj
                    if "widgets_values_named" in n and "resolution_ui" in n["widgets_values_named"]:
                        n["widgets_values_named"]["resolution_ui"] = res_obj
                elif n.get("id") == 2121:
                    if "widgets_values" in n and len(n["widgets_values"]) >= 3:
                        n["widgets_values"][0] = int(params.get("width", 1920))
                        n["widgets_values"][1] = int(params.get("height", 1088))
                        n["widgets_values"][2] = int(params.get("batch_size", 1))
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["width"] = int(params.get("width", 1920))
                        n["widgets_values_named"]["height"] = int(params.get("height", 1088))
                        n["widgets_values_named"]["batch_size"] = int(params.get("batch_size", 1))
                elif n.get("id") == 1981:
                    sw_ai = bool(params.get("overlay_ai_enabled", False))
                    if "widgets_values" in n and n["widgets_values"]:
                        n["widgets_values"][0] = sw_ai
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["switch"] = sw_ai
                elif n.get("id") == 1978:
                    txt_ai = str(params.get("overlay_ai_text", "Created with AI '26"))
                    font_ai = str(params.get("overlay_ai_font", "Caveat-VariableFont_wght.ttf"))
                    sz_ai = int(params.get("overlay_ai_size", 14))
                    col_ai = str(params.get("overlay_ai_color", "white"))
                    align_ai = str(params.get("overlay_ai_align", "bottom"))
                    justify_ai = str(params.get("overlay_ai_justify", "left"))
                    pos_x_ai = int(params.get("overlay_ai_pos_x", 10))
                    pos_y_ai = int(params.get("overlay_ai_pos_y", -15))
                    rot_ai = float(params.get("overlay_ai_rotation", 0))
                    margins_ai = int(params.get("overlay_ai_margins", 0))
                    if "widgets_values" in n and len(n["widgets_values"]) >= 4:
                        n["widgets_values"][0] = txt_ai
                        n["widgets_values"][1] = font_ai
                        n["widgets_values"][2] = sz_ai
                        n["widgets_values"][3] = col_ai
                        if len(n["widgets_values"]) > 4:
                            n["widgets_values"][4] = align_ai
                        if len(n["widgets_values"]) > 5:
                            n["widgets_values"][5] = justify_ai
                        if len(n["widgets_values"]) > 6:
                            n["widgets_values"][6] = margins_ai
                        if len(n["widgets_values"]) > 8:
                            n["widgets_values"][8] = pos_x_ai
                        if len(n["widgets_values"]) > 9:
                            n["widgets_values"][9] = pos_y_ai
                        if len(n["widgets_values"]) > 10:
                            n["widgets_values"][10] = rot_ai
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["text"] = txt_ai
                        n["widgets_values_named"]["font_name"] = font_ai
                        n["widgets_values_named"]["font_size"] = sz_ai
                        n["widgets_values_named"]["font_color"] = col_ai
                        n["widgets_values_named"]["align"] = align_ai
                        n["widgets_values_named"]["justify"] = justify_ai
                        n["widgets_values_named"]["margins"] = margins_ai
                        n["widgets_values_named"]["position_x"] = pos_x_ai
                        n["widgets_values_named"]["position_y"] = pos_y_ai
                        n["widgets_values_named"]["rotation_angle"] = rot_ai
                elif n.get("id") == 1982:
                    sw_sig = bool(params.get("overlay_sig_enabled", True))
                    if "widgets_values" in n and n["widgets_values"]:
                        n["widgets_values"][0] = sw_sig
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["switch"] = sw_sig
                elif n.get("id") == 1979:
                    txt_sig = str(params.get("overlay_sig_text", "thomo.ART"))
                    font_sig = str(params.get("overlay_sig_font", "Caveat-VariableFont_wght.ttf"))
                    sz_sig = int(params.get("overlay_sig_size", 14))
                    col_sig = str(params.get("overlay_sig_color", "white"))
                    align_sig = str(params.get("overlay_sig_align", "bottom"))
                    justify_sig = str(params.get("overlay_sig_justify", "right"))
                    pos_x_sig = int(params.get("overlay_sig_pos_x", -15))
                    pos_y_sig = int(params.get("overlay_sig_pos_y", -15))
                    rot_sig = float(params.get("overlay_sig_rotation", 0))
                    margins_sig = int(params.get("overlay_sig_margins", 0))
                    if "widgets_values" in n and len(n["widgets_values"]) >= 4:
                        n["widgets_values"][0] = txt_sig
                        n["widgets_values"][1] = font_sig
                        n["widgets_values"][2] = sz_sig
                        n["widgets_values"][3] = col_sig
                        if len(n["widgets_values"]) > 4:
                            n["widgets_values"][4] = align_sig
                        if len(n["widgets_values"]) > 5:
                            n["widgets_values"][5] = justify_sig
                        if len(n["widgets_values"]) > 6:
                            n["widgets_values"][6] = margins_sig
                        if len(n["widgets_values"]) > 8:
                            n["widgets_values"][8] = pos_x_sig
                        if len(n["widgets_values"]) > 9:
                            n["widgets_values"][9] = pos_y_sig
                        if len(n["widgets_values"]) > 10:
                            n["widgets_values"][10] = rot_sig
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["text"] = txt_sig
                        n["widgets_values_named"]["font_name"] = font_sig
                        n["widgets_values_named"]["font_size"] = sz_sig
                        n["widgets_values_named"]["font_color"] = col_sig
                        n["widgets_values_named"]["align"] = align_sig
                        n["widgets_values_named"]["justify"] = justify_sig
                        n["widgets_values_named"]["margins"] = margins_sig
                        n["widgets_values_named"]["position_x"] = pos_x_sig
                        n["widgets_values_named"]["position_y"] = pos_y_sig
                        n["widgets_values_named"]["rotation_angle"] = rot_sig
                elif n.get("id") == 2134:
                    sw_img = bool(params.get("overlay_img_enabled", False))
                    if "widgets_values" in n and n["widgets_values"]:
                        n["widgets_values"][0] = sw_img
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["switch"] = sw_img
                elif n.get("id") == 2131:
                    img_file = str(params.get("overlay_img_file", ""))
                    if "widgets_values" in n and n["widgets_values"]:
                        n["widgets_values"][0] = img_file
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["image"] = img_file
                elif n.get("id") in (2135, 2137):
                    scale_img = round(max(0.05, min(0.50, float(params.get("overlay_img_scale", 0.25)))), 3)
                    if "widgets_values" in n and len(n["widgets_values"]) >= 2:
                        n["widgets_values"][1] = scale_img
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["scale_by"] = scale_img
                elif n.get("id") == 2133:
                    pos_x_img = max(0, int(params.get("overlay_img_pos_x", 0)))
                    pos_y_img = max(0, int(params.get("overlay_img_pos_y", 0)))
                    if "widgets_values" in n and len(n["widgets_values"]) >= 3:
                        n["widgets_values"][0] = pos_x_img
                        n["widgets_values"][1] = pos_y_img
                        n["widgets_values"][2] = False
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["x"] = pos_x_img
                        n["widgets_values_named"]["y"] = pos_y_img
                        n["widgets_values_named"]["resize_source"] = False
                elif n.get("id") == 1229:
                    txt_mode = "enabled" if bool(params.get("save_txt_main", False)) else "disabled"
                    if "widgets_values" in n and len(n["widgets_values"]) >= 2:
                        n["widgets_values"][1] = txt_mode
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["save_txt"] = txt_mode
                elif n.get("id") in (1619, 1620):
                    is_extra = bool(params.get("extra_save_enabled", False))
                    if n.get("id") == 1620:
                        is_extra = is_extra and bool(params.get("use_seed_vr2", False))
                    ex_format = str(params.get("extra_save_format", "webp"))
                    ex_qual = str(params.get("extra_save_quality", "95"))
                    ex_txt = "enabled" if bool(params.get("extra_save_txt", False)) else "disabled"
                    if "widgets_values" in n and len(n["widgets_values"]) >= 5:
                        n["widgets_values"][1] = is_extra
                        n["widgets_values"][2] = ex_txt
                        n["widgets_values"][3] = ex_format
                        n["widgets_values"][4] = ex_qual
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["enabled"] = is_extra
                        n["widgets_values_named"]["save_txt"] = ex_txt
                        n["widgets_values_named"]["save_format"] = ex_format
                        n["widgets_values_named"]["jpeg_quality"] = ex_qual
                elif n.get("id") in (1216, 2041, 1583):
                    fn_out = str(params.get("fn_output_folder", ""))
                    fn_sub = str(params.get("fn_subfolder", "")) if n.get("id") == 1216 else str(params.get("fn_extra_subfolder", "JPEG"))
                    fn_pre = str(params.get("fn_name_prefix", ""))
                    fn_ver = str(params.get("fn_wf_version", "TA-FLEXMOD"))
                    fn_ups = str(params.get("fn_upscaled_suffix", "UPSCALED"))
                    fn_del = str(params.get("fn_delimiter", "-"))
                    fn_dat = str(params.get("fn_date_format", "%Y%m%d%H%M"))
                    if "widgets_values" in n and len(n["widgets_values"]) >= 7:
                        n["widgets_values"][0] = fn_out
                        n["widgets_values"][1] = fn_sub
                        n["widgets_values"][2] = fn_pre
                        n["widgets_values"][3] = fn_ver
                        n["widgets_values"][4] = fn_ups
                        n["widgets_values"][5] = fn_del
                        n["widgets_values"][6] = fn_dat
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["output_folder"] = fn_out
                        n["widgets_values_named"]["subfolder"] = fn_sub
                        n["widgets_values_named"]["name_prefix"] = fn_pre
                        n["widgets_values_named"]["wf_version"] = fn_ver
                        n["widgets_values_named"]["upscaled_suffix"] = fn_ups
                        n["widgets_values_named"]["delimiter"] = fn_del
                        n["widgets_values_named"]["date_format"] = fn_dat
                elif n.get("id") == 2122:
                    sh_enabled = bool(params.get("sharpen_enabled", True))
                    n["mode"] = 0 if sh_enabled else 4
                    sh_val = float(params.get("sharpen", 0.26))
                    if "widgets_values" in n and n["widgets_values"]:
                        n["widgets_values"][0] = sh_val
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["strength"] = sh_val
                elif n.get("id") == 1912:
                    s_en = bool(params.get("sage_enable", False))
                    t_en = bool(params.get("torch_enable", False))
                    s_mode = str(params.get("sage_mode", "sageattn_qk_int8_pv_fp16_cuda"))
                    k_en = bool(params.get("kitchen_enable", True))
                    if "widgets_values" in n and len(n["widgets_values"]) >= 4:
                        n["widgets_values"][0] = s_en
                        n["widgets_values"][1] = t_en
                        n["widgets_values"][2] = s_mode
                        n["widgets_values"][3] = k_en
                    if "widgets_values_named" in n:
                        n["widgets_values_named"]["sage_enable"] = s_en
                        n["widgets_values_named"]["torch_enable"] = t_en
                        n["widgets_values_named"]["sage_mode"] = s_mode
                        n["widgets_values_named"]["kitchen_enable"] = k_en

            comfy_url_base = COMFY_URL.rstrip("/")
            matched_p = None
            m_list = []
            try:
                m_data = self._fetch_comfy_json(f"{comfy_url_base}/api/ta_model_presets/list", timeout=2.5)
                m_list = m_data if isinstance(m_data, list) else (m_data.get("presets", []) if isinstance(m_data, dict) else [])
                target_name = str(params.get("model_preset", "")).strip().lower()
                matched_p = next((p for p in m_list if isinstance(p, dict) and str(p.get("name", "")).strip().lower() == target_name), None)
            except Exception:
                pass

            pk_val_pre = str(params.get("plato_key", "") or "").strip()
            if "krea" in str(params.get("model_preset", "")).lower() and not pk_val_pre:
                comfy_ok, nodes_ok, _ = self._check_krea2_support(comfy_url_base)
                if comfy_ok is False:
                    self.send_json({
                        "error": "Deine ComfyUI-Version ist für Krea2 zu alt (CLIPLoader-Typ 'krea2' fehlt). Bitte ComfyUI aktualisieren und neu starten."
                    }, status=400)
                    return
                if nodes_ok is False:
                    self.send_json({
                        "error": "Dein TA-ComfyUI-Nodes-Pack ist für Krea2 zu alt (clip_type 'krea2' fehlt). Bitte in den Settings aktualisieren und ComfyUI neu starten."
                    }, status=400)
                    return
                # Verify the active Krea2 preset itself has clip_type == 'krea2' and a valid clip_name_1
                try:
                    if m_list and matched_p is None:
                        self.send_json({
                            "error": f"Model-Preset '{params.get('model_preset')}' existiert in ComfyUI nicht. Bitte im Model Preset Editor anlegen."
                        }, status=400)
                        return
                    if matched_p is not None:
                        if matched_p.get("clip_type") != "krea2":
                            matched_p["clip_type"] = "krea2"
                            self._post_comfy_json(f"{comfy_url_base}/api/ta_model_presets/save", {"presets": m_list})
                        c1 = str(matched_p.get("clip_name_1", "")).lower()
                        if not c1:
                            self.send_json({
                                "error": f"Im Preset '{matched_p.get('name')}' fehlt der Text-Encoder (clip_name_1). Bitte im Model Preset Editor einen Qwen3-VL Text-Encoder wählen."
                            }, status=400)
                            return
                        if "qwen_3_4b" in c1 or "qwen3_4b" in c1:
                            self.send_json({
                                "error": f"Im Preset '{matched_p.get('name')}' ist '{matched_p.get('clip_name_1')}' (Z-Image) gewählt – Krea2 benötigt einen Qwen3-VL Text-Encoder (z. B. qwen3vl_4b)."
                            }, status=400)
                            return
                except Exception:
                    pass

            if matched_p is not None:
                vae_name = str(matched_p.get("vae_name") or "").strip()
                if not vae_name:
                    self.send_json({
                        "error": f"Im Model-Preset '{matched_p.get('name')}' ist kein VAE (vae_name) konfiguriert. Bitte im Model Preset Editor einen VAE auswählen."
                    }, status=400)
                    return
                try:
                    vae_files = None
                    try:
                        vl = self._fetch_comfy_json(f"{comfy_url_base}/api/object_info/VAELoader", timeout=2.0)
                        vl_list = vl.get("VAELoader", {}).get("input", {}).get("required", {}).get("vae_name", [[]])[0] if isinstance(vl, dict) else None
                        if isinstance(vl_list, list) and vl_list:
                            vae_files = vl_list
                    except Exception:
                        pass
                    if not vae_files:
                        vae_files = self._fetch_comfy_json(f"{comfy_url_base}/api/models/vae", timeout=2.0)
                    if isinstance(vae_files, list) and vae_files:
                        norm_vaes = {str(v).strip().lower().replace("\\", "/") for v in vae_files if isinstance(v, str)}
                        norm_target = vae_name.lower().replace("\\", "/")
                        vae_found = (norm_target in norm_vaes) or (
                            "/" not in norm_target and any(v.split("/")[-1] == norm_target for v in norm_vaes)
                        )
                        if not vae_found:
                            self.send_json({
                                "error": f"VAE-Datei '{vae_name}' für Preset '{matched_p.get('name')}' nicht in ComfyUI ('models/vae/') gefunden. Bitte herunterladen oder im Model Preset Editor anpassen."
                            }, status=400)
                            return
                except Exception:
                    pass

            pk_val = str(params.get("plato_key", "") or "").strip()
            if pk_val.startswith("h3:"):
                h3_info = self._fetch_comfy_json(f"{comfy_url_base}/api/object_info/PlatosKeyPatchCLIP", timeout=2.5)
                if not (isinstance(h3_info, dict) and "PlatosKeyPatchCLIP" in h3_info):
                    self.send_json({
                        "error": "Plato's Key (H3) ist gewählt, aber die ComfyUI Custom Node 'ComfyUI-H3-Text-Encoders' (PlatosKeyPatchCLIP) ist nicht installiert."
                    }, status=400)
                    return
            elif pk_val.startswith("nynxz:"):
                nynxz_info = self._fetch_comfy_json(f"{comfy_url_base}/api/object_info/plato_keys.PatchCLIP", timeout=2.5)
                if not (isinstance(nynxz_info, dict) and "plato_keys.PatchCLIP" in nynxz_info):
                    self.send_json({
                        "error": "Plato's Key (Nynxz) ist gewählt, aber die ComfyUI Custom Node 'ComfyUI-PlatoKeys' (plato_keys.PatchCLIP) ist nicht installiert."
                    }, status=400)
                    return

            if pk_val and matched_p is not None:
                c1_raw = str(matched_p.get("clip_name_1") or "").strip()
                c1_norm = re.sub(r"[^a-z0-9]", "", c1_raw.lower())
                pk_name = pk_val.split(":", 1)[1] if ":" in pk_val else pk_val
                pk_norm = re.sub(r"[^a-z0-9]", "", pk_name.lower().split("_to_")[0])
                expected_rules = [
                    ("qwen359b", ("qwen359b",), "Qwen 3.5 9B"),
                    ("qwen354b", ("qwen354b",), "Qwen 3.5 4B"),
                    ("qwen352b", ("qwen352b",), "Qwen 3.5 2B"),
                    ("qwen3508b", ("qwen3508b",), "Qwen 3.5 0.8B"),
                    ("gemma4e4b", ("gemma4e4b",), "Gemma 4 E4B"),
                    ("gemma4e2b", ("gemma4e2b",), "Gemma 4 E2B"),
                    ("qwen3vl4b", ("qwen3vl4b",), "Qwen3-VL 4B"),
                ]
                for key_tok, req_toks, label in expected_rules:
                    if key_tok in pk_norm and c1_norm and not any(rt in c1_norm for rt in req_toks):
                        self.send_json({
                            "error": (
                                f"Plato's Key '{pk_name}' erwartet einen {label} Text-Encoder, im Preset "
                                f"'{matched_p.get('name')}' ist aber '{c1_raw}' eingestellt. "
                                f"Bitte passendes PlatoKey-Preset wählen oder Plato's Key auf 'Aus' stellen."
                            )
                        }, status=400)
                        return

            self._sanitize_smart_llm_nodes(prompt_dict)
            prompt_id = client.queue_prompt(prompt_dict, workflow=wf_data)
            if not prompt_id:
                self.send_json({"error": "ComfyUI konnte den Job nicht in die Queue einreihen."}, status=500)
                return

            with ACTIVE_JOBS_LOCK:
                _prune_active_jobs_locked()
                ACTIVE_JOBS[prompt_id] = {
                    "status": "running",
                    "prompt_id": prompt_id,
                    "seed": seed_val,
                    "start_time": time.time(),
                }

            # Spawn watcher thread with real-time WebSocket streaming
            _job_node_classes = {
                str(nid): str(node.get("class_type", ""))
                for nid, node in (prompt_dict.items() if isinstance(prompt_dict, dict) else [])
                if isinstance(node, dict)
            }

            def watch_job(pid: str, start_files: set, cid: str, node_classes: dict[str, str] | None = None):
                llm_prompt = ""
                llm_status = ""
                prog_tracker = _PhasedProgressTracker(node_classes=node_classes)
                ws_url = COMFY_URL.replace("http://", "ws://").replace("https://", "wss://").rstrip("/") + f"/ws?clientId={cid}"

                # 1. Real-time WebSocket streaming for early LLM prompt and progress
                try:
                    from websockets.sync.client import connect
                    with connect(ws_url, close_timeout=2) as ws:
                        start_time = time.time()
                        while time.time() - start_time < 240.0:
                            with ACTIVE_JOBS_LOCK:
                                if ACTIVE_JOBS.get(pid, {}).get("status") in ("cancelled", "interrupted"):
                                    break
                            try:
                                raw = ws.recv(timeout=0.8)
                            except TimeoutError:
                                continue
                            except Exception:
                                break

                            if not isinstance(raw, str):
                                continue

                            try:
                                msg = json.loads(raw)
                            except Exception:
                                continue

                            m_type = msg.get("type")
                            m_data = msg.get("data", {})
                            m_pid = m_data.get("prompt_id")

                            if m_type == "executed" and (m_pid == pid or not m_pid):
                                m_node = str(m_data.get("node", "") or "")
                                out = m_data.get("output", {})

                                def _first_str(d: dict, keys: tuple[str, ...]) -> str:
                                    for k in keys:
                                        val = d.get(k)
                                        if isinstance(val, list) and val and isinstance(val[0], str) and val[0].strip():
                                            return val[0].strip()
                                        if isinstance(val, str) and val.strip():
                                            return val.strip()
                                    return ""

                                if m_node in ("2115", "2116"):
                                    s_txt = _first_str(out, ("text", "string", "STRING"))
                                    if s_txt and (s_txt.upper() != "DISABLED" or not llm_status):
                                        llm_status = s_txt
                                        with ACTIVE_JOBS_LOCK:
                                            if pid in ACTIVE_JOBS:
                                                ACTIVE_JOBS[pid]["llm_status"] = llm_status
                                else:
                                    p_txt = _first_str(out, ("prompt", "text", "string", "STRING"))
                                    if p_txt:
                                        llm_prompt = p_txt
                                        with ACTIVE_JOBS_LOCK:
                                            if pid in ACTIVE_JOBS:
                                                ACTIVE_JOBS[pid]["llm_prompt"] = llm_prompt

                                    s_txt = _first_str(out, ("status",))
                                    if s_txt and (s_txt.upper() != "DISABLED" or not llm_status):
                                        llm_status = s_txt
                                        with ACTIVE_JOBS_LOCK:
                                            if pid in ACTIVE_JOBS:
                                                ACTIVE_JOBS[pid]["llm_status"] = llm_status

                            elif m_type == "executing" and (m_pid == pid or not m_pid):
                                prog_tracker.on_executing(m_data.get("node"))

                            elif m_type == "progress" and (m_pid == pid or not m_pid):
                                val = m_data.get("value")
                                max_val = m_data.get("max")
                                if val is not None and max_val is not None:
                                    prog_payload = prog_tracker.update(val, max_val, m_data.get("node"))
                                    with ACTIVE_JOBS_LOCK:
                                        if pid in ACTIVE_JOBS:
                                            ACTIVE_JOBS[pid]["progress"] = prog_payload

                            elif m_type == "execution_interrupted" and (m_pid == pid or not m_pid):
                                with ACTIVE_JOBS_LOCK:
                                    if pid in ACTIVE_JOBS:
                                        ACTIVE_JOBS[pid]["status"] = "interrupted"
                                        ACTIVE_JOBS[pid]["finished_at"] = time.time()
                                break

                            elif m_type == "execution_error" and (m_pid == pid or not m_pid):
                                err_msg = m_data.get("exception_message") or "Fehler in ComfyUI"
                                node_type = str(m_data.get("node_type") or "").strip()
                                if "'nonetype' object has no attribute 'lower'" in err_msg.lower():
                                    sel_model = params.get("model_preset", "FLUX1-DEV-FP8")
                                    err_msg = (
                                        f"Basis-Modell nicht gefunden! Für das Preset '{sel_model}' fehlt die Modelldatei "
                                        f"(z.B. 'flux/flux1-dev-fp8.safetensors') im ComfyUI-Ordner 'models/diffusion_models/' bzw. 'models/unet/'."
                                    )
                                elif "'nonetype' object has no attribute 'decode'" in err_msg.lower():
                                    sel_model = params.get("model_preset", "")
                                    if not node_type or "vae" in node_type.lower():
                                        err_msg = (
                                            f"VAE konnte nicht geladen werden! Für das Preset '{sel_model}' fehlt vermutlich die VAE-Datei "
                                            f"im ComfyUI-Ordner 'models/vae/' oder im Model Preset Editor ist kein gültiger VAE gewählt."
                                        )
                                    else:
                                        err_msg = f"Fehler in Node '{node_type}': {err_msg}"
                                elif "platokey expects" in err_msg.lower() or "platoskey" in node_type.lower() or "plato_keys" in node_type.lower():
                                    sel_model = params.get("model_preset", "")
                                    err_msg = (
                                        f"Plato's Key passt nicht zum Text-Encoder von Preset '{sel_model}'! "
                                        f"Bitte prüfe clip_name_1 & clip_type im Model Preset Editor oder stelle Plato's Key auf 'Aus'. "
                                        f"(Details: {err_msg})"
                                    )
                                with ACTIVE_JOBS_LOCK:
                                    if pid in ACTIVE_JOBS:
                                        ACTIVE_JOBS[pid]["status"] = "error"
                                        ACTIVE_JOBS[pid]["error"] = err_msg
                                        ACTIVE_JOBS[pid]["finished_at"] = time.time()
                                break

                            elif m_type == "execution_success" and (m_pid == pid or not m_pid):
                                break
                except Exception:
                    pass

                # If job was cancelled or interrupted, return early
                with ACTIVE_JOBS_LOCK:
                    if ACTIVE_JOBS.get(pid, {}).get("status") in ("cancelled", "interrupted"):
                        return

                def _sync_sidecar_txt_mtime(img_path: str, offset: float = 0.1) -> None:
                    """Keep sidecar .txt mtime slightly after its image so Explorer date-asc lists image then .txt."""
                    try:
                        if not img_path or not os.path.isfile(img_path):
                            return
                        txt_path = os.path.splitext(img_path)[0] + ".txt"
                        if not os.path.isfile(txt_path):
                            return
                        img_mtime = os.path.getmtime(img_path)
                        os.utime(txt_path, (img_mtime + offset, img_mtime + offset))
                    except OSError:
                        pass

                def _pick_node_image(outputs_dict: dict, node_ids: list[str]):
                    for nid in node_ids:
                        node_out = outputs_dict.get(nid, {})
                        imgs = node_out.get("images")
                        if isinstance(imgs, list):
                            for img_info in imgs:
                                if isinstance(img_info, dict) and img_info.get("type", "output") == "output" and img_info.get("filename"):
                                    fname = img_info["filename"]
                                    sub = img_info.get("subfolder", "") or ""
                                    img_type = img_info.get("type", "output") or "output"
                                    rel_path = f"{sub}/{fname}".lstrip("/") if sub else fname
                                    local_candidate = os.path.join(out_dir, rel_path.replace("/", os.sep)) if out_dir else ""
                                    if local_candidate and os.path.isfile(local_candidate):
                                        # Wait briefly for WSL2 -> Windows /mnt/ flush to stabilize on large 4K PNGs
                                        prev_sz = -1
                                        for _ in range(10):
                                            try:
                                                sz = os.path.getsize(local_candidate)
                                                if sz > 0 and sz == prev_sz:
                                                    break
                                                prev_sz = sz
                                            except OSError:
                                                pass
                                            time.sleep(0.3)
                                        _sync_sidecar_txt_mtime(local_candidate)
                                        url = f"/output/{urllib.parse.quote(rel_path, safe='/')}"
                                    else:
                                        # ComfyUI saved into its own output folder; move (preferred) or sync to user's out_dir
                                        synced = False
                                        if local_candidate and out_dir:
                                            comfy_out_dir = _detect_comfy_output_dir()
                                            src_file = (
                                                os.path.join(comfy_out_dir, rel_path.replace("/", os.sep))
                                                if comfy_out_dir else ""
                                            )
                                            if (
                                                src_file
                                                and os.path.isfile(src_file)
                                                and os.path.normcase(os.path.abspath(comfy_out_dir))
                                                != os.path.normcase(os.path.abspath(out_dir))
                                            ):
                                                try:
                                                    prev_sz = -1
                                                    for _ in range(10):
                                                        sz = os.path.getsize(src_file)
                                                        if sz > 0 and sz == prev_sz:
                                                            break
                                                        prev_sz = sz
                                                        time.sleep(0.2)
                                                    os.makedirs(os.path.dirname(local_candidate), exist_ok=True)
                                                    shutil.move(src_file, local_candidate)
                                                    src_txt = os.path.splitext(src_file)[0] + ".txt"
                                                    if os.path.isfile(src_txt):
                                                        dst_txt = os.path.splitext(local_candidate)[0] + ".txt"
                                                        shutil.move(src_txt, dst_txt)
                                                    _sync_sidecar_txt_mtime(local_candidate)
                                                    synced = True
                                                except Exception:
                                                    pass
                                            if not synced:
                                                try:
                                                    view_url = (
                                                        f"{COMFY_URL.rstrip('/')}/api/view"
                                                        f"?filename={urllib.parse.quote(fname)}"
                                                        f"&subfolder={urllib.parse.quote(sub)}"
                                                        f"&type={urllib.parse.quote(img_type)}"
                                                    )
                                                    vreq = urllib.request.Request(view_url, headers={"User-Agent": "tA-StudioCockpit"})
                                                    with urllib.request.urlopen(vreq, timeout=15.0) as vresp:
                                                        if vresp.status == 200:
                                                            os.makedirs(os.path.dirname(local_candidate), exist_ok=True)
                                                            with open(local_candidate, "wb") as lf:
                                                                lf.write(vresp.read())
                                                            synced = True
                                                except Exception:
                                                    pass
                                        if synced:
                                            url = f"/output/{urllib.parse.quote(rel_path, safe='/')}"
                                        else:
                                            url = (
                                                f"/view?filename={urllib.parse.quote(fname)}"
                                                f"&subfolder={urllib.parse.quote(sub)}"
                                                f"&type={urllib.parse.quote(img_type)}"
                                            )
                                    return rel_path, url
                    return None, None

                # 2. Check ComfyUI history & output files
                try:
                    history = client.get_history(pid, timeout=120.0)
                except Exception as exc:
                    with ACTIVE_JOBS_LOCK:
                        cur_job = ACTIVE_JOBS.get(pid, {})
                        if cur_job.get("status") not in ("cancelled", "interrupted"):
                            cur_job.update({
                                "status": "error",
                                "error": str(exc),
                                "finished_at": time.time(),
                            })
                            ACTIVE_JOBS[pid] = cur_job
                    return
                time.sleep(1.0) # ensure file write completed
                out_dir = get_output_dir()
                new_image = None
                image_url = None
                before_image_url = None

                if isinstance(history, dict):
                    outputs = history.get("outputs", {})
                    upscaled_rel, upscaled_url = _pick_node_image(outputs, ["1597", "1620"])
                    base_rel, base_url = _pick_node_image(outputs, ["1229", "1619"])
                    if upscaled_url:
                        new_image, image_url = upscaled_rel, upscaled_url
                        if base_url and base_url != upscaled_url:
                            before_image_url = base_url
                    elif base_url:
                        new_image, image_url = base_rel, base_url
                    else:
                        other_nodes = [nid for nid in outputs.keys() if nid not in ("1597", "1620", "1229", "1619")]
                        new_image, image_url = _pick_node_image(outputs, other_nodes)

                if not new_image:
                    for _, rel, _ in scan_output_images(out_dir):
                        if rel not in start_files:
                            new_image = rel
                            image_url = f"/output/{urllib.parse.quote(new_image, safe='/')}"
                            break

                # Apply auto-contrast black/white text overlays in-place on all generated output files
                if out_dir:
                    auto_overlay_files: list[str] = []
                    if isinstance(history, dict):
                        outputs = history.get("outputs", {})
                        for nid in ("1597", "1620", "1229", "1619"):
                            imgs = outputs.get(nid, {}).get("images")
                            if isinstance(imgs, list):
                                for img_info in imgs:
                                    if isinstance(img_info, dict) and img_info.get("type", "output") == "output" and img_info.get("filename"):
                                        sub = img_info.get("subfolder", "") or ""
                                        rel_p = f"{sub}/{img_info['filename']}".lstrip("/") if sub else img_info["filename"]
                                        auto_overlay_files.append(os.path.join(out_dir, rel_p.replace("/", os.sep)))
                    if new_image:
                        auto_overlay_files.append(os.path.join(out_dir, new_image.replace("/", os.sep)))
                    if auto_overlay_files:
                        _apply_auto_text_overlays(auto_overlay_files, params)
                        _apply_civitai_metadata_to_files(auto_overlay_files, params)
                        for _out_p in dict.fromkeys(auto_overlay_files):
                            _sync_sidecar_txt_mtime(_out_p)

                # Fallback extraction from history outputs if not captured via WebSocket
                if not llm_prompt and isinstance(history, dict):
                    outputs = history.get("outputs", {})
                    for nid in ("1108", "2118", "1878", "1879"):
                        node_out = outputs.get(nid, {})
                        for key in ("prompt", "text", "string", "STRING"):
                            v = node_out.get(key)
                            if v and isinstance(v, list) and len(v) > 0 and isinstance(v[0], str) and v[0].strip():
                                llm_prompt = v[0].strip()
                                break
                            elif v and isinstance(v, str) and v.strip():
                                llm_prompt = v.strip()
                                break
                        if llm_prompt:
                            break

                if (not llm_status or llm_status.upper() == "DISABLED") and isinstance(history, dict):
                    outputs = history.get("outputs", {})
                    status_candidates = [
                        ("1878", ("status",)),
                        ("1879", ("status",)),
                        ("2115", ("text", "string", "STRING")),
                        ("2116", ("text", "string", "STRING")),
                    ]
                    for nid, keys in status_candidates:
                        node_out = outputs.get(nid, {})
                        for key in keys:
                            s_out = node_out.get(key)
                            val = ""
                            if isinstance(s_out, list) and s_out and isinstance(s_out[0], str):
                                val = s_out[0].strip()
                            elif isinstance(s_out, str) and s_out.strip():
                                val = s_out.strip()
                            if val:
                                if val.upper() != "DISABLED":
                                    llm_status = val
                                    break
                                if not llm_status:
                                    llm_status = val
                        if llm_status and llm_status.upper() != "DISABLED":
                            break

                with ACTIVE_JOBS_LOCK:
                    cur_job = ACTIVE_JOBS.get(pid, {})
                    if cur_job.get("status") in ("cancelled", "interrupted"):
                        return
                    cur_job.update({
                        "status": "done",
                        "prompt_id": pid,
                        "start_time": cur_job.get("start_time", time.time()),
                        "finished_at": time.time(),
                        "image": new_image,
                        "image_url": image_url,
                        "before_image_url": before_image_url,
                        "llm_prompt": llm_prompt,
                        "llm_status": llm_status,
                    })
                    ACTIVE_JOBS[pid] = cur_job

            threading.Thread(target=watch_job, args=(prompt_id, existing_files, job_client_id, _job_node_classes), daemon=True).start()

            self.send_json({
                "status": "queued",
                "prompt_id": prompt_id,
                "seed": seed_val,
            })
        except Exception as e:
            self.send_json({"error": f"Fehler bei Workflow-Generierung: {e}"}, status=500)

    def send_json(self, data: Any, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self._send_cors_origin_header()
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def handle_extract_image_params(self, post_body: bytes | None):
        if not post_body:
            self.send_json({"error": "Keine Bilddaten empfangen."}, status=400)
            return

        img = None
        img_name = ""
        target_path = ""
        try:
            # Check if JSON payload (e.g. from gallery filename reference)
            if post_body.strip().startswith(b"{"):
                data = json.loads(post_body.decode("utf-8"))
                fname = data.get("filename") or data.get("path")
                root_id = str(data.get("root") or "primary").strip() or "primary"
                if fname:
                    if not isinstance(fname, str):
                        self.send_json({"error": "Ungültiger Dateiname."}, status=400)
                        return
                    if root_id != "primary":
                        root_entry = next((r for r in gallery_indexer.get_all_roots() if r.get("id") == root_id), None)
                        out_dir = root_entry.get("path", "") if root_entry else ""
                    else:
                        out_dir = get_output_dir()
                    img_name = os.path.basename(fname)
                    if os.path.isabs(fname):
                        target_path = os.path.normpath(fname)
                    else:
                        target_path = os.path.normpath(
                            os.path.join(out_dir, fname.lstrip("/\\").replace("/", os.sep))
                        )
                    if not out_dir or not _is_path_within(out_dir, target_path):
                        self.send_json({"error": "Ungültiger Dateipfad (außerhalb des Ausgabeordners)."}, status=403)
                        return
                    if not os.path.isfile(target_path):
                        self.send_json({"error": f"Datei nicht gefunden: {img_name}"}, status=404)
                        return
                    img = Image.open(target_path)
            else:
                # Raw image binary or multipart
                content_type = self.headers.get("Content-Type", "")
                if "multipart/form-data" in content_type and b"boundary=" in content_type.encode():
                    boundary = content_type.split("boundary=")[-1].strip().encode()
                    parts = post_body.split(b"--" + boundary)
                    for p in parts:
                        if b"filename=" in p:
                            # Try to extract filename
                            m = re.search(rb'filename="([^"]+)"', p)
                            if m:
                                img_name = m.group(1).decode("utf-8", errors="ignore")
                            header_end = p.find(b"\r\n\r\n")
                            if header_end != -1:
                                fbytes = p[header_end + 4 :].rstrip(b"\r\n")
                                img = Image.open(io.BytesIO(fbytes))
                                break
                if img is None:
                    img = Image.open(io.BytesIO(post_body))
        except Exception as e:
            self.send_json({"error": f"Bild konnte nicht gelesen werden: {e}"}, status=400)
            return

        if not img:
            self.send_json({"error": "Ungültiges Bildformat."}, status=400)
            return

        info = img.info or {}
        prompt_str = info.get("prompt")
        workflow_str = info.get("workflow")

        # Check WebP EXIF tags if not in info
        if not prompt_str and not workflow_str:
            exif = getattr(img, "getexif", lambda: None)()
            if exif:
                for tag_id in (0x9286, 0x010E):
                    val = exif.get(tag_id)
                    if val and isinstance(val, str):
                        try:
                            parsed = json.loads(val)
                            if isinstance(parsed, dict):
                                if "prompt" in parsed:
                                    prompt_str = json.dumps(parsed["prompt"])
                                if "workflow" in parsed:
                                    workflow_str = json.dumps(parsed["workflow"])
                        except Exception:
                            pass

        if not prompt_str and not workflow_str:
            self.send_json({
                "error": "Dieses Bild enthält keine ComfyUI-Metadaten (Workflow/Prompt). Wurde es mit ComfyUI generiert?"
            }, status=422)
            return

        pr = json.loads(prompt_str) if prompt_str else {}
        wf = json.loads(workflow_str) if workflow_str else {}

        params: dict[str, Any] = {
            "source_image": img_name,
            "success": True,
        }

        def _scalar_int(val, default=None):
            if isinstance(val, (list, dict)) or val is None or isinstance(val, bool):
                return default
            try:
                return int(val)
            except (TypeError, ValueError):
                return default

        def _scalar_float(val, default=None):
            if isinstance(val, (list, dict)) or val is None or isinstance(val, bool):
                return default
            try:
                return float(val)
            except (TypeError, ValueError):
                return default

        # 1. Prompts (TAPromptHub Node 2061 or by class_type, with workflow & CLIPTextEncode fallback)
        # If TAPromptController is not "Manual Only" or TASmartLLM is enabled (e.g. Image2Prompt / T2I),
        # prefer the actually generated prompt (ShowText|pysssss / sidecar .txt / CLIPTextEncode) over TAPromptHub.
        ctrl_mode = ""
        llm_active = False
        for ndata in pr.values():
            if not isinstance(ndata, dict):
                continue
            ct = ndata.get("class_type")
            if ct == "TAPromptController":
                ctrl_mode = str(ndata.get("inputs", {}).get("mode", "")).strip()
            elif ct == "TASmartLLM" and bool(ndata.get("inputs", {}).get("llm_enable")):
                llm_active = True
        prefer_generated_prompt = bool((ctrl_mode and ctrl_mode != "Manual Only") or llm_active)
        hub_prompt = ""

        prompt_hub = pr.get("2061") if isinstance(pr.get("2061"), dict) and "inputs" in pr["2061"] else None
        if not prompt_hub:
            for ndata in pr.values():
                if isinstance(ndata, dict) and ndata.get("class_type") == "TAPromptHub" and "inputs" in ndata:
                    prompt_hub = ndata
                    break
        if prompt_hub:
            inp = prompt_hub["inputs"]
            if isinstance(inp.get("positive_prompt"), str):
                if prefer_generated_prompt:
                    hub_prompt = inp["positive_prompt"]
                else:
                    params["prompt"] = inp["positive_prompt"]
            if isinstance(inp.get("additional_prompt"), str):
                params["additional_prompt"] = inp["additional_prompt"]
            if isinstance(inp.get("negative_prompt"), str):
                params["neg_prompt"] = inp["negative_prompt"]

        if "prompt" not in params and isinstance(wf.get("nodes"), list):
            for n in wf["nodes"]:
                if isinstance(n, dict) and (n.get("id") == 2061 or n.get("type") == "TAPromptHub"):
                    wvn = n.get("widgets_values_named") or {}
                    if isinstance(wvn.get("positive_prompt"), str):
                        if prefer_generated_prompt:
                            if not hub_prompt:
                                hub_prompt = wvn["positive_prompt"]
                        else:
                            params["prompt"] = wvn["positive_prompt"]
                    if isinstance(wvn.get("additional_prompt"), str) and "additional_prompt" not in params:
                        params["additional_prompt"] = wvn["additional_prompt"]
                    if isinstance(wvn.get("negative_prompt"), str) and "neg_prompt" not in params:
                        params["neg_prompt"] = wvn["negative_prompt"]
                    wv = n.get("widgets_values")
                    if "prompt" not in params and isinstance(wv, list):
                        if len(wv) > 0 and isinstance(wv[0], str):
                            if prefer_generated_prompt:
                                if not hub_prompt:
                                    hub_prompt = wv[0]
                            else:
                                params["prompt"] = wv[0]
                        if len(wv) > 1 and isinstance(wv[1], str) and "additional_prompt" not in params:
                            params["additional_prompt"] = wv[1]
                        if len(wv) > 2 and isinstance(wv[2], str) and "neg_prompt" not in params:
                            params["neg_prompt"] = wv[2]
                    break

        if "prompt" not in params and prefer_generated_prompt:
            # 1a. Check Generated Prompt ShowText|pysssss node (1108 / "Generated Prompt") in workflow nodes,
            # explicitly skipping status ShowText nodes (2115, 2116 / "TA Smart LLM Status" -> "DISABLED").
            if isinstance(wf.get("nodes"), list):
                for n in wf["nodes"]:
                    if not isinstance(n, dict) or n.get("type") != "ShowText|pysssss":
                        continue
                    nid_str = str(n.get("id", ""))
                    ntitle = str(n.get("title", ""))
                    if nid_str in ("2115", "2116") or "status" in ntitle.lower():
                        continue
                    if nid_str == "1108" or ntitle == "Generated Prompt":
                        wv = n.get("widgets_values")
                        if isinstance(wv, list) and wv:
                            cand = wv[0]
                            if isinstance(cand, list) and cand:
                                cand = cand[0]
                            if isinstance(cand, str) and cand.strip() and cand.strip().upper() != "DISABLED":
                                params["prompt"] = cand.strip()
                                break
            # 1b. Check sidecar .txt file next to the image if available
            if "prompt" not in params and target_path:
                txt_path = os.path.splitext(target_path)[0] + ".txt"
                if os.path.isfile(txt_path):
                    try:
                        with open(txt_path, "r", encoding="utf-8", errors="ignore") as tf:
                            txt_val = tf.read().strip()
                        if txt_val and txt_val.upper() != "DISABLED":
                            params["prompt"] = txt_val
                    except Exception:
                        pass

        if "prompt" not in params:
            # 1c. Follow KSampler positive conditioning link first
            for ndata in pr.values():
                if not isinstance(ndata, dict):
                    continue
                ct = ndata.get("class_type", "")
                if "KSampler" in ct or ct in ("SamplerCustom", "SamplerCustomAdvanced"):
                    ref = ndata.get("inputs", {}).get("positive")
                    if isinstance(ref, list) and len(ref) >= 1:
                        cn = pr.get(str(ref[0]))
                        if isinstance(cn, dict) and "text" in cn.get("inputs", {}):
                            resolved = _resolve_text_input(pr, cn["inputs"]["text"])
                            if resolved and resolved.upper() != "DISABLED":
                                params["prompt"] = resolved
                                break

        if "prompt" not in params:
            for nid, ndata in pr.items():
                if not isinstance(ndata, dict):
                    continue
                ctype = ndata.get("class_type", "")
                if ctype in ("CLIPTextEncode", "CLIPTextEncodeFlux"):
                    title = str(ndata.get("_meta", {}).get("title", "")).lower()
                    if "neg" in title:
                        continue
                    t = ndata.get("inputs", {}).get("text", "")
                    if isinstance(t, str) and t.strip() and t.strip().upper() != "DISABLED":
                        params["prompt"] = t.strip()
                        break
                    resolved = _resolve_text_input(pr, t)
                    if resolved and resolved.upper() != "DISABLED":
                        params["prompt"] = resolved
                        break

        if "prompt" not in params and hub_prompt:
            params["prompt"] = hub_prompt

        # 2. Model & Sampler Presets
        model_node = pr.get("2079") if isinstance(pr.get("2079"), dict) and "inputs" in pr["2079"] else None
        if not model_node:
            model_node = next((n for n in pr.values() if isinstance(n, dict) and n.get("class_type") == "TAModelPreset" and "inputs" in n), None)
        if model_node and isinstance(model_node["inputs"].get("preset"), str):
            params["model_preset"] = model_node["inputs"]["preset"]

        sampler_node = pr.get("2108") if isinstance(pr.get("2108"), dict) and "inputs" in pr["2108"] else None
        if not sampler_node:
            sampler_node = next((n for n in pr.values() if isinstance(n, dict) and n.get("class_type") == "TASamplerPreset" and "inputs" in n), None)
        if sampler_node and isinstance(sampler_node["inputs"].get("preset"), str):
            params["sampler_preset"] = sampler_node["inputs"]["preset"]

        # 3. Seed
        if "1204" in pr and "inputs" in pr["1204"]:
            params["seed"] = pr["1204"]["inputs"].get("seed", 0)
            params["seedMode"] = "fixed"
        else:
            for nid, ndata in pr.items():
                if "seed" in ndata.get("inputs", {}):
                    s = ndata["inputs"]["seed"]
                    if isinstance(s, int):
                        params["seed"] = s
                        params["seedMode"] = "fixed"
                        break

        # 4. Latent & Resolution (Node 2121 EmptyLatentImage + Node 2120 ResolutionState fallback)
        res_state_2120: dict[str, Any] = {}
        if "2120" in pr and isinstance(pr["2120"], dict) and isinstance(pr["2120"].get("inputs"), dict):
            inp2120 = pr["2120"]["inputs"]
            if isinstance(inp2120.get("resolution_ui"), dict):
                res_state_2120 = inp2120["resolution_ui"]
            elif isinstance(inp2120.get("ResolutionState"), str):
                try:
                    parsed_rs = json.loads(inp2120["ResolutionState"])
                    if isinstance(parsed_rs, dict):
                        res_state_2120 = parsed_rs
                except Exception:
                    pass
        if not res_state_2120 and isinstance(wf, dict):
            for n in wf.get("nodes", []):
                if isinstance(n, dict) and n.get("id") == 2120:
                    rs_str = n.get("properties", {}).get("resolutionState", "")
                    if isinstance(rs_str, str) and rs_str:
                        try:
                            parsed_rs = json.loads(rs_str)
                            if isinstance(parsed_rs, dict):
                                res_state_2120 = parsed_rs
                        except Exception:
                            pass
                    break

        if "2121" in pr and isinstance(pr["2121"], dict) and "inputs" in pr["2121"]:
            inp = pr["2121"]["inputs"]
            w_val = _scalar_int(inp.get("width"))
            h_val = _scalar_int(inp.get("height"))
            b_val = _scalar_int(inp.get("batch_size"))
            params["width"] = w_val if w_val is not None else (_scalar_int(res_state_2120.get("w"), 1920) or 1920)
            params["height"] = h_val if h_val is not None else (_scalar_int(res_state_2120.get("h"), 1088) or 1088)
            params["batch_size"] = b_val if b_val is not None else (_scalar_int(res_state_2120.get("batch"), 1) or 1)
        elif res_state_2120:
            params["width"] = _scalar_int(res_state_2120.get("w"), 1920) or 1920
            params["height"] = _scalar_int(res_state_2120.get("h"), 1088) or 1088
            params["batch_size"] = _scalar_int(res_state_2120.get("batch"), 1) or 1

        # 5. Flux Guidance & Sharpen
        if "2109" in pr and "inputs" in pr["2109"]:
            fg = _scalar_float(pr["2109"]["inputs"].get("guidance"), 3.5)
            if fg is not None:
                params["flux_guidance"] = fg
        if "2122" in pr and "inputs" in pr["2122"]:
            params["sharpen_enabled"] = True
            sh = _scalar_float(pr["2122"]["inputs"].get("strength"), 0.26)
            if sh is not None:
                params["sharpen"] = sh
        else:
            params["sharpen_enabled"] = False

        # 5a. SeedVarianceEnhancer (Nodes 1995 & 1241)
        if "1995" in pr and "inputs" in pr["1995"]:
            params["sve_enabled"] = bool(pr["1995"]["inputs"].get("switch", False))
        if "1241" in pr and "inputs" in pr["1241"]:
            inp1241 = pr["1241"]["inputs"]
            params["sve_auto"] = False
            if (v := _scalar_float(inp1241.get("strength"))) is not None:
                params["sve_strength"] = v
            if (v := _scalar_float(inp1241.get("randomize_percent"))) is not None:
                params["sve_randomize_percent"] = v
            if "noise_insert" in inp1241 and not isinstance(inp1241["noise_insert"], (list, dict)):
                params["sve_noise_insert"] = str(inp1241["noise_insert"])
            if (v := _scalar_float(inp1241.get("steps_switchover_percent"))) is not None:
                params["sve_steps_switchover_percent"] = v
            if "mask_starts_at" in inp1241 and not isinstance(inp1241["mask_starts_at"], (list, dict)):
                params["sve_mask_starts_at"] = str(inp1241["mask_starts_at"])
            if (v := _scalar_float(inp1241.get("mask_percent"))) is not None:
                params["sve_mask_percent"] = v

        # 5b. ProPostFilmGrain (Nodes 1980 & 1983)
        if "1980" in pr and "inputs" in pr["1980"]:
            params["film_grain_enabled"] = bool(pr["1980"]["inputs"].get("switch", False))
        if "1983" in pr and "inputs" in pr["1983"]:
            inp1983 = pr["1983"]["inputs"]
            params["film_grain_gray_scale"] = bool(inp1983.get("gray_scale", False))
            if not isinstance(inp1983.get("grain_type"), (list, dict)):
                params["film_grain_type"] = str(inp1983.get("grain_type", "Fine"))
            if (v := _scalar_float(inp1983.get("grain_sat"), 0.15)) is not None:
                params["film_grain_sat"] = v
            if (v := _scalar_float(inp1983.get("grain_power"), 0.40)) is not None:
                params["film_grain_power"] = v
            if (v := _scalar_float(inp1983.get("shadows"), 0.20)) is not None:
                params["film_grain_shadows"] = v
            if (v := _scalar_float(inp1983.get("highs"), 0.20)) is not None:
                params["film_grain_highs"] = v
            if (v := _scalar_float(inp1983.get("scale"), 0.65)) is not None:
                params["film_grain_scale"] = v
            if (v := _scalar_int(inp1983.get("sharpen"), 0)) is not None:
                params["film_grain_sharpen"] = v
            if (v := _scalar_float(inp1983.get("src_gamma"), 1.0)) is not None:
                params["film_grain_src_gamma"] = v

        # 6. SeedVR2 Gate & Detail Nodes (2023, 1592, 1593, 1595)
        if "2023" in pr and "inputs" in pr["2023"]:
            params["use_seed_vr2"] = bool(pr["2023"]["inputs"].get("enabled", False))
        if "1593" in pr and "inputs" in pr["1593"]:
            inp1593 = pr["1593"]["inputs"]
            if "model" in inp1593 and not isinstance(inp1593["model"], (list, dict)):
                params["seedvr2_model"] = str(inp1593["model"])
            if (v := _scalar_int(inp1593.get("blocks_to_swap"))) is not None:
                params["seedvr2_blocks_to_swap"] = v
            if "attention_mode" in inp1593 and not isinstance(inp1593["attention_mode"], (list, dict)):
                params["seedvr2_attention_mode"] = str(inp1593["attention_mode"])
            if "cache_model" in inp1593:
                params["seedvr2_cache_model"] = bool(inp1593["cache_model"])
            tc_ref = inp1593.get("torch_compile_args")
            if isinstance(tc_ref, list) and tc_ref and str(tc_ref[0]) in pr:
                tc_node = pr.get(str(tc_ref[0])) or {}
                if tc_node.get("class_type") == "SeedVR2TorchCompileSettings":
                    params["seedvr2_torch_compile"] = True
                    tc_mode = (tc_node.get("inputs") or {}).get("mode")
                    if isinstance(tc_mode, str) and tc_mode:
                        params["seedvr2_compile_mode"] = tc_mode
        if "1595" in pr and "inputs" in pr["1595"]:
            inp1595 = pr["1595"]["inputs"]
            if (v := _scalar_int(inp1595.get("resolution"))) is not None:
                params["seedvr2_resolution"] = v
            if (v := _scalar_int(inp1595.get("max_resolution"))) is not None:
                params["seedvr2_max_resolution"] = v
            if "color_correction" in inp1595 and not isinstance(inp1595["color_correction"], (list, dict)):
                params["seedvr2_color_correction"] = str(inp1595["color_correction"])
            if (v := _scalar_float(inp1595.get("input_noise_scale"))) is not None:
                params["seedvr2_input_noise_scale"] = v
            if (v := _scalar_float(inp1595.get("latent_noise_scale"))) is not None:
                params["seedvr2_latent_noise_scale"] = v
        if "1592" in pr and "inputs" in pr["1592"]:
            inp1592 = pr["1592"]["inputs"]
            if "encode_tiled" in inp1592:
                params["seedvr2_tiled"] = bool(inp1592["encode_tiled"])

        # 7. TA SageAttention Toggler (Node 1912)
        if "1912" in pr and "inputs" in pr["1912"]:
            inp1912 = pr["1912"]["inputs"]
            params["sage_enable"] = bool(inp1912.get("sage_enable", False))
            params["torch_enable"] = bool(inp1912.get("torch_enable", False))
            params["sage_mode"] = str(inp1912.get("sage_mode", "sageattn_qk_int8_pv_fp16_cuda"))
            params["kitchen_enable"] = bool(inp1912.get("kitchen_enable", True))

        # 8. Prompt Controller
        if "1118" in pr and "inputs" in pr["1118"]:
            params["prompt_controller_mode"] = pr["1118"]["inputs"].get("mode", "Manual Only")
            params["delimiter"] = pr["1118"]["inputs"].get("delimiter", ", ")

        # 8b. TASmartLLM (1878 T2I / 1879 I2I)
        active_llm_inp = None
        for llm_nid, llm_m in (("1879", "i2i"), ("1878", "t2i")):
            if llm_nid in pr and "inputs" in pr[llm_nid] and pr[llm_nid]["inputs"].get("llm_enable"):
                active_llm_inp = pr[llm_nid]["inputs"]
                params["llm_mode"] = llm_m
                break
        if active_llm_inp is None and "1878" in pr and "inputs" in pr["1878"]:
            active_llm_inp = pr["1878"]["inputs"]
        if active_llm_inp:
            if isinstance(active_llm_inp.get("model"), str) and active_llm_inp["model"]:
                params["llm_model"] = active_llm_inp["model"]
            if (v := _scalar_float(active_llm_inp.get("temperature"))) is not None:
                params["llm_temperature"] = v
            if (v := _scalar_int(active_llm_inp.get("max_tokens"))) is not None:
                params["llm_max_tokens"] = v
            if (v := _scalar_int(active_llm_inp.get("request_timeout"))) is not None:
                params["llm_request_timeout"] = v
            if "thinking_mode" in active_llm_inp:
                params["llm_thinking_mode"] = bool(active_llm_inp["thinking_mode"])
            if "unload_image_models_first" in active_llm_inp:
                params["llm_unload_image_models_first"] = bool(active_llm_inp["unload_image_models_first"])
            if "unload_llm_after" in active_llm_inp:
                params["llm_unload_llm_after"] = bool(active_llm_inp["unload_llm_after"])
            if isinstance(active_llm_inp.get("system_prompt"), str):
                params["llm_system_prompt"] = active_llm_inp["system_prompt"]
            if params.get("llm_mode") == "i2i" and isinstance(active_llm_inp.get("user_prompt"), str):
                params["llm_user_prompt"] = active_llm_inp["user_prompt"]

        # 8. LoRAs (Node 1518)
        raw_loras = None
        if "1518" in pr and "inputs" in pr["1518"]:
            val = pr["1518"]["inputs"].get("loras", [])
            if isinstance(val, dict) and "__value__" in val:
                raw_loras = val["__value__"]
            elif isinstance(val, list):
                raw_loras = val

        if not raw_loras and isinstance(wf, dict):
            for n in wf.get("nodes", []):
                if n.get("id") == 1518:
                    wvn = n.get("widgets_values_named", {})
                    if "loras" in wvn and isinstance(wvn["loras"], list):
                        raw_loras = wvn["loras"]
                    elif "widgets_values" in n and len(n["widgets_values"]) > 2 and isinstance(n["widgets_values"][2], list):
                        raw_loras = n["widgets_values"][2]
                    break

        if isinstance(raw_loras, list):
            parsed_loras = []
            for l in raw_loras:
                if isinstance(l, dict) and l.get("name"):
                    parsed_loras.append({
                        "name": l.get("name", ""),
                        "strength": float(l.get("strength", 1.0)),
                        "clipStrength": float(l.get("clipStrength", l.get("strength", 1.0))),
                        "active": bool(l.get("active", False)),
                    })
            params["loras"] = parsed_loras

        # 9. Pixaroma Resolution from workflow (Node 2120)
        for n in wf.get("nodes", []):
            if n.get("id") == 2120:
                res_state_str = n.get("properties", {}).get("resolutionState", "")
                if res_state_str:
                    try:
                        res_state = json.loads(res_state_str)
                        params["pix_mode"] = res_state.get("mode", "preset")
                        params["aspect_ratio"] = res_state.get("ratio", "16:9")
                        if "custom_ratio_w" in res_state:
                            params["custom_ratio_w"] = res_state.get("custom_ratio_w")
                        if "custom_ratio_h" in res_state:
                            params["custom_ratio_h"] = res_state.get("custom_ratio_h")
                        if "snap" in res_state:
                            params["snap"] = res_state.get("snap")
                    except Exception:
                        pass
                break

        # 10. Text Overlays (Watermark & Signature)
        if "1981" in pr and "inputs" in pr["1981"]:
            params["overlay_ai_enabled"] = bool(pr["1981"]["inputs"].get("switch", False))
        if "1978" in pr and "inputs" in pr["1978"]:
            inp1978 = pr["1978"]["inputs"]
            if not isinstance(inp1978.get("text"), (list, dict)):
                params["overlay_ai_text"] = str(inp1978.get("text", "Created with AI '26"))
            if not isinstance(inp1978.get("font_name"), (list, dict)):
                params["overlay_ai_font"] = str(inp1978.get("font_name", "Caveat-VariableFont_wght.ttf"))
            if (v := _scalar_int(inp1978.get("font_size"), 14)) is not None:
                params["overlay_ai_size"] = v
            if not isinstance(inp1978.get("font_color"), (list, dict)):
                params["overlay_ai_color"] = str(inp1978.get("font_color", "white"))
            if not isinstance(inp1978.get("align"), (list, dict)):
                params["overlay_ai_align"] = str(inp1978.get("align", "bottom"))
            if not isinstance(inp1978.get("justify"), (list, dict)):
                params["overlay_ai_justify"] = str(inp1978.get("justify", "left"))
            if (v := _scalar_int(inp1978.get("position_x"), 10)) is not None:
                params["overlay_ai_pos_x"] = v
            if (v := _scalar_int(inp1978.get("position_y"), -15)) is not None:
                params["overlay_ai_pos_y"] = v
            if (v := _scalar_float(inp1978.get("rotation_angle"), 0)) is not None:
                params["overlay_ai_rotation"] = v
            if (v := _scalar_int(inp1978.get("margins"), 0)) is not None:
                params["overlay_ai_margins"] = v

        if "1982" in pr and "inputs" in pr["1982"]:
            params["overlay_sig_enabled"] = bool(pr["1982"]["inputs"].get("switch", True))
        if "1979" in pr and "inputs" in pr["1979"]:
            inp1979 = pr["1979"]["inputs"]
            if not isinstance(inp1979.get("text"), (list, dict)):
                params["overlay_sig_text"] = str(inp1979.get("text", "thomo.ART"))
            if not isinstance(inp1979.get("font_name"), (list, dict)):
                params["overlay_sig_font"] = str(inp1979.get("font_name", "Caveat-VariableFont_wght.ttf"))
            if (v := _scalar_int(inp1979.get("font_size"), 14)) is not None:
                params["overlay_sig_size"] = v
            if not isinstance(inp1979.get("font_color"), (list, dict)):
                params["overlay_sig_color"] = str(inp1979.get("font_color", "white"))
            if not isinstance(inp1979.get("align"), (list, dict)):
                params["overlay_sig_align"] = str(inp1979.get("align", "bottom"))
            if not isinstance(inp1979.get("justify"), (list, dict)):
                params["overlay_sig_justify"] = str(inp1979.get("justify", "right"))
            if (v := _scalar_int(inp1979.get("position_x"), -15)) is not None:
                params["overlay_sig_pos_x"] = v
            if (v := _scalar_int(inp1979.get("position_y"), -15)) is not None:
                params["overlay_sig_pos_y"] = v
            if (v := _scalar_float(inp1979.get("rotation_angle"), 0)) is not None:
                params["overlay_sig_rotation"] = v
            if (v := _scalar_int(inp1979.get("margins"), 0)) is not None:
                params["overlay_sig_margins"] = v

        # 11. Export & Save settings
        if "1229" in pr and "inputs" in pr["1229"]:
            params["save_txt_main"] = (pr["1229"]["inputs"].get("save_txt") == "enabled")
        if "1619" in pr and "inputs" in pr["1619"]:
            inp1619 = pr["1619"]["inputs"]
            params["extra_save_enabled"] = bool(inp1619.get("enabled", False))
            params["extra_save_format"] = str(inp1619.get("save_format", "webp"))
            params["extra_save_quality"] = str(inp1619.get("jpeg_quality", "95"))
            params["extra_save_txt"] = (inp1619.get("save_txt") == "enabled")
        def _resolve_fn_str(val, default: str) -> str:
            if isinstance(val, list):
                if val and str(val[0]) in pr and isinstance(pr[str(val[0])], dict):
                    src_inp = pr[str(val[0])].get("inputs", {})
                    for key in ("string", "value", "text"):
                        if isinstance(src_inp.get(key), str):
                            return src_inp[key]
                return default
            if val is None:
                return default
            return str(val)

        if "1216" in pr and "inputs" in pr["1216"]:
            inp1216 = pr["1216"]["inputs"]
            params["fn_output_folder"] = _resolve_fn_str(inp1216.get("output_folder"), "")
            params["fn_subfolder"] = _resolve_fn_str(inp1216.get("subfolder"), "")
            params["fn_name_prefix"] = _resolve_fn_str(inp1216.get("name_prefix"), "")
            params["fn_wf_version"] = _resolve_fn_str(inp1216.get("wf_version"), "TA-FLEXMOD")
            params["fn_upscaled_suffix"] = _resolve_fn_str(inp1216.get("upscaled_suffix"), "UPSCALED")
            params["fn_delimiter"] = _resolve_fn_str(inp1216.get("delimiter"), "-")
            params["fn_date_format"] = _resolve_fn_str(inp1216.get("date_format"), "%Y%m%d%H%M")
        if "2041" in pr and "inputs" in pr["2041"]:
            params["fn_extra_subfolder"] = _resolve_fn_str(pr["2041"]["inputs"].get("subfolder"), "JPEG")

        if isinstance(wf, dict):
            for n in wf.get("nodes", []):
                nid = n.get("id")
                w_vals = n.get("widgets_values", [])
                if nid == 1229 and len(w_vals) >= 2 and "save_txt_main" not in params:
                    params["save_txt_main"] = (w_vals[1] == "enabled")
                elif nid == 1619 and len(w_vals) >= 5:
                    if "extra_save_enabled" not in params:
                        params["extra_save_enabled"] = bool(w_vals[1])
                    if "extra_save_txt" not in params:
                        params["extra_save_txt"] = (w_vals[2] == "enabled")
                    if "extra_save_format" not in params:
                        params["extra_save_format"] = str(w_vals[3])
                    if "extra_save_quality" not in params:
                        params["extra_save_quality"] = str(w_vals[4])
                elif nid == 1216 and len(w_vals) >= 7:
                    params.setdefault("fn_output_folder", str(w_vals[0]))
                    params.setdefault("fn_subfolder", str(w_vals[1]))
                    params.setdefault("fn_name_prefix", str(w_vals[2]))
                    params.setdefault("fn_wf_version", str(w_vals[3]))
                    params.setdefault("fn_upscaled_suffix", str(w_vals[4]))
                    params.setdefault("fn_delimiter", str(w_vals[5]))
                    params.setdefault("fn_date_format", str(w_vals[6]))
                elif nid == 2041 and len(w_vals) >= 2:
                    params.setdefault("fn_extra_subfolder", str(w_vals[1]))
                elif nid == 2122:
                    if "sharpen_enabled" not in params:
                        params["sharpen_enabled"] = (n.get("mode", 0) != 4)
                    if w_vals and "sharpen" not in params:
                        params["sharpen"] = float(w_vals[0])
                elif nid == 1980 and w_vals and "film_grain_enabled" not in params:
                    params["film_grain_enabled"] = bool(w_vals[0])
                elif nid == 1995 and w_vals and "sve_enabled" not in params:
                    params["sve_enabled"] = bool(w_vals[0])
                elif nid == 1241 and len(w_vals) >= 8:
                    if "sve_randomize_percent" not in params:
                        params["sve_randomize_percent"] = float(w_vals[0])
                    if "sve_strength" not in params:
                        params["sve_strength"] = float(w_vals[1])
                    if "sve_noise_insert" not in params:
                        params["sve_noise_insert"] = str(w_vals[2])
                    if "sve_steps_switchover_percent" not in params:
                        params["sve_steps_switchover_percent"] = float(w_vals[3])
                    if "sve_mask_starts_at" not in params:
                        params["sve_mask_starts_at"] = str(w_vals[6])
                    if "sve_mask_percent" not in params:
                        params["sve_mask_percent"] = float(w_vals[7])
                elif nid == 1983 and len(w_vals) >= 9:
                    if "film_grain_gray_scale" not in params:
                        params["film_grain_gray_scale"] = bool(w_vals[0])
                    if "film_grain_type" not in params:
                        params["film_grain_type"] = str(w_vals[1])
                    if "film_grain_sat" not in params:
                        params["film_grain_sat"] = float(w_vals[2])
                    if "film_grain_power" not in params:
                        params["film_grain_power"] = float(w_vals[3])
                    if "film_grain_shadows" not in params:
                        params["film_grain_shadows"] = float(w_vals[4])
                    if "film_grain_highs" not in params:
                        params["film_grain_highs"] = float(w_vals[5])
                    if "film_grain_scale" not in params:
                        params["film_grain_scale"] = float(w_vals[6])
                    if "film_grain_sharpen" not in params:
                        params["film_grain_sharpen"] = int(w_vals[7])
                    if "film_grain_src_gamma" not in params:
                        params["film_grain_src_gamma"] = float(w_vals[8])
                elif nid == 1912 and len(w_vals) >= 4:
                    if "sage_enable" not in params:
                        params["sage_enable"] = bool(w_vals[0])
                    if "torch_enable" not in params:
                        params["torch_enable"] = bool(w_vals[1])
                    if "sage_mode" not in params:
                        params["sage_mode"] = str(w_vals[2])
                    if "kitchen_enable" not in params:
                        params["kitchen_enable"] = bool(w_vals[3])
                if nid == 1981 and w_vals and "overlay_ai_enabled" not in params:
                    params["overlay_ai_enabled"] = bool(w_vals[0])
                elif nid == 1978 and len(w_vals) >= 4:
                    if "overlay_ai_text" not in params:
                        params["overlay_ai_text"] = str(w_vals[0])
                    if "overlay_ai_font" not in params:
                        params["overlay_ai_font"] = str(w_vals[1])
                    if "overlay_ai_size" not in params:
                        params["overlay_ai_size"] = int(w_vals[2])
                    if "overlay_ai_color" not in params:
                        params["overlay_ai_color"] = str(w_vals[3])
                    if len(w_vals) > 4 and "overlay_ai_align" not in params:
                        params["overlay_ai_align"] = str(w_vals[4])
                    if len(w_vals) > 5 and "overlay_ai_justify" not in params:
                        params["overlay_ai_justify"] = str(w_vals[5])
                    if len(w_vals) > 6 and "overlay_ai_margins" not in params:
                        params["overlay_ai_margins"] = int(w_vals[6])
                    if len(w_vals) > 8 and "overlay_ai_pos_x" not in params:
                        params["overlay_ai_pos_x"] = int(w_vals[8])
                    if len(w_vals) > 9 and "overlay_ai_pos_y" not in params:
                        params["overlay_ai_pos_y"] = int(w_vals[9])
                    if len(w_vals) > 10 and "overlay_ai_rotation" not in params:
                        params["overlay_ai_rotation"] = float(w_vals[10])
                elif nid == 1982 and w_vals and "overlay_sig_enabled" not in params:
                    params["overlay_sig_enabled"] = bool(w_vals[0])
                elif nid == 1979 and len(w_vals) >= 4:
                    if "overlay_sig_text" not in params:
                        params["overlay_sig_text"] = str(w_vals[0])
                    if "overlay_sig_font" not in params:
                        params["overlay_sig_font"] = str(w_vals[1])
                    if "overlay_sig_size" not in params:
                        params["overlay_sig_size"] = int(w_vals[2])
                    if "overlay_sig_color" not in params:
                        params["overlay_sig_color"] = str(w_vals[3])
                    if len(w_vals) > 4 and "overlay_sig_align" not in params:
                        params["overlay_sig_align"] = str(w_vals[4])
                    if len(w_vals) > 5 and "overlay_sig_justify" not in params:
                        params["overlay_sig_justify"] = str(w_vals[5])
                    if len(w_vals) > 6 and "overlay_sig_margins" not in params:
                        params["overlay_sig_margins"] = int(w_vals[6])
                    if len(w_vals) > 8 and "overlay_sig_pos_x" not in params:
                        params["overlay_sig_pos_x"] = int(w_vals[8])
                    if len(w_vals) > 9 and "overlay_sig_pos_y" not in params:
                        params["overlay_sig_pos_y"] = int(w_vals[9])
                    if len(w_vals) > 10 and "overlay_sig_rotation" not in params:
                        params["overlay_sig_rotation"] = float(w_vals[10])
                elif nid == 2134 and w_vals and "overlay_img_enabled" not in params:
                    params["overlay_img_enabled"] = bool(w_vals[0])
                elif nid == 2131 and w_vals and "overlay_img_file" not in params:
                    params["overlay_img_file"] = str(w_vals[0])
                elif nid == 2135 and len(w_vals) >= 2:
                    if "overlay_img_scale" not in params:
                        params["overlay_img_scale"] = round(max(0.05, min(0.50, float(w_vals[1]))), 3)
                elif nid == 2133 and len(w_vals) >= 2:
                    if "overlay_img_pos_x" not in params:
                        params["overlay_img_pos_x"] = int(w_vals[0])
                    if "overlay_img_pos_y" not in params:
                        params["overlay_img_pos_y"] = int(w_vals[1])

        # Fallback ratio calculation
        if "aspect_ratio" not in params and "width" in params and "height" in params:
            w, h = params["width"], params["height"]
            from math import gcd
            g = gcd(w, h)
            params["aspect_ratio"] = f"{w // g}:{h // g}"

        self.send_json(params)

    def handle_open_folder(self):
        folder = os.path.abspath(OUTPUT_DIR)
        if os.path.exists(folder):
            if sys.platform == "win32":
                os.startfile(folder)
            else:
                subprocess.Popen(["xdg-open", folder])
            self.send_json({"status": "opened", "folder": folder})
        else:
            self.send_json({"error": "Folder not found", "folder": folder}, status=404)

    def _is_wsl_configured(self) -> bool:
        """Checks silently via Windows Registry whether at least one WSL distro is installed."""
        if sys.platform != "win32":
            return True
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Lxss") as key:
                subkey_count, _, _ = winreg.QueryInfoKey(key)
                return subkey_count > 0
        except OSError:
            return False

    def _pick_native_path(self, is_file: bool, initial_dir: str = "", kind: str = "script") -> str:
        selected = ""
        webview_handled = False
        try:
            import webview
            if webview.windows:
                if is_file:
                    dialog_type = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or getattr(webview, "OPEN_DIALOG", 10)
                    if kind == "image":
                        file_types = ("Bilder (*.png;*.jpg;*.jpeg;*.webp;*.bmp)", "Alle Dateien (*.*)")
                    else:
                        file_types = ("Skripte & Programme (*.bat;*.cmd;*.sh;*.exe;*.ps1)", "Alle Dateien (*.*)")
                    kwargs = {"allow_multiple": False, "file_types": file_types}
                    if initial_dir:
                        kwargs["directory"] = initial_dir
                    res = webview.windows[0].create_file_dialog(dialog_type, **kwargs)
                else:
                    dialog_type = getattr(getattr(webview, "FileDialog", None), "FOLDER", None) or getattr(webview, "FOLDER_DIALOG", 20)
                    kwargs = {}
                    if initial_dir:
                        kwargs["directory"] = initial_dir
                    res = webview.windows[0].create_file_dialog(dialog_type, **kwargs)
                webview_handled = True
                if res and len(res) > 0:
                    selected = str(res[0])
        except Exception:
            pass

        if not webview_handled:
            try:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                if is_file:
                    if kind == "image":
                        ftypes = [("Bilder", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Alle Dateien", "*.*")]
                        title = "Referenzbild auswählen"
                    else:
                        ftypes = [("Skripte & Programme", "*.bat *.cmd *.sh *.exe *.ps1"), ("Alle Dateien", "*.*")]
                        title = "Datei auswählen"
                    kwargs = {"title": title, "filetypes": ftypes}
                    if initial_dir:
                        kwargs["initialdir"] = initial_dir
                    selected = filedialog.askopenfilename(**kwargs) or ""
                else:
                    kwargs = {"title": "Ordner auswählen"}
                    if initial_dir:
                        kwargs["initialdir"] = initial_dir
                    selected = filedialog.askdirectory(**kwargs) or ""
                root.destroy()
            except Exception:
                pass
        return selected

    def handle_browse_i2i_image(self):
        """Open native image picker starting in last_i2i_dir (or OUTPUT_DIR), remember folder, return image payload."""
        cfg = load_config()
        initial_dir = str(cfg.get("last_i2i_dir") or "").strip()
        if not initial_dir or not os.path.isdir(initial_dir):
            out_dir = get_output_dir()
            initial_dir = out_dir if out_dir and os.path.isdir(out_dir) else ""
        selected = self._pick_native_path(is_file=True, initial_dir=initial_dir, kind="image")
        if not selected or not os.path.isfile(selected):
            self.send_json({"path": ""})
            return
        parent_dir = os.path.dirname(os.path.abspath(selected))
        if parent_dir and os.path.isdir(parent_dir):
            save_config({"last_i2i_dir": parent_dir})
        ext = os.path.splitext(selected)[1].lower()
        mime = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
            ".bmp": "image/bmp",
        }.get(ext, "image/png")
        try:
            with open(selected, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            self.send_json({
                "path": selected,
                "name": os.path.basename(selected),
                "mime": mime,
                "b64": b64,
            })
        except Exception as e:
            self.send_json({"error": str(e)}, status=500)

    def _open_browse_dialog(self, is_file: bool, query: str = ""):
        """Open a native file or folder selection dialog and return the chosen path as JSON."""
        params = urllib.parse.parse_qs(query or "")
        initial = (params.get("initial") or [""])[0].strip()
        initial_dir = ""
        if initial:
            if os.path.isdir(initial):
                initial_dir = initial
            else:
                parent = os.path.dirname(initial)
                if parent and os.path.isdir(parent):
                    initial_dir = parent
        selected = self._pick_native_path(is_file=is_file, initial_dir=initial_dir, kind="script")

        if selected:
            selected = os.path.normpath(selected)

        self.send_json({"path": selected})

    def handle_browse_folder(self, query: str = ""):
        self._open_browse_dialog(is_file=False, query=query)

    def handle_browse_file(self, query: str = ""):
        self._open_browse_dialog(is_file=True, query=query)

    @staticmethod
    def _resolve_comfy_paths(cfg: dict, override_dir: str = "") -> dict:
        """Resolve local ComfyUI root, custom_nodes directory, and Python executable."""
        comfy_url = str(cfg.get("comfy_url", COMFY_URL)).strip().lower()
        parsed_url = urllib.parse.urlparse(comfy_url)
        host = (parsed_url.hostname or "").lower()
        is_remote = host not in ("", "127.0.0.1", "localhost", "::1")

        launch_cmd = str(cfg.get("comfy_launch_cmd", DEFAULT_LAUNCH_CMD)).strip()
        is_wsl = launch_cmd.startswith("wsl") or "~/" in launch_cmd or ".sh" in launch_cmd
        norm_override = (override_dir or str(cfg.get("comfy_dir") or "")).strip().strip('"').strip("'")
        if norm_override.startswith("\\\\wsl.localhost\\") or norm_override.startswith("\\\\wsl$\\"):
            parts = norm_override.split("\\")
            if len(parts) > 4:
                norm_override = "/" + "/".join(parts[4:])
                is_wsl = True
        elif norm_override.startswith("/"):
            is_wsl = True

        comfy_root = ""
        custom_nodes_dir = ""
        python_exe = ""

        # WSL auto-detection from running ComfyUI process or explicit Linux path
        if sys.platform == "win32" and is_wsl and not is_remote:
            if norm_override.startswith("/"):
                ov = norm_override.rstrip("/")
                try:
                    for cand in (ov, f"{ov}/ComfyUI"):
                        chk = subprocess.run(
                            ["wsl", "test", "-d", f"{cand}/custom_nodes"],
                            timeout=3,
                            creationflags=_NO_WINDOW_FLAGS,
                        )
                        if chk.returncode == 0:
                            comfy_root = cand
                            custom_nodes_dir = f"{cand}/custom_nodes"
                            break
                except Exception:
                    pass

            if not custom_nodes_dir:
                try:
                    proc = subprocess.run(
                        ["wsl", "bash", "-c", "ps -eo args | grep -E 'python.*main\\.py' | grep -v grep | head -n 1"],
                        capture_output=True, text=True, timeout=5,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                    line = (proc.stdout or "").strip()
                    if line:
                        tokens = line.split()
                        if tokens:
                            python_exe = tokens[0].strip()
                        for tok in tokens:
                            if tok.endswith("main.py") and "/" in tok:
                                cand_root = tok.rsplit("/", 1)[0]
                                chk = subprocess.run(
                                    ["wsl", "test", "-d", f"{cand_root}/custom_nodes"],
                                    timeout=3,
                                    creationflags=_NO_WINDOW_FLAGS,
                                )
                                if chk.returncode == 0:
                                    comfy_root = cand_root
                                    custom_nodes_dir = f"{cand_root}/custom_nodes"
                                break
                except Exception:
                    pass

            return {
                "comfy_root": comfy_root,
                "custom_nodes_dir": custom_nodes_dir,
                "python_exe": python_exe,
                "is_wsl": True,
                "is_remote": False,
            }

        candidates: list[str] = []
        if override_dir and override_dir.strip():
            candidates.append(override_dir.strip().strip('"').strip("'"))
        if cfg.get("comfy_dir"):
            candidates.append(str(cfg["comfy_dir"]).strip().strip('"').strip("'"))
        if launch_cmd and not is_wsl:
            clean_cmd = launch_cmd.strip('"').strip("'")
            if os.path.isfile(clean_cmd):
                candidates.append(os.path.dirname(clean_cmd))
            elif os.path.isdir(clean_cmd):
                candidates.append(clean_cmd)
        out_dir = str(cfg.get("output_dir", "")).strip()
        if out_dir and os.path.isdir(out_dir):
            parent = os.path.dirname(os.path.normpath(out_dir))
            candidates.append(parent)
            candidates.append(os.path.dirname(parent))

        for cand in candidates:
            if not cand or not os.path.isdir(cand):
                continue
            norm = os.path.normpath(cand)
            if os.path.basename(norm).lower() == "custom_nodes":
                custom_nodes_dir = norm
                comfy_root = os.path.dirname(norm)
                break
            portable_cn = os.path.join(norm, "ComfyUI", "custom_nodes")
            direct_cn = os.path.join(norm, "custom_nodes")
            if os.path.isdir(portable_cn):
                comfy_root = os.path.join(norm, "ComfyUI")
                custom_nodes_dir = portable_cn
                break
            if os.path.isdir(direct_cn):
                comfy_root = norm
                custom_nodes_dir = direct_cn
                break
            if os.path.isfile(os.path.join(norm, "main.py")) and os.path.isfile(os.path.join(norm, "nodes.py")):
                comfy_root = norm
                custom_nodes_dir = direct_cn
                break

        if comfy_root:
            search_bases = [comfy_root, os.path.dirname(comfy_root)]
            py_rel_paths = [
                os.path.join("python_embeded", "python.exe"),
                os.path.join("python_embedded", "python.exe"),
                os.path.join("venv", "Scripts", "python.exe"),
                os.path.join(".venv", "Scripts", "python.exe"),
                os.path.join("venv", "bin", "python"),
                os.path.join(".venv", "bin", "python"),
            ]
            for base in search_bases:
                for rel in py_rel_paths:
                    p = os.path.join(base, rel)
                    if os.path.isfile(p):
                        python_exe = p
                        break
                if python_exe:
                    break

        return {
            "comfy_root": comfy_root,
            "custom_nodes_dir": custom_nodes_dir,
            "python_exe": python_exe,
            "is_wsl": is_wsl,
            "is_remote": is_remote,
        }

    def handle_check_nodes(self):
        cfg = load_config()
        comfy_url = (cfg.get("comfy_url") or COMFY_URL).rstrip("/")
        paths = self._resolve_comfy_paths(cfg)

        comfy_online = False
        for attempt in range(2):
            try:
                stats = self._fetch_comfy_json(f"{comfy_url}/api/system_stats", timeout=6.0)
                if isinstance(stats, dict):
                    comfy_online = True
                    break
            except Exception:
                if attempt == 0:
                    time.sleep(0.4)

        if not comfy_online:
            parsed_comfy = urllib.parse.urlparse(comfy_url)
            comfy_host = parsed_comfy.hostname or "127.0.0.1"
            comfy_port = parsed_comfy.port or (443 if parsed_comfy.scheme == "https" else 80)
            try:
                with socket.create_connection((comfy_host, comfy_port), timeout=1.5):
                    comfy_online = True
            except Exception:
                comfy_online = False

        if not comfy_online:
            self.send_json({
                "comfy_online": False,
                "missing_packs": [],
                "total_missing_nodes": 0,
                "paths": paths,
            })
            return

        all_check_packs = list(REQUIRED_NODE_PACKS) + list(OPTIONAL_NODE_PACKS)
        all_nodes = []
        seen_node_names = set()
        for pack in all_check_packs:
            for n in pack.get("nodes", []):
                if n not in seen_node_names:
                    seen_node_names.add(n)
                    all_nodes.append(n)
        installed_nodes = set()
        indeterminate_nodes = set()

        # Query individual /object_info/{node} endpoints with bounded concurrency and retry.
        # Avoids the full /object_info endpoint which can take >10s and block ComfyUI's event loop.
        def _check_one(node_name: str):
            encoded = urllib.parse.quote(node_name, safe="")
            for attempt in range(2):
                try:
                    data = self._fetch_comfy_json(
                        f"{comfy_url}/api/object_info/{encoded}", timeout=5.0
                    )
                    if isinstance(data, dict):
                        return (node_name, node_name in data, True)
                except Exception:
                    if attempt == 0:
                        time.sleep(0.2)
            return (node_name, False, False)

        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=4) as pool:
            for res_name, is_present, check_ok in pool.map(_check_one, all_nodes):
                if is_present:
                    installed_nodes.add(res_name)
                elif not check_ok:
                    indeterminate_nodes.add(res_name)

        custom_nodes_dir = paths.get("custom_nodes_dir", "")
        is_wsl = bool(paths.get("is_wsl"))

        def _custom_node_folder_exists(folder_name: str) -> bool:
            if not custom_nodes_dir or not folder_name:
                return False
            if is_wsl and custom_nodes_dir.startswith("/"):
                try:
                    chk = subprocess.run(
                        ["wsl", "test", "-d", f"{custom_nodes_dir.rstrip('/')}/{folder_name}"],
                        timeout=3,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                    return chk.returncode == 0
                except Exception:
                    return False
            return os.path.isdir(os.path.join(custom_nodes_dir, folder_name))

        def _build_pack_entry(pack: dict) -> dict:
            nodes_list = list(pack.get("nodes", []))
            if not nodes_list:
                folder_ok = _custom_node_folder_exists(pack["id"])
                missing = [] if folder_ok else [pack["id"]]
                installed = folder_ok
            else:
                missing = [
                    n for n in nodes_list
                    if n not in installed_nodes and n not in indeterminate_nodes
                ]
                installed = len(missing) == 0
            entry = {
                "id": pack["id"],
                "name": pack["name"],
                "repo": pack["repo"],
                "required": bool(pack.get("required")),
                "required_for_de": pack.get("required_for_de", ""),
                "required_for_en": pack.get("required_for_en", ""),
                "feature_de": pack.get("feature_de", ""),
                "feature_en": pack.get("feature_en", ""),
                "description_de": pack["description_de"],
                "description_en": pack["description_en"],
                "total_nodes": len(nodes_list),
                "missing_nodes": missing,
                "installed": installed,
            }
            if missing and nodes_list:
                entry["folder_exists"] = _custom_node_folder_exists(pack["id"])
            return entry

        missing_packs = []
        all_packs = []
        optional_packs = []
        total_missing_nodes = 0

        for pack in REQUIRED_NODE_PACKS:
            pack_entry = _build_pack_entry(pack)
            if pack_entry["missing_nodes"]:
                total_missing_nodes += len(pack_entry["missing_nodes"])
                missing_packs.append(pack_entry)
            all_packs.append(pack_entry)

        for pack in OPTIONAL_NODE_PACKS:
            optional_packs.append(_build_pack_entry(pack))

        node_conflicts = []
        if custom_nodes_dir:
            for cdef in CONFLICTING_NODE_PACKS:
                found_alias = next(
                    (al for al in cdef.get("aliases", [cdef["id"]]) if _custom_node_folder_exists(al)),
                    None,
                )
                if found_alias:
                    node_conflicts.append({
                        "id": cdef["id"],
                        "folder": found_alias,
                        "severity": cdef["severity"],
                        "title": cdef["title"],
                        "message_de": cdef["message_de"],
                        "message_en": cdef["message_en"],
                    })

        self.send_json({
            "comfy_online": True,
            "missing_packs": missing_packs,
            "all_packs": all_packs,
            "optional_packs": optional_packs,
            "node_conflicts": node_conflicts,
            "total_missing_nodes": total_missing_nodes,
            "paths": paths,
        })

    _BG_REMOVE_CANDIDATES = (
        ("RMBG", "ComfyUI-RMBG"),
        ("InspyrenetRembg", "ComfyUI-Inspyrenet-Rembg"),
        ("InspyrenetRembgAdvanced", "ComfyUI-Inspyrenet-Rembg"),
        ("Image Remove Background (rembg)", "rembg-comfyui-node"),
        ("RemoveBackground", "ComfyUI / RemoveBackground"),
        ("ImageRembg", "rembg"),
        ("RembgNode", "rembg"),
    )

    def _detect_bg_remove_node(self, comfy_url: str) -> tuple[bool, str | None, dict | None, str | None]:
        """Return (comfy_online, node_type, node_info, pack_label)."""
        try:
            stats = self._fetch_comfy_json(f"{comfy_url}/api/system_stats", timeout=3.0)
            if not isinstance(stats, dict):
                return False, None, None, None
        except Exception:
            return False, None, None, None

        for node_name, pack_label in self._BG_REMOVE_CANDIDATES:
            try:
                encoded = urllib.parse.quote(node_name, safe="")
                data = self._fetch_comfy_json(f"{comfy_url}/api/object_info/{encoded}", timeout=3.0)
                if isinstance(data, dict) and node_name in data and isinstance(data[node_name], dict):
                    return True, node_name, data[node_name], pack_label
            except Exception:
                continue
        return True, None, None, None

    @staticmethod
    def _resolve_node_input_default(key: str, spec: list):
        """Resolve a sensible default value from a ComfyUI object_info input spec."""
        first = spec[0]
        meta = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}

        if isinstance(first, list):
            if key == "model" and "RMBG-2.0" in first:
                return "RMBG-2.0"
            if "default" in meta:
                return meta["default"]
            return first[0] if first else None
        if "default" in meta:
            return meta["default"]
        if first == "INT":
            return 0
        if first == "FLOAT":
            return 0.0
        if first == "BOOLEAN":
            return False
        if first == "STRING":
            return ""
        return None

    @classmethod
    def _build_bg_remove_prompt(cls, node_type: str, node_info: dict, uploaded_filename: str, filename_prefix: str) -> dict:
        """Build a minimal standalone ComfyUI API prompt for background removal."""
        prompt: dict[str, dict] = {
            "1": {
                "class_type": "LoadImage",
                "inputs": {"image": uploaded_filename},
            }
        }
        input_spec = node_info.get("input") or {}
        req_inputs = input_spec.get("required") or {}
        opt_inputs = input_spec.get("optional") or {}
        node_inputs: dict = {}
        image_wired = False

        for key, spec in req_inputs.items():
            if not isinstance(spec, list) or not spec:
                continue
            if spec[0] == "IMAGE" and not image_wired:
                node_inputs[key] = ["1", 0]
                image_wired = True
            else:
                val = cls._resolve_node_input_default(key, spec)
                if val is not None:
                    node_inputs[key] = val

        for key, spec in opt_inputs.items():
            if key in node_inputs or not isinstance(spec, list) or not spec:
                continue
            if spec[0] == "IMAGE":
                continue
            val = cls._resolve_node_input_default(key, spec)
            if val is not None:
                node_inputs[key] = val

        if not image_wired:
            node_inputs["image"] = ["1", 0]

        prompt["2"] = {
            "class_type": node_type,
            "inputs": node_inputs,
        }

        outputs = node_info.get("output") or []
        if "IMAGE" in outputs:
            img_slot = outputs.index("IMAGE")
            prompt["3"] = {
                "class_type": "SaveImage",
                "inputs": {
                    "images": ["2", img_slot],
                    "filename_prefix": filename_prefix,
                },
            }
        elif "MASK" in outputs:
            mask_slot = outputs.index("MASK")
            prompt["3"] = {
                "class_type": "JoinImageWithAlpha",
                "inputs": {
                    "image": ["1", 0],
                    "alpha": ["2", mask_slot],
                },
            }
            prompt["4"] = {
                "class_type": "SaveImage",
                "inputs": {
                    "images": ["3", 0],
                    "filename_prefix": filename_prefix,
                },
            }
        else:
            prompt["3"] = {
                "class_type": "SaveImage",
                "inputs": {
                    "images": ["2", 0],
                    "filename_prefix": filename_prefix,
                },
            }

        return prompt

    def handle_bg_remove_status(self):
        cfg = load_config()
        comfy_url = cfg.get("comfy_url", COMFY_URL).rstrip("/")
        comfy_online, node_type, _, pack_label = self._detect_bg_remove_node(comfy_url)
        if not comfy_online:
            self.send_json({
                "comfy_online": False,
                "available": False,
                "node_type": None,
                "pack_label": None,
                "reason": "comfy_offline",
            })
            return
        self.send_json({
            "comfy_online": True,
            "available": bool(node_type),
            "node_type": node_type,
            "pack_label": pack_label,
            "reason": "ok" if node_type else "no_node",
        })

    def handle_bg_remove(self, post_body: bytes | None):
        if not post_body:
            self.send_json({"error": "Empty request body"}, status=400)
            return
        try:
            payload = json.loads(post_body.decode("utf-8"))
        except Exception as e:
            self.send_json({"error": f"Invalid JSON: {e}"}, status=400)
            return

        cfg = load_config()
        comfy_url = cfg.get("comfy_url", COMFY_URL).rstrip("/")
        comfy_online, node_type, node_info, _ = self._detect_bg_remove_node(comfy_url)
        if not comfy_online:
            self.send_json({"error": "ComfyUI ist nicht erreichbar."}, status=503)
            return
        if not node_type or not node_info:
            self.send_json({"error": "Kein Background-Remover-Node in ComfyUI gefunden."}, status=400)
            return

        rel_filename = (payload.get("filename") or "").strip()
        image_base64 = (payload.get("image_base64") or "").strip()
        orig_name = (payload.get("original_filename") or rel_filename or "image.png").strip()

        img_bytes = None
        out_dir = get_output_dir()

        if rel_filename and out_dir and os.path.isdir(out_dir):
            safe_rel = rel_filename.lstrip("/\\").replace("/", os.sep)
            candidate = os.path.realpath(os.path.join(out_dir, safe_rel))
            root_real = os.path.realpath(out_dir)
            if (candidate == root_real or candidate.startswith(root_real + os.sep)) and os.path.isfile(candidate):
                with open(candidate, "rb") as f:
                    img_bytes = f.read()

        if img_bytes is None and image_base64:
            try:
                b64_data = image_base64.split(",", 1)[1] if "," in image_base64 else image_base64
                img_bytes = base64.b64decode(b64_data)
            except Exception as e:
                self.send_json({"error": f"Ungültige Bilddaten: {e}"}, status=400)
                return

        if not img_bytes:
            self.send_json({"error": "Kein gültiges Eingabebild gefunden."}, status=400)
            return

        try:
            base_only = os.path.basename(orig_name.replace("\\", "/")) or "image.png"
            stem = os.path.splitext(base_only)[0] or "image"
            upload_name = f"cockpit_bg_src_{uuid.uuid4().hex[:8]}.png"
            uploaded = discord_gif.comfy_upload_image(comfy_url, img_bytes, upload_name)

            api_prompt = self._build_bg_remove_prompt(
                node_type=node_type,
                node_info=node_info,
                uploaded_filename=uploaded,
                filename_prefix=f"nobg_{stem}",
            )
            client = ComfyClient(comfy_url)
            prompt_id = client.queue_prompt(api_prompt)
            if not prompt_id:
                self.send_json({"error": "ComfyUI konnte den Background-Remove-Job nicht einreihen."}, status=500)
                return

            with ACTIVE_JOBS_LOCK:
                _prune_active_jobs_locked()
                ACTIVE_JOBS[prompt_id] = {
                    "status": "running",
                    "prompt_id": prompt_id,
                    "type": "bg_remove",
                    "node_type": node_type,
                    "start_time": time.time(),
                }

            def watch_bg_remove(pid: str):
                try:
                    deadline = time.time() + 180.0
                    out_img_info = None
                    while time.time() < deadline:
                        with ACTIVE_JOBS_LOCK:
                            if ACTIVE_JOBS.get(pid, {}).get("status") in ("cancelled", "interrupted"):
                                return
                        time.sleep(0.4)
                        with ACTIVE_JOBS_LOCK:
                            if ACTIVE_JOBS.get(pid, {}).get("status") in ("cancelled", "interrupted"):
                                return
                        try:
                            entry = client.get_history(pid, timeout=2.0)
                        except Exception:
                            continue
                        if not entry:
                            continue
                        status_obj = entry.get("status") or {}
                        if status_obj.get("status_str") == "error":
                            err_msg = "ComfyUI Fehler bei der Hintergrundentfernung."
                            for msg_item in status_obj.get("messages") or []:
                                if isinstance(msg_item, list) and len(msg_item) >= 2 and msg_item[0] == "execution_error":
                                    if isinstance(msg_item[1], dict) and msg_item[1].get("exception_message"):
                                        err_msg = str(msg_item[1]["exception_message"]).strip()
                                        break
                            with ACTIVE_JOBS_LOCK:
                                if pid in ACTIVE_JOBS:
                                    ACTIVE_JOBS[pid]["status"] = "error"
                                    ACTIVE_JOBS[pid]["error"] = err_msg
                                    ACTIVE_JOBS[pid]["finished_at"] = time.time()
                            return
                        if status_obj.get("status_str") == "interrupted":
                            with ACTIVE_JOBS_LOCK:
                                if pid in ACTIVE_JOBS:
                                    ACTIVE_JOBS[pid]["status"] = "interrupted"
                                    ACTIVE_JOBS[pid]["finished_at"] = time.time()
                            return
                        outputs = entry.get("outputs") or {}
                        for node_out in outputs.values():
                            imgs = node_out.get("images") or []
                            if imgs:
                                out_img_info = imgs[0]
                                break
                        if out_img_info:
                            break

                    with ACTIVE_JOBS_LOCK:
                        if ACTIVE_JOBS.get(pid, {}).get("status") in ("cancelled", "interrupted"):
                            return

                    if not out_img_info:
                        with ACTIVE_JOBS_LOCK:
                            if pid in ACTIVE_JOBS:
                                ACTIVE_JOBS[pid]["status"] = "error"
                                ACTIVE_JOBS[pid]["error"] = "Zeitüberschreitung bei der Hintergrundentfernung."
                                ACTIVE_JOBS[pid]["finished_at"] = time.time()
                        return

                    view_qs = urllib.parse.urlencode({
                        "filename": out_img_info.get("filename", ""),
                        "subfolder": out_img_info.get("subfolder", ""),
                        "type": out_img_info.get("type", "output"),
                    })
                    view_req = urllib.request.Request(
                        f"{comfy_url}/api/view?{view_qs}",
                        headers={"User-Agent": "tA-StudioCockpit", "Host": urllib.parse.urlparse(comfy_url).netloc},
                    )
                    with urllib.request.urlopen(view_req, timeout=20.0) as resp:
                        result_bytes = resp.read()

                    if out_dir and os.path.isdir(out_dir):
                        rel_dir = os.path.dirname(rel_filename.replace("\\", "/")).strip("/") if rel_filename else ""
                        target_dir = os.path.normpath(os.path.join(out_dir, rel_dir.replace("/", os.sep))) if rel_dir else out_dir
                        if not _is_path_within(out_dir, target_dir):
                            rel_dir = ""
                            target_dir = out_dir
                        os.makedirs(target_dir, exist_ok=True)
                        clean_stem = stem[:-5] if stem.endswith("_nobg") else stem
                        candidate_name = f"{clean_stem}_nobg.png"
                        idx = 2
                        while os.path.exists(os.path.join(target_dir, candidate_name)):
                            candidate_name = f"{clean_stem}_nobg_{idx}.png"
                            idx += 1
                        target_path = os.path.join(target_dir, candidate_name)
                        if not _is_path_within(out_dir, target_path):
                            raise ValueError("Ungültiger Ausgabepfad außerhalb des Ausgabeordners.")
                        with open(target_path, "wb") as f:
                            f.write(result_bytes)
                        rel_out = f"{rel_dir}/{candidate_name}" if rel_dir else candidate_name
                        out_fn = rel_out
                        out_url = f"/output/{urllib.parse.quote(rel_out, safe='/')}"
                    else:
                        out_fn = out_img_info.get("filename", f"{stem}_nobg.png")
                        out_url = f"/view?{view_qs}"

                    with ACTIVE_JOBS_LOCK:
                        if pid in ACTIVE_JOBS and ACTIVE_JOBS[pid].get("status") not in ("cancelled", "interrupted"):
                            ACTIVE_JOBS[pid]["filename"] = out_fn
                            ACTIVE_JOBS[pid]["image_url"] = out_url
                            ACTIVE_JOBS[pid]["node_type"] = node_type
                            ACTIVE_JOBS[pid]["status"] = "done"
                            ACTIVE_JOBS[pid]["finished_at"] = time.time()
                except Exception as e:
                    with ACTIVE_JOBS_LOCK:
                        if pid in ACTIVE_JOBS and ACTIVE_JOBS[pid].get("status") not in ("cancelled", "interrupted"):
                            ACTIVE_JOBS[pid]["status"] = "error"
                            ACTIVE_JOBS[pid]["error"] = str(e)
                            ACTIVE_JOBS[pid]["finished_at"] = time.time()

            threading.Thread(target=watch_bg_remove, args=(prompt_id,), daemon=True).start()
            self.send_json({
                "status": "started",
                "prompt_id": prompt_id,
                "node_type": node_type,
            })
        except Exception as e:
            self.send_json({"error": str(e)}, status=500)

    @staticmethod
    def _append_install_log(msg: str):
        with NODE_INSTALL_LOCK:
            NODE_INSTALL_JOB["logs"].append(msg)
            if len(NODE_INSTALL_JOB["logs"]) > 200:
                NODE_INSTALL_JOB["logs"] = NODE_INSTALL_JOB["logs"][-200:]

    @classmethod
    def _install_single_pack(cls, pack: dict, custom_nodes_dir: str, python_exe: str, is_wsl: bool = False, lang: str = "de") -> tuple[bool, str]:
        en = lang == "en"
        pack_id = pack["id"]
        repo_url = pack["repo"].rstrip("/")
        cls._append_install_log(f"▶ {pack_id}: {'Starting installation...' if en else 'Starte Installation...'}")

        if is_wsl and custom_nodes_dir.startswith("/"):
            target_wsl = f"{custom_nodes_dir.rstrip('/')}/{pack_id}"
            try:
                cls._append_install_log(f"  [WSL] {'Target' if en else 'Ziel'}: {target_wsl}")
                q_cn = shlex.quote(custom_nodes_dir)
                q_tw = shlex.quote(target_wsl)
                q_repo = shlex.quote(f"{repo_url}.git")
                cmd_script = (
                    f"mkdir -p {q_cn} && "
                    f"if [ -d {q_tw}/.git ]; then git -C {q_tw} pull; "
                    f"else rm -rf {q_tw} && git clone --depth 1 {q_repo} {q_tw}; fi"
                )
                proc = subprocess.run(
                    ["wsl", "bash", "-l", "-c", cmd_script],
                    capture_output=True, text=True, timeout=240,
                    creationflags=_NO_WINDOW_FLAGS,
                )
                if proc.returncode != 0:
                    err = (proc.stderr or proc.stdout or ("WSL git failed" if en else "WSL git fehlgeschlagen")).strip()
                    cls._append_install_log(f"  ✖ {'WSL git error' if en else 'WSL git Fehler'}: {err}")
                    return False, err

                if python_exe:
                    q_py = shlex.quote(python_exe)
                    req_cmd = (
                        f"if [ -f {q_tw}/requirements.txt ]; then "
                        f"{q_py} -m pip install -r {q_tw}/requirements.txt; fi"
                    )
                    cls._append_install_log(f"  [WSL] {'Checking' if en else 'Prüfe'} requirements.txt ({python_exe})...")
                    p_req = subprocess.run(
                        ["wsl", "bash", "-l", "-c", req_cmd],
                        capture_output=True, text=True, timeout=300,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                    if p_req.returncode != 0:
                        err = (p_req.stderr or p_req.stdout or ("WSL pip error" if en else "WSL pip Fehler")).strip().splitlines()[-1]
                        cls._append_install_log(f"  ⚠ {'WSL pip error' if en else 'WSL pip Fehler'}: {err}")
                        return False, f"requirements.txt: {err}"

                cls._append_install_log(
                    f"  ✓ {pack_id} {'successfully installed in WSL.' if en else 'erfolgreich in WSL installiert.'}"
                )
                return True, "ok"
            except Exception as e:
                cls._append_install_log(f"  ✖ {'WSL error for' if en else 'WSL Fehler bei'} {pack_id}: {e}")
                return False, str(e)

        target_dir = os.path.join(custom_nodes_dir, pack_id)
        git_exe = shutil.which("git")

        os.makedirs(custom_nodes_dir, exist_ok=True)

        try:
            if git_exe:
                if os.path.isdir(os.path.join(target_dir, ".git")):
                    cls._append_install_log(f"  git pull in {target_dir}")
                    proc = subprocess.run(
                        [git_exe, "-C", target_dir, "pull"],
                        capture_output=True, text=True, timeout=180,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                else:
                    if os.path.isdir(target_dir):
                        shutil.rmtree(target_dir, ignore_errors=True)
                    cls._append_install_log(f"  git clone {repo_url}.git")
                    proc = subprocess.run(
                        [git_exe, "clone", "--depth", "1", f"{repo_url}.git", target_dir],
                        capture_output=True, text=True, timeout=240,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                if proc.returncode != 0:
                    err = (proc.stderr or proc.stdout or ("git failed" if en else "git fehlgeschlagen")).strip()
                    cls._append_install_log(f"  ✖ {'git error' if en else 'git Fehler'}: {err}")
                    return False, err
            else:
                cls._append_install_log(
                    "  git not found – downloading GitHub ZIP..." if en else "  git nicht gefunden – lade GitHub-ZIP herunter..."
                )
                zip_bytes = None
                for branch in ("main", "master"):
                    zip_url = f"{repo_url}/archive/refs/heads/{branch}.zip"
                    try:
                        req = urllib.request.Request(zip_url, headers={"User-Agent": "tA-StudioCockpit"})
                        with urllib.request.urlopen(req, timeout=60.0) as resp:
                            if resp.status == 200:
                                zip_bytes = resp.read()
                                break
                    except Exception:
                        continue
                if not zip_bytes:
                    msg = f"ZIP download from {repo_url} failed." if en else f"ZIP-Download von {repo_url} fehlgeschlagen."
                    cls._append_install_log(f"  ✖ {msg}")
                    return False, msg

                if os.path.isdir(target_dir):
                    shutil.rmtree(target_dir, ignore_errors=True)
                with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
                    for member in zf.infolist():
                        member_dest = os.path.normpath(os.path.join(custom_nodes_dir, member.filename))
                        if not _is_path_within(custom_nodes_dir, member_dest):
                            raise ValueError(f"Unsicherer ZIP-Eintrag: {member.filename}")
                    top_dirs = {name.split("/")[0] for name in zf.namelist() if "/" in name}
                    zf.extractall(custom_nodes_dir)
                extracted_root = os.path.join(custom_nodes_dir, next(iter(top_dirs), ""))
                if extracted_root and os.path.isdir(extracted_root) and extracted_root != target_dir:
                    os.rename(extracted_root, target_dir)

            req_file = os.path.join(target_dir, "requirements.txt")
            if os.path.isfile(req_file):
                if python_exe and os.path.isfile(python_exe):
                    cls._append_install_log(f"  pip install -r requirements.txt ({os.path.basename(python_exe)})")
                    env = os.environ.copy()
                    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
                    proc = subprocess.run(
                        [python_exe, "-m", "pip", "install", "-r", req_file],
                        capture_output=True, text=True, timeout=300, env=env,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                    if proc.returncode != 0:
                        err = (proc.stderr or proc.stdout or "pip error").strip().splitlines()[-1]
                        cls._append_install_log(f"  ⚠ {'pip warning/error' if en else 'pip Warnung/Fehler'}: {err}")
                        return False, f"requirements.txt: {err}"
                else:
                    cls._append_install_log(
                        "  ⚠ ComfyUI Python not found – skipping requirements.txt." if en else "  ⚠ ComfyUI Python nicht gefunden – requirements.txt übersprungen."
                    )

            cls._append_install_log(f"  ✓ {pack_id} {'installed successfully.' if en else 'erfolgreich installiert.'}")
            return True, "ok"
        except Exception as e:
            cls._append_install_log(f"  ✖ {'Error for' if en else 'Fehler bei'} {pack_id}: {e}")
            return False, str(e)

    def handle_install_nodes_status(self):
        with NODE_INSTALL_LOCK:
            self.send_json(dict(NODE_INSTALL_JOB))

    def handle_install_nodes(self, post_body: bytes | None):
        with NODE_INSTALL_LOCK:
            if NODE_INSTALL_JOB.get("status") == "running":
                self.send_json({"error": "Installation läuft bereits."}, status=409)
                return

        payload = {}
        if post_body:
            try:
                payload = json.loads(post_body.decode("utf-8"))
            except Exception:
                pass

        cfg = load_config()
        override_dir = str(payload.get("comfy_dir", "")).strip()
        paths = self._resolve_comfy_paths(cfg, override_dir=override_dir)

        if paths.get("is_remote"):
            self.send_json({
                "error": "ComfyUI läuft auf einem Remote-Rechner. Bitte installiere die Custom Nodes direkt dort (z. B. über ComfyUI-Manager)."
            }, status=400)
            return

        custom_nodes_dir = paths.get("custom_nodes_dir", "")
        is_wsl = bool(paths.get("is_wsl"))
        dir_ok = bool(custom_nodes_dir) and (
            (is_wsl and custom_nodes_dir.startswith("/")) or os.path.isdir(os.path.dirname(custom_nodes_dir))
        )
        if not dir_ok:
            self.send_json({
                "code": "NO_COMFY_DIR",
                "error": "Der ComfyUI-Ordner konnte nicht automatisch gefunden werden. Bitte wähle deinen ComfyUI-Ordner aus."
            }, status=400)
            return

        if override_dir and paths.get("comfy_root"):
            save_config({"comfy_dir": override_dir})

        requested_ids = payload.get("pack_ids")
        pack_map = {p["id"]: p for p in (REQUIRED_NODE_PACKS + OPTIONAL_NODE_PACKS)}
        if isinstance(requested_ids, list) and requested_ids:
            expanded_ids = []
            seen_ids = set()

            def _add_with_deps(pid: str):
                if pid in seen_ids or pid not in pack_map:
                    return
                seen_ids.add(pid)
                for dep_id in pack_map[pid].get("depends_on", []):
                    _add_with_deps(dep_id)
                expanded_ids.append(pid)

            for pid in requested_ids:
                _add_with_deps(pid)
            packs_to_install = [pack_map[pid] for pid in expanded_ids]
        else:
            packs_to_install = list(REQUIRED_NODE_PACKS)

        if not packs_to_install:
            self.send_json({"error": "Keine gültigen Node-Packs ausgewählt."}, status=400)
            return

        python_exe = paths.get("python_exe", "")
        lang = str(payload.get("lang") or cfg.get("language") or "de").strip().lower()
        en = lang == "en"
        with NODE_INSTALL_LOCK:
            NODE_INSTALL_JOB.update({
                "status": "running",
                "current_pack": packs_to_install[0]["id"],
                "completed": 0,
                "total": len(packs_to_install),
                "logs": [f"{'Target folder' if en else 'Zielordner'}: {custom_nodes_dir}"],
                "results": {},
                "error": "",
            })

        def worker():
            all_ok = True
            for idx, pack in enumerate(packs_to_install):
                with NODE_INSTALL_LOCK:
                    NODE_INSTALL_JOB["current_pack"] = pack["id"]
                ok, msg = self._install_single_pack(pack, custom_nodes_dir, python_exe, is_wsl=is_wsl, lang=lang)
                if not ok:
                    all_ok = False
                with NODE_INSTALL_LOCK:
                    NODE_INSTALL_JOB["results"][pack["id"]] = {"ok": ok, "message": msg}
                    NODE_INSTALL_JOB["completed"] = idx + 1

            with NODE_INSTALL_LOCK:
                NODE_INSTALL_JOB["current_pack"] = ""
                NODE_INSTALL_JOB["status"] = "done" if all_ok else "error"
                if not all_ok:
                    NODE_INSTALL_JOB["error"] = (
                        "At least one pack could not be installed completely."
                        if en else
                        "Mindestens ein Pack konnte nicht vollständig installiert werden."
                    )

        threading.Thread(target=worker, daemon=True).start()
        self.send_json({"status": "started", "total": len(packs_to_install), "custom_nodes_dir": custom_nodes_dir})

    @staticmethod
    def _to_wsl_path(win_path: str) -> str:
        """Convert a Windows drive or WSL UNC path to a Linux/WSL path."""
        p = str(win_path or "").strip()
        if not p:
            return ""
        if p.startswith("/"):
            return p
        norm = p.replace("\\", "/")
        for prefix in ("//wsl.localhost/", "//wsl$/"):
            if norm.lower().startswith(prefix):
                rest = norm[len(prefix):]
                parts = rest.split("/", 1)
                return "/" + parts[1] if len(parts) > 1 else "/"
        if len(norm) >= 2 and norm[1] == ":" and norm[0].isalpha():
            drive = norm[0].lower()
            tail = norm[2:].lstrip("/")
            return f"/mnt/{drive}/{tail}" if tail else f"/mnt/{drive}"
        return norm

    def _prepare_extra_models_yaml(self, extra_dir: str, is_wsl: bool = False) -> tuple[str, str]:
        """Write studio_extra_model_paths.yaml in DATA_DIR without touching user's extra_model_paths.yaml.

        Returns (host_yaml_path, cli_yaml_path).
        """
        raw = str(extra_dir or "").strip()
        if not raw:
            return ("", "")

        base_dir = raw
        if os.path.isdir(raw):
            nested_models = os.path.join(raw, "models")
            if (
                os.path.isdir(nested_models)
                and not os.path.isdir(os.path.join(raw, "loras"))
                and not os.path.isdir(os.path.join(raw, "checkpoints"))
            ):
                base_dir = nested_models

        yaml_base = self._to_wsl_path(base_dir) if is_wsl else base_dir.replace("\\", "/")
        yaml_base_escaped = yaml_base.replace('"', '\\"')

        # Map standard ComfyUI model categories (support singular 'lora' if present)
        loras_sub = "lora" if (os.path.isdir(os.path.join(base_dir, "lora")) and not os.path.isdir(os.path.join(base_dir, "loras"))) else "loras"
        lines = [
            "# Auto-generated by tA-Studio-Cockpit (safe, separate from ComfyUI's extra_model_paths.yaml)",
            "studio_cockpit_extra:",
            f'  base_path: "{yaml_base_escaped}"',
            "  checkpoints: checkpoints",
            "  diffusion_models: diffusion_models",
            "  unet: unet",
            f"  loras: {loras_sub}",
            "  vae: vae",
            "  clip: clip",
            "  text_encoders: text_encoders",
            "  clip_vision: clip_vision",
            "  controlnet: controlnet",
            "  embeddings: embeddings",
            "  upscale_models: upscale_models",
            "  audio_encoders: audio_encoders",
            "  clip_projections: clip_projections",
            "  plato_keys: plato_keys",
            "  latent_upscale_models: latent_upscale_models",
            "  h3_temporal_models: h3_temporal_models",
            "  pdd_acc: pdd_acc",
            "",
        ]
        data_dir = os.path.dirname(CONFIG_PATH)
        os.makedirs(data_dir, exist_ok=True)
        host_yaml = os.path.join(data_dir, "studio_extra_model_paths.yaml")
        with open(host_yaml, "w", encoding="utf-8") as yf:
            yf.write("\n".join(lines))
        cli_yaml = self._to_wsl_path(host_yaml) if is_wsl else host_yaml
        return (host_yaml, cli_yaml)

    def _is_port_listening(self, port: int) -> bool:
        """Prüft, ob auf dem lokalen Port (IPv4 oder IPv6) noch ein Prozess lauscht."""
        for family, host in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
            try:
                with socket.socket(family, socket.SOCK_STREAM) as sock:
                    sock.settimeout(0.25)
                    if sock.connect_ex((host, port)) == 0:
                        return True
            except OSError:
                continue
        return False

    def _find_windows_pids_on_port(self, port: int) -> set[int]:
        """Ermittelt alle PIDs, die unter Windows auf einem TCP-Port lauschen."""
        pids: set[int] = set()
        my_pid = os.getpid()
        needle = f":{port}"
        try:
            out = subprocess.check_output(
                ["netstat", "-ano", "-p", "TCP"],
                text=True, errors="replace", timeout=5,
                creationflags=_NO_WINDOW_FLAGS,
            )
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[0].upper() == "TCP" and parts[3].upper() == "LISTENING":
                    if parts[1].endswith(needle):
                        try:
                            pid = int(parts[4])
                            if pid > 0 and pid != my_pid:
                                pids.add(pid)
                        except ValueError:
                            pass
        except Exception:
            pass
        return pids

    def _stop_comfy_on_port(self, port: int, is_wsl: bool = False) -> bool:
        """Stoppt einen laufenden ComfyUI-Prozess auf dem konfigurierten Port.
        Gibt True zurück, wenn der Port danach frei ist, sonst False.
        """
        if not self._is_port_listening(port):
            return True

        if sys.platform == "win32" and is_wsl:
            try:
                subprocess.run(
                    [
                        "wsl", "bash", "-lc",
                        f"pkill -TERM -f 'ComfyUI/main\\.py' 2>/dev/null || pkill -TERM -f 'main\\.py.*{port}' 2>/dev/null || fuser -k -TERM {port}/tcp >/dev/null 2>&1 || true",
                    ],
                    timeout=6,
                    capture_output=True,
                    creationflags=_NO_WINDOW_FLAGS,
                )
            except Exception:
                pass
            deadline = time.time() + 3.5
            while time.time() < deadline:
                if not self._is_port_listening(port):
                    break
                time.sleep(0.25)
            if self._is_port_listening(port):
                try:
                    subprocess.run(
                        ["wsl", "bash", "-lc", f"fuser -k -KILL {port}/tcp >/dev/null 2>&1 || true"],
                        timeout=6,
                        capture_output=True,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                except Exception:
                    pass
                deadline = time.time() + 4.0
                while time.time() < deadline:
                    if not self._is_port_listening(port):
                        break
                    time.sleep(0.25)
        elif sys.platform == "win32":
            pids = self._find_windows_pids_on_port(port)
            for pid in pids:
                try:
                    subprocess.run(["taskkill", "/PID", str(pid)], timeout=4, capture_output=True, creationflags=_NO_WINDOW_FLAGS)
                except Exception:
                    pass

            grace_deadline = time.time() + 2.0
            while time.time() < grace_deadline:
                if not self._is_port_listening(port):
                    break
                time.sleep(0.25)

            if self._is_port_listening(port):
                pids |= self._find_windows_pids_on_port(port)
                for pid in pids:
                    try:
                        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], timeout=6, capture_output=True, creationflags=_NO_WINDOW_FLAGS)
                    except Exception:
                        pass
                force_deadline = time.time() + 4.0
                while time.time() < force_deadline:
                    if not self._is_port_listening(port):
                        break
                    time.sleep(0.25)

            # Extra fallback equivalent to `fuser -k -KILL` on Windows
            if self._is_port_listening(port):
                try:
                    my_pid = os.getpid()
                    ps_cmd = (
                        f"Get-NetTCPConnection -LocalPort {int(port)} -State Listen -ErrorAction SilentlyContinue "
                        f"| Select-Object -ExpandProperty OwningProcess -Unique "
                        f"| Where-Object {{ $_ -gt 0 -and $_ -ne {my_pid} }} "
                        f"| ForEach-Object {{ Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }}"
                    )
                    subprocess.run(
                        ["powershell", "-NoProfile", "-Command", ps_cmd],
                        timeout=8,
                        capture_output=True,
                        creationflags=_NO_WINDOW_FLAGS,
                    )
                except Exception:
                    pass
                final_deadline = time.time() + 3.0
                while time.time() < final_deadline:
                    if not self._is_port_listening(port):
                        break
                    time.sleep(0.25)

        if self._is_port_listening(port):
            return False

        # Allow wrapper scripts (e.g. cei1-dev.sh / run_nvidia_gpu.bat) to finish cleanup before relaunch
        time.sleep(1.5 if is_wsl else 0.8)
        return True

    def handle_restart_comfy(self, post_body: bytes = b""):
        cfg = load_config()
        cmd = cfg.get("comfy_launch_cmd", DEFAULT_LAUNCH_CMD).strip()
        if not cmd and post_body:
            try:
                body = json.loads(post_body.decode("utf-8"))
                cmd = str(body.get("comfy_launch_cmd", "")).strip()
            except Exception:
                pass

        comfy_url = (cfg.get("comfy_url") or COMFY_URL).rstrip("/")
        parsed_comfy = urllib.parse.urlparse(comfy_url)
        port = parsed_comfy.port or (443 if parsed_comfy.scheme == "https" else 80)

        # 1. Prefer in-place ComfyUI-Manager reboot if available (works cleanly on both Windows & WSL)
        for mgr_path in ("/api/manager/reboot", "/manager/reboot", "/manager/restart"):
            for method in ("POST", "GET"):
                try:
                    req = urllib.request.Request(
                        f"{comfy_url}{mgr_path}",
                        data=(b"{}" if method == "POST" else None),
                        headers={"Content-Type": "application/json"} if method == "POST" else {},
                        method=method,
                    )
                    with urllib.request.urlopen(req, timeout=4) as resp:
                        if 200 <= resp.status < 300:
                            self.send_json({"status": "launched", "method": "manager_reboot"})
                            return
                except (http.client.RemoteDisconnected, ConnectionResetError, ConnectionAbortedError):
                    # ComfyUI-Manager immediately execv'd and closed the connection
                    self.send_json({"status": "launched", "method": "manager_reboot"})
                    return
                except urllib.error.HTTPError as he:
                    if he.code in (404, 405):
                        continue
                    continue
                except urllib.error.URLError as ue:
                    if isinstance(getattr(ue, "reason", None), (http.client.RemoteDisconnected, ConnectionResetError, ConnectionAbortedError)):
                        self.send_json({"status": "launched", "method": "manager_reboot"})
                        return
                    continue
                except Exception:
                    continue

        if not cmd:
            self.handle_launch_comfy(post_body)
            return

        # 2. Fallback: stop ComfyUI on its port and only relaunch once the port is actually free
        is_wsl = cmd.startswith("wsl") or "~/" in cmd or ".sh" in cmd
        port_free = self._stop_comfy_on_port(port, is_wsl=is_wsl)
        if not port_free:
            self.send_json(
                {
                    "code": "PORT_STILL_IN_USE",
                    "error": f"ComfyUI auf Port {port} konnte nicht automatisch beendet werden. Bitte das laufende ComfyUI-Terminal zuerst schließen (z. B. Strg+C) und dann erneut starten.",
                },
                status=409,
            )
            return
        self.handle_launch_comfy(post_body)

    def handle_launch_comfy(self, post_body: bytes = b""):
        cfg = load_config()
        cmd = cfg.get("comfy_launch_cmd", DEFAULT_LAUNCH_CMD).strip()
        if not cmd and post_body:
            try:
                body = json.loads(post_body.decode("utf-8"))
                cand_cmd = str(body.get("comfy_launch_cmd", "")).strip()
                if cand_cmd:
                    cmd = _validate_launch_command(cand_cmd)
                    save_config({"comfy_launch_cmd": cmd})
            except ValueError as ve:
                self.send_json({"error": str(ve)}, status=400)
                return
            except Exception:
                pass
        if not cmd:
            self.send_json(
                {
                    "code": "NO_LAUNCH_CMD",
                    "error": "Kein ComfyUI Start-Befehl konfiguriert. Bitte trage in den Einstellungen (⚙️) den Pfad zu deiner eigenen Windows-.bat (z. B. run_nvidia_gpu.bat) oder deinem Start-Befehl ein."
                },
                status=400,
            )
            return

        try:
            cmd = _validate_launch_command(cmd)
        except ValueError as ve:
            self.send_json({"error": str(ve)}, status=400)
            return

        try:
            wt_used = False
            is_wsl = cmd.startswith("wsl") or "~/" in cmd or ".sh" in cmd

            if is_wsl and sys.platform == "win32" and not self._is_wsl_configured():
                self.send_json(
                    {
                        "error": "WSL ist auf diesem PC nicht eingerichtet. Bitte trage in den Einstellungen (⚙️) stattdessen den Pfad zu deiner Windows-.bat (z. B. run_nvidia_gpu.bat) ein."
                    },
                    status=400,
                )
                return

            extra_models_dir = str(cfg.get("extra_models_dir", "") or "").strip()
            extra_yaml_host, extra_yaml_cli = ("", "")
            if extra_models_dir:
                extra_yaml_host, extra_yaml_cli = self._prepare_extra_models_yaml(extra_models_dir, is_wsl=is_wsl)

            # Prepare WSL login invocation if target is WSL
            wsl_argv: list[str] = []
            if is_wsl:
                clean_subcmd = cmd
                if clean_subcmd.startswith("wsl"):
                    clean_subcmd = clean_subcmd[3:].strip()
                if clean_subcmd.startswith("bash"):
                    clean_subcmd = clean_subcmd[4:].strip()
                if not clean_subcmd:
                    self.send_json({"error": "Unvollständiger WSL-Start-Befehl. Bitte Skriptpfad angeben."}, status=400)
                    return
                if any(ch in clean_subcmd for ch in ("$", "(", ")")):
                    self.send_json(
                        {"error": "Ungültige Zeichen im WSL-Start-Befehl ($ und Klammern sind nicht erlaubt)."},
                        status=400,
                    )
                    return

                if extra_yaml_cli and "--extra-model-paths-config" not in clean_subcmd:
                    escaped_cli = extra_yaml_cli.replace("'", "'\"'\"'")
                    clean_subcmd = f"{clean_subcmd} --extra-model-paths-config '{escaped_cli}'"

                # -l (login): sources /etc/profile and ~/.bashrc (ensuring conda base and lm-studio path are active).
                # Do NOT use -i (interactive monitor mode) on script execution, as job-control conflicts with setsid in cei1-dev.sh.
                wsl_argv = ["wsl", "--cd", "~", "bash", "-l", "-c", clean_subcmd]

            launch_env = os.environ.copy()
            studio_cloud_keys = get_cloud_api_keys(cfg)
            for env_var, val in studio_cloud_keys.items():
                if val:
                    launch_env[env_var] = val
            if is_wsl and studio_cloud_keys:
                existing_wslenv = launch_env.get("WSLENV", "")
                wsl_parts = [p for p in existing_wslenv.split(":") if p]
                for env_var in studio_cloud_keys:
                    if env_var not in wsl_parts and f"{env_var}/u" not in wsl_parts:
                        wsl_parts.append(env_var)
                launch_env["WSLENV"] = ":".join(wsl_parts)

            # Launch in Windows Terminal or classic fallback without shell=True
            if sys.platform == "win32":
                wt_exe = shutil.which("wt") or shutil.which("wt.exe")
                if not wt_exe:
                    local_app_data = os.environ.get("LOCALAPPDATA", "")
                    cand = os.path.join(local_app_data, "Microsoft", "WindowsApps", "wt.exe")
                    if os.path.isfile(cand):
                        wt_exe = cand

                if wt_exe:
                    wt_used = True
                    profile = get_wt_wsl_profile() if is_wsl else None
                    if is_wsl:
                        argv = [wt_exe, "-w", "0", "new-tab"]
                        if profile:
                            argv.extend(["-p", profile])
                        argv.extend(["--title", "ComfyUI (WSL)"])
                        argv.extend(wsl_argv)
                    else:
                        unquoted = cmd.strip().strip('"')
                        extra_args = ["--extra-model-paths-config", extra_yaml_host] if (extra_yaml_host and "--extra-model-paths-config" not in cmd) else []
                        if unquoted.lower().endswith((".bat", ".cmd")):
                            argv = [wt_exe, "-w", "0", "new-tab", "--title", "ComfyUI", "cmd.exe", "/k", unquoted, *extra_args]
                        else:
                            parts = [p.strip('"') for p in shlex.split(cmd, posix=False) if p.strip('"')]
                            if not parts:
                                self.send_json({"error": "Ungültiger Start-Befehl."}, status=400)
                                return
                            argv = [wt_exe, "-w", "0", "new-tab", "--title", "ComfyUI", *parts, *extra_args]
                    subprocess.Popen(argv, env=launch_env)
                else:
                    # Fallback to classic console
                    new_console = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
                    if is_wsl:
                        subprocess.Popen(wsl_argv, env=launch_env, creationflags=new_console)
                    else:
                        unquoted = cmd.strip().strip('"')
                        extra_args = ["--extra-model-paths-config", extra_yaml_host] if (extra_yaml_host and "--extra-model-paths-config" not in cmd) else []
                        if unquoted.lower().endswith((".bat", ".cmd")):
                            subprocess.Popen(["cmd.exe", "/k", unquoted, *extra_args], env=launch_env, creationflags=new_console)
                        else:
                            parts = [p.strip('"') for p in shlex.split(cmd, posix=False) if p.strip('"')]
                            if not parts:
                                self.send_json({"error": "Ungültiger Start-Befehl."}, status=400)
                                return
                            subprocess.Popen(["cmd.exe", "/k", *parts, *extra_args], env=launch_env, creationflags=new_console)
            else:
                parts = shlex.split(cmd, posix=True)
                if not parts:
                    self.send_json({"error": "Ungültiger Start-Befehl."}, status=400)
                    return
                if extra_yaml_host and "--extra-model-paths-config" not in cmd:
                    parts.extend(["--extra-model-paths-config", extra_yaml_host])
                subprocess.Popen(parts, env=launch_env)

            self.send_json({"status": "launched", "command": cmd, "terminal": "wt" if wt_used else "classic"})
        except Exception as e:
            self.send_json({"error": f"Fehler beim Starten: {e}"}, status=500)

    def handle_output_file(self, filename: str):
        out_dir = get_output_dir()
        rel = urllib.parse.unquote(filename).lstrip("/\\").replace("/", os.sep)
        filepath = os.path.normpath(os.path.join(out_dir, rel))
        if not _is_path_within(out_dir, filepath) or not os.path.isfile(filepath):
            self.send_response(404)
            self.end_headers()
            return

        content_type, _ = mimetypes.guess_type(filepath)
        if not content_type:
            content_type = "application/octet-stream"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-cache")
        self._send_cors_origin_header()
        self.send_header("Content-Length", str(os.path.getsize(filepath)))
        self.end_headers()
        with open(filepath, "rb") as f:
            shutil.copyfileobj(f, self.wfile, 65536)

    def _resolve_output_filepath(self, filename: str) -> str | None:
        """Resolve a relative /output/ filename safely inside the configured output directory."""
        out_dir = get_output_dir()
        if not out_dir or not filename:
            return None
        clean = urllib.parse.unquote(str(filename)).split("?", 1)[0]
        if clean.startswith("/output/"):
            clean = clean[len("/output/"):]
        rel = clean.lstrip("/\\").replace("/", os.sep)
        filepath = os.path.normpath(os.path.join(out_dir, rel))
        if not _is_path_within(out_dir, filepath) or not os.path.isfile(filepath):
            return None
        return filepath

    def handle_civitai_preview(self, query: str):
        """Return parsed metadata and A1111 parameters preview immediately (computing uncached hashes in background)."""
        qp = urllib.parse.parse_qs(query or "")
        filename = (qp.get("filename") or [""])[0]
        filepath = self._resolve_output_filepath(filename)
        if not filepath:
            self.send_json({"error": "Bilddatei nicht im Output-Ordner gefunden."}, status=404)
            return
        try:
            info = build_civitai_parameters_text(filepath, compute_hashes=True, cached_hashes_only=True)
            info["filename"] = os.path.basename(filepath)
            if info.get("hash_pending"):
                threading.Thread(
                    target=lambda p=filepath: build_civitai_parameters_text(p, compute_hashes=True, cached_hashes_only=False),
                    daemon=True,
                ).start()
            self.send_json(info)
        except Exception as exc:
            self.send_json({"error": str(exc)}, status=500)

    def handle_civitai_hash_status(self, query: str):
        """Poll whether background AutoV2 hashes are cached and return updated parameters."""
        qp = urllib.parse.parse_qs(query or "")
        filename = (qp.get("filename") or [""])[0]
        filepath = self._resolve_output_filepath(filename)
        if not filepath:
            self.send_json({"error": "Bilddatei nicht im Output-Ordner gefunden."}, status=404)
            return
        try:
            info = build_civitai_parameters_text(filepath, compute_hashes=True, cached_hashes_only=True)
            info["ready"] = not bool(info.get("hash_pending"))
            with _CIVITAI_HASH_LOCK:
                info["computing"] = bool(_CIVITAI_HASH_INFLIGHT)
            self.send_json(info)
        except Exception as exc:
            self.send_json({"error": str(exc)}, status=500)

    def _pick_save_png_path(self, default_name: str, initial_dir: str = "") -> str:
        """Open a native Save As dialog for a PNG file (pywebview with tkinter fallback)."""
        global _LAST_CIVITAI_EXPORT_DIR
        start_dir = initial_dir or _LAST_CIVITAI_EXPORT_DIR or os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(start_dir):
            start_dir = os.path.expanduser("~")
        selected = ""
        try:
            import webview
            if webview.windows:
                dialog_type = getattr(getattr(webview, "FileDialog", None), "SAVE", None) or getattr(webview, "SAVE_DIALOG", 30)
                res = webview.windows[0].create_file_dialog(
                    dialog_type,
                    directory=start_dir,
                    save_filename=default_name,
                    file_types=("PNG-Bild (*.png)", "Alle Dateien (*.*)"),
                )
                if isinstance(res, (list, tuple)):
                    selected = str(res[0]) if res else ""
                elif res:
                    selected = str(res)
        except Exception:
            selected = ""

        if not selected:
            try:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                selected = filedialog.asksaveasfilename(
                    title="Civitai-PNG speichern",
                    initialdir=start_dir,
                    initialfile=default_name,
                    defaultextension=".png",
                    filetypes=[("PNG-Bild", "*.png"), ("Alle Dateien", "*.*")],
                ) or ""
                root.destroy()
            except Exception:
                selected = ""

        if selected:
            if not selected.lower().endswith(".png"):
                selected += ".png"
            _LAST_CIVITAI_EXPORT_DIR = os.path.dirname(os.path.abspath(selected))
        return selected

    def handle_civitai_export(self, post_body: bytes | None):
        """Export a PNG with embedded A1111 parameters (native Save As dialog or binary download)."""
        try:
            payload = json.loads(post_body.decode("utf-8")) if post_body else {}
        except Exception:
            self.send_json({"error": "Ungültiger JSON-Body."}, status=400)
            return

        filename = str(payload.get("filename", "") or "")
        filepath = self._resolve_output_filepath(filename)
        if not filepath:
            self.send_json({"error": "Bilddatei nicht im Output-Ordner gefunden."}, status=404)
            return

        keep_workflow = bool(payload.get("keep_workflow", True))
        custom_params = payload.get("parameters")
        save_mode = str(payload.get("save_mode", "") or "").strip().lower()
        try:
            if isinstance(custom_params, str) and custom_params.strip():
                params_txt = custom_params.strip()
            else:
                params_txt = build_civitai_parameters_text(filepath, compute_hashes=True).get("parameters", "")
            png_bytes = embed_civitai_parameters_in_png(filepath, params_txt, keep_workflow=keep_workflow)
        except Exception as exc:
            self.send_json({"error": str(exc)}, status=500)
            return

        stem = os.path.splitext(os.path.basename(filepath))[0]
        dl_name = f"{stem}_civitai.png"

        if save_mode == "dialog":
            save_path = self._pick_save_png_path(dl_name)
            if not save_path:
                self.send_json({"status": "cancelled"})
                return
            try:
                os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
                with open(save_path, "wb") as f:
                    f.write(png_bytes)
                abs_saved = os.path.abspath(save_path)
                _EXPORTED_CIVITAI_PATHS.add(abs_saved)
                self.send_json({
                    "status": "saved",
                    "path": abs_saved,
                    "filename": os.path.basename(abs_saved),
                })
            except Exception as exc:
                self.send_json({"error": str(exc)}, status=500)
            return

        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Disposition", f'attachment; filename="{dl_name}"')
        self.send_header("Cache-Control", "no-store")
        self._send_cors_origin_header()
        self.send_header("Content-Length", str(len(png_bytes)))
        self.end_headers()
        self.wfile.write(png_bytes)

    def handle_civitai_open_file(self, post_body: bytes | None):
        """Open or reveal a previously exported Civitai PNG file in the OS file manager."""
        try:
            payload = json.loads(post_body.decode("utf-8")) if post_body else {}
        except Exception:
            self.send_json({"error": "Ungültiger JSON-Body."}, status=400)
            return
        raw_path = str(payload.get("path", "") or "").strip()
        action = str(payload.get("action", "reveal") or "reveal").strip().lower()
        abs_path = os.path.abspath(raw_path) if raw_path else ""
        if not abs_path or abs_path not in _EXPORTED_CIVITAI_PATHS or not os.path.isfile(abs_path):
            self.send_json({"error": "Exportierte Datei nicht gefunden."}, status=404)
            return
        try:
            if sys.platform == "win32":
                if action == "open":
                    os.startfile(abs_path)
                else:
                    subprocess.Popen(["explorer", "/select,", abs_path])
            else:
                target = abs_path if action == "open" else os.path.dirname(abs_path)
                subprocess.Popen(["xdg-open", target])
            self.send_json({"status": "ok"})
        except Exception as exc:
            self.send_json({"error": str(exc)}, status=500)

    def handle_history(self):
        """Scans OUTPUT_DIR recursively for recently generated PNG, JPG, and WEBP files with prompt metadata."""
        out_dir = get_output_dir()
        files = scan_output_images(out_dir)
        top_files = []
        for mtime, rel_path, fullpath in files[:50]:
            meta = extract_image_metadata(fullpath)
            top_files.append({
                "filename": rel_path,
                "url": f"/output/{urllib.parse.quote(rel_path, safe='/')}?t={int(mtime * 1000)}",
                "mtime": mtime,
                "prompt": meta.get("positive_prompt", ""),
                "additional_prompt": meta.get("additional_prompt", ""),
                "neg_prompt": meta.get("negative_prompt", ""),
                "seed": meta.get("seed"),
                "model": meta.get("model", ""),
            })
        self.send_json({"files": top_files, "output_dir": out_dir})

    def _get_image_edit_gallery_dir(self) -> tuple[str, bool]:
        """Returns (directory_path, is_dedicated_dir) for Image Edit outputs."""
        cfg_data = load_config()
        ie_out_dir = str(cfg_data.get("image_edit_output_dir") or "").strip()
        if ie_out_dir:
            return ie_out_dir, True
        return get_output_dir(), False

    def _extract_ie_params(self, fullpath: str, rel_path: str = "") -> dict:
        """Extracts Image Edit parameters (studio_image_edit chunk or ComfyUI prompt fallback)."""
        try:
            from PIL import Image
            with Image.open(fullpath) as im:
                info = im.info or {}
                raw_ie = info.get("studio_image_edit")
                if raw_ie:
                    data = json.loads(raw_ie)
                    if isinstance(data, dict):
                        return data
                raw_prompt = info.get("prompt")
                if raw_prompt:
                    pr = json.loads(raw_prompt)
                    if isinstance(pr, dict):
                        out: dict = {}
                        load_nodes = []
                        for nid, node in pr.items():
                            if not isinstance(node, dict):
                                continue
                            ct = node.get("class_type", "")
                            inp = node.get("inputs") or {}
                            if ct == "LoadImage" and inp.get("image"):
                                try:
                                    sort_k = int(nid)
                                except Exception:
                                    sort_k = 999
                                load_nodes.append((sort_k, str(inp["image"])))
                            elif ct == "KSampler":
                                if inp.get("steps") is not None:
                                    out["steps"] = inp["steps"]
                                if inp.get("cfg") is not None:
                                    out["cfg"] = inp["cfg"]
                                if inp.get("seed") is not None:
                                    out["seed"] = inp["seed"]
                            elif ct == "TextEncodeQwenImageEditPlus":
                                txt = str(inp.get("prompt") or "").strip()
                                if nid == "10" or (out.get("prompt") and txt != out.get("prompt")):
                                    out["negative_prompt"] = txt
                                elif txt and not out.get("prompt"):
                                    out["prompt"] = txt
                        if load_nodes:
                            load_nodes.sort(key=lambda x: x[0])
                            out["input_images"] = [img_name for _, img_name in load_nodes[:4]]
                        base = os.path.basename(rel_path or fullpath)
                        if "2_1_turbo" in base:
                            out["version"] = "2.1-turbo"
                        elif "2_1" in base or "2.1" in base:
                            out["version"] = "2.1"
                        elif "2509" in base:
                            out["version"] = "2509"
                        elif "2511" in base:
                            out["version"] = "2511"
                        if out:
                            return out
        except Exception:
            pass
        return {}

    def handle_image_edit_history(self):
        """Scans Image Edit output directory (or shared output dir filtered to Image Edit files)."""
        target_dir, is_dedicated = self._get_image_edit_gallery_dir()
        files = scan_output_images(target_dir) if target_dir and os.path.isdir(target_dir) else []
        if not is_dedicated:
            files = [
                (mtime, rel_path, fullpath)
                for (mtime, rel_path, fullpath) in files
                if os.path.basename(rel_path).startswith(("Qwen_Edit_", "ImageEdit_", "qwen_edit_"))
            ]
        url_prefix = "/image-edit-output/" if is_dedicated else "/output/"
        top_files = []
        for mtime, rel_path, fullpath in files[:50]:
            meta = extract_image_metadata(fullpath)
            ie_params = self._extract_ie_params(fullpath, rel_path)
            top_files.append({
                "filename": rel_path,
                "url": f"{url_prefix}{urllib.parse.quote(rel_path, safe='/')}?t={int(mtime * 1000)}",
                "mtime": mtime,
                "prompt": ie_params.get("prompt") or meta.get("positive_prompt", ""),
                "neg_prompt": ie_params.get("negative_prompt") or meta.get("negative_prompt", ""),
                "seed": ie_params.get("seed") if ie_params.get("seed") is not None else meta.get("seed"),
                "model": meta.get("model", ""),
                "ie_params": ie_params,
            })
        self.send_json({"files": top_files, "output_dir": target_dir, "dedicated_dir": is_dedicated})

    def handle_image_edit_output_file(self, rel_path_raw: str):
        """Serves an image file from the dedicated image_edit_output_dir."""
        target_dir, is_dedicated = self._get_image_edit_gallery_dir()
        if not is_dedicated or not target_dir or not os.path.isdir(target_dir):
            self.send_error(404, "Image Edit output directory not configured")
            return
        rel_path = urllib.parse.unquote(rel_path_raw.split("?", 1)[0]).lstrip("/\\")
        base_real = os.path.realpath(target_dir)
        full_real = os.path.realpath(os.path.join(base_real, rel_path))
        if not (full_real == base_real or full_real.startswith(base_real + os.sep)):
            self.send_error(403, "Forbidden")
            return
        if not os.path.isfile(full_real):
            self.send_error(404, "File not found")
            return
        import mimetypes
        ctype, _ = mimetypes.guess_type(full_real)
        try:
            with open(full_real, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(data)
        except Exception as exc:
            self.send_error(500, str(exc))

    def handle_image_edit_delete_image(self, post_body: bytes):
        """Deletes an Image Edit output image from disk."""
        try:
            payload = json.loads(post_body.decode("utf-8")) if post_body else {}
        except Exception:
            self.send_json({"error": "Invalid JSON"}, status=400)
            return
        filename = str(payload.get("filename") or "").strip().lstrip("/\\")
        if not filename:
            self.send_json({"error": "Missing filename"}, status=400)
            return
        target_dir, _ = self._get_image_edit_gallery_dir()
        if not target_dir or not os.path.isdir(target_dir):
            self.send_json({"error": "Output directory not found"}, status=404)
            return
        base_real = os.path.realpath(target_dir)
        full_real = os.path.realpath(os.path.join(base_real, filename))
        if not (full_real == base_real or full_real.startswith(base_real + os.sep)):
            self.send_json({"error": "Forbidden"}, status=403)
            return
        if not os.path.isfile(full_real):
            self.send_json({"error": "File not found"}, status=404)
            return
        try:
            os.remove(full_real)
            self.send_json({"ok": True})
        except Exception as exc:
            self.send_json({"error": str(exc)}, status=500)

    def handle_image_edit_open_folder(self):
        """Opens the Image Edit output folder in Windows Explorer."""
        target_dir, _ = self._get_image_edit_gallery_dir()
        if not target_dir or not os.path.isdir(target_dir):
            self.send_json({"error": "Output directory not found"}, status=404)
            return
        try:
            os.startfile(target_dir)
            self.send_json({"ok": True})
        except Exception as exc:
            self.send_json({"error": str(exc)}, status=500)

    def forward_to_comfy(self, method: str, target_path: str, query: str, body: bytes | None):
        """Forwards request to ComfyUI without Origin header to prevent ComfyUI 403 Forbidden."""
        try:
            comfy_base = _validate_http_url(COMFY_URL, "comfy_url")
            if not comfy_base:
                raise ValueError("ComfyUI-URL ist nicht konfiguriert.")
        except ValueError as exc:
            self.send_json({"error": str(exc)}, status=400)
            return

        clean_target = target_path.lstrip("/")
        first_seg = clean_target.split("/", 1)[0]
        if clean_target.startswith("/") or "://" in clean_target or "@" in first_seg:
            self.send_json({"error": "Ungültiger Proxy-Zielpfad."}, status=400)
            return

        if (
            clean_target == "view"
            or clean_target.startswith("ta_model_presets/")
            or clean_target.startswith("ta_sampler_presets/")
        ):
            clean_target = f"api/{clean_target}"

        target_url = f"{comfy_base.rstrip('/')}/{clean_target}"
        if query:
            target_url += f"?{query}"

        comfy_netloc = urllib.parse.urlparse(comfy_base).netloc
        headers = {
            "User-Agent": "tA-StudioCockpit",
            "Host": comfy_netloc,
        }
        content_type = self.headers.get("Content-Type")
        if content_type:
            headers["Content-Type"] = content_type

        try:
            req = urllib.request.Request(target_url, data=body, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                self.send_response(resp.status)
                for header, val in resp.getheaders():
                    if header.lower() not in ("server", "date", "transfer-encoding", "content-length"):
                        self.send_header(header, val)
                self._send_cors_origin_header()
                data = resp.read()
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as err:
            self.send_response(err.code)
            self.send_header("Content-Type", "application/json")
            self._send_cors_origin_header()
            self.end_headers()
            self.wfile.write(err.read())
        except Exception as e:
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self._send_cors_origin_header()
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))

    def handle_status(self):
        online = False
        busy = False
        gpu_info = "RTX 3090"
        vram_free = "21.4"
        comfyui_version = ""

        parsed_comfy = urllib.parse.urlparse(COMFY_URL)
        comfy_host = parsed_comfy.hostname or "127.0.0.1"
        comfy_port = parsed_comfy.port or (443 if parsed_comfy.scheme == "https" else 80)

        try:
            req = urllib.request.Request(
                f"{COMFY_URL}/api/system_stats",
                headers={"User-Agent": "tA-StudioCockpit", "Host": parsed_comfy.netloc}
            )
            with urllib.request.urlopen(req, timeout=6.0) as resp:
                if resp.status == 200:
                    online = True
                    data = json.loads(resp.read().decode("utf-8"))
                    devices = data.get("devices", [])
                    if devices:
                        gpu = devices[0]
                        gpu_info = gpu.get("name", "NVIDIA GPU")
                        vram_free = f"{gpu.get('vram_free', 0) / (1024**3):.1f}"
                    sys_info = data.get("system", {})
                    if isinstance(sys_info, dict):
                        comfyui_version = str(sys_info.get("comfyui_version") or "").strip()
        except Exception as exc:
            # ComfyUI's event loop can stall >6s during heavy CUDA steps, model loads,
            # or interrupt/cleanup. Verify whether the TCP port is still accepting
            # connections before declaring ComfyUI offline.
            is_timeout = isinstance(exc, (TimeoutError, socket.timeout)) or (
                isinstance(exc, urllib.error.URLError)
                and isinstance(getattr(exc, "reason", None), (TimeoutError, socket.timeout))
            )
            if is_timeout:
                try:
                    with socket.create_connection((comfy_host, comfy_port), timeout=1.5):
                        online = True
                        busy = True
                except Exception:
                    online = False
            else:
                online = False

        resp_data = {
            "online": online,
            "busy": busy,
            "comfy_url": COMFY_URL,
            "output_dir": OUTPUT_DIR,
            "gpu": gpu_info,
            "vram_free": vram_free,
            "comfyui_version": comfyui_version,
        }
        self.send_json(resp_data)

    def handle_hw_monitor(self):
        self.send_json(_collect_hw_monitor())

    def handle_free_vram(self):
        ok = False
        error_msg = ""
        try:
            payload = json.dumps({"unload_models": True, "free_memory": True}).encode("utf-8")
            req = urllib.request.Request(
                f"{COMFY_URL}/api/free",
                data=payload,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "tA-StudioCockpit",
                    "Host": urllib.parse.urlparse(COMFY_URL).netloc,
                },
            )
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                ok = 200 <= resp.status < 300
        except Exception as e:
            error_msg = str(e)

        stats = _collect_hw_monitor()
        stats["free_vram_ok"] = ok
        if error_msg:
            stats["free_vram_error"] = error_msg
        self.send_json(stats)


_HW_LOCK = threading.Lock()
_CPU_PREV_TIMES = None
_NVSMI_CACHE = {"ts": 0.0, "data": None}


def _is_local_comfy_url(url: str) -> bool:
    try:
        host = (urllib.parse.urlparse(url).hostname or "").lower()
        return host in ("127.0.0.1", "localhost", "0.0.0.0", "::1")
    except Exception:
        return False


def _get_windows_ram():
    """Return (ram_total_bytes, ram_free_bytes) on Windows via GlobalMemoryStatusEx."""
    if sys.platform != "win32":
        return None, None
    try:
        class _MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = _MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return int(stat.ullTotalPhys), int(stat.ullAvailPhys)
    except Exception:
        pass
    return None, None


def _get_windows_cpu_percent():
    """Return system-wide CPU utilization percent on Windows via GetSystemTimes delta."""
    global _CPU_PREV_TIMES
    if sys.platform != "win32":
        return None
    try:
        class _FILETIME(ctypes.Structure):
            _fields_ = [("dwLowDateTime", ctypes.c_ulong), ("dwHighDateTime", ctypes.c_ulong)]

        def _ft_to_int(ft):
            return (ft.dwHighDateTime << 32) | ft.dwLowDateTime

        idle_ft, kernel_ft, user_ft = _FILETIME(), _FILETIME(), _FILETIME()
        if not ctypes.windll.kernel32.GetSystemTimes(
            ctypes.byref(idle_ft), ctypes.byref(kernel_ft), ctypes.byref(user_ft)
        ):
            return None

        cur = (_ft_to_int(idle_ft), _ft_to_int(kernel_ft), _ft_to_int(user_ft))
        with _HW_LOCK:
            prev = _CPU_PREV_TIMES
            _CPU_PREV_TIMES = cur

        if prev is None:
            return None

        d_idle = cur[0] - prev[0]
        d_total = (cur[1] - prev[1]) + (cur[2] - prev[2])
        if d_total <= 0:
            return None
        pct = max(0.0, min(100.0, (1.0 - (d_idle / d_total)) * 100.0))
        return round(pct, 1)
    except Exception:
        return None


def _parse_float_safe(val: str):
    try:
        s = val.strip()
        if not s or s.startswith("["):
            return None
        return float(s)
    except Exception:
        return None


def _get_nvidia_smi_stats():
    """Query local NVIDIA GPU telemetry via nvidia-smi with a short 1.5s cache."""
    now = time.monotonic()
    with _HW_LOCK:
        if _NVSMI_CACHE["data"] is not None and (now - _NVSMI_CACHE["ts"]) < 1.5:
            return _NVSMI_CACHE["data"]

    result = None
    try:
        proc = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu,power.draw,power.limit",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=2.0,
            creationflags=_NO_WINDOW_FLAGS,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            first_line = proc.stdout.strip().splitlines()[0]
            parts = [p.strip() for p in first_line.split(",")]
            if len(parts) >= 8:
                result = {
                    "name": parts[0],
                    "vram_total_mib": _parse_float_safe(parts[1]),
                    "vram_used_mib": _parse_float_safe(parts[2]),
                    "vram_free_mib": _parse_float_safe(parts[3]),
                    "gpu_util": _parse_float_safe(parts[4]),
                    "gpu_temp": _parse_float_safe(parts[5]),
                    "gpu_power_w": _parse_float_safe(parts[6]),
                    "gpu_power_limit_w": _parse_float_safe(parts[7]),
                }
    except Exception:
        result = None

    with _HW_LOCK:
        _NVSMI_CACHE["ts"] = time.monotonic()
        _NVSMI_CACHE["data"] = result
    return result


def _collect_hw_monitor() -> dict:
    """Collect combined ComfyUI /system_stats and local GPU/RAM/CPU telemetry."""
    is_local = _is_local_comfy_url(COMFY_URL)
    online = False
    gpu_raw_name = ""
    comfy_vram_total_b = None
    comfy_vram_free_b = None
    comfy_ram_total_b = None
    comfy_ram_free_b = None

    try:
        req = urllib.request.Request(
            f"{COMFY_URL}/api/system_stats",
            headers={"User-Agent": "tA-StudioCockpit", "Host": urllib.parse.urlparse(COMFY_URL).netloc},
        )
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            if resp.status == 200:
                online = True
                data = json.loads(resp.read().decode("utf-8"))
                devices = data.get("devices", [])
                if devices:
                    gpu = devices[0]
                    gpu_raw_name = gpu.get("name", "") or ""
                    comfy_vram_total_b = gpu.get("vram_total")
                    comfy_vram_free_b = gpu.get("vram_free")
                sys_info = data.get("system", {})
                comfy_ram_total_b = sys_info.get("ram_total")
                comfy_ram_free_b = sys_info.get("ram_free")
    except Exception:
        online = False

    nvsmi = _get_nvidia_smi_stats() if is_local else None
    local_ram_total_b, local_ram_free_b = _get_windows_ram() if is_local else (None, None)
    cpu_util = _get_windows_cpu_percent() if is_local else None

    gib = 1024 ** 3
    mib_to_gib = 1024.0

    vram_total_gb = None
    vram_free_gb = None
    vram_used_gb = None
    if comfy_vram_total_b is not None and comfy_vram_free_b is not None:
        vram_total_gb = round(comfy_vram_total_b / gib, 2)
        vram_free_gb = round(comfy_vram_free_b / gib, 2)
        vram_used_gb = round(max(0.0, comfy_vram_total_b - comfy_vram_free_b) / gib, 2)
    elif nvsmi and nvsmi.get("vram_total_mib") is not None:
        vram_total_gb = round(nvsmi["vram_total_mib"] / mib_to_gib, 2)
        vram_used_gb = round((nvsmi.get("vram_used_mib") or 0.0) / mib_to_gib, 2)
        vram_free_gb = round((nvsmi.get("vram_free_mib") or 0.0) / mib_to_gib, 2)

    vram_pct = None
    if vram_total_gb and vram_total_gb > 0 and vram_used_gb is not None:
        vram_pct = round(min(100.0, (vram_used_gb / vram_total_gb) * 100.0), 1)

    ram_total_b = local_ram_total_b if local_ram_total_b is not None else comfy_ram_total_b
    ram_free_b = local_ram_free_b if local_ram_free_b is not None else comfy_ram_free_b
    ram_total_gb = round(ram_total_b / gib, 1) if ram_total_b else None
    ram_used_gb = round(max(0.0, ram_total_b - ram_free_b) / gib, 1) if (ram_total_b and ram_free_b is not None) else None
    ram_pct = round(min(100.0, (ram_used_gb / ram_total_gb) * 100.0), 1) if (ram_total_gb and ram_used_gb is not None) else None

    return {
        "online": online,
        "is_local": is_local,
        "gpu": gpu_raw_name or (nvsmi.get("name") if nvsmi else ""),
        "vram_total_gb": vram_total_gb,
        "vram_used_gb": vram_used_gb,
        "vram_free_gb": vram_free_gb,
        "vram_pct": vram_pct,
        "sys_vram_used_gb": round(nvsmi["vram_used_mib"] / mib_to_gib, 2) if (nvsmi and nvsmi.get("vram_used_mib") is not None) else None,
        "ram_total_gb": ram_total_gb,
        "ram_used_gb": ram_used_gb,
        "ram_pct": ram_pct,
        "gpu_util": nvsmi.get("gpu_util") if nvsmi else None,
        "gpu_temp": round(nvsmi["gpu_temp"], 0) if (nvsmi and nvsmi.get("gpu_temp") is not None) else None,
        "gpu_power_w": round(nvsmi["gpu_power_w"], 0) if (nvsmi and nvsmi.get("gpu_power_w") is not None) else None,
        "gpu_power_limit_w": round(nvsmi["gpu_power_limit_w"], 0) if (nvsmi and nvsmi.get("gpu_power_limit_w") is not None) else None,
        "cpu_util": cpu_util,
    }


def run_native_window(url: str, server: socketserver.TCPServer) -> bool:
    try:
        import webview
    except ImportError:
        return False

    try:
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True

        threading.Thread(target=server.serve_forever, daemon=True).start()

        icon_path = os.path.join(BUNDLE_DIR, "app.ico")
        storage_dir = os.path.join(DATA_ROOT, "data", "webview")
        os.makedirs(storage_dir, exist_ok=True)

        cfg = load_config()
        win_cfg = cfg.get("window") if isinstance(cfg.get("window"), dict) else {}
        try:
            win_w = max(1020, int(win_cfg.get("width", 1400)))
        except (TypeError, ValueError):
            win_w = 1400
        try:
            win_h = max(700, int(win_cfg.get("height", 940)))
        except (TypeError, ValueError):
            win_h = 940

        create_kwargs = {
            "width": win_w,
            "height": win_h,
            "min_size": (1020, 700),
            "background_color": "#0f1117",
            "text_select": True,
        }
        win_x = win_cfg.get("x")
        win_y = win_cfg.get("y")
        if isinstance(win_x, int) and isinstance(win_y, int) and win_x >= -200 and win_y >= -50:
            create_kwargs["x"] = win_x
            create_kwargs["y"] = win_y

        window = webview.create_window(
            "thomo.ART StudioCockpit",
            url,
            **create_kwargs,
        )
        try:
            _init_theme = str((load_config().get("ui_state") or {}).get("themeBase") or "obsidian")
            window.events.shown += lambda: _apply_windows_titlebar_theme(_init_theme)
        except Exception:
            pass

        win_state = {"width": win_w, "height": win_h}
        if "x" in create_kwargs and "y" in create_kwargs:
            win_state["x"] = create_kwargs["x"]
            win_state["y"] = create_kwargs["y"]
        save_timer_lock = threading.Lock()
        save_timer: list[threading.Timer | None] = [None]

        def _persist_window_state():
            try:
                save_config({"window": dict(win_state)})
            except Exception:
                pass

        def _schedule_save():
            with save_timer_lock:
                if save_timer[0] is not None:
                    save_timer[0].cancel()
                t = threading.Timer(0.6, _persist_window_state)
                t.daemon = True
                save_timer[0] = t
                t.start()

        def on_resized(w, h):
            if isinstance(w, int) and isinstance(h, int) and w >= 1020 and h >= 700:
                win_state["width"] = w
                win_state["height"] = h
                _schedule_save()

        def on_moved(x, y):
            if isinstance(x, int) and isinstance(y, int) and x >= -200 and y >= -50:
                win_state["x"] = x
                win_state["y"] = y
                _schedule_save()

        def on_closing():
            if not getattr(window, "_studio_force_exit", False):
                try:
                    cfg_close = load_config()
                    if cfg_close.get("confirm_close", True):
                        def _open_close_modal():
                            try:
                                window.evaluate_js("window.__requestCloseConfirm && window.__requestCloseConfirm()")
                            except Exception:
                                pass
                        threading.Timer(0.01, _open_close_modal).start()
                        return False
                except Exception:
                    pass
            with save_timer_lock:
                if save_timer[0] is not None:
                    save_timer[0].cancel()
                    save_timer[0] = None
            try:
                if isinstance(window.width, int) and isinstance(window.height, int) and window.width >= 1020 and window.height >= 700:
                    win_state["width"] = window.width
                    win_state["height"] = window.height
                if isinstance(window.x, int) and isinstance(window.y, int) and window.x >= -200 and window.y >= -50:
                    win_state["x"] = window.x
                    win_state["y"] = window.y
            except Exception:
                pass
            _persist_window_state()

        window.events.resized += on_resized
        window.events.moved += on_moved
        window.events.closing += on_closing

        def _on_gif_hotkey():
            try:
                window.evaluate_js("window.openDiscordGifFromHotkey && window.openDiscordGifFromHotkey()")
            except Exception:
                pass

        discord_gif.start_hotkey_listener(_on_gif_hotkey)

        webview.start(
            icon=icon_path if os.path.isfile(icon_path) else None,
            private_mode=False,
            storage_path=storage_dir,
        )
        server.shutdown()
        server.server_close()
        return True
    except Exception as exc:
        print("[pywebview] Hinweis: Desktop-Fenster konnte nicht gestartet werden, wechsle zu Browser:", exc)
        return False


_SINGLE_INSTANCE_MUTEX = None
_SINGLE_INSTANCE_LOCK_FILE = None


def _acquire_single_instance_lock() -> bool:
    """Acquire an OS-level single-instance lock so only one StudioCockpit process can run."""
    global _SINGLE_INSTANCE_MUTEX, _SINGLE_INSTANCE_LOCK_FILE
    if sys.platform == "win32":
        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            handle = kernel32.CreateMutexW(None, False, "Local\\tA-Studio-Cockpit-SingleInstance")
            err = ctypes.get_last_error()
            if not handle:
                return True
            if err == 183:  # ERROR_ALREADY_EXISTS
                kernel32.CloseHandle(handle)
                return False
            _SINGLE_INSTANCE_MUTEX = handle
            return True
        except Exception:
            return True
    try:
        import fcntl
        import tempfile

        lock_path = os.path.join(tempfile.gettempdir(), "tA-Studio-Cockpit.lock")
        fp = open(lock_path, "a+")
        fcntl.flock(fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        _SINGLE_INSTANCE_LOCK_FILE = fp
        return True
    except (BlockingIOError, OSError):
        return False
    except Exception:
        return True


def main():
    global PORT, BIND_HOST
    parser = argparse.ArgumentParser(description="thomo.ART StudioCockpit")
    parser.add_argument("--browser", action="store_true", help="Im Browser öffnen statt pywebview Desktop-Fenster")
    parser.add_argument("--port", type=int, default=PORT, help=f"HTTP-Port (Standard: {PORT})")
    parser.add_argument("--host", default=BIND_HOST, help=f"Bind-Adresse (Standard: {BIND_HOST})")
    args = parser.parse_args()

    if not _acquire_single_instance_lock():
        msg = (
            "thomo.ART StudioCockpit läuft bereits.\n"
            "Es kann nur eine Instanz gleichzeitig gestartet werden."
        )
        print(f"[FEHLER] {msg}")
        if sys.platform == "win32" and getattr(sys, "frozen", False):
            try:
                ctypes.windll.user32.MessageBoxW(
                    0, msg, "thomo.ART StudioCockpit", 0x30
                )
            except Exception:
                pass
        sys.exit(1)

    PORT = args.port
    BIND_HOST = args.host

    load_config()
    discord_gif.init_module(DATA_ROOT, BUNDLE_DIR, load_config)
    video_maker.init_module(
        DATA_ROOT,
        BUNDLE_DIR,
        load_config,
        get_video_output_dir,
        lambda field: get_cloud_api_keys().get("GEMINI_API_KEY", "") if field == "gemini_api_key" else "",
    )
    gallery_indexer.init_module(DATA_ROOT, get_output_dir, extract_image_metadata, load_config)
    music_maker.init_module(DATA_ROOT, BUNDLE_DIR, load_config)
    prompt_library.init_module(DATA_ROOT, BUNDLE_DIR, load_config, get_cloud_api_keys)
    style_library.init_module(DATA_ROOT, BUNDLE_DIR, prompt_library.call_configured_llm)
    image_edit_presets.init_module(DATA_ROOT)

    socketserver.TCPServer.allow_reuse_address = sys.platform != "win32"
    try:
        httpd = http.server.ThreadingHTTPServer((BIND_HOST, PORT), StudioHandler)
    except OSError as exc:
        msg = (
            f"Port {PORT} ist bereits belegt ({exc}).\n"
            "Möglicherweise läuft thomo.ART StudioCockpit bereits."
        )
        print(f"[FEHLER] {msg}")
        if sys.platform == "win32" and getattr(sys, "frozen", False):
            try:
                ctypes.windll.user32.MessageBoxW(
                    0, msg, "thomo.ART StudioCockpit", 0x10
                )
            except Exception:
                pass
        sys.exit(1)

    def _request_app_exit():
        try:
            if "webview" in sys.modules:
                import webview
                if webview.windows:
                    setattr(webview.windows[0], "_studio_force_exit", True)
                    webview.windows[0].destroy()
                    time.sleep(0.15)
        except Exception:
            pass
        try:
            threading.Thread(target=httpd.shutdown, daemon=True).start()
            time.sleep(0.15)
        except Exception:
            pass
        os._exit(0)

    httpd._confirm_close_cb = _request_app_exit
    updater.init_module(APP_VERSION, DATA_ROOT, _request_app_exit)

    display_host = "127.0.0.1" if BIND_HOST in ("", "0.0.0.0", "::") else BIND_HOST
    url = f"http://{display_host}:{PORT}"

    print("=" * 60)
    print(f"  thomo.ART StudioCockpit läuft unter: {url}")
    print(f"  Verbindungsziel ComfyUI:             {COMFY_URL}")
    print(f"  Ausgabeordner:                       {OUTPUT_DIR}")
    print("=" * 60)

    if not args.browser:
        success = run_native_window(url, httpd)
        if success:
            return

    # Fallback to browser
    webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer beendet.")


# ==============================================================================
# HuggingFace Model Downloader (/api/models/catalog, /download, /status, /cancel)
# ==============================================================================
MODEL_DOWNLOAD_CATALOG = [
    {
        "id": "flux_dev",
        "name": "FLUX.1 Dev",
        "desc": "High-detail 12B base model (Gated: HF Token erforderlich)",
        "gated": True,
        "items": [
            {
                "role": "model",
                "label": "FLUX.1 Dev (bf16)",
                "repo": "black-forest-labs/FLUX.1-dev",
                "file": "flux1-dev.safetensors",
                "aliases": [
                    "flux1-dev-fp8.safetensors",
                    "flux1-dev_fp8.safetensors",
                    "flux1-dev-fp8_e4m3fn.safetensors",
                    "flux1-dev-Q8_0.gguf",
                ],
                "subdir": "diffusion_models",
                "size": "23.8 GB",
            },
            {
                "role": "text_encoder",
                "label": "T5-XXL (fp16) + CLIP-L",
                "repo": "comfyanonymous/flux_text_encoders",
                "file": "t5xxl_fp16.safetensors",
                "aliases": ["t5xxl_fp8_e4m3fn.safetensors", "t5xxl_fp8_e4m3fn_scaled.safetensors"],
                "subdir": "text_encoders",
                "size": "9.8 GB",
            },
            {"role": "text_encoder", "label": "CLIP-L", "repo": "comfyanonymous/flux_text_encoders", "file": "clip_l.safetensors", "subdir": "text_encoders", "size": "246 MB"},
            {
                "role": "vae",
                "label": "FLUX VAE (ae.safetensors)",
                "repo": "black-forest-labs/FLUX.1-dev",
                "file": "ae.safetensors",
                "aliases": ["FLUX_VAE.safetensors", "flux_vae.safetensors", "flux-vae.safetensors"],
                "subdir": "vae",
                "size": "335 MB",
            },
        ],
    },
    {
        "id": "flux_schnell",
        "name": "FLUX.1 Schnell",
        "desc": "Fast 4-Step FLUX model (Apache 2.0, kein Token nötig)",
        "gated": False,
        "items": [
            {
                "role": "model",
                "label": "FLUX.1 Schnell (bf16)",
                "repo": "black-forest-labs/FLUX.1-schnell",
                "file": "flux1-schnell.safetensors",
                "aliases": ["flux1-schnell-fp8.safetensors", "flux1-schnell_fp8.safetensors"],
                "subdir": "diffusion_models",
                "size": "23.8 GB",
            },
            {
                "role": "text_encoder",
                "label": "T5-XXL (fp8_e4m3fn)",
                "repo": "comfyanonymous/flux_text_encoders",
                "file": "t5xxl_fp8_e4m3fn.safetensors",
                "aliases": ["t5xxl_fp16.safetensors", "t5xxl_fp8_e4m3fn_scaled.safetensors"],
                "subdir": "text_encoders",
                "size": "4.9 GB",
            },
            {"role": "text_encoder", "label": "CLIP-L", "repo": "comfyanonymous/flux_text_encoders", "file": "clip_l.safetensors", "subdir": "text_encoders", "size": "246 MB"},
            {
                "role": "vae",
                "label": "FLUX VAE (ae.safetensors)",
                "repo": "black-forest-labs/FLUX.1-schnell",
                "file": "ae.safetensors",
                "aliases": ["FLUX_VAE.safetensors", "flux_vae.safetensors", "flux-vae.safetensors"],
                "subdir": "vae",
                "size": "335 MB",
            },
        ],
    },
    {
        "id": "z_image_turbo",
        "name": "Z-Image Turbo",
        "desc": "Schnelles 8-Step Photorealismus & Anime Modell",
        "gated": False,
        "items": [
            {"role": "model", "label": "Z-Image Turbo (bf16)", "repo": "Comfy-Org/z_image_turbo", "file": "split_files/diffusion_models/z_image_turbo_bf16.safetensors", "subdir": "diffusion_models", "size": "12.3 GB"},
            {"role": "text_encoder", "label": "Qwen 3 4B Textencoder", "repo": "Comfy-Org/z_image_turbo", "file": "split_files/text_encoders/qwen_3_4b.safetensors", "aliases": ["qwen_3_4b_bf16.safetensors"], "subdir": "text_encoders", "size": "8.0 GB"},
            {"role": "vae", "label": "AE / Z-Image VAE", "repo": "Comfy-Org/z_image_turbo", "file": "split_files/vae/ae.safetensors", "aliases": ["zImage_vae.safetensors", "zimage_vae.safetensors"], "subdir": "vae", "size": "335 MB"},
        ],
    },
    {
        "id": "krea2",
        "name": "Krea 2 (Turbo & Raw)",
        "desc": "Krea 2 Diffusion Model (Comfy-Org/Krea-2)",
        "gated": False,
        "items": [
            {"role": "model", "label": "Krea 2 Turbo (bf16)", "repo": "Comfy-Org/Krea-2", "file": "diffusion_models/krea2_turbo_bf16.safetensors", "aliases": ["sickOllie_krea2_full_bf16.safetensors", "krea2_turbo_int8_convrot.safetensors"], "subdir": "diffusion_models", "size": ""},
            {"role": "model", "label": "Krea 2 Turbo (fp8_scaled)", "repo": "Comfy-Org/Krea-2", "file": "diffusion_models/krea2_turbo_fp8_scaled.safetensors", "subdir": "diffusion_models", "size": ""},
            {"role": "text_encoder", "label": "Qwen3-VL 4B (bf16 / fp8)", "repo": "Comfy-Org/Krea-2", "file": "text_encoders/qwen3vl_4b_bf16.safetensors", "aliases": ["qwen3vl_4b_fp8_scaled.safetensors", "qwen3vl_4b_int8_convrot.safetensors"], "subdir": "text_encoders", "size": ""},
            {"role": "vae", "label": "Qwen Image VAE", "repo": "Comfy-Org/Krea-2", "file": "vae/qwen_image_vae.safetensors", "subdir": "vae", "size": ""},
        ],
    },
    {
        "id": "qwen_image_21",
        "name": "Qwen-Image 2.1 (Turbo & Base)",
        "desc": "Qwen-Image 2.1 (Comfy-Org/Qwen-Image-2.1)",
        "gated": False,
        "items": [
            {
                "role": "model",
                "label": "Qwen-Image 2.1 Turbo (bf16)",
                "repo": "Comfy-Org/Qwen-Image-2.1",
                "file": "diffusion_models/qwen_image_2.1_turbo_bf16.safetensors",
                "aliases": [
                    "qwen_image_2.1_turbo_int8_convrot.safetensors",
                    "qwen_image_2.1_turbo_fp8_scaled.safetensors",
                    "qwen_image_2.1_turbo_w4a8_gptq.safetensors",
                ],
                "subdir": "diffusion_models",
                "size": "",
            },
            {
                "role": "model",
                "label": "Qwen-Image 2.1 Base (bf16)",
                "repo": "Comfy-Org/Qwen-Image-2.1",
                "file": "diffusion_models/qwen_image_2.1_bf16.safetensors",
                "aliases": [
                    "qwen_image_2.1_int8_convrot.safetensors",
                    "qwen_image_2.1_fp8_scaled.safetensors",
                    "qwen_image_2.1_w4a8_gptq.safetensors",
                ],
                "subdir": "diffusion_models",
                "size": "",
            },
            {
                "role": "text_encoder",
                "label": "Qwen3-VL 8B (bf16)",
                "repo": "Comfy-Org/Qwen-Image-2.1",
                "file": "text_encoders/qwen3vl_8b_bf16.safetensors",
                "aliases": [
                    "qwen3vl_8b_int8_convrot.safetensors",
                    "qwen3vl_8b_fp8_scaled.safetensors",
                    "qwen3vl_8b_w4a8_gptq.safetensors",
                ],
                "subdir": "text_encoders",
                "size": "",
            },
            {"role": "vae", "label": "Qwen-Image 2.1 VAE (bf16)", "repo": "Comfy-Org/Qwen-Image-2.1", "file": "vae/qwen_image_2.1_vae_bf16.safetensors", "subdir": "vae", "size": ""},
        ],
    },
    {
        "id": "wan21_t2v",
        "name": "Wan 2.1 (14B / 1.3B)",
        "desc": "Video & Image Generation (Wan 2.1)",
        "gated": False,
        "items": [
            {"role": "model", "label": "Wan 2.1 T2V 1.3B (bf16)", "repo": "Comfy-Org/Wan_2.1_ComfyUI_repackaged", "file": "split_files/diffusion_models/wan2.1_t2v_1.3B_bf16.safetensors", "subdir": "diffusion_models", "size": "2.8 GB"},
            {"role": "text_encoder", "label": "UMT5-XXL (fp8_e4m3fn)", "repo": "Comfy-Org/Wan_2.1_ComfyUI_repackaged", "file": "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors", "subdir": "text_encoders", "size": "6.7 GB"},
            {"role": "vae", "label": "Wan 2.1 VAE", "repo": "Comfy-Org/Wan_2.1_ComfyUI_repackaged", "file": "split_files/vae/wan_2.1_vae.safetensors", "subdir": "vae", "size": "254 MB"},
        ],
    },
    {
        "id": "moss_image",
        "name": "MOSS-Image (Base & SFT)",
        "desc": "MOSS-Image Diffusion Model (Comfy-Org/MOSS-Image)",
        "gated": False,
        "items": [
            {"role": "model", "label": "MOSS-Image Base (bf16)", "repo": "Comfy-Org/MOSS-Image", "file": "diffusion_models/moss_image_base_bf16.safetensors", "subdir": "diffusion_models", "size": ""},
            {"role": "model", "label": "MOSS-Image SFT (bf16)", "repo": "Comfy-Org/MOSS-Image", "file": "diffusion_models/moss_image_sft_bf16.safetensors", "subdir": "diffusion_models", "size": ""},
            {"role": "text_encoder", "label": "Qwen 3.5 9B (bf16)", "repo": "Comfy-Org/MOSS-Image", "file": "text_encoders/qwen3.5_9b_bf16.safetensors", "aliases": ["qwen3.5_9b_moss_image_sft_w4a8_gptq.safetensors", "qwen3.5_9b_moss_image_sft_bf16.safetensors", "qwen3.5_9b_int8_convrot.safetensors", "qwen3.5_9b_w4a8_gptq.safetensors", "qwen3.5_9b_fp8_scaled.safetensors", "qwen_3.5_9b.safetensors"], "subdir": "text_encoders", "size": ""},
            {"role": "vae", "label": "FLUX2 VAE", "repo": "Comfy-Org/MOSS-Image", "file": "vae/flux2-vae.safetensors", "subdir": "vae", "size": ""},
        ],
    },
    {
        "id": "ideogram_46",
        "name": "Ideogram 4.6 dev",
        "desc": "Ideogram 4.6 dev (Gated: HF Token erforderlich)",
        "gated": True,
        "items": [
            {
                "role": "model",
                "label": "Ideogram 4.6 dev (bf16)",
                "repo": "ideogram-ai/Ideogram-4.6-dev-Comfy",
                "file": "diffusion_models/ideogram_4.6_bf16.safetensors",
                "aliases": [
                    "ideogram_4.6_int8_convrot.safetensors",
                    "ideogram_4.6_fp8_scaled.safetensors",
                    "ideogram_4.6_w4a8_gptq.safetensors",
                ],
                "subdir": "diffusion_models",
                "size": "18.6 GB",
            },
            {
                "role": "text_encoder",
                "label": "Qwen3-VL 8B (bf16)",
                "repo": "Comfy-Org/Qwen-Image-2.1",
                "file": "text_encoders/qwen3vl_8b_bf16.safetensors",
                "aliases": [
                    "qwen3vl_8b_int8_convrot.safetensors",
                    "qwen3vl_8b_fp8_scaled.safetensors",
                    "qwen3vl_8b_w4a8_gptq.safetensors",
                ],
                "subdir": "text_encoders",
                "size": "",
            },
            {"role": "vae", "label": "FLUX2 VAE", "repo": "Comfy-Org/MOSS-Image", "file": "vae/flux2-vae.safetensors", "subdir": "vae", "size": ""},
        ],
    },
    {
        "id": "ace_music_flash",
        "category": "music",
        "name": "ACE Music V1 Flash",
        "desc": "Schnelles Text-to-Music-Modell (Vocals & Instrumental, ComfyUI Checkpoint)",
        "gated": False,
        "items": [
            {
                "role": "model",
                "label": "ACE Music V1 Flash (bf16)",
                "repo": "Hippotes/ACE-Music-V1-Flash-ComfyUI",
                "file": "ace_music_v1_flash_bf16.safetensors",
                "subdir": "checkpoints",
                "size": "10.6 GB",
            },
        ],
    },
    {
        "id": "yue2_music",
        "category": "music",
        "name": "YuE2 3B (Plenio / MusicMaker)",
        "desc": "YuE2 Song-Checkpoint: bf16 (höchste Qualität, ab 24 GB VRAM) oder int8 (kompakt, 3.7 GB)",
        "gated": False,
        "items": [
            {
                "role": "model",
                "label": "YuE2 3B (bf16)",
                "repo": "Comfy-Org/YuE2",
                "file": "checkpoints/yue2_3b_bf16.safetensors",
                "subdir": "checkpoints",
                "size": "6.4 GB",
            },
            {
                "role": "model",
                "label": "YuE2 3B (int8 convrot)",
                "repo": "Comfy-Org/YuE2",
                "file": "checkpoints/yue2_3b_int8_convrot.safetensors",
                "subdir": "checkpoints",
                "size": "3.7 GB",
            },
        ],
    },
    {
        "id": "yue2_cover_models",
        "category": "music",
        "name": "YuE2 AI Cover (SheetSage2 & Instrumental LoRA)",
        "desc": "Zusatzmodelle für AI Cover (Melodie-Transkription & Instrumental-Cover-Adapter)",
        "gated": False,
        "items": [
            {
                "role": "audio_encoder",
                "label": "SheetSage2 (bf16)",
                "repo": "Comfy-Org/YuE2",
                "file": "audio_encoders/sheetsage2_bf16.safetensors",
                "subdir": "audio_encoders",
                "size": "1.2 GB",
            },
            {
                "role": "lora",
                "label": "YuE2 Instrumental Adapter LoRA",
                "repo": "Mothersuperior/YuE2-instrumental-cot-full-loras",
                "file": "ar_lora_inst_v3abc_comfyui.safetensors",
                "subdir": "loras",
                "size": "0.4 GB",
            },
        ],
    },
    {
        "id": "minimax_music_3",
        "category": "music",
        "name": "MiniMax Music 3 (Plenio 2.0 / MusicMaker)",
        "desc": "MiniMax Music 3 Modelle (DiT, pruned int8 Text-Encoder & Audio VAE)",
        "gated": False,
        "items": [
            {
                "role": "model",
                "label": "MiniMax Music 3 DiT (fp16)",
                "repo": "Comfy-Org/MiniMax-Music-3",
                "file": "diffusion_models/minimax_music3_dit_fp16.safetensors",
                "subdir": "diffusion_models",
                "size": "4.6 GB",
            },
            {
                "role": "text_encoder",
                "label": "MiniMax Music 3 Text Encoder (pruned int8)",
                "repo": "Comfy-Org/MiniMax-Music-3",
                "file": "text_encoders/minimax_music3_text_encoder_pruned_int8_convrot.safetensors",
                "subdir": "text_encoders",
                "size": "8.6 GB",
            },
            {
                "role": "vae",
                "label": "MiniMax Music 3 Audio VAE (DAV)",
                "repo": "Comfy-Org/MiniMax-Music-3",
                "file": "vae/minimax_music3_dav.safetensors",
                "subdir": "vae",
                "size": "0.2 GB",
            },
        ],
    },
]

_HF_DL_LOCK = threading.Lock()
_HF_DL_STATE = {
    "active": False,
    "cancel": False,
    "current_file": "",
    "queue_index": 0,
    "queue_total": 0,
    "percent": 0.0,
    "downloaded_mb": 0.0,
    "total_mb": 0.0,
    "speed_mb_s": 0.0,
    "error": "",
    "done": False,
}


def _get_models_base_dir():
    bases = _candidate_model_base_dirs()
    # Prefer a base directory that already contains ComfyUI model subfolders
    for b in bases:
        for sub in ("diffusion_models", "checkpoints", "text_encoders", "vae"):
            if os.path.isdir(os.path.join(b, sub)):
                return b
    if bases:
        return bases[0]
    return os.path.join(BASE_DIR, "models")


_GROUP_EXTRA_KEYWORDS = {
    "flux_dev": ("flux1-dev", "flux.1-dev", "flux_dev", "flux1_dev"),
    "flux_schnell": ("flux1-schnell", "flux.1-schnell", "flux_schnell"),
    "z_image_turbo": ("z_image", "z-image", "zimage"),
    "krea2": ("krea2", "krea_2", "krea-2"),
    "qwen_image_21": ("qwen_image_2.1", "qwen-image-2.1", "qwen_image_21"),
    "wan21_t2v": ("wan2.1", "wan_2.1", "wan-2.1"),
    "moss_image": ("moss",),
    "ideogram_46": ("ideogram",),
}


def _find_installed_model_file(subdir, fname, bases, aliases=None):
    sub_aliases = {
        "diffusion_models": ("diffusion_models", "unet", "checkpoints"),
        "text_encoders": ("text_encoders", "clip"),
        "vae": ("vae",),
    }.get(subdir, (subdir,))
    names_low = {fname.lower()} | {a.lower() for a in (aliases or [])}
    for b in bases:
        for s in sub_aliases:
            root = os.path.join(b, s)
            if not os.path.isdir(root):
                continue
            for dirpath, _, filenames in os.walk(root):
                for fn in filenames:
                    if fn.lower() in names_low:
                        p = os.path.join(dirpath, fn)
                        if os.path.getsize(p) > 1024:
                            rel = os.path.relpath(p, root).replace("\\", "/")
                            return rel
    return ""


def _is_model_file_installed(subdir, fname, bases, aliases=None):
    return bool(_find_installed_model_file(subdir, fname, bases, aliases))


def _scan_local_diffusion_models(bases):
    found = []
    seen = set()
    for b in bases:
        for s in ("diffusion_models", "unet", "checkpoints"):
            root = os.path.join(b, s)
            if not os.path.isdir(root):
                continue
            for dirpath, _, filenames in os.walk(root):
                for fn in filenames:
                    low = fn.lower()
                    if not (low.endswith(".safetensors") or low.endswith(".gguf")):
                        continue
                    p = os.path.join(dirpath, fn)
                    try:
                        if os.path.getsize(p) <= 1024:
                            continue
                    except OSError:
                        continue
                    rel = os.path.relpath(p, root).replace("\\", "/")
                    if rel.lower() not in seen:
                        seen.add(rel.lower())
                        found.append(rel)
    return found


def _handle_models_catalog(handler):
    bases = _candidate_model_base_dirs()
    base = _get_models_base_dir()
    if base not in bases:
        bases = [base] + bases
    local_diff_models = _scan_local_diffusion_models(bases)
    out = []
    for entry in MODEL_DOWNLOAD_CATALOG:
        items = []
        matched_low = set()
        for it in entry["items"]:
            fname = os.path.basename(it["file"])
            matched = _find_installed_model_file(it["subdir"], fname, bases, it.get("aliases"))
            if matched:
                matched_low.add(matched.lower())
                matched_low.add(os.path.basename(matched).lower())
            items.append({
                **it,
                "filename": fname,
                "installed": bool(matched),
                "matched_file": matched,
            })
        kws = _GROUP_EXTRA_KEYWORDS.get(entry.get("id"), ())
        extra_installed = []
        if kws:
            for rel in local_diff_models:
                rel_low = rel.lower()
                bn_low = os.path.basename(rel_low)
                if rel_low in matched_low or bn_low in matched_low:
                    continue
                if any(kw in rel_low for kw in kws):
                    extra_installed.append(rel)
        out.append({**entry, "items": items, "extra_installed": sorted(extra_installed)})
    handler.send_json({"models_dir": base, "catalog": out})


def _handle_models_download_status(handler):
    with _HF_DL_LOCK:
        handler.send_json(dict(_HF_DL_STATE))


def _handle_models_download_cancel(handler):
    with _HF_DL_LOCK:
        _HF_DL_STATE["cancel"] = True
    handler.send_json({"status": "cancelling"})


def _hf_download_worker(tasks, hf_token):
    base = _get_models_base_dir()
    total_tasks = len(tasks)
    try:
        for idx, it in enumerate(tasks, start=1):
            with _HF_DL_LOCK:
                if _HF_DL_STATE["cancel"]:
                    _HF_DL_STATE["error"] = "Abgebrochen"
                    break
                _HF_DL_STATE["queue_index"] = idx
                _HF_DL_STATE["queue_total"] = total_tasks
                _HF_DL_STATE["current_file"] = os.path.basename(it["file"])
                _HF_DL_STATE["percent"] = 0.0
                _HF_DL_STATE["downloaded_mb"] = 0.0
                _HF_DL_STATE["total_mb"] = 0.0
                _HF_DL_STATE["speed_mb_s"] = 0.0

            dest_dir, dest_path = _resolve_model_download_target(base, it)
            os.makedirs(dest_dir, exist_ok=True)
            part_path = dest_path + ".part"

            url = f"https://huggingface.co/{it['repo']}/resolve/main/{it['file']}"
            req = urllib.request.Request(url, headers={"User-Agent": "tA-Studio-Cockpit/1.0"})
            if hf_token:
                req.add_header("Authorization", f"Bearer {hf_token}")

            with urllib.request.urlopen(req, timeout=60) as resp:
                total_bytes = int(resp.headers.get("Content-Length") or 0)
                downloaded = 0
                t0 = time.time()
                with open(part_path, "wb") as f:
                    while True:
                        with _HF_DL_LOCK:
                            if _HF_DL_STATE["cancel"]:
                                raise RuntimeError("Abgebrochen")
                        chunk = resp.read(1024 * 512)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded += len(chunk)
                        elapsed = max(0.05, time.time() - t0)
                        with _HF_DL_LOCK:
                            _HF_DL_STATE["downloaded_mb"] = round(downloaded / (1024 * 1024), 1)
                            _HF_DL_STATE["total_mb"] = round(total_bytes / (1024 * 1024), 1) if total_bytes else 0.0
                            _HF_DL_STATE["percent"] = round((downloaded / total_bytes) * 100.0, 1) if total_bytes else 0.0
                            _HF_DL_STATE["speed_mb_s"] = round((downloaded / (1024 * 1024)) / elapsed, 1)

            if os.path.exists(dest_path):
                os.remove(dest_path)
            os.replace(part_path, dest_path)

        with _HF_DL_LOCK:
            if not _HF_DL_STATE["error"]:
                _HF_DL_STATE["done"] = True
                _HF_DL_STATE["percent"] = 100.0
    except Exception as e:
        with _HF_DL_LOCK:
            _HF_DL_STATE["error"] = str(e)
    finally:
        with _HF_DL_LOCK:
            _HF_DL_STATE["active"] = False


def _resolve_model_download_target(base_dir: str, item: dict) -> tuple[str, str]:
    """Validate a model download task and return safe (dest_dir, dest_path) inside base_dir."""
    if not isinstance(item, dict):
        raise ValueError("Ungültiger Download-Eintrag.")
    repo = str(item.get("repo") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+", repo):
        raise ValueError(f"Ungültiges HuggingFace-Repo: {repo}")
    raw_file = str(item.get("file") or "").strip().replace("\\", "/")
    if not raw_file or raw_file.startswith("/") or "://" in raw_file or ".." in raw_file.split("/"):
        raise ValueError(f"Ungültiger Dateipfad: {raw_file}")
    fname = os.path.basename(raw_file)
    if not fname or fname in (".", ".."):
        raise ValueError("Ungültiger Dateiname.")
    raw_subdir = str(item.get("subdir") or "").strip().replace("\\", "/").strip("/")
    if not raw_subdir or ":" in raw_subdir or ".." in raw_subdir.split("/"):
        raise ValueError(f"Ungültiger Ziel-Unterordner: {raw_subdir}")
    dest_dir = os.path.normpath(os.path.join(base_dir, *raw_subdir.split("/")))
    if not _is_path_within(base_dir, dest_dir):
        raise ValueError("Ziel-Unterordner liegt außerhalb des Model-Basisordners.")
    dest_path = os.path.normpath(os.path.join(dest_dir, fname))
    if not _is_path_within(dest_dir, dest_path):
        raise ValueError("Zieldatei liegt außerhalb des Zielordners.")
    return dest_dir, dest_path


def _handle_models_download(handler, post_body):
    try:
        data = json.loads((post_body or b"{}").decode("utf-8"))
    except Exception:
        handler.send_json({"error": "Ungültiges JSON"}, status=400)
        return
    tasks = data.get("items") or []
    hf_token = str(data.get("hf_token") or "").strip()
    if not tasks or not isinstance(tasks, list):
        handler.send_json({"error": "Keine Dateien ausgewählt"}, status=400)
        return
    base = _get_models_base_dir()
    try:
        for it in tasks:
            _resolve_model_download_target(base, it)
    except ValueError as exc:
        handler.send_json({"error": str(exc)}, status=400)
        return
    with _HF_DL_LOCK:
        if _HF_DL_STATE["active"]:
            handler.send_json({"error": "Ein Download läuft bereits"}, status=409)
            return
        _HF_DL_STATE.update({
            "active": True,
            "cancel": False,
            "current_file": "",
            "queue_index": 0,
            "queue_total": len(tasks),
            "percent": 0.0,
            "downloaded_mb": 0.0,
            "total_mb": 0.0,
            "speed_mb_s": 0.0,
            "error": "",
            "done": False,
        })
    threading.Thread(target=_hf_download_worker, args=(tasks, hf_token), daemon=True).start()
    handler.send_json({"status": "started", "count": len(tasks)})


_THEME_TITLEBAR_COLORS = {
    "obsidian": ("#14141b", "#f4f4f7", 1),
    "midnight": ("#1e2230", "#e7e9f0", 1),
    "charcoal": ("#24211e", "#ede9e4", 1),
    "plum": ("#291f38", "#f2ebf8", 1),
    "solar_noir": ("#18151d", "#f5efe6", 1),
    "matrix_green": ("#12211b", "#d6f5e0", 1),
    "pastel_pink": ("#f7e6ec", "#2b1822", 0),
    "studio_light": ("#eef0f4", "#111118", 0),
}


def _hex_to_colorref(h):
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def _apply_windows_titlebar_theme(theme_base="obsidian", accent_rgb=""):
    if sys.platform != "win32":
        return
    try:
        import ctypes
        bg_hex, txt_hex, is_dark = _THEME_TITLEBAR_COLORS.get(theme_base, _THEME_TITLEBAR_COLORS["obsidian"])
        if accent_rgb:
            parts = [int(x.strip()) for x in accent_rgb.split(",") if x.strip().isdigit()]
            if len(parts) == 3:
                h = bg_hex.lstrip("#")
                br, bg, bb = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
                r = min(255, int(parts[0] * 0.07 + br * 0.93))
                g = min(255, int(parts[1] * 0.07 + bg * 0.93))
                b = min(255, int(parts[2] * 0.07 + bb * 0.93))
                bg_hex = f"#{r:02x}{g:02x}{b:02x}"
        hwnd = ctypes.windll.user32.FindWindowW(None, "thomo.ART StudioCockpit")
        if not hwnd:
            return
        dwmapi = ctypes.windll.dwmapi
        dark_val = ctypes.c_int(is_dark)
        cap_val = ctypes.c_int(_hex_to_colorref(bg_hex))
        txt_val = ctypes.c_int(_hex_to_colorref(txt_hex))
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark_val), ctypes.sizeof(dark_val))
        dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(cap_val), ctypes.sizeof(cap_val))
        dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(txt_val), ctypes.sizeof(txt_val))
    except Exception:
        pass


if __name__ == "__main__":
    main()
