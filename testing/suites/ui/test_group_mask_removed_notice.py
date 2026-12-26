"""Opening a project whose group mask does not match the canvas size.

Such a file is what resizing a canvas used to leave behind: the layers follow
the new size and the mask of a group keeps the old one. Opened through File >
Open or by dropping it on the window, the project is shown without that mask and
the user is told once which groups lost one; the project is marked modified and
has nothing to undo. A file that is refused for another reason shows the
ordinary "Open Failed" notice and nothing about groups.

The files are built here: a document with patterned masks is resized, each
group's mask is put back as it was, and the result is written with the project
serialiser.

Every message box the window raises is a real box, answered by a timer the
moment it is on screen, with a watchdog, so nothing can block the run. The file
chooser is replaced by the path the user would have picked. All files are
written under pytest's ``tmp_path``.

The tests run in the light and in the dark theme. The window applies the light
theme when it is built, so the theme under test is applied again after it.
"""

from __future__ import annotations

import contextlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, List, Optional, Tuple

import numpy as np
import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import QAccessible, QDropEvent, QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from pytestqt.exceptions import TimeoutError as QtBotTimeoutError

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic.document import Document, LayerGroup
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.pixel_chrome import active_mode
from pixelart_creator.ui.theme import DEFAULT_STYLE, apply_theme
from testing.suites.ui.focus_helpers import assert_focus_rendered

_TITLE = "Group Mask Removed"
_ONE = "The mask of this group did not match the canvas size and was removed:\nG"
_TWO = (
    "The masks of these 2 groups did not match the canvas size and were removed:"
    "\nG1\nG2"
)
_OPEN_FAILED = "Open Failed"

_BLACK = (0, 0, 0, 255)
_WHITE = (255, 255, 255, 255)

_TITLE_PROPERTY = "titleGivenByTheProduct"
_WATCHDOG_MS = 8000

# How long a box may take to close after Escape. The later click comes after
# about 100 ms; the bound stays well under the watchdog's, so the watchdog cannot
# be what closes the box during the wait.
_ESCAPE_CLOSE_MS = 3000
_ESCAPE_WAYS = ("escape", "delayed-escape")


# --------------------------------------------------------------------------- #
# Message boxes: real, recorded, answered                                     #
# --------------------------------------------------------------------------- #


@dataclass
class _Notice:
    """What one message box showed while it was on screen."""

    title: str
    text: str
    buttons: Tuple[str, ...]


def _label(button: Any) -> str:
    return button.text().replace("&", "")


class _Boxes:
    """Record and answer every message box; never leave one on screen."""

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
        notice = _Notice(
            title=box.property(_TITLE_PROPERTY) or box.windowTitle(),
            text=box.text(),
            buttons=tuple(sorted(_label(b) for b in box.buttons())),
        )
        self.seen.append(notice)
        try:
            if self.respond is not None:
                self.respond(box, notice)
            elif len(box.buttons()) == 1:
                box.buttons()[0].click()
        except BaseException as exc:  # raised by the test after the action
            self.failures.append(exc)
        if box.isVisible():
            box.done(int(QMessageBox.StandardButton.Cancel))

    @property
    def titles(self) -> List[str]:
        return [notice.title for notice in self.seen]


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


def _answer_escape_later(monkeypatch) -> List[QMessageBox]:
    """Make Escape on a one-button box click its button a moment after the key.

    Qt answers Escape this way on macOS, with ``animateClick``. Patching it in
    runs the same wait on every system. Returns the boxes answered this way.
    """
    answered: List[QMessageBox] = []
    real_key_press = QMessageBox.keyPressEvent

    def key_press(self: QMessageBox, event: Any) -> None:
        if not event.matches(QKeySequence.StandardKey.Cancel):
            real_key_press(self, event)
            return
        (button,) = self.buttons()
        answered.append(self)
        button.animateClick()

    monkeypatch.setattr(QMessageBox, "keyPressEvent", key_press)
    return answered


