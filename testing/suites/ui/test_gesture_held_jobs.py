"""A job that writes into the drawing while the user draws (REQ-P1-UI-027).

``SC-P1-UI-027-17`` (a job that is ready during a stroke writes after the
release), ``-22`` (a press while a job is writing does nothing), ``-23`` (a
result that arrives during a stroke is dropped), and three things more: a
waiting job can be cancelled, the program closes while a job waits, a job that
waits behind a lost release starts without a further move of the mouse, and a
job goes on waiting while the release itself asks its overwrite question. Last:
a job's result goes to the drawing it was started on, whichever tab is shown
when it arrives.

The jobs run on the product's own workers, started the way the window starts
them, in both themes. The mouse events are real ``QTest`` events on the canvas's
viewport. A job is held with a ``threading.Event``:

* **automation** (and a macro replay): a procedural-generation op, then an op
  registered by the test that reports "the first change is in the drawing" and
  waits to be let go, so the job is held between applying and taking back;
* **assistant**: a scripted backend whose first reply calls the
  procedural-generation tool and whose second request (the first change is in
  the drawing then) reports it and waits to be let go.

No test orders anything by sleeping. Where something must **not** happen (a job
must not write while a stroke is held) the test waits a bounded time for the
event that would report it, and the event must still be clear.
"""

from __future__ import annotations

import threading

import numpy as np
import pytest
from PySide6.QtCore import (
    QCoreApplication,
    QElapsedTimer,
    QEvent,
    QObject,
    QPoint,
    QPointF,
    Qt,
    QTimer,
)
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QInputDialog,
    QLabel,
    QWidget,
)

import pixelart_creator.ui.main_window as main_window_module
from pixelart_creator.logic import scripting
from pixelart_creator.logic.assistant import AssistantReply
from pixelart_creator.logic.constants import GESTURE_RELEASE_CHECK_MS
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.macro import record as record_macro
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.scripting import OP_PROCGEN, ParamSchema
from pixelart_creator.logic.selection import rect_mask
from pixelart_creator.logic.tilemap import Tilemap
from pixelart_creator.logic.tileset import Tileset
from pixelart_creator.logic.tool_catalog import ToolCall
from pixelart_creator.ui.assistant_worker import Assistant_Worker
from pixelart_creator.ui.automation_worker import Automation_Worker
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.overwrite_confirm_dialog import Overwrite_Confirm_Dialog
from pixelart_creator.ui.tools import FloodFillTool, RectSelectTool
from testing.suites.ui._automation_helpers import procgen_op
from testing.suites.ui._ui_helpers import (
    prepare_for_click,
    real_click_pixel,
    real_move_pixel,
    real_press_pixel,
    real_release_pixel,
)
from testing.suites.ui.conftest import RED

LEFT = Qt.MouseButton.LeftButton
NO_MOD = Qt.KeyboardModifier.NoModifier

#: CL-24, the user's words.
_REFUSED_LINE = "A job is changing the drawing. Press again when it has finished."

#: How long an event that must happen may take.
_JOB_WAIT_S = 10.0
#: How long an event that must not happen is waited for before it counts as absent.
_ABSENT_WAIT_S = 1.0

_HOLD_OP = "test.gesture_job_hold"
_SEED = 7
#: The job writes the top-left square of this side; every stroke stays outside it.
_JOB_SIDE = 4
_TILE = 16


# --------------------------------------------------------------------------- #
# The jobs                                                                     #
# --------------------------------------------------------------------------- #


