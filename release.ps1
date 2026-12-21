param(
    [string]$Version = "v1.6",
    [string]$Changes = "Calibrated 6-channel (16-bit CH 8-13) RGB fixture and synced fine channels"
)

Get-Process VibeDMX -ErrorAction SilentlyContinue | Stop-Process -Force
$dlls = @("C:\Windows\System32\libusb0.dll", "C:\Windows\SysWOW64\libusb0.dll") | Where-Object { Test-Path $_ } | ForEach-Object { "--add-binary=$_;." }
py -m PyInstaller --noconfirm --noconsole --onefile --add-data="ui.html;." --hidden-import=usb.backend.libusb0 --collect-all=libusb_package --name=VibeDMX $dlls app.py
Copy-Item "dist\VibeDMX.exe" "VibeDMX.exe" -Force

$date = Get-Date -Format "yyyy-MM-dd"
$readme = @"
# ⚡ VibeDMX Studio ($Version)

A modern, lightweight, and user-friendly DMX512 lighting controller for Windows — built as a clean and intuitive alternative to complex lighting software.

## 🆕 Latest Update ($Version - $date)
* **$Changes**

## ⚠️ Windows Defender / SmartScreen Notice
Because **VibeDMX.exe** directly accesses system USB ports to communicate with DMX512 hardware and is not commercially code-signed, **Windows Defender / SmartScreen will likely flag or block it** when you download or run it.

**How to run it:**
1. If a Windows SmartScreen pop-up appears, click **More info** -> **Run anyway**.
2. If Windows Defender blocks or removes the file automatically, open **Windows Security** -> **Virus & threat protection** -> **Protection history**, select the blocked item, and choose **Allow on device** (or add your download folder to exclusions).
3. You can also inspect the full source code (``app.py`` and ``ui.html``) in this repository and build the ``.exe`` yourself.

## ✨ Features
* **Pro Color & White Control:** Live color picker, quick presets, a **White CCT Kelvin slider (1750K–20000K)**, and **LEE & Rosco theater color gels** using calibrated Astera DMX RGB values.
* **Calibrated Default Setup:** Pre-configured for a **7-channel BeamZ JB90R (CH 1–7)** and a **6-channel 16-bit RGB fixture (CH 8–13)** with automatic fine-channel syncing.
* **Fixture Studio:** Search and import built-in fixture profiles or create custom DMX fixtures (1–16 channels) from scratch.
* **32 Faders with Quick Reset:** Direct channel sliders with individual **Off** buttons under every fader plus a one-click **All Off** reset button.
* **Hidden 512-Channel Universe:** Click the ``⚡ VibeDMX`` logo 3 times to unlock full 512-channel DMX universe control.
* **Scenes & Live Board:** Save your favorite lighting looks and trigger them with a single click.
* **Broad USB-DMX Compatibility:** Supports standard USB-to-DMX512 interfaces (uDMX, Open DMX, and DMX USB Pro).

## 🚀 Installation & Quick Start
1. Download **`VibeDMX.exe`** directly from this repository.
2. Run ``VibeDMX.exe`` (on first launch, required runtime components and USB driver utilities are set up automatically).
3. If your USB-DMX interface requires a generic USB driver on Windows, select your device in the included driver tool and install **libusb-win32** (or use your interface's standard COM port driver).
4. Click **↻ Scan USB**, select your output device, and start controlling your lights!
"@

$readme | Set-Content -Path "README.md" -Encoding UTF8
$readme | Set-Content -Path "readme.txt" -Encoding UTF8

git add app.py ui.html VibeDMX.exe README.md readme.txt release.ps1
git commit -m "$Version : $Changes"
git push -u origin main
