"""A branch that is behind ``main`` is warned about, never refused.

The hooks under test are ``.githooks/pre-push`` and ``.githooks/pre-commit``.
They are shell hooks, so nothing here imports them: every case builds a
throwaway repository, copies the REAL hooks of this checkout into it, and drives
an actual ``git push`` and an actual ``git commit``. A test that read the hooks'
text instead would pass against a hook git never runs.

The behaviour pinned (REQ-GFU-BUILD-001):

  * when the branch lacks a commit that ``main`` holds, a push of it prints a
    warning that it is behind, and the push SUCCEEDS - the branch reaches the
    remote;
  * a commit made in that state is NOT refused by ``pre-commit``: being behind
    ``main`` is a warning at push time and never a refusal at commit time;
  * the warning is conditional. A branch that is current is pushed without it,
    so the warning is not a line the hook prints whatever it measured.

WHAT STANDS IN FOR WHAT. The pre-push hook does not measure currency itself. It
locates a container above the repository (the nearest ancestor folder that holds
the check scripts) and runs that container's ``check_branch_current.py`` per
pushed commit, whose documented exit codes it maps to a warning: 0 current,
1 behind, 2 could not measure. The
container's scripts are deliberately not vendored into the product, so the
fixture builds a container of its own beside the repository and puts a
stand-in for that one script in it. The stand-in implements the documented
contract with real git (``git rev-list --left-right --count <base>...<head>``,
left above zero meaning behind), so the scenario "main holds a commit the
branch does not" is genuinely present in the repository the hook runs in.
Whether the container's real script still measures what its documentation
says is that container's question; what is proved here is the wiring in the
product - behind means a warning and exit 0, never a refusal.

The container-backed checks of ``pre-commit`` (branch naming, portable names)
are stubbed to exit 0 in the same way, and the portable-names stub leaves a
marker file when it runs. The marker is how the commit case knows
``pre-commit`` really ran rather than that git skipped it.

Nothing is skipped. Every case needs only ``git``, a POSIX shell for the hooks
and a Python on PATH, which any clone that installed these hooks already has.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

#: Repo root: testing/suites/githooks/test_pre_push_behind_main.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

GIT_TIMEOUT_S = 120

BRANCH = "chore-behind-main"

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

#: A container script that accepts everything (branch naming).
_ACCEPT_STUB = "import sys\nsys.exit(0)\n"

#: Stand-in for the container's portable-names check: accepts, and records that
#: it ran. ``{marker}`` is the repr of the marker path.
_NAMES_STUB = (
    "import sys\n"
    "with open({marker}, 'a', encoding='utf-8') as handle:\n"
    "    handle.write('ran')\n"
    "sys.exit(0)\n"
)

#: Stand-in for the container's branch-currency check, with its documented
#: command line and exit codes: 0 current, 1 behind, 2 could not measure.
_CURRENT_STUB = """\
import subprocess
import sys


def main(argv):
    repo, head, target, also = None, "HEAD", "main", []
    it = iter(argv)
    for arg in it:
        if arg == "--repo":
            repo = next(it)
        elif arg == "--head":
            head = next(it)
        elif arg == "--target":
            target = next(it)
        elif arg == "--also":
            also.append(next(it))
    if repo is None:
        return 2
    behind = unresolved = False
    for base in [target] + also:
        done = subprocess.run(
            ["git", "-C", repo, "rev-list", "--left-right", "--count",
             base + "..." + head],
            capture_output=True, text=True)
        if done.returncode != 0:
            print("%s: cannot be resolved" % base)
            unresolved = True
            continue
        left, right = done.stdout.split()
        print("%s: head lacks %s commit(s) of it, has %s it lacks"
              % (base, left, right))
        behind = behind or int(left) > 0
    if behind:
        print("check_branch_current: BEHIND")
        return 1
    if unresolved:
        print("check_branch_current: ERROR")
        return 2
    print("check_branch_current: CURRENT")
    return 0


sys.exit(main(sys.argv[1:]))
"""


def _env() -> dict[str, str]:
    """A git environment that owns nothing of the machine's configuration.

    A global ``core.hooksPath``, ``core.autocrlf`` or signing setting would
    change what the hooks and the commits do; the scratch repositories must
    behave the same on every machine.
    """
    env = {k: v for k, v in os.environ.items() if k not in _GIT_REDIRECTS}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    return env


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run ``git -C repo ...``; raise on failure unless ``check`` is false."""
    done = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_env(),
        timeout=GIT_TIMEOUT_S,
    )
    if check and done.returncode != 0:
        raise AssertionError(
            "git %s failed (%d): %s%s"
            % (" ".join(args), done.returncode, done.stdout, done.stderr)
        )
    return done


class Scratch:
    """One scratch repository, its remote, and (optionally) its container."""

    def __init__(self, work: Path, remote: Path, marker: Path):
        self.work = work
        self.remote = remote
        self.marker = marker

    def push(self, ref: str = BRANCH) -> subprocess.CompletedProcess[str]:
        return git(self.work, "push", "origin", ref, check=False)

    def remote_has(self, ref: str) -> bool:
        return bool(
            git(self.remote, "for-each-ref", "refs/heads/" + ref).stdout.strip()
        )

    def behind_count(self) -> int:
        return int(git(self.work, "rev-list", "--count", "HEAD..main").stdout)


