# Checks and builds

## Run the checks

From the repository root with the desktop dependencies installed, run

```powershell
python -B -m unittest discover -s tests -v
```

The ordinary tests need no game files. They use blank buffers below the launcher's image checks, synthetic archive entries and a digital pilot that reads the previous update. They cover all courses, fuel exhaustion, a failed approach, reset, entering initials, strip addressing, cut alignment and rejection of bad inputs.

The [battle checks](../tests/test_battle.py) run without an audio device. They compare each impact request with the first picture of its hit take, fly without firing, and check the engine, boost, stereo placement, resets and optional sound files. They test events and sample data. Listening to the final mix is a separate check.

A neutral test pattern also checks that the first two brightness levels above black remain distinct at three display widths. One additional test can decode the whole 9,000-mile run from your own files without opening a window or writing captures. Set these variables only in the test shell. Leave them unset for the media-free tests.

```powershell
$env:OGA_TEST_ROMS = (Resolve-Path ..\roms).Path
$env:OGA_TEST_VIDEO = (Resolve-Path ..\transfer.mp4).Path
python -B -m unittest discover -s tests -v
```

You can set `OGA_TEST_FIRST` for a known frame offset. For an independent reference check, run `python -B tools/lettering.py ..\roms` with both cabinet sets present.

## Listening checks for 0.3.0

With the local game image and the 2× transfer, a scripted Patrol pilot on the low route took the first two rings, steered below the third and recovered for the last two. The score reached 50,250 with 19 hits and four rings. We recorded the Desktop mixer through the SDL disk driver. The film channel stayed idle throughout the approach.

We replayed the same controls through the display and compared all 1,106 updates with the audio run. The picture numbers, flight phases, ring counts and 17 logged events agreed. The missed ring sounded at approach frame 412. Braking started at 585. The catches sounded at picture 13,061 and the final pass started at 13,083. The 960 × 720 clip uses the recorded stereo mix with 6 dB of gain and a short fade at the cut.

A second pilot missed all five rings. The first four produced a single descending signal each. The last missed ring coincided with the debrief and produced one longer warning. The catches and final pass stayed silent.

The three-wave control in [test_battle.py](../tests/test_battle.py) covers all 19 rings, including the four in the escort pass. There are three brake and latch sequences and one close pass. The test also checks the [three engine edits](sound.md) against their release hashes.

## What was tested on Windows

The following are scripted cabinet runs with Red's v0.5.0 build and an existing 2× CHD. The pilots supplied steering, selection, boost and trigger inputs. They could read the target coordinates. They were testing the flight rules and the machine's response, so these are not human records or difficulty ratings.

| Mission | Route | Raiders | Rings | Landings | Score |
| --- | --- | ---: | ---: | ---: | ---: |
| 3,000 miles | Sky | 19 | 5 | 1 | 48,250 |
| 6,000 miles | Sky | 36 | 10 | 2 | 95,750 |
| 9,000 miles | Ground | 48 | 19 | 3 | 141,250 |
| PRO | Sky | 48 | 19 | 3 | 133,750 |

