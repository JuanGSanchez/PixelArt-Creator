"""A tilemap layer's logical plane survives save and load (``.pixproj``).

A tilemap layer keeps its logical placement plane while Auto-tile (Blob-47) is
switched off, and switching it on again uses that plane. Saving as ``.pixproj``
and reopening between "off" and "on" must therefore make no difference compared
with not saving: the logical and display planes are the same, cell for cell.
The plane is written and read whether or not an auto-tile ruleset is set.

What is pinned here:

* off -> save -> reopen -> on, with no edits: the logical plane is unchanged;
* stamps placed while off: the result equals the same steps without the save;
* the writer emits the plane for a layer with no ruleset, and the loader applies
  a plane that is present whether or not a ruleset is;
* a tilemap that never had auto-tile serialises exactly as the build at main
  ``b85ad06`` did, and a layer with an empty plane writes no plane key;
* a tilemap project written by ``b85ad06`` still loads with its tiles unchanged
  and re-saves identically;
* a malformed plane raises :class:`ProjectIOError` (never a silent empty plane),
  with or without a ruleset.

The fixture ``fixtures/tilemap_logical_plane_b85ad06.pixproj`` was written by the
``b85ad06`` serialiser: ``git archive b85ad06 pixelart_creator`` was extracted
under the project temp root, and a throw-away script put that extraction first on
``sys.path``, imported this module from its file path and called
:func:`fixture_document` and ``save_project`` (the extraction was deleted
afterwards). ``FIXTURE_SHA256`` is the sha256 of the file's bytes.

Chunk payloads are zlib streams, and the bytes of a zlib stream depend on the
zlib build, not on the serialiser. The byte-identity comparisons therefore replace
each chunk payload by the uncompressed bytes it decodes to (see
:func:`canonical_text`) and compare the rest of the JSON text exactly, key order
included. ``LITERAL_ONLY_CANONICAL_SHA256`` was computed that way from the
``b85ad06`` serialiser's output for :func:`literal_only_document`.

Zero Qt.
"""

from __future__ import annotations

import base64
import copy
import hashlib
import json
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

import numpy as np
import pytest

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic import constants
from pixelart_creator.logic.autotile import BLOB_TILE_COUNT, AutotileRuleset
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.tilemap import (
    FLIPPED_HORIZONTALLY_FLAG,
    Tilemap,
    TilemapLayer,
)
from pixelart_creator.logic.tileset import Tileset

FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "tilemap_logical_plane_b85ad06.pixproj"
)
FIXTURE_ORIGIN_COMMIT = "b85ad06"
FIXTURE_SHA256 = "f41e9d67cb891388434d49b4a2261d13cb0d953e974d100e0e55928f8794538e"
LITERAL_ONLY_CANONICAL_SHA256 = (
    "cb332ed578bc61c974c1a5a9b5df588a9022ea931f01b17741884f25b87a040a"
)

RED = (255, 0, 0, 255)
BLUE = (0, 0, 255, 255)
TERRAIN_GID = 1

Plane = Dict[Tuple[int, int], int]


# --------------------------------------------------------------------------- #
# Builders (also used to write the fixture with the b85ad06 serialiser)        #
# --------------------------------------------------------------------------- #


def _two_tile_source() -> PixelBuffer:
    src = PixelBuffer(32, 16, ColorMode.RGBA)
    src.fill_rect(0, 0, 16, 16, RED)
    src.fill_rect(16, 0, 16, 16, BLUE)
    return src


def _ruleset() -> AutotileRuleset:
    return AutotileRuleset(TERRAIN_GID, list(range(1, 1 + BLOB_TILE_COUNT)))


def _new_tilemap(doc: Document) -> Tilemap:
    tileset = Tileset(_two_tile_source(), tile_width=16, tile_height=16, first_gid=1)
    doc.tilesets.append(tileset)
    tilemap = Tilemap(name="World", tile_width=16, tile_height=16)
    tilemap.tilesets.append(tileset)
    doc.tilemaps.append(tilemap)
    return tilemap


def _paint(tilemap: Tilemap, layer_index: int, cells: Any, gid: int) -> None:
    for x, y in cells:
        tilemap.make_stamp_command(layer_index, x, y, gid).execute()


# Cells that cross chunk borders, including negative coordinates.
PAINTED = ((5, 5), (6, 5), (5, 6), (-1, -1), (20, 3))


