"""Damaged and too-deep recordings, Tiled maps and linked tilesets.

Covers REQ-PSI-DATA-008 and -009 for ``pixelart_creator.data.timelapse_io``
(both forms of recording, with and without a payload) and
``pixelart_creator.data.tiled_io`` (SC-PSI-D008-1 to -4, SC-PSI-D009-1, -2,
-8, -9 and -10, their recording and Tiled rows). Zero Qt; deterministic.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from pixelart_creator.data import tiled_io
from pixelart_creator.data import timelapse_io as tio
from pixelart_creator.data.project_io import ProjectIOError
from pixelart_creator.data.snapshot_store import snapshot_of
from pixelart_creator.data.tiled_io import (
    export_tilemap,
    read_tiled_json,
    write_tiled_json,
)
from pixelart_creator.data.timelapse_io import (
    TimelapseIOError,
    TimelapsePayloadTooLargeError,
)
from pixelart_creator.logic.content_hash import ContentHashError
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.tilemap import Tilemap, TilemapLayer
from pixelart_creator.logic.tileset import Tileset
from pixelart_creator.logic.timelapse import (
    TIMELAPSE_IDENTITY_SCHEMA_VERSION,
    TIMELAPSE_SCHEMA_VERSION,
    TimelapseFrame,
    TimelapseSession,
)

#: The limit the requirement states.
LIMIT = 24
FAR_PAST = 100_000
_RECORDING_ID = "cd" * 16
_FAULTS = ["not-utf8", "100000-levels", "4301-digits"]


# --------------------------------------------------------------------------- #
# Helpers                                                                     #
# --------------------------------------------------------------------------- #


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


def _file_depth(path: Path) -> int:
    return _tree_depth(json.loads(path.read_text(encoding="utf-8")))


def _brackets(pairs: int) -> str:
    return "[" * pairs + "]" * pairs


def _nested_list(pairs: int) -> list:
    value: list = []
    for _ in range(pairs - 1):
        value = [value]
    return value


def _with_extra(text: str, extra: bytes) -> bytes:
    """A good JSON object ``text`` with one extra key ``x``."""
    assert text.endswith("}")
    return text[:-1].encode("utf-8") + b', "x": ' + extra + b"}"


def _damaged(text: str, fault: str) -> bytes:
    extra = {
        "not-utf8": b'"\xff\xfe"',
        "100000-levels": _brackets(FAR_PAST - 1).encode(),
        "4301-digits": b"1" * 4301,
    }[fault]
    return _with_extra(text, extra)


def _refused(expected: type, action: Any) -> BaseException:
    """Run ``action``; it must raise exactly ``expected`` and nothing else."""
    try:
        action()
    except expected as exc:
        assert type(exc) is expected, f"raised the subclass {type(exc).__name__}"
        return exc
    except BaseException as exc:  # noqa: B036 - reported, never swallowed
        pytest.fail(
            f"escaped {type(exc).__name__} instead of {expected.__name__}: "
            f"{str(exc)[:200]}",
            pytrace=False,
        )
    pytest.fail(f"was accepted: no {expected.__name__} raised", pytrace=False)


def _snapshot() -> Any:
    return snapshot_of(Document(4, 3))


def _payload_session() -> TimelapseSession:
    return TimelapseSession(
        schema_version=TIMELAPSE_IDENTITY_SCHEMA_VERSION,
        frames=(
            TimelapseFrame(
                index=0,
                command_id=0,
                snapshot_id="s0",
                frame_id=f"{_RECORDING_ID}:0",
            ),
        ),
        recording_id=_RECORDING_ID,
    )


def _plain_recording(tmp_path: Path) -> Path:
    session = TimelapseSession(
        schema_version=TIMELAPSE_SCHEMA_VERSION,
        frames=(TimelapseFrame(index=0, command_id=0),),
    )
    return tio.save_session(session, tmp_path / "plain.pixtimelapse")


def _payload_recording(tmp_path: Path) -> Path:
    snapshot, blobs = _snapshot()
    return tio.save_session_payload(
        _payload_session(), {"s0": snapshot}, blobs, tmp_path / "pay.pixtimelapse"
    )


def _tilemap() -> Tilemap:
    tileset = Tileset(
        PixelBuffer(16, 16, ColorMode.RGBA), tile_width=16, tile_height=16, first_gid=1
    )
    tilemap = Tilemap(name="M", infinite=True, tile_width=16, tile_height=16)
    tilemap.tilesets.append(tileset)
    tilemap.layers.append(TilemapLayer("ground"))
    tilemap.make_stamp_command(0, 0, 0, 1).execute()
    return tilemap


def _tiled_map(tmp_path: Path) -> Path:
    return write_tiled_json(tmp_path / "plain.tmj", _tilemap())


def _contents(result: Any) -> Any:
    """A comparable view of whatever a reader returned."""
    if isinstance(result, Tilemap):
        return export_tilemap(result)
    return result


_KINDS = [
    pytest.param(_plain_recording, tio.load_session, TimelapseIOError, id="recording"),
    pytest.param(
        _payload_recording,
        tio.load_session_payload,
        TimelapseIOError,
        id="recording-with-payload",
    ),
    pytest.param(_tiled_map, read_tiled_json, ProjectIOError, id="tiled-map"),
]


# --------------------------------------------------------------------------- #
# Reading                                                                     #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("fault", _FAULTS)
@pytest.mark.parametrize("make, reader, error_type", _KINDS)
def test_undecodable_file_is_refused_as_unreadable(
    tmp_path, make, reader, error_type, fault
):
    """SC-PSI-D008-1; the 100000-level rows also belong to SC-PSI-D009-2."""
    text = make(tmp_path).read_text(encoding="utf-8")
    path = tmp_path / "broken"
    path.write_bytes(_damaged(text, fault))
    _refused(error_type, lambda: reader(path))


@pytest.mark.parametrize("make, reader, error_type", _KINDS)
def test_file_that_is_not_json_is_refused_as_today(tmp_path, make, reader, error_type):
    """The reference failure the undecodable cases are held to."""
    path = tmp_path / "broken"
    path.write_text("{not json", encoding="utf-8")
    _refused(error_type, lambda: reader(path))


@pytest.mark.parametrize("make, reader, error_type", _KINDS)
def test_well_formed_file_reads_as_before(tmp_path, make, reader, error_type):
    """SC-PSI-D008-2: what is read is what the product wrote."""
    path = make(tmp_path)
    result = reader(path)
    if isinstance(result, Tilemap):
        assert export_tilemap(result) == json.loads(path.read_text(encoding="utf-8"))
    elif isinstance(result, tio.TimelapsePayload):
        assert result.session == _payload_session()
        assert set(result.snapshots) == {"s0"}
        assert result.snapshots["s0"] == _snapshot()[0]
    else:
        assert result.schema_version == TIMELAPSE_SCHEMA_VERSION
        assert result.frames == (TimelapseFrame(index=0, command_id=0),)


@pytest.mark.parametrize("make, reader, error_type", _KINDS)
def test_file_nested_exactly_24_reads_as_without_the_extra(
    tmp_path, make, reader, error_type
):
    """SC-PSI-D009-1."""
    plain = make(tmp_path)
    deep = tmp_path / f"deep{plain.suffix}"
    deep.write_bytes(
        _with_extra(plain.read_text(encoding="utf-8"), _brackets(LIMIT - 1).encode())
    )
    assert _file_depth(deep) == LIMIT
    got, expected = reader(deep), reader(plain)
    if isinstance(got, Tilemap):
        # The importer keeps unknown map keys, so the extra is set aside.
        exported = export_tilemap(got)
        assert exported.pop("x") == _nested_list(LIMIT - 1)
        assert exported == _contents(expected)
    else:
        assert got == expected


@pytest.mark.parametrize("make, reader, error_type", _KINDS)
def test_file_nested_25_levels_is_refused(tmp_path, make, reader, error_type):
    """SC-PSI-D009-2, 25 levels."""
    text = make(tmp_path).read_text(encoding="utf-8")
    path = tmp_path / "deep"
    path.write_bytes(_with_extra(text, _brackets(LIMIT).encode()))
    assert _file_depth(path) == LIMIT + 1
    _refused(error_type, lambda: reader(path))


@pytest.mark.parametrize(
    "reader",
    [
        pytest.param(tio.load_session_payload, id="on-opening"),
        pytest.param(None, id="on-saving"),
    ],
)
def test_payload_over_the_size_bound_keeps_its_own_failure(
    tmp_path, monkeypatch, reader
):
    path = _payload_recording(tmp_path)
    before = path.read_bytes()
    snapshot, blobs = _snapshot()
    monkeypatch.setattr(tio, "TIMELAPSE_PAYLOAD_MAX_BYTES", 16)
    with pytest.raises(TimelapsePayloadTooLargeError):
        if reader is None:
            tio.save_session_payload(_payload_session(), {"s0": snapshot}, blobs, path)
        else:
            reader(path)
    assert path.read_bytes() == before


# --------------------------------------------------------------------------- #
# A stored body whose text has, or lacks, a UTF-8 form                        #
# --------------------------------------------------------------------------- #

_NAME_MARK = "layer-name-mark"


def _recording_with_layer_name(tmp_path: Path, name: str) -> Path:
    """A payload recording, saved by the product, whose stored layer is ``name``."""
    body, blobs = _snapshot()
    body["frames"][0]["layers"][0]["name"] = name
    return tio.save_session_payload(
        _payload_session(), {"s0": body}, blobs, tmp_path / "named.pixtimelapse"
    )


def test_stored_body_with_half_a_surrogate_pair_is_refused(tmp_path):
    """REQ-P9-DATA-004, SC-D004-5: a malformed payload changes nothing."""
    path = _recording_with_layer_name(tmp_path, _NAME_MARK)
    saved = path.read_bytes()
    mark = f'"{_NAME_MARK}"'.encode("ascii")
    assert saved.count(mark) == 1
    path.write_bytes(saved.replace(mark, b'"\\ud800"'))
    before = path.read_bytes()
    stored = json.loads(before.decode("utf-8"))
    assert stored["snapshots"]["s0"]["frames"][0]["layers"][0]["name"] == "\ud800"

    error = _refused(TimelapseIOError, lambda: tio.load_session_payload(path))

    assert isinstance(error.__cause__, UnicodeEncodeError)
    assert path.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["named.pixtimelapse"]


def test_stored_body_with_a_complete_surrogate_pair_opens(tmp_path):
    """REQ-P9-DATA-004: one character outside the basic range is good content."""
    name = "\U0001f600"
    path = _recording_with_layer_name(tmp_path, name)

    opened = tio.load_session_payload(path)

    assert opened.session == _payload_session()
    assert opened.snapshots["s0"]["frames"][0]["layers"][0]["name"] == name


def test_stored_body_holding_a_value_that_is_not_json_is_refused():
    """REQ-P9-DATA-004: the payload is type-checked; a malformed one is refused.

    No file can hold such a value, so the case is reached only by a caller of
    ``deserialize_payload`` that hands it a dict it has changed itself.
    """
    body, blobs = _snapshot()
    payload = tio.serialize_payload(_payload_session(), {"s0": body}, blobs)
    assert tio.deserialize_payload(payload).session == _payload_session()
    payload["snapshots"]["s0"]["extra"] = {1, 2}

    error = _refused(TimelapseIOError, lambda: tio.deserialize_payload(payload))

    assert isinstance(error.__cause__, ContentHashError)


# --------------------------------------------------------------------------- #
# A Tiled map from another program                                            #
# --------------------------------------------------------------------------- #


def _grouped_map(tmp_path: Path, groups: int) -> Path:
    """An infinite map with plain cell lists inside ``groups`` group layers."""
    data = json.loads(_tiled_map(tmp_path).read_text(encoding="utf-8"))
    layer = data["layers"][0]
    for number in range(groups):
        layer = {"type": "group", "name": f"g{number}", "layers": [layer]}
    data["layers"] = [layer]
    path = tmp_path / "grouped.tmj"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_map_inside_9_group_layers_imports(tmp_path):
    """SC-PSI-D009-8, 24 levels."""
    path = _grouped_map(tmp_path, 9)
    assert _file_depth(path) == 24
    assert read_tiled_json(path).tiled_passthrough["layers"][0]["kind"] == "other"


def test_map_inside_10_group_layers_is_refused(tmp_path):
    """SC-PSI-D009-8, 26 levels."""
    path = _grouped_map(tmp_path, 10)
    assert _file_depth(path) == 26
    _refused(ProjectIOError, lambda: read_tiled_json(path))


# --------------------------------------------------------------------------- #
# Linked tileset files                                                        #
# --------------------------------------------------------------------------- #

_TILESET = {
    "name": "linked",
    "tilewidth": 16,
    "tileheight": 16,
    "imagewidth": 16,
    "imageheight": 16,
}


def _linking_map(tmp_path: Path, name: str, extra_map_levels: int = 0) -> Path:
    """A map with its embedded tileset and a link to a second one, ``name``."""
    data = json.loads(_tiled_map(tmp_path).read_text(encoding="utf-8"))
    data["tilesets"].append({"firstgid": 2, "source": name})
    if extra_map_levels:
        data["x"] = _nested_list(extra_map_levels - 1)
    path = tmp_path / "linking.tmj"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _tileset_bytes(fault: str) -> bytes:
    text = json.dumps(_TILESET)
    if fault == "good":
        return text.encode("utf-8")
    if fault == "not-json":
        return b"{not json"
    if fault == "24-levels":
        return _with_extra(text, _brackets(LIMIT - 1).encode())
    if fault == "25-levels":
        return _with_extra(text, _brackets(LIMIT).encode())
    return _damaged(text, fault)


@pytest.mark.parametrize("fault", _FAULTS)
def test_unreadable_linked_tileset_refuses_the_map(tmp_path, fault):
    """SC-PSI-D008-3, the three content rows."""
    (tmp_path / "tiles.tsj").write_bytes(_tileset_bytes(fault))
    path = _linking_map(tmp_path, "tiles.tsj")
    _refused(ProjectIOError, lambda: read_tiled_json(path))


def test_link_name_with_a_null_character_refuses_the_map(tmp_path):
    """SC-PSI-D008-3, the impossible name."""
    path = _linking_map(tmp_path, "tiles\x00.tsj")
    _refused(ProjectIOError, lambda: read_tiled_json(path))


@pytest.mark.parametrize("fault", ["not-json", "missing"])
def test_linked_tileset_refused_today_stays_refused(tmp_path, fault):
    """The reference failure for SC-PSI-D008-3."""
    if fault != "missing":
        (tmp_path / "tiles.tsj").write_bytes(_tileset_bytes(fault))
    path = _linking_map(tmp_path, "tiles.tsj")
    _refused(ProjectIOError, lambda: read_tiled_json(path))


def test_map_with_a_good_linked_tileset_imports_as_before(tmp_path):
    """SC-PSI-D008-4."""
    (tmp_path / "tiles.tsj").write_bytes(_tileset_bytes("good"))
    tilemap = read_tiled_json(_linking_map(tmp_path, "tiles.tsj"))
    assert [(t.first_gid, t.name) for t in tilemap.tilesets][1] == (2, "linked")
    assert len(tilemap.tilesets) == 2
    assert sorted(tilemap.layers[0].cells()) == sorted(_tilemap().layers[0].cells())


@pytest.mark.parametrize("map_levels", [0, LIMIT], ids=["shallow-map", "map-at-24"])
def test_linked_tileset_at_24_levels_imports(tmp_path, map_levels):
    """SC-PSI-D009-10, 24 levels: each file is counted on its own."""
    linked = tmp_path / "tiles.tsj"
    linked.write_bytes(_tileset_bytes("24-levels"))
    path = _linking_map(tmp_path, "tiles.tsj", extra_map_levels=map_levels)
    assert _file_depth(linked) == LIMIT
    assert _file_depth(path) == (map_levels or 6)
    assert len(read_tiled_json(path).tilesets) == 2


def test_linked_tileset_at_25_levels_refuses_the_map(tmp_path):
    """SC-PSI-D009-10, 25 levels."""
    linked = tmp_path / "tiles.tsj"
    linked.write_bytes(_tileset_bytes("25-levels"))
    path = _linking_map(tmp_path, "tiles.tsj")
    assert _file_depth(linked) == LIMIT + 1
    assert _file_depth(path) < LIMIT
    _refused(ProjectIOError, lambda: read_tiled_json(path))


# --------------------------------------------------------------------------- #
# Saving and exporting                                                        #
# --------------------------------------------------------------------------- #


def _body_at_25_levels(body: dict) -> None:
    # root (1) > "snapshots" (2) > body (3) > 22 nested lists = 25 levels.
    body["extra"] = _nested_list(LIMIT - 2)


def _body_with_10000_groups(body: dict) -> None:
    layers = body["frames"][0]["layers"]
    node = layers[0]
    for _ in range(10_000):
        node = {"kind": "group", "name": "g", "children": [node]}
    layers[0] = node


@pytest.mark.parametrize(
    "deepen",
    [
        pytest.param(_body_at_25_levels, id="25-levels"),
        pytest.param(_body_with_10000_groups, id="10000-nested-groups"),
    ],
)
def test_recording_past_the_limit_is_not_saved(tmp_path, deepen):
    """SC-PSI-D009-9, recording rows."""
    target = _payload_recording(tmp_path)
    before = target.read_bytes()
    body, blobs = _snapshot()
    deepen(body)

    _refused(
        TimelapseIOError,
        lambda: tio.save_session_payload(
            _payload_session(), {"s0": body}, blobs, target
        ),
    )

    assert target.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["pay.pixtimelapse"]


def _map_at_25_levels() -> Tilemap:
    tilemap = _tilemap()
    tilemap.tiled_passthrough = {
        # root (1) > 24 nested lists = 25 levels.
        "map_extra": {"x": _nested_list(LIMIT)},
        "tileset_extra": [],
        "layers": [{"kind": "tile", "index": 0, "extra": {}}],
    }
    return tilemap


def _map_with_10000_group_layers() -> Tilemap:
    tilemap = _tilemap()
    node: dict = {"type": "group", "name": "g", "layers": []}
    for _ in range(9_999):
        node = {"type": "group", "name": "g", "layers": [node]}
    tilemap.tiled_passthrough = {
        "map_extra": {},
        "tileset_extra": [],
        "layers": [
            {"kind": "tile", "index": 0, "extra": {}},
            {"kind": "other", "raw": node},
        ],
    }
    return tilemap


@pytest.mark.parametrize(
    "make_map",
    [
        pytest.param(_map_at_25_levels, id="25-levels"),
        pytest.param(_map_with_10000_group_layers, id="10000-group-layers"),
    ],
)
def test_map_past_the_limit_is_not_exported(tmp_path, make_map):
    """SC-PSI-D009-9, Tiled rows."""
    target = write_tiled_json(tmp_path / "good.tmj", _tilemap())
    before = target.read_bytes()
    tilemap = make_map()

    _refused(ProjectIOError, lambda: write_tiled_json(target, tilemap))

    assert target.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["good.tmj"]


# --------------------------------------------------------------------------- #
# The writers, when the content cannot be built, measured or encoded           #
# --------------------------------------------------------------------------- #


def _too_deep_to_handle(*args: Any, **kwargs: Any) -> Any:
    raise RecursionError("maximum recursion depth exceeded")


def test_map_too_deep_to_build_is_not_exported(tmp_path, monkeypatch):
    """REQ-PSI-DATA-009: no failure of another kind comes out of the save."""
    target = write_tiled_json(tmp_path / "good.tmj", _tilemap())
    before = target.read_bytes()
    monkeypatch.setattr(tiled_io, "export_tilemap", _too_deep_to_handle)

    _refused(ProjectIOError, lambda: write_tiled_json(target, _tilemap()))

    assert target.read_bytes() == before


def test_map_content_that_is_not_json_is_not_exported(tmp_path):
    """The writer keeps its own failure type for content it cannot encode."""
    target = write_tiled_json(tmp_path / "good.tmj", _tilemap())
    before = target.read_bytes()
    tilemap = _tilemap()
    tilemap.tiled_passthrough = {
        "map_extra": {"x": {1, 2}},
        "tileset_extra": [],
        "layers": [{"kind": "tile", "index": 0, "extra": {}}],
    }

    _refused(ProjectIOError, lambda: write_tiled_json(target, tilemap))

    assert target.read_bytes() == before


def test_recording_too_deep_to_measure_is_not_saved(tmp_path, monkeypatch):
    """REQ-PSI-DATA-009: no failure of another kind comes out of the save."""
    target = _payload_recording(tmp_path)
    before = target.read_bytes()
    snapshot, blobs = _snapshot()
    monkeypatch.setattr(tio, "_require_payload_size", _too_deep_to_handle)

    _refused(
        TimelapseIOError,
        lambda: tio.save_session_payload(
            _payload_session(), {"s0": snapshot}, blobs, target
        ),
    )

    assert target.read_bytes() == before


# --------------------------------------------------------------------------- #
# The recording's own file: missing, or a name that cannot exist               #
# --------------------------------------------------------------------------- #

_RECORDING_READERS = [
    pytest.param(tio.load_session, id="recording"),
    pytest.param(tio.load_session_payload, id="recording-with-payload"),
]


@pytest.mark.parametrize("reader", _RECORDING_READERS)
def test_missing_recording_is_refused_and_keeps_the_system_error(tmp_path, reader):
    """The reader keeps its own failure, with the system's error as its cause."""
    path = tmp_path / "gone.pixtimelapse"

    error = _refused(TimelapseIOError, lambda: reader(path))

    assert isinstance(error.__cause__, OSError)


