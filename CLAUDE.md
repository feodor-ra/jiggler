# CLAUDE.md

Заметки для Claude Code (и людей) о том, как работать с этим репозиторием.

## Что это

Python-порт zsh-утилиты `afk`: `caffeinate -dimsu` + фоновый воркер, который
периодически (45–75 с, диапазон настраивается флагами) жмёт fn через
`osascript`. macOS-only.

## Стек

- **uv** — менеджер зависимостей и виртуального окружения. Версия Python
  закреплена в `.python-version`.
- **Typer** — CLI (Typer-app `jiggler.cli:app` для основной утилиты и
  `jiggler.worker:app` для воркера). Автокомплит — через
  `jiggler --install-completion`.
- **Rich** — оформление вывода (panel'ы, цвета).
- **pytest** + **pytest-mock** — тесты. Никаких реальных `osascript`,
  `caffeinate`, `time.sleep` в сьюте — всё мокается.
- **ruff** — lint и formatting.

## Архитектура

```
src/jiggler/
├── cli.py             — Typer CLI: start/stop/status/toggle, дефолт toggle через callback
├── supervisor.py      — start/stop/status/toggle поверх state + accessibility
├── worker.py          — отдельный Typer-app, цикл osascript + sleep, SIGTERM-aware
├── state.py           — State (dataclass) + чистые функции для pid/started-at файлов
└── accessibility.py   — preflight через osascript, печатает инструкцию при отказе
```

Два entry-point'а в `pyproject.toml`:

- `jiggler` → `jiggler.cli:app`
- `jiggler-worker` → `jiggler.worker:app`

`supervisor.start` спавнит воркер через `shutil.which("jiggler-worker")` и
фолбэк на `[sys.executable, "-m", "jiggler.worker"]` — работает и под
`uv tool install`, и под `uv run` из чекаута.

## Команды

```sh
# Разработка
uv sync
uv run jiggler status
uv run pytest
uv run ruff check .
uv run ruff format .

# Установка как инструмент
uv tool install git+https://github.com/feodor-ra/jiggler.git
uv tool upgrade jiggler

# Автокомплит после установки
jiggler --install-completion zsh
```

## Состояние

Три файла в `$TMPDIR` (или `/tmp`):

- `jiggler-caffeinate.pid` — pid фонового `caffeinate -dimsu`
- `jiggler-worker.pid` — pid воркера
- `jiggler-started-at` — unix-таймстемп старта (для `status` uptime)

`State.default()` читает `TMPDIR` через `os.environ` — переопределяется в
тестах через `monkeypatch.setenv` (см. `tests/conftest.py`).

## Соглашения по коду

- **src-layout**, type hints везде, `pathlib.Path` вместо `os.path`.
- `subprocess` без `shell=True`, аргументы списком.
- Вывод в терминал — только через инжектируемый `rich.console.Console`,
  никаких `print`. В тестах в Console передаётся `io.StringIO`.
- Воркер обрабатывает SIGTERM/SIGINT через `signal.signal`, флаг
  `_LoopState.should_exit` — петля `_run_loop` отдельно от `main` ради
  тестируемости.
- Русский текст в выводе/строках — намеренно, RUF001/002/003 отключены.

## Коммиты

Conventional Commits (`feat:`, `fix:`, `chore:`, …).