class _Job:
    """One job of ``source``, reported on and held by events.

    ``running``: the worker thread has started; ``wrote``: the job's first change
    is in the drawing; ``let_go``: the test lets the job finish (set unless the
    test clears it); ``ended``: the worker's ``run`` has returned.
    """

    def __init__(self, source: str) -> None:
        self.source = source
        self.running = threading.Event()
        self.wrote = threading.Event()
        self.ended = threading.Event()
        self.let_go = threading.Event()
        self.let_go.set()
        self._replies = 0

    def note_written_and_hold(self) -> None:
        self.wrote.set()
        self.let_go.wait(3 * _JOB_WAIT_S)

    # -- the assistant's scripted backend (``logic.assistant.ChatBackend``) --

    def is_configured(self) -> bool:
        return True

    def respond(self, conversation, tools) -> AssistantReply:
        self._replies += 1
        if self._replies % 2 == 1:
            params = {
                "algorithm": "value_noise",
                "width": _JOB_SIDE,
                "height": _JOB_SIDE,
                "seed": _SEED,
            }
            return AssistantReply.calling(ToolCall(OP_PROCGEN, params))
        self.note_written_and_hold()
        return AssistantReply.final("done")

    # -- starting it as the window does ------------------------------------

    def _ops(self) -> list:
        return [
            procgen_op(seed=_SEED, width=_JOB_SIDE, height=_JOB_SIDE),
            scripting.Op(name=_HOLD_OP, params={}),
        ]

    def start(self, win: Main_Window) -> None:
        for event in (self.running, self.wrote, self.ended):
            event.clear()
        if self.source == "automation":
            win._run_automation_ops(self._ops(), "job")
        elif self.source == "automation-replay":
            win._on_replay_requested(record_macro(self._ops()), "job")
        else:
            dock = win._assistant_dock_widget
            dock._input.setText("write")
            dock._on_send()
        assert self.controller(win).is_busy(), "control: the job was not started"

    def controller(self, win: Main_Window):
        if self.source == "assistant":
            return win._assistant_controller
        return win._automation_controller


@pytest.fixture
def make_job(monkeypatch, plugin_isolation, mute_message_boxes):
    """Factory for the one job of a test, with its events wired into the workers."""
    made: list = []

    def _factory(document, params, seed):
        made[0].note_written_and_hold()
        return document.make_set_metadata_command("note", "job")

    scripting.register_command(_HOLD_OP, _factory, ParamSchema())

    def _watch(worker_class) -> None:
        original = worker_class.run

        def _run(worker) -> None:
            job = made[0]
            job.running.set()
            try:
                original(worker)
            finally:
                job.ended.set()

        monkeypatch.setattr(worker_class, "run", _run)

    _watch(Automation_Worker)
    _watch(Assistant_Worker)

    def _make(source: str) -> _Job:
        assert not made, "one job object in one test"
        job = _Job(source)
        made.append(job)
        monkeypatch.setattr(main_window_module, "load_config", lambda: object())
        monkeypatch.setattr(main_window_module, "build_backend", lambda _c: job)
        return job

    yield _make

    for job in made:
        job.let_go.set()
    assert mute_message_boxes == [], "a job reported an error"


@pytest.fixture(autouse=True)
def _no_button_left_held():
    """A test that fails in the middle of a gesture must not leave the button down."""
    yield
    if QGuiApplication.mouseButtons() & LEFT:
        QTest.mouseRelease(QWidget(), LEFT)


# --------------------------------------------------------------------------- #
# The window and what is read from it                                          #
# --------------------------------------------------------------------------- #


@pytest.fixture
def window(qtbot, theme):
    """A shown window with an empty 32 by 32 RGBA drawing and a red pencil."""
    win = Main_Window()
    qtbot.addWidget(win)
    win.set_theme(theme)
    win.new_document(32, 32)
    win.resize(1400, 1000)
    win.show()
    win.activateWindow()
    assert QTest.qWaitForWindowActive(win), "the window did not become active"
    record = win.active_tab()
    prepare_for_click(record.view)
    record.view.set_active_color(RED)
    return win, record


def _drawing(record) -> np.ndarray:
    return record.scene.active_buffer().data.copy()


def _differences(expected: np.ndarray, actual: np.ndarray) -> list:
    """The ``(x, y)`` pixels that differ, so that a failure names them."""
    rows, columns = np.nonzero(np.any(expected != actual, axis=2))
    return [(int(x), int(y)) for x, y in zip(columns, rows)]


def _with_pixels(drawing: np.ndarray, *pixels) -> np.ndarray:
    painted = drawing.copy()
    for x, y in pixels:
        painted[y, x] = RED
    return painted


