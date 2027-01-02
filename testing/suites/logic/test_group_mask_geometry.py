"""Tests for group masks under the whole-document geometry operations.

Covers ``Document.resize_canvas``, the document transform command
(``pixelart_creator.logic.doc_transform``) and a group's mask as a supported
feature (compositing, attach and remove, duplicate, save and open). The base
document is an 8 x 6 RGBA canvas holding "Background" and "L1", with "L1" inside
a group that carries a patterned 8 x 6 mask. No Qt import.
"""

from __future__ import annotations

import numpy as np
import pytest

from pixelart_creator.data.project_io import load_project, save_project
from pixelart_creator.logic.blend import BlendMode, composite_stack
from pixelart_creator.logic.doc_transform import (
    DocumentTransformRun,
    enumerate_targets,
    make_document_transform_command,
    projected_peak_bytes,
)
from pixelart_creator.logic.document import (
    Document,
    DocumentError,
    LayerGroup,
)
from pixelart_creator.logic.pixel_buffer import PixelBuffer
from pixelart_creator.logic.transform import (
    flip_horizontal,
    flip_vertical,
    rotate_90_ccw,
    rotate_90_cw,
    scale_nearest,
)

WIDTH, HEIGHT = 8, 6
RED = (255, 0, 0, 255)
BLUE = (0, 0, 255, 255)
CLEAR = (0, 0, 0, 0)


# --------------------------------------------------------------------------- #
# fixtures                                                                     #
# --------------------------------------------------------------------------- #


def _patterned(width: int = WIDTH, height: int = HEIGHT, seed: int = 0) -> PixelBuffer:
    """A deterministic mask with no symmetry under any flip or rotation."""
    buffer = PixelBuffer(width, height)
    values = (np.arange(width * height * 4) * 7 + seed * 31) % 251
    buffer.data[:, :, :] = values.astype(np.uint8).reshape((height, width, 4))
    return buffer


def _filled(width: int, height: int, colour) -> PixelBuffer:
    buffer = PixelBuffer(width, height)
    buffer.data[:, :] = colour
    return buffer


def _grouped(width: int = WIDTH, height: int = HEIGHT, *, nested: bool = False):
    """``Background`` + ``L1`` in "G" (or in "G2" in "G1"), each group masked."""
    doc = Document(width, height)
    doc.frames[0].layers[0].buffer.data[:, :] = BLUE
    doc.add_layer("L1").buffer.data[:, :] = RED
    doc.make_group_command([1], name="G2" if nested else "G").execute()
    if nested:
        doc.make_group_command([1], name="G1").execute()
    top = doc.frames[0].layers[1]
    top.mask = _patterned(width, height, seed=1)
    if nested:
        top.children[0].mask = _patterned(width, height, seed=2)
    return doc


def _groups(nodes) -> list:
    found = []
    for node in nodes:
        if isinstance(node, LayerGroup):
            found.append(node)
            found.extend(_groups(node.children))
    return found


def _group_masks(doc: Document) -> list:
    """Every group's mask array, frame by frame, outer group first."""
    return [
        group.mask.data.copy()
        for frame in doc.frames
        for group in _groups(frame.layers)
    ]


def _placed(array: np.ndarray, width: int, height: int, offset_x=0, offset_y=0):
    """``array`` cropped or zero-padded to ``width`` x ``height`` at an offset."""
    out = np.zeros((height, width, 4), dtype=np.uint8)
    rows = min(array.shape[0], height - offset_y)
    cols = min(array.shape[1], width - offset_x)
    out[offset_y : offset_y + rows, offset_x : offset_x + cols] = array[:rows, :cols]
    return out


def _as_buffer(array: np.ndarray) -> PixelBuffer:
    buffer = PixelBuffer(array.shape[1], array.shape[0])
    buffer.data[:, :, :] = array
    return buffer


def _transform_command(doc: Document, transform, width: int, height: int):
    run = DocumentTransformRun(enumerate_targets(doc))
    while not run.finished:
        run.step(transform)
    return make_document_transform_command(doc, run, width, height)


def _resize(width, height, offset_x=0, offset_y=0):
    def apply(doc):
        doc.resize_canvas(width, height, offset_x=offset_x, offset_y=offset_y)

    def expected(mask):
        return _placed(mask, width, height, offset_x, offset_y)

    return apply, expected, (width, height)


def _transform(transform, size, expected):
    def apply(doc):
        _transform_command(doc, transform, *size).execute()

    return apply, expected, size


