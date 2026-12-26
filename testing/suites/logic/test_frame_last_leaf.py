"""Tests for the rule that every frame keeps a layer that is not a group.

Covers ``pixelart_creator.logic.document``: removing a layer or a group at any
depth, and moving a cel out of a frame. A refused edit is refused while the
command is built, so the document is unchanged and there is nothing to add to an
undo history. No Qt import.
"""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pixelart_creator.logic import document as document_module
from pixelart_creator.logic.document import (
    Document,
    DocumentError,
    Layer,
    LayerGroup,
    iter_layers,
)
from pixelart_creator.logic.history import History
from pixelart_creator.logic.pixel_buffer import PixelBuffer

RED = (255, 0, 0, 255)


# --------------------------------------------------------------------------- #
# helpers                                                                      #
# --------------------------------------------------------------------------- #


def _leaf(name: str, layer_id: int) -> Layer:
    return Layer(PixelBuffer(4, 4), name, layer_id=layer_id)


def _group(name: str, layer_id: int, *children) -> LayerGroup:
    return LayerGroup(name, list(children), layer_id=layer_id)


def _doc(*nodes, frames: int = 1) -> Document:
    """A 4x4 document whose first frame holds exactly ``nodes``."""
    doc = Document(4, 4)
    for _ in range(frames - 1):
        doc.add_frame()
    doc.frames[0].layers = list(nodes)
    return doc


def _shape(nodes) -> tuple:
    """Identity and structure of a layer tree."""
    return tuple(
        (id(n), _shape(n.children)) if isinstance(n, LayerGroup) else (id(n), None)
        for n in nodes
    )


def _document_shape(doc: Document) -> tuple:
    return tuple(_shape(frame.layers) for frame in doc.frames)


def _assert_refused(doc: Document, edit) -> None:
    """``edit`` raises the dedicated error and leaves the document as it was."""
    before = _document_shape(doc)
    try:
        edit()
    except DocumentError as exc:
        raised = exc
    else:
        pytest.fail("the edit was accepted: no refusal was raised")
    assert _document_shape(doc) == before
    assert type(raised).__name__ == "FrameLastLeafError", repr(raised)
    assert isinstance(raised, getattr(document_module, "FrameLastLeafError"))


def _move(doc: Document, source_id: int, dest_id: int):
    return doc.make_move_cel_command(
        source_frame_index=0,
        source_track_id=source_id,
        dest_frame_index=1,
        dest_track_id=dest_id,
    )


def _assert_made_and_undone_in_one_step(doc: Document, command) -> None:
    before = _document_shape(doc)
    history = History()
    history.push(command)
    assert history.undo_depth == 1
    assert _document_shape(doc) != before
    assert all(iter_layers(frame.layers) for frame in doc.frames)
    history.undo()
    assert _document_shape(doc) == before


# --------------------------------------------------------------------------- #
# removing a layer or a group                                                  #
# --------------------------------------------------------------------------- #


def test_removing_the_only_top_level_layer_raises_the_last_layer_error():
    doc = _doc(_leaf("L", 1))

    _assert_refused(doc, lambda: doc.make_remove_layer_command(0))


def test_removing_the_only_layer_inside_a_group_is_refused():
    doc = _doc(_group("G", 2, _leaf("L", 1)))

    _assert_refused(doc, lambda: doc.make_remove_layer_command([0, 0]))


def test_removing_the_only_layer_two_groups_deep_is_refused():
    doc = _doc(_group("G1", 3, _group("G2", 2, _leaf("L", 1))))

    _assert_refused(doc, lambda: doc.make_remove_layer_command([0, 0, 0]))


def test_removing_the_only_layer_beside_an_empty_group_is_refused():
    doc = _doc(_leaf("Background", 1), _group("G", 2))

    _assert_refused(doc, lambda: doc.make_remove_layer_command(0))


