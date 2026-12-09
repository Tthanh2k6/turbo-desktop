"""Hub side of desktop-mcp's file contract (see desktop-mcp/src/turbo_desktop/security.py):

  <state>/approver.alive         touched every few seconds while a phone (or the local CLI) is connected
  <state>/approvals/<id>.req.json   written by the MCP when its own rules say "ask"; we show it to the owner
  <state>/approvals/<id>.decision   we write "allow" or "deny"
  <state>/STOP                   created on STOP, removed on resume: blocks every action inside the MCP

The MCP classifies actions itself (it knows control names; the hub only sees tool names and element refs), so with
approval.engine = "desktop-mcp" (default) the hub does not second-guess desktop tools and just relays the question.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import sys
import time
from pathlib import Path

# Windows refuses os.replace / unlink while another process has the file open (desktop-mcp reads these files every
# second). Field bug 18/11: one PermissionError from write_task_active killed DesktopBridge.run, so the hub stopped
# reading input_lock.json and the phone kept showing the frame, STOP and "keyboard/mouse locked" after the task ended.
RETRIES, RETRY_SLEEP = 20, 0.02


def replace_retry(tmp: Path, dst: Path) -> None:
    for i in range(RETRIES):
        try:
            os.replace(tmp, dst)
            return
        except PermissionError:
            if i == RETRIES - 1:
                raise
            time.sleep(RETRY_SLEEP)


def write_atomic(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, "utf-8")
    replace_retry(tmp, path)


def unlink_retry(path: Path) -> bool:
    """True when the file is gone afterwards."""
    for i in range(RETRIES):
        try:
            path.unlink(missing_ok=True)
            return True
        except PermissionError:
            time.sleep(RETRY_SLEEP)
        except OSError:
            return not path.exists()
    return not path.exists()


class DesktopBridge:
    def __init__(self, manager, state_dir: Path, clock, activity=lambda: 0.0, alive_seconds: float = 12.0,
                 remote_task="whole_task", max_task_minutes=15):
        self.m, self.dir, self.clock, self.activity, self.alive_seconds = manager, state_dir, clock, activity, alive_seconds
        self.remote_task = remote_task
        self.max_task_minutes = max_task_minutes
        self._last_hb: float = 0.0
        self._ended_at: float | None = None
        self._last_error = ""
        (self.dir / "approvals").mkdir(parents=True, exist_ok=True)
        # Field bug: requests left by a previous run (MCP killed, hub restarted) showed up as phantom approvals.
        stale = self.dir / "approvals" / "stale"
        for old in (self.dir / "approvals").glob("*.req.json"):
            stale.mkdir(exist_ok=True)
            old.replace(stale / old.name)
        self.handled: set[str] = set()
        self.task: asyncio.Task | None = None
        self.m.on_stop = self.set_stop
        self.m.on_takeover = self.set_release
        self.m.on_task_start = self.on_task_start
        self.m.on_task_end = self.on_task_end
        self.set_stop(manager.stopped)

    def _remote_mode(self) -> str:
        return str(self.remote_task() if callable(self.remote_task) else self.remote_task)

    def _max_minutes(self) -> int:
        return int(self.max_task_minutes() if callable(self.max_task_minutes) else self.max_task_minutes)

    def write_task_active(self, task) -> None:
        if getattr(task, "source", "phone") != "phone" or self._remote_mode() != "whole_task":
            return
        now = self.clock()
        self._last_hb = now
        self.dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "task": task.id,
            "since": task.started_at,
            "heartbeat": now,
            "source": "phone",
            "max_minutes": self._max_minutes(),
        }
        try:
            write_atomic(self.dir / "task_active.json", json.dumps(payload))
        except OSError as exc:   # next heartbeat retries; desktop-mcp tolerates a missed one (15 s)
            self._log(f"task_active.json write failed: {exc!r}")

    def clear_task_active(self) -> None:
        for name in ("task_active.json", "task_active.json.tmp"):
            if not unlink_retry(self.dir / name):
                self._log(f"{name} could not be removed yet; step() retries")

    def on_task_start(self, task) -> None:
        self.write_task_active(task)

    def on_task_end(self, _task) -> None:
        self._ended_at = self.clock()
        self.clear_task_active()

    def _log(self, msg: str) -> None:
        if msg != self._last_error:
            self._last_error = msg
            print(f"desktop bridge: {msg}", file=sys.stderr)

    def _phone_task_running(self) -> bool:
        t = self.m.running_task()
        return bool(t and getattr(t, "source", "phone") == "phone" and not self.m.paused and not self.m.stopped)

    def set_stop(self, stopped: bool) -> None:
        f = self.dir / "STOP"
        if stopped:
            f.write_text("stop", "utf-8")
            self.clear_task_active()
        elif f.exists():
            f.unlink()

    def set_release(self, active: bool) -> None:
        f = self.dir / "RELEASE"
        if active:
            f.write_text("takeover", "utf-8")
            self.clear_task_active()
        else:
            if f.exists():
                f.unlink()
            if (t := self.m.running_task()) and not self.m.stopped:
                self.write_task_active(t)

    def read_lock(self) -> dict:
        """<state>/input_lock.json is written by desktop-mcp: {"locked": bool, "mode": ..., "since": epoch, "reason": ...}"""
        try:
            d = json.loads((self.dir / "input_lock.json").read_text("utf-8"))
            return {"locked": bool(d.get("locked")), "mode": d.get("mode"), "since": d.get("since"),
                    "max_seconds": d.get("max_seconds"), "reason": d.get("reason")}
        except (OSError, ValueError):
            return {"locked": False}

    def read_indicator(self, lock: dict) -> str:
        """<state>/indicator.json is written by desktop-mcp: {"state": "idle" | "acting" | "input_locked"}.
        If the MCP only writes input_lock.json, a locked input implies input_locked; a running task implies acting."""
        if lock.get("locked"):
            return "input_locked"
        try:
            st = json.loads((self.dir / "indicator.json").read_text("utf-8")).get("state", "idle")
            return st if st in ("idle", "acting", "input_locked") else "idle"
        except (OSError, ValueError):
            return None   # no file: the hub derives acting/idle from tool calls

    def touch_alive(self) -> None:
        if self.clock() - self.activity() < self.alive_seconds:
            try:
                (self.dir / "approver.alive").write_text(str(self.clock()), "utf-8")
            except OSError as exc:
                self._log(f"approver.alive write failed: {exc!r}")

    def summary_to_call(self, req: dict) -> dict:
        crop = None
        thumb = req.get("thumb")
        for cand in (thumb if isinstance(thumb, list) else [thumb]):
            try:
                if cand and Path(str(cand)).is_file():
                    crop = base64.b64encode(Path(str(cand)).read_bytes()).decode()
                    break
            except OSError:
                pass
        return {"tool": "desktop-mcp", "window": req.get("window"), "control": req.get("control"),
                "action": req.get("action"), "reason": req.get("reason"), "rule": req.get("rule"), "crop_png_b64": crop}

    async def handle(self, path: Path) -> None:
        req = json.loads(path.read_text("utf-8"))
        task = self.m.running_task()
        tid = task.id if task else "none"
        if self.m.stopped:
            decision = "deny"
        else:
            async def emit(ev):
                await self.m.emit({**ev, "task_id": tid})
            ap = await self.m._ask(tid, self.summary_to_call(req), emit)
            decision = "allow" if ap.decision == "allow" else "deny"
        write_atomic(self.dir / "approvals" / f"{req['id']}.decision", decision)

    async def step(self) -> None:
        self.touch_alive()
        # Ctrl+Alt+Shift+K: desktop-mcp's input hook only creates <state>/STOP. The hub must notice it and stop the
        # task (kill the agent), otherwise the agent keeps running and just hits blocked tools.
        if not self.m.stopped and (self.dir / "STOP").exists():
            await self.m.stop("pc-hotkey")
        took_over = self.dir / "owner_took_over.json"
        if took_over.exists():
            try:
                took_over.unlink()
            except OSError:
                pass
            self.clear_task_active()
            await self.m.takeover("pc-owner")
        task = self.m.running_task()
        if task and getattr(task, "source", "phone") == "phone" and not self.m.paused and not self.m.stopped:
            if self._remote_mode() == "whole_task":
                now = self.clock()
                max_m = self._max_minutes()
                if max_m > 0 and now - task.started_at >= max_m * 60:
                    self.clear_task_active()
                    await self.m.takeover("max_task_minutes", reason="max_task_minutes")
                elif now - self._last_hb >= 5.0:
                    self.write_task_active(task)
            else:
                self.clear_task_active()
        elif not self._phone_task_running() and (self.dir / "task_active.json").exists():
            self.clear_task_active()   # whatever ended the task (done, error, STOP, cancel), the file must go
        lock = self.read_lock()
        lock = self._drop_stale_task_lock(lock)
        await self.m.set_input_lock(lock)
        ind = self.read_indicator(lock)
        self.m.indicator_external = (self.dir / "indicator.json").exists()
        if ind is not None:
            await self.m.set_indicator(ind)
        for p in sorted((self.dir / "approvals").glob("*.req.json")):
            if p.name not in self.handled:
                self.handled.add(p.name)
                asyncio.create_task(self.handle(p))

    STALE_TASK_LOCK_SECONDS = 20.0   # desktop-mcp drops a whole-task lock 15 s after the last heartbeat

    def _drop_stale_task_lock(self, lock: dict) -> dict:
        """input_lock.json only changes when desktop-mcp writes it. If the agent died (or never saw the end), a
        whole-task lock would stay "locked" in the hub forever; once no task runs and the end is older than
        desktop-mcp's own heartbeat timeout, report it unlocked."""
        if not lock.get("locked") or self.m.running_task() is not None:
            return lock
        whole = lock.get("mode") == "whole_task" or lock.get("reason") == "remote_task"
        ended = self._ended_at
        if whole and ended is not None and self.clock() - ended >= self.STALE_TASK_LOCK_SECONDS:
            return {"locked": False, "mode": lock.get("mode"), "since": None, "reason": "task-ended"}
        return lock

    async def run(self) -> None:
        while True:
            try:
                await self.step()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001  one bad step must never stop the bridge (field bug 18/11)
                self._log(f"step failed: {exc!r}")
            await asyncio.sleep(0.1)
