"""What the window does when a save fails, or would replace a file unasked.

Three situations are examined, each through the window's own actions:

* a save that does not complete (a read-only file, a folder that is not there, a
  project the product could not open again) shows one "Save Failed" notice and
  leaves the project, its file and its modified state as they were;
* Save As about to write an existing file other than the one the user named asks
  first, with "Cancel" as the default, every time;
* a save chosen in the unsaved-changes prompt of a dropped project that fails is
  reported as a save failure, and the dropped project is not opened.

A save whose file is written stays complete when the clean-up that follows it,
removing the project's entry from the asset decision journal, fails.

Save on a project that has a file opens no chooser; the tests that replace the
chooser and then choose Save check that it stayed closed.

Every message box the window raises is a real box, answered by a timer the moment
it is on screen, with a watchdog, so nothing can block the run. The file
choosers are replaced by the path the user would have picked. All files are
written under pytest's ``tmp_path``.

The case-sensitive file system the replace prompt needs is simulated: for the one
name typed in another letter case the operating system's existence and stat calls
answer "no such file", which a control test checks.

The tests run in the light and in the dark theme. The window applies the light
theme when it is built, so the theme under test is applied again after it.
"""

from __future__ import annotations

import contextlib
import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, List, Optional, Tuple

import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import QAccessible, QDropEvent, QUndoCommand
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QMessageBox,
    QPushButton,
)

from pixelart_creator.data import project_io as pio
from pixelart_creator.data.asset_decision_journal import (
    AssetDecisionJournalError,
    drop_record,
    load_journal,
    write_record,
)
from pixelart_creator.logic.asset_edit_decisions import AssetEditDecisions
from pixelart_creator.logic.document import Document, LayerGroup
from pixelart_creator.logic.palette import Palette
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.pixel_chrome import active_mode
from pixelart_creator.ui.theme import DEFAULT_STYLE, apply_theme
from testing.suites.ui.focus_helpers import assert_focus_rendered

_SAVE_FAILED = "Save Failed"
_REPLACE_TITLE = "Replace File?"
_REFUSED = (
    "The project could not be opened again in its current state, so it was not saved."
)
_DENIED = "Access to the file or folder was denied."
_UNSAVED = "Unsaved Changes"

_BLACK = (0, 0, 0, 255)
_WHITE = (255, 255, 255, 255)
_RED = (230, 30, 30, 255)
_GREEN = (30, 190, 60, 255)
_BLUE = (40, 90, 220, 255)

_TITLE_PROPERTY = "titleGivenByTheProduct"
_WATCHDOG_MS = 8000


# --------------------------------------------------------------------------- #
# Message boxes: real, recorded, answered                                     #
# --------------------------------------------------------------------------- #


@dataclass
class _Notice:
    """What one message box showed while it was on screen."""

    title: str
    text: str
    buttons: Tuple[str, ...]
    default: Optional[str]
    has_checkbox: bool


def _label(button: Any) -> str:
    return button.text().replace("&", "")


class _Boxes:
    """Record and answer every message box; never leave one on screen.

    ``respond`` is called with the box and its record. Without one, a box with a
    single button is clicked, the unsaved-changes prompt is answered "Save" and
    anything else is left with Escape.
    """

    def __init__(self) -> None:
        self.seen: List[_Notice] = []
        self.respond: Optional[Callable[[QMessageBox, _Notice], None]] = None
        self.failures: List[BaseException] = []
        self._handled: List[QMessageBox] = []
        self._ticks_up = 0

    def poll(self) -> None:
        up = [
            w
            for w in QApplication.topLevelWidgets()
            if isinstance(w, QMessageBox) and w.isVisible()
        ]
        fresh = [b for b in up if not any(b is done for done in self._handled)]
        if not fresh:
            modal = QApplication.activeModalWidget()
            self._ticks_up = self._ticks_up + 1 if modal is not None else 0
            if self._ticks_up * 10 > _WATCHDOG_MS and modal is not None:
                self._ticks_up = 0
                self.failures.append(
                    AssertionError(f"a modal stayed on screen: {type(modal).__name__}")
                )
                modal.close()
            return
        box = fresh[0]
        self._handled.append(box)
        self._ticks_up = 0
        default = box.defaultButton()
        notice = _Notice(
            title=box.property(_TITLE_PROPERTY) or box.windowTitle(),
            text=box.text(),
            buttons=tuple(sorted(_label(b) for b in box.buttons())),
            default=_label(default) if default is not None else None,
            has_checkbox=box.checkBox() is not None
            or bool(box.findChildren(QCheckBox)),
        )
        self.seen.append(notice)
        try:
            (self.respond or _default_answer)(box, notice)
        except BaseException as exc:  # raised by the test after the action
            self.failures.append(exc)
        if box.isVisible():
            box.done(int(QMessageBox.StandardButton.Cancel))

    @property
    def titles(self) -> List[str]:
        return [notice.title for notice in self.seen]

    def of(self, title: str) -> List[_Notice]:
        return [notice for notice in self.seen if notice.title == title]


