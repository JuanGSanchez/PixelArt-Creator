"""CI-matrix SHAPE test for the ``quality-gate``, macOS and ``integration`` jobs
(remediation register; a later change extended it to ``integration``, decision
batch 2026-08-16; brought to the post-revert flat-matrix truth by the
hosted-runner revert that landed as d7daaa3; brought to the event-conditional
``setup``-job truth by the trigger-scoping change of 2026-09-01, PR #39; brought
to the two-part macOS truth when the macOS suite stopped fitting the job time
limit).

Placed under ``testing/suites/deploy/`` (moved from ``tests/deploy/`` on
2026-08-30, see ADR-0065) -- an owned surface (ADR-0043 §1 covers
the pipeline vehicles this agent runs; ``.github/workflows/ci.yml`` itself is
this agent's surface too) -- but deliberately **NOT**
``@pytest.mark.integration``, same ruling and precedent as
``test_packaging_artifacts.py`` and ``test_run_ci_router.py`` already in this
directory: no Docker, no Nginx, no network. It belongs in the default gate.
Most of it is a read-only YAML parse; the cases that judge what a macOS step
DOES run that step's own shell body under bash, in a throwaway folder, with
``pytest`` replaced by a shell function, as ``test_installer_temp_root.py`` does
for the installer workflow's steps.

WHY THIS TEST EXISTS: ``ci.yml``'s cross-OS ``quality-gate`` matrix and its
dedicated ``integration`` job are the two surfaces most likely to drift
silently -- a matrix that narrows (a future edit drops a leg), widens
(someone adds a leg without updating this table), or is reshaped (flat
``matrix.os`` collapsed back into a per-leg ``include:`` block, or vice
versa) should be REPORTED BY THE SUITE, not discovered later by manual audit
of the workflow file. Likewise a silent repoint of ``integration``'s
``runs-on`` (hosted <-> self-hosted, or to a different hosted OS) or a
dropped test root from its ``pytest -m integration`` invocation.

CURRENT SHAPE: every job runs on PLAIN HOSTED GitHub runners. The
``quality-gate`` matrix is computed by a dedicated ``setup`` job: the full 3-OS
list (``ubuntu-latest``, ``windows-latest``, ``macos-latest``) on
``pull_request``, and a single ``windows-latest`` leg on every other trigger
(post-merge ``push``, ``workflow_dispatch``), where nothing is
required-check-gated. The two installer and constraints jobs live in their own
workflow files and are not asserted on here.

On a pull request the macOS work is THREE jobs:

* the ``macos-latest`` leg of ``quality-gate``, shown as ``macOS gates and tests
  (part 1 of 2)``, which keeps every step of the leg and runs every other test
  module;
* ``macos-tests-part-2``, which runs the other modules after checking that no
  test is left out of both parts or run in both;
* ``macos-result``, a short job that carries the required name
  ``quality-gate (macos-latest)``, needs both, runs ``always()`` and passes only
  when both ended in success.

``main``'s ruleset requires ``quality-gate (ubuntu-latest)``,
``quality-gate (windows-latest)``, ``quality-gate (macos-latest)`` and
``integration (ubuntu-latest)`` BY EXACT STRING with no bypass, and a required
check that is skipped counts as passed. So the load-bearing assertions are that
each of those four names is produced by exactly one job on a pull request, that
no other trigger produces the macOS name at all, and that the job carrying it
cannot be skipped or pass while either half failed.

A static parse cannot ask GitHub to evaluate an expression. Expressions are
evaluated with ``scripts/run_ci_locally.py``'s evaluator, which implements
GitHub's documented semantics as this repository understands them; how GitHub
names and schedules these jobs is verified only by a real run.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from .conftest import REPO_ROOT
from .test_installer_temp_root import _find_bash

CI_YAML = REPO_ROOT / ".github" / "workflows" / "ci.yml"

# EXPECTATION TABLE (re-pointed 2026-09-01 to the setup job's emitted
# lists) -- the quality-gate matrix's CURRENT truth, named explicitly so any
# silent narrowing OR widening is caught here.
#
# *** WHEN THE SETUP JOB'S EMITTED LISTS CHANGE, THESE CONSTANTS MUST BE
# *** UPDATED IN THE SAME COMMIT THAT CHANGES ci.yml's `setup` job -- that is
# *** the entire point of asserting against a named constant instead of a
# *** bare leg count: a maintainer who forgets leaves a RED test, not a green
# *** one that quietly stopped meaning anything. The matrix itself
# *** (`quality-gate.strategy.matrix.os`) is now the unresolved expression
# *** `${{ fromJSON(needs.setup.outputs.os) }}` and can no longer be read
# *** directly by a static parse -- these constants describe what that
# *** expression resolves to at runtime, read instead from the `setup` job's
# *** own `run:` script (see `_extract_setup_os_lists` below).
EXPECTED_QUALITY_GATE_OS_LIST_PULL_REQUEST = [
    "ubuntu-latest",
    "windows-latest",
    "macos-latest",
]
EXPECTED_QUALITY_GATE_OS_LIST_OTHER_TRIGGERS = ["windows-latest"]

# The per-leg ``timeout`` field the old ``include:``-shaped table used to
# carry no longer exists (the flat matrix has no per-leg key to hang it on);
# its replacement is this ONE job-level wall-clock cap, asserted separately
# below so that coverage is not silently lost in the revert. The job that runs
# the second macOS part carries the same cap.
EXPECTED_QUALITY_GATE_JOB_TIMEOUT_MINUTES = 150

#: The check names ``main``'s ruleset requires, by exact string.
REQUIRED_CHECK_NAMES = (
    "quality-gate (ubuntu-latest)",
    "quality-gate (windows-latest)",
    "quality-gate (macos-latest)",
    "integration (ubuntu-latest)",
)
MACOS_REQUIRED_NAME = "quality-gate (macos-latest)"
MACOS_PART_1_NAME = "macOS gates and tests (part 1 of 2)"
MACOS_PART_2_NAME = "macOS tests (part 2 of 2)"
#: Every trigger of the workflow that is not ``pull_request``.
OTHER_EVENTS = ("push", "workflow_dispatch")

PART_2_JOB = "macos-tests-part-2"
RESULT_JOB = "macos-result"
TEST_STEP = "Tests (pytest, headless, parallel, with coverage XML)"
PART_2_TEST_STEP = TEST_STEP + ", part 2 of 2"
COMPLETENESS_STEP = "The two macOS parts hold every test exactly once"
MARKERS = "not slow and not gpu and not cloud_live and not assistant_live"
MARKER_EXPRESSION = MARKERS + " and not integration"
#: Every result of a needed job that GitHub can report.
JOB_RESULTS = ("success", "failure", "cancelled", "skipped")


def _load_ci_yaml() -> dict:
    return yaml.safe_load(CI_YAML.read_text(encoding="utf-8"))


def _load_runner() -> Any:
    """``scripts/run_ci_locally.py`` as a module, for its expression evaluator."""
    module = sys.modules.get("run_ci_locally")
    if module is not None:
        return module
    spec = importlib.util.spec_from_file_location(
        "run_ci_locally", REPO_ROOT / "scripts" / "run_ci_locally.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["run_ci_locally"] = module
    spec.loader.exec_module(module)
    return module


def _extract_setup_os_lists(run_script: str) -> tuple[list, list]:
    """Parse the two ``echo 'os=[...]'`` JSON list literals out of the
    ``setup`` job's ``run:`` shell script and return them
    ``(pull_request_branch_list, else_branch_list)``, IN SOURCE ORDER --
    the script's own ``if [[ ... == "pull_request" ]]; then ... else ...
    fi`` shape means the first literal encountered is always the
    ``pull_request`` branch and the second is always the fallback branch.

    A static parse cannot ask GitHub Actions to *evaluate* this script --
    only a real run can -- so this is deliberately a source-level regex
    extraction of the two JSON literals the script echoes verbatim, not a
    shell interpreter. If the script's shape changes so that this no longer
    finds exactly two ``os=[...]`` literals, that is itself a shape change
    this test must catch, not silently work around.
    """
    matches = re.findall(r"os=(\[[^\]]*\])", run_script)
    assert len(matches) == 2, (
        f"expected exactly 2 `os=[...]` echo literals in the setup job's "
        f"run script (one per branch of the event_name check), found "
        f"{len(matches)}: {matches}. The setup job's shape has changed -- "
        "update this parser (and the EXPECTED_QUALITY_GATE_OS_LIST_* "
        "constants) in the SAME commit."
    )
    return json.loads(matches[0]), json.loads(matches[1])


def _render_name(template: str, event: str, os_value: str) -> str:
    """A job's ``name:`` as GitHub would show it for one event and matrix leg."""

    def formatted(match: re.Match) -> str:
        return "'" + match.group(1) + os_value + match.group(2) + "'"

    text = re.sub(
        r"format\('([^'{}]*)\{0\}([^'{}]*)', matrix\.os\)",
        formatted,
        " ".join(str(template).split()),
    )
    context = {"github": {"event_name": event}, "matrix": {"os": os_value}}
    return _load_runner().resolve_string(text, context)


