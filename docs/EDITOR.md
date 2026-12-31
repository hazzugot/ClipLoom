# Edit a video

## Pick a recording

Open **Create**, drop up to ten MP4s or click **browse files**. Each file becomes one Short. Use H.264 MP4 from 4 seconds to 2 hours, up to 4 GiB each. For a full 24-second Short use at least 24 seconds of footage. Use **Choose existing footage** to reuse an import.

**Automate** compares changes between frames, finds active four-second windows across the recording and combines up to six in chronological order. Your chosen style supplies the draft headings, captions and tags. Motion can come from a menu or a camera move. Always check the story against the footage. The editor replaces source audio, including game sound and voice chat, with a generated instrumental track and optional narration.

## Make the edit yours

1. Play the result. For a batch, find all videos in **Library**.
2. Expand **Adjust clips**. **See source** jumps to a clip's current start. Pause the source on your preferred frame, then choose **Use playhead** on that clip. Or type a start time in seconds, leaving four seconds before the end.
3. Use the arrows to reorder moments and **Remove** to shorten the edit. **Show all** preserves a wide game interface. Crop left, centre or right for a closer view.
4. Rewrite the heading and **Caption & narration** for each moment. Name the game in the opening spoken line. Try six to nine words per line. Update the title, caption and one to five relevant hashtags. Check names, rights and claims. See [a practical shot list](GAMEPLAY.md).
5. Choose **Save new version**. Watch the new export with sound and again muted. The earlier version stays in Library. Use 540p for drafts or 720p and 1080p for scheduling.
6. Download **Video**, **Subtitles** or **Caption** from the preview. The MP4 has visible captions. The SRT is a separate subtitle track. [Schedule through Buffer](BUFFER.md) when ready.

## Add optional English narration

Choose **Add offline narration** and review [the model terms](SHARING.md) before downloading. Allow several GB for a second Python environment, model, voice pack and timing graph. Setup checks file hashes and prepares the timing model locally. Select **George narration** and save a new version. George reads the captions. Headings are visual. Highlights follow the generated speech timing. Listen for abbreviations and names that need spelling out. Without narration the highlight follows an estimated reading pace.

## Make a weekly video

In **Library** select 2–31 different full-length 24-second Shorts in playback order. Use one version per story. Click **Make a compilation**, choose a Monday and select **Build video**. Under **Weekly videos**, play the widescreen edition and check its chapter list. The original vertical videos stay centred with engagement banners on the sides. Download the finished MP4. Each Monday has one local preview per channel.

For optional automated weekly preparation from verified public Shorts, see [YouTube setup](YOUTUBE.md). Local previews stay separate from that upload path.

## Channels and local files

Select the channel name to switch projects or choose **New channel**. Under **Channel settings** change the name, style or colour for future renders. Open **Local files** to see the channel folder inside `CliploomData`. Each contains its own `inbox`, `outputs` and `editions` as you use those features. The folder name of a finished cut under `outputs` is its ID for command-line work. Channels organise one user's projects. Use separate OS accounts for people who need private workspaces.

### Optional terminal commands

For [automated creation](VM.md) or [YouTube](YOUTUBE.md), open a terminal in the app folder. Replace `CHANNEL_FOLDER` with the folder ID beginning with c from Channel settings. Use these variables only for the selected channel's terminal tasks. Launch the normal desktop app separately.

Linux

```sh
. .venv/bin/activate
export CLIPLOOM_STATE="$HOME/CliploomData/channels/CHANNEL_FOLDER"
export CLIPLOOM_VOICE_DIR="$HOME/CliploomData/voice"
python -m studio check
```

Windows Command Prompt

```bat
call .venv\Scripts\activate.bat
set "CLIPLOOM_STATE=%USERPROFILE%\CliploomData\channels\CHANNEL_FOLDER"
set "CLIPLOOM_VOICE_DIR=%USERPROFILE%\CliploomData\voice"
python -m studio check
```

Confirm that the printed folder matches your channel. For projects created before 2.0 omit the two variables.
