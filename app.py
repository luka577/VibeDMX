import os, sys, io, json, time, ctypes, asyncio, threading, webview, serial
import serial.tools.list_ports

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

BASE_LIB = {
    "DimRGB": ("Dimmer", "Red", "Green", "Blue"),
    "DimRGBW": ("Dimmer", "Red", "Green", "Blue", "White"),
    "RGB6": ("Dimmer", "Red", "Green", "Blue", "Strobe", "Program"),
    "BeamZ_JB90R": ("Dimmer", "Red/Purple", "Green/Blue", "White/Orange", "Strobe", "Motor", "Program"),
    "MovingHead": ("Dimmer", "Pan", "Tilt", "Red", "Green", "Blue"),
    "Dimmer": ("Dimmer",),
    "RGB": ("Red", "Green", "Blue")
}

LIGHT_ROLES = {"Dimmer", "Red", "Green", "Blue", "White", "Amber", "UV", "Red/Purple", "Green/Blue", "White/Orange"}

DEFAULT_DATA = {
    "fixtures": [
        {"name": "BeamZ JB90R Star Ball", "type": "BeamZ_JB90R", "start": 1},
        {"name": "RGB Par (6ch)", "type": "RGB6", "start": 8}
    ],
    "scenes": {
        "Party Mix": [255, 255, 0, 120, 0, 180, 0, 255, 0, 100, 255, 0, 0] + [0]*499,
        "Chill Blue": [255, 0, 255, 0, 0, 60, 0, 255, 0, 50, 255, 0, 0] + [0]*499,
        "All Off": [0]*512
    }
}

