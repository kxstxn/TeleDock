#!/usr/bin/env python3
"""
TeleDock - a tiny local manager for Telegram bots.

No third-party dependencies. Python 3.9+.
Serves a dark "terminal" web UI on 127.0.0.1, spawns each bot as a child
process, streams its stdout/stderr, and keeps the bot list in data/bots.json.
"""

import atexit
import json
import os
import queue
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import traceback
import uuid
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

import builder
import templates

APP_NAME = "TeleDock"
APP_VERSION = "1.0.0"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
DATA_DIR = os.path.join(BASE_DIR, "data")
LOGS_DIR = os.path.join(DATA_DIR, "logs")
BOTS_FILE = os.path.join(DATA_DIR, "bots.json")
ERROR_FILE = os.path.join(DATA_DIR, "teledock-error.log")
IS_WIN = os.name == "nt"
DEFAULT_PORT = 7331
LOG_LIMIT = 4000
HISTORY_LIMIT = 400
MASK = "\u2022\u2022\u2022\u2022\u2022\u2022"
SECRET_HINTS = ("TOKEN", "SECRET", "PASSWORD", "PASS", "APIKEY", "API_KEY", "PRIVATE", "HASH")
MAX_AUTO_RESTARTS = 10
DEFAULT_ICON = "\u25c8"
MAX_ICON_CHARS = 100000
ICON_IMAGE_RE = re.compile(r"^data:image/(?:png|jpeg|webp|gif);base64,[A-Za-z0-9+/=]+$")

STORE_LOCK = threading.RLock()
LOG_FILE_LOCK = threading.Lock()
BOTS = []          # persisted bot dicts
RUNTIMES = {}      # id -> BotRuntime


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def now_ms():
    return int(time.time() * 1000)


def ensure_dirs():
    for d in (DATA_DIR, LOGS_DIR, PUBLIC_DIR):
        os.makedirs(d, exist_ok=True)


def is_secret_key(key):
    k = (key or "").upper()
    return any(h in k for h in SECRET_HINTS)


def mask_value(value):
    v = "" if value is None else str(value)
    if len(v) <= 4:
        return MASK
    return MASK + v[-4:]


def mask_env(env):
    out = {}
    for k, v in (env or {}).items():
        out[k] = mask_value(v) if is_secret_key(k) else str(v)
    return out


def is_masked(value):
    return isinstance(value, str) and value.startswith(MASK)


def normalize_icon(value):
    """Keep a short text glyph or a small base64 image data URL."""
    text = str(value or "").strip()
    if not text:
        return DEFAULT_ICON
    if text.startswith("data:"):
        if len(text) <= MAX_ICON_CHARS and ICON_IMAGE_RE.match(text):
            return text
        return DEFAULT_ICON
    return text[:4] or DEFAULT_ICON


def default_python():
    for cand in ("python", "python3"):
        path = shutil.which(cand)
        if path and "WindowsApps" not in path:
            return path
    return console_python()


def console_python():
    """Interpreter used to spawn helper dialogs (pythonw -> python)."""
    exe = sys.executable or "python"
    if IS_WIN and exe.lower().endswith("pythonw.exe"):
        sibling = exe[:-len("pythonw.exe")] + "python.exe"
        if os.path.isfile(sibling):
            return sibling
    return exe


def append_log_file(bot_id, stream, text):
    path = os.path.join(LOGS_DIR, bot_id + ".log")
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        with LOG_FILE_LOCK:
            with open(path, "a", encoding="utf-8", errors="replace") as fh:
                fh.write("[%s] [%s] %s\n" % (stamp, stream, text))
    except OSError:
        pass


