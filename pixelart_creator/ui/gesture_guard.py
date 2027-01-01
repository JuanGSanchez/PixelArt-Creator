# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""No command runs while a gesture is held (REQ-P1-UI-027; ADR-0082).

A gesture is held from the press of a tool that works by dragging until its
release has been handled. One :class:`GestureGuard` per window knows whether one
is held, and every command asks it, at three doors:

* **keys** -- an event filter on each painting surface drops the keys that reach
  it, and one on each action of the window that has a shortcut stops the
  shortcut when a panel has the keyboard (:meth:`GestureGuard.watch_window`);
* **steps** -- :class:`GuardedUndoStack` refuses a step that is not the
  gesture's own (:meth:`GestureGuard.own_step`);
* **entries** -- a command that adds no step, or changes the drawing before it
  adds one, asks :meth:`GestureGuard.refuses_command` first.

The guard never trusts its own flag alone: asked while the left button is up, it
first ends the gesture as if released at its last point
(:meth:`GestureGuard.settle`).

It also owns the one gate between gestures and jobs that write into the drawing
on another thread: either a gesture holds it or one job, never both. Only
:meth:`GestureGuard.job_writes` and :meth:`GestureGuard.wake_jobs` may be called
from another thread; the window never waits for a job.

Presentation only: no domain logic lives here.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Iterator, List, Optional, Protocol

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Signal, Slot
from PySide6.QtGui import (
    QAction,
    QContextMenuEvent,
    QGuiApplication,
    QKeyEvent,
    QKeySequence,
    QUndoCommand,
    QUndoStack,
)
from PySide6.QtWidgets import QApplication, QDockWidget, QGraphicsView, QMainWindow

from pixelart_creator.logic.constants import GESTURE_RELEASE_CHECK_MS
from pixelart_creator.ui.shortcut_focus_guard import is_text_entry_widget

#: The keys that belong to a painting surface and go on to it during a gesture.
_SURFACE_KEYS = frozenset(
    {Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape, Qt.Key.Key_Space}
)


class JobCancelled(Exception):
    """A job was cancelled while it waited to write; it has written nothing."""


class GestureSurface(Protocol):
    """A painting surface whose gesture the guard can end."""

    def finish_gesture(self) -> None:
        """End the gesture as if released at its last point."""


