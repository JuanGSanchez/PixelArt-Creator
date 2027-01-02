"""Export of an indexed document (REQ-P7-LOGIC-014, -015; REQ-P7-UI-008).

Every case starts from an RGBA document that mixes opaque and alpha-0 pixels,
with a palette that has no alpha-0 entry, converted by the product's own
Convert to Indexed. Each exported file is decoded with Pillow: it must be
transparent exactly where the document was, and hold the palette colour
elsewhere.

The last group exports GIFs whose visible colours fit the format, many of them
or one step apart: every visible pixel must come back as its palette entry's
colour.

The routes are the direct engine call, the batch runner, the command line and
the engine presets. The cases that decode the transparency of a GIF carry
``gif_alpha`` in their names, so that they can be selected as one group.

The failure cases cover the four files an export writes (image, metadata JSON,
Unity ``.meta``, Godot ``.tres``): a write that stops half way leaves no partial
file, no temporary file, and an older file at that path survives. Zero Qt.
"""

from __future__ import annotations

import builtins
import contextlib
import errno
import io
from pathlib import Path
from typing import Any, Iterator, List, Optional, Tuple, cast

import numpy as np
import pytest
from PIL import Image
from PIL.GifImagePlugin import GifImageFile

from pixelart_creator.data.export_cli import main as export_cli_main
from pixelart_creator.data.export_io import write_engine_preset, write_export
from pixelart_creator.data.project_io import save_project
from pixelart_creator.logic.document import Document, Layer, LayerGroup, LayerNode
from pixelart_creator.logic.export import (
    EnginePreset,
    ExportError,
    ExportFormat,
    ExportRequest,
    ExportResult,
    export_document,
    flatten_frame,
    run_batch,
)
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer

WIDTH = 6
HEIGHT = 4
RED = (255, 0, 0, 255)
GREEN = (0, 255, 0, 255)
BLUE = (0, 0, 255, 255)
CLEAR = (0, 0, 0, 0)
FRAME_COUNT = 2

SHEET_LIKE = (ExportFormat.SPRITE_SHEET, ExportFormat.ATLAS)
STILL_FORMATS = (ExportFormat.PNG, ExportFormat.SPRITE_SHEET, ExportFormat.ATLAS)


# --------------------------------------------------------------------------- #
# The converted document                                                       #
# --------------------------------------------------------------------------- #


def source_pixels() -> List[np.ndarray]:
    """Return the RGBA pixels of both frames; their transparent areas differ."""
    first = np.full((HEIGHT, WIDTH, 4), RED, dtype=np.uint8)
    first[:, 3:] = GREEN
    first[0, :] = CLEAR
    first[2, 2] = CLEAR
    second = np.full((HEIGHT, WIDTH, 4), BLUE, dtype=np.uint8)
    second[2:, :] = RED
    second[:, 0] = CLEAR
    second[1, 4] = CLEAR
    return [first, second]


def converted_document() -> Document:
    """Return the two-frame document after Convert to Indexed."""
    document = Document(WIDTH, HEIGHT, palette=Palette([RED, GREEN, BLUE]))
    document.add_frame(duration_ms=200)
    for frame, pixels in zip(document.frames, source_pixels()):
        cast(Layer, frame.layers[0]).buffer.data[:, :] = pixels
    document.make_convert_to_indexed_command(document.palette).execute()
    return document


def snapshot(document: Document) -> Tuple[Any, ...]:
    """Return everything an export must leave alone, with object identities."""

    def node_state(node: LayerNode) -> Tuple[Any, ...]:
        common = (
            id(node),
            node.name,
            node.layer_id,
            node.visible,
            node.opacity,
            node.blend_mode,
            id(node.mask),
        )
        if isinstance(node, LayerGroup):
            return common + (tuple(node_state(child) for child in node.children),)
        return common + (
            id(node.buffer),
            node.buffer.mode,
            node.buffer.data.tobytes(),
        )

    return (
        document.mode,
        id(document.palette),
        tuple(document.palette.colors()),
        tuple(
            (frame.duration_ms, tuple(node_state(node) for node in frame.layers))
            for frame in document.frames
        ),
    )


