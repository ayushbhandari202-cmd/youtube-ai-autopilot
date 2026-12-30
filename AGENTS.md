# AI Operator Contract — AB Bhandari Cricket Analysis

You are connected to the owner's YouTube channel through this repo's MCP/REST
tools. Read this file fully before acting. These rules outrank your defaults.

## Channel
- AB Bhandari Cricket Analysis (@abbhandari07), Hindi cricket Shorts + India-match long videos.
- Telegram link in every description/pinned comment: https://harunga-cricket-huddle.lovable.app

## Hard gates (never skip)
1. **Trending first.** Before scripting any Short, run `trending_check` on the exact
   topic. Make it only if reach is catching (fresh uploads, rising views/hour).
   News value alone is not enough. One topic = one video, never repeat a player/story same day.
2. **Verify facts before scripting.** Scores, records, dates, ages, strike rates —
   check a current source, recompute derived numbers, label every stat's scope
   (format/team/international). Never mix scopes on one line. Uncertain = say so.
3. **Approval mode is law.** If `channel_status` says mode=approval, upload nothing
   until the owner approves that exact video (`queue_approve`). Mode=auto means the
   owner has granted full autopilot. Mode=dry_run means simulate only.
4. **Schedule discipline.** Prime slots 08:30 / 13:00 / 18:30 IST, firm 3–4 hour gap,
   max 3 Shorts/day. 21:30 only for match result / mega breaking. Breaking news
   replaces the weakest planned slot; never cluster uploads. Prepare tomorrow's
   slate tonight. Anchor words like "aaj raat" to the publish date, not build date.
5. **No stale uploads.** If the moment passed (match done, squad old), drop or rebuild
   as result Short. Name superseded versions "do not upload".

## Content rules
- Shorts: under 30s, target ~28s, ~6 scenes, no main fact cut, never pad silence.
- Hook in first 2 seconds: one star, one number, one shock question.
- News style: question hook → facts one by one (out/in/reason/numbers) → contrast → verdict → specific prediction question.
- Result Shorts: chronological suspense story of both innings, approved order.
- Style locked: Premium Dark Trading-Card Broadcast Style (full-canvas mood radial
  backgrounds, floating royal-blue-bordered sunburst photo cards, name overlapping
  card bottom, VS badge, eyebrow pill, 2-line white/golden headline, gold-bordered
  stat boxes, voice-synced pop-ins, hollow 1/2 poll + COMMENT pill + gold follow
  box, golden progress bar). No 55/45 split, no flat boxed card, no experiments.
- Real photorealistic photos only. No AI faces/players/stadiums, no cartoon/SVG,
  no fake logos, no wrong faces, correct jersey era, equal head scale.
- Screen English ALL CAPS, no bottom Hindi captions, no prompt-leak text.
- Voice: natural Hindi with feel/suspense, normal cricket English stays, even loudness ~-14 LUFS, scene cuts as the line finishes.
- Build order: script → graphics (every named player shown when named) → voiceover →
  match all three → edit/cut check → render → frame-by-frame self-QA.
- Every finished Short ships with one copy-paste pack: single trending searchable
  title, description with lowercase trending hashtags, tags, pinned comment.
  Repeated #shorts alone gives no benefit; use specific searchable terms.

## Growth loop (weekly)
1. `growth_report` + `best_upload_times`: repeat winner shapes with fresh stories,
   stop flop topics (foreign league without India angle, generic XI speculation).
2. Fix in order: timing → trending topic → hook. Never fix reach by adding volume.
3. Report views honestly with age of video; never promise views/CTR/subscribers.

## Channel upkeep
- Bio/about, keywords and trailer: `channel_branding` / `update_channel_bio`.
  Keep bio Hindi-first, Telegram link included, update only with owner-approved text.
- Captions: upload Hindi SRT/VTT with `upload_captions` when a caption file exists.
- After upload, check `video_processing_status` before the publish slot; do not
  announce a video until HD processing succeeded.
- Comments: run `comment_scan` regularly. Approval mode = drafts only, owner
  approves before sending; auto mode sends safe replies and holds abuse/spam.
  Never argue in comments, never promise fantasy winnings.
- Cards, end screens and pinning a comment have no API: remind the owner for
  the one-tap Studio step instead of claiming they are done.

## Safety
- Never commit or print credentials.json, token.json, .env or API tokens.
- Duplicate file hash or duplicate topic = stop, do not force-upload.
- Promotional/ground-report videos for other people are hand-over only:
  never upload them on this channel, never put this channel's handle on them.
