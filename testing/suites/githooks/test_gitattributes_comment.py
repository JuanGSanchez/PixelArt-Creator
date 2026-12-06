"""The comment above ``* -text`` in ``.gitattributes`` changed, and nothing else did.

The requirement (REQ-GFU-BUILD-003) is one comment replaced whole: the
default branch's three lines are replaced by the four lines that the repository
generator writes for a new product repository. No other byte of the file moves,
and the file stays LF-only, because a repository that pins ``* -text`` is one
whose downstream checks compare bytes.

Everything here is pinned as BYTES, not read back from a tool:

  * ``GENERATOR_COMMENT`` - lines 3-6 of the ``.gitattributes`` the generator
    writes as a new file, taken from that output and not retyped from a
    description of it;
  * ``DEFAULT_BRANCH_COMMENT`` - lines 3-5 of the default branch's own file;
  * the digest of the bytes outside the comment, and the shape of the default
    branch's file (31 lines, 31 LF, 0 CRLF, 1625 bytes, sha256 below), all read
    from the default branch's own blob when they were pinned.

The default branch's file is not read at test time, so the test means the same
before the merge, when the two branches differ, and after it, when they are one
tree. Instead the default branch's file is RECONSTRUCTED from this branch's file
- its lines 1-2, the pinned old comment, then its line 7 to the end - and the
reconstruction must have the digest of the default branch's real file. That ties
the pinned main-side figures to the real bytes: if the splice moved anything
else, the reconstruction would no longer be that file.

Lines are split on LF alone. ``str.splitlines`` also splits on a lone CR and on
other separators, which would hide exactly the line-ending damage this test
exists to catch.

Nothing is skipped; the test reads one file of this checkout and needs nothing
else.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

#: Repo root: testing/suites/githooks/test_gitattributes_comment.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

TEXT_RULE = b"* -text\n"

#: Lines 3-6 of the file the generator writes as a new file (four lines).
GENERATOR_COMMENT = (
    b"# check that compares CONTENT. Git for Windows can set core.autocrlf=true\n"
    b"# at system scope (an installer choice), and any user can set it globally;\n"
    b"# a checkout that silently rewrote every line ending would break that check\n"
    b"# everywhere at once and look like tampering.\n"
)

#: Lines 3-5 of the default branch's file (three lines), the comment replaced.
DEFAULT_BRANCH_COMMENT = (
    b"# check that compares CONTENT. Git for Windows sets core.autocrlf=true at\n"
    b"# the system level; a checkout that silently rewrote every line ending\n"
    b"# would break that check everywhere at once and look like tampering.\n"
)

#: sha256 of lines 1-2 plus the ``* -text`` line to the end, each with its own
#: terminator: the bytes outside the comment, equal on both sides.
OUTSIDE_COMMENT_SHA256 = (
    "25e52b2d744f5ddfd0b9fe4b548665bb626c8a246a8241b2ecc329574a55aca0"
)

#: The default branch's file, as measured on its own blob.
DEFAULT_BRANCH_SHA256 = (
    "0b228b0a7e9ac0aadf9af73d6365d8654b5ff4cf3aea4f93ccff9e14f4704342"
)
DEFAULT_BRANCH_LINES = 31
DEFAULT_BRANCH_BYTES = 1625

#: This branch's file after the splice.
BRANCH_LINES = 32
BRANCH_BYTES = 1682

COMMENT_FIRST = 2  # zero-based index of line 3
BRANCH_RULE_INDEX = 6  # zero-based index of line 7
DEFAULT_BRANCH_RULE_INDEX = 5  # zero-based index of line 6


def split_lines(data: bytes) -> list[bytes]:
    """Split on LF alone, keeping each line's own terminator."""
    parts = data.split(b"\n")
    tail = parts.pop()
    lines = [part + b"\n" for part in parts]
    if tail:
        lines.append(tail)
    return lines


def outside_comment(lines: list[bytes]) -> bytes:
    """Lines 1-2, then the ``* -text`` line (line 7) to the end."""
    return b"".join(lines[:COMMENT_FIRST] + lines[BRANCH_RULE_INDEX:])


