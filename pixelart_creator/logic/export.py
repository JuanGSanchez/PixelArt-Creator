# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Deterministic, headless export engine — PNG / GIF / sprite-sheet / atlas + JSON.

This is the pure, Qt-free (S11, Article I) export pipeline the GUI and the CLI
**both** call, so their output is byte-identical (REQ-P7-LOGIC-009/-013). Every
stage is a deterministic function of its inputs — no wall-clock, no randomness, no
locale-dependent formatting, frames iterated in explicit index order
(REQ-P7-LOGIC-002, ADR-0019) — which is what makes the raster/JSON output
byte-reproducible for a fixed input.

Composition, not re-implementation (Article I): frames are flattened via
:func:`~pixelart_creator.logic.blend.composite_stack` (CO-4, non-destructive over
the source :class:`~pixelart_creator.logic.pixel_buffer.PixelBuffer`, PB-1); the
GIF shared palette is built by :func:`~pixelart_creator.logic.quantize.median_cut`
(shipped, deterministic); the atlas is packed by
:func:`~pixelart_creator.logic.atlas.pack_atlas` over CP-1. The metadata builder
lives here (never in ``atlas``) so ``atlas`` needs no ``export`` import — the
import graph stays one-way and acyclic (``export -> atlas -> compactor``,
``export -> blend``/``document``/``quantize``/``animation``, PL7-D3).

