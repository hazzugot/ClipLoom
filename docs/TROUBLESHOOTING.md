# Troubleshooting

| Symptom | What to try |
|---|---|
| Python unavailable | Use 64-bit Python 3.13 with venv and pip. In Windows try `py -3.13 --version`. If the launcher is missing, install it or use the manual instructions below. |
| Package installation stops | Check internet, available disk and Python version. Install into a new extracted folder on a local disk. Keep certificate verification enabled. |
| Desk closes or browser is blank | Start from a terminal, keep it open and use the complete address it prints. The local address changes at every launch. |
| Empty recording list | Put a real MP4 directly in the displayed inbox, then click Refresh. No subfolders or shortcuts. |
| Scrubbing or rendering fails | Re-export the source as constant-frame-rate, upright H.264 MP4 using your recorder. Start below two hours and leave four seconds after each selected point. |
| Heading, tag or caption rejected | Use shorter wording, at most two caption lines, 1–5 distinct ASCII tags beginning with letters and no inline hashtags in the description. |
| George is unavailable | Finish the separate model setup and refresh the desk. If verification fails, stop and check the release. Shorten captions and spell out unusual words. Basic export works with the voice unchecked. |
| Render stopped or cut already exists | Leave completed cuts untouched. Increase revision and try again. Inspect any partial directory separately before archiving it. |
| Weekly is empty | Verify public dates in UTC, correct IDs and matching channel. For a manual draft select two different stories in Review. |
| Week already exists | Keep the completed copy. For an incomplete or outdated build with **no upload attempt**, stop the editor and timer, archive the entire affected week outside editions, then rebuild and review. Never clear an uncertain upload marker to force a retry. |
| Wrong tracked video | Stop the timer. Inspect the matching file under published and move just the wrong mapping outside that folder. Register the correct local cut and provider ID again. Review affected weeks and check Studio for any scheduled copy. |

## Manual first run

From the extracted folder using Python 3.13, create a local environment with `python -m venv .venv`. Activate it in Command Prompt using `.venv\Scripts\activate.bat` or on Linux with `. .venv/bin/activate`. Run

```sh
python -m pip install -r requirements.txt
python -m studio check
python -m studio desk
```

## Storage and removal

Use a private local filesystem supporting hard links, such as NTFS or ext4. The default data folder is CliploomData in your home directory. It contains inbox recordings, outputs, editions, optional voice files, public video mappings and view snapshots. Keep it private. Stop the editor and any optional timer before moving data. Keep originals, project JSON, final outputs and upload receipts together when migrating your own workspace.

To uninstall, stop the local editor and disable your optional timer. Revoke any OAuth grant and API key you no longer need using your own Google account and project. Remove the extracted application folder after confirming it contains no work. Keep CliploomData until you have checked every original, output and pending schedule. Deleting local data cannot withdraw an uploaded video.

## Version 1.1 installer and batch notes

The new installers use a private project environment and may download managed Python via uv. If your device blocks downloads or managed runtimes, install Python 3.13 from a trusted source using the manual steps above. Keep the extracted folder after creating shortcuts. Move a broken installation aside before extracting a fresh copy. Recreate shortcuts if the location changes. To remove this release, also delete its two desktop shortcuts or user app entries and disable the optional local creation task. Keep any managed Python runtime used by other apps.

If automatic creation stops, check the status message and the first unprocessed file. Confirm the whole video was copied. Archive the incomplete output directory outside outputs before trying a corrected file. A completed project remains available after refreshing. Batch labels use a short file hash for repeat detection. Renaming the same recording does not generate another cut. A new revision can be created from Review.

Do not run an automatic batch and an interactive batch at the same time. For a sample do-over, keep the original sample in place and use Review → Revise. The sample video is for demonstration only.
