# Setup — Hindi mein, step by step

## Ye code karta kya hai?
Ek baar connect karne ke baad **koi bhi AI** (Muse, ChatGPT, Cursor, VS Code,
ya apna agent) tumhara YouTube channel chala sakta hai — views/analytics check,
trending topic check, kab upload karna hai decide, video queue, schedule,
upload, title/description fix, comment reply. AI ko bas MCP ya REST se
connect karna hai; channel ke saare rules `AGENTS.md` mein likhe hain, har AI
wahi follow karega.

## Ek sach baat pehle
"Koi bhi AI automatically connect ho jaye" ka matlab ye hai: **ek baar** tumhe
Google se permission deni hogi (OAuth sign-in) taaki code tumhare channel par
upload kar sake. Uske baad dobara login nahi — jo AI connect hoga, channel
ready milega. Bina is ek permission ke koi code legally upload nahi kar sakta.

## Steps
1. **GitHub repo private rakho.** Isme channel strategy hai. Secrets
   (`credentials.json`, `token.json`, `.env`) git mein jaate hi nahi — `.gitignore` rokta hai.
2. Computer/server par: `pip install -e .` phir `cp .env.example .env`.
3. `.env` mein mode chuno:
   - `approval` (default, safe): AI sab ready karega, upload tumhari approval ke baad.
   - `auto`: poora autopilot, AI khud upload/schedule karega.
   - `dry_run`: sirf test, kuch upload nahi hoga.
4. Google Cloud setup: `docs/GOOGLE_CLOUD_OAUTH.md` follow karo, `credentials.json` rakho.
5. `yt-autopilot auth` — channel wale Google account se sign-in, ek baar.
6. `yt-autopilot doctor` — sab green hai to ready.
7. AI connect karo: `docs/CONNECT_ANY_AI.md` ke configs copy-paste karo.
8. Scheduler chalao taaki time par upload ho: `yt-autopilot daemon`
   (ya Docker: `docker compose up -d`).

## Roz ka flow
AI subah `growth_report` + `trending_check` se slate banayega, videos
`queue_add` karega, `plan_schedule` slots dega (08:30/13:00/18:30, 3 ghante gap),
approval mode mein tum approve karoge, daemon time se pehle upload karke
YouTube par schedule kar dega — video exact slot par public hoga.

## Dhyaan do
- Token/API key kisi ko mat do; jiske paas hai wo channel chala sakta hai.
- Pinned comment API se pin nahi hota — code comment post kar dega, pin ek tap Studio mein.
- Views ki guarantee koi code nahi de sakta; ye system timing, trending aur
  discipline sahi rakhta hai, wahi reach ka asli lever hai.
