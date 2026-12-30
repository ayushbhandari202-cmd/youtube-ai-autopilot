# Google Cloud + OAuth (one time, ~10 minutes)

1. https://console.cloud.google.com → create a project, e.g. `youtube-autopilot`.
2. APIs & Services → Library → enable **YouTube Data API v3** and **YouTube Analytics API**.
3. APIs & Services → OAuth consent screen → External → app name
   `YouTube AI Autopilot`, your email. Add yourself as a **test user**
   (the channel owner Google account).
   - Note: while the consent screen is in *Testing*, refresh tokens expire
     after 7 days. Publish the app (In production) for a permanent token;
     for a personal single-channel tool this is the normal route.
4. APIs & Services → Credentials → Create credentials → OAuth client ID →
   Application type **Desktop app** → download JSON → save as `credentials.json`
   in the repo root. Never commit it.
5. Run `yt-autopilot auth`, sign in with the **channel owner** account,
   allow YouTube + Analytics access. This creates `token.json` (chmod 600).
6. Verify: `yt-autopilot doctor` should show your channel name/subscribers.

Scopes requested: `youtube` (upload/update/comments/playlists) and
`yt-analytics.readonly` (views/watch-time/subscriber reports).
