import os, fcntl, time, threading, json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

PORT = 8766
CODES = {"red": 0xa1, "green": 0xa2, "blue": 0xa3}
OFF = 0x99
state = {"red": False, "green": False, "blue": False, "off": False}
lock = threading.Lock()
fd = os.open("/dev/ledjni", 2)

def refresh():
    while True:
        with lock:
            s = dict(state)
        try:
            if s["off"]:
                fcntl.ioctl(fd, OFF, 0)
            else:
                for c in CODES:
                    if s[c]:
                        fcntl.ioctl(fd, CODES[c], 255)
        except OSError:
            pass
        time.sleep(0.3)

def apply(r, g, b, off=False):
    with lock:
        state.update(red=r, green=g, blue=b, off=off)

COLORS = {
    "red": (1, 0, 0), "green": (0, 1, 0), "blue": (0, 0, 1),
    "white": (1, 1, 1), "yellow": (1, 1, 0),
    "cyan": (0, 1, 1), "magenta": (1, 0, 1),
}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        p = u.path.strip("/").split("/")
        q = parse_qs(u.query)
        if p[0] == "color" and len(p) > 1:
            n = p[1]
            if n in COLORS:
                apply(*COLORS[n])
            elif n == "off":
                apply(0, 0, 0, True)
            elif n == "default":
                apply(0, 0, 0)
        elif p[0] == "set":
            g = lambda k: q.get(k, ["0"])[0] == "1"
            apply(g("red"), g("green"), g("blue"))
        with lock:
            out = json.dumps({"ok": True, "state": state}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)

threading.Thread(target=refresh, daemon=True).start()
HTTPServer(("0.0.0.0", PORT), H).serve_forever()
