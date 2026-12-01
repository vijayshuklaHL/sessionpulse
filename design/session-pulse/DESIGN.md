# Session Pulse Design System

Session Pulse is a local dashboard for AI coding agents (Claude Code). It shows what agents are doing, what they left unfinished, and what is waiting on the developer. It runs on 127.0.0.1; nothing is sent anywhere. It should feel like professional developer infrastructure, not a generic SaaS template.

## 1. Visual Theme & Atmosphere

- Dark by default: near-black navy ground, flat navy panels, one violet accent, cyan for anything live.
- Status-first and evidence-led: every automatically extracted item can show the words in the session it came from.
- Calm density: a developer scans this between tasks. Compact rows, generous section gaps, no decoration.
- Show actionable information first. The overview opens with "Needs you" (decisions, approvals, blockers, old waits, tasks to review), then live agents, then handoffs. Totals and charts come later.

## 2. Color

Dark theme (default):

| Token | Hex | Use |
|---|---|---|
| `--bg` | #080B14 | Page background |
| `--surface` | #101626 | Sidebar, panels |
| `--surface-warm` | #171F32 | Cards and rows inside panels |
| `--border` | #25314A | Panel borders, dividers |
| `--border-soft` | #1C2539 | Row separators |
| `--fg` | #F4F6FC | Main text |
| `--fg-2` | #C4CBDA | Secondary text |
| `--muted` | #8995AD | Labels, metadata (passes 4.5:1 on `--surface`) |
| `--accent` | #8B7CFF | Primary buttons, current nav item icon, chart series 1 |
| `--live` / `--meta` | #40D9FF | Working agents, live activity |
| `--success` | #35D399 | Healthy, done, ACTUAL data |
| `--warn` | #FFB547 | Waiting for approval, needs you, ESTIMATE |
| `--danger` | #FF667A | Failed, errors, decisions that block work |

Status colors always mean the same thing: cyan = working, amber = waiting on the developer, green = finished or healthy, red = failed, muted grey = idle or ended. Pair color with a word or dot label; never color alone.

Light theme (secondary, same roles): bg #F6F7FB, surface #FFFFFF, surface-warm #F0F2F8, border #D9DEEA, fg #10131C, fg-2 #3A4254, muted #5B6478, accent #5B4BE0, live #0A8DB3, success #1A7F57, warn #A86200, danger #C5304A.

## 3. Typography

- Inter for UI; JetBrains Mono for session ids, commands, timestamps in feeds, model names, file paths.
- Page title 28-32px/600; section title 16-18px/600; card heading 14-16px/500-600; body 13-14px; metadata 11-12px.
- Small uppercase labels (11px, letter-spacing .06-.08em) only for stat-card labels and panel eyebrows, never for sentences or item titles.
- Numbers use tabular figures.

## 4. Spacing & Grid

- 4px base: 4, 8, 12, 16, 24, 32.
- Desktop canvas 1440 wide: 232px sidebar + content with 28-32px padding; 12-column content grid; 20px gap between panels.
- Controls 36-40px tall; touch targets at least 44px on phone.
- Radius: 6px tags, 10-12px controls and cards, 16px panels.

## 5. Layout & Composition

- Five sections in a left sidebar: Overview, Sessions, Tasks, Analytics, Settings. Badges on nav items carry counts (Needs you count in amber on Overview, live count in cyan on Sessions).
- Sidebar foot: agent list with status dots and versions, and a "Live · every 5 s · version" line.
- Page header: title, a green "Live" pill, a mono clock, then search / range / actions on the right.
- Overview order: stat row (Live agents, Needs you, Open tasks, Continuity rate) → Needs you (wide) beside Live agents → Pick up where you left off (handoffs) beside Activity.
- Session detail: breadcrumb, title = the session's goal, agent chip + status + runtime + model, primary "Copy resume command", the resume command in a mono block, then Handoff (wide) beside Files changed, Tasks from this session, Timeline, Usage.
- Tasks: Kanban columns Detected (review), To do, In progress, Blocked, Completed.
- Phone: no sidebar; a bottom tab bar (Overview, Sessions, Tasks, More); only Needs you and Live agents on the first screen.
- At narrow widths panels stack; wide tables scroll inside their panel; nothing scrolls the page sideways.

## 6. Components

- **Stat card:** small uppercase label, 30px colored number, one-line sub text, a thin sparkline in the same color. Badge ACTUAL (green) or ESTIMATE (amber) where data could be confused.
- **Needs-you row:** kind tag (Approve, Decide, Blocked, Waiting Nd, Review), title, "project · agent · when", the quoted words from the session in a quiet inset, one primary action button and "Open session".
- **Live agent card:** project name, status with dot, one line of what it is doing, runtime · tokens · subagents.
- **Agent health bar:** one 6px segmented bar (working, approval, idle, ended, failed) with a legend.
- **Handoff line:** a FACT tag (green, quoted from the transcript, links to the turn) or SUMMARY tag (violet, written by the model) before every line. Sections: Objective, Done, Decisions, Blocked on, Commands and findings, Next.
- **Task card:** kind tag, priority (P1-P3), title, project chip, source session link in mono, a green check "quoted" when the evidence was found word for word. Detected cards have Accept and Not useful. Blocked cards show "Blocked by: …".
- **Timeline / activity row:** mono time, colored dot by event type, text. Subagent events indented.
- **Heatmap:** one square per day, 5 violet steps, Less/More legend.
- Buttons: primary violet fill with dark text; secondary outlined on surface. Icons are 16px stroke icons; no emoji.

## 7. Motion & Interaction

- Data refreshes every few seconds without moving the layout; new rows fade in (120-200ms), nothing slides.
- A working dot may pulse gently; nothing else animates by default. Respect reduced motion.
- Every action is a real control: Copy resume, Accept, Not useful, Merge, Mark unblocked. Dismissing asks why inline (Not useful / Wrong project / Already done), never in a modal.
- Keyboard: "/" focuses search; visible focus ring in violet.

## 8. Voice & Brand

- Plain, short, specific: "Choose the rate limit: 100 or 300 per minute", "Blocked on the NAT gateway quota", "Pick the limit, then turn the flag on in staging".
- Say what the developer can do next. No hype, no exclamation marks.
- Usage is tokens and time. Money appears only as an estimate, labelled ESTIMATE, with "your subscription is not billed per token".
- Product name: Session Pulse. Tagline when one is needed: "Observe. Understand. Coordinate."

## 9. Anti-patterns

(The optional **Jarvis** theme is the one exception: a HUD look with cyan glow, corner brackets, rotating rings and a scan line. The default themes follow the rules below.)


- No headline cost figure, no vanity totals (all-time sessions, total events) in the top row.
- No gradient washes, glowing borders, glassmorphism, left-border accent cards or decorative charts.
- No features shown as working that are not built; planned items carry a "Planned" tag.
- No real names, client names, paths or transcripts in designs: use the demo data (Maya's projects).
- Don't hide where an item came from; don't present model summaries as facts.
- Don't let a long list (history, tasks) push "Needs you" below the fold.
