"""Phase-5 canvas frame-navigation / onion / pre-warm UI coverage (both themes).

Drives the ``CanvasScene`` frame-switch, onion-overlay and off-thread warm branches
that back the timeline seams (REQ-P5-UI-002/-011/-012 and the UI layer's streaming
pre-warm), so the ``pixelart_creator.ui`` branch gate holds (FU-9). UI-level only —
the onion/composite maths live in ``logic`` (Article I). Modest 64x64 canvases.

The last tests are on the pictures groups keep of their layers: a frame that is
shown again and a write into a hidden group free none of them at that moment,
and no old one is shown afterwards. Nothing is timed.
"""

from __future__ import annotations

import copy
import weakref
from typing import List, Tuple

import numpy as np
import pytest
from PySide6.QtCore import QRectF

from pixelart_creator.logic.blend import composite_stack
from pixelart_creator.logic.document import Document, Layer, LayerGroup
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.ui.canvas_scene import CanvasScene
from pixelart_creator.ui.theme import canvas_roles

STARTER = [(0, 0, 0, 255), (255, 255, 255, 255), (230, 30, 30, 255)]
RED = (230, 30, 30, 255)
GREEN = (30, 190, 60, 255)
BLUE = (40, 90, 220, 255)


def _rgba_doc(frames: int = 3) -> Document:
    doc = Document(64, 64, palette=Palette(STARTER))
    for _ in range(frames - 1):
        doc.add_frame()
    for i, colour in enumerate((RED, GREEN, BLUE, GREEN, RED)[:frames]):
        doc.frames[i].layers[0].buffer.fill_rect(0, 0, 64, 64, colour)
    return doc


@pytest.fixture
def make_scene(theme):
    def _make(doc: Document) -> CanvasScene:
        scene = CanvasScene(doc)
        scene.set_background_roles(*canvas_roles(theme))
        return scene

    return _make


def test_scene_reselect_same_frame_refreshes_onion(make_scene):
    """Re-selecting the active frame refreshes onion when settled, skips it on scrub."""
    scene = make_scene(_rgba_doc(3))
    scene.set_onion_settings(True, 1, 1, RED, BLUE)
    assert scene.set_frame_index(1) is True  # real switch to the middle frame
    assert len(scene._onion_item._ghosts) == 2
    # Re-select the same frame, settled -> onion recomputed (still shown).
    assert scene.set_frame_index(1, scrub=False) is True
    assert len(scene._onion_item._ghosts) == 2
    # Re-select the same frame while scrubbing -> fast path, no onion recompute.
    assert scene.set_frame_index(1, scrub=True) is True


def test_scene_set_frame_out_of_range(make_scene):
    """An out-of-range frame index is rejected (returns False, no switch)."""
    scene = make_scene(_rgba_doc(2))
    assert scene.set_frame_index(99) is False
    assert scene.frame_index == 0


def test_scene_scrub_switch_suppresses_onion(make_scene):
    """A scrub switch clears the onion overlay (kept off the interactive budget)."""
    scene = make_scene(_rgba_doc(3))
    scene.set_onion_settings(True, 1, 1, RED, BLUE)
    scene.set_frame_index(1)
    assert len(scene._onion_item._ghosts) == 2
    scene.set_frame_index(2, scrub=True)  # scrub clears onion
    assert scene._onion_item._ghosts == []


def test_scene_cache_hit_roundtrip(make_scene):
    """Switching away and back to a frame serves it from the per-frame cache."""
    scene = make_scene(_rgba_doc(3))
    scene.set_frame_index(1)
    scene.set_frame_index(0)
    assert scene.set_frame_index(1) is True  # cache hit
    assert scene.frame_index == 1


