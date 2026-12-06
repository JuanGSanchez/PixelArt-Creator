"""The recorded test-location deviation in ``testing/testing.json`` (REQ-GFU-BUILD-008).

``web_viewer/tests/`` is a hybrid suite: pytest collects its Python files and a
bare ``node`` runs its framework-free ES-module suite. The package stays
independently cloneable, so its tests cannot move under ``testing/``. The
repository records that once, in ``testing/testing.json``, as a top-level
``deviation`` member, and the product-purity check then exempts exactly those
test files from its test-location rule and prints what it exempted.

What this module pins is the DECLARATION:

  * ``deviation`` has exactly the members ``toolchain``, ``paths`` and ``shim``
    and no other (the check refuses an unknown member, so each one is acted on);
  * ``paths`` is exactly ``["web_viewer/tests/"]``;
  * ``shim`` is null: no shim file exists and none is wanted, because the tree
    holds the suite itself; and
  * ``toolchain`` equals the agreed sentence, byte for byte.

The check's behaviour on this value (which rows it exempts, the line it prints,
the refusal of an unknown member) is proved where the check lives, over a
fixture product tree. It is not re-proved here.

The sentence is pinned, not paraphrased: changing a character of it changes the
line the check prints. Update it only deliberately, in the same commit as the
record, and say why.

The controls run the comparison over throwaway files under ``tmp_path`` that
are built inside the test from the pinned values, never read from the
repository, so a fault in the real file fails the real checks alone: the exact
declaration passes; one character of ``toolchain`` changed, an extra member, a
member missing, a different ``paths`` and a non-null ``shim`` each fail.

Nothing is skipped; the check needs only the standard library and the file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

#: Repo root: testing/suites/release/test_testing_json_deviation.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

TESTING_JSON = REPO_ROOT / "testing" / "testing.json"

#: The agreed sentence, as bytes: ASCII, no quote, no backslash.
TOOLCHAIN_BYTES = (
    b"Python and framework-free Node ESM hybrid suite of the independently"
    b" cloneable web_viewer package: pytest collects its Python tests through"
    b" pyproject.toml testpaths, and bare node runs test_viewer_core.mjs"
)

MEMBERS = {"toolchain", "paths", "shim"}


def load_deviation(path: Path) -> Any:
    """The ``deviation`` member of the JSON file at ``path`` (KeyError if absent)."""
    return json.loads(path.read_bytes().decode("utf-8"))["deviation"]


def problems(deviation: Any) -> list[str]:
    """Every way ``deviation`` departs from the declaration; empty when exact."""
    if not isinstance(deviation, dict):
        return ["deviation is not an object"]
    found = []
    if set(deviation) != MEMBERS:
        found.append("members are %s, not %s" % (sorted(deviation), sorted(MEMBERS)))
    if deviation.get("paths") != ["web_viewer/tests/"]:
        found.append("paths is %r" % (deviation.get("paths"),))
    if deviation.get("shim", "absent") is not None:
        found.append("shim is %r, not null" % (deviation.get("shim", "absent"),))
    toolchain = deviation.get("toolchain")
    if not isinstance(toolchain, str) or toolchain.encode("utf-8") != TOOLCHAIN_BYTES:
        found.append("toolchain is %r" % (toolchain,))
    return found


def test_the_file_declares_the_deviation_member() -> None:
    assert isinstance(load_deviation(TESTING_JSON), dict)


def test_the_deviation_has_exactly_three_members() -> None:
    assert set(load_deviation(TESTING_JSON)) == MEMBERS


def test_paths_is_exactly_the_web_viewer_tests_directory() -> None:
    assert load_deviation(TESTING_JSON)["paths"] == ["web_viewer/tests/"]


def test_shim_is_null() -> None:
    assert load_deviation(TESTING_JSON)["shim"] is None


def test_toolchain_equals_the_agreed_sentence_as_bytes() -> None:
    toolchain = load_deviation(TESTING_JSON)["toolchain"]

    assert isinstance(toolchain, str)
    assert toolchain.encode("utf-8") == TOOLCHAIN_BYTES


def test_the_file_holds_the_sentence_as_one_json_string_literal() -> None:
    raw = TESTING_JSON.read_bytes()

    assert raw.count(b'"' + TOOLCHAIN_BYTES + b'"') == 1


def test_the_whole_declaration_has_no_problem() -> None:
    assert problems(load_deviation(TESTING_JSON)) == []


def _copy_with(tmp_path: Path, edit: Any) -> Path:
    """A stand-in testing.json: the pinned declaration, then ``edit`` applied."""
    data: dict[str, Any] = {
        "version": 1,
        "deviation": {
            "toolchain": TOOLCHAIN_BYTES.decode("ascii"),
            "paths": ["web_viewer/tests/"],
            "shim": None,
        },
    }
    edit(data["deviation"])
    target = tmp_path / "testing.json"
    target.write_bytes(json.dumps(data, indent=2).encode("utf-8") + b"\n")
    return target


def test_control_the_exact_declaration_passes(tmp_path: Path) -> None:
    copy = _copy_with(tmp_path, lambda dev: None)

    assert problems(load_deviation(copy)) == []


def test_control_one_character_of_toolchain_changed_is_caught(tmp_path: Path) -> None:
    def edit(dev: dict[str, Any]) -> None:
        dev["toolchain"] = dev["toolchain"].replace("Python", "Pythom", 1)

    assert len(problems(load_deviation(_copy_with(tmp_path, edit)))) == 1


def test_control_an_extra_member_is_caught(tmp_path: Path) -> None:
    def edit(dev: dict[str, Any]) -> None:
        dev["checks"] = []

    assert problems(load_deviation(_copy_with(tmp_path, edit))) != []


def test_control_a_missing_member_is_caught(tmp_path: Path) -> None:
    def edit(dev: dict[str, Any]) -> None:
        del dev["shim"]

    assert problems(load_deviation(_copy_with(tmp_path, edit))) != []


def test_control_a_different_paths_is_caught(tmp_path: Path) -> None:
    def edit(dev: dict[str, Any]) -> None:
        dev["paths"] = ["web_viewer/tests"]

    assert problems(load_deviation(_copy_with(tmp_path, edit))) != []


def test_control_a_non_null_shim_is_caught(tmp_path: Path) -> None:
    def edit(dev: dict[str, Any]) -> None:
        dev["shim"] = "testing/cleanup.py"

    assert problems(load_deviation(_copy_with(tmp_path, edit))) != []


def test_control_a_file_without_the_member_raises(tmp_path: Path) -> None:
    target = tmp_path / "testing.json"
    target.write_bytes(b'{"version": 1}\n')

    with pytest.raises(KeyError):
        load_deviation(target)
