"""The timelapse recording after a jump that removes the oldest undo steps.

``REQ-P9-LOGIC-017``, ``REQ-P9-LOGIC-019``, ``REQ-P9-UI-021``,
``REQ-P9-UI-022`` and ``REQ-P6-LOGIC-035``. A jump to a checkpoint can remove
the oldest steps of the history: the recorded frames whose state can no longer be
reached leave, the user is told how many and why, and the rest still plays.

Two kinds of test, named in the section they stand in:

* **The control alone.** ``Timelapse_Controls`` over a real ``QUndoStack`` whose
  commands write into a real document. The removal is stood in for: the stack
  loses its oldest steps while its signals are blocked, and the control is then
  told with ``steps_removed(count)``. These need the control only.
* **The window.** ``Main_Window`` with a real conversion, the **Checkpoints…**
  command and its jump, on a small drawing with the limit on jumps lowered so
  that the same steps go as on a full-size one. These need the control and the
  window's call to it.

A played picture is read from ``frameReady``. The tests run under the light and
the dark theme; the only files written are under ``tmp_path``.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

import numpy as np
import pytest
from PySide6.QtCore import QCoreApplication, Qt, QTranslator
from PySide6.QtGui import QUndoCommand, QUndoStack
from PySide6.QtWidgets import QAbstractButton, QApplication, QFileDialog

from pixelart_creator.data.timelapse_io import load_session_payload
from pixelart_creator.logic.document import Document, iter_layers
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.timelapse_controls import Timelapse_Controls
from pixelart_creator.ui.tools import PencilTool
from testing.suites.ui._ui_helpers import prepare_for_click, real_click_pixel
from testing.suites.ui.conftest import RED
from testing.suites.ui.test_checkpoint_dialog import (  # noqa: F401 (boxes)
    _Boxes,
    _convert,
    _jump,
    _record,
    _saved,
    _set_limit,
    boxes,
)

#: The shipped notice for frames lost to an undone and replaced edit.
_REPLACED = (
    "%n frame(s) were dropped because the edits they recorded "
    "were undone and replaced."
)
_REPLACED_WORDS = "undone and replaced"

#: The words of the new notice are not fixed. Its reason is: a jump removed them.
_JUMP_WORD = "jump"

#: The values of the large history's seven steps, and of jump 3.
_LARGE_HISTORY = (10, 20, 30, 40, 50, 60, 70)
_JUMP_3 = 80
_REMOVED_BY_JUMP_3 = 5

_OPEN = "\u27e6"
_CLOSE = "\u27e7"


# --------------------------------------------------------------------------- #
# The control alone                                                           #
# --------------------------------------------------------------------------- #


def _cell(document: Document) -> np.ndarray:
    return iter_layers(document.frames[0].layers)[-1].buffer.data


class _Step(QUndoCommand):
    """One step: the red value of pixel (0, 0) goes from ``before`` to ``after``."""

    def __init__(self, document: Document, before: int, after: int) -> None:
        super().__init__()
        self._document = document
        self.before = before
        self.after = after

    def redo(self) -> None:
        _cell(self._document)[0, 0] = (self.after, 0, 0, 255)

    def undo(self) -> None:
        _cell(self._document)[0, 0] = (self.before, 0, 0, 255)


class _History:
    """A document with its undo stack."""

    def __init__(self) -> None:
        self.document = Document(8, 8)
        self.stack = QUndoStack()

    def edit(self, value: int) -> None:
        before = int(_cell(self.document)[0, 0, 0])
        self.stack.push(_Step(self.document, before, value))

    def remove_oldest(self, count: int) -> None:
        """Lose the ``count`` oldest steps without any listener seeing it."""
        steps = [self.stack.command(i) for i in range(count, self.stack.count())]
        kept = [(step.before, step.after) for step in steps]
        index = self.stack.index() - count
        self.stack.blockSignals(True)
        self.stack.clear()
        for before, after in kept:
            self.stack.push(_Step(self.document, before, after))
        self.stack.setIndex(index)
        self.stack.blockSignals(False)


def _render(document: Document) -> np.ndarray:
    return np.array(_cell(document), copy=True)


def _click(qtbot, button: QAbstractButton) -> None:
    assert button.isVisible() and button.isEnabled(), button.text()
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)


def _bind(controls: Timelapse_Controls, history: _History) -> None:
    controls.bind_undo_stack(
        history.stack,
        document_getter=lambda: history.document,
        document_id=id(history.document),
    )


def _controls(qtbot, history: _History) -> Timelapse_Controls:
    """A shown control bound to ``history``, recording switched off."""
    controls = Timelapse_Controls()
    qtbot.addWidget(controls)
    controls.set_renderer(_render)
    _bind(controls, history)
    controls.show()
    return controls


def _recording(
    qtbot, values: Sequence[int] = _LARGE_HISTORY
) -> Tuple[Timelapse_Controls, _History]:
    """A control that has recorded one frame for each of ``values``."""
    history = _History()
    controls = _controls(qtbot, history)
    _click(qtbot, controls._record_button)
    for value in values:
        history.edit(value)
    assert controls.frame_count() == len(values)
    return controls, history


def _jump_removing(
    controls: Timelapse_Controls,
    history: _History,
    count: int = _REMOVED_BY_JUMP_3,
    value: int = _JUMP_3,
) -> None:
    """Push the jump, remove ``count`` oldest steps, tell the control."""
    history.edit(value)
    history.remove_oldest(count)
    controls.steps_removed(count)


def _played_arrays(qtbot, controls: Timelapse_Controls) -> List[np.ndarray]:
    """Press Play and return every picture shown until it stops."""
    shown: List[np.ndarray] = []

    def _note(array: np.ndarray) -> None:
        shown.append(np.array(array, copy=True))

    controls.frameReady.connect(_note)
    try:
        controls._speed_combo.setCurrentIndex(controls._speed_combo.count() - 1)
        _click(qtbot, controls._play_button)
        assert controls._play_button.isChecked(), "Play did not start"
        qtbot.waitUntil(lambda: not controls._play_button.isChecked(), timeout=15000)
    finally:
        controls.frameReady.disconnect(_note)
    return shown


def _played(qtbot, controls: Timelapse_Controls) -> List[int]:
    return [int(array[0, 0, 0]) for array in _played_arrays(qtbot, controls)]


def _ids(controls: Timelapse_Controls) -> List[str]:
    return [frame.frame_id for frame in controls.session().frames]


def _positions(controls: Timelapse_Controls) -> List[Tuple[int, int]]:
    return [(frame.index, frame.command_id) for frame in controls.session().frames]


def test_req_p9_logic_017_the_frames_after_the_removed_steps_stay_and_play(
    qtbot, mute_message_boxes
):
    """Control alone.

    REQ-P9-LOGIC-017: four stay, same identity, same picture.
    """
    controls, history = _recording(qtbot)
    before = _ids(controls)

    history.edit(_JUMP_3)
    pushed = _ids(controls)
    history.remove_oldest(_REMOVED_BY_JUMP_3)
    controls.steps_removed(_REMOVED_BY_JUMP_3)

    assert pushed[:-1] == before
    assert _ids(controls) == pushed[-4:], "the removal changed or recorded a frame"
    assert _positions(controls) == [(0, 0), (1, 1), (2, 2), (3, 3)]
    assert controls._count_label.text() == "Recorded frames: 4"
    assert _played(qtbot, controls) == [50, 60, 70, 80]
    assert mute_message_boxes == []


def test_req_p9_logic_019_recording_goes_on_right_after_a_removal(
    qtbot, mute_message_boxes
):
    """Control alone.

    REQ-P9-LOGIC-019, -017: one more edit, then everything undone.
    """
    controls, history = _recording(qtbot)
    _jump_removing(controls, history)

    history.edit(90)
    assert controls.frame_count() == 5
    assert _played(qtbot, controls) == [50, 60, 70, 80, 90]

    history.stack.setIndex(0)
    assert controls.frame_count() == 5, "an Undo changed the recording"
    assert _played(qtbot, controls) == [50, 60, 70, 80, 90]

    history.edit(95)
    assert _played(qtbot, controls) == [50, 95]
    assert mute_message_boxes == []


def test_req_p9_logic_017_recording_switched_off_before_the_removal(
    qtbot, mute_message_boxes
):
    """Control alone.

    REQ-P9-LOGIC-017: the frames move although nothing is being recorded.
    """
    controls, history = _recording(qtbot)
    before = _ids(controls)
    _click(qtbot, controls._record_button)
    assert not controls.is_recording()

    _jump_removing(controls, history)

    assert _ids(controls) == before[-3:]
    assert _positions(controls) == [(0, 0), (1, 1), (2, 2)]
    assert _played(qtbot, controls) == [50, 60, 70]
    assert mute_message_boxes == []


def test_req_p9_logic_017_a_recording_of_another_document_loses_nothing(
    qtbot, mute_message_boxes
):
    """Control alone.

    REQ-P9-LOGIC-017: the steps removed are those of a different document.
    """
    controls, history = _recording(qtbot)
    session = controls.session()
    other = _History()
    _bind(controls, other)
    for value in (1, 2, 3, 4, 5, 6, 7):
        other.edit(value)
    dropped: List[int] = []
    controls.framesDropped.connect(dropped.append)

    _jump_removing(controls, other)

    assert controls.session() == session
    assert dropped == []
    assert _JUMP_WORD not in controls._reason_label.text()
    _bind(controls, history)
    assert _played(qtbot, controls) == list(_LARGE_HISTORY)
    assert mute_message_boxes == []


# --------------------------------------------------------------------------- #
# The control alone: the notice                                               #
# --------------------------------------------------------------------------- #


def _shown_notice(controls: Timelapse_Controls) -> str:
    """The text the user reads; also what a screen reader is given."""
    label = controls._reason_label
    assert label.text(), "there is no notice"
    assert label.isVisible(), f"the notice is on a hidden label: {label.text()!r}"
    assert label.accessibleDescription() == label.text()
    assert label.accessibleName()
    return label.text()


def _replaced_notice(number: int) -> str:
    return _REPLACED.replace("%n", str(number))


def test_req_p9_ui_021_the_user_sees_that_replaced_edits_dropped_frames(qtbot):
    """Control alone.

    REQ-P9-UI-021: undo past recorded frames, then edit.
    """
    controls, history = _recording(qtbot, (10, 20, 30))
    history.stack.undo()
    history.stack.undo()

    history.edit(40)

    assert _replaced_notice(2) in _shown_notice(controls)


def test_req_p9_ui_021_the_notice_names_the_jump_and_the_number(qtbot):
    """Control alone.

    REQ-P9-UI-021: the new reason, not the old one.
    """
    controls, history = _recording(qtbot)

    _jump_removing(controls, history)

    text = _shown_notice(controls)
    assert "4" in text and _JUMP_WORD in text, text
    assert _REPLACED_WORDS not in text, text
    assert controls._count_label.text() == "Recorded frames: 4"
    assert controls._play_button.isEnabled()

    history.edit(90)
    assert _JUMP_WORD not in controls._reason_label.text(), "the edit kept the notice"


def _undone_edit_4_then_jump_3(qtbot) -> Timelapse_Controls:
    controls, history = _recording(qtbot)
    history.stack.undo()
    _jump_removing(controls, history)
    return controls


def test_req_p9_ui_021_both_reasons_each_with_its_own_number(qtbot, mute_message_boxes):
    """Control alone.

    REQ-P9-UI-021: one replaced, four removed, three left.
    """
    controls = _undone_edit_4_then_jump_3(qtbot)

    text = _shown_notice(controls)
    assert _replaced_notice(1) in text, text
    rest = text.replace(_replaced_notice(1), "")
    assert "4" in rest and _JUMP_WORD in rest, text
    assert controls._count_label.text() == "Recorded frames: 3"
    assert _played(qtbot, controls) == [50, 60, 80]
    assert mute_message_boxes == []


class _Bracketing(QTranslator):
    """Translate every source string to itself inside a pair of brackets."""

    def isEmpty(self) -> bool:  # noqa: N802 (Qt override)
        return False

    def translate(  # noqa: N802 (Qt override)
        self,
        context: str,
        source_text: str,
        disambiguation: Optional[str] = None,
        n: int = -1,
    ) -> str:
        return f"{_OPEN}{source_text}{_CLOSE}"


def _outside_brackets(text: str) -> str:
    depth, letters = 0, []
    for char in text:
        if char == _OPEN:
            depth += 1
        elif char == _CLOSE:
            depth -= 1
        elif depth == 0 and char.isalpha():
            letters.append(char)
    return "".join(letters)


@pytest.mark.parametrize("reasons", ["jump-only", "both"])
def test_req_p9_ui_022_the_notice_follows_a_change_of_language(qtbot, reasons):
    """Control alone.

    REQ-P9-UI-022, -021: each reason again, in the new language.
    """
    if reasons == "both":
        controls = _undone_edit_4_then_jump_3(qtbot)
    else:
        controls, history = _recording(qtbot)
        _jump_removing(controls, history)
    english = _shown_notice(controls)
    translator = _Bracketing()

    QCoreApplication.installTranslator(translator)
    try:
        QApplication.processEvents()
        text = _shown_notice(controls)
        assert _outside_brackets(text) == "", text
        if reasons == "both":
            replaced = f"{_OPEN}{_replaced_notice(1)}{_CLOSE}"
            assert replaced in text, text
            text = text.replace(replaced, "")
        else:
            assert _REPLACED_WORDS not in text, text
        assert "4" in text and _JUMP_WORD in text, text
    finally:
        QCoreApplication.removeTranslator(translator)
        QApplication.processEvents()

    assert _shown_notice(controls) == english


# --------------------------------------------------------------------------- #
# The control alone: a recording opened from a file                           #
# --------------------------------------------------------------------------- #


def _save_to(qtbot, monkeypatch, controls: Timelapse_Controls, path) -> None:
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(path), ""))
    )
    _click(qtbot, controls._save_button)
    assert path.is_file(), "nothing was saved"


def _open_file(qtbot, monkeypatch, controls: Timelapse_Controls, path) -> None:
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(path), ""))
    )
    _click(qtbot, controls._load_button)
    assert controls.is_reopened_recording()
    assert controls.frame_count() == len(load_session_payload(path).session.frames)


def _reopened(qtbot, monkeypatch, tmp_path) -> Tuple[Timelapse_Controls, _History]:
    """Three frames saved by one control and opened by a second one.

    The second stands for a later run of the application: it recorded nothing of
    what the file holds.
    """
    recorder, _first = _recording(qtbot, (10, 20, 30))
    path = tmp_path / "recording.pixtimelapse"
    _save_to(qtbot, monkeypatch, recorder, path)
    history = _History()
    controls = _controls(qtbot, history)
    _open_file(qtbot, monkeypatch, controls, path)
    return controls, history


def _assert_the_file_is_whole(qtbot, controls: Timelapse_Controls) -> None:
    assert controls.frame_count() == 3, controls._reason_label.text()
    assert controls._count_label.text() == "Recorded frames: 3"
    text = controls._reason_label.text()
    assert _REPLACED_WORDS not in text and _JUMP_WORD not in text, text
    assert _played(qtbot, controls) == [10, 20, 30]


def test_req_p9_logic_019_an_opened_recording_keeps_its_frames_at_an_edit(
    qtbot, monkeypatch, tmp_path, mute_message_boxes
):
    """Control alone.

    REQ-P9-LOGIC-019, -017: one ordinary edit while the file is shown.
    """
    controls, history = _reopened(qtbot, monkeypatch, tmp_path)

    history.edit(40)

    _assert_the_file_is_whole(qtbot, controls)
    assert mute_message_boxes == []


def test_req_p9_logic_019_an_opened_recording_keeps_its_frames_at_a_jump(
    qtbot, monkeypatch, tmp_path, mute_message_boxes
):
    """Control alone.

    REQ-P9-LOGIC-019, -017: a jump while the file is shown.
    """
    controls, history = _reopened(qtbot, monkeypatch, tmp_path)
    history.stack.blockSignals(True)  # steps made before the file was opened
    for value in (1, 2, 3):
        history.edit(value)
    history.stack.blockSignals(False)
    _bind(controls, history)

    _jump_removing(controls, history, count=2, value=40)

    _assert_the_file_is_whole(qtbot, controls)
    assert mute_message_boxes == []


# --------------------------------------------------------------------------- #
# The window, with a real jump                                                #
# --------------------------------------------------------------------------- #

#: One 64 by 64 RGBA drawing: with the limit on jumps lowered to that, jump 3
#: removes the same five steps as on a full-size drawing with the real limit.
_SMALL_LIMIT = 64 * 64 * 4


@pytest.fixture
def window(qtbot, theme: str, boxes: _Boxes) -> Main_Window:  # noqa: F811
    """A shown ``Main_Window`` with a new drawing, in the theme under test."""
    win = Main_Window()
    qtbot.addWidget(win)
    win.set_theme(theme)
    win.resize(1400, 900)
    win.show()
    qtbot.waitExposed(win)
    win.new_document(64, 64)
    return win


def _picture(win: Main_Window) -> np.ndarray:
    record = _record(win)
    return np.array(
        Main_Window._render_timelapse_frame(record.document, record.scene.frame_index),
        copy=True,
    )


def _paint_at(win: Main_Window, x: int, y: int) -> None:
    record = _record(win)
    view = record.view
    view.set_tool(PencilTool())
    if record.document.mode.name == "INDEXED":
        view.set_active_index(1)
    else:
        view.set_active_color(RED)
    prepare_for_click(view)
    index = record.stack.index()
    real_click_pixel(view, x, y)
    assert record.stack.index() == index + 1, "the stroke added no undo step"


def _record_the_large_history(
    win: Main_Window, qtbot, monkeypatch
) -> Tuple[List[np.ndarray], List[object]]:
    """Record the seven steps; return their pictures and the states after them."""
    _set_limit(monkeypatch, "MAX_KEPT_JUMP_BYTES", _SMALL_LIMIT)
    controls = win._timelapse_controls
    win._timelapse_dock.show()
    _click(qtbot, controls._record_button)
    win._timelapse_dock.hide()
    steps = (
        lambda: _paint_at(win, 20, 20),
        lambda: _convert(win),
        lambda: _paint_at(win, 24, 20),
        lambda: _jump(win, qtbot, monkeypatch),
        lambda: _paint_at(win, 28, 20),
        lambda: _jump(win, qtbot, monkeypatch),
        lambda: _paint_at(win, 32, 20),
    )
    pictures: List[np.ndarray] = []
    states: List[object] = []
    for step in steps:
        step()
        pictures.append(_picture(win))
        states.append(_saved(_record(win)))
    assert _record(win).stack.count() == 7, "the set-up already removed steps"
    assert controls.frame_count() == 7
    return pictures, states


def _assert_plays(qtbot, win: Main_Window, expected: Sequence[np.ndarray]) -> None:
    shown = _played_arrays(qtbot, win._timelapse_controls)
    assert len(shown) == len(expected)
    for number, (array, picture) in enumerate(zip(shown, expected)):
        assert np.array_equal(array, picture), f"played frame {number} is wrong"


def test_req_p6_logic_035_after_jump_3_four_frames_play_what_they_recorded(
    window, qtbot, monkeypatch
):
    """Window, real jump.

    REQ-P6-LOGIC-035, REQ-P9-LOGIC-017, REQ-P9-UI-021.
    """
    controls = window._timelapse_controls
    pictures, states = _record_the_large_history(window, qtbot, monkeypatch)
    before = _ids(controls)

    _jump(window, qtbot, monkeypatch)

    record = _record(window)
    assert (record.stack.count(), record.stack.index()) == (3, 3)
    assert _saved(record) == states[0], "the jump is not applied"
    assert controls.frame_count() == 4
    assert _ids(controls)[:3] == before[-3:]
    assert _ids(controls)[3] not in before
    assert window._timelapse_dock.isVisible(), "the panel is not shown"
    text = _shown_notice(controls)
    assert "4" in text and _JUMP_WORD in text, text
    assert _REPLACED_WORDS not in text, text
    assert controls._count_label.text() == "Recorded frames: 4"
    assert controls._play_button.isEnabled()

    _assert_plays(qtbot, window, [*pictures[4:], _picture(window)])
    assert controls.frame_count() == 4, "playing recorded a frame"


def test_req_p9_logic_017_files_saved_before_and_after_jump_3(
    window, qtbot, monkeypatch, tmp_path
):
    """Window, real jump.

    REQ-P9-LOGIC-017, -019: seven frames before, four after.
    """
    controls = window._timelapse_controls
    pictures, _states = _record_the_large_history(window, qtbot, monkeypatch)
    before_jump = tmp_path / "before.pixtimelapse"
    after_jump = tmp_path / "after.pixtimelapse"
    window._timelapse_dock.show()
    _save_to(qtbot, monkeypatch, controls, before_jump)

    _jump(window, qtbot, monkeypatch)
    after_pictures = [*pictures[4:], _picture(window)]
    window._timelapse_dock.show()
    _save_to(qtbot, monkeypatch, controls, after_jump)

    _open_file(qtbot, monkeypatch, controls, before_jump)
    assert controls.frame_count() == 7
    _assert_plays(qtbot, window, pictures)

    window._timelapse_dock.show()
    _open_file(qtbot, monkeypatch, controls, after_jump)
    assert controls.frame_count() == 4
    window._timelapse_dock.show()
    window._timelapse_dock.raise_()
    _assert_plays(qtbot, window, after_pictures)
