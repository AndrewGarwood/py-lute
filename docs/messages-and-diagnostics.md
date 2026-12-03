# Structured messages, diagnostics, and warnings

Sources:
- [`src/lute/message.py`](../src/lute/message.py)
- [`src/lute/utils.py`](../src/lute/utils.py)
- [`src/lute/_warnings.py`](../src/lute/_warnings.py)

All public symbols below are re-exported from top-level `lute`.

## Structured log messages (`LogMsg`)

`LogMsg` packages a multi-line message and arbitrary key/value context into an
object whose `__str__()` formats cleanly for stdlib `logging` (so formatting
only happens if the log level is enabled) and whose `.to_dict()` exports a
plain dictionary.

```python
class LogMsg:
    def __init__(self, *message: str | Any, _sep: Optional[str] = None, **kwargs)
    @property
    def message(self) -> str
    @classmethod
    def bad_arg(cls, value: Any, name: str, /, reason: str, *expected: str | type) -> LogMsg
    @classmethod
    def err(cls, error: BaseException, *args, _traceback_limit: int = 0, **kwargs) -> LogMsg
    def to_dict(self) -> dict[str, Any]
```

### Construction and formatting

- Positional arguments in `*message` are filtered to skip `None` and converted
  with `str(m)`.
- When `_sep` is omitted or falsy, `LogMsg` inspects leading spaces on the first
  message line and joins positional messages with `indented_line(head_indent_count)`.
- `str(msg)` (and `repr(msg)`) joins `self.message` and each `key: value` pair
  with `indented_line(1)` (`"\n    "`).
- Nested objects implementing `_format` (such as another `LogMsg`) are rendered
  recursively under `key:`.

```python
from lute import LogMsg

msg = LogMsg(
    "Export finished",
    output=Path("C:/out/report.xlsx"),
    rows=420,
    detail=LogMsg("Summary", skipped=2),
)
logger.info(msg)
```

### `LogMsg.bad_arg` and `bad_arg`

```python
LogMsg.bad_arg(value, name, /, reason, *expected) -> LogMsg
bad_arg(value, name, reason, *expected) -> tuple[str, str, str]
```

- `LogMsg.bad_arg` creates a `LogMsg` with heading
  `"Bad argument for '<name>': <reason>"` and structured fields
  `expected` (`" | "`-joined type names/strings) and `received=annotate(value)`.
  Note `value` and `name` are positional-only (`/`).
- Standalone `bad_arg(...)` returns a 3-tuple of strings:
  `("<reason> for '<name>'", "expected: ...", "received: ...")` using
  `resolve_type_text` for `expected`.

```python
logger.error(LogMsg.bad_arg(raw_limit, "limit", "must be positive", int))
```

### `LogMsg.err`

```python
LogMsg.err(error: BaseException, *args, _traceback_limit: int = 0, **kwargs) -> LogMsg
```

Standard convention across `pyqi`, `noxl`, and `resin` for logging caught
exceptions:

- Sets heading to `f"Failed: {type(error)}"`.
- Populates `error=str(error)` unless `"error"` is explicitly passed in `kwargs`.
- When `_traceback_limit > 0`, adds `traceback` formatted via
  `traceback.TracebackException.from_exception(error, limit=_traceback_limit).format()`.
- Any positional `str` argument matching
  `r"^(?P<key>.+)\s*(:|=)\s+(?P<value>.+)$"` (note the required whitespace
  **after** `:` or `=`) is parsed into `kwargs`; explicit `**kwargs` take
  precedence over parsed positional strings. Non-matching positional args stay
  in the message body.

```python
try:
    load_workbook(path)
except Exception as exc:
    logger.error(LogMsg.err(exc, "step: open", _traceback_limit=5, path=path))
```

### `LogMsg.to_dict()`

Returns a `dict[str, Any]` containing `"message"` (omitted if empty) plus all
`kwargs`. Nested `LogMsg` values are recursively converted via `.to_dict()`, and
`Path` values are converted via `str()`. Other value types (including dates or
custom objects) are left as-is.

## Diagnostic and formatting utilities (`lute.utils`)

### Value and type annotation

```python
annotate(
    value: Any,
    /,
    sample_size: int = 4,
    placeholder: str = "Unknown",
    square_brackets: bool = False,
) -> str

resolve_type_text(x: str | type, /) -> str
```

`annotate` produces a compact, log-safe representation of a value and its type:

