"""Tests for the Tiled tile-layer limit and for opening a damaged group mask.

Covers ``pixelart_creator.data.tiled_io`` (a map with more tile layers than the
product allows is refused before anything is built) and
``pixelart_creator.data.project_io`` (a group mask whose size is not the canvas
size is removed on opening and named; every other refusal stays a refusal; a
save of such a document is refused).

The damaged files are written here with the product's serialiser from a document
in the state the defective operation left: the canvas at its new size and the
group still holding its old mask. All files live under ``tmp_path``. No Qt import.
"""

from __future__ import annotations

import base64
import json
import zlib
from pathlib import Path

import numpy as np
import pytest

from pixelart_creator.data import project_io, tiled_io
from pixelart_creator.data.project_io import (
    ProjectIOError,
    load_project,
    load_project_bundle,
    load_project_with_asset_refs,
    save_project,
    serialize,
)
from pixelart_creator.data.tiled_io import import_tilemap, read_tiled_json
from pixelart_creator.logic.constants import MAX_TILEMAP_LAYERS
from pixelart_creator.logic.doc_transform import (
    DocumentTransformRun,
    enumerate_targets,
    make_document_transform_command,
)
from pixelart_creator.logic.document import Document, LayerGroup, iter_layers
from pixelart_creator.logic.pixel_buffer import PixelBuffer
from pixelart_creator.logic.transform import scale_nearest

# --------------------------------------------------------------------------- #
# Tiled maps                                                                   #
# --------------------------------------------------------------------------- #


def _tiled_map(tile_layers: int, *, object_layers: int = 0) -> dict:
    layers = [
        {
            "type": "tilelayer",
            "name": f"T{index}",
            "width": 1,
            "height": 1,
            "data": [0],
        }
        for index in range(tile_layers)
    ]
    layers += [{"type": "objectgroup", "name": "objects"}] * object_layers
    return {
        "type": "map",
        "orientation": "orthogonal",
        "infinite": False,
        "tilewidth": 8,
        "tileheight": 8,
        "tilesets": [
            {
                "firstgid": 1,
                "name": "set",
                "tilewidth": 8,
                "tileheight": 8,
                "imagewidth": 8,
                "imageheight": 8,
            }
        ],
        "layers": layers,
    }


def test_map_one_layer_over_the_limit_is_refused_with_the_count_and_limit(
    tmp_path, monkeypatch
):
    over = MAX_TILEMAP_LAYERS + 1
    path = tmp_path / "map.tmj"
    path.write_text(json.dumps(_tiled_map(over)), encoding="utf-8")
    built = []
    for name in ("TilemapLayer", "Tileset"):
        real = getattr(tiled_io, name)

        def spy(*args, _real=real, _name=name, **kwargs):
            built.append(_name)
            return _real(*args, **kwargs)

        monkeypatch.setattr(tiled_io, name, spy)

    with pytest.raises(ProjectIOError) as caught:
        read_tiled_json(path)

    assert type(caught.value).__name__ == "TiledLayerLimitError"
    assert caught.value.count == over
    assert caught.value.limit == MAX_TILEMAP_LAYERS
    assert built == [], "something was built before the refusal"


def test_parsed_map_over_the_limit_is_refused():
    with pytest.raises(ProjectIOError):
        import_tilemap(_tiled_map(MAX_TILEMAP_LAYERS + 1))


def test_only_tile_layers_count_towards_the_limit():
    tilemap = import_tilemap(_tiled_map(MAX_TILEMAP_LAYERS, object_layers=3))

    assert len(tilemap.layers) == MAX_TILEMAP_LAYERS


def test_map_at_the_limit_imports_saves_and_opens(tmp_path):
    tilemap = import_tilemap(_tiled_map(MAX_TILEMAP_LAYERS))
    doc = Document(8, 8)
    doc.tilesets = list(tilemap.tilesets)
    doc.tilemaps = [tilemap]

    opened = load_project(save_project(doc, tmp_path / "art.pixproj"))

    assert len(opened.tilemaps[0].layers) == MAX_TILEMAP_LAYERS == 256


# --------------------------------------------------------------------------- #
# damaged project files                                                        #
# --------------------------------------------------------------------------- #


def _patterned(width: int, height: int, seed: int) -> PixelBuffer:
    buffer = PixelBuffer(width, height)
    values = (np.arange(width * height * 4) * 7 + seed * 31) % 251
    buffer.data[:, :, :] = values.astype(np.uint8).reshape((height, width, 4))
    return buffer


