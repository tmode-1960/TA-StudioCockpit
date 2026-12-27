"""thomo.ART StudioCockpit - Prompt Library & Random Prompt Generator Module

Provides:
- Curated built-in prompt library (`data/prompts_builtin.json`)
- Persistent user prompt library & favorites (`data/user_prompts.json`)
- Auto-loaded community/custom JSON packs (`data/prompt_packs/*.json`)
- Offline structured wildcard prompt generator (`data/prompt_wildcards.json`)
- Optional LLM-powered random prompt generator (LM Studio / Ollama / Gemini / OpenRouter)
- Import (JSON, CSV, TXT) and Export (JSON) under `/api/prompts/*`
"""

from __future__ import annotations

import csv
import glob
import io
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Callable

DATA_ROOT = ""
BUNDLE_DIR = ""
_GET_CONFIG: Callable[[], dict] | None = None
_GET_CLOUD_KEYS: Callable[[], dict[str, str]] | None = None

_FILE_LOCK = threading.RLock()

DEFAULT_CATEGORIES = [
    "Portrait & People",
    "Cinematic & Street",
    "Landscape & Nature",
    "Architecture & Interior",
    "Sci-Fi & Cyberpunk",
    "Fantasy & Mythic",
    "Anime & Illustration",
    "Product & Abstract",
]


def init_module(
    data_root: str,
    bundle_dir: str,
    get_config_fn: Callable[[], dict] | None = None,
    get_cloud_keys_fn: Callable[[], dict[str, str]] | None = None,
) -> None:
    global DATA_ROOT, BUNDLE_DIR, _GET_CONFIG, _GET_CLOUD_KEYS
    DATA_ROOT = data_root
    BUNDLE_DIR = bundle_dir
    _GET_CONFIG = get_config_fn
    _GET_CLOUD_KEYS = get_cloud_keys_fn
    os.makedirs(_packs_dir(), exist_ok=True)


def _data_dir() -> str:
    return os.path.join(DATA_ROOT or ".", "data")


def _packs_dir() -> str:
    return os.path.join(_data_dir(), "prompt_packs")


def _user_prompts_path() -> str:
    return os.path.join(_data_dir(), "user_prompts.json")


def _builtin_prompts_path() -> str:
    p_bundle = os.path.join(BUNDLE_DIR or ".", "data", "prompts_builtin.json")
    if os.path.exists(p_bundle):
        return p_bundle
    return os.path.join(_data_dir(), "prompts_builtin.json")


def _wildcards_path() -> str:
    p_bundle = os.path.join(BUNDLE_DIR or ".", "data", "prompt_wildcards.json")
    if os.path.exists(p_bundle):
        return p_bundle
    return os.path.join(_data_dir(), "prompt_wildcards.json")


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


def _normalize_entry(raw: dict, source: str = "user") -> dict | None:
    if not isinstance(raw, dict):
        return None
    positive = str(raw.get("positive") or raw.get("prompt") or "").strip()
    if not positive:
        return None
    additional = str(raw.get("additional") or raw.get("additional_prompt") or "").strip()
    negative = str(raw.get("negative") or raw.get("negative_prompt") or "").strip()
    title = str(raw.get("title") or raw.get("name") or "").strip()
    if not title:
        title = (positive[:48].rstrip(" ,.;:") + "...") if len(positive) > 48 else positive
    category = str(raw.get("category") or "Cinematic & Street").strip() or "Cinematic & Street"
    tags_raw = raw.get("tags") or []
    if isinstance(tags_raw, str):
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
    elif isinstance(tags_raw, list):
        tags = [str(t).strip() for t in tags_raw if str(t).strip()]
    else:
        tags = []
    entry_id = str(raw.get("id") or "").strip() or f"{source}_{uuid.uuid4().hex[:10]}"
    return {
        "id": entry_id,
        "title": title,
        "category": category,
        "tags": tags[:12],
        "positive": positive,
        "additional": additional,
        "negative": negative,
        "source": str(raw.get("source") or source),
        "created_at": raw.get("created_at") or 0,
    }


def _load_user_store() -> dict:
    with _FILE_LOCK:
        raw = _read_json_safe(_user_prompts_path(), {"prompts": [], "favorites": []})
        if isinstance(raw, list):
            return {"prompts": raw, "favorites": []}
        if not isinstance(raw, dict):
            return {"prompts": [], "favorites": []}
        prompts = raw.get("prompts") if isinstance(raw.get("prompts"), list) else []
        favorites = raw.get("favorites") if isinstance(raw.get("favorites"), list) else []
        return {"prompts": prompts, "favorites": [str(x) for x in favorites if x]}


def _save_user_store(store: dict) -> None:
    with _FILE_LOCK:
        _write_json_atomic(_user_prompts_path(), store)


