# Session Pulse launch video

A 25-second narrated product promo (16:9, 1080p). Made-up data throughout (the demo world from
`tools/showcase/make_demo.py`). The film was built by the Claude Code agent inside
[Open Design](https://github.com/nexu-io/open-design) from `BRIEF.md`, starting from its **Product Promo**
template, then rendered and narrated here.

| File | What it is |
|---|---|
| `BRIEF.md` | The brief given to Open Design: beat map, copy, palette, sound and delivery rules. |
| `od/` | The composition Open Design produced: `session-pulse-launch-promo.html` (one canvas, a GSAP master timeline in `window.__timelines`) with its fonts (SIL OFL, licences alongside), GSAP, the product shots it uses and its original soundtrack. |
| `render.mjs` | Renders the composition to MP4 frame by frame: each frame is a seek of the master timeline, captured by headless Chrome and encoded by ffmpeg, with the soundtrack muxed in. |
| `narrate.py` | Speaks the narration with ElevenLabs (voice Alice), places each line at its scene, ducks the music under it and writes the narrated MP4. |
| `narration/` | The seven spoken lines (MP3), so the mix can be rebuilt without calling ElevenLabs again. |
| `capture-assets.mjs` | Captures the product shots (`assets/`, not committed) from the demo dashboard at 2×. |

The MP4s are not committed (`*.mp4` is ignored); the README's copy is a GitHub upload.

## Rebuild

```sh
# 1. headless Chrome for rendering
google-chrome --headless=new --disable-gpu --hide-scrollbars --user-data-dir=/tmp/rc \
  --remote-debugging-port=9350 about:blank &

# 2. the film (about 80 s for 25 s at 30 fps)
node --experimental-websocket render.mjs od/session-pulse-launch-promo.html session-pulse-launch.mp4 30 9350

# 3. the narration and the final mix (ELEVENLABS_API_KEY only needed for lines not yet in narration/)
python3 narrate.py            # or: python3 narrate.py <voice id>
```

To change a line, edit `LINES` in `narrate.py` and delete its MP3 in `narration/`. Each line has a slot
(start and end, in seconds) that matches the beat map; a line longer than its slot is sped up by at most 12%,
and the script reports any line that still overruns.

## Changing the film

Open the project in Open Design (Video project, **Product Promo** template, **Session Pulse** design system,
**Claude Code** agent), upload `assets/` (from `capture-assets.mjs`), and paste `BRIEF.md` below the line, or
ask for changes in its chat. Download the project into `od/`, then render and narrate again.
Open Design's own address is `http://127.0.0.1:7456`; on `localhost` it serves only previews.
