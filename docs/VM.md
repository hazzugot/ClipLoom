# Desktop or separate virtual machine

Use the desktop if you want to create a batch and schedule it once. A VM helps if you want a separate workspace or a regular local rendering task. The same ZIP runs inside either guest. The guest can stay private. Cliploom has no inbound network requirement beyond its loopback editor.

## Example 1 · Linux desktop guest on Windows or Linux

1. Use a VM manager you already trust, such as Hyper-V on a compatible Windows host or KVM with virt-manager on Linux. Create an x86-64 desktop guest from the Linux distribution's official installation image. A starting allocation is 4 virtual CPUs, 8 GB RAM and 50 GB of disk plus space for recordings. CPU rendering works without a dedicated GPU. Use a normal non-administrator account.
2. In the guest desktop, use a supported glibc Linux distribution with Python 3, a terminal, a browser with H.264 playback and a normal internet connection for initial downloads. Open the release page in the guest or transfer just the clean ZIP. Extract it to a permanent folder such as `~/Apps/Cliploom`. No port forwarding, public domain or reverse proxy is needed.
3. From that folder run `sh install-linux.sh`, then launch Cliploom from the guest menu. Alternatively run `sh start.sh` for one session. View the editor in the guest's browser. The generated address is only valid there. Use the VM console, even if the host and guest are on different networks.
4. Choose **Start**, create a channel and click **Try a sample video** in Create. Transfer your own MP4s to the guest and drag them into Create. A read-only shared transfer folder is sufficient. Copy from there onto the guest's own disk. Do not share account profiles or key directories.
5. Open **Social accounts** in the guest and follow [the scheduling guide](BUFFER.md). Do not also schedule those same cuts from the host.

### Optional daily automatic creation

First create a channel. Open **Channel settings → Local files**. Replace CHANNEL_FOLDER throughout with the actual folder name starting with c. Use `~/CliploomData/channels/CHANNEL_FOLDER/inbox` for finished MP4s of at least 24 seconds. Create the inbox if necessary. Copy each recording under a temporary name and rename it to a campaign filename after copying, for example `mail-mailroute-harbour.mp4`. Only lowercase names beginning with `mail-` and ending in `.mp4` are processed. Unchanged files are skipped by hash. Each recording produces one Short. The task uses the bundled scripts, ignoring any unsaved web form. Confirm the correct app directory with `pwd` first.

Run once in the app directory to verify your setup.

```sh
CLIPLOOM_STATE="$HOME/CliploomData/channels/CHANNEL_FOLDER" CLIPLOOM_VOICE_DIR="$HOME/CliploomData/voice" sh start.sh batch
```

For automatic runs with systemd, create `~/.config/systemd/user/` if necessary. Save the two files below. Replace the example path if needed. Keep automatic and interactive renders at separate times. If the voice has been installed and tested, append `--voice` to the batch command.

**cliploom-create.service**

```ini
[Unit]
Description=Create local mailbox game Shorts

[Service]
Type=oneshot
WorkingDirectory=%h/Apps/Cliploom
Environment=CLIPLOOM_STATE=%h/CliploomData/channels/CHANNEL_FOLDER
Environment=CLIPLOOM_VOICE_DIR=%h/CliploomData/voice
ExecStart=%h/Apps/Cliploom/.venv/bin/python -m studio batch
UMask=0077
```

**cliploom-create.timer**

```ini
[Unit]
Description=Prepare daily game clips

[Timer]
OnCalendar=*-*-* 08:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

```sh
systemctl --user daemon-reload
systemctl --user enable --now cliploom-create.timer
systemctl --user list-timers cliploom-create.timer
journalctl --user -u cliploom-create.service -n 30
```

This example uses the guest's local time and the signed-in user's systemd session. Leave the guest running and the user session available at the intended time. Stop future runs with `systemctl --user disable --now cliploom-create.timer`.

## Example 2 · Windows desktop or Windows guest

Use a licensed Windows 11 x64 guest that meets the OS requirements. Start with the resources above and allow more disk for Windows and recordings. In the guest, extract the ZIP to a normal folder such as `C:\Apps\Cliploom` that your account can write to. Double-click **Install-Windows.cmd**. Choose Start, create a channel and try the sample in Create. Open Social accounts to connect Buffer. Keep the extracted folder in place.

For daily automatic creation, follow the mail- naming and duration requirements above. Use the inbox at `%USERPROFILE%\CliploomData\channels\CHANNEL_FOLDER\inbox`. Create a file named `CreateClips.cmd` alongside Start.cmd with the following content. Substitute the folder ID from Channel settings. Run it once to confirm the clips appear in Library.

```bat
@echo off
setlocal
cd /d "%~dp0"
set "CLIPLOOM_STATE=%USERPROFILE%\CliploomData\channels\CHANNEL_FOLDER"
set "CLIPLOOM_VOICE_DIR=%USERPROFILE%\CliploomData\voice"
".venv\Scripts\python.exe" -m studio batch
```

In Windows Task Scheduler create a basic daily task. Use the same user, normal privileges and a signed-in session. Choose **Start a program**.

| Field | Example |
|---|---|
| Program | `C:\Apps\Cliploom\CreateClips.cmd` |
| Arguments | Leave blank. For narration add `--voice` to the last line of the file after voice setup. |
| Start in | `C:\Apps\Cliploom` |
| Trigger | Daily at 08:00 guest local time |
| Concurrent runs | Do not start a new instance |

Check Last Run Result and **Library**. Disable the task to pause. No account key belongs in the task. These instructions also work on a Windows desktop without a VM.

## What runs on its own

The scheduled creation job never connects to a social account. It selects footage, renders, creates text and saves review files. Open Library, revise the results and use **Schedule selected** to schedule a reviewed batch. Once you verify the remote schedule, Buffer handles delivery independently. Keep the VM on only for local work such as upcoming renders, analytics reads or weekly builds. Never restore a stale VM snapshot and assume its local receipts show the current queue. Check Buffer first.
