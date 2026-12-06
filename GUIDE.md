# How my AI learns an edit style

A free guide by Giancarlo Peysack. It comes with a small repository: a breakdown tool that reads reference videos second by second, a prompt that turns the breakdowns into rules, and a style file template.

## The short version

I gave my AI ten videos from one creator. It learned how he edits.

Not by copying the colours and the fonts. It goes through every video second by second, two frames a second, and writes down what happens. Where each cut lands. Which word the text pops in on. How long a shot holds. Then that becomes the rules it edits my footage with.

The method has four steps:

1. **Break it down.** A script pulls two frames a second from each reference video, finds every hard cut, measures every shot, and, if you want, gets the timestamp of every word.
2. **Watch it.** The agent looks at every contact sheet and fills in a table, one row per second.
3. **Write rules.** Patterns that show up in most of the videos become rules, each with a number and a way to check it.
4. **Edit with them.** My footage, my voice, my words. Their format.

The look was the easy part. The timing is what made it feel like his.

The tool I use is Claude Code. The method works with any agent that can read images, read files and run commands.

## 1. Why timing beats the look

If you ask an AI to "edit like this creator", it copies what it can name: the font, the colours, the caption position. You get something that looks similar for one frame and feels wrong the moment it plays.

What makes an edit feel like someone's is mostly timing:

- how long a shot holds before the next one
- whether a cut lands on the start of a phrase or in the middle of a sentence
- the exact word a label pops in on
- how much moves inside a shot (usually much less than you think)
- what the first 2 seconds do

None of that is visible in a screenshot. You only see it when you go through the video in time.

## 2. Two frames a second, every second

Half a second is fine enough to catch every cut and every text pop, and coarse enough that a 60 second video fits on a handful of sheets.

For each reference video the script writes:

- **Contact sheets.** 16 frames per sheet, in time order, each tile labelled with its time. A tile where a cut lands is labelled in red.
- **Cut times.** Every hard cut, found by ffmpeg's scene score, plus a second pass that catches cuts between two colours of the same brightness.
- **Shot lengths.** One row per shot, and the median, mean, shortest and longest.
- **Word times** (optional). If faster-whisper is installed, the start of every spoken word. Then it also counts how many cuts land within a quarter second of a word starting.
- **A table to fill in.** One row per second: the cut, the words said in that second, and empty columns for what is on screen, text, motion and sound.

Then the agent watches every sheet and fills in every row. Not a summary of the video. Every second. The point is to write down what is there, not what you expect.

One reference lies about what is typical. Use several, ideally from the same creator and the same series. I used ten.

## 3. Findings become rules

A breakdown is notes. A rule is something you can check a render against.

So every pattern goes into a style file with three things:

- **The rule**, in one line. For example: "a new shot every _ to _ seconds."
- **Where it came from.** The number and how many videos showed it: "median _ s, in _ of 10 videos". Only call it a pattern if most of the videos show it.
- **How to check it.** Run the same breakdown on my own render and compare. Cuts against `cuts.json`, text pops against `words.json`, the rest by looking.

The template has a section for each kind of timing: cuts on words, shot length, text pop timing, captions, motion and sound. Plus the look and the first 3 seconds.

That last step matters. I run the breakdown tool on my own video too. If my median shot is twice as long as theirs, I can see it in a number instead of a feeling.

Anything the breakdowns don't settle goes under "Open questions" in the style file. Test it on a real video and write the answer back.

## 4. Copy the format, never the art

One rule I never break.

Fair to copy: the format. Pacing, where cuts land, layout, how text appears, structure, the kind of shots.

Never copied:

- their footage
- their drawings, characters or any art they made
- their music and sound
- their exact wording, titles and channel name

My videos use my own footage, my own voice, my own words, my own fonts and my own assets. The rules file says it at the top, so the agent reads it every time.

Also only analyse videos you have the right to look at this closely: copies you saved for study, your own videos, or videos the creator shares for this. The tool reads files on your disk. How they got there is up to you.

## 5. Editing with the rules

Once the style file exists, it's the brief for every edit in that style:

1. Get word timestamps for my voiceover.
2. Place cuts and text against the words, following the timing rules.
3. Render.
4. Run `ref_breakdown.py` on my render and compare the numbers with the references.
5. Look at the first 3 seconds frame by frame and at every cut.

When something feels off, it's almost always a timing rule that is missing or too loose. Fix the rule, not only the video.

## Quick start

1. Install ffmpeg. Optional: `pip install pillow` (time labels on the sheets) and `pip install faster-whisper` (word times).
2. Put 5 to 10 reference videos in a folder, for example `references/`.
3. Run `python3 tools/ref_breakdown.py references/*.mp4 --out breakdown/`
4. Give your agent `templates/breakdown_prompt.md`. It watches the sheets, fills in each `breakdown.md` and writes your `STYLE.md` from `templates/STYLE.md`.
5. Check the timing rules against a few sheets yourself.
6. Edit your own footage with the style file. Run the tool on your render and compare.

## What is in the repository

- `tools/ref_breakdown.py`: contact sheets at 2 frames a second, cut times, shot lengths, optional word times, and a second-by-second table to fill in
- `templates/breakdown_prompt.md`: the prompt that has the agent watch the sheets and write the timing rules
- `templates/STYLE.md`: the style file, with sections for the look and each timing rule, and blank examples

Everything is a starting point. Change it to your own project.

## Limits

- Cut detection finds hard cuts. Dissolves, fast whip pans and cuts between two very similar shots can be missed or doubled. Check `cuts.json` against the sheets, and lower `--cut` if cuts are missing.
- Two frames a second can miss something that is on screen for less than half a second. Use `--fps 4` for very fast edits.
- Word times come from speech recognition. Music, accents and fast speech make them less exact.
- Sound is not analysed. You can only write down what you hear yourself.
- The agent's notes are only as good as its looking. Spot check a few rows.

*Made by Giancarlo Peysack. MIT licensed.*