def _original(*, nested: bool = False, frames: int = 1) -> Document:
    """8 x 6: "Background" and "L1" (both masked), "L1" in a masked group."""
    doc = Document(8, 6)
    background = doc.frames[0].layers[0]
    background.buffer.data[:, :] = _patterned(8, 6, 3).data
    background.mask = _patterned(8, 6, 4)
    layer = doc.add_layer("L1")
    layer.buffer.data[:, :] = _patterned(8, 6, 5).data
    layer.mask = _patterned(8, 6, 6)
    doc.make_group_command([1], name="G2" if nested else "G").execute()
    if nested:
        doc.make_group_command([1], name="G1").execute()
        doc.frames[0].layers[1].children[0].mask = _patterned(8, 6, 2)
    doc.frames[0].layers[1].mask = _patterned(8, 6, 1)
    for _ in range(frames - 1):
        doc.make_duplicate_frame_command(0).execute()
    return doc


def _groups(nodes) -> list:
    found = []
    for node in nodes:
        if isinstance(node, LayerGroup):
            found.append(node)
            found.extend(_groups(node.children))
    return found


def _stale_masks(doc: Document) -> list:
    return [(g, g.mask) for f in doc.frames for g in _groups(f.layers)]


def _after_canvas_size(doc: Document, width=4, height=3) -> Document:
    stale = _stale_masks(doc)
    doc.resize_canvas(width, height)
    for group, mask in stale:
        group.mask = mask
    return doc


def _after_scale(doc: Document, width=16, height=12) -> Document:
    stale = _stale_masks(doc)
    run = DocumentTransformRun(enumerate_targets(doc))
    while not run.finished:
        run.step(lambda b: scale_nearest(b, width, height))
    make_document_transform_command(doc, run, width, height).execute()
    for group, mask in stale:
        group.mask = mask
    return doc


def _write(doc: Document, path: Path) -> Path:
    path.write_text(json.dumps(serialize(doc)), encoding="utf-8")
    return path


def _nodes(nodes):
    for node in nodes:
        yield node
        if isinstance(node, LayerGroup):
            yield from _nodes(node.children)


def _assert_layers_as_stored(opened: Document, stored: Document) -> None:
    """Every layer payload and layer mask, and every group attribute, is as stored."""
    assert len(opened.frames) == len(stored.frames)
    for got_frame, want_frame in zip(opened.frames, stored.frames):
        got_nodes = list(_nodes(got_frame.layers))
        want_nodes = list(_nodes(want_frame.layers))
        assert [n.name for n in got_nodes] == [n.name for n in want_nodes]
        for got, want in zip(got_nodes, want_nodes):
            assert (got.opacity, got.visible, got.locked, got.blend_mode) == (
                want.opacity,
                want.visible,
                want.locked,
                want.blend_mode,
            )
            if not isinstance(got, LayerGroup):
                assert got.buffer == want.buffer
                assert got.mask == want.mask


def _open_and_collect(path: Path):
    """Open the file (the plain call first), then collect the removed names."""
    load_project(path)
    names: list = []
    document = load_project(path, removed_group_masks=names)
    return document, names


def test_group_mask_of_the_wrong_size_is_removed_and_the_group_named(tmp_path):
    stored = _after_canvas_size(_original())
    path = _write(stored, tmp_path / "art.pixproj")

    opened, names = _open_and_collect(path)

    group = opened.frames[0].layers[1]
    assert (opened.width, opened.height) == (4, 3)
    assert group.name == "G" and [c.name for c in group.children] == ["L1"]
    assert group.mask is None
    assert names == ["G"]
    _assert_layers_as_stored(opened, stored)


@pytest.mark.parametrize(
    "loader",
    [load_project, load_project_with_asset_refs, load_project_bundle],
    ids=["project", "with_asset_refs", "bundle"],
)
def test_every_way_of_opening_reports_the_removed_mask(tmp_path, loader):
    path = _write(_after_canvas_size(_original()), tmp_path / "art.pixproj")
    loader(path)
    names: list = []

    loader(path, removed_group_masks=names)

    assert names == ["G"]


def test_nested_groups_each_lose_their_own_mask_and_are_named_outer_first(tmp_path):
    stored = _after_scale(_original(nested=True))
    path = _write(stored, tmp_path / "art.pixproj")

    opened, names = _open_and_collect(path)

    assert (opened.width, opened.height) == (16, 12)
    assert [g.mask for g in _groups(opened.frames[0].layers)] == [None, None]
    assert names == ["G1", "G2"]
    _assert_layers_as_stored(opened, stored)


