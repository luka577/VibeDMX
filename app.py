import os, sys, io, ssl, json, time, base64, hashlib, secrets, threading, webbrowser, urllib.request, urllib.parse, webview, serial
import serial.tools.list_ports
from http.server import HTTPServer, BaseHTTPRequestHandler

ssl._create_default_https_context = ssl._create_unverified_context

try:
    import usb.core, usb.backend.libusb0, libusb_package
    HAS_USB = True
except:
    HAS_USB = False

try:
    from PIL import Image
    HAS_PIL = True
except:
    HAS_PIL = False

DATA_DIR = os.path.join(os.getenv("APPDATA") or os.getcwd(), "VibeDMX")
os.makedirs(DATA_DIR, exist_ok=True)
PROJ = os.path.join(DATA_DIR, "vibedmx_data.json")
TOK_FILE = os.path.join(DATA_DIR, "spotify_token.json")

CID = "eb8ebea8c87a411d85c811c0b9588315"
REDIR = "http://127.0.0.1:8888/callback"
AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
PLAYER_URL = "https://api.spotify.com/v1/me/player"

DEFAULT_DATA = {
    "fixtures": [
        {"name": "BeamZ JB90R Star Ball", "type": "BeamZ_JB90R", "start": 1},
        {"name": "RGB Par (6ch)", "type": "RGB6", "start": 8}
    ],
    "scenes": {
        "Party Mix": [255, 255, 0, 120, 0, 180, 0, 0, 100, 255, 0, 0, 255] + [0]*499,
        "Chill Blue": [255, 0, 255, 0, 0, 60, 0, 0, 50, 255, 0, 0, 255] + [0]*499,
        "All Off": [0]*512
    }
}

def get_cover_rgb(url):
    if not HAS_PIL: return (0, 180, 255)
    raw = urllib.request.urlopen(url, timeout=5).read()
    img = Image.open(io.BytesIO(raw)).convert("RGB").resize((24, 24))
    best, best_score = (0, 180, 255), -1
    for r, g, b in img.getdata():
        mx, mn = max(r, g, b), min(r, g, b)
        score = (mx - mn) * 2 + mx * 0.2
        if mx > 35 and score > best_score:
            best_score, best = score, (r, g, b)
    m = max(best)
    return tuple(min(255, int(c * 255.0 / m)) for c in best) if m > 0 else best

def post_token(data_dict):
    body = urllib.parse.urlencode(data_dict).encode("utf-8")
    req = urllib.request.Request(TOKEN_URL, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    res = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))
    res["expires_at"] = time.time() + res.get("expires_in", 3600) - 60
    with open(TOK_FILE, "w") as f: json.dump(res, f)
    return res
def find_libusb0(name=None):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    for folder in [base, DATA_DIR, r"C:\Windows\System32", r"C:\Windows\SysWOW64"]:
        p = os.path.join(folder, "libusb0.dll")
        if os.path.exists(p): return p
    return None

def get_backends():
    res = []
    try:
        b0 = usb.backend.libusb0.get_backend(find_library=find_libusb0) or usb.backend.libusb0.get_backend()
        if b0: res.append(("b0", b0))
    except: pass
    try:
        b1 = libusb_package.get_libusb1_backend()
        if b1: res.append(("b1", b1))
    except: pass
    return res

