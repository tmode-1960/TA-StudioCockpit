"""Robust ComfyUI Client for tA-VideoMaker.

Handles REST queries, WebSocket live event streaming, hardware/VRAM profiling,
node presence verification, and prompt queueing.
"""

from __future__ import annotations

import copy
import io
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from websockets.sync.client import connect as _ws_connect
except ImportError:
    _ws_connect = None


class ComfyError(Exception):
    pass


FRONTEND_ONLY_NODES = {
    "MarkdownNote",
    "Note",
    "Markdown Note [Eclipse]",
    "Fast Mode Toggle [Eclipse]",
    "Fast Mode Toggle Native [Eclipse]",
    "Mode Bridge Set [Eclipse]",
    "Mode Bridge Get [Eclipse]",
}
CONTROL_VALUES = {"fixed", "randomize", "increment", "decrement"}
MODE_BYPASS = 4
MODE_MUTE = 2


def _norm_link(link: Any) -> dict:
    if isinstance(link, dict):
        return link
    return {
        "id": link[0],
        "origin_id": link[1],
        "origin_slot": link[2],
        "target_id": link[3],
        "target_slot": link[4],
        "type": link[5] if len(link) > 5 else None,
    }


def _extract_combo_options(spec: Any) -> Optional[List[Any]]:
    """Extracts allowed COMBO options from either ComfyUI V1 [[...], {...}] or V3 ['COMBO', {'options': [...]}] input specs."""
    if not isinstance(spec, list) or len(spec) == 0:
        return None
    if isinstance(spec[0], list):
        return spec[0]
    if spec[0] == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
        opts = spec[1].get("options")
        if isinstance(opts, list):
            return opts
    return None


H3_CAMERA_PRESETS: dict[str, str] = {
    "steady_closeup": "Medium close-up portrait shot, steady camera, natural eye contact and subtle expressive head movement.",
    "slow_push_in": "Smooth slow camera push-in toward the subject's face, shallow depth of field, cinematic focus.",
    "subtle_orbit": "Smooth subtle camera orbit and gentle tilt around the subject, volumetric rim lighting, seamless motion.",
    "subtle_tilt": "Gentle vertical camera tilt following the subject's posture and gaze, natural cinematic framing.",
    "over_shoulder": "Conversational medium portrait framing with subtle natural breathing motion and soft background bokeh.",
    "dynamic_stage": "Expressive music video performance framing, rhythmic camera movement synchronized with the audio beat.",
}


def format_h3_structured_prompt(
    visual_prompt: str = "",
    subject_name: str = "",
    has_first_image: bool = True,
    has_second_image: bool = False,
    dialogue_text: str = "",
    dialogue_lang: str = "German",
    camera_instruction: str = "",
    music_style: str = "",
    is_reference_image: bool = False,
) -> str:
    """Formats a prompt using MiniMax H3 Storyboard conventions:
    - Anchors uploaded reference images via <Subject 1> / <Picture 1> (and <Subject 2> / <Picture 2>).
    - Wraps spoken lines in protected <d>[Language] ...</d> dialogue tags.
    - Separates non-diegetic music_style from spoken dialogue.
    """
    parts: List[str] = []

    subj_clean = (subject_name or "").strip()
    if has_first_image:
        if is_reference_image:
            if subj_clean:
                anchor = f"{subj_clean} (<Subject 1>, <Picture 1>)"
            else:
                anchor = "<Subject 1> (<Picture 1>)"
            if has_second_image:
                anchor += " (additional visual reference: <Picture 2>)"
        else:
            if subj_clean:
                anchor = f"{subj_clean} (<Subject 1>, <Picture 1>)"
            else:
                anchor = "<Subject 1> (<Picture 1>)"
            if has_second_image:
                anchor += " transitioning smoothly toward <Picture 2>"
    elif is_reference_image and has_second_image:
        anchor = f"{subj_clean} (<Picture 1>)" if subj_clean else "<Picture 1>"
    else:
        anchor = subj_clean

    vis_clean = (visual_prompt or "").strip()
    if vis_clean and "@ref" in vis_clean.lower():
        vis_clean = re.sub(
            r"@ref([1-9])\b",
            lambda m: f"<Subject {m.group(1)}> (<Picture {m.group(1)}>)",
            vis_clean,
            flags=re.IGNORECASE,
        )
    if anchor and vis_clean:
        if "<Subject" not in vis_clean and "<Picture" not in vis_clean:
            parts.append(f"{anchor}: {vis_clean}")
        else:
            parts.append(vis_clean)
    elif vis_clean:
        parts.append(vis_clean)
    elif anchor:
        parts.append(
            f"{anchor} speaking and singing expressively with natural lip synchronization, "
            "subtle head movement, and realistic cinematic lighting."
        )

    cam_clean = (camera_instruction or "").strip()
    if cam_clean and cam_clean not in vis_clean:
        parts.append(f"Camera direction: {cam_clean}")

    dlg_clean = (dialogue_text or "").strip()
    if dlg_clean:
        lang_tag = "German"
        dl_low = (dialogue_lang or "").strip().lower()
        if dl_low in ("en", "english", "englisch"):
            lang_tag = "English"
        elif dl_low in ("de", "german", "deutsch"):
            lang_tag = "German"
        elif dl_low and dl_low not in ("auto", "automatisch"):
            lang_tag = dialogue_lang.strip()

        speaker_ref = f"{subj_clean} (<Subject 1>) (S1)" if subj_clean else "<Subject 1> (S1)"
        if "<d>" in dlg_clean and "</d>" in dlg_clean:
            parts.append(f"{speaker_ref} says: {dlg_clean}")
        else:
            parts.append(f"{speaker_ref} says: <d>[{lang_tag}] {dlg_clean}</d>")

    mus_clean = (music_style or "").strip()
    if mus_clean:
        parts.append(f"[Music Style: {mus_clean}]")

    return " ".join(parts).strip()


_H3_REF_TAG_RE = re.compile(
    r"<(?:Subject|Picture|Audio|Video|Character|Item|Outfit|Location|Style|Motion)\s+\d+>",
    re.IGNORECASE,
)
_H3_DIALOGUE_TAG_RE = re.compile(r"<d>([\s\S]*?)</d>", re.IGNORECASE)
_H3_AT_REF_RE = re.compile(r"@ref\d+\b", re.IGNORECASE)
_H3_SHOT_TAG_RE = re.compile(r"\[Shot\s+\d+\]", re.IGNORECASE)


def _ensure_h3_ref_picture_tags(prompt: str, has_first: bool, has_second: bool) -> str:
    """Prepends <Picture 1> (and optional <Picture 2>) anchor tags for MiniMaxH3ReferenceToVideo
    when the prompt does not already contain explicit <Picture n> / <Subject n> / @refN tokens."""
    base = (prompt or "").strip()
    if not has_first and not has_second:
        return base or "Cinematic scene, high quality, natural lighting"
    if re.search(r"<(?:Picture|Subject|Character)\s+\d+>|@ref\d+\b", base, re.IGNORECASE):
        return base
    if has_first and has_second:
        prefix = "Using the subject and visual style from <Picture 1> and <Picture 2>:"
    else:
        prefix = "Using the subject and visual appearance from <Picture 1>:"
    return f"{prefix} {base}" if base else prefix


def _normalize_image_mode(image_mode: Optional[str]) -> str:
    val = str(image_mode or "first_frame").strip().lower()
    if val in ("reference", "ref", "ref2v", "ref2va", "subject_reference"):
        return "reference"
    return "first_frame"


def extract_h3_protected_tokens(text: str) -> dict:
    """Extracts MiniMax H3 structural tags that must survive prompt rewrites."""
    src = str(text or "")
    return {
        "refs": [m.lower() for m in _H3_REF_TAG_RE.findall(src)],
        "at_refs": [m.lower() for m in _H3_AT_REF_RE.findall(src)],
        "dialogues": [d.strip() for d in _H3_DIALOGUE_TAG_RE.findall(src)],
        "shots": [m.lower() for m in _H3_SHOT_TAG_RE.findall(src)],
    }


def validate_and_preserve_h3_tags(original_prompt: str, candidate_prompt: str) -> Tuple[str, bool]:
    """Validates a rewritten/normalized prompt against the original H3 structural tags.

    Returns (prompt_to_use, is_valid). If any protected tag (<Subject N>, <Picture N>,
    <d>...</d>, @refN, [Shot N]) from original_prompt was dropped or corrupted, falls
    back safely to original_prompt without raising an error.
    """
    orig = (original_prompt or "").strip()
    cand = (candidate_prompt or "").strip()
    if not cand:
        return orig, False
    if not orig:
        return cand, True

    orig_tokens = extract_h3_protected_tokens(orig)
    cand_tokens = extract_h3_protected_tokens(cand)

    for key in ("refs", "at_refs", "shots"):
        for token in orig_tokens[key]:
            if token not in cand_tokens[key]:
                return orig, False

    if len(cand_tokens["dialogues"]) < len(orig_tokens["dialogues"]):
        return orig, False
    for dlg in orig_tokens["dialogues"]:
        if dlg and dlg not in cand_tokens["dialogues"]:
            return orig, False

    return cand, True


class _GraphScope:
    def __init__(self, nodes, links, prefix="", subgraph=None, outer_node=None, outer_scope=None):
        self.nodes = {n["id"]: n for n in nodes}
        self.links = {}
        for raw in links:
            link = _norm_link(raw)
            self.links[link["id"]] = link
        self.prefix = prefix
        self.subgraph = subgraph
        self.outer_node = outer_node
        self.outer_scope = outer_scope


class EclipseWorkflowConverter:
    """Converts a ComfyUI UI-format workflow (such as minimaxH3Lipsync_v41.json)
    with Eclipse SetNode/GetNode/GetAllActiveNode and Subgraphs into a clean
    ComfyUI API-format prompt dict.
    """

    def __init__(self, workflow: dict, object_info: Optional[dict] = None):
        self.wf = copy.deepcopy(workflow)
        self.object_info = object_info or {}
        self.subgraphs = {s["id"]: s for s in self.wf.get("definitions", {}).get("subgraphs", [])}
        self.top = _GraphScope(self.wf["nodes"], self.wf.get("links", []))
        self.api: dict[str, dict] = {}
        self.overrides: dict[str, dict] = {}
        self.modes: dict[int, int] = {}
        self.unlinks: dict[str, list[str]] = {}
        self.set_registry: dict[str, tuple[_GraphScope, dict]] = {}

    def _build_set_registry(self):
        self.set_registry = {}
        for nid, node in self.top.nodes.items():
            if node.get("type") == "SetNode [Eclipse]":
                if self._mode(self.top, node) == 0:
                    wvals = node.get("widgets_values") or []
                    if wvals and isinstance(wvals[0], str):
                        self.set_registry[wvals[0]] = (self.top, node)

    @staticmethod
    def _node_widgets(node: dict) -> dict[str, Any]:
        res: dict[str, Any] = {}
        ntype = node.get("type", "")
        w_vals = node.get("widgets_values")
        if isinstance(w_vals, dict):
            res.update(w_vals)
        elif isinstance(w_vals, list):
            inp_defs = [i for i in node.get("inputs", []) if "widget" in i]
            inp_widgets = [i["name"] for i in inp_defs]
            inp_types = {i["name"]: i.get("type") for i in inp_defs}
            if not inp_widgets and "widgets" in node:
                for w in node["widgets"]:
                    if isinstance(w, dict) and "name" in w:
                        inp_widgets.append(w["name"])
                    elif isinstance(w, str):
                        inp_widgets.append(w)

            val_idx = 0
            if ntype == "Smart Folder [Eclipse]" and len(w_vals) > len(inp_widgets) and isinstance(w_vals[0], list):
                val_idx = 1
            elif ntype == "Lora Stack [Eclipse]" and len(w_vals) == len(inp_widgets) + 1:
                val_idx = 1

            for idx_w, wname in enumerate(inp_widgets):
                if val_idx >= len(w_vals):
                    break
                if ntype == "Load Batch From Folder (Step Advanced) [Eclipse]" and wname == "include_subfolders" and w_vals[val_idx] is None:
                    val_idx += 1
                    if val_idx >= len(w_vals):
                        break

                val = w_vals[val_idx]
                val_idx += 1

                if isinstance(val, list) and inp_types.get(wname) == "STRING":
                    val = ",".join(str(x) for x in val)

                next_wname = inp_widgets[idx_w + 1] if (idx_w + 1) < len(inp_widgets) else ""
                if (
                    val_idx < len(w_vals)
                    and isinstance(w_vals[val_idx], str)
                    and w_vals[val_idx] in CONTROL_VALUES
                    and not next_wname.endswith("_control")
                    and wname in ("seed", "noise_seed", "batch_index")
                ):
                    val_idx += 1

                res[wname] = val

        named = node.get("widgets_values_named")
        if isinstance(named, dict):
            for k, v in named.items():
                if k not in res:
                    res[k] = v
        return res

    def _mode(self, scope: _GraphScope, node: dict) -> int:
        if scope is self.top and node["id"] in self.modes:
            return self.modes[node["id"]]
        return node.get("mode", 0) or 0

    def _key(self, scope: _GraphScope, node: dict) -> str:
        return f"{scope.prefix}{node['id']}"

    def _input_source(self, scope: _GraphScope, node: dict, inp: dict):
        key = self._key(scope, node)
        if inp["name"] in self.unlinks.get(key, []) or (scope is self.top and inp["name"] in self.unlinks.get(str(node["id"]), [])):
            return None
        link_id = inp.get("link")
        if link_id is not None:
            link = scope.links.get(link_id)
            if link is None:
                return None
            return self._resolve_output(scope, link["origin_id"], link["origin_slot"])
        if "widget" in inp:
            named = self._node_widgets(node)
            value = named.get(inp["name"])
            if value is not None:
                return ("value", value)
        return None

    def _resolve_subgraph_input(self, scope: _GraphScope, slot: int):
        sg_inputs = scope.subgraph["inputs"]
        if slot >= len(sg_inputs):
            return None
        name = sg_inputs[slot]["name"]
        outer = scope.outer_node
        if scope.outer_scope is self.top:
            forced = self.overrides.get(str(outer["id"]), {})
            if name in forced:
                return ("value", forced[name])
        for inp in outer.get("inputs", []):
            if inp.get("name") == name:
                src = self._input_source(scope.outer_scope, outer, inp)
                if src is not None:
                    return src
                break
        named = self._node_widgets(outer)
        if named.get(name) is not None:
            return ("value", named[name])
        return None

    def _resolve_var(self, var_name: str):
        entry = self.set_registry.get(var_name)
        if not entry:
            return None
        set_scope, set_node = entry
        inputs = set_node.get("inputs", [])
        if not inputs:
            return None
        return self._input_source(set_scope, set_node, inputs[0])

    def _resolve_output(self, scope: _GraphScope, node_id: int, slot: int):
        if node_id == -10:
            return self._resolve_subgraph_input(scope, slot)
        node = scope.nodes.get(node_id)
        if node is None:
            return None
        mode = self._mode(scope, node)
        if mode == MODE_MUTE:
            return None
        if mode == MODE_BYPASS:
            return self._bypass(scope, node, slot)
        ntype = node["type"]
        if ntype in FRONTEND_ONLY_NODES:
            return None
        if ntype in ("Reroute", "SetNode [Eclipse]"):
            inputs = node.get("inputs", [])
            return self._input_source(scope, node, inputs[0]) if inputs else None
        if ntype == "GetNode [Eclipse]":
            wvals = node.get("widgets_values") or []
            return self._resolve_var(wvals[0]) if wvals else None
        if ntype == "GetAllActiveNode":
            wvals = node.get("widgets_values") or []
            var_idx = 2 + slot
            if var_idx < len(wvals):
                return self._resolve_var(wvals[var_idx])
            return None
        if ntype == "PrimitiveNode":
            vals = node.get("widgets_values") or []
            return ("value", vals[0]) if vals else None
        if ntype in self.subgraphs:
            sg = self.subgraphs[ntype]
            inner = _GraphScope(
                sg["nodes"], sg["links"], prefix=f"{scope.prefix}{node['id']}:",
                subgraph=sg, outer_node=node, outer_scope=scope,
            )
            for link in inner.links.values():
                if link["target_id"] == -20 and link["target_slot"] == slot:
                    return self._resolve_output(inner, link["origin_id"], link["origin_slot"])
            return None
        self._emit(scope, node)
        return ("link", self._key(scope, node), slot)

    def _bypass(self, scope: _GraphScope, node: dict, slot: int):
        outputs = node.get("outputs", [])
        if slot >= len(outputs):
            return None
        want = outputs[slot].get("type")
        want_types = {t.strip() for t in str(want or "").split(",") if t.strip()}
        for inp in node.get("inputs", []):
            if inp.get("link") is None:
                continue
            inp_type = inp.get("type")
            inp_types = {t.strip() for t in str(inp_type or "").split(",") if t.strip()}
            if (
                inp_type == want
                or want == "*"
                or inp_type == "*"
                or "*" in want_types
                or "*" in inp_types
                or bool(want_types & inp_types)
            ):
                return self._input_source(scope, node, inp)
        return None

    def _emit(self, scope: _GraphScope, node: dict) -> None:
        key = self._key(scope, node)
        if key in self.api:
            return
        entry: dict[str, Any] = {"class_type": node["type"], "inputs": {}}
        self.api[key] = entry
        inputs = entry["inputs"]
        seen = set()
        for inp in node.get("inputs", []):
            name = inp["name"]
            src = self._input_source(scope, node, inp)
            if src is None:
                continue
            inputs[name] = [src[1], src[2]] if src[0] == "link" else src[1]
            seen.add(name)
        named = self._node_widgets(node)
        for name, value in named.items():
            if name in seen or value is None:
                continue
            if name == "control_after_generate":
                continue
            if name.startswith("_") or " " in name:
                continue
            inputs[name] = value
        for name, value in self.overrides.get(key, {}).items():
            inputs[name] = value
        for name in self.unlinks.get(key, []):
            inputs.pop(name, None)
        if scope is self.top:
            for name, value in self.overrides.get(str(node["id"]), {}).items():
                inputs[name] = value
            for name in self.unlinks.get(str(node["id"]), []):
                inputs.pop(name, None)

        # Normalize COMBO inputs against ComfyUI object_info (resolves \ vs / and subfolder vs root paths for both V1 & V3 schemas)
        ntype = node.get("type", "")
        if ntype and ntype in self.object_info:
            cinfo = self.object_info[ntype].get("input", {})
            spec_map = {}
            if isinstance(cinfo.get("required"), dict):
                spec_map.update(cinfo["required"])
            if isinstance(cinfo.get("optional"), dict):
                spec_map.update(cinfo["optional"])

            for k, val in list(inputs.items()):
                if isinstance(val, list) and len(val) == 2:
                    continue
                spec = spec_map.get(k)
                allowed = _extract_combo_options(spec)
                if isinstance(allowed, list):
                    if val not in allowed and isinstance(val, str):
                        val_fwd = val.replace("\\", "/")
                        val_bck = val.replace("/", "\\")
                        if val_fwd in allowed:
                            inputs[k] = val_fwd
                        elif val_bck in allowed:
                            inputs[k] = val_bck
                        else:
                            base = os.path.basename(val_fwd).lower()
                            matched = None
                            for a in allowed:
                                if isinstance(a, str) and os.path.basename(a.replace("\\", "/")).lower() == base:
                                    matched = a
                                    break
                            if matched is not None:
                                inputs[k] = matched
                            elif "None" in allowed:
                                inputs[k] = "None"
                                if ntype == "Lora Stack [Eclipse]" and k.startswith("lora_name_"):
                                    sw_key = k.replace("lora_name_", "switch_")
                                    if sw_key in inputs:
                                        inputs[sw_key] = False

    def convert(
        self,
        outputs: list[int],
        overrides: dict[int | str, dict] | None = None,
        modes: dict[int, int] | None = None,
        unlinks: dict[int | str, list[str]] | None = None,
    ) -> dict:
        self.api = {}
        self.overrides = {str(k): v for k, v in (overrides or {}).items()}
        self.modes = dict(modes or {})
        self.unlinks = {str(k): v for k, v in (unlinks or {}).items()}
        self._build_set_registry()
        for node_id in outputs:
            if node_id in self.top.nodes and self._mode(self.top, self.top.nodes[node_id]) == 0:
                self._emit(self.top, self.top.nodes[node_id])
        self._prune([str(n) for n in outputs if str(n) in self.api])
        return self.api

    def _prune(self, roots: list[str]) -> None:
        keep: set[str] = set()
        stack = list(roots)
        while stack:
            key = stack.pop()
            if key in keep or key not in self.api:
                continue
            keep.add(key)
            for value in self.api[key]["inputs"].values():
                if isinstance(value, list) and len(value) == 2 and isinstance(value[0], str):
                    stack.append(value[0])
        self.api = {k: v for k, v in self.api.items() if k in keep}


def _format_http_error(code: int, detail: any, lang: str = "de") -> str:
    is_en = str(lang or "").lower().startswith("en")
    if isinstance(detail, dict):
        err_obj = detail.get("error") if isinstance(detail.get("error"), dict) else detail
        err_type = err_obj.get("type", "") if isinstance(err_obj, dict) else ""
        if err_type == "missing_node_type":
            extra = err_obj.get("extra_info", {}) if isinstance(err_obj, dict) else {}
            node_name = str(extra.get("class_type") or (err_obj.get("message") if isinstance(err_obj, dict) else "Custom Node"))
            nn_low = node_name.lower()
            pack_name = ""
            pack_url = ""
            if "[eclipse]" in nn_low or "eclipse" in nn_low:
                pack_name, pack_url = "ComfyUI_Eclipse", "https://github.com/tmode-1960/ComfyUI_Eclipse"
            elif nn_low.startswith("vhs_"):
                pack_name, pack_url = "ComfyUI-VideoHelperSuite", "https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite"
            elif nn_low.startswith("ngh3") or nn_low.startswith("ngcontext") or nn_low.startswith("ngproject") or "minimaxh3director" in nn_low or "retakestitch" in nn_low:
                pack_name, pack_url = "ComfyUI-MiniMaxH3-Director", "https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director"
            elif "platoskey" in nn_low:
                pack_name, pack_url = "ComfyUI-H3-Text-Encoders", "https://github.com/alisson-anjos/ComfyUI-H3-Text-Encoders"
            elif "bexplains" in nn_low or "refpack" in nn_low:
                pack_name, pack_url = "ComfyUI-RefPacks", "https://github.com/BExplains/ComfyUI-RefPacks"
            elif "plenio" in nn_low:
                pack_name, pack_url = "Plenio-Music-Production-System", "https://github.com/jplenio/Plenio-Music-Production-System"
            elif "obvpm" in nn_low or nn_low.startswith("h3timeline") or nn_low.startswith("h3mctx") or nn_low.startswith("h3trim"):
                pack_name, pack_url = "comfyui-obvpm-timeline", "https://github.com/chanon/comfyui-obvpm-timeline"

            if pack_name and pack_url:
                if is_en:
                    return (
                        f"ComfyUI Custom Node missing: '{node_name}'. "
                        f"This extension is not installed or outdated in your ComfyUI setup. "
                        f"Please install or update '{pack_name}' ({pack_url}) "
                        f"in ComfyUI/custom_nodes/ and restart ComfyUI."
                    )
                return (
                    f"ComfyUI Custom Node fehlt: '{node_name}'. "
                    f"Diese Erweiterung ist in deiner ComfyUI-Installation nicht vorhanden oder veraltet. "
                    f"Bitte installiere bzw. aktualisiere '{pack_name}' ({pack_url}) "
                    f"in ComfyUI/custom_nodes/ und starte ComfyUI neu."
                )
            if is_en:
                return (
                    f"ComfyUI Custom Node missing: '{node_name}'. "
                    f"Please install or update the corresponding custom node pack in ComfyUI/custom_nodes/ (e.g. via ComfyUI-Manager) and restart ComfyUI."
                )
            return (
                f"ComfyUI Custom Node fehlt: '{node_name}'. "
                f"Bitte installiere bzw. aktualisiere das passende Custom-Node-Pack in ComfyUI/custom_nodes/ (z. B. über ComfyUI-Manager) und starte ComfyUI neu."
            )
        msg = err_obj.get("message") or err_obj.get("error") or str(err_obj) if isinstance(err_obj, dict) else str(err_obj)
    else:
        msg = str(detail)
    return f"ComfyUI HTTP {code}: {msg}"


def _find_subfolder_recursive(root_dir: str, target_name: str, max_depth: int = 4) -> Optional[str]:
    """Searches for a subfolder by name up to max_depth levels deep, prioritizing shallower matches."""
    if not root_dir or not os.path.isdir(root_dir):
        return None
    root_norm = os.path.abspath(root_dir)
    target_lower = target_name.lower()

    if os.path.basename(root_norm).lower() == target_lower:
        return root_norm

    current_level = [root_norm]
    for _ in range(max_depth):
        next_level = []
        for parent in current_level:
            try:
                with os.scandir(parent) as it:
                    for entry in it:
                        try:
                            if entry.is_dir(follow_symlinks=False):
                                if entry.name.lower() == target_lower:
                                    return entry.path
                                if entry.name.lower() in ("models", "output", "temp", "inputs", ".git", "__pycache__", "venv", "node_modules"):
                                    continue
                                next_level.append(entry.path)
                        except Exception:
                            continue
            except Exception:
                continue
        current_level = next_level
        if not current_level:
            break
    return None


def format_comfy_execution_error(msgs: Any) -> str:
    """Formats raw ComfyUI execution errors into clean, actionable diagnostic messages."""
    if not msgs:
        return "ComfyUI meldete einen unbekannten Ausführungsfehler."

    err_info = None
    if isinstance(msgs, list):
        for item in msgs:
            if isinstance(item, list) and len(item) >= 2 and item[0] == "execution_error":
                err_info = item[1]
                break
            elif isinstance(item, dict) and item.get("type") == "execution_error":
                err_info = item
                break

    if isinstance(err_info, dict):
        exc_msg = str(err_info.get("exception_message") or "").strip()
        exc_type = str(err_info.get("exception_type") or "RuntimeError")
        node_type = str(err_info.get("node_type") or "")
        node_id = str(err_info.get("node_id") or "")

        # Specific diagnosis for common issues
        if "VAE is invalid: None" in exc_msg or "VAE is invalid" in exc_msg:
            return (
                "ComfyUI Fehler: VAE ist ungültig oder konnte nicht initialisiert werden (VAE is invalid: None).\n\n"
                "Ursache: Entweder fehlt das Video-VAE im Ordner 'models/vae/' (z. B. 'minimax_h3_video_vae_fp16.safetensors'), "
                "oder ComfyUI konnte das VAE im Workflow nicht an den Decoder übergeben.\n"
                "Lösung: Bitte überprüfe im Modell-Manager von tA-VideoMaker oder in ComfyUI, ob das Video-VAE vorhanden ist."
            )
        if "CUDA out of memory" in exc_msg or "OutOfMemoryError" in exc_msg:
            return (
                f"ComfyUI Grafikspeicher-Fehler (CUDA Out of Memory) in Node {node_type} (#{node_id}):\n\n"
                "Der VRAM deiner Grafikkarte reicht für diese Auflösung oder Szenenlänge nicht aus.\n"
                "Lösung: Verringere die Auflösung (z. B. auf 540p oder 480p) oder kürze die Szenendauer."
            )

        res = f"ComfyUI Ausführungsfehler in Node '{node_type}' (#{node_id}): {exc_type}"
        if exc_msg:
            res += f"\n{exc_msg}"
        return res

    return f"ComfyUI Fehler bei der Generierung: {msgs}"


def filter_and_renumber_refpacks_for_prompt(refpacks: Optional[List[dict]], prompt: str) -> Tuple[List[dict], str]:
    """Returns only the RefPacks whose <role N> tag appears in prompt and renumbers
    matched tags 1..k per role so BExplainsRefPackToH3 never sees missing indices or
    loads unused characters/items (preventing duplicate/wrong characters and saving VRAM).
    """
    text = str(prompt or "")
    if not refpacks or not isinstance(refpacks, list) or not text.strip():
        return [], text

    role_aliases = {
        "character": ("character", "subject"),
        "subject": ("subject", "character"),
        "video": ("video", "motion"),
        "motion": ("motion", "video"),
    }
    role_counts: dict = {}
    new_role_counts: dict = {}
    matched: List[dict] = []
    # Collect (bucket, old_idx, new_idx, names) to rewrite tags in a single pass
    replacements: dict = {}
    for item in refpacks:
        if isinstance(item, str):
            fname = item.strip()
            role = "character"
            entry = {"filename": fname, "role": role}
        elif isinstance(item, dict):
            fname = str(item.get("filename") or "").strip()
            role = str(item.get("role") or "character").lower().strip()
            entry = item
        else:
            continue
        if not fname:
            continue
        if role in ("character", "subject"):
            bucket = "character"
        elif role in ("video", "motion"):
            bucket = "video"
        else:
            bucket = role
        old_idx = role_counts.get(bucket, 0) + 1
        role_counts[bucket] = old_idx

        names = role_aliases.get(role, (role,))
        alt = "|".join(re.escape(n) for n in names)
        pattern = rf"<\s*(?:{alt})\s*{old_idx}\s*>"
        if re.search(pattern, text, flags=re.IGNORECASE):
            new_idx = new_role_counts.get(bucket, 0) + 1
            new_role_counts[bucket] = new_idx
            matched.append(entry)
            if new_idx != old_idx:
                for n in names:
                    replacements[(n.lower(), old_idx)] = new_idx

    if replacements:
        def _repl(m: re.Match) -> str:
            label = m.group(1)
            idx_val = int(m.group(2))
            mapped = replacements.get((label.lower(), idx_val))
            if mapped is not None:
                return f"<{label} {mapped}>"
            return m.group(0)

        text = re.sub(r"<\s*([A-Za-z_]+)\s*(\d+)\s*>", _repl, text)
    return matched, text


def filter_refpacks_for_prompt(refpacks: Optional[List[dict]], prompt: str) -> List[dict]:
    """Returns only the RefPacks whose <role N> tag actually appears in prompt (case-insensitive)."""
    matched, _ = filter_and_renumber_refpacks_for_prompt(refpacks, prompt)
    return matched


class ComfyClient:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8188",
        lang: str = "de",
        launch_cmd: str = "",
        output_dir: str = "",
    ):
        self.base_url = base_url.rstrip("/")
        self.client_id = uuid.uuid4().hex
        self.lang = lang
        self.launch_cmd = str(launch_cmd or "").strip()
        self.output_dir = str(output_dir or "").strip()

    def _request(self, path: str, data: dict | None = None, timeout: float = 30,
                 headers: dict | None = None, method: str | None = None):
        url = self.base_url + path
        body = json.dumps(data).encode("utf-8") if data is not None else None
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", **(headers or {})},
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = resp.read()
                return json.loads(payload.decode("utf-8")) if payload else {}
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")
            try:
                detail = json.loads(detail)
            except ValueError:
                pass
            raise ComfyError(_format_http_error(err.code, detail, lang=self.lang)) from err
        except (urllib.error.URLError, socket.timeout, ConnectionError) as err:
            is_en = str(self.lang or "").lower().startswith("en")
            errMsg = f"ComfyUI is not reachable ({self.base_url}): {err}" if is_en else f"ComfyUI ist nicht erreichbar ({self.base_url}): {err}"
            raise ComfyError(errMsg) from err

    def is_alive(self, timeout: float = 3.0, retries: int = 1, retry_delay: float = 1.0) -> bool:
        attempts = max(1, int(retries or 1))
        for attempt in range(attempts):
            try:
                self._request("/api/system_stats", timeout=timeout)
                return True
            except Exception:
                if attempt + 1 < attempts:
                    time.sleep(retry_delay)
        return False

    def system_stats(self) -> dict:
        return self._request("/api/system_stats", timeout=5)

    def get_hardware_profile(self) -> dict:
        """Determines GPU name, total VRAM and selects the appropriate profile (eco/balanced/ultra)."""
        stats = {}
        try:
            stats = self.system_stats()
        except Exception:
            return {
                "connected": False,
                "gpu_name": "Unbekannt",
                "vram_gb": 8.0,
                "profile": "eco",
                "recommended_res": "480p",
                "max_shot_seconds": 4.5,
            }

        devices = stats.get("devices") or []
        gpu_name = "CPU / Standard"
        vram_bytes = 8 * 1024 * 1024 * 1024  # default to 8GB assumption

        for dev in devices:
            if dev.get("type") == "cuda" or "vram_total" in dev:
                gpu_name = dev.get("name", "NVIDIA GPU")
                vram_bytes = dev.get("vram_total", vram_bytes)
                break

        vram_gb = round(vram_bytes / (1024 ** 3), 1)

        # Profile selection
        if vram_gb <= 8.5:
            profile = "eco"
            rec_res = "480p"
            max_shot = 4.5
            auto_upscale = True
        elif vram_gb < 18.0:
            profile = "balanced"
            rec_res = "720p"
            max_shot = 6.0
            auto_upscale = False
        else:
            profile = "ultra"
            rec_res = "1080p"
            max_shot = 10.0
            auto_upscale = False

        return {
            "connected": True,
            "gpu_name": gpu_name,
            "vram_gb": vram_gb,
            "profile": profile,
            "recommended_res": rec_res,
            "max_shot_seconds": max_shot,
            "auto_upscale": auto_upscale,
        }

    @staticmethod
    def _check_dir_for_custom_nodes(cand: str, max_depth: int = 4) -> Optional[str]:
        """Checks a candidate directory for custom_nodes directly, under ComfyUI/, or recursively."""
        clean = str(cand or "").strip().strip('"').strip("'")
        if not clean:
            return None
        if os.path.isfile(clean):
            clean = os.path.dirname(clean)
        if not os.path.isdir(clean):
            return None
        if os.path.basename(clean.rstrip("/\\")).lower() == "custom_nodes":
            return clean
        p1 = os.path.join(clean, "custom_nodes")
        if os.path.isdir(p1):
            return p1
        p2 = os.path.join(clean, "ComfyUI", "custom_nodes")
        if os.path.isdir(p2):
            return p2
        return _find_subfolder_recursive(clean, "custom_nodes", max_depth=max_depth)

    def get_custom_nodes_path(self, configured_comfy_dir: str = "") -> Optional[str]:
        """Resolves the physical directory of ComfyUI custom_nodes (local Windows, WSL, Portable, or Desktop App)."""
        cache_key = (configured_comfy_dir or "", self.launch_cmd or "", self.output_dir or "")
        cached = getattr(self, "_cached_cn_path", None)
        if cached and cached[0] == cache_key and cached[1] and os.path.isdir(cached[1]):
            return cached[1]
        found = self._resolve_custom_nodes_path(configured_comfy_dir)
        if found and os.path.isdir(found):
            self._cached_cn_path = (cache_key, found)
        return found

    def _resolve_custom_nodes_path(self, configured_comfy_dir: str = "") -> Optional[str]:
        # 1. Configured directory from Settings (direct + deep recursive search up to 4 levels)
        found = self._check_dir_for_custom_nodes(configured_comfy_dir, max_depth=4)
        if found:
            return found

        # 1b. Derive from configured launch script or output directory (handles custom install roots like C:\comfyui-easy-4000\...)
        if self.launch_cmd and not (self.launch_cmd.startswith("wsl") or "~/" in self.launch_cmd or ".sh" in self.launch_cmd):
            found = self._check_dir_for_custom_nodes(self.launch_cmd, max_depth=4)
            if found:
                return found
        if self.output_dir and os.path.isdir(self.output_dir):
            out_parent = os.path.dirname(os.path.normpath(self.output_dir))
            for cand in (out_parent, os.path.dirname(out_parent)):
                found = self._check_dir_for_custom_nodes(cand, max_depth=2)
                if found:
                    return found

        # 2. Derive from ComfyUI /system_stats argv
        try:
            stats = self.system_stats()
            argv = stats.get("system", {}).get("argv", [])
            if argv and isinstance(argv, list) and argv:
                # 2a. Check if --base-directory or --user-directory argument was passed
                for idx, arg in enumerate(argv):
                    if arg in ("--base-directory", "--base_directory", "--user-directory", "--user_directory") and idx + 1 < len(argv):
                        base_val = argv[idx + 1]
                        if os.path.isdir(base_val):
                            cn_base = _find_subfolder_recursive(base_val, "custom_nodes", max_depth=3)
                            if cn_base:
                                return cn_base

                main_py = argv[0]
                comfy_dir = os.path.dirname(main_py)

                # Local Windows / native path check first
                p_local = os.path.join(comfy_dir, "custom_nodes")
                if os.path.isdir(p_local):
                    return p_local
                p_parent = os.path.join(os.path.dirname(comfy_dir), "custom_nodes")
                if os.path.isdir(p_parent):
                    return p_parent
                rec_argv = _find_subfolder_recursive(comfy_dir, "custom_nodes", max_depth=3)
                if rec_argv:
                    return rec_argv

                # If path indicates WSL / Linux and not Windows drive letter
                if "/" in main_py and not (len(main_py) >= 2 and main_py[1] == ":"):
                    linux_custom_nodes = os.path.join(comfy_dir, "custom_nodes").replace("\\", "/")
                    for distro in ["Ubuntu-26.04", "Ubuntu-24.04", "Ubuntu-22.04", "Ubuntu", "Debian"]:
                        candidate = f"\\\\wsl.localhost\\{distro}" + linux_custom_nodes.replace("/", "\\")
                        if os.path.isdir(candidate):
                            return candidate
                        candidate2 = f"\\\\wsl$\\{distro}" + linux_custom_nodes.replace("/", "\\")
                        if os.path.isdir(candidate2):
                            return candidate2
        except Exception:
            pass

        # 3. Discover running ComfyUI process on Windows via netstat listening port & CommandLine
        if sys.platform == "win32":
            try:
                parsed_port = urllib.parse.urlparse(self.base_url).port or 8188
                no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                netstat_proc = subprocess.run(
                    ["netstat", "-ano", "-p", "tcp"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=5,
                    creationflags=no_win,
                )
                pid = None
                if netstat_proc.returncode == 0:
                    for line in netstat_proc.stdout.splitlines():
                        if f":{parsed_port}" in line and "LISTENING" in line:
                            parts = line.strip().split()
                            if parts:
                                pid = parts[-1]
                                break
                if pid and pid.isdigit() and int(pid) > 0:
                    ps_cmd = [
                        "powershell", "-NoProfile", "-Command",
                        f"(Get-CimInstance Win32_Process -Filter 'ProcessId = {pid}').CommandLine"
                    ]
                    ps_proc = subprocess.run(
                        ps_cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        timeout=5,
                        creationflags=no_win,
                    )
                    cmd_line = ps_proc.stdout.strip()
                    if cmd_line:
                        import re
                        import shlex
                        try:
                            tokens = shlex.split(cmd_line, posix=False)
                        except Exception:
                            tokens = cmd_line.split()
                        paths_found = []
                        for tok in tokens:
                            clean_tok = tok.strip().strip('"').strip("'")
                            if len(clean_tok) >= 3 and clean_tok[1:3] == ":\\":
                                paths_found.append(clean_tok)
                        if not paths_found:
                            paths_found = re.findall(r'[A-Za-z]:\\[^"\'\r\n\t]+', cmd_line)
                        for pf in paths_found:
                            curr = pf.strip()
                            while curr and len(curr) > 3:
                                cand_cn = os.path.join(curr, "custom_nodes")
                                if os.path.isdir(cand_cn):
                                    return cand_cn
                                cand_cn2 = os.path.join(curr, "ComfyUI", "custom_nodes")
                                if os.path.isdir(cand_cn2):
                                    return cand_cn2
                                rec_pid = _find_subfolder_recursive(curr, "custom_nodes", max_depth=3)
                                if rec_pid:
                                    return rec_pid
                                parent = os.path.dirname(curr)
                                if parent == curr:
                                    break
                                curr = parent
            except Exception:
                pass

        # 4. ComfyUI Desktop App detection (APPDATA config & Documents folder)
        if sys.platform == "win32":
            try:
                appdata = os.environ.get("APPDATA")
                if appdata:
                    desktop_cfg = os.path.join(appdata, "ComfyUI", "config.json")
                    if os.path.isfile(desktop_cfg):
                        with open(desktop_cfg, "r", encoding="utf-8") as f:
                            cfg_data = json.load(f)
                            base_p = cfg_data.get("basePath") or cfg_data.get("base_path") or cfg_data.get("baseDirectory")
                            if base_p and os.path.isdir(base_p):
                                cn_dt = _find_subfolder_recursive(base_p, "custom_nodes", max_depth=3)
                                if cn_dt:
                                    return cn_dt
            except Exception:
                pass

            try:
                user_docs = os.path.join(os.path.expanduser("~"), "Documents")
                if os.path.isdir(user_docs):
                    # Direct standard ComfyUI Documents folder
                    dt_std = os.path.join(user_docs, "ComfyUI", "custom_nodes")
                    if os.path.isdir(dt_std):
                        return dt_std
                    # Scan ComfyUI or Easy-Install folders inside Documents (handles Pixaroma / Easy-Install layouts)
                    with os.scandir(user_docs) as it:
                        for entry in it:
                            try:
                                if entry.is_dir(follow_symlinks=False) and "comfy" in entry.name.lower():
                                    cn_cand = _find_subfolder_recursive(entry.path, "custom_nodes", max_depth=4)
                                    if cn_cand:
                                        return cn_cand
                            except Exception:
                                continue
            except Exception:
                pass

        # 5. Scan common ComfyUI portable locations across all drives
        common_candidates = [
            os.path.expanduser("~/ComfyUI"),
            os.path.expanduser("~/ComfyUI_windows_portable"),
            os.path.expanduser("~/Desktop/ComfyUI_windows_portable"),
            os.path.expanduser("~/Desktop/ComfyUI"),
            os.path.expanduser("~/Documents/ComfyUI"),
            os.path.expanduser("~/Documents/ComfyUI-Easy-Install"),
        ]
        # Scan all existing Windows drive letters (C: through Z:) instead of only C:-G:
        drive_letters = [chr(c) for c in range(ord("C"), ord("Z") + 1) if os.path.isdir(f"{chr(c)}:\\")]
        for drive in drive_letters:
            common_candidates.extend([
                f"{drive}:\\ComfyUI_windows_portable",
                f"{drive}:\\ComfyUI",
                f"{drive}:\\AI\\ComfyUI_windows_portable",
                f"{drive}:\\AI\\ComfyUI",
                f"{drive}:\\ComfyUI-Easy-Install",
            ])
        for c in common_candidates:
            if not os.path.isdir(c):
                continue
            cand_cn = os.path.join(c, "custom_nodes")
            if os.path.isdir(cand_cn):
                return cand_cn
            cand_cn2 = os.path.join(c, "ComfyUI", "custom_nodes")
            if os.path.isdir(cand_cn2):
                return cand_cn2
            rec_c = _find_subfolder_recursive(c, "custom_nodes", max_depth=3)
            if rec_c:
                return rec_c

        return None

    def get_comfy_output_dir(self, configured_comfy_dir: str = "") -> Optional[str]:
        """Resolves the physical directory where ComfyUI saves its outputs on Windows."""
        try:
            stats = self.system_stats()
            argv = stats.get("system", {}).get("argv", [])
            if argv and isinstance(argv, list):
                if "--output-directory" in argv:
                    out_idx = argv.index("--output-directory") + 1
                    linux_out = argv[out_idx]
                    for drive_letter in ["c", "d", "e", "f", "g", "h"]:
                        linux_out = linux_out.replace(f"/mnt/{drive_letter}/", f"{drive_letter.upper()}:\\")
                    win_out = linux_out.replace("/", "\\")
                    if os.path.isdir(win_out):
                        return win_out

                # Standard ComfyUI output directory: <comfy_dir>/output
                if argv:
                    main_py = argv[0]
                    c_dir = os.path.dirname(main_py)
                    candidate_out = os.path.join(c_dir, "output")
                    if os.path.isdir(candidate_out):
                        return candidate_out
                    candidate_parent_out = os.path.join(os.path.dirname(c_dir), "output")
                    if os.path.isdir(candidate_parent_out):
                        return candidate_parent_out

            # Fallback based on resolved custom_nodes directory
            cn_cand = self.get_custom_nodes_path(configured_comfy_dir)
            if cn_cand:
                p_root = os.path.dirname(cn_cand)
                out_c1 = os.path.join(p_root, "output")
                if os.path.isdir(out_c1):
                    return out_c1
                out_c2 = os.path.join(os.path.dirname(p_root), "output")
                if os.path.isdir(out_c2):
                    return out_c2
        except Exception:
            pass

        if configured_comfy_dir and os.path.isdir(configured_comfy_dir):
            c_out = os.path.join(configured_comfy_dir, "output")
            if os.path.isdir(c_out):
                return c_out

        return None

    def get_comfy_base_dir(self, configured_comfy_dir: str = "") -> Optional[str]:
        """Resolves the physical base directory of ComfyUI (supports Windows native & WSL paths)."""
        def _to_accessible_dir(p_str: str) -> Optional[str]:
            s = str(p_str or "").strip()
            if not s:
                return None
            if os.path.isdir(s):
                return s
            if sys.platform == "win32" and s.startswith("/"):
                m = re.match(r"^/mnt/([a-zA-Z])/(.*)$", s)
                if m:
                    win_p = f"{m.group(1).upper()}:\\{m.group(2).replace('/', os.sep)}"
                    if os.path.isdir(win_p):
                        return win_p
                try:
                    no_win = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
                    res = subprocess.run(
                        ["wsl", "wslpath", "-w", s],
                        capture_output=True, text=True, timeout=3, creationflags=no_win,
                    )
                    if res.returncode == 0 and res.stdout.strip():
                        win_p = res.stdout.strip()
                        if os.path.isdir(win_p):
                            return win_p
                except Exception:
                    pass
            return None

        acc = _to_accessible_dir(configured_comfy_dir)
        if acc:
            return acc
        try:
            stats = self.system_stats()
            argv = stats.get("system", {}).get("argv", [])
            if argv and isinstance(argv, list) and argv:
                main_py = argv[0]
                c_dir = os.path.dirname(main_py)
                acc = _to_accessible_dir(c_dir)
                if acc:
                    return acc
        except Exception:
            pass
        return None

    def get_comfy_python_exe(self, configured_comfy_dir: str = "") -> Optional[str]:
        """Finds the local Python executable used by ComfyUI under Windows (e.g. portable or venv)."""
        search_dirs = []
        if configured_comfy_dir and os.path.isdir(configured_comfy_dir):
            search_dirs.append(configured_comfy_dir)
            search_dirs.append(os.path.dirname(configured_comfy_dir))

        try:
            stats = self.system_stats()
            argv = stats.get("system", {}).get("argv", [])
            if argv and isinstance(argv, list) and argv:
                main_py = argv[0]
                c_dir = os.path.dirname(main_py)
                if os.path.isdir(c_dir):
                    search_dirs.append(c_dir)
                    search_dirs.append(os.path.dirname(c_dir))
        except Exception:
            pass

        for d in search_dirs:
            candidates = [
                os.path.join(d, "python_embeded", "python.exe"),
                os.path.join(d, "venv", "Scripts", "python.exe"),
                os.path.join(d, ".venv", "Scripts", "python.exe"),
            ]
            for cand in candidates:
                if os.path.isfile(cand):
                    return os.path.abspath(cand)

        return None

    def check_node_exists(self, node_name: str) -> bool:
        """Checks if a specific node class is registered in ComfyUI."""
        try:
            encoded_name = urllib.parse.quote(node_name, safe="")
            res = self._request(f"/api/object_info/{encoded_name}", timeout=3)
            return bool(res and isinstance(res, dict) and node_name in res and res[node_name].get("input"))
        except Exception:
            return False

    def list_essential_extensions(self, configured_comfy_dir: str = "", lang: str = "") -> List[dict]:
        """Returns the installation status of all essential video and audio node packages."""
        eff_lang = (lang or self.lang or "de").lower()
        is_en = eff_lang.startswith("en")
        extensions = [
            {
                "id": "vhs",
                "folder": "comfyui-videohelpersuite",
                "title": "ComfyUI VideoHelperSuite (VHS)",
                "repo_url": "https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git",
                "description": "Video combination, audio multiplexing and H.264/MP4 export" if is_en else "Video-Kombinierung, Audio-Multiplexing und H.264/MP4 Export",
                "check_node": "VHS_VideoCombine",
                "required": True,
            },
            {
                "id": "minimax_director",
                "folder": "ComfyUI-MiniMaxH3-Director",
                "title": "MiniMax H3 Director Extension (NextGen)",
                "repo_url": "https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director.git",
                "description": "Required for Video & Quick Clip rendering (NGContextConnector, NGH3Director)" if is_en else "Erforderlich für Video- & Quick-Clip-Rendering (NGContextConnector, NGH3Director)",
                "check_node": "NGContextConnector",
                "required": True,
            },
            {
                "id": "comfyui_manager",
                "folder": "comfyui-manager",
                "title": "ComfyUI Manager",
                "repo_url": "https://github.com/ltdrdata/ComfyUI-Manager.git",
                "description": "Package manager for automatic updates and node management" if is_en else "Zentraler Paketmanager für automatische Updates und Node-Verwaltung",
                "check_node": None,
                "required": False,
            },
            {
                "id": "sol_attn",
                "folder": "ComfyUI-sol-attn",
                "title": "ComfyUI Sol-Attn (Sparse Attention for H3)",
                "repo_url": "https://github.com/r-vage/ComfyUI-sol-attn.git",
                "description": "Triton sparse attention & memory optimization tailored for MiniMax H3" if is_en else "Triton Sparse Attention & Speicher-Optimierung speziell für MiniMax H3",
                "check_node": None,
                "required": False,
            },
            {
                "id": "mmaudio",
                "folder": "ComfyUI-MMAudio",
                "title": "ComfyUI MMAudio (Synchformer Audio AI)",
                "repo_url": "https://github.com/kijai/ComfyUI-MMAudio.git",
                "description": "Multimodal video-to-audio and sound effect synthesis synchronized with video" if is_en else "Video-zu-Audio und bildsynchrone Foley- und Soundeffekt-Synthese",
                "check_node": "MMAudioSampler",
                "required": False,
            },
            {
                "id": "infinitetalk",
                "folder": "ComfyUI-WanInfiniteTalk",
                "title": "Wan 2.1 InfiniteTalk Suite",
                "repo_url": "https://github.com/MeiGen-AI/InfiniteTalk.git",
                "description": "Audio-driven talking-head and expressive character video generation for Wan 2.1" if is_en else "Audio-gesteuerte Charakteranimation und Mimik für Wan 2.1",
                "check_node": "WanInfiniteTalkToVideo",
                "required": False,
            },
            {
                "id": "bexplains_refpacks",
                "folder": "BExplains_RefPacks",
                "folder_aliases": ["BExplains_RefPacks", "ComfyUI-RefPacks", "bexplains-refpacks"],
                "title": "BExplains RefPacks (Optional Core)",
                "repo_url": "https://github.com/BExplains/ComfyUI-RefPacks.git",
                "description": "Optional: Save & reuse VAE-cached character, outfit, location and style packs (.safetensors) without extra AI models" if is_en else "Optional: VAE-gecachte Charakter-, Outfit-, Location- & Stil-Packs (.safetensors) wiederverwenden (ohne neue KI-Modelle)",
                "check_node": "BExplainsLoadRefPack",
                "required": False,
            },
            {
                "id": "bexplains_h3_refpacks",
                "folder": "BExplains_H3_RefPacks",
                "folder_aliases": ["BExplains_H3_RefPacks", "ComfyUI-MiniMax-H3-RefPacks", "bexplains-h3-refpacks"],
                "title": "BExplains MiniMax H3 RefPacks (Optional)",
                "repo_url": "https://github.com/BExplains/ComfyUI-MiniMax-H3-RefPacks.git",
                "description": "Optional: Role-aware <Character>/<Outfit>/<Style> prompting & RefPack conditioning for your existing MiniMax H3 models" if is_en else "Optional: Rollenbasiertes <Character>/<Outfit>/<Style>-Prompting & RefPack-Conditioning für vorhandene MiniMax-H3-Modelle",
                "check_node": "BExplainsRefPackToH3",
                "required": False,
            },
            {
                "id": "comfyui_obvpm",
                "folder": "comfyui-obvpm",
                "folder_aliases": ["comfyui-obvpm", "ComfyUI-obvpm"],
                "title": "OBVPM Base (Required for OBVPM Timeline)",
                "repo_url": "https://github.com/chanon/comfyui-obvpm.git",
                "description": "Base pack (gates, bundles, presets) required by comfyui-obvpm-timeline compat.require() (no extra pip installs)" if is_en else "Basis-Pack (Gates, Bundles, Presets), wird von comfyui-obvpm-timeline über compat.require() benötigt (keine extra pip-Installs)",
                "check_node": "ImageOptionalGate (obvpm)",
                "required": False,
            },
            {
                "id": "comfyui_obvpm_timeline",
                "folder": "comfyui-obvpm-timeline",
                "folder_aliases": ["comfyui-obvpm-timeline", "ComfyUI-obvpm-timeline"],
                "title": "OBVPM H3 Timeline (Optional • Seamless Chains)",
                "repo_url": "https://github.com/chanon/comfyui-obvpm-timeline.git",
                "description": "Optional: Seamless MiniMax H3 scene chains via .mctx latent sidecars (requires comfyui-obvpm)" if is_en else "Optional: Nahtlose MiniMax-H3-Szenenketten via .mctx-Latent-Sidecars (benötigt comfyui-obvpm)",
                "check_node": "H3Timeline",
                "required": False,
            },
            {
                "id": "comfyui_minimax_h3_continuation",
                "folder": "ComfyUI-Minimax-H3-Continuation",
                "folder_aliases": ["ComfyUI-Minimax-H3-Continuation", "comfyui-minimax-h3-continuation"],
                "title": "MiniMax H3 Continuation (MIT • Seamless AV Latent Tail Guide)",
                "repo_url": "https://github.com/ttulttul/ComfyUI-Minimax-H3-Continuation.git",
                "description": "Optional (MIT License): Rolling-overlap AV latent tail continuation for H3 Scene Manager without VAE round-trip" if is_en else "Optional (MIT-Lizenz): Nahtlose AV-Latent-Tail-Continuation für den H3 Scene Manager ohne VAE-Roundtrip",
                "check_node": "MiniMaxH3LatentTailGuide",
                "required": False,
            },
            {
                "id": "minimax_h3_latent_upscaler",
                "folder": "Comfyui_Minimax_h3_latent_Upscaler",
                "folder_aliases": ["Comfyui_Minimax_h3_latent_Upscaler", "comfyui_minimax_h3_latent_upscaler"],
                "title": "MiniMax H3 3D Latent Upscaler (Original, Optional)",
                "repo_url": "https://github.com/LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler.git",
                "description": "Optional: Original 3D latent upscaler for MiniMax H3 (do not use the -Plus fork)" if is_en else "Optional: Original 3D-Latent-Upscaler für MiniMax H3 (nicht den -Plus-Fork nutzen)",
                "check_node": "MinimaxH3LatentUpscaler3D",
                "required": False,
            },
            {
                "id": "h3_causal_upsampler",
                "folder": "H3-Causal-Upsampler",
                "folder_aliases": ["H3-Causal-Upsampler", "h3-causal-upsampler"],
                "title": "H3 Causal Upsampler (HQ Pass 2 • Optional)",
                "repo_url": "https://github.com/WillWu111/H3-Causal-Upsampler.git",
                "description": "Optional: Causal streaming latent upscaler for HQ MiniMax H3 Pass 2 (used in VRGDG workflows; requires yunfengWu/H3_Causal_Upsampler weights in models/latent_upscale_models/H3-Causal-Upsampler/)" if is_en else "Optional: Kausaler, streamfähiger Latent-Upscaler für HQ MiniMax H3 Pass 2 (aus VRGDG-Workflows; benötigt yunfengWu/H3_Causal_Upsampler-Gewichte in models/latent_upscale_models/H3-Causal-Upsampler/)",
                "check_node": "H3CausalUpsampler",
                "required": False,
            },
            {
                "id": "recavsr",
                "folder": "ComfyUI-ReCaVSR",
                "folder_aliases": ["ComfyUI-ReCaVSR", "comfyui-recavsr"],
                "title": "ReCaVSR (1-Step Streaming Video Upscaler • Optional)",
                "repo_url": "https://github.com/PedroMarinhoDev/ComfyUI-ReCaVSR.git",
                "description": "Optional: 1-step streaming video super-resolution with KV cache & FlashDecoder (models in models/recavsr/)" if is_en else "Optional: 1-Step-Streaming-Video-Upscaler mit KV-Cache & FlashDecoder (Modelle in models/recavsr/)",
                "check_node": "ReCaVSRUpscale",
                "required": False,
            },
            {
                "id": "minimax_h3_temporal_latent_upscaler",
                "folder": "Minimax-H3-Temporal-Latent-Upscaler",
                "folder_aliases": ["Minimax-H3-Temporal-Latent-Upscaler", "minimax-h3-temporal-latent-upscaler"],
                "title": "MiniMax H3 Temporal Upscaler v2 (De-Smear / De-Ghost, Optional)",
                "repo_url": "https://github.com/HyRo34/Minimax-H3-Temporal-Latent-Upscaler.git",
                "description": "Optional: Latent-space temporal upscaler v2 for reducing motion blur & ghosting on fast motion" if is_en else "Optional: Temporaler Latent-Upscaler v2 gegen Motion Blur & Ghosting bei schnellen Bewegungen",
                "check_node": "MiniMaxH3TemporalUpscaler",
                "required": False,
            },
            {
                "id": "comfyui_melbandroformer",
                "folder": "ComfyUI-MelBandRoFormer",
                "folder_aliases": ["ComfyUI-MelBandRoFormer", "comfyui-melbandroformer"],
                "title": "ComfyUI-MelBandRoFormer (Vocal-Isolation • Optional)",
                "repo_url": "https://github.com/kijai/ComfyUI-MelBandRoFormer.git",
                "description": "Optional: Isolates clean vocals from music tracks for sharper MiniMax H3 lipsync (requires MelBandRoformer_fp16.safetensors in models/diffusion_models/)" if is_en else "Optional: Isoliert saubere Vocals aus Musik-Tracks für präziseres MiniMax-H3-Lipsync (benötigt MelBandRoformer_fp16.safetensors in models/diffusion_models/)",
                "check_node": "MelBandRoFormerModelLoader",
                "required": False,
            },
            {
                "id": "minimax_h3_turbo",
                "folder": "ComfyUI-MiniMax-H3-Turbo",
                "folder_aliases": ["ComfyUI-MiniMax-H3-Turbo", "comfyui-minimax-h3-turbo"],
                "title": "MiniMax H3 Turbo Loader (Larryvrh, Optional)",
                "repo_url": "https://github.com/Larryvrh/ComfyUI-MiniMax-H3-Turbo.git",
                "description": "Optional: Turbo LoRA loader with low_vram switch for Larryvrh H3 turbo LoRAs" if is_en else "Optional: Turbo-LoRA-Loader mit low_vram-Schalter für Larryvrh H3-Turbo-LoRAs",
                "check_node": "MiniMaxH3TurboLoRA",
                "required": False,
            },
            {
                "id": "minimax_h3_pdd_acc",
                "folder": "ComfyUI-MiniMax-H3-PDD-Acc",
                "folder_aliases": ["ComfyUI-MiniMax-H3-PDD-Acc", "comfyui-minimax-h3-pdd-acc"],
                "title": "MiniMax H3 PDD-Acc 8-Step Loader (Optional)",
                "repo_url": "https://github.com/Jalen-Brunson/ComfyUI-MiniMax-H3-PDD-Acc.git",
                "description": "Optional: Native loader for official Alibaba-PAI MiniMax-H3 8-step PDD-Acc LoRAs (FL2VA & Ref2VA incl. head bank; models/pdd_acc/)" if is_en else "Optional: Nativer Loader für offizielle Alibaba-PAI MiniMax-H3 8-Step PDD-Acc LoRAs (FL2VA & Ref2VA inkl. Head-Bank; models/pdd_acc/)",
                "check_node": "MiniMaxH3PDDAccApply",
                "required": False,
            },
        ]

        cn_path = self.get_custom_nodes_path(configured_comfy_dir)
        installed_folders = []
        if cn_path and os.path.isdir(cn_path):
            try:
                installed_folders = [f.lower() for f in os.listdir(cn_path)]
            except Exception:
                pass

        results = []
        for ext in extensions:
            chk = ext.get("check_node")
            is_node_ok = self.check_node_exists(chk) if chk else False
            aliases = [a.lower() for a in ext.get("folder_aliases", [ext["folder"]])]
            folder_present = any(a in installed_folders for a in aliases) if installed_folders else False

            # If a specific check_node is defined:
            # - installed is True ONLY if the node is actually loaded in ComfyUI
            # - needs_restart is True if the files exist on disk, but ComfyUI hasn't loaded the node yet
            if chk:
                is_installed = is_node_ok
                needs_restart = folder_present and not is_node_ok
            else:
                is_installed = folder_present
                needs_restart = False

            results.append({
                **ext,
                "installed": is_installed,
                "node_active": is_node_ok,
                "folder_present": folder_present,
                "needs_restart": needs_restart,
                "custom_nodes_dir": cn_path,
            })

        return results

    def install_extension(self, repo_url: str, folder_name: str, configured_comfy_dir: str = "") -> Tuple[bool, str]:
        """Installs a custom node repository into ComfyUI's custom_nodes folder.
        Uses git clone if git is available, otherwise falls back to pure-Python GitHub ZIP download.
        """
        raw_url = str(repo_url or "").strip()
        if (
            not raw_url
            or raw_url.startswith("-")
            or any(ch in raw_url for ch in ("\r", "\n", "\x00"))
            or any(ch.isspace() for ch in raw_url)
        ):
            return False, "Ungültige Repository-URL."
        parsed_repo = urllib.parse.urlparse(raw_url)
        if parsed_repo.scheme not in ("https", "http") or not parsed_repo.netloc:
            return False, "Repository-URL muss mit https:// oder http:// beginnen."

        allowed_repos = {
            ext["repo_url"].rstrip("/").removesuffix(".git").lower()
            for ext in self.list_essential_extensions(configured_comfy_dir)
            if ext.get("repo_url")
        }
        norm_repo = raw_url.rstrip("/").removesuffix(".git").lower()
        if norm_repo not in allowed_repos:
            return False, "Repository-URL ist nicht in der erlaubten Erweiterungsliste enthalten."

        safe_folder = os.path.basename(str(folder_name or "").strip().rstrip("/\\"))
        if not safe_folder or safe_folder in (".", "..") or any(sep in safe_folder for sep in ("/", "\\", "\x00")):
            return False, "Ungültiger Zielordnername."

        cn_path = self.get_custom_nodes_path(configured_comfy_dir)
        if not cn_path or not os.path.isdir(cn_path):
            return False, "ComfyUI custom_nodes Verzeichnis konnte nicht lokalisiert werden. Bitte ComfyUI-Pfad in den Einstellungen prüfen."

        cn_real = os.path.realpath(os.path.abspath(cn_path))
        target_dir = os.path.realpath(os.path.join(cn_real, safe_folder))
        if os.path.commonpath([cn_real, target_dir]) != cn_real or target_dir == cn_real:
            return False, "Ungültiger Zielordner (außerhalb von custom_nodes)."

        if os.path.isdir(target_dir):
            try:
                # If target directory already has python files, consider it installed
                files = os.listdir(target_dir)
                if any(f.endswith(".py") for f in files):
                    return True, f"Erweiterung '{safe_folder}' ist bereits im custom_nodes Ordner vorhanden."
            except Exception:
                pass

        # 1. Try git clone first if git binary is present in system PATH
        git_exe = shutil.which("git")
        if git_exe:
            no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            try:
                cmd = [git_exe, "clone", "--depth", "1", "--", raw_url, target_dir]
                proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120, creationflags=no_win)
                if proc.returncode == 0 and os.path.isdir(target_dir):
                    self._auto_install_requirements(target_dir, cn_path)
                    return True, f"'{safe_folder}' erfolgreich installiert! Bitte ComfyUI neu starten."
            except Exception as ex:
                print(f"[Extensions] Git clone fehlgeschlagen ({ex}), versuche automatischen ZIP-Download...")

        # 2. Fallback: Pure-Python GitHub ZIP download & extraction (0 external tools required)
        try:
            clean_url = raw_url.rstrip("/")
            if clean_url.endswith(".git"):
                clean_url = clean_url[:-4]

            zip_candidates = [
                f"{clean_url}/archive/refs/heads/main.zip",
                f"{clean_url}/archive/refs/heads/master.zip",
            ]

            zip_bytes = None
            last_err = None
            for z_url in zip_candidates:
                try:
                    req = urllib.request.Request(z_url, headers={"User-Agent": "tA-VideoMaker-Installer"})
                    with urllib.request.urlopen(req, timeout=60) as resp:
                        if resp.status == 200:
                            zip_bytes = resp.read()
                            break
                except Exception as ex:
                    last_err = ex
                    continue

            if not zip_bytes:
                return False, f"Download fehlgeschlagen: Kein Git vorhanden und ZIP konnte nicht geladen werden ({last_err})"

            with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
                names = zf.namelist()
                top_dir = names[0].split("/")[0] if names else ""
                max_members = 20000
                max_uncompressed = 512 * 1024 * 1024  # 512 MB safety cap
                total_uncompressed = 0
                infolist = zf.infolist()
                if len(infolist) > max_members:
                    raise ValueError("ZIP-Archiv enthält zu viele Einträge.")

                os.makedirs(target_dir, exist_ok=True)
                for member in infolist:
                    m_path = member.filename
                    if top_dir and m_path.startswith(f"{top_dir}/"):
                        rel_path = m_path[len(top_dir) + 1:]
                    else:
                        rel_path = m_path
                    if not rel_path:
                        continue

                    dest_file = os.path.realpath(os.path.join(target_dir, os.path.normpath(rel_path)))
                    if os.path.commonpath([target_dir, dest_file]) != target_dir:
                        raise ValueError(f"Unsicherer ZIP-Eintrag: {m_path}")
                    if member.is_dir():
                        os.makedirs(dest_file, exist_ok=True)
                    else:
                        total_uncompressed += max(0, int(member.file_size))
                        if total_uncompressed > max_uncompressed:
                            raise ValueError("ZIP-Archiv überschreitet das maximale Entpack-Limit.")
                        os.makedirs(os.path.dirname(dest_file), exist_ok=True)
                        with zf.open(member) as source, open(dest_file, "wb") as target:
                            target.write(source.read())

            self._auto_install_requirements(target_dir, cn_path)
            return True, f"'{safe_folder}' erfolgreich per Direkt-Download installiert! Bitte ComfyUI neu starten."
        except Exception as ex:
            return False, f"Fehler bei Installation: {ex}"

    def _auto_install_requirements(self, target_dir: str, cn_path: str) -> None:
        """Installs requirements.txt if ComfyUI embedded python environment is detected."""
        try:
            req_file = os.path.join(target_dir, "requirements.txt")
            if not os.path.isfile(req_file):
                return
            p_nodes = os.path.abspath(cn_path)
            embed_py = None
            for cand_root in [
                os.path.dirname(p_nodes),
                os.path.dirname(os.path.dirname(p_nodes)),
                os.path.join(os.path.dirname(p_nodes), "python_embeded"),
                os.path.join(os.path.dirname(os.path.dirname(p_nodes)), "python_embeded"),
            ]:
                cand_exe = os.path.join(cand_root, "python.exe") if os.path.basename(cand_root).lower() == "python_embeded" else os.path.join(cand_root, "python_embeded", "python.exe")
                if os.path.isfile(cand_exe):
                    embed_py = cand_exe
                    break
            if embed_py and os.path.isfile(embed_py):
                no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                subprocess.run(
                    [embed_py, "-m", "pip", "install", "-r", req_file],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=90,
                    creationflags=no_win,
                )
        except Exception:
            pass

    def install_extension_git(self, repo_url: str, folder_name: str, configured_comfy_dir: str = "") -> Tuple[bool, str]:
        """Backward compatible alias pointing to robust install_extension."""
        return self.install_extension(repo_url, folder_name, configured_comfy_dir)

    def restart_comfyui(self) -> Tuple[bool, str]:
        """Attempts to reboot ComfyUI (via ComfyUI-Manager API) and waits until it is responsive again."""
        import http.client

        try:
            rebooted = False
            for ep in ("/api/manager/reboot", "/manager/reboot", "/manager/restart"):
                for method in ("POST", "GET"):
                    try:
                        req = urllib.request.Request(
                            f"{self.base_url}{ep}",
                            data=(b"{}" if method == "POST" else None),
                            headers={"Content-Type": "application/json"} if method == "POST" else {},
                            method=method,
                        )
                        with urllib.request.urlopen(req, timeout=5) as resp:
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
                if rebooted:
                    break

            if not rebooted:
                return False, "ComfyUI Neustart-Schnittstelle nicht erreichbar. Bitte ComfyUI manuell neu starten."

            time.sleep(3)
            for _ in range(120):
                time.sleep(1)
                if self.is_alive():
                    time.sleep(1.5)
                    return True, "ComfyUI wurde erfolgreich neu gestartet!"

            return False, "Zeitüberschreitung beim Warten auf ComfyUI-Neustart (läuft im Terminal ggf. noch)."
        except Exception as ex:
            return False, f"Fehler beim Neustart von ComfyUI: {ex}"

    def ensure_director_node(self, configured_comfy_dir: str = "") -> Tuple[bool, str, bool]:
        """Ensures ComfyUI-MiniMaxH3-Director is installed and active in ComfyUI.
        Returns: (is_ready: bool, message: str, needs_manual_restart: bool)
        """
        if self.check_minimax_director_node():
            return True, "MiniMax H3 Director ist einsatzbereit.", False

        print("[AutoFix] MiniMax H3 Director fehlt in ComfyUI. Starte automatische Installation...")
        ok_install, install_msg = self.install_extension(
            repo_url="https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director.git",
            folder_name="ComfyUI-MiniMaxH3-Director",
            configured_comfy_dir=configured_comfy_dir,
        )
        if not ok_install:
            return False, f"Automatische Installation fehlgeschlagen: {install_msg}", False

        # Attempt automatic restart via ComfyUI Manager API
        print("[AutoFix] Installation im custom_nodes Ordner abgeschlossen. Versuche automatischen ComfyUI-Neustart...")
        ok_restart, restart_msg = self.restart_comfyui()
        if ok_restart and self.check_minimax_director_node():
            return True, "MiniMax H3 Director wurde automatisch installiert und erfolgreich aktiviert!", False

        return (
            False,
            "Erweiterung 'ComfyUI-MiniMaxH3-Director' wurde erfolgreich installiert. "
            "Bitte starte ComfyUI kurz neu (Fenster schließen und erneut starten), damit die Nodes aktiv werden.",
            True
        )

    def check_minimax_director_node(self) -> bool:
        """Verifies if ComfyUI-MiniMaxH3-Director (NGContextConnector / NGH3Director) is installed."""
        try:
            if self.check_node_exists("NGContextConnector"):
                return True
            if self.check_node_exists("NGH3Director"):
                return True
            return self.check_node_exists("MiniMaxH3DirectorCS")
        except Exception:
            return False

    def get_folder_paths(self) -> dict:
        try:
            return self._request("/internal/folder_paths", timeout=5)
        except Exception:
            return {}

    def queue_prompt(self, prompt: dict) -> str:
        res = self._request("/api/prompt", {"prompt": prompt, "client_id": self.client_id}, timeout=30)
        node_errors = res.get("node_errors")
        if isinstance(node_errors, dict) and len(node_errors) > 0:
            self.interrupt()
            err_parts = []
            for nid, ninfo in node_errors.items():
                ctype = ninfo.get("class_type", f"Node {nid}") if isinstance(ninfo, dict) else f"Node {nid}"
                errs = ninfo.get("errors", []) if isinstance(ninfo, dict) else []
                details = "; ".join(
                    f"{e.get('message', '')} ({e.get('details', '')})" for e in errs if isinstance(e, dict)
                ) or str(ninfo)
                err_parts.append(f"{ctype} [{nid}]: {details}")
            raise ComfyError("ComfyUI Node-Validierungsfehler: " + " | ".join(err_parts))
        if "prompt_id" not in res:
            raise ComfyError(f"Unerwartete Antwort von ComfyUI: {res}")
        return res["prompt_id"]

    def interrupt(self) -> None:
        try:
            self._request("/api/interrupt", data={}, timeout=5)
        except Exception:
            pass
        try:
            self._request("/api/queue", data={"clear": True}, timeout=5)
        except Exception:
            pass

    def clear_cache(self) -> None:
        """Triggers torch empty cache if supported endpoint exists."""
        try:
            self._request("/api/free", data={"unload_models": False, "free_memory": True}, timeout=5)
        except Exception:
            pass

    def upload_image(self, file_path: str, overwrite: bool = True) -> str:
        """Uploads an image file to ComfyUI /upload/image endpoint and returns the image filename."""
        if not os.path.isfile(file_path):
            raise ComfyError(f"Bilddatei nicht gefunden: {file_path}")

        boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
        filename = os.path.basename(file_path)

        with open(file_path, "rb") as f:
            file_data = f.read()

        parts = []
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\n{'true' if overwrite else 'false'}\r\n".encode("utf-8")
        )

        content_type = "image/png"
        if filename.lower().endswith((".jpg", ".jpeg")):
            content_type = "image/jpeg"
        elif filename.lower().endswith(".webp"):
            content_type = "image/webp"

        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{filename}\"\r\nContent-Type: {content_type}\r\n\r\n".encode("utf-8")
        )
        parts.append(file_data)
        parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))

        payload = b"".join(parts)
        req = urllib.request.Request(
            f"{self.base_url}/api/upload/image",
            data=payload,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Content-Length": str(len(payload)),
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("name", filename)
        except Exception as ex:
            raise ComfyError(f"Upload nach ComfyUI fehlgeschlagen: {ex}") from ex

    def upload_audio(self, file_path: str, overwrite: bool = True) -> str:
        """Uploads an audio file (.mp3, .wav, .flac, .ogg, .m4a) to ComfyUI's input folder via /upload/image."""
        if not os.path.isfile(file_path):
            raise ComfyError(f"Audiodatei nicht gefunden: {file_path}")

        boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
        filename = os.path.basename(file_path)

        with open(file_path, "rb") as f:
            file_data = f.read()

        parts = []
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\n{'true' if overwrite else 'false'}\r\n".encode("utf-8")
        )

        ext = os.path.splitext(filename)[1].lower()
        mime_map = {
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".flac": "audio/flac",
            ".ogg": "audio/ogg",
            ".m4a": "audio/mp4",
        }
        content_type = mime_map.get(ext, "application/octet-stream")

        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{filename}\"\r\nContent-Type: {content_type}\r\n\r\n".encode("utf-8")
        )
        parts.append(file_data)
        parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))

        payload = b"".join(parts)
        req = urllib.request.Request(
            f"{self.base_url}/api/upload/image",
            data=payload,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Content-Length": str(len(payload)),
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("name", filename)
        except Exception as ex:
            raise ComfyError(f"Audio-Upload nach ComfyUI fehlgeschlagen: {ex}") from ex

    def get_history(self, prompt_id: str, timeout: float = 30) -> dict:
        """Fetches status and outputs of a queued prompt."""
        return self._request(f"/api/history/{prompt_id}", timeout=timeout)

    def extract_outputs_from_history(self, prompt_entry: dict) -> List[dict]:
        """Extracts list of video/image artifacts from a single prompt's history object."""
        outputs = prompt_entry.get("outputs", {})
        result_files = []
        seen = set()
        audio_exts = (".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac")

        def _add_candidate(item_dict: dict, nid: str = ""):
            fn = str(item_dict.get("filename", "")).strip()
            if not fn or fn.lower().endswith(audio_exts):
                return
            ftype = str(item_dict.get("type", "output") or "output")
            if ftype == "input":
                return
            sub = str(item_dict.get("subfolder", "") or "")
            sig = (fn, sub, ftype)
            if sig not in seen:
                seen.add(sig)
                result_files.append({
                    **item_dict,
                    "filename": fn,
                    "subfolder": sub,
                    "type": ftype,
                    "_node_id": str(nid),
                })

        for node_id, out_data in outputs.items():
            if not isinstance(out_data, dict):
                continue
            for key, val in out_data.items():
                if key == "audio":
                    continue
                if isinstance(val, list):
                    for item in val:
                        if isinstance(item, dict) and "filename" in item:
                            _add_candidate(item, str(node_id))
                        elif isinstance(item, str) and "filename=" in item:
                            try:
                                qs = urllib.parse.parse_qs(urllib.parse.urlsplit(item).query)
                                fn_list = qs.get("filename", [])
                                if fn_list:
                                    _add_candidate(
                                        {
                                            "filename": fn_list[0],
                                            "subfolder": (qs.get("subfolder") or [""])[0],
                                            "type": (qs.get("type") or ["output"])[0],
                                        },
                                        str(node_id),
                                    )
                            except Exception:
                                pass

        # Prioritize node 208 / non-temp video files (.mp4, .webm, .mkv, .mov) first
        def _priority(item: dict) -> Tuple[int, int, int]:
            fn = str(item.get("filename", "")).lower()
            is_video = 0 if fn.endswith((".mp4", ".webm", ".mkv", ".mov")) else 1
            is_temp = 1 if item.get("type") == "temp" else 0
            is_final_node = 0 if item.get("_node_id") == "208" else 1
            return (is_temp, is_video, is_final_node)

        result_files.sort(key=_priority)
        return result_files

    def get_output_files(self, prompt_id: str) -> List[dict]:
        """Returns list of video or image output files produced by prompt_id."""
        try:
            hist = self.get_history(prompt_id)
            if prompt_id not in hist:
                return []
            return self.extract_outputs_from_history(hist[prompt_id])
        except Exception:
            return []

    def download_file(self, filename: str, subfolder: str = "", folder_type: str = "output", dest_path: str = "") -> str:
        """Downloads an output artifact from ComfyUI /view endpoint."""
        params = urllib.parse.urlencode({"filename": filename, "subfolder": subfolder, "type": folder_type})
        url = f"{self.base_url}/api/view?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "tA-VideoMaker"})
        max_bytes = 2 * (1024 ** 3)  # 2 GB safety cap
        copied = 0
        with urllib.request.urlopen(req, timeout=120) as resp, open(dest_path, "wb") as out_f:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                copied += len(chunk)
                if copied > max_bytes:
                    raise ValueError("ComfyUI output file exceeds 2 GB safety limit")
                out_f.write(chunk)
        return dest_path

    def _start_ws_progress_listener(self, prompt_id: str, ws_state: dict, ws_stop: threading.Event) -> None:
        """Listens to ComfyUI WebSocket events for live step-by-step progress."""
        if _ws_connect is None:
            return
        ws_base = self.base_url.replace("https://", "wss://").replace("http://", "ws://").rstrip("/")
        ws_url = f"{ws_base}/ws?clientId={self.client_id}"

        def _worker():
            try:
                with _ws_connect(ws_url, open_timeout=5, close_timeout=2, ping_interval=30, ping_timeout=60) as ws:
                    ws_state["connected"] = True
                    while not ws_stop.is_set():
                        try:
                            raw = ws.recv(timeout=0.5)
                        except TimeoutError:
                            continue
                        except Exception:
                            break
                        if not isinstance(raw, str):
                            continue
                        try:
                            pkt = json.loads(raw)
                        except Exception:
                            continue
                        ev_type = pkt.get("type")
                        data = pkt.get("data") or {}
                        ev_pid = data.get("prompt_id")
                        if ev_pid and ev_pid != prompt_id:
                            continue

                        if ev_type == "execution_start":
                            ws_state["has_progress"] = True
                            ws_state["pct"] = max(ws_state["pct"], 12)
                            ws_state["msg"] = "ComfyUI startet Workflow..."
                        elif ev_type == "executing":
                            node = data.get("node")
                            if node is None and ev_pid == prompt_id:
                                ws_state["done"] = True
                                ws_state["pct"] = max(ws_state["pct"], 94)
                                ws_state["msg"] = "Video wird gespeichert..."
                                break
                            elif node is not None and not ws_state["sampling_started"]:
                                ws_state["has_progress"] = True
                                ws_state["pct"] = max(ws_state["pct"], 14)
                                ws_state["msg"] = f"ComfyUI lädt Modell / Node {node}..."
                        elif ev_type == "progress":
                            val = int(data.get("value") or 0)
                            mx = int(data.get("max") or 0)
                            if mx > 0:
                                ws_state["sampling_started"] = True
                                ws_state["has_progress"] = True
                                step_pct = int((val / mx) * 100)
                                ws_state["pct"] = min(92, 15 + int((val / mx) * 77))
                                ws_state["msg"] = f"Sampling Step {val}/{mx} ({step_pct}%)"
                        elif ev_type == "progress_state":
                            nodes = data.get("nodes") or {}
                            for n_info in nodes.values():
                                if isinstance(n_info, dict) and n_info.get("state") == "running":
                                    val = int(n_info.get("value") or 0)
                                    mx = int(n_info.get("max") or 0)
                                    if mx > 0:
                                        ws_state["sampling_started"] = True
                                        ws_state["has_progress"] = True
                                        step_pct = int((val / mx) * 100)
                                        ws_state["pct"] = min(92, 15 + int((val / mx) * 77))
                                        ws_state["msg"] = f"Sampling Step {val}/{mx} ({step_pct}%)"
                                        break
                        elif ev_type == "execution_error" and ev_pid == prompt_id:
                            ws_state["error"] = format_comfy_execution_error([["execution_error", data]])
                            break
            except Exception:
                pass

        t = threading.Thread(target=_worker, daemon=True)
        t.start()

    def wait_for_completion(
        self,
        prompt_id: str,
        timeout: float = 1200,
        poll_interval: float = 2.0,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> List[dict]:
        """Waits for ComfyUI prompt completion via live WebSocket progress + /history polling fallback."""
        start_time = time.time()
        last_step_key = None
        consecutive_net_errors = 0

        ws_state = {
            "connected": False,
            "has_progress": False,
            "sampling_started": False,
            "pct": 10,
            "msg": "ComfyUI startet...",
            "done": False,
            "error": None,
        }
        ws_stop = threading.Event()
        self._start_ws_progress_listener(prompt_id, ws_state, ws_stop)

        try:
            while time.time() - start_time < timeout:
                if cancel_check and cancel_check():
                    self.interrupt()
                    raise ComfyError("Generierung wurde vom Benutzer abgebrochen.")

                if ws_state.get("error"):
                    raise ComfyError(ws_state["error"])

                elapsed = int(time.time() - start_time)
                try:
                    hist = self.get_history(prompt_id, timeout=25)
                    consecutive_net_errors = 0
                except (ComfyError, urllib.error.URLError, socket.timeout, ConnectionError, OSError) as net_err:
                    consecutive_net_errors += 1
                    if consecutive_net_errors > 35:
                        raise ComfyError(f"Verbindung zu ComfyUI nach {consecutive_net_errors} Versuchen abgebrochen: {net_err}") from net_err

                    pct = ws_state["pct"] if ws_state["has_progress"] else min(92, max(10, int((elapsed / max(45, timeout * 0.35)) * 90)))
                    msg = f"{ws_state['msg']} ({elapsed}s)" if ws_state["has_progress"] else f"ComfyUI lädt Modell in VRAM... ({elapsed}s)"
                    step_key = (pct, msg)
                    if step_key != last_step_key:
                        last_step_key = step_key
                        if progress_callback:
                            progress_callback(pct, msg)
                    time.sleep(0.6 if ws_state["connected"] else poll_interval)
                    continue

                if prompt_id in hist:
                    prompt_data = hist[prompt_id]
                    status = prompt_data.get("status", {})
                    if status.get("status_str") == "error":
                        msgs = status.get("messages", [])
                        raise ComfyError(format_comfy_execution_error(msgs))

                    outputs = self.extract_outputs_from_history(prompt_data)
                    if outputs:
                        return outputs

                    if status.get("completed", False):
                        return outputs

                if ws_state["has_progress"]:
                    pct = ws_state["pct"]
                    msg = ws_state["msg"]
                else:
                    pct = min(92, max(10, int((elapsed / max(45, timeout * 0.4)) * 90)))
                    msg = f"ComfyUI generiert Frames... ({elapsed}s)"

                step_key = (pct, msg)
                if step_key != last_step_key:
                    last_step_key = step_key
                    if progress_callback:
                        progress_callback(pct, msg)

                time.sleep(0.5 if (ws_state["connected"] or ws_state["done"]) else poll_interval)

            raise ComfyError(f"Zeitüberschreitung ({int(timeout)}s) beim Warten auf ComfyUI Video-Generierung.")
        finally:
            ws_stop.set()

    def _get_all_model_search_roots(self, configured_comfy_dir: str = "") -> List[str]:
        """Resolves all candidate physical root directories containing models (models/ or ComfyUI/models)."""
        roots: List[str] = []

        def _add_if_dir(p: Optional[str]):
            if p and os.path.isdir(p):
                norm = os.path.abspath(p)
                if norm not in roots:
                    roots.append(norm)

        # 1. Configured directory from Settings
        if configured_comfy_dir and os.path.isdir(configured_comfy_dir):
            if os.path.basename(configured_comfy_dir.rstrip("/\\")).lower() == "models":
                _add_if_dir(configured_comfy_dir)
            else:
                _add_if_dir(os.path.join(configured_comfy_dir, "models"))
                _add_if_dir(os.path.join(configured_comfy_dir, "ComfyUI", "models"))
                _add_if_dir(configured_comfy_dir)

        # 2. Derive from ComfyUI Base Directory
        base_dir = self.get_comfy_base_dir(configured_comfy_dir)
        if base_dir and os.path.isdir(base_dir):
            _add_if_dir(os.path.join(base_dir, "models"))
            _add_if_dir(os.path.join(base_dir, "ComfyUI", "models"))
            # Check parent directory (common in portable / easy-install setups)
            parent = os.path.dirname(base_dir)
            if parent and os.path.isdir(parent):
                _add_if_dir(os.path.join(parent, "models"))
                parent_parent = os.path.dirname(parent)
                if parent_parent and os.path.isdir(parent_parent):
                    _add_if_dir(os.path.join(parent_parent, "models"))

            # Check extra_model_paths.yaml (supports Windows paths, WSL paths, and per-category subkeys)
            try:
                from modules.video_models import _wsl_to_win_path as _yaml_wsl_to_win
            except Exception:
                _yaml_wsl_to_win = lambda p: p

            yaml_cat_keys = {
                "diffusion_models",
                "unet",
                "text_encoders",
                "clip",
                "vae",
                "loras",
                "lora",
                "audio_encoders",
                "checkpoints",
            }
            for yaml_cand in [
                os.path.join(base_dir, "extra_model_paths.yaml"),
                os.path.join(base_dir, "extra_model_paths.yaml.example"),
                os.path.join(parent, "extra_model_paths.yaml") if parent else "",
            ]:
                if yaml_cand and os.path.isfile(yaml_cand):
                    try:
                        current_base = ""
                        with open(yaml_cand, "r", encoding="utf-8", errors="ignore") as yf:
                            for raw_line in yf:
                                stripped = raw_line.strip()
                                if not stripped or stripped.startswith("#"):
                                    continue
                                indent = len(raw_line) - len(raw_line.lstrip(" \t"))
                                if indent == 0 and stripped.endswith(":"):
                                    current_base = ""
                                    continue
                                if ":" not in stripped:
                                    continue
                                key_raw, val_raw = stripped.split(":", 1)
                                key_low = key_raw.strip().lower()
                                p_val = val_raw.strip().strip("'\"")
                                if not p_val or p_val == "|":
                                    continue
                                if key_low == "base_path":
                                    resolved_bp = _yaml_wsl_to_win(p_val) if p_val.startswith("/") else p_val
                                    current_base = resolved_bp
                                    if resolved_bp and os.path.isdir(resolved_bp):
                                        _add_if_dir(resolved_bp)
                                        _add_if_dir(os.path.join(resolved_bp, "models"))
                                elif key_low in yaml_cat_keys:
                                    resolved_p = (
                                        _yaml_wsl_to_win(p_val)
                                        if p_val.startswith("/")
                                        else (
                                            os.path.normpath(os.path.join(current_base, p_val))
                                            if (current_base and not os.path.isabs(p_val))
                                            else p_val
                                        )
                                    )
                                    if resolved_p and os.path.isdir(resolved_p):
                                        _add_if_dir(resolved_p)
                                        _add_if_dir(os.path.dirname(resolved_p))
                    except Exception:
                        pass

        # 3. Environment Variables
        for env_key in ("COMFYUI_PATH", "COMFY_HOME"):
            if os.environ.get(env_key) and os.path.isdir(os.environ[env_key]):
                _add_if_dir(os.path.join(os.environ[env_key], "models"))

        # 4. Local App models fallback
        if getattr(sys, "frozen", False):
            app_root = os.path.dirname(os.path.abspath(sys.executable))
        else:
            app_root = os.path.dirname(os.path.abspath(__file__))
        _add_if_dir(os.path.abspath(os.path.join(app_root, "models")))

        return roots

    def _scan_disk_models_for_category(self, category: str) -> List[str]:
        """Scans disk folders for model files in subfolders, returning relative paths matching ComfyUI combo names."""
        category_dir_map = {
            "unets": ["diffusion_models", "unet"],
            "clips": ["text_encoders", "clip"],
            "vaes": ["vae"],
            "loras": ["loras", "lora"],
            "audio_encoders": ["audio_encoders"],
        }
        subdirs = category_dir_map.get(category, [category])
        valid_exts = {".safetensors", ".ckpt", ".pt", ".bin", ".gguf"}
        discovered: List[str] = []
        seen_keys: set = set()

        roots = self._get_all_model_search_roots()
        for r in roots:
            for sdir in subdirs:
                cat_root = os.path.join(r, sdir)
                if not os.path.isdir(cat_root):
                    continue
                try:
                    for root_w, dirs_w, files_w in os.walk(cat_root):
                        rel_depth = os.path.relpath(root_w, cat_root).count(os.sep)
                        if rel_depth > 4:
                            dirs_w[:] = []
                            continue
                        for fname in files_w:
                            ext = os.path.splitext(fname)[1].lower()
                            if ext in valid_exts:
                                full_p = os.path.join(root_w, fname)
                                try:
                                    if os.path.getsize(full_p) < 1024 * 1024:
                                        continue
                                except Exception:
                                    pass
                                rel_p = os.path.relpath(full_p, cat_root).replace("/", "\\")
                                key = rel_p.lower()
                                if key not in seen_keys:
                                    seen_keys.add(key)
                                    discovered.append(rel_p)
                except Exception:
                    pass
        return discovered

    def get_available_models(self) -> dict:
        """Queries ComfyUI for currently recognized unet, clip, vae, lora, and audio_encoder filenames,
        with automatic disk scan fallback for arbitrary user-defined subfolder structures."""
        res = {"unets": [], "clips": [], "vaes": [], "loras": [], "audio_encoders": []}
        try:
            u_info = self._request("/api/object_info/UNETLoader", timeout=8)
            spec = u_info.get("UNETLoader", {}).get("input", {}).get("required", {}).get("unet_name")
            res["unets"] = _extract_combo_options(spec) or []
            if not res["unets"]:
                d_info = self._request("/api/object_info/DiffusionModelLoader", timeout=8)
                spec = d_info.get("DiffusionModelLoader", {}).get("input", {}).get("required", {}).get("model_name")
                res["unets"] = _extract_combo_options(spec) or []
        except Exception:
            pass
        try:
            c_info = self._request("/api/object_info/CLIPLoader", timeout=8)
            spec = c_info.get("CLIPLoader", {}).get("input", {}).get("required", {}).get("clip_name")
            res["clips"] = _extract_combo_options(spec) or []
        except Exception:
            pass
        try:
            v_info = self._request("/api/object_info/VAELoader", timeout=8)
            spec = v_info.get("VAELoader", {}).get("input", {}).get("required", {}).get("vae_name")
            res["vaes"] = _extract_combo_options(spec) or []
        except Exception:
            pass
        try:
            l_info = self._request("/api/object_info/LoraLoader", timeout=8)
            spec = l_info.get("LoraLoader", {}).get("input", {}).get("required", {}).get("lora_name")
            res["loras"] = _extract_combo_options(spec) or []
        except Exception:
            pass
        try:
            a_info = self._request("/api/object_info/AudioEncoderLoader", timeout=8)
            spec = a_info.get("AudioEncoderLoader", {}).get("input", {}).get("required", {}).get("audio_encoder_name")
            res["audio_encoders"] = _extract_combo_options(spec) or []
        except Exception:
            pass

        # Supplement with disk scan so arbitrary subfolders (e.g. MINIMAX\, MINIMAX H3\, etc.) are always discovered
        for cat in ["unets", "clips", "vaes", "loras", "audio_encoders"]:
            disk_found = self._scan_disk_models_for_category(cat)
            existing_bases = {os.path.basename(str(x).replace("/", "\\")).lower() for x in res.get(cat, [])}
            existing_fulls = {str(x).replace("/", "\\").lower() for x in res.get(cat, [])}
            for df in disk_found:
                df_clean = df.replace("/", "\\")
                b_low = os.path.basename(df_clean).lower()
                f_low = df_clean.lower()
                if f_low not in existing_fulls and b_low not in existing_bases:
                    res[cat].append(df_clean)
                    existing_bases.add(b_low)
                    existing_fulls.add(f_low)

        return res

    def resolve_minimax_models(self, plato_key: str = "") -> dict:
        """Resolves the exact installed filenames for MiniMax H3 models from ComfyUI."""
        avail = self.get_available_models()

        def _pick(
            candidates: List[str],
            available_list: List[str],
            default_val: str,
            fallback_keywords: Optional[List[str]] = None,
            exclude_keywords: Optional[List[str]] = None,
        ) -> str:
            norm_avail = {a.replace("\\", "/"): a for a in available_list}
            for cand in candidates:
                c_norm = cand.replace("\\", "/")
                if c_norm in norm_avail:
                    return norm_avail[c_norm]
                base_lower = os.path.basename(c_norm).lower()
                for k, orig in norm_avail.items():
                    if os.path.basename(k).lower() == base_lower:
                        return orig
            if fallback_keywords:
                for k, orig in norm_avail.items():
                    b_low = os.path.basename(k).lower()
                    if all(kw.lower() in b_low for kw in fallback_keywords):
                        if exclude_keywords and any(ex.lower() in b_low for ex in exclude_keywords):
                            continue
                        return orig
            return default_val

        chosen_unet = _pick(
            [
                "fastvideo_fasth3_8step_v2_pruned_int8_convrot.safetensors",
                "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
                "minimax_h3_hybrid_fl2va_ref2va_b30-49-int8.safetensors",
                "MiniMax_H3_Ref2VA_pruned_int8_convrot.safetensors",
                "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
                "minimax_h3_fl2va_bf16.safetensors",
                "minimax_h3_ref2va_bf16.safetensors",
            ],
            avail.get("unets", []),
            "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
            fallback_keywords=["fasth3"],
        )
        if chosen_unet == "minimax_h3_fl2va_pruned_int8_convrot.safetensors" and chosen_unet not in avail.get("unets", []):
            chosen_unet = _pick([], avail.get("unets", []), chosen_unet, fallback_keywords=["minimax"])

        # Avoid nvfp4 emulation on pre-Blackwell GPUs (e.g. RTX 3090/4090) when native int4/int8 is available.
        is_blackwell = False
        try:
            gpu_low = (self.get_hardware_profile().get("gpu_name") or "").lower()
            is_blackwell = any(tag in gpu_low for tag in ("5090", "5080", "5070", "rtx 50", "blackwell", "b100", "b200"))
        except Exception:
            pass

        clip_candidates = (
            [
                "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
                "qwen3vl_32b_minimax_h3_int4_convrot.safetensors",
                "qwen3vl_32b_minimax_h3_int8_convrot.safetensors",
                "qwen3vl_32b_minimax_h3_bf16.safetensors",
            ]
            if is_blackwell
            else [
                "qwen3vl_32b_minimax_h3_int4_convrot.safetensors",
                "qwen3vl_32b_minimax_h3_int8_convrot.safetensors",
                "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
                "qwen3vl_32b_minimax_h3_bf16.safetensors",
            ]
        )
        pk_val = str(plato_key or "").strip()
        plato_donor_label = ""
        if pk_val and not pk_val.startswith("nynxz:"):
            donor_clip, plato_donor_label = self._resolve_h3_plato_donor_clip(avail.get("clips", []), pk_val)
            chosen_clip = donor_clip or ""
        else:
            chosen_clip = _pick(
                clip_candidates,
                avail.get("clips", []),
                "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
                fallback_keywords=["qwen3vl", "minimax"],
            )

        chosen_vae = _pick(
            [
                "minimax_h3_video_vae_fp16.safetensors",
                "minimax_h3_video_vae_bf16.safetensors",
                "minimax_h3_video_vae_int8_convrot.safetensors",
                "minimax_h3_video_vae.safetensors",
                "minimax_video_vae_fp16.safetensors",
                "minimax_video_vae.safetensors",
                "minimax_h3_vae_fp16.safetensors",
                "minimax_h3_vae.safetensors",
                "minimax_vae.safetensors",
            ],
            avail.get("vaes", []),
            "minimax_h3_video_vae_fp16.safetensors",
            fallback_keywords=["minimax"],
            exclude_keywords=["audio", "sound"],
        )

        chosen_audio_vae = _pick(
            [
                "minimax_h3_audio_vae_fp32.safetensors",
                "minimax_h3_audio_vae_fp16.safetensors",
                "minimax_h3_audio_vae.safetensors",
                "minimax_audio_vae.safetensors",
            ],
            avail.get("vaes", []),
            "minimax_h3_audio_vae_fp32.safetensors",
            fallback_keywords=["minimax", "audio"],
        )

        is_8step_unet = ("8step" in chosen_unet.lower() or "fasth3" in chosen_unet.lower())
        if is_8step_unet:
            chosen_lora = "None"
        else:
            chosen_lora = _pick(
                [
                    "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors",
                ],
                avail.get("loras", []),
                "None",
                fallback_keywords=["minimax", "turbo"],
            )

        chosen_audio_enc = _pick(
            [
                "wav2vec2_large_english_fp16.safetensors",
            ],
            avail.get("audio_encoders", []),
            "wav2vec2_large_english_fp16.safetensors",
            fallback_keywords=["wav2vec2"],
        )

        pika_flex_lora = _pick(
            ["pika_h3_flex_fl2va_v1_bf16.safetensors"],
            avail.get("loras", []),
            "None",
            fallback_keywords=["pika_h3_flex"],
        )

        return {
            "unet": chosen_unet,
            "clip": chosen_clip,
            "vae": chosen_vae,
            "audio_vae": chosen_audio_vae,
            "lora": chosen_lora,
            "pika_flex_lora": pika_flex_lora,
            "audio_encoder": chosen_audio_enc,
            "is_8step_unet": is_8step_unet,
            "plato_key": pk_val,
            "plato_donor_label": plato_donor_label,
        }

    def _resolve_turbo_config(self, resolved: dict, turbo: bool = True, turbo_mode: str = "") -> Tuple[bool, str, int]:
        """Resolve (use_turbo_lora, lora_name, steps) supporting optional Pika H3 Flex 6-step LoRA."""
        mode = (turbo_mode or "").strip().lower()
        if mode == "pika_flex":
            pika_lora = resolved.get("pika_flex_lora", "None")
            if pika_lora and pika_lora != "None":
                return True, pika_lora, 6
            print("[VideoMaker] Pika H3 Flex LoRA not found locally; falling back to standard 8-step turbo.")
            mode = "turbo"

        if mode == "quality" or not turbo:
            return False, "None", 20

        chosen_lora = resolved.get("lora", "None")
        if resolved.get("is_8step_unet"):
            return False, "None", 8
        use_turbo_lora = bool(chosen_lora and chosen_lora != "None")
        if not use_turbo_lora:
            print(
                f"[VideoMaker] WARN: Turbo/8-Step angefordert (turbo_mode='{mode or 'turbo'}'), "
                f"aber keine Turbo-LoRA und kein 8-Step/FastH3-UNet gefunden "
                f"(unet='{resolved.get('unet', '')}') — Fallback auf 20 Steps."
            )
        steps = 8 if use_turbo_lora else 20
        return use_turbo_lora, chosen_lora, steps

    def _inject_h3_memory_patches(
        self,
        wf: dict,
        model_ref: list,
        chunk_ffn: bool = False,
        fused_mod: bool = False,
    ) -> list:
        """Optionally chain ComfyUI-sol-attn MiniMax H3 memory patches if enabled and installed."""
        current = model_ref
        if chunk_ffn and self.check_node_exists("MiniMaxH3ChunkFeedForward"):
            wf["h3_chunk_ffn"] = {
                "class_type": "MiniMaxH3ChunkFeedForward",
                "inputs": {
                    "model": current,
                    "enabled": True,
                    "chunks": 2,
                    "min_tokens": 8192,
                },
            }
            current = ["h3_chunk_ffn", 0]
        if fused_mod and self.check_node_exists("MiniMaxH3FusedModulation"):
            wf["h3_fused_mod"] = {
                "class_type": "MiniMaxH3FusedModulation",
                "inputs": {
                    "model": current,
                    "enabled": True,
                },
            }
            current = ["h3_fused_mod", 0]
        return current

    @staticmethod
    def _normalize_h3_plato_key(plato_key: str = "") -> str:
        val = str(plato_key or "").strip()
        if val.startswith("h3:"):
            return val[3:].strip()
        if val.startswith("nynxz:"):
            return ""
        return val

    def _resolve_h3_plato_donor_clip(self, avail_clips: List[str], plato_key: str) -> Tuple[Optional[str], str]:
        """Find the matching smaller donor text encoder in ComfyUI for a MiniMax H3 Plato's Key."""
        key_file = self._normalize_h3_plato_key(plato_key)
        if not key_file:
            return None, ""
        key_norm = re.sub(r"[^a-z0-9]", "", os.path.basename(key_file).lower())
        rules = [
            ("qwen359b", ("qwen359b",), "Qwen 3.5 9B"),
            ("qwen354b", ("qwen354b",), "Qwen 3.5 4B"),
            ("qwen352b", ("qwen352b",), "Qwen 3.5 2B"),
            ("qwen3508b", ("qwen3508b",), "Qwen 3.5 0.8B"),
            ("gemma4e4b", ("gemma4e4b",), "Gemma 4 E4B"),
            ("gemma4e2b", ("gemma4e2b",), "Gemma 4 E2B"),
        ]
        matched_tokens: tuple = ()
        matched_label = "passenden Donor-Encoder (z. B. Qwen 3.5 / Gemma 4)"
        for key_tok, req_toks, label in rules:
            if key_tok in key_norm:
                matched_tokens = req_toks
                matched_label = label
                break
        if not matched_tokens:
            matched_tokens = ("qwen35", "gemma4")
        for clip_name in avail_clips or []:
            c_norm = re.sub(r"[^a-z0-9]", "", str(clip_name).lower())
            if any(tok in c_norm for tok in matched_tokens):
                return clip_name, matched_label
        return None, matched_label

    def _inject_h3_plato_key_patch(self, wf: dict, clip_ref: list, plato_key: str = "") -> list:
        """Optionally chain PlatosKeyPatchCLIP (ComfyUI-H3-Text-Encoders) onto a MiniMax H3 CLIP output."""
        key_file = self._normalize_h3_plato_key(plato_key)
        if not key_file:
            return clip_ref
        wf["h3_plato_key"] = {
            "class_type": "PlatosKeyPatchCLIP",
            "inputs": {
                "clip": clip_ref,
                "key_file": key_file,
                "strength": 1.0,
                "inject_token0_sink": True,
            },
        }
        return ["h3_plato_key", 0]

    def ensure_minimax_vaes(
        self,
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> Tuple[bool, str]:
        """Automatically downloads missing MiniMax H3 Video VAE and Audio VAE if absent."""
        avail = self.get_available_models()
        avail_vaes = [os.path.basename(str(v).replace("\\", "/")).lower() for v in avail.get("vaes", [])]

        vae_specs = [
            {
                "filename": "minimax_h3_video_vae_fp16.safetensors",
                "label": "MiniMax H3 Video VAE (FP16)",
                "size_mb": 400,
                "url": "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_video_vae_fp16.safetensors",
            },
            {
                "filename": "minimax_h3_audio_vae_fp32.safetensors",
                "label": "MiniMax H3 Audio VAE (FP32)",
                "size_mb": 300,
                "url": "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main/vae/minimax_h3_audio_vae_fp32.safetensors",
            },
        ]

        roots = self._get_all_model_search_roots()
        target_vae_dir = None
        for r in roots:
            candidate = r if os.path.basename(r.rstrip("/\\")).lower() == "vae" else os.path.join(r, "vae")
            if os.path.isdir(candidate):
                target_vae_dir = candidate
                break
        if not target_vae_dir:
            if roots:
                target_vae_dir = os.path.join(roots[0], "vae")
            else:
                target_vae_dir = os.path.abspath(os.path.join("models", "vae"))
        os.makedirs(target_vae_dir, exist_ok=True)

        downloaded_any = False
        import urllib.request

        for spec in vae_specs:
            fname = spec["filename"]
            floc = os.path.join(target_vae_dir, fname)
            if fname.lower() in avail_vaes or (os.path.isfile(floc) and os.path.getsize(floc) > 50 * 1024 * 1024):
                continue

            if progress_callback:
                progress_callback(1, f"Lade {spec['label']} automatisch herunter (~{spec['size_mb']} MB)...")

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
            }
            temp_path = floc + ".download"
            try:
                req = urllib.request.Request(spec["url"], headers=headers)
                with urllib.request.urlopen(req, timeout=60) as resp, open(temp_path, "wb") as out_f:
                    total_bytes = int(resp.headers.get("Content-Length", 0))
                    downloaded_b = 0
                    last_pct = 0
                    while True:
                        chunk = resp.read(1024 * 512)
                        if not chunk:
                            break
                        out_f.write(chunk)
                        downloaded_b += len(chunk)
                        if total_bytes > 0:
                            pct = int((downloaded_b / total_bytes) * 100)
                            if pct != last_pct and pct % 5 == 0:
                                last_pct = pct
                                if progress_callback:
                                    progress_callback(
                                        max(1, min(99, pct)),
                                        f"Lade {spec['label']}: {pct}% ({downloaded_b // (1024 * 1024)}/{total_bytes // (1024 * 1024)} MB)..."
                                    )
                if os.path.isfile(temp_path) and os.path.getsize(temp_path) > 10 * 1024 * 1024:
                    if os.path.isfile(floc):
                        try:
                            os.remove(floc)
                        except Exception:
                            pass
                    os.rename(temp_path, floc)
                    downloaded_any = True
                else:
                    if os.path.isfile(temp_path):
                        try:
                            os.remove(temp_path)
                        except Exception:
                            pass
                    return False, f"Heruntergeladene Datei {fname} ist unvollständig oder ungültig."
            except Exception as ex:
                if os.path.isfile(temp_path):
                    try:
                        os.remove(temp_path)
                    except Exception:
                        pass
                return False, f"Automatischer Download von {spec['label']} fehlgeschlagen: {ex}"

        if downloaded_any:
            try:
                self._request("/api/object_info/VAELoader", timeout=10)
            except Exception:
                pass
            if progress_callback:
                progress_callback(100, "MiniMax VAEs erfolgreich eingerichtet.")

        return True, "VAEs bereit."

    def check_minimax_render_prerequisites(
        self,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        plato_key: str = "",
    ) -> Tuple[bool, str, dict]:
        """
        Validates that required MiniMax H3 models (UNET, CLIP, VAE, Audio VAE)
        are actually detected in ComfyUI prior to dispatching a render job.
        Automatically downloads missing VAEs if absent.
        Returns: (is_ok, error_message, resolved_dict)
        """
        resolved = self.resolve_minimax_models(plato_key=plato_key)
        avail = self.get_available_models()

        avail_vaes = [os.path.basename(str(v).replace("\\", "/")).lower() for v in avail.get("vaes", [])]
        avail_unets = [os.path.basename(str(u).replace("\\", "/")).lower() for u in avail.get("unets", [])]
        avail_clips = [os.path.basename(str(c).replace("\\", "/")).lower() for c in avail.get("clips", [])]

        chosen_vae = resolved.get("vae", "")
        chosen_vae_base = os.path.basename(chosen_vae).lower()
        chosen_audio_vae = resolved.get("audio_vae", "")
        chosen_audio_vae_base = os.path.basename(chosen_audio_vae).lower()

        # If any VAE is missing, attempt auto-download
        need_download_vae = (chosen_vae_base not in avail_vaes) or (chosen_audio_vae_base not in avail_vaes)
        if need_download_vae:
            if progress_callback:
                progress_callback(2, "Fehlende MiniMax VAEs werden automatisch geladen...")
            vae_ok, vae_msg = self.ensure_minimax_vaes(progress_callback=progress_callback)
            if not vae_ok:
                print(f"[MiniMax] Auto-Download Warnung: {vae_msg}")
            # Re-fetch models after download attempt
            avail = self.get_available_models()
            avail_vaes = [os.path.basename(str(v).replace("\\", "/")).lower() for v in avail.get("vaes", [])]
            resolved = self.resolve_minimax_models(plato_key=plato_key)
            chosen_vae = resolved.get("vae", "")
            chosen_vae_base = os.path.basename(chosen_vae).lower()
            chosen_audio_vae = resolved.get("audio_vae", "")
            chosen_audio_vae_base = os.path.basename(chosen_audio_vae).lower()

        missing = []

        # If vaes list was successfully retrieved from ComfyUI
        if avail.get("vaes") is not None and len(avail.get("vaes", [])) > 0:
            if chosen_vae_base not in avail_vaes:
                missing.append(
                    f"• Video-VAE fehlt: '{chosen_vae}'\n"
                    f"  -> Speicherort: ComfyUI/models/vae/\n"
                    f"  -> Behebung: Im tA-VideoMaker Modell-Manager herunterladen (MiniMax H3 Video VAE)"
                )

        if avail.get("vaes") is not None and len(avail.get("vaes", [])) > 0:
            if chosen_audio_vae_base not in avail_vaes:
                missing.append(
                    f"• Audio-VAE fehlt: '{chosen_audio_vae}'\n"
                    f"  -> Speicherort: ComfyUI/models/vae/\n"
                    f"  -> Behebung: Im tA-VideoMaker Modell-Manager herunterladen (MiniMax H3 Audio VAE)"
                )

        chosen_unet = resolved.get("unet", "")
        chosen_unet_base = os.path.basename(chosen_unet).lower()
        if avail.get("unets") is not None and len(avail.get("unets", [])) > 0:
            if chosen_unet_base not in avail_unets:
                missing.append(
                    f"• Diffusion-Modell (UNET) fehlt: '{chosen_unet}'\n"
                    f"  -> Speicherort: ComfyUI/models/diffusion_models/ oder models/unet/\n"
                    f"  -> Behebung: Im Modell-Manager herunterladen"
                )

        pk_file = self._normalize_h3_plato_key(plato_key)
        chosen_clip = resolved.get("clip", "")
        chosen_clip_base = os.path.basename(chosen_clip).lower()
        if pk_file:
            if not self.check_node_exists("PlatosKeyPatchCLIP"):
                missing.append(
                    f"• Custom Node 'ComfyUI-H3-Text-Encoders' (PlatosKeyPatchCLIP) fehlt für Plato's Key '{pk_file}'.\n"
                    f"  -> Behebung: In den Einstellungen unter '🔑 Plato's Keys' auf '📥 Nodes installieren' klicken und ComfyUI neu starten."
                )
            elif not chosen_clip:
                donor_label = resolved.get("plato_donor_label") or "passenden Text-Encoder"
                missing.append(
                    f"• Passender Text-Encoder für Plato's Key '{pk_file}' ({donor_label}) fehlt in ComfyUI.\n"
                    f"  -> Speicherort: ComfyUI/models/text_encoders/ oder models/clip/\n"
                    f"  -> Behebung: {donor_label} Text-Encoder herunterladen oder Plato's Key auf 'Aus' stellen."
                )
        elif avail.get("clips") is not None and len(avail.get("clips", [])) > 0:
            if chosen_clip_base not in avail_clips:
                missing.append(
                    f"• Text-Encoder (CLIP) fehlt: '{chosen_clip}'\n"
                    f"  -> Speicherort: ComfyUI/models/text_encoders/ oder models/clip/\n"
                    f"  -> Behebung: Im Modell-Manager herunterladen"
                )

        if missing:
            msg = (
                "ComfyUI Rendering kann nicht gestartet werden, da erforderliche Modelldateien in ComfyUI fehlen:\n\n"
                + "\n\n".join(missing)
                + "\n\nBitte öffne den Modell-Manager in tA-VideoMaker (Zahnrad / Modelle) und lade die fehlenden Modelle herunter, "
                "oder kopiere die entsprechenden Dateien in den jeweiligen ComfyUI/models Ordner."
            )
            return False, msg, resolved

        return True, "", resolved

        return True, "", resolved

    def build_director_storyboard_workflow(
        self,
        scenes: List[dict],
        width: int = 1280,
        height: int = 704,
        seed: int = 424242,
        steps: int = 20,
        music_style: str = "",
        turbo: bool = True,
        turbo_mode: str = "",
        plato_key: str = "",
    ) -> dict:
        """Constructs an official MiniMax H3 Director storyboard workflow."""
        resolved = self.resolve_minimax_models(plato_key=plato_key)
        chosen_unet = resolved["unet"]
        chosen_clip = resolved["clip"]
        chosen_vae = resolved["vae"]
        chosen_audio_vae = resolved["audio_vae"]
        use_turbo_lora, chosen_lora, steps = self._resolve_turbo_config(
            resolved, turbo=turbo, turbo_mode=turbo_mode
        )

        shots_list = []
        curr_t = 0.0
        context_image_nodes = {}
        image_connector_links = {}
        next_node_id = 9
        image_counter = 1

        for idx, sc in enumerate(scenes):
            dur = float(sc.get("duration", 4.0))
            shot_media = []
            sc_img_mode = _normalize_image_mode(sc.get("image_mode"))
            sc_is_ref = sc_img_mode == "reference"

            # Process First Frame (Start Frame / Keyframe OR Subject/Character Reference)
            ff_path = sc.get("first_frame")
            has_ff = bool(ff_path and os.path.isfile(ff_path))
            if has_ff:
                try:
                    ff_comfy_name = self.upload_image(ff_path)
                    node_id = str(next_node_id)
                    next_node_id += 1
                    ctx_id = f"ctx_s{idx + 1}_{'ref1' if sc_is_ref else 'first'}"

                    context_image_nodes[node_id] = {
                        "class_type": "NGContextImage",
                        "inputs": {
                            "image": ff_comfy_name,
                            "name": sc.get("subject_name") or (f"Shot_{idx + 1}_Ref" if sc_is_ref else f"Shot_{idx + 1}_Start"),
                            "description": (
                                "Character/subject reference image (<Picture 1> / <Subject 1>)"
                                if sc_is_ref
                                else "Opening keyframe (<Picture 1> / <Subject 1>)"
                            ),
                            "content": "character" if sc_is_ref else "composition",
                            "usage": "reference" if sc_is_ref else "first_frame",
                            "preserve": "high",
                            "context_id": ctx_id,
                            "color": "",
                        }
                    }
                    image_connector_links[f"context_image.image_{image_counter - 1}"] = [node_id, 0]
                    image_connector_links[f"image_{image_counter}"] = [node_id, 0]
                    image_counter += 1

                    shot_media.append({
                        "schema_version": 1,
                        "context_id": ctx_id,
                        "role": "reference" if sc_is_ref else "first_frame",
                    })
                except Exception as ex:
                    print(f"[Director] Startframe Upload fehlgeschlagen: {ex}")

            # Process Last Frame (End Frame / Target Keyframe OR Second Reference)
            lf_path = sc.get("last_frame")
            has_lf = bool(lf_path and os.path.isfile(lf_path))
            if has_lf:
                try:
                    lf_comfy_name = self.upload_image(lf_path)
                    node_id = str(next_node_id)
                    next_node_id += 1
                    ctx_id = f"ctx_s{idx + 1}_{'ref2' if sc_is_ref else 'last'}"

                    context_image_nodes[node_id] = {
                        "class_type": "NGContextImage",
                        "inputs": {
                            "image": lf_comfy_name,
                            "name": f"Shot_{idx + 1}_Ref2" if sc_is_ref else f"Shot_{idx + 1}_End",
                            "description": (
                                "Additional reference image (<Picture 2>)"
                                if sc_is_ref
                                else "Ending keyframe (<Picture 2>)"
                            ),
                            "content": "character" if sc_is_ref else "composition",
                            "usage": "reference" if sc_is_ref else "last_frame",
                            "preserve": "high",
                            "context_id": ctx_id,
                            "color": "",
                        }
                    }
                    image_connector_links[f"context_image.image_{image_counter - 1}"] = [node_id, 0]
                    image_connector_links[f"image_{image_counter}"] = [node_id, 0]
                    image_counter += 1

                    shot_media.append({
                        "schema_version": 1,
                        "context_id": ctx_id,
                        "role": "reference" if sc_is_ref else "last_frame",
                    })
                except Exception as ex:
                    print(f"[Director] Endframe Upload fehlgeschlagen: {ex}")

            cam_preset = str(sc.get("camera_preset", "") or "")
            cam_text = H3_CAMERA_PRESETS.get(cam_preset, str(sc.get("camera_instruction", "") or ""))
            dlg_text = str(sc.get("dialogue", "") or "").strip()
            dlg_lang = str(sc.get("dialogue_lang", "German") or "German")
            subj_name = str(sc.get("subject_name", "") or "").strip()

            formatted_shot_text = format_h3_structured_prompt(
                visual_prompt=sc.get("prompt", "") or f"Cinematic shot {idx + 1}",
                subject_name=subj_name,
                has_first_image=has_ff,
                has_second_image=has_lf,
                dialogue_text=dlg_text,
                dialogue_lang=dlg_lang,
                camera_instruction=cam_text,
                music_style="",
                is_reference_image=sc_is_ref,
            )

            spoken_entries = []
            if dlg_text:
                spoken_entries.append({
                    "schema_version": 1,
                    "speaker": subj_name or "S1",
                    "language": "English" if dlg_lang.lower().startswith("en") else "German",
                    "text": dlg_text,
                })

            shots_list.append({
                "id": f"s{idx + 1}",
                "start": round(curr_t, 2),
                "end": round(curr_t + dur, 2),
                "text": formatted_shot_text,
                "media": shot_media,
                "spoken": spoken_entries,
                "locked_fields": [],
                "draft": None,
            })
            curr_t += dur

        shots_payload = json.dumps({
            "format": "h3-director-shots",
            "schema_version": 1,
            "shots": shots_list,
            "look": "Cinematic live action, 8k, natural lighting, anamorphic lens",
        })

        w = (width // 32) * 32
        h = (height // 32) * 32
        clean_music = (music_style or "").strip()

        wf = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": chosen_unet,
                    "weight_dtype": "default",
                }
            },
            "2": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": chosen_clip,
                    "type": "minimax",
                }
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": chosen_vae,
                }
            },
            "4": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": chosen_audio_vae,
                }
            },
        }
        director_clip_out = self._inject_h3_plato_key_patch(wf, ["2", 0], plato_key=plato_key)
        wf["5"] = {
            "class_type": "NGContextConnector",
            "inputs": {
                "clip": director_clip_out,
                "vae": ["3", 0],
                "video_vae": ["3", 0],
                "vae_video": ["3", 0],
                "audio_vae": ["4", 0],
                "vae_audio": ["4", 0],
                "model": ["1", 0],
                "model_fl2va": ["1", 0],
                "model_ref2va": ["1", 0],
                **image_connector_links,
            }
        }
        wf.update({
            "6": {
                "class_type": "NGH3Director",
                "inputs": {
                    "context": ["5", 0],
                    "idea": scenes[0].get("prompt", "Cinematic Film"),
                    "shots": shots_payload,
                    "project_seconds": round(curr_t, 2),
                    "chunk_seconds": 0.0,
                    "width": w,
                    "height": h,
                    "mode": "auto",
                    "continuity": "video_audio",
                    "pin_frames": "22",
                    "soundscape": clean_music or "ambient cinematic soundscape",
                    "music": clean_music,
                    "style": "None",
                    "seed": seed,
                    "steps": steps,
                    "sampler_name": "res_multistep",
                    "scheduler": "simple",
                    "shift_video": 12.0,
                    "shift_audio": 3.0,
                    "turbo": bool(use_turbo_lora),
                    "turbo_lora_fl2va": chosen_lora if use_turbo_lora else "none",
                    "turbo_lora_ref2va": chosen_lora if use_turbo_lora else "none",
                    "resize_method": "crop",
                    "ref_image_size": "match",
                }
            },
            "7": {
                "class_type": "NGProjectRender",
                "inputs": {
                    "sequence": ["6", 0],
                }
            },
            "8": {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["7", 0],
                    "filename_prefix": f"tA_VideoMaker_{uuid.uuid4().hex[:8]}",
                    "format": "auto",
                }
            },
            **context_image_nodes,
        })
        return wf

    def render_storyboard_ai(
        self,
        scenes: List[dict],
        resolution: str,
        fps: int,
        seed: int,
        dest_path: str,
        music_style: str = "",
        turbo: bool = True,
        turbo_mode: str = "",
        plato_key: str = "",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Renders an entire multi-scene storyboard using MiniMax H3 Director."""
        if not self.is_alive():
            return False, "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188."

        is_ok, err_msg, _ = self.check_minimax_render_prerequisites(
            progress_callback=progress_callback,
            plato_key=plato_key,
        )
        if not is_ok:
            return False, err_msg

        if not self.check_minimax_director_node():
            if progress_callback:
                progress_callback(2, "Richte MiniMax H3 Director Erweiterung automatisch ein...")
            ready, msg, needs_restart = self.ensure_director_node()
            if not ready:
                return False, msg

        res_map = {
            "480p": (832, 480),
            "544p": (960, 544),
            "512x512": (512, 512),
            "720p": (1280, 704),
            "1080p": (1920, 1088),
            # Portrait (9:16)
            "480p_portrait": (480, 832),
            "544p_portrait": (544, 960),
            "720p_portrait": (704, 1280),
            "1080p_portrait": (1088, 1920),
            "480x832": (480, 832),
            "720x1280": (704, 1280),
            "1080x1920": (1088, 1920),
        }
        w, h = res_map.get(resolution, (1280, 704))

        if progress_callback:
            progress_callback(5, "Initialisiere MiniMax H3 Director Storyboard...")

        workflow = self.build_director_storyboard_workflow(
            scenes=scenes,
            width=w,
            height=h,
            seed=seed,
            steps=20,
            music_style=music_style,
            turbo=turbo,
            turbo_mode=turbo_mode,
            plato_key=plato_key,
        )

        if progress_callback:
            progress_callback(10, "Reiht Film-Workflow in ComfyUI ein...")

        try:
            prompt_id = self.queue_prompt(workflow)
        except Exception as ex:
            return False, f"ComfyUI Prompt-Validierung fehlgeschlagen: {ex}"

        try:
            outputs = self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=3600,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"ComfyUI Rendering fehlgeschlagen: {ex}"

        if not outputs:
            # Fallback: check ComfyUI output directory directly
            try:
                win_out = self.get_comfy_output_dir()
                if win_out and os.path.isdir(win_out):
                    files = sorted(
                        [os.path.join(win_out, f) for f in os.listdir(win_out) if f.startswith("tA_VideoMaker") and f.endswith((".mp4", ".mkv", ".webm"))],
                        key=os.path.getmtime,
                        reverse=True,
                    )
                    if files:
                        shutil.copyfile(files[0], dest_path)
                        try:
                            if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
                                os.remove(files[0])
                        except Exception:
                            pass
                        return True, dest_path
            except Exception:
                pass
            return False, "ComfyUI hat die Generierung beendet, aber keine Ausgabedatei erzeugt."

        target_file = outputs[0]
        for out_item in outputs:
            fn = out_item.get("filename", "")
            if fn.endswith((".mp4", ".webm", ".mkv", ".mov")):
                target_file = out_item
                break

        if progress_callback:
            progress_callback(95, "Lade fertigen Film herunter...")

        try:
            # Direct copy if physical ComfyUI output directory is accessible
            c_dir = self.get_comfy_output_dir()
            fname = target_file.get("filename")
            sub = target_file.get("subfolder", "")
            if c_dir:
                cand = os.path.join(c_dir, sub, fname) if sub else os.path.join(c_dir, fname)
                if os.path.isfile(cand):
                    shutil.copyfile(cand, dest_path)
                    try:
                        if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
                            os.remove(cand)
                    except Exception:
                        pass
                    return True, dest_path

            self.download_file(
                filename=fname,
                subfolder=sub,
                folder_type=target_file.get("type", "output"),
                dest_path=dest_path,
            )
            if c_dir:
                cand = os.path.join(c_dir, sub, fname) if sub else os.path.join(c_dir, fname)
                if os.path.isfile(cand):
                    try:
                        os.remove(cand)
                    except Exception:
                        pass
            return True, dest_path
        except Exception as ex:
            return False, f"Download des fertigen Films fehlgeschlagen: {ex}"

    # ------------------------------------------------------------------
    # Optional BExplains RefPacks + MiniMax H3 RefPacks Integration
    # ------------------------------------------------------------------
    def has_refpacks_support(self) -> bool:
        """Returns True when both ComfyUI-RefPacks and ComfyUI-MiniMax-H3-RefPacks are loaded."""
        return (
            self.check_node_exists("BExplainsLoadRefPack")
            and self.check_node_exists("BExplainsAddRefPack")
            and self.check_node_exists("BExplainsRefPackToH3")
        )

    def get_refpacks_dir(self, configured_comfy_dir: str = "") -> Optional[str]:
        """Returns ComfyUI/models/refpacks if a ComfyUI base directory can be resolved."""
        base = self.get_comfy_base_dir(configured_comfy_dir)
        if not base:
            return None
        return os.path.join(base, "models", "refpacks")

    def get_supported_refpack_roles(self) -> List[str]:
        """Returns lowercase role names supported by the installed BExplainsAddRefPack node."""
        if not self.is_alive():
            return []
        try:
            info = self._request("/api/object_info/BExplainsAddRefPack", timeout=10)
            node_info = info.get("BExplainsAddRefPack", {}) if isinstance(info, dict) else {}
            req = node_info.get("input", {}).get("required", {})
            opts = _extract_combo_options(req.get("role"))
            if opts:
                return [str(x).strip().lower() for x in opts if str(x).strip()]
        except Exception:
            pass
        return []

    def list_refpacks(self, configured_comfy_dir: str = "") -> dict:
        """Lists available individual RefPacks (.safetensors) and reference bundles."""
        packs: List[str] = []
        bundles: List[str] = []
        installed = self.has_refpacks_support() if self.is_alive() else False
        supported_roles: List[str] = self.get_supported_refpack_roles() if installed else []

        if self.is_alive():
            try:
                info = self._request("/api/object_info/BExplainsLoadRefPack", timeout=10)
                node_info = info.get("BExplainsLoadRefPack", {}) if isinstance(info, dict) else {}
                req = node_info.get("input", {}).get("required", {})
                opts = _extract_combo_options(req.get("filename"))
                if opts:
                    packs = sorted({str(x) for x in opts if str(x).endswith(".safetensors") and not str(x).endswith(".references.safetensors")})
            except Exception:
                pass
            try:
                b_info = self._request("/api/object_info/BExplainsLoadRefPacksReferences", timeout=10)
                b_node = b_info.get("BExplainsLoadRefPacksReferences", {}) if isinstance(b_info, dict) else {}
                b_req = b_node.get("input", {}).get("required", {})
                b_opts = _extract_combo_options(b_req.get("filename"))
                if b_opts:
                    bundles = sorted({str(x) for x in b_opts if str(x).endswith(".references.safetensors")})
            except Exception:
                pass

        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        previews: Dict[str, int] = {}
        groups_data = self._load_refpack_groups(rp_dir) if rp_dir else {"groups": [], "assignments": {}}
        if rp_dir and os.path.isdir(rp_dir):
            disk_packs: List[str] = []
            disk_bundles: List[str] = []
            for root, _dirs, files in os.walk(rp_dir):
                for fn in files:
                    if not fn.endswith(".safetensors"):
                        continue
                    full_fp = os.path.join(root, fn)
                    rel = os.path.relpath(full_fp, rp_dir).replace("\\", "/")
                    if fn.endswith(".references.safetensors"):
                        rel_b = rel[len("references/"):] if rel.startswith("references/") else rel
                        disk_bundles.append(rel_b)
                    else:
                        disk_packs.append(rel)
                        preview_fp = full_fp[:-len(".safetensors")] + ".preview.jpg"
                        if os.path.isfile(preview_fp):
                            try:
                                previews[rel] = int(os.path.getmtime(preview_fp))
                            except Exception:
                                previews[rel] = 1
            disk_packs_set = set(disk_packs)
            disk_bundles_set = set(disk_bundles)
            deleted = getattr(self, "_deleted_refpacks", None)
            if not isinstance(deleted, set):
                deleted = set()
                self._deleted_refpacks = deleted
            # If a previously deleted pack reappears on disk, un-suppress it.
            deleted -= disk_packs_set
            deleted -= disk_bundles_set
            if packs:
                # Never drop ComfyUI entries purely because rp_dir differs (e.g. extra_model_paths.yaml),
                # and include disk_packs_set so newly renamed/created files appear immediately.
                packs = sorted({p.replace("\\", "/") for p in packs if p.replace("\\", "/") not in deleted} | (disk_packs_set - deleted))
            else:
                packs = sorted(disk_packs_set)
            if bundles:
                bundles = sorted(b for b in bundles if b.replace("\\", "/") not in deleted)
            else:
                bundles = sorted(disk_bundles_set)

        valid_groups = list(groups_data.get("groups") or [])
        valid_group_set = set(valid_groups)
        raw_assignments = groups_data.get("assignments") or {}
        clean_assignments = {
            k: v for k, v in raw_assignments.items()
            if isinstance(k, str) and isinstance(v, str) and v in valid_group_set
        }

        return {
            "installed": installed,
            "refpacks_dir": rp_dir,
            "refpacks": packs,
            "bundles": bundles,
            "previews": previews,
            "groups": valid_groups,
            "group_assignments": clean_assignments,
            "supported_roles": supported_roles,
            "supports_picture_role": "picture" in supported_roles,
        }

    @staticmethod
    def _refpack_groups_path(rp_dir: Optional[str]) -> Optional[str]:
        if not rp_dir:
            return None
        return os.path.join(rp_dir, "refpack_groups.json")

    def _load_refpack_groups(self, rp_dir: Optional[str]) -> dict:
        fp = self._refpack_groups_path(rp_dir)
        if not fp or not os.path.isfile(fp):
            return {"groups": [], "assignments": {}}
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return {"groups": [], "assignments": {}}
            groups_raw = data.get("groups") or []
            seen = set()
            groups: List[str] = []
            for g in groups_raw:
                name = str(g or "").strip()
                if name and name not in seen:
                    seen.add(name)
                    groups.append(name)
            assign_raw = data.get("assignments") or {}
            assignments: Dict[str, str] = {}
            if isinstance(assign_raw, dict):
                for k, v in assign_raw.items():
                    fk = str(k or "").strip().replace("\\", "/")
                    gv = str(v or "").strip()
                    if fk and gv and gv in seen:
                        assignments[fk] = gv
            return {"groups": groups, "assignments": assignments}
        except Exception:
            return {"groups": [], "assignments": {}}

    def _save_refpack_groups(self, rp_dir: str, data: dict) -> Tuple[bool, str]:
        fp = self._refpack_groups_path(rp_dir)
        if not fp:
            return False, "RefPacks-Ordner (models/refpacks) nicht gefunden."
        try:
            os.makedirs(rp_dir, exist_ok=True)
            tmp_fp = fp + ".tmp"
            with open(tmp_fp, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "groups": list(data.get("groups") or []),
                        "assignments": dict(data.get("assignments") or {}),
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
            os.replace(tmp_fp, fp)
            return True, ""
        except Exception as ex:
            return False, f"Gruppen konnten nicht gespeichert werden: {ex}"

    def create_refpack_group(self, name: str, configured_comfy_dir: str = "") -> Tuple[bool, dict]:
        clean = str(name or "").strip()
        if not clean:
            return False, {"error": "Bitte einen Gruppennamen eingeben."}
        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        if not rp_dir:
            return False, {"error": "RefPacks-Ordner (models/refpacks) nicht gefunden."}
        data = self._load_refpack_groups(rp_dir)
        if any(g.casefold() == clean.casefold() for g in data["groups"]):
            return False, {"error": f"Gruppe '{clean}' existiert bereits."}
        data["groups"].append(clean)
        ok, err = self._save_refpack_groups(rp_dir, data)
        if not ok:
            return False, {"error": err}
        return True, {"group": clean, "groups": data["groups"], "group_assignments": data["assignments"]}

    def rename_refpack_group(self, old_name: str, new_name: str, configured_comfy_dir: str = "") -> Tuple[bool, dict]:
        old_clean = str(old_name or "").strip()
        new_clean = str(new_name or "").strip()
        if not old_clean or not new_clean:
            return False, {"error": "Bitte alten und neuen Gruppennamen angeben."}
        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        if not rp_dir:
            return False, {"error": "RefPacks-Ordner (models/refpacks) nicht gefunden."}
        data = self._load_refpack_groups(rp_dir)
        if old_clean not in data["groups"]:
            return False, {"error": f"Gruppe '{old_clean}' nicht gefunden."}
        if old_clean.casefold() != new_clean.casefold() and any(g.casefold() == new_clean.casefold() for g in data["groups"]):
            return False, {"error": f"Gruppe '{new_clean}' existiert bereits."}
        data["groups"] = [new_clean if g == old_clean else g for g in data["groups"]]
        data["assignments"] = {
            k: (new_clean if v == old_clean else v) for k, v in data["assignments"].items()
        }
        ok, err = self._save_refpack_groups(rp_dir, data)
        if not ok:
            return False, {"error": err}
        return True, {"old_name": old_clean, "group": new_clean, "groups": data["groups"], "group_assignments": data["assignments"]}

    def delete_refpack_group(self, name: str, configured_comfy_dir: str = "") -> Tuple[bool, dict]:
        clean = str(name or "").strip()
        if not clean:
            return False, {"error": "Keine Gruppe ausgewählt."}
        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        if not rp_dir:
            return False, {"error": "RefPacks-Ordner (models/refpacks) nicht gefunden."}
        data = self._load_refpack_groups(rp_dir)
        if clean not in data["groups"]:
            return False, {"error": f"Gruppe '{clean}' nicht gefunden."}
        data["groups"] = [g for g in data["groups"] if g != clean]
        data["assignments"] = {k: v for k, v in data["assignments"].items() if v != clean}
        ok, err = self._save_refpack_groups(rp_dir, data)
        if not ok:
            return False, {"error": err}
        return True, {"deleted": clean, "groups": data["groups"], "group_assignments": data["assignments"]}

    def assign_refpack_group(self, filename: str, group_name: str = "", configured_comfy_dir: str = "") -> Tuple[bool, dict]:
        fname = str(filename or "").strip().replace("\\", "/")
        gname = str(group_name or "").strip()
        if not fname:
            return False, {"error": "Kein RefPack ausgewählt."}
        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        if not rp_dir:
            return False, {"error": "RefPacks-Ordner (models/refpacks) nicht gefunden."}
        data = self._load_refpack_groups(rp_dir)
        if gname:
            if gname not in data["groups"]:
                return False, {"error": f"Gruppe '{gname}' existiert nicht."}
            data["assignments"][fname] = gname
        else:
            data["assignments"].pop(fname, None)
        ok, err = self._save_refpack_groups(rp_dir, data)
        if not ok:
            return False, {"error": err}
        return True, {"filename": fname, "group": gname, "groups": data["groups"], "group_assignments": data["assignments"]}

    def encode_image_refpack(
        self,
        image_paths: List[str],
        pack_name: str,
        reference_megapixels: float = 1.0,
        overwrite: bool = False,
        use_image_vae: bool = False,
    ) -> Tuple[bool, str]:
        """Encodes one or more images into a reusable .safetensors RefPack using existing H3 VAEs."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        if not (self.check_node_exists("BExplainsH3EncodeImages") and self.check_node_exists("BExplainsSaveRefPack")):
            return False, "Die optionalen RefPacks-Extensions (ComfyUI-RefPacks & ComfyUI-MiniMax-H3-RefPacks) sind in ComfyUI nicht aktiv."

        valid_paths = [p for p in image_paths if p and os.path.isfile(p)]
        if not valid_paths:
            return False, "Keine gültige Bilddatei zum Encoden gefunden."

        clean_name = re.sub(r"[^a-zA-Z0-9_\-/]", "_", (pack_name or "").strip()).strip("/_")
        if not clean_name:
            clean_name = f"refpack_{int(time.time())}"

        chosen_vae = None
        if use_image_vae:
            try:
                img_models = self.resolve_minimax_image_models()
                chosen_vae = img_models.get("vae")
            except Exception:
                chosen_vae = None
        if not chosen_vae:
            resolved = self.resolve_minimax_models()
            chosen_vae = resolved.get("vae")
        if not chosen_vae:
            return False, "Kein MiniMax H3 VAE in ComfyUI gefunden."

        wf: dict = {
            "1": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": chosen_vae},
            }
        }
        img_refs: List[list] = []
        for idx, p in enumerate(valid_paths):
            up_name = self.upload_image(p)
            nid = str(10 + idx)
            wf[nid] = {"class_type": "LoadImage", "inputs": {"image": up_name}}
            img_refs.append([nid, 0])

        # Prefer BExplainsH3EncodeImages' separate sockets (images, image_2, image_3, ...)
        # so differently sized images (e.g. Character Sheet + Face Close-up) preserve their
        # native framing and aspect ratio instead of being cropped/stretched by ImageBatch.
        encode_inputs: dict = {
            "vae": ["1", 0],
            "name": clean_name,
            "reference_megapixels": max(0.05, min(4.0, float(reference_megapixels))),
        }
        supports_multi_sockets = False
        max_socket = 1
        if len(img_refs) > 1:
            try:
                info = self._request("/api/object_info/BExplainsH3EncodeImages", timeout=10)
                node_info = info.get("BExplainsH3EncodeImages", {}) if isinstance(info, dict) else {}
                opt_inputs = node_info.get("input", {}).get("optional", {})
                if isinstance(opt_inputs, dict) and "image_2" in opt_inputs:
                    supports_multi_sockets = True
                    max_socket = 2
                    for k in opt_inputs.keys():
                        m = re.fullmatch(r"image_(\d+)", str(k))
                        if m:
                            max_socket = max(max_socket, int(m.group(1)))
            except Exception:
                supports_multi_sockets = False

        if supports_multi_sockets:
            for idx, ref in enumerate(img_refs[:max_socket]):
                socket_name = "images" if idx == 0 else f"image_{idx + 1}"
                encode_inputs[socket_name] = ref
        else:
            images_out = img_refs[0]
            if len(img_refs) > 1 and self.check_node_exists("ImageBatch"):
                cur = img_refs[0]
                for idx, nxt in enumerate(img_refs[1:]):
                    bid = f"batch_{idx}"
                    wf[bid] = {
                        "class_type": "ImageBatch",
                        "inputs": {"image1": cur, "image2": nxt},
                    }
                    cur = [bid, 0]
                images_out = cur
            encode_inputs["images"] = images_out

        wf["2"] = {
            "class_type": "BExplainsH3EncodeImages",
            "inputs": encode_inputs,
        }
        wf["3"] = {
            "class_type": "BExplainsSaveRefPack",
            "inputs": {
                "refpack": ["2", 0],
                "filename": clean_name,
                "overwrite": bool(overwrite),
            },
        }

        try:
            saved = clean_name if clean_name.endswith(".safetensors") else f"{clean_name}.safetensors"
            prompt_id = self.queue_prompt(wf)
            self.wait_for_completion(prompt_id, timeout=300)

            # ComfyUI may serve BExplainsSaveRefPack from its execution cache if a file
            # with identical inputs was previously created and later deleted on disk.
            # Verify on disk when the RefPacks directory is accessible, and force a fresh
            # save by toggling overwrite if the file is missing.
            rp_dir = self.get_refpacks_dir()
            if rp_dir and os.path.isdir(rp_dir):
                expected = os.path.join(rp_dir, *saved.replace("\\", "/").split("/"))
                if not os.path.isfile(expected):
                    wf["3"]["inputs"]["overwrite"] = not bool(overwrite)
                    retry_id = self.queue_prompt(wf)
                    self.wait_for_completion(retry_id, timeout=300)
                if not os.path.isfile(expected):
                    return False, f"RefPack wurde von ComfyUI gemeldet, aber nicht auf der Festplatte gefunden: {saved}"

            deleted = getattr(self, "_deleted_refpacks", None)
            if isinstance(deleted, set):
                deleted.discard(saved.replace("\\", "/"))
            try:
                if rp_dir and os.path.isdir(rp_dir):
                    preview_abs = self._refpack_preview_path_for(rp_dir, saved)
                    if preview_abs:
                        self._save_refpack_preview_images(preview_abs, valid_paths)
            except Exception:
                pass
            return True, saved
        except Exception as ex:
            return False, f"RefPack-Encoding fehlgeschlagen: {ex}"

    def delete_refpack(self, filename: str, configured_comfy_dir: str = "") -> Tuple[bool, str]:
        """Deletes a saved .safetensors RefPack inside ComfyUI/models/refpacks."""
        raw_name = str(filename or "").strip().replace("\\", "/")
        if not raw_name or ".." in raw_name.split("/") or raw_name.startswith("/"):
            return False, "Ungültiger RefPack-Dateiname."
        if not raw_name.endswith(".safetensors"):
            return False, "Es können nur .safetensors RefPacks gelöscht werden."
        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        if not rp_dir or not os.path.isdir(rp_dir):
            return False, "RefPacks-Ordner (models/refpacks) nicht gefunden."
        base_abs = os.path.realpath(rp_dir)
        target_abs = os.path.realpath(os.path.join(base_abs, *raw_name.split("/")))
        try:
            if os.path.commonpath([base_abs, target_abs]) != base_abs:
                return False, "Ungültiger Pfad außerhalb von models/refpacks."
        except ValueError:
            return False, "Ungültiger RefPack-Pfad."
        if not os.path.isfile(target_abs):
            return False, f"RefPack nicht gefunden: {raw_name}"
        try:
            os.remove(target_abs)
            preview_abs = target_abs[:-len(".safetensors")] + ".preview.jpg"
            if os.path.isfile(preview_abs):
                try:
                    os.remove(preview_abs)
                except Exception:
                    pass
            deleted = getattr(self, "_deleted_refpacks", None)
            if not isinstance(deleted, set):
                deleted = set()
                self._deleted_refpacks = deleted
            deleted.add(raw_name)
            try:
                gdata = self._load_refpack_groups(rp_dir)
                if raw_name in gdata["assignments"]:
                    gdata["assignments"].pop(raw_name, None)
                    self._save_refpack_groups(rp_dir, gdata)
            except Exception:
                pass
            return True, raw_name
        except Exception as ex:
            return False, f"Löschen fehlgeschlagen: {ex}"

    def rename_refpack(self, old_filename: str, new_name: str, configured_comfy_dir: str = "") -> Tuple[bool, str]:
        """Renames a saved .safetensors RefPack inside ComfyUI/models/refpacks."""
        old_raw = str(old_filename or "").strip().replace("\\", "/")
        if not old_raw or ".." in old_raw.split("/") or old_raw.startswith("/"):
            return False, "Ungültiger alter RefPack-Dateiname."
        if not old_raw.endswith(".safetensors"):
            return False, "Es können nur .safetensors RefPacks umbenannt werden."

        new_raw = str(new_name or "").strip().replace("\\", "/")
        if new_raw.lower().endswith(".safetensors"):
            new_raw = new_raw[:-len(".safetensors")]
        if not new_raw or ".." in new_raw.split("/") or new_raw.startswith("/"):
            return False, "Ungültiger neuer RefPack-Name."

        parts = [re.sub(r"[^a-zA-Z0-9_\-]", "_", p).strip("_") for p in new_raw.split("/")]
        parts = [p for p in parts if p]
        if not parts:
            return False, "Bitte einen gültigen neuen Namen eingeben."

        if "/" not in new_raw and "/" in old_raw:
            old_dir = old_raw.rsplit("/", 1)[0]
            new_rel = f"{old_dir}/{parts[-1]}.safetensors"
        else:
            new_rel = "/".join(parts) + ".safetensors"

        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        if not rp_dir or not os.path.isdir(rp_dir):
            return False, "RefPacks-Ordner (models/refpacks) nicht gefunden."
        base_abs = os.path.realpath(rp_dir)
        old_abs = os.path.realpath(os.path.join(base_abs, *old_raw.split("/")))
        new_abs = os.path.realpath(os.path.join(base_abs, *new_rel.split("/")))
        try:
            if os.path.commonpath([base_abs, old_abs]) != base_abs or os.path.commonpath([base_abs, new_abs]) != base_abs:
                return False, "Ungültiger Pfad außerhalb von models/refpacks."
        except ValueError:
            return False, "Ungültiger RefPack-Pfad."

        if not os.path.isfile(old_abs):
            return False, f"RefPack nicht gefunden: {old_raw}"
        if os.path.normcase(old_abs) == os.path.normcase(new_abs):
            return True, new_rel
        if os.path.exists(new_abs):
            return False, f"Ein RefPack mit dem Namen '{new_rel}' existiert bereits."

        try:
            os.makedirs(os.path.dirname(new_abs), exist_ok=True)
            os.rename(old_abs, new_abs)
            old_preview = old_abs[:-len(".safetensors")] + ".preview.jpg"
            new_preview = new_abs[:-len(".safetensors")] + ".preview.jpg"
            if os.path.isfile(old_preview):
                try:
                    if os.path.exists(new_preview):
                        os.remove(new_preview)
                    os.rename(old_preview, new_preview)
                except Exception:
                    pass
            deleted = getattr(self, "_deleted_refpacks", None)
            if not isinstance(deleted, set):
                deleted = set()
                self._deleted_refpacks = deleted
            deleted.add(old_raw)
            deleted.discard(new_rel)
            try:
                gdata = self._load_refpack_groups(rp_dir)
                if old_raw in gdata["assignments"]:
                    gdata["assignments"][new_rel] = gdata["assignments"].pop(old_raw)
                    self._save_refpack_groups(rp_dir, gdata)
            except Exception:
                pass
            return True, new_rel
        except Exception as ex:
            return False, f"Umbenennen fehlgeschlagen: {ex}"

    @staticmethod
    def _refpack_preview_path_for(rp_dir: str, rel_filename: str) -> Optional[str]:
        raw = str(rel_filename or "").strip().replace("\\", "/")
        if not raw or ".." in raw.split("/") or raw.startswith("/") or not raw.endswith(".safetensors"):
            return None
        base_abs = os.path.realpath(rp_dir)
        target_abs = os.path.realpath(os.path.join(base_abs, *raw.split("/")))
        try:
            if os.path.commonpath([base_abs, target_abs]) != base_abs:
                return None
        except ValueError:
            return None
        return target_abs[:-len(".safetensors")] + ".preview.jpg"

    def get_refpack_preview_path(self, filename: str, configured_comfy_dir: str = "") -> Optional[str]:
        """Returns the path to a saved .preview.jpg sidecar inside models/refpacks, or None."""
        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        if not rp_dir or not os.path.isdir(rp_dir):
            return None
        preview_abs = self._refpack_preview_path_for(rp_dir, filename)
        if preview_abs and os.path.isfile(preview_abs):
            return preview_abs
        return None

    @staticmethod
    def _save_refpack_preview_images(preview_abs: str, image_sources: List[str]) -> bool:
        """Creates a JPEG sidecar preview (single resized image or side-by-side contact sheet)."""
        from PIL import Image, ImageOps
        loaded = []
        for src in image_sources[:4]:
            try:
                if src and os.path.isfile(src):
                    with Image.open(src) as im:
                        loaded.append(ImageOps.exif_transpose(im).convert("RGB"))
            except Exception:
                continue
        if not loaded:
            return False
        os.makedirs(os.path.dirname(preview_abs), exist_ok=True)
        if len(loaded) == 1:
            img = loaded[0]
            img.thumbnail((640, 640), Image.Resampling.LANCZOS)
            img.save(preview_abs, format="JPEG", quality=88, optimize=True)
            return True
        tile_h = 360
        max_tile_w = 680
        gap = 6
        resized = []
        for im in loaded:
            w, h = im.size
            scale = min(max_tile_w / max(1, w), tile_h / max(1, h))
            new_w = max(1, int(round(w * scale)))
            new_h = max(1, int(round(h * scale)))
            resized.append(im.resize((new_w, new_h), Image.Resampling.LANCZOS))
        total_w = sum(im.size[0] for im in resized) + gap * (len(resized) - 1)
        canvas_h = max(im.size[1] for im in resized)
        canvas = Image.new("RGB", (total_w, canvas_h), (20, 20, 28))
        x = 0
        for im in resized:
            y = (canvas_h - im.size[1]) // 2
            canvas.paste(im, (x, y))
            x += im.size[0] + gap
        if canvas.size[0] > 1280:
            canvas.thumbnail((1280, 640), Image.Resampling.LANCZOS)
        canvas.save(preview_abs, format="JPEG", quality=88, optimize=True)
        return True

    def generate_refpack_preview(self, filename: str, configured_comfy_dir: str = "") -> Tuple[bool, str]:
        """Decodes a RefPack via BExplainsInspectRefPacks + H3 VAE and saves a .preview.jpg sidecar."""
        import tempfile
        import urllib.parse

        raw_name = str(filename or "").strip().replace("\\", "/")
        if not raw_name or ".." in raw_name.split("/") or raw_name.startswith("/") or not raw_name.endswith(".safetensors"):
            return False, "Ungültiger RefPack-Dateiname."
        rp_dir = self.get_refpacks_dir(configured_comfy_dir)
        if not rp_dir or not os.path.isdir(rp_dir):
            return False, "RefPacks-Ordner (models/refpacks) nicht gefunden."
        preview_abs = self._refpack_preview_path_for(rp_dir, raw_name)
        if not preview_abs:
            return False, "Ungültiger RefPack-Pfad."

        if not self.is_alive(timeout=6.0, retries=2, retry_delay=1.0):
            return False, "ComfyUI ist nicht erreichbar."
        if not (self.check_node_exists("BExplainsLoadRefPack") and self.check_node_exists("BExplainsAddRefPack")):
            return False, "ComfyUI-RefPacks ist in ComfyUI nicht aktiv."

        inspect_node = None
        for cand in ("BExplainsInspectRefPacks", "BExplainsInspectRefPack"):
            if self.check_node_exists(cand):
                inspect_node = cand
                break
        if not inspect_node:
            return False, "Node 'BExplainsInspectRefPacks' wurde in ComfyUI nicht gefunden (bitte ComfyUI-RefPacks aktualisieren)."

        chosen_vae = None
        try:
            chosen_vae = self.resolve_minimax_models().get("vae")
        except Exception:
            chosen_vae = None
        if not chosen_vae:
            try:
                chosen_vae = self.resolve_minimax_image_models().get("vae")
            except Exception:
                chosen_vae = None
        if not chosen_vae:
            return False, "Kein MiniMax H3 VAE in ComfyUI gefunden."

        img_slot = 3
        inspect_inputs: dict = {"references": ["2", 0]}
        try:
            info = self._request(f"/api/object_info/{inspect_node}", timeout=10)
            node_info = info.get(inspect_node, {}) if isinstance(info, dict) else {}
            outputs = node_info.get("output") or []
            for idx, out_type in enumerate(outputs):
                if str(out_type).upper() == "IMAGE":
                    img_slot = idx
                    break
            opt_in = node_info.get("input", {}).get("optional", {}) or {}
            req_in = node_info.get("input", {}).get("required", {}) or {}
            if "vae" in opt_in or "vae" in req_in:
                inspect_inputs["vae"] = ["3", 0]
            if "prompt" in req_in and "prompt" not in inspect_inputs:
                inspect_inputs["prompt"] = ""
        except Exception:
            inspect_inputs["vae"] = ["3", 0]

        wf: dict = {
            "1": {
                "class_type": "BExplainsLoadRefPack",
                "inputs": {"filename": raw_name, "enabled": True},
            },
            "2": {
                "class_type": "BExplainsAddRefPack",
                "inputs": {"refpack": ["1", 0], "role": "reference"},
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": chosen_vae},
            },
            "4": {
                "class_type": inspect_node,
                "inputs": inspect_inputs,
            },
            "5": {
                "class_type": "PreviewImage",
                "inputs": {"images": ["4", img_slot]},
            },
        }

        tmp_paths: List[str] = []
        try:
            prompt_id = self.queue_prompt(wf)
            outputs_result = self.wait_for_completion(prompt_id, timeout=180)
            if isinstance(outputs_result, list):
                preview_imgs = [
                    it for it in outputs_result
                    if isinstance(it, dict) and str(it.get("filename") or "").strip()
                ]
            elif isinstance(outputs_result, dict):
                outputs_map = outputs_result.get("outputs") or {}
                preview_imgs = (outputs_map.get("5") or {}).get("images") or []
            else:
                preview_imgs = []
            if not preview_imgs:
                return False, f"ComfyUI hat kein Vorschaubild für '{raw_name}' geliefert."
            for item in preview_imgs[:4]:
                fn = str(item.get("filename") or "")
                sub = str(item.get("subfolder") or "")
                typ = str(item.get("type") or "temp")
                if not fn:
                    continue
                qs = urllib.parse.urlencode({"filename": fn, "subfolder": sub, "type": typ})
                url = f"{self.base_url}/view?{qs}"
                import urllib.request
                with urllib.request.urlopen(url, timeout=30) as resp:
                    img_bytes = resp.read()
                fd, tp = tempfile.mkstemp(suffix=".png")
                with os.fdopen(fd, "wb") as fh:
                    fh.write(img_bytes)
                tmp_paths.append(tp)
            if not tmp_paths:
                return False, f"Konnte keine Vorschaubilder für '{raw_name}' herunterladen."
            ok = self._save_refpack_preview_images(preview_abs, tmp_paths)
            if not ok:
                return False, f"Vorschaubild konnte nicht gespeichert werden: {raw_name}"
            return True, raw_name
        except Exception as ex:
            return False, f"Vorschau-Erstellung fehlgeschlagen: {ex}"
        finally:
            for tp in tmp_paths:
                try:
                    os.remove(tp)
                except Exception:
                    pass

    def _attach_refpacks_to_h3_workflow(
        self,
        wf: dict,
        model_out: list,
        clip_out: list,
        vae_out: list,
        refpacks: List[dict],
        prompt: str,
        width: int,
        height: int,
        length: int,
        generation_mode: str = "Auto",
        auto_outfit: bool = True,
        negative_prompt: str = "",
        node_prefix: str = "rp",
    ) -> Tuple[list, list, list, list, list]:
        """Wires LoadRefPack -> AddRefPack -> RefPackToH3 into an existing H3 workflow dict."""
        if not self.has_refpacks_support():
            raise RuntimeError(
                "RefPacks wurden ausgewählt, aber 'ComfyUI-RefPacks' / 'ComfyUI-MiniMax-H3-RefPacks' "
                "sind in ComfyUI nicht installiert oder nicht neu gestartet."
            )

        valid_roles = {"subject", "character", "item", "video", "motion", "outfit", "location", "reference", "audio", "style", "picture"}
        installed_roles = set(self.get_supported_refpack_roles())
        prev_refs = None
        for idx, item in enumerate(refpacks):
            if isinstance(item, str):
                fname = item.strip()
                role = "character"
            elif isinstance(item, dict):
                fname = str(item.get("filename") or "").strip()
                role = str(item.get("role") or "character").lower().strip()
            else:
                continue
            if not fname:
                continue
            if role not in valid_roles or (installed_roles and role not in installed_roles):
                role = "reference"

            load_id = f"{node_prefix}_load_{idx}"
            add_id = f"{node_prefix}_add_{idx}"
            wf[load_id] = {
                "class_type": "BExplainsLoadRefPack",
                "inputs": {
                    "filename": fname,
                    "enabled": True,
                },
            }
            add_inputs: dict = {
                "refpack": [load_id, 0],
                "role": role,
            }
            if prev_refs is not None:
                add_inputs["references"] = prev_refs
            wf[add_id] = {
                "class_type": "BExplainsAddRefPack",
                "inputs": add_inputs,
            }
            prev_refs = [add_id, 0]

        if prev_refs is None:
            raise ValueError("Keine gültigen RefPack-Dateinamen übergeben.")

        enc_id = f"{node_prefix}_h3_enc"
        wf[enc_id] = {
            "class_type": "BExplainsRefPackToH3",
            "inputs": {
                "model": model_out,
                "clip": clip_out,
                "references": prev_refs,
                "vae": vae_out,
                "prompt": prompt or "Cinematic scene, high quality, natural lighting",
                "negative_prompt": negative_prompt or "",
                "width": int(width),
                "height": int(height),
                "length": length if isinstance(length, list) else int(length),
                "auto_outfit": bool(auto_outfit),
                "generation_mode": generation_mode,
                "log_performance": True,
                "compress_motion": False,
                "allow_raw_prompt": False,
            },
        }
        # Outputs: (model, positive, negative, latent, reference_map_and_prompt, vae)
        return [enc_id, 0], [enc_id, 1], [enc_id, 2], [enc_id, 3], [enc_id, 5]

    def build_native_quick_clip_workflow(
        self,
        prompt: str,
        duration: float = 4.0,
        fps: int = 24,
        width: int = 1280,
        height: int = 704,
        seed: int = 424242,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        retake_stitch: Optional[dict] = None,
        plato_key: str = "",
        image_mode: str = "first_frame",
    ) -> dict:
        """Constructs a native ComfyUI MiniMax H3 image/text-to-video workflow."""
        resolved = self.resolve_minimax_models(plato_key=plato_key)
        chosen_unet = resolved["unet"]
        chosen_clip = resolved["clip"]
        chosen_vae = resolved["vae"]
        chosen_audio_vae = resolved["audio_vae"]
        use_turbo_lora, chosen_lora, steps = self._resolve_turbo_config(
            resolved, turbo=turbo, turbo_mode=turbo_mode
        )
        safe_fps = max(1, min(120, int(fps)))
        safe_dur = max(0.5, float(duration))
        length = max(17, min(3600, int(round(safe_dur * safe_fps))))
        w = (width // 32) * 32
        h = (height // 32) * 32

        wf = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": chosen_unet,
                    "weight_dtype": "default",
                }
            },
            "2": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": chosen_clip,
                    "type": "minimax",
                }
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": chosen_vae,
                }
            },
            "4": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": chosen_audio_vae,
                }
            },
        }

        model_out = ["1", 0]
        clip_out = ["2", 0]
        if use_turbo_lora:
            wf["1_lora"] = {
                "class_type": "LoraLoader",
                "inputs": {
                    "model": model_out,
                    "clip": clip_out,
                    "lora_name": chosen_lora,
                    "strength_model": 1.0,
                    "strength_clip": 1.0,
                }
            }
            model_out = ["1_lora", 0]
            clip_out = ["1_lora", 1]

        if extra_lora and extra_lora != "None":
            strength = max(0.0, min(1.5, float(extra_lora_strength)))
            wf["1_extra_lora"] = {
                "class_type": "LoraLoader",
                "inputs": {
                    "model": model_out,
                    "clip": clip_out,
                    "lora_name": extra_lora,
                    "strength_model": strength,
                    "strength_clip": strength,
                }
            }
            model_out = ["1_extra_lora", 0]
            clip_out = ["1_extra_lora", 1]

        # Chain PlatosKeyPatchCLIP AFTER LoraLoader nodes because LoraLoader calls clip.clone(),
        # which drops Python instance-method overrides (tokenize / encode_from_tokens_scheduled).
        clip_out = self._inject_h3_plato_key_patch(wf, clip_out, plato_key=plato_key)

        # Handle optional RefPacks OR native Ref2V (MiniMaxH3ReferenceToVideo) OR standard I2V keyframes
        norm_img_mode = _normalize_image_mode(image_mode)
        has_ff_file = bool(first_frame_path and os.path.isfile(first_frame_path))
        has_lf_file = bool(last_frame_path and os.path.isfile(last_frame_path))
        use_ref2vid = (norm_img_mode == "reference") and not refpacks and (has_ff_file or has_lf_file)

        if refpacks:
            model_out, pos_cond, neg_cond, lat_out, vae_out = self._attach_refpacks_to_h3_workflow(
                wf=wf,
                model_out=model_out,
                clip_out=clip_out,
                vae_out=["3", 0],
                refpacks=refpacks,
                prompt=prompt or "Cinematic scene, high quality, natural lighting",
                width=w,
                height=h,
                length=length,
                generation_mode="Video",
            )
        elif use_ref2vid:
            if not self.check_node_exists("MiniMaxH3ReferenceToVideo"):
                raise RuntimeError(
                    "Der Node 'MiniMaxH3ReferenceToVideo' ist in deiner ComfyUI-Installation nicht verfügbar. "
                    "Bitte aktualisiere ComfyUI oder nutze die optionalen BExplains RefPacks."
                )
            ref_inputs = {
                "clip": clip_out,
                "vae": ["3", 0],
                "audio_vae": ["4", 0],
                "prompt": _ensure_h3_ref_picture_tags(prompt, has_ff_file, has_lf_file),
                "width": w,
                "height": h,
                "length": length,
                "ref_image_size": "match",
            }
            ref_idx = 0
            if has_ff_file:
                try:
                    ff_name = self.upload_image(first_frame_path)
                    wf["5"] = {
                        "class_type": "LoadImage",
                        "inputs": {"image": ff_name}
                    }
                    # Pass original image without center-cropping so multi-view character sheets stay intact
                    ref_inputs[f"ref_images.ref_image_{ref_idx}"] = ["5", 0]
                    ref_idx += 1
                except Exception as ex:
                    print(f"[QuickClip] Reference image 1 upload error: {ex}")
            if has_lf_file:
                try:
                    lf_name = self.upload_image(last_frame_path)
                    wf["6"] = {
                        "class_type": "LoadImage",
                        "inputs": {"image": lf_name}
                    }
                    ref_inputs[f"ref_images.ref_image_{ref_idx}"] = ["6", 0]
                    ref_idx += 1
                except Exception as ex:
                    print(f"[QuickClip] Reference image 2 upload error: {ex}")

            wf["7"] = {
                "class_type": "MiniMaxH3ReferenceToVideo",
                "inputs": ref_inputs,
            }
            pos_cond = ["7", 0]
            neg_cond = ["7", 0]
            lat_out = ["7", 1]
            vae_out = ["3", 0]
        else:
            h3_inputs = {
                "clip": clip_out,
                "vae": ["3", 0],
                "prompt": prompt or "Cinematic scene, high quality, natural lighting",
                "width": w,
                "height": h,
                "length": length,
            }

            if has_ff_file:
                try:
                    ff_name = self.upload_image(first_frame_path)
                    wf["5"] = {
                        "class_type": "LoadImage",
                        "inputs": {"image": ff_name}
                    }
                    wf["5_scale"] = {
                        "class_type": "ImageScale",
                        "inputs": {
                            "image": ["5", 0],
                            "upscale_method": "lanczos",
                            "width": w,
                            "height": h,
                            "crop": "center",
                        }
                    }
                    h3_inputs["first_frame"] = ["5_scale", 0]
                except Exception as ex:
                    print(f"[QuickClip] First frame upload error: {ex}")

            if has_lf_file:
                try:
                    lf_name = self.upload_image(last_frame_path)
                    wf["6"] = {
                        "class_type": "LoadImage",
                        "inputs": {"image": lf_name}
                    }
                    wf["6_scale"] = {
                        "class_type": "ImageScale",
                        "inputs": {
                            "image": ["6", 0],
                            "upscale_method": "lanczos",
                            "width": w,
                            "height": h,
                            "crop": "center",
                        }
                    }
                    h3_inputs["last_frame"] = ["6_scale", 0]
                except Exception as ex:
                    print(f"[QuickClip] Last frame upload error: {ex}")

            wf["7"] = {
                "class_type": "MiniMaxH3ImageToVideo",
                "inputs": h3_inputs,
            }
            pos_cond = ["7", 0]
            neg_cond = ["7", 0]
            lat_out = ["7", 1]
            vae_out = ["3", 0]

        # Model sampling / sigma shift
        sigma_node = None
        if self.check_node_exists("MiniMaxH3SigmaShift"):
            sigma_node = "MiniMaxH3SigmaShift"
        elif self.check_node_exists("ModelSamplingMiniMaxH3"):
            sigma_node = "ModelSamplingMiniMaxH3"

        if sigma_node:
            wf["8"] = {
                "class_type": sigma_node,
                "inputs": {
                    "model": model_out,
                    "shift_video": 12.0,
                    "shift_audio": 3.0,
                }
            }
            sampler_model = ["8", 0]
        else:
            sampler_model = model_out

        sampler_model = self._inject_h3_memory_patches(
            wf, sampler_model, chunk_ffn=h3_chunk_ffn, fused_mod=h3_fused_mod
        )

        wf["9"] = {
            "class_type": "KSampler",
            "inputs": {
                "model": sampler_model,
                "seed": seed,
                "steps": steps,
                "cfg": 1.0,
                "sampler_name": "res_multistep",
                "scheduler": "simple",
                "positive": pos_cond,
                "negative": neg_cond,
                "latent_image": lat_out,
                "denoise": 1.0,
            }
        }

        wf["10"] = {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["9", 0],
                "vae": vae_out,
            }
        }

        has_audio = False
        if self.check_node_exists("VAEDecodeAudio"):
            wf["11"] = {
                "class_type": "VAEDecodeAudio",
                "inputs": {
                    "samples": ["9", 0],
                    "vae": ["4", 0],
                }
            }
            has_audio = True

        out_images_ref = ["10", 0]
        out_audio_ref = ["11", 0] if has_audio else None
        out_fps = float(fps)

        if retake_stitch and self.check_node_exists("MiniMaxH3RetakeStitchCS"):
            retake_info_json = json.dumps({
                "base_video": retake_stitch["base_video"],
                "timeline_fps": float(retake_stitch.get("timeline_fps", 24.0)),
                "start_frame": int(retake_stitch.get("start_frame", 0)),
                "length_frames": int(retake_stitch.get("length_frames", length)),
                "base_frames": int(retake_stitch.get("base_frames", 0)),
            })
            stitch_inputs = {
                "retake_info": retake_info_json,
                "images": out_images_ref,
                "keep_base_audio": bool(retake_stitch.get("keep_base_audio", False)),
            }
            if out_audio_ref:
                stitch_inputs["audio"] = out_audio_ref
            wf["retake_stitch"] = {
                "class_type": "MiniMaxH3RetakeStitchCS",
                "inputs": stitch_inputs,
            }
            out_images_ref = ["retake_stitch", 0]
            out_audio_ref = ["retake_stitch", 1]
            out_fps = 24.0

        # Video combining and saving (unique prefix prevents ComfyUI from caching SaveVideo after cleanup)
        qc_prefix = f"tA_VideoMaker/QuickClip_{uuid.uuid4().hex[:8]}"
        if self.check_node_exists("CreateVideo") and self.check_node_exists("SaveVideo"):
            create_inputs = {
                "images": out_images_ref,
                "fps": out_fps,
            }
            if out_audio_ref:
                create_inputs["audio"] = out_audio_ref
            wf["12"] = {
                "class_type": "CreateVideo",
                "inputs": create_inputs,
            }
            wf["13"] = {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["12", 0],
                    "filename_prefix": qc_prefix,
                    "format": "auto",
                }
            }
        elif self.check_node_exists("VHS_VideoCombine"):
            vhs_inputs = {
                "images": out_images_ref,
                "frame_rate": out_fps,
                "format": "video/h264-mp4",
                "filename_prefix": qc_prefix,
                "pix_fmt": "yuv420p",
                "crf": 19,
                "save_metadata": True,
                "trim_to_audio": False,
            }
            if out_audio_ref:
                vhs_inputs["audio"] = out_audio_ref
            wf["12"] = {
                "class_type": "VHS_VideoCombine",
                "inputs": vhs_inputs,
            }
        else:
            wf["12"] = {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["10", 0],
                    "filename_prefix": qc_prefix,
                }
            }

        return wf

    def render_quick_clip_native(
        self,
        prompt: str,
        duration: float,
        fps: int,
        resolution: str,
        seed: int,
        dest_path: str,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        retake_stitch: Optional[dict] = None,
        plato_key: str = "",
        image_mode: str = "first_frame",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Renders a single scene using ComfyUI's native MiniMax H3 pipeline."""
        if not self.is_alive():
            return False, "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188."

        is_ok, err_msg, _ = self.check_minimax_render_prerequisites(
            progress_callback=progress_callback,
            plato_key=plato_key,
        )
        if not is_ok:
            return False, err_msg

        res_map = {
            "480p": (832, 480),
            "544p": (960, 544),
            "512x512": (512, 512),
            "720p": (1280, 704),
            "1080p": (1920, 1088),
            # Portrait (9:16)
            "480p_portrait": (480, 832),
            "544p_portrait": (544, 960),
            "720p_portrait": (704, 1280),
            "1080p_portrait": (1088, 1920),
            "480x832": (480, 832),
            "720x1280": (704, 1280),
            "1080x1920": (1088, 1920),
        }
        w, h = res_map.get(resolution, (1280, 704))

        if progress_callback:
            progress_callback(5, "Initialisiere MiniMax H3 Quick-Clip Workflow...")

        try:
            workflow = self.build_native_quick_clip_workflow(
                prompt=prompt,
                duration=duration,
                fps=fps,
                width=w,
                height=h,
                seed=seed,
                first_frame_path=first_frame_path,
                last_frame_path=last_frame_path,
                turbo=turbo,
                turbo_mode=turbo_mode,
                extra_lora=extra_lora,
                extra_lora_strength=extra_lora_strength,
                refpacks=refpacks,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                retake_stitch=retake_stitch,
                plato_key=plato_key,
                image_mode=image_mode,
            )
        except Exception as ex:
            return False, f"Fehler beim Erstellen des Quick-Clip-Workflows: {ex}"

        if progress_callback:
            progress_callback(10, "Reiht Quick-Clip in ComfyUI ein...")

        try:
            prompt_id = self.queue_prompt(workflow)
        except Exception as ex:
            return False, f"ComfyUI Prompt-Validierung fehlgeschlagen: {ex}"

        try:
            outputs = self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=2400,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"ComfyUI Rendering fehlgeschlagen: {ex}"

        if not outputs:
            # Fallback: check ComfyUI output directory directly
            try:
                win_out = self.get_comfy_output_dir()
                if win_out and os.path.isdir(win_out):
                    files = sorted(
                        [os.path.join(win_out, f) for f in os.listdir(win_out) if f.startswith("tA_VideoMaker") and f.endswith((".mp4", ".mkv", ".webm"))],
                        key=os.path.getmtime,
                        reverse=True,
                    )
                    if files:
                        shutil.copyfile(files[0], dest_path)
                        try:
                            if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
                                os.remove(files[0])
                        except Exception:
                            pass
                        return True, dest_path
            except Exception:
                pass
            return False, "ComfyUI hat die Generierung beendet, aber keine Ausgabedatei erzeugt."

        target_file = outputs[0]
        for out_item in outputs:
            fn = out_item.get("filename", "")
            if fn.endswith((".mp4", ".webm", ".mkv", ".mov")):
                target_file = out_item
                break

        if progress_callback:
            progress_callback(95, "Lade fertigen Clip herunter...")

        try:
            c_dir = self.get_comfy_output_dir()
            fname = target_file.get("filename")
            sub = target_file.get("subfolder", "")
            if c_dir:
                cand = os.path.join(c_dir, sub, fname) if sub else os.path.join(c_dir, fname)
                if os.path.isfile(cand):
                    shutil.copyfile(cand, dest_path)
                    try:
                        if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
                            os.remove(cand)
                    except Exception:
                        pass
                    return True, dest_path

            self.download_file(
                filename=fname,
                subfolder=sub,
                folder_type=target_file.get("type", "output"),
                dest_path=dest_path,
            )
            if c_dir:
                cand = os.path.join(c_dir, sub, fname) if sub else os.path.join(c_dir, fname)
                if os.path.isfile(cand):
                    try:
                        os.remove(cand)
                    except Exception:
                        pass
            return True, dest_path
        except Exception as ex:
            return False, f"Download des fertigen Clips fehlgeschlagen: {ex}"

    def render_retake_stitch(
        self,
        base_video_path: str,
        start_sec: float,
        end_sec: float,
        prompt: str,
        resolution: str,
        fps: int,
        seed: int,
        dest_path: str,
        turbo: bool = True,
        turbo_mode: str = "",
        keep_base_audio: bool = False,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Re-renders a selected time range of a video and splices it back via MiniMaxH3RetakeStitchCS."""
        if not self.is_alive():
            return False, "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188."
        if not self.check_node_exists("MiniMaxH3RetakeStitchCS"):
            return False, (
                "ComfyUI Custom Node 'MiniMaxH3RetakeStitchCS' (ComfyUI-MiniMaxH3-Director) ist nicht installiert."
            )
        if not base_video_path or not os.path.isfile(base_video_path):
            return False, f"Basis-Video nicht gefunden: {base_video_path}"

        import subprocess
        import tempfile

        tl_fps = 24.0
        base_frames = 0
        try:
            probe_cmd = [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-count_frames", "-show_entries", "stream=nb_read_frames,nb_frames,r_frame_rate",
                "-of", "json", base_video_path,
            ]
            no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            pr = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=30, creationflags=no_win)
            if pr.returncode == 0:
                pdata = json.loads(pr.stdout or "{}")
                st = (pdata.get("streams") or [{}])[0]
                rf = st.get("r_frame_rate", "24/1")
                if "/" in rf:
                    num, den = rf.split("/", 1)
                    if float(den) > 0:
                        tl_fps = float(num) / float(den)
                base_frames = int(st.get("nb_read_frames") or st.get("nb_frames") or 0)
        except Exception:
            pass

        if base_frames <= 0:
            base_frames = max(24, int(round(max(end_sec, 1.0) * tl_fps)))

        start_s = max(0.0, float(start_sec))
        end_s = max(start_s + 0.75, float(end_sec))
        start_frame = int(round(start_s * tl_fps))
        length_frames = max(17, int(round((end_s - start_s) * tl_fps)))
        retake_dur = max(0.75, length_frames / tl_fps)

        if progress_callback:
            progress_callback(3, "Extrahiere Anker-Frames für Retake...")

        tmp_dir = tempfile.mkdtemp(prefix="ta_retake_")
        ff_path = os.path.join(tmp_dir, "retake_first.png")
        lf_path = os.path.join(tmp_dir, "retake_last.png")
        try:
            anchor_first_t = max(0.0, (start_frame - 1) / tl_fps)
            anchor_last_t = max(anchor_first_t + 0.1, (start_frame + length_frames) / tl_fps)
            no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            subprocess.run(
                ["ffmpeg", "-y", "-ss", f"{anchor_first_t:.3f}", "-i", base_video_path, "-vframes", "1", ff_path],
                capture_output=True, timeout=20, creationflags=no_win,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-ss", f"{anchor_last_t:.3f}", "-i", base_video_path, "-vframes", "1", lf_path],
                capture_output=True, timeout=20, creationflags=no_win,
            )
            uploaded_video = self.upload_image(base_video_path)
            return self.render_native_quick_clip(
                prompt=prompt,
                duration=retake_dur,
                fps=int(round(tl_fps)),
                resolution=resolution,
                seed=seed,
                dest_path=dest_path,
                first_frame_path=ff_path if os.path.isfile(ff_path) else None,
                last_frame_path=lf_path if os.path.isfile(lf_path) else None,
                turbo=turbo,
                turbo_mode=turbo_mode,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=plato_key,
                retake_stitch={
                    "base_video": uploaded_video,
                    "timeline_fps": tl_fps,
                    "start_frame": start_frame,
                    "length_frames": length_frames,
                    "base_frames": base_frames,
                    "keep_base_audio": keep_base_audio,
                },
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        finally:
            try:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            except Exception:
                pass

    def build_native_long_clip_workflow(
        self,
        prompt: str,
        duration: float,
        fps: int = 24,
        width: int = 1280,
        height: int = 704,
        seed: int = 424242,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        audio_file_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        retake_stitch: Optional[dict] = None,
        plato_key: str = "",
        image_mode: str = "first_frame",
    ) -> dict:
        """Constructs a native MiniMax H3 Long Clip workflow with optional audio-sync and turbo acceleration."""
        resolved = self.resolve_minimax_models(plato_key=plato_key)
        chosen_unet = resolved["unet"]
        chosen_clip = resolved["clip"]
        chosen_vae = resolved["vae"]
        chosen_audio_vae = resolved["audio_vae"]
        use_turbo_lora, chosen_lora, steps = self._resolve_turbo_config(
            resolved, turbo=turbo, turbo_mode=turbo_mode
        )

        w = (width // 32) * 32
        h = (height // 32) * 32
        safe_fps = max(1, min(120, int(fps)))
        safe_dur = max(0.5, float(duration))
        length = max(17, min(3600, int(round(safe_dur * safe_fps))))

        wf = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": chosen_unet,
                    "weight_dtype": "default",
                }
            },
            "2": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": chosen_clip,
                    "type": "minimax",
                }
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": chosen_vae,
                }
            },
            "4": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": chosen_audio_vae,
                }
            },
        }

        model_out = ["1", 0]
        clip_out = ["2", 0]
        if use_turbo_lora:
            wf["1_lora"] = {
                "class_type": "LoraLoader",
                "inputs": {
                    "model": model_out,
                    "clip": clip_out,
                    "lora_name": chosen_lora,
                    "strength_model": 1.0,
                    "strength_clip": 1.0,
                }
            }
            model_out = ["1_lora", 0]
            clip_out = ["1_lora", 1]

        # Chain PlatosKeyPatchCLIP AFTER LoraLoader because LoraLoader calls clip.clone(),
        # which drops Python instance-method overrides (tokenize / encode_from_tokens_scheduled).
        clip_out = self._inject_h3_plato_key_patch(wf, clip_out, plato_key=plato_key)

        norm_img_mode = _normalize_image_mode(image_mode)
        use_ref_mode = (norm_img_mode == "reference") and not refpacks

        first_frame_node = None
        if first_frame_path and os.path.isfile(first_frame_path):
            try:
                ff_name = self.upload_image(first_frame_path)
                wf["5"] = {
                    "class_type": "LoadImage",
                    "inputs": {"image": ff_name}
                }
                if use_ref_mode:
                    # Keep full aspect ratio for character/style sheets in Ref2V mode
                    first_frame_node = ["5", 0]
                else:
                    wf["5_scale"] = {
                        "class_type": "ImageScale",
                        "inputs": {
                            "image": ["5", 0],
                            "upscale_method": "lanczos",
                            "width": w,
                            "height": h,
                            "crop": "center",
                        }
                    }
                    first_frame_node = ["5_scale", 0]
            except Exception as ex:
                print(f"[LongClip] First frame upload error: {ex}")

        last_frame_node = None
        if last_frame_path and os.path.isfile(last_frame_path):
            try:
                lf_name = self.upload_image(last_frame_path)
                wf["6"] = {
                    "class_type": "LoadImage",
                    "inputs": {"image": lf_name}
                }
                if use_ref_mode:
                    last_frame_node = ["6", 0]
                else:
                    wf["6_scale"] = {
                        "class_type": "ImageScale",
                        "inputs": {
                            "image": ["6", 0],
                            "upscale_method": "lanczos",
                            "width": w,
                            "height": h,
                            "crop": "center",
                        }
                    }
                    last_frame_node = ["6_scale", 0]
            except Exception as ex:
                print(f"[LongClip] Last frame upload error: {ex}")

        audio_node = None
        if audio_file_path and os.path.isfile(audio_file_path):
            try:
                uploaded_audio_name = self.upload_audio(audio_file_path)
                if self.check_node_exists("LoadAudio"):
                    wf["7_audio"] = {
                        "class_type": "LoadAudio",
                        "inputs": {"audio": uploaded_audio_name}
                    }
                    audio_node = ["7_audio", 0]
                elif self.check_node_exists("VHS_LoadAudio"):
                    wf["7_audio"] = {
                        "class_type": "VHS_LoadAudio",
                        "inputs": {"audio_file": uploaded_audio_name}
                    }
                    audio_node = ["7_audio", 0]
            except Exception as ex:
                print(f"[LongClip] Audio upload error: {ex}")

        # MiniMax H3 conditioning:
        # If RefPacks are supplied, use BExplainsRefPackToH3;
        # else if image_mode == "reference" (with images) or an audio reference is supplied, use MiniMaxH3ReferenceToVideo;
        # otherwise use MiniMaxH3ImageToVideo which natively accepts first_frame and optional last_frame.
        vae_out = ["3", 0]
        has_ref2vid = self.check_node_exists("MiniMaxH3ReferenceToVideo")
        want_ref2vid = use_ref_mode and bool(first_frame_node or last_frame_node)
        if want_ref2vid and not has_ref2vid:
            raise RuntimeError(
                "Der Node 'MiniMaxH3ReferenceToVideo' ist in deiner ComfyUI-Installation nicht verfügbar. "
                "Bitte aktualisiere ComfyUI oder nutze die optionalen BExplains RefPacks."
            )
        if refpacks:
            model_out, pos_cond, neg_cond_rp, lat_out, vae_out = self._attach_refpacks_to_h3_workflow(
                wf=wf,
                model_out=model_out,
                clip_out=clip_out,
                vae_out=vae_out,
                refpacks=refpacks,
                prompt=prompt or "Cinematic performance, highly detailed, fluid movement",
                width=w,
                height=h,
                length=length,
                generation_mode="Video",
            )
        elif (audio_node or want_ref2vid) and has_ref2vid:
            raw_prompt = prompt or "Cinematic performance, highly detailed, fluid movement"
            ref_prompt = _ensure_h3_ref_picture_tags(raw_prompt, bool(first_frame_node), bool(last_frame_node)) if (first_frame_node or last_frame_node) else raw_prompt
            ref_inputs = {
                "clip": clip_out,
                "vae": ["3", 0],
                "audio_vae": ["4", 0],
                "prompt": ref_prompt,
                "width": w,
                "height": h,
                "length": length,
                "ref_image_size": "match",
            }
            ref_idx = 0
            if first_frame_node:
                ref_inputs[f"ref_images.ref_image_{ref_idx}"] = first_frame_node
                ref_idx += 1
            if last_frame_node:
                ref_inputs[f"ref_images.ref_image_{ref_idx}"] = last_frame_node
                ref_idx += 1
            if audio_node:
                ref_inputs["ref_audios.ref_audio_0"] = audio_node

            wf["7"] = {
                "class_type": "MiniMaxH3ReferenceToVideo",
                "inputs": ref_inputs,
            }
            pos_cond = ["7", 0]
            lat_out = ["7", 1]
        else:
            h3_inputs = {
                "clip": clip_out,
                "vae": ["3", 0],
                "prompt": prompt or "Cinematic performance, highly detailed, fluid movement",
                "width": w,
                "height": h,
                "length": length,
            }
            if first_frame_node:
                h3_inputs["first_frame"] = first_frame_node
            if last_frame_node:
                h3_inputs["last_frame"] = last_frame_node

            wf["7"] = {
                "class_type": "MiniMaxH3ImageToVideo",
                "inputs": h3_inputs,
            }
            pos_cond = ["7", 0]
            lat_out = ["7", 1]

        sigma_node = None
        if self.check_node_exists("MiniMaxH3SigmaShift"):
            sigma_node = "MiniMaxH3SigmaShift"
        elif self.check_node_exists("ModelSamplingMiniMaxH3"):
            sigma_node = "ModelSamplingMiniMaxH3"

        if sigma_node:
            wf["8"] = {
                "class_type": sigma_node,
                "inputs": {
                    "model": model_out,
                    "shift_video": 12.0,
                    "shift_audio": 3.0,
                }
            }
            sampler_model = ["8", 0]
        else:
            sampler_model = model_out

        sampler_model = self._inject_h3_memory_patches(
            wf, sampler_model, chunk_ffn=h3_chunk_ffn, fused_mod=h3_fused_mod
        )

        if refpacks:
            neg_cond = neg_cond_rp
        elif self.check_node_exists("ConditioningZeroOut"):
            wf["8_zero"] = {
                "class_type": "ConditioningZeroOut",
                "inputs": {
                    "conditioning": pos_cond,
                }
            }
            neg_cond = ["8_zero", 0]
        else:
            neg_cond = pos_cond

        wf["9"] = {
            "class_type": "KSampler",
            "inputs": {
                "model": sampler_model,
                "seed": seed,
                "steps": steps,
                "cfg": 1.0,
                "sampler_name": "euler" if self.check_node_exists("KSampler") else "res_multistep",
                "scheduler": "simple",
                "positive": pos_cond,
                "negative": neg_cond,
                "latent_image": lat_out,
                "denoise": 1.0,
            }
        }

        wf["10"] = {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["9", 0],
                "vae": vae_out if refpacks else ["3", 0],
            }
        }

        has_decoded_audio = False
        if self.check_node_exists("VAEDecodeAudio"):
            wf["11"] = {
                "class_type": "VAEDecodeAudio",
                "inputs": {
                    "samples": ["9", 0],
                    "vae": ["4", 0],
                }
            }
            has_decoded_audio = True

        video_audio_source = ["11", 0] if has_decoded_audio else (audio_node if audio_node else None)

        lc_prefix = f"tA_VideoMaker/LongClip_{uuid.uuid4().hex[:8]}"
        if self.check_node_exists("CreateVideo") and self.check_node_exists("SaveVideo"):
            create_inputs = {
                "images": ["10", 0],
                "fps": float(fps),
            }
            if video_audio_source:
                create_inputs["audio"] = video_audio_source
            wf["12"] = {
                "class_type": "CreateVideo",
                "inputs": create_inputs,
            }
            wf["13"] = {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["12", 0],
                    "filename_prefix": lc_prefix,
                    "format": "auto",
                }
            }
        elif self.check_node_exists("VHS_VideoCombine"):
            vhs_inputs = {
                "images": ["10", 0],
                "frame_rate": float(fps),
                "format": "video/h264-mp4",
                "filename_prefix": lc_prefix,
                "pix_fmt": "yuv420p",
                "crf": 19,
                "save_metadata": True,
                "trim_to_audio": False,
            }
            if video_audio_source:
                vhs_inputs["audio"] = video_audio_source
            wf["12"] = {
                "class_type": "VHS_VideoCombine",
                "inputs": vhs_inputs,
            }
        else:
            wf["12"] = {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["10", 0],
                    "filename_prefix": lc_prefix,
                }
            }

        return wf

    def render_long_clip_ai(
        self,
        prompt: str,
        duration: float,
        fps: int,
        resolution: str,
        seed: int,
        dest_path: str,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        audio_file_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        retake_stitch: Optional[dict] = None,
        plato_key: str = "",
        image_mode: str = "first_frame",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Renders a continuous Long Clip with MiniMax H3 (audio-synced, fast sampling)."""
        if not self.is_alive():
            return False, "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188."

        is_ok, err_msg, _ = self.check_minimax_render_prerequisites(
            progress_callback=progress_callback,
            plato_key=plato_key,
        )
        if not is_ok:
            return False, err_msg

        res_map = {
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
            "720x1280": (704, 1280),
            "1080x1920": (1088, 1920),
        }
        w, h = res_map.get(resolution, (1280, 704))

        # Check if native MiniMax H3 Ref2Vid/Image2Vid exists
        if self.check_node_exists("MiniMaxH3ReferenceToVideo") or self.check_node_exists("MiniMaxH3ImageToVideo"):
            if progress_callback:
                progress_callback(5, "Erstelle MiniMax H3 Long-Clip Workflow...")

            try:
                workflow = self.build_native_long_clip_workflow(
                    prompt=prompt,
                    duration=duration,
                    fps=fps,
                    width=w,
                    height=h,
                    seed=seed,
                    first_frame_path=first_frame_path,
                    last_frame_path=last_frame_path,
                    audio_file_path=audio_file_path,
                    turbo=turbo,
                    turbo_mode=turbo_mode,
                    refpacks=refpacks,
                    h3_chunk_ffn=h3_chunk_ffn,
                    h3_fused_mod=h3_fused_mod,
                    plato_key=plato_key,
                    image_mode=image_mode,
                )
            except Exception as ex:
                return False, f"Fehler beim Erstellen des Long-Clip-Workflows: {ex}"

            if progress_callback:
                progress_callback(10, "Reiht Long-Clip in ComfyUI ein...")

            try:
                prompt_id = self.queue_prompt(workflow)
            except Exception as ex:
                return False, f"ComfyUI Prompt-Validierung fehlgeschlagen: {ex}"

            try:
                outputs = self.wait_for_completion(
                    prompt_id=prompt_id,
                    timeout=2400,
                    progress_callback=progress_callback,
                    cancel_check=cancel_check,
                )
            except Exception as ex:
                return False, f"ComfyUI Rendering fehlgeschlagen: {ex}"

            if not outputs:
                try:
                    win_out = self.get_comfy_output_dir()
                    if win_out and os.path.isdir(win_out):
                        files = sorted(
                            [os.path.join(win_out, f) for f in os.listdir(win_out) if f.startswith("tA_VideoMaker") and f.endswith((".mp4", ".mkv", ".webm"))],
                            key=os.path.getmtime,
                            reverse=True,
                        )
                        if files and os.path.isfile(files[0]):
                            shutil.copyfile(files[0], dest_path)
                            return True, dest_path
                except Exception:
                    pass
                return False, "Keine Video-Ausgabe von ComfyUI empfangen."

            target_file = None
            if isinstance(outputs, list) and len(outputs) > 0:
                target_file = outputs[0]
                for out_item in outputs:
                    fn = out_item.get("filename", "")
                    if fn.endswith((".mp4", ".webm", ".mkv", ".mov")):
                        target_file = out_item
                        break
            elif isinstance(outputs, dict):
                for node_id, node_out in outputs.items():
                    for key in ("videos", "images", "gifs"):
                        if key in node_out and len(node_out[key]) > 0:
                            target_file = node_out[key][0]
                            break
                    if target_file:
                        break

            if not target_file:
                return False, "Keine Video-Datei im ComfyUI Output-JSON gefunden."

            if progress_callback:
                progress_callback(95, "Lade fertigen Long Clip herunter...")

            try:
                c_dir = self.get_comfy_output_dir()
                fname = target_file.get("filename")
                sub = target_file.get("subfolder", "")
                if c_dir:
                    cand = os.path.join(c_dir, sub, fname) if sub else os.path.join(c_dir, fname)
                    if os.path.isfile(cand):
                        shutil.copyfile(cand, dest_path)
                        try:
                            if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
                                os.remove(cand)
                        except Exception:
                            pass
                        return True, dest_path

                self.download_file(
                    filename=fname,
                    subfolder=sub,
                    folder_type=target_file.get("type", "output"),
                    dest_path=dest_path,
                )
                return True, dest_path
            except Exception as ex:
                return False, f"Download des Long Clips fehlgeschlagen: {ex}"

        # Fallback to Director Engine
        scenes = [{
            "duration": duration,
            "prompt": prompt,
            "first_frame": first_frame_path,
            "last_frame": last_frame_path,
            "image_mode": _normalize_image_mode(image_mode),
        }]
        return self.render_storyboard_ai(
            scenes=scenes,
            resolution=resolution,
            fps=fps,
            seed=seed,
            dest_path=dest_path,
            progress_callback=progress_callback,
            cancel_check=cancel_check,
        )

    def render_scene(
        self,
        prompt: str,
        duration: float,
        fps: int,
        resolution: str,
        seed: int,
        dest_path: str,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        dialogue: str = "",
        dialogue_lang: str = "German",
        camera_preset: str = "",
        subject_name: str = "",
        music_style: str = "",
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        image_mode: str = "first_frame",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Submits a single scene prompt. Uses native MiniMaxH3 pipeline if available, otherwise Director."""
        norm_img_mode = _normalize_image_mode(image_mode)
        if self.check_node_exists("MiniMaxH3ImageToVideo") or (norm_img_mode == "reference" and self.check_node_exists("MiniMaxH3ReferenceToVideo")) or (refpacks and self.has_refpacks_support()):
            full_prompt = prompt or ""
            if camera_preset and camera_preset.lower() not in full_prompt.lower():
                full_prompt = f"{camera_preset}, {full_prompt}" if full_prompt else camera_preset
            if dialogue:
                full_prompt += f". Spoken dialogue in {dialogue_lang}: \"{dialogue}\""
            if music_style:
                full_prompt += f". Music style: {music_style}"

            return self.render_quick_clip_native(
                prompt=full_prompt,
                duration=duration,
                fps=fps,
                resolution=resolution,
                seed=seed,
                dest_path=dest_path,
                first_frame_path=first_frame_path,
                last_frame_path=last_frame_path,
                turbo=turbo,
                turbo_mode=turbo_mode,
                extra_lora=extra_lora,
                extra_lora_strength=extra_lora_strength,
                refpacks=refpacks,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=plato_key,
                image_mode=norm_img_mode,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )

        scenes = [{
            "duration": duration,
            "prompt": prompt,
            "first_frame": first_frame_path,
            "last_frame": last_frame_path,
            "dialogue": dialogue,
            "dialogue_lang": dialogue_lang,
            "camera_preset": camera_preset,
            "subject_name": subject_name,
            "image_mode": norm_img_mode,
        }]
        return self.render_storyboard_ai(
            scenes=scenes,
            resolution=resolution,
            fps=fps,
            seed=seed,
            dest_path=dest_path,
            music_style=music_style,
            turbo=turbo,
            plato_key=plato_key,
            progress_callback=progress_callback,
            cancel_check=cancel_check,
        )

    @staticmethod
    def align_h3_frame_count(duration: float, fps: int = 24) -> int:
        """Align requested clip duration (seconds) to the MiniMax H3 17k+5 frame grid."""
        safe_fps = max(1, min(120, int(fps)))
        safe_dur = max(0.5, float(duration))
        raw_frames = max(17, int(math.ceil(safe_dur * safe_fps)))
        k = max(1, int(math.ceil((raw_frames - 5) / 17.0)))
        return min(3600, 17 * k + 5)

    @staticmethod
    def plan_lipsync_segments(duration: float, max_segment_sec: float = 10.0) -> List[Tuple[float, float]]:
        """Split a total lipsync duration into balanced (offset_sec, seg_dur_sec) chunks."""
        total = max(0.5, float(duration))
        max_seg = max(2.0, float(max_segment_sec))
        if total <= max_seg:
            return [(0.0, total)]
        count = int(math.ceil(total / max_seg))
        base = total / count
        segments: List[Tuple[float, float]] = []
        offset = 0.0
        for idx in range(count):
            seg_dur = (total - offset) if idx == count - 1 else round(base, 3)
            segments.append((round(offset, 3), round(seg_dur, 3)))
            offset += seg_dur
        return segments

    def resolve_lipsync_backend(self, lipsync_backend: str = "auto") -> str:
        """Always resolves to the native MiniMaxH3ReferenceToVideo lipsync backend (ComfyUI_Eclipse removed)."""
        return "native"

    def build_native_lipsync_workflow(
        self,
        portrait_image_path: str,
        audio_path: str,
        prompt: str = "",
        cut_instruction: str = "",
        duration: float = 10.0,
        width: int = 864,
        height: int = 496,
        fps: int = 24,
        seed: int = 424242,
        second_image_path: Optional[str] = None,
        subject_name: str = "",
        dialogue_text: str = "",
        dialogue_lang: str = "German",
        music_style: str = "",
        camera_preset: str = "",
        turbo: bool = True,
        plato_key: str = "",
    ) -> dict:
        """Builds a ComfyUI_Eclipse-free native MiniMax H3 audio-driven lipsync workflow."""
        if not os.path.isfile(portrait_image_path):
            raise ComfyError(f"Porträtbild nicht gefunden: {portrait_image_path}")
        if not os.path.isfile(audio_path):
            raise ComfyError(f"Audiodatei nicht gefunden: {audio_path}")

        comfy_img1 = self.upload_image(portrait_image_path)
        comfy_img2 = None
        if second_image_path and os.path.isfile(second_image_path):
            comfy_img2 = self.upload_image(second_image_path)
        comfy_audio = self.upload_audio(audio_path)

        w = max(256, (int(width) // 32) * 32)
        h = max(256, (int(height) // 32) * 32)
        safe_fps = max(1, min(120, int(fps)))
        length = self.align_h3_frame_count(duration, safe_fps)

        preset_cam = H3_CAMERA_PRESETS.get((camera_preset or "").strip(), "")
        effective_cam = (cut_instruction or "").strip() or preset_cam or "Medium close-up portrait shot, steady camera."
        structured_prompt = format_h3_structured_prompt(
            visual_prompt=prompt,
            subject_name=subject_name,
            has_first_image=True,
            has_second_image=bool(comfy_img2),
            dialogue_text=dialogue_text,
            dialogue_lang=dialogue_lang,
            camera_instruction=effective_cam,
            music_style=music_style,
        )
        ref_prompt = _ensure_h3_ref_picture_tags(structured_prompt, True, bool(comfy_img2))

        resolved = self.resolve_minimax_models(plato_key=plato_key)
        chosen_unet = resolved["unet"]
        chosen_clip = resolved["clip"]
        chosen_vae = resolved["vae"]
        chosen_audio_vae = resolved["audio_vae"]
        use_turbo_lora, chosen_lora, steps = self._resolve_turbo_config(resolved, turbo=turbo)

        wf: dict = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": chosen_unet,
                    "weight_dtype": "default",
                },
            },
            "2": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": chosen_clip,
                    "type": "minimax",
                },
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": chosen_vae},
            },
            "4": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": chosen_audio_vae},
            },
        }

        model_out = ["1", 0]
        clip_out = ["2", 0]
        if use_turbo_lora:
            wf["1_lora"] = {
                "class_type": "LoraLoaderModelOnly",
                "inputs": {
                    "model": model_out,
                    "lora_name": chosen_lora,
                    "strength_model": 1.0,
                },
            }
            model_out = ["1_lora", 0]

        clip_out = self._inject_h3_plato_key_patch(wf, clip_out, plato_key=plato_key)

        wf["5"] = {
            "class_type": "LoadImage",
            "inputs": {"image": comfy_img1},
        }
        ref_inputs: dict = {
            "clip": clip_out,
            "vae": ["3", 0],
            "audio_vae": ["4", 0],
            "prompt": ref_prompt,
            "width": w,
            "height": h,
            "length": length,
            "ref_image_size": "match",
            "ref_images.ref_image_0": ["5", 0],
        }
        if comfy_img2:
            wf["6"] = {
                "class_type": "LoadImage",
                "inputs": {"image": comfy_img2},
            }
            ref_inputs["ref_images.ref_image_1"] = ["6", 0]

        if self.check_node_exists("LoadAudio"):
            wf["7_audio"] = {
                "class_type": "LoadAudio",
                "inputs": {"audio": comfy_audio},
            }
        elif self.check_node_exists("VHS_LoadAudio"):
            wf["7_audio"] = {
                "class_type": "VHS_LoadAudio",
                "inputs": {"audio_file": comfy_audio},
            }
        else:
            raise ComfyError(
                "Kein Audio-Loader-Node ('LoadAudio' oder 'VHS_LoadAudio') in ComfyUI gefunden."
            )
        ref_inputs["ref_audios.ref_audio_0"] = ["7_audio", 0]

        wf["7"] = {
            "class_type": "MiniMaxH3ReferenceToVideo",
            "inputs": ref_inputs,
        }

        sigma_node = None
        if self.check_node_exists("MiniMaxH3SigmaShift"):
            sigma_node = "MiniMaxH3SigmaShift"
        elif self.check_node_exists("ModelSamplingMiniMaxH3"):
            sigma_node = "ModelSamplingMiniMaxH3"

        if sigma_node:
            wf["8"] = {
                "class_type": sigma_node,
                "inputs": {
                    "model": model_out,
                    "shift_video": 12.0,
                    "shift_audio": 3.0,
                },
            }
            sampler_model = ["8", 0]
        else:
            sampler_model = model_out

        wf["9"] = {
            "class_type": "KSampler",
            "inputs": {
                "model": sampler_model,
                "seed": int(seed),
                "steps": int(steps),
                "cfg": 1.0,
                "sampler_name": "res_multistep",
                "scheduler": "simple",
                "positive": ["7", 0],
                "negative": ["7", 0],
                "latent_image": ["7", 1],
                "denoise": 1.0,
            },
        }
        wf["10"] = {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["9", 0],
                "vae": ["3", 0],
            },
        }

        has_audio_dec = self.check_node_exists("VAEDecodeAudio")
        if has_audio_dec:
            wf["11"] = {
                "class_type": "VAEDecodeAudio",
                "inputs": {
                    "samples": ["9", 0],
                    "vae": ["4", 0],
                },
            }

        ls_prefix = f"tA_Lipsync_H3_{uuid.uuid4().hex[:8]}"
        if self.check_node_exists("CreateVideo") and self.check_node_exists("SaveVideo"):
            create_inputs: dict = {
                "images": ["10", 0],
                "fps": float(safe_fps),
            }
            if has_audio_dec:
                create_inputs["audio"] = ["11", 0]
            wf["12"] = {
                "class_type": "CreateVideo",
                "inputs": create_inputs,
            }
            wf["13"] = {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["12", 0],
                    "filename_prefix": ls_prefix,
                    "format": "auto",
                },
            }
        elif self.check_node_exists("VHS_VideoCombine"):
            vhs_inputs: dict = {
                "images": ["10", 0],
                "frame_rate": float(safe_fps),
                "format": "video/h264-mp4",
                "filename_prefix": ls_prefix,
                "pix_fmt": "yuv420p",
                "crf": 19,
                "save_metadata": True,
                "trim_to_audio": False,
            }
            if has_audio_dec:
                vhs_inputs["audio"] = ["11", 0]
            wf["12"] = {
                "class_type": "VHS_VideoCombine",
                "inputs": vhs_inputs,
            }
        else:
            wf["12"] = {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["10", 0],
                    "filename_prefix": ls_prefix,
                },
            }

        return wf

    def build_lipsync_workflow(
        self,
        portrait_image_path: str,
        audio_path: str,
        prompt: str = "",
        cut_instruction: str = "",
        start_time: float = 0.0,
        duration: float = 10.0,
        width: int = 864,
        height: int = 496,
        fps: int = 24,
        seed: int = 424242,
        visual_strength: float = 0.99,
        use_demucs: bool = False,
        use_captions: bool = False,
        captions_text: str = "",
        second_image_path: Optional[str] = None,
        subject_name: str = "",
        dialogue_text: str = "",
        dialogue_lang: str = "German",
        music_style: str = "",
        camera_preset: str = "",
        align_to_activity_gap: bool = True,
        turbo: bool = True,
        plato_key: str = "",
        lipsync_backend: str = "auto",
    ) -> dict:
        """Builds the headless API prompt for native MiniMax H3 Lipsync (Ref2V)."""
        return self.build_native_lipsync_workflow(
            portrait_image_path=portrait_image_path,
            audio_path=audio_path,
            prompt=prompt,
            cut_instruction=cut_instruction,
            duration=duration,
            width=width,
            height=height,
            fps=fps,
            seed=seed,
            second_image_path=second_image_path,
            subject_name=subject_name,
            dialogue_text=dialogue_text,
            dialogue_lang=dialogue_lang,
            music_style=music_style,
            camera_preset=camera_preset,
            turbo=turbo,
            plato_key=plato_key,
        )

    def _save_comfy_video_output(
        self,
        outputs: Any,
        run_start_time: float,
        dest_path: str,
    ) -> Tuple[bool, str]:
        """Copy or download the first video output from a completed ComfyUI prompt run."""
        video_outputs = [
            o for o in (outputs or [])
            if isinstance(o, dict) and str(o.get("filename", "")).lower().endswith((".mp4", ".webm", ".mkv", ".mov"))
        ]
        if not video_outputs:
            try:
                win_out = self.get_comfy_output_dir()
                if win_out and os.path.isdir(win_out):
                    candidates = []
                    for root_dir, _, files in os.walk(win_out):
                        for f in files:
                            if f.lower().endswith((".mp4", ".mkv", ".webm", ".mov")):
                                fpath = os.path.join(root_dir, f)
                                try:
                                    if os.path.getmtime(fpath) >= run_start_time - 2.0:
                                        candidates.append(fpath)
                                except OSError:
                                    pass
                    candidates.sort(key=os.path.getmtime, reverse=True)
                    if candidates:
                        shutil.copyfile(candidates[0], dest_path)
                        try:
                            if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
                                os.remove(candidates[0])
                        except Exception:
                            pass
                        return True, dest_path
            except Exception:
                pass
            return False, "ComfyUI hat das Lipsync-Rendering beendet, aber keine Videodatei zurückgegeben."

        target_file = video_outputs[0]
        try:
            c_dir = self.get_comfy_output_dir()
            fname = target_file.get("filename")
            sub = target_file.get("subfolder", "")
            if c_dir and fname:
                cand = os.path.join(c_dir, sub, fname) if sub else os.path.join(c_dir, fname)
                if os.path.isfile(cand):
                    shutil.copyfile(cand, dest_path)
                    try:
                        if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0:
                            os.remove(cand)
                    except Exception:
                        pass
                    return True, dest_path

            self.download_file(
                filename=fname,
                subfolder=sub,
                folder_type=target_file.get("type", "output"),
                dest_path=dest_path,
            )
            if c_dir and fname:
                cand = os.path.join(c_dir, sub, fname) if sub else os.path.join(c_dir, fname)
                if os.path.isfile(cand):
                    try:
                        os.remove(cand)
                    except Exception:
                        pass
            return True, dest_path
        except Exception as ex:
            return False, f"Download des fertigen Lipsync-Videos fehlgeschlagen: {ex}"

    def _render_lipsync_native(
        self,
        portrait_image_path: str,
        audio_path: str,
        prompt: str,
        cut_instruction: str,
        start_time: float,
        duration: float,
        width: int,
        height: int,
        fps: int,
        seed: int,
        dest_path: str,
        second_image_path: Optional[str] = None,
        subject_name: str = "",
        dialogue_text: str = "",
        dialogue_lang: str = "German",
        music_style: str = "",
        camera_preset: str = "",
        turbo: bool = True,
        plato_key: str = "",
        max_segment_sec: float = 10.0,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Executes native MiniMaxH3ReferenceToVideo lipsync with Python segmentation, concat, and audio muxing."""
        import tempfile
        from modules.video_stitcher import concat_segments, extract_last_frame, is_ffmpeg_available

        no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        ffmpeg_ok = is_ffmpeg_available()
        dur = max(0.5, float(duration))
        start_sec = max(0.0, float(start_time))
        safe_fps = max(1, min(120, int(fps)))

        if not self.check_node_exists("MiniMaxH3ReferenceToVideo"):
            return False, (
                "Der native Node 'MiniMaxH3ReferenceToVideo' ist in deiner ComfyUI-Installation nicht verfügbar. "
                "Bitte aktualisiere ComfyUI."
            )

        segments = self.plan_lipsync_segments(dur, max_segment_sec=max_segment_sec)
        if len(segments) > 1 and not ffmpeg_ok:
            return False, "FFmpeg wird für lange native Lipsync-Clips (Segmentierung/Concat) benötigt."

        os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
        temp_dir = tempfile.mkdtemp(prefix="ta_lipsync_native_")
        try:
            full_audio_wav = os.path.join(temp_dir, "full_audio.wav")
            if ffmpeg_ok:
                cmd_full = [
                    "ffmpeg", "-y",
                    "-ss", f"{start_sec:.3f}",
                    "-t", f"{dur:.3f}",
                    "-i", os.path.abspath(audio_path),
                    "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le",
                    full_audio_wav,
                ]
                res = subprocess.run(cmd_full, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, creationflags=no_win)
                if res.returncode != 0 or not os.path.isfile(full_audio_wav):
                    full_audio_wav = audio_path
            else:
                full_audio_wav = audio_path

            rendered_segments: List[str] = []
            prev_last_frame: Optional[str] = None
            total_segs = len(segments)

            for idx, (seg_off, seg_dur) in enumerate(segments):
                if cancel_check and cancel_check():
                    return False, "Generierung wurde vom Benutzer abgebrochen."

                seg_audio = full_audio_wav
                if ffmpeg_ok and (total_segs > 1 or start_sec > 0.0):
                    seg_audio = os.path.join(temp_dir, f"seg_{idx:03d}.wav")
                    cmd_slice = [
                        "ffmpeg", "-y",
                        "-ss", f"{seg_off:.3f}",
                        "-t", f"{seg_dur:.3f}",
                        "-i", os.path.abspath(full_audio_wav if full_audio_wav != audio_path else audio_path),
                        "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le",
                        seg_audio,
                    ]
                    if full_audio_wav == audio_path and start_sec > 0.0:
                        cmd_slice[3] = f"{start_sec + seg_off:.3f}"
                    res = subprocess.run(cmd_slice, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, creationflags=no_win)
                    if res.returncode != 0 or not os.path.isfile(seg_audio):
                        seg_audio = full_audio_wav

                seg_img1 = prev_last_frame if (prev_last_frame and os.path.isfile(prev_last_frame)) else portrait_image_path
                seg_img2 = second_image_path
                if idx > 0 and prev_last_frame and not seg_img2:
                    seg_img2 = portrait_image_path

                pct_base = 5 + int((idx / total_segs) * 82)
                pct_span = max(1, int(82 / total_segs))
                if progress_callback:
                    label = f"Segment {idx + 1}/{total_segs}" if total_segs > 1 else "Nativer Workflow"
                    progress_callback(pct_base, f"Erstelle {label} (MiniMaxH3ReferenceToVideo)...")

                try:
                    workflow = self.build_native_lipsync_workflow(
                        portrait_image_path=seg_img1,
                        audio_path=seg_audio,
                        prompt=prompt,
                        cut_instruction=cut_instruction,
                        duration=seg_dur,
                        width=width,
                        height=height,
                        fps=safe_fps,
                        seed=int(seed) + idx,
                        second_image_path=seg_img2,
                        subject_name=subject_name,
                        dialogue_text=dialogue_text if total_segs == 1 else "",
                        dialogue_lang=dialogue_lang,
                        music_style=music_style,
                        camera_preset=camera_preset,
                        turbo=turbo,
                        plato_key=plato_key,
                    )
                except Exception as ex:
                    return False, f"Fehler beim Erstellen des nativen Lipsync-Workflows: {ex}"

                if progress_callback:
                    progress_callback(min(90, pct_base + 2), f"Rendere Segment {idx + 1}/{total_segs} in ComfyUI...")

                run_start = time.time()
                try:
                    prompt_id = self.queue_prompt(workflow)
                except Exception as ex:
                    return False, f"ComfyUI Prompt-Validierung fehlgeschlagen: {ex}"

                def _seg_progress(p: int, m: str, _b: int = pct_base, _s: int = pct_span, _i: int = idx, _t: int = total_segs) -> None:
                    if progress_callback:
                        scaled = _b + int((max(0, min(100, int(p))) / 100.0) * _s)
                        prefix = f"[{_i + 1}/{_t}] " if _t > 1 else ""
                        progress_callback(min(90, scaled), f"{prefix}{m}")

                try:
                    outputs = self.wait_for_completion(
                        prompt_id=prompt_id,
                        timeout=3600,
                        progress_callback=_seg_progress,
                        cancel_check=cancel_check,
                    )
                except Exception as ex:
                    return False, f"ComfyUI Lipsync-Rendering fehlgeschlagen: {ex}"

                raw_seg_path = os.path.join(temp_dir, f"seg_{idx:03d}_raw.mp4")
                ok_dl, dl_res = self._save_comfy_video_output(outputs, run_start, raw_seg_path)
                if not ok_dl:
                    return False, dl_res

                if total_segs > 1:
                    norm_seg_path = os.path.join(temp_dir, f"seg_{idx:03d}_norm.mp4")
                    cmd_norm = [
                        "ffmpeg", "-y",
                        "-i", raw_seg_path,
                        "-t", f"{seg_dur:.3f}",
                        "-r", str(safe_fps),
                        "-an",
                        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                        "-pix_fmt", "yuv420p",
                        norm_seg_path,
                    ]
                    res = subprocess.run(cmd_norm, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, creationflags=no_win)
                    if res.returncode != 0 or not os.path.isfile(norm_seg_path):
                        return False, f"FFmpeg Segment-Normalisierung fehlgeschlagen: {res.stderr[-300:]}"
                    rendered_segments.append(norm_seg_path)

                    if idx < total_segs - 1:
                        last_png = os.path.join(temp_dir, f"seg_{idx:03d}_last.png")
                        ok_last, _ = extract_last_frame(norm_seg_path, last_png)
                        if ok_last and os.path.isfile(last_png):
                            prev_last_frame = last_png
                else:
                    rendered_segments.append(raw_seg_path)

            if progress_callback:
                progress_callback(92, "Füge Video & Original-Audio zusammen...")

            if total_segs > 1:
                stitched_video = os.path.join(temp_dir, "stitched_video.mp4")
                ok_cat, cat_msg = concat_segments(rendered_segments, stitched_video)
                if not ok_cat or not os.path.isfile(stitched_video):
                    return False, f"FFmpeg Concat fehlgeschlagen: {cat_msg}"
                video_for_mux = stitched_video
            else:
                video_for_mux = rendered_segments[0]

            if ffmpeg_ok and os.path.isfile(full_audio_wav):
                cmd_mux = [
                    "ffmpeg", "-y",
                    "-i", video_for_mux,
                    "-i", full_audio_wav,
                    "-map", "0:v:0",
                    "-map", "1:a:0",
                    "-c:v", "copy",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-t", f"{dur:.3f}",
                    "-shortest",
                    "-movflags", "+faststart",
                    os.path.abspath(dest_path),
                ]
                res_m = subprocess.run(cmd_mux, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180, creationflags=no_win)
                if res_m.returncode != 0 or not os.path.isfile(dest_path):
                    shutil.copyfile(video_for_mux, dest_path)
            else:
                shutil.copyfile(video_for_mux, dest_path)

            return True, dest_path
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def render_lipsync_ai(
        self,
        portrait_image_path: str,
        audio_path: str,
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
        dest_path: str,
        second_image_path: Optional[str] = None,
        subject_name: str = "",
        dialogue_text: str = "",
        dialogue_lang: str = "German",
        music_style: str = "",
        camera_preset: str = "",
        align_to_activity_gap: bool = True,
        turbo: bool = True,
        plato_key: str = "",
        lipsync_backend: str = "auto",
        max_segment_sec: float = 10.0,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Executes native MiniMax H3 Reference-to-Video Lipsync and saves the finished MP4."""
        if not self.is_alive():
            return False, "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188."

        is_ok, err_msg, _ = self.check_minimax_render_prerequisites(
            progress_callback=progress_callback,
            plato_key=plato_key,
        )
        if not is_ok:
            return False, err_msg

        res_map = {
            "480p": (864, 496),
            "544p": (960, 544),
            "512x512": (512, 512),
            "720p": (1280, 720),
            "1080p": (1920, 1088),
            # Portrait (9:16)
            "480p_portrait": (496, 864),
            "544p_portrait": (544, 960),
            "720p_portrait": (720, 1280),
            "1080p_portrait": (1088, 1920),
            "480x832": (480, 832),
            "720x1280": (720, 1280),
            "1080x1920": (1088, 1920),
        }
        w, h = res_map.get(resolution, (864, 496))

        return self._render_lipsync_native(
            portrait_image_path=portrait_image_path,
            audio_path=audio_path,
            prompt=prompt,
            cut_instruction=cut_instruction,
            start_time=start_time,
            duration=duration,
            width=w,
            height=h,
            fps=fps,
            seed=seed,
            dest_path=dest_path,
            second_image_path=second_image_path,
            subject_name=subject_name,
            dialogue_text=dialogue_text,
            dialogue_lang=dialogue_lang,
            music_style=music_style,
            camera_preset=camera_preset,
            turbo=turbo,
            plato_key=plato_key,
            max_segment_sec=max_segment_sec,
            progress_callback=progress_callback,
            cancel_check=cancel_check,
        )

    def resolve_minimax_image_models(self, plato_key: str = "") -> dict:
        """Resolves UNet, CLIP, VAE, and optional Seedream style LoRA for MiniMax H3 Image."""
        avail = self.get_available_models()
        unets = avail.get("unets", [])
        clips = avail.get("clips", [])
        vaes = avail.get("vaes", [])
        loras = avail.get("loras", [])

        def _pick(candidates: List[str], patterns: List[str]) -> Optional[str]:
            for pat in patterns:
                for item in candidates:
                    if pat in item.lower():
                        return item
            return None

        unet = _pick(unets, [
            "minimax_h3_image_pruned_int8_convrot",
            "minimax_h3_image_pruned_w4a8",
            "minimax_h3_image_pruned_bf16",
            "minimax_h3_image",
        ])
        if self._normalize_h3_plato_key(plato_key):
            clip, _ = self._resolve_h3_plato_donor_clip(clips, plato_key)
        else:
            clip = _pick(clips, [
                "qwen3vl_32b_minimax_h3_nvfp4_awq",
                "qwen3vl_32b_minimax_h3_int4",
                "qwen3vl_32b_minimax_h3_int8",
                "qwen3vl_32b_minimax_h3",
                "qwen3.5_9b",
            ])
        vae = _pick(vaes, [
            "minimax_h3_image_vae_fp16",
            "minimax_h3_image_vae",
        ])
        style_lora = _pick(loras, [
            "seedreamstyle_h3_resume_6k",
            "seedreamstyle_h3",
        ])
        return {"unet": unet, "clip": clip, "vae": vae, "style_lora": style_lora}

    def build_minimax_image_workflow(
        self,
        prompt_text: str,
        width: int = 1280,
        height: int = 720,
        seed: Optional[int] = None,
        steps: int = 6,
        cfg: float = 1.0,
        models: Optional[dict] = None,
        use_style_lora: bool = True,
        refpacks: Optional[List[dict]] = None,
        plato_key: str = "",
    ) -> dict:
        """Builds a ComfyUI API workflow for MiniMax H3 Image start-frame / character-sheet generation."""
        resolved = models or self.resolve_minimax_image_models(plato_key=plato_key)
        eff_seed = int(seed) if seed is not None else int(time.time() * 1000) % 2147483647
        w = max(512, (int(width) // 16) * 16)
        h = max(512, (int(height) // 16) * 16)

        has_style_lora = bool(
            use_style_lora
            and resolved.get("style_lora")
            and self.check_node_exists("LoraLoaderModelOnly")
        )
        eff_prompt = prompt_text
        if has_style_lora and "seedreamstyle" not in eff_prompt.lower():
            eff_prompt = f"seedreamstyle. {eff_prompt}"

        wf: dict = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": resolved["unet"],
                    "weight_dtype": "default",
                },
            },
            "2": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": resolved["clip"],
                    "type": "minimax",
                },
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {
                    "vae_name": resolved["vae"],
                },
            },
        }
        img_clip_out = self._inject_h3_plato_key_patch(wf, ["2", 0], plato_key=plato_key)
        wf["4"] = {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": eff_prompt,
                "clip": img_clip_out,
            },
        }
        wf["5"] = {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": "",
                "clip": img_clip_out,
            },
        }
        wf["6"] = {
            "class_type": "EmptySD3LatentImage",
            "inputs": {
                "width": w,
                "height": h,
                "batch_size": 1,
            },
        }
        model_ref: list = ["1", 0]
        if has_style_lora:
            wf["10"] = {
                "class_type": "LoraLoaderModelOnly",
                "inputs": {
                    "model": model_ref,
                    "lora_name": resolved["style_lora"],
                    "strength_model": 0.85,
                },
            }
            model_ref = ["10", 0]

        if refpacks:
            model_ref, pos_ref, neg_ref, lat_ref, vae_ref = self._attach_refpacks_to_h3_workflow(
                wf=wf,
                model_out=model_ref,
                clip_out=img_clip_out,
                vae_out=["3", 0],
                refpacks=refpacks,
                prompt=eff_prompt,
                width=w,
                height=h,
                length=1,
                generation_mode="Image",
            )
        else:
            pos_ref = ["4", 0]
            neg_ref = ["5", 0]
            lat_ref = ["6", 0]
            vae_ref = ["3", 0]

        wf["7"] = {
            "class_type": "KSampler",
            "inputs": {
                "seed": eff_seed,
                "steps": max(1, int(steps)),
                "cfg": float(cfg),
                "sampler_name": "lcm" if has_style_lora else "euler",
                "scheduler": "simple",
                "denoise": 1.0,
                "model": model_ref,
                "positive": pos_ref,
                "negative": neg_ref,
                "latent_image": lat_ref,
            },
        }
        wf["8"] = {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["7", 0],
                "vae": vae_ref,
            },
        }
        wf["9"] = {
            "class_type": "SaveImage",
            "inputs": {
                "filename_prefix": "tAVideoMaker_H3Img",
                "images": ["8", 0],
            },
        }
        return wf

    def render_minimax_image(
        self,
        prompt_text: str,
        dest_path: str,
        width: int = 1280,
        height: int = 720,
        seed: Optional[int] = None,
        steps: int = 6,
        refpacks: Optional[List[dict]] = None,
        plato_key: str = "",
    ) -> Tuple[bool, str]:
        """Generates a start image / keyframe via MiniMax H3 Image in ComfyUI."""
        if not self.is_alive():
            return False, "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188."

        models = self.resolve_minimax_image_models(plato_key=plato_key)
        missing = [k for k in ("unet", "clip", "vae") if not models.get(k)]
        if missing:
            return (
                False,
                "MiniMax H3 Image Modelle fehlen in ComfyUI ("
                + ", ".join(missing)
                + "). Bitte im Modell-Manager unter 'MiniMax H3 Image' herunterladen.",
            )

        wf = self.build_minimax_image_workflow(
            prompt_text=prompt_text,
            width=width,
            height=height,
            seed=seed,
            steps=steps,
            models=models,
            refpacks=refpacks,
            plato_key=plato_key,
        )
        try:
            prompt_id = self.queue_prompt(wf)
            outputs = self.wait_for_completion(prompt_id, timeout_sec=300)
        except Exception as ex:
            return False, f"MiniMax H3 Image Generierung fehlgeschlagen: {ex}"

        img_outputs = [
            o for o in outputs
            if str(o.get("filename", "")).lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
        ]
        if not img_outputs:
            return False, "ComfyUI hat kein Bild zurückgegeben."

        target = img_outputs[0]
        try:
            self.download_file(
                filename=target.get("filename"),
                subfolder=target.get("subfolder", ""),
                folder_type=target.get("type", "output"),
                dest_path=dest_path,
            )
            return True, dest_path
        except Exception as ex:
            return False, f"Download des generierten Bildes fehlgeschlagen: {ex}"

    def _apply_video_cache_node(
        self,
        wf: dict,
        model_ref: list,
        next_id: int,
        cache_mode: str = "auto",
    ) -> Tuple[list, int]:
        """Attaches EasyCache (native), MagCache, or TeaCache when enabled and available."""
        mode = (cache_mode or "auto").lower().strip()
        if mode in ("off", "none", "false", "0"):
            return model_ref, next_id

        candidates = (
            ["easycache", "magcache", "teacache"]
            if mode == "auto"
            else [mode]
        )
        for cand in candidates:
            if cand == "easycache" and self.check_node_exists("EasyCache"):
                nid = str(next_id)
                wf[nid] = {
                    "class_type": "EasyCache",
                    "inputs": {
                        "model": model_ref,
                        "reuse_threshold": 0.2,
                        "start_percent": 0.15,
                        "end_percent": 0.95,
                        "verbose": False,
                    },
                }
                return [nid, 0], next_id + 1
            if cand == "magcache" and self.check_node_exists("MagCache"):
                nid = str(next_id)
                wf[nid] = {
                    "class_type": "MagCache",
                    "inputs": {
                        "model": model_ref,
                        "magcache_thresh": 0.24,
                        "K": 2,
                        "retention_ratio": 0.2,
                    },
                }
                return [nid, 0], next_id + 1
            if cand == "teacache" and self.check_node_exists("TeaCache"):
                nid = str(next_id)
                wf[nid] = {
                    "class_type": "TeaCache",
                    "inputs": {
                        "model": model_ref,
                        "rel_l1_thresh": 0.25,
                    },
                }
                return [nid, 0], next_id + 1
        return model_ref, next_id

    def _append_video_export_nodes(
        self,
        wf: dict,
        images_ref: list,
        fps: int,
        filename_prefix: str,
        next_id: int,
        audio_ref: Optional[list] = None,
    ) -> int:
        """Appends CreateVideo+SaveVideo, VHS_VideoCombine (with metadata), or SaveVideo."""
        if self.check_node_exists("CreateVideo") and self.check_node_exists("SaveVideo"):
            c_id = str(next_id)
            s_id = str(next_id + 1)
            create_inputs: dict = {"images": images_ref, "fps": float(fps)}
            if audio_ref is not None:
                create_inputs["audio"] = audio_ref
            wf[c_id] = {"class_type": "CreateVideo", "inputs": create_inputs}
            wf[s_id] = {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": [c_id, 0],
                    "filename_prefix": filename_prefix,
                    "format": "auto",
                },
            }
            return next_id + 2

        if self.check_node_exists("VHS_VideoCombine"):
            vhs_inputs: dict = {
                "images": images_ref,
                "frame_rate": float(fps),
                "format": "video/h264-mp4",
                "filename_prefix": filename_prefix,
                "save_metadata": True,
            }
            if audio_ref is not None:
                vhs_inputs["audio"] = audio_ref
            wf[str(next_id)] = {"class_type": "VHS_VideoCombine", "inputs": vhs_inputs}
            return next_id + 1

        wf[str(next_id)] = {
            "class_type": "SaveVideo",
            "inputs": {
                "video": images_ref,
                "filename_prefix": filename_prefix,
            },
        }
        return next_id + 1

    def resolve_wan22_models(self) -> dict:
        """Resolves Wan 2.2 diffusion model, CLIP, VAE, and optional LightX2V 4-step LoRA."""
        avail = self.get_available_models()
        unets = avail.get("unets", [])
        clips = avail.get("clips", [])
        vaes = avail.get("vaes", [])
        loras = avail.get("loras", [])

        def _pick(items: List[str], patterns: List[str]) -> Optional[str]:
            for pat in patterns:
                for it in items:
                    if pat in it.lower():
                        return it
            return None

        unet_5b = _pick(unets, ["wan2.2_ti2v_5b"])
        unet_i2v = _pick(unets, ["wan2.2_i2v_high_noise", "wan2.2_i2v"])
        unet_t2v = _pick(unets, ["wan2.2_t2v_high_noise", "wan2.2_t2v"])
        unet = unet_5b or unet_i2v or unet_t2v
        is_5b = bool(unet and "5b" in unet.lower())

        clip = _pick(clips, ["umt5_xxl_fp8_e4m3fn_scaled", "umt5_xxl"])
        vae = _pick(vaes, ["wan2.2_vae"] if is_5b else ["wan_2.1_vae", "wan2.2_vae"])
        lora = _pick(loras, ["wan2.2_i2v_lightx2v_4steps", "wan2.2_t2v_lightx2v_4steps", "lightx2v"])
        return {
            "unet": unet,
            "is_5b": is_5b,
            "clip": clip,
            "vae": vae,
            "lora": lora,
        }

    def build_wan22_video_workflow(
        self,
        prompt: str,
        duration: float = 5.0,
        fps: int = 24,
        resolution: str = "480p",
        seed: Optional[int] = None,
        uploaded_first_img: Optional[str] = None,
        cache_mode: str = "auto",
        models: Optional[dict] = None,
    ) -> dict:
        """Builds a ComfyUI API workflow for Wan 2.2 (TI2V 5B / T2V / I2V + optional LightX2V & cache)."""
        resolved = models or self.resolve_wan22_models()
        eff_seed = int(seed) if seed is not None else int(time.time() * 1000) % 2147483647
        res_map = {
            "480p": (832, 480),
            "540p": (960, 544),
            "720p": (1280, 720),
            "1080p": (1280, 720),
        }
        width, height = res_map.get(str(resolution or "480p").lower(), (832, 480))
        num_frames = max(17, min(241, ((int(round(float(duration) * fps)) - 1) // 4) * 4 + 1))

        wf: dict = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {"unet_name": resolved["unet"], "weight_dtype": "default"},
            },
            "2": {
                "class_type": "CLIPLoader",
                "inputs": {"clip_name": resolved["clip"], "type": "wan"},
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": resolved["vae"]},
            },
            "4": {
                "class_type": "CLIPTextEncode",
                "inputs": {"text": prompt, "clip": ["2", 0]},
            },
            "5": {
                "class_type": "CLIPTextEncode",
                "inputs": {
                    "text": "blurry, low quality, distorted, watermark, static, deformed",
                    "clip": ["2", 0],
                },
            },
        }

        model_ref: list = ["1", 0]
        next_id = 6
        use_lightx2v = bool(resolved.get("lora") and self.check_node_exists("LoraLoaderModelOnly"))
        if use_lightx2v:
            wf[str(next_id)] = {
                "class_type": "LoraLoaderModelOnly",
                "inputs": {
                    "model": model_ref,
                    "lora_name": resolved["lora"],
                    "strength_model": 1.0,
                },
            }
            model_ref = [str(next_id), 0]
            next_id += 1

        model_ref, next_id = self._apply_video_cache_node(wf, model_ref, next_id, cache_mode=cache_mode)

        if uploaded_first_img and resolved.get("is_5b") and self.check_node_exists("Wan22ImageToVideoLatent"):
            img_id = str(next_id)
            lat_id = str(next_id + 1)
            wf[img_id] = {"class_type": "LoadImage", "inputs": {"image": uploaded_first_img}}
            wf[lat_id] = {
                "class_type": "Wan22ImageToVideoLatent",
                "inputs": {
                    "vae": ["3", 0],
                    "start_image": [img_id, 0],
                    "width": width,
                    "height": height,
                    "length": num_frames,
                    "batch_size": 1,
                },
            }
            latent_ref = [lat_id, 0]
            pos_ref, neg_ref = ["4", 0], ["5", 0]
            next_id += 2
        elif uploaded_first_img and self.check_node_exists("WanImageToVideo"):
            img_id = str(next_id)
            i2v_id = str(next_id + 1)
            wf[img_id] = {"class_type": "LoadImage", "inputs": {"image": uploaded_first_img}}
            wf[i2v_id] = {
                "class_type": "WanImageToVideo",
                "inputs": {
                    "positive": ["4", 0],
                    "negative": ["5", 0],
                    "vae": ["3", 0],
                    "start_image": [img_id, 0],
                    "width": width,
                    "height": height,
                    "length": num_frames,
                    "batch_size": 1,
                },
            }
            pos_ref, neg_ref, latent_ref = [i2v_id, 0], [i2v_id, 1], [i2v_id, 2]
            next_id += 2
        else:
            lat_id = str(next_id)
            wf[lat_id] = {
                "class_type": "EmptyHunyuanLatentVideo",
                "inputs": {
                    "width": width,
                    "height": height,
                    "length": num_frames,
                    "batch_size": 1,
                },
            }
            latent_ref = [lat_id, 0]
            pos_ref, neg_ref = ["4", 0], ["5", 0]
            next_id += 1

        samp_id = str(next_id)
        dec_id = str(next_id + 1)
        wf[samp_id] = {
            "class_type": "KSampler",
            "inputs": {
                "seed": eff_seed,
                "steps": 4 if use_lightx2v else 20,
                "cfg": 1.0 if use_lightx2v else 5.0,
                "sampler_name": "uni_pc",
                "scheduler": "simple",
                "denoise": 1.0,
                "model": model_ref,
                "positive": pos_ref,
                "negative": neg_ref,
                "latent_image": latent_ref,
            },
        }
        wf[dec_id] = {
            "class_type": "VAEDecode",
            "inputs": {"samples": [samp_id, 0], "vae": ["3", 0]},
        }
        self._append_video_export_nodes(
            wf=wf,
            images_ref=[dec_id, 0],
            fps=fps,
            filename_prefix="tA_VideoMaker/Wan22",
            next_id=next_id + 2,
        )
        return wf

    def render_wan22_video(
        self,
        prompt: str,
        duration: float,
        fps: int,
        resolution: str,
        seed: int,
        dest_path: str,
        first_image_path: Optional[str] = None,
        cache_mode: str = "auto",
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> Tuple[bool, str]:
        """Renders a video clip via Wan 2.2 in ComfyUI."""
        if not self.is_alive():
            return False, "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188."

        models = self.resolve_wan22_models()
        missing = [k for k in ("unet", "clip", "vae") if not models.get(k)]
        if missing:
            return (
                False,
                "Wan 2.2 Modelle fehlen in ComfyUI ("
                + ", ".join(missing)
                + "). Bitte im Modell-Manager unter 'Wan 2.2' herunterladen.",
            )

        uploaded_first = None
        if first_image_path and os.path.isfile(first_image_path):
            uploaded_first = self.upload_image(first_image_path)

        if progress_callback:
            progress_callback(10, "Starte Wan 2.2 Pipeline in ComfyUI...")

        wf = self.build_wan22_video_workflow(
            prompt=prompt,
            duration=duration,
            fps=fps,
            resolution=resolution,
            seed=seed,
            uploaded_first_img=uploaded_first,
            cache_mode=cache_mode,
            models=models,
        )
        try:
            prompt_id = self.queue_prompt(wf)
            outputs = self.wait_for_completion(prompt_id, timeout_sec=900, progress_callback=progress_callback)
        except Exception as ex:
            return False, f"Wan 2.2 Rendering fehlgeschlagen: {ex}"

        vid_outputs = [
            o for o in outputs
            if str(o.get("filename", "")).lower().endswith((".mp4", ".webm", ".mov", ".mkv"))
        ]
        if not vid_outputs:
            return False, "ComfyUI hat keine Wan 2.2 Videodatei zurückgegeben."

        target = vid_outputs[0]
        try:
            self.download_file(
                filename=target.get("filename"),
                subfolder=target.get("subfolder", ""),
                folder_type=target.get("type", "output"),
                dest_path=dest_path,
            )
            return True, dest_path
        except Exception as ex:
            return False, f"Download des Wan 2.2 Videos fehlgeschlagen: {ex}"

    def resolve_morph_lora(self) -> Optional[str]:
        """Returns the installed AnimateDiff-Style Morph LoRA filename in ComfyUI, or None."""
        avail = self.get_available_models()
        for item in avail.get("loras", []):
            low = os.path.basename(str(item).replace("\\", "/")).lower()
            if "animatediff_style" in low:
                return str(item)
        return None

    def resolve_relayvsr_models(self) -> dict:
        """Resolves installed RelayVSR 2x/4x UNET and Flash VAE filenames from ComfyUI."""
        avail = self.get_available_models()
        unet = None
        vae = None
        for u in avail.get("unets", []):
            low = os.path.basename(str(u).replace("\\", "/")).lower()
            if "relayvsr" in low:
                unet = str(u)
                if "x2" in low:
                    break
        for v in avail.get("vaes", []):
            low = os.path.basename(str(v).replace("\\", "/")).lower()
            if "relayvsr" in low:
                vae = str(v)
                if "x2" in low:
                    break
        return {"unet": unet, "vae": vae}

    def upscale_video_relayvsr(
        self,
        video_path: str,
        dest_path: str,
        fps: int = 24,
        detail: float = 1.0,
        crf: int = 16,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Upscales an existing MP4 video using ComfyUI's RelayVSR 2x AI super-resolution."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        if not self.check_node_exists("RelayVSRConditioning") or not self.check_node_exists("VSRDecode"):
            return False, "RelayVSR Nodes (RelayVSRConditioning / VSRDecode) fehlen in ComfyUI."
        if not self.check_node_exists("VHS_LoadVideo") or not self.check_node_exists("VHS_VideoCombine"):
            return False, "VideoHelperSuite (VHS_LoadVideo / VHS_VideoCombine) fehlt in ComfyUI."

        models = self.resolve_relayvsr_models()
        if not models.get("unet") or not models.get("vae"):
            return False, "RelayVSR Modelle fehlen in ComfyUI."

        if progress_callback:
            progress_callback(88, "RelayVSR KI-Upscaling wird vorbereitet...")

        try:
            uploaded_vid = self.upload_image(video_path)
        except Exception as ex:
            return False, f"Video-Upload für RelayVSR fehlgeschlagen: {ex}"

        wf = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {"unet_name": models["unet"], "weight_dtype": "default"},
            },
            "2": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": models["vae"]},
            },
            "3": {
                "class_type": "VHS_LoadVideo",
                "inputs": {
                    "video": uploaded_vid,
                    "force_rate": 0,
                    "custom_width": 0,
                    "custom_height": 0,
                    "frame_load_cap": 0,
                    "skip_first_frames": 0,
                    "select_every_nth": 1,
                },
            },
            "4": {
                "class_type": "RelayVSRConditioning",
                "inputs": {"model": ["1", 0], "images": ["3", 0]},
            },
            "5": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["1", 0],
                    "seed": 42,
                    "steps": 1,
                    "cfg": 1.0,
                    "sampler_name": "euler",
                    "scheduler": "simple",
                    "positive": ["4", 0],
                    "negative": ["4", 0],
                    "latent_image": ["4", 1],
                    "denoise": 1.0,
                },
            },
            "6": {
                "class_type": "VSRDecode",
                "inputs": {
                    "vae": ["2", 0],
                    "samples": ["5", 0],
                    "images": ["3", 0],
                    "detail": float(detail),
                },
            },
            "7": {
                "class_type": "VHS_VideoCombine",
                "inputs": {
                    "images": ["6", 0],
                    "audio": ["3", 2],
                    "frame_rate": float(fps),
                    "loop_count": 0,
                    "filename_prefix": "tA_VideoMaker/RelayVSR",
                    "format": "video/h264-mp4",
                    "pix_fmt": "yuv420p",
                    "crf": max(0, min(51, int(crf))),
                    "save_metadata": True,
                    "trim_to_audio": False,
                    "pingpong": False,
                    "save_output": True,
                },
            },
        }

        try:
            prompt_id = self.queue_prompt(wf)
            outputs = self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=1200,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"RelayVSR Upscaling fehlgeschlagen: {ex}"

        vid_outputs = [
            o for o in outputs
            if str(o.get("filename", "")).lower().endswith((".mp4", ".webm", ".mov", ".mkv"))
        ]
        if not vid_outputs:
            return False, "RelayVSR hat keine Ausgabedatei erzeugt."

        target = vid_outputs[0]
        try:
            self.download_file(
                filename=target.get("filename"),
                subfolder=target.get("subfolder", ""),
                folder_type=target.get("type", "output"),
                dest_path=dest_path,
            )
            return True, dest_path
        except Exception as ex:
            return False, f"Download des RelayVSR Videos fehlgeschlagen: {ex}"

    def resolve_recavsr_models(self) -> dict:
        """Resolves installed ReCaVSR transformer filename from ComfyUI object_info."""
        model = "transformer_int8_convrot.safetensors"
        try:
            info = self._request("/api/object_info/ReCaVSRLoader", timeout=4)
            node_info = info.get("ReCaVSRLoader", {}) if isinstance(info, dict) else {}
            choices = self._extract_combo_choices(node_info, "transformer")
            valid = [c for c in choices if isinstance(c, str) and c and not c.startswith("(")]
            if valid:
                int8 = [c for c in valid if "int8" in c.lower()]
                model = int8[0] if int8 else valid[0]
        except Exception:
            pass
        return {"model": model}

    def build_recavsr_workflow(
        self,
        uploaded_video: str,
        model_name: str = "transformer_int8_convrot.safetensors",
        scale: float = 2.0,
        fps: float = 24.0,
        crf: int = 16,
        color_fix: str = "none",
        decoder: str = "flashdecoder",
        kernels: str = "fast",
        kv_offload: bool = False,
        encoder: str = "auto",
        seed: int = 42,
    ) -> dict:
        """Builds a ComfyUI API workflow matching PedroMarinhoDev/ComfyUI-ReCaVSR's real V3 schema."""
        eff_scale = max(0.5, min(8.0, float(scale or 2.0)))
        return {
            "1": {
                "class_type": "VHS_LoadVideo",
                "inputs": {
                    "video": uploaded_video,
                    "force_rate": 0,
                    "custom_width": 0,
                    "custom_height": 0,
                    "frame_load_cap": 0,
                    "skip_first_frames": 0,
                    "select_every_nth": 1,
                },
            },
            "2": {
                "class_type": "ReCaVSRLoader",
                "inputs": {
                    "transformer": model_name,
                },
            },
            "3": {
                "class_type": "ReCaVSRUpscale",
                "inputs": {
                    "model": ["2", 0],
                    "images": ["1", 0],
                    "scale": eff_scale,
                    "color_fix": color_fix,
                    "seed": int(seed),
                    "decoder": decoder,
                    "kernels": kernels,
                    "kv_offload": bool(kv_offload),
                    "encoder": encoder,
                    "fps": float(fps),
                },
            },
            "4": {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": ["3", 0],
                    "filename_prefix": "tA_VideoMaker/ReCaVSR",
                    "format": "auto",
                    "codec": "auto",
                },
            },
        }

    def upscale_video_recavsr(
        self,
        video_path: str,
        dest_path: str,
        scale: float = 2.0,
        fps: float = 24.0,
        crf: int = 16,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Upscales an existing MP4 video using ComfyUI-ReCaVSR 1-step streaming super-resolution."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        if not self.check_node_exists("ReCaVSRLoader") or not self.check_node_exists("ReCaVSRUpscale"):
            return False, "ReCaVSR Nodes (ReCaVSRLoader / ReCaVSRUpscale) fehlen in ComfyUI (ComfyUI-ReCaVSR)."
        if not self.check_node_exists("VHS_LoadVideo") or not self.check_node_exists("SaveVideo"):
            return False, "VHS_LoadVideo oder SaveVideo fehlt in ComfyUI."

        models = self.resolve_recavsr_models()
        if progress_callback:
            progress_callback(10, "ReCaVSR Streaming-Upscaling wird vorbereitet...")

        try:
            uploaded_vid = self.upload_image(video_path)
        except Exception as ex:
            return False, f"Video-Upload für ReCaVSR fehlgeschlagen: {ex}"

        wf = self.build_recavsr_workflow(
            uploaded_video=uploaded_vid,
            model_name=models["model"],
            scale=scale,
            fps=fps,
            crf=crf,
        )
        try:
            prompt_id = self.queue_prompt(wf)
            outputs = self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=1800,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"ReCaVSR Upscaling fehlgeschlagen: {ex}"

        vid_outputs = [
            o for o in (outputs or [])
            if str(o.get("filename", "")).lower().endswith((".mp4", ".webm", ".mov", ".mkv"))
        ]
        if not vid_outputs:
            return False, "ReCaVSR hat keine Ausgabedatei erzeugt."
        try:
            target = vid_outputs[0]
            self.download_file(
                filename=target.get("filename"),
                subfolder=target.get("subfolder", ""),
                folder_type=target.get("type", "output"),
                dest_path=dest_path,
            )
            return True, dest_path
        except Exception as ex:
            return False, f"Download des ReCaVSR Videos fehlgeschlagen: {ex}"

    @staticmethod
    def _extract_combo_choices(node_info: dict, input_name: str) -> List[str]:
        """Extracts COMBO choices from ComfyUI object_info (V1 list or V3 dict schema)."""
        req = node_info.get("input", {}).get("required", {})
        opt = node_info.get("input", {}).get("optional", {})
        spec = req.get(input_name) or opt.get(input_name)
        if not isinstance(spec, list) or not spec:
            return []
        first = spec[0]
        if isinstance(first, list):
            return [str(x) for x in first]
        if first == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
            return [str(x) for x in spec[1].get("options", [])]
        return []

    def resolve_seedvr2_models(self) -> dict:
        """Resolves installed SeedVR2 DiT, VAE, and attention_mode options from ComfyUI."""
        dit_models: List[str] = []
        vae_models: List[str] = []
        attn_modes: List[str] = []
        try:
            dit_info = self._request("/api/object_info/SeedVR2LoadDiTModel", timeout=5)
            node_dit = dit_info.get("SeedVR2LoadDiTModel", {})
            dit_models = self._extract_combo_choices(node_dit, "model")
            attn_modes = self._extract_combo_choices(node_dit, "attention_mode")
        except Exception:
            pass
        try:
            vae_info = self._request("/api/object_info/SeedVR2LoadVAEModel", timeout=5)
            node_vae = vae_info.get("SeedVR2LoadVAEModel", {})
            vae_models = self._extract_combo_choices(node_vae, "model")
        except Exception:
            pass

        dit = None
        dit_preferences = (
            lambda ml: ml == "seedvr2_ema_7b_fp16.safetensors",
            lambda ml: "7b" in ml and "fp16" in ml and "sharp" not in ml and ml.endswith(".safetensors"),
            lambda ml: "7b" in ml and "fp16" in ml and ml.endswith(".safetensors"),
            lambda ml: "3b" in ml and "fp16" in ml and ml.endswith(".safetensors"),
            lambda ml: "7b" in ml,
            lambda ml: "3b" in ml,
            lambda ml: "seedvr2" in ml,
        )
        for pred in dit_preferences:
            for m in dit_models:
                if pred(m.lower()):
                    dit = m
                    break
            if dit:
                break
        if not dit and dit_models:
            dit = dit_models[0]

        vae = None
        for m in vae_models:
            if "ema_vae" in m.lower():
                vae = m
                break
        if not vae and vae_models:
            vae = vae_models[0]

        attn = "sdpa"
        for pref_attn in ("sageattn_2", "sdpa", "flash_attn_2"):
            if pref_attn in attn_modes:
                attn = pref_attn
                break
        if attn_modes and attn not in attn_modes:
            attn = attn_modes[0]

        return {
            "dit": dit,
            "vae": vae,
            "attention_mode": attn,
            "dit_models": dit_models,
            "vae_models": vae_models,
        }

    def upscale_video_seedvr2(
        self,
        video_path: str,
        dest_path: str,
        target_res: str = "2k",
        fps: float = 24.0,
        dit_model: Optional[str] = None,
        blocks_to_swap: int = 4,
        batch_size: int = 5,
        cache_model: bool = False,
        torch_compile: bool = False,
        torch_compile_mode: str = "default",
        vae_tiled: bool = True,
        crf: int = 16,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Upscales an existing MP4 video to 1080p, 2K (1440p), or 4K (2160p) using ComfyUI SeedVR2."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        for req_node in ("SeedVR2LoadDiTModel", "SeedVR2LoadVAEModel", "SeedVR2VideoUpscaler"):
            if not self.check_node_exists(req_node):
                return False, f"SeedVR2 Node '{req_node}' fehlt in ComfyUI (ComfyUI-SeedVR2_VideoUpscaler)."
        if not self.check_node_exists("VHS_LoadVideo") or not self.check_node_exists("VHS_VideoCombine"):
            return False, "VideoHelperSuite (VHS_LoadVideo / VHS_VideoCombine) fehlt in ComfyUI."

        resolved = self.resolve_seedvr2_models()
        chosen_dit = dit_model if (dit_model and dit_model in resolved.get("dit_models", [])) else resolved.get("dit")
        chosen_vae = resolved.get("vae")
        if not chosen_dit or not chosen_vae:
            return False, "SeedVR2 DiT- oder VAE-Modell fehlt in ComfyUI (models/SEEDVR2)."

        from modules.video_stitcher import get_upscale_dimensions
        short_edge, long_edge = get_upscale_dimensions(target_res)
        safe_batch = max(1, int(batch_size))
        temporal_overlap = 2 if safe_batch <= 5 else 4
        # Decoding >=9 full 1080p/2K/4K frames untiled in SeedVR2's 3D VAE spills
        # past 24 GB VRAM into shared system RAM and stalls Phase 3.
        eff_encode_tiled = bool(vae_tiled)
        eff_decode_tiled = bool(vae_tiled) or (safe_batch >= 9)

        if progress_callback:
            progress_callback(10, f"SeedVR2 KI-Upscaling ({target_res.upper()}) wird vorbereitet...")

        try:
            uploaded_vid = self.upload_image(video_path)
        except Exception as ex:
            return False, f"Video-Upload für SeedVR2 fehlgeschlagen: {ex}"

        wf = {
            "1": {
                "class_type": "SeedVR2LoadDiTModel",
                "inputs": {
                    "model": chosen_dit,
                    "device": "cuda:0",
                    "blocks_to_swap": int(blocks_to_swap),
                    "swap_io_components": False,
                    "offload_device": "cpu",
                    "cache_model": bool(cache_model),
                    "attention_mode": resolved.get("attention_mode", "sdpa"),
                },
            },
            "2": {
                "class_type": "SeedVR2LoadVAEModel",
                "inputs": {
                    "model": chosen_vae,
                    "device": "cuda:0",
                    "encode_tiled": eff_encode_tiled,
                    "encode_tile_size": 1024,
                    "encode_tile_overlap": 128,
                    "decode_tiled": eff_decode_tiled,
                    "decode_tile_size": 1024,
                    "decode_tile_overlap": 128,
                    "tile_debug": "false",
                    "offload_device": "cpu",
                    "cache_model": bool(cache_model),
                },
            },
            "3": {
                "class_type": "VHS_LoadVideo",
                "inputs": {
                    "video": uploaded_vid,
                    "force_rate": 0,
                    "custom_width": 0,
                    "custom_height": 0,
                    "frame_load_cap": 0,
                    "skip_first_frames": 0,
                    "select_every_nth": 1,
                },
            },
            "4": {
                "class_type": "SeedVR2VideoUpscaler",
                "inputs": {
                    "image": ["3", 0],
                    "dit": ["1", 0],
                    "vae": ["2", 0],
                    "seed": 42,
                    "resolution": int(short_edge),
                    "max_resolution": int(long_edge),
                    "batch_size": safe_batch,
                    "uniform_batch_size": False,
                    "color_correction": "lab",
                    "temporal_overlap": temporal_overlap,
                    "prepend_frames": 0,
                    "input_noise_scale": 0.0,
                    "latent_noise_scale": 0.0,
                    "offload_device": "cpu",
                    "enable_debug": False,
                },
            },
            "5": {
                "class_type": "VHS_VideoCombine",
                "inputs": {
                    "images": ["4", 0],
                    "audio": ["3", 2],
                    "frame_rate": float(fps),
                    "loop_count": 0,
                    "filename_prefix": "tA_VideoMaker/SeedVR2",
                    "format": "video/h264-mp4",
                    "pix_fmt": "yuv420p",
                    "crf": max(0, min(51, int(crf))),
                    "save_metadata": True,
                    "trim_to_audio": False,
                    "pingpong": False,
                    "save_output": True,
                },
            },
        }

        if torch_compile and self.check_node_exists("SeedVR2TorchCompileSettings"):
            valid_modes = ("default", "reduce-overhead", "max-autotune", "max-autotune-no-cudagraphs")
            eff_mode = str(torch_compile_mode or "default").strip()
            if eff_mode not in valid_modes:
                eff_mode = "default"
            wf["6"] = {
                "class_type": "SeedVR2TorchCompileSettings",
                "inputs": {
                    "backend": "inductor",
                    "mode": eff_mode,
                    "fullgraph": False,
                    "dynamic": False,
                    "dynamo_cache_size_limit": 64,
                    "dynamo_recompile_limit": 128,
                },
            }
            # Attach torch.compile only to DiT (node 1); compiling the 3D VAE decoder
            # causes severe slowdowns (~26s/batch) with tiled decoding.
            wf["1"]["inputs"]["torch_compile_args"] = ["6", 0]

        try:
            prompt_id = self.queue_prompt(wf)
            outputs = self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=3600,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"SeedVR2 Upscaling fehlgeschlagen: {ex}"

        vid_outputs = [
            o for o in outputs
            if str(o.get("filename", "")).lower().endswith((".mp4", ".webm", ".mov", ".mkv"))
        ]
        if not vid_outputs:
            return False, "SeedVR2 hat keine Ausgabedatei erzeugt."

        target = vid_outputs[0]
        try:
            self.download_file(
                filename=target.get("filename"),
                subfolder=target.get("subfolder", ""),
                folder_type=target.get("type", "output"),
                dest_path=dest_path,
            )
            return True, dest_path
        except Exception as ex:
            return False, f"Download des SeedVR2 Videos fehlgeschlagen: {ex}"

    # ------------------------------------------------------------------
    # OBVPM Timeline (Seamless Latent-Chained MiniMax H3 Scenes)
    # ------------------------------------------------------------------
    # Strictly read-only / API-driven against official node inputs:
    # never patches or modifies any third-party custom node.

    TRITANT_SESSION_PATCH_NODES = frozenset({
        "MiniMaxH3MotionContextRAM",
        "MiniMaxH3MotionContextDiskJoin",
        "MiniMaxH3MotionContextDiskFinalDecode",
        "MiniMaxH3Extender",
    })

    OBVPM_SUBDIR = "_obvpm"

    def resolve_obvpm_base_folder(self, project: str) -> str:
        """Returns the ComfyUI output-relative base_folder for an OBVPM project.

        New projects are grouped under '_obvpm/<project>' so they do not clutter the
        top level of ComfyUI's output (image) directory. Existing legacy projects that
        still live at '<output>/<project>' keep working for resume/export.
        """
        raw = str(project or "obvpm_film01").replace("\\", "/").strip().strip("/")
        if raw.startswith(f"{self.OBVPM_SUBDIR}/"):
            raw = raw[len(self.OBVPM_SUBDIR) + 1:]
        safe = re.sub(r"[^a-zA-Z0-9_\-]", "_", raw).strip("_") or "obvpm_film01"
        try:
            c_out = self.get_comfy_output_dir()
            if c_out:
                legacy_dir = os.path.join(c_out, safe)
                grouped_dir = os.path.join(c_out, self.OBVPM_SUBDIR, safe)
                if os.path.isdir(legacy_dir) and not os.path.isdir(grouped_dir):
                    return safe
        except Exception:
            pass
        return f"{self.OBVPM_SUBDIR}/{safe}"

    def check_obvpm_session_conflicts(self) -> dict:
        """Read-only check of ComfyUI's in-memory /history for tritant extender nodes run in this session."""
        history = None
        history_checked = False
        for endpoint in ("/api/history?max_items=200", "/api/history"):
            try:
                resp = self._request(endpoint, timeout=5)
                if isinstance(resp, dict):
                    history = resp
                    history_checked = True
                    break
            except Exception:
                continue

        matched: set[str] = set()
        entry_count = 0
        if isinstance(history, dict):
            entry_count = len(history)
            for item in history.values():
                if not isinstance(item, dict):
                    continue
                prompt_tuple = item.get("prompt")
                graph = None
                if isinstance(prompt_tuple, (list, tuple)) and len(prompt_tuple) >= 3 and isinstance(prompt_tuple[2], dict):
                    graph = prompt_tuple[2]
                elif isinstance(prompt_tuple, dict):
                    graph = prompt_tuple
                if not isinstance(graph, dict):
                    continue
                for node in graph.values():
                    if not isinstance(node, dict):
                        continue
                    ctype = str(node.get("class_type") or "").strip()
                    if ctype in self.TRITANT_SESSION_PATCH_NODES:
                        matched.add(ctype)

        return {
            "restart_required": bool(matched),
            "matched_nodes": sorted(matched),
            "history_checked": history_checked,
            "history_entries": entry_count,
        }

    def check_obvpm_prerequisites(self, configured_comfy_dir: str = "") -> dict:
        """Checks whether comfyui-obvpm, comfyui-obvpm-timeline, and core H3 nodes are active, plus conflict hints."""
        is_en = str(self.lang or "de").lower().startswith("en")
        required_nodes = [
            "ImageOptionalGate (obvpm)",
            "H3Timeline",
            "H3MCtxApplyPins",
            "H3TrimAndSaveVideoWithMCtx",
            "MiniMaxH3ReferenceToVideo",
            "SamplerCustomAdvanced",
            "VAEDecode",
            "VAEDecodeAudio",
        ]
        missing = [n for n in required_nodes if not self.check_node_exists(n)]
        missing_packs = []
        if "ImageOptionalGate (obvpm)" in missing:
            missing_packs.append("comfyui-obvpm")
        if any(n in missing for n in ("H3Timeline", "H3MCtxApplyPins", "H3TrimAndSaveVideoWithMCtx")):
            missing_packs.append("comfyui-obvpm-timeline")
        has_result_preview = self.check_node_exists("H3ResultPreview")
        has_vram_headroom = self.check_node_exists("H3VramHeadroom")
        has_upscaler = self.check_node_exists("MinimaxH3LatentUpscaler3D")
        has_temporal_upscaler = self.check_node_exists("MiniMaxH3TemporalUpscaler")
        has_pdd_acc = self.check_node_exists("MiniMaxH3PDDAccApply")
        pdd_acc_files: List[str] = []
        if has_pdd_acc:
            try:
                pdd_schema = self._get_pdd_acc_node_info()
                pdd_param, pdd_opts = self._extract_pdd_acc_file_options(pdd_schema)
                if pdd_param:
                    pdd_acc_files = pdd_opts
            except Exception:
                pass
        session_conflict = self.check_obvpm_session_conflicts()

        conflicts = []
        cn_path = self.get_custom_nodes_path(configured_comfy_dir)
        if cn_path and os.path.isdir(cn_path):
            try:
                entries_low = {f.lower(): f for f in os.listdir(cn_path)}
            except Exception:
                entries_low = {}
            for key, sev, title, msg_de, msg_en in (
                (
                    "comfyui-minimax-h3-extend",
                    "error",
                    "ComfyUI-MiniMax-H3-Extend (kat3ri)",
                    "Konflikt mit OBVPM Timeline: Patcht H3-Core-Funktionen (Farbsprünge an Übergängen). Bitte deaktivieren.",
                    "Conflict with OBVPM Timeline: Patches H3 core functions (color shifts at joins). Please disable.",
                ),
                (
                    "comfyui_minimax_h3_extender",
                    "warning",
                    "ComfyUI_MiniMax_H3_Extender (tritant)",
                    "tA-Studio-Cockpit nutzt dieses Pack selbst nicht. Nur relevant bei direkter Nutzung in ComfyUI — danach vor OBVPM Timeline bitte ComfyUI neu starten.",
                    "tA-Studio-Cockpit does not use this pack itself. Only relevant if run directly in ComfyUI — please restart ComfyUI before using OBVPM Timeline afterwards.",
                ),
            ):
                if key in entries_low:
                    conflicts.append({
                        "folder": entries_low[key],
                        "severity": sev,
                        "title": title,
                        "message": msg_en if is_en else msg_de,
                    })

        return {
            "ok": len(missing) == 0,
            "missing_nodes": missing,
            "missing_packs": missing_packs,
            "has_result_preview": has_result_preview,
            "has_vram_headroom": has_vram_headroom,
            "has_latent_upscaler": has_upscaler,
            "has_temporal_upscaler": has_temporal_upscaler,
            "has_pdd_acc": has_pdd_acc,
            "pdd_acc_files": pdd_acc_files,
            "conflicts": conflicts,
            "session_conflict": session_conflict,
        }

    def _get_pdd_acc_node_info(self) -> dict:
        """Fetches live /object_info/MiniMaxH3PDDAccApply schema from ComfyUI."""
        try:
            data = self._obvpm_http_json("GET", "/api/object_info/MiniMaxH3PDDAccApply", timeout=6.0)
            if isinstance(data, dict) and isinstance(data.get("MiniMaxH3PDDAccApply"), dict):
                return data["MiniMaxH3PDDAccApply"]
        except Exception:
            pass
        return {}

    @staticmethod
    def _extract_pdd_acc_file_options(node_info: dict) -> Tuple[str, List[str]]:
        """Extracts the combo parameter name and available PDD-Acc filenames from node schema."""
        if not isinstance(node_info, dict):
            return "", []
        inp = node_info.get("input") or {}
        merged: List[Tuple[str, object]] = []
        for grp in ("required", "optional"):
            sec = inp.get(grp)
            if isinstance(sec, dict):
                merged.extend(sec.items())
        preferred_names = ("pdd_file", "pdd_acc", "pdd_path", "lora_name", "acc_file", "file")
        weight_exts = (".safetensors", ".pt", ".pth", ".ckpt", ".bin")
        for pname in preferred_names:
            for k, spec in merged:
                if k.lower() == pname and isinstance(spec, (list, tuple)) and spec and isinstance(spec[0], list):
                    return k, [str(v) for v in spec[0] if str(v).strip() and str(v).strip().lower() != "none" and str(v).strip().lower().endswith(weight_exts)]
        for k, spec in merged:
            kl = k.lower()
            if ("pdd" in kl or "acc" in kl or "file" in kl) and isinstance(spec, (list, tuple)) and spec and isinstance(spec[0], list):
                return k, [str(v) for v in spec[0] if str(v).strip() and str(v).strip().lower() != "none" and str(v).strip().lower().endswith(weight_exts)]
        return "", []

    def resolve_obvpm_pdd_acc(self, unet_name: str, prefer_family: str = "") -> Optional[dict]:
        """Resolves live MiniMaxH3PDDAccApply config matching the chosen UNet family."""
        if not self.check_node_exists("MiniMaxH3PDDAccApply"):
            return None
        info = self._get_pdd_acc_node_info()
        if not info:
            return None
        param_name, files = self._extract_pdd_acc_file_options(info)
        if not param_name or not files:
            print("[OBVPM] MiniMaxH3PDDAccApply aktiv, aber keine PDD-Acc-Datei in ComfyUI/models/pdd_acc/ gefunden.")
            return None

        fam_override = str(prefer_family or "").strip().lower()
        u_low = os.path.basename(str(unet_name or "")).lower()
        if fam_override == "fl2va":
            is_fl2v = True
        elif fam_override == "ref2va":
            is_fl2v = False
        else:
            is_fl2v = ("fl2v" in u_low or "fl2va" in u_low) and "hybrid" not in u_low
        if is_fl2v:
            cands = [
                "minimax_h3_fl2va_pdd_acc_8step_comfyui.safetensors",
                "MiniMax-H3-FL2VA-Acc-8Step.safetensors",
                "fl2va",
                "fl2v",
            ]
        else:
            cands = [
                "minimax_h3_ref2va_pdd_acc_8step_comfyui.safetensors",
                "MiniMax-H3-Ref2VA-Acc-8Step.safetensors",
                "ref2va",
                "ref2v",
            ]
        chosen_file = None
        for cand in cands:
            c_low = cand.lower()
            for f in files:
                fb = os.path.basename(f).lower()
                if fb == c_low or (c_low in fb and ("acc" in fb or "pdd" in fb)):
                    chosen_file = f
                    break
            if chosen_file:
                break
        if not chosen_file:
            print(f"[OBVPM] Keine passende PDD-Acc-Datei für UNet '{os.path.basename(unet_name)}' gefunden (verfügbar: {files}).")
            return None

        outputs = info.get("output") or []
        model_idx = 0
        sigmas_idx = 1
        if isinstance(outputs, list):
            for i, out_t in enumerate(outputs):
                if str(out_t).upper() == "MODEL":
                    model_idx = i
                elif str(out_t).upper() == "SIGMAS":
                    sigmas_idx = i
        inp = info.get("input") or {}
        req = inp.get("required") if isinstance(inp.get("required"), dict) else {}
        opt = inp.get("optional") if isinstance(inp.get("optional"), dict) else {}
        all_inputs = {**opt, **req}
        return {
            "param_name": param_name,
            "file": chosen_file,
            "model_idx": model_idx,
            "sigmas_idx": sigmas_idx,
            "all_inputs": all_inputs,
            "available_files": list(files),
        }

    def _execute_with_pdd_acc_retry(
        self,
        wf: dict,
        timeout: int = 2400,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> list:
        """Queues wf and retries once with the opposite PDD-Acc family if ComfyUI reports a trunk mismatch."""
        prompt_id = self.queue_prompt(wf)
        try:
            return self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=timeout,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            msg_low = str(ex or "").lower()
            real_family = ""
            if "ref2va distill" in msg_low and "fl2va trunk" in msg_low:
                real_family = "fl2va"
            elif "fl2va distill" in msg_low and "ref2va trunk" in msg_low:
                real_family = "ref2va"
            if not real_family:
                raise
            pdd_node = next(
                (n for n in wf.values() if isinstance(n, dict) and n.get("class_type") == "MiniMaxH3PDDAccApply"),
                None,
            )
            alt_cfg = self.resolve_obvpm_pdd_acc("", prefer_family=real_family) if pdd_node else None
            if not pdd_node or not alt_cfg:
                raise
            param_name = alt_cfg["param_name"]
            old_file = (pdd_node.get("inputs") or {}).get(param_name)
            if old_file == alt_cfg["file"]:
                raise
            pdd_node.setdefault("inputs", {})[param_name] = alt_cfg["file"]
            print(
                f"[H3SC] PDD-Acc Trunk-Mismatch erkannt ({old_file} != {real_family}) "
                f"— automatischer Retry mit '{alt_cfg['file']}'."
            )
            if progress_callback:
                progress_callback(12, f"PDD-Acc Mismatch korrigiert — Retry mit {alt_cfg['file']}...")
            retry_pid = self.queue_prompt(wf)
            return self.wait_for_completion(
                prompt_id=retry_pid,
                timeout=timeout,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )

    def resolve_obvpm_turbo_lora(
        self,
        resolved: dict,
        prefer_4step: bool = True,
        unet_name: str = "",
    ) -> Tuple[bool, str, int, str]:
        """Selects the best installed Turbo LoRA matching the chosen OBVPM UNet family.

        Prevents mixing FL2V Turbo LoRAs onto Ref2VA UNets (or vice versa).
        Returns (use_lora, lora_name, steps, sampler_name).
        """
        avail_models = self.get_available_models() or {}
        loras = avail_models.get("loras") or []
        u_low = os.path.basename(str(unet_name or resolved.get("unet") or "")).lower()
        is_hybrid = "hybrid" in u_low
        is_ref_unet = ("ref2v" in u_low or "ref2va" in u_low) and not is_hybrid
        is_fl2v_unet = ("fl2v" in u_low or "fl2va" in u_low) and not is_hybrid

        def _find_lora(candidates: List[str]) -> Optional[str]:
            for cand in candidates:
                c_low = cand.lower()
                for avail in loras:
                    if os.path.basename(avail).lower() == c_low or c_low in avail.lower():
                        return avail
            return None

        ref_4step_cands = [
            "minimax_h3_ref2v_turbo_fusion_4step_v1.0_lite_r32_pruned_comfyui.safetensors",
            "minimax_h3_ref2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors",
            "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors",
            "minimax_h3_ref2v_lightx2v_turbo_4step_v0.1_resized_avg_rank_20_bf16.safetensors",
            "minimax_h3_turbo_4step_comfyui_pruned.safetensors",
            "minimax_h3_DMAD_4step_full_lora_avg_rank_39_bf16.safetensors",
        ]
        ref_8step_cands = [
            "minimax_h3_ref2v_turbo_8step_comfyui",
            "minimax_h3_ref2va_turbo_8step_comfyui",
        ]
        fl2v_8step_cands = [
            "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors",
            "minimax_h3_fl2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors",
            "minimax_h3_fl2v_turbo_8step",
        ]

        if is_ref_unet:
            if prefer_4step:
                hit4 = _find_lora(ref_4step_cands)
                if hit4:
                    return True, hit4, 4, "euler"
            # Do NOT load non-ComfyUI Acc/PDD LoRAs (0 patches attached) or FL2V LoRAs onto Ref2VA UNets.
            hit8 = _find_lora(ref_8step_cands)
            if hit8:
                return True, hit8, 8, "res_multistep"
            print(
                "[OBVPM] Keine ComfyUI-kompatible Ref2VA-8-Step-LoRA gefunden "
                "(z. B. Ref2VA-Acc-8Step benötigt einen speziellen Loader). "
                "Nutze 20 Steps ohne LoRA für saubere Qualität."
            )
            return False, "None", 20, "res_multistep"

        if is_fl2v_unet:
            if resolved.get("is_8step_unet"):
                return False, "None", 8, "res_multistep"
            hit_fl2v = _find_lora(fl2v_8step_cands)
            if hit_fl2v:
                return True, hit_fl2v, 8, "res_multistep"
            chosen_lora = resolved.get("lora", "None")
            if chosen_lora and chosen_lora != "None" and "ref2v" not in os.path.basename(chosen_lora).lower():
                return True, chosen_lora, 8, "res_multistep"
            return False, "None", 20, "res_multistep"

        # Hybrid / unknown UNet family
        if prefer_4step:
            hit = _find_lora(ref_4step_cands)
            if hit:
                return True, hit, 4, "euler"
        chosen_lora = resolved.get("lora", "None")
        if resolved.get("is_8step_unet"):
            return False, "None", 8, "res_multistep"
        if chosen_lora and chosen_lora != "None":
            return True, chosen_lora, 8, "res_multistep"
        return False, "None", 20, "res_multistep"

    def resolve_obvpm_unet(self, resolved: dict, image_mode: str = "reference") -> str:
        """Prefers Ref2VA for reference-chained scenes and FL2VA for I2V root scenes."""
        avail_models = self.get_available_models() or {}
        unets = avail_models.get("unets") or []
        norm_mode = _normalize_image_mode(image_mode)
        if norm_mode == "reference":
            preferred = [
                "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
                "MiniMax_H3_Ref2VA_pruned_int8_convrot.safetensors",
                "minimax_h3_hybrid_fl2va_ref2va_b30-49-int8.safetensors",
                "minimax_h3_ref2va_bf16.safetensors",
            ]
        else:
            preferred = [
                "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
                "MiniMax_H3_FL2VA_pruned_int8_convrot.safetensors",
                "minimax_h3_fl2va_bf16.safetensors",
            ]
        for cand in preferred:
            c_low = cand.lower()
            for avail in unets:
                if os.path.basename(avail).lower() == c_low:
                    return avail
        return resolved["unet"]

    def _obvpm_http_json(self, method: str, path: str, payload: Optional[dict] = None, timeout: float = 30.0) -> dict:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
            method=method,
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return json.loads(raw.decode("utf-8")) if raw else {}

    def build_obvpm_timeline_clip_workflow(
        self,
        project: str,
        prompt: str,
        duration_seconds: float = 8.0,
        width: int = 960,
        height: int = 544,
        seed: int = 424242,
        sequence: Optional[List[str]] = None,
        overlap_window: int = 39,
        ref_image_names: Optional[List[str]] = None,
        first_frame_name: Optional[str] = None,
        last_frame_name: Optional[str] = None,
        audio_ref_name: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        prefer_4step: bool = True,
        use_pdd_acc: bool = False,
        h3_temporal_desmear: bool = False,
        plato_key: str = "",
        image_mode: str = "reference",
        crf: int = 19,
        vram_headroom_gb: float = 2.0,
        filename_prefix: str = "clip",
        audio_is_override: bool = False,
        prev_had_audio: bool = False,
        refpacks: Optional[List[dict]] = None,
    ) -> dict:
        """Builds a minimal native ComfyUI API workflow for a single OBVPM Timeline clip.

        Requires comfyui-obvpm-timeline + comfyui-obvpm (checked by H3Timeline compat.require())
        + ComfyUI core MiniMax H3 nodes (no dependency on rgthree, KJNodes, Spectrum, or PixaromaRunTimer).
        Uses MiniMaxH3ImageToVideo for Root scenes when image_mode='first_frame' (without audio ref).
        """
        safe_seq = [str(s).replace("\\", "/").strip() for s in (sequence or []) if str(s).strip()]
        clean_refs = [r for r in (ref_image_names or []) if r][:4]
        i2v_first = first_frame_name or (clean_refs[0] if (not last_frame_name and clean_refs) else None)
        i2v_last = last_frame_name or (clean_refs[1] if (not first_frame_name and not last_frame_name and len(clean_refs) >= 2) else None)
        use_i2v_root = (
            (not safe_seq)
            and _normalize_image_mode(image_mode) == "first_frame"
            and (not audio_ref_name)
            and bool(i2v_first or i2v_last)
            and self.check_node_exists("MiniMaxH3ImageToVideo")
        )
        effective_mode = "first_frame" if use_i2v_root else "reference"

        resolved = self.resolve_minimax_models(plato_key=plato_key)
        chosen_unet = self.resolve_obvpm_unet(resolved, image_mode=effective_mode)
        chosen_clip = resolved["clip"]
        chosen_vae = resolved["vae"]
        chosen_audio_vae = resolved["audio_vae"]

        pdd_cfg: Optional[dict] = None
        mode_low = (turbo_mode or "").strip().lower()
        if not turbo or mode_low == "quality":
            use_turbo_lora, chosen_lora, steps, sampler_name = False, "None", 20, "res_multistep"
        elif use_pdd_acc or mode_low == "pdd_acc":
            pdd_cfg = self.resolve_obvpm_pdd_acc(chosen_unet)
            if pdd_cfg:
                use_turbo_lora, chosen_lora, steps, sampler_name = False, pdd_cfg["file"], 8, "euler"
            else:
                use_turbo_lora, chosen_lora, steps, sampler_name = self.resolve_obvpm_turbo_lora(
                    resolved, prefer_4step=prefer_4step or mode_low == "turbo_4step", unet_name=chosen_unet
                )
        elif mode_low == "pika_flex":
            use_turbo_lora, chosen_lora, steps = self._resolve_turbo_config(
                resolved, turbo=True, turbo_mode="pika_flex"
            )
            sampler_name = "res_multistep"
        else:
            use_turbo_lora, chosen_lora, steps, sampler_name = self.resolve_obvpm_turbo_lora(
                resolved, prefer_4step=prefer_4step or mode_low == "turbo_4step", unet_name=chosen_unet
            )

        accel_desc = (
            f"pdd_acc={os.path.basename(pdd_cfg['file'])}"
            if pdd_cfg
            else f"lora={os.path.basename(chosen_lora) if use_turbo_lora else 'None'}"
        )
        print(
            f"[OBVPM] {filename_prefix} ({'Root I2V' if use_i2v_root else ('Extend Ref2V' if safe_seq else 'Root Ref2V')}): "
            f"unet={os.path.basename(chosen_unet)} {accel_desc} "
            f"steps={steps} sampler={sampler_name}"
        )

        w = max(256, (int(width) // 32) * 32)
        h = max(256, (int(height) // 32) * 32)
        safe_dur = max(2.0, min(20.0, float(duration_seconds or 8.0)))
        pin_state = (
            json.dumps({
                "source": safe_seq[-1],
                "role": "extend",
                "window": str(max(5, int(overlap_window or 39))),
                "mode": "masked",
            })
            if safe_seq
            else ""
        )

        wf: dict = {
            "unet": {
                "class_type": "UNETLoader",
                "inputs": {"unet_name": chosen_unet, "weight_dtype": "default"},
            },
            "clip": {
                "class_type": "CLIPLoader",
                "inputs": {"clip_name": chosen_clip, "type": "minimax", "device": "default"},
            },
            "vae_vid": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": chosen_vae},
            },
            "vae_aud": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": chosen_audio_vae},
            },
            "timeline": {
                "class_type": "H3Timeline",
                "inputs": {
                    "sequence": "\n".join(safe_seq),
                    "base_folder": self.resolve_obvpm_base_folder(project),
                    "preview_filename": "obvpm_h3_preview",
                    "export_filename_prefix": "export",
                    "crf": int(crf),
                    "auto_add": False,
                    "pin_state": pin_state,
                    "restore_groups": "[restore]",
                    "skip_restore_nodes": "[skip]",
                    "snap_cuts_to_grid": True,
                    "level_lock": True,
                    "level_lock_frames": 12,
                    "level_lock_flicker": True,
                    "crossfade": True,
                    "crossfade_frames": 0,
                    "audio_declick": False,
                    "level_lock_local": True,
                    "duration_seconds": safe_dur,
                    "upscaling": False,
                },
            },
        }

        model_out = ["unet", 0]
        if use_turbo_lora and chosen_lora and chosen_lora != "None":
            if self.check_node_exists("LoraLoaderModelOnly"):
                wf["turbo_lora"] = {
                    "class_type": "LoraLoaderModelOnly",
                    "inputs": {
                        "model": model_out,
                        "lora_name": chosen_lora,
                        "strength_model": 1.0,
                    },
                }
                model_out = ["turbo_lora", 0]
            else:
                wf["turbo_lora"] = {
                    "class_type": "LoraLoader",
                    "inputs": {
                        "model": model_out,
                        "clip": ["clip", 0],
                        "lora_name": chosen_lora,
                        "strength_model": 1.0,
                        "strength_clip": 1.0,
                    },
                }
                model_out = ["turbo_lora", 0]

        clip_out = self._inject_h3_plato_key_patch(wf, ["clip", 0], plato_key=plato_key)

        sigma_node = (
            "MiniMaxH3SigmaShift"
            if self.check_node_exists("MiniMaxH3SigmaShift")
            else ("ModelSamplingMiniMaxH3" if self.check_node_exists("ModelSamplingMiniMaxH3") else None)
        )
        if sigma_node:
            wf["sigma_shift"] = {
                "class_type": sigma_node,
                "inputs": {
                    "model": model_out,
                    "shift_video": 12.0,
                    "shift_audio": 3.0,
                },
            }
            model_out = ["sigma_shift", 0]

        model_before_pdd = model_out
        pdd_sigmas_ref: Optional[list] = None
        if pdd_cfg:
            pdd_inputs = {
                "model": model_out,
                pdd_cfg["param_name"]: pdd_cfg["file"],
            }
            ai = pdd_cfg.get("all_inputs") or {}
            if "nfe" in ai:
                spec_nfe = ai["nfe"]
                if isinstance(spec_nfe, (list, tuple)) and spec_nfe and isinstance(spec_nfe[0], list):
                    opts = spec_nfe[0]
                    if "8" in opts:
                        pdd_inputs["nfe"] = "8"
                    elif 8 in opts:
                        pdd_inputs["nfe"] = 8
                    elif opts:
                        pdd_inputs["nfe"] = opts[0]
                else:
                    pdd_inputs["nfe"] = "8"
            if "partition" in ai:
                pdd_inputs["partition"] = ""
            if "lora_strength" in ai:
                pdd_inputs["lora_strength"] = 1.0
            if "head_strength" in ai:
                pdd_inputs["head_strength"] = 1.0
            if "on_off_grid" in ai:
                spec = ai["on_off_grid"]
                if isinstance(spec, (list, tuple)) and spec and isinstance(spec[0], list) and spec[0]:
                    pdd_inputs["on_off_grid"] = "clamp" if "clamp" in spec[0] else spec[0][0]
            if "enabled" in ai:
                pdd_inputs["enabled"] = True
            wf["pdd_acc"] = {
                "class_type": "MiniMaxH3PDDAccApply",
                "inputs": pdd_inputs,
            }
            model_out = ["pdd_acc", pdd_cfg["model_idx"]]
            pdd_sigmas_ref = ["pdd_acc", pdd_cfg["sigmas_idx"]]

        if vram_headroom_gb and float(vram_headroom_gb) > 0 and self.check_node_exists("H3VramHeadroom"):
            wf["vram_headroom"] = {
                "class_type": "H3VramHeadroom",
                "inputs": {
                    "model": model_out,
                    "enabled": True,
                    "headroom_gb": float(vram_headroom_gb),
                    "count_guides": True,
                },
            }
            model_out = ["vram_headroom", 0]

        cond_out = ["r2v", 0]
        lat_out = ["r2v", 1]
        vae_vid_out = ["vae_vid", 0]
        use_add_guide_audio = bool(
            (not use_i2v_root)
            and (not refpacks)
            and audio_ref_name
            and self.check_node_exists("MiniMaxH3AddGuide")
            and (self.check_node_exists("LoadAudio") or self.check_node_exists("VHS_LoadAudio"))
        )
        if refpacks:
            model_out, cond_out, _neg_rp, lat_out, vae_vid_out = self._attach_refpacks_to_h3_workflow(
                wf=wf,
                model_out=model_out,
                clip_out=clip_out,
                vae_out=["vae_vid", 0],
                refpacks=refpacks,
                prompt=prompt or "Cinematic continuous shot, natural lighting, expressive motion.",
                width=w,
                height=h,
                length=["timeline", 1],
                generation_mode="Video",
                node_prefix="obvpm_rp",
            )
            if audio_ref_name and self.check_node_exists("MiniMaxH3AddGuide") and (self.check_node_exists("LoadAudio") or self.check_node_exists("VHS_LoadAudio")):
                if self.check_node_exists("LoadAudio"):
                    wf["ref_audio_0"] = {"class_type": "LoadAudio", "inputs": {"audio": audio_ref_name}}
                elif self.check_node_exists("VHS_LoadAudio"):
                    wf["ref_audio_0"] = {"class_type": "VHS_LoadAudio", "inputs": {"audio_file": audio_ref_name}}
                if "ref_audio_0" in wf:
                    ov_fr = max(5, int(overlap_window or 39))
                    guide_frame_idx = (
                        max(0, min(ov_fr, max(0, int(safe_dur * 24) - 24)))
                        if (audio_is_override and safe_seq)
                        else 0
                    )
                    wf["add_guide_audio"] = {
                        "class_type": "MiniMaxH3AddGuide",
                        "inputs": {
                            "positive": cond_out,
                            "audio_vae": ["vae_aud", 0],
                            "latent": lat_out,
                            "audio": ["ref_audio_0", 0],
                            "frame_idx": guide_frame_idx,
                        },
                    }
                    cond_out = ["add_guide_audio", 0]
        elif use_i2v_root:
            i2v_inputs = {
                "prompt": prompt or "Cinematic continuous shot, natural lighting, expressive motion.",
                "width": w,
                "height": h,
                "length": ["timeline", 1],
                "clip": clip_out,
                "vae": ["vae_vid", 0],
            }
            if i2v_first:
                wf["i2v_first_img"] = {"class_type": "LoadImage", "inputs": {"image": i2v_first}}
                i2v_inputs["first_frame"] = ["i2v_first_img", 0]
            if i2v_last:
                wf["i2v_last_img"] = {"class_type": "LoadImage", "inputs": {"image": i2v_last}}
                i2v_inputs["last_frame"] = ["i2v_last_img", 0]
            wf["r2v"] = {
                "class_type": "MiniMaxH3ImageToVideo",
                "inputs": i2v_inputs,
            }
        else:
            ref_inputs = {
                "prompt": prompt or "Cinematic continuous shot, natural lighting, expressive motion.",
                "width": w,
                "height": h,
                "length": ["timeline", 1],
                "ref_image_size": "match",
                "clip": clip_out,
                "vae": ["vae_vid", 0],
                "audio_vae": ["vae_aud", 0],
            }
            for r_idx, img_name in enumerate(clean_refs):
                nid = f"ref_img_{r_idx}"
                wf[nid] = {
                    "class_type": "LoadImage",
                    "inputs": {"image": img_name},
                }
                ref_inputs[f"ref_images.ref_image_{r_idx}"] = [nid, 0]

            if audio_ref_name:
                if self.check_node_exists("LoadAudio"):
                    wf["ref_audio_0"] = {"class_type": "LoadAudio", "inputs": {"audio": audio_ref_name}}
                elif self.check_node_exists("VHS_LoadAudio"):
                    wf["ref_audio_0"] = {"class_type": "VHS_LoadAudio", "inputs": {"audio_file": audio_ref_name}}
                if "ref_audio_0" in wf and not use_add_guide_audio:
                    ref_inputs["ref_audios.ref_audio_0"] = ["ref_audio_0", 0]

            wf["r2v"] = {
                "class_type": "MiniMaxH3ReferenceToVideo",
                "inputs": ref_inputs,
            }

            if use_add_guide_audio and "ref_audio_0" in wf:
                ov_fr = max(5, int(overlap_window or 39))
                guide_frame_idx = (
                    max(0, min(ov_fr, max(0, int(safe_dur * 24) - 24)))
                    if (audio_is_override and safe_seq)
                    else 0
                )
                wf["add_guide_audio"] = {
                    "class_type": "MiniMaxH3AddGuide",
                    "inputs": {
                        "positive": ["r2v", 0],
                        "audio_vae": ["vae_aud", 0],
                        "latent": ["r2v", 1],
                        "audio": ["ref_audio_0", 0],
                        "frame_idx": guide_frame_idx,
                    },
                }
                cond_out = ["add_guide_audio", 0]
                print(f"[OBVPM] {filename_prefix}: Audio frame-genau verankert via MiniMaxH3AddGuide (frame_idx={guide_frame_idx}, override={audio_is_override})")

        ov_ticks = int(round(max(5, int(overlap_window or 39)) * (5.0 / 3.0)))
        audio_feather = (
            min(64, max(8, int(ov_ticks * 0.85)))
            if (prev_had_audio and not audio_ref_name and safe_seq)
            else 8
        )
        if audio_feather > 8:
            print(f"[OBVPM] {filename_prefix}: Vorherige Szene hatte Audio -> masked_audio_feather={audio_feather} Ticks (weicher Audio-Ausklang statt hartem Sprach-Anker)")

        wf["apply_pins"] = {
            "class_type": "H3MCtxApplyPins",
            "inputs": {
                "snap_window_down_to_available": True,
                "freeze_audio": False,
                "masked_audio_feather": audio_feather,
                "audio_denoise": 0.0,
                "video_vae": vae_vid_out,
                "audio_vae": ["vae_aud", 0],
                "conditioning": cond_out,
                "latent": lat_out,
                "pin_specs": ["timeline", 0],
            },
        }

        wf["noise"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": int(seed)}}
        wf["guider"] = {
            "class_type": "BasicGuider",
            "inputs": {"model": model_out, "conditioning": ["apply_pins", 0]},
        }
        wf["sampler_select"] = {
            "class_type": "KSamplerSelect",
            "inputs": {"sampler_name": sampler_name},
        }
        if pdd_sigmas_ref:
            sigmas_input = pdd_sigmas_ref
        else:
            wf["scheduler"] = {
                "class_type": "BasicScheduler",
                "inputs": {
                    "model": model_out,
                    "scheduler": "simple",
                    "steps": int(steps),
                    "denoise": 1.0,
                },
            }
            sigmas_input = ["scheduler", 0]
        wf["sampler"] = {
            "class_type": "SamplerCustomAdvanced",
            "inputs": {
                "noise": ["noise", 0],
                "guider": ["guider", 0],
                "sampler": ["sampler_select", 0],
                "sigmas": sigmas_input,
                "latent_image": ["apply_pins", 1],
            },
        }
        tu_enabled = False
        tu_ckpt = ""
        if h3_temporal_desmear and all(
            self.check_node_exists(n)
            for n in (
                "MiniMaxH3TemporalUpscaler",
                "MiniMaxH3CropMotionWindow",
                "MiniMaxH3UpscaleSchedule",
                "MiniMaxH3MergeMotionWindow",
                "MiniMaxH3TemporalVAEDecode",
            )
        ):
            try:
                tu_info = self._request("/api/object_info/MiniMaxH3TemporalUpscaler", timeout=5)
                tu_node = tu_info.get("MiniMaxH3TemporalUpscaler", {}) if isinstance(tu_info, dict) else {}
                tu_opts = self._extract_combo_choices(tu_node, "checkpoint")
                for pref in ("minimax_h3_temporal_upscaler_4x_desmear_v2_bf16.safetensors", "desmear_v2", "temporal_upscaler"):
                    hit = next((o for o in tu_opts if pref.lower() in o.lower()), "")
                    if hit:
                        tu_ckpt = hit
                        break
                if not tu_ckpt and tu_opts:
                    tu_ckpt = tu_opts[0]
            except Exception as ex:
                print(f"[OBVPM] Temporal Upscaler Schema-Abfrage fehlgeschlagen: {ex}")
            if tu_ckpt:
                tu_enabled = True
                print(f"[OBVPM] {filename_prefix}: H3 Temporal De-Smear v2 AKTIV (checkpoint={tu_ckpt}, motion_mode=auto_adaptive_4x)")
            else:
                print(f"[OBVPM] {filename_prefix}: H3 Temporal De-Smear v2 uebersprungen (kein Checkpoint in models/h3_temporal_models/).")

        if tu_enabled:
            # Use pre-PDD model for Pass 2 so PDD's 8-step head bank is not invoked on the 2-step tail.
            tu_model = model_before_pdd if pdd_cfg else model_out
            wf["tu_up"] = {
                "class_type": "MiniMaxH3TemporalUpscaler",
                "inputs": {
                    "samples": ["sampler", 1],
                    "conditioning": ["apply_pins", 0],
                    "checkpoint": tu_ckpt,
                    "motion_mode": "auto_adaptive_4x (1x/2x/3x/4x)",
                    "spatial_scale": 1.0,
                },
            }
            wf["tu_crop"] = {
                "class_type": "MiniMaxH3CropMotionWindow",
                "inputs": {
                    "samples": ["tu_up", 0],
                    "conditioning": ["tu_up", 1],
                    "handle_blocks": 1,
                },
            }
            wf["tu_guider"] = {
                "class_type": "BasicGuider",
                "inputs": {"model": tu_model, "conditioning": ["tu_crop", 1]},
            }
            wf["tu_sigmas"] = {
                "class_type": "MiniMaxH3UpscaleSchedule",
                "inputs": {
                    "model": tu_model,
                    "scheduler": "distilled_2step",
                    "total_steps": 12,
                    "inject": 0.42,
                    "skip_if_unmasked": True,
                    "samples": ["tu_crop", 0],
                },
            }
            wf["tu_sampler"] = {
                "class_type": "SamplerCustomAdvanced",
                "inputs": {
                    "noise": ["noise", 0],
                    "guider": ["tu_guider", 0],
                    "sampler": ["sampler_select", 0],
                    "sigmas": ["tu_sigmas", 0],
                    "latent_image": ["tu_crop", 0],
                },
            }
            wf["tu_merge"] = {
                "class_type": "MiniMaxH3MergeMotionWindow",
                "inputs": {
                    "full_samples": ["tu_up", 0],
                    "sampled_crop": ["tu_sampler", 1],
                    "stitch_plan": ["tu_crop", 2],
                },
            }
            wf["decode_vid"] = {
                "class_type": "MiniMaxH3TemporalVAEDecode",
                "inputs": {
                    "samples": ["tu_merge", 0],
                    "vae": ["vae_vid", 0],
                    "hold_map": ["tu_up", 2],
                    "trim_tail_padding": True,
                    "unload_models_first": True,
                    "post_sharpen": 0.0,
                },
            }
        else:
            wf["decode_vid"] = {
                "class_type": "VAEDecode",
                "inputs": {"samples": ["sampler", 1], "vae": ["vae_vid", 0]},
            }
        wf["decode_aud"] = {
            "class_type": "VAEDecodeAudio",
            "inputs": {"samples": ["sampler", 1], "vae": ["vae_aud", 0]},
        }
        wf["save_mctx"] = {
            "class_type": "H3TrimAndSaveVideoWithMCtx",
            "inputs": {
                "base_folder": self.resolve_obvpm_base_folder(project),
                "filename_prefix": filename_prefix,
                "crf": int(crf),
                "save_conditioning": True,
                "metadata": "",
                "samples": ["sampler", 1],
                "images": ["decode_vid", 0],
                "audio": ["decode_aud", 0],
                "pins": ["apply_pins", 2],
                "conditioning": ["apply_pins", 0],
            },
        }
        if self.check_node_exists("H3ResultPreview"):
            wf["result_preview"] = {
                "class_type": "H3ResultPreview",
                "inputs": {"path": ["save_mctx", 0]},
            }
        return wf

    def _extract_obvpm_clip_rel_path(
        self,
        prompt_id: str,
        project: str,
        filename_prefix: str = "clip",
        before_files: Optional[set] = None,
    ) -> Optional[str]:
        """Resolves the newly saved OBVPM clip path via ComfyUI API (WSL/Windows/Remote-safe)."""
        def _pick_rel(obj: Any) -> Optional[str]:
            if isinstance(obj, dict):
                for k in ("path", "clip", "take", "rel_path"):
                    val = obj.get(k)
                    if isinstance(val, str) and val.lower().endswith(".mp4"):
                        return val.replace("\\", "/").lstrip("/")
            return None

        # 1. Inspect /history/{prompt_id} for H3ResultPreview UI output
        try:
            hist = self._obvpm_http_json("GET", f"/api/history/{prompt_id}", timeout=15.0)
            entry = hist.get(prompt_id) if isinstance(hist, dict) else None
            outputs = (entry or {}).get("outputs") or {}
            for node_out in outputs.values():
                if isinstance(node_out, dict):
                    h3_res = node_out.get("h3_result")
                    if isinstance(h3_res, list) and h3_res:
                        rel = _pick_rel(h3_res[0])
                        if rel:
                            return rel
        except Exception:
            pass

        base_folder = self.resolve_obvpm_base_folder(project)
        # 2. Query OBVPM HTTP API /obvpm/h3/latest_result (works across WSL/Windows/Remote)
        try:
            res = self._obvpm_http_json(
                "POST",
                "/obvpm/h3/latest_result",
                {"prefix": f"{base_folder}/{filename_prefix}"},
                timeout=15.0,
            )
            rel = _pick_rel((res or {}).get("result"))
            if rel:
                return rel
        except Exception:
            pass

        # 3. Local output directory diff fallback (same host / mapped WSL path)
        try:
            c_out = self.get_comfy_output_dir()
            if c_out:
                proj_dir = os.path.join(c_out, *base_folder.split("/"))
                if os.path.isdir(proj_dir):
                    now_files = {
                        os.path.join(proj_dir, f)
                        for f in os.listdir(proj_dir)
                        if f.startswith(f"{filename_prefix}_") and f.lower().endswith(".mp4")
                    }
                    diff = sorted(now_files - (before_files or set()), key=os.path.getmtime)
                    if diff:
                        return f"{base_folder}/{os.path.basename(diff[-1])}"
        except Exception:
            pass
        return None

    def export_obvpm_sequence(
        self,
        project: str,
        sequence: List[str],
        dest_path: str,
        crf: int = 19,
        export_prefix: str = "export",
        level_lock: bool = True,
        level_lock_frames: int = 12,
        level_lock_flicker: bool = True,
        crossfade: bool = True,
        crossfade_frames: int = 0,
        audio_declick: bool = False,
    ) -> Tuple[bool, str, str]:
        """Exports an OBVPM sequence via ComfyUI's /obvpm/h3/export route without touching source takes.

        Returns (ok, local_dest_path_or_error, comfy_rel_export_path).
        """
        safe_seq = [str(s).replace("\\", "/").strip() for s in (sequence or []) if str(s).strip()]
        if not safe_seq:
            return False, "Die OBVPM-Sequenz ist leer.", ""

        payload = {
            "sequence": "\n".join(safe_seq),
            "base_folder": self.resolve_obvpm_base_folder(project),
            "preview_filename": "obvpm_h3_preview",
            "export_filename_prefix": export_prefix,
            "crf": int(crf),
            "level_lock": bool(level_lock),
            "level_lock_frames": max(2, min(120, int(level_lock_frames or 12))),
            "level_lock_flicker": bool(level_lock_flicker),
            "crossfade": bool(crossfade),
            "crossfade_frames": max(0, min(240, int(crossfade_frames or 0))),
            "audio_declick": bool(audio_declick),
        }
        try:
            resp = self._obvpm_http_json("POST", "/obvpm/h3/export", payload, timeout=600.0)
        except urllib.error.HTTPError as he:
            detail = ""
            try:
                detail = he.read().decode("utf-8", errors="ignore")
            except Exception:
                pass
            return False, f"OBVPM Export fehlgeschlagen: {detail or he}", ""
        except Exception as ex:
            return False, f"OBVPM Export fehlgeschlagen: {ex}", ""

        rel_export = str((resp or {}).get("path") or "").replace("\\", "/").lstrip("/")
        if not rel_export:
            return False, "OBVPM Export lieferte keinen Ausgabepfad zurück.", ""

        sub, fname = (rel_export.rsplit("/", 1) if "/" in rel_export else ("", rel_export))
        os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
        try:
            c_out = self.get_comfy_output_dir()
            copied = False
            if c_out:
                cand = os.path.join(c_out, sub, fname) if sub else os.path.join(c_out, fname)
                if os.path.isfile(cand):
                    # Copy only — NEVER remove source takes or exported file in ComfyUI output
                    shutil.copyfile(cand, dest_path)
                    copied = True
            if not copied:
                self.download_file(filename=fname, subfolder=sub, folder_type="output", dest_path=dest_path)
            return True, dest_path, rel_export
        except Exception as ex:
            return False, f"Export-Download fehlgeschlagen: {ex}", rel_export

    def render_obvpm_chain(
        self,
        project: str,
        scenes: List[dict],
        resolution: str,
        seed: int,
        dest_path: str,
        existing_sequence: Optional[List[str]] = None,
        start_index: int = 0,
        overlap_window: int = 39,
        default_duration: float = 8.0,
        turbo: bool = True,
        turbo_mode: str = "",
        prefer_4step: bool = True,
        use_pdd_acc: bool = False,
        h3_temporal_desmear: bool = False,
        reuse_scene1_ref: bool = False,
        randomize_seed: bool = False,
        plato_key: str = "",
        image_mode: str = "reference",
        crf: int = 19,
        vram_headroom_gb: float = 2.0,
        configured_comfy_dir: str = "",
        refpacks: Optional[List[dict]] = None,
        sequence_save_cb: Optional[Callable[[List[str], int], None]] = None,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str, List[str]]:
        """Renders a sequence of MiniMax H3 clips chained via OBVPM .mctx latent sidecars.

        Supports crash-safe resume via existing_sequence + start_index.
        Never deletes source clip_*.mp4 or .mctx.safetensors files.
        """
        import random as _rand

        if not self.is_alive():
            return False, "ComfyUI ist nicht erreichbar unter http://127.0.0.1:8188.", list(existing_sequence or [])

        prereq = self.check_obvpm_prerequisites(configured_comfy_dir=configured_comfy_dir)
        if not prereq.get("ok"):
            miss_list = prereq.get("missing_packs") or prereq.get("missing_nodes") or []
            miss = ", ".join(miss_list)
            return (
                False,
                f"OBVPM Timeline Abhängigkeiten fehlen ({miss}). Bitte unter Models → Nodes installieren und ComfyUI neu starten.",
                list(existing_sequence or []),
            )

        is_ok, err_msg, _ = self.check_minimax_render_prerequisites(
            progress_callback=progress_callback,
            plato_key=plato_key,
        )
        if not is_ok:
            return False, err_msg, list(existing_sequence or [])

        res_map = {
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
            "720x1280": (704, 1280),
            "1080x1920": (1088, 1920),
        }
        w, h = res_map.get(resolution, (960, 544))

        safe_project = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(project or "obvpm_film01")).strip("_") or "obvpm_film01"
        base_folder = self.resolve_obvpm_base_folder(safe_project)
        sequence = [str(s).replace("\\", "/").strip() for s in (existing_sequence or []) if str(s).strip()]
        total = len(scenes)
        if total == 0:
            return False, "Keine Szenen für die OBVPM-Kette angegeben.", sequence
        s_idx = max(0, min(total, int(start_index or 0)))

        # Cache uploaded reference image names so identical images are uploaded only once
        upload_cache: Dict[str, str] = {}
        audio_upload_cache: Dict[str, str] = {}

        def _get_uploaded_img(local_path: str) -> Optional[str]:
            if not local_path or not os.path.isfile(local_path):
                return None
            if local_path in upload_cache:
                return upload_cache[local_path]
            try:
                name = self.upload_image(local_path)
                upload_cache[local_path] = name
                return name
            except Exception as ex:
                print(f"[OBVPM] Bild-Upload fehlgeschlagen ({local_path}): {ex}")
                return None

        def _get_uploaded_aud(local_path: str) -> Optional[str]:
            if not local_path or not os.path.isfile(local_path):
                return None
            if local_path in audio_upload_cache:
                return audio_upload_cache[local_path]
            try:
                name = self.upload_audio(local_path)
                audio_upload_cache[local_path] = name
                return name
            except Exception as ex:
                print(f"[OBVPM] Audio-Upload fehlgeschlagen ({local_path}): {ex}")
                return None

        # Only reuse Scene 1's image on extend scenes when explicitly requested; otherwise
        # let the .mctx latent sidecar carry framing, lighting, and identity without snap-backs.
        fallback_refs: List[str] = []
        if reuse_scene1_ref and scenes:
            for k in ("first_frame", "last_frame"):
                fp = scenes[0].get(k)
                if fp and os.path.isfile(fp):
                    up = _get_uploaded_img(fp)
                    if up and up not in fallback_refs:
                        fallback_refs.append(up)

        for idx in range(s_idx, total):
            if cancel_check and cancel_check():
                return False, "Generierung wurde vom Benutzer abgebrochen.", sequence

            sc = scenes[idx]
            dur = float(sc.get("duration") or default_duration or 8.0)
            sc_first_img: Optional[str] = None
            sc_last_img: Optional[str] = None
            sc_refs: List[str] = []
            for k in ("first_frame", "last_frame"):
                fp = sc.get(k)
                if fp and os.path.isfile(fp):
                    up = _get_uploaded_img(fp)
                    if up:
                        if k == "first_frame":
                            sc_first_img = up
                        else:
                            sc_last_img = up
                        if up not in sc_refs:
                            sc_refs.append(up)
            if not sc_refs and reuse_scene1_ref and fallback_refs:
                sc_refs = list(fallback_refs)

            aud_path = sc.get("audio_file") or ""
            aud_name = _get_uploaded_aud(aud_path) if aud_path else None

            requested_mode = _normalize_image_mode(sc.get("image_mode") or image_mode)
            use_i2v_for_scene = (
                (not sequence)
                and requested_mode == "first_frame"
                and (not aud_name)
                and bool(sc_first_img or sc_last_img)
                and self.check_node_exists("MiniMaxH3ImageToVideo")
            )
            if (not sequence) and requested_mode == "first_frame" and aud_name:
                print(f"[OBVPM] Szene {idx + 1}: Audio-Referenz aktiv -> nutze Ref2V statt I2V (Audio-Kompatibilität).")
            sc_mode = "first_frame" if use_i2v_for_scene else "reference"

            raw_prompt = str(sc.get("prompt") or "").strip()
            dlg_text = str(sc.get("dialogue") or "").strip()
            dlg_lang = str(sc.get("dialogue_lang") or "German").strip()
            subj_name = str(sc.get("subject_name") or "").strip()
            cam_preset = str(sc.get("camera_preset") or "").strip()
            cam_text = H3_CAMERA_PRESETS.get(cam_preset, str(sc.get("camera_instruction") or ""))

            # If user already provided a full H3 structured prompt (subject_definitions/detailed_description), preserve it
            if "detailed_description:" in raw_prompt.lower() or "subject_definitions:" in raw_prompt.lower():
                final_prompt = raw_prompt
            else:
                final_prompt = format_h3_structured_prompt(
                    visual_prompt=raw_prompt or f"Continuous cinematic shot {idx + 1}",
                    subject_name=subj_name,
                    has_first_image=(bool(sc_first_img) if use_i2v_for_scene else len(sc_refs) >= 1),
                    has_second_image=(bool(sc_last_img) if use_i2v_for_scene else len(sc_refs) >= 2),
                    dialogue_text=dlg_text,
                    dialogue_lang=dlg_lang,
                    camera_instruction=cam_text,
                    music_style="",
                    is_reference_image=(sc_mode == "reference"),
                )

            cur_seed = _rand.randint(0, 2**31 - 1) if randomize_seed else (int(seed) + idx if int(seed) >= 0 else _rand.randint(0, 2**31 - 1))
            mode_label = f"Extend ← {sequence[-1]}" if sequence else ("Root I2V" if use_i2v_for_scene else "Root Ref2V")
            base_pct = int((idx / max(1, total)) * 88)
            if progress_callback:
                progress_callback(base_pct, f"OBVPM Szene {idx + 1}/{total} ({mode_label})...")

            # Snapshot existing clip_*.mp4 files as fallback only
            before_files: set = set()
            try:
                c_out = self.get_comfy_output_dir()
                if c_out:
                    pd = os.path.join(c_out, *base_folder.split("/"))
                    if os.path.isdir(pd):
                        before_files = {
                            os.path.join(pd, f)
                            for f in os.listdir(pd)
                            if f.startswith("clip_") and f.lower().endswith(".mp4")
                        }
            except Exception:
                pass

            sc_explicit_refpacks = sc.get("refpacks") if isinstance(sc.get("refpacks"), list) and sc.get("refpacks") else None
            if sc_explicit_refpacks:
                sc_refpacks = sc_explicit_refpacks
            elif refpacks and re.search(
                r"<\s*(?:character|outfit|location|style|item|subject|motion|picture|reference|audio)\s+\d+\s*>",
                final_prompt or "",
                re.IGNORECASE,
            ):
                sc_refpacks = refpacks
            else:
                sc_refpacks = None
                if refpacks:
                    print(f"[OBVPM] Szene {idx + 1}/{total}: kein RefPack-Tag im Prompt — RefPacks für diese Szene übersprungen.")

            wf = self.build_obvpm_timeline_clip_workflow(
                project=safe_project,
                prompt=final_prompt,
                duration_seconds=dur,
                width=w,
                height=h,
                seed=cur_seed,
                sequence=sequence,
                overlap_window=overlap_window,
                ref_image_names=sc_refs,
                first_frame_name=sc_first_img,
                last_frame_name=sc_last_img,
                audio_ref_name=aud_name,
                turbo=turbo,
                turbo_mode=turbo_mode,
                prefer_4step=prefer_4step,
                use_pdd_acc=use_pdd_acc,
                h3_temporal_desmear=h3_temporal_desmear,
                plato_key=plato_key,
                image_mode=sc_mode,
                crf=crf,
                vram_headroom_gb=vram_headroom_gb,
                filename_prefix="clip",
                audio_is_override=bool(sc.get("audio_is_override", False)),
                prev_had_audio=(idx > 0 and bool(scenes[idx - 1].get("audio_file"))),
                refpacks=sc_refpacks,
            )

            try:
                prompt_id = self.queue_prompt(wf)
            except Exception as ex:
                return False, f"Szene {idx + 1} Prompt-Validierung fehlgeschlagen: {ex}", sequence

            def _scene_cb(sub_pct, sub_msg, _idx=idx, _base=base_pct):
                span = max(1, int(88 / max(1, total)))
                mapped = min(88, _base + int((float(sub_pct or 0) / 100.0) * span))
                if progress_callback:
                    progress_callback(mapped, f"Szene {_idx + 1}/{total}: {sub_msg}")

            try:
                self.wait_for_completion(
                    prompt_id=prompt_id,
                    timeout=3600,
                    progress_callback=_scene_cb,
                    cancel_check=cancel_check,
                )
            except Exception as ex:
                return False, f"Szene {idx + 1}/{total} fehlgeschlagen (fortsetzbar ab Szene {idx + 1}): {ex}", sequence

            clip_rel = self._extract_obvpm_clip_rel_path(
                prompt_id=prompt_id,
                project=safe_project,
                filename_prefix="clip",
                before_files=before_files,
            )
            if not clip_rel:
                return False, f"Szene {idx + 1}/{total} beendet, aber kein neuer clip_*.mp4 wurde gemeldet.", sequence

            sequence.append(clip_rel)
            if sequence_save_cb:
                try:
                    sequence_save_cb(list(sequence), idx + 1)
                except Exception:
                    pass

        if progress_callback:
            progress_callback(91, f"Exportiere fertige OBVPM-Sequenz ({len(sequence)} Clips)...")

        ok_exp, exp_res, _rel = self.export_obvpm_sequence(
            project=safe_project,
            sequence=sequence,
            dest_path=dest_path,
            crf=crf,
            export_prefix="export",
            level_lock=True,
            level_lock_frames=12,
            level_lock_flicker=True,
            crossfade=True,
            crossfade_frames=0,
            audio_declick=False,
        )
        if not ok_exp:
            return False, exp_res, sequence
        return True, exp_res, sequence

    # -----------------------------------------------------------------------
    # Clean-Room MiniMax H3 Two-Pass Workflow (Draft -> Finalize / Redecode)
    # -----------------------------------------------------------------------

    def check_h3_twopass_prerequisites(self) -> dict:
        """Checks ComfyUI node availability for the native H3 Two-Pass workflow."""
        has_save_latent = self.check_node_exists("SaveLatent")
        has_load_latent = self.check_node_exists("LoadLatent")
        has_separate_av = self.check_node_exists("LTXVSeparateAVLatent")
        has_concat_av = self.check_node_exists("LTXVConcatAVLatent")
        has_vae_decode = self.check_node_exists("VAEDecode")
        has_vae_decode_audio = self.check_node_exists("VAEDecodeAudio")
        has_latent_upscaler = self.check_node_exists("MinimaxH3LatentUpscaler3D")
        has_latent_upscale_by = self.check_node_exists("LatentUpscaleBy")
        has_vhs_combine = self.check_node_exists("VHS_VideoCombine")
        has_create_video = self.check_node_exists("CreateVideo") and self.check_node_exists("SaveVideo")

        missing: List[str] = []
        if not has_save_latent:
            missing.append("SaveLatent")
        if not has_load_latent:
            missing.append("LoadLatent")
        if not has_vae_decode:
            missing.append("VAEDecode")
        if not (has_vhs_combine or has_create_video or self.check_node_exists("SaveVideo")):
            missing.append("VHS_VideoCombine / SaveVideo")

        return {
            "ok": len(missing) == 0,
            "missing_nodes": missing,
            "has_save_latent": has_save_latent,
            "has_load_latent": has_load_latent,
            "has_separate_av": has_separate_av,
            "has_concat_av": has_concat_av,
            "has_vae_decode": has_vae_decode,
            "has_vae_decode_audio": has_vae_decode_audio,
            "has_latent_upscaler": has_latent_upscaler,
            "has_latent_upscale_by": has_latent_upscale_by,
            "has_vhs_combine": has_vhs_combine,
            "has_create_video": has_create_video,
        }

    def _get_comfy_input_dir(self, configured_comfy_dir: str = "") -> Optional[str]:
        """Resolves ComfyUI's input/ directory from configured path or output/ sibling."""
        base = self.get_comfy_base_dir(configured_comfy_dir) if hasattr(self, "get_comfy_base_dir") else ""
        if base:
            cand = os.path.join(base, "input")
            if os.path.isdir(cand):
                return cand
        out_dir = self.get_comfy_output_dir(configured_comfy_dir)
        if out_dir:
            parent = os.path.dirname(os.path.abspath(out_dir))
            cand = os.path.join(parent, "input")
            if os.path.isdir(cand):
                return cand
        return None

    def stage_latent_to_comfy(
        self,
        local_latent_path: str,
        dest_filename: str,
        configured_comfy_dir: str = "",
    ) -> Tuple[bool, str]:
        """Copies a saved .latent file into ComfyUI's input/ directory for LoadLatent."""
        if not local_latent_path or not os.path.isfile(local_latent_path):
            return False, f"Latent-Datei nicht gefunden: {local_latent_path}"
        safe_name = os.path.basename(str(dest_filename or "").strip())
        if not safe_name.lower().endswith(".latent"):
            safe_name += ".latent"

        in_dir = self._get_comfy_input_dir(configured_comfy_dir)
        if in_dir and os.path.isdir(in_dir):
            try:
                target = os.path.join(in_dir, safe_name)
                shutil.copyfile(local_latent_path, target)
                return True, safe_name
            except Exception:
                pass

        # Fallback: HTTP multipart upload via ComfyUI /upload/image
        try:
            boundary = f"----tAH3TwoPass{uuid.uuid4().hex}"
            with open(local_latent_path, "rb") as f:
                data_bytes = f.read()
            parts = [
                f"--{boundary}\r\n".encode("utf-8"),
                f'Content-Disposition: form-data; name="image"; filename="{safe_name}"\r\n'.encode("utf-8"),
                b"Content-Type: application/octet-stream\r\n\r\n",
                data_bytes,
                b"\r\n",
                f"--{boundary}\r\n".encode("utf-8"),
                b'Content-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n',
                f"--{boundary}--\r\n".encode("utf-8"),
            ]
            body = b"".join(parts)
            req = urllib.request.Request(
                f"{self.base_url}/api/upload/image",
                data=body,
                headers={
                    "Content-Type": f"multipart/form-data; boundary={boundary}",
                    "User-Agent": "tA-VideoMaker",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                return True, str(payload.get("name") or safe_name)
        except Exception as ex:
            return False, f"Konnte Latent nicht nach ComfyUI input/ übertragen: {ex}"

    def _append_h3_twopass_video_export(
        self,
        wf: dict,
        images_ref: list,
        fps: float,
        filename_prefix: str,
        audio_ref: Optional[list] = None,
        crf: int = 19,
        prefix_id: str = "tp_out",
        save_output: bool = True,
    ) -> str:
        """Appends a CRF-aware video export node and returns the terminal node id."""
        safe_crf = max(0, min(51, int(crf)))
        safe_fps = float(max(1, min(120, float(fps or 24.0))))

        if self.check_node_exists("VHS_VideoCombine"):
            vhs_inputs: dict = {
                "images": images_ref,
                "frame_rate": safe_fps,
                "loop_count": 0,
                "filename_prefix": filename_prefix,
                "format": "video/h264-mp4",
                "pix_fmt": "yuv420p",
                "crf": safe_crf,
                "save_metadata": True,
                "trim_to_audio": False,
                "pingpong": False,
                "save_output": bool(save_output),
            }
            if audio_ref is not None:
                vhs_inputs["audio"] = audio_ref
            nid = f"{prefix_id}_vhs"
            wf[nid] = {"class_type": "VHS_VideoCombine", "inputs": vhs_inputs}
            return nid

        if self.check_node_exists("CreateVideo") and self.check_node_exists("SaveVideo"):
            c_id = f"{prefix_id}_create"
            s_id = f"{prefix_id}_save"
            create_inputs: dict = {"images": images_ref, "fps": safe_fps}
            if audio_ref is not None:
                create_inputs["audio"] = audio_ref
            wf[c_id] = {"class_type": "CreateVideo", "inputs": create_inputs}
            wf[s_id] = {
                "class_type": "SaveVideo",
                "inputs": {
                    "video": [c_id, 0],
                    "filename_prefix": filename_prefix,
                    "format": "auto",
                },
            }
            return s_id

        s_id = f"{prefix_id}_save"
        wf[s_id] = {
            "class_type": "SaveVideo",
            "inputs": {
                "video": images_ref,
                "filename_prefix": filename_prefix,
            },
        }
        return s_id

    def _download_comfy_artifact(self, item: dict, dest_path: str) -> bool:
        """Copies a ComfyUI output artifact locally if accessible, else downloads via /view."""
        os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
        fname = item.get("filename")
        sub = item.get("subfolder", "")
        ftype = item.get("type", "output")
        if not fname:
            return False

        c_dir = self.get_comfy_output_dir()
        if c_dir and ftype == "output":
            cand = os.path.join(c_dir, sub, fname) if sub else os.path.join(c_dir, fname)
            if os.path.isfile(cand):
                shutil.copyfile(cand, dest_path)
                # Keep the file in ComfyUI's output directory so repeated identical
                # runs (ComfyUI execution cache hits) do not fail with HTTP 404.
                return os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0

        self.download_file(filename=fname, subfolder=sub, folder_type=ftype, dest_path=dest_path)
        return os.path.isfile(dest_path) and os.path.getsize(dest_path) > 0

    # =========================================================================
    # D-Premium Profiles (MiniMax H3 Ref2VA Two-Pass, optional & non-breaking)
    # =========================================================================
    H3_D_PREMIUM_PROFILES: Dict[str, dict] = {
        "d_premium": {
            "label": "D Premium (8+3)",
            "pass1_steps": 8,
            "pass1_denoise": 1.0,
            "pass1_turbo_strength": 1.0,
            "pass2_steps": 3,
            "pass2_denoise": 0.20,
            "pass2_refiner_strength": 0.70,
            "ref_image_size": "max",
            "crf": 15,
            "upscale_scale": 2.0,
            "upscaler_precision": "bf16",
            "pass1_lora_preferred": "minimax_h3_ref2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors",
            "pass2_lora_preferred": "minimax_h3_open_regenerate_2k_refiner_rank_16_bf16.safetensors",
            "upscaler_model_preferred": "minimax_h3_latent_upscaler_3d_bf16.safetensors",
            "chunking_min_seconds": 3.0,
            "window_positions": 22,
            "window_stride": 10,
            "open_edge_positions": 5,
            "tail_trim_seconds": 0.7,
            "audio_ticks_per_sec": 40,
        },
        "d_premium_plus": {
            "label": "D Premium Plus (8+4)",
            "pass1_steps": 8,
            "pass1_denoise": 1.0,
            "pass1_turbo_strength": 1.0,
            "pass2_steps": 4,
            "pass2_denoise": 0.25,
            "pass2_refiner_strength": 0.70,
            "ref_image_size": "max",
            "crf": 15,
            "upscale_scale": 2.0,
            "upscaler_precision": "bf16",
            "pass1_lora_preferred": "minimax_h3_ref2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors",
            "pass2_lora_preferred": "minimax_h3_open_regenerate_2k_refiner_rank_16_bf16.safetensors",
            "upscaler_model_preferred": "minimax_h3_latent_upscaler_3d_bf16.safetensors",
            "chunking_min_seconds": 3.0,
            "window_positions": 22,
            "window_stride": 10,
            "open_edge_positions": 5,
            "tail_trim_seconds": 0.7,
            "audio_ticks_per_sec": 40,
        },
        "d_premium_detail": {
            "label": "D Premium Detail (8+5)",
            "pass1_steps": 8,
            "pass1_denoise": 1.0,
            "pass1_turbo_strength": 1.0,
            "pass2_steps": 5,
            "pass2_denoise": 0.30,
            "pass2_refiner_strength": 0.85,
            "ref_image_size": "max",
            "crf": 15,
            "upscale_scale": 2.0,
            "upscaler_precision": "bf16",
            "pass1_lora_preferred": "minimax_h3_ref2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors",
            "pass2_lora_preferred": "minimax_h3_open_regenerate_2k_refiner_rank_16_bf16.safetensors",
            "upscaler_model_preferred": "minimax_h3_latent_upscaler_3d_bf16.safetensors",
            "chunking_min_seconds": 3.0,
            "window_positions": 22,
            "window_stride": 10,
            "open_edge_positions": 5,
            "tail_trim_seconds": 0.7,
            "audio_ticks_per_sec": 40,
        },
    }

    @classmethod
    def normalize_h3_d_premium_profile(cls, profile: str) -> str:
        raw = str(profile or "").strip().lower().replace("-", "_").replace(" ", "_")
        if raw in ("", "standard", "default", "none", "off"):
            return ""
        aliases = {
            "dpremium": "d_premium",
            "d_premium_standard": "d_premium",
            "dpremium_plus": "d_premium_plus",
            "dpremiumplus": "d_premium_plus",
            "dpremium_detail": "d_premium_detail",
            "dpremiumdetail": "d_premium_detail",
        }
        key = aliases.get(raw, raw)
        return key if key in cls.H3_D_PREMIUM_PROFILES else ""

    @classmethod
    def get_h3_d_premium_profile(cls, profile: str) -> Optional[dict]:
        key = cls.normalize_h3_d_premium_profile(profile)
        return dict(cls.H3_D_PREMIUM_PROFILES[key]) if key else None

    @staticmethod
    def compute_h3_d_premium_pass1_dims(target_w: int, target_h: int) -> Tuple[int, int]:
        """Divide each target edge by 2 and round UP to a multiple of 32 (e.g. 1920x1088 -> 960x544)."""
        def _round_up_32(val: int) -> int:
            half = max(64, int(math.ceil(max(1, int(val)) / 2.0)))
            return ((half + 31) // 32) * 32
        return _round_up_32(target_w), _round_up_32(target_h)

    @staticmethod
    def compute_h3_temporal_window_plan(
        duration: float,
        fps: int = 24,
        min_seconds: float = 5.0,
        window_positions: int = 22,
        stride: int = 10,
        open_edge: int = 5,
        base_seed: int = 30121926,
        audio_ticks_per_sec: int = 40,
    ) -> dict:
        """Compute exact H3 17k+5 temporal grid and Pass-2 sliding window plan.

        For 8.0s @ 24fps: n=192, N=192, total_positions=57 -> 5 windows:
        [0..22], [10..32], [20..42], [30..52], [40..57].
        """
        safe_fps = max(1, int(fps or 24))
        safe_dur = max(0.25, float(duration or 4.0))
        n = max(5, int(round(safe_dur * safe_fps)))
        grid_n = n + ((5 - (n % 17)) % 17)
        total_positions = 5 * ((grid_n - 5) // 17) + 2
        grid_seconds = grid_n / float(safe_fps)
        total_audio_ticks = int(round(grid_seconds * audio_ticks_per_sec))

        def _pos_to_audio_tick(pos: int) -> int:
            if total_positions <= 0:
                return 0
            return int(round((pos / float(total_positions)) * total_audio_ticks))

        if grid_seconds <= float(min_seconds):
            return {
                "requested_frames": n,
                "grid_frames": grid_n,
                "grid_seconds": round(grid_seconds, 4),
                "total_positions": total_positions,
                "total_audio_ticks": total_audio_ticks,
                "chunked": False,
                "windows": [
                    {
                        "index": 0,
                        "start_pos": 0,
                        "end_pos": total_positions,
                        "length": total_positions,
                        "locked_prefix": 0,
                        "open_tail": 0,
                        "audio_start_tick": 0,
                        "audio_end_tick": total_audio_ticks,
                        "seed": int(base_seed) % (2**64),
                    }
                ],
            }

        win_len = max(2, int(window_positions or 22))
        step = max(1, int(stride or 10))
        edge = max(0, int(open_edge or 5))
        windows: List[dict] = []
        start = 0
        prev_end = 0
        idx = 0
        while start < total_positions:
            end = min(total_positions, start + win_len)
            is_last = end >= total_positions
            locked_prefix = 0 if idx == 0 else max(0, prev_end - start - edge)
            open_tail = 0 if is_last else edge
            windows.append(
                {
                    "index": idx,
                    "start_pos": start,
                    "end_pos": end,
                    "length": end - start,
                    "locked_prefix": locked_prefix,
                    "open_tail": open_tail,
                    "audio_start_tick": _pos_to_audio_tick(start),
                    "audio_end_tick": _pos_to_audio_tick(end),
                    "seed": (int(base_seed) + start) % (2**64),
                }
            )
            if is_last:
                break
            prev_end = end
            start += step
            idx += 1

        return {
            "requested_frames": n,
            "grid_frames": grid_n,
            "grid_seconds": round(grid_seconds, 4),
            "total_positions": total_positions,
            "total_audio_ticks": total_audio_ticks,
            "chunked": len(windows) > 1,
            "windows": windows,
        }

    def _list_available_comfy_loras(self) -> List[str]:
        for node_name in ("LoraLoaderModelOnly", "LoraLoader"):
            try:
                info = self._request(f"/api/object_info/{node_name}", timeout=3)
                node_info = info.get(node_name, {}) if isinstance(info, dict) else {}
                spec = node_info.get("input", {}).get("required", {}).get("lora_name", [])
                if isinstance(spec, list) and spec and isinstance(spec[0], list):
                    return [str(x) for x in spec[0] if isinstance(x, str) and x]
            except Exception:
                continue
        return []

    def _resolve_h3_d_premium_lora(self, kind: str, preferred_name: str) -> Tuple[Optional[str], bool]:
        """Resolve exact D-Premium LoRA for pass1 (turbo) or pass2 (refiner).

        Returns (lora_path_or_none, is_exact_match).
        """
        available = self._list_available_comfy_loras()
        if not available:
            return None, False
        pref_low = preferred_name.lower()
        for entry in available:
            norm = entry.replace("\\", "/").lower()
            if norm.endswith("/" + pref_low) or norm == pref_low:
                return entry, True
        if kind == "pass1":
            for needle in ("ref2v_turbo_8step", "ref2v_turbo_4step", "fl2v_turbo_8step"):
                for entry in available:
                    if needle in entry.lower():
                        return entry, False
        elif kind == "pass2":
            for needle in ("open_regenerate_2k_refiner", "regenerate_2k_refiner", "2k_refiner"):
                for entry in available:
                    if needle in entry.lower():
                        return entry, False
        return None, False

    def _append_basic_guider_sampler(
        self,
        wf: dict,
        node_id: str,
        model_ref: list,
        pos_cond: list,
        neg_cond: list,
        latent_in: list,
        seed: int,
        steps: int,
        denoise: float = 1.0,
        sampler_name: str = "res_multistep",
        scheduler: str = "simple",
        prefix: str = "dp",
    ) -> None:
        """Attach BasicGuider + SamplerCustomAdvanced when available, else KSampler fallback."""
        has_adv = all(
            self.check_node_exists(n)
            for n in ("RandomNoise", "BasicGuider", "KSamplerSelect", "BasicScheduler", "SamplerCustomAdvanced")
        )
        if has_adv:
            wf[f"{prefix}_noise"] = {
                "class_type": "RandomNoise",
                "inputs": {"noise_seed": int(seed) % (2**64)},
            }
            wf[f"{prefix}_guider"] = {
                "class_type": "BasicGuider",
                "inputs": {"model": model_ref, "conditioning": pos_cond},
            }
            wf[f"{prefix}_sampler"] = {
                "class_type": "KSamplerSelect",
                "inputs": {"sampler_name": sampler_name},
            }
            wf[f"{prefix}_scheduler"] = {
                "class_type": "BasicScheduler",
                "inputs": {
                    "model": model_ref,
                    "scheduler": scheduler,
                    "steps": int(steps),
                    "denoise": float(denoise),
                },
            }
            wf[node_id] = {
                "class_type": "SamplerCustomAdvanced",
                "inputs": {
                    "noise": [f"{prefix}_noise", 0],
                    "guider": [f"{prefix}_guider", 0],
                    "sampler": [f"{prefix}_sampler", 0],
                    "sigmas": [f"{prefix}_scheduler", 0],
                    "latent_image": latent_in,
                },
            }
        else:
            wf[node_id] = {
                "class_type": "KSampler",
                "inputs": {
                    "model": model_ref,
                    "seed": int(seed) % (2**64),
                    "steps": int(steps),
                    "cfg": 1.0,
                    "sampler_name": sampler_name,
                    "scheduler": scheduler,
                    "positive": pos_cond,
                    "negative": neg_cond,
                    "latent_image": latent_in,
                    "denoise": float(denoise),
                },
            }

    def _build_h3_twopass_conditioning_graph(
        self,
        prompt: str,
        duration: float,
        fps: int,
        width: int,
        height: int,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        image_mode: str = "first_frame",
        denoise: float = 1.0,
        overlap_frames: int = 0,
        snap_h3_grid: bool = False,
        profile: str = "",
        pass_role: str = "",
    ) -> Tuple[dict, list, list, list, list, list, list, int, int]:
        """Builds shared MiniMax H3 loader + conditioning + sampler model nodes.

        Returns (wf, sampler_model, pos_cond, neg_cond, lat_out, video_vae, audio_vae, steps, length).
        """
        resolved = self.resolve_minimax_models(plato_key=plato_key)
        raw_turbo_mode = (turbo_mode or "").strip().lower()
        if raw_turbo_mode == "pdd_acc" and turbo:
            # This Two-Pass graph samples with KSampler (no MiniMaxH3PDDAccApply /
            # SamplerCustomAdvanced node), and Pass-2 partial-sigma tails (denoise < 1.0)
            # are off-grid for PDD's 8-step head bank. Fall back cleanly to standard Turbo LoRA
            # instead of dropping both PDD and Turbo LoRA on an undistilled UNet.
            print(
                f"[VideoMaker] Two-Pass ({'denoise=' + str(round(float(denoise), 2))}): "
                f"PDD Acc wird in KSampler-Two-Pass nicht direkt angewendet — "
                f"Fallback auf Standard-Turbo-LoRA für unet='{os.path.basename(resolved.get('unet', ''))}'."
            )
            use_turbo_lora, chosen_lora, steps = self._resolve_turbo_config(
                resolved, turbo=turbo, turbo_mode="turbo"
            )
        else:
            use_turbo_lora, chosen_lora, steps = self._resolve_turbo_config(
                resolved, turbo=turbo, turbo_mode=turbo_mode
            )
        safe_fps = max(1, min(120, int(fps)))
        safe_dur = max(0.5, float(duration))
        if snap_h3_grid:
            timing = self.compute_tail_padding_frames(
                duration=safe_dur,
                fps=safe_fps,
                overlap_frames=max(0, int(overlap_frames or 0)),
            )
            raw_grid_frames = int(timing["aligned_frames"])
            if raw_grid_frames <= 5:
                length = 5
            else:
                length = ((raw_grid_frames - 5 + 16) // 17) * 17 + 5
            length = max(17, min(3600, int(length)))
        else:
            length = max(17, min(3600, int(round(safe_dur * safe_fps))))
        w = max(64, (int(width) // 32) * 32)
        h = max(64, (int(height) // 32) * 32)

        wf: dict = {
            "1": {
                "class_type": "UNETLoader",
                "inputs": {
                    "unet_name": resolved["unet"],
                    "weight_dtype": "default",
                },
            },
            "2": {
                "class_type": "CLIPLoader",
                "inputs": {
                    "clip_name": resolved["clip"],
                    "type": "minimax",
                },
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": resolved["vae"]},
            },
            "4": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": resolved["audio_vae"]},
            },
        }

        dp_key = self.normalize_h3_d_premium_profile(profile)
        dp_cfg = self.H3_D_PREMIUM_PROFILES[dp_key] if dp_key else None
        model_out: list = ["1", 0]
        clip_out: list = ["2", 0]
        if dp_cfg:
            eff_role = (pass_role or "pass1").strip().lower()
            if eff_role == "pass2":
                refiner_lora, is_exact = self._resolve_h3_d_premium_lora("pass2", dp_cfg["pass2_lora_preferred"])
                if not refiner_lora:
                    raise RuntimeError(
                        f"D-Premium Pass 2 benötigt die Refiner-LoRA "
                        f"'{dp_cfg['pass2_lora_preferred']}' in ComfyUI/models/loras/."
                    )
                if not is_exact:
                    print(f"[VideoMaker] D-Premium Pass 2 nutzt kompatible Refiner-LoRA: {refiner_lora}")
                lora_node_cls = "LoraLoaderModelOnly" if self.check_node_exists("LoraLoaderModelOnly") else "LoraLoader"
                lora_inputs: dict = {
                    "model": model_out,
                    "lora_name": refiner_lora,
                    "strength_model": float(dp_cfg["pass2_refiner_strength"]),
                }
                if lora_node_cls == "LoraLoader":
                    lora_inputs["clip"] = clip_out
                    lora_inputs["strength_clip"] = 0.0
                wf["1_dp_refiner"] = {"class_type": lora_node_cls, "inputs": lora_inputs}
                model_out = ["1_dp_refiner", 0]
                steps = int(dp_cfg["pass2_steps"])
            else:
                use_dp_pdd = (
                    raw_turbo_mode == "pdd_acc"
                    and turbo
                    and bool(self.resolve_obvpm_pdd_acc(resolved["unet"]))
                )
                if not use_dp_pdd:
                    turbo_lora_dp, is_exact = self._resolve_h3_d_premium_lora("pass1", dp_cfg["pass1_lora_preferred"])
                    if not turbo_lora_dp and use_turbo_lora and chosen_lora:
                        turbo_lora_dp = chosen_lora
                    if turbo_lora_dp:
                        if not is_exact:
                            print(f"[VideoMaker] D-Premium Pass 1 nutzt Fallback-Turbo-LoRA: {turbo_lora_dp}")
                        lora_node_cls = "LoraLoaderModelOnly" if self.check_node_exists("LoraLoaderModelOnly") else "LoraLoader"
                        lora_inputs = {
                            "model": model_out,
                            "lora_name": turbo_lora_dp,
                            "strength_model": float(dp_cfg["pass1_turbo_strength"]),
                        }
                        if lora_node_cls == "LoraLoader":
                            lora_inputs["clip"] = clip_out
                            lora_inputs["strength_clip"] = 0.0
                        wf["1_dp_turbo"] = {"class_type": lora_node_cls, "inputs": lora_inputs}
                        model_out = ["1_dp_turbo", 0]
                steps = int(dp_cfg["pass1_steps"])
        else:
            if use_turbo_lora:
                wf["1_lora"] = {
                    "class_type": "LoraLoader",
                    "inputs": {
                        "model": model_out,
                        "clip": clip_out,
                        "lora_name": chosen_lora,
                        "strength_model": 1.0,
                        "strength_clip": 1.0,
                    },
                }
                model_out = ["1_lora", 0]
                clip_out = ["1_lora", 1]

            if extra_lora and extra_lora != "None":
                strength = max(0.0, min(1.5, float(extra_lora_strength)))
                wf["1_extra_lora"] = {
                    "class_type": "LoraLoader",
                    "inputs": {
                        "model": model_out,
                        "clip": clip_out,
                        "lora_name": extra_lora,
                        "strength_model": strength,
                        "strength_clip": strength,
                    },
                }
                model_out = ["1_extra_lora", 0]
                clip_out = ["1_extra_lora", 1]

        clip_out = self._inject_h3_plato_key_patch(wf, clip_out, plato_key=plato_key)

        norm_img_mode = _normalize_image_mode(image_mode)
        has_ff_file = bool(first_frame_path and os.path.isfile(first_frame_path))
        has_lf_file = bool(last_frame_path and os.path.isfile(last_frame_path))
        use_ref2vid = (norm_img_mode == "reference") and not refpacks and (has_ff_file or has_lf_file)

        if refpacks:
            model_out, pos_cond, neg_cond, lat_out, vae_out = self._attach_refpacks_to_h3_workflow(
                wf=wf,
                model_out=model_out,
                clip_out=clip_out,
                vae_out=["3", 0],
                refpacks=refpacks,
                prompt=prompt or "Cinematic scene, high quality, natural lighting",
                width=w,
                height=h,
                length=length,
                generation_mode="Video",
            )
        elif use_ref2vid:
            if not self.check_node_exists("MiniMaxH3ReferenceToVideo"):
                raise RuntimeError(
                    "Der Node 'MiniMaxH3ReferenceToVideo' ist in deiner ComfyUI-Installation nicht verfügbar."
                )
            ref_inputs: dict = {
                "clip": clip_out,
                "vae": ["3", 0],
                "audio_vae": ["4", 0],
                "prompt": _ensure_h3_ref_picture_tags(prompt, has_ff_file, has_lf_file),
                "width": w,
                "height": h,
                "length": length,
                "ref_image_size": dp_cfg["ref_image_size"] if dp_cfg else "match",
            }
            ref_idx = 0
            if has_ff_file:
                ff_name = self.upload_image(first_frame_path)
                wf["5"] = {"class_type": "LoadImage", "inputs": {"image": ff_name}}
                ref_inputs[f"ref_images.ref_image_{ref_idx}"] = ["5", 0]
                ref_idx += 1
            if has_lf_file:
                lf_name = self.upload_image(last_frame_path)
                wf["6"] = {"class_type": "LoadImage", "inputs": {"image": lf_name}}
                ref_inputs[f"ref_images.ref_image_{ref_idx}"] = ["6", 0]
                ref_idx += 1
            wf["7"] = {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": ref_inputs}
            pos_cond, neg_cond, lat_out, vae_out = ["7", 0], ["7", 0], ["7", 1], ["3", 0]
        else:
            h3_inputs: dict = {
                "clip": clip_out,
                "vae": ["3", 0],
                "prompt": prompt or "Cinematic scene, high quality, natural lighting",
                "width": w,
                "height": h,
                "length": length,
            }
            if has_ff_file:
                ff_name = self.upload_image(first_frame_path)
                wf["5"] = {"class_type": "LoadImage", "inputs": {"image": ff_name}}
                wf["5_scale"] = {
                    "class_type": "ImageScale",
                    "inputs": {
                        "image": ["5", 0],
                        "upscale_method": "lanczos",
                        "width": w,
                        "height": h,
                        "crop": "center",
                    },
                }
                h3_inputs["first_frame"] = ["5_scale", 0]
            if has_lf_file:
                lf_name = self.upload_image(last_frame_path)
                wf["6"] = {"class_type": "LoadImage", "inputs": {"image": lf_name}}
                wf["6_scale"] = {
                    "class_type": "ImageScale",
                    "inputs": {
                        "image": ["6", 0],
                        "upscale_method": "lanczos",
                        "width": w,
                        "height": h,
                        "crop": "center",
                    },
                }
                h3_inputs["last_frame"] = ["6_scale", 0]
            wf["7"] = {"class_type": "MiniMaxH3ImageToVideo", "inputs": h3_inputs}
            pos_cond, neg_cond, lat_out, vae_out = ["7", 0], ["7", 0], ["7", 1], ["3", 0]

        sigma_node = None
        if self.check_node_exists("MiniMaxH3SigmaShift"):
            sigma_node = "MiniMaxH3SigmaShift"
        elif self.check_node_exists("ModelSamplingMiniMaxH3"):
            sigma_node = "ModelSamplingMiniMaxH3"

        if sigma_node:
            wf["8"] = {
                "class_type": sigma_node,
                "inputs": {
                    "model": model_out,
                    "shift_video": 12.0,
                    "shift_audio": 3.0,
                },
            }
            sampler_model: list = ["8", 0]
        else:
            sampler_model = model_out

        if not dp_cfg:
            sampler_model = self._inject_h3_memory_patches(
                wf, sampler_model, chunk_ffn=h3_chunk_ffn, fused_mod=h3_fused_mod
            )
        return wf, sampler_model, pos_cond, neg_cond, lat_out, vae_out, ["4", 0], steps, length

    def build_h3_twopass_draft_workflow(
        self,
        prompt: str,
        duration: float = 4.0,
        fps: int = 24,
        width: int = 832,
        height: int = 480,
        seed: int = 424242,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        image_mode: str = "first_frame",
        draft_id: str = "",
        preview_crf: int = 26,
        steps_override: Optional[int] = None,
        profile: str = "",
    ) -> dict:
        """Pass 1 (draft): Samples H3 latent, persists it via SaveLatent, and exports a fast preview MP4."""
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", draft_id or uuid.uuid4().hex[:10])
        dp_key = self.normalize_h3_d_premium_profile(profile)
        dp_cfg = self.H3_D_PREMIUM_PROFILES[dp_key] if dp_key else None
        wf, sampler_model, pos_cond, neg_cond, lat_out, video_vae, audio_vae, steps, _length = (
            self._build_h3_twopass_conditioning_graph(
                prompt=prompt,
                duration=duration,
                fps=fps,
                width=width,
                height=height,
                first_frame_path=first_frame_path,
                last_frame_path=last_frame_path,
                turbo=turbo,
                turbo_mode=turbo_mode,
                extra_lora=extra_lora,
                extra_lora_strength=extra_lora_strength,
                refpacks=refpacks,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=plato_key,
                image_mode=image_mode,
                snap_h3_grid=bool(dp_cfg),
                profile=dp_key,
                pass_role="pass1",
            )
        )
        eff_steps = max(1, min(100, int(steps_override))) if steps_override else steps
        if dp_cfg:
            pdd_cfg = None
            if (turbo_mode or "").strip().lower() == "pdd_acc" and turbo:
                resolved_pdd = self.resolve_minimax_models(plato_key=plato_key)
                pdd_cfg = self.resolve_obvpm_pdd_acc(resolved_pdd["unet"])
            if pdd_cfg:
                pdd_inputs = {
                    "model": sampler_model,
                    pdd_cfg["param_name"]: pdd_cfg["file"],
                }
                ai = pdd_cfg.get("all_inputs") or {}
                if "nfe" in ai:
                    spec_nfe = ai["nfe"]
                    if isinstance(spec_nfe, (list, tuple)) and spec_nfe and isinstance(spec_nfe[0], list):
                        opts = spec_nfe[0]
                        if "8" in opts:
                            pdd_inputs["nfe"] = "8"
                        elif 8 in opts:
                            pdd_inputs["nfe"] = 8
                        elif opts:
                            pdd_inputs["nfe"] = opts[0]
                    else:
                        pdd_inputs["nfe"] = "8"
                if "partition" in ai:
                    pdd_inputs["partition"] = ""
                if "lora_strength" in ai:
                    pdd_inputs["lora_strength"] = 1.0
                if "head_strength" in ai:
                    pdd_inputs["head_strength"] = 1.0
                if "on_off_grid" in ai:
                    spec = ai["on_off_grid"]
                    if isinstance(spec, (list, tuple)) and spec and isinstance(spec[0], list) and spec[0]:
                        pdd_inputs["on_off_grid"] = "clamp" if "clamp" in spec[0] else spec[0][0]
                if "enabled" in ai:
                    pdd_inputs["enabled"] = True
                wf["pdd_acc"] = {
                    "class_type": "MiniMaxH3PDDAccApply",
                    "inputs": pdd_inputs,
                }
                wf["dp1_noise"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": int(seed) % (2**64)}}
                wf["dp1_guider"] = {
                    "class_type": "BasicGuider",
                    "inputs": {"model": ["pdd_acc", pdd_cfg["model_idx"]], "conditioning": pos_cond},
                }
                wf["dp1_sampler"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
                wf["9"] = {
                    "class_type": "SamplerCustomAdvanced",
                    "inputs": {
                        "noise": ["dp1_noise", 0],
                        "guider": ["dp1_guider", 0],
                        "sampler": ["dp1_sampler", 0],
                        "sigmas": ["pdd_acc", pdd_cfg["sigmas_idx"]],
                        "latent_image": lat_out,
                    },
                }
                print(
                    f"[VideoMaker] D-Premium Pass 1: pdd_acc={os.path.basename(pdd_cfg['file'])} "
                    f"steps=8 sampler=euler"
                )
            else:
                self._append_basic_guider_sampler(
                    wf=wf,
                    node_id="9",
                    model_ref=sampler_model,
                    pos_cond=pos_cond,
                    neg_cond=neg_cond,
                    latent_in=lat_out,
                    seed=int(seed),
                    steps=eff_steps,
                    denoise=float(dp_cfg["pass1_denoise"]),
                    sampler_name="res_multistep",
                    scheduler="simple",
                    prefix="dp1",
                )
        else:
            wf["9"] = {
                "class_type": "KSampler",
                "inputs": {
                    "model": sampler_model,
                    "seed": int(seed),
                    "steps": eff_steps,
                    "cfg": 1.0,
                    "sampler_name": "res_multistep",
                    "scheduler": "simple",
                    "positive": pos_cond,
                    "negative": neg_cond,
                    "latent_image": lat_out,
                    "denoise": 1.0,
                },
            }
        # MiniMax H3 outputs a joint AV NestedTensor((video, audio)).
        # Built-in SaveLatent calls samples["samples"].contiguous() which crashes on NestedTensor.
        # Split video/audio with core LTXVSeparateAVLatent before saving.
        save_video_ref: list = ["9", 0]
        if self.check_node_exists("LTXVSeparateAVLatent"):
            wf["tp_sep_av"] = {
                "class_type": "LTXVSeparateAVLatent",
                "inputs": {
                    "av_latent": ["9", 0],
                },
            }
            save_video_ref = ["tp_sep_av", 0]
            wf["tp_save_audio_latent"] = {
                "class_type": "SaveLatent",
                "inputs": {
                    "samples": ["tp_sep_av", 1],
                    "filename_prefix": f"tA_H3TwoPass/{safe_id}_pass1_audio",
                },
            }

        wf["tp_save_latent"] = {
            "class_type": "SaveLatent",
            "inputs": {
                "samples": save_video_ref,
                "filename_prefix": f"tA_H3TwoPass/{safe_id}_pass1",
            },
        }
        wf["10"] = {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["9", 0],
                "vae": video_vae,
            },
        }
        audio_ref: Optional[list] = None
        if self.check_node_exists("VAEDecodeAudio"):
            wf["11"] = {
                "class_type": "VAEDecodeAudio",
                "inputs": {
                    "samples": ["9", 0],
                    "vae": audio_vae,
                },
            }
            audio_ref = ["11", 0]

        self._append_h3_twopass_video_export(
            wf=wf,
            images_ref=["10", 0],
            fps=float(fps),
            filename_prefix=f"tA_H3TwoPass/{safe_id}_preview_{uuid.uuid4().hex[:6]}",
            audio_ref=audio_ref,
            crf=preview_crf,
            prefix_id="tp_preview",
        )
        return wf

    def build_h3_twopass_finalize_workflow(
        self,
        latent_filename: str,
        prompt: str,
        duration: float = 4.0,
        fps: int = 24,
        width: int = 1280,
        height: int = 704,
        seed: int = 424242,
        denoise: float = 0.45,
        steps_override: Optional[int] = None,
        upscale_scale: float = 1.0,
        use_latent_upscaler: bool = True,
        latent_upscaler_engine: str = "auto",
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        image_mode: str = "first_frame",
        draft_id: str = "",
        crf: int = 19,
        decode_audio: bool = True,
        audio_latent_filename: str = "",
        audio_ref_filename: str = "",
        overlap_frames: int = 0,
        profile: str = "",
    ) -> dict:
        """Pass 2 (finalize): Loads saved Pass-1 latent, optionally upscales it, refines via KSampler, and exports MP4."""
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", draft_id or uuid.uuid4().hex[:10])
        dp_key = self.normalize_h3_d_premium_profile(profile)
        dp_cfg = self.H3_D_PREMIUM_PROFILES[dp_key] if dp_key else None
        scale = float(dp_cfg["upscale_scale"]) if (dp_cfg and float(upscale_scale or 1.0) <= 1.01) else max(1.0, min(2.0, float(upscale_scale or 1.0)))
        eff_w = max(64, (int(round(width * scale)) // 32) * 32) if scale > 1.01 else max(64, (int(width) // 32) * 32)
        eff_h = max(64, (int(round(height * scale)) // 32) * 32) if scale > 1.01 else max(64, (int(height) // 32) * 32)
        eff_denoise = max(0.05, min(1.0, float(dp_cfg["pass2_denoise"] if (dp_cfg and denoise is None) else denoise)))
        eff_crf = int(crf) if crf is not None else int(dp_cfg["crf"] if dp_cfg else 19)

        wf, sampler_model, pos_cond, neg_cond, empty_lat, video_vae, audio_vae, steps, _length = (
            self._build_h3_twopass_conditioning_graph(
                prompt=prompt,
                duration=duration,
                fps=fps,
                width=eff_w,
                height=eff_h,
                first_frame_path=first_frame_path,
                last_frame_path=last_frame_path,
                turbo=turbo,
                turbo_mode=turbo_mode,
                extra_lora=extra_lora,
                extra_lora_strength=extra_lora_strength,
                refpacks=refpacks,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=plato_key,
                image_mode=image_mode,
                denoise=eff_denoise,
                overlap_frames=overlap_frames,
                snap_h3_grid=True,
                profile=dp_key,
                pass_role="pass2",
            )
        )

        wf["tp_load_latent"] = {
            "class_type": "LoadLatent",
            "inputs": {"latent": latent_filename},
        }
        latent_in: list = ["tp_load_latent", 0]

        if scale > 1.01 and use_latent_upscaler:
            has_native = (
                self.check_node_exists("LatentUpscaleModelLoader")
                and self.check_node_exists("MiniMaxH3LatentUpscaleWithModel")
            )
            has_causal = self.check_node_exists("H3CausalUpsampler")
            has_3d = self.check_node_exists("MinimaxH3LatentUpscaler3D")
            has_latent_by = self.check_node_exists("LatentUpscaleBy")

            req_engine = str(latent_upscaler_engine or "auto").strip().lower()
            if req_engine not in ("auto", "native", "causal", "3d", "latent_by"):
                req_engine = "auto"

            order_map = {
                "auto": ("native", "causal", "3d", "latent_by"),
                "native": ("native", "causal", "3d", "latent_by"),
                "causal": ("causal", "native", "3d", "latent_by"),
                "3d": ("3d", "native", "causal", "latent_by"),
                "latent_by": ("latent_by", "native", "causal", "3d"),
            }
            avail_map = {
                "native": has_native,
                "causal": has_causal,
                "3d": has_3d,
                "latent_by": has_latent_by,
            }
            chosen_engine = next((e for e in order_map[req_engine] if avail_map.get(e)), "")
            if req_engine != "auto" and chosen_engine and chosen_engine != req_engine:
                print(
                    f"[H3TP] WARN: Angeforderter Latent-Upscaler '{req_engine}' nicht verfügbar "
                    f"— Fallback auf '{chosen_engine}'."
                )
            elif chosen_engine:
                print(f"[H3TP] Pass-2 Latent-Upscaler: {chosen_engine} (angefordert: {req_engine})")

            if chosen_engine == "native":
                native_model = self._resolve_latent_upscale_model(
                    "LatentUpscaleModelLoader", prefer_bf16=bool(dp_cfg)
                )
                wf["tp_latent_up_loader"] = {
                    "class_type": "LatentUpscaleModelLoader",
                    "inputs": {
                        "model_name": native_model,
                    },
                }
                wf["tp_latent_up"] = {
                    "class_type": "MiniMaxH3LatentUpscaleWithModel",
                    "inputs": {
                        "model": ["tp_latent_up_loader", 0],
                        "samples": latent_in,
                        "width": eff_w,
                        "height": eff_h,
                    },
                }
                latent_in = ["tp_latent_up", 0]
            elif chosen_engine == "causal":
                # H3CausalUpsampler always upscales video latents by a fixed 2x factor
                eff_w = max(64, ((int(width) * 2) // 32) * 32)
                eff_h = max(64, ((int(height) * 2) // 32) * 32)
                for cond_node in ("7", "tp_ff_guide", "tp_lf_guide"):
                    if cond_node in wf and isinstance(wf[cond_node].get("inputs"), dict):
                        if "width" in wf[cond_node]["inputs"]:
                            wf[cond_node]["inputs"]["width"] = eff_w
                        if "height" in wf[cond_node]["inputs"]:
                            wf[cond_node]["inputs"]["height"] = eff_h
                causal_model = "H3-Causal-Upsampler/model.safetensors"
                try:
                    info = self._request("/api/object_info/H3CausalUpsampler", timeout=3)
                    node_info = info.get("H3CausalUpsampler", {}) if isinstance(info, dict) else {}
                    spec = (
                        node_info.get("input", {})
                        .get("required", {})
                        .get("model_name", [None, {}])
                    )
                    opts_list = []
                    if isinstance(spec, list) and len(spec) >= 2 and isinstance(spec[1], dict):
                        opts_list = spec[1].get("options") or []
                    elif isinstance(spec, list) and len(spec) >= 1 and isinstance(spec[0], list):
                        opts_list = spec[0]
                    valid_opts = [m for m in opts_list if isinstance(m, str) and m and not m.startswith("(")]
                    causal_opts = [m for m in valid_opts if "h3-causal-upsampler" in m.replace("\\", "/").lower() or "causal" in m.lower()]
                    if causal_opts:
                        causal_model = causal_opts[0]
                except Exception:
                    pass
                print(f"[H3TP] H3CausalUpsampler Modell: {causal_model} (chunk_size=5)")
                wf["tp_latent_up"] = {
                    "class_type": "H3CausalUpsampler",
                    "inputs": {
                        "samples": latent_in,
                        "model_name": causal_model,
                        "chunk_size": "5",
                    },
                }
                latent_in = ["tp_latent_up", 0]
            elif chosen_engine == "3d":
                upscaler_model = "minimax_h3/minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors"
                upscaler_precision = "fp16"
                try:
                    info = self._request("/api/object_info/MinimaxH3LatentUpscaler3D", timeout=3)
                    node_info = info.get("MinimaxH3LatentUpscaler3D", {}) if isinstance(info, dict) else {}
                    model_opts = (
                        node_info.get("input", {})
                        .get("required", {})
                        .get("model_name", [None, {}])
                    )
                    opts_list = []
                    if isinstance(model_opts, list) and len(model_opts) >= 2 and isinstance(model_opts[1], dict):
                        opts_list = model_opts[1].get("options") or []
                    elif isinstance(model_opts, list) and len(model_opts) >= 1 and isinstance(model_opts[0], list):
                        opts_list = model_opts[0]
                    valid_opts = [m for m in opts_list if isinstance(m, str) and m and not m.startswith("(")]
                    if valid_opts:
                        if dp_cfg:
                            bf16_opts = [m for m in valid_opts if "bf16" in m.lower() and "h3" in m.lower()]
                            upscaler_model = bf16_opts[0] if bf16_opts else valid_opts[0]
                            upscaler_precision = "bf16" if ("bf16" in upscaler_model.lower()) else "fp16"
                        else:
                            upscaler_model = valid_opts[0]
                except Exception:
                    pass
                wf["tp_latent_up"] = {
                    "class_type": "MinimaxH3LatentUpscaler3D",
                    "inputs": {
                        "latent": latent_in,
                        "model_name": upscaler_model,
                        "mode": "scale by multiplier",
                        "mode.scale": scale,
                        "align": 32,
                        "enable_temporal_chunking": True,
                        "force_unload": True,
                        "device": "cuda",
                        "precision": upscaler_precision,
                    },
                }
                latent_in = ["tp_latent_up", 0]
            elif chosen_engine == "latent_by":
                wf["tp_latent_up"] = {
                    "class_type": "LatentUpscaleBy",
                    "inputs": {
                        "samples": latent_in,
                        "upscale_method": "nearest-exact",
                        "scale_by": scale,
                    },
                }
                latent_in = ["tp_latent_up", 0]

        # Re-pack video + audio into a NestedTensor for MiniMax H3's joint AV KSampler
        if self.check_node_exists("LTXVConcatAVLatent"):
            audio_lat_ref: Optional[list] = None
            if audio_latent_filename:
                wf["tp_load_audio_latent"] = {
                    "class_type": "LoadLatent",
                    "inputs": {"latent": audio_latent_filename},
                }
                audio_lat_ref = ["tp_load_audio_latent", 0]
            elif self.check_node_exists("LTXVSeparateAVLatent") and empty_lat:
                wf["tp_sep_empty_av"] = {
                    "class_type": "LTXVSeparateAVLatent",
                    "inputs": {"av_latent": empty_lat},
                }
                audio_lat_ref = ["tp_sep_empty_av", 1]
            if audio_lat_ref:
                if (
                    dp_cfg
                    and self.check_node_exists("SetLatentNoiseMask")
                    and self.check_node_exists("SolidMask")
                ):
                    wf["tp_aud_lock_mask"] = {
                        "class_type": "SolidMask",
                        "inputs": {"value": 0.0, "width": 64, "height": 64},
                    }
                    wf["tp_lock_audio"] = {
                        "class_type": "SetLatentNoiseMask",
                        "inputs": {"samples": audio_lat_ref, "mask": ["tp_aud_lock_mask", 0]},
                    }
                    audio_lat_ref = ["tp_lock_audio", 0]
                wf["tp_concat_av"] = {
                    "class_type": "LTXVConcatAVLatent",
                    "inputs": {
                        "video_latent": latent_in,
                        "audio_latent": audio_lat_ref,
                    },
                }
                latent_in = ["tp_concat_av", 0]

        if audio_ref_filename and self.check_node_exists("MiniMaxH3AddGuide") and (self.check_node_exists("LoadAudio") or self.check_node_exists("VHS_LoadAudio")):
            if self.check_node_exists("LoadAudio"):
                wf["tp_ref_audio"] = {"class_type": "LoadAudio", "inputs": {"audio": audio_ref_filename}}
            elif self.check_node_exists("VHS_LoadAudio"):
                wf["tp_ref_audio"] = {"class_type": "VHS_LoadAudio", "inputs": {"audio_file": audio_ref_filename}}
            if "tp_ref_audio" in wf:
                wf["tp_add_guide_audio"] = {
                    "class_type": "MiniMaxH3AddGuide",
                    "inputs": {
                        "positive": pos_cond,
                        "audio_vae": audio_vae,
                        "latent": latent_in,
                        "audio": ["tp_ref_audio", 0],
                        "frame_idx": 0,
                    },
                }
                pos_cond = ["tp_add_guide_audio", 0]

        eff_steps = max(1, min(100, int(steps_override))) if steps_override else steps
        if dp_cfg:
            window_plan = self.compute_h3_temporal_window_plan(
                duration=duration,
                fps=fps,
                min_seconds=float(dp_cfg["chunking_min_seconds"]),
                window_positions=int(dp_cfg["window_positions"]),
                stride=int(dp_cfg["window_stride"]),
                open_edge=int(dp_cfg["open_edge_positions"]),
                base_seed=int(seed),
                audio_ticks_per_sec=int(dp_cfg["audio_ticks_per_sec"]),
            )
            can_chunk_nodes = all(
                self.check_node_exists(n)
                for n in (
                    "LatentCut",
                    "LatentConcat",
                    "LTXVSeparateAVLatent",
                    "LTXVConcatAVLatent",
                    "SetLatentNoiseMask",
                    "SolidMask",
                )
            )
            if window_plan.get("chunked") and can_chunk_nodes and "tp_concat_av" in wf:
                # True per-window Pass-2 refinement (> 5.0s) using core ComfyUI LatentCut/LatentConcat
                # Upscaled video latent source (before packing into tp_concat_av):
                full_up_video_ref = wf["tp_concat_av"]["inputs"]["video_latent"]
                full_audio_ref = wf["tp_concat_av"]["inputs"]["audio_latent"]
                # Remove single-pass concat node to avoid unused work (keep if referenced by tp_add_guide_audio)
                if "tp_add_guide_audio" not in wf:
                    wf.pop("tp_concat_av", None)

                # Shared masks (0.0 = locked prefix/audio, 1.0 = open/new video region)
                wf["dpw_mask_lock"] = {
                    "class_type": "SolidMask",
                    "inputs": {"value": 0.0, "width": 64, "height": 64},
                }
                wf["dpw_mask_open"] = {
                    "class_type": "SolidMask",
                    "inputs": {"value": 1.0, "width": 64, "height": 64},
                }

                assembled_video_ref: Optional[list] = None
                windows = window_plan["windows"]
                print(
                    f"[VideoMaker] D-Premium Pass 2 Chunking aktiv: "
                    f"{len(windows)} Fenster ({window_plan['total_positions']} Pos., "
                    f"{window_plan['grid_frames']} Frames)"
                )
                for w in windows:
                    wi = int(w["index"])
                    w_start = int(w["start_pos"])
                    w_len = int(w["length"])
                    w_locked = int(w["locked_prefix"])
                    w_open_tail = int(w["open_tail"])
                    w_seed = int(w["seed"])
                    pfx = f"dpw{wi}"

                    # 1. Cut this window from the upscaled Pass-1 video latent
                    wf[f"{pfx}_cut_src"] = {
                        "class_type": "LatentCut",
                        "inputs": {
                            "samples": full_up_video_ref,
                            "dim": "t",
                            "index": w_start,
                            "amount": w_len,
                        },
                    }
                    w_video_in: list = [f"{pfx}_cut_src", 0]

                    # 2. Lock overlap prefix from already-refined video (noise_mask=0.0)
                    #    and unlock only the new region (noise_mask=1.0)
                    if wi > 0 and w_locked > 0 and assembled_video_ref is not None and w_len > w_locked:
                        wf[f"{pfx}_cut_locked"] = {
                            "class_type": "LatentCut",
                            "inputs": {
                                "samples": assembled_video_ref,
                                "dim": "t",
                                "index": w_start,
                                "amount": w_locked,
                            },
                        }
                        wf[f"{pfx}_mask_locked"] = {
                            "class_type": "SetLatentNoiseMask",
                            "inputs": {
                                "samples": [f"{pfx}_cut_locked", 0],
                                "mask": ["dpw_mask_lock", 0],
                            },
                        }
                        wf[f"{pfx}_cut_new"] = {
                            "class_type": "LatentCut",
                            "inputs": {
                                "samples": w_video_in,
                                "dim": "t",
                                "index": w_locked,
                                "amount": w_len - w_locked,
                            },
                        }
                        wf[f"{pfx}_mask_new"] = {
                            "class_type": "SetLatentNoiseMask",
                            "inputs": {
                                "samples": [f"{pfx}_cut_new", 0],
                                "mask": ["dpw_mask_open", 0],
                            },
                        }
                        wf[f"{pfx}_join_in"] = {
                            "class_type": "LatentConcat",
                            "inputs": {
                                "samples1": [f"{pfx}_mask_locked", 0],
                                "samples2": [f"{pfx}_mask_new", 0],
                                "dim": "t",
                            },
                        }
                        w_video_in = [f"{pfx}_join_in", 0]

                    # 3. Pack window video + locked Pass-1 audio
                    wf[f"{pfx}_concat_av"] = {
                        "class_type": "LTXVConcatAVLatent",
                        "inputs": {
                            "video_latent": w_video_in,
                            "audio_latent": full_audio_ref,
                        },
                    }

                    # 4. Sample this window with its shifted deterministic seed
                    self._append_basic_guider_sampler(
                        wf=wf,
                        node_id=f"{pfx}_sample",
                        model_ref=sampler_model,
                        pos_cond=pos_cond,
                        neg_cond=neg_cond,
                        latent_in=[f"{pfx}_concat_av", 0],
                        seed=w_seed,
                        steps=eff_steps,
                        denoise=eff_denoise,
                        sampler_name="res_multistep",
                        scheduler="simple",
                        prefix=pfx,
                    )

                    # 5. Extract refined video and trim open tail on non-final windows
                    wf[f"{pfx}_sep"] = {
                        "class_type": "LTXVSeparateAVLatent",
                        "inputs": {"av_latent": [f"{pfx}_sample", 0]},
                    }
                    keep_start = w_locked if wi > 0 else 0
                    keep_len = max(1, w_len - keep_start - w_open_tail)
                    wf[f"{pfx}_keep"] = {
                        "class_type": "LatentCut",
                        "inputs": {
                            "samples": [f"{pfx}_sep", 0],
                            "dim": "t",
                            "index": keep_start,
                            "amount": keep_len,
                        },
                    }
                    if assembled_video_ref is None:
                        assembled_video_ref = [f"{pfx}_keep", 0]
                    else:
                        wf[f"{pfx}_append"] = {
                            "class_type": "LatentConcat",
                            "inputs": {
                                "samples1": assembled_video_ref,
                                "samples2": [f"{pfx}_keep", 0],
                                "dim": "t",
                            },
                        }
                        assembled_video_ref = [f"{pfx}_append", 0]

                wf["9"] = {
                    "class_type": "LTXVConcatAVLatent",
                    "inputs": {
                        "video_latent": assembled_video_ref,
                        "audio_latent": full_audio_ref,
                    },
                }
            else:
                self._append_basic_guider_sampler(
                    wf=wf,
                    node_id="9",
                    model_ref=sampler_model,
                    pos_cond=pos_cond,
                    neg_cond=neg_cond,
                    latent_in=latent_in,
                    seed=int(seed),
                    steps=eff_steps,
                    denoise=eff_denoise,
                    sampler_name="res_multistep",
                    scheduler="simple",
                    prefix="dp2",
                )
        else:
            wf["9"] = {
                "class_type": "KSampler",
                "inputs": {
                    "model": sampler_model,
                    "seed": int(seed),
                    "steps": eff_steps,
                    "cfg": 1.0,
                    "sampler_name": "res_multistep",
                    "scheduler": "simple",
                    "positive": pos_cond,
                    "negative": neg_cond,
                    "latent_image": latent_in,
                    "denoise": eff_denoise,
                },
            }
        wf["10"] = {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["9", 0],
                "vae": video_vae,
            },
        }
        audio_ref: Optional[list] = None
        if decode_audio and self.check_node_exists("VAEDecodeAudio"):
            wf["11"] = {
                "class_type": "VAEDecodeAudio",
                "inputs": {
                    "samples": ["9", 0],
                    "vae": audio_vae,
                },
            }
            audio_ref = ["11", 0]

        self._append_h3_twopass_video_export(
            wf=wf,
            images_ref=["10", 0],
            fps=float(fps),
            filename_prefix=f"tA_H3TwoPass/{safe_id}_final_{uuid.uuid4().hex[:6]}",
            audio_ref=audio_ref,
            crf=eff_crf,
            prefix_id="tp_final",
        )
        return wf

    def build_h3_twopass_redecode_workflow(
        self,
        latent_filename: str,
        fps: float = 24.0,
        crf: int = 16,
        draft_id: str = "",
        plato_key: str = "",
        decode_audio: bool = True,
        audio_latent_filename: str = "",
    ) -> dict:
        """Redecode-only graph: LoadLatent -> VAEDecode (+ optional VAEDecodeAudio) -> MP4 export (no sampling)."""
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", draft_id or uuid.uuid4().hex[:10])
        resolved = self.resolve_minimax_models(plato_key=plato_key)

        wf: dict = {
            "tp_load_latent": {
                "class_type": "LoadLatent",
                "inputs": {"latent": latent_filename},
            },
            "3": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": resolved["vae"]},
            },
            "10": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": ["tp_load_latent", 0],
                    "vae": ["3", 0],
                },
            },
        }
        audio_ref: Optional[list] = None
        audio_sample_ref: Optional[list] = None
        if audio_latent_filename:
            wf["tp_load_audio_latent"] = {
                "class_type": "LoadLatent",
                "inputs": {"latent": audio_latent_filename},
            }
            audio_sample_ref = ["tp_load_audio_latent", 0]
        elif not self.check_node_exists("LTXVSeparateAVLatent"):
            audio_sample_ref = ["tp_load_latent", 0]

        if decode_audio and audio_sample_ref and resolved.get("audio_vae") and self.check_node_exists("VAEDecodeAudio"):
            wf["4"] = {
                "class_type": "VAELoader",
                "inputs": {"vae_name": resolved["audio_vae"]},
            }
            wf["11"] = {
                "class_type": "VAEDecodeAudio",
                "inputs": {
                    "samples": audio_sample_ref,
                    "vae": ["4", 0],
                },
            }
            audio_ref = ["11", 0]

        self._append_h3_twopass_video_export(
            wf=wf,
            images_ref=["10", 0],
            fps=float(fps),
            filename_prefix=f"tA_H3TwoPass/{safe_id}_redecode_{uuid.uuid4().hex[:6]}",
            audio_ref=audio_ref,
            crf=crf,
            prefix_id="tp_redecode",
        )
        return wf

    def render_h3_twopass_draft(
        self,
        draft_id: str,
        prompt: str,
        duration: float,
        fps: int,
        width: int,
        height: int,
        seed: int,
        preview_dest_path: str,
        latent_dest_path: str,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        image_mode: str = "first_frame",
        preview_crf: int = 26,
        steps_override: Optional[int] = None,
        profile: str = "",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Executes Pass 1 draft render and saves both preview MP4 and Pass-1 .latent file."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        prereq = self.check_h3_twopass_prerequisites()
        if not prereq["ok"]:
            return False, f"Fehlende ComfyUI-Nodes für Two-Pass: {', '.join(prereq['missing_nodes'])}"

        is_ok, err_msg, _ = self.check_minimax_render_prerequisites(
            progress_callback=progress_callback,
            plato_key=plato_key,
        )
        if not is_ok:
            return False, err_msg

        if progress_callback:
            progress_callback(5, "Erstelle H3 Two-Pass Draft-Workflow (Pass 1)...")

        try:
            wf = self.build_h3_twopass_draft_workflow(
                prompt=prompt,
                duration=duration,
                fps=fps,
                width=width,
                height=height,
                seed=seed,
                first_frame_path=first_frame_path,
                last_frame_path=last_frame_path,
                turbo=turbo,
                turbo_mode=turbo_mode,
                extra_lora=extra_lora,
                extra_lora_strength=extra_lora_strength,
                refpacks=refpacks,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=plato_key,
                image_mode=image_mode,
                draft_id=draft_id,
                preview_crf=preview_crf,
                steps_override=steps_override,
                profile=profile,
            )
        except Exception as ex:
            return False, f"Fehler beim Erstellen des Draft-Workflows: {ex}"

        if progress_callback:
            progress_callback(10, "Reiht Pass-1-Draft in ComfyUI ein...")
        try:
            outputs = self._execute_with_pdd_acc_retry(
                wf,
                timeout=2400,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"ComfyUI Draft-Rendering fehlgeschlagen: {ex}"

        video_item = None
        latent_item = None
        audio_latent_item = None
        for item in outputs or []:
            fn = str(item.get("filename") or "").lower()
            if not video_item and fn.endswith((".mp4", ".webm", ".mkv", ".mov")):
                video_item = item
            elif fn.endswith(".latent"):
                if "_audio" in fn:
                    if not audio_latent_item:
                        audio_latent_item = item
                elif not latent_item:
                    latent_item = item

        if not video_item:
            return False, "Draft beendet, aber kein Vorschau-Video erzeugt."
        if not latent_item:
            return False, "Draft beendet, aber keine Pass-1-Latent-Datei erzeugt."

        if progress_callback:
            progress_callback(94, "Speichere Pass-1-Latent und Vorschau...")
        try:
            if not self._download_comfy_artifact(video_item, preview_dest_path):
                return False, "Vorschau-Video konnte nicht gespeichert werden."
            if not self._download_comfy_artifact(latent_item, latent_dest_path):
                return False, "Pass-1-Latent konnte nicht gespeichert werden."
            if audio_latent_item:
                audio_dest = os.path.join(os.path.dirname(latent_dest_path), "pass1_audio.latent")
                self._download_comfy_artifact(audio_latent_item, audio_dest)
        except Exception as ex:
            return False, f"Fehler beim Speichern der Draft-Artefakte: {ex}"
        return True, preview_dest_path

    def render_h3_twopass_finalize(
        self,
        draft_id: str,
        latent_path: str,
        prompt: str,
        duration: float,
        fps: int,
        width: int,
        height: int,
        seed: int,
        dest_path: str,
        denoise: float = 0.45,
        steps_override: Optional[int] = None,
        upscale_scale: float = 1.0,
        use_latent_upscaler: bool = True,
        latent_upscaler_engine: str = "auto",
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        image_mode: str = "first_frame",
        crf: int = 19,
        decode_audio: bool = True,
        audio_path: Optional[str] = None,
        audio_latent_path: str = "",
        overlap_frames: int = 0,
        profile: str = "",
        configured_comfy_dir: str = "",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Executes Pass 2 finalize/upscale starting from a saved Pass-1 .latent file."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        prereq = self.check_h3_twopass_prerequisites()
        if not prereq["ok"]:
            return False, f"Fehlende ComfyUI-Nodes für Two-Pass: {', '.join(prereq['missing_nodes'])}"

        if progress_callback:
            progress_callback(4, "Übertrage Pass-1-Latent nach ComfyUI...")
        ok_stage, staged_name = self.stage_latent_to_comfy(
            latent_path, f"tA_h3tp_{draft_id}.latent", configured_comfy_dir=configured_comfy_dir
        )
        if not ok_stage:
            return False, staged_name

        staged_audio_name = ""
        resolved_audio_lat = ""
        audio_candidates = []
        if audio_latent_path:
            audio_candidates.append(audio_latent_path)
        if latent_path.lower().endswith(".pass1.latent"):
            audio_candidates.append(latent_path[: -len(".pass1.latent")] + ".pass1.audio.latent")
        audio_candidates.append(os.path.join(os.path.dirname(latent_path), "pass1_audio.latent"))
        for cand in audio_candidates:
            if cand and os.path.isfile(cand):
                resolved_audio_lat = cand
                break
        if resolved_audio_lat:
            ok_aud_stage, aud_name = self.stage_latent_to_comfy(
                resolved_audio_lat, f"tA_h3tp_{draft_id}_audio.latent", configured_comfy_dir=configured_comfy_dir
            )
            if ok_aud_stage:
                staged_audio_name = aud_name

        uploaded_audio_name = ""
        if audio_path and os.path.isfile(audio_path):
            try:
                uploaded_audio_name = self.upload_audio(audio_path)
            except Exception as ex_aud:
                if progress_callback:
                    progress_callback(8, f"Audio-Guide Upload übersprungen ({ex_aud})")

        try:
            wf = self.build_h3_twopass_finalize_workflow(
                latent_filename=staged_name,
                prompt=prompt,
                duration=duration,
                fps=fps,
                width=width,
                height=height,
                seed=seed,
                denoise=denoise,
                steps_override=steps_override,
                upscale_scale=upscale_scale,
                use_latent_upscaler=use_latent_upscaler,
                latent_upscaler_engine=latent_upscaler_engine,
                first_frame_path=first_frame_path,
                last_frame_path=last_frame_path,
                turbo=turbo,
                turbo_mode=turbo_mode,
                extra_lora=extra_lora,
                extra_lora_strength=extra_lora_strength,
                refpacks=refpacks,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=plato_key,
                image_mode=image_mode,
                draft_id=draft_id,
                crf=crf,
                decode_audio=decode_audio,
                audio_latent_filename=staged_audio_name,
                audio_ref_filename=uploaded_audio_name,
                overlap_frames=overlap_frames,
                profile=profile,
            )
            wf.pop("_dp_window_plan", None)
        except Exception as ex:
            return False, f"Fehler beim Erstellen des Finalize-Workflows: {ex}"

        if progress_callback:
            dp_cfg_now = self.get_h3_d_premium_profile(profile)
            if dp_cfg_now:
                plan = self.compute_h3_temporal_window_plan(
                    duration=duration,
                    fps=fps,
                    min_seconds=float(dp_cfg_now["chunking_min_seconds"]),
                    window_positions=int(dp_cfg_now["window_positions"]),
                    stride=int(dp_cfg_now["window_stride"]),
                    open_edge=int(dp_cfg_now["open_edge_positions"]),
                    base_seed=int(seed),
                    audio_ticks_per_sec=int(dp_cfg_now["audio_ticks_per_sec"]),
                )
                if plan.get("chunked"):
                    progress_callback(
                        10,
                        f"Reiht Pass-2-Finalize ({dp_cfg_now['label']}, {len(plan['windows'])} Fenster) in ComfyUI ein...",
                    )
                else:
                    progress_callback(10, f"Reiht Pass-2-Finalize ({dp_cfg_now['label']}) in ComfyUI ein...")
            else:
                progress_callback(10, "Reiht Pass-2-Finalize in ComfyUI ein...")
        try:
            prompt_id = self.queue_prompt(wf)
            outputs = self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=2400,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"ComfyUI Finalize-Rendering fehlgeschlagen: {ex}"

        video_item = None
        for item in outputs or []:
            if str(item.get("filename") or "").lower().endswith((".mp4", ".webm", ".mkv", ".mov")):
                video_item = item
                break
        if not video_item:
            return False, "Finalize beendet, aber kein finales Video erzeugt."

        if progress_callback:
            progress_callback(95, "Speichere finales Video...")
        try:
            if not self._download_comfy_artifact(video_item, dest_path):
                return False, "Finales Video konnte nicht gespeichert werden."
        except Exception as ex:
            return False, f"Fehler beim Speichern des finalen Videos: {ex}"
        return True, dest_path

    def render_h3_twopass_redecode(
        self,
        draft_id: str,
        latent_path: str,
        dest_path: str,
        fps: float = 24.0,
        crf: int = 16,
        plato_key: str = "",
        decode_audio: bool = True,
        audio_path: Optional[str] = None,
        configured_comfy_dir: str = "",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Executes VAE-only redecode + export without any diffusion sampling."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        prereq = self.check_h3_twopass_prerequisites()
        if not prereq["ok"]:
            return False, f"Fehlende ComfyUI-Nodes für Redecode: {', '.join(prereq['missing_nodes'])}"

        if progress_callback:
            progress_callback(5, "Übertrage Latent für Redecode...")
        ok_stage, staged_name = self.stage_latent_to_comfy(
            latent_path, f"tA_h3tp_{draft_id}.latent", configured_comfy_dir=configured_comfy_dir
        )
        if not ok_stage:
            return False, staged_name

        staged_audio_name = ""
        audio_latent_path = os.path.join(os.path.dirname(latent_path), "pass1_audio.latent")
        if os.path.isfile(audio_latent_path):
            ok_aud_stage, aud_name = self.stage_latent_to_comfy(
                audio_latent_path, f"tA_h3tp_{draft_id}_audio.latent", configured_comfy_dir=configured_comfy_dir
            )
            if ok_aud_stage:
                staged_audio_name = aud_name

        try:
            wf = self.build_h3_twopass_redecode_workflow(
                latent_filename=staged_name,
                fps=fps,
                crf=crf,
                draft_id=draft_id,
                plato_key=plato_key,
                decode_audio=decode_audio,
                audio_latent_filename=staged_audio_name,
                audio_ref_filename=uploaded_audio_name,
            )
        except Exception as ex:
            return False, f"Fehler beim Erstellen des Redecode-Workflows: {ex}"

        if progress_callback:
            progress_callback(12, "Starte VAE-Redecode in ComfyUI (ohne Sampling)...")
        try:
            prompt_id = self.queue_prompt(wf)
            outputs = self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=1200,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"ComfyUI Redecode fehlgeschlagen: {ex}"

        video_item = None
        for item in outputs or []:
            if str(item.get("filename") or "").lower().endswith((".mp4", ".webm", ".mkv", ".mov")):
                video_item = item
                break
        if not video_item:
            return False, "Redecode beendet, aber kein Video erzeugt."

        if progress_callback:
            progress_callback(95, "Speichere neu dekodiertes Video...")
        try:
            if not self._download_comfy_artifact(video_item, dest_path):
                return False, "Redecode-Video konnte nicht gespeichert werden."
        except Exception as ex:
            return False, f"Fehler beim Speichern des Redecode-Videos: {ex}"
        return True, dest_path

    def build_h3_latent_seedvr2_workflow(
        self,
        latent_filename: str,
        target_res: str = "1080p",
        fps: float = 24.0,
        blocks_to_swap: int = 0,
        batch_size: int = 17,
        crf: int = 14,
        plato_key: str = "",
        decode_audio: bool = True,
        audio_latent_filename: str = "",
        draft_id: str = "",
    ) -> dict:
        """Direct lossless path: LoadLatent -> H3 VAEDecode -> SeedVR2VideoUpscaler -> MP4 (no H3 refiner sampling)."""
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", draft_id or uuid.uuid4().hex[:10])
        h3_resolved = self.resolve_minimax_models(plato_key=plato_key)
        svr_resolved = self.resolve_seedvr2_models()
        chosen_dit = svr_resolved.get("dit")
        chosen_vae = svr_resolved.get("vae")
        if not chosen_dit or not chosen_vae:
            raise RuntimeError("SeedVR2 DiT- oder VAE-Modell fehlt in ComfyUI (models/SEEDVR2).")

        from modules.video_stitcher import get_upscale_dimensions
        short_edge, long_edge = get_upscale_dimensions(target_res)
        safe_batch = max(1, int(batch_size))
        temporal_overlap = 2 if safe_batch <= 5 else 4
        eff_decode_tiled = safe_batch >= 9

        wf: dict = {
            "tp_load_latent": {
                "class_type": "LoadLatent",
                "inputs": {"latent": latent_filename},
            },
            "h3_vae_loader": {
                "class_type": "VAELoader",
                "inputs": {"vae_name": h3_resolved["vae"]},
            },
            "h3_vae_decode": {
                "class_type": "VAEDecode",
                "inputs": {
                    "samples": ["tp_load_latent", 0],
                    "vae": ["h3_vae_loader", 0],
                },
            },
            "svr_dit": {
                "class_type": "SeedVR2LoadDiTModel",
                "inputs": {
                    "model": chosen_dit,
                    "device": "cuda:0",
                    "blocks_to_swap": int(blocks_to_swap),
                    "swap_io_components": False,
                    "offload_device": "cpu",
                    "cache_model": False,
                    "attention_mode": svr_resolved.get("attention_mode", "sdpa"),
                },
            },
            "svr_vae": {
                "class_type": "SeedVR2LoadVAEModel",
                "inputs": {
                    "model": chosen_vae,
                    "device": "cuda:0",
                    "encode_tiled": True,
                    "encode_tile_size": 1024,
                    "encode_tile_overlap": 128,
                    "decode_tiled": eff_decode_tiled,
                    "decode_tile_size": 1024,
                    "decode_tile_overlap": 128,
                    "tile_debug": "false",
                    "offload_device": "cpu",
                    "cache_model": False,
                },
            },
            "svr_up": {
                "class_type": "SeedVR2VideoUpscaler",
                "inputs": {
                    "image": ["h3_vae_decode", 0],
                    "dit": ["svr_dit", 0],
                    "vae": ["svr_vae", 0],
                    "seed": 42,
                    "resolution": int(short_edge),
                    "max_resolution": int(long_edge),
                    "batch_size": safe_batch,
                    "uniform_batch_size": False,
                    "color_correction": "lab",
                    "temporal_overlap": temporal_overlap,
                    "prepend_frames": 0,
                    "input_noise_scale": 0.0,
                    "latent_noise_scale": 0.0,
                    "offload_device": "cpu",
                    "enable_debug": False,
                },
            },
        }
        audio_ref: Optional[list] = None
        if decode_audio and audio_latent_filename and h3_resolved.get("audio_vae") and self.check_node_exists("VAEDecodeAudio"):
            wf["tp_load_audio_latent"] = {
                "class_type": "LoadLatent",
                "inputs": {"latent": audio_latent_filename},
            }
            wf["h3_audio_vae"] = {
                "class_type": "VAELoader",
                "inputs": {"vae_name": h3_resolved["audio_vae"]},
            }
            wf["h3_audio_decode"] = {
                "class_type": "VAEDecodeAudio",
                "inputs": {
                    "samples": ["tp_load_audio_latent", 0],
                    "vae": ["h3_audio_vae", 0],
                },
            }
            audio_ref = ["h3_audio_decode", 0]

        wf["svr_save"] = {
            "class_type": "VHS_VideoCombine",
            "inputs": {
                "images": ["svr_up", 0],
                "frame_rate": float(fps),
                "loop_count": 0,
                "filename_prefix": f"tA_H3TwoPass/{safe_id}_seedvr2_{target_res}_{uuid.uuid4().hex[:6]}",
                "format": "video/h264-mp4",
                "pix_fmt": "yuv420p",
                "crf": max(0, min(51, int(crf))),
                "save_metadata": True,
                "trim_to_audio": False,
                "pingpong": False,
                "save_output": True,
            },
        }
        if audio_ref:
            wf["svr_save"]["inputs"]["audio"] = audio_ref
        return wf

    def render_h3_latent_seedvr2_upscale(
        self,
        draft_id: str,
        latent_path: str,
        dest_path: str,
        target_res: str = "1080p",
        fps: float = 24.0,
        blocks_to_swap: int = 0,
        batch_size: int = 17,
        crf: int = 14,
        plato_key: str = "",
        decode_audio: bool = True,
        audio_latent_path: str = "",
        configured_comfy_dir: str = "",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, str]:
        """Executes direct Pass-1 Latent -> H3 VAEDecode -> SeedVR2 upscale without H3 refiner sampling."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        for req_node in ("LoadLatent", "VAELoader", "VAEDecode", "SeedVR2LoadDiTModel", "SeedVR2LoadVAEModel", "SeedVR2VideoUpscaler", "VHS_VideoCombine"):
            if not self.check_node_exists(req_node):
                return False, f"Node '{req_node}' fehlt in ComfyUI."

        if progress_callback:
            progress_callback(5, f"Übertrage Pass-1-Latent für SeedVR2 ({target_res.upper()})...")
        ok_stage, staged_name = self.stage_latent_to_comfy(
            latent_path, f"tA_h3svr_{draft_id}.latent", configured_comfy_dir=configured_comfy_dir
        )
        if not ok_stage:
            return False, staged_name

        staged_audio_name = ""
        aud_candidates = [audio_latent_path] if audio_latent_path else []
        if latent_path.lower().endswith(".pass1.latent"):
            aud_candidates.append(latent_path[: -len(".pass1.latent")] + ".pass1.audio.latent")
        for cand in aud_candidates:
            if cand and os.path.isfile(cand):
                ok_a, a_name = self.stage_latent_to_comfy(
                    cand, f"tA_h3svr_{draft_id}_audio.latent", configured_comfy_dir=configured_comfy_dir
                )
                if ok_a:
                    staged_audio_name = a_name
                break

        try:
            wf = self.build_h3_latent_seedvr2_workflow(
                latent_filename=staged_name,
                target_res=target_res,
                fps=fps,
                blocks_to_swap=blocks_to_swap,
                batch_size=batch_size,
                crf=crf,
                plato_key=plato_key,
                decode_audio=decode_audio,
                audio_latent_filename=staged_audio_name,
                draft_id=draft_id,
            )
        except Exception as ex:
            return False, f"Fehler beim Erstellen des SeedVR2-Latent-Workflows: {ex}"

        if progress_callback:
            progress_callback(10, f"Starte SeedVR2 aus Latent ({target_res.upper()}, Batch {batch_size})...")
        try:
            prompt_id = self.queue_prompt(wf)
            outputs = self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=3600,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            return False, f"ComfyUI SeedVR2 (aus Latent) fehlgeschlagen: {ex}"

        vid_outputs = [
            o for o in (outputs or [])
            if str(o.get("filename", "")).lower().endswith((".mp4", ".webm", ".mov", ".mkv"))
        ]
        if not vid_outputs:
            return False, "SeedVR2 (aus Latent) beendet, aber kein Video erzeugt."
        if progress_callback:
            progress_callback(95, "Speichere fertiges SeedVR2-Video...")
        try:
            if not self._download_comfy_artifact(vid_outputs[0], dest_path):
                return False, "SeedVR2-Video konnte nicht gespeichert werden."
        except Exception as ex:
            return False, f"Fehler beim Speichern des SeedVR2-Videos: {ex}"
        return True, dest_path

    # =========================================================================
    # Clean-Room Per-Scene AV-Latent Continuation (Native ComfyUI Core Nodes)
    # =========================================================================

    def _resolve_latent_upscale_model(
        self,
        loader_node: str = "LatentUpscaleModelLoader",
        prefer_bf16: bool = False,
    ) -> str:
        """Selects the first available H3 latent upscale model exposed by ComfyUI."""
        default_model = (
            "minimax_h3/minimax_h3_latent_upscaler_3d_bf16.safetensors"
            if prefer_bf16
            else "minimax_h3/minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors"
        )
        try:
            info = self._request(f"/api/object_info/{loader_node}", timeout=3)
            node_info = info.get(loader_node, {}) if isinstance(info, dict) else {}
            model_opts = (
                node_info.get("input", {})
                .get("required", {})
                .get("model_name", [None, {}])
            )
            opts_list = []
            if isinstance(model_opts, list) and len(model_opts) >= 2 and isinstance(model_opts[1], dict):
                opts_list = model_opts[1].get("options") or []
            elif isinstance(model_opts, list) and len(model_opts) >= 1 and isinstance(model_opts[0], list):
                opts_list = model_opts[0]
            valid_opts = [m for m in opts_list if isinstance(m, str) and m and not m.startswith("(")]
            if valid_opts:
                h3_opts = [m for m in valid_opts if "h3" in m.lower() or "minimax" in m.lower()]
                if prefer_bf16:
                    bf16_opts = [m for m in h3_opts if "bf16" in m.lower()]
                    if bf16_opts:
                        return bf16_opts[0]
                return h3_opts[0] if h3_opts else valid_opts[0]
        except Exception:
            pass
        return default_model

    @staticmethod
    def compute_tail_padding_frames(
        duration: float,
        fps: int = 24,
        overlap_frames: int = 13,
        temporal_stride: int = 4,
    ) -> dict:
        """Computes H3-grid-aligned frame count and exact tail padding for scene continuation.

        Ensures the continuation clip lands cleanly on the predecessor's last visible frame
        without estimating overlaps from pixel duration alone.
        """
        safe_fps = max(1, int(fps or 24))
        safe_stride = max(1, int(temporal_stride or 4))
        safe_overlap = max(0, int(overlap_frames or 0))
        raw_frames = max(1, int(round(max(0.5, float(duration or 4.0)) * safe_fps)))
        total_requested = raw_frames + safe_overlap
        # Align to H3 temporal grid (k * stride + 1)
        remainder = (total_requested - 1) % safe_stride
        aligned_frames = total_requested if remainder == 0 else total_requested + (safe_stride - remainder)
        tail_padding_frames = max(0, aligned_frames - total_requested)
        return {
            "fps": safe_fps,
            "requested_frames": raw_frames,
            "overlap_frames": safe_overlap,
            "aligned_frames": aligned_frames,
            "tail_padding_frames": tail_padding_frames,
            "trim_prefix_frames": safe_overlap,
            "effective_duration": round(aligned_frames / float(safe_fps), 4),
        }

    def _get_node_spec(self, node_name: str) -> Optional[dict]:
        """Fetches a ComfyUI node's object_info schema entry, or None if unavailable."""
        try:
            encoded_name = urllib.parse.quote(node_name, safe="")
            res = self._request(f"/api/object_info/{encoded_name}", timeout=3)
            if res and isinstance(res, dict) and node_name in res:
                return res[node_name]
        except Exception:
            pass
        return None

    def has_h3_tail_guide_nodes(self) -> bool:
        """Returns True if ComfyUI-Minimax-H3-Continuation (MIT) tail-guide nodes are installed."""
        return (
            self.check_node_exists("MiniMaxH3GuidedContinuationWindow")
            and self.check_node_exists("MiniMaxH3LatentTailGuide")
        )

    @staticmethod
    def snap_h3_guided_overlap_frames(overlap_frames: int) -> int:
        """Snaps overlap_frames to the ComfyUI-Minimax-H3-Continuation 17k + 5 grid (5, 22, 39, 56, ...)."""
        import math
        ov = max(5, int(overlap_frames or 5))
        if (ov - 5) % 17 == 0:
            return ov
        k = math.ceil((ov - 5) / 17.0)
        return 5 + 17 * k

    @staticmethod
    def snap_h3_guided_extension_frames(extension_frames: int) -> int:
        """Snaps extension_frames to the ComfyUI-Minimax-H3-Continuation multiple-of-17 grid (17, 34, 51, ...)."""
        import math
        ext = max(17, int(extension_frames or 17))
        if ext % 17 == 0:
            return ext
        return 17 * math.ceil(ext / 17.0)

    @staticmethod
    def _align_h3_audio_latent_safetensors(src_path: str, dst_path: str, target_t: int) -> Tuple[bool, str]:
        """Trims or edge-pads the temporal (last) axis of a ComfyUI H3 audio .latent safetensors file.

        Pure stdlib (struct + json) so it works for F32/F16/BF16 with no torch/safetensors dependency.
        """
        import struct

        target_t = int(target_t or 0)
        if target_t <= 0 or not src_path or not os.path.isfile(src_path):
            return False, "invalid input"
        elem_sizes = {"F32": 4, "F16": 2, "BF16": 2, "F64": 8}
        try:
            with open(src_path, "rb") as f:
                len_bytes = f.read(8)
                if len(len_bytes) != 8:
                    return False, "truncated header length"
                hdr_len = struct.unpack("<Q", len_bytes)[0]
                hdr_raw = f.read(hdr_len)
                if len(hdr_raw) != hdr_len:
                    return False, "truncated header"
                hdr = json.loads(hdr_raw.decode("utf-8"))
                payload = f.read()
        except Exception as ex:
            return False, f"read failed: {ex}"

        t_info = hdr.get("latent_tensor")
        if not isinstance(t_info, dict):
            return False, "missing latent_tensor"
        dtype = str(t_info.get("dtype") or "")
        if dtype not in elem_sizes:
            return False, f"unsupported dtype: {dtype}"
        shape = t_info.get("shape")
        offsets = t_info.get("data_offsets")
        if (
            not isinstance(shape, list)
            or len(shape) < 2
            or not isinstance(offsets, list)
            or len(offsets) != 2
        ):
            return False, "invalid tensor metadata"

        cur_t = int(shape[-1])
        if cur_t <= 0:
            return False, "invalid temporal length"
        if cur_t == target_t:
            return True, f"already {target_t}"

        elem_sz = elem_sizes[dtype]
        start_off, end_off = int(offsets[0]), int(offsets[1])
        raw_tensor = payload[start_off:end_off]
        rows = 1
        for dim in shape[:-1]:
            rows *= int(dim)
        if len(raw_tensor) != rows * cur_t * elem_sz:
            return False, "tensor byte size mismatch"

        src_row_bytes = cur_t * elem_sz
        out_chunks = []
        if target_t < cur_t:
            keep_bytes = target_t * elem_sz
            for r in range(rows):
                off = r * src_row_bytes
                out_chunks.append(raw_tensor[off : off + keep_bytes])
        else:
            pad_count = target_t - cur_t
            for r in range(rows):
                off = r * src_row_bytes
                row_data = raw_tensor[off : off + src_row_bytes]
                last_elem = row_data[-elem_sz:]
                out_chunks.append(row_data + last_elem * pad_count)
        new_tensor = b"".join(out_chunks)

        # Rebuild safetensors payload preserving any other entries (e.g. latent_format_version_0)
        new_hdr = {}
        new_payload_parts = []
        cursor = 0
        for key, val in hdr.items():
            if key == "__metadata__":
                new_hdr[key] = val
                continue
            if key == "latent_tensor":
                new_shape = list(shape[:-1]) + [target_t]
                new_hdr[key] = {
                    "dtype": dtype,
                    "shape": new_shape,
                    "data_offsets": [cursor, cursor + len(new_tensor)],
                }
                new_payload_parts.append(new_tensor)
                cursor += len(new_tensor)
            elif isinstance(val, dict) and "data_offsets" in val:
                s0, e0 = int(val["data_offsets"][0]), int(val["data_offsets"][1])
                chunk = payload[s0:e0]
                new_hdr[key] = {
                    **val,
                    "data_offsets": [cursor, cursor + len(chunk)],
                }
                new_payload_parts.append(chunk)
                cursor += len(chunk)
            else:
                new_hdr[key] = val

        hdr_bytes = json.dumps(new_hdr, separators=(",", ":")).encode("utf-8")
        try:
            with open(dst_path, "wb") as out_f:
                out_f.write(struct.pack("<Q", len(hdr_bytes)))
                out_f.write(hdr_bytes)
                for part in new_payload_parts:
                    out_f.write(part)
            return True, f"{cur_t} -> {target_t}"
        except Exception as ex:
            return False, f"write failed: {ex}"

    def _build_h3_tail_guide_graph(
        self,
        wf: dict,
        prev_av_latent_ref: list,
        pos_cond: list,
        requested_frames: int,
        overlap_frames: int,
        fps: int,
        width: int,
        height: int,
    ) -> Tuple[list, list]:
        """Wires MiniMaxH3GuidedContinuationWindow + MiniMaxH3LatentTailGuide using live schemas."""
        win_spec = self._get_node_spec("MiniMaxH3GuidedContinuationWindow") or {}
        guide_spec = self._get_node_spec("MiniMaxH3LatentTailGuide") or {}
        safe_overlap = self.snap_h3_guided_overlap_frames(overlap_frames)
        safe_ext = self.snap_h3_guided_extension_frames(requested_frames)
        if safe_overlap != int(overlap_frames or 0):
            print(
                f"[H3SC] Snapped overlap_frames {overlap_frames} -> {safe_overlap} "
                "(ComfyUI-Minimax-H3-Continuation requires 17k + 5)"
            )
        if safe_ext != int(requested_frames or 0):
            print(
                f"[H3SC] Snapped extension_frames {requested_frames} -> {safe_ext} "
                "(ComfyUI-Minimax-H3-Continuation requires multiple of 17)"
            )

        def _all_input_keys(spec: dict) -> set:
            inp = spec.get("input") or {}
            keys = set()
            if isinstance(inp.get("required"), dict):
                keys.update(inp["required"].keys())
            if isinstance(inp.get("optional"), dict):
                keys.update(inp["optional"].keys())
            return keys

        def _output_index(spec: dict, name_candidates: tuple, fallback: int) -> int:
            names = [str(n).lower() for n in (spec.get("output_name") or [])]
            for cand in name_candidates:
                c_low = cand.lower()
                if c_low in names:
                    return names.index(c_low)
            for idx_out, nm in enumerate(names):
                for cand in name_candidates:
                    if cand.lower() in nm:
                        return idx_out
            return fallback

        win_keys = _all_input_keys(win_spec)
        win_inputs: dict = {}
        if win_keys:
            for k in ("previous_av_latent", "prev_av_latent", "av_latent", "previous_latent", "latent"):
                if k in win_keys:
                    win_inputs[k] = prev_av_latent_ref
                    break
            for k in ("extension_frames", "new_frames", "visible_frames", "frames", "length"):
                if k in win_keys:
                    win_inputs[k] = safe_ext
                    break
            for k in ("overlap_frames", "hidden_overlap_frames", "overlap"):
                if k in win_keys:
                    win_inputs[k] = safe_overlap
                    break
            if "fps" in win_keys:
                win_inputs["fps"] = float(fps)
            if "width" in win_keys:
                win_inputs["width"] = int(width)
            if "height" in win_keys:
                win_inputs["height"] = int(height)
        else:
            win_inputs = {
                "previous_av_latent": prev_av_latent_ref,
                "extension_frames": safe_ext,
                "overlap_frames": safe_overlap,
            }

        wf["sc_cont_window"] = {
            "class_type": "MiniMaxH3GuidedContinuationWindow",
            "inputs": win_inputs,
        }
        target_lat_idx = _output_index(win_spec, ("target_av_latent", "target_latent", "latent"), 0)
        ov_vid_idx = _output_index(win_spec, ("overlap_video_tokens", "video_tokens", "overlap_video"), 1)
        ov_aud_idx = _output_index(win_spec, ("overlap_audio_tokens", "audio_tokens", "overlap_audio"), 2)
        target_lat_ref = ["sc_cont_window", target_lat_idx]

        guide_keys = _all_input_keys(guide_spec)
        guide_inputs: dict = {}
        if guide_keys:
            if "positive" in guide_keys:
                guide_inputs["positive"] = pos_cond
            for k in ("previous_av_latent", "prev_av_latent", "av_latent"):
                if k in guide_keys:
                    guide_inputs[k] = prev_av_latent_ref
                    break
            for k in ("target_av_latent", "target_latent"):
                if k in guide_keys:
                    guide_inputs[k] = target_lat_ref
                    break
            for k in ("overlap_video_tokens", "video_overlap_tokens"):
                if k in guide_keys:
                    guide_inputs[k] = ["sc_cont_window", ov_vid_idx]
                    break
            for k in ("overlap_audio_tokens", "audio_overlap_tokens"):
                if k in guide_keys:
                    guide_inputs[k] = ["sc_cont_window", ov_aud_idx]
                    break
        else:
            guide_inputs = {
                "positive": pos_cond,
                "previous_av_latent": prev_av_latent_ref,
                "target_av_latent": target_lat_ref,
                "overlap_video_tokens": ["sc_cont_window", ov_vid_idx],
                "overlap_audio_tokens": ["sc_cont_window", ov_aud_idx],
            }

        wf["sc_tail_guide"] = {
            "class_type": "MiniMaxH3LatentTailGuide",
            "inputs": guide_inputs,
        }
        return target_lat_ref, ["sc_tail_guide", 0]

    def build_h3_scene_continuation_workflow(
        self,
        prompt: str,
        predecessor_latent_filename: str = "",
        predecessor_audio_latent_filename: str = "",
        scene_index: int = 1,
        project_id: str = "scene_chain",
        duration: float = 4.0,
        fps: int = 24,
        width: int = 832,
        height: int = 480,
        seed: int = 424242,
        overlap_frames: int = 13,
        noise_mask_filename: str = "",
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        image_mode: str = "first_frame",
        preview_crf: int = 26,
        steps_override: Optional[int] = None,
        denoise: float = 1.0,
        audio_ref_filename: str = "",
        use_target_duration_latent: bool = False,
        profile: str = "",
    ) -> dict:
        """Clean-Room per-scene AV-latent continuation workflow using ComfyUI core nodes.

        Scene 1 behaves like a standard Pass-1 draft and saves scene_001.pass1.latent.
        Scene N > 1 loads scene_{N-1}.pass1.latent (+ optional audio latent), packs via
        LTXVConcatAVLatent when available, applies optional noise mask node, samples,
        splits back via LTXVSeparateAVLatent, and saves scene_{N}.pass1.latent.
        """
        safe_proj = re.sub(r"[^A-Za-z0-9_-]", "_", str(project_id or "scene_chain")).strip("_") or "scene_chain"
        idx = max(1, int(scene_index or 1))
        scene_tag = f"scene_{idx:03d}"
        timing = self.compute_tail_padding_frames(
            duration=duration,
            fps=fps,
            overlap_frames=overlap_frames if idx > 1 else 0,
        )
        # Snap effective length to MiniMax H3's trained 17k + 5 frame grid (e.g. 124, 141, 158, 175, 226)
        raw_grid_frames = int(timing["aligned_frames"])
        if raw_grid_frames <= 5:
            h3_grid_frames = 5
        else:
            h3_grid_frames = ((raw_grid_frames - 5 + 16) // 17) * 17 + 5
        if h3_grid_frames != raw_grid_frames:
            timing = {
                **timing,
                "aligned_frames": h3_grid_frames,
                "tail_padding_frames": max(0, h3_grid_frames - (timing["requested_frames"] + timing["overlap_frames"])),
                "effective_duration": round(h3_grid_frames / float(timing["fps"]), 4),
            }

        will_use_tail_guide = bool(
            idx > 1
            and predecessor_latent_filename
            and not use_target_duration_latent
            and self.has_h3_tail_guide_nodes()
            and not noise_mask_filename
            and overlap_frames > 0
        )
        # MiniMaxH3LatentTailGuide rejects any opening guide already attached to
        # `positive` inside the latent-tail overlap (e.g. MiniMaxH3ImageToVideo
        # `first_frame` or MiniMaxH3AddGuide at frame_idx=0). Keep reference-mode
        # identity images (MiniMaxH3ReferenceToVideo ref_images.*), but drop the
        # temporal opening `first_frame` guide when tail-guide continuation is active.
        cond_first_frame_path = first_frame_path
        if (
            will_use_tail_guide
            and first_frame_path
            and not refpacks
            and _normalize_image_mode(image_mode) != "reference"
        ):
            cond_first_frame_path = None
            print(
                f"[H3SC] {safe_proj}/{scene_tag}: skipping first_frame opening guide "
                "because continuation=latent_tail_guide owns the overlap"
            )

        wf, sampler_model, pos_cond, neg_cond, empty_lat, video_vae, audio_vae, steps, _length = (
            self._build_h3_twopass_conditioning_graph(
                prompt=prompt,
                duration=timing["effective_duration"],
                fps=timing["fps"],
                width=width,
                height=height,
                first_frame_path=cond_first_frame_path,
                last_frame_path=last_frame_path,
                turbo=turbo,
                turbo_mode=turbo_mode,
                extra_lora=extra_lora,
                extra_lora_strength=extra_lora_strength,
                refpacks=refpacks,
                h3_chunk_ffn=h3_chunk_ffn,
                h3_fused_mod=h3_fused_mod,
                plato_key=plato_key,
                image_mode=image_mode,
                profile=profile,
                pass_role="pass1",
            )
        )

        latent_in: list = empty_lat
        continuation_mode = "fresh" if (idx <= 1 or not predecessor_latent_filename) else "anchor_guide"
        if idx > 1 and predecessor_latent_filename and not use_target_duration_latent:
            wf["sc_load_prev_latent"] = {
                "class_type": "LoadLatent",
                "inputs": {"latent": predecessor_latent_filename},
            }
            video_lat_ref: list = ["sc_load_prev_latent", 0]

            if noise_mask_filename and self.check_node_exists("SetLatentNoiseMask") and self.check_node_exists("LoadImageMask"):
                wf["sc_load_mask"] = {
                    "class_type": "LoadImageMask",
                    "inputs": {"image": noise_mask_filename, "channel": "red"},
                }
                wf["sc_apply_mask"] = {
                    "class_type": "SetLatentNoiseMask",
                    "inputs": {"samples": video_lat_ref, "mask": ["sc_load_mask", 0]},
                }
                video_lat_ref = ["sc_apply_mask", 0]

            if self.check_node_exists("LTXVConcatAVLatent"):
                audio_lat_ref: Optional[list] = None
                if predecessor_audio_latent_filename:
                    wf["sc_load_prev_audio"] = {
                        "class_type": "LoadLatent",
                        "inputs": {"latent": predecessor_audio_latent_filename},
                    }
                    audio_lat_ref = ["sc_load_prev_audio", 0]
                elif self.check_node_exists("LTXVSeparateAVLatent") and empty_lat:
                    wf["sc_sep_empty_av"] = {
                        "class_type": "LTXVSeparateAVLatent",
                        "inputs": {"av_latent": empty_lat},
                    }
                    audio_lat_ref = ["sc_sep_empty_av", 1]
                if audio_lat_ref:
                    wf["sc_concat_av"] = {
                        "class_type": "LTXVConcatAVLatent",
                        "inputs": {"video_latent": video_lat_ref, "audio_latent": audio_lat_ref},
                    }
                    latent_in = ["sc_concat_av", 0]
                else:
                    latent_in = video_lat_ref
            else:
                latent_in = video_lat_ref

            if self.has_h3_tail_guide_nodes() and not noise_mask_filename and overlap_frames > 0:
                latent_in, pos_cond = self._build_h3_tail_guide_graph(
                    wf=wf,
                    prev_av_latent_ref=latent_in,
                    pos_cond=pos_cond,
                    requested_frames=timing["requested_frames"],
                    overlap_frames=timing["overlap_frames"],
                    fps=timing["fps"],
                    width=width,
                    height=height,
                )
                continuation_mode = "latent_tail_guide"
                print(
                    f"[H3SC] {safe_proj}/{scene_tag}: continuation=latent_tail_guide "
                    f"(overlap={timing['overlap_frames']}fr, ext={timing['requested_frames']}fr)"
                )
            else:
                continuation_mode = "masked_latent" if noise_mask_filename else "raw_latent"

        has_add_guide = self.check_node_exists("MiniMaxH3AddGuide")
        guide_inputs: dict = {}

        # BExplainsRefPackToH3 does not accept first_frame_path directly; anchor the
        # continuation start frame via MiniMaxH3AddGuide at frame_idx=0 when NOT using
        # latent_tail_guide (which already anchors the overlap and rejects opening guides).
        if (
            refpacks
            and first_frame_path
            and os.path.isfile(first_frame_path)
            and has_add_guide
            and continuation_mode != "latent_tail_guide"
        ):
            try:
                ff_guide_name = self.upload_image(first_frame_path)
                wf["sc_ff_guide_img"] = {"class_type": "LoadImage", "inputs": {"image": ff_guide_name}}
                wf["sc_ff_guide_scale"] = {
                    "class_type": "ImageScale",
                    "inputs": {
                        "image": ["sc_ff_guide_img", 0],
                        "upscale_method": "lanczos",
                        "width": max(64, (int(width) // 32) * 32),
                        "height": max(64, (int(height) // 32) * 32),
                        "crop": "center",
                    },
                }
                guide_inputs["vae"] = video_vae
                guide_inputs["image"] = ["sc_ff_guide_scale", 0]
                print(f"[H3SC] {safe_proj}/{scene_tag}: first_frame_guide=ON ({os.path.basename(first_frame_path)})")
            except Exception as ex_ff:
                print(f"[H3SC] WARN {safe_proj}/{scene_tag}: first_frame_guide failed: {ex_ff}")

        if audio_ref_filename:
            has_load_aud = self.check_node_exists("LoadAudio")
            has_vhs_aud = self.check_node_exists("VHS_LoadAudio")
            if has_add_guide and (has_load_aud or has_vhs_aud):
                if has_load_aud:
                    wf["sc_ref_audio"] = {"class_type": "LoadAudio", "inputs": {"audio": audio_ref_filename}}
                elif has_vhs_aud:
                    wf["sc_ref_audio"] = {"class_type": "VHS_LoadAudio", "inputs": {"audio_file": audio_ref_filename}}
                if "sc_ref_audio" in wf:
                    guide_inputs["audio_vae"] = audio_vae
                    guide_inputs["audio"] = ["sc_ref_audio", 0]
                    print(f"[H3SC] {safe_proj}/{scene_tag}: audio_guide=ON ({audio_ref_filename})")
            else:
                print(
                    f"[H3SC] WARN {safe_proj}/{scene_tag}: audio_guide=SKIPPED "
                    f"(MiniMaxH3AddGuide={has_add_guide}, LoadAudio={has_load_aud}, VHS_LoadAudio={has_vhs_aud})"
                )

        if guide_inputs:
            wf["sc_add_guide_av"] = {
                "class_type": "MiniMaxH3AddGuide",
                "inputs": {
                    "positive": pos_cond,
                    "latent": latent_in,
                    "frame_idx": 0,
                    **guide_inputs,
                },
            }
            pos_cond = ["sc_add_guide_av", 0]

        # Exact audio-latent lock for lipsync: encode the guide vocal audio into the H3
        # audio latent and freeze it with noise_mask=0.0 so the sampler cannot drift away
        # from the actual song timing while denoising video frames.
        if (
            "sc_ref_audio" in wf
            and not noise_mask_filename
            and continuation_mode != "latent_tail_guide"
            and self.check_node_exists("VAEEncodeAudio")
            and self.check_node_exists("LTXVSeparateAVLatent")
            and self.check_node_exists("LTXVConcatAVLatent")
            and self.check_node_exists("SetLatentNoiseMask")
            and self.check_node_exists("SolidMask")
        ):
            wf["sc_sep_init_av"] = {
                "class_type": "LTXVSeparateAVLatent",
                "inputs": {"av_latent": latent_in},
            }
            wf["sc_enc_guide_audio"] = {
                "class_type": "VAEEncodeAudio",
                "inputs": {"audio": ["sc_ref_audio", 0], "vae": audio_vae},
            }
            wf["sc_aud_lock_mask"] = {
                "class_type": "SolidMask",
                "inputs": {"value": 0.0, "width": 64, "height": 64},
            }
            wf["sc_lock_guide_audio"] = {
                "class_type": "SetLatentNoiseMask",
                "inputs": {"samples": ["sc_enc_guide_audio", 0], "mask": ["sc_aud_lock_mask", 0]},
            }
            wf["sc_concat_locked_av"] = {
                "class_type": "LTXVConcatAVLatent",
                "inputs": {
                    "video_latent": ["sc_sep_init_av", 0],
                    "audio_latent": ["sc_lock_guide_audio", 0],
                },
            }
            latent_in = ["sc_concat_locked_av", 0]
            print(f"[H3SC] {safe_proj}/{scene_tag}: audio_latent_lock=ON ({audio_ref_filename})")

        eff_steps = max(1, min(100, int(steps_override))) if steps_override else steps
        eff_denoise = max(0.05, min(1.0, float(denoise)))
        pdd_cfg = None
        if (turbo_mode or "").strip().lower() == "pdd_acc" and turbo and eff_denoise >= 0.999:
            resolved_pdd = self.resolve_minimax_models(plato_key=plato_key)
            pdd_cfg = self.resolve_obvpm_pdd_acc(resolved_pdd["unet"])

        if pdd_cfg:
            pdd_inputs = {
                "model": sampler_model,
                pdd_cfg["param_name"]: pdd_cfg["file"],
            }
            ai = pdd_cfg.get("all_inputs") or {}
            if "nfe" in ai:
                spec_nfe = ai["nfe"]
                if isinstance(spec_nfe, (list, tuple)) and spec_nfe and isinstance(spec_nfe[0], list):
                    opts = spec_nfe[0]
                    if "8" in opts:
                        pdd_inputs["nfe"] = "8"
                    elif 8 in opts:
                        pdd_inputs["nfe"] = 8
                    elif opts:
                        pdd_inputs["nfe"] = opts[0]
                else:
                    pdd_inputs["nfe"] = "8"
            if "partition" in ai:
                pdd_inputs["partition"] = ""
            if "lora_strength" in ai:
                pdd_inputs["lora_strength"] = 1.0
            if "head_strength" in ai:
                pdd_inputs["head_strength"] = 1.0
            if "on_off_grid" in ai:
                spec = ai["on_off_grid"]
                if isinstance(spec, (list, tuple)) and spec and isinstance(spec[0], list) and spec[0]:
                    pdd_inputs["on_off_grid"] = "clamp" if "clamp" in spec[0] else spec[0][0]
            if "enabled" in ai:
                pdd_inputs["enabled"] = True
            wf["pdd_acc"] = {
                "class_type": "MiniMaxH3PDDAccApply",
                "inputs": pdd_inputs,
            }
            pdd_model_ref = ["pdd_acc", pdd_cfg["model_idx"]]
            pdd_sigmas_ref = ["pdd_acc", pdd_cfg["sigmas_idx"]]
            wf["sc_noise"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": int(seed)}}
            wf["sc_guider"] = {
                "class_type": "BasicGuider",
                "inputs": {"model": pdd_model_ref, "conditioning": pos_cond},
            }
            wf["sc_sampler_select"] = {
                "class_type": "KSamplerSelect",
                "inputs": {"sampler_name": "euler"},
            }
            wf["9"] = {
                "class_type": "SamplerCustomAdvanced",
                "inputs": {
                    "noise": ["sc_noise", 0],
                    "guider": ["sc_guider", 0],
                    "sampler": ["sc_sampler_select", 0],
                    "sigmas": pdd_sigmas_ref,
                    "latent_image": latent_in,
                },
            }
            print(
                f"[H3SC] {safe_proj}/{scene_tag}: "
                f"pdd_acc={os.path.basename(pdd_cfg['file'])} steps=8 sampler=euler"
            )
        else:
            wf["9"] = {
                "class_type": "KSampler",
                "inputs": {
                    "model": sampler_model,
                    "seed": int(seed),
                    "steps": eff_steps,
                    "cfg": 1.0,
                    "sampler_name": "res_multistep",
                    "scheduler": "simple",
                    "positive": pos_cond,
                    "negative": neg_cond,
                    "latent_image": latent_in,
                    "denoise": eff_denoise,
                },
            }
            print(
                f"[H3SC] {safe_proj}/{scene_tag}: "
                f"turbo_mode={turbo_mode or 'turbo'} steps={eff_steps} sampler=res_multistep"
            )

        save_video_ref: list = ["9", 0]
        if self.check_node_exists("LTXVSeparateAVLatent"):
            wf["sc_sep_av"] = {
                "class_type": "LTXVSeparateAVLatent",
                "inputs": {"av_latent": ["9", 0]},
            }
            save_video_ref = ["sc_sep_av", 0]
            wf["sc_save_audio_latent"] = {
                "class_type": "SaveLatent",
                "inputs": {
                    "samples": ["sc_sep_av", 1],
                    "filename_prefix": f"tA_H3Scenes/{safe_proj}/{scene_tag}.pass1.audio",
                },
            }

        wf["sc_save_latent"] = {
            "class_type": "SaveLatent",
            "inputs": {
                "samples": save_video_ref,
                "filename_prefix": f"tA_H3Scenes/{safe_proj}/{scene_tag}.pass1",
            },
        }

        wf["10"] = {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["9", 0], "vae": video_vae},
        }
        audio_ref: Optional[list] = None
        if self.check_node_exists("VAEDecodeAudio"):
            wf["11"] = {
                "class_type": "VAEDecodeAudio",
                "inputs": {"samples": ["9", 0], "vae": audio_vae},
            }
            audio_ref = ["11", 0]

        self._append_h3_twopass_video_export(
            wf=wf,
            images_ref=["10", 0],
            fps=float(timing["fps"]),
            filename_prefix=f"tA_H3Scenes/{safe_proj}/{scene_tag}_preview_{uuid.uuid4().hex[:6]}",
            audio_ref=audio_ref,
            crf=preview_crf,
            prefix_id="sc_preview",
            save_output=False,
        )
        return wf

    def render_h3_scene_draft(
        self,
        project_id: str,
        scene_index: int,
        prompt: str,
        duration: float,
        fps: int,
        width: int,
        height: int,
        seed: int,
        preview_dest_path: str,
        latent_dest_path: str,
        audio_latent_dest_path: str = "",
        predecessor_latent_path: str = "",
        predecessor_audio_latent_path: str = "",
        overlap_frames: int = 13,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        turbo: bool = True,
        turbo_mode: str = "",
        extra_lora: Optional[str] = None,
        extra_lora_strength: float = 0.85,
        refpacks: Optional[List[dict]] = None,
        h3_chunk_ffn: bool = False,
        h3_fused_mod: bool = False,
        plato_key: str = "",
        image_mode: str = "first_frame",
        preview_crf: int = 24,
        steps_override: Optional[int] = None,
        denoise: float = 1.0,
        audio_path: Optional[str] = None,
        configured_comfy_dir: str = "",
        profile: str = "",
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[bool, dict | str]:
        """Executes a single scene Pass-1 draft inside an H3 AV-latent continuation chain."""
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."
        prereq = self.check_h3_twopass_prerequisites()
        if not prereq["ok"]:
            return False, f"Fehlende ComfyUI-Nodes für H3 Scene Manager: {', '.join(prereq['missing_nodes'])}"

        idx = max(1, int(scene_index or 1))
        safe_proj = re.sub(r"[^A-Za-z0-9_-]", "_", str(project_id or "scene_chain")).strip("_") or "scene_chain"
        timing = self.compute_tail_padding_frames(
            duration=duration,
            fps=fps,
            overlap_frames=overlap_frames if idx > 1 else 0,
        )
        # Snap effective length to MiniMax H3's trained 17k + 5 frame grid (e.g. 124, 141, 158, 175, 226)
        raw_grid_frames = int(timing["aligned_frames"])
        if raw_grid_frames <= 5:
            h3_grid_frames = 5
        else:
            h3_grid_frames = ((raw_grid_frames - 5 + 16) // 17) * 17 + 5
        if h3_grid_frames != raw_grid_frames:
            timing = {
                **timing,
                "aligned_frames": h3_grid_frames,
                "tail_padding_frames": max(0, h3_grid_frames - (timing["requested_frames"] + timing["overlap_frames"])),
                "effective_duration": round(h3_grid_frames / float(timing["fps"]), 4),
            }

        wants_continuation = bool(idx > 1 and (overlap_frames > 0 or bool(predecessor_latent_path)))
        staged_prev_lat = ""
        staged_prev_aud = ""
        if wants_continuation:
            if not predecessor_latent_path or not os.path.isfile(predecessor_latent_path):
                return False, f"PREDECESSOR_MISSING: Szene {idx - 1} hat noch keinen gespeicherten pass1.latent."
            if progress_callback:
                progress_callback(4, f"Szene #{idx}: Lade Vorgänger-Latent...")
            ok_st, st_name = self.stage_latent_to_comfy(
                predecessor_latent_path,
                f"tA_h3sc_{safe_proj}_s{idx - 1:03d}.latent",
                configured_comfy_dir=configured_comfy_dir,
            )
            if not ok_st:
                return False, st_name
            staged_prev_lat = st_name

            if predecessor_audio_latent_path and os.path.isfile(predecessor_audio_latent_path):
                ok_aud, aud_name = self.stage_latent_to_comfy(
                    predecessor_audio_latent_path,
                    f"tA_h3sc_{safe_proj}_s{idx - 1:03d}.audio.latent",
                    configured_comfy_dir=configured_comfy_dir,
                )
                if ok_aud:
                    staged_prev_aud = aud_name

        if progress_callback:
            progress_callback(8, f"Szene #{idx}: Erstelle AV-Latent-Draft-Workflow...")

        uploaded_audio_name = ""
        if audio_path and os.path.isfile(audio_path):
            try:
                uploaded_audio_name = self.upload_audio(audio_path)
            except Exception as ex_aud:
                if progress_callback:
                    progress_callback(9, f"Szene #{idx}: Audio-Upload übersprungen ({ex_aud})")

        use_tail_guide = bool(
            wants_continuation
            and staged_prev_lat
            and overlap_frames > 0
            and self.has_h3_tail_guide_nodes()
        )
        continuation_mode = (
            "fresh" if not wants_continuation else ("latent_tail_guide" if use_tail_guide else "anchor_guide")
        )
        if progress_callback:
            if not wants_continuation and idx > 1:
                progress_callback(9, f"Szene #{idx}: Eigenständiger Schnitt (kein Vorgänger-Latent).")
            elif idx > 1 and use_tail_guide:
                progress_callback(9, f"Szene #{idx}: Nutze nahtlosen AV-Latent Tail Guide ({overlap_frames}fr Overlap)...")
            elif idx > 1:
                progress_callback(9, f"Szene #{idx}: Anchor-Fallback (MiniMaxH3LatentTailGuide nicht installiert).")

        try:
            wf = self.build_h3_scene_continuation_workflow(
                prompt=prompt,
                predecessor_latent_filename=staged_prev_lat,
                predecessor_audio_latent_filename=staged_prev_aud,
                scene_index=idx,
                project_id=safe_proj,
                duration=duration,
                fps=fps,
                width=width,
                height=height,
                seed=seed,
                overlap_frames=overlap_frames,
                first_frame_path=first_frame_path,
                last_frame_path=last_frame_path,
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
                denoise=denoise,
                audio_ref_filename=uploaded_audio_name,
                use_target_duration_latent=(not use_tail_guide),
                profile=profile,
            )
        except Exception as ex:
            return False, f"Fehler beim Erstellen des H3 Scene Manager-Workflows: {ex}"

        if progress_callback:
            progress_callback(12, f"Szene #{idx}: Rendere Pass-1-Draft in ComfyUI...")
        try:
            outputs = self._execute_with_pdd_acc_retry(
                wf,
                timeout=2400,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
        except Exception as ex:
            ex_text = str(ex)
            aud_match = re.search(
                r"previous_av_latent audio temporal length must be\s+(\d+)\s+for\s+(\d+)\s+frames,\s+got\s+(\d+)",
                ex_text,
                re.IGNORECASE,
            )
            can_retry_aud = bool(
                aud_match
                and predecessor_audio_latent_path
                and os.path.isfile(predecessor_audio_latent_path)
                and "sc_load_prev_audio" in wf
                and abs(int(aud_match.group(1)) - int(aud_match.group(3))) <= 8
            )
            if not can_retry_aud:
                return False, f"ComfyUI H3 Scene Manager Draft fehlgeschlagen: {ex}"

            import tempfile

            exp_t = int(aud_match.group(1))
            vid_fr = int(aud_match.group(2))
            got_t = int(aud_match.group(3))
            tmp_aud = ""
            try:
                fd, tmp_aud = tempfile.mkstemp(prefix="h3sc_aud_align_", suffix=".latent")
                os.close(fd)
                ok_al, msg_al = self._align_h3_audio_latent_safetensors(
                    predecessor_audio_latent_path, tmp_aud, exp_t
                )
                if not ok_al:
                    return False, f"ComfyUI H3 Scene Manager Draft fehlgeschlagen: {ex} (Auto-Align: {msg_al})"
                ok_st_aud, aligned_name = self.stage_latent_to_comfy(
                    tmp_aud,
                    f"tA_h3sc_{safe_proj}_s{max(1, idx - 1):03d}_aligned_{exp_t}.audio.latent",
                    configured_comfy_dir=configured_comfy_dir,
                )
                if not ok_st_aud or not aligned_name:
                    return False, f"ComfyUI H3 Scene Manager Draft fehlgeschlagen: {ex} (Auto-Align Staging: {aligned_name})"
                wf["sc_load_prev_audio"]["inputs"]["latent"] = aligned_name
                print(
                    f"[H3SC] {safe_proj}/scene_{idx:03d}: auto-aligned predecessor audio latent "
                    f"{got_t} -> {exp_t} for {vid_fr} frames; retrying once."
                )
                if progress_callback:
                    progress_callback(
                        12,
                        f"Szene #{idx}: Audio-Latent ({got_t} → {exp_t}) automatisch angepasst, starte erneut...",
                    )
                outputs = self._execute_with_pdd_acc_retry(
                    wf,
                    timeout=2400,
                    progress_callback=progress_callback,
                    cancel_check=cancel_check,
                )
            except Exception as ex_retry:
                return False, f"ComfyUI H3 Scene Manager Draft fehlgeschlagen: {ex_retry}"
            finally:
                if tmp_aud and os.path.isfile(tmp_aud):
                    try:
                        os.remove(tmp_aud)
                    except Exception:
                        pass

        video_item = None
        latent_item = None
        audio_latent_item = None
        for item in outputs or []:
            fn = str(item.get("filename") or "").lower()
            if not video_item and fn.endswith((".mp4", ".webm", ".mkv", ".mov")):
                video_item = item
            elif fn.endswith(".latent"):
                if ".audio" in fn or "_audio" in fn:
                    if not audio_latent_item:
                        audio_latent_item = item
                elif not latent_item:
                    latent_item = item

        if not video_item:
            return False, f"Szene #{idx}: Draft beendet, aber kein Vorschau-Video erzeugt."
        if not latent_item:
            return False, f"Szene #{idx}: Draft beendet, aber keine pass1.latent erzeugt."

        try:
            if not self._download_comfy_artifact(video_item, preview_dest_path):
                return False, f"Szene #{idx}: Vorschau-Video konnte nicht gespeichert werden."
            if not self._download_comfy_artifact(latent_item, latent_dest_path):
                return False, f"Szene #{idx}: pass1.latent konnte nicht gespeichert werden."
            saved_audio_lat = ""
            if audio_latent_item and audio_latent_dest_path:
                if self._download_comfy_artifact(audio_latent_item, audio_latent_dest_path):
                    saved_audio_lat = audio_latent_dest_path
        except Exception as ex:
            return False, f"Szene #{idx}: Fehler beim Speichern der Artefakte: {ex}"

        return True, {
            "preview_path": preview_dest_path,
            "latent_path": latent_dest_path,
            "audio_latent_path": saved_audio_lat,
            "continuation_mode": continuation_mode,
            "timing": timing,
        }

    def check_vocal_isolation_status(self) -> Dict[str, Any]:
        """Inspect ComfyUI availability of vocal isolation nodes and models."""
        if not self.is_alive():
            return {
                "ok": True,
                "ready": False,
                "comfy_alive": False,
                "backend": "",
                "has_melband_node": False,
                "melband_model": "",
                "has_audio_sep": False,
                "has_save_audio": False,
                "message": "ComfyUI ist nicht erreichbar.",
            }
        has_load_aud = self.check_node_exists("LoadAudio") or self.check_node_exists("VHS_LoadAudio")
        has_save_aud = self.check_node_exists("SaveAudio") or self.check_node_exists("SaveAudioFLAC")
        has_melband = (
            self.check_node_exists("MelBandRoFormerModelLoader")
            and self.check_node_exists("MelBandRoFormerSampler")
        )
        has_audio_sep = self.check_node_exists("AudioSeparation")
        melband_model = ""
        if has_melband:
            try:
                oi = self._request("/api/object_info/MelBandRoFormerModelLoader", timeout=15) or {}
                spec = (((oi.get("MelBandRoFormerModelLoader") or {}).get("input") or {}).get("required") or {}).get("model_name")
                models: List[str] = []
                if isinstance(spec, list) and spec and isinstance(spec[0], list):
                    models = [str(m) for m in spec[0] if m]
                if models:
                    preferred = [m for m in models if "vocal" in m.lower() or "roformer" in m.lower()]
                    melband_model = preferred[0] if preferred else models[0]
            except Exception as ex_oi:
                print(f"[H3SC] MelBandRoFormer model probe warning: {ex_oi}")

        if has_load_aud and has_save_aud and has_melband and melband_model:
            return {
                "ok": True,
                "ready": True,
                "comfy_alive": True,
                "backend": "melbandroformer",
                "has_melband_node": True,
                "melband_model": melband_model,
                "has_audio_sep": has_audio_sep,
                "has_save_audio": True,
                "message": f"MelBandRoFormer bereit ({melband_model}).",
            }
        if has_load_aud and has_save_aud and has_audio_sep:
            return {
                "ok": True,
                "ready": True,
                "comfy_alive": True,
                "backend": "audio_separation",
                "has_melband_node": has_melband,
                "melband_model": melband_model,
                "has_audio_sep": True,
                "has_save_audio": True,
                "message": "AudioSeparation (Demucs) bereit.",
            }
        if has_melband and not melband_model:
            msg = "ComfyUI-MelBandRoFormer ist installiert, aber das Modell 'MelBandRoformer_fp16.safetensors' fehlt (bitte unter Models herunterladen)."
        elif not has_melband and not has_audio_sep:
            msg = "Node 'ComfyUI-MelBandRoFormer' fehlt (und kein AudioSeparation/Demucs gefunden). Bitte im Nodes-/Models-Tab installieren."
        else:
            msg = "LoadAudio/SaveAudio-Nodes fehlen in ComfyUI."
        return {
            "ok": True,
            "ready": False,
            "comfy_alive": True,
            "backend": "",
            "has_melband_node": has_melband,
            "melband_model": melband_model,
            "has_audio_sep": has_audio_sep,
            "has_save_audio": has_save_aud,
            "message": msg,
        }

    def isolate_vocals_audio(
        self,
        audio_path: str,
        dest_wav_path: str,
        progress_callback=None,
        cancel_check=None,
        timeout: int = 600,
    ) -> Tuple[bool, str]:
        """Isolate clean vocals from a mixed music track via ComfyUI for sharper lipsync guidance.

        Supports MelBandRoFormer (preferred, best vocal clarity) and Demucs/AudioSeparation nodes.
        Returns (True, dest_wav_path) on success or (False, error_message) if unavailable/failed.
        """
        if not audio_path or not os.path.isfile(audio_path):
            return False, "Audio-Datei für Vocal-Isolation nicht gefunden."
        if not self.is_alive(timeout=6.0, retries=3, retry_delay=1.5):
            return False, "ComfyUI ist nicht erreichbar."

        has_load_aud = self.check_node_exists("LoadAudio")
        has_vhs_aud = self.check_node_exists("VHS_LoadAudio")
        has_save_aud = self.check_node_exists("SaveAudio")
        has_save_flac = self.check_node_exists("SaveAudioFLAC")
        if not (has_load_aud or has_vhs_aud) or not (has_save_aud or has_save_flac):
            return False, "ComfyUI hat keine LoadAudio/SaveAudio-Nodes für Vocal-Isolation."

        has_melband = (
            self.check_node_exists("MelBandRoFormerModelLoader")
            and self.check_node_exists("MelBandRoFormerSampler")
        )
        has_audio_sep = self.check_node_exists("AudioSeparation")
        if not has_melband and not has_audio_sep:
            return (
                False,
                "Kein Vocal-Isolation-Node in ComfyUI gefunden "
                "(benötigt MelBandRoFormerModelLoader/Sampler oder AudioSeparation/Demucs).",
            )

        melband_model = ""
        if has_melband:
            try:
                oi = self._request("/api/object_info/MelBandRoFormerModelLoader", timeout=15) or {}
                spec = (((oi.get("MelBandRoFormerModelLoader") or {}).get("input") or {}).get("required") or {}).get("model_name")
                models: List[str] = []
                if isinstance(spec, list) and spec and isinstance(spec[0], list):
                    models = [str(m) for m in spec[0] if m]
                if models:
                    preferred = [m for m in models if "vocal" in m.lower() or "roformer" in m.lower()]
                    melband_model = preferred[0] if preferred else models[0]
            except Exception as ex_oi:
                print(f"[H3SC] MelBandRoFormer model probe warning: {ex_oi}")
            if not melband_model:
                has_melband = False

        if not has_melband and not has_audio_sep:
            return (
                False,
                "Kein MelBandRoFormer-Modell installiert und kein AudioSeparation-Node verfügbar.",
            )

        if progress_callback:
            label = "MelBandRoFormer" if has_melband else "AudioSeparation (Demucs)"
            progress_callback(10, f"Isoliere Vocals für Lipsync via {label}...")

        try:
            uploaded_name = self.upload_audio(audio_path, overwrite=True)
        except Exception as ex_up:
            return False, f"Vocal-Isolation Audio-Upload fehlgeschlagen: {ex_up}"

        uid = uuid.uuid4().hex[:8]
        wf: Dict[str, Any] = {}
        if has_load_aud:
            wf["va_load"] = {"class_type": "LoadAudio", "inputs": {"audio": uploaded_name}}
        else:
            wf["va_load"] = {"class_type": "VHS_LoadAudio", "inputs": {"audio_file": uploaded_name}}

        if has_melband:
            wf["va_model"] = {
                "class_type": "MelBandRoFormerModelLoader",
                "inputs": {"model_name": melband_model},
            }
            wf["va_sep"] = {
                "class_type": "MelBandRoFormerSampler",
                "inputs": {"model": ["va_model", 0], "audio": ["va_load", 0]},
            }
            vocals_ref = ["va_sep", 0]
        else:
            wf["va_sep"] = {
                "class_type": "AudioSeparation",
                "inputs": {"audio": ["va_load", 0]},
            }
            # AudioSeparation returns (bass, drums, other, vocals)
            vocals_ref = ["va_sep", 3]

        save_prefix = f"tA_Vocals_{uid}"
        if has_save_flac:
            wf["va_save"] = {
                "class_type": "SaveAudioFLAC",
                "inputs": {"audio": vocals_ref, "filename_prefix": save_prefix},
            }
        else:
            wf["va_save"] = {
                "class_type": "SaveAudio",
                "inputs": {"audio": vocals_ref, "filename_prefix": save_prefix},
            }

        try:
            prompt_id = self.queue_prompt(wf)
            self.wait_for_completion(
                prompt_id=prompt_id,
                timeout=timeout,
                progress_callback=progress_callback,
                cancel_check=cancel_check,
            )
            hist = self.get_history(prompt_id, timeout=25)
        except Exception as ex_run:
            return False, f"ComfyUI Vocal-Isolation fehlgeschlagen: {ex_run}"

        audio_item = None
        entry = hist.get(prompt_id) or {}
        for _nid, node_out in (entry.get("outputs") or {}).items():
            if not isinstance(node_out, dict):
                continue
            for key in ("audio", "audios"):
                items = node_out.get(key)
                if isinstance(items, list):
                    for it in items:
                        if isinstance(it, dict) and str(it.get("filename") or "").strip():
                            audio_item = it
                            break
                if audio_item:
                    break
            if audio_item:
                break

        if not audio_item:
            return False, "Vocal-Isolation beendet, aber keine Audio-Ausgabe erhalten."

        dest_dir = os.path.dirname(os.path.abspath(dest_wav_path))
        os.makedirs(dest_dir, exist_ok=True)
        raw_ext = os.path.splitext(str(audio_item.get("filename") or ""))[1].lower() or ".flac"
        tmp_dl = os.path.join(dest_dir, f".vocals_tmp_{uid}{raw_ext}")
        try:
            if not self._download_comfy_artifact(audio_item, tmp_dl):
                return False, "Download der isolierten Vocal-Spur fehlgeschlagen."
            if tmp_dl.lower().endswith(".wav") and dest_wav_path.lower().endswith(".wav"):
                shutil.move(tmp_dl, dest_wav_path)
            else:
                cmd = [
                    "ffmpeg", "-y", "-i", tmp_dl,
                    "-ar", "32000", "-ac", "1", "-c:a", "pcm_s16le",
                    dest_wav_path,
                ]
                no_win = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, creationflags=no_win)
                if proc.returncode != 0 or not os.path.isfile(dest_wav_path):
                    return False, f"FFmpeg-Konvertierung der Vocal-Spur fehlgeschlagen: {(proc.stderr or '')[:240]}"
            return True, dest_wav_path
        except Exception as ex_dl:
            return False, f"Fehler beim Speichern der Vocal-Spur: {ex_dl}"
        finally:
            try:
                if os.path.isfile(tmp_dl):
                    os.remove(tmp_dl)
            except Exception:
                pass






