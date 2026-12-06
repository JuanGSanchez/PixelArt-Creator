"""Three documents stay private: ignored by the repository and never tracked.

``.gitignore`` keeps everything under ``docs/`` private except the slices it
re-includes by name (``docs/adr/`` and ``docs/site/``). Three pages that earlier
notes cite are NOT among the re-inclusions, and nothing is built for them
(REQ-GFU-BUILD-007): their subjects are covered by the README
sections, the architecture decision records and the published site, so the
repository carries no page of its own for them. What this module pins is that
the branch holds no change made for them. For each of the three paths:

  * ``git check-ignore`` matches it - the repository's ignore rules still keep it
    private, so it cannot be added by accident; and
  * ``git ls-files`` lists nothing for it - no copy of it is tracked.

Both are answered by git itself over the repository this file sits in, read
only. The controls run the same two questions over throwaway repositories under
``tmp_path``: one where the path is ignored and untracked (passes), one where
it was force-added (fails), and one with no ignore rule at all (not ignored),
so a helper that answered the same thing for every input would fail too.

Configuration of the machine is switched off for every git call (no system or
global file), so a global ignore file cannot hide a missing rule here, and the
result is the same on every machine.

Nothing is skipped; the check needs only ``git``.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

#: Repo root: testing/suites/release/test_private_docs_untracked.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

GIT_TIMEOUT_S = 120

#: The three documents that stay private, relative to the repository root.
PRIVATE_DOCS = (
    "docs/deployment-sync-backend.md",
    "docs/packaging-native-installers.md",
    "docs/web-viewer.md",
)

#: Git variables that would redirect a scratch repository to another one.
_GIT_REDIRECTS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_PREFIX",
    "GIT_NAMESPACE",
)


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run ``git -C repo ...`` with no machine configuration; never raises."""
    env = {k: v for k, v in os.environ.items() if k not in _GIT_REDIRECTS}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=GIT_TIMEOUT_S,
    )


def is_ignored(repo: Path, path: str) -> bool:
    """True when git's ignore rules match ``path`` (exit 0); false on exit 1.

    Any other exit status is an error, not an answer, so it fails the caller.
    """
    done = _git(repo, "check-ignore", "-q", "--", path)
    if done.returncode not in (0, 1):
        raise AssertionError(
            "git check-ignore failed (%d): %s" % (done.returncode, done.stderr)
        )
    return done.returncode == 0


def tracked_entries(repo: Path, path: str) -> list[str]:
    """What ``git ls-files`` lists for ``path``: empty when nothing is tracked."""
    done = _git(repo, "ls-files", "--", path)
    if done.returncode != 0:
        raise AssertionError(
            "git ls-files failed (%d): %s" % (done.returncode, done.stderr)
        )
    return [line for line in done.stdout.splitlines() if line]


@pytest.mark.parametrize("path", PRIVATE_DOCS)
def test_the_document_is_matched_by_the_ignore_rules(path: str) -> None:
    assert is_ignored(REPO_ROOT, path), (
        "%s is not matched by `git check-ignore`; the repository would accept "
        "it as a new file" % path
    )


@pytest.mark.parametrize("path", PRIVATE_DOCS)
def test_the_document_is_not_tracked(path: str) -> None:
    assert tracked_entries(REPO_ROOT, path) == [], (
        "%s is tracked; the document was added to the branch" % path
    )


def _scratch(tmp_path: Path, *, rule: bool) -> Path:
    repo = tmp_path / "scratch"
    repo.mkdir()
    assert _git(repo, "init", "-q").returncode == 0
    if rule:
        (repo / ".gitignore").write_text("docs/*\n", encoding="utf-8")
    (repo / "docs").mkdir()
    (repo / "docs" / "web-viewer.md").write_text("# page\n", encoding="utf-8")
    return repo


def test_control_an_ignored_untracked_document_passes(tmp_path: Path) -> None:
    repo = _scratch(tmp_path, rule=True)

    assert is_ignored(repo, "docs/web-viewer.md")
    assert tracked_entries(repo, "docs/web-viewer.md") == []


def test_control_a_force_added_document_is_caught(tmp_path: Path) -> None:
    repo = _scratch(tmp_path, rule=True)
    assert _git(repo, "add", "-f", "--", "docs/web-viewer.md").returncode == 0

    assert tracked_entries(repo, "docs/web-viewer.md") == ["docs/web-viewer.md"]
    assert not is_ignored(repo, "docs/web-viewer.md")


def test_control_a_path_without_an_ignore_rule_is_not_ignored(tmp_path: Path) -> None:
    repo = _scratch(tmp_path, rule=False)

    assert not is_ignored(repo, "docs/web-viewer.md")
