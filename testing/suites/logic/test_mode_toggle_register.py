"""The register of the product's mode toggles, checked against the ``ui/`` source.

Every toggle-shaped handler of ``pixelart_creator/ui`` has one place below. A
handler is toggle-shaped when its name ends in ``_toggled``, reads
``set_..._enabled`` or ``set_..._mode``, or starts with ``_on_`` / ``set_`` and
takes a ``bool``. The classes are:

* ``COMPATIBLE`` - changes saved state and is exactly reversible;
* ``INCOMPATIBLE`` - changes saved state and cannot be reversed cell for cell;
* ``VIEW_STATE`` - view or tool state, nothing that a saved project holds.

A new handler makes the sweep fail until it is given its place here. The source
is read as text (``ast``): nothing here imports Qt.
"""

from __future__ import annotations

import ast
import importlib
import re
from pathlib import Path
from typing import Dict, List, NamedTuple, Set, Tuple

import pytest

import pixelart_creator
from pixelart_creator.data import project_io
from pixelart_creator.logic.animation import PlaybackMode
from pixelart_creator.logic.autotile import BLOB_TILE_COUNT, AutotileRuleset
from pixelart_creator.logic.blend import BlendMode
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode
from pixelart_creator.logic.tilemap import Tilemap, TilemapLayer

UI_ROOT = Path(pixelart_creator.__file__).parent / "ui"

COMPATIBLE = "COMPATIBLE"
INCOMPATIBLE = "INCOMPATIBLE"
VIEW_STATE = "VIEW-STATE"


class Row(NamedTuple):
    """One mode: its class, the ``ui/`` handlers, the ``logic/`` operations."""

    name: str
    klass: str
    handlers: Tuple[str, ...]
    operations: Tuple[str, ...] = ()


def _view(name: str, *handlers: str) -> Row:
    return Row(name, VIEW_STATE, handlers)


REGISTER: Tuple[Row, ...] = (
    Row(
        "auto-tile",
        COMPATIBLE,
        (
            "tilemap_canvas.py::Tilemap_Canvas.set_autotile_enabled",
            "tilemap_layer_panel.py::Tilemap_Layer_Panel._on_autotile_toggled",
            "tilemap_layer_panel.py::Tilemap_Layer_Panel.set_autotile_checked",
            "main_window.py::Main_Window._on_autotile_toggled",
        ),
        ("logic.tilemap:make_set_autotile_command",),
    ),
    Row(
        "layer visibility",
        COMPATIBLE,
        (
            "layer_panel.py::_Node_Row._on_visible",
            "timeline_grid_view.py::Timeline_Grid_View._on_visibility_toggle",
        ),
        ("logic.document:Document.set_layer_visible",),
    ),
    Row(
        "layer lock",
        COMPATIBLE,
        ("layer_panel.py::_Node_Row._on_lock",),
        ("logic.document:Document.set_layer_locked",),
    ),
    Row(
        "layer blend mode",
        COMPATIBLE,
        ("layer_panel.py::_Node_Row._on_blend",),
        ("logic.document:Document.set_layer_blend_mode",),
    ),
    Row(
        "reference layer",
        COMPATIBLE,
        ("layer_panel.py::Layer_Panel._on_reference",),
        ("logic.document:Document.make_set_reference_command",),
    ),
    Row(
        "document colour mode",
        COMPATIBLE,
        (
            "main_window.py::Main_Window._on_convert_to_indexed",
            "main_window.py::Main_Window._on_convert_to_rgba",
        ),
        (
            "logic.document:Document.make_convert_to_indexed_command",
            "logic.document:Document.make_convert_to_rgba_command",
        ),
    ),
    Row(
        "frame tag playback mode",
        COMPATIBLE,
        ("frame_tags_panel.py::Frame_Tags_Panel._on_edit",),
        ("logic.document:Document.make_edit_tag_command",),
    ),
    # Fixed-size <-> infinite tilemap: no shipped control requests it.
    Row("tilemap addressing mode", INCOMPATIBLE, ()),
    _view(
        "pixel grid",
        "main_window.py::Main_Window._on_grid_toggled",
        "canvas_view.py::Canvas_View.set_grid_enabled",
        "canvas_scene.py::CanvasScene.set_grid_enabled",
        "tilemap_canvas.py::Tilemap_Canvas.set_grid_enabled",
        "tilemap_canvas.py::_Tilemap_Scene.set_grid_enabled",
    ),
    _view(
        "snap",
        "main_window.py::Main_Window._on_snap_toggled",
        "canvas_view.py::Canvas_View.set_snap_enabled",
    ),
    _view("anti-aliasing off", "main_window.py::Main_Window._on_aa_off_toggled"),
    _view(
        "filled shapes",
        "main_window.py::Main_Window._on_filled_toggled",
        "tools/shape_base.py::ShapeTool.set_filled",
    ),
    _view(
        "pixel-perfect stroke",
        "main_window.py::Main_Window._on_pixel_perfect_toggled",
        "canvas_view.py::Canvas_View.set_pixel_perfect",
    ),
    _view(
        "tiled preview",
        "main_window.py::Main_Window._on_tiled_toggled",
        "tiled_mode.py::set_tiled_mode",
        "canvas_view.py::Canvas_View.set_tiled",
        "canvas_scene.py::CanvasScene.set_tiled_preview",
    ),
    _view(
        "mask edit target",
        "layer_panel.py::Layer_Panel._on_mask_edit",
        "main_window.py::Main_Window._on_mask_edit_toggled",
        "canvas_scene.py::CanvasScene.set_mask_edit",
    ),
    _view("onion skinning", "canvas_scene.py::CanvasScene.set_onion_settings"),
    _view(
        "guides, isometric and perspective grids",
        "main_window.py::Main_Window._on_guides_toggled",
        "main_window.py::Main_Window._on_iso_toggled",
        "main_window.py::Main_Window._on_perspective_toggled",
        "guides_rulers_overlay.py::Guides_Rulers_Overlay.set_enabled",
    ),
    _view("live cursors", "main_window.py::Main_Window._on_live_cursors_toggled"),
    _view(
        "playback",
        "colour_cycling_panel.py::Colour_Cycling_Panel._on_play_toggled",
        "timelapse_controls.py::Timelapse_Controls._on_play_toggled",
        "canvas_scene.py::CanvasScene.set_playing",
    ),
    _view(
        "recording",
        "macro_controls.py::Macro_Controls._on_record_toggled",
        "timelapse_controls.py::Timelapse_Controls._on_record_toggled",
    ),
    _view(
        "reference board always on top",
        "reference_board.py::Reference_Board._on_always_on_top",
    ),
    _view(
        "interface fonts",
        "main_window.py::Main_Window.set_use_system_font",
        "main_window.py::Main_Window._on_use_system_font_changed",
        "main_window.py::Main_Window.set_pixel_perfect_interface",
        "main_window.py::Main_Window._on_guide_pixel_font_changed",
        "user_guide.py::User_Guide_Dialog.set_use_system_font",
        "user_guide.py::User_Guide_Dialog._on_logo_switch_toggled",
    ),
    _view("timeline view", "timeline_panel.py::Timeline_Panel._on_view_mode_toggled"),
    _view(
        "colour hub pick surface",
        "colour_hub_menu.py::Colour_Hub_Menu.set_pick_surface_visible",
    ),
)