def _scale(width, height):
    def transform(buffer):
        return scale_nearest(buffer, width, height)

    def expected(mask):
        return transform(_as_buffer(mask)).data.copy()

    return _transform(transform, (width, height), expected)


OPERATIONS = {
    "canvas_size_smaller": _resize(4, 3),
    "canvas_size_larger_at_offset": _resize(12, 10, 2, 2),
    "canvas_size_double": _resize(16, 12),
    "scale_smaller": _scale(4, 3),
    "scale_larger": _scale(16, 12),
    "rotate_cw": _transform(rotate_90_cw, (6, 8), lambda m: np.rot90(m, -1)),
    "rotate_ccw": _transform(rotate_90_ccw, (6, 8), lambda m: np.rot90(m, 1)),
    "flip_horizontal": _transform(flip_horizontal, (8, 6), lambda m: m[:, ::-1]),
    "flip_vertical": _transform(flip_vertical, (8, 6), lambda m: m[::-1]),
}

#: The operations after which a mask left at 8 x 6 no longer fits the canvas.
STALE_MASK_DOES_NOT_FIT = (
    "canvas_size_larger_at_offset",
    "canvas_size_double",
    "scale_larger",
    "rotate_cw",
    "rotate_ccw",
)

NESTED_OPERATIONS = (
    "canvas_size_smaller",
    "canvas_size_larger_at_offset",
    "scale_larger",
    "rotate_cw",
    "flip_horizontal",
)


def _assert_group_masks(doc: Document, expected: list) -> None:
    actual = _group_masks(doc)
    assert [a.shape for a in actual] == [e.shape for e in expected]
    for got, want in zip(actual, expected):
        assert np.array_equal(got, want), "group mask content did not follow"


def _assert_reopens_with(doc: Document, path, expected: list) -> None:
    written = save_project(doc, path)
    _assert_group_masks(load_project(written), expected)


# --------------------------------------------------------------------------- #
# every geometry operation handles a group's mask                              #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("operation", list(OPERATIONS))
def test_group_mask_follows_the_operation(operation):
    apply, expected, size = OPERATIONS[operation]
    doc = _grouped()
    wanted = [expected(mask) for mask in _group_masks(doc)]

    apply(doc)

    assert (doc.width, doc.height) == size
    _assert_group_masks(doc, wanted)


@pytest.mark.parametrize("operation", STALE_MASK_DOES_NOT_FIT)
def test_frame_composites_after_the_operation(operation):
    apply, _expected, (width, height) = OPERATIONS[operation]
    doc = _grouped()

    apply(doc)

    flat = composite_stack(doc.frames[0].layers, doc.width, doc.height)
    assert (flat.width, flat.height) == (width, height)


@pytest.mark.parametrize("operation", list(OPERATIONS))
def test_saved_file_opens_with_the_group_mask_as_in_the_document(tmp_path, operation):
    apply, expected, _size = OPERATIONS[operation]
    doc = _grouped()
    wanted = [expected(mask) for mask in _group_masks(doc)]

    apply(doc)

    _assert_reopens_with(doc, tmp_path / "art.pixproj", wanted)


@pytest.mark.parametrize("operation", NESTED_OPERATIONS)
def test_every_group_mask_in_a_nested_chain_follows(operation):
    apply, expected, size = OPERATIONS[operation]
    doc = _grouped(nested=True)
    wanted = [expected(mask) for mask in _group_masks(doc)]
    assert len(wanted) == 2

    apply(doc)

    assert (doc.width, doc.height) == size
    _assert_group_masks(doc, wanted)
    composite_stack(doc.frames[0].layers, doc.width, doc.height)


@pytest.mark.parametrize("operation", NESTED_OPERATIONS)
def test_saved_nested_project_opens_with_both_group_masks(tmp_path, operation):
    apply, expected, _size = OPERATIONS[operation]
    doc = _grouped(nested=True)
    wanted = [expected(mask) for mask in _group_masks(doc)]

    apply(doc)

    _assert_reopens_with(doc, tmp_path / "art.pixproj", wanted)


