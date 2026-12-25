APP_VERSION = "v4.1.0"
import os, sys, io, ssl, json, time, ctypes, base64, hashlib, secrets, asyncio, itertools, threading, webbrowser, urllib.request, urllib.parse, webview, serial
import serial.tools.list_ports
from http.server import HTTPServer, BaseHTTPRequestHandler

ssl._create_default_https_context = ssl._create_unverified_context
try: ctypes.windll.winmm.timeBeginPeriod(1)
except: pass

try:
    import usb.core, usb.util, usb.backend.libusb0, libusb_package
    HAS_USB = True
except:
    HAS_USB = False

try:
    from PIL import Image
    HAS_PIL = True
except:
    HAS_PIL = False

try:
    import soundcard as sc
    import numpy as np
    HAS_AUDIO = True
except:
    HAS_AUDIO = False

try:
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager
    from winrt.windows.storage.streams import DataReader
    HAS_MEDIA = True
except:
    HAS_MEDIA = False

DATA_DIR = os.path.join(os.getenv("APPDATA") or os.getcwd(), "VibeDMX")
os.makedirs(DATA_DIR, exist_ok=True)
PROJ = os.path.join(DATA_DIR, "vibedmx_data.json")
TOK_FILE = os.path.join(DATA_DIR, "spotify_token.json")

p = chr(46)
CID = "eb8ebea8c87a411d85c811c0b9588315"
REDIR = f"http://127{p}0{p}0{p}1:8888/callback"
AUTH_URL = f"https://accounts{p}spotify{p}com/authorize"
TOKEN_URL = f"https://accounts{p}spotify{p}com/api/token"
PLAYER_URL = f"https://api{p}spotify{p}com/v1/me/player/currently-playing"

BASE_LIB = {
    "DimRGB": ("Dimmer", "Red", "Green", "Blue"),
    "DimRGBW": ("Dimmer", "Red", "Green", "Blue", "White"),
    "RGB6": ("Dimmer", "Red", "Green", "Blue", "Strobe", "Program"),
    "BeamZ_JB90R": ("Dimmer", "Red/Purple", "Green/Blue", "White/Orange", "Strobe", "Motor", "Program"),
    "MovingHead": ("Dimmer", "Pan", "Tilt", "Red", "Green", "Blue"),
    "Dimmer": ("Dimmer",),
    "RGB": ("Red", "Green", "Blue")
}

LIGHT_ROLES = {"Lime", "Indigo", "Dimmer", "Red", "Green", "Blue", "White", "Amber", "UV", "Red/Purple", "Green/Blue", "White/Orange"}

# Blijven staan bij BLACKOUT, anders zwaait een moving head naar zijn nulstand
HOLD_ROLES = {"Pan", "Tilt", "Pan Fine", "Tilt Fine", "Speed", "Gobo", "Color", "Zoom", "Focus", "Iris", "Prism"}

DEFAULT_DATA = {
    "fixtures": (
        {"name": "BeamZ JB90R Star Ball", "type": "BeamZ_JB90R", "start": 1},
        {"name": "RGB Par (6ch)", "type": "RGB6", "start": 8}
    ),
    "scenes": {
        "Party Mix": list((255, 255, 0, 120, 0, 180, 0, 255, 0, 100, 255, 0, 0)) + list(bytearray(499)),
        "Chill Blue": list((255, 0, 255, 0, 0, 60, 0, 255, 0, 50, 255, 0, 0)) + list(bytearray(499)),
        "All Off": list(bytearray(512))
    }
}

def extract_palette(img_bytes):
    default_pal = list(((255, 20, 80), (0, 200, 255), (160, 0, 255)))
    if not HAS_PIL or not img_bytes: return default_pal
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB").resize((32, 32))
    scored = list()
    for count, (r, g, b) in img.getcolors(1024):
        mx, mn = max(r, g, b), min(r, g, b)
        if mx > 40:
            score = count * ((mx - mn) * 2.5 + mx * 0.2)
            scale = 255.0 / mx
            scored.append((score, (min(255, int(r * scale)), min(255, int(g * scale)), min(255, int(b * scale)))))
    scored.sort(key=lambda x: x.__getitem__(0), reverse=True)
    pal = list()
    for _, col in scored:
        if all(sum(abs(a - b) for a, b in zip(col, existing)) > 140 for existing in pal):
            pal.append(col)
        if len(pal) == 3: break
    while len(pal) < 3:
        pal.append(default_pal.__getitem__(len(pal)))
    return pal