#: Toggle-shaped by name or signature, but no control of a mode: notifications
#: from a worker, a session or a player, and internal setters.
NOT_A_CONTROL: Tuple[str, ...] = (
    "assistant_dock.py::Assistant_Dock._on_busy_changed",
    "batch_export_panel.py::Batch_Export_Panel._on_busy_changed",
    "batch_recolour_panel.py::Batch_Recolour_Panel.set_busy",
    "macro_controls.py::Macro_Controls.set_busy",
    "procgen_panel.py::Procgen_Panel.set_busy",
    "script_runner_panel.py::Script_Runner_Panel.set_busy",
    "canvas_scene.py::CanvasScene.set_frame_index",
    "main_window.py::Main_Window._on_timelapse_playback_lock_changed",
    "main_window.py::Main_Window._on_playback_active",
    "main_window.py::Main_Window._on_floating_state_changed",
    "main_window.py::Main_Window._on_cloud_connection_changed",
    "main_window.py::Main_Window._on_realtime_connection_changed",
    "main_window.py::Main_Window._on_realtime_error",
    "main_window.py::Main_Window._on_export_busy",
    "main_window.py::Main_Window._on_automation_busy",
    "realtime_actions.py::Realtime_Session._on_client_error",
    "realtime_worker.py::Realtime_Client._on_connection_changed",
    "shortcut_focus_guard.py::Shortcut_Focus_Guard.set_active",
)

#: Stores the answer of a confirmation prompt. A confirmation preference is
#: saved with the project but is no document mode and takes no undo entry.
PREFERENCE_ANSWERS: Tuple[str, ...] = (
    "main_window.py::Main_Window.open_document._resolve_library_edits"
    "._on_asset_edit_decided",
)

#: Attributes of the model that ``data/project_io.py`` writes for a toggle.
PERSISTED_ATTRIBUTES = frozenset(
    {
        "autotile",
        "visible",
        "locked",
        "reference",
        "blend_mode",
        "mode",
        "infinite",
        "opacity",
        "smart_source",
        "prefs",
    }
)

