# lute documentation

`lute` provides lightweight logging configuration (`RichHandler` console output
and managed file handlers), structured log message formatting (`LogMsg`),
value/callsite diagnostic helpers, and a minimal warning filter helper.

It is the base local package in `python_packages`: it has **no** dependencies on
other local packages (both `pyqi` and `noxl` depend on `lute`).

## Guides

- [Logger configuration and file management](logging.md) — `LogManager`, `LogLevel`, `get_logger`, `attach_file_handler`
- [Structured messages, diagnostics, and warnings](messages-and-diagnostics.md) — `LogMsg`, `bad_arg`, `annotate`, `resolve_type_text`, `callsite`, `get_frame`, indentation helpers, `WarningManager`
- [Architecture Decision Records](adr/README.md) — ADRs stored under `docs/adr/`

These guides reflect the current source code, including known behavioral quirks
and limitations.

## Installation with `uv`

`lute` requires Python 3.11+ and depends only on `rich>=15.0.0`.

In a consuming project's `pyproject.toml`, declare `lute` in
`[project].dependencies` and point `[tool.uv.sources]` at the local checkout:

```toml
[project]
requires-python = ">=3.11"
dependencies = [
    "lute",
]

[tool.uv.sources]
lute = { path = "C:/Users/GARWOAN1/dev/python_packages/lute", editable = true }
```

Use a relative path (such as `../lute`) when the consuming package lives as a
sibling under `python_packages/`. After updating `pyproject.toml`, run:

```powershell
uv sync
```

## Public API and imports

[`lute/__init__.py`](../src/lute/__init__.py) star-imports `.config`,
`.message`, `._warnings`, and `.utils`. All non-underscore symbols are available
directly from the top-level package as well as from their defining submodules:

```python
import lute
from lute import LogLevel, LogManager, LogMsg, attach_file_handler, get_logger
```

| Submodule | Primary public symbols |
| --- | --- |
| `lute.config` | `StrPath`, `LogManager`, `LogLevel`, `DEFAULT_MESSAGE_FORMAT`, `DEFAULT_DATE_FORMAT`, `DEFAULT_RICH_KWARGS`, `get_logger`, `attach_file_handler` |
| `lute.message` | `LogMsg`, `bad_arg` |
| `lute.utils` | `annotate`, `resolve_type_text`, `callsite`, `get_frame`, `indented_line`, `count_leading_spaces`, `count_leading_char`, `INDENT_LOG_LINE`, `SPACES_PER_INDENT`, `SIMPLE_INDENT` |
| `lute._warnings` | `WarningManager`, `WarningAction`, `WarningFilters` |

## Quick start

```python
from pathlib import Path
from lute import LogLevel, LogManager, LogMsg, get_logger

# Optional: redirect relative log file paths away from the default ./logs directory.
LogManager.set_outdir(Path("output/logs"))
LogManager.register_alias("run", "app.log")

logger = get_logger(__file__, level=LogLevel.INFO, file="run")
logger.info(LogMsg("Pipeline started", stage="extract", rows=120))

try:
    1 / 0
except ZeroDivisionError as exc:
    logger.error(LogMsg.err(exc, "stage: transform", _traceback_limit=3, attempt=1))
```

## Notes and limitations

- `pyproject.toml` declares `[project.scripts] lute = "lute:main"`, but
  `lute/__init__.py` does not currently define `main`; treat `lute` as a library
  package only.
- `lute` currently has no automated test suite directory.
- Because submodules do not define `__all__`, `from lute import *` also pulls in
  imported stdlib/typing names from those modules; prefer explicit imports.