def post_token(data_dict):
    body = urllib.parse.urlencode(data_dict).encode("utf-8")
    req = urllib.request.Request(TOKEN_URL, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    res = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))
    res.__setitem__("expires_at", time.time() + res.get("expires_in", 3600) - 60)
    with open(TOK_FILE, "w") as f: json.dump(res, f)
    return res
def find_libusb0(name=None):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    for folder in (base, DATA_DIR, r"C:\Windows\System32", r"C:\Windows\SysWOW64"):
        path = os.path.join(folder, "libusb0.dll")
        if os.path.exists(path): return path
    return None

def get_backends():
    res = list()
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
        self.dmx, self.master, self.bo = list(bytearray(512)), 1.0, False
        self.out_ser, self.udmx_dev, self.out_type, self.running = None, None, "none", True
        self.active_id, self.want_id, self.want_proto = "", "", "opendmx"
        self.usb_status = "Scanning..."
        self.usb_lock = threading.Lock()
        self._file_lock = threading.Lock()
        self._dmx_lock, self._last_seq, self._save_seq = threading.Lock(), 0, 0
        self.data = self._read_disk_data()
        self.tok = json.load(open(TOK_FILE)) if os.path.exists(TOK_FILE) else None
        self.beat_sync = False
        self.track_title = "Spotify Linked! Play a song..." if self.tok else "Click Connect Spotify or play music..."
        self.palette = list(((255, 0, 100), (0, 200, 255), (150, 0, 255)))
        self.cur_rgb = list((0, 200, 255))
        self.beat_level, self._col_idx, self._last_song, self._srv = 0.0, 0, "", None
        threading.Thread(target=self._dmx_loop, daemon=True).start()
        threading.Thread(target=self._spotify_and_media_loop, daemon=True).start()
        threading.Thread(target=self._beat_loop, daemon=True).start()

    def _set_ch(self, ch, val):
        if 0 <= ch < 512: self.dmx.__setitem__(ch, max(0, min(255, int(val))))

    def _read_disk_data(self):
        if os.path.exists(PROJ):
            try:
                with open(PROJ, "r") as f: d = json.load(f)
                if isinstance(d, dict) and isinstance(d.get("fixtures"), list):
                    for fx in d.get("fixtures", ()):
                        if fx.get("type") == "RGBDim": fx.__setitem__("type", "DimRGB")
                    return d
            except: pass
            # Onleesbaar bestand nooit overschrijven: eerst apart bewaren
            try: os.replace(PROJ, PROJ + time.strftime(".kapot_%Y%m%d_%H%M%S"))
            except: return DEFAULT_DATA
        self._write_disk_data(DEFAULT_DATA)
        return DEFAULT_DATA

    def _write_disk_data(self, data):
        # Eerst volledig naar een tijdelijk bestand, dan pas omwisselen
        with self._file_lock:
            tmp = PROJ + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self.data if data is None else data, f)
                f.flush()
                os.fsync(f.fileno())
            # Een virusscanner kan het bestand heel even vasthouden: dan opnieuw proberen
            for wait in (0.05, 0.1, 0.2, 0.4, 0.8, 0):
                try:
                    os.replace(tmp, PROJ)
                    return
                except OSError:
                    if not wait: raise
                    time.sleep(wait)

    def _get_full_lib(self):
        lib = {k: list(v) for k, v in BASE_LIB.items()}
        lib.update(self.data.get("custom_lib", {}))
        return lib

    def set_master(self, pct, blackout):
        self.master = max(0.0, min(1.0, float(pct) / 100.0))
        self.bo = bool(blackout)

    def update_dmx(self, vals, seq=0):
        # Elke aanroep heeft een eigen thread: een ouder beeld mag een nieuwer nooit overschrijven
        with self._dmx_lock:
            if seq and self._last_seq - 60000 < seq < self._last_seq: return
            if seq: self._last_seq = seq
            for i, v in enumerate(itertools.islice(vals, 512)): self._set_ch(i, v)

    def load_data(self):
        self.data = self._read_disk_data()
        return self.data

    def save_data(self, data, seq=0):
        with self._dmx_lock:
            if seq and self._save_seq - 60000 < seq < self._save_seq: return
            self._save_seq = seq or self._save_seq
            self.data = data
        self._write_disk_data(None)

    def spotify_connect(self):
        verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        params = urllib.parse.urlencode({"client_id": CID, "response_type": "code", "redirect_uri": REDIR, "code_challenge_method": "S256", "code_challenge": challenge, "scope": "user-read-playback-state user-read-currently-playing"})
        url = f"{AUTH_URL}?{params}"
        api_ref = self
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                code = next(iter(q.get("code", ())), "")
                if code:
                    try:
                        api_ref.tok = post_token({"client_id": CID, "grant_type": "authorization_code", "code": code, "redirect_uri": REDIR, "code_verifier": verifier})
                        api_ref.beat_sync = True
                        api_ref.track_title = "Spotify Connected!"
                        msg = b"<h1>Spotify Connected! You can close this tab.</h1>"
                    except Exception as e:
                        api_ref.track_title = f"Spotify err: {e}"
                        msg = f"<h1>Error: {e}</h1>".encode()
                else: msg = b"<h1>Login cancelled</h1>"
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
            except Exception as e: self.track_title = f"Port 8888 err: {e}"
        threading.Thread(target=serve, daemon=True).start()
        try: webbrowser.open(url)
        except: os.startfile(url)
        self.track_title = "Approve Spotify login in browser..."
        return self.track_title

    def toggle_beat_sync(self):
        self.beat_sync = not self.beat_sync
        return self.beat_sync

    def get_sync_state(self):
        return {"track": self.track_title, "sync": self.beat_sync, "rgb": self.cur_rgb, "beat": round(self.beat_level, 2), "dmx": list(self.dmx), "usb": self.usb_status, "active_id": self.active_id}

    def _apply_beat_frame(self, r, g, b, dim_val, is_hit):
        lib = self._get_full_lib()
        for f in self.data.get("fixtures", ()):
            chs = list(lib.get(f.get("type"), ()))
            s = int(f.get("start", 1)) - 1
            if f.get("type") == "BeamZ_JB90R":
                self._set_ch(s, dim_val)
                self._set_ch(s + 1, r if r > 80 else 0)
                self._set_ch(s + 2, g if g > 80 else 0)
                self._set_ch(s + 3, b if b > 80 else 0)
                self._set_ch(s + 5, 220 if is_hit else 90)
            else:
                for role, val in (("Dimmer", dim_val), ("Red", r), ("Green", g), ("Blue", b), ("White", 0), ("Strobe", 0), ("Program", 0)):
                    for i, c in enumerate(chs):
                        if c == role: self._set_ch(s + i, val)

    def _spotify_and_media_loop(self):
        from operator import itemgetter
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        while self.running:
            got_sp = False
            if self.tok:
                try:
                    if time.time() > self.tok.get("expires_at", 0) and self.tok.get("refresh_token"):
                        self.tok = post_token({"client_id": CID, "grant_type": "refresh_token", "refresh_token": self.tok.get("refresh_token")})
                    req = urllib.request.Request(PLAYER_URL, headers={"Authorization": "Bearer " + self.tok.get("access_token", "")})
                    resp = urllib.request.urlopen(req, timeout=5)
                    if resp.status == 204:
                        self.track_title = "⏸ Nothing playing on Spotify"; got_sp = True
                    else:
                        cur = json.loads(resp.read().decode("utf-8"))
                        item = cur.get("item") if cur else None
                        if item:
                            got_sp = True
                            artist = next(iter(item.get("artists", ())), {}).get("name", "")
                            song = f"{artist} - {item.get('name', '')}".strip(" -")
                            hint = "" if self.beat_sync else " (Klik Music Beat Sync: ON!)"
                            self.track_title = ("🎵 " if cur.get("is_playing") else "⏸ ") + song + hint
                            img_url = next(iter(item.get("album", {}).get("images", ())), {}).get("url", "")
                            if song != self._last_song and img_url:
                                self._last_song = song
                                raw = urllib.request.urlopen(img_url, timeout=5).read()
                                self.palette = extract_palette(raw)
                                self.cur_rgb = list(itemgetter(0)(self.palette))
                                if self.beat_sync:
                                    r, g, b = self.cur_rgb
                                    self._apply_beat_frame(r, g, b, 255, True)
                except: pass
            if not got_sp and HAS_MEDIA:
                try:
                    async def poll():
                        mgr = await MediaManager.request_async()
                        sess = mgr.get_current_session()
                        if not sess: return
                        info = await sess.try_get_media_properties_async()
                        pb = sess.get_playback_info()
                        playing = (pb.playback_status == 4) if pb else True
                        song = f"{info.artist} - {info.title}".strip(" -")
                        if not song: return
                        hint = "" if self.beat_sync else " (Klik Music Beat Sync: ON!)"
                        self.track_title = ("🎵 " if playing else "⏸ ") + song + hint
                        if song != self._last_song and info.thumbnail:
                            self._last_song = song
                            stream = await info.thumbnail.open_read_async()
                            reader = DataReader(stream)
                            await reader.load_async(stream.size)
                            buf = bytearray(stream.size)
                            reader.read_bytes(buf)
                            self.palette = extract_palette(bytes(buf))
                            self.cur_rgb = list(itemgetter(0)(self.palette))
                            if self.beat_sync:
                                r, g, b = self.cur_rgb
                                self._apply_beat_frame(r, g, b, 255, True)
                    loop.run_until_complete(poll())
                except: pass
            time.sleep(1.5)

    def _beat_loop(self):
        import math
        from operator import itemgetter
        if HAS_AUDIO:
            orig_fs = np.fromstring
            def safe_fs(s, dtype=float, count=-1, sep=""):
                if sep == "": return np.frombuffer(s, dtype=dtype, count=count)
                return orig_fs(s, dtype=dtype, count=count, sep=sep)
            np.fromstring = safe_fs
        avg, hit = 0.002, 0.0
        while self.running:
            if not self.beat_sync:
                self.beat_level = 0.0; time.sleep(0.1); continue
            used_audio = False
            if HAS_AUDIO:
                try:
                    spk = sc.default_speaker()
                    mic = sc.get_microphone(id=str(spk.id), include_loopback=True)
                    with mic.recorder(samplerate=44100, channels=1, blocksize=1024) as rec:
                        while self.running and self.beat_sync:
                            data = rec.record(numframes=1024).flatten()
                            rms = float(np.sqrt(np.mean(np.square(data))))
                            now = time.time()
                            if rms > 0.0004:
                                used_audio = True
                                fft = np.abs(np.fft.rfft(data))
                                bass = float(np.mean(fft.take(range(1, 14))))
                                avg = avg * 0.88 + bass * 0.12
                                ratio = bass / max(avg, 1e-6)
                                is_hit = ratio > 1.32 and (now - hit) > 0.20 and bass > 0.0012
                                if is_hit:
                                    hit = now
                                    self._col_idx = (self._col_idx + 1) % len(self.palette)
                                    self.cur_rgb = list(itemgetter(self._col_idx)(self.palette))
                                dim = min(255, max(55, int(min(1.0, (ratio - 0.45) * 0.9) * 255)))
                                self.beat_level = dim / 255.0
                                r, g, b = self.cur_rgb
                                self._apply_beat_frame(r, g, b, dim, is_hit)
                            else:
                                is_hit = (now - hit) > 0.48
                                if is_hit:
                                    hit = now
                                    self._col_idx = (self._col_idx + 1) % len(self.palette)
                                    self.cur_rgb = list(itemgetter(self._col_idx)(self.palette))
                                pulse = 0.5 + 0.5 * math.sin(now * 6.5)
                                dim = int(85 + pulse * 170)
                                self.beat_level = dim / 255.0
                                r, g, b = self.cur_rgb
                                self._apply_beat_frame(r, g, b, dim, is_hit)
                except: pass
            if not used_audio and self.beat_sync:
                now = time.time()
                is_hit = (now - hit) > 0.48
                if is_hit:
                    hit = now
                    self._col_idx = (self._col_idx + 1) % len(self.palette)
                    self.cur_rgb = list(itemgetter(self._col_idx)(self.palette))
                pulse = 0.5 + 0.5 * math.sin(now * 6.5)
                dim = int(85 + pulse * 170)
                self.beat_level = dim / 255.0
                r, g, b = self.cur_rgb
                self._apply_beat_frame(r, g, b, dim, is_hit)
                time.sleep(0.05)

    def scan_all(self):
        outs, ins = list(), list()
        try:
            for port in serial.tools.list_ports.comports():
                outs.append({"id": f"com:{port.device}", "name": f"{port.device} - {port.description}"})
                ins.append({"id": f"com:{port.device}", "name": f"{port.device} - {port.description}"})
        except: pass
        if self.active_id.startswith("udmx:"):
            outs.append({"id": self.active_id, "name": "uDMX USB (Connected)"})
        elif HAS_USB:
            with self.usb_lock:
                seen = set()
                for bname, be in get_backends():
                    try:
                        for d in usb.core.find(find_all=True, backend=be):
                            key = (d.idVendor, d.idProduct)
                            if key in seen: continue
                            if key == (0x16C0, 0x05DC) or bname == "b0":
                                seen.add(key)
                                dev_id = f"udmx:{bname}:{d.idVendor}:{d.idProduct}"
                                outs.append({"id": dev_id, "name": f"uDMX USB ({d.idVendor:04X}:{d.idProduct:04X})"})
                                if not self.want_id: self.want_id = dev_id
                    except: pass
        return {"outs": outs, "ins": ins, "active": self.active_id, "status": self.usb_status}

    def _close_handles(self):
        if self.out_ser:
            try: self.out_ser.close()
            except: pass
        self.out_ser = None
        if self.udmx_dev:
            try: usb.util.dispose_resources(self.udmx_dev)
            except: pass
        self.udmx_dev = None; self.out_type = "none"

    def _open_device(self, dev_id, proto):
        self._close_handles()
        if not dev_id:
            self.active_id, self.usb_status = "", "No output"; return
        if dev_id.startswith("udmx:"):
            try:
                _, bname, vid, pid = dev_id.split(":")
                be = (usb.backend.libusb0.get_backend(find_library=find_libusb0) or usb.backend.libusb0.get_backend()) if bname == "b0" else libusb_package.get_libusb1_backend()
                dev = usb.core.find(idVendor=int(vid), idProduct=int(pid), backend=be)
                if not dev: self.usb_status = "uDMX disconnected (waiting...)"; return
                try: dev.set_configuration()
                except: pass
                self.udmx_dev, self.out_type, self.active_id = dev, "udmx", dev_id
                self.usb_status = "uDMX Locked & Stable"
            except Exception as e: self.usb_status = f"USB Err: {e}"
        elif dev_id.startswith("com:"):
            _, _, port = dev_id.partition(":")
            try:
                self.out_ser = serial.Serial(port, baudrate=250000, bytesize=8, parity='N', stopbits=2, timeout=0.1)
                self.out_type, self.active_id = proto, dev_id
                self.usb_status = f"Connected: {port}"
            except Exception as e: self.usb_status = f"COM Err: {e}"

    def set_output(self, dev_id, proto):
        self.want_id, self.want_proto = dev_id or "", proto or "opendmx"
        with self.usb_lock: self._open_device(self.want_id, self.want_proto)
        return self.usb_status

    def set_input(self, dev_id): return "Input ready"

    def _build_frame(self):
        lib = self._get_full_lib()
        scale_map = list((True,) * 512)
        hold = set()
        for f in self.data.get("fixtures", ()):
            chs = list(lib.get(f.get("type"), ()))
            s = int(f.get("start", 1)) - 1
            for o, role in enumerate(chs):
                if s + o < 512 and role not in LIGHT_ROLES: scale_map.__setitem__(s + o, False)
                if role in HOLD_ROLES: hold.add(s + o)
        mult = 0.0 if self.bo else self.master
        out = list(int(round(v * mult)) if scale_map.__getitem__(i) else (0 if self.bo and i not in hold else v) for i, v in enumerate(self.dmx))
        # Vertaal naar de waarden die deze lamp echt gebruikt (dimmerbereik, open/strobe)
        info = self.data.get("lib_info") or {}
        for f in self.data.get("fixtures", ()):
            x = info.get(f.get("type"))
            if not x: continue
            s = int(f.get("start", 1)) - 1
            for k, (lo, hi) in (x.get("m") or {}).items():
                c = s + int(k)
                if c < 512: out[c] = 0 if out[c] == 0 else int(round(lo + (hi - lo) * out[c] / 255.0))
            for k, (op, lo, hi) in (x.get("s") or {}).items():
                c = s + int(k)
                if c < 512: out[c] = op if self.dmx[c] == 0 or self.bo else int(round(lo + (hi - lo) * (self.dmx[c] - 1) / 254.0))
        return out

    def _dmx_loop(self):
        fails = 0
        while self.running:
            with self.usb_lock:
                if self.want_id and self.out_type == "none": self._open_device(self.want_id, self.want_proto)
                if self.out_type != "none":
                    frame = self._build_frame()
                    try:
                        if self.out_type == "udmx" and self.udmx_dev:
                            last_ch = next((i + 1 for i in range(511, 31, -1) if frame.__getitem__(i) > 0), 32)
                            self.udmx_dev.ctrl_transfer(0x40, 2, last_ch, 0, bytes(itertools.islice(frame, last_ch)), timeout=300)
                            fails = 0
                        elif self.out_type == "enttec_pro" and self.out_ser and self.out_ser.is_open:
                            self.out_ser.write(bytes((0x7E, 6, 1, 2, 0)) + bytes(frame) + b"\xE7")
                            fails = 0
                        elif self.out_type == "opendmx" and self.out_ser and self.out_ser.is_open:
                            self.out_ser.break_condition = True; time.sleep(0.001); self.out_ser.break_condition = False; time.sleep(0.0001)
                            self.out_ser.write(b"\x00" + bytes(frame))
                            fails = 0
                    except:
                        fails += 1
                        if fails >= 4:
                            self._close_handles()
                            self.usb_status = "USB interrupted - auto-reconnecting..."
                            fails = 0
            time.sleep(0.05)


    def check_update(self):
        import urllib.request, re
        try:
            url = "https://raw.githubusercontent.com/luka577/VibeDMX/main/app.py?t=" + str(int(time.time()))
            req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
            txt = urllib.request.urlopen(req, timeout=3).read().decode("utf-8", errors="ignore")
            m = re.search(r'APP_VERSION\s*=\s*["\']([^"\']+)["\']', txt)
            remote_v = m.group(1).strip() if m else ""
            if remote_v and remote_v != APP_VERSION:
                return {"update": True, "current": APP_VERSION, "latest": remote_v}
        except:
            pass
        return {"update": False, "current": APP_VERSION, "latest": APP_VERSION}

    def perform_update(self):
        import urllib.request, subprocess
        try:
            if getattr(sys, "frozen", False):
                exe_path = sys.executable
                folder = os.path.dirname(exe_path)
                new_exe = os.path.join(folder, "VibeDMX_update.exe")
                dl_url = "https://github.com/luka577/VibeDMX/raw/main/VibeDMX.exe"
                urllib.request.urlretrieve(dl_url, new_exe)
                bat_path = os.path.join(folder, "do_update.bat")
                bat_code = (
                    "@echo off\n"
                    "timeout /t 2 /nobreak >nul\n"
                    f'move /y "{new_exe}" "{exe_path}" >nul\n'
                    f'start "" "{exe_path}"\n'
                    'del "%~f0"\n'
                )
                with open(bat_path, "w") as bf:
                    bf.write(bat_code)
                subprocess.Popen(["cmd", "/c", bat_path], creationflags=0x08000000)
                threading.Timer(0.4, lambda: os._exit(0)).start()
                return "Updating..."
            else:
                subprocess.run(["git", "pull", "origin", "main"], check=True)
                threading.Timer(0.4, lambda: os.execv(sys.executable, [sys.executable] + sys.argv)).start()
                return "Updated via Git! Restarting..."
        except Exception as e:
            return f"Update mislukt: {e}"

def _close_splash():
    try:
        import pyi_splash
        pyi_splash.close()
    except:
        pass

if __name__ == "__main__":
    b=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
    webview.create_window("VibeDMX Studio",os.path.join(b,"ui.html"),js_api=Api(),width=1180,height=740,background_color="#0f1117")
    webview.start()