def _check_names(doc: dict, event: str) -> list[tuple[str, str, bool]]:
    """``(check name, job id, the job runs)`` for every job and leg of ``event``."""
    setup_step = next(s for s in doc["jobs"]["setup"]["steps"] if "run" in s)
    on_pull_request, otherwise = _extract_setup_os_lists(setup_step["run"])
    os_list = on_pull_request if event == "pull_request" else otherwise
    runner = _load_runner()
    found = []
    for job_id, job in doc["jobs"].items():
        condition = job.get("if")
        runs = condition is None or runner.eval_condition(
            condition, {"github": {"event_name": event}}
        )
        legs = os_list if "matrix" in job.get("strategy", {}) else [""]
        for os_value in legs:
            name = _render_name(job.get("name", job_id), event, os_value)
            found.append((name, job_id, runs))
    return found


def required_name_problems(doc: dict) -> list[str]:
    """What is wrong with who produces the required check names."""
    problems = []
    produced = _check_names(doc, "pull_request")
    for required in REQUIRED_CHECK_NAMES:
        by = [job_id for name, job_id, runs in produced if name == required and runs]
        if len(by) != 1:
            problems.append(
                f"{required!r} is produced by {len(by)} jobs on a pull_request "
                f"({by}), not exactly one"
            )
    for event in OTHER_EVENTS:
        by = [
            j for name, j, _ in _check_names(doc, event) if name == MACOS_REQUIRED_NAME
        ]
        if by:
            problems.append(
                f"{MACOS_REQUIRED_NAME!r} is named by {by} on {event}, where a "
                "skipped job would count as a passed required check"
            )
    return problems


