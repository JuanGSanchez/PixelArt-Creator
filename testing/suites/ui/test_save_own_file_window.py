"""Save writes to the project's own file, and says when it wrote it again.

Each situation is driven through the window's own actions:

* Save on a project that has a file writes to it and asks nothing; a project
  without one (new, from the cloud, recovered, imported) gets the file chooser
  once, and the file chosen there is its file from then on;
* a failed or cancelled save leaves the project's file and its tab's name as
  they were, and a file named in other letter case is written in lower case;
* Save As under a name that differs from the stored one in letter case only
  asks nothing where the two are one file, and the tab and the folder show the
  name as typed;
* a project file that was renamed, moved or deleted is written again under the
  same name, and an information message says so once;
* a project file holds one line, the main line or one branch: when it holds
  another line than the one on screen, or another tab has saved to it since,
  Save opens the chooser instead of writing.

Every message box is a real box, answered by a timer with a watchdog. The Save
chooser is replaced by a recorder, so a chooser that opens where none should is
a failure. The cloud is the in-memory fake adapter the product connects by
default. All files are written under pytest's ``tmp_path``.

Three situations depend on whether the file system tells "art.PIXPROJ" and
"art.pixproj" apart. A probe in the test's own folder finds out, and the same
test body then runs with real files or with a simulation: the opened file is
moved to a stand-in name and questions about its own name are answered from
there, while the save itself writes a real file. Where names are not told apart,
this shows the window's decisions and not the system's behaviour.

The tests run in the light and in the dark theme.
"""

from __future__ import annotations

import builtins
import contextlib
import functools
import io
import os
import shutil
import stat
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

import numpy as np
import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from pixelart_creator.data import project_io as pio
from pixelart_creator.data.cloud import serialize_project
from pixelart_creator.ui.main_window import _RECOVERY_PROJECT_ID, Main_Window
from pixelart_creator.ui.theme import DEFAULT_STYLE, apply_theme
from testing.suites.ui import test_group_mask_removed_cloud_bundle as cloud
from testing.suites.ui import test_group_mask_removed_notice as from_file
from testing.suites.ui import test_mask_paint_on_branch as branches
from testing.suites.ui import test_save_integrity_window as base
from testing.suites.ui._ui_helpers import prepare_for_click, real_click_pixel

# The message-box recorder, the window and the letter-case fixture of the tests
# for a failed save and the replace prompt.
boxes = base.boxes
window = base.window
case_sensitive_names = base.case_sensitive_names

_SAVE_FAILED = "Save Failed"
_REPLACE_TITLE = "Replace File?"
_UNSAVED = "Unsaved Changes"
_AGAIN_TITLE = "File Saved Again"
_AGAIN_TEXT = (
    "{} had been renamed, moved or deleted, so the project was saved again in "
    "the same folder."
)
_DENIED = "Access to the file or folder was denied."
_NOT_FOUND = "The file or folder could not be found."

_GREEN = (30, 190, 60, 255)
_RED = (230, 30, 30, 255)
_BLUE = (40, 90, 220, 255)


# --------------------------------------------------------------------------- #
# The Save chooser and what was written                                       #
# --------------------------------------------------------------------------- #


class _Chooser:
    """The Save chooser: count its openings and give the user's answer.

    ``answer`` is the path the user picks, ``None`` for Cancel. ``on_open`` runs
    while the chooser is on screen.
    """

    def __init__(self, monkeypatch, answer: Optional[Path] = None) -> None:
        self.calls = 0
        self.answer = answer
        self.on_open: Optional[Callable[[], None]] = None
        monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(self._pick))

    def _pick(self, *args: Any, **kwargs: Any) -> Tuple[str, str]:
        self.calls += 1
        if self.on_open is not None:
            self.on_open()
        return ("" if self.answer is None else str(self.answer)), ""


def _save(qtbot, boxes, window: Main_Window) -> List[BaseException]:
    return base._act(qtbot, boxes, window._save_action.trigger)


def _save_as(qtbot, boxes, window: Main_Window) -> List[BaseException]:
    return base._act(qtbot, boxes, window._save_as_action.trigger)


def _drop(qtbot, boxes, window: Main_Window, path: Path) -> List[BaseException]:
    return base._act(qtbot, boxes, lambda: base._drop_on(window, path))


def _change(window: Main_Window, x: int = 8) -> None:
    """Paint the pixel ``(x, 8)`` of the open project and mark it modified."""
    base._change(window)  # marks the project modified and paints (8, 8)
    document = window.active_document()
    assert document is not None
    document.frames[0].layers[0].buffer.set_pixel(x, 8, _GREEN)


def _painted(path: Path) -> List[int]:
    """Which of the pixels (8, 8) and (9, 8) the saved project has painted."""
    buffer = pio.load_project(path).frames[0].layers[0].buffer
    return [x for x in (8, 9) if buffer.get_pixel(x, 8) == _GREEN]


def _project_files(root: Path) -> Dict[str, bytes]:
    """Every project file below ``root``, temporary files of a save included."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".pixproj" in path.name.lower()
    }


def _names_in(folder: Path) -> List[str]:
    """The directory entries of ``folder``, in the letter case they are stored."""
    return sorted(os.listdir(folder))


def _empty_folder(root: Path, name: str = "chosen") -> Path:
    folder = root / name
    folder.mkdir()
    return folder


def _open_changed(window: Main_Window, path: Path) -> Path:
    """Write a project at ``path``, open it and change it."""
    base._write_project(path, _RED)
    base._open(window, path)
    _change(window)
    return path


# --------------------------------------------------------------------------- #
# Save on a project that has a file, and one that has none                    #
# --------------------------------------------------------------------------- #


def test_save_writes_to_the_open_file_without_asking(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """No chooser, no prompt; the one file holds the change; not modified."""
    art = _open_changed(window, tmp_path / "art.pixproj")
    chooser = _Chooser(monkeypatch)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(art) == [8]
    assert list(_project_files(tmp_path)) == ["art.pixproj"]
    assert base._current_title(window) == "art.pixproj"
    assert not base._modified(window)


def test_the_first_save_asks_for_a_name_and_the_next_does_not(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """A new project: chooser once, the tab takes the name, then no chooser."""
    new = _empty_folder(tmp_path) / "new.pixproj"
    _change(window)
    chooser = _Chooser(monkeypatch, new)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 1
    assert not escaped, f"{escaped!r}"
    assert _painted(new) == [8]
    assert base._current_title(window) == "new.pixproj"
    assert not base._modified(window)

    _change(window, 9)
    chooser.answer = None
    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 1, "the file chooser opened for the second save"
    assert not escaped, f"{escaped!r}"
    assert _painted(new) == [8, 9]
    assert boxes.titles == [], f"{boxes.seen!r}"


def test_save_as_asks_for_a_name_and_later_saves_go_to_the_new_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The copy is the project's file from then on; the original stays."""
    art = _open_changed(window, tmp_path / "art.pixproj")
    before = art.read_bytes()
    copy = _empty_folder(tmp_path) / "copy.pixproj"
    chooser = _Chooser(monkeypatch, copy)

    escaped = _save_as(qtbot, boxes, window)

    assert chooser.calls == 1
    assert not escaped, f"{escaped!r}"
    assert _painted(copy) == [8]
    assert art.read_bytes() == before
    assert base._current_title(window) == "copy.pixproj"

    _change(window, 9)
    chooser.answer = None
    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 1, "the file chooser opened for Save"
    assert not escaped, f"{escaped!r}"
    assert _painted(copy) == [8, 9]
    assert art.read_bytes() == before
    assert boxes.titles == [], f"{boxes.seen!r}"


def test_after_a_failed_save_the_project_keeps_its_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """Read-only: "Save Failed", no chooser; writable again, Save writes it."""
    art = _open_changed(window, tmp_path / "art.pixproj")
    before = art.read_bytes()
    chooser = _Chooser(monkeypatch)

    with base._read_only(art):
        escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; {escaped!r}"
    assert boxes.seen[0].text == base._save_failed_text("art.pixproj", _DENIED)
    assert not escaped, f"{escaped!r}"
    assert art.read_bytes() == before
    assert base._current_title(window) == "art.pixproj"
    assert base._modified(window)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(art) == [8]
    assert not base._modified(window)


def test_after_a_failed_first_save_the_project_still_has_no_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The notice names the file chosen; the next Save asks again."""
    target = tmp_path / "no-such-folder" / "new.pixproj"
    _change(window)
    title = base._current_title(window)
    chooser = _Chooser(monkeypatch, target)

    escaped = _save(qtbot, boxes, window)

    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; {escaped!r}"
    assert boxes.seen[0].text.split("\n")[0] == "Could not save new.pixproj:"
    assert not escaped, f"{escaped!r}"
    assert not target.exists()
    assert base._current_title(window) == title
    assert base._modified(window)

    chooser.answer = None
    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 2, "the file chooser did not open again"
    assert not escaped, f"{escaped!r}"


def test_after_a_failed_save_as_save_writes_to_the_previous_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The failed copy is never written; Save goes to the original."""
    art = _open_changed(window, tmp_path / "art.pixproj")
    chooser = _Chooser(monkeypatch, tmp_path / "no-such-folder" / "copy.pixproj")
    # The situation before Save: the Save As did not complete. What it shows is
    # the subject of the failed-save tests.
    _save_as(qtbot, boxes, window)
    assert chooser.calls == 1
    assert base._modified(window)
    assert base._current_title(window) == "art.pixproj"
    shown = list(boxes.titles)
    chooser.answer = None

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 1, "the file chooser opened for Save"
    assert not escaped, f"{escaped!r}"
    assert boxes.titles == shown, f"{boxes.seen!r}"
    assert _painted(art) == [8]
    assert list(_project_files(tmp_path)) == ["art.pixproj"]
    assert not base._modified(window)


