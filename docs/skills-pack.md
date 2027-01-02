# Skills & Tools Pack — AB Bhandari Cricket Analysis

Updated 2 Jan 2027. Ye list un saare tools/skills ki hai jo channel ke
Shorts banane me use hote hain, taaki koi bhi AI connect hokar wahi
system chala sake. Badi binary files (fonts, effects pack) repo me nahi
hain — download/setup ka tareeka har section me hai.

## Video tools (~/workspace/video-tools/)

- **FFmpeg** — render, cut, audio mix (system par pehle se)
- **tinyASR (word-sync PRIMARY, final 2 Jan 2027)** — Telegram open-source
  speech-to-text (github.com/dkaraush/tinyasr, models HuggingFace
  TelegramMessenger/TinyASR). Hindi pack `hi-mr-ur` (~41 MB), prebuilt WASM
  Node se, script `~/workspace/tinyasr-test/run.js`. Test Voice 3 Hindi:
  har shabd sahi 3.8s me, Whisper small 17.4s galtiyon ke saath.
  Word start+end timing milti hai — graphics sync isi par.
- **faster-whisper (backup)** — tinyASR fail ho tabhi
  (`~/workspace/video-tools/.venv`, `av<14` pin zaroori)
- **HyperFrames / GSAP / Three.js** — animation (`npm install gsap three hyperframes`)
- **Manim, Blender, MoviePy** — khaas animation/3D shots ke liye
  (background hi, player kabhi AI/3D nahi — real photo rule locked hai)

## Video-replicate pack (~/workspace/custom-skills/video-replicate/)

Ayush ke Drive se aaya `replicate-editing.zip` (213 MB, extract 292 MB).
Repo me nahi jayega (bada hai) — sirf reference yahan hai.

- **68 effects** catalogue (42 final, 26 draft): count-up number, punch-in
  zoom, flash cut, whip pan, camera shake, bars compared, face-grid pop-in
- **15 CC0 sound effects**: boom, impact, riser, whoosh, pop, ding, tick…
- **3 CC0 music beds**: upbeat 112 BPM, lofi 84, ambient 70
- Rules: locked Shorts style same; transitions instant-cut lock ke andar;
  pack ke reference clips kabhi upload me nahi, sirf effect ka tareeka +
  CC0 sounds. Pack ka `--cookies-from` option kabhi use nahi karna.

## Font system (~/workspace/fonts/, skill: custom-skills/font_system)

32 free Google Fonts (OFL/Apache, commercial use allowed). Font files repo
me commit nahi hote — download script skill file me hai
(Google Fonts GitHub se curl).

Use map: hook **Anton**, naam **Bebas/Archivo**, stat **Montserrat/Oswald**,
VS/poll **Passion One/Squada One**, Hindi **Teko/Bakbak One**, pill
**Poppins ExtraBold**, thumbnail **Anton/Archivo Black/Luckiest Guy**,
banner Hindi **Rozha One/Yatra One**. Ek scene max 2-3 fonts, dark scrim,
stroke, English ALL CAPS.

## Research / intelligence skills (~/workspace/custom-skills/)

- **muse-xkit** (Jonnyhlkw/muse-xkit) — X/Twitter bina login padhna:
  trends, search. Topic chunne se pehle cricket trending check;
  search index real-time nahi, YouTube check hi final.
- **muse-skill-scout** (HUANG-J-J/muse-skill-scout) — X par praised
  skills ko GitHub par check karke risky flag karta hai; kuch install
  karne se pehle isse check karo.
- **Agent-Reach** (Panniantong/Agent-Reach) — YouTube/Reddit/GitHub
  multi-platform research.
- **muse-active-learning** (shuo4476-ship-it/muse-active-learning) —
  nayi cheez par atke to khud GitHub se seekhne ka tareeka.

## Shorts office — 15 specialist team (Ayush CEO, locked 2 Jan 2027)

Ayush CEO hai, Muse lead, neeche 15 specialist roles. Sach ye hai ki ye
15 alag insaan nahi, ek hi system ke 15 specialist steps hain jo
alag-alag subagent/check se chalte hain — khaaskar QA Inspector banane
wale se alag hoga taaki galti na chhupe. Har role ka kaam, input, output
aur fail condition `TEAM.md` me hai
(`~/workspace/custom-skills/cricket_shorts_production/TEAM.md`).

Pipeline: 1 Trend Scout → 2 Topic Gatekeeper → 3 Fact Checker →
4 Script Writer → 5 Hook Specialist → 7 Photo/Cutout →
6 Graphics Designer (locked style, 3 fonts: Luckiest Guy headline,
Bangers shock/counter, Fredoka Bold naam/stat/poll/pill) →
8 Voice Director → 9 Sync Engineer (tinyASR) → 10 Sound Designer →
11 Editor/Render → 12 QA Inspector (alag check) → 13 Metadata Writer
(winner pattern) → 14 Upload Manager (fresh upload + Studio check) →
15 Analyst (views audit, seekh wapas 1-2 ko).

CEO ke decisions: style lock, topic veto, final verdict. 12 Shorts/day
system ke andar standing approval hai; system ke bahar upload CEO ki
approval bina nahi.

## Production rules kahan hain

- Locked Shorts style + winner-pattern metadata:
  `~/workspace/custom-skills/cricket_shorts_production/SKILL.md`