def _click(box: QMessageBox, label: str) -> None:
    found = [b for b in box.buttons() if _label(b) == label]
    assert len(found) == 1, f"{len(found)} buttons show {label!r}"
    found[0].click()


def _default_answer(box: QMessageBox, notice: _Notice) -> None:
    buttons = box.buttons()
    if len(buttons) == 1:
        buttons[0].click()
    elif notice.title == _UNSAVED:
        _click(box, "Save")
    else:
        QTest.keyClick(box, Qt.Key.Key_Escape)


@pytest.fixture
def boxes(monkeypatch) -> Iterator[_Boxes]:
    """Show the static message boxes as real boxes and answer all of them."""
    recorder = _Boxes()
    real_set_title = QMessageBox.setWindowTitle

    def set_title(self: QMessageBox, title: str) -> None:
        # macOS drops a message box's window title, so it is kept beside the box.
        self.setProperty(_TITLE_PROPERTY, title)
        real_set_title(self, title)

    def static(icon: QMessageBox.Icon) -> Any:
        def call(
            parent: Any,
            title: str,
            text: str,
            buttons: Any = QMessageBox.StandardButton.Ok,
            default: Any = QMessageBox.StandardButton.NoButton,
        ) -> Any:
            box = QMessageBox(parent)
            box.setIcon(icon)
            box.setWindowTitle(title)
            box.setText(text)
            box.setStandardButtons(buttons)
            if default != QMessageBox.StandardButton.NoButton:
                box.setDefaultButton(default)
            box.exec()
            clicked = box.clickedButton()
            if clicked is None:
                return QMessageBox.StandardButton.Cancel
            return box.standardButton(clicked)

        return staticmethod(call)

    monkeypatch.setattr(QMessageBox, "setWindowTitle", set_title)
    for name, icon in (
        ("warning", QMessageBox.Icon.Warning),
        ("critical", QMessageBox.Icon.Critical),
        ("information", QMessageBox.Icon.Information),
        ("question", QMessageBox.Icon.Question),
    ):
        monkeypatch.setattr(QMessageBox, name, static(icon))
    timer = QTimer()
    timer.setInterval(10)
    timer.timeout.connect(recorder.poll)
    timer.start()
    yield recorder
    timer.stop()


def _act(qtbot, boxes: _Boxes, action: Callable[[], None]) -> List[BaseException]:
    """Run ``action``; return the errors that left the handler it reached."""
    escaped: List[BaseException] = []
    with qtbot.capture_exceptions() as caught:
        try:
            action()
        except Exception as exc:  # reported by the caller's assertion message
            escaped.append(exc)
        qtbot.wait(60)  # a box shown without a modal loop is answered here
    escaped.extend(value for _kind, value, _trace in caught)
    if boxes.failures:
        raise boxes.failures[0]
    return escaped


# --------------------------------------------------------------------------- #
# The window, its projects and the user's choices                             #
# --------------------------------------------------------------------------- #


@pytest.fixture
def window(qtbot, theme, english_on_a_spanish_system) -> Main_Window:
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    apply_theme(QApplication.instance(), theme, DEFAULT_STYLE)
    return main_window


