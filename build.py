import os, subprocess

def build():
    dlls = list(f"--add-binary={path};." for path in (r"C:\Windows\System32\libusb0.dll", r"C:\Windows\SysWOW64\libusb0.dll") if os.path.exists(path))
    args = list(("py", "-m", "PyInstaller", "--clean", "--noconfirm", "--noconsole", "--onefile", "--exclude-module=tkinter", "--collect-all=soundcard", "--add-data=ui.html;.", "--hidden-import=usb.backend.libusb0", "--collect-all=libusb_package", "--name=VibeDMX")) + dlls + list(("app.py",))
    if os.path.exists("icon.ico"):
        args.insert(-1, "--icon=icon.ico")
    subprocess.run(args, check=True)

if __name__ == "__main__":
    build()
