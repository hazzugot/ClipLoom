# Connect your social accounts

Open **Social accounts** inside the channel you want to use. You can repeat these steps for a second project. Skip this guide if you only want to save MP4s.

![Social accounts setup in an example project](social.png)

## 1. Link your profiles in Buffer

[Open Buffer](https://publish.buffer.com/), sign in and check the organisation. Select **+ New → Connect a New Channel**. Choose the network, sign in on that network's own site and review permissions. Check the exact name and handle back in Buffer. Repeat for each account.

| Destination | How to connect |
|---|---|
| TikTok | Sign in to the intended TikTok profile, select TikTok in Buffer and authorise that profile. Check that automatic publishing is available. |
| Instagram Reels | Use a Business or Creator profile. Choose Instagram in Buffer and complete the requested permissions. Confirm the correct professional account. |
| Facebook Reels | Use a Facebook login with full control of the Page. Select Facebook, then choose the Page you manage. Personal profiles are unsupported. |
| YouTube Shorts | Use the Google account that owns the channel. Choose YouTube, select the exact channel and grant access. Check the channel if you manage more than one. |

See [Buffer’s illustrated channel guide](https://support.buffer.com/en-us/articles/connecting-your-channels-to-buffer-HvWLgAJvL9). Only connect destinations covered by your account. Check your plan, permissions and queue space. For reminder-only posts or an approval workflow, use Buffer's composer.

## 2. Authorise this device

1. Open [Buffer API settings](https://publish.buffer.com/settings/api) or follow [Get API Key](https://developers.buffer.com/guides/getting-started.html). Create a key for your organisation. Allow account, organisation, channel and post reads, post creation and asset reads and uploads (`assets:read` and `assets:write` where offered).
2. In Cliploom, paste that key into **Buffer API key** and click **Find my accounts**. Keep passwords, sign-in codes and the key out of messages and project files.
3. Select the organisation. Tick **only** the accounts for the current project. Use **Refresh accounts** if you just added one. Greyed-out accounts may be paused, locked, disconnected or missing scheduling rights.
4. Select **Save accounts**. By default the key lasts for this app session. To remember it, tick **Save this key in my system keyring** before saving. This uses Windows Credential Manager or Linux Secret Service. If unavailable, leave the box unticked.
5. On a later visit, **Unlock saved key** or enter the key again. **Lock this session** clears active access for this channel. **Disconnect** removes its saved connection locally. Revoke an unwanted API key in Buffer. Existing scheduled posts stay in Buffer.

If your account has no suitable API key, download **Video** and **Caption** from the edit, create a post in Buffer, attach the MP4, paste the caption, choose channels and schedule there.

## 3. Review and schedule

For practice, try the built-in sample and choose **Preview a schedule**. Example destinations receive nothing. For a real schedule use your own footage rendered at 720p or 1080p, at most 100 MiB per export.

1. Check each finished video with sound. Click **Schedule video**, or in **Library** tick 1–10 videos in posting order and click **Schedule selected**. Choose one version per story.
2. Tick the intended destinations. Pick a first time more than 15 minutes ahead, preferably an hour or more. Check the displayed time zone. Spacing is elapsed hours between videos. Each video goes to all chosen destinations at the same time. Three videos on two accounts make six posts.
3. Decide the AI disclosure, YouTube audience and TikTok own-brand and sponsorship answers. Use separate batches if answers differ. Instagram uses Reels without separate feed sharing. Choose the appropriate YouTube category. Shorts are scheduled with public visibility. Use the native composer if you need different settings or additional disclosures.
4. **Review posts** lets you tailor each account's caption. Choose **Check final schedule**. Verify the video version, account, time and words for every post. **Cancel** leaves everything local. The **Schedule … public posts** button uploads and schedules the displayed plan. Review again if it expires after ten minutes.
5. Keep Cliploom open until it finishes. Open **Planner → Refresh queue** and compare with [Buffer](https://publish.buffer.com/). Verified receipts show that scheduling succeeded. Check actual delivery later in Buffer. Change or cancel a pending post there.

## If anything stops

A batch may be partly scheduled. Check **Planner**, Buffer's queue and the destination before doing anything else. Cliploom checks times, captions and queue space before uploading. It saves attempts and receipts in `CliploomData/buffer` and blocks repeat attempts for the same video and account on this installation. Keep those records. Resolve unclear results in Buffer and schedule only confirmed missing posts. Another computer cannot see these local safeguards.

[Buffer media uploads](https://developers.buffer.com/guides/hosting-media.html) · [Scheduling reference](https://developers.buffer.com/guides/posts-and-scheduling.html) · [Separate widescreen editions](YOUTUBE.md)
