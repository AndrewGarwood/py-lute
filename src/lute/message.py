"""
*`@file`* `message`
- inspired by: [logging-cookbook](https://docs.python.org/3/howto/logging-cookbook.html#implementing-structured-logging)
"""
from pathlib import Path
import traceback
from typing import (Any, Literal, TypeVar)
import re

from .utils import (
    SPACES_PER_INDENT, 
    indented_line, 
    count_leading_spaces, 
    annotate, 
    resolve_type_text,
    callsite as _callsite
)

E = TypeVar("E", bound=BaseException)

def bad_arg(value: Any, name: str, reason: str, *expected: str | type):
    return (
        f"{reason} for '{name}'",
        f"expected: {' | '.join(resolve_type_text(x) for x in expected)}",
        f"received: {annotate(value)}"
    )

class LogMsg():
    _messages: list[str]
    _sep: str
    kwargs: dict[str, Any]
    def __init__(
        self, 
        *message: str | Any, 
        _sep: str | None=None, 
        **kwargs
    ):
        self._messages = [str(m) for m in message if m is not None]
        if (not _sep):
            head = self._messages[0] if self._messages else ""
            num_spaces = count_leading_spaces(head) if head else 0
            head_indent_count = num_spaces // SPACES_PER_INDENT if num_spaces > SPACES_PER_INDENT else 0
            _sep = indented_line(head_indent_count) #  + _body_offset_indents
        self._sep = _sep
        self.kwargs = kwargs
    
    @classmethod
    def bad_arg(
        cls,
        value: Any, 
        name: str, 
        /, 
        reason: str, 
        *expected: str | type
    ):
        # return cls(*bad_arg(value, name, reason, *expected))
        _expected = tuple(
            x if isinstance(x, str) 
            else str(x.__name__) if hasattr(x, "__name__") 
            else str(x) 
            for x in expected
        )
        return cls(
            f"Bad argument for '{name}': {reason}",
            expected=' | '.join(_expected),
            received=annotate(value)
        )
    
    @property
    def message(self) -> str:
        return self._sep.join(self._messages)
    
    @classmethod
    def err(
        cls, 
        error: BaseException, 
        *args, 
        _traceback_limit: int=0, 
        **kwargs
    ):
        _args: list[str] = []
        _kwargs: dict[str, Any] = {}
        if (_traceback_limit > 0):
            kwargs["traceback"] = "".join(
                traceback.TracebackException.from_exception(error, limit=_traceback_limit).format()
            )
        if ("error" not in kwargs):
            _kwargs["error"] = str(error) # f"({type(error).__name__}) {str(error)}"
        remaining_args: list[str] = []
        for a in args:
            if not isinstance(a, str):
                remaining_args.append(str(a))
                continue
            m = re.match(r"^(?P<key>.+)\s*(:|=)\s+(?P<value>.+)$", a)
            if not m:
                remaining_args.append(a)
                continue
            d = m.groupdict()
            _kwargs.update({d["key"]: d["value"]})

        _kwargs.update(kwargs)
        _args.extend(remaining_args)
        _heading = f"Failed: {type(error)}"
        return cls(_heading, *_args, **_kwargs)
    
    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        if self.message:
            result["message"] = self.message
        for key, value in self.kwargs.items():
            if isinstance(value, LogMsg):
                result[key] = value.to_dict()
            elif isinstance(value, Path):
                result[key] = str(value)
            # elif isinstance(value, (date, datetime, time)) -> isoformat()
            else:
                result[key] = value
        return result
    
    def _format(self, pad_spaces: int = 0) -> str:
        pad = " " * pad_spaces
        lines = [self.message] #INDENT_LOG_LINE.split(self.message) if INDENT_LOG_LINE in self.message else [self.message]
        for key, value in self.kwargs.items():
            if hasattr(value, "_format"):
                lines.append(f"{pad}{key}:")
                lines.append(value._format(pad_spaces))
            else:
                lines.append(f"{pad}{key}: {str(value)}")
        return indented_line(1).join(lines)
    
    def __repr__(self): return self.__str__()

    def __str__(self): return self._format()

    @staticmethod
    def callsite(
        depth: int=1, 
        *info: Any,
        include_lineno: bool=False,
        file_info: Literal['name', 'stem', 'full']='stem',
        _sep: str="."
    ):
        return _callsite(
            depth, 
            *info, 
            include_lineno=include_lineno, 
            file_info=file_info, 
            _sep=_sep
        )


__all__ = ["bad_arg", "LogMsg"]