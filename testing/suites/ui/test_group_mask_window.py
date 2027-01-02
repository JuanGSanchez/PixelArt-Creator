"""A group's mask through the window: whole-document operations and painting.

Six things are examined, all through the window's own menus, panel and canvas:

* Canvas Size, Scale, Rotate 90°, and the two Flips treat the mask of a group,
  nested groups included, exactly as they treat the mask of a layer: undo and
  redo restore it, the saved file opens, and the cost confirmation, the progress
  count and cancellation take it into account;
* a group's mask is added, removed and painted from the group's row, a locked
  group refuses both, and painting it leaves every layer as it was;
* while the selection, the project tab, the frame or the undo stack changes, a
  stroke goes where the "Edit Mask" check mark says and changes that one buffer;
* the canvas shows the same picture as a composite made afresh during a stroke
  that returns over its own path, inside a group or inside a group inside a
  group, during a second click, in another colour, on a pixel inside one, during
  an eraser stroke that returns inside a group, and after changes received over
  real-time collaboration to a layer inside one;
* with two groups, a stroke does not blend again the group it leaves unchanged,
  and the canvas stays right where keeping a group's stored picture could show
  an old one: strokes and a change in the other group, changes received for a
  frame not on screen, another row or frame chosen during a stroke, and a smart
  layer in the other group;
* with two groups, a change received over real-time collaboration does not blend
  again a group it leaves unchanged, and the canvas stays right after received
  pixels that come with a hidden or faded layer, and at the next press after an
  update that is refused with part of it already written. An update for a
  frame not on screen frees none of that frame's stored pictures.

The oracle for a transformed group mask is a layer's mask carrying the same
pattern in the same document: whatever the operation does to the one it must do
to the other. The file choosers are not used and every size dialog is answered
by a stand-in, so nothing can block the run. All files are written under
pytest's ``tmp_path``.

The tests run in the light and in the dark theme. The window applies the light
theme when it is built, so the theme under test is applied again after it. One
test builds no window: it gives the Canvas Size command an offset, which the
window never passes.
"""

from __future__ import annotations

import copy
import itertools
import weakref
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import pytest
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QGuiApplication, QUndoStack
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic import blend, sync_protocol, transform
from pixelart_creator.logic.blend import composite_stack
from pixelart_creator.logic.convergence import (
    make_layer_attr_op,
    make_raster_op,
)
from pixelart_creator.logic.document import Document, Layer, LayerGroup
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.realtime_apply import encode_update
from pixelart_creator.ui import document_transform_runner
from pixelart_creator.ui.canvas_size_dialog import Canvas_Size_Dialog
from pixelart_creator.ui.commands import CanvasResizeCommand
from pixelart_creator.ui.document_transform_dialogs import (
    Document_Transform_Confirm_Dialog,
    Document_Transform_Progress_Dialog,
)
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.pixel_chrome import active_mode
from pixelart_creator.ui.theme import DEFAULT_STYLE, apply_theme
from pixelart_creator.ui.transform_dialog import Scale_Dialog
from testing.suites.ui._ui_helpers import (
    drag_path,
    move,
    prepare_for_click,
    press,
    real_move_pixel,
    real_press_pixel,
    real_release_pixel,
    release,
    viewport_point_for_pixel,
)

_LOCKED = "Layer is locked."

_BLACK = (0, 0, 0, 255)
_WHITE = (255, 255, 255, 255)
_BLUE = (40, 90, 220, 255)
_RED = (230, 30, 30, 255)
_CLEAR = (0, 0, 0, 0)

_W, _H = 8, 6

# At 100 % this document is narrower than a scrollbar and the view keeps showing
# and hiding its scrollbars, so that processing events need not return. Zoomed in
# it is wider than a scrollbar and the view settles.
_ZOOM = 8.0


@pytest.fixture
def window(qtbot, theme, english_on_a_spanish_system) -> Main_Window:
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    apply_theme(QApplication.instance(), theme, DEFAULT_STYLE)
    main_window.resize(1280, 860)
    main_window.show()
    qtbot.waitExposed(main_window)
    return main_window


# --------------------------------------------------------------------------- #
# Documents                                                                   #
# --------------------------------------------------------------------------- #


def _pattern(width: int, height: int, seed: int) -> PixelBuffer:
    """A mask whose every pixel differs from its neighbours in both directions."""
    mask = PixelBuffer(width, height, ColorMode.RGBA)
    ys, xs = np.mgrid[0:height, 0:width]
    value = ((seed + xs * 17 + ys * 29) % 256).astype(np.uint8)
    mask.data[...] = value[..., None]
    return mask


def _document(
    width: int = _W,
    height: int = _H,
    groups: Tuple[str, ...] = ("G",),
    frames: int = 1,
    masked: bool = True,
) -> Document:
    """ "Background", and "L1" inside the named groups, outermost group first.

    With ``masked``, every group and "L1" carry the same patterned mask in a
    frame, and every frame has its own pattern.
    """
    document = Document(width, height, palette=Palette([_BLACK, _WHITE, _BLUE]))
    first = document.frames[0].layers[0]
    first.name = "Background"
    first.buffer.fill_rect(0, 0, width, height, _BLUE)
    for _ in range(frames - 1):
        document.make_duplicate_frame_command(0).execute()
    for number, frame in enumerate(document.frames):
        spare = Document(width, height, palette=Palette([_BLACK])).frames[0].layers[0]
        spare.name = "L1"
        spare.buffer.fill_rect(0, 0, width, height, _RED)
        node: Any = spare
        if masked:
            spare.mask = _pattern(width, height, 40 * number + 3)
        for name in reversed(groups):
            node = LayerGroup(name, [node])
            if masked:
                node.mask = _pattern(width, height, 40 * number + 3)
        frame.layers[:] = [frame.layers[0], node]
    return document


def _nodes(nodes: List[Any]) -> List[Any]:
    found: List[Any] = []
    for node in nodes:
        found.append(node)
        if isinstance(node, LayerGroup):
            found.extend(_nodes(node.children))
    return found


def _by_name(document: Document, frame: int = 0) -> Dict[str, Any]:
    return {node.name: node for node in _nodes(document.frames[frame].layers)}


def _mask_values(mask: PixelBuffer) -> Tuple[int, int, bytes]:
    return mask.width, mask.height, mask.data.tobytes()


def _group_masks(document: Document) -> List[Tuple[int, int, bytes]]:
    return [
        _mask_values(node.mask)
        for frame in document.frames
        for node in _nodes(frame.layers)
        if isinstance(node, LayerGroup) and node.mask is not None
    ]


def _layer_content(document: Document) -> List[Tuple[Any, ...]]:
    """Every layer's pixels, and its mask where it has one, frame by frame."""
    return [
        (
            number,
            node.name,
            (node.buffer.width, node.buffer.height, node.buffer.data.tobytes()),
            None if node.mask is None else _mask_values(node.mask),
        )
        for number, frame in enumerate(document.frames)
        for node in _nodes(frame.layers)
        if not isinstance(node, LayerGroup)
    ]


def _pictures(document: Document) -> List[Tuple[int, int, bytes]]:
    """Every frame as composited for display, with its size."""
    return [
        _mask_values(composite_stack(frame.layers, document.width, document.height))
        for frame in document.frames
    ]


def _assert_groups_follow_the_layer(
    document: Document, groups: Tuple[str, ...], size: Tuple[int, int]
) -> None:
    for index in range(len(document.frames)):
        nodes = _by_name(document, index)
        expected = _mask_values(nodes["L1"].mask)
        assert expected[:2] == size, "the layer's own mask was not transformed"
        for name in groups:
            assert nodes[name].mask is not None, f"{name} lost its mask"
            got = _mask_values(nodes[name].mask)
            assert got[:2] == size, f"frame {index}: {name} mask is {got[:2]}"
            assert got == expected, f"frame {index}: {name} differs from L1's mask"


def _open(window: Main_Window, path: Path, document: Document) -> Document:
    pio.save_project(document, path)
    opened = window.open_document(str(path))
    assert window.active_document() is opened
    return opened


def _stack(window: Main_Window):
    tab = window.active_tab()
    assert tab is not None
    return tab.stack


def _assert_saves_and_opens(window: Main_Window, path: Path) -> None:
    """The file the window writes opens, group masks exactly as in memory."""
    document = window.active_document()
    assert document is not None
    window.save_document(str(path))
    reopened = pio.load_project(path)
    assert _group_masks(reopened) == _group_masks(document)


# --------------------------------------------------------------------------- #
# Answering the size dialogs                                                  #
# --------------------------------------------------------------------------- #


def _answer_size(monkeypatch, dialog_class: type, width: int, height: int) -> None:
    def accept(self: Any) -> Any:
        self._width.setValue(width)
        self._height.setValue(height)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(dialog_class, "exec", accept)


