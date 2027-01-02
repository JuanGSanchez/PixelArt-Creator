"""Damaged and too-deep macro files and plugin manifests.

Covers REQ-PSI-DATA-008, -009 and -010 for ``pixelart_creator.data.macro_io``
(SC-PSI-D008-1 and -2, SC-PSI-D009-1, -2, -5 and -6, SC-PSI-D010-1, -2 and the
data half of -3) and the check that a macro can be saved. Zero Qt;
deterministic.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from pixelart_creator.data import macro_io
from pixelart_creator.data.macro_io import MacroIOError
from pixelart_creator.logic.macro import Macro, Op, record
from pixelart_creator.logic.plugins import PluginError

#: The limit the requirement states.
LIMIT = 24
FAR_PAST = 100_000
#: Levels of a macro file above the value of one step parameter:
#: root, "ops" list, step, "params".
_ABOVE_PARAMETER_VALUE = 4


def _tree_depth(value: Any) -> int:
    """Independent level count over a parsed value (no recursion)."""
    deepest = 0
    stack = [(value, 0)]
    while stack:
        node, above = stack.pop()
        if isinstance(node, dict):
            children = node.values()
        elif isinstance(node, list):
            children = node
        else:
            continue
        level = above + 1
        deepest = max(deepest, level)
        stack.extend((child, level) for child in children)
    return deepest


def _brackets(pairs: int) -> str:
    return "[" * pairs + "]" * pairs


def _nested_list(pairs: int) -> list:
    value: list = []
    for _ in range(pairs - 1):
        value = [value]
    return value


def _refused(expected: type, action: Any) -> BaseException:
    """Run ``action``; it must raise ``expected`` and no other kind of failure."""
    try:
        action()
    except expected as exc:
        return exc
    except BaseException as exc:  # noqa: B036 - reported, never swallowed
        pytest.fail(
            f"escaped {type(exc).__name__} instead of {expected.__name__}: "
            f"{str(exc)[:200]}",
            pytrace=False,
        )
    pytest.fail(f"was accepted: no {expected.__name__} raised", pytrace=False)


def _good_macro() -> Macro:
    return record([Op("procgen", {"algorithm": "value_noise"}, seed=3)])


def _macro_of_file_depth(levels: int) -> Macro:
    value = _nested_list(levels - _ABOVE_PARAMETER_VALUE)
    return record([Op("procgen", {"deep": value}, seed=1)])


def _macro_of_parameter_depth(levels: int) -> Macro:
    """One step whose ``params`` object alone is nested ``levels`` levels."""
    params: dict = {}
    for _ in range(levels - 1):
        params = {"k": params}
    return record([Op("procgen", params, seed=1)])


_GOOD_MANIFEST = {
    "name": "outline",
    "version": "1.0",
    "api_version": "1",
    "capabilities": ["read_document"],
}


def _macro_text(tmp_path: Path) -> str:
    path = macro_io.save_macro(_good_macro(), tmp_path / "good.pixmacro")
    return path.read_text(encoding="utf-8")


def _manifest_text(tmp_path: Path) -> str:
    return json.dumps(_GOOD_MANIFEST)


def _damaged(text: str, fault: str) -> bytes:
    """A good JSON object ``text`` with one extra key ``x`` holding the fault."""
    head = text[:-1].encode("utf-8") + b', "x": '
    extra = {
        "not-utf8": b'"\xff\xfe"',
        "25-levels": _brackets(LIMIT).encode(),
        "100000-levels": _brackets(FAR_PAST - 1).encode(),
        "4301-digits": b"1" * 4301,
    }[fault]
    return head + extra + b"}"


_READERS = [
    pytest.param(macro_io.load_macro, _macro_text, id="macro"),
    pytest.param(macro_io.load_manifest, _manifest_text, id="manifest"),
]


@pytest.mark.parametrize("fault", ["not-utf8", "100000-levels", "4301-digits"])
@pytest.mark.parametrize("reader, make_text", _READERS)
def test_undecodable_file_is_refused_as_unreadable(tmp_path, reader, make_text, fault):
    """SC-PSI-D008-1 (macro rows) and SC-PSI-D010-1."""
    path = tmp_path / "broken"
    path.write_bytes(_damaged(make_text(tmp_path), fault))
    error = _refused(MacroIOError, lambda: reader(path))
    assert type(error) is MacroIOError


@pytest.mark.parametrize("reader, make_text", _READERS)
def test_file_that_is_not_json_is_refused_as_today(tmp_path, reader, make_text):
    """The reference failure the undecodable cases are held to."""
    path = tmp_path / "broken"
    path.write_text("{not json", encoding="utf-8")
    error = _refused(MacroIOError, lambda: reader(path))
    assert type(error) is MacroIOError


def test_well_formed_macro_reads_as_before(tmp_path):
    """SC-PSI-D008-2, macro row."""
    macro = _good_macro()
    path = macro_io.save_macro(macro, tmp_path / "good.pixmacro")
    assert macro_io.load_macro(path) == macro


@pytest.mark.parametrize("reader, make_text", _READERS)
def test_file_nested_exactly_24_reads_as_without_the_extra(tmp_path, reader, make_text):
    """SC-PSI-D009-1 (macro row) and SC-PSI-D010-3, 24 levels."""
    text = make_text(tmp_path)
    plain = tmp_path / "plain"
    plain.write_text(text, encoding="utf-8")
    deep = tmp_path / "deep"
    deep.write_text(
        text[:-1] + ', "x": ' + _brackets(LIMIT - 1) + "}", encoding="utf-8"
    )
    assert _tree_depth(json.loads(deep.read_text(encoding="utf-8"))) == LIMIT
    assert reader(deep) == reader(plain)


@pytest.mark.parametrize("reader, make_text", _READERS)
def test_file_nested_25_levels_is_refused(tmp_path, reader, make_text):
    """SC-PSI-D009-2 (macro row) and SC-PSI-D010-3, 25 levels."""
    path = tmp_path / "deep"
    path.write_bytes(_damaged(make_text(tmp_path), "25-levels"))
    assert _tree_depth(json.loads(path.read_text(encoding="utf-8"))) == LIMIT + 1
    error = _refused(MacroIOError, lambda: reader(path))
    assert type(error) is MacroIOError


def test_macro_nested_exactly_24_saves_and_loads(tmp_path):
    """SC-PSI-D009-5."""
    macro = _macro_of_file_depth(LIMIT)
    path = macro_io.save_macro(macro, tmp_path / "deep.pixmacro")
    assert _tree_depth(json.loads(path.read_text(encoding="utf-8"))) == LIMIT
    assert macro_io.load_macro(path) == macro


_TOO_DEEP_MACROS = [
    pytest.param(lambda: _macro_of_file_depth(LIMIT + 1), id="file-25-levels"),
    pytest.param(lambda: _macro_of_parameter_depth(497), id="parameters-497"),
]


@pytest.mark.parametrize("make_macro", _TOO_DEEP_MACROS)
def test_macro_past_the_limit_is_not_saved(tmp_path, make_macro):
    """SC-PSI-D009-6."""
    target = macro_io.save_macro(_good_macro(), tmp_path / "outline.pixmacro")
    before = target.read_bytes()
    macro = make_macro()

    error = _refused(MacroIOError, lambda: macro_io.save_macro(macro, target))

    assert type(error) is MacroIOError
    assert target.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["outline.pixmacro"]


@pytest.mark.parametrize("make_macro", _TOO_DEEP_MACROS)
def test_require_savable_refuses_a_macro_past_the_limit(make_macro):
    require_savable = getattr(macro_io, "require_savable")
    macro = make_macro()
    error = _refused(MacroIOError, lambda: require_savable(macro))
    assert type(error) is MacroIOError


def test_require_savable_returns_for_a_macro_at_the_limit():
    require_savable = getattr(macro_io, "require_savable")
    assert require_savable(_macro_of_file_depth(LIMIT)) is None


def test_good_manifest_reads_as_before(tmp_path):
    """SC-PSI-D010-2, the good manifest."""
    path = tmp_path / "good.json"
    path.write_text(json.dumps(_GOOD_MANIFEST), encoding="utf-8")
    manifest = macro_io.load_manifest(path)
    assert (manifest.name, manifest.version, manifest.api_version) == (
        "outline",
        "1.0",
        "1",
    )
    assert [cap.value for cap in manifest.capabilities] == ["read_document"]


@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"name": None}, id="missing-name"),
        pytest.param({"capabilities": ["raw_network"]}, id="unknown-permission"),
        pytest.param({"api_version": "99"}, id="unsupported-version"),
    ],
)
def test_invalid_manifest_is_still_refused_as_before(tmp_path, change):
    """SC-PSI-D010-2, the readable but invalid manifests."""
    data = {k: v for k, v in {**_GOOD_MANIFEST, **change}.items() if v is not None}
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(PluginError):
        macro_io.load_manifest(path)


class _ForeignValueError(ValueError):
    """A ``ValueError`` that is not one of the shared module's errors."""


