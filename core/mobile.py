"""Phone companion: serves web/mobile.html on the shop Wi-Fi so a phone can send files, preview and print.
Every API call needs the PIN shown in the settings. Only the calls in ALLOWED are reachable: nothing that opens
folders, reads paths on this PC or changes settings."""
import hmac
import json
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .errors import AppError

ALLOWED = {"m_init", "m_upload", "files", "file_info", "page_img", "printers", "printer_caps", "summary", "print",
           "preview", "preview_img", "jobs", "job_action"}
STATIC = {"/": "mobile.html", "/mobile.html": "mobile.html", "/mobile.js": "mobile.js", "/mobile.css": "mobile.css",
          "/manifest.json": "manifest.json", "/icon.png": "icon.png", "/fonts/ZainPC.ttf": "fonts/ZainPC.ttf"}
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/manifest+json", ".png": "image/png", ".ttf": "font/ttf"}
MAX_BODY = 150 * 1024 * 1024      # base64 upload of a ~110 MB file
MAX_FAILS, LOCK_SECONDS = 8, 60   # wrong PINs from one address before it is locked out for a while
DROP_PER_MINUTE = 30              # customer uploads per phone per minute
DROP_MAX_BODY = 480 * 1024 * 1024  # base64 of a ~350 MB file; the customer page states "any size"
UPLOAD_SLOTS = 3                  # request bodies read at the same time (each can be large)
DROP_OFF_PAGE = """<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CopyPro</title><body style="font-family:Tahoma,sans-serif;text-align:center;padding:60px 20px;color:#334">
<h2>الرابط غير فعّال</h2><p>اطلب من المحل رمز QR الجديد.</p></body></html>""".encode()


def qr_png(text, scale=10):
    """QR code as PNG bytes. shortcut: needs the `segno` package (pip install segno)."""
    try:
        import segno
    except ImportError:
        raise AppError("qr_missing")
    import io
    buf = io.BytesIO()
    segno.make(text, error="m").save(buf, kind="png", scale=scale, border=2)
    return buf.getvalue()


def new_pin():
    return f"{secrets.randbelow(10 ** 6):06d}"


def local_addresses():
    """IPv4 addresses of this PC on the local network (what the phone types / opens)."""
    ips = set()
    try:
        ips.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    try:   # the address of the interface that has the default route (UDP connect sends nothing)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith(("127.", "169.254.", "0.")))


