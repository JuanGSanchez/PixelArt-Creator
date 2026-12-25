"""Tests that the cloud decoder and the bundle import report removed group masks.

Covers ``pixelart_creator.data.cloud.port.deserialize_project`` and
``pixelart_creator.data.asset_export.import_project_bundle``: a group mask whose
size is not the canvas size is removed on opening, and a caller that passes a
``removed_group_masks`` list is told which groups lost theirs.

Each damaged project is built in the state the defective operation left (the
canvas at its new size and the group still holding its old mask) and written with
the product's own serialiser. Bundles are made under ``tmp_path``; no network is
used. No Qt import.
"""

from __future__ import annotations

import os
import zipfile
from pathlib import Path

import numpy as np
import pytest

from pixelart_creator.data.asset_cas import ContentAddressableStore
from pixelart_creator.data.asset_export import (
    AssetExportError,
    export_project_bundle,
    import_project_bundle,
)
from pixelart_creator.data.cloud.port import deserialize_project, serialize_project
from pixelart_creator.data.project_io import ProjectIOError
from pixelart_creator.logic.asset_catalog import AssetCatalog
from pixelart_creator.logic.document import Document, LayerGroup
from pixelart_creator.logic.pixel_buffer import PixelBuffer

#: The canvas the group masks were made for, before the defective operation.
OLD_SIZE = (8, 6)


def _patterned(width: int, height: int, seed: int) -> PixelBuffer:
    buffer = PixelBuffer(width, height)
    values = (np.arange(width * height * 4) * 7 + seed * 31) % 251
    buffer.data[:, :, :] = values.astype(np.uint8).reshape((height, width, 4))
    return buffer


def _project(width: int, height: int, *, nested: bool = False, mask_size=OLD_SIZE):
    """Layers Background and L1, both masked, L1 inside a masked group (or two)."""
    doc = Document(width, height)
    background = doc.frames[0].layers[0]
    background.buffer.data[:, :] = _patterned(width, height, 3).data
    background.mask = _patterned(width, height, 4)
    layer = doc.add_layer("L1")
    layer.buffer.data[:, :] = _patterned(width, height, 5).data
    layer.mask = _patterned(width, height, 6)
    doc.make_group_command([1], name="G2" if nested else "G").execute()
    if nested:
        doc.make_group_command([1], name="G1").execute()
        doc.frames[0].layers[1].children[0].mask = _patterned(*mask_size, 2)
    doc.frames[0].layers[1].mask = _patterned(*mask_size, 1)
    return doc


def _project_with_a_wrong_layer_mask() -> Document:
    """A wrong-size group mask and, in the same file, a wrong-size layer mask."""
    doc = _project(4, 3)
    doc.frames[0].layers[1].children[0].mask = _patterned(*OLD_SIZE, 6)
    return doc


def _nodes(nodes):
    for node in nodes:
        yield node
        if isinstance(node, LayerGroup):
            yield from _nodes(node.children)


def _groups(document: Document) -> list:
    return [n for n in _nodes(document.frames[0].layers) if isinstance(n, LayerGroup)]


def _assert_layers_as_stored(opened: Document, stored: Document) -> None:
    got_nodes = list(_nodes(opened.frames[0].layers))
    want_nodes = list(_nodes(stored.frames[0].layers))
    assert [n.name for n in got_nodes] == [n.name for n in want_nodes]
    for got, want in zip(got_nodes, want_nodes):
        if not isinstance(got, LayerGroup):
            assert got.buffer == want.buffer
            assert got.mask == want.mask


# --------------------------------------------------------------------------- #
# the two ways in                                                              #
# --------------------------------------------------------------------------- #


class _CloudBytes:
    """The project as the bytes a cloud open, restore or recovery decodes."""

    refusal = ProjectIOError

    def __init__(self, document: Document, folder: Path) -> None:
        self._blob = serialize_project(document)

    def open(self, **kwargs) -> Document:
        result = deserialize_project(self._blob, **kwargs)
        assert type(result) is Document
        return result


class _Bundle:
    """The project as the project file inside a ``.pixbundle``."""

    refusal = AssetExportError

    def __init__(self, document: Document, folder: Path) -> None:
        self._folder = folder
        self._opened = 0
        self._path = export_project_bundle(
            document,
            [],
            AssetCatalog(),
            ContentAddressableStore(),
            folder / "art.pixbundle",
        )

    def open(self, **kwargs) -> Document:
        self._opened += 1
        target = self._folder / f"imported{self._opened}"
        result = import_project_bundle(
            self._path, ContentAddressableStore(), target, **kwargs
        )
        assert type(result) is tuple and len(result) == 2
        document, catalog = result
        assert type(document) is Document
        assert isinstance(catalog, AssetCatalog)
        return document


@pytest.fixture(params=[_CloudBytes, _Bundle], ids=["cloud", "bundle"])
def way(request):
    return request.param


