"""Where we keep the on-disk state for a running afk session."""

import os
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class State:
    """Paths to the three on-disk state files."""

    caffeinate_pid: Path
    worker_pid: Path
    started_at: Path

    @classmethod
    def default(cls) -> "State":
        """Build the default state pointing into ``$TMPDIR`` (or ``/tmp``)."""
        tmp = Path(os.environ.get("TMPDIR", "/tmp"))
        return cls(
            caffeinate_pid=tmp / "jiggler-caffeinate.pid",
            worker_pid=tmp / "jiggler-worker.pid",
            started_at=tmp / "jiggler-started-at",
        )


def read_pid(path: Path) -> int | None:
    """Return the pid stored in ``path``, or ``None`` if file is missing/invalid."""
    try:
        raw = path.read_text().strip()
    except FileNotFoundError:
        return None
    try:
        pid = int(raw)
    except ValueError:
        return None
    return pid if pid > 0 else None


def write_pid(path: Path, pid: int) -> None:
    path.write_text(f"{pid}\n")


def pid_alive(pid: int) -> bool:
    """Return ``True`` if a process with ``pid`` exists (akin to ``kill -0``)."""
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def is_running(state: State) -> bool:
    """Whether the jiggle worker is currently running."""
    pid = read_pid(state.worker_pid)
    return pid is not None and pid_alive(pid)


def read_started_at(state: State) -> float | None:
    try:
        raw = state.started_at.read_text().strip()
    except FileNotFoundError:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def write_started_at(state: State, when: float | None = None) -> None:
    moment = time.time() if when is None else when
    state.started_at.write_text(f"{int(moment)}\n")


def clear(state: State) -> None:
    """Remove all three state files (idempotent)."""
    for path in (state.caffeinate_pid, state.worker_pid, state.started_at):
        path.unlink(missing_ok=True)