# --------------------------------------------------------------------------- #
# The save offered when a project is dropped                                  #
# --------------------------------------------------------------------------- #


def test_the_save_before_a_dropped_project_writes_to_the_open_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """No chooser; the open file holds the change; then the drop opens."""
    opened = _open_changed(window, tmp_path / "open.pixproj")
    dropped = base._write_project(tmp_path / "dropped.pixproj", _BLUE)
    chooser = _Chooser(monkeypatch)

    escaped = _drop(qtbot, boxes, window, dropped)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_UNSAVED], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(opened) == [8]
    assert base._current_title(window) == "dropped.pixproj"


def test_the_save_before_a_dropped_project_asks_if_there_is_no_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """A new project: the chooser, the file written, then the drop opens."""
    new = _empty_folder(tmp_path) / "new.pixproj"
    dropped = base._write_project(tmp_path / "dropped.pixproj", _BLUE)
    _change(window)
    chooser = _Chooser(monkeypatch, new)

    escaped = _drop(qtbot, boxes, window, dropped)

    assert chooser.calls == 1
    assert boxes.titles == [_UNSAVED], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(new) == [8]
    assert base._current_title(window) == "dropped.pixproj"


def test_a_failed_first_save_before_a_dropped_project_names_the_chosen_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """ "Save Failed" alone; nothing opens; the project still has no file."""
    dropped = base._write_project(tmp_path / "dropped.pixproj", _BLUE)
    target = tmp_path / "no-such-folder" / "new.pixproj"
    _change(window)
    tabs = base._tab_titles(window)
    document = window.active_document()
    chooser = _Chooser(monkeypatch, target)

    escaped = _drop(qtbot, boxes, window, dropped)

    assert boxes.titles == [_UNSAVED, _SAVE_FAILED], f"{boxes.seen!r}; {escaped!r}"
    assert boxes.seen[1].text.split("\n")[0] == "Could not save new.pixproj:"
    assert not escaped, f"{escaped!r}"
    assert base._tab_titles(window) == tabs, "the dropped project was opened"
    assert window.active_document() is document
    assert not target.exists()
    assert base._modified(window)

    chooser.answer = None
    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 2, "the project was given a file by the failed save"
    assert not escaped, f"{escaped!r}"


def test_save_replaces_the_original_of_a_project_opened_without_a_group_mask(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """No dialog at all, and the stored mask of the group is gone."""
    art, stored = from_file._stale_file(tmp_path / "art.pixproj")
    before = art.read_bytes()
    removed: List[str] = []
    pio.load_project(art, removed_group_masks=removed)
    assert removed == ["G"], "set-up: the stored file has no mask to lose"
    base._open(window, art)
    qtbot.wait(60)
    boxes.seen.clear()  # whatever the opening said is closed
    chooser = _Chooser(monkeypatch)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert art.read_bytes() != before
    removed.clear()
    saved = pio.load_project(art, removed_group_masks=removed)
    assert removed == [], "a group mask of the wrong size is still stored"
    assert (saved.width, saved.height) == (stored.width, stored.height)
    groups = [
        node
        for node in from_file._walk(saved.frames[0].layers)
        if isinstance(node, from_file.LayerGroup)
    ]
    assert [(group.name, group.mask) for group in groups] == [("G", None)]
    assert list(_project_files(tmp_path)) == ["art.pixproj"]


# --------------------------------------------------------------------------- #
# A project not opened from a project file                                    #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("how", cloud._WAYS)
def test_a_project_not_opened_from_a_file_has_none_until_it_is_saved(
    how: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """Cloud, version history, recovery, bundle: chooser first, then none."""
    document = base._project(_RED)
    if how == "bundle":
        start = cloud._prepare_bundle(document, window, monkeypatch, tmp_path)
    else:
        start = cloud._prepare_cloud(
            how, serialize_project(document), qtbot, window, monkeypatch, "art"
        )
    tabs = window._tab_widget.count()
    escaped = base._act(qtbot, boxes, start)
    assert not escaped, f"{escaped!r}"
    assert window._tab_widget.count() == tabs + 1, "set-up: nothing opened"
    new = _empty_folder(tmp_path) / "new.pixproj"
    _change(window)
    before = _project_files(tmp_path)
    while_asking: List[Dict[str, bytes]] = []
    chooser = _Chooser(monkeypatch, new)
    chooser.on_open = lambda: while_asking.append(_project_files(tmp_path))

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 1, "the file chooser did not open"
    assert while_asking == [before], "something was written before the answer"
    assert not escaped, f"{escaped!r}"
    assert _painted(new) == [8]
    assert base._current_title(window) == "new.pixproj"

    _change(window, 9)
    chooser.answer = None
    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 1, "the file chooser opened for the second save"
    assert not escaped, f"{escaped!r}"
    assert _painted(new) == [8, 9]
    assert boxes.titles == [], f"{boxes.seen!r}"


def test_saving_a_recovered_project_keeps_the_file_saved_before_the_crash(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    theme: str,
    tmp_path: Path,
):
    """Saved, changed, autosaved, ended, recovered: the old file is untouched.

    The fake cloud lives in memory, so the recovery slot the first window wrote
    is carried by the test into the cloud of the second one.
    """
    art = _open_changed(window, tmp_path / "art.pixproj")
    before = art.read_bytes()
    port = cloud._connect(window)
    cloud._wait_for_cloud(qtbot, window, window._on_autosave_tick, "autosave")
    slot = port.get_recovery(_RECOVERY_PROJECT_ID)
    assert slot is not None, "set-up: nothing was autosaved"
    window.close()

    second = Main_Window()
    qtbot.addWidget(second)
    apply_theme(QApplication.instance(), theme, DEFAULT_STYLE)
    start = cloud._prepare_cloud("recovery", slot, qtbot, second, monkeypatch, "art")
    escaped = base._act(qtbot, boxes, start)
    assert not escaped, f"{escaped!r}"
    assert base._current_title(second) == "Recovered"
    recovered = _empty_folder(tmp_path) / "recovered.pixproj"
    chooser = _Chooser(monkeypatch, recovered)

    escaped = _save(qtbot, boxes, second)

    assert chooser.calls == 1, "the file chooser did not open"
    assert not escaped, f"{escaped!r}"
    assert _painted(recovered) == [8]
    assert art.read_bytes() == before
    assert boxes.titles == [], f"{boxes.seen!r}"


# --------------------------------------------------------------------------- #
# The extension in other letter case                                          #
# --------------------------------------------------------------------------- #


def _tells_case_apart(folder: Path) -> bool:
    """Whether the file system of ``folder`` holds "X.PIXPROJ" and "X.pixproj"."""
    probe = folder / "probe.PIXPROJ"
    probe.write_bytes(b"x")
    try:
        return not (folder / "probe.pixproj").exists()
    finally:
        probe.unlink()


def _answer_from(monkeypatch, named: Path, kept: Path) -> None:
    """Answer questions about the path ``named`` from the file ``kept``."""
    folder = os.path.normcase(os.path.abspath(named.parent))

    def redirected(path: Any) -> Any:
        if not isinstance(path, (str, os.PathLike)):
            return path
        text = os.fspath(path)
        if not isinstance(text, str) or os.path.basename(text) != named.name:
            return path
        parent = os.path.dirname(os.path.abspath(text))
        return str(kept) if os.path.normcase(parent) == folder else path

    def question(real: Callable[..., Any]) -> Callable[..., Any]:
        def call(path: Any, *args: Any, **kwargs: Any) -> Any:
            return real(redirected(path), *args, **kwargs)

        return call

    for name in ("exists", "isfile", "lexists"):
        monkeypatch.setattr(os.path, name, question(getattr(os.path, name)))
    for name in ("stat", "lstat", "access"):
        monkeypatch.setattr(os, name, question(getattr(os, name)))

    real_realpath = os.path.realpath

    def realpath(path: Any, *args: Any, **kwargs: Any) -> Any:
        if redirected(path) != path:
            return os.path.abspath(path)  # the name as it is, not another one
        return real_realpath(path, *args, **kwargs)

    monkeypatch.setattr(os.path, "realpath", realpath)


@dataclass
class _Upper:
    """A project opened from "art.PIXPROJ", with real files or simulated."""

    named: Path  # the path the project was opened from
    kept: Path  # where the bytes of that file are
    real: bool  # whether the system itself tells the two names apart


def _open_upper(window: Main_Window, monkeypatch, folder: Path, real: bool) -> _Upper:
    """Open "art.PIXPROJ" in ``folder``, with no "art.pixproj" beside it."""
    named = folder / "art.PIXPROJ"
    lower = base._write_project(folder / "art.pixproj", _RED)
    os.rename(lower, named)
    assert _names_in(folder) == ["art.PIXPROJ"]
    base._open(window, named)
    assert base._current_title(window) == "art.PIXPROJ"
    if real:
        return _Upper(named, named, True)
    kept = folder / "art.stand-in"
    os.rename(named, kept)
    _answer_from(monkeypatch, named, kept)
    return _Upper(named, kept, False)


def test_the_two_letter_cases_are_two_files_for_these_tests(
    monkeypatch, record_property, tmp_path: Path
):
    """Control: "art.PIXPROJ" is there, apart from "art.pixproj", with bytes."""
    real = _tells_case_apart(tmp_path)
    kind = "real files" if real else "simulated"
    record_property("letter_case", kind)
    warnings.warn(f'"art.PIXPROJ" beside "art.pixproj": {kind}', stacklevel=1)
    folder = _empty_folder(tmp_path, "work")
    named = folder / "art.PIXPROJ"
    named.write_bytes(b"upper")
    if not real:
        kept = folder / "art.stand-in"
        os.rename(named, kept)
        _answer_from(monkeypatch, named, kept)
    lower = folder / "art.pixproj"

    assert named.exists() and named.stat().st_size == 5
    assert not lower.exists()
    lower.write_bytes(b"lower-case")
    assert not os.path.samefile(named, lower)
    assert named.stat().st_size == 5 and lower.stat().st_size == 10
    assert named.resolve().name == "art.PIXPROJ"


def test_save_on_an_upper_case_name_writes_the_lower_case_one(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    record_property,
    tmp_path: Path,
):
    """Two names apart, only "art.PIXPROJ" there: nothing is asked or said."""
    real = _tells_case_apart(tmp_path)
    record_property("letter_case", "real files" if real else "simulated")
    folder = _empty_folder(tmp_path, "work")
    upper = _open_upper(window, monkeypatch, folder, real)
    before = upper.kept.read_bytes()
    _change(window)
    chooser = _Chooser(monkeypatch)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    lower = folder / "art.pixproj"
    assert "art.pixproj" in _names_in(folder), f"{_names_in(folder)!r}"
    assert _painted(lower) == [8]
    assert base._current_title(window) == "art.pixproj"
    assert upper.kept.read_bytes() == before

    _change(window, 9)
    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(lower) == [8, 9]
    assert upper.kept.read_bytes() == before


def test_save_asks_before_it_replaces_another_lower_case_file(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    record_property,
    tmp_path: Path,
):
    """Two different projects: "Replace File?"; Cancel keeps both, then Replace."""
    real = _tells_case_apart(tmp_path)
    record_property("letter_case", "real files" if real else "simulated")
    folder = _empty_folder(tmp_path, "work")
    upper = _open_upper(window, monkeypatch, folder, real)
    lower = base._write_project(folder / "art.pixproj", _BLUE)
    upper_before, lower_before = upper.kept.read_bytes(), lower.read_bytes()
    assert upper_before != lower_before
    _change(window)
    chooser = _Chooser(monkeypatch)
    answers = ["Cancel", "Replace"]
    at_prompt: List[Tuple[bytes, bytes]] = []

    def respond(box: QMessageBox, notice: Any) -> None:
        at_prompt.append((upper.kept.read_bytes(), lower.read_bytes()))
        base._click(box, answers.pop(0))

    boxes.respond = respond

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_REPLACE_TITLE], f"{boxes.seen!r}; {escaped!r}"
    assert boxes.seen[0].text == (
        "The project will be saved as art.pixproj, which already exists. "
        "Do you want to replace it?"
    )
    assert boxes.seen[0].buttons == ("Cancel", "Replace")
    assert at_prompt == [(upper_before, lower_before)], "written before the answer"
    assert not escaped, f"{escaped!r}"
    assert (upper.kept.read_bytes(), lower.read_bytes()) == (
        upper_before,
        lower_before,
    )
    assert base._current_title(window) == "art.PIXPROJ"
    assert base._modified(window)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_REPLACE_TITLE, _REPLACE_TITLE], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(lower) == [8]
    assert lower.read_bytes() != lower_before
    assert base._current_title(window) == "art.pixproj"
    assert upper.kept.read_bytes() == upper_before


