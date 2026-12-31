# Schedule your clips through Buffer

The easiest workflow is a single session. Cliploom makes videos locally. You review the videos, then give Buffer a schedule. Once confirmed by Buffer, the computer can be off at the scheduled times.

## Connect your own channels

1. In [Buffer](https://publish.buffer.com/) connect the game’s channels you manage. Check each exact page or handle. This launcher supports eligible Instagram Reels, Facebook Page Reels, TikTok videos and YouTube Shorts. It filters out locked, paused, disconnected, personal Instagram and non-Page Facebook channels. Accounts that require mobile reminders or another person's approval should use Buffer's own composer.
2. Open [Buffer's getting started guide](https://developers.buffer.com/guides/getting-started.html) and use **Get API Key**. Create a personal key for your own organisation with account, organisation, channel and post reading, post creation, and media permissions. Include **assets:write** for direct uploads and **assets:read** for inspection where offered. Follow the scopes offered to your account. Keep the key in a password manager. Do not put it into the project, chat or a scheduled task.
3. Check your connected channel allowance, queue space and key access. You may have fewer than four channels available. Only select accounts your plan already supports. No upgrade is automatic. If your account has no suitable API access, upload the MP4 and copy the caption from copy.txt in Buffer's own composer.

## Practise offline

Make the sample in the editor. Run **Buffer.cmd** on Windows or **sh Buffer.sh** on Linux. Press Enter instead of typing CONNECT. Select the sample number, then try `1 3` for two simulated destinations. Enter a time such as `2030-01-21T18:00Z` and answer the disclosure prompts. This only prints the plan. The sample is for practice.

## Schedule real posts

1. Watch every finished cut in **Review**. Select only final cuts made from your own material, 720p or 1080p, at most 100 MiB each. Check names, claims, game rights, audience, pronunciation and formatting. Use **Revise** to change a caption. Use a separate batch if disclosures or audiences differ.
2. Open the Buffer launcher. Type **CONNECT**. Select the cuts in posting order. For example, `3 1 2` means item 3 first, then item 1, then item 2. Use one revision per story, up to ten cuts.
3. Enter your key at the hidden terminal prompt. Cliploom keeps it in process memory only. Choose the organisation by number, then the destinations by number separated by spaces. The same selected accounts receive each video.
4. Set the first UTC timestamp, including the final Z. Allow at least 30 minutes. Enter the spacing in hours between videos. All destinations for the same video use its scheduled time. Times are absolute UTC, including across daylight-saving changes.
5. Decide the AI disclosure, YouTube audience and TikTok own-brand or sponsored flags honestly. Promoting your own game and a paid third-party partnership are separate questions. If a needed setting is unavailable, use the native composer. YouTube uses the Gaming category and public visibility. Instagram uses a Reel without separately sharing to feed. The API request also marks creation as AI-assisted.
6. Read the plan, including every channel name, time, caption, video ID and setting. Three films on two channels means six posts. Only type the displayed **SCHEDULE** phrase when the full plan is correct. Pressing Enter alone cancels before upload. The launcher rechecks channel availability, queued times and caption collisions, then uploads once per film and schedules each destination separately.
7. Check for a confirmed receipt per destination and compare [Buffer's queue](https://publish.buffer.com/) to the plan. A receipt confirms scheduling. Check delivery later in Buffer. Use Buffer itself to change or cancel pending posts.

## Recovery and limits

The app stores attempt records and returned IDs under `CliploomData/buffer`. A failed or interrupted batch can be partially scheduled. Inspect the queue, the individual channels and the local records first. Never erase an attempt to force a retry. Reconcile uncertain items in Buffer. Submit only missing items after checking, using Buffer's composer for uncertain cases. An identical film and channel pair cannot be resubmitted from the same workspace. Keep one publishing workspace. Another device will not share this local protection.

If a scheduled time, caption, account or media receipt differs, the app stops. A full queue, unsupported account, API limit or incomplete media response also stops progress. There is no automatic retry or rollback. Use [Buffer's media guide](https://developers.buffer.com/guides/hosting-media.html), [post scheduling guide](https://developers.buffer.com/guides/posts-and-scheduling.html) and [video post example](https://developers.buffer.com/examples/create-video-post.html) to check current requirements. For the separate weekly widescreen edition see [YouTube](YOUTUBE.md).
