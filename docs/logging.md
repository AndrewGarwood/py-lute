# Logger configuration and file management

Source: [`src/lute/config.py`](../src/lute/config.py). All public symbols are
re-exported from top-level `lute`.

## Types and constants

```python
StrPath: TypeAlias = str | Path
DEFAULT_MESSAGE_FORMAT = "[%(name)s.%(funcName)s] %(message)s"
DEFAULT_DATE_FORMAT = "[%X]"
DEFAULT_RICH_KWARGS: dict[str, Any] = {
    "rich_tracebacks": True,
    "show_path": False,
    "tracebacks_show_locals": False,
}
```

### `LogLevel`

`LogLevel(IntEnum)` mirrors stdlib `logging` numeric levels:

| Member | Value | Notes |
| --- | --- | --- |
| `CRITICAL` / `FATAL` | `50` | `FATAL` is an alias for `CRITICAL` |
| `ERROR` | `40` | |
| `WARNING` / `WARN` | `30` | `WARN` is an alias for `WARNING` |
| `INFO` | `20` | |
| `DEBUG` | `10` | Default level in `get_logger` and `attach_file_handler` |
| `NOTSET` | `0` | |

## `LogManager`

`LogManager` holds process-global class state for resolving relative log file
paths and logical log aliases. Do not instantiate it; call its class methods.

```python
LogManager.set_outdir(path: StrPath, /) -> None
LogManager.register_alias(key: str, relative_path: StrPath, /) -> None
LogManager.resolve_path(target: StrPath, /) -> Path
```

- **Default output root**: `_outdir = Path("logs")` (relative to the current
  working directory).
- **Alias lookup**: if `target` is a `str` matching a registered key in
  `_file_registry`, `resolve_path` substitutes the registered `Path`. Passing a
  `Path` bypasses alias lookup.
- **Absolute vs relative**:
  - If the resolved target `is_absolute()`, `resolve_path` creates missing
    parent directories (`mkdir(parents=True, exist_ok=True)`) and returns it.
  - If relative, `resolve_path` joins `cls._outdir / rel_path`, creates missing
    parent directories, and returns the path.

```python
from lute import LogManager

LogManager.set_outdir("var/logs")
LogManager.register_alias("errors", "daily/errors.log")
log_path = LogManager.resolve_path("errors")  # -> Path("var/logs/daily/errors.log")
```

## `get_logger`

```python
def get_logger(
    name: StrPath,
    /,
    level: LogLevel = LogLevel.DEBUG,
    file: Optional[StrPath] = None,
    console: bool = True,
    fmt: str = DEFAULT_MESSAGE_FORMAT,
    datefmt: str = DEFAULT_DATE_FORMAT,
    use_existing: bool = True,
    rich_kwargs: Optional[dict[str, Any]] = None,
    name_depth: Optional[int] = None,
    propagate: bool = True,
) -> logging.Logger
```

Creates or retrieves a stdlib `logging.Logger` configured with an optional
`rich.logging.RichHandler` and an optional UTF-8 `logging.FileHandler` (opened
in append mode `'a'`).

### Logger name resolution (`name` and `name_depth`)

`get_logger` derives the logger name via `_resolve_logger_name(name, depth=(name_depth or 0))`:

- `depth <= 0` (the default):
  - Plain or dotted logger names (such as `__name__` like `"pkg.sub.mod"` or
    `"LockManager"`, with no path separators and not ending in
    `.py`/`.pyw`/`.pyi`) are preserved verbatim.
  - File paths (`__file__`, `Path(...)`, or `.py`/`.pyw`/`.pyi` filenames)
    return `Path(name).stem` (e.g., `C:\app\reports\main.py` -> `"main"`).
- `depth >= 1`: returns `ancestor.name or ancestor.drive or ancestor.anchor`
  from `Path(name).parents[min(depth, len(parents)) - 1]` (1 = parent folder,
  2 = grandparent, etc., clamped to drive/anchor root such as `"C:"` on Windows
  rather than falling back to root logger `""`).

### Handler behavior and notes

- **Existing loggers (`use_existing=True`)**: updates `logger.setLevel(level)`
  and `logger.propagate = propagate`. If `logger.hasHandlers()` is true, returns
  `logger` immediately without modifying handlers (even if `file` or `console`
  differs from the initial call).
- **Replacing handlers (`use_existing=False`)**: iterates over a snapshot
  (`list(logger.handlers)`), removing and closing all existing handlers cleanly
  before attaching new ones.
- **`rich_kwargs`**: defaults to a fresh copy of `DEFAULT_RICH_KWARGS` when
  `None`.
- **Propagation**: defaults to `propagate=True` (matching stdlib `logging` and
  test capture helpers like `unittest.TestCase.assertLogs`). Pass
  `propagate=False` if the root logger also has handlers and you want to prevent
  duplicate output.

## `attach_file_handler`

```python
def attach_file_handler(
    logger: logging.Logger,
    path: StrPath,
    /,
    level: LogLevel = LogLevel.DEBUG,
    fmt: str = DEFAULT_MESSAGE_FORMAT,
    datefmt: str = DEFAULT_DATE_FORMAT,
    mode: Literal["a", "w"] = "a",
    require_singular: bool = True,
    strict: bool = True,
) -> None
```

Attaches a UTF-8 `logging.FileHandler` resolved through
`LogManager.resolve_path(path)` to an existing `logging.Logger`.

| `strict` | `require_singular` | Behavior when `logger` already has a `FileHandler` |
| --- | --- | --- |
| `True` | any | Raises `RuntimeError(f"logger {logger.name} already has file handler")` |
| `False` | `True` | Removes existing `FileHandler`(s) before adding the new one |
| `False` | `False` | Keeps existing file handler(s) and appends another |

Non-file handlers (such as `RichHandler`) are left untouched. When replacing
existing `FileHandler` instances (`strict=False, require_singular=True`), all
existing file handlers are removed and closed via a snapshot (`list(logger.handlers)`).

```python
from lute import LogLevel, attach_file_handler, get_logger

logger = get_logger("pipeline", console=True)
attach_file_handler(logger, "pipeline.log", level=LogLevel.INFO, mode="w")
```