# --------------------------------------------------------------------------- #
# Canvas Size                                                                 #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "start, target, groups, frames",
    [
        ((8, 8), (4, 4), ("G",), 1),
        ((_W, _H), (4, 3), ("G1", "G2"), 1),
        ((_W, _H), (4, 3), ("G",), 2),
    ],
    ids=["one-group", "nested-groups", "two-frames"],
)
def test_canvas_size_resizes_group_masks_in_one_undoable_step(
    start: Tuple[int, int],
    target: Tuple[int, int],
    groups: Tuple[str, ...],
    frames: int,
    qtbot,
    window: Main_Window,
    monkeypatch,
    tmp_path: Path,
):
    """Resized like the layer's mask; undo and redo restore it exactly.

    After each undo, the one that follows a redo included, the layers' pixels
    and masks, the group masks and every composited frame are what they were
    before the resize. The project saves, and the saved file opens, after each
    undo and after the redo.
    """
    document = _document(start[0], start[1], groups, frames)
    for number in range(frames):
        # A pixel of its own in the corner every one of these resizes cuts off.
        _by_name(document, number)["L1"].buffer.set_pixel(
            start[0] - 1, start[1] - 1, (number + 1, 200, 0, 255)
        )
    opened = _open(window, tmp_path / "art.pixproj", document)
    before = _group_masks(opened)
    assert len(before) == frames * len(groups), "a frame's group mask is missing"
    layers = _layer_content(opened)
    pictures = _pictures(opened)
    stack = _stack(window)
    _answer_size(monkeypatch, Canvas_Size_Dialog, *target)

    window._canvas_size_action.trigger()

    assert (opened.width, opened.height) == target
    assert stack.count() == 1, "the resize is not one undo step"
    _assert_groups_follow_the_layer(opened, groups, target)
    resized = _group_masks(opened)
    resized_layers = _layer_content(opened)
    resized_pictures = _pictures(opened)

    def assert_as_before_the_resize() -> None:
        assert (opened.width, opened.height) == start
        assert _group_masks(opened) == before
        assert _layer_content(opened) == layers, "layer pixels or masks differ"
        assert _pictures(opened) == pictures, "a composited frame differs"

    stack.undo()
    assert_as_before_the_resize()
    _assert_saves_and_opens(window, tmp_path / "undone.pixproj")
    stack.redo()
    assert (opened.width, opened.height) == target
    assert _group_masks(opened) == resized
    assert _layer_content(opened) == resized_layers
    assert _pictures(opened) == resized_pictures
    _assert_saves_and_opens(window, tmp_path / "after.pixproj")
    stack.undo()
    assert_as_before_the_resize()
    _assert_saves_and_opens(window, tmp_path / "undone-again.pixproj")


def test_an_undone_offset_resize_composites_as_before_it(qapp):
    """A group's flatten made at the larger size is not shown after the undo.

    The window anchors the old picture at the top-left, where both sizes show
    the same pixels, so the command itself is given an offset here.
    """
    document = _document()
    before = _pictures(document)
    stack = QUndoStack()
    stack.push(
        CanvasResizeCommand(document, 12, 10, lambda: None, offset_x=2, offset_y=2)
    )
    larger = composite_stack(document.frames[0].layers, 12, 10, region=(0, 0, _W, _H))
    assert [_mask_values(larger)] != before, "the offset shows nothing different"

    stack.undo()

    assert (document.width, document.height) == (_W, _H)
    assert _pictures(document) == before, "a composited frame differs"


# --------------------------------------------------------------------------- #
# Scale, Rotate and Flip from the menus                                       #
# --------------------------------------------------------------------------- #


def _scale(buffer: PixelBuffer) -> PixelBuffer:
    return transform.scale_nearest(buffer, 16, 12)


@pytest.mark.parametrize(
    "action, expected, size, groups",
    [
        ("_scale_action", _scale, (16, 12), ("G1", "G2")),
        ("_rotate_cw_action", transform.rotate_90_cw, (_H, _W), ("G",)),
        ("_flip_h_action", transform.flip_horizontal, (_W, _H), ("G",)),
        ("_flip_v_action", transform.flip_vertical, (_W, _H), ("G",)),
    ],
    ids=["scale-nested-groups", "rotate-90", "flip-horizontal", "flip-vertical"],
)
def test_the_image_menu_transforms_group_masks(
    action: str,
    expected: Callable[[PixelBuffer], PixelBuffer],
    size: Tuple[int, int],
    groups: Tuple[str, ...],
    qtbot,
    window: Main_Window,
    monkeypatch,
    tmp_path: Path,
):
    """One command; every group mask transformed; composite, undo and save."""
    opened = _open(window, tmp_path / "art.pixproj", _document(groups=groups))
    original = _by_name(opened)[groups[0]].mask.copy()
    before = _group_masks(opened)
    stack = _stack(window)
    _answer_size(monkeypatch, Scale_Dialog, 16, 12)

    getattr(window, action).trigger()

    assert (opened.width, opened.height) == size
    assert stack.count() == 1
    nodes = _by_name(opened)
    for name in groups:
        assert _mask_values(nodes[name].mask) == _mask_values(expected(original)), (
            f"the mask of {name} is {nodes[name].mask.width}x"
            f"{nodes[name].mask.height} and not the transformed one"
        )
    _assert_groups_follow_the_layer(opened, groups, size)
    composite_stack(opened.frames[0].layers, opened.width, opened.height)
    stack.undo()
    assert _group_masks(opened) == before
    stack.redo()
    _assert_saves_and_opens(window, tmp_path / "after.pixproj")


def test_the_cost_confirmation_counts_the_group_mask(
    qtbot, window: Main_Window, monkeypatch, tmp_path: Path
):
    """Two layer buffers and one group mask, at the new and at the old size."""
    document = _document(masked=False)
    _by_name(document)["G"].mask = _pattern(_W, _H, 3)
    opened = _open(window, tmp_path / "art.pixproj", document)
    _answer_size(monkeypatch, Scale_Dialog, 16, 12)
    monkeypatch.setattr(
        document_transform_runner, "DOCUMENT_TRANSFORM_CONFIRM_BYTES", 0
    )
    asked: List[str] = []

    def decline(self: Document_Transform_Confirm_Dialog) -> Any:
        asked.append(self._message.text())
        return QDialog.DialogCode.Rejected

    monkeypatch.setattr(Document_Transform_Confirm_Dialog, "exec", decline)

    window._scale_action.trigger()

    assert len(asked) == 1
    three_buffers = 3 * (16 * 12 * 4) + 3 * (_W * _H * 4)
    wanted = Document_Transform_Confirm_Dialog("Scale Canvas", three_buffers, 16, 12)
    qtbot.addWidget(wanted)
    assert asked[0] == wanted._message.text()
    assert (opened.width, opened.height) == (_W, _H)
    assert _stack(window).count() == 0


def test_the_progress_count_includes_the_group_mask(
    qtbot, window: Main_Window, monkeypatch, tmp_path: Path
):
    """The progress maximum is 3 and 3 is the last value shown."""
    document = _document(masked=False)
    _by_name(document)["G"].mask = _pattern(_W, _H, 3)
    _open(window, tmp_path / "art.pixproj", document)
    _answer_size(monkeypatch, Scale_Dialog, 16, 12)
    seen: List[Tuple[int, int]] = []
    real = Document_Transform_Progress_Dialog.set_progress

    def record(self: Document_Transform_Progress_Dialog, value: int) -> None:
        seen.append((value, self._bar.maximum()))
        real(self, value)

    monkeypatch.setattr(Document_Transform_Progress_Dialog, "set_progress", record)

    window._scale_action.trigger()

    assert seen, "no progress was shown"
    assert {maximum for _value, maximum in seen} == {3}
    assert seen[-1][0] == 3


def test_cancelling_a_scale_leaves_the_group_mask_the_same_object(
    qtbot, window: Main_Window, monkeypatch, tmp_path: Path
):
    """Cancelled at value 0: no size change, the very same mask, no command."""
    opened = _open(window, tmp_path / "art.pixproj", _document())
    mask = _by_name(opened)["G"].mask
    values = _mask_values(mask)
    _answer_size(monkeypatch, Scale_Dialog, 16, 12)
    cancelled: List[int] = []
    real_open = Document_Transform_Progress_Dialog.open

    def open_and_cancel(self: Document_Transform_Progress_Dialog) -> None:
        cancelled.append(self._bar.value())
        self.cancelled.emit()
        real_open(self)

    monkeypatch.setattr(Document_Transform_Progress_Dialog, "open", open_and_cancel)

    window._scale_action.trigger()

    assert cancelled == [0]
    assert _by_name(opened)["G"].mask is mask
    assert _mask_values(mask) == values
    assert (opened.width, opened.height) == (_W, _H)
    assert _stack(window).count() == 0


# --------------------------------------------------------------------------- #
# The group's row: add, remove, paint                                         #
# --------------------------------------------------------------------------- #

_GROUP_PATH = (1,)


@pytest.fixture
def messages(window: Main_Window, monkeypatch) -> List[str]:
    """Every status-bar message the window shows from here on."""
    shown: List[str] = []
    monkeypatch.setattr(
        window.statusBar(),
        "showMessage",
        lambda text, timeout=0: shown.append(text),
    )
    return shown


def _row(window: Main_Window, node: Any):
    (row,) = [r for r in window._layer_panel._rows if r.node() is node]
    return row


def _select(window: Main_Window, path: Tuple[int, ...]) -> None:
    assert window._layer_panel._select_path(path)


def _use_mask_as_paint_target(window: Main_Window) -> None:
    """The command a layer's mask uses; it must be available for this node."""
    action = window._layer_panel._mask_edit_action
    assert action.isEnabled(), '"Edit Mask" is not available'
    action.trigger()
    assert action.isChecked(), '"Edit Mask" did not stay selected'


def _paint(window: Main_Window, points: List[Tuple[int, int]], colour) -> None:
    tab = window.active_tab()
    assert tab is not None
    window._set_active_color(colour)
    prepare_for_click(tab.view)
    tab.view.set_zoom(_ZOOM)
    drag_path(tab.view, points)
    QApplication.processEvents()


