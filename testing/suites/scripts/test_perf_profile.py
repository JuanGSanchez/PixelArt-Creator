"""Contract tests for ``scripts/perf_profile.py`` (ADR-0047 tranche 2).

Contract asserted here, taken from the script's own header::

    ENTRYPOINT (tiling, the default mode): python scripts/perf_profile.py
        [--width 7680] [--height 4320] [--tile 64] [--zoom 1.0]
        [--viewport 1920 1080] [--frames 30] [--budget-ms 16.0]
    ENTRYPOINT (composite): python scripts/perf_profile.py --composite
        [--layers 8] [--region-size 16] [--ceiling-ms 200.0] ...
    EXIT CODES: 0 within budget/ceiling -> COMPLETED ; 1 over budget/ceiling
        -> FAILED ; 2 error / PySide6 unavailable (tiling only) -> BLOCKED.

WHAT THIS MODULE COVERS, AND WHAT IT DELIBERATELY DOES NOT (stated per the
follow-up-tranche instruction, not silently omitted):

This is a *measurement* script (its own DETERMINISM NOTE says so): the median/
p95 timings it reports are host-dependent and NOT bit-reproducible. This
module therefore does NOT assert on any specific timing value. What it DOES
assert, and what stays genuinely deterministic run to run, is:

  1. argument handling / input validation (invalid geometry -> exit 2,
     regardless of what the real timing would have been);
  2. the budget/ceiling COMPARISON itself, made deterministic by supplying an
     artificially huge budget (guaranteed ``within``, since a real measured
     duration is always a small positive number of ms) and an artificially
     negative budget (guaranteed ``over``, since a measured duration can never
     be negative) -- the comparison logic is exercised for real, only the
     threshold is rigged so the outcome is not a coin flip on this run's CPU
     load;
  3. the exit-code mapping (0 / 1 / 2) that follows from (2);
  4. the JSON report shape (the field names the header's OUTPUTS section
     promises), asserted on keys/types, never on the numeric magnitude of
     ``median_ms``/``p95_ms``.

Two modes are exercised this way: the default **tiling** mode (needs a
display -- driven headless via ``QT_QPA_PLATFORM=offscreen``, which the
script itself sets via ``os.environ.setdefault`` before importing PySide6,
confirmed by reading the module) and the Qt-FREE **composite** mode (numpy +
``pixelart_creator.logic`` only). If PySide6 is unavailable in the pytest
environment, the tiling-mode tests SKIP with a stated reason (Directive 12:
a test that cannot run must SAY so, never pass silently) rather than being
omitted or asserting a fabricated result.

NOT covered by this module, and said plainly rather than silently skipped:
the ``--tilemap``, ``--tm-cache``, ``--overlay`` and ``--realtime`` modes.
Each is a large, independently-scoped profiling surface (multiple hundred
lines apiece) with its own construction fixtures; covering all of them is out
of this tranche's scope (ADR-0047's remit is "the four remaining gate
scripts", not an exhaustive enumeration of every ``perf_profile.py`` flag).
The tiling and composite modes were chosen because they are the two the
header lists first under ENTRYPOINT, and because between them they prove
both the PySide6/headless path and the Qt-free path can each still report
FAILED (not just COMPLETED) -- the exact property this tranche exists to
establish.

The ``--full-frame`` and ``--viewport-recomposite`` modes ARE covered, added
in a follow-up pass (C-08): their basic invalid-input / huge-vs-negative-
ceiling / exit-code contract (the same shape as the composite-mode pair
above), PLUS a dedicated assertion that each mode's ``ceiling_ms`` in the
JSON report is resolved from the real, imported ``pixelart_creator.logic.
constants`` module -- never a fallback literal. That resolution assertion is
the regression proof for C-08: ``scripts/perf_profile.py`` used to read these
two ceilings (and three others) via ``getattr(_c, "<NAME>", <literal>)``, and
the ``VIEWPORT_RECOMPOSITE_CEILING_MS`` fallback literal (3000) happened to
EQUAL the real shipped constant -- so a constants.py regression that dropped
the attribute would have left the gate passing at a coincidentally-identical
number, Article II silently defeated. The module-missing-attribute half of
that proof (``test_missing_ceiling_constant_is_loud_not_silent``) doctors a
``PYTHONPATH`` shim whose ``pixelart_creator.logic.constants`` is otherwise
complete but missing exactly one required ceiling constant, and asserts the
script now exits 2 with a named, actionable error instead of quietly
computing a fallback-literal-based verdict.

The ``--group-paint`` mode IS covered too, on the smallest canvas it accepts:
every case of its scenario appears exactly once, the exit code follows the
rigged budget in both directions, and a wrong argument is refused. No timing is
asserted. The rectangle sizes reported are those asked for, and a size that is
not a whole number above 0 that fits the canvas is refused. What the script hands
to the scene is observed with a stand-in put in place of ``refresh_rect``: the
written buffer where the method takes one, the rectangle alone where it does not.

Every run that needs the product's package puts this working tree ahead of any
installed package on ``PYTHONPATH``, and one case checks that this is what gets
imported. The cases about a missing package or a missing constant keep their
own surroundings instead.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from .conftest import REPO_ROOT, SCRIPTS_DIR, run_script

SCRIPT = "perf_profile.py"


def _pyside6_available() -> bool:
    try:
        import PySide6  # noqa: F401
    except Exception:
        return False
    return True


def _logic_available() -> bool:
    """Composite mode is Qt-free but NOT dependency-free: it imports
    ``pixelart_creator.logic``. The package is editable-installed for the
    default-branch checkout, so a freshly created branch worktree can run this
    suite without it and the script correctly answers exit 2,
    ``logic-unavailable`` -- an environment gap, not a defect. Asserting 0/1
    there turns a stated BLOCKED into a false FAILED.

    PROBED IN A SUBPROCESS WITHOUT THE WORKING DIRECTORY ON ``sys.path``, and
    both halves of that are load-bearing. A plain ``import`` here answers for
    the PYTEST process, where the rootdir is on ``sys.path`` and the package
    always resolves. A subprocess launched with ``-c`` is no better: ``-c``
    prepends the working directory, so the repository's own source tree
    answers. ``run_script`` invokes ``python scripts/<name>.py``, which
    prepends ``scripts/`` INSTEAD -- so a script run that names no
    ``PYTHONPATH`` sees only what is genuinely installed. Popping
    ``sys.path[0]`` reproduces that, and nothing else does. The answer decides
    whether the missing-package case can run; the cases it gates otherwise run
    on this tree's own package (``_run_on_tree``).

    Both weaker probes were written and both reported "available" while the
    script under test was still exiting 2.
    """
    done = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.pop(0); import pixelart_creator.logic",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
    )
    return done.returncode == 0


_LOGIC_SKIP = (
    "pixelart_creator.logic not importable in this test environment -- the "
    "composite mode genuinely cannot run here (the script maps this to exit 2, "
    "'logic-unavailable'); SKIP states this rather than reporting an "
    "environment gap as a budget failure (Directive 12)."
)


def _tree_under_test_env() -> dict:
    """``PYTHONPATH`` with this working tree ahead of any installed package.

    ``run_script`` puts ``scripts/`` on ``sys.path``, not the tree's root, so
    without this the script would profile whatever ``pixelart_creator`` the
    interpreter has installed -- possibly another checkout's.
    """
    inherited = os.environ.get("PYTHONPATH")
    entries = [str(REPO_ROOT)] + ([inherited] if inherited else [])
    return {"PYTHONPATH": os.pathsep.join(entries)}


def _run_on_tree(args, **kwargs):
    """Run the script so that it imports this tree's ``pixelart_creator``."""
    return run_script(SCRIPT, args, env=_tree_under_test_env(), **kwargs)


