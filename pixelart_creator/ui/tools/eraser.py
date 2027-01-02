# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Eraser tool (REQ-P1-UI-013): remove pixels.

What a removed pixel becomes is the rule of ``logic/removed_pixels``
(REQ-P2-LOGIC-038, ADR-0081). The tool only says when a stroke removed pixels.
"""

from __future__ import annotations

from typing import List, Tuple

from PySide6.QtCore import QCoreApplication

from pixelart_creator.logic.color import RGBA, TRANSPARENT
from pixelart_creator.logic.history import Command
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelValue
from pixelart_creator.logic.removed_pixels import carry_added_entry, removed_value
from pixelart_creator.logic.selection import _trace_line  # unclipped Bresenham (S11)
from pixelart_creator.ui.tools.base import ToolContext
from pixelart_creator.ui.tools.pencil import PencilTool

Coord = Tuple[int, int]


class EraserTool(PencilTool):
    """Removes the clicked/dragged pixel(s), in one command per stroke."""

    tool_id = "eraser"

    def __init__(self) -> None:
        """Start with no remembered palette."""
        super().__init__()
        #: The palette's colours before the live stroke added anything.
        self._before_colors: List[RGBA] = []

    def label(self) -> str:
        """Return the translated undo-menu label for an eraser stroke."""
        return QCoreApplication.translate("tools", "Eraser")

    def value(self, ctx: ToolContext) -> PixelValue:
        """Return the value an erased pixel takes."""
        return removed_value(ctx.buffer.mode, ctx.palette)

    def _begin_stroke(self, ctx: ToolContext) -> None:
        """Keep the palette as one Undo of this stroke has to leave it."""
        self._before_colors = [] if ctx.palette is None else ctx.palette.colors()

    def _before_plot(self, start: Coord, end: Coord, ctx: ToolContext) -> None:
        """Add the transparent entry just before the first pixel that needs it.

        A stroke writes the live drawing, so the number it writes must have its
        palette entry while the stroke runs.
        """
        palette = ctx.palette
        if palette is None or ctx.buffer.mode is not ColorMode.INDEXED:
            return
        if self.value(ctx) != len(palette):
            return  # the entry is there already, or none is to be added
        if any(ctx.buffer.in_bounds(x, y) for x, y in _trace_line(*start, *end)):
            palette.append(TRANSPARENT)

    def _carry(self, command: Command, ctx: ToolContext, *, plotted: bool) -> Command:
        """Give the added entry to the stroke's command, or take it back.

        Only a stroke that removed no canvas pixel takes it back.
        """
        palette = ctx.palette
        if not plotted:
            if palette is not None and palette.colors() != self._before_colors:
                palette.replace(self._before_colors)
                ctx.scene.refresh_all()
            return command
        return carry_added_entry(
            command, palette, removed=self.value(ctx), before=self._before_colors
        )
