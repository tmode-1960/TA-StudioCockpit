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

    positive = f"{subject[0].upper()}{subject[1:]}, {env}, {lighting}, {mood}, {camera}"
    return {
        "positive": positive,
        "additional": additional,
        "negative": "",
        "category": chosen_cat,
        "title": f"Wildcard: {chosen_cat}",
        "mode": "wildcard",
    }


def _extract_llm_json(text: str) -> dict | None:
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
            if isinstance(obj, dict) and str(obj.get("positive") or obj.get("prompt") or "").strip():
                return obj
        except Exception:
            pass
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
            f"{base}/free",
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


def generate_llm_random_prompt(category: str = "", hint: str = "", selected_model: str = "") -> dict:
    cfg = _GET_CONFIG() if callable(_GET_CONFIG) else {}
    cloud_keys = _GET_CLOUD_KEYS() if callable(_GET_CLOUD_KEYS) else {}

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

    def _ensure_vram_freed() -> None:
        nonlocal vram_freed
        if not vram_freed:
            _free_comfy_vram(comfy_url)
            vram_freed = True

    def _try_openai_compat(base_url: str, model_name: str, api_key: str = "", is_local: bool = True) -> tuple[dict | None, str]:
        if is_local:
            _ensure_vram_freed()
        url = f"{base_url}/chat/completions"
        payload: dict[str, Any] = {
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
            "temperature": 0.95,
            "max_tokens": 700,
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
            parsed = _extract_llm_json(content)
            return parsed, model_name or "LM Studio"
        finally:
            if is_local and "127.0.0.1:1234" in base_url or "localhost:1234" in base_url:
                _unload_lmstudio_models()

    def _try_ollama(explicit_model: str = "") -> tuple[dict | None, str]:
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
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
            "stream": False,
            "keep_alive": 0,
            "options": {"temperature": 0.95},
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
        return _extract_llm_json(content), f"Ollama ({model})"

    def _try_gemini() -> tuple[dict | None, str]:
        if not gemini_key:
            return None, ""
        safe_model = re.sub(r"[^a-zA-Z0-9._-]", "", gemini_model) or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{safe_model}:generateContent?key={urllib.parse.quote(gemini_key)}"
        payload = {
            "contents": [{"parts": [{"text": f"{system_msg}\n\n{user_msg}"}]}],
            "generationConfig": {"temperature": 0.95},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cands = data.get("candidates") or []
        txt = ""
        if cands:
            txt = cands[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        return _extract_llm_json(txt), f"Gemini ({safe_model})"

    # Order of attempts: prioritize explicitly selected UI model (e.g. LMStudio/..., Ollama/..., Gemini/..., OpenRouter/...)
    attempts: list[Callable[[], tuple[dict | None, str]]] = []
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
            def _try_selected_gemini(m=sel_name):
                safe_m = re.sub(r"[^a-zA-Z0-9._-]", "", m) or "gemini-2.5-flash"
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{safe_m}:generateContent?key={urllib.parse.quote(gemini_key)}"
                payload = {
                    "contents": [{"parts": [{"text": f"{system_msg}\n\n{user_msg}"}]}],
                    "generationConfig": {"temperature": 0.95},
                }
                req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=35) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                cands = data.get("candidates") or []
                txt = cands[0].get("content", {}).get("parts", [{}])[0].get("text", "") if cands else ""
                return _extract_llm_json(txt), f"Gemini ({safe_m})"
            attempts.append(_try_selected_gemini)
        elif sel_low == "openrouter" and sel_name and openrouter_key:
            attempts.append(lambda m=sel_name: _try_openai_compat("https://openrouter.ai/api/v1", m, openrouter_key, is_local=False))

    if provider == "ollama":
        attempts.extend([_try_ollama, lambda: _try_openai_compat(lms_url, ""), _try_gemini])
    elif provider == "gemini":
        attempts.extend([_try_gemini, lambda: _try_openai_compat(lms_url, ""), _try_ollama])
    elif provider == "openrouter" and openrouter_key:
        attempts.append(lambda: _try_openai_compat("https://openrouter.ai/api/v1", "openrouter/auto", openrouter_key, is_local=False))
    else:
        # Auto: try LM Studio -> Ollama -> Gemini -> OpenRouter
        attempts.extend([
            lambda: _try_openai_compat(lms_url, ""),
            _try_ollama,
            _try_gemini,
        ])
        if openrouter_key:
            attempts.append(lambda: _try_openai_compat("https://openrouter.ai/api/v1", "openrouter/auto", openrouter_key, is_local=False))

    for fn in attempts:
        try:
            res, used_model = fn()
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
        except Exception:
            continue

    # Clean fallback to wildcard generator if no LLM is online
    fb = generate_wildcard_prompt(cat_label)
    fb["fallback"] = True
    return fb


def handle_get(handler: Any, path: str, parsed: urllib.parse.ParseResult) -> bool:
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
