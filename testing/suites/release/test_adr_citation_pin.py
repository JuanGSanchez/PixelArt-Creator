"""Three corrected citations in two decision records are pinned (REQ-GFU-BUILD-006).

Three places in the architecture decision records pointed at a numbered clause
of the project constitution that the published extract of it does not carry,
so a reader of this repository could not resolve them:

  * ``docs/adr/0038-native-installer-packaging-approach.md`` line 96 named a
    clause of the article on requirement identifiers; it now names the article
    alone, which is published; and
  * ``docs/adr/0058-project-asset-reference-set-inline-at-format-version-6.md``
    lines 9 and 25 named a clause of the first article for the rule against
    weakening a shipped requirement; that rule is section 8 of the
    ``phase-11-asset-ingress`` specification itself, and both lines now say so.

This module pins those three lines as bytes. It states the expected text
instead of comparing with another branch, so it stays meaningful after the
branch is merged. The next change to either record that moves one of these
lines must update the pin in the same commit and say why; never relax a value
to make a failing run pass.

Whether every citation of the constitution still resolves is a question for the
citation checker that runs over the whole directory of records. It is not run
from here; this module only holds the three corrected lines in place.

The controls run the same comparison over throwaway records under ``tmp_path``
that are built inside the test (filler lines with the pinned lines at their
numbers), never read from the repository, so a fault in a real record fails the
real checks alone: the exact lines pass, one line put back to its former
wording fails, a missing record fails and a line number past the end fails, so
a helper that answered the same for every input would be caught.

Nothing is skipped; the check needs only the standard library and the files.
"""

from __future__ import annotations

from pathlib import Path

import pytest

#: Repo root: testing/suites/release/test_adr_citation_pin.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

ADR_DIR = "docs/adr"

ADR_0038 = "0038-native-installer-packaging-approach.md"
ADR_0058 = "0058-project-asset-reference-set-inline-at-format-version-6.md"

#: (file name, 1-based line number) -> the corrected line, as bytes, without
#: its line terminator. Written with escapes so the pin does not depend on how
#: an editor or a terminal renders the section sign or the arrow.
PINNED_LINES: dict[tuple[str, int], bytes] = {
    (ADR_0038, 96): (
        b"- Spec \xc2\xa72 (13D scope), \xc2\xa74 REQ-P13-BUILD-002/-003/-004/-005,"
        b" \xc2\xa75 (Article XI credential-gating; Article X"
    ),
    (ADR_0058, 9): (
        b"| Grounded by | Parent `REQ-P11-DATA-005` / `REQ-P11-LOGIC-005` (the"
        b" mandated `asset_id \xe2\x86\x92 content_hash` reference tuple and its"
        b" break-detection rule); `REQ-P11-UI-022`/`-023` (the update prompt);"
        b" `phase-11-asset-ingress` spec \xc2\xa78 (no weakening a shipped"
        b" requirement); the delivered asset-reuse-and-versioning brief"
        b" (seven-product survey) |"
    ),
    (ADR_0058, 25): (
        b"name `asset_id` as part of the tuple. The `phase-11-asset-ingress`"
        b" spec's \xc2\xa78 forbids a downstream plan from weakening a shipped"
    ),
}


def line_of(data: bytes, number: int) -> bytes | None:
    """The 1-based line ``number`` of ``data`` without its ``\\n``, or None."""
    lines = data.split(b"\n")
    if not 1 <= number <= len(lines):
        return None
    return lines[number - 1]


def mismatches(adr_dir: Path) -> list[tuple[str, int]]:
    """The pinned (file, line) places under ``adr_dir`` that do not hold the pin."""
    found = []
    for (name, number), expected in sorted(PINNED_LINES.items()):
        path = adr_dir / name
        data = path.read_bytes() if path.is_file() else b""
        if line_of(data, number) != expected:
            found.append((name, number))
    return found


@pytest.mark.parametrize(
    ("name", "number"),
    sorted(PINNED_LINES),
    ids=["%s:%d" % key for key in sorted(PINNED_LINES)],
)
def test_the_corrected_line_equals_the_pinned_bytes(name: str, number: int) -> None:
    path = REPO_ROOT / ADR_DIR / name

    assert path.is_file(), "%s is missing" % path
    assert line_of(path.read_bytes(), number) == PINNED_LINES[(name, number)], (
        "%s line %d differs from the corrected line; if the record was edited "
        "on purpose, update the pin in the same commit and say why" % (name, number)
    )


def test_every_pinned_place_is_reported_by_the_comparison_helper() -> None:
    assert mismatches(REPO_ROOT / ADR_DIR) == []


#: How many lines the stand-in records have (the real ones are longer than the
#: highest pinned number).
STAND_IN_LINES = 120


def _copy_adrs(tmp_path: Path) -> Path:
    """Stand-in records: filler lines, with every pinned line at its number."""
    target = tmp_path / ADR_DIR
    target.mkdir(parents=True)
    for name in (ADR_0038, ADR_0058):
        lines = [b"filler line %d" % n for n in range(1, STAND_IN_LINES + 1)]
        for (pinned_name, number), text in PINNED_LINES.items():
            if pinned_name == name:
                lines[number - 1] = text
        (target / name).write_bytes(b"\n".join(lines) + b"\n")
    return target


def test_control_the_exact_copy_passes(tmp_path: Path) -> None:
    assert mismatches(_copy_adrs(tmp_path)) == []


@pytest.mark.parametrize(
    ("name", "number", "former"),
    [
        (ADR_0038, 96, b"- Spec \xc2\xa72 (13D scope), Article X \xc2\xa71"),
        (ADR_0058, 9, b"| Grounded by | Article I \xc2\xa78 (no weakening) |"),
        (ADR_0058, 25, b"name `asset_id` as part of the tuple. Article I \xc2\xa78"),
    ],
    ids=["%s:%d" % (n, k) for n, k in sorted(PINNED_LINES)],
)
def test_control_one_line_put_back_is_caught_and_only_that_line(
    tmp_path: Path, name: str, number: int, former: bytes
) -> None:
    adr_dir = _copy_adrs(tmp_path)
    path = adr_dir / name
    lines = path.read_bytes().split(b"\n")
    lines[number - 1] = former
    path.write_bytes(b"\n".join(lines))

    assert mismatches(adr_dir) == [(name, number)]


def test_control_a_missing_record_is_caught(tmp_path: Path) -> None:
    adr_dir = _copy_adrs(tmp_path)
    (adr_dir / ADR_0058).unlink()

    assert mismatches(adr_dir) == [(ADR_0058, 9), (ADR_0058, 25)]


def test_control_a_line_number_past_the_end_is_caught(tmp_path: Path) -> None:
    adr_dir = _copy_adrs(tmp_path)
    (adr_dir / ADR_0038).write_bytes(b"one line only\n")

    assert mismatches(adr_dir) == [(ADR_0038, 96)]
