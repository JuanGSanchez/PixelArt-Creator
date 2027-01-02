"""The notices shown when an action is refused to keep a project openable.

Two refusals are examined, each through the window's own controls:

* removing from the layer panel, or moving in the timeline grid, the last layer
  of a frame that is not a group shows the "Last Layer in Frame" notice once and
  changes nothing;
* importing a Tiled map with more tile layers than a project may hold shows the
  import's failure notice with the limit named, and adds nothing.

Every message box the window raises is a real box, answered by a timer the moment
it is on screen, with a watchdog, so nothing can block the run. The overwrite
confirmation of the grid and the file chooser are replaced by stand-ins. All
files are written under pytest's ``tmp_path``.

The tests run in the light and in the dark theme. The window applies the light
theme when it is built, so the theme under test is applied again after it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, List, Optional, Tuple

import pytest
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QAccessible
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from pixelart_creator.data import project_io as pio
from pixelart_creator.data.tiled_io import write_tiled_json
from pixelart_creator.logic.constants import MAX_TILEMAP_LAYERS
from pixelart_creator.logic.document import Document, Layer, LayerGroup
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.tilemap import Tilemap
from pixelart_creator.logic.track_table import EMPTY_CELL, track_table
from pixelart_creator.ui.cel_overwrite_dialog import Cel_Overwrite_Dialog
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.pixel_chrome import active_mode
from pixelart_creator.ui.theme import DEFAULT_STYLE, apply_theme
from testing.suites.ui.focus_helpers import assert_focus_rendered

_LAST_LAYER_TITLE = "Last Layer in Frame"
_LAST_LAYER_TEXT = (
    "Every frame needs at least one layer that is not a group, "
    "so this change was not made."
)
_IMPORT_LEAD = "Could not import the map:"

_BLACK = (0, 0, 0, 255)
_WHITE = (255, 255, 255, 255)
_RED = (230, 30, 30, 255)
_BLUE = (40, 90, 220, 255)

_TITLE_PROPERTY = "titleGivenByTheProduct"
_WATCHDOG_MS = 8000


# --------------------------------------------------------------------------- #
# Message boxes: real, recorded, answered                                     #
# --------------------------------------------------------------------------- #


@dataclass
class _Notice:
    """What one message box showed while it was on screen."""

    title: str
    text: str
    buttons: Tuple[str, ...]


def _label(button: Any) -> str:
    return button.text().replace("&", "")


class _Boxes:
    """Record and answer every message box; never leave one on screen."""

    def __init__(self) -> None:
        self.seen: List[_Notice] = []
        self.respond: Optional[Callable[[QMessageBox, _Notice], None]] = None
        self.failures: List[BaseException] = []
        self._handled: List[QMessageBox] = []
        self._ticks_up = 0

    def poll(self) -> None:
        up = [
            w
            for w in QApplication.topLevelWidgets()
            if isinstance(w, QMessageBox) and w.isVisible()
        ]
        fresh = [b for b in up if not any(b is done for done in self._handled)]
        if not fresh:
            modal = QApplication.activeModalWidget()
            self._ticks_up = self._ticks_up + 1 if modal is not None else 0
            if self._ticks_up * 10 > _WATCHDOG_MS and modal is not None:
                self._ticks_up = 0
                self.failures.append(
                    AssertionError(f"a modal stayed on screen: {type(modal).__name__}")
                )
                modal.close()
            return
        box = fresh[0]
        self._handled.append(box)
        self._ticks_up = 0
        notice = _Notice(
            title=box.property(_TITLE_PROPERTY) or box.windowTitle(),
            text=box.text(),
            buttons=tuple(sorted(_label(b) for b in box.buttons())),
        )
        self.seen.append(notice)
        try:
            if self.respond is not None:
                self.respond(box, notice)
            elif len(box.buttons()) == 1:
                box.buttons()[0].click()
        except BaseException as exc:  # raised by the test after the action
            self.failures.append(exc)
        if box.isVisible():
            box.done(int(QMessageBox.StandardButton.Cancel))

    @property
    def titles(self) -> List[str]:
        return [notice.title for notice in self.seen]


@pytest.fixture
def boxes(monkeypatch) -> Iterator[_Boxes]:
    """Show the static message boxes as real boxes and answer all of them."""
    recorder = _Boxes()
    real_set_title = QMessageBox.setWindowTitle

    def set_title(self: QMessageBox, title: str) -> None:
        # macOS drops a message box's window title, so it is kept beside the box.
        self.setProperty(_TITLE_PROPERTY, title)
        real_set_title(self, title)

    def static(icon: QMessageBox.Icon) -> Any:
        def call(
            parent: Any,
            title: str,
            text: str,
            buttons: Any = QMessageBox.StandardButton.Ok,
            default: Any = QMessageBox.StandardButton.NoButton,
        ) -> Any:
            box = QMessageBox(parent)
            box.setIcon(icon)
            box.setWindowTitle(title)
            box.setText(text)
            box.setStandardButtons(buttons)
            if default != QMessageBox.StandardButton.NoButton:
                box.setDefaultButton(default)
            box.exec()
            clicked = box.clickedButton()
            if clicked is None:
                return QMessageBox.StandardButton.Cancel
            return box.standardButton(clicked)

        return staticmethod(call)

    monkeypatch.setattr(QMessageBox, "setWindowTitle", set_title)
    for name, icon in (
        ("warning", QMessageBox.Icon.Warning),
        ("critical", QMessageBox.Icon.Critical),
        ("information", QMessageBox.Icon.Information),
        ("question", QMessageBox.Icon.Question),
    ):
        monkeypatch.setattr(QMessageBox, name, static(icon))
    timer = QTimer()
    timer.setInterval(10)
    timer.timeout.connect(recorder.poll)
    timer.start()
    yield recorder
    timer.stop()


def _act(qtbot, boxes: _Boxes, action: Callable[[], None]) -> List[BaseException]:
    """Run ``action``; return the errors that left the handler it reached."""
    escaped: List[BaseException] = []
    with qtbot.capture_exceptions() as caught:
        try:
            action()
        except Exception as exc:  # reported by the caller's assertion message
            escaped.append(exc)
        qtbot.wait(60)  # a box shown without a modal loop is answered here
    escaped.extend(value for _kind, value, _trace in caught)
    if boxes.failures:
        raise boxes.failures[0]
    return escaped


@pytest.fixture
def overwrite_prompts(monkeypatch) -> List[str]:
    """Stand in for the overwrite confirmation: record it and cancel."""
    presented: List[str] = []

    def refuse(self: Cel_Overwrite_Dialog) -> Any:
        presented.append("overwrite")
        self.reject()
        return self.DialogCode.Rejected

    monkeypatch.setattr(Cel_Overwrite_Dialog, "exec", refuse)
    return presented


@pytest.fixture
def window(qtbot, theme, english_on_a_spanish_system) -> Main_Window:
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    apply_theme(QApplication.instance(), theme, DEFAULT_STYLE)
    main_window.resize(1200, 800)
    main_window.show()
    qtbot.waitExposed(main_window)
    return main_window


# --------------------------------------------------------------------------- #
# Projects                                                                    #
# --------------------------------------------------------------------------- #


def _document() -> Document:
    return Document(16, 16, palette=Palette([_BLACK, _WHITE, _RED]))


def _layer(name: str) -> Layer:
    layer = _document().frames[0].layers[0]
    layer.name = name
    layer.buffer.fill_rect(0, 0, 4, 4, _RED)
    return layer


def _open(window: Main_Window, path: Path, document: Document) -> Document:
    pio.save_project(document, path)
    opened = window.open_document(str(path))
    assert window.active_document() is opened
    return opened


def _state(window: Main_Window) -> Tuple[Any, int, int]:
    tab = window.active_tab()
    assert tab is not None
    return pio.serialize(tab.document), tab.stack.count(), tab.stack.index()


# --------------------------------------------------------------------------- #
# What the notice must look like                                              #
# --------------------------------------------------------------------------- #


def _check_ok_button(qtbot, box: QMessageBox, theme: str) -> None:
    """One "OK": accessible name, drawn focus indicator, Space closes the box."""
    assert active_mode() == theme
    (button,) = box.buttons()
    interface = QAccessible.queryAccessibleInterface(button)
    assert interface is not None
    assert interface.text(QAccessible.Text.Name).strip(), "the button has no name"
    assert_focus_rendered(qtbot, button, mode=theme)
    button.setFocus(Qt.FocusReason.TabFocusReason)
    assert QApplication.focusWidget() is button, "the button cannot take focus"
    QTest.keyClick(button, Qt.Key.Key_Space)
    assert not box.isVisible(), "Space did not close the notice"


def _keyboard_answer(qtbot, theme: str) -> Callable[[QMessageBox, _Notice], None]:
    def respond(box: QMessageBox, notice: _Notice) -> None:
        _check_ok_button(qtbot, box, theme)

    return respond


def _assert_refused_once(boxes: _Boxes, escaped: List[BaseException]) -> None:
    assert not escaped, f"an error left the action: {escaped!r}"
    assert boxes.titles == [_LAST_LAYER_TITLE], f"{boxes.seen!r}"
    assert boxes.seen[0].text == _LAST_LAYER_TEXT
    assert boxes.seen[0].buttons == ("OK",)


def test_the_keyboard_check_passes_on_a_plain_notice(
    qtbot, window: Main_Window, boxes: _Boxes, theme: str
):
    """Control: name, focus and Space checks work on a real one-button box."""
    boxes.respond = _keyboard_answer(qtbot, theme)

    escaped = _act(
        qtbot, boxes, lambda: QMessageBox.warning(window, "A title", "A text")
    )

    assert not escaped, f"{escaped!r}"
    assert boxes.titles == ["A title"]


# --------------------------------------------------------------------------- #
# The layer panel                                                             #
# --------------------------------------------------------------------------- #


def _layer_in_a_group() -> Tuple[List[Any], Tuple[int, ...]]:
    return [LayerGroup("G", [_layer("L")])], (0, 0)


def _layer_beside_an_empty_group() -> Tuple[List[Any], Tuple[int, ...]]:
    return [_layer("Background"), LayerGroup("G", [])], (0,)


def _group_holding_the_last_layer() -> Tuple[List[Any], Tuple[int, ...]]:
    return [LayerGroup("G", [_layer("L")]), LayerGroup("E", [])], (0,)


def _only_layer_of_the_frame() -> Tuple[List[Any], Tuple[int, ...]]:
    return [_layer("Only")], (0,)


@pytest.mark.parametrize(
    "build",
    [
        _layer_in_a_group,
        _layer_beside_an_empty_group,
        _group_holding_the_last_layer,
        _only_layer_of_the_frame,
    ],
    ids=[
        "layer-in-a-group",
        "layer-beside-an-empty-group",
        "group-holding-the-last-layer",
        "only-layer",
    ],
)
def test_removing_the_last_layer_shows_the_notice_and_changes_nothing(
    build: Callable[[], Tuple[List[Any], Tuple[int, ...]]],
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    theme: str,
    tmp_path: Path,
):
    """The panel's remove: one notice, the same document, no undo step."""
    nodes, path = build()
    document = _document()
    document.frames[0].layers[:] = nodes
    _open(window, tmp_path / "art.pixproj", document)
    panel = window._layer_panel
    assert panel._select_path(path)
    before = _state(window)
    boxes.respond = _keyboard_answer(qtbot, theme)

    escaped = _act(qtbot, boxes, panel._remove_action.trigger)

    assert _state(window) == before, "the removal was made"
    _assert_refused_once(boxes, escaped)