@pytest.mark.parametrize("operation", ["scale_larger", "rotate_ccw", "flip_vertical"])
def test_undo_and_redo_restore_every_group_mask_in_two_frames(tmp_path, operation):
    _apply, expected, size = OPERATIONS[operation]
    transforms = {
        "scale_larger": lambda b: scale_nearest(b, 16, 12),
        "rotate_ccw": rotate_90_ccw,
        "flip_vertical": flip_vertical,
    }
    doc = _grouped()
    doc.make_duplicate_frame_command(0).execute()
    original = _group_masks(doc)
    assert len(original) == 2
    wanted = [expected(mask) for mask in original]
    command = _transform_command(doc, transforms[operation], *size)

    command.execute()
    _assert_group_masks(doc, wanted)
    command.undo()
    assert (doc.width, doc.height) == (WIDTH, HEIGHT)
    _assert_group_masks(doc, original)
    _assert_reopens_with(doc, tmp_path / "undone.pixproj", original)
    command.execute()
    assert (doc.width, doc.height) == size
    _assert_group_masks(doc, wanted)
    _assert_reopens_with(doc, tmp_path / "redone.pixproj", wanted)


def test_flip_mirrors_the_group_mask_as_it_mirrors_a_layer_mask():
    doc = _grouped()
    child = doc.frames[0].layers[1].children[0]
    child.mask = _patterned(seed=5)
    layer_mask = child.mask.data.copy()
    group_mask = doc.frames[0].layers[1].mask.data.copy()

    OPERATIONS["flip_horizontal"][0](doc)

    assert np.array_equal(child.mask.data, layer_mask[:, ::-1])
    assert np.array_equal(doc.frames[0].layers[1].mask.data, group_mask[:, ::-1])


@pytest.mark.parametrize("old, new", [((8, 8), (4, 4)), ((4, 4), (8, 8))])
def test_group_mask_and_layer_mask_get_the_same_canvas_resize(tmp_path, old, new):
    doc = _grouped(*old)
    child = doc.frames[0].layers[1].children[0]
    child.mask = _patterned(*old, seed=5)
    layer_mask = child.mask.data.copy()
    group_mask = doc.frames[0].layers[1].mask.data.copy()

    doc.resize_canvas(*new)

    assert np.array_equal(child.mask.data, _placed(layer_mask, *new))
    wanted = _placed(group_mask, *new)
    _assert_group_masks(doc, [wanted])
    _assert_reopens_with(doc, tmp_path / "art.pixproj", [wanted])


# --------------------------------------------------------------------------- #
# cost estimate and progress total                                             #
# --------------------------------------------------------------------------- #


def test_projected_peak_counts_each_group_mask():
    # 3 buffers (2 layers + 1 group mask): 3*16*12*4 results + 3*8*6*4 sources.
    assert projected_peak_bytes(_grouped(), 16, 12) == 2880


def test_progress_total_counts_each_group_mask():
    assert DocumentTransformRun(enumerate_targets(_grouped())).total == 3


def test_nested_group_masks_are_each_counted():
    assert DocumentTransformRun(enumerate_targets(_grouped(nested=True))).total == 4


def _two_frames_nested() -> Document:
    """Two frames, each with a masked leaf inside two nested masked groups."""
    doc = _grouped(nested=True)
    doc.frames[0].layers[1].children[0].children[0].mask = _patterned(seed=3)
    doc.make_duplicate_frame_command(0).execute()
    return doc


def test_an_outer_group_mask_is_targeted_before_the_inner_group_mask():
    doc = _two_frames_nested()
    wanted = []
    for frame in doc.frames:
        outer = frame.layers[1]
        wanted += [outer, outer.children[0]]

    holders = [t.holder for t in enumerate_targets(doc)]

    assert [h for h in holders if isinstance(h, LayerGroup)] == wanted


def test_each_frames_group_masks_are_targeted_right_after_its_leaf_targets():
    doc = _two_frames_nested()
    wanted = []
    for frame in doc.frames:
        background, outer = frame.layers
        inner = outer.children[0]
        leaf = inner.children[0]
        wanted += [
            (background, "buffer"),
            (leaf, "buffer"),
            (leaf, "mask"),
            (outer, "mask"),
            (inner, "mask"),
        ]

    targets = enumerate_targets(doc)

    assert [(t.holder, t.attribute) for t in targets] == wanted


def test_document_without_group_masks_keeps_its_targets_and_total():
    doc = _grouped()
    group = doc.frames[0].layers[1]
    group.mask = None
    child = group.children[0]
    child.mask = _patterned()
    background = doc.frames[0].layers[0]

    targets = enumerate_targets(doc)

    assert [(t.holder, t.attribute) for t in targets] == [
        (background, "buffer"),
        (child, "buffer"),
        (child, "mask"),
    ]
    assert projected_peak_bytes(doc, 16, 12) == 3 * 16 * 12 * 4 + 3 * 8 * 6 * 4