def test_direct_removal_of_the_only_layer_beside_an_empty_group_is_refused():
    doc = _doc(_leaf("Background", 1), _group("G", 2))

    _assert_refused(doc, lambda: doc.remove_layer(0))


def test_removing_a_group_that_holds_the_only_layer_is_refused():
    doc = _doc(_group("G", 2, _leaf("L", 1)))

    _assert_refused(doc, lambda: doc.make_remove_layer_command(0))


def test_removing_a_group_holding_the_only_layer_beside_an_empty_group_is_refused():
    doc = _doc(_group("G", 2, _leaf("L", 1)), _group("Empty", 3))

    _assert_refused(doc, lambda: doc.make_remove_layer_command(0))


def test_removing_a_nested_group_that_holds_the_only_layer_is_refused():
    doc = _doc(_group("G1", 3, _group("G2", 2, _leaf("L", 1))))

    _assert_refused(doc, lambda: doc.make_remove_layer_command([0, 0]))


def test_removing_one_of_two_layers_in_a_group_is_made_and_undone():
    doc = _doc(_group("G", 3, _leaf("A", 1), _leaf("B", 2)))

    _assert_made_and_undone_in_one_step(doc, doc.make_remove_layer_command([0, 0]))


def test_removing_the_top_level_layer_beside_a_filled_group_is_made():
    doc = _doc(_leaf("Background", 1), _group("G", 3, _leaf("L", 2)))

    _assert_made_and_undone_in_one_step(doc, doc.make_remove_layer_command(0))


def test_removing_an_empty_group_beside_a_layer_is_made():
    doc = _doc(_leaf("Background", 1), _group("Empty", 2))

    _assert_made_and_undone_in_one_step(doc, doc.make_remove_layer_command(1))


# --------------------------------------------------------------------------- #
# moving and copying a cel                                                     #
# --------------------------------------------------------------------------- #


def test_moving_the_only_cel_out_of_a_frame_is_refused():
    doc = _doc(_leaf("Outline", 1), frames=2)

    _assert_refused(doc, lambda: _move(doc, 1, 1))


def test_moving_the_only_layer_inside_a_group_out_of_its_frame_is_refused():
    doc = _doc(_group("G", 2, _leaf("Outline", 1)), frames=2)

    _assert_refused(doc, lambda: _move(doc, 1, 1))


def test_moving_the_only_layer_beside_an_empty_group_is_refused():
    doc = _doc(_leaf("Outline", 1), _group("G", 2), frames=2)

    _assert_refused(doc, lambda: _move(doc, 1, 1))


def test_moving_a_cel_while_a_layer_remains_inside_a_group_is_made():
    doc = _doc(_leaf("Outline", 1), _group("G", 3, _leaf("Shade", 2)), frames=2)

    _assert_made_and_undone_in_one_step(doc, _move(doc, 1, 1))


def test_moving_a_cel_out_of_a_group_while_its_sibling_remains_is_made():
    doc = _doc(_group("G", 3, _leaf("Outline", 1), _leaf("Shade", 2)), frames=2)

    _assert_made_and_undone_in_one_step(doc, _move(doc, 1, 1))


def test_copying_the_only_cel_of_a_frame_is_not_refused():
    doc = _doc(_leaf("Outline", 1), frames=2)
    doc.frames[0].layers[0].buffer.set_pixel(0, 0, RED)
    command = doc.make_copy_cel_command(
        source_frame_index=0,
        source_track_id=1,
        dest_frame_index=1,
        dest_track_id=1,
    )

    _assert_made_and_undone_in_one_step(doc, command)
    assert doc.frames[0].layers[0].buffer.get_pixel(0, 0) == RED


def test_move_from_a_frame_with_a_second_layer_vacates_the_source():
    doc = _doc(_leaf("Background", 1), _leaf("Outline", 2), frames=2)
    moved = doc.frames[0].layers[1]

    command = _move(doc, 2, 2)
    command.execute()

    assert [n.name for n in doc.frames[0].layers] == ["Background"]
    assert doc.frames[1].layers[-1] is moved
    assert moved.layer_id == 2


