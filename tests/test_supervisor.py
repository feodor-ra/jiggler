"""Tests for `jiggler.supervisor`."""

import io
import os
import signal
import time

import pytest
from rich.console import Console

from jiggler import supervisor
from jiggler.state import State


def _make_popen(pid: int, mocker: pytest.MonkeyPatch) -> object:
    proc = mocker.Mock()
    proc.pid = pid
    return proc


# --- start ---------------------------------------------------------------


def test_start_validates_min(
    state: State, console: Console, console_buf: io.StringIO, mocker: pytest.MonkeyPatch
) -> None:
    popen = mocker.patch("jiggler.supervisor.subprocess.Popen")
    rc = supervisor.start(state, console, min_interval=0, max_interval=10)
    assert rc == 2
    assert "--min должен быть" in console_buf.getvalue()
    popen.assert_not_called()


def test_start_validates_max_below_min(
    state: State, console: Console, console_buf: io.StringIO, mocker: pytest.MonkeyPatch
) -> None:
    popen = mocker.patch("jiggler.supervisor.subprocess.Popen")
    rc = supervisor.start(state, console, min_interval=60, max_interval=30)
    assert rc == 2
    assert "--max должен быть не меньше" in console_buf.getvalue()
    popen.assert_not_called()


def test_start_noop_when_already_running(
    state: State, console: Console, console_buf: io.StringIO, mocker: pytest.MonkeyPatch
) -> None:
    state.worker_pid.write_text(f"{os.getpid()}\n")  # our pid is alive
    popen = mocker.patch("jiggler.supervisor.subprocess.Popen")
    rc = supervisor.start(state, console)
    assert rc == 0
    assert "уже запущен" in console_buf.getvalue()
    popen.assert_not_called()


def test_start_returns_one_when_accessibility_fails(
    state: State, console: Console, mocker: pytest.MonkeyPatch
) -> None:
    mocker.patch("jiggler.supervisor.check_accessibility", return_value=False)
    popen = mocker.patch("jiggler.supervisor.subprocess.Popen")
    rc = supervisor.start(state, console)
    assert rc == 1
    popen.assert_not_called()
    assert not state.worker_pid.exists()


def test_start_happy_path(
    state: State,
    console: Console,
    console_buf: io.StringIO,
    mocker: pytest.MonkeyPatch,
) -> None:
    mocker.patch("jiggler.supervisor.check_accessibility", return_value=True)
    mocker.patch(
        "jiggler.supervisor.shutil.which",
        return_value="/usr/local/bin/jiggler-worker",
    )
    popen = mocker.patch("jiggler.supervisor.subprocess.Popen")
    popen.side_effect = [_make_popen(111, mocker), _make_popen(222, mocker)]

    rc = supervisor.start(state, console, min_interval=30, max_interval=60)

    assert rc == 0
    assert state.caffeinate_pid.read_text().strip() == "111"
    assert state.worker_pid.read_text().strip() == "222"
    assert state.started_at.exists()
    assert popen.call_count == 2
    caffeinate_call = popen.call_args_list[0]
    worker_call = popen.call_args_list[1]
    assert caffeinate_call.args[0] == ["caffeinate", "-dimsu"]
    assert worker_call.args[0] == [
        "/usr/local/bin/jiggler-worker",
        "--min",
        "30",
        "--max",
        "60",
    ]
    out = console_buf.getvalue()
    assert "запущен" in out
    assert "30–60" in out


def test_start_fallback_to_python_module(
    state: State, console: Console, mocker: pytest.MonkeyPatch
) -> None:
    mocker.patch("jiggler.supervisor.check_accessibility", return_value=True)
    mocker.patch("jiggler.supervisor.shutil.which", return_value=None)
    popen = mocker.patch("jiggler.supervisor.subprocess.Popen")
    popen.side_effect = [_make_popen(111, mocker), _make_popen(222, mocker)]

    rc = supervisor.start(state, console, min_interval=45, max_interval=75)

    assert rc == 0
    worker_cmd = popen.call_args_list[1].args[0]
    assert worker_cmd[1:] == [
        "-m",
        "jiggler.worker",
        "--min",
        "45",
        "--max",
        "75",
    ]


# --- stop ----------------------------------------------------------------


def test_stop_when_nothing_running(
    state: State, console: Console, console_buf: io.StringIO
) -> None:
    rc = supervisor.stop(state, console)
    assert rc == 0
    assert "не был запущен" in console_buf.getvalue()


def test_stop_kills_both_pids_and_clears(
    state: State,
    console: Console,
    console_buf: io.StringIO,
    mocker: pytest.MonkeyPatch,
) -> None:
    state.worker_pid.write_text("123\n")
    state.caffeinate_pid.write_text("456\n")
    state.started_at.write_text("1700000000\n")
    kill = mocker.patch("jiggler.supervisor.os.kill")

    rc = supervisor.stop(state, console)

    assert rc == 0
    kill.assert_any_call(123, signal.SIGTERM)
    kill.assert_any_call(456, signal.SIGTERM)
    assert kill.call_count == 2
    assert not state.worker_pid.exists()
    assert not state.caffeinate_pid.exists()
    assert not state.started_at.exists()
    assert "остановлен" in console_buf.getvalue()


def test_stop_tolerates_dead_pid(
    state: State,
    console: Console,
    console_buf: io.StringIO,
    mocker: pytest.MonkeyPatch,
) -> None:
    state.worker_pid.write_text("99999\n")
    mocker.patch("jiggler.supervisor.os.kill", side_effect=ProcessLookupError)

    rc = supervisor.stop(state, console)

    assert rc == 0
    assert "не был запущен" in console_buf.getvalue()
    assert not state.worker_pid.exists()


# --- status --------------------------------------------------------------


def test_status_when_stopped(state: State, console: Console, console_buf: io.StringIO) -> None:
    rc = supervisor.status(state, console)
    assert rc == 0
    assert "остановлен" in console_buf.getvalue()


def test_status_when_running(
    state: State,
    console: Console,
    console_buf: io.StringIO,
    mocker: pytest.MonkeyPatch,
) -> None:
    state.worker_pid.write_text(f"{os.getpid()}\n")
    state.started_at.write_text(str(int(time.time() - 125)))

    rc = supervisor.status(state, console)

    assert rc == 0
    out = console_buf.getvalue()
    assert "uptime" in out
    assert "2м" in out  # 125 seconds ≈ 2m 05s
    assert "запущен" in out


# --- toggle --------------------------------------------------------------


def test_toggle_when_running_calls_stop(
    state: State, console: Console, mocker: pytest.MonkeyPatch
) -> None:
    state.worker_pid.write_text(f"{os.getpid()}\n")
    stop = mocker.patch("jiggler.supervisor.stop", return_value=0)
    start = mocker.patch("jiggler.supervisor.start", return_value=0)
    rc = supervisor.toggle(state, console)
    assert rc == 0
    stop.assert_called_once()
    start.assert_not_called()


def test_toggle_when_stopped_calls_start(
    state: State, console: Console, mocker: pytest.MonkeyPatch
) -> None:
    stop = mocker.patch("jiggler.supervisor.stop", return_value=0)
    start = mocker.patch("jiggler.supervisor.start", return_value=0)
    rc = supervisor.toggle(state, console, min_interval=30, max_interval=90)
    assert rc == 0
    start.assert_called_once_with(state, console, min_interval=30, max_interval=90)
    stop.assert_not_called()