def auto_document() -> Document:
    """A document whose one tilemap layer is auto-tiled with a painted plane."""
    doc = Document(8, 8)
    tilemap = _new_tilemap(doc)
    tilemap.layers.append(TilemapLayer("auto", autotile=_ruleset()))
    _paint(tilemap, 0, PAINTED, TERRAIN_GID)
    return doc


def literal_only_document() -> Document:
    """A tilemap that never had auto-tile: two literal layers."""
    doc = Document(8, 8)
    tilemap = _new_tilemap(doc)
    tilemap.layers.append(TilemapLayer("ground", opacity=0.75))
    tilemap.layers.append(TilemapLayer("props", visible=False))
    _paint(tilemap, 0, ((0, 0), (3, 4), (-3, -2)), 1)
    tilemap.make_stamp_command(0, 1, 0, 2 | FLIPPED_HORIZONTALLY_FLAG).execute()
    _paint(tilemap, 1, ((7, 7), (40, -20)), 2)
    return doc


def fixture_document() -> Document:
    """The document the fixture holds: literal, auto-tiled and switched-off layers."""
    doc = literal_only_document()
    tilemap = doc.tilemaps[0]
    tilemap.layers.append(TilemapLayer("auto", autotile=_ruleset()))
    _paint(tilemap, 2, PAINTED, TERRAIN_GID)
    tilemap.layers.append(TilemapLayer("was_auto", autotile=_ruleset()))
    _paint(tilemap, 3, ((2, 2), (3, 2), (2, 3)), TERRAIN_GID)
    tilemap.layers[3].autotile = None  # switched off: display stays, plane is held
    return doc


def logical_plane(layer: TilemapLayer) -> Plane:
    """Every non-empty cell of the layer's logical plane, whatever auto-tile says."""
    return {(x, y): gid for x, y, gid in layer._logical.cells()}


def display_plane(layer: TilemapLayer) -> Plane:
    """Every non-empty cell of the layer's display plane."""
    return {(x, y): gid for x, y, gid in layer.cells()}


def _round_trip(doc: Document, tmp_path: Path) -> Document:
    return pio.load_project(pio.save_project(doc, tmp_path / "proj"))


def _encode_chunk(values: Dict[Tuple[int, int], int]) -> str:
    chunk = np.zeros(
        (constants.TILEMAP_CHUNK_SIZE, constants.TILEMAP_CHUNK_SIZE), dtype="<u4"
    )
    for (col, row), gid in values.items():
        chunk[row, col] = gid
    return base64.b64encode(zlib.compress(chunk.tobytes())).decode("ascii")


def _decode_chunk_cells(entries: Any) -> Plane:
    size = constants.TILEMAP_CHUNK_SIZE
    cells: Plane = {}
    for entry in entries:
        raw = zlib.decompress(base64.b64decode(entry["data"], validate=True))
        values = np.frombuffer(raw, dtype="<u4").reshape((size, size))
        for row, col in np.argwhere(values != 0):
            cells[(entry["cx"] * size + int(col), entry["cy"] * size + int(row))] = int(
                values[row, col]
            )
    return cells


def _inflate(text: str) -> str:
    try:
        return zlib.decompress(base64.b64decode(text, validate=True)).hex()
    except ValueError, zlib.error:
        return text


def _normalise(node: Any, key: Optional[str] = None) -> Any:
    if isinstance(node, dict):
        return {k: _normalise(v, k) for k, v in node.items()}
    if isinstance(node, list):
        return [_normalise(v, key) for v in node]
    if isinstance(node, str) and key in ("data", "source"):
        return _inflate(node)
    return node


