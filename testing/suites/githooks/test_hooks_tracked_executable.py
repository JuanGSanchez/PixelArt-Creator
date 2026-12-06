"""Every hook tracked under ``.githooks/`` is stored as an executable file.

git runs a hook only when the file is executable. On Linux and macOS a hook
stored as ``100644`` is skipped: git prints a one-line hint and carries on, so
the hook's own check is silently off there, while on Windows git runs the same
file whatever its mode. A hook that entered the repository without the bit
therefore passes every Windows run and fails, or goes unenforced, only on the
other two platforms.

The mode that matters is the one the INDEX stores, because that is the mode a
fresh clone checks out. It is read here with ``git ls-files -s`` and not from
the working tree, since a Windows working tree carries no execute bit to read:
a test of the file's own mode could not fail on the platform where the file is
edited.

One case per tracked entry, so a failure names the file; one case that the
listing is not empty, so the per-entry cases cannot pass on nothing. A checkout
that is not a git repository skips with the reason stated.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

import pytest

#: Repo root: testing/suites/githooks/test_hooks_tracked_executable.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

#: The directory whose tracked entries must all be executable.
HOOKS_DIR = ".githooks"

#: The mode git stores for an executable regular file.
EXECUTABLE_MODE = "100755"

GIT_TIMEOUT_S = 60


def _tracked_modes() -> Optional[List[Tuple[str, str]]]:
    """Return ``(path, stored mode)`` for every tracked entry under the hooks
    directory, or ``None`` when this is not a git checkout that can be read."""
    try:
        done = subprocess.run(
            [
                "git",
                "--no-optional-locks",
                "-C",
                str(REPO_ROOT),
                "ls-files",
                "-s",
                "--",
                HOOKS_DIR,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
            timeout=GIT_TIMEOUT_S,
        )
    except OSError, subprocess.SubprocessError:
        return None
    if done.returncode != 0:
        return None
    entries: List[Tuple[str, str]] = []
    for line in done.stdout.splitlines():
        # "<mode> <object> <stage>\t<path>"
        meta, _, path = line.partition("\t")
        if not path:
            continue
        entries.append((path, meta.split()[0]))
    return entries


_ENTRIES = _tracked_modes()

#: With no readable index the per-entry case is still collected, once, so that it
#: SKIPS with a stated reason instead of collecting nothing.
_PARAMS = (
    [pytest.param(path, mode, id=path) for path, mode in _ENTRIES]
    if _ENTRIES
    else [pytest.param(None, None, id="no-readable-index")]
)


@pytest.mark.parametrize(("path", "mode"), _PARAMS)
def test_tracked_hook_is_stored_executable(
    path: Optional[str], mode: Optional[str]
) -> None:
    """A hook stored without the execute bit is skipped by git on Linux and
    macOS, which leaves its check off there with no failure."""
    if path is None or mode is None:
        pytest.skip("not a git checkout, or no hook is tracked here")
    assert mode == EXECUTABLE_MODE, (
        "%s is tracked as %s; git ignores a non-executable hook on Linux and "
        "macOS. Fix: git update-index --chmod=+x %s" % (path, mode, path)
    )


def test_the_hooks_directory_has_tracked_entries() -> None:
    """The per-entry cases above only mean something if the listing found
    entries; an empty listing in a real checkout is itself a failure."""
    if _ENTRIES is None:
        pytest.skip("not a git checkout: the index cannot be read")
    assert _ENTRIES, (
        "git lists no tracked entry under %s/, so no hook mode was checked" % HOOKS_DIR
    )
