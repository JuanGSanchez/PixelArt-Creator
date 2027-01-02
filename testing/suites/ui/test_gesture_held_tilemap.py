"""No command while a gesture is held: the tilemap canvas (REQ-P1-UI-027).

``SC-P1-UI-027-19`` (every tilemap tool with every key: 12 cases), ``-20`` (the
flip and turn keys during a stamp gesture), ``-21`` (Undo started without a key),
and one case more: releasing the right button does not end a stamp drag.

Every test drives a shown ``Main_Window`` in both themes: the mouse events are
real ``QTest`` events on the tilemap canvas's viewport, the keys are sent to the
window through Qt (its window handle, so that the window's shortcuts are used as
for a typed key), and "the command has not run" is read during the gesture and
again after the release.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.selection import rect_mask
from pixelart_creator.logic.tilemap import Tilemap
from pixelart_creator.logic.tileset import Tileset
from pixelart_creator.ui.main_window import Main_Window
from testing.suites.ui.conftest import RED

LEFT = Qt.MouseButton.LeftButton
RIGHT = Qt.MouseButton.RightButton
NO_MOD = Qt.KeyboardModifier.NoModifier
CTRL = Qt.KeyboardModifier.ControlModifier

_TILE = 16
#: The cells the tests read; every gesture and set-up step stays inside them.
_GRID = [(x, y) for y in range(6) for x in range(6)]
#: The brush tile.
_GID = 1

_TOOLS = ["stamp", "eraser", "rectangle-fill"]
#: name -> (key, modifier). The tilemap tools have no key of their own, so "the
#: key of a tool" is a paint-tool letter (Q, the eraser; the pencil is in use).
_KEYS = {
    "ctrl-z": (Qt.Key.Key_Z, CTRL),
    "ctrl-y": (Qt.Key.Key_Y, CTRL),
    "delete": (Qt.Key.Key_Delete, NO_MOD),
    "tool-letter": (Qt.Key.Key_Q, NO_MOD),
}
#: The press cell and the cells moved to; the key or command comes after the
#: first move.
_PATHS = {
    "stamp": [(1, 1), (2, 1), (3, 1)],
    "eraser": [(1, 1), (2, 1), (3, 1)],
    "rectangle-fill": [(1, 1), (2, 2), (3, 2)],
}


# --------------------------------------------------------------------------- #
# The window, the gesture, the state                                           #
# --------------------------------------------------------------------------- #


@pytest.fixture(autouse=True)
def _no_button_left_held():
    """A test that fails in the middle of a gesture must not leave the button down."""
    yield
    for button in (LEFT, RIGHT):
        if QGuiApplication.mouseButtons() & button:
            QTest.mouseRelease(QWidget(), button)


def _asymmetric_tileset() -> Tileset:
    """One tile that looks different after a flip or a quarter turn."""
    source = PixelBuffer(_TILE, _TILE, ColorMode.RGBA)
    source.data[0, 1] = (230, 30, 30, 255)
    source.data[0, 2] = (30, 190, 60, 255)
    source.data[5, 0] = (40, 90, 220, 255)
    return Tileset(source, tile_width=_TILE, tile_height=_TILE, first_gid=_GID)


def _new_window(qtbot, theme: str, prefilled=()):
    """A shown window whose drawing has one tilemap; ``prefilled`` cells are stamped
    outside the undo history. Returns ``(window, tab record, tilemap)``."""
    win = Main_Window()
    qtbot.addWidget(win)
    win.set_theme(theme)
    win.new_document(32, 32)
    record = win.active_tab()
    tileset = _asymmetric_tileset()
    tilemap = Tilemap(tile_width=_TILE, tile_height=_TILE)
    tilemap.make_attach_tileset_command(tileset).execute()
    tilemap.make_add_layer_command(name="Layer 1").execute()
    record.document.make_add_tileset_command(tileset).execute()
    record.document.make_add_tilemap_command(tilemap).execute()
    for x, y in prefilled:
        tilemap.make_stamp_command(0, x, y, _GID).execute()
    win._rebind_active_tilemap()
    win.resize(1400, 1000)
    win.show()
    win.activateWindow()
    assert QTest.qWaitForWindowActive(win), "the window did not become active"
    canvas = win._tilemap_canvas
    canvas.set_brush_gid(_GID)
    canvas.centerOn(QPointF(3 * _TILE, 3 * _TILE))
    canvas.setFocus()
    assert QApplication.focusWidget() is canvas
    return win, record, tilemap


def _point(win: Main_Window, cell) -> QPoint:
    canvas = win._tilemap_canvas
    x, y = cell
    point = canvas.mapFromScene(QPointF((x + 0.5) * _TILE, (y + 0.5) * _TILE))
    assert canvas.viewport().rect().contains(point), f"cell {cell} is not in view"
    return point


def _press(win: Main_Window, cell, button=LEFT) -> None:
    QTest.mousePress(win._tilemap_canvas.viewport(), button, NO_MOD, _point(win, cell))


def _move(win: Main_Window, cell) -> None:
    QTest.mouseMove(win._tilemap_canvas.viewport(), _point(win, cell))


def _release(win: Main_Window, cell, button=LEFT) -> None:
    QTest.mouseRelease(
        win._tilemap_canvas.viewport(), button, NO_MOD, _point(win, cell)
    )


def _click(win: Main_Window, cell) -> None:
    _press(win, cell)
    _release(win, cell)


def _key(win: Main_Window, name: str) -> None:
    key, modifier = _KEYS[name]
    QTest.keyClick(win.windowHandle(), key, modifier)


def _choose_tool(win: Main_Window, tool: str) -> None:
    {
        "stamp": win._stamp_action,
        "eraser": win._erase_tile_action,
        "rectangle-fill": win._fill_tile_action,
    }[tool].trigger()


def _cells(tilemap: Tilemap) -> dict:
    return {cell: tilemap.layers[0].get(*cell) for cell in _GRID}


def _steps(record) -> tuple:
    stack = record.stack
    return (
        stack.count(),
        stack.index(),
        tuple(stack.text(i) for i in range(stack.count())),
    )


def _state(win: Main_Window, record, tilemap) -> dict:
    """What a command of the four keys could change."""
    selection = record.view.active_selection()
    return {
        "cells": _cells(tilemap),
        "steps": _steps(record),
        "drawing": record.scene.active_buffer().data.tobytes(),
        "selection": None if selection is None else selection.bounds(),
        "paint tool": win._active_tool_id,
        "tools checked": sorted(
            name for name, action in win._tool_actions.items() if action.isChecked()
        ),
        "tilemap tool": win._tilemap_canvas.active_tool(),
    }


def _undo_everything(win: Main_Window) -> None:
    for _ in range(50):
        if not win._undo_action.isEnabled():
            return
        win._undo_action.trigger()
    raise AssertionError("Undo never ran out")


def _given(qtbot, theme: str, tool: str):
    """A tilemap with one step to undo and one to redo, ``tool`` chosen.

    The paint canvas also has a selection over a painted pixel, so that Delete
    is a command that would have something to do. Returns ``(window, record,
    tilemap, cells before the first step)``.
    """
    prefilled = _PATHS["eraser"] if tool == "eraser" else ()
    win, record, tilemap = _new_window(qtbot, theme, prefilled)
    record.scene.active_buffer().set_pixel(2, 2, RED)
    record.view.set_selection(rect_mask(32, 32, 1, 1, 3, 3))
    at_start = _cells(tilemap)
    _click(win, (0, 4))
    _click(win, (1, 4))
    win._undo_action.trigger()
    assert win._undo_action.isEnabled() and win._redo_action.isEnabled()
    _choose_tool(win, tool)
    win._tilemap_canvas.setFocus()
    assert QApplication.focusWidget() is win._tilemap_canvas
    return win, record, tilemap, at_start


def _gesture(win: Main_Window, tool: str, during=None) -> None:
    """Press, move, ``during()``, move on, release."""
    first, second, third = _PATHS[tool]
    _press(win, first)
    _move(win, second)
    if during is not None:
        during()
    _move(win, third)
    _release(win, third)


def _without_the_key(qtbot, theme: str, tool: str) -> dict:
    """The state after the same gesture with no key and no command (the control)."""
    win, record, tilemap, _at_start = _given(qtbot, theme, tool)
    _gesture(win, tool)
    state = _state(win, record, tilemap)
    win.close()
    return state


def _expected_cells(tool: str, before: dict) -> dict:
    """``before`` with what the whole gesture of ``tool`` puts there."""
    expected = dict(before)
    if tool == "rectangle-fill":
        for cell in [(x, y) for x in (1, 2, 3) for y in (1, 2)]:
            expected[cell] = _GID
    else:
        for cell in _PATHS[tool]:
            expected[cell] = 0 if tool == "eraser" else _GID
    return expected


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-19: every tool with every key                                   #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("key", list(_KEYS))
@pytest.mark.parametrize("tool", _TOOLS)
def test_sc_p1_ui_027_19_a_key_does_nothing_during_a_tilemap_gesture(
    qtbot, theme, tool, key
):
    """SC-P1-UI-027-19: not run during or after; tiles and undo steps as without."""
    reference = _without_the_key(qtbot, theme, tool)
    win, record, tilemap, at_start = _given(qtbot, theme, tool)
    before = _cells(tilemap)

    def _press_the_key() -> None:
        during = _state(win, record, tilemap)
        _key(win, key)
        after_key = _state(win, record, tilemap)
        changed = [name for name in during if during[name] != after_key[name]]
        assert changed == [], f"the command of {key} ran during the gesture"

    _gesture(win, tool, during=_press_the_key)

    after = _state(win, record, tilemap)
    changed = [name for name in reference if reference[name] != after[name]]
    assert changed == [], "not as after the same gesture without the key"
    assert after["cells"] == _expected_cells(tool, before), "control: the gesture"
    _undo_everything(win)
    assert _cells(tilemap) == at_start


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-20: flip and turn while tiles are being stamped                 #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "key", [Qt.Key.Key_H, Qt.Key.Key_V, Qt.Key.Key_R], ids=["H", "V", "R"]
)
def test_sc_p1_ui_027_20_flip_and_turn_keys_do_nothing_while_stamping(
    qtbot, theme, key
):
    """SC-P1-UI-027-20: every cell holds the tile in the same position; after the
    release the key flips or turns it as it does today."""
    win, _record, tilemap = _new_window(qtbot, theme)
    canvas = win._tilemap_canvas
    flags = canvas.stamp_flags()
    cells = [(1, 1), (2, 1), (3, 1), (4, 1)]

    _press(win, cells[0])
    _move(win, cells[1])
    QTest.keyClick(win.windowHandle(), key)
    _move(win, cells[2])
    _move(win, cells[3])
    _release(win, cells[3])

    stamped = [tilemap.layers[0].get(*cell) for cell in cells]
    assert stamped == [_GID] * 4, f"the tile changed position in mid-stroke: {stamped}"
    assert canvas.stamp_flags() == flags

    QTest.keyClick(win.windowHandle(), key)

    assert canvas.stamp_flags() != flags, "after the release the key does nothing"
    _click(win, (5, 1))
    assert tilemap.layers[0].get(5, 1) != _GID


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-21: a command started without a key                             #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("tool", _TOOLS)
def test_sc_p1_ui_027_21_undo_without_a_key_does_nothing_on_the_tilemap(
    qtbot, theme, tool
):
    """SC-P1-UI-027-21: Undo, run as a menu item runs it, during the gesture."""
    win, record, tilemap, at_start = _given(qtbot, theme, tool)
    before = _cells(tilemap)

    def _run_undo() -> None:
        during = _state(win, record, tilemap)
        win._undo_action.trigger()
        after_undo = _state(win, record, tilemap)
        changed = [name for name in during if during[name] != after_undo[name]]
        assert changed == [], "the Undo ran during the gesture"

    _gesture(win, tool, during=_run_undo)

    assert _cells(tilemap) == _expected_cells(tool, before)
    _undo_everything(win)
    assert _cells(tilemap) == at_start


# --------------------------------------------------------------------------- #
# One case more: only the left button's release ends the gesture               #
# --------------------------------------------------------------------------- #


def test_req_p1_ui_027_releasing_the_right_button_does_not_end_a_stamp_drag(
    qtbot, theme
):
    """REQ-P1-UI-027 (plan 7.2): the stamp drag goes on after a right-button click,
    and commands are still refused; the left release ends it."""
    win, record, tilemap = _new_window(qtbot, theme)

    _press(win, (1, 1))
    _move(win, (2, 1))
    _press(win, (2, 1), RIGHT)
    _release(win, (2, 1), RIGHT)
    assert QGuiApplication.mouseButtons() == LEFT, "control: the left is still held"
    _move(win, (3, 1))

    assert tilemap.layers[0].get(3, 1) == _GID, "the right release ended the drag"
    held = _steps(record)
    win._undo_action.trigger()
    assert _steps(record) == held, "the gesture is no longer held"

    _release(win, (3, 1))
    assert record.stack.index() == 3
    win._undo_action.trigger()
    assert record.stack.index() == 2, "after the left release Undo works again"
