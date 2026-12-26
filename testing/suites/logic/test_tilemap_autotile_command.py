"""The reversible auto-tile switch of a tilemap layer.

``logic/tilemap.py::make_set_autotile_command(layer, ruleset)`` returns one
unapplied :class:`~pixelart_creator.logic.history.Command` that gives the layer
``ruleset`` (``None`` switches auto-tile off) and whose undo restores the previous
ruleset, or its absence. "Every saved field" is judged on the output of
``data/project_io.serialize``. Zero Qt; deterministic.
"""

from __future__ import annotations

import ast
import inspect

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pixelart_creator.data import project_io
from pixelart_creator.logic import tilemap as tilemap_module
from pixelart_creator.logic.autotile import BLOB_TILE_COUNT, AutotileRuleset
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.history import Command, History
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.tilemap import (
    GID_MASK,
    Tilemap,
    TilemapError,
    TilemapLayer,
)
from pixelart_creator.logic.tileset import Tileset

TILE = 16
FRAMES = tuple(range(1, BLOB_TILE_COUNT + 1))
FIRST_RULESET = AutotileRuleset(1, FRAMES)
#: Differs from the first one in both the terrain tile and the frame sequence.
SECOND_RULESET = AutotileRuleset(2, tuple(reversed(FRAMES)))


def _command(layer, ruleset):
    """Look the factory up at call time, so each case fails on its own."""
    return tilemap_module.make_set_autotile_command(layer, ruleset)


def _document(tile_count: int = BLOB_TILE_COUNT) -> Document:
    """A document holding one tilemap (two layers) over a ``tile_count`` tileset."""
    document = Document(8, 8)
    source = PixelBuffer(tile_count * TILE, TILE, ColorMode.RGBA)
    source.fill_rect(0, 0, tile_count * TILE, TILE, (10, 20, 30, 255))
    tileset = Tileset(source, tile_width=TILE, tile_height=TILE)
    tilemap = Tilemap(tile_width=TILE, tile_height=TILE)
    tilemap.tilesets.append(tileset)
    tilemap.layers.extend([TilemapLayer("Ground"), TilemapLayer("Above")])
    document.tilesets.append(tileset)
    document.tilemaps.append(tilemap)
    return document


def _saved(document: Document) -> dict:
    return project_io.serialize(document)


def _planes(layer: TilemapLayer) -> tuple:
    """Both stored planes, cell for cell (display, then logical)."""

    def _cells(items) -> dict:
        return {key: chunk.tolist() for key, chunk in items}

    return (
        _cells(layer._display_chunk_items()),
        _cells(layer._logical_chunk_items()),
    )


def _paint_terrain(tilemap: Tilemap, ruleset: AutotileRuleset) -> None:
    """Paint an L of terrain (negative and positive cells) on an auto-tiled layer."""
    for x, y in ((-1, 0), (0, 0), (0, 1)):
        tilemap.make_stamp_command(0, x, y, ruleset.terrain_gid).execute()


# --------------------------------------------------------------------------- #
# Shape of the operation                                                      #
# --------------------------------------------------------------------------- #


def test_building_the_command_changes_nothing():
    document = _document()
    layer = document.tilemaps[0].layers[0]
    before = _saved(document)

    command = _command(layer, FIRST_RULESET)

    assert isinstance(command, Command)
    assert layer.autotile is None
    assert _saved(document) == before


def test_operation_is_in_the_tilemap_module_and_imports_no_qt():
    factory = tilemap_module.make_set_autotile_command
    assert factory.__module__ == "pixelart_creator.logic.tilemap"
    imported = []
    for node in ast.walk(ast.parse(inspect.getsource(tilemap_module))):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "")
    assert not [name for name in imported if name.startswith(("PySide", "PyQt"))]


# --------------------------------------------------------------------------- #
# Undo restores the previous ruleset, or its absence                          #
# --------------------------------------------------------------------------- #


def test_enabling_on_a_layer_without_a_ruleset_is_undone_to_no_ruleset():
    document = _document()
    layer = document.tilemaps[0].layers[0]
    before = _saved(document)

    command = _command(layer, FIRST_RULESET)
    command.execute()
    assert layer.autotile == FIRST_RULESET
    assert _saved(document) != before

    command.undo()
    assert layer.autotile is None
    assert _saved(document) == before


def test_replacing_a_ruleset_is_undone_to_the_previous_terrain_and_frames():
    document = _document()
    layer = document.tilemaps[0].layers[0]
    layer.autotile = FIRST_RULESET
    before = _saved(document)

    command = _command(layer, SECOND_RULESET)
    command.execute()
    assert layer.autotile == SECOND_RULESET

    command.undo()
    assert layer.autotile is not None
    assert layer.autotile.terrain_gid == FIRST_RULESET.terrain_gid
    assert layer.autotile.frame_gids == FIRST_RULESET.frame_gids
    assert _saved(document) == before


def test_switching_off_a_painted_layer_is_undone_with_both_planes_intact():
    document = _document()
    tilemap = document.tilemaps[0]
    layer = tilemap.layers[0]
    layer.autotile = FIRST_RULESET
    _paint_terrain(tilemap, FIRST_RULESET)
    planes = _planes(layer)
    before = _saved(document)

    command = _command(layer, None)
    command.execute()
    assert layer.autotile is None
    assert _planes(layer) == planes

    command.undo()
    assert layer.autotile == FIRST_RULESET
    assert _planes(layer) == planes
    assert _saved(document) == before


