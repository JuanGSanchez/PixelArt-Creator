"""No command runs while a gesture is held: the main canvas (REQ-P1-UI-027).

A gesture is held from the press of the left button with a tool that works by
dragging until its release. Every gesture here is made of **real mouse events**
on the canvas of a real ``Main_Window``, so Qt itself reports the button as
down, and every key goes through Qt to the widget that has the keyboard. A
direct handler call would leave Qt seeing no button and would prove nothing.
Two events the ``QTest`` helpers cannot make are built and sent to the canvas
while the real button stays down: a move with Ctrl held, and a wheel notch.

Mapping (spec Gherkin to tests; phase-1-ui-canvas, ``SC-P1-UI-027-N``):

- ``-1`` to ``-5`` -- what an eraser stroke, a pencil stroke and a drag of
  lifted pixels keep when Ctrl+Z or Delete is pressed.
- ``-6`` -- every tool that works by dragging with Ctrl+Z, Ctrl+Y, Delete and
  the key of another tool (40 cases for each theme).
- ``-7`` to ``-10`` -- the keys after the release; Enter, Esc, Ctrl and Space.
- ``-12`` to ``-15`` -- where the keyboard is: a search field, Tab, Shift+Tab.
- ``-16`` and ``-18`` -- a command started without a key; Ctrl+wheel.
- ``-24`` and ``-25`` -- a lost release; a change of tab.
- ``-26`` and ``-29`` -- the keyboard in a docked or a floating panel.
- ``-27`` -- an edit received from another person.
- ``-11`` has no test of its own: it is this module passing on macOS, where
  Qt's Ctrl is the Command key. Nothing here is skipped or left out there.
- ``-28`` cannot be tested from inside the program (the Mac's own menu bar).

The last section has no scenario id (the requirement itself): Save pressed in a
text field, and the locks of Undo and Redo (a running automation, a playing
timelapse).

The tests of the section "What the design rests on" pin ADR-0082 and plan
section 7: the menu items, what D4 lets run, every window command with a key,
the Mac's menu bar as far as a headless run reaches, and the rest.

Modal dialogs and message boxes are replaced for every test: they record that
they were asked for and answer "cancel", so a command that wrongly runs fails
by name and never blocks the run. Every test runs in both themes through the
autouse ``theme`` fixture.
"""

from __future__ import annotations

import ast
import threading
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QAction,
    QContextMenuEvent,
    QGuiApplication,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QWheelEvent,
)
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QListWidget,
    QMenu,
    QMenuBar,
    QMessageBox,
    QWidget,
)

import pixelart_creator
from pixelart_creator.data.project_io import FILE_SUFFIX
from pixelart_creator.logic import scripting, sync_protocol
from pixelart_creator.logic.convergence import make_raster_op
from pixelart_creator.logic.pixel_buffer import ColorMode
from pixelart_creator.logic.realtime_apply import encode_update
from pixelart_creator.logic.scripting import ParamSchema
from pixelart_creator.logic.selection import rect_mask
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.rotsprite_dialog import RotSprite_Dialog
from pixelart_creator.ui.tools import (
    DitherTool,
    EllipseTool,
    EraserTool,
    LassoTool,
    LineTool,
    PencilTool,
    RectangleTool,
    RectSelectTool,
)
from testing.suites.ui._ui_helpers import (
    prepare_for_click,
    real_move_pixel,
    real_press_pixel,
    real_release_pixel,
    viewport_point_for_pixel,
)

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
RED = (230, 30, 30, 255)
GREEN = (30, 190, 60, 255)
BLUE = (40, 90, 220, 255)
YELLOW = (240, 220, 40, 255)
MAGENTA = (255, 0, 255, 255)
CLEAR = (0, 0, 0, 0)

#: Six colours, none transparent.
_SIX = [BLACK, WHITE, RED, GREEN, BLUE, YELLOW]
#: A palette whose entry 4 is transparent, so lifted pixels have an empty place.
_WITH_CLEAR = [BLACK, WHITE, RED, GREEN, CLEAR, BLUE]

_NONE = Qt.KeyboardModifier.NoModifier
_CTRL = Qt.KeyboardModifier.ControlModifier
_SHIFT = Qt.KeyboardModifier.ShiftModifier
_ALT = Qt.KeyboardModifier.AltModifier
_LEFT = Qt.MouseButton.LeftButton
_MIDDLE = Qt.MouseButton.MiddleButton

_CTRL_Z = (Qt.Key.Key_Z, _CTRL)
_CTRL_Y = (Qt.Key.Key_Y, _CTRL)


# --------------------------------------------------------------------------- #
# No test may block on a dialog, or leave a button held for the next one.     #
# --------------------------------------------------------------------------- #


@pytest.fixture(autouse=True)
def opened(monkeypatch):
    """The dialogs a test asked for, by name; each is answered "cancel"."""
    asked: list = []

    def _answer(name, value):
        def _fn(*_args, **_kwargs):
            asked.append(name)
            return value

        return _fn

    def _exec(dialog, *_args, **_kwargs):
        asked.append(type(dialog).__name__)
        return QDialog.DialogCode.Rejected

    cancel = QMessageBox.StandardButton.Cancel
    monkeypatch.setattr(QDialog, "exec", _exec)
    monkeypatch.setattr(QMessageBox, "exec", _exec)
    for kind in ("warning", "information", "critical", "question"):
        monkeypatch.setattr(
            QMessageBox, kind, staticmethod(_answer(f"box:{kind}", cancel))
        )
    for kind in ("getOpenFileName", "getSaveFileName"):
        monkeypatch.setattr(QFileDialog, kind, staticmethod(_answer(kind, ("", ""))))
    monkeypatch.setattr(
        QInputDialog, "getText", staticmethod(_answer("getText", ("", False)))
    )
    yield asked

    held = QGuiApplication.mouseButtons()
    for button in (_LEFT, _MIDDLE, Qt.MouseButton.RightButton):
        if held & button:
            QTest.mouseRelease(QWidget(), button)
    popup = QApplication.activePopupWidget()
    while popup is not None:
        popup.hide()
        popup = QApplication.activePopupWidget()


# --------------------------------------------------------------------------- #
# The window, the gestures and the keys.                                      #
# --------------------------------------------------------------------------- #


def _window(qtbot, theme, width: int = 16, height: int = 16):
    """A shown, active window with a new drawing; the keyboard on its canvas."""
    win = Main_Window()
    qtbot.addWidget(win)
    win.set_theme(theme)
    win.show()
    qtbot.waitExposed(win)
    win.activateWindow()
    win.new_document(width, height)
    record = win.active_tab()
    prepare_for_click(record.view)
    _canvas_keyboard(win, record.view)
    return win, record


def _canvas_keyboard(win, view) -> None:
    win.activateWindow()
    view.setFocus()
    QApplication.processEvents()
    assert QApplication.focusWidget() is view, "control: the canvas has the keyboard"


def _key(key, modifiers=_NONE) -> None:
    """One key press and release, delivered to the widget that has the keyboard."""
    target = QApplication.focusWidget()
    assert target is not None, "control: some widget has the keyboard"
    QTest.keyClick(target, key, modifiers)


def _pick(win, tool_class) -> None:
    win._tool_actions[tool_class.tool_id].trigger()


def _press(view, place, modifiers=_NONE) -> None:
    real_press_pixel(view, *place, modifier=modifiers)
    assert QGuiApplication.mouseButtons() & _LEFT, "control: Qt sees the button down"


def _drag(view, *places, modifiers=_NONE) -> None:
    """Move to each place with the button held."""
    for place in places:
        if modifiers == _NONE:
            real_move_pixel(view, *place)
            continue
        point = viewport_point_for_pixel(view, *place)
        event = QMouseEvent(
            QEvent.Type.MouseMove,
            QPointF(point),
            QPointF(view.viewport().mapToGlobal(point)),
            Qt.MouseButton.NoButton,
            _LEFT,
            modifiers,
        )
        QApplication.sendEvent(view.viewport(), event)


def _release(view, place, modifiers=_NONE) -> None:
    real_release_pixel(view, *place, modifier=modifiers)


def _stroke(view, *places) -> None:
    """A whole gesture: press the first place, drag the rest, release the last."""
    _press(view, places[0])
    _drag(view, *places[1:])
    _release(view, places[-1])


def _row(y, first=3, last=9) -> list:
    return [(x, y) for x in range(first, last + 1)]


def _select(view, x0, y0, x1, y1) -> None:
    # The buffer's size, not the scene's: tiled mode shows a 3 x 3 scene.
    buffer = view.scene().active_buffer()
    view.set_selection(rect_mask(buffer.width, buffer.height, x0, y0, x1, y1))


# --------------------------------------------------------------------------- #
# What the drawing and the window hold.                                       #
# --------------------------------------------------------------------------- #


def _buffer(record):
    return record.scene.active_buffer()


def _data(record):
    return _buffer(record).data.copy()


def _entries(record) -> list:
    return [tuple(colour) for colour in record.document.palette.colors()]


def _painted_places(record) -> set:
    """The places of an RGBA drawing that are not transparent."""
    data = _buffer(record).data
    ys, xs = data[:, :, 3].nonzero()
    return {(int(x), int(y)) for x, y in zip(xs, ys)}


