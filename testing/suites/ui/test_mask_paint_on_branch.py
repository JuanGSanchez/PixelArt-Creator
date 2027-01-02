"""A mask paint on a branch: what it records, what a merge keeps, where it lands.

Everything is done through the window: File > Open with the chooser answered, the
branching panel's New Branch, Switch and Merge buttons, a click on a layer row,
the "Edit Mask" command, the menu actions and mouse strokes on the canvas. What
is read back is the branch's list of recorded operations and the bytes of every
pixel buffer and mask of every project the run has seen.

The project is 192 by 128 pixels with one frame: a green layer "Other", and a
group "G" holding a red layer "L1". "L1" and "G" each carry a patterned mask.

Nothing here says that a painted mask survives a switch or a merge, nor what the
branch view reports about one.

A move of a selection during which "Edit Mask" is switched is recorded by the
buffer it writes: pixels yes, a mask no.

Covers REQ-P4-LOGIC-016 (painting a group's mask never changes a child's
pixels), REQ-P4-UI-009 and REQ-P4-UI-019 (paint goes to the mask that is the
edit target) and REQ-P10-UI-025 (what a branch records of a pixel edit).

The last part holds the window to the project on screen after a switch, a switch
back and a merge: a clicked, a highlighted or an already masked row, the Layers
rows and the Timeline, and a running colour cycle preview work on that project
(REQ-P4-UI-001, REQ-P4-UI-009 and REQ-P4-UI-019), while the picked colour, its
swatches and its paint index stay as they were.

The tests run in the light and in the dark theme. The window applies the light
theme when it is built, so the theme under test is applied again after it. All
files are written under pytest's ``tmp_path``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import numpy as np
import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QInputDialog,
    QMessageBox,
)

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic.constants import CRDT_TILE_SIZE_PX, CYCLE_DEFAULT_FPS
from pixelart_creator.logic.document import Document, LayerGroup
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.overwrite_confirm_dialog import Overwrite_Confirm_Dialog
from pixelart_creator.ui.rotsprite_dialog import RotSprite_Dialog
from pixelart_creator.ui.theme import DEFAULT_STYLE, apply_theme
from pixelart_creator.ui.tools import RectSelectTool
from pixelart_creator.ui.transform_dialog import Scale_Dialog
from testing.suites.ui._ui_helpers import (
    prepare_for_click,
    real_move_pixel,
    real_press_pixel,
    real_release_pixel,
    viewport_point_for_pixel,
)

_W, _H = 192, 128

_BLACK = (0, 0, 0, 255)
_WHITE = (255, 255, 255, 255)
_BLUE = (40, 90, 220, 255)
_RED = (230, 30, 30, 255)
_GREEN = (30, 190, 60, 255)
_CLEAR = (0, 0, 0, 0)

#: The columns every stroke covers, and the rows of a pixel and of a mask stroke.
_COLUMNS = range(70, 81)
_PIXEL_ROW = 10
_MASK_ROW = 20

#: The three painted masks: whether "Other" lies above "G" (which makes it the
#: layer a branch paints by default), the rows to click in turn, and the layer a
#: stroke without "Edit Mask" would then paint.
_TARGETS: Dict[str, Tuple[bool, Tuple[str, ...], str]] = {
    "layer-mask": (False, ("L1",), "L1"),
    "group-mask-L1-last": (False, ("L1", "G"), "L1"),
    "group-mask-Other-last": (True, ("Other", "G"), "Other"),
}

BufferKey = Tuple[str, int, str, str]


# --------------------------------------------------------------------------- #
# The project and the window                                                  #
# --------------------------------------------------------------------------- #


def _mask(seed: int) -> PixelBuffer:
    """An opaque mask whose pixels differ from their neighbours both ways."""
    mask = PixelBuffer(_W, _H, ColorMode.RGBA)
    ys, xs = np.mgrid[0:_H, 0:_W]
    value = ((seed + xs * 17 + ys * 29) % 256).astype(np.uint8)
    mask.data[..., :3] = value[..., None]
    mask.data[..., 3] = 255
    return mask


def _project(other_on_top: bool) -> Document:
    """ "Other" and the group "G" holding "L1", bottom to top unless swapped."""
    document = Document(_W, _H, palette=Palette([_BLACK, _WHITE, _BLUE]))
    other = document.frames[0].layers[0]
    other.name = "Other"
    other.buffer.fill_rect(0, 0, _W, _H, _GREEN)
    leaf = document.add_layer("L1")
    leaf.buffer.fill_rect(0, 0, _W, _H, _RED)
    leaf.mask = _mask(3)
    document.make_group_command([1], name="G").execute()
    document.frames[0].layers[1].mask = _mask(91)
    if other_on_top:
        document.frames[0].layers.reverse()
    return document


@pytest.fixture
def window(qtbot, theme, english_on_a_spanish_system) -> Main_Window:
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    apply_theme(QApplication.instance(), theme, DEFAULT_STYLE)
    main_window.resize(1280, 860)
    main_window.show()
    qtbot.waitExposed(main_window)
    return main_window


@pytest.fixture
def boxes(monkeypatch) -> List[str]:
    """Every message box asked for, recorded instead of shown."""
    shown: List[str] = []

    def record(*args: Any, **_kwargs: Any) -> Any:
        shown.append(" | ".join(str(part) for part in args[1:3]))
        return QMessageBox.StandardButton.Ok

    for kind in ("warning", "information", "critical", "question"):
        monkeypatch.setattr(QMessageBox, kind, staticmethod(record))
    return shown


def _open(
    window: Main_Window, monkeypatch, tmp_path: Path, other_on_top: bool
) -> Document:
    path = tmp_path / "art.pixproj"
    pio.save_project(_project(other_on_top), path)
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(path), "")),
    )
    window._open_action.trigger()
    document = window.active_document()
    assert document is not None
    names = [node.name for node in document.frames[0].layers]
    assert names == (["G", "Other"] if other_on_top else ["Other", "G"]), names
    return document


# --------------------------------------------------------------------------- #
# Reading the project                                                         #
# --------------------------------------------------------------------------- #


def _nodes(nodes: List[Any]) -> List[Any]:
    found: List[Any] = []
    for node in nodes:
        found.append(node)
        if isinstance(node, LayerGroup):
            found.extend(_nodes(node.children))
    return found


def _node(document: Document, name: str) -> Any:
    (node,) = [n for n in _nodes(document.frames[0].layers) if n.name == name]
    return node


def _buffers(label: str, document: Document) -> Dict[BufferKey, bytes]:
    """Every pixel buffer and every mask of one project, byte for byte."""
    found: Dict[BufferKey, bytes] = {}
    for number, frame in enumerate(document.frames):
        for node in _nodes(frame.layers):
            if not isinstance(node, LayerGroup):
                found[(label, number, node.name, "pixels")] = node.buffer.data.tobytes()
            if node.mask is not None:
                found[(label, number, node.name, "mask")] = node.mask.data.tobytes()
    return found


class _Seen:
    """Every project the window has put in a tab during one test."""

    def __init__(self, window: Main_Window) -> None:
        self._window = window
        self._documents: List[Tuple[str, Document]] = []
        for tab in window._tabs_data:
            if tab.document is not window.active_document():
                self.add("the project of another tab", tab.document)

    def add(self, label: str, document: Document) -> None:
        if all(document is not known for _, known in self._documents):
            self._documents.append((label, document))

    def add_current(self, label: str) -> None:
        self.add(label, self._window.active_document())

    def buffers(self) -> Dict[BufferKey, bytes]:
        found: Dict[BufferKey, bytes] = {}
        current = self._window.active_document()
        for label, document in self._documents:
            name = "the project on screen" if document is current else label
            found.update(_buffers(name, document))
        return found


def _changed(
    before: Dict[BufferKey, bytes], after: Dict[BufferKey, bytes]
) -> List[BufferKey]:
    assert after.keys() == before.keys(), "a buffer was added or removed"
    return sorted(key for key in before if before[key] != after[key])


def _kinds(keys: List[BufferKey]) -> Set[str]:
    return {kind for _, _, _, kind in keys}


def _tiles(buffer: PixelBuffer) -> Dict[Tuple[int, int], bytes]:
    size = CRDT_TILE_SIZE_PX
    return {
        (tx, ty): buffer.data[
            ty * size : (ty + 1) * size, tx * size : (tx + 1) * size
        ].tobytes()
        for ty in range((buffer.height + size - 1) // size)
        for tx in range((buffer.width + size - 1) // size)
    }


# --------------------------------------------------------------------------- #
# What a user does                                                            #
# --------------------------------------------------------------------------- #


def _branch_row(window: Main_Window, name: str) -> None:
    listing = window._branching_panel._list
    for index in range(listing.count()):
        item = listing.item(index)
        if item.text() == name or item.text().startswith(f"{name} "):
            listing.setCurrentItem(item)
            return
    raise AssertionError(f"no branch row {name!r}")


def _new_branch(window: Main_Window, monkeypatch, name: str) -> None:
    monkeypatch.setattr(
        QInputDialog, "getText", staticmethod(lambda *a, **k: (name, True))
    )
    button = window._branching_panel._new_button
    assert button.isEnabled()
    button.click()
    assert name in window._branching_session.branch_names()


def _switch(window: Main_Window, name: str) -> None:
    previous = window.active_document()
    _branch_row(window, name)
    button = window._branching_panel._switch_button
    assert button.isEnabled()
    button.click()
    QApplication.processEvents()
    assert window._branching_session.active_branch() == name
    assert window.active_document() is not previous, "the project was not replaced"


def _merge(window: Main_Window, name: str) -> None:
    previous = window.active_document()
    _branch_row(window, name)
    button = window._branching_panel._merge_button
    assert button.isEnabled()
    button.click()
    QApplication.processEvents()
    assert name not in window._branching_session.branch_names(), "not merged"
    assert window.active_document() is not previous, "the project was not replaced"


def _click_layer_row(window: Main_Window, name: str) -> None:
    """A mouse click on the row of the layer or group called ``name``."""
    panel = window._layer_panel
    tree = panel._tree
    (item,) = [
        item
        for item in panel._iter_items()
        if panel._safe_resolve(panel._item_path(item)).name == name
    ]
    tree.scrollToItem(item)
    rect = tree.visualItemRect(item)
    assert not rect.isEmpty(), f"the row of {name} is not laid out"
    QTest.mouseClick(
        tree.viewport(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        rect.center(),
    )
    QApplication.processEvents()
    assert panel._selected_path() == panel._item_path(item), f"{name} not selected"


def _check_edit_mask(window: Main_Window) -> None:
    action = window._layer_panel._mask_edit_action
    assert action.isEnabled(), '"Edit Mask" is not available'
    assert not action.isChecked(), '"Edit Mask" was already checked'
    action.trigger()
    assert action.isChecked(), '"Edit Mask" did not stay checked'


def _stroke(window: Main_Window, row: int, colour: Tuple[int, int, int, int]) -> None:
    tab = window.active_tab()
    assert tab is not None
    window._set_active_color(colour)
    prepare_for_click(tab.view)
    real_press_pixel(tab.view, _COLUMNS[0], row)
    for x in _COLUMNS[1:]:
        real_move_pixel(tab.view, x, row)
    real_release_pixel(tab.view, _COLUMNS[-1], row)
    QApplication.processEvents()


def _trigger(action: Any) -> None:
    assert action.isEnabled(), f"{action.text()!r} is not available"
    action.trigger()
    QApplication.processEvents()


def _edit(window: Main_Window, edit: str, stroke_row: int, colour) -> None:
    """A stroke, Constrain to NES, or Select All followed by Clear Selection."""
    if edit == "stroke":
        _stroke(window, stroke_row, colour)
    elif edit == "constrain":
        button = window._constraint_panel._nes_button
        assert button.isEnabled()
        button.click()
        QApplication.processEvents()
    else:
        assert edit == "clear"
        _trigger(window._select_all_action)
        _trigger(window._clear_action)


def _ops(window: Main_Window, branch: str) -> Tuple[Any, ...]:
    return tuple(window._branching_session.get_branch(branch).ops)


# --------------------------------------------------------------------------- #
# What a mask paint records                                                   #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("edit", ["stroke", "constrain", "clear"])
@pytest.mark.parametrize("target", list(_TARGETS))
def test_an_edit_of_a_mask_adds_no_record_to_the_branch(
    target: str,
    edit: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """Neither the edit, nor its undo, nor its redo is recorded."""
    other_on_top, rows, _layer = _TARGETS[target]
    _open(window, monkeypatch, tmp_path, other_on_top)
    seen = _Seen(window)
    seen.add_current("the project as opened")
    _new_branch(window, monkeypatch, "b")
    _switch(window, "b")
    seen.add_current("the project of branch b")
    for name in rows:
        _click_layer_row(window, name)
    _check_edit_mask(window)
    stack = window.active_tab().stack
    steps = stack.index()
    assert _ops(window, "b") == ()

    before = seen.buffers()
    _edit(window, edit, _MASK_ROW, _CLEAR)
    edited = seen.buffers()
    after_edit = len(_ops(window, "b"))
    assert stack.index() == steps + 1, "the edit pushed no command"
    assert _kinds(_changed(before, edited)) == {"mask"}, _changed(before, edited)

    _trigger(window._undo_action)
    undone = seen.buffers()
    after_undo = len(_ops(window, "b"))
    assert stack.index() == steps
    assert _changed(before, undone) == [], "undo did not restore the mask"

    _trigger(window._redo_action)
    redone = seen.buffers()
    after_redo = len(_ops(window, "b"))
    assert stack.index() == steps + 1
    assert _changed(edited, redone) == [], "redo did not apply the edit again"

    assert boxes == []
    recorded = [
        (op.frame_index, op.layer_id, op.tile_x, op.tile_y) for op in _ops(window, "b")
    ]
    assert (after_edit, after_undo, after_redo) == (0, 0, 0), (
        "records on the branch after the edit, its undo and its redo; the "
        f"records as (frame, layer, tile x, tile y): {recorded}"
    )


# --------------------------------------------------------------------------- #
# What a merge does with another branch's pixels                              #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("order", ["pixels-merged-first", "mask-merged-first"])
@pytest.mark.parametrize("target", list(_TARGETS))
def test_merging_a_mask_paint_keeps_another_branchs_pixels(
    target: str,
    order: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """One branch paints pixels, the other a mask in the same tile; both merge.

    The pixels are painted on the topmost layer, which is also the layer that
    was active last on the branch that paints the mask. Its row is clicked on
    the main line and no row is clicked on the branch that paints the pixels.
    """
    other_on_top, rows, layer_name = _TARGETS[target]
    _open(window, monkeypatch, tmp_path, other_on_top)
    seen = _Seen(window)
    seen.add_current("the project as opened")
    _click_layer_row(window, layer_name)
    _new_branch(window, monkeypatch, "p")
    _new_branch(window, monkeypatch, "m")

    _switch(window, "p")
    seen.add_current("the project of branch p")
    _stroke(window, _PIXEL_ROW, _BLUE)
    painted = _node(window.active_document(), layer_name).buffer
    assert [painted.get_pixel(x, _PIXEL_ROW) for x in _COLUMNS] == [_BLUE] * len(
        _COLUMNS
    ), "the pixel stroke of branch p is not on the layer on screen"
    assert _ops(window, "p"), "branch p recorded nothing"

    _switch(window, "m")
    seen.add_current("the project of branch m")
    for name in rows:
        _click_layer_row(window, name)
    _check_edit_mask(window)
    before = seen.buffers()
    _stroke(window, _MASK_ROW, _CLEAR)
    mask_changes = _changed(before, seen.buffers())
    assert _kinds(mask_changes) == {"mask"}, mask_changes

    _switch(window, "mainline")
    first, second = ("p", "m") if order == "pixels-merged-first" else ("m", "p")
    _merge(window, first)
    _merge(window, second)
    assert window._branching_session.branch_names() == ("mainline",)
    assert boxes == []

    merged = _node(window.active_document(), layer_name).buffer
    kept = sum(merged.get_pixel(x, _PIXEL_ROW) == _BLUE for x in _COLUMNS)
    assert kept == len(_COLUMNS), (
        f"{kept} of {len(_COLUMNS)} pixels painted on branch p are on "
        f"{layer_name!r} after the merges"
    )


# --------------------------------------------------------------------------- #
# What a pixel edit records                                                   #
# --------------------------------------------------------------------------- #

_Record = Tuple[int, int, int, int, str]


def _records_of_three_steps(
    window: Main_Window, layer_name: str, action
) -> Tuple[List[List[_Record]], List[List[_Record]]]:
    """What ``action``, its undo and its redo record, and what they should.

    Expected after each step: one record for each tile of the layer on screen
    that the step changed, carrying that tile as it now is.
    """
    layer = _node(window.active_document(), layer_name)
    observed: List[List[_Record]] = []
    expected: List[List[_Record]] = []
    for step in (
        action,
        lambda: _trigger(window._undo_action),
        lambda: _trigger(window._redo_action),
    ):
        recorded = len(_ops(window, "b"))
        before = _tiles(layer.buffer)
        step()
        after = _tiles(layer.buffer)
        changed = [tile for tile in after if after[tile] != before[tile]]
        assert changed, "the step changed nothing of the layer on screen"
        expected.append(
            sorted(
                (0, layer.layer_id, tx, ty, "the tile on screen") for tx, ty in changed
            )
        )
        observed.append(
            sorted(
                (
                    op.frame_index,
                    op.layer_id,
                    op.tile_x,
                    op.tile_y,
                    (
                        "the tile on screen"
                        if op.pixels == after[(op.tile_x, op.tile_y)]
                        else "other bytes"
                    ),
                )
                for op in _ops(window, "b")[recorded:]
            )
        )
    return observed, expected


@pytest.mark.parametrize("edit", ["stroke", "constrain", "clear"])
def test_a_pixel_edit_without_edit_mask_is_recorded(
    edit: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """A stroke, Constrain to NES and Clear Selection record the changed tiles."""
    _open(window, monkeypatch, tmp_path, other_on_top=False)
    _click_layer_row(window, "L1")
    _new_branch(window, monkeypatch, "b")
    _switch(window, "b")
    assert not window._layer_panel._mask_edit_action.isChecked()

    observed, expected = _records_of_three_steps(
        window, "L1", lambda: _edit(window, edit, _PIXEL_ROW, _BLUE)
    )

    assert boxes == []
    assert observed == expected


def _flip(window: Main_Window, monkeypatch) -> None:
    _trigger(window._flip_h_action)


def _scale(window: Main_Window, monkeypatch) -> None:
    def accept(dialog: Any) -> Any:
        dialog._width.setValue(2 * _W)
        dialog._height.setValue(2 * _H)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(Scale_Dialog, "exec", accept)
    _trigger(window._scale_action)


def _rotsprite(window: Main_Window, monkeypatch) -> None:
    def accept(dialog: Any) -> Any:
        dialog._angle.setValue(90.0)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(RotSprite_Dialog, "exec", accept)
    _trigger(window._rotsprite_action)


@pytest.mark.parametrize(
    "command", [_flip, _scale, _rotsprite], ids=["flip", "scale", "rotsprite"]
)
@pytest.mark.parametrize("target", ["layer-mask", "group-mask-L1-last"])
def test_a_command_on_the_active_layer_is_recorded_while_edit_mask_is_checked(
    target: str,
    command,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """Flip, Scale and RotSprite of a selection change pixels, and record them."""
    other_on_top, rows, _layer = _TARGETS[target]
    _open(window, monkeypatch, tmp_path, other_on_top)
    for name in rows:
        _click_layer_row(window, name)
    _new_branch(window, monkeypatch, "b")
    _switch(window, "b")
    # A stroke first: a flip of a layer of one colour would change nothing.
    layer = _node(window.active_document(), "L1")
    _stroke(window, _PIXEL_ROW, _BLUE)
    assert layer.buffer.get_pixel(_COLUMNS[0], _PIXEL_ROW) == _BLUE
    _check_edit_mask(window)
    _trigger(window._select_all_action)

    observed, expected = _records_of_three_steps(
        window, "L1", lambda: command(window, monkeypatch)
    )

    assert boxes == []
    assert window._layer_panel._mask_edit_action.isChecked()
    assert observed == expected


# --------------------------------------------------------------------------- #
# A move of a selection while "Edit Mask" is switched                         #
# --------------------------------------------------------------------------- #

#: Two corners of a selected block and how far it is dragged. The block lies in
#: one tile before and after the move.
_BLOCK_CORNERS = ((70, 30), (80, 35))
_BLOCK_GRIP = (75, 32)
_BLOCK_SHIFT = (20, 10)


def _lift_a_block_and_keep_it_floating(
    window: Main_Window, monkeypatch
) -> List[QDialog.DialogCode]:
    """Select a block with the mouse, drag it, and leave it floating.

    The block lands on content, so the window asks before it overwrites. The
    first answer is Cancel, which leaves the block floating; the second, asked
    for when the move is ended, is OK. Returns the answers not yet asked for.
    """
    answers = [QDialog.DialogCode.Rejected, QDialog.DialogCode.Accepted]
    monkeypatch.setattr(Overwrite_Confirm_Dialog, "exec", lambda dialog: answers.pop(0))
    _trigger(window._tool_actions[RectSelectTool.tool_id])
    view = window.active_tab().view
    prepare_for_click(view)
    first, last = _BLOCK_CORNERS
    real_press_pixel(view, *first)
    real_move_pixel(view, *last)
    real_release_pixel(view, *last)
    drop = (_BLOCK_GRIP[0] + _BLOCK_SHIFT[0], _BLOCK_GRIP[1] + _BLOCK_SHIFT[1])
    real_press_pixel(view, *_BLOCK_GRIP)
    real_move_pixel(view, *drop)
    real_release_pixel(view, *drop)
    QApplication.processEvents()
    assert view.floating_controller().is_active(), "the block is not floating"
    assert len(answers) == 1, "the overwrite question was not asked"
    return answers


def _end_the_move(window: Main_Window) -> None:
    """Press Enter on the canvas, which commits a floating block."""
    view = window.active_tab().view
    QTest.keyClick(view, Qt.Key.Key_Return)
    QApplication.processEvents()
    assert not view.floating_controller().is_active(), "the block is still floating"


def test_a_move_begun_on_pixels_is_recorded_after_edit_mask_is_checked(
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-LOGIC-016, REQ-P10-UI-025: the move writes pixels and records them.

    A block of "L1" is lifted, "Edit Mask" is checked while it floats, and the
    move is ended. The pixels of "L1" change, no mask does, and the branch has
    one record, for the changed tile of "L1".
    """
    _open(window, monkeypatch, tmp_path, other_on_top=False)
    seen = _Seen(window)
    seen.add_current("the project as opened")
    _new_branch(window, monkeypatch, "b")
    _switch(window, "b")
    seen.add_current("the project of branch b")
    _click_layer_row(window, "L1")
    stack = window.active_tab().stack
    steps = stack.index()
    before = seen.buffers()

    unasked = _lift_a_block_and_keep_it_floating(window, monkeypatch)
    assert _changed(before, seen.buffers()) == [], "the float wrote a buffer"
    assert _ops(window, "b") == ()
    _check_edit_mask(window)
    assert window.active_tab().view.floating_controller().is_active()
    _end_the_move(window)

    assert unasked == []
    assert boxes == []
    assert stack.index() == steps + 1, "the move pushed no command"
    assert _changed(before, seen.buffers()) == [
        ("the project on screen", 0, "L1", "pixels")
    ]
    layer = _node(window.active_document(), "L1")
    on_screen = _tiles(layer.buffer)
    recorded = [
        (
            op.frame_index,
            op.layer_id,
            op.tile_x,
            op.tile_y,
            op.pixels == on_screen[(op.tile_x, op.tile_y)],
        )
        for op in _ops(window, "b")
    ]
    assert recorded == [
        (0, layer.layer_id, 1, 0, True)
    ], f"records as (frame, layer, tile x, tile y, tile on screen): {recorded}"