def test_switching_on_a_painted_literal_layer_leaves_its_cells_alone():
    document = _document()
    tilemap = document.tilemaps[0]
    layer = tilemap.layers[0]
    tilemap.make_fill_rect_command(0, -1, -1, 3, 2, 5).execute()
    planes = _planes(layer)
    before = _saved(document)

    command = _command(layer, FIRST_RULESET)
    command.execute()
    assert _planes(layer) == planes

    command.undo()
    assert _planes(layer) == planes
    assert _saved(document) == before


def test_switching_off_a_layer_that_is_already_off_stays_off():
    document = _document()
    layer = document.tilemaps[0].layers[0]
    before = _saved(document)

    command = _command(layer, None)
    command.execute()
    assert layer.autotile is None
    assert _saved(document) == before
    command.undo()
    assert layer.autotile is None
    assert _saved(document) == before


def test_only_the_given_layer_changes():
    document = _document()
    first, second = document.tilemaps[0].layers
    second.autotile = SECOND_RULESET

    command = _command(first, FIRST_RULESET)
    command.execute()
    assert second.autotile == SECOND_RULESET
    command.undo()
    assert second.autotile == SECOND_RULESET


# --------------------------------------------------------------------------- #
# In a history                                                                #
# --------------------------------------------------------------------------- #


def test_one_history_entry_undoes_and_redoes():
    document = _document()
    layer = document.tilemaps[0].layers[0]
    before = _saved(document)
    history = History()

    history.push(_command(layer, FIRST_RULESET))
    after = _saved(document)
    assert history.undo_depth == 1

    history.undo()
    assert _saved(document) == before
    history.redo()
    assert layer.autotile == FIRST_RULESET
    assert _saved(document) == after
    history.undo()
    assert _saved(document) == before


def test_stamps_made_under_auto_tile_undo_back_through_the_switch():
    document = _document()
    tilemap = document.tilemaps[0]
    layer = tilemap.layers[0]
    before = _saved(document)
    history = History()

    history.push(_command(layer, FIRST_RULESET))
    history.push(tilemap.make_stamp_command(0, 0, 0, FIRST_RULESET.terrain_gid))
    history.push(tilemap.make_stamp_command(0, 1, 0, FIRST_RULESET.terrain_gid))
    assert history.undo_depth == 3
    after = _saved(document)

    for _ in range(3):
        history.undo()
    assert layer.autotile is None
    assert _saved(document) == before

    for _ in range(3):
        history.redo()
    assert _saved(document) == after


# --------------------------------------------------------------------------- #
# Refusal on an incomplete tileset                                            #
# --------------------------------------------------------------------------- #


def _enable_from_tile(history: History, tilemap: Tilemap, base_gid: int) -> bool:
    """Enable from ``base_gid`` only if every one of the 47 frames is a known tile.

    This is the check the tilemap canvas makes before it has a ruleset to pass to
    the command; the command itself takes a layer and a ruleset, not a tileset.
    """
    frames = range(base_gid, base_gid + BLOB_TILE_COUNT)
    try:
        for gid in frames:
            tilemap.resolve(gid)
    except TilemapError:
        return False
    ruleset = AutotileRuleset(base_gid, list(frames))
    history.push(_command(tilemap.layers[0], ruleset))
    return True


def test_refused_enable_on_an_incomplete_tileset_changes_neither_layer_nor_history():
    complete = _document()
    accepted = History()
    assert _enable_from_tile(accepted, complete.tilemaps[0], 1) is True
    assert accepted.undo_depth == 1

    incomplete = _document(BLOB_TILE_COUNT - 1)
    before = _saved(incomplete)
    history = History()

    assert _enable_from_tile(history, incomplete.tilemaps[0], 1) is False
    assert incomplete.tilemaps[0].layers[0].autotile is None
    assert history.undo_depth == 0
    assert history.can_redo is False
    assert _saved(incomplete) == before


# --------------------------------------------------------------------------- #
# Property: apply then undo is the identity for any prior and any new value    #
# --------------------------------------------------------------------------- #

_gids = st.integers(min_value=1, max_value=GID_MASK)
_rulesets = st.builds(
    AutotileRuleset,
    _gids,
    st.lists(_gids, min_size=BLOB_TILE_COUNT, max_size=BLOB_TILE_COUNT),
)
_values = st.one_of(st.none(), _rulesets)


@pytest.mark.parametrize("painted", [False, True], ids=["empty", "painted"])
@given(prior=_values, new=_values)
def test_apply_then_undo_is_the_identity(painted, prior, new):
    layer = TilemapLayer("L", autotile=prior)
    if painted:
        layer._display.set(-3, 2, 7)
        layer._logical.set(-3, 2, 9)
    planes = _planes(layer)

    command = _command(layer, new)
    command.execute()
    assert layer.autotile == new
    assert _planes(layer) == planes
    command.undo()
    assert layer.autotile == prior
    assert _planes(layer) == planes
    command.execute()
    assert layer.autotile == new