def _raise(error: BaseException) -> Any:
    def failing(*args: Any) -> Any:
        raise error

    return failing


@pytest.mark.parametrize("reader, make_text", _READERS)
def test_read_passes_on_a_value_error_that_is_not_the_readers(
    tmp_path, monkeypatch, reader, make_text
):
    """The readers convert the shared reader's error, not any ValueError."""
    path = tmp_path / "file"
    path.write_text(make_text(tmp_path), encoding="utf-8")
    foreign = _ForeignValueError("not a fault of the text")

    with monkeypatch.context() as patch:
        patch.setattr(macro_io, "read_json_file", _raise(foreign))
        error = _refused(_ForeignValueError, lambda: reader(path))

    assert error is foreign


@pytest.mark.parametrize(
    "write",
    [
        pytest.param(
            lambda folder: macro_io.save_macro(_good_macro(), folder / "a.pixmacro"),
            id="save_macro",
        ),
        pytest.param(
            lambda folder: macro_io.require_savable(_good_macro()),
            id="require_savable",
        ),
    ],
)
def test_write_passes_on_a_value_error_that_is_not_the_encoders(
    tmp_path, monkeypatch, write
):
    """The writers convert the shared encoder's error, not any ValueError."""
    foreign = _ForeignValueError("not a fault of the content")

    with monkeypatch.context() as patch:
        patch.setattr(macro_io, "encode_json", _raise(foreign))
        error = _refused(_ForeignValueError, lambda: write(tmp_path))

    assert error is foreign
    assert list(tmp_path.iterdir()) == []