def test_a_move_begun_on_a_mask_is_not_recorded_after_edit_mask_is_unchecked(
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-LOGIC-016, REQ-P4-UI-009: the move writes the mask, unrecorded.

    With "Edit Mask" checked a block of the mask of "L1" is lifted, the check
    mark is removed while it floats, and the move is ended. The mask changes, no
    pixel does, and the branch has no record, nor after an undo.
    """
    _open(window, monkeypatch, tmp_path, other_on_top=False)
    seen = _Seen(window)
    seen.add_current("the project as opened")
    _new_branch(window, monkeypatch, "b")
    _switch(window, "b")
    seen.add_current("the project of branch b")
    _click_layer_row(window, "L1")
    _check_edit_mask(window)
    stack = window.active_tab().stack
    steps = stack.index()
    before = seen.buffers()

    unasked = _lift_a_block_and_keep_it_floating(window, monkeypatch)
    assert _changed(before, seen.buffers()) == [], "the float wrote a buffer"
    assert _ops(window, "b") == ()
    action = window._layer_panel._mask_edit_action
    _trigger(action)
    assert not action.isChecked(), '"Edit Mask" stayed checked'
    assert window.active_tab().view.floating_controller().is_active()
    _end_the_move(window)
    after_move = len(_ops(window, "b"))

    assert unasked == []
    assert boxes == []
    assert stack.index() == steps + 1, "the move pushed no command"
    assert _changed(before, seen.buffers()) == [
        ("the project on screen", 0, "L1", "mask")
    ]

    _trigger(window._undo_action)
    after_undo = len(_ops(window, "b"))
    assert stack.index() == steps
    assert _changed(before, seen.buffers()) == [], "undo did not restore the mask"

    recorded = [
        (op.frame_index, op.layer_id, op.tile_x, op.tile_y) for op in _ops(window, "b")
    ]
    assert (after_move, after_undo) == (0, 0), (
        "records on the branch after the move and after its undo; the records as "
        f"(frame, layer, tile x, tile y): {recorded}"
    )


# --------------------------------------------------------------------------- #
# Where the stroke lands after the project was replaced                       #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("moment", ["after-switch", "after-switch-back", "after-merge"])
@pytest.mark.parametrize("rows", [("L1",), ("L1", "G")], ids=["layer-row", "group-row"])
def test_edit_mask_paints_the_mask_of_the_selected_row_on_screen(
    rows: Tuple[str, ...],
    moment: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """The row is selected first; then the branch changes; then paint the mask.

    The mask of that row in the project on screen changes, and no other buffer
    of any project seen so far does.
    """
    _open(window, monkeypatch, tmp_path, other_on_top=False)
    seen = _Seen(window)
    seen.add_current("the project as opened")
    for name in rows:
        _click_layer_row(window, name)
    opened = window.active_document()

    _new_branch(window, monkeypatch, "b")
    if moment == "after-merge":
        _merge(window, "b")
        seen.add_current("the merged project")
    else:
        _switch(window, "b")
        seen.add_current("the project of branch b")
        if moment == "after-switch-back":
            _switch(window, "mainline")
            seen.add_current("the main line's project")
    assert window.active_document() is not opened

    _check_edit_mask(window)
    before = seen.buffers()
    _stroke(window, _MASK_ROW, _CLEAR)
    changed = _changed(before, seen.buffers())

    assert boxes == []
    assert changed == [("the project on screen", 0, rows[-1], "mask")]


# --------------------------------------------------------------------------- #
# The window after the project was replaced                                   #
# --------------------------------------------------------------------------- #

_MOMENTS = ["after-switch", "after-switch-back", "after-merge"]
_ON_SCREEN = "the project on screen"
#: The palette of the indexed project; the third entry is the one used.
_INDEXED_COLOURS = [_BLACK, _WHITE, _BLUE, _RED]
_PICKED = 2
#: A document pixel no stroke of this module touches.
_PROBE = (90, 40)


def _start(window: Main_Window, monkeypatch, tmp_path: Path) -> _Seen:
    """Open the RGBA project and start watching it."""
    _open(window, monkeypatch, tmp_path, other_on_top=False)
    seen = _Seen(window)
    seen.add_current("the project as opened")
    return seen


def _open_indexed(window: Main_Window, monkeypatch, tmp_path: Path, fill: int) -> None:
    document = Document(
        _W, _H, mode=ColorMode.INDEXED, palette=Palette(list(_INDEXED_COLOURS))
    )
    document.frames[0].layers[0].buffer.data[:] = fill
    path = tmp_path / "indexed.pixproj"
    pio.save_project(document, path)
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(path), "")),
    )
    window._open_action.trigger()
    assert window.active_document().mode is ColorMode.INDEXED


def _before_leaving(window: Main_Window, monkeypatch, moment: str, seen: _Seen) -> None:
    """Make branch "b"; go to it first when the moment is a switch back."""
    _new_branch(window, monkeypatch, "b")
    if moment == "after-switch-back":
        _switch(window, "b")
        seen.add_current("the project of branch b")


def _leave(window: Main_Window, moment: str, seen: _Seen) -> None:
    """The branch change under test: a switch, a switch back or a merge."""
    if moment == "after-switch":
        _switch(window, "b")
        seen.add_current("the project of branch b")
    elif moment == "after-switch-back":
        _switch(window, "mainline")
        seen.add_current("the main line's project")
    else:
        assert moment == "after-merge"
        _merge(window, "b")
        seen.add_current("the merged project")


def _row_name(window: Main_Window, item: Any) -> str:
    """The name a row of the Layers panel shows."""
    return window._layer_panel._tree.itemWidget(item, 0)._name.text()


def _rows_shown(window: Main_Window) -> List[str]:
    return [_row_name(window, item) for item in window._layer_panel._iter_items()]


def _rows_of(nodes: List[Any]) -> List[str]:
    """The names in the order the panel lists a frame: topmost first."""
    names: List[str] = []
    for node in reversed(nodes):
        names.append(node.name)
        if isinstance(node, LayerGroup):
            names.extend(_rows_of(node.children))
    return names


def _trees(seen: _Seen) -> Dict[str, List[str]]:
    """The names of every node of every project, by project."""
    current = seen._window.active_document()
    return {
        (_ON_SCREEN if document is current else label): [
            node.name for frame in document.frames for node in _nodes(frame.layers)
        ]
        for label, document in seen._documents
    }


def _gained(
    before: Dict[str, List[str]], after: Dict[str, List[str]]
) -> Dict[str, List[str]]:
    """Per project whose tree differs, the names it has and did not have."""
    gained: Dict[str, List[str]] = {}
    for label, names in after.items():
        if names == before[label]:
            continue
        extra = list(names)
        for name in before[label]:
            if name in extra:
                extra.remove(name)
        gained[label] = extra
    return gained


@pytest.mark.parametrize("moment", _MOMENTS)
def test_a_row_clicked_after_the_branch_change_is_painted_on_screen(
    moment: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-UI-001, -009, -019: the clicked row is painted on screen.

    First the row of the layer "L1", then the row of the group "G", each after a
    click on another row. A pixel stroke changes the pixels of the last clicked
    layer and a mask stroke the mask of the clicked row, in the project on
    screen and in no other.
    """
    seen = _start(window, monkeypatch, tmp_path)
    _before_leaving(window, monkeypatch, moment, seen)
    _leave(window, moment, seen)

    painted: Dict[str, List[BufferKey]] = {}
    for target, painted_layer in (("L1", "L1"), ("G", "Other")):
        _click_layer_row(window, "Other")
        _click_layer_row(window, target)
        before = seen.buffers()
        _stroke(window, _PIXEL_ROW, _BLUE)
        painted[f"row {target}, pixel stroke"] = _changed(before, seen.buffers())
        _check_edit_mask(window)
        before = seen.buffers()
        _stroke(window, _MASK_ROW, _CLEAR)
        painted[f"row {target}, mask stroke"] = _changed(before, seen.buffers())

    assert boxes == []
    assert painted == {
        "row L1, pixel stroke": [(_ON_SCREEN, 0, "L1", "pixels")],
        "row L1, mask stroke": [(_ON_SCREEN, 0, "L1", "mask")],
        "row G, pixel stroke": [(_ON_SCREEN, 0, "Other", "pixels")],
        "row G, mask stroke": [(_ON_SCREEN, 0, "G", "mask")],
    }


@pytest.mark.parametrize("moment", _MOMENTS)
@pytest.mark.parametrize("rows", [("L1",), ("L1", "G")], ids=["layer-row", "group-row"])
def test_edit_mask_checked_before_the_branch_change_agrees_with_the_paint(
    rows: Tuple[str, ...],
    moment: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-UI-009, -019: a checked "Edit Mask" means the mask is painted.

    "Edit Mask" is checked before the branch change and nothing is touched after
    it. With the check mark on, the stroke changes the mask of the selected row
    in the project on screen; with it off, the pixels of "L1" there.
    """
    seen = _start(window, monkeypatch, tmp_path)
    _before_leaving(window, monkeypatch, moment, seen)
    for name in rows:
        _click_layer_row(window, name)
    _check_edit_mask(window)
    _leave(window, moment, seen)

    checked = window._layer_panel._mask_edit_action.isChecked()
    before = seen.buffers()
    _stroke(window, _MASK_ROW, _CLEAR if checked else _BLUE)
    changed = _changed(before, seen.buffers())

    assert boxes == []
    expected = (rows[-1], "mask") if checked else ("L1", "pixels")
    assert changed == [(_ON_SCREEN, 0) + expected], f'"Edit Mask" checked: {checked}'


@pytest.mark.parametrize("moment", _MOMENTS)
def test_the_stroke_changes_the_highlighted_layer_after_a_branch_change(
    moment: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-UI-001: the highlighted layer is the one painted.

    No layer row is clicked after File > Open. The highlighted row is "Other",
    which is not the topmost layer.
    """
    seen = _start(window, monkeypatch, tmp_path)
    _before_leaving(window, monkeypatch, moment, seen)
    _leave(window, moment, seen)
    highlighted = _row_name(window, window._layer_panel._tree.currentItem())
    assert highlighted == "Other", "the set-up needs a row that is not on top"

    before = seen.buffers()
    _stroke(window, _PIXEL_ROW, _BLUE)
    changed = _changed(before, seen.buffers())

    assert boxes == []
    assert changed == [(_ON_SCREEN, 0, highlighted, "pixels")]


@pytest.mark.parametrize("moment", _MOMENTS)
def test_the_layer_rows_and_the_timeline_show_the_project_on_screen(
    moment: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-UI-001: the panels list and change the project on screen.

    A frame is added before the branch change, which drops it: the project on
    screen then has one frame. "Add Layer" adds to that project, and its undo
    removes the layer there.
    """
    seen = _start(window, monkeypatch, tmp_path)
    _before_leaving(window, monkeypatch, moment, seen)
    _trigger(window._timeline_panel._add_action)
    _leave(window, moment, seen)

    document = window.active_document()
    assert len(document.frames) == 1, "the branch change kept the added frame"
    strip = window._timeline_panel._strip
    observed: Dict[str, Any] = {
        "layer rows": _rows_shown(window),
        "frames in the timeline": strip.count(),
        "highlighted frame": strip.currentRow(),
    }
    before = _trees(seen)
    _trigger(window._layer_panel._add_action)
    observed["Add Layer adds"] = _gained(before, _trees(seen))
    _trigger(window._undo_action)
    observed["left after its undo"] = _gained(before, _trees(seen))

    assert boxes == []
    assert observed == {
        "layer rows": _rows_of(document.frames[0].layers),
        "frames in the timeline": 1,
        "highlighted frame": 0,
        "Add Layer adds": {_ON_SCREEN: ["Layer"]},
        "left after its undo": {},
    }


# --------------------------------------------------------------------------- #
# What the user holds in the hand stays                                       #
# --------------------------------------------------------------------------- #


def _click_entry(listing: Any, row: int) -> None:
    """A mouse click on entry ``row`` of a swatch list."""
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
    QApplication.processEvents()
    assert item.isSelected(), "the swatch was not picked"


def _in_hand(window: Main_Window, indexed: bool) -> Dict[str, Any]:
    """The picked colour and every place that shows it."""
    view = window.active_tab().view
    swatches = window._palette_panel._list
    entries = window._palette_editor._list
    ramps = window._ramp_picker
    held: Dict[str, Any] = {
        "paint colour": view.active_color(),
        "swatch": [item.text() for item in swatches.selectedItems()],
        "palette list entry": (
            entries.currentRow(),
            [item.text() for item in entries.selectedItems()],
        ),
        "shade ramps": [
            swatch.color()
            for row in (ramps._shade, ramps._tint, ramps._tone)
            for swatch in row
        ],
    }
    if indexed:
        held["paint index"] = view.active_index()
    return held


def _leaf_pixels(document: Document) -> Dict[Tuple[int, str], np.ndarray]:
    return {
        (number, node.name): node.buffer.data.copy()
        for number, frame in enumerate(document.frames)
        for node in _nodes(frame.layers)
        if not isinstance(node, LayerGroup)
    }


def _stroke_with_the_colour_in_hand(window: Main_Window) -> List[Any]:
    """A pixel stroke without picking a colour; the values it wrote on screen."""
    document = window.active_document()
    before = _leaf_pixels(document)
    view = window.active_tab().view
    prepare_for_click(view)
    real_press_pixel(view, _COLUMNS[0], _PIXEL_ROW)
    for x in _COLUMNS[1:]:
        real_move_pixel(view, x, _PIXEL_ROW)
    real_release_pixel(view, _COLUMNS[-1], _PIXEL_ROW)
    QApplication.processEvents()
    written: Set[Any] = set()
    for key, data in _leaf_pixels(document).items():
        differs = data != before[key]
        if data.ndim == 3:
            written.update(map(tuple, data[differs.any(axis=2)].tolist()))
        else:
            written.update(data[differs].tolist())
    return sorted(written)


@pytest.mark.parametrize("moment", _MOMENTS)
@pytest.mark.parametrize("mode", ["rgba", "indexed"])
def test_a_branch_change_keeps_the_picked_colour(
    mode: str,
    moment: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-UI-001: the colour a stroke paints is the one the user picked.

    The third swatch is picked in the palette and in the palette editor. After
    the branch change the paint colour, the swatch, the editor's entry, the
    Shade Ramps and, in an indexed project, the paint index are as before, and a
    stroke writes that colour.
    """
    indexed = mode == "indexed"
    if indexed:
        _open_indexed(window, monkeypatch, tmp_path, fill=0)
    else:
        _open(window, monkeypatch, tmp_path, other_on_top=False)
    seen = _Seen(window)
    seen.add_current("the project as opened")
    _before_leaving(window, monkeypatch, moment, seen)
    window._palette_dock.raise_()
    _click_entry(window._palette_panel._list, _PICKED)
    window._editor_dock.raise_()
    _click_entry(window._palette_editor._list, _PICKED)
    before = _in_hand(window, indexed)
    assert before["paint colour"] == _BLUE
    assert len(before["swatch"]) == 1
    assert before["palette list entry"][0] == _PICKED

    _leave(window, moment, seen)
    after = _in_hand(window, indexed)
    written = _stroke_with_the_colour_in_hand(window)

    assert boxes == []
    assert (after, written) == (before, [_PICKED if indexed else _BLUE])


# --------------------------------------------------------------------------- #
# A group made in the session                                                 #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("moment", _MOMENTS)
def test_edit_mask_on_a_group_made_in_the_session_paints_only_the_screen(
    moment: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-UI-019: a stroke goes to no project that is not on screen.

    "Other" is grouped, the group gets a mask and its row stays selected. The
    branch change drops the group. "Edit Mask" is then asked for: the stroke
    changes one buffer on screen, a mask exactly when the check mark is on.
    """
    seen = _start(window, monkeypatch, tmp_path)
    _before_leaving(window, monkeypatch, moment, seen)
    panel = window._layer_panel
    _click_layer_row(window, "Other")
    _trigger(panel._group_action)
    _click_layer_row(window, "Group")
    _trigger(panel._mask_action)
    _click_layer_row(window, "Group")
    assert panel._mask_edit_action.isEnabled(), "the group has no mask to edit"
    _leave(window, moment, seen)

    action = panel._mask_edit_action
    if action.isEnabled():
        action.trigger()
    checked = action.isChecked()
    before = seen.buffers()
    _stroke(window, _MASK_ROW, _CLEAR if checked else _BLUE)
    changed = _changed(before, seen.buffers())

    assert boxes == []
    observed = (len(changed), {key[0] for key in changed}, _kinds(changed))
    expected = (1, {_ON_SCREEN}, {"mask" if checked else "pixels"})
    assert observed == expected, f'"Edit Mask" checked: {checked}; changed: {changed}'


# --------------------------------------------------------------------------- #
# A running colour cycle preview                                              #
# --------------------------------------------------------------------------- #


def _canvas_colour(window: Main_Window) -> Tuple[int, int, int, int]:
    """What the canvas shows at a pixel no stroke touches."""
    view = window.active_tab().view
    prepare_for_click(view)
    QApplication.processEvents()
    image = view.viewport().grab().toImage()
    point = viewport_point_for_pixel(view, *_PROBE)
    ratio = image.devicePixelRatio()
    colour = image.pixelColor(int(point.x() * ratio), int(point.y() * ratio))
    return (colour.red(), colour.green(), colour.blue(), colour.alpha())


@pytest.mark.parametrize("moment", _MOMENTS)
def test_a_branch_change_stops_a_running_cycle_preview(
    moment: str,
    qtbot,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-UI-001: the canvas shows the project on screen, in its colours.

    The palette is reordered and the cycle preview started before the branch
    change, which drops the reordering. Afterwards the preview is stopped, its
    button is up, and the canvas shows the colours of the project on screen.
    """
    _open_indexed(window, monkeypatch, tmp_path, fill=_PICKED)
    seen = _Seen(window)
    seen.add_current("the project as opened")
    _before_leaving(window, monkeypatch, moment, seen)
    window._editor_dock.raise_()
    _click_entry(window._palette_editor._list, _PICKED)
    window._palette_editor._up_button.click()
    QApplication.processEvents()
    panel = window._cycling_panel
    window._cycling_dock.raise_()
    panel._end_spin.setValue(len(_INDEXED_COLOURS) - 1)
    still = _canvas_colour(window)
    with qtbot.waitSignal(panel.previewColors, timeout=5000):
        panel._play_button.click()
    assert panel._play_button.isChecked()
    assert _canvas_colour(window) != still, "the preview does not show on the canvas"

    _leave(window, moment, seen)
    frames: List[Any] = []
    panel.previewColors.connect(frames.append)
    qtbot.wait(4 * 1000 // CYCLE_DEFAULT_FPS)
    own = window.active_document().palette.colors()[_PICKED]
    assert own == _BLUE, "the branch change kept the reordered palette"

    assert boxes == []
    observed = {
        "Play button down": panel._play_button.isChecked(),
        "preview still sends frames": bool(frames),
        "canvas colour": _canvas_colour(window),
    }
    assert observed == {
        "Play button down": False,
        "preview still sends frames": False,
        "canvas colour": own,
    }


# --------------------------------------------------------------------------- #
# The canvas colours while a group is highlighted                             #
# --------------------------------------------------------------------------- #


def test_a_branch_change_with_a_group_highlighted_shows_the_colours_on_screen(
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P4-UI-001: the canvas shows the project on screen, in its colours.

    The opened file is an indexed project whose only layer is in a group. Branch
    "b" is made, the main line's palette is reordered and the group's row is
    clicked. After the switch to "b" the group's row stays highlighted, and the
    canvas has to show the colours of the palette on screen and not the
    reordered ones.
    """
    document = Document(
        _W, _H, mode=ColorMode.INDEXED, palette=Palette(list(_INDEXED_COLOURS))
    )
    document.frames[0].layers[0].buffer.data[:] = _PICKED
    document.make_group_command([0], name="Group").execute()
    path = tmp_path / "grouped.pixproj"
    pio.save_project(document, path)
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(path), "")),
    )
    window._open_action.trigger()
    panel = window._layer_panel
    _new_branch(window, monkeypatch, "b")
    window._editor_dock.raise_()
    _click_entry(window._palette_editor._list, _PICKED)
    window._palette_editor._up_button.click()
    QApplication.processEvents()
    _click_layer_row(window, "Group")
    reordered = window.active_document().palette.colors()[_PICKED]
    assert reordered != _INDEXED_COLOURS[_PICKED], "the reordering changed nothing"
    assert _canvas_colour(window) == reordered, "the main line shows another colour"

    _switch(window, "b")

    assert boxes == []
    assert _row_name(window, panel._tree.currentItem()) == "Group"
    palette = window.active_document().palette.colors()
    assert palette == _INDEXED_COLOURS, "the palette on screen is not the earlier one"
    assert _canvas_colour(window) == palette[_PICKED]