# --------------------------------------------------------------------------- #
# a mask on a group as a feature                                               #
# --------------------------------------------------------------------------- #


def _half_mask() -> PixelBuffer:
    """Maximum on the left half, zero on the right half."""
    mask = PixelBuffer(WIDTH, HEIGHT)
    mask.data[:, : WIDTH // 2] = (255, 255, 255, 255)
    return mask


def _all_max() -> PixelBuffer:
    return _filled(WIDTH, HEIGHT, (255, 255, 255, 255))


def _flat(doc: Document) -> np.ndarray:
    return composite_stack(doc.frames[0].layers, doc.width, doc.height).data.copy()


def test_group_mask_modulates_the_composited_group_only():
    doc = _grouped()
    group = doc.frames[0].layers[1]
    group.mask = _half_mask()
    child_before = group.children[0].buffer.copy()

    flat = _flat(doc)

    assert np.all(flat[:, : WIDTH // 2] == RED)
    assert np.all(flat[:, WIDTH // 2 :] == BLUE)
    assert group.children[0].buffer == child_before


def test_all_maximum_group_mask_equals_no_group_mask():
    doc = _grouped()
    group = doc.frames[0].layers[1]
    group.blend_mode = BlendMode.MULTIPLY
    group.opacity = 0.5
    group.mask = None
    unmasked = _flat(doc)
    group.mask = _all_max()
    doc.invalidate_caches()

    assert np.array_equal(_flat(doc), unmasked)


def test_attaching_and_removing_a_group_mask_are_reversible():
    doc = _grouped()
    group = doc.frames[0].layers[1]
    group.mask = None
    mask = _patterned()

    attach = doc.make_attach_mask_command(1, mask)
    attach.execute()
    attach.undo()
    assert group.mask is None
    attach.execute()
    assert group.mask is mask

    detach = doc.make_detach_mask_command(1)
    detach.execute()
    assert group.mask is None
    detach.undo()
    assert group.mask is mask


def test_attaching_a_mask_of_another_size_to_a_group_is_refused():
    doc = _grouped()
    group = doc.frames[0].layers[1]
    before = group.mask

    with pytest.raises(DocumentError):
        doc.make_attach_mask_command(1, PixelBuffer(4, 3))
    assert group.mask is before


def test_nested_group_masks_each_apply():
    doc = _grouped(nested=True)
    outer = doc.frames[0].layers[1]
    inner = outer.children[0]
    inner.mask = _all_max()
    inner.mask.set_pixel(1, 1, CLEAR)
    outer.mask = _all_max()
    outer.mask.set_pixel(2, 1, CLEAR)
    wanted = np.empty((HEIGHT, WIDTH, 4), dtype=np.uint8)
    wanted[:, :] = RED
    wanted[1, 1] = BLUE
    wanted[1, 2] = BLUE

    assert np.array_equal(_flat(doc), wanted)


def test_group_masks_are_saved_and_open_byte_for_byte(tmp_path):
    doc = _grouped(nested=True)
    before_masks = _group_masks(doc)
    before_flat = _flat(doc)

    opened = load_project(save_project(doc, tmp_path / "art.pixproj"))

    _assert_group_masks(opened, before_masks)
    assert np.array_equal(_flat(opened), before_flat)


def test_duplicating_a_group_copies_its_mask_independently():
    doc = _grouped()
    group = doc.frames[0].layers[1]
    original = group.mask.data.copy()

    doc.make_duplicate_layer_command(1).execute()
    copy = doc.frames[0].layers[2]
    assert np.array_equal(copy.mask.data, original)
    copy.mask.set_pixel(0, 0, RED)

    assert np.array_equal(group.mask.data, original)


def test_editing_a_group_mask_changes_no_child_pixel_or_mask():
    doc = _grouped()
    group = doc.frames[0].layers[1]
    group.children[0].mask = _all_max()
    doc.add_layer("L2")
    group.children.append(doc.frames[0].layers.pop())
    group.children[1].mask = _all_max()
    group.mask = _all_max()
    children = [(c.buffer.copy(), c.mask.copy()) for c in group.children]
    before = _flat(doc)

    group.mask.set_pixel(3, 2, CLEAR)
    doc.invalidate_caches()
    after = _flat(doc)

    assert [(c.buffer, c.mask) for c in group.children] == children
    wanted = before.copy()
    wanted[2, 3] = BLUE
    assert np.array_equal(after, wanted)