def test_scene_cold_playback_advance_is_async(qtbot, make_scene):
    """A cold playback advance (block_on_miss=False) holds display + warms off-thread."""
    scene = make_scene(_rgba_doc(4))
    # Frame 2 is cold (only the active frame 0 is warm at construction).
    assert scene.is_frame_warm(2) is False
    shown = scene.set_frame_index(2, scrub=True, block_on_miss=False)
    assert shown is False  # not displayed synchronously; warmed off-thread
    assert scene.frame_index == 0  # display held on the current frame
    scene.shutdown_prewarm()


def test_scene_refresh_frames_with_index(make_scene):
    """refresh_frames(index) rebinds the active frame after a structural op."""
    scene = make_scene(_rgba_doc(3))
    scene.refresh_frames(2)
    assert scene.frame_index == 2


def test_scene_indexed_doc_no_onion_no_warm(make_scene):
    """An indexed document skips compositing: always warm, no onion, warm is a no-op."""
    doc = Document(32, 32, mode=ColorMode.INDEXED, palette=Palette(STARTER))
    doc.add_frame()
    scene = make_scene(doc)
    assert scene.is_frame_warm(0) is True and scene.is_frame_warm(1) is True
    scene.set_onion_settings(True, 1, 1, RED, BLUE)  # non-compositing -> no ghosts
    assert scene._onion_item._ghosts == []
    scene.prewarm_frames([1])  # non-compositing -> no-op (no warm session)
    assert scene._warming is False


# --------------------------------------------------------------------------- #
# The stored pictures of groups                                               #
# --------------------------------------------------------------------------- #

# A group keeps the picture of its layers for one rectangle, here ``(x, y, w, h)``.
_WHOLE = (0, 0, 64, 64)
_PATCH = (2, 3, 4, 5)
_IN_PATCH = (3, 4)


def _filled_layer(name: str, colour: Tuple[int, int, int, int]) -> Layer:
    layer = Layer(PixelBuffer(64, 64, ColorMode.RGBA), name)
    layer.buffer.fill_rect(0, 0, 64, 64, colour)
    return layer


def _grouped_doc() -> Document:
    """Two frames: an opaque layer under "G1", and under "Outer" which holds "G2".

    "G1" holds "L1" and "G2" holds "L2". Both are partly transparent, so that
    neither group hides what the other one shows.
    """
    doc = Document(64, 64, palette=Palette(STARTER))
    doc.add_frame()
    for frame in doc.frames:
        frame.layers[0].buffer.fill_rect(0, 0, 64, 64, BLUE)
        under = _filled_layer("L1", (230, 30, 30, 160))
        over = _filled_layer("L2", (30, 200, 220, 100))
        frame.layers.append(LayerGroup("G1", [under]))
        frame.layers.append(LayerGroup("Outer", [LayerGroup("G2", [over])]))
    return doc


def _all_groups(doc: Document) -> List[LayerGroup]:
    """The three groups of the first frame."""
    _background, first, outer = doc.frames[0].layers
    return [first, outer, outer.children[0]]


def _buffers_of(doc: Document) -> Tuple[PixelBuffer, PixelBuffer, PixelBuffer]:
    """The first frame's pixels: the opaque layer's, "L1"'s and "L2"'s."""
    background, first, outer = doc.frames[0].layers
    return (
        background.buffer,
        first.children[0].buffer,
        outer.children[0].children[0].buffer,
    )


def _stored_pictures(
    groups: List[LayerGroup], region: Tuple[int, int, int, int]
) -> List[weakref.ReferenceType]:
    """A weak reference to each group's stored picture of ``region``."""
    found = []
    for group in groups:
        stored = group._composite_cache
        assert stored is not None, f"{group.name} has no stored picture"
        assert stored[0] == region, f"{group.name} stored {stored[0]}, not {region}"
        found.append(weakref.ref(stored[1]))
    return found


def _fresh_composite(doc: Document) -> np.ndarray:
    """The first frame composed from a copy that holds no stored group picture."""
    duplicate = copy.deepcopy(doc)
    duplicate.invalidate_caches(frame_index=0)
    return composite_stack(duplicate.frames[0].layers, 64, 64).data.copy()