| Input kind | Output format (`square_brackets=False`) |
| --- | --- |
| `type` object | `<QualName>` |
| `None` | `None <NoneType>` |
| `BaseException` | `<ExcType> <str(exc)>` |
| Python function (`type(v).__name__ == "function"`) | `<qualname> <function>\n > function argspec: FullArgSpec(...)` |
| `date` / `datetime` / `time` | `<isoformat> <type>` |
| `Path` / `PurePath` | `'<path>' <type>` (keeps last 128 chars prefixed with `'. . .'` when longer) |
| `int` / `float` / `bool` | `<value> <type>` |
| `str` / `bytes` / `bytearray` | `'<prefix>' <type>(<len>)` (truncates after 128 chars with `'. . .'`) |
| `Mapping` | `<type><KTypes, VTypes>(<len>)` |
| Other `Collection` / `Iterable` | `<type><ElemTypes>(<len>)` |
| Non-collection object | `{'name': ..., '__name__': ...} <type>` if either attribute is truthy, else `<type>` |

- Pass `square_brackets=True` to use `[...]` instead of `<...>` (useful when
  output passes through Rich markup or angle-bracket-sensitive sinks).
- For non-empty `Mapping` and `Collection` inputs, `sample_size` is clamped via
  `min(abs(sample_size), len(value), 8)` and distinct element type names are
  collected deterministically in encounter order.
- `resolve_type_text` formats `type` objects, strings, and typing aliases
  (`UnionType`, `_UnionGenericAlias`, `_LiteralGenericAlias`, `_GenericAlias`)
  into readable strings, stripping a leading `"typing."` prefix.

### Stack frame and callsite helpers

```python
get_frame(depth: int = 1, /) -> FrameType | str

callsite(
    depth: int = 1,
    *info: Any,
    include_lineno: bool = False,
    file_info: Literal["name", "stem", "full"] = "stem",
    _sep: str = ".",
) -> str
```

- `depth = 1` inspects the direct caller of `get_frame` / `callsite`; increase
  `depth` to walk further up the call stack.
- `callsite` returns `"[<file><_sep><Class.func or func>(<info>)]"` (or
  `"[<file>:<lineno><_sep><Class.func or func>(<info>)]"` when
  `include_lineno=True`). It detects `self` or a class `cls` in the target
  frame's locals.
- Both helpers use `sys._getframe`, which carries frame-inspection overhead;
  avoid calling them in hot inner loops.

### Indentation helpers and constants

| Symbol | Value / signature | Description |
| --- | --- | --- |
| `SPACES_PER_INDENT` | `4` | Spaces per indentation level |
| `INDENT_LOG_LINE` | `"\n\t • "` | Bullet-indented log line separator |
| `SIMPLE_INDENT` | `"    > "` | 4-space arrow prefix |
| `indented_line` | `(indent_count: int = 1, /) -> str` | Returns `"\n" + " " * (4 * indent_count)` |
| `count_leading_spaces` | `(s: str, /) -> int` | Counts leading ASCII spaces |
| `count_leading_char` | `(s: str, /, char: str) -> int` | Counts leading occurrences of `char` |

## Warning suppression (`WarningManager`)

Source: [`src/lute/_warnings.py`](../src/lute/_warnings.py).

```python
WarningAction: TypeAlias = Literal["ignore", "once"] | str

class WarningManager:
    filters: WarningFilters  # class-level property (accessible on class or instance)

    @classmethod
    def ignore(cls, *message: str) -> None
    @classmethod
    def once(cls, *message: str) -> None
    @classmethod
    def clear(cls, *action: WarningAction) -> None
    @classmethod
    def remove_filter(cls, action: WarningAction, *message: str) -> None
```

- `WarningManager.ignore(*message)` and `WarningManager.once(*message)` register
  each regex pattern with `warnings.filterwarnings(action, message=s)` globally
  and record it in `WarningManager.filters[action]`.
- `WarningManager.remove_filter(action, *message)` removes the specified tracked
  patterns from both `WarningManager.filters[action]` and Python's
  `warnings.filters`.
- `WarningManager.clear(*action)` removes all tracked filters for the specified
  action(s) (or all actions when called with 0 arguments) from both
  `WarningManager.filters` and Python's `warnings.filters`.
- `WarningManager.filters` is accessible directly on the class (as well as on
  instances).
- For scoped, thread-local, or strictly temporary warning suppression, stdlib
  `warnings.catch_warnings()` remains recommended.
