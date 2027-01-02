"""Transparency through Convert to Indexed (logic, no Qt).

REQ-P3-LOGIC-018: an alpha-0 pixel stays transparent (the lowest-index alpha-0
entry is reused, else one ``(0, 0, 0, 0)`` entry is appended).
REQ-P3-LOGIC-019: every other pixel goes to the nearest entry whose alpha is
above 0.
REQ-P3-LOGIC-020: a conversion that cannot keep that rule is refused and changes
nothing.
REQ-P3-LOGIC-021: Undo restores the palette, the layers and the mode.

What is converted is the picture the canvas shows, for a frame with one layer
too. Cases go through :meth:`Document.make_convert_to_indexed_command` unless
they say otherwise.

The regression oracle reads ``palette_ops_transparency_fixtures.json``: indices
recorded from ``to_indexed`` as it was at commit ``b85ad06``.
"""

from __future__ import annotations

import gc
import json
import tracemalloc
from pathlib import Path
from typing import Callable, List, Sequence, Tuple

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pixelart_creator.data import project_io
from pixelart_creator.logic import perceptual
from pixelart_creator.logic.blend import BlendMode, composite_stack
from pixelart_creator.logic.color import RGBA, TRANSPARENT
from pixelart_creator.logic.document import Document, Layer, iter_layers
from pixelart_creator.logic.palette import MAX_PALETTE_SIZE, Palette
from pixelart_creator.logic.palette_ops import IndexedModeError, to_indexed, to_rgba
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer

RED = (255, 0, 0, 255)
BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
INK = (200, 40, 10, 255)
#: A palette shaped like a new document's: opaque colours, black first.
STARTER = [BLACK, WHITE, RED, (0, 255, 0, 255), (0, 0, 255, 255), (255, 255, 0, 255)]
#: A full palette with no alpha-0 entry (black and white included).
FULL_OPAQUE = [(i, i, i, 255) for i in range(MAX_PALETTE_SIZE)]

METRICS = ("distance_sq", "ciede2000")

_FIXTURES = json.loads(
    Path(__file__)
    .with_name("palette_ops_transparency_fixtures.json")
    .read_text(encoding="utf-8")
)


# -- helpers -----------------------------------------------------------------


def _doc(rows: Sequence[Sequence[RGBA]], colours: Sequence[RGBA]) -> Document:
    """A one-frame, one-layer RGBA document holding ``rows``."""
    doc = Document(len(rows[0]), len(rows), palette=Palette(colours))
    _paint(_leaf(doc).buffer, rows)
    return doc


def _leaf(doc: Document, frame: int = 0) -> Layer:
    """The first layer of a frame."""
    layer = doc.frames[frame].layers[0]
    assert isinstance(layer, Layer)
    return layer


def _paint(buffer: PixelBuffer, rows: Sequence[Sequence[RGBA]]) -> None:
    for y, row in enumerate(rows):
        for x, colour in enumerate(row):
            buffer.set_pixel(x, y, colour)


def _convert(doc: Document, *, metric: str = "distance_sq"):
    command = doc.make_convert_to_indexed_command(doc.palette, metric=metric)
    command.execute()
    return command


def _indices(doc: Document, frame: int = 0) -> List[List[int]]:
    (layer,) = doc.frames[frame].layers
    assert isinstance(layer, Layer)
    assert layer.buffer.mode is ColorMode.INDEXED
    return layer.buffer.data.tolist()


def _resolved_alphas(doc: Document, frame: int = 0) -> List[List[int]]:
    (layer,) = doc.frames[frame].layers
    assert isinstance(layer, Layer)
    return to_rgba(layer.buffer, doc.palette).data[:, :, 3].tolist()


def _snapshot(doc: Document) -> str:
    """The whole document as saved, for a byte-for-byte comparison."""
    return json.dumps(project_io.serialize(doc), sort_keys=True)


def _flat_pixel(doc: Document) -> RGBA:
    """The colour the canvas shows at (0, 0) of the first frame."""
    flat = composite_stack(doc.frames[0].layers, doc.width, doc.height)
    pixel = flat.get_pixel(0, 0)
    assert isinstance(pixel, tuple)
    return pixel


