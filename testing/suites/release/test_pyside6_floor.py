# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Tests of the PySide6 floor (REQ-GFU-BUILD-005).

Four statements are checked, each on the real files and on planted ones.

* ``pyproject.toml`` declares ``PySide6>=6.10.1``.
* ``.github/workflows/ci.yml`` holds the step ``Declared dependencies resolve
  (REQ-GFU-BUILD-005)``, once, in the ``quality-gate`` job, and that step installs
  the dependencies ``pyproject.toml`` declares (``pip install`` of the project
  with its ``dev`` extra, dependencies not skipped) and then runs ``pip check``,
  which is the resolve.
* That step's job runs on ``pull_request``, and neither the job, the jobs it
  needs, nor the step carries an ``if:`` that excludes a pull-request event. A
  ``runner.os`` condition does not exclude the event, so one is not reported; a
  condition is judged by evaluating it with ``scripts/run_ci_locally.py``'s
  evaluator on a pull-request event, once per leg of the matrix, the way
  ``test_ci_workflow_conditions.py`` evaluates the conditions of its own steps.
  That evaluator is the runner's author's reading of GitHub's documented
  semantics, not GitHub's own: whether the step then runs and passes on a real
  pull request is shown by the pull request's own run, and this module does not
  claim it.
* The ``[Unreleased]`` section of ``CHANGELOG.md`` records the floor: one bullet
  that names PySide6 and 6.10.1.

A check that examined nothing proves nothing, so each check fails when it finds
nothing to examine, and each planted case runs the same function the real-file
case runs. A function that cannot tell a broken copy from the real file fails at
once, because the planted copy must report more than the real file does.