def _with_job(drawing: np.ndarray) -> np.ndarray:
    """``drawing`` with the whole change of the job."""
    reference = Document(32, 32)
    scripting.dispatch(
        reference, [procgen_op(seed=_SEED, width=_JOB_SIDE, height=_JOB_SIDE)]
    )
    noise = reference.frames[0].layers[0].buffer.data[:_JOB_SIDE, :_JOB_SIDE]
    changed = drawing.copy()
    changed[:_JOB_SIDE, :_JOB_SIDE] = noise
    assert _differences(drawing, changed), "control: the job changes pixels"
    return changed


def _wait_idle(qtbot, win: Main_Window, job: _Job) -> None:
    """Run the event loop until the job has ended and its result was handled."""
    controller = job.controller(win)
    qtbot.waitUntil(lambda: not controller.is_busy(), timeout=int(_JOB_WAIT_S * 1000))


def _assert_nothing_written_during_the_stroke(job: _Job) -> None:
    assert job.running.wait(_JOB_WAIT_S), "control: the worker did not start"
    job.wrote.wait(_ABSENT_WAIT_S)
    QCoreApplication.processEvents()
    assert not job.wrote.is_set(), "the job wrote while the stroke was held"


def _status_lines(win: Main_Window) -> list:
    bar = win.statusBar()
    lines = [bar.currentMessage()]
    lines += [
        label.text() for label in bar.findChildren(QLabel) if label.isVisibleTo(bar)
    ]
    return [line for line in lines if line]


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-17                                                              #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("source", ["automation", "automation-replay", "assistant"])
def test_sc_p1_ui_027_17_a_job_ready_during_a_stroke_writes_after_the_release(
    qtbot, window, make_job, source
):
    """SC-P1-UI-027-17: nothing of the job before the release; then two undo
    steps, the stroke's and the job's, in that order."""
    win, record = window
    view = record.view
    job = make_job(source)
    before = _drawing(record)
    stroke = _with_pixels(before, (10, 10), (11, 10), (12, 10))
    index = record.stack.index()

    real_press_pixel(view, 10, 10)
    real_move_pixel(view, 11, 10)
    job.start(win)
    _assert_nothing_written_during_the_stroke(job)
    real_move_pixel(view, 12, 10)
    assert _differences(stroke, _drawing(record)) == []
    assert record.stack.index() == index
    real_release_pixel(view, 12, 10)
    _wait_idle(qtbot, win, job)

    assert job.wrote.is_set(), "the waiting job never wrote"
    assert record.stack.index() == index + 2
    assert _differences(_with_job(stroke), _drawing(record)) == []
    win._undo_action.trigger()
    assert _differences(stroke, _drawing(record)) == [], "first Undo: the job's"
    win._undo_action.trigger()
    assert _differences(before, _drawing(record)) == [], "second Undo: the stroke"


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-22: a press while a job is writing                              #
# --------------------------------------------------------------------------- #


def _add_tilemap(win: Main_Window, record) -> Tilemap:
    source = PixelBuffer(_TILE, _TILE, ColorMode.RGBA)
    source.data[:, :] = (40, 90, 220, 255)
    tileset = Tileset(source, tile_width=_TILE, tile_height=_TILE, first_gid=1)
    tilemap = Tilemap(tile_width=_TILE, tile_height=_TILE)
    tilemap.make_attach_tileset_command(tileset).execute()
    tilemap.make_add_layer_command(name="Layer 1").execute()
    record.document.make_add_tileset_command(tileset).execute()
    record.document.make_add_tilemap_command(tilemap).execute()
    win._rebind_active_tilemap()
    QCoreApplication.processEvents()
    win._tilemap_canvas.set_brush_gid(1)
    win._tilemap_canvas.centerOn(QPointF(3 * _TILE, 3 * _TILE))
    return tilemap


def _cell_point(win: Main_Window, cell) -> QPoint:
    canvas = win._tilemap_canvas
    x, y = cell
    point = canvas.mapFromScene(QPointF((x + 0.5) * _TILE, (y + 0.5) * _TILE))
    assert canvas.viewport().rect().contains(point), f"cell {cell} is not in view"
    return point


