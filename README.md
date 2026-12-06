# AI edit style breakdown: learn how a creator edits, second by second

A tool and two templates to teach an AI agent an edit style from reference videos: watch them at 2 frames a second, measure every cut and shot, and turn what it finds into timing rules for editing your own footage. Made by Giancarlo Peysack, free to use under the MIT license.

The guide, [How my AI learns an edit style](GUIDE.md), explains the method. This repository is the starting point.

## What is inside

```
tools/
  ref_breakdown.py       contact sheets at 2 fps, cut times, shot lengths, optional word times,
                         and a second-by-second breakdown.md to fill in
templates/
  breakdown_prompt.md    the prompt that has the agent watch the sheets and write the timing rules
  STYLE.md               the style file: the look, then timing rules (cuts on words, shot length,
                         text pop timing, captions, motion, sound), with blank examples
```

## Quick start

Requirements: Python 3.8+ and ffmpeg (with ffprobe) on your PATH. Optional: Pillow for time labels on the sheets, faster-whisper for word timestamps. Any agent that can read images and files, such as Claude Code.

1. **Install the optional parts** (recommended): `pip install pillow faster-whisper`
2. **Add your references**: put 5 to 10 videos you have the right to analyse in `references/`.
3. **Break them down**: `python3 tools/ref_breakdown.py references/*.mp4 --out breakdown/`
4. **Let the agent watch**: give it `templates/breakdown_prompt.md`. It fills in every `breakdown/<video>/breakdown.md` and writes your `STYLE.md` from `templates/STYLE.md`.
5. **Check the rules** against a few sheets yourself.
6. **Edit your own footage** with the style file, then run the tool on your render and compare the numbers.

Each video gets its own folder:

```
breakdown/<video>/
  frames/          one frame every half second
  sheet_NN.jpg     16 frames per sheet, labelled with the time, CUT in red
  cuts.json        hard cut times in seconds
  shots.csv        shot, start, end, length
  words.json       word timestamps (only with faster-whisper)
  breakdown.md     summary numbers + one row per second to fill in
breakdown/summary.md   shot lengths for all videos together
```

Options: `--fps 4` for very fast edits, `--cut 0.2` if cuts are missed (default 0.3), `--per-sheet 24` for bigger sheets, `--no-words` to skip transcription, `--model` to pick the faster-whisper model.

## Limits

- Hard cuts only. Dissolves, whip pans and cuts between two very similar shots can be missed or doubled. Check `cuts.json` against the sheets.
- At 2 frames a second, anything on screen for less than half a second can fall between frames.
- Word times come from speech recognition and are less exact over music or fast speech. The first run downloads the model.
- Sound is not analysed.
- Copy the format, never the art: no copying their footage, art, music or exact wording. Use your own footage.
- Only analyse videos you have the right to: your own, copies you saved for study, or ones shared with you for this.

## License

MIT, see `LICENSE`.
