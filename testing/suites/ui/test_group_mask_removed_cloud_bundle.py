"""Group masks removed on opening, when the project is not opened from a file.

A project also reaches the window in four other ways: File > Open from Cloud, a
version picked in the cloud version history, an autosaved project recovered at
start, and Import Project Bundle. In each of them a group mask that does not
match the canvas size is left out, so the user must be told which groups lost
one, once, after the project's tab is shown, and the project is marked modified
with nothing to undo. Content whose group masks fit opens silently and
unmodified, and content refused for another reason shows the ordinary failure
notice of that way and nothing about groups. An opening that another one
replaces before it has ended says nothing about its groups. The job that opens a
project's latest version, which the window does not use, lists them as the other
jobs do.

The cloud is the in-memory fake adapter the product connects by default; no
network is used. A bundle is written by the product's exporter under pytest's
``tmp_path``. The damaged content, the message boxes and the window fixture are
those of the tests for a project opened from a file.

The tests run in the light and in the dark theme. The keyboard and
accessible-name checks of the notice are made where it is opened from a file.
"""

from __future__ import annotations

import json
import threading
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional, Tuple

import pytest
from PySide6.QtWidgets import QDialog, QFileDialog, QInputDialog, QMessageBox

from pixelart_creator.data import project_io as pio
from pixelart_creator.data.asset_cas import ContentAddressableStore
from pixelart_creator.data.asset_export import (
    BUNDLE_PROJECT_FILENAME,
    export_project_bundle,
)
from pixelart_creator.data.cloud import (
    FakeCloudAdapter,
    deserialize_project,
    serialize_project,
)
from pixelart_creator.logic.asset_catalog import AssetCatalog
from pixelart_creator.logic.document import Document
from pixelart_creator.ui import cloud_actions, failure_messages
from pixelart_creator.ui import recovery_prompt as recovery_module
from pixelart_creator.ui import version_history_browser as versions_module
from pixelart_creator.ui.main_window import _RECOVERY_PROJECT_ID, Main_Window
from testing.suites.ui import test_group_mask_removed_notice as from_file

# The message-box recorder and the window of the file-opening tests.
boxes = from_file.boxes
window = from_file.window

_OTHER_TWO = (
    "The masks of these 2 groups did not match the canvas size and were removed:"
    "\nH1\nH2"
)

_WAYS = ["open-from-cloud", "version-history", "recovery", "bundle"]

_TAB_TITLES = {
    "open-from-cloud": "Cloud Project",
    "version-history": "Cloud Project",
    "recovery": "Recovered",
    "bundle": "imported",
}


# --------------------------------------------------------------------------- #
# Content                                                                     #
# --------------------------------------------------------------------------- #


def _stale(groups: Tuple[str, ...] = ("G",)) -> Document:
    """The canvas resized from 8 x 6 to 4 x 3 with every group mask left behind."""
    return from_file._resized(from_file._original(groups), 4, 3)


def _fitting() -> Document:
    return from_file._original()


def _names_removed_from(blob: bytes) -> List[str]:
    """Which groups the loader strips from ``blob``: a check on the content built."""
    names: List[str] = []
    pio.deserialize(json.loads(blob), removed_group_masks=names)
    return names


# --------------------------------------------------------------------------- #
# The four ways                                                               #
# --------------------------------------------------------------------------- #


@dataclass
class _Run:
    """What one opening did, beyond the message boxes it showed."""

    escaped: List[BaseException]
    tabs_before: int


def _connect(window: Main_Window) -> Any:
    if not window._cloud_session.is_connected():
        window._cloud_connect_action.trigger()
    port = window._cloud_session.port()
    assert port is not None
    return port


