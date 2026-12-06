#!/usr/bin/env python3
"""Second-by-second breakdown of reference videos, so an edit style is copied from what is on screen, not from memory.

  python3 tools/ref_breakdown.py ref1.mp4 ref2.mp4 ... --out breakdown/ [--fps 2] [--per-sheet 16] [--cut 0.3]
                                 [--no-words] [--model small.en]

Only run it on videos you have the right to analyse (your own copies, saved for study).

For each video, writes into <out>/<video name>/:
  frames/       one frame every 1/fps seconds (default 2 a second)
  sheet_NN.jpg  contact sheets, --per-sheet frames each, 4 across, time order left to right, top to bottom.
                With Pillow installed every tile is labelled with its time, and in red with CUT when a cut lands in it.
  cuts.json     hard cut times in seconds (ffmpeg scene score above --cut)
  shots.csv     one row per shot: number, start, end, length
  words.json    word timestamps, only if faster-whisper is installed (pip install faster-whisper)
  breakdown.md  summary numbers and a table with one row per second (cut, words) and empty columns to fill in
And <out>/summary.md: shot length numbers for all videos together.

Needs: Python 3.8+, ffmpeg and ffprobe on PATH. Optional: Pillow (labels on the sheets), faster-whisper (words).
"""
import argparse
import csv
import glob
import json
import os
import re
import statistics
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout.strip()
    return float(out)