# --------------------------------------------------------------------------- #
# Decoding oracle                                                              #
# --------------------------------------------------------------------------- #


def decode(data: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(data)) as image:
        return np.asarray(image.convert("RGBA")).copy()


def decode_gif(data: bytes) -> List[np.ndarray]:
    frames: List[np.ndarray] = []
    with Image.open(io.BytesIO(data)) as image:
        gif = cast(GifImageFile, image)
        for index in range(gif.n_frames):
            gif.seek(index)
            frames.append(np.asarray(gif.convert("RGBA")).copy())
    return frames


def assert_picture(decoded: np.ndarray, expected: np.ndarray) -> None:
    """Transparent exactly where ``expected`` is; its colour everywhere else."""
    assert decoded.shape == expected.shape
    transparent = expected[:, :, 3] == 0
    np.testing.assert_array_equal(decoded[:, :, 3] == 0, transparent)
    np.testing.assert_array_equal(decoded[~transparent], expected[~transparent])


def assert_gif_pictures(data: bytes) -> None:
    decoded = decode_gif(data)
    expected = source_pixels()
    assert len(decoded) == len(expected)  # the two frames differ
    for picture, wanted in zip(decoded, expected):
        assert_picture(picture, wanted)


def assert_sheet_pictures(data: bytes, rects: List[Tuple[int, int, int, int]]) -> None:
    """Check every sprite of a sheet or atlas at the rectangle given for it."""
    image = decode(data)
    assert len(rects) == FRAME_COUNT
    for (x, y, w, h), wanted in zip(rects, source_pixels()):
        assert_picture(image[y : y + h, x : x + w], wanted)


def assert_still_result(result: ExportResult, request: ExportRequest) -> None:
    if request.fmt is ExportFormat.PNG:
        assert_picture(decode(result.image_bytes), source_pixels()[request.frame_index])
        return
    assert result.metadata is not None
    assert_sheet_pictures(
        result.image_bytes, [(r.x, r.y, r.w, r.h) for r in result.metadata.frames]
    )


def still_requests(fmt: ExportFormat) -> List[ExportRequest]:
    """PNG exports one frame at a time; the other formats take every frame."""
    if fmt is ExportFormat.PNG:
        return [ExportRequest(fmt=fmt, frame_index=k) for k in range(FRAME_COUNT)]
    return [ExportRequest(fmt=fmt)]


# --------------------------------------------------------------------------- #
# Premise                                                                      #
# --------------------------------------------------------------------------- #


def test_converted_document_is_indexed_with_one_appended_transparent_entry() -> None:
    """The starting point of every case below (REQ-P3-LOGIC-018)."""
    document = converted_document()

    assert document.mode is ColorMode.INDEXED
    assert document.palette.colors() == [RED, GREEN, BLUE, CLEAR]
    for frame, pixels in zip(document.frames, source_pixels()):
        indices = cast(Layer, frame.layers[0]).buffer.data
        np.testing.assert_array_equal(indices == 3, pixels[:, :, 3] == 0)


# --------------------------------------------------------------------------- #
# Direct engine route: PNG, sprite sheet, atlas                                #
# --------------------------------------------------------------------------- #


def test_indexed_png_export_keeps_transparency() -> None:
    """REQ-P7-LOGIC-014: each frame exports as PNG through the palette."""
    document = converted_document()

    for request in still_requests(ExportFormat.PNG):
        result = export_document(document, request)
        assert_still_result(result, request)


@pytest.mark.parametrize("fmt", SHEET_LIKE, ids=lambda f: f.value)
def test_indexed_sheet_and_atlas_export_keep_transparency(fmt: ExportFormat) -> None:
    """REQ-P7-LOGIC-014: sprite sheet and atlas export through the palette."""
    document = converted_document()
    request = ExportRequest(fmt=fmt)

    result = export_document(document, request)

    assert result.metadata_json is not None
    assert_still_result(result, request)


# --------------------------------------------------------------------------- #
# GIF                                                                          #
# --------------------------------------------------------------------------- #