class _Surface:
    """One of the three tools of SC-22: where it presses and what it can change."""

    def __init__(self, win: Main_Window, record, tool: str) -> None:
        self.win, self.record, self.tool = win, record, tool
        self.tilemap = None
        if tool == "flood-fill":
            win._tool_actions[FloodFillTool.tool_id].trigger()
        elif tool == "stamp":
            self.tilemap = _add_tilemap(win, record)

    def cells(self) -> list:
        if self.tilemap is None:
            return []
        layer = self.tilemap.layers[0]
        return [(x, y) for y in range(4) for x in range(5) if layer.get(x, y)]

    def press(self) -> None:
        if self.tool == "stamp":
            viewport = self.win._tilemap_canvas.viewport()
            QTest.mousePress(viewport, LEFT, NO_MOD, _cell_point(self.win, (1, 1)))
        else:
            real_press_pixel(self.record.view, 10, 10)

    def move(self, step: int) -> None:
        if self.tool == "stamp":
            viewport = self.win._tilemap_canvas.viewport()
            QTest.mouseMove(viewport, _cell_point(self.win, (1 + step, 1)))
        else:
            real_move_pixel(self.record.view, 10 + step, 10)

    def release(self, step: int) -> None:
        if self.tool == "stamp":
            viewport = self.win._tilemap_canvas.viewport()
            point = _cell_point(self.win, (1 + step, 1))
            QTest.mouseRelease(viewport, LEFT, NO_MOD, point)
        else:
            real_release_pixel(self.record.view, 10 + step, 10)


@pytest.mark.parametrize("tool", ["pencil", "flood-fill", "stamp"])
@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_sc_p1_ui_027_22_a_press_while_a_job_is_writing_does_nothing(
    qtbot, window, make_job, source, tool
):
    """SC-P1-UI-027-22: no pixel, no cell and no undo step, at once or later; the
    status bar says why; one Undo takes back the job; the next press works."""
    win, record = window
    surface = _Surface(win, record, tool)
    job = make_job(source)
    before = _drawing(record)
    job.let_go.clear()
    job.start(win)
    assert job.wrote.wait(_JOB_WAIT_S), "control: the job is not writing"
    QCoreApplication.processEvents()
    writing = _drawing(record)
    index = record.stack.index()

    surface.press()
    said = _status_lines(win)
    surface.move(2)

    pixels = _differences(writing, _drawing(record))
    assert (pixels, surface.cells(), record.stack.index() - index) == ([], [], 0), (
        "the press while the job was writing changed: (pixels, cells, undo steps "
        f"added); the status bar said {said!r}"
    )
    assert _REFUSED_LINE in said
    job.let_go.set()
    _wait_idle(qtbot, win, job)
    surface.move(3)  # the button is still held after the job has finished
    surface.release(3)

    assert _differences(_with_job(before), _drawing(record)) == []
    assert surface.cells() == []
    assert record.stack.index() == index + 1, "not only the job's step"
    win._undo_action.trigger()
    assert _differences(before, _drawing(record)) == []
    win._redo_action.trigger()

    surface.press()
    surface.release(0)

    assert record.stack.index() == index + 2, "the next press does not work"
    if tool == "stamp":
        assert surface.cells() == [(1, 1)]
    else:
        assert tuple(_drawing(record)[10, 10]) == RED


# --------------------------------------------------------------------------- #
# SC-P1-UI-027-23: a result that arrives during a stroke                       #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_sc_p1_ui_027_23_a_result_that_arrives_during_a_stroke_is_dropped(
    qtbot, window, make_job, source
):
    """SC-P1-UI-027-23: the stroke and nothing of the job, one undo step; the same
    job started after the release changes the drawing as it does today."""
    win, record = window
    view = record.view
    job = make_job(source)
    before = _drawing(record)
    stroke = _with_pixels(before, (10, 10), (11, 10), (12, 10))
    index = record.stack.index()
    job.start(win)
    # No event is processed here: the result is queued and has not arrived.
    assert job.ended.wait(_JOB_WAIT_S), "control: the job did not finish"

    real_press_pixel(view, 10, 10)
    assert job.controller(win).is_busy(), "control: the result came before the press"
    real_move_pixel(view, 11, 10)
    _wait_idle(qtbot, win, job)  # the result arrives while the stroke is held
    real_move_pixel(view, 12, 10)
    real_release_pixel(view, 12, 10)

    assert _differences(stroke, _drawing(record)) == [], "something of the job"
    assert record.stack.index() == index + 1

    job.start(win)
    _wait_idle(qtbot, win, job)

    assert _differences(_with_job(stroke), _drawing(record)) == []
    assert record.stack.index() == index + 2


