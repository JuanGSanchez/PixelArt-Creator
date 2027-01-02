"""Tests for a document copy read back and exchanged into the open document.

Covers ``REQ-P6-LOGIC-035``: the copy taken immediately before a colour-mode
conversion (``data/snapshot_store``), read back and exchanged into the live
``Document``, gives every persisted field and the colour mode their earlier
values, ``Document.mode`` agrees with every layer buffer, and a tilemap layer's
logical plane kept while auto-tile is off comes back cell for cell.

"Persisted field" is judged by the text ``project_io.serialize`` produces.

No Qt import (S11).
"""

from __future__ import annotations

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pixelart_creator.data import project_io as pio
from pixelart_creator.data.snapshot_store import document_of, snapshot_of
from pixelart_creator.logic.autotile import BLOB_TILE_COUNT, AutotileRuleset
from pixelart_creator.logic.document import Document, iter_layers
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.tilemap import (
    Tilemap,
    TilemapLayer,
    make_set_autotile_command,
)
from pixelart_creator.logic.tileset import Tileset

CLEAR = (0, 0, 0, 0)
RED = (255, 0, 0, 255)
BLUE = (0, 0, 255, 255)
GREEN = (0, 255, 0, 255)

#: Cells stamped with the auto-tile terrain, then cells looked at afterwards.
TERRAIN_CELLS = [(2, 2), (3, 2), (2, 3), (3, 3), (4, 3), (20, 20)]
LOOKED_AT = [(x, y) for x in range(0, 24) for y in range(0, 24)]


def _ruleset() -> AutotileRuleset:
    return AutotileRuleset(1, list(range(1, 1 + BLOB_TILE_COUNT)))


def _tileset() -> Tileset:
    source = PixelBuffer(32, 16, ColorMode.RGBA)
    source.fill_rect(0, 0, 16, 16, RED)
    source.fill_rect(16, 0, 16, 16, BLUE)
    return Tileset(source, tile_width=16, tile_height=16, first_gid=1)


def _add_tilemap(doc: Document) -> Tilemap:
    tileset = _tileset()
    doc.tilesets.append(tileset)
    tilemap = Tilemap(name="World", tile_width=16, tile_height=16)
    tilemap.tilesets.append(tileset)
    tilemap.layers.append(TilemapLayer("auto", autotile=_ruleset()))
    for x, y in TERRAIN_CELLS:
        tilemap.make_stamp_command(0, x, y, 1).execute()
    doc.tilemaps.append(tilemap)
    return tilemap


def _rgba_document() -> Document:
    """Two frames, a mask, a group, a tileset and a tilemap, in RGBA.

    Returned as a project opened from disk, so every node has its layer id.
    """
    doc = Document(
        8, 8, palette=Palette([CLEAR, RED, BLUE, GREEN]), metadata={"author": "a"}
    )
    base = doc.frames[0].layers[0]
    base.buffer.set_pixel(1, 1, RED)
    mask = PixelBuffer(8, 8)
    mask.set_pixel(1, 1, (10, 20, 30, 200))
    base.mask = mask
    inner = doc.add_layer("inner")
    inner.buffer.set_pixel(2, 2, BLUE)
    doc.make_group_command([1], name="G").execute()
    doc.make_add_frame_command(after_index=0, duration_ms=250).execute()
    _add_tilemap(doc)
    return pio.deserialize(pio.serialize(doc))


def _indexed_document() -> Document:
    doc = Document(8, 8, mode=ColorMode.INDEXED, palette=Palette([CLEAR, RED, BLUE]))
    doc.frames[0].layers[0].buffer.set_pixel(1, 1, 1)
    doc.make_add_frame_command(after_index=0, duration_ms=250).execute()
    doc.frames[1].layers[0].buffer.set_pixel(2, 2, 2)
    _add_tilemap(doc)
    return doc


def _convert(doc: Document) -> None:
    if doc.mode is ColorMode.RGBA:
        doc.make_convert_to_indexed_command(doc.palette).execute()
    else:
        doc.make_convert_to_rgba_command(doc.palette).execute()


def _edit_after_conversion(doc: Document) -> None:
    """Several edits that are valid in either colour mode."""
    buffer = iter_layers(doc.frames[0].layers)[0].buffer
    buffer.set_pixel(6, 6, 1 if doc.mode is ColorMode.INDEXED else GREEN)
    doc.make_add_frame_command(after_index=0, duration_ms=80).execute()
    doc.make_set_metadata_command("author", "b").execute()
    doc.palette.replace(doc.palette.colors() + [(9, 8, 7, 255)])
    doc.tilemaps[0].make_stamp_command(0, 10, 10, 1).execute()


def _saved_form(doc: Document) -> str:
    return json.dumps(pio.serialize(doc), sort_keys=True)