def colour_jumps(path, threshold):
    """Second pass in colour: ffmpeg's scene score can miss a cut between two colours of the same brightness
    (a red card to a green card). Compares 32x18 RGB thumbnails of every frame; a jump much bigger than the
    frame before it is a cut."""
    w, h = 32, 18
    p = subprocess.run(["ffmpeg", "-nostdin", "-nostats", "-v", "info", "-i", path, "-vf", f"scale={w}:{h},showinfo",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    times = [float(t) for t in re.findall(rb"pts_time:([\d.]+)", p.stderr)]
    size = w * h * 3
    raw = p.stdout
    cuts, prev, prev_diff = [], None, 0.0
    for i in range(min(len(times), len(raw) // size)):
        cur = raw[i * size:(i + 1) * size]
        if prev is not None:
            diff = sum(abs(x - y) for x, y in zip(cur, prev)) / size / 255
            if diff > threshold * 0.4 and diff > 3 * prev_diff:
                cuts.append(times[i])
            prev_diff = diff
        prev = cur
    return cuts


def detect_cuts(path, threshold):
    """Hard cuts: frames whose scene-change score is above the threshold, plus colour jumps."""
    err = run(["ffmpeg", "-nostdin", "-nostats", "-i", path, "-vf",
               f"scale=320:-2,select='gt(scene,{threshold})',metadata=print", "-an", "-f", "null", "-"]).stderr
    found = [float(t) for t in re.findall(r"pts_time:([\d.]+)", err)] + colour_jumps(path, threshold)
    cuts = []
    for t in sorted(found):
        if not cuts or t - cuts[-1] > 0.1:
            cuts.append(round(t, 2))
    return cuts


def extract_frames(path, folder, fps):
    os.makedirs(folder, exist_ok=True)
    for f in glob.glob(os.path.join(folder, "f*.jpg")):
        os.remove(f)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path, "-vf", f"fps={fps},scale=360:-2",
                    "-q:v", "3", os.path.join(folder, "f%04d.jpg")], check=True)
    return sorted(glob.glob(os.path.join(folder, "f*.jpg")))


def make_sheets(frames, cuts, fps, per_sheet, out_dir, frames_dir):
    """Labelled sheets with Pillow; plain ffmpeg tiles without it."""
    for old in glob.glob(os.path.join(out_dir, "sheet_*.jpg")):
        os.remove(old)
    count = (len(frames) + per_sheet - 1) // per_sheet
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        rows = (per_sheet + 3) // 4
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", "1", "-i",
                        os.path.join(frames_dir, "f%04d.jpg"), "-vf", f"tile=4x{rows}:padding=6:color=white",
                        os.path.join(out_dir, "sheet_%02d.jpg")], check=True)
        print("  (Pillow not installed: sheets have no time labels. Tile i of sheet k = second "
              f"((k-1)*{per_sheet} + i) / {fps:g}, counting from 0.)")
        return count

    font = None
    for name in ["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "C:/Windows/Fonts/arialbd.ttf"]:
        try:
            font = ImageFont.truetype(name, 26)
            break
        except OSError:
            pass
    font = font or ImageFont.load_default()

    def label(p, t):
        im = Image.open(p).convert("RGB")
        d = ImageDraw.Draw(im)
        has_cut = any(t - 1 / fps < c <= t for c in cuts)
        txt = f"{t:.1f}s" + ("  CUT" if has_cut else "")
        d.rectangle([0, 0, 12 + 15 * len(txt), 34], fill=(230, 30, 30) if has_cut else (0, 0, 0))
        d.text((6, 3), txt, fill="white", font=font)
        return im

    for k in range(0, len(frames), per_sheet):
        tiles = [label(p, (k + i) / fps) for i, p in enumerate(frames[k:k + per_sheet])]
        w, h = tiles[0].size
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6), "white")
        for i, tile in enumerate(tiles):
            sheet.paste(tile, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
        sheet.save(os.path.join(out_dir, f"sheet_{k // per_sheet + 1:02d}.jpg"), quality=86)
    return count


def transcribe(path, model_name):
    """Word timestamps with faster-whisper. Returns [(word, start, end)] or None when it is not installed."""
    try:
        from faster_whisper import WhisperModel
        import numpy as np
    except ImportError:
        return None
    pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    if not pcm:
        return []
    model = WhisperModel(model_name, compute_type="int8")
    segments, _ = model.transcribe(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768, word_timestamps=True)
    return [(w.word.strip(), round(w.start, 2), round(w.end, 2)) for s in segments for w in (s.words or [])]


def shots_from_cuts(cuts, dur):
    edges = [0.0] + [c for c in cuts if 0 < c < dur] + [dur]
    return [(i + 1, edges[i], edges[i + 1], edges[i + 1] - edges[i]) for i in range(len(edges) - 1)]


def stats(lengths):
    if not lengths:
        return "no shots"
    return (f"median {statistics.median(lengths):.2f} s, mean {statistics.mean(lengths):.2f} s, "
            f"shortest {min(lengths):.2f} s, longest {max(lengths):.2f} s")


def breakdown(path, out_root, a):
    name = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(out_root, name)
    frames_dir = os.path.join(out, "frames")
    os.makedirs(out, exist_ok=True)
    dur = duration(path)

    cuts = detect_cuts(path, a.cut)
    json.dump(cuts, open(os.path.join(out, "cuts.json"), "w"))
    shots = shots_from_cuts(cuts, dur)
    with open(os.path.join(out, "shots.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shot", "start", "end", "length"])
        for n, s, e, l in shots:
            w.writerow([n, f"{s:.2f}", f"{e:.2f}", f"{l:.2f}"])

    frames = extract_frames(path, frames_dir, a.fps)
    sheets = make_sheets(frames, cuts, a.fps, a.per_sheet, out, frames_dir)

    words = None
    wj = os.path.join(out, "words.json")
    if not a.no_words:
        if os.path.exists(wj):
            words = [tuple(x) for x in json.load(open(wj))]
        else:
            words = transcribe(path, a.model)
            if words is not None:
                json.dump(words, open(wj, "w"))

    # how close each cut is to the start of a word (cuts that land on speech)
    on_word = None
    if words:
        starts = [s for _, s, _ in words]
        on_word = sum(1 for c in cuts if any(abs(c - s) <= 0.25 for s in starts))

    lengths = [l for *_, l in shots]
    with open(os.path.join(out, "breakdown.md"), "w") as f:
        f.write(f"# {name}\n\n")
        f.write(f"- Length: {dur:.1f} s\n")
        f.write(f"- Hard cuts: {len(cuts)} ({len(shots)} shots)\n")
        f.write(f"- Shot length: {stats(lengths)}\n")
        f.write(f"- First cuts: {', '.join(f'{c:.2f}' for c in cuts[:5]) or 'none'}\n")
        if on_word is not None:
            f.write(f"- Cuts within 0.25 s of a word start: {on_word} of {len(cuts)}\n")
        elif not a.no_words:
            f.write("- Words: not transcribed (install faster-whisper for word timestamps)\n")
        f.write(f"- Sheets: {sheets} (sheet_01.jpg ...), {a.fps:g} frames a second\n\n")
        f.write("Look at every sheet, then fill in each row. Write what you see, not what you expect.\n\n")
        f.write("| sec | cut | words | what is on screen | text on screen (when it pops) | motion | sound |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        for sec in range(int(dur) + 1):
            c = ", ".join(f"{x:.2f}" for x in cuts if sec <= x < sec + 1)
            ws = " ".join(wd for wd, s, _ in (words or []) if sec <= s < sec + 1).replace("|", "/")
            f.write(f"| {sec} | {c} | {ws} |  |  |  |  |\n")
    print(f"{name}: {dur:.1f} s, {len(frames)} frames, {sheets} sheets, {len(cuts)} cuts at "
          f"{', '.join(f'{c:.2f}' for c in cuts) or '-'}; shots {stats(lengths)}")
    return name, dur, lengths


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--out", default="breakdown")
    ap.add_argument("--fps", type=float, default=2, help="frames per second on the sheets (default 2)")
    ap.add_argument("--per-sheet", type=int, default=16, help="frames per contact sheet (default 16)")
    ap.add_argument("--cut", type=float, default=0.3, help="scene score for a hard cut, 0-1 (default 0.3; lower finds more)")
    ap.add_argument("--no-words", action="store_true", help="skip transcription")
    ap.add_argument("--model", default="small.en", help="faster-whisper model (default small.en)")
    a = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if run(["which", tool]).returncode != 0 and run([tool, "-version"]).returncode != 0:
            sys.exit(f"{tool} not found. Install ffmpeg first.")
    os.makedirs(a.out, exist_ok=True)
    results = [breakdown(v, a.out, a) for v in a.videos]

    every = [l for _, _, ls in results for l in ls]
    with open(os.path.join(a.out, "summary.md"), "w") as f:
        f.write(f"# Summary: {len(results)} videos\n\n| video | length | shots | median shot | mean shot |\n|---|---|---|---|---|\n")
        for name, dur, ls in results:
            f.write(f"| {name} | {dur:.1f} s | {len(ls)} | {statistics.median(ls):.2f} s | {statistics.mean(ls):.2f} s |\n")
        f.write(f"\nAll shots together: {stats(every)}.\n")
    print(f"summary: {os.path.join(a.out, 'summary.md')}")


if __name__ == "__main__":
    main()