def test_indexed_gif_export_gives_a_readable_gif() -> None:
    """REQ-P7-LOGIC-014: GIF export succeeds; transparency is judged apart."""
    document = converted_document()

    result = export_document(document, ExportRequest(fmt=ExportFormat.GIF))

    with Image.open(io.BytesIO(result.image_bytes)) as image:
        assert image.format == "GIF"
        assert image.size == (WIDTH, HEIGHT)
    assert decode_gif(result.image_bytes)


def test_indexed_gif_alpha_direct_export() -> None:
    """REQ-P7-LOGIC-014, -015: each GIF frame is transparent where it was."""
    document = converted_document()

    result = export_document(document, ExportRequest(fmt=ExportFormat.GIF))

    assert_gif_pictures(result.image_bytes)


def test_indexed_gif_alpha_batch_export() -> None:
    """REQ-P7-LOGIC-015: the batch runner keeps GIF transparency."""
    document = converted_document()

    batch = run_batch(document, [ExportRequest(fmt=ExportFormat.GIF)])

    assert batch.all_succeeded, [target.error for target in batch.failures]
    result = batch.targets[0].result
    assert result is not None
    assert_gif_pictures(result.image_bytes)


def test_indexed_gif_alpha_cli_export(tmp_path: Path) -> None:
    """REQ-P7-LOGIC-015: the command line keeps GIF transparency."""
    project = tmp_path / "indexed.pixproj"
    save_project(converted_document(), project)
    output = tmp_path / "animation.gif"

    code = export_cli_main(
        ["--input", str(project), "--format", "gif", "--output", str(output)]
    )

    assert code == 0
    assert_gif_pictures(output.read_bytes())


# --------------------------------------------------------------------------- #
# Batch, command line and preset routes                                        #
# --------------------------------------------------------------------------- #


def test_indexed_batch_export_keeps_transparency() -> None:
    """REQ-P7-LOGIC-014: every still target of a batch succeeds and is right."""
    document = converted_document()
    requests = [r for fmt in STILL_FORMATS for r in still_requests(fmt)]
    requests += [
        ExportRequest(fmt=ExportFormat.SPRITE_SHEET, preset=EnginePreset.UNITY),
        ExportRequest(fmt=ExportFormat.ATLAS, preset=EnginePreset.GODOT),
    ]

    batch = run_batch(document, requests)

    assert batch.all_succeeded, [target.error for target in batch.failures]
    for target in batch.targets:
        assert target.result is not None
        assert_still_result(target.result, target.request)


@pytest.mark.parametrize(
    "fmt,preset,frame",
    [
        ("png", "none", 0),
        ("png", "none", 1),
        ("sprite-sheet", "none", 0),
        ("atlas", "none", 0),
        ("sprite-sheet", "unity", 0),
        ("atlas", "godot", 0),
    ],
)
def test_indexed_cli_export_keeps_transparency(
    tmp_path: Path, fmt: str, preset: str, frame: int
) -> None:
    """REQ-P7-LOGIC-014: a saved indexed project exports from the command line."""
    project = tmp_path / "indexed.pixproj"
    save_project(converted_document(), project)
    output = tmp_path / "out" / "export.png"

    code = export_cli_main(
        [
            "--input",
            str(project),
            "--format",
            fmt,
            "--preset",
            preset,
            "--frame",
            str(frame),
            "--output",
            str(output),
        ]
    )

    assert code == 0
    if fmt == "png":
        assert_picture(decode(output.read_bytes()), source_pixels()[frame])
    else:
        # The same request through the engine gives the rectangles of the file.
        expected = export_document(
            converted_document(), ExportRequest(fmt=ExportFormat(fmt))
        )
        assert expected.metadata is not None
        assert output.with_suffix(".json").is_file()
        assert_sheet_pictures(
            output.read_bytes(),
            [(r.x, r.y, r.w, r.h) for r in expected.metadata.frames],
        )
    if preset == "unity":
        assert Path(str(output) + ".meta").is_file()
    if preset == "godot":
        assert output.with_suffix(".tres").is_file()


