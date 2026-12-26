APP_VERSION = "v4.15.0"
import array, os, re, sys, io, json, subprocess, time, ctypes, base64, hashlib, secrets, zlib, asyncio, itertools, threading, webbrowser, urllib.request, urllib.error, urllib.parse, webview, serial
import serial.tools.list_ports
from http.server import HTTPServer, BaseHTTPRequestHandler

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

UPD_FILE = os.path.join(DATA_DIR, "update.json")
UPD_API = "https://api.github.com/repos/luka577/VibeDMX/commits/main"
UPD_RAW = "https://raw.githubusercontent.com/luka577/VibeDMX"

def version_key(v): return tuple(int(x) for x in (re.findall(r"\d+", v) + ["0"] * 3)[:3])

LOG_FILE = os.path.join(DATA_DIR, "vibedmx.log")
_log_seen, _log_lock = {}, threading.Lock()

def log(msg):
    """Kort logboek voor storingen; dezelfde melding hooguit eens per 30 seconden."""
    now = time.time()
    with _log_lock:
        if now - _log_seen.get(msg, 0) < 30: return
        _log_seen[msg] = now
        try:
            if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 200000: os.replace(LOG_FILE, LOG_FILE + ".1")
            with open(LOG_FILE, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
        except Exception: pass

UDMX_IDS = {(0x16C0, 0x05DC), (0x03EB, 0x8888)}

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

# Bekende basiscertificaten (uit certifi / Mozilla, MPL 2.0). Windows haalt die zelf pas op als het ze
# nodig heeft; Python merkt dat niet, en dan mislukt een veilige verbinding op een verse pc.
ROOT_CERTS = """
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
"""

def secure_context():
    """Volledige certificaatcontrole, met de certificaten van Windows en die hierboven samen."""
    import ssl, zlib
    try: ctx = ssl.create_default_context()
    except Exception: ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    raw, i = zlib.decompress(base64.b64decode(ROOT_CERTS)), 0
    while i < len(raw):
        n = int.from_bytes(raw[i:i + 2], "big")
        try: ctx.load_verify_locations(cadata=raw[i + 2:i + 2 + n])
        except ssl.SSLError: pass
        i += 2 + n
    return ctx

try: urllib.request.install_opener(urllib.request.build_opener(urllib.request.HTTPSHandler(context=secure_context())))
except Exception as e: print("TLS setup:", e)

def net_error(e):
    """Een netwerkfout in gewone taal."""
    t = str(getattr(e, "reason", e))
    if "expired" in t or "not yet valid" in t: return "Check the date and time of your PC, then try again"
    if "CERTIFICATE" in t: return "No secure connection. A virus scanner or Wi-Fi network may be blocking it"
    if isinstance(e, urllib.error.HTTPError): return f"Spotify said no (error {e.code}). Try connecting again"
    if isinstance(e, (urllib.error.URLError, OSError)): return "No internet connection"
    return t[:80]

def extract_palette(img_bytes, song=""):
    default_pal = song_palette(song or "VibeDMX")
    if not HAS_PIL or not img_bytes: return default_pal
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB").resize((32, 32))
    scored, total = list(), 0
    for count, (r, g, b) in img.getcolors(1024):
        mx, mn = max(r, g, b), min(r, g, b)
        total += count
        if mx > 45 and (mx - mn) > mx * 0.28:
            # Lampen maken van pastel al snel wit: kleur wat voller maken
            k = 255.0 / max(1, mx - mn * 0.75)
            scored.append((count * ((mx - mn) * 2.5 + mx * 0.2), tuple(min(255, max(0, int((v - mn * 0.75) * k))) for v in (r, g, b))))
    scored.sort(key=lambda x: x[0], reverse=True)
    pal = list()
    for need in (170, 110):
        for _, col in scored:
            if len(pal) < 5 and all(sum(abs(p - q) for p, q in zip(col, e)) > need for e in pal): pal.append(col)
    # Weinig kleur op de hoes: vul aan met kleuren die bij het liedje horen
    for col in default_pal:
        if len(pal) < 3 or (len(pal) < 4 and not scored): pal.append(tuple(col))
    return pal

def post_token(data_dict):
    body = urllib.parse.urlencode(data_dict).encode("utf-8")
    req = urllib.request.Request(TOKEN_URL, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    res = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))
    # Spotify stuurt niet altijd een nieuwe refresh_token mee: dan blijft de oude geldig
    if not res.get("refresh_token") and data_dict.get("refresh_token"): res["refresh_token"] = data_dict["refresh_token"]
    res["expires_at"] = time.time() + res.get("expires_in", 3600) - 60
    with open(TOK_FILE, "w") as f: json.dump(res, f)
    return res

def song_palette(song):
    """Drie vaste, felle kleuren per liedje, voor als er geen albumhoes is."""
    h = hashlib.md5(song.encode("utf-8")).digest()
    def hue(d):
        d = d % 360
        x = int(255 * (1 - abs((d / 60.0) % 2 - 1)))
        return ((255, x, 0), (x, 255, 0), (0, 255, x), (0, x, 255), (x, 0, 255), (255, 0, x))[int(d // 60)]
    base = (h[0] * 256 + h[1]) % 360
    return [hue(base), hue(base + 100 + h[2] % 40), hue(base + 220 + h[3] % 40), hue(base + 40 + h[4] % 30)]

def spotify_window():
    """Leest het liedje uit de titel van de Spotify-app op deze pc. Geeft (gevonden, speelt, liedje)."""
    from ctypes import wintypes as w
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    CB = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    u.EnumWindows.argtypes = (CB, w.LPARAM)
    u.GetWindowTextW.argtypes = (w.HWND, w.LPWSTR, ctypes.c_int)
    u.GetWindowThreadProcessId.argtypes = (w.HWND, ctypes.POINTER(w.DWORD))
    k.OpenProcess.argtypes, k.OpenProcess.restype = (w.DWORD, w.BOOL, w.DWORD), w.HANDLE
    k.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD))
    k.CloseHandle.argtypes = (w.HANDLE,)
    names, titles = {}, []
    def visit(hwnd, _):
        buf = ctypes.create_unicode_buffer(300)
        if not u.GetWindowTextW(hwnd, buf, 300): return True
        t = buf.value.strip()
        if " - " not in t and not t.startswith("Spotify"): return True
        pid = w.DWORD(0)
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value not in names:
            names[pid.value] = ""
            h = k.OpenProcess(0x1000, False, pid.value)
            if h:
                path, n = ctypes.create_unicode_buffer(520), w.DWORD(520)
                if k.QueryFullProcessImageNameW(h, 0, path, ctypes.byref(n)): names[pid.value] = os.path.basename(path.value.replace("\\", "/")).lower()
                k.CloseHandle(h)
        if names[pid.value] == "spotify.exe": titles.append(t)
        return True
    u.EnumWindows(CB(visit), 0)
    song = next((t for t in titles if " - " in t), "")
    return bool(titles), bool(song), song

def find_libusb0(name=None):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    for folder in (base, DATA_DIR, r"C:\Windows\System32", r"C:\Windows\SysWOW64"):
        path = os.path.join(folder, "libusb0.dll")
        if os.path.exists(path): return path
    return None

_backends = dict()
def get_backends():
    """USB drivers, one time loaded: libusb0 (b0) and libusb 1.0 / WinUSB (b1)."""
    if "b0" not in _backends:
        try:
            b0 = usb.backend.libusb0.get_backend(find_library=find_libusb0) or usb.backend.libusb0.get_backend()
            if b0: _backends["b0"] = b0
        except Exception: pass
    if "b1" not in _backends:
        try:
            b1 = libusb_package.get_libusb1_backend()
            if b1: _backends["b1"] = b1
        except Exception: pass
    return [(k, _backends[k]) for k in ("b0", "b1") if k in _backends]

# ===== USB-driver: Microsofts eigen WinUSB op de DMX-interface zetten =====
# Een eigen kerneldriver moet door Microsoft ondertekend zijn. WinUSB zit al in Windows en is dat al;
# VibeDMX kiest hem voor de interface en zet de energiebesparing van alleen dat apparaat uit.
WINUSB_CLASS = "{88BAE032-5A81-49F0-BC3D-A4FF138216D6}"
VIBE_GUID = "{5D1B7C52-8E0F-4C1A-9B7E-6A2F41D0C9E3}"
SERIAL_IDS = {(0x0403, 0x6001): "FTDI (Open DMX / Enttec)", (0x0403, 0x6014): "FTDI", (0x0403, 0x6015): "FTDI", (0x1A86, 0x7523): "CH340", (0x1A86, 0x5523): "CH341", (0x10C4, 0xEA60): "CP210x"}

class _GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]
class _DevInfo(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("ClassGuid", _GUID), ("DevInst", ctypes.c_uint32), ("Reserved", ctypes.c_size_t)]
class _InstParams(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("Flags", ctypes.c_uint32), ("FlagsEx", ctypes.c_uint32), ("hwndParent", ctypes.c_void_p), ("MsgHandler", ctypes.c_void_p), ("MsgContext", ctypes.c_void_p), ("FileQueue", ctypes.c_void_p), ("ClassInstallReserved", ctypes.c_size_t), ("Reserved", ctypes.c_uint32), ("DriverPath", ctypes.c_wchar * 260)]
class _DrvInfo(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("DriverType", ctypes.c_uint32), ("Reserved", ctypes.c_size_t), ("Description", ctypes.c_wchar * 256), ("MfgName", ctypes.c_wchar * 256), ("ProviderName", ctypes.c_wchar * 256), ("DriverDate", ctypes.c_uint32 * 2), ("DriverVersion", ctypes.c_uint64)]
class _PropChange(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("InstallFunction", ctypes.c_uint32), ("StateChange", ctypes.c_uint32), ("Scope", ctypes.c_uint32), ("HwProfile", ctypes.c_uint32)]
class _ShellExec(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("fMask", ctypes.c_uint32), ("hwnd", ctypes.c_void_p), ("lpVerb", ctypes.c_wchar_p), ("lpFile", ctypes.c_wchar_p), ("lpParameters", ctypes.c_wchar_p), ("lpDirectory", ctypes.c_wchar_p), ("nShow", ctypes.c_int), ("hInstApp", ctypes.c_void_p), ("lpIDList", ctypes.c_void_p), ("lpClass", ctypes.c_wchar_p), ("hkeyClass", ctypes.c_void_p), ("dwHotKey", ctypes.c_uint32), ("hIcon", ctypes.c_void_p), ("hProcess", ctypes.c_void_p)]

class UsbDevices:
    """Lijst van aangesloten USB-apparaten via Windows SetupAPI."""
    def __init__(self):
        self.s = s = ctypes.WinDLL("setupapi", use_last_error=True)
        V, D, W, P = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.POINTER
        def sig(name, res, *args):
            f = getattr(s, name); f.restype, f.argtypes = res, args
        B = ctypes.c_int
        sig("SetupDiGetClassDevsW", V, V, W, V, D)
        sig("SetupDiEnumDeviceInfo", B, V, D, P(_DevInfo))
        sig("SetupDiGetDeviceInstanceIdW", B, V, P(_DevInfo), W, D, V)
        sig("SetupDiGetDeviceRegistryPropertyW", B, V, P(_DevInfo), D, V, V, D, V)
        sig("SetupDiSetDeviceRegistryPropertyW", B, V, P(_DevInfo), D, V, D)
        sig("SetupDiGetDeviceInstallParamsW", B, V, P(_DevInfo), P(_InstParams))
        sig("SetupDiSetDeviceInstallParamsW", B, V, P(_DevInfo), P(_InstParams))
        sig("SetupDiBuildDriverInfoList", B, V, P(_DevInfo), D)
        sig("SetupDiDestroyDriverInfoList", B, V, P(_DevInfo), D)
        sig("SetupDiEnumDriverInfoW", B, V, P(_DevInfo), D, D, P(_DrvInfo))
        sig("SetupDiSetClassInstallParamsW", B, V, P(_DevInfo), V, D)
        sig("SetupDiCallClassInstaller", B, D, V, P(_DevInfo))
        sig("SetupDiDestroyDeviceInfoList", B, V)
        self.h = s.SetupDiGetClassDevsW(None, "USB", None, 2 | 4)
        if self.h in (None, ctypes.c_void_p(-1).value): raise OSError("Windows can't list USB devices")

    def close(self): self.s.SetupDiDestroyDeviceInfoList(self.h)

    def prop(self, d, n):
        buf = ctypes.create_unicode_buffer(1024)
        return buf.value if self.s.SetupDiGetDeviceRegistryPropertyW(self.h, ctypes.byref(d), n, None, buf, 2046, None) else ""

    def all(self):
        i, out = 0, list()
        while True:
            d = _DevInfo(); d.cbSize = ctypes.sizeof(d)
            if not self.s.SetupDiEnumDeviceInfo(self.h, i, ctypes.byref(d)): return out
            i += 1
            buf = ctypes.create_unicode_buffer(400)
            if not self.s.SetupDiGetDeviceInstanceIdW(self.h, ctypes.byref(d), buf, 400, None): continue
            m = re.match(r"USB\\VID_([0-9A-F]{4})&PID_([0-9A-F]{4})\\", buf.value, re.I)
            if m: out.append((buf.value, (int(m.group(1), 16), int(m.group(2), 16)), d))

    def find(self, inst):
        for q in self.all():
            if q[0].upper() == inst.upper(): return q
        raise OSError("The interface is no longer connected")