def test_where_the_two_names_are_one_file_save_asks_nothing(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    record_property,
    tmp_path: Path,
):
    """No chooser, prompt or message; the file is written and named lower case.

    Where the system tells the names apart, a hard link gives both names to one
    file, and the number of files in the folder is not asserted.
    """
    linked = _tells_case_apart(tmp_path)
    record_property("letter_case", "hard link" if linked else "real file")
    folder = _empty_folder(tmp_path, "work")
    named = folder / "art.PIXPROJ"
    lower = base._write_project(folder / "art.pixproj", _RED)
    os.rename(lower, named)
    if linked:
        os.link(named, lower)
    assert os.path.samefile(named, lower), "set-up: two files, not one"
    base._open(window, named)
    _change(window)
    chooser = _Chooser(monkeypatch)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(lower) == [8]
    if not linked:
        assert _names_in(folder) == ["art.pixproj"]
    assert base._current_title(window) == "art.pixproj"


def test_save_as_in_other_letter_case_shows_the_name_as_typed(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    record_property,
    tmp_path: Path,
):
    """Save As "ART.pixproj" over "art.pixproj": folder and tab show what was typed.

    The open project is another one than the stored one. Where the system does
    not tell the names apart, no prompt or message is shown and the folder lists
    the one file as "ART.pixproj". Where it does, a hard link gives both names
    to one file, and the folder's listing is not asserted.
    """
    linked = _tells_case_apart(tmp_path)
    record_property("letter_case", "hard link" if linked else "real file")
    folder = _empty_folder(tmp_path, "work")
    stored = base._write_project(folder / "art.pixproj", _RED)
    typed = folder / "ART.pixproj"
    if linked:
        os.link(stored, typed)
    else:
        assert _names_in(folder) == ["art.pixproj"]
    assert os.path.samefile(stored, typed), "set-up: two files, not one"
    _change(window)
    assert not _holds_what_is_on_screen(typed, window), "set-up: the same project"
    chooser = _Chooser(monkeypatch, typed)

    escaped = _save_as(qtbot, boxes, window)

    assert chooser.calls == 1, f"the file chooser opened {chooser.calls} times"
    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(typed) == [8]
    assert _holds_what_is_on_screen(typed, window)
    assert base._current_title(window) == "ART.pixproj"
    if not linked:
        assert _names_in(folder) == ["ART.pixproj"]


# --------------------------------------------------------------------------- #
# The project's file is gone                                                  #
# --------------------------------------------------------------------------- #


def _assert_saved_again(boxes, name: str, at: int = 0) -> None:
    notice = boxes.seen[at]
    assert notice.title == _AGAIN_TITLE
    assert notice.text == _AGAIN_TEXT.format(name)
    assert notice.buttons == ("OK",)


def _press_tab_to_the_button(qtbot, box: QMessageBox, theme: str) -> None:
    """Name and focus indicator; Tab reaches "OK" and Space closes the box."""
    base._check_buttons(qtbot, box, theme)
    (button,) = box.buttons()
    assert button.focusPolicy() & Qt.FocusPolicy.TabFocus
    box.activateWindow()
    QTest.keyClick(box, Qt.Key.Key_Tab)
    assert QApplication.focusWidget() is button, "Tab does not reach the button"
    QTest.keyClick(button, Qt.Key.Key_Space)


@pytest.mark.parametrize("how", ["ok", *from_file._ESCAPE_WAYS, "close", "keyboard"])
def test_save_writes_a_deleted_project_file_again_and_says_so(
    how: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    theme: str,
    tmp_path: Path,
):
    """One information message, after the save; every way out ends the same.

    "delayed-escape" is Escape answered by a click that comes after the key.
    """
    art = _open_changed(window, tmp_path / "art.pixproj")
    art.unlink()
    chooser = _Chooser(monkeypatch)
    shown: List[Tuple[Any, ...]] = []
    closed: List[bool] = []
    delayed = how == "delayed-escape"
    later = from_file._answer_escape_later(monkeypatch) if delayed else []

    def respond(box: QMessageBox, notice: Any) -> None:
        shown.append(
            (
                box.icon(),
                art.exists() and _painted(art),
                base._current_title(window),
                base._modified(window),
            )
        )
        if how == "ok":
            (button,) = box.buttons()
            QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        elif how in from_file._ESCAPE_WAYS:
            from_file._press_escape(qtbot, box)
        elif how == "close":
            box.close()
        else:
            _press_tab_to_the_button(qtbot, box, theme)
        closed.append(not box.isVisible())

    boxes.respond = respond

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_AGAIN_TITLE], f"{boxes.seen!r}; {escaped!r}"
    _assert_saved_again(boxes, "art.pixproj")
    assert shown == [(QMessageBox.Icon.Information, [8], "art.pixproj", False)]
    assert closed == [True], f"{how} did not close the message"
    assert len(later) == int(delayed), "Escape was not answered by a later click"
    assert not escaped, f"{escaped!r}"
    assert _painted(art) == [8]
    assert base._current_title(window) == "art.pixproj"
    assert not base._modified(window)

    boxes.respond = None
    _change(window, 9)
    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_AGAIN_TITLE], "the message was shown again"
    assert not escaped, f"{escaped!r}"
    assert _painted(art) == [8, 9]


