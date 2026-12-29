"""A pencil click paints after a frame command is undone or redone.

``REQ-P1-UI-006`` (left click paints) with ``REQ-P5-LOGIC-004`` and
``REQ-P5-UI-002`` (frames added, duplicated and removed, one undo step each, and
the canvas and the timeline on the same frame). Every test shows a
``Main_Window`` and drives it with mouse events: the buttons of the timeline
toolbar, **Undo** and **Redo** in the Edit menu, the frame strip and the canvas.
The tests run under the light and the dark theme.

An exception raised inside a Qt handler does not reach the test by itself, so
each gesture is made under ``qtbot.capture_exceptions`` and asserted to raise
nothing.

The last tests read the timeline's grid view (``REQ-P5-UI-022``,
``REQ-P5-UI-023``, ``REQ-P5-UI-026``): after the same gestures the grid has its
current cell on the frame the canvas shows, and a click on a track's row header
selects that track in that frame. A drag across the grid's body and a running
animation (``REQ-P5-UI-025``, ``REQ-P5-UI-026``) leave the current cell on the
shown frame too.
"""

from __future__ import annotations

import traceback
from types import TracebackType
from typing import Callable, List, Tuple, Type

import pytest
from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QAction, QImage, QPainter
from PySide6.QtWidgets import QHeaderView

from pixelart_creator.logic.document import iter_layers
from pixelart_creator.logic.track_table import EMPTY_CELL
from pixelart_creator.ui.main_window import Main_Window, _DocTab
from pixelart_creator.ui.tools import PencilTool
from testing.suites.ui._ui_helpers import prepare_for_click, real_click_pixel
from testing.suites.ui.conftest import RED

_SIZE = 32
_CELL = (16, 16)

Colour = Tuple[int, ...]


@pytest.fixture
def win(qtbot, theme: str) -> Main_Window:
    """A shown ``Main_Window`` with a new document, in the theme under test."""
    window = Main_Window()
    qtbot.addWidget(window)
    window.set_theme(theme)
    window.resize(1400, 900)
    window.show()
    qtbot.waitExposed(window)
    window.new_document(_SIZE, _SIZE)
    return window


def _record(win: Main_Window) -> _DocTab:
    record = win.active_tab()
    assert record is not None
    return record


def _describe(
    kind: Type[BaseException], value: BaseException, trace: TracebackType
) -> str:
    last = traceback.extract_tb(trace)[-1]
    return f"{kind.__name__}: {value} ({last.name}, line {last.lineno})"


def _raised_by(qtbot, gesture: Callable[[], None]) -> List[str]:
    """Make ``gesture``; return what its Qt handlers raised, as text."""
    with qtbot.capture_exceptions() as raised:
        gesture()
    found = [_describe(*info) for info in raised]
    raised.clear()  # the tracebacks would keep the window's objects alive
    return found


def _click_button(qtbot, win: Main_Window, action: QAction) -> None:
    """Click the timeline toolbar button of ``action``."""
    button = win._timeline_panel._toolbar.widgetForAction(action)
    assert button is not None and button.isVisible() and button.isEnabled()
    assert (
        _raised_by(qtbot, lambda: qtbot.mouseClick(button, Qt.MouseButton.LeftButton))
        == []
    ), action.text()


def _click_edit_menu(qtbot, win: Main_Window, action: QAction) -> None:
    """Open the Edit menu and click ``action`` in it."""
    menu = win._edit_menu
    label = action.text()
    assert action.isEnabled(), label

    def _gesture() -> None:
        # A menu closes without choosing when the pointer has not travelled since
        # it opened, and an earlier test may have left it on the same entry.
        qtbot.mouseMove(win, QPoint(win.width() - 2, win.height() - 2))
        menu.popup(win.mapToGlobal(QPoint(0, 0)))
        qtbot.waitUntil(menu.isVisible)
        centre = menu.actionGeometry(action).center()
        qtbot.mouseMove(menu, centre)
        qtbot.mouseClick(menu, Qt.MouseButton.LeftButton, pos=centre)

    assert _raised_by(qtbot, _gesture) == [], label
    assert not menu.isVisible(), f"the click did not choose {label}"


def _undo(qtbot, win: Main_Window) -> None:
    index = _record(win).stack.index()
    _click_edit_menu(qtbot, win, win._undo_action)
    assert _record(win).stack.index() == index - 1


def _redo(qtbot, win: Main_Window) -> None:
    index = _record(win).stack.index()
    _click_edit_menu(qtbot, win, win._redo_action)
    assert _record(win).stack.index() == index + 1


