"""The paint colour and index when the palette on screen differs after a branch change.

A branch is made, the palette is then changed on the main line and a swatch is
picked, and the branch is switched to or merged. The palette on screen is then
the one from before the change.

In an indexed project an index means something only with its palette
(REQ-P3-UI-014: the user paints by palette index, using the active palette). The
paint index, the paint colour and the picked swatch have to name one entry of
the palette on screen, and a stroke writes that index. An RGBA project paints a
colour, so it keeps the picked colour even where the palette lacks it.

Everything is done through the window: File > Open with the chooser answered, the
palette editor's buttons, clicks on swatches, the branching panel's New Branch,
Switch and Merge buttons and mouse strokes on the canvas. Two short cuts: a
branch row is made current by a call, and so is a paint colour that the palette
does not hold yet.

The tests run in the light and in the dark theme. The window applies the light
theme when it is built, so the theme under test is applied again after it. All
files are written under pytest's ``tmp_path``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QInputDialog,
    QMessageBox,
)

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic.document import Document, Layer
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode
from pixelart_creator.ui.canvas_view import Canvas_View
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.theme import DEFAULT_STYLE, apply_theme
from testing.suites.ui._ui_helpers import (
    prepare_for_click,
    real_move_pixel,
    real_press_pixel,
    real_release_pixel,
)

_W, _H = 192, 128

_BLACK = (0, 0, 0, 255)
_WHITE = (255, 255, 255, 255)
_BLUE = (40, 90, 220, 255)
_RED = (230, 30, 30, 255)
#: A colour the project's palette does not hold when it is opened.
_GOLD = (240, 200, 40, 255)
#: The palette of the project as opened, which is also the branch's palette.
_OPENED = [_BLACK, _WHITE, _BLUE, _RED]

#: The columns and the row every stroke covers.
_COLUMNS = range(70, 81)
_ROW = 10


@pytest.fixture
def window(qtbot, theme, english_on_a_spanish_system) -> Main_Window:
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    apply_theme(application, theme, DEFAULT_STYLE)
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


def _document(window: Main_Window) -> Document:
    """The project on screen."""
    document = window.active_document()
    assert document is not None
    return document


def _view(window: Main_Window) -> Canvas_View:
    """The canvas view on screen."""
    tab = window.active_tab()
    assert tab is not None
    return tab.view


# --------------------------------------------------------------------------- #
# What a user does                                                            #
# --------------------------------------------------------------------------- #


def _open(window: Main_Window, monkeypatch, tmp_path: Path, mode: ColorMode) -> None:
    """Save a project of ``mode`` with the opening palette, then File > Open it."""
    document = Document(_W, _H, mode=mode, palette=Palette(list(_OPENED)))
    path = tmp_path / "art.pixproj"
    pio.save_project(document, path)
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(path), "")),
    )
    window._open_action.trigger()
    opened = _document(window)
    assert opened.mode is mode
    assert opened.palette.colors() == _OPENED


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
    window._branching_panel._new_button.click()
    assert name in window._branching_session.branch_names()


def _leave(window: Main_Window, moment: str) -> None:
    """Switch to branch "b", or merge it into the main line."""
    previous = window.active_document()
    _branch_row(window, "b")
    panel = window._branching_panel
    if moment == "after-switch":
        button = panel._switch_button
    else:
        assert moment == "after-merge"
        button = panel._merge_button
    assert button.isEnabled()
    button.click()
    QApplication.processEvents()
    if moment == "after-switch":
        assert window._branching_session.active_branch() == "b"
    else:
        assert "b" not in window._branching_session.branch_names(), "not merged"
    assert window.active_document() is not previous, "the project was not replaced"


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


def _pick_swatch(window: Main_Window, row: int) -> None:
    """Pick entry ``row`` in the Palette dock."""
    window._palette_dock.raise_()
    _click_entry(window._palette_panel._list, row)


def _add_to_palette(window: Main_Window, colour) -> None:
    """Take ``colour`` in hand and press the palette editor's Add button."""
    window._set_active_color(colour)
    window._editor_dock.raise_()
    window._palette_editor._add_button.click()
    QApplication.processEvents()
    assert _document(window).palette.colors() == _OPENED + [colour]


