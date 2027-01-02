"""Subprocess reproducer of the parentless-``QUndoStack`` teardown crash.

It is a module of its own, not part of ``test_aids_teardown_segfault.py``, which is a
different guard (the conftest disposal contract).

The hazard
==========
A ``QObject`` that (1) holds the ONLY remaining reference to a parentless
``QUndoStack`` in an attribute, and (2) has a bound method of itself connected to a
signal of that stack, crashes natively (an access violation, PySide6 6.11.1) when it
is released after a Python ``QUndoCommand`` subclass instance was pushed: the stack is
destroyed from inside the holder's own teardown.  ``Timelapse_Controls.bind_undo_stack``
is that shape.  ``Frame_Tags_Panel`` and ``Layer_Panel`` hold a stack and push to it
but connect nothing of their own, so they are a guard, not a reproduction.

How each case runs
==================
Every case runs in a CHILD process (``sys.executable``, ``QT_QPA_PLATFORM=offscreen``,
a fresh interpreter, the ``QSettings`` store redirected under ``tmp_path``).  The
child builds the subject, binds a parentless stack holding one pushed command through
the real entry point (``bind_undo_stack`` / ``set_context``), drops the local stack
and then the subject, and prints a marker.  The parent asserts the exit code and the
marker.  A native crash kills only the child, so the module is safe under xdist.

The child redirects the settings store with an inline copy of the logic of
``conftest.redirect_settings_store`` instead of importing it: importing
``testing.suites.ui.conftest`` wraps the ``__init__`` of every disposable widget
class (``Timelapse_Controls`` included) at import time, and the reproducer must run
the unwrapped product class.  The child puts the repository root first on
``sys.path`` and exits 2 if ``pixelart_creator`` was imported from anywhere else, so a
run can never silently measure a different checkout.

This module does not use the ``theme`` fixture of the suite's conftest (see the
override below): no theme is applied in the child and no ``QApplication`` exists in
the parent, so a light/dark parametrisation would only run every child twice.

The cases and the result EXPECTED on the unhardened base, written BEFORE the first run
==========================================================================================
(this table is also the data ``EXPECTED_ON_THE_UNHARDENED_BASE``)

====================== ================================ =============================
case                   unhardened base                  hardened widget
====================== ================================ =============================
timelapse_controls     the platform crash code (RED)    exit 0 and the marker
frame_tags_panel       exit 0 and the marker (a guard)  exit 0 and the marker
layer_panel            exit 0 and the marker (a guard)  exit 0 and the marker
positive_control       the platform crash code          the platform crash code (*)
negative_control       exit 0 and the marker            exit 0 and the marker
qundogroup_control     exit 0 and the marker (**)       exit 0 and the marker (**)
detector_selftest      the platform crash code (**)     the platform crash code (**)
====================== ================================ =============================

(*) If the positive control exits 0 on the lock version, upstream has fixed the
crash: that is reported to the user as the finding.  It is never skipped and never
marked xfail, and its test below says so in its failure message.

(**) Set from a measurement made on the unhardened base (see the next section);
``qundogroup_control`` and ``detector_selftest`` do not touch the product widget, so
the hardening cannot change them.

The measurement the two last cases rest on
==========================================
Measured on Windows 11, CPython 3.14.10, ``QT_QPA_PLATFORM=offscreen``, on PySide6 6.10.1, 6.11.1,
6.11.3, 6.12.0 and 6.12.1, three runs per version (15 of 15 identical per case):

* ``qundogroup_control``: exit 0 with its marker.
* ``detector_selftest`` (``faulthandler._read_null()``): exit 3221225477 (0xC0000005),
  no marker; ``is_platform_crash`` classes it as a crash.

Those two numbers are WINDOWS measurements.  No POSIX value was measured, so none is
written here.  The tests therefore assert through the module's own platform crash
classification (``is_platform_crash``) on every platform, and add the Windows literal
(``MEASURED_ON_WINDOWS``) only under a ``sys.platform == "win32"`` guard.  On a POSIX
runner the ``qundogroup_control`` test requires "not a platform crash" and the
``detector_selftest`` test requires "a platform crash"; those are the classification,
not a measured exit code, and a POSIX run that disagrees is a finding to report, never
a number to adjust here.

Unmeasured at writing: the per-case runtime.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, NamedTuple, Tuple

import pytest

#: The repository root (``testing/suites/ui/<this file>`` -> three parents up).
_REPO_ROOT = Path(__file__).resolve().parents[3]

#: Hard bound on one child (import of PySide6 + the product, one widget, one crash).
_CHILD_TIMEOUT_SECONDS = 180

#: The line every child prints when its case ran to the end without dying.
_MARKER_TEMPLATE = "MARKER {case} OK"

# --------------------------------------------------------------------------- #
# The platform crash code, and the detector built on it                       #
# --------------------------------------------------------------------------- #

#: Windows reports an access violation as 0xC0000005 (3221225477 unsigned; some
#: wrappers show it as the signed -1073741819).  POSIX reports death by SIGSEGV as
#: ``-11`` from ``subprocess`` (a shell would show 139).  Only these are "a crash".
if sys.platform == "win32":
    CRASH_CODES: Tuple[int, ...] = (0xC0000005, 0xC0000005 - (1 << 32))
else:
    CRASH_CODES = (-int(signal.SIGSEGV),)


def is_platform_crash(code: int) -> bool:
    """Whether ``code`` is this platform's native-crash exit code."""
    return code in CRASH_CODES