def test_removing_a_layer_while_another_remains_is_allowed(
    qtbot, window: Main_Window, boxes: _Boxes, tmp_path: Path
):
    """A group with two layers gives one up, silently, and the file opens."""
    document = _document()
    document.frames[0].layers[:] = [LayerGroup("G", [_layer("L1"), _layer("L2")])]
    opened = _open(window, tmp_path / "art.pixproj", document)
    panel = window._layer_panel
    assert panel._select_path((0, 1))
    tab = window.active_tab()
    assert tab is not None

    escaped = _act(qtbot, boxes, panel._remove_action.trigger)

    assert not escaped, f"{escaped!r}"
    assert boxes.titles == []
    assert tab.stack.count() == 1
    target = tmp_path / "after.pixproj"
    window.save_document(str(target))
    group = pio.load_project(target).frames[0].layers[0]
    assert [child.name for child in group.children] == ["L1"]
    assert opened.frames[0].layers[0].name == "G"


# --------------------------------------------------------------------------- #
# The timeline grid                                                           #
# --------------------------------------------------------------------------- #


def _outline_document() -> Document:
    """Three frames; frame 1 holds only "Outline", which carries a drawing."""
    document = _document()
    outline = document.frames[0].layers[0]
    outline.name = "Outline"
    outline.buffer.fill_rect(0, 0, 16, 16, _RED)
    return document


