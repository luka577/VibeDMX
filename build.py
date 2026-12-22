import sys, os, subprocess
from PIL import Image, ImageDraw, ImageFont

def build():
    dlls = [f"--add-binary={p};." for p in (r"C:\Windows\System32\libusb0.dll", r"C:\Windows\SysWOW64\libusb0.dll") if os.path.exists(p)]
    args = [sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", "--noconsole", "--onefile", "--exclude-module=tkinter", "--collect-all=soundcard", "--add-data=ui.html;.", "--hidden-import=usb.backend.libusb0", "--collect-all=libusb_package", "--name=VibeDMX"] + dlls + ["app.py"]
    if os.path.exists("icon.ico"): args.insert(-1, "--icon=icon.ico")
    if os.path.exists("splash.png"): args.insert(-1, "--splash=splash.png")
    if os.path.exists("version_info.txt"): args.insert(-1, "--version-file=version_info.txt")
    subprocess.run(args, check=True)

if __name__ == "__main__":
    build()