@pytest.mark.parametrize("fmt", SHEET_LIKE, ids=lambda f: f.value)
@pytest.mark.parametrize(
    "preset", (EnginePreset.UNITY, EnginePreset.GODOT), ids=lambda p: p.value
)
def test_indexed_preset_export_writes_every_file(
    tmp_path: Path, fmt: ExportFormat, preset: EnginePreset
) -> None:
    """REQ-P7-LOGIC-014: image, JSON and engine artifact are written whole."""
    document = converted_document()
    request = ExportRequest(fmt=fmt, preset=preset)
    output = tmp_path / "export.png"

    result = export_document(document, request)
    write_export(result, output)
    assert result.metadata is not None
    write_engine_preset(preset, result.metadata, output)

    assert output.read_bytes() == result.image_bytes
    assert result.metadata_json is not None
    assert output.with_suffix(".json").read_bytes() == result.metadata_json.encode()
    artifact = (
        Path(str(output) + ".meta")
        if preset is EnginePreset.UNITY
        else output.with_suffix(".tres")
    )
    assert b"\r" not in artifact.read_bytes()
    assert sorted(tmp_path.iterdir()) == sorted(
        [output, output.with_suffix(".json"), artifact]
    )
    assert_sheet_pictures(
        output.read_bytes(),
        [(r.x, r.y, r.w, r.h) for r in result.metadata.frames],
    )


# --------------------------------------------------------------------------- #
# The indexed layer inside a group; the document is left as it was             #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("fmt", STILL_FORMATS, ids=lambda f: f.value)
def test_indexed_layer_in_a_group_exports_and_document_is_unchanged(
    fmt: ExportFormat,
) -> None:
    """REQ-P7-LOGIC-001, -014: a grouped layer is expanded, not rewritten."""
    document = converted_document()
    for index in range(FRAME_COUNT):
        document.make_group_command([0], frame_index=index).execute()
        assert isinstance(document.frames[index].layers[0], LayerGroup)
    before = snapshot(document)

    for request in still_requests(fmt):
        assert_still_result(export_document(document, request), request)

    assert snapshot(document) == before


# --------------------------------------------------------------------------- #
# flatten_frame takes the palette                                              #
# --------------------------------------------------------------------------- #


def test_flatten_frame_expands_an_indexed_frame_through_the_palette() -> None:
    """REQ-P7-LOGIC-014: the flat buffer is RGBA with the palette's colours."""
    document = converted_document()

    flat = flatten_frame(document.frames[0], WIDTH, HEIGHT, palette=document.palette)

    assert flat.mode is ColorMode.RGBA
    assert_picture(flat.data, source_pixels()[0])


def test_flatten_frame_of_an_indexed_frame_without_palette_raises() -> None:
    """REQ-P7-LOGIC-014: without a palette the failure is an export error."""
    document = converted_document()

    with pytest.raises(ExportError):
        flatten_frame(document.frames[0], WIDTH, HEIGHT)


# --------------------------------------------------------------------------- #
# A failed write leaves no partial file                                        #
# --------------------------------------------------------------------------- #


class _Fault:
    fired = False


