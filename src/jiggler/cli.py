"""Top-level Typer CLI: ``jiggler [start|stop|status|toggle]``."""

import typer
from rich.console import Console

from jiggler import supervisor
from jiggler.state import State

app = typer.Typer(
    rich_markup_mode="rich",
    no_args_is_help=False,
    add_completion=True,
    help=(
        "jiggler: держит Mac «активным», пока тебя нет.\n\n"
        "Без аргументов — toggle (старт если остановлен, иначе стоп)."
    ),
)

console: Console = Console()


def _state() -> State:
    return State.default()


@app.callback(invoke_without_command=True)
def _default(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is not None:
        return
    raise typer.Exit(supervisor.toggle(_state(), console))


@app.command("start", help="Запустить jiggler.")
def start_cmd(
    min_interval: int = typer.Option(
        45, "--min", help="Минимальный интервал между нажатиями, сек."
    ),
    max_interval: int = typer.Option(
        75, "--max", help="Максимальный интервал между нажатиями, сек."
    ),
) -> None:
    raise typer.Exit(
        supervisor.start(
            _state(),
            console,
            min_interval=min_interval,
            max_interval=max_interval,
        )
    )


@app.command("stop", help="Остановить jiggler.")
def stop_cmd() -> None:
    raise typer.Exit(supervisor.stop(_state(), console))


@app.command("status", help="Показать статус jiggler.")
def status_cmd() -> None:
    raise typer.Exit(supervisor.status(_state(), console))


@app.command("toggle", help="Toggle: запустить, если остановлен, иначе остановить.")
def toggle_cmd(
    min_interval: int = typer.Option(
        45, "--min", help="Минимальный интервал между нажатиями, сек."
    ),
    max_interval: int = typer.Option(
        75, "--max", help="Максимальный интервал между нажатиями, сек."
    ),
) -> None:
    raise typer.Exit(
        supervisor.toggle(
            _state(),
            console,
            min_interval=min_interval,
            max_interval=max_interval,
        )
    )