Encoder options are pinned for byte-reproducibility per ADR-0019 (PNG:
``optimize=False`` + a pinned ``PNG_EXPORT_COMPRESS_LEVEL``,
no volatile chunks; GIF: fixed shared palette + ``dither=NONE`` + ``optimize=False``
+ per-frame ``duration`` from ``Frame.duration_ms``; a GIF with alpha-0 pixels
also pins one transparent palette entry and is joined from frames encoded one at a
time, ADR-0078. Where the visible colours fit, a GIF with such pixels, or of an
indexed document, uses them as its palette). The JSON is the Aseprite
*Array* layout (ADR-0017), rotation-free, trim-off. Pillow enum values, format
strings, and the app version are module-local wire-format identifiers (ADR-0001).
All numeric bounds/defaults come from ``logic/constants.py`` (S12).
"""

from __future__ import annotations

import enum
import json
import struct
from dataclasses import dataclass, field, replace
from io import BytesIO
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import numpy.typing as npt
from PIL import Image

from pixelart_creator import __version__
from pixelart_creator.logic._rgba_unique import (
    unique_rgba_counts,
    unique_rgba_inverse,
)
from pixelart_creator.logic.animation import PlaybackMode
from pixelart_creator.logic.atlas import AtlasError, pack_atlas
from pixelart_creator.logic.blend import composite_stack
from pixelart_creator.logic.constants import (
    DEFAULT_ATLAS_PADDING,
    DEFAULT_SPRITE_SHEET_COLUMNS,
    GIF_DEFAULT_LOOP_COUNT,
    GIF_FRAME_DISPOSAL,
    MAX_ATLAS_DIMENSION,
    MAX_BATCH_TARGETS,
    MAX_CANVAS_HEIGHT,
    MAX_CANVAS_WIDTH,
    MAX_EXPORT_FRAMES,
    MAX_PALETTE_SIZE,
    PNG_EXPORT_COMPRESS_LEVEL,
)
from pixelart_creator.logic.document import (
    Document,
    Frame,
    Layer,
    LayerGroup,
    LayerNode,
    iter_layers,
)
from pixelart_creator.logic.palette import Palette, PaletteError
from pixelart_creator.logic.palette_ops import to_rgba
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer, PixelBufferError
from pixelart_creator.logic.quantize import median_cut

__all__ = [
    "ExportError",
    "ExportFormat",
    "EnginePreset",
    "SpriteRect",
    "TagInfo",
    "SheetMetadata",
    "ExportRequest",
    "ExportResult",
    "BatchTargetResult",
    "BatchResult",
    "flatten_frame",
    "encode_png",
    "encode_gif",
    "build_sprite_sheet",
    "build_metadata_json",
    "export_document",
    "run_batch",
]

# --- Wire-format identifiers (module-local, ADR-0001 — like the Tiled version) ---
_JSON_APP = "pixelart-creator"
_JSON_FORMAT = "RGBA8888"
_JSON_SCALE = "1"
_ROTATED = False
_TRIMMED = False

# --- GIF block layout, as far as joining one-frame files needs it (GIF89a) ----
_GIF_SIGNATURE = b"GIF89a"
_GIF_LOOP_ID = b"!\xff\x0bNETSCAPE2.0"
_GIF_CONTROL_ID = b"!\xf9\x04"
_GIF_IMAGE_ID = b","
_GIF_TRAILER = b";"
_GIF_DATA_END = b"\x00"
#: Signature, canvas width and height, packed field, background, aspect ratio.
_GIF_SCREEN = struct.Struct("<6sHH3B")
#: Loop extension: identifier, sub-block size and id, loop count, terminator.
_GIF_LOOP_BLOCK = struct.Struct("<14s2BHB")
#: Graphic control extension: identifier, packed field, delay, index, terminator.
_GIF_CONTROL_BLOCK = struct.Struct("<3sBHBB")
#: Image descriptor (separator, position, size, packed field) + LZW code size.
_GIF_IMAGE_BLOCK = struct.Struct("<s4HBB")

#: Canonical output filenames per format (deterministic; referenced by the JSON
#: ``meta.image`` field and by the engine-preset writers so GUI==CLI bytes agree).
_IMAGE_NAME_PNG = "sprite.png"
_IMAGE_NAME_GIF = "animation.gif"
_IMAGE_NAME_SHEET = "spritesheet.png"
_IMAGE_NAME_ATLAS = "atlas.png"

#: PlaybackMode -> Aseprite frameTags ``direction`` token (ADR-0017).
_DIRECTION_BY_MODE: Dict[PlaybackMode, str] = {
    PlaybackMode.LOOP: "forward",
    PlaybackMode.ONCE: "forward",
    PlaybackMode.REVERSE: "reverse",
    PlaybackMode.PING_PONG: "pingpong",
}


class ExportError(ValueError):
    """Raised on an invalid export request, bound breach, or encode failure."""


class ExportFormat(enum.Enum):
    """The supported export formats (module-local enumerated vocabulary, BF-2)."""

    PNG = "png"
    GIF = "gif"
    SPRITE_SHEET = "sprite-sheet"
    ATLAS = "atlas"


class EnginePreset(enum.Enum):
    """The supported engine presets (module-local vocabulary, BF-2).

    REQ-P7-LOGIC-011.
    """

    NONE = "none"
    UNITY = "unity"
    GODOT = "godot"


@dataclass(frozen=True)
class SpriteRect:
    """One frame/sprite's rect on the sheet/atlas plus its source geometry.

    Coordinates are integers (byte-reproducible JSON, ADR-0017). With trim OFF
    (this phase) ``offset_x``/``offset_y`` are ``0`` and ``source_w``/``source_h``
    equal ``w``/``h`` — so the coordinate/pixel round-trip is exact.
    """

    name: str
    x: int
    y: int
    w: int
    h: int
    source_w: int
    source_h: int
    offset_x: int
    offset_y: int
    duration_ms: int


@dataclass(frozen=True)
class TagInfo:
    """A named animation range mapped into the exported frame sequence.

    ``from_index``/``to_index`` are indices into :attr:`SheetMetadata.frames`;
    ``direction`` is the Aseprite token derived from the tag's ``PlaybackMode``.
    """

    name: str
    from_index: int
    to_index: int
    direction: str


@dataclass(frozen=True)
class SheetMetadata:
    """Structured sprite-sheet / atlas metadata (fed to the engine-preset writers).

    REQ-P7-LOGIC-011.
    """

    image_name: str
    width: int
    height: int
    frames: Tuple[SpriteRect, ...]
    tags: Tuple[TagInfo, ...]


@dataclass(frozen=True)
class ExportRequest:
    """An immutable export request: a format + parameters + a frame source."""

    fmt: ExportFormat
    preset: EnginePreset = EnginePreset.NONE
    columns: int = DEFAULT_SPRITE_SHEET_COLUMNS
    padding: int = DEFAULT_ATLAS_PADDING
    max_dimension: int = MAX_ATLAS_DIMENSION
    loop: int = GIF_DEFAULT_LOOP_COUNT
    tag: Optional[str] = None
    emit_json: bool = True
    frame_index: int = 0


@dataclass(frozen=True)
class ExportResult:
    """The exact exported bytes plus (for sheet/atlas) the metadata."""

    image_bytes: bytes
    image_name: str
    metadata_json: Optional[str]
    metadata: Optional[SheetMetadata]


# --------------------------------------------------------------------------- #
# Flatten (CO-4 reuse, non-destructive)                                        #
# --------------------------------------------------------------------------- #


def _expanded_nodes(nodes: Sequence[LayerNode], palette: Palette) -> List[LayerNode]:
    """Return RGBA stand-ins for the visible ``nodes`` of an indexed layer tree.

    Each INDEXED buffer is looked up in ``palette``. A smart layer stands in as
    its source's current pixels under its own compositing attributes. The given
    layers, groups and stored group pictures are left as they are; masks are
    shared, since compositing only reads them.
    """
    out: List[LayerNode] = []
    for node in nodes:
        if not node.visible:
            continue
        if isinstance(node, LayerGroup):
            out.append(
                LayerGroup(
                    node.name,
                    _expanded_nodes(node.children, palette),
                    opacity=node.opacity,
                    blend_mode=node.blend_mode,
                    mask=node.mask,
                )
            )
            continue
        buffer = node.effective_buffer()
        if buffer.mode is ColorMode.INDEXED:
            buffer = to_rgba(buffer, palette)
        out.append(
            Layer(
                buffer,
                node.name,
                opacity=node.opacity,
                blend_mode=node.blend_mode,
                mask=node.mask,
            )
        )
    return out


def flatten_frame(
    frame: Frame, width: int, height: int, *, palette: Optional[Palette] = None
) -> PixelBuffer:
    """Flatten one frame's visible layer stack to a single RGBA buffer (CO-4).

    Delegates to :func:`~pixelart_creator.logic.blend.composite_stack` — the
    export engine never re-implements compositing (Article I) and never mutates
    the frame's source buffers (non-destructive, REQ-P7-LOGIC-001). A frame with
    INDEXED layers is composited from RGBA copies made through ``palette``, so an
    entry of alpha 0 comes out transparent.

    Raises:
        ExportError: If the frame has an INDEXED layer and ``palette`` is absent,
            empty, or lacks an index that a visible layer uses.
        BlendError: If a layer buffer geometry is wrong (propagated from CO-4).
    """
    if not any(
        layer.effective_buffer().mode is ColorMode.INDEXED
        for layer in iter_layers(frame.layers)
    ):
        return composite_stack(frame.layers, width, height)
    if palette is None:
        raise ExportError("an indexed frame needs a palette to be exported")
    try:
        nodes = _expanded_nodes(frame.layers, palette)
    except PaletteError as exc:
        raise ExportError(f"cannot export an indexed frame: {exc}") from exc
    return composite_stack(nodes, width, height)


# --------------------------------------------------------------------------- #
# Raster encoders (byte-reproducible, ADR-0019)                                #
# --------------------------------------------------------------------------- #


def _require_rgba(image: PixelBuffer, what: str) -> None:
    if image.mode is not ColorMode.RGBA:
        raise ExportError(f"{what} requires an RGBA buffer, got {image.mode.value}")


def encode_png(image: PixelBuffer) -> bytes:
    """Encode a flat RGBA image to byte-reproducible PNG bytes (ADR-0019).

    Pins ``optimize=False`` + :data:`PNG_EXPORT_COMPRESS_LEVEL` and passes no
    ``pnginfo``/``exif``/``icc_profile``/``dpi`` — so there is no ``tIME`` or other
    volatile chunk and the same image encodes to identical bytes every run
    (REQ-P7-LOGIC-003).

    Raises:
        ExportError: If ``image`` is not RGBA.
    """
    _require_rgba(image, "PNG export")
    pil = Image.fromarray(np.ascontiguousarray(image.data), "RGBA")
    buffer = BytesIO()
    pil.save(
        buffer,
        format="PNG",
        optimize=False,
        compress_level=PNG_EXPORT_COMPRESS_LEVEL,
    )
    return buffer.getvalue()


def _shared_gif_palette(
    pixels: npt.NDArray[np.uint8], colors: int
) -> List[Tuple[int, int, int]]:
    """Build one fixed, deterministic RGB palette shared by every GIF frame.

    Reuses the shipped :func:`~pixelart_creator.logic.quantize.median_cut` (Article
    I) over ``pixels``, an ``(N, 4)`` array of the whole animation's pixels, so the
    palette — and therefore every frame's P-mode conversion — is deterministic
    (ADR-0019). Frequency is preserved by feeding all of them (not just unique
    colours). At most ``colors`` entries are returned.

    Raises:
        ExportError: If the animation has too many pixels to build a palette
            buffer within the canvas bounds.
    """
    total = int(pixels.shape[0])
    cols = min(total, MAX_CANVAS_WIDTH)
    rows = (total + cols - 1) // cols
    if rows > MAX_CANVAS_HEIGHT:
        raise ExportError("animation too large to build a deterministic GIF palette")
    pad = rows * cols - total
    if pad:
        pixels = np.concatenate([pixels, np.repeat(pixels[-1:], pad, axis=0)], axis=0)
    source = PixelBuffer(cols, rows, ColorMode.RGBA)
    source.data[:, :] = pixels.reshape(rows, cols, 4)
    palette = median_cut(source, colors)
    return [(c[0], c[1], c[2]) for c in palette.colors()]


def _gif_palette_bytes(rgb: Sequence[Tuple[int, int, int]]) -> bytes:
    """Return a 768-byte (256x3) GIF palette, zero-padded, from RGB triplets."""
    flat: List[int] = []
    for r, g, b in rgb:
        flat.extend((r, g, b))
    flat = flat[: MAX_PALETTE_SIZE * 3]
    flat.extend([0] * (MAX_PALETTE_SIZE * 3 - len(flat)))
    return bytes(flat)


def _fitting_gif_colors(
    frames: Sequence[PixelBuffer], limit: int
) -> Optional[npt.NDArray[np.uint8]]:
    """Return the distinct colours of all visible pixels, if at most ``limit``.

    The result is a ``(K, 4)`` array ascending by (R, G, B), its alpha column
    zeroed so that pixels differing only in alpha count as one colour. ``None``
    means that there are more than ``limit`` of them.
    """
    colors: npt.NDArray[np.uint8] = np.empty((0, 4), dtype=np.uint8)
    for frame in frames:
        rows = frame.data[frame.data[:, :, -1] > 0]
        rows[:, -1] = 0
        colors, _counts = unique_rgba_counts(np.concatenate([colors, rows]))
        if len(colors) > limit:
            return None
    return colors


def _gif_exact_frame(frame: PixelBuffer, colors: npt.NDArray[np.uint8]) -> Image.Image:
    """Give each visible pixel the index of its own colour in ``colors``.

    ``colors`` comes from :func:`_fitting_gif_colors` over frames that include
    this one. An alpha-0 pixel gets the index after the last colour.
    """
    rows = np.array(frame.data).reshape(-1, 4)
    clear = rows[:, -1] == 0
    rows[:, -1] = 0
    indices = np.full(len(rows), len(colors) if clear.any() else 0, dtype=np.uint8)
    if not clear.all():
        # The colours already hold every visible row, so the reduction of both
        # together keeps their order and its inverse is the palette index.
        _rows, inverse = unique_rgba_inverse(np.concatenate([colors, rows[~clear]]))
        indices[~clear] = inverse[len(colors) :]
    return Image.fromarray(indices.reshape(frame.height, frame.width))


def _gif_index_frame(
    frame: PixelBuffer, lookup: Image.Image, transparent: int
) -> Image.Image:
    """Map ``frame`` to palette indices, alpha-0 pixels to ``transparent``.

    ``lookup`` carries the visible colours only, so no visible pixel can receive
    the transparent entry or an unused one.
    """
    rgb = Image.fromarray(np.ascontiguousarray(frame.data[:, :, :3]), "RGB")
    indices = np.array(rgb.quantize(palette=lookup, dither=Image.Dither.NONE))
    indices[frame.data[:, :, -1] == 0] = transparent
    return Image.fromarray(indices)


def _gif_header_length(part: bytes, table: bytes) -> int:
    """Return the header length of a one-frame GIF after checking its layout.

    The layout is: screen descriptor, the global colour ``table``, the loop block,
    one graphic control block, one image with its data, and the trailer.

    Raises:
        ExportError: If ``part`` is laid out in any other way.
    """
    table_end = _GIF_SCREEN.size + len(table)
    header = table_end + _GIF_LOOP_BLOCK.size
    image = header + _GIF_CONTROL_BLOCK.size
    end = image + _GIF_IMAGE_BLOCK.size
    expected = (
        part.startswith(_GIF_SIGNATURE)
        and part[_GIF_SCREEN.size : table_end] == table
        and part.startswith(_GIF_LOOP_ID, table_end)
        and part.startswith(_GIF_CONTROL_ID, header)
        and part.startswith(_GIF_IMAGE_ID, image)
    )
    if expected:
        # Step over the length-prefixed data sub-blocks of the one image.
        while end < len(part) and part[end]:
            end += part[end] + 1
        expected = part[end:] == _GIF_DATA_END + _GIF_TRAILER
    if not expected:
        raise ExportError("cannot join the GIF frames: unexpected encoder output")
    return header


def _join_gif_parts(parts: Sequence[bytes], table: bytes) -> bytes:
    """Join one-frame GIF files under the header of the first one.

    Raises:
        ExportError: If a part has an unexpected layout, or its header differs
            from the first part's.
    """
    length = _gif_header_length(parts[0], table)
    header = parts[0][:length]
    blocks = [header]
    for part in parts:
        if _gif_header_length(part, table) != length or part[:length] != header:
            raise ExportError("cannot join the GIF frames: their headers differ")
        blocks.append(part[length : -len(_GIF_TRAILER)])
    blocks.append(_GIF_TRAILER)
    return b"".join(blocks)


def _encode_transparent_gif(
    frames: Sequence[PixelBuffer], delays: Sequence[int], loop: int
) -> bytes:
    """Encode frames that have alpha-0 pixels, keeping those pixels transparent.

    The palette holds the visible colours, exactly if they fit beside the
    transparent entry, which comes after them. Each frame is saved alone and the
    parts are joined (ADR-0078): Pillow's animation writer can put a second
    header inside the file when a frame is fully transparent.

    Raises:
        ExportError: If the palette cannot be built or the parts cannot be joined.
    """
    colors = _fitting_gif_colors(frames, MAX_PALETTE_SIZE - 1)
    if colors is None:
        visible = np.concatenate([f.data[f.data[:, :, -1] > 0] for f in frames], axis=0)
        rgb = _shared_gif_palette(visible, MAX_PALETTE_SIZE - 1)
        lookup = Image.new("P", (1, 1))
        lookup.putpalette([channel for color in rgb for channel in color])
        images = (_gif_index_frame(f, lookup, len(rgb)) for f in frames)
    else:
        rgb = [(int(c[0]), int(c[1]), int(c[2])) for c in colors]
        images = (_gif_exact_frame(f, colors) for f in frames)
    transparent = len(rgb)
    table = _gif_palette_bytes(rgb)

    parts: List[bytes] = []
    for image, delay in zip(images, delays):
        image.putpalette(table)
        buffer = BytesIO()
        image.save(
            buffer,
            format="GIF",
            duration=delay,
            loop=loop,
            transparency=transparent,
            disposal=GIF_FRAME_DISPOSAL,
            optimize=False,
            interlace=0,
        )
        parts.append(buffer.getvalue())
    return _join_gif_parts(parts, table)


def encode_gif(
    frames: Sequence[PixelBuffer],
    durations: Sequence[int],
    *,
    loop: int = GIF_DEFAULT_LOOP_COUNT,
    exact_colors: bool = False,
) -> bytes:
    """Encode a byte-reproducible animated GIF from frames + per-frame durations.

    Builds one fixed shared palette (``median_cut``), converts every frame with
    ``dither=NONE`` against that palette, and saves with ``optimize=False`` and an
    explicit per-frame ``duration`` list (from ``Frame.duration_ms``, FR-1) — so
    the bytes are deterministic and the delays are duration-faithful
    (REQ-P7-LOGIC-004, ADR-0019). A single-frame source yields a single-image GIF.

    A pixel of alpha 0 is written with a transparent palette entry, and no earlier
    frame shows through it; a pixel of any other alpha is written opaque. If some
    frame has such a pixel, the shared palette holds one visible colour fewer and
    each frame is encoded alone, then joined under one header (ADR-0078). With no
    such pixel in any frame, alpha is ignored and Pillow writes the animation.

    Colours are exact when the distinct RGB values of the visible pixels of all
    frames fit in the palette, and either some frame has an alpha-0 pixel (at
    most ``MAX_PALETTE_SIZE - 1`` colours) or ``exact_colors`` is true (at most
    :data:`MAX_PALETTE_SIZE`). Those values then are the palette, in ascending
    order, and every visible pixel keeps its own. In every other case
    ``median_cut`` builds the palette and each pixel gets a near colour.

    Raises:
        ExportError: On an empty/ragged frame set, a non-RGBA frame, an invalid
            ``loop``, a non-positive duration, an animation too large for the
            palette, or encoder output that cannot be joined.
    """
    if not frames:
        raise ExportError("GIF export needs at least one frame")
    if len(frames) != len(durations):
        raise ExportError("frames and durations must have equal length")
    if len(frames) > MAX_EXPORT_FRAMES:
        raise ExportError(
            f"frame count exceeds MAX_EXPORT_FRAMES ({MAX_EXPORT_FRAMES})"
        )
    if not isinstance(loop, int) or isinstance(loop, bool) or loop < 0:
        raise ExportError(f"loop must be a non-negative int, got {loop!r}")
    delays: List[int] = []
    for d in durations:
        if not isinstance(d, int) or isinstance(d, bool) or d <= 0:
            raise ExportError(f"frame duration must be a positive int, got {d!r}")
        delays.append(int(d))
    for f in frames:
        _require_rgba(f, "GIF export")

    if any(np.any(f.data[:, :, -1] == 0) for f in frames):
        return _encode_transparent_gif(frames, delays, int(loop))

    p_frames: List[Image.Image] = []
    colors = _fitting_gif_colors(frames, MAX_PALETTE_SIZE) if exact_colors else None
    if colors is None:
        pixels = np.concatenate(
            [np.ascontiguousarray(f.data).reshape(-1, 4) for f in frames], axis=0
        )
        palette_bytes = _gif_palette_bytes(
            _shared_gif_palette(pixels, MAX_PALETTE_SIZE)
        )
        palette_image = Image.new("P", (1, 1))
        palette_image.putpalette(palette_bytes)
        for f in frames:
            rgb = np.ascontiguousarray(f.data[:, :, :3])
            pil = Image.fromarray(rgb, "RGB")
            p_frames.append(
                pil.quantize(palette=palette_image, dither=Image.Dither.NONE)
            )
    else:
        table = _gif_palette_bytes([(int(c[0]), int(c[1]), int(c[2])) for c in colors])
        for f in frames:
            image = _gif_exact_frame(f, colors)
            image.putpalette(table)
            p_frames.append(image)

    buffer = BytesIO()
    p_frames[0].save(
        buffer,
        format="GIF",
        save_all=True,
        append_images=p_frames[1:],
        duration=delays,
        loop=int(loop),
        disposal=GIF_FRAME_DISPOSAL,
        optimize=False,
    )
    return buffer.getvalue()


# --------------------------------------------------------------------------- #
# Sprite-sheet layout (deterministic row-major grid)                           #
# --------------------------------------------------------------------------- #


def build_sprite_sheet(
    frames: Sequence[PixelBuffer],
    *,
    columns: int = DEFAULT_SPRITE_SHEET_COLUMNS,
    padding: int = DEFAULT_ATLAS_PADDING,
) -> Tuple[PixelBuffer, SheetMetadata]:
    r"""Lay frames out row-major into one flat sheet image + :class:`SheetMetadata`.

    Placement is deterministic: frame ``k`` sits at column ``k % columns`` / row
    ``k // columns`` with ``padding`` px between cells (no outer margin). Every
    frame is the canvas size, so the sheet is a uniform grid (REQ-P7-LOGIC-005).
    The returned metadata carries per-frame :class:`SpriteRect`\\ s with
    ``duration_ms == 0`` (placeholder) and an empty ``image_name``/``tags`` —
    :func:`export_document` fills the durations, canonical image name, and tags.

    Raises:
        ExportError: On an empty frame set, out-of-range ``columns``/``padding``,
            or exceeding :data:`MAX_EXPORT_FRAMES`.
    """
    if not frames:
        raise ExportError("sprite sheet needs at least one frame")
    if len(frames) > MAX_EXPORT_FRAMES:
        raise ExportError(
            f"frame count exceeds MAX_EXPORT_FRAMES ({MAX_EXPORT_FRAMES})"
        )
    if not isinstance(columns, int) or isinstance(columns, bool) or columns < 1:
        raise ExportError(f"columns must be a positive int, got {columns!r}")
    if not isinstance(padding, int) or isinstance(padding, bool) or padding < 0:
        raise ExportError(f"padding must be a non-negative int, got {padding!r}")
    for f in frames:
        _require_rgba(f, "sprite sheet")

    cell_w = frames[0].width
    cell_h = frames[0].height
    count = len(frames)
    cols_used = min(count, columns)
    rows = (count + columns - 1) // columns
    stride_x = cell_w + padding
    stride_y = cell_h + padding
    sheet_w = cols_used * stride_x - padding
    sheet_h = rows * stride_y - padding

    sheet = PixelBuffer(sheet_w, sheet_h, ColorMode.RGBA)
    rects: List[SpriteRect] = []
    for k, frame in enumerate(frames):
        x = (k % columns) * stride_x
        y = (k // columns) * stride_y
        sheet.blit(frame, x, y)
        rects.append(
            SpriteRect(
                name=str(k),
                x=x,
                y=y,
                w=frame.width,
                h=frame.height,
                source_w=frame.width,
                source_h=frame.height,
                offset_x=0,
                offset_y=0,
                duration_ms=0,
            )
        )
    meta = SheetMetadata(
        image_name="", width=sheet_w, height=sheet_h, frames=tuple(rects), tags=()
    )
    return sheet, meta


# --------------------------------------------------------------------------- #
# Aseprite Array JSON metadata (deterministic, ADR-0017)                       #
# --------------------------------------------------------------------------- #


def build_metadata_json(meta: SheetMetadata) -> str:
    """Serialise :class:`SheetMetadata` to the Aseprite *Array* JSON (ADR-0017).

    Emits ``frames[]`` (each ``filename``/``frame``/``rotated``=false/``trimmed``=
    false/``spriteSourceSize``/``sourceSize``/``duration``) + a ``meta`` block
    (``app``/``version``/``image``/``format``/``size``/``scale``/``frameTags``).
    Serialised with ``json.dumps(..., sort_keys=True, ensure_ascii=False,
    separators=(",", ":"))`` over integer coordinates and a fixed ``version`` — no
    timestamp — so it is byte-reproducible (REQ-P7-LOGIC-007/-008).

    REQ-P7-DATA-004.
    """
    frames_out = [
        {
            "filename": r.name,
            "frame": {"x": r.x, "y": r.y, "w": r.w, "h": r.h},
            "rotated": _ROTATED,
            "trimmed": _TRIMMED,
            "spriteSourceSize": {
                "x": r.offset_x,
                "y": r.offset_y,
                "w": r.source_w,
                "h": r.source_h,
            },
            "sourceSize": {"w": r.source_w, "h": r.source_h},
            "duration": r.duration_ms,
        }
        for r in meta.frames
    ]
    obj = {
        "frames": frames_out,
        "meta": {
            "app": _JSON_APP,
            "version": __version__,
            "image": meta.image_name,
            "format": _JSON_FORMAT,
            "size": {"w": meta.width, "h": meta.height},
            "scale": _JSON_SCALE,
            "frameTags": [
                {
                    "name": t.name,
                    "from": t.from_index,
                    "to": t.to_index,
                    "direction": t.direction,
                }
                for t in meta.tags
            ],
        },
    }
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


# --------------------------------------------------------------------------- #
# Frame selection + tag mapping (deterministic)                                #
# --------------------------------------------------------------------------- #


def _select(document: Document, tag: Optional[str]) -> Tuple[List[int], List[TagInfo]]:
    """Return the selected frame indices + the tags mapped into that selection.

    ``tag=None`` selects every frame in index order and maps all document tags
    verbatim (their ``from``/``to`` are frame indices == positions). A named tag
    selects its inclusive range; the single mapped tag spans ``0..count-1``.
    """
    count = len(document.frames)
    if tag is None:
        indices = list(range(count))
        tags = [
            TagInfo(t.name, t.from_frame, t.to_frame, _DIRECTION_BY_MODE[t.mode])
            for t in document.frame_tags
        ]
        return indices, tags
    match = next((t for t in document.frame_tags if t.name == tag), None)
    if match is None:
        raise ExportError(f"unknown tag {tag!r}")
    indices = list(range(match.from_frame, match.to_frame + 1))
    tags = [TagInfo(match.name, 0, len(indices) - 1, _DIRECTION_BY_MODE[match.mode])]
    return indices, tags


def _export_palette(document: Document) -> Optional[Palette]:
    """Return the palette that frames of ``document`` are expanded through."""
    return document.palette if document.mode is ColorMode.INDEXED else None


def _flatten_selection(
    document: Document, indices: Sequence[int]
) -> Tuple[List[PixelBuffer], List[int]]:
    """Flatten the selected frames (CO-4) and collect their durations, in order."""
    palette = _export_palette(document)
    frames = [
        flatten_frame(
            document.frames[i], document.width, document.height, palette=palette
        )
        for i in indices
    ]
    durations = [document.frames[i].duration_ms for i in indices]
    return frames, durations


# --------------------------------------------------------------------------- #
# The single shared orchestrator (GUI + CLI both call this)                    #
# --------------------------------------------------------------------------- #


def _validate_request(request: ExportRequest) -> None:
    if not isinstance(request.fmt, ExportFormat):
        raise ExportError(f"fmt must be an ExportFormat, got {request.fmt!r}")
    if not isinstance(request.preset, EnginePreset):
        raise ExportError(f"preset must be an EnginePreset, got {request.preset!r}")


def export_document(document: Document, request: ExportRequest) -> ExportResult:
    """Export ``document`` per ``request`` — the single shared pure orchestrator.

    Both the GUI and the CLI call this identical function, so their output is
    byte-identical (REQ-P7-LOGIC-009/-013). It flattens (CO-4) → encodes/lays out
    → builds metadata, all deterministically (REQ-P7-LOGIC-002).

    - **PNG:** ``document.frames[request.frame_index]`` (default ``0``, the first
      frame, preserving single-frame output byte-for-byte), composited flat (CL-13).
    - **GIF:** the selected frame sequence honouring per-frame durations.
    - **SPRITE_SHEET:** a deterministic row-major grid + Aseprite JSON.
    - **ATLAS:** MaxRects-packed sprites (CP-1) + Aseprite JSON with matching coords.

    Raises:
        ExportError: On an invalid request, a bound breach, an out-of-range
            ``frame_index``, or an unknown tag.
        AtlasError: If an atlas cannot be packed (REQ-P7-LOGIC-006).
    """
    _validate_request(request)
    width, height = document.width, document.height

    if request.fmt is ExportFormat.PNG:
        if not 0 <= request.frame_index < len(document.frames):
            raise ExportError(
                f"frame_index {request.frame_index!r} out of range for "
                f"{len(document.frames)} frame(s)"
            )
        image = flatten_frame(
            document.frames[request.frame_index],
            width,
            height,
            palette=_export_palette(document),
        )
        return ExportResult(encode_png(image), _IMAGE_NAME_PNG, None, None)

    if request.fmt is ExportFormat.GIF:
        indices, _tags = _select(document, request.tag)
        frames, durations = _flatten_selection(document, indices)
        image_bytes = encode_gif(
            frames,
            durations,
            loop=request.loop,
            exact_colors=document.mode is ColorMode.INDEXED,
        )
        return ExportResult(image_bytes, _IMAGE_NAME_GIF, None, None)

    if request.fmt is ExportFormat.SPRITE_SHEET:
        indices, tags = _select(document, request.tag)
        frames, durations = _flatten_selection(document, indices)
        sheet, meta0 = build_sprite_sheet(
            frames, columns=request.columns, padding=request.padding
        )
        rects = tuple(
            replace(r, duration_ms=durations[k]) for k, r in enumerate(meta0.frames)
        )
        meta = SheetMetadata(
            image_name=_IMAGE_NAME_SHEET,
            width=meta0.width,
            height=meta0.height,
            frames=rects,
            tags=tuple(tags),
        )
        image_bytes = encode_png(sheet)
        metadata_json = build_metadata_json(meta) if request.emit_json else None
        return ExportResult(image_bytes, _IMAGE_NAME_SHEET, metadata_json, meta)

    if request.fmt is ExportFormat.ATLAS:
        indices, tags = _select(document, request.tag)
        frames, durations = _flatten_selection(document, indices)
        if len(frames) > MAX_EXPORT_FRAMES:
            raise ExportError(
                f"frame count exceeds MAX_EXPORT_FRAMES ({MAX_EXPORT_FRAMES})"
            )
        sprites = [(str(k), frames[k]) for k in range(len(frames))]
        atlas = pack_atlas(
            sprites, padding=request.padding, max_dimension=request.max_dimension
        )
        by_name = {p.name: p for p in atlas.placements}
        rects = tuple(
            SpriteRect(
                name=str(k),
                x=by_name[str(k)].x,
                y=by_name[str(k)].y,
                w=by_name[str(k)].w,
                h=by_name[str(k)].h,
                source_w=by_name[str(k)].w,
                source_h=by_name[str(k)].h,
                offset_x=0,
                offset_y=0,
                duration_ms=durations[k],
            )
            for k in range(len(frames))
        )
        meta = SheetMetadata(
            image_name=_IMAGE_NAME_ATLAS,
            width=atlas.width,
            height=atlas.height,
            frames=rects,
            tags=tuple(tags),
        )
        image_bytes = encode_png(atlas.image)
        metadata_json = build_metadata_json(meta) if request.emit_json else None
        return ExportResult(image_bytes, _IMAGE_NAME_ATLAS, metadata_json, meta)

    raise ExportError(f"unsupported format {request.fmt!r}")  # pragma: no cover


@dataclass(frozen=True)
class BatchTargetResult:
    """One target's outcome within a continue-on-failure batch (REQ-P7-LOGIC-010).

    Exactly one of ``result`` / ``error`` is set: a succeeding target carries its
    :class:`ExportResult` (byte-identical to the single one-at-a-time export of
    the same ``request``); a failing target carries the stringified exception so
    a caller can report it without importing this module's exception types.
    ``index`` is the target's position in the original ``requests`` sequence
    (ADR-0019 deterministic order), so a caller can correlate a result back to
    the request it built, even after filtering successes/failures apart.

    ``caught_exception`` holds the exception object a failing target raised
    (``None`` for a success), so a caller can classify the failure by its class
    instead of parsing ``error``. Its traceback is dropped
    (``exc.with_traceback(None)``) so a stored result keeps no stack frames
    alive. The field is declared ``compare=False`` and ``repr=False``: two
    results that differ only in it compare equal, and it does not appear in
    the ``repr``. ``error`` is unchanged and stays the text form.
    """

    index: int
    request: ExportRequest
    result: Optional[ExportResult] = None
    error: Optional[str] = None
    caught_exception: Optional[Exception] = field(
        default=None, compare=False, repr=False
    )

    @property
    def success(self) -> bool:
        """Return whether this target exported successfully."""
        return self.error is None


@dataclass(frozen=True)
class BatchResult:
    """The aggregate, continue-on-failure outcome of :func:`run_batch`.

    ``targets`` preserves the deterministic request order (ADR-0019).
    ``successes`` / ``failures`` are the two views a batch UI/CLI needs to
    render progress and per-target errors — consuming this aggregate is meant
    to replace a caller's own per-target try/except loop (Article I: one
    implementation).
    """

    targets: Tuple[BatchTargetResult, ...]

    @property
    def successes(self) -> Tuple[BatchTargetResult, ...]:
        """Return the targets that exported successfully, in request order."""
        return tuple(t for t in self.targets if t.success)

    @property
    def failures(self) -> Tuple[BatchTargetResult, ...]:
        """Return the targets that failed, in request order."""
        return tuple(t for t in self.targets if not t.success)

    @property
    def all_succeeded(self) -> bool:
        """Return whether every target in the batch succeeded."""
        return not self.failures


def run_batch(document: Document, requests: Sequence[ExportRequest]) -> BatchResult:
    """Export several targets in request order, isolating per-target failures.

    **Continue-on-failure** (REQ-P7-UI-005, REQ-P7-LOGIC-010): every request is
    attempted regardless of an earlier target's outcome, in the deterministic
    order given (ADR-0019). A succeeding target's :class:`ExportResult` bytes
    equal the single one-at-a-time :func:`export_document` call for that same
    request; a failing target's :class:`ExportError`/:class:`AtlasError`/
    :class:`~pixelart_creator.logic.pixel_buffer.PixelBufferError` — or ANY
    other exception type raised while computing that one target — is captured
    as a :class:`BatchTargetResult` with ``error`` set — never raised past this
    function, and never abandoning the remaining targets. The three named
    types are recorded as ``str(exc)`` (their existing representation,
    unchanged); an unforeseen exception type is recorded distinguishably as
    ``f"{type(exc).__name__}: {exc}"`` so a caller can tell "a known export
    bound was hit" apart from "something unexpected happened" without
    importing this module's exception types. This is the single batch-loop
    implementation the UI/CLI batch runner should consume instead of
    re-implementing its own per-target try/except (Article I; supersedes the
    former abort-on-first-failure contract).

    Bounded by :data:`MAX_BATCH_TARGETS`. ``KeyboardInterrupt``/``SystemExit``
    are deliberately NOT caught (Python convention: only ``Exception``
    subclasses are per-target failures, never a process-control signal).

    Raises:
        ExportError: Only if ``requests`` itself exceeds ``MAX_BATCH_TARGETS``;
            individual target failures — of any exception type derived from
            ``Exception`` — are captured in the returned :class:`BatchResult`,
            never raised.
    """
    if len(requests) > MAX_BATCH_TARGETS:
        raise ExportError(f"batch exceeds MAX_BATCH_TARGETS ({MAX_BATCH_TARGETS})")
    targets: List[BatchTargetResult] = []
    for i, request in enumerate(requests):
        try:
            result = export_document(document, request)
        except (ExportError, AtlasError, PixelBufferError) as exc:
            targets.append(
                BatchTargetResult(
                    index=i,
                    request=request,
                    error=str(exc),
                    caught_exception=exc.with_traceback(None),
                )
            )
        except Exception as exc:  # noqa: BLE001 — intentional per-target backstop
            targets.append(
                BatchTargetResult(
                    index=i,
                    request=request,
                    error=f"{type(exc).__name__}: {exc}",
                    caught_exception=exc.with_traceback(None),
                )
            )
        else:
            targets.append(BatchTargetResult(index=i, request=request, result=result))
    return BatchResult(tuple(targets))