def _assert_refused_unchanged(doc: Document, *, metric: str = "distance_sq") -> None:
    before = _snapshot(doc)
    colours = doc.palette.colors()
    with pytest.raises(IndexedModeError):
        doc.make_convert_to_indexed_command(doc.palette, metric=metric)
    assert doc.mode is ColorMode.RGBA
    assert doc.palette.colors() == colours
    assert _snapshot(doc) == before


def _same_as_with_an_empty_layer(build: Callable[[], Document]) -> Document:
    """Convert ``build()`` and its twin with an empty layer; they must agree."""
    alone = build()
    twin = build()
    twin.add_layer("Empty")
    _convert(alone)
    _convert(twin)
    assert _indices(alone) == _indices(twin)
    assert alone.palette.colors() == twin.palette.colors()
    return alone


# -- single-layer builders ---------------------------------------------------


def _hidden_doc(colours: Sequence[RGBA]) -> Document:
    doc = _doc([[WHITE] * 4] * 2, colours)
    _leaf(doc).visible = False
    return doc


def _zero_opacity_doc(colours: Sequence[RGBA]) -> Document:
    doc = _doc([[WHITE] * 4] * 2, colours)
    _leaf(doc).opacity = 0.0
    return doc


def _with_mask(doc: Document, alphas: Sequence[Sequence[int]]) -> Document:
    mask = PixelBuffer(doc.width, doc.height, ColorMode.RGBA)
    _paint(mask, [[(0, 0, 0, a) for a in row] for row in alphas])
    _leaf(doc).mask = mask
    return doc


def _half_masked_doc(colours: Sequence[RGBA]) -> Document:
    return _with_mask(_doc([[INK] * 4] * 2, colours), [[0, 0, 255, 255]] * 2)


def _smart_alone_doc(colours: Sequence[RGBA]) -> Document:
    """A smart layer left alone after the layer it mirrors was removed."""
    doc = _doc([[INK] * 4] * 2, colours)
    doc.make_smart_layer_command(0).execute()
    doc.make_remove_layer_command(0).execute()
    return doc


def test_smart_layer_outliving_its_source_is_alone_and_still_shows_the_colour():
    # The starting state the smart-layer cases rely on.
    doc = _smart_alone_doc([BLACK, INK])
    (layer,) = doc.frames[0].layers
    assert isinstance(layer, Layer)
    assert iter_layers(doc.frames[0].layers) == [layer]
    assert layer.smart_source is not None
    assert layer.visible and layer.opacity == 1.0 and layer.mask is None
    assert not layer.buffer.data.any()  # its own buffer is blank
    flat = composite_stack(doc.frames[0].layers, doc.width, doc.height)
    assert (flat.data == INK).all()


# -- alpha 0 stays transparent (REQ-P3-LOGIC-018) ----------------------------


def test_blank_document_stays_transparent():
    doc = Document(4, 3, palette=Palette(STARTER))
    _convert(doc)
    assert _resolved_alphas(doc) == [[0] * 4] * 3


@pytest.mark.parametrize("metric", METRICS)
def test_appends_one_transparent_entry_and_opaque_pixels_keep_their_index(metric):
    colours = [BLACK, WHITE, RED]
    rows = [
        [(10, 10, 10, 255), (9, 9, 9, 0)],
        [(250, 20, 20, 255), (255, 255, 255, 0)],
    ]
    doc = _doc(rows, colours)
    _convert(doc, metric=metric)
    assert doc.palette.colors() == colours + [TRANSPARENT]
    assert _indices(doc) == [[0, 3], [2, 3]]


def test_reuses_the_only_alpha_zero_entry():
    colours = [WHITE, (0, 0, 0, 0), BLACK]
    doc = _doc([[(255, 255, 255, 0), BLACK]], colours)
    _convert(doc)
    assert _indices(doc) == [[1, 2]]
    assert doc.palette.colors() == colours


def test_reuses_the_lowest_index_alpha_zero_entry_even_if_another_is_nearer():
    colours = [RED, (200, 200, 200, 0), BLACK, (0, 0, 0, 0)]
    doc = _doc([[(0, 0, 0, 0), RED]], colours)
    _convert(doc)
    assert _indices(doc) == [[1, 0]]
    assert doc.palette.colors() == colours