def test_a_renamed_project_file_is_left_alone_and_the_name_written_again(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The old name is written; the renamed copy keeps its bytes."""
    art = _open_changed(window, tmp_path / "art.pixproj")
    old = tmp_path / "old.pixproj"
    art.rename(old)
    before = old.read_bytes()
    chooser = _Chooser(monkeypatch)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_AGAIN_TITLE], f"{boxes.seen!r}; {escaped!r}"
    _assert_saved_again(boxes, "art.pixproj")
    assert not escaped, f"{escaped!r}"
    assert _painted(art) == [8]
    assert old.read_bytes() == before


def _assert_save_failed_alone(
    window: Main_Window, boxes, escaped: List[BaseException], art: Path
) -> None:
    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; {escaped!r}"
    assert boxes.seen[0].text.split("\n")[0] == "Could not save art.pixproj:"
    assert not escaped, f"{escaped!r}"
    assert not art.exists()
    assert base._current_title(window) == "art.pixproj"
    assert base._modified(window)


def test_when_the_folder_is_gone_too_the_save_fails(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """ "Save Failed" alone; the folder is not made again."""
    folder = _empty_folder(tmp_path, "work")
    art = _open_changed(window, folder / "art.pixproj")
    shutil.rmtree(folder)
    chooser = _Chooser(monkeypatch)

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    _assert_save_failed_alone(window, boxes, escaped, art)
    assert boxes.seen[0].text == base._save_failed_text("art.pixproj", _NOT_FOUND)
    assert not folder.exists()


def _system_refuses_new_files(folder: Path) -> bool:
    """Whether making ``folder`` read-only keeps a new file out of it."""
    mode = stat.S_IMODE(folder.stat().st_mode)
    os.chmod(folder, stat.S_IRUSR | stat.S_IXUSR)
    probe = folder / "probe"
    try:
        probe.write_bytes(b"x")
    except PermissionError:
        return True
    else:
        probe.unlink()
        return False
    finally:
        os.chmod(folder, mode)


@contextlib.contextmanager
def _read_only_folder(folder: Path, monkeypatch) -> Iterator[str]:
    """No file can be created in or renamed into ``folder``.

    The read-only mode where the system honours it for a folder; elsewhere the
    calls that would create a file there are refused.
    """
    if _system_refuses_new_files(folder):
        mode = stat.S_IMODE(folder.stat().st_mode)
        os.chmod(folder, stat.S_IRUSR | stat.S_IXUSR)
        try:
            yield "real"
        finally:
            os.chmod(folder, mode)
        return

    inside = os.path.normcase(os.path.abspath(folder))

    def refuse_in_folder(path: Any) -> None:
        if isinstance(path, (str, os.PathLike)):
            parent = os.path.dirname(os.path.abspath(os.fspath(path)))
            if os.path.normcase(parent) == inside:
                raise PermissionError(13, "Permission denied", os.fspath(path))

    real_open, real_os_open = builtins.open, os.open
    real_replace, real_rename = os.replace, os.rename

    def guarded_open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if set("wxa+") & set(mode):
            refuse_in_folder(file)
        return real_open(file, mode, *args, **kwargs)

    def guarded_os_open(path: Any, flags: int, *args: Any, **kwargs: Any) -> Any:
        if flags & os.O_CREAT:
            refuse_in_folder(path)
        return real_os_open(path, flags, *args, **kwargs)

    def guarded_move(real: Callable[..., Any]) -> Callable[..., Any]:
        def call(source: Any, target: Any, *args: Any, **kwargs: Any) -> Any:
            refuse_in_folder(target)
            return real(source, target, *args, **kwargs)

        return call

    with monkeypatch.context() as patch:
        patch.setattr(builtins, "open", guarded_open)
        patch.setattr(io, "open", guarded_open)
        patch.setattr(os, "open", guarded_os_open)
        patch.setattr(os, "replace", guarded_move(real_replace))
        patch.setattr(os, "rename", guarded_move(real_rename))
        yield "simulated"


def test_the_read_only_folder_takes_no_new_file(monkeypatch, tmp_path: Path):
    """Control: a project cannot be saved into it, and nothing is left."""
    folder = _empty_folder(tmp_path, "work")

    with _read_only_folder(folder, monkeypatch):
        with pytest.raises(PermissionError):
            pio.save_project(base._project(_RED), folder / "art.pixproj")
        assert _names_in(folder) == []

    pio.save_project(base._project(_RED), folder / "art.pixproj")
    assert _names_in(folder) == ["art.pixproj"]


def test_a_failed_save_of_a_missing_file_shows_the_failure_only(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """File deleted, folder read-only: "Save Failed", no information message."""
    folder = _empty_folder(tmp_path, "work")
    art = _open_changed(window, folder / "art.pixproj")
    art.unlink()
    chooser = _Chooser(monkeypatch)

    with _read_only_folder(folder, monkeypatch):
        escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    _assert_save_failed_alone(window, boxes, escaped, art)


def test_the_save_before_a_dropped_project_says_the_file_was_written_again(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The message comes after the save and before the dropped project opens."""
    opened = _open_changed(window, tmp_path / "open.pixproj")
    opened.unlink()
    dropped = base._write_project(tmp_path / "dropped.pixproj", _BLUE)
    record = window.active_tab()
    assert record is not None
    index = window._tab_widget.currentIndex()
    tabs = base._tab_titles(window)
    chooser = _Chooser(monkeypatch)
    at_message: List[Tuple[Any, ...]] = []

    def respond(box: QMessageBox, notice: Any) -> None:
        if notice.title == _UNSAVED:
            base._click(box, "Save")
            return
        at_message.append(
            (
                opened.exists() and _painted(opened),
                window._tab_widget.tabText(index),
                record.stack.isClean(),
                base._tab_titles(window),
                window.active_document() is record.document,
            )
        )
        base._click(box, "OK")

    boxes.respond = respond

    escaped = _drop(qtbot, boxes, window, dropped)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_UNSAVED, _AGAIN_TITLE], f"{boxes.seen!r}; {escaped!r}"
    _assert_saved_again(boxes, "open.pixproj", at=1)
    assert at_message == [([8], "open.pixproj", True, tabs, True)]
    assert not escaped, f"{escaped!r}"
    assert _painted(opened) == [8]
    assert base._current_title(window) == "dropped.pixproj"


