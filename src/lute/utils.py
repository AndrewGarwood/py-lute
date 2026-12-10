"""
*`@file`* `utils`
"""
from pathlib import (Path, PurePath)
from datetime import (datetime, date, time)
from collections.abc import Collection, Mapping
from typing import (Any, Iterable, Literal, Optional)
import sys, inspect


INDENT_LOG_LINE = f'\n\t • '
""" = `'\\n\\t • '` """
SPACES_PER_INDENT = 4
SIMPLE_INDENT = (" " * SPACES_PER_INDENT) + "> "

def indented_line(indent_count: int=1, /):
    return "\n" + " " * (SPACES_PER_INDENT * indent_count)

def count_leading_spaces(s: str, /) -> int:
    return count_leading_char(s, char=" ")

def count_leading_char(s: str, /, char: str) -> int:
    return len(s) - len(s.lstrip(char))


def get_frame(depth: int=1, /): # sys._getframe is expensive/slow, so maybe I shouldn't use this...
    """
    get stack frame at specified depth using `sys._getframe`
    - e.g. `depth = 1` → the direct caller of `get_frame`
    """
    try: return sys._getframe(depth)
    except Exception as e: return f"<unknown frame>({depth=}) _getframe error: {e}"

def callsite(
    depth: int=1, 
    *info: Any,
    include_lineno: bool=False,
    file_info: Literal['name', 'stem', 'full']='stem',
    _sep: str="."
):
    """
    *`@returns`* `f"[{_file_info}{_sep}{_func_info}({_caller_detail})]"`
    
    Inspects stack frame at specified depth to build callsite signature using `sys._getframe`
    - e.g. `depth = 1` → the direct caller of `callsite` 
    """
    _caller_detail = f' {", ".join(str(x) for x in info)} ' if info else ''
    try: frame = sys._getframe(depth)
    except Exception: return f"<unknown frame>({depth=}, {info=})"
    code = frame.f_code
    func = code.co_name
    path = Path(code.co_filename)
    lineno = frame.f_lineno
    cls_type = (
        type(frame.f_locals["self"]) 
        if "self" in frame.f_locals
        else frame.f_locals["cls"] 
        if ("cls" in frame.f_locals and isinstance(frame.f_locals["cls"], type))
        else None  
    )
    cls_name: Optional[str]= cls_type.__name__ if cls_type else None
    _func_info = f"{cls_name}.{func}" if cls_name else func
    _file_info = (
        getattr(path, file_info, f"<{file_info} unknown>") 
        if file_info in ('name', 'stem') 
        else str(path)
    )
    if include_lineno:
        _file_info = f"{_file_info}:{lineno}"
    return f"[{_file_info}{_sep}{_func_info}({_caller_detail})]"

_SCAN_LIMIT = 8
_MAX_REPR_LEN = 128
def _scan_type(items: Iterable[Any], max_scan: int=4) -> str:
    item_types = list(dict.fromkeys(type(x).__name__ for x in items))
    if not item_types:
        return ""
    if len(item_types) == 1:
        return item_types[0]
    return " | ".join(item_types[:max_scan])

_DETAIL_ATTRS = [
    "name", "__name__", # "id", "type"
]

