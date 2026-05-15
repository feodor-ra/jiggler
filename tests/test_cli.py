"""Tests for `jiggler.cli`."""

import pytest
from typer.testing import CliRunner

from jiggler.cli import app

runner = CliRunner()


def test_help_lists_all_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    out = result.stdout
    assert "start" in out
    assert "stop" in out
    assert "status" in out
    assert "toggle" in out


def test_status_command_dispatches(mocker: pytest.MonkeyPatch) -> None:
    fn = mocker.patch("jiggler.cli.supervisor.status", return_value=0)
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    fn.assert_called_once()


def test_stop_command_dispatches(mocker: pytest.MonkeyPatch) -> None:
    fn = mocker.patch("jiggler.cli.supervisor.stop", return_value=0)
    result = runner.invoke(app, ["stop"])
    assert result.exit_code == 0
    fn.assert_called_once()


def test_start_command_passes_intervals(mocker: pytest.MonkeyPatch) -> None:
    fn = mocker.patch("jiggler.cli.supervisor.start", return_value=0)
    result = runner.invoke(app, ["start", "--min", "30", "--max", "60"])
    assert result.exit_code == 0
    fn.assert_called_once()
    kwargs = fn.call_args.kwargs
    assert kwargs["min_interval"] == 30
    assert kwargs["max_interval"] == 60


def test_start_command_uses_defaults(mocker: pytest.MonkeyPatch) -> None:
    fn = mocker.patch("jiggler.cli.supervisor.start", return_value=0)
    result = runner.invoke(app, ["start"])
    assert result.exit_code == 0
    kwargs = fn.call_args.kwargs
    assert kwargs["min_interval"] == 45
    assert kwargs["max_interval"] == 75


def test_no_args_invokes_toggle(mocker: pytest.MonkeyPatch) -> None:
    fn = mocker.patch("jiggler.cli.supervisor.toggle", return_value=0)
    result = runner.invoke(app, [])
    assert result.exit_code == 0
    fn.assert_called_once()


def test_toggle_command_explicit_intervals(mocker: pytest.MonkeyPatch) -> None:
    fn = mocker.patch("jiggler.cli.supervisor.toggle", return_value=0)
    result = runner.invoke(app, ["toggle", "--min", "20", "--max", "40"])
    assert result.exit_code == 0
    kwargs = fn.call_args.kwargs
    assert kwargs["min_interval"] == 20
    assert kwargs["max_interval"] == 40


def test_propagates_exit_code(mocker: pytest.MonkeyPatch) -> None:
    mocker.patch("jiggler.cli.supervisor.status", return_value=1)
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 1
