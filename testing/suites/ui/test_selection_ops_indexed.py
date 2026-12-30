"""Delete, transforms and RotSprite of a selection in an indexed drawing.

REQ-P2-UI-008, -009, -010 and REQ-P2-LOGIC-010, run through the window's own
commands: Delete and Shift+Q by key, the rotations, Scale and RotSprite by their
actions. A pixel of the selection that the result does not cover takes what
phase-2-floating-selection ``REQ-P2-LOGIC-038`` says: the transparent entry;
else one ``(0, 0, 0, 0)`` entry added at the end of the palette, as part of the
operation's one step; else, with a full palette, colour 0.

Mapping (spec Gherkin to tests): SC-L010-4, SC-U008-3, SC-U009-4, SC-U009-5,
SC-L038-4.

A drawing may already hold pixels with the number the new entry will take, here
6 beside a palette of six (``_DANGLING``). The canvas paints them as the last
colour. ADR-0081 D1: an operation that leaves a removed place still adds the
entry, so they become transparent wherever they are; an operation that leaves no
removed place adds none.

What the canvas shows is read from the painted picture, not only from the pixel
numbers. Every test runs under both themes through the autouse ``theme``
fixture.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication, QDialog, QListWidget

from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.rotsprite import rotsprite
from pixelart_creator.logic.selection import rect_mask
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.rotsprite_dialog import RotSprite_Dialog
from pixelart_creator.ui.transform_dialog import Scale_Dialog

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
_ANGLE = 45.0

#: The number the added entry takes beside ``_SIX``. It has no entry before.
_DANGLING = len(_SIX)

#: The selection each command is run on, as ``rect_mask`` corners.
_BOXES = {
    "delete_key": (2, 2, 4, 4),
    "shift_q": (2, 2, 4, 4),
    "rotate_cw": (2, 2, 5, 3),
    "rotate_ccw": (2, 2, 5, 3),
    "scale": (2, 2, 5, 5),
    "rotsprite": (2, 2, 5, 5),
}
_TRANSFORMS = ["rotate_cw", "rotate_ccw", "scale", "rotsprite"]
_EVERY_COMMAND = ["delete_key", "shift_q", *_TRANSFORMS]


def _removed_places(command) -> list:
    """The pixels of the selection that the command's result does not cover."""
    x0, y0, x1, y1 = _BOXES[command]
    places = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    if command in ("delete_key", "shift_q"):
        return places
    if command in ("rotate_cw", "rotate_ccw"):  # 4 by 2 becomes 2 by 4
        return [(x, y) for x, y in places if x - x0 >= 2]
    if command == "scale":  # 4 by 4 becomes 2 by 2
        return [(x, y) for x, y in places if x - x0 >= 2 or y - y0 >= 2]
    # RotSprite: the geometry of the turn, taken from a fully opaque picture.
    full = PixelBuffer(x1 - x0 + 1, y1 - y0 + 1, ColorMode.RGBA)
    full.data[:, :] = RED
    turned = rotsprite(full, _ANGLE)
    uncovered = [(x, y) for x, y in places if turned.get_pixel(x - x0, y - y0)[3] == 0]
    assert {(x0, y0), (x1, y0), (x0, y1), (x1, y1)} <= set(uncovered)
    return uncovered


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


def _new_drawing(qtbot, theme):
    """A shown, active window with a new drawing and its empty canvas picture."""
    win = Main_Window()
    qtbot.addWidget(win)
    win.set_theme(theme)
    win.new_document(_SIZE, _SIZE)
    win.show()
    win.activateWindow()
    qtbot.waitUntil(lambda: QApplication.activeWindow() is win)
    record = win.active_tab()
    empty = _painted(record)
    assert all(colour[:3] != (0, 0, 0) for colour in empty.values())
    return win, record, empty


def _painted_indexed(qtbot, theme, colours):
    """An indexed drawing with every pixel on entry 2 and palette ``colours``."""
    win, record, empty = _new_drawing(qtbot, theme)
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
    return win, record, empty


def _run(qtbot, monkeypatch, win, record, command) -> None:
    """Select the command's pixels and run it as the window offers it."""
    record.view.set_selection(rect_mask(_SIZE, _SIZE, *_BOXES[command]))
    if command in ("delete_key", "shift_q"):
        record.view.setFocus()
        key, modifier = (
            (Qt.Key.Key_Delete, Qt.KeyboardModifier.NoModifier)
            if command == "delete_key"
            else (Qt.Key.Key_Q, Qt.KeyboardModifier.ShiftModifier)
        )
        with qtbot.waitSignal(win._clear_action.triggered, timeout=1000):
            qtbot.keyClick(record.view, key, modifier)
    elif command == "rotate_cw":
        win._rotate_cw_action.trigger()
    elif command == "rotate_ccw":
        win._rotate_ccw_action.trigger()
    elif command == "scale":
        monkeypatch.setattr(
            Scale_Dialog, "exec", lambda self: QDialog.DialogCode.Accepted
        )
        monkeypatch.setattr(Scale_Dialog, "target_size", lambda self: (2, 2))
        win._scale_action.trigger()
    else:
        monkeypatch.setattr(
            RotSprite_Dialog, "exec", lambda self: QDialog.DialogCode.Accepted
        )
        monkeypatch.setattr(RotSprite_Dialog, "angle", lambda self: _ANGLE)
        win._rotsprite_action.trigger()