def result_job_problems(doc: dict) -> list[str]:
    """What is wrong with the job that reports the macOS required check."""
    job = doc["jobs"].get(RESULT_JOB)
    if job is None:
        return [f"there is no job {RESULT_JOB!r}"]
    problems = []
    condition = " ".join(str(job.get("if")).split())
    expected = "${{ always() && github.event_name == 'pull_request' }}"
    if condition != expected:
        problems.append(f"{RESULT_JOB}: if is {condition!r}, not {expected!r}")
    needs = job.get("needs") or []
    needs = [needs] if isinstance(needs, str) else list(needs)
    if sorted(needs) != sorted(["quality-gate", PART_2_JOB]):
        problems.append(f"{RESULT_JOB}: needs is {needs!r}, not both macOS parts")
    if job.get("timeout-minutes") != EXPECTED_QUALITY_GATE_JOB_TIMEOUT_MINUTES:
        problems.append(f"{RESULT_JOB}: does not keep the job time limit")
    if "continue-on-error" in job or any(
        "continue-on-error" in s for s in job["steps"]
    ):
        problems.append(f"{RESULT_JOB}: sets continue-on-error")
    steps = job.get("steps") or []
    if len(steps) != 1 or "if" in steps[0]:
        problems.append(f"{RESULT_JOB}: must hold one unconditional step")
    elif steps[0].get("env") != {
        "QUALITY_GATE_RESULT": "${{ needs.quality-gate.result }}",
        "PART_2_RESULT": "${{ needs." + PART_2_JOB + ".result }}",
    }:
        problems.append(f"{RESULT_JOB}: the step does not read both results")
    return problems


def _step(doc: dict, job_id: str, name: str) -> dict:
    found = [s for s in doc["jobs"][job_id]["steps"] if s.get("name") == name]
    assert len(found) == 1, f"job {job_id!r} holds {len(found)} steps named {name!r}"
    return found[0]


def _selection_block(script: str) -> str:
    """The ``select_modules`` function of a step body, heredoc included."""
    found = re.search(r"^select_modules\(\) \{\n.*?^\}$", script, re.M | re.S)
    assert found is not None, "the step body defines no select_modules function"
    return found.group(0)