#: Case name -> expected outcome on the unhardened base.  ``"crash"`` means
#: ``is_platform_crash``; ``0`` means exit 0 with the marker; ``"no_crash"`` means "not
#: ``is_platform_crash``" (the platform-independent form of the measured exit 0, used
#: where no POSIX code was measured).  The first five were written before the first run;
#: the last two were set from the measurement described in the module docstring.
EXPECTED_ON_THE_UNHARDENED_BASE: Dict[str, object] = {
    "timelapse_controls": "crash",
    "frame_tags_panel": 0,
    "layer_panel": 0,
    "positive_control": "crash",
    "negative_control": 0,
    "qundogroup_control": "no_crash",
    "detector_selftest": "crash",
}

#: What measured the two cases above that were written without a code: Windows 11,
#: CPython 3.14.10, offscreen, PySide6 6.10.1, 6.11.1, 6.11.3, 6.12.0 and 6.12.1, three
#: runs per version, 15 of 15 identical per case.
MEASUREMENT_SOURCE = (
    "Windows 11, CPython 3.14.10, offscreen, PySide6 6.10.1 to 6.12.1, "
    "3 runs per version, 15 of 15 identical per case"
)

#: The exit codes that measurement gave, on WINDOWS ONLY (CPython 3.14.10, offscreen,
#: PySide6 6.10.1 to 6.12.1, 15 of 15 runs each).  Used only under a
#: ``sys.platform == "win32"`` guard; no POSIX value was measured and none is invented.
MEASURED_ON_WINDOWS: Dict[str, int] = {
    "qundogroup_control": 0,
    "detector_selftest": 0xC0000005,  # 3221225477
}


@pytest.fixture
def theme():  # noqa: D401 - overrides the autouse, parametrised conftest fixture
    """Override the suite's autouse ``theme``: these cases are theme-independent.

    The conftest fixture builds a ``QApplication`` in the parent and runs every test
    once per theme.  The subject of every case here lives in a child process that
    applies no theme, so a second run would only repeat the same children.
    """
    return None


# --------------------------------------------------------------------------- #
# The child                                                                   #
# --------------------------------------------------------------------------- #