def test_no_alpha_zero_pixel_appends_nothing():
    colours = [BLACK, WHITE, RED]
    rows = [[(10, 10, 10, 255), (240, 240, 240, 1), (250, 20, 20, 128)]]
    doc = _doc(rows, colours)
    expected = [[Palette(colours).nearest_index(c) for c in rows[0]]]
    _convert(doc)
    assert _indices(doc) == expected
    assert doc.palette.colors() == colours


def test_the_appended_entry_may_be_the_last_free_place():
    colours = FULL_OPAQUE[:-1]
    doc = _doc([[TRANSPARENT, BLACK]], colours)
    _convert(doc)
    assert doc.palette.colors() == colours + [TRANSPARENT]
    assert _indices(doc) == [[MAX_PALETTE_SIZE - 1, 0]]


def test_full_palette_with_an_alpha_zero_entry_converts():
    colours = FULL_OPAQUE[:-1] + [TRANSPARENT]
    doc = _doc([[TRANSPARENT, BLACK]], colours)
    _convert(doc)
    assert _indices(doc) == [[MAX_PALETTE_SIZE - 1, 0]]
    assert doc.palette.colors() == colours


def test_full_palette_without_an_alpha_zero_pixel_converts():
    doc = _doc([[WHITE, BLACK]], FULL_OPAQUE)
    _convert(doc)
    assert _indices(doc) == [[MAX_PALETTE_SIZE - 1, 0]]
    assert doc.palette.colors() == FULL_OPAQUE


def test_frames_share_one_appended_entry():
    colours = [BLACK, WHITE]
    doc = _doc([[TRANSPARENT, WHITE]], colours)
    doc.add_frame()
    _paint(_leaf(doc, 1).buffer, [[BLACK, TRANSPARENT]])
    _convert(doc)
    assert doc.palette.colors() == colours + [TRANSPARENT]
    assert _indices(doc, 0) == [[2, 1]]
    assert _indices(doc, 1) == [[0, 2]]


# -- visible pixels never become transparent (REQ-P3-LOGIC-019) --------------


@pytest.mark.parametrize("metric", METRICS)
def test_partial_alpha_maps_to_a_visible_entry(metric):
    # The alpha-0 entry comes first and is at least as near to alpha 1.
    doc = _doc([[(0, 0, 0, 1), (0, 0, 0, 254), TRANSPARENT]], [TRANSPARENT, BLACK])
    _convert(doc, metric=metric)
    assert _indices(doc) == [[1, 1, 0]]
    assert _resolved_alphas(doc) == [[255, 255, 0]]


@pytest.mark.parametrize(
    ("metric", "colours", "pixel"),
    [
        ("distance_sq", [(250, 250, 250, 0), BLACK], WHITE),
        ("ciede2000", [TRANSPARENT, BLACK], BLACK),
    ],
)
def test_alpha_zero_entry_is_never_chosen_even_when_nearest(metric, colours, pixel):
    general = (
        perceptual.nearest_index_perceptual
        if metric == "ciede2000"
        else Palette.nearest_index
    )
    assert general(Palette(colours), pixel) == 0  # nearest, ignoring the rule
    doc = _doc([[pixel]], colours)
    _convert(doc, metric=metric)
    assert _indices(doc) == [[1]]


@pytest.mark.parametrize("metric", METRICS)
def test_ties_among_visible_entries_take_the_lower_index(metric):
    doc = _doc([[BLACK]], [TRANSPARENT, BLACK, BLACK])
    _convert(doc, metric=metric)
    assert _indices(doc) == [[1]]


# -- a frame with one layer converts to what the canvas shows ----------------


@pytest.mark.parametrize("builder", [_hidden_doc, _zero_opacity_doc])
def test_single_layer_that_shows_nothing_converts_to_transparent(builder):
    doc = _same_as_with_an_empty_layer(lambda: builder([WHITE]))
    assert _resolved_alphas(doc) == [[0] * 4] * 2
    assert doc.palette.colors() == [WHITE, TRANSPARENT]