def test_quality_gate_matrix_is_driven_by_setup_job_output():
    """``quality-gate`` must still ``needs: setup`` and read its matrix from
    ``setup``'s output rather than a hard-coded list -- this is what catches
    a future edit that silently re-pins the matrix back to a single literal
    platform (or drops the ``setup`` dependency entirely), since such an edit
    would otherwise sail past a test that only checked the resolved OS
    lists."""
    data = _load_ci_yaml()
    quality_gate = data["jobs"]["quality-gate"]

    needs = quality_gate["needs"]
    needs_list = [needs] if isinstance(needs, str) else list(needs)
    assert "setup" in needs_list, (
        f"quality-gate.needs no longer includes 'setup' (observed: "
        f"{needs!r}) -- if the matrix source was deliberately changed, "
        "update this test in the SAME commit."
    )

    observed_matrix_os = quality_gate["strategy"]["matrix"]["os"]
    assert observed_matrix_os == "${{ fromJSON(needs.setup.outputs.os) }}", (
        f"quality-gate's matrix.os is no longer driven by the setup job's "
        f"output -- observed {observed_matrix_os!r}. This is exactly the "
        "silent narrowing/widening this test exists to catch: a matrix "
        "reshaped back to a hard-coded list would not be flagged by any "
        "other assertion in this file. If deliberate, update this test in "
        "the SAME commit."
    )


def test_setup_job_emits_full_matrix_on_pull_request_and_single_leg_otherwise():
    """The property the old literal-matrix table protected has MOVED into
    the ``setup`` job's ``run:`` script, not disappeared: assert the two
    exact OS lists it emits, IN ORDER, against the named constants above --
    a silent narrowing (dropping a leg from the ``pull_request`` branch, which
    would leave one of ``main``'s required checks permanently PENDING), a
    silent widening (adding an unplanned leg to the fallback branch, re-
    inflating post-merge CI cost), or a reorder/rename is caught here even
    when a leg COUNT happens to stay the same."""
    data = _load_ci_yaml()
    steps = data["jobs"]["setup"]["steps"]
    run_step = next(step for step in steps if "run" in step)
    pull_request_list, other_list = _extract_setup_os_lists(run_step["run"])

    assert pull_request_list == EXPECTED_QUALITY_GATE_OS_LIST_PULL_REQUEST, (
        f"setup job's pull_request-branch OS list is now {pull_request_list} "
        f"-- EXPECTED_QUALITY_GATE_OS_LIST_PULL_REQUEST in this test still "
        f"declares {EXPECTED_QUALITY_GATE_OS_LIST_PULL_REQUEST}. If this was "
        "deliberate, update the constant in this test in the SAME commit "
        "that changed ci.yml -- and note that shrinking this list below the "
        "three OS names main's ruleset requires would leave a required "
        "check permanently PENDING on every future pull request."
    )
    assert other_list == EXPECTED_QUALITY_GATE_OS_LIST_OTHER_TRIGGERS, (
        f"setup job's fallback-branch OS list is now {other_list} -- "
        f"EXPECTED_QUALITY_GATE_OS_LIST_OTHER_TRIGGERS in this test still "
        f"declares {EXPECTED_QUALITY_GATE_OS_LIST_OTHER_TRIGGERS}. If this "
        "was deliberate, update the constant in this test in the SAME "
        "commit that changed ci.yml."
    )


def test_quality_gate_strategy_fail_fast_and_job_timeout():
    """Two independent shape facts kept in one test so the table stays at
    six tests (the number this file has carried since it was first written), not because
    they are conceptually the same check:

    - fail-fast: false is load-bearing (ci.yml's own comment: a genuine
      platform-specific regression on one leg must not cancel the others) --
      a silent flip to true would be a real behaviour change this suite
      should catch, not just the leg table.
    - timeout-minutes is the job-level wall-clock cap that REPLACED the old
      per-leg ``timeout`` field EXPECTED_QUALITY_GATE_LEGS used to carry
      (the flat ``matrix.os`` shape has no per-leg key left to hang a
      per-leg timeout on). Without this assertion a silent widening or
      narrowing of the single job-level cap would go uncaught by this suite
      entirely -- exactly the kind of coverage the revert could otherwise
      have silently dropped."""
    data = _load_ci_yaml()
    assert data["jobs"]["quality-gate"]["strategy"]["fail-fast"] is False
    assert (
        data["jobs"]["quality-gate"]["timeout-minutes"]
        == EXPECTED_QUALITY_GATE_JOB_TIMEOUT_MINUTES
    )