def _changed_places(record, before) -> set:
    """The places whose pixel differs from ``before``."""
    different = _buffer(record).data != before
    if different.ndim == 3:
        different = different.any(axis=2)
    ys, xs = different.nonzero()
    return {(int(x), int(y)) for x, y in zip(xs, ys)}


def _without_colour(record) -> int:
    """How many pixels of an indexed drawing use a number with no palette entry."""
    return int((_buffer(record).data >= len(record.document.palette)).sum())


def _selected(mask):
    if mask is None or mask.is_empty:
        return None
    x0, y0, x1, y1 = mask.bounds()
    return frozenset(
        (x, y)
        for y in range(y0, y1 + 1)
        for x in range(x0, x1 + 1)
        if mask.is_selected(x, y)
    )


def _state(win, record) -> dict:
    """Everything a command could change."""
    document = record.document
    controller = record.view.floating_controller()
    return {
        "pixels": tuple(
            layer.buffer.data.tobytes()
            for frame in document.frames
            for layer in frame.layers
        ),
        "mode": document.mode,
        "size": (document.width, document.height),
        "frames": len(document.frames),
        "frame shown": record.scene.frame_index,
        "palette": _entries(record),
        "selection": _selected(record.view.active_selection()),
        "lifted": (controller.is_active(), controller.is_copy()),
        "tool": (win._active_tool_id, record.view.active_tool().tool_id),
        "checked": [
            tool for tool, action in win._tool_actions.items() if action.isChecked()
        ],
        "steps": (record.stack.index(), record.stack.count()),
    }


def _differs(first: dict, second: dict) -> list:
    return [name for name in first if first[name] != second[name]]


