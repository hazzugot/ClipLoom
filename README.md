# Cliploom · Mailbox game edition

Turn your own Roblox development recordings into short videos. Pick six moments automatically, add captions and optional narration, then schedule a week of posts in one sitting. The editor runs on your own computer or VM.

**[Download the app ZIP](https://github.com/hazzugot/HaroldLabs/releases/latest/download/Cliploom-Desktop.zip)** · **[Watch the 24-second demo](https://github.com/hazzugot/HaroldLabs/releases/latest/download/Mailbox-Demo.mp4)** · [VM guide](docs/VM.md) · [Buffer setup](docs/BUFFER.md)

<table><tr><td width="26%"><img src="docs/mailbox.png" alt="A letter moving towards the sample mailbox, with a highlighted caption"></td><td><img src="docs/editor.png" alt="The editor with mailbox templates, automatic batch creation and clip timing controls"></td></tr></table>

## Start on your computer

Extract the complete ZIP somewhere permanent and writable. Keep the application folder separate from your recordings. Expect an internet connection for initial setup and several GB of free space. Local editing works offline after setup.

| Computer | First run | Next time |
|---|---|---|
| Windows 10 or 11 x64 | Double-click **Install-Windows.cmd**. It creates two desktop shortcuts and starts the editor. | **Cliploom Start** or **Cliploom Buffer** |
| Linux x86-64 desktop | With Python 3 available, open a terminal in the extracted directory and run `sh Install-Linux.sh`. | Open **Cliploom** or **Cliploom Buffer** from the app menu |
| Just trying it once | Run **Start.cmd** or `sh start.sh` in the app folder. | Use **Buffer.cmd** or `sh Buffer.sh` when ready |

This is a browser-based local app with setup launchers. They use Python 3.13, downloading a checksum-verified uv bootstrapper and managed Python if needed. Packages go in a local virtual environment. No administrator account, Roblox password or permanent web server is required. Keep the terminal open during use. If your browser stays closed, open the complete local address printed there. Stop with Ctrl+C after exports finish.

## Try it before connecting anything

1. Click **Try sample**. Cliploom generates a 48-second mailbox animation in six scenes, finds the active part of each scene and cuts it into a 24-second vertical Short. The [downloadable demo](https://github.com/hazzugot/HaroldLabs/releases/latest/download/Mailbox-Demo.mp4) includes George narration. To add George locally run **Voice.cmd** or `sh start.sh voice-setup`, refresh and tick George before rendering.
2. Open **Review** to play the finished video. The sample uses an original animation to illustrate the edit. Use your own recorded game for real posts.
3. Open the Buffer launcher and press Enter for **offline preview**. Try the sample, select pretend channels by number and inspect a schedule. This mode makes no provider requests.

## Create a three-post campaign

Place finished H.264 MP4 recordings of 24 seconds to two hours in the inbox shown under **Recording**. Start with three 45–90 second captures. Hide chat, player names and notifications. Use footage you have permission to publish.

| Recording name | What to record | Script selected |
|---|---|---|
| `mail-mailbox-first.mp4` | Approach the box and reveal a letter | Ask what should be inside |
| `mail-mailroute-town.mp4` | Show the path and a landmark | Ask viewers to choose the next stop |
| `mail-mailbuild-flag.mp4` | Show a design change in progress | Let players vote on an upgrade |

Press **Refresh → Auto-create batch**. Each new `mail-*.mp4` gets a 1080×1920 Short, suggested social copy and tags, subtitles, generated soundtrack and review files. Other filenames beginning with `mail-` get one of the three scripts chosen from the file hash. The app skips previously processed recordings. For your own script choose a recording and use **Auto Cut** to fill the six start times, then edit the text and render.

Auto Cut compares small frame samples and chooses four seconds of sustained motion in each sixth of the recording. It preserves order. It cannot identify a specific game mechanic, detect personal information or verify the script. **Watch each cut**, correct the wording and crop using **Revise**, and select the right source again. The original audio is discarded, including voice chat. The full-frame option keeps the HUD visible. [Editing, voice and export details](docs/EDITOR.md).

## Schedule once, then close the app

Open **Cliploom Buffer**. Use your own Buffer API key and connected accounts. Choose the reviewed cuts in order, the channels, the first time in UTC and the spacing. For example, three clips spaced 48 hours apart starting Monday at 18:00 UTC will run Monday, Wednesday and Friday at that hour. Confirm the complete plan once. Buffer handles delivery after the app verifies each scheduled item. Check the actual queue before closing. [Follow the step-by-step Buffer guide](docs/BUFFER.md).

| Goal | Guide |
|---|---|
| Instagram Reels, Facebook Page Reels, TikTok and YouTube Shorts | [Buffer setup, disclosures, limits and recovery](docs/BUFFER.md) |
| Separate Windows or Linux VM, including unattended video creation | [Desktop VM and scheduling examples](docs/VM.md) |
| Weekly 16:9 compilation, chapter list, analytics and optional YouTube scheduling | [Weekly editions](docs/YOUTUBE.md) |
| Obby runs, challenges, tips or another game | [Recording examples](docs/GAMEPLAY.md) |
| Installation, recovery and removal | [Troubleshooting](docs/TROUBLESHOOTING.md) |
| Distribution, fonts and model sources | [Sharing and third-party notes](docs/SHARING.md) |

### Boundaries and verification

No publishing credentials are bundled. The editor and background render task cannot schedule posts. The separate Buffer launcher only uploads after confirmation. This is an independent project with no Roblox or Buffer affiliation. The Linux setup, synthetic video export and browser controls were tested. Windows dependencies were checked without running a Windows desktop. Provider tests used local simulations. Account permissions and actual delivery need verification in your own accounts.
