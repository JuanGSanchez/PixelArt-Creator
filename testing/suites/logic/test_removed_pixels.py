"""Tests for pixelart_creator.logic.removed_pixels (REQ-P2-LOGIC-038).

What a removed pixel becomes: transparent in RGBA; in an indexed drawing the
palette's lowest alpha-0 entry, else one added ``(0, 0, 0, 0)`` entry, else (a
full palette) colour 0. Plan of the floating-selection folder, OF14 amendment
§H.2 and §H.2a. Covers every function of the interface and the do / undo / redo
invariant over generated drawings and palettes. The entry is added exactly when
the operation leaves a removed place (ADR-0081 D1), whatever the command writes.

The module is imported inside each test, so a tree without it fails test by test
and the module still collects. Zero Qt; deterministic and portable.
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
from types import ModuleType
from typing import List

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from pixelart_creator.logic import history
from pixelart_creator.logic.color import RGBA, TRANSPARENT
from pixelart_creator.logic.constants import MAX_PALETTE_SIZE
from pixelart_creator.logic.edit_trace import EditTarget
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.selection import (
    FloatMode,
    commit_floating,
    lift_selection,
    rect_mask,
)

_MODULE = "pixelart_creator.logic.removed_pixels"

#: Six opaque entries; entry 0 is opaque black.
OPAQUE6: List[RGBA] = [(i * 40, i * 10, 0, 255) for i in range(6)]
#: A full palette with no transparent entry.
FULL: List[RGBA] = [(i, 255 - i, 7, 255) for i in range(MAX_PALETTE_SIZE)]
TARGET = EditTarget(frame_index=0, layer_id=1)


def _rp() -> ModuleType:
    assert (
        importlib.util.find_spec(_MODULE) is not None
    ), "logic/removed_pixels.py does not exist"
    return importlib.import_module(_MODULE)


def _indexed(values, width: int = 4, height: int = 1) -> PixelBuffer:
    buf = PixelBuffer(width, height, ColorMode.INDEXED)
    buf.data[:, :] = np.array(values, dtype=np.uint8).reshape((height, width))
    return buf


def _edit(buf: PixelBuffer, changes, label: str = "draw") -> history.PixelEdit:
    return history.PixelEdit(buf, changes, label=label, target=TARGET)


def _carry(rp: ModuleType, command, palette, *, removed, before=None):
    """Call ``carry_added_entry``, passing ``removed`` only if it is taken.

    Without the keyword the call still runs, so a test fails on what comes back
    and not on a ``TypeError``. The keyword has its own test.
    """
    kwargs = {"before": before}
    if "removed" in inspect.signature(rp.carry_added_entry).parameters:
        kwargs["removed"] = removed
    return rp.carry_added_entry(command, palette, **kwargs)


# --- interface ------------------------------------------------------------


def test_removed_pixel_error_is_a_value_error():
    assert issubclass(_rp().RemovedPixelError, ValueError)


# --- transparent_index ----------------------------------------------------


@pytest.mark.parametrize(
    "colors, expected",
    [
        ([], None),
        (OPAQUE6, None),
        ([(9, 9, 9, 1)], None),  # alpha 1 is not transparent
        (FULL, None),
        ([TRANSPARENT] + OPAQUE6, 0),
        (OPAQUE6 + [TRANSPARENT], 6),
        (OPAQUE6 + [(12, 34, 56, 0)], 6),  # any RGB with alpha 0
        (OPAQUE6[:2] + [TRANSPARENT] + OPAQUE6[2:] + [TRANSPARENT], 2),
        (FULL[:255] + [TRANSPARENT], 255),
    ],
)
def test_transparent_index_is_the_lowest_alpha_zero_entry(colors, expected):
    assert _rp().transparent_index(colors) == expected


# --- removed_value --------------------------------------------------------


@pytest.mark.parametrize("palette", [None, Palette(), Palette(OPAQUE6), Palette(FULL)])
def test_removed_value_rgba_is_transparent_whatever_the_palette(palette):
    assert _rp().removed_value(ColorMode.RGBA, palette) == TRANSPARENT


@pytest.mark.parametrize(
    "colors, expected",
    [
        ([], 0),
        (OPAQUE6, 6),
        (FULL[:255], 255),
        (FULL, 0),
        ([TRANSPARENT] + OPAQUE6, 0),
        (OPAQUE6 + [TRANSPARENT], 6),
        (OPAQUE6[:2] + [TRANSPARENT] + OPAQUE6[2:] + [TRANSPARENT], 2),
        (FULL[:200] + [TRANSPARENT] + FULL[201:], 200),
    ],
)
def test_removed_value_indexed_names_the_number_and_changes_nothing(colors, expected):
    rp = _rp()
    palette = Palette(colors)
    assert rp.removed_value(ColorMode.INDEXED, palette) == expected
    assert palette.colors() == list(colors)


def test_removed_value_indexed_without_a_palette_raises():
    rp = _rp()
    with pytest.raises(rp.RemovedPixelError):
        rp.removed_value(ColorMode.INDEXED, None)


# --- display_colors -------------------------------------------------------


@pytest.mark.parametrize(
    "colors, expected",
    [
        ([], [TRANSPARENT]),
        (OPAQUE6, OPAQUE6 + [TRANSPARENT]),
        (FULL[:255], FULL[:255] + [TRANSPARENT]),
        (FULL, FULL),
        (OPAQUE6 + [TRANSPARENT], OPAQUE6 + [TRANSPARENT]),
        ([TRANSPARENT] + OPAQUE6, [TRANSPARENT] + OPAQUE6),
        (FULL[:255] + [TRANSPARENT], FULL[:255] + [TRANSPARENT]),
    ],
)
def test_display_colors_adds_the_entry_that_is_not_there_yet(colors, expected):
    rp = _rp()
    palette = Palette(colors)
    shown = rp.display_colors(palette)
    assert list(shown) == list(expected)
    assert palette.colors() == list(colors)
    shown.append(TRANSPARENT)  # an independent list
    assert palette.colors() == list(colors)


# --- PaletteEntryCommand --------------------------------------------------


def test_palette_entry_command_do_undo_redo_covers_pixels_and_palette():
    rp = _rp()
    buf = _indexed([1, 2, 3, 4])
    palette = Palette(OPAQUE6)
    cmd = rp.PaletteEntryCommand(_edit(buf, [(0, 0, 1, 6)]), palette, OPAQUE6)
    for _ in range(2):  # do, then redo
        cmd.execute()
        assert palette.colors() == OPAQUE6 + [TRANSPARENT]
        assert buf.data.tolist() == [[6, 2, 3, 4]]
        cmd.undo()
        assert palette.colors() == OPAQUE6
        assert buf.data.tolist() == [[1, 2, 3, 4]]


def test_palette_entry_command_execute_when_the_entry_is_already_there():
    rp = _rp()
    buf = _indexed([6, 2, 3, 4])  # the stroke already wrote the live drawing
    palette = Palette(OPAQUE6 + [TRANSPARENT])  # and added the entry
    cmd = rp.PaletteEntryCommand(_edit(buf, [(0, 0, 1, 6)]), palette, OPAQUE6)
    cmd.execute()
    assert palette.colors() == OPAQUE6 + [TRANSPARENT]
    cmd.undo()
    assert palette.colors() == OPAQUE6
    assert buf.data.tolist() == [[1, 2, 3, 4]]


def test_palette_entry_command_keeps_the_inner_label_and_trace():
    rp = _rp()
    inner = _edit(_indexed([1, 2, 3, 4]), [(0, 0, 1, 6)], label="move selection")
    cmd = rp.PaletteEntryCommand(inner, Palette(OPAQUE6), OPAQUE6)
    assert cmd.label == "move selection"
    cmd.execute()
    assert cmd.edit_trace() == inner.edit_trace()
    assert len(cmd.edit_trace()) == 1
    cmd.undo()
    assert cmd.edit_trace() == inner.edit_trace()


# --- carry_added_entry ----------------------------------------------------


def test_carry_added_entry_has_removed_keyword_only_without_default():
    parameters = inspect.signature(_rp().carry_added_entry).parameters
    assert "removed" in parameters, "carry_added_entry takes no removed"
    assert parameters["removed"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parameters["removed"].default is inspect.Parameter.empty


def test_carry_added_entry_wraps_an_edit_that_writes_the_new_number():
    rp = _rp()
    buf = _indexed([1, 2, 3, 4])
    palette = Palette(OPAQUE6)
    edit = _edit(buf, [(0, 0, 1, 6)])
    cmd = _carry(rp, edit, palette, removed=6)
    assert isinstance(cmd, rp.PaletteEntryCommand)
    assert palette.colors() == OPAQUE6  # not applied
    cmd.execute()
    assert palette.colors() == OPAQUE6 + [TRANSPARENT]
    assert buf.data.tolist() == [[6, 2, 3, 4]]
    cmd.undo()
    assert palette.colors() == OPAQUE6
    assert buf.data.tolist() == [[1, 2, 3, 4]]


@pytest.mark.parametrize(
    "colors, written, removed",
    [
        (OPAQUE6, 2, None),  # leaves no removed place
        (OPAQUE6, 6, None),  # nor here, though it writes the new number
        (OPAQUE6 + [TRANSPARENT], 6, 6),  # the palette already has one
        (FULL, 0, 0),  # full: colour 0, no entry
    ],
    ids=[
        "no-removed-place",
        "writes-new-number-removes-none",
        "has-transparent",
        "full",
    ],
)
def test_carry_added_entry_returns_the_edit_itself_when_no_entry_is_due(
    colors, written, removed
):
    rp = _rp()
    edit = _edit(_indexed([1, 3, 4, 5]), [(0, 0, 1, written)])
    palette = Palette(colors)
    assert _carry(rp, edit, palette, removed=removed) is edit
    assert palette.colors() == list(colors)


def test_carry_added_entry_returns_an_empty_edit_itself():
    rp = _rp()
    edit = _edit(_indexed([1, 2, 3, 4]), [])
    assert _carry(rp, edit, Palette(OPAQUE6), removed=None) is edit


def test_carry_added_entry_wraps_an_empty_edit_when_places_are_removed():
    rp = _rp()
    buf = _indexed([6, 6, 6, 6])
    palette = Palette(OPAQUE6)
    cmd = _carry(rp, _edit(buf, []), palette, removed=6)
    assert isinstance(cmd, rp.PaletteEntryCommand)
    assert palette.colors() == OPAQUE6  # not applied
    for _ in range(2):  # do, then redo
        cmd.execute()
        assert palette.colors() == OPAQUE6 + [TRANSPARENT]
        assert buf.data.tolist() == [[6, 6, 6, 6]]
        cmd.undo()
        assert palette.colors() == OPAQUE6
        assert buf.data.tolist() == [[6, 6, 6, 6]]


def test_carry_added_entry_wraps_a_command_that_is_not_a_pixel_edit():
    rp = _rp()
    state = ["before"]
    command = history.FunctionCommand(
        lambda: state.__setitem__(0, "after"),
        lambda: state.__setitem__(0, "before"),
        label="rotate",
    )
    palette = Palette(OPAQUE6)
    cmd = _carry(rp, command, palette, removed=6)
    assert isinstance(cmd, rp.PaletteEntryCommand)
    assert cmd.label == "rotate"
    assert state == ["before"] and palette.colors() == OPAQUE6  # not applied
    cmd.execute()
    assert state == ["after"] and palette.colors() == OPAQUE6 + [TRANSPARENT]
    cmd.undo()
    assert state == ["before"] and palette.colors() == OPAQUE6
    cmd.execute()
    assert state == ["after"] and palette.colors() == OPAQUE6 + [TRANSPARENT]


def test_carry_added_entry_without_a_palette_returns_the_edit_itself():
    rp = _rp()
    buf = PixelBuffer(2, 1)
    edit = _edit(buf, [(0, 0, TRANSPARENT, (1, 2, 3, 255))])
    assert _carry(rp, edit, None, removed=TRANSPARENT) is edit


def test_carry_added_entry_never_wraps_an_rgba_edit_with_a_palette_given():
    rp = _rp()
    buf = PixelBuffer(2, 1)
    edit = _edit(buf, [(0, 0, TRANSPARENT, (1, 2, 3, 255))])
    palette = Palette(OPAQUE6)
    assert _carry(rp, edit, palette, removed=TRANSPARENT) is edit
    assert palette.colors() == OPAQUE6


def test_carry_added_entry_judges_by_the_palette_given_as_before():
    rp = _rp()
    buf = _indexed([6, 2, 3, 4])
    palette = Palette(OPAQUE6 + [TRANSPARENT])  # added while the stroke ran
    edit = _edit(buf, [(0, 0, 1, 6)])
    cmd = _carry(rp, edit, palette, removed=6, before=OPAQUE6)
    assert isinstance(cmd, rp.PaletteEntryCommand)
    cmd.undo()
    assert palette.colors() == OPAQUE6
    assert buf.data.tolist() == [[1, 2, 3, 4]]
    cmd.execute()
    assert palette.colors() == OPAQUE6 + [TRANSPARENT]
    assert buf.data.tolist() == [[6, 2, 3, 4]]


# --- Hypothesis: do, undo, redo over generated drawings and palettes ------

_entry = st.sampled_from(OPAQUE6 + [TRANSPARENT])
_palette_colors = st.one_of(
    st.lists(_entry, max_size=8),
    st.sampled_from(
        [FULL, FULL[:255], FULL[:200] + [TRANSPARENT] + FULL[201:]],
    ),
)
_W = _H = 4
_corner = st.integers(0, _W - 1)
_offset = st.integers(-_W, _W)


def _draw_drawing(data, colors) -> PixelBuffer:
    top = max(len(colors), 1) - 1
    values = data.draw(
        st.lists(st.integers(0, top), min_size=_W * _H, max_size=_W * _H)
    )
    return _indexed(values, _W, _H)


def _expected_value(colors) -> int:
    for index, color in enumerate(colors):
        if color[3] == 0:
            return index
    return len(colors) if len(colors) < MAX_PALETTE_SIZE else 0


@given(colors=_palette_colors, data=st.data())
def test_property_removed_value_and_display_colors_agree(colors, data):
    rp = _rp()
    palette = Palette(colors)
    value = rp.removed_value(ColorMode.INDEXED, palette)
    shown = rp.display_colors(palette)
    assert value == _expected_value(colors)
    assert len(shown) <= MAX_PALETTE_SIZE
    assert list(shown[: len(colors)]) == list(colors)
    if len(colors) < MAX_PALETTE_SIZE or rp.transparent_index(colors) is not None:
        assert shown[value][3] == 0


@given(colors=_palette_colors, data=st.data())
def test_property_carried_edit_do_undo_redo(colors, data):
    rp = _rp()
    buf = _draw_drawing(data, colors)
    before = buf.copy()
    palette = Palette(colors)
    value = rp.removed_value(ColorMode.INDEXED, palette)
    x, y = data.draw(_corner), data.draw(_corner)
    old = buf.get_pixel(x, y)
    changes = [(x, y, old, value)] if old != value else []
    cmd = _carry(rp, _edit(buf, changes), palette, removed=value)
    cmd.execute()
    done, done_colors = buf.copy(), palette.colors()
    assert buf.get_pixel(x, y) == value
    cmd.undo()
    assert buf == before and palette.colors() == list(colors)
    cmd.execute()
    assert buf == done and palette.colors() == done_colors


@given(
    colors=_palette_colors,
    data=st.data(),
    x0=_corner,
    y0=_corner,
    x1=_corner,
    y1=_corner,
    dx=_offset,
    dy=_offset,
)
def test_property_indexed_move_do_undo_redo(colors, data, x0, y0, x1, y1, dx, dy):
    rp = _rp()
    buf = _draw_drawing(data, colors)
    before = buf.copy()
    palette = Palette(colors)
    value = rp.removed_value(ColorMode.INDEXED, palette)
    mask = rect_mask(_W, _H, x0, y0, x1, y1)
    floating = lift_selection(buf, mask, FloatMode.MOVE)
    floating.set_offset(dx, dy)
    cmd = commit_floating(buf, floating, target=None, palette=palette)
    cmd.execute()
    done, done_colors = buf.copy(), palette.colors()

    origin = mask.data()
    removed = [
        (x, y)
        for y in range(_H)
        for x in range(_W)
        if origin[y, x]
        and not (0 <= x - dx < _W and 0 <= y - dy < _H and origin[y - dy, x - dx])
    ]
    assert all(buf.get_pixel(x, y) == value for x, y in removed)
    assert done_colors[: len(colors)] == list(colors)
    assert done_colors[len(colors) :] in ([], [TRANSPARENT])

    cmd.undo()
    assert buf == before and palette.colors() == list(colors)
    cmd.execute()
    assert buf == done and palette.colors() == done_colors