def annotate(
    value: Any, 
    /, 
    sample_size: int=4, 
    placeholder: str="Unknown", 
    square_brackets: bool=False
) -> str:
    """ 
    *`@param`* `sample_size (uint) 0 <= _SCAN_LIMIT = 8`
        - used when `value` is a `Collection` to sample its elements' types 
    
    *`@returns`* `info (str)`
    - `'{value.__name__} <{type}>'` if `value` is `Callable`
    - `'{value.isoformat()} <{type}>'` if `value` is `(date, datetime, time)`
    - `'{value} <{type}>'` if `value` is `(int, float, bool, None)`
    - `'{value[:_MAX_REPR_LEN]} {type}<{T}>({size})'` if `value` is `(str, bytes, bytearray)`
    - `'{type}'` if `value` is not a `Collection`
    - `'{type}<{K}, {V}>({size})'` if `value` is `Mapping<K, V>`
    - `'{type}<{T}>({size})'` if `value` is `Iterable<T>`
    - `'{type}<{placeholder}>({size})'` otherwise
    """
    left, right = ("[", "]") if square_brackets else ("<", ">")
    if (isinstance(value, type)):
        return f"{left}{value.__qualname__}{right}"
    value_type = type(value)
    value_repr = repr(value)
    _resolved_type_text = resolve_type_text(value_type)
    tname = f"{left}{_resolved_type_text}{right}"
    if value is None: return f"{value} {tname}"
    if (isinstance(value, BaseException)):
        return f"{tname} {str(value)}"
    if (_is_pyqi_stored_function(value, value_repr)):
        return "\n > ".join([
            value_repr,
            f"argspec: {inspect.getfullargspec(value)}"
        ])
    if (value_type.__name__ == "function" ):
        callable_name = getattr(
            value, 
            "__qualname__",
            getattr(value, "__name__", "<anonymous>")
        )
        return "\n > ".join([
            f"{callable_name} {tname}",
            f"function argspec: {inspect.getfullargspec(value)}"
        ])
    if (isinstance(value, (date, datetime, time))):
        return f"{value.isoformat()} {tname}"
    if (isinstance(value, (Path, PurePath))):
        pathstr = str(value)
        size = len(pathstr)
        _repr = (
            pathstr if size <= _MAX_REPR_LEN
            else f". . .{pathstr[size-_MAX_REPR_LEN:]}"
        )
        return f"'{_repr}' {tname}"
    if (isinstance(value, (int, float, bool, type(None)))):
        return f"{value} {tname}"
    if (not isinstance(value, Collection)):
        _detail = {
            k: getattr(value, k, None)
            for k in _DETAIL_ATTRS
        }
        return f"{_detail} {tname}" if any(_detail.values()) else tname
    size = len(value)
    if (isinstance(value, (str, bytes, bytearray))):
        _repr = (
            value if size <= _MAX_REPR_LEN
            else f"{value[:_MAX_REPR_LEN]}. . ."
        )
        return f"'{_repr}' {tname}({size})"
    
    result = "".join([_resolved_type_text, left, "{}", right, f"({size})"])
    if sample_size < 0:
        sample_size = abs(sample_size)
    effective_sample = min(sample_size, size, _SCAN_LIMIT)
    if isinstance(value, Mapping):
        if effective_sample:
            k = _scan_type(value.keys(), effective_sample) or placeholder
            v = _scan_type(value.values(), effective_sample) or placeholder
        else:
            k, v = placeholder, placeholder
        return result.format(f"{k}, {v}")
    if isinstance(value, Iterable):
        if not effective_sample:
            return result.format(placeholder)
        return result.format(_scan_type(value, effective_sample))
    return result.format(placeholder)

_PYQI_FUNCTION_CLASS_NAMES = ("Partial", "Deferred")
def _is_pyqi_stored_function(value: Any,/, _repr: str | None=None) -> bool: # pyqi.Function
    _repr = _repr or repr(value)
    return callable(value) and any(_repr.startswith(x) for x in _PYQI_FUNCTION_CLASS_NAMES)

_TYPE_ALIAS_NAMES = set([
    "UnionType", 
    "_UnionGenericAlias", 
    "_LiteralGenericAlias",
    "_GenericAlias"
])

def resolve_type_text(x: str | type, /) -> str:
    """
    motivation:
    ```
    >>> DesktopBackend: TypeAlias = str | Literal["uia", "win32"]
    >>> getattr(DesktopBackend, "__name__")
    Union
    >>> print(str(DesktopBackend))
    typing.Union[str, typing.Literal['uia', 'win32']] # more informative
    ```
    """
    if (isinstance(x, str)):
        return x
    dunder_name = getattr(x, "__name__", None)
    _type_str = str(x)
    if _type_str.startswith("<class"):
        return x.__name__
    if _type_str.startswith("typing."):
        return _type_str.replace("typing.", "", 1)
    if (dunder_name is None):
        return _type_str
    dunder_name = str(dunder_name)
    return (
        _type_str if dunder_name in _TYPE_ALIAS_NAMES
        else dunder_name
    )