def load_store():
    global BOTS
    ensure_dirs()
    if not os.path.isfile(BOTS_FILE):
        BOTS = []
        return
    try:
        with open(BOTS_FILE, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        BOTS = raw if isinstance(raw, list) else []
    except (OSError, ValueError):
        BOTS = []


def save_store():
    with STORE_LOCK:
        payload = json.dumps(BOTS, ensure_ascii=False, indent=2)
        tmp = BOTS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(payload)
        os.replace(tmp, BOTS_FILE)


def find_bot(bot_id):
    with STORE_LOCK:
        for bot in BOTS:
            if bot.get("id") == bot_id:
                return bot
    return None


def public_bot(bot):
    runtime = RUNTIMES.get(bot.get("id"))
    data = dict(bot)
    data["env"] = mask_env(bot.get("env"))
    data["runtime"] = runtime.snapshot_meta() if runtime else {"status": "stopped"}
    return data


def detect_venv(cwd):
    if not cwd or not os.path.isdir(cwd):
        return ""
    subpaths = (
        ("Scripts", "python.exe"),
        ("bin", "python"),
        ("bin", "python3"),
    )
    names = (".venv", "venv", "env", ".env", "virtualenv")
    bases = [os.path.join(cwd, n) for n in names]
    try:
        for entry in sorted(os.listdir(cwd)):
            full = os.path.join(cwd, entry)
            if os.path.isdir(full) and os.path.isfile(os.path.join(full, "pyvenv.cfg")):
                bases.append(full)
    except OSError:
        pass
    for base in bases:
        for sp in subpaths:
            candidate = os.path.join(base, *sp)
            if os.path.isfile(candidate):
                return os.path.abspath(candidate)
    return ""


def telegram_get_me(token):
    url = "https://api.telegram.org/bot%s/getMe" % token
    req = Request(url, headers={"User-Agent": "TeleDock/%s" % APP_VERSION})
    try:
        with urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read().decode("utf-8", "replace"))
    except HTTPError as exc:
        detail = ""
        try:
            body = json.loads(exc.read().decode("utf-8", "replace"))
            detail = body.get("description") or ""
        except Exception:
            pass
        raise RuntimeError(detail or ("Telegram returned HTTP %s" % exc.code))
    except URLError as exc:
        raise RuntimeError("network error: %s" % exc.reason)
    if not payload.get("ok"):
        raise RuntimeError(payload.get("description") or "Telegram rejected the token")
    return payload["result"]


def run_requirements(cwd, python_exe):
    if not cwd or not os.path.isdir(cwd):
        return False, "Working directory not found"
    if not os.path.isfile(os.path.join(cwd, "requirements.txt")):
        return False, "requirements.txt not found in %s" % cwd
    cmd = [python_exe or default_python(), "-m", "pip", "install", "-r", "requirements.txt"]
    try:
        proc = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=300,
            creationflags=(subprocess.CREATE_NO_WINDOW if IS_WIN else 0),
        )
    except subprocess.TimeoutExpired:
        return False, "pip timed out after 300s"
    except OSError as exc:
        return False, str(exc)
    output = ((proc.stdout or "") + (proc.stderr or "")).strip()
    tail = "\n".join(output.splitlines()[-40:])
    return proc.returncode == 0, tail or ("pip exited with code %s" % proc.returncode)


def merge_requirements(cwd, extra):
    """Append packages from `extra` that are not mentioned in requirements.txt."""
    path = os.path.join(cwd, "requirements.txt")
    existing = ""
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                existing = fh.read()
        except OSError:
            existing = ""
    lines = [line.strip() for line in existing.splitlines() if line.strip()]
    lowered = existing.lower()
    added = []
    for line in (extra or "").splitlines():
        line = line.strip()
        if not line:
            continue
        package = line
        for mark in ("[", ">", "<", "=", " ", "~", "!"):
            package = package.split(mark)[0].strip()
        if package and package.lower() not in lowered:
            added.append(line)
    if not added and existing:
        return False
    body = "\n".join(lines + added)
    if body:
        body += "\n"
    try:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
    except OSError:
        return False
    return True


def scaffold_bot(cwd, template, name, create_dir=False):
    tpl = templates.get(template)
    if not tpl:
        return False, "Unknown template", ""
    cwd = (cwd or "").strip()
    if not cwd:
        return False, "Working directory is required", ""
    cwd = os.path.abspath(cwd)
    if not os.path.isdir(cwd):
        if not create_dir:
            return False, "Working directory not found", ""
        try:
            os.makedirs(cwd, exist_ok=True)
        except OSError as exc:
            return False, str(exc), ""
    target = os.path.join(cwd, "bot.py")
    if os.path.isfile(target):
        return False, "bot.py already exists in that folder", target
    header = "# Generated by TeleDock for: %s\n\n" % (name or "telegram bot")
    try:
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(header + tpl["code"])
    except OSError as exc:
        return False, str(exc), target
    merge_requirements(cwd, tpl["requirements"])
    return True, "Created bot.py", target


