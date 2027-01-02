"""Checkpoints before a colour-mode conversion, and jumps back to them.

``REQ-P6-LOGIC-035`` and ``REQ-P6-UI-037`` (with ``REQ-P6-UI-036`` for the
presentation obligations). Every test drives a ``Main_Window`` through the
commands the user has and its own undo stack: **Palette > Convert to Indexed**
and **Convert to RGBA**, the **Checkpoints…** command of the Edit menu, its
dialog, the question before a jump, and Undo and Redo. The result is read from
``project_io.serialize`` of the document on screen, from the undo stack and from
what the widgets show. The tests run under the light and the dark theme; the
ones that take a full-size drawing run once. The only files written are under
``tmp_path``.

The last sections cover lifted pixels at a conversion or a jump (with no button
held the command puts them down first; with the button that lifted them still
held it does nothing), the checkpoints of the
branch on screen (the branches are made, switched and merged with the branching
panel's buttons), the undo text of a jump, and the commands during an automation
run and during a timelapse playback (``REQ-P9-UI-016``, a real playback through
the controls).

What the tests expect of the product beyond its labels:

* the dialog lists one row per checkpoint in an item view, and Return on the
  current row jumps to it;
* the question before a jump and the notice of a failure are ``QMessageBox``
  boxes; a box built to be run with ``exec`` is titled with ``setWindowTitle``;
* the undo entry of a conversion and the entry of a jump
  (``ui/commands.CheckpointJumpCommand``) carry ``checkpoint_id``;
* the two limits are read from their module attributes at the time they are
  applied, so a test can lower one.
"""

from __future__ import annotations

import contextlib
import gc
import inspect
import itertools
import logging
import sys
import threading
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pytest
from PySide6.QtCore import QCoreApplication, QPointF, QRectF, Qt, QTranslator
from PySide6.QtGui import QGuiApplication, QImage, QPainter, QUndoCommand
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QInputDialog,
    QListWidget,
    QMessageBox,
    QWidget,
)

import pixelart_creator.ui.commands as commands
import pixelart_creator.ui.failure_messages as failure_messages
from pixelart_creator.data import project_io, snapshot_store
from pixelart_creator.logic.animation import PlaybackMode
from pixelart_creator.logic.autotile import BLOB_TILE_COUNT, AutotileRuleset
from pixelart_creator.logic.blend import BlendMode
from pixelart_creator.logic.constants import (
    MAX_CANVAS_HEIGHT,
    MAX_CANVAS_WIDTH,
    MAX_PALETTE_SIZE,
    TILEMAP_CHUNK_SIZE,
)
from pixelart_creator.logic.document import Document, iter_layers
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.project_prefs import CONFIRM_CEL_OVERWRITE
from pixelart_creator.logic.selection import rect_mask
from pixelart_creator.logic.tilemap import make_set_autotile_command
from pixelart_creator.ui.canvas_size_dialog import Canvas_Size_Dialog
from pixelart_creator.ui.frame_tags_panel import Tag_Dialog
from pixelart_creator.ui.main_window import Main_Window, _DocTab
from pixelart_creator.ui.overwrite_confirm_dialog import Overwrite_Confirm_Dialog
from pixelart_creator.ui.theme import THEME_LIGHT
from pixelart_creator.ui.tileset_editor_panel import Tile_Edit_Dialog
from pixelart_creator.ui.tools import PencilTool, RectSelectTool
from testing.suites.ui._ui_helpers import (
    prepare_for_click,
    real_click_pixel,
    real_move_pixel,
    real_press_pixel,
    real_release_pixel,
)
from testing.suites.ui.conftest import RED, STARTER, TRANSPARENT

_ONCE = pytest.mark.parametrize("theme", [THEME_LIGHT], indirect=True)

_COMMAND_TEXT = "Checkpoints…"
_TITLE = "Checkpoints"

#: The two texts of the question before a jump, and the body of the refusal.
_DOCUMENT_WILL_RETURN = (
    "The document will return to its state before that conversion. "
    "You can undo this jump."
)
_STEPS_WILL_GO = (
    "This jump removes your oldest undo steps. You will not be able to undo them. "
    "Your checkpoints are not affected."
)
_NO_CHECKPOINT = (
    "The document was not converted because a checkpoint could not be created. "
    "Your document is unchanged."
)

_OPEN = "\u27e6"
_CLOSE = "\u27e7"

#: On macOS a message box was measured to read back an empty window title, so
#: there the words the product handed to ``setWindowTitle`` are taken instead.
_BOX_KEEPS_TITLE = sys.platform != "darwin"
#: The dynamic property a box keeps those words in.
_GIVEN_TITLE = "titleGivenByTheProduct"

Saved = Dict[str, Any]


# --------------------------------------------------------------------------- #
# Message boxes, the window, and the checkpoint dialog                         #
# --------------------------------------------------------------------------- #


class _Boxes:
    """Every message box shown, as ``(title, body)``, and how to answer it."""

    def __init__(self) -> None:
        self.shown: List[Tuple[str, str]] = []
        self.confirm = True
        self.on_show: Optional[Callable[[], None]] = None

    def record(self, title: str, body: str) -> None:
        self.shown.append((title, body))
        if self.on_show is not None:
            self.on_show()


@pytest.fixture
def boxes(monkeypatch) -> _Boxes:
    """Answer every ``QMessageBox`` at once, by ``confirm``, and record it."""
    seen = _Boxes()
    button = QMessageBox.StandardButton
    real_set_title = QMessageBox.setWindowTitle

    def _set_title(box: QMessageBox, title: str) -> None:
        box.setProperty(_GIVEN_TITLE, title)
        real_set_title(box, title)

    def _static(parent: Any, title: str, text: str, *args: Any, **kwargs: Any):
        offered = kwargs.get("buttons", args[0] if args else button.Ok)
        seen.record(title, text)
        wanted = (button.Yes, button.Ok) if seen.confirm else (button.No, button.Cancel)
        for choice in wanted:
            if offered & choice:
                return choice
        return button.Ok if seen.confirm else button.Cancel

    def _exec(box: QMessageBox) -> int:
        body = "\n".join(t for t in (box.text(), box.informativeText()) if t)
        if _BOX_KEEPS_TITLE:
            title = box.windowTitle()
        else:
            title = box.property(_GIVEN_TITLE) or ""
        seen.record(title, body)
        role = QMessageBox.ButtonRole
        yes = (role.AcceptRole, role.YesRole, role.DestructiveRole, role.ApplyRole)
        no = (role.RejectRole, role.NoRole)
        for candidate in box.buttons():
            if box.buttonRole(candidate) in (yes if seen.confirm else no):
                candidate.click()
                return box.result()
        return int(button.Ok.value if seen.confirm else button.Cancel.value)

    for name in ("question", "warning", "information", "critical"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(_static))
    monkeypatch.setattr(QMessageBox, "setWindowTitle", _set_title)
    monkeypatch.setattr(QMessageBox, "exec", _exec)
    return seen


@pytest.fixture
def win(qtbot, theme: str, boxes: _Boxes) -> Main_Window:
    """A ``Main_Window`` in the theme under test."""
    window = Main_Window()
    qtbot.addWidget(window)
    window.set_theme(theme)
    assert window._theme == theme
    return window


def _record(win: Main_Window) -> _DocTab:
    record = win.active_tab()
    assert record is not None
    return record


def _checkpoints_action(win: Main_Window):
    for action in win._edit_menu.actions():
        if action.text().replace("&", "") == _COMMAND_TEXT:
            return action
    raise AssertionError(f"the Edit menu has no {_COMMAND_TEXT!r} command")


def _list_of(dialog: QDialog) -> QAbstractItemView:
    views = [
        view
        for view in dialog.findChildren(QAbstractItemView)
        if not isinstance(view.parent(), QComboBox) and view.model() is not None
    ]
    assert views, "the checkpoint dialog holds no list"
    return views[0]


def _row_text(model: Any, row: int) -> str:
    """Every column of one row; a list model offers no ``columnCount`` to ask."""
    texts: List[str] = []
    while model.index(row, len(texts)).isValid():
        texts.append(str(model.index(row, len(texts)).data() or ""))
    return " ".join(texts)


def _rows(view: QAbstractItemView) -> List[str]:
    model = view.model()
    return [_row_text(model, row) for row in range(model.rowCount())]


def _open_dialog(
    win: Main_Window,
    monkeypatch,
    operate: Callable[[QDialog], None],
    action=None,
) -> None:
    """Trigger the Checkpoints command and run ``operate`` on the dialog it opens."""
    action = action if action is not None else _checkpoints_action(win)
    opened: List[bool] = []

    def _handle(dialog: QDialog) -> None:
        opened.append(True)
        operate(dialog)

    def _exec(dialog: QDialog) -> int:
        dialog.show()
        _handle(dialog)
        dialog.hide()
        return dialog.result()

    with monkeypatch.context() as patch:
        patch.setattr(QDialog, "exec", _exec)
        action.trigger()
        if not opened:  # shown without exec()
            for widget in QApplication.topLevelWidgets():
                if (
                    isinstance(widget, QDialog)
                    and not isinstance(widget, QMessageBox)
                    and widget.isVisible()
                ):
                    _handle(widget)
                    widget.close()
                    break
    assert opened, "the Checkpoints command opened no dialog"


def _checkpoints(win: Main_Window, monkeypatch) -> List[str]:
    """The rows the checkpoint dialog lists for the active document."""
    if not _checkpoints_action(win).isEnabled():
        return []
    listed: List[List[str]] = []
    _open_dialog(win, monkeypatch, lambda d: listed.append(_rows(_list_of(d))))
    return listed[0]


def _jump(win: Main_Window, qtbot, monkeypatch, row: int = 0) -> None:
    """Choose row ``row`` of the checkpoint list and press Return on it."""

    def _choose(dialog: QDialog) -> None:
        view = _list_of(dialog)
        assert view.model().rowCount() > row, "the checkpoint is not listed"
        view.setCurrentIndex(view.model().index(row, 0))
        view.setFocus()
        qtbot.keyClick(view, Qt.Key.Key_Return)

    assert _checkpoints_action(win).isEnabled()
    _open_dialog(win, monkeypatch, _choose)


# --------------------------------------------------------------------------- #
# Reading the state                                                            #
# --------------------------------------------------------------------------- #


def _saved(record: _DocTab) -> Saved:
    """Everything a save of this tab's document would write."""
    return project_io.serialize(record.document)


def _assert_mode_agrees(record: _DocTab) -> None:
    for number, frame in enumerate(record.document.frames):
        for layer in iter_layers(frame.layers):
            assert layer.buffer.mode is record.document.mode, (
                f"frame {number}, layer {layer.name!r}: the buffer is "
                f"{layer.buffer.mode}, the document {record.document.mode}"
            )


def _history(record: _DocTab) -> Tuple[Any, ...]:
    stack = record.stack
    return (
        stack.count(),
        stack.index(),
        stack.canUndo(),
        stack.canRedo(),
        stack.isClean(),
        tuple(stack.text(i) for i in range(stack.count())),
    )


def _walk_history(win: Main_Window, states: List[Saved]) -> None:
    """Undo to the start and redo to the end; ``states[i]`` is the form at ``i``."""
    record = _record(win)
    assert (record.stack.count(), record.stack.index()) == (
        len(states) - 1,
        len(states) - 1,
    )
    for direction, action, indexes in (
        ("undo", win._undo_action, range(len(states) - 2, -1, -1)),
        ("redo", win._redo_action, range(1, len(states))),
    ):
        for index in indexes:
            assert action.isEnabled(), f"{direction} is unavailable before {index}"
            action.trigger()
            assert record.stack.index() == index
            assert _saved(record) == states[index], f"{direction}: wrong at {index}"
            _assert_mode_agrees(record)
        assert not action.isEnabled(), f"{direction} goes on past the history"


# --------------------------------------------------------------------------- #
# Drawings, conversions, edits                                                 #
# --------------------------------------------------------------------------- #


def _new(win: Main_Window, width: int = 32, height: int = 32) -> _DocTab:
    win.new_document(width, height)
    return _record(win)


def _open(win: Main_Window, document: Document, tmp_path) -> _DocTab:
    """Save ``document`` and open the file in a new tab; the history is empty."""
    path = tmp_path / "drawing.pixproj"
    project_io.save_project(document, path)
    win.open_document(str(path))
    record = _record(win)
    assert record.stack.count() == 0
    return record