def test_quality_gate_and_integration_name_templates_render_pinned_check_names():
    """THE LOAD-BEARING TEST IN THIS FILE. ``main``'s branch-protection
    ruleset requires ``quality-gate (ubuntu-latest)``,
    ``quality-gate (windows-latest)``, ``quality-gate (macos-latest)`` and
    ``integration (ubuntu-latest)`` BY EXACT STRING, with NO bypass -- a
    rename of a job's ``name:`` template, or a change to how
    ``${{ matrix.os }}`` is substituted into it, would silently block every
    future pull request from merging forever (the PR that fixed the naming
    would itself be unable to merge). The Linux and Windows names are matrix
    legs of ``quality-gate``; the macOS leg carries the name of its part, and
    the required macOS name belongs to ``macos-result``."""
    data = _load_ci_yaml()

    template = data["jobs"]["quality-gate"]["name"]
    rendered = {
        os_value: _render_name(template, "pull_request", os_value)
        for os_value in EXPECTED_QUALITY_GATE_OS_LIST_PULL_REQUEST
    }
    assert rendered == {
        "ubuntu-latest": "quality-gate (ubuntu-latest)",
        "windows-latest": "quality-gate (windows-latest)",
        "macos-latest": MACOS_PART_1_NAME,
    }
    assert _render_name(template, "push", "windows-latest") == (
        "quality-gate (windows-latest)"
    )
    assert data["jobs"][PART_2_JOB]["name"] == MACOS_PART_2_NAME
    result_name = data["jobs"][RESULT_JOB]["name"]
    assert _render_name(result_name, "pull_request", "") == MACOS_REQUIRED_NAME

    integration_name = data["jobs"]["integration"]["name"]
    assert integration_name == "integration (ubuntu-latest)", (
        f"integration job's name is now {integration_name!r}, not the "
        "'integration (ubuntu-latest)' string main's ruleset requires with "
        "no bypass. If deliberate, this is a ruleset change too, not just a "
        "test update."
    )


def test_each_required_check_name_is_produced_by_exactly_one_job():
    assert required_name_problems(_load_ci_yaml()) == []


def test_the_macos_required_check_needs_both_parts_and_always_runs():
    assert result_job_problems(_load_ci_yaml()) == []


def _drop_always(doc: dict) -> None:
    doc["jobs"][RESULT_JOB]["if"] = "${{ github.event_name == 'pull_request' }}"


def _drop_part_2_from_needs(doc: dict) -> None:
    doc["jobs"][RESULT_JOB]["needs"] = ["quality-gate"]


def _drop_part_1_from_needs(doc: dict) -> None:
    doc["jobs"][RESULT_JOB]["needs"] = [PART_2_JOB]


def _continue_on_error(doc: dict) -> None:
    doc["jobs"][RESULT_JOB]["continue-on-error"] = True


def _part_2_result_not_read(doc: dict) -> None:
    doc["jobs"][RESULT_JOB]["steps"][0]["env"]["PART_2_RESULT"] = "success"


def _drop_the_time_limit(doc: dict) -> None:
    del doc["jobs"][RESULT_JOB]["timeout-minutes"]


@pytest.mark.parametrize(
    "plant",
    [
        _drop_always,
        _drop_part_2_from_needs,
        _drop_part_1_from_needs,
        _continue_on_error,
        _part_2_result_not_read,
        _drop_the_time_limit,
    ],
    ids=lambda f: f.__name__.lstrip("_"),
)
def test_a_macos_check_that_could_pass_wrongly_is_reported(plant):
    doc = copy.deepcopy(_load_ci_yaml())
    plant(doc)
    assert result_job_problems(doc) != []


def _leg_takes_the_required_name_back(doc: dict) -> None:
    doc["jobs"]["quality-gate"]["name"] = "quality-gate (${{ matrix.os }})"


def _result_job_named_on_every_event(doc: dict) -> None:
    doc["jobs"][RESULT_JOB]["name"] = MACOS_REQUIRED_NAME


def _result_job_removed(doc: dict) -> None:
    del doc["jobs"][RESULT_JOB]


@pytest.mark.parametrize(
    "plant",
    [
        _leg_takes_the_required_name_back,
        _result_job_named_on_every_event,
        _result_job_removed,
    ],
    ids=lambda f: f.__name__.lstrip("_"),
)
def test_a_required_name_without_exactly_one_producer_is_reported(plant):
    doc = copy.deepcopy(_load_ci_yaml())
    plant(doc)
    assert required_name_problems(doc) != []


