"""One nesting limit of 24 levels: the count, the shared read and write, projects.

Covers REQ-PSI-DATA-009 for project files (SC-PSI-D009-1, -2 and -9, their
project rows; SC-PSI-D009-3, -4 and -7) and the shared counting, reading and
encoding of ``pixelart_creator.data.json_text``. Zero Qt; deterministic.

``json_text`` is imported inside a fixture, never at the top of this module, so
that the controls on project files run whether or not it exists.
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pixelart_creator.data import project_io as pio
from pixelart_creator.data.snapshot_store import document_of, snapshot_of
from pixelart_creator.data.timelapse_io import (
    load_session_payload,
    save_session_payload,
)
from pixelart_creator.logic import constants
from pixelart_creator.logic.document import (
    Document,
    DocumentError,
    LayerGroup,
    iter_layers,
)
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.timelapse import (
    TIMELAPSE_IDENTITY_SCHEMA_VERSION,
    TimelapseFrame,
    TimelapseSession,
)

#: The limit the requirement states. Written here as a figure, so that the
#: controls below do not depend on the product constant existing.
LIMIT = 24
FAR_PAST = 100_000
RED = (255, 0, 0, 255)


# --------------------------------------------------------------------------- #
# Helpers                                                                     #
# --------------------------------------------------------------------------- #


@pytest.fixture
def json_text() -> Any:
    """The shared read/write module (imported per test, see the module docstring)."""
    return importlib.import_module("pixelart_creator.data.json_text")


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


def _with_key(path: Path, levels: int) -> Path:
    """Add a key ``x`` of nested brackets so the file is nested ``levels`` levels."""
    text = path.read_text(encoding="utf-8")
    assert text.endswith("}")
    out = path.with_name(f"deep-{levels}{path.suffix}")
    out.write_text(
        text[:-1] + ', "x": ' + _brackets(levels - 1) + "}", encoding="utf-8"
    )
    return out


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


def _without_ids(node: Any) -> Any:
    """A serialised project without the layer ids, which opening assigns."""
    if isinstance(node, dict):
        return {k: _without_ids(v) for k, v in node.items() if k != "layer_id"}
    if isinstance(node, list):
        return [_without_ids(item) for item in node]
    return node


def _document() -> Document:
    doc = Document(4, 3)
    iter_layers(doc.frames[0].layers)[0].buffer.set_pixel(1, 1, RED)
    return doc


def _deepest_document() -> Document:
    """Eight nested groups around a layer that carries a mask."""
    doc = _document()
    leaf = iter_layers(doc.frames[0].layers)[0]
    leaf.mask = PixelBuffer(4, 3, ColorMode.RGBA)
    leaf.mask.set_pixel(2, 2, RED)
    for _ in range(constants.MAX_GROUP_NESTING_DEPTH):
        doc.make_group_command([0]).execute()
    return doc


# --------------------------------------------------------------------------- #
# The constant and the count                                                  #
# --------------------------------------------------------------------------- #


def test_the_limit_constant_is_24():
    assert constants.MAX_JSON_NESTING_DEPTH == LIMIT


@pytest.mark.parametrize(
    "text, levels",
    [
        ("{}", 1),
        ('{"a": []}', 2),
        ('{"a": [{"b": "[[["}]}', 3),
    ],
)
def test_count_of_the_stated_examples(json_text, text, levels):
    assert json_text.nesting_exceeds(text, levels - 1) is True
    assert json_text.nesting_exceeds(text, levels) is False


def test_default_limit_accepts_24_and_refuses_25(json_text):
    assert json_text.nesting_exceeds(_brackets(LIMIT)) is False
    assert json_text.nesting_exceeds(_brackets(LIMIT + 1)) is True


def test_siblings_do_not_add_up(json_text):
    text = "[" + ",".join([_brackets(LIMIT - 1)] * 5) + "]"
    assert json_text.nesting_exceeds(text) is False


@pytest.mark.parametrize(
    "value",
    [
        "[" * 40,
        "{" * 40,
        'quote " then ' + "[" * 40,
        "backslash \\" + "[" * 40,
        'ends with backslash \\",' + "{" * 40,
    ],
)
def test_brackets_and_quotes_inside_text_are_not_counted(json_text, value):
    text = json.dumps({"name": value, value: 1})
    assert json_text.nesting_exceeds(text, 1) is False


def test_nesting_after_a_string_ending_in_a_backslash_is_counted(json_text):
    text = json.dumps({"a": "\\", "b": _nested_list(LIMIT)})
    assert json_text.nesting_exceeds(text) is True


@pytest.mark.parametrize("levels", [100_000, 1_000_000])
def test_very_deep_text_is_counted_without_an_error(json_text, levels):
    assert json_text.nesting_exceeds("[" * levels) is True
    assert json_text.nesting_exceeds(_brackets(levels)) is True


_TEXT = st.text(alphabet=st.sampled_from(list('[]{}"\\a ,:\n\u00e9')), max_size=8)
_JSON = st.recursive(
    st.none() | st.booleans() | st.integers(-1000, 1000) | _TEXT,
    lambda inner: st.lists(inner, max_size=3)
    | st.dictionaries(_TEXT, inner, max_size=3),
    max_leaves=20,
)


@given(value=_JSON, limit=st.integers(0, 6), ascii_only=st.booleans())
def test_count_agrees_with_an_independent_tree_count(value, limit, ascii_only):
    module = importlib.import_module("pixelart_creator.data.json_text")
    text = json.dumps(value, ensure_ascii=ascii_only)
    assert module.nesting_exceeds(text, limit) is (_tree_depth(value) > limit)


# --------------------------------------------------------------------------- #
# Reading a file                                                              #
# --------------------------------------------------------------------------- #


def test_read_returns_content_of_a_file_at_the_limit(json_text, tmp_path):
    path = tmp_path / "ok.json"
    path.write_text(_brackets(LIMIT), encoding="utf-8")
    assert json_text.read_json_file(path) == _nested_list(LIMIT)


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(b'{"a": "\xff"}', id="not-utf8"),
        pytest.param(_brackets(LIMIT + 1).encode(), id="25-levels"),
        pytest.param(_brackets(FAR_PAST).encode(), id="100000-levels"),
        pytest.param(b'{"a": ' + b"1" * 4301 + b"}", id="4301-digits"),
        pytest.param(b"{not json", id="not-json"),
    ],
)
def test_read_refuses_with_one_error(json_text, tmp_path, content):
    path = tmp_path / "bad.json"
    path.write_bytes(content)
    _refused(json_text.JsonTextError, lambda: json_text.read_json_file(path))


@pytest.mark.parametrize("levels", [LIMIT + 1, FAR_PAST])
def test_file_too_deep_never_reaches_the_parser(
    json_text, tmp_path, monkeypatch, levels
):
    """The count is made on the text, before parsing."""
    path = tmp_path / "deep.json"
    path.write_text(_brackets(levels), encoding="utf-8")
    parsed: list = []

    with monkeypatch.context() as patch:
        patch.setattr(json, "loads", lambda *a, **k: parsed.append(True))
        _refused(json_text.JsonNestingError, lambda: json_text.read_json_file(path))

    assert parsed == []


def test_read_refuses_an_impossible_file_name(json_text, tmp_path):
    path = tmp_path / "bad\x00name.json"
    _refused(json_text.JsonTextError, lambda: json_text.read_json_file(path))


def test_read_passes_a_missing_file_on_as_oserror(json_text, tmp_path):
    with pytest.raises(FileNotFoundError) as info:
        json_text.read_json_file(tmp_path / "absent.json")
    assert not isinstance(info.value, json_text.JsonTextError)


def test_nesting_error_is_a_text_error(json_text):
    assert issubclass(json_text.JsonNestingError, json_text.JsonTextError)
    assert issubclass(json_text.JsonTextError, ValueError)


# --------------------------------------------------------------------------- #
# Encoding                                                                    #
# --------------------------------------------------------------------------- #


def test_encode_at_the_limit_writes_as_the_writers_do(json_text):
    payload = {"a": _nested_list(LIMIT - 1), "name": "[[[\u00e9"}
    assert json_text.encode_json(payload) == json.dumps(payload)


@pytest.mark.parametrize("pairs", [LIMIT + 1, FAR_PAST])
def test_encode_refuses_content_too_deep(json_text, pairs):
    payload = _nested_list(pairs)
    _refused(json_text.JsonNestingError, lambda: json_text.encode_json(payload))


def _circular() -> list:
    value: list = []
    value.append(value)
    return value


@pytest.mark.parametrize(
    "make",
    [
        pytest.param(lambda: {"a": {1, 2}}, id="a-set"),
        pytest.param(lambda: {"a": object()}, id="an-object"),
        pytest.param(_circular, id="circular"),
    ],
)
def test_encode_refuses_other_unencodable_content(json_text, make):
    payload = make()
    error = _refused(json_text.JsonTextError, lambda: json_text.encode_json(payload))
    assert not isinstance(error, json_text.JsonNestingError)


# --------------------------------------------------------------------------- #
# Project files                                                               #
# --------------------------------------------------------------------------- #


def test_project_nested_exactly_24_reads_as_without_the_extra(tmp_path):
    """SC-PSI-D009-1, project row."""
    plain = pio.save_project(_document(), tmp_path / "art.pixproj")
    deep = _with_key(plain, LIMIT)
    assert _tree_depth(json.loads(deep.read_text(encoding="utf-8"))) == LIMIT
    assert pio.serialize(pio.load_project(deep)) == pio.serialize(
        pio.load_project(plain)
    )


@pytest.mark.parametrize("levels", [LIMIT + 1, FAR_PAST])
def test_project_nested_past_24_is_refused(tmp_path, levels):
    """SC-PSI-D009-2, project rows."""
    deep = _with_key(pio.save_project(_document(), tmp_path / "art.pixproj"), levels)
    error = _refused(pio.ProjectIOError, lambda: pio.load_project(deep))
    assert type(error) is pio.ProjectIOError


class _ForeignValueError(ValueError):
    """A ``ValueError`` that is not one of the shared reader's errors."""


