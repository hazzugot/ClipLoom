# Cliploom 2.0

Make a Short from a recording, adjust the edit and schedule it across your social accounts. Cliploom runs on your own PC or inside a desktop VM. You can try the entire editing workflow without signing in.

**[Download the app ZIP](https://github.com/hazzugot/HaroldLabs/releases/latest/download/Cliploom-Desktop.zip)** · [Watch the mailbox example](https://github.com/hazzugot/HaroldLabs/releases/latest/download/Mailbox-Demo.mp4) · [All releases and checksums](https://github.com/hazzugot/HaroldLabs/releases)

## Install once

Extract the **whole ZIP** to a permanent folder you can write to. Open the **Cliploom** folder containing this README. Allow internet access for the first setup. Cliploom installs its dependencies into a private environment next to the application.

| Device | First time | Next time |
|---|---|---|
| Windows 11 x64 | Double-click **Install-Windows.cmd**. Wait for your browser to open. | Desktop shortcut **Cliploom** |
| Linux x86-64 with glibc and Python 3 | Open a terminal in this folder and run `sh install-linux.sh`. | Applications menu → **Cliploom** |
| Virtual machine | Open the guest desktop and follow the matching row above. | [Linux and Windows VM examples](docs/VM.md) |

For a one-off session use **Start.cmd** on Windows or `sh start.sh` on Linux. Keep the terminal open. The app uses Python 3.13 and can download a managed copy if needed. Keep the extracted folder in place. The app opens in your normal browser at a private address on this computer. Use **Quit** in the app when finished.

## From Start to a finished post

1. Click **Start**. Name a channel after your project, choose a style and pick a highlight colour. A channel is a workspace for one project and its social accounts. You can make more later.
2. **Set up social accounts** takes you through Buffer. You can **Skip for now** to explore first.
3. Drag an MP4 into **Create**, add an optional topic and click **Automate**. Or choose **Try a sample video**. Cliploom picks active moments and makes an editable, private vertical video.
4. Watch the result. Adjust the cuts, framing, words, title or sound. **Save new version** makes another preview and keeps the original. Download the video, subtitles and caption at any time.
5. Choose **Schedule video** or select several in **Library**. Choose accounts and dates, edit each post separately and review the final plan. **Only the final public scheduling button sends videos to Buffer.** Without connected accounts, practise with a preview.
6. In **Planner**, check the queue and receipts. After Buffer confirms the schedule, you can turn the PC off. Manage changes or cancellations in Buffer.

![Create screen with an example channel and a recording ready for Automate](docs/editor.png)

### Try a mailbox game

Record a delivery, a surprise reward and the upgrade it unlocks. Hide chat and player names. Choose **Mailbox · Reveal**, enter “What arrives after delivery 10?” and click **Automate**. Check that the reveal lands on the right line. Move the playhead and change the caption if needed. For a week of posts, try **Mailbox · Route** and **Mailbox · Upgrades** on two other recordings. Select the three final videos in order and choose 24 hours between posts.

## Learn more

- [Connect TikTok, Instagram Reels, Facebook Page Reels and YouTube Shorts](docs/BUFFER.md) using your own Buffer account. Availability depends on permissions and plan limits.
- [Edit clips, add optional offline George narration and make weekly compilations](docs/EDITOR.md) · [Example shot list](docs/GAMEPLAY.md)
- [Set up a desktop VM or a scheduled local creation task](docs/VM.md) · [Optional YouTube tracking and weekly automation](docs/YOUTUBE.md)
- [Troubleshooting and upgrades](docs/TROUBLESHOOTING.md) · [Sharing and third-party terms](docs/SHARING.md)

Recordings, results and account selections live in **CliploomData** in your home folder. Share only the clean download. Each person connects their own accounts. Cliploom installs no background publishing task.
