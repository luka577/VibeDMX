<img src="docs/logo.svg" width="72" align="left" alt="VibeDMX logo">

# VibeDMX Studio

A DMX512 lighting controller for Windows: control your lights in a 3D stage plan, build shows on a timeline, and sync to music.

**[⬇ Download VibeDMX.exe](https://github.com/luka577/VibeDMX/raw/main/VibeDMX.exe)** (Windows 10/11, no installation needed)

![VibeDMX startup screen: two spotlights form the V of the logo](docs/startup.jpg)

![3D stage plan with gobos, lasers and live light beams](docs/stage-plan.png)

## Features

- **3D stage plan:** build your stage with trusses, decks, a DJ booth, subwoofers and speaker tops. Click a light to control it and see the beams live.
- **Standing poles:** put a moving head on its own pole or truss tower, or on top of a truss.
- **Center and ring apart:** only the center, only the ring, own colors and ring effects for the Rogue Outcast 1 BeamWash and 2X Wash, with zoom in 3D.
- **Presets:** 4 pages of 32 pads. Choose what a preset saves and for which lights, use it as normal, on/off, hold or timed button, go back to the look before, and play them by hand, in order, at random or on the beat.
- **Festoon lights:** click the places in your room where the cable should hang, choose how many RGB lamps are on it, and control color and strobe.
- **Separate lamps on a bar:** slide and aim every lamp of a 4-lamp PAR bar by itself, or take one off and put it anywhere on the stage.
- **Walk through your show:** move through the 3D view with W A S D, like in a game. Walls, the bar and the stage have hitboxes.
- **Dance floor limit:** lines from every moving head find the walls. Live effects and music sync cover the whole dance floor and never leave it. Change the area by dragging, seen from the DJ side or from the light itself.
- **Truss weight:** knows the real weight of 1,777 lights and works out the truss from its size. It adds up what hangs on a truss and shows it per hang point, next to the load your venue or manual allows.
- **Business mode:** fill in a budget and your own price list (Excel or CSV) and get suggestions that fit the size of the dance floor. One click places the truss, lights, speakers and DJ around your dance floor in 3D. It looks for the best DJ spot: on a stage, a wall behind, close to the dance floor and with a clear view of it.
- **Stage files:** save your stage as a `.vibestage` file and open it on another PC.
- **Show builder:** put looks, a color per light, positions, effects and smoke on a timeline, accurate to 0.1 second. Several things can run at the same time.
- **Aim points:** pick a spot on stage and let your moving heads shine on it.
- **Lasers:** readable buttons for every channel of 83 lasers and laser bars, such as color, pattern, rotation and programs. Their beams move in the 3D view and land on your walls and floor.
- **Fixture library:** more than 1,800 fixtures (242 from Chauvet) with their DMX modes and a 3D model for every type of light, plus a builder for your own. Click one of your lights and it lights up, so you know which one it is.
- **Touch FX:** big touch buttons for strobe, blinder, blackout, smoke and other special effects, on top of whatever is running.
- **Live FX:** color, movement and beam effects, optionally synced to the BPM.
- **Music sync:** follows the tempo, energy and drops of any song on your PC, with colors from the album art. Patterns, colors and movement keep changing.
- **Learns your songs:** play a song once from start to finish and VibeDMX remembers where the breaks and drops are. Next time it builds up to the drop.
- **Playbacks:** 8 faders with cue lists, GO and Flash buttons, and a command line like `1 thru 4 at 50`.
- **Program on your iPad:** scan the code in Settings and stand in front of the stage. Place trusses and lights, set home positions, make presets and scenes, and test your show, on a map or in 3D with your own room. Off by default, protected with a PIN, on your own Wi-Fi only.
- **Presets:** 128 buttons for colors, positions, effects and complete looks, with fade, beat sync and auto mode. One click makes the first 32 for your own lights.
- **Your own room in 3D:** open a LiDAR scan or 3D file (GLB, OBJ, PLY, STL, LAS, XYZ), or type the size. You see the real surfaces and textures, and your lights shine on them.
- **Gobos:** every gobo of your light as a button with its picture, plus shake, rotation and prism, for almost 450 lights. The pattern shows up in the 3D view.
- **Live controls:** groups, scenes, flash pads, smoke buttons, master dimmer and blackout.
- **MIDI controllers:** real buttons and faders for your presets, effects, playbacks and master. Ready to use with the Akai APC mini (old and mk2), APC40 mkII and MIDImix, Novation Launchpad and Launch Control XL, Korg nanoKONTROL2 and Behringer X-Touch Mini and Compact. The lights on the pads follow your presets on most of them. For any other controller, press a button and choose what it does.
- **Command bar:** type what you want, like `odd red to blue at 80`, `movers aim dj` or `fx rainbow`. Put ` - ` between commands to run more at once: `all off - 1 thru 4 red at 50 - fx pulse`. Type `help` for all commands.
- **Keyboard shortcuts:** duplicate lights, copy and paste blocks, undo and more. Press **F1** for the list. The command guide is under **⚙️ Settings** too.

## Screenshots

**Your own room in 3D, with your lights shining on it**

![A village hall in 3D with 14 PAR lights](docs/own-room.png)

**Build a show on the timeline**

![Show builder with timeline and scenes](docs/show-builder.png)

**Presets, made for your own lights**

![Preset buttons for colors, positions and effects](docs/presets.png)

**Find your light and see every channel**

![Fixture library with channel list and 3D model](docs/fixture-library.png)

## Getting started

1. Download `VibeDMX.exe` and start it.
2. Connect your USB-DMX interface and click **Scan USB**. Supported: uDMX, Open DMX and Enttec DMX USB Pro. Two interfaces at the same time? Choose the second one under **⚙️ Settings > Second USB output**.
3. Open **Setup > Fixture Studio**, search for your light, choose the same number of channels as on the light itself, and click **+ In show**.
4. Set your light to the DMX address the app shows.

**First time using uDMX?** Open **⚙️ Settings > USB driver**, choose your uDMX and click **Install driver**. This needs Windows 8 or newer. It uses the WinUSB driver that is already part of Windows. If that doesn't work, use [Zadig](https://zadig.akeo.ie): choose *Options > List All Devices*, select uDMX, pick `WinUSB` and click *Install Driver*.

**Windows shows a warning?** The app isn't code-signed, so SmartScreen may block it. Click *More info > Run anyway*, or build it yourself from the source below.

**Updates:** VibeDMX looks for a new version when it opens. Under **⚙️ Settings** you can choose to install updates automatically or turn this off.

Your lights, scenes and shows are saved in `%APPDATA%\VibeDMX`. You can make or restore a backup under **⚙️ Settings**, where you'll also find the log file if something doesn't work.

## Build from source

```bat
pip install pywebview pyserial pyusb libusb-package pillow soundcard numpy pyinstaller
build.bat
```

| File | What it does |
|---|---|
| `app.py` | Window, USB-DMX output, music sync and updater |
| `ui.html` | The whole interface |
| `build.bat` | Builds `VibeDMX.exe` |

The interface has to run on the old Windows browser engine too, so `ui.html` uses ES5 JavaScript only.

Switch sounds in the startup animation: Kenney.nl and OpenGameArt (CC0).
