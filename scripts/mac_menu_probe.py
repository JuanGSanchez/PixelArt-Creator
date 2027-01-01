#!/usr/bin/env python
# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Mac menu-bar probe: Cmd+Z and Cmd+A, sent by the system, during a stroke.

The rule under test (REQ-P1-UI-027, ADR-0082): while a stroke is held, a
command does not run and is not kept. The test suite cannot show what the
Mac's own menu bar does with such a key, because a key sent by Qt's test
tools stays inside Qt. This probe opens the real window on macOS and posts
the keys, and the mouse of the stroke, as system events
(SC-P1-UI-027-28).

For each key it does, on a new drawing:

1. two pencil strokes;
2. the control: the key with no button held, which must run the command
   through the menu bar;
3. the key while a third stroke is held;
4. the release, and a check that nothing was lost or run late;
5. the key again, which must run the command.

Two ways of sending the key are tried in this order: CGEventPost, and then
System Events through ``osascript``. The first way whose control works is
used. The mouse is always sent with CGEventPost.

The last line names one outcome:

``PROVED``
    Both controls worked and both keys did nothing during the stroke.
``RULE BROKEN``
    A control worked and the key changed something during the stroke, ran
    late, or the command did not run after the release. Exit status 1.
``NOT PROVED``
    Anything else: the control did not work, an event did not arrive, the
    machine is not a Mac, or the probe did not finish. It is a warning, never
    a success. Exit status 0.

The work runs in a child process, so that a crash or a hang still ends with
an outcome line.

Run: ``python scripts/mac_menu_probe.py``
"""

from __future__ import annotations

import ctypes
import ctypes.util
import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

from PySide6 import __version__ as PYSIDE_VERSION
from PySide6.QtCore import (
    QEvent,
    QEventLoop,
    QObject,
    QPoint,
    QPointF,
    QSettings,
    QStandardPaths,
    Qt,
    QTimer,
    qVersion,
)
from PySide6.QtGui import (
    QAction,
    QGuiApplication,
    QKeyEvent,
    QKeySequence,
    QShortcutEvent,
)
from PySide6.QtWidgets import QApplication, QMenu

PREFIX = "mac-menu-probe:"
KEY_LINE = "KEY"

PROVED = "PROVED"
RULE_BROKEN = "RULE BROKEN"
NOT_PROVED = "NOT PROVED"

#: Longest time the child process may take before it is stopped.
CHILD_TIMEOUT_S = 420.0
#: Longest wait for a command that is expected to run.
CONTROL_WAIT_S = 3.0
#: Wait after a key that is expected to do nothing. It is not shorter than
#: the control's own settle time plus a wide margin for a queued menu action.
HELD_WAIT_S = 2.0
#: Time given to the event loop after each mouse event.
SETTLE_S = 0.15

#: Columns of every stroke: start, the point reached when the key is sent, end.
X_START, X_MIDDLE, X_END = 24, 32, 40
#: Rows of the two earlier strokes and of the held one (a 64 x 64 drawing).
ROW_FIRST, ROW_SECOND, ROW_HELD = 24, 32, 40
ZOOM = 8.0

Pixel = Tuple[int, int]


@dataclass(frozen=True)
class Key:
    """One command key the probe sends."""

    name: str
    command: str
    letter: str
    mac_keycode: int
    qt_key: Qt.Key


# Virtual key codes of the ANSI layout (the layout of the hosted runner).
UNDO = Key("Cmd+Z", "Undo", "z", 0x06, Qt.Key.Key_Z)
SELECT_ALL = Key("Cmd+A", "Select All", "a", 0x00, Qt.Key.Key_A)
KEYS = (UNDO, SELECT_ALL)
WAYS = ("CGEventPost", "System Events")


@dataclass
class Observation:
    """What one run of the scenario, with one key and one way, showed."""

    mouse_drew: bool = False
    control_ran: bool = False
    control_by_menu: bool = False
    held: bool = False
    key_arrived: bool = False
    damage_held: str = ""
    released: bool = False
    damage_released: str = ""
    stroke_complete: bool = False
    after_arrived: bool = False
    after_ran: bool = False


def judge(seen: Observation) -> Tuple[str, str]:
    """Return the outcome of one observation and the reason for it."""
    if not seen.mouse_drew:
        return NOT_PROVED, "the system's mouse events did not draw the earlier strokes"
    if not seen.control_ran:
        return NOT_PROVED, "the control did not run the command"
    if not seen.control_by_menu:
        return NOT_PROVED, "the control ran through Qt's shortcut map, not the menu bar"
    if not seen.held:
        return NOT_PROVED, "the stroke was not held with the keyboard on the canvas"
    if seen.damage_held:
        return RULE_BROKEN, seen.damage_held
    if not seen.released:
        return NOT_PROVED, "the release of the button never arrived"
    if seen.damage_released:
        return RULE_BROKEN, seen.damage_released
    if not seen.key_arrived:
        return NOT_PROVED, "the key never reached the program during the stroke"
    if not seen.stroke_complete:
        return NOT_PROVED, "the system's mouse events did not draw the whole stroke"
    if seen.after_ran:
        return PROVED, "did nothing during the stroke and ran after the release"
    if seen.after_arrived:
        return RULE_BROKEN, "the command did not run when pressed after the release"
    return NOT_PROVED, "the key sent after the release never reached the program"


def overall(lines: Iterable[str]) -> Tuple[str, str]:
    """Return the outcome of the whole run from the child's ``KEY`` lines."""
    results: Dict[str, Tuple[str, str]] = {}
    for line in lines:
        parts = line.rstrip("\r\n").split("|", 3)
        if len(parts) == 4 and parts[0] == KEY_LINE:
            results[parts[1]] = (parts[2], parts[3])
    detail = "; ".join(
        (
            f"{key.name} {results[key.name][0]} ({results[key.name][1]})"
            if key.name in results
            else f"{key.name} {NOT_PROVED} (no result: the probe did not reach it)"
        )
        for key in KEYS
    )
    outcomes = [results.get(key.name, (NOT_PROVED, ""))[0] for key in KEYS]
    if RULE_BROKEN in outcomes:
        return RULE_BROKEN, detail
    if all(outcome == PROVED for outcome in outcomes):
        return PROVED, detail
    return NOT_PROVED, detail