def write_builder_bot(cwd, code, requirements, create_dir=False):
    """Write a builder-generated bot.py and merge its requirements."""
    cwd = (cwd or "").strip()
    if not cwd:
        return False, "Working directory is required", ""
    cwd = os.path.abspath(cwd)
    if not os.path.isdir(cwd):
        if not create_dir:
            return False, "Working directory not found", ""
        try:
            os.makedirs(cwd, exist_ok=True)
        except OSError as exc:
            return False, str(exc), ""
    target = os.path.join(cwd, "bot.py")
    if os.path.isfile(target):
        backup = os.path.join(cwd, "bot.py.bak")
        try:
            shutil.copyfile(target, backup)
        except OSError:
            pass
    try:
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(code)
    except OSError as exc:
        return False, str(exc), target
    merge_requirements(cwd, requirements)
    return True, "Created bot.py", target


def pick_path(kind):
    code = (
        "import tkinter as tk\n"
        "from tkinter import filedialog\n"
        "root = tk.Tk()\n"
        "root.withdraw()\n"
        "try:\n"
        "    root.attributes('-topmost', True)\n"
        "except Exception:\n"
        "    pass\n"
        "root.update()\n"
        "path = filedialog.ask%s()\n"
        "print(path or '')\n"
        "root.destroy()\n"
    ) % ("directory" if kind == "dir" else "openfilename")
    # openfilename accepts kwargs; inject filetypes via a tiny wrapper
    if kind != "dir":
        code = (
            "import tkinter as tk\n"
            "from tkinter import filedialog\n"
            "root = tk.Tk()\n"
            "root.withdraw()\n"
            "try:\n"
            "    root.attributes('-topmost', True)\n"
            "except Exception:\n"
            "    pass\n"
            "root.update()\n"
            "path = filedialog.askopenfilename(filetypes=[('Python', '*.py'), ('All files', '*.*')])\n"
            "print(path or '')\n"
            "root.destroy()\n"
        )
    try:
        proc = subprocess.run(
            [console_python(), "-c", code],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=180,
            creationflags=(subprocess.CREATE_NO_WINDOW if IS_WIN else 0),
        )
    except subprocess.TimeoutExpired:
        return False, "Dialog timed out", ""
    except OSError as exc:
        return False, str(exc), ""
    out = (proc.stdout or "").strip().splitlines()
    path = out[-1].strip() if out else ""
    if proc.returncode != 0 and not path:
        return False, (proc.stderr or "file dialog failed").strip(), ""
    return True, "", path


def open_folder(path):
    if not path or not os.path.isdir(path):
        return False, "Folder not found"
    try:
        if IS_WIN:
            os.startfile(path)  # noqa: pylint
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return True, ""
    except OSError as exc:
        return False, str(exc)


# ---------------------------------------------------------------------------
# runtime
# ---------------------------------------------------------------------------