def load_all_prompts() -> dict:
    user_store = _load_user_store()
    fav_set = set(user_store.get("favorites") or [])

    entries: list[dict] = []
    seen_ids: set[str] = set()
    categories_set: list[str] = list(DEFAULT_CATEGORIES)

    def _add_cat(cat: str) -> None:
        if cat and cat not in categories_set:
            categories_set.append(cat)

    # 1. User prompts first (newest first if created_at set)
    user_entries: list[dict] = []
    for raw in user_store.get("prompts", []):
        e = _normalize_entry(raw, source="user")
        if e and e["id"] not in seen_ids:
            e["is_favorite"] = e["id"] in fav_set
            seen_ids.add(e["id"])
            _add_cat(e["category"])
            user_entries.append(e)
    user_entries.sort(key=lambda x: x.get("created_at") or 0, reverse=True)
    entries.extend(user_entries)

    # 2. Custom packs in data/prompt_packs/*.json (user DATA_ROOT + bundled BUNDLE_DIR)
    pack_files: list[str] = sorted(glob.glob(os.path.join(_packs_dir(), "*.json")))
    bundle_packs_dir = os.path.join(BUNDLE_DIR or ".", "data", "prompt_packs")
    if os.path.abspath(bundle_packs_dir) != os.path.abspath(_packs_dir()):
        pack_files.extend(sorted(glob.glob(os.path.join(bundle_packs_dir, "*.json"))))

    for pack_file in pack_files:
        pack_name = os.path.splitext(os.path.basename(pack_file))[0]
        pack_data = _read_json_safe(pack_file, [])
        pack_list = pack_data.get("prompts", []) if isinstance(pack_data, dict) else (pack_data if isinstance(pack_data, list) else [])
        for raw in pack_list:
            e = _normalize_entry(raw, source=f"pack:{pack_name}")
            if e and e["id"] not in seen_ids:
                e["is_favorite"] = e["id"] in fav_set
                seen_ids.add(e["id"])
                _add_cat(e["category"])
                entries.append(e)

    # 3. Built-in starter prompts
    builtin_data = _read_json_safe(_builtin_prompts_path(), {})
    builtin_list = builtin_data.get("prompts", []) if isinstance(builtin_data, dict) else []
    for raw in builtin_list:
        e = _normalize_entry(raw, source="builtin")
        if e and e["id"] not in seen_ids:
            e["is_favorite"] = e["id"] in fav_set
            seen_ids.add(e["id"])
            _add_cat(e["category"])
            entries.append(e)

    return {
        "prompts": entries,
        "categories": categories_set,
        "favorites": sorted(fav_set),
        "total": len(entries),
    }


def generate_wildcard_prompt(category: str = "") -> dict:
    wc = _read_json_safe(_wildcards_path(), {})
    cats_map = wc.get("categories") if isinstance(wc, dict) else {}
    if not isinstance(cats_map, dict) or not cats_map:
        return {
            "positive": "Atmospheric cinematic scene with dramatic natural lighting, 35mm film aesthetic, shallow depth of field",
            "additional": "high resolution, ultra-detailed textures",
            "negative": "",
            "category": category or "Cinematic & Street",
            "title": "Random Wildcard Prompt",
            "mode": "wildcard",
        }

    chosen_cat = category if category in cats_map else random.choice(list(cats_map.keys()))
    cat_data = cats_map.get(chosen_cat) or {}
    subjects = cat_data.get("subjects") or ["a striking visual centerpiece"]
    environments = cat_data.get("environments") or ["in atmospheric natural light"]

    subject = random.choice(subjects)
    env = random.choice(environments)
    camera = random.choice(wc.get("camera") or ["35mm lens, shallow depth of field"])
    lighting = random.choice(wc.get("lighting") or ["dramatic directional sunlight"])
    mood = random.choice(wc.get("moods") or ["atmospheric and contemplative"])
    additional = random.choice(wc.get("additional_boosters") or [""])

    positive = f"{subject[:1].upper()}{subject[1:]}, {env}, {lighting}, {mood}, {camera}"
    return {
        "positive": positive,
        "additional": additional,
        "negative": "",
        "category": chosen_cat,
        "title": f"Wildcard: {chosen_cat}",
        "mode": "wildcard",
    }


def _parse_json_object(text: str) -> dict | None:
    if not text:
        return None
    # Strip Qwen / DeepSeek <think>...</think> reasoning blocks if present
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    m = re.search(r"\{[\s\S]*\}", cleaned)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def _extract_llm_json(text: str) -> dict | None:
    if not text:
        return None
    obj = _parse_json_object(text)
    if obj and str(obj.get("positive") or obj.get("prompt") or "").strip():
        return obj
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    # Fallback: treat raw text as positive prompt
    if len(cleaned) > 10:
        return {"positive": cleaned, "additional": "", "negative": ""}
    return None


def _free_comfy_vram(comfy_url: str) -> None:
    """Ask ComfyUI to unload image models from VRAM before running a large local LLM."""
    base = (comfy_url or "http://127.0.0.1:8188").strip().rstrip("/")
    try:
        payload = json.dumps({"unload_models": True, "free_memory": True}).encode("utf-8")
        req = urllib.request.Request(
            f"{base}/api/free",
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "User-Agent": "tA-StudioCockpit",
                "Host": urllib.parse.urlparse(base).netloc,
            },
        )
        with urllib.request.urlopen(req, timeout=8.0):
            pass
    except Exception:
        pass