class _Handler(BaseHTTPRequestHandler):
    server_version = "CopyPro"
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", cache=False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False, default=str).encode())

    def do_GET(self):
        owner, path = self.server.owner, self.path.split("?")[0]
        if path.startswith("/s/"):            # customer page from the QR: only while «استقبال من الموبايل» is on
            ip = self.client_address[0]
            if owner.locked(ip) or not owner.drop_ok(path[3:].strip("/")):
                owner.failed(ip)              # wrong links count toward the same lockout as wrong PINs
                return self._send(404, DROP_OFF_PAGE, "text/html; charset=utf-8")
            return self._send(200, (owner.web / "drop.html").read_bytes(), TYPES[".html"])
        rel = STATIC.get(path)
        if rel in ("mobile.html", "mobile.js", "mobile.css", "manifest.json") and not owner.store.settings().get("mobile"):
            rel = None                        # the staff page is off: the server may be running for customers only
        f = owner.web / rel if rel else None
        if not f or not f.is_file():
            return self._send(404, b"not found", "text/plain")
        self._send(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"), cache=f.suffix == ".ttf")

    def _reject(self, code, obj):
        self.close_connection = True          # the body was never read: do not reuse the connection
        return self._json(code, obj)

    def _body(self, owner, length):
        """Read the body only after every check passed, and only a few at a time (each can be ~100 MB)."""
        if not owner.uploads.acquire(timeout=30):
            return None
        try:
            return self.rfile.read(length)
        finally:
            owner.uploads.release()

    def do_POST(self):
        owner, ip = self.server.owner, self.client_address[0]
        length = int(self.headers.get("Content-Length") or 0)
        path = self.path.split("?")[0]
        if owner.locked(ip):
            return self._reject(429, {"ok": False, "error": "locked"})
        if path.startswith("/s/") and path.rsplit("/", 1)[-1] in ("upload", "detect", "crop"):   # customer QR page
            token, action = path[3:].rsplit("/", 1)
            token = token.strip("/")
            if not owner.drop_ok(token):
                owner.failed(ip)
                return self._reject(404, {"ok": False, "error": "drop_off"})
            if length > DROP_MAX_BODY:
                return self._reject(413, {"ok": False, "error": "file_too_big"})
            if action != "detect" and not owner.drop_allowed(ip):   # detect saves nothing: no rate limit
                return self._reject(429, {"ok": False, "error": "too_many"})
            body = self._body(owner, length)
            if body is None:
                return self._reject(503, {"ok": False, "error": "busy"})
            return self._drop(owner, action, body)
        if not owner.store.settings().get("mobile"):
            return self._reject(404, {"ok": False, "error": "internal", "detail": "off"})
        if not hmac.compare_digest(self.headers.get("X-Pin", "").encode(), owner.pin().encode()):
            owner.failed(ip)
            return self._reject(401, {"ok": False, "error": "bad_pin"})
        owner.fails.pop(ip, None)
        name = path.removeprefix("/api/")
        if name not in ALLOWED:
            return self._reject(404, {"ok": False, "error": "internal", "detail": "no method"})
        if length > MAX_BODY:
            return self._reject(413, {"ok": False, "error": "file_too_big"})
        body = self._body(owner, length)
        if body is None:
            return self._reject(503, {"ok": False, "error": "busy"})
        try:
            args = json.loads(body or b"[]")
            if not isinstance(args, list):
                raise ValueError
            res = getattr(owner.api, name)(*args)
        except (ValueError, TypeError):
            return self._json(400, {"ok": False, "error": "internal", "detail": "bad request"})
        self._json(200, res)

    def _drop(self, owner, action, body):
        """A customer request. upload {name,customer,b64}; detect {b64,corners?}; crop {name,customer,b64,corners,kind,enhance}.
        Link, size and rate were checked before the body was read."""
        try:
            d = json.loads(body or b"{}")
            if not isinstance(d, dict):
                raise ValueError
            if action == "detect":
                res = owner.api.drop_detect(str(d["b64"]), d.get("corners"))
            elif action == "crop":
                res = owner.api.drop_crop(str(d["name"])[:120], str(d.get("customer", ""))[:40].strip(),
                                          str(d["b64"]), d.get("corners"), str(d.get("kind", "unified")),
                                          str(d.get("enhance", "light")))
            else:
                res = owner.api.drop_upload(str(d["name"])[:120], str(d.get("customer", ""))[:40].strip(), str(d["b64"]))
        except (ValueError, KeyError, TypeError):
            return self._json(400, {"ok": False, "error": "internal", "detail": "bad request"})
        self._json(200, res)


class MobileServer:
    def __init__(self, api, web_dir, store):
        self.api, self.web, self.store = api, Path(web_dir), store
        self.httpd, self.port = None, None
        self.fails = {}   # ip -> (count, last time)
        self.drops = {}   # ip -> recent customer upload times
        self.mdns = None  # answers copypro.local while the server runs (core/mdns.py)
        self.uploads = threading.BoundedSemaphore(UPLOAD_SLOTS)   # bodies being read at the same time

    # ----- customer link (QR) -----
    def drop_token(self):
        """The code in the customer link: fixed, or a new one every day when «يتغيّر يومياً» is on."""
        s = self.store.settings()
        secret = s.get("drop_secret") or ""
        if not secret:
            return ""
        if s.get("drop_daily"):
            return hmac.new(secret.encode(), time.strftime("%Y-%m-%d").encode(), "sha256").hexdigest()[:8]
        return secret[:8]

    def drop_ok(self, token):
        want = self.drop_token()
        return bool(self.store.settings().get("drop") and want and hmac.compare_digest(token.encode(), want.encode()))

    def _prune(self):
        """Forget addresses not seen for a while, so these maps do not grow for ever."""
        now = time.time()
        if len(self.fails) > 200:
            self.fails = {k: v for k, v in self.fails.items() if now - v[1] < LOCK_SECONDS}
        if len(self.drops) > 200:
            self.drops = {k: v for k, v in self.drops.items() if v and now - v[-1] < 60}

    def drop_allowed(self, ip):
        self._prune()
        now = time.time()
        recent = [t for t in self.drops.get(ip, []) if now - t < 60]
        if len(recent) >= DROP_PER_MINUTE:
            return False
        self.drops[ip] = recent + [now]
        return True

    def drop_info(self):
        """`name_url` (copypro.local) is what people read; the QR uses the IP in `urls`, which every phone can open."""
        s = self.store.settings()
        port = self.port or s.get("mobile_port", 8770)
        token = self.drop_token()
        return {"on": bool(s.get("drop")) and self.running, "daily": bool(s.get("drop_daily")),
                "urls": [f"http://{ip}:{port}/s/{token}" for ip in local_addresses()] if token else [],
                "name_url": f"http://{self.name_host()}:{port}/s/{token}" if token else ""}

    def name_host(self):
        return self.mdns.host if self.mdns and self.mdns.running else (local_addresses() or ["127.0.0.1"])[0]

    def sync(self):
        """Run the server while the staff page or the customer link is on (OSError when the port is taken)."""
        s = self.store.settings()
        if s.get("mobile") or s.get("drop"):
            self.start(s.get("mobile_port", 8770))
        else:
            self.stop()

    def pin(self):
        return self.store.settings().get("mobile_pin") or ""

    def failed(self, ip):
        self._prune()
        n, _ = self.fails.get(ip, (0, 0))
        self.fails[ip] = (n + 1, time.time())

    def locked(self, ip):
        n, at = self.fails.get(ip, (0, 0))
        if n >= MAX_FAILS and time.time() - at < LOCK_SECONDS:
            return True
        if n >= MAX_FAILS:
            self.fails.pop(ip, None)
        return False

    @property
    def running(self):
        return self.httpd is not None

    def start(self, port):
        if self.httpd and self.port == port:
            return
        self.stop()
        httpd = ThreadingHTTPServer(("0.0.0.0", int(port)), _Handler)   # OSError when the port is taken
        httpd.daemon_threads = True
        httpd.owner = self
        self.httpd, self.port = httpd, int(port)
        threading.Thread(target=httpd.serve_forever, daemon=True, name="mobile").start()
        from .mdns import Responder   # here, not at the top: mdns imports this module
        try:
            self.mdns = self.mdns or Responder("copypro")
            self.mdns.start()
        except OSError:
            self.mdns = None             # name not announced: the IP links still work

    def stop(self):
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
        if self.mdns:
            self.mdns.stop()
        self.httpd = self.port = None

    def info(self):
        port = self.port or self.store.settings().get("mobile_port", 8770)
        urls = [f"http://{ip}:{port}" for ip in local_addresses()]
        if self.mdns and self.mdns.running:
            urls.insert(0, f"http://{self.mdns.host}:{port}")
        return {"on": self.running and bool(self.store.settings().get("mobile")), "pin": self.pin(), "port": port, "urls": urls}