def default_branch_from(lines: list[bytes]) -> bytes:
    """The default branch's file, rebuilt from this branch's lines."""
    return b"".join(
        lines[:COMMENT_FIRST]
        + split_lines(DEFAULT_BRANCH_COMMENT)
        + lines[BRANCH_RULE_INDEX:]
    )


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def problems(data: bytes) -> list[str]:
    """Every clause of the requirement that ``data`` fails, in words."""
    found: list[str] = []
    lines = split_lines(data)

    if len(lines) <= BRANCH_RULE_INDEX or lines[BRANCH_RULE_INDEX] != TEXT_RULE:
        found.append("the '* -text' line is not line 7")
    if lines.count(TEXT_RULE) != 1:
        found.append("'* -text' appears %d time(s), not once" % lines.count(TEXT_RULE))
    if b"".join(lines[COMMENT_FIRST:BRANCH_RULE_INDEX]) != GENERATOR_COMMENT:
        found.append("lines 3-6 are not the generator's comment")
    if sha256(outside_comment(lines)) != OUTSIDE_COMMENT_SHA256:
        found.append("the bytes outside the comment have changed")
    rebuilt = default_branch_from(lines)
    if sha256(rebuilt) != DEFAULT_BRANCH_SHA256:
        found.append("the default branch's file cannot be rebuilt from this one")
    if len(lines) != BRANCH_LINES:
        found.append("%d lines, not %d" % (len(lines), BRANCH_LINES))
    if data.count(b"\n") != BRANCH_LINES:
        found.append("%d LF, not %d" % (data.count(b"\n"), BRANCH_LINES))
    if data.count(b"\r") != 0:
        found.append("%d CR byte(s), not 0" % data.count(b"\r"))
    if len(data) != BRANCH_BYTES:
        found.append("%d bytes, not %d" % (len(data), BRANCH_BYTES))
    return found


def branch_bytes() -> bytes:
    return (REPO_ROOT / ".gitattributes").read_bytes()


# --------------------------------------------------------------------------
# The requirement, clause by clause, against this branch's real file.
# --------------------------------------------------------------------------


def test_the_comment_is_lines_3_to_6_and_the_text_rule_is_line_7() -> None:
    lines = split_lines(branch_bytes())

    assert lines[BRANCH_RULE_INDEX] == TEXT_RULE, lines[BRANCH_RULE_INDEX]
    assert lines.count(TEXT_RULE) == 1, "'* -text' appears more than once"
    assert all(
        line.startswith(b"# ") for line in lines[COMMENT_FIRST:BRANCH_RULE_INDEX]
    ), "lines 3-6 are not all comment lines"


def test_lines_3_to_6_are_the_generators_comment_byte_for_byte() -> None:
    lines = split_lines(branch_bytes())

    assert b"".join(lines[COMMENT_FIRST:BRANCH_RULE_INDEX]) == GENERATOR_COMMENT


def test_the_bytes_outside_the_comment_have_the_pinned_digest() -> None:
    lines = split_lines(branch_bytes())

    assert sha256(outside_comment(lines)) == OUTSIDE_COMMENT_SHA256


def test_the_default_branch_file_rebuilt_from_this_one_has_its_pinned_shape() -> None:
    lines = split_lines(branch_bytes())
    rebuilt = default_branch_from(lines)
    rebuilt_lines = split_lines(rebuilt)

    # The comment was lines 3-5 there and the rule was line 6.
    assert rebuilt_lines[DEFAULT_BRANCH_RULE_INDEX] == TEXT_RULE
    assert rebuilt_lines[COMMENT_FIRST:DEFAULT_BRANCH_RULE_INDEX] == split_lines(
        DEFAULT_BRANCH_COMMENT
    )
    assert sha256(rebuilt) == DEFAULT_BRANCH_SHA256
    assert len(rebuilt_lines) == DEFAULT_BRANCH_LINES
    assert rebuilt.count(b"\n") == DEFAULT_BRANCH_LINES
    assert rebuilt.count(b"\r\n") == 0
    assert len(rebuilt) == DEFAULT_BRANCH_BYTES


def test_the_file_is_32_lines_32_lf_and_no_crlf() -> None:
    data = branch_bytes()

    assert len(split_lines(data)) == BRANCH_LINES
    assert data.count(b"\n") == BRANCH_LINES
    assert data.count(b"\r\n") == 0
    assert data.count(b"\r") == 0
    assert len(data) == BRANCH_BYTES


def test_the_whole_file_has_no_problem() -> None:
    assert problems(branch_bytes()) == []


# --------------------------------------------------------------------------
# Controls: the helper must report damage, on stand-in bytes. If these passed
# against an undamaged result the clauses above would be proving nothing.
# --------------------------------------------------------------------------


def test_a_changed_byte_outside_the_comment_is_reported() -> None:
    data = bytearray(branch_bytes())
    # The last byte of the file is a line terminator; change one before it.
    position = len(data) - 3
    data[position] = ord("?") if data[position] != ord("?") else ord("!")

    found = problems(bytes(data))

    assert "the bytes outside the comment have changed" in found, found


def test_the_default_branch_comment_in_place_of_the_generators_is_reported() -> None:
    lines = split_lines(branch_bytes())
    old = lines[:COMMENT_FIRST] + split_lines(DEFAULT_BRANCH_COMMENT)
    data = b"".join(old + lines[BRANCH_RULE_INDEX:])

    found = problems(data)

    assert "lines 3-6 are not the generator's comment" in found, found
    assert "the '* -text' line is not line 7" in found, found


def test_one_lf_turned_into_crlf_is_reported() -> None:
    data = branch_bytes().replace(b"\n", b"\r\n", 1)

    found = problems(data)

    assert any("CR byte" in item for item in found), found
    assert any("bytes, not" in item for item in found), found