def _stroke(window: Main_Window) -> List[Any]:
    """A stroke with what is in hand; the values it wrote into the project."""
    document = _document(window)
    (layer,) = document.frames[0].layers
    assert isinstance(layer, Layer)
    before = layer.buffer.data.copy()
    view = _view(window)
    prepare_for_click(view)
    real_press_pixel(view, _COLUMNS[0], _ROW)
    for x in _COLUMNS[1:]:
        real_move_pixel(view, x, _ROW)
    real_release_pixel(view, _COLUMNS[-1], _ROW)
    QApplication.processEvents()
    after = layer.buffer.data
    differs = after != before
    if after.ndim == 3:
        return sorted(set(map(tuple, after[differs.any(axis=2)].tolist())))
    return sorted(set(after[differs].tolist()))


def _picked_rows(window: Main_Window) -> List[int]:
    listing = window._palette_panel._list
    return sorted(listing.row(item) for item in listing.selectedItems())


def _picked_colours(window: Main_Window) -> List[Any]:
    listing = window._palette_panel._list
    return [item.data(Qt.ItemDataRole.UserRole) for item in listing.selectedItems()]


def _indexed_hand(window: Main_Window) -> Dict[str, Any]:
    """What an indexed project paints with, and what a stroke then writes."""
    view = _view(window)
    observed: Dict[str, Any] = {
        "paint index": view.active_index(),
        "paint colour": view.active_color(),
        "swatch rows picked": _picked_rows(window),
        "swatch colours picked": _picked_colours(window),
    }
    observed["stroke writes"] = _stroke(window)
    return observed


def _entry(index: int, colour) -> Dict[str, Any]:
    """:func:`_indexed_hand` when everything names entry ``index``."""
    return {
        "paint index": index,
        "paint colour": colour,
        "swatch rows picked": [index],
        "swatch colours picked": [colour],
        "stroke writes": [index],
    }


