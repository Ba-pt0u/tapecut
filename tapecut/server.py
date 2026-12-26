"""HTTP API and static web UI, on the standard library only.

Videos are addressed by content hash, never by a client-supplied path. On a loopback
address a per-launch token protects the API; elsewhere a password is mandatory.
"""

import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import shutil
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__, config, encode, frames, jobs, media, naming, password as passwords
from . import profiles, project, proxy

WEB = Path(__file__).parent / "web"
LOOPBACK = ("127.0.0.1", "localhost", "::1")
GEOCODER = "https://nominatim.openstreetmap.org/search"
# not left to the system table, which is incomplete or wrong on some Windows installations
TYPES = {".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2"}
MAX_BODY = 4 << 20
THUMBNAILS = threading.Semaphore(3)
MAX_STREAMS = 4      # live conversions at once
AUTH_DELAY = 1.0     # seconds lost on a wrong password
CSP = "default-src 'self'; img-src 'self' blob:; media-src 'self'; frame-ancestors 'none'"


class Error(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def inside(path, roots) -> Path:
    """Resolve a client-supplied folder and refuse anything outside the roots."""
    resolved = Path(path).expanduser().resolve()
    if roots is not None and not any(resolved.is_relative_to(r) for r in roots):
        raise Error(403, "folder not allowed")
    return resolved


def update_settings(changes: dict, roots) -> config.Settings:
    settings = config.load()
    choices = {"profile": tuple(encode.PROFILES), "deinterlace": ("auto", "always", "never"),
               "hardware": ("auto", "none", *encode.BACKENDS), "language": ("", "fr", "en")}
    for key, value in changes.items():
        if not hasattr(settings, key):
            raise Error(400, f"unknown setting: {key}")
        if key in choices and value not in choices[key]:
            raise Error(400, f"invalid {key}")
        if key == "sources":
            value = [str(inside(v, roots)) for v in value]
        elif key == "output" and value:
            value = str(inside(value, roots))
        elif key == "proxy_height":
            value = max(144, min(1080, int(value)))
        elif key == "geocoding":
            value = bool(value)
        elif key in ("name_template", "date_format"):
            value = str(value)[:200]
        setattr(settings, key, value)
    naming.render(settings.name_template, settings.date_format, date="2000-01-31")
    config.save(settings)
    return settings


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, host="127.0.0.1", port=0, password="", roots=None, run_jobs=True,
                 desktop=False):
        self.local = host in LOOPBACK
        # a password changed from the interface only counts where one is asked for
        self.changed = passwords.load() if password or not self.local else None
        if not self.local and not password and not self.changed:
            raise ValueError("set TAPECUT_PASSWORD to listen beyond this machine")
        self.password = password
        self.protected = bool(password or self.changed)
        self.checking = threading.Lock()
        self.accepted = None  # digest of the last right password, as hashing is slow on purpose
        self.desktop = desktop
        self.on_quit = None
        self.streams = threading.BoundedSemaphore(MAX_STREAMS)
        self.failures = threading.Lock()  # one password guess at a time
        self.token = secrets.token_urlsafe(24)
        if roots is None and not self.local:
            roots = [Path.home()]
        self.roots = None if roots is None else [Path(r).resolve() for r in roots]
        super().__init__((host, port), Handler)
        self.queue = jobs.Queue(run=run_jobs)

    @property
    def url(self):
        host = "127.0.0.1" if self.server_address[0] == "0.0.0.0" else self.server_address[0]
        base = f"http://{host}:{self.server_address[1]}/"
        return base if self.protected else f"{base}?token={self.token}"

    def right_password(self, given: bytes) -> bool:
        with self.checking:  # one slow hash at a time, never across a change of password
            return self._verify(given)

    def _verify(self, given: bytes) -> bool:
        digest = hashlib.sha256(given).digest()
        if self.accepted and hmac.compare_digest(digest, self.accepted):
            return True
        if self.changed:
            right = passwords.matches(given, self.changed)
        else:
            right = hmac.compare_digest(given, self.password.encode())
        if right:
            self.accepted = digest
        return right

    def server_close(self):
        self.queue.stop()
        super().server_close()


ROUTES = []


