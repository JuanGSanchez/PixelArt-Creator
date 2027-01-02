# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""What a removed pixel becomes (zero Qt, S11). REQ-P2-LOGIC-038, ADR-0081.

A removed place is a pixel an operation takes away without putting another in
its place. In RGBA it becomes transparent. In an indexed drawing it takes the
palette's lowest alpha-0 entry; if there is none, one ``TRANSPARENT`` entry is
added at the end of the palette; if the palette is full, it takes entry 0.

An added entry belongs to the operation's own undo step:
:class:`PaletteEntryCommand` wraps the operation's command for that.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from pixelart_creator.logic import history
from pixelart_creator.logic.color import RGBA, TRANSPARENT
from pixelart_creator.logic.constants import MAX_PALETTE_SIZE
from pixelart_creator.logic.edit_trace import EditTrace
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelValue

__all__ = [
    "RemovedPixelError",
    "transparent_index",
    "removed_value",
    "display_colors",
    "PaletteEntryCommand",
    "carry_added_entry",
]

#: The entry a removed pixel takes when the palette is full and none is
#: transparent: the palette's first colour (the project owner's ruling).
_FULL_PALETTE_INDEX = 0


class RemovedPixelError(ValueError):
    """Raised when an indexed operation needs the rule and has no palette."""


def transparent_index(colors: Sequence[RGBA]) -> Optional[int]:
    """Return the lowest index of an alpha-0 colour, or ``None``."""
    return next((i for i, color in enumerate(colors) if color[3] == 0), None)


def removed_value(mode: ColorMode, palette: Optional[Palette]) -> PixelValue:
    """Return the value a removed pixel takes. Changes nothing.

    In an indexed drawing whose palette has no transparent entry and is not
    full, this is ``len(palette)``: the number the new entry *will* have. The
    caller's command adds the entry (:func:`carry_added_entry`).

    Raises:
        RemovedPixelError: If ``mode`` is indexed and ``palette`` is ``None``.
    """
    if mode is ColorMode.RGBA:
        return TRANSPARENT
    if palette is None:
        raise RemovedPixelError("an indexed drawing needs its palette to remove pixels")
    index = transparent_index(palette.colors())
    if index is not None:
        return index
    if len(palette) < MAX_PALETTE_SIZE:
        return len(palette)
    return _FULL_PALETTE_INDEX


def display_colors(palette: Palette) -> List[RGBA]:
    """Return the colours to paint a not-yet-committed removal with.

    The palette's colours, plus ``TRANSPARENT`` when :func:`removed_value`
    would name an entry that is not there yet. The list is independent of
    ``palette``.
    """
    colors = palette.colors()
    if transparent_index(colors) is None and len(colors) < MAX_PALETTE_SIZE:
        colors.append(TRANSPARENT)
    return colors


class PaletteEntryCommand(history.Command):
    """A pixel command together with the transparent entry it adds.

    :meth:`execute` sets the palette to ``before`` plus one ``TRANSPARENT``
    entry and then runs the inner command; :meth:`undo` reverts the inner
    command and then sets the palette back to ``before``. Both set the palette
    in place, so :meth:`execute` also works when the entry is already there.
    The label and the edit trace are the inner command's.
    """

    __slots__ = ("_inner", "_palette", "_before", "label")

    def __init__(
        self, inner: history.Command, palette: Palette, before: Sequence[RGBA]
    ) -> None:
        """Wrap ``inner``; ``before`` is the palette without the added entry."""
        self._inner = inner
        self._palette = palette
        self._before: Tuple[RGBA, ...] = tuple(before)
        self.label = inner.label

    def execute(self) -> None:
        """Add the entry, then apply the inner command."""
        self._palette.replace((*self._before, TRANSPARENT))
        self._inner.execute()

    def undo(self) -> None:
        """Revert the inner command, then restore the palette."""
        self._inner.undo()
        self._palette.replace(self._before)

    def edit_trace(self) -> Tuple[EditTrace, ...]:
        """Return the inner command's edit trace."""
        return self._inner.edit_trace()


def carry_added_entry(
    command: history.Command,
    palette: Optional[Palette],
    *,
    removed: Optional[PixelValue],
    before: Optional[Sequence[RGBA]] = None,
) -> history.Command:
    """Return ``command``, wrapped if its removed places need a new entry.

    The entry comes exactly when the operation leaves a removed place that takes
    it (ADR-0081 D1). What ``command`` writes is never looked at.

    Args:
        command: The pixel command of the operation.
        palette: The drawing's palette; ``None`` returns ``command`` itself.
        removed: The value the operation's removed places take, or ``None`` when
            it leaves no removed place — **required, no default**.
        before: The palette's colours before the operation, when the entry is
            already in ``palette`` (a stroke adds it while it runs). Defaults
            to the colours ``palette`` holds now.

    Returns:
        A :class:`PaletteEntryCommand` when ``before`` has no transparent
        entry, is not full and ``removed`` is ``len(before)``; otherwise
        ``command`` itself. Nothing is applied.
    """
    if palette is None or removed is None:
        return command
    colors = palette.colors() if before is None else list(before)
    if (
        transparent_index(colors) is not None
        or len(colors) >= MAX_PALETTE_SIZE
        or removed != len(colors)
    ):
        return command
    return PaletteEntryCommand(command, palette, colors)