def _painted(record) -> dict:
    """What the canvas paints at the centre of every pixel of a 16 x 16 drawing."""
    image = QImage(64, 64, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    record.scene.render(painter, QRectF(image.rect()), QRectF(0, 0, 16, 16))
    painter.end()
    return {
        (x, y): image.pixelColor(x * 4 + 2, y * 4 + 2).getRgb()
        for y in range(16)
        for x in range(16)
    }


def _indexed_window(qtbot, theme, colours, fill: int):
    """An indexed drawing with exactly ``colours``, every pixel entry ``fill``."""
    win, record = _window(qtbot, theme)
    _buffer(record).data[:, :] = RED
    record.scene.refresh_all()
    win._to_indexed_action.trigger()
    assert record.document.mode is ColorMode.INDEXED
    record.document.palette.replace(list(colours))
    win._on_palette_edited()
    _buffer(record).data[:, :] = fill
    record.scene.refresh_all()
    assert _entries(record) == list(colours)
    prepare_for_click(record.view)
    _canvas_keyboard(win, record.view)
    return win, record


def _add_colour_by_hand(win, record, colour) -> int:
    """The palette editor's own "Add" button; the new colour is then in hand."""
    steps = record.stack.index()
    win._set_active_color(colour)
    win._palette_editor._add_button.click()
    assert record.stack.index() == steps + 1, "control: adding by hand is a step"
    win._set_active_color(colour)
    index = _entries(record).index(colour)
    assert record.view.active_index() == index
    return index


def _search_field(win) -> QLineEdit:
    win._asset_search_dock.show()
    win._asset_search_dock.raise_()
    QApplication.processEvents()
    field = win._asset_search_dock.findChild(QLineEdit)
    assert field is not None and field.isVisible()
    return field


#: The two panels that are not text fields: (dock, list inside it, floating).
_PANELS = ("docked panel", "floating panel")


def _panel(win, place):
    """A panel list that can take the keyboard, docked or in its own window."""
    if place == "docked panel":
        dock, holder = win._palette_dock, win._palette_panel
    else:
        dock, holder = win._editor_dock, win._palette_editor
        dock.setFloating(True)
    dock.show()
    dock.raise_()
    QApplication.processEvents()
    listing = holder.findChild(QListWidget)
    assert listing is not None and listing.count() >= 2
    assert dock.isFloating() is (place == "floating panel")
    return listing


def _give_keyboard(widget) -> None:
    widget.window().activateWindow()
    widget.setFocus()
    QApplication.processEvents()
    assert QApplication.focusWidget() is widget, "control: the panel has the keyboard"


class _Seen(QObject):
    """Records the events of the chosen types that reach a widget; takes none."""

    def __init__(self, widget, *types) -> None:
        super().__init__(widget)
        self.events: list = []
        self._types = types
        widget.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if event.type() in self._types:
            key = event.key() if isinstance(event, QKeyEvent) else None
            self.events.append((event.type(), key))
        return False


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-1 to -5: what a gesture keeps when a key is pressed.           #
# --------------------------------------------------------------------------- #


def _set_kind(win, record, kind: str) -> None:
    if kind == "pixel-perfect":
        win._pixel_perfect_action.trigger()
        assert win._pixel_perfect_action.isChecked()
    elif kind == "tiled":
        win._tiled_action.trigger()
        assert win._tiled_action.isChecked()
        prepare_for_click(record.view)
    _canvas_keyboard(win, record.view)


@pytest.mark.parametrize("order", ["drag-then-key", "key-then-drag"])
@pytest.mark.parametrize("kind", ["plain", "pixel-perfect", "tiled"])
def test_sc_p1_ui_027_1_ctrl_z_during_an_eraser_stroke_does_nothing(
    qtbot, theme, kind, order
):
    """SC-P1-UI-027-1: both eraser strokes stay whole, seven colours, two steps."""
    win, record = _indexed_window(qtbot, theme, _SIX, fill=2)
    original = _data(record)
    _pick(win, EraserTool)
    first, second = _row(4), _row(9)
    _stroke(record.view, first[0], first[-1])
    assert _entries(record) == _SIX + [CLEAR], "control: the first stroke adds it"
    _set_kind(win, record, kind)
    steps = record.stack.index()

    _press(record.view, second[0])
    if order == "drag-then-key":
        _drag(record.view, second[3], second[-1])
    at_key = _state(win, record)
    _key(*_CTRL_Z)
    ran_during = _differs(at_key, _state(win, record))
    if order == "key-then-drag":
        _drag(record.view, second[3], second[-1])
    _release(record.view, second[-1])

    assert ran_during == [], "Ctrl+Z changed this while the button was held"
    both = first + second
    assert _without_colour(record) == 0
    assert _entries(record) == _SIX + [CLEAR]
    assert [int(_buffer(record).data[y, x]) for x, y in both] == [6] * len(both)
    assert record.stack.index() == steps + 1

    win._undo_action.trigger()
    assert [int(_buffer(record).data[y, x]) for x, y in second] == [2] * 7
    assert [int(_buffer(record).data[y, x]) for x, y in first] == [6] * 7
    assert _entries(record) == _SIX + [CLEAR]
    win._undo_action.trigger()
    assert (_buffer(record).data == original).all()
    assert _entries(record) == _SIX


@pytest.mark.parametrize("kind", ["plain", "pixel-perfect", "tiled"])
def test_sc_p1_ui_027_2_delete_during_an_eraser_stroke_does_nothing(qtbot, theme, kind):
    """SC-P1-UI-027-2: only the erased pixels change, in one step."""
    win, record = _indexed_window(qtbot, theme, _SIX, fill=2)
    _pick(win, EraserTool)
    _set_kind(win, record, kind)
    _select(record.view, 3, 4, 5, 6)
    path = [(3, 5), (4, 5), (5, 5)]
    before = _data(record)
    steps = record.stack.index()

    _press(record.view, path[0])
    at_key = _state(win, record)
    _key(Qt.Key.Key_Delete)
    ran_during = _differs(at_key, _state(win, record))
    _drag(record.view, *path[1:])
    _release(record.view, path[-1])

    assert ran_during == [], "Delete changed this while the button was held"
    assert _changed_places(record, before) == set(path)
    assert record.stack.index() == steps + 1
    assert _without_colour(record) == 0
    win._undo_action.trigger()
    assert (_buffer(record).data == before).all()
    assert _entries(record) == _SIX
    assert _without_colour(record) == 0


def test_sc_p1_ui_027_3_ctrl_z_during_a_pencil_stroke_in_an_rgba_drawing(qtbot, theme):
    """SC-P1-UI-027-3: both strokes whole; two Undos leave no painted pixel."""
    win, record = _window(qtbot, theme)
    original = _data(record)
    first, second = _row(2), _row(6)
    _stroke(record.view, first[0], first[-1])
    steps = record.stack.index()

    _press(record.view, second[0])
    _drag(record.view, second[3])
    _key(*_CTRL_Z)
    index_during = record.stack.index()
    _drag(record.view, second[-1])
    _release(record.view, second[-1])

    assert index_during == steps, "Ctrl+Z took a step while the button was held"
    assert _painted_places(record) == set(first + second)
    win._undo_action.trigger()
    win._undo_action.trigger()
    assert (_buffer(record).data == original).all()
    assert _painted_places(record) == set()


@pytest.mark.parametrize("tool", [PencilTool, LineTool, RectangleTool])
def test_sc_p1_ui_027_4_ctrl_z_while_drawing_with_a_colour_added_by_hand(
    qtbot, theme, tool
):
    """SC-P1-UI-027-4: the palette keeps the colour; two Undos, pixels first."""
    win, record = _indexed_window(qtbot, theme, _SIX, fill=2)
    _pick(win, tool)
    new = _add_colour_by_hand(win, record, MAGENTA)
    before = _data(record)
    steps = record.stack.index()

    _press(record.view, (3, 5))
    _drag(record.view, (6, 7))
    at_key = _state(win, record)
    _key(*_CTRL_Z)
    ran_during = _differs(at_key, _state(win, record))
    _drag(record.view, (9, 9))
    _release(record.view, (9, 9))

    assert ran_during == [], "Ctrl+Z changed this while the button was held"
    assert _entries(record) == _SIX + [MAGENTA]
    drawn = _changed_places(record, before)
    assert drawn, "control: the gesture drew something"
    assert {int(_buffer(record).data[y, x]) for x, y in drawn} == {new}
    assert _without_colour(record) == 0
    assert record.stack.index() == steps + 1

    win._undo_action.trigger()
    assert (_buffer(record).data == before).all()
    assert _entries(record) == _SIX + [MAGENTA]
    win._undo_action.trigger()
    assert _entries(record) == _SIX


@pytest.mark.parametrize("mode", ["move", "copy"])
def test_sc_p1_ui_027_5_ctrl_z_while_dragging_lifted_pixels_of_an_added_colour(
    qtbot, theme, mode
):
    """SC-P1-UI-027-5: the colour stays; the first Undo takes back the drag only."""
    win, record = _indexed_window(qtbot, theme, _WITH_CLEAR, fill=4)
    new = _add_colour_by_hand(win, record, MAGENTA)
    source = _row(8)
    _stroke(record.view, source[0], source[-1])
    _pick(win, RectSelectTool)
    _select(record.view, 3, 8, 9, 8)
    before = _data(record)
    modifiers = _CTRL if mode == "copy" else _NONE
    steps = record.stack.index()

    _press(record.view, (4, 8), modifiers)
    _drag(record.view, (4, 10), modifiers=modifiers)
    assert record.view.floating_controller().is_active()
    _key(*_CTRL_Z)
    index_during = record.stack.index()
    _drag(record.view, (4, 12), modifiers=modifiers)
    _release(record.view, (4, 12), modifiers)

    assert index_during == steps, "Ctrl+Z took a step while the button was held"
    assert _entries(record) == _WITH_CLEAR + [MAGENTA]
    put_down = [(x, 12) for x, _y in source]
    assert [int(_buffer(record).data[y, x]) for x, y in put_down] == [new] * 7
    assert _without_colour(record) == 0
    assert record.stack.index() == steps + 1
    win._undo_action.trigger()
    assert (_buffer(record).data == before).all()
    assert _entries(record) == _WITH_CLEAR + [MAGENTA]


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-6: every dragging tool with every key.                         #
# --------------------------------------------------------------------------- #

#: tool -> (tool class, the three places of the gesture, modifiers, selection,
#: the key of another tool).
_WIDE = (1, 4, 13, 12)
_LIFTED = (3, 8, 9, 8)
_GESTURES = {
    "pencil": (PencilTool, [(3, 10), (6, 10), (9, 10)], _NONE, _WIDE, Qt.Key.Key_Q),
    "eraser": (EraserTool, [(3, 8), (6, 8), (9, 8)], _NONE, _WIDE, Qt.Key.Key_A),
    "dither": (DitherTool, [(3, 6), (6, 9), (9, 11)], _NONE, _WIDE, Qt.Key.Key_A),
    "line": (LineTool, [(3, 6), (6, 9), (9, 11)], _NONE, _WIDE, Qt.Key.Key_A),
    "rectangle": (
        RectangleTool,
        [(3, 6), (6, 9), (9, 11)],
        _NONE,
        _WIDE,
        Qt.Key.Key_A,
    ),
    "ellipse": (EllipseTool, [(3, 6), (6, 9), (9, 11)], _NONE, _WIDE, Qt.Key.Key_A),
    "rectangle-select": (
        RectSelectTool,
        [(0, 2), (4, 6), (6, 9)],
        _NONE,
        _WIDE,
        Qt.Key.Key_A,
    ),
    "lasso-select": (
        LassoTool,
        [(0, 2), (14, 2), (14, 9)],
        _NONE,
        _WIDE,
        Qt.Key.Key_A,
    ),
    "move": (
        RectSelectTool,
        [(4, 8), (4, 10), (4, 12)],
        _NONE,
        _LIFTED,
        Qt.Key.Key_A,
    ),
    "copy": (
        RectSelectTool,
        [(4, 8), (4, 10), (4, 12)],
        _CTRL,
        _LIFTED,
        Qt.Key.Key_A,
    ),
}


def _window_with_history(qtbot, theme, tool: str):
    """One step to undo and one to redo, painted pixels and an active selection."""
    tool_class, _places, _modifiers, selection, _other = _GESTURES[tool]
    win, record = _window(qtbot, theme)
    win._set_active_color(RED)
    for y in (8, 1, 14):
        _stroke(record.view, (3, y), (9, y))
    win._undo_action.trigger()
    assert record.stack.canUndo() and record.stack.canRedo()
    _pick(win, tool_class)
    _select(record.view, *selection)
    _canvas_keyboard(win, record.view)
    return win, record


def _gesture(win, record, tool: str, during=None):
    """Make the gesture of ``tool``; ``during`` runs half-way, button held."""
    _class, places, modifiers, _selection, _other = _GESTURES[tool]
    _press(record.view, places[0], modifiers)
    _drag(record.view, places[1], modifiers=modifiers)
    before = _state(win, record)
    if during is not None:
        during()
    ran = _differs(before, _state(win, record))
    _drag(record.view, places[2], modifiers=modifiers)
    _release(record.view, places[2], modifiers)
    return ran


#: (tool, theme) -> (the state before the gesture, the state after it), made
#: with no key. Built once: the four keys of a tool are compared with the same.
_CONTROLS: dict = {}


def _control(qtbot, theme, tool: str):
    if (tool, theme) not in _CONTROLS:
        win, record = _window_with_history(qtbot, theme, tool)
        setup = _state(win, record)
        _gesture(win, record, tool)
        after = _state(win, record)
        assert _differs(setup, after), "control: the gesture alone does something"
        win.hide()
        _CONTROLS[(tool, theme)] = (setup, after)
    return _CONTROLS[(tool, theme)]


@pytest.mark.parametrize("key", ["ctrl-z", "ctrl-y", "delete", "tool-key"])
@pytest.mark.parametrize("tool", list(_GESTURES))
def test_sc_p1_ui_027_6_no_key_command_runs_during_a_gesture(qtbot, theme, tool, key):
    """SC-P1-UI-027-6: the gesture with the key ends as the gesture without it."""
    other = _GESTURES[tool][4]
    pressed = {
        "ctrl-z": _CTRL_Z,
        "ctrl-y": _CTRL_Y,
        "delete": (Qt.Key.Key_Delete, _NONE),
        "tool-key": (other, _NONE),
    }[key]
    setup, control = _control(qtbot, theme, tool)

    win, record = _window_with_history(qtbot, theme, tool)
    assert _differs(setup, _state(win, record)) == [], "control: the same start"
    ran_during = _gesture(win, record, tool, during=lambda: _key(*pressed))

    assert (ran_during, _differs(control, _state(win, record))) == (
        [],
        [],
    ), "(changed by the key while held, different after the release)"


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-7 to -10: after the release, and the keys that still act.      #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("earlier", ["no-earlier-step", "one-earlier-stroke"])
def test_sc_p1_ui_027_7_the_keys_work_again_after_the_release(qtbot, theme, earlier):
    """SC-P1-UI-027-7: the next Ctrl+Z takes back the stroke, whole, in one step."""
    win, record = _window(qtbot, theme)
    if earlier == "one-earlier-stroke":
        _stroke(record.view, (3, 2), (9, 2))
    before = _data(record)
    steps = record.stack.index()

    _press(record.view, (3, 6))
    _drag(record.view, (6, 6))
    _key(*_CTRL_Z)
    _drag(record.view, (9, 6))
    _release(record.view, (9, 6))
    _key(*_CTRL_Z)

    assert (_buffer(record).data == before).all()
    assert record.stack.index() == steps


def _lifted_window(qtbot, theme):
    """Row 8 painted and selected, the rectangle selection tool in hand."""
    win, record = _window(qtbot, theme)
    win._set_active_color(RED)
    _stroke(record.view, (3, 8), (9, 8))
    _pick(win, RectSelectTool)
    _select(record.view, *_LIFTED)
    _canvas_keyboard(win, record.view)
    return win, record


@pytest.mark.parametrize("mode", ["move", "copy"])
@pytest.mark.parametrize("key", ["enter", "escape"])
def test_sc_p1_ui_027_8_enter_and_esc_still_act_during_the_drag(
    qtbot, theme, key, mode
):
    """SC-P1-UI-027-8: Enter puts down in one step; Esc restores and adds none."""
    win, record = _lifted_window(qtbot, theme)
    before = _data(record)
    steps = record.stack.index()
    modifiers = _CTRL if mode == "copy" else _NONE

    _press(record.view, (4, 8), modifiers)
    _drag(record.view, (4, 12), modifiers=modifiers)
    assert record.view.floating_controller().is_active()
    _key(Qt.Key.Key_Return if key == "enter" else Qt.Key.Key_Escape)
    during = (record.view.floating_controller().is_active(), record.stack.index())
    _release(record.view, (4, 12), modifiers)

    if key == "enter":
        assert during == (False, steps + 1)
        kept = set(_row(8)) if mode == "copy" else set()
        assert _painted_places(record) == set(_row(12)) | kept
        assert record.stack.index() == steps + 1
    else:
        assert during == (False, steps)
        assert (_buffer(record).data == before).all()
        assert record.stack.index() == steps


def test_sc_p1_ui_027_9_ctrl_still_switches_a_move_to_a_copy(qtbot, theme):
    """SC-P1-UI-027-9: Ctrl held during the drag shows a copy, origin intact."""
    win, record = _lifted_window(qtbot, theme)
    steps = record.stack.index()

    _press(record.view, (4, 8))
    _drag(record.view, (4, 10))
    controller = record.view.floating_controller()
    assert (controller.is_active(), controller.is_copy()) == (True, False)
    QTest.keyPress(record.view, Qt.Key.Key_Control, _CTRL)
    _drag(record.view, (4, 12), modifiers=_CTRL)
    shown = _painted(record)
    copying = controller.is_copy()
    _release(record.view, (4, 12), _CTRL)
    QTest.keyRelease(record.view, Qt.Key.Key_Control, _NONE)

    assert copying
    assert [shown[place] for place in _row(8)] == [RED] * 7, "the origin is intact"
    assert [shown[place] for place in _row(12)] == [RED] * 7, "the copy is shown"
    assert _painted_places(record) == set(_row(8) + _row(12))
    assert record.stack.index() == steps + 1


def test_sc_p1_ui_027_10_space_still_reaches_the_canvas_during_a_gesture(qtbot, theme):
    """SC-P1-UI-027-10: Space kept after the release pans and paints nothing."""
    win, record = _window(qtbot, theme)
    view = record.view
    _press(view, (3, 8))
    _drag(view, (6, 8))
    QTest.keyPress(view, Qt.Key.Key_Space)
    _drag(view, (9, 8))
    _release(view, (9, 8))
    painted = _data(record)
    steps = record.stack.index()
    start = viewport_point_for_pixel(view, 8, 8)
    end = viewport_point_for_pixel(view, 2, 2)
    bars = (view.horizontalScrollBar().value(), view.verticalScrollBar().value())

    QTest.mousePress(view.viewport(), _LEFT, _NONE, start)
    QTest.mouseMove(view.viewport(), end)
    QTest.mouseRelease(view.viewport(), _LEFT, _NONE, end)
    QTest.keyRelease(view, Qt.Key.Key_Space)

    assert (
        view.horizontalScrollBar().value(),
        view.verticalScrollBar().value(),
    ) != bars, "the view did not pan"
    assert (_buffer(record).data == painted).all()
    assert record.stack.index() == steps


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-12 to -15: where the keyboard is.                              #
# --------------------------------------------------------------------------- #

_WORD = "safeword"


def _type(word: str) -> None:
    """Type ``word`` letter by letter into the widget that has the keyboard."""
    for letter in word:
        _key(getattr(Qt.Key, f"Key_{letter.upper()}"))


def test_sc_p1_ui_027_12_typing_in_a_search_field_is_not_blocked(qtbot, theme):
    """SC-P1-UI-027-12: the letters of tool keys go into the field."""
    win, record = _window(qtbot, theme)
    _stroke(record.view, (3, 8), (9, 8))
    before = _state(win, record)
    field = _search_field(win)
    QTest.mouseClick(field, _LEFT)
    assert QApplication.focusWidget() is field

    _type(_WORD)

    assert field.text() == _WORD
    assert _differs(before, _state(win, record)) == []


def test_sc_p1_ui_027_13_a_press_on_the_canvas_takes_the_keyboard(qtbot, theme):
    """SC-P1-UI-027-13: from a search field to a stroke that Ctrl+Z cannot break."""
    win, record = _indexed_window(qtbot, theme, _SIX, fill=2)
    win._set_active_color(WHITE)
    first, second = _row(4), _row(9)
    _stroke(record.view, first[0], first[-1])
    field = _search_field(win)
    field.setText("house")
    _give_keyboard(field)

    _press(record.view, second[0])
    focus_at_press = QApplication.focusWidget() is record.view
    _drag(record.view, second[-1])
    _key(*_CTRL_Z)
    _release(record.view, second[-1])

    assert focus_at_press, "the press did not give the canvas the keyboard"
    assert [int(_buffer(record).data[y, x]) for x, y in first] == [1] * 7
    assert [int(_buffer(record).data[y, x]) for x, y in second] == [1] * 7
    assert field.text() == "house"


def test_sc_p1_ui_027_14_keys_go_to_the_text_field_during_a_gesture(qtbot, theme):
    """SC-P1-UI-027-14: every letter reaches the field; the stroke is one step."""
    win, record = _window(qtbot, theme)
    field = _search_field(win)
    steps = record.stack.index()
    tool = win._active_tool_id

    _press(record.view, (3, 8))
    _drag(record.view, (6, 8))
    _give_keyboard(field)
    _type(_WORD)
    _drag(record.view, (9, 8))
    _release(record.view, (9, 8))

    assert field.text() == _WORD
    assert win._active_tool_id == tool
    assert _painted_places(record) == set(_row(8))
    assert record.stack.index() == steps + 1


@pytest.mark.parametrize(
    "key, modifiers",
    [(Qt.Key.Key_Tab, _NONE), (Qt.Key.Key_Backtab, _SHIFT)],
    ids=["tab", "shift-tab"],
)
def test_sc_p1_ui_027_15_tab_does_not_take_the_keyboard_during_a_gesture(
    qtbot, theme, key, modifiers
):
    """SC-P1-UI-027-15: the canvas keeps the keyboard until the release."""
    win, record = _indexed_window(qtbot, theme, _SIX, fill=2)
    win._set_active_color(WHITE)
    first, second = _row(4), _row(9)
    _stroke(record.view, first[0], first[-1])

    _press(record.view, second[0])
    _drag(record.view, second[3])
    _key(key, modifiers)
    kept = QApplication.focusWidget() is record.view
    _key(*_CTRL_Z)
    _drag(record.view, second[-1])
    _release(record.view, second[-1])

    assert kept, "the key moved the keyboard during the gesture"
    assert [int(_buffer(record).data[y, x]) for x, y in first + second] == [1] * 14
    _canvas_keyboard(win, record.view)
    _key(key, modifiers)
    assert QApplication.focusWidget() is not record.view, "after the release"


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-16 and -18: commands that start without a key.                 #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("command", ["rotate", "rotsprite", "undo", "to-rgba"])
def test_sc_p1_ui_027_16_a_command_without_a_key_does_nothing(
    qtbot, theme, monkeypatch, opened, command
):
    """SC-P1-UI-027-16: a rotation, a RotSprite, Undo, Convert to RGBA."""
    win, record = _indexed_window(qtbot, theme, _SIX, fill=2)
    win._set_active_color(WHITE)
    _stroke(record.view, (3, 4), (8, 4))
    assert record.stack.canUndo()
    _pick(win, EraserTool)
    _select(record.view, 3, 4, 8, 6)

    def _accept(dialog, *_args):
        opened.append(type(dialog).__name__)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(RotSprite_Dialog, "exec", _accept)
    monkeypatch.setattr(RotSprite_Dialog, "angle", lambda _dialog: 90.0)
    action = {
        "rotate": win._rotate_cw_action,
        "rotsprite": win._rotsprite_action,
        "undo": win._undo_action,
        "to-rgba": win._to_rgba_action,
    }[command]
    assert action.isEnabled(), "control: the command can be started"
    path = [(3, 5), (4, 5), (5, 5)]
    before = _data(record)
    steps = record.stack.index()

    _press(record.view, path[0])
    at_command = _state(win, record)
    action.trigger()
    ran_during = _differs(at_command, _state(win, record))
    _drag(record.view, *path[1:])
    _release(record.view, path[-1])

    assert (ran_during, opened) == ([], []), "(changed by the command, dialogs asked)"
    assert record.document.mode is ColorMode.INDEXED
    assert _changed_places(record, before) == set(path)
    assert _without_colour(record) == 0
    assert record.stack.index() == steps + 1
    win._undo_action.trigger()
    assert (_buffer(record).data == before).all()
    assert _entries(record) == _SIX
    assert _without_colour(record) == 0


def _four_frames(win, record) -> None:
    """Four frames, the second one shown."""
    for _ in range(3):
        win._on_canvas_add_frame_requested()
    win._navigate_to_frame(1)
    assert (len(record.document.frames), record.scene.frame_index) == (4, 1)
    _canvas_keyboard(win, record.view)


def _wheel(view, place, modifiers, buttons) -> None:
    """One notch of the wheel towards the user over ``place``."""
    point = viewport_point_for_pixel(view, *place)
    event = QWheelEvent(
        QPointF(point),
        QPointF(view.viewport().mapToGlobal(point)),
        QPoint(),
        QPoint(0, -120),
        buttons,
        modifiers,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(view.viewport(), event)


def _alphas(record) -> list:
    """Which places are painted, frame by frame."""
    return [
        int((frame.layers[0].buffer.data[:, :, 3] > 0).sum())
        for frame in record.document.frames
    ]


def test_sc_p1_ui_027_18_ctrl_wheel_does_not_change_the_frame(qtbot, theme):
    """SC-P1-UI-027-18: frame 2 stays shown and takes the whole stroke."""
    win, record = _window(qtbot, theme)
    _four_frames(win, record)

    _press(record.view, (3, 8))
    _drag(record.view, (6, 8))
    _wheel(record.view, (6, 8), _CTRL, _LEFT)
    shown_during = record.scene.frame_index
    _drag(record.view, (9, 8))
    _release(record.view, (9, 8))

    assert shown_during == 1, "Ctrl+wheel changed the frame during the stroke"
    assert record.scene.frame_index == 1
    assert _alphas(record) == [0, 7, 0, 0]
    _wheel(record.view, (6, 8), _CTRL, Qt.MouseButton.NoButton)
    assert record.scene.frame_index == 2, "after the release Ctrl+wheel works"


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-24 and -25: a gesture that ends without a release.             #
# --------------------------------------------------------------------------- #


def _take_the_release(qtbot, win, record, window: str) -> None:
    """Open ``window`` over the canvas, let it take the release, close it."""
    seen = _Seen(record.view.viewport(), QEvent.Type.MouseButtonRelease)
    if window == "popup":
        other = QMenu(win)
        other.addAction("Nothing").setEnabled(False)
        other.popup(win.mapToGlobal(win.rect().center()))
    else:
        other = QDialog(win)
        other.setModal(True)
        other.resize(120, 80)
        other.show()
    QApplication.processEvents()
    QTest.mouseRelease(other, _LEFT)
    QApplication.processEvents()
    other.close()
    QApplication.processEvents()
    record.view.viewport().removeEventFilter(seen)
    assert seen.events == [], "control: the canvas never got the release"
    assert not QGuiApplication.mouseButtons() & _LEFT, "control: the button is up"
    _canvas_keyboard(win, record.view)


def _two_strokes_one_held(qtbot, theme):
    """One finished stroke on row 4 and a second, still held, on row 9."""
    win, record = _window(qtbot, theme)
    _stroke(record.view, (3, 4), (9, 4))
    _press(record.view, (3, 9))
    _drag(record.view, (9, 9))
    return win, record


@pytest.mark.parametrize("window", ["dialog", "popup"])
def test_sc_p1_ui_027_24_a_lost_release_ends_the_stroke_at_its_last_point(
    qtbot, theme, window
):
    """SC-P1-UI-027-24: a move with no button paints nothing; one step each."""
    win, record = _two_strokes_one_held(qtbot, theme)
    _take_the_release(qtbot, win, record, window)

    real_move_pixel(record.view, 12, 12)
    real_move_pixel(record.view, 13, 13)

    assert _painted_places(record) == set(_row(4) + _row(9))
    _key(*_CTRL_Z)
    assert _painted_places(record) == set(_row(4))


@pytest.mark.parametrize("window", ["dialog", "popup"])
def test_sc_p1_ui_027_24_a_lost_release_leaves_nothing_blocked(qtbot, theme, window):
    """SC-P1-UI-027-24, spec "A release that never reaches the canvas": with no
    move of the mouse, the next key works and takes back the second stroke."""
    win, record = _two_strokes_one_held(qtbot, theme)
    _take_the_release(qtbot, win, record, window)

    _key(*_CTRL_Z)

    assert _painted_places(record) == set(_row(4))
    _key(Qt.Key.Key_Q)
    assert win._active_tool_id == EraserTool.tool_id


@pytest.mark.parametrize("window", ["dialog", "popup"])
def test_sc_p1_ui_027_24_after_a_lost_release_a_key_and_a_command_still_work(
    qtbot, theme, window
):
    """SC-P1-UI-027-24, ADR-0082 D3: a lost release must not block the window."""
    win, record = _two_strokes_one_held(qtbot, theme)
    _take_the_release(qtbot, win, record, window)

    _key(Qt.Key.Key_Q)
    win._select_all_action.trigger()
    win._on_canvas_add_frame_requested()

    assert win._active_tool_id == EraserTool.tool_id
    assert record.view.active_selection() is not None
    assert len(record.document.frames) == 2


def _two_drawings(qtbot, theme):
    """Two drawings, the first one shown; the launch tab is left alone."""
    win, first = _window(qtbot, theme)
    win.new_document(16, 16)
    second = win.active_tab()
    prepare_for_click(second.view)
    win._tab_widget.setCurrentIndex(win._tabs_data.index(first))
    assert win.active_tab() is first
    _canvas_keyboard(win, first.view)
    return win, first, second


@pytest.mark.parametrize("then", ["released-at-once", "mouse-goes-on"])
def test_sc_p1_ui_027_25_a_change_of_tab_ends_the_stroke_as_one_step(
    qtbot, theme, then
):
    """SC-P1-UI-027-25: the step is in before the other tab is shown."""
    win, first, second = _two_drawings(qtbot, theme)
    other = _data(second)
    steps = (first.stack.index(), second.stack.index())

    _press(first.view, (3, 8))
    _drag(first.view, (6, 8))
    win._tab_widget.setCurrentIndex(win._tabs_data.index(second))
    QApplication.processEvents()
    index_at_switch = first.stack.index()
    end = (6, 8)
    if then == "mouse-goes-on":
        end = (12, 12)
        _drag(second.view, (9, 10), end)
    _release(second.view, end)

    assert index_at_switch == steps[0] + 1, "the stroke was not ended at the switch"
    assert win.active_tab() is second
    assert (second.document.frames[0].layers[0].buffer.data == other).all()
    assert second.stack.index() == steps[1]
    assert _painted_places(first) == set(_row(8, 3, 6))
    assert first.stack.index() == steps[0] + 1


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-26 and -29: the keyboard in a panel.                           #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("place", _PANELS)
def test_sc_p1_ui_027_26_ctrl_z_does_nothing_when_a_panel_has_the_keyboard(
    qtbot, theme, place
):
    """SC-P1-UI-027-26: both strokes whole; after the release Ctrl+Z works."""
    win, record = _window(qtbot, theme)
    listing = _panel(win, place)
    _canvas_keyboard(win, record.view)
    _stroke(record.view, (3, 4), (9, 4))
    steps = record.stack.index()

    _press(record.view, (3, 9))
    _drag(record.view, (6, 9))
    _give_keyboard(listing)
    _key(*_CTRL_Z)
    index_during = record.stack.index()
    _drag(record.view, (9, 9))
    _release(record.view, (9, 9))

    assert index_during == steps, "Ctrl+Z took a step while the button was held"
    assert _painted_places(record) == set(_row(4) + _row(9))
    _give_keyboard(listing)
    _key(*_CTRL_Z)
    assert _painted_places(record) == set(_row(4))


@pytest.mark.parametrize("place", _PANELS)
def test_sc_p1_ui_027_26_a_refused_tool_letter_is_not_handed_to_the_panel(
    qtbot, theme, place
):
    """SC-P1-UI-027-26, plan 7.3: no tool change, and no search letter either."""
    win, record = _window(qtbot, theme)
    listing = _panel(win, place)
    _canvas_keyboard(win, record.view)
    tool = win._active_tool_id

    _press(record.view, (3, 9))
    _drag(record.view, (6, 9))
    _give_keyboard(listing)
    row = listing.currentRow()
    seen = _Seen(listing, QEvent.Type.KeyPress)
    _key(Qt.Key.Key_Q)
    handed = list(seen.events)
    _drag(record.view, (9, 9))
    _release(record.view, (9, 9))

    assert (win._active_tool_id, handed, listing.currentRow()) == (tool, [], row)


@pytest.mark.parametrize("place", _PANELS)
def test_sc_p1_ui_027_26_an_arrow_still_works_in_the_panel_during_a_stroke(
    qtbot, theme, place
):
    """SC-P1-UI-027-26, spec "In a panel": a key the panel uses itself works."""
    win, record = _window(qtbot, theme)
    listing = _panel(win, place)
    # Control, no stroke: where Down goes from the first row of this list.
    listing.setCurrentRow(0)
    _give_keyboard(listing)
    _key(Qt.Key.Key_Down)
    expected = listing.currentRow()
    assert expected > 0, "control: Down moves in this list"
    listing.setCurrentRow(0)
    _canvas_keyboard(win, record.view)

    _press(record.view, (3, 9))
    _drag(record.view, (6, 9))
    _give_keyboard(listing)
    _key(Qt.Key.Key_Down)
    row = listing.currentRow()
    _drag(record.view, (9, 9))
    _release(record.view, (9, 9))

    assert row == expected
    assert _painted_places(record) == set(_row(9))


@pytest.mark.parametrize("place", _PANELS)
@pytest.mark.parametrize("command", ["select-all", "save"])
def test_sc_p1_ui_027_29_select_all_and_save_do_nothing_from_a_panel(
    qtbot, theme, tmp_path, opened, command, place
):
    """SC-P1-UI-027-29: Ctrl+A and Ctrl+S, refused while held, work afterwards."""
    win, record = _window(qtbot, theme)
    listing = _panel(win, place)
    _canvas_keyboard(win, record.view)
    path = tmp_path / f"drawing{FILE_SUFFIX}"
    assert win.save_document(str(path), record)
    _stroke(record.view, (3, 1), (9, 1))
    saved = path.read_bytes()
    _select(record.view, 3, 4, 5, 6)
    selection = _selected(record.view.active_selection())
    steps = record.stack.index()
    key = Qt.Key.Key_A if command == "select-all" else Qt.Key.Key_S

    _press(record.view, (3, 5))
    _drag(record.view, (4, 5))
    _give_keyboard(listing)
    _key(key, _CTRL)
    during = (_selected(record.view.active_selection()), path.read_bytes() == saved)
    _drag(record.view, (5, 5))
    _release(record.view, (5, 5))

    assert during == (selection, True), "(selection, file unchanged) while held"
    assert _selected(record.view.active_selection()) == selection
    assert path.read_bytes() == saved
    assert opened == []
    assert _painted_places(record) == set(_row(1) + _row(5, 3, 5))
    assert record.stack.index() == steps + 1
    _give_keyboard(listing)
    _key(key, _CTRL)
    if command == "select-all":
        assert len(_selected(record.view.active_selection())) == 16 * 16
    else:
        assert path.read_bytes() != saved


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-27: an edit received from another person.                      #
# --------------------------------------------------------------------------- #


def _receive_a_pixel(win, record, place, colour) -> None:
    """Deliver another person's pixel through the window's real-time session."""
    source = record.document.frames[0].layers[0]
    theirs = source.buffer.data.copy()
    theirs[:, :] = 0
    theirs[place[1], place[0]] = colour
    operation = make_raster_op(
        theirs,
        frame_index=0,
        layer_id=source.layer_id,
        tile_x=0,
        tile_y=1,
        logical_clock=7,
        site_id=99,
    )
    frame = sync_protocol.encode_update("shared", encode_update((operation,)))
    win._realtime_session._on_frame("shared", frame)
    QApplication.processEvents()


@pytest.mark.parametrize("tool", [PencilTool, LineTool, RectangleTool, DitherTool])
def test_sc_p1_ui_027_27_a_received_edit_during_a_stroke_is_not_dropped(
    qtbot, theme, tool
):
    """SC-P1-UI-027-27: applied at once; Undo takes back the stroke alone."""
    # 128 high: two 64-pixel update tiles, so the received one is not the
    # stroke's. High and narrow, because the docks leave the canvas narrow.
    win, record = _window(qtbot, theme, 16, 128)
    win._realtime_session.set_document(record.document)
    win._set_active_color(RED)
    _pick(win, tool)
    _canvas_keyboard(win, record.view)
    remote = (10, 100)
    steps = record.stack.index()

    _press(record.view, (3, 5))
    _drag(record.view, (8, 9))
    _receive_a_pixel(win, record, remote, GREEN)
    arrived_at_once = remote in _painted_places(record)
    _drag(record.view, (12, 12))
    _release(record.view, (12, 12))

    assert arrived_at_once
    assert record.stack.index() == steps + 1
    stroke = _painted_places(record) - {remote}
    assert {(3, 5), (12, 12)} & stroke, "control: the stroke drew something"
    assert remote in _painted_places(record)
    win._undo_action.trigger()
    assert _painted_places(record) == {remote}


# --------------------------------------------------------------------------- #
# What the design rests on (ADR-0082, plan section 7).                        #
# --------------------------------------------------------------------------- #


def _held_pencil(record) -> None:
    _press(record.view, (3, 9))
    _drag(record.view, (6, 9))


def _finish_pencil(record) -> None:
    _drag(record.view, (9, 9))
    _release(record.view, (9, 9))


@pytest.mark.parametrize("command", ["undo", "redo"])
def test_sc_p1_ui_027_16_undo_and_redo_started_as_a_menu_item_are_refused(
    qtbot, theme, command
):
    """SC-P1-UI-027-16 (spec "A command that starts without a key"; plan 7.9
    door 3): the window's own Undo and Redo actions, as a menu item runs them."""
    win, record = _window(qtbot, theme)
    for y in (2, 4):
        _stroke(record.view, (3, y), (9, y))
    win._undo_action.trigger()
    action = win._undo_action if command == "undo" else win._redo_action
    assert action.isEnabled()
    steps = (record.stack.index(), record.stack.count())

    _held_pencil(record)
    action.trigger()
    during = (record.stack.index(), record.stack.count())
    _finish_pencil(record)

    assert during == steps, "the menu item ran while the button was held"
    assert _painted_places(record) == set(_row(2) + _row(9))


def test_req_p1_ui_027_select_all_started_without_a_key_still_runs(qtbot, theme):
    """ADR-0082 D4: nothing may put a check into the slot of Select All."""
    win, record = _window(qtbot, theme)

    _held_pencil(record)
    win._select_all_action.trigger()
    during = _selected(record.view.active_selection())
    _finish_pencil(record)

    assert during is not None and len(during) == 16 * 16
    assert _painted_places(record) == set(_row(9))


def test_req_p1_ui_027_save_started_without_a_key_still_runs(qtbot, theme, tmp_path):
    """ADR-0082 D4: nothing may put a check into the slot of Save."""
    win, record = _window(qtbot, theme)
    path = tmp_path / f"drawing{FILE_SUFFIX}"
    assert win.save_document(str(path), record)
    _stroke(record.view, (3, 1), (9, 1))
    saved = path.read_bytes()

    _held_pencil(record)
    win._save_action.trigger()
    written = path.read_bytes() != saved
    _finish_pencil(record)

    assert written


@pytest.mark.parametrize("button", ["plain", "ctrl"])
def test_req_p1_ui_027_the_middle_click_during_a_stroke(qtbot, theme, button):
    """ADR-0082 amendment, point 2: the plain middle click works during a stroke;
    Ctrl+middle click does not change the frame."""
    win, record = _window(qtbot, theme)
    _four_frames(win, record)
    win._favourites.add(MAGENTA)
    assert win._favourites.first() == MAGENTA
    win._set_active_color(BLUE)
    modifiers = _CTRL if button == "ctrl" else _NONE

    _held_pencil(record)
    point = viewport_point_for_pixel(record.view, 6, 9)
    QTest.mouseClick(record.view.viewport(), _MIDDLE, modifiers, point)
    during = (record.view.active_color(), record.scene.frame_index)
    assert QGuiApplication.mouseButtons() & _LEFT, "control: still held"
    _finish_pencil(record)

    assert during[1] == 1, "the frame changed during the stroke"
    assert during[0] == (MAGENTA if button == "plain" else BLUE)
    assert _alphas(record) == [0, 7, 0, 0]


def _window_commands(win) -> list:
    """Every action of the window that a key starts: (action, key sequence)."""
    contexts = (
        Qt.ShortcutContext.WindowShortcut,
        Qt.ShortcutContext.ApplicationShortcut,
    )
    return [
        (action, sequence)
        for action in win.findChildren(QAction)
        if action.shortcutContext() in contexts
        for sequence in action.shortcuts()
    ]


def _close_dialogs() -> None:
    for widget in QApplication.topLevelWidgets():
        if isinstance(widget, QDialog) and widget.isVisible():
            widget.close()
    QApplication.processEvents()


@pytest.mark.parametrize("place", ("canvas",) + _PANELS)
def test_req_p1_ui_027_every_window_command_with_a_key_is_guarded(qtbot, theme, place):
    """ADR-0082 D2 and amendment point 1: no action of the window that has a key
    runs while the button is held, wherever the keyboard is (not a text field).
    Each key is then shown to start its action from the same place."""
    win, record = _window(qtbot, theme)
    listing = None if place == "canvas" else _panel(win, place)
    commands = _window_commands(win)
    named = {sequence.toString() for _action, sequence in commands}
    assert {"Ctrl+Z", "Ctrl+Y", "Ctrl+A", "Ctrl+S", "Del", "F1", "A"} <= named
    assert len(commands) >= 28, sorted(named)
    colours = [RED, GREEN, BLUE, YELLOW, BLACK, WHITE]
    ran: list = []
    unreached: list = []

    def _arm(turn: int) -> None:
        """A step to undo, a step to redo, a selection, the pencil, a focus."""
        _close_dialogs()
        _canvas_keyboard(win, record.view)
        _pick(win, PencilTool)
        prepare_for_click(record.view)
        record.view.set_selection(None)
        for offset, y in ((0, 3), (1, 5)):
            win._set_active_color(colours[(turn + offset) % len(colours)])
            _stroke(record.view, (3, y), (9, y))
        win._undo_action.trigger()
        _select(record.view, 0, 0, 15, 15)

    def _keyboard() -> None:
        if listing is None:
            _canvas_keyboard(win, record.view)
        else:
            _give_keyboard(listing)

    for turn, (action, sequence) in enumerate(commands):
        combination = sequence[0]
        key, modifiers = combination.key(), combination.keyboardModifiers()
        count: list = []
        connection = action.triggered.connect(lambda *_a, seen=count: seen.append(1))

        _arm(2 * turn)
        win._set_active_color(MAGENTA)
        _press(record.view, (3, 12))
        _keyboard()
        count.clear()  # arming triggers the pencil and Undo actions itself
        _key(key, modifiers)
        if count:
            ran.append(sequence.toString())
        _release(record.view, (3, 12))

        _arm(2 * turn + 1)
        count.clear()
        _keyboard()
        _key(key, modifiers)
        if not count:
            unreached.append(sequence.toString())
        action.triggered.disconnect(connection)

    _close_dialogs()
    assert unreached == [], "control: these keys did not reach their action"
    assert ran == [], f"these commands ran while the button was held ({place})"


@pytest.mark.parametrize("place", _PANELS)
def test_req_p1_ui_027_the_system_menu_bar_is_answered_from_a_panel(
    qtbot, theme, monkeypatch, place
):
    """ADR-0082 amendment point 1, plan 7.3: with the menu bar the system's own,
    the question Qt asks before a menu key runs is answered during a stroke."""
    monkeypatch.setattr(QMenuBar, "isNativeMenuBar", lambda _bar: True)
    win, record = _window(qtbot, theme)
    listing = _panel(win, place)
    _canvas_keyboard(win, record.view)
    assert win.menuBar().isNativeMenuBar()

    def _taken() -> list:
        answers = []
        for key in (Qt.Key.Key_Z, Qt.Key.Key_A):
            event = QKeyEvent(QEvent.Type.ShortcutOverride, key, _CTRL)
            event.ignore()
            QApplication.sendEvent(listing, event)
            answers.append(event.isAccepted())
        return answers

    _give_keyboard(listing)
    idle_before = _taken()
    _held_pencil(record)
    _give_keyboard(listing)
    held = _taken()
    _finish_pencil(record)
    _give_keyboard(listing)

    assert idle_before == [False, False] == _taken(), "control: free without a stroke"
    assert held == [True, True], "(Ctrl+Z, Ctrl+A) not taken during the stroke"


@pytest.mark.parametrize("gesture", ["pencil", "rectangle-select"])
def test_req_p1_ui_027_a_lone_alt_leaves_the_keyboard_on_the_canvas(
    qtbot, theme, gesture
):
    """Plan 7.3: Alt pressed and released alone must not reach the menu bar."""
    win, record = _window(qtbot, theme)
    _pick(win, PencilTool if gesture == "pencil" else RectSelectTool)
    _canvas_keyboard(win, record.view)

    _press(record.view, (3, 9))
    _drag(record.view, (6, 11))
    _key(Qt.Key.Key_Alt)
    QApplication.processEvents()
    kept = QApplication.focusWidget() is record.view
    _drag(record.view, (9, 12))
    _release(record.view, (9, 12))

    assert kept, f"the keyboard went to {type(QApplication.focusWidget()).__name__}"


def test_req_p1_ui_027_f1_does_nothing_during_a_stroke(qtbot, theme):
    """Plan 7.3: F1, the one application-wide key, opens no guide."""
    win, record = _window(qtbot, theme)
    asked: list = []
    win._user_guide_action.triggered.connect(lambda *_a: asked.append(1))

    _held_pencil(record)
    _key(Qt.Key.Key_F1)
    during = len(asked)
    _finish_pencil(record)

    assert during == 0, "F1 ran during the stroke"
    _close_dialogs()
    _canvas_keyboard(win, record.view)
    _key(Qt.Key.Key_F1)
    assert asked, "control: F1 works without a stroke"
    _close_dialogs()


def test_req_p1_ui_027_a_menu_letter_does_nothing_during_a_stroke(
    _qt_auto_mnemonic_enabled, qtbot, theme
):
    """Plan 7.3: Alt and a menu's letter opens no menu."""
    win, record = _window(qtbot, theme)
    title = win._file_menu.title()
    letter = title[title.index("&") + 1].upper()
    key = getattr(Qt.Key, f"Key_{letter}")

    _held_pencil(record)
    _key(key, _ALT)
    QApplication.processEvents()
    opened_during = win._file_menu.isVisible()
    win._file_menu.hide()
    _canvas_keyboard(win, record.view)
    _finish_pencil(record)

    assert not opened_during, f"Alt+{letter} opened the menu during the stroke"
    _canvas_keyboard(win, record.view)
    _key(key, _ALT)
    QApplication.processEvents()
    assert win._file_menu.isVisible(), "control: the letter opens the menu"
    win._file_menu.hide()


def _menu_key(view) -> None:
    """The Menu key, then the context-menu request the platform sends for it."""
    QTest.keyClick(view, Qt.Key.Key_Menu)
    centre = view.rect().center()
    event = QContextMenuEvent(
        QContextMenuEvent.Reason.Keyboard, centre, view.mapToGlobal(centre)
    )
    QApplication.sendEvent(view, event)
    QApplication.processEvents()


def test_req_p1_ui_027_the_menu_key_does_nothing_during_a_stroke(qtbot, theme):
    """Plan 7.3: the keyboard's context-menu request opens no colour hub."""
    win, record = _window(qtbot, theme)

    _held_pencil(record)
    _menu_key(record.view)
    opened_during = win._colour_hub.isVisible()
    win._colour_hub.hide()
    _canvas_keyboard(win, record.view)
    _finish_pencil(record)

    assert not opened_during, "the Menu key opened the colour hub during the stroke"
    _canvas_keyboard(win, record.view)
    _menu_key(record.view)
    assert win._colour_hub.isVisible(), "control: the Menu key opens the hub"
    win._colour_hub.hide()


@pytest.mark.parametrize("how", ["key", "action"])
def test_req_p1_ui_027_a_refused_change_of_tool_leaves_the_button_checked(
    qtbot, theme, how
):
    """Plan 7.4: the button of the tool in use stays the checked one."""
    win, record = _window(qtbot, theme)
    pencil = win._tool_actions[PencilTool.tool_id]
    eraser = win._tool_actions[EraserTool.tool_id]

    _held_pencil(record)
    if how == "key":
        _key(Qt.Key.Key_Q)
    else:
        eraser.trigger()
    during = (pencil.isChecked(), eraser.isChecked())
    _finish_pencil(record)

    assert during == (True, False), "(pencil checked, eraser checked) while held"
    assert (pencil.isChecked(), eraser.isChecked()) == (True, False)
    assert win._active_tool_id == PencilTool.tool_id
    assert record.view.active_tool().tool_id == PencilTool.tool_id


def test_req_p1_ui_027_a_refused_job_is_not_stored_in_a_macro(
    qtbot, theme, monkeypatch
):
    """Plan 7.4: a result that arrives during a stroke is dropped, and the macro
    being recorded does not keep its operations."""
    win, record = _window(qtbot, theme)
    recorded: list = []
    monkeypatch.setattr(
        win._macro_controls, "add_recorded_ops", lambda ops: recorded.append(ops)
    )
    win._macro_controls._record_button.setChecked(True)
    assert win._macro_controls.is_recording()
    monkeypatch.setattr(win._automation_controller, "submit", lambda _job: 0)
    operation = object()

    def _result_arrives() -> None:
        command = record.document.make_add_frame_command(after_index=0)
        win._automation_controller.resultReady.emit(command)

    _canvas_keyboard(win, record.view)
    win._run_automation_ops([operation], "Job")
    _held_pencil(record)
    _result_arrives()
    during = (len(record.document.frames), list(recorded))
    _finish_pencil(record)

    assert during == (1, []), "(frames, operations recorded) while held"
    assert (len(record.document.frames), recorded) == (1, [])
    win._run_automation_ops([operation], "Job")
    _result_arrives()
    assert (len(record.document.frames), recorded) == (2, [[operation]]), "control"


def test_req_p1_ui_027_playback_goes_on_after_the_release(qtbot, theme):
    """Plan 7.5, ADR-0082 D4: the frame under the stroke stays until the release,
    then the running playback shows the other frames again."""
    win, record = _window(qtbot, theme)
    _four_frames(win, record)
    player = win._playback_controls
    ticks: list = []
    player.frameAdvanced.connect(lambda index: ticks.append(index))
    player.play()
    assert player.is_playing()
    qtbot.waitUntil(lambda: len(set(ticks)) >= 3, timeout=10000)

    _held_pencil(record)
    shown = record.scene.frame_index
    start = len(ticks)
    changed: list = []

    def _three_more_ticks() -> bool:
        if record.scene.frame_index != shown:
            changed.append(record.scene.frame_index)
        return len(ticks) >= start + 3

    qtbot.waitUntil(_three_more_ticks, timeout=10000)
    playing_while_held = player.is_playing()
    _finish_pencil(record)

    assert changed == [], "the frame shown changed while the button was held"
    assert playing_while_held and player.is_playing()
    qtbot.waitUntil(lambda: record.scene.frame_index != shown, timeout=10000)
    player.stop()


def _undo_redo_look(win) -> tuple:
    return tuple(
        (action.text(), action.isEnabled())
        for action in (win._undo_action, win._redo_action)
    )


def test_req_p1_ui_027_undo_and_redo_show_the_steps_text_and_state(qtbot, theme):
    """Plan 7.4: the two actions keep their texts and enabled state."""
    win, record = _window(qtbot, theme)
    empty = _undo_redo_look(win)
    assert empty == (("&Undo", False), ("&Redo", False))
    _stroke(record.view, (3, 2), (9, 2))
    name = record.stack.undoText()
    assert name
    assert _undo_redo_look(win) == ((f"&Undo {name}", True), ("&Redo", False))
    win._undo_action.trigger()
    assert _undo_redo_look(win) == (("&Undo", False), (f"&Redo {name}", True))


def test_req_p1_ui_027_a_refused_undo_keeps_the_texts_and_the_state(qtbot, theme):
    """Plan 7.4: nothing about the two actions changes while the button is held."""
    win, record = _window(qtbot, theme)
    _stroke(record.view, (3, 2), (9, 2))
    before = _undo_redo_look(win)

    _held_pencil(record)
    win._undo_action.trigger()
    during = _undo_redo_look(win)
    _finish_pencil(record)

    assert during == before
    name = record.stack.undoText()
    assert _undo_redo_look(win) == ((f"&Undo {name}", True), ("&Redo", False))


#: Where a command that is already applied is built outside ``ui/commands.py``:
#: (file under the package, function, command class). A new place must either sit
#: behind an entry check or push inside the guard's own step (plan 7.7).
_APPLIED_COMMAND_PLACES = [
    ("ui/main_window.py", "_on_canvas_size", "CanvasResizeCommand"),
    ("ui/main_window.py", "_on_clear_selection", "PaintCommand"),
    ("ui/tools/base.py", "to_command", "PaintCommand"),
]


def _calls_of(node, names, function="<module>"):
    """Every call of one of ``names`` below ``node``, with its function."""
    for child in ast.iter_child_nodes(node):
        inside = function
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            inside = child.name
        if isinstance(child, ast.Call):
            target = child.func
            called = getattr(target, "id", getattr(target, "attr", None))
            if called in names:
                yield inside, called
        yield from _calls_of(child, names, inside)


def test_req_p1_ui_027_the_places_that_build_an_applied_command_are_known():
    """Plan 7.7, ADR-0082 "Compliance": a new place is noticed."""
    package = Path(pixelart_creator.__file__).parent
    names = {"PaintCommand", "CanvasResizeCommand"}
    found: list = []
    read = 0
    for source in sorted(package.rglob("*.py")):
        relative = source.relative_to(package).as_posix()
        read += 1
        if relative == "ui/commands.py":
            continue
        tree = ast.parse(source.read_text(encoding="utf-8"))
        found.extend((relative, *call) for call in _calls_of(tree, names))

    assert read > 100, "control: the package was read"
    assert sorted(found) == _APPLIED_COMMAND_PLACES


# --------------------------------------------------------------------------- #
# A text field, and the locks of Undo and Redo (plan 7.3, 7.4).               #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("place", ["docked", "floating"])
def test_req_p1_ui_027_save_from_a_text_field_runs_during_a_stroke(
    qtbot, theme, tmp_path, opened, place
):
    """REQ-P1-UI-027, CL-18, plan 7.3: a search field inside a panel has the
    keyboard, so Ctrl+S does what it does today and Save runs; after the release
    the stroke is whole and one step."""
    win, record = _window(qtbot, theme)
    if place == "floating":
        win._asset_search_dock.setFloating(True)
    field = _search_field(win)
    assert win._asset_search_dock.isFloating() is (place == "floating")
    prepare_for_click(record.view)
    _canvas_keyboard(win, record.view)
    path = tmp_path / f"drawing{FILE_SUFFIX}"
    assert win.save_document(str(path), record)
    _stroke(record.view, (3, 1), (9, 1))
    saved = path.read_bytes()
    steps = record.stack.index()

    _press(record.view, (3, 5))
    _drag(record.view, (6, 5))
    _give_keyboard(field)
    _key(Qt.Key.Key_S, _CTRL)
    written = path.read_bytes() != saved
    assert QGuiApplication.mouseButtons() & _LEFT, "control: still held"
    _drag(record.view, (9, 5))
    _release(record.view, (9, 5))

    assert written, "Ctrl+S in the text field did not run Save"
    assert opened == []
    assert _painted_places(record) == set(_row(1) + _row(5))
    assert record.stack.index() == steps + 1
    win._undo_action.trigger()
    assert _painted_places(record) == set(_row(1))


def _undo_redo_enabled(win) -> tuple:
    return (win._undo_action.isEnabled(), win._redo_action.isEnabled())


def _a_step_to_undo_and_one_to_redo(win, record) -> None:
    prepare_for_click(record.view)
    _canvas_keyboard(win, record.view)
    for y in (2, 4):
        _stroke(record.view, (3, y), (9, y))
    win._undo_action.trigger()
    assert (record.stack.canUndo(), record.stack.canRedo()) == (True, True)


def _click_tab(win, record) -> None:
    """The user's own change of tab: a left click on the drawing's tab."""
    bar = win._tab_widget.tabBar()
    centre = bar.tabRect(win._tabs_data.index(record)).center()
    QTest.mouseClick(bar, _LEFT, _NONE, centre)
    QApplication.processEvents()
    assert win.active_tab() is record, "control: the click changed the tab"


_HOLD_OP = "test.gesture_lock_hold"


@pytest.fixture
def held_automation(plugin_isolation):
    """A DSL op that keeps an automation run busy: ``(running, let_go)``."""
    running, let_go = threading.Event(), threading.Event()

    def _factory(document, params, seed):
        running.set()
        let_go.wait(30.0)
        return document.make_set_metadata_command("note", "job")

    scripting.register_command(_HOLD_OP, _factory, ParamSchema())
    yield running, let_go
    let_go.set()


def test_req_p1_ui_027_undo_and_redo_stay_locked_while_an_automation_runs(
    qtbot, theme, held_automation
):
    """REQ-P1-UI-027, plan 7.4: a change of tab during a run leaves Undo and Redo
    disabled; after the run they follow the steps again."""
    running, let_go = held_automation
    win, first, second = _two_drawings(qtbot, theme)
    for record in (second, first):
        _click_tab(win, record)
        _a_step_to_undo_and_one_to_redo(win, record)
    _click_tab(win, second)
    assert _undo_redo_enabled(win) == (True, True), "control: both can be used"
    _click_tab(win, first)
    assert _undo_redo_enabled(win) == (True, True), "control: both can be used"

    win._run_automation_ops([scripting.Op(name=_HOLD_OP, params={})], "job")
    assert running.wait(10.0), "control: the job did not start"
    while_running = {"at the start": _undo_redo_enabled(win)}
    _click_tab(win, second)
    while_running["on the other tab"] = _undo_redo_enabled(win)
    _click_tab(win, first)
    while_running["back on the job's tab"] = _undo_redo_enabled(win)
    assert win._automation_controller.is_busy(), "control: the run is still on"
    let_go.set()
    qtbot.waitUntil(lambda: not win._automation_controller.is_busy(), timeout=10000)

    # The job's step is on the first drawing, which leaves it nothing to redo.
    afterwards = [_undo_redo_enabled(win)]
    _click_tab(win, second)
    afterwards.append(_undo_redo_enabled(win))
    assert afterwards == [(True, False), (True, True)], "(Undo, Redo) after the run"
    assert while_running == {
        "at the start": (False, False),
        "on the other tab": (False, False),
        "back on the job's tab": (False, False),
    }, "(Undo, Redo) enabled while the automation ran"


def test_req_p1_ui_027_undo_and_redo_stay_locked_while_a_timelapse_plays(
    qtbot, theme, monkeypatch, tmp_path, opened
):
    """REQ-P1-UI-027, plan 7.4: saving the recording while it plays steps the
    history, so the undo group signals; Undo and Redo stay disabled until Stop.

    A change of tab cannot be the signal here: it ends the playback itself."""
    win, record = _window(qtbot, theme)
    controls = win._timelapse_controls
    win._timelapse_dock.show()
    win._timelapse_dock.raise_()
    QApplication.processEvents()
    prepare_for_click(record.view)
    _canvas_keyboard(win, record.view)
    controls._record_button.click()
    for y in (2, 4, 6):
        _stroke(record.view, (3, y), (9, y))
    controls._record_button.click()
    assert controls.frame_count() == 3, "control: three frames recorded"
    _stroke(record.view, (3, 8), (9, 8))  # not recorded; undone, so Redo has it
    win._undo_action.trigger()
    assert _undo_redo_enabled(win) == (True, True), "control: both can be used"
    path = tmp_path / "clip.pixtimelapse"
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        staticmethod(lambda *_a, **_k: (str(path), "")),
    )

    controls._play_button.click()
    assert win._playback_locked, "control: the playback holds the drawing"
    at_the_start = _undo_redo_enabled(win)
    signals: list = []
    win._undo_group.canUndoChanged.connect(signals.append)
    controls._save_button.click()
    after_the_signal = _undo_redo_enabled(win)
    assert path.is_file() and opened == [], "control: the recording was saved"
    assert signals, "control: the undo group signalled"
    assert win._playback_locked and controls._play_button.isChecked()

    controls._stop_button.click()
    assert not win._playback_locked
    assert _undo_redo_enabled(win) == (True, True), "(Undo, Redo) after Stop"
    assert (at_the_start, after_the_signal) == ((False, False), (False, False)), (
        "(Undo, Redo) enabled during the playback: at the start, "
        "then after the undo group's signal"
    )
