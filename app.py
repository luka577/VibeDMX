APP_VERSION = "v4.56.0"
import array, struct, os, re, sys, io, json, subprocess, time, ctypes, base64, hashlib, secrets, zlib, asyncio, itertools, threading, webbrowser, urllib.request, urllib.error, urllib.parse, webview, serial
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

FILE_KINDS = {"room": ("Room scan or 3D file", "glb;*.gltf;*.obj;*.ply;*.stl;*.las;*.xyz;*.pts;*.zip"), "backup": ("VibeDMX backup", "json"), "stage": ("VibeDMX stage", "vibestage"), "prices": ("Price list", "xlsx;*.csv;*.txt;*.tsv")}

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
    o.lpstrFilter, o.nFilterIndex, o.lpstrDefExt = ctypes.addressof(flt), 1, ext.split(";")[0]
    o.lpstrTitle = ("Save " if save else "Open ") + label
    o.Flags = 0x80000 | 0x8 | 0x4 | 0x800 | (0x2 if save else 0x1000)
    if fn(ctypes.byref(o)): return buf.value
    err = cd.CommDlgExtendedError()
    if err: raise OSError(f"dialog error {err}")
    return ""

# ===== ZAAL: LiDAR-scan of 3D-bestand wordt een wolk van gekleurde punten =====
ROOM_FILE = os.path.join(DATA_DIR, "room.json")
class RoomError(Exception): pass

ROOM_EXT = ("glb", "gltf", "obj", "ply", "stl", "las", "xyz", "pts", "txt", "csv", "zip")
ROOM_MAX = 600000000

class RoomReader:
    """Leest een bestand en geeft (punten n x 3, kleuren n x 3 van 0-255 of None, welke as omhoog wijst)."""
    SAMPLES = 260000
    mesh, cull, turn = [], [], None

    @classmethod
    def read(cls, path):
        cls.mesh, cls.cull, cls.turn = [], [], None; ext = os.path.splitext(path)[1].lower().lstrip(".")
        if ext in ("usdz", "usd", "usdc"): raise RoomError("USDZ can't be opened. In your scan app, export as GLB, OBJ or PLY.")
        if ext == "laz": raise RoomError("LAZ is compressed. Export as LAS, PLY or GLB.")
        if ext == "e57": raise RoomError("E57 can't be opened. Export as PLY, LAS or GLB.")
        if ext not in ROOM_EXT: raise RoomError("This file type can't be opened. Use GLB, OBJ, PLY, STL, LAS or XYZ.")
        if os.path.getsize(path) > ROOM_MAX: raise RoomError("This file is too big (more than 600 MB). Export a smaller one.")
        if ext == "zip": return cls.zipped(path)
        return getattr(cls, {"glb": "gltf", "pts": "xyz", "txt": "xyz", "csv": "xyz"}.get(ext, ext))(path)

    @classmethod
    def zipped(cls, path):
        import zipfile, tempfile, shutil
        tmp = tempfile.mkdtemp(prefix="vibedmx_")
        try:
            with zipfile.ZipFile(path) as z:
                fs = [i for i in z.infolist() if not i.is_dir()]
                if sum(i.file_size for i in fs) > ROOM_MAX: raise RoomError("This file is too big (more than 600 MB). Export a smaller one.")
                got = []
                for i in fs:
                    n = os.path.basename(i.filename.replace("\\", "/")); e = os.path.splitext(n)[1].lower().lstrip(".")
                    if not n or n.startswith(".") or e not in ROOM_EXT + ("mtl", "jpg", "jpeg", "png", "bin") or e == "zip": continue
                    with z.open(i) as s, open(os.path.join(tmp, n), "wb") as d: shutil.copyfileobj(s, d)
                    if e in ("glb", "gltf", "obj", "ply", "stl", "las", "xyz", "pts"): got.append((i.file_size, os.path.join(tmp, n)))
            if not got: raise RoomError("There is no 3D file in this ZIP.")
            return cls.read(max(got)[1])
        finally: shutil.rmtree(tmp, ignore_errors=True)

    @staticmethod
    def image(data):
        if not HAS_PIL: return None
        try:
            im = Image.open(io.BytesIO(data) if isinstance(data, (bytes, bytearray)) else data); im.draft("RGB", (1024, 1024)); im = im.convert("RGB")
            if max(im.size) > 1024: im.thumbnail((1024, 1024))
            return np.asarray(im)
        except Exception: return None

    @classmethod
    def sample(cls, V, F, C=None, UV=None, FT=None, img=None, base=(190, 190, 190), n=None):
        """Verdeelt punten eerlijk over alle vlakken."""
        cls.mesh.append((V, F, C, UV, FT, img, base, cls.cull[len(cls.mesh)] if len(cls.mesh) < len(cls.cull) else False))
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1); area[~np.isfinite(area)] = 0; tot = area.sum()
        if tot <= 0: return V, np.tile(np.array(base, float), (len(V), 1))
        rng = np.random.RandomState(1); n = n or cls.SAMPLES; i = np.searchsorted(np.cumsum(area) / tot, rng.rand(n)).clip(0, len(F) - 1)
        r1, r2 = np.sqrt(rng.rand(n)), rng.rand(n); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1); mix = lambda A, T: (A[T[i]] * w[:, :, None]).sum(1)
        P = mix(V, F)
        if img is not None and UV is not None:
            uv = mix(UV, F if FT is None else FT) % 1.0; h, k = img.shape[:2]
            return P, img[(uv[:, 1] * (h - 1)).astype(int), (uv[:, 0] * (k - 1)).astype(int)].astype(float)
        return P, mix(C, F) if C is not None else np.tile(np.array(base, float), (n, 1))

    @classmethod
    def join(cls, parts):
        """Voegt losse stukken samen, elk met punten naar rato van de grootte."""
        area = [float(np.linalg.norm(np.cross(p[0][p[1][:, 1]] - p[0][p[1][:, 0]], p[0][p[1][:, 2]] - p[0][p[1][:, 0]]), axis=1).sum()) for p in parts]; tot = sum(area)
        if not parts or not tot > 0: raise RoomError("There are no surfaces in this file.")
        if cls.cull: cls.cull = [k for k, a in zip(cls.cull, area) if a > 0]
        out = [cls.sample(*p, n=max(3, int(cls.SAMPLES * a / tot))) for p, a in zip(parts, area) if a > 0]
        return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])

    @classmethod
    def obj(cls, path):
        V, C, T, G, cur, mats, d = [], [], [], {}, "", {}, os.path.dirname(path)
        with open(path, encoding="utf-8", errors="ignore") as f:
            for ln in f:
                if ln.startswith("v "):
                    q = ln.split(); V.append((float(q[1]), float(q[2]), float(q[3])))
                    if len(q) >= 7: C.append((float(q[4]), float(q[5]), float(q[6])))
                elif ln.startswith("vt "): q = ln.split(); T.append((float(q[1]), 1 - float(q[2])))
                elif ln.startswith("f "):
                    q = [x.split("/") for x in ln.split()[1:]]; I = [int(x[0]) for x in q]; J = [int(x[1]) if len(x) > 1 and x[1] else 0 for x in q]; g = G.setdefault(cur, ([], []))
                    I = [x - 1 if x > 0 else len(V) + x for x in I]; J = [x - 1 if x > 0 else (len(T) + x if x else 0) for x in J]
                    for k in range(1, len(I) - 1): g[0].append((I[0], I[k], I[k + 1])); g[1].append((J[0], J[k], J[k + 1]))
                elif ln.startswith("usemtl"): cur = ln[6:].strip()
                elif ln.startswith("mtllib"): mats.update(cls.mtl(os.path.join(d, os.path.basename(ln[6:].strip().replace("\\", "/")))))
        if not V: raise RoomError("There are no points in this file.")
        V = np.array(V, float); C = np.array(C, float) * (255 if C and max(max(c) for c in C[:5000]) <= 1.001 else 1) if len(C) == len(V) else None
        if not G: return V, C, "y"
        T = np.array(T, float) if T else None; parts = []
        for k, (F, FT) in G.items():
            F = np.array(F); F = F.clip(0, len(V) - 1); base, img = mats.get(k, ((190, 190, 190), None)); ok = T is not None and img is not None
            parts.append((V, F, C, T if ok else None, np.array(FT).clip(0, len(T) - 1) if ok else None, img if ok else None, base))
        P, K = cls.join(parts); return P, K, "y"

    @classmethod
    def mtl(cls, path):
        out, cur = {}, None
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                for ln in f:
                    q = ln.split()
                    if not q: continue
                    if q[0] == "newmtl": cur = ln[ln.index("newmtl") + 6:].strip(); out[cur] = ((190, 190, 190), None)
                    elif q[0] == "Kd" and cur is not None: out[cur] = (tuple(float(x) * 255 for x in q[1:4]), out[cur][1])
                    elif q[0] == "map_Kd" and cur is not None: out[cur] = (out[cur][0], cls.image(os.path.join(os.path.dirname(path), os.path.basename(q[-1].replace("\\", "/")))))
        except (OSError, ValueError): pass
        return out

    @classmethod
    def stl(cls, path):
        with open(path, "rb") as f: b = f.read()
        n = int.from_bytes(b[80:84], "little") if len(b) >= 84 else 0
        if n and len(b) >= 84 + n * 50: V = np.frombuffer(b, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["v"].reshape(-1, 3).astype(float)
        else: V = np.array([x.split()[1:4] for x in b.decode("ascii", "ignore").splitlines() if x.strip().startswith("vertex")], float)
        if len(V) < 3: raise RoomError("There are no surfaces in this file.")
        P, K = cls.sample(V, np.arange(len(V) // 3 * 3).reshape(-1, 3)); return P, K, "z"

    @classmethod
    def ply(cls, path):
        ty = {"char": "i1", "int8": "i1", "uchar": "u1", "uint8": "u1", "short": "i2", "int16": "i2", "ushort": "u2", "uint16": "u2", "int": "i4", "int32": "i4", "uint": "u4", "uint32": "u4", "float": "f4", "float32": "f4", "double": "f8", "float64": "f8"}
        with open(path, "rb") as f:
            if f.readline().strip() != b"ply": raise RoomError("This is not a valid PLY file.")
            els, fmt = [], ""
            while True:
                ln = f.readline()
                if not ln: raise RoomError("This is not a valid PLY file.")
                q = ln.decode("ascii", "ignore").split()
                if not q: continue
                if q[0] == "format": fmt = q[1]
                elif q[0] == "element": els.append((q[1], int(q[2]), []))
                elif q[0] == "property": els[-1][2].append(q[1:])
                elif q[0] == "end_header": break
            en = ">" if "big" in fmt else "<"; vert = face = None
            for name, n, pr in els:
                lst = [p for p in pr if p[0] == "list"]
                if fmt == "ascii":
                    rows = [f.readline().split() for _ in range(n)]
                    if name == "vertex": A = np.array(rows, float); vert = {p[-1]: A[:, i] for i, p in enumerate(pr)}
                    elif name == "face" and lst: face = [(r[1], r[k], r[k + 1]) for r in rows if len(r) > 3 for k in range(2, int(r[0]))]; face = np.array(face, float).astype(int) if face else None
                elif not lst:
                    dt = np.dtype([(p[-1], en + ty[p[0]]) for p in pr]); raw = f.read(dt.itemsize * n); A = np.frombuffer(raw, dt, len(raw) // dt.itemsize)
                    if name == "vertex": vert = {k: A[k].astype(float) for k in dt.names}
                elif name == "face" and n:
                    # bijna altijd driehoeken: dan in een keer
                    dt = np.dtype([x for i, p in enumerate(pr) for x in ([("n%d" % i, en + ty[p[1]]), ("l%d" % i, en + ty[p[2]], 3 if p[-1].startswith("vert") else 6)] if p[0] == "list" else [("s%d" % i, en + ty[p[0]])])]); raw = f.read(dt.itemsize * n); A = np.frombuffer(raw, dt, len(raw) // dt.itemsize); k = next(i for i, p in enumerate(pr) if p[0] == "list")
                    if len(A) and (A["n%d" % k] == 3).all(): face = A["l%d" % k].astype(int)
                    break
                else: break
        if not vert or "x" not in vert: raise RoomError("There are no points in this file.")
        V = np.stack([vert["x"], vert["y"], vert["z"]], 1); C = None
        for ks in (("red", "green", "blue"), ("r", "g", "b"), ("diffuse_red", "diffuse_green", "diffuse_blue")):
            if ks[0] in vert: C = np.stack([vert[k] for k in ks], 1); C = C * 255 if C.max() <= 1.001 else C / 257 if C.max() > 255 else C; break
        if C is None and "f_dc_0" in vert: C = (0.5 + 0.2821 * np.stack([vert["f_dc_%d" % k] for k in range(3)], 1)).clip(0, 1) * 255
        if face is not None and len(face): P, K = cls.sample(V, face.clip(0, len(V) - 1), C); return P, K, "z"
        return V, C, "z"

    @classmethod
    def xyz(cls, path):
        rows, w = [], 0
        with open(path, encoding="utf-8", errors="ignore") as f:
            for ln in f:
                q = ln.replace(",", " ").replace(";", " ").split()
                if len(q) < 3: continue
                try: r = [float(x) for x in q[:7]]
                except ValueError: continue
                if not w: w = len(r)
                if len(r) == w: rows.append(r)
                if len(rows) > 12000000: break
        if len(rows) < 50: raise RoomError("There are no points in this file.")
        A = np.array(rows); C = A[:, 4:7] if w >= 7 else A[:, 3:6] if w >= 6 else None
        if C is not None: C = C * 255 if 0 <= C.min() and C.max() <= 1.001 else C if C.min() >= 0 and C.max() <= 255 else None
        return A[:, :3], C, "z"

    @classmethod
    def las(cls, path):
        with open(path, "rb") as f:
            h = f.read(375)
            if h[:4] != b"LASF": raise RoomError("This is not a valid LAS file.")
            u = lambda o, n: int.from_bytes(h[o:o + n], "little"); fm, rl = h[104], u(105, 2)
            if fm & 0x80: raise RoomError("LAZ is compressed. Export as LAS, PLY or GLB.")
            n = u(107, 4) or (u(247, 8) if h[25] >= 4 else 0); S = np.frombuffer(h, "<f8", 6, 131); f.seek(u(96, 4)); raw = np.frombuffer(f.read(rl * n), np.uint8); raw = raw[:len(raw) // rl * rl].reshape(-1, rl)
        if len(raw) > 4000000: raw = raw[::len(raw) // 4000000 + 1]
        if not len(raw): raise RoomError("There are no points in this file.")
        V = np.ascontiguousarray(raw[:, :12]).view("<i4").astype(float) * S[:3] + S[3:6]; o = {2: 20, 3: 28, 5: 28, 7: 30, 8: 30, 10: 30}.get(fm); C = None
        if o and rl >= o + 6: C = np.ascontiguousarray(raw[:, o:o + 6]).view("<u2").astype(float); C = C / 257 if C.max() > 255 else C; C = C if C.max() > 0 else None
        return V, C, "z"

    @classmethod
    def gltf(cls, path):
        with open(path, "rb") as f: b = f.read()
        d, blob = os.path.dirname(path), None
        if b[:4] == b"glTF":
            p, js = 12, None
            while p + 8 <= len(b):
                n, t = int.from_bytes(b[p:p + 4], "little"), b[p + 4:p + 8]
                if t == b"JSON": js = b[p + 8:p + 8 + n]
                elif t == b"BIN\0" and blob is None: blob = b[p + 8:p + 8 + n]
                p += 8 + n
            g = json.loads(js.decode("utf-8"))
        else: g = json.loads(b.decode("utf-8"))
        try: cls.turn = int((g.get("asset", {}).get("extras") or {}).get("vibedmx_turn")) % 360
        except (TypeError, ValueError, AttributeError): pass
        if any("draco" in x or "meshopt" in x for x in g.get("extensionsRequired", [])): raise RoomError("This GLB is compressed. Export without compression, or as OBJ or PLY.")
        def uri(s):
            if s.startswith("data:"): return base64.b64decode(s.split(",", 1)[1])
            with open(os.path.join(d, os.path.basename(urllib.parse.unquote(s).replace("\\", "/"))), "rb") as f: return f.read()
        buf = [uri(x["uri"]) if "uri" in x else blob for x in g.get("buffers", [])]
        def view(i): v = g["bufferViews"][i]; o = v.get("byteOffset", 0); return buf[v["buffer"]][o:o + v["byteLength"]], v.get("byteStride", 0)
        def acc(i):
            a = g["accessors"][i]; dt = np.dtype({5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]); k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; n = a["count"]
            if "bufferView" not in a: return np.zeros((n, k))
            raw, st = view(a["bufferView"]); raw = raw[a.get("byteOffset", 0):]; sz = dt.itemsize * k; st = st or sz
            A = np.lib.stride_tricks.as_strided(np.frombuffer(raw, np.uint8), (n, sz), (st, 1)) if len(raw) >= st * (n - 1) + sz else np.zeros((n, sz), np.uint8)
            A = np.ascontiguousarray(A).view(dt).reshape(n, k).astype(float)
            return A / np.iinfo(dt).max if a.get("normalized") and dt.kind in "iu" else A
        mats, parts, pts = {}, [], []
        def mat(i):
            if i not in mats:
                m = g.get("materials", [])[i] if i is not None else {}; q = m.get("pbrMetallicRoughness", {}); img = None; t = q.get("baseColorTexture")
                if t is not None:
                    s = g["textures"][t["index"]].get("source")
                    if s is not None: x = g["images"][s]; img = cls.image(view(x["bufferView"])[0] if "bufferView" in x else uri(x["uri"]))
                mats[i] = (tuple(255 * max(0, c) ** (1 / 2.2) for c in q.get("baseColorFactor", [.5, .5, .5])[:3]), img)
            return mats[i]
        def walk(i, M, depth=0):
            n = g["nodes"][i]
            if "matrix" in n: L = np.array(n["matrix"], float).reshape(4, 4).T
            else:
                x, y, z, w = n.get("rotation", [0, 0, 0, 1]); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
                L = np.eye(4); L[:3, :3] = R * np.array(n.get("scale", [1, 1, 1])); L[:3, 3] = n.get("translation", [0, 0, 0])
            M = M @ L
            if "mesh" in n:
                for p in g["meshes"][n["mesh"]]["primitives"]:
                    if "POSITION" not in p.get("attributes", {}): continue
                    at = p["attributes"]; V = acc(at["POSITION"]) @ M[:3, :3].T + M[:3, 3]; C = acc(at["COLOR_0"])[:, :3] * 255 if "COLOR_0" in at else None
                    if C is not None and C.max() > 256: C = C / 255
                    if p.get("mode", 4) == 0: pts.append((V, C if C is not None else np.full((len(V), 3), 190.0))); continue
                    if p.get("mode", 4) != 4: continue
                    F = acc(p["indices"]).astype(int).ravel() if "indices" in p else np.arange(len(V)); F = F[:len(F) // 3 * 3].reshape(-1, 3).clip(0, len(V) - 1); base, img = mat(p.get("material"))
                    if len(F): cls.cull.append(not (g.get("materials", [])[p["material"]] if p.get("material") is not None else {}).get("doubleSided", False)); F = F[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else F; parts.append((V, F, C, acc(at["TEXCOORD_0"]) if img is not None and "TEXCOORD_0" in at else None, None, img if "TEXCOORD_0" in at else None, base))
            if depth < 60:
                for k in n.get("children", []): walk(k, M, depth + 1)
        sc = g.get("scenes") or [{}]; roots = sc[g.get("scene", 0)].get("nodes")
        if roots is None: kids = {k for n in g.get("nodes", []) for k in n.get("children", [])}; roots = [i for i in range(len(g.get("nodes", []))) if i not in kids]
        for i in roots: walk(i, np.eye(4))
        if parts: P, K = cls.join(parts)
        elif pts: P, K = np.concatenate([p[0] for p in pts]), np.concatenate([p[1] for p in pts])
        else: raise RoomError("There are no surfaces in this file.")
        return P, K, "y"

def room_mesh(parts, M, limit=100000):
    """Dezelfde zaal als driehoeken, met plaatjes. M = hoe room_build de zaal heeft rechtgezet."""
    parts = [p for p in parts if len(p[1])]; tot = sum(len(p[1]) for p in parts)
    if not tot: return None
    big = tot > limit; tex, pos, col, uvs, groups, at = [], [], [], [], [], 0
    A, t = M[:3, :3], M[:3, 3]; flip = np.linalg.det(A) < 0
    def b64(a): return base64.b64encode(a.tobytes()).decode()
    def pick(uv, img): uv = np.nan_to_num(uv) % 1.0; h, w = img.shape[:2]; return img[(uv[:, 1] * (h - 1)).astype(int), (uv[:, 0] * (w - 1)).astype(int)].astype(float)
    if big: ext = np.max([np.ptp(p[0][p[1].ravel()] @ A.T, axis=0).max() for p in parts])
    grid = 0.03
    while big:
        n, todo = 0, []
        for V, F, C, UV, FT, img, base, cull in parts:
            W = V @ A.T + t; I = np.round(W / grid).astype(np.int64); I -= I.min(0); D = I.max(0) + 1; u, first, inv = np.unique((I[:, 0] * D[1] + I[:, 1]) * D[2] + I[:, 2], return_index=True, return_inverse=True); G = inv.ravel()[F]
            k = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2]); _, one = np.unique(np.sort(G[k], 1), axis=0, return_index=True); k = np.flatnonzero(k)[one]; n += len(k); todo.append((W, G[k], F[k], k, first, inv.ravel(), len(u)))
        if n <= limit or grid > 1: break
        grid *= max(1.12, (n / limit) ** 0.5)
    for i, (V, F, C, UV, FT, img, base, cull) in enumerate(parts):
        T = -1; uv = UV[F if FT is None else FT] if img is not None and UV is not None else None
        if big:
            W, G, Fo, k, first, inv, m = todo[i]; cnt = np.maximum(1, np.bincount(inv, minlength=m)); mean = np.stack([np.bincount(inv, W[:, a], m) / cnt for a in range(3)], 1); P = mean[G].reshape(-1, 3)
            K = pick(uv[k].reshape(-1, 2), img) if uv is not None else C[Fo].reshape(-1, 3) if C is not None else None; uv = None
        else:
            P = V[F].reshape(-1, 3) @ A.T + t; K = C[F].reshape(-1, 3) if C is not None else None
            if uv is not None:
                uv = np.nan_to_num(uv.reshape(-1, 2))
                if len(tex) < 24:
                    im = Image.fromarray(img); s = [2 ** int(np.clip(np.round(np.log2(x)), 3, 10)) for x in im.size]; im = im.resize(s); o = io.BytesIO(); im.save(o, "JPEG", quality=84); T = len(tex); tex.append("data:image/jpeg;base64," + base64.b64encode(o.getvalue()).decode()); K = np.full((len(P), 3), 255.0)
                else: K = pick(uv, img); uv = None
        if K is None: K = np.tile(np.array(base[:3], float), (len(P), 1))
        ok = np.isfinite(P).all(1).reshape(-1, 3).all(1).repeat(3); P, K = P[ok], K[ok]; uv = uv[ok] if uv is not None else np.zeros((len(P), 2))
        if flip: j = np.arange(len(P)).reshape(-1, 3)[:, [0, 2, 1]].ravel(); P, K, uv = P[j], K[j], uv[j]
        if not len(P): continue
        pos.append(P); col.append(K); uvs.append(uv); groups.append({"s": at, "n": len(P), "t": T, "k": int(cull)}); at += len(P)
    if not at: return None
    P = np.concatenate(pos); q = float(min(500.0, 32000.0 / max(1.0, np.abs(P).max())))
    d = {"n": at // 3, "q": q, "p": b64(np.round(P * q).astype("<i2")), "c": b64(np.concatenate(col).clip(0, 255).round().astype(np.uint8)), "g": groups, "x": tex}
    if tex: d["u"] = b64(np.concatenate(uvs).astype("<f4"))
    return d

def room_build(P, C, up, count=20000, parts=None):
    """Zet de zaal recht: vloer op 0, muren langs de assen, in meters. Houdt ongeveer 'count' punten over."""
    ok = np.isfinite(P).all(1); P = P[ok]; C = C[ok] if C is not None else None
    Q = np.concatenate([np.zeros((1, 3)), np.eye(3)]); mv = lambda f: (f(P), f(Q))
    if len(P) < 50: raise RoomError("There are no points in this file.")
    if len(P) > 1500000: k = np.random.RandomState(2).choice(len(P), 1500000, False); P = P[k]; C = C[k] if C is not None else None
    lo, hi = np.percentile(P, [0.3, 99.7], axis=0); m = (hi - lo) * 0.04 + 1e-9; k = ((P >= lo - m) & (P <= hi + m)).all(1); P = P[k]; C = C[k] if C is not None else None
    lo, hi = P.min(0), P.max(0); ext = hi - lo
    if (ext <= 0).sum() > 1: raise RoomError("This file is flat, there is no room in it.")
    # omhoog = de as waarlangs veel punten in een paar platte lagen zitten, en waar de zaal het laagst is
    def flat(a): h = np.histogram(P[:, a], 80)[0]; return np.sort(h)[-4:].sum() / len(P)
    s = [flat(a) * (ext.max() / max(ext[a], 1e-9)) ** 0.5 for a in range(3)]; s[{"y": 1, "z": 2}[up]] *= 1.6; a = int(np.argmax([s[0] * 0.6, s[1], s[2]]))
    ax = {0: lambda q: np.stack([-q[:, 1], q[:, 0], q[:, 2]], 1), 1: lambda q: q, 2: lambda q: np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)}[a]; P, Q = mv(ax); m0 = P.min(0); P, Q = mv(lambda q: q - m0)
    L = max(np.ptp(P[:, 0]), np.ptp(P[:, 2])); sc = 0.001 if L > 1500 else 0.01 if L > 150 else 1.0; P, Q = mv(lambda q: q * sc)
    # vloer: de drukste laag onderin
    y = P[:, 1]; H = np.ptp(y); h, e = np.histogram(y, max(20, min(400, int(H / 0.05) + 1))); low = max(1, int(len(h) * 0.3)); f = int(np.argmax(h[:low])); lv = np.array([0, (e[f] + e[f + 1]) / 2, 0]); P, Q = mv(lambda q: q - lv)
    k = P[:, 1] > -0.25; P = P[k]; C = C[k] if C is not None else None
    q = P[::max(1, len(P) // 20000)]; best = None
    for g in range(0, 90):
        c, s_ = np.cos(np.radians(g)), np.sin(np.radians(g)); x, z = q[:, 0] * c + q[:, 2] * s_, -q[:, 0] * s_ + q[:, 2] * c; w = np.ptp(np.percentile(x, [1, 99])) * np.ptp(np.percentile(z, [1, 99]))
        if best is None or w < best[0] * 0.995: best = (w, c, s_)
    _, c, s_ = best; P, Q = mv(lambda q: np.stack([q[:, 0] * c + q[:, 2] * s_, q[:, 1], -q[:, 0] * s_ + q[:, 2] * c], 1))
    if np.ptp(P[:, 0]) < np.ptp(P[:, 2]) * 0.999: P, Q = mv(lambda q: np.stack([q[:, 2], q[:, 1], -q[:, 0]], 1))
    lo, hi = np.percentile(P, 0.5, axis=0), np.percentile(P, 99.5, axis=0); cc = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2]); P, Q = mv(lambda q: q - cc)
    if C is None: C = np.full((len(P), 3), 170.0)
    C = C.clip(0, 255)
    # gelijkmatig uitdunnen met blokjes
    a_, b_ = 0.01, float(np.ptp(P, axis=0).max()); best = None
    for _ in range(18):
        v = (a_ * b_) ** 0.5; I = np.floor((P - P.min(0)) / v).astype(np.int64); M = int(I.max()) + 1; u, inv = np.unique((I[:, 0] * M + I[:, 1]) * M + I[:, 2], return_inverse=True)
        if len(u) > count: a_ = v
        else: b_, best = v, (inv.ravel(), len(u), v)
        if best and best[1] > count * 0.85: break
    inv, n, v = best; w = np.bincount(inv, minlength=n); avg = lambda A: np.stack([np.bincount(inv, A[:, i], n) / w for i in range(3)], 1); P, C = avg(P), avg(C)
    size = [float(hi[0] - lo[0]), float(np.percentile(P[:, 1], 99.5)), float(hi[2] - lo[2])]
    mesh = None
    if parts:
        M = np.eye(4); M[:3, 3] = Q[0]; M[:3, :3] = (Q[1:] - Q[0]).T
        try: mesh = room_mesh(parts, M)
        except Exception as e: log(f"Room surfaces: {type(e).__name__}: {e}")
    return {"m": mesh, "n": int(n), "v": round(float(v), 3), "w": round(size[0], 2), "h": round(size[1], 2), "d": round(size[2], 2),
            "p": base64.b64encode(np.round(P * 200).clip(-32000, 32000).astype("<i2").tobytes()).decode(), "c": base64.b64encode(np.round(C).astype(np.uint8).tobytes()).decode()}

# ===== IPAD: kleine server op je eigen wifi, alleen aan als je hem zelf aanzet, met pincode =====
def qr_matrix(text):
    """QR-code (foutniveau L, versie 3 t/m 5) als lijst rijen met 0/1."""
    b = text.encode(); ver, dc, ec = next(v for v in ((3, 55, 15), (4, 80, 20), (5, 108, 26)) if len(b) + 2 <= v[1]); n = 17 + 4 * ver
    bits = "0100" + format(len(b), "08b") + "".join(format(x, "08b") for x in b) + "0000"; bits += "0" * (-len(bits) % 8)
    D = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)][:dc]; k = 0
    while len(D) < dc: D.append((0xEC, 0x11)[k % 2]); k += 1
    E, L, x = [0] * 512, [0] * 256, 1
    for i in range(255):
        E[i] = x; L[x] = i; x <<= 1
        if x > 255: x ^= 0x11D
    for i in range(255, 512): E[i] = E[i - 255]
    mul = lambda p, q: E[L[p] + L[q]] if p and q else 0
    G = [1]
    for i in range(ec):
        H = [0] * (len(G) + 1)
        for j, c in enumerate(G): H[j] ^= c; H[j + 1] ^= mul(c, E[i])
        G = H
    R = D + [0] * ec
    for i in range(dc):
        c = R[i]
        if c:
            for j, g in enumerate(G): R[i + j] ^= mul(g, c)
    S = "".join(format(v, "08b") for v in D + R[dc:]) + "0" * 7
    M = [[None] * n for _ in range(n)]
    def put(r, c, v):
        if 0 <= r < n and 0 <= c < n: M[r][c] = v
    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8): put(r0 + r, c0 + c, int(0 <= r <= 6 and 0 <= c <= 6 and (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4))))
    p = n - 7
    for r in range(-2, 3):
        for c in range(-2, 3): M[p + r][p + c] = int(max(abs(r), abs(c)) != 1)
    for i in range(8, n - 8): M[6][i] = M[i][6] = 1 - i % 2
    f = 0b01000 << 10; g = f
    for i in range(14, 9, -1):
        if g >> i & 1: g ^= 0b10100110111 << (i - 10)
    f = (f | g) ^ 0b101010000010010; F = [f >> i & 1 for i in range(15)]
    for i in range(15):
        v = F[i]; M[i if i < 6 else i + 1 if i < 8 else n - 15 + i][8] = v; M[8][n - 1 - i if i < 8 else 15 - i if i < 9 else 14 - i] = v
    M[n - 8][8] = 1; i, up, c = 0, True, n - 1
    while c > 0:
        if c == 6: c -= 1
        for r in (range(n - 1, -1, -1) if up else range(n)):
            for q in (c, c - 1):
                if M[r][q] is None: M[r][q] = int(S[i]) ^ int((r + q) % 2 == 0) if i < len(S) else int((r + q) % 2 == 0); i += 1
        up = not up; c -= 2
    return M

class Remote:
    PORTS, MAXCMD = (8088, 8089, 8090, 18088), 400
    def __init__(self):
        self.srv, self.port, self.pin, self.tokens, self.bad, self.cmds, self.last = None, 0, "", {}, {}, [], {}
        self.cond, self.state, self.rev, self.n, self.err = threading.Condition(), ["{}", "{}"], [0, 0], 0, ""

    @staticmethod
    def addresses():
        import socket
        out = []
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("192.0.2.1", 9)); out.append(s.getsockname()[0]); s.close()
        except OSError: pass
        try: out += socket.gethostbyname_ex(socket.gethostname())[2]
        except OSError: pass
        return [a for a in dict.fromkeys(out) if Remote.home(a) and not a.startswith("127.")]

    @staticmethod
    def home(a):
        """Alleen adressen van een eigen netwerk mogen erin."""
        try: p = [int(x) for x in a.split(".")]
        except ValueError: return False
        return len(p) == 4 and (p[0] in (10, 127) or (p[0] == 192 and p[1] == 168) or (p[0] == 172 and 16 <= p[1] <= 31) or (p[0] == 169 and p[1] == 254))

    def start(self):
        if self.srv: return True
        from http.server import ThreadingHTTPServer
        me = self; self.pin = "%06d" % secrets.randbelow(1000000); self.tokens, self.bad, self.cmds, self.err, self.last = {}, {}, [], "", {}
        class Server(ThreadingHTTPServer):
            daemon_threads, allow_reuse_address = True, os.name != "nt"
            def handle_error(self, *a): pass
        class Handler(RemoteHandler): remote = me
        for p in self.PORTS:
            try: self.srv = Server(("0.0.0.0", p), Handler); self.port = p; break
            except OSError: continue
        if not self.srv: self.err = "No free port found. Restart your computer and try again."; return False
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.3}, daemon=True).start(); log("iPad control on, port %d" % self.port)
        return True

    def stop(self):
        s, self.srv = self.srv, None; self.tokens, self.cmds, self.pin = {}, [], ""
        with self.cond: self.cond.notify_all()
        if s: threading.Thread(target=lambda: (s.shutdown(), s.server_close()), daemon=True).start(); log("iPad control off")

    def info(self):
        if not self.srv: return {"on": False, "err": self.err}
        a = self.addresses(); url = "http://%s:%d/" % (a[0], self.port) if a else ""; now = time.time()
        return {"on": True, "pin": self.pin, "url": url, "more": ["http://%s:%d/" % (x, self.port) for x in a[1:4]], "qr": ["".join(map(str, r)) for r in qr_matrix(url + "#" + self.pin)] if url else [], "n": sum(now - t < 20 for t in self.tokens.values())}

    def login(self, ip, pin):
        """Geeft een sleutel, '' bij een foute pin, of None als er te vaak is geraden."""
        now = time.time()
        with self.cond:
            b = [t for t in self.bad.get(ip, []) if now - t < 120]; al = sum(len([t for t in v if now - t < 120]) for v in self.bad.values())
            if len(b) >= 5 or al >= 20: return None
            if not self.pin or not secrets.compare_digest(str(pin).encode(), self.pin.encode()): self.bad[ip] = b + [now]; return ""
            if len(self.tokens) >= 8: del self.tokens[min(self.tokens, key=self.tokens.get)]
            k = secrets.token_urlsafe(24); self.tokens[k] = now; return k

    def ok(self, k):
        if self.srv and k and k in self.tokens: self.tokens[k] = time.time(); return True
        return False

    def add(self, L, key="", n=0):
        with self.cond:
            if n:
                if n <= self.last.get(key, 0): return
                self.last[key] = n
            self.cmds = (self.cmds + [c for c in L if isinstance(c, dict)])[-self.MAXCMD:]

    def sync(self, st, lv):
        """De app geeft zijn stand door en haalt de opdrachten op."""
        with self.cond:
            for i, v in enumerate((st, lv)):
                if v: self.state[i] = v; self.rev[i] += 1
            if st or lv: self.cond.notify_all()
            c, self.cmds = self.cmds, []
        return {"c": c, "on": bool(self.srv), "n": sum(time.time() - t < 20 for t in self.tokens.values()) if self.tokens else 0}

    def wait(self, a, b):
        end = time.time() + 8
        with self.cond:
            while self.srv and self.rev == [a, b] and time.time() < end: self.cond.wait(max(0.01, end - time.time()))
            r = list(self.rev); return '{"r":%s%s%s}' % (json.dumps(r), ',"s":' + self.state[0] if r[0] != a else "", ',"l":' + self.state[1] if r[1] != b else "")