class _StopsHalfWay:
    """A file handle whose write stores half of the data and then fails."""

    def __init__(self, handle: Any, fault: _Fault) -> None:
        self._handle = handle
        self._fault = fault

    def write(self, data: Any) -> int:
        self._handle.write(data[: len(data) // 2])
        self._handle.flush()
        self._fault.fired = True
        raise OSError(errno.ENOSPC, "no space left on device")

    def __getattr__(self, name: str) -> Any:
        return getattr(self._handle, name)

    def __enter__(self) -> "_StopsHalfWay":
        return self

    def __exit__(self, *exc_info: object) -> Optional[bool]:
        self._handle.close()
        return None


@contextlib.contextmanager
def disk_full_at_write(monkeypatch: pytest.MonkeyPatch, which: int) -> Iterator[_Fault]:
    """Make the ``which``-th file opened for writing fill the disk half way.

    ``open`` is replaced under both of its names, so the fault reaches a direct
    write through :mod:`pathlib` and a write through a temporary file alike.
    """
    real_open = io.open
    fault = _Fault()
    opened = 0

    def faulty_open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        nonlocal opened
        handle = real_open(file, mode, *args, **kwargs)
        if not set(mode) & set("wxa"):
            return handle
        opened += 1
        return _StopsHalfWay(handle, fault) if opened == which else handle

    with monkeypatch.context() as patch:
        patch.setattr(io, "open", faulty_open)
        patch.setattr(builtins, "open", faulty_open)
        yield fault


OLD = b"the file of an earlier export"


@pytest.mark.parametrize("older", (False, True), ids=("new-target", "older-file"))
def test_failed_image_write_leaves_no_partial_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, older: bool
) -> None:
    """REQ-P7-LOGIC-014, REQ-P7-UI-008: the image of an indexed GIF export."""
    result = export_document(converted_document(), ExportRequest(fmt=ExportFormat.GIF))
    output = tmp_path / "animation.gif"
    if older:
        output.write_bytes(OLD)

    with disk_full_at_write(monkeypatch, 1) as fault:
        with pytest.raises(OSError, match="no space left"):
            write_export(result, output)

    assert fault.fired
    assert sorted(tmp_path.iterdir()) == ([output] if older else [])
    if older:
        assert output.read_bytes() == OLD


@pytest.mark.parametrize("older", (False, True), ids=("new-target", "older-file"))
def test_failed_metadata_write_leaves_no_partial_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, older: bool
) -> None:
    """REQ-P7-UI-008: the image may stay whole; the JSON is never half written."""
    result = export_document(
        converted_document(), ExportRequest(fmt=ExportFormat.SPRITE_SHEET)
    )
    output = tmp_path / "sheet.png"
    metadata = output.with_suffix(".json")
    if older:
        output.write_bytes(OLD)
        metadata.write_bytes(OLD)

    with disk_full_at_write(monkeypatch, 2) as fault:
        with pytest.raises(OSError, match="no space left"):
            write_export(result, output)

    assert fault.fired
    assert output.read_bytes() == result.image_bytes
    assert sorted(tmp_path.iterdir()) == sorted(
        [output, metadata] if older else [output]
    )
    if older:
        assert metadata.read_bytes() == OLD


@pytest.mark.parametrize("older", (False, True), ids=("new-target", "older-file"))
@pytest.mark.parametrize(
    "preset", (EnginePreset.UNITY, EnginePreset.GODOT), ids=("meta", "tres")
)
def test_failed_preset_write_leaves_no_partial_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    preset: EnginePreset,
    older: bool,
) -> None:
    """REQ-P7-UI-008: the Unity ``.meta`` and Godot ``.tres`` artifacts."""
    result = export_document(
        converted_document(), ExportRequest(fmt=ExportFormat.SPRITE_SHEET)
    )
    assert result.metadata is not None
    image = tmp_path / "sheet.png"
    artifact = (
        Path(str(image) + ".meta")
        if preset is EnginePreset.UNITY
        else image.with_suffix(".tres")
    )
    if older:
        artifact.write_bytes(OLD)

    with disk_full_at_write(monkeypatch, 1) as fault:
        with pytest.raises(OSError, match="no space left"):
            write_engine_preset(preset, result.metadata, image)

    assert fault.fired
    assert sorted(tmp_path.iterdir()) == ([artifact] if older else [])
    if older:
        assert artifact.read_bytes() == OLD


# --------------------------------------------------------------------------- #
# Other layers an indexed tree can hold                                        #
# --------------------------------------------------------------------------- #


def _filled_indexed_layer(index: int) -> Layer:
    buffer = PixelBuffer(WIDTH, HEIGHT, ColorMode.INDEXED)
    buffer.data[:, :] = index
    return Layer(buffer, "hidden")


@pytest.mark.parametrize("hidden", ("layer", "group", "unlisted-index"))
def test_hidden_layer_of_an_indexed_tree_is_not_exported(hidden: str) -> None:
    """REQ-P7-LOGIC-001, -014: a hidden layer is neither drawn nor looked up."""
    document = converted_document()
    # Entry 1 is opaque green; 200 is beyond the palette.
    top: LayerNode = _filled_indexed_layer(200 if hidden == "unlisted-index" else 1)
    if hidden == "group":
        top = LayerGroup("hidden", [top], visible=False)
    else:
        top.visible = False
    document.frames[0].layers.append(top)
    before = snapshot(document)

    for request in still_requests(ExportFormat.PNG):
        assert_still_result(export_document(document, request), request)
    sheet = ExportRequest(fmt=ExportFormat.SPRITE_SHEET)
    assert_still_result(export_document(document, sheet), sheet)

    assert snapshot(document) == before