class GestureGuard(QObject):
    """One per window: whether a gesture is held, and the gate for writing jobs."""

    #: A gesture has ended and its step, if it made one, is in.
    gestureEnded = Signal()
    #: A press was refused because a job is writing.
    pressRefused = Signal()
    #: A job has to wait to write (emitted on the job's thread, handled queued).
    jobWaiting = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        """Start with no gesture held and no job writing."""
        super().__init__(parent)
        self._gate = threading.Condition()
        self._surface: Optional[GestureSurface] = None
        self._ending = 0
        self._own = 0
        self._pressing = 0
        self._job_writing = False
        self._jobs_waiting = 0
        self._window_actions: List[QAction] = []
        self._release_check = QTimer(self)
        self._release_check.setInterval(GESTURE_RELEASE_CHECK_MS)
        self._release_check.timeout.connect(self._on_release_check)
        self.jobWaiting.connect(self._on_release_check)

    # -- the gesture ------------------------------------------------------

    def begin(self, surface: GestureSurface) -> bool:
        """Hold a gesture on ``surface``; ``False`` while a job is writing.

        A gesture still held here has lost its release, so it is ended first.
        """
        if self._ending:
            return False
        held = self._surface
        if held is not None:
            held.finish_gesture()
            self._release()
        with self._gate:
            allowed = not self._job_writing
            if allowed:
                self._surface = surface
        if not allowed:
            self.pressRefused.emit()
            return False
        self._update_release_check()
        return True

    @contextmanager
    def ending(self) -> Iterator[None]:
        """Wrap the handling of a release; the gesture ends when it is left."""
        self._ending += 1
        try:
            yield
        finally:
            self._ending -= 1
            if not self._ending:
                self._release()

    def settle(self) -> None:
        """End a gesture whose release was lost.

        Does nothing while a release is being handled: a question may be open
        then, with the button up.
        """
        surface = self._surface
        if surface is None or self._ending:
            return
        if QGuiApplication.mouseButtons() & Qt.MouseButton.LeftButton:
            return
        surface.finish_gesture()
        if self._surface is surface:
            self._release()

    def is_held(self) -> bool:
        """Return whether a gesture is held."""
        self.settle()
        return self._surface is not None

    def refuses_command(self) -> bool:
        """Return whether a command must not run now.

        ``True`` while a gesture is held, except for the gesture's own step.
        """
        if self._own:
            return False
        return self.is_held()

    @contextmanager
    def own_step(self) -> Iterator[None]:
        """Let the gesture's own step pass the undo stack."""
        self._own += 1
        try:
            yield
        finally:
            self._own -= 1

    def _release(self) -> None:
        with self._gate:
            was_held = self._surface is not None
            self._surface = None
            self._gate.notify_all()
        if was_held:
            self._update_release_check()
            self.gestureEnded.emit()

    # -- the gate ---------------------------------------------------------

    @contextmanager
    def pressing(self) -> Iterator[bool]:
        """Wrap a press that holds no gesture; yield whether it is allowed."""
        with self._gate:
            allowed = not self._job_writing
            if allowed:
                self._pressing += 1
        if not allowed:
            self.pressRefused.emit()
        try:
            yield allowed
        finally:
            if allowed:
                with self._gate:
                    self._pressing -= 1
                    self._gate.notify_all()

    @contextmanager
    def job_writes(self, cancel: threading.Event) -> Iterator[bool]:
        """Hold the gate on a worker's thread while a job's changes are in.

        Waits, with no time limit, while a gesture is held. Yields whether the
        job may write: ``False`` once ``cancel`` is set.
        """
        with self._gate:
            if self._closed_to_jobs() and not cancel.is_set():
                self._jobs_waiting += 1
                self.jobWaiting.emit()
                while self._closed_to_jobs() and not cancel.is_set():
                    self._gate.wait()
                self._jobs_waiting -= 1
            allowed = not cancel.is_set()
            if allowed:
                self._job_writing = True
        try:
            yield allowed
        finally:
            if allowed:
                with self._gate:
                    self._job_writing = False
                    self._gate.notify_all()

    def wake_jobs(self) -> None:
        """Make every waiting job look at its cancel event again."""
        with self._gate:
            self._gate.notify_all()

    def _closed_to_jobs(self) -> bool:
        return self._surface is not None or self._pressing > 0 or self._job_writing

    # -- a lost release while a job waits ----------------------------------

    @Slot()
    def _on_release_check(self) -> None:
        self.settle()
        self._update_release_check()

    def _update_release_check(self) -> None:
        """Run the timer only while a gesture is held and a job waits."""
        with self._gate:
            needed = self._surface is not None and self._jobs_waiting > 0
        if not needed:
            self._release_check.stop()
        elif not self._release_check.isActive():
            self._release_check.start()

    # -- keys -------------------------------------------------------------

    def watch_window(self, window: QMainWindow) -> None:
        """Stand at every action of ``window`` that has a shortcut.

        Call once, after the last action is made. Where the menu bar is the
        system's own, a key taken by it never reaches the action as a shortcut,
        so the window and each dock are watched as well.
        """
        self._window_actions = [
            action for action in window.findChildren(QAction) if action.shortcuts()
        ]
        for action in self._window_actions:
            action.installEventFilter(self)
        if window.menuBar().isNativeMenuBar():
            window.installEventFilter(self)
            for dock in window.findChildren(QDockWidget):
                dock.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Stop a key, shortcut or keyboard menu while a gesture is held."""
        kind = event.type()
        if isinstance(watched, QAction):
            return kind == QEvent.Type.Shortcut and self._stops_window_command()
        if isinstance(watched, QGraphicsView):
            return self._filter_surface(event)
        if (
            kind == QEvent.Type.ShortcutOverride
            and isinstance(event, QKeyEvent)
            and self._is_window_shortcut(event)
            and self._stops_window_command()
        ):
            event.accept()
            return True
        return False

    def _filter_surface(self, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.ContextMenu:
            stops = (
                isinstance(event, QContextMenuEvent)
                and event.reason() == QContextMenuEvent.Reason.Keyboard
                and self.is_held()
            )
        elif kind in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress):
            stops = self.is_held() and not (
                kind == QEvent.Type.KeyPress
                and isinstance(event, QKeyEvent)
                and event.key() in _SURFACE_KEYS
            )
        else:
            return False
        if stops:
            event.accept()
        return stops

    def _stops_window_command(self) -> bool:
        """Whether a window command pressed outside a surface is stopped."""
        return self.is_held() and not is_text_entry_widget(QApplication.focusWidget())

    def _is_window_shortcut(self, event: QKeyEvent) -> bool:
        pressed = QKeySequence(event.keyCombination())
        return any(pressed in action.shortcuts() for action in self._window_actions)


class GuardedUndoStack(QUndoStack):
    """An undo stack that refuses what is not the held gesture's own step."""

    def __init__(self, guard: GestureGuard, parent: Optional[QObject] = None) -> None:
        """Bind to the window's ``guard``."""
        super().__init__(parent)
        self._guard = guard
        self._refused_macros = 0

    def push(self, cmd: QUndoCommand, /) -> None:
        """Add ``cmd``, unless a gesture is held and it is not its own."""
        if not self._guard.refuses_command():
            super().push(cmd)

    def beginMacro(self, text: str, /) -> None:  # noqa: N802 (Qt override)
        """Open a macro, unless a gesture is held."""
        if self._guard.refuses_command():
            self._refused_macros += 1
            return
        super().beginMacro(text)

    def endMacro(self) -> None:  # noqa: N802 (Qt override)
        """Close the macro that was opened; a refused one was never opened."""
        if self._refused_macros:
            self._refused_macros -= 1
            return
        super().endMacro()

    def undo(self) -> None:
        """Undo, unless a gesture is held."""
        if not self._guard.refuses_command():
            super().undo()

    def redo(self) -> None:
        """Redo, unless a gesture is held."""
        if not self._guard.refuses_command():
            super().redo()

    def setIndex(self, idx: int, /) -> None:  # noqa: N802 (Qt override)
        """Move through the history, unless a gesture is held."""
        if not self._guard.refuses_command():
            super().setIndex(idx)
