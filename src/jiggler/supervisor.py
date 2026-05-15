"""Start, stop and inspect the jiggler background processes."""

import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from jiggler import state as _state
from jiggler.accessibility import check_accessibility
from jiggler.state import State


def _worker_command(min_interval: int, max_interval: int) -> list[str]:
    """Resolve the command used to spawn the background worker.

    Preference order:
      1. ``jiggler-worker`` from ``PATH`` (the entry point installed by uv).
      2. ``python -m jiggler.worker`` — fallback for ``uv run`` from a checkout.
    """
    bin_path = shutil.which("jiggler-worker")
    head = [bin_path] if bin_path else [sys.executable, "-m", "jiggler.worker"]
    return [*head, "--min", str(min_interval), "--max", str(max_interval)]


def _spawn_detached(cmd: list[str]) -> subprocess.Popen[bytes]:
    return subprocess.Popen(
        cmd,
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )


def start(
    state: State,
    console: Console,
    *,
    min_interval: int = 45,
    max_interval: int = 75,
) -> int:
    if min_interval < 1:
        console.print("[red]jiggler: --min должен быть ≥ 1[/red]")
        return 2
    if max_interval < min_interval:
        console.print("[red]jiggler: --max должен быть не меньше --min[/red]")
        return 2

    if _state.is_running(state):
        worker = _state.read_pid(state.worker_pid)
        console.print(f"[yellow]jiggler:[/yellow] уже запущен (pid {worker})")
        return 0

    if not check_accessibility(console):
        return 1

    caffeinate = _spawn_detached(["caffeinate", "-dimsu"])
    _state.write_pid(state.caffeinate_pid, caffeinate.pid)

    worker = _spawn_detached(_worker_command(min_interval, max_interval))
    _state.write_pid(state.worker_pid, worker.pid)

    _state.write_started_at(state)

    body = Text()
    body.append("caffeinate=", style="dim")
    body.append(str(caffeinate.pid), style="bold cyan")
    body.append("  worker=", style="dim")
    body.append(str(worker.pid), style="bold cyan")
    body.append("\nинтервал ", style="dim")
    body.append(f"{min_interval}–{max_interval} с", style="bold")
    console.print(Panel(body, title="[green]jiggler: запущен[/green]", border_style="green"))
    return 0


def _kill_pid(path: Path) -> bool:
    pid = _state.read_pid(path)
    if pid is None:
        return False
    try:
        os.kill(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return False
    return True


def stop(state: State, console: Console) -> int:
    stopped_any = False
    for path in (state.worker_pid, state.caffeinate_pid):
        if _kill_pid(path):
            stopped_any = True
    _state.clear(state)
    if stopped_any:
        console.print("[green]jiggler: остановлен[/green]")
    else:
        console.print("[yellow]jiggler: не был запущен[/yellow]")
    return 0


def status(state: State, console: Console) -> int:
    if not _state.is_running(state):
        console.print("[dim]jiggler: остановлен[/dim]")
        return 0

    started = _state.read_started_at(state) or time.time()
    elapsed = max(0, int(time.time() - started))
    worker = _state.read_pid(state.worker_pid)

    body = Text()
    body.append(f"uptime {elapsed // 60}м {elapsed % 60:02d}с\n", style="bold")
    body.append("worker pid ", style="dim")
    body.append(str(worker), style="bold cyan")
    console.print(Panel(body, title="[green]jiggler: запущен[/green]", border_style="green"))
    return 0


def toggle(
    state: State,
    console: Console,
    *,
    min_interval: int = 45,
    max_interval: int = 75,
) -> int:
    if _state.is_running(state):
        return stop(state, console)
    return start(state, console, min_interval=min_interval, max_interval=max_interval)
