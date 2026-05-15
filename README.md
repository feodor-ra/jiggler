# jiggler

Питон-порт zsh-утилиты `afk`. Держит Mac «активным», когда отходишь от компьютера:
запускает `caffeinate -dimsu`, а параллельно — фоновый воркер, который каждые
45–75 секунд (диапазон настраивается) жмёт клавишу `fn` через AppleScript.

CLI на [Typer](https://typer.tiangolo.com/) с автокомплитом, вывод оформлен
через [Rich](https://rich.readthedocs.io/).

> macOS only — внутри используется `caffeinate` и `osascript`.

## Установка

Основной способ — через `uv tool` напрямую из этого репозитория:

```sh
uv tool install git+https://github.com/feodor-ra/jiggler.git
```

После установки в PATH появятся `jiggler` и `jiggler-worker`.

Обновление:

```sh
uv tool upgrade jiggler
```

Перед первым запуском выдайте терминалу права в
**System Settings → Privacy & Security → Accessibility** — иначе AppleScript
не сможет нажимать клавишу.

## Автокомплит

```sh
jiggler --install-completion zsh
```

Перезапустите шелл и проверьте `jiggler <Tab>`.

## Использование

```sh
jiggler                  # toggle (по умолчанию)
jiggler start            # старт с дефолтным интервалом 45–75 с
jiggler start --min 30 --max 60
jiggler status
jiggler stop
```

Состояние хранится в `$TMPDIR`: `jiggler-caffeinate.pid`,
`jiggler-worker.pid`, `jiggler-started-at`.

## Разработка

```sh
uv sync
uv run jiggler status
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## Лицензия

MIT.