def test_what_a_mask_hides_on_a_single_layer_converts_to_transparent():
    doc = _same_as_with_an_empty_layer(lambda: _half_masked_doc([INK]))
    assert doc.palette.colors() == [INK, TRANSPARENT]
    assert _indices(doc) == [[1, 1, 0, 0]] * 2


def _see_through_doc(colours: Sequence[RGBA]) -> Document:
    doc = _doc([[INK] * 4] * 2, colours)
    _leaf(doc).opacity = 0.5
    return doc


def _partly_masked_doc(colours: Sequence[RGBA]) -> Document:
    return _with_mask(_doc([[INK] * 4] * 2, colours), [[128] * 4] * 2)


@pytest.mark.parametrize("builder", [_see_through_doc, _partly_masked_doc])
def test_partly_shown_single_layer_is_matched_by_its_flattened_pixel(builder):
    flat = _flat_pixel(builder([INK]))
    assert 0 < flat[3] < 255
    doc = _same_as_with_an_empty_layer(lambda: builder([INK, flat]))
    assert _indices(doc) == [[1] * 4] * 2
    assert doc.palette.colors() == [INK, flat]


def test_single_smart_layer_converts_to_the_picture_it_shows():
    doc = _same_as_with_an_empty_layer(lambda: _smart_alone_doc([BLACK, INK]))
    assert _indices(doc) == [[1] * 4] * 2
    assert doc.palette.colors() == [BLACK, INK]


# -- refusals (REQ-P3-LOGIC-020) ---------------------------------------------


@pytest.mark.parametrize("metric", METRICS)
def test_full_palette_without_alpha_zero_entry_refuses(metric):
    doc = _doc([[TRANSPARENT, BLACK]], FULL_OPAQUE)
    _assert_refused_unchanged(doc, metric=metric)


@pytest.mark.parametrize("pixel", [BLACK, (0, 0, 0, 1)])
def test_palette_of_alpha_zero_entries_refuses_a_visible_pixel(pixel):
    doc = _doc([[pixel, TRANSPARENT]], [TRANSPARENT, (255, 0, 0, 0)])
    _assert_refused_unchanged(doc)


def test_a_later_frame_can_refuse_the_whole_document():
    doc = _doc([[WHITE, BLACK]], FULL_OPAQUE)
    doc.add_frame()  # blank, so it needs an entry there is no room for
    _assert_refused_unchanged(doc)


@pytest.mark.parametrize("builder", [_hidden_doc, _half_masked_doc])
def test_single_hidden_or_masked_layer_can_cause_the_refusal(builder):
    _assert_refused_unchanged(builder(FULL_OPAQUE))


# -- empty palette -----------------------------------------------------------


def test_blank_document_with_an_empty_palette_converts():
    doc = Document(2, 2)
    command = _convert(doc)
    assert doc.palette.colors() == [TRANSPARENT]
    assert _indices(doc) == [[0, 0], [0, 0]]
    command.undo()
    assert doc.palette.colors() == []
    assert doc.mode is ColorMode.RGBA


@pytest.mark.parametrize("pixel", [BLACK, (0, 0, 0, 1)])
def test_empty_palette_refuses_a_visible_pixel(pixel):
    doc = _doc([[pixel, TRANSPARENT]], [])
    _assert_refused_unchanged(doc)


# -- Undo and Redo (REQ-P3-LOGIC-021) ----------------------------------------


def test_undo_restores_pixels_palette_and_mode_and_redo_reapplies():
    doc = Document(3, 2, palette=Palette(STARTER))
    palette = doc.palette
    pixels = _leaf(doc).buffer.data.copy()
    command = _convert(doc)
    applied = _indices(doc)
    assert doc.palette.colors() == STARTER + [TRANSPARENT]

    command.undo()
    assert doc.palette is palette
    assert palette.colors() == STARTER
    assert doc.mode is ColorMode.RGBA
    assert (_leaf(doc).buffer.data == pixels).all()

    command.execute()
    assert doc.palette is palette
    assert palette.colors() == STARTER + [TRANSPARENT]
    assert doc.mode is ColorMode.INDEXED
    assert _indices(doc) == applied