class RemoteHandler(BaseHTTPRequestHandler):
    remote, protocol_version, timeout, server_version, sys_version = None, "HTTP/1.1", 30, "VibeDMX", ""
    def log_message(self, *a): pass

    def send(self, code, body, kind="application/json", frame=False):
        b = body.encode("utf-8"); self.send_response(code)
        for k, v in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "SAMEORIGIN" if frame else "DENY"), ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors %s" % ("'self'" if frame else "'none'"))): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def fine(self):
        """Eigen netwerk, en rechtstreeks via het adres van deze computer (dus niet via een andere website)."""
        h = self.headers.get("Host", ""); ip = h.rsplit(":", 1)[0]; o = self.headers.get("Origin")
        if self.remote.home(self.client_address[0]) and self.remote.home(ip) and h == "%s:%d" % (ip, self.remote.port) and (o is None or o == "http://" + h): return True
        self.close_connection = True; self.send(403, '{"e":"no"}'); return False

    def do_GET(self):
        if not self.fine(): return
        u = urllib.parse.urlparse(self.path)
        if u.path == "/": return self.send(200, REMOTE_HTML, "text/html")
        if u.path == "/3d":
            try:
                with open(os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "ui.html"), encoding="utf-8") as f: h = f.read()
            except OSError: return self.send(404, "{}")
            i = h.rindex("</body>"); return self.send(200, h[:i].replace("<head>", "<head><script>window.NOINTRO=1;</script>", 1) + "<script>" + VIEW3D_JS + "</script>" + h[i:], "text/html", True)
        if u.path == "/room":
            if not self.remote.ok(self.headers.get("X-Key")): return self.send(401, '{"e":"pin"}')
            try:
                with open(ROOM_FILE, encoding="utf-8") as f: return self.send(200, f.read())
            except OSError: return self.send(404, "{}")
        if u.path == "/s":
            if not self.remote.ok(self.headers.get("X-Key")): return self.send(401, '{"e":"pin"}')
            q = urllib.parse.parse_qs(u.query)
            try: a, b = int(q["a"][0]), int(q["b"][0])
            except (KeyError, ValueError): a = b = -1
            return self.send(200, self.remote.wait(a, b))
        self.send(404, '{"e":"no"}')

    def do_POST(self):
        if not self.fine(): return
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: n = -1
        if not 0 <= n <= 60000: self.close_connection = True; return self.send(413, '{"e":"big"}')
        try: d = json.loads(self.rfile.read(n).decode("utf-8"))
        except ValueError: return self.send(400, '{"e":"bad"}')
        if self.path == "/login":
            k = self.remote.login(self.client_address[0], d.get("pin", "") if isinstance(d, dict) else "")
            return self.send(200, json.dumps({"k": k})) if k else self.send(429 if k is None else 401, '{"e":"%s"}' % ("wait" if k is None else "pin"))
        if self.path == "/c":
            if not self.remote.ok(self.headers.get("X-Key")): return self.send(401, '{"e":"pin"}')
            if isinstance(d, list): d = {"c": d}
            if isinstance(d, dict) and isinstance(d.get("c"), list): self.remote.add(d["c"][:200], self.headers.get("X-Key"), d["n"] if type(d.get("n")) is int else 0)
            return self.send(200, "{}")
        self.send(404, '{"e":"no"}')

VIEW3D_JS = r'''/* 3D-beeld op de iPad: dezelfde tekencode als de app, maar alleen het beeld en eigen vingerbediening */
(function(){var I=document.getElementById("intro");if(I)I.style.display="none";var cv=document.getElementById("stageCv"),st=document.createElement("style"),lay=document.createElement("div"),D0=Math.max(1,window.devicePixelRatio||1),K=Math.min(1.25,D0),P=window.parent,on=false,types="",F={},drag=null,last=0;
st.textContent="html,body{margin:0;height:100%;overflow:hidden;background:#0b0f19}body>*{display:none !important}body>#v3,body>#v3l{display:block !important}#v3{position:fixed;left:0;top:0;width:100%;height:100%}#v3l{position:fixed;left:0;top:0;right:0;bottom:0;touch-action:none;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}";document.head.appendChild(st);
/* het canvas hoort nu rechtstreeks bij de pagina */
document.body.appendChild(cv);cv.style.cssText="";cv.className="";lay.id="v3l";document.body.appendChild(lay);cv.id="v3";var by=document.getElementById;document.getElementById=function(i){return i==="stageCv"?cv:by.call(document,i);};
var ls=function(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v);}catch(e){}return null;},ql=-1,pf0=pfScale,sn0=stNames,raw=false,sD="",sL="",sS="";PF.l=clamp(parseInt(ls("v3l"),10)||0,0,3);if(ls("v3l")===null)PF.l=1;
pfScale=function(){return Math.max(0.65,pf0());};
stNames=function(c){var q=K*1.1;S3.nm.forEach(function(n){n.x/=q;n.y/=q;});raw=true;c.save();c.scale(q,q);try{sn0(c);}finally{c.restore();raw=false;}};
function noF(){return !Object.keys(F).length;}PF.busy=function(){return !noF();};PF.rs=function(){stResize();};
stResize=function(){if(S3.dirty&&noF())PF.hd=false;var lv=PF.hd?0:PF.l;if(ql!==lv&&noF()){ql=lv;K=Math.min(D0,[1.5,1.25,1,0.85][ql]);if(!PF.hd&&!(PF.fix>=0))ls("v3l",ql);}var w=Math.round(window.innerWidth*K),h=Math.round(window.innerHeight*K);if(w<50||h<50)return;if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;S3.w=w;S3.h=h;S3.dirty=true;}};stActive=function(){return on;};stPanel=function(){};stVals=function(){};updateSwatches=function(){};handles=function(){return [];};save=function(){};push=function(){};
var c=cv.getContext("2d"),ft=c.fillText;c.fillText=function(t,x,y){if(raw){ft.call(this,t,x,y);return;}this.save();this.translate(x,y);this.scale(K*1.1,K*1.1);ft.call(this,t,0,0);this.restore();};
/* waar op vloer, podium of muur wijst je vinger? */
function hit(m){setCam();var o=S3.cam,d=rayDir(m[0],m[1]),t=trace(o,d).t,b=RM.b,w=RM.w,i,L=[];if(rmOn()){var n=[o[0]>b[3]-0.6,o[0]<b[0]+0.6,o[2]>b[5]-0.6,o[2]<b[2]+0.6,o[1]>b[4]-0.4],cut=b[1]+(b[4]-b[1])*rmSet().cut/100;for(i=0;i<w.length;i+=3){var x=w[i],y=w[i+1],z=w[i+2];if(y<0.12||y>cut||(n[0]&&x>b[3]-0.45)||(n[1]&&x<b[0]+0.45)||(n[2]&&z>b[5]-0.45)||(n[3]&&z<b[2]+0.45)||(n[4]&&y>b[4]-0.45))continue;x-=o[0];y-=o[1];z-=o[2];var s=x*d[0]+y*d[1]+z*d[2],q=x*x+y*y+z*z-s*s;if(s>0.6&&q<0.05)L.push(s);}L.sort(function(a,e){return a-e;});if(L.length>1&&L[1]<t)t=L[1];}
if(!(t<200))return null;var p=vadd(o,d,t);return Math.abs(p[0])>40||Math.abs(p[2])>40?null:p;}
function pos(e){return [e.clientX*K,e.clientY*K];}
function obj(h){return h.k==="f"?data.fixtures[h.id]:h.k==="i"?itemById(h.id):tgById(h.id);}
/* ruimer dan met een muis: een vinger is dik */
function pk(m){setCam();var b=24*K,h=null,i,j,k,p,q,d;for(i=0;i<data.fixtures.length;i++){p=data.fixtures[i];p=proj([wx(p),fy(p),wz(p)]);if(p&&(d=segDist(m,p,p))<b){b=d;h={k:"f",id:i};}}if(h)return h;b=20*K;targets().forEach(function(t){p=proj(tgPos(t));if(p&&(d=segDist(m,p,p))<b){b=d;h={k:"p",id:t.id};}});if(h)return h;b=16*K;data.stage_items.forEach(function(o){if(o.type!=="truss")return;q=trussPaths(o);for(j=0;j<q.length;j++)for(k=1;k<q[j].pts.length;k++){var u=proj(q[j].pts[k-1]),v=proj(q[j].pts[k]);if(u&&v&&(d=segDist(m,u,v))<b){b=d;h={k:"i",id:o.id};}}});if(h)return h;p=pick(m);return p?{k:p.k==="t"?"p":p.k,id:p.id}:null;}
function fitV(){S3.dist=clamp(S3.dist*Math.max(0.85,1.25*window.innerHeight/Math.max(1,window.innerWidth)),4,110);}
/* gekozen ding blijft sleepbaar, ook als er een lamp voor hangt */
function same(a,b){return a&&b&&a.k===b.k&&a.id===b.id;}
lay.onpointerdown=function(e){e.preventDefault();if(PF.hd&&noF()){PF.hd=false;stResize();S3.dirty=false;tfShow(drawStage);}lay.setPointerCapture(e.pointerId);F[e.pointerId]=pos(e);var ks=Object.keys(F);if(ks.length===2){var a=F[ks[0]],b=F[ks[1]];drag={k:"zoom",l:Math.sqrt((a[0]-b[0])*(a[0]-b[0])+(a[1]-b[1])*(a[1]-b[1])),d:S3.dist,x:(a[0]+b[0])/2,y:(a[1]+b[1])/2,yaw:S3.yaw,pitch:S3.pitch};return;}if(ks.length>2)return;var m=pos(e),h=pk(m),o=null,p,s;drag={k:"tap",m:m,h:h,yaw:S3.yaw,pitch:S3.pitch,w:"orbit"};
if(SC.mode==="ctrl"){if(SC.aim){p=proj(SC.aim);if(p&&segDist(m,p,p)<30*K)drag.w="aim";}}else{s=S3.sel?{k:S3.sel.k==="t"?"p":S3.sel.k,id:S3.sel.id}:null;if(s&&!same(s,h)){o=obj(s);if(o&&s.k==="i"){if(o.type==="truss"){trussPaths(o).forEach(function(q){for(var i=1;i<q.pts.length;i++){var a=proj(q.pts[i-1]),b=proj(q.pts[i]);if(a&&b&&segDist(m,a,b)<16*K)drag.g=s;}});}}}if(!drag.g)drag.g=h;if(drag.g){drag.w="move";o=obj(drag.g);drag.y=drag.g.k==="f"?fy(o):o.h||0;p=hitPlane(m[0],m[1],[0,drag.y,0],[0,1,0]);if(p)drag.o=[wx(o)-p[0],wz(o)-p[2]];else drag.w="orbit";}}};
lay.onpointermove=function(e){if(!F[e.pointerId]||!drag)return;F[e.pointerId]=pos(e);var ks=Object.keys(F),m=pos(e),p;if(drag.k==="zoom"){if(ks.length<2)return;var a=F[ks[0]],b=F[ks[1]],l=Math.sqrt((a[0]-b[0])*(a[0]-b[0])+(a[1]-b[1])*(a[1]-b[1]));S3.dist=clamp(drag.d*drag.l/Math.max(20,l),3,110);S3.yaw=drag.yaw-((a[0]+b[0])/2-drag.x)*0.004/K;S3.pitch=clamp(drag.pitch+((a[1]+b[1])/2-drag.y)*0.004/K,-0.1,1.56);S3.dirty=true;return;}
if(drag.k==="tap"){if(Math.abs(m[0]-drag.m[0])+Math.abs(m[1]-drag.m[1])<9*K)return;drag.k="drag";if(drag.w==="move"&&P.v3pick)P.v3pick(drag.g,null);}
if(drag.w==="orbit"){S3.yaw=drag.yaw-(m[0]-drag.m[0])*0.006/K;S3.pitch=clamp(drag.pitch+(m[1]-drag.m[1])*0.006/K,-0.1,1.56);S3.dirty=true;}
else if(drag.w==="aim"){p=hit(m);if(p&&P.v3aim)P.v3aim(p);}
else if(drag.w==="move"){setCam();p=hitPlane(m[0],m[1],[0,drag.y,0],[0,1,0]);if(!p)return;var s=stSize(),x=clamp(p[0]+drag.o[0],-s.w/2,s.w/2),z=clamp(p[2]+drag.o[1],-s.d/2,s.d/2),o=obj(drag.g);if(drag.g.k!=="f"){x=Math.round(x*4)/4;z=Math.round(z*4)/4;}setW(o,x,z);sD="";if(drag.g.k==="f")o.hang=null;followTruss();S3.dirty=true;if(P.v3move)P.v3move(drag.g,x,z);}};
function up(e){if(!F[e.pointerId])return;delete F[e.pointerId];if(drag&&drag.k==="tap"&&e.type==="pointerup"&&P.v3pick)P.v3pick(drag.h,hit(drag.m));if(!Object.keys(F).length)drag=null;else if(drag&&drag.k!=="zoom")drag=null;}
lay.onpointerup=up;lay.onpointercancel=up;lay.oncontextmenu=function(){return false;};lay.addEventListener("wheel",function(e){e.preventDefault();stZoom(e.deltaY>0?1.1:0.9);},{passive:false});["touchstart","touchmove","gesturestart"].forEach(function(n){document.addEventListener(n,function(e){e.preventDefault();},{passive:false});});
data.shows=[];data.scenes={};data.groups=[];cfg=function(k){return k==="haze"?(window.HZ===undefined?55:HZ):k==="detail"?true:SETDEF[k];};
LV=null;window.V3={busy:function(){return !!(drag&&drag.k==="drag"&&(drag.w==="move"));},on:function(v){if(on!==v){on=v;S3.dirty=true;}},q:function(m){if(m==="fast")PF.fix=2;else if(m==="sharp")PF.fix=0;else delete PF.fix;S3.low=S3.mid=false;PF.up=4;S3.dirty=true;},set:function(D){var k=JSON.stringify([D.d,D.hz]);if(k===sD)return;sD=k;for(k in D.d)data[k]=D.d[k];window.HZ=D.hz;k=data.fixtures.map(function(f){return f.type+f.kind+f.model;}).join();if(k!==types){types=k;KINDC={};S3.mv={};}SC.n=data.fixtures.length;stNorm();followTruss();if(RM.w)rmPlace();S3.dirty=true;if(!last){last=1;stView("d3");fitV();}},
live:function(h,m,b){var z=h+"/"+m+"/"+b;if(z===sL)return;sL=z;for(var i=0;i<512;i++)dmx[i]=i*2<h.length?parseInt(h.substr(i*2,2),16):0;by.call(document,"master").value=m;bo=!!b;S3.dirty=true;},
sel:function(mode,L,s,aim){var z=JSON.stringify([mode,L,s,aim]);if(z===sS)return;sS=z;SC.mode=mode==="B"?"build":"ctrl";SC.sel={};L.forEach(function(i){SC.sel[i]=true;});S3.sel=mode==="B"&&s?{k:s.k==="p"?"t":s.k,id:s.id}:null;SC.aim=mode==="L"?aim:null;S3.dirty=true;},view:function(v){stView(v);fitV();},room:function(d){if(!rmTake(d)){RM.w=null;}S3.dirty=true;}};
if(P.v3ready)P.v3ready();})();
'''

