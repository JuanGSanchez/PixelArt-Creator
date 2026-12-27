"""Transparency through Convert to Indexed, ``.pixproj`` and Convert to RGBA.

``REQ-P3-LOGIC-022`` (GitHub #76): an indexed document whose pixels use an
alpha-0 palette entry keeps them transparent when it is saved as ``.pixproj``
and reopened, the palette reopening equal to the saved one, and when it is
converted back to RGBA.

``palette_ops.to_rgba`` already returns the alpha of the palette entry, and
``.pixproj`` already stores it; the control test below shows both. So every
case that starts from an RGBA document whose palette has no alpha-0 entry
depends on the conversion step alone.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic.color import TRANSPARENT
from pixelart_creator.logic.document import Document, iter_layers
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer

BLACK = (0, 0, 0, 255)
RED = (255, 0, 0, 255)
GREEN = (0, 255, 0, 255)
WHITE = (255, 255, 255, 255)

# No entry has alpha 0; black sits at index 0, as in the starter palette.
OPAQUE_ENTRIES = [BLACK, RED, GREEN, WHITE]

# 3x2, row by row. The last transparent pixel carries hidden colour.
PIXELS = [
    [TRANSPARENT, BLACK, RED],
    [GREEN, WHITE, (255, 0, 0, 0)],
]
SOURCE = np.array(PIXELS, dtype=np.uint8)
CLEAR = SOURCE[..., 3] == 0


def _layer_buffer(doc: Document) -> PixelBuffer:
    """Return the buffer of the only layer of the only frame."""
    (layer,) = iter_layers(doc.frames[0].layers)
    return layer.buffer


def _mixed_document(entries: list[tuple[int, int, int, int]]) -> Document:
    """Return an RGBA document holding opaque and alpha-0 pixels."""
    doc = Document(3, 2, palette=Palette(list(entries)))
    buffer = _layer_buffer(doc)
    for y, row in enumerate(PIXELS):
        for x, colour in enumerate(row):
            buffer.set_pixel(x, y, colour)
    return doc


def _converted_document(entries: list[tuple[int, int, int, int]]) -> Document:
    doc = _mixed_document(entries)
    doc.make_convert_to_indexed_command(doc.palette).execute()
    return doc


def _save_and_reopen(doc: Document, tmp_path: Path) -> Document:
    return pio.load_project(pio.save_project(doc, tmp_path / "transparent"))


def _resolved(doc: Document) -> np.ndarray:
    """Return each indexed pixel's RGBA value as the document's palette gives it."""
    entries = np.array(doc.palette.colors(), dtype=np.uint8)
    return entries[_layer_buffer(doc).data]


def _converted_back(doc: Document) -> np.ndarray:
    doc.make_convert_to_rgba_command(doc.palette).execute()
    assert doc.mode is ColorMode.RGBA
    return _layer_buffer(doc).data


def _assert_transparency_kept(rgba: np.ndarray) -> None:
    """Alpha-0 source pixels have alpha 0; opaque ones keep their colour."""
    assert rgba[..., 3][CLEAR].tolist() == [0] * int(CLEAR.sum())
    assert np.array_equal(rgba[~CLEAR], SOURCE[~CLEAR])


def test_transparent_pixels_stay_transparent_after_save_and_reopen(
    tmp_path: Path,
) -> None:
    loaded = _save_and_reopen(_converted_document(OPAQUE_ENTRIES), tmp_path)

    assert loaded.mode is ColorMode.INDEXED
    _assert_transparency_kept(_resolved(loaded))


def test_reopened_palette_equals_the_saved_one_with_its_transparent_entry(
    tmp_path: Path,
) -> None:
    doc = _converted_document(OPAQUE_ENTRIES)

    loaded = _save_and_reopen(doc, tmp_path)

    assert loaded.palette.colors() == doc.palette.colors()
    assert loaded.palette.colors() == [*OPAQUE_ENTRIES, TRANSPARENT]


def test_converting_back_to_rgba_gives_alpha_zero_again() -> None:
    doc = _converted_document(OPAQUE_ENTRIES)

    _assert_transparency_kept(_converted_back(doc))


def test_reopened_document_converted_back_to_rgba_has_alpha_zero(
    tmp_path: Path,
) -> None:
    loaded = _save_and_reopen(_converted_document(OPAQUE_ENTRIES), tmp_path)

    _assert_transparency_kept(_converted_back(loaded))


@pytest.mark.parametrize("position", ["first", "last"])
def test_control_existing_transparent_entry_survives_reopen_and_convert_back(
    position: str, tmp_path: Path
) -> None:
    # Only the hidden-colour-free alpha-0 value is used here, so that nearest
    # colour matching alone already lands on the existing entry.
    doc = _mixed_document(
        [TRANSPARENT, *OPAQUE_ENTRIES]
        if position == "first"
        else [*OPAQUE_ENTRIES, TRANSPARENT]
    )
    _layer_buffer(doc).set_pixel(2, 1, TRANSPARENT)
    source = _layer_buffer(doc).data.copy()
    doc.make_convert_to_indexed_command(doc.palette).execute()

    loaded = _save_and_reopen(doc, tmp_path)

    assert loaded.palette.colors() == doc.palette.colors()
    assert np.array_equal(_resolved(loaded), source)
    assert np.array_equal(_converted_back(loaded), source)
