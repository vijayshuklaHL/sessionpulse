"""`sessionpulse hook`: run by Claude Code on SessionStart and SessionEnd.

Appends one line to <data_dir>/events.jsonl. It must never fail loudly or
slow the session down, so every error is swallowed into errors.log.
"""
import json
import os
import socket
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import config


def _find_claude_pid():
    """Walk up the process tree to find the ancestor 'claude' (node) process."""
    try:
        pid = os.getppid()
        for _ in range(10):  # at most 10 levels up
            stat = Path(f"/proc/{pid}/stat").read_text()
            comm = stat.split(")")[0].split("(")[-1]
            if comm in ("claude", "node"):
                return pid
            # read ppid (field 4, 0-indexed after splitting on ") ")
            fields = stat.split(") ", 1)[1].split()
            ppid = int(fields[1])  # ppid is field index 1 after comm
            if ppid <= 1:
                break
            pid = ppid
    except (OSError, ValueError, IndexError):
        pass
    return None


def run(stdin=sys.stdin):
    cfg = config.load()
    try:
        hook = json.load(stdin)
        event = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": hook.get("hook_event_name"),
            "session": hook.get("session_id"),
            "cwd": hook.get("cwd"),
            "host": socket.gethostname(),
            # SessionEnd sends "reason" (clear, logout, prompt_input_exit, other);
            # SessionStart sends "source" (startup, resume, clear, compact).
            "reason": hook.get("reason") or hook.get("source"),
            "pid": _find_claude_pid(),
        }
        cfg.data.mkdir(parents=True, exist_ok=True)
        with open(cfg.events_file, "a") as f:
            f.write(json.dumps(event) + "\n")
    except Exception as exc:  # noqa: BLE001 - never break the user's session
        try:
            cfg.data.mkdir(parents=True, exist_ok=True)
            with open(cfg.data / "errors.log", "a") as f:
                f.write(f"{datetime.now().isoformat()} hook {exc!r}\n")
        except OSError:
            pass
    return 0
