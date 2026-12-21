import os, sys, json, time, shutil, threading, urllib.request, webview, serial
import serial.tools.list_ports

try:
    import usb.core, usb.backend.libusb0, libusb_package
    HAS_USB = True
except:
    HAS_USB = False

DATA_DIR = os.path.join(os.getenv("APPDATA") or os.getcwd(), "VibeDMX")
os.makedirs(DATA_DIR, exist_ok=True)
PROJ = os.path.join(DATA_DIR, "vibedmx_data.json")
FLAG = os.path.join(DATA_DIR, "setup_v2.flag")

DEFAULT_DATA = {
    "fixtures": [
        {"name": "BeamZ JB90R Star Ball", "type": "BeamZ_JB90R", "start": 1},
        {"name": "Generic RGB Lamp (6ch)", "type": "RGB16", "start": 8}
    ],
    "scenes": {
        "Party Mix": [255, 255, 0, 120, 0, 180, 0, 0, 0, 100, 100, 255, 255] + [0]*499,
        "Chill Blue": [255, 0, 255, 0, 0, 60, 0, 0, 0, 50, 50, 255, 255] + [0]*499,
        "All Off": [0]*512
    }
}

def run_first_time_setup():
    if os.path.exists(FLAG): return
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk()
    root.title("VibeDMX Studio - Setup")
    root.geometry("440x180")
    root.configure(bg="#0f1117")
    root.resizable(False, False)
    tk.Label(root, text="⚡ VibeDMX First-Time Setup", fg="#38bdf8", bg="#0f1117", font=("Segoe UI", 14, "bold")).pack(pady=(18, 6))
    tk.Label(root, text="Preparing USB-DMX drivers...", fg="#e2e8f0", bg="#0f1117", font=("Segoe UI", 10)).pack(pady=6)
    bar = ttk.Progressbar(root, length=360, mode="determinate")
    bar.pack(pady=10)

    def worker():
        try:
            bar["value"] = 45
            base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
            src_dll = os.path.join(base, "libusb0.dll")
            if os.path.exists(src_dll):
                try: shutil.copy2(src_dll, os.path.join(DATA_DIR, "libusb0.dll"))
                except: pass
            bar["value"] = 85
            zadig_exe = os.path.join(DATA_DIR, "zadig-2.9.exe")
            try:
                if not os.path.exists(zadig_exe):
                    urllib.request.urlretrieve("https://github.com", zadig_exe)
                os.startfile(zadig_exe)
            except: pass
            with open(FLAG, "w") as f: f.write("ok")
            bar["value"] = 100
            time.sleep(0.6)
        finally:
            root.after(0, root.destroy)

    threading.Thread(target=worker, daemon=True).start()
    root.mainloop()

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
        threading.Thread(target=self._dmx_loop, daemon=True).start()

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
                if d.get("fixtures"):
                    changed = False
                    for fx in d["fixtures"]:
                        if fx.get("type") == "RGB":
                            fx["type"] = "RGB16"
                            fx["name"] = "Generic RGB Lamp (6ch)"
                            changed = True
                    if changed: self.save_data(d)
                    return d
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
    run_first_time_setup()
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    webview.create_window("VibeDMX Studio", os.path.join(base, "ui.html"), js_api=Api(), width=1180, height=740, background_color="#0f1117")
    webview.start()