def _unload_lmstudio_models() -> None:
    """Best-effort unload of LM Studio models after generation so ComfyUI regains full VRAM."""
    try:
        flags = 0x08000000 if sys.platform == "win32" else 0
        subprocess.run(
            ["lms", "unload", "--all"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=6,
            creationflags=flags,
        )
    except Exception:
        pass


def _strip_data_url_prefix(image_base64: str) -> tuple[str, str]:
    raw = str(image_base64 or "").strip()
    mime = "image/png"
    if raw.startswith("data:") and "," in raw:
        header, b64 = raw.split(",", 1)
        m = re.match(r"data:([^;]+)", header, flags=re.IGNORECASE)
        if m:
            mime = m.group(1).strip() or "image/png"
        return b64.strip(), mime
    return raw, mime


def call_configured_llm(
    system_msg: str,
    user_msg: str,
    *,
    image_base64: str = "",
    selected_model: str = "",
    temperature: float = 0.7,
    max_tokens: int = 1200,
) -> tuple[str | None, str]:
    """Call the configured Cockpit LLM (LM Studio / Ollama / Gemini / OpenRouter), optionally with an image."""
    cfg = _GET_CONFIG() if callable(_GET_CONFIG) else {}
    cloud_keys = _GET_CLOUD_KEYS() if callable(_GET_CLOUD_KEYS) else {}

    provider = str(cfg.get("llm_provider") or "").lower()
    comfy_url = str(cfg.get("comfy_url") or "http://127.0.0.1:8188").strip().rstrip("/")
    raw_lms = str(cfg.get("lms_url") or "http://127.0.0.1:1234").strip().rstrip("/")
    lms_url = raw_lms if raw_lms.endswith("/v1") else f"{raw_lms}/v1"
    ollama_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")
    ollama_model = str(cfg.get("ollama_model") or "").strip()
    gemini_model = str(cfg.get("gemini_model") or "gemini-2.5-flash").strip()
    gemini_key = cloud_keys.get("GEMINI_API_KEY") or ""
    openrouter_key = cloud_keys.get("OPENROUTER_API_KEY") or ""
    vram_freed = False
    b64_clean, b64_mime = _strip_data_url_prefix(image_base64)

    def _ensure_vram_freed() -> None:
        nonlocal vram_freed
        if not vram_freed:
            _free_comfy_vram(comfy_url)
            vram_freed = True

    def _resolve_lmstudio_model(base_url: str, requested_name: str) -> str:
        """Match a Cockpit/ComfyUI model name against LM Studio's live /v1/models IDs."""
        try:
            req_models = urllib.request.Request(f"{base_url}/models", method="GET")
            with urllib.request.urlopen(req_models, timeout=2.5) as resp:
                mdata = json.loads(resp.read().decode("utf-8"))
            ids = [
                str(m.get("id") or "").strip()
                for m in (mdata.get("data") or [])
                if isinstance(m, dict) and str(m.get("id") or "").strip()
            ]
            ids = [i for i in ids if "embed" not in i.lower()]
            if not ids:
                return requested_name
            req_clean = (requested_name or "").strip()
            if not req_clean:
                return ids[0]
            if req_clean in ids:
                return req_clean
            req_norm = req_clean.replace("/", "_").lower()
            for mid in ids:
                if mid.replace("/", "_").lower() == req_norm:
                    return mid
            for mid in ids:
                if req_norm in mid.replace("/", "_").lower() or mid.replace("/", "_").lower() in req_norm:
                    return mid
            return ids[0]
        except Exception:
            return requested_name

    def _try_openai_compat(base_url: str, model_name: str, api_key: str = "", is_local: bool = True) -> tuple[str | None, str]:
        if is_local:
            _ensure_vram_freed()
            model_name = _resolve_lmstudio_model(base_url, model_name)
        url = f"{base_url}/chat/completions"
        if b64_clean:
            user_content: Any = [
                {"type": "text", "text": user_msg},
                {"type": "image_url", "image_url": {"url": f"data:{b64_mime};base64,{b64_clean}"}},
            ]
        else:
            user_content = user_msg
        payload: dict[str, Any] = {
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_content},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if model_name:
            payload["model"] = model_name
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=180 if is_local else 35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            return (content or None), (model_name or "LM Studio")
        finally:
            if is_local and ("127.0.0.1:1234" in base_url or "localhost:1234" in base_url):
                _unload_lmstudio_models()

    def _try_ollama(explicit_model: str = "") -> tuple[str | None, str]:
        _ensure_vram_freed()
        model = explicit_model or ollama_model
        if not model:
            req_tags = urllib.request.Request(f"{ollama_url}/api/tags", method="GET")
            with urllib.request.urlopen(req_tags, timeout=4) as resp:
                tags = json.loads(resp.read().decode("utf-8"))
                models = tags.get("models") or []
                if models:
                    model = str(models[0].get("name") or "")
        if not model:
            return None, ""
        user_entry: dict[str, Any] = {"role": "user", "content": user_msg}
        if b64_clean:
            user_entry["images"] = [b64_clean]
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_msg},
                user_entry,
            ],
            "stream": False,
            "keep_alive": 0,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        req = urllib.request.Request(
            f"{ollama_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = (data.get("message") or {}).get("content") or data.get("response") or ""
        return (content or None), f"Ollama ({model})"

    def _try_gemini(explicit_model: str = "") -> tuple[str | None, str]:
        if not gemini_key:
            return None, ""
        safe_model = re.sub(r"[^a-zA-Z0-9._-]", "", explicit_model or gemini_model) or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{safe_model}:generateContent?key={urllib.parse.quote(gemini_key)}"
        parts: list[dict[str, Any]] = [{"text": f"{system_msg}\n\n{user_msg}"}]
        if b64_clean:
            parts.append({"inline_data": {"mime_type": b64_mime, "data": b64_clean}})
        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=35) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cands = data.get("candidates") or []
        txt = cands[0].get("content", {}).get("parts", [{}])[0].get("text", "") if cands else ""
        return (txt or None), f"Gemini ({safe_model})"

    attempts: list[Callable[[], tuple[str | None, str]]] = []
    sel = (selected_model or "").strip()
    if "/" in sel:
        sel_prefix, sel_name = sel.split("/", 1)
        sel_low = sel_prefix.strip().lower()
        sel_name = re.sub(r"\s*\[[^\]]+\]\s*$", "", sel_name).strip()
        if sel_low in ("lmstudio", "lm studio") and sel_name:
            attempts.append(lambda m=sel_name: _try_openai_compat(lms_url, m))
        elif sel_low == "ollama" and sel_name:
            attempts.append(lambda m=sel_name: _try_ollama(m))
        elif sel_low == "gemini" and sel_name and gemini_key:
            attempts.append(lambda m=sel_name: _try_gemini(m))
        elif sel_low == "openrouter" and sel_name and openrouter_key:
            attempts.append(lambda m=sel_name: _try_openai_compat("https://openrouter.ai/api/v1", m, openrouter_key, is_local=False))

    if provider == "ollama":
        attempts.extend([_try_ollama, lambda: _try_openai_compat(lms_url, ""), _try_gemini])
    elif provider == "gemini":
        attempts.extend([_try_gemini, lambda: _try_openai_compat(lms_url, ""), _try_ollama])
    elif provider == "openrouter" and openrouter_key:
        attempts.append(lambda: _try_openai_compat("https://openrouter.ai/api/v1", "openrouter/auto", openrouter_key, is_local=False))
    else:
        attempts.extend([
            lambda: _try_openai_compat(lms_url, ""),
            _try_ollama,
            _try_gemini,
        ])
        if openrouter_key:
            attempts.append(lambda: _try_openai_compat("https://openrouter.ai/api/v1", "openrouter/auto", openrouter_key, is_local=False))

    for fn in attempts:
        try:
            text, used_model = fn()
            if text and str(text).strip():
                return str(text).strip(), used_model
        except Exception:
            continue

    return None, ""


