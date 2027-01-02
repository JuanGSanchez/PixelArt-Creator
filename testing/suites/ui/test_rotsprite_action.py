"""RotSprite arbitrary-angle action acceptance (REQ-P2-UI-010).

Scenarios SC-U010-1 (confirming an angle rotates via rotsprite as ONE undoable
command, no crash), SC-U010-2 (the committed result contains only source colours —
R2) and SC-U010-3 (the angle input + action are tr()-wrapped and keyboard-reachable).
SC-U010-4 (nothing selected, indexed drawing: what the corners hold, what the
canvas and the dialog's preview paint there, one Undo and one Redo).
Both themes via the autouse ``theme`` fixture.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QDialog, QListWidget

from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.rotsprite import rotsprite
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.rotsprite_dialog import RotSprite_Dialog

RED = (230, 30, 30, 255)


def _window(qtbot) -> Main_Window:
    win = Main_Window()
    qtbot.addWidget(win)
    return win


def _colour_set(buf) -> set:
    return {
        tuple(int(c) for c in px) for px in buf.data.reshape(-1, buf.data.shape[-1])
    }


def _small_tab(win):
    """Open a small document tab so RotSprite's 8x upscale stays fast."""
    win.new_document(16, 16)
    return win.active_tab()


def test_sc_u010_1_and_2_rotsprite_one_command_no_new_colours(qtbot, monkeypatch):
    """SC-U010-1/-2: rotate via rotsprite as ONE command; NO new colours (R2)."""
    win = _window(qtbot)
    record = _small_tab(win)
    buf = record.scene.active_buffer()
    for y in range(6, 10):
        for x in range(6, 10):
            buf.set_pixel(x, y, RED)  # a red square on a transparent field
    src_colours = _colour_set(buf)
    before = buf.copy()

    monkeypatch.setattr(
        RotSprite_Dialog, "exec", lambda self: QDialog.DialogCode.Accepted
    )
    monkeypatch.setattr(RotSprite_Dialog, "angle", lambda self: 30.0)
    win._on_rotsprite()  # must not raise (no crash)

    assert record.stack.count() == 1
    out = record.scene.active_buffer()
    assert _colour_set(out).issubset(src_colours)  # no colour absent from source
    record.stack.undo()
    assert record.scene.active_buffer() == before


def test_sc_u010_2_zero_angle_is_identity(qtbot, monkeypatch):
    """SC-U010-2 (support): a 0-degree RotSprite leaves the buffer unchanged."""
    win = _window(qtbot)
    record = _small_tab(win)
    buf = record.scene.active_buffer()
    buf.set_pixel(8, 8, RED)
    before = buf.copy()
    monkeypatch.setattr(
        RotSprite_Dialog, "exec", lambda self: QDialog.DialogCode.Accepted
    )
    monkeypatch.setattr(RotSprite_Dialog, "angle", lambda self: 0.0)
    win._on_rotsprite()
    assert record.scene.active_buffer() == before


def test_sc_u010_3_dialog_translatable_and_reachable(qtbot):
    """SC-U010-3: the RotSprite dialog + action expose tr() names and are operable."""
    win = _window(qtbot)
    assert win._rotsprite_action.text() != ""
    assert win._rotsprite_action.isEnabled()
    # The dialog itself: constructs without a real render, angle round-trips, names set.
    dialog = RotSprite_Dialog(lambda angle: None)
    qtbot.addWidget(dialog)
    assert dialog.accessibleName() != ""
    assert dialog._angle.accessibleName() != ""
    dialog._angle.setValue(45.0)
    assert dialog.angle() == 45.0


# -- SC-U010-4: nothing selected, an indexed drawing ------------------------

_BLACK = (0, 0, 0, 255)
_WHITE = (255, 255, 255, 255)
_GREEN = (30, 190, 60, 255)
_BLUE = (40, 90, 220, 255)
_YELLOW = (240, 220, 40, 255)
_CLEAR = (0, 0, 0, 0)

#: A transparent entry that is not entry 0.
_WITH_CLEAR = [_BLACK, _WHITE, RED, _GREEN, _CLEAR, _BLUE]
#: No transparent colour, and room for one.
_SIX = [_BLACK, _WHITE, RED, _GREEN, _BLUE, _YELLOW]
#: No transparent colour, and no room.
_FULL = [_BLACK] + [(i, (i * 7) % 256, 255 - i, 255) for i in range(1, 256)]

_SIZE = 16
_SCALE = 4
_ANGLE = 45.0


def _uncovered() -> list:
    """The pixels a 45-degree turn does not cover, from a fully opaque picture."""
    full = PixelBuffer(_SIZE, _SIZE, ColorMode.RGBA)
    full.data[:, :] = RED
    turned = rotsprite(full, _ANGLE)
    places = [
        (x, y)
        for y in range(_SIZE)
        for x in range(_SIZE)
        if turned.get_pixel(x, y)[3] == 0
    ]
    last = _SIZE - 1
    assert {(0, 0), (last, 0), (0, last), (last, last)} <= set(places)
    return places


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


def _entries(record) -> list:
    return [tuple(colour) for colour in record.document.palette.colors()]


def _panel_colours(win) -> list:
    """The colours the palette panel lists, in order."""
    listing = win._palette_panel.findChild(QListWidget)
    return [
        tuple(listing.item(row).data(Qt.ItemDataRole.UserRole))
        for row in range(listing.count())
    ]