def test_undo_of_convert_to_rgba_restores_palette_layers_and_mode():
    colours = [BLACK, TRANSPARENT]
    doc = Document(2, 1, mode=ColorMode.INDEXED, palette=Palette(colours))
    _leaf(doc).buffer.data[:, :] = [[1, 0]]
    layers = doc.frames[0].layers
    command = doc.make_convert_to_rgba_command(doc.palette)
    command.execute()
    command.undo()
    assert doc.palette.colors() == colours
    assert doc.frames[0].layers is layers
    assert _indices(doc) == [[1, 0]]
    assert doc.mode is ColorMode.INDEXED


def test_convert_to_rgba_command_carries_the_palette():
    colours = [BLACK, TRANSPARENT]
    doc = Document(2, 1, mode=ColorMode.INDEXED, palette=Palette(colours))
    palette = doc.palette
    command = doc.make_convert_to_rgba_command(palette)
    command.execute()
    palette.replace(colours + [RED])  # changed behind the command's back
    command.undo()
    assert doc.palette is palette
    assert palette.colors() == colours


def test_undo_gives_a_single_masked_layer_its_mask_back():
    doc = _half_masked_doc([INK])
    layer = _leaf(doc)
    mask = layer.mask
    assert mask is not None
    mask_pixels = mask.data.copy()
    command = _convert(doc)
    assert _leaf(doc).mask is None
    assert _resolved_alphas(doc) == [[0, 0, 255, 255]] * 2
    command.undo()
    assert doc.frames[0].layers == [layer]
    assert layer.mask is mask
    assert (mask.data == mask_pixels).all()
    assert doc.palette.colors() == [INK]


def test_undo_gives_a_single_smart_layer_its_source_back():
    doc = _smart_alone_doc([BLACK, INK])
    layer = _leaf(doc)
    source = layer.smart_source
    command = _convert(doc)
    assert _leaf(doc).smart_source is None
    assert _indices(doc) == [[1] * 4] * 2
    command.undo()
    assert doc.frames[0].layers == [layer]
    assert layer.smart_source is source
    assert not layer.buffer.data.any()


# -- memory while the conversion is built ------------------------------------

_SIDE = 256
_RGBA_FRAME_BYTES = _SIDE * _SIDE * 4


def _build_memory(frames: int) -> Tuple[int, int]:
    """Build the convert command for ``frames`` equal frames, traced.

    Returns the peak of the memory allocated while building, and the size of the
    finished index buffers, both in bytes.
    """
    doc = Document(_SIDE, _SIDE, palette=Palette(STARTER))
    for _ in range(frames - 1):
        doc.add_frame()
    for frame in range(frames):
        buffer = _leaf(doc, frame).buffer
        buffer.fill(RED)
        buffer.data[0, 0] = TRANSPARENT

    gc.collect()
    was_tracing = tracemalloc.is_tracing()
    if not was_tracing:
        tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        before, _ = tracemalloc.get_traced_memory()
        command = doc.make_convert_to_indexed_command(doc.palette)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        if not was_tracing:
            tracemalloc.stop()

    command.execute()
    index_bytes = sum(_leaf(doc, f).buffer.data.nbytes for f in range(frames))
    assert index_bytes == frames * _SIDE * _SIDE
    return peak - before, index_bytes


def test_memory_beyond_the_index_buffers_does_not_grow_with_the_frame_count():
    # Bytes are counted, not time or process size, so load does not matter.
    _build_memory(2)  # whatever is allocated only once is allocated here
    few_peak, few_indices = _build_memory(2)
    many_peak, many_indices = _build_memory(16)
    assert few_peak >= _RGBA_FRAME_BYTES  # the pixel arrays are being traced
    growth = (many_peak - many_indices) - (few_peak - few_indices)
    # 14 more frames: room for two flattened frames, not for one per frame.
    assert growth < 2 * _RGBA_FRAME_BYTES


# -- to_indexed called directly ----------------------------------------------