def test_project_read_passes_on_a_value_error_that_is_not_the_readers(
    tmp_path, monkeypatch
):
    """The project reader converts the shared reader's error, not any ValueError."""
    path = pio.save_project(_document(), tmp_path / "art.pixproj")
    foreign = _ForeignValueError("not a fault of the text")

    def failing_read(target):
        raise foreign

    with monkeypatch.context() as patch:
        patch.setattr(pio, "read_json_file", failing_read)
        error = _refused(_ForeignValueError, lambda: pio.load_project(path))

    assert error is foreign


def _metadata_at_25_levels(doc: Document) -> None:
    # root (1) > "metadata" object (2) > 23 nested lists = 25 levels.
    doc.metadata["extra"] = _nested_list(LIMIT - 1)


def _fifteen_hundred_groups(doc: Document) -> None:
    node: Any = doc.frames[0].layers[0]
    for _ in range(1500):
        node = LayerGroup("g", [node])
    doc.frames[0].layers[0] = node


@pytest.mark.parametrize(
    "deepen",
    [
        pytest.param(_metadata_at_25_levels, id="25-levels"),
        pytest.param(_fifteen_hundred_groups, id="1500-nested-groups"),
    ],
)
def test_project_past_the_limit_is_not_saved(tmp_path, deepen):
    """SC-PSI-D009-9, project rows: the existing file and the folder stay."""
    target = pio.save_project(_document(), tmp_path / "art.pixproj")
    before = target.read_bytes()
    doc = _document()
    deepen(doc)

    error = _refused(pio.ProjectIOError, lambda: pio.save_project(doc, target))

    assert type(error).__name__ == "ProjectSaveCheckError"
    assert target.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["art.pixproj"]