# The child script.  argv: case, repository root, settings-store root.  Exit codes the
# child chooses itself: 0 (ran to the end; the marker is printed), 2 (the product was
# imported from outside the repository root), 3 (the settings store is not isolated),
# 4 (unknown case).  Anything else is the platform's, e.g. the access violation.
_CHILD_SOURCE = r"""
import os, signal, sys
from pathlib import Path

case = sys.argv[1]
repo_root = Path(sys.argv[2]).resolve()
qs_root = Path(sys.argv[3])
sys.path.insert(0, str(repo_root))


def say(message):
    print("[child] " + message, file=sys.stderr, flush=True)


if case == "detector_selftest":
    # A child that dies natively on purpose, with no Qt involved.  faulthandler's
    # _read_null reads address 0 in C, so the process takes a real access violation /
    # SIGSEGV.  MEASURED while writing this module (Python 3.14.10, Windows): the first
    # choice, ctypes.windll.kernel32.RaiseException(0xC0000005, ...), does NOT kill the
    # process -- ctypes turns the fault into OSError and the child exits 1 -- so it
    # could never exercise the detector; ctypes.string_at(0) behaves the same.
    # faulthandler._sigsegv() exits 3 and os.abort() exits 3221226505 (0xC0000409), which
    # are deaths but not the access-violation code.  _read_null() exits 3221225477.
    import faulthandler
    say("about to die natively")
    faulthandler._read_null()
    say("survived")          # not reached when the process dies as intended
    print("MARKER " + case + " OK", flush=True)
    sys.exit(0)

from PySide6.QtCore import QCoreApplication, QObject, QSettings
from PySide6.QtGui import QUndoCommand, QUndoGroup, QUndoStack
from PySide6.QtWidgets import QApplication

import pixelart_creator
product_file = Path(pixelart_creator.__file__).resolve()
if repo_root not in product_file.parents:
    say("pixelart_creator imported from " + str(product_file) + ", outside " + str(repo_root))
    sys.exit(2)

# --- the settings store, redirected (the logic of conftest.redirect_settings_store) ---
from pixelart_creator.ui.app import APPLICATION_NAME, ORGANIZATION_NAME
qs_root.mkdir(parents=True, exist_ok=True)
for fmt in (QSettings.Format.NativeFormat, QSettings.Format.IniFormat):
    for scope in (QSettings.Scope.UserScope, QSettings.Scope.SystemScope):
        QSettings.setPath(fmt, scope, str(qs_root))
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QCoreApplication.setOrganizationName(ORGANIZATION_NAME)
QCoreApplication.setApplicationName(APPLICATION_NAME)
where = Path(QSettings().fileName()).resolve()
if qs_root.resolve() not in where.parents:
    say("settings store NOT isolated: " + str(where))
    sys.exit(3)

app = QApplication([])


class Cmd(QUndoCommand):              # a Python subclass with Python virtuals
    def redo(self): pass
    def undo(self): pass


class Holder(QObject):
    def slot(self, index):            # a bound method used as the slot
        pass


KEEP_ALIVE = []


def case_timelapse_controls():
    from pixelart_creator.ui.timelapse_controls import Timelapse_Controls
    subject = Timelapse_Controls()
    stack = QUndoStack()                          # parentless
    subject.bind_undo_stack(stack)                # the real entry point
    stack.push(Cmd())
    say("pushed")
    del stack                                     # subject._stack holds the last reference
    say("local stack dropped, releasing the widget")
    del subject
    say("widget released")


def _document():
    from pixelart_creator.logic.document import Document
    from pixelart_creator.logic.palette import Palette
    return Document(16, 16, palette=Palette([(0, 0, 0, 255), (255, 255, 255, 255)]))


def case_frame_tags_panel():
    from pixelart_creator.ui.frame_tags_panel import Frame_Tags_Panel
    document = _document()
    subject = Frame_Tags_Panel()
    stack = QUndoStack()
    subject.set_context(document, stack, lambda: None)   # the real entry point
    stack.push(Cmd())
    say("pushed")
    del stack
    say("local stack dropped, releasing the panel")
    del subject
    say("panel released")


def case_layer_panel():
    from pixelart_creator.ui.layer_panel import Layer_Panel
    document = _document()
    subject = Layer_Panel()
    stack = QUndoStack()
    subject.set_context(document, stack, lambda: None)   # the real entry point
    stack.push(Cmd())
    say("pushed")
    del stack
    say("local stack dropped, releasing the panel")
    del subject
    say("panel released")


def repro_min(variant):
    # The minimal reproduction of the crash, cut to the two variants this module uses.
    holder = Holder()
    stack = QUndoStack()
    holder._stack = stack                          # the holder keeps the stack alive
    if variant == "lambda_slot":
        stack.indexChanged.connect(lambda i: None)
    else:
        stack.indexChanged.connect(holder.slot)
    stack.push(Cmd())
    say("pushed")
    del stack                                      # holder._stack is the last reference
    say("local dropped, releasing holder")
    del holder                                     # the stack is released inside holder's teardown
    say("holder released")


def case_positive_control():
    repro_min("base")


def case_negative_control():
    repro_min("lambda_slot")


def case_qundogroup_control():
    # The shape was never measured before this module.  Same hazard, one level over: a parentless
    # QUndoGroup, the holder's only owner reference, with a bound method of the holder
    # connected to the group's indexChanged and a Python command pushed on a stack the
    # group owns (QUndoStack(group) adds the stack to the group).
    holder = Holder()
    group = QUndoGroup()
    stack = QUndoStack(group)
    group.setActiveStack(stack)
    holder._group = group
    group.indexChanged.connect(holder.slot)
    stack.push(Cmd())
    say("pushed")
    del stack
    del group
    say("locals dropped, releasing holder")
    del holder
    say("holder released")


CASES = {
    "timelapse_controls": case_timelapse_controls,
    "frame_tags_panel": case_frame_tags_panel,
    "layer_panel": case_layer_panel,
    "positive_control": case_positive_control,
    "negative_control": case_negative_control,
    "qundogroup_control": case_qundogroup_control,
}
if case not in CASES:
    say("unknown case " + case)
    sys.exit(4)
CASES[case]()
print("MARKER " + case + " OK", flush=True)
"""