def _grid(qtbot, window: Main_Window):
    panel = window._timeline_panel
    panel._grid_toggle_action.setChecked(True)
    grid = panel._grid
    qtbot.waitUntil(grid.isVisible, timeout=2000)
    QApplication.processEvents()
    return grid


def _outline_cells(document: Document) -> Tuple[int, List[Any]]:
    table = track_table(document, active_frame=0)
    row = next(i for i, r in enumerate(table.rows) if r.label == "Outline")
    return row, list(table.rows[row].cells)


def _drag_cell(qtbot, grid, row: int, from_column: int, to_column: int) -> None:
    start = grid.visualRect(grid.model().index(row, from_column)).center()
    end = grid.visualRect(grid.model().index(row, to_column)).center()
    assert grid.viewport().rect().contains(start), "source cell is off screen"
    assert grid.viewport().rect().contains(end), "target cell is off screen"
    qtbot.mousePress(grid.viewport(), Qt.MouseButton.LeftButton, pos=start)
    for step in range(1, 6):
        qtbot.mouseMove(
            grid.viewport(),
            pos=QPoint(
                start.x() + (end.x() - start.x()) * step // 5,
                start.y() + (end.y() - start.y()) * step // 5,
            ),
        )
    qtbot.mouseRelease(grid.viewport(), Qt.MouseButton.LeftButton, pos=end)


