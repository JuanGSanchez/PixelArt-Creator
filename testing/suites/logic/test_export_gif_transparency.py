"""GIF export keeps fully transparent pixels transparent (REQ-P7-LOGIC-015, -004).

Two halves, both decoded or compared through the pinned Pillow:

* **Frames with alpha-0 pixels.** Each decoded frame is transparent exactly at
  its alpha-0 pixels, no earlier frame shows through, partial alpha stays
  opaque, the file holds one ``GIF89a`` header, and the bytes repeat, also in a
  second process (ADR-0078).
* **Frames with no alpha-0 pixel.** The bytes equal those recorded from the
  encoder of commit ``b85ad06``, held in
  ``export_gif_transparency_fixtures.json`` beside this module. The recording
  is for the Pillow version named in that file: byte reproducibility is promised
  for one environment (ADR-0019).

A decoded frame count is asserted only where every frame differs from the one
before it. Exact colours are asserted on well-separated colours, and on any
colours that all fit one palette (REQ-P7-LOGIC-014). Zero Qt.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, Dict, List, Sequence, Tuple, cast

import numpy as np
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st
from PIL import Image

import pixelart_creator
from pixelart_creator.data.export_cli import main as export_cli_main
from pixelart_creator.data.project_io import save_project
from pixelart_creator.logic.constants import GIF_DEFAULT_LOOP_COUNT, MAX_PALETTE_SIZE
from pixelart_creator.logic.document import Document, Layer
from pixelart_creator.logic.export import (
    ExportError,
    ExportFormat,
    ExportRequest,
    encode_gif,
    export_document,
)
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer

FIXTURES = Path(__file__).with_name("export_gif_transparency_fixtures.json")

RED = (255, 0, 0, 255)
GREEN = (0, 255, 0, 255)
BLUE = (0, 0, 255, 255)
WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0, 255)
#: Fully transparent, but with colour channels set: only the alpha decides.
CLEAR = (200, 120, 40, 0)

Frames = List[np.ndarray]


# --------------------------------------------------------------------------- #
# Helpers                                                                      #
# --------------------------------------------------------------------------- #


def _canvas(width: int, height: int, color: Tuple[int, int, int, int]) -> np.ndarray:
    array = np.zeros((height, width, 4), dtype=np.uint8)
    array[:, :] = color
    return array


def _buffer(array: np.ndarray) -> PixelBuffer:
    buffer = PixelBuffer(array.shape[1], array.shape[0], ColorMode.RGBA)
    buffer.data[:, :] = array
    return buffer


def _encode(frames: Frames, durations: Sequence[int] | None = None) -> bytes:
    delays = list(durations) if durations is not None else [100] * len(frames)
    return encode_gif([_buffer(f) for f in frames], delays)


def _document(frames: Frames, durations: Sequence[int]) -> Document:
    """Build an RGBA document with one layer per frame holding ``frames[k]``."""
    document = Document(frames[0].shape[1], frames[0].shape[0])
    for index, array in enumerate(frames):
        if index:
            document.add_frame(duration_ms=durations[index])
        frame = document.frames[index]
        frame.duration_ms = durations[index]
        cast(Layer, frame.layers[0]).buffer.data[:, :] = array
    return document


def _decode(data: bytes) -> Tuple[Frames, List[int]]:
    """Decode every GIF frame to RGBA with Pillow, with its delay."""
    frames: Frames = []
    delays: List[int] = []
    with Image.open(BytesIO(data)) as image:
        for index in range(getattr(image, "n_frames", 1)):
            image.seek(index)
            delays.append(image.info.get("duration", 0))
            frames.append(np.array(image.convert("RGBA")))
    return frames, delays


def _assert_frame(decoded: np.ndarray, source: np.ndarray, label: str) -> None:
    """``decoded`` is transparent at the alpha-0 pixels of ``source``, else opaque."""
    wanted = np.where(source[:, :, 3] == 0, 0, 255)
    wrong = int(np.count_nonzero(decoded[:, :, 3] != wanted))
    assert wrong == 0, f"{label}: {wrong} pixel(s) with the wrong transparency"


def _assert_colours(decoded: np.ndarray, source: np.ndarray, label: str) -> None:
    visible = source[:, :, 3] > 0
    wrong = int(
        np.count_nonzero(np.any(decoded[visible, :3] != source[visible, :3], axis=1))
    )
    assert wrong == 0, f"{label}: {wrong} visible pixel(s) with the wrong colour"


def _assert_decodes_to(data: bytes, frames: Frames) -> None:
    """Frame count, transparency and exact colours; neighbours must differ."""
    decoded, _ = _decode(data)
    assert len(decoded) == len(frames)
    for index, (got, source) in enumerate(zip(decoded, frames)):
        _assert_frame(got, source, f"frame {index}")
        _assert_colours(got, source, f"frame {index}")


def _assert_one_header(data: bytes) -> None:
    assert data.find(b"GIF89a") == 0
    assert data.count(b"GIF89a") == 1


def _moving_square(width: int, height: int, count: int) -> Frames:
    """A transparent canvas with a two-colour square that moves each frame."""
    frames: Frames = []
    for index in range(count):
        array = _canvas(width, height, CLEAR)
        x = 1 + index * 5
        array[2:10, x : x + 8] = RED
        array[10:12, x : x + 8] = BLUE
        frames.append(array)
    return frames


# --------------------------------------------------------------------------- #
# Frames with alpha-0 pixels                                                   #
# --------------------------------------------------------------------------- #

#: Run in a second interpreter: rebuild the same document and print its GIF.
_CHILD = """
import sys
import numpy as np
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.export import ExportFormat, ExportRequest, export_document