@pytest.mark.parametrize("metric", METRICS)
def test_to_indexed_applies_the_rule_and_leaves_the_palette_alone(metric):
    colours = [BLACK, (255, 255, 255, 0), WHITE, TRANSPARENT]
    palette = Palette(colours)
    buffer = PixelBuffer(3, 1, ColorMode.RGBA)
    _paint(buffer, [[TRANSPARENT, WHITE, (0, 0, 0, 1)]])
    assert to_indexed(buffer, palette, metric=metric).data.tolist() == [[1, 2, 0]]
    assert palette.colors() == colours


@pytest.mark.parametrize("metric", METRICS)
@pytest.mark.parametrize(
    ("pixel", "colours"),
    [(TRANSPARENT, [BLACK, WHITE]), (BLACK, [TRANSPARENT])],
)
def test_to_indexed_raises_when_no_entry_may_be_used(metric, pixel, colours):
    palette = Palette(colours)
    buffer = PixelBuffer(1, 1, ColorMode.RGBA)
    buffer.set_pixel(0, 0, pixel)
    with pytest.raises(IndexedModeError):
        to_indexed(buffer, palette, metric=metric)
    assert palette.colors() == colours


# -- regression oracle: plain single layers keep the index of b85ad06 --------


def _from_hex(text: str) -> RGBA:
    red, green, blue, alpha = (int(text[i : i + 2], 16) for i in (1, 3, 5, 7))
    return red, green, blue, alpha


def _oracle_rows() -> List[List[RGBA]]:
    pixels = [_from_hex(p) for p in _FIXTURES["pixels"]]
    width = _FIXTURES["width"]
    return [pixels[i : i + width] for i in range(0, len(pixels), width)]


def _visible_pairs(
    rows: Sequence[Sequence[RGBA]], got: List[List[int]], want: Sequence[int]
) -> Tuple[List[int], List[int]]:
    alphas = [pixel[3] for row in rows for pixel in row]
    flat = [index for row in got for index in row]
    assert len(flat) == len(alphas) == len(want)
    return (
        [g for g, a in zip(flat, alphas) if a],
        [w for w, a in zip(want, alphas) if a],
    )


@pytest.mark.parametrize("mode", list(BlendMode), ids=lambda m: m.name)
@pytest.mark.parametrize("metric", METRICS)
@pytest.mark.parametrize("case", _FIXTURES["cases"], ids=lambda c: c["name"])
def test_plain_single_layer_keeps_the_recorded_indices(case, metric, mode):
    assert _FIXTURES["source_commit"].startswith("b85ad06")
    colours = [_from_hex(c) for c in case["palette"]]
    assert all(c[3] for c in colours)
    rows = _oracle_rows()
    doc = _doc(rows, colours)
    _leaf(doc).blend_mode = mode
    _convert(doc, metric=metric)
    got, want = _visible_pairs(rows, _indices(doc), case["indices"][metric])
    assert got == want


_channel = st.integers(min_value=0, max_value=255)
_pixel = st.tuples(_channel, _channel, _channel, _channel)
_visible_entry = st.tuples(
    _channel, _channel, _channel, st.integers(min_value=1, max_value=255)
)


@given(
    colours=st.lists(_visible_entry, min_size=1, max_size=6),
    rows=st.integers(min_value=1, max_value=4).flatmap(
        lambda width: st.lists(
            st.lists(_pixel, min_size=width, max_size=width), min_size=1, max_size=4
        )
    ),
    mode=st.sampled_from(list(BlendMode)),
    metric=st.sampled_from(METRICS),
)
def test_property_plain_single_layer_keeps_the_general_nearest_index(
    colours, rows, mode, metric
):
    # For palettes with no alpha-0 entry the conversion at b85ad06 was the
    # general nearest-colour lookup.
    general = (
        perceptual.nearest_index_perceptual
        if metric == "ciede2000"
        else Palette.nearest_index
    )
    before = Palette(colours)
    want = [general(before, pixel) for row in rows for pixel in row]
    doc = _doc(rows, colours)
    _leaf(doc).blend_mode = mode
    _convert(doc, metric=metric)
    got, expected = _visible_pairs(rows, _indices(doc), want)
    assert got == expected
