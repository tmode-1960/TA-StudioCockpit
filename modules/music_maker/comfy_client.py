"""Small dependency-free ComfyUI client (HTTP + a minimal WebSocket reader)."""

from __future__ import annotations

import base64
import json
import os
import socket
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Callable


class ComfyError(Exception):
    pass


class ComfyClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8188", lang: str = "en"):
        self.base_url = base_url.rstrip("/")
        self.client_id = uuid.uuid4().hex
        self.lang = str(lang or "en").lower()

    def _tr(self, en: str, de: str) -> str:
        return de if self.lang.startswith("de") else en

    # ------------------------------------------------------------------ HTTP

    def _request(self, path: str, data: dict | None = None, timeout: float = 15, raw: bool = False,
                 headers: dict | None = None, method: str | None = None):
        url = self.base_url + path
        body = json.dumps(data).encode("utf-8") if data is not None else None
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", **(headers or {})}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = resp.read()
                if raw:
                    return payload, resp.headers
                return json.loads(payload.decode("utf-8")) if payload else {}
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")
            try:
                detail = json.loads(detail)
            except ValueError:
                pass
            raise ComfyError(_format_http_error(err.code, detail, self.lang)) from err
        except (urllib.error.URLError, socket.timeout, ConnectionError) as err:
            raise ComfyError(self._tr(f"ComfyUI is unreachable ({self.base_url}): {err}", f"ComfyUI ist nicht erreichbar ({self.base_url}): {err}")) from err

    def is_alive(self) -> bool:
        try:
            self._request("/api/system_stats", timeout=3)
            return True
        except ComfyError:
            return False

    def system_stats(self) -> dict:
        return self._request("/api/system_stats", timeout=5)

    # -------------------------------------------------------- Plenio Song API

    def has_plenio_api(self) -> bool:
        try:
            res = self._request("/api/plenio/api/v1/templates", timeout=3)
            return isinstance(res, (list, dict))
        except ComfyError:
            return False

    def plenio_info(self) -> dict:
        return self._request("/api/plenio/api/v1", timeout=5)

    def plenio_templates(self) -> list[dict] | dict:
        return self._request("/api/plenio/api/v1/templates", timeout=10)

    def plenio_create_job(self, job_data: dict) -> dict:
        return self._request("/api/plenio/api/v1/jobs", data=job_data, timeout=30)

    def plenio_get_job(self, job_id: str) -> dict:
        return self._request("/api/plenio/api/v1/jobs/" + urllib.parse.quote(str(job_id)), timeout=15)

    def plenio_cancel_job(self, job_id: str) -> None:
        try:
            self._request("/api/plenio/api/v1/jobs/" + urllib.parse.quote(str(job_id)), method="DELETE", timeout=10)
        except Exception:
            pass

    def plenio_from_record(self, record: dict) -> dict:
        return self._request("/api/plenio/api/v1/from-record", data=record, timeout=15)

    def plenio_models(self) -> dict | None:
        try:
            res = self._request("/api/plenio/api/v1/models", timeout=5)
            return res if isinstance(res, dict) else None
        except ComfyError:
            return None

    def plenio_v2_info(self) -> dict | None:
        try:
            res = self._request("/api/plenio/api/v2", timeout=3)
            return res if isinstance(res, dict) else None
        except ComfyError:
            return None

    def plenio_presets(self) -> list[dict] | None:
        try:
            res = self._request("/api/plenio/api/v2/presets", timeout=5)
            if isinstance(res, dict) and isinstance(res.get("presets"), list):
                return res["presets"]
            return None
        except ComfyError:
            return None

    def plenio_v2_upload(self, filename: str, data: bytes) -> dict:
        url = self.base_url + "/api/plenio/api/v2/uploads?name=" + urllib.parse.quote(filename)
        req = urllib.request.Request(
            url, data=data, headers={"Content-Type": "application/octet-stream"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")
            raise ComfyError(self._tr(f"Plenio upload HTTP {err.code}: {detail}", f"Plenio-Upload HTTP {err.code}: {detail}")) from err
        except (urllib.error.URLError, socket.timeout, ConnectionError) as err:
            raise ComfyError(self._tr(f"ComfyUI unreachable: {err}", f"ComfyUI nicht erreichbar: {err}")) from err

    def plenio_v2_create_job(self, job_data: dict) -> dict:
        return self._request("/api/plenio/api/v2/jobs", data=job_data, timeout=30)

    def plenio_v2_get_job(self, job_id: str) -> dict:
        return self._request("/api/plenio/api/v2/jobs/" + urllib.parse.quote(str(job_id)), timeout=15)

    def upload_input_file(self, filename: str, data: bytes) -> str:
        """Uploads a file into ComfyUI's input/ folder via /api/upload/image and returns its registered name."""
        boundary = "----StudioCockpitBoundary" + uuid.uuid4().hex
        safe_name = os.path.basename(filename) or "input.bin"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="image"; filename="{safe_name}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n"
        ).encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode("utf-8")
        req = urllib.request.Request(
            self.base_url + "/api/upload/image",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                sub = str(res.get("subfolder") or "").strip("/")
                name = str(res.get("name") or safe_name)
                return f"{sub}/{name}" if sub else name
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")
            raise ComfyError(self._tr(f"Upload HTTP {err.code}: {detail}", f"Upload HTTP {err.code}: {detail}")) from err
        except (urllib.error.URLError, socket.timeout, ConnectionError) as err:
            raise ComfyError(self._tr(f"ComfyUI unreachable: {err}", f"ComfyUI nicht erreichbar: {err}")) from err

    def plenio_v2_approve_job(self, job_id: str, documents: dict | None = None) -> dict:
        body = {"documents": documents} if documents else {}
        return self._request(
            f"/api/plenio/api/v2/jobs/{urllib.parse.quote(str(job_id))}/approve",
            data=body,
            timeout=30,
        )

    def plenio_v2_cancel_job(self, job_id: str) -> None:
        try:
            self._request("/api/plenio/api/v2/jobs/" + urllib.parse.quote(str(job_id)), method="DELETE", timeout=10)
        except Exception:
            pass

    def plenio_v2_download_file(self, job_id: str, filename: str) -> bytes:
        path = f"/api/plenio/api/v2/jobs/{urllib.parse.quote(str(job_id))}/files/{urllib.parse.quote(str(filename))}"
        payload, _ = self._request(path, raw=True, timeout=60)
        return payload

    def object_info(self, node_class: str) -> dict:
        return self._request("/api/object_info/" + urllib.parse.quote(node_class), timeout=20)

    def folder_paths(self) -> dict:
        return self._request("/internal/folder_paths", timeout=10)

    def list_models(self, folder: str) -> list[str]:
        try:
            res = self._request("/api/models/" + urllib.parse.quote(folder), timeout=5)
            return [str(x) for x in res] if isinstance(res, list) else []
        except ComfyError:
            return []

    def queue_prompt(self, prompt: dict) -> str:
        res = self._request("/api/prompt", {"prompt": prompt, "client_id": self.client_id}, timeout=30)
        if "prompt_id" not in res:
            raise ComfyError(self._tr(f"Unexpected response from ComfyUI: {res}", f"Unerwartete Antwort von ComfyUI: {res}"))
        return res["prompt_id"]

    def history(self, prompt_id: str) -> dict:
        return self._request("/api/history/" + prompt_id, timeout=30).get(prompt_id, {})

    def interrupt(self) -> None:
        self._request("/api/interrupt", {}, timeout=10)

    def clear_queue(self) -> None:
        self._request("/api/queue", {"clear": True}, timeout=10)

    def view(self, filename: str, subfolder: str, ftype: str, range_header: str | None = None):
        qs = urllib.parse.urlencode({"filename": filename, "subfolder": subfolder, "type": ftype})
        headers = {"Range": range_header} if range_header else None
        return self._request("/api/view?" + qs, raw=True, timeout=60, headers=headers)

    # ------------------------------------------------------------- execution

    def run_prompt(self, prompt: dict, on_event: Callable[[dict], None], should_cancel: Callable[[], bool]) -> dict:
        """Queue ``prompt`` and block until it finished. Returns the history entry."""
        listener = _WsListener(self.base_url, self.client_id, on_event)
        listener.start()
        try:
            prompt_id = self.queue_prompt(prompt)
            listener.prompt_id = prompt_id
            on_event({"type": "queued", "prompt_id": prompt_id})
            consecutive_poll_errs = 0
            while True:
                if should_cancel():
                    try:
                        self.interrupt()
                    except ComfyError:
                        pass
                    raise ComfyError(self._tr("Cancelled.", "Abgebrochen."))
                try:
                    entry = self.history(prompt_id)
                    consecutive_poll_errs = 0
                except ComfyError as err:
                    consecutive_poll_errs += 1
                    if consecutive_poll_errs >= 12:
                        raise err
                    time.sleep(2.0)
                    continue
                if entry:
                    status = (entry.get("status") or {})
                    if status.get("status_str") == "error":
                        raise ComfyError(_history_error(status, self.lang))
                    if status.get("completed") or entry.get("outputs") is not None:
                        return entry
                time.sleep(0.8)
        finally:
            listener.stop()


def _format_http_error(code: int, detail, lang: str = "en") -> str:
    is_de = str(lang or "en").lower().startswith("de")
    if isinstance(detail, dict):
        err = detail.get("error")
        msg = err.get("message") if isinstance(err, dict) else str(err) if err else ""
        extra = err.get("details") if isinstance(err, dict) else ""
        extra_str = "" if extra in (None, "") else str(extra)
        prefix = f"ComfyUI hat Prompt abgelehnt (HTTP {code})" if is_de else f"ComfyUI rejected prompt (HTTP {code})"
        parts = [f"{prefix}: {msg} {extra_str}".strip()]
        for node_id, info in (detail.get("node_errors") or {}).items():
            for e in info.get("errors", []):
                e_extra = e.get("details")
                e_extra_str = "" if e_extra in (None, "") else str(e_extra)
                parts.append(f"  Node {node_id} ({info.get('class_type')}): {e.get('message')} {e_extra_str}".rstrip())
        return "\n".join(parts)
    return f"ComfyUI-Fehler (HTTP {code}): {detail}" if is_de else f"ComfyUI error (HTTP {code}): {detail}"


def _history_error(status: dict, lang: str = "en") -> str:
    is_de = str(lang or "en").lower().startswith("de")
    for kind, data in status.get("messages", []):
        if kind == "execution_error":
            prefix = "Fehler in Node" if is_de else "Error in node"
            return (f"{prefix} {data.get('node_id')} ({data.get('node_type')}): "
                    f"{data.get('exception_message', '').strip()}")
    return "Ausführung in ComfyUI fehlgeschlagen." if is_de else "Execution failed in ComfyUI."


class _WsListener(threading.Thread):
    """Best-effort progress feed; the job still completes via history polling if this fails."""

    def __init__(self, base_url: str, client_id: str, on_event: Callable[[dict], None]):
        super().__init__(daemon=True)
        self.base_url = base_url
        self.client_id = client_id
        self.on_event = on_event
        self.prompt_id: str | None = None
        self._halt = threading.Event()
        self._sock: socket.socket | None = None

    def stop(self):
        self._halt.set()
        try:
            if self._sock:
                self._sock.close()
        except OSError:
            pass

    def run(self):
        try:
            self._loop()
        except Exception:
            pass

    def _loop(self):
        parsed = urllib.parse.urlparse(self.base_url)
        host, port = parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80)
        if parsed.scheme == "https":
            return
        sock = socket.create_connection((host, port), timeout=10)
        self._sock = sock
        key = base64.b64encode(os.urandom(16)).decode()
        sock.sendall((
            f"GET /ws?clientId={self.client_id} HTTP/1.1\r\nHost: {host}:{port}\r\n"
            f"Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(4096)
            if not chunk:
                return
            buf += chunk
        _, _, buf = buf.partition(b"\r\n\r\n")
        sock.settimeout(None)
        message = b""
        while not self._halt.is_set():
            try:
                frame, buf = self._read_frame(sock, buf)
            except socket.timeout:
                continue
            if frame is None:
                return
            fin, opcode, payload = frame
            if opcode == 8:
                return
            if opcode == 9:
                self._send(sock, 10, payload)
                continue
            if opcode in (1, 0):
                message += payload
                if fin:
                    text, message = message, b""
                    self._handle(text)

    def _read_exact(self, sock, buf, n):
        while len(buf) < n:
            chunk = sock.recv(65536)
            if not chunk:
                raise ConnectionError("closed")
            buf += chunk
        return buf[:n], buf[n:]

    def _read_frame(self, sock, buf):
        try:
            head, buf = self._read_exact(sock, buf, 2)
        except ConnectionError:
            return None, buf
        fin, opcode = bool(head[0] & 0x80), head[0] & 0x0F
        masked, length = bool(head[1] & 0x80), head[1] & 0x7F
        if length == 126:
            ext, buf = self._read_exact(sock, buf, 2)
            length = struct.unpack(">H", ext)[0]
        elif length == 127:
            ext, buf = self._read_exact(sock, buf, 8)
            length = struct.unpack(">Q", ext)[0]
        if length > 16 * 1024 * 1024:
            raise ConnectionError(f"WebSocket frame too large: {length} bytes")
        mask = b""
        if masked:
            mask, buf = self._read_exact(sock, buf, 4)
        payload, buf = self._read_exact(sock, buf, length)
        if masked:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        return (fin, opcode, payload), buf

    def _send(self, sock, opcode, payload: bytes):
        mask = os.urandom(4)
        header = bytes([0x80 | opcode, 0x80 | len(payload)]) + mask
        sock.sendall(header + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _handle(self, raw: bytes):
        try:
            msg = json.loads(raw.decode("utf-8"))
        except ValueError:
            return
        data = msg.get("data", {}) or {}
        if self.prompt_id and data.get("prompt_id") not in (None, self.prompt_id):
            return
        self.on_event({"type": msg.get("type"), **data})