def route(method, pattern):
    def add(function):
        ROUTES.append((method, re.compile(pattern), function))
        return function
    return add


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "tapecut"
    sys_version = ""
    timeout = 60  # drop clients that stop talking

    def log_message(self, *args):
        pass  # URLs would put the token and file ids in logs

    def do_GET(self):
        self._handle("GET")

    do_HEAD = do_GET

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")

    def _handle(self, method):
        url = urllib.parse.urlsplit(self.path)
        self.query = dict(urllib.parse.parse_qsl(url.query))
        self.sent = False
        try:
            self._guard(method, url.path)
            if self.sent:
                return
            # always consume the body, or a kept-alive connection reads it as a request
            self.payload = self._read_body() if method in ("POST", "PUT", "DELETE") else b""
            for verb, pattern, function in ROUTES:
                if verb == method and (match := pattern.fullmatch(url.path)):
                    result = function(self, *match.groups())
                    if not self.sent:
                        self._json(result if result is not None else {})
                    return
            raise Error(404, "not found")
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except Exception as error:
            status = getattr(error, "status", None) or (
                404 if isinstance(error, KeyError) else
                400 if isinstance(error, (ValueError, TypeError)) else 500)
            if not self.sent:
                self.close_connection = True  # the request body may not have been read
                self._json({"error": str(error)}, status)

    def _guard(self, method, path):
        server = self.server
        host = self.headers.get("Host", "")
        if server.local:  # DNS rebinding
            if host.rsplit(":", 1)[0].strip("[]") not in LOOPBACK:
                raise Error(403, "unexpected Host header")
        if method not in ("GET",):
            origin = self.headers.get("Origin")
            if origin and urllib.parse.urlsplit(origin).netloc != host:
                raise Error(403, "cross-origin request")
            if self.headers.get_content_type() != "application/json":
                raise Error(415, "application/json expected")
        if server.protected:
            kind, _, value = self.headers.get("Authorization", "").partition(" ")
            if kind == "Basic":
                given = base64.b64decode(value).partition(b":")[2]
                if server.right_password(given):
                    return
            self.close_connection = True
            if kind:
                with server.failures:
                    time.sleep(AUTH_DELAY)
            self._send(401, b"", "text/plain", {"WWW-Authenticate": 'Basic realm="tapecut"'})
            return
        cookie = f"tapecut{server.server_address[1]}"
        if method == "GET" and path == "/" and self.query.get("token") == server.token:
            self._send(303, b"", "text/plain", {
                "Location": "/", "Set-Cookie": f"{cookie}={server.token}; HttpOnly; SameSite=Strict; Path=/"})
            return
        jar = dict(p.strip().partition("=")[::2] for p in self.headers.get("Cookie", "").split(";"))
        given = jar.get(cookie) or self.headers.get("Authorization", "").removeprefix("Bearer ")
        if not hmac.compare_digest(given.encode(), server.token.encode()):
            raise Error(403, "open tapecut with the link it printed")

    def _headers(self, status, kind, headers):
        self.sent = True
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()

    def _send(self, status, body, kind, headers=None):
        self._headers(status, kind, {"Content-Length": str(len(body)), "Cache-Control": "no-store",
                                     **(headers or {})})
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, value, status=200):
        self._send(status, json.dumps(value).encode(), "application/json")

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 <= length <= MAX_BODY:
            raise Error(413, "request too large")
        return self.rfile.read(length)

    def body(self) -> dict:
        value = json.loads(self.payload or b"{}")
        if not isinstance(value, dict):
            raise Error(400, "object expected")
        return value

    def file(self, path: Path):
        """Serve a file, honouring a single byte range (needed to seek in videos)."""
        size = path.stat().st_size
        start, end, status = 0, size - 1, 200
        headers = {"Accept-Ranges": "bytes", "Cache-Control": "no-cache"}
        if match := re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "")):
            first, last = match.groups()
            if first:
                start, end = int(first), min(int(last or size - 1), size - 1)
            elif last:
                start = max(0, size - int(last))
            if start > end:
                return self._send(416, b"", "text/plain", {"Content-Range": f"bytes */{size}"})
            status, headers["Content-Range"] = 206, f"bytes {start}-{end}/{size}"
        headers["Content-Length"] = str(end - start + 1)
        kind = TYPES.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self._headers(status, kind, headers)
        if self.command == "HEAD":
            return
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0 and (chunk := f.read(min(1 << 18, left))):
                self.wfile.write(chunk)
                left -= len(chunk)


@route("GET", r"/")
def index(request):
    request.file(WEB / "index.html")


@route("GET", r"/static/([a-z0-9_-]+\.(?:js|css|svg|woff2))")
def static(request, name):
    path = WEB / name
    if not path.is_file():
        raise Error(404, "not found")
    request.file(path)


