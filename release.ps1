param(
    [string]$Version = "v1.7",
    [string]$Changes = "Clean release"
)

Get-Process VibeDMX -ErrorAction SilentlyContinue | Stop-Process -Force
$dlls = @("C:\Windows\System32\libusb0.dll", "C:\Windows\SysWOW64\libusb0.dll") | Where-Object { Test-Path $_ } | ForEach-Object { "--add-binary=$_;." }
py -m PyInstaller --noconfirm --noconsole --onefile --add-data="ui.html;." --hidden-import=usb.backend.libusb0 --collect-all=libusb_package --icon=icon.ico --name=VibeDMX $dlls app.py
Copy-Item "dist\VibeDMX.exe" "VibeDMX.exe" -Force

@"
# ⚡ VibeDMX Studio

A modern, lightweight, and user-friendly DMX512 lighting controller for Windows — built as a clean and intuitive alternative to complex lighting software.

## ⚠️ Windows Defender / SmartScreen Notice
Because **VibeDMX.exe** directly accesses system USB ports to communicate with DMX512 hardware and is not commercially code-signed, **Windows Defender / SmartScreen will likely flag or block it** when you download or run it.

**How to run it:**
1. If a Windows SmartScreen pop-up appears, click **More info** -> **Run anyway**.
2. If Windows Defender blocks or removes the file automatically, open **Windows Security** -> **Virus & threat protection** -> **Protection history**, select the blocked item, and choose **Allow on device** (or add your download folder to exclusions).
3. You can also inspect the full source code (``app.py`` and ``ui.html``) in this repository and build the ``.exe`` yourself.

## ✨ Features
* **Pro Color & White Control:** Live color picker, quick presets, a **White CCT Kelvin slider (1800K–20000K)**, and **LEE & Rosco theater color gels**.
* **Calibrated Default Setup:** Pre-configured for a **7-channel BeamZ JB90R (CH 1–7)** and a **6-channel RGB fixture (CH 8–13)**.
* **Fixture Studio:** Search and import built-in fixture profiles or create custom DMX fixtures (1–16 channels) from scratch.
* **32 Faders with Quick Reset:** Direct channel sliders with individual **Off** buttons under every fader plus a one-click **All Off** reset button.
* **Hidden 512-Channel Universe:** Click the ``⚡ VibeDMX`` logo 3 times to unlock full 512-channel DMX universe control.
* **Broad USB-DMX Compatibility:** Supports standard USB-to-DMX512 interfaces (uDMX, Open DMX, and DMX USB Pro).

## 🚀 Quick Start
1. Download **`VibeDMX.exe`** from this repository.
2. Run ``VibeDMX.exe`` (required runtime and USB driver tools are prepared automatically on first launch).
3. Click **↻ Scan USB**, select your output device, and start controlling your lights!
"@ | Set-Content -Path "README.md" -Encoding UTF8

git add app.py ui.html VibeDMX.exe README.md release.ps1 icon.ico
git commit -m "$Version : $Changes"
git push -u origin main
