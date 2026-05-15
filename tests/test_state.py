"""Tests for `jiggler.state`."""

import os
from pathlib import Path

import pytest

from jiggler import state as _state
from jiggler.state import State


def test_read_pid_missing(tmp_path: Path) -> None:
    assert _state.read_pid(tmp_path / "nope.pid") is None


def test_read_pid_invalid(tmp_path: Path) -> None:
    p = tmp_path / "pid"
    p.write_text("not-a-number\n")
    assert _state.read_pid(p) is None


def test_read_pid_rejects_non_positive(tmp_path: Path) -> None:
    p = tmp_path / "pid"
    p.write_text("0\n")
    assert _state.read_pid(p) is None
    p.write_text("-7\n")
    assert _state.read_pid(p) is None


def test_pid_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "pid"
    _state.write_pid(p, 12345)
    assert _state.read_pid(p) == 12345


def test_pid_alive_current_process() -> None:
    assert _state.pid_alive(os.getpid())


def test_pid_alive_rejects_non_positive() -> None:
    assert not _state.pid_alive(0)
    assert not _state.pid_alive(-1)


def test_pid_alive_dead_pid(mocker: pytest.MonkeyPatch) -> None:
    mocker.patch("jiggler.state.os.kill", side_effect=ProcessLookupError)
    assert not _state.pid_alive(99999)


def test_pid_alive_permission_treated_as_alive(mocker: pytest.MonkeyPatch) -> None:
    mocker.patch("jiggler.state.os.kill", side_effect=PermissionError)
    assert _state.pid_alive(1)


def test_is_running_no_file(state: State) -> None:
    assert not _state.is_running(state)


def test_is_running_alive(state: State) -> None:
    state.worker_pid.write_text(f"{os.getpid()}\n")
    assert _state.is_running(state)


def test_is_running_dead(state: State, mocker: pytest.MonkeyPatch) -> None:
    state.worker_pid.write_text("99999\n")
    mocker.patch("jiggler.state.os.kill", side_effect=ProcessLookupError)
    assert not _state.is_running(state)


def test_started_at_roundtrip(state: State) -> None:
    _state.write_started_at(state, when=1700000000.9)
    assert _state.read_started_at(state) == 1700000000.0


def test_started_at_missing(state: State) -> None:
    assert _state.read_started_at(state) is None


def test_clear_is_idempotent(state: State) -> None:
    _state.clear(state)  # no files yet — no error
    state.worker_pid.write_text("1\n")
    state.caffeinate_pid.write_text("2\n")
    state.started_at.write_text("3\n")
    _state.clear(state)
    assert not state.worker_pid.exists()
    assert not state.caffeinate_pid.exists()
    assert not state.started_at.exists()


def test_state_default_uses_tmpdir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    s = State.default()
    assert s.worker_pid == tmp_path / "jiggler-worker.pid"
    assert s.caffeinate_pid == tmp_path / "jiggler-caffeinate.pid"
    assert s.started_at == tmp_path / "jiggler-started-at"


def test_state_default_falls_back_to_tmp(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TMPDIR", raising=False)
    s = State.default()
    assert s.worker_pid == Path("/tmp/jiggler-worker.pid")