def _press_escape(qtbot, box: QMessageBox) -> None:
    """Send Escape and give the box ``_ESCAPE_CLOSE_MS`` to close.

    The wait does not judge: the caller asserts that the box is closed, and one
    that never closes is still on screen when the wait ends.
    """
    QTest.keyClick(box, Qt.Key.Key_Escape)
    with contextlib.suppress(QtBotTimeoutError):
        qtbot.waitUntil(lambda: not box.isVisible(), timeout=_ESCAPE_CLOSE_MS)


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


@pytest.fixture
def window(qtbot, theme, english_on_a_spanish_system) -> Main_Window:
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    apply_theme(QApplication.instance(), theme, DEFAULT_STYLE)
    main_window.resize(1200, 800)
    main_window.show()
    qtbot.waitExposed(main_window)
    return main_window


# --------------------------------------------------------------------------- #
# Files                                                                       #
# --------------------------------------------------------------------------- #


def _pattern(width: int, height: int, seed: int) -> PixelBuffer:
    buffer = PixelBuffer(width, height, ColorMode.RGBA)
    values = (np.arange(width * height * 4) * 7 + seed * 31) % 251
    buffer.data[:, :, :] = values.astype(np.uint8).reshape((height, width, 4))
    return buffer


def _walk(nodes: List[Any]) -> Iterator[Any]:
    for node in nodes:
        yield node
        if isinstance(node, LayerGroup):
            yield from _walk(node.children)


def _original(groups: Tuple[str, ...] = ("G",), frames: int = 1) -> Document:
    """8 x 6: "Background", and "L1" in the named groups, all of them masked."""
    document = Document(8, 6, palette=Palette([_BLACK, _WHITE]))
    background = document.frames[0].layers[0]
    background.name = "Background"
    background.buffer.data[:, :] = _pattern(8, 6, 3).data
    background.mask = _pattern(8, 6, 4)
    layer = document.add_layer("L1")
    layer.buffer.data[:, :] = _pattern(8, 6, 5).data
    layer.mask = _pattern(8, 6, 6)
    node: Any = layer
    for number, name in enumerate(reversed(groups)):
        node = LayerGroup(name, [node])
        node.mask = _pattern(8, 6, number + 1)
    document.frames[0].layers[1] = node
    for _ in range(frames - 1):
        document.make_duplicate_frame_command(0).execute()
    return document


def _resized(document: Document, width: int, height: int) -> Document:
    """Resize the canvas and leave every group with the mask it had before."""
    groups = [
        (node, node.mask)
        for frame in document.frames
        for node in _walk(frame.layers)
        if isinstance(node, LayerGroup)
    ]
    document.resize_canvas(width, height)
    for group, mask in groups:
        group.mask = mask
    return document


def _write(document: Document, path: Path) -> Path:
    path.write_text(json.dumps(pio.serialize(document)), encoding="utf-8")
    return path


def _stale_file(
    path: Path,
    groups: Tuple[str, ...] = ("G",),
    frames: int = 1,
    size: Tuple[int, int] = (4, 3),
) -> Tuple[Path, Document]:
    document = _resized(_original(groups, frames), *size)
    return _write(document, path), document


# --------------------------------------------------------------------------- #
# Opening                                                                     #
# --------------------------------------------------------------------------- #


def _open_from_the_menu(window: Main_Window, monkeypatch, path: Path) -> None:
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(path), "")),
    )
    window._open_action.trigger()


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


_WAYS = ["menu", "drop"]


def _open_by(
    how: str, qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, path: Path
) -> List[BaseException]:
    if how == "menu":
        return _act(
            qtbot, boxes, lambda: _open_from_the_menu(window, monkeypatch, path)
        )
    return _act(qtbot, boxes, lambda: _drop_on(window, path))


def _tab_title(window: Main_Window) -> str:
    tabs = window._tab_widget
    return tabs.tabText(tabs.currentIndex())


def _assert_shown_once(boxes: _Boxes, escaped: List[BaseException], text: str) -> None:
    assert not escaped, f"an error left the open: {escaped!r}"
    assert boxes.titles == [_TITLE], f"{boxes.seen!r}"
    assert boxes.seen[0].text == text
    assert boxes.seen[0].buttons == ("OK",)