def _convert(win: Main_Window, mode: ColorMode = ColorMode.INDEXED) -> None:
    record = _record(win)
    action = (
        win._to_indexed_action if mode is ColorMode.INDEXED else win._to_rgba_action
    )
    action.trigger()
    assert record.document.mode is mode


@pytest.fixture
def paint() -> Callable[[Main_Window], None]:
    """Paint one not yet painted pixel with the pencil: one undo entry."""
    numbers = itertools.count()

    def _paint(win: Main_Window) -> None:
        record = _record(win)
        view = record.view
        view.set_tool(PencilTool())
        if record.document.mode is ColorMode.INDEXED:
            view.set_active_index(1)
        else:
            view.set_active_color(RED)
        prepare_for_click(view)
        number = next(numbers)
        x = record.document.width // 2 - 6 + number % 12
        y = record.document.height // 2 - 6 + number // 12
        index, before = record.stack.index(), _saved(record)
        real_click_pixel(view, x, y)
        assert record.stack.index() == index + 1, "the stroke added no undo entry"
        assert _saved(record) != before, "the stroke changed nothing"

    return _paint


def _click_cell(qtbot, win: Main_Window, x: int, y: int) -> None:
    canvas = win._tilemap_canvas
    tilemap = canvas._scene.tilemap()
    assert tilemap is not None, "the tilemap canvas shows no map"
    point = canvas.mapFromScene(
        QPointF((x + 0.5) * tilemap.tile_width, (y + 0.5) * tilemap.tile_height)
    )
    qtbot.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, pos=point)


def _layer_row(win: Main_Window):
    tree = win._layer_panel._tree
    return tree.itemWidget(tree.topLevelItem(0), 0)


def _patch_tile_editor(monkeypatch) -> None:
    """Let Edit Tile accept at once, each time with one pixel not used before."""
    numbers = itertools.count(1)
    original = Tile_Edit_Dialog.edited_buffer

    def _edited(dialog):
        buffer = original(dialog)
        buffer.data[0, 0] = (next(numbers) % 256, 7, 11, 255)
        return buffer

    monkeypatch.setattr(
        Tile_Edit_Dialog, "exec", lambda _dialog: QDialog.DialogCode.Accepted
    )
    monkeypatch.setattr(Tile_Edit_Dialog, "edited_buffer", _edited)


def _edit_tile(win: Main_Window) -> None:
    panel = win._tileset_editor
    panel._grid.setCurrentRow(0)
    panel._edit_button.click()


def _patch_everywhere(monkeypatch, name: str, make: Callable[[Any], Any]) -> None:
    """Replace ``name`` in every product module that holds it."""
    holders = [
        module
        for key, module in list(sys.modules.items())
        if key.startswith("pixelart_creator.") and name in vars(module)
    ]
    assert holders, f"no product module has {name!r}"
    original = getattr(holders[0], name)
    replacement = make(original)
    for module in holders:
        monkeypatch.setattr(module, name, replacement)


def _set_limit(monkeypatch, name: str, value: int) -> None:
    _patch_everywhere(monkeypatch, name, lambda _original: value)


def _fail(monkeypatch, name: str, error: BaseException) -> None:
    """Make the snapshot store's ``name`` raise ``error`` wherever it is used."""

    def _make(_original):
        def _raise(*_args: Any, **_kwargs: Any):
            raise error

        return _raise

    assert hasattr(snapshot_store, name)
    _patch_everywhere(monkeypatch, name, _make)


def _two_layer_drawing(tileset_and_map=None) -> Document:
    document = Document(32, 32, palette=Palette(STARTER))
    document.add_layer("Top")
    if tileset_and_map is not None:
        tileset, tilemap = tileset_and_map
        document.make_add_tileset_command(tileset).execute()
        document.make_add_tilemap_command(tilemap).execute()
    return document


# --------------------------------------------------------------------------- #
# Taking checkpoints                                                           #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("target", ["indexed", "rgba"])
def test_req_p6_logic_035_a_conversion_takes_one_checkpoint_before_it_is_applied(
    win, boxes, paint, monkeypatch, target
):
    """REQ-P6-LOGIC-035: built, then snapshot of the old drawing, then pushed."""
    record = _new(win)
    paint(win)
    if target == "rgba":
        _convert(win, ColorMode.INDEXED)
    new_mode = ColorMode.RGBA if target == "rgba" else ColorMode.INDEXED
    old_mode = record.document.mode
    earlier = 1 if target == "rgba" else 0
    events: List[Tuple[str, Any]] = []
    builder = f"make_convert_to_{target}_command"
    original_builder = getattr(Document, builder)

    def _build(document, *args, **kwargs):
        command = original_builder(document, *args, **kwargs)
        events.append(("built", document.mode))
        return command

    monkeypatch.setattr(Document, builder, _build)

    def _spy(original):
        def _snapshot(document):
            events.append(("snapshot", document.mode))
            return original(document)

        return _snapshot

    _patch_everywhere(monkeypatch, "snapshot_of", _spy)
    record.stack.indexChanged.connect(
        lambda _index: events.append(("pushed", record.document.mode))
    )
    before = _saved(record)

    _convert(win, new_mode)

    assert events == [
        ("built", old_mode),
        ("snapshot", old_mode),
        ("pushed", new_mode),
    ]
    rows = _checkpoints(win, monkeypatch)
    assert len(rows) == earlier + 1
    name = "Indexed" if target == "indexed" else "RGBA"
    assert any(name in row for row in rows), f"no row names the transition: {rows}"
    assert boxes.shown == []
    win._undo_action.trigger()
    assert _saved(record) == before, "the conversion is not exactly one undo entry"


def test_req_p6_logic_035_a_refused_conversion_takes_no_checkpoint(
    win, boxes, monkeypatch
):
    """REQ-P6-LOGIC-035: a conversion refused for transparency takes none."""
    record = _new(win)
    opaque = [(level, level, level, 255) for level in range(MAX_PALETTE_SIZE)]
    record.document.palette.replace(opaque)
    win._on_palette_edited()
    record.scene.active_layer().buffer.set_pixel(3, 3, RED)
    taken: List[Any] = []

    def _spy(original):
        def _snapshot(document):
            taken.append(document.mode)
            return original(document)

        return _snapshot

    _patch_everywhere(monkeypatch, "snapshot_of", _spy)

    win._to_indexed_action.trigger()

    assert record.document.mode is ColorMode.RGBA
    assert len(boxes.shown) == 1, "the refusal was not explained"
    assert taken == []
    assert _checkpoints(win, monkeypatch) == []


def test_req_p6_logic_035_mode_toggles_take_no_checkpoint(
    win, monkeypatch, tmp_path, make_blob_setup
):
    """REQ-P6-LOGIC-035: visibility, lock, blend, reference, auto-tile, tag mode."""
    document = _two_layer_drawing(make_blob_setup(tile=16, layers=1))
    document.make_add_tag_command("walk", 0, 0).execute()
    record = _open(win, document, tmp_path)
    _convert(win)
    win._undo_action.trigger()
    before = _checkpoints(win, monkeypatch)
    assert len(before) == 1
    win._tilemap_canvas.set_brush_gid(1)
    win._tilemap_layer_panel._list.setCurrentRow(0)

    def _ping_pong(dialog):
        dialog._mode_combo.setCurrentIndex(
            dialog._mode_combo.findData(PlaybackMode.PING_PONG)
        )
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(Tag_Dialog, "exec", _ping_pong)

    def _tag_mode() -> None:
        win._frame_tags_panel._list.setCurrentRow(0)
        win._frame_tags_panel._edit_action.trigger()

    def _blend() -> None:
        combo = _layer_row(win)._blend
        combo.setCurrentIndex(combo.findData(BlendMode.MULTIPLY))

    toggles = {
        "visibility": lambda: _layer_row(win)._vis.click(),
        "blend mode": _blend,
        "reference": win._layer_panel._reference_action.trigger,
        "lock": lambda: _layer_row(win)._lock.click(),
        "auto-tile": win._tilemap_layer_panel._autotile_check.click,
        "tag playback mode": _tag_mode,
    }
    tree = win._layer_panel._tree
    tree.setCurrentItem(tree.topLevelItem(0))
    for name, toggle in toggles.items():
        index, saved = record.stack.index(), _saved(record)
        toggle()
        assert record.stack.index() == index + 1, f"{name}: not one entry"
        assert _saved(record) != saved, f"{name}: nothing changed"
        assert _checkpoints(win, monkeypatch) == before, name