- **Disc feedback** — At eight pictures into an impact interval, the script sampled the number reported by the cabinet. All 300 sampled updates across these runs pointed to the paired hit take, within two pictures of the clock. A single impact can produce more than one sampled update.
- **Sound board** — In the 9,000-mile run the audio CPU read 88 requests for each of `0x32` and `0x33`, and 48 for `0x2A`. These counts show command delivery. They do not measure the loudspeaker output.
- **Recovery** — One cabinet session missed all five rings at 43,250 points, ran out of fuel after 13 escapes on a second attempt, restarted the hard course during combat, then scored another hit on the first course. The 43,250 best survived all three restarts.
- **Desktop** — The same scripted 9,000-mile flight finished at 141,250 on both the original 640 × 480 recording and the new 1408 × 960 transfer. Both runs checked picture timestamps during play. A separate real-time test used scripted SDL input to select the hard mission, pause, resume, score the first hit and restart.
- **Video recipes** — The two main 2× routes were tested with 36-picture previews. Two full-length faithful exports retained all 20,949 picture times and the times and contents of all 30,108 AAC packets. See the [full comparison](video.md#check-a-full-copy). A gapped source was rejected. The cabinet trials used an existing disc. Only the Desktop transfers were rebuilt.
- **Limits** — These runs used software input and headless or dummy devices. A physical yoke, an original cabinet, analog output and cross-platform desktop play remain unverified. Direct and cabinet clocks need not agree on every field.

## One pass, two outcomes

We ran the Windows 0.2.1 Desktop player with a scripted pilot, the faithful 2× recording and a 1024 × 768 display. We saved the pilot’s inputs on the 9,000-mile ground route. On the second run we replayed those inputs with the trigger released for the first Raider pass. The stick and boost commands stayed the same. The crosshair coordinates matched throughout the comparison.

| Flight update | Trigger released | Firing on target |
| ---: | ---: | ---: |
| 1,776 | 3,039 | 3,039 |
| 1,777 | 3,040 | 3,070 |
| 1,789 | [3,046](flight/escape.png) | [3,076](flight/impact.png) |
| 1,826 | 3,154 | 3,184 |
| 1,827 | 3,155 | 3,155 |

Updates count from zero. The two other columns are disc picture numbers, starting at one. For 50 updates, or 25 distinct pictures, the hit request stayed exactly 30 pictures ahead. The disc stores this part of the fight in groups of four 30-picture strips. Moving one strip over selects the matching moment in a different take. See [the disc layout](../flight/film.lua), [target windows](../flight/tracks.lua) and [picture selection](../flight/sortie.lua).

The [mission log](flight/debrief.png) comes from the firing run. The pilot hit all 48 Raiders, filled 15 landing rings and four escort rings, and docked three times for 141,250 points. The pilot could read target coordinates. We repeated the captures and compared the PNG files byte for byte. These results describe the new rules in Flight Test.

## Flight panel checks

I rendered the Windows controls offscreen at 840 × 558, 1120 × 744, 1680 × 1116 and 2240 × 1488. I also created a native window on a 1280 × 720 work area and checked that the controls fit. These are layout checks. The larger sizes simulate the display scale.

The launcher read the seven settings from version 0.1.0. The Desktop and Cabinet tabs, guide shortcuts, switch positions and return to the saved mode were checked with a temporary preferences file. **F5** ran the real Desktop check and **Check files** ran the Cabinet check. Both reported **READY TO LAUNCH**. The file selection tests passed a split set and a recording together, then tried duplicate archives, mixed modes and a shared archive in the wrong folder. The tests call the same import routine as a file drop.

I added two recordings to Desktop and switched from 640 × 480 to 1408 × 960, reloaded the saved pair and switched back. Both checks placed picture 1 at frame 2 and found the sound track. The switch is hidden on the Cabinet and Guide pages. Selecting one version alone cleared the alternate path. A missing primary fell back to the available alternate.

For a launch and return test I pressed Enter in the offscreen form. The panel minimized and started the installed runtime. A local test script passed the launcher's arguments to the real player and supplied SDL input. It selected the 9,000-mile flight, paused, resumed, hit the first Raider, restarted and quit. The form returned to its normal size with **FLIGHT ENDED** and accepted input again. The script and original media are separate from the download.

## Build the Windows launcher

The GUI targets x64 Windows and .NET Framework 4.8. It can be built using the framework compiler without a separate SDK. Use a new path outside the checkout.

```powershell
.\windows\build.ps1 -OutputDirectory ..\oga-build
```

Place the executable beside `galactica.py` in a clean export of the source tree. Keep the Python modules, the `effects` folder, the `flight` folder and `windows/Marquee.png` in place. The build creates the winged icon from [Badge.cs](../windows/Badge.cs) and embeds it in the executable. Windows packages consist of the source export and this executable. No Python interpreter or third-party binaries are stored in the ZIP.

The optional launcher obtains [Python 3.13.17 embeddable x64](https://www.python.org/downloads/release/python-31317/) and three binary wheels. [Runtime.cs](../windows/Runtime.cs) pins all URLs and SHA-256 values. Each download is checked before unpacking into a private staging folder. The GUI prompts first. Calling `OpenGalacticaArcade.exe --install-runtime` explicitly requests this setup from the command line.

The alternative is to use your own Python environment and the commands in the [README](../README.md). Neither route obtains game media. The optional video tools run in a separate environment.