# --------------------------------------------------------------------------- #
# A waiting job: cancel, close, a lost release                                 #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_req_p1_ui_027_a_job_that_waits_can_be_cancelled(
    qtbot, window, make_job, source
):
    """REQ-P1-UI-027 (CL-21): cancelled while it waits, it never writes."""
    win, record = window
    view = record.view
    job = make_job(source)
    stroke = _with_pixels(_drawing(record), (10, 10), (11, 10), (12, 10))
    index = record.stack.index()

    real_press_pixel(view, 10, 10)
    real_move_pixel(view, 11, 10)
    job.start(win)
    _assert_nothing_written_during_the_stroke(job)
    job.controller(win).cancel()
    _wait_idle(qtbot, win, job)  # it leaves while the button is still held
    assert job.ended.wait(_JOB_WAIT_S), "the cancelled job is still waiting"
    real_move_pixel(view, 12, 10)
    real_release_pixel(view, 12, 10)

    job.wrote.wait(_ABSENT_WAIT_S)
    QCoreApplication.processEvents()
    assert not job.wrote.is_set(), "the cancelled job wrote after the release"
    assert _differences(stroke, _drawing(record)) == []
    assert record.stack.index() == index + 1


@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_req_p1_ui_027_the_program_closes_while_a_job_waits(window, make_job, source):
    """REQ-P1-UI-027 (CL-21): closing wakes the waiting job, which never writes."""
    win, record = window
    view = record.view
    job = make_job(source)

    real_press_pixel(view, 10, 10)
    real_move_pixel(view, 11, 10)
    job.start(win)
    _assert_nothing_written_during_the_stroke(job)
    win.close()

    assert job.ended.is_set(), "the window closed and the job is still waiting"
    assert not job.wrote.is_set(), "the job wrote while the window closed"


class _Moves(QObject):
    """Counts the mouse moves a widget receives."""

    def __init__(self) -> None:
        super().__init__()
        self.count = 0

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt override)
        if event.type() == QEvent.Type.MouseMove:
            self.count += 1
        return False


def _lose_the_release(win: Main_Window) -> None:
    """A dialog opens while the button is held and takes the release."""
    dialog = QDialog(win)
    dialog.setModal(True)
    dialog.show()
    QTest.mouseRelease(dialog, LEFT)
    dialog.close()
    assert QGuiApplication.mouseButtons() == Qt.MouseButton.NoButton, "control"


@pytest.mark.parametrize("lost", ["before-the-job-starts", "while-the-job-waits"])
@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_req_p1_ui_027_a_job_behind_a_lost_release_starts_without_a_mouse_move(
    qtbot, window, make_job, source, lost
):
    """REQ-P1-UI-027 (plan 7.6): the stroke ends at its last point as one step and
    the job writes, with no further move of the mouse over the canvas."""
    win, record = window
    view = record.view
    job = make_job(source)
    stroke = _with_pixels(_drawing(record), (10, 10), (11, 10))
    index = record.stack.index()
    moves = _Moves()

    real_press_pixel(view, 10, 10)
    real_move_pixel(view, 11, 10)
    if lost == "before-the-job-starts":
        _lose_the_release(win)
        view.viewport().installEventFilter(moves)
        job.start(win)
    else:
        job.start(win)
        _assert_nothing_written_during_the_stroke(job)
        _lose_the_release(win)
        view.viewport().installEventFilter(moves)
    _wait_idle(qtbot, win, job)

    assert moves.count == 0, "control: the canvas saw a mouse move"
    assert job.wrote.is_set()
    assert record.stack.index() == index + 2, "not the stroke and then the job"
    assert _differences(_with_job(stroke), _drawing(record)) == []
    win._undo_action.trigger()
    assert _differences(stroke, _drawing(record)) == []
    real_click_pixel(view, 20, 20)
    assert record.stack.index() == index + 2, "something stays blocked"