def _one_layer_indexed(qtbot, theme, colours):
    """One layer, indexed, every pixel painted, nothing selected.

    Returns the window, its tab and the picture of the empty canvas, taken
    before anything was drawn.
    """
    win = _window(qtbot)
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
    data = record.scene.active_buffer().data
    data[:, :] = 2
    data[6:10, 6:10] = 3
    record.scene.refresh_all()
    assert _entries(record) == list(colours)
    assert _painted(record)[(0, 0)] == colours[2], "control: the canvas follows"
    assert len(record.document.frames[0].layers) == 1
    assert record.view.active_selection() is None
    return win, record, empty


def _answer(monkeypatch, code, *, at_preview=None) -> None:
    """Set the dialog to 45 degrees, read its preview, then answer ``code``."""

    def _exec(dialog):
        dialog._angle.setValue(_ANGLE)
        if at_preview is not None:
            at_preview(dialog._preview.pixmap().toImage())
        return code

    monkeypatch.setattr(RotSprite_Dialog, "exec", _exec)


@pytest.mark.parametrize(
    "colours, held, added",
    [
        pytest.param(_WITH_CLEAR, 4, [], id="transparent-entry-4"),
        pytest.param(_SIX, 6, [_CLEAR], id="six-none-transparent"),
        pytest.param(_FULL, 0, [], id="full-none-transparent"),
    ],
)
def test_sc_u010_4_whole_canvas_corners_in_an_indexed_drawing(
    qtbot, theme, monkeypatch, colours, held, added
):
    """SC-U010-4 (REQ-P2-UI-010): the pixels the turned picture does not cover
    are transparent (a full palette: colour 0); one Undo and one Redo."""
    win, record, empty = _one_layer_indexed(qtbot, theme, colours)
    before = record.scene.active_buffer().copy()
    before_picture = _painted(record)
    places = _uncovered()
    index = record.stack.index()
    after_colours = colours + added
    listed = _panel_colours(win)
    assert listed == colours

    _answer(monkeypatch, QDialog.DialogCode.Accepted)
    win._rotsprite_action.trigger()

    buffer = record.scene.active_buffer()
    after = buffer.copy()
    after_picture = _painted(record)
    wanted = {
        place: empty[place] if after_colours[held][3] == 0 else after_colours[held]
        for place in places
    }
    assert (
        sorted({int(buffer.data[y, x]) for x, y in places}),
        _entries(record),
        _panel_colours(win),
        [place for place in places if after_picture[place] != wanted[place]],
    ) == (
        [held],
        after_colours,
        after_colours,
        [],
    ), "(numbers there, palette, palette panel, places painted wrongly)"
    # Every other pixel is what the turn alone gives; the canvas follows it.
    assert after == rotsprite(before, _ANGLE, fill=held)
    for (x, y), shown in after_picture.items():
        if (x, y) not in wanted:
            assert shown == after_colours[int(after.data[y, x])], (x, y)
    assert record.stack.index() == index + 1

    win._undo_action.trigger()
    assert record.stack.index() == index
    assert record.scene.active_buffer() == before
    assert (_entries(record), _panel_colours(win)) == (colours, colours)
    assert _painted(record) == before_picture

    win._redo_action.trigger()
    assert record.scene.active_buffer() == after
    assert (_entries(record), _panel_colours(win)) == (after_colours, after_colours)
    assert _painted(record) == after_picture


def test_sc_u010_4_preview_paints_the_corners_as_the_result_does(
    qtbot, theme, monkeypatch
):
    """SC-U010-4: the dialog's preview shows the corners transparent, as the
    result has them, before the entry exists; looking changes nothing."""
    win, record, empty = _one_layer_indexed(qtbot, theme, _SIX)
    before = record.scene.active_buffer().copy()
    before_picture = _painted(record)
    places = _uncovered()
    index, count = record.stack.index(), record.stack.count()
    previews: list = []

    def _read(image):
        cell = image.width() // _SIZE
        assert (image.width(), image.height()) == (_SIZE * cell, _SIZE * cell)
        previews.append(
            {
                (x, y): image.pixelColor(
                    x * cell + cell // 2, y * cell + cell // 2
                ).getRgb()
                for y in range(_SIZE)
                for x in range(_SIZE)
            }
        )

    _answer(monkeypatch, QDialog.DialogCode.Rejected, at_preview=_read)
    win._rotsprite_action.trigger()
    looked = previews[-1]

    assert record.scene.active_buffer() == before
    assert _entries(record) == _SIX
    assert (record.stack.index(), record.stack.count()) == (index, count)
    assert _painted(record) == before_picture
    assert looked[(8, 8)] == _GREEN, "control: the preview shows the drawing"
    assert sorted({looked[place][3] for place in places}) == [
        0
    ], "alpha of the preview where the turned picture does not cover"

    _answer(monkeypatch, QDialog.DialogCode.Accepted)
    win._rotsprite_action.trigger()
    result = record.scene.active_buffer()
    colours = _entries(record)
    after_picture = _painted(record)
    assert [colours[int(result.data[y, x])][3] for x, y in places] == [0] * len(places)
    assert [after_picture[place] for place in places] == [
        empty[place] for place in places
    ]
