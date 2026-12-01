# Design

The look of the Session Pulse dashboard, kept here so people and coding agents follow the same rules.

- `session-pulse/`: the design system. `DESIGN.md` holds the rules, `tokens.css` the colors, type and spacing as CSS variables, and `manifest.json` lets [Open Design](https://github.com/nexu-io/open-design) import the folder.
- `screens/`: the reference screens for 0.3.0, generated in Open Design from that system and `demo-data.json`. They are static mock-ups: the dashboard in `src/sessionpulse/static/` is built from them, not served from here. Unlike the dashboard they load Inter and JetBrains Mono from Google Fonts.
- `demo-data.json`: made-up data (Maya's projects) for designs, screenshots and the video. Never use real transcripts or names.
- `prompts.md`: the prompts that produced the screens.