# --------------------------------------------------------------------------- #
# A question open at the release while a job waits (plan 7.5, 7.6)             #
# --------------------------------------------------------------------------- #

#: How long the question stays open: far more than two looks at the button.
_QUESTION_OPEN_MS = int(_ABSENT_WAIT_S * 1000)


@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_req_p1_ui_027_a_job_waits_while_the_release_asks_its_question(
    window, qtbot, make_job, monkeypatch, source
):
    """REQ-P1-UI-027 (CL-21; plan 7.5, 7.6): lifted pixels released over painted
    ones; while the overwrite question is open the job writes nothing and no
    second question comes. After "yes": the put-down as one step, then the job."""
    assert _QUESTION_OPEN_MS > 2 * GESTURE_RELEASE_CHECK_MS, "control: long enough"
    win, record = window
    view = record.view
    buffer = record.scene.active_buffer()
    for x in (10, 11, 12):
        buffer.data[10, x] = RED  # the pixels to lift
        buffer.data[16, x + 6] = (40, 90, 220, 255)  # what they will cover
    record.scene.refresh_all()
    painted = _drawing(record)
    put_down = painted.copy()
    put_down[10, 10:13] = 0
    put_down[16, 16:19] = RED
    job = make_job(source)
    index = record.stack.index()

    asked: list = []
    seen: dict = {}
    clock = QElapsedTimer()
    real_exec = Overwrite_Confirm_Dialog.exec

    def _look_then_say_yes() -> None:
        dialog = asked[0]
        try:
            seen["open for"] = clock.elapsed()
            seen["open"] = dialog.isVisible()
            seen["wrote"] = job.wrote.is_set()
            seen["busy"] = job.controller(win).is_busy()
            seen["steps"] = record.stack.index() - index
            seen["pixels"] = _differences(painted, _drawing(record))
            buttons = dialog.findChild(QDialogButtonBox)
            QTest.mouseClick(buttons.button(QDialogButtonBox.StandardButton.Yes), LEFT)
        finally:
            if dialog.isVisible():
                dialog.reject()  # never leave the run blocked in a question

    def _exec(dialog) -> int:
        asked.append(dialog)
        if len(asked) > 1:
            return QDialog.DialogCode.Rejected  # counted, and answered at once
        clock.start()
        QTimer.singleShot(_QUESTION_OPEN_MS, _look_then_say_yes)
        return real_exec(dialog)

    monkeypatch.setattr(Overwrite_Confirm_Dialog, "exec", _exec)

    win._tool_actions[RectSelectTool.tool_id].trigger()
    view.set_selection(rect_mask(32, 32, 10, 10, 12, 10))
    prepare_for_click(view)
    real_press_pixel(view, 11, 10)
    real_move_pixel(view, 17, 16)
    assert view.floating_controller().is_active(), "control: nothing was lifted"
    job.start(win)
    assert job.running.wait(_JOB_WAIT_S), "control: the worker did not start"
    job.wrote.wait(_ABSENT_WAIT_S)
    QCoreApplication.processEvents()
    wrote_before_the_release = job.wrote.is_set()
    real_release_pixel(view, 17, 16)  # returns when the question is answered

    assert seen.get("open"), "control: the question was not open when looked at"
    assert seen["open for"] > 2 * GESTURE_RELEASE_CHECK_MS
    _wait_idle(qtbot, win, job)
    assert (
        wrote_before_the_release,
        seen["wrote"],
        seen["steps"],
        seen["pixels"],
        len(asked),
    ) == (False, False, 0, [], 1), (
        "(job wrote before the release, job wrote with the question open, undo "
        "steps then added, pixels then changed, questions asked)"
    )
    assert seen["busy"], "the job did not wait for the answer"
    assert job.wrote.is_set(), "the waiting job never wrote"
    assert not view.floating_controller().is_active()
    assert record.stack.index() == index + 2, "not the put-down and then the job"
    assert _differences(_with_job(put_down), _drawing(record)) == []
    win._undo_action.trigger()
    assert _differences(put_down, _drawing(record)) == [], "first Undo: the job's"
    win._undo_action.trigger()
    assert _differences(painted, _drawing(record)) == [], "second Undo: the move"