def _wait_for_cloud(qtbot, window: Main_Window, start: Any, last_kind: str) -> None:
    """Run ``start``; wait until the operation of ``last_kind`` has ended."""
    ended: List[str] = []

    def note(kind: str, _result: object) -> None:
        ended.append(kind)

    controller = window._cloud_controller
    controller.operationSucceeded.connect(note)
    controller.operationFailed.connect(note)
    try:
        start()
        qtbot.waitUntil(lambda: last_kind in ended, timeout=5000)
        qtbot.waitUntil(lambda: not controller.is_busy(), timeout=5000)
    finally:
        controller.operationSucceeded.disconnect(note)
        controller.operationFailed.disconnect(note)


def _pick_version(monkeypatch, row: int) -> None:
    """Accept the version browser on the version in ``row`` (-1 is the latest)."""

    def accept(browser: Any) -> Any:
        tree = browser._tree
        index = row if row >= 0 else tree.topLevelItemCount() + row
        tree.setCurrentItem(tree.topLevelItem(index))
        browser.setResult(QDialog.DialogCode.Accepted)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(versions_module.Version_History_Browser, "exec", accept)


def _prepare_cloud(
    how: str,
    blob: bytes,
    qtbot,
    window: Main_Window,
    monkeypatch,
    project: str,
) -> Any:
    """Put ``blob`` where ``how`` reads it; return the action that opens it."""
    port = _connect(window)
    if how == "recovery":
        port.put_recovery(_RECOVERY_PROJECT_ID, blob)
        monkeypatch.setattr(
            recovery_module.Recovery_Prompt,
            "exec",
            lambda prompt: prompt.setResult(QDialog.DialogCode.Accepted),
        )
        return lambda: _wait_for_cloud(
            qtbot, window, window._maybe_prompt_recovery, "recover"
        )

    monkeypatch.setattr(
        QInputDialog, "getText", staticmethod(lambda *a, **k: (project, True))
    )
    chosen = port.put(project, blob)
    if how == "open-from-cloud":
        _pick_version(monkeypatch, -1)
        action = window._cloud_open_action
    else:
        # An older version is picked; the latest one is sound.
        port.put(project, serialize_project(_fitting()))
        assert port.get(project, chosen.version_id) == blob
        _pick_version(monkeypatch, 0)
        action = window._cloud_versions_action
    assert action.isEnabled()
    return lambda: _wait_for_cloud(qtbot, window, action.trigger, "restore")


def _prepare_bundle(
    document: Document, window: Main_Window, monkeypatch, tmp_path: Path
) -> Any:
    """Export ``document`` as a bundle; return the action that imports it."""
    bundle = export_project_bundle(
        document,
        [],
        AssetCatalog(),
        ContentAddressableStore(),
        tmp_path / "art.pixbundle",
    )
    target = tmp_path / "imported"
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        staticmethod(lambda *a, **k: (str(target), "")),
    )
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(bundle), "")),
    )
    return window._import_project_bundle_action.trigger


def _content_of(how: str, document: Document, tmp_path: Path) -> bytes:
    """The project bytes ``how`` hands to the loader."""
    if how != "bundle":
        return serialize_project(document)
    probe = export_project_bundle(
        document,
        [],
        AssetCatalog(),
        ContentAddressableStore(),
        tmp_path / "probe.pixbundle",
    )
    with zipfile.ZipFile(probe) as archive:
        return archive.read(BUNDLE_PROJECT_FILENAME)


def _open(
    how: str,
    document: Document,
    qtbot,
    window: Main_Window,
    boxes: Any,
    monkeypatch,
    tmp_path: Path,
    project: str = "art",
) -> _Run:
    if how == "bundle":
        start = _prepare_bundle(document, window, monkeypatch, tmp_path)
    else:
        start = _prepare_cloud(
            how,
            serialize_project(document),
            qtbot,
            window,
            monkeypatch,
            project,
        )
    tabs_before = window._tab_widget.count()
    return _Run(from_file._act(qtbot, boxes, start), tabs_before)


# --------------------------------------------------------------------------- #
# Assertions                                                                  #
# --------------------------------------------------------------------------- #


