"""The window and a project file whose ``.pixproj`` is not in lower case.

Three things are held here, in both themes:

* "art.PIXPROJ" and "art.PixProj" open as "art.pixproj" does, by File > Open and
  by a drop, with no notice, and the tab shows the file's own name.
* The name filter File > Open passes lists such files. It is captured from the
  real call, with the system set to Windows, macOS and Linux in turn, then given
  to Qt's own (widget) dialog; the patterns passed for Linux are also matched by
  a function that respects letter case, whatever system runs this.
* What must not change: the filter on Windows and macOS, the plain pattern first
  on every system, the translated label, the system's own dialog for File > Open,
  and the filters of the save dialogs.

**This module proves nothing about a system's own file dialog** (Windows, macOS,
a Linux portal, GTK or KDE). No native dialog is opened: the file-chooser calls
are replaced, and the only dialog built is Qt's widget dialog.

"The system is set" means that ``sys.platform``, ``platform.system`` and
``QSysInfo.kernelType`` / ``productType`` answer for that system while the
product makes its call. A product that asked in another way would not be moved
by it.

On Windows, Qt's widget dialog saves its own state in the user's registry when
it is destroyed. It is built here with the current-user hive replaced by a
private one in the test's folder, so the real one is not written.
"""

from __future__ import annotations

import contextlib
import fnmatch
import logging
import os
import platform
import sys
from pathlib import Path
from typing import Any, Callable, Iterator, List, Optional, Tuple

import pytest
import shiboken6
from PySide6.QtCore import (
    QCoreApplication,
    QMimeData,
    QPointF,
    QSysInfo,
    Qt,
    QUrl,
)
from PySide6.QtGui import QDropEvent, QUndoCommand
from PySide6.QtWidgets import QFileDialog, QListView, QMessageBox
from pytestqt.exceptions import TimeoutError as QtBotTimeoutError

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.palette import Palette
from pixelart_creator.ui.main_window import Main_Window

_SOURCE_TEXT = "Pixel projects (*%1)"
_ENGLISH_FILTER = "Pixel projects (*.pixproj)"
_PLAIN_PATTERN = "*.pixproj"
_LANGUAGES = ["de", "en", "es", "fr", "ja", "ko", "ru", "zh_CN"]

#: What the folder of the listing tests holds, and what the chooser must show.
_FOLDER = [
    "one.pixproj",
    "two.PIXPROJ",
    "three.PixProj",
    "four.txt",
    "five.pixprojx",
]
_PROJECTS = sorted(_FOLDER[:3])

#: system -> (sys.platform, platform.system, kernel type, product type)
_SYSTEMS = {
    "windows": ("win32", "Windows", "winnt", "windows"),
    "macos": ("darwin", "Darwin", "darwin", "macos"),
    "linux": ("linux", "Linux", "linux", "ubuntu"),
}


# --------------------------------------------------------------------------- #
# Recorders and helpers                                                       #
# --------------------------------------------------------------------------- #


@pytest.fixture
def window(qtbot, english_on_a_spanish_system) -> Main_Window:
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    return main_window


@pytest.fixture
def notices(monkeypatch) -> List[Tuple[str, str]]:
    """Record every message box, static or built, and never let one block."""
    shown: List[Tuple[str, str]] = []

    def _static(parent: Any, title: str, text: str, *_a: Any, **_k: Any) -> Any:
        shown.append((title, text))
        return QMessageBox.StandardButton.Ok

    def _built(box: QMessageBox, *_a: Any) -> int:
        shown.append((box.windowTitle(), box.text()))
        return int(QMessageBox.StandardButton.Ok)

    for name in ("warning", "information", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(_static))
    for name in ("exec", "open", "show"):
        monkeypatch.setattr(QMessageBox, name, _built)
    return shown