def test_rgba_layer_in_an_indexed_tree_is_composited_with_its_own_colours() -> None:
    """REQ-P7-LOGIC-014: only indexed buffers are looked up in the palette."""
    document = converted_document()
    own = (10, 20, 30, 255)  # not a palette colour
    overlay = PixelBuffer(WIDTH, HEIGHT, ColorMode.RGBA)
    overlay.data[0, 0] = own  # over a transparent pixel
    overlay.data[1, 1] = own  # over an opaque one
    document.frames[0].layers.append(Layer(overlay, "rgba"))
    expected = source_pixels()[0]
    expected[0, 0] = own
    expected[1, 1] = own
    before = snapshot(document)

    result = export_document(document, ExportRequest(fmt=ExportFormat.PNG))

    assert_picture(decode(result.image_bytes), expected)
    assert snapshot(document) == before


# --------------------------------------------------------------------------- #
# A palette that cannot resolve the frame                                      #
# --------------------------------------------------------------------------- #


def _unusable_palette_document(fault: str) -> Document:
    """The converted document after its palette lost entries it needs."""
    document = converted_document()
    keep = 0 if fault == "empty" else 3  # entry 3 is used by both frames
    while len(document.palette.colors()) > keep:
        document.palette.remove_at(len(document.palette.colors()) - 1)
    return document


PALETTE_FAULTS = ("empty", "lacks-a-used-index")


@pytest.mark.parametrize("fmt", tuple(ExportFormat), ids=lambda f: f.value)
@pytest.mark.parametrize("fault", PALETTE_FAULTS)
def test_unusable_palette_is_an_export_error_and_changes_nothing(
    fault: str, fmt: ExportFormat
) -> None:
    """REQ-P7-LOGIC-014: the palette cannot resolve the frame, in any format."""
    document = _unusable_palette_document(fault)
    before = snapshot(document)

    with pytest.raises(ExportError, match="palette"):
        export_document(document, ExportRequest(fmt=fmt))

    assert snapshot(document) == before


@pytest.mark.parametrize("fault", PALETTE_FAULTS)
def test_unusable_palette_fails_from_the_command_line_and_writes_nothing(
    tmp_path: Path, fault: str
) -> None:
    """REQ-P7-LOGIC-014, REQ-P7-UI-008: exit code 1; an older file survives."""
    project = tmp_path / "indexed.pixproj"
    save_project(_unusable_palette_document(fault), project)
    output = tmp_path / "sheet.png"
    output.write_bytes(OLD)

    code = export_cli_main(
        ["--input", str(project), "--format", "sprite-sheet", "--output", str(output)]
    )

    assert code == 1
    assert output.read_bytes() == OLD
    assert sorted(tmp_path.iterdir()) == sorted([project, output])


# --------------------------------------------------------------------------- #
# A GIF keeps every colour that fits                                           #
# --------------------------------------------------------------------------- #

Colour = Tuple[int, int, int, int]


def _indexed_from(pictures: List[np.ndarray], colours: List[Colour]) -> Document:
    """Convert an RGBA document holding ``pictures``, one per frame, to indexed.

    The conversion is checked to be lossless, so ``pictures`` is what every
    export of the returned document must show.
    """
    height, width = pictures[0].shape[:2]
    document = Document(width, height, palette=Palette(colours))
    for _ in pictures[1:]:
        document.add_frame(duration_ms=200)
    for frame, pixels in zip(document.frames, pictures):
        cast(Layer, frame.layers[0]).buffer.data[:, :] = pixels
    document.make_convert_to_indexed_command(document.palette).execute()
    for frame, pixels in zip(document.frames, pictures):
        flat = flatten_frame(frame, width, height, palette=document.palette)
        assert_picture(flat.data, pixels)
    return document


def _export_gif(document: Document) -> bytes:
    return export_document(document, ExportRequest(fmt=ExportFormat.GIF)).image_bytes