def _expected(before, places, value):
    """``before`` with ``value`` in every one of ``places``."""
    expected = before.copy()
    for x, y in places:
        expected.set_pixel(x, y, value)
    return expected


@pytest.mark.parametrize("command", _TRANSFORMS)
def test_sc_l010_4_a_selection_transform_leaves_transparent_pixels(
    qtbot, theme, monkeypatch, command
):
    """SC-L010-4: the palette has a transparent entry that is not entry 0: every
    selection pixel the result does not cover is transparent, palette unchanged."""
    win, record, empty = _painted_indexed(qtbot, theme, _WITH_CLEAR)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    places = _removed_places(command)
    index = record.stack.index()

    _run(qtbot, monkeypatch, win, record, command)

    assert (
        sorted({int(buffer.data[y, x]) for x, y in places}),
        _not_painted_as(_painted(record), empty, places),
    ) == ([4], []), "(numbers in the removed places, removed places not empty)"
    assert buffer == _expected(before, places, 4)
    assert _entries(record) == _WITH_CLEAR
    assert record.stack.index() == index + 1


@pytest.mark.parametrize("command", ["delete_key", "shift_q"])
def test_sc_u008_3_delete_leaves_transparent_pixels(qtbot, theme, monkeypatch, command):
    """SC-U008-3: a converted drawing, one red pixel in a 3 by 3 selection:
    Delete, and separately Shift+Q: all nine transparent, palette unchanged."""
    win, record, empty = _new_drawing(qtbot, theme)
    record.scene.active_buffer().set_pixel(3, 3, RED)
    record.scene.refresh_all()
    win._to_indexed_action.trigger()
    assert record.document.mode is ColorMode.INDEXED
    palette = _entries(record)
    buffer = record.scene.active_buffer()
    clear = int(buffer.data[0, 0])
    assert clear != 0 and palette[clear][3] == 0, "control: empty is not entry 0"
    assert _painted(record)[(3, 3)] == RED
    places = _removed_places(command)

    _run(qtbot, monkeypatch, win, record, command)

    assert (
        sorted({int(buffer.data[y, x]) for x, y in places}),
        _not_painted_as(_painted(record), empty, places),
    ) == ([clear], []), "(numbers in the nine places, places not empty)"
    assert _entries(record) == palette


@pytest.mark.parametrize("command", _EVERY_COMMAND)
def test_sc_u009_4_one_undo_removes_the_operation_and_the_colour_it_added(
    qtbot, theme, monkeypatch, command
):
    """SC-U009-4: six colours, none transparent: one ``(0, 0, 0, 0)`` entry is
    added at the end; one Undo restores pixels and colours, one Redo both."""
    win, record, empty = _painted_indexed(qtbot, theme, _SIX)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    before_picture = _painted(record)
    places = _removed_places(command)
    assert _panel_colours(win) == _SIX
    index = record.stack.index()

    _run(qtbot, monkeypatch, win, record, command)

    after = buffer.copy()
    after_picture = _painted(record)
    assert (
        _entries(record),
        _panel_colours(win),
        _not_painted_as(after_picture, empty, places),
    ) == (
        _SIX + [CLEAR],
        _SIX + [CLEAR],
        [],
    ), "(palette, palette panel, removed places that are not empty)"
    assert after == _expected(before, places, 6)
    assert record.stack.index() == index + 1

    win._undo_action.trigger()
    assert record.stack.index() == index
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert _painted(record) == before_picture

    win._redo_action.trigger()
    assert buffer == after
    assert (_entries(record), _panel_colours(win)) == (_SIX + [CLEAR], _SIX + [CLEAR])
    assert _painted(record) == after_picture


@pytest.mark.parametrize("command", _EVERY_COMMAND)
def test_sc_u009_5_a_full_palette_keeps_colour_0(qtbot, theme, monkeypatch, command):
    """SC-U009-5: 256 colours, none transparent: the removed pixels hold colour 0
    and the palette is unchanged."""
    win, record, _empty = _painted_indexed(qtbot, theme, _FULL)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    places = _removed_places(command)
    index = record.stack.index()

    _run(qtbot, monkeypatch, win, record, command)

    assert buffer == _expected(before, places, 0)
    assert {_painted(record)[place] for place in places} == {BLACK}
    assert _entries(record) == _FULL
    assert record.stack.index() == index + 1
    win._undo_action.trigger()
    assert buffer == before
    assert _entries(record) == _FULL


