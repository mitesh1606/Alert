"""Local app: shows the website AND lets you run stock_alerts.py from it (button + automatic schedule).

Start:  python server.py      then open  http://localhost:8000
Stop:   Ctrl+C
Needs nothing to install. Only your own computer can open it (127.0.0.1).
"""
import json, os, re, subprocess, sys, threading, time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8000"))
IST = timezone(timedelta(hours=5, minutes=30))
SCHEDULE_FILE = os.path.join(HERE, "schedule.json")

# Only these files are ever sent to the browser (so .env with your API key can never be opened).
FILES = {"/": "index.html", "/index.html": "index.html", "/news.json": "news.json", "/health.json": "health.json",
         "/manifest.webmanifest": "manifest.webmanifest", "/sw.js": "sw.js", "/icon-192.png": "icon-192.png", "/icon-512.png": "icon-512.png"}
TYPES = {".webmanifest": "application/manifest+json", ".js": "text/javascript; charset=utf-8", ".png": "image/png", ".html": "text/html; charset=utf-8", ".json": "application/json; charset=utf-8"}

lock = threading.Lock()
state = {"running": False, "started": 0, "finished": 0, "code": None, "trigger": "", "output": [], "next": 0}
sched = {"mode": "interval", "minutes": 5, "times": []}
changed = threading.Event()  # set when the schedule is edited so the timer restarts


def clean_schedule(s):
    mode = s.get("mode")
    if mode not in ("off", "interval", "times"):
        raise ValueError("Choose Off, Every few minutes, or Fixed times.")
    out = {"mode": mode, "minutes": 5, "times": []}
    if mode == "interval":
        try:
            m = int(s.get("minutes", 5))
        except Exception:
            raise ValueError("Minutes must be a number.")
        if not 1 <= m <= 1440:
            raise ValueError("Minutes must be between 1 and 1440.")
        out["minutes"] = m
    if mode == "times":
        raw = s.get("times", [])
        if isinstance(raw, str):
            raw = re.split(r"[,;\s]+", raw)
        times = set()
        for t in raw:
            if not t:
                continue
            m = re.fullmatch(r"(\d{1,2}):(\d{2})", t.strip())
            if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
                raise ValueError(f"'{t}' is not a time. Use 24-hour HH:MM, like 09:30 or 16:45.")
            times.add(f"{int(m.group(1)):02d}:{m.group(2)}")
        if not times:
            raise ValueError("Add at least one time, like 09:30.")
        out["times"] = sorted(times)
    return out


def load_schedule():
    global sched
    try:
        with open(SCHEDULE_FILE, encoding="utf-8") as f:
            sched = clean_schedule(json.load(f))
    except Exception:
        pass  # no file yet or a broken one: keep the default (every 5 minutes)


def save_schedule(s):
    global sched
    with lock:
        sched = s
        state["next"] = compute_next(s, time.time())
    with open(SCHEDULE_FILE, "w", encoding="utf-8") as f:
        json.dump(s, f)
    changed.set()


def compute_next(s, base):
    """When should the next automatic run happen (unix time)? 0 = never."""
    if s["mode"] == "off":
        return 0
    if s["mode"] == "interval":
        return base + s["minutes"] * 60
    d = datetime.fromtimestamp(base, IST)
    options = []
    for day in (0, 1):
        for t in s["times"]:
            h, m = map(int, t.split(":"))
            c = (d + timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)
            if c.timestamp() > base:
                options.append(c.timestamp())
    return min(options) if options else 0


def run_script(trigger):
    """Start stock_alerts.py in the background. Returns False if it is already running."""
    with lock:
        if state["running"]:
            return False
        state.update(running=True, started=time.time(), finished=0, code=None, trigger=trigger, output=[])
    threading.Thread(target=_worker, daemon=True).start()
    return True


def _add(line):
    with lock:
        state["output"] = (state["output"] + [line])[-80:]


def _worker():
    code = -1
    try:
        p = subprocess.Popen([sys.executable, "-u", "stock_alerts.py"], cwd=HERE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for line in p.stdout:
            _add(line.rstrip())
        code = p.wait()
    except Exception as e:
        _add(f"Could not start the script: {e}")
    with lock:
        state.update(running=False, finished=time.time(), code=code)


def scheduler():
    with lock:
        state["next"] = time.time() + 3 if sched["mode"] == "interval" else compute_next(sched, time.time())
    while True:
        changed.wait(timeout=2)
        changed.clear()
        with lock:
            s, due = dict(sched), state["next"]
        if s["mode"] == "off" or not due or time.time() < due:
            continue
        run_script("auto")  # if a run is still going, this one is skipped
        with lock:
            state["next"] = compute_next(sched, time.time())


def status():
    with lock:
        return {**state, "output": list(state["output"]), "schedule": dict(sched), "now": time.time()}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body, ctype="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def host_ok(self):
        # blocks other websites from talking to this local app
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        good = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
        return host in good and (origin is None or origin.replace("http://", "") in good)

    def do_GET(self):
        if not self.host_ok():
            return self.reply(403, {"error": "forbidden"})
        path = self.path.split("?")[0]
        if path == "/api/status":
            return self.reply(200, status())
        name = FILES.get(path)
        full = os.path.join(HERE, name) if name else None
        if not full or not os.path.exists(full):
            return self.reply(404, {"error": "not found"})
        with open(full, "rb") as f:
            self.reply(200, f.read(), TYPES[os.path.splitext(name)[1]])

    def do_POST(self):
        if not self.host_ok():
            return self.reply(403, {"error": "forbidden"})
        path = self.path.split("?")[0]
        try:
            size = min(int(self.headers.get("Content-Length") or 0), 4096)
            body = json.loads(self.rfile.read(size) or b"{}")
        except Exception:
            return self.reply(400, {"error": "Bad request."})
        if path == "/api/run":
            return self.reply(200, {"started": run_script("button")})
        if path == "/api/schedule":
            try:
                save_schedule(clean_schedule(body))
            except ValueError as e:
                return self.reply(400, {"error": str(e)})
            return self.reply(200, status())
        self.reply(404, {"error": "not found"})


if __name__ == "__main__":
    load_schedule()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        sys.exit(f"Port {PORT} is busy. Close the other server (python -m http.server) or run: set PORT=8001 && python server.py")
    threading.Thread(target=scheduler, daemon=True).start()
    print(f"Stock News is running: http://localhost:{PORT}   (press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