# --------------------------------------------------------------------------- #
# with the collector                                                           #
# --------------------------------------------------------------------------- #


def test_removed_group_mask_is_reported(tmp_path, way):
    """REQ-PSI-DATA-007, SC-PSI-D007-1: the group that lost its mask is named."""
    stored = _project(4, 3)
    source = way(stored, tmp_path)
    names: list = []

    opened = source.open(removed_group_masks=names)

    group = opened.frames[0].layers[1]
    assert (opened.width, opened.height) == (4, 3)
    assert group.name == "G" and [c.name for c in group.children] == ["L1"]
    assert group.mask is None
    assert names == ["G"]
    _assert_layers_as_stored(opened, stored)


def test_nested_groups_are_reported_outer_first(tmp_path, way):
    """REQ-PSI-DATA-007, SC-PSI-D007-2: both names, in order."""
    stored = _project(16, 12, nested=True)
    source = way(stored, tmp_path)
    names: list = []

    opened = source.open(removed_group_masks=names)

    assert [g.name for g in _groups(opened)] == ["G1", "G2"]
    assert [g.mask for g in _groups(opened)] == [None, None]
    assert names == ["G1", "G2"]
    _assert_layers_as_stored(opened, stored)


def test_group_masks_of_the_canvas_size_give_an_empty_list(tmp_path, way):
    """REQ-PSI-DATA-007: a fitting group mask is kept and nothing is reported."""
    stored = _project(4, 3, nested=True, mask_size=(4, 3))
    source = way(stored, tmp_path)
    names: list = []

    opened = source.open(removed_group_masks=names)

    assert [g.mask for g in _groups(opened)] == [g.mask for g in _groups(stored)]
    assert all(g.mask is not None for g in _groups(opened))
    assert names == []


def test_content_refused_for_another_reason_reports_no_name(tmp_path, way):
    """REQ-PSI-DATA-007: the same refusal as without the list, and no name."""
    source = way(_project_with_a_wrong_layer_mask(), tmp_path)
    with pytest.raises(way.refusal) as without:
        source.open()
    names: list = []

    with pytest.raises(way.refusal) as with_list:
        source.open(removed_group_masks=names)

    assert type(with_list.value) is type(without.value)
    assert str(with_list.value) == str(without.value)
    assert names == []


# --------------------------------------------------------------------------- #
# without the collector                                                        #
# --------------------------------------------------------------------------- #


def test_call_without_the_list_opens_without_the_wrong_size_mask(tmp_path, way):
    """REQ-P1-DATA-001: the file is not refused when no one asks for the report."""
    stored = _project(4, 3)

    opened = way(stored, tmp_path).open()

    assert opened.frames[0].layers[1].mask is None
    _assert_layers_as_stored(opened, stored)


def test_call_without_the_list_still_refuses_a_wrong_layer_mask(tmp_path, way):
    """REQ-PSI-DATA-007, SC-PSI-D007-4: a layer's own mask is still refused."""
    source = way(_project_with_a_wrong_layer_mask(), tmp_path)

    with pytest.raises(way.refusal, match="192 bytes, expected 48"):
        source.open()


def test_bundle_refused_after_the_project_was_read_reports_no_name(tmp_path):
    """REQ-PSI-DATA-007: a later step refuses, so no group name is handed out."""
    source = _Bundle(_project(4, 3), tmp_path)
    bundle = tmp_path / "art.pixbundle"
    with zipfile.ZipFile(bundle) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    assert "catalog.json" in members
    members["catalog.json"] = b"{not json"
    with zipfile.ZipFile(bundle, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    names: list = []

    with pytest.raises(AssetExportError, match="cannot open export bundle"):
        source.open(removed_group_masks=names)

    assert names == []


def test_bundle_whose_final_move_fails_reports_no_name(tmp_path, monkeypatch):
    """REQ-PSI-DATA-007: a failed import opens nothing, so no name is handed out."""
    _Bundle(_project(4, 3), tmp_path)
    bundle = tmp_path / "art.pixbundle"
    target = tmp_path / "imported"
    real_replace = os.replace
    moves: list = []

    def replace(source, destination, **kwargs):
        if Path(destination) == target:
            moves.append(source)
            raise OSError("the drive went away")
        return real_replace(source, destination, **kwargs)

    monkeypatch.setattr(os, "replace", replace)
    with pytest.raises(AssetExportError) as without:
        import_project_bundle(bundle, ContentAddressableStore(), target)
    names: list = []

    with pytest.raises(AssetExportError) as with_list:
        import_project_bundle(
            bundle, ContentAddressableStore(), target, removed_group_masks=names
        )

    assert len(moves) == 2, "the final move was not reached"
    assert type(with_list.value) is type(without.value)
    assert str(with_list.value) == str(without.value)
    assert isinstance(with_list.value.__cause__, OSError)
    assert names == []
    assert not target.exists()
