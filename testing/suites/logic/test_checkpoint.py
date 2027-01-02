"""Checkpoints: the constants, the jump limit and the whole-document exchange.

Covers the logic side of ``REQ-P6-LOGIC-033``, ``-034`` and ``-035``. "Every
saved field" is judged on the output of ``data/project_io.serialize``; a
checkpoint is read back through ``data/snapshot_store``. Zero Qt.

The operations are called by the names of the interface contract:
``CheckpointStore`` and ``jumps_to_remove`` of ``logic/checkpoint``, and
``Document.exchange_state`` and ``Document.content_bytes``. The limits are
lowered on ``logic/constants`` and on ``logic/checkpoint``, whichever of the two
names the module reads when it applies them.
"""

from __future__ import annotations

import ast
import importlib
import inspect
from collections.abc import Mapping
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pixelart_creator.data import project_io
from pixelart_creator.data.snapshot_store import document_of, snapshot_of
from pixelart_creator.logic import constants
from pixelart_creator.logic.animation import FrameTag
from pixelart_creator.logic.autotile import BLOB_TILE_COUNT, AutotileRuleset
from pixelart_creator.logic.blend import composite_stack
from pixelart_creator.logic.document import Document, LayerGroup
from pixelart_creator.logic.history import FunctionCommand, History, record_edit
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.logic.project_prefs import CONFIRM_CEL_OVERWRITE, with_value
from pixelart_creator.logic.tilemap import (
    Tilemap,
    TilemapLayer,
    make_set_autotile_command,
)
from pixelart_creator.logic.tileset import Tileset

#: The value both byte limits are ruled to have (7680 x 4320 x 4).
LIMIT = 132_710_400
TILE = 16
RULESET = AutotileRuleset(1, tuple(range(1, BLOB_TILE_COUNT + 1)))
INK = (200, 40, 40, 255)
PAPER = (20, 30, 40, 255)


# --------------------------------------------------------------------------- #
# The operations under test                                                   #
# --------------------------------------------------------------------------- #


def _checkpoint_module():
    """Import at call time, so that each case fails on its own."""
    return importlib.import_module("pixelart_creator.logic.checkpoint")


def _jumps_to_remove(sizes):
    return _checkpoint_module().jumps_to_remove(sizes)


def _exchange(document, other):
    document.exchange_state(other)


def _content_bytes(document):
    return document.content_bytes()


def _saved(document):
    return project_io.serialize(document)


def _decoded_checkpoint(snapshot, blobs):
    return document_of(snapshot, blobs)


# --------------------------------------------------------------------------- #
# Constants                                                                   #
# --------------------------------------------------------------------------- #


def test_checkpoint_store_byte_limit_is_one_full_size_rgba_layer():
    assert constants.MAX_CHECKPOINT_STORE_BYTES == LIMIT
    assert constants.MAX_CHECKPOINT_STORE_BYTES == (
        constants.MAX_CANVAS_WIDTH * constants.MAX_CANVAS_HEIGHT * 4
    )


def test_checkpoint_snapshot_upper_bound_is_the_recorded_figure():
    assert constants.CHECKPOINT_SNAPSHOT_BYTES_UPPER_BOUND == 421_695


def test_checkpoint_count_limit_is_the_byte_limit_over_the_upper_bound():
    expression = max(
        1,
        constants.MAX_CHECKPOINT_STORE_BYTES
        // constants.CHECKPOINT_SNAPSHOT_BYTES_UPPER_BOUND,
    )
    assert expression == 314
    assert constants.MAX_CHECKPOINTS_PER_DOCUMENT == expression


def test_kept_jumps_byte_limit_and_minimum():
    assert constants.MAX_KEPT_JUMP_BYTES == LIMIT
    assert constants.MIN_KEPT_JUMPS == 2


def test_the_two_byte_limits_are_two_constants():
    """Changing one of the two limits must leave the other as it is."""
    limits = ("MAX_CHECKPOINT_STORE_BYTES", "MAX_KEPT_JUMP_BYTES")
    assigned = {}
    for node in ast.parse(inspect.getsource(constants)).body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        for target in targets:
            if isinstance(target, ast.Name) and target.id in limits:
                assigned[target.id] = {
                    leaf.id
                    for leaf in ast.walk(node.value)
                    if isinstance(leaf, ast.Name)
                }

    assert set(assigned) == set(limits)
    for name, used in assigned.items():
        assert not used & set(limits), f"{name} is built from the other limit"