def generate_llm_random_prompt(category: str = "", hint: str = "", selected_model: str = "") -> dict:
    cat_label = category.strip() if category and category not in ("all", "favorites", "user") else random.choice(DEFAULT_CATEGORIES)
    hint_line = f" Optional creative theme/hint: {hint.strip()}." if hint and hint.strip() else ""
    seed_word = random.choice([
        "contrast", "silence", "motion", "reflection", "texture", "twilight",
        "solitude", "amber", "monolith", "rain", "wind", "shadow", "horizon",
    ])

    system_msg = (
        "/no_think\n"
        "You are an expert AI image prompt writer for Flux and Stable Diffusion. "
        "Generate one vivid, original, non-cliche English image prompt. "
        "Return ONLY valid JSON with keys: "
        '"title" (short 3-5 word title), '
        '"positive" (detailed 40-80 word visual description: subject, setting, lighting, composition, lens/medium), '
        '"additional" (short optional style/quality cues, or ""), '
        '"negative" (optional exclusions, or "").'
    )
    user_msg = (
        f"Category: {cat_label}. Inspiration keyword: {seed_word}.{hint_line} "
        "Create a fresh, cohesive prompt now."
    )

    raw_text, used_model = call_configured_llm(
        system_msg,
        user_msg,
        selected_model=selected_model,
        temperature=0.95,
        max_tokens=700,
    )
    if raw_text:
        res = _extract_llm_json(raw_text)
        if res and str(res.get("positive") or res.get("prompt") or "").strip():
            return {
                "title": str(res.get("title") or f"AI: {cat_label}").strip(),
                "category": cat_label,
                "positive": str(res.get("positive") or res.get("prompt") or "").strip(),
                "additional": str(res.get("additional") or "").strip(),
                "negative": str(res.get("negative") or "").strip(),
                "mode": "llm",
                "model": used_model,
                "fallback": False,
            }

    # Clean fallback to wildcard generator if no LLM is online
    fb = generate_wildcard_prompt(cat_label)
    fb["fallback"] = True
    return fb


# ---------------------------------------------------------------------------
# Modular Prompt Builder (Categories, Options, Tag Rules, Merge & AI Extract)
# ---------------------------------------------------------------------------

def _builder_path() -> str:
    return os.path.join(_data_dir(), "prompt_builder.json")


def _normalize_tag_list(raw: Any) -> list[str]:
    if isinstance(raw, list):
        items = raw
    else:
        items = re.split(r"[,;\n]+", str(raw or ""))
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        tag = re.sub(r"[^A-Z0-9_]+", "_", str(item or "").strip().upper()).strip("_")
        if tag and tag not in seen:
            seen.add(tag)
            out.append(tag)
    return out


