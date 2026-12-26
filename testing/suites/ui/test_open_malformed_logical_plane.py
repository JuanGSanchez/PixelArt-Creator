"""Opening a project whose tilemap logical plane cannot be read (UI half).

A tilemap layer keeps a *logical plane* of placements apart from the plane it
draws. A project file stores it under a layer's ``logical_chunks`` key. When
that key is present but cannot be decoded, opening the file must fail in the way
the user can see, and it must leave the document that is already open exactly
as it was. It must never open a document whose logical plane is silently empty.

Two files are built here, under pytest's ``tmp_path``, by the product's own
serialiser and then damaged in the JSON text:

* ``with-auto-tile``: the layer carries an auto-tile ruleset, so today's loader
  reads ``logical_chunks`` and rejects the damage;
* ``without-auto-tile``: the layer carries no ruleset, so today's loader never
  looks at ``logical_chunks`` and the damage goes unnoticed. This is the file a
  user gets after switching auto-tile off and saving once the plane is written
  whatever the ruleset says.

Each file is opened through both ways a user opens a project: the File > Open
action and a file dropped on the window. Both run headless. Every message box
is replaced by a recorder, so nothing modal can block the run. The suite's
autouse ``theme`` fixture runs every test in the light and the dark theme.

No file under the user's own folders is touched: the files live in ``tmp_path``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, cast

import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic.autotile import BLOB_TILE_COUNT, AutotileRuleset
from pixelart_creator.logic.document import Document, Layer
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.tilemap import Tilemap, TilemapLayer
from pixelart_creator.logic.tileset import Tileset
from pixelart_creator.ui.main_window import Main_Window

_WITH_AUTO_TILE = "with-auto-tile"
_WITHOUT_AUTO_TILE = "without-auto-tile"

_FILE_OPEN = "file-open"
_DROP = "drop"

#: A chunk entry whose ``data`` is not base64: it cannot be decoded in any build.
_DAMAGED_PLANE: List[Dict[str, Any]] = [{"cx": 0, "cy": 0, "data": "not base64 !!"}]

_RED = (200, 10, 10, 255)
_BLUE = (10, 10, 200, 255)


# --------------------------------------------------------------------------- #
# Building the files                                                          #
# --------------------------------------------------------------------------- #


def _tilemap_document(*, auto_tile: bool) -> Document:
    """A small document holding one tilemap with one stamped layer."""
    source = PixelBuffer(32, 16, ColorMode.RGBA)
    source.fill_rect(0, 0, 16, 16, _RED)
    source.fill_rect(16, 0, 16, 16, _BLUE)
    tileset = Tileset(source, tile_width=16, tile_height=16, first_gid=1)
    document = Document(8, 8)
    document.tilesets.append(tileset)
    tilemap = Tilemap(name="World", tile_width=16, tile_height=16)
    tilemap.tilesets.append(tileset)
    ruleset = (
        AutotileRuleset(1, list(range(1, 1 + BLOB_TILE_COUNT))) if auto_tile else None
    )
    tilemap.layers.append(TilemapLayer("ground", autotile=ruleset))
    tilemap.make_stamp_command(0, 0, 0, 1).execute()
    # Gid 1 is the terrain gid, the only one an auto-tile layer accepts.
    tilemap.make_stamp_command(0, 1, 0, 1).execute()
    document.tilemaps.append(tilemap)
    return document


def _write_damaged_project(directory: Path, kind: str) -> Path:
    """Save a tilemap project, then damage its layer's ``logical_chunks`` in the text.

    The file is written by the product's own serialiser and only then edited as
    JSON, so everything except the damaged key is exactly what the product writes.
    """
    auto_tile = kind == _WITH_AUTO_TILE
    path = directory / f"damaged-{kind}{pio.FILE_SUFFIX}"
    pio.save_project(_tilemap_document(auto_tile=auto_tile), path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    layer = payload["tilemaps"][0]["layers"][0]
    assert ("autotile" in layer) is auto_tile, "the file does not have the shape asked"
    layer["logical_chunks"] = _DAMAGED_PLANE
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- #
# Driving the window                                                          #
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class _WindowState:
    """What the open document looks like to a user, taken at one moment."""

    tab_count: int
    current_tab: int
    document: Document
    saved_form: str
    undo_stack_clean: bool


def _state_of(window: Main_Window) -> _WindowState:
    tab = window.active_tab()
    document = window.active_document()
    assert tab is not None and document is not None
    return _WindowState(
        tab_count=window._tab_widget.count(),
        current_tab=window._tab_widget.currentIndex(),
        document=document,
        saved_form=json.dumps(pio.serialize(document), sort_keys=True),
        undo_stack_clean=tab.stack.isClean(),
    )


@dataclass
class _Attempt:
    """One attempt to open a damaged file: the window before and after, and notices."""

    before: _WindowState
    after: _WindowState
    error_notices: List[str]
    escaped: List[BaseException]


@pytest.fixture
def window(qtbot) -> Main_Window:
    """A fresh window whose one open document is not the blank default.

    A rectangle is painted straight onto the buffer, so the undo stack stays
    clean: opening a project over a clean document never raises the unsaved
    changes prompt, which would be a modal box of its own.
    """
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    document = main_window.active_document()
    assert document is not None
    cast(Layer, document.frames[0].layers[0]).buffer.fill_rect(0, 0, 3, 3, _RED)
    return main_window


@pytest.fixture
def notices(monkeypatch) -> List[str]:
    """Replace every message box the window can raise by a recorder.

    Returns the texts of the boxes that report a problem (warning and critical).
    Nothing modal is left to block the run: the static helpers return at once,
    and a box built as an object has its ``exec`` answered immediately.
    """
    problems: List[str] = []

    def _static(is_problem: bool) -> Any:
        def _call(parent, title, text, *args, **kwargs):
            if is_problem:
                problems.append(f"{title}: {text}")
            return QMessageBox.StandardButton.Ok

        return staticmethod(_call)

    monkeypatch.setattr(QMessageBox, "warning", _static(True))
    monkeypatch.setattr(QMessageBox, "critical", _static(True))
    monkeypatch.setattr(QMessageBox, "information", _static(False))

    def _question(parent, title, text, *args, **kwargs):
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", staticmethod(_question))

    def _exec(self: QMessageBox) -> int:
        if self.icon() in (QMessageBox.Icon.Warning, QMessageBox.Icon.Critical):
            problems.append(f"{self.windowTitle()}: {self.text()}")
        return int(QMessageBox.StandardButton.Cancel)

    monkeypatch.setattr(QMessageBox, "exec", _exec)
    return problems


def _drop_on(window: Main_Window, path: Path) -> None:
    """Deliver a file-URL drop of ``path`` to the window, as the system would.

    The mime data is held in a local for the whole call: the drop event only
    borrows it, so a dropped reference would leave the handler a dangling object.
    """
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path))])
    event = QDropEvent(
        QPointF(10, 10),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    window.dropEvent(event)
    del event


def _use_file_open_dialog(monkeypatch, path: Path) -> None:
    """Make the File > Open dialog answer with ``path``, as if the user chose it."""
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *args, **kwargs: (str(path), "")),
    )


@pytest.fixture(params=[_FILE_OPEN, _DROP])
def entry(request: pytest.FixtureRequest) -> str:
    """The way the file reaches the window."""
    return cast(str, request.param)


@pytest.fixture(params=[_WITH_AUTO_TILE, _WITHOUT_AUTO_TILE])
def kind(request: pytest.FixtureRequest) -> str:
    """Whether the damaged layer carries an auto-tile ruleset."""
    return cast(str, request.param)


@pytest.fixture
def attempt(
    qtbot, window: Main_Window, notices: List[str], monkeypatch, tmp_path, entry, kind
) -> _Attempt:
    """Open the damaged file by ``entry`` and capture what the user is left with."""
    path = _write_damaged_project(tmp_path, kind)
    before = _state_of(window)
    run: Callable[[], None]
    if entry == _FILE_OPEN:
        _use_file_open_dialog(monkeypatch, path)
        run = window._open_action.trigger
    else:
        run = lambda: _drop_on(window, path)  # noqa: E731
    escaped: List[BaseException] = []
    with qtbot.capture_exceptions() as caught:
        try:
            run()
        except Exception as exc:  # an error that leaves the handler is reported below
            escaped.append(exc)
    escaped.extend(value for _kind, value, _trace in caught)
    # A box shown without ``exec`` (shown or opened) is still on screen.
    for top in QApplication.topLevelWidgets():
        if isinstance(top, QMessageBox) and top.isVisible():
            notices.append(f"{top.windowTitle()}: {top.text()}")
    return _Attempt(
        before=before,
        after=_state_of(window),
        error_notices=list(notices),
        escaped=escaped,
    )


# --------------------------------------------------------------------------- #
# The tests                                                                   #
# --------------------------------------------------------------------------- #


def test_the_damaged_plane_is_unreadable_when_the_layer_has_a_ruleset(tmp_path):
    """Control: the damage this module makes is real, not a harmless edit.

    With a ruleset on the layer the loader reads ``logical_chunks`` and refuses the
    file. If this failed, the other tests would be opening a file that is not
    damaged at all and their results would mean nothing.
    """
    path = _write_damaged_project(tmp_path, _WITH_AUTO_TILE)
    with pytest.raises(pio.ProjectIOError):
        pio.load_project(path)


def test_opening_an_unreadable_logical_plane_shows_an_error(attempt: _Attempt):
    """The user is told the file could not be opened, whatever the layer's ruleset."""
    assert attempt.error_notices, (
        "no error was shown for a file whose logical plane cannot be read; "
        f"errors that left the handler instead: {attempt.escaped!r}"
    )


def test_opening_an_unreadable_logical_plane_leaves_the_open_document_alone(
    attempt: _Attempt,
):
    """The document that was open stays open, in the same tab, with the same content."""
    before, after = attempt.before, attempt.after
    assert after.tab_count == before.tab_count, "the open changed the number of tabs"
    assert after.current_tab == before.current_tab, "the open changed the current tab"
    assert after.document is before.document, "the open replaced the open document"
    assert after.saved_form == before.saved_form, "the open changed the document"
    assert after.undo_stack_clean == before.undo_stack_clean
