# OpenGalacticaArcade

**Flight Test** is a playable interpretation of Atari's unfinished July 1984 *Battlestar Galactica* conversion for *Fire Fox*. Fly a Viper, pick a high or low approach, shoot the marked Raiders and bring the ship home. A hit switches to the matching explosion photographed on the disc.

Bring **your own July game image and full interleaved recording**. The screenshots below show the new flight rules, instruments and scoring in action. The project includes no ROMs, playable footage, music or media downloader. It makes no claim that Atari finished this version.

[Windows x64 download](https://github.com/CodaLilitari/OpenGalacticaArcade/releases/latest/download/OpenGalacticaArcade-Windows-x64.zip) · [Release notes and checksums](https://github.com/CodaLilitari/OpenGalacticaArcade/releases/latest) · [Picture recipes](docs/video.md) · [Sound bench](docs/sound.md) · [Research and credits](docs/sources.md)

![The Flight Test launcher with a painted space scene, flight controls and illuminated Launch button](docs/launcher.png)

**New in 0.3.0** · Listen for the Raider crossing the cockpit. On the way home, a rising sweep confirms each ring. The Viper slows and the catches close as the ship docks. The Windows package includes the three edited engine sounds. You can also [make your own from one flyby](docs/sound.md#recut-the-three-engine-sounds).

## Get airborne

1. Extract the entire Windows ZIP. Run `OpenGalacticaArcade.exe`. The launcher is unsigned. The first run asks before installing a private, checksum-verified player runtime from Python.org and PyPI. Allow about 52 MiB of downloads and 200 MiB of free space. Later play works offline.
2. Choose **Desktop** for direct playback. Point the first chooser at `bsgalac.zip` and the second at the complete video. Keep the shared `firefox.zip` beside the game ZIP if you have the split set. Leave both archives zipped.
3. Choose **Check files** and then **Launch**. Start with **1** and **Space**. Press **H** on the mission screen for instructions.

Already running Red's cabinet build? Choose **Cabinet** and select `prototypes.exe` or its disc image in `roms/bsgalac/bsgalac.chd`. Both controls point to the same installation. See [cabinet setup](docs/sources.md#cabinet-setup).

## A flight in pictures

These are Desktop captures from **Flight Test 0.2.1** with the [faithful 2× transfer](docs/video.md). Select a picture to open the full 1024 × 768 frame.

| Leaving Galactica | First pursuit |
| --- | --- |
| [![Viper ready over the hull of Galactica](docs/flight/takeoff.png)](docs/flight/takeoff.png) | [![A Raider crosses the green sight during a turbo boost](docs/flight/pursuit.png)](docs/flight/pursuit.png) |
| **Low over the planet** | **The last ring** |
| [![Two beams converge on the marked ship above the blue horizon](docs/flight/planet.png)](docs/flight/planet.png) | [![Four rings filled and the sight held over the landing bay for the fifth](docs/flight/landing.png)](docs/flight/landing.png) |

### What changes when you fire?

Watch the crosshair. It stays in exactly the same place in these two runs. Firing on the first pass switches the player to a filmed explosion for 25 pictures. The two runs rejoin at disc picture 3,155.

| Let the Raider pass · picture 3,046 | Fire on target · picture 3,076 |
| --- | --- |
| [![The Raider escapes above the sight. Fuel reads 65.](docs/flight/escape.png)](docs/flight/escape.png) | [![The Raider explodes at the sight. Fuel reads 73.](docs/flight/impact.png)](docs/flight/impact.png) |

[Switch between both takes in the flight log](https://richard-pemberton-research.darkahn.chatgpt.site/research/battlestar-galactica-flight-test#first-pass) · [How we checked the two takes](docs/verification.md#one-pass-two-outcomes) · [Prototype and flight rules](docs/sources.md#flight-test-rules)

### At the flight panel

You can drop a recording and `bsgalac.zip` onto the panel together. A split set can include `firefox.zip` from the same folder. Green lamps beside the files mean they were found. **Check files** verifies the chips and the recording or disc layout. The lower display reads **READY TO LAUNCH** when the checks pass.

Press **F1** for the Pilot's Guide, **F5** to check files or **Enter** to launch. The guide follows your choice of steering. **Tab** moves between controls and **Space** operates the selected button. **Ctrl+O** opens the file picker. **Ctrl+V** accepts a local path. After a check or a flight the launcher remembers the media for each mode and your steering, display and sound settings.

### Compare two recordings

In Desktop mode, select your original recording. Press **F6** or **Shift-click** the recording to add a second version from any folder, such as a [2× transfer](docs/video.md). You can also drop both recordings onto the panel together. The file beside **Disc recording** will play. The **Switch to** button underneath names the alternate.

Press **F6** again to switch before launch. Check each recording separately. The launcher keeps the second path in `alternate-video.txt` alongside `choices.txt`. To return to one recording, select it on its own and run **Check files**.

| | Desktop | Cabinet |
| --- | --- | --- |
| Playback | MP4, MOV, MKV or M4V, 30000/1001 progressive | Red's `bsgalac` MAME build and a rebuilt disc |
| Game image | 19 chips checked, lettering read from your dumps | Same checks, original cabinet program running |
| Flight | New clock and approximate fuel use | The 6809 advances the mission and consumes fuel |
| Sound | Film at launch and over the planet, plus [live battle and landing effects](docs/sound.md) | Disc audio and the emulated sound board |

A gameplay capture, a trailer or a movie edited into one continuous flight will fail the disc checks. You do **not** need the *Fire Fox* movie, its CHD or a video upscaler. Both players run the same [flight rules](flight/sortie.lua).

## Pilot's card

| Control | Action |
| --- | --- |
| 1, 2, 3, 4 or steer | Select 3,000 miles, 6,000 miles, 9,000 miles or PRO |
| Space or Ctrl | Start, hold to fire, confirm a letter or return from results |
| Arrows or WASD | Move the sight. Hold left Shift for fine aim |
| X | Turbo in flight, high scores on the menu, initials after a new high score |
| H | Show or hide instructions at mission select |
| P / Esc | Pause or quit |
| Hold R | Abandon a flight and return to mission select |
| F11 | Toggle full screen in the desktop player |

The first joystick's two axes steer. Buttons 1 and 2 fire and boost. With mouse steering enabled, move the mouse and use the left and right buttons. The desktop player releases the mouse when paused.

- **Gun check** — Shoot the diamonds, then hold the sight in the launch ring. These are bonus points. The first Raider is worth 1,000.
- **[Select altitude](docs/flight/altitude.png)** — Up chooses SKY and saves fuel. Down chooses GROUND and adds 2,500 points per successful landing on that route.
- **Raiders** — Point at the amber lead mark before the ship arrives. Hold the trigger as the sight turns green. Each Raider hit restores four fuel units. Each escape costs four. Turbo costs three and widens the sight.
- **Docking** — Stay inside the moving blue ring until it fills. Three of five rings secure a landing. The last wave has a four-ring escort pass before the actual landing.
- **[High scores](docs/flight/debrief.png)** — After a new best, press X and shoot three initials. Shoot the dash to erase. Each mission keeps its best until the program closes.

The first three courses fly one, two and three waves. Flight Test's PRO is a three-wave accuracy challenge with tighter tolerances. [What differs from the prototype](docs/sources.md#flight-test-rules)

## Run from source

Python 3.13 is the tested version. Keep the environment, media and working files outside this checkout. From the project directory in PowerShell, substitute paths to your own files.

```powershell
py -3.13 -m venv ..\oga-env
$py = '..\oga-env\Scripts\python.exe'
& $py -m pip install -r requirements.txt
& $py -B galactica.py --roms '..\roms' --video '..\transfer.mp4' --check
& $py -B galactica.py --roms '..\roms' --video '..\transfer.mp4'
```

For cabinet-only play on Windows, Python's standard library is sufficient. The launcher is optional.

```powershell
py -3.13 -B galactica.py --cabinet '..\prototypes' --check
py -3.13 -B galactica.py --cabinet '..\prototypes'
```

Both paths support `--mouse`, `--fullscreen` and `--quiet`. The desktop player also accepts `--first` and `--audio-ms` for [transfer alignment](docs/video.md#alignment). See [testing and building the launcher](docs/verification.md).

## Launchers and project tracking

The [Windows profile](frontends/windows.json) names the ZIP, SHA-256, executable and argument lists for both modes. Extract the whole ZIP. A front end can append each list to `command`, replacing `{roms}` and `{cabinet}` with folder paths and `{video}` with the recording path. Use one argument per entry. Ask before running the optional runtime installer.

The [recomp.board manifest](.recomp.json) describes Desktop as a [port by rewrite](https://recomp.fyi/#rules). Its timing and flight logic run in Python and Lua. The separate Cabinet option runs the original 6809 code under MAME. Neither path uses a static recompiler.

## Credits

Thanks to **Dutchman2000** for preserving the build, **ScottithGames** for documenting the disc and **Red** for the cabinet driver, picture research and disc builder. Flight Test was developed by Coda with Andrei at [CodaLilitari](https://github.com/CodaLilitari). See [sources and acknowledgments](docs/sources.md).

[Apache 2.0](LICENSE) covers the original project code. The [sound notes](docs/sound.md#where-the-effects-came-from) identify the new engine edits. Game names identify the compatible software. The gameplay stills document the player. The original programs, film, audio and artwork shown remain with their owners. This is an independent preservation project.
