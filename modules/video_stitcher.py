"""Video Stitcher and Post-Processing Module using FFmpeg.

Supports:
- Lossless/fast concatenation of storyboard segments
- Seamless crossfading transitions
- Upscaling from Eco resolutions (e.g. 480p) to 1080p Full HD
- Audio soundtrack replacement / mixing (e.g. with tA-MusicMaker tracks)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

NO_WINDOW_FLAG = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

UPSCALE_TARGETS: Dict[str, Tuple[int, int]] = {
    "1080p": (1080, 1920),
    "2k": (1440, 2560),
    "4k": (2160, 3840),
}


def normalize_upscale_target(target: Optional[str]) -> str:
    raw = str(target or "1080p").strip().lower()
    if raw in ("2k", "1440p", "qhd", "2560x1440"):
        return "2k"
    if raw in ("4k", "2160p", "uhd", "3840x2160"):
        return "4k"
    return "1080p"


def get_upscale_dimensions(target: Optional[str]) -> Tuple[int, int]:
    """Returns (short_edge, long_edge) for the given upscale target ('1080p', '2k', '4k')."""
    return UPSCALE_TARGETS[normalize_upscale_target(target)]


def probe_video_info(video_path: str) -> Dict[str, Any]:
    """Returns basic metadata (width, height, fps, duration) for a video file via ffprobe."""
    info: Dict[str, Any] = {"width": 0, "height": 0, "fps": 24.0, "duration": 0.0}
    if not video_path or not os.path.isfile(video_path):
        return info
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return info
    try:
        cmd = [
            ffprobe, "-v", "quiet", "-print_format", "json",
            "-show_streams", "-show_format", os.path.abspath(video_path),
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15, creationflags=NO_WINDOW_FLAG)
        if res.returncode == 0 and res.stdout:
            data = json.loads(res.stdout)
            for s in data.get("streams", []):
                if s.get("codec_type") == "video":
                    info["width"] = int(s.get("width") or 0)
                    info["height"] = int(s.get("height") or 0)
                    rate_str = str(s.get("r_frame_rate") or s.get("avg_frame_rate") or "24/1")
                    if "/" in rate_str:
                        num, den = rate_str.split("/", 1)
                        if float(den) > 0:
                            info["fps"] = round(float(num) / float(den), 3)
                    elif rate_str:
                        info["fps"] = float(rate_str)
                    if s.get("duration"):
                        info["duration"] = float(s["duration"])
                    break
            if not info["duration"] and data.get("format", {}).get("duration"):
                info["duration"] = float(data["format"]["duration"])
    except Exception:
        pass
    return info


def upscale_video_ffmpeg(
    video_path: str,
    output_path: str,
    target_res: str = "2k",
    crf: int = 17,
    preset: str = "slow",
) -> Tuple[bool, str]:
    """Upscales a video to 1080p, 2K (1440p), or 4K (2160p) using FFmpeg Lanczos + subtle sharpening."""
    if not os.path.isfile(video_path):
        return False, f"Videodatei nicht gefunden: {video_path}"
    if not is_ffmpeg_available():
        return False, "FFmpeg ist nicht verfügbar."

    short_edge, _long_edge = get_upscale_dimensions(target_res)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    # Preserve exact aspect ratio while scaling the shortest edge to target (divisible by 2 for H.264)
    vf = (
        f"scale='if(gt(ih,iw),{short_edge},if(eq(iw,ih),{short_edge},-2))':"
        f"'if(gt(ih,iw),-2,if(eq(iw,ih),{short_edge},{short_edge}))':"
        f"flags=lanczos+accurate_rnd+full_chroma_inp,"
        f"unsharp=5:5:0.30:5:5:0.0"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", os.path.abspath(video_path),
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", preset,
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        os.path.abspath(output_path),
    ]
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=900, creationflags=NO_WINDOW_FLAG)
        if res.returncode != 0:
            return False, f"FFmpeg Upscale Fehler: {res.stderr[-400:]}"
        return True, output_path
    except Exception as ex:
        return False, str(ex)


def upscale_video_1080p(video_path: str, output_path: str) -> Tuple[bool, str]:
    """Backward-compatible wrapper for 1080p FFmpeg Lanczos upscaling."""
    return upscale_video_ffmpeg(video_path, output_path, target_res="1080p")


def is_ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def _escape_ffmpeg_filter_path(path: str) -> str:
    """Escape a filesystem path for FFmpeg filter arguments (e.g. lut3d=file=...)."""
    escaped = os.path.abspath(path).replace("\\", "/")
    escaped = escaped.replace(":", "\\:").replace("'", "\\'")
    return escaped


def concat_segments(
    segment_paths: List[str],
    output_path: str,
    upscale_1080p: bool = False,
    bgm_path: Optional[str] = None,
    bgm_volume: float = 0.8,
    native_audio_volume: float = 1.0,
    lut_path: Optional[str] = None,
    upscale_target: str = "1080p",
) -> Tuple[bool, str]:
    """Stitches multiple video clips into a single continuous video file."""
    if not segment_paths:
        return False, "Keine Segmente zum Zusammenfügen angegeben."

    if not is_ffmpeg_available():
        return False, "FFmpeg ist auf diesem System nicht im PATH gefunden worden."

    valid_paths = [p for p in segment_paths if os.path.isfile(p)]
    if not valid_paths:
        return False, "Keine der angegebenen Segment-Dateien existiert auf der Festplatte."

    # If only 1 segment and no post-processing needed, just copy or simple convert
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    temp_dir = tempfile.mkdtemp(prefix="tavideo_stitch_")
    concat_list_file = os.path.join(temp_dir, "concat_list.txt")

    try:
        # Create concat list for ffmpeg
        with open(concat_list_file, "w", encoding="utf-8") as f:
            for p in valid_paths:
                abs_p = os.path.abspath(p)
                if "\n" in abs_p or "\r" in abs_p:
                    continue
                # FFmpeg requires escaped forward slashes and escaped single quotes
                escaped = abs_p.replace("\\", "/").replace("'", "'\\''")
                f.write(f"file '{escaped}'\n")

        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list_file]

        has_bgm = bool(bgm_path and os.path.isfile(bgm_path))
        if has_bgm:
            cmd.extend(["-i", os.path.abspath(bgm_path)])

        # Build video filter chain (LUT color grading + optional 1080p Lanczos upscale)
        vf_filters: List[str] = []
        if lut_path and os.path.isfile(lut_path):
            vf_filters.append(f"lut3d=file='{_escape_ffmpeg_filter_path(lut_path)}'")
        if upscale_1080p:
            short_edge, _long_edge = get_upscale_dimensions(upscale_target)
            vf_filters.append(
                f"scale='if(gt(ih,iw),{short_edge},if(eq(iw,ih),{short_edge},-2))':'if(gt(ih,iw),-2,if(eq(iw,ih),{short_edge},{short_edge}))':flags=lanczos+accurate_rnd+full_chroma_inp"
            )
        video_filter = ",".join(vf_filters)

        import math
        safe_native_vol = float(native_audio_volume) if math.isfinite(float(native_audio_volume)) else 1.0
        safe_bgm_vol = float(bgm_volume) if math.isfinite(float(bgm_volume)) else 0.25
        audio_filter = (
            f"[0:a]volume={max(0.0, min(5.0, safe_native_vol))}[a0];"
            f"[1:a]volume={max(0.0, min(5.0, safe_bgm_vol))}[a1];"
            f"[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )

        if video_filter and has_bgm:
            cmd.extend([
                "-filter_complex",
                f"[0:v]{video_filter}[vout];{audio_filter}",
                "-map", "[vout]",
                "-map", "[aout]",
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "19",
                "-c:a", "aac",
                "-b:a", "256k",
            ])
        elif video_filter:
            cmd.extend([
                "-vf", video_filter,
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "19",
                "-c:a", "copy",
            ])
        elif has_bgm:
            cmd.extend([
                "-filter_complex", audio_filter,
                "-map", "0:v",
                "-map", "[aout]",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "256k",
            ])
        else:
            # Simple fast stream copy
            cmd.extend(["-c", "copy"])

        if has_bgm:
            cmd.extend(["-map_chapters", "-1"])

        cmd.append(os.path.abspath(output_path))

        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=600, creationflags=NO_WINDOW_FLAG)
        if res.returncode != 0:
            return False, f"FFmpeg Fehler: {res.stderr[-400:]}"

        return True, output_path

    except Exception as ex:
        return False, str(ex)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def extract_last_frame(video_path: str, output_image_path: str) -> Tuple[bool, str]:
    """Extracts the final video frame using FFmpeg to use as FL2VA first-frame for subsequent scene."""
    if not os.path.isfile(video_path):
        return False, f"Videodatei nicht gefunden: {video_path}"
    if not is_ffmpeg_available():
        return False, "FFmpeg ist nicht verfügbar."

    os.makedirs(os.path.dirname(os.path.abspath(output_image_path)), exist_ok=True)
    try:
        # Seek near the end of video (-sseof -0.1) and extract 1 frame
        cmd = [
            "ffmpeg", "-y",
            "-sseof", "-0.1",
            "-i", os.path.abspath(video_path),
            "-frames:v", "1",
            "-q:v", "2",
            os.path.abspath(output_image_path),
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30, creationflags=NO_WINDOW_FLAG)
        if res.returncode == 0 and os.path.isfile(output_image_path):
            return True, output_image_path

        # Fallback: extract last frame with reverse filter
        if os.path.isfile(output_image_path):
            try:
                os.remove(output_image_path)
            except Exception:
                pass

        cmd_fallback = [
            "ffmpeg", "-y",
            "-i", os.path.abspath(video_path),
            "-vf", "reverse",
            "-frames:v", "1",
            "-q:v", "2",
            os.path.abspath(output_image_path),
        ]
        res_fb = subprocess.run(cmd_fallback, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30, creationflags=NO_WINDOW_FLAG)
        if res_fb.returncode == 0 and os.path.isfile(output_image_path):
            return True, output_image_path

        err_detail = (res_fb.stderr[-200:] if res_fb.stderr else (res.stderr[-200:] if res.stderr else "Unbekannter Fehler"))
        return False, f"Frame-Extraktion fehlgeschlagen: {err_detail}"
    except Exception as ex:
        return False, str(ex)

