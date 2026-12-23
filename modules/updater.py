"""GitHub Release Update Checker & Stage-3 Auto-Updater for thomo.ART StudioCockpit."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

GITHUB_OWNER = "tmode-1960"
GITHUB_REPO = "TA-StudioCockpit"
GITHUB_API_LATEST = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"
GITHUB_RELEASES_URL = f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}/releases"
_ALLOWED_DOWNLOAD_HOSTS = frozenset({
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "github-releases.githubusercontent.com",
    "codeload.github.com",
})
_MAX_UPDATE_ARCHIVE_BYTES = 512 * 1024 * 1024  # 512 MB safety cap


def _is_allowed_download_url(url: str) -> bool:
    """Allow only HTTPS release asset URLs hosted on official GitHub domains."""
    val = str(url or "").strip()
    if not val or any(ch in val for ch in ("\r", "\n", "\x00")) or any(ch.isspace() for ch in val):
        return False
    try:
        parsed = urllib.parse.urlparse(val)
    except Exception:
        return False
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and host in _ALLOWED_DOWNLOAD_HOSTS

_CACHE_TTL_SEC = 1800  # 30 minutes
_TEST_MARKER_FILES = (".test_build", "no_update.flag")
_TEST_VERSION_RE = re.compile(r"-(?:test|dev|alpha|beta|rc\d*)\b", re.IGNORECASE)

_STATE = {
    "app_version": "0.00",
    "data_root": "",
    "request_exit_cb": None,
}


def _app_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def is_test_build() -> bool:
    """Return True when running a test/dev build where auto-updates must stay disabled."""
    for env_key in ("TA_TEST_BUILD", "TA_DISABLE_UPDATE"):
        val = str(os.environ.get(env_key, "")).strip().lower()
        if val in ("1", "true", "yes", "on"):
            return True

    current_ver = str(_STATE.get("app_version") or "").strip()
    if current_ver and _TEST_VERSION_RE.search(current_ver):
        return True

    base_dirs = [_app_base_dir()]
    data_root = str(_STATE.get("data_root") or "").strip()
    if data_root:
        base_dirs.append(os.path.abspath(data_root))
        parent = os.path.dirname(os.path.abspath(data_root))
        if parent not in base_dirs:
            base_dirs.append(parent)

    for folder in base_dirs:
        for marker in _TEST_MARKER_FILES:
            if os.path.isfile(os.path.join(folder, marker)):
                return True
    return False

_CACHE_LOCK = threading.Lock()
_CHECK_CACHE: dict = {
    "ts": 0.0,
    "payload": None,
}

_INSTALL_LOCK = threading.Lock()
_INSTALL_STATE: dict = {
    "status": "idle",  # idle | downloading | extracting | applying | restarting | error
    "progress": 0,
    "message": "",
    "error": "",
    "target_version": "",
}


def init_module(app_version: str, data_root: str, request_exit_cb=None) -> None:
    _STATE["app_version"] = str(app_version or "0.00").strip()
    _STATE["data_root"] = data_root
    _STATE["request_exit_cb"] = request_exit_cb


def _parse_version(ver_str: str) -> tuple[int, ...]:
    cleaned = str(ver_str or "").strip().lstrip("vV")
    nums = re.findall(r"\d+", cleaned)
    if not nums:
        return (0,)
    return tuple(int(n) for n in nums)


def _is_newer_version(latest: str, current: str) -> bool:
    a = _parse_version(latest)
    b = _parse_version(current)
    max_len = max(len(a), len(b))
    a_pad = a + (0,) * (max_len - len(a))
    b_pad = b + (0,) * (max_len - len(b))
    return a_pad > b_pad


def _pick_release_asset(assets: list[dict]) -> dict | None:
    if not isinstance(assets, list):
        return None
    # Prefer win64 zip from build_dist.bat
    for asset in assets:
        name = str(asset.get("name", "")).lower()
        if name.endswith(".zip") and "win64" in name:
            return asset
    # Fallback: any .zip
    for asset in assets:
        name = str(asset.get("name", "")).lower()
        if name.endswith(".zip"):
            return asset
    # Fallback: standalone .exe
    for asset in assets:
        name = str(asset.get("name", "")).lower()
        if name.endswith(".exe"):
            return asset
    return None


def check_for_updates(force: bool = False) -> dict:
    current_ver = _STATE["app_version"]
    is_frozen = bool(getattr(sys, "frozen", False))

    if is_test_build():
        return {
            "ok": True,
            "current_version": current_ver,
            "latest_version": current_ver,
            "tag_name": f"v{current_ver}",
            "update_available": False,
            "test_build": True,
            "is_frozen": is_frozen,
            "can_auto_install": False,
            "releases_url": GITHUB_RELEASES_URL,
            "error": "",
        }

    now = time.time()
    with _CACHE_LOCK:
        if (
            not force
            and _CHECK_CACHE["payload"] is not None
            and (now - _CHECK_CACHE["ts"]) < _CACHE_TTL_SEC
        ):
            return dict(_CHECK_CACHE["payload"])

    req = urllib.request.Request(
        GITHUB_API_LATEST,
        headers={
            "User-Agent": f"TA-StudioCockpit/{current_ver}",
            "Accept": "application/vnd.github+json",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
    except urllib.error.HTTPError as exc:
        err_msg = f"GitHub HTTP {exc.code}"
        if exc.code == 404:
            err_msg = "No GitHub releases published yet."
        elif exc.code == 403:
            err_msg = "GitHub API rate limit reached."
        return {
            "ok": False,
            "update_available": False,
            "current_version": current_ver,
            "is_frozen": is_frozen,
            "can_auto_install": False,
            "releases_url": GITHUB_RELEASES_URL,
            "error": err_msg,
        }
    except Exception as exc:
        return {
            "ok": False,
            "update_available": False,
            "current_version": current_ver,
            "is_frozen": is_frozen,
            "can_auto_install": False,
            "releases_url": GITHUB_RELEASES_URL,
            "error": str(exc),
        }

    tag_name = str(data.get("tag_name") or "").strip()
    latest_ver = tag_name.lstrip("vV") or str(data.get("name") or "").strip()
    update_available = bool(latest_ver) and _is_newer_version(latest_ver, current_ver)

    asset = _pick_release_asset(data.get("assets") or [])
    raw_download_url = str(asset.get("browser_download_url") or "") if asset else ""
    download_url = raw_download_url if _is_allowed_download_url(raw_download_url) else ""
    raw_asset_name = str(asset.get("name") or "").strip() if asset else ""
    asset_name = os.path.basename(raw_asset_name)
    if asset_name in (".", ".."):
        asset_name = ""
    try:
        asset_size = int(asset.get("size") or 0) if asset else 0
    except (TypeError, ValueError):
        asset_size = 0

    checksum_asset = _pick_checksum_asset(data.get("assets") or [], asset_name)
    raw_sha256_url = str(checksum_asset.get("browser_download_url") or "") if checksum_asset else ""
    sha256_url = raw_sha256_url if _is_allowed_download_url(raw_sha256_url) else ""

    payload = {
        "ok": True,
        "current_version": current_ver,
        "latest_version": latest_ver,
        "tag_name": tag_name or f"v{latest_ver}",
        "update_available": update_available,
        "is_frozen": is_frozen,
        "can_auto_install": bool(is_frozen and sys.platform == "win32" and download_url),
        "release_name": str(data.get("name") or tag_name or ""),
        "release_notes": str(data.get("body") or "").strip(),
        "release_url": str(data.get("html_url") or GITHUB_RELEASES_URL),
        "releases_url": GITHUB_RELEASES_URL,
        "asset_name": asset_name,
        "asset_size": asset_size,
        "download_url": download_url,
        "sha256_url": sha256_url,
    }

    with _CACHE_LOCK:
        _CHECK_CACHE["ts"] = now
        _CHECK_CACHE["payload"] = dict(payload)

    return payload


def _ps_quote(val: str) -> str:
    """Wrap a string safely in PowerShell single quotes."""
    return "'" + str(val).replace("'", "''") + "'"


def _sanitize_cli_args_for_ps(argv: list[str]) -> list[str]:
    """Return safely filtered CLI arguments for PowerShell Start-Process."""
    return [
        a for a in argv
        if isinstance(a, str) and re.fullmatch(r"[A-Za-z0-9_.:/\\=-]+", a)
    ]


def _set_install_state(**kwargs) -> None:
    with _INSTALL_LOCK:
        _INSTALL_STATE.update(kwargs)


def get_install_state() -> dict:
    with _INSTALL_LOCK:
        return dict(_INSTALL_STATE)


def _safe_extract_zip(zip_path: str, dest_dir: str) -> None:
    dest_abs = os.path.abspath(dest_dir)
    max_members = 25000
    max_uncompressed = 2 * 1024 * 1024 * 1024  # 2 GB safety cap
    total_uncompressed = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        infolist = zf.infolist()
        if len(infolist) > max_members:
            raise RuntimeError("Update archive contains too many entries.")
        for member in infolist:
            target = os.path.abspath(os.path.join(dest_abs, member.filename))
            if not (target == dest_abs or target.startswith(dest_abs + os.sep)):
                raise RuntimeError("Unsafe path in update archive.")
            if not member.is_dir():
                total_uncompressed += max(0, int(member.file_size))
                if total_uncompressed > max_uncompressed:
                    raise RuntimeError("Update archive exceeds maximum extracted size.")
        zf.extractall(dest_abs)


def _find_extracted_root(extract_dir: str) -> str:
    """Locate the directory containing StudioCockpit.exe inside the extracted archive."""
    for root, _dirs, files in os.walk(extract_dir):
        for fname in files:
            if fname.lower() == "studiocockpit.exe":
                return root
    return extract_dir


def _pick_checksum_asset(assets: list[dict], target_asset_name: str) -> dict | None:
    """Find the matching .sha256 asset for the selected release archive."""
    if not isinstance(assets, list) or not target_asset_name:
        return None
    expected = f"{target_asset_name}.sha256".lower()
    for asset in assets:
        if str(asset.get("name", "")).strip().lower() == expected:
            return asset
    return None


def _parse_sha256_text(text: str, expected_filename: str = "") -> str:
    """Extract a 64-char hex SHA-256 digest from standard checksum file content."""
    expected_base = os.path.basename(expected_filename).lower() if expected_filename else ""
    fallback_hash = ""
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([0-9a-fA-F]{64})(?:\s+\*?(.+))?$", line)
        if not match:
            continue
        digest = match.group(1).lower()
        fname = os.path.basename((match.group(2) or "").strip()).lower()
        if expected_base and fname == expected_base:
            return digest
        if not fallback_hash:
            fallback_hash = digest
    if not fallback_hash:
        raise RuntimeError("Invalid SHA-256 checksum file.")
    return fallback_hash


def _verify_file_sha256(file_path: str, sha256_url: str, asset_name: str) -> None:
    """Download the .sha256 asset from GitHub and verify the downloaded update file."""
    if not _is_allowed_download_url(sha256_url):
        raise RuntimeError("Untrusted SHA-256 checksum URL.")
    req = urllib.request.Request(
        sha256_url,
        headers={"User-Agent": f"TA-StudioCockpit/{_STATE['app_version']}"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        final_url = resp.geturl() or sha256_url
        if not _is_allowed_download_url(final_url):
            raise RuntimeError("Untrusted redirect target for SHA-256 checksum.")
        raw_text = resp.read(4096).decode("utf-8", errors="replace")

    expected_hash = _parse_sha256_text(raw_text, asset_name)
    hasher = hashlib.sha256()
    with open(file_path, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    actual_hash = hasher.hexdigest().lower()
    if actual_hash != expected_hash:
        raise RuntimeError(f"SHA-256 checksum mismatch for {asset_name}.")


def _download_single_stream(
    download_url: str,
    archive_path: str,
    total_hint: int,
    user_agent: str,
) -> None:
    """Fallback single-stream download with 256 KB buffer."""
    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": user_agent},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        final_url = resp.geturl() or download_url
        if not _is_allowed_download_url(final_url):
            raise RuntimeError("Untrusted redirect target for update download.")
        total = int(resp.headers.get("Content-Length") or total_hint or 0)
        if total > _MAX_UPDATE_ARCHIVE_BYTES:
            raise RuntimeError("Update archive exceeds maximum allowed size.")
        downloaded = 0
        chunk_size = 262144
        with open(archive_path, "wb") as out_fh:
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                downloaded += len(chunk)
                if downloaded > _MAX_UPDATE_ARCHIVE_BYTES:
                    raise RuntimeError("Update archive exceeds maximum allowed size.")
                out_fh.write(chunk)
                if total > 0:
                    pct = min(75, 5 + int((downloaded / total) * 70))
                    _set_install_state(progress=pct)


def _download_update_archive(
    download_url: str,
    archive_path: str,
    total_hint: int,
    user_agent: str,
    max_workers: int = 6,
) -> None:
    """Download update archive using parallel HTTP Range streams when supported, with single-stream fallback."""
    probe_req = urllib.request.Request(
        download_url,
        headers={"User-Agent": user_agent, "Range": "bytes=0-0"},
        method="GET",
    )
    total = 0
    range_url = download_url
    supports_ranges = False
    try:
        with urllib.request.urlopen(probe_req, timeout=30) as probe_resp:
            final_url = probe_resp.geturl() or download_url
            if not _is_allowed_download_url(final_url):
                raise RuntimeError("Untrusted redirect target for update download.")
            range_url = final_url
            cr = probe_resp.headers.get("Content-Range") or ""
            m = re.match(r"bytes\s+\d+-\d+/(\d+)", cr, re.IGNORECASE)
            if probe_resp.status == 206 and m:
                total = int(m.group(1))
                supports_ranges = total >= 4 * 1024 * 1024
    except RuntimeError:
        raise
    except Exception:
        supports_ranges = False

    if not supports_ranges or total <= 0:
        _download_single_stream(download_url, archive_path, total_hint, user_agent)
        return

    if total > _MAX_UPDATE_ARCHIVE_BYTES:
        raise RuntimeError("Update archive exceeds maximum allowed size.")

    num_parts = min(max_workers, max(2, total // (4 * 1024 * 1024)))
    part_size = (total + num_parts - 1) // num_parts
    ranges: list[tuple[int, int, int]] = []
    for idx in range(num_parts):
        start = idx * part_size
        end = min(total - 1, start + part_size - 1)
        if start <= end:
            ranges.append((idx, start, end))

    # Pre-allocate target file so each range can write at its exact byte offset
    with open(archive_path, "wb") as pre_fh:
        pre_fh.truncate(total)

    write_lock = threading.Lock()
    progress_lock = threading.Lock()
    range_done = [0] * len(ranges)

    def _fetch_range(idx: int, start: int, end: int) -> None:
        expected = end - start + 1
        last_err: Exception | None = None
        for attempt in range(3):
            with progress_lock:
                range_done[idx] = 0
            try:
                target_url = range_url if attempt == 0 else download_url
                r_req = urllib.request.Request(
                    target_url,
                    headers={"User-Agent": user_agent, "Range": f"bytes={start}-{end}"},
                    method="GET",
                )
                with urllib.request.urlopen(r_req, timeout=60) as r_resp:
                    r_final = r_resp.geturl() or target_url
                    if not _is_allowed_download_url(r_final):
                        raise RuntimeError("Untrusted redirect target for update download.")
                    if r_resp.status != 206:
                        raise RuntimeError(f"Expected HTTP 206 for range request, got {r_resp.status}")
                    offset = start
                    received = 0
                    with open(archive_path, "r+b") as out_fh:
                        while True:
                            chunk = r_resp.read(262144)
                            if not chunk:
                                break
                            if received + len(chunk) > expected:
                                chunk = chunk[: expected - received]
                            if not chunk:
                                break
                            with write_lock:
                                out_fh.seek(offset)
                                out_fh.write(chunk)
                            offset += len(chunk)
                            received += len(chunk)
                            with progress_lock:
                                range_done[idx] = received
                                pct = min(75, 5 + int((sum(range_done) / total) * 70))
                                _set_install_state(progress=pct)
                    if received != expected:
                        raise RuntimeError(f"Incomplete range {start}-{end}: {received}/{expected} bytes")
                    return
            except Exception as ex:
                last_err = ex
                time.sleep(0.4 * (attempt + 1))
        raise RuntimeError(f"Range download failed ({start}-{end}): {last_err}")

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(ranges)) as pool:
            futures = [pool.submit(_fetch_range, idx, start, end) for idx, start, end in ranges]
            for fut in concurrent.futures.as_completed(futures):
                fut.result()
    except Exception:
        # Clean fallback to single-stream if parallel ranges fail mid-flight
        _download_single_stream(download_url, archive_path, total_hint or total, user_agent)


def _run_install_worker(info: dict) -> None:
    download_url = info.get("download_url", "")
    asset_name = info.get("asset_name", "update.zip")
    target_ver = info.get("latest_version", "")
    staging_dir = tempfile.mkdtemp(prefix="ta_cockpit_update_")

    try:
        if not _is_allowed_download_url(download_url):
            raise RuntimeError("Untrusted update download URL.")

        _set_install_state(
            status="downloading",
            progress=5,
            message="Downloading update…",
            error="",
            target_version=target_ver,
        )

        safe_asset_name = os.path.basename(str(asset_name or "").strip())
        if not safe_asset_name or safe_asset_name in (".", ".."):
            raise RuntimeError("Invalid update asset filename.")
        archive_path = os.path.join(staging_dir, safe_asset_name)
        user_agent = f"TA-StudioCockpit/{_STATE['app_version']}"
        _download_update_archive(
            download_url=download_url,
            archive_path=archive_path,
            total_hint=int(info.get("asset_size") or 0),
            user_agent=user_agent,
        )

        sha256_url = info.get("sha256_url", "")
        if not sha256_url:
            raise RuntimeError("Update archive cannot be verified: release has no SHA-256 checksum asset.")
        _set_install_state(
            status="downloading",
            progress=77,
            message="Verifying SHA-256 checksum…",
        )
        _verify_file_sha256(archive_path, sha256_url, asset_name)

        _set_install_state(
            status="extracting",
            progress=80,
            message="Extracting update files…",
        )

        source_dir = os.path.join(staging_dir, "extracted")
        os.makedirs(source_dir, exist_ok=True)
        if asset_name.lower().endswith(".zip"):
            _safe_extract_zip(archive_path, source_dir)
            payload_dir = _find_extracted_root(source_dir)
        else:
            # Standalone .exe asset
            shutil.copy2(archive_path, os.path.join(source_dir, "StudioCockpit.exe"))
            payload_dir = source_dir

        new_exe = os.path.join(payload_dir, "StudioCockpit.exe")
        if not os.path.isfile(new_exe):
            raise RuntimeError("StudioCockpit.exe was not found in the update package.")

        _set_install_state(
            status="applying",
            progress=92,
            message="Preparing installation & restart…",
        )

        app_exe = os.path.abspath(sys.executable)
        app_dir = os.path.dirname(app_exe)
        pid = os.getpid()
        cli_args = _sanitize_cli_args_for_ps(sys.argv[1:])
        arg_list_line = (
            f"$argList = @({', '.join(_ps_quote(a) for a in cli_args)})\r\n"
            "$startParams = @{ FilePath = $exe; WorkingDirectory = $dst; ArgumentList = $argList }"
            if cli_args
            else "$startParams = @{ FilePath = $exe; WorkingDirectory = $dst }"
        )

        ps_path = os.path.join(staging_dir, "apply_update.ps1")
        # Wait for current PID to exit, copy updated files (preserving data/config.json), relaunch, cleanup
        ps_script = (
            "$ErrorActionPreference = 'SilentlyContinue'\r\n"
            f"$targetPid = {pid}\r\n"
            f"$src = {_ps_quote(payload_dir)}\r\n"
            f"$dst = {_ps_quote(app_dir)}\r\n"
            f"$exe = {_ps_quote(app_exe)}\r\n"
            f"$staging = {_ps_quote(staging_dir)}\r\n"
            "Wait-Process -Id $targetPid -Timeout 10 -ErrorAction SilentlyContinue\r\n"
            "Stop-Process -Id $targetPid -Force -ErrorAction SilentlyContinue\r\n"
            "Start-Sleep -Milliseconds 500\r\n"
            "$srcExe = Join-Path $src 'StudioCockpit.exe'\r\n"
            "for ($r = 0; $r -lt 10; $r++) {\r\n"
            "    try {\r\n"
            "        Copy-Item -LiteralPath $srcExe -Destination $exe -Force -ErrorAction Stop\r\n"
            "        break\r\n"
            "    } catch {\r\n"
            "        Start-Sleep -Milliseconds 700\r\n"
            "    }\r\n"
            "}\r\n"
            "$srcReadme = Join-Path $src 'README.md'\r\n"
            "if (Test-Path -LiteralPath $srcReadme) {\r\n"
            "    Copy-Item -LiteralPath $srcReadme -Destination (Join-Path $dst 'README.md') -Force -ErrorAction SilentlyContinue\r\n"
            "}\r\n"
            "$srcCfgEx = Join-Path $src 'data\\config.example.json'\r\n"
            "if (Test-Path -LiteralPath $srcCfgEx) {\r\n"
            "    $dstData = Join-Path $dst 'data'\r\n"
            "    if (-not (Test-Path -LiteralPath $dstData)) {\r\n"
            "        New-Item -ItemType Directory -Path $dstData -Force | Out-Null\r\n"
            "    }\r\n"
            "    Copy-Item -LiteralPath $srcCfgEx -Destination (Join-Path $dstData 'config.example.json') -Force -ErrorAction SilentlyContinue\r\n"
            "}\r\n"
            f"{arg_list_line}\r\n"
            "Remove-Item Env:_MEIPASS* -ErrorAction SilentlyContinue\r\n"
            "Remove-Item Env:_PYI_* -ErrorAction SilentlyContinue\r\n"
            "Start-Process @startParams\r\n"
            "Start-Sleep -Seconds 2\r\n"
            "Remove-Item -LiteralPath $staging -Recurse -Force -ErrorAction SilentlyContinue\r\n"
        )
        with open(ps_path, "w", encoding="utf-8-sig", newline="") as pfh:
            pfh.write(ps_script)

        clean_env = {
            k: v for k, v in os.environ.items()
            if not k.upper().startswith(("_MEIPASS", "_PYI_"))
        }
        creation_flags = (
            getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
        startupinfo.wShowWindow = 0  # SW_HIDE
        subprocess.Popen(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle",
                "Hidden",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                ps_path,
            ],
            env=clean_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=creation_flags,
            startupinfo=startupinfo,
        )

        _set_install_state(
            status="restarting",
            progress=100,
            message="Update installed – restarting StudioCockpit…",
        )

        def _delayed_exit():
            time.sleep(0.9)
            cb = _STATE.get("request_exit_cb")
            if callable(cb):
                cb()

        t = threading.Thread(target=_delayed_exit, daemon=True)
        t.start()

    except Exception as exc:
        _set_install_state(
            status="error",
            progress=0,
            message="Update failed.",
            error=str(exc),
        )
        try:
            shutil.rmtree(staging_dir, ignore_errors=True)
        except Exception:
            pass


def start_install() -> tuple[int, dict]:
    if is_test_build():
        return 400, {
            "ok": False,
            "error": "Auto-update is disabled in test builds.",
        }
    if not getattr(sys, "frozen", False) or sys.platform != "win32":
        return 400, {
            "ok": False,
            "error": "Auto-update is only available in the compiled Windows app (StudioCockpit.exe).",
        }

    with _INSTALL_LOCK:
        if _INSTALL_STATE["status"] in ("downloading", "extracting", "applying", "restarting"):
            return 200, {"ok": True, "state": dict(_INSTALL_STATE)}

    info = check_for_updates(force=True)
    if not info.get("ok") or not info.get("update_available"):
        return 400, {
            "ok": False,
            "error": info.get("error") or "No new update available.",
        }
    if not info.get("download_url"):
        return 400, {
            "ok": False,
            "error": "No matching release asset (.zip / .exe) found on GitHub.",
        }

    with _INSTALL_LOCK:
        _INSTALL_STATE.update({
            "status": "downloading",
            "progress": 1,
            "message": "Starting download…",
            "error": "",
            "target_version": info.get("latest_version", ""),
        })

    t = threading.Thread(target=_run_install_worker, args=(info,), daemon=True)
    t.start()
    return 200, {"ok": True, "state": get_install_state()}


def handle_get(handler, path: str, parsed) -> bool:
    if path == "/api/update/check":
        qs = urllib.parse.parse_qs(parsed.query)
        force = qs.get("force", ["0"])[0] in ("1", "true", "yes")
        handler.send_json(check_for_updates(force=force))
        return True
    if path == "/api/update/status":
        handler.send_json(get_install_state())
        return True
    return False


def handle_post(handler, path: str, parsed, post_body: bytes | None) -> bool:
    if path == "/api/update/install":
        code, payload = start_install()
        handler.send_json(payload, status=code)
        return True
    return False