@route("GET", r"/api/state")
def state(request):
    settings = config.load()
    try:
        from .stamp import _engine
        _engine()
        ocr = True
    except Exception:
        ocr = False
    return {"version": __version__, "settings": asdict(settings), "ocr": ocr, "desktop": request.server.desktop,
            "password": request.server.protected,
            "profiles": list(profiles.load().values()), "jobs": request.server.queue.list()}


@route("PUT", r"/api/password")
def change_password(request):
    server, body = request.server, request.body()
    if not server.protected:
        raise Error(404, "no password is used on this machine")
    current, new = str(body.get("current", "")), str(body.get("new", ""))
    if len(new) < passwords.MIN_LENGTH:
        raise Error(400, f"at least {passwords.MIN_LENGTH} characters")
    with server.checking:
        if server._verify(current.encode()):
            server.changed = passwords.save(new)
            server.accepted = None
            return None
    with server.failures:
        time.sleep(AUTH_DELAY)
    raise Error(403, "wrong current password")


@route("GET", r"/api/encoders")
def encoders(request):
    return {name: encode.available(spec["codec"]) for name, spec in encode.PROFILES.items()}


@route("PUT", r"/api/settings")
def put_settings(request):
    return asdict(update_settings(request.body(), request.server.roots))


@route("GET", r"/api/browse")
def browse(request):
    roots = request.server.roots
    wanted = request.query.get("path") or str(roots[0] if roots else Path.home())
    folder = inside(wanted, roots)
    if not folder.is_dir():
        raise Error(404, "no such folder")
    names = []
    with os.scandir(folder) as entries:
        for entry in entries:
            try:
                if entry.is_dir() and not entry.name.startswith("."):
                    names.append(entry.name)
            except OSError:
                continue
    parent = folder.parent
    allowed = roots is None or any(parent.is_relative_to(r) for r in roots)
    drives = os.listdrives() if os.name == "nt" and hasattr(os, "listdrives") else []
    return {"path": str(folder), "parent": str(parent) if allowed and parent != folder else "",
            "roots": [str(r) for r in roots or drives],
            "folders": [{"name": n, "path": str(folder / n)} for n in sorted(names, key=str.lower)]}


@route("POST", r"/api/scan")
def scan(request):
    return {"files": project.scan(config.load())}


@route("GET", r"/api/files/(\w+)")
def get_file(request, tape_id):
    tape = project.load(tape_id)
    settings = config.load()
    tape["direct"] = media.plays_in_browser(tape["info"])
    tape["proxy"] = proxy.path(tape_id, settings.proxy_height).is_file()
    tape["exported"] = [project.exported(tape, s, settings) for s in tape["segments"]]
    del tape["reads"]
    return tape


@route("GET", r"/api/files/(\w+)/summary")
def summary(request, tape_id):
    return project.summary(project.load(tape_id), config.load())


@route("GET", r"/api/files/(\w+)/plan")
def plan(request, tape_id):
    """What an export would write: one name per segment kept."""
    tape = project.load(tape_id)
    settings = config.load()
    if not settings.output:
        raise Error(400, "no output folder configured")
    return {"output": settings.output, "profile": settings.profile,
            "version": project.plan_version(tape, settings), "clips": project.plan(tape, settings)}


@route("PUT", r"/api/files/(\w+)/segments")
def put_segments(request, tape_id):
    body = request.body()
    with project.lock:
        tape = project.load(tape_id)
        # a page opened before a detection must not overwrite its result
        busy = any(j["kind"] == "detect" and j["tape"] == tape_id and j["status"] in ("queued", "running")
                   for j in request.server.queue.list())
        if busy or body.get("revision", tape.get("revision", 0)) != tape.get("revision", 0):
            raise Error(409, "the dates of this tape are being or were just detected: your change was not saved")
        segments = project.clean_segments(body["segments"], tape["info"]["duration"])
        project.update(tape_id, segments=segments)
    return get_file(request, tape_id)


@route("POST", r"/api/files/(\w+)/retag")
def retag(request, tape_id):
    return {"retagged": project.retag(tape_id, config.load())}


@route("GET", r"/api/files/(\w+)/frame")
def frame(request, tape_id):
    tape = project.load(tape_id)
    at = min(float(request.query.get("t", 0)), tape["info"]["duration"])
    data = frames.jpeg(project.source_of(tape), at, "median" in request.query, tape["info"])
    request._send(200, data, "image/jpeg")