saved = np.load(sys.argv[1])
frames, durations = saved["frames"], [int(d) for d in saved["durations"]]
document = Document(frames.shape[2], frames.shape[1])
for index, array in enumerate(frames):
    if index:
        document.add_frame(duration_ms=durations[index])
    document.frames[index].duration_ms = durations[index]
    document.frames[index].layers[0].buffer.data[:, :] = array
request = ExportRequest(fmt=ExportFormat.GIF)
sys.stdout.buffer.write(export_document(document, request).image_bytes)
"""


def test_rgba_document_gif_is_transparent_at_alpha_0_and_repeats_its_bytes(
    tmp_path: Path,
) -> None:
    """REQ-P7-LOGIC-015, -004: exact transparency; same bytes, two processes."""
    frames = _moving_square(20, 14, 3)
    durations = [100, 500, 100]
    document = _document(frames, durations)
    request = ExportRequest(fmt=ExportFormat.GIF)

    first = export_document(document, request).image_bytes
    second = export_document(document, request).image_bytes
    saved = tmp_path / "frames.npz"
    np.savez(saved, frames=np.stack(frames), durations=np.array(durations))
    package_root = str(Path(pixelart_creator.__file__).resolve().parents[1])
    child = subprocess.run(
        [sys.executable, "-c", _CHILD, str(saved)],
        env={**os.environ, "PYTHONPATH": package_root},
        capture_output=True,
        check=True,
        timeout=120,
    )

    _assert_decodes_to(first, frames)
    assert second == first
    assert child.stdout == first


def test_no_earlier_frame_shows_through_a_transparent_pixel() -> None:
    """REQ-P7-LOGIC-015: a pixel opaque in frame 0, alpha 0 in frame 1, is clear."""
    first = _canvas(8, 8, RED)
    second = _canvas(8, 8, GREEN)
    second[2:6, 2:6] = CLEAR

    _assert_decodes_to(_encode([first, second]), [first, second])


def test_partly_transparent_pixels_stay_opaque() -> None:
    """REQ-P7-LOGIC-015: only alpha 0 is transparent; 1, 128, 254 are not."""
    frame = _canvas(8, 8, CLEAR)
    frame[0, :] = (255, 0, 0, 1)
    frame[1, :] = (0, 255, 0, 254)
    frame[2, :] = (0, 0, 255, 128)
    frame[3, :] = WHITE

    _assert_decodes_to(_encode([frame]), [frame])


def test_blank_frames_after_drawn_frames_leave_one_gif_header() -> None:
    """REQ-P7-LOGIC-015: the second-header fault of a blank frame cannot occur.

    A fully transparent frame after a disposal-2 frame makes Pillow's own
    animation writer put a second header inside the file (Pillow issue 10691).
    Every frame here differs from the one before it.
    """
    drawn = _moving_square(24, 18, 2)
    blank = _canvas(24, 18, CLEAR)
    frames = [drawn[0], blank, drawn[1], blank]

    data = _encode(frames)

    _assert_one_header(data)
    _assert_decodes_to(data, frames)


@pytest.mark.parametrize("count", [1, 2], ids=["one-frame", "two-frames"])
def test_frames_with_no_visible_pixel_export_fully_transparent(count: int) -> None:
    """REQ-P7-LOGIC-015: with nothing visible, every decoded pixel is clear."""
    blank = _canvas(8, 8, CLEAR)

    data = _encode([blank] * count)

    _assert_one_header(data)
    decoded, _ = _decode(data)
    for index, got in enumerate(decoded):
        _assert_frame(got, blank, f"frame {index}")


def test_near_black_pixels_stay_visible_among_more_than_255_colours() -> None:
    """REQ-P7-LOGIC-015: no visible pixel is written with the transparent index."""
    index = np.arange(64 * 64)
    frame = np.zeros((64, 64, 4), dtype=np.uint8)
    frame[:, :, 0] = (96 + (index * 7) % 160).reshape(64, 64)
    frame[:, :, 1] = (96 + (index // 160 * 13) % 160).reshape(64, 64)
    frame[:, :, 2] = (96 + (index * 11) % 157).reshape(64, 64)
    frame[:, :, 3] = 255
    for k in range(45):
        frame[10, k] = (k % 4, (k // 4) % 4, (k // 16) % 4, 255)
    frame[40:48, 40:48] = CLEAR
    visible = frame[frame[:, :, 3] > 0]
    assert len(np.unique(visible, axis=0)) > MAX_PALETTE_SIZE - 1

    decoded, _ = _decode(_encode([frame]))

    assert len(decoded) == 1
    _assert_frame(decoded[0], frame, "frame 0")


def test_visible_black_beside_transparent_pixels_stays_black() -> None:
    """REQ-P7-LOGIC-015: opaque black is not taken for the transparent entry."""
    frame = _canvas(8, 8, CLEAR)
    frame[0:3, :] = BLACK
    frame[3, :] = WHITE
    frame[4, :] = RED

    _assert_decodes_to(_encode([frame]), [frame])


def test_colours_under_transparent_pixels_take_no_palette_entry() -> None:
    """REQ-P7-LOGIC-015: hidden colours do not disturb the visible ones."""
    index = np.arange(64 * 64)
    frame = np.zeros((64, 64, 4), dtype=np.uint8)
    frame[:, :, 0] = (index % 256).reshape(64, 64)
    frame[:, :, 1] = (index // 16 % 256).reshape(64, 64)
    frame[:, :, 2] = (index * 3 % 256).reshape(64, 64)
    # As many well-separated visible colours as such a GIF can hold, one pixel
    # each: a single entry spent on a hidden colour would merge two of them.
    for k in range(MAX_PALETTE_SIZE - 1):
        rgb = (k % 8 * 32, k // 8 % 8 * 32, k // 64 * 64)
        frame[k // 64 * 16, k % 64] = (*rgb, 255)

    _assert_decodes_to(_encode([frame]), [frame])


def test_each_transparent_frame_keeps_its_delay_and_the_loop_count() -> None:
    """REQ-P7-LOGIC-015, -004: per-frame delays and the loop survive."""
    frames = _moving_square(20, 14, 3)

    data = encode_gif([_buffer(f) for f in frames], [100, 500, 100], loop=3)

    _assert_decodes_to(data, frames)
    assert _decode(data)[1] == [100, 500, 100]
    with Image.open(BytesIO(data)) as image:
        assert image.info["loop"] == 3


_PIXELS = st.sampled_from(
    [CLEAR, (0, 0, 0, 0), RED, GREEN, BLUE, WHITE, BLACK, (255, 0, 0, 1)]
)
_SEQUENCES = st.lists(
    st.lists(_PIXELS, min_size=16, max_size=16), min_size=1, max_size=4
)


@settings(max_examples=60, deadline=None, derandomize=True)
@given(_SEQUENCES)
def test_property_decoded_frames_follow_the_alpha_of_the_source(
    pixels: List[List[Tuple[int, int, int, int]]],
) -> None:
    """REQ-P7-LOGIC-015, -004: any small animation decodes as drawn, and repeats."""
    frames = [np.array(p, dtype=np.uint8).reshape(4, 4, 4) for p in pixels]
    shown = [np.where(f[:, :, 3:] == 0, 0, f[:, :, :3]) for f in frames]
    alpha = [f[:, :, 3] == 0 for f in frames]
    for k in range(1, len(frames)):
        assume(
            not (
                np.array_equal(shown[k], shown[k - 1])
                and np.array_equal(alpha[k], alpha[k - 1])
            )
        )

    data = _encode(frames)

    _assert_one_header(data)
    _assert_decodes_to(data, frames)
    assert _encode(frames) == data


# --------------------------------------------------------------------------- #
# Colours of frames with alpha-0 pixels, of an RGBA document                   #
# --------------------------------------------------------------------------- #


def _many_colour_frames() -> Frames:
    """Two frames: 200 visible colours in all, many of them one step apart.

    The alpha of the visible pixels varies, so there are more distinct RGBA
    values than a palette holds: only the distinct RGB values fit.
    """
    colours = np.array(
        [(40 + k % 10, 80 + k // 10, 160, 255) for k in range(200)], dtype=np.uint8
    )
    rng = np.random.default_rng(200255)
    frames: Frames = []
    for part in (np.arange(0, 120), np.arange(80, 200)):
        indices = rng.choice(part, 40 * 40)
        indices[: part.size] = part
        frame = colours[indices].reshape(40, 40, 4)
        frame[:, :, 3] = rng.choice([1, 128, 255], (40, 40))
        frame[30:, :] = CLEAR
        frames.append(frame)
    return frames


def test_rgba_document_gif_with_alpha_0_keeps_many_colours() -> None:
    """REQ-P7-LOGIC-014, -004: every visible pixel keeps its colour."""
    frames = _many_colour_frames()
    visible = np.concatenate([f[f[:, :, 3] > 0] for f in frames])
    assert len(np.unique(visible[:, :3], axis=0)) == 200
    assert len(np.unique(visible, axis=0)) > MAX_PALETTE_SIZE
    document = _document(frames, [100, 200])

    result = export_document(document, ExportRequest(fmt=ExportFormat.GIF))

    _assert_decodes_to(result.image_bytes, frames)


@pytest.mark.parametrize("mode", [ColorMode.RGBA, ColorMode.INDEXED], ids=str)
def test_256_visible_colours_beside_transparent_pixels_still_export(
    mode: ColorMode,
) -> None:
    """REQ-P7-LOGIC-014: one colour too many for exact colours is no failure.

    A hidden layer makes the second frame transparent, so the palette of the
    indexed document needs no transparent entry and all 256 entries are visible.
    """
    colours = [
        (k % 8 * 32, k // 8 % 8 * 32, k // 64 * 64, 255)
        for k in range(MAX_PALETTE_SIZE)
    ]
    full = np.array(colours, dtype=np.uint8).reshape(16, 16, 4)
    document = _document([full, full[::-1].copy()], [100, 100])
    if mode is ColorMode.INDEXED:
        document.palette = Palette(colours)
        document.make_convert_to_indexed_command(document.palette).execute()
        assert len(document.palette.colors()) == MAX_PALETTE_SIZE
    assert document.mode is mode
    cast(Layer, document.frames[1].layers[0]).visible = False

    data = export_document(document, ExportRequest(fmt=ExportFormat.GIF)).image_bytes

    _assert_one_header(data)
    decoded, _ = _decode(data)
    assert len(decoded) == 2
    _assert_frame(decoded[0], full, "frame 0")
    _assert_frame(decoded[1], _canvas(16, 16, CLEAR), "frame 1")


# --------------------------------------------------------------------------- #
# Frames with no alpha-0 pixel: byte for byte as before                        #
# --------------------------------------------------------------------------- #


def _ramp(width: int, height: int, seed: int, alpha: int = 255) -> np.ndarray:
    """A deterministic many-colour frame; ``seed`` shifts it."""
    index = np.arange(width * height) + seed
    array = np.zeros((height, width, 4), dtype=np.uint8)
    array[:, :, 0] = (index * 5 % 256).reshape(height, width)
    array[:, :, 1] = (index * 3 // 4 % 256).reshape(height, width)
    array[:, :, 2] = (index * 11 % 251).reshape(height, width)
    array[:, :, 3] = alpha
    return array


def _case_opaque_animation() -> Tuple[Frames, List[int], int]:
    frames = [_canvas(8, 8, color) for color in (RED, BLACK, BLUE)]
    return frames, [100, 500, 100], GIF_DEFAULT_LOOP_COUNT


def _case_partial_alpha() -> Tuple[Frames, List[int], int]:
    frames = [_ramp(16, 16, 0), _ramp(16, 16, 97)]
    for frame in frames:
        frame[:, :, 3] = (1 + np.arange(256) % 254).reshape(16, 16)
    return frames, [40, 60], GIF_DEFAULT_LOOP_COUNT


def _case_single_frame() -> Tuple[Frames, List[int], int]:
    return [_ramp(8, 8, 3)], [100], GIF_DEFAULT_LOOP_COUNT


def _case_many_colours() -> Tuple[Frames, List[int], int]:
    return [_ramp(32, 32, 0), _ramp(32, 32, 500)], [100, 100], GIF_DEFAULT_LOOP_COUNT


def _case_repeated_frames() -> Tuple[Frames, List[int], int]:
    first = _canvas(24, 20, WHITE)
    first[4:12, 4:12] = RED
    last = _canvas(24, 20, WHITE)
    last[8:16, 10:18] = BLUE
    return [first, first.copy(), last], [100, 200, 300], 3


_CASES: Dict[str, Callable[[], Tuple[Frames, List[int], int]]] = {
    "opaque-animation": _case_opaque_animation,
    "partial-alpha": _case_partial_alpha,
    "single-frame": _case_single_frame,
    "many-colours": _case_many_colours,
    "repeated-frames": _case_repeated_frames,
}


def _layered_document() -> Document:
    """An RGBA document: an opaque base with a half-transparent layer above."""
    document = _document([_ramp(16, 16, 0), _ramp(16, 16, 40)], [120, 240])
    for frame in document.frames:
        overlay = PixelBuffer(16, 16, ColorMode.RGBA)
        overlay.data[4:12, 4:12] = (0, 0, 255, 128)
        frame.layers.append(Layer(name="overlay", buffer=overlay))
    return document


def _recorded(name: str) -> bytes:
    recording = json.loads(FIXTURES.read_bytes())
    return base64.b64decode(recording["cases"][name])


@pytest.mark.parametrize("name", list(_CASES))
def test_gif_without_alpha_0_is_byte_identical_to_the_recording(name: str) -> None:
    """REQ-P7-LOGIC-004: no alpha-0 pixel, so the bytes do not change."""
    frames, durations, loop = _CASES[name]()
    assert all(frame[:, :, 3].min() > 0 for frame in frames)

    data = encode_gif([_buffer(f) for f in frames], durations, loop=loop)

    assert data == _recorded(name)


def test_rgba_document_without_alpha_0_is_byte_identical_to_the_recording() -> None:
    """REQ-P7-LOGIC-004: the same holds for a layered document export."""
    result = export_document(_layered_document(), ExportRequest(fmt=ExportFormat.GIF))

    assert result.image_bytes == _recorded("rgba-document")


# --------------------------------------------------------------------------- #
# Parts that cannot be joined: an export error, never a guessed file           #
# --------------------------------------------------------------------------- #

_CONTROL = b"!\xf9\x04"  # graphic control extension
_LOOP = b"!\xff\x0bNETSCAPE2.0"  # loop extension, 19 bytes in all


def _with_comment_block(part: bytes) -> bytes:
    at = part.index(_CONTROL)
    return part[:at] + b"!\xfe\x01x\x00" + part[at:]


def _without_loop_block(part: bytes) -> bytes:
    at = part.index(_LOOP)
    return part[:at] + part[at + 19 :]


def _with_second_image(part: bytes) -> bytes:
    at = part.index(_CONTROL)
    return part[:-1] + part[at:-1] + part[-1:]


def _with_byte_after_trailer(part: bytes) -> bytes:
    return part + b"\x00"


_OTHER_LAYOUTS: Dict[str, Callable[[bytes], bytes]] = {
    "comment-block": _with_comment_block,
    "no-loop-block": _without_loop_block,
    "second-image": _with_second_image,
    "byte-after-trailer": _with_byte_after_trailer,
}


def _change_gif_output(
    monkeypatch: pytest.MonkeyPatch, change: Callable[[bytes], bytes]
) -> None:
    """Make Pillow's GIF writer lay its output out as ``change`` returns it."""
    real_save = Image.Image.save

    def save(image: Image.Image, fp: Any, *args: Any, **kwargs: Any) -> None:
        if kwargs.get("format") != "GIF":
            real_save(image, fp, *args, **kwargs)
            return
        written = BytesIO()
        real_save(image, written, *args, **kwargs)
        fp.write(change(written.getvalue()))

    monkeypatch.setattr(Image.Image, "save", save)


