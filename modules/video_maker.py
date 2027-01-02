"""thomo.ART StudioCockpit - VideoMaker Module

Encapsulates MiniMax H3 / Wan 2.2 multi-shot storyboard, quick clip, morph,
long clip, lipsync, FFmpeg stitching, and pre-flight model management under
the unified `/api/video/...` namespace.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Dict, List, Optional, Tuple

from modules.video_comfy import ComfyClient, validate_and_preserve_h3_tags
from modules.video_models import (
    KNOWN_VIDEO_MODELS,
    ensure_extra_model_paths_entry,
    check_models_status,
    get_disk_free_gb,
)
from modules.video_stitcher import (
    _escape_ffmpeg_filter_path,
    concat_segments,
    extract_last_frame,
    get_upscale_dimensions,
    is_ffmpeg_available,
    normalize_upscale_target,
    probe_video_info,
    upscale_video_1080p,
    upscale_video_ffmpeg,
)

# ---------------------------------------------------------------------------
# Module Paths & Shared Studio Hooks (initialized via init_module)
# ---------------------------------------------------------------------------
DATA_DIR = ""
UPLOADS_DIR = ""
DEFAULT_OUTPUT_DIR = ""
CONFIG_FILE = ""
CONFIG_BACKUP_FILE = ""
BUNDLE_DIR = ""
APP_DIR = ""
_GET_STUDIO_CONFIG: Callable[[], dict] | None = None
_GET_STUDIO_OUTPUT_DIR: Callable[[], str] | None = None
_GET_EFFECTIVE_API_KEY: Callable[[str], str] | None = None

NO_WINDOW_FLAG = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
_CONFIG_LOCK = threading.RLock()

DEFAULT_VIDEO_CONFIG = {
    "models_dir": "",
    "teacache_enabled": True,
    "cache_mode": "auto",
    "video_engine": "minimax_h3",
    "subtitles_enabled": False,
    "comfy_dir": "",
    "ui_state": {},
}


def init_module(
    data_root: str,
    bundle_dir: str,
    get_studio_config: Callable[[], dict],
    get_studio_output_dir: Callable[[], str],
    get_effective_api_key: Optional[Callable[[str], str]] = None,
) -> None:
    """Initialize VideoMaker paths and shared StudioCockpit hooks."""
    global DATA_DIR, UPLOADS_DIR, DEFAULT_OUTPUT_DIR, CONFIG_FILE, CONFIG_BACKUP_FILE
    global BUNDLE_DIR, APP_DIR, _GET_STUDIO_CONFIG, _GET_STUDIO_OUTPUT_DIR, _GET_EFFECTIVE_API_KEY

    BUNDLE_DIR = bundle_dir
    APP_DIR = os.path.dirname(data_root) if data_root else bundle_dir
    DATA_DIR = os.path.join(data_root, "video_maker")
    UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
    DEFAULT_OUTPUT_DIR = get_studio_output_dir()
    CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
    CONFIG_BACKUP_FILE = os.path.join(DATA_DIR, "config.json.bak")

    _GET_STUDIO_CONFIG = get_studio_config
    _GET_STUDIO_OUTPUT_DIR = get_studio_output_dir
    _GET_EFFECTIVE_API_KEY = get_effective_api_key

    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    if DEFAULT_OUTPUT_DIR:
        os.makedirs(DEFAULT_OUTPUT_DIR, exist_ok=True)
    _migrate_legacy_videomaker_config()


def _migrate_legacy_videomaker_config() -> None:
    """Import comfy_dir / models_dir from standalone tA-VideoMaker if not yet configured."""
    if os.path.isfile(CONFIG_FILE):
        return
    candidates = [
        os.path.join(APP_DIR, "..", "tA-VideoMaker", "data", "config.json"),
    ]
    for cand in candidates:
        if os.path.isfile(cand):
            try:
                with open(cand, "r", encoding="utf-8") as f:
                    legacy = json.load(f)
                if isinstance(legacy, dict):
                    imported = dict(DEFAULT_VIDEO_CONFIG)
                    for k in DEFAULT_VIDEO_CONFIG:
                        if k in legacy:
                            imported[k] = legacy[k]
                    _atomic_write_json(CONFIG_FILE, imported)
                    return
            except Exception:
                pass


def _read_config_json(path: str) -> Optional[dict]:
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return None


def _atomic_write_json(path: str, cfg: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, path)


def load_config() -> dict:
    """Merge StudioCockpit global config with VideoMaker-specific settings."""
    studio = _GET_STUDIO_CONFIG() if _GET_STUDIO_CONFIG else {}
    with _CONFIG_LOCK:
        local = _read_config_json(CONFIG_FILE) or _read_config_json(CONFIG_BACKUP_FILE) or {}
    studio_comfy_dir = str(studio.get("comfy_dir", "") or "").strip()
    local_comfy_dir = str(local.get("comfy_dir", "") or "").strip()
    merged = {
        "comfy_url": studio.get("comfy_url", "http://127.0.0.1:8188"),
        "comfy_dir": studio_comfy_dir or local_comfy_dir,
        "comfy_launch_cmd": studio.get("comfy_launch_cmd", ""),
        "models_dir": local.get("models_dir", ""),
        "extra_models_dir": str(studio.get("extra_models_dir", "") or "").strip(),
        "output_dir": get_output_dir(),
        "language": studio.get("language", "de"),
        "llm_provider": studio.get("llm_provider", "auto"),
        "ollama_url": studio.get("ollama_url", "http://127.0.0.1:11434"),
        "ollama_model": studio.get("ollama_model", "llama3.2"),
        "lmstudio_url": studio.get("lms_url", "http://127.0.0.1:1234/v1"),
        "gemini_model": studio.get("gemini_model", "gemini-3.8-flash"),
        "teacache_enabled": local.get("teacache_enabled", True),
        "cache_mode": local.get("cache_mode", "auto"),
        "video_engine": local.get("video_engine", "minimax_h3"),
        "subtitles_enabled": local.get("subtitles_enabled", False),
        "ui_state": local.get("ui_state") or {},
    }
    return merged


def save_config(cfg: dict) -> None:
    """Save VideoMaker-specific settings without overwriting StudioCockpit global config."""
    with _CONFIG_LOCK:
        current = _read_config_json(CONFIG_FILE) or dict(DEFAULT_VIDEO_CONFIG)
        for k in DEFAULT_VIDEO_CONFIG:
            if k in cfg:
                current[k] = cfg[k]
        try:
            _atomic_write_json(CONFIG_FILE, current)
            _atomic_write_json(CONFIG_BACKUP_FILE, current)
        except Exception as ex:
            print("[video_maker] Error saving config:", ex)


def get_output_dir() -> str:
    if _GET_STUDIO_OUTPUT_DIR:
        try:
            out = _GET_STUDIO_OUTPUT_DIR()
            if out:
                os.makedirs(out, exist_ok=True)
                return out
        except Exception:
            pass
    if DEFAULT_OUTPUT_DIR:
        os.makedirs(DEFAULT_OUTPUT_DIR, exist_ok=True)
        return DEFAULT_OUTPUT_DIR
    return os.getcwd()


def _get_comfy() -> ComfyClient:
    cfg = load_config()
    return ComfyClient(
        cfg.get("comfy_url", "http://127.0.0.1:8188"),
        lang=cfg.get("language", "de"),
        launch_cmd=cfg.get("comfy_launch_cmd", ""),
        output_dir=cfg.get("output_dir", ""),
    )


def _resolve_gemini_key(config: dict) -> str:
    if _GET_EFFECTIVE_API_KEY:
        try:
            k = _GET_EFFECTIVE_API_KEY("gemini_api_key")
            if k:
                return k.strip()
        except Exception:
            pass
    return (config.get("gemini_api_key", "") or os.environ.get("GEMINI_API_KEY", "")).strip()


def sanitize_video_title(raw_title: str, default_prefix: str = "video") -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_\-\s]", "", raw_title or "").strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    if not cleaned:
        return f"{default_prefix}_{int(time.time())}.mp4"
    if not cleaned.lower().endswith(".mp4"):
        cleaned += ".mp4"
    return cleaned


def _send_json(handler, data: dict, status: int = 200) -> None:
    payload = json.dumps(data).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def _serve_file_with_range(handler, full_path: str) -> None:
    low = full_path.lower()
    if low.endswith(".mp4"):
        ctype = "video/mp4"
    elif low.endswith(".webm"):
        ctype = "video/webm"
    elif low.endswith(".png"):
        ctype = "image/png"
    elif low.endswith((".jpg", ".jpeg")):
        ctype = "image/jpeg"
    elif low.endswith(".webp"):
        ctype = "image/webp"
    elif low.endswith(".gif"):
        ctype = "image/gif"
    elif low.endswith(".mp3"):
        ctype = "audio/mpeg"
    elif low.endswith(".wav"):
        ctype = "audio/wav"
    elif low.endswith(".flac"):
        ctype = "audio/flac"
    elif low.endswith(".ogg"):
        ctype = "audio/ogg"
    elif low.endswith(".m4a"):
        ctype = "audio/mp4"
    else:
        ctype = "application/octet-stream"

    size = os.path.getsize(full_path)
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
            with open(full_path, "rb") as f:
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
    with open(full_path, "rb") as f:
        shutil.copyfileobj(f, handler.wfile)



def detect_local_gpu() -> dict:
    """Queries local NVIDIA GPU via nvidia-smi if ComfyUI is offline."""
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=3,
            creationflags=NO_WINDOW_FLAG,
        )
        if res.returncode == 0 and res.stdout.strip():
            first_line = res.stdout.strip().split("\n")[0]
            parts = [p.strip() for p in first_line.split(",")]
            name = parts[0]
            vram_mb = float(parts[1]) if len(parts) > 1 else 8192
            vram_gb = round(vram_mb / 1024, 1)

            profile = "ultra" if vram_gb >= 18 else ("balanced" if vram_gb >= 10 else "eco")
            return {
                "detected": True,
                "gpu_name": name,
                "vram_gb": vram_gb,
                "profile": profile,
                "source": "nvidia-smi (lokal)",
            }
    except Exception:
        pass

    return {
        "detected": False,
        "gpu_name": "Standard GPU",
        "vram_gb": 8.0,
        "profile": "eco",
        "source": "fallback",
    }


def get_server_lang() -> str:
    return load_config().get("language", "de")

def msg_comfy_offline() -> str:
    return "ComfyUI is not reachable at http://127.0.0.1:8188. Please start ComfyUI or choose Animatic Preview." if get_server_lang().startswith("en") else "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188. Bitte starte ComfyUI oder wähle Animatic-Preview."

def msg_job_running() -> str:
    return "Another render job is already running." if get_server_lang().startswith("en") else "Ein Render-Job läuft bereits."

def msg_no_scenes() -> str:
    return "No scenes found in the storyboard." if get_server_lang().startswith("en") else "Keine Szenen im Storyboard vorhanden."

def msg_portrait_required() -> str:
    return "Please upload a portrait image (reference frame) first." if get_server_lang().startswith("en") else "Bitte zuerst ein Porträtbild (Referenzbild) hochladen."

def msg_audio_required() -> str:
    return "Please upload an audio file (.mp3, .wav, .flac) first." if get_server_lang().startswith("en") else "Bitte zuerst eine Audiodatei (.mp3, .wav, .flac) hochladen."

# Global state
download_state = {
    "is_downloading": False,
    "current_file": "",
    "downloaded_bytes": 0,
    "total_bytes": 0,
    "progress_pct": 0.0,
    "speed_mbps": 0.0,
    "error": None,
    "done": False,
}

active_job = {
    "is_running": False,
    "job_id": None,
    "type": "none",
    "stage": "idle",
    "progress_pct": 0,
    "current_segment": 0,
    "total_segments": 0,
    "output_file": None,
    "error": None,
    "warning": "",
    "cancel_requested": False,
    "h3sc_rev": 0,
}


def _h3sc_validate_master_audio(master_audio: str) -> Tuple[bool, str]:
    """Validate that a configured H3 Scene Manager master audio file exists and FFmpeg is available."""
    ma = str(master_audio or "").strip()
    if not ma:
        return True, ""
    resolved = resolve_audio_file(ma)
    if not resolved or not os.path.isfile(resolved):
        fname = os.path.basename(urllib.parse.unquote(ma)) or ma
        return False, (
            f"Master-Audio-Datei nicht gefunden ({fname}). "
            "Bitte die Datei über 'Choose audio' neu auswählen oder 'Original-Audio' deaktivieren."
        )
    if not is_ffmpeg_available():
        return False, (
            "FFmpeg ist nicht verfügbar — Master-Audio kann nicht geschnitten oder ins Video gemuxt werden. "
            "Bitte FFmpeg installieren oder prüfen."
        )
    return True, ""


def _h3sc_record_audio_warning(warnings_list: List[str], msg: str) -> None:
    """Append an audio warning message and expose it on active_job['warning']."""
    text = str(msg or "").strip()
    if not text:
        return
    print(f"[H3SC] {text}")
    if text not in warnings_list:
        warnings_list.append(text)
    active_job["warning"] = " | ".join(warnings_list[:3])


def _download_file_highspeed(
    url: str,
    dest_path: str,
    temp_dest: str,
    stats_lock: threading.Lock,
    base_downloaded_ref: List[int],
    total_job_bytes: int,
    num_workers: int = 8,
    chunk_size: int = 24 * 1024 * 1024,
) -> None:
    """High-speed multi-part concurrent downloader with resume support and DNS error resilience."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    # Probe file size and Range support
    file_size = 0
    supports_ranges = False
    current_final_url = url

    for probe_att in range(5):
        if download_state.get("cancel_requested"):
            return
        try:
            probe_req = urllib.request.Request(url, headers={**headers, "Range": "bytes=0-0"})
            with urllib.request.urlopen(probe_req, timeout=25) as resp:
                current_final_url = resp.geturl()
                crange = resp.headers.get("Content-Range")
                if crange and "/" in crange:
                    total_str = crange.split("/")[-1].strip()
                    if total_str.isdigit():
                        file_size = int(total_str)
                        supports_ranges = True
                elif resp.headers.get("Content-Length"):
                    file_size = int(resp.headers.get("Content-Length"))
                    supports_ranges = (resp.headers.get("Accept-Ranges") == "bytes")
                break
        except Exception as ex:
            if probe_att >= 4:
                print(f"[Downloader] Final probe warning: {ex}")
            time.sleep(1.0 + random.uniform(0.5, 1.5))

    t_start = time.time()
    last_speed_time = [t_start]
    last_speed_bytes = [base_downloaded_ref[0]]
    ema_speed = [None]
    meta_file = temp_dest + ".meta.json"

    def _record_progress_locked(n: int) -> None:
        base_downloaded_ref[0] += n
        now = time.time()
        dt = now - last_speed_time[0]
        if dt >= 0.75:
            instant = (base_downloaded_ref[0] - last_speed_bytes[0]) / dt / (1024 * 1024)
            instant = max(0.0, instant)
            if ema_speed[0] is None:
                ema_speed[0] = instant
            else:
                ema_speed[0] = 0.3 * instant + 0.7 * ema_speed[0]
            download_state["speed_mbps"] = round(ema_speed[0], 2)
            last_speed_time[0] = now
            last_speed_bytes[0] = base_downloaded_ref[0]
        download_state["downloaded_bytes"] = base_downloaded_ref[0]
        if total_job_bytes > 0:
            download_state["progress_pct"] = round(
                min(100.0, (base_downloaded_ref[0] / total_job_bytes) * 100), 1
            )

    if supports_ranges and file_size > (chunk_size * 2):
        completed_chunks = set()
        if os.path.isfile(temp_dest) and os.path.isfile(meta_file):
            try:
                with open(meta_file, "r", encoding="utf-8") as mf:
                    meta = json.load(mf)
                    if meta.get("file_size") == file_size:
                        completed_chunks = set(meta.get("completed_chunks", []))
            except Exception:
                completed_chunks = set()

        # Pre-allocate sparse file if needed (cap at 100 GB to prevent Content-Range DoS)
        max_dl_bytes = 100 * (1024 ** 3)
        if file_size > max_dl_bytes:
            raise ValueError(f"Download size ({file_size} bytes) exceeds 100 GB safety limit.")
        if not os.path.isfile(temp_dest) or os.path.getsize(temp_dest) != file_size:
            with open(temp_dest, "wb") as f:
                if file_size > 0:
                    f.seek(file_size - 1)
                    f.write(b"\0")
            completed_chunks.clear()

        # Build chunks and credit already finished parts
        chunks = []
        curr = 0
        chunk_idx = 0
        already_credited_bytes = 0

        while curr < file_size:
            next_end = min(curr + chunk_size - 1, file_size - 1)
            part_len = (next_end - curr) + 1
            if chunk_idx in completed_chunks:
                already_credited_bytes += part_len
            else:
                chunks.append((chunk_idx, curr, next_end))
            curr = next_end + 1
            chunk_idx += 1

        with stats_lock:
            base_downloaded_ref[0] += already_credited_bytes
            last_speed_time[0] = time.time()
            last_speed_bytes[0] = base_downloaded_ref[0]
            if total_job_bytes > 0:
                download_state["progress_pct"] = round(
                    min(100.0, (base_downloaded_ref[0] / total_job_bytes) * 100), 1
                )

        def download_chunk(c_idx: int, start_b: int, end_b: int):
            nonlocal current_final_url
            if download_state.get("cancel_requested"):
                return
            chunk_headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Range": f"bytes={start_b}-{end_b}",
            }

            for attempt in range(6):
                if download_state.get("cancel_requested"):
                    return
                chunk_bytes_added = 0
                try:
                    creq = urllib.request.Request(current_final_url, headers=chunk_headers)
                    with urllib.request.urlopen(creq, timeout=35) as cresp:
                        with open(temp_dest, "r+b") as out_f:
                            out_f.seek(start_b)
                            while True:
                                if download_state.get("cancel_requested"):
                                    return
                                buf = cresp.read(512 * 1024)
                                if not buf:
                                    break
                                out_f.write(buf)
                                with stats_lock:
                                    n = len(buf)
                                    chunk_bytes_added += n
                                    _record_progress_locked(n)

                    with stats_lock:
                        completed_chunks.add(c_idx)
                        try:
                            with open(meta_file, "w", encoding="utf-8") as mf:
                                json.dump({"file_size": file_size, "completed_chunks": list(completed_chunks)}, mf)
                        except Exception:
                            pass
                    return

                except Exception as ex:
                    if chunk_bytes_added > 0:
                        with stats_lock:
                            base_downloaded_ref[0] = max(0, base_downloaded_ref[0] - chunk_bytes_added)
                            last_speed_bytes[0] = min(last_speed_bytes[0], base_downloaded_ref[0])
                            download_state["downloaded_bytes"] = base_downloaded_ref[0]
                            if total_job_bytes > 0:
                                download_state["progress_pct"] = round(
                                    min(100.0, (base_downloaded_ref[0] / total_job_bytes) * 100), 1
                                )
                    if attempt >= 5:
                        raise ex
                    # Refresh expired Hugging Face signed URLs if 403 occurs
                    if "403" in str(ex) or "expired" in str(ex).lower():
                        try:
                            ref_req = urllib.request.Request(url, headers={**headers, "Range": "bytes=0-0"})
                            with urllib.request.urlopen(ref_req, timeout=15) as ref_resp:
                                current_final_url = ref_resp.geturl()
                        except Exception:
                            pass
                    # Exponential backoff + randomized jitter to avoid Windows DNS rate limits
                    sleep_s = (1.5 ** attempt) + random.uniform(0.5, 2.0)
                    time.sleep(sleep_s)

        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = [executor.submit(download_chunk, c_id, s, e) for c_id, s, e in chunks]
            for fut in as_completed(futures):
                if download_state.get("cancel_requested"):
                    executor.shutdown(wait=False, cancel_futures=True)
                    return
                fut.result()

        # All chunks completed successfully, remove meta file
        if os.path.isfile(meta_file):
            try:
                os.remove(meta_file)
            except Exception:
                pass

    else:
        # Fallback single stream
        initial_bytes = os.path.getsize(temp_dest) if os.path.isfile(temp_dest) else 0
        if initial_bytes > 0:
            headers["Range"] = f"bytes={initial_bytes}-"
        req = urllib.request.Request(current_final_url, headers=headers)
        with urllib.request.urlopen(req, timeout=35) as resp:
            mode = "ab" if initial_bytes > 0 else "wb"
            with open(temp_dest, mode) as out_f:
                while True:
                    if download_state.get("cancel_requested"):
                        return
                    buf = resp.read(1024 * 1024)
                    if not buf:
                        break
                    out_f.write(buf)
                    with stats_lock:
                        _record_progress_locked(len(buf))

    if download_state.get("cancel_requested"):
        return

    if os.path.isfile(dest_path):
        os.remove(dest_path)
    os.rename(temp_dest, dest_path)


def _probe_remote_size(url: str, fallback_bytes: int) -> int:
    """Probe exact Content-Range / Content-Length for accurate multi-file progress."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Range": "bytes=0-0",
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            crange = resp.headers.get("Content-Range")
            if crange and "/" in crange:
                total_str = crange.split("/")[-1].strip()
                if total_str.isdigit() and int(total_str) > 0:
                    return int(total_str)
            clen = resp.headers.get("Content-Length")
            if clen and clen.isdigit() and int(clen) > 1:
                return int(clen)
    except Exception:
        pass
    return fallback_bytes


def _download_worker(missing_models: List[dict], target_dir: str, comfy_base_dir: Optional[str] = None):
    global download_state
    download_state["is_downloading"] = True
    download_state["done"] = False
    download_state["error"] = None
    download_state["cancel_requested"] = False
    download_state["current_file"] = ""
    download_state["progress_pct"] = 0.0
    download_state["speed_mbps"] = 0.0
    download_state["downloaded_bytes"] = 0

    total_size = sum(
        _probe_remote_size(m["url"], int(m.get("size_gb", 1.0) * (1024 ** 3)))
        for m in missing_models
    )
    download_state["total_bytes"] = int(total_size)

    stats_lock = threading.Lock()
    overall_downloaded = [0]

    for model in missing_models:
        if download_state.get("cancel_requested"):
            break

        fname = model["name"]
        cat_dir = model.get("directory", "diffusion_models")
        subdir = str(model.get("subdir") or "").strip().strip("/\\")
        url = model["url"]
        dest_folder = os.path.join(target_dir, cat_dir, subdir) if subdir else os.path.join(target_dir, cat_dir)
        os.makedirs(dest_folder, exist_ok=True)
        try:
            ensure_extra_model_paths_entry(cat_dir, comfy_base_dir=comfy_base_dir)
        except Exception:
            pass
        dest_path = os.path.join(dest_folder, fname)

        download_state["current_file"] = f"{subdir}/{fname}" if subdir else fname
        temp_dest = dest_path + ".download"

        try:
            _download_file_highspeed(
                url=url,
                dest_path=dest_path,
                temp_dest=temp_dest,
                stats_lock=stats_lock,
                base_downloaded_ref=overall_downloaded,
                total_job_bytes=int(total_size),
                num_workers=8,
            )
            for comp in model.get("companion_files") or []:
                c_name = comp.get("name")
                c_url = comp.get("url")
                if not c_name or not c_url:
                    continue
                c_dest = os.path.join(dest_folder, c_name)
                if not os.path.isfile(c_dest):
                    _download_file_highspeed(
                        url=c_url,
                        dest_path=c_dest,
                        temp_dest=c_dest + ".download",
                        stats_lock=stats_lock,
                        base_downloaded_ref=overall_downloaded,
                        total_job_bytes=int(total_size),
                        num_workers=1,
                    )
        except Exception as ex:
            download_state["error"] = f"Download von {fname} fehlgeschlagen: {ex}"
            download_state["is_downloading"] = False
            return

    download_state["is_downloading"] = False
    if download_state.get("cancel_requested"):
        download_state["done"] = False
    else:
        download_state["done"] = True
        download_state["progress_pct"] = 100.0




def _resolve_video_url_to_path(video_url: str) -> Optional[str]:
    """Resolve a /api/video/output/*, /api/video/h3_scenes/file?*, or local file reference to an existing file path."""
    raw = str(video_url or "").strip()
    if not raw:
        return None

    parsed_url = urllib.parse.urlparse(raw)
    url_path = parsed_url.path or raw

    if url_path == "/api/video/h3_scenes/file":
        qs = urllib.parse.parse_qs(parsed_url.query or "")
        project_id = (qs.get("project") or ["default"])[0]
        kind = (qs.get("kind") or ["draft"])[0].strip().lower()
        name = os.path.basename(urllib.parse.unquote((qs.get("name") or [""])[0]))
        if not name or kind not in ("draft", "final"):
            return None
        paths = _h3sc_paths(project_id, create=False)
        base_dir = paths["drafts"] if kind == "draft" else paths["finals"]
        base_abs = os.path.abspath(base_dir)
        target_abs = os.path.abspath(os.path.join(base_abs, name))
        try:
            if os.path.commonpath([base_abs, target_abs]) == base_abs and os.path.isfile(target_abs):
                return target_abs
        except ValueError:
            return None
        return None

    if url_path.startswith("/api/video/output/"):
        rel = urllib.parse.unquote(url_path[len("/api/video/output/"):].lstrip("/\\"))
        candidate_dirs = [get_output_dir(), DEFAULT_OUTPUT_DIR]
        try:
            c_out = _get_comfy().get_comfy_output_dir()
            if c_out and c_out not in candidate_dirs:
                candidate_dirs.append(c_out)
        except Exception:
            pass
        for d in candidate_dirs:
            abs_base = os.path.abspath(d)
            for sub in (rel, os.path.basename(rel)):
                if not sub:
                    continue
                cand = os.path.abspath(os.path.join(abs_base, sub))
                try:
                    if os.path.commonpath([cand, abs_base]) == abs_base and os.path.isfile(cand):
                        return cand
                except ValueError:
                    continue
        return None

    if os.path.isfile(raw):
        return os.path.abspath(raw)

    if not url_path.startswith("/api/"):
        cand = os.path.abspath(os.path.join(get_output_dir(), os.path.basename(url_path)))
        if os.path.isfile(cand):
            return cand
    return None


def handle_get(handler, path: str, parsed) -> bool:
    if not path.startswith("/api/video/"):
        return False

    if path.startswith("/api/video/output/"):
        rel = urllib.parse.unquote(path[len("/api/video/output/"):])
        candidate_dirs = [get_output_dir(), DEFAULT_OUTPUT_DIR]
        try:
            c_out = _get_comfy().get_comfy_output_dir()
            if c_out and c_out not in candidate_dirs:
                candidate_dirs.append(c_out)
        except Exception:
            pass

        full_path = None
        for c_dir in candidate_dirs:
            abs_base = os.path.abspath(c_dir)
            cand = os.path.abspath(os.path.join(abs_base, rel.lstrip("/\\")))
            try:
                if os.path.commonpath([cand, abs_base]) == abs_base and os.path.isfile(cand):
                    full_path = cand
                    break
            except ValueError:
                continue

        if full_path and os.path.isfile(full_path):
            handler.send_response(200)
            low = full_path.lower()
            if low.endswith(".mp4"):
                handler.send_header("Content-Type", "video/mp4")
            elif low.endswith(".webm"):
                handler.send_header("Content-Type", "video/webm")
            elif low.endswith(".png"):
                handler.send_header("Content-Type", "image/png")
            elif low.endswith((".jpg", ".jpeg")):
                handler.send_header("Content-Type", "image/jpeg")
            elif low.endswith(".webp"):
                handler.send_header("Content-Type", "image/webp")
            elif low.endswith(".gif"):
                handler.send_header("Content-Type", "image/gif")
            elif low.endswith(".mp3"):
                handler.send_header("Content-Type", "audio/mpeg")
            elif low.endswith(".wav"):
                handler.send_header("Content-Type", "audio/wav")
            else:
                handler.send_header("Content-Type", "application/octet-stream")
            handler.send_header("Content-Length", str(os.path.getsize(full_path)))
            handler.end_headers()
            with open(full_path, "rb") as f:
                shutil.copyfileobj(f, handler.wfile)
            return True
        handler.send_error(404, "File not found")
        return True

    if path.startswith("/api/video/uploads/"):
        rel = urllib.parse.unquote(path[len("/api/video/uploads/"):])
        full_path = None
        for base_dir in _get_upload_search_dirs():
            abs_uploads = os.path.abspath(base_dir)
            cand = os.path.abspath(os.path.join(abs_uploads, rel.lstrip("/\\")))
            try:
                if os.path.commonpath([cand, abs_uploads]) == abs_uploads and os.path.isfile(cand):
                    full_path = cand
                    break
            except ValueError:
                continue

        if full_path and os.path.isfile(full_path):
            _serve_file_with_range(handler, full_path)
            return True
        handler.send_error(404, "File not found")
        return True

    if path == "/api/video/status":
        alive = _get_comfy().is_alive()
        if alive:
            hw = _get_comfy().get_hardware_profile()
        else:
            local_hw = detect_local_gpu()
            hw = {
                "connected": False,
                "gpu_name": local_hw["gpu_name"],
                "vram_gb": local_hw["vram_gb"],
                "profile": local_hw["profile"],
                "recommended_res": "1080p" if local_hw["vram_gb"] >= 18 else "720p",
                "max_shot_seconds": 10.0 if local_hw["vram_gb"] >= 18 else 6.0,
                "auto_upscale": False if local_hw["vram_gb"] >= 18 else True,
                "source": local_hw["source"],
            }

        comfy = _get_comfy()
        node_installed = comfy.check_minimax_director_node() if alive else False
        has_retake_stitch = comfy.check_node_exists("MiniMaxH3RetakeStitchCS") if alive else False
        has_h3_chunk_ffn = comfy.check_node_exists("MiniMaxH3ChunkFeedForward") if alive else False
        has_h3_fused_mod = comfy.check_node_exists("MiniMaxH3FusedModulation") if alive else False
        has_temporal_upscaler = comfy.check_node_exists("MiniMaxH3TemporalUpscaler") if alive else False
        has_native_lipsync = comfy.check_node_exists("MiniMaxH3ReferenceToVideo") if alive else False
        ffmpeg_ok = is_ffmpeg_available()

        _send_json(handler, {
            "comfy_alive": alive,
            "hardware": hw,
            "minimax_node_installed": node_installed,
            "has_retake_stitch": has_retake_stitch,
            "has_h3_chunk_ffn": has_h3_chunk_ffn,
            "has_h3_fused_mod": has_h3_fused_mod,
            "has_temporal_upscaler": has_temporal_upscaler,
            "has_native_lipsync": has_native_lipsync,
            "ffmpeg_available": ffmpeg_ok,
        })
        return True

    elif path == "/api/video/config":
        _send_json(handler, load_config())
        return True

    elif path == "/api/video/models/check":
        query = urllib.parse.parse_qs(parsed.query)
        tier = query.get("tier", ["minimax_h3"])[0]
        include_opt = query.get("include_optional", ["0"])[0] in ("1", "true", "yes")
        cfg = load_config()
        custom_dir = query.get("custom_dir", [None])[0] or cfg.get("models_dir") or cfg.get("extra_models_dir")
        status = check_models_status(
            comfy_base_dir=cfg.get("comfy_dir") or _get_comfy().get_comfy_base_dir(),
            custom_target_dir=custom_dir,
            tier=tier,
            comfy_available=_get_comfy().get_available_models() if _get_comfy().is_alive() else None,
            lang=get_server_lang(),
            include_optional=include_opt,
        )
        _send_json(handler, status)
        return True

    elif path == "/api/video/models/download_progress":
        _send_json(handler, download_state)
        return True

    elif path == "/api/video/jobs/active":
        _send_json(handler, dict(active_job))
        return True

    elif path == "/api/video/comfy/extensions":
        comfy_cfg_dir = load_config().get("comfy_dir", "")
        exts = _get_comfy().list_essential_extensions(comfy_cfg_dir, lang=get_server_lang())
        _send_json(handler, {"extensions": exts, "comfy_connected": _get_comfy().is_alive()})
        return True

    elif path == "/api/video/media":
        files = []
        seen_names = set()
        scan_dirs = [get_output_dir(), DEFAULT_OUTPUT_DIR]
        try:
            c_out = _get_comfy().get_comfy_output_dir()
            if c_out and c_out not in scan_dirs:
                scan_dirs.append(c_out)
        except Exception:
            pass

        for s_dir in scan_dirs:
            if os.path.isdir(s_dir):
                try:
                    for f in sorted(os.listdir(s_dir), reverse=True):
                        if f.endswith((".mp4", ".webm", ".png", ".jpg")) and f not in seen_names:
                            seen_names.add(f)
                            fp = os.path.join(s_dir, f)
                            files.append({
                                "name": f,
                                "size_mb": round(os.path.getsize(fp) / (1024 * 1024), 2),
                                "modified": os.path.getmtime(fp),
                                "url": f"/api/video/output/{f}",
                                "path": fp,
                            })
                except Exception:
                    pass
        files.sort(key=lambda x: x["modified"], reverse=True)
        _send_json(handler, {"items": files})
        return True

    elif path == "/api/video/luts":
        _send_json(handler, {"ok": True, "luts": list_available_luts()})
        return True

    elif path == "/api/video/refpacks/list":
        comfy_cfg_dir = load_config().get("comfy_dir", "")
        data = _get_comfy().list_refpacks(comfy_cfg_dir)
        _send_json(handler, {"ok": True, **data})
        return True

    elif path == "/api/video/refpacks/preview":
        query = urllib.parse.parse_qs(parsed.query)
        fname = (query.get("filename") or [""])[0].strip()
        if not fname:
            handler.send_error(400, "Missing filename")
            return True
        preview_path = _get_comfy().get_refpack_preview_path(fname, configured_comfy_dir=load_config().get("comfy_dir", ""))
        if not preview_path or not os.path.isfile(preview_path):
            handler.send_error(404, "Preview not found")
            return True
        try:
            with open(preview_path, "rb") as fh:
                data = fh.read()
            handler.send_response(200)
            handler.send_header("Content-Type", "image/jpeg")
            handler.send_header("Content-Length", str(len(data)))
            handler.send_header("Cache-Control", "no-cache, must-revalidate")
            handler.end_headers()
            handler.wfile.write(data)
        except Exception:
            handler.send_error(500, "Failed to read preview")
        return True

    elif path == "/api/video/obvpm/status":
        comfy_cfg_dir = load_config().get("comfy_dir", "")
        comfy = _get_comfy()
        online = comfy.is_alive()
        prereq = comfy.check_obvpm_prerequisites(comfy_cfg_dir) if online else {
            "ok": False,
            "missing_nodes": ["H3Timeline", "H3MCtxApplyPins", "H3TrimAndSaveVideoWithMCtx"],
            "has_result_preview": False,
            "has_vram_headroom": False,
            "has_latent_upscaler": False,
            "has_temporal_upscaler": False,
            "has_pdd_acc": False,
            "pdd_acc_files": [],
            "conflicts": [],
            "session_conflict": {
                "restart_required": False,
                "matched_nodes": [],
                "history_checked": False,
                "history_entries": 0,
            },
        }
        _send_json(handler, {
            "ok": True,
            "comfy_online": online,
            **prereq,
            "projects": _list_obvpm_projects(),
        })
        return True

    elif path == "/api/video/h3_twopass/status":
        comfy = _get_comfy()
        online = comfy.is_alive()
        prereq = comfy.check_h3_twopass_prerequisites() if online else {
            "ok": False,
            "missing_nodes": ["SaveLatent", "LoadLatent", "VAEDecode"],
            "has_save_latent": False,
            "has_load_latent": False,
            "has_vae_decode": False,
            "has_vae_decode_audio": False,
            "has_latent_upscaler": False,
            "has_latent_upscale_by": False,
            "has_vhs_combine": False,
            "has_create_video": False,
        }
        storage = _get_h3tp_storage_stats()
        _send_json(handler, {
            "ok": True,
            "comfy_online": online,
            **prereq,
            "storage": storage,
        })
        return True

    elif path == "/api/video/h3_twopass/drafts":
        drafts = _list_h3tp_drafts()
        storage = _get_h3tp_storage_stats(drafts)
        _send_json(handler, {"ok": True, "drafts": drafts, "storage": storage})
        return True

    elif path == "/api/video/h3_twopass/file":
        draft_id = _sanitize_h3tp_id(query.get("id", [""])[0] or "")
        kind = str(query.get("kind", ["preview"])[0] or "preview").strip().lower()
        meta = _load_h3tp_meta(draft_id)
        if not meta:
            _send_json(handler, {"ok": False, "error": "Draft not found"}, status=404)
            return True
        fname = os.path.basename(str(meta.get("last_final_file" if kind == "final" else "preview_file") or "").strip())
        if not fname:
            _send_json(handler, {"ok": False, "error": "File not found"}, status=404)
            return True
        p_dir = str(meta.get("project_dir") or "").strip()
        target_dir = p_dir if (p_dir and os.path.isdir(p_dir)) else get_output_dir()
        full_path = os.path.join(target_dir, fname)
        if not os.path.isfile(full_path):
            full_path = os.path.join(get_output_dir(), fname)
        if not os.path.isfile(full_path):
            _send_json(handler, {"ok": False, "error": "File missing on disk"}, status=404)
            return True
        return _serve_video_file(handler, full_path)

    elif path == "/api/video/h3_scenes/projects":
        projects = _list_h3sc_projects()
        _send_json(handler, {"ok": True, "projects": projects})
        return True

    elif path == "/api/video/h3_scenes/vocal_isolation_status":
        try:
            st = _get_comfy().check_vocal_isolation_status()
            _send_json(handler, st)
        except Exception as ex:
            _send_json(handler, {"ok": True, "ready": False, "message": str(ex)})
        return True

    elif path == "/api/video/h3_scenes/list":
        qs = urllib.parse.parse_qs(parsed.query or "")
        project_id = (qs.get("project") or ["default"])[0]
        req_project_dir = str((qs.get("project_dir") or [""])[0] or "").strip()
        if req_project_dir and os.path.isdir(req_project_dir):
            sync_res = _h3sc_sync_dir_to_local(req_project_dir, preferred_project_id=project_id)
            if sync_res.get("found") and sync_res.get("project_id"):
                cur_local_dir = _h3sc_project_dir(project_id, create=False)
                has_local_scenes = os.path.isdir(cur_local_dir) and any(
                    re.match(r"^scene_\d{3}\.meta\.json$", fn) for fn in os.listdir(cur_local_dir)
                )
                if not has_local_scenes or _sanitize_h3sc_id(project_id) == _sanitize_h3sc_id(sync_res["project_id"]):
                    project_id = str(sync_res["project_id"])
        safe_pid = _sanitize_h3sc_id(project_id)
        p_cfg = _load_h3sc_project_config(safe_pid)
        if p_cfg.get("project_dir") and os.path.isdir(str(p_cfg.get("project_dir"))):
            _h3sc_sync_dir_to_local(str(p_cfg.get("project_dir")), preferred_project_id=safe_pid)
            _h3sc_backfill_project_to_dir(safe_pid, str(p_cfg.get("project_dir")))
        scenes = _list_h3sc_scenes(safe_pid)
        paths = _h3sc_paths(safe_pid, create=False)
        use_custom = bool(paths.get("custom"))
        draft_chain_name = sanitize_video_title(f"{project_id}_draft_chain", default_prefix="h3sc_draft_chain")
        draft_chain_path = os.path.join(paths["drafts"], draft_chain_name)
        draft_chain_url = ""
        if os.path.isfile(draft_chain_path):
            mt = int(os.path.getmtime(draft_chain_path))
            draft_chain_url = (
                f"/api/video/h3_scenes/file?project={urllib.parse.quote(safe_pid)}&kind=draft&name={urllib.parse.quote(draft_chain_name)}&v={mt}"
                if use_custom
                else f"/api/video/output/{draft_chain_name}?v={mt}"
            )
        final_chain_name = sanitize_video_title(f"{project_id}_final_chain", default_prefix="h3sc_final_chain")
        final_chain_path = os.path.join(paths["finals"], final_chain_name)
        final_chain_url = ""
        if os.path.isfile(final_chain_path):
            mt = int(os.path.getmtime(final_chain_path))
            final_chain_url = (
                f"/api/video/h3_scenes/file?project={urllib.parse.quote(safe_pid)}&kind=final&name={urllib.parse.quote(final_chain_name)}&v={mt}"
                if use_custom
                else f"/api/video/output/{final_chain_name}?v={mt}"
            )
        tail_guide_ready = None
        try:
            _comfy_chk = _get_comfy()
            if _comfy_chk.is_alive():
                tail_guide_ready = bool(_comfy_chk.has_h3_tail_guide_nodes())
        except Exception:
            tail_guide_ready = None
        _send_json(handler, {
            "ok": True,
            "project": safe_pid,
            "project_dir": str(p_cfg.get("project_dir") or ""),
            "tail_guide_ready": tail_guide_ready,
            "draft_chain_url": draft_chain_url,
            "final_chain_url": final_chain_url,
            "paths": {
                "custom": use_custom,
                "root": paths["root"],
                "drafts": paths["drafts"],
                "finals": paths["finals"],
                "latents": paths["latents"],
                "meta": _h3sc_project_dir(safe_pid, create=False),
                "draft_chain_name": draft_chain_name,
                "final_chain_name": final_chain_name,
            },
            "scenes": scenes,
        })
        return True

    elif path == "/api/video/h3_scenes/paths":
        qs = urllib.parse.parse_qs(parsed.query or "")
        project_id = str((qs.get("project") or ["default"])[0] or "default").strip()
        raw_dir = str((qs.get("project_dir") or [""])[0] or "").strip()
        safe_pid = _sanitize_h3sc_id(project_id)
        p_cfg = _load_h3sc_project_config(safe_pid)
        effective_dir = raw_dir if raw_dir else str(p_cfg.get("project_dir") or "").strip()
        paths = _h3sc_paths(safe_pid, project_dir=effective_dir, create=False)
        draft_chain_name = sanitize_video_title(f"{project_id}_draft_chain", default_prefix="h3sc_draft_chain")
        final_chain_name = sanitize_video_title(f"{project_id}_final_chain", default_prefix="h3sc_final_chain")
        _send_json(handler, {
            "ok": True,
            "project": safe_pid,
            "paths": {
                "custom": bool(paths.get("custom")),
                "root": paths["root"],
                "drafts": paths["drafts"],
                "finals": paths["finals"],
                "latents": paths["latents"],
                "meta": _h3sc_project_dir(safe_pid, create=False),
                "draft_chain_name": draft_chain_name,
                "final_chain_name": final_chain_name,
            },
        })
        return True

    elif path == "/api/video/h3_scenes/file":
        qs = urllib.parse.parse_qs(parsed.query or "")
        project_id = (qs.get("project") or ["default"])[0]
        kind = (qs.get("kind") or ["draft"])[0].strip().lower()
        name = os.path.basename((qs.get("name") or [""])[0])
        if not name or kind not in ("draft", "final"):
            _send_json(handler, {"ok": False, "error": "Ungültige Dateianfrage."}, status=400)
            return True
        paths = _h3sc_paths(project_id, create=False)
        base_dir = paths["drafts"] if kind == "draft" else paths["finals"]
        base_abs = os.path.abspath(base_dir)
        target_abs = os.path.abspath(os.path.join(base_abs, name))
        if os.path.commonpath([base_abs, target_abs]) != base_abs or not os.path.isfile(target_abs):
            handler.send_response(404)
            handler.end_headers()
            return True
        _serve_file_with_range(handler, target_abs)
        return True

    return False


def handle_post(handler, path: str, parsed, post_body: bytes | None) -> bool:
    if not path.startswith("/api/video/"):
        return False

    try:
        body = json.loads(post_body.decode("utf-8")) if post_body else {}
    except Exception:
        body = {}

    if path == "/api/video/adopt_studio_image":
        url_or_path = (body.get("url") or body.get("path") or "").strip()
        if not url_or_path:
            _send_json(handler, {"error": "Missing url or path"}, status=400)
            return True
        out_dir = get_output_dir()
        c_out = _get_comfy().get_comfy_output_dir()
        studio_out = ""
        try:
            import server as _srv
            studio_out = _srv.get_output_dir() or ""
        except Exception:
            studio_out = (load_config().get("output_dir") or "").strip()
        allowed_bases = [b for b in (out_dir, studio_out, c_out, UPLOADS_DIR) if b]
        src_path = None
        if os.path.isfile(url_or_path) and any(_is_path_within(b, url_or_path) for b in allowed_bases):
            src_path = os.path.realpath(url_or_path)
        else:
            # Resolve /output/... or /api/gallery/media?... or /view?...
            parsed_ref = urllib.parse.urlparse(url_or_path)
            qs = urllib.parse.parse_qs(parsed_ref.query)
            if "root" in qs and "path" in qs:
                try:
                    from modules import gallery_indexer
                    idx = gallery_indexer._get_indexer(qs["root"][0])
                    if idx is not None:
                        cand_gal = idx.resolve_safe_path(qs["path"][0])
                        if cand_gal and os.path.isfile(cand_gal):
                            src_path = cand_gal
                except Exception:
                    pass
            elif "path" in qs:
                cand_q = qs["path"][0]
                if os.path.isfile(cand_q) and any(_is_path_within(b, cand_q) for b in allowed_bases):
                    src_path = os.path.realpath(cand_q)
            elif parsed_ref.path.startswith("/output/"):
                rel = urllib.parse.unquote(parsed_ref.path[len("/output/"):]).lstrip("/\\")
                for base in (studio_out, out_dir, c_out):
                    if base:
                        cand = os.path.normpath(os.path.join(base, rel))
                        if _is_path_within(base, cand) and os.path.isfile(cand):
                            src_path = cand
                            break
            elif "filename" in qs:
                fname = os.path.basename(qs["filename"][0])
                sub = qs.get("subfolder", [""])[0].lstrip("/\\")
                for base in (studio_out, out_dir, c_out):
                    if base:
                        cand = os.path.normpath(os.path.join(base, sub, fname) if sub else os.path.join(base, fname))
                        if _is_path_within(base, cand) and os.path.isfile(cand):
                            src_path = cand
                            break
            if not src_path and not parsed_ref.scheme and not url_or_path.startswith("/"):
                rel_clean = url_or_path.lstrip("/\\")
                for base in allowed_bases:
                    cand = os.path.normpath(os.path.join(base, rel_clean))
                    if _is_path_within(base, cand) and os.path.isfile(cand):
                        src_path = cand
                        break
        if not src_path or not os.path.isfile(src_path):
            _send_json(handler, {"error": "Source image not found on disk"}, status=404)
            return True
        os.makedirs(UPLOADS_DIR, exist_ok=True)
        ext = os.path.splitext(src_path)[1] or ".png"
        dst_name = f"studio_{int(time.time() * 1000)}{ext}"
        dst_path = os.path.join(UPLOADS_DIR, dst_name)
        shutil.copy2(src_path, dst_path)
        _send_json(handler, {"ok": True, "filename": dst_name, "url": f"/api/video/uploads/{dst_name}", "path": dst_path})
        return True


    if path == "/api/video/upload_image":
        # Saves base64 encoded image or raw file to data/uploads
        b64_data = body.get("image_base64", "")
        fname = body.get("filename", f"frame_{int(time.time() * 1000)}.png")
        # sanitize filename
        fname = os.path.basename(fname).replace(" ", "_")

        if "," in b64_data:
            b64_data = b64_data.split(",", 1)[1]

        target_path = os.path.join(UPLOADS_DIR, fname)
        try:
            with open(target_path, "wb") as f:
                f.write(base64.b64decode(b64_data))
            _send_json(handler, {"ok": True, "url": f"/api/video/uploads/{fname}", "path": target_path})
        except Exception as ex:
            _send_json(handler, {"ok": False, "error": str(ex)}, status=500)
        return True

    elif path == "/api/video/upload_audio":
        # Saves base64 encoded audio file (.mp3, .wav, .flac, .ogg, .m4a) to data/uploads
        b64_data = body.get("audio_base64", "")
        fname = body.get("filename", f"audio_{int(time.time() * 1000)}.mp3")
        fname = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', os.path.basename(fname))
        if not fname.lower().endswith((".mp3", ".wav", ".flac", ".ogg", ".m4a")):
            fname += ".mp3"

        if "," in b64_data:
            b64_data = b64_data.split(",", 1)[1]

        target_path = os.path.join(UPLOADS_DIR, fname)
        try:
            with open(target_path, "wb") as f:
                f.write(base64.b64decode(b64_data))
            _send_json(handler, {"ok": True, "url": f"/api/video/uploads/{fname}", "path": target_path, "filename": fname})
        except Exception as ex:
            _send_json(handler, {"ok": False, "error": str(ex)}, status=500)
        return True

    elif path == "/api/video/config":
        if "comfy_url" in body:
            raw_c_url = str(body.get("comfy_url") or "").strip()
            if raw_c_url:
                parsed_c = urllib.parse.urlparse(raw_c_url)
                if (
                    any(ch in raw_c_url for ch in ("\r", "\n", "\x00"))
                    or any(ch.isspace() for ch in raw_c_url)
                    or parsed_c.scheme not in ("http", "https")
                    or not parsed_c.netloc
                ):
                    _send_json(handler, {"ok": False, "error": "Ungültige comfy_url (nur http/https erlaubt)."}, status=400)
                    return True
                body["comfy_url"] = raw_c_url
        with _CONFIG_LOCK:
            save_config(body)
            updated = load_config()
        global comfy
        if "comfy_url" in body:
            comfy = ComfyClient(updated["comfy_url"], lang=updated.get("language", "de"))
        else:
            _get_comfy().lang = updated.get("language", "de")
        _send_json(handler, {"ok": True, "config": updated, "effective_output_dir": get_output_dir()})
        return True

    elif path == "/api/video/open_output_folder":
        custom_dir = str(body.get("dir", "") or "").strip()
        allowed_open_dirs = [d for d in (get_output_dir(), UPLOADS_DIR, DATA_DIR) if d]
        if custom_dir and os.path.isdir(custom_dir) and any(_is_path_within(b, custom_dir) for b in allowed_open_dirs):
            target = os.path.realpath(custom_dir)
        else:
            target = get_output_dir()
        os.makedirs(target, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(target)
            else:
                subprocess.Popen(["xdg-open", target])
            _send_json(handler, {"ok": True, "path": target})
        except Exception as ex:
            _send_json(handler, {"ok": False, "error": str(ex)}, status=500)
        return True

    elif path == "/api/video/browse_folder":
        initial = str(body.get("initial_dir", "") or "").strip()
        selected = _pick_folder_dialog(initial)
        free_gb = get_disk_free_gb(selected) if selected else 0.0
        _send_json(handler, {"ok": True, "path": selected, "free_space_gb": free_gb})
        return True

    elif path == "/api/video/models/download":
        if download_state["is_downloading"]:
            _send_json(handler, {"ok": False, "error": "Ein Download läuft bereits."}, status=400)
            return True

        tier = body.get("tier", "minimax_h3")
        model_name = (body.get("model_name") or "").strip()
        raw_models = body.get("models")
        requested_names = [
            str(m).strip() for m in raw_models if str(m).strip()
        ] if isinstance(raw_models, list) else []
        if model_name and model_name not in requested_names:
            requested_names.append(model_name)

        cfg = load_config()
        custom_dir = body.get("target_dir") or cfg.get("models_dir") or cfg.get("extra_models_dir")
        status = check_models_status(
            comfy_base_dir=cfg.get("comfy_dir") or _get_comfy().get_comfy_base_dir(),
            custom_target_dir=custom_dir,
            tier=tier,
            comfy_available=_get_comfy().get_available_models() if _get_comfy().is_alive() else None,
        )

        if requested_names:
            models_to_dl = []
            req_gb = 0.0
            for req_name in requested_names:
                target_model = KNOWN_VIDEO_MODELS.get(req_name)
                if not target_model:
                    _send_json(handler, {"ok": False, "error": f"Unbekanntes Modell: {req_name}"}, status=404)
                    return True
                models_to_dl.append(dict(target_model))
                req_gb += float(target_model.get("size_gb", 0.0))
            req_gb += 0.5
            if status["free_space_gb"] < req_gb:
                _send_json(handler, {
                    "ok": False,
                    "error": f"Nicht genügend Speicherplatz auf {status['target_dir']}! Benötigt: {req_gb:.2f} GB, Frei: {status['free_space_gb']} GB",
                }, status=400)
                return True
        else:
            if not status["has_sufficient_space"]:
                _send_json(handler, {
                    "ok": False,
                    "error": f"Nicht genügend Speicherplatz auf {status['target_dir']}! Benötigt: {status['total_download_size_gb']} GB, Frei: {status['free_space_gb']} GB"
                }, status=400)
                return True
            models_to_dl = status["missing_models"]

        download_state["is_downloading"] = True
        download_state["cancel_requested"] = False
        download_state["error"] = None
        comfy_dir = cfg.get("comfy_dir") or _get_comfy().get_comfy_base_dir()
        t = threading.Thread(
            target=_download_worker,
            args=(models_to_dl, status["target_dir"], comfy_dir),
            daemon=True,
        )
        t.start()
        _send_json(handler, {"ok": True, "message": "Download gestartet.", "target_dir": status["target_dir"]})
        return True

    elif path == "/api/video/models/download_cancel":
        download_state["cancel_requested"] = True
        download_state["is_downloading"] = False
        download_state["error"] = "Download vom Benutzer abgebrochen."
        _send_json(handler, {"ok": True, "message": "Download abgebrochen."})
        return True

    elif path == "/api/video/cancel_render":
        active_job["cancel_requested"] = True
        active_job["stage"] = "cancelled"
        try:
            _get_comfy().interrupt()
        except Exception:
            pass
        _send_json(handler, {"ok": True, "message": "Render-Abbruch angefordert."})
        return True

    elif path == "/api/video/comfy/install_extension":
        repo_url = body.get("repo_url", "")
        folder_name = body.get("folder", "")
        if not repo_url or not folder_name:
            _send_json(handler, {"ok": False, "error": "Fehlende Parameter: repo_url und folder erforderlich."}, status=400)
            return True

        comfy_cfg_dir = load_config().get("comfy_dir", "")
        ok, msg = _get_comfy().install_extension(repo_url, folder_name, comfy_cfg_dir)
        if ok:
            _send_json(handler, {"ok": True, "message": msg})
        else:
            _send_json(handler, {"ok": False, "error": msg}, status=500)
        return True

    elif path == "/api/video/comfy/auto_fix_director":
        comfy_cfg_dir = load_config().get("comfy_dir", "")
        ready, msg, needs_restart = _get_comfy().ensure_director_node(comfy_cfg_dir)
        _send_json(handler, {
            "ok": ready,
            "message": msg,
            "needs_restart": needs_restart,
            "node_ready": _get_comfy().check_minimax_director_node(),
        })
        return True

    elif path == "/api/video/comfy/restart":
        ok_reboot, msg = _get_comfy().restart_comfyui()
        _send_json(handler, {
            "ok": ok_reboot,
            "message": msg,
            "comfy_alive": _get_comfy().is_alive(),
            "node_ready": _get_comfy().check_minimax_director_node(),
        })
        return True

    elif path == "/api/video/refpacks/create":
        if not _get_comfy().is_alive():
            _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
            return True
        pack_name = str(body.get("name") or "").strip()
        raw_imgs = body.get("images") or ([body.get("image")] if body.get("image") else [])
        img_paths = [p for p in (resolve_image_file(x) for x in raw_imgs) if p]
        if not img_paths:
            _send_json(handler, {"ok": False, "error": "Bitte zuerst ein gültiges Bild auswählen oder hochladen."}, status=400)
            return True
        mp = float(body.get("reference_megapixels", 1.0) or 1.0)
        overwrite = bool(body.get("overwrite", False))
        use_image_vae = bool(body.get("use_image_vae", False))
        ok, res = _get_comfy().encode_image_refpack(
            image_paths=img_paths,
            pack_name=pack_name,
            reference_megapixels=mp,
            overwrite=overwrite,
            use_image_vae=use_image_vae,
        )
        group_name = str(body.get("group") or "").strip()
        if ok and group_name and res:
            try:
                _get_comfy().assign_refpack_group(res, group_name, configured_comfy_dir=load_config().get("comfy_dir", ""))
            except Exception:
                pass
        _send_json(handler, {"ok": ok, "filename": res if ok else None, "error": None if ok else res}, status=200 if ok else 400)
        return True

    elif path == "/api/video/refpacks/groups/create":
        name = str(body.get("name") or "").strip()
        ok, res = _get_comfy().create_refpack_group(name, configured_comfy_dir=load_config().get("comfy_dir", ""))
        if ok:
            _send_json(handler, {"ok": True, **res})
        else:
            _send_json(handler, {"ok": False, "error": res.get("error") or "Fehler beim Erstellen der Gruppe."}, status=400)
        return True

    elif path == "/api/video/refpacks/groups/rename":
        old_name = str(body.get("old_name") or "").strip()
        new_name = str(body.get("new_name") or "").strip()
        ok, res = _get_comfy().rename_refpack_group(old_name, new_name, configured_comfy_dir=load_config().get("comfy_dir", ""))
        if ok:
            _send_json(handler, {"ok": True, **res})
        else:
            _send_json(handler, {"ok": False, "error": res.get("error") or "Fehler beim Umbenennen der Gruppe."}, status=400)
        return True

    elif path == "/api/video/refpacks/groups/delete":
        name = str(body.get("name") or "").strip()
        ok, res = _get_comfy().delete_refpack_group(name, configured_comfy_dir=load_config().get("comfy_dir", ""))
        if ok:
            _send_json(handler, {"ok": True, **res})
        else:
            _send_json(handler, {"ok": False, "error": res.get("error") or "Fehler beim Löschen der Gruppe."}, status=400)
        return True

    elif path == "/api/video/refpacks/groups/assign":
        fname = str(body.get("filename") or "").strip()
        gname = str(body.get("group") or "").strip()
        ok, res = _get_comfy().assign_refpack_group(fname, gname, configured_comfy_dir=load_config().get("comfy_dir", ""))
        if ok:
            _send_json(handler, {"ok": True, **res})
        else:
            _send_json(handler, {"ok": False, "error": res.get("error") or "Fehler beim Zuordnen der Gruppe."}, status=400)
        return True

    elif path == "/api/video/refpacks/delete":
        fname = str(body.get("filename") or "").strip()
        if not fname:
            _send_json(handler, {"ok": False, "error": "Kein RefPack ausgewählt."}, status=400)
            return True
        ok, res = _get_comfy().delete_refpack(fname, configured_comfy_dir=load_config().get("comfy_dir", ""))
        _send_json(handler, {"ok": ok, "filename": res if ok else None, "error": None if ok else res}, status=200 if ok else 400)
        return True

    elif path == "/api/video/refpacks/rename":
        old_name = str(body.get("filename") or body.get("old_filename") or "").strip()
        new_name = str(body.get("new_name") or "").strip()
        if not old_name:
            _send_json(handler, {"ok": False, "error": "Kein RefPack ausgewählt."}, status=400)
            return True
        if not new_name:
            _send_json(handler, {"ok": False, "error": "Kein neuer Name angegeben."}, status=400)
            return True
        ok, res = _get_comfy().rename_refpack(old_name, new_name, configured_comfy_dir=load_config().get("comfy_dir", ""))
        _send_json(
            handler,
            {"ok": ok, "old_filename": old_name, "filename": res if ok else None, "error": None if ok else res},
            status=200 if ok else 400,
        )
        return True

    elif path == "/api/video/refpacks/preview/generate":
        comfy_cfg_dir = load_config().get("comfy_dir", "")
        comfy = _get_comfy()
        if not comfy.is_alive():
            _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
            return True
        single = str(body.get("filename") or "").strip()
        batch = body.get("filenames")
        targets: List[str] = []
        if isinstance(batch, list) and batch:
            targets = [str(x).strip() for x in batch if str(x).strip()]
        elif single:
            targets = [single]
        if not targets:
            _send_json(handler, {"ok": False, "error": "Kein RefPack ausgewählt."}, status=400)
            return True
        generated: List[str] = []
        failed: List[dict] = []
        for fn in targets:
            ok, res = comfy.generate_refpack_preview(fn, configured_comfy_dir=comfy_cfg_dir)
            if ok:
                generated.append(fn)
            else:
                failed.append({"filename": fn, "error": res})
        all_ok = len(generated) > 0 and len(failed) == 0
        first_err = failed[0]["error"] if failed else None
        _send_json(
            handler,
            {
                "ok": len(generated) > 0,
                "all_ok": all_ok,
                "generated": generated,
                "failed": failed,
                "error": None if len(generated) > 0 else first_err,
            },
            status=200 if len(generated) > 0 else 400,
        )
        return True

    elif path == "/api/video/project/save":
        project_dir = str(body.get("project_dir") or "").strip()
        raw_name = os.path.basename(str(body.get("filename") or "").strip())
        project_data = body.get("project_data")
        if not project_dir:
            _send_json(handler, {"ok": False, "error": "Kein Project Folder angegeben."}, status=400)
            return True
        if not isinstance(project_data, dict):
            _send_json(handler, {"ok": False, "error": "Ungültige Projektdaten."}, status=400)
            return True
        safe_name = re.sub(r"[^a-zA-Z0-9_\-\.\u00C0-\u017F]+", "_", raw_name).strip("._") or "video_project.tav.json"
        if not safe_name.lower().endswith(".tav.json"):
            safe_name = safe_name + ".tav.json"
        try:
            abs_dir = os.path.abspath(project_dir)
            os.makedirs(abs_dir, exist_ok=True)
            dest_path = os.path.join(abs_dir, safe_name)
            with open(dest_path, "w", encoding="utf-8") as f:
                json.dump(project_data, f, indent=2, ensure_ascii=False)
            _send_json(handler, {"ok": True, "path": dest_path, "filename": safe_name})
        except Exception as ex:
            _send_json(handler, {"ok": False, "error": f"Projekt konnte nicht gespeichert werden: {ex}"}, status=500)
        return True

    elif path == "/api/video/stitch":
        clips = body.get("clips", [])
        raw_out = os.path.basename(str(body.get("output_name") or "").strip())
        if not raw_out or raw_out in (".", ".."):
            raw_out = f"film_{int(time.time())}.mp4"
        output_name = raw_out
        upscale = body.get("upscale_1080p", False)
        upscale_target = normalize_upscale_target(body.get("upscale_target", "1080p"))
        bgm = body.get("bgm_path", None)
        stitch_audio_mode = str(body.get("audio_mode") or "native").strip().lower()
        if stitch_audio_mode == "mute":
            bgm = None
        lut_path = resolve_lut_file(body.get("lut", ""))

        # Resolve clip URLs, filenames or absolute paths to real filesystem files
        resolved_clips: List[str] = []
        candidate_dirs = [get_output_dir(), DEFAULT_OUTPUT_DIR]
        try:
            c_out = _get_comfy().get_comfy_output_dir()
            if c_out and c_out not in candidate_dirs:
                candidate_dirs.append(c_out)
        except Exception:
            pass

        for c in clips:
            if not c:
                continue
            c_str = str(c).strip()
            if os.path.isfile(c_str):
                resolved_clips.append(os.path.abspath(c_str))
                continue
            if c_str.startswith("/api/video/output/"):
                rel = urllib.parse.unquote(c_str[len("/api/video/output/"):].lstrip("/\\"))
                found = False
                for c_dir in candidate_dirs:
                    cand = os.path.abspath(os.path.join(c_dir, rel))
                    if os.path.isfile(cand):
                        resolved_clips.append(cand)
                        found = True
                        break
                if not found:
                    resolved_clips.append(os.path.abspath(os.path.join(get_output_dir(), rel)))
            elif c_str.startswith("/api/video/uploads/"):
                rel = urllib.parse.unquote(c_str[len("/api/video/uploads/"):].lstrip("/\\"))
                cand = os.path.abspath(os.path.join(UPLOADS_DIR, rel))
                resolved_clips.append(cand)
            else:
                fname = os.path.basename(c_str)
                found = False
                for c_dir in candidate_dirs:
                    cand = os.path.abspath(os.path.join(c_dir, fname))
                    if os.path.isfile(cand):
                        resolved_clips.append(cand)
                        found = True
                        break
                if not found:
                    resolved_clips.append(os.path.abspath(os.path.join(get_output_dir(), fname)))

        out_dir_abs = os.path.abspath(get_output_dir())
        target = os.path.abspath(os.path.join(out_dir_abs, output_name))
        if os.path.commonpath([out_dir_abs, target]) != out_dir_abs:
            _send_json(handler, {"ok": False, "error": "Ungültiger Ausgabepfad."}, status=400)
            return True
        ok, msg = concat_segments(
            resolved_clips,
            target,
            upscale_1080p=upscale,
            bgm_path=bgm,
            lut_path=lut_path,
            upscale_target=upscale_target,
        )
        if ok:
            if stitch_audio_mode == "mute":
                _strip_audio_track(target, "[Stitch]")
            _send_json(handler, {"ok": True, "output_file": f"/api/video/output/{output_name}", "path": target})
        else:
            _send_json(handler, {"ok": False, "error": msg}, status=500)
        return True

    elif path == "/api/video/retake":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True

        video_url = (body.get("video_url") or "").strip()
        base_video_path = _resolve_video_url_to_path(video_url)

        if not base_video_path:
            _send_json(handler, {"ok": False, "error": "Basis-Video nicht gefunden."}, status=400)
            return True

        if not _get_comfy().is_alive():
            _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
            return True

        start_sec = float(body.get("start_sec", 0.0))
        end_sec = float(body.get("end_sec", 3.0))
        prompt = body.get("prompt", "")
        resolution = body.get("resolution", "720p")
        fps = int(body.get("fps", 24))
        seed = int(body.get("seed", 424242))
        turbo = bool(body.get("turbo", True))
        turbo_mode = body.get("turbo_mode", "")
        keep_base_audio = bool(body.get("keep_base_audio", False))
        h3_chunk_ffn = bool(body.get("h3_chunk_ffn", False))
        h3_fused_mod = bool(body.get("h3_fused_mod", False))

        base_stem = os.path.splitext(os.path.basename(base_video_path))[0]
        clip_name = sanitize_video_title(f"{base_stem}_retake", default_prefix="retake_clip")
        clip_path = os.path.join(get_output_dir(), clip_name)
        t_start = time.time()

        active_job["is_running"] = True
        active_job["type"] = "retake_stitch"
        active_job["stage"] = "Retake Stitch..."
        active_job["progress"] = 0
        active_job["progress_pct"] = 0
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = t_start

        try:
            def _retake_progress(pct, msg):
                active_job["progress"] = pct
                active_job["progress_pct"] = pct
                active_job["stage"] = msg

            def _retake_cancel():
                return active_job.get("cancel_requested", False)

            ok, out_path = _get_comfy().render_retake_stitch(
                base_video_path=base_video_path,
                start_sec=start_sec,
                end_sec=end_sec,
                prompt=prompt,
                resolution=resolution,
                fps=fps,
                seed=seed,
                dest_path=clip_path,
                turbo=turbo,
                turbo_mode=turbo_mode,
                keep_base_audio=keep_base_audio,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=str(body.get("plato_key", "") or "").strip(),
                progress_callback=_retake_progress,
                cancel_check=_retake_cancel,
            )
            if ok and os.path.isfile(out_path):
                _send_json(handler, {
                    "ok": True,
                    "video_url": f"/api/video/output/{os.path.basename(out_path)}",
                    "path": out_path,
                })
            else:
                _send_json(handler, {"ok": False, "error": out_path or "Retake Stitch fehlgeschlagen."}, status=500)
        finally:
            active_job["is_running"] = False
        return True

    elif path == "/api/video/render_scene":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True

        scene_id = body.get("scene_id", 1)
        prompt = body.get("prompt", "")
        duration = float(body.get("duration", 4.0))
        resolution = body.get("resolution", "720p")
        fps = int(body.get("fps", 24))
        seed = int(body.get("seed", 424242))
        engine = body.get("engine", "comfyui" if _get_comfy().is_alive() else "animatic")
        first_frame = resolve_image_file(body.get("first_frame"))
        last_frame = resolve_image_file(body.get("last_frame"))
        dialogue = body.get("dialogue", "")
        dialogue_lang = body.get("dialogue_lang", "German")
        camera_preset = body.get("camera_preset", "")
        subject_name = body.get("subject_name", "")
        music_style = body.get("music_style", "")
        scene_audio_mode = str(body.get("audio_mode") or "native").strip().lower()
        if scene_audio_mode == "mute":
            music_style = ""
        turbo = bool(body.get("turbo", True))
        refpacks = body.get("refpacks") or []
        image_mode = str(body.get("image_mode") or "first_frame").strip().lower()

        safe_scene_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(scene_id or "1")).strip("_") or "1"
        clip_name = f"scene_{safe_scene_id}_{int(time.time())}.mp4"
        clip_path = os.path.join(get_output_dir(), clip_name)

        if engine == "comfyui" and not _get_comfy().is_alive():
            _send_json(handler, {
                "ok": False,
                "error": msg_comfy_offline()
            }, status=400)
            return True

        active_job["is_running"] = True
        active_job["type"] = "single_scene"
        active_job["stage"] = f"Szene {scene_id} wird gerendert…"
        active_job["progress"] = 5
        active_job["progress_pct"] = 5
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = time.time()

        def _scene_progress(pct, msg):
            active_job["progress"] = pct
            active_job["progress_pct"] = pct
            active_job["stage"] = msg

        def _scene_cancel():
            return active_job.get("cancel_requested", False)

        try:
            if engine == "comfyui":
                cfg_now = load_config()
                v_engine = body.get("video_engine") or cfg_now.get("video_engine", "minimax_h3")
                if v_engine == "wan_2.2":
                    ok, out_path = _get_comfy().render_wan22_video(
                        prompt=prompt,
                        duration=duration,
                        fps=fps,
                        resolution=resolution,
                        seed=seed,
                        dest_path=clip_path,
                        first_frame_path=first_frame,
                        cache_mode=cfg_now.get("cache_mode", "auto"),
                        progress_callback=_scene_progress,
                    )
                else:
                    ok, out_path = _get_comfy().render_scene(
                        prompt=prompt,
                        duration=duration,
                        fps=fps,
                        resolution=resolution,
                        seed=seed,
                        dest_path=clip_path,
                        first_frame_path=first_frame,
                        last_frame_path=last_frame,
                        dialogue=dialogue,
                        dialogue_lang=dialogue_lang,
                        camera_preset=camera_preset,
                        subject_name=subject_name,
                        music_style=music_style,
                        turbo=turbo,
                        refpacks=refpacks,
                        plato_key=str(body.get("plato_key", "") or "").strip(),
                        image_mode=image_mode,
                        progress_callback=_scene_progress,
                        cancel_check=_scene_cancel,
                    )
            else:
                _scene_progress(20, f"Animatic Szene {scene_id}…")
                ok, out_path = generate_preview_clip(
                    image_path=first_frame,
                    last_image_path=last_frame,
                    prompt=prompt,
                    duration=duration,
                    output_path=clip_path,
                    fps=fps,
                    resolution=resolution,
                    title=f"Scene {scene_id}",
                )
            if ok:
                if scene_audio_mode == "mute":
                    _strip_audio_track(out_path, "[Scene]")
                active_job["progress"] = 100
                active_job["progress_pct"] = 100
                active_job["stage"] = "Fertig!"
            else:
                active_job["error"] = str(out_path)
        except Exception as ex:
            ok = False
            out_path = str(ex)
            active_job["error"] = out_path
        finally:
            active_job["is_running"] = False

        if ok:
            _send_json(handler, {"ok": True, "video_url": f"/api/video/output/{clip_name}", "path": out_path})
        else:
            _send_json(handler, {"ok": False, "error": out_path}, status=500)
        return True

    elif path == "/api/video/render_quick":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True

        title = body.get("title", "")
        prompt = body.get("prompt", "")
        dialogue_text = str(body.get("dialogue_text") or body.get("dialogue") or "").strip()
        dialogue_lang = str(body.get("dialogue_lang") or "German").strip()
        duration = float(body.get("duration", 5.0))
        resolution = body.get("resolution", "720p")
        fps = int(body.get("fps", 24))
        seed = int(body.get("seed", 424242))
        engine = body.get("engine", "comfyui" if _get_comfy().is_alive() else "animatic")
        first_frame = resolve_image_file(body.get("first_frame"))
        last_frame = resolve_image_file(body.get("last_frame"))
        auto_sound = bool(body.get("auto_sound", False))
        audio_file = body.get("audio_file", "")
        audio_start = float(body.get("audio_start", 0.0))
        audio_volume = float(body.get("audio_volume", 1.0))
        audio_mode = str(body.get("audio_mode") or "").strip().lower()
        if audio_mode not in ("native", "auto", "reference", "bgm", "mute"):
            if auto_sound and audio_file:
                audio_mode = "bgm"
            elif auto_sound:
                audio_mode = "auto"
            else:
                audio_mode = "native"
        refpacks = body.get("refpacks") or []
        image_mode = str(body.get("image_mode") or "first_frame").strip().lower()

        if dialogue_text:
            try:
                from .video_comfy import format_h3_structured_prompt
                prompt = format_h3_structured_prompt(
                    visual_prompt=prompt,
                    has_first_image=bool(first_frame),
                    has_second_image=bool(last_frame),
                    dialogue_text=dialogue_text,
                    dialogue_lang=dialogue_lang,
                    is_reference_image=(image_mode == "reference"),
                )
            except Exception as ex:
                print(f"[QuickClip] Dialogue formatting warning: {ex}")
                if "<d>" not in dialogue_text:
                    prompt = f"{prompt} <d>[{dialogue_lang}] {dialogue_text}</d>".strip()
                else:
                    prompt = f"{prompt} {dialogue_text}".strip()
        morph_mode = bool(body.get("morph_mode", False))
        lora_strength = float(body.get("lora_strength", 0.85))
        end_hold = max(0.0, min(5.0, float(body.get("end_hold", 0.0) or 0.0)))
        auto_upscale = bool(body.get("auto_upscale", False))
        upscale_engine = str(body.get("upscale_engine", "ffmpeg") or "ffmpeg").strip().lower()
        upscale_target = normalize_upscale_target(body.get("upscale_target", "1080p"))

        extra_lora = None
        if morph_mode and engine == "comfyui":
            if not _get_comfy().is_alive():
                _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
                return True
            extra_lora = _get_comfy().resolve_morph_lora()
            if not extra_lora:
                _send_json(handler, {
                    "ok": False,
                    "missing_tier": "morph_lora",
                    "error": "Die Morph-LoRA (animatediff_style_h3.safetensors, 0.16 GB) fehlt in ComfyUI.",
                }, status=400)
                return True

        clip_name = sanitize_video_title(title, default_prefix="morph_clip" if morph_mode else "quick_clip")
        clip_path = os.path.join(get_output_dir(), clip_name)
        t_start = time.time()

        active_job["is_running"] = True
        active_job["type"] = "quick_clip"
        active_job["stage"] = "Quick Clip Generierung..."
        active_job["progress"] = 0
        active_job["progress_pct"] = 0
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = t_start

        try:
            def _quick_progress(pct, msg):
                active_job["progress"] = pct
                active_job["progress_pct"] = pct
                active_job["stage"] = msg

            def _quick_cancel():
                return active_job.get("cancel_requested", False)

            resolved_ref_audio = None
            trimmed_ref_audio = None
            if audio_mode == "reference" and audio_file:
                resolved_ref_audio = resolve_audio_file(audio_file)
                if resolved_ref_audio and os.path.isfile(resolved_ref_audio) and is_ffmpeg_available():
                    temp_dir_ref = tempfile.mkdtemp(prefix="tavideo_quickrefaudio_")
                    trimmed_ref_audio = os.path.join(temp_dir_ref, "trimmed_" + os.path.basename(resolved_ref_audio))
                    cmd_ref = [
                        "ffmpeg", "-y",
                        "-ss", str(max(0.0, audio_start)),
                        "-t", str(duration),
                        "-i", resolved_ref_audio,
                        "-map_chapters", "-1",
                        "-filter:a", f"volume={max(0.0, min(2.0, audio_volume))}",
                        trimmed_ref_audio,
                    ]
                    try:
                        no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                        subprocess.run(cmd_ref, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180, check=True, creationflags=no_win)
                    except Exception as ex:
                        print(f"[QuickClip] Reference audio trim warning: {ex}")
                        trimmed_ref_audio = resolved_ref_audio

            if engine == "comfyui":
                if not _get_comfy().is_alive():
                    _send_json(handler, {
                        "ok": False,
                        "error": msg_comfy_offline()
                    }, status=400)
                    return True

                cfg_now = load_config()
                v_engine = body.get("video_engine") or cfg_now.get("video_engine", "minimax_h3")
                if v_engine == "wan_2.2":
                    ok, out_path = _get_comfy().render_wan22_video(
                        prompt=prompt,
                        duration=duration,
                        fps=fps,
                        resolution=resolution,
                        seed=seed,
                        dest_path=clip_path,
                        first_frame_path=first_frame,
                        cache_mode=cfg_now.get("cache_mode", "auto"),
                        progress_callback=_quick_progress,
                    )
                elif audio_mode == "reference" and (trimmed_ref_audio or resolved_ref_audio) and not morph_mode:
                    ok, out_path = _get_comfy().render_long_clip_ai(
                        prompt=prompt,
                        duration=duration,
                        fps=fps,
                        resolution=resolution,
                        seed=seed,
                        dest_path=clip_path,
                        first_frame_path=first_frame,
                        last_frame_path=last_frame,
                        audio_file_path=trimmed_ref_audio or resolved_ref_audio,
                        turbo=bool(body.get("turbo", True)),
                        turbo_mode=body.get("turbo_mode", ""),
                        refpacks=refpacks,
                        h3_chunk_ffn=bool(body.get("h3_chunk_ffn", False)),
                        h3_fused_mod=bool(body.get("h3_fused_mod", False)),
                        plato_key=str(body.get("plato_key", "") or "").strip(),
                        image_mode=image_mode,
                        progress_callback=_quick_progress,
                        cancel_check=_quick_cancel,
                    )
                else:
                    ok, out_path = _get_comfy().render_scene(
                        prompt=prompt,
                        duration=duration,
                        fps=fps,
                        resolution=resolution,
                        seed=seed,
                        dest_path=clip_path,
                        first_frame_path=first_frame,
                        last_frame_path=last_frame,
                        turbo=bool(body.get("turbo", True)),
                        turbo_mode=body.get("turbo_mode", ""),
                        extra_lora=extra_lora,
                        extra_lora_strength=lora_strength,
                        refpacks=refpacks,
                        h3_chunk_ffn=bool(body.get("h3_chunk_ffn", False)),
                        h3_fused_mod=bool(body.get("h3_fused_mod", False)),
                        plato_key=str(body.get("plato_key", "") or "").strip(),
                        image_mode=image_mode,
                        progress_callback=_quick_progress,
                        cancel_check=_quick_cancel,
                    )
            else:
                ok, out_path = generate_preview_clip(
                    image_path=first_frame,
                    last_image_path=last_frame,
                    prompt=prompt,
                    duration=duration,
                    output_path=clip_path,
                    fps=fps,
                    resolution=resolution,
                    title=title or "Quick Clip",
                )

            elapsed_sec = round(time.time() - t_start, 1)
            mins = int(elapsed_sec // 60)
            secs = int(elapsed_sec % 60)
            formatted_time = f"{mins} Min. {secs} Sek." if mins > 0 else f"{secs} Sekunden"

            if ok:
                if end_hold > 0 and os.path.isfile(out_path):
                    _quick_progress(88, f"Halte Endframe ({end_hold:.1f}s)...")
                    apply_end_frame_hold(out_path, end_hold)

                used_sound_name = None
                if audio_mode == "mute":
                    if is_ffmpeg_available():
                        temp_dir_mute = tempfile.mkdtemp(prefix="tavideo_quickmute_")
                        temp_mute = os.path.join(temp_dir_mute, os.path.basename(out_path))
                        try:
                            res_mute = subprocess.run(
                                ["ffmpeg", "-y", "-i", os.path.abspath(out_path), "-c:v", "copy", "-an", os.path.abspath(temp_mute)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120, creationflags=NO_WINDOW_FLAG
                            )
                            if res_mute.returncode == 0 and os.path.isfile(temp_mute) and os.path.getsize(temp_mute) > 0:
                                shutil.move(temp_mute, os.path.abspath(out_path))
                        except Exception as ex:
                            print(f"[QuickClip] Mute strip warning: {ex}")
                        finally:
                            shutil.rmtree(temp_dir_mute, ignore_errors=True)
                elif audio_mode == "reference" and resolved_ref_audio and os.path.isfile(resolved_ref_audio):
                    used_sound_name = os.path.basename(resolved_ref_audio)
                    has_audio_stream = False
                    try:
                        probe = subprocess.run(
                            ["ffprobe", "-v", "error", "-show_streams", "-select_streams", "a", "-of", "json", out_path],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=30,
                            creationflags=NO_WINDOW_FLAG,
                        )
                        if probe.stdout and '"codec_type": "audio"' in probe.stdout:
                            has_audio_stream = True
                    except Exception:
                        has_audio_stream = False

                    if not has_audio_stream:
                        ok_mix, mix_msg = mix_audio_to_quick_clip(
                            video_path=out_path,
                            audio_path=trimmed_ref_audio or resolved_ref_audio,
                            output_path=out_path,
                            start_time=0.0 if trimmed_ref_audio else audio_start,
                            volume=1.0 if trimmed_ref_audio else audio_volume,
                        )
                        if not ok_mix:
                            print(f"[QuickClip] Reference Audio-Mix Warnung: {mix_msg}")
                elif audio_mode in ("auto", "bgm"):
                    resolved_audio = None
                    if audio_mode == "bgm" and audio_file:
                        resolved_audio = resolve_audio_file(audio_file)
                        if resolved_audio:
                            used_sound_name = os.path.basename(resolved_audio)
                    elif audio_mode == "auto":
                        resolved_audio, mood_name = match_auto_soundscape(prompt)
                        if resolved_audio:
                            used_sound_name = f"Auto: {mood_name}"

                    if resolved_audio and os.path.isfile(resolved_audio):
                        ok_mix, mix_msg = mix_audio_to_quick_clip(
                            video_path=out_path,
                            audio_path=resolved_audio,
                            output_path=out_path,
                            start_time=audio_start if (audio_mode == "bgm" and audio_file) else 0.0,
                            volume=audio_volume,
                        )
                        if not ok_mix:
                            print(f"[QuickClip] Audio-Mix Warnung: {mix_msg}")

                if auto_upscale and os.path.isfile(out_path):
                    _quick_progress(92, f"Upscaling ({upscale_engine.upper()}) auf {upscale_target.upper()}...")
                    apply_upscale_if_requested(
                        video_path=out_path,
                        upscale_engine=upscale_engine,
                        upscale_target=upscale_target,
                        fps=fps,
                        progress_cb=_quick_progress,
                        cancel_cb=_quick_cancel,
                    )

                _send_json(handler, {
                    "ok": True,
                    "video_url": f"/api/video/output/{clip_name}",
                    "path": out_path,
                    "elapsed_sec": elapsed_sec,
                    "duration_formatted": formatted_time,
                    "sound_track": used_sound_name,
                })
            else:
                _send_json(handler, {
                    "ok": False,
                    "error": out_path,
                    "elapsed_sec": elapsed_sec,
                    "duration_formatted": formatted_time
                }, status=500)
            return True
        except Exception as ex:
            print(f"[LongClip] Unerwarteter Ausnahmefehler: {ex}")
            _send_json(handler, {
                "ok": False,
                "error": f"Unerwarteter Fehler bei Long-Clip-Verarbeitung: {ex}",
            }, status=500)
            return True
        finally:
            active_job["is_running"] = False

    elif path == "/api/video/render_long_clip":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True

        title = body.get("title", "")
        prompt = body.get("prompt", "")
        dialogue_text = str(body.get("dialogue_text") or body.get("dialogue") or "").strip()
        dialogue_lang = str(body.get("dialogue_lang") or "German").strip()
        duration = float(body.get("duration", 30.0))
        resolution = body.get("resolution", "720p")
        fps = int(body.get("fps", 24))
        seed = int(body.get("seed", 424242))
        turbo = bool(body.get("turbo", True))
        engine = body.get("engine", "comfyui" if _get_comfy().is_alive() else "animatic")
        first_frame = resolve_image_file(body.get("first_frame"))
        last_frame = resolve_image_file(body.get("last_frame"))
        audio_file = body.get("audio_file", "")
        audio_start = float(body.get("audio_start", 0.0))
        audio_volume = float(body.get("audio_volume", 1.0))
        audio_mode = str(body.get("audio_mode") or "").strip().lower()
        if audio_mode not in ("native", "reference", "bgm", "mute"):
            audio_mode = "reference" if audio_file else "native"
        refpacks = body.get("refpacks") or []
        image_mode = str(body.get("image_mode") or "first_frame").strip().lower()

        if dialogue_text:
            try:
                from .video_comfy import format_h3_structured_prompt
                prompt = format_h3_structured_prompt(
                    visual_prompt=prompt,
                    has_first_image=bool(first_frame),
                    has_second_image=bool(last_frame),
                    dialogue_text=dialogue_text,
                    dialogue_lang=dialogue_lang,
                    is_reference_image=(image_mode == "reference"),
                )
            except Exception as ex:
                print(f"[LongClip] Dialogue formatting warning: {ex}")
                if "<d>" not in dialogue_text:
                    prompt = f"{prompt} <d>[{dialogue_lang}] {dialogue_text}</d>".strip()
                else:
                    prompt = f"{prompt} {dialogue_text}".strip()

        clip_name = sanitize_video_title(title, default_prefix="long_clip")
        clip_path = os.path.join(get_output_dir(), clip_name)
        t_start = time.time()

        active_job["is_running"] = True
        active_job["type"] = "long_clip"
        active_job["stage"] = "Long Clip Generierung..."
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = t_start

        try:
            resolved_audio = None
            trimmed_audio = None
            if audio_file and audio_mode in ("reference", "bgm"):
                resolved_audio = resolve_audio_file(audio_file)
                if resolved_audio and os.path.isfile(resolved_audio) and is_ffmpeg_available():
                    temp_dir = tempfile.mkdtemp(prefix="tavideo_longaudio_")
                    trimmed_audio = os.path.join(temp_dir, "trimmed_" + os.path.basename(resolved_audio))
                    cmd = [
                        "ffmpeg", "-y",
                        "-ss", str(max(0.0, audio_start)),
                        "-t", str(duration),
                        "-i", resolved_audio,
                        "-map_chapters", "-1",
                        "-filter:a", f"volume={max(0.0, min(2.0, audio_volume))}",
                        trimmed_audio,
                    ]
                    try:
                        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180, check=True, creationflags=NO_WINDOW_FLAG)
                    except Exception as ex:
                        print(f"[LongClip] Audio trim warning: {ex}")
                        trimmed_audio = resolved_audio

            h3_audio_path = (trimmed_audio or resolved_audio) if audio_mode == "reference" else None

            if engine == "comfyui":
                if not _get_comfy().is_alive():
                    _send_json(handler, {
                        "ok": False,
                        "error": msg_comfy_offline()
                    }, status=400)
                    return True

                def _long_progress(pct, msg):
                    active_job["progress"] = pct
                    active_job["progress_pct"] = pct
                    active_job["stage"] = msg

                def _long_cancel():
                    return active_job.get("cancel_requested", False)

                cfg_now = load_config()
                v_engine = body.get("video_engine") or cfg_now.get("video_engine", "minimax_h3")
                if v_engine == "wan_2.2":
                    ok, out_path = _get_comfy().render_wan22_video(
                        prompt=prompt,
                        duration=duration,
                        fps=fps,
                        resolution=resolution,
                        seed=seed,
                        dest_path=clip_path,
                        first_frame_path=first_frame,
                        cache_mode=cfg_now.get("cache_mode", "auto"),
                        progress_callback=_long_progress,
                    )
                else:
                    ok, out_path = _get_comfy().render_long_clip_ai(
                        prompt=prompt,
                        duration=duration,
                        fps=fps,
                        resolution=resolution,
                        seed=seed,
                        dest_path=clip_path,
                        first_frame_path=first_frame,
                        last_frame_path=last_frame,
                        audio_file_path=h3_audio_path,
                        turbo=turbo,
                        turbo_mode=body.get("turbo_mode", ""),
                        refpacks=refpacks,
                        h3_chunk_ffn=bool(body.get("h3_chunk_ffn", False)),
                        h3_fused_mod=bool(body.get("h3_fused_mod", False)),
                        plato_key=str(body.get("plato_key", "") or "").strip(),
                        image_mode=image_mode,
                        progress_callback=_long_progress,
                        cancel_check=_long_cancel,
                    )
            else:
                ok, out_path = generate_preview_clip(
                    image_path=first_frame,
                    last_image_path=last_frame,
                    prompt=prompt,
                    duration=duration,
                    output_path=clip_path,
                    fps=fps,
                    resolution=resolution,
                    title=title or "Long Clip",
                )

            elapsed_sec = round(time.time() - t_start, 1)
            mins = int(elapsed_sec // 60)
            secs = int(elapsed_sec % 60)
            formatted_time = f"{mins} Min. {secs} Sek." if mins > 0 else f"{secs} Sekunden"

            if ok:
                used_sound_name = None
                if audio_mode == "mute":
                    if is_ffmpeg_available():
                        temp_dir_mute = tempfile.mkdtemp(prefix="tavideo_longmute_")
                        temp_mute = os.path.join(temp_dir_mute, os.path.basename(out_path))
                        try:
                            res_mute = subprocess.run(
                                ["ffmpeg", "-y", "-i", os.path.abspath(out_path), "-c:v", "copy", "-an", os.path.abspath(temp_mute)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120, creationflags=NO_WINDOW_FLAG
                            )
                            if res_mute.returncode == 0 and os.path.isfile(temp_mute) and os.path.getsize(temp_mute) > 0:
                                shutil.move(temp_mute, os.path.abspath(out_path))
                        except Exception as ex:
                            print(f"[LongClip] Mute strip warning: {ex}")
                        finally:
                            shutil.rmtree(temp_dir_mute, ignore_errors=True)
                elif audio_mode == "bgm" and resolved_audio and os.path.isfile(resolved_audio):
                    used_sound_name = os.path.basename(resolved_audio)
                    ok_mix, mix_msg = mix_audio_to_quick_clip(
                        video_path=out_path,
                        audio_path=trimmed_audio or resolved_audio,
                        output_path=out_path,
                        start_time=0.0 if trimmed_audio else audio_start,
                        volume=1.0 if trimmed_audio else audio_volume,
                    )
                    if not ok_mix:
                        print(f"[LongClip] BGM Audio-Mix Warnung: {mix_msg}")
                elif audio_mode == "reference" and resolved_audio and os.path.isfile(resolved_audio):
                    used_sound_name = os.path.basename(resolved_audio)
                    has_audio_stream = False
                    try:
                        no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                        probe = subprocess.run(
                            ["ffprobe", "-v", "error", "-show_streams", "-select_streams", "a", "-of", "json", out_path],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=30,
                            creationflags=no_win,
                        )
                        if probe.stdout and '"codec_type": "audio"' in probe.stdout:
                            has_audio_stream = True
                    except Exception:
                        has_audio_stream = False

                    if not has_audio_stream:
                        ok_mix, mix_msg = mix_audio_to_quick_clip(
                            video_path=out_path,
                            audio_path=trimmed_audio or resolved_audio,
                            output_path=out_path,
                            start_time=0.0 if trimmed_audio else audio_start,
                            volume=1.0 if trimmed_audio else audio_volume,
                        )
                        if not ok_mix:
                            print(f"[LongClip] Audio-Mix Warnung: {mix_msg}")

                _send_json(handler, {
                    "ok": True,
                    "video_url": f"/api/video/output/{clip_name}",
                    "path": out_path,
                    "elapsed_sec": elapsed_sec,
                    "duration_formatted": formatted_time,
                    "sound_track": used_sound_name,
                    "audio_mode": audio_mode,
                })
            else:
                _send_json(handler, {
                    "ok": False,
                    "error": out_path,
                    "elapsed_sec": elapsed_sec,
                    "duration_formatted": formatted_time
                }, status=500)
            return True
        finally:
            active_job["is_running"] = False

    elif path == "/api/video/render_storyboard":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True

        scenes = body.get("scenes", [])
        if not scenes:
            _send_json(handler, {"ok": False, "error": msg_no_scenes()}, status=400)
            return True

        title = body.get("title", "")
        resolution = body.get("resolution", "720p")
        fps = int(body.get("fps", 24))
        seed = int(body.get("seed", 424242))
        auto_upscale = bool(body.get("auto_upscale", False))
        upscale_engine = str(body.get("upscale_engine", "ffmpeg") or "ffmpeg").strip().lower()
        upscale_target = normalize_upscale_target(body.get("upscale_target", "1080p"))
        bgm_path = body.get("bgm_path", "")
        music_style = body.get("music_style", "")
        sb_audio_mode = str(body.get("audio_mode") or "native").strip().lower()
        if sb_audio_mode not in ("native", "mute"):
            sb_audio_mode = "native"
        if sb_audio_mode == "mute":
            bgm_path = ""
            music_style = ""
        engine = body.get("engine", "comfyui" if _get_comfy().is_alive() else "animatic")
        turbo = bool(body.get("turbo", True))
        lut = str(body.get("lut", "") or "").strip()

        if engine == "comfyui" and not _get_comfy().is_alive():
            _send_json(handler, {
                "ok": False,
                "error": msg_comfy_offline()
            }, status=400)
            return True

        active_job["is_running"] = True
        active_job["type"] = "storyboard"
        active_job["stage"] = "Initialisiere Storyboard-Generierung..."
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = time.time()
        active_job["progress_pct"] = 0
        active_job["elapsed_sec"] = 0
        active_job["duration_formatted"] = ""

        plato_key = str(body.get("plato_key", "") or "").strip()
        refpacks = body.get("refpacks") or []
        project_dir = str(body.get("project_dir") or "").strip()
        master_audio_file = str(body.get("master_audio_file") or "").strip()
        master_audio_start = float(body.get("master_audio_start", 0.0) or 0.0)
        master_audio_replace_final = bool(body.get("master_audio_replace_final", True))
        master_audio_isolate_vocals = bool(body.get("master_audio_isolate_vocals", False))
        sb_turbo_mode = str(body.get("turbo_mode", "") or "").strip()
        t = threading.Thread(
            target=_render_storyboard_worker,
            args=(scenes, resolution, fps, seed, auto_upscale, bgm_path, engine, title, music_style, turbo, lut, upscale_engine, upscale_target, plato_key, refpacks, project_dir, master_audio_file, master_audio_start, master_audio_replace_final, sb_audio_mode, master_audio_isolate_vocals, sb_turbo_mode),
            daemon=True,
        )
        t.start()
        _send_json(handler, {"ok": True, "message": "Storyboard-Rendering gestartet.", "engine": engine})
        return True

    elif path == "/api/video/render_obvpm_chain":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True

        scenes = body.get("scenes", [])
        if not scenes:
            _send_json(handler, {"ok": False, "error": msg_no_scenes()}, status=400)
            return True

        comfy = _get_comfy()
        if not comfy.is_alive():
            _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
            return True

        comfy_cfg_dir = load_config().get("comfy_dir", "")
        prereq = comfy.check_obvpm_prerequisites(comfy_cfg_dir)
        if not prereq.get("ok"):
            miss_list = prereq.get("missing_packs") or prereq.get("missing_nodes") or []
            miss = ", ".join(miss_list)
            _send_json(handler, {
                "ok": False,
                "error": f"OBVPM Timeline Abhängigkeiten fehlen ({miss}). Bitte unter Models → Nodes installieren und ComfyUI neu starten.",
            }, status=400)
            return True

        session_conflict = prereq.get("session_conflict") or {}
        if session_conflict.get("restart_required") and not bool(body.get("ignore_session_conflict", False)):
            matched = list(session_conflict.get("matched_nodes") or [])
            matched_str = ", ".join(matched) if matched else "ComfyUI_MiniMax_H3_Extender"
            _send_json(handler, {
                "ok": False,
                "code": "session_conflict_restart_required",
                "matched_nodes": matched,
                "error": f"ComfyUI muss neu gestartet werden: In dieser laufenden Session lief bereits ein tritant-Extender-Workflow ({matched_str}). Bitte ComfyUI neu starten und erneut rendern.",
            }, status=409)
            return True

        raw_project = str(body.get("project") or body.get("title") or "obvpm_film01").strip()
        project = _sanitize_obvpm_project(raw_project)
        title = str(body.get("title") or project).strip()
        resolution = str(body.get("resolution") or "544p").strip()
        fps = int(body.get("fps") or 24)
        seed = int(body.get("seed") if body.get("seed") is not None else 424242)
        randomize_seed = bool(body.get("randomize_seed", False))
        overlap_window = max(5, min(97, int(body.get("overlap_window") or 39)))
        default_duration = max(2.0, min(20.0, float(body.get("default_duration") or 8.0)))
        resume = bool(body.get("resume", False))
        start_scene = max(1, int(body.get("start_scene") or 1))
        turbo = bool(body.get("turbo", True))
        turbo_mode = str(body.get("turbo_mode") or "").strip()
        prefer_4step = bool(body.get("prefer_4step", True))
        use_pdd_acc = bool(body.get("use_pdd_acc", False))
        h3_temporal_desmear = bool(body.get("h3_temporal_desmear", False))
        reuse_scene1_ref = bool(body.get("reuse_scene1_ref", False))
        auto_upscale = bool(body.get("auto_upscale", False))
        upscale_engine = str(body.get("upscale_engine", "ffmpeg") or "ffmpeg").strip().lower()
        upscale_target = normalize_upscale_target(body.get("upscale_target", "1080p"))
        bgm_path = str(body.get("bgm_path") or "").strip()
        lut = str(body.get("lut") or "").strip()
        plato_key = str(body.get("plato_key") or "").strip()
        crf = max(0, min(51, int(body.get("crf") if body.get("crf") is not None else 16)))
        master_audio_file = str(body.get("master_audio_file") or "").strip()
        master_audio_start = max(0.0, float(body.get("master_audio_start") or 0.0))
        master_audio_replace_final = bool(body.get("master_audio_replace_final", True))
        master_audio_isolate_vocals = bool(body.get("master_audio_isolate_vocals", False))
        refpacks = body.get("refpacks") or []

        existing_seq: List[str] = []
        start_index = 0
        if resume:
            meta = _load_obvpm_project_meta(project)
            existing_seq = list(meta.get("sequence") or [])
            if start_scene > 1:
                start_index = start_scene - 1
                existing_seq = existing_seq[:start_index]
            else:
                start_index = len(existing_seq)
            if not master_audio_file and meta.get("master_audio_file"):
                master_audio_file = str(meta.get("master_audio_file") or "").strip()
                if "master_audio_start" not in body and meta.get("master_audio_start") is not None:
                    master_audio_start = max(0.0, float(meta.get("master_audio_start") or 0.0))

        active_job["is_running"] = True
        active_job["type"] = "obvpm_chain"
        active_job["stage"] = f"Initialisiere OBVPM-Kette ({project})..."
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = time.time()
        active_job["progress_pct"] = 0
        active_job["elapsed_sec"] = 0
        active_job["duration_formatted"] = ""
        active_job["total_segments"] = len(scenes)
        active_job["current_segment"] = start_index

        threading.Thread(
            target=_render_obvpm_chain_worker,
            kwargs={
                "project": project,
                "scenes": scenes,
                "title": title,
                "resolution": resolution,
                "fps": fps,
                "seed": seed,
                "randomize_seed": randomize_seed,
                "overlap_window": overlap_window,
                "default_duration": default_duration,
                "existing_sequence": existing_seq,
                "start_index": start_index,
                "turbo": turbo,
                "turbo_mode": turbo_mode,
                "prefer_4step": prefer_4step,
                "use_pdd_acc": use_pdd_acc,
                "h3_temporal_desmear": h3_temporal_desmear,
                "reuse_scene1_ref": reuse_scene1_ref,
                "auto_upscale": auto_upscale,
                "upscale_engine": upscale_engine,
                "upscale_target": upscale_target,
                "bgm_path": bgm_path,
                "lut": lut,
                "plato_key": plato_key,
                "crf": crf,
                "master_audio_file": master_audio_file,
                "master_audio_start": master_audio_start,
                "master_audio_replace_final": master_audio_replace_final,
                "master_audio_isolate_vocals": master_audio_isolate_vocals,
                "refpacks": refpacks,
                "audio_mode": str(body.get("audio_mode") or "native").strip().lower(),
            },
            daemon=True,
        ).start()
        _send_json(handler, {
            "ok": True,
            "project": project,
            "resume": resume,
            "start_scene": start_index + 1,
            "message": f"OBVPM-Kette '{project}' gestartet.",
        })
        return True

    elif path == "/api/video/obvpm/export":
        raw_project = str(body.get("project") or "").strip()
        project = _sanitize_obvpm_project(raw_project)
        meta = _load_obvpm_project_meta(project)
        sequence = body.get("sequence") or meta.get("sequence") or []
        if not sequence:
            _send_json(handler, {"ok": False, "error": f"Keine gespeicherten Clips für Projekt '{project}' gefunden."}, status=400)
            return True
        crf = max(0, min(51, int(body.get("crf") if body.get("crf") is not None else 16)))
        out_name = sanitize_video_title(body.get("title") or f"{project}_export", default_prefix="obvpm_export")
        out_path = os.path.join(get_output_dir(), out_name)
        ok_exp, exp_res, rel_export = _get_comfy().export_obvpm_sequence(
            project=project,
            sequence=sequence,
            dest_path=out_path,
            crf=crf,
            export_prefix="export",
            level_lock=bool(body.get("level_lock", True)),
            crossfade=bool(body.get("crossfade", True)),
            audio_declick=bool(body.get("audio_declick", False)),
        )
        if not ok_exp:
            _send_json(handler, {"ok": False, "error": exp_res}, status=500)
            return True
        _send_json(handler, {
            "ok": True,
            "video_url": f"/api/video/output/{os.path.basename(exp_res)}",
            "path": exp_res,
            "comfy_export_path": rel_export,
        })
        return True

    elif path == "/api/video/upscale":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True

        video_url = str(body.get("video_url") or "").strip()
        upscale_engine = str(body.get("upscale_engine") or "seedvr2").strip().lower()
        upscale_target = normalize_upscale_target(body.get("upscale_target", "2k"))
        dit_model = str(body.get("dit_model") or "").strip() or None
        raw_swap = body.get("blocks_to_swap")
        blocks_to_swap = None if (raw_swap is None or str(raw_swap).strip() == "") else int(raw_swap)
        raw_batch = body.get("batch_size")
        batch_size = None if (raw_batch is None or str(raw_batch).strip() == "") else max(1, int(raw_batch))
        cache_model = bool(body.get("cache_model", False))
        torch_compile = bool(body.get("torch_compile", False))
        torch_compile_mode = str(body.get("torch_compile_mode") or "default").strip()
        raw_vae_tiled = body.get("vae_tiled")
        vae_tiled = None if raw_vae_tiled is None else bool(raw_vae_tiled)

        # Resolve source video path
        src_path = _resolve_video_url_to_path(video_url)

        if not src_path or not os.path.isfile(src_path):
            _send_json(handler, {"ok": False, "error": "Quellvideo wurde nicht gefunden."}, status=404)
            return True

        if upscale_engine in ("seedvr2", "relayvsr", "recavsr") and not _get_comfy().is_alive():
            _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
            return True

        active_job["is_running"] = True
        active_job["type"] = "upscale"
        active_job["stage"] = f"Initialisiere {upscale_engine.upper()} Upscaling ({upscale_target.upper()})..."
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["total_segments"] = 1
        active_job["current_segment"] = 1
        active_job["progress_pct"] = 2
        active_job["start_time"] = time.time()
        active_job["elapsed_sec"] = 0
        active_job["duration_formatted"] = ""

        t = threading.Thread(
            target=_upscale_video_worker,
            args=(src_path, upscale_engine, upscale_target, dit_model, blocks_to_swap, batch_size, cache_model, torch_compile, torch_compile_mode, vae_tiled),
            daemon=True,
        )
        t.start()
        _send_json(handler, {
            "ok": True,
            "message": f"Video-Upscaling ({upscale_engine.upper()} -> {upscale_target.upper()}) gestartet.",
        })
        return True

    elif path == "/api/video/render_lipsync":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True

        portrait_ref = body.get("portrait_image", "")
        second_ref = body.get("second_image", "")
        audio_ref = body.get("audio_file", "")

        portrait_path = resolve_image_file(portrait_ref)
        second_path = resolve_image_file(second_ref)
        audio_path = resolve_audio_file(audio_ref)

        if not portrait_path or not os.path.isfile(portrait_path):
            _send_json(handler, {"ok": False, "error": msg_portrait_required()}, status=400)
            return True
        if not audio_path or not os.path.isfile(audio_path):
            _send_json(handler, {"ok": False, "error": msg_audio_required()}, status=400)
            return True

        title = body.get("title", "")
        prompt = body.get("prompt", "")
        cut_instruction = body.get("cut_instruction", "")
        start_time = float(body.get("start_time", 0.0))
        duration = float(body.get("duration", 10.0))
        resolution = body.get("resolution", "480p")
        fps = int(body.get("fps", 24))
        seed = int(body.get("seed", 424242))
        visual_strength = float(body.get("visual_strength", 0.99))
        use_demucs = bool(body.get("use_demucs", False))
        use_captions = bool(body.get("use_captions", False))
        captions_text = body.get("captions_text", "")
        subject_name = body.get("subject_name", "")
        dialogue_text = body.get("dialogue_text", "")
        dialogue_lang = body.get("dialogue_lang", "German")
        music_style = body.get("music_style", "")
        camera_preset = body.get("camera_preset", "")
        align_to_activity_gap = bool(body.get("align_to_activity_gap", True))
        engine = body.get("engine", "comfyui" if _get_comfy().is_alive() else "animatic")

        bgm_ref = body.get("bgm_file", "")
        bgm_path = resolve_audio_file(bgm_ref) if bgm_ref else None
        bgm_volume = float(body.get("bgm_volume", 0.25))
        turbo = bool(body.get("turbo", True))

        if engine == "comfyui" and not _get_comfy().is_alive():
            _send_json(handler, {
                "ok": False,
                "error": msg_comfy_offline()
            }, status=400)
            return True

        active_job["is_running"] = True
        active_job["type"] = "lipsync"
        active_job["stage"] = "Initialisiere Lipsync-Generierung..."
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = time.time()
        active_job["progress_pct"] = 0
        active_job["elapsed_sec"] = 0
        active_job["duration_formatted"] = ""

        plato_key = str(body.get("plato_key", "") or "").strip()
        lipsync_backend = str(body.get("lipsync_backend", "auto") or "auto").strip().lower()
        t = threading.Thread(
            target=_render_lipsync_worker,
            args=(
                portrait_path,
                second_path,
                audio_path,
                title,
                prompt,
                cut_instruction,
                start_time,
                duration,
                resolution,
                fps,
                seed,
                visual_strength,
                use_demucs,
                use_captions,
                captions_text,
                engine,
                subject_name,
                dialogue_text,
                dialogue_lang,
                music_style,
                camera_preset,
                align_to_activity_gap,
                bgm_path,
                bgm_volume,
                turbo,
                plato_key,
                lipsync_backend,
            ),
            daemon=True,
        )
        t.start()
        _send_json(handler, {"ok": True, "message": "Lipsync-Rendering gestartet.", "engine": engine, "lipsync_backend": lipsync_backend})
        return True

    elif path == "/api/video/transcribe_audio":
        audio_ref = body.get("audio_file", "")
        audio_path = resolve_audio_file(audio_ref)
        if not audio_path or not os.path.isfile(audio_path):
            _send_json(handler, {"ok": False, "error": "Bitte zuerst eine Audiodatei hochladen."}, status=400)
            return True
        start_time = float(body.get("start_time", 0.0))
        duration = float(body.get("duration", 15.0))
        language = body.get("language", "German")
        ok_tr, res_tr = transcribe_audio_local(audio_path, start_time, duration, language)
        if ok_tr:
            try:
                parsed_res = json.loads(res_tr)
                _send_json(handler, {"ok": True, **parsed_res})
            except Exception:
                _send_json(handler, {"ok": True, "text": res_tr, "srt": "", "segments": []})
        else:
            _send_json(handler, {"ok": False, "error": res_tr}, status=400)
        return True

    elif path == "/api/video/ai/storyboard_assistant":
        idea = body.get("idea", "")
        shot_count = int(body.get("shot_count", 4))
        vibe = body.get("vibe", "cinematic")

        storyboard, provider = generate_ai_storyboard_director(idea, shot_count, vibe, load_config())
        _send_json(handler, {"ok": True, "storyboard": storyboard, "provider": provider})
        return True

    elif path == "/api/video/ai/analyze_image":
        img_ref = str(body.get("image_url", "")).strip()
        img_path = resolve_image_file(img_ref)
        if not img_path or not os.path.isfile(img_path):
            _send_json(handler, {"ok": False, "error": "Bilddatei nicht gefunden."}, status=400)
            return True
        prompt_res, prov_used = analyze_image_prompt(img_path, load_config())
        if not prompt_res:
            _send_json(handler, {
                "ok": False,
                "error": "Kein VLM-Modell (Ollama Vision oder Gemini API Key) verfügbar.",
            }, status=400)
            return True
        _send_json(handler, {"ok": True, "prompt": prompt_res, "provider": prov_used})
        return True

    elif path == "/api/video/h3_twopass/draft":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True
        if not _get_comfy().is_alive():
            _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
            return True

        title = str(body.get("title") or "").strip()
        prompt = str(body.get("prompt") or "").strip()
        dialogue_text = str(body.get("dialogue_text") or body.get("dialogue") or "").strip()
        dialogue_lang = str(body.get("dialogue_lang") or "German").strip()
        image_mode = str(body.get("image_mode") or "first_frame").strip().lower()
        first_frame = resolve_image_file(body.get("first_frame"))
        last_frame = resolve_image_file(body.get("last_frame"))
        if dialogue_text:
            try:
                from .video_comfy import format_h3_structured_prompt
                prompt = format_h3_structured_prompt(
                    visual_prompt=prompt,
                    has_first_image=bool(first_frame),
                    has_second_image=bool(last_frame),
                    dialogue_text=dialogue_text,
                    dialogue_lang=dialogue_lang,
                    is_reference_image=(image_mode == "reference"),
                )
            except Exception:
                prompt = f"{prompt} <d>[{dialogue_lang}] {dialogue_text}</d>".strip()

        resolution = str(body.get("resolution") or "480p").strip()
        width, height = _h3tp_resolution_dims(resolution)
        fps = max(1, min(60, int(body.get("fps") or 24)))
        duration = max(0.5, min(60.0, float(body.get("duration") or 4.0)))
        seed = int(body.get("seed") if body.get("seed") is not None else 424242)
        turbo = bool(body.get("turbo", True))
        turbo_mode = str(body.get("turbo_mode") or "").strip()
        preview_crf = max(0, min(51, int(body.get("preview_crf") if body.get("preview_crf") is not None else 26)))
        steps_raw = body.get("steps")
        steps_override = int(steps_raw) if steps_raw not in (None, "", 0, "0") else None
        plato_key = str(body.get("plato_key") or "").strip()
        refpacks = body.get("refpacks") or []
        h3_chunk_ffn = bool(body.get("h3_chunk_ffn", False))
        h3_fused_mod = bool(body.get("h3_fused_mod", False))
        source_mode = str(body.get("source_mode") or "quick").strip().lower()
        if source_mode not in ("quick", "morph", "longclip"):
            source_mode = "quick"
        morph_mode = bool(body.get("morph_mode", False)) or (source_mode == "morph")
        lora_strength = max(0.0, min(1.5, float(body.get("lora_strength") if body.get("lora_strength") is not None else 0.85)))
        end_hold = max(0.0, min(5.0, float(body.get("end_hold") or 0.0)))
        audio_file = str(body.get("audio_file") or "").strip()
        audio_start = max(0.0, float(body.get("audio_start") or 0.0))
        audio_volume = max(0.0, min(2.0, float(body.get("audio_volume") if body.get("audio_volume") is not None else 1.0)))
        audio_mode = str(body.get("audio_mode") or "native").strip().lower()
        project_dir = str(body.get("project_dir") or "").strip()
        profile = str(body.get("profile") or "").strip().lower()
        dp_cfg_draft = _get_comfy().get_h3_d_premium_profile(profile)
        if dp_cfg_draft:
            profile = _get_comfy().normalize_h3_d_premium_profile(profile)
            if resolution.lower() in ("2k", "1080p", "fhd") or (width >= 1280 and height >= 704):
                width, height = _get_comfy().compute_h3_d_premium_pass1_dims(width, height)
            elif width < 960 and height < 544:
                width, height = 960, 544
            if steps_override is None:
                steps_override = int(dp_cfg_draft["pass1_steps"])
            turbo = True

        extra_lora = None
        if morph_mode:
            extra_lora = _get_comfy().resolve_morph_lora()
            if not extra_lora:
                _send_json(handler, {
                    "ok": False,
                    "missing_tier": "morph_lora",
                    "error": "Die Morph-LoRA (animatediff_style_h3.safetensors, 0.16 GB) fehlt in ComfyUI.",
                }, status=400)
                return True

        raw_id = body.get("draft_id") or f"tp_{int(time.time())}_{random.randint(100, 999)}"
        draft_id = _sanitize_h3tp_id(raw_id)

        active_job["is_running"] = True
        active_job["type"] = "h3_twopass_draft"
        active_job["stage"] = f"H3 Two-Pass Draft ({draft_id})..."
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = time.time()
        active_job["progress_pct"] = 0
        active_job["elapsed_sec"] = 0
        active_job["duration_formatted"] = ""
        active_job["output_file"] = None

        threading.Thread(
            target=_h3tp_draft_worker,
            kwargs={
                "draft_id": draft_id,
                "title": title or draft_id,
                "prompt": prompt,
                "duration": duration,
                "fps": fps,
                "resolution": resolution,
                "width": width,
                "height": height,
                "seed": seed,
                "first_frame": first_frame,
                "last_frame": last_frame,
                "turbo": turbo,
                "turbo_mode": turbo_mode,
                "refpacks": refpacks,
                "h3_chunk_ffn": h3_chunk_ffn,
                "h3_fused_mod": h3_fused_mod,
                "plato_key": plato_key,
                "image_mode": image_mode,
                "preview_crf": preview_crf,
                "steps_override": steps_override,
                "source_mode": source_mode,
                "extra_lora": extra_lora,
                "extra_lora_strength": lora_strength,
                "end_hold": end_hold,
                "audio_file": audio_file,
                "audio_start": audio_start,
                "audio_volume": audio_volume,
                "audio_mode": audio_mode,
                "profile": profile,
                "project_dir": project_dir,
            },
            daemon=True,
        ).start()
        _send_json(handler, {"ok": True, "draft_id": draft_id, "message": "Two-Pass Draft gestartet."})
        return True

    elif path == "/api/video/h3_twopass/finalize":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True
        if not _get_comfy().is_alive():
            _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
            return True

        draft_id = _sanitize_h3tp_id(body.get("draft_id") or "")
        meta = _load_h3tp_meta(draft_id)
        if not meta:
            _send_json(handler, {"ok": False, "error": f"Draft '{draft_id}' nicht gefunden."}, status=404)
            return True
        latent_path = os.path.join(_h3tp_draft_dir(draft_id), "pass1.latent")
        if not os.path.isfile(latent_path):
            _send_json(handler, {"ok": False, "error": f"Pass-1-Latent für '{draft_id}' fehlt."}, status=404)
            return True

        denoise = max(0.05, min(1.0, float(body.get("denoise") if body.get("denoise") is not None else 0.45)))
        upscale_scale = max(1.0, min(2.0, float(body.get("upscale_scale") if body.get("upscale_scale") is not None else 1.0)))
        use_latent_upscaler = bool(body.get("use_latent_upscaler", True))
        latent_upscaler_engine = str(body.get("latent_upscaler_engine") or "auto").strip().lower()
        crf = max(0, min(51, int(body.get("crf") if body.get("crf") is not None else 19)))
        keep_draft_audio = bool(body.get("keep_draft_audio", False))
        steps_raw = body.get("steps")
        steps_override = int(steps_raw) if steps_raw not in (None, "", 0, "0") else None
        seed = int(body.get("seed") if body.get("seed") not in (None, "") else meta.get("seed", 424242))
        prompt = str(body.get("prompt") if body.get("prompt") not in (None, "") else meta.get("prompt", "")).strip()
        plato_key = str(body.get("plato_key") if body.get("plato_key") is not None else meta.get("plato_key", "")).strip()
        project_dir = str(body.get("project_dir") if body.get("project_dir") not in (None, "") else meta.get("project_dir", "")).strip()
        profile = str(body.get("profile") if body.get("profile") is not None else meta.get("profile", "")).strip().lower()
        dp_cfg_fin = _get_comfy().get_h3_d_premium_profile(profile)
        if dp_cfg_fin:
            profile = _get_comfy().normalize_h3_d_premium_profile(profile)
            if body.get("denoise") in (None, ""):
                denoise = float(dp_cfg_fin["pass2_denoise"])
            if body.get("upscale_scale") in (None, ""):
                upscale_scale = float(dp_cfg_fin["upscale_scale"])
            if body.get("crf") in (None, ""):
                crf = int(dp_cfg_fin["crf"])
            if steps_override is None:
                steps_override = int(dp_cfg_fin["pass2_steps"])

        active_job["is_running"] = True
        active_job["type"] = "h3_twopass_finalize"
        active_job["stage"] = f"H3 Two-Pass Finalize ({draft_id})..."
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = time.time()
        active_job["progress_pct"] = 0
        active_job["elapsed_sec"] = 0
        active_job["duration_formatted"] = ""
        active_job["output_file"] = None

        threading.Thread(
            target=_h3tp_finalize_worker,
            kwargs={
                "draft_id": draft_id,
                "meta": meta,
                "latent_path": latent_path,
                "prompt": prompt,
                "seed": seed,
                "denoise": denoise,
                "steps_override": steps_override,
                "upscale_scale": upscale_scale,
                "use_latent_upscaler": use_latent_upscaler,
                "latent_upscaler_engine": latent_upscaler_engine,
                "crf": crf,
                "keep_draft_audio": keep_draft_audio,
                "plato_key": plato_key,
                "profile": profile,
                "project_dir": project_dir,
            },
            daemon=True,
        ).start()
        _send_json(handler, {"ok": True, "draft_id": draft_id, "message": "Two-Pass Finalize gestartet."})
        return True

    elif path == "/api/video/h3_twopass/redecode":
        if active_job["is_running"]:
            _send_json(handler, {"ok": False, "error": msg_job_running()}, status=400)
            return True
        if not _get_comfy().is_alive():
            _send_json(handler, {"ok": False, "error": msg_comfy_offline()}, status=400)
            return True

        draft_id = _sanitize_h3tp_id(body.get("draft_id") or "")
        meta = _load_h3tp_meta(draft_id)
        if not meta:
            _send_json(handler, {"ok": False, "error": f"Draft '{draft_id}' nicht gefunden."}, status=404)
            return True
        latent_path = os.path.join(_h3tp_draft_dir(draft_id), "pass1.latent")
        if not os.path.isfile(latent_path):
            _send_json(handler, {"ok": False, "error": f"Pass-1-Latent für '{draft_id}' fehlt."}, status=404)
            return True

        crf = max(0, min(51, int(body.get("crf") if body.get("crf") is not None else 16)))
        fps = float(body.get("fps") if body.get("fps") not in (None, "") else meta.get("fps", 24.0))
        plato_key = str(body.get("plato_key") if body.get("plato_key") is not None else meta.get("plato_key", "")).strip()

        active_job["is_running"] = True
        active_job["type"] = "h3_twopass_redecode"
        active_job["stage"] = f"H3 Two-Pass Redecode ({draft_id})..."
        active_job["error"] = None
        active_job["cancel_requested"] = False
        active_job["start_time"] = time.time()
        active_job["progress_pct"] = 0
        active_job["elapsed_sec"] = 0
        active_job["duration_formatted"] = ""
        active_job["output_file"] = None

        threading.Thread(
            target=_h3tp_redecode_worker,
            kwargs={
                "draft_id": draft_id,
                "meta": meta,
                "latent_path": latent_path,
                "fps": fps,
                "crf": crf,
                "plato_key": plato_key,
            },
            daemon=True,
        ).start()
        _send_json(handler, {"ok": True, "draft_id": draft_id, "message": "VAE-Redecode gestartet."})
        return True

    elif path == "/api/video/h3_twopass/delete":
        draft_id = _sanitize_h3tp_id(body.get("draft_id") or "")
        if not draft_id:
            _send_json(handler, {"ok": False, "error": "draft_id fehlt."}, status=400)
            return True
        delete_outputs = bool(body.get("delete_outputs", False))
        ok_del, freed_bytes = _delete_h3tp_draft(draft_id, delete_outputs=delete_outputs)
        if not ok_del:
            _send_json(handler, {"ok": False, "error": f"Draft '{draft_id}' nicht gefunden."}, status=404)
            return True
        _send_json(handler, {
            "ok": True,
            "draft_id": draft_id,
            "freed_bytes": freed_bytes,
            "storage": _get_h3tp_storage_stats(),
        })
        return True

    elif path == "/api/video/h3_twopass/cleanup":
        max_age_days = body.get("max_age_days")
        keep_latest = body.get("keep_latest")
        max_age_val = float(max_age_days) if max_age_days not in (None, "") else None
        keep_val = int(keep_latest) if keep_latest not in (None, "") else None
        delete_all = bool(body.get("delete_all", False))
        result = _cleanup_h3tp_drafts(
            max_age_days=max_age_val,
            keep_latest=keep_val,
            delete_all=delete_all,
        )
        _send_json(handler, {
            "ok": True,
            **result,
            "storage": _get_h3tp_storage_stats(),
        })
        return True

    elif path == "/api/video/h3_scenes/check_predecessor":
        project_id = str(body.get("project") or "default").strip()
        scene_index = int(body.get("scene_index") or 1)
        check = _check_h3sc_predecessor(project_id, scene_index)
        _send_json(handler, {"ok": bool(check.get("ok")), **check})
        return True

    elif path == "/api/video/h3_scenes/save_meta":
        project_id = str(body.get("project") or "default").strip()
        scene_index = int(body.get("scene_index") or 1)
        meta_in = body.get("meta") if isinstance(body.get("meta"), dict) else {}
        saved = _save_h3sc_scene_meta(project_id, scene_index, meta_in)
        _send_json(handler, {"ok": True, "project": _sanitize_h3sc_id(project_id), "meta": saved})
        return True

    elif path == "/api/video/h3_scenes/select_take":
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        scene_index = max(1, int(body.get("scene_index") or 1))
        take_id = int(body.get("take_id") or 0)
        if take_id <= 0:
            _send_json(handler, {"ok": False, "error": "Ungültige take_id."}, status=400)
            return True
        ok_sel, sel_res = _h3sc_select_take(project_id, scene_index, take_id)
        if not ok_sel:
            _send_json(handler, {"ok": False, "error": str(sel_res)}, status=404)
            return True
        _send_json(handler, {"ok": True, "project": project_id, "scene_index": scene_index, "active_take": take_id, "meta": sel_res})
        return True

    elif path == "/api/video/h3_scenes/rebuild_draft_chain":
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        master_audio = str(body.get("master_audio") or "").strip()
        master_audio_start = float(body.get("master_audio_start", 0.0) or 0.0)
        out_path = _h3sc_rebuild_draft_chain(project_id, master_audio=master_audio, master_audio_start=master_audio_start)
        if not out_path or not os.path.isfile(out_path):
            _send_json(handler, {"ok": False, "error": "Mindestens 2 getrimmte Draft-Clips erforderlich."}, status=400)
            return True
        name = os.path.basename(out_path)
        mt = int(os.path.getmtime(out_path))
        paths = _h3sc_paths(project_id, create=False)
        url = (
            f"/api/video/h3_scenes/file?project={urllib.parse.quote(project_id)}&kind=draft&name={urllib.parse.quote(name)}&v={mt}"
            if bool(paths.get("custom"))
            else f"/api/video/output/{urllib.parse.quote(name)}?v={mt}"
        )
        _send_json(handler, {"ok": True, "project": project_id, "output_file": name, "draft_chain_url": url})
        return True

    elif path == "/api/video/h3_scenes/delete_take":
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        scene_index = max(1, int(body.get("scene_index") or 1))
        take_id = int(body.get("take_id") or 0)
        if take_id <= 0:
            _send_json(handler, {"ok": False, "error": "Ungültige take_id."}, status=400)
            return True
        ok_del, del_res = _h3sc_delete_take(project_id, scene_index, take_id)
        if not ok_del:
            err_msg = str(del_res)
            status = 409 if "SCENE_APPROVED" in err_msg else (404 if "nicht gefunden" in err_msg else 400)
            _send_json(handler, {"ok": False, "error": err_msg}, status=status)
            return True
        _send_json(handler, {"ok": True, "project": project_id, "scene_index": scene_index, "deleted_take": take_id, "active_take": int(del_res.get("active_take") or 0), "meta": del_res})
        return True

    elif path == "/api/video/h3_scenes/delete_scene":
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        scene_index = max(1, int(body.get("scene_index") or 0))
        if scene_index <= 0:
            _send_json(handler, {"ok": False, "error": "Ungültige scene_index."}, status=400)
            return True
        ok_del, del_res = _h3sc_delete_scene(project_id, scene_index)
        if not ok_del:
            err_msg = str(del_res)
            status = 409 if "SCENE_APPROVED" in err_msg else (404 if "nicht gefunden" in err_msg else 400)
            _send_json(handler, {"ok": False, "error": err_msg}, status=status)
            return True
        _send_json(handler, {"ok": True, **del_res})
        return True

    elif path == "/api/video/h3_scenes/set_approved":
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        bulk_mode = str(body.get("mode") or "").strip().lower()
        scene_indices_in = body.get("scene_indices") if isinstance(body.get("scene_indices"), list) else None
        if bulk_mode in ("all", "none", "range") or scene_indices_in is not None:
            all_scenes = _list_h3sc_scenes(project_id)
            if not all_scenes:
                _send_json(handler, {"ok": False, "error": f"Keine Szenen für Projekt '{project_id}' gefunden."}, status=404)
                return True
            approved_count = 0
            updated_count = 0
            if bulk_mode == "range":
                from_idx = max(1, int(body.get("from_scene") or 1))
                to_idx = max(from_idx, int(body.get("to_scene") or from_idx))
                for m in all_scenes:
                    idx = max(1, int(m.get("scene_index") or 0))
                    val = from_idx <= idx <= to_idx
                    if val:
                        approved_count += 1
                    if bool(m.get("approved")) != val:
                        _save_h3sc_scene_meta(project_id, idx, {"approved": val})
                        updated_count += 1
            elif bulk_mode in ("all", "none"):
                val = bulk_mode == "all"
                for m in all_scenes:
                    idx = max(1, int(m.get("scene_index") or 0))
                    if val:
                        approved_count += 1
                    if bool(m.get("approved")) != val:
                        _save_h3sc_scene_meta(project_id, idx, {"approved": val})
                        updated_count += 1
            else:
                wanted = {int(x) for x in scene_indices_in if str(x).strip().lstrip("-").isdigit()}
                val = bool(body.get("approved", True))
                for m in all_scenes:
                    idx = max(1, int(m.get("scene_index") or 0))
                    new_val = val if idx in wanted else bool(m.get("approved"))
                    if new_val:
                        approved_count += 1
                    if idx in wanted and bool(m.get("approved")) != val:
                        _save_h3sc_scene_meta(project_id, idx, {"approved": val})
                        updated_count += 1
            _send_json(handler, {
                "ok": True,
                "project": project_id,
                "mode": bulk_mode or "indices",
                "total": len(all_scenes),
                "approved_count": approved_count,
                "updated_count": updated_count,
            })
            return True

        scene_index = max(1, int(body.get("scene_index") or 1))
        approved = bool(body.get("approved", False))
        existing_meta = _load_h3sc_scene_meta(project_id, scene_index)
        if not existing_meta:
            _send_json(handler, {"ok": False, "error": f"Szene #{scene_index} nicht gefunden."}, status=404)
            return True
        saved = _save_h3sc_scene_meta(project_id, scene_index, {"approved": approved})
        _send_json(handler, {"ok": True, "project": project_id, "scene_index": scene_index, "approved": approved, "meta": saved})
        return True

    elif path == "/api/video/h3_scenes/seam_preview":
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        scene_index = max(1, int(body.get("scene_index") or 1))
        half_sec = max(0.5, min(4.0, float(body.get("half_sec") or 1.5)))
        ok_seam, seam_res = _h3sc_build_seam_preview(project_id, scene_index, half_sec=half_sec)
        if not ok_seam:
            _send_json(handler, {"ok": False, "error": str(seam_res)}, status=400)
            return True
        _send_json(handler, {"ok": True, "project": project_id, **seam_res})
        return True

    elif path == "/api/video/h3_scenes/reroll_scene":
        if active_job.get("is_running"):
            _send_json(handler, {"ok": False, "error": "Ein Video-Render läuft bereits."}, status=409)
            return True
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        scene_index = max(1, int(body.get("scene_index") or 1))
        existing_meta = _load_h3sc_scene_meta(project_id, scene_index) or {}
        if existing_meta.get("approved") and not bool(body.get("force", False)):
            _send_json(handler, {"ok": False, "error": f"SCENE_APPROVED: Szene #{scene_index} ist freigegeben (erst entsperren)."}, status=409)
            return True
        scene_in = body.get("scene") if isinstance(body.get("scene"), dict) else {}
        eff_from_prev = bool(scene_in.get("from_prev") if "from_prev" in scene_in else existing_meta.get("from_prev", scene_index > 1))
        raw_ff = scene_in.get("first_frame")
        if raw_ff is not None:
            eff_ff = str(raw_ff or "")
        elif eff_from_prev:
            eff_ff = str(existing_meta.get("first_frame") or "")
        else:
            prev_meta_ff = str(existing_meta.get("first_frame") or "")
            eff_ff = "" if "anchor_prev" in os.path.basename(prev_meta_ff).lower() else prev_meta_ff
        merged_scene = {
            "scene_index": scene_index,
            "id": scene_index,
            "title": str(scene_in.get("title") or existing_meta.get("title") or f"Scene {scene_index}"),
            "prompt": str(scene_in.get("prompt") or existing_meta.get("prompt") or "").strip(),
            "duration": float(scene_in.get("duration") or existing_meta.get("duration") or 5.0),
            "image_mode": str(scene_in.get("image_mode") or existing_meta.get("image_mode") or "first_frame"),
            "first_frame": eff_ff,
            "last_frame": str(scene_in.get("last_frame") if scene_in.get("last_frame") is not None else (existing_meta.get("last_frame") or "")),
            "audio_file": str(scene_in.get("audio_file") if scene_in.get("audio_file") is not None else ""),
            "audio_start": scene_in.get("audio_start"),
            "from_prev": eff_from_prev,
        }
        if not merged_scene["prompt"]:
            _send_json(handler, {"ok": False, "error": f"Szene #{scene_index} hat keinen Prompt."}, status=400)
            return True
        resolution = str(body.get("resolution") or existing_meta.get("resolution") or "480p").strip().lower()
        width, height = _h3tp_resolution_dims(resolution)
        fps = max(1, int(body.get("fps") or existing_meta.get("fps") or 24))
        turbo_mode = str(body.get("turbo_mode") or existing_meta.get("turbo_mode") or "turbo").strip().lower()
        turbo = turbo_mode != "quality"
        base_seed = int(body.get("seed") if body.get("seed") is not None else (existing_meta.get("seed") or 424242))
        random_seed = bool(body.get("random_seed", True))
        overlap_frames = max(0, min(65, int(body.get("overlap_frames", existing_meta.get("overlap_frames", 13)) if body.get("overlap_frames") is not None else existing_meta.get("overlap_frames", 13))))
        preview_crf = max(12, min(32, int(body.get("preview_crf", 24) if body.get("preview_crf") is not None else 24)))
        steps_override_raw = body.get("steps_override")
        steps_override = int(steps_override_raw) if steps_override_raw not in (None, "", 0, "0") else None
        plato_key = str(body.get("plato_key") or existing_meta.get("plato_key") or "").strip()
        h3_chunk_ffn = bool(body.get("h3_chunk_ffn", False))
        h3_fused_mod = bool(body.get("h3_fused_mod", False))
        raw_rp = body.get("refpacks") if body.get("refpacks") is not None else (existing_meta.get("refpacks") or [])
        refpacks = _normalize_refpacks(raw_rp) if callable(globals().get("_normalize_refpacks")) else (raw_rp if isinstance(raw_rp, list) else [])
        master_audio = str(body.get("master_audio") or "").strip()
        master_audio_start = float(body.get("master_audio_start", 0.0) or 0.0)
        master_audio_isolate_vocals = bool(body.get("master_audio_isolate_vocals", False))
        profile_sc_draft = str(body.get("profile") or "").strip().lower()
        dp_cfg_sc_draft = _get_comfy().get_h3_d_premium_profile(profile_sc_draft)
        if dp_cfg_sc_draft:
            profile_sc_draft = _get_comfy().normalize_h3_d_premium_profile(profile_sc_draft)
            if steps_override is None:
                steps_override = int(dp_cfg_sc_draft["pass1_steps"])
            turbo = True
        ok_ma, ma_err = _h3sc_validate_master_audio(master_audio)
        if not ok_ma:
            _send_json(handler, {"ok": False, "error": ma_err}, status=400)
            return True
        project_dir = str(body.get("project_dir") or "").strip()
        if project_dir:
            _save_h3sc_project_config(project_id, {"project_dir": project_dir})
        else:
            project_dir = str(_load_h3sc_project_config(project_id).get("project_dir") or "")

        active_job.update({
            "is_running": True,
            "cancel_requested": False,
            "mode": "h3sc_draft",
            "progress_pct": 1,
            "stage": f"Starte Reroll für Szene #{scene_index}...",
            "error": "",
            "warning": "",
            "output_file": "",
            "elapsed_sec": 0,
            "duration_formatted": "",
        })
        threading.Thread(
            target=_h3sc_render_draft_worker,
            kwargs={
                "project_id": project_id,
                "scenes": [merged_scene],
                "resolution": resolution,
                "width": width,
                "height": height,
                "fps": fps,
                "turbo": turbo,
                "turbo_mode": turbo_mode,
                "base_seed": base_seed,
                "random_seed": random_seed,
                "overlap_frames": overlap_frames,
                "preview_crf": preview_crf,
                "steps_override": steps_override,
                "plato_key": plato_key,
                "h3_chunk_ffn": h3_chunk_ffn,
                "h3_fused_mod": h3_fused_mod,
                "refpacks": refpacks,
                "stitch_preview": True,
                "master_audio": master_audio,
                "master_audio_start": master_audio_start,
                "master_audio_isolate_vocals": master_audio_isolate_vocals,
                "project_dir": project_dir,
                "profile": profile_sc_draft,
            },
            daemon=True,
        ).start()
        _send_json(handler, {"ok": True, "project": project_id, "scene_index": scene_index, "resolution": resolution})
        return True

    elif path == "/api/video/h3_scenes/pick_folder":
        initial = str(body.get("initial") or "").strip()
        picked = _pick_folder_dialog(initial)
        discovered = ""
        synced_scenes = 0
        if picked and os.path.isdir(picked):
            sync_res = _h3sc_sync_dir_to_local(picked)
            if sync_res.get("found"):
                discovered = str(sync_res.get("project_id") or "")
                synced_scenes = int(sync_res.get("remote_scene_count") or sync_res.get("synced_scenes") or 0)
        _send_json(handler, {
            "ok": bool(picked),
            "path": picked or "",
            "discovered_project": discovered,
            "synced_scenes": synced_scenes,
        })
        return True

    elif path == "/api/video/h3_scenes/open_path":
        raw_proj = str(body.get("project") or "default").strip()
        raw_dir = str(body.get("project_dir") or "").strip()
        kind = str(body.get("kind") or "root").strip().lower()
        if kind not in ("root", "drafts", "finals", "latents", "meta"):
            _send_json(handler, {"ok": False, "error": "Ungültiger Ordner-Typ."}, status=400)
            return True
        safe_pid = _sanitize_h3sc_id(raw_proj)
        p_cfg = _load_h3sc_project_config(safe_pid)
        effective_dir = raw_dir if raw_dir else str(p_cfg.get("project_dir") or "").strip()
        paths = _h3sc_paths(safe_pid, project_dir=effective_dir, create=False)
        target = _h3sc_project_dir(safe_pid, create=False) if kind == "meta" else str(paths.get(kind) or "")
        if not target:
            _send_json(handler, {"ok": False, "error": "Pfad konnte nicht ermittelt werden."}, status=400)
            return True
        try:
            if not os.path.isdir(target):
                # Only auto-create if parent exists (avoid silently creating bogus drives)
                parent = os.path.dirname(os.path.abspath(target))
                if not os.path.isdir(parent) and kind != "meta":
                    _send_json(handler, {"ok": False, "error": f"Ordner existiert noch nicht: {target}"}, status=404)
                    return True
                os.makedirs(target, exist_ok=True)
            if sys.platform == "win32":
                os.startfile(os.path.realpath(target))
            else:
                subprocess.Popen(["xdg-open", os.path.realpath(target)])
            _send_json(handler, {"ok": True, "path": os.path.realpath(target)})
        except Exception as ex:
            _send_json(handler, {"ok": False, "error": str(ex)}, status=500)
        return True

    elif path == "/api/video/h3_scenes/delete_project":
        import shutil
        raw_proj = str(body.get("project") or "").strip()
        if not raw_proj:
            _send_json(handler, {"ok": False, "error": "Kein Projektname angegeben."}, status=400)
            return True
        proj = _sanitize_h3sc_id(raw_proj)
        root_abs = os.path.abspath(_h3sc_root())
        target_abs = os.path.abspath(os.path.join(root_abs, proj))
        if target_abs == root_abs or os.path.commonpath([root_abs, target_abs]) != root_abs:
            _send_json(handler, {"ok": False, "error": "Ungültiger Projektpfad."}, status=400)
            return True
        if not os.path.isdir(target_abs):
            _send_json(handler, {"ok": False, "error": f"Projekt '{proj}' nicht gefunden."}, status=404)
            return True
        try:
            shutil.rmtree(target_abs)
            _send_json(handler, {"ok": True, "project": proj})
        except Exception as ex:
            _send_json(handler, {"ok": False, "error": f"Löschen fehlgeschlagen: {ex}"}, status=500)
        return True

    elif path == "/api/video/h3_scenes/render_draft":
        if active_job.get("is_running"):
            _send_json(handler, {"ok": False, "error": "Ein Video-Render läuft bereits."}, status=409)
            return True
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        scenes_in = body.get("scenes") if isinstance(body.get("scenes"), list) else []
        if not scenes_in:
            _send_json(handler, {"ok": False, "error": "Keine Szenen übergeben."}, status=400)
            return True
        resolution = str(body.get("resolution") or "480p").strip().lower()
        width, height = _h3tp_resolution_dims(resolution)
        fps = max(1, int(body.get("fps") or 24))
        turbo_mode = str(body.get("turbo_mode") or "turbo").strip().lower()
        turbo = turbo_mode != "quality"
        base_seed = int(body.get("seed") or 424242)
        random_seed = bool(body.get("random_seed", False))
        overlap_frames = max(0, min(65, int(body.get("overlap_frames", 13) if body.get("overlap_frames") is not None else 13)))
        preview_crf = max(12, min(32, int(body.get("preview_crf", 24) if body.get("preview_crf") is not None else 24)))
        steps_override_raw = body.get("steps_override")
        steps_override = int(steps_override_raw) if steps_override_raw not in (None, "", 0, "0") else None
        plato_key = str(body.get("plato_key") or "").strip()
        h3_chunk_ffn = bool(body.get("h3_chunk_ffn", False))
        h3_fused_mod = bool(body.get("h3_fused_mod", False))
        refpacks = _normalize_refpacks(body.get("refpacks") or []) if callable(globals().get("_normalize_refpacks")) else (body.get("refpacks") if isinstance(body.get("refpacks"), list) else [])
        stitch_preview = bool(body.get("stitch_preview", True))
        master_audio = str(body.get("master_audio") or "").strip()
        master_audio_start = float(body.get("master_audio_start", 0.0) or 0.0)
        master_audio_isolate_vocals = bool(body.get("master_audio_isolate_vocals", False))
        profile_sc_draft = str(body.get("profile") or "").strip().lower()
        dp_cfg_sc_draft = _get_comfy().get_h3_d_premium_profile(profile_sc_draft)
        if dp_cfg_sc_draft:
            profile_sc_draft = _get_comfy().normalize_h3_d_premium_profile(profile_sc_draft)
            if steps_override is None:
                steps_override = int(dp_cfg_sc_draft["pass1_steps"])
            turbo = True
        ok_ma, ma_err = _h3sc_validate_master_audio(master_audio)
        if not ok_ma:
            _send_json(handler, {"ok": False, "error": ma_err}, status=400)
            return True
        project_dir = str(body.get("project_dir") or "").strip()
        if project_dir:
            _save_h3sc_project_config(project_id, {"project_dir": project_dir})
        else:
            project_dir = str(_load_h3sc_project_config(project_id).get("project_dir") or "")

        active_job.update({
            "is_running": True,
            "cancel_requested": False,
            "mode": "h3sc_draft",
            "progress_pct": 1,
            "stage": f"Starte H3 Scene Manager Draft ({len(scenes_in)} Szenen)...",
            "error": "",
            "warning": "",
            "output_file": "",
            "elapsed_sec": 0,
            "duration_formatted": "",
        })
        threading.Thread(
            target=_h3sc_render_draft_worker,
            kwargs={
                "project_id": project_id,
                "scenes": scenes_in,
                "resolution": resolution,
                "width": width,
                "height": height,
                "fps": fps,
                "turbo": turbo,
                "turbo_mode": turbo_mode,
                "base_seed": base_seed,
                "random_seed": random_seed,
                "overlap_frames": overlap_frames,
                "preview_crf": preview_crf,
                "steps_override": steps_override,
                "plato_key": plato_key,
                "h3_chunk_ffn": h3_chunk_ffn,
                "h3_fused_mod": h3_fused_mod,
                "refpacks": refpacks,
                "stitch_preview": stitch_preview,
                "master_audio": master_audio,
                "master_audio_start": master_audio_start,
                "master_audio_isolate_vocals": master_audio_isolate_vocals,
                "project_dir": project_dir,
                "profile": profile_sc_draft,
            },
            daemon=True,
        ).start()
        _send_json(handler, {"ok": True, "project": project_id, "count": len(scenes_in), "resolution": resolution})
        return True

    elif path == "/api/video/h3_scenes/finalize":
        if active_job.get("is_running"):
            _send_json(handler, {"ok": False, "error": "Ein Video-Render läuft bereits."}, status=409)
            return True
        project_id = _sanitize_h3sc_id(body.get("project") or "default")
        scene_indices_in = body.get("scene_indices") if isinstance(body.get("scene_indices"), list) else []
        scene_durations_raw = body.get("scene_durations") if isinstance(body.get("scene_durations"), dict) else {}
        scene_durations_in: Dict[int, float] = {}
        for _k, _v in scene_durations_raw.items():
            try:
                _idx = int(_k)
                _dur = float(_v)
                if _idx > 0 and _dur > 0:
                    scene_durations_in[_idx] = _dur
            except (TypeError, ValueError):
                continue
        upscale_scale = max(1.0, min(2.0, float(body.get("upscale_scale", 1.5) or 1.5)))
        denoise = max(0.05, min(1.0, float(body.get("denoise", 0.45) or 0.45)))
        crf = max(0, min(51, int(body.get("crf", 14) if body.get("crf") is not None else 14)))
        steps_override_raw = body.get("steps_override")
        steps_override = int(steps_override_raw) if steps_override_raw not in (None, "", 0, "0") else None
        use_latent_upscaler = bool(body.get("use_latent_upscaler", True))
        latent_upscaler_engine_sc = str(body.get("latent_upscaler_engine") or "auto").strip().lower()
        keep_draft_audio = bool(body.get("keep_draft_audio", True))
        plato_key = str(body.get("plato_key") or "").strip()
        master_audio = str(body.get("master_audio") or "").strip()
        master_audio_start = float(body.get("master_audio_start", 0.0) or 0.0)
        ok_ma_fin, ma_err_fin = _h3sc_validate_master_audio(master_audio)
        if not ok_ma_fin:
            _send_json(handler, {"ok": False, "error": ma_err_fin}, status=400)
            return True
        final_export = str(body.get("final_export") or "original").strip().lower()
        final_upscale_1080p = final_export in ("1080p", "fhd")
        profile_sc_fin = str(body.get("profile") or "").strip().lower()
        dp_cfg_sc_fin = _get_comfy().get_h3_d_premium_profile(profile_sc_fin)
        if dp_cfg_sc_fin:
            profile_sc_fin = _get_comfy().normalize_h3_d_premium_profile(profile_sc_fin)
            if body.get("denoise") in (None, ""):
                denoise = float(dp_cfg_sc_fin["pass2_denoise"])
            if body.get("upscale_scale") in (None, ""):
                upscale_scale = float(dp_cfg_sc_fin["upscale_scale"])
            if body.get("crf") in (None, ""):
                crf = int(dp_cfg_sc_fin["crf"])
            if steps_override is None:
                steps_override = int(dp_cfg_sc_fin["pass2_steps"])
        refpacks_fin = _normalize_refpacks(body.get("refpacks") or []) if callable(globals().get("_normalize_refpacks")) else (body.get("refpacks") if isinstance(body.get("refpacks"), list) else [])
        project_dir_fin = str(body.get("project_dir") or "").strip()
        if project_dir_fin:
            _save_h3sc_project_config(project_id, {"project_dir": project_dir_fin})
        else:
            project_dir_fin = str(_load_h3sc_project_config(project_id).get("project_dir") or "")

        all_scenes = _list_h3sc_scenes(project_id)
        if scene_indices_in:
            wanted = {int(x) for x in scene_indices_in}
            targets = [m for m in all_scenes if int(m.get("scene_index") or 0) in wanted]
        else:
            targets = [m for m in all_scenes if str(m.get("pass1_latent") or "") and os.path.isfile(str(m.get("pass1_latent") or ""))]
        if not targets:
            _send_json(handler, {"ok": False, "error": f"Keine Pass-1-Latents für Projekt '{project_id}' gefunden."}, status=400)
            return True

        active_job.update({
            "is_running": True,
            "cancel_requested": False,
            "mode": "h3sc_finalize",
            "progress_pct": 1,
            "stage": f"Starte H3 Pass-2 Finalize ({len(targets)} Szenen, {upscale_scale:.1f}×)...",
            "error": "",
            "warning": "",
            "output_file": "",
            "elapsed_sec": 0,
            "duration_formatted": "",
        })
        threading.Thread(
            target=_h3sc_finalize_worker,
            kwargs={
                "project_id": project_id,
                "targets": targets,
                "upscale_scale": upscale_scale,
                "denoise": denoise,
                "crf": crf,
                "steps_override": steps_override,
                "use_latent_upscaler": use_latent_upscaler,
                "latent_upscaler_engine": latent_upscaler_engine_sc,
                "keep_draft_audio": keep_draft_audio,
                "plato_key": plato_key,
                "master_audio": master_audio,
                "master_audio_start": master_audio_start,
                "final_upscale_1080p": final_upscale_1080p,
                "refpacks": refpacks_fin,
                "project_dir": project_dir_fin,
                "profile": profile_sc_fin,
                "scene_durations": scene_durations_in,
            },
            daemon=True,
        ).start()
        _send_json(handler, {"ok": True, "project": project_id, "count": len(targets), "upscale_scale": upscale_scale})
        return True

    elif path == "/api/video/ai/continuity_prompt":
        video_ref = str(body.get("video_url") or "").strip()
        img_ref = str(body.get("image_url") or "").strip()
        next_intent = str(body.get("next_scene_prompt") or body.get("next_intent") or "").strip()
        hold_seconds = float(body.get("hold_seconds", 0.5) or 0.5)

        frame_path = ""
        temp_frame = ""
        try:
            if img_ref:
                frame_path = resolve_image_file(img_ref) or ""
            elif video_ref:
                video_path = _resolve_video_url_to_path(video_ref) or ""
                if not video_path or not os.path.isfile(video_path):
                    _send_json(handler, {"ok": False, "error": "Quellvideo nicht gefunden."}, status=400)
                    return True
                temp_frame = os.path.join(DATA_DIR, f"continuity_last_{int(time.time() * 1000)}.png")
                ok_fr, fr_res = extract_last_frame(video_path, temp_frame)
                if not ok_fr or not os.path.isfile(temp_frame):
                    _send_json(handler, {"ok": False, "error": f"Letzter Frame konnte nicht extrahiert werden: {fr_res}"}, status=400)
                    return True
                frame_path = temp_frame

            if not frame_path or not os.path.isfile(frame_path):
                _send_json(handler, {"ok": False, "error": "Bild- oder Videodatei für Continuity-Prompt fehlt."}, status=400)
                return True

            prompt_out, prov_used, tag_info = build_continuation_prompt_from_last_frame(
                last_frame_path=frame_path,
                next_scene_intent=next_intent,
                hold_seconds=hold_seconds,
                cfg=load_config(),
            )
            if not prompt_out:
                _send_json(handler, {
                    "ok": False,
                    "error": "Kein Vision-LLM (Gemini, Ollama Vision oder LM Studio) verfügbar.",
                }, status=400)
                return True
            _send_json(handler, {
                "ok": True,
                "prompt": prompt_out,
                "provider": prov_used,
                "tag_preservation": tag_info,
            })
            return True
        finally:
            if temp_frame and os.path.isfile(temp_frame):
                try:
                    os.remove(temp_frame)
                except Exception:
                    pass

    elif path == "/api/video/ai/reference_describe":
        img_ref = str(body.get("image_url") or "").strip()
        img_path = resolve_image_file(img_ref)
        if not img_path or not os.path.isfile(img_path):
            _send_json(handler, {"ok": False, "error": "Referenzbild nicht gefunden."}, status=400)
            return True
        ref_instruction = (
            "Provide a compact, objective English character/object reference sheet description "
            "for consistent reuse across AI video scenes. Cover apparent age/build, face and hair, "
            "exact clothing/accessories, distinctive colors, and visual style. Do NOT describe "
            "temporary poses or background action. Return ONLY the description text, no markdown."
        )
        desc, prov_used = analyze_image_prompt(img_path, load_config(), custom_instruction=ref_instruction)
        if not desc:
            _send_json(handler, {
                "ok": False,
                "error": "Kein Vision-LLM (Gemini, Ollama Vision oder LM Studio) verfügbar.",
            }, status=400)
            return True
        _send_json(handler, {"ok": True, "description": desc, "provider": prov_used})
        return True

    elif path == "/api/video/ai/timeline_from_lines":
        raw_lines = body.get("lines")
        if isinstance(raw_lines, str):
            lines = [ln.strip() for ln in raw_lines.splitlines() if ln.strip()]
        elif isinstance(raw_lines, list):
            lines = [str(ln).strip() for ln in raw_lines if str(ln).strip()]
        else:
            lines = []
        if not lines:
            _send_json(handler, {"ok": False, "error": "Bitte mindestens eine Lyric-Zeile übergeben."}, status=400)
            return True
        audio_ref = str(body.get("audio_file") or "").strip()
        audio_path = resolve_audio_file(audio_ref) if audio_ref else None
        dur_in = body.get("audio_duration")
        audio_dur = float(dur_in) if dur_in not in (None, "") else None
        min_dur = float(body.get("min_duration", 3.5) or 3.5)
        max_dur = float(body.get("max_duration", 10.0) or 10.0)
        timeline = align_lyrics_timeline(
            lines=lines,
            audio_duration=audio_dur,
            min_dur=min_dur,
            max_dur=max_dur,
            audio_path=audio_path,
        )
        total_dur = round(sum(item["duration"] for item in timeline), 2)
        _send_json(handler, {"ok": True, "timeline": timeline, "total_duration": total_dur})
        return True

    elif path == "/api/video/ai/timeline_from_whisper":
        audio_ref = str(body.get("audio_file") or "").strip()
        audio_path = resolve_audio_file(audio_ref) if audio_ref else None
        if not audio_path or not os.path.isfile(audio_path):
            _send_json(handler, {"ok": False, "error": "Bitte zuerst eine gültige Master-Audio-Datei laden."}, status=400)
            return True
        min_dur = max(1.5, float(body.get("min_duration", 4.0) or 4.0))
        max_dur = max(min_dur, min(10.0, float(body.get("max_duration", 9.0) or 9.0)))
        lang_raw = str(body.get("language") or "").strip().lower()
        language = lang_raw if lang_raw in ("en", "de", "fr", "es", "it", "pt", "nl", "sv", "no", "da", "fi", "is") else None
        try:
            timeline, audio_dur = build_whisper_audio_timeline(
                audio_path=audio_path,
                min_dur=min_dur,
                max_dur=max_dur,
                language=language,
            )
        except ImportError:
            _send_json(handler, {"ok": False, "error": "faster-whisper ist in dieser Installation nicht verfügbar."}, status=400)
            return True
        except Exception as ex_wh:
            _send_json(handler, {"ok": False, "error": f"Whisper-Analyse fehlgeschlagen: {ex_wh}"}, status=500)
            return True
        total_dur = round(sum(item["duration"] for item in timeline), 2)
        _send_json(handler, {
            "ok": True,
            "timeline": timeline,
            "total_duration": total_dur,
            "audio_duration": round(float(audio_dur), 2),
            "engine": "faster-whisper",
        })
        return True

    return False

def _pick_folder_dialog(initial: str = "") -> str:
    """Open a native folder selection dialog (pywebview, PowerShell WinForms, or tkinter)."""
    initial_dir = ""
    if initial:
        if os.path.isdir(initial):
            initial_dir = initial
        else:
            parent = os.path.dirname(initial)
            if parent and os.path.isdir(parent):
                initial_dir = parent

    # 1. Try pywebview native folder dialog when running in desktop window
    try:
        import webview  # type: ignore
        if getattr(webview, "windows", None):
            dialog_type = getattr(getattr(webview, "FileDialog", None), "FOLDER", None) or getattr(webview, "FOLDER_DIALOG", 20)
            kwargs = {"directory": initial_dir} if initial_dir else {}
            res = webview.windows[0].create_file_dialog(dialog_type, **kwargs)
            if res and len(res) > 0:
                return os.path.normpath(str(res[0]))
            return ""
    except Exception:
        pass

    # 2. Fallback on Windows (--browser mode): PowerShell WinForms FolderBrowserDialog
    if sys.platform == "win32":
        env = os.environ.copy()
        env["TA_DIALOG_INIT"] = initial_dir if (initial_dir and os.path.isdir(initial_dir)) else ""
        ps_script = (
            "[System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms') | Out-Null; "
            "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
            "$d.Description = 'Ordner auswählen'; "
            "$d.ShowNewFolderButton = $true; "
            "if ($env:TA_DIALOG_INIT -and (Test-Path -LiteralPath $env:TA_DIALOG_INIT)) { $d.SelectedPath = $env:TA_DIALOG_INIT } "
            "$top = New-Object System.Windows.Forms.Form; $top.TopMost = $true; "
            "if ($d.ShowDialog($top) -eq 'OK') { Write-Output $d.SelectedPath }"
        )
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-STA", "-Command", ps_script],
                text=True,
                env=env,
                creationflags=NO_WINDOW_FLAG,
            ).strip()
            if out and os.path.isdir(out):
                return os.path.normpath(out)
            return ""
        except Exception:
            pass

    # 3. Cross-platform tkinter fallback
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        kwargs = {"title": "Ordner auswählen"}
        if initial_dir:
            kwargs["initialdir"] = initial_dir
        selected = filedialog.askdirectory(**kwargs) or ""
        root.destroy()
        return os.path.normpath(selected) if selected else ""
    except Exception:
        return ""


def _get_upload_search_dirs() -> List[str]:
    """Return current and legacy tA-VideoMaker upload directories."""
    dirs = [UPLOADS_DIR]
    for cand in (
        os.path.join(APP_DIR, "data", "uploads"),
        os.path.join(BUNDLE_DIR, "data", "uploads"),
        os.path.join(APP_DIR, "..", "tA-VideoMaker", "dist", "data", "uploads"),
        os.path.join(APP_DIR, "..", "tA-VideoMaker", "data", "uploads"),
    ):
        abs_c = os.path.abspath(cand)
        if abs_c not in dirs and os.path.isdir(abs_c):
            dirs.append(abs_c)
    return dirs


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


def _get_allowed_media_dirs() -> List[str]:
    """Return directories from which local media files may be resolved."""
    dirs = list(_get_upload_search_dirs())
    out_dir = get_output_dir()
    if out_dir:
        dirs.append(out_dir)
    for d in (
        DATA_DIR,
        os.path.join(APP_DIR, "data") if APP_DIR else "",
        os.path.join(BUNDLE_DIR, "data") if BUNDLE_DIR else "",
        os.path.join(BUNDLE_DIR, "assets") if BUNDLE_DIR else "",
    ):
        if d:
            abs_d = os.path.abspath(d)
            if abs_d not in dirs and os.path.isdir(abs_d):
                dirs.append(abs_d)
    return dirs


def resolve_image_file(img_ref: Optional[str]) -> Optional[str]:
    """Resolves a web URL like /api/video/uploads/abc.png or allowed local path to absolute file path."""
    if not img_ref:
        return None
    for prefix in ("/api/video/uploads/", "/uploads/"):
        if img_ref.startswith(prefix):
            rel = urllib.parse.unquote(img_ref[len(prefix):]).lstrip("/\\")
            for cand_dir in _get_upload_search_dirs():
                p = os.path.abspath(os.path.join(cand_dir, rel))
                if _is_path_within(cand_dir, p) and os.path.isfile(p):
                    return os.path.realpath(p)
    if os.path.isfile(img_ref):
        abs_p = os.path.realpath(os.path.abspath(img_ref))
        if any(_is_path_within(base, abs_p) for base in _get_allowed_media_dirs()):
            return abs_p
    return None


def resolve_audio_file(audio_ref: Optional[str]) -> Optional[str]:
    """Resolves a web URL like /api/video/uploads/song.mp3 or /uploads/song.mp3 or allowed local path to absolute file path."""
    if not audio_ref:
        return None
    for prefix in ("/api/video/uploads/", "/uploads/"):
        if audio_ref.startswith(prefix):
            rel = urllib.parse.unquote(audio_ref[len(prefix):]).lstrip("/\\")
            for cand_dir in _get_upload_search_dirs():
                p = os.path.abspath(os.path.join(cand_dir, rel))
                if _is_path_within(cand_dir, p) and os.path.isfile(p):
                    return os.path.realpath(p)
    if os.path.isfile(audio_ref):
        abs_p = os.path.realpath(os.path.abspath(audio_ref))
        if any(_is_path_within(base, abs_p) for base in _get_allowed_media_dirs()):
            return abs_p
    return None


SOUNDSCAPE_KEYWORDS: Dict[str, List[str]] = {
    "nature_wind_birds.mp3": [
        "natur", "nature", "wald", "forest", "wind", "baum", "tree", "vogel", "bird", "birds",
        "berg", "mountain", "mountains", "alpin", "alpine", "see", "lake", "adler", "eagle",
        "outdoor", "gras", "grass", "wiese", "meadow", "sunset", "sunrise", "sonnenuntergang",
        "sonnenaufgang", "tier", "wildlife", "hügel", "hill", "fluss", "river", "stream",
        "landschaft", "landscape", "wildnis", "wilderness", "herbst", "autumn", "frühling", "spring"
    ],
    "ocean_waves_breeze.mp3": [
        "meer", "ocean", "sea", "ozean", "wasser", "water", "welle", "wellen", "wave", "waves",
        "strand", "beach", "küste", "coast", "coastal", "insel", "island", "surf", "surfen",
        "ufer", "shore", "boot", "boat", "schiff", "ship", "underwater", "unterwasser", "hafen", "harbor"
    ],
    "rain_thunder_storm.mp3": [
        "regen", "rain", "gewitter", "thunder", "storm", "sturm", "blitz", "lightning", "nass",
        "wet", "wolken", "clouds", "puddle", "pfütze", "regenschirm", "umbrella", "dunkel", "dark",
        "unwetter", "drizzle", "heavy rain"
    ],
    "cyberpunk_neon_synth.mp3": [
        "cyberpunk", "neon", "futur", "future", "synth", "synthwave", "robot", "roboter", "cyborg",
        "hologram", "hologramm", "ki", "ai", "matrix", "dystop", "blade runner", "high-tech",
        "hightech", "techno", "sci-fi", "scifi", "flying car", "android", "cyber"
    ],
    "space_deep_drone.mp3": [
        "space", "weltall", "all", "cosmos", "kosmos", "galaxy", "galaxie", "stern", "sterne",
        "star", "stars", "planet", "planeten", "nebel", "nebula", "orbit", "astronaut", "alien",
        "universum", "universe", "schwerelos", "deep space", "interstellar"
    ],
    "action_tension_drive.mp3": [
        "action", "speed", "schnell", "fast", "auto", "car", "race", "racing", "rennen", "chase",
        "verfolgung", "fahrt", "drive", "drift", "driften", "sport", "rush", "adrenalin",
        "adrenaline", "motor", "vehicle", "fahrzeug", "flucht", "explosion", "kampf"
    ],
    "fantasy_magical_wonder.mp3": [
        "fantasy", "magie", "magic", "magisch", "magical", "fee", "fairy", "mystic", "mystisch",
        "mystical", "zauber", "zauberer", "wizard", "schloss", "castle", "drache", "dragon",
        "märchen", "enchanted", "verzaubert", "fabel", "mittelalter", "medieval"
    ],
    "urban_city_traffic.mp3": [
        "stadt", "city", "urban", "straße", "street", "verkehr", "traffic", "metro", "u-bahn",
        "metropole", "wolkenkratzer", "skyscraper", "downtown", "crowd", "menschenmenge", "gasse", "alley"
    ],
    "acoustic_peaceful_calm.mp3": [
        "friedlich", "peaceful", "ruhig", "calm", "relax", "entspannt", "akustik", "acoustic",
        "sanft", "gentle", "warm", "gemütlich", "cozy", "morgen", "morning", "meditation",
        "soft", "love", "liebe", "romantisch", "romantic", "kaffee", "coffee", "lächeln", "smile"
    ],
    "cinematic_epic_trailer.mp3": [
        "episch", "epic", "cinematic", "trailer", "held", "hero", "heroic", "battle", "fight",
        "krieger", "warrior", "climax", "dramatisch", "dramatic", "blockbuster", "orchester",
        "orchestral", "monumental", "kino", "movie", "film"
    ]
}


def find_sound_file_path(filename: str) -> Optional[str]:
    """Finds a soundscape file in candidate directories (media/sounds, BUNDLE_DIR, APP_DIR)."""
    cand_dirs = [
        os.path.join(APP_DIR, "media", "sounds"),
        os.path.join(BUNDLE_DIR, "media", "sounds"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "media", "sounds"),
    ]
    for d in cand_dirs:
        p = os.path.abspath(os.path.join(d, filename))
        if os.path.isfile(p):
            return p
    return None


def _get_lut_dirs() -> List[str]:
    return [
        os.path.join(APP_DIR, "media", "luts"),
        os.path.join(BUNDLE_DIR, "media", "luts"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "media", "luts"),
    ]


def _read_cube_title(cube_path: str, fallback: str) -> str:
    try:
        with open(cube_path, "r", encoding="utf-8", errors="ignore") as f:
            for _ in range(10):
                line = f.readline()
                if not line:
                    break
                m = re.match(r'^\s*TITLE\s+"([^"]+)"', line, re.IGNORECASE)
                if m:
                    return m.group(1).strip()
    except Exception:
        pass
    return fallback


def list_available_luts() -> List[dict]:
    """Lists all available .cube LUT files from media/luts."""
    luts: List[dict] = []
    seen = set()
    for d in _get_lut_dirs():
        if not os.path.isdir(d):
            continue
        try:
            for fname in sorted(os.listdir(d)):
                if not fname.lower().endswith(".cube") or fname in seen:
                    continue
                fp = os.path.abspath(os.path.join(d, fname))
                if os.path.isfile(fp):
                    seen.add(fname)
                    stem = os.path.splitext(fname)[0].replace("_", " ").title()
                    luts.append({"id": fname, "label": _read_cube_title(fp, stem)})
        except Exception:
            pass
    return luts


def resolve_lut_file(lut_ref: Optional[str]) -> Optional[str]:
    """Resolves a LUT filename or .cube path safely to an existing file."""
    ref = str(lut_ref or "").strip()
    if not ref:
        return None
    if os.path.isfile(ref) and ref.lower().endswith(".cube"):
        return os.path.abspath(ref)
    safe_name = os.path.basename(ref)
    if not safe_name.lower().endswith(".cube"):
        return None
    for d in _get_lut_dirs():
        cand = os.path.abspath(os.path.join(d, safe_name))
        if os.path.isfile(cand):
            return cand
    return None


def match_auto_soundscape(prompt: str) -> Tuple[Optional[str], str]:
    """Analyzes the prompt text and picks randomly (weighted by score) from the top 3 matching soundscapes."""
    clean_p = (prompt or "").lower()
    clean_words = set(re.findall(r'[a-zA-ZäöüÄÖÜß0-9\-]+', clean_p))

    scored: List[Tuple[int, str]] = []
    for filename, kws in SOUNDSCAPE_KEYWORDS.items():
        score = sum(1 for kw in kws if kw in clean_p or kw in clean_words)
        if score > 0:
            scored.append((score, filename))

    if scored:
        scored.sort(key=lambda item: item[0], reverse=True)
        top_candidates = scored[:3]
        best_match = random.choices(
            [fn for _, fn in top_candidates],
            weights=[s for s, _ in top_candidates],
            k=1,
        )[0]
    else:
        best_match = random.choice(list(SOUNDSCAPE_KEYWORDS.keys()))

    sound_path = find_sound_file_path(best_match)
    if not sound_path:
        best_match = "cinematic_epic_trailer.mp3"
        sound_path = find_sound_file_path(best_match)

    mood_name = best_match.replace(".mp3", "").replace("_", " ").title()
    return sound_path, mood_name


def apply_end_frame_hold(video_path: str, hold_seconds: float) -> None:
    """Extends the final frame of video_path in-place by hold_seconds via FFmpeg tpad."""
    if hold_seconds <= 0 or not video_path or not os.path.isfile(video_path) or not is_ffmpeg_available():
        return
    tmp_hold = video_path + ".hold.mp4"
    try:
        res = subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", video_path,
                "-vf", f"tpad=stop_mode=clone:stop_duration={hold_seconds:.2f}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "veryfast",
                "-c:a", "copy",
                tmp_hold,
            ],
            capture_output=True,
            text=True,
            timeout=120,
            creationflags=NO_WINDOW_FLAG,
        )
        if res.returncode == 0 and os.path.isfile(tmp_hold) and os.path.getsize(tmp_hold) > 0:
            os.replace(tmp_hold, video_path)
        else:
            print(f"[MorphHold] FFmpeg Warnung: {res.stderr[-200:] if res.stderr else 'Unbekannt'}")
    except Exception as ex:
        print(f"[MorphHold] Fehler: {ex}")
    finally:
        if os.path.isfile(tmp_hold):
            try:
                os.remove(tmp_hold)
            except Exception:
                pass


def _auto_seedvr2_params_for_vram(target_res: str = "2k") -> Tuple[int, int, float]:
    """Selects safe, temporally stable SeedVR2 (blocks_to_swap, batch_size, vram_gb) based on GPU VRAM and target resolution.

    Uses 4n+1 batch sizes large enough to avoid 50+ mini-batches (which cause texture boiling and seam flicker).
    """
    vram_gb = 0.0
    try:
        hw = _get_comfy().get_hardware_profile() or {}
        vram_gb = float(hw.get("vram_gb") or 0.0)
    except Exception:
        vram_gb = 0.0
    target_norm = normalize_upscale_target(target_res)
    is_4k = (target_norm == "4k")
    is_1080p = (target_norm == "1080p")
    if vram_gb >= 22.0:
        if is_1080p:
            return 8, 9, vram_gb
        if is_4k:
            return 15, 5, vram_gb
        return 10, 9, vram_gb
    if vram_gb >= 14.0:
        if is_1080p:
            return 6, 9, vram_gb
        return (10 if is_4k else 6), 5, vram_gb
    if vram_gb >= 10.0:
        return 15, 5, vram_gb
    if vram_gb > 0.0:
        return 24, 5, vram_gb
    return (8 if is_4k else 4), 5, vram_gb


def _auto_seedvr2_vae_tiled(target_res: str = "2k", vram_gb: float = 0.0) -> bool:
    """Disables SeedVR2 VAE tiling on 24 GB+ GPUs for 1080p/2K to avoid 4x redundant tile decoding."""
    target_norm = normalize_upscale_target(target_res)
    if target_norm == "4k":
        return True
    if vram_gb >= 22.0:
        return False
    return True


def apply_upscale_if_requested(
    video_path: str,
    upscale_engine: str = "ffmpeg",
    upscale_target: str = "1080p",
    fps: float = 24.0,
    dit_model: Optional[str] = None,
    blocks_to_swap: Optional[int] = None,
    batch_size: Optional[int] = None,
    cache_model: bool = False,
    torch_compile: bool = False,
    torch_compile_mode: str = "default",
    vae_tiled: Optional[bool] = None,
    crf: int = 16,
    progress_cb=None,
    cancel_cb=None,
) -> Tuple[bool, str]:
    """Upscales video_path in-place via SeedVR2 (AI 2K/4K), RelayVSR (AI 2x), or FFmpeg Lanczos."""
    if not video_path or not os.path.isfile(video_path):
        return False, "Videodatei nicht gefunden."

    target_norm = normalize_upscale_target(upscale_target)
    engine_norm = str(upscale_engine or "ffmpeg").strip().lower()

    if engine_norm == "seedvr2" and _get_comfy().is_alive():
        auto_swap, auto_batch, vram_gb = _auto_seedvr2_params_for_vram(target_norm)
        eff_swap = auto_swap if blocks_to_swap is None else int(blocks_to_swap)
        eff_batch = auto_batch if batch_size is None else int(batch_size)
        eff_vae_tiled = _auto_seedvr2_vae_tiled(target_norm, vram_gb) if vae_tiled is None else bool(vae_tiled)
        print(
            f"[SeedVR2] target={target_norm}, VRAM={vram_gb:.1f}GB -> "
            f"blocks_to_swap={eff_swap}, batch_size={eff_batch}, "
            f"vae_tiled={eff_vae_tiled}, cache_model={bool(cache_model)}, torch_compile={bool(torch_compile)}"
        )
        tmp_svr = video_path + ".seedvr2.mp4"
        ok_svr, res_svr = _get_comfy().upscale_video_seedvr2(
            video_path=video_path,
            dest_path=tmp_svr,
            target_res=target_norm,
            fps=fps,
            dit_model=dit_model,
            blocks_to_swap=eff_swap,
            batch_size=eff_batch,
            cache_model=cache_model,
            torch_compile=torch_compile,
            torch_compile_mode=torch_compile_mode,
            vae_tiled=eff_vae_tiled,
            crf=int(crf),
            progress_callback=progress_cb,
            cancel_check=cancel_cb,
        )
        if ok_svr and os.path.isfile(tmp_svr) and os.path.getsize(tmp_svr) > 0:
            os.replace(tmp_svr, video_path)
            return True, f"SeedVR2 ({target_norm.upper()})"
        if cancel_cb and cancel_cb():
            return False, "Abgebrochen"
        print(f"[Upscale] SeedVR2 Fallback auf FFmpeg Lanczos: {res_svr}")

    if engine_norm == "relayvsr" and _get_comfy().is_alive():
        tmp_vsr = video_path + ".relayvsr.mp4"
        ok_vsr, res_vsr = _get_comfy().upscale_video_relayvsr(
            video_path=video_path,
            dest_path=tmp_vsr,
            fps=int(round(fps)),
            crf=int(crf),
            progress_callback=progress_cb,
            cancel_check=cancel_cb,
        )
        if ok_vsr and os.path.isfile(tmp_vsr) and os.path.getsize(tmp_vsr) > 0:
            # If user requested 2K or 4K and 2x RelayVSR output is smaller (e.g. 480p -> 960p), scale to target
            short_target, _ = get_upscale_dimensions(target_norm)
            vinfo = probe_video_info(tmp_vsr)
            cur_short = min(vinfo.get("width", 0), vinfo.get("height", 0))
            if cur_short > 0 and cur_short < short_target - 16:
                tmp_vsr_scaled = video_path + ".relayvsr_scaled.mp4"
                ok_sc, _ = upscale_video_ffmpeg(tmp_vsr, tmp_vsr_scaled, target_res=target_norm)
                if ok_sc and os.path.isfile(tmp_vsr_scaled) and os.path.getsize(tmp_vsr_scaled) > 0:
                    try:
                        os.remove(tmp_vsr)
                    except Exception:
                        pass
                    os.replace(tmp_vsr_scaled, video_path)
                    return True, f"RelayVSR + Lanczos ({target_norm.upper()})"
            os.replace(tmp_vsr, video_path)
            return True, f"RelayVSR ({target_norm.upper()})"
        if cancel_cb and cancel_cb():
            return False, "Abgebrochen"
        print(f"[Upscale] RelayVSR Fallback auf FFmpeg Lanczos: {res_vsr}")

    if engine_norm == "recavsr" and _get_comfy().is_alive():
        tmp_rec = video_path + ".recavsr.mp4"
        rec_scale = 4 if target_norm == "4k" else 2
        ok_rec, res_rec = _get_comfy().upscale_video_recavsr(
            video_path=video_path,
            dest_path=tmp_rec,
            scale=rec_scale,
            fps=float(fps),
            crf=int(crf),
            progress_callback=progress_cb,
            cancel_check=cancel_cb,
        )
        if ok_rec and os.path.isfile(tmp_rec) and os.path.getsize(tmp_rec) > 0:
            short_target, _ = get_upscale_dimensions(target_norm)
            vinfo = probe_video_info(tmp_rec)
            cur_short = min(vinfo.get("width", 0), vinfo.get("height", 0))
            if cur_short > 0 and abs(cur_short - short_target) > 40:
                tmp_rec_scaled = video_path + ".recavsr_scaled.mp4"
                ok_sc, _ = upscale_video_ffmpeg(tmp_rec, tmp_rec_scaled, target_res=target_norm)
                if ok_sc and os.path.isfile(tmp_rec_scaled) and os.path.getsize(tmp_rec_scaled) > 0:
                    try:
                        os.remove(tmp_rec)
                    except Exception:
                        pass
                    _remux_audio_from_source(tmp_rec_scaled, video_path)
                    os.replace(tmp_rec_scaled, video_path)
                    return True, f"ReCaVSR + Lanczos ({target_norm.upper()})"
            _remux_audio_from_source(tmp_rec, video_path)
            os.replace(tmp_rec, video_path)
            return True, f"ReCaVSR ({target_norm.upper()})"
        if cancel_cb and cancel_cb():
            return False, "Abgebrochen"
        print(f"[Upscale] ReCaVSR Fallback auf FFmpeg Lanczos: {res_rec}")

    tmp_up = video_path + ".upscale.mp4"
    try:
        ok_ff, err_ff = upscale_video_ffmpeg(video_path, tmp_up, target_res=target_norm)
        if ok_ff and os.path.isfile(tmp_up) and os.path.getsize(tmp_up) > 0:
            os.replace(tmp_up, video_path)
            return True, f"FFmpeg Lanczos ({target_norm.upper()})"
        return False, err_ff
    except Exception as ex:
        print(f"[Upscale] FFmpeg Lanczos Warnung: {ex}")
        if os.path.isfile(tmp_up):
            try:
                os.remove(tmp_up)
            except Exception:
                pass
        return False, str(ex)


def _upscale_video_worker(
    src_path: str,
    upscale_engine: str,
    upscale_target: str,
    dit_model: Optional[str] = None,
    blocks_to_swap: Optional[int] = None,
    batch_size: Optional[int] = None,
    cache_model: bool = False,
    torch_compile: bool = False,
    torch_compile_mode: str = "default",
    vae_tiled: Optional[bool] = None,
):
    """Background worker for standalone /api/video/upscale jobs."""
    global active_job
    t_start = time.time()
    try:
        vinfo = probe_video_info(src_path)
        fps = float(vinfo.get("fps") or 24.0)
        target_norm = normalize_upscale_target(upscale_target)
        tag = target_norm.upper()
        base_stem, ext = os.path.splitext(os.path.basename(src_path))
        # Strip any previous _1080P/_2K/_4K suffix to keep names clean
        base_stem = re.sub(r"_(1080P|2K|4K)$", "", base_stem, flags=re.IGNORECASE)
        out_name = f"{base_stem}_{tag}{ext or '.mp4'}"
        out_path = os.path.join(get_output_dir(), out_name)
        if os.path.abspath(out_path) == os.path.abspath(src_path):
            out_name = f"{base_stem}_{tag}_{int(time.time())}{ext or '.mp4'}"
            out_path = os.path.join(get_output_dir(), out_name)

        shutil.copy2(src_path, out_path)

        def _prog(pct: int, msg: str):
            active_job["progress_pct"] = max(2, min(99, int(pct)))
            active_job["stage"] = msg
            active_job["elapsed_sec"] = round(time.time() - t_start, 1)

        ok, detail = apply_upscale_if_requested(
            video_path=out_path,
            upscale_engine=upscale_engine,
            upscale_target=target_norm,
            fps=fps,
            dit_model=dit_model,
            blocks_to_swap=blocks_to_swap,
            batch_size=batch_size,
            cache_model=cache_model,
            torch_compile=torch_compile,
            torch_compile_mode=torch_compile_mode,
            vae_tiled=vae_tiled,
            progress_cb=_prog,
            cancel_cb=lambda: bool(active_job.get("cancel_requested")),
        )
        if not ok:
            if os.path.isfile(out_path):
                try:
                    os.remove(out_path)
                except Exception:
                    pass
            raise Exception(detail)

        elapsed_sec = round(time.time() - t_start, 1)
        mins = int(elapsed_sec // 60)
        secs = int(elapsed_sec % 60)
        active_job["elapsed_sec"] = elapsed_sec
        active_job["duration_formatted"] = f"{mins} Min. {secs} Sek." if mins > 0 else f"{secs} Sekunden"
        active_job["progress_pct"] = 100
        active_job["stage"] = "done"
        active_job["output_file"] = f"/api/video/output/{out_name}"
    except Exception as ex:
        if active_job.get("cancel_requested") or "abgebrochen" in str(ex).lower():
            active_job["stage"] = "cancelled"
            active_job["error"] = "Upscaling durch Benutzer abgebrochen."
        else:
            active_job["stage"] = "error"
            active_job["error"] = str(ex)
    finally:
        active_job["is_running"] = False


def mix_audio_to_quick_clip(
    video_path: str,
    audio_path: str,
    output_path: str,
    start_time: float = 0.0,
    volume: float = 1.0,
) -> Tuple[bool, str]:
    """Muxes an audio track with start_time offset and volume into a video clip without re-encoding video."""
    if not is_ffmpeg_available():
        return False, "FFmpeg ist nicht verfügbar."
    if not os.path.isfile(video_path):
        return False, f"Videodatei nicht gefunden: {video_path}"
    if not os.path.isfile(audio_path):
        return False, f"Audiodatei nicht gefunden: {audio_path}"

    start_s = max(0.0, float(start_time))
    vol = max(0.0, min(2.0, float(volume)))

    temp_dir = tempfile.mkdtemp(prefix="tavideo_quickaudio_")
    temp_out = os.path.join(temp_dir, os.path.basename(output_path))

    try:
        # -ss start_s seeks into audio
        # -map 0:v:0 keeps video stream copy without re-encoding
        # -map 1:a:0 takes audio, applies volume and apad (pad silence so video length is never truncated)
        # -c:a aac standard AAC audio
        # -shortest stops when video stream ends
        cmd = [
            "ffmpeg", "-y",
            "-i", os.path.abspath(video_path),
            "-ss", str(start_s),
            "-i", os.path.abspath(audio_path),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-map_chapters", "-1",
            "-c:v", "copy",
            "-filter:a", f"volume={vol},apad",
            "-c:a", "aac",
            "-b:a", "256k",
            "-shortest",
            os.path.abspath(temp_out),
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=300, creationflags=NO_WINDOW_FLAG)
        if res.returncode == 0 and os.path.isfile(temp_out) and os.path.getsize(temp_out) > 0:
            shutil.move(temp_out, os.path.abspath(output_path))
            return True, output_path
        else:
            err_msg = res.stderr[-400:] if res.stderr else "Unbekannter Fehler"
            return False, f"FFmpeg Audio-Mix Fehler: {err_msg}"
    except Exception as ex:
        return False, str(ex)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)



def generate_lipsync_preview_clip(
    portrait_path: str,
    second_image_path: Optional[str],
    audio_path: str,
    start_time: float,
    duration: float,
    output_path: str,
    fps: int = 24,
    resolution: str = "480p",
) -> Tuple[bool, str]:
    """Generates a fast FFmpeg audio-synced preview video combining the portrait image(s) with the trimmed audio."""
    if not is_ffmpeg_available():
        return False, "FFmpeg nicht verfügbar."

    res_map = {
        "480p": (864, 496),
        "544p": (960, 544),
        "512x512": (512, 512),
        "720p": (1280, 720),
        "1080p": (1920, 1080),
        # Portrait (9:16)
        "480p_portrait": (496, 864),
        "544p_portrait": (544, 960),
        "720p_portrait": (720, 1280),
        "1080p_portrait": (1080, 1920),
        "480x832": (480, 832),
        "720x1280": (720, 1280),
        "1080x1920": (1080, 1920),
    }
    w, h = res_map.get(resolution, (864, 496))
    dur = max(1.0, float(duration))
    start_s = max(0.0, float(start_time))
    total_frames = max(1, int(dur * fps))

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    try:
        if second_image_path and os.path.isfile(second_image_path):
            trans_dur = min(1.5, max(0.4, dur * 0.25))
            offset = max(0.2, (dur * 0.5) - (trans_dur * 0.5))
            vf = (
                f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1[v0];"
                f"[1:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1[v1];"
                f"[v0][v1]xfade=transition=fade:duration={trans_dur}:offset={offset},format=yuv420p[outv]"
            )
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1", "-t", str(dur), "-i", os.path.abspath(portrait_path),
                "-loop", "1", "-t", str(dur), "-i", os.path.abspath(second_image_path),
                "-ss", str(start_s), "-t", str(dur), "-i", os.path.abspath(audio_path),
                "-filter_complex", vf,
                "-map", "[outv]", "-map", "2:a:0",
                "-map_chapters", "-1",
                "-t", str(dur),
                "-c:v", "libx264", "-c:a", "aac",
                "-pix_fmt", "yuv420p", "-preset", "veryfast", "-shortest",
                os.path.abspath(output_path),
            ]
        else:
            vf = (
                f"scale={w*2}:{h*2}:force_original_aspect_ratio=decrease,"
                f"pad={w*2}:{h*2}:(ow-iw)/2:(oh-ih)/2,"
                f"zoompan=z='min(zoom+0.0008,1.12)':d={total_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps},"
                f"format=yuv420p"
            )
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1", "-i", os.path.abspath(portrait_path),
                "-ss", str(start_s), "-t", str(dur), "-i", os.path.abspath(audio_path),
                "-vf", vf,
                "-map", "0:v:0", "-map", "1:a:0",
                "-map_chapters", "-1",
                "-t", str(dur),
                "-c:v", "libx264", "-c:a", "aac",
                "-pix_fmt", "yuv420p", "-preset", "veryfast", "-shortest",
                os.path.abspath(output_path),
            ]

        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=180, creationflags=NO_WINDOW_FLAG)
        if res.returncode == 0 and os.path.isfile(output_path):
            return True, output_path
        return False, f"FFmpeg Audio-Preview Fehler: {res.stderr[-250:] if res.stderr else 'Unbekannt'}"
    except Exception as ex:
        return False, str(ex)


def transcribe_audio_local(
    audio_path: str,
    start_time: float = 0.0,
    duration: float = 15.0,
    language: str = "German",
) -> Tuple[bool, str]:
    """Transcribes a trimmed segment of an audio file locally using faster-whisper / whisper or Windows Speech Recognition."""
    if not os.path.isfile(audio_path):
        return False, "Audiodatei nicht gefunden."

    lang_code = "de" if str(language).lower().startswith(("de", "ger")) else "en"
    start_s = max(0.0, float(start_time))
    dur_s = max(1.0, min(120.0, float(duration)))

    temp_wav = os.path.join(DATA_DIR, f"transcribe_{int(time.time() * 1000)}.wav")
    try:
        if is_ffmpeg_available():
            cmd = [
                "ffmpeg", "-y",
                "-ss", str(start_s),
                "-t", str(dur_s),
                "-i", os.path.abspath(audio_path),
                "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
                os.path.abspath(temp_wav),
            ]
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, creationflags=NO_WINDOW_FLAG)
        if not os.path.isfile(temp_wav):
            temp_wav = os.path.abspath(audio_path)

        # 1. Try local Python faster_whisper / whisper
        try:
            from faster_whisper import WhisperModel  # type: ignore
            model = WhisperModel("base", device="auto", compute_type="int8")
            raw_segs, _ = model.transcribe(temp_wav, language=lang_code, word_timestamps=True)
            seg_list = []
            text_parts = []
            for s in raw_segs:
                stxt = s.text.strip()
                if stxt:
                    text_parts.append(stxt)
                    seg_list.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": stxt})
            text = " ".join(text_parts).strip()
            if text:
                srt_content = generate_srt_content(seg_list)
                return True, json.dumps({"text": text, "srt": srt_content, "segments": seg_list})
        except Exception:
            pass

        try:
            import whisper  # type: ignore
            model = whisper.load_model("base")
            res = model.transcribe(temp_wav, language=lang_code)
            text = str(res.get("text", "")).strip()
            if text:
                return True, text
        except Exception:
            pass

        # 2. Try ComfyUI Python environment on Windows (portable or venv)
        try:
            py_candidates = []
            comfy_py = _get_comfy().get_comfy_python_exe(load_config().get("comfy_dir", ""))
            if comfy_py and os.path.isfile(comfy_py):
                py_candidates.append(comfy_py)

            if sys.executable and sys.executable not in py_candidates and os.path.isfile(sys.executable):
                py_candidates.append(sys.executable)

            py_script = (
                "import sys\n"
                f"wav = {repr(os.path.abspath(temp_wav))}\n"
                f"lang = {repr(lang_code)}\n"
                "try:\n"
                "    from faster_whisper import WhisperModel\n"
                "    m = WhisperModel('base', device='auto', compute_type='int8')\n"
                "    segs, _ = m.transcribe(wav, language=lang)\n"
                "    print('TRANSCRIPT_OK:' + ' '.join(s.text.strip() for s in segs).strip())\n"
                "    sys.exit(0)\n"
                "except Exception:\n"
                "    pass\n"
                "try:\n"
                "    import whisper\n"
                "    m = whisper.load_model('base')\n"
                "    r = m.transcribe(wav, language=lang)\n"
                "    print('TRANSCRIPT_OK:' + str(r.get('text', '')).strip())\n"
                "    sys.exit(0)\n"
                "except Exception as e:\n"
                "    sys.exit(1)\n"
            )
            for py_bin in py_candidates:
                proc = subprocess.run([py_bin, "-c", py_script], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=45, creationflags=NO_WINDOW_FLAG)
                if proc.returncode == 0 and "TRANSCRIPT_OK:" in proc.stdout:
                    out_txt = proc.stdout.split("TRANSCRIPT_OK:", 1)[1].strip()
                    if out_txt:
                        return True, out_txt
        except Exception:
            pass

        # 3. Fallback: Windows Offline System.Speech.Recognition
        if sys.platform == "win32" and os.path.isfile(temp_wav):
            culture = "de-DE" if lang_code == "de" else "en-US"
            ps_env = os.environ.copy()
            ps_env["TA_WAV_PATH"] = os.path.abspath(temp_wav)
            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                f"$culture = New-Object System.Globalization.CultureInfo('{culture}'); "
                "try { $rec = New-Object System.Speech.Recognition.SpeechRecognitionEngine($culture) } "
                "catch { $rec = New-Object System.Speech.Recognition.SpeechRecognitionEngine }; "
                "$rec.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar)); "
                "$rec.SetInputToWaveFile($env:TA_WAV_PATH); "
                "$sb = New-Object System.Text.StringBuilder; "
                "while ($true) { $r = $rec.Recognize(); if ($null -eq $r) { break }; [void]$sb.Append($r.Text + ' ') }; "
                "$rec.Dispose(); "
                "Write-Output ('TRANSCRIPT_OK:' + $sb.ToString().Trim())"
            )
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=45,
                env=ps_env,
                creationflags=NO_WINDOW_FLAG,
            )
            if "TRANSCRIPT_OK:" in (proc.stdout or ""):
                out_txt = proc.stdout.split("TRANSCRIPT_OK:", 1)[1].strip()
                if out_txt:
                    return True, out_txt

        return False, "Keine Sprache im gewählten Audio-Abschnitt erkannt (oder kein lokales Whisper-/Sprachpaket verfügbar). Bitte Text direkt eingeben."
    except Exception as ex:
        return False, f"Transkription fehlgeschlagen: {ex}"
    finally:
        if os.path.isfile(temp_wav) and temp_wav != os.path.abspath(audio_path):
            try:
                os.remove(temp_wav)
            except Exception:
                pass


def build_srt_from_text(text: str, duration: float, max_chars_per_cue: int = 64) -> str:
    """Return valid SRT content from either existing SRT text or plain transcript text."""
    raw = (text or "").strip()
    if not raw:
        return ""
    if "-->" in raw and re.search(r"\d{2}:\d{2}:\d{2}[,\.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,\.]\d{3}", raw):
        return raw if raw.endswith("\n") else (raw + "\n")

    dur = max(0.5, float(duration))
    words = raw.split()
    chunks: List[str] = []
    cur: List[str] = []
    cur_len = 0
    for w in words:
        extra = len(w) + (1 if cur else 0)
        if cur and cur_len + extra > max_chars_per_cue:
            chunks.append(" ".join(cur))
            cur = [w]
            cur_len = len(w)
        else:
            cur.append(w)
            cur_len += extra
    if cur:
        chunks.append(" ".join(cur))
    if not chunks:
        return ""

    total_chars = sum(max(1, len(c)) for c in chunks)
    segments: List[dict] = []
    cursor = 0.0
    for idx, chunk in enumerate(chunks):
        span = (dur - cursor) if idx == len(chunks) - 1 else dur * (max(1, len(chunk)) / total_chars)
        end_t = min(dur, cursor + max(0.3, span))
        segments.append({"start": round(cursor, 2), "end": round(end_t, 2), "text": chunk})
        cursor = end_t
    return generate_srt_content(segments)


def burn_subtitles_ffmpeg(
    video_path: str,
    srt_path: str,
    output_path: str,
    font_size: int = 20,
) -> Tuple[bool, str]:
    """Burn an SRT subtitle file into a video via FFmpeg subtitles= filter while copying audio."""
    if not os.path.isfile(video_path):
        return False, f"Videodatei nicht gefunden: {video_path}"
    if not os.path.isfile(srt_path):
        return False, f"Untertiteldatei nicht gefunden: {srt_path}"
    if not is_ffmpeg_available():
        return False, "FFmpeg ist nicht verfügbar."

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    escaped_srt = _escape_ffmpeg_filter_path(srt_path)
    safe_font = max(10, min(64, int(font_size)))
    vf = f"subtitles='{escaped_srt}':force_style='FontSize={safe_font},Outline=2,Shadow=1,MarginV=24'"
    cmd = [
        "ffmpeg", "-y",
        "-i", os.path.abspath(video_path),
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        os.path.abspath(output_path),
    ]
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=600, creationflags=NO_WINDOW_FLAG)
        if res.returncode != 0:
            return False, f"FFmpeg Untertitel-Fehler: {res.stderr[-400:]}"
        return True, output_path
    except Exception as ex:
        return False, str(ex)


def _render_lipsync_worker(
    portrait_path: str,
    second_path: Optional[str],
    audio_path: str,
    title: str,
    prompt: str,
    cut_instruction: str,
    start_time: float,
    duration: float,
    resolution: str,
    fps: int,
    seed: int,
    visual_strength: float,
    use_demucs: bool,
    use_captions: bool,
    captions_text: str,
    engine: str = "comfyui",
    subject_name: str = "",
    dialogue_text: str = "",
    dialogue_lang: str = "German",
    music_style: str = "",
    camera_preset: str = "",
    align_to_activity_gap: bool = True,
    bgm_path: Optional[str] = None,
    bgm_volume: float = 0.25,
    turbo: bool = True,
    plato_key: str = "",
    lipsync_backend: str = "auto",
):
    global active_job
    t_start = time.time()
    active_job["is_running"] = True
    active_job["type"] = "lipsync"
    active_job["stage"] = "Initialisiere Lipsync Studio..."
    active_job["error"] = None
    active_job["cancel_requested"] = False
    active_job["total_segments"] = max(1, int((float(duration) + 4.9) // 5.0))
    active_job["current_segment"] = 1
    active_job["progress_pct"] = 2
    active_job["start_time"] = t_start
    active_job["elapsed_sec"] = 0
    active_job["duration_formatted"] = ""

    try:
        clip_name = sanitize_video_title(title, default_prefix="lipsync_h3")
        clip_path = os.path.join(get_output_dir(), clip_name)
        used_backend = "animatic"

        if engine == "comfyui":
            comfy = _get_comfy()
            if not comfy.is_alive():
                raise Exception("ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188.")

            used_backend = comfy.resolve_lipsync_backend(lipsync_backend)

            def comfy_progress(pct, msg):
                if active_job.get("cancel_requested"):
                    raise InterruptedError("Generierung wurde vom Benutzer abgebrochen.")
                active_job["progress_pct"] = min(96, pct)
                active_job["elapsed_sec"] = round(time.time() - t_start, 1)
                active_job["stage"] = f"MiniMax H3 Lipsync: {msg}"

            ok, out_path = comfy.render_lipsync_ai(
                portrait_image_path=portrait_path,
                audio_path=audio_path,
                prompt=prompt,
                cut_instruction=cut_instruction,
                start_time=start_time,
                duration=duration,
                resolution=resolution,
                fps=fps,
                seed=seed,
                visual_strength=visual_strength,
                use_demucs=use_demucs,
                use_captions=use_captions,
                captions_text=captions_text,
                dest_path=clip_path,
                second_image_path=second_path,
                subject_name=subject_name,
                dialogue_text=dialogue_text,
                dialogue_lang=dialogue_lang,
                music_style=music_style,
                camera_preset=camera_preset,
                align_to_activity_gap=align_to_activity_gap,
                turbo=turbo,
                plato_key=plato_key,
                lipsync_backend=lipsync_backend,
                progress_callback=comfy_progress,
                cancel_check=lambda: bool(active_job.get("cancel_requested")),
            )
            if not ok:
                raise Exception(out_path)
        else:
            active_job["stage"] = "Erstelle schnelle Audio-Video-Vorschau (FFmpeg)..."
            active_job["progress_pct"] = 40
            ok, out_path = generate_lipsync_preview_clip(
                portrait_path=portrait_path,
                second_image_path=second_path,
                audio_path=audio_path,
                start_time=start_time,
                duration=duration,
                output_path=clip_path,
                fps=fps,
                resolution=resolution,
            )
            if not ok:
                raise Exception(out_path)

        # Optional caption burn-in via faster-whisper + FFmpeg subtitles=
        if use_captions:
            active_job["stage"] = "Erzeuge & brenne Untertitel ein..."
            srt_content = ""
            if (captions_text or "").strip():
                srt_content = build_srt_from_text(captions_text, duration)
            else:
                ok_tr, tr_res = transcribe_audio_local(
                    audio_path=audio_path,
                    start_time=start_time,
                    duration=duration,
                    language=dialogue_lang,
                )
                if ok_tr and tr_res:
                    try:
                        parsed = json.loads(tr_res)
                        if isinstance(parsed, dict) and parsed.get("srt"):
                            srt_content = str(parsed["srt"])
                        elif isinstance(parsed, dict) and parsed.get("text"):
                            srt_content = build_srt_from_text(str(parsed["text"]), duration)
                    except Exception:
                        srt_content = build_srt_from_text(tr_res, duration)
                if not srt_content and (dialogue_text or "").strip():
                    srt_content = build_srt_from_text(dialogue_text, duration)

            if srt_content:
                temp_srt = os.path.join(tempfile.gettempdir(), f"ta_lipsync_cap_{int(time.time() * 1000)}.srt")
                try:
                    with open(temp_srt, "w", encoding="utf-8") as sf:
                        sf.write(srt_content)
                    sub_name = f"sub_{clip_name}"
                    sub_path = os.path.join(get_output_dir(), sub_name)
                    ok_sub, _ = burn_subtitles_ffmpeg(out_path, temp_srt, sub_path)
                    if ok_sub and os.path.isfile(sub_path):
                        clip_name = sub_name
                        out_path = sub_path
                finally:
                    if os.path.isfile(temp_srt):
                        try:
                            os.remove(temp_srt)
                        except Exception:
                            pass

        if bgm_path and os.path.isfile(bgm_path):
            active_job["stage"] = "Mische Hintergrundmusik hinzu..."
            mixed_name = f"bgm_{clip_name}"
            mixed_path = os.path.join(get_output_dir(), mixed_name)
            ok_mix, _ = concat_segments(
                [out_path],
                mixed_path,
                bgm_path=bgm_path,
                bgm_volume=float(bgm_volume),
                native_audio_volume=1.0,
            )
            if ok_mix and os.path.isfile(mixed_path):
                clip_name = mixed_name

        elapsed_sec = round(time.time() - t_start, 1)
        mins = int(elapsed_sec // 60)
        secs = int(elapsed_sec % 60)
        active_job["elapsed_sec"] = elapsed_sec
        active_job["duration_formatted"] = f"{mins} Min. {secs} Sek." if mins > 0 else f"{secs} Sekunden"
        active_job["progress_pct"] = 100
        active_job["stage"] = "done"
        active_job["output_file"] = f"/api/video/output/{clip_name}"
    except Exception as ex:
        if active_job.get("cancel_requested") or "abgebrochen" in str(ex).lower():
            active_job["stage"] = "cancelled"
            active_job["error"] = "Generierung durch Benutzer abgebrochen."
        else:
            active_job["error"] = str(ex)
            active_job["stage"] = "error"
    finally:
        active_job["is_running"] = False


def create_animatic_card(
    title: str,
    prompt: str,
    duration: float,
    fps: int,
    width: int,
    height: int,
    output_image_path: str,
) -> bool:
    """Generates a high-contrast, beautiful Dark Studio Director Animatic Card using Pillow."""
    try:
        from PIL import Image, ImageDraw

        img = Image.new("RGB", (width, height), color=(14, 16, 26))
        draw = ImageDraw.Draw(img)

        # Draw decorative cinematic frame lines
        draw.rectangle([(20, 20), (width - 20, height - 20)], outline=(35, 42, 65), width=2)
        draw.rectangle([(30, 30), (width - 30, height - 30)], outline=(22, 26, 40), width=1)

        # Glowing corner accents
        cyan_accent = (0, 229, 255)
        purple_accent = (168, 85, 247)
        c_len = min(40, width // 20)
        corners = [
            (30, 30, 1, 1),
            (width - 30, 30, -1, 1),
            (30, height - 30, 1, -1),
            (width - 30, height - 30, -1, -1),
        ]
        for cx, cy, dx, dy in corners:
            draw.line([(cx, cy), (cx + dx * c_len, cy)], fill=cyan_accent, width=3)
            draw.line([(cx, cy), (cx, cy + dy * c_len)], fill=cyan_accent, width=3)

        # Header Badge
        header_text = f"🎬 {title.upper()}  •  [ {duration:.1f}s  •  {fps} FPS ]"
        draw.text((60, 50), header_text, fill=purple_accent)

        # Prompt text (wrapped)
        clean_prompt = prompt.strip() or "Cinematic Shot Description"
        max_chars = max(28, int(width / 16))
        lines = textwrap.wrap(clean_prompt, width=max_chars)

        y_pos = 110
        line_height = 34 if height >= 720 else 24
        for line in lines[:8]:
            draw.text((60, y_pos), line, fill=(240, 245, 255))
            y_pos += line_height

        # Footer branding
        footer = "thomo.ART VideoMaker • Storyboard Director Animatic"
        draw.text((60, height - 60), footer, fill=(100, 115, 145))

        img.save(output_image_path)
        return True
    except Exception as ex:
        print("[Animatic Card] Error:", ex)
        return False


def generate_preview_clip(
    image_path: Optional[str],
    last_image_path: Optional[str],
    prompt: str,
    duration: float,
    output_path: str,
    fps: int = 24,
    resolution: str = "720p",
    title: str = "Scene Animatic",
) -> Tuple[bool, str]:
    """Generates an FL2VA animatic video clip with subtle motion or crossfade transition, never a black rectangle."""
    if not is_ffmpeg_available():
        return False, "FFmpeg nicht verfügbar."

    res_map = {
        "480p": (854, 480),
        "544p": (960, 544),
        "512x512": (512, 512),
        "720p": (1280, 720),
        "1080p": (1920, 1080),
        # Portrait (9:16)
        "480p_portrait": (480, 854),
        "544p_portrait": (544, 960),
        "720p_portrait": (720, 1280),
        "1080p_portrait": (1080, 1920),
        "480x832": (480, 832),
        "720x1280": (720, 1280),
        "1080x1920": (1080, 1920),
    }
    w, h = res_map.get(resolution, (1280, 720))
    total_frames = max(1, int(duration * fps))

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    temp_card_path = None
    try:
        # Case A: Both first frame and last frame provided (FL2VA Transition)
        if image_path and os.path.isfile(image_path) and last_image_path and os.path.isfile(last_image_path):
            trans_dur = min(1.8, max(0.5, duration / 2))
            offset = max(0.2, duration - trans_dur)
            vf = (
                f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1[v0];"
                f"[1:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1[v1];"
                f"[v0][v1]xfade=transition=fade:duration={trans_dur}:offset={offset},format=yuv420p"
            )
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1", "-t", str(duration), "-i", os.path.abspath(image_path),
                "-loop", "1", "-t", str(duration), "-i", os.path.abspath(last_image_path),
                "-f", "lavfi", "-t", str(duration), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-filter_complex", vf,
                "-t", str(duration),
                "-c:v", "libx264",
                "-c:a", "aac",
                "-pix_fmt", "yuv420p",
                "-preset", "veryfast",
                os.path.abspath(output_path),
            ]
        # Case B: First frame only (Ken Burns subtle motion)
        elif image_path and os.path.isfile(image_path):
            vf = f"scale={w*2}:{h*2},zoompan=z='min(zoom+0.0015,1.2)':d={total_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps},format=yuv420p"
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1",
                "-i", os.path.abspath(image_path),
                "-f", "lavfi", "-t", str(duration), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-vf", vf,
                "-t", str(duration),
                "-c:v", "libx264",
                "-c:a", "aac",
                "-pix_fmt", "yuv420p",
                "-preset", "veryfast",
                os.path.abspath(output_path),
            ]
        # Case C: Last frame only
        elif last_image_path and os.path.isfile(last_image_path):
            vf = f"scale={w*2}:{h*2},zoompan=z='max(1.2-0.0015*on,1.0)':d={total_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps},format=yuv420p"
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1",
                "-i", os.path.abspath(last_image_path),
                "-f", "lavfi", "-t", str(duration), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-vf", vf,
                "-t", str(duration),
                "-c:v", "libx264",
                "-c:a", "aac",
                "-pix_fmt", "yuv420p",
                "-preset", "veryfast",
                os.path.abspath(output_path),
            ]
        # Case D: Text-to-Video scene with no image -> generate Director Animatic Card!
        else:
            temp_card_path = os.path.join(DATA_DIR, f"card_{int(time.time() * 1000)}.png")
            create_animatic_card(title, prompt, duration, fps, w, h, temp_card_path)

            vf = f"scale={w*2}:{h*2},zoompan=z='min(zoom+0.0008,1.1)':d={total_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps},format=yuv420p"
            cmd = [
                "ffmpeg", "-y",
                "-loop", "1",
                "-i", os.path.abspath(temp_card_path),
                "-f", "lavfi", "-t", str(duration), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-vf", vf,
                "-t", str(duration),
                "-c:v", "libx264",
                "-c:a", "aac",
                "-pix_fmt", "yuv420p",
                "-preset", "veryfast",
                os.path.abspath(output_path),
            ]

        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120, creationflags=NO_WINDOW_FLAG)
        if res.returncode == 0 and os.path.isfile(output_path):
            return True, output_path
        return False, f"FFmpeg Fehler: {res.stderr[-200:] if res.stderr else 'Unbekannt'}"
    except Exception as ex:
        return False, str(ex)
    finally:
        if temp_card_path and os.path.isfile(temp_card_path):
            try:
                os.remove(temp_card_path)
            except Exception:
                pass


def _strip_audio_track(video_path: str, log_prefix: str = "[Video]") -> None:
    if not video_path or not os.path.isfile(video_path) or not is_ffmpeg_available():
        return
    temp_dir_mute = tempfile.mkdtemp(prefix="tavideo_mute_")
    temp_mute = os.path.join(temp_dir_mute, os.path.basename(video_path))
    try:
        res_mute = subprocess.run(
            ["ffmpeg", "-y", "-i", os.path.abspath(video_path), "-c:v", "copy", "-an", os.path.abspath(temp_mute)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=120,
            creationflags=NO_WINDOW_FLAG,
        )
        if res_mute.returncode == 0 and os.path.isfile(temp_mute) and os.path.getsize(temp_mute) > 0:
            shutil.move(temp_mute, os.path.abspath(video_path))
    except Exception as ex:
        print(f"{log_prefix} Mute strip warning: {ex}")
    finally:
        shutil.rmtree(temp_dir_mute, ignore_errors=True)


def _render_storyboard_worker(
    scenes: List[dict],
    resolution: str,
    fps: int,
    seed: int,
    auto_upscale: bool,
    bgm_path: Optional[str],
    engine: str = "comfyui",
    title: str = "",
    music_style: str = "",
    turbo: bool = True,
    lut: str = "",
    upscale_engine: str = "ffmpeg",
    upscale_target: str = "1080p",
    plato_key: str = "",
    refpacks: Optional[List[dict]] = None,
    project_dir: str = "",
    master_audio_file: str = "",
    master_audio_start: float = 0.0,
    master_audio_replace_final: bool = True,
    audio_mode: str = "native",
    master_audio_isolate_vocals: bool = False,
    turbo_mode: str = "",
):
    global active_job
    lut_path = resolve_lut_file(lut)
    t_start = time.time()
    active_job["is_running"] = True
    active_job["type"] = "storyboard"
    active_job["stage"] = "Initialisiere..."
    active_job["error"] = None
    active_job["cancel_requested"] = False
    active_job["total_segments"] = len(scenes)
    active_job["current_segment"] = 0
    active_job["progress_pct"] = 0
    active_job["start_time"] = t_start
    active_job["elapsed_sec"] = 0
    active_job["duration_formatted"] = ""

    try:
        if engine == "comfyui":
            if not _get_comfy().is_alive():
                raise Exception("ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188. Bitte ComfyUI starten oder Animatic-Preview wählen.")
            if not _get_comfy().check_minimax_director_node():
                active_job["stage"] = "Richte MiniMax H3 Director automatisch ein..."
                comfy_cfg_dir = load_config().get("comfy_dir", "")
                ready, msg, needs_restart = _get_comfy().ensure_director_node(comfy_cfg_dir)
                if not ready:
                    raise Exception(msg)

            film_name = sanitize_video_title(title, default_prefix="film")
            custom_proj_dir = str(project_dir or "").strip()
            if custom_proj_dir:
                scenes_out_dir = os.path.join(custom_proj_dir, "scenes")
                os.makedirs(scenes_out_dir, exist_ok=True)
                film_path = os.path.join(custom_proj_dir, film_name)
            else:
                scenes_out_dir = get_output_dir()
                film_path = os.path.join(get_output_dir(), film_name)
            safe_title_base = re.sub(r"[^A-Za-z0-9_-]+", "_", (title or "scene").strip()).strip("_") or "scene"
            resolved_master_audio = resolve_audio_file(master_audio_file) if master_audio_file else ""
            resolved_guide_audio = resolved_master_audio
            if master_audio_isolate_vocals and resolved_master_audio and os.path.isfile(resolved_master_audio):
                try:
                    vocal_cache_dir = os.path.join(custom_proj_dir, "latents") if custom_proj_dir else os.path.join(get_output_dir(), "_vocal_guide_cache")
                    os.makedirs(vocal_cache_dir, exist_ok=True)
                    st = os.stat(resolved_master_audio)
                    key_src = f"{os.path.abspath(resolved_master_audio)}|{st.st_size}|{int(st.st_mtime)}"
                    cache_hash = hashlib.sha1(key_src.encode("utf-8", errors="ignore")).hexdigest()[:12]
                    vocals_cache_path = os.path.join(vocal_cache_dir, f"vocals_guide_{cache_hash}.wav")
                    if os.path.isfile(vocals_cache_path) and os.path.getsize(vocals_cache_path) > 1024:
                        resolved_guide_audio = vocals_cache_path
                        print(f"[SB] Vocal-Isolation Cache Treffer: {vocals_cache_path}")
                    else:
                        active_job["stage"] = "Isoliere Vocals aus Master-Audio für Lipsync..."
                        def _sb_iso_prog(pct: int, msg: str) -> None:
                            active_job["progress_pct"] = max(1, min(8, int(pct * 0.08)))
                            active_job["stage"] = f"[Vocal-Isolation] {msg}"
                        ok_iso, iso_res = _get_comfy().isolate_vocals_audio(
                            audio_path=resolved_master_audio,
                            dest_wav_path=vocals_cache_path,
                            progress_callback=_sb_iso_prog,
                            cancel_check=lambda: bool(active_job.get("cancel_requested")),
                        )
                        if ok_iso and os.path.isfile(vocals_cache_path):
                            resolved_guide_audio = vocals_cache_path
                            print(f"[SB] Vocal-Isolation OK: {vocals_cache_path}")
                        else:
                            print(f"[SB] Vocal-Isolation WARN (nutze Master-Audio): {iso_res}")
                except Exception as ex_iso:
                    print(f"[SB] Vocal-Isolation exception (nutze Master-Audio): {ex_iso}")
            audio_cursor_sec = max(0.0, float(master_audio_start or 0.0))

            resolved_scenes = []
            for sc in scenes:
                sc_copy = dict(sc)
                if sc.get("first_frame"):
                    sc_copy["first_frame"] = resolve_image_file(sc.get("first_frame"))
                if sc.get("last_frame"):
                    sc_copy["last_frame"] = resolve_image_file(sc.get("last_frame"))
                resolved_scenes.append(sc_copy)

            has_refpacks = bool(refpacks) or any(bool(sc.get("refpacks")) for sc in resolved_scenes)
            if has_refpacks:
                # Per-scene rendering via render_scene() so BExplains RefPacks (<Character n>, <Outfit n>, ...)
                # are attached properly (NGH3Director only accepts NGContextImage nodes).
                rendered_clips = []
                prev_video_path = None
                total_sc = len(resolved_scenes)
                for idx, sc in enumerate(resolved_scenes):
                    if active_job.get("cancel_requested"):
                        raise InterruptedError("Generierung wurde vom Benutzer abgebrochen.")
                    active_job["current_segment"] = idx + 1
                    base_pct = int((idx / max(1, total_sc)) * 88)
                    active_job["progress_pct"] = base_pct
                    active_job["elapsed_sec"] = round(time.time() - t_start, 1)
                    active_job["stage"] = f"Szene {idx + 1}/{total_sc} (RefPacks) wird gerendert..."

                    ff_path = sc.get("first_frame")
                    if sc.get("from_prev") and prev_video_path and os.path.isfile(prev_video_path):
                        ext_path = os.path.join(UPLOADS_DIR, f"auto_prev_frame_rp_scene_{idx + 1}.png")
                        ok_ext, _ = extract_last_frame(prev_video_path, ext_path)
                        if ok_ext and os.path.isfile(ext_path):
                            ff_path = ext_path

                    sc_refpacks = sc.get("refpacks") if isinstance(sc.get("refpacks"), list) and sc.get("refpacks") else (refpacks or [])
                    clip_name = f"{safe_title_base}_s{idx + 1:03d}.mp4"
                    clip_path = os.path.join(scenes_out_dir, clip_name)

                    def _sc_rp_progress(sub_pct, sub_msg, _idx=idx, _base=base_pct, _tot=total_sc):
                        if active_job.get("cancel_requested"):
                            raise InterruptedError("Generierung wurde vom Benutzer abgebrochen.")
                        span = max(1, int(88 / max(1, _tot)))
                        mapped = min(90, _base + int((float(sub_pct or 0) / 100.0) * span))
                        active_job["progress_pct"] = mapped
                        active_job["elapsed_sec"] = round(time.time() - t_start, 1)
                        active_job["stage"] = f"Szene {_idx + 1}/{_tot} (RefPacks): {sub_msg}"

                    sc_dur_f = float(sc.get("duration", 4.0))
                    sc_slice_audio = None
                    sc_guide_audio = None
                    if resolved_master_audio and os.path.isfile(resolved_master_audio):
                        slice_path = os.path.join(scenes_out_dir, f"{safe_title_base}_s{idx + 1:03d}.audio.wav")
                        try:
                            ok_sl, _ = _slice_audio_segment(resolved_master_audio, slice_path, audio_cursor_sec, sc_dur_f)
                            if ok_sl and os.path.isfile(slice_path):
                                sc_slice_audio = slice_path
                                sc_guide_audio = slice_path
                        except Exception as ex_aud:
                            print(f"[SB] Scene audio slice warning #{idx + 1}: {ex_aud}")
                        if resolved_guide_audio and resolved_guide_audio != resolved_master_audio and os.path.isfile(resolved_guide_audio):
                            vocal_slice_path = os.path.join(scenes_out_dir, f"{safe_title_base}_s{idx + 1:03d}.vocal.wav")
                            try:
                                ok_vs, _ = _slice_audio_segment(resolved_guide_audio, vocal_slice_path, audio_cursor_sec, sc_dur_f)
                                if ok_vs and os.path.isfile(vocal_slice_path):
                                    sc_guide_audio = vocal_slice_path
                            except Exception as ex_vs:
                                print(f"[SB] Scene vocal slice warning #{idx + 1}: {ex_vs}")

                    if sc_guide_audio and os.path.isfile(sc_guide_audio):
                        h3_res_map = {
                            "480p": (832, 480),
                            "544p": (960, 544),
                            "512x512": (512, 512),
                            "720p": (1280, 704),
                            "1080p": (1920, 1088),
                            "480p_portrait": (480, 832),
                            "544p_portrait": (544, 960),
                            "720p_portrait": (704, 1280),
                            "1080p_portrait": (1088, 1920),
                        }
                        rw, rh = h3_res_map.get(str(resolution or "544p").strip().lower(), (960, 544))
                        lat_tmp_dir = os.path.join(custom_proj_dir, "latents") if custom_proj_dir else scenes_out_dir
                        os.makedirs(lat_tmp_dir, exist_ok=True)
                        tmp_lat = os.path.join(lat_tmp_dir, f"sb_{safe_title_base}_s{idx + 1:03d}.pass1.latent")
                        tmp_aud_lat = os.path.join(lat_tmp_dir, f"sb_{safe_title_base}_s{idx + 1:03d}.pass1.audio.latent")
                        sc_ok, sc_res = _get_comfy().render_h3_scene_draft(
                            project_id=safe_title_base,
                            scene_index=1,
                            prompt=sc.get("prompt", "") or f"Cinematic shot {idx + 1}",
                            duration=sc_dur_f,
                            fps=fps,
                            width=rw,
                            height=rh,
                            seed=int(seed) + idx,
                            preview_dest_path=clip_path,
                            latent_dest_path=tmp_lat,
                            audio_latent_dest_path=tmp_aud_lat,
                            predecessor_latent_path="",
                            predecessor_audio_latent_path="",
                            overlap_frames=0,
                            first_frame_path=ff_path,
                            last_frame_path=sc.get("last_frame"),
                            turbo=turbo,
                            turbo_mode=turbo_mode,
                            refpacks=sc_refpacks,
                            plato_key=plato_key,
                            image_mode=str(sc.get("image_mode") or "reference").strip().lower(),
                            audio_path=sc_guide_audio,
                            configured_comfy_dir=str(load_config().get("comfy_dir") or ""),
                            progress_callback=_sc_rp_progress,
                            cancel_check=lambda: bool(active_job.get("cancel_requested")),
                        )
                        sc_out = clip_path if sc_ok else str(sc_res)
                    else:
                        sc_ok, sc_out = _get_comfy().render_scene(
                            prompt=sc.get("prompt", "") or f"Cinematic shot {idx + 1}",
                            duration=sc_dur_f,
                            fps=fps,
                            resolution=resolution,
                            seed=int(seed) + idx,
                            dest_path=clip_path,
                            first_frame_path=ff_path,
                            last_frame_path=sc.get("last_frame"),
                            dialogue=sc.get("dialogue", ""),
                            dialogue_lang=sc.get("dialogue_lang", "German"),
                            camera_preset=sc.get("camera_preset", ""),
                            subject_name=sc.get("subject_name", ""),
                            music_style=music_style,
                            turbo=turbo,
                            turbo_mode=turbo_mode,
                            refpacks=sc_refpacks,
                            plato_key=plato_key,
                            image_mode=str(sc.get("image_mode") or "first_frame").strip().lower(),
                            progress_callback=_sc_rp_progress,
                            cancel_check=lambda: bool(active_job.get("cancel_requested")),
                        )
                    if not sc_ok:
                        raise Exception(f"Szene {idx + 1} fehlgeschlagen: {sc_out}")
                    if sc_slice_audio and os.path.isfile(sc_slice_audio) and os.path.isfile(sc_out):
                        try:
                            mix_audio_to_quick_clip(sc_out, sc_slice_audio, sc_out, start_time=0.0, volume=1.0)
                        except Exception as ex_aud:
                            print(f"[SB] Scene audio mux warning #{idx + 1}: {ex_aud}")
                    for _tmp_a in (sc_slice_audio, sc_guide_audio):
                        if _tmp_a and os.path.isfile(_tmp_a):
                            try:
                                os.remove(_tmp_a)
                            except Exception:
                                pass
                    audio_cursor_sec += sc_dur_f
                    rendered_clips.append(sc_out)
                    prev_video_path = sc_out

                active_job["stage"] = "Füge RefPack-Szenen zusammen..."
                active_job["progress_pct"] = 92
                use_ai_upscale = auto_upscale and upscale_engine in ("seedvr2", "relayvsr", "recavsr")
                ok_s, msg = concat_segments(
                    rendered_clips,
                    film_path,
                    upscale_1080p=(auto_upscale and not use_ai_upscale),
                    bgm_path=bgm_path if bgm_path and os.path.isfile(bgm_path) else None,
                    lut_path=lut_path,
                    upscale_target=upscale_target,
                )
                if ok_s and audio_mode != "mute" and master_audio_replace_final and resolved_master_audio and os.path.isfile(resolved_master_audio) and os.path.isfile(film_path):
                    try:
                        mix_audio_to_quick_clip(
                            video_path=film_path,
                            audio_path=resolved_master_audio,
                            output_path=film_path,
                            start_time=max(0.0, float(master_audio_start or 0.0)),
                            volume=1.0,
                        )
                    except Exception as ex_ma:
                        print(f"[SB] Final master audio mux warning: {ex_ma}")
                if not ok_s:
                    raise Exception(f"Fehler beim Zusammenfügen der RefPack-Szenen: {msg}")
                ok, out_path = True, film_path
            else:
                def comfy_progress(pct, msg):
                    if active_job.get("cancel_requested"):
                        raise InterruptedError("Generierung wurde vom Benutzer abgebrochen.")
                    active_job["progress_pct"] = min(95, pct)
                    active_job["elapsed_sec"] = round(time.time() - t_start, 1)
                    active_job["stage"] = f"MiniMax H3 Diffusion: {msg}"

                ok, out_path = _get_comfy().render_storyboard_ai(
                    scenes=resolved_scenes,
                    resolution=resolution,
                    fps=fps,
                    seed=seed,
                    dest_path=film_path,
                    music_style=music_style,
                    turbo=turbo,
                    plato_key=plato_key,
                    progress_callback=comfy_progress,
                    cancel_check=lambda: bool(active_job.get("cancel_requested")),
                )

            if not ok:
                raise Exception(out_path)

            use_ai_upscale = auto_upscale and upscale_engine in ("seedvr2", "relayvsr", "recavsr")
            if (not has_refpacks) and ((auto_upscale and not use_ai_upscale) or (bgm_path and os.path.isfile(bgm_path)) or lut_path):
                active_job["stage"] = "Post-Processing Film..."
                final_film = os.path.join(get_output_dir(), f"final_{film_name}")
                ok_s, msg = concat_segments(
                    [film_path],
                    final_film,
                    upscale_1080p=(auto_upscale and not use_ai_upscale),
                    bgm_path=bgm_path,
                    lut_path=lut_path,
                    upscale_target=upscale_target,
                )
                if ok_s:
                    film_path = final_film
                    film_name = os.path.basename(final_film)

            if use_ai_upscale and os.path.isfile(film_path):
                active_job["stage"] = f"AI-Upscaling ({upscale_engine.upper()}) auf {upscale_target.upper()}..."
                apply_upscale_if_requested(
                    video_path=film_path,
                    upscale_engine=upscale_engine,
                    upscale_target=upscale_target,
                    fps=fps,
                    progress_cb=lambda pct, msg: active_job.update({"progress_pct": max(85, min(99, int(pct))), "stage": msg}),
                    cancel_cb=lambda: bool(active_job.get("cancel_requested")),
                )

            if audio_mode == "mute" and os.path.isfile(film_path):
                _strip_audio_track(film_path, "[SB]")

            elapsed_sec = round(time.time() - t_start, 1)
            mins = int(elapsed_sec // 60)
            secs = int(elapsed_sec % 60)
            active_job["elapsed_sec"] = elapsed_sec
            active_job["duration_formatted"] = f"{mins} Min. {secs} Sek." if mins > 0 else f"{secs} Sekunden"
            active_job["progress_pct"] = 100
            active_job["stage"] = "done"
            active_job["output_file"] = f"/api/video/output/{film_name}"

        else:
            # Storyboard Animatic Preview
            rendered_clips = []
            prev_video_path = None
            for idx, sc in enumerate(scenes):
                if active_job.get("cancel_requested"):
                    raise InterruptedError("Generierung wurde vom Benutzer abgebrochen.")
                active_job["current_segment"] = idx + 1
                active_job["stage"] = f"Szene {idx + 1} von {len(scenes)} (Animatic-Preview)"
                active_job["progress_pct"] = int((idx / len(scenes)) * 85)
                active_job["elapsed_sec"] = round(time.time() - t_start, 1)

                duration = float(sc.get("duration", 4.0))
                prompt = sc.get("prompt", "")
                first_frame_path = resolve_image_file(sc.get("first_frame"))
                last_frame_path = resolve_image_file(sc.get("last_frame"))

                if sc.get("from_prev") and prev_video_path and os.path.isfile(prev_video_path):
                    ext_path = os.path.join(UPLOADS_DIR, f"auto_prev_frame_scene_{idx + 1}.png")
                    ok_ext, _ = extract_last_frame(prev_video_path, ext_path)
                    if ok_ext and os.path.isfile(ext_path):
                        first_frame_path = ext_path

                clip_name = f"scene_{idx + 1}_{int(time.time())}.mp4"
                clip_path = os.path.join(get_output_dir(), clip_name)

                ok, out_path = generate_preview_clip(
                    image_path=first_frame_path,
                    last_image_path=last_frame_path,
                    prompt=prompt,
                    duration=duration,
                    output_path=clip_path,
                    fps=fps,
                    resolution=resolution,
                    title=f"Szene {idx + 1}: {sc.get('title', 'Shot')}",
                )

                if not ok:
                    raise Exception(f"Fehler bei Szene {idx + 1}: {out_path}")

                rendered_clips.append(out_path)
                prev_video_path = out_path

            if active_job.get("cancel_requested"):
                raise InterruptedError("Generierung wurde vom Benutzer abgebrochen.")

            active_job["stage"] = "Stitching Animatic Preview..."
            active_job["progress_pct"] = 90
            active_job["elapsed_sec"] = round(time.time() - t_start, 1)

            film_name = sanitize_video_title(title, default_prefix="film_animatic")
            film_path = os.path.join(get_output_dir(), film_name)

            use_ai_upscale = auto_upscale and upscale_engine in ("seedvr2", "relayvsr", "recavsr")
            ok_stitch, msg = concat_segments(
                segment_paths=rendered_clips,
                output_path=film_path,
                upscale_1080p=(auto_upscale and not use_ai_upscale),
                bgm_path=bgm_path if bgm_path and os.path.isfile(bgm_path) else None,
                lut_path=lut_path,
                upscale_target=upscale_target,
            )

            if not ok_stitch:
                raise Exception(f"Fehler beim Zusammenfügen: {msg}")

            if use_ai_upscale and os.path.isfile(film_path):
                active_job["stage"] = f"AI-Upscaling ({upscale_engine.upper()}) auf {upscale_target.upper()}..."
                apply_upscale_if_requested(
                    video_path=film_path,
                    upscale_engine=upscale_engine,
                    upscale_target=upscale_target,
                    fps=fps,
                    progress_cb=lambda pct, msg: active_job.update({"progress_pct": max(90, min(99, int(pct))), "stage": msg}),
                    cancel_cb=lambda: bool(active_job.get("cancel_requested")),
                )

            if audio_mode == "mute" and os.path.isfile(film_path):
                _strip_audio_track(film_path, "[SB]")

            elapsed_sec = round(time.time() - t_start, 1)
            mins = int(elapsed_sec // 60)
            secs = int(elapsed_sec % 60)
            active_job["elapsed_sec"] = elapsed_sec
            active_job["duration_formatted"] = f"{mins} Min. {secs} Sek." if mins > 0 else f"{secs} Sekunden"
            active_job["progress_pct"] = 100
            active_job["stage"] = "done"
            active_job["output_file"] = f"/api/video/output/{film_name}"

    except Exception as ex:
        if active_job.get("cancel_requested") or "abgebrochen" in str(ex).lower():
            active_job["stage"] = "cancelled"
            active_job["error"] = "Generierung durch Benutzer abgebrochen."
        else:
            active_job["error"] = str(ex)
            active_job["stage"] = "error"
    finally:
        active_job["is_running"] = False


def format_srt_time(seconds: float) -> str:
    millis = int((seconds - int(seconds)) * 1000)
    secs = int(seconds) % 60
    mins = (int(seconds) // 60) % 60
    hours = int(seconds) // 3600
    return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def generate_srt_content(segments: List[dict]) -> str:
    lines = []
    for i, seg in enumerate(segments, 1):
        s_time = format_srt_time(float(seg.get("start", 0.0)))
        e_time = format_srt_time(float(seg.get("end", 0.0)))
        txt = str(seg.get("text", "")).strip()
        lines.append(f"{i}\n{s_time} --> {e_time}\n{txt}\n")
    return "\n".join(lines)


def _split_storyboard_lines(idea: str) -> List[str]:
    """Split multi-line storyboard input into individual non-empty scene instructions."""
    return [line.strip() for line in (idea or "").splitlines() if line.strip()]


def _build_storyboard_llm_prompt(idea: str, shot_count: int, vibe: str) -> str:
    """Build the storyboard generation prompt, preserving 1-line-per-scene when multi-line input is given."""
    is_en = get_server_lang().startswith("en")
    meta_lang = "English" if is_en else "German"
    lines = _split_storyboard_lines(idea)
    if len(lines) > 1:
        numbered = "\n".join(f"{idx + 1}. {line}" for idx, line in enumerate(lines))
        return (
            f"You are a professional film director. The user provided {len(lines)} separate scene instructions "
            f"(one per line, in chronological order). Create exactly {len(lines)} continuous cinematic scenes "
            f"(one scene per line, in the exact same order). Keep each scene's prompt strictly focused on its "
            f"corresponding line and do NOT merge or repeat instructions from other lines.\n"
            f"Style/Vibe: '{vibe}'.\n"
            f"Scene instructions:\n{numbered}\n\n"
            f"Return ONLY a valid JSON array of {len(lines)} scene objects with fields: "
            f"'id', 'title', 'prompt', 'duration', 'camera', 'from_prev'. "
            f"Write 'title' and 'camera' in {meta_lang} (keep 'title' short, without a 'Scene N:' prefix). "
            f"Prompts must be in English, highly detailed for video diffusion models with cinematic lighting, "
            f"lens type and movement. No markdown ticks, just JSON."
        )
    return (
        f"You are a professional film director. Create a continuous {shot_count}-shot cinematic storyboard for: '{idea}'. "
        f"Style/Vibe: '{vibe}'. Return ONLY a JSON array of {shot_count} scene objects with fields: "
        f"'id', 'title', 'prompt', 'duration', 'camera', 'from_prev'. "
        f"Write 'title' and 'camera' in {meta_lang} (keep 'title' short, without a 'Scene N:' prefix). "
        f"Prompts must be in English, highly detailed for video diffusion models with cinematic lighting, "
        f"lens type and movement. No markdown ticks, just JSON."
    )


def _parse_storyboard_llm_response(raw: str, idea: str, vibe: str) -> Optional[List[dict]]:
    """Parse an LLM JSON response (array or {'scenes': [...]}) into normalized storyboard scenes."""
    text = (raw or "").strip()
    if not text:
        return None
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    parsed = json.loads(text)
    if isinstance(parsed, list):
        return _normalize_storyboard_scenes(parsed, idea, vibe)
    if isinstance(parsed, dict) and "scenes" in parsed and isinstance(parsed["scenes"], list):
        return _normalize_storyboard_scenes(parsed["scenes"], idea, vibe)
    return None


def _normalize_storyboard_scenes(raw_scenes: list, fallback_concept: str, vibe: str) -> List[dict]:
    lines = _split_storyboard_lines(fallback_concept)
    is_multiline = len(lines) > 1
    normalized = []
    for i, sc in enumerate(raw_scenes):
        if not isinstance(sc, dict):
            continue
        sc_id = sc.get("id") or (i + 1)
        scene_word = "Scene" if get_server_lang().startswith("en") else "Szene"
        title = sc.get("title") or f"{scene_word} {i + 1}"
        scene_fallback = lines[i] if (is_multiline and i < len(lines)) else (lines[-1] if is_multiline else fallback_concept)
        raw_prompt = sc.get("prompt") or scene_fallback
        prompt, _ = validate_and_preserve_h3_tags(scene_fallback, raw_prompt) if "<" in scene_fallback else (raw_prompt, True)
        duration = float(sc.get("duration", 4.0))
        camera = sc.get("camera") or "Cinematic motion"
        from_prev = bool(sc.get("from_prev", True if i > 0 else False))
        normalized.append({
            "id": sc_id,
            "title": title,
            "duration": max(2.5, min(10.0, duration)),
            "prompt": prompt,
            "camera": camera,
            "from_prev": from_prev if i > 0 else False,
            "status": "ready"
        })
    return normalized if normalized else _generate_storyboard_template(fallback_concept, len(raw_scenes) or 4, vibe)


def query_lmstudio_storyboard(
    idea: str,
    shot_count: int,
    vibe: str,
    base_url: str = "http://127.0.0.1:1234/v1",
    model: str = "",
) -> Optional[Tuple[List[dict], str]]:
    """Query LM Studio's OpenAI-compatible API for storyboard generation; returns (scenes, model_name) or None."""
    raw_base = (base_url or "http://127.0.0.1:1234").strip().rstrip("/")
    v1_url = raw_base if raw_base.endswith("/v1") else f"{raw_base}/v1"
    try:
        req_models = urllib.request.Request(f"{v1_url}/models", method="GET")
        with urllib.request.urlopen(req_models, timeout=2.5) as resp:
            mdata = json.loads(resp.read().decode("utf-8"))
        ids = [
            str(m.get("id") or "").strip()
            for m in (mdata.get("data") or [])
            if isinstance(m, dict) and str(m.get("id") or "").strip() and "embed" not in str(m.get("id") or "").lower()
        ]
        if not ids:
            return None
        chosen_model = model.strip() if model and model.strip() in ids else ""
        if not chosen_model and model and model.strip():
            req_norm = model.strip().replace("/", "_").lower()
            chosen_model = next((mid for mid in ids if req_norm in mid.replace("/", "_").lower()), "")
        if not chosen_model:
            chosen_model = ids[0]

        prompt = _build_storyboard_llm_prompt(idea, shot_count, vibe)
        payload = json.dumps({
            "model": chosen_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
            "max_tokens": 2000,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{v1_url}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        raw = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        scenes = _parse_storyboard_llm_response(raw, idea, vibe)
        if scenes:
            return scenes, chosen_model
    except Exception:
        pass
    return None


def query_ollama_storyboard(idea: str, shot_count: int, vibe: str, base_url: str = "http://127.0.0.1:11434", model: str = "llama3.2") -> Optional[List[dict]]:
    try:
        url = base_url.rstrip("/") + "/api/generate"
        prompt = _build_storyboard_llm_prompt(idea, shot_count, vibe)
        req_data = json.dumps({
            "model": model or "llama3.2",
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "keep_alive": 0,
        }).encode("utf-8")
        req = urllib.request.Request(url, data=req_data, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return _parse_storyboard_llm_response(data.get("response", ""), idea, vibe)
    except Exception:
        pass
    return None


def query_gemini_storyboard(
    idea: str,
    shot_count: int,
    vibe: str,
    api_key: str,
    model: str = "gemini-3.8-flash",
) -> Optional[List[dict]]:
    if not api_key or not api_key.strip():
        return None
    eff_model = re.sub(r"[^a-zA-Z0-9._-]", "", (model or "gemini-3.8-flash").strip()) or "gemini-3.8-flash"
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{eff_model}:generateContent"
        prompt = _build_storyboard_llm_prompt(idea, shot_count, vibe)
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"response_mime_type": "application/json"}
        }
        req_data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=req_data,
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key.strip()},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            cands = data.get("candidates", [])
            if cands:
                text_part = cands[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                return _parse_storyboard_llm_response(text_part, idea, vibe)
    except Exception:
        pass
    return None


def generate_ai_storyboard_director(idea: str, shot_count: int, vibe: str, cfg: Optional[dict] = None) -> Tuple[List[dict], str]:
    config = cfg or load_config()
    raw_provider = str(config.get("llm_provider", "auto")).strip()
    provider = raw_provider.lower()
    explicit_model = raw_provider.split("/", 1)[1].strip() if "/" in raw_provider else ""

    if provider == "auto" or provider.startswith("lmstudio") or provider.startswith("lm studio"):
        lms_res = query_lmstudio_storyboard(
            idea, shot_count, vibe,
            base_url=config.get("lmstudio_url", "http://127.0.0.1:1234/v1"),
            model=explicit_model if provider.startswith("lm") else "",
        )
        if lms_res:
            scenes, lms_model = lms_res
            return scenes, f"LM Studio ({lms_model})"

    if provider == "auto" or provider.startswith("ollama"):
        ollama_model = explicit_model if (provider.startswith("ollama") and explicit_model) else config.get("ollama_model", "llama3.2")
        scenes = query_ollama_storyboard(
            idea, shot_count, vibe,
            base_url=config.get("ollama_url", "http://127.0.0.1:11434"),
            model=ollama_model,
        )
        if scenes:
            return scenes, f"Ollama ({ollama_model})"

    if provider == "auto" or provider.startswith("gemini"):
        api_key = _resolve_gemini_key(config)
        gemini_model = (explicit_model if (provider.startswith("gemini") and explicit_model) else (config.get("gemini_model") or "gemini-3.8-flash")).strip()
        if api_key:
            scenes = query_gemini_storyboard(idea, shot_count, vibe, api_key, model=gemini_model)
            if scenes:
                return scenes, f"Gemini AI ({gemini_model})"

    # Fallback to enhanced cinematic heuristics
    return _generate_storyboard_template(idea, shot_count, vibe), "Cinematic Director Engine"


def analyze_image_prompt(
    image_path: str,
    cfg: Optional[dict] = None,
    custom_instruction: Optional[str] = None,
) -> Tuple[Optional[str], str]:
    """Generates a detailed English video diffusion prompt from a reference image using Gemini, Ollama, or LM Studio Vision."""
    config = cfg or load_config()
    provider_raw = str(config.get("llm_provider", "auto")).strip()
    provider = provider_raw.lower()
    instruction = custom_instruction or (
        "Describe this image as a concise, vivid English prompt for AI video generation "
        "(MiniMax H3 / Wan 2.2). Include subject, clothing/details, setting, lighting, "
        "camera framing, and natural subtle motion. Return ONLY the prompt text, no markdown."
    )

    try:
        with open(image_path, "rb") as f:
            img_bytes = f.read()
        img_b64 = base64.b64encode(img_bytes).decode("ascii")
    except Exception:
        return None, ""

    ext = os.path.splitext(image_path)[1].lower()
    mime = "image/png" if ext == ".png" else ("image/webp" if ext == ".webp" else "image/jpeg")

    if provider in ("auto", "gemini"):
        api_key = _resolve_gemini_key(config)
        gemini_model = re.sub(
            r"[^a-zA-Z0-9._-]",
            "",
            (config.get("gemini_model") or "gemini-3.8-flash").strip(),
        ) or "gemini-3.8-flash"
        if api_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent?key={api_key}"
                body = {
                    "contents": [{
                        "parts": [
                            {"text": instruction},
                            {"inline_data": {"mime_type": mime, "data": img_b64}},
                        ]
                    }]
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(body).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    cands = data.get("candidates", [])
                    if cands:
                        txt = cands[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                        if txt:
                            return txt, f"Gemini ({gemini_model})"
            except Exception:
                pass

    if provider in ("auto", "ollama"):
        ollama_url = config.get("ollama_url", "http://127.0.0.1:11434").rstrip("/")
        ollama_model = (config.get("ollama_model") or "llama3.2").strip()
        try:
            req_data = json.dumps({
                "model": ollama_model,
                "prompt": instruction,
                "images": [img_b64],
                "stream": False,
                "keep_alive": 0,
            }).encode("utf-8")
            req = urllib.request.Request(
                ollama_url + "/api/generate",
                data=req_data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                txt = (data.get("response") or "").strip()
                if txt:
                    return txt, f"Ollama ({ollama_model})"
        except Exception:
            pass

    if provider == "auto" or provider.startswith("lmstudio"):
        lms_url = str(config.get("lmstudio_url") or "http://127.0.0.1:1234").rstrip("/")
        lms_model = ""
        if "/" in provider_raw and provider.startswith("lmstudio"):
            lms_model = provider_raw.split("/", 1)[1].strip()
        if not lms_model:
            lms_model = str(config.get("lmstudio_model") or "").strip()
        if lms_model:
            try:
                lms_body = json.dumps({
                    "model": lms_model,
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": instruction},
                            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img_b64}"}},
                        ],
                    }],
                    "temperature": 0.4,
                }).encode("utf-8")
                req = urllib.request.Request(
                    lms_url + "/v1/chat/completions",
                    data=lms_body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    choices = data.get("choices") or []
                    if choices:
                        txt = str(choices[0].get("message", {}).get("content", "")).strip()
                        if txt:
                            return txt, f"LM Studio ({lms_model})"
            except Exception:
                pass

    return None, ""


def _generate_storyboard_template(idea: str, shot_count: int, vibe: str) -> List[dict]:
    is_en = get_server_lang().startswith("en")
    lines = _split_storyboard_lines(idea)
    is_multiline = len(lines) > 1
    default_concept = (
        "A cinematic science-fiction adventure in a futuristic neon city"
        if is_en
        else "Ein cineastisches Science-Fiction Abenteuer in einer futuristischen Neon-Stadt"
    )
    base_concept = idea.strip() or default_concept
    styles = {
        "cinematic": "cinematic lighting, anamorphic lens, 8k, photorealistic, shallow depth of field",
        "anime": "high quality anime style, makoto shinkai aesthetics, vibrant colors, detailed lineart",
        "documentary": "natural documentary style, handheld camera, raw realism, natural ambient sunlight",
        "cyberpunk": "neon lights, rainy reflective asphalt, holographic billboards, volumetric mist",
    }
    style_suffix = styles.get(vibe, styles["cinematic"])

    if is_en:
        phases = [
            ("Establishing Shot", "Wide-angle panorama of the scenery, smooth forward camera push.", 5.0),
            ("Medium Shot / Subject Focus", "Camera approaches the main subject, focusing on motion and detail.", 4.5),
            ("Close-Up & Action", "Close-up of emotion and expression, dynamic lighting, dramatic accents.", 4.0),
            ("Climax / Tension", "Dynamic camera orbit or fast push-in, peak of the action.", 4.0),
            ("Resolution / Final Glow", "Gentle pull-back into a wide shot as the atmosphere settles.", 5.0),
        ]
    else:
        phases = [
            ("Establishing Shot", "Weitwinkel-Panorama der Szenerie, ruhige Kamerabewegung nach vorne.", 5.0),
            ("Medium Shot / Subject Focus", "Die Kamera nähert sich der Hauptfigur, Fokus auf Bewegung und Detail.", 4.5),
            ("Close-Up & Action", "Nahaufnahme von Emotion und Mimik, dynamischer Lichteinfall, dramatische Akzente.", 4.0),
            ("Climax / Tension", "Dynamische Kameradrehung oder schnelle Vorwärtsfahrt, Höhepunkt der Handlung.", 4.0),
            ("Resolution / Final Glow", "Sanftes Weggleiten der Kamera in die Totale, Ausklingen der Atmosphäre.", 5.0),
        ]

    scene_word = "Scene" if is_en else "Szene"
    effective_count = len(lines) if is_multiline else shot_count
    segments = []
    for i in range(effective_count):
        phase_idx = min(i, len(phases) - 1)
        phase_title, camera_move, duration = phases[phase_idx]
        scene_concept = lines[i] if is_multiline else base_concept

        prompt_text = f"{scene_concept}. {camera_move}. {style_suffix}"
        segments.append({
            "id": i + 1,
            "title": f"{scene_word} {i + 1}: {phase_title}",
            "duration": duration,
            "prompt": prompt_text,
            "from_prev": True if i > 0 else False,
            "camera": camera_move,
            "status": "ready",
        })

    return segments


# ---------------------------------------------------------------------------
# OBVPM Timeline Project Persistence & Background Worker
# ---------------------------------------------------------------------------
def _obvpm_projects_dir() -> str:
    d = os.path.join(DATA_DIR or os.getcwd(), "obvpm_projects")
    os.makedirs(d, exist_ok=True)
    return d


def _sanitize_obvpm_project(raw_name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(raw_name or "obvpm_film01")).strip("_")
    return cleaned or "obvpm_film01"


def _obvpm_meta_path(project: str) -> str:
    return os.path.join(_obvpm_projects_dir(), f"{_sanitize_obvpm_project(project)}.json")


def _load_obvpm_project_meta(project: str) -> dict:
    safe = _sanitize_obvpm_project(project)
    meta_file = _obvpm_meta_path(safe)
    data = _read_config_json(meta_file) or {}
    if not data.get("sequence"):
        # Also detect an existing auto_sequence.txt written by h3_autorun.py
        try:
            c_out = _get_comfy().get_comfy_output_dir()
            if c_out:
                for cand in (
                    os.path.join(c_out, "_obvpm", safe, "auto_sequence.txt"),
                    os.path.join(c_out, safe, "auto_sequence.txt"),
                ):
                    if os.path.isfile(cand):
                        with open(cand, "r", encoding="utf-8") as f:
                            seq = [ln.strip() for ln in f if ln.strip() and not ln.strip().startswith("#")]
                        if seq:
                            data = {
                                "project": safe,
                                "sequence": seq,
                                "updated_at": os.path.getmtime(cand),
                            }
                            break
        except Exception:
            pass
    return data


def _save_obvpm_project_meta(
    project: str,
    sequence: List[str],
    scene_count: int = 0,
    last_output: str = "",
    master_audio_file: str = "",
    master_audio_start: float = 0.0,
    last_render_sec: Optional[float] = None,
    last_render_formatted: str = "",
) -> None:
    safe = _sanitize_obvpm_project(project)
    existing = _read_config_json(_obvpm_meta_path(safe)) or {}
    payload = {
        "project": safe,
        "sequence": [str(s).replace("\\", "/").strip() for s in sequence if str(s).strip()],
        "completed_scenes": len(sequence),
        "total_scenes": max(len(sequence), int(scene_count or 0)),
        "last_output": last_output,
        "master_audio_file": str(master_audio_file or "").strip(),
        "master_audio_start": max(0.0, float(master_audio_start or 0.0)),
        "updated_at": time.time(),
    }
    if last_render_sec is not None:
        payload["last_render_sec"] = round(float(last_render_sec), 1)
    elif existing.get("last_render_sec") is not None:
        payload["last_render_sec"] = existing.get("last_render_sec")
    if last_render_formatted:
        payload["last_render_formatted"] = str(last_render_formatted).strip()
    elif existing.get("last_render_formatted"):
        payload["last_render_formatted"] = existing.get("last_render_formatted")
    try:
        _atomic_write_json(_obvpm_meta_path(safe), payload)
    except Exception as ex:
        print(f"[OBVPM] Project metadata save failed: {ex}")

    # Mirror auto_sequence.txt into ComfyUI output/_obvpm/<project>/ (or legacy <project>/) for compatibility
    try:
        comfy = _get_comfy()
        c_out = comfy.get_comfy_output_dir()
        if c_out and os.path.isdir(c_out):
            base_folder = comfy.resolve_obvpm_base_folder(safe)
            proj_dir = os.path.join(c_out, *base_folder.split("/"))
            os.makedirs(proj_dir, exist_ok=True)
            with open(os.path.join(proj_dir, "auto_sequence.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(payload["sequence"]) + ("\n" if payload["sequence"] else ""))
    except Exception:
        pass


def _list_obvpm_projects() -> List[dict]:
    items: Dict[str, dict] = {}
    pdir = _obvpm_projects_dir()
    try:
        for fn in os.listdir(pdir):
            if fn.lower().endswith(".json"):
                d = _read_config_json(os.path.join(pdir, fn))
                if d and d.get("project"):
                    items[d["project"]] = d
    except Exception:
        pass
    # Also scan ComfyUI output folder (_obvpm/ and legacy root) for auto_sequence.txt projects
    try:
        c_out = _get_comfy().get_comfy_output_dir()
        if c_out and os.path.isdir(c_out):
            scan_roots = [os.path.join(c_out, "_obvpm"), c_out]
            for root_dir in scan_roots:
                if not os.path.isdir(root_dir):
                    continue
                for entry in os.listdir(root_dir):
                    if entry in items or entry == "_obvpm":
                        continue
                    seq_txt = os.path.join(root_dir, entry, "auto_sequence.txt")
                    if os.path.isfile(seq_txt):
                        with open(seq_txt, "r", encoding="utf-8") as f:
                            seq = [ln.strip() for ln in f if ln.strip() and not ln.strip().startswith("#")]
                        if seq:
                            items[entry] = {
                                "project": entry,
                                "sequence": seq,
                                "completed_scenes": len(seq),
                                "total_scenes": len(seq),
                                "updated_at": os.path.getmtime(seq_txt),
                            }
    except Exception:
        pass
    return sorted(items.values(), key=lambda x: float(x.get("updated_at") or 0), reverse=True)


def _compute_obvpm_scene_audio_windows(
    scenes: List[dict],
    default_duration: float = 8.0,
    overlap_window: int = 39,
    fps: int = 24,
    master_audio_start: float = 0.0,
) -> List[Tuple[float, float]]:
    """Computes (start_sec, duration_sec) slices matching OBVPM H3Timeline overlap semantics."""
    safe_fps = float(max(1, int(fps or 24)))
    overlap_sec = max(5, int(overlap_window or 39)) / safe_fps
    cursor = max(0.0, float(master_audio_start or 0.0))
    windows: List[Tuple[float, float]] = []
    for idx, sc in enumerate(scenes or []):
        dur = max(2.0, min(20.0, float(sc.get("duration") or default_duration or 8.0)))
        start_sec = max(0.0, cursor - overlap_sec) if idx > 0 else cursor
        windows.append((round(start_sec, 4), round(dur, 4)))
        cursor = start_sec + dur
    return windows


def _slice_audio_segment(src_path: str, dst_path: str, start_sec: float, duration_sec: float) -> Tuple[bool, str]:
    """Slices a WAV (32kHz stereo PCM) segment from src_path using FFmpeg."""
    if not src_path or not os.path.isfile(src_path):
        return False, "Quelldatei nicht gefunden."
    if not is_ffmpeg_available():
        return False, "FFmpeg ist nicht verfügbar."
    try:
        dur_s = max(0.5, float(duration_sec))
        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{max(0.0, float(start_sec)):.3f}",
            "-i", src_path,
            "-t", f"{dur_s:.3f}",
            "-vn",
            "-af", f"apad=whole_dur={dur_s:.3f}",
            "-acodec", "pcm_s16le",
            "-ar", "32000",
            "-ac", "2",
            dst_path,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120, creationflags=NO_WINDOW_FLAG)
        if res.returncode == 0 and os.path.isfile(dst_path) and os.path.getsize(dst_path) > 44:
            return True, dst_path
        err = (res.stderr or "")[-240:].strip()
        return False, f"FFmpeg Audio-Slicing fehlgeschlagen: {err}"
    except Exception as ex:
        return False, f"Audio-Slicing Fehler: {ex}"


def _mux_master_audio_onto_video(video_path: str, audio_path: str, dst_path: str, start_sec: float = 0.0) -> Tuple[bool, str]:
    """Replaces the video's audio track with the untouched master audio (lossless video copy)."""
    if not video_path or not os.path.isfile(video_path):
        return False, "Videodatei nicht gefunden."
    if not audio_path or not os.path.isfile(audio_path):
        return False, "Master-Audiodatei nicht gefunden."
    if not is_ffmpeg_available():
        return False, "FFmpeg ist nicht verfügbar."
    try:
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-ss", f"{max(0.0, float(start_sec)):.3f}",
            "-i", audio_path,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            dst_path,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180, creationflags=NO_WINDOW_FLAG)
        if res.returncode == 0 and os.path.isfile(dst_path) and os.path.getsize(dst_path) > 1000:
            return True, dst_path
        err = (res.stderr or "")[-240:].strip()
        return False, f"FFmpeg Audio-Mux fehlgeschlagen: {err}"
    except Exception as ex:
        return False, f"Audio-Mux Fehler: {ex}"


def _render_obvpm_chain_worker(
    project: str,
    scenes: List[dict],
    title: str = "",
    resolution: str = "544p",
    fps: int = 24,
    seed: int = 424242,
    randomize_seed: bool = False,
    overlap_window: int = 39,
    default_duration: float = 8.0,
    existing_sequence: Optional[List[str]] = None,
    start_index: int = 0,
    turbo: bool = True,
    turbo_mode: str = "",
    prefer_4step: bool = True,
    use_pdd_acc: bool = False,
    h3_temporal_desmear: bool = False,
    reuse_scene1_ref: bool = False,
    auto_upscale: bool = False,
    upscale_engine: str = "ffmpeg",
    upscale_target: str = "1080p",
    bgm_path: str = "",
    lut: str = "",
    plato_key: str = "",
    crf: int = 16,
    master_audio_file: str = "",
    master_audio_start: float = 0.0,
    master_audio_replace_final: bool = True,
    master_audio_isolate_vocals: bool = False,
    refpacks: Optional[List[dict]] = None,
    audio_mode: str = "native",
):
    global active_job
    t_start = time.time()
    lut_path = resolve_lut_file(lut)
    film_name = sanitize_video_title(title or project, default_prefix="obvpm_film")
    film_path = os.path.join(get_output_dir(), film_name)
    audio_slice_dir: Optional[str] = None

    try:
        resolved_master_audio = resolve_audio_file(master_audio_file) if master_audio_file else None
        resolved_guide_audio = resolved_master_audio
        if master_audio_isolate_vocals and resolved_master_audio and os.path.isfile(resolved_master_audio):
            try:
                vocal_cache_dir = os.path.join(get_output_dir(), "_vocal_guide_cache")
                os.makedirs(vocal_cache_dir, exist_ok=True)
                st = os.stat(resolved_master_audio)
                key_src = f"{os.path.abspath(resolved_master_audio)}|{st.st_size}|{int(st.st_mtime)}"
                cache_hash = hashlib.sha1(key_src.encode("utf-8", errors="ignore")).hexdigest()[:12]
                vocals_cache_path = os.path.join(vocal_cache_dir, f"vocals_guide_{cache_hash}.wav")
                if os.path.isfile(vocals_cache_path) and os.path.getsize(vocals_cache_path) > 1024:
                    resolved_guide_audio = vocals_cache_path
                    print(f"[OBVPM] Vocal-Isolation Cache Treffer: {vocals_cache_path}")
                else:
                    active_job["stage"] = "Isoliere Vocals aus Master-Audio für Lipsync..."
                    def _obvpm_iso_prog(pct: int, msg: str) -> None:
                        active_job["progress_pct"] = max(1, min(8, int(pct * 0.08)))
                        active_job["stage"] = f"[Vocal-Isolation] {msg}"
                    ok_iso, iso_res = _get_comfy().isolate_vocals_audio(
                        audio_path=resolved_master_audio,
                        dest_wav_path=vocals_cache_path,
                        progress_callback=_obvpm_iso_prog,
                        cancel_check=lambda: bool(active_job.get("cancel_requested")),
                    )
                    if ok_iso and os.path.isfile(vocals_cache_path):
                        resolved_guide_audio = vocals_cache_path
                        print(f"[OBVPM] Vocal-Isolation OK: {vocals_cache_path}")
                    else:
                        print(f"[OBVPM] Vocal-Isolation WARN (nutze Master-Audio): {iso_res}")
            except Exception as ex_iso:
                print(f"[OBVPM] Vocal-Isolation exception (nutze Master-Audio): {ex_iso}")
        audio_windows = _compute_obvpm_scene_audio_windows(
            scenes=scenes,
            default_duration=default_duration,
            overlap_window=overlap_window,
            fps=fps,
            master_audio_start=master_audio_start,
        )
        has_scene_audio_override = False
        resolved_scenes = []
        for idx, sc in enumerate(scenes):
            sc_copy = dict(sc)
            if sc.get("first_frame"):
                sc_copy["first_frame"] = resolve_image_file(sc.get("first_frame"))
            if sc.get("last_frame"):
                sc_copy["last_frame"] = resolve_image_file(sc.get("last_frame"))

            override_aud = resolve_audio_file(sc.get("audio_file")) if sc.get("audio_file") else None
            if override_aud:
                sc_copy["audio_file"] = override_aud
                sc_copy["audio_is_override"] = True
                has_scene_audio_override = True
            elif resolved_guide_audio and is_ffmpeg_available() and idx >= start_index:
                if audio_slice_dir is None:
                    audio_slice_dir = tempfile.mkdtemp(prefix="obvpm_aud_")
                s_start, s_dur = audio_windows[idx]
                slice_path = os.path.join(audio_slice_dir, f"scene_{idx + 1:03d}.wav")
                ok_sl, sl_res = _slice_audio_segment(resolved_guide_audio, slice_path, s_start, s_dur)
                if ok_sl:
                    sc_copy["audio_file"] = sl_res
                    sc_copy["audio_is_override"] = False
                else:
                    print(f"[OBVPM] Audio-Slice Szene {idx + 1} übersprungen: {sl_res}")
                    sc_copy["audio_file"] = None
            else:
                sc_copy["audio_file"] = None
            resolved_scenes.append(sc_copy)

        def _seq_cb(seq_list: List[str], done_count: int):
            active_job["current_segment"] = done_count
            _save_obvpm_project_meta(
                project,
                seq_list,
                scene_count=len(scenes),
                master_audio_file=master_audio_file,
                master_audio_start=master_audio_start,
            )

        def _progress_cb(pct, msg):
            if active_job.get("cancel_requested"):
                raise InterruptedError("Generierung wurde vom Benutzer abgebrochen.")
            active_job["progress_pct"] = min(94, int(pct))
            active_job["elapsed_sec"] = round(time.time() - t_start, 1)
            active_job["stage"] = str(msg)

        first_scene_mode = str((scenes[0].get("image_mode") if scenes else "") or "reference").strip().lower()
        if first_scene_mode not in ("first_frame", "reference"):
            first_scene_mode = "reference"

        comfy_cfg_dir = load_config().get("comfy_dir", "")
        ok, res_path, final_seq = _get_comfy().render_obvpm_chain(
            project=project,
            scenes=resolved_scenes,
            resolution=resolution,
            seed=seed,
            dest_path=film_path,
            existing_sequence=existing_sequence,
            start_index=start_index,
            overlap_window=overlap_window,
            default_duration=default_duration,
            turbo=turbo,
            turbo_mode=turbo_mode,
            prefer_4step=prefer_4step,
            use_pdd_acc=use_pdd_acc,
            h3_temporal_desmear=h3_temporal_desmear,
            reuse_scene1_ref=reuse_scene1_ref,
            randomize_seed=randomize_seed,
            plato_key=plato_key,
            image_mode=first_scene_mode,
            crf=crf,
            configured_comfy_dir=comfy_cfg_dir,
            refpacks=refpacks,
            sequence_save_cb=_seq_cb,
            progress_callback=_progress_cb,
            cancel_check=lambda: bool(active_job.get("cancel_requested")),
        )
        if final_seq:
            _save_obvpm_project_meta(
                project,
                final_seq,
                scene_count=len(scenes),
                last_output=(film_name if ok else ""),
                master_audio_file=master_audio_file,
                master_audio_start=master_audio_start,
            )
        if not ok:
            raise Exception(res_path)

        # Smart final master-audio mux: only replace when no per-scene audio override is active
        if resolved_master_audio and master_audio_replace_final and is_ffmpeg_available():
            if has_scene_audio_override:
                print("[OBVPM] Final-Mux übersprungen: Mindestens eine Szene nutzt ein eigenes Audio-Override.")
            else:
                active_job["stage"] = "Lege Original-Master-Audio unter das Video..."
                mux_path = os.path.join(get_output_dir(), f".tmp_masteraud_{film_name}")
                ok_mux, mux_res = _mux_master_audio_onto_video(
                    video_path=film_path,
                    audio_path=resolved_master_audio,
                    dst_path=mux_path,
                    start_sec=master_audio_start,
                )
                if ok_mux:
                    try:
                        os.replace(mux_path, film_path)
                    except Exception as rep_ex:
                        print(f"[OBVPM] Konnte gemuxtes Master-Audio nicht über {film_name} ersetzen: {rep_ex}")
                        film_path = mux_path
                        film_name = os.path.basename(mux_path)
                else:
                    if os.path.isfile(mux_path):
                        try:
                            os.remove(mux_path)
                        except Exception:
                            pass
                    print(f"[OBVPM] Final-Mux fehlgeschlagen (behalte generiertes Audio): {mux_res}")

        use_ai_upscale = auto_upscale and upscale_engine in ("seedvr2", "relayvsr", "recavsr")
        if (auto_upscale and not use_ai_upscale) or (bgm_path and os.path.isfile(bgm_path)) or lut_path:
            active_job["stage"] = "Post-Processing OBVPM-Film..."
            post_name = f"final_{film_name}"
            post_path = os.path.join(get_output_dir(), post_name)
            ok_s, _msg = concat_segments(
                [film_path],
                post_path,
                upscale_1080p=(auto_upscale and not use_ai_upscale),
                bgm_path=bgm_path if bgm_path and os.path.isfile(bgm_path) else None,
                lut_path=lut_path,
                upscale_target=upscale_target,
            )
            if ok_s:
                film_path = post_path
                film_name = post_name

        if use_ai_upscale and os.path.isfile(film_path):
            active_job["stage"] = f"AI-Upscaling ({upscale_engine.upper()}) auf {upscale_target.upper()}..."
            apply_upscale_if_requested(
                video_path=film_path,
                upscale_engine=upscale_engine,
                upscale_target=upscale_target,
                fps=fps,
                crf=int(crf),
                progress_cb=lambda pct, msg: active_job.update({"progress_pct": max(90, min(99, int(pct))), "stage": msg}),
                cancel_cb=lambda: bool(active_job.get("cancel_requested")),
            )

        if audio_mode == "mute" and os.path.isfile(film_path):
            _strip_audio_track(film_path, "[OBVPM]")

        elapsed_sec = round(time.time() - t_start, 1)
        mins = int(elapsed_sec // 60)
        secs = int(elapsed_sec % 60)
        duration_fmt = f"{mins} Min. {secs} Sek." if mins > 0 else f"{secs} Sekunden"
        active_job["elapsed_sec"] = elapsed_sec
        active_job["duration_formatted"] = duration_fmt
        _save_obvpm_project_meta(
            project,
            final_seq,
            scene_count=len(scenes),
            last_output=film_name,
            master_audio_file=master_audio_file,
            master_audio_start=master_audio_start,
            last_render_sec=elapsed_sec,
            last_render_formatted=duration_fmt,
        )
        active_job["progress_pct"] = 100
        active_job["stage"] = "done"
        active_job["output_file"] = f"/api/video/output/{film_name}"
    except Exception as ex:
        active_job["error"] = str(ex)
        active_job["stage"] = "error"
    finally:
        if audio_slice_dir and os.path.isdir(audio_slice_dir):
            try:
                shutil.rmtree(audio_slice_dir, ignore_errors=True)
            except Exception:
                pass
        active_job["is_running"] = False


# ---------------------------------------------------------------------------
# Clean-Room MiniMax H3 Two-Pass Latent Storage & Workers
# ---------------------------------------------------------------------------

_H3TP_RES_MAP = {
    "480p": (832, 480),
    "544p": (960, 544),
    "512x512": (512, 512),
    "720p": (1280, 704),
    "1080p": (1920, 1088),
    "480p_portrait": (480, 832),
    "544p_portrait": (544, 960),
    "720p_portrait": (704, 1280),
    "1080p_portrait": (1088, 1920),
    "480x832": (480, 832),
    "544x960": (544, 960),
    "960x544": (960, 544),
    "720x1280": (704, 1280),
    "1080x1920": (1088, 1920),
}


def _h3tp_resolution_dims(resolution: str) -> Tuple[int, int]:
    return _H3TP_RES_MAP.get(str(resolution or "480p").strip().lower(), (832, 480))


def _h3tp_root() -> str:
    root = os.path.join(DATA_DIR, "h3_twopass")
    os.makedirs(root, exist_ok=True)
    return root


def _sanitize_h3tp_id(raw_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", str(raw_id or "").strip()).strip("_-")
    return cleaned[:64] if cleaned else ""


def _h3tp_draft_dir(draft_id: str) -> str:
    safe = _sanitize_h3tp_id(draft_id)
    if not safe:
        raise ValueError("Invalid draft_id")
    root = os.path.abspath(_h3tp_root())
    target = os.path.abspath(os.path.join(root, safe))
    if os.path.commonpath([root, target]) != root:
        raise ValueError("Invalid draft path")
    return target


def _h3tp_meta_path(draft_id: str) -> str:
    return os.path.join(_h3tp_draft_dir(draft_id), "meta.json")


def _load_h3tp_meta(draft_id: str) -> Optional[dict]:
    try:
        mp = _h3tp_meta_path(draft_id)
    except ValueError:
        return None
    if not os.path.isfile(mp):
        return None
    try:
        with open(mp, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _save_h3tp_meta(draft_id: str, meta: dict) -> None:
    d_dir = _h3tp_draft_dir(draft_id)
    os.makedirs(d_dir, exist_ok=True)
    _atomic_write_json(os.path.join(d_dir, "meta.json"), meta)


def _dir_size_bytes(path: str) -> int:
    total = 0
    if not os.path.isdir(path):
        return 0
    for root, _dirs, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total


def _list_h3tp_drafts() -> List[dict]:
    root = _h3tp_root()
    drafts: List[dict] = []
    if not os.path.isdir(root):
        return drafts
    for entry in os.listdir(root):
        safe = _sanitize_h3tp_id(entry)
        if not safe or safe != entry:
            continue
        d_dir = os.path.join(root, safe)
        if not os.path.isdir(d_dir):
            continue
        meta = _load_h3tp_meta(safe)
        latent_path = os.path.join(d_dir, "pass1.latent")
        has_latent = os.path.isfile(latent_path)
        latent_bytes = os.path.getsize(latent_path) if has_latent else 0
        total_bytes = _dir_size_bytes(d_dir)
        item = dict(meta) if meta else {
            "id": safe,
            "title": safe,
            "prompt": "",
            "created_at": os.path.getmtime(d_dir),
            "updated_at": os.path.getmtime(d_dir),
        }
        item["id"] = safe
        item["has_latent"] = has_latent
        item["latent_size_bytes"] = latent_bytes
        item["latent_size_mb"] = round(latent_bytes / (1024 * 1024), 2)
        item["total_size_bytes"] = total_bytes
        item["total_size_mb"] = round(total_bytes / (1024 * 1024), 2)
        drafts.append(item)
    drafts.sort(key=lambda x: float(x.get("updated_at") or x.get("created_at") or 0), reverse=True)
    return drafts


def _get_h3tp_storage_stats(drafts: Optional[List[dict]] = None) -> dict:
    items = drafts if drafts is not None else _list_h3tp_drafts()
    total_bytes = sum(int(d.get("total_size_bytes") or 0) for d in items)
    latent_bytes = sum(int(d.get("latent_size_bytes") or 0) for d in items)
    return {
        "draft_count": len(items),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "latent_bytes": latent_bytes,
        "latent_mb": round(latent_bytes / (1024 * 1024), 2),
    }


def _delete_h3tp_draft(draft_id: str, delete_outputs: bool = False) -> Tuple[bool, int]:
    try:
        d_dir = _h3tp_draft_dir(draft_id)
    except ValueError:
        return False, 0
    if not os.path.isdir(d_dir):
        return False, 0
    freed = _dir_size_bytes(d_dir)
    if delete_outputs:
        meta = _load_h3tp_meta(draft_id) or {}
        out_dir = os.path.abspath(get_output_dir())
        for key in ("preview_file", "last_final_file", "last_redecode_file"):
            fn = os.path.basename(str(meta.get(key) or "").strip())
            if not fn:
                continue
            cand = os.path.abspath(os.path.join(out_dir, fn))
            if os.path.commonpath([out_dir, cand]) == out_dir and os.path.isfile(cand):
                try:
                    freed += os.path.getsize(cand)
                    os.remove(cand)
                except OSError:
                    pass
    shutil.rmtree(d_dir, ignore_errors=True)
    return True, freed


def _cleanup_h3tp_drafts(
    max_age_days: Optional[float] = None,
    keep_latest: Optional[int] = None,
    delete_all: bool = False,
) -> dict:
    drafts = _list_h3tp_drafts()
    now = time.time()
    deleted_ids: List[str] = []
    freed_bytes = 0

    for idx, d in enumerate(drafts):
        should_delete = False
        if delete_all:
            should_delete = True
        elif keep_latest is not None and idx >= max(0, int(keep_latest)):
            should_delete = True
        elif max_age_days is not None:
            age_days = (now - float(d.get("updated_at") or d.get("created_at") or now)) / 86400.0
            if age_days >= float(max_age_days):
                should_delete = True

        if should_delete:
            ok_del, freed = _delete_h3tp_draft(d["id"], delete_outputs=False)
            if ok_del:
                deleted_ids.append(d["id"])
                freed_bytes += freed

    return {
        "deleted_count": len(deleted_ids),
        "deleted_ids": deleted_ids,
        "freed_bytes": freed_bytes,
        "freed_mb": round(freed_bytes / (1024 * 1024), 2),
    }


def _video_has_audio_stream(video_path: str) -> bool:
    if not video_path or not os.path.isfile(video_path):
        return False
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-select_streams", "a", "-of", "json", video_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=20,
            creationflags=NO_WINDOW_FLAG,
        )
        return bool(probe.stdout and '"codec_type": "audio"' in probe.stdout)
    except Exception:
        return False


def _remux_audio_from_source(target_video: str, audio_source_video: str) -> Tuple[bool, str]:
    """Replaces or adds the audio track on target_video from audio_source_video without re-encoding video."""
    if not is_ffmpeg_available():
        return False, "FFmpeg nicht verfügbar."
    if not (os.path.isfile(target_video) and os.path.isfile(audio_source_video)):
        return False, "Video- oder Audio-Quelldatei fehlt."
    if not _video_has_audio_stream(audio_source_video):
        return False, "Quell-Draft enthält keinen Audiostream."

    tmp_out = f"{target_video}.remux.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-i", os.path.abspath(target_video),
        "-i", os.path.abspath(audio_source_video),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        os.path.abspath(tmp_out),
    ]
    try:
        res = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=180,
            creationflags=NO_WINDOW_FLAG,
        )
        if res.returncode == 0 and os.path.isfile(tmp_out) and os.path.getsize(tmp_out) > 0:
            os.replace(tmp_out, target_video)
            return True, target_video
        if os.path.isfile(tmp_out):
            os.remove(tmp_out)
        return False, (res.stderr or "FFmpeg Audio-Remux fehlgeschlagen.")[-240:]
    except Exception as ex:
        if os.path.isfile(tmp_out):
            try:
                os.remove(tmp_out)
            except OSError:
                pass
        return False, str(ex)


def _h3tp_draft_worker(
    draft_id: str,
    title: str,
    prompt: str,
    duration: float,
    fps: int,
    resolution: str,
    width: int,
    height: int,
    seed: int,
    first_frame: Optional[str],
    last_frame: Optional[str],
    turbo: bool,
    turbo_mode: str,
    refpacks: List[dict],
    h3_chunk_ffn: bool,
    h3_fused_mod: bool,
    plato_key: str,
    image_mode: str,
    preview_crf: int,
    steps_override: Optional[int],
    source_mode: str = "quick",
    extra_lora: Optional[str] = None,
    extra_lora_strength: float = 0.85,
    end_hold: float = 0.0,
    audio_file: str = "",
    audio_start: float = 0.0,
    audio_volume: float = 1.0,
    audio_mode: str = "native",
    profile: str = "",
    project_dir: str = "",
) -> None:
    t_start = time.time()
    try:
        d_dir = _h3tp_draft_dir(draft_id)
        os.makedirs(d_dir, exist_ok=True)
        latent_path = os.path.join(d_dir, "pass1.latent")
        preview_name = sanitize_video_title(f"{title}_draft", default_prefix="h3tp_draft")
        eff_out_dir = get_output_dir()
        use_custom_dir = False
        if project_dir and str(project_dir).strip():
            try:
                cand_dir = os.path.abspath(str(project_dir).strip())
                os.makedirs(cand_dir, exist_ok=True)
                eff_out_dir = cand_dir
                use_custom_dir = True
            except Exception:
                pass
        preview_path = os.path.join(eff_out_dir, preview_name)

        def _prog(pct: int, msg: str) -> None:
            active_job["progress_pct"] = pct
            active_job["stage"] = msg

        ok, res = _get_comfy().render_h3_twopass_draft(
            draft_id=draft_id,
            prompt=prompt,
            duration=duration,
            fps=fps,
            width=width,
            height=height,
            seed=seed,
            preview_dest_path=preview_path,
            latent_dest_path=latent_path,
            first_frame_path=first_frame,
            last_frame_path=last_frame,
            turbo=turbo,
            turbo_mode=turbo_mode,
            extra_lora=extra_lora,
            extra_lora_strength=extra_lora_strength,
            refpacks=refpacks,
            h3_chunk_ffn=h3_chunk_ffn,
            h3_fused_mod=h3_fused_mod,
            plato_key=plato_key,
            image_mode=image_mode,
            preview_crf=preview_crf,
            steps_override=steps_override,
            profile=profile,
            progress_callback=_prog,
            cancel_check=lambda: bool(active_job.get("cancel_requested")),
        )
        elapsed_sec = round(time.time() - t_start, 1)
        active_job["elapsed_sec"] = elapsed_sec
        active_job["duration_formatted"] = f"{int(elapsed_sec // 60)} Min. {int(elapsed_sec % 60)} Sek." if elapsed_sec >= 60 else f"{int(elapsed_sec)} Sekunden"
        if not ok:
            active_job["error"] = res
            active_job["stage"] = "error"
            return

        if end_hold > 0 and os.path.isfile(preview_path):
            apply_end_frame_hold(preview_path, end_hold)

        if audio_mode == "bgm" and audio_file:
            resolved_aud = resolve_audio_file(audio_file)
            if resolved_aud and os.path.isfile(resolved_aud):
                mix_audio_to_quick_clip(
                    video_path=preview_path,
                    audio_path=resolved_aud,
                    output_path=preview_path,
                    start_time=audio_start,
                    volume=audio_volume,
                )

        now = time.time()
        meta = {
            "id": draft_id,
            "title": title,
            "source_mode": source_mode,
            "prompt": prompt,
            "duration": duration,
            "fps": fps,
            "resolution": resolution,
            "width": width,
            "height": height,
            "seed": seed,
            "image_mode": image_mode,
            "first_frame": first_frame or "",
            "last_frame": last_frame or "",
            "turbo": turbo,
            "turbo_mode": turbo_mode,
            "extra_lora": extra_lora or "",
            "extra_lora_strength": extra_lora_strength,
            "end_hold": end_hold,
            "audio_mode": audio_mode,
            "audio_file": audio_file,
            "audio_start": audio_start,
            "audio_volume": audio_volume,
            "plato_key": plato_key,
            "profile": profile,
            "project_dir": eff_out_dir if use_custom_dir else "",
            "preview_crf": preview_crf,
            "preview_file": preview_name,
            "preview_url": f"/api/video/h3_twopass/file?id={urllib.parse.quote(draft_id)}&kind=preview" if use_custom_dir else f"/api/video/output/{preview_name}",
            "last_final_file": "",
            "last_final_url": "",
            "last_redecode_file": "",
            "last_redecode_url": "",
            "created_at": now,
            "updated_at": now,
            "draft_elapsed_sec": elapsed_sec,
            "stages": ["draft"],
        }
        _save_h3tp_meta(draft_id, meta)
        active_job["progress_pct"] = 100
        active_job["stage"] = "done"
        active_job["output_file"] = f"/api/video/output/{preview_name}"
    except Exception as ex:
        active_job["error"] = str(ex)
        active_job["stage"] = "error"
    finally:
        active_job["is_running"] = False


def _normalize_quiet_audio_ffmpeg(video_path: str, threshold_mean_db: float = -24.0, threshold_max_db: float = -6.0) -> bool:
    """Boosts very quiet native H3 audio streams via lossless video copy + loudnorm (-16 LUFS)."""
    if not video_path or not os.path.isfile(video_path):
        return False
    ffmpeg_bin = _find_ffmpeg_bin() if "_find_ffmpeg_bin" in globals() else "ffmpeg"
    try:
        proc = subprocess.run(
            [ffmpeg_bin, "-v", "info", "-i", video_path, "-af", "volumedetect", "-f", "null", os.devnull],
            capture_output=True,
            text=True,
            timeout=60,
        )
        out = (proc.stderr or "") + "\n" + (proc.stdout or "")
        m_mean = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", out)
        m_max = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", out)
        if not m_mean or not m_max:
            return False
        mean_db = float(m_mean.group(1))
        max_db = float(m_max.group(1))
        # Skip already-audible tracks and skip pure silence
        if mean_db >= threshold_mean_db or max_db >= threshold_max_db or max_db < -80.0:
            return False
        tmp_path = video_path + ".norm_tmp.mp4"
        res = subprocess.run(
            [
                ffmpeg_bin, "-y", "-v", "error",
                "-i", video_path,
                "-c:v", "copy",
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart",
                tmp_path,
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if res.returncode == 0 and os.path.isfile(tmp_path) and os.path.getsize(tmp_path) > 1024:
            os.replace(tmp_path, video_path)
            print(f"[VideoMaker] Audio normalisiert (mean={mean_db:.1f} dB, max={max_db:.1f} dB -> -16 LUFS): {os.path.basename(video_path)}")
            return True
        if os.path.isfile(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    except Exception as ex:
        print(f"[VideoMaker] Audio-Normalisierung übersprungen ({ex})")
    return False


def _make_dp_window_progress_tracker(
    total_windows: int,
    prefix: str = "",
    scene_pos: int = 0,
    scene_total: int = 1,
    pct_span: float = 96.0,
) -> Callable[[int, str], None]:
    """Smooth, monotonic progress callback across multi-window Pass-2 chunking."""
    n_win = max(1, int(total_windows or 1))
    n_scenes = max(1, int(scene_total or 1))
    st = {"win": 0, "prev_step": -1, "seen_sampling": False, "max_pct": 0}

    def _cb(pct: int, msg: str) -> None:
        m_step = re.search(r"Sampling Step\s+(\d+)\s*/\s*(\d+)", str(msg or ""))
        if m_step:
            cur_step = int(m_step.group(1))
            max_step = max(1, int(m_step.group(2)))
            if st["seen_sampling"] and cur_step < st["prev_step"]:
                st["win"] = min(n_win - 1, st["win"] + 1)
            st["seen_sampling"] = True
            st["prev_step"] = cur_step
            win_frac = max(0.0, min(1.0, cur_step / float(max_step)))
            local_frac = 0.08 + 0.86 * ((st["win"] + win_frac) / float(n_win))
        elif st["seen_sampling"]:
            # Keep progress steady between sampling nodes
            local_frac = 0.08 + 0.86 * ((st["win"] + 1.0) / float(n_win)) if pct >= 90 else (0.08 + 0.86 * (st["win"] / float(n_win)))
        else:
            local_frac = max(0.0, min(0.08, (float(pct or 0) / 100.0) * 0.08))

        overall = int(((scene_pos + local_frac) / float(n_scenes)) * pct_span)
        st["max_pct"] = max(st["max_pct"], max(1, min(98, overall)))
        active_job["progress_pct"] = st["max_pct"]
        is_en_stage = str(load_config().get("language") or "de").lower().startswith("en")
        win_word = "Window" if is_en_stage else "Fenster"
        win_tag = f" · {win_word} {st['win'] + 1}/{n_win}" if n_win > 1 and st["seen_sampling"] else ""
        if prefix:
            active_job["stage"] = f"[{prefix}{win_tag}] {msg}"
        elif win_tag:
            active_job["stage"] = f"[{win_tag.lstrip(' ·')}] {msg}"
        else:
            active_job["stage"] = msg

    return _cb


def _h3tp_finalize_worker(
    draft_id: str,
    meta: dict,
    latent_path: str,
    prompt: str,
    seed: int,
    denoise: float,
    steps_override: Optional[int],
    upscale_scale: float,
    use_latent_upscaler: bool,
    crf: int,
    keep_draft_audio: bool,
    plato_key: str,
    profile: str = "",
    project_dir: str = "",
    latent_upscaler_engine: str = "auto",
) -> None:
    t_start = time.time()
    try:
        out_name = sanitize_video_title(f"{meta.get('title') or draft_id}_final", default_prefix="h3tp_final")
        eff_out_dir = get_output_dir()
        use_custom_dir = False
        eff_proj = str(project_dir or meta.get("project_dir") or "").strip()
        if eff_proj:
            try:
                cand_dir = os.path.abspath(eff_proj)
                os.makedirs(cand_dir, exist_ok=True)
                eff_out_dir = cand_dir
                use_custom_dir = True
            except Exception:
                pass
        out_path = os.path.join(eff_out_dir, out_name)
        cfg_now = load_config()
        comfy_fin = _get_comfy()
        dp_cfg_p = comfy_fin.get_h3_d_premium_profile(profile) if hasattr(comfy_fin, "get_h3_d_premium_profile") else None
        n_win_tp = 1
        if dp_cfg_p:
            try:
                wp = comfy_fin.compute_h3_temporal_window_plan(
                    duration=float(meta.get("duration") or 4.0),
                    fps=int(meta.get("fps") or 24),
                    min_seconds=float(dp_cfg_p["chunking_min_seconds"]),
                    window_positions=int(dp_cfg_p["window_positions"]),
                    stride=int(dp_cfg_p["window_stride"]),
                    open_edge=int(dp_cfg_p["open_edge_positions"]),
                )
                n_win_tp = max(1, len(wp.get("windows") or []))
            except Exception:
                n_win_tp = 1
        _prog = _make_dp_window_progress_tracker(total_windows=n_win_tp, prefix="", scene_pos=0, scene_total=1, pct_span=98.0)

        ok, res = comfy_fin.render_h3_twopass_finalize(
            draft_id=draft_id,
            latent_path=latent_path,
            prompt=prompt,
            duration=float(meta.get("duration") or 4.0),
            fps=int(meta.get("fps") or 24),
            width=int(meta.get("width") or 832),
            height=int(meta.get("height") or 480),
            seed=seed,
            dest_path=out_path,
            denoise=denoise,
            steps_override=steps_override,
            upscale_scale=upscale_scale,
            use_latent_upscaler=use_latent_upscaler,
            latent_upscaler_engine=latent_upscaler_engine,
            first_frame_path=meta.get("first_frame") or None,
            last_frame_path=meta.get("last_frame") or None,
            turbo=bool(meta.get("turbo", True)),
            turbo_mode=str(meta.get("turbo_mode") or ""),
            extra_lora=str(meta.get("extra_lora") or "") or None,
            extra_lora_strength=float(meta.get("extra_lora_strength") if meta.get("extra_lora_strength") is not None else 0.85),
            plato_key=plato_key,
            image_mode=str(meta.get("image_mode") or "first_frame"),
            crf=crf,
            decode_audio=(not keep_draft_audio),
            profile=profile,
            configured_comfy_dir=str(cfg_now.get("comfy_dir") or ""),
            progress_callback=_prog,
            cancel_check=lambda: bool(active_job.get("cancel_requested")),
        )
        elapsed_sec = round(time.time() - t_start, 1)
        active_job["elapsed_sec"] = elapsed_sec
        active_job["duration_formatted"] = f"{int(elapsed_sec // 60)} Min. {int(elapsed_sec % 60)} Sek." if elapsed_sec >= 60 else f"{int(elapsed_sec)} Sekunden"
        if not ok:
            active_job["error"] = res
            active_job["stage"] = "error"
            return

        end_hold = float(meta.get("end_hold") or 0.0)
        if end_hold > 0 and os.path.isfile(out_path):
            apply_end_frame_hold(out_path, end_hold)

        # Keep draft audio if requested, apply saved BGM track, or fall back to draft audio when output is silent
        preview_file = str(meta.get("preview_file") or "").strip()
        preview_dir = str(meta.get("project_dir") or "").strip() or get_output_dir()
        preview_path = os.path.join(preview_dir, os.path.basename(preview_file)) if preview_file else ""
        if preview_file and not os.path.isfile(preview_path):
            preview_path = os.path.join(get_output_dir(), os.path.basename(preview_file))
        audio_mode = str(meta.get("audio_mode") or "native").strip().lower()
        audio_file = str(meta.get("audio_file") or "").strip()
        if keep_draft_audio and preview_path and os.path.isfile(preview_path):
            _remux_audio_from_source(out_path, preview_path)
        elif audio_mode == "bgm" and audio_file:
            resolved_aud = resolve_audio_file(audio_file)
            if resolved_aud and os.path.isfile(resolved_aud):
                mix_audio_to_quick_clip(
                    video_path=out_path,
                    audio_path=resolved_aud,
                    output_path=out_path,
                    start_time=float(meta.get("audio_start") or 0.0),
                    volume=float(meta.get("audio_volume") if meta.get("audio_volume") is not None else 1.0),
                )
        elif preview_path and os.path.isfile(preview_path) and not _video_has_audio_stream(out_path):
            _remux_audio_from_source(out_path, preview_path)

        # Auto-boost very quiet native H3 audio (e.g. -47 dB wind/ambience) without re-encoding video
        if audio_mode != "mute" and os.path.isfile(out_path) and _video_has_audio_stream(out_path):
            _normalize_quiet_audio_ffmpeg(out_path)

        meta = dict(meta)
        meta["updated_at"] = time.time()
        meta["last_final_file"] = out_name
        meta["last_final_url"] = f"/api/video/h3_twopass/file?id={urllib.parse.quote(draft_id)}&kind=final" if use_custom_dir else f"/api/video/output/{out_name}"
        if use_custom_dir:
            meta["project_dir"] = eff_out_dir
        meta["last_final_crf"] = crf
        meta["last_final_denoise"] = denoise
        meta["last_final_upscale_scale"] = upscale_scale
        stages = list(meta.get("stages") or [])
        if "finalize" not in stages:
            stages.append("finalize")
        meta["stages"] = stages
        _save_h3tp_meta(draft_id, meta)

        active_job["progress_pct"] = 100
        active_job["stage"] = "done"
        active_job["output_file"] = f"/api/video/output/{out_name}"
    except Exception as ex:
        active_job["error"] = str(ex)
        active_job["stage"] = "error"
    finally:
        active_job["is_running"] = False


def _h3tp_redecode_worker(
    draft_id: str,
    meta: dict,
    latent_path: str,
    fps: float,
    crf: int,
    plato_key: str,
) -> None:
    t_start = time.time()
    try:
        out_name = sanitize_video_title(f"{meta.get('title') or draft_id}_redecode_crf{crf}", default_prefix="h3tp_redecode")
        out_path = os.path.join(get_output_dir(), out_name)
        cfg_now = load_config()

        def _prog(pct: int, msg: str) -> None:
            active_job["progress_pct"] = pct
            active_job["stage"] = msg

        ok, res = _get_comfy().render_h3_twopass_redecode(
            draft_id=draft_id,
            latent_path=latent_path,
            dest_path=out_path,
            fps=fps,
            crf=crf,
            plato_key=plato_key,
            decode_audio=True,
            configured_comfy_dir=str(cfg_now.get("comfy_dir") or ""),
            progress_callback=_prog,
            cancel_check=lambda: bool(active_job.get("cancel_requested")),
        )
        elapsed_sec = round(time.time() - t_start, 1)
        active_job["elapsed_sec"] = elapsed_sec
        active_job["duration_formatted"] = f"{int(elapsed_sec // 60)} Min. {int(elapsed_sec % 60)} Sek." if elapsed_sec >= 60 else f"{int(elapsed_sec)} Sekunden"
        if not ok:
            active_job["error"] = res
            active_job["stage"] = "error"
            return

        # Fallback to draft audio if VAEDecodeAudio was unavailable or produced no stream
        preview_file = str(meta.get("preview_file") or "").strip()
        preview_dir = str(meta.get("project_dir") or "").strip() or get_output_dir()
        preview_path = os.path.join(preview_dir, os.path.basename(preview_file)) if preview_file else ""
        if preview_file and not os.path.isfile(preview_path):
            preview_path = os.path.join(get_output_dir(), os.path.basename(preview_file))
        if preview_path and os.path.isfile(preview_path) and not _video_has_audio_stream(out_path):
            _remux_audio_from_source(out_path, preview_path)

        meta = dict(meta)
        meta["updated_at"] = time.time()
        meta["last_redecode_file"] = out_name
        meta["last_redecode_url"] = f"/api/video/output/{out_name}"
        meta["last_redecode_crf"] = crf
        stages = list(meta.get("stages") or [])
        if "redecode" not in stages:
            stages.append("redecode")
        meta["stages"] = stages
        _save_h3tp_meta(draft_id, meta)

        active_job["progress_pct"] = 100
        active_job["stage"] = "done"
        active_job["output_file"] = f"/api/video/output/{out_name}"
    except Exception as ex:
        active_job["error"] = str(ex)
        active_job["stage"] = "error"
    finally:
        active_job["is_running"] = False


# =============================================================================
# Clean-Room Per-Scene Continuation Store, Continuity Prompt & Lyrics Alignment
# =============================================================================


def _h3sc_root() -> str:
    root = os.path.join(DATA_DIR, "h3_scene_chains")
    os.makedirs(root, exist_ok=True)
    return root


def _sanitize_h3sc_id(raw_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "_", str(raw_id or "default")).strip("_")
    return cleaned or "default"


def _h3sc_project_dir(project_id: str, create: bool = True) -> str:
    p_dir = os.path.join(_h3sc_root(), _sanitize_h3sc_id(project_id))
    if create:
        os.makedirs(p_dir, exist_ok=True)
    return p_dir


def _h3sc_read_json_safe(path: str) -> Optional[dict]:
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _h3sc_write_json_safe(path: str, data: dict) -> bool:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as ex:
        print(f"[H3SC] metadata mirror write warning ({path}): {ex}")
        return False


def _h3sc_local_project_config_path(project_id: str, create: bool = False) -> str:
    return os.path.join(_h3sc_project_dir(project_id, create=create), "project_config.json")


def _h3sc_mirror_info(project_id: str, project_dir: str = "", create: bool = False) -> Optional[dict]:
    custom = str(project_dir or "").strip()
    if not custom:
        local_cfg = _h3sc_read_json_safe(_h3sc_local_project_config_path(project_id, create=False)) or {}
        custom = str(local_cfg.get("project_dir") or "").strip()
    if not custom:
        return None
    lat_dir = os.path.join(custom, "latents")
    if create:
        try:
            os.makedirs(custom, exist_ok=True)
            os.makedirs(lat_dir, exist_ok=True)
        except Exception as ex:
            print(f"[H3SC] mirror dir create warning ({custom}): {ex}")
            return None
    elif not os.path.isdir(custom):
        return None
    return {
        "root": custom,
        "latents": lat_dir,
        "config_path": os.path.join(custom, "project_config.json"),
    }


def _h3sc_folder_scene_meta_candidates(project_dir: str, scene_index: int) -> List[str]:
    idx = max(1, int(scene_index or 1))
    fn = f"scene_{idx:03d}.meta.json"
    return [
        os.path.join(project_dir, "latents", fn),
        os.path.join(project_dir, fn),
    ]


def _h3sc_relocate_meta_paths(meta: dict, project_dir: str) -> dict:
    if not isinstance(meta, dict) or not project_dir:
        return meta
    lat_dir = os.path.join(project_dir, "latents")

    def _reloc(raw_p: str) -> str:
        p = str(raw_p or "").strip()
        if not p or os.path.isfile(p):
            return p
        cand = os.path.join(lat_dir, os.path.basename(p))
        return cand if os.path.isfile(cand) else p

    for k in ("pass1_latent", "pass1_audio_latent", "audio_slice_path"):
        if meta.get(k):
            meta[k] = _reloc(meta[k])
    if isinstance(meta.get("takes"), list):
        for t in meta["takes"]:
            if isinstance(t, dict):
                for k in ("pass1_latent", "pass1_audio_latent", "audio_slice_path"):
                    if t.get(k):
                        t[k] = _reloc(t[k])
    return meta


def _h3sc_project_config_path(project_id: str) -> str:
    return _h3sc_local_project_config_path(project_id, create=True)


def _load_h3sc_project_config(project_id: str) -> dict:
    local_data = _h3sc_read_json_safe(_h3sc_local_project_config_path(project_id, create=False)) or {}
    custom = str(local_data.get("project_dir") or "").strip()
    if custom and os.path.isdir(custom):
        remote_data = _h3sc_read_json_safe(os.path.join(custom, "project_config.json"))
        if remote_data:
            local_ts = float(local_data.get("updated_at") or 0.0)
            remote_ts = float(remote_data.get("updated_at") or 0.0)
            if remote_ts > local_ts:
                merged = dict(local_data)
                merged.update(remote_data)
                merged["project_dir"] = custom
                merged["project_id"] = _sanitize_h3sc_id(project_id)
                return merged
    return local_data


def _save_h3sc_project_config(project_id: str, updates: dict) -> dict:
    safe_id = _sanitize_h3sc_id(project_id)
    cur = _load_h3sc_project_config(safe_id)
    if isinstance(updates, dict):
        cur.update(updates)
    cur["project_id"] = safe_id
    cur["updated_at"] = time.time()
    path = _h3sc_project_config_path(safe_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cur, f, indent=2, ensure_ascii=False)
    # Mirror to chosen Project Folder so the project stays portable across app builds
    custom = str(cur.get("project_dir") or "").strip()
    if custom:
        mirror = _h3sc_mirror_info(safe_id, project_dir=custom, create=True)
        if mirror:
            _h3sc_write_json_safe(mirror["config_path"], cur)
    return cur


def _h3sc_sync_dir_to_local(project_dir: str, preferred_project_id: str = "") -> dict:
    """Imports/updates H3 Scene Chain metadata from a Project Folder into local DATA_DIR store."""
    custom = str(project_dir or "").strip()
    if not custom or not os.path.isdir(custom):
        return {"found": False, "project_id": "", "project_dir": custom, "synced_scenes": 0}

    remote_cfg = _h3sc_read_json_safe(os.path.join(custom, "project_config.json")) or {}
    scan_dirs = [os.path.join(custom, "latents"), custom]
    remote_scene_files: dict[str, str] = {}
    for s_dir in scan_dirs:
        if not os.path.isdir(s_dir):
            continue
        try:
            for fn in sorted(os.listdir(s_dir)):
                if re.match(r"^scene_\d{3}\.meta\.json$", fn) and fn not in remote_scene_files:
                    remote_scene_files[fn] = os.path.join(s_dir, fn)
        except Exception:
            continue

    if not remote_cfg and not remote_scene_files:
        return {"found": False, "project_id": "", "project_dir": custom, "synced_scenes": 0}

    discovered_id = str(remote_cfg.get("project_id") or "").strip()
    if not discovered_id:
        for fp in remote_scene_files.values():
            m = _h3sc_read_json_safe(fp)
            if m and m.get("project_id"):
                discovered_id = str(m.get("project_id") or "").strip()
                break
    if not discovered_id:
        discovered_id = str(preferred_project_id or "").strip()
    if not discovered_id:
        return {"found": False, "project_id": "", "project_dir": custom, "synced_scenes": 0}

    safe_id = _sanitize_h3sc_id(discovered_id)
    local_dir = _h3sc_project_dir(safe_id, create=True)
    local_cfg_path = os.path.join(local_dir, "project_config.json")
    local_cfg = _h3sc_read_json_safe(local_cfg_path) or {}
    local_cfg_ts = float(local_cfg.get("updated_at") or 0.0)
    remote_cfg_ts = float(remote_cfg.get("updated_at") or 0.0)
    if not local_cfg or remote_cfg_ts > local_cfg_ts or not str(local_cfg.get("project_dir") or "").strip():
        merged_cfg = dict(local_cfg)
        merged_cfg.update(remote_cfg)
        merged_cfg["project_id"] = safe_id
        merged_cfg["project_dir"] = custom
        merged_cfg.setdefault("updated_at", remote_cfg_ts or time.time())
        _h3sc_write_json_safe(local_cfg_path, merged_cfg)

    synced = 0
    for fn, src_path in sorted(remote_scene_files.items()):
        remote_meta = _h3sc_read_json_safe(src_path)
        if not remote_meta:
            continue
        dst_path = os.path.join(local_dir, fn)
        local_meta = _h3sc_read_json_safe(dst_path) or {}
        if not local_meta or float(remote_meta.get("updated_at") or 0.0) > float(local_meta.get("updated_at") or 0.0):
            remote_meta["project_id"] = safe_id
            _h3sc_relocate_meta_paths(remote_meta, custom)
            if _h3sc_write_json_safe(dst_path, remote_meta):
                synced += 1

    return {
        "found": True,
        "project_id": safe_id,
        "project_dir": custom,
        "synced_scenes": synced,
        "remote_scene_count": len(remote_scene_files),
    }


def _h3sc_backfill_project_to_dir(project_id: str, project_dir: str = "") -> int:
    """Mirrors missing or newer local project_config.json / scene_*.meta.json into an existing Project Folder."""
    safe_id = _sanitize_h3sc_id(project_id)
    mirror = _h3sc_mirror_info(safe_id, project_dir=project_dir, create=False)
    if not mirror:
        return 0
    written = 0
    local_dir = _h3sc_project_dir(safe_id, create=False)
    if not os.path.isdir(local_dir):
        return 0

    local_cfg = _h3sc_read_json_safe(os.path.join(local_dir, "project_config.json"))
    if local_cfg:
        remote_cfg = _h3sc_read_json_safe(mirror["config_path"]) or {}
        if not remote_cfg or float(local_cfg.get("updated_at") or 0.0) > float(remote_cfg.get("updated_at") or 0.0):
            to_save = dict(local_cfg)
            to_save["project_id"] = safe_id
            to_save["project_dir"] = mirror["root"]
            if _h3sc_write_json_safe(mirror["config_path"], to_save):
                written += 1

    try:
        scene_files = [fn for fn in sorted(os.listdir(local_dir)) if re.match(r"^scene_\d{3}\.meta\.json$", fn)]
    except Exception:
        scene_files = []
    if scene_files and not os.path.isdir(mirror["latents"]):
        try:
            os.makedirs(mirror["latents"], exist_ok=True)
        except Exception:
            return written

    for fn in scene_files:
        local_meta = _h3sc_read_json_safe(os.path.join(local_dir, fn))
        if not local_meta:
            continue
        dst_path = os.path.join(mirror["latents"], fn)
        remote_meta = _h3sc_read_json_safe(dst_path) or {}
        if not remote_meta or float(local_meta.get("updated_at") or 0.0) > float(remote_meta.get("updated_at") or 0.0):
            if _h3sc_write_json_safe(dst_path, local_meta):
                written += 1
    return written


def _h3sc_paths(project_id: str, project_dir: str = "", create: bool = True) -> dict:
    custom = str(project_dir or _load_h3sc_project_config(project_id).get("project_dir") or "").strip()
    if custom:
        lat_dir = os.path.join(custom, "latents")
        drf_dir = os.path.join(custom, "drafts")
        fin_dir = os.path.join(custom, "finals")
        if create:
            os.makedirs(lat_dir, exist_ok=True)
            os.makedirs(drf_dir, exist_ok=True)
            os.makedirs(fin_dir, exist_ok=True)
        return {
            "custom": True,
            "root": custom,
            "latents": lat_dir,
            "drafts": drf_dir,
            "finals": fin_dir,
        }
    meta_dir = _h3sc_project_dir(project_id, create=create)
    out_dir = get_output_dir()
    return {
        "custom": False,
        "root": meta_dir,
        "latents": meta_dir,
        "drafts": out_dir,
        "finals": out_dir,
    }


def _h3sc_scene_meta_path(project_id: str, scene_index: int) -> str:
    idx = max(1, int(scene_index or 1))
    return os.path.join(_h3sc_project_dir(project_id, create=True), f"scene_{idx:03d}.meta.json")


def _load_h3sc_scene_meta(project_id: str, scene_index: int) -> Optional[dict]:
    safe_id = _sanitize_h3sc_id(project_id)
    idx = max(1, int(scene_index or 1))
    local_path = os.path.join(_h3sc_project_dir(safe_id, create=False), f"scene_{idx:03d}.meta.json")
    local_data = _h3sc_read_json_safe(local_path)
    mirror = _h3sc_mirror_info(safe_id, create=False)
    remote_data = None
    if mirror:
        for cand in _h3sc_folder_scene_meta_candidates(mirror["root"], idx):
            remote_data = _h3sc_read_json_safe(cand)
            if remote_data:
                _h3sc_relocate_meta_paths(remote_data, mirror["root"])
                break
    if remote_data and (
        not local_data
        or float(remote_data.get("updated_at") or 0.0) > float(local_data.get("updated_at") or 0.0)
    ):
        remote_data["project_id"] = safe_id
        _h3sc_write_json_safe(_h3sc_scene_meta_path(safe_id, idx), remote_data)
        return remote_data
    return local_data


def _save_h3sc_scene_meta(project_id: str, scene_index: int, meta: dict) -> dict:
    safe_id = _sanitize_h3sc_id(project_id)
    idx = max(1, int(scene_index or 1))
    existing = _load_h3sc_scene_meta(safe_id, idx) or {}
    merged = dict(existing)
    if isinstance(meta, dict):
        merged.update(meta)
    merged["project_id"] = safe_id
    merged["scene_index"] = idx
    merged["predecessor_scene"] = idx - 1 if idx > 1 else None
    merged.setdefault("status", "draft")
    merged.setdefault("tail_padding_frames", 0)
    merged.setdefault("overlap_frames", 13 if idx > 1 else 0)
    merged["updated_at"] = time.time()
    path = _h3sc_scene_meta_path(safe_id, idx)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
    # Mirror scene metadata into <Project Folder>/latents/ for portability
    mirror = _h3sc_mirror_info(safe_id, create=True)
    if mirror:
        _h3sc_write_json_safe(os.path.join(mirror["latents"], f"scene_{idx:03d}.meta.json"), merged)
    return merged


def _list_h3sc_projects() -> List[dict]:
    root = _h3sc_root()
    projects: List[dict] = []
    if not os.path.isdir(root):
        return projects
    for entry in sorted(os.listdir(root)):
        full = os.path.join(root, entry)
        if not os.path.isdir(full):
            continue
        scene_metas = [n for n in os.listdir(full) if n.startswith("scene_") and n.endswith(".meta.json")]
        draft_count = 0
        final_count = 0
        res = ""
        for fn in sorted(scene_metas):
            try:
                with open(os.path.join(full, fn), "r", encoding="utf-8") as f:
                    m = json.load(f)
                if isinstance(m, dict):
                    if m.get("pass1_latent") and os.path.isfile(str(m.get("pass1_latent"))):
                        draft_count += 1
                    if m.get("status") == "finalized":
                        final_count += 1
                    if not res and m.get("resolution"):
                        res = str(m.get("resolution"))
            except Exception:
                continue
        projects.append({
            "project": entry,
            "scene_count": len(scene_metas),
            "draft_count": draft_count,
            "final_count": final_count,
            "resolution": res or "480p",
            "project_dir": str(_load_h3sc_project_config(entry).get("project_dir") or ""),
        })
    return projects


def _h3sc_normalize_takes(meta: dict) -> dict:
    """Ensures backward-compatible takes[] and active_take on a scene meta dict."""
    if not isinstance(meta, dict):
        return meta
    takes_raw = meta.get("takes")
    takes: List[dict] = [t for t in takes_raw if isinstance(t, dict)] if isinstance(takes_raw, list) else []
    if not takes and meta.get("pass1_latent"):
        takes.append({
            "take_id": 1,
            "seed": meta.get("seed"),
            "resolution": str(meta.get("resolution") or ""),
            "duration": float(meta.get("duration") or 0.0),
            "prompt": str(meta.get("prompt") or ""),
            "pass1_latent": str(meta.get("pass1_latent") or ""),
            "pass1_audio_latent": str(meta.get("pass1_audio_latent") or ""),
            "preview_file": str(meta.get("preview_file") or ""),
            "preview_url": str(meta.get("preview_url") or ""),
            "audio_slice_path": str(meta.get("audio_slice_path") or ""),
            "tail_padding_frames": int(meta.get("tail_padding_frames") or 0),
            "created_at": float(meta.get("updated_at") or time.time()),
        })
    meta["takes"] = takes
    if takes:
        valid_ids = [int(t.get("take_id") or 0) for t in takes]
        active = int(meta.get("active_take") or 0)
        if active not in valid_ids:
            meta["active_take"] = valid_ids[-1]
    else:
        meta["active_take"] = 0
    return meta


def _h3sc_next_take_id(meta: Optional[dict]) -> int:
    if not isinstance(meta, dict):
        return 1
    norm = _h3sc_normalize_takes(dict(meta))
    takes = norm.get("takes") or []
    if not takes:
        return 1
    max_id = max(int(t.get("take_id") or 0) for t in takes)
    return max(1, max_id + 1)


def _h3sc_rebuild_draft_chain(project_id: str, master_audio: str = "", master_audio_start: float = 0.0) -> str:
    """Best-effort fast rebuild of <project>_draft_chain.mp4 from all scene_XXX.draft_trimmed.mp4 clips."""
    try:
        paths = _h3sc_paths(project_id, create=False)
        p_dir = paths["latents"]
        out_dir = paths["drafts"]
        if not os.path.isdir(p_dir):
            return ""
        trimmed_clips = sorted(
            os.path.join(p_dir, fn)
            for fn in os.listdir(p_dir)
            if re.match(r"^scene_\d{3}\.draft_trimmed\.mp4$", fn)
        )
        if len(trimmed_clips) < 2:
            return ""
        stitch_name = sanitize_video_title(f"{project_id}_draft_chain", default_prefix="h3sc_draft_chain")
        stitch_path = os.path.join(out_dir, stitch_name)
        ok_st, st_msg = concat_segments(
            trimmed_clips,
            stitch_path,
            upscale_1080p=False,
            upscale_target="off",
        )
        if ok_st and os.path.isfile(stitch_path):
            if master_audio:
                resolved_aud = resolve_audio_file(master_audio)
                if resolved_aud and os.path.isfile(resolved_aud):
                    mix_audio_to_quick_clip(
                        video_path=stitch_path,
                        audio_path=resolved_aud,
                        output_path=stitch_path,
                        start_time=master_audio_start,
                        volume=1.0,
                    )
            return stitch_path
        print(f"[H3SC] rebuild_draft_chain warning: {st_msg}")
    except Exception as ex_rb:
        print(f"[H3SC] rebuild_draft_chain exception: {ex_rb}")
    return ""


def _h3sc_select_take(project_id: str, scene_index: int, take_id: int) -> Tuple[bool, dict | str]:
    idx = max(1, int(scene_index or 1))
    existing = _load_h3sc_scene_meta(project_id, idx)
    if not existing:
        return False, f"Szene #{idx} nicht gefunden."
    norm = _h3sc_normalize_takes(existing)
    target = None
    for t in norm.get("takes") or []:
        if int(t.get("take_id") or 0) == int(take_id):
            target = t
            break
    if not target:
        return False, f"Take #{take_id} für Szene #{idx} nicht gefunden."
    lat_path = str(target.get("pass1_latent") or "")
    if not lat_path or not os.path.isfile(lat_path):
        return False, f"Latent-Datei für Take #{take_id} (Szene #{idx}) fehlt."

    updates = {
        "takes": norm["takes"],
        "active_take": int(take_id),
        "pass1_latent": lat_path,
        "pass1_audio_latent": str(target.get("pass1_audio_latent") or ""),
        "preview_file": str(target.get("preview_file") or ""),
        "preview_url": str(target.get("preview_url") or ""),
        "seed": target.get("seed", norm.get("seed")),
        "tail_padding_frames": int(target.get("tail_padding_frames") or 0),
        "approved": False,
        "status": "draft",
    }
    if target.get("audio_slice_path"):
        updates["audio_slice_path"] = str(target.get("audio_slice_path"))
    if target.get("resolution"):
        updates["resolution"] = str(target.get("resolution"))
    saved = _save_h3sc_scene_meta(project_id, idx, updates)

    # Refresh trimmed draft clip so draft chain preview matches selected take
    try:
        paths = _h3sc_paths(project_id, create=False)
        prev_file = str(target.get("preview_file") or "").strip()
        if prev_file:
            prev_path = os.path.join(paths["drafts"], os.path.basename(prev_file))
            dur = max(1.0, float(target.get("duration") or saved.get("duration") or 5.0))
            if os.path.isfile(prev_path):
                trimmed_path = os.path.join(paths["latents"], f"scene_{idx:03d}.draft_trimmed.mp4")
                _h3sc_trim_clip_exact(prev_path, trimmed_path, 0.0, dur)
    except Exception as ex_trim:
        print(f"[H3SC] select_take trim warning scene #{idx} take #{take_id}: {ex_trim}")

    _h3sc_rebuild_draft_chain(project_id)
    return True, saved


def _h3sc_delete_take(project_id: str, scene_index: int, take_id: int) -> Tuple[bool, dict | str]:
    idx = max(1, int(scene_index or 1))
    existing = _load_h3sc_scene_meta(project_id, idx)
    if not existing:
        return False, f"Szene #{idx} nicht gefunden."
    if existing.get("approved"):
        return False, f"SCENE_APPROVED: Szene #{idx} ist freigegeben (erst entsperren)."
    norm = _h3sc_normalize_takes(existing)
    takes = list(norm.get("takes") or [])
    if len(takes) <= 1:
        return False, f"Der letzte verbleibende Take von Szene #{idx} kann nicht gelöscht werden."
    target = None
    remaining: List[dict] = []
    for t in takes:
        if int(t.get("take_id") or 0) == int(take_id):
            target = t
        else:
            remaining.append(t)
    if not target:
        return False, f"Take #{take_id} für Szene #{idx} nicht gefunden."

    paths = _h3sc_paths(project_id, create=False)
    for key in ("pass1_latent", "pass1_audio_latent"):
        fp = str(target.get(key) or "").strip()
        if fp and os.path.isfile(fp):
            try:
                os.remove(fp)
            except Exception as ex_rm:
                print(f"[H3SC] delete_take remove warning ({key}): {ex_rm}")
    prev_file = str(target.get("preview_file") or "").strip()
    if prev_file:
        prev_path = os.path.join(paths["drafts"], os.path.basename(prev_file))
        if os.path.isfile(prev_path):
            try:
                os.remove(prev_path)
            except Exception as ex_rm:
                print(f"[H3SC] delete_take remove warning (preview): {ex_rm}")

    was_active = int(norm.get("active_take") or 0) == int(take_id)
    if was_active:
        next_take = remaining[-1]
        next_id = int(next_take.get("take_id") or 0)
        updates = {
            "takes": remaining,
            "active_take": next_id,
            "pass1_latent": str(next_take.get("pass1_latent") or ""),
            "pass1_audio_latent": str(next_take.get("pass1_audio_latent") or ""),
            "preview_file": str(next_take.get("preview_file") or ""),
            "preview_url": str(next_take.get("preview_url") or ""),
            "seed": next_take.get("seed", norm.get("seed")),
            "tail_padding_frames": int(next_take.get("tail_padding_frames") or 0),
            "approved": False,
            "status": "draft",
        }
        if next_take.get("audio_slice_path"):
            updates["audio_slice_path"] = str(next_take.get("audio_slice_path"))
        if next_take.get("resolution"):
            updates["resolution"] = str(next_take.get("resolution"))
        saved = _save_h3sc_scene_meta(project_id, idx, updates)
        try:
            npf = str(next_take.get("preview_file") or "").strip()
            if npf:
                npp = os.path.join(paths["drafts"], os.path.basename(npf))
                dur = max(1.0, float(next_take.get("duration") or saved.get("duration") or 5.0))
                if os.path.isfile(npp):
                    trimmed_path = os.path.join(paths["latents"], f"scene_{idx:03d}.draft_trimmed.mp4")
                    _h3sc_trim_clip_exact(npp, trimmed_path, 0.0, dur)
        except Exception as ex_trim:
            print(f"[H3SC] delete_take trim warning scene #{idx} take #{next_id}: {ex_trim}")
        _h3sc_rebuild_draft_chain(project_id)
        return True, saved

    saved = _save_h3sc_scene_meta(project_id, idx, {"takes": remaining})
    return True, saved


def _h3sc_delete_scene(project_id: str, scene_index: int) -> Tuple[bool, dict | str]:
    safe_id = _sanitize_h3sc_id(project_id)
    idx = max(1, int(scene_index or 1))
    existing = _load_h3sc_scene_meta(safe_id, idx)
    if not existing:
        return False, f"Szene #{idx} nicht gefunden."
    if existing.get("approved"):
        return False, f"SCENE_APPROVED: Szene #{idx} ist freigegeben (erst entsperren)."

    paths = _h3sc_paths(safe_id, create=False)
    removed_files = 0
    seen_paths = set()

    def _safe_rm(fp: str, label: str) -> None:
        nonlocal removed_files
        raw_fp = str(fp or "").strip()
        if not raw_fp:
            return
        norm_fp = os.path.abspath(raw_fp)
        if norm_fp in seen_paths:
            return
        seen_paths.add(norm_fp)
        if os.path.isfile(norm_fp):
            try:
                os.remove(norm_fp)
                removed_files += 1
            except Exception as ex_rm:
                print(f"[H3SC] delete_scene remove warning ({label}): {ex_rm}")

    for key in ("pass1_latent", "pass1_audio_latent"):
        fp = str(existing.get(key) or "").strip()
        if fp:
            _safe_rm(fp, key)
    prev_file = str(existing.get("preview_file") or "").strip()
    if prev_file:
        _safe_rm(os.path.join(paths["drafts"], os.path.basename(prev_file)), "preview")

    norm = _h3sc_normalize_takes(dict(existing))
    for t in norm.get("takes") or []:
        for key in ("pass1_latent", "pass1_audio_latent"):
            fp = str(t.get(key) or "").strip()
            if fp:
                _safe_rm(fp, f"take_{key}")
        t_prev = str(t.get("preview_file") or "").strip()
        if t_prev:
            _safe_rm(os.path.join(paths["drafts"], os.path.basename(t_prev)), "take_preview")

    prefix = f"scene_{idx:03d}."
    for search_dir in (paths["latents"], _h3sc_project_dir(safe_id, create=False)):
        if search_dir and os.path.isdir(search_dir):
            for fn in list(os.listdir(search_dir)):
                if fn.startswith(prefix):
                    _safe_rm(os.path.join(search_dir, fn), fn)

    mirror = _h3sc_mirror_info(safe_id, create=False)
    if mirror:
        for cand in _h3sc_folder_scene_meta_candidates(mirror["root"], idx):
            _safe_rm(cand, "mirror_meta")

    p_dir = paths["latents"]
    trimmed_clips = []
    if os.path.isdir(p_dir):
        trimmed_clips = sorted(
            os.path.join(p_dir, fn)
            for fn in os.listdir(p_dir)
            if re.match(r"^scene_\d{3}\.draft_trimmed\.mp4$", fn)
        )
    if len(trimmed_clips) >= 2:
        _h3sc_rebuild_draft_chain(safe_id)
    else:
        stitch_name = sanitize_video_title(f"{safe_id}_draft_chain", default_prefix="h3sc_draft_chain")
        stitch_path = os.path.join(paths["drafts"], stitch_name)
        _safe_rm(stitch_path, "stale_draft_chain")

    remaining = _list_h3sc_scenes(safe_id)
    return True, {
        "project": safe_id,
        "deleted_scene": idx,
        "removed_files": removed_files,
        "remaining_scenes": len(remaining),
    }


def _list_h3sc_scenes(project_id: str) -> List[dict]:
    p_dir = _h3sc_project_dir(project_id, create=False)
    if not os.path.isdir(p_dir):
        return []
    scenes: List[dict] = []
    for name in sorted(os.listdir(p_dir)):
        if not name.startswith("scene_") or not name.endswith(".meta.json"):
            continue
        full = os.path.join(p_dir, name)
        try:
            with open(full, "r", encoding="utf-8") as f:
                meta = json.load(f)
            if isinstance(meta, dict):
                _h3sc_normalize_takes(meta)
                idx = int(meta.get("scene_index") or 1)
                pred_check = _check_h3sc_predecessor(project_id, idx)
                meta["predecessor_ok"] = bool(pred_check.get("ok"))
                meta["predecessor_error"] = pred_check.get("error", "")
                scenes.append(meta)
        except Exception:
            continue
    scenes.sort(key=lambda item: int(item.get("scene_index") or 0))
    return scenes


def _check_h3sc_predecessor(project_id: str, scene_index: int) -> dict:
    """Verifies that scene N-1 has a saved pass1.latent before continuing scene N."""
    idx = max(1, int(scene_index or 1))
    if idx <= 1:
        return {
            "ok": True,
            "scene_index": idx,
            "predecessor_scene": None,
            "predecessor_latent": "",
            "error": "",
        }
    pred_idx = idx - 1
    pred_meta = _load_h3sc_scene_meta(project_id, pred_idx)
    pred_latent = str((pred_meta or {}).get("pass1_latent") or "").strip()
    if not pred_latent or not os.path.isfile(pred_latent):
        return {
            "ok": False,
            "code": "PREDECESSOR_MISSING",
            "scene_index": idx,
            "predecessor_scene": pred_idx,
            "predecessor_latent": pred_latent,
            "error": f"PREDECESSOR_MISSING: pass1.latent für Szene #{pred_idx:02d} fehlt.",
        }
    return {
        "ok": True,
        "scene_index": idx,
        "predecessor_scene": pred_idx,
        "predecessor_latent": pred_latent,
        "predecessor_audio_latent": str((pred_meta or {}).get("pass1_audio_latent") or "").strip(),
        "tail_padding_frames": int((pred_meta or {}).get("tail_padding_frames") or 0),
        "error": "",
    }


def build_continuation_prompt_from_last_frame(
    last_frame_path: str,
    next_scene_intent: str,
    hold_seconds: float = 0.5,
    cfg: Optional[dict] = None,
) -> Tuple[Optional[str], str, dict]:
    """Derives a continuity-safe next-scene prompt from the predecessor's actual last frame.

    Preserves protected H3 tokens such as <Character 1> or <Picture 1> from next_scene_intent.
    """
    safe_hold = max(0.0, min(3.0, float(hold_seconds or 0.5)))
    intent = str(next_scene_intent or "").strip()
    instruction = (
        "You are writing a seamless continuation prompt for an AI video model (MiniMax H3). "
        "Inspect the attached final frame of the previous shot carefully. "
        "Start by preserving the exact visible subject identity, clothing, hair, lighting, framing, "
        "position, and camera angle from this frame. "
        f"For the first {safe_hold:.1f} seconds, continue the current motion naturally without any jump or cut. "
        "Afterward, transition smoothly into ONE calm, continuous motion matching the planned next scene intent. "
        "Keep every angle-bracket reference tag (e.g. <Character 1>, <Picture 1>) verbatim. "
        "Do NOT introduce hard cuts or new unrelated subjects. "
        f"Planned next scene intent: {intent or 'Continue the scene naturally with subtle motion.'} "
        "Return ONLY the English video prompt text, no markdown."
    )
    raw_prompt, provider = analyze_image_prompt(last_frame_path, cfg=cfg, custom_instruction=instruction)
    if not raw_prompt:
        return None, provider, {"preserved": True, "missing_tokens": []}

    if intent:
        final_prompt, is_valid = validate_and_preserve_h3_tags(intent, raw_prompt)
        return final_prompt, provider, {"preserved": bool(is_valid)}
    return raw_prompt, provider, {"preserved": True}


def build_whisper_audio_timeline(
    audio_path: str,
    min_dur: float = 4.0,
    max_dur: float = 9.0,
    language: Optional[str] = None,
) -> Tuple[List[dict], float]:
    """Read-only local faster-whisper analysis that splits an audio track into
    accurate vocal scenes and instrumental B-Roll gaps within [min_dur, max_dur].
    """
    import math
    from faster_whisper import WhisperModel  # type: ignore

    min_d = max(1.5, float(min_dur or 4.0))
    max_d = max(min_d, min(10.0, float(max_dur or 9.0)))

    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        audio_path,
        language=language,
        word_timestamps=True,
        vad_filter=False,
    )
    total_dur = float(getattr(info, "duration", 0.0) or 0.0)
    raw_words: List[Tuple[float, float, str]] = []
    raw_segs: List[dict] = []
    for seg in segments:
        txt = str(seg.text or "").strip()
        if not txt:
            continue
        st = max(0.0, float(seg.start or 0.0))
        en = max(st + 0.1, float(seg.end or st + 0.1))
        if total_dur > 0 and en > total_dur:
            en = total_dur
        if getattr(seg, "words", None):
            w_list = [
                (max(0.0, float(w.start or st)), max(0.0, float(w.end or en)), str(w.word or "").strip())
                for w in seg.words
                if str(w.word or "").strip()
            ]
            raw_words.extend(w_list)
            raw_segs.append({"start": st, "end": en, "words": w_list, "text": txt})
        else:
            raw_segs.append({"start": st, "end": en, "words": [(st, en, txt)], "text": txt})

    if total_dur <= 0.0 and raw_segs:
        total_dur = raw_segs[-1]["end"]
    if total_dur <= 0.0:
        return [], 0.0

    # Split overly long vocal segments cleanly by word boundaries
    vocal_blocks: List[dict] = []
    for seg in raw_segs:
        words = seg["words"]
        if (seg["end"] - seg["start"]) <= max_d or len(words) <= 1:
            vocal_blocks.append({"start": seg["start"], "end": seg["end"], "text": seg["text"], "is_broll": False})
            continue
        cur_words: List[Tuple[float, float, str]] = []
        for w in words:
            if cur_words and (w[1] - cur_words[0][0]) > max_d:
                vocal_blocks.append({
                    "start": cur_words[0][0],
                    "end": cur_words[-1][1],
                    "text": " ".join(x[2] for x in cur_words).strip(),
                    "is_broll": False,
                })
                cur_words = [w]
            else:
                cur_words.append(w)
        if cur_words:
            vocal_blocks.append({
                "start": cur_words[0][0],
                "end": cur_words[-1][1],
                "text": " ".join(x[2] for x in cur_words).strip(),
                "is_broll": False,
            })

    # Merge adjacent very short vocal blocks when they fit inside max_d
    merged_vocals: List[dict] = []
    for blk in vocal_blocks:
        if (
            merged_vocals
            and (blk["start"] - merged_vocals[-1]["end"]) < 1.2
            and (merged_vocals[-1]["end"] - merged_vocals[-1]["start"] < min_d or (blk["end"] - blk["start"]) < min_d)
            and (blk["end"] - merged_vocals[-1]["start"]) <= max_d
        ):
            merged_vocals[-1]["end"] = blk["end"]
            merged_vocals[-1]["text"] = f"{merged_vocals[-1]['text']} {blk['text']}".strip()
        else:
            merged_vocals.append(blk)

    def _add_broll_gap(gap_start: float, gap_end: float, out_list: List[dict]) -> None:
        gap = gap_end - gap_start
        if gap < 1.5:
            return
        n_chunks = max(1, int(math.ceil(gap / max_d)))
        chunk_d = gap / float(n_chunks)
        for ci in range(n_chunks):
            cs = gap_start + ci * chunk_d
            ce = gap_end if ci == n_chunks - 1 else (cs + chunk_d)
            out_list.append({
                "start": round(cs, 2),
                "end": round(ce, 2),
                "duration": round(ce - cs, 2),
                "text": "B-Roll (Instrumental)",
                "is_broll": True,
            })

    # Fill gaps cleanly with B-Roll blocks so the timeline is gapless from 0.0 -> total_dur
    timeline: List[dict] = []
    cursor = 0.0
    for blk in merged_vocals:
        gap = blk["start"] - cursor
        if gap >= 2.0:
            _add_broll_gap(cursor, blk["start"], timeline)
            cursor = blk["start"]
        elif timeline and not timeline[-1]["is_broll"] and (blk["start"] - timeline[-1]["end"]) > 0:
            # Absorb tiny breath gap into previous scene so audio stays gapless
            timeline[-1]["end"] = round(blk["start"], 2)
            timeline[-1]["duration"] = round(timeline[-1]["end"] - timeline[-1]["start"], 2)
            cursor = blk["start"]
        st = cursor if cursor < blk["start"] else blk["start"]
        en = max(st + 0.5, blk["end"])
        timeline.append({
            "start": round(st, 2),
            "end": round(en, 2),
            "duration": round(en - st, 2),
            "text": blk["text"],
            "is_broll": False,
        })
        cursor = en

    if (total_dur - cursor) >= 1.5:
        _add_broll_gap(cursor, total_dur, timeline)
    elif timeline and total_dur > timeline[-1]["end"]:
        timeline[-1]["end"] = round(total_dur, 2)
        timeline[-1]["duration"] = round(timeline[-1]["end"] - timeline[-1]["start"], 2)

    for idx_i, item in enumerate(timeline, start=1):
        item["scene_index"] = idx_i
        item["audio_start"] = item["start"]
    return timeline, total_dur


def align_lyrics_timeline(
    lines: List[str],
    audio_duration: Optional[float] = None,
    min_dur: float = 3.5,
    max_dur: float = 10.0,
    audio_path: Optional[str] = None,
) -> List[dict]:
    """Distributes lyric lines into storyboard scene windows clamped to [min_dur, max_dur] seconds."""
    clean_lines = [str(ln).strip() for ln in (lines or []) if str(ln).strip()]
    if not clean_lines:
        return []

    lo = max(1.0, float(min_dur or 3.5))
    hi = max(lo, float(max_dur or 10.0))

    total_sec: Optional[float] = None
    if audio_duration is not None and float(audio_duration) > 0:
        total_sec = float(audio_duration)
    elif audio_path and os.path.isfile(audio_path):
        try:
            info = probe_video_info(audio_path)
            if isinstance(info, dict) and float(info.get("duration") or 0) > 0:
                total_sec = float(info["duration"])
        except Exception:
            total_sec = None

    if not total_sec or total_sec <= 0:
        # Sensible heuristic when no audio duration is available
        weights = [max(1, len(ln.split())) for ln in clean_lines]
        durations = [max(lo, min(hi, round(2.5 + 0.55 * w, 2))) for w in weights]
    else:
        weights = [max(1.0, float(len(re.sub(r"[^A-Za-z0-9ÄÖÜäöüß]", "", ln)))) for ln in clean_lines]
        w_sum = sum(weights) or float(len(clean_lines))
        raw_durs = [total_sec * (w / w_sum) for w in weights]
        durations = [max(lo, min(hi, d)) for d in raw_durs]

        # Re-normalize gently inside [lo, hi] so total matches audio_duration when feasible
        feasible_min = lo * len(clean_lines)
        feasible_max = hi * len(clean_lines)
        target = max(feasible_min, min(feasible_max, total_sec))
        for _ in range(8):
            diff = target - sum(durations)
            if abs(diff) < 0.01:
                break
            adjustable = [
                i for i, d in enumerate(durations)
                if (diff > 0 and d < hi - 1e-6) or (diff < 0 and d > lo + 1e-6)
            ]
            if not adjustable:
                break
            step = diff / float(len(adjustable))
            for i in adjustable:
                durations[i] = max(lo, min(hi, durations[i] + step))
        durations = [round(d, 2) for d in durations]

    timeline: List[dict] = []
    cursor = 0.0
    for idx, (text, dur) in enumerate(zip(clean_lines, durations), start=1):
        start_s = round(cursor, 2)
        end_s = round(cursor + dur, 2)
        cursor = end_s
        timeline.append({
            "scene_index": idx,
            "text": text,
            "start": start_s,
            "end": end_s,
            "duration": round(dur, 2),
        })
    return timeline


def _h3sc_trim_clip_exact(src_path: str, dst_path: str, start_sec: float, duration_sec: float) -> bool:
    """Trims a rendered scene clip to exact [start_sec, start_sec + duration_sec] for zero-drift audio sync."""
    if not src_path or not os.path.isfile(src_path):
        return False
    ffmpeg_exe = _get_ffmpeg_exe() if callable(globals().get("_get_ffmpeg_exe")) else "ffmpeg"
    cmd = [
        ffmpeg_exe, "-y",
        "-ss", f"{max(0.0, float(start_sec or 0.0)):.4f}",
        "-i", src_path,
        "-t", f"{max(0.5, float(duration_sec or 4.0)):.4f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        dst_path,
    ]
    try:
        no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180, creationflags=no_win)
        return res.returncode == 0 and os.path.isfile(dst_path) and os.path.getsize(dst_path) > 1024
    except Exception as ex:
        print(f"[H3SC] Exact trim error ({src_path}): {ex}")
        return False


def _h3sc_resolve_scene_clip(paths: dict, scene_index: int, meta: Optional[dict]) -> str:
    idx = max(1, int(scene_index or 1))
    trimmed = os.path.join(paths["latents"], f"scene_{idx:03d}.draft_trimmed.mp4")
    if os.path.isfile(trimmed):
        return trimmed
    prev_file = str((meta or {}).get("preview_file") or "").strip()
    if prev_file:
        cand = os.path.join(paths["drafts"], os.path.basename(prev_file))
        if os.path.isfile(cand):
            return cand
    return ""


def _h3sc_build_seam_preview(project_id: str, scene_index: int, half_sec: float = 1.5) -> Tuple[bool, dict | str]:
    """Builds a short (2 * half_sec) seam preview clip joining tail of scene N-1 and head of scene N."""
    idx = max(1, int(scene_index or 1))
    if idx < 2:
        return False, "Für Szene #1 gibt es keinen Vorgänger-Übergang."
    prev_idx = idx - 1
    paths = _h3sc_paths(project_id, create=True)
    prev_meta = _load_h3sc_scene_meta(project_id, prev_idx)
    curr_meta = _load_h3sc_scene_meta(project_id, idx)
    prev_clip = _h3sc_resolve_scene_clip(paths, prev_idx, prev_meta)
    curr_clip = _h3sc_resolve_scene_clip(paths, idx, curr_meta)
    if not prev_clip or not curr_clip:
        return False, f"Clip fehlt für Übergang #{prev_idx} → #{idx}."

    prev_dur = max(0.5, float((prev_meta or {}).get("duration") or 5.0))
    tail_start = max(0.0, prev_dur - half_sec)
    tail_dur = min(half_sec, prev_dur)
    head_dur = min(half_sec, max(0.5, float((curr_meta or {}).get("duration") or 5.0)))

    part_a = os.path.join(paths["latents"], f"_seam_{prev_idx:03d}_{idx:03d}_a.mp4")
    part_b = os.path.join(paths["latents"], f"_seam_{prev_idx:03d}_{idx:03d}_b.mp4")
    if not _h3sc_trim_clip_exact(prev_clip, part_a, tail_start, tail_dur):
        return False, f"Konnte Ende von Szene #{prev_idx} nicht schneiden."
    if not _h3sc_trim_clip_exact(curr_clip, part_b, 0.0, head_dur):
        return False, f"Konnte Anfang von Szene #{idx} nicht schneiden."

    safe_proj = _sanitize_h3sc_id(project_id)
    out_name = sanitize_video_title(
        f"{safe_proj}_seam_{prev_idx:03d}_{idx:03d}",
        default_prefix=f"h3sc_seam_{prev_idx:03d}_{idx:03d}",
    )
    out_path = os.path.join(paths["drafts"], out_name)
    ok_st, st_msg = concat_segments(
        [part_a, part_b],
        out_path,
        upscale_1080p=False,
        upscale_target="off",
    )
    for tmp in (part_a, part_b):
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except Exception:
            pass
    if not ok_st or not os.path.isfile(out_path):
        return False, f"Seam-Preview Concat fehlgeschlagen: {st_msg}"

    url = (
        f"/api/video/h3_scenes/file?project={urllib.parse.quote(safe_proj)}&kind=draft&name={urllib.parse.quote(out_name)}&t={int(time.time())}"
        if paths["custom"]
        else f"/api/video/output/{out_name}?t={int(time.time())}"
    )
    return True, {
        "scene_from": prev_idx,
        "scene_to": idx,
        "duration": round(tail_dur + head_dur, 2),
        "filename": out_name,
        "url": url,
    }


def _normalize_guide_audio_wav(wav_path: str, target_peak_db: float = -1.5, min_peak_db: float = -45.0) -> bool:
    """Peak-normalizes an isolated vocal guide WAV in-place without amplifying silence."""
    import array
    import math
    import wave

    if not wav_path or not os.path.isfile(wav_path):
        return False
    try:
        with wave.open(wav_path, "rb") as w:
            params = w.getparams()
            if params.sampwidth != 2:
                return False
            raw = w.readframes(params.nframes)
        if not raw:
            return False
        samples = array.array("h")
        samples.frombytes(raw)
        peak = max((abs(s) for s in samples), default=0)
        if peak <= 0:
            return False
        peak_norm = peak / 32768.0
        peak_db = 20.0 * math.log10(peak_norm)
        if peak_db < min_peak_db or peak_db >= (target_peak_db - 0.5):
            return False
        target_amp = 32767.0 * (10.0 ** (target_peak_db / 20.0))
        gain = min(target_amp / float(peak), 12.0)
        for i in range(len(samples)):
            val = int(round(samples[i] * gain))
            if val > 32767:
                val = 32767
            elif val < -32768:
                val = -32768
            samples[i] = val
        tmp_path = wav_path + ".norm.tmp"
        with wave.open(tmp_path, "wb") as wo:
            wo.setparams(params)
            wo.writeframes(samples.tobytes())
        os.replace(tmp_path, wav_path)
        print(f"[H3SC] Normalized vocal guide {os.path.basename(wav_path)}: {peak_db:.1f} dBFS -> {target_peak_db:.1f} dBFS (x{gain:.2f})")
        return True
    except Exception as ex:
        print(f"[H3SC] Vocal guide normalize skipped ({os.path.basename(wav_path)}): {ex}")
        return False


def _h3sc_render_draft_worker(
    project_id: str,
    scenes: List[dict],
    resolution: str,
    width: int,
    height: int,
    fps: int,
    turbo: bool,
    turbo_mode: str,
    base_seed: int,
    random_seed: bool,
    overlap_frames: int,
    preview_crf: int,
    steps_override: Optional[int],
    plato_key: str,
    h3_chunk_ffn: bool,
    h3_fused_mod: bool,
    refpacks: List[dict],
    stitch_preview: bool,
    master_audio: str = "",
    master_audio_start: float = 0.0,
    master_audio_isolate_vocals: bool = False,
    project_dir: str = "",
    profile: str = "",
) -> None:
    t_start = time.time()
    try:
        cfg_now = load_config()
        comfy = _get_comfy()
        paths = _h3sc_paths(project_id, project_dir=project_dir, create=True)
        p_dir = paths["latents"]
        out_dir = paths["drafts"]
        use_custom_url = bool(paths["custom"])
        total = max(1, len(scenes))
        preview_paths: List[str] = []
        audio_warnings: List[str] = []
        prev_preview_path = ""
        resolved_master_audio = resolve_audio_file(master_audio) if master_audio else ""
        if master_audio and (not resolved_master_audio or not os.path.isfile(resolved_master_audio)):
            _h3sc_record_audio_warning(audio_warnings, f"Master-Audio nicht gefunden: {os.path.basename(master_audio)}")
        resolved_guide_audio = resolved_master_audio
        if master_audio_isolate_vocals and resolved_master_audio and os.path.isfile(resolved_master_audio):
            try:
                st = os.stat(resolved_master_audio)
                key_src = f"{os.path.abspath(resolved_master_audio)}|{st.st_size}|{int(st.st_mtime)}"
                cache_hash = hashlib.sha1(key_src.encode("utf-8", errors="ignore")).hexdigest()[:12]
                vocals_cache_path = os.path.join(p_dir, f"vocals_guide_{cache_hash}.wav")
                if os.path.isfile(vocals_cache_path) and os.path.getsize(vocals_cache_path) > 1024:
                    resolved_guide_audio = vocals_cache_path
                    print(f"[H3SC] Vocal-Isolation Cache Treffer: {vocals_cache_path}")
                else:
                    active_job["stage"] = "Isoliere Vocals aus Master-Audio für Lipsync..."
                    active_job["progress_pct"] = 2

                    def _iso_prog(pct: int, msg: str) -> None:
                        active_job["progress_pct"] = max(1, min(10, int(pct * 0.1)))
                        active_job["stage"] = f"[Vocal-Isolation] {msg}"

                    ok_iso, iso_res = comfy.isolate_vocals_audio(
                        audio_path=resolved_master_audio,
                        dest_wav_path=vocals_cache_path,
                        progress_callback=_iso_prog,
                        cancel_check=lambda: bool(active_job.get("cancel_requested")),
                    )
                    if ok_iso and os.path.isfile(vocals_cache_path):
                        resolved_guide_audio = vocals_cache_path
                        print(f"[H3SC] Vocal-Isolation OK: {vocals_cache_path}")
                    else:
                        print(f"[H3SC] Vocal-Isolation WARN (nutze Master-Audio): {iso_res}")
            except Exception as ex_iso:
                print(f"[H3SC] Vocal-Isolation exception (nutze Master-Audio): {ex_iso}")
        audio_cursor_sec = max(0.0, float(master_audio_start or 0.0))

        for pos, sc in enumerate(scenes):
            if active_job.get("cancel_requested"):
                active_job["error"] = "Abgebrochen."
                active_job["stage"] = "error"
                return
            idx = max(1, int(sc.get("scene_index") or sc.get("id") or (pos + 1)))
            prompt = str(sc.get("prompt") or "").strip()
            duration = max(1.0, min(60.0, float(sc.get("duration") or 5.0)))
            image_mode = str(sc.get("image_mode") or "first_frame").strip().lower()
            continue_from_prev = bool(sc.get("from_prev", True)) if idx > 1 else False
            first_frame = resolve_image_file(str(sc.get("first_frame") or "")) if sc.get("first_frame") else None
            last_frame = resolve_image_file(str(sc.get("last_frame") or "")) if sc.get("last_frame") else None
            if continue_from_prev and not first_frame:
                eff_prev = prev_preview_path
                if not eff_prev or not os.path.isfile(eff_prev):
                    cand_trimmed = os.path.join(p_dir, f"scene_{idx - 1:03d}.draft_trimmed.mp4")
                    pred_meta_prev = _load_h3sc_scene_meta(project_id, idx - 1) or {}
                    pred_prev_name = str(pred_meta_prev.get("preview_file") or "").strip()
                    cand_active_prev = os.path.join(out_dir, os.path.basename(pred_prev_name)) if pred_prev_name else ""
                    cand_draft = os.path.join(
                        out_dir,
                        sanitize_video_title(f"{project_id}_s{idx - 1:03d}_draft", default_prefix=f"h3sc_s{idx - 1:03d}"),
                    )
                    if os.path.isfile(cand_trimmed):
                        eff_prev = cand_trimmed
                    elif cand_active_prev and os.path.isfile(cand_active_prev):
                        eff_prev = cand_active_prev
                    elif os.path.isfile(cand_draft):
                        eff_prev = cand_draft
                if eff_prev and os.path.isfile(eff_prev):
                    anchor_path = os.path.join(p_dir, f"scene_{idx:03d}.anchor_prev.png")
                    ok_ext, _ = extract_last_frame(eff_prev, anchor_path)
                    if ok_ext and os.path.isfile(anchor_path):
                        first_frame = anchor_path
                        image_mode = "first_frame"
            seed = random.randint(1, 2**31 - 1) if random_seed else int(base_seed + idx - 1)

            scene_audio_path = ""
            scene_guide_audio_path = ""
            sc_aud_override = str(sc.get("audio_file") or "").strip()
            if sc_aud_override:
                resolved_ov = resolve_audio_file(sc_aud_override)
                if resolved_ov and os.path.isfile(resolved_ov):
                    scene_audio_path = resolved_ov
                    scene_guide_audio_path = resolved_ov
            elif resolved_master_audio and os.path.isfile(resolved_master_audio):
                if sc.get("audio_start") is not None and str(sc.get("audio_start")).strip() != "":
                    slice_start = max(0.0, float(sc.get("audio_start") or 0.0))
                else:
                    slice_start = max(0.0, audio_cursor_sec)
                if not continue_from_prev:
                    # Match audio slice length to MiniMax H3's 17k+5 video grid so
                    # audio_latent_lock produces the exact temporal length required by
                    # MiniMaxH3GuidedContinuationWindow in the following scene.
                    # audio_cursor_sec still advances strictly by `duration`.
                    _safe_fps = max(1, int(fps or 24))
                    _raw_req = max(1, int(round(max(0.5, duration) * _safe_fps)))
                    _rem4 = (_raw_req - 1) % 4
                    _al4 = _raw_req if _rem4 == 0 else _raw_req + (4 - _rem4)
                    _h3_fr = 5 if _al4 <= 5 else ((_al4 - 5 + 16) // 17) * 17 + 5
                    # VAEEncodeAudio floors at 40 Hz, whereas MiniMaxH3GuidedContinuationWindow
                    # expects round(frames * 40 / fps). Using target/40.0 + 0.005s (5 ms inside
                    # the 25 ms bucket) prevents FFmpeg/float rounding from flooring 1 step short
                    # (e.g. 175fr -> 291 instead of 292).
                    _expected_aud_steps = int(round(_h3_fr * 40.0 / float(_safe_fps)))
                    slice_dur = (_expected_aud_steps / 40.0) + 0.005
                else:
                    slice_dur = duration
                slice_path = os.path.join(p_dir, f"scene_{idx:03d}.audio_slice.wav")
                try:
                    ok_sl, sl_msg = _slice_audio_segment(resolved_master_audio, slice_path, slice_start, slice_dur)
                    if ok_sl and os.path.isfile(slice_path):
                        scene_audio_path = slice_path
                        scene_guide_audio_path = slice_path
                    else:
                        _h3sc_record_audio_warning(audio_warnings, f"Audio-Schnitt fehlgeschlagen (Szene #{idx}): {sl_msg}")
                except Exception as ex_sl:
                    _h3sc_record_audio_warning(audio_warnings, f"Audio-Schnitt Fehler (Szene #{idx}): {ex_sl}")
                if resolved_guide_audio and resolved_guide_audio != resolved_master_audio and os.path.isfile(resolved_guide_audio):
                    vocal_slice_path = os.path.join(p_dir, f"scene_{idx:03d}.vocal_slice.wav")
                    try:
                        ok_vs, _ = _slice_audio_segment(resolved_guide_audio, vocal_slice_path, slice_start, slice_dur)
                        if ok_vs and os.path.isfile(vocal_slice_path):
                            _normalize_guide_audio_wav(vocal_slice_path)
                            scene_guide_audio_path = vocal_slice_path
                    except Exception as ex_vs:
                        print(f"[H3SC] Vocal slice warning scene #{idx}: {ex_vs}")
            audio_cursor_sec += duration

            pred_lat = ""
            pred_aud = ""
            if continue_from_prev:
                pred_check = _check_h3sc_predecessor(project_id, idx)
                if not pred_check.get("ok"):
                    active_job["error"] = pred_check.get("error") or f"PREDECESSOR_MISSING für Szene #{idx}."
                    active_job["stage"] = "error"
                    return
                pred_lat = str(pred_check.get("predecessor_latent") or "")
                pred_aud = str(pred_check.get("predecessor_audio_latent") or "")

            existing_sc_meta = _h3sc_normalize_takes(_load_h3sc_scene_meta(project_id, idx) or {})
            take_id = _h3sc_next_take_id(existing_sc_meta)
            preview_name = sanitize_video_title(
                f"{project_id}_s{idx:03d}_t{take_id:02d}_draft",
                default_prefix=f"h3sc_s{idx:03d}_t{take_id:02d}",
            )
            preview_path = os.path.join(out_dir, preview_name)
            lat_path = os.path.join(p_dir, f"scene_{idx:03d}.t{take_id:02d}.pass1.latent")
            aud_lat_path = os.path.join(p_dir, f"scene_{idx:03d}.t{take_id:02d}.pass1.audio.latent")

            def _prog(pct: int, msg: str, _pos: int = pos, _idx: int = idx) -> None:
                overall = int(((_pos + (max(0, min(100, pct)) / 100.0)) / float(total)) * 96.0)
                active_job["progress_pct"] = max(1, min(98, overall))
                active_job["stage"] = f"[{_pos + 1}/{total} · Szene #{_idx}] {msg}"

            from .video_comfy import filter_and_renumber_refpacks_for_prompt as _filter_and_renumber_refpacks
            scene_refpacks, render_prompt = _filter_and_renumber_refpacks(refpacks, prompt)
            if len(scene_refpacks) != len(refpacks or []):
                print(f"[H3SC] RefPacks Szene #{idx}: {len(scene_refpacks)}/{len(refpacks or [])} aktiv (nur im Prompt referenzierte).")
            if render_prompt != prompt:
                print(f"[H3SC] RefPacks Szene #{idx}: Prompt-Tags intern 1..k umnummeriert.")

            ok, res = comfy.render_h3_scene_draft(
                project_id=project_id,
                scene_index=idx,
                prompt=render_prompt,
                duration=duration,
                fps=fps,
                width=width,
                height=height,
                seed=seed,
                preview_dest_path=preview_path,
                latent_dest_path=lat_path,
                audio_latent_dest_path=aud_lat_path,
                predecessor_latent_path=pred_lat,
                predecessor_audio_latent_path=pred_aud,
                overlap_frames=(overlap_frames if continue_from_prev else 0),
                first_frame_path=first_frame,
                last_frame_path=last_frame,
                turbo=turbo,
                turbo_mode=turbo_mode,
                refpacks=scene_refpacks,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=plato_key,
                image_mode=image_mode,
                preview_crf=preview_crf,
                steps_override=steps_override,
                audio_path=(scene_guide_audio_path or scene_audio_path or None),
                configured_comfy_dir=str(cfg_now.get("comfy_dir") or ""),
                profile=profile,
                progress_callback=_prog,
                cancel_check=lambda: bool(active_job.get("cancel_requested")),
            )
            if not ok:
                active_job["error"] = str(res)
                active_job["stage"] = "error"
                return

            timing = res.get("timing") or {} if isinstance(res, dict) else {}
            saved_aud = str(res.get("audio_latent_path") or "") if isinstance(res, dict) else ""
            prev_url = (
                f"/api/video/h3_scenes/file?project={urllib.parse.quote(_sanitize_h3sc_id(project_id))}&kind=draft&name={urllib.parse.quote(preview_name)}"
                if use_custom_url
                else f"/api/video/output/{preview_name}"
            )
            takes_list = list(existing_sc_meta.get("takes") or [])
            takes_list.append({
                "take_id": take_id,
                "seed": seed,
                "resolution": resolution,
                "duration": duration,
                "prompt": prompt,
                "pass1_latent": lat_path,
                "pass1_audio_latent": saved_aud,
                "preview_file": preview_name,
                "preview_url": prev_url,
                "audio_slice_path": scene_audio_path,
                "tail_padding_frames": int(timing.get("tail_padding_frames") or 0),
                "created_at": time.time(),
            })
            _save_h3sc_scene_meta(project_id, idx, {
                "title": str(sc.get("title") or f"Scene {idx}"),
                "prompt": prompt,
                "duration": duration,
                "fps": fps,
                "resolution": resolution,
                "width": width,
                "height": height,
                "seed": seed,
                "turbo": turbo,
                "turbo_mode": turbo_mode,
                "image_mode": image_mode,
                "first_frame": first_frame or "",
                "last_frame": last_frame or "",
                "plato_key": plato_key,
                "refpacks": scene_refpacks,
                "from_prev": continue_from_prev,
                "overlap_frames": overlap_frames if continue_from_prev else 0,
                "trim_prefix_frames": int(timing.get("trim_prefix_frames") or 0),
                "tail_padding_frames": int(timing.get("tail_padding_frames") or 0),
                "continuation_mode": str(res.get("continuation_mode") or "") if isinstance(res, dict) else "",
                "pass1_latent": lat_path,
                "pass1_audio_latent": saved_aud,
                "audio_slice_path": scene_audio_path,
                "preview_file": preview_name,
                "preview_url": prev_url,
                "takes": takes_list,
                "active_take": take_id,
                "approved": False,
                "status": "draft",
            })
            if os.path.isfile(preview_path):
                if scene_audio_path and os.path.isfile(scene_audio_path):
                    try:
                        ok_mix, mix_msg = mix_audio_to_quick_clip(
                            video_path=preview_path,
                            audio_path=scene_audio_path,
                            output_path=preview_path,
                            start_time=0.0,
                            volume=1.0,
                        )
                        if not ok_mix:
                            _h3sc_record_audio_warning(audio_warnings, f"Audio-Muxing fehlgeschlagen (Szene #{idx}): {mix_msg}")
                    except Exception as ex_mix:
                        _h3sc_record_audio_warning(audio_warnings, f"Audio-Muxing Fehler (Szene #{idx}): {ex_mix}")
                prev_preview_path = preview_path
                trimmed_path = os.path.join(p_dir, f"scene_{idx:03d}.draft_trimmed.mp4")
                trim_start_sec = max(0.0, float(timing.get("trim_prefix_frames") or 0) / float(max(1, fps)))
                if _h3sc_trim_clip_exact(preview_path, trimmed_path, trim_start_sec, duration):
                    if trim_start_sec > 0.0 and scene_audio_path and os.path.isfile(scene_audio_path):
                        try:
                            ok_tmix, tmix_msg = mix_audio_to_quick_clip(
                                video_path=trimmed_path,
                                audio_path=scene_audio_path,
                                output_path=trimmed_path,
                                start_time=0.0,
                                volume=1.0,
                            )
                            if not ok_tmix:
                                _h3sc_record_audio_warning(audio_warnings, f"Audio-Muxing Trim fehlgeschlagen (Szene #{idx}): {tmix_msg}")
                        except Exception as ex_tmix:
                            _h3sc_record_audio_warning(audio_warnings, f"Audio-Muxing Trim Fehler (Szene #{idx}): {ex_tmix}")
                    preview_paths.append(trimmed_path)
                else:
                    preview_paths.append(preview_path)
            active_job["h3sc_rev"] = int(active_job.get("h3sc_rev") or 0) + 1

        final_out_url = ""
        stitch_inputs: List[str] = list(preview_paths)
        if stitch_preview:
            try:
                existing_trimmed = sorted(
                    os.path.join(p_dir, fn)
                    for fn in os.listdir(p_dir)
                    if re.match(r"^scene_\d{3}\.draft_trimmed\.mp4$", fn)
                )
                if len(existing_trimmed) > len(stitch_inputs):
                    stitch_inputs = existing_trimmed
            except Exception as ex_scan:
                print(f"[H3SC] Draft scan warning: {ex_scan}")
        if len(stitch_inputs) > 1 and stitch_preview:
            stitch_name = sanitize_video_title(f"{project_id}_draft_chain", default_prefix="h3sc_draft_chain")
            stitch_path = os.path.join(out_dir, stitch_name)
            try:
                ok_st, st_msg = concat_segments(
                    stitch_inputs,
                    stitch_path,
                    upscale_1080p=False,
                    upscale_target="off",
                )
                if ok_st and os.path.isfile(stitch_path):
                    if master_audio:
                        resolved_aud = resolve_audio_file(master_audio)
                        if resolved_aud and os.path.isfile(resolved_aud):
                            ok_smix, smix_msg = mix_audio_to_quick_clip(
                                video_path=stitch_path,
                                audio_path=resolved_aud,
                                output_path=stitch_path,
                                start_time=master_audio_start,
                                volume=1.0,
                            )
                            if not ok_smix:
                                _h3sc_record_audio_warning(audio_warnings, f"Draft-Chain Master-Audio Muxing fehlgeschlagen: {smix_msg}")
                        else:
                            _h3sc_record_audio_warning(audio_warnings, f"Draft-Chain Master-Audio nicht gefunden: {os.path.basename(master_audio)}")
                    final_out_url = (
                        f"/api/video/h3_scenes/file?project={urllib.parse.quote(_sanitize_h3sc_id(project_id))}&kind=draft&name={urllib.parse.quote(stitch_name)}"
                        if use_custom_url
                        else f"/api/video/output/{stitch_name}"
                    )
                else:
                    print(f"[H3SC] Draft concat warning: {st_msg}")
            except Exception as ex_st:
                print(f"[H3SC] Draft concat error: {ex_st}")
        if not final_out_url and preview_paths:
            last_name = os.path.basename(preview_paths[-1])
            final_out_url = (
                f"/api/video/h3_scenes/file?project={urllib.parse.quote(_sanitize_h3sc_id(project_id))}&kind=draft&name={urllib.parse.quote(last_name)}"
                if use_custom_url
                else f"/api/video/output/{last_name}"
            )

        elapsed_sec = round(time.time() - t_start, 1)
        active_job["elapsed_sec"] = elapsed_sec
        active_job["duration_formatted"] = f"{int(elapsed_sec // 60)} Min. {int(elapsed_sec % 60)} Sek." if elapsed_sec >= 60 else f"{int(elapsed_sec)} Sekunden"
        active_job["progress_pct"] = 100
        active_job["stage"] = "done"
        active_job["output_file"] = final_out_url
    except Exception as ex:
        active_job["error"] = str(ex)
        active_job["stage"] = "error"
    finally:
        active_job["is_running"] = False


def _h3sc_collect_final_chain_inputs(
    project_id: str,
    paths: dict,
    current_run_by_idx: Optional[Dict[int, str]] = None,
) -> List[str]:
    """Collect ordered final clip paths for all finalized scenes of a project.

    Ignores orphaned latents/scene_XXX.final_trimmed.mp4 files whose corresponding
    finals/*.mp4 has been deleted from disk (unless rendered in current_run_by_idx).
    """
    chain_map: Dict[int, str] = {}
    lat_dir = str(paths.get("latents") or "")
    fin_dir = str(paths.get("finals") or "")

    # Only include scenes whose finals/*.mp4 actually still exists (or was just rendered).
    for meta in _list_h3sc_scenes(project_id):
        idx = int(meta.get("scene_index") or 0)
        if idx <= 0:
            continue
        fin_file = str(meta.get("final_file") or "").strip()
        if not fin_file:
            continue
        fin_path = os.path.join(fin_dir, os.path.basename(fin_file))
        if not os.path.isfile(fin_path):
            continue
        trimmed_path = os.path.join(lat_dir, f"scene_{idx:03d}.final_trimmed.mp4") if lat_dir else ""
        if trimmed_path and os.path.isfile(trimmed_path):
            chain_map[idx] = trimmed_path
        else:
            chain_map[idx] = fin_path

    # Always prefer freshly rendered outputs from the current finalize run
    if current_run_by_idx:
        for idx, clip_path in current_run_by_idx.items():
            if idx > 0 and clip_path and os.path.isfile(clip_path):
                chain_map[int(idx)] = clip_path

    return [chain_map[k] for k in sorted(chain_map)]


def _h3sc_collect_final_chain_indices(
    project_id: str,
    paths: dict,
    current_run_by_idx: Optional[Dict[int, str]] = None,
) -> List[int]:
    """Return sorted scene indices included in _h3sc_collect_final_chain_inputs."""
    indices = set()
    lat_dir = str(paths.get("latents") or "")
    fin_dir = str(paths.get("finals") or "")
    for meta in _list_h3sc_scenes(project_id):
        idx = int(meta.get("scene_index") or 0)
        if idx <= 0:
            continue
        fin_file = str(meta.get("final_file") or "").strip()
        if fin_file and os.path.isfile(os.path.join(fin_dir, os.path.basename(fin_file))):
            indices.add(idx)
    if current_run_by_idx:
        for idx, clip_path in current_run_by_idx.items():
            if idx > 0 and clip_path and os.path.isfile(clip_path):
                indices.add(int(idx))
    return sorted(indices)


def _h3sc_finalize_worker(
    project_id: str,
    targets: List[dict],
    upscale_scale: float,
    denoise: float,
    crf: int,
    steps_override: Optional[int],
    use_latent_upscaler: bool,
    keep_draft_audio: bool,
    plato_key: str,
    master_audio: str,
    master_audio_start: float,
    final_upscale_1080p: bool = False,
    refpacks: Optional[List[dict]] = None,
    project_dir: str = "",
    profile: str = "",
    latent_upscaler_engine: str = "auto",
    scene_durations: Optional[Dict[int, float]] = None,
) -> None:
    t_start = time.time()
    try:
        cfg_now = load_config()
        comfy = _get_comfy()
        paths = _h3sc_paths(project_id, project_dir=project_dir, create=True)
        out_dir = paths["finals"]
        drafts_dir = paths["drafts"]
        use_custom_url = bool(paths["custom"])
        total = max(1, len(targets))
        final_paths: List[str] = []
        final_by_idx: Dict[int, str] = {}
        audio_warnings_fin: List[str] = []

        for pos, meta in enumerate(targets):
            if active_job.get("cancel_requested"):
                active_job["error"] = "Abgebrochen."
                active_job["stage"] = "error"
                return
            idx = max(1, int(meta.get("scene_index") or (pos + 1)))
            lat_path = str(meta.get("pass1_latent") or "")
            if not lat_path or not os.path.isfile(lat_path):
                continue

            out_name = sanitize_video_title(f"{project_id}_s{idx:03d}_final", default_prefix=f"h3sc_s{idx:03d}_final")
            out_path = os.path.join(out_dir, out_name)
            scene_profile_override = str(meta.get("d_premium_profile") or "").strip().lower()
            eff_profile = scene_profile_override if scene_profile_override else profile
            dp_cfg_sc = comfy.get_h3_d_premium_profile(eff_profile) if hasattr(comfy, "get_h3_d_premium_profile") else None
            eff_denoise_sc = float(dp_cfg_sc["pass2_denoise"]) if (scene_profile_override and dp_cfg_sc) else denoise
            eff_steps_sc = int(dp_cfg_sc["pass2_steps"]) if (scene_profile_override and dp_cfg_sc) else steps_override
            eff_scale_sc = float(dp_cfg_sc["upscale_scale"]) if (scene_profile_override and dp_cfg_sc) else upscale_scale
            # Always honor the user's explicit toolbar CRF (never silently override with profile default 15).
            eff_crf_sc = int(crf) if crf is not None else (int(dp_cfg_sc["crf"]) if (scene_profile_override and dp_cfg_sc) else 14)
            n_win_sc = 1
            if dp_cfg_sc:
                try:
                    wp_sc = comfy.compute_h3_temporal_window_plan(
                        duration=float(meta.get("duration") or 4.0),
                        fps=int(meta.get("fps") or 24),
                        min_seconds=float(dp_cfg_sc["chunking_min_seconds"]),
                        window_positions=int(dp_cfg_sc["window_positions"]),
                        stride=int(dp_cfg_sc["window_stride"]),
                        open_edge=int(dp_cfg_sc["open_edge_positions"]),
                    )
                    n_win_sc = max(1, len(wp_sc.get("windows") or []))
                except Exception:
                    n_win_sc = 1
            is_en_sc = str(cfg_now.get("language") or "de").lower().startswith("en")
            _prog = _make_dp_window_progress_tracker(
                total_windows=n_win_sc,
                prefix=f"Pass 2 · {pos + 1}/{total} · {'Scene' if is_en_sc else 'Szene'} #{idx}",
                scene_pos=pos,
                scene_total=total,
                pct_span=96.0,
            )

            from .video_comfy import filter_and_renumber_refpacks_for_prompt as _fin_filter_rp
            _fin_src_prompt = str(meta.get("prompt") or "")
            if dp_cfg_sc and float(eff_denoise_sc) <= 0.35:
                _fin_refpacks, _fin_prompt = None, _fin_src_prompt
            else:
                _fin_rp_list, _fin_prompt = _fin_filter_rp(
                    refpacks if refpacks else (meta.get("refpacks") or []),
                    _fin_src_prompt,
                )
                _fin_refpacks = _fin_rp_list or None

            if str(latent_upscaler_engine or "").strip().lower() == "seedvr2":
                # Ignore per-scene H3 Pass-2 profile override (e.g. 8+4 -> 2.0) for SeedVR2;
                # always honor the user's explicit Upscale dropdown selection.
                svr_target = "2k" if float(upscale_scale) >= 1.9 else "1080p"
                auto_blocks, auto_batch, _vram_gb = _auto_seedvr2_params_for_vram(svr_target)
                _svr_prog = _make_dp_window_progress_tracker(
                    total_windows=1,
                    prefix=f"SeedVR2 · {pos + 1}/{total} · {'Scene' if is_en_sc else 'Szene'} #{idx}",
                    scene_pos=pos,
                    scene_total=total,
                    pct_span=96.0,
                )
                _svr_prog(8, f"Starte SeedVR2 aus Latent ({svr_target.upper()}, Batch {auto_batch}, Swap {auto_blocks})...")
                ok, res = comfy.render_h3_latent_seedvr2_upscale(
                    draft_id=f"{project_id}_s{idx:03d}",
                    latent_path=lat_path,
                    dest_path=out_path,
                    target_res=svr_target,
                    fps=float(meta.get("fps") or 24),
                    blocks_to_swap=auto_blocks,
                    batch_size=auto_batch,
                    crf=eff_crf_sc,
                    plato_key=plato_key or str(meta.get("plato_key") or ""),
                    decode_audio=(not keep_draft_audio),
                    audio_latent_path=str(meta.get("pass1_audio_latent") or ""),
                    configured_comfy_dir=str(cfg_now.get("comfy_dir") or ""),
                    progress_callback=_svr_prog,
                    cancel_check=lambda: bool(active_job.get("cancel_requested")),
                )
            else:
                ok, res = comfy.render_h3_twopass_finalize(
                    draft_id=f"{project_id}_s{idx:03d}",
                    latent_path=lat_path,
                    prompt=_fin_prompt,
                    duration=float(meta.get("duration") or 4.0),
                    fps=int(meta.get("fps") or 24),
                    width=int(meta.get("width") or 832),
                    height=int(meta.get("height") or 480),
                    seed=int(meta.get("seed") or 424242),
                    dest_path=out_path,
                    denoise=eff_denoise_sc,
                    steps_override=eff_steps_sc,
                    upscale_scale=eff_scale_sc,
                    use_latent_upscaler=use_latent_upscaler,
                    latent_upscaler_engine=latent_upscaler_engine,
                    first_frame_path=str(meta.get("first_frame") or "") or None,
                    last_frame_path=str(meta.get("last_frame") or "") or None,
                    turbo=bool(meta.get("turbo", True)),
                    turbo_mode=str(meta.get("turbo_mode") or ""),
                    extra_lora=str(meta.get("extra_lora") or "") or None,
                    extra_lora_strength=float(meta.get("extra_lora_strength") if meta.get("extra_lora_strength") is not None else 0.85),
                    refpacks=_fin_refpacks,
                    plato_key=plato_key or str(meta.get("plato_key") or ""),
                    image_mode=str(meta.get("image_mode") or "first_frame"),
                    crf=eff_crf_sc,
                    decode_audio=(not keep_draft_audio),
                    audio_path=(str(meta.get("audio_slice_path") or "") or None),
                    audio_latent_path=str(meta.get("pass1_audio_latent") or ""),
                    overlap_frames=int(meta.get("overlap_frames") or 0),
                    profile=eff_profile,
                    configured_comfy_dir=str(cfg_now.get("comfy_dir") or ""),
                    progress_callback=_prog,
                    cancel_check=lambda: bool(active_job.get("cancel_requested")),
                )
            if not ok:
                active_job["error"] = str(res)
                active_job["stage"] = "error"
                return

            preview_file = str(meta.get("preview_file") or "").strip()
            preview_path = os.path.join(drafts_dir, os.path.basename(preview_file)) if preview_file else ""
            if keep_draft_audio and preview_path and os.path.isfile(preview_path):
                _remux_audio_from_source(out_path, preview_path)

            fin_mt = int(os.path.getmtime(out_path)) if os.path.isfile(out_path) else int(time.time())
            fin_url = (
                f"/api/video/h3_scenes/file?project={urllib.parse.quote(_sanitize_h3sc_id(project_id))}&kind=final&name={urllib.parse.quote(out_name)}&v={fin_mt}"
                if use_custom_url
                else f"/api/video/output/{out_name}?v={fin_mt}"
            )
            _explicit_trim_dur = None
            if isinstance(scene_durations, dict) and idx in scene_durations:
                try:
                    _cand_dur = float(scene_durations[idx])
                    if _cand_dur > 0:
                        _explicit_trim_dur = _cand_dur
                except (TypeError, ValueError):
                    pass
            _meta_save = {
                "final_file": out_name,
                "final_url": fin_url,
                "final_take_id": int(meta.get("active_take") or 0),
                "final_upscale_scale": upscale_scale,
                "final_denoise": denoise,
                "final_crf": crf,
                "status": "finalized",
            }
            if _explicit_trim_dur is not None:
                _meta_save["trim_duration"] = _explicit_trim_dur
            _save_h3sc_scene_meta(project_id, idx, _meta_save)
            active_job["h3sc_rev"] = int(active_job.get("h3sc_rev") or 0) + 1
            if os.path.isfile(out_path):
                trimmed_fin = os.path.join(paths["latents"], f"scene_{idx:03d}.final_trimmed.mp4")
                trim_start_fin = max(0.0, float(meta.get("trim_prefix_frames") or 0) / float(max(1, int(meta.get("fps") or 24))))
                if _explicit_trim_dur is not None:
                    trim_dur_fin = _explicit_trim_dur
                else:
                    try:
                        _saved_trim_dur = float(meta.get("trim_duration") or 0.0)
                    except (TypeError, ValueError):
                        _saved_trim_dur = 0.0
                    trim_dur_fin = _saved_trim_dur if _saved_trim_dur > 0 else float(meta.get("duration") or 4.0)
                if _h3sc_trim_clip_exact(out_path, trimmed_fin, trim_start_fin, trim_dur_fin):
                    fin_aud_slice = str(meta.get("audio_slice_path") or "").strip()
                    if trim_start_fin > 0.0 and fin_aud_slice and os.path.isfile(fin_aud_slice):
                        try:
                            ok_fmix, fmix_msg = mix_audio_to_quick_clip(
                                video_path=trimmed_fin,
                                audio_path=fin_aud_slice,
                                output_path=trimmed_fin,
                                start_time=0.0,
                                volume=1.0,
                            )
                            if not ok_fmix:
                                _h3sc_record_audio_warning(audio_warnings_fin, f"Final Trim Audio-Muxing fehlgeschlagen (Szene #{idx}): {fmix_msg}")
                        except Exception as ex_fmix:
                            _h3sc_record_audio_warning(audio_warnings_fin, f"Final Trim Audio-Muxing Fehler (Szene #{idx}): {ex_fmix}")
                    final_paths.append(trimmed_fin)
                    final_by_idx[idx] = trimmed_fin
                else:
                    final_paths.append(out_path)
                    final_by_idx[idx] = out_path

        final_out_url = ""
        stitch_inputs: List[str] = list(final_paths)
        try:
            collected_inputs = _h3sc_collect_final_chain_inputs(project_id, paths, final_by_idx)
            if collected_inputs:
                stitch_inputs = collected_inputs
        except Exception as ex_scan:
            print(f"[H3SC] Final scan warning: {ex_scan}")
        if len(stitch_inputs) > 1:
            stitch_name = sanitize_video_title(f"{project_id}_final_chain", default_prefix="h3sc_final_chain")
            stitch_path = os.path.join(out_dir, stitch_name)
            try:
                ok_st, st_msg = concat_segments(
                    stitch_inputs,
                    stitch_path,
                    upscale_1080p=bool(final_upscale_1080p),
                    upscale_target=("1080p" if final_upscale_1080p else "off"),
                )
                if ok_st and os.path.isfile(stitch_path):
                    if master_audio:
                        stitched_indices = _h3sc_collect_final_chain_indices(project_id, paths, final_by_idx)
                        has_gap = bool(stitched_indices) and (stitched_indices != list(range(1, len(stitched_indices) + 1)))
                        if has_gap:
                            _h3sc_record_audio_warning(
                                audio_warnings_fin,
                                f"Final-Chain Master-Audio übersprungen: Lücke in Szenenfolge {stitched_indices} (würde Lipsync verschieben).",
                            )
                        else:
                            resolved_aud = resolve_audio_file(master_audio)
                            if resolved_aud and os.path.isfile(resolved_aud):
                                ok_fcmix, fcmix_msg = mix_audio_to_quick_clip(
                                    video_path=stitch_path,
                                    audio_path=resolved_aud,
                                    output_path=stitch_path,
                                    start_time=master_audio_start,
                                    volume=1.0,
                                )
                                if not ok_fcmix:
                                    _h3sc_record_audio_warning(audio_warnings_fin, f"Final-Chain Master-Audio Muxing fehlgeschlagen: {fcmix_msg}")
                            else:
                                _h3sc_record_audio_warning(audio_warnings_fin, f"Final-Chain Master-Audio nicht gefunden: {os.path.basename(master_audio)}")
                    st_mt = int(os.path.getmtime(stitch_path))
                    final_out_url = (
                        f"/api/video/h3_scenes/file?project={urllib.parse.quote(_sanitize_h3sc_id(project_id))}&kind=final&name={urllib.parse.quote(stitch_name)}&v={st_mt}"
                        if use_custom_url
                        else f"/api/video/output/{stitch_name}?v={st_mt}"
                    )
                else:
                    print(f"[H3SC] Final concat warning: {st_msg}")
            except Exception as ex_st:
                print(f"[H3SC] Final concat error: {ex_st}")
        if not final_out_url and final_paths:
            last_name = os.path.basename(final_paths[-1])
            final_out_url = (
                f"/api/video/h3_scenes/file?project={urllib.parse.quote(_sanitize_h3sc_id(project_id))}&kind=final&name={urllib.parse.quote(last_name)}"
                if use_custom_url
                else f"/api/video/output/{last_name}"
            )

        elapsed_sec = round(time.time() - t_start, 1)
        active_job["elapsed_sec"] = elapsed_sec
        active_job["duration_formatted"] = f"{int(elapsed_sec // 60)} Min. {int(elapsed_sec % 60)} Sek." if elapsed_sec >= 60 else f"{int(elapsed_sec)} Sekunden"
        active_job["progress_pct"] = 100
        active_job["stage"] = "done"
        active_job["output_file"] = final_out_url
    except Exception as ex:
        active_job["error"] = str(ex)
        active_job["stage"] = "error"
    finally:
        active_job["is_running"] = False



