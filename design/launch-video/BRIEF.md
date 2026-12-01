# Session Pulse: 25-second launch promo (brief for Open Design)

Paste everything below the line into a new **Video** project in Open Design, with the
**Session Pulse** design system, the **Claude Code** agent, and the **Product Promo** template.
Upload every file in `assets/` to the project first.

---

Make a 25-second product launch promo for **Session Pulse**, adapted from the Product Promo
template: same build (one canvas composition, a GSAP master timeline as the only clock, every
visible value a pure function of time, `window.__timelines` kept so frames can be seeked and
captured), same energy (cards that pop on the beat, a whip transition, a stamped payoff, a
wordmark close), but my product, my palette and my copy. 1920×1080, 16:9, 60 fps timeline.

## What Session Pulse is (for the copy, do not add claims)
- A local dashboard for Claude Code: it shows every session at a glance and never lets you lose
  track of what a session left for you to do.
- It finds the loose ends in finished sessions (decisions, blockers, things you are waiting on)
  and puts them on one list, linked back to the session, with a one-click resume command.
- Brief: ask about your own work ("write my standup"); Claude writes a morning brief and a week in
  review, and checks your weekly goals.
- Brain: a live graph of how Claude works, projects, tools and MCP servers.
- Runs on your machine (127.0.0.1), no dependencies, open source (MIT). Install: `pipx install sessionpulse`.
- Never say it is "AI-powered", "free forever", "for teams" or anything not listed here.

## Art direction
- Dark: background `#080B14`, panels `#101626`, cards `#171F32`, border `#25314A`,
  text `#F4F6FC`, secondary `#C4CBDA`, muted `#8995AD`.
- Accents with fixed meanings: violet `#8B7CFF` (primary, brand), cyan `#40D9FF` (live, working),
  green `#35D399` (done), amber `#FFB547` (waiting on you), red `#FF667A` (blocked).
  The logo's pulse line is orange `#F0A24A`.
- Fonts (bundled, OFL): Inter Regular / SemiBold for headlines and UI, JetBrains Mono for terminal
  lines, labels and the HUD, Instrument Serif Italic for one accent word per headline.
- No mascot. The **character is the logo**: a terminal chevron `>` whose cursor turns into a pulse
  line (`assets/session-pulse-working-static.svg`, animated version alongside). It blinks like a
  cursor, beats on the music, and draws itself at the close.
- Product shots are real screenshots in `assets/` (made-up demo data). Use them as rounded cards
  (16 px radius, 1 px border `#25314A`, soft shadow) that pop, tilt slightly and settle; zoom into
  them for detail. Do not redraw or alter what they show.
- HUD: chapter label top left in JetBrains Mono (`01 HOOK` …), `SESSION PULSE` and a timecode top
  right; hidden on the end card. No gradient washes, no glow except the logo pulse.

## Beat map (25 s)
1. **0–3 s HOOK.** Black terminal. Three Claude Code sessions finish one after another, each line
   ending in a green `✓ done` (mono). Then the headline types in: "Your agents *finished*." beat,
   "But what did they leave behind?" The `?` becomes the blinking cursor of the logo.
2. **3–6.5 s LEFTOVERS.** Loose ends burst out of the terminal as small tag cards, scattered and
   tilted, popping on each beat: amber `Waiting on · cloud quota increase`, red
   `Blocked · payments team approval`, violet `Decide · 100 or 300 requests/min?`,
   `Checklist · remove the retry wrapper`. They jitter a little: clutter.
3. **6.5–10.5 s CATCH.** Whip to the dashboard. The logo's pulse sweeps across and the scattered
   tags fly into a neat stack that becomes the **Needs you** panel (`panel-needs-you.png`), with
   `card-next-up.png` landing on top. Headline left: "Session Pulse *catches* / every loose end."
4. **10.5–15 s PICK UP.** Push into a handoff card (`card-handoff.png`). A cursor clicks
   **Copy resume**; the button flashes "Copied"; a terminal slides up and types
   `claude --resume 72a7ce1c…` and the session reopens (a cyan `● working` dot). Stamp: "Picked up."
   Headline: "Pick up *exactly* where you left off."
5. **15–19.5 s BRIEF.** The Brief page (`screen-brief-today.png`, then `card-morning-brief.png`):
   the "Top 3 for today" list counts in 1, 2, 3; beside it the goals panel (`panel-goals.png`)
   ticks a second goal and its bar fills from 1 of 3 to 2 of 3. Headline: "Your *morning* brief, / written from your own work."
6. **19.5–22 s BRAIN.** `panel-brain-graph.png` fades in on black; a path lights up node to node
   (Claude → project → tool → file) in violet. Headline: "See how Claude *works*."
7. **22–25 s END.** The logo draws itself large in the centre (chevron, then the orange pulse),
   the wordmark **Session Pulse** sets beside it, then the tagline "Observe. Understand. Coordinate."
   Under it a mono pill `pipx install sessionpulse`, and a footer in muted text:
   `Local · Private · Open source (MIT)   github.com/vijayshuklaHL/sessionpulse`. Hold 1 s.

## Sound
Original background music fitted to exactly 25 s, with a deliberate ending on the logo: a calm,
modern electronic pulse (around 100 BPM), a soft kick under the beats where cards pop, one riser
into the whip at 6.5 s, and a clean hit on the "Picked up." stamp. No voice, no lyrics, no
simulated speech. If you cannot make a suitable track, make the film silent (`od-motion-audio`
`silent`) and say so; do not reuse the template's demo soundtrack.

## Delivery
- Keep the composition deterministic and seekable: the master GSAP timeline drives everything,
  backward seeks reproduce identical frames, fonts are awaited before playback, playback controls
  are a transparent overlay that never takes stage space. I will capture it to MP4 frame by frame.
- Keep any audio in `<audio id="soundtrack" data-start="0" data-volume="…">` inside the
  composition root, with `src` and `data-duration` matching the edited file.
- Avoid large canvas gradients and per-pixel noise (they make every captured frame slow).
- Check the timing at 0, 3, 6.5, 10.5, 15, 19.5, 22 and 24.9 s and show me those frames.
