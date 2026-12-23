⚡ VibeDMX Studio

A fast, lightweight, and intuitive DMX512 lighting controller for Windows — designed to make live stage lighting, music synchronization, and spatial effects effortless without complex consoles.

✨ Key Features

• 👥 Fixture Groups & Collapsible Drawers: Organize lights into custom groups to control color, dimmer, and effects simultaneously. Grouped fixtures stay neatly tucked inside expandable drawers so your workspace remains clean.
• 🗺️ Interactive 2D Stage Plan: Drag and drop fixtures onto a virtual stage floor (or snap them into Line, Arc/Truss, or 4 Corners layouts) with real-time color feedback on every node.
• ✨ Spatial Live FX Engine: Run three independent real-time effect engines calculated from each fixture's X/Y stage position — assignable per group or across your entire rig:
	• 🎨 Color FX: Rainbow Wave, Left-Right Chase, Center-Out, 2-Color Swap, and Strobe Sparkle with adjustable Speed, Spread, and dual color pickers.
	• 🔄 Move FX: Circle, Figure 8, Pan Sweep, Tilt Wave, and Random/Motor with Speed, Size, and Fan/Phase delay.
	• 🔦 Beam FX: Wave Pulse, Step Chase, Center-Out, Odd/Even, Twinkle, and Strobe Burst for group dimmer and shutter animations.
• 🎧 Spotify Connect & Music Beat Sync: Link your Spotify account to extract live album-art color palettes and pulse your lights to the bass beat, complete with automatic Windows system-audio fallback.
• 🎨 Pro Color & Theater Gels: Instant color picker, quick color presets, and built-in LEE & Rosco theater color gels.
• 💡 Fixture Library & Custom Builder: Pre-calibrated profiles, a searchable fixture catalog, and a custom 1–16 channel fixture builder.
• 🎚️ 32 Faders & 512-Channel Universe: Direct channel sliders with individual Off buttons, a one-click All Off reset, and a full 512-channel universe unlocked by clicking the ⚡ VibeDMX logo 3 times.
• 🔌 Locked & Auto-Reconnecting USB-DMX: Supports uDMX (libusb0/libusb1), Open DMX, and Enttec DMX USB Pro interfaces with automatic handle recovery.
• 🚀 Built-in GitHub Auto-Updater: Automatically checks for new versions on startup and lets you update and restart with a single click.

🚀 Quick Start & USB Driver Setup

1. Download VibeDMX.exe from this repository.
2. First-time uDMX USB setup: If you are using a uDMX USB adapter for the first time on Windows, you need to download Zadig from their official website (https://zadig.akeo.ie):
	• Open Zadig, go to Options -> List All Devices, select uDMX from the dropdown, choose libusb-win32 as the driver, and click Install Driver.
3. Launch VibeDMX.exe — if Windows SmartScreen appears, click More info -> Run anyway.
4. Click ↻ Scan USB, select your DMX interface, and start controlling your lights!

🛠️ Build From Source

All source files (app.py, ui.html, and build.py) are included in this repository so you can inspect or compile the application yourself:
bash
pip install pywebview pyserial pyusb libusb-package pillow soundcard numpy pyinstaller
python build.py
Wees voorzichtig met code.

⚠️ Windows Defender / SmartScreen Notice

Because VibeDMX.exe communicates directly with USB hardware and is not commercially code-signed, Windows Defender or SmartScreen may display a prompt on first launch. You can allow it via Windows Security -> Virus & threat protection -> Protection history, or compile the executable directly from the included source code.
