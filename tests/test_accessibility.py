"""Tests for `jiggler.accessibility`."""

import io
import subprocess
from typing import Any

import pytest
from rich.console import Console

from jiggler.accessibility import check_accessibility


def _fake_completed(returncode: int, stderr: str = "", stdout: str = "") -> Any:
    return subprocess.CompletedProcess(
        args=["osascript"], returncode=returncode, stdout=stdout, stderr=stderr
    )


def test_check_accessibility_ok(
    console: Console, console_buf: io.StringIO, mocker: pytest.MonkeyPatch
) -> None:
    mocker.patch("jiggler.accessibility.subprocess.run", return_value=_fake_completed(0))
    assert check_accessibility(console) is True
    assert console_buf.getvalue() == ""


def test_check_accessibility_failure_prints_hint(
    console: Console, console_buf: io.StringIO, mocker: pytest.MonkeyPatch
) -> None:
    mocker.patch(
        "jiggler.accessibility.subprocess.run",
        return_value=_fake_completed(1, stderr="osascript: doom"),
    )
    assert check_accessibility(console) is False
    out = console_buf.getvalue()
    assert "не удалось отправить событие" in out
    assert "osascript: doom" in out
    assert "Accessibility" in out


def test_check_accessibility_failure_without_stderr_falls_back(
    console: Console, console_buf: io.StringIO, mocker: pytest.MonkeyPatch
) -> None:
    mocker.patch("jiggler.accessibility.subprocess.run", return_value=_fake_completed(1))
    assert check_accessibility(console) is False
    assert "<нет вывода>" in console_buf.getvalue()