def _project() -> Document:
    document = Document(17, 9, palette=Palette([(0, 0, 0, 255), (255, 255, 255, 255)]))
    document.frames[0].layers[0].buffer.fill_rect(2, 2, 5, 3, (230, 30, 30, 255))
    return document


def _copy_named(tmp_path: Path, name: str) -> Path:
    """A byte-for-byte copy of a saved "art.pixproj", alone in a folder."""
    original = tmp_path / "original"
    original.mkdir()
    source = pio.save_project(_project(), original / "art.pixproj")
    folder = tmp_path / "copy"
    folder.mkdir()
    target = folder / name
    target.write_bytes(source.read_bytes())
    assert os.listdir(folder) == [name]
    return target


def _current_tab_text(window: Main_Window) -> str:
    tabs = window._tab_widget
    return tabs.tabText(tabs.currentIndex())


def _drop(window: Main_Window, path: Path) -> None:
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
    del event  # before the mime data it borrows


@contextlib.contextmanager
def _as_system(monkeypatch, system: str) -> Iterator[None]:
    """Make the usual ways of asking answer for ``system``, for the block only."""
    sys_name, platform_name, kernel, product = _SYSTEMS[system]
    with monkeypatch.context() as patch:
        patch.setattr(sys, "platform", sys_name)
        patch.setattr(platform, "system", lambda: platform_name)
        patch.setattr(QSysInfo, "kernelType", staticmethod(lambda: kernel))
        patch.setattr(QSysInfo, "productType", staticmethod(lambda: product))
        yield


def _capture_filter(monkeypatch, chooser: str, act: Callable[[], None]) -> str:
    """Run ``act`` with ``QFileDialog.<chooser>`` cancelled; return its filter."""
    calls: List[str] = []

    def _cancel(*args: Any, **kwargs: Any) -> Tuple[str, str]:
        calls.append(args[3] if len(args) > 3 else kwargs["filter"])
        return "", ""

    with monkeypatch.context() as patch:
        patch.setattr(QFileDialog, chooser, staticmethod(_cancel))
        act()
    assert len(calls) == 1, f"{chooser} was called {len(calls)} times"
    return calls[0]


def _open_filter(window: Main_Window, monkeypatch, system: str) -> str:
    with _as_system(monkeypatch, system):
        return _capture_filter(
            monkeypatch, "getOpenFileName", window._open_action.trigger
        )


def _label_and_patterns(name_filter: str) -> Tuple[str, List[str]]:
    """Split one ``label(patterns)`` filter; the label keeps its spacing."""
    assert ";;" not in name_filter, f"more than one entry: {name_filter!r}"
    assert name_filter.endswith(")"), name_filter
    opening = name_filter.rindex("(")
    return name_filter[:opening], name_filter[opening + 1 : -1].split()


def _each_language(window: Main_Window) -> Iterator[Tuple[str, str]]:
    """Switch to every shipped language; yield it with today's filter in it."""
    manager = window._language_manager
    assert sorted(manager.available_languages()) == sorted(_LANGUAGES)
    try:
        for code in _LANGUAGES:
            assert manager.set_language(code), code
            today = QCoreApplication.translate("Main_Window", _SOURCE_TEXT).replace(
                "%1", pio.FILE_SUFFIX
            )
            # The catalogue really answers, or "translated" would mean nothing.
            assert (today == _ENGLISH_FILTER) == (code == "en"), (code, today)
            yield code, today
    finally:
        manager.set_language("en")