def say(text: str) -> None:
    """Print one line of the log at once."""
    print(f"{PREFIX} {text}", flush=True)


def pump(seconds: float) -> None:
    """Run the event loop, as the application does, for ``seconds``."""
    loop = QEventLoop()
    QTimer.singleShot(int(seconds * 1000), loop.quit)
    loop.exec()


def wait_for(done: Callable[[], bool], seconds: float) -> bool:
    """Run the event loop until ``done()`` holds or ``seconds`` have passed."""
    end = time.monotonic() + seconds
    while True:
        if done():
            return True
        if time.monotonic() >= end:
            return False
        pump(0.05)


def button_down() -> bool:
    """Say whether Qt reports the left mouse button as down."""
    return bool(QGuiApplication.mouseButtons() & Qt.MouseButton.LeftButton)


class _CGPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class MacSystem:
    """System events and application state on macOS, through ``ctypes``."""

    _MOUSE_DOWN = 1
    _MOUSE_UP = 2
    _MOUSE_MOVED = 5
    _MOUSE_DRAGGED = 6
    _CLICK_STATE_FIELD = 1
    _HID_EVENT_TAP = 0
    _COMMAND_FLAG = 0x00100000
    _COMMAND_KEYCODE = 0x37

    def __init__(self) -> None:
        """Load the system libraries; nothing is posted here."""
        self._cg = ctypes.CDLL(_library("ApplicationServices"))
        self._cf = ctypes.CDLL(_library("CoreFoundation"))
        self._objc = ctypes.CDLL(_library("objc"))
        pointer = ctypes.c_void_p
        cg = self._cg
        cg.CGEventCreateMouseEvent.restype = pointer
        cg.CGEventCreateMouseEvent.argtypes = [
            pointer,
            ctypes.c_uint32,
            _CGPoint,
            ctypes.c_uint32,
        ]
        cg.CGEventCreateKeyboardEvent.restype = pointer
        cg.CGEventCreateKeyboardEvent.argtypes = [
            pointer,
            ctypes.c_uint16,
            ctypes.c_bool,
        ]
        cg.CGEventSetFlags.restype = None
        cg.CGEventSetFlags.argtypes = [pointer, ctypes.c_uint64]
        cg.CGEventSetIntegerValueField.restype = None
        cg.CGEventSetIntegerValueField.argtypes = [
            pointer,
            ctypes.c_uint32,
            ctypes.c_int64,
        ]
        cg.CGEventPost.restype = None
        cg.CGEventPost.argtypes = [ctypes.c_uint32, pointer]
        self._cf.CFRelease.restype = None
        self._cf.CFRelease.argtypes = [pointer]
        self._objc.objc_getClass.restype = pointer
        self._objc.objc_getClass.argtypes = [ctypes.c_char_p]
        self._objc.sel_registerName.restype = pointer
        self._objc.sel_registerName.argtypes = [ctypes.c_char_p]

    # -- mouse and keys ----------------------------------------------------

    def _post(self, event: Optional[int], flags: int) -> None:
        if not event:
            raise RuntimeError("the system did not create an event")
        self._cg.CGEventSetFlags(event, flags)
        self._cg.CGEventPost(self._HID_EVENT_TAP, event)
        self._cf.CFRelease(event)

    def _mouse(self, kind: int, point: QPoint) -> None:
        where = _CGPoint(float(point.x()), float(point.y()))
        event = self._cg.CGEventCreateMouseEvent(None, kind, where, 0)
        if event:
            self._cg.CGEventSetIntegerValueField(event, self._CLICK_STATE_FIELD, 1)
        # No modifier: a Command flag left over would make this a Ctrl+click.
        self._post(event, 0)

    def mouse_move(self, point: QPoint) -> None:
        """Move the pointer with no button held."""
        self._mouse(self._MOUSE_MOVED, point)

    def mouse_down(self, point: QPoint) -> None:
        """Press the left button."""
        self._mouse(self._MOUSE_DOWN, point)

    def mouse_drag(self, point: QPoint) -> None:
        """Move the pointer with the left button held."""
        self._mouse(self._MOUSE_DRAGGED, point)

    def mouse_up(self, point: QPoint) -> None:
        """Release the left button."""
        self._mouse(self._MOUSE_UP, point)

    def send_key(self, key: Key, way: str) -> str:
        """Send Command plus ``key``; return ``""``, or why it was not sent."""
        if way == "CGEventPost":
            for code, down, flags in (
                (self._COMMAND_KEYCODE, True, self._COMMAND_FLAG),
                (key.mac_keycode, True, self._COMMAND_FLAG),
                (key.mac_keycode, False, self._COMMAND_FLAG),
                (self._COMMAND_KEYCODE, False, 0),
            ):
                self._post(self._cg.CGEventCreateKeyboardEvent(None, code, down), flags)
            return ""
        return _system_events_keystroke(key.letter)

    # -- application state ------------------------------------------------

    def _send(
        self,
        result: Any,
        target: Optional[int],
        selector: bytes,
        *arguments: Tuple[Any, Any],
    ) -> Any:
        types = [ctypes.c_void_p, ctypes.c_void_p] + [kind for kind, _ in arguments]
        send = ctypes.CFUNCTYPE(result, *types)(("objc_msgSend", self._objc))
        name = self._objc.sel_registerName(selector)
        return send(target, name, *[value for _, value in arguments])

    def _application(self) -> Optional[int]:
        cls = self._objc.objc_getClass(b"NSApplication")
        shared = self._send(ctypes.c_void_p, cls, b"sharedApplication")
        return None if shared is None else int(shared)

    def activate(self) -> None:
        """Ask macOS to make this program the active one."""
        self._send(
            None,
            self._application(),
            b"activateIgnoringOtherApps:",
            (ctypes.c_bool, True),
        )

    def is_active(self) -> bool:
        """Say whether macOS holds this program to be the active one."""
        return bool(self._send(ctypes.c_bool, self._application(), b"isActive"))

    def menu_items(self) -> int:
        """Return the number of items in the system's menu bar (0: none)."""
        menu = self._send(ctypes.c_void_p, self._application(), b"mainMenu")
        if not menu:
            return 0
        return int(self._send(ctypes.c_long, menu, b"numberOfItems"))

    def may_post_events(self) -> str:
        """Say what macOS answers about this process posting events."""
        try:
            check = self._cg.CGPreflightPostEventAccess
        except AttributeError:
            return "unknown"
        check.restype = ctypes.c_bool
        check.argtypes = []
        return "yes" if check() else "no"