# --------------------------------------------------------------------------- #
# Whose step it is (plan 7.6): a result belongs to the job's own drawing       #
# --------------------------------------------------------------------------- #

# Drawing A is the drawing of ``window``; drawing B is in a second tab. Both are
# read from their documents, so that it does not matter which one is shown.


def _open_drawing_b(win: Main_Window, record):
    """Open drawing B in a second tab, show A again and return B's tab."""
    tabs = win._tab_widget.count()
    win.new_document(32, 32)
    other = win.active_tab()
    assert other is not record and win._tab_widget.count() == tabs + 1, "control: B"
    prepare_for_click(other.view)
    _show_tab(win, record)
    win._set_active_color(RED)
    prepare_for_click(record.view)
    return other


def _show_tab(win: Main_Window, record) -> None:
    win._tab_widget.setCurrentIndex(win._tabs_data.index(record))
    assert win.active_tab() is record, "control: the tab is not shown"


def _pixels(record) -> np.ndarray:
    return record.document.frames[0].layers[0].buffer.data.copy()


@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_req_p1_ui_027_a_job_that_waited_behind_a_stroke_stays_on_its_drawing(
    qtbot, window, make_job, source
):
    """REQ-P1-UI-027, REQ-P8-UI-009 (plan 7.6, "Whose step it is"): the job
    waits behind a stroke on A and the program shows B; A gets the stroke's step
    and above it the job's, B gets nothing."""
    win, record = window
    other = _open_drawing_b(win, record)
    view = record.view
    job = make_job(source)
    before = _pixels(record)
    stroke = _with_pixels(before, (10, 10), (11, 10), (12, 10))
    other_before = _pixels(other)
    index, other_index = record.stack.index(), other.stack.index()

    real_press_pixel(view, 10, 10)
    real_move_pixel(view, 11, 10)
    real_move_pixel(view, 12, 10)
    job.start(win)
    _assert_nothing_written_during_the_stroke(job)
    _show_tab(win, other)  # the change of tab ends the stroke
    real_release_pixel(other.view, 12, 10)
    _wait_idle(qtbot, win, job)

    assert job.wrote.is_set(), "the waiting job never wrote"
    assert (
        record.stack.index() - index,
        other.stack.index() - other_index,
        _differences(other_before, _pixels(other)),
    ) == (2, 0, []), "(undo steps added on A, on B, pixels changed on B)"

    _show_tab(win, record)
    assert _differences(_with_job(stroke), _pixels(record)) == []
    win._undo_action.trigger()
    assert _differences(stroke, _pixels(record)) == [], "first Undo: the job's"
    win._undo_action.trigger()
    assert _differences(before, _pixels(record)) == [], "second Undo: the stroke"


@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_req_p1_ui_027_a_job_that_ends_on_another_tab_is_its_drawings_step(
    qtbot, window, make_job, source
):
    """REQ-P1-UI-027, REQ-P8-UI-009 (plan 7.6): no stroke; started on A, ends
    with B shown. One step on A, none on B, and B's Undo leaves A as it is."""
    win, record = window
    other = _open_drawing_b(win, record)
    job = make_job(source)
    changed = _with_job(_pixels(record))
    other_before = _pixels(other)
    index, other_index = record.stack.index(), other.stack.index()

    job.let_go.clear()
    job.start(win)
    assert job.wrote.wait(_JOB_WAIT_S), "control: the job is not writing"
    _show_tab(win, other)
    job.let_go.set()
    _wait_idle(qtbot, win, job)

    steps = (record.stack.index() - index, other.stack.index() - other_index)
    of_b = _differences(other_before, _pixels(other))
    of_a = _differences(changed, _pixels(record))
    win._undo_action.trigger()  # B is shown
    after_undo = _differences(changed, _pixels(record))

    assert (steps, of_b, of_a, after_undo) == ((1, 0), [], [], []), (
        "((undo steps added on A, on B), pixels changed on B, pixels of A that "
        "are not the job's result, the same after Undo with B shown)"
    )