def canonical_text(payload: Dict[str, Any]) -> str:
    """JSON text of ``payload`` with each zlib payload replaced by its raw bytes."""
    return json.dumps(_normalise(payload))


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _tilemap_layer_payload(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    layer: Dict[str, Any] = payload["tilemaps"][0]["layers"][index]
    return layer


# --------------------------------------------------------------------------- #
# Off -> save -> reopen -> on, with no edits                                   #
# --------------------------------------------------------------------------- #


class TestSwitchedOffSaveReopenOn:
    def test_logical_plane_unchanged_across_off_save_reopen_on(self, tmp_path):
        doc = auto_document()
        layer = doc.tilemaps[0].layers[0]
        before = logical_plane(layer)
        assert before  # the plane is really painted

        layer.autotile = None  # auto-tile switched off
        loaded = _round_trip(doc, tmp_path)
        reopened = loaded.tilemaps[0].layers[0]
        reopened.autotile = _ruleset()  # auto-tile switched on again

        assert logical_plane(reopened) == before
        box = range(-3, 24)
        assert {(x, y): reopened.get_logical(x, y) for x in box for y in box} == {
            (x, y): layer._logical.get(x, y) for x in box for y in box
        }

    def test_display_plane_unchanged_across_off_save_reopen(self, tmp_path):
        doc = auto_document()
        layer = doc.tilemaps[0].layers[0]
        before = display_plane(layer)
        layer.autotile = None
        reopened = _round_trip(doc, tmp_path).tilemaps[0].layers[0]
        assert display_plane(reopened) == before

    def test_edit_after_switching_on_matches_the_unsaved_session(self, tmp_path):
        def run(save: bool) -> Tuple[Plane, Plane]:
            doc = auto_document()
            doc.tilemaps[0].layers[0].autotile = None
            if save:
                doc = _round_trip(doc, tmp_path)
            tilemap = doc.tilemaps[0]
            tilemap.layers[0].autotile = _ruleset()
            tilemap.make_stamp_command(0, 6, 6, TERRAIN_GID).execute()
            return logical_plane(tilemap.layers[0]), display_plane(tilemap.layers[0])

        assert run(save=True) == run(save=False)


# --------------------------------------------------------------------------- #
# Stamps placed while off: the oracle is the same steps without the save      #
# --------------------------------------------------------------------------- #


def _stamp_while_off(tmp_path: Path, *, save: bool) -> TilemapLayer:
    doc = auto_document()
    tilemap = doc.tilemaps[0]
    tilemap.layers[0].autotile = None
    tilemap.make_stamp_command(0, 10, 10, 2).execute()
    tilemap.make_stamp_command(0, 11, 10, 1).execute()
    if save:
        doc = _round_trip(doc, tmp_path)
    layer = doc.tilemaps[0].layers[0]
    layer.autotile = _ruleset()
    return layer


class TestStampsWhileOff:
    def test_unsaved_steps_keep_the_painted_plane_and_show_the_stamps(self, tmp_path):
        # The oracle must be meaningful: the plane is there and the stamps show.
        layer = _stamp_while_off(tmp_path, save=False)
        assert logical_plane(layer) == {cell: TERRAIN_GID for cell in PAINTED}
        assert display_plane(layer)[(10, 10)] == 2
        assert display_plane(layer)[(11, 10)] == 1

    def test_logical_plane_equals_the_unsaved_oracle(self, tmp_path):
        saved = _stamp_while_off(tmp_path, save=True)
        oracle = _stamp_while_off(tmp_path, save=False)
        assert logical_plane(saved) == logical_plane(oracle)

    def test_display_plane_equals_the_unsaved_oracle(self, tmp_path):
        saved = _stamp_while_off(tmp_path, save=True)
        oracle = _stamp_while_off(tmp_path, save=False)
        assert display_plane(saved) == display_plane(oracle)


# --------------------------------------------------------------------------- #
# Writer                                                                       #
# --------------------------------------------------------------------------- #


class TestSerialiseWritesThePlane:
    def test_plane_is_written_for_a_layer_with_no_ruleset(self):
        doc = auto_document()
        layer = doc.tilemaps[0].layers[0]
        layer.autotile = None
        written = _tilemap_layer_payload(pio.serialize(doc), 0)

        assert "autotile" not in written
        assert "logical_chunks" in written
        assert _decode_chunk_cells(written["logical_chunks"]) == logical_plane(layer)

    def test_plane_and_ruleset_are_written_for_a_layer_with_a_ruleset(self):
        doc = auto_document()
        layer = doc.tilemaps[0].layers[0]
        written = _tilemap_layer_payload(pio.serialize(doc), 0)

        assert written["autotile"]["terrain_gid"] == TERRAIN_GID
        assert _decode_chunk_cells(written["logical_chunks"]) == logical_plane(layer)

    def test_layer_that_never_had_auto_tile_writes_no_plane_key(self):
        for index in (0, 1):
            written = _tilemap_layer_payload(
                pio.serialize(literal_only_document()), index
            )
            assert "logical_chunks" not in written
            assert "autotile" not in written

    def test_emptied_plane_writes_no_plane_key(self):
        doc = auto_document()
        tilemap = doc.tilemaps[0]
        layer = tilemap.layers[0]
        for x, y in PAINTED:
            tilemap.make_erase_command(0, x, y).execute()
        assert logical_plane(layer) == {}
        layer.autotile = None
        assert "logical_chunks" not in _tilemap_layer_payload(pio.serialize(doc), 0)


class TestByteIdentityWithTheEarlierBuild:
    def test_tilemap_that_never_had_auto_tile_serialises_as_at_b85ad06(self):
        text = canonical_text(pio.serialize(literal_only_document()))
        assert _sha256_text(text) == LITERAL_ONLY_CANONICAL_SHA256

    def test_empty_plane_after_auto_tile_serialises_as_a_literal_layer(self):
        # A layer switched on then off with nothing painted is written like a
        # layer that never had auto-tile.
        doc = literal_only_document()
        reference = canonical_text(pio.serialize(doc))
        doc.tilemaps[0].layers[0].autotile = _ruleset()
        doc.tilemaps[0].layers[0].autotile = None
        assert canonical_text(pio.serialize(doc)) == reference


# --------------------------------------------------------------------------- #
# Reader                                                                       #
# --------------------------------------------------------------------------- #


def _payload_with_plane(*, with_ruleset: bool) -> Dict[str, Any]:
    """A saved payload whose first layer carries a plane; the ruleset is optional.

    Built by hand so it does not depend on what the writer emits.
    """
    payload = pio.serialize(literal_only_document())
    layer = _tilemap_layer_payload(payload, 0)
    layer["logical_chunks"] = [
        {"cx": 0, "cy": 0, "data": _encode_chunk({(2, 3): 1, (4, 3): 1})}
    ]
    if with_ruleset:
        layer["autotile"] = {
            "terrain_gid": TERRAIN_GID,
            "frame_gids": list(range(1, 1 + BLOB_TILE_COUNT)),
        }
    return payload


class TestDeserialiseReadsThePlane:
    def test_plane_is_applied_when_there_is_no_ruleset(self):
        loaded = pio.deserialize(_payload_with_plane(with_ruleset=False))
        layer = loaded.tilemaps[0].layers[0]
        assert layer.autotile is None
        assert logical_plane(layer) == {(2, 3): 1, (4, 3): 1}

    def test_plane_is_applied_when_there_is_a_ruleset(self):
        loaded = pio.deserialize(_payload_with_plane(with_ruleset=True))
        layer = loaded.tilemaps[0].layers[0]
        assert layer.autotile is not None
        assert logical_plane(layer) == {(2, 3): 1, (4, 3): 1}

    def test_display_cells_are_unaffected_by_the_plane(self):
        plain = pio.deserialize(pio.serialize(literal_only_document()))
        with_plane = pio.deserialize(_payload_with_plane(with_ruleset=False))
        assert display_plane(with_plane.tilemaps[0].layers[0]) == display_plane(
            plain.tilemaps[0].layers[0]
        )


# --------------------------------------------------------------------------- #
# A project written by the b85ad06 serialiser                                  #
# --------------------------------------------------------------------------- #


def _fixture_payload() -> Dict[str, Any]:
    payload: Dict[str, Any] = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    return payload


class TestProjectWrittenAtB85ad06:
    def test_fixture_bytes_are_the_recorded_file(self):
        digest = hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest()
        assert digest == FIXTURE_SHA256, FIXTURE_ORIGIN_COMMIT

    def test_fixture_was_written_without_a_plane_for_the_switched_off_layer(self):
        payload = _fixture_payload()
        assert payload["version"] == 6 == pio.FORMAT_VERSION
        off = _tilemap_layer_payload(payload, 3)
        assert off["name"] == "was_auto"
        assert "autotile" not in off
        assert "logical_chunks" not in off
        assert "logical_chunks" in _tilemap_layer_payload(payload, 2)

    def test_literal_tiles_load_unchanged(self):
        ground = pio.load_project(FIXTURE_PATH).tilemaps[0].layers[0]
        assert ground.name == "ground"
        assert ground.opacity == 0.75
        assert display_plane(ground) == {
            (0, 0): 1,
            (1, 0): 2 | FLIPPED_HORIZONTALLY_FLAG,
            (3, 4): 1,
            (-3, -2): 1,
        }

    def test_every_layer_loads_with_its_tiles_unchanged(self):
        loaded = pio.load_project(FIXTURE_PATH).tilemaps[0]
        expected = fixture_document().tilemaps[0]
        assert [layer.name for layer in loaded.layers] == [
            layer.name for layer in expected.layers
        ]
        for got, want in zip(loaded.layers, expected.layers):
            assert display_plane(got) == display_plane(want), got.name

    def test_auto_tiled_layer_loads_with_its_plane_and_ruleset(self):
        auto = pio.load_project(FIXTURE_PATH).tilemaps[0].layers[2]
        assert auto.autotile == _ruleset()
        assert logical_plane(auto) == {cell: TERRAIN_GID for cell in PAINTED}

    def test_switched_off_layer_loads_with_its_display_and_no_plane(self):
        # The older file never recorded the plane: nothing to recover, and the
        # loader must not invent one.
        off = pio.load_project(FIXTURE_PATH).tilemaps[0].layers[3]
        assert off.autotile is None
        assert logical_plane(off) == {}
        assert display_plane(off) == display_plane(
            fixture_document().tilemaps[0].layers[3]
        )

    def test_resaving_the_loaded_project_reproduces_the_fixture(self):
        resaved = pio.serialize(pio.load_project(FIXTURE_PATH))
        assert canonical_text(resaved) == canonical_text(_fixture_payload())


# --------------------------------------------------------------------------- #
# A malformed plane is an error, never a silent empty plane                    #
# --------------------------------------------------------------------------- #

_CS = constants.TILEMAP_CHUNK_SIZE
_VALID = _encode_chunk({(1, 1): 1})

_MALFORMED: Dict[str, Callable[[], Any]] = {
    "not_a_list": lambda: {"cx": 0, "cy": 0, "data": _VALID},
    "entry_not_an_object": lambda: [5],
    "missing_cx": lambda: [{"cy": 0, "data": _VALID}],
    "cx_not_an_int": lambda: [{"cx": "0", "cy": 0, "data": _VALID}],
    "data_not_a_string": lambda: [{"cx": 0, "cy": 0, "data": 5}],
    "data_not_base64": lambda: [{"cx": 0, "cy": 0, "data": "!!not base64!!"}],
    "data_not_zlib": lambda: [
        {"cx": 0, "cy": 0, "data": base64.b64encode(b"plain").decode("ascii")}
    ],
    "data_wrong_length": lambda: [
        {
            "cx": 0,
            "cy": 0,
            "data": base64.b64encode(zlib.compress(b"\x01\x00\x00\x00")).decode(
                "ascii"
            ),
        }
    ],
    "origin_out_of_range": lambda: [
        {"cx": constants.MAX_TILEMAP_COORD // _CS + 1, "cy": 0, "data": _VALID}
    ],
}


def _malformed_payload(case: str, *, with_ruleset: bool) -> Dict[str, Any]:
    payload = _payload_with_plane(with_ruleset=with_ruleset)
    _tilemap_layer_payload(payload, 0)["logical_chunks"] = _MALFORMED[case]()
    return payload


class TestMalformedPlane:
    @pytest.mark.parametrize("case", sorted(_MALFORMED))
    def test_malformed_plane_with_a_ruleset_raises(self, case):
        payload = _malformed_payload(case, with_ruleset=True)
        with pytest.raises(pio.ProjectIOError):
            pio.deserialize(payload)

    @pytest.mark.parametrize("case", sorted(_MALFORMED))
    def test_malformed_plane_without_a_ruleset_raises(self, case):
        payload = _malformed_payload(case, with_ruleset=False)
        with pytest.raises(pio.ProjectIOError):
            pio.deserialize(payload)

    def test_malformed_plane_without_a_ruleset_raises_from_a_file(self, tmp_path):
        # The file is a COPY written under tmp_path; the fixture is not touched.
        payload = copy.deepcopy(_fixture_payload())
        _tilemap_layer_payload(payload, 3)["logical_chunks"] = [5]
        target = tmp_path / "malformed.pixproj"
        target.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(pio.ProjectIOError):
            pio.load_project(target)

    def test_malformed_plane_does_not_load_as_an_empty_plane(self):
        payload = _malformed_payload("data_not_zlib", with_ruleset=False)
        with pytest.raises(pio.ProjectIOError) as excinfo:
            pio.deserialize(payload)
        assert "chunk" in str(excinfo.value)
