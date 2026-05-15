"""Accessibility (osascript / System Events) preflight check."""

import subprocess

from rich.console import Console

_PROBE_SCRIPT = 'tell application "System Events" to key code 63'


def check_accessibility(console: Console) -> bool:
    """Run a no-op AppleScript probe.

    Returns ``True`` if osascript succeeded, otherwise prints the same
    instructions as the zsh original and returns ``False``.
    """
    result = subprocess.run(
        ["osascript", "-e", _PROBE_SCRIPT],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return True

    err = (result.stderr or result.stdout or "").strip() or "<нет вывода>"
    console.print(
        "[bold red]jiggler:[/bold red] не удалось отправить событие через System Events:",
        style="red",
        highlight=False,
    )
    console.print(f"    {err}", highlight=False)
    console.print()
    console.print("Включи [bold]Accessibility[/bold] для терминала:")
    console.print(
        "  [dim]System Settings → Privacy & Security → Accessibility → добавь приложение.[/dim]"
    )
    return False