The real-file cases read the repository root. Three environment variables point
them at other copies (``PYSIDE6_FLOOR_PYPROJECT``, ``PYSIDE6_FLOOR_CI_YAML`` and
``PYSIDE6_FLOOR_CHANGELOG``); with none set, the committed files are read. The
files are only ever READ; no case writes anything.
"""

from __future__ import annotations

import copy
import importlib.util
import os
import re
import sys
import tomllib
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import pytest
import yaml

#: Repo root: testing/suites/release/test_pyside6_floor.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

#: The floor, and the requirement string ``pyproject.toml`` declares for it.
FLOOR = "6.10.1"
FLOOR_CLAUSE = f">={FLOOR}"

#: The step the workflow holds, and the job that holds it.
JOB = "quality-gate"
STEP_NAME = "Declared dependencies resolve (REQ-GFU-BUILD-005)"

#: The trigger the step's job must run on.
PULL_REQUEST = "pull_request"

#: The legs of the matrix: the runner label the matrix emits, and ``runner.os``.
LEGS: Tuple[Tuple[str, str], ...] = (
    ("ubuntu-latest", "Linux"),
    ("windows-latest", "Windows"),
    ("macos-latest", "macOS"),
)

_PIP_INSTALL = "python -m pip install"
_PIP_CHECK = "python -m pip check"
#: ``-e ".[dev]"``: the project itself, with an extra. Quotes are the shell's.
_PROJECT_TARGET = re.compile(r"""^["']?\.(\[(?P<extras>[A-Za-z0-9_,.\- ]+)\])?["']?$""")


# --------------------------------------------------------------------------- #
# Reading the three files
# --------------------------------------------------------------------------- #
def _path(variable: str, default: Path) -> Path:
    override = os.environ.get(variable)
    return Path(override) if override else default


def _pyproject_path() -> Path:
    return _path("PYSIDE6_FLOOR_PYPROJECT", REPO_ROOT / "pyproject.toml")


def _ci_path() -> Path:
    return _path(
        "PYSIDE6_FLOOR_CI_YAML", REPO_ROOT / ".github" / "workflows" / "ci.yml"
    )


def _changelog_path() -> Path:
    return _path("PYSIDE6_FLOOR_CHANGELOG", REPO_ROOT / "CHANGELOG.md")


def _text(path: Path) -> str:
    """The file's text, read as bytes and decoded, so no newline is translated."""
    return path.read_bytes().decode("utf-8")


def _manifest(text: str) -> Dict[str, Any]:
    return tomllib.loads(text)


def _workflow(text: str) -> Dict[str, Any]:
    return yaml.safe_load(text)


# --------------------------------------------------------------------------- #
# The rules (each returns a list of violations; empty means the rule holds)
# --------------------------------------------------------------------------- #
def _requirement_name(requirement: str) -> str:
    return re.split(r"[\s\[<>=!~;(]", requirement.strip(), maxsplit=1)[0].lower()


def floor_is_declared(manifest: Dict[str, Any]) -> List[str]:
    """``[project].dependencies`` holds one PySide6 entry, and it floors at 6.10.1."""
    dependencies = manifest.get("project", {}).get("dependencies") or []
    entries = [d for d in dependencies if _requirement_name(d) == "pyside6"]
    if len(entries) != 1:
        return [f"PySide6 is declared {len(entries)} times, not once: {entries!r}"]
    floor = re.compile(rf"(?<![<>=!~]){re.escape(FLOOR_CLAUSE)}(?![0-9.])")
    if not floor.search(entries[0].replace(" ", "")):
        return [
            f"the PySide6 requirement is {entries[0]!r}, not 'PySide6{FLOOR_CLAUSE}'"
        ]
    return []


def _steps_named(doc: Dict[str, Any]) -> List[Tuple[str, Dict[str, Any]]]:
    """Every (job id, step) in the workflow whose name is the step's name."""
    found: List[Tuple[str, Dict[str, Any]]] = []
    for job_id, job in (doc.get("jobs") or {}).items():
        for step in (job or {}).get("steps") or []:
            if isinstance(step, dict) and step.get("name") == STEP_NAME:
                found.append((job_id, step))
    return found


def _command_lines(step: Dict[str, Any]) -> List[str]:
    """The step's commands: its ``run`` lines without blanks and comment lines."""
    lines = [line.strip() for line in str(step.get("run", "")).splitlines()]
    return [line for line in lines if line and not line.startswith("#")]


def _optional_extras(manifest: Dict[str, Any]) -> Set[str]:
    return set((manifest.get("project", {}).get("optional-dependencies") or {}))


def step_installs_and_resolves(
    doc: Dict[str, Any], manifest: Dict[str, Any]
) -> List[str]:
    """The step is there once, installs the declared dependencies, then resolves."""
    hits = _steps_named(doc)
    if len(hits) != 1:
        return [f"the step {STEP_NAME!r} is present {len(hits)} times, not once"]
    job_id, step = hits[0]
    found: List[str] = []
    if job_id != JOB:
        found.append(f"the step is in job {job_id!r}, not {JOB!r}")
    commands = _command_lines(step)
    installs = [c for c in commands if c.startswith(_PIP_INSTALL)]
    checks = [c for c in commands if c == _PIP_CHECK]
    if not installs:
        found.append(f"the step runs no {_PIP_INSTALL!r} command: {commands!r}")
    if not checks:
        found.append(f"the step runs no {_PIP_CHECK!r} command: {commands!r}")
    if installs and checks and commands.index(checks[0]) < commands.index(installs[0]):
        found.append("the step runs pip check before it installs")
    declared_extras = _optional_extras(manifest)
    for command in installs[:1]:
        words = command[len(_PIP_INSTALL) :].split()
        if "--no-deps" in words:
            found.append(f"the install carries --no-deps: {command!r}")
        targets = [
            _PROJECT_TARGET.match(words[i + 1])
            for i, word in enumerate(words[:-1])
            if word in ("-e", "--editable")
        ] or [_PROJECT_TARGET.match(w) for w in words]
        project = [m for m in targets if m is not None]
        if not project:
            found.append(
                f"the install does not install the project itself: {command!r}"
            )
        for match in project:
            extras = [e.strip() for e in (match.group("extras") or "").split(",") if e]
            missing = [e for e in extras if e not in declared_extras]
            if missing:
                found.append(
                    f"the install names extras pyproject.toml lacks: {missing!r}"
                )
    if not (manifest.get("project", {}).get("dependencies") or []):
        found.append("pyproject.toml declares no dependencies for the step to install")
    return found


def _triggers(doc: Dict[Any, Any]) -> Set[str]:
    """The workflow's trigger names. YAML 1.1 reads an unquoted ``on`` as True."""
    raw = doc.get("on", doc.get(True))
    if isinstance(raw, str):
        return {raw}
    if isinstance(raw, list):
        return {str(item) for item in raw}
    if isinstance(raw, dict):
        return {str(key) for key in raw}
    return set()


def _load_runner() -> Any:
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


def _pull_request_context(label: str, runner_os: str) -> Dict[str, Any]:
    """A healthy job, on a pull-request event, on one leg of the matrix."""
    return {
        "runner": {"os": runner_os},
        "github": {"event_name": PULL_REQUEST},
        "matrix": {"os": label},
        "needs": {},
        "steps": {},
        "env": {},
        "_status": {"failed": False, "cancelled": False},
    }


def _needs_chain(jobs: Dict[str, Any], job_id: str) -> List[str]:
    """The job and every job it needs, directly or not, each once."""
    seen: List[str] = []
    pending = [job_id]
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.append(current)
        needs = (jobs.get(current) or {}).get("needs") or []
        pending.extend([needs] if isinstance(needs, str) else list(needs))
    return seen


def step_runs_on_pull_request(doc: Dict[str, Any]) -> List[str]:
    """The step's job is triggered by pull_request and no ``if:`` excludes the event."""
    found: List[str] = []
    if PULL_REQUEST not in _triggers(doc):
        found.append(f"the workflow is not triggered by {PULL_REQUEST!r}")
    hits = _steps_named(doc)
    if len(hits) != 1:
        return found + [
            f"the step {STEP_NAME!r} is present {len(hits)} times, not once"
        ]
    job_id, step = hits[0]
    jobs = doc.get("jobs") or {}
    runner = _load_runner()
    conditions: List[Tuple[str, Any]] = [
        (f"job {name!r}", (jobs.get(name) or {}).get("if"))
        for name in _needs_chain(jobs, job_id)
    ]
    conditions.append((f"the step in job {job_id!r}", step.get("if")))
    legs_that_run = {runner_os for _, runner_os in LEGS}
    for where, raw in conditions:
        if raw is None:
            continue
        true_on: Set[str] = set()
        for label, runner_os in LEGS:
            ctx = _pull_request_context(label, runner_os)
            try:
                if runner.eval_condition(raw, ctx):
                    true_on.add(runner_os)
            except runner.ExprError as exc:
                found.append(f"{where}: if {raw!r} cannot be evaluated ({exc})")
                break
        else:
            if not true_on:
                found.append(
                    f"{where}: if {raw!r} is false on every leg of a "
                    f"{PULL_REQUEST} event"
                )
        legs_that_run &= true_on
    if not found and not legs_that_run:
        found.append(f"the step runs on no leg of a {PULL_REQUEST} event")
    return found


def _unreleased(changelog: str) -> Optional[str]:
    """The text between the ``## [Unreleased]`` heading and the next release heading."""
    lines = changelog.splitlines()
    start = next(
        (
            i
            for i, line in enumerate(lines)
            if line.strip().lower() == "## [unreleased]"
        ),
        None,
    )
    if start is None:
        return None
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## [")),
        len(lines),
    )
    return "\n".join(lines[start + 1 : end])


