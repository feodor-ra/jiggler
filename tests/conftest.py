"""Shared pytest fixtures."""

import io
from pathlib import Path

import pytest
from rich.console import Console

from jiggler.state import State


@pytest.fixture
def state(tmp_path: Path) -> State:
    """`State` pointing into the per-test ``tmp_path`` (no real ``$TMPDIR`` touched)."""
    return State(
        caffeinate_pid=tmp_path / "afk-caffeinate.pid",
        worker_pid=tmp_path / "afk-jiggler.pid",
        started_at=tmp_path / "afk-started-at",
    )


@pytest.fixture
def console_buf() -> io.StringIO:
    return io.StringIO()


@pytest.fixture
def console(console_buf: io.StringIO) -> Console:
    return Console(
        file=console_buf,
        force_terminal=False,
        no_color=True,
        width=120,
    )