#: The functions of ``ui/`` that assign one of those names today, and why that
#: is no class-V change. A site may disappear; a new one must be explained here.
KNOWN_ASSIGNMENT_SITES: Dict[str, str] = {
    "tilemap_canvas.py::Tilemap_Canvas.set_autotile_enabled": "auto-tile switch",
    "layer_panel.py::_Node_Row._on_opacity_changed": "drag preview, restored",
    "layer_panel.py::_Node_Row._commit_opacity": "restored before the command",
    "canvas_scene.py::CanvasScene.begin_opacity_drag": "restored after render",
    "theme_art_files.py::ArtSet.__init__": "a theme art record, not a document",
    "main_window.py::Main_Window.open_document._hydrate_from_journal": (
        "stored preference answer"
    ),
    "main_window.py::Main_Window.open_document._resolve_library_edits": (
        "stored preference answer"
    ),
    "main_window.py::Main_Window.open_document._resolve_library_edits"
    "._on_asset_edit_decided": "stored preference answer",
    "project_prefs_actions.py::_Project_Prefs_Menu._restore": "preference",
    "project_prefs_actions.py::_Project_Prefs_Menu._select": "preference",
    "timeline_grid_view.py::Timeline_Grid_View._finish_drag": "preference",
    "tools/floating_move.py::FloatingMoveController"
    "._confirm_overwrite_if_needed": "preference",
}

_MUTATING_CALL = re.compile(
    r"^(make_\w+_command|set_layer_(visible|locked|blend_mode)|push_attr|"
    r"push_struct)$"
)


# --------------------------------------------------------------------------- #
# Reading the ui/ source                                                      #
# --------------------------------------------------------------------------- #


