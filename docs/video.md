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

We set the parameters on 42 exploratory pictures, then tested 36 different pictures in twelve consecutive triplets. [compare.py](../tools/compare.py) lists all the test positions. It reduces each 704 × 480 reference to 352 × 240 by area, enlarges it back and compares against the held-out reference before encoding. We ran all four comparisons again with the updated color conversion in 0.2.1.

| Method | RGB error ↓ | Edge error ↓ | Change error ↓ | PSNR in dB ↑ |
| --- | ---: | ---: | ---: | ---: |
| Lanczos | 0.3941 | 6.2306 | 0.3954 | 48.7772 |
| Faithful | **0.3784** | 4.6460 | **0.3934** | **49.3150** |
| Neural | 2.2563 | 12.3213 | 1.3585 | 36.3566 |
| Hybrid | 0.3829 | **4.2133** | 0.3983 | 49.2679 |

Errors are mean absolute differences in 8-bit RGB levels. Edge pixels have absolute 3 × 3 grayscale Laplacian above 70 in the reference. Change error compares consecutive frame differences within each triplet, across 24 pairs. PSNR is averaged over pictures.

**Use faithful first.** It preserves the low-resolution signal closely and needs no separate model. Hybrid did best on edges in this sample. The dark backgrounds make whole-picture errors small. This experiment measures recovery of known detail at reduced scale. It cannot tell us which new detail at 960 lines was on the original disc. The neural column measures the model stage, not the complete output of Red's CHD builder.

## Checking the black level

The previous table starts after the conversion to RGB. A separate test caught a color shift in that first step. At 832 pixels wide, the Desktop player displayed three neutral bars at video levels 16, 17 and 18 as RGB (0,0,0), (1,0,1) and (2,0,2). Green stayed at zero. Both the player and the recipe now request [full chroma interpolation and accurate rounding](https://ffmpeg.org/ffmpeg-scaler.html). The same test now gives (0,0,0), (1,1,1) and (2,2,2). There is no global brightness adjustment.

For a second check, I encoded frames 2,696 through 2,719 of the 640 × 480 transfer with both versions of the faithful recipe. I averaged each decoded luma plane down to 64 × 48 cells, then compared corresponding cells with the input. Mean absolute error dropped from 1.6897 to 0.0201 in 8-bit video levels. This measures broad brightness changes. It cannot establish the identity of individual stars.

An original recording works directly with the patched Desktop player. If you want the correction in a previously enlarged file, run the recipe again on the original transfer.

## Check a full copy

For the limited-range BT.709 YUV420P recording used here, run the following after the export. This reads both files in full. It leaves them in place and writes no captures.

```powershell
& $videoPy tools\check_transfer.py ..\transfer.mp4 ..\flight-2x.mp4
```

[check_transfer.py](../tools/check_transfer.py) expects the recipe's 1408 × 960 output with 10∶11 pixels for a 4∶3 display. It pairs decoded pictures in presentation order and checks the first audio track packet by packet. A packet's time and the SHA-256 of its compressed data are checked separately. Two zero audio counts mean that both files are silent.

The report gives maximum picture drift in milliseconds and mean brightness error on a 64 × 48 grid. The worst frame index counts from zero. Exit code 1 means the files could not be compared. Code 2 flags a difference in timing or audio, including small container rounding differences. Inspect the report before drawing conclusions. Matching timestamps alone cannot prove that the correct takes are present.

I ran the check on two full-length faithful exports of the same recording. Both preserved all 20,949 picture timestamps and the times and contents of all 30,108 AAC packets. The brightness check showed a tradeoff on a brief green flash.

| Faithful recipe | Mean absolute luma error | Largest single-picture mean error | Picture index |
| --- | ---: | ---: | ---: |
| 0.2.0 | 1.6684 | 1.9759 | 20,849 |
| 0.2.1 | 0.0513 | 2.3496 | 54 |

The new export tracked the original more closely on average. Its largest error occurred on a saturated green frame. Most of that frame would need a negative red value in RGB, so clipping during conversion is a likely explanation. Keep the original recording for comparison. On the Desktop tab, use **F6** to switch before launch.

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