def _write_dangling(record, places) -> None:
    """Give ``places`` the number with no entry, painted as the last colour."""
    buffer = record.scene.active_buffer()
    for x, y in places:
        buffer.set_pixel(x, y, _DANGLING)
    record.scene.refresh_all()
    painted = _painted(record)
    assert {painted[place] for place in places} == {
        _SIX[-1]
    }, "control: a number with no entry is painted as the last colour"


def test_sc_u008_3_delete_also_clears_a_far_pixel_that_held_the_added_number(
    qtbot, theme, monkeypatch
):
    """SC-U008-3, REQ-P2-LOGIC-038, ADR-0081 D1: one pixel far outside the
    selection already holds the number the new entry takes. After Delete and
    after Redo it is painted transparent too; after Undo it shows the last colour
    again."""
    win, record, empty = _painted_indexed(qtbot, theme, _SIX)
    far = (12, 12)
    places = _removed_places("delete_key")
    assert far not in places
    _write_dangling(record, [far])
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    before_picture = _painted(record)
    assert _panel_colours(win) == _SIX
    index = record.stack.index()

    _run(qtbot, monkeypatch, win, record, "delete_key")

    after = buffer.copy()
    after_picture = _painted(record)
    assert (
        _entries(record),
        _panel_colours(win),
        _not_painted_as(after_picture, empty, places),
        _not_painted_as(after_picture, empty, [far]),
    ) == (
        _SIX + [CLEAR],
        _SIX + [CLEAR],
        [],
        [],
    ), "(palette, palette panel, places not empty, far pixel not empty)"
    assert after == _expected(before, places, _DANGLING)
    others = [p for p in after_picture if p != far and p not in places]
    assert _not_painted_as(after_picture, before_picture, others) == []
    assert record.stack.index() == index + 1

    win._undo_action.trigger()
    assert record.stack.index() == index
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert _painted(record)[far] == _SIX[-1]
    assert _painted(record) == before_picture

    win._redo_action.trigger()
    assert buffer == after
    assert (_entries(record), _panel_colours(win)) == (_SIX + [CLEAR], _SIX + [CLEAR])
    assert _painted(record) == after_picture


def test_sc_u008_3_delete_over_pixels_that_all_hold_the_added_number(
    qtbot, theme, monkeypatch
):
    """SC-U008-3, REQ-P2-LOGIC-038, ADR-0081 D1: every selected pixel already
    holds the number the new entry takes. Delete changes no number, and is still
    one step that adds one entry and paints the selection transparent."""
    win, record, empty = _painted_indexed(qtbot, theme, _SIX)
    places = _removed_places("delete_key")
    _write_dangling(record, places)
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    before_picture = _painted(record)
    assert _panel_colours(win) == _SIX
    index = record.stack.index()

    _run(qtbot, monkeypatch, win, record, "delete_key")

    after_picture = _painted(record)
    assert (
        _entries(record),
        _panel_colours(win),
        _not_painted_as(after_picture, empty, places),
    ) == (
        _SIX + [CLEAR],
        _SIX + [CLEAR],
        [],
    ), "(palette, palette panel, places not empty)"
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


@pytest.mark.parametrize("axis", ["horizontal", "vertical"])
def test_sc_l038_4_a_flip_of_a_pixel_without_an_entry_adds_no_colour(
    qtbot, theme, axis
):
    """SC-L038-4, REQ-P2-UI-009, ADR-0081 D1: a flip leaves no removed place, so
    a selection holding the number with no entry adds none: the palette panel
    does not change, after the flip, its Undo and its Redo.

    Named guard: it passes on the window that passes no palette to the flip."""
    win, record, _empty = _painted_indexed(qtbot, theme, _SIX)
    x0, y0, x1, y1 = 2, 2, 5, 4
    held = (x0, y0)
    moved = (x1, y0) if axis == "horizontal" else (x0, y1)
    _write_dangling(record, [held])
    buffer = record.scene.active_buffer()
    before = buffer.copy()
    before_picture = _painted(record)
    assert _panel_colours(win) == _SIX
    index = record.stack.index()
    record.view.set_selection(rect_mask(_SIZE, _SIZE, x0, y0, x1, y1))

    action = win._flip_h_action if axis == "horizontal" else win._flip_v_action
    action.trigger()

    after = buffer.copy()
    after_picture = _painted(record)
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert after == _expected(_expected(before, [held], 2), [moved], _DANGLING)
    assert after_picture == {**before_picture, held: _SIX[2], moved: _SIX[-1]}
    assert record.stack.index() == index + 1

    win._undo_action.trigger()
    assert buffer == before
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert _painted(record) == before_picture

    win._redo_action.trigger()
    assert buffer == after
    assert (_entries(record), _panel_colours(win)) == (_SIX, _SIX)
    assert _painted(record) == after_picture
