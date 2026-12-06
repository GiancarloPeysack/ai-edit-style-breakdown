# Prompt: from breakdowns to timing rules

Give this to your agent after `tools/ref_breakdown.py` has run on your reference videos. Change the paths in angle brackets.

---

I want to learn how one creator edits, so I can edit my own footage the same way. The breakdowns are in `<breakdown/>`, one folder per reference video, and `<breakdown/summary.md>` has the shot lengths for all of them together.

Work in this order.

1. **Watch every sheet.** For each video, open every `sheet_NN.jpg` in order. Each tile is half a second, labelled with its time. Red labels mark a hard cut. Don't skip sheets and don't guess what is between them.

2. **Fill in `breakdown.md`, one row per second.** For each second write:
   - what is on screen (the shot, who or what is in it, how close)
   - text on screen, and on which word it appears (use the words column)
   - motion inside the shot (zoom, pan, pieces moving) or "none"
   - sound you can infer (a pop, a whoosh, a music change), or leave it empty if you can't tell
   Write what you see, not what you expect. If a cut in `cuts.json` looks wrong on the sheet, say so in the row.

3. **Find the patterns across all videos.** Only call something a pattern if it shows up in most of the videos. For each one, count it: "in 8 of 10", "median 2.4 s". One video lies about what is typical.

   Look at least at:
   - where cuts land against the words (start of a phrase, mid sentence, on a pause)
   - shot length: median, range, and how the first 3 seconds differ from the rest
   - when text pops in relative to the word it shows, and how long it stays
   - caption chunk size, position and timing
   - how much moves inside a shot (usually less than you think)
   - transitions, and what happens on the sound at a cut
   - the first 2 to 3 seconds

4. **Write the rules into `<STYLE.md>`** using `templates/STYLE.md`. Each timing rule gets:
   - the rule in one line
   - the number it came from and how many videos showed it
   - how to check a render against it (with `cuts.json`, `words.json`, or by looking)

5. **Copy the format, never the art.** The rules describe how they edit: timing, layout, pacing, structure. They never include their footage, drawings, characters, music, channel name or exact wording. My videos use my own footage, my own words and my own assets.

6. **List what you are not sure about** under "Open questions" instead of guessing.

When you are done, show me the timing rules first, then the look. I will check them against a few sheets myself before we edit anything with them.
