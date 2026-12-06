"""Behavioural tests for ``scripts/check_reachability.py``, the reachability gate.

The gate reads the shipped Python with ``ast`` and reports objects that only
the tests reach, in three legs::

    signal leg   ENFORCING  a ``Signal`` no production code ``.connect``s
    class leg    ENFORCING  a class built or subclassed only by test code
    callable leg ADVISORY   a public callable no production code references

It exits 0 when nothing is new and nothing is stale, 1 on a new enforcing
finding or a stale baseline entry, and 2 on a usage, schema, parse or I/O
error. Known findings live in a baseline keyed by file, never by line, each
citing a product-backlog row; reached-but-invisible objects live in a separate
allowlist, each with a reason.

Every fixture is a small repository tree built under ``tmp_path`` and handed to
the script through its own ``--root``, ``--baseline`` and ``--allowlist``
flags, so the real repository is never the input under test. The one place the
suite looks at the real tree is the root census, which only LISTS directories
and reads ``pyproject.toml``: it never runs the scan over them.

Most cases call ``main()`` in-process, so the run can be measured for coverage.
A few go through the real command line with ``run_script`` to pin the process
exit code and the JSON on stdout.

The suite also proves its own fixtures. A standing case runs every planted
fixture against a scanner that reports nothing and asserts that each
fixture's expectation FAILS there, then runs the same fixtures against the
real scan and asserts they pass. A fixture that a silent scanner could satisfy
would prove nothing, and that case is what catches it.
"""

from __future__ import annotations

import builtins
import contextlib
import copy
import errno
import importlib.util
import io
import json
import os
import re
import shlex
import sys
import textwrap
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, NamedTuple

import pytest
import yaml

from .conftest import REPO_ROOT, SCRIPTS_DIR, run_script

SCRIPT = "check_reachability.py"

_SPEC = importlib.util.spec_from_file_location(
    "check_reachability", SCRIPTS_DIR / SCRIPT
)
assert _SPEC is not None and _SPEC.loader is not None
check_reachability = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("check_reachability", check_reachability)
_SPEC.loader.exec_module(check_reachability)

# The contract, written out here on purpose and NOT read back from the script:
# a test that took its expectations from the code under test could never see
# the code change.
PINNED_PRODUCTION_ROOTS = ("pixelart_creator", "sync_backend")
PINNED_ENTRY_ROOTS = ("deploy",)
PINNED_TEST_ROOTS = ("testing", "web_viewer/tests")
REQUIRED_DIRS = PINNED_PRODUCTION_ROOTS + PINNED_TEST_ROOTS

KIND_SIGNAL = "signal-not-connected-in-production"
KIND_CLASS = "class-instantiated-only-in-tests"
KIND_UNREFERENCED = "class-unreferenced"
KIND_CALLABLE = "callable-not-referenced-in-production"
LEG_OF_KIND = {
    KIND_SIGNAL: "signal",
    KIND_CLASS: "class",
    KIND_UNREFERENCED: "class",
    KIND_CALLABLE: "callable",
}

BASELINE_NAME = "reachability-baseline.json"
ALLOWLIST_NAME = "reachability-allowlist.json"
BACKLOG_ID = re.compile(r"M-\d{3}")


# --------------------------------------------------------------------------- #
# Fixture machinery.
# --------------------------------------------------------------------------- #
def _src(text: str) -> str:
    """Dedent a fixture source block and give it exactly one trailing newline."""
    return textwrap.dedent(text).strip("\n") + "\n"


class Outcome(NamedTuple):
    """What one run of a scanner produced."""

    code: int
    report: dict[str, Any]
    stdout: str
    stderr: str

    def findings(self) -> list[dict[str, Any]]:
        return self.report.get("findings", [])

    def new_values(self) -> set[str]:
        return {f["value"] for f in self.report.get("new_findings", [])}

    def find(self, value: str) -> dict[str, Any] | None:
        for finding in self.findings():
            if finding["value"] == value:
                return finding
        return None

    def kinds_of(self, value: str) -> set[str]:
        return {f["kind"] for f in self.findings() if f["value"] == value}

    def defined(self, leg: str) -> int:
        """How many objects of ``leg`` the scan found defined."""
        return self.report.get("scanned", {}).get("definitions", {}).get(leg, 0)


class Repo:
    """A tiny repository tree under ``tmp_path`` with every required root."""

    def __init__(self, base: Path) -> None:
        self.root = base / "repo"
        for rel in REQUIRED_DIRS:
            (self.root / rel).mkdir(parents=True, exist_ok=True)

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_src(text).encode("utf-8"))
        return path

    def add(self, files: dict[str, str]) -> "Repo":
        for rel, text in files.items():
            self.write(rel, text)
        return self

    def put_json(self, rel: str, data: object) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(json.dumps(data, indent=2).encode("utf-8"))
        return path

    def set_baseline(self, data: object) -> Path:
        return self.put_json(BASELINE_NAME, data)

    def set_allowlist(self, data: object) -> Path:
        return self.put_json(ALLOWLIST_NAME, data)

    def read_baseline(self) -> list[dict[str, Any]]:
        return json.loads((self.root / BASELINE_NAME).read_bytes())


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def assert_reached_and_silent(result: Outcome, value: str, leg: str) -> None:
    """Assert ``value`` was defined, scanned and left unreported.

    Silence alone proves nothing, because a scanner that reports nothing is
    silent about everything. The scan must also have seen a definition.
    """
    assert result.defined(leg) >= 1, "no %s definition was scanned" % leg
    assert result.find(value) is None


def scan(repo: Repo, *flags: str) -> Outcome:
    """Run ``main()`` in-process against ``repo`` and capture both streams."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = check_reachability.main(["--root", str(repo.root), *flags])
    text = out.getvalue()
    report = json.loads(text) if text.strip() else {}
    return Outcome(code, report, text, err.getvalue())


def entry(
    kind: str,
    value: str,
    file: str,
    backlog: str = "M-900",
    line: int | None = 1,
) -> dict[str, Any]:
    """Build one well-formed baseline entry."""
    return {
        "backlog": backlog,
        "file": file,
        "kind": kind,
        "leg": LEG_OF_KIND[kind],
        "line": line,
        "value": value,
    }


# Reusable fixture trees. Each is a dict of relative path -> source text.
def class_built_only_by_tests(
    name: str = "Brush", module: str = "widgets"
) -> dict[str, str]:
    """A class that only a test builds: the class leg's enforcing shape."""
    return {
        f"pixelart_creator/{module}.py": f"""
            class {name}:
                \"\"\"A brush.\"\"\"
            """,
        f"testing/suites/test_{module}.py": f"""
            from pixelart_creator.{module} import {name}


            def test_builds():
                {name}()
            """,
    }


def signal_connected_only_in(where: str) -> dict[str, str]:
    """A signal declared in production and connected only under ``where``."""
    return {
        "pixelart_creator/panel.py": """
            from PySide6.QtCore import QObject, Signal


            class Panel(QObject):
                changed = Signal(int)
            """,
        "pixelart_creator/app.py": """
            from pixelart_creator.panel import Panel

            panel = Panel()
            """,
        where: """
            def wire(panel):
                panel.changed.connect(print)
            """,
    }


SIGNAL_VALUE = "pixelart_creator.panel.Panel.changed"
CLASS_VALUE = "pixelart_creator.widgets.Brush"
CLASS_FILE = "pixelart_creator/widgets.py"


# --------------------------------------------------------------------------- #
# Class leg.
# --------------------------------------------------------------------------- #
def test_class_built_only_by_tests_is_a_new_enforcing_finding_that_fails(repo):
    repo.add(class_built_only_by_tests())

    result = scan(repo)

    assert result.code == 1
    finding = result.find(CLASS_VALUE)
    assert finding is not None
    assert finding["kind"] == KIND_CLASS
    assert finding["leg"] == "class"
    assert finding["enforcing"] is True
    assert finding["baselined"] is False
    assert finding["file"] == CLASS_FILE
    assert CLASS_VALUE in result.new_values()
    assert "NEW" in result.stderr and CLASS_VALUE in result.stderr


def test_class_subclassed_only_by_tests_is_a_class_finding(repo):
    repo.add(
        {
            "pixelart_creator/widgets.py": "class Brush:\n    pass\n",
            "testing/suites/test_widgets.py": """
                from pixelart_creator.widgets import Brush


                class Fake(Brush):
                    pass
                """,
        }
    )

    result = scan(repo)

    assert result.code == 1
    assert result.kinds_of(CLASS_VALUE) == {KIND_CLASS}


def test_class_finding_counts_production_references_that_are_not_construction(repo):
    repo.add(class_built_only_by_tests())
    repo.write(
        "pixelart_creator/use.py",
        """
        from pixelart_creator.widgets import Brush


        def tint(brush: Brush) -> Brush:
            return brush
        """,
    )

    result = scan(repo)

    finding = result.find(CLASS_VALUE)
    assert finding is not None and finding["kind"] == KIND_CLASS
    assert finding["production_references"] == 2


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush

                    brush = Brush()
                    """},
            id="direct-call",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush as B

                    brush = B()
                    """},
            id="aliased-import",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    import pixelart_creator.widgets as w

                    brush = w.Brush()
                    """},
            id="module-attribute-call",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    import pixelart_creator.widgets

                    brush = pixelart_creator.widgets.Brush()
                    """},
            id="dotted-path-call",
        ),
        pytest.param(
            {
                "pixelart_creator/__init__.py": "from .widgets import Brush\n",
                "pixelart_creator/use.py": """
                    from pixelart_creator import Brush

                    brush = Brush()
                    """,
            },
            id="package-re-export-relative-import",
        ),
        pytest.param(
            {
                "pixelart_creator/sub/__init__.py": "",
                "pixelart_creator/sub/use.py": """
                    from ..widgets import Brush

                    brush = Brush()
                    """,
            },
            id="parent-relative-import",
        ),
        pytest.param(
            {
                "pixelart_creator/sub/__init__.py": "",
                "pixelart_creator/sub/use.py": """
                    from .. import widgets

                    brush = widgets.Brush()
                    """,
            },
            id="relative-import-of-the-module",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush

                    Alias = Brush
                    brush = Alias()
                    """},
            id="module-level-alias",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush


                    class Pen(Brush):
                        pass
                    """},
            id="production-subclass",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from typing import Generic, TypeVar

                    from pixelart_creator.widgets import Brush

                    T = TypeVar("T")


                    class Pen(Brush, Generic[T]):
                        pass
                    """},
            id="production-subclass-with-a-generic-base",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush


                    def fail():
                        raise Brush
                    """},
            id="raise-without-a-call",
        ),
        pytest.param(
            {"deploy/run.py": """
                    from pixelart_creator.widgets import Brush

                    brush = Brush()
                    """},
            id="deploy-entry-code",
        ),
        pytest.param(
            {"pyproject.toml": """
                    [project.scripts]
                    paint = "pixelart_creator.widgets:Brush"
                    """},
            id="project-script-entry-point",
        ),
        pytest.param(
            {"pyproject.toml": """
                    [project.gui-scripts]
                    paint = "pixelart_creator.widgets:Brush"
                    """},
            id="gui-script-entry-point",
        ),
        pytest.param(
            {"pyproject.toml": """
                    [project.entry-points."pixelart.plugins"]
                    paint = "pixelart_creator.widgets:Brush [extra]"
                    """},
            id="plugin-entry-point-with-extras",
        ),
    ],
)
def test_class_built_or_subclassed_in_production_is_reached(repo, extra):
    repo.add(class_built_only_by_tests())
    repo.add(extra)

    result = scan(repo)

    assert_reached_and_silent(result, CLASS_VALUE, "class")
    assert result.code == 0