# --------------------------------------------------------------------------- #
# The shape of logic/checkpoint                                               #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("name", ["Checkpoint", "CheckpointStore", "CheckpointError"])
def test_checkpoint_module_offers_the_class(name):
    assert inspect.isclass(getattr(_checkpoint_module(), name))


def test_checkpoint_error_is_an_exception():
    assert issubclass(_checkpoint_module().CheckpointError, Exception)


def test_checkpoint_record_has_the_planned_fields_and_no_stack_position():
    parameters = set(inspect.signature(_checkpoint_module().Checkpoint).parameters)

    assert {
        "id",
        "label",
        "kind",
        "skeleton",
        "blob_keys",
        "fingerprint",
    } <= parameters
    assert "stack_index_after" not in parameters


def test_checkpoint_module_imports_neither_data_nor_qt():
    """The store holds opaque payloads: it has nothing that could decode one."""
    module = _checkpoint_module()
    imported = []
    for node in ast.walk(ast.parse(Path(module.__file__).read_bytes())):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "")
            imported.extend(f"{node.module}.{alias.name}" for alias in node.names)

    assert not [
        name
        for name in imported
        if name.startswith(("PySide", "PyQt", "pixelart_creator.data"))
        or name == "data"
        or name.startswith("data.")
    ]


# --------------------------------------------------------------------------- #
# Which jumps go (sizes oldest first, the new jump last)                      #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "sizes",
    [[], [LIMIT * 3], [LIMIT, LIMIT], [LIMIT * 4, LIMIT * 4]],
    ids=["none", "one_oversized", "two_full", "two_oversized"],
)
def test_up_to_two_jumps_are_always_kept(sizes):
    assert _jumps_to_remove(sizes) == 0


def test_exactly_the_limit_is_within_it():
    assert _jumps_to_remove([44_236_800] * 3) == 0


def test_one_byte_over_the_limit_removes_the_oldest():
    assert _jumps_to_remove([44_236_800, 44_236_800, 44_236_801]) == 1


def test_large_drawing_third_jump_removes_the_first():
    assert _jumps_to_remove([33_177_600, LIMIT, LIMIT]) == 1


def test_fourth_jump_on_a_middle_sized_drawing_removes_the_first():
    assert _jumps_to_remove([44_236_800] * 4) == 1


def test_four_jumps_on_a_small_drawing_remove_nothing():
    assert _jumps_to_remove([64 * 64 * 4] * 4) == 0


@pytest.mark.parametrize(
    "size",
    [44_236_800 + 3_686_400, 44_236_800 + 1_024],
    ids=["with_a_mask", "with_a_tilemap_block"],
)
def test_masks_and_cells_push_three_jumps_over_the_limit(size):
    assert _jumps_to_remove([size] * 3) == 1


def test_oldest_jumps_go_first_until_the_kept_ones_fit():
    assert _jumps_to_remove([1, LIMIT * 2, 1, 1]) == 2


def test_several_jumps_go_at_once_but_never_the_last_two():
    assert _jumps_to_remove([LIMIT] * 5) == 3


def test_counting_the_jumps_to_remove_leaves_the_sizes_as_they_are():
    sizes = [LIMIT, LIMIT, LIMIT]

    _jumps_to_remove(sizes)

    assert sizes == [LIMIT, LIMIT, LIMIT]