def _project(colour: Tuple[int, int, int, int]) -> Document:
    document = Document(16, 16, palette=Palette([_BLACK, _WHITE, _RED]))
    document.frames[0].layers[0].buffer.fill_rect(0, 0, 3, 3, colour)
    return document


def _write_project(path: Path, colour: Tuple[int, int, int, int]) -> Path:
    pio.save_project(_project(colour), path)
    return path


def _open(window: Main_Window, path: Path) -> Document:
    document = window.open_document(str(path))
    assert window.active_document() is document
    return document


def _change(window: Main_Window) -> None:
    """Change one pixel of the open project and mark it modified."""
    tab = window.active_tab()
    assert tab is not None
    tab.document.frames[0].layers[0].buffer.set_pixel(8, 8, _GREEN)
    tab.stack.push(QUndoCommand("edit"))
    assert not tab.stack.isClean()


def _make_unopenable(document: Document) -> None:
    """Give the project a frame the product refuses on opening.

    No editing command does this: the frame's content is replaced directly by an
    empty group. The check that the product really refuses it is part of the
    set-up.
    """
    frame = document.add_frame()
    frame.layers[:] = [LayerGroup("G", [])]
    with pytest.raises(pio.ProjectIOError):
        pio.deserialize(json.loads(json.dumps(pio.serialize(document))))


def _chooser_returns(monkeypatch, path: Path) -> List[str]:
    """The user picks ``path`` in the Save chooser; return the calls made."""
    calls: List[str] = []

    def pick(*args: Any, **kwargs: Any) -> Tuple[str, str]:
        calls.append(str(path))
        return str(path), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(pick))
    return calls


def _tab_titles(window: Main_Window) -> List[str]:
    tabs = window._tab_widget
    return [tabs.tabText(index) for index in range(tabs.count())]


def _current_title(window: Main_Window) -> str:
    tabs = window._tab_widget
    return tabs.tabText(tabs.currentIndex())


def _modified(window: Main_Window) -> bool:
    tab = window.active_tab()
    assert tab is not None
    return not tab.stack.isClean()


def _listing(folder: Path) -> dict:
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _save_failed_text(name: str, reason: str) -> str:
    return f"Could not save {name}:\n{reason}"


