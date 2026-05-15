"""Headless background worker — taps fn periodically to defeat idle detection."""

import random
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from types import FrameType

import typer

_KEY_CODE_SCRIPT = 'tell application "System Events" to key code 63'

Runner = Callable[[list[str]], None]
Sleeper = Callable[[float], None]
Randomizer = Callable[[int, int], int]


app = typer.Typer(
    add_completion=False,
    no_args_is_help=False,
    help="Internal jiggle worker; spawned by `jiggler start`.",
)


@dataclass(slots=True)
class _LoopState:
    should_exit: bool = False


def _default_runner(cmd: list[str]) -> None:
    subprocess.run(
        cmd,
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _run_loop(
    state: _LoopState,
    min_interval: int,
    max_interval: int,
    *,
    runner: Runner = _default_runner,
    sleeper: Sleeper = time.sleep,
    randomizer: Randomizer = random.randint,
) -> None:
    """Pure loop body — extracted for tests.

    On each iteration: poke ``osascript`` once, then sleep ``randomizer(min, max)``
    seconds. A signal handler can flip ``state.should_exit`` to break out cleanly.
    """
    while not state.should_exit:
        runner(["osascript", "-e", _KEY_CODE_SCRIPT])
        if state.should_exit:
            return
        sleeper(float(randomizer(min_interval, max_interval)))


@app.command()
def main(
    min_interval: int = typer.Option(
        45, "--min", help="Минимальный интервал между нажатиями, сек."
    ),
    max_interval: int = typer.Option(
        75, "--max", help="Максимальный интервал между нажатиями, сек."
    ),
) -> None:
    if min_interval < 1:
        raise typer.BadParameter("--min должен быть ≥ 1", param_hint="--min")
    if max_interval < min_interval:
        raise typer.BadParameter("--max должен быть не меньше --min", param_hint="--max")

    state = _LoopState()

    def _handler(signum: int, frame: FrameType | None) -> None:
        state.should_exit = True

    signal.signal(signal.SIGTERM, _handler)
    signal.signal(signal.SIGINT, _handler)

    _run_loop(state, min_interval, max_interval)