def _dev_params(inst, values=None):
    import winreg
    path = "SYSTEM\\CurrentControlSet\\Enum\\" + inst + "\\Device Parameters"
    if values is None:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as k: return winreg.QueryValueEx(k, "DeviceInterfaceGUIDs")[0]
        except OSError: return []
    with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE) as k:
        for n, t, v in values: winreg.SetValueEx(k, n, 0, winreg.REG_MULTI_SZ if t == "m" else winreg.REG_DWORD, v)

AWAKE = [("EnhancedPowerManagementEnabled", "d", 0), ("DeviceIdleEnabled", "d", 0), ("DefaultIdleState", "d", 0)]

def driver_list():
    res, u = list(), UsbDevices()
    try:
        for inst, key, d in u.all():
            sv = u.prop(d, 4)
            if key in UDMX_IDS:
                s = sv.lower()
                own = s == "winusb" and any(str(g).upper() == VIBE_GUID for g in _dev_params(inst))
                res.append({"id": inst, "name": f"uDMX ({key[0]:04X}:{key[1]:04X})", "kind": "udmx", "own": own, "driver": "VibeDMX driver (WinUSB)" if own else {"winusb": "WinUSB", "libusb0": "libusb-win32", "libusbk": "libusbK", "": "No driver"}.get(s, sv)})
            elif key in SERIAL_IDS:
                res.append({"id": inst, "name": u.prop(d, 12) or SERIAL_IDS[key], "kind": "serial", "own": False, "driver": sv or "No driver"})
    finally: u.close()
    return res

def _restart_device(u, d):
    pc = _PropChange(8, 0x12, 3, 1, 0)
    if not u.s.SetupDiSetClassInstallParamsW(u.h, ctypes.byref(d), ctypes.byref(pc), ctypes.sizeof(pc)): return False
    if not u.s.SetupDiCallClassInstaller(0x12, u.h, ctypes.byref(d)): return False
    p = _InstParams(); p.cbSize = ctypes.sizeof(p)
    return bool(u.s.SetupDiGetDeviceInstallParamsW(u.h, ctypes.byref(d), ctypes.byref(p))) and not p.Flags & 0x180

def _winusb_driver(u, d):
    """Zoekt 'WinUsb Device' in het winusb.inf dat bij Windows hoort."""
    p = _InstParams(); p.cbSize = ctypes.sizeof(p)
    if not u.s.SetupDiGetDeviceInstallParamsW(u.h, ctypes.byref(d), ctypes.byref(p)): return None
    p.Flags |= 0x10000 | 0x800000
    p.FlagsEx |= 0x800
    p.DriverPath = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "INF", "winusb.inf")
    if not u.s.SetupDiSetDeviceInstallParamsW(u.h, ctypes.byref(d), ctypes.byref(p)): return None
    if not u.s.SetupDiBuildDriverInfoList(u.h, ctypes.byref(d), 1): return None
    i, found = 0, list()
    while True:
        v = _DrvInfo(); v.cbSize = ctypes.sizeof(v)
        if not u.s.SetupDiEnumDriverInfoW(u.h, ctypes.byref(d), 1, i, ctypes.byref(v)): break
        found.append(v); i += 1
    pick = [v for v in found if "winusb" in v.Description.lower()] or (found if len(found) == 1 else [])
    return pick[0] if pick else None

def _uninstall(u, d):
    nd, cm, rb, root = ctypes.WinDLL("newdev", use_last_error=True), ctypes.WinDLL("cfgmgr32"), ctypes.c_int(0), ctypes.c_uint32(0)
    nd.DiUninstallDevice.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
    if not nd.DiUninstallDevice(None, u.h, ctypes.byref(d), 0, ctypes.byref(rb)): raise ctypes.WinError(ctypes.get_last_error())
    if cm.CM_Locate_DevNodeW(ctypes.byref(root), None, 0) == 0: cm.CM_Reenumerate_DevNode(root, 0)
    return bool(rb.value)

def driver_do(action, inst):
    """Draait met beheerdersrechten. Alleen voor bekende DMX-interfaces."""
    u = UsbDevices()
    try:
        inst, key, d = u.find(inst)
        if action == "awake":
            if key not in SERIAL_IDS: raise OSError("This is not a known USB-DMX interface")
            _dev_params(inst, AWAKE)
            return not _restart_device(u, d)
        if key not in UDMX_IDS: raise OSError("This is not a uDMX")
        if action == "undo": return _uninstall(u, d)
        if action != "install": raise OSError("Unknown action")
        guid = [("DeviceInterfaceGUIDs", "m", [VIBE_GUID])]
        if u.prop(d, 4).lower() != "winusb":
            v = _winusb_driver(u, d)
            if not v:
                # De lijst hangt aan de apparaatklasse: eerst 'USB-apparaten' kiezen, net als Apparaatbeheer
                u.s.SetupDiDestroyDriverInfoList(u.h, ctypes.byref(d), 1)
                w = ctypes.create_unicode_buffer(WINUSB_CLASS)
                if not u.s.SetupDiSetDeviceRegistryPropertyW(u.h, ctypes.byref(d), 8, w, ctypes.sizeof(w)): raise ctypes.WinError(ctypes.get_last_error())
                v = _winusb_driver(u, d)
            try:
                if not v: raise OSError("Windows has no WinUSB driver available")
                _dev_params(inst, guid + AWAKE)
                nd, rb = ctypes.WinDLL("newdev", use_last_error=True), ctypes.c_int(0)
                nd.DiInstallDevice.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_uint32, ctypes.c_void_p]
                if not nd.DiInstallDevice(None, u.h, ctypes.byref(d), ctypes.byref(v), 0, ctypes.byref(rb)): raise ctypes.WinError(ctypes.get_last_error())
            except Exception:
                # Nooit een half geinstalleerd apparaat achterlaten: Windows kiest zelf weer de oude driver
                try: _uninstall(u, d)
                except Exception: pass
                raise
            if rb.value: return True
        _dev_params(inst, guid + AWAKE)
        return not _restart_device(u, d)
    finally: u.close()

def driver_main(args):
    """VibeDMX.exe --usb-driver <actie> <apparaat> <resultaatbestand>"""
    action, inst, path = args[:3]
    if os.path.basename(path) != "usb_driver.json": return 2
    try: r = {"ok": True, "reboot": bool(driver_do(action, inst))}
    except Exception as e: r = {"ok": False, "error": str(e) or type(e).__name__}
    with open(path, "w", encoding="utf-8") as f: json.dump(r, f)
    return 0

def driver_elevated(action, inst):
    """Start zichzelf met beheerdersrechten (Windows vraagt om toestemming) en wacht op het resultaat."""
    path = os.path.join(DATA_DIR, "usb_driver.json")
    try: os.remove(path)
    except OSError: pass
    par = ["--usb-driver", action, inst, path]
    if not getattr(sys, "frozen", False): par.insert(0, os.path.abspath(__file__))
    x = _ShellExec(); x.cbSize = ctypes.sizeof(x)
    x.fMask, x.lpVerb, x.lpFile, x.lpParameters, x.nShow = 0x40, "runas", sys.executable, subprocess.list2cmdline(par), 0
    sh, k = ctypes.WinDLL("shell32", use_last_error=True), ctypes.WinDLL("kernel32")
    sh.ShellExecuteExW.argtypes = [ctypes.c_void_p]
    k.WaitForSingleObject.argtypes, k.CloseHandle.argtypes = [ctypes.c_void_p, ctypes.c_uint32], [ctypes.c_void_p]
    if not sh.ShellExecuteExW(ctypes.byref(x)):
        return {"ok": False, "error": "You didn't give permission" if ctypes.get_last_error() == 1223 else "Windows couldn't start the driver setup"}
    if x.hProcess:
        done = k.WaitForSingleObject(x.hProcess, 180000) == 0
        k.CloseHandle(x.hProcess)
        if not done: return {"ok": False, "error": "Windows is taking too long. Restart your PC and look here again."}
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception: return {"ok": False, "error": "The driver setup stopped without a result"}

class _OpenFile(ctypes.Structure):
    _fields_ = [("lStructSize", ctypes.c_uint32), ("hwndOwner", ctypes.c_void_p), ("hInstance", ctypes.c_void_p), ("lpstrFilter", ctypes.c_void_p), ("lpstrCustomFilter", ctypes.c_void_p), ("nMaxCustFilter", ctypes.c_uint32), ("nFilterIndex", ctypes.c_uint32), ("lpstrFile", ctypes.c_void_p), ("nMaxFile", ctypes.c_uint32), ("lpstrFileTitle", ctypes.c_void_p), ("nMaxFileTitle", ctypes.c_uint32), ("lpstrInitialDir", ctypes.c_wchar_p), ("lpstrTitle", ctypes.c_wchar_p), ("Flags", ctypes.c_uint32), ("nFileOffset", ctypes.c_uint16), ("nFileExtension", ctypes.c_uint16), ("lpstrDefExt", ctypes.c_wchar_p), ("lCustData", ctypes.c_size_t), ("lpfnHook", ctypes.c_void_p), ("lpTemplateName", ctypes.c_wchar_p), ("pvReserved", ctypes.c_void_p), ("dwReserved", ctypes.c_uint32), ("FlagsEx", ctypes.c_uint32)]

FILE_KINDS = {"backup": ("VibeDMX backup", "json"), "stage": ("VibeDMX stage", "vibestage")}

def file_dialog(save, kind, name=""):
    """Het gewone venster van Windows. Geeft een pad, "" bij annuleren, of een fout."""
    label, ext = FILE_KINDS[kind]
    try: ctypes.windll.ole32.CoInitializeEx(None, 2)
    except Exception: pass
    us, cd = ctypes.WinDLL("user32"), ctypes.WinDLL("comdlg32")
    us.GetForegroundWindow.restype = ctypes.c_void_p
    fn = cd.GetSaveFileNameW if save else cd.GetOpenFileNameW
    fn.argtypes = [ctypes.c_void_p]
    buf = ctypes.create_unicode_buffer(name, 2048)
    flt = ctypes.create_unicode_buffer(f"{label} (*.{ext})\0*.{ext}\0All files (*.*)\0*.*\0")
    o = _OpenFile(); o.lStructSize = ctypes.sizeof(o)
    o.hwndOwner, o.lpstrFile, o.nMaxFile = us.GetForegroundWindow(), ctypes.addressof(buf), 2048
    o.lpstrFilter, o.nFilterIndex, o.lpstrDefExt = ctypes.addressof(flt), 1, ext
    o.lpstrTitle = ("Save " if save else "Open ") + label
    o.Flags = 0x80000 | 0x8 | 0x4 | 0x800 | (0x2 if save else 0x1000)
    if fn(ctypes.byref(o)): return buf.value
    err = cd.CommDlgExtendedError()
    if err: raise OSError(f"dialog error {err}")
    return ""