class ChildResult(NamedTuple):
    """What one child produced."""

    code: int
    stdout: str
    stderr: str


def run_case(case: str, tmp_path: Path) -> ChildResult:
    """Run ``case`` in a fresh interpreter and return its exit code and output.

    A child that does not finish inside the timeout fails the test (a hang is not a
    crash and is not an expected outcome of any case).
    """
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("PYTHON") and not key.startswith("QT_")
    }
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        done = subprocess.run(
            [
                sys.executable,
                "-c",
                _CHILD_SOURCE,
                case,
                str(_REPO_ROOT),
                str(tmp_path / "qs-root"),
            ],
            cwd=str(tmp_path),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=_CHILD_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:  # pragma: no cover - a hang is a failure
        pytest.fail(f"case {case!r} did not finish in {_CHILD_TIMEOUT_SECONDS}s: {exc}")
    return ChildResult(done.returncode, done.stdout, done.stderr)


def _describe(case: str, result: ChildResult) -> str:
    """The child's whole outcome, for a failure message (never summarised)."""
    return (
        f"case {case!r}: exit code {result.code} (crash codes here: {CRASH_CODES}; "
        f"is_platform_crash={is_platform_crash(result.code)})\n"
        f"--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}"
    )


def _assert_exits_0_with_marker(case: str, result: ChildResult) -> None:
    marker = _MARKER_TEMPLATE.format(case=case)
    assert result.code == 0 and marker in result.stdout, _describe(case, result)


def _assert_crashes_without_marker(case: str, result: ChildResult) -> None:
    marker = _MARKER_TEMPLATE.format(case=case)
    assert is_platform_crash(result.code) and marker not in result.stdout, _describe(
        case, result
    )


# --------------------------------------------------------------------------- #
# The tests                                                                   #
# --------------------------------------------------------------------------- #


def test_c_18_timelapse_controls_survives_teardown_with_a_parentless_stack(tmp_path):
    """C-18: the real widget, bound to a parentless stack holding one
    pushed command, is released after the stack and the child exits 0 with its marker.

    RED on the unhardened base: the child dies with the platform crash code.
    """
    _assert_exits_0_with_marker(
        "timelapse_controls", run_case("timelapse_controls", tmp_path)
    )


@pytest.mark.parametrize("case", ["frame_tags_panel", "layer_panel"])
def test_c_20_panel_holding_a_parentless_stack_exits_0(case, tmp_path):
    """C-20: a guard, not a reproduction.  The panel holds and pushes to the
    parentless stack but connects nothing of its own, so the child exits 0 with
    its marker on the base and on the hardened tree.
    """
    _assert_exits_0_with_marker(case, run_case(case, tmp_path))


def test_c_20_positive_control_still_crashes(tmp_path):
    """C-20: the ``base`` variant of the child's ``repro_min`` exits with the crash code.

    This is the instrument's own proof that the hazard exists on the interpreter and
    PySide6 under test.  It is never skipped and never xfail.  If it EXITS 0, the
    failure below is not a defect of the product: upstream may have fixed the crash,
    and that is reported to the user as the finding.
    """
    result = run_case("positive_control", tmp_path)
    assert is_platform_crash(result.code) and "MARKER positive_control OK" not in (
        result.stdout
    ), (
        "FINDING: the positive control did not crash; if it exited 0, report "
        "to the user that the installed PySide6 may carry an upstream fix. Never "
        "skip or xfail this test.\n" + _describe("positive_control", result)
    )


def test_c_20_negative_control_exits_0(tmp_path):
    """C-20: the ``lambda_slot`` variant of ``repro_min`` (no bound method connected) exits 0
    with its marker, so a crash seen above is the connect and not the harness.
    """
    _assert_exits_0_with_marker(
        "negative_control", run_case("negative_control", tmp_path)
    )


def test_qundogroup_control_runs_and_reports_its_exit_code(
    tmp_path, record_property, capsys
):
    """C-20: the QUndoGroup control exits without a native crash.

    Expectation set from the measurement in the module docstring: on every
    platform the child is NOT a platform crash (``is_platform_crash``); on Windows,
    where it was measured, it exits 0 with its marker (15 of 15 runs).  It is one
    group shape on one platform: it does not show other shapes safe.
    """
    case = "qundogroup_control"
    result = run_case(case, tmp_path)
    record_property("exit_code", result.code)
    print(
        f"REPORT {case}: exit code {result.code}; crash={is_platform_crash(result.code)}"
    )
    assert not is_platform_crash(result.code), _describe(case, result)
    if sys.platform == "win32":
        assert result.code == MEASURED_ON_WINDOWS[case], _describe(case, result)
        assert _MARKER_TEMPLATE.format(case=case) in result.stdout, _describe(
            case, result
        )


def test_detector_selftest_runs_and_reports_its_exit_code(tmp_path, record_property):
    """C-20: a child that dies natively on purpose proves the detector sees a death.

    Expectation set from the measurement in the module docstring: on every
    platform the detector classes the child's exit code as a crash and the marker is
    never printed; on Windows, where it was measured, the code is exactly 3221225477
    (0xC0000005; 15 of 15 runs).  No POSIX code was measured (it may be SIGSEGV or
    SIGBUS), so none is asserted: a POSIX disagreement with the classification is a
    finding to report, not a number to adjust here.
    """
    case = "detector_selftest"
    result = run_case(case, tmp_path)
    record_property("exit_code", result.code)
    record_property("detector_says_crash", is_platform_crash(result.code))
    print(
        f"REPORT {case}: exit code {result.code}; "
        f"is_platform_crash={is_platform_crash(result.code)}"
    )
    assert is_platform_crash(result.code), _describe(case, result)
    assert _MARKER_TEMPLATE.format(case=case) not in result.stdout, _describe(
        case, result
    )
    if sys.platform == "win32":
        assert result.code == MEASURED_ON_WINDOWS[case], _describe(case, result)


def test_the_expectation_table_covers_every_case():
    """The data table and the child's case list name the same seven cases, every case
    carries an expectation, and the Windows measurements cover exactly the two cases
    that were set from the measurement in the module docstring.
    """
    child_cases: List[str] = [
        "timelapse_controls",
        "frame_tags_panel",
        "layer_panel",
        "positive_control",
        "negative_control",
        "qundogroup_control",
        "detector_selftest",
    ]
    assert sorted(EXPECTED_ON_THE_UNHARDENED_BASE) == sorted(child_cases)
    assert all(value is not None for value in EXPECTED_ON_THE_UNHARDENED_BASE.values())
    assert set(MEASURED_ON_WINDOWS) == {"qundogroup_control", "detector_selftest"}
    assert MEASURED_ON_WINDOWS["detector_selftest"] == 3221225477
    assert "15 of 15" in MEASUREMENT_SOURCE