def _assert_opened_without_masks(
    window: Main_Window, stored: Document, groups: Tuple[str, ...]
) -> None:
    opened = window.active_document()
    assert opened is not None
    assert (opened.width, opened.height) == (stored.width, stored.height)
    assert len(opened.frames) == len(stored.frames)
    for got_frame, want_frame in zip(opened.frames, stored.frames):
        got = list(_walk(got_frame.layers))
        want = list(_walk(want_frame.layers))
        assert [n.name for n in got] == [n.name for n in want]
        for node, source in zip(got, want):
            if isinstance(node, LayerGroup):
                assert node.name in groups and node.mask is None
            else:
                assert node.buffer == source.buffer
                assert node.mask == source.mask
    tab = window.active_tab()
    assert tab is not None
    assert not tab.stack.isClean(), "the project is not marked as modified"
    assert tab.stack.count() == 0, "there is something to undo"


# --------------------------------------------------------------------------- #
# Controls                                                                    #
# --------------------------------------------------------------------------- #


def _check_ok_button(qtbot, box: QMessageBox, theme: str) -> None:
    """One "OK": accessible name, drawn focus indicator, Space closes the box."""
    assert active_mode() == theme
    (button,) = box.buttons()
    interface = QAccessible.queryAccessibleInterface(button)
    assert interface is not None
    assert interface.text(QAccessible.Text.Name).strip(), "the button has no name"
    assert_focus_rendered(qtbot, button, mode=theme)
    button.setFocus(Qt.FocusReason.TabFocusReason)
    assert QApplication.focusWidget() is button, "the button cannot take focus"
    QTest.keyClick(button, Qt.Key.Key_Space)
    assert not box.isVisible(), "Space did not close the notice"


@pytest.mark.parametrize("how", _WAYS)
def test_a_file_with_fitting_group_masks_opens_without_a_notice(
    how: str,
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    monkeypatch,
    tmp_path: Path,
):
    """Control: the same builder and the same way of opening, nothing stale."""
    path = _write(_original(), tmp_path / "art.pixproj")

    escaped = _open_by(how, qtbot, window, boxes, monkeypatch, path)

    assert not escaped, f"{escaped!r}"
    assert boxes.titles == [], f"{boxes.seen!r}"
    assert _tab_title(window) == "art.pixproj"


# --------------------------------------------------------------------------- #
# The notice                                                                  #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("how", _WAYS)
@pytest.mark.parametrize(
    "groups, frames, size, text",
    [
        (("G",), 1, (4, 3), _ONE),
        (("G1", "G2"), 1, (16, 12), _TWO),
        (("G",), 2, (4, 3), _ONE),
    ],
    ids=["one-group", "nested-groups", "two-frames"],
)
def test_a_wrong_size_group_mask_is_removed_and_the_user_is_told_once(
    groups: Tuple[str, ...],
    frames: int,
    size: Tuple[int, int],
    text: str,
    how: str,
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    monkeypatch,
    tmp_path: Path,
):
    """Shown after the project is on screen; modified; nothing to undo."""
    path, stored = _stale_file(tmp_path / "art.pixproj", groups, frames, size)
    shown_behind: List[str] = []

    def respond(box: QMessageBox, notice: _Notice) -> None:
        shown_behind.append(_tab_title(window))
        box.buttons()[0].click()

    boxes.respond = respond

    escaped = _open_by(how, qtbot, window, boxes, monkeypatch, path)

    _assert_shown_once(boxes, escaped, text)
    assert shown_behind == ["art.pixproj"], "the notice came before the project"
    _assert_opened_without_masks(window, stored, groups)


@pytest.mark.parametrize(
    "groups, names",
    [(("G",), ["G"]), (("G1", "G2"), ["G1", "G2"])],
    ids=["one-name", "two-names"],
)
def test_the_window_and_the_data_layer_say_the_same_in_english(
    groups: Tuple[str, ...],
    names: List[str],
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    monkeypatch,
    tmp_path: Path,
):
    """The notice's English text is the data layer's message for those names."""
    expected = pio.group_masks_removed_message(names)
    path, _stored = _stale_file(tmp_path / "art.pixproj", groups)

    escaped = _open_by("menu", qtbot, window, boxes, monkeypatch, path)

    _assert_shown_once(boxes, escaped, expected)