@route("GET", r"/api/files/(\w+)/thumb")
def thumb(request, tape_id):
    tape = project.load(tape_id)
    at = min(float(request.query.get("t", 0)), max(0.0, tape["info"]["duration"] - 0.5))
    width = min(720, max(80, int(request.query.get("w", 160))))
    with THUMBNAILS:  # a page asks for many at once, each one is an ffmpeg process
        data = frames.thumbnail(project.source_of(tape), at, tape["info"], width)
    request._send(200, data, "image/jpeg", {"Cache-Control": "private, max-age=86400"})


@route("GET", r"/api/files/(\w+)/video")
def video(request, tape_id):
    tape = project.load(tape_id)
    if "proxy" in request.query:
        path = proxy.path(tape_id, config.load().proxy_height)
    else:
        path = project.source_of(tape)
    request.file(path)


@route("GET", r"/api/files/(\w+)/stream")
def stream(request, tape_id):
    tape = project.load(tape_id)
    settings = config.load()
    if not request.server.streams.acquire(timeout=10):
        raise Error(503, "too many videos are being converted")
    process = proxy.stream(project.source_of(tape), tape["info"], settings.proxy_height,
                           max(0.0, float(request.query.get("t", 0))), settings.hardware)
    try:
        request.close_connection = True  # length unknown: the close ends the body
        request._headers(200, "video/mp4", {"Cache-Control": "no-store", "Connection": "close"})
        if request.command != "HEAD":
            shutil.copyfileobj(process.stdout, request.wfile, 1 << 16)
    finally:
        process.kill()
        process.stdout.close()
        process.wait()
        request.server.streams.release()


@route("POST", r"/api/calibrate")
def calibrate(request):
    body = request.body()
    tape = project.load(str(body["id"]))
    naming.parse_date(body["date"])
    return profiles.calibrate(project.source_of(tape), tape["info"], float(body["t"]), body["box"],
                              body["date"], str(body.get("name", ""))[:80])


@route("DELETE", r"/api/profiles/(\w+)")
def delete_profile(request, profile_id):
    profiles.delete(profile_id)


@route("GET", r"/api/jobs")
def list_jobs(request):
    return {"jobs": request.server.queue.list()}


@route("POST", r"/api/jobs")
def add_job(request):
    body = request.body()
    options = {}
    if body["kind"] == "detect":
        if body.get("profile") not in profiles.load():
            raise Error(400, "calibrate a camcorder first")
        options["profile"] = body["profile"]
    tape_id = str(body["id"])
    # the lock keeps a job from starting in the middle of a save (see put_segments)
    with project.lock:
        if body["kind"] == "export":
            settings = config.load()
            if not settings.output:
                raise Error(400, "no output folder configured")
            if "plan" in body:
                if body["plan"] != project.plan_version(project.load(tape_id), settings):
                    raise Error(409, "the tape or the settings changed: check the list of files again")
                options["plan"] = body["plan"]
        return request.server.queue.add(body["kind"], tape_id, **options)


@route("DELETE", r"/api/jobs/(\w+)")
def cancel_job(request, job_id):
    request.server.queue.cancel(job_id)


@route("POST", r"/api/quit")
def quit_application(request):
    if not request.server.desktop or not request.server.on_quit:
        raise Error(403, "only the desktop application can be closed from here")
    request._json({})
    threading.Timer(0.2, request.server.on_quit).start()


@route("GET", r"/api/geocode")
def geocode(request):
    if not config.load().geocoding:
        raise Error(403, "place lookup is disabled in the settings")
    query = urllib.parse.urlencode({"format": "jsonv2", "limit": 5, "q": request.query.get("q", "")[:200]})
    call = urllib.request.Request(f"{GEOCODER}?{query}", headers={"User-Agent": f"tapecut/{__version__}"})
    try:
        with urllib.request.urlopen(call, timeout=10) as response:
            found = json.load(response)
    except OSError as error:
        raise Error(502, "place lookup failed") from error
    return {"places": [{"name": p["display_name"], "lat": float(p["lat"]), "lon": float(p["lon"])}
                       for p in found]}


def serve(host="127.0.0.1", port=0, browser=True):
    roots = os.environ.get("TAPECUT_ROOTS")
    server = Server(host, port, os.environ.get("TAPECUT_PASSWORD", ""),
                    roots.split(os.pathsep) if roots else None)
    print(f"tapecut is running at {server.url}", flush=True)
    if browser and server.local:
        webbrowser.open(server.url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