# --------------------------------------------------------------------------- #
# An indexed project                                                          #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("moment", ["after-switch", "after-merge"])
def test_an_index_past_the_palette_on_screen_moves_to_its_last_entry(
    moment: str,
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P3-UI-014: the paint index names an entry of the palette on screen.

    A fifth colour is added on the main line and picked, so the paint index is 4.
    The palette of the branch, and of the merged project, has four entries. The
    paint index, colour and picked swatch become its last entry, and a stroke
    writes that index.
    """
    _open(window, monkeypatch, tmp_path, ColorMode.INDEXED)
    _new_branch(window, monkeypatch, "b")
    _add_to_palette(window, _GOLD)
    added = len(_OPENED)
    _pick_swatch(window, added)
    view = _view(window)
    assert (view.active_index(), view.active_color()) == (added, _GOLD)

    _leave(window, moment)
    assert _document(window).palette.colors() == _OPENED
    observed = _indexed_hand(window)

    assert boxes == []
    last = len(_OPENED) - 1
    assert observed == _entry(last, _OPENED[last])


def test_the_picked_colour_in_another_place_gives_its_new_index(
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P3-UI-014: the picked colour is kept and the index follows it.

    Blue is moved up one place on the main line and picked there, at index 1.
    The palette of the branch holds it at index 2. The paint colour stays blue,
    the paint index and picked swatch are entry 2, and a stroke writes 2.
    """
    _open(window, monkeypatch, tmp_path, ColorMode.INDEXED)
    _new_branch(window, monkeypatch, "b")
    there = _OPENED.index(_BLUE)
    window._editor_dock.raise_()
    _click_entry(window._palette_editor._list, there)
    window._palette_editor._up_button.click()
    QApplication.processEvents()
    here = there - 1
    assert _document(window).palette.colors().index(_BLUE) == here
    _pick_swatch(window, here)
    view = _view(window)
    assert (view.active_index(), view.active_color()) == (here, _BLUE)

    _leave(window, "after-switch")
    assert _document(window).palette.colors() == _OPENED
    observed = _indexed_hand(window)

    assert boxes == []
    assert observed == _entry(there, _BLUE)


# --------------------------------------------------------------------------- #
# An RGBA project                                                             #
# --------------------------------------------------------------------------- #


def test_an_rgba_project_keeps_a_colour_the_palette_on_screen_lacks(
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P3-UI-014: an RGBA project paints the colour, not an index.

    A fifth colour is added on the main line and picked. The palette of the
    branch lacks it: the paint colour stays, no swatch is picked and a stroke
    writes that colour.
    """
    _open(window, monkeypatch, tmp_path, ColorMode.RGBA)
    _new_branch(window, monkeypatch, "b")
    _add_to_palette(window, _GOLD)
    _pick_swatch(window, len(_OPENED))
    view = _view(window)
    assert view.active_color() == _GOLD

    _leave(window, "after-switch")
    assert _document(window).palette.colors() == _OPENED
    observed: Dict[str, Any] = {
        "paint colour": _view(window).active_color(),
        "swatch rows picked": _picked_rows(window),
    }
    observed["stroke writes"] = _stroke(window)

    assert boxes == []
    assert observed == {
        "paint colour": _GOLD,
        "swatch rows picked": [],
        "stroke writes": [_GOLD],
    }


# --------------------------------------------------------------------------- #
# The other rows of the rule: the same place, nothing picked, no colours      #
# --------------------------------------------------------------------------- #

#: The place, not the last one, that the fifth colour is moved up to.
_PLACE = 1


def _pick_a_colour_the_branch_lacks(
    window: Main_Window, monkeypatch, tmp_path: Path
) -> None:
    """Make branch "b", then pick gold at ``_PLACE`` on the main line."""
    _open(window, monkeypatch, tmp_path, ColorMode.INDEXED)
    _new_branch(window, monkeypatch, "b")
    _add_to_palette(window, _GOLD)
    window._editor_dock.raise_()
    _click_entry(window._palette_editor._list, len(_OPENED))
    for _ in range(len(_OPENED) - _PLACE):
        window._palette_editor._up_button.click()
        QApplication.processEvents()
    assert _document(window).palette.colors().index(_GOLD) == _PLACE
    _pick_swatch(window, _PLACE)
    view = _view(window)
    assert (view.active_index(), view.active_color()) == (_PLACE, _GOLD)
    assert _picked_rows(window) == [_PLACE]


def _unpick_swatch(window: Main_Window, row: int) -> None:
    """Ctrl+click the picked entry ``row`` of the Palette dock.

    Nothing is picked after it, and the paint index and colour are unchanged.
    """
    view = _view(window)
    held = (view.active_index(), view.active_color())
    window._palette_dock.raise_()
    listing = window._palette_panel._list
    item = listing.item(row)
    assert item.isSelected(), "the swatch is not picked"
    listing.scrollToItem(item)
    QTest.mouseClick(
        listing.viewport(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.ControlModifier,
        listing.visualItemRect(item).center(),
    )
    QApplication.processEvents()
    assert _picked_rows(window) == []
    assert (view.active_index(), view.active_color()) == held


def _open_without_colours(window: Main_Window, monkeypatch, tmp_path: Path) -> None:
    """Save an indexed project whose palette is empty, then File > Open it."""
    document = Document(_W, _H, mode=ColorMode.INDEXED, palette=Palette([]))
    path = tmp_path / "bare.pixproj"
    pio.save_project(document, path)
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(path), "")),
    )
    window._open_action.trigger()
    opened = _document(window)
    assert opened.mode is ColorMode.INDEXED
    assert opened.palette.colors() == []


def test_a_missing_colour_takes_the_entry_in_the_same_place(
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P3-UI-014: a missing colour is replaced by the entry in its place.

    Gold is added on the main line, moved up to index 1 and picked. The palette
    of the branch lacks it and has four entries, so index 1 is not its last. The
    index stays, the paint colour and picked swatch become that entry's, and a
    stroke writes 1.
    """
    _pick_a_colour_the_branch_lacks(window, monkeypatch, tmp_path)

    _leave(window, "after-switch")
    assert _document(window).palette.colors() == _OPENED
    assert _PLACE < len(_OPENED) - 1
    observed = _indexed_hand(window)

    assert boxes == []
    assert observed == _entry(_PLACE, _OPENED[_PLACE])


def test_an_index_past_the_end_with_nothing_picked_moves_to_the_last_entry(
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P3-UI-014: with no swatch picked the index still names an entry.

    A fifth colour is added on the main line, picked and unpicked with
    Ctrl+click, so the paint index is 4 and nothing is picked. The palette of the
    branch has four entries. Index, colour and picked swatch become its last
    entry, and a stroke writes that index.
    """
    _open(window, monkeypatch, tmp_path, ColorMode.INDEXED)
    _new_branch(window, monkeypatch, "b")
    _add_to_palette(window, _GOLD)
    added = len(_OPENED)
    _pick_swatch(window, added)
    _unpick_swatch(window, added)
    assert _view(window).active_index() == added

    _leave(window, "after-switch")
    assert _document(window).palette.colors() == _OPENED
    observed = _indexed_hand(window)

    assert boxes == []
    last = len(_OPENED) - 1
    assert observed == _entry(last, _OPENED[last])


def test_an_index_inside_the_palette_with_nothing_picked_is_kept(
    window: Main_Window,
    boxes: List[str],
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P3-UI-014: an index the palette has is left when nothing is picked.

    Gold is picked at index 1 on the main line and unpicked with Ctrl+click. The
    palette of the branch has another colour there. The index and the paint
    colour are kept, nothing is picked and a stroke writes 1.
    """
    _pick_a_colour_the_branch_lacks(window, monkeypatch, tmp_path)
    _unpick_swatch(window, _PLACE)

    _leave(window, "after-switch")
    assert _document(window).palette.colors() == _OPENED
    observed = _indexed_hand(window)

    assert boxes == []
    assert observed == {
        "paint index": _PLACE,
        "paint colour": _GOLD,
        "swatch rows picked": [],
        "swatch colours picked": [],
        "stroke writes": [_PLACE],
    }


def test_an_empty_palette_on_screen_keeps_the_index_and_colour(
    window: Main_Window,
    boxes: List[str],
    qtbot,
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P3-UI-014: a palette with no colours changes nothing in the hand.

    The project is opened with no colours and the branch is made. Gold and blue
    are added on the main line and blue is picked, at index 1. The palette of the
    branch is empty: the index and the colour are kept, nothing is picked, and
    there is neither an error nor a message box.
    """
    _open_without_colours(window, monkeypatch, tmp_path)
    _new_branch(window, monkeypatch, "b")
    for colour in (_GOLD, _BLUE):
        window._set_active_color(colour)
        window._editor_dock.raise_()
        window._palette_editor._add_button.click()
        QApplication.processEvents()
    assert _document(window).palette.colors() == [_GOLD, _BLUE]
    _pick_swatch(window, 1)
    view = _view(window)
    assert (view.active_index(), view.active_color()) == (1, _BLUE)

    with qtbot.capture_exceptions() as raised:
        _leave(window, "after-switch")
    assert _document(window).palette.colors() == []
    view = _view(window)
    observed: Dict[str, Any] = {
        "paint index": view.active_index(),
        "paint colour": view.active_color(),
        "swatch rows picked": _picked_rows(window),
        "swatch colours picked": _picked_colours(window),
    }

    assert (raised, boxes) == ([], [])
    assert observed == {
        "paint index": 1,
        "paint colour": _BLUE,
        "swatch rows picked": [],
        "swatch colours picked": [],
    }


def test_a_branch_change_shows_no_colour_square(
    window: Main_Window,
    boxes: List[str],
    qtbot,
    monkeypatch,
    tmp_path: Path,
):
    """REQ-P3-UI-014: following the branch's palette draws no square on the canvas.

    The set-up is that of the missing colour: the pick shows its colour square,
    which is waited out before the branch is switched to. No square is asked for
    or visible after the switch.
    """
    first = window.active_tab()
    assert first is not None and first.feedback_overlay is not None
    overlay_class = type(first.feedback_overlay)
    show_colour = overlay_class.show_colour
    shown: List[Any] = []

    def observe(overlay: Any, colour: Any) -> None:
        shown.append(colour)
        show_colour(overlay, colour)

    monkeypatch.setattr(overlay_class, "show_colour", observe)
    _pick_a_colour_the_branch_lacks(window, monkeypatch, tmp_path)
    record = window.active_tab()
    assert record is not None
    square = record.feedback_overlay
    assert square is not None
    assert shown and shown[-1] == _GOLD, "the pick showed no square"
    qtbot.waitUntil(lambda: not square.isVisible(), timeout=10000)
    shown.clear()

    _leave(window, "after-switch")
    assert _document(window).palette.colors() == _OPENED
    assert window.active_tab() is record

    assert boxes == []
    assert (shown, square.isVisible()) == ([], False)