class BotRuntime:
    def __init__(self, bot):
        self.bot = bot
        self.lock = threading.RLock()
        self.proc = None
        self.gen = 0
        self.status = "stopped"
        self.exit_code = None
        self.started_at = None
        self.restarts = 0
        self.stop_requested = False
        self.last_cmd = ""
        self.logs = deque(maxlen=LOG_LIMIT)
        self.seq = 0
        self.subscribers = []
        self.reader_threads = []

    # -- logs -------------------------------------------------------------
    def add_log(self, stream, text):
        with self.lock:
            self.seq += 1
            entry = {"seq": self.seq, "ts": now_ms(), "stream": stream, "text": text}
            self.logs.append(entry)
            subs = list(self.subscribers)
        append_log_file(self.bot["id"], stream, text)
        for q in subs:
            q.put(("log", entry))

    def clear_logs(self):
        with self.lock:
            self.logs.clear()
        path = os.path.join(LOGS_DIR, self.bot["id"] + ".log")
        try:
            open(path, "w", encoding="utf-8").close()
        except OSError:
            pass
        with self.lock:
            subs = list(self.subscribers)
        for q in subs:
            q.put(("clear", None))

    # -- sse --------------------------------------------------------------
    def subscribe(self):
        return queue.Queue()

    def snapshot_meta(self):
        with self.lock:
            return {
                "status": self.status,
                "exitCode": self.exit_code,
                "startedAt": self.started_at,
                "restarts": self.restarts,
                "autoRestart": bool(self.bot.get("autoRestart")),
            }

    def snapshot(self):
        with self.lock:
            meta = self.snapshot_meta()
            meta["logs"] = list(self.logs)[-HISTORY_LIMIT:]
            meta["command"] = self.last_cmd
            meta["cwd"] = self.bot.get("cwd") or ""
        return meta

    def _broadcast_status(self):
        payload = self.snapshot_meta()
        with self.lock:
            subs = list(self.subscribers)
        for q in subs:
            q.put(("status", payload))

    # -- process control --------------------------------------------------
    def build_cmd(self):
        interp = (self.bot.get("python") or "").strip() or default_python()
        script = (self.bot.get("script") or "").strip()
        return [interp, script]

    def start(self, reset_restarts=True):
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:
                return False, "Bot is already running"
            script = (self.bot.get("script") or "").strip()
            if not script:
                return False, "No script configured"
            if not os.path.isfile(script):
                self.status = "crashed"
                self.add_log("system", "script not found: %s" % script)
                self._broadcast_status()
                return False, "Script not found: %s" % script
            cwd = (self.bot.get("cwd") or "").strip() or os.path.dirname(script) or BASE_DIR
            if not os.path.isdir(cwd):
                self.status = "crashed"
                self.add_log("system", "working directory not found: %s" % cwd)
                self._broadcast_status()
                return False, "Working directory not found: %s" % cwd

            cmd = self.build_cmd()
            env = os.environ.copy()
            for key, value in (self.bot.get("env") or {}).items():
                if key:
                    env[str(key)] = str(value)
            env["PYTHONUNBUFFERED"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"

            kwargs = dict(
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP if IS_WIN else 0),
            )
            if not IS_WIN:
                kwargs["preexec_fn"] = os.setsid

            self.stop_requested = False
            if reset_restarts:
                self.restarts = 0
            try:
                proc = subprocess.Popen(cmd, **kwargs)
            except OSError as exc:
                self.status = "crashed"
                self.exit_code = None
                self.add_log("system", "failed to start: %s" % exc)
                self._broadcast_status()
                return False, str(exc)

            self.gen += 1
            gen = self.gen
            self.proc = proc
            self.status = "running"
            self.exit_code = None
            self.started_at = now_ms()
            self.last_cmd = " ".join('"%s"' % c if " " in c else c for c in cmd)
            self.add_log("system", "started pid %s | %s | cwd=%s" % (proc.pid, self.last_cmd, cwd))
            self._broadcast_status()

            for stream, name in ((proc.stdout, "out"), (proc.stderr, "err")):
                th = threading.Thread(target=self._reader, args=(stream, name, gen), daemon=True)
                th.start()
                self.reader_threads.append(th)
            waiter = threading.Thread(target=self._waiter, args=(proc, gen), daemon=True)
            waiter.start()
            return True, "Started"

    def _reader(self, stream, name, gen):
        try:
            for line in iter(stream.readline, ""):
                text = line.rstrip("\r\n")
                if text:
                    self.add_log(name, text)
        except (ValueError, OSError):
            pass
        finally:
            try:
                stream.close()
            except Exception:
                pass

    def _waiter(self, proc, gen):
        try:
            code = proc.wait()
        except Exception:
            code = None
        for th in list(self.reader_threads):
            th.join(timeout=1.0)
        with self.lock:
            if gen != self.gen:
                return
            self.proc = None
            self.exit_code = code
            intentional = self.stop_requested
            self.status = "stopped" if intentional else "crashed"
            if intentional:
                self.add_log("system", "stopped by user (exit code %s)" % code)
            else:
                self.add_log("system", "process exited with code %s" % code)
            self._broadcast_status()
            auto = bool(self.bot.get("autoRestart")) and not intentional
            limited = self.restarts >= MAX_AUTO_RESTARTS
            if auto and limited:
                self.add_log("system", "auto-restart limit reached (%s attempts) - giving up" % MAX_AUTO_RESTARTS)
            elif auto:
                self.restarts += 1
                delay = min(30, 2 ** min(self.restarts - 1, 5))
                self.add_log("system", "auto-restart in %ss (attempt %s/%s)" % (delay, self.restarts, MAX_AUTO_RESTARTS))
                timer = threading.Timer(delay, self._auto_restart, args=(gen,))
                timer.daemon = True
                timer.start()

    def _auto_restart(self, gen):
        with self.lock:
            if gen != self.gen or self.stop_requested:
                return
            if self.proc is not None and self.proc.poll() is None:
                return
        self.start(reset_restarts=False)

    def stop(self):
        with self.lock:
            self.stop_requested = True
            proc = self.proc
            if proc is None or proc.poll() is not None:
                self.status = "stopped"
                self.proc = None
                self._broadcast_status()
                return True, "Stopped"
            pid = proc.pid
        self.add_log("system", "stopping pid %s ..." % pid)
        if IS_WIN:
            # give the bot a chance to shut down gracefully
            try:
                proc.send_signal(signal.CTRL_BREAK_EVENT)
            except Exception:
                pass
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(pid)],
                        capture_output=True,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                except OSError:
                    pass
        else:
            try:
                os.killpg(os.getpgid(pid), signal.SIGTERM)
            except OSError:
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(pid), signal.SIGKILL)
                except OSError:
                    pass
        try:
            proc.wait(timeout=3)
        except Exception:
            pass
        return True, "Stopped"

    def restart(self):
        self.stop()
        time.sleep(0.15)
        return self.start(reset_restarts=True)


# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "TeleDock/" + APP_VERSION
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if os.environ.get("TELEDOCK_DEBUG"):
            sys.stderr.write("[http] " + (fmt % args) + "\n")

    # -- low level --------------------------------------------------------
    def _send(self, code, body=b"", ctype="application/json; charset=utf-8", extra_headers=None):
        if isinstance(body, (dict, list)):
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            data = body.encode("utf-8")
        else:
            data = body or b""
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def _json(self, code, payload):
        self._send(code, payload)

    def _error(self, code, message):
        self._json(code, {"error": message})

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        if length > 2_000_000:
            raise ValueError("Payload too large")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except (ValueError, UnicodeDecodeError):
            raise ValueError("Invalid JSON body")

    def _parts(self):
        path = urlparse(self.path).path
        return [unquote(p) for p in path.strip("/").split("/") if p]

    # -- verbs ------------------------------------------------------------
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            parts = self._parts()
            if len(parts) >= 2 and parts[0] == "api":
                return self._api_get(parts)
            if parts and parts[0] == "api":
                return self._error(404, "Not found")
            if not parts:
                return self._serve_static("index.html")
            if parts[0] == "favicon.ico":
                return self._send(204, b"", "image/x-icon")
            return self._serve_static("/".join(parts))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # pragma: no cover - defensive
            sys.stderr.write("GET error: %s\n" % exc)
            self._error(500, str(exc))

    def do_POST(self):
        try:
            parts = self._parts()
            body = self._read_json()
            return self._api_post(parts, body)
        except ValueError as exc:
            return self._error(400, str(exc))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # pragma: no cover
            traceback.print_exc()
            self._error(500, str(exc))

    def do_PUT(self):
        try:
            parts = self._parts()
            body = self._read_json()
            return self._api_put(parts, body)
        except ValueError as exc:
            return self._error(400, str(exc))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # pragma: no cover
            traceback.print_exc()
            self._error(500, str(exc))

    def do_DELETE(self):
        try:
            parts = self._parts()
            return self._api_delete(parts)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # pragma: no cover
            traceback.print_exc()
            self._error(500, str(exc))

    # -- static -----------------------------------------------------------
    def _serve_static(self, rel):
        base = os.path.realpath(PUBLIC_DIR)
        full = os.path.realpath(os.path.join(base, rel))
        try:
            inside = os.path.commonpath([base, full]) == base
        except ValueError:
            inside = False
        if not inside or not os.path.isfile(full):
            return self._error(404, "Not found")
        ext = os.path.splitext(full)[1].lower()
        ctype = CONTENT_TYPES.get(ext, "application/octet-stream")
        try:
            with open(full, "rb") as fh:
                data = fh.read()
        except OSError:
            return self._error(404, "Not found")
        return self._send(200, data, ctype)

    # -- api: GET ---------------------------------------------------------
    def _api_get(self, parts):
        if parts[1] == "state":
            with STORE_LOCK:
                payload = [public_bot(b) for b in BOTS]
            running = sum(1 for b in payload if b["runtime"].get("status") == "running")
            return self._json(200, {
                "bots": payload,
                "system": {
                    "app": APP_NAME,
                    "version": APP_VERSION,
                    "python": sys.version.split()[0],
                    "pythonExe": sys.executable,
                    "defaultPython": default_python(),
                    "platform": sys.platform,
                    "port": self.server.server_address[1],
                    "running": running,
                    "total": len(payload),
                },
            })
        if parts[1] == "templates":
            return self._json(200, {"templates": templates.meta_list()})
        if parts[1] == "blocks":
            return self._json(200, {
                "blocks": builder.meta_list(),
                "defaults": builder.default_config(),
                "framework": builder.FRAMEWORK,
                "version": builder.BUILDER_VERSION,
                "requirements": builder.REQUIREMENTS.strip(),
            })
        if parts[1] == "bots" and len(parts) >= 4 and parts[3] == "stream":
            return self._api_stream(parts[2])
        return self._error(404, "Not found")

    def _api_stream(self, bot_id):
        bot = find_bot(bot_id)
        runtime = RUNTIMES.get(bot_id)
        if not bot or not runtime:
            return self._error(404, "Bot not found")
        q = runtime.subscribe()
        with runtime.lock:
            runtime.subscribers.append(q)
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache, no-store")
            self.send_header("Connection", "close")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            self.close_connection = True
            self._sse("init", runtime.snapshot())
            while True:
                try:
                    kind, payload = q.get(timeout=15)
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    continue
                if kind == "clear":
                    self._sse("clear", {"ok": True})
                else:
                    self._sse(kind, payload)
        except (BrokenPipeError, ConnectionResetError, ValueError, OSError):
            pass
        finally:
            with runtime.lock:
                try:
                    runtime.subscribers.remove(q)
                except ValueError:
                    pass

    def _sse(self, event, payload):
        chunk = "event: %s\ndata: %s\n\n" % (event, json.dumps(payload, ensure_ascii=False))
        self.wfile.write(chunk.encode("utf-8"))
        self.wfile.flush()

    # -- api: POST --------------------------------------------------------
    def _api_post(self, parts, body):
        if len(parts) >= 2 and parts[0] == "api":
            if parts[1] == "bots" and len(parts) == 2:
                return self._create_bot(body)
            if parts[1] == "bots" and len(parts) >= 4:
                return self._bot_action(parts[2], parts[3], body)
            if parts[1] == "check-token":
                return self._check_token(body)
            if parts[1] == "detect-venv":
                return self._detect_venv(body)
            if parts[1] == "install-requirements":
                return self._install_requirements(body)
            if parts[1] == "scaffold":
                return self._scaffold(body)
            if parts[1] == "builder" and len(parts) >= 3 and parts[2] == "preview":
                return self._builder_preview(body)
            if parts[1] == "builder" and len(parts) >= 3 and parts[2] == "scaffold":
                return self._builder_scaffold(body)
            if parts[1] == "pick":
                return self._pick(body)
            if parts[1] == "open-folder":
                ok, err = open_folder((body.get("path") or "").strip())
                return self._json(200 if ok else 400, {"ok": ok, "error": err})
            if parts[1] == "shutdown":
                self._json(200, {"ok": True})
                threading.Thread(target=shutdown_and_exit, daemon=True).start()
                return
        return self._error(404, "Not found")

    def _normalize_bot(self, body, existing=None):
        old = existing or {}
        name = (body.get("name") or old.get("name") or "").strip()
        script = (body.get("script") or old.get("script") or "").strip()
        if not name:
            raise ValueError("Bot name is required")
        if not script:
            raise ValueError("Script path is required")
        cwd = (body.get("cwd") or old.get("cwd") or "").strip() or os.path.dirname(script)
        env_in = body.get("env")
        if env_in is None:
            env_out = dict(old.get("env") or {})
        else:
            old_env = dict(old.get("env") or {})
            env_out = {}
            for key, value in env_in.items():
                if not key:
                    continue
                key = str(key).strip()
                value = "" if value is None else str(value)
                if is_masked(value) and key in old_env:
                    env_out[key] = old_env[key]
                elif not is_masked(value):
                    env_out[key] = value
        icon = normalize_icon(body.get("icon") or old.get("icon"))
        if "python" in body:
            python_exe = (body.get("python") or "").strip() or default_python()
        else:
            python_exe = (old.get("python") or "").strip() or default_python()
        result = {
            "id": old.get("id") or ("b_" + uuid.uuid4().hex[:10]),
            "name": name[:80],
            "icon": icon,
            "script": script,
            "cwd": cwd,
            "python": python_exe,
            "env": env_out,
            "autostart": bool(body.get("autostart", old.get("autostart", False))),
            "autoRestart": bool(body.get("autoRestart", old.get("autoRestart", False))),
            "username": (body.get("username") or old.get("username") or "").strip(),
            "createdAt": old.get("createdAt") or now_ms(),
        }
        builder_in = body.get("builder") if "builder" in body else old.get("builder")
        if isinstance(builder_in, dict) and builder_in:
            try:
                cfg = builder.normalize(builder_in.get("config"))
            except ValueError as exc:
                raise ValueError("Builder config: %s" % exc)
            result["builder"] = {
                "version": builder.BUILDER_VERSION,
                "framework": builder.FRAMEWORK,
                "config": cfg,
            }
        return result

    def _create_bot(self, body):
        bot = self._normalize_bot(body)
        with STORE_LOCK:
            BOTS.append(bot)
        RUNTIMES[bot["id"]] = BotRuntime(bot)
        save_store()
        return self._json(201, {"bot": public_bot(bot)})

    def _bot_action(self, bot_id, action, body):
        bot = find_bot(bot_id)
        runtime = RUNTIMES.get(bot_id)
        if not bot or not runtime:
            return self._error(404, "Bot not found")
        if action == "start":
            ok, message = runtime.start(reset_restarts=True)
        elif action == "stop":
            ok, message = runtime.stop()
        elif action == "restart":
            ok, message = runtime.restart()
        elif action == "clean-logs":
            runtime.clear_logs()
            ok, message = True, "Logs cleared"
        else:
            return self._error(404, "Unknown action")
        return self._json(200 if ok else 400, {"ok": ok, "message": message, "bot": public_bot(bot)})

    def _check_token(self, body):
        token = (body.get("token") or "").strip()
        bot_id = (body.get("id") or "").strip()
        if (not token or is_masked(token)) and bot_id:
            bot = find_bot(bot_id)
            if bot:
                token = str((bot.get("env") or {}).get("BOT_TOKEN") or "")
        if not token or is_masked(token):
            return self._error(400, "No token provided")
        try:
            me = telegram_get_me(token)
        except Exception as exc:
            return self._json(400, {"ok": False, "error": str(exc)})
        username = me.get("username") or ""
        return self._json(200, {
            "ok": True,
            "id": me.get("id"),
            "username": ("@" + username) if username else "",
            "name": " ".join(x for x in (me.get("first_name"), me.get("last_name")) if x),
        })

    def _detect_venv(self, body):
        cwd = (body.get("cwd") or "").strip()
        found = detect_venv(cwd)
        if not found:
            return self._json(404, {"ok": False, "error": "No virtualenv found in that folder"})
        return self._json(200, {"ok": True, "python": found})

    def _install_requirements(self, body):
        cwd = (body.get("cwd") or "").strip()
        python_exe = (body.get("python") or "").strip() or default_python()
        ok, output = run_requirements(cwd, python_exe)
        return self._json(200 if ok else 400, {"ok": ok, "output": output})

    def _scaffold(self, body):
        ok, message, path = scaffold_bot(
            (body.get("cwd") or "").strip(),
            (body.get("template") or "").strip(),
            (body.get("name") or "").strip(),
            bool(body.get("createDir")),
        )
        code = 200 if ok else (409 if "already exists" in message else 400)
        return self._json(code, {"ok": ok, "message": message, "script": path})

    def _builder_preview(self, body):
        try:
            cfg = builder.normalize(body.get("config"))
            result = builder.preview(cfg, (body.get("name") or "").strip())
        except ValueError as exc:
            return self._error(400, str(exc))
        return self._json(200, result)

    def _builder_scaffold(self, body):
        name = (body.get("name") or "").strip()
        if not name:
            return self._error(400, "Bot name is required")
        try:
            cfg = builder.normalize(body.get("config"))
            code_text, requirements, warnings = builder.render(
                cfg, name
            )
        except ValueError as exc:
            return self._error(400, str(exc))
        ok, message, script = write_builder_bot(
            (body.get("cwd") or "").strip(),
            code_text,
            requirements,
            bool(body.get("createDir")),
        )
        if not ok:
            return self._json(400, {"ok": False, "error": message})

        cwd = os.path.dirname(script)
        bot_id = (body.get("id") or "").strip()
        existing = find_bot(bot_id) if bot_id else None
        payload = {
            "name": name,
            "script": script,
            "cwd": cwd,
            "python": (body.get("python") or "").strip(),
            "autostart": bool(body.get("autostart")),
            "autoRestart": bool(body.get("autoRestart")),
            "builder": {"config": cfg},
        }
        icon_in = (body.get("icon") or "").strip()
        if icon_in:
            payload["icon"] = normalize_icon(icon_in)
        if "env" in body:
            payload["env"] = body.get("env")
        if body.get("username"):
            payload["username"] = body.get("username")

        try:
            if existing:
                updated = self._normalize_bot(payload, existing=existing)
                with STORE_LOCK:
                    existing.clear()
                    existing.update(updated)
                bot = existing
                runtime = RUNTIMES.get(bot["id"])
                if runtime:
                    runtime.bot = bot
                status = 200
            else:
                bot = self._normalize_bot(payload)
                with STORE_LOCK:
                    BOTS.append(bot)
                RUNTIMES[bot["id"]] = BotRuntime(bot)
                status = 201
            save_store()
        except ValueError as exc:
            return self._error(400, str(exc))

        installed = None
        output = ""
        if body.get("install"):
            installed, output = run_requirements(
                cwd, (body.get("python") or "").strip() or default_python()
            )
        return self._json(status, {
            "ok": True,
            "bot": public_bot(bot),
            "script": script,
            "warnings": warnings,
            "installed": installed,
            "output": output,
        })

    def _pick(self, body):
        kind = "dir" if (body.get("kind") == "dir") else "file"
        ok, err, path = pick_path(kind)
        return self._json(200 if ok else 400, {"ok": ok, "path": path, "error": err})

    # -- api: PUT ---------------------------------------------------------
    def _api_put(self, parts, body):
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "bots":
            bot_id = parts[2]
            bot = find_bot(bot_id)
            if not bot:
                return self._error(404, "Bot not found")
            updated = self._normalize_bot(body, existing=bot)
            with STORE_LOCK:
                bot.clear()
                bot.update(updated)
            runtime = RUNTIMES.get(bot_id)
            if runtime:
                runtime.bot = bot
            save_store()
            return self._json(200, {"bot": public_bot(bot)})
        return self._error(404, "Not found")

    # -- api: DELETE ------------------------------------------------------
    def _api_delete(self, parts):
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "bots":
            bot_id = parts[2]
            bot = find_bot(bot_id)
            if not bot:
                return self._error(404, "Bot not found")
            runtime = RUNTIMES.pop(bot_id, None)
            if runtime:
                runtime.stop()
                with runtime.lock:
                    runtime.subscribers.clear()
            with STORE_LOCK:
                if bot in BOTS:
                    BOTS.remove(bot)
            save_store()
            try:
                os.remove(os.path.join(LOGS_DIR, bot_id + ".log"))
            except OSError:
                pass
            return self._json(200, {"ok": True})
        return self._error(404, "Not found")


