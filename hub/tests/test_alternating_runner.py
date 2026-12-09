"""Tests for AlternatingRunner (Claude <-> Agy round-robin + automatic failover) and AgyRunner."""
from __future__ import annotations

import asyncio
import pytest

from turbo_hub.runners import AgyRunner, AlternatingRunner, build_agy_command, find_agy


class _StubRunner:
    def __init__(self, name: str, outcomes: list[str], *, raise_exc: bool = False):
        self.name = name
        self.outcomes = list(outcomes)
        self.raise_exc = raise_exc
        self.calls: list[str] = []
        self.killed = False

    async def run(self, task_id: str, text: str, emit, gate) -> str:
        self.calls.append(text)
        if self.raise_exc:
            raise ConnectionError(f"{self.name} unreachable")
        outcome = self.outcomes.pop(0) if self.outcomes else "done"
        if outcome == "done":
            await emit({"type": "text", "text": f"{self.name} handled {text}"})
            await emit({"type": "final", "text": f"ok from {self.name}", "ok": True})
            return "done"
        await emit({"type": "final", "text": f"{self.name} connect failed", "ok": False})
        return "failed"

    async def kill(self) -> None:
        self.killed = True


async def _noop_gate(call: dict) -> bool:
    return True


def test_round_robin_alternates_claude_and_agy():
    claude = _StubRunner("claude", ["done", "done"])
    agy = _StubRunner("agy", ["done", "done"])
    alt = AlternatingRunner([("claude", claude), ("agy", agy)])

    async def run_all():
        order = []
        for i in range(4):
            events: list[dict] = []
            status = await alt.run(f"t{i}", f"task-{i}", lambda e, evs=events: _append(evs, e), _noop_gate)
            assert status == "done"
            order.append(alt.last_provider)
        return order

    assert asyncio.run(run_all()) == ["claude", "agy", "claude", "agy"]
    assert claude.calls == ["task-0", "task-2"]
    assert agy.calls == ["task-1", "task-3"]


async def _append(evs: list[dict], ev: dict) -> None:
    evs.append(ev)


def test_failover_from_claude_to_agy_when_claude_fails():
    claude = _StubRunner("claude", ["failed"])
    agy = _StubRunner("agy", ["done"])
    alt = AlternatingRunner([("claude", claude), ("agy", agy)])
    events: list[dict] = []

    status = asyncio.run(alt.run("t1", "open calc", lambda e: _append(events, e), _noop_gate))
    assert status == "done"
    assert alt.last_provider == "agy"
    assert any(e["type"] == "warning" and "agy" in e["text"] for e in events)
    finals = [e for e in events if e["type"] == "final"]
    assert len(finals) == 1 and finals[0]["ok"] is True


def test_failover_from_agy_exception_to_claude():
    claude = _StubRunner("claude", ["done", "done"])
    agy = _StubRunner("agy", [], raise_exc=True)
    alt = AlternatingRunner([("claude", claude), ("agy", agy)])

    async def scenario():
        ev1: list[dict] = []
        assert await alt.run("t1", "first", lambda e: _append(ev1, e), _noop_gate) == "done"
        assert alt.last_provider == "claude"
        ev2: list[dict] = []
        # Turn 2 starts on agy, raises ConnectionError, automatically fails over to claude
        assert await alt.run("t2", "second", lambda e: _append(ev2, e), _noop_gate) == "done"
        assert alt.last_provider == "claude"
        assert any(e["type"] == "warning" and "claude" in e["text"] for e in ev2)

    asyncio.run(scenario())


def test_both_failing_emits_single_failure_final():
    claude = _StubRunner("claude", ["failed"])
    agy = _StubRunner("agy", ["failed"])
    alt = AlternatingRunner([("claude", claude), ("agy", agy)])
    events: list[dict] = []

    status = asyncio.run(alt.run("t1", "broken", lambda e: _append(events, e), _noop_gate))
    assert status == "failed"
    finals = [e for e in events if e["type"] == "final"]
    assert len(finals) == 1 and finals[0]["ok"] is False


def test_build_agy_command_and_missing_binary_fails_cleanly():
    cmd = build_agy_command("agy.exe", model="gemini-4-argon-medium")
    assert cmd[:6] == ["agy.exe", "-p", "--input-format", "stream-json", "--output-format", "stream-json"]
    assert "--model" in cmd and "gemini-4-argon-medium" in cmd

    runner = AgyRunner(agy_path=None)
    runner.agy_path = None
    events: list[dict] = []
    status = asyncio.run(runner.run("t1", "hello", lambda e: _append(events, e), _noop_gate))
    assert status == "failed"
    assert events[-1]["type"] == "final" and events[-1]["ok"] is False


class _MidRunFail:
    """Emits output / calls the gate, then fails: the other agent must NOT replay the prompt."""

    def __init__(self, use_gate: bool = False):
        self.use_gate, self.calls = use_gate, 0

    async def run(self, task_id, text, emit, gate):
        self.calls += 1
        if self.use_gate:
            await gate({"tool": "desktop-mcp"})
        else:
            await emit({"type": "text", "text": "clicked Send"})
        await emit({"type": "final", "text": "agent process ended unexpectedly", "ok": False})
        return "failed"

    async def kill(self):
        pass


@pytest.mark.parametrize("use_gate", [False, True])
def test_no_failover_after_the_agent_already_acted(use_gate):
    first, second = _MidRunFail(use_gate), _StubRunner("agy", ["done"])
    alt = AlternatingRunner([("claude", first), ("agy", second)])
    events: list[dict] = []

    async def gate(call):
        return True

    status = asyncio.run(alt.run("t1", "send the mail", lambda e: _append(events, e), gate))
    assert status == "failed"
    assert first.calls == 1 and second.calls == []
    finals = [e for e in events if e["type"] == "final"]
    assert len(finals) == 1 and finals[0]["ok"] is False


def test_agy_auto_mode_is_downgraded_while_approvals_are_on():
    def mode(cmd):
        return cmd[cmd.index("--mode") + 1]
    assert mode(build_agy_command("agy.exe")) == "accept-edits"
    assert mode(build_agy_command("agy.exe", mode="auto")) == "accept-edits"
    assert mode(build_agy_command("agy.exe", mode="auto", approval_mode=False)) == "auto"
    assert mode(build_agy_command("agy.exe", mode="plan")) == "plan"


def test_find_claude_prefers_path(monkeypatch):
    from turbo_hub import runners
    monkeypatch.setattr(runners.shutil, "which", lambda n: r"C:\tools\claude.exe" if n == "claude" else None)
    assert runners.find_claude() == r"C:\tools\claude.exe"
