## Edit a Short by hand

1. Record your own gameplay. Start with an ordinary upright H.264 MP4, 24–60 fps, at least 25 seconds long. Use a clean capture with chat, notifications and names hidden. Check permissions for the game, other players and any assets. The editor discards all input audio, including microphone, game music and voice chat. It adds a generated instrumental track and optional narration.
2. Put the MP4 in **CliploomData/inbox** under your home folder. On Windows paste `%USERPROFILE%\CliploomData\inbox` into Explorer. On Linux use `~/CliploomData/inbox`. The editor shows the exact path.
3. In **Edit**, pick a sample script. Give the story a short ID like `tower-run-01`. Start with a lowercase letter. Use lowercase letters, digits, hyphens or underscores up to 34 characters. Keep the same ID for revisions of that story.
4. Click **Refresh** in Recording. Select the MP4 and pause at a good moment. Click **Use playhead** on the matching row. Each row takes the next four seconds. **Seek** jumps back to the chosen start. The six moments can come from different points in the same recording.
5. Choose **Fit full HUD** to preserve the whole picture. Use **Fill vertical** to crop tightly around the action, then choose a left, centre or right focus. The source player shows the original. Check the final crop in Review.
6. Replace every example with something true about your run. Keep headings short, with about 6–9 spoken words per caption. Name the game or obstacle in the opening caption. Use a specific title, one question and 1–5 relevant tags. The templates are writing prompts.
7. Choose **540p draft** and **Render Short**. Wait for Finished. In **Review**, play the cut and check each frame for private information. Choose **Revise**, reselect the recording and render at 1080p for release. Changes on the editing form are temporary until rendered.
8. Find `film.mp4`, `captions.srt`, `copy.txt`, `cover.jpg`, `review.jpg`, the saved project and the technical receipt under `CliploomData/outputs/PROJECT-r1/`. Only share the files you intend to publish. The MP4 already has visible captions. The SRT provides a separate subtitle track if you need one.

[See the practical shot list and timing guide](GAMEPLAY.md) for a worked example. For scheduled publishing, open the [Buffer guide](BUFFER.md).

## Add the optional George voice

On Windows close the editor and run **Voice.cmd** after first setup. On Linux use `.venv/bin/python -m studio voice-setup`. Leave space for a second Python environment, the original model, a timing graph and the voice pack. The installer downloads the [Kokoro ONNX v1.0 files](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0), verifies SHA-256 and creates a locally modified graph exposing word timing. Model files stay in the data folder. Review [third-party notes](SHARING.md) for your use.

Restart the editor, enable **George narration**, then render a fresh revision. George reads captions, expanding common numbers and units. Headings remain visual. Highlights follow model-derived word timing. Listen through names, abbreviations and every transition. Without George the highlight moves at an estimated reading pace. Voice generation runs locally after setup.

## Make a weekly video

For a private test, open **Review**, check at least two different stories in playback order, choose a Monday and click **Build preview**. Look in `CliploomData/editions/preview-play-YYYY-MM-DD/` for `weekly.mp4` and `details.json`. Each chapter lasts 24 seconds. The original vertical film stays centred. The side panels display the chapter title, Subscribe and a question.

For automatic preparation of the previous Monday–Sunday, analytics and optional owner-confirmed YouTube scheduling, follow [YouTube setup](YOUTUBE.md). A preview cannot enter this upload path. No background task runs at installation.

## Customise and test

Change the display name in [play.json](../assets/brands/play.json) before rendering. Try 12 characters or fewer. The monogram, colours and weekly title come from the brand settings. Restart the desk to pick up changes. For a second channel, use an entirely separate data folder via `CLIPLOOM_STATE` before starting. Keep data outside the source directory.

For terminal commands, open Command Prompt in the project and run `.venv\Scripts\activate.bat` on Windows. On Linux run `. .venv/bin/activate`. Then run

```sh
python -m studio check
python -m unittest discover -s tests
python -m studio --help
```

For an extra colour-pattern test, run `python -m studio demo` once in a fresh workspace. It generates colour patterns, two 540p test Shorts and a private weekly preview. Use `demo --voice` for a first test with George installed. Demo projects are excluded from tracking. An example manual export is `python -m studio render examples/tip.json mygame.mp4` with that file already in the inbox.