def _right_half() -> List[Tuple[int, int]]:
    """One continuous stroke over columns 4..7 of every row."""
    points: List[Tuple[int, int]] = []
    for y in range(_H):
        ends = (4, _W - 1) if y % 2 == 0 else (_W - 1, 4)
        points.extend((x, y) for x in ends)
    return points


def _alpha(mask: PixelBuffer, x: int, y: int) -> int:
    return mask.get_pixel(x, y)[3]


def _assert_right_half_cleared(mask: PixelBuffer) -> None:
    for y in range(_H):
        for x in range(_W):
            assert _alpha(mask, x, y) == (0 if x >= 4 else 255), f"at ({x}, {y})"


def test_the_painting_steps_clear_half_of_a_layer_mask(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """Control: the same selection and stroke work on a layer's own mask."""
    document = _document(masked=False)
    _by_name(document)["L1"].mask = PixelBuffer(_W, _H, ColorMode.RGBA, fill=_WHITE)
    opened = _open(window, tmp_path / "art.pixproj", document)
    assert active_mode() == theme
    _select(window, (1, 0))
    _use_mask_as_paint_target(window)

    _paint(window, _right_half(), _CLEAR)

    _assert_right_half_cleared(_by_name(opened)["L1"].mask)
    assert _stack(window).count() == 1


def test_a_mask_is_added_to_and_removed_from_a_group_row(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """One command each; the row shows the mask; undo takes it away again."""
    opened = _open(window, tmp_path / "art.pixproj", _document(masked=False))
    group = _by_name(opened)["G"]
    stack = _stack(window)
    panel = window._layer_panel
    assert active_mode() == theme
    _select(window, _GROUP_PATH)

    assert panel._mask_action.isEnabled()
    panel._mask_action.trigger()

    assert group.mask is not None
    assert (group.mask.width, group.mask.height) == (_W, _H)
    assert "Mask" in _row(window, group)._badges.text().split()
    assert stack.count() == 1
    composite_stack(opened.frames[0].layers, _W, _H)
    stack.undo()
    assert group.mask is None
    stack.redo()
    assert group.mask is not None
    _select(window, _GROUP_PATH)
    panel._mask_action.trigger()
    assert group.mask is None
    assert stack.count() == 2
    assert "Mask" not in _row(window, group)._badges.text().split()


def test_a_locked_group_refuses_a_mask(
    qtbot, window: Main_Window, messages: List[str], tmp_path: Path
):
    """No mask, the locked-layer notice, nothing on the undo stack."""
    document = _document(masked=False)
    _by_name(document)["G"].locked = True
    opened = _open(window, tmp_path / "art.pixproj", document)
    group = _by_name(opened)["G"]
    assert group.locked
    _select(window, _GROUP_PATH)
    del messages[:]

    window._layer_panel._mask_action.trigger()

    assert group.mask is None
    assert _LOCKED in messages, f"messages shown: {messages!r}"
    assert _stack(window).count() == 0


def test_painting_a_group_mask_changes_only_that_mask(
    qtbot, window: Main_Window, tmp_path: Path
):
    """Zero painted on the right shows "Background" there; one undo restores."""
    opened = _open(window, tmp_path / "art.pixproj", _document(masked=False))
    group = _by_name(opened)["G"]
    layer = _by_name(opened)["L1"]
    background = _by_name(opened)["Background"]
    pixels = layer.buffer.data.tobytes()
    below = background.buffer.data.tobytes()
    stack = _stack(window)
    _select(window, _GROUP_PATH)
    window._layer_panel._mask_action.trigger()
    assert group.mask is not None
    shown = _mask_values(group.mask)
    _select(window, _GROUP_PATH)
    _use_mask_as_paint_target(window)

    _paint(window, _right_half(), _CLEAR)

    assert layer.buffer.data.tobytes() == pixels, 'the pixels of "L1" changed'
    assert background.buffer.data.tobytes() == below, '"Background" changed'
    assert layer.mask is None
    _assert_right_half_cleared(group.mask)
    composite = composite_stack(opened.frames[0].layers, _W, _H)
    assert composite.get_pixel(1, 2) == _RED
    assert composite.get_pixel(6, 2) == _BLUE
    assert stack.count() == 2
    stack.undo()
    assert _mask_values(group.mask) == shown


def test_a_locked_group_refuses_a_paint_into_its_mask(
    qtbot, window: Main_Window, messages: List[str], tmp_path: Path
):
    """Locked: notice and no change. Unlocked: the same stroke is applied."""
    opened = _open(window, tmp_path / "art.pixproj", _document(masked=False))
    group = _by_name(opened)["G"]
    layer = _by_name(opened)["L1"]
    pixels = layer.buffer.data.tobytes()
    stack = _stack(window)
    _select(window, _GROUP_PATH)
    window._layer_panel._mask_action.trigger()
    assert group.mask is not None
    shown = _mask_values(group.mask)
    _select(window, _GROUP_PATH)
    _use_mask_as_paint_target(window)
    _row(window, group)._lock.setChecked(True)
    assert group.locked, "the row's lock toggle did not lock the group"
    steps = stack.count()
    stroke = [(0, 2), (_W - 1, 2)]
    del messages[:]

    _paint(window, stroke, _CLEAR)

    assert _mask_values(group.mask) == shown, "the locked group's mask changed"
    assert layer.buffer.data.tobytes() == pixels
    assert _LOCKED in messages, f"messages shown: {messages!r}"
    assert stack.count() == steps

    _row(window, group)._lock.setChecked(False)
    assert not group.locked

    _paint(window, stroke, _CLEAR)

    assert layer.buffer.data.tobytes() == pixels
    for y in range(_H):
        for x in range(_W):
            assert _alpha(group.mask, x, y) == (0 if y == 2 else 255), f"({x}, {y})"


# --------------------------------------------------------------------------- #
# Paint follows the "Edit Mask" check mark when the selection changes          #
# --------------------------------------------------------------------------- #

_PATHS: Dict[str, Tuple[int, ...]] = {
    "Background": (0,),
    "A": (1,),
    "B": (2,),
    "C": (3,),
    "G": (4,),
    "GL": (4, 0),
    "H": (5,),
    "HL": (5, 0),
}


def _white_mask() -> PixelBuffer:
    return PixelBuffer(_W, _H, ColorMode.RGBA, fill=_WHITE)


def _leaf(name: str, masked: bool) -> Any:
    node = Document(_W, _H, palette=Palette([_BLACK])).frames[0].layers[0]
    node.name = name
    node.buffer.fill_rect(0, 0, _W, _H, _RED)
    if masked:
        node.mask = _white_mask()
    return node


def _switch_document(a_masked_on_frame_two: bool = True) -> Document:
    """Two frames of masked and unmasked layers and groups, bottom to top.

    "A" and "B" are masked layers, "C" is not; "G" is a masked group holding the
    masked layer "GL"; "H" is a group without a mask holding "HL".
    """
    document = Document(_W, _H, palette=Palette([_BLACK, _WHITE, _BLUE]))
    document.make_duplicate_frame_command(0).execute()
    for number, frame in enumerate(document.frames):
        background = _leaf("Background", False)
        background.buffer.fill_rect(0, 0, _W, _H, _BLUE)
        group = LayerGroup("G", [_leaf("GL", True)])
        group.mask = _white_mask()
        frame.layers[:] = [
            background,
            _leaf("A", number == 0 or a_masked_on_frame_two),
            _leaf("B", True),
            _leaf("C", False),
            group,
            LayerGroup("H", [_leaf("HL", False)]),
        ]
    return document


def _buffers(document: Document) -> Dict[Tuple[int, str, str], bytes]:
    """Every pixel buffer and every mask of the project, byte for byte."""
    found: Dict[Tuple[int, str, str], bytes] = {}
    for number, frame in enumerate(document.frames):
        for node in _nodes(frame.layers):
            if not isinstance(node, LayerGroup):
                found[(number, node.name, "pixels")] = node.buffer.data.tobytes()
            if node.mask is not None:
                found[(number, node.name, "mask")] = node.mask.data.tobytes()
    return found


def _changed_by_a_stroke(
    window: Main_Window, document: Document, row: int
) -> List[Tuple[int, str, str]]:
    """The buffers one stroke along ``row`` changes, in a colour of its own."""
    before = _buffers(document)
    _paint(window, [(0, row), (_W - 1, row)], (10, 200, 60, 100 + row))
    after = _buffers(document)
    assert after.keys() == before.keys(), "the stroke added or removed a buffer"
    return sorted(key for key in before if before[key] != after[key])


def _checked(window: Main_Window) -> bool:
    return window._layer_panel._mask_edit_action.isChecked()


def _select_named(window: Main_Window, name: str) -> None:
    _select(window, _PATHS[name])


def _edit_the_mask_of_a(window: Main_Window) -> None:
    _select_named(window, "A")
    _use_mask_as_paint_target(window)


def test_the_paint_target_moves_to_another_masked_layer(
    qtbot, window: Main_Window, tmp_path: Path
):
    """Still checked; only the mask of "B" changes, and one undo restores it."""
    opened = _open(window, tmp_path / "art.pixproj", _switch_document())
    _edit_the_mask_of_a(window)
    assert _changed_by_a_stroke(window, opened, 0) == [(0, "A", "mask")]

    _select_named(window, "B")

    assert _checked(window), '"Edit Mask" did not stay selected on "B"'
    before = _buffers(opened)
    assert _changed_by_a_stroke(window, opened, 1) == [(0, "B", "mask")]
    assert _checked(window)
    _stack(window).undo()
    assert _buffers(opened) == before, "one undo did not restore the stroke"


def test_the_paint_target_moves_to_a_masked_group_and_on_to_a_masked_layer(
    qtbot, window: Main_Window, tmp_path: Path
):
    """Checked both times; only the selected row's mask changes."""
    opened = _open(window, tmp_path / "art.pixproj", _switch_document())
    _edit_the_mask_of_a(window)

    _select_named(window, "G")

    assert _checked(window), '"Edit Mask" did not stay selected on the group'
    assert _changed_by_a_stroke(window, opened, 0) == [(0, "G", "mask")]
    assert _checked(window)

    _select_named(window, "GL")

    assert _checked(window), '"Edit Mask" did not stay selected on "GL"'
    assert _changed_by_a_stroke(window, opened, 1) == [(0, "GL", "mask")]
    assert _checked(window)


def test_a_layer_without_a_mask_takes_the_paint_into_its_pixels(
    qtbot, window: Main_Window, tmp_path: Path
):
    """Not checked there, and still not checked back on the masked layer."""
    opened = _open(window, tmp_path / "art.pixproj", _switch_document())
    _edit_the_mask_of_a(window)

    _select_named(window, "C")

    assert not _checked(window), '"Edit Mask" is selected on a layer without a mask'
    assert _changed_by_a_stroke(window, opened, 0) == [(0, "C", "pixels")]

    _select_named(window, "A")

    assert not _checked(window), '"Edit Mask" came back by itself'
    assert _changed_by_a_stroke(window, opened, 1) == [(0, "A", "pixels")]


def test_a_group_without_a_mask_leaves_the_paint_on_the_last_layer(
    qtbot, window: Main_Window, tmp_path: Path
):
    """Not checked; the pixels of the layer that was active last change."""
    opened = _open(window, tmp_path / "art.pixproj", _switch_document())
    _edit_the_mask_of_a(window)

    _select_named(window, "H")

    assert not _checked(window), '"Edit Mask" is selected on a group without a mask'
    assert _changed_by_a_stroke(window, opened, 0) == [(0, "A", "pixels")]

    _select_named(window, "B")
    _select_named(window, "H")

    assert not _checked(window)
    assert _changed_by_a_stroke(window, opened, 1) == [(0, "B", "pixels")]


def _assert_paint_agrees_with_the_check_mark(
    window: Main_Window, document: Document, frame: int, row: int
) -> None:
    """One stroke changes the selected layer's mask if checked, else its pixels."""
    node = window._layer_panel._selected_node()
    assert node is not None, "no row is selected"
    assert node is _by_name(document, frame)[node.name], "the row is of another tree"
    checked = _checked(window)
    if checked:
        assert node.mask is not None, f'"Edit Mask" is selected on {node.name}'
    else:
        assert not isinstance(node, LayerGroup), "the row does not name the target"
    wanted = (frame, node.name, "mask" if checked else "pixels")

    changed = _changed_by_a_stroke(window, document, row)

    assert changed == [wanted], f"row {node.name}, check mark {checked}"
    assert _checked(window) == checked, "the stroke changed the check mark"


@pytest.mark.parametrize("there", ["B", "C"], ids=["there-masked", "there-unmasked"])
@pytest.mark.parametrize("here", ["A", "C"], ids=["here-masked", "here-unmasked"])
def test_the_check_mark_and_the_paint_agree_after_another_projects_tab(
    here: str, there: str, qtbot, window: Main_Window, tmp_path: Path
):
    """Away with one row selected, another selected there, then back and paint."""
    tabs = window._tab_widget
    opened = _open(window, tmp_path / "art.pixproj", _switch_document())
    first_tab = tabs.currentIndex()
    other = _open(window, tmp_path / "other.pixproj", _switch_document())
    other_tab = tabs.currentIndex()
    assert other_tab != first_tab
    tabs.setCurrentIndex(first_tab)
    assert window.active_document() is opened
    _edit_the_mask_of_a(window)
    _select_named(window, here)
    assert _checked(window) == (here == "A")
    untouched = _buffers(other)

    tabs.setCurrentIndex(other_tab)
    assert window.active_document() is other
    _select_named(window, there)
    tabs.setCurrentIndex(first_tab)

    assert window.active_document() is opened
    _assert_paint_agrees_with_the_check_mark(window, opened, 0, 0)
    assert _buffers(other) == untouched, "the project in the other tab changed"


def _show_frame(window: Main_Window, index: int) -> None:
    """Choose a frame on the timeline's strip."""
    window._timeline_panel._strip.setCurrentRow(index)
    tab = window.active_tab()
    assert tab is not None
    assert tab.scene.frame_index == index


@pytest.mark.parametrize("masked", [True, False], ids=["masked", "unmasked"])
def test_the_check_mark_and_the_paint_agree_after_a_frame_change(
    masked: bool, qtbot, window: Main_Window, tmp_path: Path
):
    """On the other frame, "A" masked or not there, and back on the first."""
    opened = _open(window, tmp_path / "art.pixproj", _switch_document(masked))
    _edit_the_mask_of_a(window)

    _show_frame(window, 1)

    _assert_paint_agrees_with_the_check_mark(window, opened, 1, 0)

    _show_frame(window, 0)

    _assert_paint_agrees_with_the_check_mark(window, opened, 0, 1)


@pytest.mark.parametrize(
    "first, name, target",
    [("C", "C", "C"), ("HL", "H", "HL")],
    ids=["layer-row", "group-row"],
)
def test_undoing_an_added_mask_returns_the_paint_to_pixels(
    first: str, name: str, target: str, qtbot, window: Main_Window, tmp_path: Path
):
    """The mask is gone, so the check mark is off and pixels take the paint."""
    opened = _open(window, tmp_path / "art.pixproj", _switch_document())
    _select_named(window, first)
    _select_named(window, name)
    node = _by_name(opened)[name]
    window._layer_panel._mask_action.trigger()
    assert node.mask is not None
    _use_mask_as_paint_target(window)

    _stack(window).undo()

    assert node.mask is None
    assert not _checked(window), '"Edit Mask" is selected with no mask left'
    assert _changed_by_a_stroke(window, opened, 0) == [(0, target, "pixels")]


# --------------------------------------------------------------------------- #
# The picture during a stroke in a group inside a group                        #
# --------------------------------------------------------------------------- #

# A shallow segment drawn there and back does not set the same pixels both ways:
# from _NEAR to _FAR it sets (2, 2), and on the way back (2, 1). Both directions
# cover the same rectangle, so the second pass changes a place already composited.
_NEAR, _FAR = (1, 1), (3, 2)
_PAINT_ON_PIXELS = (10, 200, 60, 255)


def _nested_document() -> Document:
    """ "Background" under "L1" inside "G2" inside "G1"; all three are masked."""
    document = _document(groups=("G1", "G2"), masked=False)
    for name in ("G1", "G2", "L1"):
        _by_name(document)[name].mask = _white_mask()
    return document


def _fresh_picture(document: Document) -> np.ndarray:
    """A composite of a copy of the project that holds no stored group picture.

    The copy is separate, so making it neither reads nor replaces what the
    canvas has stored for the project on screen.
    """
    duplicate = copy.deepcopy(document)
    duplicate.invalidate_caches(frame_index=0)
    return composite_stack(duplicate.frames[0].layers, _W, _H).data.copy()


def _shown_picture(view: Any) -> np.ndarray:
    """What the canvas's viewport shows at every pixel of the document."""
    image = view.viewport().grab().toImage()
    assert image.devicePixelRatio() == 1.0
    shown = np.zeros((_H, _W, 4), dtype=np.uint8)
    for y in range(_H):
        for x in range(_W):
            colour = image.pixelColor(viewport_point_for_pixel(view, x, y))
            shown[y, x] = colour.getRgb()
    return shown


def _differences(shown: np.ndarray, fresh: np.ndarray) -> List[str]:
    return [
        f"(x={x}, y={y}) shows {tuple(shown[y, x].tolist())}, "
        f"the project gives {tuple(fresh[y, x].tolist())}"
        for y, x in np.argwhere((shown != fresh).any(axis=2)).tolist()
    ]


@pytest.mark.parametrize(
    "path, target",
    [
        ((1, 0), ("G2", "mask")),
        ((1,), ("G1", "mask")),
        ((1, 0, 0), ("L1", "mask")),
        ((1, 0, 0), ("L1", "pixels")),
    ],
    ids=["inner-group-mask", "outer-group-mask", "layer-mask", "layer-pixels"],
)
def test_the_picture_follows_a_stroke_that_returns_inside_nested_groups(
    path: Tuple[int, ...],
    target: Tuple[str, str],
    qtbot,
    window: Main_Window,
    tmp_path: Path,
):
    """After every move, after release and after undo, over the whole canvas."""
    opened = _open(window, tmp_path / "art.pixproj", _nested_document())
    _select(window, path)
    if target[1] == "mask":
        _use_mask_as_paint_target(window)
        window._set_active_color(_CLEAR)
    else:
        assert not _checked(window)
        window._set_active_color(_PAINT_ON_PIXELS)
    tab = window.active_tab()
    assert tab is not None
    view = tab.view
    prepare_for_click(view)
    view.set_zoom(_ZOOM)
    buffers = _buffers(opened)
    wrong: List[str] = []

    def compare(moment: str) -> np.ndarray:
        QApplication.processEvents()
        fresh = _fresh_picture(opened)
        found = _differences(_shown_picture(view), fresh)
        if found:
            wrong.append(f"{moment}: {len(found)} pixel(s): " + "; ".join(found))
        return fresh

    before = compare("before the stroke")
    assert not wrong, "the comparison fails with nothing painted: " + wrong[0]
    press(view, *_NEAR)
    compare("press")
    during = []
    for number, point in enumerate((_FAR, _NEAR, _FAR, _NEAR), start=1):
        move(view, *point)
        during.append(compare(f"move {number} to {point}"))
    assert (during[1] != during[0]).any(), "the way back painted nothing new"
    release(view, *_NEAR)
    compare("release")
    after = _buffers(opened)
    changed = [key for key in buffers if buffers[key] != after[key]]
    assert changed == [(0, *target)], "the stroke did not paint the intended buffer"
    assert _stack(window).count() == 1
    _stack(window).undo()
    assert np.array_equal(compare("undo"), before), "undo left the stroke behind"
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


# --------------------------------------------------------------------------- #
# The picture inside groups without masks                                     #
# --------------------------------------------------------------------------- #

_SECOND_PAINT = (240, 220, 20, 255)


def _view_to_paint_layer_pixels(window: Main_Window, path: Tuple[int, ...]) -> Any:
    """The zoomed view, with the layer at ``path`` taking paint into its pixels."""
    _select(window, path)
    assert not _checked(window)
    tab = window.active_tab()
    assert tab is not None
    view = tab.view
    prepare_for_click(view)
    view.set_zoom(_ZOOM)
    return view


def _note_differences(
    wrong: List[str], moment: str, document: Document, view: Any
) -> np.ndarray:
    """Add to ``wrong`` what the canvas shows differently; return the fresh one."""
    QApplication.processEvents()
    fresh = _fresh_picture(document)
    found = _differences(_shown_picture(view), fresh)
    if found:
        wrong.append(f"{moment}: {len(found)} pixel(s): " + "; ".join(found))
    return fresh


def test_the_picture_follows_a_stroke_that_returns_inside_one_group(
    qtbot, window: Main_Window, tmp_path: Path
):
    """After every move, after release and after undo, over the whole canvas."""
    opened = _open(window, tmp_path / "art.pixproj", _document(masked=False))
    view = _view_to_paint_layer_pixels(window, (1, 0))
    window._set_active_color(_PAINT_ON_PIXELS)
    buffers = _buffers(opened)
    wrong: List[str] = []

    before = _note_differences(wrong, "before the stroke", opened, view)
    assert not wrong, "the comparison fails with nothing painted: " + wrong[0]
    press(view, *_NEAR)
    _note_differences(wrong, "press", opened, view)
    during = []
    for number, point in enumerate((_FAR, _NEAR, _FAR, _NEAR), start=1):
        move(view, *point)
        moment = f"move {number} to {point}"
        during.append(_note_differences(wrong, moment, opened, view))
    assert (during[1] != during[0]).any(), "the way back painted nothing new"
    release(view, *_NEAR)
    _note_differences(wrong, "release", opened, view)
    after = _buffers(opened)
    changed = [key for key in buffers if buffers[key] != after[key]]
    assert changed == [(0, "L1", "pixels")], "the stroke painted another buffer"
    assert _stack(window).count() == 1
    _stack(window).undo()
    undone = _note_differences(wrong, "undo", opened, view)
    assert np.array_equal(undone, before), "undo left the stroke behind"
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


@pytest.mark.parametrize(
    "groups, path",
    [(("G",), (1, 0)), (("G1", "G2"), (1, 0, 0))],
    ids=["one-group", "two-groups"],
)
def test_the_picture_follows_a_second_click_on_a_pixel_inside_groups(
    groups: Tuple[str, ...],
    path: Tuple[int, ...],
    qtbot,
    window: Main_Window,
    tmp_path: Path,
):
    """At the second press, before its release, and again after the release."""
    document = _document(groups=groups, masked=False)
    opened = _open(window, tmp_path / "art.pixproj", document)
    view = _view_to_paint_layer_pixels(window, path)
    buffers = _buffers(opened)
    x, y = _NEAR
    wrong: List[str] = []

    _note_differences(wrong, "before the clicks", opened, view)
    assert not wrong, "the comparison fails with nothing painted: " + wrong[0]
    window._set_active_color(_PAINT_ON_PIXELS)
    press(view, x, y)
    release(view, x, y)
    first = _note_differences(wrong, "after the first click", opened, view)
    window._set_active_color(_SECOND_PAINT)
    press(view, x, y)
    second = _note_differences(wrong, "second press, not released", opened, view)
    assert (second[y, x] != first[y, x]).any(), "the second press painted nothing"
    release(view, x, y)
    _note_differences(wrong, "second release", opened, view)
    after = _buffers(opened)
    changed = [key for key in buffers if buffers[key] != after[key]]
    assert changed == [(0, "L1", "pixels")], "the clicks painted another buffer"
    assert _stack(window).count() == 2
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


# --------------------------------------------------------------------------- #
# The picture inside a group with the eraser and after received changes       #
# --------------------------------------------------------------------------- #

# The module's document gives "L1" the same layer id as "Background". A received
# change names its layer by id, so the case that sends one gives "L1" its own.
_OWN_ID = 100


def test_the_picture_follows_an_eraser_stroke_that_returns_inside_a_group(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012: after every move, after release and after undo."""
    opened = _open(window, tmp_path / "art.pixproj", _document(masked=False))
    view = _view_to_paint_layer_pixels(window, (1, 0))
    window._tool_actions["eraser"].trigger()
    assert window._tool_actions["eraser"].isChecked()
    assert active_mode() == theme
    buffers = _buffers(opened)
    wrong: List[str] = []

    before = _note_differences(wrong, "before the stroke", opened, view)
    assert not wrong, "the comparison fails with nothing erased: " + wrong[0]
    press(view, *_NEAR)
    _note_differences(wrong, "press", opened, view)
    during = []
    for number, point in enumerate((_FAR, _NEAR, _FAR, _NEAR), start=1):
        move(view, *point)
        moment = f"move {number} to {point}"
        during.append(_note_differences(wrong, moment, opened, view))
    assert (during[1] != during[0]).any(), "the way back erased nothing new"
    release(view, *_NEAR)
    _note_differences(wrong, "release", opened, view)
    after = _buffers(opened)
    changed = [key for key in buffers if buffers[key] != after[key]]
    assert changed == [(0, "L1", "pixels")], "the eraser changed another buffer"
    assert _by_name(opened)["L1"].buffer.get_pixel(*_NEAR) == _CLEAR
    assert _stack(window).count() == 1
    _stack(window).undo()
    undone = _note_differences(wrong, "undo", opened, view)
    assert np.array_equal(undone, before), "undo left the stroke behind"
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


def test_the_picture_follows_two_received_changes_of_one_rectangle_inside_a_group(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012: after each of two changes to the frame on screen.

    Each change enters where a received message does, on the window's own
    real-time client, so no connection is made and no thread is started.
    """
    document = _document(masked=False)
    _by_name(document)["L1"].layer_id = _OWN_ID
    opened = _open(window, tmp_path / "art.pixproj", document)
    layer = _by_name(opened)["L1"]
    ids = [node.layer_id for node in _nodes(opened.frames[0].layers)]
    assert ids.count(layer.layer_id) == 1, "the change could reach another node"
    view = _view_to_paint_layer_pixels(window, (1, 0))
    assert active_mode() == theme
    session = window._realtime_session
    errors: List[Tuple[Any, ...]] = []
    session.errorOccurred.connect(lambda *args: errors.append(args))
    buffers = _buffers(opened)
    x, y = _NEAR
    wrong: List[str] = []

    shown = [_note_differences(wrong, "before the changes", opened, view)]
    assert not wrong, "the comparison fails with nothing received: " + wrong[0]
    for clock, colour in enumerate((_PAINT_ON_PIXELS, _SECOND_PAINT), start=1):
        pixels = layer.buffer.data.copy()
        pixels[y, x] = colour
        change = make_raster_op(
            pixels,
            frame_index=0,
            layer_id=layer.layer_id,
            tile_x=0,
            tile_y=0,
            logical_clock=clock,
            site_id=1,
        )
        message = sync_protocol.encode_update("doc", encode_update((change,)))
        with qtbot.waitSignal(session.remoteUpdateApplied, timeout=1000):
            session.client().frameReceived.emit("doc", message)
        assert layer.buffer.get_pixel(x, y) == colour, "the change was not applied"
        shown.append(_note_differences(wrong, f"change {clock}", opened, view))
        assert (shown[-1][y, x] != shown[-2][y, x]).any(), "nothing new to show"
    assert not errors, f"a change was refused: {errors!r}"
    after = _buffers(opened)
    changed = [key for key in buffers if buffers[key] != after[key]]
    assert changed == [(0, "L1", "pixels")], "a change reached another buffer"
    assert _stack(window).count() == 0
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


# --------------------------------------------------------------------------- #
# Two groups: what a change may keep, and what it must not                    #
# --------------------------------------------------------------------------- #

# Every layer and paint colour below is partly transparent, so that no group
# hides what the other one shows.
_UNDER = (230, 30, 30, 160)
_OVER = (30, 200, 220, 100)
_GREEN = (10, 200, 60, 200)
_YELLOW = (240, 220, 20, 150)
_PURPLE = (190, 40, 210, 170)
_PART_OF_A_MASK = (255, 255, 255, 96)
_BEYOND = (5, 4)

_G1, _L1, _L2 = (1,), (1, 0), (2, 0)


def _two_groups(frames: int = 1, smart: bool = False) -> Document:
    """ "Background", "L1" inside "G1", and over that the group "G2".

    "G2" holds "L2", or with ``smart`` a smart layer of "L1". No two layers of
    a frame share an id, so a received change reaches one of them only. Neither
    group has a mask.
    """
    document = Document(_W, _H, palette=Palette([_BLACK, _WHITE, _BLUE]))
    for _ in range(frames - 1):
        document.make_duplicate_frame_command(0).execute()
    for frame in document.frames:
        background = _leaf("Background", False)
        background.buffer.fill_rect(0, 0, _W, _H, _BLUE)
        under = _leaf("L1", False)
        under.buffer.fill_rect(0, 0, _W, _H, _UNDER)
        if smart:
            blank = PixelBuffer(_W, _H, ColorMode.RGBA)
            over = Layer(blank, "Smart", smart_source=under)
        else:
            over = _leaf("L2", False)
            over.buffer.fill_rect(0, 0, _W, _H, _OVER)
        background.layer_id, under.layer_id, over.layer_id = 100, 101, 102
        groups = [LayerGroup("G1", [under]), LayerGroup("G2", [over])]
        frame.layers[:] = [background, *groups]
    return document


def _returning_stroke(
    window: Main_Window,
    wrong: List[str],
    label: str,
    document: Document,
    view: Any,
    colour: Tuple[int, int, int, int],
) -> None:
    """A stroke out and back over one rectangle, compared before its release."""
    window._set_active_color(colour)
    painted = view.scene().active_buffer()
    press(view, *_NEAR)
    _note_differences(wrong, f"{label}, press", document, view)
    move(view, *_FAR)
    _note_differences(wrong, f"{label}, move to {_FAR}", document, view)
    way_out = painted.data.copy()
    move(view, *_NEAR)
    assert not np.array_equal(painted.data, way_out), "the way back painted nothing"
    _note_differences(wrong, f"{label}, move to {_NEAR}", document, view)
    release(view, *_NEAR)


def _note_painted(
    wrong: List[str],
    moment: str,
    document: Document,
    view: Any,
    *points: Tuple[int, int],
) -> None:
    """As :func:`_note_differences`, over the rectangle that holds ``points``."""
    QApplication.processEvents()
    fresh = _fresh_picture(document)
    columns, rows = [x for x, _y in points], [y for _x, y in points]
    box = np.s_[min(rows) : max(rows) + 1, min(columns) : max(columns) + 1]
    seen = fresh.copy()
    seen[box] = _shown_picture(view)[box]
    found = _differences(seen, fresh)
    if found:
        wrong.append(f"{moment}: {len(found)} pixel(s): " + "; ".join(found))


def test_a_stroke_keeps_the_stored_pictures_of_the_groups_it_does_not_change(
    qtbot, window: Main_Window, theme: str, monkeypatch, tmp_path: Path
):
    """REQ-P4-UI-015: at the move back, only what changed is blended again.

    A stroke goes out and back over one rectangle, first on "L1"'s pixels and
    then on "G1"'s own mask. At the move back the layers of "G2" are not blended
    again, and in the mask stroke those of "G1" are not either: a group's stored
    picture is taken before its mask is applied (ADR-0007, D4). What is blended
    is counted, never timed.
    """
    document = _two_groups()
    _by_name(document)["G1"].mask = _white_mask()
    opened = _open(window, tmp_path / "art.pixproj", document)
    nodes = _by_name(opened)
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    blended: List[Any] = []
    real = blend._composite_region

    def record(children: Any, *args: Any) -> Any:
        blended.append(children)
        return real(children, *args)

    monkeypatch.setattr(blend, "_composite_region", record)

    def was_blended(children: Any) -> bool:
        return any(seen is children for seen in blended)

    wrong: List[str] = []
    again: List[str] = []

    def stroke(
        label: str,
        colour: Tuple[int, int, int, int],
        target: PixelBuffer,
        unchanged: Tuple[str, ...],
    ) -> None:
        window._set_active_color(colour)
        assert view.scene().active_buffer() is target
        press(view, *_NEAR)
        _note_differences(wrong, f"{label}, press", opened, view)
        del blended[:]
        move(view, *_FAR)
        for name in unchanged:
            assert was_blended(
                nodes[name].children
            ), f"control: {name} is not seen as blended for a new rectangle"
        _note_differences(wrong, f"{label}, move to {_FAR}", opened, view)
        way_out = target.data.copy()
        del blended[:]
        move(view, *_NEAR)
        assert not np.array_equal(target.data, way_out), "the way back painted nothing"
        assert was_blended(opened.frames[0].layers), "the move back composed nothing"
        again.extend(
            f"{label}: the layers of {name} were blended again"
            for name in unchanged
            if was_blended(nodes[name].children)
        )
        _note_differences(wrong, f"{label}, move to {_NEAR}", opened, view)
        release(view, *_NEAR)

    stroke("on the pixels of L1", _GREEN, nodes["L1"].buffer, ("G2",))

    _select(window, _G1)
    _use_mask_as_paint_target(window)
    stroke("on the mask of G1", _PART_OF_A_MASK, nodes["G1"].mask, ("G1", "G2"))

    assert _stack(window).count() == 2
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)
    assert not again, "a stored group picture was not used\n" + "\n".join(again)


def test_the_picture_follows_strokes_and_a_change_in_a_sibling_group(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012: "G1", "G2" on the same pixels, an opacity in "G2", "G1"."""
    opened = _open(window, tmp_path / "art.pixproj", _two_groups())
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    other = _by_name(opened)["L2"]
    buffers = _buffers(opened)
    wrong: List[str] = []

    _note_differences(wrong, "before the strokes", opened, view)
    assert not wrong, "the comparison fails with nothing painted: " + wrong[0]
    _returning_stroke(window, wrong, "in G1", opened, view, _GREEN)
    _select(window, _L2)
    assert view.scene().active_buffer() is other.buffer
    _returning_stroke(window, wrong, "in G2", opened, view, _YELLOW)
    _row(window, other)._opacity.setValue(40)
    assert other.opacity == pytest.approx(0.4)
    _note_differences(wrong, "after the opacity of L2", opened, view)
    _select(window, _L1)
    assert view.scene().active_buffer() is _by_name(opened)["L1"].buffer
    _returning_stroke(window, wrong, "in G1 again", opened, view, _PURPLE)

    after = _buffers(opened)
    changed = [key for key in buffers if buffers[key] != after[key]]
    assert changed == [(0, "L1", "pixels"), (0, "L2", "pixels")]
    assert _stack(window).count() == 4
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


def test_the_picture_follows_a_change_received_for_a_frame_not_on_screen(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012: back on the frame, the press and the move are right.

    Changes to "L2" are received for the first frame, once while it is on screen
    and twice while the second one is. The first frame comes back once by being
    chosen and once by removing the frame on screen. After a change of frame
    only the rectangle just painted is compared.
    """
    opened = _open(window, tmp_path / "art.pixproj", _two_groups(frames=2))
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    scene = view.scene()
    layer = _by_name(opened)["L1"]
    other = _by_name(opened)["L2"]
    ids = [node.layer_id for node in _nodes(opened.frames[0].layers)]
    assert len(set(ids)) == len(ids), "a change could reach another node"
    session = window._realtime_session
    errors: List[Tuple[Any, ...]] = []
    session.errorOccurred.connect(lambda *args: errors.append(args))
    clock = itertools.count(1)
    x, y = _NEAR
    wrong: List[str] = []

    def receive(colour: Tuple[int, int, int, int]) -> None:
        pixels = other.buffer.data.copy()
        pixels[y, x] = colour
        change = make_raster_op(
            pixels,
            frame_index=0,
            layer_id=other.layer_id,
            tile_x=0,
            tile_y=0,
            logical_clock=next(clock),
            site_id=1,
        )
        message = sync_protocol.encode_update("doc", encode_update((change,)))
        with qtbot.waitSignal(session.remoteUpdateApplied, timeout=1000):
            session.client().frameReceived.emit("doc", message)
        assert other.buffer.get_pixel(x, y) == colour, "the change was not applied"

    def remove_the_frame_on_screen() -> None:
        window._timeline_panel._remove_action.trigger()
        assert len(opened.frames) == 1, "the frame was not removed"

    _note_differences(wrong, "before the changes", opened, view)
    assert not wrong, "the comparison fails with nothing painted: " + wrong[0]
    _returning_stroke(window, wrong, "first stroke", opened, view, _GREEN)
    receive((250, 250, 250, 140))
    _note_differences(wrong, "change on the frame on screen", opened, view)

    returns = (
        (
            "frame chosen again",
            lambda: _show_frame(window, 0),
            (_YELLOW, (20, 20, 20, 180), _PURPLE),
        ),
        (
            "frame on screen removed",
            remove_the_frame_on_screen,
            (_GREEN, (250, 120, 0, 210), _YELLOW),
        ),
    )
    for way, come_back, (clicked, received, pressed) in returns:
        # A click first: what is stored for "G2" is then of the very rectangle
        # that the press after the return paints.
        window._set_active_color(clicked)
        press(view, x, y)
        _note_painted(wrong, f"{way}, click before leaving", opened, view, _NEAR)
        release(view, x, y)

        _show_frame(window, 1)
        receive(received)
        come_back()
        assert scene.frame_index == 0
        _select(window, _L1)
        assert scene.active_buffer() is layer.buffer
        window._set_active_color(pressed)
        press(view, x, y)
        _note_painted(wrong, f"{way}, press", opened, view, _NEAR)
        move(view, *_FAR)
        _note_painted(wrong, f"{way}, move to {_FAR}", opened, view, _NEAR, _FAR)
        release(view, *_FAR)
        assert layer.buffer.get_pixel(*_FAR) == pressed, "the move painted nothing"

    assert not errors, f"a change was refused: {errors!r}"
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


def test_the_picture_follows_a_stroke_while_another_row_and_frame_are_chosen(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012 for the row, REQ-P1-UI-027 for the frame, during a stroke.

    The button is held, by real mouse events. Another row is selected and the
    stroke goes on painting "L1" (REQ-P4-UI-012). Then the other frame is asked
    for: while the stroke is held it is not shown, and the stroke goes on in the
    first frame (REQ-P1-UI-027, the result of SC-P1-UI-027-18). After the
    release the other frame is shown when it is asked for, and the first frame
    again after it.
    """
    opened = _open(window, tmp_path / "art.pixproj", _two_groups(frames=2))
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    layer = _by_name(opened)["L1"]
    buffers = _buffers(opened)
    window._set_active_color(_GREEN)
    # Under real mouse events the colour square of that change follows the
    # pointer and covers pixels of the drawing. It is no part of the picture.
    square = window.active_tab().feedback_overlay
    square.animation.stop()
    square.hide()
    wrong: List[str] = []

    _note_differences(wrong, "before the stroke", opened, view)
    assert not wrong, "the comparison fails with nothing painted: " + wrong[0]
    try:
        real_press_pixel(view, *_NEAR)
        _note_differences(wrong, "press", opened, view)
        real_move_pixel(view, *_FAR)
        _note_differences(wrong, f"move to {_FAR}", opened, view)

        _select(window, _L2)
        assert view.scene().active_buffer() is _by_name(opened)["L2"].buffer
        held = layer.buffer.data.copy()
        real_move_pixel(view, *_NEAR)
        assert not np.array_equal(
            layer.buffer.data, held
        ), "the way back painted nothing"
        _note_differences(wrong, "move with another row selected", opened, view)

        # The request of _show_frame, without its demand that the frame changes.
        window._timeline_panel._strip.setCurrentRow(1)
        QApplication.processEvents()
        assert view.scene().frame_index == 0, "another frame is shown in a stroke"
        assert window._active_frame == 0, "another frame became the active one"
        held = layer.buffer.data.copy()
        real_move_pixel(view, *_BEYOND)
        assert not np.array_equal(layer.buffer.data, held), "the stroke did not go on"
        _note_differences(wrong, "move after the refused frame", opened, view)
        real_release_pixel(view, *_BEYOND)
    finally:
        if QGuiApplication.mouseButtons() & Qt.MouseButton.LeftButton:
            real_release_pixel(view, *_BEYOND)  # never leave the button held

    after = _buffers(opened)
    changed = [key for key in buffers if buffers[key] != after[key]]
    assert changed == [(0, "L1", "pixels")], "the stroke painted another buffer"
    assert _stack(window).count() == 1
    # Asked again as a user asks, by a click on the frame: the strip's highlight
    # stayed on the refused frame, and choosing its row again sends nothing.
    strip = window._timeline_panel._strip
    QTest.mouseClick(
        strip.viewport(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        strip.visualItemRect(strip.item(1)).center(),
    )
    assert view.scene().frame_index == 1, "the other frame is not shown"
    _show_frame(window, 0)
    _note_painted(wrong, "after the return", opened, view, _NEAR, _BEYOND)
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


def test_the_picture_follows_a_stroke_on_what_a_smart_layer_elsewhere_shows(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-LOGIC-014, REQ-P4-UI-012: "G2" shows the painted pixels too."""
    opened = _open(window, tmp_path / "art.pixproj", _two_groups(smart=True))
    nodes = _by_name(opened)
    assert nodes["Smart"].effective_buffer() is nodes["L1"].buffer
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    buffers = _buffers(opened)
    wrong: List[str] = []

    _note_differences(wrong, "before the stroke", opened, view)
    assert not wrong, "the comparison fails with nothing painted: " + wrong[0]
    _returning_stroke(window, wrong, "on L1", opened, view, _GREEN)

    after = _buffers(opened)
    changed = [key for key in buffers if buffers[key] != after[key]]
    assert changed == [(0, "L1", "pixels")], "the stroke painted another buffer"
    assert _stack(window).count() == 1
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


# --------------------------------------------------------------------------- #
# Two groups: received changes and refused updates                            #
# --------------------------------------------------------------------------- #

# A received change is sent as its square: the first tile of the canvas, which on
# this canvas is the whole canvas. "Background" is only ever written opaque.
# No node has this id: an update that names it is refused after the rest of it,
# its attributes and the pixels of the other layers, has been written.
_NO_LAYER_ID = 999


def _square_change(
    layer: Any,
    clock: int,
    colour: Tuple[int, int, int, int],
    layer_id: Optional[int] = None,
) -> Any:
    """``layer``'s square with ``colour`` at ``_NEAR``, for ``layer_id`` or its own."""
    x, y = _NEAR
    pixels = layer.buffer.data.copy()
    pixels[y, x] = colour
    return make_raster_op(
        pixels,
        frame_index=0,
        layer_id=layer.layer_id if layer_id is None else layer_id,
        tile_x=0,
        tile_y=0,
        logical_clock=clock,
        site_id=1,
    )


def _attribute_change(layer: Any, clock: int, attr: str, value: Any) -> Any:
    return make_layer_attr_op(
        frame_index=0,
        layer_id=layer.layer_id,
        attr=attr,
        value=value,
        logical_clock=clock,
        site_id=1,
    )


def _deliver(qtbot: Any, session: Any, answer: Any, *changes: Any) -> None:
    """Hand the session one update where a message arrives, and await ``answer``."""
    message = sync_protocol.encode_update("doc", encode_update(changes))
    with qtbot.waitSignal(answer, timeout=1000):
        session.client().frameReceived.emit("doc", message)


def test_a_received_change_keeps_the_stored_pictures_of_the_groups_it_does_not_change(
    qtbot, window: Main_Window, theme: str, monkeypatch, tmp_path: Path
):
    """REQ-P4-UI-015: the square of "L1" arrives again; "G2" is not blended again.

    What is blended is counted, never timed.
    """
    opened = _open(window, tmp_path / "art.pixproj", _two_groups())
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    nodes = _by_name(opened)
    session = window._realtime_session
    errors: List[Tuple[Any, ...]] = []
    session.errorOccurred.connect(lambda *args: errors.append(args))
    blended: List[Any] = []
    real = blend._composite_region

    def record(children: Any, *args: Any) -> Any:
        blended.append(children)
        return real(children, *args)

    monkeypatch.setattr(blend, "_composite_region", record)

    def was_blended(children: Any) -> bool:
        return any(seen is children for seen in blended)

    x, y = _NEAR
    wrong: List[str] = []

    def receive(name: str, clock: int, colour: Tuple[int, int, int, int]) -> None:
        layer = nodes[name]
        change = _square_change(layer, clock, colour)
        del blended[:]
        _deliver(qtbot, session, session.remoteUpdateApplied, change)
        assert layer.buffer.get_pixel(x, y) == colour, "the change was not applied"

    _note_differences(wrong, "before the changes", opened, view)
    assert not wrong, "the comparison fails with nothing received: " + wrong[0]
    receive("L1", 1, _GREEN)
    first = _note_differences(wrong, "first change of L1", opened, view)

    receive("L1", 2, _YELLOW)
    assert was_blended(opened.frames[0].layers), "the change composed nothing"
    assert was_blended(nodes["G1"].children), "the changed group was not made again"
    again = was_blended(nodes["G2"].children)
    second = _note_differences(wrong, "second change of L1", opened, view)
    assert (second[y, x] != first[y, x]).any(), "nothing new to show"

    receive("L2", 3, _PURPLE)
    assert was_blended(
        nodes["G2"].children
    ), "control: G2 is not seen as blended when its own layer changes"
    _note_differences(wrong, "change of L2", opened, view)

    assert not errors, f"a change was refused: {errors!r}"
    assert _stack(window).count() == 0
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)
    assert not again, "the stored picture of G2 was not used: its layers were blended"


def test_the_picture_follows_received_pixels_together_with_a_hidden_or_faded_layer(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012: one update holds pixels and a visibility, the next an opacity.

    Each holds pixels of "Background", which is in no group. Only the received
    square is compared, which on this canvas is every pixel.
    """
    opened = _open(window, tmp_path / "art.pixproj", _two_groups())
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    nodes = _by_name(opened)
    background, under, over = nodes["Background"], nodes["L1"], nodes["L2"]
    session = window._realtime_session
    errors: List[Tuple[Any, ...]] = []
    session.errorOccurred.connect(lambda *args: errors.append(args))
    x, y = _NEAR
    beside = _BEYOND[1], _BEYOND[0]
    wrong: List[str] = []

    _note_differences(wrong, "before the changes", opened, view)
    assert not wrong, "the comparison fails with nothing received: " + wrong[0]
    # A layer of each group changes, so each group stores the square.
    _deliver(
        qtbot,
        session,
        session.remoteUpdateApplied,
        _square_change(under, 1, _GREEN),
        _square_change(over, 1, _YELLOW),
    )
    before = _note_differences(wrong, "after both groups' layers", opened, view)

    _deliver(
        qtbot,
        session,
        session.remoteUpdateApplied,
        _square_change(background, 2, _RED),
        _attribute_change(over, 2, "visible", False),
    )
    assert background.buffer.get_pixel(x, y) == _RED, "the pixels were not applied"
    assert over.visible is False, "the layer was not hidden"
    hidden = _note_differences(wrong, "pixels and L2 hidden", opened, view)
    assert (hidden[beside] != before[beside]).any(), "hiding L2 shows nothing new"

    _deliver(
        qtbot,
        session,
        session.remoteUpdateApplied,
        _square_change(background, 3, _WHITE),
        _attribute_change(under, 3, "opacity", 0.4),
    )
    assert background.buffer.get_pixel(x, y) == _WHITE, "the pixels were not applied"
    assert under.opacity == pytest.approx(0.4), "the opacity was not applied"
    faded = _note_differences(wrong, "pixels and the opacity of L1", opened, view)
    assert (faded[beside] != hidden[beside]).any(), "the opacity shows nothing new"

    assert not errors, f"a change was refused: {errors!r}"
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


def test_the_picture_follows_a_press_after_an_update_that_is_refused_part_written(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012: at the next press, before its release, the pixel is right.

    A click in "G1", then an update that writes into "G2" and is refused, then a
    press where the click was: once with a pixel of "L2" written, once with its
    opacity set. Only the painted pixel is compared.
    """
    opened = _open(window, tmp_path / "art.pixproj", _two_groups())
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    nodes = _by_name(opened)
    under, over = nodes["L1"], nodes["L2"]
    assert all(
        node.layer_id != _NO_LAYER_ID for node in _nodes(opened.frames[0].layers)
    )
    session = window._realtime_session
    errors: List[Tuple[Any, ...]] = []
    session.errorOccurred.connect(lambda *args: errors.append(args))
    applied: List[Any] = []
    session.remoteUpdateApplied.connect(applied.append)
    x, y = _NEAR
    wrong: List[str] = []

    # A change no newer than one already received is left out, and would then
    # refuse nothing: every change here has a clock of its own.
    clock = itertools.count(1)

    def write_a_pixel() -> Any:
        return _square_change(over, next(clock), _PURPLE)

    def set_an_opacity() -> Any:
        return _attribute_change(over, next(clock), "opacity", 0.3)

    _note_differences(wrong, "before the clicks", opened, view)
    assert not wrong, "the comparison fails with nothing painted: " + wrong[0]
    for way, part, clicked, pressed in (
        ("pixel written", write_a_pixel, _GREEN, _YELLOW),
        ("opacity set", set_an_opacity, _PURPLE, _GREEN),
    ):
        window._set_active_color(clicked)
        press(view, x, y)
        _note_painted(wrong, f"{way}, click", opened, view, _NEAR)
        release(view, x, y)
        assert under.buffer.get_pixel(x, y) == clicked, "the click painted nothing"

        held = _fresh_picture(opened)[y, x]
        unnamed = _square_change(under, next(clock), _RED, _NO_LAYER_ID)
        _deliver(qtbot, session, session.errorOccurred, part(), unnamed)
        assert (
            _fresh_picture(opened)[y, x] != held
        ).any(), f"{way}: no part of the refused update is in the project"
        assert under.buffer.get_pixel(x, y) == clicked

        window._set_active_color(pressed)
        press(view, x, y)
        assert under.buffer.get_pixel(x, y) == pressed, "the press painted nothing"
        _note_painted(wrong, f"{way}, press after the refusal", opened, view, _NEAR)
        release(view, x, y)

    assert over.buffer.get_pixel(x, y) == _PURPLE
    assert over.opacity == pytest.approx(0.3)
    assert not applied, "a refused update was reported as applied"
    assert len(errors) == 2 and all(args[1] for args in errors), repr(errors)
    assert _stack(window).count() == 4
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


def test_the_picture_follows_a_return_to_a_frame_changed_while_it_was_hidden(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012: the whole canvas is right as soon as the frame is back.

    A change to "L2" is received for the first frame while that frame is on
    screen, and another while the second one is. Its square is the whole canvas,
    so what is stored for "G2" is the picture that a redraw of the whole canvas
    asks for. The first frame comes back by removing the frame on screen and, in
    a project of its own, by the window being handed the project after a branch
    change. Each is compared on arrival, before any stroke, and both are tried
    before either fails the test.
    """
    session = window._realtime_session
    errors: List[Tuple[Any, ...]] = []
    session.errorOccurred.connect(lambda *args: errors.append(args))
    clock = itertools.count(1)
    x, y = _NEAR
    wrong: List[str] = []

    def receive(layer: Any, colour: Tuple[int, int, int, int]) -> None:
        change = _square_change(layer, next(clock), colour)
        _deliver(qtbot, session, session.remoteUpdateApplied, change)
        assert layer.buffer.get_pixel(x, y) == colour, "the change was not applied"

    def remove_the_frame_on_screen(document: Document) -> None:
        window._timeline_panel._remove_action.trigger()
        assert len(document.frames) == 1, "the frame was not removed"

    def hand_over_after_a_branch_change(document: Document) -> None:
        window._branching_session.documentSwitched.emit(document)

    routes = (
        ("frame on screen removed", remove_the_frame_on_screen),
        ("project handed over after a branch change", hand_over_after_a_branch_change),
    )
    for number, (route, come_back) in enumerate(routes):
        path = tmp_path / f"art{number}.pixproj"
        opened = _open(window, path, _two_groups(frames=2))
        view = _view_to_paint_layer_pixels(window, _L1)
        assert active_mode() == theme
        other = _by_name(opened)["L2"]

        control: List[str] = []
        _note_differences(control, "before the changes", opened, view)
        receive(other, _GREEN)
        left = _note_differences(control, "change on screen", opened, view)
        assert not control, f"{route}: wrong before leaving: " + "\n".join(control)

        _show_frame(window, 1)
        receive(other, _YELLOW)
        come_back(opened)
        assert view.scene().frame_index == 0, f"{route}: the first frame is not back"
        arrived = _note_differences(wrong, route, opened, view)
        assert (arrived[y, x] != left[y, x]).any(), f"{route}: nothing new to show"

    assert not errors, f"a change was refused: {errors!r}"
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)


def test_a_received_update_holds_the_old_pictures_of_a_frame_not_on_screen(
    qtbot, window: Main_Window, theme: str, tmp_path: Path
):
    """REQ-P4-UI-012, REQ-P4-UI-015: nothing is freed, and nothing old is shown.

    While the second frame is on screen, two updates are received for the first
    one: one sets an opacity of "L2", and one sets it again together with pixels
    for no layer, so it is refused with part of it written. After each, the
    stored pictures of the first frame's groups are still held. The frame is then
    shown and the rectangle of those pictures, the whole canvas, is refreshed.
    Both updates are tried before either fails the test.
    """
    opened = _open(window, tmp_path / "art.pixproj", _two_groups(frames=2))
    view = _view_to_paint_layer_pixels(window, _L1)
    assert active_mode() == theme
    scene = view.scene()
    nodes = _by_name(opened)
    background, under, over = nodes["Background"], nodes["L1"], nodes["L2"]
    groups = [nodes["G1"], nodes["G2"]]
    session = window._realtime_session
    errors: List[Tuple[Any, ...]] = []
    session.errorOccurred.connect(lambda *args: errors.append(args))
    applied: List[Any] = []
    session.remoteUpdateApplied.connect(applied.append)
    clock = itertools.count(1)
    whole = QRectF(0, 0, _W, _H)
    freed: List[str] = []
    wrong: List[str] = []

    updates = (
        (
            "an update that sets an opacity",
            session.remoteUpdateApplied,
            lambda: (_attribute_change(over, next(clock), "opacity", 0.4),),
            0.4,
        ),
        (
            "a rejected update",
            session.errorOccurred,
            lambda: (
                _attribute_change(over, next(clock), "opacity", 0.9),
                _square_change(under, next(clock), _RED, _NO_LAYER_ID),
            ),
            0.9,
        ),
    )
    for way, answer, changes, opacity in updates:
        # A full redraw: each update starts from fresh stored pictures of the whole
        # canvas, whatever the one before it left on the screen.
        scene.refresh_all()
        control: List[str] = []
        _note_differences(control, "before", opened, view)
        assert not control, f"{way}: wrong before leaving: " + "\n".join(control)
        for group in groups:
            assert group._composite_cache is not None, f"{group.name}: nothing stored"
            assert group._composite_cache[0] == (0, 0, _W, _H), group.name
        held = [weakref.ref(group._composite_cache[1]) for group in groups]
        _show_frame(window, 1)
        before = _fresh_picture(opened)

        _deliver(qtbot, session, answer, *changes())

        assert over.opacity == pytest.approx(opacity), f"{way}: nothing was written"
        assert (_fresh_picture(opened) != before).any(), f"{way}: nothing new to show"
        assert scene.frame_index == 1, f"{way}: the second frame was left"
        freed.extend(
            f"{way}: the stored picture of {group.name} was freed"
            for group, picture in zip(groups, held)
            if picture() is None
        )
        _show_frame(window, 0)
        scene.refresh_rect(whole, background.buffer)  # no group is above it
        _note_differences(wrong, way, opened, view)

    assert len(applied) == 1 and len(errors) == 1, f"{applied!r} {errors!r}"
    assert not wrong, "the canvas shows an old picture\n" + "\n".join(wrong)
    assert not freed, "\n".join(freed)