def test_only_the_macos_leg_is_given_a_part_number():
    """The Linux and Windows legs pass no module to pytest: the whole suite."""
    value = _step(_load_ci_yaml(), "quality-gate", TEST_STEP)["env"]["MACOS_TEST_PART"]
    runner = _load_runner()
    parts = {
        os_value: runner.resolve_string(value, {"matrix": {"os": os_value}})
        for os_value in EXPECTED_QUALITY_GATE_OS_LIST_PULL_REQUEST
    }
    assert parts == {"ubuntu-latest": "", "windows-latest": "", "macos-latest": "1"}


def test_the_part_2_job_repeats_the_macos_leg():
    data = _load_ci_yaml()
    leg = data["jobs"]["quality-gate"]
    part_2 = data["jobs"][PART_2_JOB]

    assert part_2["if"] == "${{ github.event_name == 'pull_request' }}"
    assert part_2["runs-on"] == "macos-latest"
    assert part_2["timeout-minutes"] == EXPECTED_QUALITY_GATE_JOB_TIMEOUT_MINUTES
    assert part_2["defaults"] == leg["defaults"]
    assert "continue-on-error" not in part_2
    assert not any("continue-on-error" in step for step in part_2["steps"])

    for name in (
        "Checkout",
        "Set up Python (pinned via .python-version)",
        "Install project (runtime + dev) from manifest",
    ):
        mine = _step(data, PART_2_JOB, name)
        theirs = _step(data, "quality-gate", name)
        for key in ("uses", "with", "run"):
            assert mine.get(key) == theirs.get(key), (name, key)
    assert _step(data, PART_2_JOB, "Checkout")["with"] == {"fetch-depth": 0}

    leg_tests = _step(data, "quality-gate", TEST_STEP)
    part_tests = _step(data, PART_2_JOB, PART_2_TEST_STEP)
    assert part_tests["run"] == leg_tests["run"]
    assert part_tests["env"] == {**leg_tests["env"], "MACOS_TEST_PART": "2"}
    assert "if" not in part_tests

    names = [step.get("name") for step in part_2["steps"]]
    assert names.index(COMPLETENESS_STEP) < names.index(PART_2_TEST_STEP)


def test_the_two_parts_use_one_selection_and_one_marker_expression():
    data = _load_ci_yaml()
    tests = _step(data, "quality-gate", TEST_STEP)["run"]
    check = _step(data, PART_2_JOB, COMPLETENESS_STEP)["run"]

    assert _selection_block(check) == _selection_block(tests)
    for script in (tests, check):
        assert re.findall(r' -m "([^"]*)"', script) == [MARKER_EXPRESSION]
        for narrowing in (" -k ", "--deselect", "--ignore", "||  true", "|| true"):
            assert narrowing not in script
    assert "pytest -v -n auto -m" in tests


def test_the_macos_shell_needs_nothing_newer_than_bash_3_2():
    data = _load_ci_yaml()
    for job_id in ("quality-gate", PART_2_JOB):
        for step in data["jobs"][job_id]["steps"]:
            found = re.search(
                r"\b(mapfile|readarray|declare -A|local -n)\b|\$\{\w+(,,|\^\^)",
                str(step.get("run", "")),
            )
            assert found is None, (job_id, step.get("name"), found)


# --------------------------------------------------------------------------- #
# Running the macOS steps' own bodies
# --------------------------------------------------------------------------- #
#: The throwaway project's modules, in the order the selection sorts them.
SAMPLE_MODULES = (
    "a/sub/test_two.py",
    "a/test_one.py",
    "a/test_three.py",
    "b/tests/test_four.py",
    "b/tests/test_five.py",
)
#: ``b/tests/test_five.py`` sorts before ``test_four.py``.
SORTED_MODULES = tuple(sorted(SAMPLE_MODULES))


def _project(tmp_path: Path, modules: tuple[str, ...]) -> Path:
    project = tmp_path / "project"
    (project / "a").mkdir(parents=True)
    (project / "b" / "tests").mkdir(parents=True)
    (project / "pyproject.toml").write_bytes(
        b'[tool.pytest.ini_options]\ntestpaths = ["a", "b/tests"]\n'
    )
    (project / "a" / "helper.py").write_bytes(b"")
    for module in modules:
        target = project / module
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"")
    return project