def _library(name: str) -> str:
    found = ctypes.util.find_library(name)
    if found is None:
        raise RuntimeError(f"the system library {name} was not found")
    return found


def _system_events_keystroke(letter: str) -> str:
    """Ask System Events to type Command plus ``letter``."""
    script = (
        f'tell application "System Events" to keystroke "{letter}" using command down'
    )
    process = subprocess.Popen(
        ["osascript", "-e", script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    # The event loop keeps running while the script does.
    if not wait_for(lambda: process.poll() is not None, 15.0):
        process.kill()
        process.communicate()
        return "osascript did not return (a permission question may be waiting)"
    _, error = process.communicate()
    if process.returncode != 0:
        return f"osascript failed: {error.strip()}"
    return ""


class KeyTrace(QObject):
    """Record how one command key arrives, without ever consuming an event."""

    def __init__(self, key: Key) -> None:
        """Watch for Command plus ``key``."""
        super().__init__()
        self._key = key
        self._sequence = QKeySequence(Qt.Modifier.CTRL | key.qt_key)
        self.arrived = False
        self.through_shortcut_map = False

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Note the key's events; return ``False`` so that they go on."""
        kind = event.type()
        if kind in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress):
            # Qt names the Mac's Command key "Control".
            if isinstance(event, QKeyEvent) and event.key() == self._key.qt_key:
                if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    self.arrived = True
        elif kind == QEvent.Type.Shortcut and isinstance(event, QShortcutEvent):
            if event.key() == self._sequence:
                self.arrived = True
                self.through_shortcut_map = True
        return False

    def __enter__(self) -> "KeyTrace":
        """Start watching the whole application."""
        app = QApplication.instance()
        assert app is not None
        app.installEventFilter(self)
        return self

    def __exit__(self, *_exc: object) -> None:
        """Stop watching."""
        app = QApplication.instance()
        assert app is not None
        app.removeEventFilter(self)


class Probe:
    """Run the scenario in the application's own window."""

    def __init__(self, window: Any, system: Any) -> None:
        """Drive ``window`` with the events of ``system``."""
        self._window = window
        self._system = system
        self._blank: Any = None

    # -- the drawing -------------------------------------------------------

    def _new_drawing(self) -> Any:
        self._window.new_document(64, 64)
        record = self._window.active_tab()
        record.view.set_zoom(ZOOM)
        record.view.centerOn(QPointF(32.0, 32.0))
        record.view.setFocus()
        pump(0.5)
        self._blank = record.scene.active_buffer().get_pixel(X_START, ROW_HELD)
        return record

    def _painted(self, record: Any, *rows: int) -> Set[Pixel]:
        buffer = record.scene.active_buffer()
        return {
            (x, row)
            for row in rows
            for x in range(X_START, X_END + 1)
            if buffer.get_pixel(x, row) != self._blank
        }

    def _whole(self, record: Any, row: int) -> bool:
        return len(self._painted(record, row)) == X_END - X_START + 1

    def _point(self, record: Any, x: int, row: int) -> QPoint:
        view = record.view
        local = view.mapFromScene(QPointF(x + 0.5, row + 0.5))
        return QPoint(view.viewport().mapToGlobal(local))

    # -- the mouse ---------------------------------------------------------

    def _press(self, record: Any, row: int) -> None:
        start = self._point(record, X_START, row)
        self._system.mouse_move(start)
        pump(SETTLE_S)
        self._system.mouse_down(start)
        pump(SETTLE_S)
        for x in range(X_START + 4, X_MIDDLE + 1, 4):
            self._system.mouse_drag(self._point(record, x, row))
            pump(SETTLE_S)

    def _release(self, record: Any, row: int) -> None:
        for x in range(X_MIDDLE + 4, X_END + 1, 4):
            self._system.mouse_drag(self._point(record, x, row))
            pump(SETTLE_S)
        self._system.mouse_up(self._point(record, X_END, row))
        # Longer than the double-click time, so the next press is a press.
        pump(0.6)

    def _stroke(self, record: Any, row: int) -> bool:
        self._press(record, row)
        self._release(record, row)
        return self._whole(record, row)

    # -- the scenario ------------------------------------------------------

    def _selected_all(self, record: Any) -> bool:
        mask = record.view.active_selection()
        return mask is not None and mask.count() == mask.width * mask.height

    def _menus_above(self, action: QAction) -> Optional[List[QMenu]]:
        """Return the menus from ``action`` up to the menu bar, or ``None``."""
        in_bar = self._window.menuBar().actions()
        for holder in action.associatedObjects():
            if not isinstance(holder, QMenu):
                continue
            if holder.menuAction() in in_bar:
                return [holder]
            above = self._menus_above(holder.menuAction())
            if above is not None:
                return [holder, *above]
        return None

    def _state(self, key: Key) -> str:
        """Say what Qt holds about the window's command on ``key``."""
        sequence = QKeySequence(Qt.Modifier.CTRL | key.qt_key)
        states = []
        for action in self._window.findChildren(QAction):
            if action.shortcut() != sequence:
                continue
            menus = self._menus_above(action)
            if menus is None:
                menu = "in no menu of the menu bar"
            else:
                menu = f"its menu enabled: {_yes(all(m.isEnabled() for m in menus))}"
            states.append(f"action enabled: {_yes(action.isEnabled())}, {menu}")
        return " and ".join(states) or "no such action found"

    def _say_states(self, key: Key, way: str, moment: str) -> None:
        """Print Qt's states for both commands, just before ``key`` is sent."""
        commands = "; ".join(f"{each.command}: {self._state(each)}" for each in KEYS)
        modal = QGuiApplication.modalWindow() is not None
        say(
            f"{key.name} by {way}: {moment}: {commands}; "
            f"modal window open: {_yes(modal)} "
            "(Qt's own states; the Mac's menu item was not read)"
        )

    def attempt(self, key: Key, way: str) -> Observation:
        """Run the scenario once for ``key``, sent by ``way``."""
        seen = Observation()
        record = self._new_drawing()
        under = QApplication.widgetAt(self._point(record, X_START, ROW_FIRST))
        say(f"canvas under the first point: {_yes(under is record.view.viewport())}")
        # A first click may only activate the window, so it gets a second try.
        first = self._stroke(record, ROW_FIRST) or self._stroke(record, ROW_FIRST)
        seen.mouse_drew = first and self._stroke(record, ROW_SECOND)
        if not seen.mouse_drew:
            return seen
        self._control(record, key, way, seen)
        if not (seen.control_ran and seen.control_by_menu):
            return seen
        self._held_and_after(record, key, way, seen)
        return seen

    def _control(self, record: Any, key: Key, way: str, seen: Observation) -> None:
        index = record.stack.index()
        first = self._painted(record, ROW_FIRST)

        def ran() -> bool:
            if key is SELECT_ALL:
                return self._selected_all(record)
            return bool(record.stack.index() == index - 1)

        self._say_states(key, way, "before the control's key")

        with KeyTrace(key) as trace:
            problem = self._system.send_key(key, way)
            if problem:
                say(f"{key.name} by {way}: {problem}")
                return
            seen.control_ran = wait_for(ran, CONTROL_WAIT_S)
            pump(SETTLE_S)
            seen.control_by_menu = not trace.through_shortcut_map
        if seen.control_ran and key is UNDO:
            # One stroke back, no more: the second is gone and the first whole.
            seen.control_ran = record.stack.index() == index - 1 and (
                self._painted(record, ROW_FIRST, ROW_SECOND) == first
            )
        if seen.control_ran and key is SELECT_ALL:
            record.view.clear_selection()
            pump(SETTLE_S)
        say(
            f"{key.name} by {way}: control ran {key.command}: "
            f"{_yes(seen.control_ran)}; "
            f"through the menu bar: {_yes(seen.control_by_menu)}; "
            f"key seen by the program: {_yes(trace.arrived)}"
        )

    def _held_and_after(
        self, record: Any, key: Key, way: str, seen: Observation
    ) -> None:
        rows = (ROW_FIRST, ROW_SECOND, ROW_HELD)
        index = record.stack.index()
        record.view.setFocus()
        self._press(record, ROW_HELD)
        ready = (
            button_down()
            and bool(self._painted(record, ROW_HELD))
            and QApplication.focusWidget() is record.view
        )
        before = self._painted(record, *rows)
        self._say_states(key, way, "while the button is held")

        with KeyTrace(key) as trace:
            problem = self._system.send_key(key, way)
            if problem:
                say(f"{key.name} by {way}, during the stroke: {problem}")
            pump(HELD_WAIT_S)
            seen.key_arrived = trace.arrived
        seen.held = ready and button_down()
        if before - self._painted(record, *rows):
            seen.damage_held = "painted pixels disappeared while the button was held"
        elif record.stack.index() != index:
            seen.damage_held = "an undo step changed while the button was held"
        elif record.view.active_selection() is not None:
            seen.damage_held = "a selection appeared while the button was held"

        self._release(record, ROW_HELD)
        seen.released = not button_down()
        if before - self._painted(record, *rows):
            seen.damage_released = "painted pixels disappeared after the release"
        elif record.view.active_selection() is not None:
            seen.damage_released = "Select All ran after the release, unasked"
        elif seen.released and record.stack.index() != index + 1:
            seen.damage_released = "the stroke is not one more undo step"
        seen.stroke_complete = self._whole(record, ROW_HELD)
        say(
            f"{key.name} by {way}: stroke held: {_yes(seen.held)}; "
            f"key seen by the program: {_yes(seen.key_arrived)}; "
            f"during: {seen.damage_held or 'nothing changed'}; "
            f"after the release: {seen.damage_released or 'nothing lost or run late'}"
        )
        if not seen.released or seen.damage_held or seen.damage_released:
            return

        first = self._painted(record, ROW_FIRST)

        def ran() -> bool:
            if key is SELECT_ALL:
                return self._selected_all(record)
            return bool(record.stack.index() == index) and (
                self._painted(record, *rows) == first
            )

        with KeyTrace(key) as trace:
            problem = self._system.send_key(key, way)
            if problem:
                say(f"{key.name} by {way}, after the release: {problem}")
            seen.after_ran = wait_for(ran, CONTROL_WAIT_S)
            seen.after_arrived = trace.arrived
        say(f"{key.name} by {way}: after the release ran: {_yes(seen.after_ran)}")

    def run(self) -> None:
        """Run every key and print one ``KEY`` line for each."""
        for key in KEYS:
            outcome, reason = NOT_PROVED, "no way of sending the key was tried"
            for way in WAYS:
                seen = self.attempt(key, way)
                outcome, reason = judge(seen)
                reason = f"by {way}: {reason}"
                say(f"{key.name} {outcome} {reason}")
                if seen.control_ran and seen.control_by_menu:
                    break
            print(f"{KEY_LINE}|{key.name}|{outcome}|{reason}", flush=True)


def _yes(value: bool) -> str:
    return "yes" if value else "no"


def describe(window: Any, system: Any) -> None:
    """Print whether the program is active and its menu bar is in place."""
    window.raise_()
    window.activateWindow()
    system.activate()
    pump(3.0)
    screen = QGuiApplication.primaryScreen().availableGeometry()
    say(
        f"program active: {_yes(system.is_active())}; "
        f"window active: {_yes(window.isActiveWindow())}; "
        f"menu bar is the system's: {_yes(window.menuBar().isNativeMenuBar())}; "
        f"items in that menu bar: {system.menu_items()}; "
        f"may post events: {system.may_post_events()}; "
        f"screen {screen.width()} x {screen.height()}"
    )


def child() -> int:
    """Open the window on a Mac and run the probe."""
    if sys.platform != "darwin":
        say("this machine is not a Mac; nothing was tried")
        return 0
    say(
        f"macOS {platform.mac_ver()[0]} {platform.machine()}, Qt {qVersion()}, "
        f"PySide6 {PYSIDE_VERSION}; keys: {', '.join(key.name for key in KEYS)}"
    )
    # The probe neither reads nor writes the settings of whoever runs it.
    folder = tempfile.mkdtemp(prefix="mac-menu-probe-", dir=os.getenv("RUNNER_TEMP"))
    QStandardPaths.setTestModeEnabled(True)
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(folder)
    )
    from pixelart_creator.ui.app import create_app

    app, window = create_app(["mac-menu-probe"])
    if app.platformName() != "cocoa":
        say(f"Qt runs on '{app.platformName()}', not 'cocoa'; nothing was tried")
        return 0
    system = MacSystem()
    describe(window, system)
    Probe(window, system).run()
    # Leave at once: closing the window is not part of what is probed.
    sys.stdout.flush()
    os._exit(0)


def supervise() -> int:
    """Run the child, then report one outcome; only ``RULE BROKEN`` fails."""
    process = subprocess.Popen(
        [sys.executable, "-u", os.path.abspath(__file__), "--child"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    watchdog = threading.Timer(CHILD_TIMEOUT_S, process.kill)
    watchdog.start()
    lines: List[str] = []
    assert process.stdout is not None
    for line in process.stdout:
        print(line, end="", flush=True)
        lines.append(line)
    status = process.wait()
    watchdog.cancel()
    if status != 0:
        say(f"the probe's process ended with status {status}")
    outcome, detail = overall(lines)
    level = {PROVED: "notice", RULE_BROKEN: "error"}.get(outcome, "warning")
    print(f"::{level} title=Mac menu-bar probe::{outcome}. {detail}", flush=True)
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(f"### Mac menu-bar probe: {outcome}\n\n{detail}\n")
    say(f"{outcome} - {detail}")
    return 1 if outcome == RULE_BROKEN else 0


def main(argv: Optional[List[str]] = None) -> int:
    """Run the probe (``--child`` is the process that does the work)."""
    arguments = sys.argv[1:] if argv is None else argv
    return child() if arguments == ["--child"] else supervise()


if __name__ == "__main__":
    sys.exit(main())