def _assert_project_on_screen(
    how: str, window: Main_Window, run: _Run, document: Document
) -> None:
    """One new tab holding the project, its group masks as the loader left them."""
    assert not run.escaped, f"an error left the open: {run.escaped!r}"
    assert window._tab_widget.count() == run.tabs_before + 1, "no project opened"
    assert from_file._tab_title(window) == _TAB_TITLES[how]
    opened = window.active_document()
    assert opened is not None
    assert (opened.width, opened.height) == (document.width, document.height)


def _group_masks(window: Main_Window) -> List[Optional[object]]:
    opened = window.active_document()
    assert opened is not None
    return [
        node.mask
        for frame in opened.frames
        for node in from_file._walk(frame.layers)
        if isinstance(node, from_file.LayerGroup)
    ]


# --------------------------------------------------------------------------- #
# Damaged content                                                             #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("how", _WAYS)
def test_the_user_is_told_once_after_the_project_is_shown(
    how: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """One "Group Mask Removed" box naming "G", over the project's own tab."""
    document = _stale()
    assert _names_removed_from(_content_of(how, document, tmp_path)) == ["G"]
    behind: List[Tuple[str, int]] = []

    def respond(box: QMessageBox, notice: Any) -> None:
        behind.append((from_file._tab_title(window), window.active_document().width))
        box.buttons()[0].click()

    boxes.respond = respond

    run = _open(how, document, qtbot, window, boxes, monkeypatch, tmp_path)

    _assert_project_on_screen(how, window, run, document)
    assert _group_masks(window) == [None]
    from_file._assert_shown_once(boxes, run.escaped, from_file._ONE)
    assert behind == [(_TAB_TITLES[how], 4)], "the notice came before the project"


@pytest.mark.parametrize("how", _WAYS)
def test_the_project_is_marked_modified_with_nothing_to_undo(
    how: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """What was opened differs from what is stored, and no step brings it back."""
    document = _stale()

    run = _open(how, document, qtbot, window, boxes, monkeypatch, tmp_path)

    _assert_project_on_screen(how, window, run, document)
    assert _group_masks(window) == [None]
    tab = window.active_tab()
    assert tab is not None
    assert not tab.stack.isClean(), "the project is not marked as modified"
    assert tab.stack.count() == 0, "there is something to undo"


def test_each_notice_names_the_groups_of_its_own_project(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """Two damaged cloud projects in turn: no name is carried to the second."""
    first = _open(
        "open-from-cloud",
        _stale(("G",)),
        qtbot,
        window,
        boxes,
        monkeypatch,
        tmp_path,
        project="first",
    )
    second = _open(
        "open-from-cloud",
        _stale(("H1", "H2")),
        qtbot,
        window,
        boxes,
        monkeypatch,
        tmp_path,
        project="second",
    )

    assert not first.escaped and not second.escaped
    assert window._tab_widget.count() == first.tabs_before + 2
    assert [(n.title, n.text) for n in boxes.seen] == [
        (from_file._TITLE, from_file._ONE),
        (from_file._TITLE, _OTHER_TWO),
    ]


# --------------------------------------------------------------------------- #
# Controls: nothing to say                                                    #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("how", _WAYS)
def test_fitting_group_masks_open_silently_and_unmodified(
    how: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """The same builder and the same way of opening, with nothing stale."""
    document = _fitting()
    assert _names_removed_from(_content_of(how, document, tmp_path)) == []

    run = _open(how, document, qtbot, window, boxes, monkeypatch, tmp_path)

    _assert_project_on_screen(how, window, run, document)
    assert boxes.titles == [], f"{boxes.seen!r}"
    (mask,) = _group_masks(window)
    assert mask is not None
    tab = window.active_tab()
    assert tab is not None
    assert tab.stack.isClean()
    assert tab.stack.count() == 0


@pytest.mark.parametrize("how", _WAYS)
def test_content_refused_for_a_layer_shows_the_failure_alone(
    how: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """A layer mask of the old size, beside a stale group mask: nothing opens."""
    document = from_file._layer_mask_of_the_old_size()
    content = _content_of(how, document, tmp_path)
    with pytest.raises(pio.ProjectIOError, match="bytes, expected") as refused:
        deserialize_project(content)

    run = _open(how, document, qtbot, window, boxes, monkeypatch, tmp_path)

    assert not run.escaped, f"{run.escaped!r}"
    assert window._tab_widget.count() == run.tabs_before, "a project was opened"
    (notice,) = boxes.seen
    if how == "bundle":
        # The title's capitals are another change's matter.
        assert notice.title.casefold() == "import project bundle"
        assert notice.text.startswith("Could not import the project bundle:\n")
    else:
        assert notice.title == "Cloud"
        kind = failure_messages.failure_kind(refused.value)
        assert notice.text == failure_messages.failure_text(kind)


# --------------------------------------------------------------------------- #
# A replaced opening, and the job the window does not use                     #
# --------------------------------------------------------------------------- #


def test_a_recovery_replaced_by_a_restore_says_nothing_about_its_groups(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
):
    """A damaged recovery is still loading when a sound version is restored."""
    damaged = serialize_project(_stale())
    sound = serialize_project(_fitting())
    assert _names_removed_from(damaged) == ["G"]
    port = _connect(window)
    port.put("art", sound)
    port.put_recovery(_RECOVERY_PROJECT_ID, damaged)
    monkeypatch.setattr(
        recovery_module.Recovery_Prompt,
        "exec",
        lambda prompt: prompt.setResult(QDialog.DialogCode.Accepted),
    )
    monkeypatch.setattr(
        QInputDialog, "getText", staticmethod(lambda *a, **k: ("art", True))
    )
    _pick_version(monkeypatch, -1)

    # The recovery is held inside its job until the restore has been asked for.
    loading = threading.Event()
    replaced = threading.Event()
    read_slot = port.get_recovery

    def held_in_the_job(project_id: str) -> Optional[bytes]:
        blob = read_slot(project_id)
        if threading.current_thread() is not threading.main_thread():
            loading.set()
            replaced.wait(5)
        return blob

    monkeypatch.setattr(port, "get_recovery", held_in_the_job)
    loaded: List[bytes] = []
    load = cloud_actions.deserialize_project

    def note_loaded(blob: bytes, **kwargs: Any) -> Document:
        document = load(blob, **kwargs)
        loaded.append(blob)
        return document

    monkeypatch.setattr(cloud_actions, "deserialize_project", note_loaded)

    def recover_then_restore() -> None:
        try:
            window._maybe_prompt_recovery()
            assert loading.wait(5), "the recovery never started"
            window._cloud_versions_action.trigger()
        finally:
            replaced.set()

    tabs_before = window._tab_widget.count()
    escaped = from_file._act(
        qtbot,
        boxes,
        lambda: _wait_for_cloud(qtbot, window, recover_then_restore, "restore"),
    )

    assert loaded == [damaged, sound], "the replaced recovery was not loaded"
    assert boxes.titles == [], f"{boxes.seen!r}"
    run = _Run(escaped, tabs_before)
    _assert_project_on_screen("version-history", window, run, _fitting())
    tab = window.active_tab()
    assert tab is not None
    assert tab.stack.isClean(), "the project is marked as modified"
    assert tab.stack.count() == 0


def test_the_job_for_the_latest_version_lists_the_groups_it_removed():
    """The latest of two versions is the damaged one; its group is listed."""
    port = FakeCloudAdapter(connected=True)
    port.put("art", serialize_project(_fitting()))
    port.put("art", serialize_project(_stale()))
    names: List[str] = []

    job = cloud_actions.make_latest_open_job(port, "art", removed_group_masks=names)
    opened = job(threading.Event())

    assert (opened.width, opened.height) == (4, 3)
    assert names == ["G"]