def test_overwriting_move_from_a_frame_with_a_second_layer_is_restored_by_undo():
    doc = _doc(_leaf("Background", 1), _leaf("Outline", 2), frames=2)
    doc.frames[1].layers = [_leaf("Outline", 2)]
    overwritten = doc.frames[1].layers[0]
    before = _document_shape(doc)

    command = _move(doc, 2, 2)
    command.execute()
    command.undo()

    assert _document_shape(doc) == before
    assert doc.frames[1].layers[0] is overwritten


@pytest.mark.parametrize(
    "source_node",
    [
        pytest.param(lambda: _leaf("Outline", 1), id="only-top-level-layer"),
        pytest.param(
            lambda: _group("G", 3, _leaf("Outline", 1)), id="only-layer-in-a-group"
        ),
    ],
)
def test_moving_the_only_cel_to_another_track_of_its_frame_is_made(source_node):
    doc = _doc(source_node(), frames=2)
    doc.frames[1].layers = [_leaf("Shade", 2)]
    moved = iter_layers(doc.frames[0].layers)[0]
    before = _document_shape(doc)

    history = History()
    history.push(
        doc.make_move_cel_command(
            source_frame_index=0,
            source_track_id=1,
            dest_frame_index=0,
            dest_track_id=2,
        )
    )

    assert history.undo_depth == 1
    assert iter_layers(doc.frames[0].layers) == [moved]
    history.undo()
    assert _document_shape(doc) == before


@pytest.mark.parametrize("index", [-1, 1, 9])
def test_removing_a_missing_index_from_a_one_layer_frame_is_not_a_last_layer_refusal(
    index,
):
    doc = _doc(_leaf("Background", 1))
    before = _document_shape(doc)

    with pytest.raises(DocumentError) as caught:
        doc.remove_layer(index)

    assert "last layer" not in str(caught.value)
    assert not isinstance(caught.value, document_module.FrameLastLeafError)
    assert _document_shape(doc) == before


# --------------------------------------------------------------------------- #
# property: a removal is refused exactly when no layer would remain            #
# --------------------------------------------------------------------------- #

_LEAF_SHAPE = st.just(None)
_NODE_SHAPE = st.recursive(
    _LEAF_SHAPE, lambda kids: st.lists(kids, max_size=3), max_leaves=4
)


def _depth(shape) -> int:
    if shape is None:
        return 0
    return 1 + max((_depth(child) for child in shape), default=0)


def _leaf_total(shape) -> int:
    if shape is None:
        return 1
    return sum(_leaf_total(child) for child in shape)


def _refs(shapes, prefix=()):
    for index, shape in enumerate(shapes):
        path = prefix + (index,)
        yield path, shape
        if shape is not None:
            yield from _refs(shape, path)


def _build(shape):
    if shape is None:
        return Layer(PixelBuffer(4, 4), "L")
    return LayerGroup("G", [_build(child) for child in shape])


_FRAME_SHAPE = st.lists(_NODE_SHAPE, min_size=1, max_size=3).filter(
    lambda shapes: sum(map(_leaf_total, shapes)) >= 1 and max(map(_depth, shapes)) <= 3
)


@given(shapes=_FRAME_SHAPE)
def test_removal_is_refused_exactly_when_no_layer_would_remain(shapes):
    total = sum(map(_leaf_total, shapes))
    for path, shape in _refs(shapes):
        doc = _doc(*[_build(s) for s in shapes])
        remaining = total - _leaf_total(shape)
        try:
            command = doc.make_remove_layer_command(list(path))
        except DocumentError:
            assert remaining == 0, f"refused {path} of {shapes}"
            continue
        assert remaining >= 1, f"accepted {path} of {shapes}: no layer would remain"
        command.execute()
        assert len(iter_layers(doc.frames[0].layers)) == remaining