REMOTE_HTML = r'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>VibeDMX</title>
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="apple-mobile-web-app-title" content="VibeDMX"><meta name="theme-color" content="#1b1b1b">
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent;margin:0}html,body{height:100%;overflow:hidden;background:#1b1b1b;color:#e7e7e7;font:15px -apple-system,"Segoe UI",sans-serif;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
body{display:flex;flex-direction:column;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)}
button,select,input{font:inherit;color:inherit}button{min-height:44px;padding:0 14px;border:1px solid #404040;border-radius:3px;background:#2d2d2d;font-weight:600;touch-action:manipulation}button:active{background:#373737}button.lit{background:#2b7de9;border-color:#2b7de9;color:#fff}button.go{background:#3d7a4a;border-color:#5fa36c;color:#fff}button.red{background:#7f1d1d;border-color:#ef4444;color:#fff}
#top{flex:none;display:flex;align-items:center;gap:10px;padding:8px 12px;background:#212121;border-bottom:1px solid #2f2f2f}#top b{color:#e4e4e4;white-space:nowrap}#dot{flex:none;width:10px;height:10px;border-radius:3px;background:#ef4444}#dot.ok{background:#5fa36c}#bo.lit{background:#ef4444;border-color:#fff}#msg{color:#f2d14b;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:1;min-width:0}
#top .sl{width:210px;flex:none}#nav{flex:none;display:flex;gap:8px;padding:8px 12px;background:#212121;border-top:1px solid #2f2f2f}#nav button{flex:1;min-height:50px;padding:0 4px}
#main{flex:1;min-height:0;position:relative}.pg{position:absolute;left:0;top:0;right:0;bottom:0;display:none;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:12px}.pg.on{display:block}
#pL.on{display:flex;gap:12px;overflow:hidden}#mapW{flex:1.25;min-width:0;min-height:0;position:relative;background:#171717;border:1px solid #2f2f2f;border-radius:3px;overflow:hidden}#map{position:absolute;left:0;top:0;width:100%;height:100%;touch-action:none}#v3{position:absolute;left:0;top:0;right:0;bottom:0;display:none;background:#191919}#v3 iframe{width:100%;height:100%;border:0;display:block}#mapT{position:absolute;left:10px;top:10px;right:10px;display:flex;gap:8px;flex-wrap:wrap;pointer-events:none}#mapT button{pointer-events:auto;min-height:38px;font-size:13px;background:#2d2d2de6}#mapT button.lit{background:#2b7de9}#hint{position:absolute;left:10px;right:10px;bottom:8px;text-align:center;font-size:13px;color:#a2a2a2;pointer-events:none}
#ctl,#ctlB{flex:1;min-width:0;overflow-y:auto;-webkit-overflow-scrolling:touch}
.card{background:#252525;border:1px solid #303030;border-radius:3px;padding:12px;margin-bottom:12px}.card h3{font-size:14px;color:#a2a2a2;margin-bottom:10px;font-weight:600}.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px}.row:last-child{margin-bottom:0}.row>button{flex:1 0 auto}
.sl{position:relative;height:44px;border-radius:3px;background:#1a1a1a;border:1px solid #404040;overflow:hidden;touch-action:none}.sl i{position:absolute;left:0;top:0;bottom:0;background:#2b7de9}.sl span{position:absolute;left:12px;right:12px;top:0;bottom:0;display:flex;align-items:center;justify-content:space-between;font-size:14px;pointer-events:none}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:10px}.st{display:flex;align-items:center;gap:6px}.st button{flex:none;width:52px;font-size:22px;padding:0}.st div{flex:1;text-align:center;font-size:13px;color:#a2a2a2}.st b{display:block;font-size:18px;color:#e7e7e7}
#pad{height:150px;border-radius:3px;border:1px solid #404040;background:radial-gradient(circle,#313131,#1a1a1a);display:flex;align-items:center;justify-content:center;color:#737373;font-size:13px;touch-action:none;text-align:center}#pad.on{border-color:#2b7de9}
.cl{display:grid;grid-template-columns:repeat(9,1fr);gap:7px}.cl button{min-height:44px;padding:0;border:2px solid #0008}.cl button.on{border-color:#fff}#pal{width:100%;height:110px;border-radius:3px;touch-action:none;display:block;margin-top:10px}
.pgrid{display:grid;grid-template-columns:repeat(8,1fr);gap:9px}.p{position:relative;height:88px;min-height:0;padding:6px 4px 14px;overflow:hidden;border-width:2px;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:14px}.p em{font-style:normal;font-size:21px;line-height:27px}.p span{max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.p u{position:absolute;left:0;right:0;bottom:0;height:9px}.p.no{border-style:dashed;background:#1b1b1b;border-color:#313131;color:#737373;font-weight:400}.p.on{border-color:#fff;background:#1d3047}.p.wait{border-color:#f2d14b}.p.ed{border-color:#2b7de9}.pgrid.sv .p{border-color:#2b7de9}
.tf{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.tf button{height:92px;border-width:2px;font-size:16px;touch-action:none}.tf button em{display:block;font-style:normal;font-size:25px}.tf button.lit{background:#404040;color:#fff}
select{height:44px;border-radius:3px;background:#2d2d2d;border:1px solid #404040;padding:0 10px;max-width:100%}input{height:48px;border-radius:3px;background:#1a1a1a;border:1px solid #404040;padding:0 12px;-webkit-user-select:text;user-select:text}
#log{position:fixed;left:0;top:0;right:0;bottom:0;background:#1b1b1b;z-index:9;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:20px;text-align:center}#log input{font-size:30px;letter-spacing:8px;width:240px;text-align:center;height:64px}#log h1{color:#e4e4e4}
#ask{position:fixed;left:0;top:0;right:0;bottom:0;background:#000a;z-index:8;display:none;align-items:flex-start;justify-content:center;padding-top:12vh}#ask .card{width:340px}#ask input{width:100%;margin-bottom:12px}
#pV.on{display:flex;gap:12px;overflow:hidden}#lvL,#lvR{flex:1;min-width:0;overflow-y:auto;-webkit-overflow-scrolling:touch}#lvR{flex:1.35}#lvR #ctl{overflow:visible}#lvT{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:8px}#lvT button{height:66px;padding:6px;font-size:13px;line-height:15px;text-align:left;overflow:hidden;border-width:2px;display:flex;flex-direction:column;justify-content:flex-start}#lvT button.on{border-color:#2b7de9;background:#1d3047}#lvT u{flex:none;width:100%;height:10px;border-radius:3px;margin-bottom:6px;background:#191919}.nt{font-size:13px;color:#a2a2a2;margin-top:6px}
.lc{display:flex;gap:8px;align-items:center;margin-bottom:8px}.lc small{width:24px;text-align:right;color:#e4e4e4}.lc .sl{flex:1}.lc button{width:70px;padding:0}.gb{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:12px}.gb button{min-height:42px;padding:0 11px;font-size:14px}
@media (orientation:portrait){#pV.on{display:block;overflow-y:auto}#lvL,#lvR{overflow:visible}}
@media (orientation:portrait){#pL.on{flex-direction:column}#mapW{flex:none;height:44%}.pgrid{grid-template-columns:repeat(4,1fr)}}
@media (max-width:700px){#top b{display:none}#top .sl{width:130px}.tf{grid-template-columns:repeat(3,1fr)}.cl{grid-template-columns:repeat(5,1fr)}.g2{grid-template-columns:1fr}}
.ln{display:flex;align-items:center;gap:8px;padding:8px 0;border-top:1px solid #303030}.ln u{flex:none;width:54px;height:26px;border-radius:3px}.ln b{flex:1;min-width:60px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.ln button{padding:0 11px;font-size:14px}.ln i{font-style:normal;color:#a2a2a2;font-size:14px;min-width:46px;text-align:center}
@media (max-width:700px){.ln{flex-wrap:wrap}.ln b{flex:1 0 60%}}
button{font-weight:500;background:#333;border-color:#4a4a4a}button.lit,#nav button.lit{background:#2b7de9;border-color:#2b7de9;color:#fff}#mapT button{background:#333e}#mapT button.lit{background:#2b7de9}#top b{color:#eee;font-weight:600}.sl i{background:#2a5f9e}.card{background:#262626;border-color:#3a3a3a}.card h3{color:#ddd}#nav{gap:0;padding:0}#nav button{border-width:0 1px 0 0;border-radius:0;background:#262626}
.p{align-items:flex-start;justify-content:flex-start;padding:7px 8px 24px;border-width:1px;background:#2b2b2b}.p em{font-size:10px;line-height:14px;color:#8c8c8c;letter-spacing:.4px}.p span{font-weight:600}.p u{height:20px}.p.on{background:#1d3047;border-color:#2b7de9}.p.no{border-style:solid;align-items:center;justify-content:center}
</style></head><body>
<div id="top"><span id="dot"></span><b>VibeDMX</b><span id="msg"></span><button id="qs">+ Save scene</button></div>
<div id="main">
<div class="pg on" id="pL"><div id="mapW"><canvas id="map"></canvas><div id="v3"></div><div id="mapT"></div><div id="hint"></div></div><div id="ctl">
<div class="card"><h3 id="selT"></h3><div class="row" id="grp"></div><div class="row"><button id="on" class="go">On</button><button id="off">Off</button><button id="find">Find light</button></div><div class="sl" id="dim"></div></div>
<div class="card" id="cDir"><h3>Point the lights</h3><div class="g2" style="margin-bottom:10px"><div class="sl" id="hgt"></div><div class="sl" id="spr"></div></div><div class="row" id="pts"></div><div id="pad" style="margin-bottom:10px">Drag here to fine-tune</div><div class="g2"><div class="st"><button data-s="p-">&#8722;</button><div>Pan<b id="vP"></b></div><button data-s="p+">+</button></div><div class="st"><button data-s="t-">&#8722;</button><div>Tilt<b id="vT"></b></div><button data-s="t+">+</button></div></div><div class="row" style="margin-top:10px"><button id="svp">Save this spot</button></div></div>
<div class="card" id="cHom"><h3>Home position</h3><p id="homT" style="margin-bottom:10px;font-size:14px;color:#a2a2a2"></p><div class="row"><button id="shome" class="go">Save this as home</button><button id="home">Go to home</button></div></div>
<div class="card" id="cCol"><h3>Color</h3><div class="cl" id="sw"></div><canvas id="pal"></canvas></div>
<div class="card" id="cRol"><h3>Beam</h3><div class="g2" id="rol"></div></div></div><div id="ctlB" style="display:none"><div class="card"><h3>Add</h3><div class="row"><button data-a="truss" class="go">+ Truss</button><button data-a="deck">+ Stage deck</button><button data-a="booth">+ DJ booth</button><button data-a="sub">+ Speaker</button><button data-a="floor">+ Dance floor</button></div><div class="row"><button id="un">Undo</button></div></div><div id="stp"></div></div></div>
<div class="pg" id="pV"><div id="lvL"><div class="card"><h3>Your lights</h3><div id="lvT"></div></div><div class="card" id="lvH"><h3>Hazer and smoke</h3><div id="lvHa"><div class="row"><button id="hzB"></button></div><div class="g2" style="margin-bottom:10px"><div class="sl" id="hzS"></div><div class="sl" id="hzF"></div></div></div><div class="row"><button id="smH" style="touch-action:none">Smoke (Hold)</button><button id="smB"></button></div></div><div class="card"><h3>Music</h3><div class="row"><button id="muP"></button><button id="muS"></button><button id="muT"></button></div><p id="muA" class="nt"></p><p id="muI" class="nt"></p></div></div><div id="lvR"><div id="lvX"></div></div></div>
<div class="pg" id="pP"><div class="row"><span id="pgs" style="display:flex;gap:8px"></span><button id="sv">+ Save look</button><button id="ed">Adjust</button><button id="fxo">Stop effects</button><select id="fa"><option value="0">No fade</option><option value="0.5">Fade 0.5 s</option><option value="1">Fade 1 s</option><option value="2">Fade 2 s</option><option value="4">Fade 4 s</option><option value="8">Fade 8 s</option></select></div><div id="tun"></div><div class="pgrid" id="pre"></div></div>
<div class="pg" id="pS"><div class="card"><h3>Scenes</h3><div class="row"><button id="scn" class="go">+ Save my lights as a new scene</button></div><div id="scl"></div></div><div class="card"><h3>Test your show</h3><div class="row" id="shw"></div><div class="row"><button id="play" class="go">Play</button><button id="stop">Stop</button><button id="shr">Rename</button><button id="shu">Undo</button></div><div class="sl" id="pos" style="margin-bottom:10px"></div><div id="shb"></div></div></div></div>
<div id="nav"><button data-p="B">Stage</button><button data-p="L" class="lit">Lights</button><button data-p="V">Live</button><button data-p="P">Presets</button><button data-p="S">Scenes &amp; shows</button></div>
<div id="ask"><div class="card"><h3 id="askT"></h3><input id="askI" maxlength="24" autocomplete="off"><div class="row"><button id="askN">Cancel</button><button id="askY" class="go">Save</button></div></div></div>
<div id="log"><h1>VibeDMX</h1><p id="logT">Type the PIN from your computer</p><input id="pin" inputmode="numeric" maxlength="7" autocomplete="off"><button id="logB" class="go" style="width:240px">Connect</button></div>
<script>
"use strict";
const $=id=>document.getElementById(id),cl=(v,a,b)=>Math.max(a,Math.min(b,v));let key="",S=null,V=null,rev=[-1,-1],sel=new Set(),page=0,edit=false,save=false,flip=false,aim=null,hgt=0,spr=0,q=[],qk={},busy=false,seen=0;
const store={get:k=>{try{return localStorage.getItem(k)}catch(e){return null}},set:(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}}};
/* ---- verbinding ---- */
function cmd(c,k){if(k&&qk[k]!==undefined&&q[qk[k]])q[qk[k]]=c;else{if(k)qk[k]=q.length;q.push(c)}}
let pk=null,bn=0;setInterval(async()=>{if(busy||!key)return;if(!pk){if(!q.length)return;bn=Math.max(bn+1,Date.now());pk={n:bn,c:q,t:Date.now()};q=[];qk={}}busy=true;try{const r=await fetch("/c",{method:"POST",headers:{"X-Key":key},body:JSON.stringify({n:pk.n,c:pk.c})});pk=null;if(r.status===401)out()}catch(e){if(Date.now()-pk.t>10000){pk=null;say("No connection. Your last change was not sent.")}await new Promise(z=>setTimeout(z,250))}busy=false},20);
let lk=0,pd2=null;const hold=()=>{lk=Date.now()+400};setInterval(()=>{if(pd2&&Date.now()>lk){S=pd2;pd2=null;fresh()}},80);
async function loop(){const my=key;while(key&&key===my){try{const r=await fetch(`/s?a=${rev[0]}&b=${rev[1]}`,{cache:"no-store",headers:{"X-Key":key}});if(r.status===401){out();return}const d=await r.json();seen=Date.now();$("dot").className="ok";rev=d.r;if(d.s){if(Date.now()<lk)pd2=d.s;else{pd2=null;S=d.s;fresh()}}if(d.l&&d.l.L){V=d.l;live()}}catch(e){$("dot").className="";await new Promise(z=>setTimeout(z,700));rev=[-1,-1]}}}
function out(){key="";store.set("vk","");rev=[-1,-1];$("log").style.display="flex";$("logT").textContent="Type the PIN from your computer"}
async function login(p){$("logT").textContent="Connecting...";try{const r=await fetch("/login",{method:"POST",body:JSON.stringify({pin:p.replace(/\D/g,"")})});if(r.status===429){$("logT").textContent="Too many tries. Wait two minutes.";return}if(!r.ok){$("logT").textContent="That PIN is not right";$("pin").value="";return}go((await r.json()).k)}catch(e){$("logT").textContent="Can't reach your computer. Is VibeDMX open?"}}
function go(k){key=k;store.set("vk",k);$("log").style.display="none";document.activeElement.blur();loop()}
$("logB").onclick=()=>login($("pin").value);$("pin").onkeydown=e=>{if(e.key==="Enter")login($("pin").value)};
/* ---- schuif ---- */
function slider(e,label,a,b,st,u,fn){const f=document.createElement("i"),s=document.createElement("span"),n=document.createElement("em"),t=document.createElement("b");n.style.fontStyle="normal";s.append(n,t);e.textContent="";e.append(f,s);n.textContent=label;let v=a,down=false,x0=0,v0=0,mv=false;const show=()=>{f.style.width=(v-a)/(b-a)*100+"%";t.textContent=(typeof u==="function"?u(v):Math.round(v*100)/100+u)};
const put=x=>{const w=Math.round(cl(x,a,b)/st)*st;if(w!==v){v=w;show();fn(v)}};e.onpointerdown=p=>{e.setPointerCapture(p.pointerId);down=true;mv=false;x0=p.clientX;v0=v};e.onpointermove=p=>{if(!down)return;if(Math.abs(p.clientX-x0)>4)mv=true;if(mv)put(v0+(p.clientX-x0)/e.clientWidth*(b-a))};e.onpointerup=p=>{if(down&&!mv){const r=e.getBoundingClientRect();put(a+(p.clientX-r.left)/r.width*(b-a))}down=false;e.hold=Date.now()+500};e.onpointercancel=()=>{down=false};
e.set=x=>{if(down||Date.now()<(e.hold||0)||x===v)return;v=x;show()};e.get=()=>v;show();return e}
function btn(t,fn,c){const b=document.createElement("button");b.textContent=t;b.onclick=fn;if(c)b.className=c;return b}
const kids=(e,L)=>{e.textContent="";e.append(...L)};
const ids=()=>[...sel].filter(i=>S&&S.F[i]).sort((a,b)=>a-b),movers=()=>ids().filter(i=>S.F[i].m);
const note=()=>!V?"":V.b?"Blackout is on at the computer":V.m<10?"Master is down at the computer":V.y&&!/The show/.test(V.y)?V.y+" is on":"";let sayT;function say(t){$("msg").textContent=t;clearTimeout(sayT);sayT=setTimeout(()=>{sayT=0;$("msg").textContent=note()},2600)}
function ask(t,v,fn){$("askT").textContent=t;$("askI").value=v;$("ask").style.display="flex";$("askI").focus();$("askY").onclick=()=>{$("ask").style.display="none";$("askI").blur();fn($("askI").value)}}$("askN").onclick=()=>{$("ask").style.display="none";$("askI").blur()};
/* ---- plattegrond: onder = publiek, dus zoals je het zelf ziet als je voor het podium staat ---- */
const cv=$("map"),cx=cv.getContext("2d");let sc=1,ox=0,oy=0;
function fit(){const w=cv.clientWidth,h=cv.clientHeight,d=Math.min(2,window.devicePixelRatio||1);if(cv.width!==Math.round(w*d)||cv.height!==Math.round(h*d)){cv.width=Math.round(w*d);cv.height=Math.round(h*d)}cx.setTransform(d,0,0,d,0,0);if(S){sc=Math.min((w-50)/S.z[0],(h-110)/S.z[1]);ox=w/2;oy=(h+22)/2}return[w,h]}
const P=(x,z)=>flip?[ox-x*sc,oy-z*sc]:[ox+x*sc,oy+z*sc],Q=(a,b)=>flip?[(ox-a)/sc,(oy-b)/sc]:[(a-ox)/sc,(b-oy)/sc];
function poly(p,c){cx.beginPath();p.forEach((v,i)=>{const s=P(v[0],v[1]);cx[i?"lineTo":"moveTo"](s[0],s[1])});if(c)cx.closePath()}
function draw(){if(!$("pL").classList.contains("on"))return;if(d3){v3sel();return}const[w,h]=fit();cx.clearRect(0,0,w,h);if(!S)return;const[W,D]=S.z;poly([[-W/2,-D/2],[W/2,-D/2],[W/2,D/2],[-W/2,D/2]],1);cx.fillStyle="#222222";cx.fill();cx.strokeStyle="#303030";cx.lineWidth=1;cx.stroke();cx.beginPath();for(let i=1;i<W;i++){const a=P(-W/2+i,-D/2),b=P(-W/2+i,D/2);cx.moveTo(a[0],a[1]);cx.lineTo(b[0],b[1])}for(let i=1;i<D;i++){const a=P(-W/2,-D/2+i),b=P(W/2,-D/2+i);cx.moveTo(a[0],a[1]);cx.lineTo(b[0],b[1])}cx.strokeStyle="#ffffff0c";cx.stroke();
poly([[-W/2,D/2],[W/2,D/2]]);cx.strokeStyle="#4d5a66";cx.lineWidth=4;cx.stroke();cx.font="600 12px -apple-system,sans-serif";cx.textAlign="center";cx.fillStyle="#737373";const f=P(0,D/2);cx.fillText("AUDIENCE",f[0],f[1]+(flip?-10:18));
S.I.forEach(o=>{const on=mode==="B"&&bs&&bs.k==="i"&&bs.id===o.id;o.ps.forEach(p=>{poly(p.p,p.c);if(o.k==="truss"){cx.lineCap="round";cx.strokeStyle=on?"#ffd83d":"#a2a2a2";cx.lineWidth=on?8:6;cx.globalAlpha=on?.95:.6;cx.stroke();cx.globalAlpha=1}else{cx.fillStyle=o.k==="floor"?"#9a8fb044":o.k==="deck"?"#54545466":"#2b7de955";cx.fill();cx.strokeStyle=on?"#ffd83d":"#73737388";cx.lineWidth=on?3:1;cx.stroke()}});if(mode==="B"&&(on||o.k!=="floor")){const a=P(o.x,o.z);cx.fillStyle=on?"#ffd83d":"#a2a2a2";cx.fillText(o.n,a[0],a[1]+4)}});
cx.globalCompositeOperation="lighter";if(V&&mode==="L")S.F.forEach((o,i)=>{const l=V.L[i];if(!l||l[4]===null||l[1]<.02)return;const a=P(o.x,o.z),b=P(l[4],l[5]),r=Math.max(10,sc*.7),g=cx.createLinearGradient(a[0],a[1],b[0],b[1]);g.addColorStop(0,`rgba(${l[0]},${.75*l[1]})`);g.addColorStop(1,`rgba(${l[0]},${.12*l[1]})`);cx.strokeStyle=g;cx.lineWidth=4;cx.beginPath();cx.moveTo(a[0],a[1]);cx.lineTo(b[0],b[1]);cx.stroke();const k=cx.createRadialGradient(b[0],b[1],0,b[0],b[1],r*1.6);k.addColorStop(0,`rgba(${l[0]},${.8*l[1]})`);k.addColorStop(1,`rgba(${l[0]},0)`);cx.fillStyle=k;cx.fillRect(b[0]-r*2,b[1]-r*2,r*4,r*4)});cx.globalCompositeOperation="source-over";
S.T.forEach(t=>{const a=P(t.x,t.z);cx.beginPath();cx.arc(a[0],a[1],8,0,7);cx.moveTo(a[0]-12,a[1]);cx.lineTo(a[0]+12,a[1]);cx.moveTo(a[0],a[1]-12);cx.lineTo(a[0],a[1]+12);cx.strokeStyle="#8a8a8a";cx.lineWidth=2;cx.stroke();cx.fillStyle="#8a8a8a";cx.fillText(t.n,a[0],a[1]-15)});
S.F.forEach((o,i)=>{const a=P(o.x,o.z),l=V&&V.L[i];cx.beginPath();cx.arc(a[0],a[1],17,0,7);cx.fillStyle="#282828";cx.fill();if(l&&l[1]>.02){cx.fillStyle=`rgba(${l[0]},${.25+.75*l[1]})`;cx.fill()}const on=mode==="B"?bs&&bs.k==="f"&&bs.id===i:sel.has(i);cx.lineWidth=on?4:2;cx.strokeStyle=on?"#ffd83d":o.g?"#5fa36c88":"#737373";cx.stroke();cx.font="700 15px -apple-system,sans-serif";cx.lineWidth=3;cx.strokeStyle="#000a";cx.strokeText(o.s?"S":i+1,a[0],a[1]+5);cx.fillStyle="#fff";cx.fillText(o.s?"S":i+1,a[0],a[1]+5)});
if(aim&&mode==="L"){const a=P(aim[0],aim[1]);cx.beginPath();cx.arc(a[0],a[1],13,0,7);cx.moveTo(a[0]-20,a[1]);cx.lineTo(a[0]+20,a[1]);cx.moveTo(a[0],a[1]-20);cx.lineTo(a[0],a[1]+20);cx.strokeStyle="#ffd83d";cx.lineWidth=3;cx.stroke()}}
let dr=null;function aimAt(e){const r=cv.getBoundingClientRect(),p=Q(e.clientX-r.left,e.clientY-r.top),W=S.z[0]/2+3,D=S.z[1]/2+3;aim=[cl(p[0],-W,W),cl(p[1],-D,D)];sendAim()}
function sendAim(){const m=movers();if(aim&&m.length)cmd({o:"aim",i:m,x:aim[0],z:aim[1],h:hgt,s:spr},"aim");draw()}
cv.onpointerdown=e=>{if(!S||dr)return;if(mode==="B"){bDown(e);return}cv.setPointerCapture(e.pointerId);const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;let b=24,hit=-1;S.F.forEach((o,i)=>{const a=P(o.x,o.z),d=Math.hypot(a[0]-x,a[1]-y);if(d<b){b=d;hit=i}});dr={id:e.pointerId,hit,x,y,mv:false}};
cv.onpointermove=e=>{if(!dr||dr.id!==e.pointerId)return;if(dr.b){bMove(e);return}const r=cv.getBoundingClientRect();if(Math.hypot(e.clientX-r.left-dr.x,e.clientY-r.top-dr.y)>8)dr.mv=true;if(dr.mv&&movers().length)aimAt(e)};
cv.onpointerup=e=>{if(!dr||dr.id!==e.pointerId)return;if(dr.b){if(!dr.mv){bs=dr.hit;build();draw()}else hold();dr=null;return}if(!dr.mv){if(dr.hit>=0){sel.has(dr.hit)?sel.delete(dr.hit):sel.add(dr.hit);aim=null;picked()}else if(movers().length)aimAt(e);else say("Tap a moving head first")}dr=null};cv.onpointercancel=()=>{dr=null};window.addEventListener("resize",draw);
/* ---- 3D: hetzelfde beeld als op de computer ---- */
let d3=store.get("v3")==="1",vf=null,vw=null,rv="";const v3on=()=>d3&&$("pL").classList.contains("on");
function v3show(){const s=v3on();$("v3").style.display=d3?"block":"none";if(d3&&!vf){vf=document.createElement("iframe");vf.src="/3d";vf.title="3D";$("v3").append(vf)}if(vw)vw.on(s);v3push()}
let v3m=store.get("v3m")||"auto";window.v3ready=()=>{vw=vf.contentWindow.V3;vw.q(v3m);rv="";v3show()};
function v3push(){if(!vw||!S||!v3on())return;if(!vw.busy())vw.set(S.D);v3sel();v3live();if(S.D.rv!==rv){rv=S.D.rv;const my=rv;if(!rv)vw.room(null);else setTimeout(async()=>{try{const r=await fetch("/room",{headers:{"X-Key":key}});if(r.ok&&my===rv)vw.room(await r.json())}catch(e){rv=""}},500)}}
const v3live=()=>{if(vw&&V&&v3on())vw.live(V.x,V.m,V.b)},v3sel=()=>{if(vw&&S&&v3on())vw.sel(mode,ids(),bs,aim?[aim[0],hgt,aim[1]]:null)};
window.v3aim=p=>{if(!movers().length)return;aim=[p[0],p[2]];hgt=Math.max(0,Math.round(p[1]*20)/20);$("hgt").set(cl(hgt,0,6));sendAim()};
window.v3pick=(h,p)=>{if(mode==="B"){bs=h;build();draw();return}if(h&&h.k==="f"){sel.has(h.id)?sel.delete(h.id):sel.add(h.id);aim=null;picked()}else if(h&&h.k==="p"&&movers().length){const t=S.T.find(o=>o.id===h.id);if(t)window.v3aim([t.x,t.h,t.z])}else if(!movers().length)say("Tap a moving head first");else if(p)window.v3aim(p);else if(h){const o=S.I.find(o=>o.id===h.id);if(o)window.v3aim([o.x,1.5,o.z])}};
window.v3move=(h,x,z)=>{bs=h;const o=bObj();if(o)moveTo(o,x,z)};
/* ---- podium bouwen ---- */
let mode="L",bs=null,nn=-1;const sd=(x,y,a,b)=>{const dx=b[0]-a[0],dy=b[1]-a[1],l=dx*dx+dy*dy,t=l?cl(((x-a[0])*dx+(y-a[1])*dy)/l,0,1):0;return Math.hypot(a[0]+dx*t-x,a[1]+dy*t-y)};
function inside(x,y,p){let r=false;for(let i=0,j=p.length-1;i<p.length;j=i++)if((p[i][1]>y)!==(p[j][1]>y)&&x<(p[j][0]-p[i][0])*(y-p[i][1])/(p[j][1]-p[i][1])+p[i][0])r=!r;return r}
function bPick(x,y){let b=24,h=null;S.F.forEach((o,i)=>{const a=P(o.x,o.z),d=Math.hypot(a[0]-x,a[1]-y);if(d<b){b=d;h={k:"f",id:i}}});if(h)return h;b=22;S.T.forEach(o=>{const a=P(o.x,o.z),d=Math.hypot(a[0]-x,a[1]-y);if(d<b){b=d;h={k:"p",id:o.id}}});if(h)return h;S.I.forEach(o=>{if(o.k!=="truss")return;o.ps.forEach(p=>{const q=p.p.map(v=>P(v[0],v[1]));if(p.c)q.push(q[0]);for(let i=1;i<q.length;i++){const d=sd(x,y,q[i-1],q[i]);if(d<b){b=d;h={k:"i",id:o.id}}}})});if(h)return h;let m=1e9;S.I.forEach(o=>{if(o.k==="truss")return;const q=o.ps[0].p.map(v=>P(v[0],v[1]));if(!inside(x,y,q))return;let a=0;q.forEach((v,i)=>{const w=q[(i+1)%q.length];a+=v[0]*w[1]-w[0]*v[1]});a=Math.abs(a);if(a<m){m=a;h={k:"i",id:o.id}}});return h}
const bObj=()=>!bs||!S?null:bs.k==="f"?S.F[bs.id]:(bs.k==="p"?S.T:S.I).find(o=>o.id===bs.id)||null;
/* wat al gekozen is mag je blijven slepen, ook als er een lamp overheen ligt; tikken kiest wel de lamp */
function bOn(x,y){const o=bObj();if(!o)return false;if(bs.k!=="i"){const a=P(o.x,o.z);return Math.hypot(a[0]-x,a[1]-y)<24}return o.ps.some(p=>{const q=p.p.map(v=>P(v[0],v[1]));if(o.k!=="truss")return inside(x,y,q);if(p.c)q.push(q[0]);return q.some((v,i)=>i&&sd(x,y,q[i-1],v)<22)})}
function bDown(e){cv.setPointerCapture(e.pointerId);const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;const hit=bPick(x,y);if(!bOn(x,y))bs=hit;const o=bObj();dr={b:1,hit,id:e.pointerId,x,y,mv:false,ox:o?o.x:0,oz:o?o.z:0,w:Q(x,y)};build();draw()}
function moveTo(o,a,b){const dx=a-o.x,dz=b-o.z;if(!dx&&!dz)return;o.x=a;o.z=b;if(bs.k==="i"){o.ps.forEach(q=>q.p.forEach(v=>{v[0]+=dx;v[1]+=dz}));S.F.forEach(f=>{if(f.g===o.id){f.x+=dx;f.z+=dz}});cmd({o:"imove",id:o.id,x:a,z:b},"mv")}else cmd(bs.k==="f"?{o:"lmove",i:bs.id,x:a,z:b}:{o:"tmove",id:o.id,x:a,z:b},"mv");hold();draw()}
function bMove(e){const o=bObj();if(!o)return;const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;if(Math.hypot(x-dr.x,y-dr.y)>8)dr.mv=true;if(!dr.mv)return;const p=Q(x,y),W=S.z[0]/2,D=S.z[1]/2;let a=cl(dr.ox+p[0]-dr.w[0],-W,W),b=cl(dr.oz+p[1]-dr.w[1],-D,D);if(bs.k!=="f"){a=Math.round(a*4)/4;b=Math.round(b*4)/4}moveTo(o,a,b)}
document.querySelectorAll("[data-a]").forEach(b=>{b.onclick=()=>cmd({o:"add",t:b.dataset.a})});$("un").onclick=()=>cmd({o:"undo"});
function fields(g,L,send){return L.map(c=>{const d=document.createElement("div");if(c.t==="r"){d.className="sl";slider(d,c.l,c.a,c.b,c.s,v=>Math.round(v*100)/100+" "+c.u,v=>{hold();send(c.k,v,"f"+c.k)});d.set(c.v);g.append(d);return d}const s=document.createElement("select");s.style.width="100%";c.o.forEach(o=>s.add(new Option(c.l+": "+o[1],o[0])));s.value=c.v;s.onchange=()=>{send(c.k,s.value);s.blur()};d.append(s);g.append(d);return null})}
function build(){const e=$("stp"),o=bObj();if(!o){bs=null;if(e.k!=="-"){e.k="-";const c=document.createElement("div");c.className="card";c.textContent="Tap a truss, object, light or spot to change it. Drag it to move it. Drag a light onto a truss and it hangs there.";kids(e,[c])}return}
const k=JSON.stringify([bs,o.n,o.g,o.L.map(c=>[c.k,c.a,c.b,c.t==="o"?c.v:0])]);if(e.k===k){e.L.forEach((s,i)=>{if(s)s.set(o.L[i].v)});return}e.k=k;const c=document.createElement("div"),t=document.createElement("h3"),g=document.createElement("div"),r=document.createElement("div");c.className="card";g.className="g2";r.className="row";r.style.marginTop="10px";t.textContent=bs.k==="f"?`${bs.id+1}. ${o.n}${o.g?" (hangs on a truss)":""}`:o.n;const id=bs.id;
e.L=fields(g,o.L,(p,v,q)=>cmd(bs.k==="f"?{o:"lset",i:id,k:p,v}:bs.k==="p"?{o:"tset",id,k:p,v}:{o:"iset",id,k:p,v},q));
if(bs.k==="i"){if(o.k==="truss")r.append(btn("Hang all lights here",()=>cmd({o:"ihang",id}),"go"));r.append(btn("Turn 45\u00B0",()=>{const x=bObj();if(x)cmd({o:"iset",id,k:"rot",v:(x.r+45)%360})}),btn("Copy",()=>cmd({o:"icopy",id})),btn("Delete",()=>{bs=null;cmd({o:"idel",id});build();draw()},"red"))}
else if(bs.k==="f")r.append(btn(o.g?"Take off truss":"Hang on nearest truss",()=>cmd({o:"lfree",i:id}),o.g?"":"go"),btn("Hanging",()=>cmd({o:"lset",i:id,k:"aimT",v:0})),btn("Standing",()=>cmd({o:"lset",i:id,k:"aimT",v:180})),btn("Find light",()=>cmd({o:"find",i:[id]})));
else r.append(btn("Rename",()=>ask("New name",o.n,n=>cmd({o:"tset",id,k:"n",v:n}))),btn("Delete",()=>{bs=null;cmd({o:"tdel",id});build();draw()},"red"));c.append(t,g,r);kids(e,[c])}
/* ---- lampen ---- */
const gs=new Set(),gOn=g=>{const on=gs.has(g.n)&&g.m.length>0&&g.m.every(i=>sel.has(i));if(!on)gs.delete(g.n);return on};
function picked(){if(!S)return;const L=ids(),m=movers(),n=L.length;$("selT").textContent=!n?"No lights selected. Tap a light or a group.":n===1?`${L[0]+1}. ${S.F[L[0]].n}`:`${n} lights selected`;$("cDir").style.display=$("cHom").style.display=m.length?"block":"none";{const h=m.filter(i=>S.F[i].o).length;$("homT").textContent=h===m.length?(h===1?"This light has a home position.":`All ${h} lights have a home position.`):h?`${h} of ${m.length} lights have a home position.`:"No home position yet. Point the lights, then save.";}$("cCol").style.display=!n||L.some(i=>S.F[i].c)?"block":"none";$("hint").textContent=mode==="B"?(d3?"Drag a thing to move it. Drag the background to look around, pinch to zoom.":"Drag to move. Lights snap onto a truss."):m.length?(d3?"Tap a spot to point there, then drag the yellow cross. Drag to look around.":"Tap or drag on the map: your lights point there"):n?"":"Tap a light to select it";
const R=[...new Set(L.flatMap(i=>S.F[i].r))];$("cRol").style.display=R.length?"block":"none";const k=R.join();if($("rol").k!==k){$("rol").k=k;kids($("rol"),R.map(r=>{const e=document.createElement("div");e.className="sl";slider(e,r,0,100,1,"%",v=>cmd({o:"role",i:ids().filter(i=>S.F[i].r.includes(r)),r,v},"r"+r));e.r=r;return e}))}
kids($("grp"),[btn("All",()=>{sel=new Set(S.F.map((o,i)=>i).filter(i=>!S.F[i].s));aim=null;picked()}),btn("None",()=>{sel.clear();aim=null;picked()}),...S.G.map(g=>{const on=gOn(g);return btn(g.n,()=>{if(on){gs.delete(g.n);const k=new Set(S.G.filter(gOn).flatMap(q=>q.m));g.m.forEach(i=>{if(!k.has(i))sel.delete(i)})}else{gs.add(g.n);g.m.forEach(i=>sel.add(i))}aim=null;picked()},on?"lit":"")})]);lvBuild();live();draw()}
const need=()=>{const L=ids();if(!L.length)say("Select a light first");return L};
$("on").onclick=()=>{const i=need();if(i.length)cmd({o:"dim",i,v:100})};$("off").onclick=()=>{const i=need();if(i.length)cmd({o:"dim",i,v:0})};$("find").onclick=()=>{const i=need();if(i.length)cmd({o:"find",i})};
slider($("dim"),"Brightness",0,100,1,"%",v=>{const i=need();if(i.length)cmd({o:"dim",i,v},"dim")});slider($("hgt"),"Height",0,6,.1," m",v=>{hgt=v;sendAim()});slider($("spr"),"Spread",0,20,.5," m",v=>{spr=v;sendAim()});
$("home").onclick=()=>{aim=null;cmd({o:"home",i:movers()});draw()};$("shome").onclick=()=>{cmd({o:"sethome",i:movers()});say("Home position saved")};
$("svp").onclick=()=>{let a=aim;if(!a){const m=movers()[0],l=V&&V.L[m];if(l&&l[4]!==null)a=[l[4],l[5]]}if(!a)return;ask("Name of this spot","",n=>{cmd({o:"point",x:a[0],z:a[1],h:hgt,n});say("Spot saved")})};
/* fijn bijstellen: langzaam slepen */
let pd=null;$("pad").onpointerdown=e=>{$("pad").setPointerCapture(e.pointerId);pd=[e.clientX,e.clientY];$("pad").className="on"};$("pad").onpointermove=e=>{if(!pd)return;const p=(e.clientX-pd[0])*.08,t=(e.clientY-pd[1])*.08;pd=[e.clientX,e.clientY];nud(p,t)};$("pad").onpointerup=$("pad").onpointercancel=()=>{pd=null;$("pad").className=""};
let ac=[0,0];function nud(p,t){ac[0]+=p;ac[1]+=t;aim=null}setInterval(()=>{if(!ac[0]&&!ac[1])return;const i=movers();if(i.length)cmd({o:"pt",i,p:ac[0],t:ac[1]});ac=[0,0]},50);
document.querySelectorAll("[data-s]").forEach(b=>{let t,n;const d=b.dataset.s,s=d[1]==="+"?1:-1,f=()=>{n++;const k=(n>12?1:.25)*s;d[0]==="p"?nud(k,0):nud(0,k)};b.onpointerdown=()=>{n=0;f();clearInterval(t);t=setInterval(f,110)};b.onpointerup=b.onpointercancel=b.onpointerleave=()=>clearInterval(t)});
/* kleur */
const pal=$("pal");function palDraw(){const w=pal.width=360,h=pal.height=110,c=pal.getContext("2d");let g=c.createLinearGradient(0,0,w,0);["#f00","#ff0","#0f0","#0ff","#00f","#f0f","#f00"].forEach((k,i)=>g.addColorStop(i/6,k));c.fillStyle=g;c.fillRect(0,0,w,h);g=c.createLinearGradient(0,0,0,h);g.addColorStop(0,"#fff0");g.addColorStop(1,"#fff");c.fillStyle=g;c.fillRect(0,0,w,h)}palDraw();
function hsl(x,y){const f=n=>{const k=(n+x*6)%6;return 255*(1-Math.max(0,Math.min(k,4-k,1)))};return[f(5),f(3),f(1)].map(v=>Math.round(v+(255-v)*y))}
let pc=false;function palAt(e){const r=pal.getBoundingClientRect(),i=ids().filter(i=>S.F[i].c);if(i.length)colCmd(i,hsl(cl((e.clientX-r.left)/r.width,0,.9999),cl((e.clientY-r.top)/r.height,0,1)),"col")}pal.onpointerdown=e=>{if(!need().length)return;pc=true;pal.setPointerCapture(e.pointerId);palAt(e)};pal.onpointermove=e=>{if(pc)palAt(e)};pal.onpointerup=pal.onpointercancel=()=>{pc=false};
const rgb=h=>[1,3,5].map(i=>parseInt(h.substr(i,2),16));
/* ---- presets ---- */
function presets(){if(!S)return;const n=[0,1,2,3];kids($("pgs"),n.map(i=>btn(String(i+1),()=>{page=i;presets()},i===page?"lit":"")));$("sv").className=save?"lit":"";$("ed").className=edit?"lit":"";$("pre").className="pgrid"+(save?" sv":"");const L=[];for(let i=0;i<32;i++){const k=page+"-"+i,p=S.P[k],b=document.createElement("button");b.className="p"+(p?"":" no");b.dataset.k=k;if(p){const a=document.createElement("em"),t=document.createElement("span"),u=document.createElement("u");a.textContent=p.i;t.textContent=p.n;const c=p.b.filter(x=>/^#[0-9a-f]{6}$/i.test(x));u.style.background=c.length>1?`linear-gradient(90deg,${c.join()})`:c[0]||"#404040";b.append(a,t,u)}else b.textContent=save?"Save here":"";b.onclick=()=>tap(k,p);L.push(b)}
if(!Object.keys(S.P).length)L.unshift(Object.assign(btn("Make 32 presets for my lights",()=>cmd({o:"preset32"}),"go"),{style:"grid-column:1/-1"}));kids($("pre"),L);tune();live()}
function tap(k,p){if(save){const f=n=>{cmd({o:"presave",k,n});save=false;presets();say("Saved")};ask(p?`Replace "${p.n}"?`:"Name of this preset",p?p.n:"",f);return}if(edit){cmd({o:"ed",k});return}if(p)cmd({o:"pre",k})}
$("sv").onclick=()=>{save=!save;edit=false;cmd({o:"ed",k:""});presets();if(save)say("Tap a box to save what your lights do now")};$("ed").onclick=()=>{edit=!edit;save=false;cmd({o:"ed",k:""});presets();if(edit)say("Tap the preset you want to adjust")};$("fxo").onclick=()=>cmd({o:"fxoff"});$("fa").onchange=()=>{cmd({o:"pfade",v:+$("fa").value});$("fa").blur()};
/* instelvakjes van een preset: alleen opnieuw opbouwen als de vakjes zelf veranderen */
function tune(){const e=$("tun"),E=edit&&S.E;if(!E){e.textContent="";e.k="";return}const k=E.k+E.n+E.L.map(c=>c.k+(c.t==="r"?"":c.v)).join();if(e.k===k){e.L.forEach((s,i)=>{if(s)s.set(E.L[i].v)});return}e.k=k;const card=document.createElement("div"),h=document.createElement("div"),g=document.createElement("div"),b=document.createElement("b");card.className="card";h.className="row";g.className="g2";b.textContent=E.n;b.style.flex="1";h.append(b,btn("Play",()=>cmd({o:"pre",k:E.k}),"go"),btn("Rename",()=>ask("New name",E.n,n=>cmd({o:"tune",k:E.k,p:"n",v:n}))),btn("Delete",()=>{if(confirm(`Delete "${E.n}"?`))cmd({o:"predel",k:E.k})},"red"));
e.L=E.L.map(c=>{const d=document.createElement("div");if(c.t==="r"){d.className="sl";slider(d,c.l,c.a,c.b,c.s,v=>c.k==="t"&&v<0?"auto":Math.round(v*100)/100+" "+c.u,v=>cmd({o:"tune",k:E.k,p:c.k,v},"t"+c.k));d.set(c.v);g.append(d);return d}if(c.t==="o"){const s=document.createElement("select");s.style.width="100%";c.o.forEach(o=>s.add(new Option(c.l+": "+o[1],o[0])));s.value=c.v;s.onchange=()=>{cmd({o:"tune",k:E.k,p:c.k,v:s.value});s.blur()};d.append(s)}else{const t=document.createElement("small");t.textContent=c.l;d.style.gridColumn="1/-1";const w=document.createElement("div");w.className="cl";S.C.forEach(z=>{const x=btn("",()=>cmd({o:"tune",k:E.k,p:c.k,v:z[1]}),z[1]===c.v?"on":"");x.style.background=z[1];w.append(x)});d.append(t,w)}g.append(d);return null});card.append(h,g);kids(e,[card])}
/* ---- scenes en shows ---- */
const saveSc=()=>ask("Name of this scene","",n=>{if(S.S.some(s=>s.n===n.trim())&&n.trim()){say("That name already exists. Use Update.");return}cmd({o:"scsave",n});say("Scene saved")});$("qs").onclick=$("scn").onclick=()=>{if(S)saveSc()};
const t2=s=>Math.floor(s/60)+":"+String(Math.floor(s%60)).padStart(2,"0");
function shows(){const kk=JSON.stringify([S.S,S.H,S.B]);if($("scl").k===kk)return;$("scl").k=kk;kids($("scl"),S.S.length?S.S.map(s=>{const d=document.createElement("div"),u=document.createElement("u"),b=document.createElement("b");d.className="ln";u.style.background=s.c;b.textContent=s.n;const k=s.n;d.append(u,b,btn("View",()=>cmd({o:"scene",k})),btn("Update",()=>{if(confirm(`Replace "${k}" with what your lights do now?`)){cmd({o:"scupd",k});say("Scene updated")}}),btn("Rename",()=>ask("New name",k,n=>cmd({o:"scren",k,n}))),btn("Add to show",()=>{cmd({o:"shadd",k,d:4});say("Added to the show")}),btn("Delete",()=>{if(confirm(`Delete "${k}"?`))cmd({o:"scdel",k})},"red"));return d}):[Object.assign(document.createElement("p"),{textContent:"No scenes yet. Set your lights and save them here.",style:"color:#a2a2a2"})]);
kids($("shw"),[...S.H.map((n,i)=>{const b=btn(n,()=>cmd({o:"show",k:String(i)}));b.i=i;return b}),btn("+ New show",()=>cmd({o:"shnew"}))]);
const L=S.B.l.map(x=>{const d=document.createElement("div"),i=document.createElement("i"),b=document.createElement("b"),e=document.createElement("i");d.className="ln";i.textContent=t2(x[1]);b.textContent=x[3];e.textContent=x[2]+" s";const st=x[2]>=10?2:x[2]>1?1:.5;d.append(i,b,btn("\u2212",()=>cmd({o:"shlen",id:x[0],d:Math.max(.5,x[2]-st)})),e,btn("+",()=>cmd({o:"shlen",id:x[0],d:x[2]+(x[2]>=10?2:x[2]>=1?1:.5)})),btn("Remove",()=>cmd({o:"shcut",id:x[0]})));return d});if(S.B.o||!L.length){const p=document.createElement("p");p.style.color="#a2a2a2";p.textContent=(L.length?"":"No scenes in this show yet. Use Add to show above. ")+(S.B.o?S.B.o+" color, position, effect or smoke blocks also play. Edit those on the computer.":"");L.push(p)}kids($("shb"),L)}
$("play").onclick=()=>cmd({o:"show",k:"play"});$("stop").onclick=()=>cmd({o:"show",k:"stop"});$("shr").onclick=()=>{if(S&&V)ask("Name of this show",S.H[V.sh[0]]||"",n=>cmd({o:"shren",n}))};$("shu").onclick=()=>cmd({o:"shundo"});let pmax=-1;
/* ---- live: alles van de gekozen lamp, hazer en muziek ---- */
let rt="",smT=0;const lvOn=()=>$("pV").classList.contains("on"),same=()=>{const L=ids();return L.length&&L.every(i=>S.F[i].t===S.F[L[0]].t)?S.F[L[0]]:null},ring=()=>{const f=same();return f&&f.rg?f:null};
const colCmd=(i,c,k)=>cmd(lvOn()&&rt&&ring()?{o:"lrc",i,t:rt,c}:{o:"col",i,c},k);
function lvShow(){const c=$("ctl");if(lvOn()){if(c.parentNode!==$("lvR"))$("lvR").prepend(c)}else{if(c.parentNode!==$("pL"))$("pL").insertBefore(c,$("ctlB"));smEnd()}}
function lvBuild(){if(!S||!lvOn())return;const f=same(),L=ids(),g=ring(),k=JSON.stringify([L,f&&f.t,f&&S.Y[f.t],rt,S.F.map(o=>o.n)]),x=$("lvX");if(x.k===k)return;x.k=k;x.sl=[];x.gb=[];x.rb=[];if(!g)rt="";
kids($("lvT"),S.F.map((o,i)=>{const b=document.createElement("button"),u=document.createElement("u");b.append(u,o.n);b.className=sel.has(i)?"on":"";b.onclick=()=>{sel.has(i)?sel.delete(i):sel.add(i);aim=null;picked()};return b}));
const card=t=>{const c=document.createElement("div"),h=document.createElement("h3");c.className="card";h.textContent=t;c.append(h);return c},row=(...b)=>{const r=document.createElement("div");r.className="row";r.append(...b);return r},A=[];
if(g&&g.rg[1]){const c=card(g.rg[0]===1?"Center and ring":"Center and outer ring"),o=[["Both on",""],["Only center","c"],["Only ring","r"]].map(q=>{const b=btn(q[0],()=>cmd({o:"lr",i:ids(),m:q[1]}));b.m=q[1];return b});x.rb=o;c.append(row(...o));if(g.rg[2]){const p=document.createElement("p");p.className="nt";p.style.marginBottom="8px";p.textContent="A color now changes:";c.append(p,row(...[["Everything",""],["Center","c"],...(g.rg[0]===2?[["Middle","m"]]:[]),["Ring","r"]].map(q=>btn(q[0],()=>{rt=q[1];lvBuild()},rt===q[1]?"lit":""))))}A.push(c)}
if(f){const y=S.Y[f.t],gc=y.g.map(q=>q[0]);y.g.forEach(q=>{const c=card(q[1]);if(q[2].length>14){const s=document.createElement("select");s.style.width="100%";q[2].forEach(o=>s.add(new Option(o[1],o[0])));s.onchange=()=>{cmd({o:"lc",i:ids(),k:q[0],v:+s.value});s.blur()};c.append(s);x.gb.push([q,null,s])}else{const d=document.createElement("div");d.className="gb";const B=q[2].map(o=>btn(o[1],()=>cmd({o:"lc",i:ids(),k:q[0],v:o[0]})));d.append(...B);c.append(d);x.gb.push([q,B,null])}A.push(c)});
const c=card(`All channels (${y.c.length}), DMX ${f.a}${y.c.length>1?"-"+(f.a+y.c.length-1):""}`),p=document.createElement("p");p.className="nt";p.style.marginBottom="10px";p.textContent="Not sure what a channel does? Tap Find and look at your light. The channel goes up and down once, then everything goes back.";c.append(p);
y.c.forEach((n,k)=>{const r=document.createElement("div"),m=document.createElement("small"),s=document.createElement("div");r.className="lc";m.textContent=k+1;s.className="sl";slider(s,n,0,255,1,"",v=>cmd({o:"lc",i:ids(),k,v},"lc"+k));const b=btn(y.n[k]==="1"?"-":"Find",()=>cmd({o:"lf",i:ids(),k}));b.disabled=y.n[k]==="1";if(b.disabled)b.style.opacity=.35;r.append(m,s,b);c.append(r);x.sl.push([s,b,y.n[k]])});A.push(c)}
else if(L.length){const c=card("Choose lights of the same type to see all their channels");A.push(c)}kids(x,A);lvLive()}
function lvLive(){if(!V||!V.v||!lvOn())return;const v=V.v,x=$("lvX"),L=ids(),f=same(),T=(e,t,c)=>{if(e.textContent!==t)e.textContent=t;if(c!==undefined&&e.className!==c)e.className=c};[...$("lvT").children].forEach((b,i)=>{const l=V.L[i];b.firstChild.style.background=l&&l[1]>0?`rgba(${l[0]},${Math.max(.35,l[1])})`:"#191919"});
$("lvH").style.display=v.h||v.k?"":"none";$("lvHa").style.display=v.h?"":"none";$("hzF").style.display=v.hf?"":"none";T($("hzB"),v.on?"Hazer ON":"Hazer OFF",v.on?"go":"");$("hzS").set(v.s);$("hzF").set(v.f);T($("smB"),`Smoke ${v.b}s Burst`);T($("muP"),v.sp?"Spotify: ON":"Spotify: OFF",v.sp?"go":"");T($("muS"),v.sy?"Music Beat Sync: ON":"Music Beat Sync: OFF",v.sy?"go":"");T($("muT"),v.tr?"Song training: ON":"Song training: OFF",v.tr?"go":"");T($("muA"),v.a);T($("muI"),v.t);
if(!f||!x.sl)return;const at=k=>parseInt(V.x.substr((f.a-1+k)*2,2),16)||0;x.sl.forEach((q,k)=>{q[0].set(at(k));if(q[2]!=="1")T(q[1],v.fi===k?"Stop":"Find",v.fi===k?"go":"")});x.gb.forEach(([q,B,s])=>{const n=at(q[0]);let j=q[2].findIndex(o=>n>=o[2]&&n<=o[3]);if(B)B.forEach((b,i)=>{b.className=i===j?"lit":""});else if(j>=0&&document.activeElement!==s)s.selectedIndex=j});x.rb.forEach(b=>{b.className=v.r[L[0]]===b.m?"lit":""})}
$("hzB").onclick=()=>{if(V)cmd({o:"hz",k:"on",v:V.v.on?0:1})};slider($("hzS"),"Smoke",0,100,1,"%",v=>cmd({o:"hz",k:"s",v},"hzs"));slider($("hzF"),"Fan",0,100,1,"%",v=>cmd({o:"hz",k:"f",v},"hzf"));
function smEnd(){if(!smT)return;clearInterval(smT);smT=0;$("smH").className="";cmd({o:"sm",v:0},"sm")}$("smH").onpointerdown=e=>{$("smH").setPointerCapture(e.pointerId);if(smT)return;$("smH").className="lit";const f=()=>cmd({o:"sm",v:1},"sm");f();smT=setInterval(f,250)};$("smH").onpointerup=$("smH").onpointercancel=smEnd;window.addEventListener("blur",smEnd);document.addEventListener("visibilitychange",()=>{if(document.hidden)smEnd()});
$("smB").onclick=()=>cmd({o:"sb"});$("muP").onclick=()=>{if(V)cmd({o:"sp",v:V.v.sp?0:1})};$("muS").onclick=()=>{if(V)cmd({o:"sy",v:V.v.sy?0:1})};$("muT").onclick=()=>{if(V)cmd({o:"tr",v:V.v.tr?0:1})};
/* ---- bijwerken ---- */
function fresh(){sel=new Set([...sel].filter(i=>S.F[i]));kids($("mapT"),[btn("Map",()=>{d3=false;store.set("v3","");v3show();fresh()},d3?"":"lit"),btn("3D",()=>{d3=true;store.set("v3","1");v3show();fresh()},d3?"lit":""),...(d3?[btn("Front",()=>vw&&vw.view("front")),btn("Top",()=>vw&&vw.view("top")),btn("Reset view",()=>vw&&vw.view("d3")),btn("Quality: "+{auto:"Auto",fast:"Fast",sharp:"Sharp"}[v3m],()=>{v3m={auto:"fast",fast:"sharp",sharp:"auto"}[v3m];store.set("v3m",v3m);if(vw)vw.q(v3m);fresh()})]:[btn("I'm behind the stage",()=>{flip=!flip;fresh()},flip?"lit":"")])]);v3show();kids($("pts"),S.T.map(t=>btn(t.n,()=>{aim=[t.x,t.z];hgt=t.h;$("hgt").set(cl(t.h,0,6));cmd({o:"aim",i:movers(),x:t.x,z:t.z,h:t.h,s:spr});draw()})));if(!$("sw").childNodes.length)kids($("sw"),S.C.map(c=>{const b=btn("",()=>{const i=need().filter(i=>S.F[i].c);if(i.length)colCmd(i,rgb(c[1]))});b.style.background=c[1];b.setAttribute("aria-label",c[0]);return b}));if(S.w[1]!==nn){if(nn>=0&&S.w[0]&&mode==="B")bs={k:"i",id:S.w[0]};nn=S.w[1]}picked();build();presets();shows()}
function live(){if(!V||!S)return;lvLive();if(!sayT){const n=note();if($("msg").textContent!==n)$("msg").textContent=n}const L=ids(),f=L.map(i=>V.L[i]).filter(Boolean);if(f.length){const d=f.find(x=>x[6]>=0);$("dim").set(d?d[6]:Math.round(f[0][1]*100));const m=movers()[0],l=V.L[m];if(l){$("vP").textContent=(l[2]/2.55).toFixed(1)+"%";$("vT").textContent=(l[3]/2.55).toFixed(1)+"%"}const N=["Zoom","Focus","Iris","Frost","Strobe"];[...$("rol").children].forEach(e=>{const x=f.find(z=>z[7][N.indexOf(e.r)]>=0);if(x)e.set(x[7][N.indexOf(e.r)])})}
document.querySelectorAll("#pre .p").forEach(b=>{const k=b.dataset.k;b.classList.toggle("on",V.o.includes(k));b.classList.toggle("wait",V.w===k);b.classList.toggle("ed",!!(edit&&S.E&&S.E.k===k))});const A=(e,v)=>{if(document.activeElement!==e)e.value=String(v)};A($("fa"),V.pf);
[...$("shw").children].forEach(b=>{b.className=b.i===V.sh[0]?"lit":""});if(V.sh[3]!==pmax){pmax=V.sh[3];slider($("pos"),"Time",0,Math.max(1,pmax),1,v=>t2(v)+" / "+t2(pmax),v=>cmd({o:"seek",v},"seek"))}$("pos").set(Math.min(V.sh[2],pmax));$("play").textContent=V.sh[1]?"Playing":"Play";if(d3)v3live();else draw()}
setInterval(()=>{if(key&&Date.now()-seen>12000){$("dot").className="";$("msg").textContent="No connection with your computer"}},2000);
document.querySelectorAll("#nav button").forEach(b=>b.onclick=()=>{document.querySelectorAll("#nav button").forEach(x=>x.classList.toggle("lit",x===b));mode=b.dataset.p==="B"?"B":"L";$("ctl").style.display=mode==="B"?"none":"";$("ctlB").style.display=mode==="B"?"":"none";const g=b.dataset.p==="B"?"L":b.dataset.p;document.querySelectorAll(".pg").forEach(p=>p.classList.toggle("on",p.id==="p"+g));lvShow();if(S){picked();build()}v3show();if(b.dataset.p!=="P"&&(edit||save)){edit=save=false;cmd({o:"ed",k:""});presets()}draw()});
document.addEventListener("contextmenu",e=>e.preventDefault());document.addEventListener("gesturestart",e=>e.preventDefault());
/* via de QR-code zit de pincode achter het hekje: die gaat niet over het netwerk mee in het adres */
const h=location.hash.replace("#","");if(/^\d{6}$/.test(h)){history.replaceState(null,"","/");login(h)}else if(store.get("vk"))go(store.get("vk"));
</script></body></html>
'''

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

    def lamps(self, xs, ys, bands, fast=1.0):
        """Geeft per lamp ((r,g,b), helderheid 0-1)."""
        import math
        n = len(xs); b, o = self.beat - getattr(self, "start", 0.0), self.o
        if not n: return []
        idx = sorted(range(n), key=lambda i: (xs[i], ys[i], i) if o["order"] == 0 else ((ys[i], xs[i], i) if o["order"] == 1 else i))
        rank = [0] * n
        for k, i in enumerate(idx): rank[i] = k
        c0, c1 = self.cols; res = []
        ph = self.beat % 1.0; hit = math.exp(-3.2 * ph); dv = o["div"] * (fast if self.pat in ("chase", "pingpong", "solo", "stack") else 1.0); s = int(math.floor(b * dv)); sf = (b * dv) % 1.0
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

def plain_text(path):
    with open(path, "rb") as f: b = f.read()
    for c in (["utf-16"] if b[:2] in (b"\xff\xfe", b"\xfe\xff") else []) + ["utf-8-sig", "cp1252"]:
        try: return b.decode(c)
        except UnicodeDecodeError: pass
    return b.decode("latin-1")

def xlsx_text(path):
    """Eerste blad met inhoud van een Excel-bestand als regels met tabs."""
    import zipfile
    un = lambda s: re.sub(r"&#(x?)([0-9a-fA-F]+);", lambda m: chr(int(m.group(2), 16 if m.group(1) else 10)), s).replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")
    txt = lambda x: un("".join(re.findall(r"<(?:\w+:)?t(?:\s[^>]*)?>(.*?)</(?:\w+:)?t>", re.sub(r"<(?:\w+:)?rPh.*?</(?:\w+:)?rPh>", "", x, flags=re.S), re.S)))
    with zipfile.ZipFile(path) as z:
        n = z.namelist()
        if sum(i.file_size for i in z.infolist()) > 200000000: raise ValueError("too big")
        rd = lambda k: z.read(k).decode("utf-8", "replace")
        S = [txt(x) for x in re.findall(r"<(?:\w+:)?si>(.*?)</(?:\w+:)?si>", rd("xl/sharedStrings.xml"), re.S)] if "xl/sharedStrings.xml" in n else []
        best = ""
        for k in sorted((q for q in n if re.match(r"xl/worksheets/sheet\d+\.xml$", q)), key=lambda q: int(re.findall(r"\d+", q)[0])):
            out = []
            for row in re.findall(r"<(?:\w+:)?row\b[^>]*>(.*?)</(?:\w+:)?row>", rd(k), re.S):
                C = {}
                for at, body in re.findall(r"<(?:\w+:)?c\b([^>]*?)(?:/>|>(.*?)</(?:\w+:)?c>)", row, re.S):
                    m = re.search(r'\br="([A-Z]+)', at); c = 0
                    for ch in (m.group(1) if m else ""): c = c * 26 + ord(ch) - 64
                    c = c or max(C or [0]) + 1; t = re.search(r'\bt="(\w+)"', at); t = t.group(1) if t else "n"; v = re.search(r"<(?:\w+:)?v>(.*?)</(?:\w+:)?v>", body or "", re.S); v = un(v.group(1)) if v else ""
                    if t == "s" and v: v = S[int(v)] if int(v) < len(S) else ""
                    elif t == "inlineStr": v = txt(body or "")
                    elif t == "n" and v:
                        try: f = float(v); v = "%d.00" % f if f == int(f) else "%.2f" % f
                        except ValueError: pass
                    if c < 200: C[c] = re.sub(r"[\t\r\n]+", " ", v).strip()
                if any(C.values()): out.append("\t".join(C.get(i, "") for i in range(1, max(C) + 1)))
            s = "\n".join(out)
            if s.count("\n") > best.count("\n") or not best: best = s
        return best

def _roll(v, ar, deg):
    """Draait een richting om de kijkrichting van de voet (lamp op zijn zij gemonteerd)."""
    if not deg: return v
    import math
    ax, az, c, s = math.sin(math.radians(ar)), math.cos(math.radians(ar)), math.cos(math.radians(deg)), math.sin(math.radians(deg)); d = (ax * v[0] + az * v[2]) * (1 - c)
    return (v[0] * c - az * v[1] * s + ax * d, v[1] * c + (az * v[0] - ax * v[2]) * s, v[2] * c + ax * v[1] * s + az * d)

def zone_aim(z, x, y, cur):
    """Pan en tilt naar een plek (-1..1) op de vrije dansvloer van deze lamp, zo dicht mogelijk bij de huidige stand."""
    import math
    ox, oy, oz, rp, rt, ar, at, sp, st, cx, cz, hw, hd, ro, u0, u1, v0, v1 = z[:18]; ro_l = z[18] if len(z) > 18 else 0
    u = (u0 + u1) / 2 + max(-1.0, min(1.0, x)) * (u1 - u0) / 2; v = (v0 + v1) / 2 + max(-1.0, min(1.0, y)) * (v1 - v0) / 2; a, b = u * hw, v * hd
    dx, dy, dz = cx + a * math.cos(ro) + b * math.sin(ro) - ox, -oy, cz - a * math.sin(ro) + b * math.cos(ro) - oz
    n = math.sqrt(dx * dx + dy * dy + dz * dz)
    if n < 0.05: return None
    dx, dy, dz = _roll((dx, dy, dz), ar, -ro_l)
    th, ph, best, cost = math.degrees(math.acos(max(-1.0, min(1.0, -dy / n)))), math.degrees(math.atan2(dx, dz)), None, 1e9
    for m in (0, 1):
        for k in range(-2, 3):
            pn = 128 + sp * ((ph + 180 if m else ph) + 360 * k - ar) / rp * 255
            for q in (-1, 0, 1):
                tl = 128 + st * ((-th if m else th) + 360 * q - at) / rt * 255
                if 0 <= pn <= 255 and 0 <= tl <= 255 and abs(pn - cur[0]) + abs(tl - cur[1]) < cost: cost, best = abs(pn - cur[0]) + abs(tl - cur[1]), [pn, tl]
    if best and th < 3: best[0] = cur[0]
    return best

def zone_keep(z, new, old):
    """Onderweg nooit naast de vloer: buiten het vak wordt het dichtstbijzijnde punt erin gekozen. Geeft (stand, zit in het vak)."""
    import math
    ox, oy, oz, rp, rt, ar, at, sp, st, cx, cz, hw, hd, ro, u0, u1, v0, v1 = z[:18]; ro_l = z[18] if len(z) > 18 else 0
    p, t = math.radians(ar + sp * (new[0] - 128) / 255 * rp), math.radians(at + st * (new[1] - 128) / 255 * rt); d = (math.sin(t) * math.sin(p), -math.cos(t), math.sin(t) * math.cos(p)); d = _roll(d, ar, ro_l)
    if d[1] > -0.03: return old, None
    k = oy / -d[1]; a, b = ox + d[0] * k - cx, oz + d[2] * k - cz; u, v = (a * math.cos(ro) - b * math.sin(ro)) / hw, (a * math.sin(ro) + b * math.cos(ro)) / hd
    if u0 - 0.3 / hw <= u <= u1 + 0.3 / hw and v0 - 0.3 / hd <= v <= v1 + 0.3 / hd: return new, True
    f = lambda q, lo, hi: (max(lo, min(hi, q)) - (lo + hi) / 2) / max(1e-6, (hi - lo) / 2)
    return zone_aim(z, f(u, u0, u1), f(v, v0, v1), new) or old, False

class _MidiInCaps(ctypes.Structure):
    _fields_ = [("mid", ctypes.c_ushort), ("pid", ctypes.c_ushort), ("ver", ctypes.c_uint), ("name", ctypes.c_wchar * 32), ("sup", ctypes.c_uint)]

class _MidiOutCaps(ctypes.Structure):
    _fields_ = [("mid", ctypes.c_ushort), ("pid", ctypes.c_ushort), ("ver", ctypes.c_uint), ("name", ctypes.c_wchar * 32), ("tech", ctypes.c_ushort), ("voices", ctypes.c_ushort), ("notes", ctypes.c_ushort), ("chans", ctypes.c_ushort), ("sup", ctypes.c_uint)]

class _MidiHdr(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("data", ctypes.c_void_p), ("size", ctypes.c_uint), ("rec", ctypes.c_uint), ("user", ctypes.c_size_t), ("flags", ctypes.c_uint), ("next", ctypes.c_void_p), ("res", ctypes.c_size_t), ("off", ctypes.c_uint), ("res2", ctypes.c_size_t * 8)]

class WinMidi:
    """MIDI via winmm, dat in elke Windows zit. Geen extra module nodig."""
    def __init__(self):
        m, V, U, S = ctypes.WinDLL("winmm"), ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t
        self.CB = ctypes.WINFUNCTYPE(None, V, U, S, S, S)
        for n, a in (("midiInGetNumDevs", []), ("midiOutGetNumDevs", []), ("midiInGetDevCapsW", [S, V, U]), ("midiOutGetDevCapsW", [S, V, U]),
                     ("midiInOpen", [V, U, self.CB, S, U]), ("midiInStart", [V]), ("midiInReset", [V]), ("midiInClose", [V]),
                     ("midiOutOpen", [V, U, S, S, U]), ("midiOutShortMsg", [V, U]), ("midiOutReset", [V]), ("midiOutClose", [V]),
                     ("midiOutPrepareHeader", [V, V, U]), ("midiOutLongMsg", [V, V, U]), ("midiOutUnprepareHeader", [V, V, U])):
            f = getattr(m, n); f.argtypes, f.restype = a, U
        self.m = m

    def _names(self, kind):
        num, caps, C = getattr(self.m, f"midi{kind}GetNumDevs"), getattr(self.m, f"midi{kind}GetDevCapsW"), _MidiInCaps if kind == "In" else _MidiOutCaps
        out = []
        for i in range(num()):
            c = C()
            out.append("" if caps(i, ctypes.byref(c), ctypes.sizeof(c)) else c.name.strip())
        return out

    def ins(self): return self._names("In")
    def outs(self): return self._names("Out")

    def open_in(self, i, fn):
        def cb(h, msg, inst, p1, p2):
            if msg == 0x3C3: fn(p1 & 255, (p1 >> 8) & 127, (p1 >> 16) & 127)
        h, keep = ctypes.c_void_p(), self.CB(cb)
        r = self.m.midiInOpen(ctypes.byref(h), i, keep, 0, 0x30000)
        if r: raise OSError(r)
        self.m.midiInStart(h)
        return h, keep

    def close_in(self, d): self.m.midiInReset(d[0]); self.m.midiInClose(d[0])

    def open_out(self, i):
        h = ctypes.c_void_p()
        r = self.m.midiOutOpen(ctypes.byref(h), i, 0, 0, 0)
        if r: raise OSError(r)
        return h

    def close_out(self, h): self.m.midiOutReset(h); self.m.midiOutClose(h)

    def send(self, h, b):
        if b[0] != 0xF0:
            return self.m.midiOutShortMsg(h, b[0] | (b[1] if len(b) > 1 else 0) << 8 | (b[2] if len(b) > 2 else 0) << 16)
        buf = (ctypes.c_ubyte * len(b))(*b)
        q, n = _MidiHdr(ctypes.addressof(buf), len(b), len(b)), ctypes.sizeof(_MidiHdr)
        if self.m.midiOutPrepareHeader(h, ctypes.byref(q), n): return 1
        bad = self.m.midiOutLongMsg(h, ctypes.byref(q), n)
        for _ in range(250):
            if self.m.midiOutUnprepareHeader(h, ctypes.byref(q), n) != 65: return bad
            time.sleep(0.002)
        self._late = getattr(self, "_late", []) + [(q, buf)]
        return bad

class Midi:
    """MIDI-controllers: alleen open wat de gebruiker zelf aanzet, en vanzelf opnieuw verbinden."""
    def __init__(self, drv=None):
        self.drv, self.lock, self.use = drv, threading.RLock(), threading.Event()
        self.ql = threading.Lock()
        self.q, self.wake, self.want, self.dev, self.bad, self.ver, self.names, self.end = [], threading.Event(), set(), {}, {}, 1, [], False
        if drv is None:
            try: self.drv = WinMidi()
            except Exception as e: self.drv = None; log(f"MIDI not available: {type(e).__name__} {e}")

    @staticmethod
    def _number(names):
        seen, out = {}, []
        for n in names:
            seen[n] = seen.get(n, 0) + 1
            out.append(n if seen[n] == 1 else f"{n} #{seen[n]}")
        return out

    def scan(self):
        if not self.drv or self.end: return
        with self.lock:
            ins, outs, old = self._number(self.drv.ins()), self._number(self.drv.outs()), (list(self.names), sorted(self.dev), dict(self.bad))
            for n in list(self.dev):
                if n not in ins or n not in self.want: self._close(n)
            for i, n in enumerate(ins):
                if not n or n not in self.want or n in self.dev: continue
                try: d = self.drv.open_in(i, lambda a, b, c, n=n: self._got(n, a, b, c))
                except Exception as e:
                    self.bad[n] = "busy"
                    log(f"MIDI {n}: {type(e).__name__} {e}")
                    continue
                self.bad.pop(n, None)
                o, on = None, n.replace("MIDIIN", "MIDIOUT")
                for k in (on, n, re.sub(r"\bIn\b", "Out", n)):
                    if k in outs:
                        try: o = self.drv.open_out(outs.index(k))
                        except Exception as e: log(f"MIDI out {n}: {type(e).__name__} {e}")
                        break
                self.dev[n] = [d, o]
                log(f"MIDI connected: {n}")
            for n in list(self.bad):
                if n not in ins or n not in self.want: self.bad.pop(n)
            self.names = [n for n in ins if n]
            if old != (self.names, sorted(self.dev), self.bad): self.ver += 1; self.wake.set()

    def _close(self, n):
        d, o = self.dev.pop(n)
        for f, x in ((self.drv.close_out, o), (self.drv.close_in, d)):
            try:
                if x is not None: f(x)
            except Exception: pass

    def _got(self, n, a, b, c):
        if a >= 0xF0: return
        with self.ql:
            q = self.q
            # Een fader stuurt heel veel standen: alleen de nieuwste telt
            if a & 0xF0 in (0xB0, 0xE0) and q and q[-1][0] == n and q[-1][1] == a and (a & 0xF0 == 0xE0 or q[-1][2] == b) and 0 < c < 127 and 0 < q[-1][3] < 127: q[-1] = (n, a, b, c)
            elif len(q) < 2000: q.append((n, a, b, c))
        self.wake.set()

    def loop(self):
        while not self.end:
            try: self.scan()
            except Exception as e: log(f"MIDI: {type(e).__name__} {e}")
            self.use.wait(2); self.use.clear()

    def set_use(self, names): self.want = {str(n) for n in names}; self.use.set()

    def wait(self, ver, sec):
        if self.ver == ver and not self.q: self.wake.wait(sec)
        self.wake.clear()
        with self.ql: ev, self.q = self.q, []
        now = self.ver
        return {"ev": ev, "ver": now, "list": None if now == ver else [{"n": n, "on": n in self.dev, "err": self.bad.get(n, "")} for n in list(self.names)]}

    def send(self, n, msgs):
        with self.lock:
            d = self.dev.get(n)
            if not d or d[1] is None: return False
            for m in msgs:
                b = [int(x) & 255 for x in m]
                # 65 en 67 = nog bezig; elke andere fout: kabel los, dan opnieuw verbinden
                if b and b[0] >= 0x80 and self.drv.send(d[1], b) not in (None, 0, 65, 67):
                    self._close(n); self.ver += 1; self.wake.set(); self.use.set()
                    return False
            return True

    def close(self):
        self.end = True
        with self.lock:
            for n in list(self.dev): self._close(n)

# ===== STARTGELUID: "ka-chk" uit echte opnames (CC0: Kenney.nl en OpenGameArt), de rest wordt berekend. Tijden gelijk aan IN in ui.html =====
KACHK = ("c-rl~3A~ll`}e=reeZqdPN#XE38^#@p$J7NLM5cZoI*4pM2a$G78x2uq#|jMqDewRnl#UIojUX0`(EpLueJ9+XP*h*-|u;z|Lghv+xKhlv-dr$;Tk^Iwbr_>b%YSYClWZ4M4a&SF&!^zi6+7?a`j1_Aj*sCqMkUeSL-FZthh#8EzS_<ii<=A@u2RmkLopIxJ(zXiJoGS7$GW&iu!i_z3#*_N;~3h5fW=eFY%6ErgQc6;vA78_UP~QOg%?$)Mtsdl(b3Tsjt!l^bO)(af4W_m+N%hoYo|WYT{OLRJYe7)GewvcW)7QiY}s$s4H{D81ajKPyeKk=r#H`og(fLzlyKL%aoTQ0{Vb{QjexDCq)nWrdXyQ)l)?!Sx(N;Z|m9mX3<LQ)x-2-x{~-*+#rvMM?@AS`KawR-A%v3^G}Em#c0t^te}te#bEK3K3%`1mg`5wcj9a@OXumw#3owVOMj^P>wvyibkd7elCCa<yhr?~n^BL}7m1(sDEjw?u0r1%iuv^I0x?b07VqhE^nH4TKFHzeGF<B?R*Ply>wCRc@79@mhF-+AtHsTtzj%S3w-m{uF`Oww&zI>9T+7fc#2wJMo2VlaxqdnA`Bs0d%Zuy9KsdNn|4MtVhsqgHV7lH$P0#6Z(Ca(u=?cGZ5*<Vp@vObpjDERdEq5$|F5}>u*7IoLaUG&3H;c~H@*1s55)X)GVwL_JD&0n_uN8mUQupfjkb-0}O}7^hia}yL6xgOO5od`;wC!|p5E)uW|Aj~s7Yj%Hsi*4B;u$eiysxY3TXmvHm7_$SzF2>w>x$vxeDN#XcuZd@UKNv||NZ(2y&0aC6%A<Tz4{S)_n_FXU)66RS^Y(Kq;!`4Q2(ND7ePHxPgDbRDztt>oQG6xRu9puwb0}}{SqzzoOV3MwadA0rrL_cJtWG=&vbLuA=E>+lqaRoUDfM)v#cRU>xw#2HgV5%$2)gB8Dg}0FmFT7qF{Bg*ge-luEfJaI(^;dz7O?Rq1}0B=uUFGY^L8;esNM(Z~}Uhnxf*wdAf=!<E25BlR8fY^%6L@kGdXpkI3fgqR?zFLwa(asP3&+n?zaP6ggS74}GbsIzyaCMNTN!JD+Es*VT2ddRhJ{Z<AG!zMFLqIQ*;LuNRBf&Lhr6PJ3~NKCG_Ozp46aiPu;4qOY%utzv;#FJ70u<mDn)J+9vp6U2quRfkkN@vbx6sUx3KheDsJCPr($I$mz5tRBGq<DBa961aM={7ANxi_q22wUO3pNaG9QZMg;N_VSvAJ`27S9N^8>73CQ+TS0TDd*UA7B;7jiD(8s5XWUoWeX_;}7x>>vY!tWExy1c2_)~W8%oTCHlV-)`Wc1H?BGkZNA>|<FAIq2-a((-f+c=YQDh2BJ4y7LQzZ!b}WS!hMy=_i{uWx97?t#E*ZiB?<%04Ns%Nw4Xs*>V+`gVEmoahy-Ag@ZkI-#mApL;mBnK<n0k?d(V@1xu%a;E=r_k?QgUg(=A59fXFy)LKwUY5I@k<M1JHLsm_p?uVTSoZ{NM#-|m(c@Jcm8-51GyN&<2z^K1-GN4-Dc(a~f?g`Fb+7e5<}_4&vR}=c=v^+~mfxYzqn&3Hh9|a*b3^CnP0c&QTj<>8B#D=Ej|PY7UB0XRyX6A46yDYK)sDZ?x5K+X@MkE+H%fL0y^(jmuWWMJl=kuwb$_T#=)ORYz!$+Gs+xF7o^(da9kPbI%m0mdB6uR>_uM$O(P<eM=YP^2DHrNSYIkU$7u0jm%g5C-;sfVZUu$Q!JS?ZX?PXVetM`OBO&$=VLoL0j>Ot8>yeYcK$?gK#UVNq|d$$C$^1cr}=>IkTWZY`?j@Qm>s~dYm0+~6vfvQsYFOPp*H3&8egv1ixI^ST~CwM6Mj5k}ZMxrnD(&S2+A^L|hRbQub+$(aeSH=5Pw-d9}rJkl$gQU;BTz;W$^nTG<?iaqN-J^1j^N`~gU+D63hVvFke^ktOe|Ll&rn~BaqK<r54%Xj$heEyOaragErB^3VO{ch@x@r0>b)&iw9oeKWRpS(BA^VGd>T^{_Ug35XbG`V`YTZS2)?<T->OryG$<X(y7G5Rwo%%zaq2`1h@}{VEa*b#zI_N9Jx1t<YVYIkj&+(3jK39q2a(RXrtIyR_<hj1<{B3-T^;Y#2_0-kdRh)i9y3S5nTfDBvh%23XzO$Xj#BlY1{!3RAz4bouYz7u{hu)$;6AR>8d4sHu-S|j%lN-ftAYNna!BEON6Ar8vhe74*^wWBxzEPLaL%^+;;!NG!+o)co^p|vsS{usMZ;O#)qiU+35fz+zj*-u@UUePRy~S8nSq)Hw^<nLY^WS3qt_K;riK{^FYPzH9qt>WVq9fECB(Ig7<VErqu}zeh1LSP(c$iwda`eEm4iO)Sr@+v2!O;8l7`*_Lj~C1J1A4DYS7+!Kb(TJ)=jxDpPHj>z>yGj$xPG~6s&3FLMRn|Iif*c3#;UXv&p?ec@df<i6P~+OoP*?56x-Brodd;R(0%k>;Kwd;y?jbGqK>(`8XiPT@s|p!efkyANnD^S>7M#$kt>2A|AScTqq;AY>W(d4si#4~+LZN-$QGwzIX=?0oqlq+-s0_3HN|}VlU#ioeR&Muqpj?SjL+9?u-(bn%&PJ+Y*<BI5$vlg>SGl)>W{=lvW<95uT@WD>kjEI*r{hlqRi2?kb`*qfLrlq&J;WKmwKdr7j(Q-)PpkH^fh9l{sdZW*I%iv>S4V?J}+Mr8<57n*s0Z8=#}b6wO4l)PlJ_*bv9l=11#f8(MFyl?$Udd(%*~ectj)hCS40ptUY)B0M<T<o&8!&#X?`Cr>PC9rQV5l?-4olX)QK0#QmSZzlYUbdc3IS{LX!Es%3h<{9K0cL~hiB@v=_peqw{DDeH?NNO3$K+S&3OyuBBZ$waK|ts+Ujip{=QtP@{~Hlnqjq?+N&bdot@n3zW&&KI|c-MT+M-AE)rigf&^^Z5O%eia{Pp}rblVx|57N-fZ>#24a5(L$Vtr_fE*N78FxzpIM9qPJ*`4L%zkxI;|E@7sX?ax;AN^!?cRUgApR_8XBQYRjj@3H_8l8wvRw59pBo0q?Fdo=REq9X`~>cmi`oM?FWqpeE}NsIRAZMgNTVGzibJ3-6JlhL{VtPv~Ld7jZ;iukY1q;(0udcl8al<{LbStHl5@3g7NqIC~Eieo(wGo`pj9>NlZCLs~EsFQqb)JQ|O3Byw^Y)ZDDsin4Hbm+pXn8;3+ZuRp^JTukqR@ard?jK|W7e%FP^eeslQi%-#nM)a_Zn1hb*Lh5RPJFg?tL-3!s@<a>j`xxK%YP}RM%lN|`kpC|Dqg_G8hoJT6cu+@>Wxsd;idDo9><&l1(i89!_fY11JseN>Q?67+%Y2mU7uirY4PH&sy^)fmx&c?tgvKpErq4O{;p^^3K7NG4Eya_xZ~*rFK{(MIT%Due#i#n7YgK8>g_OIH-xKiW79tyMq1MIFXgSjVt4J4rh#vGQUi^la+gaa+N7_If)3@NeHWia;_XX6QfV^hnbNxs=KZEy`>E|u@@kwF=y7)GFKLp;k#}nO$FY}8yfuvTm<A;v;wJSiR_o;6il2Z?yXbM^n*E{rP@h;xxK(0KFU$Y+M8mKFCr71cz0q$wN3UBZ<MiuXin{|C8?tSjMhaNV>Q?4P#XoY`%i8!R@gAMETgSwG!fuDO){K(U1fh;%Z%aNTmAj7AsGKf_}E`e8F@s{V%zt#F%<Y@(?hLiMd2OeaAGd-ZXY3nZVdAj%s$*l+;myr`hIdP+&tn0x0tB~eD^f{uh+yh$8P&?Ec`d(;tHo7x}`VTV>IG=G$DtKI(k;+0m<u1B8?Yo_}ZQ{NUk*Ag5$!~bPW6{PVNbDf!^fg==h~(|GSd#&Yd;+E=i`51z;OVWDTZt04;wAr}Yl!>NoQt7i8XQ~#zM0X^9`ti9?QhN17m?gEpxp}HftKt9zh{ey$oMn#@-OUcTXBe5UqMo?7VFX46}lUC?hs>>$HhW%8D%cO_e?<|8bR|*LApKE5TNcHY{VVtLpeBo9bW%DICl`Kt;OhOCKO(T1-cZeY!4p~F}C=H{{D&-twV}_giB-L^4auj9&)*p(mQgbikjHLuAq&f<Za?E@S!d`5l;^n=<#SxJ*50DWba+<#5<I)(7G(jTg;f}7c@dKcA3nRwP|TZT9!rMdN8)x0&3Jm@7~7NHbkbEGUEAGpAC+*LEC1dg=@HyflRChC7%R|62xHSKqJ>1>C0Ta^TWJ%G77Fp8_k%k5_PNrK~fkC&7}?L`VLTc1a|lyO0C3k5-vBxtE>nTy#uyfNuSHho#JsZlkw7aFzyG&KTl#8ZxoNh_if1I8v2k5=X2=EOGw%l_--(6DWkAILAX^|qnE^ZF&Rwn0;jX#$M2xQaV*^x;Lc5q@-q1K7vspEXl+&ax(L4Rhtl)8^GXotCdRToY3B&&{52fji}YTNoKMHze+9ZU25oBKiR?wIwjk%@(V|PlbI>=)DE~06oQSn}meE&FwCgMASBa8pAUDUMMm0u?3qgrJ$iphoy#`MYLzaGp_kVHBMyh8c`FV_U&jdpR=;DV{0VL)=ONVBl^h#<my*i@*<Zm9M#zdr`Dj3)bgh~a$jOAKI>F06eK(~EJUtO`8_I!l>@N@S8dbSNsU4%XyhOaxZ0=pT%cd+Bv?~&8bXwP9dcTm?x{(9nhjA6t&TaUuFyhd%Q)HW1p$N@24hJKr%XcBiFqh)pMh`lS)<QJcV;Xk9NXVdo`T<e6t;DLJY(Z(Pn<8)e=j(qK+HQVS-9KG?=1{W!*Ck)o_<gVJBU4UF}0)=ZJ+iRd<4t&i)gZA-u(cv20JB1PRC-mnCh`NOG<0xqZIMxttI|@pC1f_kHzn3<D0{z-TwK9zI<7nSGP~~lUen5AJT8BXN1f=yQ%9;(uv-G8)Ly$J)fWvp=BW5522jEQ}*9@X1(wbB#Qym^Hh0EJ%hoQ$2sNVq2rO>`D&{@H;>O#V&{j}ZByhm3oO%0Jr?@l7K+j-Vlz+9d@4#u>`OX~=Ftb;~Ijuz8~AF&_;$=FQo4Y8_sf(nOd``46llv0<{*HyICN2^?{Pa}9yAG)P;^#o-cM}O0h>+&Fo#-=9F`{vAKY(%qvv@K4guUnvNGyKh~k(f=O$R0}GK^gH-yDHLL3I6OwPBtJ-dytkK#tJDQ-WIT@4)*mtYKW(ue#%Nmz62V0F-JrCUxjBiXOD3<0b5du607pJ3?-ykTq{fK67Bq58YL*}r6q9P+*=uMz=J|L+FY&3uL|@tlR5%OOGS`tKa#6yMFZ-TTnXxO)G5%>y_`>>j5CnZ^Pvng8Jx@JTpG1(fj;H&^De_0m!U5n<(*C`73f1YPfDnst&KNQ6ADzZb(f`G={%=(P0Gl#GdZWxn;`8gLt7K6-{6*?9+juQ9Z=YTuZ_5tg$!jtgDR90&wXZ&@=PSZjMaj&NTSgKL*1Zmg4ET*uZyRY+VC@tJ50|UEP<koIG#%7Yz690q2wLtPAa9H$MqxpIsvuH(Q}U)vuI;gXm${bnQPC-^L!G|R_CZ{d6t1Z<{|@WJd;dadHf1ePdUycQKL(Jl`M~g$kh?(;_!Se%SR)-0puYOIbRPiQfYAw>rd?GxfGrc@%=c@B*2wC+UBEI#?L#c!+kQ;%ZA=AN09brA?to*CJSzzK#R&zi$LdcL6>AR(xwHO+Vnxw@}qDr-f}d9^Cx-Y2-16k)+ccUxYNx3x%5*)52M4!xtd97=E$>8rSms|eup@tD9;><wq;uS<#1Ko--oCzgYP+9IZ2uEl<Ha8KE}B$&K;qI5KkM;%d}4gY>%?Jo?}0=Z5vK<{aB<WrmPJ6oU!CbDKFF3kYQVCc#*|-^PFdE$>3W+o3>`!-kyv|MkXa5<O<Wb;L!=rXIa$BiS)s<&*a!M1{>0CIi@waTyunDsejx)W$0~anQJLw`ku!T;=F*;Ir%LLaAeyugSPzvD>>os=1D{I0M`S24^t!C_R3s0?FiRvp7W3km(l~aOizbjUgWtT-%Q<}EnVC1+V<47`eRViTs22nlET*vhg`lfF~gy)UQ26re35I8y)Rt1dB$h;!{uIAgl&{-ulwvh;V1oE@kjoeyM6iJ<MaO}@Hc$K+k4||X$g^Q36VSE?W#qBEhV1o=7`=AJ`y9?82z3Y`IZ#<9-sd`d?eZOqTdUjPmDRA6mvGI*!kl3CI0P^P~@}Voe<Oh*rR|7@e!&N{Ed&$BR)dk_y`@N6!qtShTqZ8Fi*mt;dkM~&40%pPX0UkDf2(0l2dSq{CB}CDv#!`&VQ-Mr;2<Q9A5sr@Da*?hw}dh^FPDyVB~Kg@;y-KU2x>(e}>=D&*+g`=rgy_XVD`k=5O(L^t0e^(eF9`;(W<Z=N9=aco+UGeiZIi;r<pJftbGqR4aTG(6@l<1$-!Y7d{HO8T~A<EYWwt5tWmu)D*nJ(iN7lf>(hYMn9vHS|GQvM}d?VJqolUsv}Xo@kc(RT2*iq=v;v|7Cs6zwm_E){>Ey0LjGqgCL|QX!07MdNRn9OTjIa|Rk*a0F{+>y@ugr^La`pjm55-m=oNd!B3S{7m5ycpd>ku`XO1vq!E|Qhk2CZ85x+MvLO2)yI9qj4m+NKX3Rzcf77b)2d8c?<_f>Ob4<}v!pn9`%bRu}2Zsm^CLxZQeNxn()MY&K8@a|9*<ubXHdDDfuC3EqQA)*x-Wu0_hQ7wGw?n82fYVX^o27BqMnlmY{nmfY%K#Wq=#h$=d+Kv0eKPmhClNaZdS3SKKLN}+LTjgl{&3Zukp<_dR&CBnNOK>lg_0`hM*N!BfT%~uG9bay1@Va1J(%869^|hJ1jwZ*a#=ViV@@Ruft1G_kpQvBUz9VNw$~gH<`i9+iCOi?}JLUZ{d*Wt^X5PbDO>n?w<((d!;!G<0X!*wzCg!Z&S1qezwf+@97d7>AxyRX~ZV0?~;^8BkPEIKIK#lL?Ys#&<X{g5Wwui^${1WQu)~a+vrElYg$W%Qm_w@s9kG<ucUUo#%Qs3yfhm$L+zBzZEyfJfWR&BpO`Hi%s#LT>RcCD#$N!k!`d{1WJ+cJYw_qYcF_w1e$9OUolToBlmx6m10u4URmbxq#2?)P$YutH|@Y@Jv$WuG%NV||&W37y4x*~_;M$>|`@byoVGD1Wq)<KG*)c;CH;FDv&)<v)BsWL$qN+dY_?7eCc`%6%*Q;cbVrWw}Xp{)(HZQjRa%>y?|IaQk8R_)4*}_U~!Wxm&ztxxwJ|s&!yU*0jubvVZd4DZji%XW!W4zFnW_*Q@v|F3ZW@(KB>yg=eeHRS$1e*$v{Rm;2URsy>WgkT^GPer`rqrrxiXIGfcg^3Aff6DP>`GgAT=B{%ae4nBUQSK`ZMX39sr`@~)TLwb8)+2Li!*Q;g8X=P7Oyux?4(^&XfQ~oaS4(pI_hPwF9N?IeoQ_Ta%kH2@UTkdA>P{LK!2PVIiUNPgA(ACaZzexN^_I0|)*GSCLEspm*&{r)@`#pPgURht?vX#qJaSpo6#nix-gKq^^rnQd$!>cTt#lI8xq%(#Yvxb4MGHM5>x|ii8IK9)}a|5}L?Aa(Mm96bRKeyMh7rf8KGtMUe(X_m{Q4DSdo~V~ID79Dh@o|$wl@5#wCHj8O`y%I|<kmIbaoPnR%yHevy^*<tbnS$b&bSkwg|1B6msH#7?cJDr_OU7Hb$p`6?Mc;~8s03u{N%o4*W~SC?(Naw>Ea6iS@DgXE}4CEp4B({TF1W|N>QWyU#5Pq`XA^RJR--$zwVXI+b)*-`uWGPnzl-1>ogs&hXvu4*zIQdI?0=yr{z(V6^Kt9R<2&c6``L_J{bDlKiT=o+a;Xjf$sC_qhK3-)EVkKLoCUecJw>(M9RyFV`NL_T%XUqGJ8zkA8~#BPy5dI9Z>_bho~v;YobHmb6GvSM`acFN8f|Vo4wyop3K_ht(Wn^ZepQtUEFu7bKY&N<)0<$GB4UrKP4V_QsaJ-<Gr$~zW%}cA#l+9U2l-RoE7?RIbJpp)4evVee9CwxcmKyqJlmlQ~aA`li=05i_^#*;e76o^S99t=S>a#pyzrO)hN~!x-jRrh5621YMplubB){d&2G0c@5dkYZpq%A+mczT<*ch_x|h0#u;D{lnW*et8EO-375pO9-5uxqTt25}dGC7{hHg<6oUh~NxpBI#7Yr>4T__)SZ<F=ZH=Yy9Qe7GPB#NbhYHAL6w@<h6&54V1@APH`KlN_$-ch&7MCA2ab((%g=D9tbRr(oqvwB%w?R55^?swd&`nOP=n#i1ZioD+)D3Z7~%D3IUNzC$^2j9whIapsl@1ArAxYgXDYGz<e@Q`ThSN_TF26blcz3O$ho9Gd$r$)K8y)A*|-Z(el_HlmHW4w2Q{q+65-+XV#Gtjb*%-_5utNUxqn&M|siB<KLtQx!`2Fr)UjL<M|fnMo6=hLcYaBS#JWM;enGUpn--)q4<>#eG?9O%2;9pXI~ni#r3F+bxz?`FxL^owemx6AuP)O6n0siCjMbIuB9t$5h|NL=Mj2|ORXUAK}qI~7@7d|C}w4v`#l#H;#q@s*gQ531_UpW+df8cGW;70>uu`EPTli$_9pf-eT!c(X<I_#ga@o!a`>&@ykfx=r1$F2~m7dD~>CxX0tJ(pQ9<1UCj=2wvpA>#ywJ=Je9TLPJ8wRDv_qP1PT$)5W{8tgK3W$3p!i^S@g{$JKn+%{$0<S*z^Ge2ZevpdNF&_4Iq*pK7q|><pE&y|;spia|~**-3q<H_0jTG*LrM6K^{EWG~TB{i6P4%-DtbjQ5<Stg|j9@@1d+N)8owsI|e-@?N=KKMO5yaaMbygWrYTbY9|2AF-R6%9i?W)=wT2BlH2{2u6sRZnCehIOtugUckTV<F%7#`p$QU=q{l(UOO>Et`J{`5<*A3UUHQ?-I>jL_cU>~J~L21xLAG~_mFR0=&Rs$UL{ukYB`x=h59Y@YiOIe-Z#LvOMc`%9X#7hP<_?qYJz*Wf39=0emL|lb7&jAe!<y+W2&ippTD2~H@AlTT(|K?2dW4A`q#K4#JTEvVjX_eFEF;RESjonp?5=1iFI+k{oTad-XEbg>I)*bg7OK6Ramc2Xn*K+HB?U4SLn)6YaOdmrk3-WBYmCOSFIO`mQG9eBE3E|C-gBh?(5`l&ZW*(`nu3G^*C#*cj&LYa(b2+;{4%W1UH)NO`)baQ-X<ZIe$yvQ0F7&&(G2Kt7D-ix+Ak`*?OkD-2D|?*srRouIhR37w;)O*BRjcBnEpMgXPo%z6V@SzaCl|WF>}`#1F;2?mg~C74OydJT=65K)$S&hMMU+oOW`uoFqTc$)Ta43F=(g(0yFrsk$%&eTUaS#43iH<uupxL*o<?aiTo23YV#B`b?SZJfWXZ7vb$(EN)W$bQjsh$rd}+*Xk^0gdY-vnBlF-obH=?p76U%e3!cSc>cgO-m`j=I77~I=jbm(w}+PMfHPU9vbOdHSooHjCvI|l;z<=CI--fUF*L|YcLPp6u^}`+G*PugSI?r}OgYkd3`^KRek?CSa<_T)nN?7#waQVu#hqTJw^%&k-{V|CtkgbYZ@TFw%usbAX5mF=zRXo^y(+BO&t_Fh>R;8n%x8^Z6?vQ-pq^C=^kSLd{wPm+ao$5}r|jd56t(mbHCQxrHn58N8*B3`LaWpXy_Yq{Kb%prpRVJr44$vnh&@Pz-@R6(t4sAbv0WbxjZnlJI!(dv6XG`R%m{u2GB=bda=JLr>&EQw@8I?G;%)b9=RBPhd`iu8K6G<sKy_lKdWl-*jnwz}e9oPEs=9+2z=o{v%#-gstkkMe>J0I$(@U;Z>(xsl-SH74R#)G|n&HnfOYA3RW36nc+o=$%_VaYJ;G;;-VmZXQ&>bLKvmP?YX{+)Ad4cVrSH)8IT{Qm!@tu0Wo3FQtbLBo}Y|Al6n?hL`qLb4?4E3G~rmGcBTi<r)b0Ru2bT@T|_oe#KsVwi-kE_M{O`mcb%g5A0Z=P3=+4Grtn;P%Tm96My2WN%2M8_%NT@+d>M>sv56SAK(Tdf0^Com(`MZTm0*ox`C3^mpBBSAt8)lbSMPA9p5dA}iQiMmq^bNlM`-e`RtZ5^(j6PL=H#Wc{ZyId-|sYbztYKpu=o=!YrQ`uBJCVM(-#N<F7F9$pNh`7aB@4o0v)Z2o$spDWqUp-C*vAu62O=ERu^%Sd@LJ#mRcBc3SILZ3`&`LD@BG#DN%2(wqeH!bT-#dv;TQGYOQBb!tUw;#GsrQ1+-?7pgQoBSuXQ#f0RfW^(^ABKM77={EcvEx-+0+^2d`4{5nYxl};Y{*Ido9qY7V=!Z$y4-Ygcua6toDex&K=G^t?&eHXLPWJal$MoODa7^%^*s&9<z)~#b#MYF4v=x_(gg&`n?`}PLe4^ZS)h1<qM23GS#QvM?}`mAx`O8B3~|((~#o>-UM`}q3EIR^)@hvKUnSerihhprU<DPDuK1P>5N`R$yDbrSyyyX*Lc&_E-ZI@d8c!_><`w|B1(0T9Iu}A{`B@>AFf9uo^`srJ>(Z556M}er-izTN1PY%t2~e_O;1;gR0FYyweTZ6d#l=x-1i`=;ui56z1YEkyPMa^xzXJxeA*MoM04*XxOjsYEgPWSE7haoR(Y*>Slvg|+*J7}HptWGJD19h#PAH$Wr_1i&?7}p=Rvozcvk)7ov*sG;&_2N;O$liMRUp86Zdr_+O#)uBxA%Y#5;YdL!zPcvfI+RgOOD#E4i1b2lWE6TqLM3LId>e@=SS^I-%~9+tAb(Rd27m8X$7y1w>O0)fLe5>zxGRTvrm+aTSpVrxUf(hPA5M#AS5QZHNW<P|sI$^`CIHw|GPL6wj%{stLBgAzD)t)a)bDi1+(|c$P=u%sh2I7VmuM(^$Ujyd%fs8*GQ)6Oq41#13(x{DJXh9C1A3@jccP_w<b%A?u<!NwS@j#`5Kdq0Q=US<OwA+gZi$sFx8n^b+&%PZ0stk#*Bg^qb;-*_E}T%3$*I*zB#e_cbCe_OlLLUeu>GAFG4jCa<Hatq+UOK)1m%!RaY(7bX&WnijG-QGWw;D?L^|DYNy@-m=iAUMI@gC>O{Ni5fnjFEr~E;Qv8l1y-rX#6X-bQ=IReVNMgQ+)ea+u%7A7Q8}WD+e&O!x5JluSg{r2CfQdcG56k#b(ot(f7wqQR}G<SlH4Se%mt6$S7p_etU694%H~e}4Y3r%S@XOcjqRr^;9WEz*5H^pP9#7VG~|A<mN?m+Oxw(q$A~)J?tSaUv+~qRFQI?)^m6f|d_+(197UX&^QQco74bgI+SG(w{pDSvF_AQ95m$4SzK|8#79h%CaUOn*RNK5U>U#a2oaEd>eAig<9<j#_;QJJ0^-^(*TqTFX@9t`qHxMfOWOaG2Oq2I>*Du;g%+>mKVvjsMR9@)(OglTXTJxknuBH<yTT!-=!(^%)g5UW|s5c1TL#`k)@_D?3dxaevh;*4OzW1tnnNm7)S=qW-2E^UEnriNC_7bJS&#Q=+G@n_6jjXARBZ8_otCT17!$e)|BmU<k5o~$FM2ioCW?$2)^{kzZ5#4nrQ(}|F$KnQ_DbFhLPok+)UJlZCsOq{ABc7FD;lrTEuZ$dmx(X3%eHdT#M61>krE*C7^-;BxnCcDMtmOX|TI)3yEu2@K;ULnF;u^i#yG?ANcTM%H-tBm&o^a$dc#@k~jlYDEZzpuU7vA`rcvIWtb6BHx>VDBpPNp~2iGtom40KcdIMMjeAYE-$H`Si_y&bIDE@Z{sAwpy-(FH5$=Uv1E-ba+<2WU$cGBgeeIU%~sk>W0O7ye6s{l5A{y(Juw^%^l%UB{T?Qf6;{lY@!RTEu#F8Td3%Tq$RYN5GlSS-YFTxTU>{N27xBYsV*h>kDb|ZR$llo{Pj>x!L&`->*M*c{qNmUnUb(s?-X78HoLknntw3*}|+WPEct?xa1OJ&|ZI{h7kpKm%K$hN^Dv@SaBKt-4o(Z;`VwWbC>8!YLmBCx7KH|p58-#f+cTH7D8j$60H7NKTovX2jIbQ`IdYFT5i%6^aG$qBUx2mLA2KxZSKFE5l0O*Of|xejgu46${FG_q%gy~kd@hiM9$8T@v^U+Pb_Xd?|Eg`Lhrz4oB?v&!|LbN@Ti>VsTW{_O|HNK=C_{0U;CI*#SEz484O-c1m<RmEm!4i=E3F2-w(`y4I}>VD3J&c5u5m>ng1es^IrU}xp<1N>H|_alSETJkU6p+)Rp2dMxl3N74A?QJRh9<4hu3{&lFF{k@5yCZBOEwu0<oK6WuU^tdP&d+j^`L>R0^^nq<88L*QRMqV!Vb5n>8+p#E>ffu3MRe-Zf@50O!@n)tBCi1d1zD7Y#5Bl0nJa=yPFrmhe^ISI*Gsh=a3u?I2f__eG~zXA$)`mlUivZAcsP`_bc+CzbbV2z2=%EnI`NPNz6_;D!_FWazfZ;**FjHuvIX!bg?8tQ@$7wGHIy1T_^@(pK+{3&!_=ut&W#9P!gn)$&a*yf3PgLkLrkSnlQG?Vk?vvQ|ypkF8U|4E%k<n8YuO)9gCzvyp~+GV<p(_40jrk4?`@C=-Jo_1X%W)Od|ma*0-=Gz~HM=o+TNADm@p{-aiJK0E$M)*nNz=-xl9<0^V$jCU(Q(cJ{+eMZ{H=QFoI|t=D?(L;psw^){?F4JCl=VTPH&l1^2i9d0>;7p@f3*7^q@)JFzkm|ItM~P3@DWVKD>_VcnalC0TtjST1$5y8Mn;E-zseI;<QsCmctdwkH9(O8MDnmkE$8DCe5eknEFyiz5s&ja2$sxR`3_3Y!{3;%zaSR-N@9_*5_%UsdRv(MiuSC+k4G!+B)jKsJsH1v7|3=D8a)HtyNR3yatgqSjd1TVVxBsPH|1RDxqt}Gu6mxj0*TkeBc9-%k$Sf}%Dn9i(6Wg$hS`ph>J{A|+F}>bwMpplI`1*Oc}Ggx-32c82ZxrZ`-tlpNyK<VFyVYz%fvRo^FI0|@&I~}D-<UWGJ-3suF+Q!zw`^TRE9PDMU0v2BiYNy&UjDGB6jdcyuJ1C^J5|*M}iKcb)0M@|1?<?MD@H&)LvV$1nsP-2dL(tyPx=|`<TJLTYW?9(0SmwpPuy-X}Xr`CN`rVxy1k8C98^yiG8j@Jk;sbIGdQm23YQn$oU6Yx;xRDL?Q_90U2uYbRwv`f_Uw%_%aKLLRy7oZ-6X&v~v-3HBnd3;^mFg^XXel;<bknFF6*AFb8d2tG-dKkg;}@o`=k}ChloDobrJW50hUqPro3f+y>9DpyUZ4@Bm`HOl<2Q#?N=N8uXBem&d`sX6STXW*$FcL_HIobMW5R=!IgUJd?A#v2Yh4XNy@gevG~jA<k|J(U|3RIn@H0-b~C*1$^<38PjhDJtpE=?8LG(A_D7EA}a6KZFnY44A+fKEEY2MzP=nfK2AUS5}|!N(P{JWgg(HBosM>lz#g<DLUa+5G!_r-R(z_Rcr%NL(s`Ij*IUIw%1dVcO>kXMY6Eex>;~REL>yc#@U#hWb<^-pS?^L!=*@Pbj?ShRRpn1|Cf@On`gJVZS<t8(qmr@Ew40nt?#w=L`!6v6MtEIMYUYCsH-Ew7T1-EP=%AIa>5I^#XXHeA9b@V1y_Xn+zXO5~!~>j9*4P5IN3|vr@M0uy19hH_<WwZuxG~=NIZ*9uqNuAAdHgl#`6}Fc1i!8ZUTSZ6nuV16i9egm_xVW58ZfdISThOqoeUqhi{HKPy_fYk`M5I_>i$VI%$3;U9%$VjX1!)1BVT|h{j`Jco~?u8D)NDLfm6%%dewkP<$=h^wb<BxvZJ_4*Cf;GFSxTsjF-1!i#yW3X?QG2;Nuc#zMg!E$=KT;v2u&`wb-Hzbg>Ka`y%-fCid<FBJh{0v+$s9ke7lP*X#P~LS-^HT4C)!M|!%TNhie=B=A=?NA=W(63@!!_(lTm*Ps>i?Fyns8XJ>E)|}DVF?^hQ&~zDdY$@2L{$v;~QfY8KN%X+REWo>2P7HfnqU1C5Mlkpl;%I8(fh`AR{=i=e;a}8}i_nbCXhw+HlHSCo_eS5(B~Rf?czQZ{f)mi0jYK_~7`eNlaT+-IEpf=_fQb)?eYE;cvOY{4(a(%IZbGIeknQKN!j#Eu?CE4!t^*DFASd6_;&dX<GojfMX7BnFYwOa#b6MM5i%y}*@@Jw#uTbw{DaYVh-hjR7hiCE~Ue6=w>@s~&OaMO~1$~mmD@fW;=xaM7{F3lX1Z}xXUQM)KBe3QiN?MHv@RZ)DTGPMI(B&X<-c5W$?C24F2R@agFIi|r0y$tWGVk>P?P*F6zb6W?4_xhuJ}!lWPvI}5A|pSN)$=BC%LA!>DKi`u!M5wbqubHx7K}hP!~X}Uqdt*Q?V-)}%ua4q`xyz10jIm-HC=)(&&0E-L%eGp#;Vg9`S_8F{vcUDe8&&*d~bppXEC0r!i>Rt<jI{-smS0(M1@wz171o$dz(y7C_RH-uU6;M%bUThGnrAsX9USZpxR4}vkoeujhEeu`@1vOx}M&3VjTPiyfqP9Lm4yf21y#g;lH5A2(k`7B_4M#{Y`?G1Bq=rg61qCCTBQa%nst6%dn1Fn@GEZj4^*h_P@jCK1|yrK7gcsgIIxl2ruCp<fa>=y@N{P$-jm!`~+9OWLD>4a#8Q6-80lj(7O$}1REH`r19)TT5uD+QOx)#{WbO{6YuR6?ANtq$yDOXOsvdsw4ot#QwA>g1mWtFJ(6dlGVzjDGm`EP(xzjr>cZolM8B^@r{5y4s47@94kVb$xp$DOc=SyY&;Bk}_6|`^9>Amhgt#UXS-S?=F`2>_;E7fQ4~~dcwCGKc^$+47XM!phGpD(YxZyvMkFD6AF+}e50$bbS)4Yf-oiCfpaZqXzcAorB`1!WDP2ZyK*5?sRd=owT-R2Xw!2+kFiJQd%EYvLe`xSo3Xj*hN5}c<FqD6i<I~8l4j*m4TOOQ_M`rx7OXD#Ui_;{DidwLLW*&%DUiui~T!_(Z~6HMPgbnqlNSpyy(#~&VnjV%MemWvd*18=Y!bu@wZuY&L6WEwqhg6BU6Or3$8bO7(xFkgB)qvPwq%a^b}*MoIOph*Sni&-0PN9}!BKktIvOyQ{(c%}RCM0+C{@8a=Skt2x3+)YcbM4GSBgOThCj3k~k{sQBLCQz}D=`(bh!U&=**29cOKEgAc%h<`!sA&r;(DRYm4q!recsCJ`c?Fu=g_)eHVDmiuqWO%mQlL~1Eca1893Bs$P1VRz`3s$4EW`Ku_$S|^WrxAQ%eeb_e6}ZeZYlBfJ+O7x>WN|`<J}9eK9A7imq5N7;N^!%QFr{HpSf=0#lIzUXEqY`3VrI1U+_M^9>5B>LMj(Acl|Q+2&WP0>Bm1DPJQdJRL$VdOl!A?Gu9u7eomvrW$^D#e1>xv`$+tN3S?Z|1Sk8WJ>P)De}E@DiQxYQRJ(%qFCyA`Dtx&LK3#?vn8H}}X0BfYm(3V|0QU{Uw!VRn_5~7)he(#}+w}eiJd^}1c@i`{4^Qy~m@o>xy%%eC8F=v>*|nE~1he?<F#g)Awy7T(IXr+C=i#?p!raMJe4cD(a>f#oISdYWg|4mP{aR`%3+iRy;mm|ehw-n+F#7ojy{mynjMdM;(HS6I68HC_zh>-zoY|E7v8UNYLLWkoCNff8#65@L^-!BlRMY0&TumEH7Q}GIG94&&8Tc~{`|&;VRa24v#-R8gv~VR)p5)kwjK`5@aDd*WV3)53X)l9j)sVKAb#-iO8D^j#!z=0qPP|8($$W(8JCWM$%wRrF+lFxUb)@|gxM4De9z^bDf=(a9%N+XZGHdVPMLmKX|3+H|SsPjl9*n2Qk0R5V+QdB{2PJ32v+CUGf*}_`X|lWVwhw_~XIn1;jY2LygWF~Cc>*FCJ9rIR+z)JF1_O+}hhE(X)jC6m=3w&Y$mV-+@NQ73BN8x!dD;6Z|0-ndB);@$dT-*MI)klc7zK^uYzM~N^N`gM=*rh1Z%eS(M6cF^f9sHyT8skU#-_{w$^M|1-@&uyj1X=>CyhVw5SIN`#%8nN*+@M0*R40z+vbkU<KD6K;c2As2KqA`91gL*Q5pF=f&N{|i2V=RZZaA^#(!Fljhl}@@&WUH?Z}{d2kTk`DxAqk=uKuIUIC-J(bGXlw%I+P5{U9B^ME_3`xd12OYUlezqN>YpmU*siFH1W{^!D}blQ*u_P0O|zXLaNX!(m|w|7SO-$%C3gSKZ{WV{L=_Cmgmp+DR7U3iFt8G9|^$~n;ZIeJ=^JG$A(@~YIa0!&(s-5!jM?1IcswthuB<d3{W?p}pNTnd$Hp!t<4VH!S-nO_rN&I+4Hl1}Z<;_;YB+m_58eoL=!p;r^gIk*dtX9BHl0<M0Kw)}u!(hELz1&bD<Q3;gT7`t~4c4s!;po!y_^t(Hr%{r@dQ{cm&czX>P30=dv4|%3FweNzP>)}pqcw_QAR>F_YSpLp7M<R|=YJrV)(CI_yl*#T%<*8$2KYYSU_4DjK(FgzU2PiWOji@9H!asms9i~@vsr6Yjt~}nT4@_+fodWnTcR{(PQ0y`^EQ9(ULW90$Z1y@-+N;gT<WpAYe&@OKti&WSGx7#fwjY|$2D=pqa1Sl0V`IjfgM5Ed`^WgL(`bjuFlY<vUkZ-B0H$1l7rhwU-HJA)(z-!dwhxi96Ig<`$XlrZ4^z;iqaaEn+GP-J23Rm2v;xWSL55+g-^CyM77d(0>1Sg1kI)*EO}hgfo^NwGO&h)>%G#wp7s826+`k8D83_GM&dFjpY_jDl)1O_`V6wd`fLv$8tF>@#DL#BF<h2>AbGsQI?}W2I^VDpj{%!#o8q(XpXu)`NCX=_>TjMQkV=`lnpE>_EXV0dkKXHF8uyG1V(3tWVZD9?6gqm&PK|JM}tQoT#N^Q=x#$%X)1zC=Ktim_^0E!>s%!mA5OCNLaLN0>)`zZY^By$aSX2Y{MY9+IoETDUl@c`1Y$6ot`KDI{R%D|;0Jl)F3+NZQ+I@-|??HCL#zJNx3I7}woDx|D8<IP?4s4^Onft0Q0$+ndF4f69fB?hqe{m}5kNN02SSx1;m%|T#Zb8@nt!xo%PJ&W*eo}l#`K_rtGc{{wWXrty#_QTasLQ&RsIC8Tv8KX5p^~NC7x9I9>e5$h;`7CDcZY(VxhBsK3UhIKq4Y0vog_#MdV=c`N`g)vpTxNA^Ip}#BsML<yE<hVrBGD<(X&gOnh|jVUU8u=erxA31pINEXz@`Me&2`AjW{@odUfn<qSAoE<AwheQ(JPU;*TI(K=uRGfsLAALN;#dt<>Tn8$qCrRy_@Lq8E~<ZMJ<zOSC4j-K|6OsllovyMKrD+JpThsJ_mHK4|RTp2Ae^@U9_ba6lW|zEp^dclLIe!sxI6<jD>1rDZK%tI2##uK(2;d6HxjWw6r7EFA?9|=*&KPn}grf0(zSaw<OxR8Qn;PhV`%`anuqoOfKFrn-|j>nKC&CDU@k40gczX0$SI!a%1uZQs~h+T-l9`tU%%njZ-Nr6?7O6m0ClMW?)kdYo~J19V27gL5OBHQz#4lHgjbzZEgo5OY~v}9GHciRY1Br!;^*RoQF@^96xY7Jl#u8Ymj+K2~BLDQ*7ja2z@l`3M-)aHYAVre7JN4;}usJS#YrT8|j;gX_{^`QhQ-98)28`qeWZM$4XE#+h+XbqS?ROEGm=F;lcgNNZDL)%has-oo1s&ecZo++Dt~tK5E`WjV50+h#tqG!;7i$1ka~Jr5f;eCUs?CF_LTshVd=-pj$K1gzxxXMHqRl#i-^*#vI=;LTpL<%EE)?;8y_juVphN_CS$2^rt$MPY@;_{*ajm;W$EDHuI}8^_Azm$rL<@RGAi=?71L(-G&`lNB<f@nTEEF3(<$2$WH^#)qz@nQU1@|Sp`1kAc1T7l?95FLtfU<?iz6YESoiZ3>wX+-<gzG$I4hH$nYgNRt~vq&s}NOdi@D~Jv{0&8DacJ`%Hd%73{`M*uKNu{Tp1}Ytg<e9Bo9sCJ!cuQYzbcT^}_4(`KnEX2+K!snuz1HSF-YXiqwP&$XG1O`+CGXt@DeRG_wtxl6*yU9_((95EStM=9kD=o2SQc8<x{tcAo@;<w2FtAtdZfNB+~!Q|eygl;ap{|nlh9K~c|bnpyx%H%JfL~4%HuIeDe_0Y2#&n^WIx4?mG(A$=9`Y5#BfySN%x^=Q+*lajyvV%>`xu04ZAjd}kPjKHJc+~)%ZbqNWf*Lj9*`L<$C}%l#F1l*$hRIAc7+`o{;)K(+@t+#Pg;eOV)n;A!pnfasRULtriNfeaCC*fYCP8g-!j9SurxcqhQ-gL?rPfrNJtl1)Vr8T)(`Htg96%r5g^#<8B|d^2OPh}sgo0(Di;q(Fz(peqsW#)!<BCC<J@nu&>*rksMO^e?6?d9!vRd?~DSa^6mdE&Am3mxiQQAavdp0*JgH^3Y(7dAE7wia_XWHxvlj~Q7J`p<xA9nMp89AL!-AS}h3bSiNNSj@s9AUDj6y>DY>?D)lXR;s_GSdt`u7ZBqHXE%h{V@2abez?z{n(<t^rt>HD4ct^nNoj^(6^GMS1yven=1!w#%BOct3VllA<dPbR1NMpY%}gm#(8;aIEp9t6QxK>twx`=)9xTOZM3;^oA{lrO>Uj>TMpQrxsK6~a@=iXX$QwPbnIs+&>9&lXY-`fd53cbtH6t+Jaa@JvDw}x1F#0?ve1FmXvT8n=0b42HfKy8<Zd+BtnHe+jO=T^Z$*FhYlAL%d|PGdn{BCZKJ-n7KkL!hwN|Usu|QR=mLG$nTWI}$IPX|#$UyQ9TBgzllW)A6mhZDjl}cH)q0&m|WO4#c)@2S9DFbR%fP*3K`;%UjN1|(53v2Q&gS4Xpno>5BrzmXxl@Cp=$uj}H!}>QTZFX55$~U~s)m3b6=wS|{tx4Q#bi`!)rrSNwOjd0!Pni7U1j;(cuBIG<<^~f?re*@I+h(a-8Tuw#+ZV7>ZlvB=9<$R$Jy5~q-X5@ds3xDUE=MwU+vH11tL^ouyNocoC2=-SEm0Um^9iFtKB!bqD4Q*AMi-_AgEduXR}Rk}hq@-?wQ?l?w*oy*kK`S?NRr6~txS2jwpX>GTt#X(GMyxXcK?H#+~J27ik=vsBb>jR#$oyyZ^sc8z^P_%;RG$LYH`ufC!9@cFsCvlR}cv{J2sIvSK+V84bH_ksn4%us8Zf$F9vKDeOWtFB5a<z%`eY-;TiCuCFpEMuBPlbo243}cdjit#pctRy+n-GWpLJHjhZY>gAuhU$+Ws0PiNVE%nZ7lOc;|xT*;zIy3Ih&(<V!|iuJM5Y+h`p&5ZV0&$6m*Q4TVC0Ew(*+p269X%5e4X+s~Moq?!rxt3|O9iz0YM19#v)d8EIbkfR4ecI&dESqJNYwxRI=L{T6;dGmqsVovzv^m-F*0Sv9Od55XywMyh8<niS?6tEh=}<4r=KUH@W>b?B*(1?l-f^BVtq$4@PLt0W&WbeIquDl7Gt=f+26)b7rDoe~t1z-2v)CTaO*OfuMh?v!h{+8#_SfirIOEflt$6l;)$nwiiE6T#Gb~1(v~BiTIWhUO#tIy<bP7hYV2|2d*%P*YlfinNQub1Ayqz67X<K@n`u1^efc}_F-z<J@0)L3VfWK)-MTpw|0+BaRPqNiR^IW>cx|23T*VO6QEZQU1QW(x2v$@WxmRrXxRvzFuZ22QaIGZcm(jc7ud)#KP$6H@%Kdm(R_r{_mL-k`ePy2|)kz`sKvf65Llfzv0TS`Z>yn{A3Hp%Y3k|v_rWWmUY-A4&25ldXg?tLOGmyE8ILvG4()o*ie4W$D%b2psrYI3DhEkc+av}~K}Zgz^OfJ_+=KF5|~xNNe%O^$ha{z~i12P1Yl)oPT<+)otJ=7*aeCfhtJpWTf!(P~(7#LrE(nf|7CrWFYmu~Iow>{Zh$Z8ffn^-7JdC2}Sks(N5{4Xeu)ES3bVbv5lWI|!7q`Q^zrJ2hl|k;;^iVrAHGb5WD+r$H*SpFlZL-dgE6tM5s6e;R|rM$;<t85hY1HoQ%;Ibq3>O#ZOP6V9y-XJwhZTT`aNl0=Kp;g(gjduBMotk?M>JGUg+xhZA$Fen?zM>c%%McSBZ%Lt!Ou;bZqHgde(*QRWQs><4|aQ$U0hkZ6L(6whwcC+91sf^XcXg_?G#?neuD8ebfEiGtq*@<K#YaNz}aE_U@wfXHelb06GjnA{!O@^|OSR+*?!`rcUhwSfg?zWNOJezeMjOe<sXlin}js45C5|(GNA;W65XTJq3IyoX>H7djU0;c9HJEqLk%I<~{u=sc)f_H}R=4`GG@4a9s;zhDLLy>Gsqnnu#E2OR5hx6xiBX}0h><s6an({)n^elV7XEXRSZJYCSSPo2YvTYx7ZANIGt=sg~v?82!pJDYVXsK*Q^Eq|}H)Q*nVfPHkv`>2$>B3{#Y^&qhwzc6L(L8IT^CH=zx%qv_w$$}(hI}~dK444Fj_l<SviIjj@>z539t6>>``id!qzLD!3QN-*>-o4=a<uK0uu|wnc<k8kVQC6l+7!s1Ye%FxmNq7HK4g(pMr2l6o`<v($+p&!)oj0&Yn`7Rt!?Q^R+i24arrrp;T(Q9lAEd{S+v^9nQL_;oFVH(@+rf3YV<R~w#UiOY7J-TOM5+>-=AoE=8udN!{}sCBhL1~XSFfjB3N7`lQ!OJY`iTmoVA}Elb`Chdl9GPW1BBOw==v$aZ*fHe|%&I9KSsum%qP2Tm%K8HH7m)!#fQ)wvF+TGX*92BD)DB+WY*G&*;7cret4!TcWwX;oM-Ky*oa#kAjT!F)6Y?foWNMq^@xGtKo&g)Wpbc2hn%*SsC$J3i=SnGp(Z>G%^wHg^`A^EJpWo2xD2nE)50w`USbn;jCx#WH_^0>u}3MF}c~{Jo`{Y*21XZMX(~AKOe@9uvN>AAVc`Rs9tERTX|NG3v?|IlY<|KXmvr(eJG|@$D*=luLLbl<X8=kJ{!#_59Oc9iy%sP|B+}0drky<y!>2oFXoB7Nb6L@bIgg9>FEM`L~AR^t2Z7`AhKsi7$<@;B?j`#%8TH7Y&ii-xv+N^wD|7D?EDd?lBdH~E@)fl70Qc`e)BB#!&nu@2`|EfC?2@^+3n%oKB9crI=V+g^t_Y51B0{@V#+8$mT0+QZHvp_A4EoWa?p_y-F(T5?)njy>L?P0bL`!GS$8AP%Sg%o2x`g5t|I<?O>?bQ#YIrepPy;(=I<y{a5aiiGQYfn>~LQUD!38c3L}F*;vKjVeNKpAfIp&(Ze$md_z04PTNl+Se}0)VzxUDW(OofQz83moo-EiuMOxG@*mEUJF=5f%iO|!Hp`eU#EVeZ=pUYvb4!6yXc|KaAFOoa&%jcqu`Q}909G0bUT`J#}g==u~dF&M0NkQiGFe+J5^a@LvjFcPQ`@xIZ$0591gNk62&PR<<<XY@5Ai+YreW-{e7wioZifE{cloHC<j!;CeV(X1cx)*aky3>Tn*Blk8PZg?JMM^DbS8Vw~d#{RMpqH<^UVd5Oenm@-?w=IQ-xtFxwD(0Q@)?StS*Xx18o>xAMEm6B@23*GSBlEtA43S8kKJKR3dQWZ5q(lcEQOcfv*`XpDpE!$|E!3yN+M>b4H@Bn;XPk;KDLCPi{2ka|H3<Yh<y2z`MbwNIVkfbSLRDuw2x72DnLUK@spf<OBrh=MWOq`a_rBSbeXRqB7%gz7*z5{c0F<<cNF*uZp4#_wZ?8lTMBSN=Ig4Pues5BV|N;fB4`1wxG}qtxG_2`@^>)t#q4Af{gnA_jrJ?L=aZX{(K7#x6NB6`W+$HlZI_WcL<DIHc2sd=d=n?XRJRcR$b5RaG55<t_!Q+{)Oy8YPk~%TrLf?vEQE2f)~D!`1^3EANEp?@s9Z&5y+GfTE|AIabuVT=F0aTwHAQ!?QH8ve!h784B0Jv1?tBz$tqXrwF~}CJ!7Efx0oD~<_llHWbdR0r^Mw(m<kl6`r6YJ1{uRnELlwf^qB}w97?g?K)2G1ajNRd<=siNj@~HszqWT?+L{WPx3rSP#K2-(C6GfP)H0l_ckVQ~0R>ow^u2@d~j7jm5V_V_Gpj8wH+?Zd*_uPubmxBGdie8oZ7#7v#*j9>sOD|%4jiP%aImLEQiuHNiBA8jU?t;F>QqC!)^Rd|A7TS+V7Tag6=-<NFP(Vvr1ixfH9|~Glz?Z_@DX?s@drK8qwxVZ>?m8ukcv~XUrl@?y+Q+EJqIK*$T62M~UsV4Kw=7m)Vy&*yg})cwJxj;<4u$=s!f50b!iQL0Q!yiwSQJr(blZz~K81IAE4&w+DpZ~>0qeqaip3`{QjUswF4muj-DfU#kFeM~iX)6D!e<d<Jqn~E77GgGD=ZU*pN!QS8FQ~JbX}HUaYc-z$DS?vz347{GDgOo7;nG$?q{-u{rhD87(y1oAX%hGvXpY1m@$kj(#KfMcZz6g>>h%mkd`~e?vN$yK3II5Q+QWGSxSpaZbRYy3=5Yii{0ml;%E@7@r9+Tz($qyDGJG(6veHWF2P>vV!m|I8cUMj;#Xp8DnOyqUIq9gMB$bdZd0tr#d<(Ge+Htk#_J-u^G|rDig;V97`hZiC{^sa*mkNSJ5}mpzf}=l6y`%=lqrlph4;iP%8}w2Rv-n1Z9}XDDlBKQ@>;rm5=Hc_s5LEYAB*dNQ^=z)iaAC7mco97EM*VTq8^Bh8MhSHe5V+exy8;E^+;q1-b~3}g)BxPS%{{^-=+B@vIvUHB3?&PBq@$LqFBwv`CS^9OS)6$`y<6)vC<W*-z7_UNeEL?2_;=A>8{eAEdE(kXG*I@>C)Qs_xp*K<Rz7c1;zI!EqS-nl2D{1#3-!k#VJ}EcZyTEB(4^wWzl_lOFvhd#1-{~3(Kc0;`5d!rJ{)6B#Oy;X<Ap(UB$ftS;|p-v`}2%WGP-j$(~E;`0@9BDel`9rDSnl6fdJ>Zppv-EUhM4%#QrsGbN3sM4|C>X|}3l9Qr$1Ecppp;{AUo)kSrzv|36ksrWOc>r+Yf{9WyZb-6SgEEx$($KBG<v?Pj@?3)xX<L@X}a*s>uW$AzanTMs(y`(4QKS-GT*XK*q#nL@7QG&+EztQHB@0S1A_R_rr`8TbU|4@efS5%b$qP~(_R^a0nwF2TFTk%gl{^$BjwrIsiZ~wXElq8|0{VGipO1oE<SYl~tTJk-mJz1I#{hNDA@8jQL?7z|J|HMZ8+t<H+;@?UA-)Yys)1|-D7x@o3QraEzU!#Ql+qV3>yZ;l^_^0vfe_iMPYxn=#S_{wq{ddYO8TtNMO8=94|95N1f6|)&{_Ec$+P@pY{NHNv|7$P#zvT(}zom5ff2a@gZ=_59AE(#<H(dI^)%O32F3JBN=+%D*V@mp;Hvh@>|4Kdbe<VuE|50*r>h(X{^8U})$5XFUuT!s6uT!s6uT!s6uT!s6uT!s6uT!s6uT!s6uT!s6uT!s6uT!u8*I)k&5>*JR", "c-rl}2b5IB_P1SiPWNQO5Qm&aBnl!KK?DI6vxpHD1BhbAggJm10V67kqH+a{fS5%k2LVYE1j%_46T16UeNR>A0rcMg_ue<GMV~b@J>BP2?b_kDcUA4$LTK$1DI!gzicFC%lrGW-bvaQ}oWzgTg*s2CiE^Tvs4W_Z1A3F5sdwuN;v%jlqLpYby7G6VzD}R72Z@E^T3J~>BF^LU=frT@drhCN$LcS2SJ7PLhyq=r?-x_VR&lrJE2ilm^iEw*^c0Om6|qnMp%?3K^!Iv;c11IBs%R&+=o$KI{U9w25a)}_g%peR3Z7{SJ?X+PDv17~hWJxw>&0q@YN+?<JH%(Ak2qa)5tGF(@q>6qtkpm1X?&BX*Xi~2af-N9d?4NsPl|Iy8{snIeEpq%O;6(6pGBUiEvt#;dOUP(5u3zH@rC|GPhrG;q0-~?30%F!!y;R56`zQ@qL`M0aBQCbK;N#%>CL*W7$QcCyF^<NWJEsrcr}#2tjp;G>NkCo_)c6P8Z!DV`YQ2)m@by+XY?-BOTVQ%iH_n{-Apf6bLoG*cnq#QqX+2?NabW&Tdg10kLiCgnx>*LBcG?Y=}d7w_hpKu`a*q|ewyzNa20DIvZ3xg#`&#yNL<DDYxE9iEz+OqU%0Cdk~>>mEN&B5!ikC^gBH!ToBNi*r~SG>AJ(Uev&8*kkmwDkQjtnq(MfF53-njC)CrkfAWHRK{hQXhDt(<QiumSvy%rgH`bYhQUc`N`iwDGoa3PKRyYY8EBV7dLP2p%mMz|K<8>wF`Mu>i*viMmq(JOU`7L;x!&P0|~#fN&9{#l=i)}0{s>yOdHB7F(H_k*)r^^<xsRGh_F8$jpRx;!$z94(lpztziiEvT-;Hz)B^SFAw~HZi&)oeGEAqC*GuT)j~D5!Z^x#V$Qnp9mjQ#W=A>v=n)Ii2g`#)C0v8{C7}K*Auy8fVdS6Qt0oU`c+1<A04WPJX|qVUki5*VGBNJo{BzSEe68Fav~os`V!tY6PJnUJhwv)W}G)e^F2sCSNGF(^`}t&FL<&|zl4+zK-Cxed~t&qDc;vx)j?GS%V<PvGsVwhfF7kB?>jX~7t5ZqtzM)aQYXs6a+_GMe^a-MN^-mNyi>~w$=_v1@tB$y__p-Q(&74f;kp%^Gi3)X`WkVk9PjjW|8PE0=XrI471iasfzwqE(n>8*SId{>G}%uy)_JO?K2hAF$Emg6a&HrQbQp_osHbA(y+MhU`U&SLXRIty?}fH`b5sxK4f%r@p_Y0xbwHfqE|rz!n$Xo=fodUtbta1i`g*UQs;@5s2QJmUbqoEO=q)G8-$ZX+s#d9v$gZ8(j-2mD3c0dGYB?U852%y$9lD8jbXC<~eW5PZv-MCo__=sZJSv*Xt}<JmBu)S^KG%EDj%)Q>+*hn8iX6x16v<5ept{T3q$-P{=+t8GU*1^n4|SDJmp94^PF*<#`Bf4P<vDVgEClJULBcuUNgol?t+ABqvaf6<uGZVUO5V?*Q$kxq#ojdi2S_tUtW@WV{jy%l-KpQouhi3ld&E}fn-t+ZTyjtGbtNyk_xV%PihNz1SK$4OK=YE@iuyVoQ&yx`cKR1hJ-ng#4tJElF#S{aX1)9HbtTo+7`K1MIj+{-ihd8B<#xyzow-Q$3pPBQQ+j!@x-;H6+imXo11*EO-XV8hs#9*UbB117><f-im-~K9S*U9Umlkdb_Ez7eG)#XaB~QIxx~a5HXuO={^QG^QxvGA#6UrCT_o_cvH50EpgWbjMGeKWyoO(r8@J*JF$=S}=@-vYhY8gC7<jWzxL1Mc4L_MH8NxwKp?^Fxblj=O|bc>tmyG35FrU$MJ?g~~@nX1TZ268{)G;@dhewBOmvn5xSJ{Me~T-iZNxl*+inNE|G{b`T+uW%NI#srp>j`bSpCC)c;i?}<`I{2jbg4pG@^%c8^RZvM?OIC7T^ef*juIB{<=Xt&K9li@h6E7>+%lj_%zV!Ffm&wig952;d92y%81Re}s;O$UdMVdU_Np-f0pXI~O?Y_s{95pI%cF~^F!e9mGM7M_Db8mJ#$vI-8?yqk5wt3^#FX9dmCRa7q^X0qFG<U5$T|O@>JG-3K;7pM>OYIT|xF&h$dD&{RZYnPj9mI0+J=S)GoGbFwyDC)`2fqlM;r*(wN$HsKnty@*PTlNXsD|j}-u}?}rMCt$LLKDo?l=BE?so6Z;M;)_Vu{T0J8ld4Rj5a(m)A{Sg)W{VzVejXC?1n5Wd-kmH&(B8`ukszUBs`UJJmYfQf$=Iyc9K5RlowSbau!?*!kVwQk^Bc`R;UAI@9IP@_DDD^obww;%7M{<-H<+?bdWZavC@{iC6SUFy<3{SsyuFXX;dMyULNh-S?d{R5h<8P*0rZRCh0zW7HV+xH^PC93*bgud21GtF9qui%Z0K)m8l=-j(k;Q}tlAJCx`B0%qQ>KMv(UM+4c>*{@I2UwawqZdFOQ*N-co>g=^uAE**qdrbVHZ`N(Zbz+0Pt_RH<sV&|FuLGFk$oIg-`*lx!nr!Ag;@j_D?=IHe_3!E?9nc-{ryX<yF+_eUzmqxmt*3RWTrJOVUvbuoPxO2>LC@2*#R~lhex$j07Cg`(`3gNo>=mENvt<Q2KzGu&;YYIJ_FecjPd5^C_1k&?5kr4Gzzq7Ij|X^CzYcc4p-<uci+Y&2QCz5}s$Y>v5AlawB>dVzfA$btECJgp=_~M`)8uFJbNM_t|B-i-8l^jko5gDNp}Igd&@bQ>L%JfK_f<T}CBmS3Z@fTl(MK1m2SGqj-7Mg*>@1tf44KZ)3h_R;zYvuBLp&`OLB~jaH)uFg->Vyn9^xr9_XhmqX?W!C^k}@+*V;sNDdJ0_k~+FRam54rJ#FN_P2Z<m>A7l`nxZcgsqzDOGf|CGPpfS4w%A5I&{p@?m*}yeYHz&JMCi?C)a~$jZ{YFzi}%C{@+zW^YK(Ok9=3ycp2*|@{98Suy9{}Xd{+oD6H5NVI%bNObY<NJE<VC&yNFZusmQe^t*jO+=wmqjmxI@jLf0_;9Pz<AWH*ubXXz&R@?S-X?yS$&@8~b^aQUJbF4h5IW)fG_BdRRNxUWQu_6s3X<V&KK7!P)X^ZF`15<R;N&s~GaBwI`%o;XLh)KztR@t{y}GDURNRT$NBD1RTnyp6af4=PJ|;tcI4Mta)D!u8RfwRq)e`avS1k>X$a95}I<xZwa^`fFmUoqC{Nr@HAk^>BHvJW;-?E9(7f0FlODj3-U|waeJ{qCdlkvwZlsbfTTw;tVm0Snn_q*bJ?ah}KKQM6s7PUnRP$4j&sJg|YaUuaV!Q`gHLUmUE&Q3WWz%J$*4fpC>*PKZ*HbF}!}82qK{W)W0$+NB^w8=G*Cb#*f4gYLi;7mx|famDBL&cOr$^M0-Kqk(hY7*dc!BnQDx&ir51;Um>Dfr-w4qPFO`lBKMWV3<HP*9~RTZBScSEGsd;*8@y(k+(ayUn8>bB*CkrY5Igm7Jn=+yqL_FpmsUsWbJ2)>`YtrdM7H-q`C4MX;mEmIpFlKm75ZBPnVu$kA*tQO?q^~xJM<IcQ|zM^Qkaf(o`Z&2dX?TzWc({*_z0^$4Luox9(5Gm@z*oNTt+hvi};*){UUu2t?Whf51J@nJ8-ox@x%%wH$&fm?Z1RYU8X-#`_-33_j72grT75p7VzI7T0D(e%9TV7`-ljx0TWW8V=QADuY1vE9dRd-<=5cE{luvzDz8s;Jrs){&Rvs;|NAgo=}V+Cf*H#_#Ko_IOlR7t@Ows4gqC;a-ZA1$<XWt6(qquHdl~aKwDcgfj{w6`(ZZj2zYXcU4yRg+kBNKNGn!V+u1;i3HPNOX@TQ%}f||8N`PaaaOz|7i+eB1am3wL-!I7ZFAR^yfy_I<M1o*uSIo-+ZVi|I%MSJa_rwil0m^ivUw(uObI1ri#i0>I|4>3u<Ol+No-Svgz%aGG2SkNZo;BAcm9sMkvT?)cghRc3ztRnhe0_JI5nfU!nzJCbnN@=kYw05Vj6S1Rj(T;iOPcE`rMRdFtYMMdmE&N=<{Nhq%(1I~+MCzX)^%>lePm67#_C$JFKz#lVwERpAUIdr!;>o7q!%sx7=ZdA!J{8S8O_V2|TThHVOpk)k&EQ&P@d9I9k57FPxea1IS|04wSVk`RwhFpFV?0}QHTvocKAt8D>FIRPdN+RkOMF;+u3gOb`iQr%lDCL#eLNo^ZfwoHzaY`6=*CW@{U?+)XV#nt$6tZsSDCBc26vu@?gRQ?&^Q&@tkT`|mCQ?Xpypn%tpzl10K=ByNiOA+8CX+Cv}YuJy(bLkYl)NL<TPkar_TZ6A|mCG8Vc3#;19a$_jOP45qR4Y30w<moQwDDf!2Mio9Zm0@Cjxv3avB1@mHXDA^N`o<ob<1m!W?eYdDBxYG9!|=w+;)gSGGBll@@Q2<F<?fjimQ=m(6bKL|D!dVgnL*Bg4)^F%!?bPu*RShT<!^#d7t!ONa_{U+e-IL7fb5^jhjgJ4Jwn!B6le?gZ<VOjU^*;%xG9pB97vvuG?3G?mW?c8t&dZVHJLu_I{ay$)r>_K`ZItx2niZ(4o-zpNtEr2eA9xb4%D!%s+h_o9`%4L?{9lkZBeIM%!nQ(O-TD=|I$VD>S80jH2wgpzvK&%FduS1rl+N>h%1|2)&7kZ%2KQq$JSY>nWswO^#2fym-d~0<2J??LXoa(SHQGt<Pg9rPQyEk%wIV|5t-%aSD0D0!4JsujfpAj^`A}d&$azNh_KK+r^0FQ5~GRnW;!3N~)qxVyIx&c0;#8SP7J9lDtMU2tt-idJKT*h4uBs1u_i@Rzt;>NU_%F|V`BQyT0Sj0(aN;|M28*aGZc`+PV#bqSikzShOxz1vC+aBz5=+OcF_u2jqz^PrJLp3n2GqH`Ib%9LmygW9(8l9bo9;MSy7SF7QM$gi)pAjsD)~ZAkEm$omM5enLeaPzGLEia6xGo@Ad10`o6b{ycs$A~N$5K5m!!ZZ6sY0*y`PPpn74TgK?fH?wKJKUt2Tx{XZQ(;R?#$v!#kziDw!WNR+R=X(KCjOA{fSA>Lzi|D(JerGTCn2KSZv1MEFxAs32s-0)B6~)Sw%}1X3e4&oascHrAXxfI^PlfuZWIsVl??kpe^l}N9yy@>>_CMai^g%#F|Y-Xl@Q7SD-b50jS+c>xE!{Ik=n8`@`J1-}aaWH=4k=Z0xbVFgR0@{<m4ZX@uOWLfJ0(v>h8T2wWbT%z9U;UD?S-OFHvh70`4ipOvRI!^^**Bb$}6lR?E4<h2|5q$2%nBpjq~i4F?vd=FHV@LT{&4q94TSscxy^+MV|%#-Fi1U&)`%A_^Nj!8m8(0*12DjQh|6cAzV<<4Th3Daj*uw1xiu5>G-j0p9I>=i^CD#DeZ_3B3I1~rV{?XVgnp|KeL9;W4kmT$$}RZ1U)yvu|e6=~079J?9+L0w=+Q-r4Z8AT;K!r$TDek9lciIjtS#dkS;Ydq&3v~{OlM>0AWq)l@fEy&>B^88iM@)x#U!uLiG^Pr)Wo>Sr9ep=oRwE-*lLQ9>w@{mA*<wA(d@H=4F!A#%9+*JTq1iG4MIa@%xk}(wUlo?fs_Kn>a+MW!LHS`^Tid|Ooi@Ea<V-2@#^vUqa=>B0V=X{=4_O9*xe-K`zSRNJfdC<Nu(uVSUS~t=N(%OEWFw!;8nYG7KD+$lasfeC3_|CCbSi~Ixu2Q?U7q(U-DIrvZvcq-^<_>ddX!BW(F>(y^*^J1ucNl3IzNDcY#_o&+O0D*k*zuQG9tP}44Mm3UhK^#((~#8+)1Sc>W$E%*T}wlH8Spd|(P7WZ!RSSarO41^UM`fST3l2*erf2FeCF88yd;0k9L#U&F0~Pm8I@_p@ZPnWoyI51a>R@;+=rjfqCY+n{yf~GY13~%ckFwY@f$9r*gL~lm<GSaBy$-W!k25m^;w$Cr_rC}E49pDf9(J8m6q^K^piCEHzm@t`NVwZx4*+uir$fC|Bv3C7WqFT@{<;MGW=9p?1>C}g+~*8CfaIR<VyS|Ez(wc?3>icr}4YelAey<75^{#e|qe@_-9AHPv%bQ5x<Yc?Kp@1Nk8E$`p%c|H&HkI333n1))$j<_^0gUB>gxsjdda#75*LmiT;jXBIzgkJNgQ1sn$`A)knNk(vM2`>m~dR|3rVsuTboF{HN>{jQtKqurB;N`3l5-hkv5K1CjTo3ICPGekcEgulT$8Rg&~K{yX_6`FH$p;=5yi^6y@y$NWFJ-}vwNPvX1y-=klFgun5hKmsRAW84iSy^G5s`n&8Emt&~R@9^a%{7ux7<SVXIacv8~(+MaZ{fYige8u%TQQxDlxJAeaR*N#$6St|jwUxc%R_VrmCttqU@2JJc|3)u=(r<s#@3L1)?05Vpj`~Nxk`XQbll(h+rIf+PBmYbLo8SM_pJRQJ_`k!d*Ym{UtC&&mBzoV^eq|+QRbMeX4KY7|Qk7FH*+n{=-HUp%ynId8c203zd8#-~u?r~sx}(HAuZTUa2SlG>Up33EBf5Lvh4#8v`IS5@r^{+`zxRsQU37A8m7T;Dx(924FR9<uVYOWkQBR5PdaU!R9_LK-4RZpbnf^@r<pFg-4b-#5ZR$0(()m;lW99u8V$Oo#Aa>MpT-Hhh-yIGW1=*3S>xF_3R_I@`YwCrp@%1bkRy19$EjP&bmQzhW#QJSL@5z!qdAa#@yq8m+t@4!bUayAd`p!yuS=QG-24)s^3awA?u9}tJof|A4DBmX~B)-ujLU#t+=qah&Rbk1#y(>bqQXPMf^pUBj`j#_mxKf=GtXYr|{Gqf*$+yABoF!Q|mam)kh;w~#bnY$t8kHMg`KGk4;&Rp%N6SyxRl7;$1<xp2Q}Ap-l}ZyT)J=JUS<Vi<OpOgr%>ArzO7U62=I+&5{;C^Nmdg>$(+26W!8;0u<yQ0_NdF@93wN5_Er<Jm5*_uhV6D;)1i9aM)BJ5S&P>lrxl(;t+GX#WYAw@x%I4m|!baYUsU1`9b>`^Xy)OAq@Erg1&aEmZ_(I@e@wk6L`M;bAdYM;K^l(P$rQY{}s{(VylW8}&BgJ{a$?g#M3HhS#=&d~T(xLlHI=ZW!p!-nP!1Ck#6GWEYQgmu=nzti+Y3kduoA-9{<l?-PcT$JCZ;Gz6iWnNo+xPYU4^m&Kbz<6;@;lv51rD?iU7U57JF;~DmgPDnb!x5KQ!jV6>$}udUa9vlHQswD*sgT#;U@~`2J5Bo&$%vhzt|I)w7W;XO8u+aC+UrqF6h29#rJgOF%=i-JBnNWIVaFC&0qCi=MnFo(1i38QmXp8driEe;`!{<{@}i^%q;KG)SG<Q$>zFT=xJ}1+rqt75At3t-s1bnH-TNkv)R@ETn-X%>Q3G}MY{?sd#C!QW(-LwaZZ=tvR;_02kRc{M>T>tbYG|k`!M6&_VR6UmOfAQD><|1=KK?iPf#zWr&jNix>6i2Sy4PC@VuDf-|p`5EfsC#1#+6(*g2p>!G#B=l)T}blX-H9Kk!JPM)_J9)lxQ!t7Q+lUOydD`A(o$%EcM&oOe}@Xz9G{o+D?m{=ht6cL?n%xl_I1tPd_$H#oOsoFwb1mU+J(zFE#F-^V>cU0is<;T^2#+~TwrFJ~=FtMB@~GfFQgEIj;8@TGEXD{oBwSmy<n9&){w@=0f8es|R*<BqC*e6{qmf%Sn;oHTuY=)sa~|6u<t`DXFeMSVp3tW(n(KuLSARmlUn?Q=7oAF|q1-|6&`8KE;or@+pF%kt6#W(|CWS{k~O-QAB<-gJKtEiGPN`mXv=R`WM<t9c#Oela<-x&PMCf`c1^z4X`aKxdF@8+u7kkON#TUt#^IzIcQc<6GFhxz~G{^|>A5AiMA%um@Gsxk2>O?}n;5XQp0V;W_^|-f4v+O6#fC{tdF78m0rj_cCfZee~==JN8IMxr=<?I$cXE6x>%dMckTpO2&`A&T4~xL5&QyDOy|FP6yq2?4sV_({h%#xp=f%EVBJSg*FA=E6pGiWw1Ob2Qi8vOd;<&yf7s6yJCUb3LahNY;kMqIo<+q5k9sNyJ@pnL;Z+-mS;tplj-ac(^RpVqg%7PP+9e6)$Li<s@cKQL&V3dd_KgEzGQ{vI`O->1O8WIHF}J$?u>A{BgdarE78I^EN_z=ouR(EZe{P!z~oSodR5=9vO(e;H26n;o87z9X=#CakqnI=bvxO{y)~_b$<WA>w}O9q_px^LE|krcFFJQQ1EKOA_NYG8zj#4!gu2G7q9&@ra-BTanaNJ!F8aNVz0yM6OP=lac7`$58`OOEB^!uk;#>I`yHdZYA!?i2sQqx}pkAZesBx?&G-Dm>ZQ*xba-VZL>v7(Xsu}x7f2zUaDp||fqpRzsY6x20))_8)i@VvE?9GnGIC-1X(AU`gLN3=IcweeCW|vp$UE*qIi{q&R?*rAzz0`fy8L3Bl<3f8%$A>B_={)9?b02o{orj$jVEVVg>Y}2P>Ral2#?6r{1AhhE>l@tta&gG7HtAhXi6=t`Lf?vtZbK|?y7-n|+uuS@>WiJ-zHgi^;#Kb(bv|-y$qsT?-*7ovUaM<56`ac)1q$@nSIXg_?QnIWx62FZ)iTfRCmZUtU?;Dg-s9fqTkab#D~Wt>40$`}i@(&pVy?T-c}dn*le});t7;lMgs(YQIhCANV7yjOsXJ7L{)HT{h5CMPquL;|oOyDdsO_{S3*c#QU8ucR34V5!Kd`SJz!Ual|L6pA4ZdSVZ=U{v_1~rB$+TyOwy)@?m3NhQr+QOVcC~Y(Gm|y(K579y&-DiCm*u&>p6)K0t841}(Au8t#pJRh-<{Q&3-w6V*}cTw=#=UcbgCNSz3<KRI?4@lgd38l$@%Py-K@r{9r}B5x4ek8^qcYfGuT0`j^+(u-KPV(`?Q{|KGu`OFu9Puu5#$t1XdCTavid(jX$!xSf726tH~6rE`#i`wo}h&pDd=8lgJ*qR@9QCh%YW;XX_2oPTtBY(hzpNu3?37t!_*!pR$uxo?ZA6tbVj)Rs2WRQa?30E3CyoODk9D10tV%u@-uSs;J0^V_jXdmU9>DmJT~xm61w6BCD_Umt?~%CUaw&d{{OUZ<D|CwOx&>0axnCMbab2siIf0bABN?XQzux^lR!ARa<uv-^n3JqBg6-gTzYm=uYsKczwkHw;}rUx~i>us?FHp4fK5lYnE55Thyy$7rD+2&Um?1&r;L9hH8bHt2Xevn)9Ml>~uxXed;dO<b~Mg`Mgs@uc;e_<Noeea~nDP#aHYebyrhEwY+H}#a$*{F;q2TpXnX(9Qzc@$%2}wx2q0b5APSX!@a=Q)U7FItI6JI)q!1@ChUXf$z7~R9`MEx`CPAt>jmtaf5xsws<T<l(O;;uS+ShLZrsmAZ{Nb*HSEm4E-!TE%Li1B_eE$JtIwlFA=+8bIYe|fFLW{TpDg?7BGp7)g!EU*liYKi24XDv2D4Q2z)htWhC(vcx6p0jEVoh}uk%%B)x+yz)=b$e>>(P1;?hZzXP{jVsX3~Xngb3!riJq$Xg5N8p^HMj)N}Fycd#=|H}ZyshALJWWM}cZ9_{?$taHk%v%JHhL*yqF%Th5}j|;6=^YuG&l_(KA$=&FuSA@!YpL*rQi?XTntbRkCsTzvSDuw)#Q*=f7v@=N#)5YG6>M8VTg1A+FP7dY8WD|ZTUX|5FBli67hAW44TdZcjUMD`3t69B26C@u7l4g;Q@fhDLcD0LH0lZbLleOKU?qG47w<oyD8^(^&JM2zXb^0>#sZaJ<o}MHxm0yZ+@V}pU6x*q<Gs(j$(U*hxePla*rD~+k6?5d9&J;ORZ1(cJ*6KlW|K^MO<Q;6&?-3t|<ZJ3S@-kY<0)34dNyg84SlY+Lhi&k4cZzxHKJ}q~TrMHUY=z!U-29V1gS>|4*qQzuyWPe}@09DrwdzszIJ;cU*vUVW{mM>Q*-5Nnf69LB$IN^JXb@|ZVj76kK{i)6tJl>$QC^-Q>yYQ!j2)pzMISj?d?_{)|7YtesyS=4z1hM2N&F~VliB*HTH}38c2hl3QC=_KWBT?qR<TlD!_HBmzD-@vII7C0WL>cbDsN$g>xjJqc;#=!Z(<`mlGlMvwa}lT;s$lQ?kiq$(wr|uH*bfRr8na%8#=YIkEXP@Nw-oh$y}-6{vfA{`_*ocrk=Q$(X^Fw<sN1d*OIq%uf9b{BDZ>CfV!ECys=CjT{#&Ezp5W4gXA{yn~Kr0=i&YceHr-)ZNY*Z)hhIyS5J47yU^O*&e`%FkZ78$F5g!fp(lf{hdSzyM7rDAd0)PXCg!R_?_B*j?VKccvqy(k>ltuqH`CikWCN#${>|$XdQP1oK5%~`yJ)$}A#dPn(L!D46{~}yyfcnby@kH~Dt9q^=_Wfc^SN6!RZlbXN)cUH{jKTTLk8gW`V9FIxe9OU487gE$-B&ZhB;J!=V>_^UtUf3MXD3Y3@p&~WE*jr>LeZ~-ptpB)H=_{UQHhRsI|psa<;4wKK+F4Pb6#b1^t@im(z4Q{dJPV@mBfjW$_nUaSuDATXaYih$r;jUMSRroUR2-+fQNdXA}Ed>{Bs|8X-D{?(^PIz2tg!?7ooKIVZR~$a(2W&e#}zt*i)k9U`tN5<&T~JV9<^ceOq!w1U{^JXKFjlDD`|$qo8+VvyFvMm@=I_*ncxCfO2j>ouJwAC--mQ9iCeC2Qq2-I;wI!CvGWc-4byB&b)SX6t7}KY6D(m)$3i7`_<Yc$fX#KhV^1DxG_><yrC`Y`&qmTRlr|>2-1*8IL!rv1EO&VXx>ZeZ6W+#?KWX$(_tTgxH4;OQP{kc!#%i7jl=%=|XWp2FUKpM*^+L@&swYxEIOlxl*1YCg}3ynx4YG#x?Aq)F39jjSS-%`c`!L5By*TytqpbQg`UlVzBHj=QEdliQWD-%#Pn-bmMg+SyK)KKRT;7)L-nNUaa5uzR;dnf^S%+A0gwfA2~Gdv1_^vj2I|;$@|g3WnL{fQI340`*o)Cz5Gkm(c{ULy3p(ch}-p}>ISd7+Nh?(-P6bzI@M|FX2=v>(_4=By;rpMuEK+!?$makkj=>+8A3);x*n=tXU}2|QD!&&g6N<Js&rMC-Id=#nA62bStz~{1NBejy}lzacD6cIL8kd2PG5anXqLB>e5ova>wGej*79Bv1OKd_SJl))Z;I}MU+vDUX$;vwJF%Gi7}fb?!=1rZtnZZ%I;BJn->Y7#j#BC#c2#~+?bX|A0am;n3>!`E`!0}p3t1X{$X%!-4yh&N6SWmP#oJ`u9gzFPDm9w@n5&o<uTckCEl8J-t73049=wWtK&Ih|I_Njit=&Y@FDt43P|NgKGT-hJ)yWELE1r^ta+ItpegN~=A&GrzCUcWIWEfN+lVK#W!btJF`d*prf$Q{U{P=TdPh;_-xLLlTSCEDEnYc+-hI5O^Xa0uWo~y+wJYh#@dr!1v^<lI=)BBEC@pU}xtzwz{MV>0>plKHpnWZ6tFUXL1j7<8uv|N$%0u9JRtbyf>B2%EP93<PwkFcf1`dLPy^#fj2Z>qNi9qr}xlat88dY|m^baDyK06_w**t|`CK~wQ8@mC*l5F|g{?uWag7MVJG@q?cddwofkz#gKxnR=n9EDMBE<3a9mDhsXnfXHBo*e6bw<K)dmMVAx%o<wx|9bTrKEGC}1RnNt;ddr8g=6k&j-mT0jmWfgF23f)wCPT%k%wi`IU)N<f_d}5QA#|xbS~6Uo>73@2b85)};we>)^_<U%T^oT9v*qK?0HVVm)HC#VnrIF6^<-NR?o@IEdVm(S$&_eLZW~$W*mG5pOTN|~k?PEmLuDay9j6wO<4_&^e4Ff=ztGz^#dqM|75KFqplKYOX^wOr6g}k)%t0U4qp;V}*v&6qseY6E>lfr5jOu#TMYU39|MMEO=Mb|_0Z!c}Yl>~^4lkrm6dBGKqW1yh0bK?Lm1D2_Ln8hUS?$?G7FHw9XpCoW`zZ)<A-m`2ia+6bzP?vAR8!HTzw|KKgk0>pNNE%&6ViztenH=UL?3?A)zF-$$alORUv-hXkbJd0`fajOwvwfoPo{hjj-}dF*KxWY*>xdRM=TPrNlorlbNX(K2Hl}e_GlYWX^W_eNBfrj_0_66S;;Gq6d7#tATi{X#MMiXYh~8=p2V+>l^-x4EcV(H4Yb4}I>OyI$$zV(`>Df3ROOf@{=okw`X1(|zai6YjQtzD-1TI+EyjyogvWSH{K~xGCA|H7GWpGZ=OBD`h`G%YMm|Mf!L0Z}<{tO6PV)(<^b81l33i^v%xAQ$DlZi?K!8fj#K*JWKbv^Vl{c{>@(XzrnW8S%v4aR_BXRo}?)Z#($sf8o_HsA59B2=*Pc{_a<_!QBmdPAvz3h$_mEvW-RgbCD#Q-@TpYWr~QL~6F-$lnhCK72$4EPpVE8W3==5V?$a~M{W)Wc+Xel8d2V)cajUOymu$@bzsBC~+Fk65`>eW|L+@5y0ps|(Zv>OIw&x!qFuKAf276S6(Gv4=bZiESqX|4pQ=nXg}|C$pL=k?K@3T*s1GM5YE&=sEQF26KxEM55c&BI490`0z>cOmRLw>`^sSwP)P(#pSHPUM^<C@!L45aTBq6HR3YjM)Gkc!-1*f`~Iq?ke5}&%<>E3<iCh)Mv<#NM!f=(ZBr}pOubmc{Yd7C_3A72JA4@hYW;}J&gDG9S*-7OW2bu`o_#yHlR3iVlAQs{bS0PR6LC9!YzUd2Z!*8?AZKE&V?nXKSbYy{w>sG!CU5oz{_9AV%{XWuul~f=@8V~O@X+Es{V->ZR$&=8kqh`S`xH;H=Jhg}LB*nlJXzL}&!S6T;d>XVLM(0@x>p|WJptUB3&yo%<@!~8L5X^RnDQo~%m?W8buvCSGs?Z#ggL)uqP0$PF%g>L{@HAE>{atPLt`=~?`J2c9qlwmCUv;C71-O&W(lV<zkLJ@y`4Dc3GQ14&5wdQpRp!;A#3FCi|+DqaWQz`3i<9KOLZtxU5ZxBKt8R}`r+bT;)VW1^B<96vV`@AcbF-6KubHr&5LABr>V?i)nuz$rfT7PpG1R}Lu(;??#~H>o59y6%x<s74-Y4%sZO@43!-)=x3v<ubr06moqVwe81a30$81)-ipht+pZ_Y7;pWFvWQ#lS8Uw{VC|^l7+h|rbH<RD!V2i(_m3Jeb3e50ZG0z_b-&!+UY7MO^&{ISB<jKq~)~cV$t`p3=erI3cMDaWbdMWn*9-|vXe&<Sk0of1lGqXBPULkTA&!zaF`tWoxl)Z;WAEqypJ+O_QKLH)*;Hz#Wk7z#;>K$b4?h}pV26By<d7x<n(Vcy&6f5cs&h%s*ZIbNmd?<7DC0>rVl~Xah$@M!Qk9INRx=p?<`^nezN9qM{KN+~CApTNx;R*>Si8E@0>}S#AMznep-`s*1tV$NdbbYtlq1Nju;C-pZm<NfGPXwdCffEnnr~2a+zGEJKEnf38Q0Ee2kLpm=7pv=|C#e2NYpQHbTMNLsS84SlvM6unp8Dj$y~qmbiLC9f(C5H`Zt!jr{$L9;)>O8;hLK4%3BP|XdU^@*iVx2bzz+@L%*Agim08^y@`NihC!5F|e-gUXj<#+9I~Nk4c$|`3!2GhZTp)g7_BRSGUQOO^TeP#Lyio2DPm;-45d@iu5A24HtRf;ik$Bv!x&EQj$+ufcdk5%YH2O4!{73<c%w$G<H)wo48S4|VvaX<L9=z*}Ha&%$Gjs(aF$Yw9gbduLm^XBm7m_i2I@muB?!CvDvRJWsgSev>dT=jzT^)^{1ojU`{`*+@`I^<2O=OTwCL62*v%uf+@a@?fc>p<&Au@W92&O#t-4^_Ojo8cN@w|n1Xob~1gl8PftfQ6eDyFKPWSkl;IFUGQnaIR1PC-|1QP-kDE8*B~cwZS?xSL*o(K*=Bm*lUE1hGP7mcPVYrXo9gqwycRi2E0*7Wj?}kmDj|sJURy`|1}^^*+YEk*F|@jLA8y%Ur2XVzxb*JEd$WA7&P^h3M}jBAyG0!Ulk7Pl5Fl^?hiY23h7HosXG=&O}1Z!6L)2shra62WOgsZGEty0P%%Orp-ghVhp2g%ABYfE8w?7Q-8ekwdAHgj{eq_Ye4&LYA370=Zcm(m9?E+phGv1AQQX&0|fe%m5WEP(+1qZ`31C6B5iYWV1Ry+Q%m{!L&o?7csCh+I*m4ZGPC~zz5g6M$OdulVol@~)*dIK2@S|FeG{L30<)WOX!Ln-!_|A$30Ou&=&wh+#jNOd<GH0+MQx;a3&>Ov8usetL<(<-S>h(*m3OfGoy25oh!0*OAMyoe5F=O{sZ93dJhXck=OXUlt{hez7La{EnTU3a&C$97+w3YD$R8QYZ|Lk6y!-=L+D5KM#HbH}5j*faZ?M|jmAOzWkaiB5RErfslY{pP-f$cK;!8ds%oqy6jx1r$I(|c3SOWH4Z|(m+KFP)gpCn${uTBOhN5ZKqh>hMtp0}Xa!)?Z6h#A=o)-O#)TMPPs0htz~8<!I+Tr7P0Mm*T-c#`>?|C!GziYXwb*-a{CMz$2bG($!?><HXNcHt}Ru5Q8ebiqef=jS@8d(`Cfu@bvhzd_W!lDOzgJ)85mdqAQ4;ouY4&UM7d?OD5CLcioKlg-?V_=Xcb_<TQk{wE^)i-`NyA=!6`3C>}xn~>CEo(P~zZ!tH1hV17|o;-_rSv^so^)mJb^iQ;{m`Q!XtmOvQUeb~1MB=O-=w=(d#zC%jRu7sm-n~Qx58~6($e9k{OSYoxhw;pxqXQ>mZI`i&Y|g#5=7h_y=+H#yAAv@E4nMMOF6fP%CSpB+nN&yk^d~2KCh7}VQM_F<%aBjXN8#fVV(;l#)+<EPvl-L(L?1JuA%M(A5;>d>jc2ijT_l>w9mx6s_Bfw*FUBj6MK^nM?@h$hS#mdYozIz}S<Fd>gY*qqQR>Ee;JxUEvCxoi#Z0{eR{a3ldL^>`1?;;UJNOxd8;&OV;6qPn9Ro5vYV+u}ux@by_|gcxDlc=G`IlpbCB&M}CRQvOf=wa%=}#<pExa4Vto0t&;A(-;6~JpaN!&M@SpHQsWH@NHlQC_wInA}u_>0ME-Al}LHfSDVHM2eQw!5HeAT$4Qpz{UbtWq<G$Of<v^dP)ChgrfBeDo#ExrQT~i$J*hSbtlDSE+}luEP5_!pHx_nnPdKF&84A6Zl@*e6<FQ?k+UC0hn_gn)4+w&1U9VPcqx@43&S9AG{oi4P#BH4H7VUjZ?v#+gWca2Ek^->!<KZ-y_o!`uYHzI0ru7i5Dut%BFDMsU5N6Gg$0mP_ip|uZtL2J9f>U(mtN6j@50z{_jKrRggsmtaBrJKA+X<-<jDXO)z{mPuzkQx5QIVCU!qbRKn++1tJb+?dA;ewKzp~qn(>*u@JtVhgbfWJ$dsndsz*L^Zz9J*vCwz5_i=?8%}_mGr*@MXhJnmt`||=$z-{v!T&Vczl^A$1@Ff&ra4F_pZMo3*5A5A?-}s^UvS2pl_<dL{YnIM2eC~b^p;!&bn+(7HJ=W?RpV66A|y8#pYRG%=m$hIC*u`QCvJZbY0f8h+)C`R4SXB|rUl_&Meu5j<?IX04l}{$@~r6hWi`B}oNmq;;CZK$P0<B;vEPh7&O#Q8@ITw|Bd>t-CTn{Zo@*3ibBSyxG4jEn(W$f*WH$O5BRxkLiA~26b~9^iOdOj6{cF(3ujp?e`rnNwhl2s1VYS!b3uhytlNpOa%o?1scun7g*Qp7gD}Y=9^sXbP%vyu&W5Ayc=yV&#(3lnCCGck(T-?rh=U}HZd2#|hwE@*0CEgeSB5uZtFW~G|RmOJ<-e4awWkoD5oSoVQOdEmcsz>zoGc(ZFpuQMB`~m)a!^ws>;m-q{&&t9F_F&d<KNOzI$(E~#?%J`EcRyBrAu9t5u+Rtb|0~sNe5=9Ip3KpP!wnZp`vLkUp|e}`W32L?$$EMYK6V3?oy<MvbjK=M9Sa}s!D4p76C!#d#B!kdP|J(^$S8jp>?;L##`1mwCq%koM}=tGC&>F@A|MmN?7?2HgQiSIu>#IMj^%0A5r%?ZO<9-Pgtk4RPi8h&4ZT{-h}JRgHQZw|UiUCRafPw06PUxM()-E85U*g#EAiA{;fo9L{9oDgD+Bm$Cr{=g-zxa2iNptWS^r%M{+z;!;A=#fPjM1&1$1{}Oh2L%#bEl&%xOBar&grSMQ+!iKi$k)40AhkVx&DIJitgsGQ#ITE>l6EH;CR3t1>8j5&Ri~jhI!TY&g3b6uJay{(*PtPP-Z0*9b&5zI-rq<pc2J0#+x^;<~_AP1u9&97Z1hVjb`tdwOFPBRC1ad<$BY&un4`I`RvATf&_Kp!YlC-pTOxGuEJP1fSLtFK%E}?lbtmp2%Ya@qsz5wiX%OhwQ%4?}5f4(6W?Iuf;-5<aYt%nGMfdpr1Y{|AsN#$_moiaJd`Wyax?l!cK^(uCR!x{Y|2=c6j|$@YpZ1yJ=2=d;~&X!FtF6aC0plVJuiOfTt&7^Ou9n1xVV=X9h#lU^wwUNcAx&vJxvXyN;&P!A!VOjYxI@x{w3suLY6X!uK0_t~F>qg=l6hw%d)l@Mx$bQUlw{@%Jr8_ko?mU&Otg(I-FSSWmA_!Pm~jZZ+WVZZu#apVi>|N?7?EtmzqIoR*x^G^<$yLDyOOdVKT(xDiB4r`tLuAA^%E@ySnt7N5}9EB5s3MYc-G2XJo$bLd>+ugOsO8>1OadjlEm$!LT*r!fWVUxHVtj-^*%Keq_!&q7yoLDM=|;TE1P!C#+-{h693d+o~7Jh<8z9-c!4@;*p#E>Tr3F<3`*uO?pQGDi3rm?dm}{!B)*086Qe?wL_8f$oV&cpH>|N-H_c9iF$d(^NP&5N`a$xDLY0GqJQ;+MHfmZFWzftO@t`WxZ|#8gmENIxM~u96W#?rPBX3Xw?r$VjIZa68jxWgvyMTHWu46D6b&#Mp#D?me>M%4%su+4<Yl}NMIW%IT-Z301x#lT38(}wMB{nTNh?C2qHK!JA><2WM$5fe2OQ_*SCR~)rC3tHvtWt#&~}NwF-H@3Ey-987hG}3y^}@QOLuF{vehyr}*-~v&GP5PK3V2bIb7{`St`xHrCY<t<Q!V<MgHQpai?m5q~kd>DWvQ{NC9husOG~4omuiKKI%)7yFp0ehdE^+w~ul@1KRH5uMt~F=L2J-iErT(do}@eVY$J{nyciMcDUpylq`R4Z<yRo-LDJy1{{Ok=Xl06n?a#5titI+@08;T84B#K<Bo?j|%n-Qwh)1KwsK&t%SQ1;ZP<rHM|%?%c;Vg%G`<_?}y*J_%SCb&3MnUCz4Z;+qr1sTIQkK?O79#=leoO8?n!xFxd$u;~1-%%e;VHb~C%5@W-4UYKdmdqt`SzcNX-uWzC>A7PrQpAY4Oh^^tF9s98wAdCYC9f@>cz^6hB(sr1~3@#PVdbYd1`&UJr^#iw8|ezDV@={pb9PPKQKQ&cA~ss_BPz_>TT{aQ%-Z1n#!yi*<8PUrJKvC-x{cMkuVYAU8W&vn>nUF(OIqpt!Q&jTH<;Hj#h>7TT<3>z?-F%X+I6=ynu=C{(*A+&V@t(a3n0b;GI?M(e7djfBbjSe>>w=J}JIx|f(|NhgSs13oNJm!*}L4>a8<8SzYHneH#GOPuUFXcaj^xe^!X7Fo)HuZlx;8Xe{O>+vhfEeIp#+QS9bD-FT{>ISuD9=_$)}Nz?=4{Spt~#_~_7{6|-yTNex937z!Z~w}rx~<$vRqt&Ca=WzoJ&7vLu&~bTBr@*^6e?y>WuAVyJ}P$e%8kR@)&2(`uWT4Da<_ZBo&Ix4oiJ_s?a5KE{Uj!5%uDm+BScAi_NR;j2>k|!xrRid}ppbi+3tAO{eWF&^I65+zFpLfT6p%s}tWfV0NDizpI1HJD_+gHd+(w><?{eoL$>v&#nc){Ce=GB~NaL%3OPrsR-n&05>W?**>_F$9T6OVRQD!4^LV^+g#cdM7tI3Y25=@#csaMLbuw}elh<W*_5KEKhsyb&5CY<p4OpN*GB03>AMPk+?;N6K+T@u=(+T`2xQm-6@`pxvpq{>Dpu7)Uvi*wA1&`fW6Ufg1?;XuyXG8UwlL?HDq78M%=-=C<_zX68V_PDDjofpZc%QVJ+-zG4f}yM4%w)tDlHilVm^xuS2JR>*W3kO{m3)MPSc=zAKb}62a3?XWl*pZ6qpCXn6rabk=r12bQO0S^wPAnl96Y^|3k>DF?>ry@{6H9SDTttD|u4db5DQKLZPi$P?>RLA?uA+m*;YKA-=mKw4B7}tKj)6EM_hiz8)IW(NnXkVNR*-LOy@c>Sp-5m-nXP*G7BF%#Zf?kjQp)oz*yal>>E4@rplaqX&nfSK4#t`EYF~w3w3w<_w!T-?o;|{$vEoRQRzz!JM@7(5Ds9uo_7%<G+gVxF)m*(Sp^`x7yY^+77LI;MmD<*C9UNZqLqcg#T5*=Tdt{IFEizTg%YLY_!B6tEsa^UYIaGJ_tR3Kvj`NRSjor&`%NlZ-uJx>AR*_dtdG?ggYyt*hn~!QTUN-4SS;0oMp@6sYB>^2}s+(uJxGtdk(y9i_WCddM;1xfu@ai9jUU_Zj;}iX|36XwlzHSJM<i6MtCZC;1YeVMvog}6RGSsZLnum>m#k!@UsZcG=Q#BdfjTdRGlaGS|1U#ry=TbUq^aT^jsAksfR`G;G2d})gHY(Y<+Sz5=#Ti{m8B#KY~cf+|`kBcYsS-NH2}wwS_rPe<C9>r=aVAO)ZgFHtp9z0;cZ*Xx|4f%=zRrB$7!y-iyyyqOIm6d~NI`z?0^@b7Oj{#7}kpD{tfNkVT7TjJ2XYm+8V4<6BJ~ftK81PG7tB4DLbjb1x%0n_3Q6!l}CU%xyYaxDNi8qlIdWVh`FHKB;UpusmEmo$++Enz#o25!}@RyBUadO~o-|8z$m2r?(p;la`FIsmQeF%&H5cJ^Srx_Bu$t3eu~=U8a&kmOa(n*q#LUbc&ttRD-AG`J^19H|KXNGOlhsA@NoQaWpg>qOE%L(#oP-KJiZl?l8Pa<y|%2SGMOuGVEz@i7ph;dJf;2^CH<6#|;wfL*6d*Hf4n6_||aM$gDscx*ORwgG@VXFM*Q%7U47OiP>~|%jO=RJsBFXXDPGkxsp9==|-LkW6}Yvqy*W9&tZmaBx}wun^U=hF@{gGnz?YAD6;1{^XzHdAhVy7psYHSnX#4f-9bjX9$6V_NgE@XGobmle{&+-oLjDG&##BjsFfheGK(cX`fDysp4Kj?$w$%#dA8bBXM^Xf(TiP-!<<bvC#%!pjyc<D&a3VRXG|=xiN9N|R+QS<keyjZpwOp-NMw)2xdZkDxT#9C*dj=s2>SeG@x|2OGaNAEFzb6}=OT~an=O)=8P<MiF#O+yw^@#^nU&+i7Gb=|dFDd;+rec{2p^!wHI}=I`*y>{5bq1<ZI4Bo{rolOm9$0RRXlUpR=_x5Pn_@P$t|GLa%laH9*q}CwVLcQ2Uvr*o69)NY423atpjj=Jx`R_^Q_@Bv_?*=;aq_|GhJ%WW1Ddtwx^a&KfC$XoIEaPb)(SEZ4X&~9f+JJ*7l5ZzCDS&+xAz%YN4qbV(@939hYOZ$!}L~4HE94PbVUMQ^jJZT^lf`#1Hb+L8vixBC>3q0JBPQ$ezzOxL#~MkI@}-{@LhS2z{@Qq|APrYgfJupFN#wQOYL@ZSHLaJL{^7T{J<%3`fEztOL5lp3ygBG}xRXO6_Uo@Htay&vzSc8G8MElBe_RNpEBC<<ZGTv{v1o87|SLPDNFFf?h-I9$QNx#je5_n=Qw;=EQzbhfi{aPw)#7o)4y4Nt^TPMut^v)rSg<D8r66lfE76GYnqk*b0huxud*2^DHf8ep`{E3YUqn4nwowo|H}DiP{z=4C<Pb^M`Cz0K=aK*i~~ruMjzXWzP232bo)Qr-?C4t<fgnP;JYba<r6fE8FDQ7%Sb%)cA<HTy^Y8`-(ha=<<n>9bFo|m>MOu_-SC#CxhN93*)N|*Mjz(cm|*3*fD3@^VPzhl}@$yR<r8|DRy)zHrpi2-d&z6I&Rn21Mo#owq=U2m(QZLN>G$$t7(|_%UOPDZBFMIgsW)hS;o5<l#(KR?$B7B&yFnJ;+l!4g4XiGryoo0`E;Ls-khf|v4|ps(V*&l>RIlGBIoJTZ3T=h%MpW0j>xn=B7B-Y#iDvhhwCGhXcK!^wEQ!584NXHEeW3tG&t+We;=~CTWo&|t0if6B&im&bNSw}{4zRL5~*ttv{r8R3Q8=_g-`5f+PK-+Ux7u&V(T?MTmQg(uWbbgV}Yh}Ly4{J5U~I6we?JP*ht=3h~bK`^P@sr*Wi%FseLy34@S<b8X62P8%~ESC=}TG5{9~xNTrg!JYf(+TEBIW)(Whhn+Vik%3roNMZnsm>F0oryo;>Wm)KLLCARMa7L!cWCaqP4D;pHq(d2PQp|wt*t%eX@X*g)H?Xaz@Aw;+)L#~~J?6;Atu|m(bVCq)vvm7X}e#f!ZG0fQWEj_sr49&GDe%R6#wB8}rR?hI~Z=XeoUDlWEx79YnwN-+)R*a!PH=!0qp~dF>h+YM(u9R2~M(a}uThpW1Rsbrnnr22Eu592$PLE0v_J83D66Rcf$nrO=Y2h{uW(Yg)DYCjC?D^L;d&V`aKZRW3njwxow`pv^)PZp9Cm~zWL0CI8^-0P_v^iueDmd2OOwAHy@iJUppq#}zpPjQAJvZF++dIQGBAm!6{xF|iYn>^PiU#5Hsy>Te<!qg(fThhZlx;1WPc!T&T-#fUl|h!RK@qOK5UoLwVXH2uTC5G%4oR~-^Vvu^T%jS|R<AJF=S0R7KE-S*m6W$QV({AFMzr37-&RZr^C4VO!Qfw2i>TQ)TFHo1y-A5+g+ba(i+vSrEE$f)(k*@AIv3^bl@USXY)f}Vi_XzH4B@I1Sr)Sm-juWbSFng>MwMl+Fm(neD@VLdh8<xTZ8L0dVI<77Eo9oBQf$o(Ba`yh$7V*VU8LHcvg{pUZ<20tDg0fU<+o$yml~-Z5!S&B+fzz}_HgUc%D|0CC|tF}iJbQK#aaqihKQcHHj!4iu37Y~bd+P^=feKbv8TYpTBaiPT%1VFB)^SG-H6T$5w@VH&U%rv=0SU!Jzyg@*G4Fw4xcR7T0~BPhii&>_SAa#w7eIgAvIC~#If~Y3TzeVK%`ns_(XruT8i-^1_SafQWo2aDy0?~T^l)-S_BVQ5ISTLsU%hrpx7d{XRDl)+UQ1E{}rwKQfkqt)V3OaCR|}95PM%_{mWsCbp|m@BQ*g^BXx#~EXs##+k~+_T*D>&RBohlP8bElm46CtuR;5+z}{aN!T&-_RcYk2Jp1`!JKHR<6oy+aiab#miQ2-SltjEpal+`sRfY~)-i50dg)1F|aWv0<UKHuAFoLAfY6{`%HpQ`@u=gp5d8(pFPbCp53hey8$kJFGsXi2l;c1kn!x1@`L}XcN<sG!%R9eIeL@++z`X4V+e@5DfRz<Kp6q(=a$oJ7I27YS=QA-KerwLcS3D+So8WW8LWu!_?^pX~H)2!9{BW<`=H^Vg?v_*Aar211zBr1;TxlE{p<3y0ywRRJ&n~)N*>1eH!@MqzAIdNO?N3ho)tDE4D)jRM-5HwzeCL<PmhAY-YM;NbjlNPH@lM)+M{F{sjvd8P{L~Gq-MrIu;u_`+8DmST-=TjrJrI)F0lWFlWJ%T&o`Ae4lB-(mPtin!KB&PRAD*dO$>dK@<xD)1iY6QW;v0tk7LjDLY`XeKbdzf%twRlCJw1~Hmv1${kk#Ed1;kp-L>A5jZ`;)5Uq$Je2aU)(aB|@t&)<a^|8-K(%M5|8tVkqv9Rli7ycyoVD7sGnw#B@Yj4VIBeKt-bRxTd+0${pd)WTehhv|f`x(zcACc(lSuv>ud<AbZ(LIMI3|UYRN<UZj?Zwx}G4U}4b4tYN$kMJiL3SPTe8o(RS&ngnCDSmM4Td=(|d=gNK;h{WpQI#{9D)A5=rfrv*5McxNupO;2zl<7#%p$L5{g7<+)C9ZhImtX>Q;VX<<(UAuu?T3;oz62wfRbuH1M$ok+(o2brFcYiyltl0@I?pLd@;;@Jwga&WIDv>i3`BfVFgAKGGAD{lC{U&XjTakvAXaxQ5V_yHyo50ZV_XZj9hZ7o+oEx6Tw_$E@{Ek=m5gbkjMbo#v1lOtpA-2ed`~zw2umf5&*8SCF@%cL%yS}kp(3@;WF!I#qq`fi5+`Dt$@R$m5vvQwMN!n3F<WtBRm`Nt2e%Av%UJarH&y}17eP}Q`^Jf&f-iyt(HdycJKYGf_!A<z)CijR%3wlD5?X|jD*S(PWiEf2s$FTZ7Tp*wmaXIEi&Z|0_u`B3DLm5TT0PMUJn?V+3DhR`mlBIlqtSj8Io*UhU~$T#&pMG<*iEQ3<i_|Jy(h6UQA%W$#uq`~cvZ6S6Dditc4FNjH-?xpR#{9YRVi~~b@F6nhUG@0SQ(RZwA!8<iAp>j<(m_eyc?^j6#Xx*mrle^5)n6E#ZM>I7Yil*r()Hf!ZCI9`S`aghSJ^<wWFda9Bnxi!M11*iM7iTd-M`eFBrQ&6p775#5%+F8j4_XAcnVzHLnt}DUMW$b<~pUZv`Xc*9kSUbZiu%B#KlFr9)+Eu|@BX<9A|(wbB@F#w)c&DGw!8YK#7k^C&)s#CnTS&WQ-VCDZ7|&{8MKEm6wxT3~Vch9dEAxYa05idbCiBvr<X*JTt!C&dghRu4=jRmY20(u?b+N~o15BDm;_p+Ov(<E=O`{gw&!!r~U?B-m8^E}2x*Pn5ykL@aibK5-H-%PkY>C*nyQgPcf=?2F)hxbmeh)~YWFb)1;*h~kz%sj8Vj0jW~TM2P-`nwP$W-W`z`-#IayiOw#{R$Pnvs^n^IP6Dr;gldRxLev-^vrIxBk$`_rnM#U@8sQxEo<x5cm+_J9i3BW<$Ek7cON<JVH81*CCDay;zML|=h}W_cG2dRc;+=?LdVH3q6EG!oL|wgjtw<F^XC1?_xW21|h&kDA6D>4qqv{AG*9n#WqPVUSzK>#ea>Ytjrdp+rAw%4+s3i1{Qx)g0mqd9SZ^G!}CG?_?sEK(rs*`IKsst=c{#+-#OMFI`;op%yPbbiy$WxUtvc$@ViO8jsYAeR&lg!ib*h8^-R&tHSDDuYVU|Pp*A-UFK^8azF;<^==S2Si$w2x#xOpK<Tq{@!E3_{BzEJh~vAH|O&YoyAAZxidTmaVZGr9~v*cd}PWzFQ_CUScGjX!&K)L>{GoCxVYM0h<y%O|ma>Vl+4jEhqX&k<`9(3>1?Q=_J<3EL$_PY%NV85~Y<~WwUH8PA5sOiRdWG+$+kUv`E6#WEnU~&pAo5PObo&Jl3Pt(2Yi>amgR4=W*<g{+3BCl(h+2X5Avu_r!HxmKk|s#8Vazk|{{Gi)6ZvtemR!k@l9{%8@mLk6bxPeo~h~N1cSHN2jvvdzJ9+NUD$4lRlzS?9qBm^j`Xycj_{|E1et{#{G11|3`l&xjJq9eWC=9Cd;VIM48u-n0mBl<Jx;{B$h{5*|A<n;$NbVPo_eav0rf%+mc6Ew)~r(k7c1pYegQl;%`|LIkJxS(W(TCBj}PxjPO_-K6=ezag3j`F`Yb0_2RNr{hh>)RS&$ZuR0db{+{n;rEv7mkEIXt7?ewKG;284CuMEs?^`@lBSjg{aAdoQmYR&De^*~U`Q5RoKC)(Y@-t;4prc!TS!|2P`DK05(Wp<p^H^g!vgc!C|Iv`{Sgj;`oTGE%pR0Tyiz`Qa9lb{Q-@WADwj;`DlRWC3Qix+9%h5Gb9@V0bt;PS|800Z5Q5+MI#8GfY9(CN}2p-5|SlH3~6vyO&I3}{lzm<{v2YJe4-u*vo_vp|5b8r7?i~mgF-)VQEt^E6A{=2r0M8acRT73QCpIZG-C^%MB^iM7RXH*=CX2(LeW8ZZ&8jnutv7R|vFGu$!$HuyUlGw31`Ttj5|1()0U1Or3$p09-|J_gJKRomAB8)sH9vmxTlK;?__&0hudgSx(Qug<s{u63Q@!x+PyT@Z`r2H>v>3{yL{5RVwJE!}1F-rW8J;Hy}y8k;I{?DlU&v<b3yZ^bz|NR{MZ`jlSeeM09qfP!lD9!(sTKNB}MjwCupVsi>nsfYh{B`_w{B`_w{B`_w{B`_w{B`_w{B`_w{B`_w{B`_w{B`_w{Plmw>;D6Vx@@K")
def intro_pcm(sr=44100):
    import numpy as n
    ON, V1, V2, HIT, END = (0.35, 0.75, 1.15, 1.55), 2.1, 2.55, 3.1, 6.4
    N = int(sr * END); D = [n.zeros(N), n.zeros(N)]; W = [n.zeros(N), n.zeros(N)]; rnd = n.random.RandomState(11); tau = 2 * n.pi
    small, big = [n.cumsum(n.frombuffer(zlib.decompress(base64.b85decode(k)), "<i2").astype(float)) / 8191.0 for k in KACHK]
    def tt(d): return n.arange(int(sr * d)) / float(sr)
    def pitch(x, p): return n.interp(n.arange(0, len(x) - 1, p), n.arange(len(x)), x)
    def put(at, s, g=1.0, pan=0.0, wet=0.3):
        i = int(at * sr); k = min(len(s), N - i)
        for c, q in ((0, n.cos((pan + 1) * n.pi / 4) * 1.41), (1, n.sin((pan + 1) * n.pi / 4) * 1.41)): D[c][i:i + k] += s[:k] * g * q; W[c][i:i + k] += s[:k] * g * q * wet
    def tone(f, d, up, down):
        """Zachte warme toon, zonder zweving of ruis."""
        x = tt(d); s = n.zeros(len(x))
        for h, a, w in ((1, 1.0, 0), (2, .34, .5), (3, .16, 1.0), (4, .06, 1.8), (5, .03, 2.6)): s += n.sin(tau * f * h * x + h * 1.3) * a * n.exp(-x * w)
        return s * n.sin(n.minimum(1, x / up) * n.pi / 2) ** 2 * n.exp(-n.maximum(0, x - up) * down)
    # het licht gaat aan op de "chk"; de "ka" komt er 90 ms voor
    for k, at in enumerate(ON): put(at - 0.09, pitch(small, (1.0, 1.035, 0.98, 1.02)[k]), 0.62 + 0.04 * k, 0.0, 0.34)
    put(V1 - 0.09, pitch(big, 1.0), 0.95, -0.3, 0.42); put(V2 - 0.09, pitch(big, 0.97), 1.0, 0.3, 0.42)
    # daarna schijnen ze: diepe zachte klap en een warm akkoord dat opkomt en rustig wegsterft
    x = tt(1.6); put(HIT, n.sin(tau * (44 * x + 1.4 * (1 - n.exp(-x * 16)))) * n.exp(-x * 2.6) * n.minimum(1, x * 60) * (1 - x / 1.6), 0.5, 0, 0.1)
    for f, g, p in ((73.42, .9, 0), (146.83, .8, -.25), (220.0, .7, .3), (293.66, .6, -.5), (369.99, .5, .5), (440.0, .36, -.6), (587.33, .22, .6), (880.0, .08, 0)): put(HIT - 0.1, tone(f, END - HIT + 0.1, 0.38, 0.75), 0.19 * g, p, 0.5)
    # galm van een zaal
    x = tt(1.6); M = 1
    while M < N + len(x): M *= 2
    f = n.fft.rfftfreq(M, 1.0 / sr) + 1e-6; soft = 1 / n.sqrt(1 + (160 / f) ** 4) / n.sqrt(1 + (f / 3800) ** 4); out = []
    for c in (0, 1):
        ir = rnd.randn(len(x)) * n.exp(-x * 4.2) * n.minimum(1, x * 60); ir /= n.sqrt((ir ** 2).sum()); out.append(D[c] + n.fft.irfft(n.fft.rfft(W[c], M) * n.fft.rfft(ir, M) * soft, M)[:N])
    t = n.arange(N) / float(sr); m = n.stack(out, 1) * n.clip((END - 0.1 - t) / 1.0, 0, 1)[:, None]
    m = n.tanh(m * 1.3 / max(1e-6, float(abs(m).max()))); m *= 0.64 / max(1e-6, float(abs(m).max()))
    return (m * 32767).astype("<i2")
class IntroSound:
    def __init__(self): self.pcm = self.buf = None; self.done = threading.Event(); self.want = 0
    def make(self):
        try: self.pcm = intro_pcm()
        except Exception as e: log("Startup sound not available: %r" % (e,))
        self.done.set()
    def play(self, at):
        t0 = time.time(); self.want += 1; me = self.want
        def go():
            if not self.done.wait(4) or self.pcm is None or me != self.want: return
            p = self.pcm[int(44100 * max(0.0, at + time.time() - t0)):]
            if len(p) < 4000: return
            d = p.tobytes(); h = b"RIFF" + struct.pack("<I", 36 + len(d)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 2, 44100, 176400, 4, 16) + b"data" + struct.pack("<I", len(d))
            try: self.stop(False); self.buf = ctypes.create_string_buffer(h + d, len(h) + len(d)); self._ps(self.buf, 0x0004 | 0x0001 | 0x0002)
            except Exception as e: log("Startup sound: %r" % (e,))
        threading.Thread(target=go, daemon=True).start()
    def _ps(self, b, f):
        w = ctypes.WinDLL("winmm").PlaySoundW; w.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]; return w(ctypes.cast(b, ctypes.c_void_p) if b is not None else None, None, f)
    def stop(self, cancel=True):
        if cancel: self.want += 1
        if self.buf is not None: self._ps(None, 0)
INTRO = IntroSound()


FIND_LOCK = threading.RLock()

class Api:
    _peer = None
    def __init__(self):
        self.dmx, self.master, self.bo = list(bytearray(512)), 1.0, False
        self.out_ser, self.udmx_dev, self.out_type, self.running = None, None, "none", True
        self.active_id, self.want_id, self.want_proto = "", "", "opendmx"
        self.usb_status = "Scanning..."
        self._udmx_be, self._udmx_bad, self._udmx_try, self._udmx_n = "", 0.0, 0.0, 0
        self.usb_lock = threading.Lock()
        self._file_lock = threading.Lock()
        self._drv = {"busy": False, "msg": ""}
        self.remote = Remote()
        self.songs = SongMemory(os.path.join(DATA_DIR, "songs.json"))
        self.show, self.track, self._music, self._music_at, self._heard, self._mv = MusicShow(), BeatTracker() if HAS_AUDIO else None, {}, 0.0, 0.0, {}
        self._overlay, self._ov_at, self._ov_seq = {}, 0.0, 0
        self._dmx_lock, self._last_seq, self._save_seq = threading.Lock(), 0, 0
        self._midi, self._midi_sec = Midi(), 1.0
        self.data = self._read_disk_data()
        self.tok = self._read_token()
        self.beat_sync = False
        self.track_title = "Spotify Linked! Play a song..." if self.tok else "Click Connect Spotify or play music..."
        self.palette = list(((255, 0, 100), (0, 200, 255), (150, 0, 255)))
        self.cur_rgb = list((0, 200, 255))
        self.beat_level, self._col_idx, self._last_song, self._srv = 0.0, 0, "", None
        self._last_frame, self._retry_at, self._loop_at, self._sent_at, self._gen = None, 0.0, time.time(), 0.0, 0
        self._ev, self._usent, self._uroll = threading.Event(), None, 0
        self.out2 = Out2(self); self._peer = self.out2
        self._api_next, self._api_msg = 0.0, ""
        self._upd, self._upd_ref = {"state": "idle", "pct": 0, "msg": ""}, "main"
        # Laatst gekozen uitgang meteen weer verbinden
        out, self._remembered = self._cfg("out", None), False
        if self._cfg("remember", True) and isinstance(out, dict) and out.get("id"):
            self.want_id, self.want_proto, self._remembered = str(out["id"]), out.get("proto") or "opendmx", True
        o2 = self._cfg("out2", None)
        if self._cfg("remember", True) and isinstance(o2, dict) and o2.get("id"): self.out2.want_id, self.out2.want_proto = str(o2["id"]), o2.get("proto") or "opendmx"; self.out2.start()
        log(f"VibeDMX {APP_VERSION} started")
        threading.Thread(target=self._dmx_loop, args=(0,), daemon=True).start()
        threading.Thread(target=self._watchdog, daemon=True).start()
        threading.Thread(target=self._spotify_and_media_loop, daemon=True).start()
        threading.Thread(target=self._beat_loop, daemon=True).start()
        threading.Thread(target=self._audio_loop, daemon=True).start()
        threading.Thread(target=self._midi.loop, daemon=True).start()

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

    def midi_use(self, names): self._midi.set_use(names if isinstance(names, list) else [])

    def midi_wait(self, ver=0): return self._midi.wait(ver, self._midi_sec)

    def midi_out(self, name, msgs): return self._midi.send(name, msgs)

    def set_master(self, pct, blackout):
        self.master = max(0.0, min(1.0, float(pct) / 100.0))
        self.bo = bool(blackout)
        self._bump()

    def update_dmx(self, vals, seq=0):
        # Elke aanroep heeft een eigen thread: een ouder beeld mag een nieuwer nooit overschrijven
        with self._dmx_lock:
            if seq and self._last_seq - 60000 < seq < self._last_seq: return
            if seq: self._last_seq = seq
            for i, v in enumerate(itertools.islice(vals, 512)): self._set_ch(i, v)
        self._bump()

    def _bump(self):
        """Er is een nieuw beeld: maak de USB-lussen wakker, dan hoeven die niet te wachten."""
        self._ev.set(); self.out2._ev.set()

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
        self._bump()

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
        return {"track": self.track_title, "sync": self.beat_sync, "rgb": self.cur_rgb, "beat": round(self.beat_level, 2), "music": self._music_info(), "usb": self._status(), "active_id": self.active_id, "songs": len(self.songs.songs)}

    def _music_info(self):
        s, t = self.show, self.track
        if not self.beat_sync: return None
        heard = time.time() - self._heard < 1.5
        return {"ov": {str(k): v for k, v in self._music.items()}, "bpm": round(t.bpm) if t and t.bpm else 0, "beat": round(s.beat, 3), "heard": heard, "name": s.NAMES.get("drop" if time.time() - s.flash < 1 else s.pat, s.pat), "level": s.level, "song": self.songs.info(time.time()) if self._cfg("songOn", True) else None, "build": round(s.build, 1) if s.build else 0}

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
            opts = list(opts)
            if not opts or opts[0][0] != 0: opts = [[0, "ffffff"]] + opts
            if opts[0][1] == "000000" and not dim and lv < 0.12: out.append((int(i), 0)); continue
            best = min(opts, key=lambda o: sum((int(o[1][q:q + 2], 16) - v) ** 2 for q, v in zip((0, 2, 4), (r, g, b))))
            out.append((int(i), int(best[0])))
        return out

    def _music_lamps(self):
        """Lampen die meedoen: geen rookmachines, en alleen de gekozen groep."""
        lib, who, res = self._get_full_lib(), str(self._cfg("musWho", "all")), []
        only = None
        if who.startswith("grp:"):
            try: only = set(m for k in who[4:].split(",") for m in self.data["groups"][int(k)]["members"])
            except Exception: only = None
        fx = self.data.get("fixtures") or []
        for f, s in self._patched():
            chs = list(lib.get(f.get("type")) or ())
            txt = " ".join([str(f.get("name")), str(f.get("type"))] + [str(c) for c in chs]).lower()
            if not chs or any(w in txt for w in ("smoke", "fog", "haze", "rookmachine")): continue
            if only is not None and not any(i in only and fx[i] is f for i in only if i < len(fx)): continue
            res.append((f, s, chs))
        return res

    @staticmethod
    def _pixels(f, chs):
        q = f.get("fest")
        return (len(chs) - 2) // 3 if isinstance(q, dict) and q.get("m") and chs[:2] == ["Dimmer", "Strobe"] and len(chs) > 7 and len(chs) % 3 == 2 and chs[2:] == ["Red", "Green", "Blue"] * ((len(chs) - 2) // 3) else 0

    def _music_frame(self, now, beat, bpm, level, drop, dt, sure=False, build=None):
        L, info = self._music_lamps(), self.data.get("lib_info") or {}
        num = lambda v, d: v if isinstance(v, (int, float)) and not isinstance(v, bool) else d
        try: every = max(4, min(64, int(self._cfg("musEvery", 16))))
        except (TypeError, ValueError): every = 16
        self.show.step(now, bpm, beat, level, drop, self._cfg("musStyle", "auto"), every, sure, build)
        cols = self.show.lamps([num(f.get("x"), 0.5) for f, _, _ in L], [num(f.get("y"), 0.5) for f, _, _ in L], self.track.bands if self.track else [0.5] * 4)
        ov, best = {}, 0.0
        for (f, s, chs), (rgb, lv) in zip(L, cols):
            n = self._pixels(f, chs)
            if n:
                # prikkabel: het patroon loopt over de lampjes zelf
                P = self.show.lamps([k / float(max(1, n - 1)) for k in range(n)], [0.0] * n, self.track.bands if self.track else [0.5] * 4, max(1.0, n / 8.0))
                ov[s], ov[s + 1] = 255, 0
                for k, (c, q) in enumerate(P):
                    for j in range(3): ov[s + 2 + k * 3 + j] = max(0, min(255, int(c[j] * q)))
                    if q > best: best, self.cur_rgb = q, list(c)
                continue
            for i, v in self._lamp_values(chs, rgb, lv, (info.get(f.get("type")) or {}).get("w"), 60 + 80 * self.show.level):
                if s + i < 512: ov[s + i] = max(0, min(255, v))
            if lv > best: best, self.cur_rgb = lv, list(rgb)
        self.beat_level = best
        if self._cfg("musMove", True):
            zn = self.data.get("zone"); ZL = zn.get("l") if isinstance(zn, dict) and zn.get("on") else None; self._zin = getattr(self, "_zin", None) or set()
            M = sorted([q for q in L if "Pan" in q[2] and "Tilt" in q[2]], key=lambda q: num(q[0].get("x"), 0.5))
            for (f, s, chs), (dx, dy) in zip(M, self.show.moves([0] * len(M))):
                home, cur = f.get("home") or {}, self._mv.get(s)
                want = [min(245, max(10, num(home.get("Pan"), 128) + dx * 42)), min(245, max(10, num(home.get("Tilt"), 128) + dy * 30))]
                if cur is None: cur = [self.dmx[s + chs.index("Pan")] if s + chs.index("Pan") < 512 else 128, self.dmx[s + chs.index("Tilt")] if s + chs.index("Tilt") < 512 else 128]
                z = ZL.get(str(s + 1)) if isinstance(ZL, dict) else None; z = z if isinstance(z, list) and len(z) in (18, 19) and all(isinstance(q, (int, float)) for q in z) and z[3] and z[4] and z[11] and z[12] else None; old = list(cur)
                if z: want = zone_aim(z, dx * 1.3, dy * 1.6, cur) or cur
                # nooit sneller dan een echte moving head aankan
                cur = [c + max(-v * dt, min(v * dt, w - c)) for c, w, v in zip(cur, want, (110, 150))]
                if z:
                    new, ins = zone_keep(z, cur, old)
                    if ins: self._zin.add(s)
                    elif s in self._zin: cur = [c + max(-v * dt, min(v * dt, w - c)) for c, w, v in zip(old, new, (110, 150))]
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
        self.track_title = ("" if playing else "Paused: ") + song + ("" if self.beat_sync else " (Turn on Music Beat Sync!)")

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
                if not self._cfg("spOn", True):
                    self.songs.title = last = ""; self.track_title = "Spotify is off"
                    time.sleep(0.3); continue
                if self.track_title == "Spotify is off": self.track_title = "Ready"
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
                elif found: self.track_title = "Paused in Spotify"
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
                        else: self.track_title = "Paused, nothing playing on Spotify"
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
                            learn = self._cfg("songOn", True); t, h = self.track, self.songs.hint() if learn else 0.0
                            if h != t.hint:
                                t.hint = h
                                if h: t.bpm, t.cand = h, (0.0, 0)
                            t.feed(data, now)
                            if learn: self.songs.feed(t.spec, t.rms, t.hit, now, t.bpm)
                            elif self.songs.cur: self.songs.close()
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
                elif self.track_title.startswith("Paused"): level, drop = 0, False
                # Muziek speelt ergens anders (bijvoorbeeld op je telefoon): rustig blijven afwisselen
                else: level, drop = 1 + (int(beat // 32) % 3 == 2), False
                try: lead = max(-300, min(300, float(self._cfg("musLead", 40))))
                except (TypeError, ValueError): lead = 0
                self._music_frame(now, beat + lead / 60000 * bpm, bpm, level, drop, dt, sure, build)
                self._bump()
            except Exception as e:
                log(f"Music show: {type(e).__name__}: {e}"); time.sleep(0.5)
            time.sleep(0.015)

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

    def scan_out2(self):
        """Wat er vrij is voor de tweede uitgang. Bij twee dezelfde interfaces kiest de app zelf de vrije."""
        outs = []
        try: outs = [{"id": f"com:{p.device}", "name": f"{p.device} - {p.description}"} for p in serial.tools.list_ports.comports() if f"com:{p.device}" != self.want_id]
        except Exception: pass
        if HAS_USB:
            n = {}
            for bname, be in get_backends():
                try: devs = list(usb.core.find(find_all=True, backend=be))
                except Exception as e: log(f"USB scan 2: {type(e).__name__}: {e}"); continue
                for k in {(x.idVendor, x.idProduct) for x in devs}:
                    c = sum((x.idVendor, x.idProduct) == k for x in devs)
                    if (k in UDMX_IDS or bname == "b0") and c > n.get(k, (0, ""))[0]: n[k] = (c, bname)
            mine = tuple(self.want_id.split(":")[2:4]) if self.want_id.startswith("udmx:") else ()
            for k, (c, bname) in n.items():
                if c > (tuple(map(str, k)) == mine): outs.append({"id": f"udmx:{bname}:{k[0]}:{k[1]}", "name": f"uDMX USB ({k[0]:04X}:{k[1]:04X})"})
        w = self.out2.want_id
        if w and all(q["id"].split(":")[-2:] != w.split(":")[-2:] for q in outs): outs.append({"id": w, "name": w.replace("com:", "") if w.startswith("com:") else "uDMX USB (not found)"})
        return {"outs": outs, "active": w, "proto": self.out2.want_proto, "status": self.out2._status() if w else ""}

    def set_output2(self, dev_id, proto):
        o = self.out2
        if dev_id: o.start()
        s = o.set_output(dev_id, proto)
        return s if dev_id else "Off"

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
                with FIND_LOCK:
                    bname, dev = self._find_udmx(dev_id)
                    if not dev: self.usb_status = "No free uDMX found - is the second one plugged in?" if self._peer and self._peer.udmx_dev is not None else "uDMX not found - check the USB cable"; return
                    self._use_udmx(bname, dev)
                self.active_id = dev_id
            except Exception as e: self.usb_status = f"USB Err: {e}"
        elif dev_id.startswith("com:"):
            _, _, port = dev_id.partition(":")
            if self._peer and self._peer.want_id == dev_id: self.usb_status = f"{port} is already used by the other output"; return
            try:
                self.out_ser = serial.Serial(port, baudrate=250000, bytesize=8, parity='N', stopbits=2, timeout=0.1, write_timeout=1)
                try: self.out_ser.rts = False
                except Exception: pass
                self.out_type, self.active_id = proto, dev_id
                self.usb_status = f"Connected: {port}"
            except Exception as e: self.usb_status = f"COM Err: {e}"

    def _pick_udmx(self, name, devs):
        """Twee dezelfde uDMX-interfaces: neem nooit die van de andere uitgang."""
        q = self._peer; used = q.udmx_dev if q else None
        if used is None: return devs[0] if devs else None
        if q._udmx_be == name:
            free = [x for x in devs if (x.bus, x.address) != (used.bus, used.address)]
            return free[0] if free else None
        same = (used.idVendor, used.idProduct) == (devs[0].idVendor, devs[0].idProduct) if devs else False
        return (devs[-1] if len(devs) > 1 or not same else None) if devs else None

    def _find_udmx(self, dev_id, other=False):
        """Zoekt de interface; met other=True eerst via de andere USB-driver."""
        _, bname, vid, pid = dev_id.split(":")[:4]
        first = self._udmx_be or bname
        for name, be in sorted(get_backends(), key=lambda b: (b[0] == first) == other):
            try: dev = self._pick_udmx(name, list(usb.core.find(find_all=True, idVendor=int(vid), idProduct=int(pid), backend=be)))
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
        self.udmx_dev, self.out_type, self._udmx_be, self._usent = dev, "udmx", bname, None
        self.usb_status = "uDMX Locked & Stable"

    def _udmx_parts(self, frame):
        """De uDMX is traag: 512 kanalen duren al gauw 60 ms. Stuur dus eerst alleen wat veranderd is.
        Daarnaast gaat er steeds een stukje van de rest mee, zodat een gemist bericht zichzelf herstelt."""
        old = self._usent
        if old is None or self._udmx_bad or self._udmx_n or not getattr(self, "api", self)._cfg("fast", True): return [(0, 512)]
        L = []
        for i in range(512):
            if frame[i] != old[i]:
                if L and i - L[-1][1] <= 24: L[-1][1] = i + 1
                else: L.append([i, i + 1])
        if len(L) > 5: L = [[L[0][0], L[-1][1]]]
        self._uroll = (self._uroll + 32) % 512
        return [(a, b - a) for a, b in L] + [(self._uroll, 32)]

    def _send_udmx(self, frame):
        """Zelfde bericht als QLC+: altijd alle 512 kanalen. Een fout is geen reden om te stoppen."""
        now = time.time()
        try:
            c = self.udmx_dev._ctx
            c.managed_open()
            for at, n in self._udmx_parts(frame):
                c.backend.ctrl_transfer(c.handle, 0x40 if self._udmx_be == "b0" else 0x41, 2, n, at, array.array("B", frame[at:at + n]), 500)
            self._usent = list(frame)
            if self._udmx_bad and now - self._udmx_bad > 1: log(f"uDMX is back after {now - self._udmx_bad:.1f} s ({self._udmx_n} errors)")
            self._udmx_bad, self._udmx_n, self._sent_at = 0.0, 0, time.time()
            return
        except Exception as e:
            self._udmx_n += 1; self._usent = None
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
            for k, q in (x.get("m") or {}).items():
                c, lo, hi = s + int(k), q[0], q[1]
                if c < 512: out[c] = (q[2] if len(q) > 2 else 0) if out[c] == 0 else int(round(lo + (hi - lo) * out[c] / 255.0))
            for k, q in (x.get("s") or {}).items():
                c, op, lo, hi = s + int(k), q[0], q[1], q[2]
                if c < 512: out[c] = (q[3] if self.bo and len(q) > 3 else op) if src[c] == 0 or self.bo else int(round(lo + (hi - lo) * (src[c] - 1) / 254.0))
        return out

    def _send(self, frame):
        if self.out_type == "udmx":
            self._send_udmx(frame)
        elif self.out_type == "enttec_pro":
            self.out_ser.write(bytes((0x7E, 6, 1, 2, 0)) + bytes(frame) + b"\xE7")
            # Wat de interface terugstuurt lezen we niet: weggooien, anders loopt de buffer vol
            self.out_ser.reset_input_buffer()
        else:
            # Nooit een nieuw beeld beginnen terwijl het vorige nog in de kabel zit
            late = time.time() + 0.05
            try:
                while self.out_ser.out_waiting and time.time() < late: time.sleep(0.001); self._wire = time.time() + 0.012
            except Exception: pass
            left = getattr(self, "_wire", 0) - time.time()
            if 0 < left < 0.05: time.sleep(left)
            self.out_ser.break_condition = True; time.sleep(0.001); self.out_ser.break_condition = False; time.sleep(0.0001)
            # 513 bytes op 250.000 baud duren 22,6 ms, plus wat speling voor de USB-chip
            self._wire = time.time() + 0.026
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
                        self._ev.clear()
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
            if not getattr(self, "api", self)._cfg("fast", True):
                time.sleep(max(0.005, 0.033 - (time.time() - start)) if self.out_type == "udmx" else 0.035); continue
            # Even ademhalen, en dan wachten op iets nieuws. Komt er niets, dan gewoon herhalen
            gap = 0.004 if self.out_type == "udmx" else 0.026 if self.out_type != "none" else 0.033
            time.sleep(max(0.002, gap - (time.time() - start)))
            self._ev.wait(max(0.001, 0.034 - (time.time() - start)))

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
        s, o = self._status1(), self.out2
        if not o.want_id: return s
        t = o._status(); return s + " + 2" if t.startswith(("uDMX Locked", "Connected")) else "Output 2: " + t

    def _status1(self):
        if self.out_type != "none" and self._sent_at and time.time() - self._sent_at > 2: return "uDMX not responding, retrying..." if self.out_type == "udmx" else "No DMX output! Check the USB cable"
        return self.usb_status

    def intro_sound(self, at=0):
        INTRO.play(min(6.0, max(0.0, float(at or 0)))); return True
    def intro_sound_stop(self):
        INTRO.stop(); return True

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
        want, proto = self.want_id, self.want_proto; want2 = self.out2.want_id
        try:
            # Eerst loslaten: Windows kan geen driver wisselen terwijl de interface in gebruik is
            self.set_output("", "opendmx"); self.out2.set_output("", self.out2.want_proto); time.sleep(0.3)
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
        self.out2._udmx_be = ""
        if want2: self.out2.set_output(want2, self.out2.want_proto)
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

    def prices_open(self):
        """Prijslijst uit Excel of CSV, als tekst met tabs."""
        try:
            path = file_dialog(False, "prices")
            if not path: return {"ok": False, "cancel": True}
            if os.path.getsize(path) > 20000000: raise ValueError("too big")
            return {"ok": True, "text": xlsx_text(path) if path.lower().endswith(".xlsx") else plain_text(path)}
        except Exception as e:
            log(f"Price list: {type(e).__name__}: {e}")
            return {"ok": False, "error": "Can't read this file. Save it as .xlsx or .csv."}

    def remote_set(self, on):
        if on: self.remote.start()
        else: self.remote.stop()
        return self.remote.info()

    def remote_info(self): return self.remote.info()

    def remote_sync(self, st="", lv=""): return self.remote.sync(st, lv)

    def room_open(self):
        """Laat een scan of 3D-bestand kiezen en maakt er een zaal van."""
        try:
            if not HAS_AUDIO: raise RoomError("This needs the full VibeDMX.exe.")
            path = file_dialog(False, "room")
            if not path: return {"ok": False, "cancel": True}
            d = room_build(*RoomReader.read(path), parts=RoomReader.mesh); d["turn"] = RoomReader.turn; RoomReader.mesh = []; d["name"] = os.path.splitext(os.path.basename(path))[0][:40]
            log(f"Room: {d['n']} points, {d['w']} x {d['d']} x {d['h']} m"); self.room_keep(d)
            return {"ok": True, "room": d}
        except RoomError as e: return {"ok": False, "error": str(e)}
        except MemoryError: return {"ok": False, "error": "This file is too big for this computer. Export a smaller one."}
        except Exception as e:
            log(f"Room file: {type(e).__name__}: {e}")
            return {"ok": False, "error": "Can't read this file. Export it again as GLB, OBJ or PLY."}

    def room_keep(self, d):
        try:
            with self._file_lock:
                with open(ROOM_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f)
                os.replace(ROOM_FILE + ".tmp", ROOM_FILE)
            return True
        except Exception as e: log(f"Room not saved: {type(e).__name__}"); return False

    def room_get(self):
        try:
            with open(ROOM_FILE, encoding="utf-8") as f: d = json.load(f)
        except (OSError, ValueError): return None
        try:
            if isinstance(d, dict) and not d.get("m") and HAS_AUDIO: self.room_walls(d)
        except Exception as e: log(f"Room walls: {type(e).__name__}: {e}")
        return d

    def room_walls(self, d):
        """Zaal van een oudere versie: zoekt het originele bestand en voegt de gladde muren toe. De plek van de zaal blijft gelijk."""
        name, home = str(d.get("name") or ""), os.path.expanduser("~")
        if not name or os.path.basename(name) != name: return False
        for p in (os.path.dirname(os.path.abspath(sys.executable)), os.getcwd(), os.path.join(home, "VibeDMX"), os.path.join(home, "Downloads"), os.path.join(home, "Desktop"), os.path.join(home, "Documents")):
            for ext in ("glb", "gltf", "obj", "ply", "stl"):
                f = os.path.join(p, name + "." + ext)
                if not os.path.isfile(f): continue
                try: n = room_build(*RoomReader.read(f), parts=RoomReader.mesh)
                except Exception as e: log(f"Room walls: {type(e).__name__}: {e}"); continue
                finally: RoomReader.mesh = []
                if n.get("m") and all(abs(float(d.get(k) or 0) - n[k]) <= 0.02 * max(1.0, n[k]) for k in "wdh"):
                    d["m"] = n["m"]; self.room_keep(d); log("Room: smooth walls added from " + os.path.basename(f)); return True
        return False

    def room_note(self, why=""):
        log("Room drawing: " + str(why)[:160]); return True

    def room_drop(self):
        try: os.replace(ROOM_FILE, ROOM_FILE + ".old")
        except OSError: pass
        return True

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


class Out2:
    """Tweede USB-uitgang: stuurt dezelfde 512 kanalen, in een eigen lus. Valt er een uit, dan loopt de andere door."""
    running = True
    def __init__(self, api):
        self.api, self._peer = api, api
        self.out_ser, self.udmx_dev, self.out_type = None, None, "none"
        self.active_id, self.want_id, self.want_proto, self._remembered = "", "", "opendmx", False
        self.usb_status, self._udmx_be, self._udmx_bad, self._udmx_try, self._udmx_n = "", "", 0.0, 0.0, 0
        self.usb_lock, self._on = threading.Lock(), False
        self._ev, self._usent, self._uroll = threading.Event(), None, 0
        self._last_frame, self._retry_at, self._loop_at, self._sent_at, self._gen = None, 0.0, time.time(), 0.0, 0
    def start(self):
        if self._on: return
        self._on, self._loop_at = True, time.time()
        for f, x in ((self._dmx_loop, (0,)), (self._watchdog, ())): threading.Thread(target=f, args=x, daemon=True).start()
    def _build_frame(self): return self.api._build_frame()
for _n in ("_close_handles", "_open_device", "_pick_udmx", "_find_udmx", "_use_udmx", "_udmx_parts", "_send_udmx", "set_output", "_send", "_dmx_loop", "_watchdog"): setattr(Out2, _n, getattr(Api, _n))
Out2._status = Api._status1

if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "--usb-driver":
        _close_splash()
        sys.exit(driver_main(sys.argv[2:]))
    b=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
    A=Api()
    threading.Thread(target=INTRO.make, daemon=True).start()
    webview.create_window("VibeDMX Studio",os.path.join(b,"ui.html"),js_api=A,width=1180,height=740,background_color="#0f1117")
    webview.start()
    A._midi.close()
