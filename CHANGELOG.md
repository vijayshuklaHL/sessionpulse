# Changelog

## Unreleased

## 0.4.0 (2026-12-01)

Ask about your work, see how Claude works, and arrange the dashboard your way.

**Brief**

- **Brief:** a new page to ask about your work: what got done, what's blocked, where your time went, a standup, a weekly review, what to do first. Each question is one `claude -p` call (`brief_model`, Sonnet by default) with all tools off, given summaries only: the sessions in the range the question asks about (project, times, first and last prompt, tool counts, follow-up summary), your to-dos and hours per day; never transcripts, and secrets are masked. Answers cite sessions and tasks as links (unknown ids are dropped), can suggest to-dos to add or mark done as buttons, can be copied, and are kept in `chats.json`. The page greets you by name with today at a glance (time with Claude, sessions, tasks done, what needs you); answers read like a briefing, with section headings, cited sessions and tasks as chips with icons and suggestions in their own strip; the composer stays in view; starter cards when the chat is empty. Off until `brief_chat = true`. The command bar can send anything you type as a question. New: `POST /api/ask`, `GET /api/chats`.
- **Morning brief and week in review:** the Brief page has Today, Week and Chat tabs. Claude writes a morning brief (what got done since your last working day, what is open and blocked, the top three for today) the first time you open the page each day, and a week in review (what shipped, where the time went, how your goals went, what carries over) from Friday on; Rewrite does it again. Both cite sessions, tasks and goals, can suggest to-dos and goals as buttons, and are kept in `digests.json`. `brief_auto = false` writes them only when you ask.
- **Weekly goals:** set a few goals for the week on the Brief page (optionally tied to a project, which shows the sessions and hours on it since Monday), tick them off, carry last week's unfinished ones over with one click, or ask Claude to suggest some. Claude sees them, so answers and the week review judge progress against them. Kept in `goals.json`; `POST /api/goals`.
- Brief calls are counted on their own (`brief-usage.json`, shown on the Brief page), no longer in the follow-up totals. A suggestion you used stays done after a reload, and one whose to-do or goal is already on your list shows as added.

**Brain**

- **Brain:** a graph of how Claude works in the style of Obsidian's graph view: Claude, your projects, the tools and MCP servers they used (one node each, wired to every project that used it) and what those tools touched lately (files, commands, MCP calls, subagent types, skills). The layout is worked out before it is shown and then holds still; new nodes find a place without moving the others. One colour for nodes and links, the accent for Claude, running sessions and what you point at. Bigger nodes have more links; labels fade in as you zoom; hovering highlights a node and its neighbours; drag nodes, scroll to zoom, drag to pan, double-click to fit. A new tool call lights its path (Claude, project, tool, file) for a moment. A **Thoughts** feed lists the latest calls; pick all sessions or one. The reader keeps each session's last 40 tool calls (sent for sessions active in the last day) with a short hint only: a command's first word, a file's name, a site's domain, a subagent type or skill.

**Dashboard**