def _build(tmp_path: Path, *, behind: bool, with_container: bool = True) -> Scratch:
    """Build the throwaway repository the cases drive.

    Layout: ``<tmp>/container/{scripts,codebase/<branch>}``, so the hooks find
    the container two levels above the repository exactly as they do in a
    product clone. History: ``main`` holds the creation commit and is pushed;
    the branch is cut from it. With ``behind`` set, ``main`` then gains one
    commit that the branch does not have.
    """
    container = tmp_path / "container"
    scripts = container / "scripts"
    marker = tmp_path / "pre-commit-names-ran.txt"
    work = container / "codebase" / BRANCH
    remote = tmp_path / "remote.git"
    work.mkdir(parents=True)

    if with_container:
        scripts.mkdir()
        (scripts / "check_branch_naming.py").write_text(_ACCEPT_STUB, encoding="utf-8")
        (scripts / "check_names.py").write_text(
            _NAMES_STUB.format(marker=repr(str(marker))), encoding="utf-8"
        )
        (scripts / "check_branch_current.py").write_text(
            _CURRENT_STUB, encoding="utf-8"
        )

    git(tmp_path, "init", "-q", "--bare", str(remote))
    git(work, "init", "-q")
    git(work, "symbolic-ref", "HEAD", "refs/heads/main")
    git(work, "config", "user.email", "test@example.invalid")
    git(work, "config", "user.name", "Test")
    git(work, "config", "commit.gpgsign", "false")
    git(work, "remote", "add", "origin", str(remote))

    # The setup history is made BEFORE the hooks are wired in, so the hooks
    # run only for the operations a case performs and not for its arrangement.
    (work / "README.md").write_text("# scratch\n", encoding="utf-8")
    git(work, "add", "--", "README.md")
    git(work, "commit", "-q", "-m", "chore: create the repository")
    git(work, "push", "-q", "origin", "main")
    git(work, "switch", "-q", "-c", BRANCH)

    # The real hooks of this checkout. shutil.copy2 keeps the file mode, so a
    # hook that regressed to non-executable lands non-executable here too.
    dst = work / ".githooks"
    dst.mkdir()
    for hook in ("pre-commit", "pre-push"):
        shutil.copy2(REPO_ROOT / ".githooks" / hook, dst / hook)
    git(work, "config", "core.hooksPath", ".githooks")

    if behind:
        # A commit on main that the branch lacks, made without moving HEAD.
        base = git(work, "rev-parse", "main").stdout.strip()
        tree = git(work, "rev-parse", "main^{tree}").stdout.strip()
        ahead = git(
            work, "commit-tree", tree, "-p", base, "-m", "chore: advance main"
        ).stdout.strip()
        git(work, "update-ref", "refs/heads/main", ahead, base)

    return Scratch(work, remote, marker)


@pytest.fixture
def behind_repo(tmp_path: Path) -> Scratch:
    """``main`` holds a commit that the branch does not."""
    return _build(tmp_path, behind=True)


@pytest.fixture
def current_repo(tmp_path: Path) -> Scratch:
    """The branch lacks nothing that ``main`` holds."""
    return _build(tmp_path, behind=False)


def test_pushing_a_branch_behind_main_warns_and_is_not_refused(
    behind_repo: Scratch,
) -> None:
    assert behind_repo.behind_count() == 1, "main holds no commit the branch lacks"
    done = behind_repo.push()

    assert done.returncode == 0, done.stderr
    assert "WARNING - refs/heads/%s is BEHIND" % BRANCH in done.stderr, done.stderr
    assert "The push is NOT refused." in done.stderr, done.stderr
    assert behind_repo.remote_has(BRANCH), "the push did not reach the remote"


def test_a_current_branch_is_pushed_without_the_warning(current_repo: Scratch) -> None:
    assert current_repo.behind_count() == 0, "the branch lacks a commit of main"
    done = current_repo.push()

    assert done.returncode == 0, done.stderr
    assert "BEHIND" not in done.stderr, done.stderr
    assert current_repo.remote_has(BRANCH)


def test_a_push_from_a_clone_without_a_container_is_not_refused(tmp_path: Path) -> None:
    """No container above the repository: the check cannot run, and says so."""
    repo = _build(tmp_path, behind=True, with_container=False)
    done = repo.push()

    assert done.returncode == 0, done.stderr
    assert "no container found" in done.stderr, done.stderr
    assert "The push is NOT refused." in done.stderr, done.stderr
    assert repo.remote_has(BRANCH)


def test_a_commit_made_while_behind_main_is_not_refused(behind_repo: Scratch) -> None:
    work = behind_repo.work
    assert behind_repo.behind_count() == 1
    before = git(work, "rev-parse", "HEAD").stdout.strip()

    (work / "notes.txt").write_text("work in progress\n", encoding="utf-8")
    git(work, "add", "--", "notes.txt")
    done = git(work, "commit", "-m", "chore: record a note", check=False)

    assert done.returncode == 0, done.stdout + done.stderr
    after = git(work, "rev-parse", "HEAD").stdout.strip()
    assert after != before, "no commit was made"
    # pre-commit really ran: its container-backed section reached the stub.
    assert behind_repo.marker.is_file(), "pre-commit did not run"
    # And the branch is still behind main: the commit was made in that state.
    assert behind_repo.behind_count() == 1
