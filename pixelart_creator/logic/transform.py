# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Buffer transforms: flip / rotate-90 / scale-NN (zero Qt, S11).

Pure transforms return a new :class:`PixelBuffer`; flip and rotate-90 are pure
pixel permutations (no new colours), scale uses nearest-neighbour only (output
colour set is a subset of the input, R2). Each is available whole-buffer or
selection-aware via :func:`make_transform_command`, which returns a reversible
``history`` command (``FunctionCommand`` for dimension-changing whole-buffer
transforms, ``PixelEdit`` otherwise). REQ-P2-LOGIC-007..010.
"""

from __future__ import annotations

from typing import Callable, List, Optional, Protocol, Tuple

import numpy as np

from pixelart_creator.logic import history
from pixelart_creator.logic.constants import MAX_CANVAS_HEIGHT, MAX_CANVAS_WIDTH
from pixelart_creator.logic.edit_trace import EditTarget
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer, PixelValue
from pixelart_creator.logic.removed_pixels import carry_added_entry, removed_value
from pixelart_creator.logic.selection import SelectionMask


class TransformError(ValueError):
    """Raised on an invalid transform target or scale factor."""


class BufferHolder(Protocol):
    """A mutable holder of a :class:`PixelBuffer` (e.g. a document ``Layer``).

    ``make_transform_command`` swaps this attribute for dimension-changing
    transforms; the Qt undo bridge (``ui/commands.py``) supplies the concrete
    holder.
    """

    buffer: PixelBuffer


def _from_array(mode: ColorMode, arr: np.ndarray) -> PixelBuffer:
    """Wrap a NumPy array back into a :class:`PixelBuffer` of ``mode``.

    The first two axes are ``(height, width)`` in both RGBA ``(H, W, 4)`` and
    indexed ``(H, W)`` layouts.
    """
    height, width = int(arr.shape[0]), int(arr.shape[1])
    out = PixelBuffer(width, height, mode)
    out.data[:, :] = np.ascontiguousarray(arr)
    return out


# -- pure transforms (whole buffer) --------------------------------------


def flip_horizontal(buffer: PixelBuffer) -> PixelBuffer:
    """Mirror the buffer left-to-right (columns reversed). No new colours."""
    return _from_array(buffer.mode, np.fliplr(buffer.data))


def flip_vertical(buffer: PixelBuffer) -> PixelBuffer:
    """Mirror the buffer top-to-bottom (rows reversed). No new colours."""
    return _from_array(buffer.mode, np.flipud(buffer.data))


def rotate_90_cw(buffer: PixelBuffer) -> PixelBuffer:
    """Rotate the buffer 90 degrees clockwise (W/H swap, CL-8). No new colours."""
    return _from_array(buffer.mode, np.rot90(buffer.data, k=-1))


def rotate_90_ccw(buffer: PixelBuffer) -> PixelBuffer:
    """Rotate 90 degrees counter-clockwise (W/H swap, CL-8). No new colours."""
    return _from_array(buffer.mode, np.rot90(buffer.data, k=1))


def scale_nearest(buffer: PixelBuffer, new_width: int, new_height: int) -> PixelBuffer:
    """Resample to ``new_width`` x ``new_height`` with nearest-neighbour only.

    No colour absent from the source is ever produced (R2). Target coordinates
    map back to a source pixel by floor.

    Raises:
        TransformError: If a target dimension is a non-positive int, or
            exceeds ``MAX_CANVAS_WIDTH`` / ``MAX_CANVAS_HEIGHT``. The clamp
            runs before any array is allocated, so an oversized request never
            materialises a buffer (REQ-CSD-LOGIC-002).
    """
    for name, value, limit in (
        ("new_width", new_width, MAX_CANVAS_WIDTH),
        ("new_height", new_height, MAX_CANVAS_HEIGHT),
    ):
        if not isinstance(value, int) or isinstance(value, bool):
            raise TransformError(f"{name} must be an int, got {value!r}")
        if value <= 0:
            raise TransformError(f"{name} must be positive, got {value}")
        if value > limit:
            raise TransformError(f"{name} {value} exceeds maximum {limit}")
    src_xs = (np.arange(new_width) * buffer.width) // new_width
    src_ys = (np.arange(new_height) * buffer.height) // new_height
    sampled = buffer.data[src_ys.reshape(-1, 1), src_xs.reshape(1, -1)]
    return _from_array(buffer.mode, sampled)


# -- reversible builders --------------------------------------------------


def _diff_changes(before: PixelBuffer, after: PixelBuffer) -> List[history.PixelChange]:
    """Per-pixel ``(x, y, old, new)`` diff of two same-dimension buffers."""
    if before.mode is ColorMode.RGBA:
        differ = np.any(before.data != after.data, axis=-1)
    else:
        differ = before.data != after.data
    changes: List[history.PixelChange] = []
    ys, xs = np.nonzero(differ)
    for x, y in zip(xs.tolist(), ys.tolist()):
        changes.append((x, y, before.get_pixel(x, y), after.get_pixel(x, y)))
    return changes


def _masked_transform_changes(
    buffer: PixelBuffer,
    transform: Callable[[PixelBuffer], PixelBuffer],
    mask: SelectionMask,
    palette: Optional[Palette],
) -> Tuple[List[history.PixelChange], Optional[PixelValue]]:
    """Compute the changes for a transform constrained to a selection (masked only).

    The transform is applied to the mask's bounding-box sub-buffer; the result is
    written back only at originally-selected coordinates (unmasked pixels are
    untouched, SC-L010-1). Dimension-changing transforms are anchored at the
    bounding-box top-left; uncovered masked pixels take
    :func:`~.removed_pixels.removed_value` (REQ-P2-LOGIC-038). The palette is
    asked for only when such a pixel exists, so a transform that covers every
    selected pixel needs none.

    Returns:
        The changes, and the value the uncovered masked pixels take, or ``None``
        when the result covers every selected pixel.
    """
    if mask.width != buffer.width or mask.height != buffer.height:
        raise TransformError("mask dimensions must match the buffer")
    box = mask.bounds()
    if box is None:
        return [], None
    x0, y0, x1, y1 = box
    sub = buffer.region(x0, y0, x1 - x0 + 1, y1 - y0 + 1)
    result = transform(sub)
    fill: Optional[PixelValue] = None

    changes: List[history.PixelChange] = []
    mask_data = mask.data()
    for gy in range(y0, y1 + 1):
        for gx in range(x0, x1 + 1):
            if not mask_data[gy, gx]:
                continue
            lx, ly = gx - x0, gy - y0
            if result.in_bounds(lx, ly):
                new = result.get_pixel(lx, ly)
            else:
                if fill is None:
                    fill = removed_value(buffer.mode, palette)
                new = fill
            old = buffer.get_pixel(gx, gy)
            if old != new:
                changes.append((gx, gy, old, new))
    return changes, fill


def make_transform_command(
    holder: BufferHolder,
    transform: Callable[[PixelBuffer], PixelBuffer],
    mask: Optional[SelectionMask] = None,
    *,
    target: Optional[EditTarget],
    palette: Optional[Palette] = None,
) -> history.Command:
    """Build a reversible command applying ``transform`` to ``holder.buffer``.

    * With a ``mask``: the transform touches only masked pixels (re-stamped);
      returns a :class:`history.PixelEdit`, or a
      :class:`~.removed_pixels.PaletteEntryCommand` around it when the result
      leaves masked pixels uncovered and the palette gains its transparent
      entry.
    * Whole-buffer, dimension-changing (rotate-90 of a non-square buffer, scale):
      returns a :class:`history.FunctionCommand` that swaps ``holder.buffer``.
    * Whole-buffer, same-dimension (flip, square rotate-90): returns a
      :class:`history.PixelEdit` of the changed pixels.

    The command is returned **unapplied** (push it with ``execute=True``);
    ``apply then undo`` restores the buffer exactly (SC-L010-3).

    Args:
        target: Where this edit landed, or ``None`` if unknown — **required,
            no default** (plan §8.2); passed straight through to
            :class:`history.PixelEdit` (the dimension-changing path returns a
            :class:`history.FunctionCommand`, which has no target to carry).
        palette: The drawing's palette; required when a masked transform of an
            indexed buffer leaves pixels uncovered. Unused without a ``mask``.

    Raises:
        TransformError: If the mask dimensions differ from the buffer's.
        RemovedPixelError: If the palette is required and ``None``.
    """
    buffer = holder.buffer
    if mask is not None:
        changes, removed = _masked_transform_changes(buffer, transform, mask, palette)
        edit = history.PixelEdit(
            buffer, changes, label="transform selection", target=target
        )
        return carry_added_entry(edit, palette, removed=removed)

    result = transform(buffer)
    if result.width != buffer.width or result.height != buffer.height:
        prior = buffer

        def _do() -> None:
            holder.buffer = result

        def _undo() -> None:
            holder.buffer = prior

        return history.FunctionCommand(_do, _undo, label="transform")

    return history.PixelEdit(
        buffer, _diff_changes(buffer, result), label="transform", target=target
    )
