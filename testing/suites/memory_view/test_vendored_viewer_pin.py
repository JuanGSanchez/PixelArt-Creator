"""The vendored memory viewer is pinned, byte for byte (REQ-GFU-BUILD-004).

The viewer under ``memory/`` and the shared packing script it and the coverage
viewer both serve are copies of the framework's originals. This repository
carries them with exactly one deliberate difference: one comment line in
``memory/memory_viz.py`` and one in ``memory/memory-viewer/graph-view.js``
name a coding tool's home folder in neutral words, because this repository's
own vocabulary check refuses the tool's name. Nothing else differs from what
the default branch holds.

What this module pins:

  * the SHA-256 of ``memory/memory_viz.py`` and of
    ``memory/memory-viewer/graph-view.js`` equals the value for "the default
    branch's file plus that one comment line"; and
  * ``memory/viewer-shared/packing.js`` and ``testing/viewer-shared/packing.js``
    both exist and their SHA-256 equals the default branch's value, so the two
    copies are identical to it and to each other.

A pin states the expected bytes instead of comparing with another branch, so
it stays meaningful after the branch is merged (a branch compared with itself
proves nothing). The cost is deliberate: the next time the viewer is
re-vendored from the framework, the same commit must update the values below
and say why. Never relax a value to make a failing run pass; a red run here
means the vendored bytes changed, and the question is whether that was meant.

The controls run the same comparison over throwaway files under ``tmp_path``
that are built inside the test, never read from the repository, so a fault in
a vendored file fails the real checks alone: the exact bytes pass, one extra
changed line fails, one appended byte fails and a missing file fails, so a
helper that answered the same for every input would be caught.

Nothing is skipped; the check needs only the standard library and the files.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

#: Repo root: testing/suites/memory_view/test_vendored_viewer_pin.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

#: The default branch's file plus the one neutral-wording comment line.
PINNED_WITH_COMMENT_CHANGE = {
    "memory/memory_viz.py": (
        "b19279799e4d9c39e2e2bc8d6d640b1afa88dc2a09662cb2b841d12b0183b036"
    ),
    "memory/memory-viewer/graph-view.js": (
        "bf18f1cc916b780c70d6e975ffa661f7f661bba2505ed8f4a514ea1d2d016395"
    ),
}

#: Identical to the default branch's file, at both locations.
PINNED_UNCHANGED = {
    "memory/viewer-shared/packing.js": (
        "e11a8c567d2a88d7209f1b65ded6f98d1c2606a3b4ba7ccfb46a6f6ae2a3642a"
    ),
    "testing/viewer-shared/packing.js": (
        "e11a8c567d2a88d7209f1b65ded6f98d1c2606a3b4ba7ccfb46a6f6ae2a3642a"
    ),
}


def sha256_of(path: Path) -> str:
    """SHA-256 hex digest of the file's bytes (no newline translation)."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matches_pin(path: Path, pinned: str) -> bool:
    """True when the file exists and its bytes hash to ``pinned``."""
    return path.is_file() and sha256_of(path) == pinned


@pytest.mark.parametrize("rel", sorted(PINNED_WITH_COMMENT_CHANGE))
def test_the_viewer_file_is_the_default_branch_file_plus_the_one_comment_line(
    rel: str,
) -> None:
    path = REPO_ROOT / rel

    assert path.is_file(), "%s is missing" % rel
    assert sha256_of(path) == PINNED_WITH_COMMENT_CHANGE[rel], (
        "%s differs from the pinned bytes: the vendored viewer carries more, "
        "or less, than the one comment line; update the pin only with a "
        "deliberate re-vendoring" % rel
    )


@pytest.mark.parametrize("rel", sorted(PINNED_UNCHANGED))
def test_the_packing_script_exists_and_equals_the_default_branch_bytes(
    rel: str,
) -> None:
    path = REPO_ROOT / rel

    assert path.is_file(), "%s is missing" % rel
    assert sha256_of(path) == PINNED_UNCHANGED[rel], (
        "%s differs from the default branch's bytes; the shared packing "
        "script is vendored unchanged" % rel
    )


def test_the_two_packing_copies_are_identical_to_each_other() -> None:
    first, second = (REPO_ROOT / rel for rel in sorted(PINNED_UNCHANGED))

    assert first.read_bytes() == second.read_bytes()


def test_no_other_member_of_the_pin_is_overlooked() -> None:
    # Four files are pinned: two changed by one line, two unchanged.
    assert len(PINNED_WITH_COMMENT_CHANGE) == 2
    assert len(PINNED_UNCHANGED) == 2
    assert not set(PINNED_WITH_COMMENT_CHANGE) & set(PINNED_UNCHANGED)


def _copy(tmp_path: Path, rel: str, data: bytes) -> Path:
    target = tmp_path / rel
    target.parent.mkdir(parents=True)
    target.write_bytes(data)
    return target


#: A stand-in for a vendored file: three lines. Its digest is the stand-in's pin.
STAND_IN = b"first line\nsecond line\nthird line\n"
STAND_IN_PIN = hashlib.sha256(STAND_IN).hexdigest()


def test_control_the_exact_bytes_match_the_pin(tmp_path: Path) -> None:
    copy = _copy(tmp_path, "memory/memory_viz.py", STAND_IN)

    assert matches_pin(copy, STAND_IN_PIN)


def test_control_one_extra_changed_line_is_caught(tmp_path: Path) -> None:
    lines = STAND_IN.split(b"\n")
    lines[1] = lines[1] + b" # an extra hunk"
    copy = _copy(tmp_path, "memory/memory_viz.py", b"\n".join(lines))

    assert not matches_pin(copy, STAND_IN_PIN)


def test_control_one_appended_byte_is_caught(tmp_path: Path) -> None:
    copy = _copy(tmp_path, "testing/viewer-shared/packing.js", STAND_IN + b"\n")

    assert not matches_pin(copy, STAND_IN_PIN)


def test_control_a_missing_file_does_not_match(tmp_path: Path) -> None:
    assert not matches_pin(
        tmp_path / "memory" / "viewer-shared" / "packing.js",
        PINNED_UNCHANGED["memory/viewer-shared/packing.js"],
    )