def test_project_past_the_limit_creates_no_file_on_a_first_save(tmp_path):
    """REQ-PSI-DATA-009: none is created when there was none."""
    doc = _document()
    _metadata_at_25_levels(doc)
    _refused(
        pio.ProjectIOError, lambda: pio.save_project(doc, tmp_path / "new.pixproj")
    )
    assert list(tmp_path.iterdir()) == []


def test_deepest_product_content_saves_and_opens(tmp_path):
    """SC-PSI-D009-3: a project of 22 levels and a recording of 24."""
    doc = _deepest_document()
    project = pio.save_project(doc, tmp_path / "deep.pixproj")
    snapshot, blobs = snapshot_of(doc)
    recording_id = "ab" * 16
    session = TimelapseSession(
        schema_version=TIMELAPSE_IDENTITY_SCHEMA_VERSION,
        frames=(
            TimelapseFrame(
                index=0,
                command_id=0,
                snapshot_id="s0",
                frame_id=f"{recording_id}:0",
            ),
        ),
        recording_id=recording_id,
    )
    recording = save_session_payload(
        session, {"s0": snapshot}, blobs, tmp_path / "deep.pixtimelapse"
    )

    assert _tree_depth(json.loads(project.read_text(encoding="utf-8"))) == 22
    assert _tree_depth(json.loads(recording.read_text(encoding="utf-8"))) == 24

    loaded = load_session_payload(recording)
    for opened in (
        pio.load_project(project),
        document_of(loaded.snapshots["s0"], loaded.blobs),
    ):
        assert _without_ids(pio.serialize(opened)) == _without_ids(pio.serialize(doc))
        node = opened.frames[0].layers[0]
        groups = 0
        while isinstance(node, LayerGroup):
            groups += 1
            node = node.children[0]
        assert groups == constants.MAX_GROUP_NESTING_DEPTH
        assert node.mask is not None


def test_ninth_nested_group_is_neither_made_nor_opened(tmp_path):
    """SC-PSI-D009-4."""
    doc = _deepest_document()
    before = pio.serialize(doc)
    with pytest.raises(DocumentError):
        doc.make_group_command([0])
    assert pio.serialize(doc) == before

    path = pio.save_project(doc, tmp_path / "eight.pixproj")
    payload = json.loads(path.read_text(encoding="utf-8"))
    layers = payload["frames"][0]["layers"]
    wrapper = dict(layers[0])
    wrapper["children"] = [layers[0]]
    layers[0] = wrapper
    assert _tree_depth(payload) < LIMIT + 1
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(pio.ProjectIOError, match="MAX_GROUP_NESTING_DEPTH"):
        pio.load_project(path)


def test_brackets_inside_a_layer_name_are_not_counted(tmp_path):
    """SC-PSI-D009-7."""
    doc = _document()
    name = "[" * 30
    iter_layers(doc.frames[0].layers)[0].name = name
    path = pio.save_project(doc, tmp_path / "name.pixproj")
    assert iter_layers(pio.load_project(path).frames[0].layers)[0].name == name