@pytest.mark.parametrize("layout", list(_OTHER_LAYOUTS))
def test_unexpected_encoder_output_is_an_export_error(
    monkeypatch: pytest.MonkeyPatch, layout: str
) -> None:
    """REQ-P7-LOGIC-015: a part laid out another way is refused, not joined."""
    frames = _moving_square(20, 14, 2)
    buffers = [_buffer(f) for f in frames]
    _change_gif_output(monkeypatch, _OTHER_LAYOUTS[layout])

    with pytest.raises(ExportError, match="unexpected encoder output"):
        encode_gif(buffers, [100, 100])

    for buffer, frame in zip(buffers, frames):
        np.testing.assert_array_equal(buffer.data, frame)


def test_unjoinable_output_fails_from_the_command_line_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-P7-LOGIC-015, REQ-P7-UI-008: exit code 1; an older file survives."""
    project = tmp_path / "animation.pixproj"
    save_project(_document(_moving_square(20, 14, 2), [100, 100]), project)
    output = tmp_path / "animation.gif"
    older = b"the file of an earlier export"
    output.write_bytes(older)
    _change_gif_output(monkeypatch, _with_byte_after_trailer)

    code = export_cli_main(
        ["--input", str(project), "--format", "gif", "--output", str(output)]
    )

    assert code == 1
    assert output.read_bytes() == older
    assert sorted(tmp_path.iterdir()) == sorted([project, output])


def test_transparent_frames_of_different_sizes_are_an_export_error() -> None:
    """REQ-P7-LOGIC-015: parts whose headers differ are not joined."""
    frames = [_moving_square(20, 14, 1)[0], _moving_square(24, 14, 1)[0]]
    buffers = [_buffer(f) for f in frames]

    with pytest.raises(ExportError, match="headers differ"):
        encode_gif(buffers, [100, 100])

    for buffer, frame in zip(buffers, frames):
        np.testing.assert_array_equal(buffer.data, frame)