def _canvas_differences(scene: CanvasScene, fresh: np.ndarray) -> List[str]:
    """What the canvas's picture gets wrong, as one line, or nothing."""
    shown = scene._composite.data
    wrong = np.argwhere((shown != fresh).any(axis=2)).tolist()
    if not wrong:
        return []
    y, x = wrong[0]
    return [
        f"{len(wrong)} pixel(s) of the canvas are old, first (x={x}, y={y}): "
        f"{tuple(shown[y, x].tolist())} for {tuple(fresh[y, x].tolist())}"
    ]


def test_scene_return_to_a_frame_holds_its_group_pictures_until_refreshed(make_scene):
    """REQ-P4-UI-015: coming back frees no picture; the next refresh replaces them."""
    doc = _grouped_doc()
    scene = make_scene(doc)
    scene.refresh_all()
    groups = _all_groups(doc)
    held = _stored_pictures(groups, _WHOLE)

    assert scene.set_frame_index(1) is True
    assert scene.is_frame_warm(0), "the first frame is not in the frame cache"
    assert scene.set_frame_index(0) is True
    on_arrival = [g.name for g, picture in zip(groups, held) if picture() is None]
    scene.refresh_rect(QRectF(*_PATCH), _buffers_of(doc)[0])  # no group is above it
    kept = [g.name for g, picture in zip(groups, held) if picture() is not None]

    assert not on_arrival, f"freed as the frame came back: {on_arrival}"
    assert not kept, f"old pictures still held after the refresh: {kept}"


def test_scene_return_to_a_frame_written_while_hidden_shows_the_write(make_scene):
    """REQ-P4-UI-012: a refresh that names another group does not show the old one."""
    doc = _grouped_doc()
    scene = make_scene(doc)
    scene.refresh_all()
    patch = QRectF(*_PATCH)
    scene.refresh_rect(patch)
    _stored_pictures(_all_groups(doc), _PATCH)  # every group now stores the patch
    _background, painted, elsewhere = _buffers_of(doc)
    x, y = _IN_PATCH

    assert scene.set_frame_index(1) is True
    before = _fresh_composite(doc)
    painted.set_pixel(x, y, GREEN)
    fresh = _fresh_composite(doc)
    assert (fresh[y, x] != before[y, x]).any(), "the write shows nothing new"
    assert scene.is_frame_warm(0), "the first frame is not in the frame cache"
    assert scene.set_frame_index(0) is True
    scene.refresh_rect(patch, elsewhere)

    assert _canvas_differences(scene, fresh) == []


def test_scene_write_into_a_hidden_group_holds_its_picture_and_shows_it(make_scene):
    """REQ-P4-UI-012, REQ-P4-UI-015: nothing is freed, and nothing old comes back."""
    doc = _grouped_doc()
    scene = make_scene(doc)
    scene.refresh_all()
    background, painted, _elsewhere = _buffers_of(doc)
    whole = QRectF(*_WHOLE)
    x, y = _IN_PATCH
    before = _fresh_composite(doc)
    (held,) = _stored_pictures(_all_groups(doc)[:1], _WHOLE)

    doc.set_layer_visible((1,), False).execute()
    scene.refresh_rect(whole, background)  # no group is above the opaque layer
    assert held() is not None, "hiding the group freed its picture"
    painted.set_pixel(x, y, GREEN)
    scene.refresh_rect(QRectF(*_PATCH), painted)
    wrong = [] if held() is not None else ["the write freed the hidden group's picture"]
    doc.set_layer_visible((1,), True).execute()
    scene.refresh_rect(whole, background)
    fresh = _fresh_composite(doc)
    assert (fresh[y, x] != before[y, x]).any(), "the write shows nothing new"

    wrong += _canvas_differences(scene, fresh)
    assert not wrong, "\n".join(wrong)