def _run_bash(
    tmp_path: Path, project: Path, script: str, env_extra: dict[str, str]
) -> subprocess.CompletedProcess:
    """Run ``script`` as GitHub runs ``shell: bash``, with ``python`` on PATH."""
    bash, looked = _find_bash()
    if bash is None:
        pytest.fail("no usable bash found: " + "; ".join(looked), pytrace=False)
    body = tmp_path / "step.sh"
    body.write_bytes(script.encode("utf-8"))
    env = dict(os.environ)
    env.pop("GITHUB_ACTIONS", None)
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    env["CI_TEMP_ROOT"] = tmp_path.as_posix()
    env.update(env_extra)
    return subprocess.run(
        [bash, "--noprofile", "--norc", "-eo", "pipefail", body.as_posix()],
        cwd=str(project),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        check=False,
    )


#: ``pytest`` for the test step: it records the modules it is given and runs
#: nothing. The record exists, possibly empty, exactly when it was called.
_RECORDING_PYTEST = """\
pytest() {
  local argument
  for argument in "$@"; do
    case "${argument}" in *.py) echo "${argument}" ;; esac
  done > "${STUB_ARGS}"
}
"""


def _modules_passed(
    tmp_path: Path, env_extra: dict[str, str], modules: tuple[str, ...] = SAMPLE_MODULES
) -> tuple[subprocess.CompletedProcess, list[str] | None]:
    """Run the test step; return it and the modules pytest got (None: not run)."""
    script = _step(_load_ci_yaml(), "quality-gate", TEST_STEP)["run"]
    recorded = tmp_path / "args.txt"
    done = _run_bash(
        tmp_path,
        _project(tmp_path, modules),
        _RECORDING_PYTEST + script,
        {"STUB_ARGS": recorded.as_posix(), **env_extra},
    )
    if not recorded.is_file():
        return done, None
    return done, recorded.read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize(
    ("env_extra", "expected"),
    [
        ({"MACOS_TEST_PART": "", "GITHUB_ACTIONS": "true"}, []),
        ({"MACOS_TEST_PART": "1"}, []),
        (
            {"MACOS_TEST_PART": "1", "GITHUB_ACTIONS": "true"},
            list(SORTED_MODULES[0::2]),
        ),
        (
            {"MACOS_TEST_PART": "2", "GITHUB_ACTIONS": "true"},
            list(SORTED_MODULES[1::2]),
        ),
    ],
    ids=["linux-or-windows-leg", "local-run", "part-1", "part-2"],
)
def test_the_test_step_passes_pytest_the_modules_of_its_part(
    tmp_path, env_extra, expected
):
    done, passed = _modules_passed(tmp_path, env_extra)
    assert done.returncode == 0, done.stdout + done.stderr
    assert passed == expected


def test_an_empty_part_fails_and_never_runs_another_selection(tmp_path):
    env_extra = {"MACOS_TEST_PART": "2", "GITHUB_ACTIONS": "true"}
    done, passed = _modules_passed(tmp_path, env_extra, ("a/test_one.py",))
    assert done.returncode == 1, done.stdout + done.stderr
    assert passed is None, "pytest ran although the part held no module"
    assert "no test module selected for part 2" in done.stdout


#: ``pytest`` for the completeness step: one test id per module it is given,
#: and the prepared list of the whole suite when it is given none.
_COLLECTING_PYTEST = """\
pytest() {
  local argument given=0
  for argument in "$@"; do
    case "${argument}" in
      *.py) printf '%s::test_case\\n' "${argument}"; given=1 ;;
    esac
  done
  if [[ "${given}" -eq 0 ]]; then
    cat "${STUB_WHOLE}"
  elif [[ -n "${STUB_IN_EVERY_PART:-}" ]]; then
    printf '%s\\n' "${STUB_IN_EVERY_PART}"
  fi
}
"""


def _completeness(
    tmp_path: Path,
    whole_extra: tuple[str, ...] = (),
    in_every_part: str = "",
    script_edit: tuple[str, str] | None = None,
) -> subprocess.CompletedProcess:
    script = _step(_load_ci_yaml(), PART_2_JOB, COMPLETENESS_STEP)["run"]
    if script_edit is not None:
        old, new = script_edit
        assert script.count(old) == 1, old
        script = script.replace(old, new)
    whole = tmp_path / "whole.txt"
    ids = [f"{module}::test_case" for module in SORTED_MODULES] + list(whole_extra)
    whole.write_bytes("".join(line + "\n" for line in ids).encode("utf-8"))
    return _run_bash(
        tmp_path,
        _project(tmp_path, SAMPLE_MODULES),
        _COLLECTING_PYTEST + script,
        {"STUB_WHOLE": whole.as_posix(), "STUB_IN_EVERY_PART": in_every_part},
    )


