# Troubleshooting

| Symptom | What to try |
|---|---|
| No installer visible | Extract the whole ZIP. Open the inner folder containing README.md. Use lowercase `sh install-linux.sh` on Linux or **Install-Windows.cmd** on Windows. Check the [latest release](https://github.com/hazzugot/HaroldLabs/releases/latest). |
| Setup stopped | Use a local, writable folder, check free space and confirm internet access. Leave certificate verification on. If managed Python is blocked, use 64-bit Python 3.13 and the manual steps below. |
| Browser did not open | Use **Start.cmd** or `sh start.sh`. For diagnostics, activate the environment and run `python -m studio desk --no-browser` with the main app closed. Open the complete printed URL on the same machine. Keep that address private. Stop this diagnostic session with Ctrl+C. |
| Wrong project | Select the channel name above Create and choose your project. For a previous install look for **Open previous projects** or **Previous projects**. |
| Cannot import or scrub | Export an upright, constant-frame-rate H.264 MP4 from your recorder. Use 4 seconds to 2 hours, up to 4 GiB. Leave four seconds after each chosen start. Test playback in a browser with H.264 support. |
| A line, title or tag fails | Shorten the wording. Keep each caption to two lines and use 1–5 distinct tags with simple letters and numbers, starting with a letter. Keep hashtags out of the main description. |
| George unavailable | Complete **Add offline narration** in Create. Reopen the edit and select George. Stop on verification errors. Check space and download access. You can render with voice off. |
| Only schedule preview appears | Use your own 720p or 1080p cut and unlock the saved connection. Confirm accounts under **Social accounts**. Samples and 540p drafts only support practice. |
| Missing accounts or keyring error | Check the Buffer organisation, permissions and automatic publishing status. Click **Refresh accounts**. Use a session key with the save box clear if your system keyring is unavailable. |
| Upload interrupted | Open Planner and check Buffer directly. Some posts may already be queued. Preserve receipts and attempt files. Follow [recovery steps](BUFFER.md). |
| Weekly compilation unavailable | Pick 2–31 different full 24-second stories. Choose a Monday with no existing preview. For automated selection check public dates in UTC and channel IDs. |

## Manual first run

From the extracted folder using Python 3.13, create a local environment with `python -m venv .venv`. Activate it in Windows Command Prompt using `.venv\Scripts\activate.bat` or on Linux with `. .venv/bin/activate`. Run

```sh
python -m pip install -r requirements.txt
python -m studio check
python -m studio desk
```

## Upgrade or remove

**Quit** stops the local app and clears sessions. Closing a browser tab alone can leave it running. Before upgrading, finish any export and stop any creation task. Extract the new release into a fresh folder, then rerun the installer. Keep your older installation until you verify your projects. Use a private filesystem supporting hard links such as NTFS or ext4.

The default data folder is **CliploomData** in your home directory. It contains channel folders, local recordings, output versions, editions and optional voice files. Scheduling receipts cover this installation. Keep the whole folder private. Under **Channel settings → Local files** you can see where the current channel lives.

To uninstall, disconnect each saved account, quit, remove any optional scheduled tasks and revoke unwanted API keys and OAuth permissions at the providers. Remove the Cliploom shortcut and extracted application folder after checking for work. Keep CliploomData until you have checked all originals, exports and schedules. Removing the application does not cancel provider schedules.
