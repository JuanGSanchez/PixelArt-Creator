"""The eraser in an indexed drawing (REQ-P1-UI-013).

What an erased pixel holds depends on the palette (phase-2-floating-selection
``REQ-P2-LOGIC-038``): the transparent entry; else one ``(0, 0, 0, 0)`` entry
added at the end of the palette, inside the stroke's one command; else, with a
full palette, colour 0.

Mapping (spec Gherkin to tests):

- SC-P1-UI-013-2 -- a palette with a transparent entry that is not entry 0.
- SC-P1-UI-013-3 -- six colours, none transparent: a plain, a pixel-perfect and
  a tiled stroke, and a stroke outside the canvas.
- SC-P1-UI-013-4 -- 256 colours, none transparent: colour 0 is kept.

Also under SC-P1-UI-013-3: a stroke over pixels that already hold the number the
new entry takes (6 beside six colours) changes no number, and still adds the
entry in its one step (ADR-0081 D1), as a plain, a pixel-perfect and a tiled
stroke. The erased pixels stay transparent while a colour-cycle preview plays
(plan H.2b of phase-2-floating-selection), and the picked swatch and the paint
colour always name an entry of the palette.

The strokes are real mouse events on a ``Main_Window`` tab, and what the canvas
shows is read from the painted picture, not only from the pixel numbers. Every
test runs under both themes through the autouse ``theme`` fixture.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QListWidget

from pixelart_creator.logic.pixel_buffer import ColorMode
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.tools import EraserTool, PencilTool
from testing.suites.ui._ui_helpers import (
    prepare_for_click,
    real_move_pixel,
    real_press_pixel,
    real_release_pixel,
)

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
RED = (230, 30, 30, 255)
GREEN = (30, 190, 60, 255)
BLUE = (40, 90, 220, 255)
YELLOW = (240, 220, 40, 255)
CLEAR = (0, 0, 0, 0)

#: A transparent entry that is not entry 0.
_WITH_CLEAR = [BLACK, WHITE, RED, GREEN, CLEAR, BLUE]
#: No transparent colour, and room for one.
_SIX = [BLACK, WHITE, RED, GREEN, BLUE, YELLOW]
#: No transparent colour, and no room.
_FULL = [BLACK] + [(i, (i * 7) % 256, 255 - i, 255) for i in range(1, 256)]

_SIZE = 16
_SCALE = 4
#: A drag along row 5, over many pixels.
_DRAG = [(x, 5) for x in range(3, 11)]


def _painted(record) -> dict:
    """What the canvas paints at the centre of every pixel of the drawing."""
    image = QImage(_SIZE * _SCALE, _SIZE * _SCALE, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    record.scene.render(painter, QRectF(image.rect()), QRectF(0, 0, _SIZE, _SIZE))
    painter.end()
    half = _SCALE // 2
    return {
        (x, y): image.pixelColor(x * _SCALE + half, y * _SCALE + half).getRgb()
        for y in range(_SIZE)
        for x in range(_SIZE)
    }


def _not_painted_as(picture, expected, places) -> list:
    """The places of ``picture`` that do not look as they do in ``expected``."""
    return [place for place in places if picture[place] != expected[place]]


def _entries(record) -> list:
    return [tuple(colour) for colour in record.document.palette.colors()]


def _panel_colours(win) -> list:
    """The colours the palette panel lists, in order."""
    listing = win._palette_panel.findChild(QListWidget)
    return [
        tuple(listing.item(row).data(Qt.ItemDataRole.UserRole))
        for row in range(listing.count())
    ]


def _eraser_window(qtbot, theme, colours):
    """An indexed drawing, every pixel entry 2, with the eraser chosen.

    Returns the window, its tab and the picture of the empty canvas, taken
    before anything was drawn.
    """
    win = Main_Window()
    qtbot.addWidget(win)
    win.set_theme(theme)
    win.new_document(_SIZE, _SIZE)
    record = win.active_tab()
    empty = _painted(record)
    assert all(colour[:3] != (0, 0, 0) for colour in empty.values())
    record.scene.active_buffer().data[:, :] = RED
    record.scene.refresh_all()
    win._to_indexed_action.trigger()
    assert record.document.mode is ColorMode.INDEXED
    record.document.palette.replace(list(colours))
    win._on_palette_edited()
    record.scene.active_buffer().data[:, :] = 2
    record.scene.refresh_all()
    assert _entries(record) == list(colours)
    assert set(_painted(record).values()) == {
        colours[2]
    }, "control: the canvas shows entry 2 everywhere"
    win._tool_actions[EraserTool.tool_id].trigger()
    prepare_for_click(record.view)
    return win, record, empty


def _stroke(view, points, *, during=None) -> None:
    """Press at the first pixel, drag through the rest, release at the last.

    ``during`` is called with the button still held, after the last move.
    """
    real_press_pixel(view, *points[0])
    for x, y in points[1:]:
        real_move_pixel(view, x, y)
    if during is not None:
        during()
    real_release_pixel(view, *points[-1])


def _numbers(buffer, places) -> list:
    return [int(buffer.data[y, x]) for x, y in places]


def test_sc_p1_ui_013_2_the_eraser_leaves_transparent_pixels(qtbot, theme):
    """SC-P1-UI-013-2: the palette has a transparent colour that is not colour 0:
    one drag leaves transparent pixels, one step, palette unchanged."""
    win, record, empty = _eraser_window(qtbot, theme, _WITH_CLEAR)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    index = record.stack.index()
    seen = {}

    _stroke(record.view, _DRAG, during=lambda: seen.update(drag=_painted(record)))

    assert (
        _numbers(buffer, _DRAG),
        _not_painted_as(seen["drag"], empty, _DRAG),
        _not_painted_as(_painted(record), empty, _DRAG),
    ) == (
        [4] * len(_DRAG),
        [],
        [],
    ), "(numbers, not empty during the drag, not empty after it)"
    assert _entries(record) == _WITH_CLEAR
    assert record.stack.index() == index + 1
    win._undo_action.trigger()
    assert buffer == before
    assert _entries(record) == _WITH_CLEAR


def test_sc_p1_ui_013_3_one_undo_removes_a_stroke_and_the_colour_it_added(qtbot, theme):
    """SC-P1-UI-013-3: six colours, none transparent: one long drag adds one
    ``(0, 0, 0, 0)`` entry at the end and is one step, both ways."""
    win, record, empty = _eraser_window(qtbot, theme, _SIX)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    before_picture = _painted(record)
    index = record.stack.index()
    assert _panel_colours(win) == _SIX
    seen = {}

    _stroke(record.view, _DRAG, during=lambda: seen.update(drag=_painted(record)))

    after = buffer.copy()
    after_picture = _painted(record)
    assert (
        _entries(record),
        _panel_colours(win),
        _not_painted_as(seen["drag"], empty, _DRAG),
        _not_painted_as(after_picture, empty, _DRAG),
    ) == (
        _SIX + [CLEAR],
        _SIX + [CLEAR],
        [],
        [],
    ), "(palette, palette panel, not empty during the drag, not empty after it)"
    assert _numbers(buffer, _DRAG) == [6] * len(_DRAG)
    assert record.stack.index() == index + 1, "one step, however long the drag"

    win._undo_action.trigger()
    assert record.stack.index() == index
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert _painted(record) == before_picture

    win._redo_action.trigger()
    assert buffer == after
    assert (_entries(record), _panel_colours(win)) == (_SIX + [CLEAR], _SIX + [CLEAR])
    assert _painted(record) == after_picture


def test_sc_p1_ui_013_3_a_pixel_perfect_stroke_adds_the_colour_in_its_one_step(
    qtbot, theme
):
    """SC-P1-UI-013-3, pixel-perfect: the elbow keeps its colour, the two ends are
    transparent, and one Undo restores the pixels and the six colours."""
    win, record, empty = _eraser_window(qtbot, theme, _SIX)
    win._pixel_perfect_action.trigger()
    assert win._pixel_perfect_action.isChecked()
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    index = record.stack.index()
    ends, elbow = [(3, 3), (4, 4)], (4, 3)

    _stroke(record.view, [(3, 3), (4, 3), (4, 4)])

    after_picture = _painted(record)
    assert (
        _entries(record),
        _not_painted_as(after_picture, empty, ends),
    ) == (_SIX + [CLEAR], []), "(palette, ends that are not empty)"
    assert _numbers(buffer, ends) == [6, 6]
    assert _numbers(buffer, [elbow]) == [2], "the elbow was not cleaned"
    assert after_picture[elbow] == RED
    assert record.stack.index() == index + 1
    after = buffer.copy()

    win._undo_action.trigger()
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    win._redo_action.trigger()
    assert buffer == after
    assert (_entries(record), _panel_colours(win)) == (_SIX + [CLEAR], _SIX + [CLEAR])


def test_sc_p1_ui_013_3_a_tiled_stroke_adds_the_colour_in_its_one_step(qtbot, theme):
    """SC-P1-UI-013-3, tiled: a drag across the right edge wraps to the left; one
    added colour, one step, both ways."""
    win, record, empty = _eraser_window(qtbot, theme, _SIX)
    win._tiled_action.trigger()
    assert win._tiled_action.isChecked()
    prepare_for_click(record.view)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    index = record.stack.index()
    wrapped = [(14, 7), (15, 7), (0, 7), (1, 7), (2, 7)]

    _stroke(record.view, [(14, 7), (18, 7)])

    after_picture = _painted(record)
    assert (
        _entries(record),
        _not_painted_as(after_picture, empty, wrapped),
    ) == (_SIX + [CLEAR], []), "(palette, erased places that are not empty)"
    assert _numbers(buffer, wrapped) == [6] * len(wrapped)
    assert record.stack.index() == index + 1
    after = buffer.copy()

    win._undo_action.trigger()
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    win._redo_action.trigger()
    assert buffer == after
    assert (_entries(record), _panel_colours(win)) == (_SIX + [CLEAR], _SIX + [CLEAR])


def test_sc_p1_ui_013_3_a_stroke_outside_the_canvas_changes_nothing(qtbot, theme):
    """SC-P1-UI-013-3, no removed place: a drag wholly outside the canvas leaves
    the palette as it was and adds no step."""
    win, record, _empty = _eraser_window(qtbot, theme, _SIX)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    index = record.stack.index()

    _stroke(record.view, [(20, 5), (22, 7), (24, 9)])

    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert record.stack.index() == index
    assert record.stack.count() == index


def test_sc_p1_ui_013_4_a_full_palette_keeps_colour_0(qtbot, theme):
    """SC-P1-UI-013-4: 256 colours, none transparent: the erased pixel holds
    colour 0 and the palette is unchanged."""
    win, record, _empty = _eraser_window(qtbot, theme, _FULL)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    index = record.stack.index()

    _stroke(record.view, [(5, 5)])

    assert _numbers(buffer, [(5, 5)]) == [0]
    assert _painted(record)[(5, 5)] == BLACK
    assert _entries(record) == _FULL
    assert record.stack.index() == index + 1
    win._undo_action.trigger()
    assert buffer == before
    assert _entries(record) == _FULL


def test_sc_p1_ui_013_3_a_stroke_over_pixels_that_already_hold_the_added_number(
    qtbot, theme
):
    """SC-P1-UI-013-3, REQ-P1-UI-013, ADR-0081 D1 and D3: every pixel under the
    drag already holds the number the new entry takes. The stroke changes no
    number, and is still one step that adds one entry; the pixels are painted
    transparent during the drag and after it."""
    win, record, empty = _eraser_window(qtbot, theme, _SIX)
    buffer = record.scene.active_buffer()
    held = len(_SIX)
    for x, y in _DRAG:
        buffer.set_pixel(x, y, held)
    record.scene.refresh_all()
    before = buffer.copy()
    before_picture = _painted(record)
    assert {before_picture[place] for place in _DRAG} == {
        _SIX[-1]
    }, "control: a number with no entry is painted as the last colour"
    assert _panel_colours(win) == _SIX
    index = record.stack.index()
    seen = {}

    _stroke(record.view, _DRAG, during=lambda: seen.update(drag=_painted(record)))

    after_picture = _painted(record)
    assert (
        _entries(record),
        _panel_colours(win),
        _not_painted_as(seen["drag"], empty, _DRAG),
        _not_painted_as(after_picture, empty, _DRAG),
    ) == (
        _SIX + [CLEAR],
        _SIX + [CLEAR],
        [],
        [],
    ), "(palette, palette panel, not empty during the drag, not empty after it)"
    assert buffer == before, "the pixels already held the number"
    assert record.stack.index() == index + 1
    assert record.stack.count() == index + 1

    win._undo_action.trigger()
    assert record.stack.index() == index
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert _painted(record) == before_picture

    win._redo_action.trigger()
    assert record.stack.index() == index + 1
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX + [CLEAR], _SIX + [CLEAR])
    assert _painted(record) == after_picture


def test_sc_p1_ui_013_3_erased_pixels_stay_transparent_while_a_colour_cycle_plays(
    qtbot, theme
):
    """SC-P1-UI-013-3, REQ-P1-UI-013, REQ-P2-LOGIC-038, plan H.2b: the colour
    cycle plays and the eraser is held down over a tick: the erased pixels are
    painted transparent before the tick, after it, and after the release."""
    win, record, empty = _eraser_window(qtbot, theme, _SIX)
    cycle = win._cycling_panel
    cycle._end_spin.setValue(2)  # entries 0 to 2 rotate; the pixels hold entry 2
    outside = (0, 0)
    with qtbot.waitSignal(cycle.previewColors, timeout=5000) as first:
        cycle._play_button.click()
    assert _painted(record)[outside] == tuple(first.args[0][2]) != RED
    seen = {}

    def _over_a_tick() -> None:
        seen["before"] = _painted(record)
        with qtbot.waitSignal(cycle.previewColors, timeout=5000) as tick:
            pass
        seen["after"] = _painted(record)
        seen["preview"] = tick.args[0]

    _stroke(record.view, _DRAG, during=_over_a_tick)
    released = _painted(record)
    playing = cycle._play_button.isChecked()
    cycle.stop()

    assert playing, "control: the preview still plays after the stroke"
    assert (
        seen["after"][outside] == tuple(seen["preview"][2]) != RED
    ), "control: after the tick the canvas shows the cycled colours"
    assert _entries(record) == _SIX + [CLEAR]
    assert (
        _not_painted_as(seen["before"], empty, _DRAG),
        _not_painted_as(seen["after"], empty, _DRAG),
        _not_painted_as(released, empty, _DRAG),
    ) == (
        [],
        [],
        [],
    ), "(not empty before the tick, after it, after the release)"


@pytest.mark.parametrize("kind", ["pixel_perfect", "tiled"])
def test_sc_p1_ui_013_3_other_strokes_over_pixels_that_already_hold_the_added_number(
    qtbot, theme, kind
):
    """SC-P1-UI-013-3, ADR-0081 D1 and D3: a pixel-perfect and a tiled stroke only
    over pixels that already hold the number 6: one step, one entry, painted
    transparent; one Undo and one Redo."""
    win, record, empty = _eraser_window(qtbot, theme, _SIX)
    if kind == "pixel_perfect":
        mode = win._pixel_perfect_action
        points = places = [(3, 3), (4, 3), (4, 4)]
    else:
        mode = win._tiled_action
        points = [(14, 7), (18, 7)]
        places = [(14, 7), (15, 7), (0, 7), (1, 7), (2, 7)]
    mode.trigger()
    assert mode.isChecked()
    prepare_for_click(record.view)
    buffer = record.scene.active_buffer()
    for x, y in places:
        buffer.set_pixel(x, y, len(_SIX))
    record.scene.refresh_all()
    before = buffer.copy()
    before_picture = _painted(record)
    assert {before_picture[place] for place in places} == {
        _SIX[-1]
    }, "control: a number with no entry is painted as the last colour"
    index = record.stack.index()
    seen = {}

    _stroke(record.view, points, during=lambda: seen.update(drag=_painted(record)))

    after_picture = _painted(record)
    assert (
        _entries(record),
        _panel_colours(win),
        _not_painted_as(seen["drag"], empty, places),
        _not_painted_as(after_picture, empty, places),
    ) == (
        _SIX + [CLEAR],
        _SIX + [CLEAR],
        [],
        [],
    ), "(palette, palette panel, not empty during the drag, not empty after it)"
    assert buffer == before, "the stroke reached a pixel that did not hold the number"
    assert record.stack.index() == index + 1
    assert record.stack.count() == index + 1

    win._undo_action.trigger()
    assert record.stack.index() == index
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert _painted(record) == before_picture

    win._redo_action.trigger()
    assert record.stack.index() == index + 1
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX + [CLEAR], _SIX + [CLEAR])
    assert _painted(record) == after_picture


def _pick_swatch(win, row) -> None:
    """A mouse click on entry ``row`` in the Palette dock."""
    win._palette_dock.raise_()
    listing = win._palette_panel.findChild(QListWidget)
    item = listing.item(row)
    listing.scrollToItem(item)
    rect = listing.visualItemRect(item)
    assert not rect.isEmpty(), "the swatch is not laid out"
    QTest.mouseClick(
        listing.viewport(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        rect.center(),
    )
    assert item.isSelected(), "the swatch was not picked"


def _in_hand(win, record) -> tuple:
    """(picked swatch rows, paint colour, paint index)."""
    listing = win._palette_panel.findChild(QListWidget)
    return (
        sorted(listing.row(item) for item in listing.selectedItems()),
        tuple(record.view.active_color()),
        record.view.active_index(),
    )


def test_sc_p1_ui_013_3_the_picked_swatch_and_paint_colour_keep_a_palette_entry(
    qtbot, theme
):
    """REQ-P1-UI-013, REQ-P2-UI-035, plan H.2b: an erase leaves the picked swatch
    and the paint colour as they were. With the added colour then picked, Undo of
    the erase moves swatch, colour and index to an entry the palette has."""
    win, record, _empty = _eraser_window(qtbot, theme, _SIX)
    win.resize(1280, 860)
    win.show()
    qtbot.waitExposed(win)
    prepare_for_click(record.view)
    _pick_swatch(win, 3)
    assert _in_hand(win, record) == ([3], GREEN, 3)

    _stroke(record.view, _DRAG)

    assert _entries(record) == _SIX + [CLEAR], "control: the erase added a colour"
    assert _in_hand(win, record) == ([3], GREEN, 3)

    _pick_swatch(win, len(_SIX))
    assert _in_hand(win, record) == ([6], CLEAR, 6)
    win._undo_action.trigger()

    assert _entries(record) == _SIX
    assert _in_hand(win, record) == (
        [5],
        YELLOW,
        5,
    ), "(picked rows, paint colour, paint index): the last entry, place 6 being gone"
    win._tool_actions[PencilTool.tool_id].trigger()
    _stroke(record.view, [(9, 9)])
    assert _numbers(record.scene.active_buffer(), [(9, 9)]) == [5]
    assert _painted(record)[(9, 9)] == YELLOW
