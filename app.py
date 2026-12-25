APP_VERSION = "v4.14.0"
import array, os, re, sys, io, json, subprocess, time, ctypes, base64, hashlib, secrets, asyncio, itertools, threading, webbrowser, urllib.request, urllib.error, urllib.parse, webview, serial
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
        self.held = 0.0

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

    def step(self, now, bpm, beat_float, level, drop, style="auto", every=16):
        """Schuift de tijd op. beat_float loopt door met de muziek mee."""
        self.t, self.bpm = now, bpm
        jump = beat_float < self.beat - 8 or beat_float > self.beat + 32
        self.beat = beat_float
        if jump: self.next = self.next_move = self.beat
        lv = {"calm": 0, "party": max(1, level), "hard": 2}.get(style, level)
        # pas wisselen als het echt rustiger of drukker is, niet bij elke hapering
        if lv != self.level:
            if not self.held: self.held = now
            if now - self.held > (1.2 if lv > self.level else 2.5): self.level, self.held, self.force, self.next_move = lv, 0.0, True, 0.0
        else: self.held = 0.0
        if drop and style != "calm" and now - self.flash > 8:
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
        self.show.force = True
        return self.beat_sync

    def get_sync_state(self):
        return {"track": self.track_title, "sync": self.beat_sync, "rgb": self.cur_rgb, "beat": round(self.beat_level, 2), "music": self._music_info(), "usb": self._status(), "active_id": self.active_id}

    def _music_info(self):
        s, t = self.show, self.track
        if not self.beat_sync: return None
        heard = time.time() - self._heard < 1.5
        return {"ov": {str(k): v for k, v in self._music.items()}, "bpm": round(t.bpm) if t and t.bpm else 0, "beat": round(s.beat, 3), "heard": heard, "name": s.NAMES.get("drop" if time.time() - s.flash < 1 else s.pat, s.pat), "level": s.level}

    def music_next(self): self.show.force = True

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

    def _music_frame(self, now, beat, bpm, level, drop, dt):
        L, info = self._music_lamps(), self.data.get("lib_info") or {}
        num = lambda v, d: v if isinstance(v, (int, float)) and not isinstance(v, bool) else d
        try: every = max(4, min(64, int(self._cfg("musEvery", 16))))
        except (TypeError, ValueError): every = 16
        self.show.step(now, bpm, beat, level, drop, self._cfg("musStyle", "auto"), every)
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
                            self.track.feed(data, now)
                        # Lang stil: opnieuw openen, misschien is er een andere luidspreker gekozen
                        elif now - quiet > 8: break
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
                beat += dt * bpm / 60
                if heard and t.bpm and t.beat0:
                    # Klok zachtjes gelijk trekken met de echte tel
                    err = ((now - t.beat0) * bpm / 60 - beat + 0.5) % 1.0 - 0.5
                    beat += err * (0.12 if abs(err) < 0.25 else 0.35)
                    level, drop = t.level, now - t.drop < 0.15
                elif self.track_title.startswith("⏸"): level, drop = 0, False
                # Muziek speelt ergens anders (bijvoorbeeld op je telefoon): rustig blijven afwisselen
                else: level, drop = 1 + (int(beat // 32) % 3 == 2), False
                self._music_frame(now, beat, bpm, level, drop, dt)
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