def changelog_records_the_floor(changelog: str) -> List[str]:
    """``[Unreleased]`` holds a bullet that names PySide6 and the floor."""
    section = _unreleased(changelog)
    if section is None:
        return ["CHANGELOG.md has no '## [Unreleased]' section"]
    bullets = [
        line
        for line in section.splitlines()
        if line.lstrip().startswith(("- ", "* "))
        and "pyside6" in line.lower()
        and re.search(rf"(?<![0-9.]){re.escape(FLOOR)}(?![0-9])", line)
    ]
    if not bullets:
        return [f"[Unreleased] holds no bullet that names PySide6 and {FLOOR}"]
    return []


# --------------------------------------------------------------------------- #
# The real files
# --------------------------------------------------------------------------- #
def test_pyproject_declares_the_pyside6_floor() -> None:
    assert floor_is_declared(_manifest(_text(_pyproject_path()))) == []


def test_ci_step_installs_the_declared_dependencies_and_resolves_them() -> None:
    manifest = _manifest(_text(_pyproject_path()))
    assert step_installs_and_resolves(_workflow(_text(_ci_path())), manifest) == []


def test_ci_step_runs_on_every_pull_request() -> None:
    assert step_runs_on_pull_request(_workflow(_text(_ci_path()))) == []


def test_changelog_unreleased_records_the_pyside6_floor() -> None:
    assert changelog_records_the_floor(_text(_changelog_path())) == []