# ===== MUZIEK: tempo, energie en een lichtshow die telkens anders is =====
class BeatTracker:
    """Luistert mee: tempo, waar de tel valt, hoe druk het is en wanneer de drop komt."""
    def __init__(self, rate=44100, block=1024):
        self.fps, self.win = rate / float(block), np.hanning(block)
        self.n = int(self.fps * 8)
        self.env, self.kick, self.t = np.zeros(self.n), np.zeros(self.n), np.zeros(self.n)
        self.prev, self.count, self.last_est = None, 0, 0.0
        self.bpm, self.conf, self.beat0, self.cand = 0.0, 0.0, 0.0, (0.0, 0)
        self.fast, self.slow, self.top = np.zeros(4), np.zeros(4), np.full(4, 1e-4)
        self.bands, self.bass_s, self.low_since, self.drop = [0.0] * 4, 0.0, 0.0, 0.0
        self.level, self.loud, self.peak, self.kick_at, self.kmax, self.amax = 1, 0.0, 1e-4, 0.0, 0.0, 0.0
        self.hint, self.spec, self.rms, self.hit = 0.0, None, 0.0, 0.0  # hint = tempo dat we al kennen

    LEAD = 0.035  # geluid komt via Windows iets later binnen dan je het hoort

    def feed(self, data, now):
        # zacht of hard afgespeeld maakt niet uit
        self.amax = max(self.amax * (1 - 1 / (self.fps * 30)), float(np.abs(data).max()), 0.002)
        m = np.abs(np.fft.rfft(data * self.win)) * (0.6 / self.amax)
        b = np.array([m[1:6].mean(), m[6:24].mean(), m[24:120].mean(), m[120:400].mean()])
        lg = np.log1p(m[1:200] * 8)
        if self.prev is None: self.prev = lg
        d = np.maximum(0, lg - self.prev); self.prev = lg
        kick = float(d[:5].mean()); flux = kick + float(d[7:].mean()) * 0.35
        self.env[:-1] = self.env[1:]; self.t[:-1] = self.t[1:]; self.kick[:-1] = self.kick[1:]
        self.env[-1], self.kick[-1], self.t[-1] = flux, kick, now
        self.count += 1
        k = 1 / self.fps
        self.top = np.maximum(self.top * (1 - k / 25), b)
        rel = np.clip(b / self.top, 0, 1)
        self.bands = [max(float(r), o * 0.86) for r, o in zip(rel, self.bands)]
        self.fast += (rel - self.fast) * min(1, k / 0.9)
        self.slow += (rel - self.slow) * min(1, k / 14)
        # Drop: de bas was even weg en komt vol terug
        bass, full = float(self.fast[0]), float(self.fast.mean())
        if bass < 0.16:
            if not self.low_since: self.low_since = now
        elif self.low_since:
            if now - self.low_since > 2.5 and bass > 0.24: self.drop, self.low_since = now, 0.0
            elif now - self.low_since < 2.5: self.low_since = 0.0