def _functions() -> Dict[str, ast.AST]:
    """Every function of ``ui/``, keyed ``relative/path.py::Qualified.name``."""
    found: Dict[str, ast.AST] = {}

    def _walk(node: ast.AST, prefix: str, path: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                _walk(child, f"{prefix}{child.name}.", path)
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found[f"{path}::{prefix}{child.name}"] = child
                _walk(child, f"{prefix}{child.name}.", path)
            else:
                _walk(child, prefix, path)

    for source in sorted(UI_ROOT.rglob("*.py")):
        tree = ast.parse(source.read_bytes())
        _walk(tree, "", source.relative_to(UI_ROOT).as_posix())
    return found


FUNCTIONS = _functions()


def _is_toggle_shaped(node: ast.AST) -> bool:
    name = node.name
    if re.search(r"_toggled$|^set_\w+_enabled$|^set_\w+_mode$", name):
        return True
    arguments = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
    takes_bool = any(
        arg.annotation is not None
        and ast.unparse(arg.annotation) in ("bool", "Optional[bool]")
        for arg in arguments
    )
    return takes_bool and name.startswith(("_on_", "set_"))


def _own_nodes(node: ast.AST):
    """The nodes of a function's body, without the functions nested in it."""
    pending = list(ast.iter_child_nodes(node))
    while pending:
        child = pending.pop()
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        yield child
        pending.extend(ast.iter_child_nodes(child))


def _assigns_persisted(node: ast.AST) -> Set[str]:
    names: Set[str] = set()
    for child in _own_nodes(node):
        if isinstance(child, ast.Assign):
            targets = child.targets
        elif isinstance(child, (ast.AugAssign, ast.AnnAssign)):
            targets = [child.target]
        else:
            continue
        for target in targets:
            for part in ast.walk(target):
                if (
                    isinstance(part, ast.Attribute)
                    and isinstance(part.ctx, ast.Store)
                    and part.attr in PERSISTED_ATTRIBUTES
                ):
                    names.add(part.attr)
    return names


def _reachable(key: str) -> List[str]:
    """``key`` and every method of its own class that it calls on ``self``."""
    path, qualified = key.split("::")
    owner = qualified.rpartition(".")[0]
    seen: List[str] = []
    pending = [key]
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.append(current)
        for child in ast.walk(FUNCTIONS[current]):
            if (
                isinstance(child, ast.Attribute)
                and isinstance(child.value, ast.Name)
                and child.value.id == "self"
            ):
                callee = f"{path}::{owner}.{child.attr}"
                if callee in FUNCTIONS:
                    pending.append(callee)
    return seen


def _registered() -> List[str]:
    handlers = [handler for row in REGISTER for handler in row.handlers]
    return handlers + list(NOT_A_CONTROL) + list(PREFERENCE_ANSWERS)


# --------------------------------------------------------------------------- #
# The register                                                                #
# --------------------------------------------------------------------------- #


def test_every_toggle_shaped_handler_of_ui_is_in_the_register():
    swept = {key for key, node in FUNCTIONS.items() if _is_toggle_shaped(node)}
    assert swept, "the sweep found no handler: the source was not read"
    assert sorted(swept - set(_registered())) == []


def test_no_handler_has_two_places():
    handlers = _registered()
    assert sorted({h for h in handlers if handlers.count(h) > 1}) == []
    names = [row.name for row in REGISTER]
    assert len(names) == len(set(names))


def test_every_registered_handler_exists():
    # A handler that was renamed or removed must leave the register with it.
    assert sorted(set(_registered()) - set(FUNCTIONS)) == []


def test_every_row_has_one_of_the_three_classes():
    assert {row.klass for row in REGISTER} == {
        COMPATIBLE,
        INCOMPATIBLE,
        VIEW_STATE,
    }
    incompatible = [row for row in REGISTER if row.klass == INCOMPATIBLE]
    assert [row.name for row in incompatible] == ["tilemap addressing mode"]
    assert incompatible[0].handlers == ()


@pytest.mark.parametrize(
    "handler",
    [h for row in REGISTER if row.klass == VIEW_STATE for h in row.handlers]
    + list(NOT_A_CONTROL),
)
def test_view_state_handler_changes_nothing_a_project_saves(handler):
    for key in _reachable(handler):
        assert _assigns_persisted(FUNCTIONS[key]) == set(), key
        called = [
            node.func.attr
            for node in ast.walk(FUNCTIONS[key])
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        ]
        assert [name for name in called if _MUTATING_CALL.match(name)] == [], key


def test_no_unexplained_ui_function_assigns_a_saved_attribute():
    sites = {key for key, node in FUNCTIONS.items() if _assigns_persisted(node)}
    assert sorted(sites - set(KNOWN_ASSIGNMENT_SITES)) == []


@pytest.mark.parametrize(
    "operation",
    [op for row in REGISTER if row.klass == COMPATIBLE for op in row.operations],
)
def test_compatible_mode_has_its_reversible_operation_in_logic(operation):
    module_name, qualified = operation.split(":")
    target = importlib.import_module(f"pixelart_creator.{module_name}")
    for part in qualified.split("."):
        assert hasattr(target, part), f"{operation} does not exist"
        target = getattr(target, part)
    assert callable(target)


def test_every_compatible_row_names_an_operation():
    rows = [row for row in REGISTER if row.klass == COMPATIBLE]
    assert [row.name for row in rows if not row.operations] == []


# --------------------------------------------------------------------------- #
# Every compatible mode change is undone in every saved field                 #
# --------------------------------------------------------------------------- #

_LAYER = [0]


def _document() -> Document:
    document = Document(4, 4)
    document.add_layer("Top")
    document.frames[0].layers[0].buffer.set_pixel(1, 1, (200, 10, 20, 255))
    document.make_add_tag_command("walk", 0, 0).execute()
    tilemap = Tilemap(tile_width=16, tile_height=16)
    tilemap.layers.append(TilemapLayer("Ground"))
    document.tilemaps.append(tilemap)
    return document


def _palette() -> Palette:
    return Palette([(0, 0, 0, 0), (200, 10, 20, 255)])


def _auto_tile(document: Document):
    tilemap_module = importlib.import_module("pixelart_creator.logic.tilemap")
    ruleset = AutotileRuleset(1, list(range(1, BLOB_TILE_COUNT + 1)))
    layer = document.tilemaps[0].layers[0]
    return tilemap_module.make_set_autotile_command(layer, ruleset)


def _to_rgba(document: Document):
    document.make_convert_to_indexed_command(_palette()).execute()
    assert document.mode is ColorMode.INDEXED
    return lambda: document.make_convert_to_rgba_command(_palette())


#: name -> a function that prepares the document and returns the command builder.
CHANGES = {
    "auto-tile": lambda d: lambda: _auto_tile(d),
    "layer visibility": lambda d: lambda: d.set_layer_visible(_LAYER, False),
    "layer lock": lambda d: lambda: d.set_layer_locked(_LAYER, True),
    "layer blend mode": lambda d: lambda: d.set_layer_blend_mode(
        _LAYER, BlendMode.MULTIPLY
    ),
    "reference layer": lambda d: lambda: d.make_set_reference_command(_LAYER, True),
    "colour mode to indexed": lambda d: lambda: d.make_convert_to_indexed_command(
        _palette()
    ),
    "colour mode to rgba": _to_rgba,
    "frame tag playback mode": lambda d: lambda: d.make_edit_tag_command(
        0, mode=PlaybackMode.PING_PONG
    ),
}


@pytest.mark.parametrize("mode", list(CHANGES))
def test_compatible_mode_change_is_undone_in_every_saved_field(mode):
    document = _document()
    build = CHANGES[mode](document)
    before = project_io.serialize(document)

    command = build()
    command.execute()
    after = project_io.serialize(document)
    assert after != before

    command.undo()
    assert project_io.serialize(document) == before
    command.execute()
    assert project_io.serialize(document) == after