- 15-specialist team / pipeline:
  `~/workspace/custom-skills/cricket_shorts_production/TEAM.md`
- Channel rules is repo me: `CHANNEL_RULES.md`, `AGENTS.md`
- Telegram link har description/pinned comment me:
  https://t.me/+MVt4AMhLav8xZDk1

## Premium web design — 7 rules (2 Jan 2027)
Skill: `~/workspace/custom-skills/premium_web_design/SKILL.md`
1. Design system lock — 3 colour, 2 font, 1 spacing scale
2. 8-point grid — har gap 8/16/24/32
3. Type scale — sirf 3 text size
4. 60-30-10 colour rule — accent sirf action par
5. Three.js hero — halka 3D, speed ghate to nahi (`~/workspace/video-tools/node_modules/three`)
6. GSAP ScrollTrigger — scroll par section pop-in (`~/workspace/video-tools/node_modules/gsap`)
7. Micro-interactions — har click par turant response, dead button kabhi nahi
Lagta hai: Vineet campaign website, Telegram landing page, har web page.

### AI-look galtiyan — kabhi mat karo (2 Jan 2027)
Poori list + sahi tareeka skill me hai. Short me:
purple/blue gradient hero, sab kuch center, card-in-card, generic emoji icons,
har jagah ek jaisi rounded corners, bina matlab shadow/glow, stock headline,
har section ek jaisa layout, zyada badges/pills, fake numbers/testimonials — sab banned.
Hamari sites (Vineet, Telegram landing) in se bachi hain: solid colour lock,
real photo/logo, asli naam-number, glow sirf main CTA par.

### Colour palettes — 2 quiet + 1 loud (2 Jan 2027)
Poori table + hex codes skill me hai, chart: `~/workspace/your_files/colour-palettes.png`
Rule: 2 shaant rang + 1 tez (loud) rang, 60/30/10. Loud sirf button/number/FREE par.
- Campaign website: Navy + Gold — white #FFFFFF, navy #0B1F3A, gold #C9A227
- Telegram landing: White + Red — white #FFFFFF, navy #0F2440, red #E11D2E (sirf FREE par)
- Thumbnail/poster/highlight: Black + Gold — #0E0E0E, cream #F2EDE4, gold #C9A45C
- Poster/banner premium: Dark Green + Gold — #0F3D33, cream #F4EFE6, brass #C2A878
- Festival poster: Maroon + Cream — #5A1627, #F3E9E4, gold #D9A441
- Cricket Shorts/thumbnail: Royal Blue + Yellow — #0B3D91, white, #FFD400
- Shock thumbnail: Charcoal + Lime — #111214, #F2F4F0, #C6F135
- Ground report: Cream + Terracotta — #FFF7F2, brown #3B2A22, #C2410C
Contrast: gold/yellow/lime par dark text; white text sirf dark par; gold text white par nahi.

### Remotion + Remotion Skills + Auto-Editor (2 Jan 2027)
Skill: `~/workspace/custom-skills/video_tools_stack/SKILL.md` (sections 7-8)
- **Remotion** v4.0.553 (`~/workspace/video-tools/`, `npm install remotion @remotion/cli @remotion/renderer @remotion/bundler react react-dom`) — code se motion graphics/animated scenes, khaaskar long video ke liye. Test render pass 2 Jan 2027 (540x960, 2s MP4). Shorts ki locked style nahi badlegi.
- **Remotion Skills** official (`remotion-dev/skills`, `npx remotion skills add`) — 14 agent skills `~/workspace/video-tools/.agents/skills/` me; Remotion kaam se pehle sambandhit SKILL.md padho. Update: `npx remotion skills update`.
- **Auto-Editor** v31.14.0 (`~/workspace/video-tools/.venv/bin/auto-editor`) — silence/faltu pause auto-cut. Test: 7.0s audio `--margin 0.1s` se 4.2s. Natural pacing lock barkarar; final sync tinyASR timing par, cut ke baad check zaroori.
- **Wan 2.2 / GPU:** Ayush ke PC ke GPU par ComfyUI se chalega, connection Tailscale private network se (PC on + internet zaroori). VRAM: 8GB=5B GGUF 480p slow, 12GB=5B/14B GGUF Q3-Q4, 16GB=14B GGUF Q4-Q5, 24GB=14B FP8 720p. Real photo rule barkarar — AI player/face kabhi nahi, sirf background/mood shots.

### Chaar GitHub video repos audit (2 Jan 2027)
- **OpenMontage** (OpenMontageInc/OpenMontage, AGPL) — agentic full production pipeline; **video-use** (browser-use/video-use) — footage cut/caption/grade, ElevenLabs key maangta hai; **explainer-video** (doorlessai/explainer-video, MIT) — 133 Three.js/Canvas explainer templates; **ffmpeg-skill** (kajisho5/ffmpeg-skill, MIT) — 41 local FFmpeg tools + MCP, no API key.
- Safety: clone par execution-risk check fail, isliye inka code install/run nahi hua; text-only equivalent apne FFmpeg/PIL/Remotion/tinyASR se bana, demos `your_files/demo1-4-*.mp4`. Asli install Ayush ki saaf haan ke baad hi.
- Use: long-video pipeline planning, ground-report footage edit, chart/explainer scenes, probe→edit→verify. Shorts locked style nahi badlegi.
