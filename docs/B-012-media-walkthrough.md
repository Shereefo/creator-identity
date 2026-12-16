# Offline media walkthrough

Run this synthetic example from the repository root on macOS after
[Python setup](../README.md#setup). Use a private, trusted terminal and
trusted local tools on PATH. No channel, sign-in or personal media is needed.

## Optional setup

Installation and the model download need connectivity once. The CLI never
installs tools or fetches a model. Skip this setup for notes and captions.

```bash
brew install ffmpeg tesseract whisper-cpp
mkdir -p .venv/share/creator-identity
model="$PWD/.venv/share/creator-identity/ggml-base.en.bin"
curl --fail --location --no-clobber --output "$model" 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin?download=true'
shasum -a 256 "$model" "$(brew --prefix)/share/tessdata/eng.traineddata"
```

Skip the download if the file is already present. Compare the hashes before
continuing. The CLI checks the exact [English base model](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-base.en.bin)
before recognition. The Tesseract hash identifies the tested English data.
Other installations can have different language files.

| Tested on Apple silicon with Python 3.12 | Version or SHA-256 |
| --- | --- |
| Homebrew FFmpeg and ffprobe | 7.1.1_5 |
| whisper.cpp with `whisper-cli` | 1.7.6 |
| Tesseract | 5.5.1 |
| `ggml-base.en.bin` | `a03779c86df3323075f5e796cb2ce5029f00ec8869eee3fdfb897afe36c6d002` |
| `eng.traineddata` | `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2` |

## Make an eight-second test clip and two labeled images

Use the installed Samantha voice and Arial Bold font. The clip starts
speech half a second after the first card. A second card appears at 3 s.

```bash
work=$(mktemp -d)
(
  set -e
  cd "$work"
  say -v Samantha -r 135 -o garden.aiff 'Welcome to the garden. The herb is basil. Grow fresh basil in a sunny window.'
  font='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
  ffmpeg -v error -f lavfi -i 'color=white:s=960x540:r=10:d=8' \
    -itsoffset 0.5 -i garden.aiff \
    -vf "drawtext=fontfile=${font}:text=BASIL:fontsize=100:x=150:y=180:fontcolor=black:enable='lt(t,3)',drawbox=enable='gte(t,3)':x=0:y=0:w=iw:h=ih:color=black:t=fill,drawtext=fontfile=${font}:text=HARVEST:fontsize=100:x=140:y=180:fontcolor=white:enable='gte(t,3)'" \
    -c:v libx264 -pix_fmt yuv420p -c:a aac garden.mp4
  ffmpeg -v error -f lavfi -i 'color=white:s=960x540' \
    -vf "drawtext=fontfile=${font}:text=BASIL:fontsize=110:x=160:y=180:fontcolor=black" \
    -frames:v 1 packet.jpg
  ffmpeg -v error -f lavfi -i 'color=white:s=960x540' \
    -vf "drawtext=fontfile=${font}:text=GARDEN NOTES:fontsize=80:x=100:y=180:fontcolor=black" \
    -frames:v 1 screen.png
  printf 'Herb: mint\nBasil in a sunny window\n' > notes.txt
)
offline_cli() {
  sandbox-exec -p '(version 1)(allow default)(deny network*)' \
    .venv/bin/python -B -m creator_identity "$@"
}
```

Continue with the [README walkthrough](../README.md#try-real-media-offline)
in the same shell. The macOS wrapper denies network access for the CLI and
its children. Ordinary runs restrict FFmpeg to local files and disable
external track references. They rely on trusted local executables and do
not impose an OS firewall. Use a network-isolated environment if the
wrapper is unavailable.

## Inspect coverage

Speech uses the first audio stream, mono 16 kHz PCM and English CPU
recognition. Timings are estimates relative to the first video stream.
Recognition can be wrong. Missing or inconsistent offsets, silence and
audio longer than 30 minutes can prevent transcription.

Sampling uses the first frame, scene scores above 0.4 and a fallback
after five seconds without a sample. Samples are at least one second
apart. Inspect the actual frame times even when OCR finds no words.
Reaching 60 samples flags potentially truncated coverage. Short-lived
details can be missed. OCR reports line boxes in decoded pixels from the
top left and mean word confidence. Images are limited to 24 megapixels.
The tool timeout is 90 seconds per call and five minutes for speech.
Each process output stream and the speech JSON have a 4 MiB limit.
Allow disk space for temporary copies, audio, model and sampled frames.

In the tested run, the speech estimate was 453–5413 ms. The packet read
BASIL at (168, 180), 319 × 81 pixels. The screenshot read GARDEN NOTES
at (104, 180), 636 × 60 pixels. Both images were 960 × 540. Five mentions
of basil came from three distinct files. Recognition can vary by version.
Keep or remove the synthetic workspace after review. The CLI removes its
own working files automatically.