def _default_builder_doc() -> dict[str, Any]:
    """Starter template demonstrating categories, groups, and AND/OR/NOT tag rules."""
    return {
        "version": 1,
        "categories": [
            {"id": "subject", "name": "Subject", "provides": []},
            {"id": "demographics", "name": "Age & Presentation", "provides": []},
            {"id": "outfit", "name": "Outfit & Clothing", "provides": []},
            {"id": "pose", "name": "Pose & Action", "provides": []},
            {"id": "setting", "name": "Setting & Environment", "provides": []},
            {"id": "lighting", "name": "Lighting & Mood", "provides": []},
            {"id": "camera", "name": "Camera & Framing", "provides": []},
        ],
        "options": {
            "subject": {
                "Portrait Woman": {"prompt": "a striking woman", "group": "Human", "provides": ["HUMAN", "FEMALE"], "requires_all": [], "requires_any": [], "excludes": []},
                "Portrait Man": {"prompt": "a charismatic man", "group": "Human", "provides": ["HUMAN", "MALE"], "requires_all": [], "requires_any": [], "excludes": []},
                "Cybernetic Android": {"prompt": "a sleek biomechanical android with subtle glowing seams", "group": "Sci-Fi", "provides": ["SCIFI", "NON_HUMAN"], "requires_all": [], "requires_any": [], "excludes": []},
                "Elven Ranger": {"prompt": "an agile elven ranger with pointed ears", "group": "Fantasy", "provides": ["FANTASY", "HUMAN_LIKE"], "requires_all": [], "requires_any": [], "excludes": []},
            },
            "demographics": {
                "Young Adult": {"prompt": "in their mid-20s", "group": "Age", "provides": ["ADULT"], "requires_all": [], "requires_any": ["HUMAN", "HUMAN_LIKE"], "excludes": ["NON_HUMAN"]},
                "Mature": {"prompt": "in their 40s, subtle character lines, poised expression", "group": "Age", "provides": ["ADULT"], "requires_all": [], "requires_any": ["HUMAN", "HUMAN_LIKE"], "excludes": ["NON_HUMAN"]},
                "Weathered Elder": {"prompt": "elderly, deeply weathered features, wise gaze", "group": "Age", "provides": ["ADULT"], "requires_all": [], "requires_any": ["HUMAN", "HUMAN_LIKE"], "excludes": ["NON_HUMAN"]},
            },
            "outfit": {
                "Tailored Trench Coat": {"prompt": "wearing a structured dark wool trench coat", "group": "Modern", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
                "Flowing Kimono": {"prompt": "wearing an intricately patterned silk kimono", "group": "Traditional", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
                "Evening Gown": {"prompt": "wearing an elegant floor-length evening gown", "group": "Formal", "provides": [], "requires_all": ["ADULT"], "requires_any": ["FEMALE"], "excludes": ["MALE"]},
                "Armored Cloak": {"prompt": "wearing weathered leather armor and a hooded travel cloak", "group": "Fantasy", "provides": [], "requires_all": [], "requires_any": ["FANTASY"], "excludes": []},
                "Techwear Jacket": {"prompt": "wearing matte black tactical techwear with subtle neon piping", "group": "Sci-Fi", "provides": [], "requires_all": [], "requires_any": ["SCIFI", "HUMAN"], "excludes": []},
            },
            "pose": {
                "Calm Eye Contact": {"prompt": "looking directly toward the camera with a calm, confident expression", "group": "Portrait", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
                "Walking Through Scene": {"prompt": "captured mid-stride walking naturally through the scene", "group": "Dynamic", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
                "Over-the-Shoulder Glance": {"prompt": "glancing back over the shoulder", "group": "Portrait", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
            },
            "setting": {
                "Rainy Neon Alley": {"prompt": "in a rain-slicked neon-lit city alley at night with wet reflections", "group": "Urban", "provides": ["NIGHT"], "requires_all": [], "requires_any": [], "excludes": []},
                "Misty Mountain Bridge": {"prompt": "standing on a weathered suspension bridge above a misty mountain gorge", "group": "Nature", "provides": ["OUTDOOR"], "requires_all": [], "requires_any": [], "excludes": []},
                "Sunlit Minimalist Studio": {"prompt": "in a sunlit minimalist loft studio with soft linen curtains", "group": "Indoor", "provides": ["INDOOR"], "requires_all": [], "requires_any": [], "excludes": []},
                "Ancient Forest Ruins": {"prompt": "among moss-covered stone ruins in an ancient forest", "group": "Fantasy", "provides": ["OUTDOOR"], "requires_all": [], "requires_any": [], "excludes": []},
            },
            "lighting": {
                "Golden Hour Rim Light": {"prompt": "warm golden hour sunlight with soft rim lighting", "group": "Natural", "provides": [], "requires_all": [], "requires_any": [], "excludes": ["NIGHT"]},
                "Volumetric Mist & Softbox": {"prompt": "soft diffused directional lighting through gentle atmospheric haze", "group": "Cinematic", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
                "Neon Cyan & Magenta": {"prompt": "dramatic cyan and magenta neon reflections on skin and fabric", "group": "Night", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
            },
            "camera": {
                "85mm f/1.8 Portrait": {"prompt": "shot on 85mm f/1.8 lens, shallow depth of field, creamy bokeh", "group": "Lens", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
                "35mm Environmental": {"prompt": "shot on 35mm cinema lens, natural perspective, crisp micro-contrast", "group": "Lens", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
                "Full Body Wide Shot": {"prompt": "full body framing from head to toe, balanced composition", "group": "Framing", "provides": [], "requires_all": [], "requires_any": [], "excludes": []},
            },
        },
    }


def _normalize_builder_option(raw: Any) -> dict[str, Any]:
    if isinstance(raw, str):
        return {"prompt": raw.strip(), "group": "", "provides": [], "requires_all": [], "requires_any": [], "excludes": []}
    if not isinstance(raw, dict):
        return {"prompt": "", "group": "", "provides": [], "requires_all": [], "requires_any": [], "excludes": []}
    return {
        "prompt": str(raw.get("prompt") or "").strip(),
        "group": str(raw.get("group") or "").strip(),
        "provides": _normalize_tag_list(raw.get("provides")),
        "requires_all": _normalize_tag_list(raw.get("requires_all") or raw.get("requiresAll")),
        "requires_any": _normalize_tag_list(raw.get("requires_any") or raw.get("requiresAny")),
        "excludes": _normalize_tag_list(raw.get("excludes")),
    }


def _normalize_builder_doc(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return _default_builder_doc()
    raw_cats = raw.get("categories")
    raw_opts = raw.get("options")
    if not isinstance(raw_cats, list) or not raw_cats:
        return _default_builder_doc()

    categories: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for c in raw_cats:
        if not isinstance(c, dict):
            continue
        cid = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(c.get("id") or c.get("name") or "").strip()).strip("_")
        name = str(c.get("name") or cid).strip()
        if not cid or not name or cid in seen_ids:
            continue
        seen_ids.add(cid)
        cat_obj: dict[str, Any] = {
            "id": cid,
            "name": name,
            "provides": _normalize_tag_list(c.get("provides")),
        }
        if c.get("parent_id"):
            cat_obj["parent_id"] = str(c.get("parent_id")).strip()
        if c.get("parent_option"):
            cat_obj["parent_option"] = str(c.get("parent_option")).strip()
        categories.append(cat_obj)

    options: dict[str, dict[str, dict[str, Any]]] = {}
    if isinstance(raw_opts, dict):
        for cid, opt_map in raw_opts.items():
            if cid not in seen_ids or not isinstance(opt_map, dict):
                continue
            cleaned_map: dict[str, dict[str, Any]] = {}
            for opt_name, opt_val in opt_map.items():
                oname = str(opt_name or "").strip()
                if not oname:
                    continue
                cleaned_map[oname] = _normalize_builder_option(opt_val)
            options[cid] = cleaned_map

    for c in categories:
        options.setdefault(c["id"], {})

    return {"version": 1, "categories": categories, "options": options}


def load_builder_doc() -> dict[str, Any]:
    with _FILE_LOCK:
        raw = _read_json_safe(_builder_path(), None)
        if not raw:
            return _default_builder_doc()
        return _normalize_builder_doc(raw)


def save_builder_doc(doc: dict[str, Any]) -> dict[str, Any]:
    norm = _normalize_builder_doc(doc)
    with _FILE_LOCK:
        _write_json_atomic(_builder_path(), norm)
    return norm


def _merge_builder_docs(base_doc: dict[str, Any], incoming_raw: Any) -> tuple[dict[str, Any], int, int]:
    """Merge our native builder JSON OR CEA808 Prompt_Creator_Custom / Add_On_Library JSON into base_doc."""
    base = _normalize_builder_doc(base_doc)
    if not isinstance(incoming_raw, dict):
        raise ValueError("JSON root must be an object.")

    added_cats = 0
    added_opts = 0
    cat_by_id = {c["id"]: c for c in base["categories"]}
    cat_by_name = {c["name"].lower(): c["id"] for c in base["categories"]}

    def _ensure_cat(cid: str, name: str, provides: list[str] | None = None) -> str:
        nonlocal added_cats
        clean_id = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(cid or name).strip()).strip("_") or f"cat_{len(base['categories']) + 1}"
        clean_name = str(name or clean_id).strip()
        if clean_id in cat_by_id:
            return clean_id
        if clean_name.lower() in cat_by_name:
            return cat_by_name[clean_name.lower()]
        cat_obj = {"id": clean_id, "name": clean_name, "provides": _normalize_tag_list(provides or [])}
        base["categories"].append(cat_obj)
        base["options"].setdefault(clean_id, {})
        cat_by_id[clean_id] = cat_obj
        cat_by_name[clean_name.lower()] = clean_id
        added_cats += 1
        return clean_id

    def _add_opt(cid: str, opt_name: str, opt_data: dict[str, Any]) -> None:
        nonlocal added_opts
        oname = str(opt_name or "").strip()
        if not oname:
            return
        target = base["options"].setdefault(cid, {})
        if oname not in target:
            target[oname] = _normalize_builder_option(opt_data)
            added_opts += 1

    # Format 1: Native tA-Studio-Cockpit builder JSON { categories: [...], options: {...} }
    if isinstance(incoming_raw.get("categories"), list) and isinstance(incoming_raw.get("options"), dict):
        id_remap: dict[str, str] = {}
        for c in incoming_raw["categories"]:
            if isinstance(c, dict):
                old_id = str(c.get("id") or c.get("name") or "").strip()
                new_id = _ensure_cat(old_id, str(c.get("name") or old_id), c.get("provides"))
                id_remap[old_id] = new_id
        for old_cid, opt_map in incoming_raw["options"].items():
            if not isinstance(opt_map, dict):
                continue
            target_cid = id_remap.get(old_cid) or _ensure_cat(old_cid, old_cid.replace("_", " ").title())
            for oname, oval in opt_map.items():
                _add_opt(target_cid, oname, _normalize_builder_option(oval))
        return base, added_cats, added_opts

    # Format 2: CEA808 builder library JSON (builderCategories + customEdits + builderTagRules + builderOptionGroups)
    if isinstance(incoming_raw.get("builderCategories"), list) or isinstance(incoming_raw.get("customEdits"), dict):
        id_remap = {}
        cat_tags = incoming_raw.get("builderCategoryTagRules") or {}
        for c in (incoming_raw.get("builderCategories") or []):
            if isinstance(c, dict):
                old_id = str(c.get("id") or "").strip()
                prov = (cat_tags.get(old_id) or {}).get("provides") or []
                new_id = _ensure_cat(old_id, str(c.get("name") or old_id), prov)
                id_remap[old_id] = new_id
        tag_rules = incoming_raw.get("builderTagRules") or {}
        opt_groups = incoming_raw.get("builderOptionGroups") or {}
        for old_cid, opt_map in (incoming_raw.get("customEdits") or {}).items():
            if not isinstance(opt_map, dict):
                continue
            target_cid = id_remap.get(old_cid) or _ensure_cat(old_cid, old_cid.replace("_", " ").title())
            for oname, oprompt in opt_map.items():
                rule = tag_rules.get(f"{old_cid}::{oname}") or {}
                grp = (opt_groups.get(old_cid) or {}).get(oname) or ""
                _add_opt(target_cid, oname, {
                    "prompt": str(oprompt or ""),
                    "group": str(grp or ""),
                    "provides": rule.get("provides") or [],
                    "requires_all": rule.get("requiresAll") or [],
                    "requires_any": rule.get("requiresAny") or [],
                    "excludes": rule.get("excludes") or [],
                })
        return base, added_cats, added_opts

    # Format 3: Flat category->options dictionary (e.g. Prompt_Creator_Custom.json)
    for raw_cid, opt_map in incoming_raw.items():
        if not isinstance(opt_map, dict) or not opt_map:
            continue
        pretty = str(raw_cid).replace("_", " ").strip().title()
        target_cid = _ensure_cat(str(raw_cid), pretty)
        for oname, oval in opt_map.items():
            if isinstance(oval, str):
                _add_opt(target_cid, oname, {"prompt": oval})
            elif isinstance(oval, dict):
                _add_opt(target_cid, oname, _normalize_builder_option(oval))
    return base, added_cats, added_opts


def extract_prompt_options(
    text: str = "",
    image_base64: str = "",
    categories: list[dict] | None = None,
    selected_model: str = "",
) -> dict[str, Any]:
    """Use the configured Cockpit LLM (text or vision) to extract reusable builder options."""
    doc = load_builder_doc()
    cat_list = categories if categories else [{"id": c["id"], "name": c["name"]} for c in doc["categories"]]
    cat_lines = "\n".join(f"- {c.get('id')}: {c.get('name')}" for c in cat_list if c.get("id"))

    system_msg = (
        "/no_think\n"
        "You extract concrete, reusable image-generation prompt building blocks. "
        "Return ONLY valid JSON in this exact shape:\n"
        '{"options":[{"category_id":"valid_id","name":"Short Name","prompt":"reusable descriptive phrase",'
        '"group":"optional subgroup","provides":[],"requires_all":[],"requires_any":[],"excludes":[]}]}\n'
        f"Valid category_id values (never invent new IDs):\n{cat_lines}\n"
        "Split distinct details into separate reusable choices (subject, outfit, pose, setting, lighting, camera, style). "
        "Keep wording faithful and concise. Return at most 15 options."
    )
    if image_base64:
        hint = f"\nAdditional context from user: {text.strip()}" if text.strip() else ""
        user_msg = f"Inspect this image and extract reusable prompt building blocks into the valid categories.{hint}"
    else:
        user_msg = f"Extract reusable prompt building blocks from this prompt:\n\n{text.strip()}"

    raw_reply, used_model = call_configured_llm(
        system_msg,
        user_msg,
        image_base64=image_base64,
        selected_model=selected_model,
        temperature=0.35,
        max_tokens=1800,
    )
    if not raw_reply:
        return {"ok": False, "error": "Kein LLM erreichbar (LM Studio, Ollama oder Cloud-Key prüfen)."}

    parsed = _parse_json_object(raw_reply)
    raw_opts = (parsed or {}).get("options") if isinstance(parsed, dict) else None
    if not isinstance(raw_opts, list):
        return {"ok": False, "error": "Das LLM hat keine gültige JSON-Optionsliste zurückgegeben."}

    valid_ids = {str(c.get("id")) for c in cat_list}
    cleaned: list[dict[str, Any]] = []
    for item in raw_opts[:20]:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("category_id") or "").strip()
        name = str(item.get("name") or "").strip()
        prompt = str(item.get("prompt") or "").strip()
        if not name or not prompt:
            continue
        cleaned.append({
            "category_id": cid if cid in valid_ids else (cat_list[0]["id"] if cat_list else ""),
            "name": name,
            "prompt": prompt,
            "group": str(item.get("group") or "").strip(),
            "provides": _normalize_tag_list(item.get("provides")),
            "requires_all": _normalize_tag_list(item.get("requires_all")),
            "requires_any": _normalize_tag_list(item.get("requires_any")),
            "excludes": _normalize_tag_list(item.get("excludes")),
        })

    return {"ok": True, "options": cleaned, "model": used_model}


def handle_get(handler: Any, path: str, parsed: urllib.parse.ParseResult) -> bool:
    if path == "/api/prompts/builder":
        handler.send_json({"ok": True, "doc": load_builder_doc()})
        return True

    if path == "/api/prompts/list":
        data = load_all_prompts()
        handler.send_json(data)
        return True

    if path == "/api/prompts/random":
        qs = urllib.parse.parse_qs(parsed.query or "")
        mode = (qs.get("mode", ["db"])[0] or "db").strip().lower()
        category = (qs.get("category", [""])[0] or "").strip()

        if mode == "wildcard":
            handler.send_json(generate_wildcard_prompt(category))
            return True

        data = load_all_prompts()
        pool = data["prompts"]
        if category == "favorites":
            pool = [p for p in pool if p.get("is_favorite")]
        elif category == "user":
            pool = [p for p in pool if p.get("source") == "user"]
        elif category and category != "all":
            pool = [p for p in pool if p.get("category") == category]

        if not pool:
            # Fallback to wildcard if filtered DB pool is empty
            fb = generate_wildcard_prompt("" if category in ("all", "favorites", "user") else category)
            fb["fallback"] = True
            handler.send_json(fb)
            return True

        pick = random.choice(pool)
        handler.send_json({**pick, "mode": "db"})
        return True

    if path == "/api/prompts/export":
        qs = urllib.parse.parse_qs(parsed.query or "")
        scope = (qs.get("scope", ["user"])[0] or "user").strip().lower()
        if scope == "all":
            payload = {"version": 1, "prompts": load_all_prompts()["prompts"]}
        else:
            store = _load_user_store()
            payload = {"version": 1, "prompts": store.get("prompts", [])}
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Content-Disposition", 'attachment; filename="ta_prompts_export.json"')
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)
        return True

    return False


def handle_post(handler: Any, path: str, parsed: urllib.parse.ParseResult, post_body: bytes | None) -> bool:
    if not path.startswith("/api/prompts/"):
        return False

    try:
        payload = json.loads(post_body.decode("utf-8")) if post_body else {}
        if not isinstance(payload, dict):
            payload = {}
    except Exception:
        handler.send_json({"error": "Ungültiges JSON."}, status=400)
        return True

    if path == "/api/prompts/random_llm":
        category = str(payload.get("category") or "").strip()
        hint = str(payload.get("hint") or "").strip()
        selected_model = str(payload.get("selected_model") or "").strip()
        result = generate_llm_random_prompt(category=category, hint=hint, selected_model=selected_model)
        handler.send_json(result)
        return True

    if path == "/api/prompts/builder/save":
        doc = payload.get("doc") if isinstance(payload.get("doc"), dict) else payload
        saved = save_builder_doc(doc)
        handler.send_json({"ok": True, "doc": saved})
        return True

    if path == "/api/prompts/builder/reset":
        saved = save_builder_doc(_default_builder_doc())
        handler.send_json({"ok": True, "doc": saved})
        return True

    if path == "/api/prompts/builder/merge":
        raw_content = payload.get("content")
        try:
            incoming = json.loads(raw_content) if isinstance(raw_content, str) else raw_content
            merged, added_cats, added_opts = _merge_builder_docs(load_builder_doc(), incoming)
            saved = save_builder_doc(merged)
            handler.send_json({
                "ok": True,
                "doc": saved,
                "added_categories": added_cats,
                "added_options": added_opts,
            })
        except Exception as exc:
            handler.send_json({"ok": False, "error": f"Merge-Fehler: {exc}"}, status=400)
        return True

    if path == "/api/prompts/extract":
        text = str(payload.get("text") or "").strip()
        image_base64 = str(payload.get("image_base64") or "").strip()
        if not text and not image_base64:
            handler.send_json({"ok": False, "error": "Bitte Prompt-Text eingeben oder Bild auswählen."}, status=400)
            return True
        cats = payload.get("categories") if isinstance(payload.get("categories"), list) else None
        selected_model = str(payload.get("selected_model") or "").strip()
        res = extract_prompt_options(
            text=text,
            image_base64=image_base64,
            categories=cats,
            selected_model=selected_model,
        )
        handler.send_json(res, status=200 if res.get("ok") else 503)
        return True

    if path == "/api/prompts/save":
        positive = str(payload.get("positive") or "").strip()
        if not positive:
            handler.send_json({"error": "Positive Prompt darf nicht leer sein."}, status=400)
            return True

        entry_id = str(payload.get("id") or "").strip()
        store = _load_user_store()
        prompts = list(store.get("prompts") or [])

        entry = _normalize_entry({
            "id": entry_id or f"user_{uuid.uuid4().hex[:10]}",
            "title": payload.get("title") or "",
            "category": payload.get("category") or "Cinematic & Street",
            "tags": payload.get("tags") or [],
            "positive": positive,
            "additional": payload.get("additional") or "",
            "negative": payload.get("negative") or "",
            "source": "user",
            "created_at": int(time.time()),
        }, source="user")

        replaced = False
        if entry_id:
            for idx, existing in enumerate(prompts):
                if isinstance(existing, dict) and existing.get("id") == entry_id:
                    prompts[idx] = entry
                    replaced = True
                    break
        if not replaced:
            prompts.insert(0, entry)

        store["prompts"] = prompts
        _save_user_store(store)
        handler.send_json({"ok": True, "entry": entry})
        return True

    if path == "/api/prompts/delete":
        entry_id = str(payload.get("id") or "").strip()
        if not entry_id:
            handler.send_json({"error": "ID fehlt."}, status=400)
            return True
        store = _load_user_store()
        before = len(store.get("prompts") or [])
        store["prompts"] = [p for p in (store.get("prompts") or []) if not (isinstance(p, dict) and p.get("id") == entry_id)]
        store["favorites"] = [fid for fid in (store.get("favorites") or []) if fid != entry_id]
        _save_user_store(store)
        handler.send_json({"ok": True, "deleted": before - len(store["prompts"])})
        return True

    if path == "/api/prompts/favorite":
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

    if path == "/api/prompts/import":
        fmt = str(payload.get("format") or "auto").strip().lower()
        content = str(payload.get("content") or "")
        default_cat = str(payload.get("category") or "Cinematic & Street").strip() or "Cinematic & Street"
        if not content.strip():
            handler.send_json({"error": "Kein Inhalt zum Importieren."}, status=400)
            return True

        if fmt == "auto":
            stripped = content.lstrip()
            if stripped.startswith("[") or stripped.startswith("{"):
                fmt = "json"
            elif "," in stripped.splitlines()[0] and any(k in stripped.splitlines()[0].lower() for k in ("prompt", "positive")):
                fmt = "csv"
            else:
                fmt = "txt"

        parsed_rows: list[dict] = []
        if fmt == "json":
            try:
                raw_json = json.loads(content)
                items = raw_json.get("prompts", []) if isinstance(raw_json, dict) else (raw_json if isinstance(raw_json, list) else [])
                for item in items:
                    if isinstance(item, str):
                        parsed_rows.append({"positive": item, "category": default_cat})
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
                    pos = low.get("positive") or low.get("prompt") or low.get("text") or ""
                    if not pos:
                        continue
                    parsed_rows.append({
                        "title": low.get("title") or low.get("name") or "",
                        "category": low.get("category") or default_cat,
                        "tags": low.get("tags") or "",
                        "positive": pos,
                        "additional": low.get("additional") or low.get("additional_prompt") or "",
                        "negative": low.get("negative") or low.get("negative_prompt") or "",
                    })
            except Exception as exc:
                handler.send_json({"error": f"CSV-Parse-Fehler: {exc}"}, status=400)
                return True
        else:
            # TXT line-by-line (ignores empty lines and # comments)
            for line in content.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parsed_rows.append({"positive": line, "category": default_cat})

        existing_all = load_all_prompts()["prompts"]
        existing_texts = {p["positive"].strip().lower() for p in existing_all}

        store = _load_user_store()
        user_prompts = list(store.get("prompts") or [])
        added = 0
        skipped = 0
        now_ts = int(time.time())

        for row in parsed_rows:
            norm = _normalize_entry(row, source="user")
            if not norm:
                continue
            key = norm["positive"].strip().lower()
            if key in existing_texts:
                skipped += 1
                continue
            existing_texts.add(key)
            norm["id"] = f"user_{uuid.uuid4().hex[:10]}"
            norm["created_at"] = now_ts
            user_prompts.insert(0, norm)
            added += 1

        store["prompts"] = user_prompts
        _save_user_store(store)
        handler.send_json({"ok": True, "added": added, "skipped": skipped, "format": fmt})
        return True

    return False