def test_class_factory_called_from_production_counts_as_construction(repo):
    repo.add(
        {
            "pixelart_creator/widgets.py": """
                class Brush:
                    @classmethod
                    def default(cls):
                        return cls()

                    @staticmethod
                    def named():
                        return Brush()
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.widgets import Brush

                brush = Brush.default()
                other = Brush.named()
                """,
            "testing/suites/test_widgets.py": """
                from pixelart_creator.widgets import Brush


                def test_builds():
                    Brush()
                """,
        }
    )

    assert_reached_and_silent(scan(repo), CLASS_VALUE, "class")


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush

                    __all__ = ["Brush"]
                    """},
            id="import-and-dunder-all",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush


                    def tint(brush: Brush) -> Brush:
                        return brush
                    """},
            id="annotation",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush


                    def is_brush(item):
                        return isinstance(item, Brush)
                    """},
            id="isinstance-check",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.widgets import Brush

                    REGISTRY = [Brush]
                    """},
            id="class-passed-as-a-value",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    import functools

                    from pixelart_creator.widgets import Brush

                    make = functools.partial(Brush)
                    """},
            id="partial-of-the-class",
        ),
        pytest.param(
            {"pixelart_creator/use.py": '''
                    """Mentions pixelart_creator.widgets.Brush in prose."""

                    NAME = "pixelart_creator.widgets.Brush"
                    '''},
            id="docstring-and-string",
        ),
        pytest.param(
            {"scripts/use.py": """
                    from pixelart_creator.widgets import Brush

                    brush = Brush()
                    """},
            id="construction-in-scripts-outside-every-root",
        ),
        pytest.param(
            {"web_viewer/dev_server.py": """
                    from pixelart_creator.widgets import Brush

                    brush = Brush()
                    """},
            id="construction-in-web-viewer-outside-its-tests",
        ),
    ],
)
def test_forms_that_are_not_construction_leave_the_class_finding_in_place(repo, extra):
    repo.add(class_built_only_by_tests())
    repo.add(extra)

    result = scan(repo)

    assert result.code == 1
    assert result.kinds_of(CLASS_VALUE) == {KIND_CLASS}


def test_class_built_only_inside_its_own_body_is_not_reached(repo):
    repo.add(
        {
            "pixelart_creator/widgets.py": """
                class Brush:
                    def clone(self):
                        return Brush()
                """,
            "testing/suites/test_widgets.py": """
                from pixelart_creator.widgets import Brush


                def test_builds():
                    Brush().clone()
                """,
        }
    )

    assert scan(repo).kinds_of(CLASS_VALUE) == {KIND_CLASS}


def test_enum_referenced_in_production_counts_as_constructed(repo):
    repo.add(
        {
            "pixelart_creator/modes.py": """
                from enum import Enum


                class Mode(Enum):
                    DRAW = 1
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.modes import Mode

                DEFAULT = Mode.DRAW
                """,
            "testing/suites/test_modes.py": """
                from pixelart_creator.modes import Mode


                def test_member():
                    assert Mode.DRAW
                """,
        }
    )

    assert_reached_and_silent(scan(repo), "pixelart_creator.modes.Mode", "class")


def test_enum_referenced_only_by_tests_is_a_class_finding(repo):
    repo.add(
        {
            "pixelart_creator/modes.py": """
                from enum import IntEnum


                class Mode(IntEnum):
                    DRAW = 1
                """,
            "testing/suites/test_modes.py": """
                from pixelart_creator.modes import Mode


                def test_member():
                    assert Mode.DRAW
                """,
        }
    )

    assert scan(repo).kinds_of("pixelart_creator.modes.Mode") == {KIND_CLASS}


def test_enum_subclass_inherits_the_enum_rule(repo):
    repo.add(
        {
            "pixelart_creator/modes.py": """
                from enum import Enum


                class Base(Enum):
                    pass


                class Mode(Base):
                    DRAW = 1
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.modes import Mode

                DEFAULT = Mode.DRAW
                """,
        }
    )

    assert_reached_and_silent(scan(repo), "pixelart_creator.modes.Mode", "class")


def test_protocol_typeddict_and_function_local_classes_are_not_defined(repo):
    repo.add(
        {
            "pixelart_creator/shapes.py": """
                from typing import Protocol, TypedDict


                class Drawable(Protocol):
                    pass


                class Options(TypedDict):
                    size: int


                def helper():
                    class Local:
                        pass

                    return Local
                """,
            "testing/suites/test_shapes.py": """
                from pixelart_creator.shapes import Drawable, Options


                def test_names():
                    Drawable, Options
                """,
        }
    )

    result = scan(repo)

    for name in ("Drawable", "Options", "helper.Local", "Local"):
        assert result.find("pixelart_creator.shapes.%s" % name) is None
    assert result.report["scanned"]["definitions"]["class"] == 2


def test_class_referenced_nowhere_is_advisory_and_never_fails(repo):
    repo.write("pixelart_creator/widgets.py", "class Brush:\n    pass\n")

    result = scan(repo)

    assert result.code == 0
    finding = result.find(CLASS_VALUE)
    assert finding is not None
    assert finding["kind"] == KIND_UNREFERENCED
    assert finding["enforcing"] is False
    assert result.report["new_findings"] == []
    assert result.report["advisory_findings"] == {KIND_UNREFERENCED: 1}


def test_class_in_the_second_scanned_package_is_found_too(repo):
    repo.add(
        {
            "sync_backend/relay.py": "class Relay:\n    pass\n",
            "testing/suites/test_relay.py": """
                from sync_backend.relay import Relay


                def test_builds():
                    Relay()
                """,
        }
    )

    result = scan(repo)

    assert result.code == 1
    assert result.kinds_of("sync_backend.relay.Relay") == {KIND_CLASS}


def test_class_built_only_under_testing_helpers_and_not_suites_is_still_test_code(
    repo,
):
    repo.add(
        {
            "pixelart_creator/widgets.py": "class Brush:\n    pass\n",
            "testing/helpers/make.py": """
                from pixelart_creator.widgets import Brush


                def make():
                    return Brush()
                """,
        }
    )

    assert scan(repo).kinds_of(CLASS_VALUE) == {KIND_CLASS}


# --------------------------------------------------------------------------- #
# Signal leg.
# --------------------------------------------------------------------------- #
def test_signal_connected_only_in_tests_is_a_new_enforcing_finding_that_fails(repo):
    repo.add(signal_connected_only_in("testing/suites/test_panel.py"))

    result = scan(repo)

    assert result.code == 1
    finding = result.find(SIGNAL_VALUE)
    assert finding is not None
    assert finding["kind"] == KIND_SIGNAL
    assert finding["leg"] == "signal"
    assert finding["enforcing"] is True
    assert finding["file"] == "pixelart_creator/panel.py"
    assert SIGNAL_VALUE in result.new_values()
    assert result.new_values() == {SIGNAL_VALUE}


def test_signal_connected_in_production_is_not_a_finding(repo):
    repo.add(signal_connected_only_in("pixelart_creator/wiring.py"))

    result = scan(repo)

    assert_reached_and_silent(result, SIGNAL_VALUE, "signal")
    assert result.code == 0


def test_signal_connected_in_the_entry_code_is_reached(repo):
    repo.add(signal_connected_only_in("deploy/run.py"))

    assert_reached_and_silent(scan(repo), SIGNAL_VALUE, "signal")


def test_signal_connected_through_an_overload_selection_is_reached(repo):
    repo.add(signal_connected_only_in("testing/suites/test_panel.py"))
    repo.write(
        "pixelart_creator/wiring.py",
        """
        def wire(panel):
            panel.changed[int].connect(print)
        """,
    )

    assert_reached_and_silent(scan(repo), SIGNAL_VALUE, "signal")


def test_emitting_or_looking_up_a_signal_by_name_is_not_a_connection(repo):
    repo.add(signal_connected_only_in("testing/suites/test_panel.py"))
    repo.write(
        "pixelart_creator/wiring.py",
        """
        def poke(panel):
            panel.changed.emit(1)
            getattr(panel, "changed").connect(print)
        """,
    )

    assert scan(repo).kinds_of(SIGNAL_VALUE) == {KIND_SIGNAL}


def test_signal_declared_with_an_annotation_and_a_module_prefix_is_defined(repo):
    repo.add(
        {
            "pixelart_creator/panel.py": """
                from PySide6 import QtCore


                class Panel(QtCore.QObject):
                    moved: QtCore.Signal = QtCore.Signal(int)
                    plain = 3
                """,
            "pixelart_creator/app.py": """
                from pixelart_creator.panel import Panel

                panel = Panel()
                """,
        }
    )

    result = scan(repo)

    assert result.kinds_of("pixelart_creator.panel.Panel.moved") == {KIND_SIGNAL}
    assert result.find("pixelart_creator.panel.Panel.plain") is None
    assert result.report["scanned"]["definitions"]["signal"] == 1


def test_signal_declared_outside_a_class_is_not_a_signal_definition(repo):
    repo.write(
        "pixelart_creator/panel.py",
        """
        from PySide6.QtCore import Signal

        changed = Signal(int)
        """,
    )

    assert scan(repo).report["scanned"]["definitions"]["signal"] == 0


# --------------------------------------------------------------------------- #
# Callable leg.
# --------------------------------------------------------------------------- #
def test_callable_nobody_references_advises_and_never_fails(repo):
    repo.add(
        {
            "pixelart_creator/tools.py": """
                def helper():
                    return 1
                """,
            "testing/suites/test_tools.py": """
                from pixelart_creator.tools import helper


                def test_helper():
                    assert helper() == 1
                """,
        }
    )

    result = scan(repo)

    assert result.code == 0
    finding = result.find("pixelart_creator.tools.helper")
    assert finding is not None
    assert finding["kind"] == KIND_CALLABLE
    assert finding["leg"] == "callable"
    assert finding["enforcing"] is False
    assert finding["referenced_in_tests"] is True
    assert result.report["new_findings"] == []
    assert result.report["advisory_findings"] == {KIND_CALLABLE: 1}


def test_method_nobody_calls_advises_and_never_fails(repo):
    repo.add(
        {
            "pixelart_creator/widgets.py": """
                class Brush:
                    def paint(self):
                        return 1
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.widgets import Brush

                brush = Brush()
                """,
        }
    )

    result = scan(repo)

    assert result.code == 0
    assert result.kinds_of("pixelart_creator.widgets.Brush.paint") == {KIND_CALLABLE}


def test_callable_findings_alone_never_fail_even_in_large_numbers(repo):
    repo.write(
        "pixelart_creator/tools.py",
        "\n\n".join("def helper_%d():\n    return %d" % (i, i) for i in range(12)),
    )

    result = scan(repo)

    assert result.code == 0
    assert result.report["advisory_findings"] == {KIND_CALLABLE: 12}


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.tools import helper

                    helper()
                    """},
            id="resolved-call-of-a-function",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    import pixelart_creator.tools as tools

                    tools.helper()
                    """},
            id="module-attribute-call",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    from pixelart_creator.tools import helper

                    callbacks = [helper]
                    """},
            id="function-passed-as-a-value",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    def dispatch(target):
                        return getattr(target, "helper")()
                    """},
            id="getattr-with-a-literal-name",
        ),
        pytest.param(
            {"pixelart_creator/use.py": """
                    def dispatch(target, meta):
                        meta.invokeMethod(target, "helper")
                    """},
            id="invoke-method-with-a-literal-name",
        ),
        pytest.param(
            {"pyproject.toml": """
                    [project.scripts]
                    run = "pixelart_creator.tools:helper"
                    """},
            id="entry-point",
        ),
    ],
)
def test_callable_referenced_in_production_is_not_a_finding(repo, extra):
    repo.write("pixelart_creator/tools.py", "def helper():\n    return 1\n")
    repo.add(extra)

    assert_reached_and_silent(scan(repo), "pixelart_creator.tools.helper", "callable")


def test_function_imported_in_production_but_never_used_is_still_advisory(repo):
    repo.write("pixelart_creator/tools.py", "def helper():\n    return 1\n")
    repo.write(
        "pixelart_creator/use.py",
        """
        from pixelart_creator.tools import helper

        __all__ = ["helper"]
        """,
    )

    assert scan(repo).kinds_of("pixelart_creator.tools.helper") == {KIND_CALLABLE}


def test_method_called_on_any_receiver_in_production_is_reached_by_its_name(repo):
    repo.add(
        {
            "pixelart_creator/widgets.py": """
                class Brush:
                    def paint(self):
                        return 1
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.widgets import Brush

                brush = Brush()


                def go(thing):
                    return thing.paint()
                """,
        }
    )

    assert_reached_and_silent(
        scan(repo), "pixelart_creator.widgets.Brush.paint", "callable"
    )


def test_super_call_reaches_the_parent_method(repo):
    repo.add(
        {
            "pixelart_creator/widgets.py": """
                class Base:
                    def reset(self):
                        return 0


                class Child(Base):
                    def reset(self):
                        return super().reset()
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.widgets import Child

                child = Child()
                child.reset()
                """,
        }
    )

    assert_reached_and_silent(
        scan(repo), "pixelart_creator.widgets.Base.reset", "callable"
    )


def test_camel_case_override_of_a_framework_base_is_assumed_reached_and_counted(repo):
    repo.add(
        {
            "pixelart_creator/view.py": """
                from PySide6.QtWidgets import QWidget


                class View(QWidget):
                    def paintEvent(self, event):
                        return None

                    def refresh(self):
                        return None

                    def run(self):
                        return None
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.view import View

                view = View()
                """,
        }
    )

    result = scan(repo)

    assert result.find("pixelart_creator.view.View.paintEvent") is None
    assert result.kinds_of("pixelart_creator.view.View.refresh") == {KIND_CALLABLE}
    assert result.kinds_of("pixelart_creator.view.View.run") == {KIND_CALLABLE}
    assert result.report["scanned"]["framework_overrides_assumed"] == 1


def test_framework_override_assumption_follows_the_inheritance_chain(repo):
    repo.add(
        {
            "pixelart_creator/view.py": """
                from PySide6.QtWidgets import QWidget


                class Base(QWidget):
                    pass


                class View(Base):
                    def sizeHint(self):
                        return None
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.view import View

                view = View()
                """,
        }
    )

    result = scan(repo)

    assert result.find("pixelart_creator.view.View.sizeHint") is None
    assert result.report["scanned"]["framework_overrides_assumed"] == 1


def test_camel_case_method_of_a_class_with_only_scanned_bases_is_reported(repo):
    repo.add(
        {
            "pixelart_creator/widgets.py": """
                class Brush:
                    def drawStroke(self):
                        return 1
                """,
            "pixelart_creator/use.py": """
                from pixelart_creator.widgets import Brush

                brush = Brush()
                """,
        }
    )

    result = scan(repo)

    assert result.kinds_of("pixelart_creator.widgets.Brush.drawStroke") == {
        KIND_CALLABLE
    }
    assert result.report["scanned"]["framework_overrides_assumed"] == 0


def test_private_dunder_and_nested_callables_are_not_defined(repo):
    repo.write(
        "pixelart_creator/tools.py",
        """
        def _private():
            return 1


        def outer():
            def inner():
                return 2

            return inner


        class Holder:
            def __init__(self):
                self.value = 1

            def _hidden(self):
                return 2
        """,
    )

    result = scan(repo)

    assert {f["value"] for f in result.findings() if f["leg"] == "callable"} == {
        "pixelart_creator.tools.outer"
    }
    assert result.report["scanned"]["definitions"]["callable"] == 1


def test_async_definitions_are_defined_like_synchronous_ones(repo):
    repo.write(
        "pixelart_creator/tools.py",
        """
        async def fetch():
            return 1
        """,
    )

    assert scan(repo).kinds_of("pixelart_creator.tools.fetch") == {KIND_CALLABLE}


# --------------------------------------------------------------------------- #
# Baseline.
# --------------------------------------------------------------------------- #
def test_baselined_finding_stays_matched_when_it_moves_to_another_line(repo):
    repo.write(
        "pixelart_creator/widgets.py",
        "\n".join(["# padding"] * 40) + "\n\nclass Brush:\n    pass\n",
    )
    repo.add(
        {
            "testing/suites/test_widgets.py": class_built_only_by_tests()[
                "testing/suites/test_widgets.py"
            ]
        }
    )
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, line=1)])

    result = scan(repo)

    assert result.find(CLASS_VALUE)["line"] > 1
    assert result.find(CLASS_VALUE)["baselined"] is True
    assert result.report["new_findings"] == []
    assert result.report["stale_baseline_entries"] == []
    assert result.code == 0


def test_baseline_entry_without_a_line_still_matches(repo):
    repo.add(class_built_only_by_tests())
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, line=None)])

    result = scan(repo)

    assert result.code == 0
    assert result.find(CLASS_VALUE)["baselined"] is True


def test_same_class_name_in_another_module_is_a_new_finding(repo):
    repo.add(class_built_only_by_tests())
    repo.add(class_built_only_by_tests(module="stencils"))
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)])

    result = scan(repo)

    assert result.code == 1
    assert result.new_values() == {"pixelart_creator.stencils.Brush"}
    assert result.find(CLASS_VALUE)["baselined"] is True


def test_stale_baseline_entry_gives_exit_one(repo):
    repo.add(class_built_only_by_tests())
    repo.set_baseline(
        [
            entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE),
            entry(
                KIND_CLASS, "pixelart_creator.gone.Ghost", "pixelart_creator/gone.py"
            ),
        ]
    )

    result = scan(repo)

    assert result.code == 1
    assert result.report["new_findings"] == []
    stale = result.report["stale_baseline_entries"]
    assert [e["value"] for e in stale] == ["pixelart_creator.gone.Ghost"]
    assert "STALE" in result.stderr


def test_baseline_entry_of_an_object_that_became_reached_is_stale(repo):
    repo.add(class_built_only_by_tests())
    repo.write(
        "pixelart_creator/use.py",
        "from pixelart_creator.widgets import Brush\n\nbrush = Brush()\n",
    )
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)])

    result = scan(repo)

    assert result.code == 1
    assert [e["value"] for e in result.report["stale_baseline_entries"]] == [
        CLASS_VALUE
    ]


def test_renamed_baselined_object_is_reported_as_a_likely_rename(repo):
    repo.add(class_built_only_by_tests(name="Pencil"))
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)])

    result = scan(repo)

    assert result.code == 1
    assert result.report["likely_renames"] == [
        {
            "kind": KIND_CLASS,
            "file": CLASS_FILE,
            "stale_value": CLASS_VALUE,
            "new_value": "pixelart_creator.widgets.Pencil",
        }
    ]
    assert "RENAME?" in result.stderr


def test_missing_baseline_makes_every_enforcing_finding_new(repo):
    for module in ("alpha", "beta", "gamma"):
        repo.add(class_built_only_by_tests(name="Thing", module=module))
    assert not (repo.root / BASELINE_NAME).exists()

    result = scan(repo)

    assert result.code == 1
    assert result.new_values() == {
        "pixelart_creator.%s.Thing" % m for m in ("alpha", "beta", "gamma")
    }
    assert len(result.report["new_findings"]) == 3
    assert result.report["baseline_entries"] == 0
    assert "not found (0 entries)" in result.stderr


def test_missing_baseline_over_a_clean_tree_is_clean(repo):
    repo.write("pixelart_creator/use.py", "VALUE = 1\n")

    result = scan(repo)

    assert result.code == 0
    assert "clean" in result.stderr


def test_baseline_covering_every_finding_exits_zero_and_marks_them_baselined(repo):
    repo.add(class_built_only_by_tests())
    repo.add(signal_connected_only_in("testing/suites/test_panel.py"))
    repo.set_baseline(
        [
            entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog="M-901"),
            entry(
                KIND_SIGNAL, SIGNAL_VALUE, "pixelart_creator/panel.py", backlog="M-902"
            ),
        ]
    )

    result = scan(repo)

    assert result.code == 0
    assert all(f["baselined"] for f in result.findings() if f["enforcing"])
    assert result.report["baseline_entries"] == 2


def test_baseline_never_hides_a_callable_finding_or_counts_it_as_baselined(repo):
    repo.write("pixelart_creator/tools.py", "def helper():\n    return 1\n")

    finding = scan(repo).find("pixelart_creator.tools.helper")

    assert finding["baselined"] is False


@pytest.mark.parametrize(
    "backlog",
    [
        pytest.param("", id="empty"),
        pytest.param("M-12", id="two-digits"),
        pytest.param("M-1234", id="four-digits"),
        pytest.param("m-123", id="lower-case"),
        pytest.param("M123", id="no-dash"),
        pytest.param(" M-123", id="leading-space"),
        pytest.param("X-123", id="wrong-prefix"),
        pytest.param(123, id="integer"),
        pytest.param(None, id="null"),
    ],
)
def test_baseline_entry_with_a_malformed_backlog_id_gives_exit_two(repo, backlog):
    repo.add(class_built_only_by_tests())
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog=backlog)])

    result = scan(repo)

    assert result.code == 2
    assert "backlog" in result.report["error"]
    assert result.report.get("findings") is None


def test_baseline_entry_with_no_backlog_field_gives_exit_two(repo):
    repo.add(class_built_only_by_tests())
    bare = entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)
    del bare["backlog"]
    repo.set_baseline([bare])

    result = scan(repo)

    assert result.code == 2
    assert "backlog" in result.report["error"]


def _mutated(**changes: Any) -> list[dict[str, Any]]:
    base = entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)
    base.update(changes)
    return [base]


@pytest.mark.parametrize(
    "baseline",
    [
        pytest.param({"not": "an array"}, id="object-instead-of-array"),
        pytest.param(["not an object"], id="entry-is-a-string"),
        pytest.param(_mutated(extra="field"), id="unknown-field"),
        pytest.param(_mutated(kind=KIND_CALLABLE, leg="callable"), id="advisory-kind"),
        pytest.param(
            _mutated(kind=KIND_UNREFERENCED, leg="class"), id="advisory-class"
        ),
        pytest.param(_mutated(kind="invented-kind"), id="unknown-kind"),
        pytest.param(_mutated(leg="signal"), id="leg-does-not-match-the-kind"),
        pytest.param(_mutated(file=""), id="empty-file"),
        pytest.param(_mutated(value=7), id="non-string-value"),
        pytest.param(_mutated(line="3"), id="string-line"),
        pytest.param(_mutated(line=True), id="boolean-line"),
        pytest.param(
            _mutated() + _mutated(line=9), id="duplicate-key-differing-only-by-line"
        ),
    ],
)
def test_malformed_baseline_gives_exit_two(repo, baseline):
    repo.add(class_built_only_by_tests())
    repo.set_baseline(baseline)

    result = scan(repo)

    assert result.code == 2
    assert "error" in result.report


def test_baseline_that_is_not_valid_json_gives_exit_two(repo):
    repo.add(class_built_only_by_tests())
    (repo.root / BASELINE_NAME).write_bytes(b"[{not json")

    result = scan(repo)

    assert result.code == 2
    assert "baseline unreadable" in result.report["error"]


def test_baseline_entry_missing_a_required_field_gives_exit_two(repo):
    repo.add(class_built_only_by_tests())
    short = entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)
    del short["leg"]
    repo.set_baseline([short])

    result = scan(repo)

    assert result.code == 2
    assert "leg" in result.report["error"]


def test_baseline_path_can_be_given_absolute_and_relative(repo, tmp_path):
    repo.add(class_built_only_by_tests())
    outside = tmp_path / "elsewhere.json"
    outside.write_bytes(
        json.dumps([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)]).encode("utf-8")
    )
    repo.put_json("custom/base.json", [entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)])

    for flag in (str(outside), "custom/base.json"):
        result = scan(repo, "--baseline", flag)
        assert result.code == 0
        assert result.find(CLASS_VALUE)["baselined"] is True


# --------------------------------------------------------------------------- #
# --write-baseline.
# --------------------------------------------------------------------------- #
def test_write_baseline_keeps_the_backlog_id_of_every_entry_that_still_matches(repo):
    repo.add(class_built_only_by_tests())
    repo.add(signal_connected_only_in("testing/suites/test_panel.py"))
    repo.set_baseline(
        [
            entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog="M-901", line=99),
            entry(
                KIND_SIGNAL,
                SIGNAL_VALUE,
                "pixelart_creator/panel.py",
                backlog="M-902",
                line=99,
            ),
        ]
    )

    result = scan(repo, "--write-baseline")

    assert result.code == 0
    assert result.stdout == ""
    written = {e["value"]: e for e in repo.read_baseline()}
    assert written[CLASS_VALUE]["backlog"] == "M-901"
    assert written[SIGNAL_VALUE]["backlog"] == "M-902"
    assert written[CLASS_VALUE]["line"] == 1
    assert "need a backlog id" not in result.stderr
    assert scan(repo).code == 0


def test_write_baseline_gives_a_new_entry_an_empty_id_and_lists_it(repo):
    repo.add(class_built_only_by_tests())

    result = scan(repo, "--write-baseline")

    assert result.code == 0
    assert repo.read_baseline() == [
        {
            "backlog": "",
            "file": CLASS_FILE,
            "kind": KIND_CLASS,
            "leg": "class",
            "line": 1,
            "value": CLASS_VALUE,
        }
    ]
    assert "NO-ID" in result.stderr and CLASS_VALUE in result.stderr
    assert "need a backlog id" in result.stderr


def test_written_baseline_is_refused_until_every_id_is_filled(repo):
    repo.add(class_built_only_by_tests())
    scan(repo, "--write-baseline")

    refused = scan(repo)
    assert refused.code == 2
    assert "backlog" in refused.report["error"]

    filled = repo.read_baseline()
    filled[0]["backlog"] = "M-901"
    repo.set_baseline(filled)
    assert scan(repo).code == 0


def test_write_baseline_drops_entries_nothing_matches_and_reports_how_many(repo):
    repo.add(class_built_only_by_tests())
    repo.set_baseline(
        [
            entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog="M-901"),
            entry(
                KIND_CLASS, "pixelart_creator.gone.Ghost", "pixelart_creator/gone.py"
            ),
        ]
    )

    result = scan(repo, "--write-baseline")

    assert [e["value"] for e in repo.read_baseline()] == [CLASS_VALUE]
    assert "1 previous entry dropped" in result.stderr


def test_write_baseline_never_writes_an_advisory_finding(repo):
    repo.add(class_built_only_by_tests())
    repo.write("pixelart_creator/tools.py", "def helper():\n    return 1\n")
    repo.write("pixelart_creator/orphan.py", "class Orphan:\n    pass\n")

    scan(repo, "--write-baseline")

    assert {e["kind"] for e in repo.read_baseline()} == {KIND_CLASS}


def test_write_baseline_over_a_clean_tree_writes_an_empty_array(repo):
    repo.write("pixelart_creator/use.py", "VALUE = 1\n")

    result = scan(repo, "--write-baseline")

    assert result.code == 0
    assert repo.read_baseline() == []
    assert "wrote 0 entries" in result.stderr


def test_write_baseline_is_sorted_lf_only_and_ends_in_a_newline(repo):
    repo.add(class_built_only_by_tests(name="Zed", module="zed"))
    repo.add(class_built_only_by_tests(name="Alpha", module="alpha"))
    repo.add(signal_connected_only_in("testing/suites/test_panel.py"))

    scan(repo, "--write-baseline")

    raw = (repo.root / BASELINE_NAME).read_bytes()
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n")
    assert raw.count(b"\r") == 0
    kinds_and_values = [(e["kind"], e["value"]) for e in json.loads(raw)]
    assert kinds_and_values == sorted(kinds_and_values)
    assert (
        raw
        == json.dumps(json.loads(raw), indent=2, sort_keys=True).encode("utf-8") + b"\n"
    )


def test_write_baseline_leaves_out_what_the_allowlist_suppresses(repo):
    repo.add(class_built_only_by_tests())
    repo.set_allowlist(
        [{"type": "class", "value": CLASS_VALUE, "reason": "built by a registry"}]
    )

    scan(repo, "--write-baseline")

    assert repo.read_baseline() == []


def test_write_baseline_refuses_to_overwrite_an_unreadable_baseline(repo):
    repo.add(class_built_only_by_tests())
    path = repo.root / BASELINE_NAME
    path.write_bytes(b"[{broken")

    result = scan(repo, "--write-baseline")

    assert result.code == 2
    assert result.stdout == ""
    assert "baseline unreadable" in result.stderr
    assert path.read_bytes() == b"[{broken"


def test_write_baseline_keeps_an_existing_entry_without_an_id_as_empty(repo):
    repo.add(class_built_only_by_tests())
    legacy = entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)
    del legacy["backlog"]
    repo.set_baseline([legacy, "stray text"])

    scan(repo, "--write-baseline")

    assert repo.read_baseline()[0]["backlog"] == ""


def test_write_baseline_carries_a_non_string_id_as_empty(repo):
    repo.add(class_built_only_by_tests())
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog=7)])

    scan(repo, "--write-baseline")

    assert repo.read_baseline()[0]["backlog"] == ""


# --------------------------------------------------------------------------- #
# Ids that only look well formed, paths that are not files, and a baseline
# write that fails. Each of these once gave a traceback, a wrong exit code, a
# silent pass or a lost file; every case below pins the corrected behaviour.
# --------------------------------------------------------------------------- #
LOOKALIKE_IDS = [
    pytest.param("M-123\n", id="trailing-newline"),
    pytest.param("M-١٢٣", id="arabic-indic-digits"),
    pytest.param("M-１２３", id="fullwidth-digits"),
]
TEMP_NAME = ".b.json.write-baseline.tmp"


@pytest.mark.parametrize("backlog", LOOKALIKE_IDS)
def test_a_backlog_id_that_only_looks_well_formed_gives_exit_two(repo, backlog):
    repo.add(class_built_only_by_tests())
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog=backlog)])

    result = scan(repo)

    assert result.code == 2
    assert "backlog" in result.report["error"]
    assert result.report.get("findings") is None


@pytest.mark.parametrize("backlog", LOOKALIKE_IDS)
def test_write_baseline_lists_a_carried_id_that_only_looks_well_formed(repo, backlog):
    repo.add(class_built_only_by_tests())
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog=backlog)])

    written = scan(repo, "--write-baseline")

    assert written.code == 0
    assert "NO-ID" in written.stderr and CLASS_VALUE in written.stderr
    assert repo.read_baseline()[0]["backlog"] == backlog
    assert scan(repo).code == 2


def test_the_well_formed_id_next_to_the_lookalikes_is_still_accepted(repo):
    repo.add(class_built_only_by_tests())
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog="M-123")])

    result = scan(repo)

    assert result.code == 0
    assert result.find(CLASS_VALUE)["baselined"] is True


@pytest.mark.parametrize("flag", ["--baseline", "--allowlist"])
def test_a_folder_at_the_baseline_or_allowlist_path_gives_exit_two(repo, flag):
    repo.add(class_built_only_by_tests())
    (repo.root / "a-folder").mkdir()
    other = ["--baseline", "absent.json"] if flag == "--allowlist" else []

    result = scan(repo, flag, "a-folder", *other)

    assert result.code == 2
    assert "not a regular file" in result.report["error"]
    assert "a-folder" in result.report["error"]


def test_a_missing_baseline_and_allowlist_still_mean_every_finding_is_new(repo):
    repo.add(class_built_only_by_tests())

    result = scan(repo, "--baseline", "absent.json", "--allowlist", "absent2.json")

    assert result.code == 1
    assert result.new_values() == {CLASS_VALUE}
    assert result.report["allowlist_entries"] == 0


def test_write_baseline_into_a_missing_folder_gives_exit_two_and_creates_nothing(repo):
    repo.add(class_built_only_by_tests())

    result = scan(repo, "--write-baseline", "--baseline", "nodir/b.json")

    assert result.code == 2
    assert result.stdout == ""
    assert "not written" in result.stderr and "nodir" in result.stderr
    assert not (repo.root / "nodir").exists()


def test_a_failed_baseline_write_is_exit_two_on_the_command_line_not_a_traceback(repo):
    repo.add(class_built_only_by_tests())

    result = run_script(
        SCRIPT,
        ["--root", str(repo.root), "--write-baseline", "--baseline", "nodir/b.json"],
    )

    assert result.returncode == 2
    assert "Traceback" not in result.stderr
    assert "nodir" in result.stderr


def test_write_baseline_onto_a_folder_gives_exit_two_and_leaves_it_alone(repo):
    repo.add(class_built_only_by_tests())
    target = repo.root / "a-folder"
    target.mkdir()
    (target / "keep.txt").write_bytes(b"keep")

    result = scan(repo, "--write-baseline", "--baseline", "a-folder")

    assert result.code == 2
    assert "not a regular file" in result.stderr
    assert sorted(child.name for child in target.iterdir()) == ["keep.txt"]


def test_a_pyproject_that_is_not_utf8_gives_exit_two(repo):
    (repo.root / "pyproject.toml").write_bytes(b'[project]\nname = "\xff"\n')

    result = scan(repo)

    assert result.code == 2
    assert "pyproject.toml" in result.report["error"]


def test_a_folder_named_pyproject_gives_exit_two_and_not_zero_entry_points(repo):
    (repo.root / "pyproject.toml").mkdir()

    result = scan(repo)

    assert result.code == 2
    assert "not a regular file" in result.report["error"]


def test_a_folder_the_scan_cannot_list_gives_exit_two_and_names_it(repo, monkeypatch):
    repo.write("pixelart_creator/hidden/h.py", "class Hidden:\n    pass\n")
    real_scandir = os.scandir

    def refuse_hidden(path="."):
        if os.path.basename(os.fspath(path)) == "hidden":
            raise PermissionError(13, "Access is denied", os.fspath(path))
        return real_scandir(path)

    monkeypatch.setattr(os, "scandir", refuse_hidden)

    result = scan(repo)

    assert result.code == 2
    assert "hidden" in result.report["error"]
    assert result.report.get("findings") is None


# --- a baseline write that fails leaves the previous file whole ------------- #
class _HalfWritten:
    """A file object that writes half of what it is given, then fails."""

    def __init__(self, inner: Any, error: BaseException) -> None:
        self._inner = inner
        self._error = error

    def __enter__(self) -> "_HalfWritten":
        self._inner.__enter__()
        return self

    def __exit__(self, *exc_info: Any) -> Any:
        return self._inner.__exit__(*exc_info)

    def write(self, data: bytes) -> int:
        self._inner.write(data[: len(data) // 2])
        self._inner.flush()
        raise self._error

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


def _baseline_holding_two_ids(repo: Repo) -> Path:
    """Put a baseline with a live id and a stale one in a sub-folder."""
    repo.add(class_built_only_by_tests())
    path = repo.root / "bdir" / "b.json"
    path.parent.mkdir()
    path.write_bytes(
        json.dumps(
            [
                entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog="M-123"),
                entry(
                    KIND_CLASS,
                    "pixelart_creator.gone.Ghost",
                    "pixelart_creator/gone.py",
                    backlog="M-456",
                ),
            ],
            indent=2,
        ).encode("utf-8")
    )
    return path


def _fail_the_write_at(monkeypatch: pytest.MonkeyPatch, point: str) -> list[str]:
    """Make the baseline write fail at ``point``; return the names it opens.

    ``write`` and ``interrupt`` fail inside the write itself, after half of the
    data has reached the file; ``fsync`` and ``replace`` fail at those calls.
    """
    opened: list[str] = []
    errors: dict[str, BaseException] = {
        "write": OSError(errno.ENOSPC, "No space left on device"),
        "interrupt": KeyboardInterrupt(),
    }
    if point in errors:

        def fail_the_write(path: Any, mode: str = "r", *args: Any, **kwargs: Any):
            inner = builtins.open(path, mode, *args, **kwargs)
            if "w" not in mode:
                return inner
            opened.append(os.path.basename(os.fspath(path)))
            return _HalfWritten(inner, errors[point])

        monkeypatch.setattr(check_reachability, "open", fail_the_write, raising=False)
    elif point == "fsync":

        def fail_fsync(fd: int) -> None:
            raise OSError(errno.EIO, "Input/output error")

        monkeypatch.setattr(os, "fsync", fail_fsync)
    else:

        def fail_replace(src: Any, dst: Any) -> None:
            raise PermissionError(errno.EACCES, "Permission denied")

        monkeypatch.setattr(os, "replace", fail_replace)
    return opened


def _names_in(folder: Path) -> list[str]:
    return sorted(child.name for child in folder.iterdir())


@pytest.mark.parametrize("point", ["write", "fsync", "replace"])
def test_a_baseline_write_that_fails_leaves_the_previous_file_byte_for_byte(
    repo, monkeypatch, point
):
    path = _baseline_holding_two_ids(repo)
    before = path.read_bytes()
    opened = _fail_the_write_at(monkeypatch, point)

    result = scan(repo, "--write-baseline", "--baseline", "bdir/b.json")

    assert result.code == 2
    assert result.stdout == ""
    assert "b.json" in result.stderr
    assert "not written, previous file unchanged" in result.stderr
    assert path.read_bytes() == before
    assert _names_in(path.parent) == ["b.json"]
    if point == "write":
        assert opened == [TEMP_NAME]


def test_an_interrupt_in_the_baseline_write_propagates_and_leaves_the_old_file(
    repo, monkeypatch
):
    path = _baseline_holding_two_ids(repo)
    before = path.read_bytes()
    _fail_the_write_at(monkeypatch, "interrupt")

    with pytest.raises(KeyboardInterrupt):
        scan(repo, "--write-baseline", "--baseline", "bdir/b.json")

    assert path.read_bytes() == before
    assert _names_in(path.parent) == ["b.json"]


def test_a_temporary_file_left_by_a_killed_run_is_consumed_by_the_next_write(repo):
    path = _baseline_holding_two_ids(repo)
    (path.parent / TEMP_NAME).write_bytes(b'[{"half":')

    result = scan(repo, "--write-baseline", "--baseline", "bdir/b.json")

    assert result.code == 0
    assert _names_in(path.parent) == ["b.json"]
    written = json.loads(path.read_bytes())
    assert [(e["value"], e["backlog"]) for e in written] == [(CLASS_VALUE, "M-123")]


def test_something_unwritable_at_the_temporary_name_is_named_and_left_alone(repo):
    path = _baseline_holding_two_ids(repo)
    before = path.read_bytes()
    (path.parent / TEMP_NAME).mkdir()

    result = scan(repo, "--write-baseline", "--baseline", "bdir/b.json")

    assert result.code == 2
    assert "cannot create temporary file" in result.stderr
    assert TEMP_NAME in result.stderr
    assert path.read_bytes() == before
    assert (path.parent / TEMP_NAME).is_dir()


def test_a_failed_cleanup_names_the_temporary_file_it_left_behind(repo, monkeypatch):
    path = _baseline_holding_two_ids(repo)
    before = path.read_bytes()
    _fail_the_write_at(monkeypatch, "write")

    def refuse_removal(target: Any) -> None:
        raise PermissionError(errno.EACCES, "Permission denied", os.fspath(target))

    monkeypatch.setattr(os, "remove", refuse_removal)

    result = scan(repo, "--write-baseline", "--baseline", "bdir/b.json")
    monkeypatch.undo()

    assert result.code == 2
    assert "left behind" in result.stderr and TEMP_NAME in result.stderr
    assert path.read_bytes() == before
    assert _names_in(path.parent) == [TEMP_NAME, "b.json"]
    (path.parent / TEMP_NAME).unlink()


# --------------------------------------------------------------------------- #
# Scan roots and test code.
# --------------------------------------------------------------------------- #
def test_class_built_only_under_web_viewer_tests_is_named_not_counted_reached(repo):
    repo.write("pixelart_creator/widgets.py", "class Brush:\n    pass\n")
    repo.write(
        "web_viewer/tests/test_widgets.py",
        """
        from pixelart_creator.widgets import Brush


        def test_builds():
            Brush()
        """,
    )

    result = scan(repo)

    assert result.code == 1
    assert result.kinds_of(CLASS_VALUE) == {KIND_CLASS}
    assert CLASS_VALUE in result.stderr
    assert CLASS_VALUE in result.new_values()


def test_scan_roots_are_exactly_the_pinned_census():
    assert check_reachability.PRODUCTION_ROOTS == PINNED_PRODUCTION_ROOTS
    assert check_reachability.PRODUCTION_ENTRY_ROOTS == PINNED_ENTRY_ROOTS
    assert check_reachability.TEST_ROOTS == PINNED_TEST_ROOTS


def test_scan_reports_the_pinned_roots_in_its_output(repo):
    scanned = scan(repo).report["scanned"]

    assert tuple(scanned["production_roots"]) == PINNED_PRODUCTION_ROOTS
    assert tuple(scanned["production_entry_roots"]) == PINNED_ENTRY_ROOTS
    assert tuple(scanned["test_roots"]) == PINNED_TEST_ROOTS


def test_scan_counts_files_by_role(repo):
    repo.add(class_built_only_by_tests())
    repo.write("deploy/run.py", "VALUE = 1\n")
    repo.write("web_viewer/tests/test_other.py", "VALUE = 1\n")
    repo.write("scripts/not_read.py", "VALUE = 1\n")

    assert scan(repo).report["scanned"]["files"] == {
        "production": 1,
        "entry": 1,
        "test": 2,
    }


def test_pinned_production_roots_are_the_top_level_packages_the_product_ships():
    packages = {
        child.name
        for child in REPO_ROOT.iterdir()
        if child.is_dir() and (child / "__init__.py").is_file()
    }
    test_and_viewer = {root.split("/")[0] for root in PINNED_TEST_ROOTS}

    assert set(PINNED_PRODUCTION_ROOTS) == packages - test_and_viewer


def test_the_desktop_wheel_ships_only_packages_the_scan_covers():
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    include = data["tool"]["setuptools"]["packages"]["find"]["include"]
    shipped = {pattern.rstrip("*") for pattern in include}

    assert shipped <= set(PINNED_PRODUCTION_ROOTS)


@pytest.mark.parametrize("missing", REQUIRED_DIRS)
def test_a_missing_required_root_gives_exit_two_and_names_it(repo, missing):
    target = repo.root / missing
    for child in sorted(target.rglob("*"), reverse=True):
        child.rmdir() if child.is_dir() else child.unlink()
    target.rmdir()

    result = scan(repo)

    assert result.code == 2
    assert missing in result.report["error"]


def test_the_entry_root_is_optional(repo):
    assert not (repo.root / "deploy").exists()

    result = scan(repo)

    assert result.code == 0
    assert result.report["scanned"]["files"]["entry"] == 0


def test_code_outside_every_root_is_neither_defined_nor_reach(repo):
    repo.write(
        "scripts/tool.py", "class Tool:\n    pass\n\n\ndef run():\n    return 1\n"
    )
    repo.write("web_viewer/dev_server.py", "class Server:\n    pass\n")
    repo.write("packaging/build.py", "class Build:\n    pass\n")

    result = scan(repo)

    assert result.findings() == []
    assert result.report["scanned"]["definitions"] == {
        "signal": 0,
        "class": 0,
        "callable": 0,
    }


def test_directories_named_pycache_or_starting_with_a_dot_are_not_read(repo):
    repo.write("pixelart_creator/__pycache__/junk.py", "class Junk:\n    pass\n")
    repo.write("pixelart_creator/.hidden/junk.py", "class Hidden:\n    pass\n")
    repo.write("pixelart_creator/ok.py", "VALUE = 1\n")

    assert scan(repo).report["scanned"]["files"]["production"] == 1


def test_a_missing_pyproject_is_reported_as_zero_entry_points(repo):
    assert (
        scan(repo)
        .report["scanned"]["entry_points"]
        .startswith("pyproject.toml not found")
    )


def test_entry_points_are_counted_from_every_group(repo):
    repo.write(
        "pyproject.toml",
        """
        [project.scripts]
        one = "pixelart_creator.a:main"

        [project.gui-scripts]
        two = "pixelart_creator.b:main"

        [project.entry-points.plugins]
        three = "pixelart_creator.c:Plugin"
        junk = 5

        [project.entry-points]
        flat = "not-a-group"
        """,
    )

    assert scan(repo).report["scanned"]["entry_points"] == "3 entry point(s)"


def test_a_pyproject_without_a_project_table_declares_no_entry_points(repo):
    repo.write("pyproject.toml", "[tool.black]\nline-length = 88\n")

    assert scan(repo).report["scanned"]["entry_points"] == "0 entry point(s)"


def test_entry_point_through_a_package_re_export_reaches_the_defining_class(repo):
    repo.add(class_built_only_by_tests())
    repo.write("pixelart_creator/__init__.py", "from .widgets import Brush\n")
    repo.write(
        "pyproject.toml",
        """
        [project.scripts]
        paint = "pixelart_creator:Brush"
        """,
    )

    assert_reached_and_silent(scan(repo), CLASS_VALUE, "class")


def test_star_imports_in_production_are_counted_and_in_tests_are_not(repo):
    repo.write("pixelart_creator/use.py", "from os.path import *\n")
    repo.write("testing/suites/test_use.py", "from os.path import *\n")

    assert scan(repo).report["scanned"]["unresolved_star_imports"] == 1


def test_alias_cycles_terminate_without_inventing_reach(repo):
    repo.add(class_built_only_by_tests())
    repo.write(
        "pixelart_creator/ping.py",
        "from pixelart_creator.pong import b\n\na = b\n",
    )
    repo.write(
        "pixelart_creator/pong.py",
        "from pixelart_creator.ping import a\n\nb = a\n",
    )

    assert scan(repo).kinds_of(CLASS_VALUE) == {KIND_CLASS}


def test_names_bound_inside_blocks_and_functions_still_resolve(repo):
    repo.add(class_built_only_by_tests())
    repo.write(
        "pixelart_creator/use.py",
        """
        try:
            from pixelart_creator.widgets import Brush
        except ImportError:
            Brush = None


        def make():
            from pixelart_creator.widgets import Brush as Local

            return Local()
        """,
    )

    assert_reached_and_silent(scan(repo), CLASS_VALUE, "class")


def test_findings_are_sorted_and_the_output_is_deterministic(repo):
    repo.add(class_built_only_by_tests(name="Zed", module="zed"))
    repo.add(class_built_only_by_tests(name="Alpha", module="alpha"))
    repo.add(signal_connected_only_in("testing/suites/test_panel.py"))
    repo.write("pixelart_creator/tools.py", "def helper():\n    return 1\n")

    first = scan(repo)
    second = scan(repo)

    keys = [(f["kind"], f["file"], f["line"], f["value"]) for f in first.findings()]
    assert len(keys) == 4
    assert keys == sorted(keys)
    assert first.stdout == second.stdout


# --------------------------------------------------------------------------- #
# Allowlist.
# --------------------------------------------------------------------------- #
def test_scan_without_an_allowlist_file_reports_zero_entries_and_still_runs(repo):
    repo.add(class_built_only_by_tests())
    assert not (repo.root / ALLOWLIST_NAME).exists()

    result = scan(repo)

    assert result.code == 1
    assert result.report["allowlist_entries"] == 0
    assert result.report["allowlist_suppressed"] == 0
    assert "allowlist" in result.stderr and "not found (0 entries)" in result.stderr
    assert "allowlist suppressed 0 finding(s)" in result.stderr


def test_the_gate_gives_the_same_verdict_with_and_without_an_allowlist_file(repo):
    repo.add(class_built_only_by_tests())
    without = scan(repo)
    repo.set_allowlist([])
    with_empty = scan(repo)

    assert without.code == with_empty.code == 1
    assert without.new_values() == with_empty.new_values()
    assert without.report["allowlist_entries"] == 0
    assert with_empty.report["allowlist_entries"] == 0
    assert "0 entries" in with_empty.stderr


def test_allowlisted_finding_is_suppressed_counted_and_does_not_fail(repo):
    repo.add(class_built_only_by_tests())
    repo.add(signal_connected_only_in("testing/suites/test_panel.py"))
    repo.set_allowlist(
        [
            {"type": "class", "value": CLASS_VALUE, "reason": "built by a registry"},
            {"type": "signal", "value": SIGNAL_VALUE, "reason": "connected by name"},
        ]
    )

    result = scan(repo)

    assert result.code == 0
    assert result.find(CLASS_VALUE) is None and result.find(SIGNAL_VALUE) is None
    assert result.report["allowlist_entries"] == 2
    assert result.report["allowlist_suppressed"] == 2
    assert result.report["allowlist_suppressed_detail"] == {
        "signal": [SIGNAL_VALUE],
        "class": [CLASS_VALUE],
        "callable": [],
    }
    assert "allowlist suppressed 2 finding(s) (signal=1, class=1, callable=0)" in (
        result.stderr
    )


def test_allowlist_entry_for_another_leg_does_not_suppress(repo):
    repo.add(class_built_only_by_tests())
    repo.set_allowlist(
        [{"type": "signal", "value": CLASS_VALUE, "reason": "wrong leg on purpose"}]
    )

    result = scan(repo)

    assert result.code == 1
    assert result.report["allowlist_suppressed"] == 0


def test_allowlist_suppresses_an_advisory_finding_too(repo):
    repo.write("pixelart_creator/tools.py", "def helper():\n    return 1\n")
    repo.set_allowlist(
        [
            {
                "type": "callable",
                "value": "pixelart_creator.tools.helper",
                "reason": "called by a plugin host",
            }
        ]
    )

    result = scan(repo)

    assert result.find("pixelart_creator.tools.helper") is None
    assert result.report["allowlist_suppressed"] == 1


def test_allowlisted_finding_never_reaches_the_baseline_comparison(repo):
    repo.add(class_built_only_by_tests())
    repo.set_allowlist(
        [{"type": "class", "value": CLASS_VALUE, "reason": "built by a registry"}]
    )
    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE)])

    result = scan(repo)

    assert result.code == 1
    assert [e["value"] for e in result.report["stale_baseline_entries"]] == [
        CLASS_VALUE
    ]


@pytest.mark.parametrize(
    "allowlist",
    [
        pytest.param({"type": "class"}, id="object-instead-of-array"),
        pytest.param(["text"], id="entry-is-a-string"),
        pytest.param(
            [{"type": "class", "value": "a.B", "reason": "r", "extra": 1}],
            id="unknown-field",
        ),
        pytest.param(
            [{"type": "method", "value": "a.B", "reason": "r"}], id="unknown-leg"
        ),
        pytest.param([{"value": "a.B", "reason": "r"}], id="missing-type"),
        pytest.param([{"type": "class", "value": "", "reason": "r"}], id="empty-value"),
        pytest.param([{"type": "class", "value": 3, "reason": "r"}], id="int-value"),
        pytest.param([{"type": "class", "value": "a.B"}], id="missing-reason"),
        pytest.param(
            [{"type": "class", "value": "a.B", "reason": "   "}], id="blank-reason"
        ),
        pytest.param(
            [{"type": "class", "value": "a.B", "reason": None}], id="null-reason"
        ),
    ],
)
def test_malformed_allowlist_gives_exit_two(repo, allowlist):
    repo.add(class_built_only_by_tests())
    repo.set_allowlist(allowlist)

    result = scan(repo)

    assert result.code == 2
    assert "error" in result.report


def test_allowlist_that_is_not_valid_json_gives_exit_two(repo):
    (repo.root / ALLOWLIST_NAME).write_bytes(b"[oops")

    result = scan(repo)

    assert result.code == 2
    assert "allowlist unreadable" in result.report["error"]


# --------------------------------------------------------------------------- #
# Errors and the command line.
# --------------------------------------------------------------------------- #
def test_root_that_is_not_a_directory_gives_exit_two(tmp_path):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = check_reachability.main(["--root", str(tmp_path / "absent")])

    assert code == 2
    assert "root not found" in json.loads(out.getvalue())["error"]


def test_unparsable_source_in_any_root_gives_exit_two_and_names_the_file(repo):
    repo.write("testing/suites/test_bad.py", "def broken(:\n")

    result = scan(repo)

    assert result.code == 2
    assert "testing/suites/test_bad.py" in result.report["error"]


def test_source_that_is_not_utf8_gives_exit_two(repo):
    (repo.root / "pixelart_creator" / "latin.py").write_bytes(b"x = '\xe9'\n")

    result = scan(repo)

    assert result.code == 2
    assert "pixelart_creator/latin.py" in result.report["error"]


def test_malformed_pyproject_gives_exit_two(repo):
    repo.write("pyproject.toml", "[[[ not toml\n")

    result = scan(repo)

    assert result.code == 2
    assert "pyproject.toml" in result.report["error"]


def test_unknown_flag_is_a_usage_error():
    with contextlib.redirect_stderr(io.StringIO()):
        with pytest.raises(SystemExit) as raised:
            check_reachability.main(["--no-such-flag"])

    assert raised.value.code == 2


def test_flag_shape_matches_the_gate_family_defaults():
    parsed = check_reachability.build_parser().parse_args([])

    assert parsed.root == "."
    assert parsed.baseline == BASELINE_NAME
    assert parsed.allowlist == ALLOWLIST_NAME
    assert parsed.write_baseline is False


def test_command_line_exit_codes_and_json_on_stdout(repo):
    clean = run_script(SCRIPT, ["--root", str(repo.root)])
    assert clean.returncode == 0
    assert json.loads(clean.stdout)["new_findings"] == []

    repo.add(class_built_only_by_tests())
    failing = run_script(SCRIPT, ["--root", str(repo.root)])
    assert failing.returncode == 1
    assert [f["value"] for f in json.loads(failing.stdout)["new_findings"]] == [
        CLASS_VALUE
    ]
    assert "NEW" in failing.stderr

    repo.set_baseline([entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog="oops")])
    broken = run_script(SCRIPT, ["--root", str(repo.root)])
    assert broken.returncode == 2
    assert "error" in json.loads(broken.stdout)


def test_command_line_write_baseline_exits_zero_and_prints_no_json(repo):
    repo.add(class_built_only_by_tests())

    result = run_script(SCRIPT, ["--root", str(repo.root), "--write-baseline"])

    assert result.returncode == 0
    assert result.stdout == ""
    assert (repo.root / BASELINE_NAME).is_file()


def test_script_imports_only_the_standard_library():
    import ast

    tree = ast.parse((SCRIPTS_DIR / SCRIPT).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])

    assert imported
    assert imported <= set(sys.stdlib_module_names)


# --------------------------------------------------------------------------- #
# The committed baseline.
# --------------------------------------------------------------------------- #
COMMITTED_BASELINE = (
    REPO_ROOT / check_reachability.build_parser().parse_args([]).baseline
)


def backlog_problems(path: Path) -> list[str]:
    """Return one line per entry of the baseline at ``path`` with a bad id.

    A path with no file has no entries, so it has no problems: that is the
    state the gate itself treats as "every finding is new".
    """
    if not path.is_file():
        return []
    problems = []
    for index, item in enumerate(json.loads(path.read_bytes())):
        backlog = item.get("backlog") if isinstance(item, dict) else None
        if not isinstance(backlog, str) or not BACKLOG_ID.fullmatch(backlog):
            problems.append("entry %d: backlog %r" % (index, backlog))
    return problems


def test_backlog_check_accepts_well_formed_ids_and_flags_every_bad_one(tmp_path):
    good = tmp_path / "good.json"
    good.write_bytes(
        json.dumps([entry(KIND_CLASS, "a.B", "a.py", backlog="M-901")]).encode()
    )
    bad = tmp_path / "bad.json"
    bad.write_bytes(
        json.dumps(
            [
                entry(KIND_CLASS, "a.B", "a.py", backlog="M-901"),
                entry(KIND_CLASS, "a.C", "a.py", backlog=""),
                entry(KIND_CLASS, "a.D", "a.py", backlog="M-12"),
                {"kind": KIND_CLASS, "value": "a.E", "file": "a.py"},
            ]
        ).encode()
    )

    assert backlog_problems(good) == []
    assert len(backlog_problems(bad)) == 3
    assert backlog_problems(tmp_path / "absent.json") == []


def test_every_entry_of_the_committed_baseline_cites_a_backlog_row():
    assert COMMITTED_BASELINE.is_file(), "the committed baseline is missing"
    assert backlog_problems(COMMITTED_BASELINE) == []


def test_the_committed_baseline_loads_through_the_gates_own_schema():
    assert COMMITTED_BASELINE.is_file(), "the committed baseline is missing"

    entries, note = check_reachability.load_baseline(
        str(REPO_ROOT), COMMITTED_BASELINE.name
    )

    assert not note.startswith("not found")
    assert all(BACKLOG_ID.fullmatch(e["backlog"]) for e in entries)


# --------------------------------------------------------------------------- #
# The CI step. A read-only parse of ``.github/workflows/ci.yml``: nothing is
# run. Like the rules beside it for the other steps of that job, each defect
# below is planted in a copy in memory and must be reported by name, while the
# real workflow must report nothing.
# --------------------------------------------------------------------------- #
#: A parsed workflow. YAML 1.1 reads the bare key ``on`` as ``True``, so the
#: keys are not all strings.
Workflow = dict[Any, Any]
CI_YAML = REPO_ROOT / ".github" / "workflows" / "ci.yml"
CI_JOB = "quality-gate"
CI_STEP = "Reachability gate (REQ-GFU-BUILD-002)"
#: The condition every step after the glyph step carries, so that it still
#: reports after that step has failed. This step has no runner guard.
CI_STEP_IF = "!cancelled() && (success() || steps.glyph_coverage.outcome == 'failure')"
#: Fragments that would let the command exit 0 whatever the script found.
CI_SWALLOWS = ("||", ";", "&", "|", "set +e", "exit 0", "true")


def _ci_expression(raw: Any) -> str:
    """A condition without its ``${{ }}`` wrapper and with single spaces."""
    text = " ".join(str(raw).split())
    if text.startswith("${{") and text.endswith("}}"):
        text = " ".join(text[3:-2].split())
    return text


def reachability_step_problems(doc: Workflow, root: Path = REPO_ROOT) -> list[str]:
    """Return what is wrong with the reachability step of workflow ``doc``."""
    problems: list[str] = []
    triggers = doc.get("on", doc.get(True))
    if not isinstance(triggers, dict) or "pull_request" not in triggers:
        problems.append("the workflow does not run on pull_request")
    jobs = doc.get("jobs") or {}
    job = jobs.get(CI_JOB)
    if not isinstance(job, dict):
        return problems + ["there is no job %r" % CI_JOB]
    if "if" in job:
        problems.append("job %r has an if: and can be conditioned off" % CI_JOB)
    if "continue-on-error" in job:
        problems.append("job %r sets continue-on-error" % CI_JOB)
    needs = job.get("needs") or []
    for needed in [needs] if isinstance(needs, str) else needs:
        if "if" in (jobs.get(needed) or {}):
            problems.append("job %r, which %r needs, has an if:" % (needed, CI_JOB))
    steps = [s for s in job.get("steps") or [] if s.get("name") == CI_STEP]
    if len(steps) != 1:
        return problems + ["%d steps are named %r, expected 1" % (len(steps), CI_STEP)]
    step = steps[0]
    if _ci_expression(step.get("if")) != CI_STEP_IF:
        problems.append("the step's if: is not the condition of the steps around it")
    if "continue-on-error" in step:
        problems.append("the step sets continue-on-error")
    run = str(step.get("run", ""))
    tokens = shlex.split(run)
    if not any(t.endswith("scripts/check_reachability.py") for t in tokens):
        problems.append("the step does not run scripts/check_reachability.py")
    for flag in ("--baseline", "--allowlist"):
        at = tokens.index(flag) if flag in tokens else -1
        if at < 0 or at + 1 >= len(tokens):
            problems.append("the command has no %s argument" % flag)
        elif not (root / tokens[at + 1]).is_file():
            problems.append("%s names %r, which is not a file" % (flag, tokens[at + 1]))
    for fragment in CI_SWALLOWS:
        if fragment in run:
            problems.append(
                "the command contains %r, which can swallow its exit" % fragment
            )
    return problems


def _ci_workflow() -> Workflow:
    return yaml.safe_load(CI_YAML.read_bytes().decode("utf-8"))


def _ci_step_of(doc: Workflow) -> dict[str, Any]:
    return next(s for s in doc["jobs"][CI_JOB]["steps"] if s["name"] == CI_STEP)


def _plant_missing_step(doc: Workflow) -> None:
    doc["jobs"][CI_JOB]["steps"].remove(_ci_step_of(doc))


def _plant_in_run(old: str, new: str) -> Callable[[Workflow], None]:
    def plant(doc: Workflow) -> None:
        step = _ci_step_of(doc)
        assert old in step["run"]
        step["run"] = step["run"].replace(old, new)

    return plant


def _plant_in_step(**changes: Any) -> Callable[[Workflow], None]:
    return lambda doc: _ci_step_of(doc).update(changes)


def _plant_in_job(job: str, **changes: Any) -> Callable[[Workflow], None]:
    return lambda doc: doc["jobs"][job].update(changes)


def _plant_no_pull_request(doc: Workflow) -> None:
    triggers: Workflow = doc["on"] if "on" in doc else doc[True]
    del triggers["pull_request"]


PLANTED_CI_DEFECTS: dict[str, tuple[Callable[[Workflow], None], str]] = {
    "the step is missing": (_plant_missing_step, "0 steps are named"),
    "the job only runs on push": (
        _plant_in_job(CI_JOB, **{"if": "github.event_name == 'push'"}),
        "can be conditioned off",
    ),
    "the job it needs is conditioned": (
        _plant_in_job("setup", **{"if": "github.event_name == 'push'"}),
        "which 'quality-gate' needs",
    ),
    "the pull_request trigger is gone": (_plant_no_pull_request, "pull_request"),
    "the step is guarded to one runner": (
        _plant_in_step(**{"if": "runner.os == 'Linux'"}),
        "condition of the steps around it",
    ),
    "the step has no condition": (
        _plant_in_step(**{"if": None}),
        "condition of the steps around it",
    ),
    "the step is marked continue-on-error": (
        _plant_in_step(**{"continue-on-error": True}),
        "sets continue-on-error",
    ),
    "the allowlist flag is dropped": (
        _plant_in_run(" --allowlist reachability-allowlist.json", ""),
        "no --allowlist argument",
    ),
    "the baseline flag is dropped": (
        _plant_in_run(" --baseline reachability-baseline.json", ""),
        "no --baseline argument",
    ),
    "the baseline flag names a missing file": (
        _plant_in_run("reachability-baseline.json", "no-such-baseline.json"),
        "which is not a file",
    ),
    "the exit code is swallowed": (
        _plant_in_run("--root .", "--root . || true"),
        "'||'",
    ),
    "another script is run": (
        _plant_in_run("check_reachability.py", "check_cycles.py"),
        "does not run scripts/check_reachability.py",
    ),
}


def test_the_reachability_step_runs_in_a_required_check_on_every_pull_request():
    doc = _ci_workflow()

    assert reachability_step_problems(doc) == []
    step = _ci_step_of(doc)
    assert step["name"] == CI_STEP
    assert "continue-on-error" not in step


@pytest.mark.parametrize("name", sorted(PLANTED_CI_DEFECTS))
def test_the_step_rule_reports_each_planted_defect_by_name(name):
    plant, expected = PLANTED_CI_DEFECTS[name]
    doc = copy.deepcopy(_ci_workflow())
    assert reachability_step_problems(doc) == []

    plant(doc)
    problems = reachability_step_problems(doc)

    assert problems, "the defect %r was not reported" % name
    assert any(expected in problem for problem in problems), problems


# --------------------------------------------------------------------------- #
# The planted fixtures, proved red against a silent scanner and green against
# the scan.
# --------------------------------------------------------------------------- #
Scanner = Callable[[Repo], Outcome]


def silent_scanner(repo: Repo) -> Outcome:
    """A scanner that reports nothing and always passes."""
    report: dict[str, Any] = {
        "findings": [],
        "new_findings": [],
        "stale_baseline_entries": [],
        "likely_renames": [],
        "advisory_findings": {},
        "allowlist_entries": 0,
        "allowlist_suppressed": 0,
        "baseline_entries": 0,
    }
    return Outcome(0, report, json.dumps(report), "")


def real_scanner(repo: Repo) -> Outcome:
    return scan(repo)


@dataclass
class Planted:
    """One planted fixture: a tree, optional JSON files and what to expect."""

    files: dict[str, str]
    expect: Callable[[Outcome], bool]
    baseline: object = None
    allowlist: object = None
    extra: dict[str, object] = field(default_factory=dict)


def _flags_new(value: str) -> Callable[[Outcome], bool]:
    return lambda o: o.code == 1 and value in o.new_values()


PLANTED: dict[str, Planted] = {
    "class built only by tests fails the run": Planted(
        class_built_only_by_tests(), _flags_new(CLASS_VALUE)
    ),
    "signal connected only by tests fails the run": Planted(
        signal_connected_only_in("testing/suites/test_panel.py"),
        _flags_new(SIGNAL_VALUE),
    ),
    "callable nobody references is advisory and passes": Planted(
        {"pixelart_creator/tools.py": "def helper():\n    return 1\n"},
        lambda o: (
            o.code == 0
            and (f := o.find("pixelart_creator.tools.helper")) is not None
            and f["enforcing"] is False
        ),
    ),
    "baselined finding survives moving to another line": Planted(
        {
            "pixelart_creator/widgets.py": "# pad\n# pad\n\nclass Brush:\n    pass\n",
            "testing/suites/test_widgets.py": class_built_only_by_tests()[
                "testing/suites/test_widgets.py"
            ],
        },
        lambda o: (
            o.code == 0
            and (f := o.find(CLASS_VALUE)) is not None
            and f["baselined"] is True
        ),
        baseline=[entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, line=1)],
    ),
    "stale baseline entry fails the run": Planted(
        {"pixelart_creator/use.py": "VALUE = 1\n"},
        lambda o: o.code == 1
        and [e["value"] for e in o.report["stale_baseline_entries"]]
        == ["pixelart_creator.gone.Ghost"],
        baseline=[
            entry(KIND_CLASS, "pixelart_creator.gone.Ghost", "pixelart_creator/gone.py")
        ],
    ),
    "missing baseline makes every finding new": Planted(
        {
            **class_built_only_by_tests(),
            **class_built_only_by_tests(name="Pen", module="pens"),
        },
        lambda o: o.code == 1 and len(o.report["new_findings"]) == 2,
    ),
    "malformed backlog id exits two": Planted(
        class_built_only_by_tests(),
        lambda o: o.code == 2,
        baseline=[entry(KIND_CLASS, CLASS_VALUE, CLASS_FILE, backlog="M-1")],
    ),
    "class built only under the web viewer tests is named": Planted(
        {
            "pixelart_creator/widgets.py": "class Brush:\n    pass\n",
            "web_viewer/tests/test_widgets.py": class_built_only_by_tests()[
                "testing/suites/test_widgets.py"
            ],
        },
        lambda o: o.code == 1 and o.kinds_of(CLASS_VALUE) == {KIND_CLASS},
    ),
    "allowlisted finding is suppressed and counted": Planted(
        class_built_only_by_tests(),
        lambda o: (
            o.code == 0
            and o.report["allowlist_suppressed"] == 1
            and o.find(CLASS_VALUE) is None
        ),
        allowlist=[{"type": "class", "value": CLASS_VALUE, "reason": "registry"}],
    ),
}


def _build_planted(planted: Planted, tmp_path: Path) -> Repo:
    repo = Repo(tmp_path)
    repo.add(planted.files)
    if planted.baseline is not None:
        repo.set_baseline(planted.baseline)
    if planted.allowlist is not None:
        repo.set_allowlist(planted.allowlist)
    return repo


@pytest.mark.parametrize("name", sorted(PLANTED))
def test_planted_fixture_fails_against_a_silent_scanner_and_passes_against_the_scan(
    name, tmp_path
):
    planted = PLANTED[name]
    silent_repo = _build_planted(planted, tmp_path / "silent")
    real_repo = _build_planted(planted, tmp_path / "real")

    assert planted.expect(silent_scanner(silent_repo)) is False, (
        "a scanner that reports nothing satisfies %r, so the fixture proves nothing"
        % name
    )
    assert planted.expect(real_scanner(real_repo)) is True


def test_every_enforcing_behaviour_has_a_planted_fixture():
    wanted = {
        "class built only by tests fails the run",
        "signal connected only by tests fails the run",
        "callable nobody references is advisory and passes",
        "baselined finding survives moving to another line",
        "stale baseline entry fails the run",
        "missing baseline makes every finding new",
        "malformed backlog id exits two",
        "class built only under the web viewer tests is named",
        "allowlisted finding is suppressed and counted",
    }

    assert wanted <= set(PLANTED)