@pytest.mark.parametrize("how", [*_ESCAPE_WAYS, "close", "keyboard"])
def test_the_notice_is_left_by_escape_close_or_its_button(
    how: str,
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    monkeypatch,
    theme: str,
    tmp_path: Path,
):
    """Each way closes the one notice and leaves the project open.

    "delayed-escape" is Escape answered by a click that comes after the key.
    """
    path, stored = _stale_file(tmp_path / "art.pixproj")
    delayed = how == "delayed-escape"
    later = _answer_escape_later(monkeypatch) if delayed else []

    def respond(box: QMessageBox, notice: _Notice) -> None:
        if how == "keyboard":
            _check_ok_button(qtbot, box, theme)
            return
        if how in _ESCAPE_WAYS:
            _press_escape(qtbot, box)
        else:
            box.close()
        assert not box.isVisible(), f"{how} did not close the notice"

    boxes.respond = respond

    escaped = _open_by("menu", qtbot, window, boxes, monkeypatch, path)

    _assert_shown_once(boxes, escaped, _ONE)
    assert len(later) == int(delayed), "Escape was not answered by a later click"
    _assert_opened_without_masks(window, stored, ("G",))


def test_the_saved_project_opens_without_a_notice(
    qtbot, window: Main_Window, boxes: _Boxes, monkeypatch, tmp_path: Path
):
    """Saving what was opened writes no mask for the group; no second notice."""
    path, _stored = _stale_file(tmp_path / "art.pixproj")
    escaped = _open_by("menu", qtbot, window, boxes, monkeypatch, path)
    _assert_shown_once(boxes, escaped, _ONE)
    saved = tmp_path / "saved.pixproj"

    window.save_document(str(saved))
    escaped = _open_by("menu", qtbot, window, boxes, monkeypatch, saved)

    assert not escaped, f"{escaped!r}"
    assert boxes.titles == [_TITLE], "a second notice was shown"
    assert _tab_title(window) == "saved.pixproj"
    (group,) = [
        node
        for node in _walk(pio.load_project(saved).frames[0].layers)
        if isinstance(node, LayerGroup)
    ]
    assert group.mask is None


# --------------------------------------------------------------------------- #
# Files refused for another reason                                            #
# --------------------------------------------------------------------------- #


def _layer_mask_of_the_old_size() -> Document:
    document = _original()
    layer = document.frames[0].layers[1].children[0]
    mask = layer.mask
    _resized(document, 4, 3)
    layer.mask = mask
    return document


def _layer_pixels_of_the_old_size() -> Document:
    document = _original()
    layer = document.frames[0].layers[1].children[0]
    buffer = layer.buffer
    _resized(document, 4, 3)
    layer.buffer = buffer
    return document


@pytest.mark.parametrize("how", _WAYS)
@pytest.mark.parametrize(
    "build",
    [_layer_mask_of_the_old_size, _layer_pixels_of_the_old_size],
    ids=["layer-mask", "layer-pixels"],
)
def test_a_file_refused_for_a_layer_shows_no_group_mask_notice(
    build: Callable[[], Document],
    how: str,
    qtbot,
    window: Main_Window,
    boxes: _Boxes,
    monkeypatch,
    tmp_path: Path,
):
    """A layer's own wrong size: "Open Failed" alone, and the project stays out."""
    path = _write(build(), tmp_path / "art.pixproj")
    before = window.active_document()

    escaped = _open_by(how, qtbot, window, boxes, monkeypatch, path)

    assert not escaped, f"{escaped!r}"
    assert boxes.titles == [_OPEN_FAILED], f"{boxes.seen!r}"
    assert boxes.seen[0].text.startswith("Could not open art.pixproj:\n")
    assert window.active_document() is before