def test_sibling_groups_are_named_in_layer_panel_order_top_first(tmp_path):
    doc = Document(4, 3)
    for name in ("Under", "Over"):
        doc.add_layer(f"in {name}")
        doc.make_group_command([len(doc.frames[0].layers) - 1], name=name).execute()
        doc.frames[0].layers[-1].mask = _patterned(8, 6, 1)
    path = _write(doc, tmp_path / "art.pixproj")

    _opened, names = _open_and_collect(path)

    assert names == ["Over", "Under"]


def test_group_mask_of_the_canvas_size_is_kept(tmp_path):
    doc = Document(4, 3)
    for name, size in (("G1", (4, 3)), ("G2", (8, 6))):
        doc.add_layer(f"in {name}")
        doc.make_group_command([len(doc.frames[0].layers) - 1], name=name).execute()
        doc.frames[0].layers[-1].mask = _patterned(*size, 1)
    path = _write(doc, tmp_path / "art.pixproj")

    opened, names = _open_and_collect(path)

    kept, removed = _groups(opened.frames[0].layers)
    assert kept.mask == _patterned(4, 3, 1)
    assert removed.mask is None
    assert names == ["G2"]


def test_same_group_in_several_frames_is_named_once(tmp_path):
    stored = _after_canvas_size(_original(frames=2))
    path = _write(stored, tmp_path / "art.pixproj")

    opened, names = _open_and_collect(path)

    assert [f.layers[1].mask for f in opened.frames] == [None, None]
    assert names == ["G"]


def test_saving_the_opened_project_writes_a_file_with_nothing_to_remove(tmp_path):
    path = _write(_after_canvas_size(_original()), tmp_path / "art.pixproj")
    opened, _names = _open_and_collect(path)

    saved = save_project(opened, tmp_path / "again.pixproj")

    again, names = _open_and_collect(saved)
    assert again.frames[0].layers[1].mask is None
    assert names == []


def test_layer_mask_of_the_wrong_size_is_still_refused(tmp_path):
    doc = Document(4, 3)
    iter_layers(doc.frames[0].layers)[0].mask = _patterned(8, 6, 1)
    path = _write(doc, tmp_path / "art.pixproj")

    with pytest.raises(ProjectIOError, match="192 bytes, expected 48"):
        load_project(path)


def test_file_refused_for_another_reason_reports_no_group_name(tmp_path):
    doc = _after_canvas_size(_original())
    payload = serialize(doc)
    leaf = payload["frames"][0]["layers"][1]["children"][0]
    leaf["data"] = base64.b64encode(zlib.compress(bytes(192))).decode("ascii")
    path = tmp_path / "art.pixproj"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ProjectIOError):
        load_project(path)
    names: list = []

    with pytest.raises(ProjectIOError):
        load_project(path, removed_group_masks=names)

    assert names == []


def test_save_of_a_document_holding_a_wrong_size_group_mask_is_refused(tmp_path):
    target = tmp_path / "art.pixproj"
    before = save_project(Document(4, 4), target).read_bytes()
    doc = _after_canvas_size(_original())

    raised = None
    try:
        save_project(doc, target)
    except ProjectIOError as exc:
        raised = exc

    assert target.read_bytes() == before, "the previous file was overwritten"
    assert raised is not None
    assert type(raised).__name__ == "ProjectSaveCheckError"
    assert str(raised) == project_io.SAVE_CHECK_REFUSED_REASON


_BAD_GROUP_MASKS = {
    "unknown-mode": {"mode": "no-such-mode", "data": ""},
    "no-mode": {"data": ""},
    "no-data": {"mode": "RGBA"},
    "bad-base64": {"mode": "RGBA", "data": "not base64!"},
    "not-compressed": {
        "mode": "RGBA",
        "data": base64.b64encode(b"plain bytes").decode("ascii"),
    },
    "not-an-object": "mask",
}


@pytest.mark.parametrize(
    "mask", list(_BAD_GROUP_MASKS.values()), ids=list(_BAD_GROUP_MASKS)
)
def test_group_mask_with_another_defect_is_still_refused(tmp_path, mask):
    """REQ-PSI-DATA-007: only the wrong size is tolerated."""
    payload = serialize(_original())
    payload["frames"][0]["layers"][1]["mask"] = mask
    path = tmp_path / "art.pixproj"
    path.write_text(json.dumps(payload), encoding="utf-8")
    names: list = []

    with pytest.raises(ProjectIOError):
        load_project(path)
    with pytest.raises(ProjectIOError):
        load_project(path, removed_group_masks=names)

    assert names == []