@pytest.mark.parametrize(
    "project, command",
    [("new", "save"), ("opened", "save-as"), ("deleted", "save-as")],
    ids=["new-save", "opened-save-as", "deleted-save-as"],
)
def test_writing_a_new_file_the_user_asked_for_shows_no_message(
    project: str,
    command: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """First Save and Save As: the file is written and nothing is said."""
    if project == "new":
        _change(window)
    else:
        art = _open_changed(window, tmp_path / "art.pixproj")
        if project == "deleted":
            art.unlink()
    new = _empty_folder(tmp_path) / "new.pixproj"
    chooser = _Chooser(monkeypatch, new)
    act = _save if command == "save" else _save_as

    escaped = act(qtbot, boxes, window)

    assert chooser.calls == 1
    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert _painted(new) == [8]


def _deny_questions_until_written(monkeypatch, path: Path) -> None:
    """Asking about ``path`` ends in "access denied" until a write begins."""
    denied = [True]
    wanted = os.path.normcase(os.path.abspath(path))

    def is_it(asked: Any) -> bool:
        if not denied[0] or not isinstance(asked, (str, os.PathLike)):
            return False
        return os.path.normcase(os.path.abspath(os.fspath(asked))) == wanted

    def refusing(real: Callable[..., Any]) -> Callable[..., Any]:
        def call(asked: Any, *args: Any, **kwargs: Any) -> Any:
            if is_it(asked):
                raise PermissionError(13, "Permission denied", os.fspath(asked))
            return real(asked, *args, **kwargs)

        return call

    def answering_no(real: Callable[..., Any]) -> Callable[..., Any]:
        def call(asked: Any) -> Any:
            return False if is_it(asked) else real(asked)

        return call

    # The existence tests of the standard library turn "access denied" into no.
    for name in ("exists", "isfile", "lexists"):
        monkeypatch.setattr(os.path, name, answering_no(getattr(os.path, name)))
    for name in ("stat", "lstat"):
        monkeypatch.setattr(os, name, refusing(getattr(os, name)))
    real_write = pio.write_bytes_atomically

    def write(*args: Any, **kwargs: Any) -> Any:
        denied[0] = False
        return real_write(*args, **kwargs)

    monkeypatch.setattr(pio, "write_bytes_atomically", write)


def test_the_denied_question_is_simulated_until_the_write(monkeypatch, tmp_path: Path):
    """Control: stat is refused and "exists" says no; a save lifts both."""
    art = base._write_project(tmp_path / "art.pixproj", _RED)
    _deny_questions_until_written(monkeypatch, art)

    with pytest.raises(PermissionError):
        art.stat()
    assert not art.exists() and not os.path.isfile(art)

    pio.save_project(base._project(_BLUE), art)

    assert art.exists() and art.stat().st_size > 0


def test_no_message_when_asking_for_the_file_is_denied(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """ "Access denied" is not "gone": the save completes and nothing is said."""
    art = _open_changed(window, tmp_path / "art.pixproj")
    # A chooser, should one open, is answered with the project's own file.
    _Chooser(monkeypatch, art)
    _deny_questions_until_written(monkeypatch, art)

    escaped = _save(qtbot, boxes, window)

    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    assert not base._modified(window)
    assert _painted(art) == [8]


# --------------------------------------------------------------------------- #
# The project being saved, while another tab becomes the active one           #
# --------------------------------------------------------------------------- #


@dataclass
class _Other:
    """A second, modified project beside the one being saved."""

    path: Path
    before: bytes
    first: int
    second: int
    record: Any


def _add_other_tab(window: Main_Window, root: Path) -> _Other:
    """Open and change a second project; make the first one active again."""
    first = window._tab_widget.currentIndex()
    path = base._write_project(root / "other.pixproj", _BLUE)
    base._open(window, path)
    second = window._tab_widget.currentIndex()
    _change(window, 9)
    record = window.active_tab()
    window._tab_widget.setCurrentIndex(first)
    return _Other(path, path.read_bytes(), first, second, record)


def _assert_first_saved(
    window: Main_Window, other: _Other, record: Any, written: Path, name: str
) -> None:
    assert written.exists(), "the first project was not written"
    assert _painted(written) == [8], "the other project was written"
    assert window._tab_widget.tabText(other.first) == name
    assert record.stack.isClean()
    assert window._tab_widget.tabText(other.second) == "other.pixproj"
    assert not other.record.stack.isClean()
    assert other.path.read_bytes() == other.before


@pytest.mark.parametrize("command", ["save", "save-as"])
def test_the_first_project_is_saved_when_a_tab_changes_under_the_chooser(
    command: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """Another tab is active when the chooser answers."""
    if command == "save":
        _change(window)  # never saved, so Save opens the chooser
        act = _save
    else:
        _open_changed(window, tmp_path / "art.pixproj")
        act = _save_as
    record = window.active_tab()
    other = _add_other_tab(window, tmp_path)
    chosen = _empty_folder(tmp_path) / "chosen.pixproj"
    chooser = _Chooser(monkeypatch, chosen)
    chooser.on_open = lambda: window._tab_widget.setCurrentIndex(other.second)

    escaped = act(qtbot, boxes, window)

    assert chooser.calls == 1
    assert not escaped, f"{escaped!r}"
    _assert_first_saved(window, other, record, chosen, "chosen.pixproj")


def test_save_as_writes_the_first_project_when_a_tab_changes_under_the_prompt(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    case_sensitive_names: str,
    tmp_path: Path,
):
    """Another tab is active when "Replace File?" is answered."""
    folder = _empty_folder(tmp_path, "work")
    existing = base._write_project(folder / "name.pixproj", _RED)
    _open_changed(window, tmp_path / "art.pixproj")
    record = window.active_tab()
    other = _add_other_tab(window, tmp_path)
    _Chooser(monkeypatch, folder / case_sensitive_names)

    def respond(box: QMessageBox, notice: Any) -> None:
        window._tab_widget.setCurrentIndex(other.second)
        base._click(box, "Replace")

    boxes.respond = respond

    escaped = _save_as(qtbot, boxes, window)

    assert boxes.titles == [_REPLACE_TITLE], f"{boxes.seen!r}; {escaped!r}"
    assert not escaped, f"{escaped!r}"
    _assert_first_saved(window, other, record, existing, "name.pixproj")


def test_save_writes_the_first_project_when_a_tab_changes_under_the_prompt(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    record_property,
    tmp_path: Path,
):
    """Save on "art.PIXPROJ" beside another "art.pixproj": the same."""
    real = _tells_case_apart(tmp_path)
    record_property("letter_case", "real files" if real else "simulated")
    folder = _empty_folder(tmp_path, "work")
    _open_upper(window, monkeypatch, folder, real)
    lower = base._write_project(folder / "art.pixproj", _BLUE)
    _change(window)
    record = window.active_tab()
    other = _add_other_tab(window, tmp_path)
    chooser = _Chooser(monkeypatch)

    def respond(box: QMessageBox, notice: Any) -> None:
        window._tab_widget.setCurrentIndex(other.second)
        base._click(box, "Replace")

    boxes.respond = respond

    escaped = _save(qtbot, boxes, window)

    assert chooser.calls == 0, "the file chooser opened"
    assert boxes.titles == [_REPLACE_TITLE], f"{boxes.seen!r}; {escaped!r}"
    assert not escaped, f"{escaped!r}"
    _assert_first_saved(window, other, record, lower, "art.pixproj")


def test_the_drop_save_writes_the_first_project_when_a_tab_changes_under_the_prompt(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """Another tab is active when "Unsaved Changes" is answered with Save.

    The drop replaces the project it began with, so that project's work is lost
    unless it is the one written.
    """
    art = _open_changed(window, tmp_path / "art.pixproj")
    other = _add_other_tab(window, tmp_path)
    dropped = base._write_project(tmp_path / "dropped.pixproj", _BLUE)
    tabs = base._tab_titles(window)
    chooser = _Chooser(monkeypatch)
    active_at_answer: List[Any] = []

    def respond(box: QMessageBox, notice: Any) -> None:
        window._tab_widget.setCurrentIndex(other.second)
        active_at_answer.append(window.active_tab())
        base._click(box, "Save")

    boxes.respond = respond

    escaped = _drop(qtbot, boxes, window, dropped)

    assert boxes.titles == [_UNSAVED], f"{boxes.seen!r}; {escaped!r}"
    assert active_at_answer == [other.record], "set-up: the tab did not change"
    assert chooser.calls == 0, "the file chooser opened"
    assert not escaped, f"{escaped!r}"
    assert _painted(art) == [8], "the first project was not saved"
    assert other.path.read_bytes() == other.before, "the other project was written"
    assert not other.record.stack.isClean()
    expected = [title for title in tabs if title != "art.pixproj"]
    assert base._tab_titles(window) == expected + ["dropped.pixproj"]


# --------------------------------------------------------------------------- #
# The line on screen and the line the file holds                              #
# (REQ-PSI-UI-010, REQ-PSI-UI-011)                                            #
# --------------------------------------------------------------------------- #

# The row every click below paints, clear of the red block of the stored project.
_ROW = 8


def _go_to(window: Main_Window, index: int) -> None:
    """Change to the tab at ``index``."""
    window._tab_widget.setCurrentIndex(index)
    assert window._tab_widget.currentIndex() == index


def _away_and_back(window: Main_Window, other: int) -> None:
    """Go to the tab at ``other`` and return to the tab that was on screen."""
    here = window._tab_widget.currentIndex()
    assert here != other
    _go_to(window, other)
    _go_to(window, here)


def _file_open(qtbot, boxes, window: Main_Window, monkeypatch, path: Path) -> int:
    """File > Open ``path``; return the index of the tab it gave."""
    count = window._tab_widget.count()
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *args, **kwargs: (str(path), "")),
    )
    escaped = base._act(qtbot, boxes, window._open_action.trigger)
    assert not escaped, f"{escaped!r}"
    assert window._tab_widget.count() == count + 1, "File > Open gave no new tab"
    assert base._current_title(window) == path.name
    return window._tab_widget.currentIndex()


def _open_art(
    qtbot, boxes, window: Main_Window, monkeypatch, folder: Path, name="art.pixproj"
) -> Path:
    """Write a project at ``folder / name`` and open it with File > Open."""
    path = base._write_project(folder / name, _RED)
    _file_open(qtbot, boxes, window, monkeypatch, path)
    return path


def _marks_in(document: Any) -> List[int]:
    """The columns of the painted row that ``document`` shows as clicked."""
    buffer = document.frames[0].layers[0].buffer
    return [x for x in range(4, 16) if buffer.get_pixel(x, _ROW) == _GREEN]


def _held(path: Path) -> List[int]:
    """The clicked columns of the project loaded again from ``path``."""
    return _marks_in(pio.load_project(path))


def _holds_what_is_on_screen(path: Path, window: Main_Window) -> bool:
    document = window.active_document()
    assert document is not None
    return np.array_equal(
        pio.load_project(path).frames[0].layers[0].buffer.data,
        document.frames[0].layers[0].buffer.data,
    )


def _paint(window: Main_Window, column: int) -> None:
    """A click with the pencil on the canvas of the project on screen."""
    tab = window.active_tab()
    assert tab is not None
    window._set_active_color(_GREEN)
    prepare_for_click(tab.view)
    real_click_pixel(tab.view, column, _ROW)
    QApplication.processEvents()
    assert column in _marks_in(tab.document), "set-up: the click did not paint"
    assert base._modified(window)


def _branch_b(window: Main_Window, monkeypatch, column: Optional[int] = 10) -> None:
    """New Branch "b", Switch to it and, unless ``column`` is None, paint on it."""
    branches._new_branch(window, monkeypatch, "b")
    branches._switch(window, "b")
    if column is not None:
        _paint(window, column)


@dataclass
class _Step:
    """What one command asked, and what was on disk when it asked."""

    openings: int
    before: Dict[str, bytes]
    at_open: List[Dict[str, bytes]]
    boxes_at_open: List[List[str]]
    titles: List[str]


def _press(
    boxes,
    chooser: _Chooser,
    root: Path,
    command: Callable[[], List[BaseException]],
    answer: Optional[Path] = None,
    meanwhile: Optional[Callable[[], None]] = None,
) -> _Step:
    """Run ``command``; a chooser that opens is answered with ``answer``.

    ``answer`` None is Cancel. ``meanwhile`` runs while the chooser is open.
    """
    before = _project_files(root)
    calls, shown = chooser.calls, len(boxes.seen)
    at_open: List[Dict[str, bytes]] = []
    boxes_at_open: List[List[str]] = []

    def on_open() -> None:
        at_open.append(_project_files(root))
        boxes_at_open.append(boxes.titles[shown:])
        if meanwhile is not None:
            meanwhile()

    chooser.answer = answer
    chooser.on_open = on_open
    escaped = command()
    chooser.on_open = None
    assert not escaped, f"{escaped!r}"
    return _Step(
        chooser.calls - calls, before, at_open, boxes_at_open, boxes.titles[shown:]
    )


def _assert_asked(step: _Step, first: Tuple[str, ...] = ()) -> None:
    """The chooser opened once, with nothing written before it was answered.

    ``first`` names the boxes that come before it.
    """
    assert step.openings == 1, f"the file chooser opened {step.openings} times"
    assert step.at_open == [step.before], "something was written before the answer"
    assert step.boxes_at_open == [list(first)], f"{step.boxes_at_open!r}"


def _assert_direct(step: _Step) -> None:
    """No chooser and no box of any kind."""
    assert step.openings == 0, "the file chooser opened"
    assert step.titles == [], f"{step.titles!r}"


@pytest.mark.parametrize("answer", ["same-file", "another-file", "cancel"])
def test_save_with_a_branch_on_screen_opens_the_chooser(
    answer: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """The file holds the main line: nothing is written before the answer.

    The same name replaces the file with the branch, another name leaves the
    main line in the file, and Cancel writes nothing.
    """
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    original = art.read_bytes()
    _branch_b(window, monkeypatch)
    other = _empty_folder(tmp_path) / "b.pixproj"
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    target = {"same-file": art, "another-file": other, "cancel": None}[answer]

    step = _press(boxes, chooser, tmp_path, save, target)

    _assert_asked(step)
    assert step.titles == [], f"another question was asked: {step.titles!r}"
    if target is None:
        assert _project_files(tmp_path) == step.before
        assert window._branching_session.active_branch() == "b"
        assert _marks_in(window.active_document()) == [10]
        assert base._current_title(window) == "art.pixproj"
        assert base._modified(window)
        again = _press(boxes, chooser, tmp_path, save)
        _assert_asked(again)
        assert _project_files(tmp_path) == step.before
        return

    assert _held(target) == [10], "the file does not hold the branch"
    if target != art:
        assert art.read_bytes() == original
        assert _held(art) == []
    assert base._current_title(window) == target.name
    assert not base._modified(window)

    _paint(window, 11)
    again = _press(boxes, chooser, tmp_path, save)

    _assert_direct(again)
    assert _held(target) == [10, 11]
    if target != art:
        assert art.read_bytes() == original


@pytest.mark.parametrize("answer", ["same-file", "another-file", "cancel"])
def test_the_save_before_a_dropped_project_opens_the_chooser_for_a_branch(
    answer: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """ "Save" in "Unsaved Changes": the chooser, then the drop unless cancelled."""
    opened = _open_art(qtbot, boxes, window, monkeypatch, tmp_path, name="open.pixproj")
    original = opened.read_bytes()
    _branch_b(window, monkeypatch)
    dropped = base._write_project(tmp_path / "dropped.pixproj", _BLUE)
    other = _empty_folder(tmp_path) / "b.pixproj"
    tabs = base._tab_titles(window)
    document = window.active_document()
    chooser = _Chooser(monkeypatch)
    target = {"same-file": opened, "another-file": other, "cancel": None}[answer]

    step = _press(
        boxes,
        chooser,
        tmp_path,
        lambda: _drop(qtbot, boxes, window, dropped),
        target,
    )

    _assert_asked(step, first=(_UNSAVED,))
    assert step.titles == [_UNSAVED], f"{step.titles!r}"
    if target is None:
        assert _project_files(tmp_path) == step.before
        assert base._tab_titles(window) == tabs, "the dropped project was opened"
        assert window.active_document() is document
        assert window._branching_session.active_branch() == "b"
        assert _marks_in(window.active_document()) == [10]
        assert base._modified(window)
        return
    assert _held(target) == [10], "the file does not hold the branch"
    if target != opened:
        assert opened.read_bytes() == original
    assert base._current_title(window) == "dropped.pixproj"


@pytest.mark.parametrize("answer", ["same-file", "another-file", "cancel"])
def test_after_a_change_of_tab_save_still_opens_the_chooser(
    answer: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """The panel now calls the branch "mainline"; the file holds another line."""
    elsewhere = _open_art(
        qtbot, boxes, window, monkeypatch, tmp_path, name="other.pixproj"
    )
    other_tab = window._tab_widget.currentIndex()
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    original = art.read_bytes()
    _branch_b(window, monkeypatch)
    _away_and_back(window, other_tab)
    listing = window._branching_panel._list
    assert [listing.item(i).text() for i in range(listing.count())] == [
        "mainline (active)"
    ]
    assert _marks_in(window.active_document()) == [10]
    copy = _empty_folder(tmp_path) / "b.pixproj"
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    target = {"same-file": art, "another-file": copy, "cancel": None}[answer]

    step = _press(boxes, chooser, tmp_path, save, target)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _held(elsewhere) == []
    if target is None:
        assert _project_files(tmp_path) == step.before
        again = _press(boxes, chooser, tmp_path, save)
        _assert_asked(again)
        assert art.read_bytes() == original
        return
    assert _held(target) == [10]
    if target != art:
        assert art.read_bytes() == original

    _paint(window, 11)
    again = _press(boxes, chooser, tmp_path, save)

    _assert_direct(again)
    assert _held(target) == [10, 11]
    if target != art:
        assert art.read_bytes() == original


def test_the_main_line_is_not_saved_over_the_branch_without_the_chooser(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The file holds branch "b"; Switch to the main line, then Save."""
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    _branch_b(window, monkeypatch)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    branch_saved = _press(boxes, chooser, tmp_path, save, art)
    assert _held(art) == [10], "set-up: the file does not hold the branch"
    branches._switch(window, "mainline")
    assert _marks_in(window.active_document()) == []

    step = _press(boxes, chooser, tmp_path, save, art)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _held(art) == [], "the file does not hold the main line"

    _paint(window, 12)
    again = _press(boxes, chooser, tmp_path, save)

    _assert_direct(again)
    assert _held(art) == [12]
    _assert_asked(branch_saved)  # saving the branch had asked too


def test_after_save_as_of_a_branch_the_main_line_does_not_replace_that_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """ "b.pixproj" holds the branch; the main line goes where the user says."""
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    _branch_b(window, monkeypatch)
    copy = _empty_folder(tmp_path) / "b.pixproj"
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    _assert_asked(
        _press(boxes, chooser, tmp_path, lambda: _save_as(qtbot, boxes, window), copy)
    )
    assert _held(copy) == [10]
    kept = copy.read_bytes()
    branches._switch(window, "mainline")

    step = _press(boxes, chooser, tmp_path, save, art)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _held(art) == []
    assert base._current_title(window) == "art.pixproj"
    assert copy.read_bytes() == kept

    _paint(window, 12)
    again = _press(boxes, chooser, tmp_path, save)

    _assert_direct(again)
    assert _held(art) == [12]
    assert copy.read_bytes() == kept


@pytest.mark.parametrize(
    "situation",
    [
        "no-branch-after-a-change-of-tab",
        "branch-made-main-line-on-screen",
        "branch-saved-and-on-screen",
        "branch-saved-after-a-change-of-tab",
        "branch-merged-while-the-file-holds-the-main-line",
    ],
)
def test_save_stays_direct_when_the_file_holds_the_line_on_screen(
    situation: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """No chooser and no prompt; the file holds what is on screen."""
    _open_art(qtbot, boxes, window, monkeypatch, tmp_path, name="other.pixproj")
    other_tab = window._tab_widget.currentIndex()
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    column, expected = 12, [12]
    if situation == "no-branch-after-a-change-of-tab":
        _away_and_back(window, other_tab)
    elif situation == "branch-made-main-line-on-screen":
        branches._new_branch(window, monkeypatch, "b")
    elif situation.startswith("branch-saved"):
        _branch_b(window, monkeypatch)
        # The set-up only: the branch is in the file, by whatever way Save took.
        _press(boxes, chooser, tmp_path, save, art)
        assert _held(art) == [10], "set-up: the file does not hold the branch"
        if situation == "branch-saved-after-a-change-of-tab":
            _away_and_back(window, other_tab)
        column, expected = 11, [10, 11]
    else:
        _branch_b(window, monkeypatch)
        branches._switch(window, "mainline")
        branches._merge(window, "b")
        expected = [10, 12]
    _paint(window, column)

    step = _press(boxes, chooser, tmp_path, save)

    _assert_direct(step)
    assert _held(art) == expected
    assert _holds_what_is_on_screen(art, window)


def test_a_failed_save_of_the_branch_keeps_the_main_line_and_asks_again(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """A read-only file named in the chooser: "Save Failed", then the chooser."""
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    original = art.read_bytes()
    _branch_b(window, monkeypatch)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)

    with base._read_only(art):
        step = _press(boxes, chooser, tmp_path, save, art)

        _assert_asked(step)
        assert step.titles == [_SAVE_FAILED], f"{step.titles!r}"
        assert boxes.seen[-1].text == base._save_failed_text("art.pixproj", _DENIED)
        assert art.read_bytes() == original
        assert base._modified(window)

        again = _press(boxes, chooser, tmp_path, save)

        _assert_asked(again)
        assert art.read_bytes() == original


def test_a_project_first_saved_on_a_branch_asks_for_the_main_line(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """New project, branch on screen: named once, direct, then asked again."""
    _branch_b(window, monkeypatch)
    new = _empty_folder(tmp_path) / "new.pixproj"
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)

    first = _press(boxes, chooser, tmp_path, save, new)

    _assert_asked(first)
    assert first.titles == [], f"{first.titles!r}"
    assert _held(new) == [10]
    assert base._current_title(window) == "new.pixproj"

    _paint(window, 11)
    second = _press(boxes, chooser, tmp_path, save)

    _assert_direct(second)
    assert _held(new) == [10, 11]

    branches._switch(window, "mainline")
    third = _press(boxes, chooser, tmp_path, save)

    _assert_asked(third)
    assert third.titles == [], f"{third.titles!r}"
    assert _held(new) == [10, 11], "the file no longer holds the branch"


def test_a_branch_saved_from_one_tab_is_not_replaced_unasked_from_another(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """One file in two tabs: the main line of the first tab asks."""
    art = base._write_project(tmp_path / "art.pixproj", _RED)
    first = _file_open(qtbot, boxes, window, monkeypatch, art)
    _file_open(qtbot, boxes, window, monkeypatch, art)
    _branch_b(window, monkeypatch)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    branch_saved = _press(boxes, chooser, tmp_path, save, art)
    assert _held(art) == [10], "set-up: the file does not hold the branch"
    _go_to(window, first)
    assert _marks_in(window.active_document()) == []
    _paint(window, 12)

    step = _press(boxes, chooser, tmp_path, save)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _held(art) == [10], "the file no longer holds the branch"
    _assert_asked(branch_saved)  # saving the branch had asked too


@pytest.mark.parametrize("held", ["main-line", "branch"])
def test_with_the_file_gone_and_another_line_on_screen_save_opens_the_chooser(
    held: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """The same name writes the line on screen, with no information message."""
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    _branch_b(window, monkeypatch)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    on_screen = [10]
    if held == "branch":
        branch_saved = _press(boxes, chooser, tmp_path, save, art)
        assert _held(art) == [10], "set-up: the file does not hold the branch"
        branches._switch(window, "mainline")
        _paint(window, 12)
        on_screen = [12]
    art.unlink()

    step = _press(boxes, chooser, tmp_path, save, art)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _held(art) == on_screen
    assert base._current_title(window) == "art.pixproj"

    _paint(window, 13)
    again = _press(boxes, chooser, tmp_path, save)

    _assert_direct(again)
    assert _held(art) == on_screen + [13]
    if held == "branch":
        _assert_asked(branch_saved)  # saving the branch had asked too


@pytest.mark.parametrize("answer", ["another-name", "cancel"])
def test_with_the_file_renamed_the_old_name_is_not_written_for_another_line(
    answer: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """Branch on screen, "art.pixproj" renamed: nothing is written back to it."""
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    _branch_b(window, monkeypatch)
    old = tmp_path / "old.pixproj"
    art.rename(old)
    original = old.read_bytes()
    copy = _empty_folder(tmp_path) / "b.pixproj"
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    target = copy if answer == "another-name" else None

    step = _press(boxes, chooser, tmp_path, save, target)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert not art.exists()
    assert old.read_bytes() == original
    if target is None:
        assert _project_files(tmp_path) == step.before
        assert base._modified(window)
        assert base._current_title(window) == "art.pixproj"
        _assert_asked(_press(boxes, chooser, tmp_path, save))
    else:
        assert _held(copy) == [10]
        assert base._current_title(window) == "b.pixproj"
        _paint(window, 11)
        _assert_direct(_press(boxes, chooser, tmp_path, save))
        assert _held(copy) == [10, 11]
    assert not art.exists()
    assert old.read_bytes() == original


def test_back_on_the_line_the_missing_file_held_save_writes_it_and_says_so(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """Cancel on the branch; on the main line the file is written again."""
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    _branch_b(window, monkeypatch)
    art.unlink()
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    cancelled = _press(boxes, chooser, tmp_path, save)
    _assert_asked(cancelled)
    assert cancelled.titles == [], f"{cancelled.titles!r}"
    assert not art.exists()
    branches._switch(window, "mainline")

    step = _press(boxes, chooser, tmp_path, save)

    assert step.openings == 0, "the file chooser opened"
    assert step.titles == [_AGAIN_TITLE], f"{step.titles!r}"
    _assert_saved_again(boxes, "art.pixproj", at=len(boxes.seen) - 1)
    assert _held(art) == []


@dataclass
class _Twice:
    """One file open in two tabs, saved from the first, changed in the second."""

    art: Path
    first: int
    second: int
    saved_by_first: bytes


def _two_tabs(
    qtbot, boxes, window: Main_Window, monkeypatch, root: Path, chooser: _Chooser
) -> _Twice:
    """Paint and Save in the first tab; then paint in the second."""
    art = base._write_project(root / "art.pixproj", _RED)
    first = _file_open(qtbot, boxes, window, monkeypatch, art)
    second = _file_open(qtbot, boxes, window, monkeypatch, art)
    _go_to(window, first)
    _paint(window, 5)
    step = _press(boxes, chooser, root, lambda: _save(qtbot, boxes, window))
    _assert_direct(step)
    assert _held(art) == [5]
    _go_to(window, second)
    _paint(window, 6)
    return _Twice(art, first, second, art.read_bytes())


def test_save_opens_the_chooser_when_another_tab_has_saved_to_the_file(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The second tab asks, replaces, goes on direct; then the first tab asks."""
    chooser = _Chooser(monkeypatch)
    twice = _two_tabs(qtbot, boxes, window, monkeypatch, tmp_path, chooser)
    save = functools.partial(_save, qtbot, boxes, window)

    step = _press(boxes, chooser, tmp_path, save, twice.art)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _held(twice.art) == [6]
    assert base._current_title(window) == "art.pixproj"
    assert not base._modified(window)

    _paint(window, 7)
    again = _press(boxes, chooser, tmp_path, save)

    _assert_direct(again)
    assert _held(twice.art) == [6, 7]

    _go_to(window, twice.first)
    last = _press(boxes, chooser, tmp_path, save)

    _assert_asked(last)
    assert last.titles == [], f"{last.titles!r}"
    assert _held(twice.art) == [6, 7]


@pytest.mark.parametrize("answer", ["another-name", "cancel", "read-only-file"])
def test_without_a_replacement_what_the_other_tab_saved_stays(
    answer: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """The first tab's file is untouched, and its own Save stays direct."""
    chooser = _Chooser(monkeypatch)
    twice = _two_tabs(qtbot, boxes, window, monkeypatch, tmp_path, chooser)
    copy = _empty_folder(tmp_path) / "copy.pixproj"
    save = functools.partial(_save, qtbot, boxes, window)
    target = {"another-name": copy, "cancel": None, "read-only-file": twice.art}[answer]
    guard = (
        base._read_only(twice.art)
        if answer == "read-only-file"
        else contextlib.nullcontext()
    )

    with guard:
        step = _press(boxes, chooser, tmp_path, save, target)

        _assert_asked(step)
        if answer == "another-name":
            assert step.titles == [], f"{step.titles!r}"
            assert _held(copy) == [6]
            assert base._current_title(window) == "copy.pixproj"
            _paint(window, 7)
            _assert_direct(_press(boxes, chooser, tmp_path, save))
            assert _held(copy) == [6, 7]
        else:
            if answer == "cancel":
                assert step.titles == [], f"{step.titles!r}"
                assert _project_files(tmp_path) == step.before
                assert base._current_title(window) == "art.pixproj"
            else:
                assert step.titles == [_SAVE_FAILED], f"{step.titles!r}"
                assert boxes.seen[-1].text == base._save_failed_text(
                    "art.pixproj", _DENIED
                )
            assert base._modified(window)
            _assert_asked(_press(boxes, chooser, tmp_path, save))
        assert twice.art.read_bytes() == twice.saved_by_first

    _go_to(window, twice.first)
    _assert_direct(_press(boxes, chooser, tmp_path, save))
    assert _held(twice.art) == [5]


@pytest.mark.parametrize(
    "first_tab",
    [
        "saved-before-the-second-opened",
        "failed-to-save",
        "saved-as-another-file",
    ],
)
def test_save_stays_direct_when_no_other_tab_has_saved_to_the_file_since(
    first_tab: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """No chooser and no prompt in the second tab."""
    art = base._write_project(tmp_path / "art.pixproj", _RED)
    first = _file_open(qtbot, boxes, window, monkeypatch, art)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    expected = [6]
    if first_tab == "saved-before-the-second-opened":
        _paint(window, 5)
        _press(boxes, chooser, tmp_path, save, art)
        assert _held(art) == [5], "set-up: the first tab was not saved"
        _file_open(qtbot, boxes, window, monkeypatch, art)
        expected = [5, 6]
    else:
        second = _file_open(qtbot, boxes, window, monkeypatch, art)
        _go_to(window, first)
        _paint(window, 5)
        if first_tab == "failed-to-save":
            original = art.read_bytes()
            with base._read_only(art):
                failed = _press(boxes, chooser, tmp_path, save, art)
            assert failed.titles == [_SAVE_FAILED], f"set-up: {failed.titles!r}"
            assert art.read_bytes() == original
        else:
            copy = _empty_folder(tmp_path) / "copy.pixproj"
            _press(
                boxes, chooser, tmp_path, lambda: _save_as(qtbot, boxes, window), copy
            )
            assert _held(copy) == [5], "set-up: Save As did not write the copy"
        _go_to(window, second)
    _paint(window, 6)

    step = _press(boxes, chooser, tmp_path, save)

    _assert_direct(step)
    assert _held(art) == expected
    assert _holds_what_is_on_screen(art, window)


def test_the_save_before_a_dropped_project_asks_after_another_tabs_save(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The chooser; Cancel keeps the file, both tabs and the unsaved change."""
    chooser = _Chooser(monkeypatch)
    twice = _two_tabs(qtbot, boxes, window, monkeypatch, tmp_path, chooser)
    dropped = base._write_project(tmp_path / "dropped.pixproj", _BLUE)
    tabs = base._tab_titles(window)

    step = _press(
        boxes, chooser, tmp_path, lambda: _drop(qtbot, boxes, window, dropped)
    )

    _assert_asked(step, first=(_UNSAVED,))
    assert step.titles == [_UNSAVED], f"{step.titles!r}"
    assert base._tab_titles(window) == tabs, "the dropped project was opened"
    assert twice.art.read_bytes() == twice.saved_by_first
    assert window._tab_widget.currentIndex() == twice.second
    assert base._modified(window)


@pytest.mark.parametrize("since", ["other-tab-closed", "file-deleted"])
def test_the_chooser_opens_with_the_other_tab_closed_or_the_file_gone(
    since: str,
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    tmp_path: Path,
):
    """The same name writes the second tab's project, with no message."""
    chooser = _Chooser(monkeypatch)
    twice = _two_tabs(qtbot, boxes, window, monkeypatch, tmp_path, chooser)
    if since == "other-tab-closed":
        document = window.active_document()
        count = window._tab_widget.count()
        _go_to(window, twice.first)
        window._close_action.trigger()
        assert window._tab_widget.count() == count - 1
        assert window.active_document() is document, "set-up: not the second tab"
    else:
        twice.art.unlink()

    step = _press(
        boxes,
        chooser,
        tmp_path,
        lambda: _save(qtbot, boxes, window),
        twice.art,
    )

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _held(twice.art) == [6]


def test_a_branch_with_nothing_painted_is_another_line(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """New Branch and Switch, no paint: Save opens the chooser all the same."""
    _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    _branch_b(window, monkeypatch, column=None)
    chooser = _Chooser(monkeypatch)

    step = _press(boxes, chooser, tmp_path, lambda: _save(qtbot, boxes, window))

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _project_files(tmp_path) == step.before


def test_after_the_saved_branch_is_merged_the_main_line_asks(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The file holds the branch; merged, the main line is still another line."""
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    _branch_b(window, monkeypatch)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    branch_saved = _press(boxes, chooser, tmp_path, save, art)
    assert _held(art) == [10], "set-up: the file does not hold the branch"
    branches._switch(window, "mainline")
    branches._merge(window, "b")
    assert _marks_in(window.active_document()) == [10]

    step = _press(boxes, chooser, tmp_path, save)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _project_files(tmp_path) == step.before
    _assert_asked(branch_saved)  # saving the branch had asked too


def test_a_new_branch_under_a_merged_name_is_not_the_line_the_file_holds(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """After the merge is left unsaved, a second "b" still asks."""
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    _branch_b(window, monkeypatch)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    branch_saved = _press(boxes, chooser, tmp_path, save, art)
    assert _held(art) == [10], "set-up: the file does not hold the branch"
    branches._switch(window, "mainline")
    branches._merge(window, "b")
    cancelled = _press(boxes, chooser, tmp_path, save)
    _branch_b(window, monkeypatch, column=None)

    step = _press(boxes, chooser, tmp_path, save)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert _project_files(tmp_path) == step.before
    _assert_asked(cancelled)  # the merged main line had asked, and was cancelled
    _assert_asked(branch_saved)  # and so had the branch before it


def test_with_the_file_and_its_folder_gone_another_line_gets_the_chooser(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """No "Save Failed" before the chooser; the folder is not made again."""
    folder = _empty_folder(tmp_path, "work")
    _open_art(qtbot, boxes, window, monkeypatch, folder)
    _branch_b(window, monkeypatch)
    shutil.rmtree(folder)
    chooser = _Chooser(monkeypatch)

    step = _press(boxes, chooser, tmp_path, lambda: _save(qtbot, boxes, window))

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert not folder.exists()
    assert base._current_title(window) == "art.pixproj"
    assert base._modified(window)


def test_a_branch_of_an_upper_case_file_gets_the_chooser(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    record_property,
    tmp_path: Path,
):
    """ "art.PIXPROJ": the chooser; "art.pixproj" named there is saved as usual."""
    real = _tells_case_apart(tmp_path)
    record_property("letter_case", "real files" if real else "simulated")
    folder = _empty_folder(tmp_path, "work")
    named = folder / "art.PIXPROJ"
    os.rename(base._write_project(folder / "art.pixproj", _RED), named)
    _file_open(qtbot, boxes, window, monkeypatch, named)
    kept = named
    if not real:
        kept = folder / "art.stand-in"
        os.rename(named, kept)
        _answer_from(monkeypatch, named, kept)
    original = kept.read_bytes()
    _branch_b(window, monkeypatch)
    lower = folder / "art.pixproj"
    chooser = _Chooser(monkeypatch)

    step = _press(boxes, chooser, tmp_path, lambda: _save(qtbot, boxes, window), lower)

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert "art.pixproj" in _names_in(folder), f"{_names_in(folder)!r}"
    assert _held(lower) == [10]
    assert base._current_title(window) == "art.pixproj"
    assert kept.read_bytes() == original


def test_one_file_under_two_spellings_in_two_tabs_is_not_replaced_unasked(
    qtbot,
    window: Main_Window,
    boxes,
    monkeypatch,
    record_property,
    tmp_path: Path,
):
    """The second tab saves "art.pixproj"; the first asks before it writes.

    Real files only. Where the system does not tell the names apart the two are
    one file and the chooser is expected; elsewhere "Replace File?".
    """
    folder = _empty_folder(tmp_path, "work")
    named = folder / "art.PIXPROJ"
    os.rename(base._write_project(folder / "art.pixproj", _RED), named)
    first = _file_open(qtbot, boxes, window, monkeypatch, named)
    _file_open(qtbot, boxes, window, monkeypatch, named)
    _branch_b(window, monkeypatch)
    lower = folder / "art.pixproj"
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)
    branch_saved = _press(boxes, chooser, tmp_path, save, lower)
    assert _held(lower) == [10], "set-up: the file does not hold the branch"
    _go_to(window, first)
    _paint(window, 12)
    at_prompt: List[Dict[str, bytes]] = []

    def respond(box: QMessageBox, notice: Any) -> None:
        at_prompt.append(_project_files(tmp_path))
        base._click(box, "Cancel")

    boxes.respond = respond

    step = _press(boxes, chooser, tmp_path, save)

    asked = (step.openings, step.titles)
    assert asked in [(1, []), (0, [_REPLACE_TITLE])], f"written unasked: {asked!r}"
    which = "file chooser" if step.openings else "Replace File? prompt"
    record_property("asked_by", which)
    warnings.warn(f"one file under two spellings: asked by {which}", stacklevel=1)
    assert (step.at_open or at_prompt) == [step.before], "written before the answer"
    assert _project_files(tmp_path) == step.before
    assert _held(lower) == [10]
    _assert_asked(branch_saved)  # saving the branch had asked too


def test_a_tab_change_under_the_chooser_saves_the_first_project_and_its_line(
    qtbot, window: Main_Window, boxes, monkeypatch, tmp_path: Path
):
    """The branch is written from the first tab; back there, Save is direct."""
    elsewhere = _open_art(
        qtbot, boxes, window, monkeypatch, tmp_path, name="other.pixproj"
    )
    other_tab = window._tab_widget.currentIndex()
    _paint(window, 14)
    other_record = window.active_tab()
    other_bytes = elsewhere.read_bytes()
    art = _open_art(qtbot, boxes, window, monkeypatch, tmp_path)
    art_tab = window._tab_widget.currentIndex()
    record = window.active_tab()
    _branch_b(window, monkeypatch)
    chooser = _Chooser(monkeypatch)
    save = functools.partial(_save, qtbot, boxes, window)

    step = _press(
        boxes,
        chooser,
        tmp_path,
        save,
        art,
        meanwhile=lambda: _go_to(window, other_tab),
    )

    _assert_asked(step)
    assert step.titles == [], f"{step.titles!r}"
    assert window._tab_widget.currentIndex() == other_tab
    assert _held(art) == [10], "the first project was not written"
    assert elsewhere.read_bytes() == other_bytes
    assert window._tab_widget.tabText(art_tab) == "art.pixproj"
    assert record.stack.isClean()
    assert not other_record.stack.isClean()

    _go_to(window, art_tab)
    _paint(window, 11)
    again = _press(boxes, chooser, tmp_path, save)

    _assert_direct(again)
    assert _held(art) == [10, 11]
    assert elsewhere.read_bytes() == other_bytes