# --------------------------------------------------------------------------- #
# Deterministic input-validation path (exit 2), needs no PySide6/timing at all.
# --------------------------------------------------------------------------- #
def test_tiling_invalid_geometry_exits_2():
    result = _run_on_tree(["--width", "0", "--frames", "2"])
    assert result.returncode == 2, result.stderr
    payload = json.loads(result.stdout)
    assert payload["error"] == "invalid-input"


def test_composite_invalid_layers_exits_2():
    result = _run_on_tree(["--composite", "--layers", "0", "--frames", "2"])
    assert result.returncode == 2, result.stderr
    payload = json.loads(result.stdout)
    assert payload["error"] == "invalid-input"


def test_composite_region_larger_than_canvas_exits_2():
    result = _run_on_tree(
        [
            "--composite",
            "--width",
            "32",
            "--height",
            "32",
            "--region-size",
            "64",
            "--frames",
            "2",
        ],
    )
    assert result.returncode == 2, result.stderr
    payload = json.loads(result.stdout)
    assert payload["error"] == "region-larger-than-canvas"


# --------------------------------------------------------------------------- #
# Composite mode (Qt-FREE): the budget-comparison essential pair, rigged
# deterministic via an absurd ceiling in each direction.
# --------------------------------------------------------------------------- #
@pytest.mark.skipif(not _logic_available(), reason=_LOGIC_SKIP)
def test_composite_huge_ceiling_is_always_within_exits_0():
    result = _run_on_tree(
        [
            "--composite",
            "--layers",
            "2",
            "--region-size",
            "4",
            "--width",
            "64",
            "--height",
            "64",
            "--frames",
            "2",
            "--ceiling-ms",
            "1000000000",
        ],
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 0, result.stderr
    assert payload["mode"] == "composite"
    assert payload["within_ceiling"] is True
    assert payload["ceiling_ms"] == 1000000000.0
    assert isinstance(payload["median_ms"], float)
    assert isinstance(payload["p95_ms"], float)
    assert payload["frames"] == 2
    assert payload["layers"] == 2
    assert set(payload["scenario"]) == {
        "width",
        "height",
        "layers",
        "region_size",
        "blend_modes",
    }


@pytest.mark.skipif(not _logic_available(), reason=_LOGIC_SKIP)
def test_composite_negative_ceiling_is_always_over_exits_1():
    """A measured duration can never be negative, so a negative ceiling makes
    the FAILED path deterministic without depending on this run's CPU load --
    the essential broken-input half of the pair."""
    result = _run_on_tree(
        [
            "--composite",
            "--layers",
            "2",
            "--region-size",
            "4",
            "--width",
            "64",
            "--height",
            "64",
            "--frames",
            "2",
            "--ceiling-ms",
            "-1",
        ],
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 1, result.stderr
    assert payload["within_ceiling"] is False
    assert payload["ceiling_ms"] == -1.0


def test_composite_without_the_logic_package_takes_the_documented_exit_2():
    """A companion to the two skipifs above: if the logic package genuinely is
    unavailable, prove the script takes its documented exit-2/'logic-
    unavailable' path rather than the two skipped tests simply going quiet.
    Between them, exactly one of these three runs in any environment."""
    if _logic_available():
        pytest.skip(
            "pixelart_creator.logic IS importable here, so the unavailable "
            "path cannot be exercised without faking it; the two composite "
            "tests above ran instead."
        )
    result = run_script(
        SCRIPT,
        [
            "--composite",
            "--layers",
            "2",
            "--region-size",
            "4",
            "--width",
            "64",
            "--height",
            "64",
            "--frames",
            "2",
            "--ceiling-ms",
            "1000",
        ],
    )
    assert result.returncode == 2, result.stderr
    assert json.loads(result.stdout)["error"] == "logic-unavailable"


# --------------------------------------------------------------------------- #
# Tiling mode (default; needs PySide6, driven headless). SKIPs with a stated
# reason if PySide6 is not importable in this environment -- never a silent
# pass, never a false failure for an environment gap this script itself
# documents as EXIT CODE 2 territory when hit for real (unavailable Qt).
# --------------------------------------------------------------------------- #
@pytest.mark.skipif(
    not _pyside6_available(),
    reason=(
        "PySide6 not importable in this test environment -- the tiling mode "
        "genuinely cannot run here (its own header maps this to exit 2, "
        "'pyside6-unavailable'); SKIP states this rather than passing quietly "
        "or asserting a fabricated report (Directive 12)."
    ),
)
def test_tiling_huge_budget_is_always_within_exits_0():
    result = _run_on_tree(
        [
            "--width",
            "128",
            "--height",
            "128",
            "--tile",
            "16",
            "--viewport",
            "64",
            "64",
            "--frames",
            "2",
            "--budget-ms",
            "1000000000",
        ],
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 0, result.stderr
    assert payload["within_budget"] is True
    assert payload["budget_ms"] == 1000000000.0
    assert isinstance(payload["median_ms"], float)
    assert isinstance(payload["p95_ms"], float)
    assert payload["frames"] == 2
    assert set(payload) == {
        "median_ms",
        "p95_ms",
        "budget_ms",
        "frames",
        "tiles_per_frame",
        "within_budget",
        "scenario",
    }
    assert set(payload["scenario"]) == {
        "width",
        "height",
        "tile",
        "zoom",
        "viewport",
    }


@pytest.mark.skipif(
    not _pyside6_available(),
    reason=(
        "PySide6 not importable in this test environment -- the tiling mode "
        "genuinely cannot run here; SKIP states this rather than passing "
        "quietly (Directive 12)."
    ),
)
def test_tiling_negative_budget_is_always_over_exits_1():
    result = _run_on_tree(
        [
            "--width",
            "128",
            "--height",
            "128",
            "--tile",
            "16",
            "--viewport",
            "64",
            "64",
            "--frames",
            "2",
            "--budget-ms",
            "-1",
        ],
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 1, result.stderr
    assert payload["within_budget"] is False
    assert payload["budget_ms"] == -1.0


def test_pyside6_availability_is_reported_honestly_if_absent():
    """A companion to the skipif above: if PySide6 genuinely is unavailable,
    prove the SCRIPT ITSELF (not just this test suite) says so via its
    documented exit-2/'pyside6-unavailable' path, rather than the two skipped
    tests above being the only signal. If PySide6 IS available, this test
    documents that fact instead (never a silent no-op either way)."""
    if _pyside6_available():
        pytest.skip(
            "PySide6 IS available in this environment -- the "
            "'pyside6-unavailable' exit-2 path is not reachable here; the "
            "positive tiling-mode path is covered by the tests above instead."
        )
    result = run_script(SCRIPT, ["--width", "64", "--height", "64", "--frames", "1"])
    assert result.returncode == 2, result.stderr
    payload = json.loads(result.stdout)
    assert payload["error"] == "pyside6-unavailable"


# --------------------------------------------------------------------------- #
# --full-frame mode (Slice-A, Qt-FREE): the same invalid-input / huge-vs-
# negative-ceiling / exit-code contract already proven for --composite above,
# PLUS the C-08 ceiling-resolves-from-constants assertion.
# --------------------------------------------------------------------------- #
def _real_constants_value(name: str):
    """Read ``name`` off the REAL, imported ``pixelart_creator.logic.constants``
    -- this test PROCESS's own environment, never a duplicated literal -- so
    assertions compare against the single source of truth (S12)."""
    from pixelart_creator.logic import constants as _c

    return getattr(_c, name)


def test_full_frame_invalid_geometry_exits_2():
    result = _run_on_tree(
        ["--full-frame", "--width", "0", "--layers", "2", "--frames", "1"]
    )
    assert result.returncode == 2, result.stderr
    payload = json.loads(result.stdout)
    assert payload["error"] == "invalid-input"


@pytest.mark.skipif(not _logic_available(), reason=_LOGIC_SKIP)
def test_full_frame_huge_ceiling_is_always_within_exits_0():
    result = _run_on_tree(
        [
            "--full-frame",
            "--width",
            "256",
            "--height",
            "256",
            "--layers",
            "2",
            "--frames",
            "1",
            "--ceiling-ms",
            "1000000000",
        ],
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 0, result.stderr
    assert payload["mode"] == "full-frame"
    assert payload["gated"] is True
    assert payload["within_ceiling"] is True
    assert payload["ceiling_ms"] == 1000000000.0


@pytest.mark.skipif(not _logic_available(), reason=_LOGIC_SKIP)
def test_full_frame_negative_ceiling_is_always_over_exits_1():
    result = _run_on_tree(
        [
            "--full-frame",
            "--width",
            "256",
            "--height",
            "256",
            "--layers",
            "2",
            "--frames",
            "1",
            "--ceiling-ms",
            "-1",
        ],
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 1, result.stderr
    assert payload["within_ceiling"] is False
    assert payload["ceiling_ms"] == -1.0


@pytest.mark.skipif(not _logic_available(), reason=_LOGIC_SKIP)
def test_full_frame_ceiling_resolves_from_constants_not_fallback():
    """No ``--ceiling-ms`` override -> the script must resolve the real
    ``COMPOSITE_FULL_CEILING_MS`` from ``logic/constants.py`` (C-08): the
    fallback-literal code path this used to fall through to no longer
    exists, and this proves the resolved number matches the single source of
    truth rather than a stand-in."""
    result = _run_on_tree(
        [
            "--full-frame",
            "--width",
            "256",
            "--height",
            "256",
            "--layers",
            "2",
            "--frames",
            "1",
        ],
    )
    assert result.returncode in (0, 1), result.stderr
    payload = json.loads(result.stdout)
    assert payload["mode"] == "full-frame"
    assert payload["ceiling_ms"] == _real_constants_value("COMPOSITE_FULL_CEILING_MS")


# --------------------------------------------------------------------------- #
# --viewport-recomposite mode (Slice-B, Qt-FREE): same shape as --full-frame.
# --------------------------------------------------------------------------- #
def test_viewport_recomposite_invalid_geometry_exits_2():
    result = _run_on_tree(
        ["--viewport-recomposite", "--width", "0", "--vp-layers", "2", "--frames", "1"],
    )
    assert result.returncode == 2, result.stderr
    payload = json.loads(result.stdout)
    assert payload["error"] == "invalid-input"


@pytest.mark.skipif(not _logic_available(), reason=_LOGIC_SKIP)
def test_viewport_recomposite_huge_ceiling_is_always_within_exits_0():
    result = _run_on_tree(
        [
            "--viewport-recomposite",
            "--width",
            "256",
            "--height",
            "256",
            "--vp-layers",
            "2",
            "--vp-region-size",
            "32",
            "--frames",
            "1",
            "--ceiling-ms",
            "1000000000",
        ],
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 0, result.stderr
    assert payload["mode"] == "viewport-recomposite"
    assert payload["gated"] is True
    assert payload["within_ceiling"] is True
    assert payload["byte_exact"] is True
    assert payload["ceiling_ms"] == 1000000000.0


@pytest.mark.skipif(not _logic_available(), reason=_LOGIC_SKIP)
def test_viewport_recomposite_negative_ceiling_is_always_over_exits_1():
    result = _run_on_tree(
        [
            "--viewport-recomposite",
            "--width",
            "256",
            "--height",
            "256",
            "--vp-layers",
            "2",
            "--vp-region-size",
            "32",
            "--frames",
            "1",
            "--ceiling-ms",
            "-1",
        ],
    )
    payload = json.loads(result.stdout)
    assert result.returncode == 1, result.stderr
    assert payload["within_ceiling"] is False
    assert payload["ceiling_ms"] == -1.0


@pytest.mark.skipif(not _logic_available(), reason=_LOGIC_SKIP)
def test_viewport_recomposite_ceiling_resolves_from_constants_not_fallback():
    """No ``--ceiling-ms`` override -> the script must resolve the real
    ``VIEWPORT_RECOMPOSITE_CEILING_MS`` from ``logic/constants.py`` (C-08).
    This is the exact constant whose OLD fallback literal (3000) happened to
    equal the real shipped value -- the coincidence that made the missing-
    attribute case silently pass before this fix."""
    result = _run_on_tree(
        [
            "--viewport-recomposite",
            "--width",
            "256",
            "--height",
            "256",
            "--vp-layers",
            "2",
            "--vp-region-size",
            "32",
            "--frames",
            "1",
        ],
    )
    assert result.returncode in (0, 1), result.stderr
    payload = json.loads(result.stdout)
    assert payload["mode"] == "viewport-recomposite"
    assert payload["ceiling_ms"] == _real_constants_value(
        "VIEWPORT_RECOMPOSITE_CEILING_MS"
    )


# --------------------------------------------------------------------------- #
# C-08 regression: a logic.constants module that IS importable but is missing
# a required ceiling constant must fail LOUDLY (named, actionable, exit 2),
# never silently compute a verdict off a guessed fallback literal.
#
# Regression test for C-08 -- proven by reversion in the commit pass.
# --------------------------------------------------------------------------- #
_SHIM_ALL_REQUIRED_CONSTANTS = {
    "MAX_CANVAS_WIDTH": 7680,
    "MAX_CANVAS_HEIGHT": 4320,
    "TILE_SIZE": 64,
    "FRAME_BUDGET_MS": 16,
    "COMPOSITE_REGION_CEILING_MS": 200,
    "REALTIME_APPLY_CEILING_MS": 10,
    "MAX_SHARED_MEMBERS": 32,
    "OVERLAY_FRAME_CEILING_MS": 48,
    "COMPOSITE_FULL_CEILING_MS": 15000,
    "VIEWPORT_RECOMPOSITE_CEILING_MS": 3000,
}


def _write_constants_shim_missing(tmp_path, missing_name: str) -> str:
    """Build a doctored ``pixelart_creator.logic.constants`` package under
    ``tmp_path`` that is otherwise complete but missing exactly
    ``missing_name`` -- an importable module that has REGRESSED, distinct
    from the "package absent from PYTHONPATH" environment gap the script's
    ``except Exception`` fallback branch legitimately covers. Returns the
    shim root as a ``str`` suitable for a ``PYTHONPATH`` entry.

    NOTE ON INVOCATION SHAPE (load-bearing): this shim only shadows the real,
    editable-installed ``pixelart_creator`` when the target script is run as
    ``python scripts/perf_profile.py`` (``sys.path[0]`` becomes the
    ``scripts/`` directory, which holds no ``pixelart_creator``, so the
    PYTHONPATH-prepended shim is found first) -- exactly what ``run_script``
    does. A ``python -c`` invocation would NOT reproduce this: ``-c`` inserts
    the current working directory (the repo root, which itself contains the
    real ``pixelart_creator`` package) as ``sys.path[0]``, ahead of
    ``PYTHONPATH``, so the real module would win instead. Verified by hand
    before writing this fixture.
    """
    assert missing_name in _SHIM_ALL_REQUIRED_CONSTANTS
    pkg_root = tmp_path / "constants_shim"
    logic_dir = pkg_root / "pixelart_creator" / "logic"
    logic_dir.mkdir(parents=True)
    (pkg_root / "pixelart_creator" / "__init__.py").write_text("", encoding="utf-8")
    (logic_dir / "__init__.py").write_text("", encoding="utf-8")
    lines = [
        f"{name} = {value}"
        for name, value in _SHIM_ALL_REQUIRED_CONSTANTS.items()
        if name != missing_name
    ]
    lines.append(f"# {missing_name} intentionally OMITTED (C-08 regression shim).")
    (logic_dir / "constants.py").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(pkg_root)


@pytest.mark.parametrize(
    "mode_flag, missing_name",
    [
        pytest.param(
            "--viewport-recomposite",
            "VIEWPORT_RECOMPOSITE_CEILING_MS",
            id="viewport-recomposite",
        ),
        pytest.param("--full-frame", "COMPOSITE_FULL_CEILING_MS", id="full-frame"),
    ],
)
def test_missing_ceiling_constant_is_loud_not_silent(tmp_path, mode_flag, missing_name):
    """Regression test for C-08 -- proven by reversion in the commit pass.

    With the pre-fix ``getattr(_c, "<NAME>", <literal>)`` code, this exact
    scenario (module imports fine, one required ceiling constant absent)
    would have silently resolved to the hard-coded fallback and, for
    ``VIEWPORT_RECOMPOSITE_CEILING_MS`` specifically, produced the EXACT same
    number (3000) as the real constant -- a gate that looks healthy while
    the constants import is actually broken. The fixed script must instead
    exit 2 with a JSON ``error`` naming the missing constant, before
    argparse or any timing work ever runs.
    """
    shim_root = _write_constants_shim_missing(tmp_path, missing_name)
    result = run_script(
        SCRIPT,
        [mode_flag, "--width", "64", "--height", "64", "--frames", "1"],
        env={"PYTHONPATH": shim_root},
    )
    assert result.returncode == 2, (result.stdout, result.stderr)
    payload = json.loads(result.stdout)
    assert payload["error"] == "missing-constants"
    assert payload["missing"] == [missing_name]
    assert missing_name in result.stderr


# --------------------------------------------------------------------------- #
# --group-paint mode: CanvasScene.refresh_rect while painting inside layer
# groups. Run on the smallest canvas the mode accepts, one timed frame per case;
# the budget is rigged in each direction, so no outcome depends on the host.
# --------------------------------------------------------------------------- #
_GP_SMALL_CANVAS = [
    "--width",
    "513",
    "--height",
    "513",
    "--frames",
    "1",
]

_GP_STROKES_WITHOUT_GROUP = ("layer-pixels", "layer-mask")
_GP_STROKES_IN_GROUPS = (
    "inner-group-mask",
    "outer-group-mask",
    "layer-mask",
    "layer-pixels",
)

#: Every (shape, stroke, size, rect) the scenario is specified to measure: a
#: document with no group, one with nested groups, and the latter with sibling
#: groups; each stroke at three rectangle sizes, as a new and a repeated one.
_GP_EXPECTED_CASES = sorted(
    (shape, stroke, size, rect)
    for shape, strokes in (
        ("a", _GP_STROKES_WITHOUT_GROUP),
        ("b", _GP_STROKES_IN_GROUPS),
        ("c", _GP_STROKES_IN_GROUPS),
    )
    for stroke in strokes
    for size in (1, 64, 512)
    for rect in ("new", "repeated")
)

_GP_SKIP = (
    "PySide6 not importable in this test environment -- the group-paint mode "
    "genuinely cannot run here; SKIP states this rather than passing quietly "
    "(Directive 12)."
)

#: Seconds allowed to each of the two runs of the whole group-paint scenario,
#: the longest runs of this module. Below the 120 s per test that the CI's
#: ``--timeout`` sets, so that a hung run is reported by ``run_script``. It only
#: stops a hang: no frame budget and no assertion rests on it.
_GP_SCENARIO_TIMEOUT_S = 100


def _run_group_paint(args, **kwargs):
    return _run_on_tree(["--group-paint", *args], **kwargs)


def _group_paint_keys(payload):
    return sorted(
        (case["shape"], case["stroke"], case["size"], case["rect"])
        for case in payload["cases"]
    )


@pytest.mark.skipif(not _pyside6_available(), reason=_GP_SKIP)
def test_group_paint_runs_import_the_tree_under_test():
    """The same interpreter, environment and ``sys.path`` shape as a script run
    (the working directory popped off, as in ``_logic_available``) resolve the
    scene class to this tree's own file."""
    done = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.pop(0); "
            "import pixelart_creator.ui.canvas_scene as scene; "
            "print(scene.__file__)",
        ],
        cwd=str(REPO_ROOT),
        env={**os.environ, **_tree_under_test_env()},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    expected = REPO_ROOT / "pixelart_creator" / "ui" / "canvas_scene.py"
    assert Path(done.stdout.strip()).resolve() == expected.resolve()


@pytest.mark.skipif(not _pyside6_available(), reason=_GP_SKIP)
def test_group_paint_reports_every_case_once_and_exits_0_within_budget():
    result = _run_group_paint(
        [*_GP_SMALL_CANVAS, "--budget-ms", "1000000000"],
        timeout=_GP_SCENARIO_TIMEOUT_S,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert _group_paint_keys(payload) == _GP_EXPECTED_CASES
    assert set(payload) == {
        "mode",
        "budget_ms",
        "frames",
        "within_budget",
        "cases_over_budget",
        "cases",
        "scenario",
    }
    assert payload["mode"] == "group-paint"
    assert payload["budget_ms"] == 1000000000.0
    assert payload["frames"] == 1
    assert payload["within_budget"] is True
    assert payload["cases_over_budget"] == 0
    assert payload["scenario"]["width"] == 513
    assert payload["scenario"]["height"] == 513
    for case in payload["cases"]:
        assert set(case) == {
            "shape",
            "stroke",
            "size",
            "rect",
            "median_ms",
            "p95_ms",
            "budget_ms",
            "within_budget",
        }
        assert isinstance(case["median_ms"], float)
        assert isinstance(case["p95_ms"], float)
        assert case["budget_ms"] == 1000000000.0
        assert case["within_budget"] is True


@pytest.mark.skipif(not _pyside6_available(), reason=_GP_SKIP)
def test_group_paint_negative_budget_puts_every_case_over_and_exits_1():
    result = _run_group_paint(
        [*_GP_SMALL_CANVAS, "--budget-ms", "-1"],
        timeout=_GP_SCENARIO_TIMEOUT_S,
    )
    assert result.returncode == 1, result.stderr
    payload = json.loads(result.stdout)
    assert payload["within_budget"] is False
    assert payload["cases_over_budget"] == len(_GP_EXPECTED_CASES)
    assert [case["within_budget"] for case in payload["cases"]] == [False] * len(
        _GP_EXPECTED_CASES
    )


@pytest.mark.parametrize(
    "width, height, frames",
    [
        pytest.param("512", "513", "1", id="width-too-small"),
        pytest.param("513", "512", "1", id="height-too-small"),
        pytest.param("513", "513", "0", id="no-frames"),
    ],
)
def test_group_paint_invalid_geometry_exits_2(width, height, frames):
    """Refused before PySide6 is imported, so this needs no Qt."""
    result = _run_group_paint(
        ["--width", width, "--height", height, "--frames", frames]
    )
    assert result.returncode == 2, result.stderr
    assert json.loads(result.stdout) == {"error": "invalid-input"}


@pytest.mark.parametrize(
    "wrong, named",
    [
        pytest.param(["--no-such-flag"], "--no-such-flag", id="unknown-argument"),
        pytest.param(["--width", "abc"], "'abc'", id="width-not-a-number"),
        pytest.param(["--rect-sizes", "1.5"], "'1.5'", id="size-not-whole"),
        pytest.param(
            ["--rect-sizes"],
            "expected at least one argument",
            id="no-size-after-the-option",
        ),
    ],
)
def test_group_paint_wrong_argument_gets_the_usage_refusal(wrong, named):
    """The argument parser's own refusal: exit 2, the usage text and the
    offending value on stderr, and no report on stdout."""
    result = _run_group_paint([*_GP_SMALL_CANVAS, *wrong])
    assert result.returncode == 2, (result.stdout, result.stderr)
    assert result.stdout == ""
    assert "usage:" in result.stderr
    assert named in result.stderr


@pytest.mark.parametrize(
    "width, height, sizes",
    [
        pytest.param("9", "9", ["0"], id="zero"),
        pytest.param("9", "9", ["8", "-1"], id="negative-after-a-good-one"),
        pytest.param("9", "20", ["9"], id="as-wide-as-the-canvas"),
        pytest.param("20", "9", ["9"], id="as-high-as-the-canvas"),
        pytest.param("65", "200", ["1", "100"], id="one-of-two-does-not-fit"),
    ],
)
def test_group_paint_wrong_rectangle_size_exits_2(width, height, sizes):
    result = _run_group_paint(
        ["--width", width, "--height", height, "--frames", "1", "--rect-sizes", *sizes]
    )
    assert result.returncode == 2, (result.stdout, result.stderr)
    assert json.loads(result.stdout) == {"error": "invalid-input"}


# Runs the script with a stand-in for the scene's ``refresh_rect``. It records
# what the script hands over and which buffer of the document had just been
# written, then puts that buffer back, so that the next write shows again. It
# composites nothing, so a run is short.
_GP_SPY_DRIVER = """
import json
import runpy
import sys

import numpy as np

from pixelart_creator.ui import canvas_scene

log_path, form, script = sys.argv[1:4]
calls = []
scenes = []
real_init = canvas_scene.CanvasScene.__init__


def _buffers(nodes):
    for node in nodes:
        if node.mask is not None:
            yield node.mask
        if hasattr(node, "children"):
            yield from _buffers(node.children)
        else:
            yield node.buffer


def _init(self, document, *args, **kwargs):
    real_init(self, document, *args, **kwargs)
    buffers = list(_buffers(document.frames[0].layers))
    self.spied = (len(scenes), buffers, [b.data.copy() for b in buffers])
    scenes.append(self)


def _record(self, rect, written):
    scene, buffers, before = self.spied
    x, y = int(rect.x()), int(rect.y())
    w, h = int(rect.width()), int(rect.height())
    changed = [
        i for i, b in enumerate(buffers) if not np.array_equal(b.data, before[i])
    ]
    exact = False
    if len(changed) == 1:
        differs = np.any(buffers[changed[0]].data != before[changed[0]], axis=-1)
        inside = differs[y : y + h, x : x + w]
        exact = bool(inside.all()) and int(differs.sum()) == w * h
    calls.append(
        {
            "scene": scene,
            "size": [w, h],
            "given": written is not None,
            "handed": [i for i, b in enumerate(buffers) if b is written],
            "changed": changed,
            "whole_rect_written": exact,
        }
    )
    for i in changed:
        buffers[i].data[:] = before[i]


def _takes_buffer(self, rect, written=None):
    _record(self, rect, written)


def _takes_rectangle_only(self, rect):
    _record(self, rect, None)


canvas_scene.CanvasScene.__init__ = _init
canvas_scene.CanvasScene.refresh_rect = {
    "buffer": _takes_buffer,
    "rectangle-only": _takes_rectangle_only,
}[form]
sys.argv = [script, *sys.argv[4:]]
try:
    runpy.run_path(script, run_name="__main__")
finally:
    with open(log_path, "w", encoding="utf-8") as handle:
        json.dump({"scene_file": canvas_scene.__file__, "calls": calls}, handle)
"""

#: One buffer per stroke of each document shape.
_GP_STROKE_BUFFERS = len(_GP_STROKES_WITHOUT_GROUP) + 2 * len(_GP_STROKES_IN_GROUPS)


def _run_spied(tmp_path, form, canvas, extra):
    """Run group-paint on a square canvas with the stand-in scene method.

    Returns the script's report and the calls it made to the stand-in.
    """
    driver = tmp_path / "spied_scene.py"
    driver.write_text(_GP_SPY_DRIVER, encoding="utf-8")
    log = tmp_path / "calls.json"
    result = run_script(
        str(driver),  # an absolute path, so not looked up under ``scripts/``
        [str(log), form, str(SCRIPTS_DIR / SCRIPT), "--group-paint"]
        + ["--width", canvas, "--height", canvas, "--frames", "1"]
        + ["--budget-ms", "1000000000", *extra],
        env=_tree_under_test_env(),
        timeout=_GP_SCENARIO_TIMEOUT_S,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    seen = json.loads(log.read_text(encoding="utf-8"))
    expected = REPO_ROOT / "pixelart_creator" / "ui" / "canvas_scene.py"
    assert Path(seen["scene_file"]).resolve() == expected.resolve()
    return json.loads(result.stdout), seen["calls"]


def _cases_for_sizes(sizes):
    """Every case of the scenario once, at each of ``sizes``."""
    return sorted(
        (shape, stroke, size, rect)
        for shape, stroke, one, rect in _GP_EXPECTED_CASES
        if one == 1
        for size in sizes
    )


@pytest.mark.parametrize(
    "canvas, option, sizes",
    [
        pytest.param("513", [], [1, 64, 512], id="without-the-option"),
        pytest.param("9", ["--rect-sizes", "8", "3", "8"], [8, 3], id="sizes-given"),
    ],
)
def test_group_paint_hands_over_the_written_buffer_at_the_sizes_asked(
    tmp_path, canvas, option, sizes
):
    """A size given twice is measured once, in the order given."""
    payload, calls = _run_spied(tmp_path, "buffer", canvas, option)
    assert payload["scenario"]["rect_sizes"] == sizes
    assert _group_paint_keys(payload) == _cases_for_sizes(sizes)
    assert payload["scenario"]["buffer_named"] is True
    assert len(calls) >= len(payload["cases"])
    assert {tuple(call["size"]) for call in calls} == {(size, size) for size in sizes}
    for call in calls:
        assert call["whole_rect_written"], call
        assert call["handed"] == call["changed"], call
    handed = {(call["scene"], *call["handed"]) for call in calls}
    assert len(handed) == _GP_STROKE_BUFFERS


def test_group_paint_still_times_a_scene_that_takes_a_rectangle_only(tmp_path):
    payload, calls = _run_spied(
        tmp_path, "rectangle-only", "9", ["--rect-sizes", "8", "3"]
    )
    assert payload["scenario"]["buffer_named"] is False
    assert _group_paint_keys(payload) == _cases_for_sizes([8, 3])
    for case in payload["cases"]:
        assert isinstance(case["median_ms"], float)
        assert isinstance(case["p95_ms"], float)
    assert len(calls) >= len(payload["cases"])
    for call in calls:
        assert call["given"] is False, call
        assert call["whole_rect_written"], call