def test_the_completeness_step_accepts_two_parts_that_make_the_whole(tmp_path):
    done = _completeness(tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "whole suite 5, part 1 3, part 2 2" in done.stdout


def test_a_module_taken_out_of_a_part_fails_the_completeness_step(tmp_path):
    taken = (
        'select_modules "${PART}" > "${CHECK_DIR}/modules-${PART}.txt"',
        'select_modules "${PART}" | sed \'$d\' > "${CHECK_DIR}/modules-${PART}.txt"',
    )
    done = _completeness(tmp_path, script_edit=taken)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "in neither part: 2" in done.stdout


def test_a_test_in_neither_part_fails_the_completeness_step(tmp_path):
    done = _completeness(tmp_path, whole_extra=("a/test_other.py::test_case",))
    assert done.returncode == 1, done.stdout + done.stderr
    assert "in neither part: 1" in done.stdout


def test_a_test_in_both_parts_fails_the_completeness_step(tmp_path):
    shared = "a/test_shared.py::test_case"
    done = _completeness(tmp_path, whole_extra=(shared,), in_every_part=shared)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "in both parts: 1" in done.stdout


@pytest.mark.parametrize("part_2", JOB_RESULTS)
@pytest.mark.parametrize("part_1", JOB_RESULTS)
def test_the_macos_check_passes_only_when_both_parts_succeeded(
    tmp_path, part_1, part_2
):
    script = _load_ci_yaml()["jobs"][RESULT_JOB]["steps"][0]["run"]
    done = _run_bash(
        tmp_path,
        tmp_path,
        script,
        {"QUALITY_GATE_RESULT": part_1, "PART_2_RESULT": part_2},
    )
    expected = 0 if (part_1, part_2) == ("success", "success") else 1
    assert done.returncode == expected, done.stdout + done.stderr
    assert part_1 in done.stdout and part_2 in done.stdout


# EXPECTATION for the `integration` job's runs-on target -- post-revert
# (d7daaa3), this is a single hosted OS string, not a self-hosted label
# array. *** WHEN THIS CHANGES, UPDATE THIS CONSTANT IN THE SAME COMMIT. ***
EXPECTED_INTEGRATION_RUNS_ON = "ubuntu-latest"


def test_integration_job_exists_and_is_not_commented_out():
    """The ``integration`` job must be real YAML, not prose inside a comment
    block. It was previously commented out entirely, so
    ``data["jobs"]`` never had an ``"integration"`` key at all -- this is the
    exact silent-disable shape a future edit could reintroduce."""
    data = _load_ci_yaml()
    assert "integration" in data["jobs"], (
        "the integration job is missing from the parsed workflow -- either it "
        "was commented out again or renamed; update "
        "this test in the SAME commit if the rename/removal was deliberate"
    )


def test_integration_job_runs_on_self_hosted_windows_labels():
    """Not just present: pinned to ``ubuntu-latest`` -- post-revert
    (d7daaa3) this job runs on a plain hosted runner, so a silent repoint to
    a self-hosted label array (or to a different hosted OS) is exactly the
    kind of drift this suite exists to catch. Name kept for history/grep
    continuity with the pre-revert self-hosted-era assertion it replaces;
    the assertion itself now checks the opposite direction -- that no
    self-hosted label has crept back in."""
    data = _load_ci_yaml()
    assert data["jobs"]["integration"]["runs-on"] == EXPECTED_INTEGRATION_RUNS_ON


def test_integration_job_names_both_test_roots():
    """HARD RULE (ADR-0043 §3a): the integration job's pytest invocation must
    name BOTH ``testing/suites/deploy/`` and ``testing/suites/backend/`` --
    naming only one is exactly how a suite silently stops running while the
    check stays green (after the ADR-0043 move, ``pytest -m integration
    tests/backend/`` alone collected 0 and exited 5; the roots were later
    relocated under ``testing/suites/`` on 2026-08-30, ADR-0065). A read-only
    substring check on the step's own
    command, so a future edit that drops either root fails here instead of
    silently shrinking coverage."""
    data = _load_ci_yaml()
    steps = data["jobs"]["integration"]["steps"]
    run_commands = " ".join(
        step.get("run", "") for step in steps if isinstance(step, dict)
    )
    assert "testing/suites/deploy/" in run_commands
    assert "testing/suites/backend/" in run_commands