@pytest.mark.parametrize("source", ["automation", "assistant"])
def test_req_p1_ui_027_the_result_of_a_job_whose_tab_is_closed_is_dropped(
    qtbot, window, make_job, source
):
    """REQ-P1-UI-027, REQ-P8-UI-009 (plan 7.6): A's tab is closed before the
    result arrives; B gets no step and no pixel, and nothing is raised."""
    win, record = window
    other = _open_drawing_b(win, record)
    job = make_job(source)
    other_before = _pixels(other)
    other_index = other.stack.index()

    job.let_go.clear()
    job.start(win)
    assert job.wrote.wait(_JOB_WAIT_S), "control: the job is not writing"
    win._tab_widget.tabCloseRequested.emit(win._tabs_data.index(record))
    assert record not in win._tabs_data, "control: A's tab was not closed"
    assert win.active_tab() is other, "control: B is not the tab shown"
    assert job.controller(win).is_busy(), "control: the result came before the close"

    with qtbot.capture_exceptions() as raised:
        job.let_go.set()
        _wait_idle(qtbot, win, job)
        QCoreApplication.processEvents()

    assert (
        other.stack.index() - other_index,
        _differences(other_before, _pixels(other)),
        raised,
    ) == (0, [], []), "(undo steps added on B, pixels changed on B, raised)"


def _new_branch_and_switch(win: Main_Window, monkeypatch, name: str) -> None:
    """Make a branch of the shown drawing and switch to it, by the panel."""
    monkeypatch.setattr(
        QInputDialog, "getText", staticmethod(lambda *args, **kwargs: (name, True))
    )
    panel = win._branching_panel
    panel._new_button.click()
    rows = [panel._list.item(row) for row in range(panel._list.count())]
    (row,) = [r for r in rows if r.text() == name or r.text().startswith(f"{name} ")]
    panel._list.setCurrentItem(row)
    panel._switch_button.click()
    QCoreApplication.processEvents()
    assert win._branching_session.active_branch() == name, "control: no switch"


def test_req_p1_ui_027_a_job_of_another_drawing_is_not_recorded_on_the_branch(
    qtbot, window, make_job, monkeypatch
):
    """REQ-P1-UI-027, REQ-P8-UI-009 (plan 7.6): as the job that ends on another
    tab, with B switched to a branch first; nothing of A is recorded there.

    A script's result carries no edit trace today, so the count of records
    cannot tell where the result went; the steps and the pixels can.
    """
    win, record = window
    other = _open_drawing_b(win, record)
    job = make_job("automation")
    other_index = other.stack.index()
    index = record.stack.index()

    job.let_go.clear()
    job.start(win)
    assert job.wrote.wait(_JOB_WAIT_S), "control: the job is not writing"
    _show_tab(win, other)
    main_drawing = other.document
    _new_branch_and_switch(win, monkeypatch, "b")
    assert other.document is not main_drawing, "control: B still shows the mainline"
    branch = win._branching_session.get_branch("b")
    assert len(branch.ops) == 0, "control: the branch starts with no record"
    other_before = _pixels(other)
    job.let_go.set()
    _wait_idle(qtbot, win, job)

    assert (
        record.stack.index() - index,
        other.stack.index() - other_index,
        _differences(other_before, _pixels(other)),
        len(win._branching_session.get_branch("b").ops),
    ) == (
        1,
        0,
        [],
        0,
    ), "(undo steps added on A, on B, pixels changed on B, records on B's branch)"

    # Control: the branch does record in this state, here a stroke on B.
    prepare_for_click(other.view)
    real_click_pixel(other.view, 20, 20)
    assert len(win._branching_session.get_branch("b").ops) > 0, "control: no record"
