"""Tests for `jiggler.worker`."""

import pytest
import typer

from jiggler import worker
from jiggler.worker import _LoopState, _run_loop


def test_run_loop_one_iteration_then_exit(mocker: pytest.MonkeyPatch) -> None:
    state = _LoopState()
    runner = mocker.Mock()

    def sleeper(_: float) -> None:
        state.should_exit = True

    _run_loop(
        state,
        45,
        75,
        runner=runner,
        sleeper=sleeper,
        randomizer=lambda _a, _b: 50,
    )

    runner.assert_called_once_with(
        ["osascript", "-e", 'tell application "System Events" to key code 63']
    )


def test_run_loop_exits_immediately_when_already_flagged(
    mocker: pytest.MonkeyPatch,
) -> None:
    state = _LoopState(should_exit=True)
    runner = mocker.Mock()
    _run_loop(state, 45, 75, runner=runner, sleeper=mocker.Mock(), randomizer=lambda a, b: a)
    runner.assert_not_called()


def test_run_loop_skips_sleep_when_exit_after_runner(
    mocker: pytest.MonkeyPatch,
) -> None:
    state = _LoopState()
    sleeper = mocker.Mock()

    def runner(_: list[str]) -> None:
        state.should_exit = True

    _run_loop(state, 45, 75, runner=runner, sleeper=sleeper, randomizer=lambda a, b: a)
    sleeper.assert_not_called()


def test_run_loop_uses_randomized_delay(mocker: pytest.MonkeyPatch) -> None:
    state = _LoopState()
    delays: list[float] = []

    def sleeper(secs: float) -> None:
        delays.append(secs)
        state.should_exit = True

    _run_loop(
        state,
        10,
        20,
        runner=mocker.Mock(),
        sleeper=sleeper,
        randomizer=lambda lo, hi: (lo + hi) // 2,
    )
    assert delays == [15.0]


def test_main_rejects_min_below_one() -> None:
    with pytest.raises(typer.BadParameter):
        worker.main(min_interval=0, max_interval=75)


def test_main_rejects_max_below_min() -> None:
    with pytest.raises(typer.BadParameter):
        worker.main(min_interval=60, max_interval=30)