@pytest.mark.parametrize("empty_group", [False, True], ids=["alone", "beside-a-group"])
def test_dragging_the_last_cel_out_of_a_frame_shows_the_notice(
    empty_group: bool,
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    overwrite_prompts: List[str],
    theme: str,
    tmp_path: Path,
):
    """A move onto an empty cell that would empty the source frame is refused."""
    document = _outline_document()
    document.add_frame()
    document.add_frame()
    if empty_group:
        document.frames[0].layers.append(LayerGroup("E", []))
    opened = _open(window, tmp_path / "art.pixproj", document)
    grid = _grid(qtbot, window)
    row, cells = _outline_cells(opened)
    assert cells[0] is not EMPTY_CELL and cells[2] is EMPTY_CELL
    before = _state(window)
    boxes.respond = _keyboard_answer(qtbot, theme)

    escaped = _act(qtbot, boxes, lambda: _drag_cell(qtbot, grid, row, 0, 2))

    assert _state(window) == before, "the cel was moved"
    _row, after = _outline_cells(opened)
    assert after[0] is not EMPTY_CELL and after[2] is EMPTY_CELL
    _assert_refused_once(boxes, escaped)
    assert overwrite_prompts == []


def test_a_refused_drag_onto_a_drawn_cell_asks_no_overwrite_question(
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    overwrite_prompts: List[str],
    theme: str,
    tmp_path: Path,
):
    """An occupied destination: the refusal only, no confirmation before it."""
    document = _outline_document()
    document.make_duplicate_frame_command(0).execute()
    document.make_duplicate_frame_command(1).execute()
    document.frames[2].layers[0].buffer.fill_rect(0, 0, 16, 16, _BLUE)
    opened = _open(window, tmp_path / "art.pixproj", document)
    grid = _grid(qtbot, window)
    row, cells = _outline_cells(opened)
    assert cells[0] is not EMPTY_CELL and cells[2] is not EMPTY_CELL
    before = _state(window)
    boxes.respond = _keyboard_answer(qtbot, theme)

    escaped = _act(qtbot, boxes, lambda: _drag_cell(qtbot, grid, row, 0, 2))

    assert overwrite_prompts == [], "the overwrite question was asked"
    assert _state(window) == before
    _assert_refused_once(boxes, escaped)