@contextlib.contextmanager
def _private_user_registry(folder: Path) -> Iterator[None]:
    """On Windows, send this process's current-user registry to a private hive."""
    if sys.platform != "win32":
        yield
        return

    import ctypes
    import winreg
    from ctypes import wintypes

    advapi = ctypes.WinDLL("advapi32")
    advapi.RegLoadAppKeyW.argtypes = [
        wintypes.LPCWSTR,
        ctypes.POINTER(wintypes.HKEY),
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
    ]
    advapi.RegOverridePredefKey.argtypes = [wintypes.HKEY, wintypes.HKEY]
    advapi.RegCloseKey.argtypes = [wintypes.HKEY]
    current_user = wintypes.HKEY(winreg.HKEY_CURRENT_USER)
    hive = wintypes.HKEY()
    assert (
        advapi.RegLoadAppKeyW(
            str(folder / "private-user.hive"),
            ctypes.byref(hive),
            winreg.KEY_ALL_ACCESS,
            0,
            0,
        )
        == 0
    )
    try:
        assert advapi.RegOverridePredefKey(current_user, hive) == 0
        try:
            yield
        finally:
            assert advapi.RegOverridePredefKey(current_user, None) == 0
    finally:
        advapi.RegCloseKey(hive)


def _listed(dialog: QFileDialog) -> List[str]:
    view = dialog.findChild(QListView, "listView")
    assert view is not None
    model, root = view.model(), view.rootIndex()
    return sorted(
        str(model.index(row, 0, root).data()) for row in range(model.rowCount(root))
    )


def _wait_listing(qtbot, dialog: QFileDialog, expected: List[str]) -> List[str]:
    """Wait for ``expected``, let late rows arrive, return what is shown."""
    with contextlib.suppress(QtBotTimeoutError):
        qtbot.waitUntil(lambda: _listed(dialog) == expected, timeout=5000)
    qtbot.wait(200)
    return _listed(dialog)


# --------------------------------------------------------------------------- #
# Opening a file whose extension is not in lower case                         #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("name", ["art.pixproj", "art.PIXPROJ", "art.PixProj"])
def test_file_open_opens_the_project_in_any_letter_case(
    window, notices, monkeypatch, caplog, tmp_path, name
):
    path = _copy_named(tmp_path, name)
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *_a, **_k: (str(path), "")),
    )

    window._open_action.trigger()

    assert notices == []
    assert window.statusBar().currentMessage() == ""
    assert [r for r in caplog.records if r.levelno >= logging.ERROR] == []
    assert window._tab_widget.count() == 2
    assert _current_tab_text(window) == name
    assert pio.serialize(window.active_document()) == pio.serialize(_project())
    assert window.active_tab().stack.isClean()


@pytest.mark.parametrize("name", ["art.pixproj", "art.PIXPROJ"])
def test_a_drop_opens_the_project_in_any_letter_case(
    window, notices, caplog, tmp_path, name
):
    path = _copy_named(tmp_path, name)

    _drop(window, path)

    assert notices == []
    assert window.statusBar().currentMessage() == ""
    assert [r for r in caplog.records if r.levelno >= logging.ERROR] == []
    assert window._tab_widget.count() == 1
    assert _current_tab_text(window) == name
    assert pio.serialize(window.active_document()) == pio.serialize(_project())
    assert window.active_tab().stack.isClean()


def test_the_notice_recorder_sees_a_refused_project(
    window, notices, monkeypatch, tmp_path
):
    """Control: "no notice" above means something only if one is recorded."""
    path = tmp_path / "art.PIXPROJ"
    path.write_bytes(b"not a project")
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *_a, **_k: (str(path), "")),
    )

    window._open_action.trigger()

    assert len(notices) == 1, notices
    assert "art.PIXPROJ" in notices[0][1]
    assert window._tab_widget.count() == 1


# --------------------------------------------------------------------------- #
# What the Open dialog lists                                                  #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("system", list(_SYSTEMS))
def test_qt_dialog_lists_project_files_in_any_letter_case(
    window, qtbot, monkeypatch, tmp_path, system
):
    name_filter = _open_filter(window, monkeypatch, system)
    folder = tmp_path / "listing"
    folder.mkdir()
    for name in _FOLDER:
        (folder / name).write_bytes(b"x")

    with _private_user_registry(tmp_path):
        dialog = QFileDialog()
        try:
            dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
            dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
            dialog.setNameFilter("Everything (*)")
            dialog.setDirectory(str(folder))
            dialog.show()
            # Control: all five are there, so whatever goes is the filter's doing.
            assert _wait_listing(qtbot, dialog, sorted(_FOLDER)) == sorted(_FOLDER)

            dialog.setNameFilter(name_filter)

            assert _wait_listing(qtbot, dialog, _PROJECTS) == _PROJECTS, name_filter
        finally:
            dialog.close()
            shiboken6.delete(dialog)


