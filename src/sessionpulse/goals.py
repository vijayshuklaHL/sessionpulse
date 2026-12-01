"""Weekly goals, kept in <data_dir>/goals.json.

A goal belongs to an ISO week ("2026-W49", weeks start on Monday) and may name a project, so its
progress can be shown from the sessions on that project. Goals are plain data you set yourself; the
Brief page can also suggest some, which you add with a click.
"""
import json
import os
import secrets
import threading
from datetime import date, datetime, timedelta

MAX_TEXT = 200
MAX_PER_WEEK = 12
KEEP_WEEKS = 26

lock = threading.Lock()


def week_of(d=None):
    y, w, _ = (d or date.today()).isocalendar()
    return f"{y}-W{w:02d}"


def week_start(d=None):
    d = d or date.today()
    return d - timedelta(days=d.weekday())


def _path(cfg):
    return cfg.data / "goals.json"


def load(cfg):
    try:
        g = json.loads(_path(cfg).read_text())
        return [x for x in g if isinstance(x, dict) and x.get("id")] if isinstance(g, list) else []
    except (OSError, ValueError):
        return []


def _save(cfg, goals):
    cfg.data.mkdir(parents=True, exist_ok=True)
    oldest = week_of(date.today() - timedelta(weeks=KEEP_WEEKS))
    goals = [g for g in goals if g.get("week", "") >= oldest]
    tmp = _path(cfg).with_suffix(".tmp")
    tmp.write_text(json.dumps(goals, indent=1))
    os.chmod(tmp, 0o600)
    os.replace(tmp, _path(cfg))


def _clean(text, limit=MAX_TEXT):
    return " ".join(str(text or "").split())[:limit]


def _now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def current(cfg, today=None):
    """{"week", "last_week", "goals": this week's, "carry": last week's unfinished}."""
    today = today or date.today()
    this, last = week_of(today), week_of(today - timedelta(weeks=1))
    goals = load(cfg)
    mine = [g for g in goals if g.get("week") == this]
    have = {_clean(g["text"]).lower() for g in mine}
    carry = [g for g in goals if g.get("week") == last and not g.get("done_at") and _clean(g["text"]).lower() not in have]
    return {"week": this, "start": week_start(today).isoformat(), "goals": mine, "carry": carry}


def apply(cfg, op, today=None):
    """One change; returns current(). op: {"op": "add", "text", "project"?} | {"op": "done"|"undo"|"delete", "id"}
    | {"op": "edit", "id", "text"} | {"op": "carry"} (copy last week's unfinished goals into this week)."""
    if not isinstance(op, dict):
        raise ValueError("expected an object")
    kind, today = op.get("op"), today or date.today()
    with lock:
        goals = load(cfg)
        week = week_of(today)
        mine = [g for g in goals if g.get("week") == week]
        if kind in ("add", "carry"):
            new = ([{"text": op.get("text"), "project": op.get("project")}] if kind == "add"
                   else current(cfg, today)["carry"])
            have = {_clean(g["text"]).lower() for g in mine}
            for n in new:
                text = _clean(n.get("text"))
                if not text:
                    raise ValueError("text is empty")
                if text.lower() in have:
                    continue  # the same goal twice in a week adds nothing
                if len(mine) >= MAX_PER_WEEK:
                    raise ValueError(f"at most {MAX_PER_WEEK} goals a week")
                g = {"id": secrets.token_hex(4), "text": text, "project": _clean(n.get("project"), 200) or None,
                     "week": week, "created": _now(), "done_at": None}
                goals.append(g); mine.append(g); have.add(text.lower())
        elif kind in ("done", "undo", "delete", "edit"):
            hit = next((g for g in goals if g["id"] == op.get("id")), None)
            if hit is None:
                raise ValueError("no such goal")
            if kind == "done":
                hit["done_at"] = hit.get("done_at") or _now()
            elif kind == "undo":
                hit["done_at"] = None
            elif kind == "edit":
                text = _clean(op.get("text"))
                if not text:
                    raise ValueError("text is empty")
                hit["text"] = text
            else:
                goals.remove(hit)
        else:
            raise ValueError("unknown op")
        _save(cfg, goals)
    return current(cfg, today)
