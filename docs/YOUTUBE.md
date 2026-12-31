# YouTube and weekly automation

Everything here is optional. You can use the editor and upload reviewed files manually in [YouTube Studio](https://studio.youtube.com/). Use a single publisher for a given channel. The [Social accounts panel](BUFFER.md) can schedule Shorts separately. Use this guide for performance readings and the longer weekly edition.

## 1. Prepare a public read key

In your own [Google Cloud project](https://console.cloud.google.com/), enable **YouTube Data API v3**. Under APIs & Services → Credentials create an API key and restrict it to that API. Check your own quota and applicable terms. Keep the key outside the project. The [public read API](https://developers.google.com/youtube/v3/docs/videos/list) only needs the registered public video IDs. A read key cannot authorise uploads.

Open a terminal in the project and activate the environment as shown in [the editor guide](EDITOR.md). Select the correct channel folder as described there. Use full 24-second cuts only. Replace obby-r2 and tip-r2 with your actual output folder names. Publish the individual Shorts manually or via Buffer first. For each public Short, link the exact local cut name to its video ID and your channel ID. Use the eleven-character video ID from the Short URL and the UC-prefixed channel ID from [advanced account settings](https://www.youtube.com/account_advanced). Replace all capital placeholders.

```text
python -m studio track obby-r2 VIDEO_ID_ONE CHANNEL_ID
python -m studio track tip-r2 VIDEO_ID_TWO CHANNEL_ID
python -m studio sync
python -m studio weekly
```

The terminal asks privately for your read key when needed. Cliploom reads registered public videos in groups of up to 50. It checks the channel, public visibility, approximate 24-second duration and local file integrity. **You must match each local file to the correct uploaded video.** The API does not establish a binary match or guarantee classification as a Short. Missing or non-public videos are excluded. A channel or duration mismatch stops the build.

**sync** records today's snapshot of lifetime views. Reopen Performance to see your latest snapshot. An unavailable count stays unavailable. Changing the selection changes the total. **weekly** also takes a snapshot and prepares the previous complete Monday–Sunday in UTC. The date comes from YouTube's publication timestamp. You can specify a completed Monday with `python -m studio weekly --week YYYY-MM-DD`. A build needs 2–31 distinct stories. Confirm the expected list before scheduling. One completed build per week prevents unintended replacements.

## 2. Automate preparation if desired

For a 2.0 channel, the scheduled task needs the same CLIPLOOM_STATE as the interactive command. Replace CHANNEL_FOLDER with the ID under Channel settings → Local files. The routine command is `python -m studio weekly`. It can prepare the private file and refresh analytics. It cannot upload. Run daily around 09:00 local time for daily readings and the previous week's compilation. A manual run works without a scheduler.

For unattended reads the task needs the restricted key in the process environment as `CLIPLOOM_YOUTUBE_KEY`. A missing key stops non-interactive runs. Use a trusted local credential manager that supplies the key to the process, or run interactively. Keep secrets out of task arguments, repository files, shell history and logs. See [Google's API key practices](https://cloud.google.com/docs/authentication/api-keys-use).

- **Windows** · In Task Scheduler create a daily task running only while you are logged on. Set the program to the full path of `.venv\Scripts\python.exe`, arguments to `-m studio weekly` and Start in to the extracted project directory. Set it to skip overlapping runs. Use the same Windows account with access to the environment variable. Check Last Run Result and the editions directory. Disable the task to stop.
- **Linux with systemd and Secret Service** · If you use secret-tool, first run `secret-tool store --label="Cliploom YouTube reads" app cliploom purpose public-read` and enter the restricted read key at the prompt. Keep the keyring locked when away. Create the following two files under `~/.config/systemd/user/` after replacing the example folder with your full path. The example assumes a path without spaces.

**cliploom-read.service**

```ini
[Unit]
Description=Prepare private Cliploom weekly and view counts

[Service]
Type=oneshot
WorkingDirectory=/absolute/path/to/Cliploom
Environment=CLIPLOOM_STATE=%h/CliploomData/channels/CHANNEL_FOLDER
ExecStart=/bin/sh -ec 'CLIPLOOM_YOUTUBE_KEY="$(secret-tool lookup app cliploom purpose public-read)" && export CLIPLOOM_YOUTUBE_KEY && exec .venv/bin/python -m studio weekly'
UMask=0077
```

**cliploom-read.timer**

```ini
[Unit]
Description=Daily Cliploom check

[Timer]
OnCalendar=*-*-* 09:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

```sh
systemctl --user daemon-reload
systemctl --user start cliploom-read.service
systemctl --user status cliploom-read.service
systemctl --user enable --now cliploom-read.timer
```

Check for a successful exit before enabling the timer. A locked or unavailable keyring can block a run. Stop future runs with `systemctl --user disable --now cliploom-read.timer`. These examples are optional manual configuration. No task is installed by Cliploom.

## 3. Upload a reviewed weekly edition

For a manual upload, take the MP4 and chapter description from `CliploomData/channels/CHANNEL_FOLDER/editions/week-play-YYYY-MM-DD/`. For the optional command below, use the project you control. Configure the Google OAuth audience and test user if applicable. Create a [Desktop app OAuth client](https://developers.google.com/identity/protocols/oauth2/native-app). Keep the downloaded JSON in a private directory outside the source. Sign in as the manager of the exact channel. The command requests YouTube read and upload access using browser sign-in and stores no refresh token.

Review **weekly.mp4** and **details.json**. Decide the audience and synthetic content disclosure yourself. Replace every placeholder below, including each YES_OR_NO with lowercase yes or no. Use a future UTC time at least 30 minutes away. The first date is the Monday covered by the edition.

```text
python -m studio schedule YYYY-MM-DD CHANNEL_ID YYYY-MM-DDTHH:MM:SSZ "PATH_TO_DESKTOP_CLIENT_JSON" --kids YES_OR_NO --synthetic YES_OR_NO
```

**This is a real upload command.** It prints the file hash, metadata, channel and requested time. To stop, press Enter without typing the confirmation. After confirmation, sign in and select the channel. The program checks the signed-in account and current public source list, then makes one upload attempt with private visibility and a future publication request. A separate attempt file blocks automatic retries. Check the returned video ID, visibility, time and disclosures in YouTube Studio. The provider handles a confirmed schedule even if your computer goes offline. For restrictions on API uploads and scheduling, see [videos.insert](https://developers.google.com/youtube/v3/docs/videos/insert) and [publishAt](https://developers.google.com/youtube/v3/docs/videos#status.publishAt). Some projects may be limited to private uploads.

If the request times out or the time is missing, leave attempt.json in place. Check Studio and resolve the existing upload there before considering any other upload. To cancel a confirmed schedule use YouTube Studio. Turning off a local timer has no effect on a provider schedule.
