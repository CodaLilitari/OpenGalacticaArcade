# What the cabinet supplies

The July build has a mission selector, a fuel clock and a laserdisc controller. The film has alternate takes of a Raider escaping or exploding. That leaves an interesting gap between the two. Who decides whether the player hit the Raider, and when should the machine change takes?

Flight Test makes that decision in [sortie.lua](../flight/sortie.lua). You can play the interpretation, close it, then run Red's driver normally to compare the unfinished program.

## Which game image?

Use the **July 24, 1984 cabinet build** released by Dutchman2000 from Atari's sources. [Hidden Palace's build notes](https://hiddenpalace.org/Battlestar_Galactica_%28Jul_24%2C_1984_prototype%29) distinguish it from the development configuration. The reference driver is [Red's prototype-arcade-drivers v0.5.0](https://github.com/CodaLilitari/prototype-arcade-drivers/releases/tag/v0.5.0), based on MAME 0.289.

Both launch paths validate the 19 named entries in [chips.py](../chips.py) by uncompressed size and SHA-1 against the compatible set. Leave the named entries at the root of their ZIPs.

- A split set has the game-specific chips in `bsgalac.zip` and shared parts in `firefox.zip`. Use the actual ROM ZIP, not an outer distribution archive.
- A self-contained `bsgalac.zip` is sufficient if all 19 entries are present. The desktop player reads the lettering from two of those chips and runs its own flight clock.
- A `firefox.chd` cannot substitute for the *Battlestar Galactica* recording. The two games use different film.

## Cabinet setup

Extract Red's Windows driver separately. Keep this layout for the cabinet player.

```text
prototypes/
  prototypes.exe
  plugins/
  roms/
    bsgalac.zip
    firefox.zip
    bsgalac/
      bsgalac.chd
```

Use the driver's `makedisc.exe` and your full interleaved transfer to make the last file once. [Disc and 2× options](video.md#make-a-cabinet-disc) include paths for the original transfer and a preprocessed one.

`--check` inspects the game ZIPs, the executable's presence and the CHD header and metadata. It expects a v5 AVHUFF image with 90,000 fields, laserdisc frame codes, stereo 48 kHz sound and either 720 × 262 or 1440 × 502 per field. This is a layout check. Use a complete disc verification if you suspect damaged hunks.

The launcher asks MAME to skip its normal configuration and NVRAM saves. It runs in a separate profile, sets the fuel switch for play and sends coins and mission inputs. The script changes picture requests and some state in the running machine. It suppresses the inherited overlay, shortens waits and replaces a recurring fuel grant with encounter rewards. It leaves ROMs, disc and the original driver's files alone. Quitting ends the changes. No modification of the driver executable is needed.

The Windows launcher stores its runtime and `choices.txt` under `%LOCALAPPDATA%\OpenGalacticaArcade` by default. Set `OGA_HOME` before launching to use another private folder. Avoid a semicolon in the cabinet path because MAME uses it between search locations. Keep the chosen profile outside the repository.

## Fire Fox as a reference

Run `python -B tools/lettering.py ../roms` to repeat the comparison with both local sets. It checks four strings and a table of tile numbers in memory. It needs only the Python standard library and leaves no image files.

The chip labels and offsets below are enough to repeat the comparison using your own files. Offsets start at zero in the uncompressed chip. Bit 7 terminates each string. In the July file a pair of positioning bytes can separate two lines.

| Evidence | `bsg_6b.bin` | Fire Fox `136026.211` |
| --- | ---: | ---: |
| Mission selection prompt | `0x030A` | `0x0B99` |
| Trigger prompt | `0x05CE` | `0x0E07` |
| Initials prompt, first and second lines | `0x0637`, `0x0643` | `0x0E66`, `0x0E70` |
| Large-character routine | `0x0F33` | `0x172F` |
| 354 matching bytes of tile numbers, space through Z | `0x1279–0x13DA` | `0x1C2F–0x1D90` |

In both games, the digit **0** and the letter **O** use the same six tiles. **1** and **I** have different shapes. Four more codes (`&`, `<`, `>` and `@`) all point to one empty tile. That leaves 55 different tile sequences for the 59 codes.

Both chips load at `$C000`. The 6809 routines at `$CF33` and `$D72F` accept codes `$20` through `$5A` and substitute a space for anything else. Each subtracts `$20`, multiplies by six and reads three pairs of tile numbers from a table at `$D279` or `$DC2F` respectively. The pairs go into tile RAM 64 positions apart. We checked all 256 input values in each routine with the border off. The [comparison tool](../tools/lettering.py) reads the range, stride and table address from those instructions and compares the entries without running the game.

The distinctive slanted letters are already there. [letters.lua](../flight/letters.lua) looks up six tile numbers at `0x11B9 + 6 × ASCII` in the July program. Each number selects a packed 8 × 8 tile of 32 bytes in `136026.125`. The left pixel occupies the high nibble. Two columns by three rows make a 16 × 24 capital. Large headings use the double stroke from pen 7. Small meters add pen 12 for legibility. This choice, the colors and the new screen layouts belong to Flight Test. The repository contains no extracted font.

## Takeoff and mission length in the prototype

We ran the July program directly in Red’s modified MAME driver with the original fuel setting. Two 9,000-mile flights followed the same route through wave one. At the start of wave two we held the yoke centered in one run and pulled back in the other. Both showed 38 fuel and 123,500 points just before their paths diverged. The centered run went to the *Fire Fox* game-over screen. Pulling back brought up **5000 BONUS**, raised the score to 128,500 and kept the flight going.

On the 6,000-mile flight the same bonus raised the score from 63,500 to 68,500. The tiles for **TAKE OFF** were in video RAM at `$1116` for 170 screen updates. We couldn’t read the words in the captures. Pulling back as the sight reappeared against black worked.

The cabinet remembers the pull. While the takeoff check is active, the routine at `$9817` sets a flag at `$0082` if the processed pitch at `$00B4` reaches `$C0` or higher. We ran all 256 possible pitch values through the check in isolation, then returned the input to center. The 64 values from `$C0` through `$FF` still took the success branch at `$97F6` and reached the scoring call at `$6087`. This threshold applies to the cabinet’s internal value. The travel required on a physical controller depends on calibration.

The cabinet's **Pro Limit** switch sets PRO to four waves on Moderate and eight on Hardest. We checked that the switch changed the flag at `$0207` in the running machine. Separately, we ran the 6809 comparisons at `$7A3A` and `$8E16` for all four missions and both flag values. Each reads the wave counter at `$0256`, which starts at zero. The final indices for PRO were 3 and 7. The switch left the shorter routes at one, two and three waves. These are programmed limits. Our flights on the original fuel setting ended before the last wave of PRO.

## Flight Test rules

- The **cabinet** runs the original 6809 code and uses its wave counter, scene, clock, fuel consumption and player feedback. [cabinet.lua](../flight/cabinet.lua) supplements the machine at runtime. It requests projectile and impact sounds from the emulated sound board when the board is free.
- The **desktop player** follows a new cue list at 60,000/1,001 updates per second. [reel.lua](../flight/reel.lua) approximates burn intervals and schedules the transitions. It does not execute a 6809. The player's effects accompany the sound in the user's launch and planet strips.
- **Both** use the same hand-tracked sight positions, firing windows, alternate takes, course selection, bonus targets, boost, docking rings and session high scores. The stick moves the sight over a filmed flight. The player cannot freely pilot the camera.
- Each completed run of Flight Test ends after one, two or three landings. PRO asks for greater accuracy over three waves. The original program's four- or eight-wave PRO limit is a separate behavior documented in [Red's cabinet notes](https://github.com/CodaLilitari/prototype-arcade-drivers/blob/1fa19761e196994d7aff203b9af0004bf97b0d5c/docs/battlestar-galactica.md). The added landings on shorter courses and the bonus escort are design decisions.

## Space battle audio

The surviving laserdisc recording has no battle effects in pictures 2,611–8,250. The program can still make sounds on the cabinet's own board. Flight Test uses that board in Cabinet mode. Two guns alternate commands 0x32 and 0x33. A hit requests 0x2A. The [Fire Fox driver](https://github.com/mamedev/mame/blob/master/src/mame/atari/firefox.cpp) mixes all four POKEY chips into both speakers.

In the July set, the two gun commands each activated one noise channel for 37 display updates. The collision command used two for 44. Those timings informed the new [desktop effects](../battle.py). The slight separation between the guns and the moving stereo position of each fighter are additions to Flight Test.

Desktop starts the turbine when the Raider enters range. A hit cuts it short on the first picture of the explosion. If the Raider escapes, its engine trails away. The high and low approaches have different pitches. Turbo has its own cue. Engine sounds fade as you leave the battle. Desktop can synthesize all these sounds. Flight Test 0.3.0 also includes three edited engine cues blended with the synthesizer. The [sound bench](sound.md) gives the source, cut points, filters and a recipe for making alternatives.

## Landing audio

The flight rules resolve each ring once. A rising sweep confirms a lock and a lower buzz marks a miss. The escort pass gives the same ring signals. Only a successful landing starts the brake and deck sequence. The catches sound on disc picture 13,061, when **DOCKING COMPLETE** first appears on the transfer we checked. The longer final shot also gives the Viper time to pass the camera. These are [new effects](../landing.py) for the Desktop player.

## The launcher

The [flight panel](launcher.png) is a modern design for this project. The [OpenMKZero launcher](https://github.com/CodaLilitari/OpenMKZero) inspired the idea of giving the game its own illustrated marquee. I used OpenAI ImageGen for the [panoramic painting](../windows/Marquee.png). The gold lettering, metal panels, switch caps, lights and winged flight pin are drawn in C#. The illustration and lettering were made for Flight Test. They are separate from the original cabinet graphics and the in-game character generator.

## Acknowledgments

Dutchman2000 released the playable cabinet configuration of the program. ScottithGames documented the interleaved disc on video. Red developed the compatible MAME driver, studied the program and picture timing, and built [makedisc](https://github.com/CodaLilitari/prototype-arcade-drivers/blob/1fa19761e196994d7aff203b9af0004bf97b0d5c/tools/makedisc.cpp). The [MAME Lua reference](https://docs.mamedev.org/luascript/ref-render.html) describes the rendering interface used here.

This repository includes independent code, launcher artwork and three edited engine sounds. The driver, third-party runtimes, tools, optional models and all original game material have their own authors and terms. Please keep media and dumps out of patches and issue reports.
