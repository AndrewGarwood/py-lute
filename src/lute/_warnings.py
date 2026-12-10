"""
*`@file`* `_warnings`

`WarningManager`
"""
import re
from typing import (Any, Literal, TypeAlias, TypedDict) # Callable, Generic, TypeVar, 
import warnings

WarningAction: TypeAlias = Literal['ignore', 'once'] | str

# _R = TypeVar("_R")
# class _ClassProperty(Generic[_R]):
#     def __init__(self, func: Callable[[type[Any]], _R]) -> None:
#         self._func = func
#     def __get__(self, instance: Any, owner: type[Any]) -> _R:
#         return self._func(owner)


class WarningFilters(TypedDict): # Record<WarningReaction, Any> , total=False
    ignore: set[str]
    once: set[str]

class WarningManager():
    """
    ```
    @classmethod def filters() -> WarningFilters # Record<str, set[str]>
    @classmethod def ignore(cls, *message: str)
    @classmethod def once(cls, *message: str)
    @classmethod def clear(cls, *action: WarningAction)
    @classmethod def remove_filter(cls, action: WarningAction, *message: str)
    ```
    """
    _filters: WarningFilters = WarningFilters(ignore=set(), once=set())

    @classmethod
    def _remove_from_warnings(cls, action: str, messages: set[str]) -> None:
        if not messages:
            return
        def _matches(entry: tuple[Any, ...]) -> bool:
            if entry[0] != action or entry[2] is not Warning or entry[3] is not None or entry[4] != 0:
                return False
            msg_entry = entry[1]
            if msg_entry is None:
                return "" in messages
            return isinstance(msg_entry, re.Pattern) and msg_entry.pattern in messages

        warnings.filters = [entry for entry in warnings.filters if not _matches(entry)]

    @classmethod
    def ignore(cls, *message: str) -> None:
        for s in message:
            warnings.filterwarnings('ignore', message=s)
            cls._filters['ignore'].add(s)

    @classmethod
    def once(cls, *message: str) -> None:
        for s in message:
            warnings.filterwarnings('once', message=s)
            cls._filters['once'].add(s)

    @classmethod
    def clear(cls, *action: WarningAction) -> None:
        """ `0` args → clear all tracked filters from both `WarningManager` and `warnings.filters`. """
        targets = action if action else tuple(cls._filters.keys())
        for a in targets:
            if a in cls._filters:
                tracked = set(cls._filters[a])
                cls._remove_from_warnings(a, tracked)
                cls._filters[a].clear()

    @classmethod
    def remove_filter(cls, action: WarningAction, *message: str) -> None:
        if action not in cls._filters:
            return
        to_remove = {s for s in message if s in cls._filters[action]}
        if not to_remove:
            return
        cls._remove_from_warnings(action, to_remove)
        cls._filters[action].difference_update(to_remove)

    @classmethod
    def filters(cls) -> WarningFilters:
        return cls._filters

__all__ = ["WarningManager", "WarningAction", "WarningFilters"]