def test_req_p6_logic_035_undo_redo_and_a_jump_keep_the_checkpoint_set(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-LOGIC-035: only the two Convert commands add a checkpoint."""
    _new(win)
    paint(win)
    _convert(win)
    listed = _checkpoints(win, monkeypatch)
    assert len(listed) == 1

    win._undo_action.trigger()
    assert _checkpoints(win, monkeypatch) == listed
    win._redo_action.trigger()
    assert _checkpoints(win, monkeypatch) == listed
    paint(win)
    _jump(win, qtbot, monkeypatch)
    assert _checkpoints(win, monkeypatch) == listed
    win._undo_action.trigger()
    assert _checkpoints(win, monkeypatch) == listed


def test_req_p6_ui_037_each_document_lists_its_own_checkpoints(win, paint, monkeypatch):
    """REQ-P6-UI-037: the list is that of the active document."""
    _new(win)
    paint(win)
    _convert(win)
    first_tab = win._tab_widget.currentIndex()
    listed = _checkpoints(win, monkeypatch)

    _new(win)
    assert _checkpoints(win, monkeypatch) == []

    win._tab_widget.setCurrentIndex(first_tab)
    assert _checkpoints(win, monkeypatch) == listed != []


# --------------------------------------------------------------------------- #
# A checkpoint that cannot be taken                                            #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "error",
    [MemoryError("marker-2931"), snapshot_store.SnapshotStoreError("marker-2931")],
    ids=["out-of-memory", "snapshot-error"],
)
@pytest.mark.parametrize("target", ["indexed", "rgba"])
def test_req_p6_logic_035_a_checkpoint_that_cannot_be_taken_refuses_the_conversion(
    win, boxes, paint, monkeypatch, target, error
):
    """REQ-P6-LOGIC-035: an error message, and nothing at all changes."""
    record = _new(win)
    paint(win)
    paint(win)
    _convert(win, ColorMode.INDEXED)
    if target == "indexed":
        win._undo_action.trigger()
    else:
        paint(win)
    mode = record.document.mode
    saved, history = _saved(record), _history(record)
    action = win._to_indexed_action if target == "indexed" else win._to_rgba_action
    title = "Convert to Indexed" if target == "indexed" else "Convert to RGBA"

    with monkeypatch.context() as failing:
        _fail(failing, "snapshot_of", error)
        action.trigger()

    assert record.document.mode is mode, "converted without a checkpoint"
    assert boxes.shown == [(title, _NO_CHECKPOINT)]
    assert _saved(record) == saved
    assert _history(record) == history
    listed = _checkpoints(win, monkeypatch)
    assert len(listed) == 1, "the refused conversion changed the checkpoint list"
    action.trigger()  # control: with the store working the conversion is applied
    assert record.document.mode is not mode


# --------------------------------------------------------------------------- #
# What a jump does                                                             #
# --------------------------------------------------------------------------- #


def test_req_p6_ui_037_a_jump_restores_the_drawing_in_one_undoable_action(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-UI-037: the state before the conversion, one entry, one Undo back."""
    record = _new(win)
    paint(win)
    before_conversion = _saved(record)
    _convert(win)
    paint(win)
    paint(win)
    before_jump, count = _saved(record), record.stack.count()

    _jump(win, qtbot, monkeypatch)

    assert _saved(record) == before_conversion
    assert record.document.mode is ColorMode.RGBA
    _assert_mode_agrees(record)
    assert (record.stack.count(), record.stack.index()) == (count + 1, count + 1)
    win._undo_action.trigger()
    assert _saved(record) == before_jump
    assert record.document.mode is ColorMode.INDEXED
    _assert_mode_agrees(record)
    win._redo_action.trigger()
    assert _saved(record) == before_conversion
    _assert_mode_agrees(record)


def test_req_p6_ui_037_cancelling_the_question_changes_nothing(
    win, boxes, qtbot, paint, monkeypatch
):
    """REQ-P6-UI-037: cancel leaves the drawing, the history and the checkpoints."""
    record = _new(win)
    paint(win)
    _convert(win)
    paint(win)
    listed = _checkpoints(win, monkeypatch)
    saved, history = _saved(record), _history(record)
    boxes.confirm = False

    _jump(win, qtbot, monkeypatch)

    assert len(boxes.shown) == 1, "the jump did not ask"
    assert _saved(record) == saved
    assert _history(record) == history
    assert _checkpoints(win, monkeypatch) == listed


@pytest.mark.parametrize(
    "situation, asks",
    [
        ("straight-after-the-conversion", False),
        ("after-undoing-the-conversion", False),
        ("straight-after-a-jump-to-it", False),
        ("after-one-edit", True),
        ("convert-undo-one-edit", True),
    ],
)
def test_req_p6_ui_037_a_jump_asks_only_where_work_would_be_lost(
    win, boxes, qtbot, paint, monkeypatch, situation, asks
):
    """REQ-P6-UI-037: it asks when there are edits made after the checkpoint."""
    record = _new(win)
    paint(win)
    before_conversion = _saved(record)
    _convert(win)
    if situation == "after-undoing-the-conversion":
        win._undo_action.trigger()
    elif situation == "straight-after-a-jump-to-it":
        paint(win)
        _jump(win, qtbot, monkeypatch)
    elif situation == "after-one-edit":
        paint(win)
    elif situation == "convert-undo-one-edit":
        win._undo_action.trigger()
        paint(win)
    boxes.shown.clear()
    index = record.stack.index()

    _jump(win, qtbot, monkeypatch)

    assert len(boxes.shown) == (1 if asks else 0), boxes.shown
    assert record.stack.index() == index + 1, "the jump added no undo entry"
    assert _saved(record) == before_conversion


def test_req_p6_ui_037_the_question_says_what_happens_to_the_drawing(
    win, boxes, qtbot, paint, monkeypatch
):
    """REQ-P6-UI-037: one box; a jump that removes nothing mentions no removal."""
    _new(win, 64, 64)
    paint(win)
    _convert(win)
    paint(win)
    _jump(win, qtbot, monkeypatch)
    paint(win)
    _jump(win, qtbot, monkeypatch)
    boxes.shown.clear()

    _jump(win, qtbot, monkeypatch)  # straight after the second: no question
    assert boxes.shown == []
    paint(win)
    _jump(win, qtbot, monkeypatch)

    assert len(boxes.shown) == 1, boxes.shown
    title, body = boxes.shown[0]
    assert title == _TITLE
    assert _DOCUMENT_WILL_RETURN in body
    assert _STEPS_WILL_GO not in body


# --------------------------------------------------------------------------- #
# Undo and Redo past a jump, through the window's own stack                    #
# --------------------------------------------------------------------------- #


def test_req_p6_logic_035_undo_and_redo_go_past_a_jump(win, qtbot, paint, monkeypatch):
    """REQ-P6-LOGIC-035: every step is as it was, and the mode fits the pixels."""
    record = _new(win)
    states = [_saved(record)]
    for step in (
        lambda: paint(win),
        lambda: _convert(win),
        lambda: paint(win),
        lambda: _jump(win, qtbot, monkeypatch),
        lambda: paint(win),
    ):
        step()
        states.append(_saved(record))
    assert states[4] == states[1], "the jump did not restore"

    _walk_history(win, states)


def test_req_p6_logic_035_undo_and_redo_go_past_a_jump_with_every_kind_of_content(
    win, qtbot, paint, monkeypatch, tmp_path, make_blob_setup
):
    """REQ-P6-LOGIC-035: masks, groups, smart layers, tilesets, tilemaps, auto-tile."""
    tileset, tilemap = make_blob_setup(tile=16, layers=1)
    tilemap.layers[0].autotile = AutotileRuleset(
        1, tuple(range(1, BLOB_TILE_COUNT + 1))
    )
    tilemap.make_stamp_command(0, 1, 1, 1).execute()
    document = _two_layer_drawing((tileset, tilemap))
    document.add_layer("Masked")
    document.add_layer("Grouped")
    mask = PixelBuffer(32, 32, ColorMode.RGBA)
    mask.data[:, :] = (255, 255, 255, 255)
    document.make_attach_mask_command(2, mask).execute()
    document.make_group_command([3]).execute()
    document.make_smart_layer_command(0).execute()
    record = _open(win, document, tmp_path)
    win._tilemap_canvas.set_brush_gid(1)
    states = [_saved(record)]

    def _stamp(x: int) -> None:
        _click_cell(qtbot, win, x, 3)

    for step in (
        lambda: _stamp(1),
        lambda: _convert(win),
        lambda: paint(win),
        lambda: _stamp(3),
        lambda: _jump(win, qtbot, monkeypatch),
        lambda: _stamp(5),
    ):
        win._tilemap_canvas.set_brush_gid(1)
        step()
        assert record.stack.index() == len(states), "one step, one entry"
        states.append(_saved(record))
        assert states[-1] != states[-2]

    _walk_history(win, states)


def test_req_p6_logic_035_two_jumps_to_one_checkpoint_undo_and_redo(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-LOGIC-035: each jump keeps its own copy of the drawing."""
    record = _new(win)
    states = [_saved(record)]
    for step in (
        lambda: paint(win),
        lambda: _convert(win),
        lambda: paint(win),
        lambda: _jump(win, qtbot, monkeypatch),
        lambda: paint(win),
        lambda: _jump(win, qtbot, monkeypatch),
        lambda: paint(win),
    ):
        step()
        states.append(_saved(record))
    assert states[4] == states[6] == states[1]

    _walk_history(win, states)


def test_req_p6_logic_035_a_new_edit_after_undoing_past_a_jump(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-LOGIC-035: the new branch of the history undoes and redoes."""
    record = _new(win)
    states = [_saved(record)]
    for step in (
        lambda: paint(win),
        lambda: _convert(win),
        lambda: paint(win),
        lambda: _jump(win, qtbot, monkeypatch),
        lambda: paint(win),
    ):
        step()
        states.append(_saved(record))
    for _ in range(3):
        win._undo_action.trigger()
    assert record.stack.index() == 2
    assert _saved(record) == states[2]

    paint(win)
    states = states[:3] + [_saved(record)]

    _walk_history(win, states)


def test_req_p6_ui_037_the_jump_entry_still_names_its_checkpoint(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-UI-037: found again on the stack with no other reference kept."""
    record = _new(win)
    paint(win)
    _convert(win)
    paint(win)
    _jump(win, qtbot, monkeypatch)
    gc.collect()

    entry = record.stack.command(record.stack.count() - 1)

    assert isinstance(entry, commands.CheckpointJumpCommand)
    conversion = record.stack.command(1)
    assert entry.checkpoint_id is not None
    assert entry.checkpoint_id == conversion.checkpoint_id


def _logical_plane(record: _DocTab) -> Tuple[Any, Dict[Any, List[List[int]]]]:
    """The first tilemap layer's ruleset and its stored logical cells."""
    layer = record.document.tilemaps[0].layers[0]
    cells = {key: chunk.tolist() for key, chunk in layer._logical_chunk_items()}
    return layer.autotile, cells


def test_req_p6_ui_037_a_jump_restores_a_logical_plane_kept_while_auto_tile_is_off(
    win, qtbot, monkeypatch, tmp_path, make_blob_setup
):
    """REQ-P6-UI-037: the kept terrain comes back cell for cell, auto-tile off."""
    tileset, tilemap = make_blob_setup(tile=16, layers=1)
    layer = tilemap.layers[0]
    layer.autotile = AutotileRuleset(1, tuple(range(1, BLOB_TILE_COUNT + 1)))
    tilemap.make_stamp_command(0, 1, 1, 1).execute()
    tilemap.make_stamp_command(0, 2, 1, 1).execute()
    make_set_autotile_command(layer, None).execute()
    record = _open(win, _two_layer_drawing((tileset, tilemap)), tmp_path)
    before = _logical_plane(record)
    assert before[0] is None and before[1], "no terrain is kept with auto-tile off"

    _convert(win)
    win._tilemap_canvas.set_brush_gid(1)
    win._tilemap_layer_panel._list.setCurrentRow(0)
    switch = win._tilemap_layer_panel._autotile_check
    switch.click()
    _click_cell(qtbot, win, 5, 3)
    switch.click()
    edited = _logical_plane(record)
    assert edited[0] is None and edited[1] != before[1]

    _jump(win, qtbot, monkeypatch)

    assert _logical_plane(record) == before
    _assert_mode_agrees(record)
    win._undo_action.trigger()
    assert _logical_plane(record) == edited
    win._redo_action.trigger()
    assert _logical_plane(record) == before


# --------------------------------------------------------------------------- #
# Every surface works on the document on screen                                #
# --------------------------------------------------------------------------- #


def _surface_drawing(make_blob_setup) -> Document:
    return _two_layer_drawing(make_blob_setup(tile=16, layers=1))


def _listed_colours(panel: QWidget) -> List[Tuple[int, ...]]:
    listing = panel.findChild(QListWidget)
    assert isinstance(listing, QListWidget)
    return [
        tuple(listing.item(row).data(Qt.ItemDataRole.UserRole))
        for row in range(listing.count())
    ]


def _canvas_image(record: _DocTab) -> QImage:
    """The scene over the drawing's rectangle, whatever the view's pan and zoom."""
    width, height = record.document.width, record.document.height
    image = QImage(width * 4, height * 4, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    record.scene.render(painter, QRectF(image.rect()), QRectF(0, 0, width, height))
    painter.end()
    return image


def _shown(win: Main_Window) -> Dict[str, Any]:
    """What the surfaces that hold a part of the drawing show."""
    record = _record(win)
    tiles = win._tileset_editor._grid
    return {
        "canvas": _canvas_image(record),
        "mode label": win._palette_panel._mode_label.text(),
        "convert commands": (
            win._to_indexed_action.isEnabled(),
            win._to_rgba_action.isEnabled(),
        ),
        "palette panel": _listed_colours(win._palette_panel),
        "palette editor": _listed_colours(win._palette_editor),
        "layer panel": win._layer_panel._tree.topLevelItemCount(),
        "timeline": win._timeline_panel._strip.count(),
        "tileset editor": [
            tiles.item(row).icon().pixmap(32, 32).toImage()
            for row in range(min(tiles.count(), 2))
        ],
        "tilemap layers": win._tilemap_layer_panel._list.count(),
    }


def test_req_p6_ui_037_every_surface_shows_the_restored_drawing(
    win, qtbot, paint, monkeypatch, tmp_path, make_blob_setup
):
    """REQ-P6-UI-037: after the jump, its Undo and its Redo."""
    record = _open(win, _surface_drawing(make_blob_setup), tmp_path)
    _patch_tile_editor(monkeypatch)
    paint(win)
    original = _shown(win)
    _convert(win)
    paint(win)
    _edit_tile(win)
    win._palette_editor.set_active_color((9, 8, 7, 255))
    win._palette_editor._add_button.click()
    changed = _shown(win)
    for key in (
        "canvas",
        "mode label",
        "palette panel",
        "layer panel",
        "tileset editor",
    ):
        assert changed[key] != original[key], f"the set-up does not change {key}"

    _jump(win, qtbot, monkeypatch)

    restored = _shown(win)
    assert [k for k in original if restored[k] != original[k]] == []
    assert win._tilemap_canvas._scene.tilemap() is record.document.tilemaps[0]
    win._undo_action.trigger()
    undone = _shown(win)
    assert [k for k in changed if undone[k] != changed[k]] == []
    assert win._tilemap_canvas._scene.tilemap() is record.document.tilemaps[0]
    win._redo_action.trigger()
    redone = _shown(win)
    assert [k for k in original if redone[k] != original[k]] == []


@pytest.mark.parametrize("frame_missing", [False, True], ids=["same", "gone"])
@pytest.mark.parametrize("state", ["after-jump", "after-undo", "after-redo"])
def test_req_p6_ui_037_every_surface_edits_the_drawing_on_screen(
    win, qtbot, paint, monkeypatch, tmp_path, make_blob_setup, state, frame_missing
):
    """REQ-P6-UI-037: also when the frame on screen is not in the checkpoint."""
    record = _open(win, _surface_drawing(make_blob_setup), tmp_path)
    _patch_tile_editor(monkeypatch)
    paint(win)
    _convert(win)
    paint(win)
    if frame_missing:
        win._timeline_panel._add_action.trigger()
        win._timeline_panel._strip.setCurrentRow(1)
        assert record.scene.frame_index == 1

    _jump(win, qtbot, monkeypatch)
    if state != "after-jump":
        win._undo_action.trigger()
    if state == "after-redo":
        win._redo_action.trigger()
    assert record.scene.frame_index < len(record.document.frames)
    assert win._timeline_panel.active_index < len(record.document.frames)

    def _palette() -> None:
        win._palette_editor.set_active_color((13, 14, 15, 255))
        win._palette_editor._add_button.click()

    def _tilemap() -> None:
        win._tilemap_canvas.set_brush_gid(2)
        _click_cell(qtbot, win, 3, 2)

    edits = {
        "canvas": lambda: paint(win),
        "palette editor": _palette,
        "tileset editor": lambda: _edit_tile(win),
        "tilemap canvas": _tilemap,
        "layer panel": lambda: _layer_row(win)._vis.click(),
        "timeline": win._timeline_panel._duplicate_action.trigger,
    }
    start, index = _saved(record), record.stack.index()
    for number, (surface, edit) in enumerate(edits.items()):
        saved = _saved(record)
        edit()
        assert record.stack.index() == index + number + 1, f"{surface}: no entry"
        assert _saved(record) != saved, f"{surface}: edits another document"
    _assert_mode_agrees(record)
    for _ in edits:
        win._undo_action.trigger()
    assert _saved(record) == start


# --------------------------------------------------------------------------- #
# A jump that cannot be made, preferences, an evicted checkpoint               #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "error",
    [MemoryError("marker-2931"), snapshot_store.SnapshotStoreError("marker-2931")],
    ids=["out-of-memory", "target-unreadable"],
)
def test_req_p6_logic_035_a_jump_that_cannot_be_made_changes_nothing(
    win, boxes, qtbot, paint, monkeypatch, caplog, error
):
    """REQ-P6-LOGIC-035: no entry, no change, and the user is told (ADR-0075)."""
    record = _new(win)
    paint(win)
    before_conversion = _saved(record)
    _convert(win)
    paint(win)
    listed = _checkpoints(win, monkeypatch)
    saved, history = _saved(record), _history(record)
    caplog.set_level(logging.WARNING, logger=failure_messages.__name__)

    with monkeypatch.context() as failing:
        _fail(failing, "document_of", error)
        _jump(win, qtbot, monkeypatch)

    assert _saved(record) == saved
    assert _history(record) == history
    assert record.document.mode is ColorMode.INDEXED
    assert _checkpoints(win, monkeypatch) == listed
    title, body = boxes.shown[-1]
    sentence = failure_messages.failure_text(failure_messages.failure_kind(error))
    assert title and sentence in body, f"the failure was not explained: {body!r}"
    assert "marker-2931" not in title + body, "the exception's text is shown"
    assert any(
        r.name == failure_messages.__name__ and r.exc_info and r.exc_info[1] is error
        for r in caplog.records
    ), "the failure was not logged"
    _jump(win, qtbot, monkeypatch)  # control: with the store working it jumps
    assert _saved(record) == before_conversion


def test_req_p6_logic_035_a_dont_ask_again_answer_survives_a_jump_and_its_undo(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-LOGIC-035: confirmation preferences are not document content."""
    record = _new(win)
    paint(win)
    _convert(win)
    paint(win)
    record.document.prefs = record.document.prefs.with_value(
        CONFIRM_CEL_OVERWRITE, "suppressed"
    )

    for step in (
        lambda: _jump(win, qtbot, monkeypatch),
        win._undo_action.trigger,
        win._redo_action.trigger,
    ):
        step()
        assert record.document.prefs.get(CONFIRM_CEL_OVERWRITE) == "suppressed"


def test_req_p6_logic_035_an_evicted_checkpoint_does_not_break_a_jump_made_to_it(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-LOGIC-035: the jump in the history holds what it needs."""
    record = _new(win)
    _set_limit(monkeypatch, "MAX_CHECKPOINTS_PER_DOCUMENT", 1)
    paint(win)
    _convert(win)
    paint(win)
    before_jump = _saved(record)
    _jump(win, qtbot, monkeypatch)
    after_jump = _saved(record)
    paint(win)
    first = _checkpoints(win, monkeypatch)
    _convert(win)
    listed = _checkpoints(win, monkeypatch)
    assert len(first) == len(listed) == 1, "the limit did not evict"

    win._undo_action.trigger()  # the second conversion
    win._undo_action.trigger()  # the edit
    win._undo_action.trigger()  # the jump

    assert _saved(record) == before_jump
    _assert_mode_agrees(record)
    win._redo_action.trigger()
    assert _saved(record) == after_jump
    _assert_mode_agrees(record)


# --------------------------------------------------------------------------- #
# The limit on jumps, at the real sizes                                        #
# --------------------------------------------------------------------------- #


def _pixel_bytes(document: Document) -> int:
    return sum(
        layer.buffer.data.nbytes
        for frame in document.frames
        for layer in iter_layers(frame.layers)
    )


@_ONCE
def test_req_p6_logic_035_the_third_jump_on_a_full_size_drawing_removes_the_first(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-LOGIC-035: jump 3, the edit and jump 2 stay; nothing before them."""
    record = _new(win, MAX_CANVAS_WIDTH, MAX_CANVAS_HEIGHT)
    assert _pixel_bytes(record.document) == 132_710_400
    paint(win)
    _convert(win)
    paint(win)
    _jump(win, qtbot, monkeypatch)
    paint(win)
    before_jump_2 = _saved(record)
    _jump(win, qtbot, monkeypatch)
    before_edit_4 = _saved(record)
    paint(win)
    before_jump_3 = _saved(record)
    assert record.stack.count() == 7, "two jumps are kept whatever their size"

    _jump(win, qtbot, monkeypatch)

    after_jump_3 = _saved(record)
    assert (record.stack.count(), record.stack.index()) == (3, 3)
    for expected in (before_jump_3, before_edit_4, before_jump_2):
        win._undo_action.trigger()
        assert _saved(record) == expected
        _assert_mode_agrees(record)
    assert not win._undo_action.isEnabled()
    for expected in (before_edit_4, before_jump_3, after_jump_3):
        win._redo_action.trigger()
        assert _saved(record) == expected


def _animation(width: int, height: int, layers: int, frames: int) -> Document:
    document = Document(width, height, palette=Palette(STARTER))
    for number in range(1, layers):
        document.add_layer(f"Layer {number}")
    for index in range(frames - 1):
        document.make_duplicate_frame_command(index).execute()
    return document


def _edits_and_jumps(win, qtbot, monkeypatch, paint, number: int) -> List[str]:
    """Edit and jump ``number`` times; return the saved form after every step."""
    states: List[str] = []
    for _ in range(number):
        paint(win)
        states.append(_saved(_record(win)))
        _jump(win, qtbot, monkeypatch)
        states.append(_saved(_record(win)))
    return states


def _undo_to_the_end(win: Main_Window, expected: Sequence[str]) -> None:
    """One Undo per expected state, newest first; then Undo is unavailable."""
    record = _record(win)
    for number, state in enumerate(expected, start=1):
        win._undo_action.trigger()
        assert _saved(record) == state, f"Undo {number} of {len(expected)}"
        _assert_mode_agrees(record)
    assert not win._undo_action.isEnabled(), "a removed step can still be undone"


@_ONCE
def test_req_p6_logic_035_jumps_stay_while_all_together_are_within_the_limit(
    win, qtbot, paint, monkeypatch, tmp_path
):
    """REQ-P6-LOGIC-035: exactly at the limit all stay; only a jump removes."""
    record = _open(win, _animation(1280, 720, 3, 4), tmp_path)
    assert _pixel_bytes(record.document) == 44_236_800
    _convert(win)
    win._undo_action.trigger()

    states = _edits_and_jumps(win, qtbot, monkeypatch, paint, 3)

    assert (record.stack.count(), record.stack.index()) == (6, 6)
    _convert(win)
    win._undo_action.trigger()
    win._redo_action.trigger()
    assert record.stack.count() == 7, "a conversion, Undo or Redo removed steps"
    win._undo_action.trigger()
    paint(win)
    assert record.stack.count() == 7, "an edit removed steps"
    states.append(_saved(record))

    _jump(win, qtbot, monkeypatch)

    assert (record.stack.count(), record.stack.index()) == (5, 5)
    _undo_to_the_end(win, states[:-6:-1])


@_ONCE
def test_req_p6_logic_035_small_drawings_keep_every_jump(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-LOGIC-035: four jumps on a 64 by 64 drawing remove nothing."""
    record = _new(win, 64, 64)
    paint(win)
    _convert(win)
    win._undo_action.trigger()
    win._undo_action.trigger()
    start = _saved(record)

    states = _edits_and_jumps(win, qtbot, monkeypatch, paint, 4)

    assert (record.stack.count(), record.stack.index()) == (8, 8)
    _undo_to_the_end(win, [*reversed(states[:-1]), start])


@_ONCE
@pytest.mark.parametrize("counted", ["mask", "tilemap-cells"])
def test_req_p6_logic_035_masks_and_tilemap_cells_count_toward_the_limit(
    win, qtbot, paint, monkeypatch, tmp_path, make_tilemap_setup, counted
):
    """REQ-P6-LOGIC-035: the third jump goes over and removes the first."""
    document = _animation(1280, 720, 3, 4)
    if counted == "mask":
        mask = PixelBuffer(1280, 720, ColorMode.RGBA)
        mask.data[:, :] = (255, 255, 255, 255)
        document.make_attach_mask_command(0, mask).execute()
    else:
        assert TILEMAP_CHUNK_SIZE == 16
        tileset, tilemap = make_tilemap_setup(cols=4, rows=2, tile=16, layers=1)
        for x, y in itertools.product(range(16), range(16)):
            tilemap.make_stamp_command(0, x, y, 1).execute()
        document.make_add_tileset_command(tileset).execute()
        document.make_add_tilemap_command(tilemap).execute()
    record = _open(win, document, tmp_path)
    _convert(win)
    win._undo_action.trigger()
    states = _edits_and_jumps(win, qtbot, monkeypatch, paint, 2)
    assert record.stack.count() == 4

    states += _edits_and_jumps(win, qtbot, monkeypatch, paint, 1)

    assert (record.stack.count(), record.stack.index()) == (3, 3)
    _undo_to_the_end(win, states[-2:-5:-1])


# --------------------------------------------------------------------------- #
# Removal: the question, the checkpoints, the unsaved mark                     #
# --------------------------------------------------------------------------- #

#: One 64 by 64 RGBA drawing; the limit on jumps is lowered to that, so that the
#: same steps go as with a full-size drawing and the real limit.
_SMALL_LIMIT = 64 * 64 * 4


def _long_history(
    win,
    qtbot,
    monkeypatch,
    paint,
    *,
    last_edit: bool = True,
    after_step: Optional[Callable[[str], None]] = None,
) -> _DocTab:
    """Edit, convert, edit, jump, edit, jump and, with ``last_edit``, an edit."""
    record = _new(win, 64, 64)
    _set_limit(monkeypatch, "MAX_KEPT_JUMP_BYTES", _SMALL_LIMIT)
    steps: List[Tuple[str, Callable[[], None]]] = [
        ("edit 1", lambda: paint(win)),
        ("conversion", lambda: _convert(win)),
        ("edit 2", lambda: paint(win)),
        ("jump 1", lambda: _jump(win, qtbot, monkeypatch)),
        ("edit 3", lambda: paint(win)),
        ("jump 2", lambda: _jump(win, qtbot, monkeypatch)),
    ]
    if last_edit:
        steps.append(("edit 4", lambda: paint(win)))
    for name, step in steps:
        step()
        if after_step is not None:
            after_step(name)
    assert record.stack.count() == len(steps), "the set-up already removed steps"
    return record


@pytest.mark.parametrize("last_edit", [True, False], ids=["edited", "not-edited"])
def test_req_p6_ui_037_a_jump_that_will_remove_steps_says_so_before_it_acts(
    win, boxes, qtbot, paint, monkeypatch, last_edit
):
    """REQ-P6-UI-037: one box; cancel removes nothing, confirm jumps and removes."""
    record = _long_history(win, qtbot, monkeypatch, paint, last_edit=last_edit)
    listed = _checkpoints(win, monkeypatch)
    saved, history = _saved(record), _history(record)
    steps = record.stack.count()
    at_question: List[int] = []
    boxes.shown.clear()
    boxes.on_show = lambda: at_question.append(record.stack.count())
    boxes.confirm = False

    _jump(win, qtbot, monkeypatch)

    assert len(boxes.shown) == 1, boxes.shown
    title, body = boxes.shown[0]
    assert title == _TITLE
    assert _STEPS_WILL_GO in body
    if last_edit:
        assert _DOCUMENT_WILL_RETURN in body
        assert body.index(_DOCUMENT_WILL_RETURN) < body.index(_STEPS_WILL_GO)
    assert _saved(record) == saved
    assert _history(record) == history
    assert _checkpoints(win, monkeypatch) == listed

    boxes.confirm = True
    _jump(win, qtbot, monkeypatch)

    assert at_question == [steps, steps], "steps went before the user confirmed"
    kept = 3 if last_edit else 2
    assert (record.stack.count(), record.stack.index()) == (kept, kept)


def test_req_p6_ui_037_an_unreadable_target_removes_nothing(
    win, boxes, qtbot, paint, monkeypatch
):
    """REQ-P6-UI-037: confirmed, but the checkpoint cannot be read."""
    record = _long_history(win, qtbot, monkeypatch, paint)
    listed = _checkpoints(win, monkeypatch)
    saved, history = _saved(record), _history(record)
    boxes.shown.clear()

    with monkeypatch.context() as failing:
        _fail(failing, "document_of", snapshot_store.SnapshotStoreError("broken"))
        _jump(win, qtbot, monkeypatch)

    assert len(boxes.shown) == 2, "expected the question and then the failure"
    assert _saved(record) == saved
    assert _history(record) == history
    assert _checkpoints(win, monkeypatch) == listed


def test_req_p6_logic_035_removing_steps_touches_no_checkpoint(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-LOGIC-035: a jump to a checkpoint older than the removed steps."""
    before_conversion: List[Saved] = []

    def _note(name: str) -> None:
        if name == "edit 1":
            before_conversion.append(_saved(_record(win)))

    record = _long_history(win, qtbot, monkeypatch, paint, after_step=_note)
    listed = _checkpoints(win, monkeypatch)
    _jump(win, qtbot, monkeypatch)
    assert record.stack.count() == 3, "the third jump removed nothing"
    assert _checkpoints(win, monkeypatch) == listed

    paint(win)
    before_jump = _saved(record)
    _jump(win, qtbot, monkeypatch)

    assert _saved(record) == before_conversion[0]
    _assert_mode_agrees(record)
    win._undo_action.trigger()
    assert _saved(record) == before_jump


@pytest.mark.parametrize(
    "saved_after, unsaved",
    [
        ("edit 4", [True, False, True, True]),
        ("edit 3", [True, True, True, False]),
        ("edit 2", [True, True, True, True]),
    ],
    ids=["after-edit-4", "after-edit-3", "at-a-removed-step"],
)
def test_req_p6_logic_035_removing_steps_keeps_the_unsaved_mark_right(
    win, qtbot, paint, monkeypatch, tmp_path, saved_after, unsaved
):
    """REQ-P6-LOGIC-035: unsaved after jump 3 and after each of its three Undos."""
    path = str(tmp_path / "work.pixproj")

    def _save(name: str) -> None:
        if name == saved_after:
            assert win.save_document(path) is True

    record = _long_history(win, qtbot, monkeypatch, paint, after_step=_save)
    _jump(win, qtbot, monkeypatch)
    assert record.stack.count() == 3, "the third jump removed nothing"

    seen = [not record.stack.isClean()]
    for _ in range(3):
        win._undo_action.trigger()
        seen.append(not record.stack.isClean())

    assert seen == unsaved
    assert win.save_document(path) is True
    assert record.stack.isClean()


# --------------------------------------------------------------------------- #
# Every kind of undo step is added again and still works                       #
# --------------------------------------------------------------------------- #


def _cmd_paint(win, qtbot, monkeypatch, paint) -> None:
    paint(win)


def _cmd_layer(win, qtbot, monkeypatch, paint) -> None:
    win._layer_panel._add_action.trigger()


def _cmd_frame(win, qtbot, monkeypatch, paint) -> None:
    win._timeline_panel._add_action.trigger()


def _cmd_tileset(win, qtbot, monkeypatch, paint) -> None:
    _patch_tile_editor(monkeypatch)
    _edit_tile(win)


def _cmd_tilemap(win, qtbot, monkeypatch, paint) -> None:
    win._tilemap_canvas.set_brush_gid(2)
    _click_cell(qtbot, win, 3, 2)


def _cmd_logic(win, qtbot, monkeypatch, paint) -> None:
    win._palette_editor.set_active_color((13, 14, 15, 255))
    win._palette_editor._add_button.click()


def _cmd_assistant(win, qtbot, monkeypatch, paint) -> None:
    document = _record(win).document
    win._on_assistant_edits(
        (document.make_set_metadata_command("note", "assistant"),), "Assistant step"
    )


def _cmd_automation(win, qtbot, monkeypatch, paint) -> None:
    document = _record(win).document
    win._on_automation_result(document.make_set_metadata_command("note", "automation"))


def _cmd_resize(win, qtbot, monkeypatch, paint) -> None:
    monkeypatch.setattr(
        Canvas_Size_Dialog, "exec", lambda _d: QDialog.DialogCode.Accepted
    )
    monkeypatch.setattr(Canvas_Size_Dialog, "target_size", lambda _d: (33, 32))
    win._on_canvas_size()


def _cmd_jump(win, qtbot, monkeypatch, paint) -> None:
    _jump(win, qtbot, monkeypatch)


#: Command class of ``ui/commands`` -> the window's way to push one.
_STEP_KINDS: Dict[str, Callable[..., None]] = {
    "PaintCommand": _cmd_paint,
    "LayerCommand": _cmd_layer,
    "FrameCommand": _cmd_frame,
    "TilesetCommand": _cmd_tileset,
    "TilemapCommand": _cmd_tilemap,
    "LogicCommand": _cmd_logic,
    "AssistantCommand": _cmd_assistant,
    "AutomationCommand": _cmd_automation,
    "CanvasResizeCommand": _cmd_resize,
    "CheckpointJumpCommand": _cmd_jump,
}

#: These live on the asset library's own stack, never on a document's.
_LIBRARY_STEPS = {"AddTagCommand", "RemoveTagCommand"}


def test_req_p6_logic_035_every_kind_of_document_step_is_covered():
    """REQ-P6-LOGIC-035: a new command class fails here until it has a case."""
    declared = {
        name
        for name, member in inspect.getmembers(commands, inspect.isclass)
        if issubclass(member, QUndoCommand)
        and member.__module__ == commands.__name__
        and not name.startswith("_")
    }

    assert declared - _LIBRARY_STEPS == set(_STEP_KINDS)


def _eight_layers(make_tilemap_setup) -> Document:
    document = Document(32, 32, palette=Palette(STARTER))
    for number in range(1, 8):
        document.add_layer(f"Layer {number}")
    tileset, tilemap = make_tilemap_setup(cols=4, rows=2, tile=16, layers=1)
    document.make_add_tileset_command(tileset).execute()
    document.make_add_tilemap_command(tilemap).execute()
    return document


@pytest.mark.parametrize("kind", [*_STEP_KINDS, "Import Tiled macro"])
def test_req_p6_logic_035_a_step_added_again_after_a_removal_still_works(
    win, qtbot, paint, monkeypatch, tmp_path, make_tilemap_setup, kind
):
    """REQ-P6-LOGIC-035: saved form, Undo text and Undo's availability."""
    record = _open(win, _eight_layers(make_tilemap_setup), tmp_path)
    # Three jumps of this drawing fit, four do not.
    one_jump = 32 * 32 * 4 * 8
    _set_limit(monkeypatch, "MAX_KEPT_JUMP_BYTES", 3 * one_jump + one_jump // 2)
    _convert(win)
    win._undo_action.trigger()
    # The history as it would be with nothing removed: the saved form at each
    # index, and the Undo text of each step.
    states = [_saved(record)]
    texts: List[str] = []

    def _step(action: Callable[[], None]) -> None:
        action()
        assert record.stack.index() == record.stack.count(), "nothing to redo"
        states.append(_saved(record))
        texts.append(record.stack.undoText())

    _step(lambda: _jump(win, qtbot, monkeypatch))
    _step(lambda: _jump(win, qtbot, monkeypatch))
    place = record.stack.count()
    assert place == 2

    if kind == "Import Tiled macro":
        tileset, tilemap = make_tilemap_setup(cols=2, rows=2, tile=16, layers=1)
        tilemap.make_stamp_command(0, 0, 0, 1).execute()
        monkeypatch.setattr(
            sys.modules[Main_Window.__module__],
            "import_tilemap_dialog",
            lambda _parent: tilemap,
        )
        _step(win._on_import_tiled)
        assert record.stack.command(place).childCount() == 2
    else:
        _step(lambda: _STEP_KINDS[kind](win, qtbot, monkeypatch, paint))
        assert type(record.stack.command(place)).__name__ == kind
    _step(lambda: _jump(win, qtbot, monkeypatch))
    _step(lambda: _jump(win, qtbot, monkeypatch))

    removed = len(states) - 1 - record.stack.count()
    assert 1 <= removed <= place, f"{removed} steps removed; the step must stay"
    for direction in ("undo", "redo", "undo"):
        indexes = (
            range(record.stack.count() - 1, -1, -1)
            if direction == "undo"
            else range(1, record.stack.count() + 1)
        )
        action = win._undo_action if direction == "undo" else win._redo_action
        for index in indexes:
            assert action.isEnabled(), f"{direction} unavailable before {index}"
            action.trigger()
            assert (
                _saved(record) == states[removed + index]
            ), f"{direction}: wrong at {index}"
            _assert_mode_agrees(record)
            expected = texts[removed + index - 1] if index else ""
            assert record.stack.undoText() == expected
            assert win._undo_action.isEnabled() is (index > 0)


# --------------------------------------------------------------------------- #
# Presentation: names, keyboard, theme, language                               #
# --------------------------------------------------------------------------- #


class _BracketingTranslator(QTranslator):
    """Translate every source string to itself inside a pair of brackets."""

    def isEmpty(self) -> bool:  # noqa: N802 (Qt override)
        return False

    def translate(  # noqa: N802 (Qt override)
        self,
        context: str,
        source_text: str,
        disambiguation: Optional[str] = None,
        n: int = -1,
    ) -> str:
        return f"{_OPEN}{source_text}{_CLOSE}"


def _unbracketed_letters(text: str) -> str:
    depth, letters = 0, []
    for char in text:
        if char == _OPEN:
            depth += 1
        elif char == _CLOSE:
            depth -= 1
        elif depth == 0 and char.isalpha():
            letters.append(char)
    return "".join(letters)


@pytest.fixture
def bracketing():
    """Install and remove the bracketing translator around a part of a test."""
    translator = _BracketingTranslator()
    installed: List[bool] = []

    def _install() -> None:
        QCoreApplication.installTranslator(translator)
        installed.append(True)
        QApplication.processEvents()

    try:
        yield _install
    finally:
        if installed:
            QCoreApplication.removeTranslator(translator)


def test_req_p6_ui_037_the_command_stands_by_undo_and_opens_the_checkpoints_dialog(
    win, paint, monkeypatch
):
    """REQ-P6-UI-037: the command, the dialog's title, the named transition."""
    _new(win)
    paint(win)
    _convert(win)
    action = _checkpoints_action(win)
    actions = win._edit_menu.actions()
    first_group = list(itertools.takewhile(lambda a: not a.isSeparator(), actions))
    assert win._undo_action in first_group and action in first_group
    seen: List[Tuple[str, List[str]]] = []

    _open_dialog(
        win,
        monkeypatch,
        lambda d: seen.append((d.windowTitle(), _rows(_list_of(d)))),
    )

    title, rows = seen[0]
    assert title == _TITLE
    assert len(rows) == 1 and "Indexed" in rows[0]


def test_req_p6_ui_036_the_dialog_is_named_keyboard_reachable_and_theme_neutral(
    win, paint, monkeypatch
):
    """REQ-P6-UI-036: accessible names, keyboard focus, no colours of its own."""
    _new(win)
    paint(win)
    _convert(win)

    def _inspect(dialog: QDialog) -> None:
        view = _list_of(dialog)
        assert view.accessibleName(), "the list has no accessible name"
        controls = [view] + [
            b for b in dialog.findChildren(QAbstractButton) if b.isVisibleTo(dialog)
        ]
        for control in controls:
            if isinstance(control, QAbstractButton):
                assert control.accessibleName() or control.text()
            assert control.focusPolicy() & Qt.FocusPolicy.TabFocus, control
        for widget in [dialog, *dialog.findChildren(QWidget)]:
            assert widget.styleSheet() == "", f"own style on {widget!r}"

    _open_dialog(win, monkeypatch, _inspect)


def test_req_p6_ui_036_the_command_and_an_open_dialog_follow_a_language_change(
    win, paint, monkeypatch, bracketing
):
    """REQ-P6-UI-036: retranslated on LanguageChange, rows included."""
    _new(win)
    paint(win)
    _convert(win)
    action = _checkpoints_action(win)

    def _switch(dialog: QDialog) -> None:
        bracketing()
        assert dialog.windowTitle() == f"{_OPEN}{_TITLE}{_CLOSE}"
        for row in _rows(_list_of(dialog)):
            assert row and _unbracketed_letters(row) == "", row
        name = _list_of(dialog).accessibleName()
        assert name and _unbracketed_letters(name) == "", name

    _open_dialog(win, monkeypatch, _switch, action=action)

    assert action.text() == f"{_OPEN}{_COMMAND_TEXT}{_CLOSE}"


def test_req_p6_ui_036_the_question_and_the_refusal_are_translatable(
    win, boxes, qtbot, paint, monkeypatch, bracketing
):
    """REQ-P6-UI-036: every letter of both boxes comes from a source string."""
    record = _long_history(win, qtbot, monkeypatch, paint)
    action = _checkpoints_action(win)
    boxes.shown.clear()
    boxes.confirm = False
    bracketing()

    def _choose(dialog: QDialog) -> None:
        view = _list_of(dialog)
        view.setCurrentIndex(view.model().index(0, 0))
        view.setFocus()
        qtbot.keyClick(view, Qt.Key.Key_Return)

    _open_dialog(win, monkeypatch, _choose, action=action)
    with monkeypatch.context() as failing:
        _fail(failing, "snapshot_of", MemoryError("marker-2931"))
        mode = record.document.mode
        (
            win._to_indexed_action if mode is ColorMode.RGBA else win._to_rgba_action
        ).trigger()

    assert len(boxes.shown) == 2, boxes.shown
    for title, body in boxes.shown:
        assert title and body
        assert _unbracketed_letters(title) == "", title
        assert _unbracketed_letters(body) == "", body


# --------------------------------------------------------------------------- #
# While something else holds the document                                      #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("ending", ["stop-button", "runs-to-its-end"])
def test_req_p9_ui_016_checkpoints_is_disabled_while_a_timelapse_playback_holds(
    win, boxes, qtbot, paint, monkeypatch, ending
):
    """REQ-P9-UI-016, REQ-P6-UI-037: disabled while it plays or is paused."""
    _new(win)
    paint(win)
    _convert(win)
    win.show()
    qtbot.waitExposed(win)
    win._timelapse_dock.show()
    win._timelapse_dock.raise_()
    controls = win._timelapse_controls
    action = _checkpoints_action(win)

    def _press(button) -> None:
        assert button.isVisible() and button.isEnabled(), button.text()
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)

    _press(controls._record_button)
    for _ in range(4):
        paint(win)
    _press(controls._record_button)
    assert controls.frame_count() == 4
    assert action.isEnabled(), "the set-up leaves the command unavailable"
    controls._speed_combo.setCurrentIndex(0)  # the slowest offered

    lock = controls.playbackEditLockChanged
    with qtbot.waitSignal(controls.frameReady, timeout=10000):
        with qtbot.waitSignal(lock, check_params_cb=bool, timeout=2000):
            _press(controls._play_button)
    assert controls._play_button.isChecked(), "the playback does not run"
    assert not action.isEnabled(), "enabled while the playback runs"

    _press(controls._play_button)  # pause
    assert not controls._play_button.isChecked()
    assert not action.isEnabled(), "enabled while the playback is paused"

    _press(controls._play_button)  # resume
    assert controls._play_button.isChecked()
    assert not action.isEnabled(), "enabled after the playback resumed"

    with qtbot.waitSignal(lock, check_params_cb=lambda on: not on, timeout=15000):
        if ending == "stop-button":
            _press(controls._stop_button)

    assert boxes.shown == []
    assert action.isEnabled(), "still disabled after the playback ended"
    assert len(_checkpoints(win, monkeypatch)) == 1


def test_req_p6_ui_037_checkpoints_is_disabled_while_an_automation_runs(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-UI-037: disabled, as Undo is, until the run has ended."""
    record = _new(win)
    paint(win)
    _convert(win)
    action = _checkpoints_action(win)
    assert action.isEnabled() and win._undo_action.isEnabled()
    result = record.document.make_set_metadata_command("note", "automation")
    release = threading.Event()

    def _held_job(_cancel: threading.Event):
        release.wait(30)
        return result

    controller = win._automation_controller
    try:
        with qtbot.waitSignal(controller.busyChanged, check_params_cb=bool):
            controller.submit(_held_job)
        assert controller.is_busy()
        assert not win._undo_action.isEnabled(), "the run does not hold Undo"
        assert not action.isEnabled(), "enabled while an automation runs"
    finally:
        with qtbot.waitSignal(
            controller.busyChanged, check_params_cb=lambda on: not on, timeout=10000
        ):
            release.set()

    assert action.isEnabled(), "still disabled after the run ended"
    assert len(_checkpoints(win, monkeypatch)) == 1


# --------------------------------------------------------------------------- #
# Pixels lifted and not yet put down                                           #
# --------------------------------------------------------------------------- #

_PATTERN = {(2, 2), (3, 3), (4, 4)}
#: The pattern moved by (4, 2), over an empty place.
_MOVED_PATTERN = {(6, 4), (7, 5), (8, 6)}


#: A pixel of another colour that the moved pattern covers.
_BLOCKER_AT = (7, 5)
_BLOCKER = (0, 200, 0, 255)


class _Questions(list):
    """One entry per question about covered pixels; refused unless ``accept``."""

    accept = False


@pytest.fixture
def overwrite_questions(monkeypatch):
    """Answer, and count, any question about covered pixels."""
    asked = _Questions()

    def _exec(dialog: QDialog) -> int:
        asked.append(True)
        if asked.accept:
            return QDialog.DialogCode.Accepted
        return QDialog.DialogCode.Rejected

    monkeypatch.setattr(Overwrite_Confirm_Dialog, "exec", _exec)
    yield asked
    # A test that fails with the button held must not leave it held.
    if QGuiApplication.mouseButtons() & Qt.MouseButton.LeftButton:
        QTest.mouseRelease(QWidget(), Qt.MouseButton.LeftButton)


def _draw_pattern(win: Main_Window) -> None:
    record = _record(win)
    # An indexed floating move takes entry 0 as "empty": make it transparent.
    palette = record.document.palette
    palette.replace([TRANSPARENT, *palette.colors()])
    win._on_palette_edited()
    for x, y in _PATTERN:
        record.scene.active_layer().buffer.set_pixel(x, y, RED)


def _occupied(record: _DocTab) -> set:
    """The pixels of the active layer that can be seen, in either colour mode."""
    buffer = record.scene.active_layer().buffer
    if buffer.mode is ColorMode.RGBA:
        visible = buffer.data[:, :, 3] > 0
    else:
        alphas = np.array([colour[3] for colour in record.document.palette.colors()])
        visible = alphas[buffer.data] > 0
    rows, columns = np.nonzero(visible)
    return {(int(x), int(y)) for x, y in zip(columns, rows)}


def _lift(win: Main_Window) -> None:
    """Lift the pattern with real mouse events and leave the button held."""
    record = _record(win)
    view = record.view
    win._tool_actions[RectSelectTool.tool_id].trigger()
    view.set_selection(
        rect_mask(record.document.width, record.document.height, 2, 2, 4, 4)
    )
    prepare_for_click(view)
    real_press_pixel(view, 3, 3)
    real_move_pixel(view, 7, 5)
    assert view.floating_controller().is_active(), "nothing was lifted"


def _release(win: Main_Window) -> None:
    real_release_pixel(_record(win).view, 7, 5)


def _lifted_and_index(record: _DocTab) -> Tuple[bool, int]:
    return record.view.floating_controller().is_active(), record.stack.index()


def _draw_pattern_and_blocker(win: Main_Window) -> None:
    _draw_pattern(win)
    _record(win).scene.active_layer().buffer.set_pixel(*_BLOCKER_AT, _BLOCKER)


def _lift_and_refuse(win: Main_Window, asked: _Questions) -> None:
    """Lifted pixels and no button held: released over other pixels and refused.

    Every later question is confirmed.
    """
    _lift(win)
    _release(win)
    assert asked == [True], "the release over other pixels did not ask"
    assert _record(win).view.floating_controller().is_active()
    asked.clear()
    asked.accept = True


def _dialogs_opened_by(action, monkeypatch) -> List[str]:
    """Trigger ``action`` and name every dialog it opens, run modally or shown."""
    opened: List[str] = []

    def _exec(dialog: QDialog) -> int:
        opened.append(type(dialog).__name__)
        return QDialog.DialogCode.Rejected

    with monkeypatch.context() as patch:
        patch.setattr(QDialog, "exec", _exec)
        action.trigger()
    for widget in QApplication.topLevelWidgets():
        if isinstance(widget, QDialog) and widget.isVisible():
            opened.append(type(widget).__name__)
            widget.close()
    return opened


def test_req_p6_logic_035_lifted_pixels_are_put_down_before_the_checkpoint(
    win, qtbot, paint, monkeypatch, overwrite_questions
):
    """REQ-P6-LOGIC-035 (SC-L035-14), REQ-P1-UI-027.

    No button held: the move, then the conversion, and the jump keeps the move.
    Button held: the conversion does nothing, and the release puts the pixels
    down.
    """
    record = _new(win)
    _draw_pattern_and_blocker(win)
    drawn = _saved(record)
    _lift_and_refuse(win, overwrite_questions)
    index = record.stack.index()

    _convert(win)

    assert overwrite_questions == [True], "the question was not asked again"
    assert _lifted_and_index(record) == (
        False,
        index + 2,
    ), "(still lifted, undo index): expected the move and then the conversion"
    assert record.stack.text(index + 1) == "Convert to Indexed"
    assert record.stack.text(index) != "Convert to Indexed"
    assert _occupied(record) == _MOVED_PATTERN
    win._undo_action.trigger()
    moved = _saved(record)
    assert record.document.mode is ColorMode.RGBA
    assert _occupied(record) == _MOVED_PATTERN
    win._undo_action.trigger()
    assert _saved(record) == drawn
    win._redo_action.trigger()
    win._redo_action.trigger()
    paint(win)

    _jump(win, qtbot, monkeypatch)

    assert _saved(record) == moved, "the checkpoint does not hold the moved pixels"
    assert _occupied(record) == _MOVED_PATTERN

    # The button held.
    held = _new(win)
    _draw_pattern(win)
    drawn = _saved(held)
    _lift(win)
    index = held.stack.index()
    overwrite_questions.clear()

    win._to_indexed_action.trigger()

    assert (held.document.mode, *_lifted_and_index(held)) == (
        ColorMode.RGBA,
        True,
        index,
    ), "(mode, still lifted, undo index): the conversion ran with the button held"
    _release(win)
    assert _lifted_and_index(held) == (False, index + 1), "not put down as one step"
    assert _occupied(held) == _MOVED_PATTERN
    assert overwrite_questions == [], "asked over an empty destination"
    assert _checkpoints(win, monkeypatch) == [], "a checkpoint was taken"
    win._undo_action.trigger()
    assert _saved(held) == drawn


def test_req_p6_ui_037_lifted_pixels_are_not_lost_by_a_jump(
    win, boxes, qtbot, monkeypatch, overwrite_questions
):
    """REQ-P6-UI-037 (SC-U037-7), REQ-P1-UI-027.

    No button held: put down as one step before the list opens, then the jump
    asks. Button held: the command does nothing, and the release puts the pixels
    down.
    """
    record = _new(win)
    _draw_pattern_and_blocker(win)
    _convert(win)
    converted = _saved(record)
    _lift_and_refuse(win, overwrite_questions)
    index = record.stack.index()
    at_opening: List[Tuple[Any, ...]] = []

    def _choose(dialog: QDialog) -> None:
        at_opening.append((*_lifted_and_index(record), _occupied(record)))
        view = _list_of(dialog)
        view.setCurrentIndex(view.model().index(0, 0))
        view.setFocus()
        qtbot.keyClick(view, Qt.Key.Key_Return)

    _open_dialog(win, monkeypatch, _choose)

    assert overwrite_questions == [True], "the question was not asked again"
    assert at_opening == [
        (False, index + 1, _MOVED_PATTERN)
    ], "(still lifted, undo index, visible pixels) when the list opened"
    assert len(boxes.shown) == 1, "the jump did not ask"
    assert _occupied(record) == _PATTERN | {_BLOCKER_AT}
    assert record.stack.index() == index + 2, "not the move and then the jump"
    win._undo_action.trigger()
    assert _occupied(record) == _MOVED_PATTERN
    win._undo_action.trigger()
    assert _occupied(record) == _PATTERN | {_BLOCKER_AT}
    assert _saved(record) == converted

    # The button held.
    held = _new(win)
    _draw_pattern(win)
    _convert(win)
    converted = _saved(held)
    _lift(win)
    index = held.stack.index()
    overwrite_questions.clear()
    boxes.shown.clear()

    opened = _dialogs_opened_by(_checkpoints_action(win), monkeypatch)

    assert (opened, *_lifted_and_index(held)) == (
        [],
        True,
        index,
    ), "(dialogs, still lifted, undo index): Checkpoints ran with the button held"
    _release(win)
    assert _lifted_and_index(held) == (False, index + 1), "not put down as one step"
    assert _occupied(held) == _MOVED_PATTERN
    assert (overwrite_questions, boxes.shown) == ([], [])
    assert len(_checkpoints(win, monkeypatch)) == 1
    win._undo_action.trigger()
    assert _saved(held) == converted


@pytest.mark.parametrize("target", ["indexed", "rgba"])
def test_req_p6_logic_035_lifted_pixels_stay_down_when_no_checkpoint_can_be_made(
    win, boxes, monkeypatch, overwrite_questions, target
):
    """REQ-P6-LOGIC-035, REQ-P1-UI-027.

    No button held: the conversion is refused; the move is one step and nothing
    else changes. Button held: the conversion does nothing (no refusal box), and
    the release puts the pixels down.
    """
    record = _new(win)
    _draw_pattern_and_blocker(win)
    _convert(win)
    if target == "indexed":
        win._undo_action.trigger()
    mode = record.document.mode
    original = _saved(record)
    action = win._to_indexed_action if target == "indexed" else win._to_rgba_action
    title = "Convert to Indexed" if target == "indexed" else "Convert to RGBA"
    _lift_and_refuse(win, overwrite_questions)
    index = record.stack.index()

    with monkeypatch.context() as failing:
        _fail(failing, "snapshot_of", MemoryError("marker-2931"))
        action.trigger()

    assert overwrite_questions == [True], "the question was not asked again"
    assert _lifted_and_index(record) == (
        False,
        index + 1,
    ), "(still lifted, undo index): the move was not put down first"
    assert record.document.mode is mode
    assert boxes.shown == [(title, _NO_CHECKPOINT)]
    assert _occupied(record) == _MOVED_PATTERN
    assert len(_checkpoints(win, monkeypatch)) == 1
    win._undo_action.trigger()
    assert _saved(record) == original

    # The button held.
    held = _new(win)
    _draw_pattern(win)
    _convert(win)
    if target == "indexed":
        win._undo_action.trigger()
    mode = held.document.mode
    original = _saved(held)
    _lift(win)
    index = held.stack.index()
    overwrite_questions.clear()
    boxes.shown.clear()

    with monkeypatch.context() as failing:
        _fail(failing, "snapshot_of", MemoryError("marker-2931"))
        action.trigger()

    assert (boxes.shown, held.document.mode, *_lifted_and_index(held)) == (
        [],
        mode,
        True,
        index,
    ), "(boxes, mode, still lifted, undo index): it ran with the button held"
    _release(win)
    assert _lifted_and_index(held) == (False, index + 1), "not put down as one step"
    assert _occupied(held) == _MOVED_PATTERN
    assert overwrite_questions == [], "asked over an empty destination"
    assert len(_checkpoints(win, monkeypatch)) == 1
    win._undo_action.trigger()
    assert _saved(held) == original


def test_req_p6_logic_035_lifted_pixels_stay_down_when_the_palette_refuses(
    win, boxes, monkeypatch, overwrite_questions
):
    """REQ-P6-LOGIC-035, REQ-P3-UI-014, REQ-P1-UI-027.

    No button held: the same at a refusal for transparency. Button held: the
    conversion does nothing, and the release puts the pixels down.
    """
    record = _new(win)
    _draw_pattern_and_blocker(win)
    _convert(win)
    win._undo_action.trigger()
    opaque = [(level, level, level, 255) for level in range(MAX_PALETTE_SIZE)]
    record.document.palette.replace(opaque)
    win._on_palette_edited()
    _lift_and_refuse(win, overwrite_questions)
    index = record.stack.index()

    win._to_indexed_action.trigger()

    assert overwrite_questions == [True], "the question was not asked again"
    assert _lifted_and_index(record) == (
        False,
        index + 1,
    ), "(still lifted, undo index): the move was not put down first"
    assert record.document.mode is ColorMode.RGBA
    assert [title for title, _body in boxes.shown] == ["Convert to Indexed"]
    assert _occupied(record) == _MOVED_PATTERN
    assert len(_checkpoints(win, monkeypatch)) == 1
    win._undo_action.trigger()
    assert _occupied(record) == _PATTERN | {_BLOCKER_AT}

    # The button held.
    held = _new(win)
    _draw_pattern(win)
    _convert(win)
    win._undo_action.trigger()
    held.document.palette.replace(opaque)
    win._on_palette_edited()
    _lift(win)
    index = held.stack.index()
    overwrite_questions.clear()
    boxes.shown.clear()

    win._to_indexed_action.trigger()

    assert (boxes.shown, *_lifted_and_index(held)) == (
        [],
        True,
        index,
    ), "(boxes, still lifted, undo index): it ran with the button held"
    _release(win)
    assert _lifted_and_index(held) == (False, index + 1), "not put down as one step"
    assert held.document.mode is ColorMode.RGBA
    assert _occupied(held) == _MOVED_PATTERN
    assert overwrite_questions == [], "asked over an empty destination"
    assert len(_checkpoints(win, monkeypatch)) == 1
    win._undo_action.trigger()
    assert _occupied(held) == _PATTERN


# --------------------------------------------------------------------------- #
# The checkpoints of the branch on screen, and when a jump asks                #
# --------------------------------------------------------------------------- #

#: Where a drawing is marked before a conversion, to tell its checkpoints apart.
_MAIN_MARK = (1, 1)
_BRANCH_MARK = (5, 5)


@pytest.fixture(params=["new-drawing", "opened-project"])
def branch_drawing(request, win, tmp_path) -> _DocTab:
    """A drawing made with New, and one opened from a project file."""
    if request.param == "new-drawing":
        return _new(win)
    return _open(win, Document(32, 32, palette=Palette(STARTER)), tmp_path)


def _mark(record: _DocTab, place: Tuple[int, int]) -> None:
    record.scene.active_layer().buffer.set_pixel(*place, RED)


def _select_branch(win: Main_Window, name: str) -> None:
    listing = win._branching_panel._list
    found = listing.findItems(name, Qt.MatchFlag.MatchExactly)
    assert found, f"the branching panel does not list {name!r}"
    listing.setCurrentItem(found[0])


def _create_branch(win: Main_Window, monkeypatch, name: str) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(
            QInputDialog, "getText", staticmethod(lambda *_a, **_k: (name, True))
        )
        win._branching_panel._new_button.click()
    assert name in win._branching_session.branch_names()


def _switch_to(win: Main_Window, name: str) -> None:
    _select_branch(win, name)
    win._branching_panel._switch_button.click()
    assert win._branching_session.active_branch() == name


def _merge(win: Main_Window, name: str) -> None:
    _select_branch(win, name)
    win._branching_panel._merge_button.click()
    assert name not in win._branching_session.branch_names()


def _marks_restored(win: Main_Window, qtbot, monkeypatch) -> List[Tuple[Any, ...]]:
    """For each listed checkpoint, the marks that a jump to it brings back."""
    record = _record(win)
    marks = []
    for row in range(len(_checkpoints(win, monkeypatch))):
        _jump(win, qtbot, monkeypatch, row)
        marks.append(tuple(sorted({_MAIN_MARK, _BRANCH_MARK} & _occupied(record))))
        win._undo_action.trigger()
    return marks


def test_req_p6_ui_037_only_the_checkpoints_of_the_branch_on_screen_are_listed(
    win, qtbot, monkeypatch, branch_drawing
):
    """REQ-P6-UI-037: each branch offers its own; the main line's come back."""
    record = branch_drawing
    _mark(record, _MAIN_MARK)
    _convert(win)
    assert len(_checkpoints(win, monkeypatch)) == 1

    _create_branch(win, monkeypatch, "side")
    _switch_to(win, "side")

    assert not _checkpoints_action(
        win
    ).isEnabled(), "the main line's checkpoint is offered on the branch"
    _mark(record, _BRANCH_MARK)
    _convert(win)
    assert _marks_restored(win, qtbot, monkeypatch) == [(_BRANCH_MARK,)]
    _switch_to(win, "mainline")
    assert _marks_restored(win, qtbot, monkeypatch) == [(_MAIN_MARK,)]


def test_req_p6_ui_037_after_a_merge_the_main_lines_checkpoints_are_listed(
    win, qtbot, monkeypatch, branch_drawing
):
    """REQ-P6-UI-037: not those of the branch that was merged."""
    record = branch_drawing
    _mark(record, _MAIN_MARK)
    _convert(win)
    _create_branch(win, monkeypatch, "side")
    _switch_to(win, "side")
    _mark(record, _BRANCH_MARK)
    _convert(win)
    _switch_to(win, "mainline")

    _merge(win, "side")

    assert _marks_restored(win, qtbot, monkeypatch) == [(_MAIN_MARK,)]


def test_req_p6_ui_037_after_a_change_of_tab_the_line_on_screen_keeps_its_list(
    win, qtbot, monkeypatch, branch_drawing
):
    """REQ-P6-UI-037: and a new branch with an old name lists none."""
    record = branch_drawing
    tab = win._tab_widget.currentIndex()
    _mark(record, _MAIN_MARK)
    _convert(win)
    _create_branch(win, monkeypatch, "side")
    _switch_to(win, "side")
    _mark(record, _BRANCH_MARK)
    _convert(win)

    win.new_document(32, 32)
    win._tab_widget.setCurrentIndex(tab)

    assert _marks_restored(win, qtbot, monkeypatch) == [(_BRANCH_MARK,)]
    _create_branch(win, monkeypatch, "side")
    _switch_to(win, "side")
    assert not _checkpoints_action(
        win
    ).isEnabled(), "a new branch with an old name offers a checkpoint"


def _converted_on_a_branch(win: Main_Window, monkeypatch) -> _DocTab:
    """Switch to a branch and convert there: one checkpoint, no edit after it."""
    record = _new(win)
    _create_branch(win, monkeypatch, "side")
    _switch_to(win, "side")
    _mark(record, _BRANCH_MARK)
    _convert(win)
    return record


def _assert_asks_and_cancel_changes_nothing(
    win, boxes, qtbot, monkeypatch, when: str
) -> None:
    record = _record(win)
    listed = _checkpoints(win, monkeypatch)
    saved, history = _saved(record), _history(record)
    boxes.shown.clear()
    boxes.confirm = False

    _jump(win, qtbot, monkeypatch)

    assert len(boxes.shown) == 1, f"the jump did not ask {when}"
    body = boxes.shown[0][1]
    assert _DOCUMENT_WILL_RETURN in body and _STEPS_WILL_GO not in body
    assert _saved(record) == saved
    assert _history(record) == history
    assert _checkpoints(win, monkeypatch) == listed
    boxes.confirm = True


def test_req_p6_ui_037_after_a_branch_switch_every_jump_asks(
    win, boxes, qtbot, monkeypatch
):
    """REQ-P6-UI-037: with no edit made after the checkpoint, and again."""
    record = _converted_on_a_branch(win, monkeypatch)

    _assert_asks_and_cancel_changes_nothing(
        win, boxes, qtbot, monkeypatch, "after the switch"
    )
    index = record.stack.index()
    boxes.shown.clear()
    _jump(win, qtbot, monkeypatch)
    assert len(boxes.shown) == 1 and record.stack.index() == index + 1
    _assert_asks_and_cancel_changes_nothing(
        win, boxes, qtbot, monkeypatch, "for the same jump again"
    )
    _switch_to(win, "mainline")
    _convert(win)
    _assert_asks_and_cancel_changes_nothing(
        win, boxes, qtbot, monkeypatch, "on the main line"
    )


def test_req_p6_ui_037_it_still_asks_after_a_change_of_tab(
    win, boxes, qtbot, monkeypatch
):
    """REQ-P6-UI-037: the switch is remembered while the drawing is open."""
    _converted_on_a_branch(win, monkeypatch)
    tab = win._tab_widget.currentIndex()

    win.new_document(32, 32)
    win._tab_widget.setCurrentIndex(tab)

    _assert_asks_and_cancel_changes_nothing(
        win, boxes, qtbot, monkeypatch, "after a change of tab"
    )


def test_req_p6_ui_037_a_jump_asks_right_after_a_merge(win, boxes, qtbot, monkeypatch):
    """REQ-P6-UI-037: a merge replaces the drawing, so it counts as a switch."""
    record = _new(win)
    _mark(record, _MAIN_MARK)
    _convert(win)
    _create_branch(win, monkeypatch, "side")

    _merge(win, "side")

    _assert_asks_and_cancel_changes_nothing(
        win, boxes, qtbot, monkeypatch, "right after a merge"
    )


def test_req_p6_ui_037_a_drawing_with_no_branch_switch_does_not_ask(
    win, boxes, qtbot, monkeypatch
):
    """REQ-P6-UI-037: a switch in one open drawing does not reach another."""
    _converted_on_a_branch(win, monkeypatch)
    other = _new(win)
    _convert(win)
    index = other.stack.index()
    boxes.shown.clear()

    _jump(win, qtbot, monkeypatch)

    assert boxes.shown == []
    assert other.stack.index() == index + 1


# --------------------------------------------------------------------------- #
# The undo text of a jump                                                      #
# --------------------------------------------------------------------------- #


def _menu_text(action) -> str:
    return action.text().replace("&", "")


def test_req_p6_ui_037_the_edit_menu_names_the_undo_of_a_jump(
    win, qtbot, paint, monkeypatch
):
    """REQ-P6-UI-037: Undo Jump to Checkpoint, then Redo Jump to Checkpoint."""
    _new(win)
    paint(win)
    _convert(win)
    paint(win)
    assert win._undo_action in win._edit_menu.actions()
    assert win._redo_action in win._edit_menu.actions()

    _jump(win, qtbot, monkeypatch)
    after_jump = _menu_text(win._undo_action)
    win._undo_action.trigger()

    assert (after_jump, _menu_text(win._redo_action)) == (
        "Undo Jump to Checkpoint",
        "Redo Jump to Checkpoint",
    )


def test_req_p6_ui_037_the_dialog_the_question_and_the_failure_keep_their_title(
    win, boxes, qtbot, paint, monkeypatch
):
    """REQ-P6-UI-037: all three are still titled Checkpoints."""
    _new(win)
    paint(win)
    _convert(win)
    paint(win)
    dialog_titles: List[str] = []
    _open_dialog(
        win, monkeypatch, lambda dialog: dialog_titles.append(dialog.windowTitle())
    )

    with monkeypatch.context() as failing:
        _fail(failing, "document_of", snapshot_store.SnapshotStoreError("broken"))
        _jump(win, qtbot, monkeypatch)

    assert dialog_titles == [_TITLE]
    assert [title for title, _body in boxes.shown] == [_TITLE, _TITLE]


# --------------------------------------------------------------------------- #
# During an automation run                                                     #
# --------------------------------------------------------------------------- #


@contextlib.contextmanager
def _automation_run(win: Main_Window, qtbot):
    """The window's own controller busy with a job held until the block ends."""
    result = _record(win).document.make_set_metadata_command("note", "automation")
    release = threading.Event()

    def _held_job(_cancel: threading.Event):
        release.wait(30)
        return result

    controller = win._automation_controller
    try:
        with qtbot.waitSignal(controller.busyChanged, check_params_cb=bool):
            controller.submit(_held_job)
        assert controller.is_busy()
        yield
    finally:
        with qtbot.waitSignal(
            controller.busyChanged, check_params_cb=lambda on: not on, timeout=10000
        ):
            release.set()


def test_req_p6_ui_037_a_change_of_tab_does_not_enable_checkpoints_during_a_run(
    win, qtbot, paint
):
    """REQ-P6-UI-037: disabled on another tab and on coming back, until the end."""
    _new(win)
    paint(win)
    _convert(win)
    tab = win._tab_widget.currentIndex()
    _new(win)
    paint(win)
    _convert(win)
    other = win._tab_widget.currentIndex()
    win._tab_widget.setCurrentIndex(tab)
    action = _checkpoints_action(win)
    assert action.isEnabled()

    with _automation_run(win, qtbot):
        assert not action.isEnabled()
        enabled = []
        for index in (other, tab):
            win._tab_widget.setCurrentIndex(index)
            enabled.append(action.isEnabled())
        assert enabled == [False, False], "enabled while a run is live"

    assert action.isEnabled(), "still disabled after the run ended"


def test_req_p6_ui_037_a_conversion_does_not_enable_checkpoints_during_a_run(
    win, qtbot, paint
):
    """REQ-P6-UI-037: a run does not stop Convert; the list stays unavailable."""
    _new(win)
    paint(win)
    _convert(win)
    action = _checkpoints_action(win)
    assert action.isEnabled()

    with _automation_run(win, qtbot):
        _convert(win, ColorMode.RGBA)
        assert not action.isEnabled(), "enabled while a run is live"

    assert action.isEnabled(), "still disabled after the run ended"


# --------------------------------------------------------------------------- #
# No conversion while a timelapse playback holds the document                  #
# --------------------------------------------------------------------------- #

_NONE_AVAILABLE = {"to_indexed": False, "to_rgba": False, "checkpoints": False}


def _commands_enabled(win: Main_Window) -> Dict[str, bool]:
    return {
        "to_indexed": win._to_indexed_action.isEnabled(),
        "to_rgba": win._to_rgba_action.isEnabled(),
        "checkpoints": _checkpoints_action(win).isEnabled(),
    }


def _press(qtbot, button) -> None:
    assert button.isVisible() and button.isEnabled(), button.text()
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)


def _recorded(win: Main_Window, qtbot, steps: Sequence[Callable[[], None]]):
    """Record ``steps`` with the timelapse controls, ready to play slowly."""
    win.show()
    qtbot.waitExposed(win)
    win._timelapse_dock.show()
    win._timelapse_dock.raise_()
    controls = win._timelapse_controls
    _press(qtbot, controls._record_button)
    for step in steps:
        step()
    _press(qtbot, controls._record_button)
    assert controls.frame_count() == len(steps)
    controls._speed_combo.setCurrentIndex(0)  # the slowest offered
    return controls


def _play(qtbot, controls) -> None:
    """Press Play and wait until the first frame is on screen."""
    lock = controls.playbackEditLockChanged
    with qtbot.waitSignal(controls.frameReady, timeout=10000):
        with qtbot.waitSignal(lock, check_params_cb=bool, timeout=2000):
            _press(qtbot, controls._play_button)
    assert controls._play_button.isChecked(), "the playback does not run"


def _finish(qtbot, controls, ending: str) -> None:
    lock = controls.playbackEditLockChanged
    with qtbot.waitSignal(lock, check_params_cb=lambda on: not on, timeout=15000):
        if ending == "stop-button":
            _press(qtbot, controls._stop_button)


def _assert_nothing_can_be_run(win: Main_Window, stage: str) -> None:
    """No command is available, and triggering each one changes nothing."""
    record = _record(win)
    assert _commands_enabled(win) == _NONE_AVAILABLE, f"available while {stage}"
    before = (record.document.mode, _saved(record), _history(record))
    for action in (
        win._to_indexed_action,
        win._to_rgba_action,
        _checkpoints_action(win),
    ):
        action.trigger()  # a disabled action runs nothing
    assert (record.document.mode, _saved(record), _history(record)) == before


@pytest.mark.parametrize("ending", ["stop-button", "runs-to-its-end"])
@pytest.mark.parametrize("mode", ["rgba", "indexed"])
def test_req_p9_ui_016_no_conversion_while_a_timelapse_playback_holds(
    win, boxes, qtbot, paint, monkeypatch, mode, ending
):
    """REQ-P9-UI-016: not while it plays, is paused or goes on; after it, yes."""
    record = _new(win)
    paint(win)
    _convert(win)
    if mode == "rgba":
        win._undo_action.trigger()
    held_mode = record.document.mode
    controls = _recorded(win, qtbot, [lambda: paint(win)] * 4)
    usable = _commands_enabled(win)
    assert usable == {
        "to_indexed": mode == "rgba",
        "to_rgba": mode == "indexed",
        "checkpoints": True,
    }
    before = (_saved(record), _history(record))

    _play(qtbot, controls)
    _assert_nothing_can_be_run(win, "the playback runs")
    _press(qtbot, controls._play_button)  # pause
    assert not controls._play_button.isChecked()
    _assert_nothing_can_be_run(win, "the playback is paused")
    _press(qtbot, controls._play_button)  # resume
    assert controls._play_button.isChecked()
    _assert_nothing_can_be_run(win, "the playback goes on")
    _finish(qtbot, controls, ending)

    assert boxes.shown == []
    assert record.document.mode is held_mode
    assert (_saved(record), _history(record)) == before
    assert _commands_enabled(win) == usable
    assert len(_checkpoints(win, monkeypatch)) == 1
    _convert(win, ColorMode.INDEXED if mode == "rgba" else ColorMode.RGBA)


def test_req_p9_ui_016_no_conversion_while_a_playback_passes_a_conversion(
    win, qtbot, paint, monkeypatch
):
    """REQ-P9-UI-016: the recording holds a conversion; nothing becomes usable."""
    record = _new(win)
    controls = _recorded(
        win,
        qtbot,
        [
            lambda: paint(win),
            lambda: paint(win),
            lambda: _convert(win),
            lambda: paint(win),
        ],
    )
    usable = _commands_enabled(win)
    assert usable == {"to_indexed": False, "to_rgba": True, "checkpoints": True}
    passed: List[ColorMode] = []
    at_frames: List[Dict[str, bool]] = []
    record.stack.indexChanged.connect(
        lambda _index: passed.append(record.document.mode)
    )
    controls.frameReady.connect(lambda _frame: at_frames.append(_commands_enabled(win)))

    _play(qtbot, controls)
    assert set(passed) == {
        ColorMode.RGBA,
        ColorMode.INDEXED,
    }, "the playback did not pass the conversion"
    _finish(qtbot, controls, "runs-to-its-end")

    assert at_frames == [_NONE_AVAILABLE] * 4
    assert _commands_enabled(win) == usable
    assert len(_checkpoints(win, monkeypatch)) == 1


def test_req_p9_ui_016_a_change_of_tab_leaves_the_convert_commands_usable(
    win, qtbot, paint
):
    """REQ-P9-UI-016: the tab shown then, and the first one on going back."""
    record = _new(win)
    paint(win)
    _convert(win)
    tab = win._tab_widget.currentIndex()
    _new(win)
    other = win._tab_widget.currentIndex()
    win._tab_widget.setCurrentIndex(tab)
    controls = _recorded(win, qtbot, [lambda: paint(win)] * 4)
    assert record.document.mode is ColorMode.INDEXED
    _play(qtbot, controls)

    win._tab_widget.setCurrentIndex(other)

    assert not controls._play_button.isChecked(), "the playback still runs"
    assert win._to_indexed_action.isEnabled(), "unavailable on the other tab"
    win._tab_widget.setCurrentIndex(tab)
    assert win._to_rgba_action.isEnabled(), "unavailable back on the first tab"