def _assert_mode_agrees_with_every_buffer(doc: Document) -> None:
    buffers = [
        layer.buffer for frame in doc.frames for layer in iter_layers(frame.layers)
    ]
    assert buffers
    assert [buffer.mode for buffer in buffers] == [doc.mode] * len(buffers)


def _exchange(document, other):
    document.exchange_state(other)


@pytest.mark.parametrize(
    "build", [_rgba_document, _indexed_document], ids=["from-rgba", "from-indexed"]
)
def test_read_back_copy_restores_the_state_immediately_before_conversion(build):
    live = build()
    mode_before = live.mode
    saved_before = _saved_form(live)
    snapshot, blobs = snapshot_of(live)
    _convert(live)
    _edit_after_conversion(live)
    assert live.mode is not mode_before
    assert _saved_form(live) != saved_before

    _exchange(live, document_of(snapshot, blobs))

    assert live.mode is mode_before
    _assert_mode_agrees_with_every_buffer(live)
    assert _saved_form(live) == saved_before


def test_read_back_copy_is_not_changed_by_edits_made_after_it_was_taken():
    live = _rgba_document()
    saved_before = _saved_form(live)
    snapshot, blobs = snapshot_of(live)

    live.frames[0].layers[0].buffer.set_pixel(5, 5, GREEN)
    live.frames[0].layers[0].mask.set_pixel(5, 5, (1, 2, 3, 4))
    live.tilemaps[0].make_stamp_command(0, 12, 12, 1).execute()
    live.tilesets[0].source.set_pixel(0, 0, GREEN)
    assert _saved_form(live) != saved_before

    _exchange(live, document_of(snapshot, blobs))

    assert _saved_form(live) == saved_before


def test_read_back_copy_keeps_the_saved_form_of_a_group_made_this_session():
    live = Document(4, 4)
    live.add_layer("inner")
    live.make_group_command([1], name="G").execute()
    saved_before = _saved_form(live)

    copy = document_of(*snapshot_of(live))

    assert _saved_form(copy) == saved_before


def test_a_second_exchange_brings_back_the_saved_form_of_before_the_jump():
    live = _rgba_document()
    saved_checkpoint = _saved_form(live)
    snapshot, blobs = snapshot_of(live)
    _convert(live)
    _edit_after_conversion(live)
    saved_before_jump = _saved_form(live)
    target = document_of(snapshot, blobs)

    _exchange(live, target)
    assert _saved_form(live) == saved_checkpoint
    _exchange(live, target)

    assert _saved_form(live) == saved_before_jump
    _assert_mode_agrees_with_every_buffer(live)


def test_read_back_copy_restores_the_logical_plane_kept_while_autotile_is_off():
    live = _rgba_document()
    layer = live.tilemaps[0].layers[0]
    make_set_autotile_command(layer, None).execute()
    logical_before = _plane(layer._logical_chunk_items())
    display_before = _plane(layer._display_chunk_items())
    assert logical_before
    assert logical_before != display_before
    snapshot, blobs = snapshot_of(live)
    _convert(live)
    make_set_autotile_command(layer, _ruleset()).execute()
    for x, y in [(3, 2), (3, 3)]:
        live.tilemaps[0].make_stamp_command(0, x, y, 0).execute()
    live.tilemaps[0].make_stamp_command(0, 15, 15, 1).execute()
    assert _plane(layer._logical_chunk_items()) != logical_before

    _exchange(live, document_of(snapshot, blobs))

    restored = live.tilemaps[0].layers[0]
    assert restored.autotile is None
    assert _plane(restored._logical_chunk_items()) == logical_before
    assert _plane(restored._display_chunk_items()) == display_before
    make_set_autotile_command(restored, _ruleset()).execute()
    expected = [1 if cell in TERRAIN_CELLS else 0 for cell in LOOKED_AT]
    assert [restored.get_logical(x, y) for x, y in LOOKED_AT] == expected


def _plane(chunk_items) -> dict:
    """A comparable form of a tilemap layer's cell plane."""
    return {key: chunk.tolist() for key, chunk in chunk_items}


@given(
    pixels=st.dictionaries(
        st.tuples(st.integers(0, 3), st.integers(0, 3)),
        st.sampled_from([CLEAR, RED, BLUE, GREEN]),
        max_size=16,
    )
)
def test_any_picture_converted_then_read_back_is_as_before(pixels):
    live = Document(4, 4, palette=Palette([CLEAR, RED, BLUE, GREEN]))
    for (x, y), colour in pixels.items():
        live.frames[0].layers[0].buffer.set_pixel(x, y, colour)
    saved_before = _saved_form(live)
    snapshot, blobs = snapshot_of(live)
    _convert(live)

    _exchange(live, document_of(snapshot, blobs))

    assert live.mode is ColorMode.RGBA
    _assert_mode_agrees_with_every_buffer(live)
    assert _saved_form(live) == saved_before