class Api:
    def __init__(self):
        self.dmx, self.dirty, self.out_ser, self.udmx_dev, self.out_type, self.running = [0]*512, True, None, None, "none", True
        self.tok = json.load(open(TOK_FILE)) if os.path.exists(TOK_FILE) else None
        self.sp_sync = bool(self.tok)
        self.sp_track = "Spotify Ready!" if self.tok else "Click Connect Spotify"
        self.sp_rgb = list((0, 0, 0))
        self.last_img, self._srv = "", None
        threading.Thread(target=self._dmx_loop, daemon=True).start()
        threading.Thread(target=self._spotify_loop, daemon=True).start()

    def spotify_connect(self):
        verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        params = urllib.parse.urlencode({
            "client_id": CID, "response_type": "code", "redirect_uri": REDIR,
            "code_challenge_method": "S256", "code_challenge": challenge,
            "scope": "user-read-playback-state user-read-currently-playing"
        })
        url = f"{AUTH_URL}?{params}"
        api_ref = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                if "code" in q:
                    try:
                        api_ref.tok = post_token({"client_id": CID, "grant_type": "authorization_code", "code": q["code"][0], "redirect_uri": REDIR, "code_verifier": verifier})
                        api_ref.sp_sync = True
                        api_ref.sp_track = "Spotify Connected!"
                        msg = b"<h1>Spotify Connected! You can close this tab and return to VibeDMX.</h1>"
                    except Exception as e:
                        api_ref.sp_track = f"Token err: {e}"
                        msg = f"<h1>Error: {e}</h1>".encode()
                else:
                    msg = b"<h1>Login cancelled</h1>"
                self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(msg)
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            def log_message(self, *a): pass

        def serve():
            try:
                if self._srv:
                    try: self._srv.server_close()
                    except: pass
                self._srv = HTTPServer(("127.0.0.1", 8888), Handler)
                self._srv.serve_forever()
            except Exception as e:
                self.sp_track = f"Port 8888 err: {e}"

        threading.Thread(target=serve, daemon=True).start()
        try: webbrowser.open(url)
        except: os.startfile(url)
        self.sp_track = "Approve login in your browser..."
        return self.sp_track

    def toggle_spotify_sync(self):
        self.sp_sync = not self.sp_sync
        return self.sp_sync

    def get_spotify_state(self):
        return {'track': self.sp_track, 'sync': self.sp_sync, 'rgb': self.sp_rgb, 'active': getattr(self, 'sp_active', False), 'dmx': self.dmx[:32]}

    def _spotify_loop(self):
        self.sp_active = False
        while self.running:
            if self.tok:
                try:
                    if time.time() > self.tok.get('expires_at', 0) and self.tok.get('refresh_token'):
                        self.tok = post_token({'client_id': CID, 'grant_type': 'refresh_token', 'refresh_token': self.tok['refresh_token']})
                    req = urllib.request.Request(PLAYER_URL, headers={'Authorization': 'Bearer ' + self.tok['access_token']})
                    resp = urllib.request.urlopen(req, timeout=5)
                    if resp.status == 204:
                        self.sp_active = False
                        self.sp_track = '⏸ Nothing playing on Spotify'
                    else:
                        cur = json.loads(resp.read().decode('utf-8'))
                        if cur and cur.get('is_playing') and cur.get('item'):
                            self.sp_active = True
                            item = cur['item']
                            self.sp_track = '🎵 ' + item['artists'][0]['name'] + ' - ' + item['name']
                            imgs = item.get('album', {}).get('images', [])
                            if imgs and (imgs[0]['url'] != self.last_img or self.sp_rgb == [0, 0, 0]):
                                self.last_img = imgs[0]['url']
                                self.sp_rgb = list(get_cover_rgb(self.last_img))
                            if self.sp_sync:
                                r, g, b = self.sp_rgb
                                self.dmx[0], self.dmx[1], self.dmx[2], self.dmx[5] = 255, (255 if r > 120 else 0), (255 if b > 120 else 0), 140
                                self.dmx[7], self.dmx[8], self.dmx[9], self.dmx[12] = r, g, b, 255
                                self.dirty = True
                        else:
                            self.sp_active = False
                            self.sp_track = '⏸ Spotify Paused'
                except Exception as e:
                    self.sp_active = False
                    self.sp_track = 'Spotify: ' + str(e)
            time.sleep(1.2)

    def scan_all(self):
        outs, ins = [], []
        try:
            for p in serial.tools.list_ports.comports():
                outs.append({"id": f"com:{p.device}", "name": f"{p.device} - {p.description}"})
                ins.append({"id": f"com:{p.device}", "name": f"{p.device} - {p.description}"})
        except: pass
        if HAS_USB:
            seen = set()
            for bname, be in get_backends():
                try:
                    for d in usb.core.find(find_all=True, backend=be):
                        key = (d.idVendor, d.idProduct)
                        if key in seen: continue
                        if key == (0x16C0, 0x05DC) or bname == "b0":
                            seen.add(key)
                            dev_id = f"udmx:{bname}:{d.idVendor}:{d.idProduct}"
                            outs.append({"id": dev_id, "name": f"uDMX USB [{d.idVendor:04X}:{d.idProduct:04X}]"})
                            if self.out_type == "none": self.set_output(dev_id, "opendmx")
                except: pass
        return {"outs": outs, "ins": ins}

    def set_output(self, dev_id, proto):
        if self.out_ser:
            try: self.out_ser.close()
            except: pass
            self.out_ser = None
        self.udmx_dev, self.out_type = None, "none"
        if not dev_id: return "No output"
        if dev_id.startswith("udmx:"):
            try:
                _, bname, vid, pid = dev_id.split(":")
                be = (usb.backend.libusb0.get_backend(find_library=find_libusb0) or usb.backend.libusb0.get_backend()) if bname == "b0" else libusb_package.get_libusb1_backend()
                dev = usb.core.find(idVendor=int(vid), idProduct=int(pid), backend=be)
                if not dev: return "uDMX not found"
                try: dev.set_configuration()
                except: pass
                self.udmx_dev, self.out_type, self.dirty = dev, "udmx", True
                return "uDMX Connected!"
            except Exception as e: return f"uDMX Error: {e}"
        elif dev_id.startswith("com:"):
            port = dev_id.split(":", 1)[1]
            try:
                self.out_ser = serial.Serial(port, baudrate=250000, bytesize=8, parity='N', stopbits=2, timeout=0.1)
                self.out_type, self.dirty = proto, True
                return f"Connected: {port}"
            except Exception as e: return f"COM Error: {e}"

    def set_input(self, dev_id): return "Input ready"
    def update_dmx(self, vals):
        for i, v in enumerate(vals[:512]): self.dmx[i] = max(0, min(255, int(v)))
        self.dirty = True
    def load_data(self):
        if os.path.exists(PROJ):
            try:
                with open(PROJ, "r") as f: d = json.load(f)
                if d.get("fixtures"): return d
            except: pass
        self.save_data(DEFAULT_DATA)
        return DEFAULT_DATA
    def save_data(self, data):
        with open(PROJ, "w") as f: json.dump(data, f)
    def _dmx_loop(self):
        last_send = 0
        while self.running:
            now = time.time()
            if self.dirty or (now - last_send) > 0.25:
                try:
                    if self.out_type == "udmx" and self.udmx_dev:
                        last_ch = next((i + 1 for i in range(511, 31, -1) if self.dmx[i] > 0), 32)
                        self.udmx_dev.ctrl_transfer(0x40, 2, last_ch, 0, bytes(self.dmx[:last_ch]), timeout=150)
                    elif self.out_type == "enttec_pro" and self.out_ser and self.out_ser.is_open:
                        self.out_ser.write(bytes([0x7E, 6, 1, 2, 0]) + bytes(self.dmx) + bytes([0xE7]))
                    elif self.out_type == "opendmx" and self.out_ser and self.out_ser.is_open:
                        self.out_ser.break_condition = True; time.sleep(0.001); self.out_ser.break_condition = False; time.sleep(0.0001)
                        self.out_ser.write(bytes([0] + self.dmx))
                    self.dirty, last_send = False, now
                except: pass
            time.sleep(0.015)

if __name__ == "__main__":
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    webview.create_window("VibeDMX Studio", os.path.join(base, "ui.html"), js_api=Api(), width=1180, height=740, background_color="#0f1117")
    webview.start()