# Druk of rustig: hoe hard het nu is vergeleken met de rest van het liedje, en of er een kick is
        rms = float(np.sqrt(np.mean(np.square(data))))
        self.spec, self.rms, self.hit = m, rms, kick
        self.loud += (rms - self.loud) * min(1, k / 1.6)
        if self.count > self.fps * 2: self.peak = max(self.peak * (1 - k / 90), self.loud)
        self.kmax = max(self.kmax * (1 - k / 20), kick)
        if kick > 0.25 and kick > self.kmax * 0.4: self.kick_at = now
        q = self.loud / self.peak if self.peak > 0 else 0
        self.level = 1 if self.count < self.fps * 5 else (0 if now - self.kick_at > 2.2 or q < 0.35 else (2 if q > 0.78 else 1))
        if self.count > self.fps * 3 and now - self.last_est > 0.5:
            self.last_est = now; self._estimate(now)

    def _estimate(self, now):
        L = min(self.count, self.n)
        def clean(x):
            x = x[-L:]; return np.maximum(x - np.convolve(x, np.ones(17) / 17, "same"), 0)
        e, kk = clean(self.env), clean(self.kick)
        # De kick zegt waar de tel valt; hi-hats zitten er vaak precies tussenin
        has_kick = kk[-int(self.fps * 5):].max() > 0.25
        if has_kick: e = kk + 0.15 * e
        if e.sum() < 1e-3: return
        f = np.fft.rfft(e - e.mean(), 2 * L); ac = np.fft.irfft(f * np.conj(f))[:L]
        if ac[0] <= 0: return
        ac = ac / ac[0]
        grid = np.arange(72.0, 176.0, 0.5); lag = self.fps * 60 / grid
        at = lambda x: np.interp(x, np.arange(L), ac)
        score = at(lag) + 0.7 * at(2 * lag) + 0.5 * at(4 * lag) - 0.35 * at(1.5 * lag)
        score = score * np.exp(-0.5 * (np.log2(grid / 124.0) / 0.55) ** 2)
        if self.hint: score = score * (1 + 0.8 * np.exp(-0.5 * (np.log2(grid / self.hint) / 0.02) ** 2))
        i = int(np.argmax(score)); new, conf = float(grid[i]), float(score[i])
        # fijner: een lange afstand (8 tellen) meet het tempo preciezer
        fine = np.arange(new - 1.5, new + 1.5, 0.05); m8 = 8 if self.fps * 480 / new < L * 0.8 else 4
        new = float(fine[int(np.argmax(at(self.fps * 60 / fine * m8) + at(self.fps * 60 / fine * (m8 // 2))))])
        if conf < 0.18:
            self.conf *= 0.9; return
        if self.bpm and abs(new - self.bpm) / self.bpm < 0.03: self.bpm += (new - self.bpm) * 0.35; self.cand = (0.0, 0)
        else:
            c, n = self.cand
            self.cand = (new, n + 1 if c and abs(new - c) / c < 0.03 else 1)
            if not self.bpm or self.cand[1] >= 4: self.bpm, self.cand = new, (0.0, 0)
        self.conf = min(1.0, conf)
        # waar valt de tel?
        per = 60 / self.bpm; tt = self.t[-L:]; ok = tt > now - 6
        ph = ((tt[ok] / per) % 1.0) * 2 * np.pi; w = e[ok] ** 1.5
        steps = np.arange(0, 1, 1 / 32.0)
        kern = [float((w * np.exp(7 * (np.cos(ph - s * 2 * np.pi) - 1))).sum()) for s in steps]
        off = float(steps[int(np.argmax(kern))]) * per
        want = off + per * round((now - off) / per)
        if self.beat0:
            want -= self.LEAD
            err = (want - self.beat0 + per / 2) % per - per / 2
            self.beat0 += err * (0.5 if abs(err) < per * 0.2 else 1.0)
        else: self.beat0 = want - self.LEAD

class SongMemory:
    """Leert een liedje terwijl het speelt: hoe het klinkt per 0,1 s. De volgende keer herkent de app
    waar je in het liedje zit, en weet dan vooraf wanneer het rustig wordt en wanneer de drop komt."""
    STEP, WIN, MAX = 0.1, 80, 80
    # tempo's die vooraf bekend zijn, zodat ook de eerste keer meteen klopt
    TEMPO = ((("take over control", "hills"), 130.0),)

    def __init__(self, path):
        self.path, self.lock, self.songs = path, threading.RLock(), {}
        try:
            with open(path, encoding="utf-8") as f: d = json.load(f)
            if isinstance(d, dict): self.songs = {k: v for k, v in d.items() if isinstance(v, dict) and isinstance(v.get("map"), str)}
        except (OSError, ValueError): pass
        self.title = self.cur = ""
        self.acc, self.acc_t, self.at, self.edges = [], 0.0, 0.0, None
        self.last_bpm = 0.0
        self._reset()

    def _reset(self):
        self.rec, self.map, self.plan = [], None, None
        self.pos, self.pos_at, self.cand, self.good, self.tried, self.marks = None, 0.0, None, 0.0, 0, []
        self.pos0, self.fired, self.shift, self.bpm, self.phase, self.hits, self.pk = 0.0, -99.0, 0, 0.0, None, [], 0.0

    @staticmethod
    def key(title): return re.sub(r"[^\w]+", " ", (title or "").lower()).strip()[:160]

    @staticmethod
    def pack(a): return base64.b64encode(zlib.compress(np.asarray(a, np.uint8).tobytes(), 6)).decode()

    @staticmethod
    def unpack(s):
        a = np.frombuffer(zlib.decompress(base64.b64decode(s)), np.uint8)
        return a[:len(a) // 10 * 10].reshape(-1, 10)

    def hint(self):
        """Verwacht tempo van dit liedje, 0 als het onbekend is."""
        k = self.key(self.title); s = self.songs.get(k)
        if s and s.get("bpm"): return float(s["bpm"])
        return next((b for words, b in self.TEMPO if all(w in k for w in words)), 0.0)

    def _load(self):
        s = self.songs.get(self.cur)
        if not s: return
        try:
            self.map = self.unpack(s["map"]); self.marks = [float(x) for x in s.get("marks") or []]
            self.bpm = float(s.get("bpm") or 0)
            self.phase = float(s["phase"]) if s.get("phase") is not None and self.bpm > 40 else None
            self.plan = self._plan()
        except Exception as e: log(f"Song memory: {type(e).__name__}"); self.map = self.plan = None

    def _write(self):
        try:
            with self.lock:
                if len(self.songs) > self.MAX:
                    for k in sorted(self.songs, key=lambda k: self.songs[k].get("at", 0))[:len(self.songs) - self.MAX]: del self.songs[k]
                with open(self.path + ".tmp", "w", encoding="utf-8") as f: json.dump(self.songs, f)
                os.replace(self.path + ".tmp", self.path)
        except OSError as e: log(f"Song memory not saved: {e}")

    def finish(self, bpm=0.0, cut=10):
        """Bewaart wat er gehoord is, als dat meer is dan wat we al hadden."""
        r = self.rec[:len(self.rec) - cut] if cut else self.rec
        if self.cur and len(r) >= 450 and (self.map is None or len(r) > len(self.map) * 1.1):
            marks = [m - self.shift * self.STEP for m in self.marks] if self.map is not None else self.marks
            tempo, phase = self.fit([h for h in self.hits if h[0] < len(r) * self.STEP], bpm or self.bpm)
            with self.lock: self.songs[self.cur] = {"map": self.pack(r), "bpm": round(tempo, 3), "phase": phase, "marks": [round(m, 2) for m in marks if m >= 0], "at": int(time.time())}
            threading.Thread(target=self._write, daemon=True).start()
            log(f"Song learned: {len(r) // 10} s, {bpm:.1f} BPM")
        self.rec, self.hits = [], []

    def close(self):
        """Muziek gestopt of uitgezet: bewaar wat er geleerd is."""
        with self.lock:
            if self.cur: self.finish(self.last_bpm, 0); self._reset(); self.cur = ""

    @staticmethod
    def fit(hits, bpm):
        """Legt een vast ritme over alle kicks van het liedje: (tempo, eerste tel) of (tempo, None) als het zweeft."""
        if len(hits) < 24 or bpm < 40: return bpm, None
        t, w = np.array(hits).T; b = np.arange(bpm - 0.8, bpm + 0.8, 0.01)
        e = w * np.exp(2j * np.pi * np.outer(b / 60, t)); z, tot, good = 0, 0, 0
        # stukken met een duidelijke kick tellen; een snel doorlopende bas zegt niets over de tel
        for k in range(int(t[-1] // 8) + 1):
            m = (t >= k * 8) & (t < k * 8 + 8)
            if m.sum() < 6: continue
            q = e[:, m].sum(1) / w[m].sum(); g = float(np.abs(q).max())
            if g > 0.6: z, tot, good = z + q * g * g, tot + g ** 3, good + 1
        if good < 3: return bpm, None
        z = z / tot; i = int(np.argmax(np.abs(z)))
        if abs(z[i]) < 0.7: return bpm, None
        x = float(b[i]); return x, round(float(np.angle(z[i])) / (2 * np.pi) * 60 / x - BeatTracker.LEAD, 4)

    def _plan(self):
        lv, drops = self.analyse(self.map, self.marks)
        if self.phase is not None: per = 60 / self.bpm; drops = [(self.phase + per * round((t - self.phase) / per), b) for t, b in drops]
        return lv, drops

    def clock(self, now):
        """(tempo, plek binnen de tel 0-1) volgens het geleerde liedje, of None."""
        with self.lock:
            p = self.where(now)
            return (self.bpm, (p - self.phase) * self.bpm / 60 % 1.0) if p is not None and self.phase is not None else None

    def forget(self):
        with self.lock:
            had = self.songs.pop(self.cur, None) is not None
            self._reset()
        if had: self._write()
        return True

    def mark(self, now):
        """De gebruiker wijst zelf de drop aan."""
        with self.lock:
            p = self.where(now)
            if p is None:
                if self.map is not None or not self.rec: return False
                p = len(self.rec) * self.STEP
            self.marks = [m for m in self.marks if abs(m - p) > 4] + [max(0.0, p - 0.15)]
            if self.map is not None:
                self.plan = self._plan(); self.songs[self.cur]["marks"] = [round(m, 2) for m in self.marks]; self.fired = p
        if self.map is not None: threading.Thread(target=self._write, daemon=True).start()
        return True

    def feed(self, m, rms, kick, now, bpm=0.0):
        """m = spectrum van een blok geluid."""
        with self.lock:
            k = self.key(self.title)
            if k != self.cur:
                self.finish(self.last_bpm); self._reset(); self.cur = k; self._load(); bpm = 0.0
            if not k: return
            if bpm: self.last_bpm = bpm
            if self.edges is None: self.edges = [(1, 4), (4, 8), (8, 16), (16, 32), (32, 64), (64, 120), (120, 230), (230, 420)]
            gap = now - self.at if self.at else 0; self.at = now
            if 0.25 < gap < 1.5: self.rec += [self.rec[-1] * 0 if self.rec else np.zeros(10, np.uint8)] * int(gap / self.STEP); self.acc = []
            if not self.acc: self.acc_t = now if not self.rec or gap > 0.25 else self.acc_t
            if kick > 0.25 and kick > self.pk * 1.6: self.hits.append((len(self.rec) * self.STEP + now - self.acc_t, min(kick, 2.0)))
            self.pk = max(kick, self.pk * 0.8)
            self.acc.append([float(m[a:b].mean()) for a, b in self.edges] + [rms, kick])
            if now - self.acc_t < self.STEP: return
            a = np.array(self.acc); self.acc = []; self.acc_t += self.STEP
            if now - self.acc_t > self.STEP: self.acc_t = now
            f = np.concatenate([(np.log(a[:, :8].mean(0) + 1e-4) + 9.3) * 20, [(20 * np.log10(a[:, 8].mean() + 1e-5) + 100) * 2.5, a[:, 9].max() * 90]])
            self.rec.append(np.clip(np.round(f), 0, 255).astype(np.uint8))
            n = len(self.rec)
            if n > 7200: self.rec, self.hits = self.rec[-600:], []
            if self.map is not None and n >= 50 and n % 5 == 0: self._locate(now, bpm)
            elif self.map is None and n > 900 and n % 20 == 0:
                # zelfde liedje opnieuw begonnen (herhalen staat aan)
                sc = self._match(np.array(self.rec[:225]), np.array(self.rec[-200:]))
                if len(sc) and sc.max() > 0.9:
                    cut = 200 + int(np.argmax(sc)); keep = self.rec[-cut:]; mk = self.marks
                    self.finish(bpm, cut); self._reset(); self.marks = mk; self._load(); self.rec = keep

    @staticmethod
    def _match(S, F):
        """Gelijkenis (-1 tot 1) van stukje F met elke plek in S."""
        n = len(F)
        if len(S) < n or n < 3: return np.zeros(0)
        def soft(a):
            a = a[:, :8].astype(float); a[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4; return a
        S, F = soft(S), soft(F)
        num, den = np.zeros(len(S) - n + 1), np.zeros(len(S) - n + 1); fz = F - F.mean(0)
        for b in range(8):
            s = S[:, b]; num += np.correlate(s, fz[:, b], "valid")
            c1, c2 = np.concatenate([[0], np.cumsum(s)]), np.concatenate([[0], np.cumsum(s * s)])
            den += (c2[n:] - c2[:-n]) - (c1[n:] - c1[:-n]) ** 2 / n
        return num / np.sqrt(np.maximum(den, 1e-6) * max(1e-6, float((fz * fz).sum())))

    def _locate(self, now, bpm):
        n = min(self.WIN, len(self.rec)); sc = self._match(self.map, np.array(self.rec[-n:]))
        if not len(sc): return
        def top(i):
            # tussen twee stapjes in schatten
            if 0 < i < len(sc) - 1:
                a, b, c = sc[i - 1], sc[i], sc[i + 1]; d = a - 2 * b + c
                if d < 0: return i + max(-0.5, min(0.5, 0.5 * (a - c) / d))
            return float(i)
        best, bi = float(sc.max()), int(np.argmax(sc)); old = self.where(now)
        if old is not None:
            e = int(round(old / self.STEP)) - n; lo, hi = max(0, e - 3), e + 4
            if lo < len(sc) and hi > 0 and float(sc[lo:hi].max()) > max(0.55, best - 0.12):
                p = (top(lo + int(np.argmax(sc[lo:hi]))) + n) * self.STEP; self.pos, self.pos_at, self.good = old + (p - old) * 0.4, now, now; self.pos0 = self.pos
                return
            if now - self.good < 2.5 or e >= len(sc) and now - self.good < 6: return
        if best < 0.75: self.pos = None; self.cand = None; return
        # lijkt het op meer plekken? kies de plek die past bij hoe lang het liedje al speelt
        idx = np.nonzero(sc > best - 0.03)[0]
        if old is None and not self.tried: bi = int(idx[np.argmin(np.abs(idx + n - len(self.rec)))]); lo = max(0, bi - 3); bi = lo + int(np.argmax(sc[lo:bi + 4]))
        p = (top(bi) + n) * self.STEP
        if self.cand and abs(self.cand[0] + now - self.cand[1] - p) < 0.25:
            if self.tried and abs(self.pos0 + now - self.pos_at - p) > 1.5: keep = self.rec[-n:]; self.finish(bpm, n); self.rec = keep
            self.tried += 1; self.pos, self.pos0, self.pos_at, self.good, self.cand = p, p, now, now, None; self.fired = -99.0
            self.shift = int(round(p / self.STEP)) - len(self.rec)
        else: self.cand = (p, now)

    def where(self, now):
        """Plek in het liedje in seconden, of None."""
        return self.pos + now - self.pos_at if self.pos is not None and now - self.pos_at < 1.6 else None

    @classmethod
    def analyse(cls, a, marks=()):
        """Zoekt rustige en drukke stukken en de drops. Geeft (niveaus per 0,1 s, [(drop, opbouw in s)])."""
        x = a.astype(float); n = len(x)
        sm = lambda v, w: np.convolve(np.pad(v, (w // 2, w - 1 - w // 2), "edge"), np.ones(w) / w, "valid")
        amp = np.exp(x[:, :2] / 20).sum(1); bass = sm(amp, 9); ref = np.percentile(bass, 85) + 1e-9
        loud = sm(10 ** ((x[:, 8] / 2.5 - 100) / 20), 20); lr = np.percentile(loud, 92) + 1e-9
        on = bass > ref * 0.38
        def tidy(v, w):
            # korte stukjes horen bij wat ervoor kwam
            v = v.copy(); i = 0
            while i < n:
                j = i
                while j < n and v[j] == v[i]: j += 1
                if j - i < w and i > 0: v[i:j] = v[i - 1]
                i = j
            return v
        on = tidy(on.astype(int), 15); q = loud / lr
        lv = np.where(on == 0, 0, np.where(q > 0.72, 2, 1)); lv = tidy(lv, 35)
        drops = []; i = 1
        while i < n:
            if on[i] and not on[i - 1]:
                j = i - 1
                while j > 0 and not on[j - 1]: j -= 1
                after = q[i + 5:i + 60]
                if i - j >= 25 and j > 0 and len(after) > 20 and on[i:i + 40].mean() > 0.9 and after.mean() > 0.6:
                    # precies: eerste stapje waarop de bas er vol in komt
                    w = amp[max(0, i - 8):i + 12]; t = max(0, i - 8) + int(np.argmax(w > np.percentile(amp[i:i + 40], 80) * 0.6))
                    drops.append((t * cls.STEP, min(12.0, (i - j) * cls.STEP)))
            i += 1
        for m in marks: drops = [d for d in drops if abs(d[0] - m) > 4] + [(m, 8.0)]
        drops.sort()
        for t, _ in drops: k = int(t / cls.STEP); lv[k:k + 80] = 2
        return lv, drops

    def guide(self, now, beat, bpm):
        """(niveau, drop nu?, tellen tot de drop of None) of None als we de plek niet weten."""
        with self.lock:
            p = self.where(now)
            if p is None or self.plan is None: return None
            lv, drops = self.plan; i = int((p + 0.2) / self.STEP); level, hit, left = int(lv[max(0, min(len(lv) - 1, i))]), False, None
            for t, build in drops:
                if t == self.fired or t < p - 0.6 or t > p + 12: continue
                L = round(beat + (t - p) * bpm / 60) - beat
                if L <= 0.02: self.fired, hit, level = t, True, 2
                elif L <= min(16, build * bpm / 60): left = L
                break
            return level, hit, left

    def info(self, now):
        p = self.where(now); d = self.plan[1] if self.plan else []
        nxt = next((t - p for t, _ in d if p is not None and t > p), None)
        return {"on": bool(self.cur), "known": self.map is not None, "found": p is not None, "sec": len(self.rec) // 10, "drops": len(d), "next": round(nxt, 1) if nxt is not None else None}

class MusicShow:
    """Kiest per stukje muziek een ander patroon, andere kleuren en een andere beweging."""
    CALM = ["breathe", "wave", "solo", "drift"]
    MID = ["pulse", "halves", "pingpong", "wave", "alternate", "stack", "pairs"]
    HIGH = ["chase", "center", "alternate", "spectrum", "sparkle", "pingpong", "halves", "burst", "pairs"]
    MOVES = {0: ["still", "slowsweep", "slowcircle"], 1: ["sweep", "circle", "fan", "nod", "pose"], 2: ["circle", "pose", "cross", "nod", "fig8", "fan"]}
    NAMES = {"breathe": "Breathe", "wave": "Wave", "solo": "Solo", "drift": "Drift", "pulse": "Pulse", "halves": "Left / Right", "pingpong": "Ping-Pong", "alternate": "Odd / Even", "stack": "Stack Up", "pairs": "Pairs", "chase": "Chase", "center": "Center Out", "spectrum": "Spectrum", "sparkle": "Sparkle", "burst": "Burst", "drop": "DROP"}

    def __init__(self, seed=None):
        import random
        self.r = random.Random(seed)
        self.beat, self.next, self.next_move, self.t = 0.0, 0.0, 0.0, 0.0
        self.hist, self.mhist, self.pairs = [], [], []
        self.pat, self.move, self.level = "breathe", "still", 0
        self.cols, self.pal = [(255, 0, 100), (0, 200, 255)], [(255, 0, 100), (0, 200, 255), (150, 0, 255)]
        self.o, self.mo, self.flash, self.force = {"dir": 1, "div": 1.0, "order": 0, "w": 1, "salt": 1}, {"m": 1, "salt": 1}, -9.0, False
        self.held, self.build = 0.0, None

    def new_song(self, pal, song=""):
        self.pal = [tuple(c) for c in pal]
        self.pairs, self.force = [], True
        self.r.seed(song + str(time.time()) if song else None)

    def _pick(self, pool, hist, keep):
        fresh = [p for p in pool if p not in hist[-keep:]] or [p for p in pool if p != (hist or [""])[-1]] or pool
        p = self.r.choice(fresh); hist.append(p); del hist[:-12]
        return p

    def _change(self, every):
        lv = self.level
        self.pat = self._pick(self.MID if lv == 2 and self.r.random() < 0.3 else [self.CALM, self.MID, self.HIGH][lv], self.hist, 4)
        n = len(self.pal); opts = [(a, b) for a in range(n) for b in range(n) if a != b]
        opts = [o for o in opts if o not in self.pairs[-3:]] or opts
        pr = self.r.choice(opts); self.pairs.append(pr)
        self.cols = [self.pal[pr[0]], self.pal[pr[1]]]
        self.o = {"dir": self.r.choice((-1, 1)), "div": self.r.choice({0: (0.25, 0.5), 1: (0.5, 1, 1), 2: (1, 1, 2)}[lv]), "order": self.r.choice((0, 0, 1, 2)), "w": self.r.choice((1, 1, 2)), "salt": self.r.random() * 99}
        self.start = self.beat
        # niet steeds even lang: een halve, hele of dubbele periode
        self.next = self.beat - self.beat % 4 + self.r.choice((every / 2.0, every, every, every * 1.5))
        if self.beat >= self.next_move or self.r.random() < 0.4: self._change_move(every)

    def _change_move(self, every):
        self.move = self._pick(self.MOVES[self.level], self.mhist, 2)
        self.mo = {"m": self.r.choice((-1, 1)), "salt": self.r.random() * 99, "amp": self.r.uniform(0.6, 1.0)}
        self.next_move = self.beat + every * self.r.choice((1, 1.5, 2))

    @staticmethod
    def _rnd(a, b):
        x = __import__("math").sin(a * 127.1 + b * 311.7 + 7.3) * 43758.5453
        return x - __import__("math").floor(x)

    def step(self, now, bpm, beat_float, level, drop, style="auto", every=16, sure=False, build=None):
        """Schuift de tijd op. beat_float loopt door met de muziek mee."""
        self.t, self.bpm, self.build = now, bpm, build if style != "calm" else None
        jump = beat_float < self.beat - 8 or beat_float > self.beat + 32
        self.beat = beat_float
        if jump: self.next = self.next_move = self.beat
        lv = {"calm": 0, "party": max(1, level), "hard": 2}.get(style, level)
        # pas wisselen als het echt rustiger of drukker is, niet bij elke hapering
        if lv != self.level:
            if not self.held: self.held = now
            if sure or now - self.held > (1.2 if lv > self.level else 2.5): self.level, self.held, self.force, self.next_move = lv, 0.0, True, 0.0
        else: self.held = 0.0
        if drop and style != "calm" and now - self.flash > (3 if sure else 8):
            self.flash, self.level, self.force = now, max(1, lv) if style == "calm" else 2, True
        if self.force or self.beat >= self.next: self.force = False; self._change(every)

    def lamps(self, xs, ys, bands):
        """Geeft per lamp ((r,g,b), helderheid 0-1)."""
        import math
        n = len(xs); b, o = self.beat - getattr(self, "start", 0.0), self.o
        if not n: return []
        idx = sorted(range(n), key=lambda i: (xs[i], ys[i], i) if o["order"] == 0 else ((ys[i], xs[i], i) if o["order"] == 1 else i))
        rank = [0] * n
        for k, i in enumerate(idx): rank[i] = k
        c0, c1 = self.cols; res = []
        ph = self.beat % 1.0; hit = math.exp(-3.2 * ph); s = int(math.floor(b * o["div"])); sf = (b * o["div"]) % 1.0
        mix = lambda a, z, k: tuple(int(p + (q - p) * k) for p, q in zip(a, z))
        for i in range(n):
            j = rank[i] if o["dir"] > 0 else n - 1 - rank[i]; u = j / float(max(1, n - 1)); mid = abs(u - 0.5) * 2; p = self.pat
            if p == "breathe": q = 0.5 + 0.5 * math.sin(b * math.pi / 4 - u * 1.2); c, l = mix(c0, c1, 0.5 + 0.5 * math.sin(b * math.pi / 16 + u * 2)), 0.25 + 0.55 * q
            elif p == "wave": q = 0.5 + 0.5 * math.sin((b * o["div"] / 2 - u) * 2 * math.pi); c, l = mix(c0, c1, q), 0.3 + 0.5 * q + 0.2 * hit * (self.level > 0)
            elif p == "drift": c, l = mix(c0, c1, 0.5 + 0.5 * math.sin(b * math.pi / 8 + self._rnd(i, o["salt"]) * 6.3)), 0.35 + 0.35 * self._rnd(i, math.floor(b / 4) + o["salt"])
            elif p == "solo": k = (s // 2) % n; q = 1.0 if k == j else (1 - sf if (s // 2 - 1) % n == j and s % 2 == 0 else 0.0); c, l = (c0 if (s // 2) % 2 else c1), max(0.06, q)
            elif p == "pulse": c, l = (c0 if s % 8 < 4 else c1), 0.22 + 0.78 * hit
            elif p == "halves": q = (u < 0.5) == (s % 2 == 0); c, l = (c0 if q else c1), (0.35 + 0.65 * hit) if q else 0.12
            elif p == "alternate": q = (j + s) % 2 == 0; c, l = (c0 if q else c1), (0.45 + 0.55 * hit) if q else 0.3
            elif p == "pairs": q = (j // 2 + s) % 2 == 0; c, l = (c0 if q else c1), 0.3 + 0.7 * hit if q else 0.0
            elif p == "pingpong":
                per = max(1, 2 * (n - 1)); k = s % per; k = k if k < n else per - k; q = max(0.0, 1 - abs(j - k) / float(o["w"] + 0.01)); c, l = mix(c1, c0, q), 0.18 + 0.82 * q
            elif p == "chase": k = (s % n - j) % n; c, l = (c0 if (s // n) % 2 == 0 else c1), max(0.05, 1 - k * 0.38 - sf * 0.38)
            elif p == "stack": k = s % (n + 4); c, l = (c0 if (s // (n + 4)) % 2 == 0 else c1), 1.0 if j < k and k <= n else (hit if k > n else 0.05)
            elif p == "center": q = max(0.0, 1 - abs(sf * 1.4 - mid) * 2.0); c, l = mix(c0, c1, mid), max(0.1, q)
            elif p == "spectrum": v = bands[min(3, int(u * 4))]; c, l = mix(c0, c1, u), 0.08 + 0.92 * v ** 1.4
            elif p == "sparkle": q = self._rnd(i + 1, math.floor(self.beat * 4) + o["salt"]); c, l = ((255, 255, 255) if q > 0.86 else (c0 if q > 0.4 else c1)), (1.0 if q > 0.62 else 0.12 + 0.25 * hit)
            else: q = self._rnd(i + 1, s + o["salt"]) < 0.5; c, l = (c0 if s % 2 else c1), (hit if q else 0.0) * 0.95 + 0.05
            if self.build:
                # opbouw: steeds sneller en witter, en de laatste tel alles donker
                B = self.build; k = 1 - B / 16.0; q = 1 if B > 8 else (2 if B > 4 else 4)
                if B <= 1: l = 0.0
                else: c, l = mix(c0, (255, 255, 255), k * k), (0.3 + 0.7 * k) * (1 - 0.75 * ((B * q) % 1.0 < 0.5)) if (j + int(B * q)) % 2 == 0 or B > 12 else 0.04
            f = self.t - self.flash
            if f < 0.9: k = max(0.0, 1 - f / 0.9); c, l = mix(c, (255, 255, 255), k), max(l, k)
            res.append((c, max(0.0, min(1.0, l))))
        return res

    def moves(self, xs):
        """Uitslag per moving head: (pan, tilt) van -1 tot 1 rond de thuispositie."""
        import math
        n, m, s, b, out = len(xs), self.move, self.mo, self.beat, []
        amp = s.get("amp", 0.8)
        for i in range(n):
            u = i / float(max(1, n - 1)); side = -1 if u < 0.5 else 1; a = 2 * math.pi * b
            if m == "still": x, y = 0.0, 0.05 * math.sin(a / 16)
            elif m == "slowsweep": x, y = 0.6 * math.sin(a / 32 + u * 2), 0.2 * math.sin(a / 24)
            elif m == "slowcircle": x, y = 0.5 * math.cos(a / 32 + u * 3), 0.4 * math.sin(a / 32 + u * 3)
            elif m == "sweep": x, y = math.sin(a / 8 + u * 1.5 * s["m"]) * 0.9, 0.15 * math.sin(a / 4)
            elif m == "circle": x, y = 0.7 * math.cos(a / 8 * s["m"] + u * 2 * math.pi), 0.6 * math.sin(a / 8 * s["m"] + u * 2 * math.pi)
            elif m == "fan": q = 0.5 + 0.5 * math.sin(a / 8); x, y = (u - 0.5) * 2 * q * s["m"], 0.4 * q
            elif m == "nod": x, y = side * 0.25, 0.7 * abs(math.sin(a / 4)) * s["m"]
            elif m == "fig8": x, y = 0.7 * math.sin(a / 8 + u * 2), 0.6 * math.sin(a / 4 + u * 4)
            elif m == "cross": q = 1 if int(b // 4) % 2 else -1; x, y = side * q * 0.8, 0.3
            else: k = int(b // 4) + s["salt"]; x, y = (self._rnd(3, k) * 2 - 1) * (side if s["m"] > 0 else 1), (self._rnd(5, k) * 2 - 1) * 0.7
            if self.build: k = min(1.0, (16 - self.build) / 8.0); x, y = x * (1 - k) + (u - 0.5) * 0.5 * k, y * (1 - k) + 0.9 * k
            out.append((x * amp, y * amp))
        return out

class Api:
    def __init__(self):
        self.dmx, self.master, self.bo = list(bytearray(512)), 1.0, False
        self.out_ser, self.udmx_dev, self.out_type, self.running = None, None, "none", True
        self.active_id, self.want_id, self.want_proto = "", "", "opendmx"
        self.usb_status = "Scanning..."
        self._udmx_be, self._udmx_bad, self._udmx_try, self._udmx_n = "", 0.0, 0.0, 0
        self.usb_lock = threading.Lock()
        self._file_lock = threading.Lock()
        self._drv = {"busy": False, "msg": ""}
        self.songs = SongMemory(os.path.join(DATA_DIR, "songs.json"))
        self.show, self.track, self._music, self._music_at, self._heard, self._mv = MusicShow(), BeatTracker() if HAS_AUDIO else None, {}, 0.0, 0.0, {}
        self._overlay, self._ov_at, self._ov_seq = {}, 0.0, 0
        self._dmx_lock, self._last_seq, self._save_seq = threading.Lock(), 0, 0
        self.data = self._read_disk_data()
        self.tok = self._read_token()
        self.beat_sync = False
        self.track_title = "Spotify Linked! Play a song..." if self.tok else "Click Connect Spotify or play music..."
        self.palette = list(((255, 0, 100), (0, 200, 255), (150, 0, 255)))
        self.cur_rgb = list((0, 200, 255))
        self.beat_level, self._col_idx, self._last_song, self._srv = 0.0, 0, "", None
        self._last_frame, self._retry_at, self._loop_at, self._sent_at, self._gen = None, 0.0, time.time(), 0.0, 0
        self._api_next, self._api_msg = 0.0, ""
        self._upd, self._upd_ref = {"state": "idle", "pct": 0, "msg": ""}, "main"
        # Laatst gekozen uitgang meteen weer verbinden
        out, self._remembered = self._cfg("out", None), False
        if self._cfg("remember", True) and isinstance(out, dict) and out.get("id"):
            self.want_id, self.want_proto, self._remembered = str(out["id"]), out.get("proto") or "opendmx", True
        log(f"VibeDMX {APP_VERSION} started")
        threading.Thread(target=self._dmx_loop, args=(0,), daemon=True).start()
        threading.Thread(target=self._watchdog, daemon=True).start()
        threading.Thread(target=self._spotify_and_media_loop, daemon=True).start()
        threading.Thread(target=self._beat_loop, daemon=True).start()
        threading.Thread(target=self._audio_loop, daemon=True).start()

    def _cfg(self, key, default):
        s = self.data.get("settings")
        return s.get(key, default) if isinstance(s, dict) else default

    def _set_ch(self, ch, val):
        if 0 <= ch < 512:
            try: self.dmx[ch] = max(0, min(255, int(val)))
            except (TypeError, ValueError, OverflowError): self.dmx[ch] = 0

    @staticmethod
    def _read_token():
        try:
            with open(TOK_FILE) as f: t = json.load(f)
            return t if isinstance(t, dict) else None
        except Exception: return None

    def _patched(self):
        """Alle lampen met een geldig adres, als (lamp, eerste kanaal vanaf 0)."""
        for f in list(self.data.get("fixtures") or ()):
            try: s = int(f.get("start")) - 1
            except Exception: log(f"Skipped a light with an invalid address: {f}"); continue
            if 0 <= s < 512: yield f, s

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
        lib.update(self.data.get("custom_lib") or {})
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

    def set_overlay(self, vals, seq=0):
        """Touch FX: kanalen die tijdelijk over het gewone licht heen gaan. Zonder verversing vervalt dit vanzelf."""
        with self._dmx_lock:
            if seq and self._ov_seq - 60000 < seq < self._ov_seq: return
            self._ov_seq = seq or self._ov_seq
            ov = dict()
            for k, v in (vals or {}).items():
                try:
                    if 0 <= int(k) < 512: ov[int(k)] = max(0, min(255, int(v)))
                except (TypeError, ValueError, OverflowError): pass
            self._overlay, self._ov_at = ov, time.time()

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
                        if api_ref._cfg("beatConnect", True): api_ref.beat_sync = True
                        api_ref.track_title = "Spotify Connected!"
                        msg = b"<h1>Spotify Connected! You can close this tab.</h1>"
                    except Exception as e:
                        log(f"Spotify login: {type(e).__name__}: {e}"); api_ref.track_title = "Spotify: " + net_error(e)
                        msg = f"<h1>{net_error(e)}. Go back to VibeDMX and click Connect Spotify again.</h1>".encode()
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
        if not self.beat_sync: self.songs.close()
        self.show.force = True
        return self.beat_sync

    def get_sync_state(self):
        return {"track": self.track_title, "sync": self.beat_sync, "rgb": self.cur_rgb, "beat": round(self.beat_level, 2), "music": self._music_info(), "usb": self._status(), "active_id": self.active_id}

    def _music_info(self):
        s, t = self.show, self.track
        if not self.beat_sync: return None
        heard = time.time() - self._heard < 1.5
        return {"ov": {str(k): v for k, v in self._music.items()}, "bpm": round(t.bpm) if t and t.bpm else 0, "beat": round(s.beat, 3), "heard": heard, "name": s.NAMES.get("drop" if time.time() - s.flash < 1 else s.pat, s.pat), "level": s.level, "song": self.songs.info(time.time()), "build": round(s.build, 1) if s.build else 0}

    def music_next(self): self.show.force = True

    def song_mark(self): return bool(self.beat_sync and self.songs.mark(time.time()))

    def song_forget(self): return self.songs.forget()

    @staticmethod
    def _lamp_values(chs, rgb, lv, wheel=None, motor=0):
        """Kanaalwaarden voor een kleur en helderheid (0-1): [(plek in de lamp, waarde)]."""
        r, g, b = rgb
        mx, mn = max(rgb), min(rgb)
        out, dim = [], "Dimmer" in chs
        k = 1.0 if dim else lv
        white = 255 if mn > 190 else 0
        if "Red/Purple" in chs:
            # Lamp met drie vaste kleuren: de dichtstbijzijnde kiezen
            if mx - mn < mx * 0.25: v = (255, 255, 255)
            else:
                h = (60 * (g - b) / (mx - mn)) % 360 if mx == r else (60 * (b - r) / (mx - mn) + 120 if mx == g else 60 * (r - g) / (mx - mn) + 240)
                v = (255, 0, 0) if h < 15 or h >= 262 else ((0, 0, 255) if h < 75 else (0, 255, 0))
            r, g, b = v
        cmy = "Red" not in chs and "Cyan" in chs and "Magenta" in chs
        m = {"Dimmer": 255 * lv, "Red": r * k, "Green": g * k, "Blue": b * k, "Red/Purple": r, "Green/Blue": g, "White/Orange": b, "White": white * k, "Strobe": 0, "Program": 0, "Mode": 0, "Amber": 0, "UV": 0, "Lime": 0, "Indigo": 0, "Motor": motor}
        if cmy: m.update({"Cyan": 255 - r, "Magenta": 255 - g, "Yellow": 255 - b})
        for i, c in enumerate(chs):
            if c in m: out.append((i, int(m[c])))
        for i, opts in (wheel or {}).items():
            best = min([[0, "ffffff"]] + list(opts), key=lambda o: sum((int(o[1][q:q + 2], 16) - v) ** 2 for q, v in zip((0, 2, 4), (r, g, b))))
            out.append((int(i), int(best[0])))
        return out

    def _music_lamps(self):
        """Lampen die meedoen: geen rookmachines, en alleen de gekozen groep."""
        lib, who, res = self._get_full_lib(), str(self._cfg("musWho", "all")), []
        only = None
        if who.startswith("grp:"):
            try: only = set(self.data["groups"][int(who[4:])]["members"])
            except Exception: only = None
        fx = self.data.get("fixtures") or []
        for f, s in self._patched():
            chs = list(lib.get(f.get("type")) or ())
            txt = " ".join([str(f.get("name")), str(f.get("type"))] + [str(c) for c in chs]).lower()
            if not chs or any(w in txt for w in ("smoke", "fog", "haze", "rookmachine")): continue
            if only is not None and not any(i in only and fx[i] is f for i in only if i < len(fx)): continue
            res.append((f, s, chs))
        return res

    def _music_frame(self, now, beat, bpm, level, drop, dt, sure=False, build=None):
        L, info = self._music_lamps(), self.data.get("lib_info") or {}
        num = lambda v, d: v if isinstance(v, (int, float)) and not isinstance(v, bool) else d
        try: every = max(4, min(64, int(self._cfg("musEvery", 16))))
        except (TypeError, ValueError): every = 16
        self.show.step(now, bpm, beat, level, drop, self._cfg("musStyle", "auto"), every, sure, build)
        cols = self.show.lamps([num(f.get("x"), 0.5) for f, _, _ in L], [num(f.get("y"), 0.5) for f, _, _ in L], self.track.bands if self.track else [0.5] * 4)
        ov, best = {}, 0.0
        for (f, s, chs), (rgb, lv) in zip(L, cols):
            for i, v in self._lamp_values(chs, rgb, lv, (info.get(f.get("type")) or {}).get("w"), 60 + 80 * self.show.level):
                if s + i < 512: ov[s + i] = max(0, min(255, v))
            if lv > best: best, self.cur_rgb = lv, list(rgb)
        self.beat_level = best
        if self._cfg("musMove", True):
            M = sorted([q for q in L if "Pan" in q[2] and "Tilt" in q[2]], key=lambda q: num(q[0].get("x"), 0.5))
            for (f, s, chs), (dx, dy) in zip(M, self.show.moves([0] * len(M))):
                home, cur = f.get("home") or {}, self._mv.get(s)
                want = [min(245, max(10, num(home.get("Pan"), 128) + dx * 42)), min(245, max(10, num(home.get("Tilt"), 128) + dy * 30))]
                if cur is None: cur = [self.dmx[s + chs.index("Pan")] if s + chs.index("Pan") < 512 else 128, self.dmx[s + chs.index("Tilt")] if s + chs.index("Tilt") < 512 else 128]
                # nooit sneller dan een echte moving head aankan
                cur = [c + max(-v * dt, min(v * dt, w - c)) for c, w, v in zip(cur, want, (110, 150))]
                self._mv[s] = cur
                for role, v in (("Pan", cur[0]), ("Tilt", cur[1])):
                    if role + " Fine" in chs: ov[s + chs.index(role)], ov[s + chs.index(role + " Fine")] = int(v), int((v % 1) * 255)
                    else: ov[s + chs.index(role)] = int(round(v))
        self._music, self._music_at = {k: v for k, v in ov.items() if k < 512}, time.time()

    def _api_current(self):
        """Vraagt Spotify wat er speelt. Geeft (speelt, liedje, albumhoes-url, resterende seconden) of None."""
        now = time.time()
        if not self.tok or now < self._api_next: return None
        self._api_next, self._api_msg = now + 10, ""
        try:
            if now > self.tok.get("expires_at", 0) and self.tok.get("refresh_token"):
                self.tok = post_token({"client_id": CID, "grant_type": "refresh_token", "refresh_token": self.tok["refresh_token"]})
            req = urllib.request.Request(PLAYER_URL, headers={"Authorization": "Bearer " + self.tok.get("access_token", "")})
            with urllib.request.urlopen(req, timeout=5) as resp:
                cur = json.loads(resp.read().decode("utf-8")) if resp.status == 200 else None
        except urllib.error.HTTPError as e:
            log(f"Spotify returned error {e.code}")
            if e.code == 429:
                try: wait = max(5, int(e.headers.get("Retry-After") or 30))
                except ValueError: wait = 30
                self._api_next = now + wait
                self._api_msg = f"Spotify asks to wait {max(1, round(wait / 60))} min. Open the Spotify app on this PC to keep going"
            elif e.code == 401: self.tok["expires_at"], self._api_next = 0, now + 3
            elif e.code == 403:
                self._api_next = now + 600
                self._api_msg = "This account isn't allowed to connect. Open the Spotify app on this PC instead"
            elif e.code == 400:
                self.tok, self._api_msg = None, "Spotify login expired: click Connect Spotify"
                try: os.remove(TOK_FILE)
                except OSError: pass
            else: self._api_next = now + 30
            return None
        except Exception as e:
            log(f"Spotify not reachable: {type(e).__name__}")
            self._api_next = now + 20
            return None
        item = (cur or {}).get("item") or {}
        if not item:
            self._api_next = now + 30
            return False, "", "", 0
        song = f"{next(iter(item.get('artists') or ()), {}).get('name', '')} - {item.get('name', '')}".strip(" -")
        art = next(iter((item.get("album") or {}).get("images") or ()), {}).get("url", "")
        left = max(0, (item.get("duration_ms") or 0) - (cur.get("progress_ms") or 0)) / 1000.0
        self._api_next = now + (min(15, left + 1.5) if cur.get("is_playing") else 30)
        return bool(cur.get("is_playing")), song, art, left

    def _set_palette(self, pal, song=""):
        self.palette, self.cur_rgb = [tuple(c) for c in pal], list(pal[0])
        self.show.new_song(self.palette, song)

    def _free_art(self, song):
        """Albumhoes zonder Spotify-login: zoekt artiest en titel op in de openbare iTunes-lijst."""
        try:
            q = urllib.parse.urlencode({"term": re.sub(r"\(.*?\)|\[.*?\]", "", song).replace(" - ", " "), "entity": "song", "limit": 1})
            res = json.loads(urllib.request.urlopen("https://itunes.apple.com/search?" + q, timeout=5).read().decode("utf-8")).get("results") or []
            url = str(res[0].get("artworkUrl100") or "").replace("http://", "https://") if res else ""
            return self._art_palette(url, song) if url.startswith("https://") else None
        except Exception as e: log(f"No album art found: {type(e).__name__}"); return None

    def _show_song(self, playing, song):
        self.track_title = ("🎵 " if playing else "⏸ ") + song + ("" if self.beat_sync else " (Turn on Music Beat Sync!)")

    def _art_palette(self, url, song=""):
        try: return extract_palette(urllib.request.urlopen(url, timeout=5).read(), song)
        except Exception as e: log(f"Album art not loaded: {type(e).__name__}"); return None

    async def _media_song(self, want_art):
        """Windows-mediabediening: werkt ook voor Spotify in de browser."""
        mgr = await MediaManager.request_async()
        sess = next((s for s in mgr.get_sessions() if "spotify" in (s.source_app_user_model_id or "").lower()), None) or mgr.get_current_session()
        if not sess: return None
        info, pb = await sess.try_get_media_properties_async(), sess.get_playback_info()
        song = f"{info.artist} - {info.title}".strip(" -")
        if not song: return None
        art = None
        if want_art(song) and info.thumbnail:
            stream = await info.thumbnail.open_read_async()
            reader = DataReader(stream)
            await reader.load_async(stream.size)
            art = bytearray(stream.size)
            reader.read_bytes(art)
        return (pb.playback_status == 4) if pb else True, song, bytes(art) if art else None

    def _spotify_and_media_loop(self):
        # Volgorde: 1) Spotify-app op deze pc, 2) Windows-media, 3) Spotify via internet.
        # Internet is de laatste keus: Spotify telt en begrenst die aanvragen voor alle gebruikers samen.
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        media_fail, last, art_at, art_tries = 0, "", 0.0, 0
        while self.running:
            try:
                now, found, playing, song, art = time.time(), False, False, "", None
                try: found, playing, song = spotify_window()
                except Exception as e: log(f"Can't read the Spotify window: {type(e).__name__}")
                if not song and HAS_MEDIA and media_fail < 3:
                    try:
                        m = loop.run_until_complete(asyncio.wait_for(self._media_song(lambda s: s != last), 4))
                        media_fail = 0
                        if m: found = True; playing, song, art = m
                    except Exception as e:
                        media_fail += 1; log(f"Windows media not available: {type(e).__name__}: {e}")
                if song:
                    self.songs.title = song
                    self._show_song(playing, song)
                    if song != last:
                        last = song
                        self._set_palette(extract_palette(art, song) if art else song_palette(song), song)
                        art_at, art_tries = (0.0, 0) if art else (now + 2, 2)
                    elif art_tries and now >= art_at:
                        # Een keer per liedje de albumhoes ophalen voor de kleuren
                        art_tries -= 1; art_at = now + 6
                        if not self.tok or not art_tries:
                            art_tries, pal = 0, self._free_art(song)
                            if pal: self._set_palette(pal, song)
                        elif now >= self._api_next or self._api_next - now <= 30 and not self._api_msg:
                            self._api_next = 0
                            r = self._api_current()
                            if r and r[1].split(" - ", 1)[-1].lower() == song.split(" - ", 1)[-1].lower() and r[2]:
                                pal = self._art_palette(r[2], song)
                                if pal: self._set_palette(pal, song)
                                art_tries = 0
                elif found: self.track_title = "⏸ Spotify is paused"
                elif self.tok:
                    r = self._api_current()
                    if r:
                        playing, song, url, _ = r
                        if song:
                            self.songs.title = song
                            self._show_song(playing, song)
                            if song != last:
                                last = song
                                self._set_palette((self._art_palette(url, song) if url else None) or song_palette(song), song)
                        else: self.track_title = "⏸ Nothing playing on Spotify"
                    elif self._api_msg: self.track_title = self._api_msg
                elif self._api_msg: self.track_title = self._api_msg
            except Exception as e: log(f"Music detection: {type(e).__name__}: {e}")
            time.sleep(1.0)

    def _audio_loop(self):
        """Luistert naar wat er op deze pc speelt. Los van het licht, zodat dat nooit stilvalt."""
        if not HAS_AUDIO: return
        orig_fs = np.fromstring
        def safe_fs(s, dtype=float, count=-1, sep=""):
            if sep == "": return np.frombuffer(s, dtype=dtype, count=count)
            return orig_fs(s, dtype=dtype, count=count, sep=sep)
        np.fromstring = safe_fs
        while self.running:
            if not self.beat_sync: time.sleep(0.2); continue
            try:
                quiet = time.time()
                spk = sc.default_speaker()
                mic = sc.get_microphone(id=str(spk.id), include_loopback=True)
                self.track = BeatTracker()
                with mic.recorder(samplerate=44100, channels=1, blocksize=1024) as rec:
                    while self.running and self.beat_sync:
                        data = rec.record(numframes=1024).flatten()
                        now = time.time()
                        if len(data) != 1024: continue
                        if float(np.abs(data).max()) > 0.0006:
                            quiet = self._heard = now
                            t, h = self.track, self.songs.hint()
                            if h != t.hint:
                                t.hint = h
                                if h: t.bpm, t.cand = h, (0.0, 0)
                            t.feed(data, now)
                            self.songs.feed(t.spec, t.rms, t.hit, now, t.bpm)
                        # Lang stil: opnieuw openen, misschien is er een andere luidspreker gekozen
                        elif now - quiet > 8: self.songs.close(); break
            except Exception as e:
                log(f"Audio capture interrupted: {type(e).__name__}: {e}")
                time.sleep(2)

    def _beat_loop(self):
        beat, last = 0.0, time.time()
        while self.running:
            if not self.beat_sync:
                self.beat_level, self._music, self._mv = 0.0, {}, {}
                time.sleep(0.1); last = time.time(); continue
            try:
                now = time.time(); dt = min(0.2, now - last); last = now
                t = self.track; heard = t is not None and now - self._heard < 1.5
                bpm = t.bpm if t is not None and t.bpm else 122.0
                sure, build, known = False, None, self.songs.clock(now) if heard else None
                if known: bpm = known[0]
                beat += dt * bpm / 60
                if heard and t.bpm and t.beat0:
                    # Klok zachtjes gelijk trekken met de echte tel
                    err = ((now - t.beat0) * bpm / 60 - beat + 0.5) % 1.0 - 0.5
                    if known: err = (known[1] - beat + 0.5) % 1.0 - 0.5
                    beat += err * (0.12 if abs(err) < 0.25 else 0.35)
                    level, drop = t.level, now - t.drop < 0.15
                    g = self.songs.guide(now, beat, bpm)
                    if g: level, drop, build = g; sure = True
                elif self.track_title.startswith("⏸"): level, drop = 0, False
                # Muziek speelt ergens anders (bijvoorbeeld op je telefoon): rustig blijven afwisselen
                else: level, drop = 1 + (int(beat // 32) % 3 == 2), False
                self._music_frame(now, beat, bpm, level, drop, dt, sure, build)
            except Exception as e:
                log(f"Music show: {type(e).__name__}: {e}"); time.sleep(0.5)
            time.sleep(0.022)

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
            # Zonder slot zoeken: anders ligt de DMX-uitvoer stil zolang Windows alle USB-apparaten afgaat
            seen = set()
            for bname, be in get_backends():
                try:
                    for d in list(usb.core.find(find_all=True, backend=be)):
                        key = (d.idVendor, d.idProduct)
                        if key in seen: continue
                        if key in UDMX_IDS or bname == "b0":
                            seen.add(key)
                            dev_id = f"udmx:{bname}:{d.idVendor}:{d.idProduct}"
                            outs.append({"id": dev_id, "name": f"uDMX USB ({d.idVendor:04X}:{d.idProduct:04X})"})
                            if key in UDMX_IDS and (not self.want_id or (self._remembered and self.out_type == "none")):
                                self.want_id, self._remembered = dev_id, False
                except Exception as e: log(f"USB scan: {type(e).__name__}: {e}")
        return {"outs": outs, "ins": ins, "active": self.active_id, "status": self.usb_status}

    def _close_handles(self):
        if self.out_ser:
            try: self.out_ser.close()
            except: pass
        self.out_ser = None
        if self.udmx_dev:
            try: usb.util.dispose_resources(self.udmx_dev)
            except: pass
        self.udmx_dev = None; self.out_type = "none"; self._udmx_bad = 0.0

    def _open_device(self, dev_id, proto):
        self._close_handles()
        if not dev_id:
            self.active_id, self.usb_status = "", "No output"; return
        if dev_id.startswith("udmx:"):
            try:
                bname, dev = self._find_udmx(dev_id)
                if not dev: self.usb_status = "uDMX not found - check the USB cable"; return
                self._use_udmx(bname, dev)
                self.active_id = dev_id
            except Exception as e: self.usb_status = f"USB Err: {e}"
        elif dev_id.startswith("com:"):
            _, _, port = dev_id.partition(":")
            try:
                self.out_ser = serial.Serial(port, baudrate=250000, bytesize=8, parity='N', stopbits=2, timeout=0.1, write_timeout=1)
                try: self.out_ser.rts = False
                except Exception: pass
                self.out_type, self.active_id = proto, dev_id
                self.usb_status = f"Connected: {port}"
            except Exception as e: self.usb_status = f"COM Err: {e}"

    def _find_udmx(self, dev_id, other=False):
        """Zoekt de interface; met other=True eerst via de andere USB-driver."""
        _, bname, vid, pid = dev_id.split(":")
        first = self._udmx_be or bname
        for name, be in sorted(get_backends(), key=lambda b: (b[0] == first) == other):
            try: dev = usb.core.find(idVendor=int(vid), idProduct=int(pid), backend=be)
            except Exception as e: log(f"USB search ({name}): {type(e).__name__}: {e}"); continue
            if dev: return name, dev
        return "", None

    def _use_udmx(self, bname, dev):
        if bname == "b0":
            # libusb0 heeft een ingestelde configuratie nodig; alleen doen als die er nog niet is
            try: dev.get_active_configuration()
            except Exception:
                try: dev.set_configuration()
                except Exception: pass
        self.udmx_dev, self.out_type, self._udmx_be = dev, "udmx", bname
        self.usb_status = "uDMX Locked & Stable"

    def _send_udmx(self, frame):
        """Zelfde bericht als QLC+: altijd alle 512 kanalen. Een fout is geen reden om te stoppen."""
        now = time.time()
        try:
            c = self.udmx_dev._ctx
            c.managed_open()
            c.backend.ctrl_transfer(c.handle, 0x40 if self._udmx_be == "b0" else 0x41, 2, 512, 0, array.array("B", frame), 500)
            if self._udmx_bad and now - self._udmx_bad > 1: log(f"uDMX is back after {now - self._udmx_bad:.1f} s ({self._udmx_n} errors)")
            self._udmx_bad, self._udmx_n, self._sent_at = 0.0, 0, time.time()
            return
        except Exception as e:
            self._udmx_n += 1
            log(f"uDMX write ({self._udmx_be}): {type(e).__name__}: {e}")
        if not self._udmx_bad: self._udmx_bad = self._udmx_try = now
        # Pas na 3 s zonder een enkel goed bericht opnieuw zoeken. Niet gevonden: gewoon blijven sturen.
        if time.time() - self._udmx_try < 3: return
        name, dev = self._find_udmx(self.want_id or self.active_id, True)
        self._udmx_try = time.time()
        if not dev: log("uDMX not found while reconnecting, still sending"); return
        try: usb.util.dispose_resources(self.udmx_dev)
        except Exception: pass
        self._use_udmx(name, dev)
        log(f"uDMX opened again ({name})")

    def set_output(self, dev_id, proto):
        self.want_id, self.want_proto, self._remembered = dev_id or "", proto or "opendmx", False
        lock = self.usb_lock
        if not lock.acquire(timeout=3): return "USB is busy, one moment..."
        try: self._open_device(self.want_id, self.want_proto)
        finally: lock.release()
        log(f"Selected output {self.want_id or 'none'} ({self.want_proto}): {self.usb_status}")
        return self.usb_status

    def set_input(self, dev_id): return "Input ready"

    def _build_frame(self):
        src = list(self.dmx)
        if self.beat_sync and time.time() - self._music_at < 2:
            for c, v in self._music.items(): src[c] = v
        if self._overlay and time.time() - self._ov_at < 2:
            for c, v in self._overlay.items(): src[c] = v
        lib = self._get_full_lib()
        scale_map = list((True,) * 512)
        hold = set()
        for f, s in self._patched():
            chs = list(lib.get(f.get("type")) or ())
            for o, role in enumerate(chs):
                if s + o < 512 and role not in LIGHT_ROLES: scale_map.__setitem__(s + o, False)
                if role in HOLD_ROLES: hold.add(s + o)
        mult = 0.0 if self.bo else self.master
        out = list(int(round(v * mult)) if scale_map.__getitem__(i) else (0 if self.bo and i not in hold else v) for i, v in enumerate(src))
        # Vertaal naar de waarden die deze lamp echt gebruikt (dimmerbereik, open/strobe)
        info = self.data.get("lib_info") or {}
        for f, s in self._patched():
            x = info.get(f.get("type"))
            if not x: continue
            for k, (lo, hi) in (x.get("m") or {}).items():
                c = s + int(k)
                if c < 512: out[c] = 0 if out[c] == 0 else int(round(lo + (hi - lo) * out[c] / 255.0))
            for k, (op, lo, hi) in (x.get("s") or {}).items():
                c = s + int(k)
                if c < 512: out[c] = op if src[c] == 0 or self.bo else int(round(lo + (hi - lo) * (src[c] - 1) / 254.0))
        return out

    def _send(self, frame):
        if self.out_type == "udmx":
            self._send_udmx(frame)
        elif self.out_type == "enttec_pro":
            self.out_ser.write(bytes((0x7E, 6, 1, 2, 0)) + bytes(frame) + b"\xE7")
            # Wat de interface terugstuurt lezen we niet: weggooien, anders loopt de buffer vol
            self.out_ser.reset_input_buffer()
        else:
            self.out_ser.break_condition = True; time.sleep(0.001); self.out_ser.break_condition = False; time.sleep(0.0001)
            self.out_ser.write(b"\x00" + bytes(frame))

    def _dmx_loop(self, gen):
        fails, first = 0, 0.0
        while self.running and gen == self._gen:
            start = time.time()
            try:
                with self.usb_lock:
                    if self.want_id and self.out_type == "none" and time.time() >= self._retry_at:
                        self._retry_at = time.time() + 1
                        self._open_device(self.want_id, self.want_proto)
                        log(f"Output {self.want_id} ({self.want_proto}): {self.usb_status}")
                    if self.out_type != "none":
                        # Gaat er iets mis met de lampgegevens, dan blijft het laatste goede beeld staan
                        try: self._last_frame = self._build_frame()
                        except Exception as e: log(f"Building DMX frame: {type(e).__name__}: {e}")
                        self._send(self._last_frame or [0] * 512)
                        if gen != self._gen: return
                        fails = 0
                        if self.out_type != "udmx": self._sent_at = time.time()
            except Exception as e:
                if gen != self._gen: return
                log(f"Sending DMX ({self.out_type}): {type(e).__name__}: {e}")
                fails += 1
                if fails == 1: first = time.time()
                if fails >= 2 and time.time() - first > 0.8:
                    self._close_handles()
                    self.usb_status = "USB interrupted - auto-reconnecting..."
                    self._retry_at, fails = time.time() + 0.5, 0
            self._loop_at = time.time()
            # uDMX doet zelf al lang over een bericht: samen op ongeveer 30 beelden per seconde houden
            time.sleep(max(0.005, 0.033 - (time.time() - start)) if self.out_type == "udmx" else 0.035)

    def _watchdog(self):
        """Hangt de DMX-lus vast in de driver, dan neemt een verse lus het over."""
        while self.running:
            time.sleep(1)
            if time.time() - self._loop_at < 6: continue
            log(f"DMX loop was stuck ({self.out_type}), restarted")
            old = (self.out_ser, self.udmx_dev)
            self._gen += 1
            self.usb_lock = threading.Lock()
            self.out_ser, self.udmx_dev, self.out_type = None, None, "none"
            self.usb_status = "USB was stuck - reconnecting..."
            self._retry_at, self._loop_at = time.time() + 1, time.time()
            def drop(ser=old[0]):
                try: ser and ser.close()
                except Exception: pass
            threading.Thread(target=drop, daemon=True).start()
            threading.Thread(target=self._dmx_loop, args=(self._gen,), daemon=True).start()

    def _status(self):
        if self.out_type != "none" and self._sent_at and time.time() - self._sent_at > 2: return "uDMX not responding, retrying..." if self.out_type == "udmx" else "No DMX output! Check the USB cable"
        return self.usb_status

    def app_info(self):
        """Versie en of er net een update is geinstalleerd."""
        t = self._upd_try()
        done = t.get("version") == APP_VERSION
        if done:
            try: os.remove(UPD_FILE)
            except OSError: pass
        return {"version": APP_VERSION, "updated": done, "folder": DATA_DIR, "spotify": bool(self.tok)}

    @staticmethod
    def _upd_try():
        try:
            with open(UPD_FILE) as f: t = json.load(f)
            return t if isinstance(t, dict) else {}
        except Exception: return {}

    @staticmethod
    def _curl(url, extra):
        # Windows heeft zelf curl; dat gebruikt de certificaten van Windows
        return subprocess.run(["curl.exe", "-fsSL", "--connect-timeout", "10", *extra, url], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=0x08000000, check=True, timeout=600).stdout

    def _get(self, url, head=0):
        """Haalt een klein bestand op, altijd met certificaatcontrole."""
        h = {"User-Agent": "VibeDMX", "Cache-Control": "no-cache"}
        if head: h["Range"] = f"bytes=0-{head}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=8) as r: return r.read(head + 1 if head else 2000000)
        except urllib.error.HTTPError: raise
        except Exception: return self._curl(url, ["-r", f"0-{head}"] if head else [])

    def check_update(self):
        """Vergelijkt met GitHub. Onthoudt de exacte commit, zodat versienummer en .exe altijd bij elkaar horen."""
        res = {"update": False, "current": APP_VERSION, "latest": APP_VERSION, "error": "", "tried": False}
        try:
            try: ref = json.loads(self._get(UPD_API).decode("utf-8"))["sha"]
            except Exception: ref = "main"
            m = re.search(r'APP_VERSION\s*=\s*["\'](v?[\d.]+)["\']', self._get(f"{UPD_RAW}/{ref}/app.py", 400).decode("utf-8", "ignore"))
            if not m: raise ValueError("no version number found")
            self._upd_ref, res["latest"] = ref, m.group(1)
            res["update"] = version_key(m.group(1)) > version_key(APP_VERSION)
            res["tried"] = self._upd_try().get("version") == m.group(1)
        except Exception as e:
            log(f"Update check failed: {type(e).__name__}: {e}")
            res["error"] = "Can't reach GitHub. Check your internet connection."
        return res

    def get_update_state(self): return dict(self._upd)

    def perform_update(self, version=""):
        if self._upd["state"] in ("busy", "restart"): return dict(self._upd)
        if not getattr(sys, "frozen", False):
            self._upd = {"state": "error", "pct": 0, "msg": "You're running from source. Use git pull."}
            return dict(self._upd)
        self._upd = {"state": "busy", "pct": 0, "msg": "Downloading..."}
        threading.Thread(target=self._update_job, args=(version,), daemon=True).start()
        return dict(self._upd)

    def _download(self, url, path):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "VibeDMX"}), timeout=20) as r, open(path, "wb") as f:
                total, got = int(r.headers.get("Content-Length") or 0), 0
                while True:
                    part = r.read(262144)
                    if not part: break
                    f.write(part); got += len(part)
                    if total: self._upd["pct"] = int(got * 100 / total)
            if total and got != total: raise ValueError("download incomplete")
        except (urllib.error.HTTPError, PermissionError, ValueError): raise
        except Exception as e:
            log(f"Downloading the update with Python failed ({type(e).__name__}), trying Windows")
            self._curl(url, ["-o", path])

    def _update_job(self, version):
        exe = sys.executable
        folder, name = os.path.split(exe)
        new = os.path.join(folder, "VibeDMX_update.exe")
        try:
            self._download(f"{UPD_RAW}/{self._upd_ref}/VibeDMX.exe", new)
            # Alleen een compleet programma mag het oude vervangen
            with open(new, "rb") as f:
                ok = f.read(2) == b"MZ"
                f.seek(-4096, 2)
                ok = ok and b"MEI\014\013\012\013\016" in f.read()
            if not ok or os.path.getsize(new) < 1000000: raise ValueError("file is damaged")
            with open(UPD_FILE, "w") as f: json.dump({"version": version}, f)
            q = name.replace("%", "%%")
            bat = os.path.join(folder, "do_update.bat")
            with open(bat, "w", encoding="utf-8", newline="\r\n") as f:
                f.write("\n".join((
                    "@echo off", "chcp 65001 >nul", 'cd /d "%~dp0"', "set n=0", ":wait", "ping -n 3 127.0.0.1 >nul",
                    'if exist "VibeDMX_oud.exe" del /f /q "VibeDMX_oud.exe"',
                    f'ren "{q}" "VibeDMX_oud.exe"', f'if not exist "{q}" goto swap',
                    "set /a n=n+1", "if %n% lss 20 goto wait", "goto run", ":swap",
                    f'ren "VibeDMX_update.exe" "{q}"',
                    f'if not exist "{q}" ren "VibeDMX_oud.exe" "{q}"',
                    ":run", f'start "" "{q}"', 'del "%~f0"', "")))
            # Zonder dit denkt de nieuwe .exe dat hij nog bij de oude hoort en start hij niet
            env = {k: v for k, v in os.environ.items() if not k.upper().startswith("_PYI")}
            env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
            with self._file_lock:
                subprocess.Popen(["cmd", "/c", "do_update.bat"], cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)
                self._upd = {"state": "restart", "pct": 100, "msg": "VibeDMX is restarting..."}
                log(f"Update to {version} is ready")
                time.sleep(1)
                os._exit(0)
        except Exception as e:
            log(f"Update failed: {type(e).__name__}: {e}")
            why = "Can't write to this folder. Move VibeDMX.exe to its own folder, for example in Documents." if isinstance(e, PermissionError) else "Download failed. Try again or download it manually."
            self._upd = {"state": "error", "pct": 0, "msg": why}
            try: os.remove(new)
            except OSError: pass

    def usb_list(self):
        """USB-DMX-interfaces met hun huidige driver, voor Settings."""
        try: return {"list": driver_list(), "error": ""}
        except Exception as e:
            log(f"Listing USB devices: {type(e).__name__}: {e}")
            return {"list": [], "error": "Can't read the USB devices"}

    def usb_driver(self, action, inst):
        if self._drv.get("busy"): return
        self._drv = {"busy": True, "msg": "Click Yes when Windows asks for permission..."}
        threading.Thread(target=self._usb_driver, args=(action, inst), daemon=True).start()

    def usb_driver_state(self): return dict(self._drv)

    def _usb_driver(self, action, inst):
        want, proto = self.want_id, self.want_proto
        try:
            # Eerst loslaten: Windows kan geen driver wisselen terwijl de interface in gebruik is
            self.set_output("", "opendmx"); time.sleep(0.3)
            r = driver_elevated(action, inst)
            log(f"USB driver {action} {inst}: {r}")
            m = re.match(r"USB\\VID_([0-9A-F]{4})&PID_([0-9A-F]{4})", inst, re.I)
            if r.get("ok") and action != "awake" and m:
                want = f"udmx:{'b1' if action == 'install' else 'b0'}:{int(m.group(1), 16)}:{int(m.group(2), 16)}"
                try:
                    import usb.backend.libusb1
                    usb.backend.libusb1._lib_object = None
                except Exception: pass
                _backends.clear()
                time.sleep(2)
            ok = {"install": "Driver installed. The uDMX is connecting again.", "undo": "Driver removed. Windows is using its old driver again.", "awake": "Power saving is off for this interface."}.get(action, "")
            msg = (ok if not r.get("reboot") else "Almost done: restart your PC to finish.") if r.get("ok") else "Not changed: " + str(r.get("error"))
        except Exception as e:
            log(f"USB driver {action}: {type(e).__name__}: {e}")
            r, msg = {"ok": False}, "Something went wrong, see the log"
        self._udmx_be = ""
        if want: self.set_output(want, proto)
        self._drv = {"busy": False, "ok": bool(r.get("ok")), "msg": msg}

    def save_file(self, text, name, kind):
        """Backup of stage opslaan op een plek die de gebruiker kiest."""
        try:
            try: path = file_dialog(True, kind, name)
            except Exception as e:
                # Geen venster mogelijk: dan in de map van VibeDMX, met de plek erbij
                log(f"Save dialog: {type(e).__name__}: {e}")
                path = os.path.join(DATA_DIR, name)
            if not path: return {"ok": False, "cancel": True}
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f: f.write(text)
            os.replace(tmp, path)
            return {"ok": True, "path": path}
        except Exception as e:
            log(f"Saving file: {type(e).__name__}: {e}")
            return {"ok": False, "error": "Can't save there. Choose another folder."}

    def open_file(self, kind):
        try:
            path = file_dialog(False, kind)
            if not path: return {"ok": False, "cancel": True}
            if os.path.getsize(path) > 50000000: raise ValueError("too big")
            with open(path, encoding="utf-8-sig") as f: return {"ok": True, "text": f.read(), "name": os.path.basename(path)}
        except Exception as e:
            log(f"Opening file: {type(e).__name__}: {e}")
            return {"ok": False, "error": "Can't read this file"}

    def keep_copy(self):
        """Huidige gegevens apart zetten voordat een backup ze vervangt."""
        try:
            with self._file_lock:
                with open(os.path.join(DATA_DIR, "before_restore.json"), "w", encoding="utf-8") as f: json.dump(self.data, f, indent=2)
            return True
        except Exception as e:
            log(f"Copy before restore: {type(e).__name__}: {e}")
            return False

    def open_link(self, what):
        try:
            if what == "download": webbrowser.open("https://github.com/luka577/VibeDMX")
            elif what == "folder": os.startfile(DATA_DIR)
            elif what == "log": os.startfile(LOG_FILE)
        except Exception as e: log(f"Opening failed: {type(e).__name__}")

    def spotify_logout(self):
        self.tok, self._api_msg, self.track_title = None, "", "Spotify disconnected"
        try: os.remove(TOK_FILE)
        except OSError: pass

def _close_splash():
    try:
        import pyi_splash
        pyi_splash.close()
    except:
        pass

if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "--usb-driver":
        _close_splash()
        sys.exit(driver_main(sys.argv[2:]))
    b=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
    webview.create_window("VibeDMX Studio",os.path.join(b,"ui.html"),js_api=Api(),width=1180,height=740,background_color="#0f1117")
    webview.start()