@contextlib.contextmanager
def _read_only(path: Path) -> Iterator[None]:
    mode = stat.S_IMODE(path.stat().st_mode)
    os.chmod(path, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    try:
        yield
    finally:
        os.chmod(path, mode)


def _drop_on(window: Main_Window, path: Path) -> None:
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


# --------------------------------------------------------------------------- #
# Controls                                                                    #
# --------------------------------------------------------------------------- #


def _accessible_name(widget: QPushButton) -> str:
    interface = QAccessible.queryAccessibleInterface(widget)
    assert interface is not None
    return interface.text(QAccessible.Text.Name)


def _tab_to(start: QPushButton, goal: QPushButton) -> None:
    """Move keyboard focus from ``start`` to ``goal`` with the Tab key alone."""
    start.setFocus(Qt.FocusReason.TabFocusReason)
    for _ in range(4):
        focused = QApplication.focusWidget()
        assert focused is not None, "no widget holds keyboard focus"
        if focused is goal:
            return
        QTest.keyClick(focused, Qt.Key.Key_Tab)
    assert QApplication.focusWidget() is goal, "Tab never reaches the button"


def _check_buttons(qtbot, box: QMessageBox, theme: str) -> None:
    """Every button has an accessible name and a drawn focus indicator."""
    assert active_mode() == theme
    for button in box.buttons():
        assert _accessible_name(button).strip(), f"{_label(button)!r} has no name"
        assert_focus_rendered(qtbot, button, mode=theme)


def test_the_keyboard_checks_pass_on_the_unsaved_changes_prompt(
    qtbot, window: Main_Window, boxes: _Boxes, theme: str, tmp_path: Path
):
    """Control: the focus, name, Tab and activation checks work on a real box."""
    opened = _write_project(tmp_path / "open.pixproj", _RED)
    dropped = _write_project(tmp_path / "dropped.pixproj", _BLUE)
    _open(window, opened)
    _change(window)
    activated: List[str] = []

    def respond(box: QMessageBox, notice: _Notice) -> None:
        _check_buttons(qtbot, box, theme)
        by_name = {_label(b): b for b in box.buttons()}
        _tab_to(by_name["Save"], by_name["Discard"])
        box.buttonClicked.connect(lambda b: activated.append(_label(b)))
        QTest.keyClick(by_name["Discard"], Qt.Key.Key_Space)

    boxes.respond = respond
    escaped = _act(qtbot, boxes, lambda: _drop_on(window, dropped))

    assert boxes.titles == [_UNSAVED]
    assert activated == ["Discard"]
    assert _current_title(window) == "dropped.pixproj"
    assert not escaped, f"{escaped!r}"


@pytest.fixture
def case_sensitive_names(monkeypatch) -> str:
    """Make ``name.PIXPROJ`` a file that does not exist, whatever the system."""
    typed = "name.PIXPROJ"

    def is_typed(path: Any) -> bool:
        if not isinstance(path, (str, bytes, os.PathLike)):
            return False
        return os.path.basename(os.fsdecode(os.fspath(path))) == typed

    def absent(real: Callable[..., Any]) -> Callable[..., Any]:
        def call(path: Any, *args: Any, **kwargs: Any) -> Any:
            if is_typed(path):
                return False
            return real(path, *args, **kwargs)

        return call

    def missing(real: Callable[..., Any]) -> Callable[..., Any]:
        def call(path: Any, *args: Any, **kwargs: Any) -> Any:
            if is_typed(path):
                raise FileNotFoundError(2, "No such file", os.fsdecode(path))
            return real(path, *args, **kwargs)

        return call

    for name in ("exists", "isfile", "lexists"):
        monkeypatch.setattr(os.path, name, absent(getattr(os.path, name)))
    for name in ("stat", "lstat"):
        monkeypatch.setattr(os, name, missing(getattr(os, name)))
    return typed


def test_the_simulated_file_system_tells_the_two_names_apart(
    case_sensitive_names: str, tmp_path: Path
):
    """Control: the typed name is absent while the other one is there."""
    existing = tmp_path / "name.pixproj"
    existing.write_bytes(b"x")
    typed = tmp_path / case_sensitive_names

    assert existing.exists() and existing.is_file()
    assert not typed.exists() and not typed.is_file()
    assert not os.path.exists(typed)
    with pytest.raises(FileNotFoundError):
        os.stat(typed)


# --------------------------------------------------------------------------- #
# A failed save                                                               #
# --------------------------------------------------------------------------- #


def test_a_save_to_a_read_only_file_is_shown(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """A read-only project file: one notice, nothing written, still modified."""
    path = _write_project(tmp_path / "art.pixproj", _RED)
    _open(window, path)
    _change(window)
    before = path.read_bytes()
    tabs = _tab_titles(window)
    chooser = _chooser_returns(monkeypatch, path)

    with _read_only(path):
        escaped = _act(qtbot, boxes, window._save_action.trigger)

    assert chooser == [], "the file chooser opened"

    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; escaped: {escaped!r}"
    assert boxes.seen[0].text == _save_failed_text("art.pixproj", _DENIED)
    assert not escaped, f"an error left the save: {escaped!r}"
    assert path.read_bytes() == before
    assert _modified(window)
    assert _tab_titles(window) == tabs
    assert [p.name for p in tmp_path.glob("*.pixproj*")] == ["art.pixproj"]


def test_a_failed_save_as_keeps_the_previous_name(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """Save As into a folder that cannot be written names that file only."""
    path = _write_project(tmp_path / "art.pixproj", _RED)
    _open(window, path)
    _change(window)
    before = path.read_bytes()
    target = tmp_path / "no-such-folder" / "copy.pixproj"
    _chooser_returns(monkeypatch, target)

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; escaped: {escaped!r}"
    assert boxes.seen[0].text.split("\n")[0] == "Could not save copy.pixproj:"
    assert not escaped, f"an error left the save: {escaped!r}"
    assert not target.exists()
    assert path.read_bytes() == before
    assert _current_title(window) == "art.pixproj"
    tab = window.active_tab()
    assert tab is not None and tab.file_path == str(path.resolve())
    assert _modified(window)


def test_a_failed_save_says_the_file_name_and_no_folder(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """A project deep in long folders: the notice carries the file name only."""
    folder = tmp_path / "a-rather-long-folder-name" / "and-another-long-folder-name"
    folder.mkdir(parents=True)
    path = _write_project(folder / "art.pixproj", _RED)
    _open(window, path)
    _change(window)
    chooser = _chooser_returns(monkeypatch, path)

    with _read_only(path):
        escaped = _act(qtbot, boxes, window._save_action.trigger)

    assert chooser == [], "the file chooser opened"

    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; escaped: {escaped!r}"
    text = boxes.seen[0].text
    assert text.startswith("Could not save art.pixproj:")
    assert "long-folder-name" not in text and str(tmp_path) not in text
    assert not escaped, f"an error left the save: {escaped!r}"


def test_a_project_that_could_not_be_opened_again_is_not_written(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """A state the product refuses on opening: the notice, and no write."""
    path = _write_project(tmp_path / "art.pixproj", _RED)
    document = _open(window, path)
    _change(window)
    _make_unopenable(document)
    before = path.read_bytes()
    chooser = _chooser_returns(monkeypatch, path)

    escaped = _act(qtbot, boxes, window._save_action.trigger)

    assert chooser == [], "the file chooser opened"

    assert path.read_bytes() == before, "the refused project was written"
    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; escaped: {escaped!r}"
    assert boxes.seen[0].text == _save_failed_text("art.pixproj", _REFUSED)
    assert not escaped, f"an error left the save: {escaped!r}"
    assert window.active_document() is document
    assert _modified(window)


def test_a_refused_first_save_creates_no_file(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """A never-saved project in such a state: no file, the notice names it."""
    document = window.active_document()
    assert document is not None
    tab = window.active_tab()
    assert tab is not None
    tab.stack.push(QUndoCommand("edit"))
    _make_unopenable(document)
    path = tmp_path / "new.pixproj"
    _chooser_returns(monkeypatch, path)

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert not path.exists(), "the refused project was written"
    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; escaped: {escaped!r}"
    assert boxes.seen[0].text == _save_failed_text("new.pixproj", _REFUSED)
    assert not escaped, f"an error left the save: {escaped!r}"
    assert _modified(window)


def test_the_window_and_the_command_line_give_the_same_refusal_sentence(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """The window's English reason is the data layer's sentence."""
    reason = pio.SAVE_CHECK_REFUSED_REASON
    assert reason == _REFUSED
    document = window.active_document()
    assert document is not None
    _make_unopenable(document)
    _chooser_returns(monkeypatch, tmp_path / "new.pixproj")

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; escaped: {escaped!r}"
    assert boxes.seen[0].text.split("\n")[1:] == [reason]


def test_the_save_failed_button_works_from_the_keyboard(
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    monkeypatch,
    theme: str,
    tmp_path: Path,
):
    """The notice's button: accessible name, focus indicator, Space closes it."""
    path = _write_project(tmp_path / "art.pixproj", _RED)
    _open(window, path)
    _change(window)
    chooser = _chooser_returns(monkeypatch, path)
    activated: List[str] = []

    def respond(box: QMessageBox, notice: _Notice) -> None:
        _check_buttons(qtbot, box, theme)
        (button,) = box.buttons()
        button.setFocus(Qt.FocusReason.TabFocusReason)
        box.buttonClicked.connect(lambda b: activated.append(_label(b)))
        QTest.keyClick(button, Qt.Key.Key_Space)

    boxes.respond = respond
    with _read_only(path):
        escaped = _act(qtbot, boxes, window._save_action.trigger)

    assert chooser == [], "the file chooser opened"

    assert boxes.titles == [_SAVE_FAILED], f"{boxes.seen!r}; escaped: {escaped!r}"
    assert boxes.seen[0].buttons == ("OK",)
    assert activated == ["OK"]


def test_a_save_is_complete_when_the_decision_journal_cannot_be_updated(
    qtbot, window: Main_Window, boxes: _Boxes, tmp_path: Path
):
    """The file is written: no notice, not modified, and a drop goes on.

    A directory stands where the journal writes its temporary file, so removing
    the project's journal entry fails after the project file has been written.
    """
    path = _write_project(tmp_path / "art.pixproj", _RED)
    dropped = _write_project(tmp_path / "dropped.pixproj", _BLUE)
    _open(window, path)
    journal = window._decision_journal_path()
    assert tmp_path in journal.parents, "set-up: the user's journal would be written"
    key = str(path.resolve())
    write_record(journal, key, {}, AssetEditDecisions())
    journal.with_name(journal.name + ".tmp").mkdir()
    with pytest.raises(AssetDecisionJournalError):
        drop_record(journal, key)
    _change(window)

    escaped = _act(qtbot, boxes, window._save_action.trigger)

    assert not escaped, f"an error left the save: {escaped!r}"
    assert boxes.titles == [], f"{boxes.seen!r}"
    layer = pio.load_project(path).frames[0].layers[0]
    assert layer.buffer.get_pixel(8, 8) == _GREEN
    assert not _modified(window)
    assert key in load_journal(journal), "set-up: the entry was removed after all"

    # The save offered on a drop must count as done, or nothing opens.
    _change(window)
    tabs = _tab_titles(window)

    escaped = _act(qtbot, boxes, lambda: _drop_on(window, dropped))

    assert boxes.titles == [_UNSAVED], f"{boxes.seen!r}; {escaped!r}"
    assert not escaped, f"an error left the drop: {escaped!r}"
    assert _tab_titles(window) == tabs[:-1] + ["dropped.pixproj"]


# --------------------------------------------------------------------------- #
# The name of the saved file                                                  #
# --------------------------------------------------------------------------- #


def test_a_typed_name_with_another_extension_is_kept_whole(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """ "name.v2" is written as "name.v2.pixproj"; "name.pixproj" is untouched."""
    folder = tmp_path / "folder"
    folder.mkdir()
    existing = _write_project(folder / "name.pixproj", _BLUE)
    before = existing.read_bytes()
    _open(window, _write_project(tmp_path / "other.pixproj", _RED))
    _change(window)
    _chooser_returns(monkeypatch, folder / "name.v2")

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert not escaped, f"an error left the save: {escaped!r}"
    assert existing.read_bytes() == before, '"name.pixproj" was overwritten'
    written = folder / "name.v2.pixproj"
    assert sorted(p.name for p in folder.iterdir()) == [
        "name.pixproj",
        "name.v2.pixproj",
    ]
    layer = pio.load_project(written).frames[0].layers[0]
    assert layer.buffer.get_pixel(8, 8) == _GREEN
    assert boxes.titles == []
    assert not _modified(window)


def test_a_typed_name_ending_in_the_suffix_is_used_as_given(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """ "name.pixproj" is written as typed, with no second suffix."""
    folder = tmp_path / "folder"
    folder.mkdir()
    _change(window)
    _chooser_returns(monkeypatch, folder / "name.pixproj")

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert not escaped, f"{escaped!r}"
    assert [p.name for p in folder.iterdir()] == ["name.pixproj"]
    assert boxes.titles == []


# --------------------------------------------------------------------------- #
# Save As asks before it replaces a file the user did not name                #
# --------------------------------------------------------------------------- #


@dataclass
class _Replace:
    """The set-up in which "name.PIXPROJ" would be written over "name.pixproj"."""

    folder: Path
    existing: Path
    before: dict
    snapshots: List[dict]


@pytest.fixture
def replacing(
    window: Main_Window,
    monkeypatch,
    case_sensitive_names: str,
    tmp_path: Path,
) -> _Replace:
    folder = tmp_path / "folder"
    folder.mkdir()
    existing = _write_project(folder / "name.pixproj", _BLUE)
    _open(window, _write_project(tmp_path / "other.pixproj", _RED))
    _change(window)
    _chooser_returns(monkeypatch, folder / case_sensitive_names)
    return _Replace(folder, existing, _listing(folder), [])


def _answering(
    replacing: _Replace, answer: Callable[[QMessageBox], None]
) -> Callable[[QMessageBox, _Notice], None]:
    def respond(box: QMessageBox, notice: _Notice) -> None:
        replacing.snapshots.append(_listing(replacing.folder))
        answer(box)

    return respond


def _assert_nothing_changed(window: Main_Window, replacing: _Replace) -> None:
    tab = window.active_tab()
    assert tab is not None
    assert _listing(replacing.folder) == replacing.before
    assert _current_title(window) == "other.pixproj"
    assert tab.file_path is not None and tab.file_path.endswith("other.pixproj")
    assert _modified(window)


def test_save_as_asks_before_replacing_a_file_the_user_did_not_name(
    qtbot, window: Main_Window, boxes: _Boxes, replacing: _Replace
):
    """The prompt's title, text and buttons; "Cancel" is the default."""
    boxes.respond = _answering(replacing, lambda box: _click(box, "Cancel"))

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert boxes.titles == [_REPLACE_TITLE], f"{boxes.seen!r}; escaped: {escaped!r}"
    prompt = boxes.seen[0]
    assert prompt.text == (
        "The project will be saved as name.pixproj, which already exists. "
        "Do you want to replace it?"
    )
    assert prompt.buttons == ("Cancel", "Replace")
    assert prompt.default == "Cancel"
    assert replacing.snapshots == [replacing.before], "written before the answer"
    assert not escaped, f"{escaped!r}"


@pytest.mark.parametrize("how", ["cancel", "escape", "enter", "close"])
def test_cancelling_the_replace_prompt_leaves_everything_as_it_was(
    how: str,
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    replacing: _Replace,
):
    """Cancel, Escape, Enter (the default) and closing the prompt write nothing."""
    answers = {
        "cancel": lambda box: _click(box, "Cancel"),
        "escape": lambda box: QTest.keyClick(box, Qt.Key.Key_Escape),
        "enter": lambda box: QTest.keyClick(box, Qt.Key.Key_Return),
        "close": lambda box: box.close(),
    }
    boxes.respond = _answering(replacing, answers[how])

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert boxes.titles == [_REPLACE_TITLE], f"{boxes.seen!r}; escaped: {escaped!r}"
    _assert_nothing_changed(window, replacing)
    assert not escaped, f"{escaped!r}"


def test_replace_saves_over_the_named_file(
    qtbot, window: Main_Window, boxes: _Boxes, replacing: _Replace
):
    """ "Replace" writes the open project to "name.pixproj", which opens."""
    boxes.respond = _answering(replacing, lambda box: _click(box, "Replace"))

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert boxes.titles == [_REPLACE_TITLE], f"{boxes.seen!r}; escaped: {escaped!r}"
    layer = pio.load_project(replacing.existing).frames[0].layers[0]
    assert layer.buffer.get_pixel(0, 0) == _RED
    assert layer.buffer.get_pixel(8, 8) == _GREEN
    assert not _modified(window)
    assert not escaped, f"{escaped!r}"


def test_no_second_prompt_when_the_user_named_the_file(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """The chooser's own prompt confirmed "name.pixproj": no further question."""
    existing = _write_project(tmp_path / "name.pixproj", _BLUE)
    _change(window)
    _chooser_returns(monkeypatch, existing)

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert boxes.titles == [], f"{boxes.seen!r}"
    assert not escaped, f"{escaped!r}"
    layer = pio.load_project(existing).frames[0].layers[0]
    assert layer.buffer.get_pixel(8, 8) == _GREEN


def test_the_replace_prompt_always_asks(
    qtbot, window: Main_Window, boxes: _Boxes, replacing: _Replace
):
    """No "Don't ask again", asked again next time, no confirmations entry."""

    def confirmations() -> List[Tuple[Any, str]]:
        window._project_prefs_menu.aboutToShow.emit()
        return [(a.data(), a.text()) for a in window._project_prefs_menu.actions()]

    before = confirmations()
    boxes.respond = _answering(replacing, lambda box: _click(box, "Cancel"))

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)
    escaped += _act(qtbot, boxes, window._save_as_action.trigger)

    assert boxes.titles == [_REPLACE_TITLE, _REPLACE_TITLE], f"{boxes.seen!r}"
    assert not any(notice.has_checkbox for notice in boxes.seen)
    assert not any("ask" in b.lower() for n in boxes.seen for b in n.buttons)
    assert confirmations() == before
    assert not any("replace" in text.lower() for _data, text in confirmations())
    _assert_nothing_changed(window, replacing)
    assert not escaped, f"{escaped!r}"


@pytest.mark.parametrize("target", ["Replace", "Cancel"])
def test_the_replace_prompt_works_from_the_keyboard(
    target: str,
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    replacing: _Replace,
    theme: str,
):
    """Tab moves between the two buttons; the focused one is activated by Space."""
    activated: List[str] = []

    def answer(box: QMessageBox) -> None:
        _check_buttons(qtbot, box, theme)
        by_name = {_label(b): b for b in box.buttons()}
        other = "Cancel" if target == "Replace" else "Replace"
        _tab_to(by_name[target], by_name[other])
        _tab_to(by_name[other], by_name[target])
        box.buttonClicked.connect(lambda b: activated.append(_label(b)))
        QTest.keyClick(by_name[target], Qt.Key.Key_Space)

    boxes.respond = _answering(replacing, answer)

    escaped = _act(qtbot, boxes, window._save_as_action.trigger)

    assert boxes.titles == [_REPLACE_TITLE], f"{boxes.seen!r}; escaped: {escaped!r}"
    assert activated == [target]
    if target == "Cancel":
        _assert_nothing_changed(window, replacing)
    else:
        assert not _modified(window)
    assert not escaped, f"{escaped!r}"


# --------------------------------------------------------------------------- #
# A failed save while a dropped project opens                                 #
# --------------------------------------------------------------------------- #


def _assert_drop_refused(
    window: Main_Window,
    boxes: _Boxes,
    escaped: List[BaseException],
    document: Document,
    tabs: List[str],
    opened: Path,
    before: bytes,
    reason: str,
) -> None:
    assert boxes.titles == [_UNSAVED, _SAVE_FAILED], (
        f"{boxes.seen!r}; errors that left the drop: {escaped!r}; "
        f"tabs now: {_tab_titles(window)!r}"
    )
    assert boxes.seen[1].text == _save_failed_text("open.pixproj", reason)
    assert not any("dropped.pixproj" in n.text for n in boxes.of(_SAVE_FAILED))
    assert boxes.of("Open Failed") == []
    assert not escaped, f"an error left the drop: {escaped!r}"
    assert _tab_titles(window) == tabs, "the dropped project was opened"
    assert window.active_document() is document
    assert _modified(window)
    assert opened.read_bytes() == before


def test_a_failed_save_before_a_dropped_project_names_the_open_file(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """A read-only open file: "Save Failed", never "Open Failed", no open."""
    opened = _write_project(tmp_path / "open.pixproj", _RED)
    dropped = _write_project(tmp_path / "dropped.pixproj", _BLUE)
    document = _open(window, opened)
    _change(window)
    before = opened.read_bytes()
    tabs = _tab_titles(window)
    chooser = _chooser_returns(monkeypatch, opened)

    with _read_only(opened):
        escaped = _act(qtbot, boxes, lambda: _drop_on(window, dropped))

    assert chooser == [], "the file chooser opened"

    _assert_drop_refused(
        window, boxes, escaped, document, tabs, opened, before, _DENIED
    )


def test_a_refused_save_before_a_dropped_project_is_a_save_failure(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """An open project that could not be opened again: the same, with its reason."""
    opened = _write_project(tmp_path / "open.pixproj", _RED)
    dropped = _write_project(tmp_path / "dropped.pixproj", _BLUE)
    document = _open(window, opened)
    _change(window)
    _make_unopenable(document)
    before = opened.read_bytes()
    tabs = _tab_titles(window)
    chooser = _chooser_returns(monkeypatch, opened)

    escaped = _act(qtbot, boxes, lambda: _drop_on(window, dropped))

    assert chooser == [], "the file chooser opened"

    _assert_drop_refused(
        window, boxes, escaped, document, tabs, opened, before, _REFUSED
    )