@pytest.mark.parametrize("reader", _RECORDING_READERS)
def test_recording_name_with_a_null_character_is_refused(tmp_path, reader):
    """REQ-PSI-DATA-008: the reader's own failure, caused by a ``ValueError``."""
    path = tmp_path / "rec\x00.pixtimelapse"

    error = _refused(TimelapseIOError, lambda: reader(path))

    assert isinstance(error.__cause__, ValueError)


# --------------------------------------------------------------------------- #
# Resolving a linked tileset's name                                            #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("error_type", [ValueError, OSError])
def test_link_name_the_system_cannot_resolve_refuses_the_map(
    tmp_path, monkeypatch, error_type
):
    """SC-PSI-D008-3 on the systems where resolving the name itself fails."""
    (tmp_path / "tiles.tsj").write_bytes(_tileset_bytes("good"))
    path = _linking_map(tmp_path, "tiles.tsj")
    real_resolve = Path.resolve

    def resolve(self, *args, **kwargs):
        if self.name == "tiles.tsj":
            raise error_type("the system refuses this name")
        return real_resolve(self, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", resolve)

    _refused(ProjectIOError, lambda: read_tiled_json(path))


# --------------------------------------------------------------------------- #
# A bare ValueError is not converted around the shared calls                   #
# --------------------------------------------------------------------------- #


def _bare_value_error(*args: Any, **kwargs: Any) -> Any:
    raise ValueError("not the shared module's failure")


@pytest.mark.parametrize("make, reader, error_type", _KINDS)
def test_reader_does_not_convert_a_bare_value_error(
    tmp_path, monkeypatch, make, reader, error_type
):
    """A wide clause would swallow the failures that have their own notices."""
    path = make(tmp_path)
    module = tiled_io if reader is read_tiled_json else tio
    monkeypatch.setattr(module, "read_json_file", _bare_value_error)

    _refused(ValueError, lambda: reader(path))


def test_linked_tileset_read_does_not_convert_a_bare_value_error(tmp_path, monkeypatch):
    (tmp_path / "tiles.tsj").write_bytes(_tileset_bytes("good"))
    path = _linking_map(tmp_path, "tiles.tsj")
    real_read = tiled_io.read_json_file

    def read(target):
        if target.name == "tiles.tsj":
            _bare_value_error()
        return real_read(target)

    monkeypatch.setattr(tiled_io, "read_json_file", read)

    _refused(ValueError, lambda: read_tiled_json(path))


# --------------------------------------------------------------------------- #
# A payload exactly at the size bound                                          #
# --------------------------------------------------------------------------- #


def test_payload_exactly_at_the_size_bound_is_saved_and_opened(tmp_path, monkeypatch):
    """REQ-P9-DATA-004: only a payload that would exceed the bound is refused."""
    path = _payload_recording(tmp_path)
    size = path.stat().st_size
    snapshot, blobs = _snapshot()
    monkeypatch.setattr(tio, "TIMELAPSE_PAYLOAD_MAX_BYTES", size)

    tio.save_session_payload(_payload_session(), {"s0": snapshot}, blobs, path)

    assert path.stat().st_size == size
    assert tio.load_session_payload(path).session == _payload_session()

    monkeypatch.setattr(tio, "TIMELAPSE_PAYLOAD_MAX_BYTES", size - 1)
    with pytest.raises(TimelapsePayloadTooLargeError):
        tio.load_session_payload(path)
    with pytest.raises(TimelapsePayloadTooLargeError):
        tio.save_session_payload(_payload_session(), {"s0": snapshot}, blobs, path)