# --------------------------------------------------------------------------- #
# Planted copies: each must report, naming its defect
# --------------------------------------------------------------------------- #
def _real_workflow() -> Dict[str, Any]:
    return _workflow(_text(_ci_path()))


def _real_manifest() -> Dict[str, Any]:
    return _manifest(_text(_pyproject_path()))


def _the_step(doc: Dict[str, Any]) -> Dict[str, Any]:
    return _steps_named(doc)[0][1]


def _without_the_step(doc: Dict[str, Any]) -> Dict[str, Any]:
    for job in doc["jobs"].values():
        job["steps"] = [s for s in job["steps"] if s.get("name") != STEP_NAME]
    return doc


def _rename_the_step(doc: Dict[str, Any]) -> Dict[str, Any]:
    _the_step(doc)["name"] = "Declared dependencies resolve"
    return doc


def _move_the_step_to_another_job(doc: Dict[str, Any]) -> Dict[str, Any]:
    step = _the_step(doc)
    doc["jobs"][JOB]["steps"].remove(step)
    other = next(j for j in doc["jobs"] if j != JOB and doc["jobs"][j].get("steps"))
    doc["jobs"][other]["steps"].append(step)
    return doc


def _skip_the_dependencies(doc: Dict[str, Any]) -> Dict[str, Any]:
    step = _the_step(doc)
    step["run"] = step["run"].replace(_PIP_INSTALL, _PIP_INSTALL + " --no-deps")
    return doc


def _drop_the_resolve(doc: Dict[str, Any]) -> Dict[str, Any]:
    step = _the_step(doc)
    step["run"] = step["run"].replace(_PIP_CHECK, "")
    return doc


def _comment_out_the_resolve(doc: Dict[str, Any]) -> Dict[str, Any]:
    step = _the_step(doc)
    step["run"] = step["run"].replace(_PIP_CHECK, "# " + _PIP_CHECK)
    return doc


def _check_before_install(doc: Dict[str, Any]) -> Dict[str, Any]:
    step = _the_step(doc)
    install, check = _command_lines(step)[:2]
    step["run"] = f"{check}\n{install}\n"
    return doc


def _install_an_undeclared_extra(doc: Dict[str, Any]) -> Dict[str, Any]:
    step = _the_step(doc)
    step["run"] = step["run"].replace("[dev]", "[nonexistent]")
    return doc


_STRUCTURE_PLANTS = {
    "step removed": _without_the_step,
    "step renamed": _rename_the_step,
    "step in another job": _move_the_step_to_another_job,
    "install skips the dependencies": _skip_the_dependencies,
    "resolve removed": _drop_the_resolve,
    "resolve commented out": _comment_out_the_resolve,
    "resolve before install": _check_before_install,
    "extra pyproject does not declare": _install_an_undeclared_extra,
}


@pytest.mark.parametrize("label", sorted(_STRUCTURE_PLANTS))
def test_a_workflow_without_the_install_and_resolve_is_reported(label: str) -> None:
    manifest = _real_manifest()
    real = step_installs_and_resolves(_real_workflow(), manifest)
    planted = step_installs_and_resolves(
        _STRUCTURE_PLANTS[label](copy.deepcopy(_real_workflow())), manifest
    )
    assert real == []
    assert planted, f"a workflow with the defect {label!r} reported nothing"


def test_a_manifest_that_declares_no_dependencies_is_reported() -> None:
    planted = copy.deepcopy(_real_manifest())
    planted["project"]["dependencies"] = []
    assert step_installs_and_resolves(_real_workflow(), planted)


@pytest.mark.parametrize(
    "requirement",
    ["PySide6>=6.6", "PySide6>=6.10.0", "PySide6>=6.10", "PySide6", "PySide6==6.10.1"],
)
def test_a_lower_or_missing_floor_is_reported(requirement: str) -> None:
    planted = copy.deepcopy(_real_manifest())
    planted["project"]["dependencies"] = [
        requirement if _requirement_name(d) == "pyside6" else d
        for d in planted["project"]["dependencies"]
    ]
    assert floor_is_declared(_real_manifest()) == []
    assert floor_is_declared(planted)


def test_a_manifest_without_pyside6_is_reported() -> None:
    planted = copy.deepcopy(_real_manifest())
    planted["project"]["dependencies"] = [
        d
        for d in planted["project"]["dependencies"]
        if _requirement_name(d) != "pyside6"
    ]
    assert floor_is_declared(planted)


