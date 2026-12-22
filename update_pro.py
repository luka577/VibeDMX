import os

# 1. Update app.py naar v3.0.1 en sluit het splash screen zodra het venster klaar is
a = open("app.py", encoding="utf-8").read()
a = a.replace('APP_VERSION = "v3.0.0"', 'APP_VERSION = "v3.0.1"')

splash_hook = '''def _close_splash():
    try:
        import pyi_splash
        pyi_splash.close()
    except:
        pass

'''

if "def _close_splash():" not in a:
    a = a.replace('if __name__ == "__main__":', splash_hook + 'if __name__ == "__main__":', 1)
    a = a.replace("webview.start()", "webview.start(_close_splash)", 1)

open("app.py", "w", encoding="utf-8").write(a)

# 2. Vernieuw build.py met Splash Screen generator + Windows Metadata
build_code = '''import os, subprocess
from PIL import Image, ImageDraw, ImageFont

def make_splash():
    w, h = 620, 320
    img = Image.new("RGB", (w, h), "#0f1117")
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, w - 1, h - 1), outline="#38bdf8", width=3)
    draw.rectangle((14, 14, w - 15, h - 15), outline="#1e293b", width=1)
    if os.path.exists("icon.ico"):
        ico = Image.open("icon.ico").convert("RGBA").resize((150, 150))
        img.paste(ico, (42, 85), ico)
    try:
        f_title = ImageFont.truetype("segoeui.ttf", 34)
        f_sub = ImageFont.truetype("segoeui.ttf", 17)
        f_ver = ImageFont.truetype("segoeui.ttf", 14)
    except:
        f_title = f_sub = f_ver = ImageFont.load_default()
    draw.text((220, 95), "VibeDMX Studio", fill="#38bdf8", font=f_title)
    draw.text((222, 145), "DMX512 & Beat-Sync Controller", fill="#e2e8f0", font=f_sub)
    draw.text((222, 185), "Starting USB & Audio Engine...", fill="#94a3b8", font=f_sub)
    draw.text((222, 235), "v3.0.1  |  Open-Source Edition", fill="#64748b", font=f_ver)
    img.save("splash.png", "PNG")

def make_version_file():
    info = """VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=(3, 0, 1, 0),
    prodvers=(3, 0, 1, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=(
    StringFileInfo(
      (
        StringTable(
          '040904B0',
          (
            StringStruct('CompanyName', 'VibeDMX'),
            StringStruct('FileDescription', 'VibeDMX Studio - DMX512 Lighting Controller'),
            StringStruct('FileVersion', '3.0.1.0'),
            StringStruct('InternalName', 'VibeDMX'),
            StringStruct('LegalCopyright', 'Copyright (c) 2026 VibeDMX'),
            StringStruct('OriginalFilename', 'VibeDMX.exe'),
            StringStruct('ProductName', 'VibeDMX Studio'),
            StringStruct('ProductVersion', '3.0.1.0')
          )
        ),
      )
    ),
    VarFileInfo((VarStruct('Translation', (1033, 1200)),))
  )
)"""
    open("version_info.txt", "w", encoding="utf-8").write(info)

def build():
    make_splash()
    make_version_file()
    dlls = list(f"--add-binary={p};." for p in (r"C:\\Windows\\System32\\libusb0.dll", r"C:\\Windows\\SysWOW64\\libusb0.dll") if os.path.exists(p))
    args = list((
        "py", "-m", "PyInstaller", "--clean", "--noconfirm", "--noconsole", "--onefile",
        "--exclude-module=tkinter", "--collect-all=soundcard",
        "--add-data=ui.html;.", "--splash=splash.png", "--version-file=version_info.txt",
        "--hidden-import=usb.backend.libusb0", "--collect-all=libusb_package",
        "--name=VibeDMX"
    )) + dlls + list(("app.py",))
    if os.path.exists("icon.ico"):
        args.insert(-1, "--icon=icon.ico")
    subprocess.run(args, check=True)

if __name__ == "__main__":
    build()
'''

open("build.py", "w", encoding="utf-8").write(build_code)
print("PRO_BRANDING_READY")