def _shown_frame(win: Main_Window) -> int:
    """The one frame the canvas and the timeline both show; it must exist."""
    record = _record(win)
    shown = record.scene.frame_index
    assert shown < len(record.document.frames), "the canvas is on a frame that is gone"
    assert win._timeline_panel.active_index == shown
    assert win._timeline_panel._strip.currentRow() == shown
    return shown


def _stored(record: _DocTab, frame: int) -> Colour:
    layer = iter_layers(record.document.frames[frame].layers)[-1]
    column, row = _CELL
    return tuple(int(value) for value in layer.buffer.data[row, column])


def _on_canvas(record: _DocTab) -> Colour:
    """The colour the canvas draws in the cell under test."""
    image = QImage(1, 1, QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    record.scene.render(painter, QRectF(0, 0, 1, 1), QRectF(*_CELL, 1, 1))
    painter.end()
    colour = image.pixelColor(0, 0)
    return (colour.red(), colour.green(), colour.blue(), colour.alpha())


def _assert_a_click_paints(qtbot, win: Main_Window) -> None:
    """One pencil click paints the shown frame, as one step of Undo and Redo."""
    record = _record(win)
    frame = _shown_frame(win)
    view = record.view
    view.set_tool(PencilTool())
    view.set_active_color(RED)
    prepare_for_click(view)
    blank, index = _stored(record, frame), record.stack.index()
    assert blank != RED

    assert _raised_by(qtbot, lambda: real_click_pixel(view, *_CELL)) == []
    assert _stored(record, frame) == RED, "the click painted nothing"
    assert _on_canvas(record) == RED, "the canvas does not show the painted pixel"
    assert record.stack.index() == index + 1
    assert record.stack.count() == index + 1

    _undo(qtbot, win)
    assert _shown_frame(win) == frame
    assert _stored(record, frame) == blank
    assert _on_canvas(record) != RED

    _redo(qtbot, win)
    assert _shown_frame(win) == frame
    assert _stored(record, frame) == RED
    assert _on_canvas(record) == RED


def _choose_frame(qtbot, win: Main_Window, frame: int) -> None:
    """Click ``frame`` in the frame strip."""
    strip = win._timeline_panel._strip
    centre = strip.visualItemRect(strip.item(frame)).center()
    click = lambda: qtbot.mouseClick(  # noqa: E731
        strip.viewport(), Qt.MouseButton.LeftButton, pos=centre
    )
    assert _raised_by(qtbot, click) == []
    assert _shown_frame(win) == frame


@pytest.mark.parametrize("command", ["add", "duplicate"])
def test_req_p1_ui_006_a_click_paints_after_a_new_frame_is_undone(qtbot, win, command):
    """REQ-P1-UI-006, REQ-P5-LOGIC-004, REQ-P5-UI-002: Add or Duplicate, Undo."""
    record = _record(win)
    panel = win._timeline_panel
    action = panel._add_action if command == "add" else panel._duplicate_action
    _click_button(qtbot, win, action)
    assert len(record.document.frames) == 2
    assert _shown_frame(win) == 1

    _undo(qtbot, win)
    assert len(record.document.frames) == 1

    _assert_a_click_paints(qtbot, win)


@pytest.mark.parametrize(
    "restored_frame_chosen", [False, True], ids=["as-undone", "restored-frame-chosen"]
)
def test_req_p5_ui_002_a_click_paints_after_a_frame_removal_is_redone(
    qtbot, win, restored_frame_chosen
):
    """REQ-P5-UI-002, REQ-P1-UI-006: remove the last frame, Undo, Redo, click."""
    record = _record(win)
    panel = win._timeline_panel
    _click_button(qtbot, win, panel._add_action)
    assert _shown_frame(win) == 1
    _click_button(qtbot, win, panel._remove_action)
    assert len(record.document.frames) == 1

    _undo(qtbot, win)
    assert len(record.document.frames) == 2
    if restored_frame_chosen:
        _choose_frame(qtbot, win, 1)
    _redo(qtbot, win)
    assert len(record.document.frames) == 1

    _assert_a_click_paints(qtbot, win)


def test_req_p1_ui_006_a_click_paints_after_a_ctrl_clicked_frame_is_undone(qtbot, win):
    """REQ-P1-UI-006, REQ-P5-UI-002: Ctrl+click adds, choose it, Undo, click."""
    record = _record(win)
    view = record.view
    view.set_tool(PencilTool())
    view.set_active_color(RED)
    prepare_for_click(view)
    blank = _stored(record, 0)

    assert (
        _raised_by(
            qtbot,
            lambda: real_click_pixel(
                view, *_CELL, modifier=Qt.KeyboardModifier.ControlModifier
            ),
        )
        == []
    )
    assert len(record.document.frames) == 2, "the Ctrl+click added no frame"
    assert record.stack.count() == 1
    assert _stored(record, 0) == blank, "the Ctrl+click painted"
    _choose_frame(qtbot, win, 1)

    _undo(qtbot, win)
    assert len(record.document.frames) == 1

    _assert_a_click_paints(qtbot, win)


# --------------------------------------------------------------------------- #
# The timeline's grid view                                                     #
# --------------------------------------------------------------------------- #


def _show_grid(qtbot, win: Main_Window) -> None:
    panel = win._timeline_panel
    _click_button(qtbot, win, panel._grid_toggle_action)
    assert panel._grid.isVisible()


def _click_header(qtbot, header: QHeaderView, section: int) -> None:
    middle = header.sectionViewportPosition(section) + header.sectionSize(section) // 2
    if header.orientation() == Qt.Orientation.Horizontal:
        point = QPoint(middle, header.height() // 2)
    else:
        point = QPoint(header.width() // 2, middle)
    click = lambda: qtbot.mouseClick(  # noqa: E731
        header.viewport(), Qt.MouseButton.LeftButton, pos=point
    )
    assert _raised_by(qtbot, click) == []


def _assert_grid_is_on_the_shown_frame(win: Main_Window) -> None:
    frame = _shown_frame(win)
    grid = win._timeline_panel._grid
    current = grid.currentIndex()
    assert current.isValid(), f"the grid has no current cell; canvas on frame {frame}"
    assert current.column() == frame, "the grid's current cell is on another frame"
    assert {index.column() for index in grid.selectedIndexes()} == {frame}


@pytest.mark.parametrize("command", ["add", "duplicate"])
def test_req_p5_ui_022_the_grid_follows_the_shown_frame_on_a_new_frame(
    qtbot, win, command
):
    """REQ-P5-UI-022, REQ-P5-UI-026: Add or Duplicate with the grid shown."""
    panel = win._timeline_panel
    _show_grid(qtbot, win)
    _assert_grid_is_on_the_shown_frame(win)

    action = panel._add_action if command == "add" else panel._duplicate_action
    _click_button(qtbot, win, action)
    assert _shown_frame(win) == 1

    _assert_grid_is_on_the_shown_frame(win)


def _click_cell(qtbot, win: Main_Window, row: int, column: int) -> None:
    grid = win._timeline_panel._grid
    centre = grid.visualRect(grid.model().index(row, column)).center()
    click = lambda: qtbot.mouseClick(  # noqa: E731
        grid.viewport(), Qt.MouseButton.LeftButton, pos=centre
    )
    assert _raised_by(qtbot, click) == []


def test_req_p5_ui_022_the_grid_indicates_a_frame_chosen_by_its_header(qtbot, win):
    """REQ-P5-UI-022, REQ-P5-UI-023: click the header of another frame."""
    panel = win._timeline_panel
    _click_button(qtbot, win, panel._add_action)
    _show_grid(qtbot, win)
    _assert_grid_is_on_the_shown_frame(win)

    _click_header(qtbot, panel._grid.horizontalHeader(), 0)
    assert _shown_frame(win) == 0

    _assert_grid_is_on_the_shown_frame(win)


def _grid_with_the_new_frame_chosen_then_undone(qtbot, win: Main_Window) -> None:
    """Add a frame, choose it by one of its cells, Undo."""
    panel = win._timeline_panel
    _click_button(qtbot, win, panel._add_action)
    _click_cell(qtbot, win, 0, 1)
    assert _shown_frame(win) == 1
    _assert_grid_is_on_the_shown_frame(win)
    _undo(qtbot, win)
    assert _shown_frame(win) == 0


def test_req_p5_ui_022_the_grid_indicates_the_shown_frame_after_an_undo(qtbot, win):
    """REQ-P5-UI-022: add a frame, choose it in the grid, Undo."""
    _show_grid(qtbot, win)

    _grid_with_the_new_frame_chosen_then_undone(qtbot, win)

    _assert_grid_is_on_the_shown_frame(win)


def test_req_p5_ui_023_a_row_header_selects_its_track_after_an_undo(qtbot, win):
    """REQ-P5-UI-023: two tracks, add a frame, choose it, Undo, a row header."""
    record = _record(win)
    layers = win._layer_panel
    button = layers._toolbar.widgetForAction(layers._add_action)
    assert button is not None and button.isVisible()
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    _show_grid(qtbot, win)
    grid = win._timeline_panel._grid
    assert grid.model().rowCount() == 2

    def _choose_the_other_track() -> None:
        current = record.scene.active_layer().layer_id
        row = next(r for r in range(2) if grid.model().track_id_at(r) != current)
        wanted = grid.model().track_id_at(row)
        _click_header(qtbot, grid.verticalHeader(), row)
        assert (
            record.scene.active_layer().layer_id == wanted
        ), "the row header selected nothing"

    _choose_the_other_track()  # the gesture works before the Undo
    _grid_with_the_new_frame_chosen_then_undone(qtbot, win)

    _choose_the_other_track()


@pytest.mark.parametrize(
    "released_on", [1, 2], ids=["another-frame", "the-frame-shown-before"]
)
def test_req_p5_ui_022_the_grid_indicates_the_frame_a_body_scrub_shows(
    qtbot, win, released_on
):
    """REQ-P5-UI-022, REQ-P5-UI-025: drag across the body from an empty cell."""
    record = _record(win)
    panel = win._timeline_panel
    layers = win._layer_panel
    add_layer = layers._toolbar.widgetForAction(layers._add_action)
    assert add_layer is not None and add_layer.isVisible()
    qtbot.mouseClick(add_layer, Qt.MouseButton.LeftButton)
    _click_button(qtbot, win, panel._add_action)
    _click_button(qtbot, win, panel._add_action)
    _show_grid(qtbot, win)
    assert _shown_frame(win) == 2
    grid = panel._grid
    model = grid.model()
    row = next(r for r in range(model.rowCount()) if model.cell_at(r, 0) is EMPTY_CELL)
    points = [grid.visualRect(model.index(row, c)).center() for c in range(3)]
    viewport = grid.viewport()
    assert all(viewport.rect().contains(point) for point in points)
    steps = record.stack.count()
    scrubbed: List[int] = []
    panel.frameScrubbed.connect(scrubbed.append)

    def _drag() -> None:
        left = Qt.MouseButton.LeftButton
        qtbot.mousePress(viewport, left, pos=points[0])
        for point in points[1 : released_on + 1]:
            qtbot.mouseMove(viewport, pos=point)
        qtbot.mouseRelease(viewport, left, pos=points[released_on])

    assert _raised_by(qtbot, _drag) == []

    assert scrubbed and scrubbed[-1] == released_on, "the drag did not scrub"
    assert record.scene.frame_index == released_on
    assert panel.active_index == released_on
    assert grid.currentIndex().column() == released_on, "the current cell is behind"
    assert {index.column() for index in grid.selectedIndexes()} == {released_on}
    assert record.stack.count() == steps, "the scrub added an undo step"


def test_req_p5_ui_026_the_grid_follows_a_running_animation(qtbot, win):
    """REQ-P5-UI-026: the indicator follows timer-driven playback, in either view."""
    record = _record(win)
    panel = win._timeline_panel
    _click_button(qtbot, win, panel._add_action)
    _click_button(qtbot, win, panel._add_action)
    _show_grid(qtbot, win)
    grid = panel._grid
    controls = win._playback_controls
    steps = record.stack.count()
    seen: List[Tuple[int, int, int, int, Tuple[int, ...]]] = []

    def _note(_index: int) -> None:  # runs after the window's own slot
        columns = sorted({index.column() for index in grid.selectedIndexes()})
        seen.append(
            (
                record.scene.frame_index,
                panel.active_index,
                panel._strip.currentRow(),
                grid.currentIndex().column(),
                tuple(columns),
            )
        )

    def _press(button) -> None:
        assert button.isVisible() and button.isEnabled(), button.text()
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)

    controls.frameAdvanced.connect(_note)
    try:
        _press(controls._play_button)
        qtbot.waitUntil(lambda: len({s[0] for s in seen}) == 3, timeout=10000)
        _click_button(qtbot, win, panel._grid_toggle_action)  # to the strip
        assert controls.is_playing()
        ticks = len(seen)
        qtbot.waitUntil(lambda: len(seen) >= ticks + 2, timeout=10000)
        _show_grid(qtbot, win)
        assert controls.is_playing()
        back = len(seen)
        qtbot.waitUntil(lambda: len(seen) >= back + 3, timeout=10000)
    finally:
        _press(controls._stop_button)
        controls.frameAdvanced.disconnect(_note)

    in_grid = seen[:ticks] + seen[back:]
    assert [s for s in in_grid if s[3:] != (s[0], (s[0],))] == [], "the grid"
    assert [s for s in seen if s[:3] != (s[0],) * 3] == [], "the timeline"
    assert record.stack.count() == steps, "the playback added an undo step"