def _only_the_push_trigger(doc: Dict[Any, Any]) -> Dict[Any, Any]:
    doc.pop(True, None)
    doc["on"] = {"push": {"branches": ["main"]}}
    return doc


def _job_if_excludes_pull_request(doc: Dict[str, Any]) -> Dict[str, Any]:
    doc["jobs"][JOB]["if"] = "github.event_name != 'pull_request'"
    return doc


def _step_if_excludes_pull_request(doc: Dict[str, Any]) -> Dict[str, Any]:
    _the_step(doc)["if"] = "github.event_name != 'pull_request'"
    return doc


def _step_if_names_only_other_events(doc: Dict[str, Any]) -> Dict[str, Any]:
    _the_step(doc)["if"] = "github.event_name == 'push'"
    return doc


def _needed_job_excludes_pull_request(doc: Dict[str, Any]) -> Dict[str, Any]:
    needs = doc["jobs"][JOB]["needs"]
    first = needs if isinstance(needs, str) else needs[0]
    doc["jobs"][first]["if"] = "github.event_name == 'workflow_dispatch'"
    return doc


def _step_if_is_never_true(doc: Dict[str, Any]) -> Dict[str, Any]:
    _the_step(doc)["if"] = "false"
    return doc


_EVENT_PLANTS = {
    "only a push trigger": _only_the_push_trigger,
    "job if excludes the pull request": _job_if_excludes_pull_request,
    "step if excludes the pull request": _step_if_excludes_pull_request,
    "step if names only another event": _step_if_names_only_other_events,
    "needed job if excludes the pull request": _needed_job_excludes_pull_request,
    "step if is never true": _step_if_is_never_true,
}


@pytest.mark.parametrize("label", sorted(_EVENT_PLANTS))
def test_a_step_conditioned_off_for_pull_requests_is_reported(label: str) -> None:
    real = step_runs_on_pull_request(_real_workflow())
    planted = step_runs_on_pull_request(
        _EVENT_PLANTS[label](copy.deepcopy(_real_workflow()))
    )
    assert real == []
    assert planted, f"a workflow with the defect {label!r} reported nothing"


def test_a_runner_os_condition_does_not_exclude_the_pull_request() -> None:
    planted = copy.deepcopy(_real_workflow())
    _the_step(planted)["if"] = "runner.os == 'Linux'"
    assert step_runs_on_pull_request(planted) == []


def _drop_the_changelog_bullet(text: str) -> str:
    return "\n".join(
        line for line in text.splitlines() if not ("PySide6" in line and FLOOR in line)
    )


def _move_the_bullet_below_the_release(text: str) -> str:
    lines = text.splitlines()
    bullets = [i for i, line in enumerate(lines) if "PySide6" in line and FLOOR in line]
    moved = [lines[i] for i in bullets]
    kept = [line for i, line in enumerate(lines) if i not in bullets]
    first_release = next(i for i, line in enumerate(kept) if line.startswith("## [0"))
    return "\n".join(kept[: first_release + 1] + moved + kept[first_release + 1 :])


def _name_the_floor_without_pyside6(text: str) -> str:
    return text.replace("PySide6", "The toolkit")


def _name_another_version(text: str) -> str:
    return text.replace(FLOOR, "6.10.0")


def _drop_the_unreleased_heading(text: str) -> str:
    return text.replace("## [Unreleased]", "## [Next]")


_CHANGELOG_PLANTS = {
    "bullet removed": _drop_the_changelog_bullet,
    "bullet below the release": _move_the_bullet_below_the_release,
    "floor without PySide6": _name_the_floor_without_pyside6,
    "another version": _name_another_version,
    "no Unreleased heading": _drop_the_unreleased_heading,
}


@pytest.mark.parametrize("label", sorted(_CHANGELOG_PLANTS))
def test_a_changelog_that_does_not_record_the_floor_is_reported(label: str) -> None:
    real_text = _text(_changelog_path())
    planted_text = _CHANGELOG_PLANTS[label](real_text)
    assert planted_text != real_text, f"the plant {label!r} changed nothing"
    assert changelog_records_the_floor(real_text) == []
    assert changelog_records_the_floor(planted_text)
