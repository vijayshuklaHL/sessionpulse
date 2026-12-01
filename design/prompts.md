# Prompts for designing Session Pulse in Open Design

Project setup: design system **Session Pulse**, model `claude-sonnet-5-5`. Start each project with the first message below, then one screen per message. Paste the contents of `demo-data.json` once, in the first message.

## 0. First message

> We're designing Session Pulse, a local dashboard for AI coding agents. Follow the Session Pulse design system exactly. Use only the data in this JSON; don't invent numbers, names or features. Desktop is 1440 wide, dark theme. I'll ask for one screen at a time.
>
> (paste demo-data.json here)

## 1. Overview

> Screen 1, Overview. Left sidebar (Overview, Sessions, Tasks, Analytics, Settings; agents list and "Live · every 5 s · v0.4.0" at the foot). Header: "Overview", Live pill, clock, search, range buttons. Then: four stat cards with sparklines (stats), "Needs you" wide on the left with each item's quote and one action, "Live agents" on the right with the health bar, then "Pick up where you left off" (handoffs) beside "Activity". Needs you must be visible without scrolling.

## 2. Sessions

> Screen 2, Sessions. Same sidebar with Sessions current. Filters: search, status, group by. A table of `sessions`: agent chip, status with dot, project + goal, model, runtime, tokens, open tasks, last activity, and a Copy resume button (Open transcript for Interrupted).

## 3. Session detail

> Screen 3, Session detail for `session_detail`. Breadcrumb, goal as the title, agent chip, status, meta line, "Copy resume command" primary button and the resume command in a mono block. Left: the Handoff grouped by section, each line with a FACT or SUMMARY tag and its turn reference. Right column: Files changed (+/−), Tasks from this session, Timeline (subagent events indented), Usage bar.

## 4. Tasks

> Screen 4, Tasks board from `tasks`: columns Detected (with Accept / Not useful), To do, In progress, Blocked (show "Blocked by"), Completed. Card: kind tag, priority, title, project chip, source link in mono, a green "quoted" check. Toolbar: search, project, source, "Untouched 30+ days", Export.

## 5. Analytics

> Screen 5, Analytics from `analytics`. Pill tabs (Overview, Tokens, Models, Cost estimates, Continuity), Refresh and Export CSV. Stat cards with ACTUAL badges, one ESTIMATE card. A 26-week activity heatmap, a "Last 30 days" bar chart with peak day / total / longest streak, the follow-up → done funnel, sessions by agent and project, and the cost estimate in a dashed ESTIMATE panel. No headline cost figure.

## 6. Phone

> Screen 6, phone (390×844) version of the Overview: header with "3 live", Needs you list, Live agents, bottom tab bar (Overview, Sessions, Tasks, More). Touch targets at least 44px.

## Review

> Run a design review against the Session Pulse design system: contrast, status colours used consistently, FACT/SUMMARY and ACTUAL/ESTIMATE labels present, nothing that looks built but isn't.