# --------------------------------------------------------------------------- #
# The Tiled import                                                            #
# --------------------------------------------------------------------------- #


def _tiled_map(path: Path, layers: int) -> Path:
    """Write a Tiled map of ``layers`` tile layers, each a copy of one export."""
    tilemap = Tilemap(tile_width=16, tile_height=16)
    tilemap.make_add_layer_command(name="Layer 1").execute()
    write_tiled_json(path, tilemap)
    payload = json.loads(path.read_text(encoding="utf-8"))
    (template,) = payload["layers"]
    payload["layers"] = [
        dict(template, id=number, name=f"Layer {number}")
        for number in range(1, layers + 1)
    ]
    payload["nextlayerid"] = layers + 1
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _choose_for_opening(monkeypatch, path: Path) -> None:
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(path), "")),
    )


def test_a_tiled_map_over_the_layer_limit_is_refused_with_the_limit_named(
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    monkeypatch,
    theme: str,
    tmp_path: Path,
):
    """One layer too many: the import's failure notice, and nothing added."""
    count = MAX_TILEMAP_LAYERS + 1
    source = _tiled_map(tmp_path / "too-many.tmj", count)
    _choose_for_opening(monkeypatch, source)
    document = window.active_document()
    assert document is not None
    tab = window.active_tab()
    assert tab is not None
    before = (len(document.tilemaps), len(document.tilesets), tab.stack.count())
    boxes.respond = _keyboard_answer(qtbot, theme)

    escaped = _act(qtbot, boxes, window._import_tiled_action.trigger)

    after = (len(document.tilemaps), len(document.tilesets), tab.stack.count())
    assert after == before, "the refused map was added"
    assert not escaped, f"an error left the import: {escaped!r}"
    assert len(boxes.seen) == 1, f"{boxes.seen!r}"
    assert boxes.seen[0].text.split("\n") == [
        _IMPORT_LEAD,
        f"The map has {count} tile layers, more than the limit of "
        f"{MAX_TILEMAP_LAYERS}.",
    ]


def test_a_tiled_map_at_the_layer_limit_imports_saves_and_opens(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """Exactly the limit is accepted all the way through a save and a reopen."""
    source = _tiled_map(tmp_path / "at-the-limit.tmj", MAX_TILEMAP_LAYERS)
    _choose_for_opening(monkeypatch, source)

    escaped = _act(qtbot, boxes, window._import_tiled_action.trigger)
    target = tmp_path / "with-map.pixproj"
    window.save_document(str(target))

    assert not escaped, f"{escaped!r}"
    assert boxes.titles == [], f"{boxes.seen!r}"
    reopened = pio.load_project(target)
    assert [len(m.layers) for m in reopened.tilemaps] == [MAX_TILEMAP_LAYERS]