- **Move and resize panels:** on every page (Overview, Brain, Brief, Analytics, Settings and each session's page), drag a panel by its header to move it and drag its bottom-right corner to make it wider or narrower (whole columns of a 12-column grid); with the keyboard, the handle on top moves it with the arrow keys and resizes it with Shift+arrows. Panels are packed like masonry: each goes where the page is lowest, then grows down and sideways into any space left beside or under it, so there are no holes and the columns end level. Lists (Activity, Thoughts, Starts & exits, the Brief chat) show more rows when their panel grows. Each page's layout is kept in this browser; Settings and the command bar can reset it. Below 1000 px wide everything is one column.
- **Collapsible menu:** the button beside the logo (or `[`) folds the sidebar to a 68 px strip of icons, with counts on the icons, labels as tooltips and the status dots kept; the pages use the room. Remembered in this browser; without a choice it starts folded below 1200 px wide. Phones keep the bottom tab bar.
- **Command bar** (`Ctrl+K` or `/`): jump to any page, session or task; mark Needs you items done, accept all new follow-ups, copy a resume command, switch theme. On the Overview, `J`/`K` move through Needs you, `D` marks done, `O` opens.
- **Pick up where you left off** is a row of cards: the project with its initial, how long ago the session ended, the goal, counts of what is done, open and blocked, the next step, and Copy resume.
- Overview: the first item in Needs you is a large **Next up** card; new rows ease in; sparklines are filled; a working session's card shows a moving pulse.
- Tighter spacing everywhere (page padding, gaps between panels, panel padding). On the Tasks page both lists grow with the page instead of scrolling inside small boxes, and **Completed** stays in view while you scroll the to-do list. A panel that widens into free space is measured again at its new width, so it leaves no blank block.
- **Jarvis theme:** a holographic HUD look (grid, corner brackets, rotating rings, scan line, glowing numbers); the Theme button now cycles dark, light and Jarvis.

**Fixed**

- A running session could vanish from the dashboard ("0 working · 0 idle"): a just-started or resumed session whose `sessions/*.json` has no `status` yet was skipped, a file caught mid-write was dropped, and the start events from the hooks were only used when no file was readable at all. Now the status defaults to idle, the read is retried, and start events fill in any session without a readable file.

**Launch video**

- **Launch video:** a 25-second narrated promo made with Open Design from made-up data, with its brief, composition, renderer and narration script in `design/launch-video/`.

## 0.3.0 (2026-12-01)

Session continuity, and a new dashboard to see it.

**Dashboard**

- A new layout, built from the design in `design/`: a sidebar with Overview, Sessions, Tasks, Analytics and Settings, each at its own address (`#/sessions`, `#/session/<id>`, `#/tasks/board`, …; the old `#board` link still works). Dark by default, light from the Theme button; a bottom tab bar on phones. Checked at nine screen sizes from 360 to 1920 px wide.
- **Needs you** opens the Overview: open decisions, things you're waiting on for more than 3 days, blockers named in the latest session summary of each project, and new follow-ups to review, newest first, as compact rows with their quote and a Done, Open or Review button, filtered by type with chips (Review, Decide, Blocked, Waiting). Beside it the live sessions with today's working / idle / ended bar, then **Pick up where you left off** (summaries of sessions that ended, with Copy resume) and an **Activity** feed.
- **A page for every session:** its summary as a handoff, the resume command, the tasks it left or closed, token use and details. Session rows open it; search also matches the session's goal.
- **Analytics:** a 26-week activity heatmap and a last-30-days panel (peak day, total, longest streak) above the existing charts.

**Follow-ups**

- **New follow-ups wait for review.** They arrive with `status: "detected"`: the board's **By status** view has a **Detected** column with **Accept all**, and every such card and list row has **Accept** and **Not useful** (which steers later reads); moving or ticking it accepts it too. Items already on your list count as accepted. `followups_review = false` turns review off; `sessionpulse todo accept <id>` accepts from the terminal, and `todo list` and exports mark them "to review".
- **Incremental reading:** after the first read, only the turns added since are sent, with a short summary of the session so far, so a growing session no longer costs a full re-read and a session that only grew by tool output costs nothing. `followups --again` still reads from the start.
- A long session is read in windows from the start (at most four: the first and the newest three) instead of only its start and end, so items left open in the middle are no longer lost.
- Each read writes a summary of the session (goal, done, open, blocked on, next step) to `briefs.json` (format in `docs/todos-json.md`).

**Other**

- `/api/data` carries the Session Pulse version and the session summaries.
- Fixed: `sessionpulse --version` said 0.2.0 in 0.2.1.
- Fixed: follow-ups failed with "Claude Code cannot be launched inside another Claude Code session" when the tray or server had been started from a terminal inside Claude Code.

## 0.2.1 (2026-11-05)

- Fixed live session detection for Claude Code 2.1.x and later.

## 0.2.0 (2026-10-30)

Follow-ups you can trust. Measured with `tools/eval_followups.py` on 14 made-up cases, 3 runs each with haiku (`eval/0.2.0.json`), against 0.1.3 on the 12 cases it had (`eval/0.1.3.json`):

| | 0.1.3 | 0.2.0 |
|---|---|---|
| Open items found | 100% | 100% |
| Finished or listed items wrongly added | 3.9% | 0% |
| Duplicates per session | 0.23 | 0.06, all shown as "maybe the same" |
| Earlier items closed when done | 3/3 | 15/15, none wrongly |
| Items with a checked quote | none | all |
| Input tokens per session | 3,230 | 3,540 (+10%) |

- Follow-ups: a session that fails to be read is retried after 1 hour, then after 6 hours, then only once its transcript grows, instead of on every round (each try used the model). A usage limit, outage or sign-out stops the round without marking any session as failing, and the dashboard shows why.
- `sessionpulse followups status`: what follow-ups used (calls, tokens, and the cost the API would charge) today, this week and this month, and which sessions failed and why. `doctor` and the dashboard show the weekly use and the number of failing sessions.
- Follow-ups check the model's answer more strictly: malformed items are dropped, and it can only close to-dos it was actually shown.
- Follow-ups show **why** they are there: each new item keeps a short quote from the session, checked word for word against the transcript (a quote that isn't there is dropped, never shown), with the turn it came from. The board's **Why?** button shows the quote, the session and **Show in transcript** (the turns around it, from the new token-protected `/api/excerpt`). Items a session closed show the quote that closed them and a **Reopen** button; a reopened item is never closed again by that same session. Older items show their session and date only.
- Follow-ups remove things that look like secrets (GitHub and API tokens, AWS keys, JWTs, private keys, `password=…`) from item text, details and quotes before storing them.
- Follow-ups notice the same work listed in another project: the new item is still added, with a **Maybe the same as …** note on the board and the to-do list. **Merge** archives it as a copy of the other one; **Not the same** keeps both and never flags that pair again.
- Projects you merged a copy between count as related: follow-ups in either one see the other's open items, so they don't add them again and can close them when a session finishes the work.
- `sessionpulse dedupe --across [--apply]`: finds open to-dos that look alike in different projects, asks Claude about those pairs only, and with `--apply` archives the copies and links their projects.
- Dismissing a follow-up asks why, in place: **Not useful**, **Wrong project**, **Already done** (marks it done instead) or **Just remove**. Recent "not useful" items in a project are shown to the model as examples of what not to add there.
- Follow-ups no longer list a step that waits on another open item ("decide on the fonts once legal replies") as a separate to-do; it goes in that item's detail.
- `sessionpulse followups status` shows, per kind, how many follow-ups were added, are open, done, parked, or dismissed as not useful.
- `sessionpulse todo export [--format md|csv|json] [-p PROJECT] [--status open|all]` and an **Export** menu on the board (it downloads the file; nothing is sent anywhere). Markdown is grouped by project with each item's quote and resume command; CSV cells are guarded against spreadsheet formulas. The file formats are described in docs/todos-json.md.
- `sessionpulse serve` explains a busy port in one line instead of a traceback.
- `tools/eval_followups.py` and made-up test cases measure follow-up quality; see CONTRIBUTING.md.

## 0.1.3 (2026-10-29)

- Board: **On hold** and **Archived** columns. Parked items are neither open nor done; `todo list` and the open counts leave them out, and follow-ups never send archived items to Claude. Finishing a held item un-parks it.
- Follow-ups no longer pile up reworded copies of the same to-do. Claude now sees the project's newest 150 open items (it used to get the oldest 40, so busy projects got their recent items added again), and a new item is skipped when it shares most of its words with an open, recently done or dismissed one in the same project.
- `sessionpulse dedupe [-p PROJECT] [--apply]`: asks Claude which open to-dos in each project are the same work reworded and lists them; `--apply` archives the copies, keeping the newest (or the one in progress), each marked `duplicate_of` the one kept.
- `sessionpulse daemon`: the dashboard server and follow-ups without a panel icon, writing `status.json` (open/working sessions, today's totals, open to-dos; no token, mode 0600) every 5 seconds for panel widgets such as the coming GNOME extension. `install --daemon` starts it at login; `doctor` reports whether status.json is fresh. Format: docs/status-json.md.
- GNOME Shell extension (45 to 48) in `gnome-extension/`: a top-bar indicator and menu that read status.json. No network and no subprocesses. Build it with `gnome-extension/pack.sh`.

## 0.1.2 (2026-10-14)

- The dashboard now works through an SSH tunnel on any local port (e.g. `-L 18765:127.0.0.1:8765`); before, anything but the same port got "wrong host". It still only answers to 127.0.0.1/localhost, and writes now need an Origin equal to the address the request went to, so other local pages can't post to it.

## 0.1.1 (2026-10-14)

- Servers without a desktop: `sessionpulse open` now prints an SSH tunnel command and the dashboard link instead of silently doing nothing, `serve` prints the same, and `doctor` explains that the panel icon and autostart don't apply. README: "On a server" setup with a systemd user service.

## 0.1.0 (2026-10-14)

- Artwork from the illustration kit: README hero, illustrated sign-in page, new panel icons (prompt + pulse line in the state colour), dashboard mark that follows the live state, favicon, and a quiet empty state.
- Board tab: kanban of all to-dos by category or by status, with drag and drop, project filter and search; "Open to-do board" in the panel menu.
- Follow-ups: open items picked out of quiet sessions by Claude and added to the to-do list, closed again when a later session finishes them (`followups = true`, `sessionpulse followups`).
- To-do list with a Completed section (dashboard and `sessionpulse todo`).
- "Get better at Claude Code": suggestions based on your own usage, plus a list of free official learning resources.
- First version: dashboard (live sessions, token usage, active time, projects, starts and exits, history), panel icon, `install`/`uninstall` for the hooks and autostart, `doctor`, and warnings when data formats look different.