# ---------------------------------------------------------------------------
# startup / shutdown
# ---------------------------------------------------------------------------

def choose_port(start=DEFAULT_PORT, tries=25):
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start


def stop_all():
    for runtime in list(RUNTIMES.values()):
        try:
            runtime.stop()
        except Exception:
            pass


def shutdown_and_exit():
    time.sleep(0.25)
    try:
        stop_all()
        save_store()
    finally:
        os._exit(0)


def write_crash_log(exc_text):
    try:
        ensure_dirs()
        with open(ERROR_FILE, "a", encoding="utf-8") as fh:
            fh.write("\n===== %s =====\n%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), exc_text))
    except OSError:
        pass


def main():
    ensure_dirs()
    load_store()
    for bot in BOTS:
        RUNTIMES[bot["id"]] = BotRuntime(bot)

    port = choose_port(DEFAULT_PORT)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.daemon_threads = True
    url = "http://127.0.0.1:%d/" % port

    stop_flag = {"done": False}

    def shutdown():
        if stop_flag["done"]:
            return
        stop_flag["done"] = True
        stop_all()
        save_store()

    atexit.register(shutdown)

    def autostart():
        time.sleep(0.4)
        for bot in list(BOTS):
            if bot.get("autostart"):
                runtime = RUNTIMES.get(bot["id"])
                if runtime:
                    runtime.start(reset_restarts=True)

    threading.Thread(target=autostart, daemon=True).start()
    if not os.environ.get("TELEDOCK_NO_BROWSER"):
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()

    print("%s v%s" % (APP_NAME, APP_VERSION))
    print("Serving on %s" % url)
    print("Press Ctrl+C to stop all bots and exit.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down ...")
    finally:
        shutdown()
        try:
            httpd.server_close()
        except Exception:
            pass


def run():
    try:
        main()
    except Exception:
        text = traceback.format_exc()
        write_crash_log(text)
        sys.stderr.write(text)
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                APP_NAME,
                "TeleDock failed to start.\n\n%s\n\nDetails: %s" % (text.strip().splitlines()[-1], ERROR_FILE),
            )
            root.destroy()
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    run()
