"""Phase-9 widget-disposal / xdist-segfault regression guard (Phase-5 class).

Guards CI run 28702019804: a native ``Segmentation fault`` crashed xdist worker
gw1 inside a ``qtbot.waitSignal`` on the Phase-8 automation worker, on
``test_automation_errors.py::…multiop_script_failure_is_atomic[dark]``. Phase 9
added ~162 UI tests, reshuffling the xdist test-to-worker distribution so the
automation test landed next to the Phase-9 visual-aids tests.

Root cause (see ``conftest._PHASE9_DISPOSABLE``): a Phase-9 top-level widget
(the preview / document / reference-board views hold a ``QGraphicsView`` on the
shared scene; ``Timelapse_Controls`` binds a test ``QUndoStack``) is
``qtbot.addWidget``-registered. Headless there is no running event loop, so
qtbot's teardown ``deleteLater`` never fires and the widget survives the test with
what it holds still live. At the time of CI run 28702019804, ``Timelapse_Controls``
connected a bound method of itself to the **parent-less** stack's ``indexChanged``;
the orphan ``QUndoStack`` was then GC-deleted (no other ref) while the widget's C++
object was still alive -> a dangling connection; the NEXT test's event loop (an
automation ``waitSignal``) flushed every accumulated ``DeferredDelete`` at once and
dereferenced the freed sender -> the PySide6 cross-thread/GC-of-Qt-C++ native
segfault.

The disposal contract (owned in ``testing/suites/ui/conftest.py``): every class in
``_PHASE9_DISPOSABLE`` is tracked in the ``_LIVE_UI_INSTANCES`` registry and
``shiboken6.delete``-d SYNCHRONOUSLY, before the per-test ``gc.collect``, so what
the widget holds is torn down cleanly and nothing accumulates across the suite.
These tests pin BOTH halves: the registry covers every Phase-9 disposable class,
and an automation run staged immediately after a Phase-9 leak (the exact CI crash
site) stays stable.

The ``Timelapse_Controls`` entry stays after the hardening of ``bind_undo_stack``, for the
contract above and no longer as the guard against that one connection: the widget
now connects a plain function holding only a weak reference to itself, never a
bound method of itself, to a stack it does not own; because a plain function is not
disconnected when the widget's C++ object is deleted (the drain deletes it), that
function forwards only while the widget is alive and ``shiboken6.isValid``. That
is pinned elsewhere --
``test_undo_stack_teardown_hazard.py`` (a child process drops the stack and then the
widget and must exit 0) and ``test_undo_stack_signal_ownership.py`` (no ``ui/``
module connects a bound method of itself to a stack it does not own). The tests that
bind a parent-less stack, here and in ``test_timelapse_controls.py`` and
``test_aids_edges.py``, therefore do no unbinding of their own before they end.
"""

from __future__ import annotations

import shiboken6
from PySide6.QtGui import QUndoCommand, QUndoStack

from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.multi_view import Multi_View
from pixelart_creator.ui.real_size_preview_window import Real_Size_Preview_Window
from pixelart_creator.ui.reference_board import Reference_Board
from pixelart_creator.ui.timelapse_controls import Timelapse_Controls
from testing.suites.ui._automation_helpers import procgen_op, run_ops
from testing.suites.ui.conftest import _LIVE_UI_INSTANCES, _PHASE9_DISPOSABLE


class _Noop(QUndoCommand):
    """A do-nothing undoable command (drives a forward index change)."""

    def redo(self) -> None:  # noqa: D401
        pass

    def undo(self) -> None:
        pass


def test_phase9_disposable_widgets_join_the_teardown_registry(qtbot, make_scene):
    """Every Phase-9 disposable widget is tracked so the drain fixture disposes it.

    The dangling-connection segfault is only prevented if the leaking widget is
    disposed *synchronously* at teardown. That requires it to be in
    ``_LIVE_UI_INSTANCES``; assert construction registers each class.
    """
    scene = make_scene(16, 16)

    controls = Timelapse_Controls()
    preview = Real_Size_Preview_Window(scene)
    board = Reference_Board()
    doc_view = Multi_View(scene).open_view()
    for widget in (controls, preview, board, doc_view):
        qtbot.addWidget(widget)

    live = set(_LIVE_UI_INSTANCES)
    for widget in (controls, preview, board, doc_view):
        assert type(widget) in _PHASE9_DISPOSABLE
        assert widget in live, f"{type(widget).__name__} must be tracked for disposal"


def test_timelapse_controls_bound_to_orphan_stack_are_disposed(qtbot):
    """A Timelapse_Controls bound to a parent-less QUndoStack is C++-disposed cleanly.

    Reproduces the exact leak (record on, a forward push) the aids-edges tests
    create, then asserts the drain fixture's disposal contract removes the widget's
    C++ object so no dangling ``indexChanged`` connection can survive into a later
    test's event loop. The bound ``QUndoStack`` is parent-less on purpose — the
    condition that made GC delete it out from under the still-live widget.
    """
    controls = Timelapse_Controls()
    qtbot.addWidget(controls)
    stack = QUndoStack()  # parent-less, exactly like the aids-edges tests
    controls.bind_undo_stack(stack)
    controls._record_button.setChecked(True)
    stack.push(_Noop())
    assert controls.frame_count() == 1

    # The drain fixture disposes it at teardown; prove disposal is available and
    # deterministic here so a regression that drops the registry entry is caught.
    assert controls in set(_LIVE_UI_INSTANCES)
    shiboken6.delete(controls)
    assert not shiboken6.isValid(controls)  # C++ object gone -> connection removed


def test_automation_run_is_stable_after_phase9_widget_leak(qtbot):
    """The CI crash site: an automation run staged after a Phase-9 leak must not crash.

    Runs a real off-GUI-thread automation op through the window's worker (the exact
    ``qtbot.waitSignal`` that segfaulted on gw1). It runs after the leak-producing
    tests above (definition order), so the drain fixture must have already disposed
    their widgets; a regression that stops disposing them re-introduces the native
    segfault here (and across the suite under ``pytest -n auto``).
    """
    win = Main_Window()
    qtbot.addWidget(win)
    tab = win.active_tab()
    before = tab.stack.count()

    run_ops(qtbot, win, [procgen_op(seed=7)])  # the automation waitSignal path

    assert tab.stack.count() == before + 1  # one grouped automation command landed
