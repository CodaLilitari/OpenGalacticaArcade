# Film preparation

Try the original transfer first. The direct player reads the interleaved film in place. An optional 2× conversion gives the ships more room on a large screen, but it also enlarges compression artifacts. Keep the original recording.

## Alignment

Use a complete progressive transfer at **30,000/1,001 frames per second**. Preserve every take in recording order, including the takes that seem to repeat. Do not trim the head, blend adjacent frames, interpolate motion, add black bars or run a frame rate conversion. A clip of someone playing has already thrown away the alternate takes.

For the 640 × 480 ScottithGames transfer tested here, disc picture 1 is decoded frame 2, counting video frames from zero. Disc picture `D` therefore lands at `D + 1`. A different head offset is possible. [deck.py](../deck.py) checks for a common displacement at three of four independent cuts around pictures 2,611, 8,251, 13,051 and 13,621. It verifies that the recording reaches 20,820. This detects common mismatches without identifying every frame of the film.

Use `--first N` to give the desktop player a known zero-based starting frame. It still checks the cuts. The default `--audio-ms 64.3` advances the late sound of this particular transfer, following [Red's timing measurements](https://github.com/CodaLilitari/prototype-arcade-drivers/blob/1fa19761e196994d7aff203b9af0004bf97b0d5c/docs/battlestar-galactica.md). Set it to zero for an already aligned file. The video tools leave the audio timing alone.

### How a hit changes pictures

| Region | Disc pictures | Ways | Pictures per piece |
| --- | ---: | ---: | ---: |
| Space | 2,611–8,250 | 4 | 30 |
| Landing | 8,251–13,050 | 8 | 10 |
| Launch and deck | 13,051–13,620 | continuous | — |
| Planet | 13,621–20,820 | 8 | 10 |

For zero-based time `t` within a sequence and zero-based take `v`, the disc picture is

```text
first + (floor(t / piece) * ways + v) * piece + t % piece
```

At the first battle encounter the escape and impact are 30 pictures apart. The game can change the outcome while keeping the fighter in the same place. In the planetary sequences the separation is ten. A landing uses a single approach take. The direct player keeps paired takes together in a small read buffer. Cabinet mode also compensates for the player's seek delay near strip boundaries.

## Optional 2× copies

These commands use [FFmpeg](https://ffmpeg.org/) with libx264 and a separate Python environment. Paths are PowerShell examples from the repository root. Put the output on a drive with plenty of room. The destination must be new and outside this checkout.

```powershell
py -3.13 -m venv ..\oga-video
$videoPy = '..\oga-video\Scripts\python.exe'
& $videoPy -m pip install -r tools\requirements.txt
& $videoPy tools\upscale.py ..\transfer.mp4 ..\sample.mp4 --start 13220 --count 36
& $videoPy tools\upscale.py ..\transfer.mp4 ..\flight-2x.mp4
```

`--count` writes a short silent preview. Omit both range arguments to export a complete copy with the first audio stream copied if present. Use `--ffmpeg 'path\to\ffmpeg.exe'` if FFmpeg is off PATH. The exporter checks packet timing, encoded picture count, geometry and video timestamps before exposing the result. It stops if space falls below its safety margin. The temporary video is written beside the destination. Use MP4 for the tested AAC transfer.

All modes first scale the active picture to 704 × 480 in RGB using FFmpeg Lanczos. The output is 1408 × 960 with 10:11 sample aspect ratio, so a player respecting the flag displays 4:3. The default is H.264 CRF 15. No part of the HUD is burned in.

On a shared work drive, `--reserve-mib 4096` asks the exporter to stop if free space drops below 4 GiB. The default threshold is 192 MiB. The check runs before processing and every 60 input frames.

| Mode | Method |
| --- | --- |
| `faithful` | Default. Lanczos4, downsample once by area, then add a bicubic enlargement of the source residual. No model or GPU needed. |
| `lanczos` | Lanczos4 alone for comparison. |
| `hybrid` | Mix in at most 40% of the neural result on edges. Reduce its weight as disagreement grows, then apply the same residual correction. |
| `anime` | The 2× neural pass used by Red's disc builder, before disc encoding. |

For the two model paths, supply your own [Real-ESRGAN NCNN Vulkan installation](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) with `models/realesr-animevideov3-x2.param` and `.bin` alongside the executable. Choose an existing private scratch folder outside this checkout. The default batch is 24 pictures. Use `--batch 8` for less temporary storage.

```powershell
$model = '..\realesrgan-ncnn-vulkan\realesrgan-ncnn-vulkan.exe'
& $videoPy tools\upscale.py ..\transfer.mp4 ..\hybrid.mp4 --mode hybrid --ncnn $model --scratch ..\scratch
```

## Compare the recipes

The following command emits numbers only. Omit `--ncnn` to compare the two CPU paths. If picture 1 has a different frame index, pass `--first N`.

```powershell
& $videoPy tools\compare.py ..\transfer.mp4 --ncnn $model --scratch ..\scratch
```

We set the parameters on 42 exploratory pictures, then tested 36 different pictures in twelve consecutive triplets. [compare.py](../tools/compare.py) lists all the test positions. It reduces each 704 × 480 reference to 352 × 240 by area, enlarges it back and compares against the held-out reference before encoding.

| Method | RGB error ↓ | Edge error ↓ | Change error ↓ | PSNR in dB ↑ |
| --- | ---: | ---: | ---: | ---: |
| Lanczos | 0.4234 | 6.3335 | **0.3992** | 48.1958 |
| Faithful | **0.4116** | 4.7975 | 0.3994 | **48.6537** |
| Neural | 2.1965 | 12.4650 | 1.3243 | 36.3108 |
| Hybrid | 0.4141 | **4.3637** | 0.4035 | 48.6473 |

Errors are mean absolute differences in 8-bit RGB levels. Edge pixels have absolute 3 × 3 grayscale Laplacian above 70 in the reference. Change error compares consecutive frame differences within each triplet, across 24 pairs. PSNR is averaged over pictures.

**Use faithful first.** It preserves the low-resolution signal closely and needs no separate model. Hybrid did best on edges in this sample. The dark backgrounds make whole-picture errors small. This experiment measures recovery of known detail at reduced scale. It cannot tell us which new detail at 960 lines was on the original disc. The neural column measures the model stage, not the complete output of Red's CHD builder.

## Make a cabinet disc

Use [Red's v0.5.0 tools](https://github.com/CodaLilitari/prototype-arcade-drivers/releases/tag/v0.5.0) in their own folder. Have FFmpeg in that folder or on PATH. Choose **one** of the following commands from the driver directory with no existing destination. Keep an existing working image safe. The default destination is `roms\bsgalac\bsgalac.chd`.

```powershell
# Standard size, original recording
.\makedisc.exe ..\transfer.mp4

# Already processed with one of the 2x recipes
.\makedisc.exe --double ..\flight-2x.mp4

# Red's original neural route, from the original recording
.\makedisc.exe --upscale ..\transfer.mp4
```

The last route expects the `realesrgan-ncnn-vulkan` folder next to `makedisc.exe`. Use `--first N` only when needed for the recording. Do not enlarge an already enlarged video again or apply the sound advance twice. The [builder](https://github.com/CodaLilitari/prototype-arcade-drivers/blob/1fa19761e196994d7aff203b9af0004bf97b0d5c/tools/makedisc.cpp) pads the result to 45,000 pictures because the original program can seek beyond the recorded material. Allow several gigabytes. The 2× cabinet image used in our tests was about 9.1 GB.