def test_the_linux_patterns_match_any_letter_case_exactly(window, monkeypatch):
    _label, patterns = _label_and_patterns(_open_filter(window, monkeypatch, "linux"))

    matched = sorted(
        name
        for name in _FOLDER
        if any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)
    )

    assert matched == _PROJECTS, f"patterns passed for Linux: {patterns}"


# --------------------------------------------------------------------------- #
# What must not change                                                        #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("system", ["windows", "macos"])
def test_windows_and_macos_keep_the_open_filter(window, monkeypatch, system):
    assert _open_filter(window, monkeypatch, system) == _ENGLISH_FILTER
    for code, today in _each_language(window):
        assert _open_filter(window, monkeypatch, system) == today, code


@pytest.mark.parametrize("system", list(_SYSTEMS))
def test_the_plain_pattern_is_first_under_the_same_label(window, monkeypatch, system):
    for code, today in _each_language(window):
        label, patterns = _label_and_patterns(_open_filter(window, monkeypatch, system))

        assert label == _label_and_patterns(today)[0], code
        assert patterns[:1] == [_PLAIN_PATTERN], (code, patterns)


@pytest.mark.parametrize("system", list(_SYSTEMS))
def test_file_open_asks_for_the_systems_own_dialog(window, monkeypatch, system):
    """Neither the call nor the application asks for Qt's widget dialog."""
    options: List[Any] = []

    def _cancel(*args: Any, **kwargs: Any) -> Tuple[str, str]:
        options.append(args[5] if len(args) > 5 else kwargs.get("options"))
        return "", ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(_cancel))
    with _as_system(monkeypatch, system):
        window._open_action.trigger()

    assert len(options) == 1, f"getOpenFileName was called {len(options)} times"
    asked = options[0]
    assert asked is None or not asked & QFileDialog.Option.DontUseNativeDialog
    assert not QCoreApplication.testAttribute(
        Qt.ApplicationAttribute.AA_DontUseNativeDialogs
    )


@pytest.mark.parametrize("system", list(_SYSTEMS))
def test_the_save_dialogs_keep_their_filter(window, monkeypatch, tmp_path, system):
    """Save and Save As of a new project, and the Save offered on a drop."""
    dropped = pio.save_project(_project(), tmp_path / "dropped.pixproj")
    offered: List[Optional[str]] = []

    def _choose_save(box: QMessageBox) -> int:
        offered.append(box.windowTitle())
        save = [
            button
            for button in box.buttons()
            if box.buttonRole(button) == QMessageBox.ButtonRole.AcceptRole
        ]
        save[0].click()
        return 0

    monkeypatch.setattr(QMessageBox, "exec", _choose_save)
    for code, today in _each_language(window):
        with _as_system(monkeypatch, system):
            save = _capture_filter(
                monkeypatch, "getSaveFileName", window._save_action.trigger
            )
            save_as = _capture_filter(
                monkeypatch, "getSaveFileName", window._save_as_action.trigger
            )
            window.active_tab().stack.push(QUndoCommand("unsaved"))
            on_drop = _capture_filter(
                monkeypatch, "getSaveFileName", lambda: _drop(window, dropped)
            )

        assert [save, save_as, on_drop] == [today] * 3, code
    assert len(offered) == len(_LANGUAGES)
    assert window._tab_widget.count() == 1, "a cancelled Save must not open the drop"