def extract_palette(img_bytes):
    if not HAS_PIL or not img_bytes:
        return [(255, 0, 100), (0, 180, 255), (140, 0, 255)]
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB").resize((32, 32))
    scored = []
    for count, (r, g, b) in img.getcolors(1024):
        mx, mn = max(r, g, b), min(r, g, b)
        if mx > 40:
            score = count * ((mx - mn) * 2.5 + mx * 0.2)
            scale = 255.0 / mx
            scored.append((score, (min(255, int(r * scale)), min(255, int(g * scale)), min(255, int(b * scale)))))
    scored.sort(key=lambda x: x[0], reverse=True)
    pal = []
    for _, col in scored:
        if all(sum(abs(col[i] - p[i]) for i in range(3)) > 140 for p in pal):
            pal.append(col)
        if len(pal) == 3:
            break
    while len(pal) < 3:
        pal.append([(255, 20, 80), (0, 200, 255), (160, 0, 255)][len(pal)])
    return pal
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
        self.data = self._read_disk_data()

        self.beat_sync = False
        self.track_title = "Play Spotify or any music..."
        self.palette = [(255, 0, 100), (0, 200, 255), (150, 0, 255)]
        self.cur_rgb = [0, 200, 255]
        self.beat_level = 0.0
        self._col_idx = 0
        self._last_song = ""

        threading.Thread(target=self._dmx_loop, daemon=True).start()
        threading.Thread(target=self._media_loop, daemon=True).start()
        threading.Thread(target=self._beat_loop, daemon=True).start()

    def _read_disk_data(self):
        if os.path.exists(PROJ):
            try:
                with open(PROJ, "r") as f: d = json.load(f)
                if d.get("fixtures"):
                    for fx in d["fixtures"]:
                        if fx.get("type") in ("RGBDim", "RGB"):
                            fx["type"] = "DimRGB"
                    return d
            except: pass
        with open(PROJ, "w") as f: json.dump(DEFAULT_DATA, f)
        return DEFAULT_DATA

    def _get_full_lib(self):
        lib = {k: list(v) for k, v in BASE_LIB.items()}
        lib.update(self.data.get("custom_lib", {}))
        return lib

    def set_master(self, pct, blackout):
        self.master = max(0.0, min(1.0, float(pct) / 100.0))
        self.bo = bool(blackout)

    def update_dmx(self, vals):
        for i, v in enumerate(vals[:512]): self.dmx[i] = max(0, min(255, int(v)))

    def load_data(self):
        self.data = self._read_disk_data()
        return self.data

    def save_data(self, data):
        self.data = data
        with open(PROJ, "w") as f: json.dump(data, f)

    def toggle_beat_sync(self):
        self.beat_sync = not self.beat_sync
        return self.beat_sync

    def get_sync_state(self):
        return {
            "track": self.track_title,
            "sync": self.beat_sync,
            "rgb": self.cur_rgb,
            "beat": round(self.beat_level, 2),
            "dmx": self.dmx[:512],
            "usb": self.usb_status,
            "active_id": self.active_id
        }

    def _apply_beat_frame(self, r, g, b, dim_val, is_hit):
        lib = self._get_full_lib()
        for f in self.data.get("fixtures", list()):
            chs = list(lib.get(f.get("type"), list()))
            s = int(f.get("start", 1)) - 1
            if f.get("type") == "BeamZ_JB90R" and s + 5 < 512:
                self.dmx[s] = dim_val
                self.dmx[s+1] = r if r > 80 else 0
                self.dmx[s+2] = g if g > 80 else 0
                self.dmx[s+3] = b if b > 80 else 0
                self.dmx[s+5] = 220 if is_hit else 90
            else:
                for role, val in (("Dimmer", dim_val), ("Red", r), ("Green", g), ("Blue", b), ("White", 0), ("Strobe", 0), ("Program", 0)):
                    if role in chs and (s + chs.index(role)) < 512:
                        self.dmx[s + chs.index(role)] = val

    def _media_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        while self.running:
            if HAS_MEDIA:
                try:
                    async def poll():
                        mgr = await MediaManager.request_async()
                        sess = mgr.get_current_session()
                        if not sess:
                            self.track_title = "Play Spotify or any music..."
                            return
                        info = await sess.try_get_media_properties_async()
                        pb = sess.get_playback_info()
                        playing = (pb.playback_status == 4) if pb else True
                        song = f"{info.artist} - {info.title}".strip(" -")
                        if not song: return
                        self.track_title = ("🎵 " if playing else "⏸ ") + song
                        if song != self._last_song and info.thumbnail:
                            self._last_song = song
                            stream = await info.thumbnail.open_read_async()
                            reader = DataReader(stream)
                            await reader.load_async(stream.size)
                            buf = bytearray(stream.size)
                            reader.read_bytes(buf)
                            self.palette = extract_palette(bytes(buf))
                            self.cur_rgb = list(self.palette[0])
                    loop.run_until_complete(poll())
                except: pass
            time.sleep(1.5)

    def _beat_loop(self):
        avg_energy = 0.01
        last_hit = 0.0
        while self.running:
            if not self.beat_sync or not HAS_AUDIO:
                self.beat_level = 0.0
                time.sleep(0.1)
                continue
            try:
                spk = sc.default_speaker()
                mic = sc.get_microphone(id=str(spk.id), include_loopback=True)
                with mic.recorder(samplerate=44100, channels=1, blocksize=1024) as rec:
                    while self.running and self.beat_sync:
                        data = rec.record(numframes=1024).flatten()
                        fft = np.abs(np.fft.rfft(data))
                        bass = float(np.mean(fft[1:12]))
                        avg_energy = avg_energy * 0.90 + bass * 0.10
                        ratio = bass / max(avg_energy, 1e-5)
                        now = time.time()
                        is_hit = ratio > 1.45 and (now - last_hit) > 0.22 and bass > 0.05
                        if is_hit:
                            last_hit = now
                            self._col_idx = (self._col_idx + 1) % len(self.palette)
                            self.cur_rgb = list(self.palette[self._col_idx])
                        dim = min(255, max(45, int(min(1.0, ratio * 0.65) * 255))) if bass > 0.01 else 30
                        self.beat_level = dim / 255.0
                        self._apply_beat_frame(self.cur_rgb[0], self.cur_rgb[1], self.cur_rgb[2], dim, is_hit)
            except Exception:
                time.sleep(0.5)

    def scan_all(self):
        outs, ins = list(), list()
        try:
            for port in serial.tools.list_ports.comports():
                outs.append({"id": f"com:{port.device}", "name": f"{port.device} - {port.description}"})
                ins.append({"id": f"com:{port.device}", "name": f"{port.device} - {port.description}"})
        except: pass
        if self.active_id.startswith("udmx:"):
            outs.append({"id": self.active_id, "name": "uDMX USB [Connected]"})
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
                                outs.append({"id": dev_id, "name": f"uDMX USB [{d.idVendor:04X}:{d.idProduct:04X}]"})
                                if not self.want_id:
                                    self.want_id = dev_id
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
            self.udmx_dev = None
        self.out_type = "none"

    def _open_device(self, dev_id, proto):
        self._close_handles()
        if not dev_id:
            self.active_id = ""
            self.usb_status = "No output"
            return
        if dev_id.startswith("udmx:"):
            try:
                _, bname, vid, pid = dev_id.split(":")
                be = (usb.backend.libusb0.get_backend(find_library=find_libusb0) or usb.backend.libusb0.get_backend()) if bname == "b0" else libusb_package.get_libusb1_backend()
                dev = usb.core.find(idVendor=int(vid), idProduct=int(pid), backend=be)
                if not dev:
                    self.usb_status = "uDMX disconnected (waiting...)"
                    return
                try: dev.set_configuration()
                except: pass
                self.udmx_dev, self.out_type, self.active_id = dev, "udmx", dev_id
                self.usb_status = "uDMX Locked & Stable"
            except Exception as e:
                self.usb_status = f"USB Err: {e}"
        elif dev_id.startswith("com:"):
            port = dev_id.split(":", 1)[1]
            try:
                self.out_ser = serial.Serial(port, baudrate=250000, bytesize=8, parity="N", stopbits=2, timeout=0.1)
                self.out_type, self.active_id = proto, dev_id
                self.usb_status = f"Connected: {port}"
            except Exception as e:
                self.usb_status = f"COM Err: {e}"

    def set_input(self, dev_id): return "Input ready"

    def _build_frame(self):
        lib = self._get_full_lib()
        scale_map = [True] * 512
        for f in self.data.get("fixtures", list()):
            chs = list(lib.get(f.get("type"), list()))
            s = int(f.get("start", 1)) - 1
            for o, role in enumerate(chs):
                if s + o < 512 and role not in LIGHT_ROLES:
                    scale_map[s + o] = False
        mult = 0.0 if self.bo else self.master
        return [int(round(v * mult)) if scale_map[i] else (0 if self.bo else v) for i, v in enumerate(self.dmx)]

    def _dmx_loop(self):
        fails = 0
        while self.running:
            with self.usb_lock:
                if self.want_id and self.out_type == "none":
                    self._open_device(self.want_id, self.want_proto)
                if self.out_type != "none":
                    frame = self._build_frame()
                    try:
                        if self.out_type == "udmx" and self.udmx_dev:
                            last_ch = next((i + 1 for i in range(511, 31, -1) if frame[i] > 0), 32)
                            self.udmx_dev.ctrl_transfer(0x40, 2, last_ch, 0, bytes(frame[:last_ch]), timeout=300)
                            fails = 0
                        elif self.out_type == "enttec_pro" and self.out_ser and self.out_ser.is_open:
                            self.out_ser.write(bytes((0x7E, 6, 1, 2, 0)) + bytes(frame) + b"\xE7")
                            fails = 0
                        elif self.out_type == "opendmx" and self.out_ser and self.out_ser.is_open:
                            self.out_ser.break_condition = True; time.sleep(0.001); self.out_ser.break_condition = False; time.sleep(0.0001)
                            self.out_ser.write(b"\x00" + bytes(frame))
                            fails = 0
                    except Exception:
                        fails += 1
                        if fails >= 4:
                            self._close_handles()
                            self.usb_status = "USB interrupted - auto-reconnecting..."
                            fails = 0
            time.sleep(0.05)

if __name__ == "__main__":
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    webview.create_window("VibeDMX Studio", os.path.join(base, "ui.html"), js_api=Api(), width=1180, height=740, background_color="#0f1117")
    webview.start()