@given(
    st.lists(
        st.one_of(
            st.integers(min_value=0, max_value=LIMIT * 2),
            st.sampled_from([LIMIT // 3, LIMIT // 2, LIMIT - 1, LIMIT, LIMIT + 1]),
        ),
        max_size=8,
    )
)
def test_removes_the_fewest_oldest_jumps_that_satisfy_the_limit(sizes):
    expected = next(
        count
        for count in range(len(sizes) + 1)
        if len(sizes) - count <= 2 or sum(sizes[count:]) <= LIMIT
    )

    assert _jumps_to_remove(list(sizes)) == expected


def test_the_byte_limit_of_the_jumps_is_read_when_it_is_applied(monkeypatch):
    _lower(monkeypatch, "MAX_KEPT_JUMP_BYTES", 30)
    assert _jumps_to_remove([10, 10, 10]) == 0

    _lower(monkeypatch, "MAX_KEPT_JUMP_BYTES", 29)
    assert _jumps_to_remove([10, 10, 10]) == 1


# --------------------------------------------------------------------------- #
# The store                                                                   #
# --------------------------------------------------------------------------- #

#: One record of ``_take``: a skeleton of 10 bytes and one blob of 100.
RECORD = 110


def _store():
    return _checkpoint_module().CheckpointStore()


def _error():
    return _checkpoint_module().CheckpointError


def _lower(monkeypatch, name, value):
    """Lower one limit, wherever the store looks it up when it applies it."""
    for module in (constants, _checkpoint_module()):
        monkeypatch.setattr(module, name, value, raising=False)


def _payload(tag):
    """A 10-byte skeleton and one 100-byte blob that belong to ``tag`` alone."""
    return f"skel-{tag:05d}".encode(), {f"key-{tag}": f"{tag:05d}" * 20}


def _take(store, tag):
    return store.add_transition(f"label-{tag}", *_payload(tag))


def _ids(store):
    return [record.id for record in store.checkpoints]


class _BrokenBlobs(Mapping):
    """Two keys, of which the second cannot be read."""

    def __getitem__(self, key):
        if key == "second":
            raise OSError("blob cannot be read")
        return "x" * 100

    def __iter__(self):
        return iter(("first", "second"))

    def __len__(self):
        return 2


def test_checkpoint_error_is_a_value_error():
    assert issubclass(_error(), ValueError)


def test_a_new_store_holds_nothing():
    store = _store()

    assert store.checkpoints == ()
    assert store.class_i is None
    assert store.charged_bytes == 0


def test_add_transition_returns_the_record_of_what_it_was_given():
    store = _store()

    record = store.add_transition("to-indexed", b"skeleton", {"b": "22", "a": "1"})

    assert isinstance(record.id, int) and record.id >= 1
    assert record.label == "to-indexed"
    assert record.kind == "transition"
    assert record.skeleton == b"skeleton"
    assert record.blob_keys == ("b", "a")
    assert isinstance(record.fingerprint, str) and record.fingerprint
    assert store.checkpoints == (record,)
    assert store.class_i is None
    with pytest.raises(FrozenInstanceError):
        record.label = "other"


def test_transition_checkpoints_are_listed_oldest_first():
    store = _store()

    records = [_take(store, tag) for tag in range(3)]

    assert store.checkpoints == tuple(records)
    assert len({record.id for record in records}) == 3


def test_charged_bytes_are_the_blobs_and_the_skeletons():
    store = _store()

    store.add_transition("a", b"12345", {"k1": "x" * 40, "k2": "y" * 2})
    store.add_transition("b", b"123", {})

    assert store.charged_bytes == 5 + 40 + 2 + 3


def test_a_shared_blob_is_charged_once():
    store = _store()

    store.add_transition("a", b"12345", {"shared": "x" * 100})
    store.add_transition("b", b"123", {"shared": "x" * 100, "own": "y" * 7})
    store.set_class_i("c", b"1", {"shared": "x" * 100})

    assert store.charged_bytes == 100 + 7 + 5 + 3 + 1


def test_exactly_the_byte_limit_keeps_every_checkpoint(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINT_STORE_BYTES", 3 * RECORD)
    store = _store()

    records = [_take(store, tag) for tag in range(3)]

    assert store.checkpoints == tuple(records)
    assert store.charged_bytes == 3 * RECORD


def test_one_byte_over_the_byte_limit_evicts_the_oldest(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINT_STORE_BYTES", 3 * RECORD - 1)
    store = _store()

    records = [_take(store, tag) for tag in range(3)]

    assert store.checkpoints == tuple(records[1:])
    assert store.charged_bytes == 2 * RECORD
    with pytest.raises(_error()):
        store.read(records[0].id)


def test_one_large_checkpoint_evicts_as_many_as_it_takes(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINT_STORE_BYTES", 4 * RECORD)
    store = _store()
    small = [_take(store, tag) for tag in range(4)]

    large = store.add_transition("large", b"s" * 10, {"large": "z" * 280})

    assert store.checkpoints == (small[3], large)


def test_the_newest_checkpoint_is_kept_alone_over_the_byte_limit(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINT_STORE_BYTES", RECORD - 1)
    store = _store()

    first = _take(store, 1)
    assert store.checkpoints == (first,)
    second = _take(store, 2)

    assert store.checkpoints == (second,)
    assert store.charged_bytes == RECORD
    assert store.read(second.id) == _payload(2)


def test_the_315th_checkpoint_evicts_the_oldest():
    store = _store()
    records = [_take(store, tag) for tag in range(314)]
    assert store.checkpoints == tuple(records)

    newest = _take(store, 314)

    assert store.checkpoints == tuple(records[1:]) + (newest,)
    assert store.charged_bytes == 314 * RECORD


def test_a_lowered_count_limit_evicts_the_oldest(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINTS_PER_DOCUMENT", 2)
    store = _store()

    records = [_take(store, tag) for tag in range(4)]

    assert store.checkpoints == tuple(records[2:])
    assert store.charged_bytes == 2 * RECORD


def test_a_shared_blob_goes_with_its_last_user(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINTS_PER_DOCUMENT", 2)
    store = _store()
    shared = {"shared": "x" * 100}
    store.add_transition("a", b"a", shared)
    second = store.add_transition("b", b"b", shared)

    third = store.add_transition("c", b"c", {"c": "y" * 7})
    assert store.charged_bytes == 100 + 7 + 2
    assert store.read(second.id) == (b"b", shared)

    fourth = store.add_transition("d", b"d", {"d": "z" * 3})
    assert store.checkpoints == (third, fourth)
    assert store.charged_bytes == 7 + 3 + 2


def test_the_class_i_checkpoint_is_not_listed_and_is_charged():
    store = _store()
    listed = _take(store, 1)

    record = store.set_class_i("flush", *_payload(2))

    assert record.kind == "class_i"
    assert record.label == "flush"
    assert record.id >= 1 and record.id != listed.id
    assert store.class_i == record
    assert store.checkpoints == (listed,)
    assert store.charged_bytes == 2 * RECORD


def test_the_class_i_checkpoint_is_never_evicted(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINT_STORE_BYTES", 1)
    store = _store()
    kept = store.set_class_i("flush", *_payload(0))
    assert store.class_i == kept

    records = [_take(store, tag) for tag in range(1, 4)]

    assert store.class_i == kept
    assert store.checkpoints == (records[-1],)
    assert store.read(kept.id) == _payload(0)
    assert store.charged_bytes == 2 * RECORD


def test_the_class_i_checkpoint_does_not_count_towards_the_count_limit(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINTS_PER_DOCUMENT", 2)
    store = _store()
    store.set_class_i("flush", *_payload(0))

    records = [_take(store, tag) for tag in range(1, 3)]

    assert store.checkpoints == tuple(records)
    assert store.class_i is not None


def test_taking_the_class_i_checkpoint_evicts_the_oldest_listed_one(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINT_STORE_BYTES", 2 * RECORD)
    store = _store()
    records = [_take(store, tag) for tag in range(1, 3)]

    kept = store.set_class_i("flush", *_payload(3))

    assert store.checkpoints == (records[1],)
    assert store.class_i == kept
    assert store.charged_bytes == 2 * RECORD


def test_a_new_class_i_checkpoint_replaces_the_one_before():
    store = _store()
    listed = store.add_transition("a", b"a", {"shared": "x" * 100})
    old = store.set_class_i("first", b"bb", {"shared": "x" * 100, "old": "y" * 7})

    new = store.set_class_i("second", b"ccc", {"new": "z" * 3})

    assert store.class_i == new
    assert new.id not in (old.id, listed.id)
    assert store.checkpoints == (listed,)
    assert store.charged_bytes == 100 + 3 + 1 + 3
    with pytest.raises(_error()):
        store.read(old.id)


def test_discard_class_i_removes_it_and_leaves_the_listed_ones():
    store = _store()
    shared = {"shared": "x" * 100}
    listed = store.add_transition("a", b"a", shared)
    record = store.set_class_i("flush", b"bb", {**shared, "own": "y" * 7})

    store.discard_class_i()

    assert store.class_i is None
    assert store.checkpoints == (listed,)
    assert store.charged_bytes == 100 + 1
    assert store.read(listed.id) == (b"a", shared)
    with pytest.raises(_error()):
        store.read(record.id)


def test_discard_class_i_does_nothing_when_there_is_none():
    store = _store()
    listed = _take(store, 1)

    store.discard_class_i()

    assert store.class_i is None
    assert store.checkpoints == (listed,)
    assert store.charged_bytes == RECORD


@pytest.mark.parametrize("take", ["add_transition", "set_class_i"])
def test_read_gives_back_what_was_put_in_and_changes_nothing(take):
    store = _store()
    blobs = {"k1": "abc", "k2": "defg"}
    record = getattr(store, take)("label", b"skeleton", blobs)
    listed, class_i, charged = store.checkpoints, store.class_i, store.charged_bytes

    assert store.read(record.id) == (b"skeleton", blobs)
    assert store.read(record.id) == (b"skeleton", blobs)

    assert store.checkpoints == listed
    assert store.class_i == class_i
    assert store.charged_bytes == charged


@pytest.mark.parametrize("take", ["add_transition", "set_class_i"])
@pytest.mark.parametrize(
    ("field", "value"),
    [("skeleton", b"damaged"), ("fingerprint", "damaged")],
)
def test_read_refuses_a_damaged_record(take, field, value):
    store = _store()
    record = getattr(store, take)("label", b"skeleton", {"k": "abc"})
    held = store.class_i if take == "set_class_i" else store.checkpoints[0]

    object.__setattr__(held, field, value)

    with pytest.raises(_error()):
        store.read(record.id)


def test_read_refuses_an_id_the_store_never_gave():
    store = _store()
    record = _take(store, 1)

    with pytest.raises(_error()):
        store.read(record.id + 1000)


def test_clear_leaves_nothing_and_refuses_the_old_ids():
    store = _store()
    listed = _take(store, 1)
    class_i = store.set_class_i("flush", *_payload(2))

    store.clear()

    assert store.checkpoints == ()
    assert store.class_i is None
    assert store.charged_bytes == 0
    for record in (listed, class_i):
        with pytest.raises(_error()):
            store.read(record.id)


def test_an_id_is_never_used_twice(monkeypatch):
    _lower(monkeypatch, "MAX_CHECKPOINTS_PER_DOCUMENT", 1)
    store = _store()
    used = [_take(store, 1).id, _take(store, 2).id]
    used.append(store.set_class_i("flush", *_payload(3)).id)
    used.append(store.set_class_i("flush", *_payload(3)).id)
    store.discard_class_i()
    used.append(store.set_class_i("flush", *_payload(3)).id)
    store.clear()
    used.append(_take(store, 1).id)
    used.append(store.set_class_i("flush", *_payload(3)).id)

    assert min(used) >= 1
    assert len(set(used)) == len(used)


@pytest.mark.parametrize("take", ["add_transition", "set_class_i"])
def test_a_take_that_raises_leaves_the_store_as_it_was(take):
    store = _store()
    listed = _take(store, 1)
    class_i = store.set_class_i("flush", *_payload(2))
    charged = store.charged_bytes

    with pytest.raises(Exception):
        getattr(store, take)("broken", b"skeleton", _BrokenBlobs())

    assert store.checkpoints == (listed,)
    assert store.class_i == class_i
    assert store.charged_bytes == charged
    assert store.read(listed.id) == _payload(1)
    assert store.read(class_i.id) == _payload(2)


# --------------------------------------------------------------------------- #
# What a jump takes                                                           #
# --------------------------------------------------------------------------- #


def _animation(width, height, layers, frames):
    """An RGBA document with ``layers`` layers in each of ``frames`` frames."""
    document = Document(width, height)
    for _ in range(frames - 1):
        document.add_frame()
    for index in range(frames):
        for number in range(layers - 1):
            document.add_layer(f"L{number}", frame_index=index)
    return document


def _terrain_tileset():
    width = BLOB_TILE_COUNT * TILE
    source = PixelBuffer(width, TILE, ColorMode.RGBA)
    source.fill_rect(0, 0, width, TILE, INK)
    return Tileset(source, tile_width=TILE, tile_height=TILE)


def _add_tilemap(document):
    """Give ``document`` a tileset and a tilemap with one empty layer."""
    tileset = _terrain_tileset()
    tilemap = Tilemap(tile_width=TILE, tile_height=TILE)
    tilemap.tilesets.append(tileset)
    tilemap.layers.append(TilemapLayer("Ground"))
    document.tilesets.append(tileset)
    document.tilemaps.append(tilemap)
    return tilemap


def test_content_bytes_of_every_layer_of_every_frame():
    assert _content_bytes(_animation(1280, 720, 3, 4)) == 44_236_800


def test_content_bytes_adds_four_bytes_a_pixel_for_a_layer_mask():
    document = _animation(1280, 720, 3, 4)
    mask = PixelBuffer(1280, 720, ColorMode.RGBA)
    document.make_attach_mask_command(0, mask, frame_index=2).execute()

    assert _content_bytes(document) == 47_923_200


def test_content_bytes_counts_a_group_mask():
    document = _animation(10, 6, 2, 1)
    document.make_group_command([1]).execute()
    mask = PixelBuffer(10, 6, ColorMode.RGBA)
    document.make_attach_mask_command(1, mask).execute()

    assert _content_bytes(document) == (2 + 1) * 10 * 6 * 4


@pytest.mark.parametrize(
    ("mode", "expected"),
    [(ColorMode.INDEXED, 33_177_600), (ColorMode.RGBA, LIMIT)],
    ids=["indexed", "rgba"],
)
def test_content_bytes_of_one_full_size_layer(mode, expected):
    assert _content_bytes(Document(7680, 4320, mode=mode)) == expected


def test_content_bytes_counts_a_stored_tilemap_block_whole():
    document = _animation(1280, 720, 3, 4)
    tilemap = _add_tilemap(document)
    tilemap.make_stamp_command(0, 0, 0, 1).execute()

    assert _content_bytes(document) == 44_237_824


def test_content_bytes_counts_the_kept_logical_plane():
    document = Document(8, 8)
    tilemap = _add_tilemap(document)
    layer = tilemap.layers[0]
    make_set_autotile_command(layer, RULESET).execute()
    tilemap.make_stamp_command(0, 0, 0, RULESET.terrain_gid).execute()
    with_autotile_on = _content_bytes(document)
    make_set_autotile_command(layer, None).execute()

    block = TILE * TILE * 4
    assert with_autotile_on == 8 * 8 * 4 + 2 * block
    assert _content_bytes(document) == with_autotile_on


def test_content_bytes_leaves_out_tileset_images():
    document = Document(8, 8)
    _add_tilemap(document)

    assert _content_bytes(document) == 8 * 8 * 4


def test_content_bytes_leaves_out_a_smart_layers_source_and_group_caches():
    """A smart layer counts its own pixels; what it mirrors is not counted again."""
    document = _animation(10, 6, 2, 1)
    document.make_smart_layer_command(0).execute()
    document.make_group_command([2]).execute()
    composite_stack(document.frames[0].layers, 10, 6)

    assert _content_bytes(document) == 3 * 10 * 6 * 4


def test_counting_content_bytes_changes_and_copies_nothing():
    document = _animation(10, 6, 2, 2)
    document.make_attach_mask_command(0, PixelBuffer(10, 6, ColorMode.RGBA)).execute()
    buffers = [
        (layer.buffer, layer.mask)
        for frame in document.frames
        for layer in frame.layers
    ]
    before = _saved(document)

    _content_bytes(document)

    after = [
        (layer.buffer, layer.mask)
        for frame in document.frames
        for layer in frame.layers
    ]
    assert all(a is c and b is d for (a, b), (c, d) in zip(buffers, after))
    assert _saved(document) == before


# --------------------------------------------------------------------------- #
# The whole-document exchange                                                 #
# --------------------------------------------------------------------------- #


def _exchanged_names():
    return [name for name in Document.__slots__ if name != "prefs"]


def _two_unlike_documents():
    """Two documents that differ in the value of every slot but ``prefs``."""
    first = Document(8, 8, palette=Palette([INK]), metadata={"a": "1"}, ppi=72.0)
    second = Document(
        16,
        4,
        mode=ColorMode.INDEXED,
        palette=Palette([PAPER]),
        metadata={"b": "2"},
        ppi=300.0,
    )
    second.add_layer("more")
    for document in (first, second):
        document.frame_tags.append(FrameTag("tag", 0, 0))
        _add_tilemap(document)
    for name in _exchanged_names():
        assert getattr(first, name) != getattr(second, name) or name in (
            "frame_tags",
            "tilesets",
            "tilemaps",
        ), f"the two documents do not differ in {name!r}"
        assert getattr(first, name) is not getattr(second, name), name
    return first, second


def test_exchange_swaps_every_slot_but_prefs_without_copying():
    first, second = _two_unlike_documents()
    own = {name: getattr(first, name) for name in _exchanged_names()}
    others = {name: getattr(second, name) for name in _exchanged_names()}

    _exchange(first, second)

    for name in _exchanged_names():
        assert getattr(first, name) is others[name], name
        assert getattr(second, name) is own[name], name


def test_a_second_exchange_puts_the_same_objects_back():
    first, second = _two_unlike_documents()
    own = {name: getattr(first, name) for name in _exchanged_names()}
    others = {name: getattr(second, name) for name in _exchanged_names()}

    _exchange(first, second)
    _exchange(first, second)

    for name in _exchanged_names():
        assert getattr(first, name) is own[name], name
        assert getattr(second, name) is others[name], name


def test_exchange_leaves_the_preferences_where_they_are():
    first, second = _two_unlike_documents()
    first.prefs = with_value(first.prefs, CONFIRM_CEL_OVERWRITE, "suppressed")
    own, other = first.prefs, second.prefs

    _exchange(first, second)

    assert first.prefs is own
    assert second.prefs is other
    assert first.prefs.get(CONFIRM_CEL_OVERWRITE) == "suppressed"

    first.prefs = with_value(first.prefs, CONFIRM_CEL_OVERWRITE, "ask")
    changed = first.prefs
    _exchange(first, second)

    assert first.prefs is changed


def test_a_group_made_in_the_session_reads_back_from_a_checkpoint_unchanged():
    document = Document(4, 4)
    document.add_layer("Top")
    document.make_group_command([1]).execute()
    taken = _saved(document)

    decoded = _decoded_checkpoint(*snapshot_of(document))

    assert _saved(decoded) == taken


def test_restore_gives_back_the_checkpointed_document_but_not_old_preferences():
    document = _rich_document()
    mask = PixelBuffer(8, 8, ColorMode.RGBA)
    document.make_attach_mask_command(0, mask).execute()
    taken = _saved(document)
    snapshot, blobs = snapshot_of(document)

    document.frames[0].layers[0].buffer.fill(PAPER)
    document.add_layer("later")
    document.add_frame()
    document.frame_tags.clear()
    document.metadata["title"] = "changed"
    document.tilesets.clear()
    document.tilemaps.clear()
    document.prefs = with_value(document.prefs, CONFIRM_CEL_OVERWRITE, "suppressed")
    live_prefs = document.prefs
    _exchange(document, _decoded_checkpoint(snapshot, blobs))

    restored = _saved(document)
    restored.pop("prefs", None)
    taken.pop("prefs", None)
    assert restored == taken
    assert document.prefs is live_prefs


# --------------------------------------------------------------------------- #
# The history around a jump                                                   #
# --------------------------------------------------------------------------- #


def _rich_document():
    """Layers, two frames, a tag, metadata, a tileset and a tilemap."""
    document = Document(
        8, 8, palette=Palette([INK, PAPER]), metadata={"title": "taken"}
    )
    document.add_layer("Middle")
    document.add_layer("Top")
    document.add_frame()
    document.frame_tags.append(FrameTag("walk", 0, 1))
    _add_tilemap(document)
    return document


def _paint(buffer, value, x, y):
    def _operation(target):
        target.set_pixel(x, y, value)
        return [(x, y)]

    return record_edit(buffer, _operation, target=None)


def _walk(nodes):
    for node in nodes:
        yield node
        if isinstance(node, LayerGroup):
            yield from _walk(node.children)


class _Recorder:
    """A history plus the saved form and mode seen after every step."""

    def __init__(self, document):
        self.document = document
        self.history = History()
        self.states = [self._state()]

    def _state(self):
        document = self.document
        for frame in document.frames:
            for node in _walk(frame.layers):
                if not isinstance(node, LayerGroup):
                    assert node.buffer.mode is document.mode, node.name
        return _saved(document), document.mode

    def push(self, command, *, execute=True):
        self.history.push(command, execute=execute)
        self.states.append(self._state())

    def undo_all_then_redo_all(self):
        for index in range(len(self.states) - 2, -1, -1):
            assert self.history.undo() is not None
            assert self._state() == self.states[index], f"undo to state {index}"
        assert not self.history.can_undo
        for index in range(1, len(self.states)):
            assert self.history.redo() is not None
            assert self._state() == self.states[index], f"redo to state {index}"
        assert not self.history.can_redo


def _edit_everything(recorder):
    """At least one reversible edit on each part of the document."""
    document = recorder.document
    base = document.frames[0].layers[0]
    recorder.push(_paint(base.buffer, INK, 1, 1), execute=False)
    recorder.push(document.make_group_command([1], name="Group"))
    mask = PixelBuffer(8, 8, ColorMode.RGBA)
    mask.fill((255, 255, 255, 255))
    recorder.push(document.make_attach_mask_command(0, mask))
    recorder.push(_paint(mask, (0, 0, 0, 255), 2, 2), execute=False)
    recorder.push(document.make_smart_layer_command(0))
    edited = PixelBuffer(TILE, TILE, ColorMode.RGBA)
    edited.fill(PAPER)
    recorder.push(document.tilesets[0].make_edit_tile_command(0, edited))
    tilemap = document.tilemaps[0]
    recorder.push(make_set_autotile_command(tilemap.layers[0], RULESET))
    recorder.push(tilemap.make_stamp_command(0, 0, 0, RULESET.terrain_gid))


def _convert_with_checkpoint(recorder):
    """Build the conversion, take the checkpoint, then apply the conversion."""
    document = recorder.document
    command = document.make_convert_to_indexed_command(document.palette)
    checkpoint = snapshot_of(document)
    recorder.push(command)
    return checkpoint


def _jump(recorder, checkpoint):
    """One undoable entry: execute and undo are the same exchange."""
    document = recorder.document
    other = _decoded_checkpoint(*checkpoint)

    def _swap():
        _exchange(document, other)

    recorder.push(FunctionCommand(_swap, _swap, label="jump"))


def _edit_after_jump(recorder, x):
    """Edit the objects that are in the document now."""
    document = recorder.document
    base = document.frames[0].layers[0]
    recorder.push(_paint(base.buffer, PAPER, x, 3), execute=False)
    tilemap = document.tilemaps[0]
    recorder.push(tilemap.make_stamp_command(0, x, 2, RULESET.terrain_gid))


def _history_up_to_the_first_jump():
    recorder = _Recorder(_rich_document())
    _edit_everything(recorder)
    checkpoint = _convert_with_checkpoint(recorder)
    converted = recorder.document
    index = converted.frames[0].layers[0].buffer
    recorder.push(_paint(index, 1, 4, 4), execute=False)
    recorder.push(
        converted.tilemaps[0].make_stamp_command(0, 1, 0, RULESET.terrain_gid)
    )
    _jump(recorder, checkpoint)
    return recorder, checkpoint


def test_a_jump_gives_the_saved_form_and_mode_of_its_checkpoint():
    recorder = _Recorder(_rich_document())
    _edit_everything(recorder)
    before_conversion = recorder.states[-1]
    checkpoint = _convert_with_checkpoint(recorder)
    assert recorder.document.mode is ColorMode.INDEXED

    _jump(recorder, checkpoint)

    assert recorder.states[-1] == before_conversion


def test_history_around_one_jump_undoes_and_redoes_exactly():
    recorder, _checkpoint = _history_up_to_the_first_jump()
    _edit_after_jump(recorder, 5)

    recorder.undo_all_then_redo_all()


def test_history_around_two_jumps_to_one_checkpoint_undoes_and_redoes_exactly():
    recorder, checkpoint = _history_up_to_the_first_jump()
    _edit_after_jump(recorder, 5)
    _jump(recorder, checkpoint)
    _edit_after_jump(recorder, 6)

    recorder.undo_all_then_redo_all()
    recorder.undo_all_then_redo_all()


# --------------------------------------------------------------------------- #
# The id of a group                                                           #
# --------------------------------------------------------------------------- #


def _nodes(document):
    return [node for frame in document.frames for node in _walk(frame.layers)]


def _groups(document):
    return [node for node in _nodes(document) if isinstance(node, LayerGroup)]


def _assert_group_ids_are_their_own(document):
    ids = [node.layer_id for node in _nodes(document)]
    for group in _groups(document):
        assert group.layer_id > 0
        assert ids.count(group.layer_id) == 1, ids


def _two_frames_of_two_layers():
    document = Document(4, 4)
    document.add_layer("Top")
    document.add_frame()
    return document


@pytest.mark.parametrize("opened", [False, True], ids=["new", "opened"])
def test_a_new_group_has_an_id_no_other_node_has(opened):
    document = _two_frames_of_two_layers()
    if opened:
        document = project_io.deserialize(_saved(document))

    document.make_group_command([1]).execute()

    assert len(_groups(document)) == 1
    _assert_group_ids_are_their_own(document)


def test_every_group_has_an_id_of_its_own():
    document = _two_frames_of_two_layers()

    document.make_group_command([1]).execute()
    document.make_group_command([0, 1]).execute()
    document.make_group_command([0], frame_index=1).execute()

    assert len(_groups(document)) == 3
    _assert_group_ids_are_their_own(document)


def test_a_group_takes_its_id_when_the_command_is_made():
    document = Document(4, 4)
    command = document.make_group_command([0])
    later = document.add_layer("later")

    command.execute()

    (group,) = _groups(document)
    assert 0 < group.layer_id < later.layer_id


def test_undo_of_a_group_gives_back_the_saved_form_and_redo_the_same_id():
    document = _two_frames_of_two_layers()
    before = _saved(document)
    command = document.make_group_command([1])
    command.execute()
    (group,) = _groups(document)
    given = group.layer_id
    grouped = _saved(document)

    command.undo()
    assert _saved(document) == before
    command.execute()

    (again,) = _groups(document)
    assert again.layer_id == given
    assert given > 0
    assert _saved(document) == grouped
