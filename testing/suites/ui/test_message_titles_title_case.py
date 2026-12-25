"""Message-box titles are written in title case (REQ-PSI-NFR-002, SC-PSI-N002-2).

Eighteen message-box titles, shown at twenty-three places of five ``ui/`` modules,
are written in title case in English. Each place is reached through the handler
that shows it, and the box it raises is recorded, never shown. A place asserts,
in this order:

* one box, with the message text shipped today and no buttons of its own (so the
  box keeps its single default button), and then
* the title, exactly.

The two file-dialog captions that share their words with two of the titles,
"Export project bundle" and "Import project bundle", are not message-box titles
and stay as they are.

The Tiled import and the timelapse open notices are also asserted here
(REQ-PSI-UI-004, REQ-PSI-UI-007).

Every test runs in the light and in the dark theme (the suite's autouse
``theme`` fixture). Files are written under pytest's ``tmp_path``.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import pytest
from PySide6.QtGui import QUndoCommand, QUndoStack
from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

import pixelart_creator
from pixelart_creator.data import timelapse_io as tio
from pixelart_creator.data.asset_cas import ContentAddressableStore
from pixelart_creator.data.asset_revision_store import (
    AssetRevisionStore,
    AssetRevisionStoreError,
)
from pixelart_creator.data.asset_storage import LocalBlobBackend
from pixelart_creator.data.project_io import ProjectIOError
from pixelart_creator.data.reference_board_io import ReferenceBoardIOError
from pixelart_creator.logic import timelapse as timelapse_logic
from pixelart_creator.logic.constants import MAX_REFERENCE_IMAGES
from pixelart_creator.logic.timelapse import TimelapseError
from pixelart_creator.ui import reference_board as reference_board_module
from pixelart_creator.ui import tilemap_io_actions
from pixelart_creator.ui import timelapse_controls as timelapse_module
from pixelart_creator.ui.asset_library_actions import Asset_Library_Session
from pixelart_creator.ui.asset_version_browser import Asset_Version_Browser
from pixelart_creator.ui.reference_board import Reference_Board
from pixelart_creator.ui.timelapse_controls import Timelapse_Controls

pytestmark = pytest.mark.timeout(120)

_INVALID = "A value was not valid for this operation."


@dataclass(frozen=True)
class _Box:
    """One message box as the handler asked for it."""

    kind: str
    title: str
    text: str
    extra: Tuple[Any, ...]


@pytest.fixture
def boxes(monkeypatch) -> List[_Box]:
    """Record every message box instead of showing it (nothing modal can block)."""
    seen: List[_Box] = []

    def _recorder(kind: str) -> Any:
        def _call(parent, title, text, *args, **kwargs):
            seen.append(_Box(kind, title, text, tuple(args) + tuple(kwargs.items())))
            return QMessageBox.StandardButton.Ok

        return staticmethod(_call)

    for kind in ("warning", "critical", "information", "question"):
        monkeypatch.setattr(QMessageBox, kind, _recorder(kind))

    def _exec(self: QMessageBox) -> int:
        seen.append(_Box("exec", self.windowTitle(), self.text(), ()))
        return int(QMessageBox.StandardButton.Cancel)

    monkeypatch.setattr(QMessageBox, "exec", _exec)
    return seen


@pytest.fixture
def parent_widget(qtbot) -> QWidget:
    widget = QWidget()
    qtbot.addWidget(widget)
    return widget


def _pick(monkeypatch, path: Path) -> None:
    """Make the next file dialogs answer ``path``, as if the user chose it."""
    answer = staticmethod(lambda *args, **kwargs: (str(path), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", answer)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", answer)


def _cas() -> ContentAddressableStore:
    return ContentAddressableStore(LocalBlobBackend())


class _Noop(QUndoCommand):
    def redo(self) -> None:
        pass

    def undo(self) -> None:
        pass


# --------------------------------------------------------------------------- #
# The places, one driver each. A driver returns the expected message text.     #
# --------------------------------------------------------------------------- #


@dataclass
class _Context:
    qtbot: Any
    monkeypatch: Any
    tmp_path: Path
    parent: QWidget
    make_document: Callable[..., Any]
    keep: List[Any]


def _import_asset_bundle_chosen(ctx: _Context) -> str:
    session = Asset_Library_Session()
    ctx.keep.append(session)
    session.bind_root(ctx.tmp_path / "library")
    session.bind_content_store(_cas())
    _pick(ctx.monkeypatch, ctx.tmp_path / "kit.pixbundle")
    session.import_library_artifact(ctx.parent)
    return (
        '"kit.pixbundle" is a project bundle, not a single asset. Use '
        '"Import project bundle…" instead.'
    )


def _import_asset_failure(ctx: _Context) -> str:
    session = Asset_Library_Session()
    ctx.keep.append(session)
    session.import_library_artifact(ctx.parent)
    return f"Could not import the asset:\n{_INVALID}"


def _export_asset_failure(ctx: _Context) -> str:
    session = Asset_Library_Session()
    ctx.keep.append(session)
    session.export_library_subset(["hero"], ctx.parent)
    return f"Could not export the asset:\n{_INVALID}"


def _export_bundle_failure(ctx: _Context) -> str:
    session = Asset_Library_Session()
    ctx.keep.append(session)
    session.export_project_bundle_to_file(ctx.make_document(8, 8), [], ctx.parent)
    return f"Could not export the project bundle:\n{_INVALID}"


def _import_bundle_failure(ctx: _Context) -> str:
    session = Asset_Library_Session()
    ctx.keep.append(session)
    session.import_project_bundle_from_file(ctx.tmp_path / "into", ctx.parent)
    return f"Could not import the project bundle:\n{_INVALID}"


def _registration_failure(ctx: _Context) -> str:
    session = Asset_Library_Session()
    ctx.keep.append(session)
    session.register_active_document(ctx.make_document(8, 8), parent=ctx.parent)
    return f"Could not register the asset:\n{_INVALID}"


def _version_browser(ctx: _Context) -> Tuple[Asset_Version_Browser, AssetRevisionStore]:
    store = AssetRevisionStore(_cas())
    for marker, blob in enumerate((b"first", b"second")):
        store.record("hero", blob, created_marker=marker, author="someone")
    browser = Asset_Version_Browser()
    ctx.qtbot.addWidget(browser)
    browser.set_store(store)
    browser.set_asset("hero")
    browser._tree.setCurrentItem(browser._tree.topLevelItem(0))
    return browser, store


def _raise_revision_error(*args: Any, **kwargs: Any) -> Any:
    raise AssetRevisionStoreError("planted fault")


def _version_inspect_failure(ctx: _Context) -> str:
    browser, store = _version_browser(ctx)
    ctx.monkeypatch.setattr(store, "fetch", _raise_revision_error)
    browser._inspect_button.click()
    return _INVALID


def _version_restore_fetch_failure(ctx: _Context) -> str:
    browser, store = _version_browser(ctx)
    ctx.monkeypatch.setattr(store, "fetch", _raise_revision_error)
    browser._restore_button.click()
    return _INVALID


def _version_restore_record_failure(ctx: _Context) -> str:
    browser, store = _version_browser(ctx)
    ctx.monkeypatch.setattr(store, "record", _raise_revision_error)
    browser._restore_button.click()
    return _INVALID


def _board(ctx: _Context) -> Reference_Board:
    board = Reference_Board()
    ctx.qtbot.addWidget(board)
    # qtbot holds the widget weakly; the context keeps it alive for the test.
    ctx.keep.append(board)
    return board


def _board_full(ctx: _Context) -> str:
    from PySide6.QtGui import QImage

    picture = ctx.tmp_path / "dot.png"
    image = QImage(2, 2, QImage.Format.Format_RGBA8888)
    image.fill(0xFF00FF00)
    assert image.save(str(picture))
    board = _board(ctx)
    for _ in range(MAX_REFERENCE_IMAGES):
        assert board.add_image(str(picture)) is not None
    assert board.add_image(str(picture)) is None
    return f"The board already holds the maximum of {MAX_REFERENCE_IMAGES} images."


def _board_bad_image(ctx: _Context) -> str:
    picture = ctx.tmp_path / "not-a-picture.png"
    picture.write_bytes(b"not a picture")
    assert _board(ctx).add_image(str(picture)) is None
    return f"The file could not be read as an image: {picture}"


def _board_save_failure(ctx: _Context) -> str:
    def _raise(*args: Any, **kwargs: Any) -> Any:
        raise ReferenceBoardIOError("planted fault")

    ctx.monkeypatch.setattr(reference_board_module, "save_board", _raise)
    _pick(ctx.monkeypatch, ctx.tmp_path / "board.pixboard")
    _board(ctx)._save_button.click()
    return _INVALID


def _board_open_failure(ctx: _Context) -> str:
    target = ctx.tmp_path / "board.pixboard"
    target.write_text("{ not json", encoding="utf-8")
    _pick(ctx.monkeypatch, target)
    _board(ctx)._load_button.click()
    return _INVALID


def _tiled_export_failure(ctx: _Context) -> str:
    def _raise(*args: Any, **kwargs: Any) -> Any:
        raise ProjectIOError("planted fault")

    ctx.monkeypatch.setattr(tilemap_io_actions, "write_tiled_json", _raise)
    _pick(ctx.monkeypatch, ctx.tmp_path / "map.tmj")
    assert tilemap_io_actions.export_tilemap_dialog(ctx.parent, object()) is None
    return f"Could not export the map:\n{_INVALID}"


def _tiled_import_failure(ctx: _Context) -> str:
    target = ctx.tmp_path / "map.tmj"
    target.write_text("{ not json", encoding="utf-8")
    _pick(ctx.monkeypatch, target)
    assert tilemap_io_actions.import_tilemap_dialog(ctx.parent) is None
    return f"Could not import the map:\n{_INVALID}"


def _controls(ctx: _Context, *, with_document: bool = True) -> Any:
    """Controls bound to a stack, holding one recorded frame, recording stopped."""
    controls = Timelapse_Controls()
    ctx.qtbot.addWidget(controls)
    stack = QUndoStack()
    document = ctx.make_document(8, 8)
    ctx.keep.extend([stack, document])
    if with_document:
        controls.bind_undo_stack(
            stack, document_getter=lambda: document, document_id="first"
        )
    else:
        controls.bind_undo_stack(stack)
    controls._record_button.setChecked(True)
    stack.push(_Noop())
    controls._record_button.setChecked(False)
    assert controls.frame_count() == 1
    return controls


def _recording_stopped(ctx: _Context) -> str:
    ctx.monkeypatch.setattr(timelapse_logic, "MAX_TIMELAPSE_FRAMES", 1)
    controls = _controls(ctx)
    controls._record_button.setChecked(True)
    ctx.keep[0].push(_Noop())
    return (
        "Recording was stopped because it reached the maximum number of frames. "
        "The frames already recorded are kept. Save this recording, or reset it "
        "to start a new one."
    )


def _different_document(ctx: _Context) -> str:
    controls = _controls(ctx)
    controls.bind_undo_stack(
        ctx.keep[0], document_getter=lambda: ctx.keep[1], document_id="second"
    )
    controls._record_button.setChecked(True)
    return (
        "This recording belongs to a different document. Switch to that document "
        "to resume it, or reset first to start a new one here."
    )


def _recording_save_unreconstructable(ctx: _Context) -> str:
    controls = _controls(ctx, with_document=False)
    _pick(ctx.monkeypatch, ctx.tmp_path / "rec.pixtimelapse")
    controls._save_button.click()
    return (
        "This recording could not be saved because a recorded state could not be "
        "reconstructed from the current history."
    )


def _recording_save_too_large(ctx: _Context) -> str:
    controls = _controls(ctx)
    ctx.monkeypatch.setattr(tio, "TIMELAPSE_PAYLOAD_MAX_BYTES", 10)
    _pick(ctx.monkeypatch, ctx.tmp_path / "rec.pixtimelapse")
    controls._save_button.click()
    return (
        "This recording was not saved because it is too large. Nothing was "
        "written. Discard some frames and try again."
    )


def _recording_save_failure(ctx: _Context) -> str:
    def _raise(*args: Any, **kwargs: Any) -> Any:
        raise tio.TimelapseIOError("planted fault")

    controls = _controls(ctx)
    ctx.monkeypatch.setattr(timelapse_module, "save_session_payload", _raise)
    _pick(ctx.monkeypatch, ctx.tmp_path / "rec.pixtimelapse")
    controls._save_button.click()
    return (
        "This recording could not be saved. The file could not be written, or its "
        "data could not be encoded."
    )


def _cannot_play(ctx: _Context) -> str:
    controls = Timelapse_Controls()
    ctx.qtbot.addWidget(controls)
    controls._play_button.setChecked(True)
    return "There is nothing recorded to play yet."


def _playback_failed(ctx: _Context) -> str:
    def _raise(*args: Any, **kwargs: Any) -> Any:
        raise TimelapseError("planted fault")

    controls = _controls(ctx)
    controls.set_renderer(_raise)
    controls._play_button.setChecked(True)
    return "This recording could not be replayed."


def _recording_open_failure(ctx: _Context) -> str:
    target = ctx.tmp_path / "rec.pixtimelapse"
    target.write_text("{ not json", encoding="utf-8")
    _pick(ctx.monkeypatch, target)
    controls = Timelapse_Controls()
    ctx.qtbot.addWidget(controls)
    controls._load_button.click()
    return (
        "This file could not be opened. It is missing, unreadable, or not a valid "
        "timelapse recording."
    )


#: ``(place, driver, kind of box, title)`` — one row per place.
_PLACES: Tuple[Tuple[str, Callable[[_Context], str], str, str], ...] = (
    (
        "asset-import-bundle-chosen",
        _import_asset_bundle_chosen,
        "warning",
        "Import Asset",
    ),
    ("asset-import-failure", _import_asset_failure, "warning", "Import Asset"),
    ("asset-export-failure", _export_asset_failure, "warning", "Export Asset"),
    (
        "bundle-export-failure",
        _export_bundle_failure,
        "warning",
        "Export Project Bundle",
    ),
    (
        "bundle-import-failure",
        _import_bundle_failure,
        "warning",
        "Import Project Bundle",
    ),
    ("asset-registration", _registration_failure, "warning", "Asset Registration"),
    ("version-inspect", _version_inspect_failure, "warning", "Version History"),
    (
        "version-restore-fetch",
        _version_restore_fetch_failure,
        "warning",
        "Version History",
    ),
    (
        "version-restore-record",
        _version_restore_record_failure,
        "warning",
        "Version History",
    ),
    ("board-full", _board_full, "warning", "Reference Board Full"),
    ("board-bad-image", _board_bad_image, "warning", "Cannot Load Image"),
    ("board-save", _board_save_failure, "warning", "Save Failed"),
    ("board-open", _board_open_failure, "warning", "Open Failed"),
    ("tiled-export", _tiled_export_failure, "warning", "Export Failed"),
    ("tiled-import", _tiled_import_failure, "warning", "Import Failed"),
    ("recording-stopped", _recording_stopped, "warning", "Recording Stopped"),
    ("different-document", _different_document, "information", "Different Document"),
    (
        "recording-save-unreconstructable",
        _recording_save_unreconstructable,
        "warning",
        "Save Failed",
    ),
    ("recording-save-too-large", _recording_save_too_large, "warning", "Save Failed"),
    ("recording-save-failure", _recording_save_failure, "warning", "Save Failed"),
    ("cannot-play", _cannot_play, "information", "Cannot Play"),
    ("playback-failed", _playback_failed, "warning", "Playback Failed"),
    ("recording-open", _recording_open_failure, "warning", "Open Failed"),
)


def test_the_table_of_places_is_complete():
    """Control: twenty-three places carry eighteen titles of their own context."""
    assert len(_PLACES) == 23
    assert len({place for place, *_ in _PLACES}) == 23


@pytest.mark.parametrize(
    ("driver", "kind", "title"),
    [row[1:] for row in _PLACES],
    ids=[row[0] for row in _PLACES],
)
def test_message_box_title_is_title_case(
    driver: Callable[[_Context], str],
    kind: str,
    title: str,
    qtbot,
    monkeypatch,
    tmp_path: Path,
    parent_widget: QWidget,
    make_document,
    boxes: List[_Box],
):
    """SC-PSI-N002-2: the box keeps its text and button, with a title-case title."""
    context = _Context(qtbot, monkeypatch, tmp_path, parent_widget, make_document, [])
    text = driver(context)

    assert [(box.kind, box.text, box.extra) for box in boxes] == [(kind, text, ())]
    assert boxes[0].title == title


@pytest.mark.parametrize(
    ("action", "dialog", "caption"),
    [
        (
            lambda session, ctx: session.export_project_bundle_to_file(
                ctx.make_document(8, 8), [], ctx.parent
            ),
            "getSaveFileName",
            "Export project bundle",
        ),
        (
            lambda session, ctx: session.import_project_bundle_from_file(
                ctx.tmp_path / "into", ctx.parent
            ),
            "getOpenFileName",
            "Import project bundle",
        ),
    ],
    ids=["export-bundle", "import-bundle"],
)
def test_bundle_file_dialog_caption_is_unchanged(
    action,
    dialog: str,
    caption: str,
    qtbot,
    monkeypatch,
    tmp_path: Path,
    parent_widget: QWidget,
    make_document,
    boxes: List[_Box],
):
    """REQ-PSI-NFR-002: the two captions are not message-box titles and do not move."""
    captions: List[str] = []

    def _cancelled(parent, shown_caption, *args, **kwargs):
        captions.append(shown_caption)
        return ("", "")

    monkeypatch.setattr(QFileDialog, dialog, staticmethod(_cancelled))
    session = Asset_Library_Session()
    session.bind_content_store(_cas())
    context = _Context(qtbot, monkeypatch, tmp_path, parent_widget, make_document, [])

    action(session, context)

    assert captions == [caption]
    assert boxes == []


# --------------------------------------------------------------------------- #
# No box of the five modules still carries a replaced title                    #
# --------------------------------------------------------------------------- #

_REPLACED_TITLES = frozenset(
    {
        "Import failed",
        "Open failed",
        "Import asset",
        "Export asset",
        "Export project bundle",
        "Import project bundle",
        "Asset registration",
        "Version history",
        "Reference board full",
        "Cannot load image",
        "Save failed",
        "Export failed",
        "Recording stopped",
        "Different document",
        "Cannot play",
        "Playback failed",
    }
)

_MODULES = (
    "tilemap_io_actions.py",
    "timelapse_controls.py",
    "asset_library_actions.py",
    "asset_version_browser.py",
    "reference_board.py",
)


def _box_titles(source: str) -> List[str]:
    """Return the literal words of the title of every message-box call."""
    titles: List[str] = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or len(node.args) < 2:
            continue
        function = node.func
        if not (
            isinstance(function, ast.Attribute)
            and function.attr in ("warning", "critical", "information", "question")
            and isinstance(function.value, ast.Name)
            and function.value.id == "QMessageBox"
        ):
            continue
        words = [
            part.value
            for part in ast.walk(node.args[1])
            if isinstance(part, ast.Constant) and isinstance(part.value, str)
        ]
        # ``translate(context, source)`` carries the context first.
        titles.append(words[-1] if words else "")
    return titles


def test_the_title_scan_sees_a_replaced_title():
    """Control: a planted call with an old title is read back by the scan."""
    planted = (
        'QMessageBox.warning(self, self.tr("Save failed"), "text")\n'
        'QMessageBox.information(p, QCoreApplication.translate("c", "Open failed"), '
        '"t")\n'
    )
    assert _box_titles(planted) == ["Save failed", "Open failed"]


def test_no_message_box_keeps_a_replaced_title():
    """REQ-PSI-NFR-002: the five modules show none of the replaced titles."""
    folder = Path(pixelart_creator.__file__).parent / "ui"
    found: Dict[str, List[str]] = {
        name: _box_titles((folder / name).read_text(encoding="utf-8"))
        for name in _MODULES
    }
    assert sum(len(titles) for titles in found.values()) >= 23, found
    left = {
        name: sorted(title for title in titles if title in _REPLACED_TITLES)
        for name, titles in found.items()
    }
    assert {name: titles for name, titles in left.items() if titles} == {}
