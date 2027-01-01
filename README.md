<img src="docs/logo.svg" width="72" align="left" alt="VibeDMX logo">

# VibeDMX Studio

DMX lighting software for Windows. You build your stage in 3D, control the lights from there and play shows from a timeline or along with the music.

[Download VibeDMX.exe](https://github.com/luka577/VibeDMX/raw/main/VibeDMX.exe) (Windows 10 or 11, no installation)

![3D stage plan with gobos, lasers and beams](docs/stage-plan.png)

## What you can do with it

Put trusses, decks, a DJ booth and speakers on the stage and hang your lights on them. Click a light in the 3D view to control it, or drag from a moving head to the spot it should hit. You can load a scan or 3D file of the venue (GLB, OBJ, PLY, STL, LAS or XYZ), so you see the light on the real walls. The weight on each truss is added up while you build.

Speakers are models too: subs, tops, floor monitors and line arrays on a cart or hanging, with the number of boxes and the curve you use.

![Building a stage with a line array](docs/speakers.png)

![A village hall in 3D with 14 PAR lights](docs/own-room.png)

The Live tab shows everything the selected light can do: color, aim, zoom, gobos and all of its channels. Click several groups to control them together. If you don't know what a channel does, press Find and watch the light.

![Live tab](docs/live.png)

There are 128 presets for colors, positions, effects and complete looks. Each one can be a normal button, on/off, only while you hold it, or on for a number of beats. The play list runs them one after another, each with its own time.

![Presets](docs/presets.png)

Shows are made on a timeline with separate lanes for light, color, position, effect and smoke. For running it by hand there are 8 playbacks with GO and Flash, Touch FX, and a command line that takes things like `1 thru 4 at 50`, `odd red to blue at 80 in 3` or `red - wait 1 - blue - wait 1 - repeat 8`. You can save your own commands as macros.

![Timeline](docs/show-builder.png)

Music Beat Sync follows whatever plays on the PC. It takes its colors from the album art, and after hearing a song once it knows where the drops are.

The library has more than 1,800 fixtures, including 83 lasers and about 450 lights with their gobos. Anything that's missing you can add yourself.

![Fixture library](docs/fixture-library.png)

It also works with an iPad on the same Wi-Fi (off by default, with a PIN) and with MIDI controllers: Akai APC mini, APC40 mkII and MIDImix, Novation Launchpad and Launch Control XL, Korg nanoKONTROL2, Behringer X-Touch Mini and Compact. Other controllers can be set up by pressing a button and choosing what it does.

![The iPad page with the stage in 3D](docs/ipad.png)

## Getting started

1. Download `VibeDMX.exe` and start it.
2. Plug in your USB-DMX interface and click Scan USB. uDMX, Open DMX and Enttec DMX USB Pro work. A second interface can be set in Settings.
3. Go to Setup > Fixture Studio, search for your light, pick the same number of channels as on the light and click + In show.
4. Set the light to the DMX address the app shows.

### uDMX for the first time

Open Settings > USB driver, choose your uDMX and click Install driver (Windows 8 or newer). It uses the WinUSB driver that comes with Windows. If that doesn't work, use [Zadig](https://zadig.akeo.ie): Options > List All Devices, select uDMX, pick WinUSB and click Install Driver.

### Windows shows a warning

The app isn't code-signed, so SmartScreen may block it. Click More info > Run anyway, or build it yourself.

### Updates and your data

VibeDMX looks for a new version when it opens. You can change that in Settings. Your lights, scenes and shows are in `%APPDATA%\VibeDMX` and are not touched by an update. Backups and the log file are in Settings too. F1 shows the keyboard shortcuts.

## Build from source

```bat
pip install pywebview pyserial pyusb libusb-package pillow soundcard numpy pyinstaller
build.bat
```

`app.py` is the window, the DMX output, music sync and the updater. `ui.html` is the interface. It also has to run on the old Windows browser engine, so it's ES5 JavaScript only.

Switch sounds in the startup animation: Kenney.nl and OpenGameArt (CC0).