def _assert_gif_shows(data: bytes, pictures: List[np.ndarray]) -> None:
    """Each frame: the entry's colour where visible, transparent elsewhere."""
    decoded = decode_gif(data)
    assert len(decoded) == len(pictures)  # neighbouring frames differ
    for got, wanted in zip(decoded, pictures):
        assert_picture(got, wanted)


def _blocks_drawing() -> Tuple[np.ndarray, List[Colour]]:
    """A 256 by 256 drawing of 24 well-separated colours in 4 by 4 blocks."""
    rng = np.random.default_rng(256240)
    levels = (0, 85, 170, 255)
    cube = [(r, g, b, 255) for r in levels for g in levels for b in (0, 128, 255)]
    colours = [cube[i] for i in rng.choice(len(cube), 24, replace=False)]
    cells = rng.integers(0, len(colours), (64, 64))
    indices = np.kron(cells, np.ones((4, 4), dtype=np.int64))
    picture = np.array(colours, dtype=np.uint8)[indices]
    assert len(np.unique(picture.reshape(-1, 4), axis=0)) == len(colours)
    return picture, colours


def test_indexed_gif_keeps_well_separated_colours_of_a_large_drawing() -> None:
    """REQ-P7-LOGIC-014: 24 colours on 256 by 256 pixels all come back."""
    picture, colours = _blocks_drawing()
    document = _indexed_from([picture], colours)

    _assert_gif_shows(_export_gif(document), [picture])


def test_indexed_gif_with_transparency_keeps_the_colours_and_repeats_its_bytes() -> (
    None
):
    """REQ-P7-LOGIC-014, -004: two frames with an alpha-0 entry; same bytes."""
    first, colours = _blocks_drawing()
    second = first[:, ::-1].copy()
    first[32:96, 64:128] = CLEAR
    second[160:224, 8:72] = CLEAR
    document = _indexed_from([first, second], colours)
    assert CLEAR in document.palette.colors()

    data = _export_gif(document)

    assert _export_gif(document) == data
    _assert_gif_shows(data, [first, second])


@pytest.mark.parametrize("transparent", (False, True), ids=("opaque", "alpha-0"))
def test_indexed_gif_keeps_colours_one_step_apart(transparent: bool) -> None:
    """REQ-P7-LOGIC-014: neighbours in one channel are not taken for each other."""
    colours = [(60 + k, 90, 200, 255) for k in range(8)]
    colours += [(67, 90 + k, 200, 255) for k in range(1, 8)]
    colours += [(67, 97, 200 + k, 255) for k in range(1, 8)]
    assert len(set(colours)) == len(colours)
    indices = (np.arange(16 * 16) % len(colours)).reshape(16, 16)
    first = np.array(colours, dtype=np.uint8)[indices]
    second = first[::-1].copy()
    if transparent:
        first[2:6, 2:6] = CLEAR
        second[9:13, 9:13] = CLEAR
    document = _indexed_from([first, second], colours)

    _assert_gif_shows(_export_gif(document), [first, second])


@pytest.mark.parametrize(
    "count,transparent",
    [(256, False), (255, True)],
    ids=("256-opaque", "255-and-alpha-0"),
)
def test_indexed_gif_keeps_every_colour_at_the_limit(
    count: int, transparent: bool
) -> None:
    """REQ-P7-LOGIC-014: the most visible colours one GIF can hold, all exact."""
    # No black among them: a transparent pixel flattens to RGB (0, 0, 0), which
    # must not count as one more colour.
    colours = [
        (k % 8 * 32 + 8, k // 8 % 8 * 32, k // 64 * 64, 255) for k in range(count)
    ]
    # Uneven counts per colour, every colour used at least once.
    indices = np.random.default_rng(255256).integers(0, count, 64 * 64)
    indices[:count] = np.arange(count)
    picture = np.array(colours, dtype=np.uint8)[indices.reshape(64, 64)]
    if transparent:
        picture[48:, :] = CLEAR
    visible = picture[picture[:, :, 3] > 0]
    assert len(np.unique(visible, axis=0)) == count
    document = _indexed_from([picture], colours)

    _assert_gif_shows(_export_gif(document), [picture])
