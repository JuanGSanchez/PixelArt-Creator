# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Application shell — toolbar, palette, tabs, actions, menu (REQ-P1-UI-017..020).

``Main_Window`` wires the presentation together: an exclusive tool toolbar (017),
a single-select :class:`Palette_Panel` (018), document tabs each backed by a
``QUndoStack`` in a shared ``QUndoGroup`` (019/020), a File/Edit/View/Language/
Theme menu bar (019), accessible names on every control (024), a runtime theme
switch (025), and ``changeEvent`` retranslation (022). New documents default to
``DEFAULT_CANVAS_WIDTH`` × ``DEFAULT_CANVAS_HEIGHT`` (020); open/save delegate to
``data/project_io`` (020). It holds no domain logic — every edit routes through a
tool → ``logic/drawing`` → :class:`PaintCommand` (Article I).
"""

from __future__ import annotations

import os
import sys
import uuid
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import (
    Any,
    Callable,
    Dict,
    Final,
    List,
    Optional,
    Sequence,
    Set,
    Tuple,
    cast,
)

import numpy as np
import shiboken6
from PySide6.QtCore import (
    QEvent,
    QObject,
    QRectF,
    QSignalBlocker,
    QStandardPaths,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCloseEvent,
    QColor,
    QCursor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QGuiApplication,
    QIcon,
    QImage,
    QKeySequence,
    QMouseEvent,
    QPixmap,
    QUndoGroup,
    QUndoStack,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QComboBox,
    QDialog,
    QDockWidget,
    QDoubleSpinBox,
    QFileDialog,
    QGraphicsScene,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QSpinBox,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

import pixelart_creator.logic.font_chain as font_chain
import pixelart_creator.logic.language_names as language_names
import pixelart_creator.ui.failure_messages as failure_messages
import pixelart_creator.ui.i18n as i18n
import pixelart_creator.ui.integrity_notices as integrity_notices
from pixelart_creator.data.asset_cas import default_content_store
from pixelart_creator.data.asset_decision_journal import (
    JOURNAL_FILENAME,
    AssetDecisionJournalError,
    drop_record,
    load_journal,
    write_record,
)
from pixelart_creator.data.asset_revision_store import AssetRevisionStore
from pixelart_creator.data.asset_storage import default_asset_root
from pixelart_creator.data.favourites_io import (
    FavouritesIOError,
    load_favourites,
    save_favourites,
)
from pixelart_creator.data.file_import import (
    FileImportError,
    FileType,
    ImageImportError,
    classify,
)
from pixelart_creator.data.palette_import import load_palette
from pixelart_creator.data.project_io import (
    FILE_SUFFIX,
    ProjectIOError,
    load_project_bundle,
    project_file_path,
    save_project,
)
from pixelart_creator.logic import about_info, history, transform
from pixelart_creator.logic.asset_edit_decisions import AssetEditDecisions

# Also a side-effect import: registers ASSET_LIBRARY_EDIT into
# project_prefs.REGISTRY at module scope, before the confirmations submenu is
# built below. Referenced by name to filter
# the journal's admitted-prefs write to this one key.
from pixelart_creator.logic.asset_references import ASSET_LIBRARY_EDIT, ReferenceSet
from pixelart_creator.logic.assistant import ChatBackend
from pixelart_creator.logic.autosave import should_autosave
from pixelart_creator.logic.blend import composite_stack
from pixelart_creator.logic.branch_diff import SupervisionResult, supervise
from pixelart_creator.logic.color import BLACK, RGBA, to_hex
from pixelart_creator.logic.constants import (
    AUTOSAVE_INTERVAL_MS,
    CANVAS_PANE_WIDTH_RATIO,
    DEFAULT_CANVAS_HEIGHT,
    DEFAULT_CANVAS_WIDTH,
    UI_NOTICE_DURATION_MS,
)
from pixelart_creator.logic.document import (
    Document,
    DocumentError,
    Layer,
    LayerNode,
    iter_layers,
)
from pixelart_creator.logic.edit_trace import EditTarget
from pixelart_creator.logic.grids import (
    IsoGridConfig,
    PerspectiveConfig,
    VanishingPoint,
)
from pixelart_creator.logic.history import Command
from pixelart_creator.logic.macro import Macro, Op
from pixelart_creator.logic.palette import Palette, PaletteError
from pixelart_creator.logic.palette_ops import (
    IndexedModeError,
    TransparencyError,
    TransparencyRefusal,
    make_cycle_command,
    make_swap_command,
)
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer, PixelBufferError
from pixelart_creator.logic.quantize import QuantizeError, make_constraint_command
from pixelart_creator.logic.realtime_apply import DirtyRegion, RealtimeError
from pixelart_creator.logic.removed_pixels import display_colors, removed_value
from pixelart_creator.logic.rotsprite import make_rotsprite_command, rotsprite
from pixelart_creator.logic.selection import (
    SelectionError,
    SelectionMask,
    clear_selection,
    extract_masked,
    rect_mask,
)
from pixelart_creator.logic.symmetry import SymmetryAxis
from pixelart_creator.logic.sync_state import SyncState, compute_sync_state
from pixelart_creator.logic.tilemap import Tilemap
from pixelart_creator.logic.tileset import Tileset, TilesetError
from pixelart_creator.logic.transform import (
    TransformError,
    scale_nearest,
)
from pixelart_creator.logic.version_history import CloudVersion
from pixelart_creator.ui.about_dialog import About_Dialog
from pixelart_creator.ui.app_font import (
    apply_interface_font,
    chain_font,
    ensure_interface_font,
    prepare_interface_font,
    primary_holds_cjk,
    role_base_font,
)
from pixelart_creator.ui.app_icon import app_icon
from pixelart_creator.ui.appearance_settings import (
    Appearance_Settings,
    load_appearance,
    save_appearance,
)
from pixelart_creator.ui.asset_library_actions import Asset_Library_Session
from pixelart_creator.ui.asset_library_panel import Asset_Library_Panel
from pixelart_creator.ui.asset_reuse_panel import Asset_Reuse_Panel
from pixelart_creator.ui.asset_search_panel import Asset_Search_Panel
from pixelart_creator.ui.asset_tagging_panel import Asset_Tagging_Panel
from pixelart_creator.ui.asset_update_prompt import (
    Asset_Update_Prompt_Dialog,
    resolve_library_edits,
)
from pixelart_creator.ui.asset_version_browser import Asset_Version_Browser
from pixelart_creator.ui.assistant_dock import Assistant_Dock
from pixelart_creator.ui.assistant_worker import Assistant_Controller
from pixelart_creator.ui.automation_worker import (
    Automation_Controller,
    make_dispatch_job,
    make_replay_job,
)
from pixelart_creator.ui.batch_export_panel import Batch_Export_Panel
from pixelart_creator.ui.batch_recolour_panel import Batch_Recolour_Panel
from pixelart_creator.ui.branch_diff_dialog import Branch_Diff_Dialog
from pixelart_creator.ui.branching_panel import Branching_Panel, Branching_Session
from pixelart_creator.ui.canvas_scene import CanvasScene
from pixelart_creator.ui.canvas_size_dialog import Canvas_Size_Dialog
from pixelart_creator.ui.canvas_view import Canvas_View
from pixelart_creator.ui.checkpoint_dialog import Checkpoint_Dialog
from pixelart_creator.ui.checkpoint_session import (
    LABEL_TO_INDEXED,
    LABEL_TO_RGBA,
    Checkpoint_Session,
    ConfirmCallback,
)
from pixelart_creator.ui.cloud_actions import (
    Cloud_Session,
    make_autosave_job,
    make_list_versions_job,
    make_recover_job,
    make_restore_job,
    make_save_job,
)
from pixelart_creator.ui.cloud_worker import Cloud_Controller
from pixelart_creator.ui.collaboration_actions import Collaboration_Session
from pixelart_creator.ui.colour_cycling_panel import Colour_Cycling_Panel
from pixelart_creator.ui.colour_hub_menu import Colour_Hub_Menu
from pixelart_creator.ui.commands import (
    AssistantCommand,
    AutomationCommand,
    CanvasResizeCommand,
    FrameCommand,
    LogicCommand,
    PaintCommand,
    TilemapCommand,
    TilesetCommand,
)
from pixelart_creator.ui.comments_panel import Comments_Panel
from pixelart_creator.ui.cursor_feedback_overlay import Cursor_Feedback_Overlay
from pixelart_creator.ui.dependency_graph_view import Dependency_Graph_View
from pixelart_creator.ui.document_transform_runner import run_document_transform
from pixelart_creator.ui.export_actions import (
    Export_Registration_Request,
    run_export_dialog,
)
from pixelart_creator.ui.export_worker import Export_Controller
from pixelart_creator.ui.extract_palette_dialog import Extract_Palette_Dialog
from pixelart_creator.ui.frame_tags_panel import Frame_Tags_Panel
from pixelart_creator.ui.gesture_guard import GestureGuard, GuardedUndoStack
from pixelart_creator.ui.guides_rulers_overlay import Guides_Rulers_Overlay
from pixelart_creator.ui.i18n import LanguageManager
from pixelart_creator.ui.image_import import decode_image
from pixelart_creator.ui.iso_grid_dialog import Iso_Grid_Dialog
from pixelart_creator.ui.iso_grid_overlay import Iso_Grid_Overlay
from pixelart_creator.ui.layer_panel import Layer_Panel
from pixelart_creator.ui.live_cursors_overlay import Live_Cursors_Overlay
from pixelart_creator.ui.macro_controls import Macro_Controls
from pixelart_creator.ui.multi_view import Multi_View
from pixelart_creator.ui.new_document_dialog import New_Document_Dialog
from pixelart_creator.ui.onion_skin_controls import Onion_Skin_Controls, OnionSettings
from pixelart_creator.ui.palette_analytics_view import Palette_Analytics_View
from pixelart_creator.ui.palette_constraint_panel import (
    Palette_Constraint_Panel,
    preset_palette,
)
from pixelart_creator.ui.palette_editor_panel import Palette_Editor_Panel
from pixelart_creator.ui.palette_swap_dialog import Palette_Swap_Dialog
from pixelart_creator.ui.perspective_grid_overlay import Perspective_Grid_Overlay
from pixelart_creator.ui.pixel_chrome import (
    DOCK_CORNERS,
    Pattern_Area_Widget,
    dock_content,
    install_dock_frame,
    install_ornaments,
    reserve_ornament_band,
)
from pixelart_creator.ui.playback_controls import Playback_Controls
from pixelart_creator.ui.plugin_manager_panel import Plugin_Manager_Panel
from pixelart_creator.ui.presence_panel import Presence_Panel
from pixelart_creator.ui.prewarm_indicator import Prewarm_Indicator
from pixelart_creator.ui.procgen_panel import Procgen_Panel
from pixelart_creator.ui.project_prefs_actions import build_project_prefs_menu
from pixelart_creator.ui.provider_config_dialog import (
    build_backend,
    load_config,
)
from pixelart_creator.ui.real_size_preview_window import Real_Size_Preview_Window
from pixelart_creator.ui.realtime_actions import Realtime_Session
from pixelart_creator.ui.recovery_prompt import Recovery_Prompt
from pixelart_creator.ui.reference_board import Reference_Board
from pixelart_creator.ui.rotsprite_dialog import RotSprite_Dialog
from pixelart_creator.ui.script_runner_panel import Script_Runner_Panel
from pixelart_creator.ui.shade_ramp_picker import Shade_Ramp_Picker
from pixelart_creator.ui.shared_projects_panel import Shared_Projects_Panel
from pixelart_creator.ui.shortcut_focus_guard import Shortcut_Focus_Guard
from pixelart_creator.ui.symmetry_panel import Symmetry_Panel
from pixelart_creator.ui.theme import (
    STYLE_ARCADE_KIKKO,
    STYLE_EDO_NIGHT,
    STYLE_WASHI_KINTSUGI,
    THEME_DARK,
    THEME_LIGHT,
    apply_font_fallbacks,
    apply_theme,
    available_styles,
    canvas_roles,
    canvas_surface_roles,
)
from pixelart_creator.ui.tiled_mode import set_tiled_mode
from pixelart_creator.ui.tilemap_canvas import Tilemap_Canvas, TilemapTool
from pixelart_creator.ui.tilemap_io_actions import (
    export_tilemap_dialog,
    import_tilemap_dialog,
)
from pixelart_creator.ui.tilemap_layer_panel import Tilemap_Layer_Panel
from pixelart_creator.ui.tileset_editor_panel import Tileset_Editor_Panel
from pixelart_creator.ui.timelapse_controls import Timelapse_Controls
from pixelart_creator.ui.timelapse_frame_view import Timelapse_Frame_View
from pixelart_creator.ui.timeline_grid_view import Timeline_Grid_View
from pixelart_creator.ui.timeline_panel import Timeline_Panel
from pixelart_creator.ui.tool_icons import tool_icon
from pixelart_creator.ui.tools import (
    DitherTool,
    EllipseTool,
    EraserTool,
    FloodFillTool,
    LassoTool,
    LineTool,
    MagicWandTool,
    PencilTool,
    PickerTool,
    RectangleTool,
    RectSelectTool,
    Tool,
)
from pixelart_creator.ui.tools.dither_tool import (
    MODE_FLOYD_STEINBERG,
    MODE_ORDERED,
)

# Also a side-effect import: registers CONFIRM_FLOATING_OVERWRITE into
# project_prefs.REGISTRY at module scope, before the confirmations submenu is
# built below (REQ-P2-DATA-030, same pattern as ASSET_LIBRARY_EDIT above).
# Referenced by name only for that registration side effect (unlike
# ASSET_LIBRARY_EDIT, nothing else in this module reads the key by name).
from pixelart_creator.ui.tools.floating_move import (  # noqa: F401
    CONFIRM_FLOATING_OVERWRITE,
)
from pixelart_creator.ui.transform_dialog import Scale_Dialog
from pixelart_creator.ui.user_guide import User_Guide_Dialog
from pixelart_creator.ui.vanishing_point_dialog import Vanishing_Point_Dialog
from pixelart_creator.ui.version_history_browser import Version_History_Browser

#: Stable cloud recovery-slot key for the working document when no named cloud
#: project is active (presentation-only identifier, not a domain tuning value).
_RECOVERY_PROJECT_ID = "working"

#: A sensible starter palette for a new document (usability, not a spec value).
_STARTER_PALETTE: List[RGBA] = [
    (0, 0, 0, 255),
    (255, 255, 255, 255),
    (230, 30, 30, 255),
    (30, 190, 60, 255),
    (40, 90, 220, 255),
    (240, 220, 40, 255),
]

#: Swatch icon edge, px (presentation-only sizing, not a domain tuning value).
_SWATCH_PX = 24

#: Filename of the app-level Favourites store under AppConfigLocation (ADR-0004).
_FAVOURITES_FILE = "favourites.json"

#: Longest edge of a RotSprite preview thumbnail, px (presentation-only sizing,
#: not a domain tuning value — cf. _SWATCH_PX).
_PREVIEW_MAX_EDGE_PX = 128

#: Tool ids whose stroke WRITES the active colour to the buffer:
#: the value written is ``ctx.paint_value()``
#: / ``ctx.active_color`` itself, not merely a live-preview tint. These five
#: run under REQ-P3-UI-006 leg (2) from a completed colour-hub pick; the other
#: six tool ids (eraser, the three selection tools, picker, dither) hide the
#: hub's wheel/value/numeric/harmony pick surface (``set_pick_surface_visible``)
#: and never run from a hub pick, even a Favourites activation (SC-U006-13).
#: Tool identifiers, not numeric tuning values, so this stays a set of the
#: tools' own ``tool_id`` class attributes rather than a `constants.py` entry.
_COLOUR_CONSUMING_TOOL_IDS = frozenset(
    {
        PencilTool.tool_id,
        FloodFillTool.tool_id,
        LineTool.tool_id,
        RectangleTool.tool_id,
        EllipseTool.tool_id,
    }
)

#: FIX 3 (2026-08-24 field defect, RC-1 follow-up). Every right-hand
#: "workflow" panel is tabified into ONE dock group (``_add_workflow_dock``),
#: and a Qt tab group's minimum width is the MAXIMUM over its members' own
#: content-derived ``minimumSizeHint()`` — verified up to 766 px for one panel
#: (probe-runtime-canvas-20260824.py). That floor overrides FIX 1's
#: ``CANVAS_PANE_WIDTH_RATIO`` split regardless of window width, so no
#: per-panel edit can fix it: the override has to happen once, here, at the
#: single place every workflow dock is created.
#: Overriding ``QWidget.setMinimumWidth()`` on the panel (verified empirically
#: to lower ``QDockWidget.minimumSizeHint()`` even though the panel's own
#: ``minimumSizeHint()`` is unchanged and content can clip below it — Qt's
#: dock layout consults the explicit minimum, not the generic
#: ``QLayoutItem.minimumSize()`` ``expandedTo`` rule) is presentation sizing,
#: not a domain tuning value, so it stays local exactly like _SWATCH_PX /
#: _PREVIEW_MAX_EDGE_PX above — see the FIX-3 report note requesting this be
#: promoted to logic/constants.py (a logic-layer surface) as e.g.
#: ``WORKFLOW_DOCK_MIN_WIDTH_PX`` rather than reached into from here.
_WORKFLOW_DOCK_MIN_WIDTH_PX = 220

#: Object names Qt gives a dock's two title-bar buttons. Qt builds their
#: accessible names and descriptions from its own catalogue and does not keep
#: them current across a language switch, so ``Main_Window`` reads the active
#: texts from a fresh dock and sets them on every dock it holds.
_DOCK_TITLE_BUTTON_OBJECT_NAMES = (
    "qt_dockwidget_closebutton",
    "qt_dockwidget_floatbutton",
)

#: FIX 3 (2026-08-24 field defect). Bound on ``Main_Window._settle_width()``'s
#: event-flush loop (presentation-only startup timing, not a domain tuning
#: value — cf. _SWATCH_PX / _PREVIEW_MAX_EDGE_PX above). Observed settling in
#: 2 passes on the probe's offscreen run; this leaves generous headroom
#: without risking an unbounded/hanging wait on a layout that never settles.
_LAYOUT_SETTLE_MAX_ITERATIONS = 10

#: FIX 1 (2026-08-24 field defect, RC-1 follow-up on the earlier FIX 1). The
#: window was never given an explicit default size; Qt sized it to its layout
#: hint, which on a real desktop happened to land the canvas at only ~10% of
#: the window even after the FIX 1/FIX 3 dock-splitting work above, because
#: that split is a RATIO of whatever width the window already has -- a window
#: with no deliberate width defeats a width RATIO. Fraction of the primary
#: screen's *available* geometry (excludes taskbars/docks) the window claims
#: on first launch, absent any saved geometry restore (presentation-only
#: startup sizing, not a domain tuning value -- cf. _WORKFLOW_DOCK_MIN_WIDTH_PX
#: / _SWATCH_PX above). Report note: a candidate for promotion to
#: logic/constants.py as e.g. DEFAULT_LAUNCH_SIZE_RATIO, exactly like that
#: floor's own promotion note -- left local here on the same precedent.
_DEFAULT_LAUNCH_SIZE_RATIO = 0.80


def _file_is_gone(path: str) -> bool:
    """Whether the system answers that there is no file at ``path``.

    Any other error, such as "access denied", does not establish that the file
    is gone.
    """
    try:
        os.stat(path)
    except FileNotFoundError, NotADirectoryError:
        return True
    except OSError:
        return False
    return False


def _is_another_file(target: Path, named: str) -> bool:
    """Whether ``target`` exists and is not the file called ``named``.

    Asked of the file system, so that two spellings of one file are one file.
    """
    if not os.path.exists(target):
        return False
    try:
        return not os.path.samefile(target, named)
    except OSError:
        return True


def _open_suffix_patterns() -> str:
    """Return what replaces ``%1`` in File > Open's project filter.

    Windows and macOS list a project file whatever the letter case of its
    extension, so they get the extension alone. Elsewhere a dialog may respect
    letter case: a second pattern allows both cases of every letter. The plain
    pattern stays first, so a dialog that does not read brackets still lists
    what it did.
    """
    if sys.platform in ("win32", "darwin"):
        return FILE_SUFFIX
    any_case = "".join(
        f"[{char}{char.upper()}]" if char.isalpha() else char for char in FILE_SUFFIX
    )
    return f"{FILE_SUFFIX} *{any_case}"


@dataclass
class _DocTab:
    """Per-tab editing context bound to one open document."""

    document: Document
    scene: CanvasScene
    view: Canvas_View
    stack: QUndoStack
    # Phase-9 per-tab visual aids (non-destructive view state; created with the
    # tab, toggled from the Aids menu). ``None`` until the aids are attached.
    guides_rulers: Optional[Guides_Rulers_Overlay] = None
    iso_overlay: Optional[Iso_Grid_Overlay] = None
    # Phase-10 Slice C: the ephemeral live-cursor overlay for this tab's scene
    # (other collaborators' cursors; never persisted). ``None`` until aids attach.
    live_cursors: Optional[Live_Cursors_Overlay] = None
    perspective_overlay: Optional[Perspective_Grid_Overlay] = None
    # (REQ-IS-UI-024..026): this tab's transient cursor-feedback square,
    # a child of ``view.viewport()`` (never the scene — REQ-IS-UI-026 clause
    # 2). Created with the tab in ``_create_tab_aids``; ``None`` only in the
    # narrow window between tab construction and that call.
    feedback_overlay: Optional[Cursor_Feedback_Overlay] = None
    # D-13: the remote CloudVersion.version_id this tab's document was last saved
    # to / restored from, or None if it has no remote lineage yet. Feeds the
    # read-only, Qt-free ``compute_sync_state`` for the Cloud menu / version
    # browser status line — never computed here.
    local_version_id: Optional[str] = None
    # This tab's session-scoped binding
    # to the catalog entry it was last registered/re-registered as, or None
    # when the tab has never been registered. Session-scoped only — never
    # written to the project file, never carried by a format-version event —
    # so re-registering the SAME changed document appends a revision to the
    # SAME asset (REQ-P11-UI-020's reachability) instead of always minting a
    # new one. Cleared by _on_register_active_document itself when the bound
    # id is found to no longer be in the catalog (this tab's own pre-check); the
    # session's own stale-id guard (asset_library_actions.py's
    # _register_via_prompt) remains the last line of defence for a race.
    registered_asset_id: Optional[str] = None
    # This tab's real, durable reference set — held
    # here, never on ``document`` (data/project_io.py's own "the open projects'
    # reference sets are held by the caller" contract) — and the key that
    # scopes it, both in the reuse panel's ``_projects`` dict and in the
    # update-prompt's per-project session memory. Unique per open tab: the
    # absolute path for a project loaded from disk, a stable synthetic id
    # otherwise (never ``document`` identity, which is mutable across
    # branch-switch/restore).
    reference_set: ReferenceSet = field(default_factory=ReferenceSet)
    project_key: str = ""
    # Per ADR-0062: the durable project identity that keys the
    # write-ahead decision journal — the resolved absolute ``.pixproj`` path, set
    # by ``open_document``/``save_document`` only. Deliberately **not**
    # ``project_key``: that key also scopes the reuse panel's bucket and the
    # update-prompt's per-session memory, and re-keying it on save would move a
    # project's reuse-panel bucket and its session memory mid-session. ``None``
    # for a never-saved document — a never-saved project's decisions live only
    # on ``decided_edits`` below and the journal writes no record for it.
    file_path: Optional[str] = None
    # This tab's per-edit library-decision ledger (the
    # ``AssetEditDecisions``), hydrated at open from the project file merged
    # with any journal record (journal wins per key), advanced by the resolve
    # prompt's ``on_decided`` callback, and forwarded to ``save_project`` on
    # save so it becomes part of the file the next open reads back.
    decided_edits: AssetEditDecisions = field(default_factory=AssetEditDecisions)
    # Marks of the line on screen and of the line the branching session calls
    # "mainline". A mark stands for a line whatever its name, and keeps no
    # project in memory.
    line: object = field(default_factory=object)
    main_line: object = field(default_factory=object)
    # The file's count of completed saves when this tab opened the project from
    # it or last saved to it.
    saves_seen: int = 0


@dataclass
class _SavedFile:
    """What the window knows of one project file that a tab opened or saved."""

    # Every spelling under which the file was asked for.
    spellings: Set[str]
    # Mark of the line the file holds.
    line: object = field(default_factory=object)
    # Saves completed to the file, by any tab of the window.
    saves: int = 0


def _held_entry(listing: QListWidget) -> Tuple[int, int, Optional[RGBA]]:
    """Return a swatch list's current row and its picked row and colour.

    The picked row is -1, and its colour ``None``, when nothing is picked.
    """
    picked = listing.selectedItems()
    if not picked:
        return listing.currentRow(), -1, None
    colour = picked[0].data(Qt.ItemDataRole.UserRole)
    return listing.currentRow(), listing.row(picked[0]), colour


def _restore_entry(
    listing: QListWidget, current: int, row: int, colour: Optional[RGBA]
) -> None:
    """Put back what :func:`_held_entry` read, on a refilled swatch list.

    The picked colour keeps its row where the row still holds it, else moves to
    the first row that does. A colour the list no longer has leaves nothing
    picked.
    """
    colours = [
        listing.item(index).data(Qt.ItemDataRole.UserRole)
        for index in range(listing.count())
    ]
    if colour in colours:
        keeps_row = 0 <= row < len(colours) and colours[row] == colour
        listing.setCurrentRow(row if keeps_row else colours.index(colour))
        return
    listing.setCurrentRow(current if current < len(colours) else -1)
    listing.clearSelection()


class Palette_Panel(QWidget):
    """Displays the document palette in index order; single-select (018)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """Build an empty single-select swatch list with a colour-mode indicator."""
        super().__init__(parent)
        from PySide6.QtWidgets import QVBoxLayout

        self._list = QListWidget(self)
        self._list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self._list.setViewMode(QListWidget.ViewMode.IconMode)
        self._list.setResizeMode(QListWidget.ResizeMode.Adjust)
        # Colour-mode indicator (RGBA vs Indexed) for the active buffer (P3-UI-014).
        self._mode_label = QLabel(self)
        self._mode: Optional[ColorMode] = None
        layout = QVBoxLayout(self)
        layout.addWidget(self._list)
        layout.addWidget(self._mode_label)
        self._retranslate()

    @property
    def colorSelected(self):  # noqa: N802 - expose the inner signal
        """Signal emitted with the selected RGBA tuple."""
        return self._list.itemSelectionChanged

    def selected_color(self) -> Optional[RGBA]:
        """Return the RGBA of the selected swatch, or ``None``."""
        items = self._list.selectedItems()
        if not items:
            return None
        return items[0].data(Qt.ItemDataRole.UserRole)

    def selected_index(self) -> Optional[int]:
        """Return the palette index of the selected swatch, or ``None`` (P3-UI-014).

        The list is populated in palette index order, so the current row is the
        palette index (the paint-by-index value for an indexed buffer).
        """
        row = self._list.currentRow()
        return row if 0 <= row < self._list.count() else None

    def set_mode(self, mode: ColorMode) -> None:
        """Show the active buffer's colour mode (RGBA vs Indexed) (P3-UI-014)."""
        self._mode = mode
        self._retranslate_mode()

    def set_palette(self, palette: Palette) -> None:
        """Populate the panel from ``palette`` in index order."""
        self._list.clear()
        for color in palette.colors():
            item = QListWidgetItem()
            pixmap = QPixmap(_SWATCH_PX, _SWATCH_PX)
            pixmap.fill(QColor(*color))
            item.setIcon(QIcon(pixmap))
            item.setData(Qt.ItemDataRole.UserRole, color)
            item.setToolTip(to_hex(color))
            item.setText(to_hex(color))
            self._list.addItem(item)

    def select_color(self, color: RGBA) -> None:
        """Select the swatch matching ``color`` if present (else clear)."""
        self._list.clearSelection()
        for row in range(self._list.count()):
            item = self._list.item(row)
            if item.data(Qt.ItemDataRole.UserRole) == color:
                item.setSelected(True)
                self._list.setCurrentItem(item)
                return

    def _retranslate(self) -> None:
        self._list.setAccessibleName(self.tr("Colour palette"))
        self.setAccessibleName(self.tr("Palette panel"))
        self._mode_label.setAccessibleName(self.tr("Colour mode"))
        self._retranslate_mode()

    def _retranslate_mode(self) -> None:
        if self._mode is ColorMode.INDEXED:
            text = self.tr("Mode: Indexed")
        elif self._mode is ColorMode.RGBA:
            text = self.tr("Mode: RGBA")
        else:
            text = self.tr("Mode: —")
        self._mode_label.setText(text)

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 (Qt override)
        """Re-translate the palette-panel strings on a language change (F5)."""
        if event.type() == QEvent.Type.LanguageChange:
            self._retranslate()
        super().changeEvent(event)


class Main_Window(QMainWindow):
    """The Phase-1 editor shell."""

    #: Emitted when "Use system font" changes (stored here; the font itself is
    #: switched by the listener that owns it).
    useSystemFontChanged = Signal(bool)
    #: Emitted when "Pixel-perfect interface" changes (stored here; it takes
    #: effect at the next launch).
    pixelPerfectInterfaceChanged = Signal(bool)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """Build the shell, apply the theme, and open one default document."""
        app = QApplication.instance()
        assert isinstance(app, QApplication)  # a QApplication must already exist
        # REQ-VI-UI-002: the remembered style/mode (invalid stored values were
        # already replaced by the defaults); first launch is Washi & Kintsugi Light.
        appearance: Appearance_Settings = load_appearance()
        # The pixel typeface is in place BEFORE this window exists: Qt tells a
        # window that already exists about an application font change only once
        # the event loop runs, so a window built first keeps the platform font and
        # hands it to every child (see ui/app_font.py). Applied again after the
        # style sheet below, which puts the platform's per-class fonts back.
        prepare_interface_font(app, appearance.use_system_font)
        super().__init__(parent)
        # The title-bar/frame icon, set ONCE here at construction --
        # NEVER re-set from _retranslate() (an icon is not a translatable
        # string; re-setting it on every language change would redo work for
        # no observable change). A missing/unreadable asset degrades to a
        # null QIcon (app_icon.py), leaving Qt's own default in place.
        self.setWindowIcon(app_icon())
        self._app = app
        # REQ-IS-UI-006: consumes ShortcutOverride for a plain/Shift'd character
        # key while a text-entry widget has focus, so the home-row tool keys
        # (A S D W E F Q + Shift forms) type into a hex-colour/layer-name field
        # instead of switching tools. Installed once on the
        # live QApplication -- app-level, not per-widget -- and parented to it,
        # not to self, so it outlives every window the guard must protect.
        self._shortcut_focus_guard = Shortcut_Focus_Guard(app)
        app.installEventFilter(self._shortcut_focus_guard)
        self._language_manager = LanguageManager(app, parent=self)
        #: No command runs while a gesture is held (REQ-P1-UI-027): one
        #: guard for every tab's canvas and stack and the tilemap canvas.
        self._guard = GestureGuard(self)
        self._guard.pressRefused.connect(self._notify_press_refused)
        self._undo_group = QUndoGroup(self)
        #: The palette the panels show, and its colours when they were filled.
        self._shown_palette: Optional[Palette] = None
        self._shown_colors: List[RGBA] = []
        # One connection for every tab: the group forwards the active stack's
        # steps, so a closed tab leaves nothing behind.
        self._undo_group.indexChanged.connect(self._follow_palette_step)
        #: Each tab's mode-transition checkpoints; never saved to a file.
        self._checkpoint_session = Checkpoint_Session()
        self._tabs_data: List[_DocTab] = []
        self._active_color: RGBA = BLACK
        self._active_index: int = 0
        self._appearance: Appearance_Settings = appearance
        self._style = self._appearance.style
        self._theme = self._appearance.mode
        # FIX 1 (2026-08-24 field defect) forward guard: the first-launch dock
        # layout (_apply_initial_dock_layout) applies only while no saved dock
        # arrangement has been restored. Nothing restores one today, so this
        # flag stays False and the guard is inert -- it exists so a future
        # restoreState() call can flip it before the default sizing runs, rather
        # than fighting a user's saved layout on every launch.
        self._dock_layout_restored = False
        # Floating move/copy status (REQ-P2-UI-032/-036): the last view-reported
        # float state, surfaced as a status-bar hint (see _update_float_hint).
        self._active_view: Optional[Canvas_View] = None
        self._float_active = False
        self._float_copy = False
        # Colour-hub session anchor (REQ-P3-UI-006): the buffer pixel the
        # hub opened on and the view it opened for, kept for the life of that
        # hub popup so a COMPLETED pick (``_on_hub_color_committed``) can run
        # the active tool at the same pixel, not the mouse position at pick
        # time (which may have moved inside the popup).
        self._hub_anchor: Optional[Tuple[int, int]] = None
        self._hub_anchor_view: Optional[Canvas_View] = None
        # In-app User Guide (REQ-UG-UI-001..011): a read-only, offline viewer built
        # lazily on first open. Content loads synchronously from the committed
        # bundle — NO off-thread worker/timer — so there is no teardown wiring; the
        # dialog is parented to this window, so it is disposed with it.
        self._user_guide_dialog: Optional[User_Guide_Dialog] = None
        # About dialog (REQ-AV-UI-002..011): built fresh on every trigger
        # (`_on_about`), so the version/facts/theme are read at open time;
        # kept only for the life of that popup.
        self._about_dialog: Optional[About_Dialog] = None

        # (REQ-IS-UI-026): true while the left button is down on a
        # painting-surface viewport, tracked via an event filter installed on
        # each tab's ``Canvas_View.viewport()`` below (``_add_document_tab``) —
        # ``eventFilter`` toggles this flag and never consumes the event, so
        # every click/drag still reaches the view underneath unchanged.
        # Approximation, disclosed: this mirrors "a mouse button is down on a
        # painting surface" but not the stricter "...with a tool armed" half
        # of REQ-IS-UI-026 — ``Canvas_View``'s own ``_drawing``/``_stroke_anchor``
        # state (armed-tool-only) is private to ``ui/canvas_view.py``, which is
        # outside this task's sole write target (``ui/main_window.py``), so a
        # left press that starts a guide-drag or a space-held pan is also
        # (over-)suppressed here. That is the safe direction — it can only
        # suppress a square, never leak one mid-stroke — and is reported as a
        # named gap rather than silently narrowed.
        self._stroke_active = False

        self._rectangle_tool = RectangleTool()
        self._ellipse_tool = EllipseTool()
        self._wand_tool = MagicWandTool()
        self._dither_tool = DitherTool()
        self._tools: dict[str, Tool] = {
            PencilTool.tool_id: PencilTool(),
            EraserTool.tool_id: EraserTool(),
            FloodFillTool.tool_id: FloodFillTool(),
            LineTool.tool_id: LineTool(),
            PickerTool.tool_id: PickerTool(),
            RectangleTool.tool_id: self._rectangle_tool,
            EllipseTool.tool_id: self._ellipse_tool,
            RectSelectTool.tool_id: RectSelectTool(),
            LassoTool.tool_id: LassoTool(),
            MagicWandTool.tool_id: self._wand_tool,
            DitherTool.tool_id: self._dither_tool,
        }
        self._active_tool_id = PencilTool.tool_id
        # Per-view Phase-2 drawing modes (applied to each tab's view).
        self._symmetry_axis: SymmetryAxis = SymmetryAxis.NONE
        #: Live mirror-centre override from the Symmetry_Panel (D-28/CF-93);
        #: ``None`` keeps the shipped canvas-centre default.
        self._symmetry_axis_pos: Optional[Tuple[int, int]] = None
        self._pixel_perfect = False
        self._tiled = False
        self._snap = False

        # Accept OS file-URL drops onto the window (REQ-DDI-UI-001). Drag/drop is
        # routed by file TYPE, not drop location — see dropEvent /
        # _route_dropped_files. Enabled on the main window so a drop anywhere over
        # the shell reaches the router.
        self.setAcceptDrops(True)

        self._tab_widget = QTabWidget(self)
        self._tab_widget.setTabsClosable(True)
        self._tab_widget.currentChanged.connect(self._on_tab_changed)
        self._tab_widget.tabCloseRequested.connect(self.close_document)
        self.setCentralWidget(self._tab_widget)

        self._palette_panel = Palette_Panel(self)
        self._palette_panel.colorSelected.connect(self._on_palette_selected)
        self._palette_dock = QDockWidget(self)
        self._palette_dock.setWidget(self._palette_panel)
        self._frame_dock(self._palette_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._palette_dock)

        self._symmetry_panel = Symmetry_Panel(self)
        self._symmetry_panel.axisChanged.connect(self._on_symmetry_axis_changed)
        self._symmetry_panel.axisPositionChanged.connect(
            self._on_symmetry_axis_position_changed
        )
        # FIX 3 (2026-08-24 field defect): this dock is NOT tabified -- it is
        # stacked in the same right-hand COLUMN as ``_layer_dock`` and the
        # palette tab group, and a Qt dock column's width is the maximum over
        # every dock stacked in it, exactly like a tab group (see
        # ``_add_workflow_dock``). Left uncapped its 280 px content-derived
        # minimum re-floors the whole column even after every tabified
        # workflow panel is capped, so the same override is required here.
        self._symmetry_panel.setMinimumWidth(_WORKFLOW_DOCK_MIN_WIDTH_PX)
        self._symmetry_dock = QDockWidget(self)
        self._symmetry_dock.setWidget(self._symmetry_panel)
        self._frame_dock(self._symmetry_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._symmetry_dock)

        # Phase-4 layer panel (REQ-P4-UI-001..011): the layer/group tree bound to
        # the active document. Its ops push one LayerCommand each; a mutation
        # recomposites the active scene via the per-tab tree-changed hook (UI-013).
        self._layer_panel = Layer_Panel(self)
        self._layer_panel.activeNodeChanged.connect(self._on_active_node_changed)
        self._layer_panel.maskEditToggled.connect(self._on_mask_edit_toggled)
        self._layer_panel.lockedLayerEditRejected.connect(self._notify_layer_locked)
        # FIX 3: same right-hand column as ``_symmetry_dock`` above. This
        # panel's own content-derived hint (187 px) is already under the cap
        # (see _WORKFLOW_DOCK_MIN_WIDTH_PX), so it is deliberately left
        # untouched -- forcing it up to the cap would only WIDEN its floor.
        self._layer_dock = QDockWidget(self)
        self._layer_dock.setWidget(self._layer_panel)
        self._frame_dock(self._layer_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._layer_dock)

        # Phase-5 animation UI (REQ-P5-UI-001..015): a bottom dock holds the
        # playback transport above the frame strip; the onion + tag panels tabify
        # with the right docks. The QTimer lives in Playback_Controls (ui/ only); every
        # frame/tag edit is one FrameCommand; scrub/playback/onion
        # are non-undoable view state. The per-frame composite cache +
        # FU-19 deferred switch live in CanvasScene (ADR-0011); this shell wires
        # the panels to the active tab's scene/document/undo-stack.
        self._active_frame = 0
        self._timeline_panel = Timeline_Panel(self)
        self._timeline_panel.frameSelected.connect(self._on_frame_selected)
        self._timeline_panel.frameScrubbed.connect(self._on_frame_scrubbed)
        # Grid cell surface (REQ-P5-UI-023, BF-G1): a cell selection reaches the
        # layer panel through the sibling seam ``Layer_Panel.select_layer``.
        self._timeline_panel.layerSelected.connect(self._layer_panel.select_layer)
        # D-22: the grid's Ctrl+right-click removal on the document's last
        # remaining frame is inert by invariant, so it explains itself in the
        # status bar instead of asking a Yes/No question whose answer cannot
        # change the outcome. ``Timeline_Panel`` exposes no public seam for its
        # grid child (kept as an internal cell surface), so this reaches the
        # real child instance the same way ``findChildren(QDockWidget)`` already
        # does elsewhere in this shell, rather than duplicating the grid's own
        # last-frame test here.
        timeline_grid = self._timeline_panel.findChild(Timeline_Grid_View)
        if timeline_grid is not None:
            timeline_grid.lastFrameRemovalRefused.connect(
                self._notify_last_frame_removal_refused
            )
        self._playback_controls = Playback_Controls(self)
        self._playback_controls.frameAdvanced.connect(self._on_frame_advanced)
        self._playback_controls.playbackActiveChanged.connect(self._on_playback_active)
        # Non-blocking cold-frame pre-warm indicator (D1): shown in the status bar
        # while cold frames flatten off the GUI thread; Cancel maps to Stop.
        self._prewarm_indicator = Prewarm_Indicator(self)
        self._prewarm_indicator.cancelRequested.connect(self._playback_controls.stop)
        self.statusBar().addPermanentWidget(self._prewarm_indicator)
        timeline_container = QWidget(self)
        timeline_layout = QVBoxLayout(timeline_container)
        timeline_layout.setContentsMargins(0, 0, 0, 0)
        # P2 (REQ-VI-UI-011): the empty strip right of the transport controls
        # carries the faint pattern; the controls keep their own size, the
        # pattern area takes what is left and never paints under them.
        transport_row = QHBoxLayout()
        transport_row.setContentsMargins(0, 0, 0, 0)
        transport_row.addWidget(self._playback_controls)
        self._transport_pattern = Pattern_Area_Widget(timeline_container)
        transport_row.addWidget(self._transport_pattern, 1)
        timeline_layout.addLayout(transport_row)
        timeline_layout.addWidget(self._timeline_panel, 1)
        self._timeline_dock = QDockWidget(self)
        self._timeline_dock.setWidget(timeline_container)
        self._frame_dock(self._timeline_dock)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._timeline_dock)

        self._onion_controls = Onion_Skin_Controls(self)
        self._onion_controls.settingsChanged.connect(self._on_onion_settings)
        self._onion_dock = self._add_workflow_dock(self._onion_controls)

        self._frame_tags_panel = Frame_Tags_Panel(self)
        self._frame_tags_panel.playTagRequested.connect(self._on_play_tag)
        self._tags_dock = self._add_workflow_dock(self._frame_tags_panel)

        # Phase-3 palette-workflow surfaces (REQ-P3-UI-001/-002/-007..-013).
        # Each binds to its logic module and pushes one QUndoCommand per mutation.
        self._palette_editor = Palette_Editor_Panel(self)
        self._palette_editor.colorSelected.connect(self._on_palette_selected_rgba)
        self._editor_dock = self._add_workflow_dock(self._palette_editor)

        self._constraint_panel = Palette_Constraint_Panel(self)
        self._constraint_panel.constraintRequested.connect(self._on_constrain)
        self._constraint_dock = self._add_workflow_dock(self._constraint_panel)

        self._ramp_picker = Shade_Ramp_Picker(self)
        self._ramp_picker.colorPicked.connect(self._on_ramp_picked)
        self._ramp_picker.rampAddRequested.connect(self._on_ramp_added)
        self._ramp_dock = self._add_workflow_dock(self._ramp_picker)

        self._cycling_panel = Colour_Cycling_Panel(self)
        self._cycling_panel.previewColors.connect(self._on_cycle_preview)
        self._cycling_panel.applyRequested.connect(self._on_cycle_apply)
        self._cycling_dock = self._add_workflow_dock(self._cycling_panel)

        self._analytics_view = Palette_Analytics_View(self)
        self._analytics_view.set_document_provider(self.active_document)
        self._analytics_dock = self._add_workflow_dock(self._analytics_view)
        # Lazy analytics: the full-buffer scan is deferred while this dock is
        # hidden and computed when it becomes visible. visibilityChanged is the
        # robust Qt signal for a tabified dock's real visibility (PERF fix).
        self._analytics_dock.visibilityChanged.connect(
            self._analytics_view.on_dock_visibility_changed
        )

        # Phase-6 tilemap surfaces (REQ-P6-UI-001..013): the tileset editor +
        # tilemap layer panel dock on the right (tabified with the palette); the
        # tilemap canvas is a bottom dock rendering the active tilemap through the
        # frozen render_region seam. Active tileset / tilemap are per-tab view
        # state, rebound on document open + tab switch (state isolation).
        self._active_tileset: Optional[Tileset] = None
        self._active_tilemap: Optional[Tilemap] = None
        self._tileset_editor = Tileset_Editor_Panel(self)
        self._tileset_editor.activeTileChanged.connect(self._on_tileset_tile_changed)
        self._tileset_dock = self._add_workflow_dock(self._tileset_editor)

        self._tilemap_layer_panel = Tilemap_Layer_Panel(self)
        self._tilemap_layer_panel.activeLayerChanged.connect(
            self._on_tilemap_layer_changed
        )
        self._tilemap_layer_panel.autotileToggled.connect(self._on_autotile_toggled)
        self._tilemap_layer_dock = self._add_workflow_dock(self._tilemap_layer_panel)

        self._tilemap_canvas = Tilemap_Canvas(parent=self)
        self._tilemap_canvas.set_gesture_guard(self._guard)
        self._tilemap_canvas.autotileChanged.connect(
            self._tilemap_layer_panel.set_autotile_checked
        )
        self._tilemap_canvas.noTilesetBoundRejected.connect(
            self._notify_no_tileset_bound
        )
        self._tilemap_canvas.noActiveBrushRejected.connect(self._notify_no_active_brush)
        self._tilemap_dock = QDockWidget(self)
        self._tilemap_dock.setWidget(self._tilemap_canvas)
        self._frame_dock(self._tilemap_dock)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._tilemap_dock)

        # Marquee S3/S4 colour hub: a persisted Favourites model + the cursor-
        # anchored hub, wired into each view's Phase-1 right-click seam. A pick
        # always applies to the active colour (tool state, leg 1, never
        # refused). Amended: the premise
        # that a pick "never touches the undo stack" is RETIRED — a COMPLETED
        # pick also runs the active tool at the hub's anchor pixel as one
        # undoable command (REQ-P3-UI-006 leg 2), via
        # ``_on_hub_color_committed`` below.
        self._favourites = self._load_favourites()
        self._colour_hub = Colour_Hub_Menu(self)
        self._colour_hub.set_favourites_model(self._favourites)
        self._colour_hub.colorApplied.connect(self._on_hub_color_applied)
        self._colour_hub.colorCommitted.connect(self._on_hub_color_committed)
        self._colour_hub.favouritesChanged.connect(self._save_favourites)
        # (REQ-IS-UI-008/-012): the tilemap canvas shares the same
        # Favourites model — a plain wheel notch / an unmodified middle click
        # there still travels the app-wide active colour, even though the
        # tilemap paints tiles rather than pixels.
        self._tilemap_canvas.set_favourites_model(self._favourites)
        self._tilemap_canvas.colorPicked.connect(self._on_color_picked)

        # Copy-mode status hint for a live floating move (REQ-P2-UI-032/-036,
        # NFR-8): tr()-wrapped, shown only while a float is active. A11y: the
        # commit/cancel actions are keyboard-reachable on the focused canvas
        # (Enter/Escape); this label announces the state via its accessible name.
        self._float_hint = QLabel(self)
        self._float_hint.setVisible(False)
        self.statusBar().addPermanentWidget(self._float_hint)

        # Phase-7 export (REQ-P7-UI-001..013): a window-owned Export_Controller runs
        # the Qt-free logic/export + data/export_io engine off the GUI thread with
        # progress/cancel (UI-010); its worker continues past a failing target
        # (continue-on-failure, UI-005/-008). Export is read-only — no QUndoCommand
        # (UI-009). Its deterministic teardown is folded into shutdown_prewarm so no
        # worker/carrier survives GC (the Phase-5 xdist-segfault guard, D2/D4). This
        # window is the single place that surfaces a run's result (a QMessageBox on
        # failure); the batch panel reflects per-row progress from the same signals.
        self._export_controller = Export_Controller(self)
        self._export_controller.progress.connect(self._on_export_progress)
        self._export_controller.targetSucceeded.connect(self._on_export_target_ok)
        self._export_controller.targetFailed.connect(self._on_export_target_failed)
        self._export_controller.batchFinished.connect(self._on_export_finished)
        self._export_controller.busyChanged.connect(self._on_export_busy)
        self._export_run_failures: List[str] = []
        self._export_run_ok = 0
        # The export dialog's opt-in answer, carried back by
        # run_export_dialog and consumed only on the completion handlers below —
        # export runs off-thread, so success is known only there, never at
        # submission (REQ-P11-UI-014's negative: an un-opted-in export must leave
        # the catalog/store/revision history unchanged).
        self._pending_export_registration: Optional[Export_Registration_Request] = None
        # WIRE follow-up: the target directory chosen by
        # _on_import_project_bundle, consumed exactly once by
        # _on_project_bundle_imported to title the new tab — the session's
        # own projectBundleImported signal carries only (document, catalog),
        # never the path the caller supplied it.
        self._pending_bundle_import_dir: Optional[Path] = None
        #: The list the bundle import in progress fills with the groups whose
        #: mask it left out; read only when that import succeeds.
        self._pending_bundle_removed_masks: List[str] = []
        self._batch_export_panel = Batch_Export_Panel(self)
        self._batch_export_panel.set_context(
            self._export_controller, self.active_document
        )
        self._batch_dock = self._add_workflow_dock(self._batch_export_panel)

        # Phase-8 automation (REQ-P8-UI-001..011): a window-owned
        # Automation_Controller runs the Qt-free scripting/macro/procgen/batch
        # engine off the GUI thread with cancel + result marshalling (UI-011); the
        # worker leaves the document unmutated and hands back one unapplied
        # reversible command, which THIS window pushes onto the active tab's undo
        # stack as one AutomationCommand — so every automation EDIT is one undoable
        # step and the observable mutation is strictly GUI-thread (UI-009). Its
        # deterministic teardown is folded into shutdown_prewarm so no worker /
        # carrier survives GC (the Phase-5 xdist-segfault guard). Recording,
        # plugin-enable/disable and selection are view state and push no command
        # No eval/exec is ever performed in ui/ — the panels emit inert DSL
        # ops that the trusted logic dispatcher validates against its allow-list.
        self._automation_controller = Automation_Controller(self)
        self._automation_controller.set_gesture_guard(self._guard)
        self._automation_controller.resultReady.connect(self._on_automation_result)
        self._automation_controller.failed.connect(self._on_automation_failed)
        self._automation_controller.busyChanged.connect(self._on_automation_busy)
        #: The DSL ops of the in-flight automation run (recorded into a macro on
        #: success if recording is active); ``None`` for a macro replay (a replay
        #: is not itself re-recorded).
        self._pending_automation_ops: Optional[List[Op]] = None
        self._pending_automation_label = ""
        #: The drawing the run or replay in flight was started on; ``None``
        #: when no run was noted (REQ-P1-UI-027).
        self._automation_document: Optional[Document] = None
        #: True while an in-session timelapse playback holds the active tab's
        #: canvas + the shared undo/redo actions read-only (REQ-P9-UI-016);
        #: see ``_on_timelapse_playback_lock_changed``.
        self._playback_locked = False

        self._macro_controls = Macro_Controls(self)
        self._macro_controls.replayRequested.connect(self._on_replay_requested)
        # Reachable Cancel affordance (C-07): relayed straight to the controller's
        # cooperative cancel; the button itself is enabled only while busy.
        self._macro_controls.cancelRequested.connect(self._automation_controller.cancel)
        self._macro_dock = self._add_workflow_dock(self._macro_controls)
        self._script_runner_panel = Script_Runner_Panel(self)
        self._script_runner_panel.automationRequested.connect(self._run_automation_ops)
        self._script_dock = self._add_workflow_dock(self._script_runner_panel)
        self._plugin_manager_panel = Plugin_Manager_Panel(self)
        self._plugin_dock = self._add_workflow_dock(self._plugin_manager_panel)
        self._batch_recolour_panel = Batch_Recolour_Panel(self)
        self._batch_recolour_panel.automationRequested.connect(self._run_automation_ops)
        self._batch_recolour_dock = self._add_workflow_dock(self._batch_recolour_panel)
        self._procgen_panel = Procgen_Panel(self)
        self._procgen_panel.automationRequested.connect(self._run_automation_ops)
        self._procgen_dock = self._add_workflow_dock(self._procgen_panel)

        # Phase-14 AI assistant (REQ-P14-UI-001..004): a window-owned
        # Assistant_Controller runs the Qt-free agentic loop (logic.assistant.run_turn)
        # off the GUI thread (network + dispatch), marshalling the tiered-safety
        # confirmation to the GUI thread and leaving the live document byte-identical;
        # THIS window pushes the turn's commands onto the active tab's undo stack as
        # one AssistantCommand (the observable mutation is strictly GUI-thread, UI-004).
        # The dock drives the loop through an injected data/llm backend built from the
        # persisted, provider-agnostic config — ui/ never names a provider or holds a
        # key (REQ-P14-DATA-007). Deterministic teardown is folded into
        # shutdown_prewarm so no worker / carrier survives GC (the xdist-segfault
        # guard). No eval/exec: model output is data mapped onto the trusted dispatch.
        self._assistant_controller = Assistant_Controller(self)
        self._assistant_controller.set_gesture_guard(self._guard)
        self._assistant_dock_widget = Assistant_Dock(
            self._assistant_controller,
            self.active_document,
            self._assistant_backend,
            self,
        )
        self._assistant_dock_widget.editsReady.connect(self._on_assistant_edits)
        # FIX 4 (2026-08-24 field defect, runtime width-drift hunt). Same right-
        # hand tab group as ``_preview_dock`` above, same bypass of the
        # ``_add_workflow_dock`` choke point (this dock is built by
        # ``Assistant_Dock`` itself, never handed to that helper). Its transcript
        # ``QTextEdit`` wraps normal text so today's ``minimumSizeHint()`` (160 px)
        # already sits under the floor -- but a long unbroken token (a URL, a
        # stack trace, an unwrapped code line) in a chat reply can widen it after
        # the dock is already built, and this group's floor is the maximum over
        # every member the same way ``_preview_dock``'s was. Capping the inner
        # content widget defensively closes that path before it is ever
        # observed, exactly like ``_preview_window`` above.
        self._frame_dock(self._assistant_dock_widget)
        assistant_panel = dock_content(self._assistant_dock_widget)
        assert assistant_panel is not None
        assistant_panel.setMinimumWidth(_WORKFLOW_DOCK_MIN_WIDTH_PX)
        self.addDockWidget(
            Qt.DockWidgetArea.RightDockWidgetArea, self._assistant_dock_widget
        )
        self.tabifyDockWidget(self._palette_dock, self._assistant_dock_widget)
        # Disable each automation control while a run is in flight (busyChanged).
        for panel in (
            self._macro_controls,
            self._script_runner_panel,
            self._batch_recolour_panel,
            self._procgen_panel,
        ):
            self._automation_controller.busyChanged.connect(panel.set_busy)
            # D-06: live per-target progress on the same four panels' bars.
            self._automation_controller.targetProgress.connect(
                panel.set_target_progress
            )

        # Phase-10 Slice A cloud (REQ-P10-UI-001..008): a window-owned
        # Cloud_Controller runs the Qt-free data/cloud port (put/get/list/autosave)
        # off the GUI thread with cancel + result marshalling (UI-005); the worker
        # constructs no Qt object off-thread and hands back a Qt-free result (a
        # CloudVersion / bytes / version tuple / a defensively-decoded Document),
        # which THIS window consumes on the GUI thread. Its deterministic teardown
        # is folded into shutdown_prewarm so no worker / carrier survives GC (the
        # Phase-5/6/9 xdist-segfault guard). Cloud/sync is session state and pushes
        # NO QUndoCommand (PL10-D13; ui/commands.py untouched). The Cloud_Session is
        # the provider-agnostic connect/disconnect seam (UI-004) — ui/ never sees a
        # provider type or token (DATA-007/-008). No eval/exec: the open path decodes
        # untrusted bytes through the shipped defensive PIO-1 path (DATA-006).
        self._cloud_controller = Cloud_Controller(self)
        self._cloud_controller.operationSucceeded.connect(self._on_cloud_succeeded)
        self._cloud_controller.operationFailed.connect(self._on_cloud_failed)
        self._cloud_session = Cloud_Session(parent=self)
        self._cloud_session.connectionChanged.connect(self._on_cloud_connection_changed)
        #: The cloud project id last saved to / opened from (drives version browse).
        self._cloud_project_id: Optional[str] = None
        #: D-13: the most recently fetched remote version list (cached from the last
        #: "open_list"/"versions"/"save" result) — feeds the read-only
        #: ``compute_sync_state`` for the Cloud menu status line and the version
        #: browser, without a network round trip on every tab switch.
        self._cloud_last_versions: tuple = ()
        #: D-13: the version id of a restore/recover in flight, consumed once the
        #: reconstructed document lands in its new tab (see ``_on_cloud_succeeded``).
        self._pending_restore_version_id: Optional[str] = None
        #: The list the restore/recover job in flight fills with the groups whose
        #: mask it left out; a new one per operation, read only on its success.
        self._pending_cloud_removed_masks: List[str] = []
        # Autosave timer (UI-003 support): every AUTOSAVE_INTERVAL_MS it asks the
        # PURE logic.autosave.should_autosave policy (elapsed as an INPUT, no clock
        # read here) whether to write the working document to the port's recovery
        # slot. The slot is distinct from explicit version history, so an autosave
        # never clobbers the last explicit save (DATA-004). Stopped in teardown so
        # no tick fires after the controller is shut down.
        self._autosave_elapsed_ms = 0
        self._autosave_last_marker = 0
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setInterval(AUTOSAVE_INTERVAL_MS)
        self._autosave_timer.timeout.connect(self._on_autosave_tick)
        self._autosave_timer.start()

        # Phase-10 Slice B collaboration (REQ-P10-UI-009/-010/-011): shared projects
        # + comments + presence, driven by a provider-agnostic Collaboration_Session
        # over the Qt-free data/cloud SharedProjectAdapter (composed in-memory over the
        # loopback FakeCloudAdapter). Every Slice-B op is a PURELY SYNCHRONOUS in-memory
        # call — no network, no I/O — so NO off-GUI-thread worker / timer / poller is
        # introduced (the real sync backend + live push is Slice C, out of scope); the
        # session owns nothing to tear down beyond ordinary Qt parent ownership, so
        # shutdown_prewarm is unchanged. Collaboration is session state and pushes NO
        # QUndoCommand (PL10-D13; ui/commands.py untouched). Payloads are validated by
        # the pure logic/cloud_validation layer inside the adapter (Article VII); no
        # eval/exec. Presence shows WHO is present (UI-011) — NOT live cursors (UI-013,
        # Slice C). The three panels dock alongside the existing workflow docks.
        self._collab_session = Collaboration_Session(parent=self)
        self._shared_projects_panel = Shared_Projects_Panel(self)
        self._shared_projects_panel.set_session(self._collab_session)
        self._shared_dock = self._add_workflow_dock(self._shared_projects_panel)
        self._comments_panel = Comments_Panel(self)
        self._comments_panel.set_session(self._collab_session)
        self._comments_dock = self._add_workflow_dock(self._comments_panel)
        self._presence_panel = Presence_Panel(self)
        self._presence_panel.set_session(self._collab_session)
        self._presence_dock = self._add_workflow_dock(self._presence_panel)

        # Phase-10 Slice C real-time + branching (REQ-P10-UI-012/-013). The
        # Realtime_Session owns an OFF-GUI-THREAD worker (data/cloud TransportPort over
        # the loopback in CI, WebSocket out of CI) that polls/writes the relay; it hands
        # inbound framed bytes back over a queued signal and THIS session decodes +
        # applies them onto the live Document ON THE GUI THREAD (apply_remote is
        # dirty-region scoped — the Article VI re-entry the rendering/performance
        # layer profiles). Its worker has
        # an idempotent, event-loop-free shutdown (shutdown()) wired FIRST into
        # shutdown_prewarm so no worker thread / socket survives into GC (the recurring
        # PySide6 cross-thread xdist segfault — the highest-risk teardown this slice).
        # Real-time is session state and pushes NO QUndoCommand (PL10-D13). ui/ never
        # sees a provider type or token (DATA-007/-008). No eval/exec: inbound frames
        # are decoded/validated by the pure logic/sync_protocol layer (Article VII).
        self._realtime_session = Realtime_Session(parent=self)
        self._realtime_session.remoteUpdateApplied.connect(
            self._on_remote_update_applied
        )
        self._realtime_session.presenceReceived.connect(self._on_presence_received)
        self._realtime_session.connectionChanged.connect(
            self._on_realtime_connection_changed
        )
        self._realtime_session.errorOccurred.connect(self._on_realtime_error)
        #: Live-cursor overlays are per-tab (attached in _create_tab_aids); toggled on
        #: connect. The local member id broadcast with presence (never a token).
        self._realtime_member_id = ""

        # Branching (REQ-P10-UI-012): a git-like branch/switch/merge session over the
        # pure logic/realtime_apply model (conflict-free merge; no manual conflict UI).
        # Branching is session state and pushes NO QUndoCommand (PL10-D13). The merged /
        # switched/merged Document is loaded into the active tab by the slot below.
        self._branching_session = Branching_Session(parent=self)
        # What each project file holds, kept for the file and not for a tab.
        self._saved_files: List[_SavedFile] = []
        # Feature branch name -> mark of its line, in the session held now.
        self._branch_lines: Dict[str, object] = {}
        self._branching_session.documentSwitched.connect(
            self._on_branch_document_switched
        )
        self._branching_panel = Branching_Panel(self)
        self._branching_panel.set_session(self._branching_session)
        self._branching_panel.set_gesture_guard(self._guard)
        self._branching_dock = self._add_workflow_dock(self._branching_panel)
        # REQ-P10-UI-014/-025/-026: the open-diff affordance names a branch;
        # this window supplies the active tab's live Document to `supervise` (only
        # `ui/` holds it) and builds/shows the modeless
        # `Branch_Diff_Dialog`.
        self._last_supervision: Optional[SupervisionResult] = None
        self._branch_diff_dialog: Optional[Branch_Diff_Dialog] = None
        self._branching_panel.openDiffRequested.connect(self._on_open_diff_requested)

        # Phase-11's asset library (REQ-P11-UI-001/-002/-003): browse the
        # catalog, tag assets, and search/filter — three docked panels bound to one
        # Asset_Library_Session that holds the shared AssetCatalog, LOADED FROM DISK
        # at bind time and persisted on every mutation (REQ-P11-DATA-008), and the
        # shared undo stack the tag QUndoCommands push onto (PL11-D3). Every
        # library op (enumerate, filter, tag) is a SYNCHRONOUS in-memory call over the
        # immutable catalog value — no network, no off-GUI-thread worker / timer /
        # poller (the Slice-B Shared_Projects_Panel precedent), so shutdown_prewarm is
        # unchanged and no worker survives into GC. Only tag add/remove is undoable;
        # adding/removing a catalog entry is library state and pushes NO QUndoCommand.
        # The tag stack joins the undo group so the global Undo/Redo actions reach it.
        # The search panel drives the pure query on the library panel; the library
        # selection drives the tagging panel.
        self._asset_session = Asset_Library_Session(self)
        self._asset_session.bind_root(self._asset_root())
        self._undo_group.addStack(self._asset_session.undo_stack())
        self._asset_library_panel = Asset_Library_Panel(self)
        self._asset_library_panel.set_session(self._asset_session)
        self._asset_tagging_panel = Asset_Tagging_Panel(self)
        self._asset_tagging_panel.set_session(self._asset_session)
        self._asset_search_panel = Asset_Search_Panel(self)
        self._asset_library_panel.assetSelected.connect(
            self._asset_tagging_panel.set_asset
        )
        self._asset_search_panel.queryChanged.connect(
            self._asset_library_panel.set_query
        )
        self._asset_library_dock = self._add_workflow_dock(self._asset_library_panel)
        self._asset_search_dock = self._add_workflow_dock(self._asset_search_panel)
        self._asset_tagging_dock = self._add_workflow_dock(self._asset_tagging_panel)

        # Phase-11's dependency-graph view + passive break surface
        # (REQ-P11-UI-005/-006): visualise depends-on / dependents for the whole
        # catalog or the selected asset, and flag broken references passively. It
        # binds to the SAME Asset_Library_Session (single source of catalog + graph)
        # and follows the library selection. Every query is a pure, cycle-safe,
        # microsecond-fast in-memory call over the immutable graph value — SYNCHRONOUS
        # on the GUI thread, no worker / timer / poller, so
        # shutdown_prewarm is unchanged and nothing survives into GC.
        self._dependency_graph_view = Dependency_Graph_View(self)
        self._dependency_graph_view.set_session(self._asset_session)
        self._asset_library_panel.assetSelected.connect(
            self._dependency_graph_view.set_asset
        )
        # Per REQ-P11-LOGIC-010, REQ-P11-UI-018: give
        # show_edges its first production caller. The session derives no
        # edge itself and never calls set_graph or imports the view (see
        # Asset_Library_Session's own docstring) — show_edges alone decides
        # whether the accumulated edge set it receives is accepted or
        # passively rejected as cyclic.
        self._asset_session.edgesDerived.connect(self._dependency_graph_view.show_edges)
        # WIRE follow-up: a bundle import reconstructs a NEW
        # project (never merged into this session's open library); the window is what
        # opens it
        # into a tab.
        self._asset_session.projectBundleImported.connect(
            self._on_project_bundle_imported
        )
        self._dependency_dock = self._add_workflow_dock(self._dependency_graph_view)

        # Phase-11's version browser + cross-project reuse
        # (REQ-P11-UI-004/-007): browse an asset's revisions and restore one
        # append-only; reference a shared asset into a project without copying its
        # bytes. Both bind to the SAME Asset_Library_Session (single source of the
        # catalog) and follow the library selection. The append-only revision store
        # and the shared content-addressable store are Qt-free data/ objects held here
        # and shared so bytes are stored ONCE (a reference adds no blob): the version
        # browser records/fetches through the revision store (CAS-backed), and the
        # reuse panel only has()-checks the CAS on a reference — it never put()s, so
        # the CAS blob count is unchanged (reference-not-copy). Every op is a
        # SYNCHRONOUS CAS/in-memory call — no worker / timer / poller, so
        # shutdown_prewarm is unchanged and nothing survives into GC.
        self._asset_content_store = default_content_store(self._asset_root())
        self._asset_revision_store = AssetRevisionStore(self._asset_content_store)
        # Adopt persisted revision history before any
        # consumer reads it
        self._asset_revision_store.bind_root(self._asset_root())
        # Bind both stores to the session so
        # register_active_document / register_selection / register_export_artifact
        # stop failing _require_ingress_ready on their first call. Neither
        # store is constructed here — both already exist on the two lines above
        # (ADR-0051's injected-root rule; the session never re-resolves a root).
        self._asset_session.bind_content_store(self._asset_content_store)
        self._asset_session.bind_revision_store(self._asset_revision_store)
        self._asset_version_browser = Asset_Version_Browser(self)
        self._asset_version_browser.set_session(self._asset_session)
        self._asset_version_browser.set_store(self._asset_revision_store)
        self._asset_library_panel.assetSelected.connect(
            self._asset_version_browser.set_asset
        )
        self._version_browser_dock = self._add_workflow_dock(
            self._asset_version_browser
        )
        self._asset_reuse_panel = Asset_Reuse_Panel(self)
        self._asset_reuse_panel.set_session(self._asset_session)
        self._asset_reuse_panel.set_content_store(self._asset_content_store)
        self._reuse_dock = self._add_workflow_dock(self._asset_reuse_panel)

        self._build_actions()
        self._build_toolbar()
        self._build_menu()
        self._init_visual_aids()

        # Register the cross-OS UI-font fallback chain once, before any widget
        # paints, so a single-OS family (Segoe UI / .AppleSystemUIFont / …) never
        # yields .notdef boxes on another OS (REQ-P13-UI-001).
        apply_font_fallbacks()
        # The bundled pixel typeface (REQ-VI-UI-013): register it, keep the
        # platform's own font for "Use system font", and apply the chosen font
        # AFTER the style sheet -- the first style sheet makes Qt put the
        # platform's per-class fonts (item views, menus, ...) back, which would
        # draw those widgets in the platform font (see ui/app_font.py).
        apply_theme(self._app, self._theme, self._style)
        ensure_interface_font(self._app, self._appearance.use_system_font)
        self.useSystemFontChanged.connect(self._on_use_system_font_changed)
        # The family chains follow the interface language (REQ-L10N-UI-009..012);
        # connected before the first install so the start-up language is chained.
        self._language_manager.languageChanged.connect(self._on_language_chains)
        # Connected before the first install too, so docks built before the
        # start-up language was installed are named in it.
        self._language_manager.languageChanged.connect(self._on_language_dock_buttons)
        self._language_manager.install_from_locale()
        # Fields the panels built above took the manager's initial formatting
        # locale; give them the installed language's (REQ-L10N-UI-015). Direct
        # call, not a languageChanged slot: a live switch leaves them as built.
        self._apply_formatting_locale_to_spin_boxes()

        self.new_document()
        self._retranslate()
        # After the last action is made.
        self._guard.watch_window(self)

        # Offer autosave recovery once the event loop is running (UI-003). Deferred
        # via a zero-timer so it never blocks construction (a modal dialog in
        # __init__ would stall headless tests); it is a no-op when disconnected /
        # nothing to recover, so a fresh in-memory session simply skips it.
        QTimer.singleShot(0, self._maybe_prompt_recovery)

    # -- actions / toolbar / menu ----------------------------------------

    def _build_actions(self) -> None:
        # Home-row single-key tool shortcuts (REQ-IS-UI-001). A bijection onto the
        # eleven shipped tool_ids; the Shift-modified forms live alongside the
        # bare keys here (picker/ellipse/dither/lasso-wand) rather than as a
        # separate action, since each is a distinct tool_id, not a toggle.
        # Displaces the old Aseprite-style set (B/E/G/L/I/R/O/M/Q/W/D); those
        # seven freed letters (B G I L M O R) are bound to nothing (REQ-IS-UI-002).
        tool_shortcuts = {
            PencilTool.tool_id: "A",
            PickerTool.tool_id: "Shift+A",
            EraserTool.tool_id: "Q",
            RectangleTool.tool_id: "S",
            LineTool.tool_id: "W",
            EllipseTool.tool_id: "Shift+W",
            RectSelectTool.tool_id: "D",
            FloodFillTool.tool_id: "F",
            DitherTool.tool_id: "Shift+F",
            LassoTool.tool_id: "E",
            MagicWandTool.tool_id: "Shift+E",
        }
        self._tool_action_group = QActionGroup(self)
        self._tool_action_group.setExclusive(True)
        self._tool_actions: dict[str, QAction] = {}
        for tool_id in self._tools:
            action = QAction(self)
            action.setCheckable(True)
            action.setData(tool_id)
            key = tool_shortcuts.get(tool_id)
            if key:
                action.setShortcut(QKeySequence(key))
            action.triggered.connect(self._on_tool_action)
            self._tool_action_group.addAction(action)
            self._tool_actions[tool_id] = action
        self._tool_actions[self._active_tool_id].setChecked(True)
        # Mount the eleven glyphs (REQ-IS-UI-027, UI half). Text and
        # accessible name are untouched here and set/retranslated separately
        # (see the labels loop in _retranslate) -- an icon must never displace
        # either (Article V.1). Re-tinted on every theme switch by
        # _apply_tool_icons, called once more below and again from set_theme.
        self._apply_tool_icons()

        # The window's own actions, so that each asks the gesture guard: the
        # group's own would undo inside Qt, past every check.
        self._undo_action = QAction(self.tr("&Undo"), self)
        self._undo_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_Z)
        self._undo_action.triggered.connect(self._on_undo)
        self._redo_action = QAction(self.tr("&Redo"), self)
        self._redo_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_Y)
        self._redo_action.triggered.connect(self._on_redo)
        for signal in (
            self._undo_group.canUndoChanged,
            self._undo_group.canRedoChanged,
            self._undo_group.activeStackChanged,
            self._undo_group.indexChanged,
        ):
            signal.connect(self._refresh_undo_redo_enabled)
        self._refresh_undo_redo_enabled()
        # The text is the translated prefix and the command's own text,
        # re-set on every command-text change and on a language change.
        self._undo_group.undoTextChanged.connect(self._retranslate_undo_redo)
        self._undo_group.redoTextChanged.connect(self._retranslate_undo_redo)
        self._checkpoints_action = QAction(self)
        self._checkpoints_action.setEnabled(False)
        self._checkpoints_action.triggered.connect(self._show_checkpoints)

        self._new_action = QAction(self)
        self._new_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_N)
        self._new_action.triggered.connect(self._on_new)
        self._open_action = QAction(self)
        self._open_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_O)
        self._open_action.triggered.connect(self._on_open)
        self._save_action = QAction(self)
        self._save_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_S)
        self._save_action.triggered.connect(self._on_save)
        self._save_as_action = QAction(self)
        self._save_as_action.triggered.connect(self._on_save_as)
        self._close_action = QAction(self)
        self._close_action.triggered.connect(
            lambda: self.close_document(self._tab_widget.currentIndex())
        )
        # Export action (REQ-P7-UI-001): opens the export dialog. Ctrl+Shift+E is
        # a distinct QKeySequence from the tool shortcuts Shift+E (magic wand) and
        # Shift+A (colour picker), so it does not shadow either (REQ-IS-UI-001).
        self._export_action = QAction(self)
        self._export_action.setShortcut(
            Qt.Modifier.CTRL | Qt.Modifier.SHIFT | Qt.Key.Key_E
        )
        self._export_action.triggered.connect(self._on_export)

        # Phase-10 Slice A cloud actions (REQ-P10-UI-001..004). Every cloud op runs
        # off the GUI thread via the Cloud_Controller; connect/disconnect drives the
        # provider-agnostic Cloud_Session (no provider named, no token in ui/).
        self._cloud_connect_action = QAction(self)
        self._cloud_connect_action.triggered.connect(self._on_cloud_connect)
        self._cloud_disconnect_action = QAction(self)
        self._cloud_disconnect_action.setEnabled(False)
        self._cloud_disconnect_action.triggered.connect(self._on_cloud_disconnect)
        # Save/open/version-browse are gated on a live connection (disabled until
        # connect; _on_cloud_connection_changed toggles them).
        self._cloud_save_action = QAction(self)
        self._cloud_save_action.setEnabled(False)
        self._cloud_save_action.triggered.connect(self._on_cloud_save)
        self._cloud_open_action = QAction(self)
        self._cloud_open_action.setEnabled(False)
        self._cloud_open_action.triggered.connect(self._on_cloud_open)
        self._cloud_versions_action = QAction(self)
        self._cloud_versions_action.setEnabled(False)
        self._cloud_versions_action.triggered.connect(self._on_cloud_versions)
        # D-13: a disabled, non-actionable status entry surfacing the active tab's
        # ``compute_sync_state`` (read-only, Qt-free) — never computed here, only
        # displayed. Its accessible name doubles as the a11y label since a disabled
        # QAction still exposes its text through the menu's accessibility tree.
        self._cloud_status_action = QAction(self)
        self._cloud_status_action.setEnabled(False)
        # Phase-10 Slice C: real-time connect/disconnect + a live-cursor overlay toggle.
        # Connect joins the active document's real-time relay; disconnect leaves it
        # (reconnectable). The overlay toggle is checkable, per-tab visibility.
        self._realtime_connect_action = QAction(self)
        self._realtime_connect_action.triggered.connect(self._on_realtime_connect)
        self._realtime_disconnect_action = QAction(self)
        self._realtime_disconnect_action.setEnabled(False)
        self._realtime_disconnect_action.triggered.connect(self._on_realtime_disconnect)
        self._live_cursors_action = QAction(self)
        self._live_cursors_action.setCheckable(True)
        self._live_cursors_action.toggled.connect(self._on_live_cursors_toggled)

        # Per REQ-P11-UI-017: the two registration command
        # entries shipped as unreachable methods on Asset_Library_Session.
        # Enablement is refreshed by _refresh_registration_actions_ui, not set
        # here (both start disabled until a document is open).
        self._register_active_document_action = QAction(self)
        self._register_active_document_action.setEnabled(False)
        self._register_active_document_action.triggered.connect(
            self._on_register_active_document
        )
        self._register_selection_action = QAction(self)
        self._register_selection_action.setEnabled(False)
        self._register_selection_action.triggered.connect(self._on_register_selection)

        # WIRE follow-up: the
        # four import/export commands shipped as unreachable methods on
        # Asset_Library_Session. Two separately-labelled command PAIRS —
        # library artifact (import/export) and project bundle
        # (export/import) — never sharing a menu entry or a dialog filter
        # (the session methods themselves own the filter strings). The two
        # import actions need only the already-bound library session (bound
        # at construction, above _build_actions in __init__) so they start
        # enabled; the two export actions are refreshed by
        # _refresh_ingress_actions_ui, mirroring _refresh_registration_actions_ui's
        # active_tab()-driven idiom.
        self._import_library_artifact_action = QAction(self)
        self._import_library_artifact_action.triggered.connect(
            self._on_import_library_artifact
        )
        self._export_library_artifact_action = QAction(self)
        self._export_library_artifact_action.setEnabled(False)
        self._export_library_artifact_action.triggered.connect(
            self._on_export_library_artifact
        )
        self._export_project_bundle_action = QAction(self)
        self._export_project_bundle_action.setEnabled(False)
        self._export_project_bundle_action.triggered.connect(
            self._on_export_project_bundle
        )
        self._import_project_bundle_action = QAction(self)
        self._import_project_bundle_action.triggered.connect(
            self._on_import_project_bundle
        )

        self._zoom_in_action = QAction(self)
        self._zoom_in_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_Plus)
        self._zoom_in_action.triggered.connect(self._on_zoom_in)
        self._zoom_out_action = QAction(self)
        self._zoom_out_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_Minus)
        self._zoom_out_action.triggered.connect(self._on_zoom_out)
        self._fit_action = QAction(self)
        self._fit_action.triggered.connect(self._on_fit)
        # REQ-IS-UI-018: a separately reachable action — "fit the document" and
        # "fit what is drawn" are different actions and both belong (a11y,
        # NFR-6: a gesture-only feature is unreachable by keyboard/screen
        # reader). `_fit_action` above stays unchanged.
        self._fit_content_action = QAction(self)
        self._fit_content_action.triggered.connect(self._on_fit_content)
        self._grid_action = QAction(self)
        self._grid_action.setCheckable(True)
        self._grid_action.setChecked(True)
        self._grid_action.toggled.connect(self._on_grid_toggled)
        self._snap_action = QAction(self)
        self._snap_action.setCheckable(True)
        self._snap_action.toggled.connect(self._on_snap_toggled)
        self._aa_off_action = QAction(self)
        self._aa_off_action.setCheckable(True)
        self._aa_off_action.setChecked(True)  # locked on
        self._aa_off_action.toggled.connect(self._on_aa_off_toggled)

        # Shape + drawing-mode toggles (REQ-P2-UI-003, -012, -015).
        self._filled_action = QAction(self)
        self._filled_action.setCheckable(True)
        self._filled_action.setShortcut(QKeySequence("Shift+S"))  # REQ-IS-UI-003
        self._filled_action.toggled.connect(self._on_filled_toggled)
        self._pixel_perfect_action = QAction(self)
        self._pixel_perfect_action.setCheckable(True)
        self._pixel_perfect_action.setShortcut(QKeySequence("Shift+R"))  # REQ-IS-UI-004
        self._pixel_perfect_action.toggled.connect(self._on_pixel_perfect_toggled)
        self._tiled_action = QAction(self)
        self._tiled_action.setCheckable(True)
        self._tiled_action.toggled.connect(self._on_tiled_toggled)

        # Selection-op actions (REQ-P2-UI-008).
        self._select_all_action = QAction(self)
        self._select_all_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_A)
        self._select_all_action.triggered.connect(self._on_select_all)
        self._deselect_action = QAction(self)
        self._deselect_action.setShortcut(
            Qt.Modifier.CTRL | Qt.Modifier.SHIFT | Qt.Key.Key_A
        )
        self._deselect_action.triggered.connect(self._on_deselect)
        self._invert_action = QAction(self)
        self._invert_action.setShortcut(Qt.Modifier.CTRL | Qt.Key.Key_I)
        self._invert_action.triggered.connect(self._on_invert_selection)
        self._clear_action = QAction(self)
        # REQ-IS-UI-005: Shift+Q is added alongside Delete, not substituted for it.
        self._clear_action.setShortcuts(
            [QKeySequence(Qt.Key.Key_Delete), QKeySequence("Shift+Q")]
        )
        self._clear_action.triggered.connect(self._on_clear_selection)

        # Transform + RotSprite actions (REQ-P2-UI-009, -010). Flips get direct
        # accelerators (A11Y-P2-2); Shift+H / Shift+V are free (disjoint from the
        # tool single keys and the Ctrl/Del selection shortcuts).
        self._flip_h_action = QAction(self)
        self._flip_h_action.setShortcut(Qt.Modifier.SHIFT | Qt.Key.Key_H)
        self._flip_h_action.triggered.connect(self._on_flip_horizontal)
        self._flip_v_action = QAction(self)
        self._flip_v_action.setShortcut(Qt.Modifier.SHIFT | Qt.Key.Key_V)
        self._flip_v_action.triggered.connect(self._on_flip_vertical)
        self._rotate_cw_action = QAction(self)
        self._rotate_cw_action.triggered.connect(self._on_rotate_cw)
        self._rotate_ccw_action = QAction(self)
        self._rotate_ccw_action.triggered.connect(self._on_rotate_ccw)
        self._scale_action = QAction(self)
        self._scale_action.triggered.connect(self._on_scale)
        # Canvas Size (F3): resizes the whole document without resampling —
        # distinct from Scale, which resamples the active layer's pixels
        # (REQ-P2-UI-009 / this fix's own scope; see _on_canvas_size).
        self._canvas_size_action = QAction(self)
        self._canvas_size_action.triggered.connect(self._on_canvas_size)
        self._rotsprite_action = QAction(self)
        self._rotsprite_action.triggered.connect(self._on_rotsprite)

        # Magic-wand tolerance control (REQ-P2-UI-006).
        self._tolerance_spin = QSpinBox(self)
        self._tolerance_spin.setLocale(i18n.current_formatting_locale())
        self._tolerance_spin.setRange(0, 255)
        self._tolerance_spin.setValue(self._wand_tool.tolerance)
        self._tolerance_spin.valueChanged.connect(self._on_tolerance_changed)
        self._tolerance_label = QLabel(self)

        # Dither-mode selector for the dither brush (REQ-P3-UI-008).
        self._dither_mode_combo = QComboBox(self)
        self._dither_mode_combo.addItem("", MODE_ORDERED)
        self._dither_mode_combo.addItem("", MODE_FLOYD_STEINBERG)
        self._dither_mode_combo.currentIndexChanged.connect(
            self._on_dither_mode_changed
        )
        self._dither_mode_label = QLabel(self)

        # Palette-workflow menu actions (REQ-P3-UI-007/-010/-013).
        self._extract_action = QAction(self)
        self._extract_action.triggered.connect(self._on_extract_palette)
        self._swap_action = QAction(self)
        self._swap_action.triggered.connect(self._on_palette_swap)

        # Indexed-mode conversion actions (REQ-P3-UI-014). No standalone
        # QKeySequence — menu items only, so they never clash with the reserved
        # single-key tool shortcuts; the mnemonics are unique within &Palette.
        self._to_indexed_action = QAction(self)
        self._to_indexed_action.triggered.connect(self._on_convert_to_indexed)
        self._to_rgba_action = QAction(self)
        self._to_rgba_action.triggered.connect(self._on_convert_to_rgba)

        # Theme menu (REQ-VI-UI-001): Style x3 and Light/Dark are two exclusive
        # groups; both reflect the restored choice. ``triggered`` fires for the
        # user only, so a programmatic ``setChecked`` never re-enters the switch.
        self._style_actions: Dict[str, QAction] = {}
        self._style_group = QActionGroup(self)
        self._style_group.setExclusive(True)
        for style_id in available_styles():
            style_action = QAction(self)
            style_action.setCheckable(True)
            style_action.setChecked(style_id == self._style)
            style_action.triggered.connect(
                lambda _checked=False, sid=style_id: self.set_style(sid)
            )
            self._style_group.addAction(style_action)
            self._style_actions[style_id] = style_action
        self._use_system_font_action = QAction(self)
        self._use_system_font_action.setCheckable(True)
        self._use_system_font_action.setChecked(self._appearance.use_system_font)
        self._use_system_font_action.triggered.connect(self.set_use_system_font)
        self._interface_pixel_perfect_action = QAction(self)
        self._interface_pixel_perfect_action.setCheckable(True)
        self._interface_pixel_perfect_action.setChecked(self._appearance.pixel_perfect)
        self._interface_pixel_perfect_action.triggered.connect(
            self.set_pixel_perfect_interface
        )

        self._theme_light_action = QAction(self)
        self._theme_light_action.setCheckable(True)
        self._theme_light_action.setChecked(self._theme == THEME_LIGHT)
        self._theme_light_action.triggered.connect(lambda: self.set_theme(THEME_LIGHT))
        self._theme_dark_action = QAction(self)
        self._theme_dark_action.setCheckable(True)
        self._theme_dark_action.setChecked(self._theme == THEME_DARK)
        self._theme_dark_action.triggered.connect(lambda: self.set_theme(THEME_DARK))
        self._theme_group = QActionGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_group.addAction(self._theme_light_action)
        self._theme_group.addAction(self._theme_dark_action)

        # Help ▸ User Guide + F1 (REQ-UG-UI-001/-002). F1 is the platform Help
        # convention; shown on the action so it is discoverable.
        self._user_guide_action = QAction(self)
        self._user_guide_action.setShortcut(QKeySequence(Qt.Key.Key_F1))
        # ApplicationShortcut (not the default WindowShortcut) so F1 fires
        # from any top-level of this application — a separate window such
        # as the reference board or a floating dock — not only the main
        # window itself.
        self._user_guide_action.setShortcutContext(
            Qt.ShortcutContext.ApplicationShortcut
        )
        self._user_guide_action.triggered.connect(self._on_user_guide)

        # Help ▸ About PixelArt Creator (REQ-AV-UI-002, ADR-0067). AboutRole
        # moves it into the platform's own menu on macOS.
        self._about_action = QAction(self)
        self._about_action.setObjectName("aboutAction")
        self._about_action.setMenuRole(QAction.MenuRole.AboutRole)
        self._about_action.triggered.connect(self._on_about)

        # Phase-6 tilemap actions (REQ-P6-UI-005..012). Stamp/erase/fill are a
        # mutually exclusive tool group driving the tilemap canvas; the flip/rotate
        # actions map the active stamp to the GID flag transform (view state).
        self._new_tileset_action = QAction(self)
        self._new_tileset_action.triggered.connect(self._on_new_tileset_from_image)
        self._new_tilemap_action = QAction(self)
        self._new_tilemap_action.triggered.connect(self._on_new_tilemap)
        self._import_tiled_action = QAction(self)
        self._import_tiled_action.triggered.connect(self._on_import_tiled)
        self._export_tiled_action = QAction(self)
        self._export_tiled_action.triggered.connect(self._on_export_tiled)

        self._tilemap_tool_group = QActionGroup(self)
        self._tilemap_tool_group.setExclusive(True)
        self._stamp_action = QAction(self)
        self._stamp_action.setCheckable(True)
        self._stamp_action.setChecked(True)
        self._stamp_action.setData(TilemapTool.STAMP)
        self._erase_tile_action = QAction(self)
        self._erase_tile_action.setCheckable(True)
        self._erase_tile_action.setData(TilemapTool.ERASE)
        self._fill_tile_action = QAction(self)
        self._fill_tile_action.setCheckable(True)
        self._fill_tile_action.setData(TilemapTool.FILL)
        for action in (
            self._stamp_action,
            self._erase_tile_action,
            self._fill_tile_action,
        ):
            action.triggered.connect(self._on_tilemap_tool_action)
            self._tilemap_tool_group.addAction(action)

        self._stamp_flip_h_action = QAction(self)
        self._stamp_flip_h_action.triggered.connect(self._tilemap_canvas.toggle_flip_h)
        self._stamp_flip_v_action = QAction(self)
        self._stamp_flip_v_action.triggered.connect(self._tilemap_canvas.toggle_flip_v)
        self._stamp_rotate_action = QAction(self)
        self._stamp_rotate_action.triggered.connect(self._tilemap_canvas.rotate_cw)

    def _build_toolbar(self) -> None:
        self._toolbar = QToolBar(self)
        self._toolbar.setObjectName("tool_toolbar")
        for tool_id in self._tools:
            self._toolbar.addAction(self._tool_actions[tool_id])
        self._toolbar.addSeparator()
        self._toolbar.addAction(self._filled_action)
        self._toolbar.addAction(self._pixel_perfect_action)
        self._toolbar.addSeparator()
        self._toolbar.addWidget(self._tolerance_label)
        self._toolbar.addWidget(self._tolerance_spin)
        self._toolbar.addSeparator()
        self._toolbar.addWidget(self._dither_mode_label)
        self._toolbar.addWidget(self._dither_mode_combo)
        # P1 (REQ-VI-UI-011): the empty tail below the last control. It expands
        # into the space the toolbar has left and paints the faint pattern.
        self._toolbar_pattern = Pattern_Area_Widget(self._toolbar)
        self._toolbar.addWidget(self._toolbar_pattern)
        self.addToolBar(Qt.ToolBarArea.LeftToolBarArea, self._toolbar)

    def _build_menu(self) -> None:
        bar = self.menuBar()
        self._file_menu = bar.addMenu("")
        self._file_menu.addAction(self._new_action)
        self._file_menu.addAction(self._open_action)
        self._file_menu.addAction(self._save_action)
        self._file_menu.addAction(self._save_as_action)
        self._file_menu.addSeparator()
        self._file_menu.addAction(self._export_action)
        self._file_menu.addSeparator()
        self._file_menu.addAction(self._close_action)

        self._edit_menu = bar.addMenu("")
        self._edit_menu.addAction(self._undo_action)
        self._edit_menu.addAction(self._redo_action)
        self._edit_menu.addAction(self._checkpoints_action)
        self._edit_menu.addSeparator()
        # The restore path for suppressed per-project confirmations
        # (REQ-P5-UI-033, ADR-0056) — not the suppressed dialog itself, and not
        # a settings dialog (phase-6 REQ-P6-UI-039 owns that surface).
        self._project_prefs_menu = build_project_prefs_menu(
            self.active_document, self._on_project_prefs_changed, self
        )
        self._edit_menu.addMenu(self._project_prefs_menu)

        self._select_menu = bar.addMenu("")
        self._select_menu.addAction(self._select_all_action)
        self._select_menu.addAction(self._deselect_action)
        self._select_menu.addAction(self._invert_action)
        self._select_menu.addAction(self._clear_action)

        self._image_menu = bar.addMenu("")
        self._image_menu.addAction(self._flip_h_action)
        self._image_menu.addAction(self._flip_v_action)
        self._image_menu.addAction(self._rotate_cw_action)
        self._image_menu.addAction(self._rotate_ccw_action)
        self._image_menu.addSeparator()
        self._image_menu.addAction(self._scale_action)
        self._image_menu.addAction(self._canvas_size_action)
        self._image_menu.addAction(self._rotsprite_action)

        self._view_menu = bar.addMenu("")
        self._view_menu.addAction(self._zoom_in_action)
        self._view_menu.addAction(self._zoom_out_action)
        self._view_menu.addAction(self._fit_action)
        self._view_menu.addAction(self._fit_content_action)
        self._view_menu.addSeparator()
        self._view_menu.addAction(self._grid_action)
        self._view_menu.addAction(self._snap_action)
        self._view_menu.addAction(self._aa_off_action)
        self._view_menu.addAction(self._tiled_action)
        # Discoverable + keyboard-reachable drawing-mode toggles (A11Y-P2-1): the
        # filled-shape and pixel-perfect toggles were toolbar-only; surface them in
        # the menu with mnemonics alongside the other drawing modes.
        self._view_menu.addSeparator()
        self._view_menu.addAction(self._filled_action)
        self._view_menu.addAction(self._pixel_perfect_action)
        self._view_menu.addSeparator()
        self._view_menu.addAction(self._layer_dock.toggleViewAction())
        self._view_menu.addAction(self._timeline_dock.toggleViewAction())
        self._view_menu.addAction(self._onion_dock.toggleViewAction())
        self._view_menu.addAction(self._tags_dock.toggleViewAction())
        self._view_menu.addAction(self._batch_dock.toggleViewAction())

        self._palette_menu = bar.addMenu("")
        self._palette_menu.addAction(self._extract_action)
        self._palette_menu.addAction(self._swap_action)
        self._palette_menu.addSeparator()
        self._palette_menu.addAction(self._to_indexed_action)
        self._palette_menu.addAction(self._to_rgba_action)
        self._palette_menu.addSeparator()
        self._palette_menu.addAction(self._editor_dock.toggleViewAction())
        self._palette_menu.addAction(self._constraint_dock.toggleViewAction())
        self._palette_menu.addAction(self._ramp_dock.toggleViewAction())
        self._palette_menu.addAction(self._cycling_dock.toggleViewAction())
        self._palette_menu.addAction(self._analytics_dock.toggleViewAction())

        self._tilemap_menu = bar.addMenu("")
        self._tilemap_menu.addAction(self._new_tileset_action)
        self._tilemap_menu.addAction(self._new_tilemap_action)
        self._tilemap_menu.addSeparator()
        self._tilemap_menu.addAction(self._stamp_action)
        self._tilemap_menu.addAction(self._erase_tile_action)
        self._tilemap_menu.addAction(self._fill_tile_action)
        self._tilemap_menu.addSeparator()
        self._tilemap_menu.addAction(self._stamp_flip_h_action)
        self._tilemap_menu.addAction(self._stamp_flip_v_action)
        self._tilemap_menu.addAction(self._stamp_rotate_action)
        self._tilemap_menu.addSeparator()
        self._tilemap_menu.addAction(self._import_tiled_action)
        self._tilemap_menu.addAction(self._export_tiled_action)
        self._tilemap_menu.addSeparator()
        self._tilemap_menu.addAction(self._tileset_dock.toggleViewAction())
        self._tilemap_menu.addAction(self._tilemap_layer_dock.toggleViewAction())
        self._tilemap_menu.addAction(self._tilemap_dock.toggleViewAction())

        # Automation & extensibility (Phase 8): the panels are docks; the menu
        # surfaces their toggles so every automation surface is discoverable +
        # keyboard-reachable (REQ-P8-UI-012).
        self._automation_menu = bar.addMenu("")
        self._automation_menu.addAction(self._macro_dock.toggleViewAction())
        self._automation_menu.addAction(self._script_dock.toggleViewAction())
        self._automation_menu.addAction(self._plugin_dock.toggleViewAction())
        self._automation_menu.addAction(self._batch_recolour_dock.toggleViewAction())
        self._automation_menu.addAction(self._procgen_dock.toggleViewAction())

        # Cloud menu (Phase-10 Slice A): consistent with the existing menu bar; the
        # cloud save/load + version history + provider connect surfaces (UI-001..004).
        self._cloud_menu = bar.addMenu("")
        self._cloud_menu.addAction(self._cloud_connect_action)
        self._cloud_menu.addAction(self._cloud_disconnect_action)
        self._cloud_menu.addSeparator()
        self._cloud_menu.addAction(self._cloud_save_action)
        self._cloud_menu.addAction(self._cloud_open_action)
        self._cloud_menu.addSeparator()
        self._cloud_menu.addAction(self._cloud_versions_action)
        self._cloud_menu.addAction(self._cloud_status_action)
        # Slice-B collaboration surfaces, consistent with the existing Cloud menu:
        # dock-toggle actions for shared projects, comments, and presence (UI-009/
        # -010/-011).
        self._cloud_menu.addSeparator()
        self._cloud_menu.addAction(self._shared_dock.toggleViewAction())
        self._cloud_menu.addAction(self._comments_dock.toggleViewAction())
        self._cloud_menu.addAction(self._presence_dock.toggleViewAction())
        # Slice-C real-time + branching surfaces, consistent with the Cloud menu:
        # connect/disconnect the live session, toggle the live-cursor overlay, and the
        # branching dock (UI-012/-013).
        self._cloud_menu.addSeparator()
        self._cloud_menu.addAction(self._realtime_connect_action)
        self._cloud_menu.addAction(self._realtime_disconnect_action)
        self._cloud_menu.addAction(self._live_cursors_action)
        self._cloud_menu.addAction(self._branching_dock.toggleViewAction())

        # Library menu (Phase-11): consistent with the existing menu bar; the
        # asset-library / search / tagging dock toggles (UI-001/-002/-003), each
        # discoverable + keyboard-reachable.
        self._library_menu = bar.addMenu("")
        self._library_menu.addAction(self._asset_library_dock.toggleViewAction())
        self._library_menu.addAction(self._asset_search_dock.toggleViewAction())
        self._library_menu.addAction(self._asset_tagging_dock.toggleViewAction())
        self._library_menu.addAction(self._dependency_dock.toggleViewAction())
        self._library_menu.addAction(self._version_browser_dock.toggleViewAction())
        self._library_menu.addAction(self._reuse_dock.toggleViewAction())
        # The command surface for the three registration
        # methods — no new UI module. Enablement
        # is refreshed on every tab switch and right before the menu opens, so a
        # selection made after the last tab switch is still reflected
        # (SC-P11-UI-017-1) without a dedicated selectionChanged signal.
        self._library_menu.addSeparator()
        self._library_menu.addAction(self._register_active_document_action)
        self._library_menu.addAction(self._register_selection_action)
        # WIRE follow-up: the library-artifact pair and
        # the project-bundle pair, each behind its own separator so neither
        # pair, nor either command within a pair, is read as one menu entry.
        self._library_menu.addSeparator()
        self._library_menu.addAction(self._import_library_artifact_action)
        self._library_menu.addAction(self._export_library_artifact_action)
        self._library_menu.addSeparator()
        self._library_menu.addAction(self._export_project_bundle_action)
        self._library_menu.addAction(self._import_project_bundle_action)
        self._library_menu.aboutToShow.connect(self._refresh_registration_actions_ui)
        self._library_menu.aboutToShow.connect(self._refresh_ingress_actions_ui)

        self._theme_menu = bar.addMenu("")
        self._style_menu = self._theme_menu.addMenu("")
        for style_action in self._style_actions.values():
            self._style_menu.addAction(style_action)
        self._theme_menu.addSeparator()
        self._theme_menu.addAction(self._theme_light_action)
        self._theme_menu.addAction(self._theme_dark_action)
        self._theme_menu.addSeparator()
        self._theme_menu.addAction(self._use_system_font_action)
        self._theme_menu.addAction(self._interface_pixel_perfect_action)

        self._language_menu = bar.addMenu("")
        # Each entry is labelled by the language's own name (REQ-L10N-UI-003), the
        # same in every language and so not a tr() string, and is drawn in its own
        # language's font chain (REQ-L10N-UI-012). The label is the accessible name
        # a menu entry reports.
        self._language_entry_actions: List[Tuple[str, QAction]] = []
        for code, endonym in language_names.selector_entries(
            self._language_manager.available_languages()
        ):
            action = QAction(endonym, self)
            action.setData(code)
            action.triggered.connect(self._on_language_action)
            self._language_menu.addAction(action)
            self._language_entry_actions.append((code, action))
        self._apply_language_entry_fonts()

        # Help menu (REQ-UG-UI-001): hosts the User Guide entry, consistent with the
        # existing menu structure (added last, the conventional trailing menu).
        self._help_menu = bar.addMenu("")
        self._help_menu.addAction(self._user_guide_action)
        # AI assistant (Phase-14): the chat dock toggle, discoverable + keyboard-
        # reachable from Help (the action text tracks the dock's translated title).
        self._help_menu.addSeparator()
        self._help_menu.addAction(self._assistant_dock_widget.toggleViewAction())
        # About PixelArt Creator (REQ-AV-UI-002), after a separator at the end.
        self._help_menu.addSeparator()
        self._help_menu.addAction(self._about_action)

    # -- Phase-9 visual aids (REQ-P9-UI-001..010) ------------------------

    def _init_visual_aids(self) -> None:
        """Build the shell-level Phase-9 aid windows, controller and Aids menu.

        The real-size preview + timelapse controls are single shell widgets rebound
        to the active tab; the reference board is a separate always-on-top-capable
        window; the multi-view controller opens extra views on the active shared
        scene. Every aid is **non-destructive** view/session state — none pushes a
        ``QUndoCommand`` (REQ-P9-UI-010).
        """
        # A placeholder scene until the first document tab rebinds the preview.
        self._preview_window = Real_Size_Preview_Window(QGraphicsScene(self))
        # FIX 4 (2026-08-24 field defect, runtime width-drift hunt). This dock is
        # tabified into the SAME right-hand group as every ``_add_workflow_dock``
        # panel (see below) but is built by hand and therefore never passed
        # through that choke point's ``_WORKFLOW_DOCK_MIN_WIDTH_PX`` cap. A
        # ``QGraphicsView``'s uncapped ``minimumSizeHint()`` is content-derived
        # from its scene's real-size scale factor (measured 682 px against the
        # document loaded at construction) -- and a Qt tab group's floor is the
        # MAXIMUM over every member's effective minimum, capped or not. Toggling
        # "Real-Size Preview" from the Aids menu (``_preview_aid_action`` below)
        # therefore re-floors the WHOLE right-hand column at that content width
        # the instant it is shown, and the floor does not relax again on its own
        # once the dock is hidden -- verified empirically: canvas 1275 px -> 919
        # px on a 1920-wide window on show, STILL 919 px after hide, only
        # recovering on an explicit later resize. Capping this panel exactly like
        # every other tabified member closes the one bypass of the choke point;
        # see ``_add_workflow_dock``'s own docstring for why an explicit
        # ``setMinimumWidth`` (not the panel's own unchanged content hint) is
        # what a Qt dock layout actually consults.
        self._preview_window.setMinimumWidth(_WORKFLOW_DOCK_MIN_WIDTH_PX)
        self._preview_dock = QDockWidget(self)
        self._preview_dock.setWidget(self._preview_window)
        self._frame_dock(self._preview_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._preview_dock)
        self.tabifyDockWidget(self._palette_dock, self._preview_dock)
        self._preview_dock.hide()

        # Timelapse controls: one shell widget; the active tab's undo stack is bound
        # on tab switch so a committed command records one frame (per-command cadence).
        self._timelapse_controls = Timelapse_Controls(self)
        self._timelapse_dock = self._add_workflow_dock(self._timelapse_controls)
        self._timelapse_dock.hide()

        # Reopened-recording display target (REQ-P9-UI-024, DEP-12f): a
        # dock of its own, never the active canvas, so its "reopened
        # recording" banner can never appear over the user's own current
        # work. Fed frameReady only while the shipped controls are
        # reviewing a loaded, payload-carrying session; the read-only lock
        # (playbackEditLockChanged) and the dropped-frames notice
        # (framesDropped) are routed to their production consumers here too.
        self._timelapse_frame_view = Timelapse_Frame_View(self)
        self._timelapse_frame_view_dock = self._add_workflow_dock(
            self._timelapse_frame_view
        )
        self._timelapse_frame_view_dock.hide()
        self._timelapse_controls.frameReady.connect(self._on_timelapse_frame_ready)
        self._timelapse_controls.playbackEditLockChanged.connect(
            self._on_timelapse_playback_lock_changed
        )
        self._timelapse_controls.framesDropped.connect(
            self._on_timelapse_frames_dropped
        )

        # Reference board: a separate window (PureRef-style; optional always-on-top).
        self._reference_board = Reference_Board()
        self._reference_board.setWindowFlag(Qt.WindowType.Window, True)
        # D-16 (REQ-IS-UI-008): a plain wheel notch on the reference board
        # also travels the shared Favourites cursor; Shift+wheel keeps zoom.
        self._reference_board.set_favourites_model(self._favourites)
        self._reference_board.colorPicked.connect(self._on_color_picked)

        # Multi-view of ONE document: extra views on the active tab's shared scene.
        self._multi_view = Multi_View(QGraphicsScene(self))
        self._multi_view.set_favourites_model(self._favourites)

        # Aids menu (checkable per-tab overlays + window/dock toggles).
        bar = self.menuBar()
        self._aids_menu = bar.addMenu("")
        self._preview_aid_action = self._preview_dock.toggleViewAction()
        self._aids_menu.addAction(self._preview_aid_action)
        self._guides_action = QAction(self)
        self._guides_action.setCheckable(True)
        self._guides_action.toggled.connect(self._on_guides_toggled)
        self._aids_menu.addAction(self._guides_action)
        self._iso_action = QAction(self)
        self._iso_action.setCheckable(True)
        self._iso_action.toggled.connect(self._on_iso_toggled)
        self._aids_menu.addAction(self._iso_action)
        # REQ-P9-UI-004: the minimal iso-grid configuration dialog entry point,
        # in the same menu region as its toggle — mirrors the perspective aid's
        # D-09 pattern below.
        self._iso_config_action = QAction(self)
        self._iso_config_action.triggered.connect(self._on_configure_iso_grid)
        self._aids_menu.addAction(self._iso_config_action)
        self._perspective_action = QAction(self)
        self._perspective_action.setCheckable(True)
        self._perspective_action.toggled.connect(self._on_perspective_toggled)
        self._aids_menu.addAction(self._perspective_action)
        # D-09: the minimal vanishing-point configuration dialog entry point —
        # the perspective aid's natural home (same menu, right after its toggle).
        self._perspective_config_action = QAction(self)
        self._perspective_config_action.triggered.connect(
            self._on_configure_perspective
        )
        self._aids_menu.addAction(self._perspective_config_action)
        self._aids_menu.addSeparator()
        self._new_view_action = QAction(self)
        self._new_view_action.triggered.connect(self._on_new_view)
        self._aids_menu.addAction(self._new_view_action)
        self._reference_board_action = QAction(self)
        self._reference_board_action.triggered.connect(self._on_show_reference_board)
        self._aids_menu.addAction(self._reference_board_action)
        self._aids_menu.addAction(self._timelapse_dock.toggleViewAction())
        self._aids_menu.addAction(self._timelapse_frame_view_dock.toggleViewAction())

    def _create_tab_aids(self, record: "_DocTab") -> QWidget:
        """Create this tab's overlays + rulers, returning the ruler-wrapped view.

        The iso/perspective grid overlays + the doc-space guide overlay are added to
        the tab's scene (culled, cache-backed); the ruler strips wrap the view in a
        grid so the whole tab shows rulers when the guides aid is on. All snap/tick
        maths stays in ``logic/`` (Article I).
        """
        scene_rect = QRectF(0, 0, record.document.width, record.document.height)
        record.iso_overlay = Iso_Grid_Overlay(scene_rect, IsoGridConfig(tile_width=32))
        record.scene.addItem(record.iso_overlay)
        record.perspective_overlay = Perspective_Grid_Overlay(
            scene_rect, self._default_perspective(record.document)
        )
        record.scene.addItem(record.perspective_overlay)
        record.guides_rulers = Guides_Rulers_Overlay(
            record.view, record.scene, scene_rect
        )
        # D-08: bind this tab's aids so the view's cursor snap (guides >
        # perspective > iso > rectangular) can consult their visible+enabled
        # state; rebound to the active tab on every switch, below.
        record.view.set_guides_overlay(record.guides_rulers)
        record.view.set_iso_overlay(record.iso_overlay)
        record.view.set_perspective_overlay(record.perspective_overlay)
        # Phase-10 Slice C: the ephemeral live-cursor overlay (other collaborators'
        # cursors, REQ-P10-UI-013). Above the aids (z ~9); hidden until real-time is
        # connected. No item cache — cursors move per frame (the rendering/
        # performance layer will profile).
        record.live_cursors = Live_Cursors_Overlay(scene_rect)
        record.scene.addItem(record.live_cursors)
        self._apply_aid_theme(record)
        # (REQ-IS-UI-024..026): a viewport child, never a QGraphicsItem —
        # never added to ``record.scene`` and so never reached by a
        # QGraphicsScene.render() call, structurally (module docstring of
        # cursor_feedback_overlay.py).
        record.feedback_overlay = Cursor_Feedback_Overlay(record.view.viewport())

        # Wrap the view with the ruler strips (top + left) in a grid container.
        container = QWidget()
        grid = QGridLayout(container)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(0)
        grid.addWidget(record.guides_rulers.horizontal_ruler(), 0, 1)
        grid.addWidget(record.guides_rulers.vertical_ruler(), 1, 0)
        grid.addWidget(record.view, 1, 1)
        return container

    @staticmethod
    def _default_perspective(document: Document) -> PerspectiveConfig:
        """Build a sensible 2-point default (VPs on a mid-canvas horizon)."""
        w, h = document.width, document.height
        horizon = h / 2.0
        return PerspectiveConfig(
            mode=2,
            vanishing_points=(
                VanishingPoint(position=(-w, horizon)),
                VanishingPoint(position=(2.0 * w, horizon)),
            ),
            horizon_y=horizon,
        )

    def _apply_aid_theme(self, record: "_DocTab") -> None:
        """Push role-based colours to a tab's overlays (both themes legible, 025)."""
        _checker_light, _checker_dark, grid = canvas_roles(self._theme, self._style)
        if record.iso_overlay is not None:
            record.iso_overlay.set_line_color(grid)
        if record.perspective_overlay is not None:
            record.perspective_overlay.set_colors(grid, grid)
        if record.guides_rulers is not None:
            record.guides_rulers.set_colors(grid, _checker_dark, _checker_light)

    @staticmethod
    def _render_timelapse_frame(document: Document, frame_index: int) -> np.ndarray:
        """Composite one ``Document`` frame to an RGBA ``ndarray`` (D-12).

        The ``Timelapse_Controls`` renderer (``Document -> np.ndarray``, S11 — no
        domain/composite maths authored here): binds to
        :func:`~pixelart_creator.logic.blend.composite_stack` for an RGBA
        document, mirroring the shipped ``ui/timeline_panel.py`` thumbnail idiom
        for an indexed one (palette LUT over the topmost leaf layer — indexed
        documents are not composited; the compositor is RGBA-only). ``document``
        may hold a different frame count at each historical step than the tab
        that owns it, so an out-of-range ``frame_index`` falls back to frame 0
        rather than raising.
        """
        index = frame_index if 0 <= frame_index < len(document.frames) else 0
        frame = document.frames[index]
        if document.mode is ColorMode.RGBA:
            buffer = composite_stack(frame.layers, document.width, document.height)
            return np.ascontiguousarray(buffer.data)
        leaves = iter_layers(frame.layers)
        if not leaves:
            return np.zeros((document.height, document.width, 4), dtype=np.uint8)
        lut = np.array(document.palette.colors() or [(0, 0, 0, 255)], dtype=np.uint8)
        idx = np.clip(leaves[-1].buffer.data, 0, len(lut) - 1)
        return np.ascontiguousarray(lut[idx])

    def _bind_visual_aids_to_active(self) -> None:
        """Rebind the shell aids to the active tab + sync the Aids-menu state."""
        record = self.active_tab()
        if record is None:
            return
        self._preview_window.set_scene(record.scene)
        self._preview_window.set_document_ppi(record.document.ppi)
        self._multi_view.set_scene(record.scene)
        # D-12: bind this tab's document alongside its stack (REQ-P9-UI-020 — a
        # session belongs to one document) and (re)point the renderer at this
        # tab's currently displayed frame, so a historical replay composites the
        # same frame the canvas shows rather than always frame 0. ``id()`` is the
        # only per-tab document identity available: ``_DocTab`` carries no other
        # stable id and the document object is mutated in place, never
        # reassigned, for this tab's lifetime (ui/timelapse_playback.py).
        self._timelapse_controls.bind_undo_stack(
            record.stack,
            document_getter=lambda: record.document,
            document_id=id(record.document),
        )
        self._timelapse_controls.set_renderer(
            lambda document: self._render_timelapse_frame(
                document, record.scene.frame_index
            )
        )
        # Phase-10 Slice C: rebind the real-time session + branching base to this tab's
        # document, and reflect this tab's live-cursor overlay visibility on the toggle.
        self._realtime_session.set_document(record.document)
        # The session starts over: it calls the line on screen "mainline" from
        # here on and drops the other names.
        record.main_line = record.line
        self._branch_lines = {}
        self._branching_session.set_base_document(record.document)
        if record.live_cursors is not None:
            record.live_cursors.set_local_member(self._realtime_member_id)
            record.live_cursors.setVisible(self._live_cursors_action.isChecked())
        # Reflect this tab's overlay visibility without re-triggering the toggles.
        for action, overlay in (
            (self._guides_action, record.guides_rulers),
            (self._iso_action, record.iso_overlay),
            (self._perspective_action, record.perspective_overlay),
        ):
            action.blockSignals(True)
            visible = (
                overlay.is_enabled()
                if isinstance(overlay, Guides_Rulers_Overlay)
                else (overlay.isVisible() if overlay is not None else False)
            )
            action.setChecked(bool(visible))
            action.blockSignals(False)

    def _on_timelapse_frame_ready(self, frame: "np.ndarray") -> None:
        """Route one rendered timelapse frame to its display target (frameReady).

        Only a reopened (payload-carrying) session's frames reach
        :class:`Timelapse_Frame_View` — REQ-P9-UI-024's "reopened recording"
        banner must never appear over the user's own in-session work.
        ``Timelapse_Controls.is_reopened_recording()`` is the same
        distinction :meth:`_on_timelapse_playback_lock_changed`'s emitter
        already gates on, so the two consumers stay consistent with each
        other by construction. An in-session (non-reopened) frame instead goes
        to the active tab's canvas overlay (REQ-P9-UI-016) — the same tab this
        playback locked, since both handlers reach it via :meth:`active_tab`.
        """
        if not self._timelapse_controls.is_reopened_recording():
            record = self.active_tab()
            if record is not None:
                record.scene.show_playback_frame(frame)
            return
        self._timelapse_frame_view.display_frame(frame)
        if not self._timelapse_frame_view_dock.isVisible():
            self._timelapse_frame_view_dock.show()
            self._timelapse_frame_view_dock.raise_()

    def _on_timelapse_playback_lock_changed(self, locked: bool) -> None:
        """Refuse document edits on the active tab during playback (REQ-P9-UI-016).

        Only ever emitted for an in-session (history) playback —
        ``Timelapse_Controls`` gates the emission on
        ``not is_reopened_recording()`` — so the tab this locks genuinely is
        the document the running session was recorded against. Disables
        that tab's canvas view (no drawing, no tool commit) and the shared
        undo/redo actions (no undo/redo), Checkpoints and the two Convert
        commands; they are available again once playback stops (``locked``
        becomes ``False``), at which point the playback overlay is also hidden
        so the tab returns to showing the live document.
        """
        self._playback_locked = locked
        record = self.active_tab()
        if record is not None:
            record.view.setEnabled(not locked)
            if not locked:
                record.scene.end_playback_frame()
        self._refresh_undo_redo_enabled()
        self._refresh_checkpoints_action()
        self._refresh_convert_actions()

    def _on_timelapse_frames_dropped(self, count: int) -> None:
        """Surface the timelapse dock so its drop notice reaches the user (UI-021).

        ``Timelapse_Controls`` already sets its own reason-label text on
        this same occurrence (``_on_stack_index_changed``); that text is
        never duplicated here. The dock starts hidden, so without this the
        notice could be produced while nothing shows it.
        """
        del count  # the widget's own reason label already states the count
        if not self._timelapse_dock.isVisible():
            self._timelapse_dock.show()
            self._timelapse_dock.raise_()

    def _on_guides_toggled(self, enabled: bool) -> None:
        record = self.active_tab()
        if record is not None and record.guides_rulers is not None:
            record.guides_rulers.set_enabled(enabled)

    def _on_iso_toggled(self, enabled: bool) -> None:
        record = self.active_tab()
        if record is not None and record.iso_overlay is not None:
            record.iso_overlay.setVisible(enabled)

    def _on_configure_iso_grid(self) -> None:
        """Open the isometric-grid configuration dialog for the active tab (UI-004)."""
        record = self.active_tab()
        if record is None or record.iso_overlay is None:
            return
        dialog = Iso_Grid_Dialog(record.iso_overlay.config(), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            record.iso_overlay.set_config(dialog.iso_config())

    def _on_perspective_toggled(self, enabled: bool) -> None:
        record = self.active_tab()
        if record is not None and record.perspective_overlay is not None:
            record.perspective_overlay.setVisible(enabled)

    def _on_configure_perspective(self) -> None:
        """Open the vanishing-point dialog for the active tab (D-09)."""
        record = self.active_tab()
        if record is None or record.perspective_overlay is None:
            return
        dialog = Vanishing_Point_Dialog(record.perspective_overlay.config(), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            record.perspective_overlay.set_config(dialog.perspective_config())

    def _on_new_view(self) -> None:
        view = self._multi_view.open_view()
        if view is not None:
            # D-16 (REQ-IS-UI-008): a plain wheel notch on this extra view
            # travels the same shared Favourites cursor as the primary canvas.
            view.colorPicked.connect(self._on_color_picked)
            view.show()

    def _on_show_reference_board(self) -> None:
        self._reference_board.show()
        self._reference_board.raise_()

    # -- document lifecycle ----------------------------------------------

    def _on_new(self) -> None:
        """File > New / Ctrl+N: ask for a size, then create that document.

        Previously ``new_document()`` was always called with no arguments, so
        every document silently landed at the 64x64 default however large a
        canvas the user actually wanted — the size was reachable in code
        (``new_document(width, height)``) but unreachable from the UI. This
        opens :class:`New_Document_Dialog` (default ``DEFAULT_CANVAS_WIDTH`` x
        ``DEFAULT_CANVAS_HEIGHT``, up to the 8K ceiling) and forwards the
        chosen size.
        """
        dialog = New_Document_Dialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        width, height = dialog.target_size()
        self.new_document(width, height)

    def new_document(
        self,
        width: int = DEFAULT_CANVAS_WIDTH,
        height: int = DEFAULT_CANVAS_HEIGHT,
    ) -> Document:
        """Create a new document (default 64×64 RGBA, 8K supported) in a tab."""
        document = Document(width, height, palette=Palette(_STARTER_PALETTE))
        return self._add_document_tab(document, self.tr("Untitled"))

    def open_document(self, path: str) -> Document:
        """Open a ``.pixproj`` via ``data/project_io`` into a new tab (020).

        Loads through :func:`load_project_bundle` (``REQ-P11-DATA-010``) so the
        project's reference set **and** its
        per-edit decision ledger travel with it — a v1-v5 file, or a v6 file
        that never recorded a decision, loads with an **empty** ledger. The
        tab's key is the opened file's absolute path, which is what makes it
        stable across a later save-in-place and what the reuse panel and the
        update-prompt's per-project session memory both key on the project key;
        ``file_path`` is set to the same resolved path — the
        durable identity that keys the decision journal, deliberately kept
        separate from ``project_key`` (see ``_DocTab.file_path``'s own
        docstring).

        Once the tab exists — so the prompt has a parent and the user can see
        which project is asking — and **before** the loaded set is bound to
        the reuse panel or used to resolve anything, this method:

        1. Reads the journal's record for this resolved path, if any, and
           **merges it over** the loaded prefs and ledger — the journal wins
           per key, because it is never staler than the file (see
           ``_on_project_prefs_changed`` and the resolve callback below,
           which keep that precondition true).
        2. Assigns the merged result to ``record.document.prefs`` and
           ``record.decided_edits``.
        3. Calls :meth:`Asset_Update_Prompt_Dialog.prime_session` so the
           resolve pass below never re-asks about an edit already decided.

        Only **then** does it run
        :func:`~pixelart_creator.ui.asset_update_prompt.resolve_library_edits`
        **once** over the newly-created tab's own reference set: each ``STATE_EDITED``
        reference raises
        ``Asset_Update_Prompt_Dialog.decide`` exactly once; the resolved
        ``(reference_set, prefs)`` pair is written back onto the tab, and a
        fresh decision is written straight to the journal by the resolve
        callback before this method returns.

        If the file held a group mask that does not fit the canvas, the project
        is shown without it, its tab is marked modified with nothing to undo,
        and one notice names the groups.
        """
        removed_group_masks: List[str] = []
        document, reference_set, decisions = load_project_bundle(
            path, removed_group_masks=removed_group_masks
        )
        project_key = str(Path(path).resolve())

        def _hydrate_from_journal(record: "_DocTab") -> None:
            record.file_path = project_key
            saved_file = self._saved_file(project_key)
            record.line = saved_file.line
            record.saves_seen = saved_file.saves
            record.decided_edits = decisions
            journal_record = self._read_decision_journal_record(project_key)
            if journal_record is not None:
                # The journal's only admitted preference key is
                # ``ASSET_LIBRARY_EDIT.name`` (data/asset_decision_journal.py's
                # own admitted-key list) — updated through the same
                # ``with_value`` seam the confirmations submenu itself uses,
                # rather than reconstructing a whole ``ProjectPrefs`` snapshot
                # for a merge that only ever touches one key.
                library_edit_value = journal_record["prefs"].get(
                    ASSET_LIBRARY_EDIT.name
                )
                if library_edit_value is not None:
                    record.document.prefs = record.document.prefs.with_value(
                        ASSET_LIBRARY_EDIT, library_edit_value
                    )
                journal_decisions = AssetEditDecisions(
                    {
                        entry["asset_id"]: (entry["edit_token"], entry["outcome"])
                        for entry in journal_record["edits"]
                    }
                )
                record.decided_edits = record.decided_edits.merged_with(
                    journal_decisions
                )
            Asset_Update_Prompt_Dialog.prime_session(
                record.project_key, record.document.prefs, record.decided_edits
            )

        def _resolve_library_edits(record: "_DocTab") -> None:
            _hydrate_from_journal(record)

            # ``prefs_after`` is deliberately left untyped: importing
            # ``logic/project_prefs.ProjectPrefs`` by name here for a single
            # annotation would add an import edge (`check_cycles`) this task's
            # own placement prediction does not carry —
            # ``record.document.prefs`` (already typed via ``Document``) is
            # this callback's only real contract.
            def _on_asset_edit_decided(
                asset_id: str,
                edit_token: Optional[str],
                outcome: str,
                remembered_always: bool,
                prefs_after,
            ) -> None:
                record.document.prefs = prefs_after
                # Step 4: the unticked half of the choice
                # lands on the per-edit ledger; the ticked half only changes
                # ``prefs``, already handled above — never double-recorded as
                # a ledger row.
                if not remembered_always and edit_token is not None:
                    record.decided_edits = record.decided_edits.with_decision(
                        asset_id, edit_token, outcome
                    )
                # Never record an outcome the user did not choose: this
                # callback fires only on an explicit decision (never a
                # dismissal, never a remembered-"always" short-circuit) — see
                # ``Asset_Update_Prompt_Dialog.decide``'s own docstring. A
                # never-saved project writes no record (its decision lives on
                # the tab only); that is the chosen behaviour.
                if record.file_path is not None:
                    self._write_decision_journal_record(record)

            new_reference_set, new_prefs = resolve_library_edits(
                record.reference_set,
                self._asset_session.catalog(),
                record.document.prefs,
                record.project_key,
                parent=self,
                on_decided=_on_asset_edit_decided,
            )
            record.reference_set = new_reference_set
            record.document.prefs = new_prefs

        self._add_document_tab(
            document,
            Path(path).name,
            reference_set=reference_set,
            project_key=project_key,
            after_tab_created=_resolve_library_edits,
        )
        self._report_removed_group_masks(removed_group_masks)
        return document

    def _report_removed_group_masks(self, removed_group_masks: List[str]) -> None:
        """Mark the newest tab modified and name the groups that lost their mask.

        Called once the project's tab is shown, however the project was opened.
        Does nothing for an empty list.
        """
        if not removed_group_masks:
            return
        # A stack with no clean state reports "not clean" with no command on
        # it: the project differs from what is stored and there is nothing to undo.
        self._tabs_data[-1].stack.resetClean()
        integrity_notices.show_group_masks_removed(self, removed_group_masks)

    def save_document(self, path: str, record: Optional[_DocTab] = None) -> bool:
        """Save a tab's document via ``data/project_io`` (020).

        ``record`` is the tab to save; without it, the active one. The data layer
        names the file (:func:`project_file_path`) and replaces it whole or not
        at all. A save that does not complete, for any reason, is reported in one
        "Save Failed" notice and changes nothing on the tab.

        This is the one place that records a completed save: the written file
        now holds the line this tab shows, its count of saves goes up by one and
        the tab takes the new count. A save that does not complete records
        neither.

        After a completed save the undo stack is marked **clean** so the
        drag-drop dirty guard (REQ-DDI-UI-004) can trust ``QUndoStack.isClean()``,
        ``record.file_path`` becomes the saved file and the tab takes that file's
        name. The tab's held reference set and per-edit decision ledger travel
        into the file, and that path's journal record is then **retired** —
        after the file write has succeeded, never before. A failed retire is
        tolerated: the durable copy is already in the file, and the journal row
        left behind is a no-op at the next open.

        Returns:
            ``True`` if the file was written, ``False`` if the save failed or
            there is no tab to save.
        """
        if record is None:
            record = self.active_tab()
        if record is None:
            return False
        try:
            saved_path = save_project(
                record.document,
                path,
                reference_set=record.reference_set,
                decisions=record.decided_edits,
            )
        except Exception as exc:  # any reason: the user is told, nothing changes
            integrity_notices.show_save_failed(self, project_file_path(path).name, exc)
            return False
        record.stack.setClean()
        record.file_path = str(saved_path.resolve())
        saved_file = self._saved_file(record.file_path)
        saved_file.line = record.line
        saved_file.saves += 1
        record.saves_seen = saved_file.saves
        for index, tab in enumerate(self._tabs_data):
            if tab is record:
                self._tab_widget.setTabText(index, saved_path.name)
        try:
            drop_record(self._decision_journal_path(), record.file_path)
        except AssetDecisionJournalError:
            pass
        return True

    def _saved_file(self, path: str) -> _SavedFile:
        """Return what is known of the file at ``path``, adding it if nothing is.

        Two spellings of one file give one answer, where the system says they
        are one file. A file that is gone is still found by any spelling it was
        asked for under. A file not met before holds a line no tab shows.
        """
        for known in self._saved_files:
            if path in known.spellings:
                return known
        if os.path.exists(path):
            for known in self._saved_files:
                if not all(
                    _is_another_file(Path(path), other) for other in known.spellings
                ):
                    known.spellings.add(path)
                    return known
        added = _SavedFile({path})
        self._saved_files.append(added)
        return added

    def _save_tab(self, record: _DocTab, *, ask_name: bool) -> bool:
        """Save ``record`` as Save, Save As and the drop guard all do.

        The file is the one the project has, with no chooser, only if that file
        holds the line on screen and no other tab has saved to it since this tab
        opened the project from it or last saved to it. Otherwise, and when
        ``ask_name`` is set or the project has no file, the chooser gives the
        name; no "File Saved Again" notice follows a chooser. A file that exists
        and is neither the one the user named nor the project's own is replaced
        only after the user says so. ``record`` is the tab the save began with
        and stays the one saved, whichever tab is active by the time a prompt is
        answered.

        Returns:
            ``True`` if the file was written, ``False`` if the user cancelled or
            the save failed.
        """
        own_file = None if ask_name else record.file_path
        if own_file is not None:
            saved_file = self._saved_file(own_file)
            if (
                saved_file.line is not record.line
                or saved_file.saves != record.saves_seen
            ):
                own_file = None
        was_gone = False
        if own_file is None:
            named, _ = QFileDialog.getSaveFileName(
                self,
                self.tr("Save Project"),
                "",
                self.tr("Pixel projects (*%1)").replace("%1", FILE_SUFFIX),
            )
            if not named:
                return False
        else:
            named = own_file
            was_gone = _file_is_gone(own_file)  # before any prompt or write
        target = project_file_path(named)
        if _is_another_file(target, named) and not integrity_notices.ask_replace_file(
            self, target.name
        ):
            return False
        if not self.save_document(str(target), record):
            return False
        if was_gone:
            integrity_notices.show_file_saved_again(self, target.name)
        return True

    def _add_document_tab(
        self,
        document: Document,
        title: str,
        reference_set: Optional[ReferenceSet] = None,
        project_key: Optional[str] = None,
        after_tab_created: Optional[Callable[["_DocTab"], None]] = None,
    ) -> Document:
        scene = CanvasScene(document)
        # Off-thread pre-warm progress (D1/D2): each scene reports its own warm; the
        # slots guard on the active tab so a background tab's warm never drives the
        # shared indicator/transport.
        scene.prewarmStarted.connect(self._on_prewarm_started)
        scene.prewarmAdvanced.connect(self._on_prewarm_advanced)
        scene.prewarmFinished.connect(self._on_prewarm_finished)
        stack = GuardedUndoStack(self._guard, self)
        self._undo_group.addStack(stack)
        view = Canvas_View(scene, stack)
        view.set_gesture_guard(self._guard)
        # (REQ-IS-UI-026): watch this viewport's left-button press/release
        # to suppress the feedback squares for the life of a stroke. Never
        # consumes the event (Main_Window.eventFilter always returns False),
        # so every click/drag still reaches the view underneath unchanged.
        view.viewport().installEventFilter(self)
        view.colorPicked.connect(self._on_color_picked)
        # (REQ-IS-UI-008/-012): the plain-wheel / unmodified-middle-click
        # Favourites travel binds to the same shared model the colour hub uses.
        view.set_favourites_model(self._favourites)
        view.floatingStateChanged.connect(self._on_floating_state_changed)
        view.lockedLayerEditRejected.connect(self._notify_layer_locked)
        view.outOfDocumentClickRejected.connect(self._notify_out_of_document)
        view.nonEditableLayerEditRejected.connect(self._notify_layer_not_editable)
        view.toolRunNoChange.connect(self._notify_tool_run_no_change)
        view.set_menu_hook(self._open_colour_hub)
        # (REQ-IS-UI-010/-014/-016): the Ctrl frame gestures route through
        # the shipped frame-selection path / the shipped undoable add-frame
        # command — this view builds no domain result of its own (Article I).
        view.frameNavigationRequested.connect(self._navigate_to_frame)
        view.addFrameRequested.connect(self._on_canvas_add_frame_requested)
        # A drop delivered straight to the canvas viewport is routed
        # through the same handler as Main_Window.dropEvent (REQ-DDI-UI-001).
        view.set_drop_router(self._route_dropped_files)
        # T-DRAW-01/REQ-P10-UI-025: bind this tab's branch-recording sink at
        # construction, mirroring set_undo_stack's own tab-construction /
        # tab-switch / branch-switch-or-merge binding points (see
        # _on_tab_changed and _on_branch_document_switched below) — every
        # drawing tool routes through this so a stroke lands in the active
        # branch's op-log instead of being silently dropped at merge.
        view.set_recording(self._branching_session.record_traces, document)
        if reference_set is None:
            reference_set = ReferenceSet()
        if project_key is None:
            # No path is known yet (a new, unsaved document) — a stable
            # synthetic id, never the tab's index or the document's identity,
            # both of which can move.
            project_key = uuid.uuid4().hex
        record = _DocTab(
            document,
            scene,
            view,
            stack,
            reference_set=reference_set,
            project_key=project_key,
        )
        self._tabs_data.append(record)
        # The tab now exists (has a project_key and a
        # document.prefs to resolve against) but nothing has bound or used
        # its reference set yet — exactly where the ordering clause places
        # the update-prompt pass, when the caller (open_document) supplies
        # one. Every other caller of this method passes ``None`` and this is
        # a no-op, so their reference set (empty, absent an editable library
        # mismatch) is unaffected.
        if after_tab_created is not None:
            after_tab_created(record)
        # Bind this tab's real, durable set to the reuse
        # panel now, under its project_key, so the resolve-/shared-state
        # indicators (REQ-P11-UI-021) are computed over what the application
        # actually holds rather than a set only a test ever bound.
        self._asset_reuse_panel.set_project_reference_set(
            record.project_key, record.reference_set
        )
        # Attach this tab's Phase-9 visual aids and wrap the view with rulers before
        # the tab is shown (setCurrentIndex fires _on_tab_changed, which binds them).
        container = self._create_tab_aids(record)
        index = self._tab_widget.addTab(container, title)
        self._tab_widget.setCurrentIndex(index)
        self._apply_theme_to_scene(scene)
        view.set_tool(self._tools[self._active_tool_id])
        view.set_active_color(self._active_color)
        view.set_active_index(self._active_index)
        self._bind_symmetry_panel(record)
        self._apply_modes_to(record)
        self._bind_palette_workflows(record)
        # FIX 2 (2026-08-24 field defect): fit every new/opened document into
        # its pane, not just the launch document -- avoids a launch-only
        # special case. For the very first (pre-``show()``) document this fits
        # against the not-yet-real viewport and is corrected once more by
        # ``apply_first_launch_layout()``; for every later tab the window is
        # already shown and sized, so this fit is already correct.
        view.fit()
        return document

    def _bind_symmetry_panel(self, record: "_DocTab") -> None:
        """Rebind the Symmetry_Panel's spinbox ranges to ``record``'s document (D-28).

        A resize/tab-switch must never keep a stale, now out-of-bounds user
        position (``Symmetry_Panel.set_canvas_size`` itself resets to the
        unset/centre default); the shell's own tracked override is reset in
        step so ``_apply_modes_to`` pushes the same fresh ``None``.
        """
        self._symmetry_panel.set_canvas_size(
            record.document.width, record.document.height
        )
        self._symmetry_axis_pos = None

    def apply_default_launch_geometry(self) -> None:
        """Give the window an explicit default size, once, BEFORE ``show()``.

        FIX 1 (2026-08-24 field defect, RC-1 follow-up on the earlier FIX 1).
        The launcher (``ui/app.py``) calls this exactly once, immediately
        before :meth:`show`, and :meth:`apply_first_launch_layout` (below)
        still runs immediately after it — sizing the window has to precede
        distributing its width between the centre pane and the docks, or the
        dock split has nothing real to divide.

        Without this method the window was never given an explicit size at
        all: Qt fell back to its layout hint, which is far narrower than any
        real desktop and starves ``CANVAS_PANE_WIDTH_RATIO`` regardless of how
        the docks are split (a ratio of a too-small width is still too small).

        Reads ``QGuiApplication.primaryScreen().availableGeometry()`` —
        deliberately the *available* geometry (excludes the OS taskbar/dock),
        not the full screen — and targets ``_DEFAULT_LAUNCH_SIZE_RATIO`` of
        it, centred within it. The target is clamped on both ends so it can
        never exceed the available geometry (this window is never larger than
        the usable screen) nor fall below ``self.minimumSizeHint()`` (this
        window is never smaller than its own contents demand — if that hint
        itself exceeds the available geometry, the available geometry wins;
        Qt cannot show a window larger than the screen regardless of what this
        method requests).

        No-op when no screen is reported (``QGuiApplication.primaryScreen()``
        returns ``None``) — an offscreen/headless platform with zero screens
        is possible under test, and in that case Qt's own layout-hint sizing
        (the prior, pre-FIX-1 behaviour) is the honest fallback rather than a
        guess at dimensions this method has no way to ground.
        """
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        hint = self.minimumSizeHint()
        target_width = round(available.width() * _DEFAULT_LAUNCH_SIZE_RATIO)
        target_height = round(available.height() * _DEFAULT_LAUNCH_SIZE_RATIO)
        target_width = max(hint.width(), target_width)
        target_height = max(hint.height(), target_height)
        # Final clamp: the available screen geometry is the hard ceiling,
        # applied AFTER the minimum-size floor above, so a minimum size that
        # itself exceeds the screen degrades to "as large as the screen
        # allows" rather than requesting an off-screen window.
        target_width = min(target_width, available.width())
        target_height = min(target_height, available.height())
        x = available.x() + max(0, (available.width() - target_width) // 2)
        y = available.y() + max(0, (available.height() - target_height) // 2)
        self.setGeometry(x, y, target_width, target_height)

    def apply_first_launch_layout(self) -> None:
        """Size the docks and fit the active document, once, right after ``show()``.

        FIX 1 + FIX 2 (2026-08-24 field defect). The launcher (``ui/app.py``)
        calls this exactly once, immediately after :meth:`show`. Order is load
        bearing both within and across the two steps:

        * ``resizeDocks()`` before the window is shown is a documented Qt
          no-op (there is no real geometry yet to redistribute) — this is why
          the caller must invoke this method AFTER ``show()``, not before.
        * The active document is re-fitted only AFTER the dock widths are set,
          because fitting into the still-unresized (pre-FIX-1) pane would fit
          to the wrong viewport.
        * ``self.width()`` immediately after ``show()`` still reads a
          transitional pre-layout value (observed: 926 vs. the settled 1140 on
          the probe's 8th-gen offscreen run) — ``show()`` schedules the real
          layout pass but does not block for it. One ``processEvents()`` call
          flushes that pending pass so the width this method reads, and hands
          to ``resizeDocks``, is the one the user (and the probe) actually
          sees.
        * FIX 3 (2026-08-24 field defect, follow-up): ``resizeDocks()`` itself
          does not settle in one pass either — observed taking a SECOND
          transitional width (255 px) before the active view's true, final
          viewport width (375 px) is reached. Fitting against the transitional
          width leaves the document under-covering the viewport (a fit()
          computed for a too-narrow viewport is too-far-zoomed-out once the
          viewport finishes growing). ``_settle_width()`` below flushes events
          until ``self.width()`` stops moving (bounded, so a genuinely
          never-settling layout cannot hang startup) before ``fit()`` reads
          the final geometry.
        """
        QApplication.processEvents()
        self._apply_initial_dock_layout()
        self._settle_width()
        if self._active_view is not None:
            self._active_view.fit()

    def _settle_width(
        self, *, max_iterations: int = _LAYOUT_SETTLE_MAX_ITERATIONS
    ) -> None:
        """Flush pending layout passes until ``self.width()`` stops changing.

        FIX 3 (2026-08-24 field defect): a bounded loop, never an unconditional
        wait — see ``apply_first_launch_layout``'s docstring for why a single
        ``processEvents()`` after ``resizeDocks()`` is not always enough.
        """
        previous_width: Optional[int] = None
        for _ in range(max_iterations):
            QApplication.processEvents()
            current_width = self.width()
            if current_width == previous_width:
                return
            previous_width = current_width

    def _apply_initial_dock_layout(self) -> None:
        """Give the central pane ``CANVAS_PANE_WIDTH_RATIO`` of the window width.

        The remainder goes to the right-hand docks only (FIX 1). The left side
        is untouched by design: it carries no dock at all — ``self._toolbar``
        is a ``QToolBar`` in ``Qt.ToolBarArea.LeftToolBarArea`` (see
        ``_build_toolbar``), sized by its own contents, not by this method, and
        the user confirmed that width is fine.

        Forward guard: a no-op once ``self._dock_layout_restored`` is set by a
        future saved-arrangement restore — today nothing restores one, so this
        default always applies (not a behaviour change).
        """
        if self._dock_layout_restored:
            return
        # FIX 3 (2026-08-24 field defect): split the width actually AVAILABLE
        # to the dock area, not the whole window. ``self.width()`` includes
        # ``self._toolbar`` (LeftToolBarArea, untouched by this method -- see
        # above), so splitting the raw window width let the toolbar's fixed
        # footprint silently eat into the centre pane's promised
        # ``CANVAS_PANE_WIDTH_RATIO`` share; subtracting it here is what makes
        # the ratio this method targets the ratio the probe/user actually see.
        width = self.width() - self._toolbar.width()
        if width <= 0:
            return
        right_width = max(1, round(width * (1.0 - CANVAS_PANE_WIDTH_RATIO)))
        # FIX 1 (2026-08-24 field defect, RC-1 follow-up): on a window too
        # narrow for the ratio's share to clear the tab group's own floor
        # (``_WORKFLOW_DOCK_MIN_WIDTH_PX``, enforced by ``setMinimumWidth`` on
        # every workflow panel), Qt's layout would silently re-inflate
        # ``right_width`` back up to that floor regardless of what is
        # requested here -- an implicit clamp this method's own request would
        # then misrepresent. Requesting the floor explicitly makes that
        # degradation an intentional, visible choice: the right column takes
        # exactly its floor and the centre pane gets every remaining pixel,
        # never an unrequested squeeze the code silently allowed to happen.
        # With ``_DEFAULT_LAUNCH_SIZE_RATIO`` sizing the window before this
        # method runs (see ``apply_default_launch_geometry``), this branch is
        # only reached on a screen too small for that sizing to clear the
        # floor on its own.
        right_width = max(right_width, _WORKFLOW_DOCK_MIN_WIDTH_PX)
        right_docks = [
            dock
            for dock in self.findChildren(QDockWidget)
            if self.dockWidgetArea(dock) == Qt.DockWidgetArea.RightDockWidgetArea
            and dock.isVisible()
        ]
        if not right_docks:
            return
        self.resizeDocks(
            right_docks,
            [right_width] * len(right_docks),
            Qt.Orientation.Horizontal,
        )

    def _add_workflow_dock(self, widget: QWidget) -> QDockWidget:
        """Add a workflow widget as a dock tabified with the palette.

        FIX 3 (2026-08-24 field defect): cap the panel's content-derived
        minimum width so this tab group can shrink to FIX 1's
        ``CANVAS_PANE_WIDTH_RATIO`` split instead of flooring the whole
        right-hand area at its widest member's ``minimumSizeHint()``. This is
        the single choke point every workflow dock passes through, so the
        override is applied exactly once, here — never per-panel.
        """
        widget.setMinimumWidth(_WORKFLOW_DOCK_MIN_WIDTH_PX)
        dock = QDockWidget(self)
        dock.setWidget(widget)
        self._frame_dock(dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        self.tabifyDockWidget(self._palette_dock, dock)
        return dock

    @staticmethod
    def _frame_dock(dock: QDockWidget) -> None:
        """Give ``dock`` its pixel-chrome frame and bottom-corner ornaments.

        The one call every dock-creation site makes right after ``setWidget``
        (REQ-VI-UI-007, -010). The panel keeps its identity inside the frame;
        reach it with :func:`dock_content`, never ``dock.widget()``.
        """
        install_dock_frame(dock)
        reserve_ornament_band(dock)
        install_ornaments(dock, DOCK_CORNERS)

    def _bind_palette_workflows(self, record: "_DocTab") -> None:
        """Point the palette editor / cycling / dither surfaces at ``record``."""
        palette = record.document.palette
        self._shown_palette, self._shown_colors = palette, palette.colors()
        self._palette_panel.set_palette(palette)
        self._palette_editor.set_active_color(self._active_color)
        self._palette_editor.set_context(palette, record.stack, self._on_palette_edited)
        self._cycling_panel.stop()
        self._cycling_panel.set_palette(palette)
        self._dither_tool.set_palette(palette)
        # Bind the layer panel to this tab's document + undo stack; the
        # tree-changed hook recomposites THIS tab's scene only (state isolation,
        # UI-014). Each tab owns its own document tree, QUndoStack and composite.
        scene = record.scene
        # Structural ops recomposite the whole stack (refresh_all); attribute ops
        # scope to the visible viewport (refresh_visible, D2) and a live opacity
        # drag is throttled to one recomposite/frame (refresh_visible_throttled, D3).
        self._layer_panel.set_context(
            record.document,
            record.stack,
            scene.refresh_all,
            scene.refresh_visible,
            scene.refresh_visible_throttled,
            scene.begin_opacity_drag,
        )
        self._bind_animation(record)
        self._bind_tilemap(record)
        self._bind_automation(record)
        self._refresh_mode_ui()

    def _bind_animation(self, record: "_DocTab") -> None:
        """Point the timeline / playback / onion / tag surfaces at ``record``.

        Binds each shared animation panel to this tab's document + undo stack and
        syncs them to the tab's persisted active frame (state isolation).
        Playback is stopped on rebind so a timer never advances the wrong tab.
        """
        document = record.document
        stack = record.stack
        scene = record.scene
        self._playback_controls.stop()
        self._timeline_panel.set_context(
            document, stack, self._on_timeline_frames_changed
        )
        self._frame_tags_panel.set_context(
            document, stack, self._on_timeline_tags_changed
        )
        self._playback_controls.set_context(
            self._frame_durations, lambda: self._active_frame
        )
        # Bind the transport's off-thread warm to THIS tab's scene (D1/D2).
        self._playback_controls.set_prewarm_context(
            scene.is_frame_warm, scene.prewarm_frames
        )
        # Sync the shared panels to this tab's persisted active frame.
        self._active_frame = scene.frame_index
        self._timeline_panel.select_frame(scene.frame_index)
        self._layer_panel.set_frame_index(scene.frame_index)
        self._onion_controls.settingsChanged.emit(self._onion_controls.settings())

    def _frame_durations(self) -> List[int]:
        """Return the active document's per-frame ``duration_ms`` (authoritative)."""
        document = self.active_document()
        if document is None:
            return []
        return [frame.duration_ms for frame in document.frames]

    # -- animation slots (REQ-P5-UI-002/-008/-011/-014) -----------

    def _on_frame_selected(self, index: int) -> None:
        """Select the active (canvas-displayed) frame on a timeline click (no undo)."""
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        record.view.commit_active_float()
        self._active_frame = index
        record.scene.set_frame_index(index, scrub=False)
        self._layer_panel.set_frame_index(index)
        record.view.viewport().update()

    def _navigate_to_frame(self, index: int) -> None:
        """Route a Ctrl+wheel / Ctrl+middle-click frame gesture to frame selection.

        REQ-IS-UI-010/-014, through the shipped frame-selection path — the
        same update a timeline click performs (:meth:`_on_frame_selected`) —
        then syncs the timeline's own highlight, mirroring
        :meth:`_on_frame_advanced`'s playback pattern. Pushes no command
        (frame navigation is view state).
        """
        if self._guard.refuses_command():
            return
        self._on_frame_selected(index)
        self._timeline_panel.select_frame(index)

    def _on_canvas_add_frame_requested(self) -> None:
        """Add a frame after the active one on a Ctrl+left-click on the canvas.

        REQ-IS-UI-016, through the same shipped undoable ``FrameCommand`` /
        ``make_add_frame_command`` the timeline's own Add-Frame toolbar
        action uses (``Timeline_Panel._on_add``). A no-op, never raising, with
        no active tab or when the document is already at ``MAX_FRAMES``.
        """
        record = self.active_tab()
        if record is None:
            return
        try:
            command = record.document.make_add_frame_command(
                after_index=self._active_frame
            )
        except DocumentError:
            return
        record.stack.push(
            FrameCommand(command, self._on_canvas_frame_added, self.tr("Add Frame"))
        )

    def _on_canvas_frame_added(self) -> None:
        """Run the Ctrl+left-click ``FrameCommand``'s Qt-side follow-up.

        Mirrors ``Timeline_Panel._refresh`` — recomposite + rebuild the
        timeline strip so it reflects the new frame.
        """
        self._on_timeline_frames_changed()
        self._timeline_panel.rebuild()

    def _on_frame_scrubbed(self, index: int) -> None:
        """Scrub on a timeline drag, showing the frame under the cursor (no undo)."""
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        self._active_frame = index
        record.scene.set_frame_index(index, scrub=True)
        record.view.viewport().update()

    def _on_frame_advanced(self, index: int) -> None:
        """Advance the displayed frame on a playback tick (scrub-fast, onion off).

        On a cold frame the scene holds the display and warms it off-thread (D1/D2);
        the transport waits and this slot only advances the timeline/view once the
        frame is actually shown, so the marker never runs ahead of a blank frame.
        """
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        displayed = record.scene.set_frame_index(index, scrub=True, block_on_miss=False)
        if not displayed:
            return
        self._active_frame = index
        self._timeline_panel.select_frame(index)
        record.view.viewport().update()

    def _on_playback_active(self, active: bool) -> None:
        """Suppress onion skinning while playback is active.

        On halt (Stop / Pause / end) cancel any in-flight off-thread warm (D2).
        """
        record = self.active_tab()
        if record is not None:
            record.scene.set_playing(active)
            if not active:
                record.scene.cancel_prewarm()

    def _on_prewarm_started(self, total: int) -> None:
        """Show the pre-warm indicator for the active scene's cold-frame warm (D1)."""
        record = self.active_tab()
        if record is None or self.sender() is not record.scene:
            return
        self._prewarm_indicator.start(total)

    def _on_prewarm_advanced(self, index: int, done: int, total: int) -> None:
        """Update pre-warm progress and stream the frame to the transport (D2)."""
        record = self.active_tab()
        if record is None or self.sender() is not record.scene:
            return
        self._prewarm_indicator.set_progress(done, total)
        self._playback_controls.notify_frame_ready(index)

    def _on_prewarm_finished(self) -> None:
        """Hide the pre-warm indicator (warm complete or cancelled, D1)."""
        self._prewarm_indicator.finish()

    def _on_onion_settings(self, settings: OnionSettings) -> None:
        """Apply the onion view settings to the active scene (live, no undo)."""
        record = self.active_tab()
        if record is None:
            return
        record.scene.set_onion_settings(
            settings.enabled,
            settings.prev_count,
            settings.next_count,
            settings.tint_prev,
            settings.tint_next,
        )

    def _on_play_tag(self, tag: object) -> None:
        """Play a named animation over a tag's range/mode (REQ-P5-UI-014)."""
        from pixelart_creator.logic.animation import FrameTag

        if isinstance(tag, FrameTag):
            self._playback_controls.play_tag(tag)

    def _on_timeline_frames_changed(self) -> None:
        """Handle the ``FrameCommand`` follow-up after a structural frame op.

        Invalidate the per-frame composite cache + recomposite the active frame,
        and re-sync the layer panel's frame index. The timeline rebuilds itself.

        An undo or redo can shorten the frame list while the timeline still
        holds the old active index (it clamps only when it rebuilds, after this),
        so the index is brought into the document's range before it is shared.
        """
        record = self.active_tab()
        if record is None:
            return
        last = len(record.document.frames) - 1
        index = min(self._timeline_panel.active_index, last)
        self._active_frame = index
        record.scene.refresh_frames(index)
        self._layer_panel.set_frame_index(index)
        record.view.viewport().update()

    def _on_timeline_tags_changed(self) -> None:
        """Handle the ``FrameCommand`` follow-up after a tag op (re-render spans)."""
        self._timeline_panel.rebuild()

    def _on_project_prefs_changed(self) -> None:
        """Handle a project confirmation preference set or restored to its default.

        A preference is not document content (REQ-P5-DATA-004): no recomposite,
        no undo entry — ``ui/project_prefs_actions.py`` has already assigned
        the new value directly onto the active document's ``prefs`` by the
        time this fires. A further step: write the
        active tab's current record through the decision journal, so the
        journal is never staler than the file — the precondition the whole
        journal-wins-per-key precedence rule in ``open_document`` rests on. A
        no-op for a never-saved tab (``record.file_path is None``) or when no
        tab is active, matching every other journal-write site in this class.
        """
        record = self.active_tab()
        if record is not None:
            self._write_decision_journal_record(record)

    def _apply_modes_to(self, record: _DocTab) -> None:
        """Push the shell's Phase-2 drawing modes onto a tab's view/scene."""
        view = record.view
        view.set_symmetry_axis(self._symmetry_axis)
        view.set_symmetry_pos(self._symmetry_axis_pos)
        view.set_pixel_perfect(self._pixel_perfect)
        view.set_snap_enabled(self._snap)
        view.set_grid_enabled(self._grid_action.isChecked())
        view.reassert_no_antialiasing()
        set_tiled_mode(record.scene, view, self._tiled)

    def close_document(self, index: int) -> None:
        """Close the document tab at ``index``."""
        if not 0 <= index < len(self._tabs_data):
            return
        self._end_gestures_before_leaving()
        # Stop any playback so the timer never advances a closed document.
        self._playback_controls.stop()
        record = self._tabs_data.pop(index)
        self._checkpoint_session.discard(record.stack)
        # Close any extra views onto this document's scene before it is dropped
        # (they share the closing scene; a stale view must not outlive it).
        self._multi_view.close_all()
        # Tear down the scene's off-thread warm pool before dropping it (D2).
        record.scene.shutdown_prewarm()
        self._undo_group.removeStack(record.stack)
        self._tab_widget.removeTab(index)
        # A closed stack keeps its parent, so its steps, a jump's whole document
        # among them, are released here.
        record.stack.clear()
        # Release this tab's update-prompt session
        # memory, keyed by project_key now that decide()/resolve_library_edits
        # scope the bucket that way (bounds retention; not required for
        # correctness — see forget_session's own docstring).
        Asset_Update_Prompt_Dialog.forget_session(
            record.document.prefs, record.project_key
        )

    def shutdown_prewarm(self) -> None:
        """Deterministically tear down every off-thread warm in the window (D2/D4).

        A window-level, idempotent shutdown that drains and releases each tab's
        canvas pre-warm pool + signal carrier, the shared tilemap canvas's
        off-thread chunk-warm pool + carrier, AND the export controller's worker
        pool + carrier (REQ-P7-UI-010). It does not rely on the Qt event loop, so
        it is safe to call directly — from :meth:`closeEvent`, and by tests in a
        teardown fixture to guarantee no worker thread or connected carrier survives
        a :class:`MainWindow` past its use.
        """
        # Phase-10 Slice C: stop the real-time worker FIRST — it is the ONLY off-GUI-
        # thread network worker in the window (a live transport + poll loop), and it
        # must be stopped, its connection closed on the worker thread, and the thread
        # joined (bounded) BEFORE the dependent live-cursor overlays / scenes are torn
        # down. Its shutdown() is idempotent + event-loop-free and releases the carrier,
        # so no worker thread or socket survives into a later GC cycle (the recurring
        # PySide6 cross-thread GC-of-Qt-C++ xdist native segfault — worse here with a
        # live socket). Ordered before every dependent teardown below.
        self._realtime_session.shutdown()
        for record in self._tabs_data:
            record.scene.shutdown_prewarm()
        # The tilemap canvas is a single window-level widget (not per-tab); tear its
        # off-thread chunk warm down here so closeEvent covers it too (D4).
        self._tilemap_canvas.shutdown_warm()
        # The export worker pool + carrier is a single window-level resource; tear it
        # down here so closeEvent covers it too (REQ-P7-UI-010). Idempotent, event-
        # loop-free — no export worker or signal carrier survives into GC.
        self._export_controller.shutdown()
        # The automation worker pool + carrier is likewise a single window-level
        # resource; tear it down here so closeEvent covers it too (REQ-P8-UI-011).
        # Idempotent, event-loop-free — no automation worker or signal carrier
        # survives into a later GC cycle (the Phase-5 xdist-segfault guard).
        self._automation_controller.shutdown()
        # The Phase-10 cloud worker pool + carrier is likewise a single window-level
        # resource; stop the autosave timer FIRST (so no tick submits a job after
        # teardown) then tear the controller down here so closeEvent covers it too
        # (REQ-P10-UI-005). Idempotent, event-loop-free — no cloud worker or signal
        # carrier survives into a later GC cycle (the Phase-5/6/9 xdist-segfault
        # guard). The Cloud_Session holds only a Qt-free port reference (no thread).
        self._autosave_timer.stop()
        self._cloud_controller.shutdown()
        # The Phase-14 assistant controller is likewise a single window-level worker
        # pool + carrier; tear it down here so closeEvent covers it too
        # (REQ-P14-UI-004). Idempotent, event-loop-free — it releases any worker
        # blocked on a pending tiered-safety confirmation (deny) and joins the thread,
        # so no assistant worker or signal carrier survives into a later GC cycle (the
        # recurring xdist-segfault guard).
        self._assistant_controller.shutdown()
        # Phase-9 aids own no worker threads (non-destructive view state), but their
        # separate top-level windows must not outlive the shell: close the extra
        # document views and the reference board deterministically (idempotent).
        self._multi_view.close_all()
        self._reference_board.close()

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        """Tear down every scene's off-thread warm pool before the window closes.

        A running pool must not be destroyed with a task in flight, so each scene's
        warm is cancelled, awaited (bounded) and its carrier released here (D2).
        """
        self._playback_controls.stop()
        self.shutdown_prewarm()
        # Uninstall the REQ-IS-UI-006 focus guard so a closed window's filter
        # does not keep intercepting keys on a QApplication instance that
        # outlives it (e.g. a test process constructing several Main_Window
        # instances against one shared QApplication).
        self._app.removeEventFilter(self._shortcut_focus_guard)
        super().closeEvent(event)

    def active_tab(self) -> Optional[_DocTab]:
        """Return the active tab record, or ``None`` if no document is open."""
        index = self._tab_widget.currentIndex()
        if 0 <= index < len(self._tabs_data):
            return self._tabs_data[index]
        return None

    def active_document(self) -> Optional[Document]:
        """Return the active document, or ``None``."""
        record = self.active_tab()
        return record.document if record is not None else None

    @staticmethod
    def _edit_target(
        record: _DocTab, written: Optional[PixelBuffer] = None
    ) -> Optional[EditTarget]:
        """Return where an edit on ``record``'s active layer lands (`REQ-P10-UI-025`).

        ``written`` is the buffer the edit writes; leave it out for an edit
        that works on the active layer itself. ``None`` when ``written`` is a
        mask, a layer's or a group's. A branch record carries no mask: its
        pixels are read from the named layer's own buffer, so a record for a
        mask edit would hold pixels the edit never changed, and a merge would
        put them back over another branch's work.

        The context — which frame and which layer track an edit landed on —
        exists only in the UI, which holds the active ``Document``: no ``logic/``
        factory has it intrinsically, so every
        `main_window.py` call site that reaches a ``PixelEdit`` supplies it
        from here. ``None`` only when the active layer has not been minted a
        stable id yet (``layer_id == 0``, the documented *unminted* sentinel,
        ``logic/document.py:264``, ``:1729``) — passing ``0`` through would
        either be refused outright (`EditTarget.__post_init__`) or, worse,
        resolve to a real node in frame 0 — so an unminted layer's edits are reported
        honestly as
        ``unaccounted`` (`REQ-P10-UI-026`) instead of guessed.
        """
        layer = record.scene.active_layer()
        if written is not None and written is not layer.buffer:
            return None
        if layer.layer_id <= 0:
            return None
        return EditTarget(frame_index=record.scene.frame_index, layer_id=layer.layer_id)

    # -- drag-and-drop import (REQ-DDI-UI-001..008) -----------------------

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        """Accept a drag that carries at least one local file URL (UI-001)."""
        mime = event.mimeData()
        if mime.hasUrls() and any(url.isLocalFile() for url in mime.urls()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        """Capture the dropped local file paths and route them (UI-001/-008)."""
        mime = event.mimeData()
        if not mime.hasUrls():
            event.ignore()
            return
        paths = [url.toLocalFile() for url in mime.urls() if url.isLocalFile()]
        event.acceptProposedAction()
        # A zero-file drop is a no-op (SC-U008-5); otherwise route each path.
        self._route_dropped_files(paths)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Track a stroke's left-button span on a painting viewport (REQ-IS-UI-026).

        Installed on every tab's ``Canvas_View.viewport()`` (``_add_document_tab``).
        Toggles ``self._stroke_active``, consumed by ``_set_active_color`` /
        ``_on_tool_action`` to suppress the feedback squares for the life of a
        stroke — never consumes the event itself (always falls through to
        ``super().eventFilter``), so every click and drag still reaches the
        view underneath in full, exactly like ``Cursor_Feedback_Overlay``'s own
        filter on the same viewport.
        """
        if (
            isinstance(event, QMouseEvent)
            and event.button() == Qt.MouseButton.LeftButton
        ):
            if event.type() == QEvent.Type.MouseButtonPress:
                self._stroke_active = True
            elif event.type() == QEvent.Type.MouseButtonRelease:
                self._stroke_active = False
        return super().eventFilter(watched, event)

    def _route_dropped_files(self, paths: List[str]) -> None:
        """Route each dropped path by classified TYPE, in stable order (UI-002/-008).

        Routing is by file TYPE (REQ-DDI-DATA-003), never by drop location.
        Each file is guarded so one bad file surfaces a notice and never aborts the
        batch or crashes the app (REQ-DDI-UI-006/-007, NFR-9). Multiple palettes
        replace sequentially — the last dropped palette wins.
        """
        for path in paths:
            file_type = classify(path)
            try:
                if file_type is FileType.IMAGE:
                    self._import_image_drop(path)
                elif file_type is FileType.PROJECT:
                    self._import_project_drop(path)
                elif file_type is FileType.PALETTE:
                    self._import_palette_drop(path)
                else:
                    self._notify_unsupported(path)
            except (FileImportError, ProjectIOError) as exc:
                # Corrupt / malformed / oversized / invalid project → error notice,
                # state left intact, batch continues (REQ-DDI-UI-007, SC-U008-3).
                # The KIND of the file picks the notice, never the exception type:
                # a dropped project that cannot be opened gets the open notice.
                if file_type is FileType.PROJECT:
                    self._notify_open_error(path, exc)
                else:
                    self._notify_import_error(path, exc)

    def _import_image_drop(self, path: str) -> None:
        """IMAGE drop → decode to RGBA and open as a NEW document tab (UI-003).

        Decodes via ``ui/image_import.decode_image`` (QImage, ADR-0010) into an
        RGBA :class:`PixelBuffer`, wraps it in a new :class:`Document`, and opens it
        as a new tab through the shipped ``_add_document_tab`` machinery — **never**
        as a layer on the active document. The source file is not modified.
        """
        buffer = decode_image(path)
        document = Document.from_buffer(buffer, name=Path(path).stem or "Imported")
        self._add_document_tab(document, Path(path).name)

    def _import_project_drop(self, path: str) -> None:
        """PROJECT drop → open, replacing the active doc with a dirty guard (UI-004).

        If the active document has unsaved changes, prompt Save / Discard / Cancel
        first: Cancel aborts (this file only); Save persists then opens; Discard
        opens without saving. The dropped project then **replaces** the previously
        active document (its tab is closed once the project opens).
        """
        record = self.active_tab()
        previous_index = self._tab_widget.currentIndex()
        if record is not None and not record.stack.isClean():
            # The three buttons carry the application's own words, never the
            # platform theme's (it renames Discard on macOS and GNOME).
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle(self.tr("Unsaved Changes"))
            box.setText(
                self.tr(
                    "The current document has unsaved changes. Save it before "
                    "opening the dropped project?"
                )
            )
            save_button = box.addButton(
                self.tr("Save"), QMessageBox.ButtonRole.AcceptRole
            )
            box.addButton(self.tr("Discard"), QMessageBox.ButtonRole.DestructiveRole)
            cancel_button = box.addButton(
                self.tr("Cancel"), QMessageBox.ButtonRole.RejectRole
            )
            box.setDefaultButton(save_button)
            box.setEscapeButton(cancel_button)
            box.exec()
            clicked = box.clickedButton()
            if clicked is cancel_button or clicked is None:
                return  # abort: leave everything unchanged (SC-U004-3)
            if clicked is save_button and not self._save_for_guard(record):
                return  # a cancelled or failed save must not lose the unsaved work
        self.open_document(path)
        # REPLACE the previously active document: the project opened in a new tab
        # (now current); close the old tab, if any (indices below the new one are
        # unaffected — the new tab was appended last).
        if record is not None and 0 <= previous_index < len(self._tabs_data):
            self.close_document(previous_index)

    def _import_palette_drop(self, path: str) -> None:
        """PALETTE drop → replace the active palette as ONE undoable command (UI-005).

        Parses the ``.gpl`` / ``.hex`` / ``.pal`` via the Qt-free
        ``data/palette_import.load_palette`` and replaces the active document's
        palette **in place** as a single :class:`LogicCommand` on the tab's undo
        stack, so one Undo restores the prior palette (``apply ∘ undo = identity``,
        SC-U005-4). No open document → a graceful no-op with a notice (SC-U005-5).
        """
        record = self.active_tab()
        if record is None:
            self._notify_no_document()
            return
        new_colors = load_palette(path).colors()
        palette = record.document.palette
        before = palette.colors()
        label = self.tr("Load Palette")
        command = history.FunctionCommand(
            do=lambda: palette.replace(new_colors),
            undo=lambda: palette.replace(before),
            label=label,
        )
        record.stack.push(
            LogicCommand(
                command,
                self._on_palette_edited,
                label,
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )

    def _save_for_guard(self, record: _DocTab) -> bool:
        """Save ``record`` for the dirty guard; ``False`` if it was not saved.

        The same save as File > Save (:meth:`_save_tab`). ``False`` means the
        user cancelled or the save failed, so the caller aborts the open rather
        than silently discard unsaved work (REQ-DDI-UI-004, Save branch).
        """
        return self._save_tab(record, ask_name=False)

    def _notify_unsupported(self, path: str) -> None:
        """Non-blocking notice that a dropped file's type is unsupported (UI-006)."""
        self.statusBar().showMessage(
            self.tr("Unsupported file type: %1").replace("%1", Path(path).name),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_press_refused(self) -> None:
        """Say why a press did nothing: a job is writing (REQ-P1-UI-027)."""
        self.statusBar().showMessage(
            self.tr("A job is changing the drawing. Press again when it has finished."),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_layer_locked(self) -> None:
        """Non-blocking notice that a mask attach/edit/remove was refused.

        The target layer is locked (D-05, REQ-P4-LOGIC-010); unlock it from
        its row's lock toggle (REQ-P4-UI-004) to edit it.
        """
        self.statusBar().showMessage(
            self.tr("Layer is locked."),
            UI_NOTICE_DURATION_MS,
        )

    def _refuse_uneditable_target(self, record: _DocTab) -> bool:
        """Refuse, with one notice, a command whose target cannot be edited.

        The target is the layer or group whose mask is being edited, else the
        active layer. The lock is asked first and has its own notice
        (REQ-P4-LOGIC-010, REQ-P4-LOGIC-016). Then the brush's question is
        asked, which refuses the pixels of a reference or smart layer
        (REQ-P4-LOGIC-013, REQ-P4-UI-010, REQ-P4-LOGIC-014, REQ-P4-UI-011).
        Returns ``True`` when the caller must do nothing: no dialog, no command.
        """
        if record.scene.is_active_locked():
            self._notify_layer_locked()
            return True
        if not record.scene.is_active_editable():
            self._notify_layer_not_editable()
            return True
        return False

    def _notify_last_frame_removal_refused(self) -> None:
        """Non-blocking notice that a last-frame removal was refused (D-22).

        A document must keep at least one frame (``Document._ensure_frame_removable``);
        asking Yes/No when the answer cannot change that outcome was worse than
        not asking, so the timeline grid's Ctrl+right-click on the last
        remaining frame reaches here instead of a confirmation dialog.
        Follows the ``_notify_layer_locked`` precedent.
        """
        self.statusBar().showMessage(
            self.tr(
                "This is the last remaining frame; a document must keep at least one."
            ),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_out_of_document(self) -> None:
        """Non-blocking notice that a click landed outside the document (FIX 5).

        Follows the ``_notify_layer_locked`` precedent exactly: the click is
        refused (no stroke armed, no undo entry) and this status-bar message
        makes the refusal visible instead of silent.
        """
        self.statusBar().showMessage(
            self.tr("Click was outside the document."),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_layer_not_editable(self) -> None:
        """Non-blocking notice that the active layer is reference/smart (SC-U006-8).

        REQ-P3-UI-006 clause 5: locked, reference and smart are three distinct
        non-editable classes; ``_notify_layer_locked`` above already covers
        the locked case, this covers the other two — neither may refuse
        silently.
        """
        self.statusBar().showMessage(
            self.tr("This layer cannot be edited directly."),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_tool_run_no_change(self) -> None:
        """Non-blocking notice that a completed pick's tool run changed nothing.

        REQ-P3-UI-006 clause 6: an explicit, deliberate gesture (e.g. a flood
        fill picking the colour already filling that region) must never
        answer with silence even when it changed no pixel and pushed no undo
        entry.
        """
        self.statusBar().showMessage(
            self.tr("No change: the colour already matched."),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_no_tileset_bound(self) -> None:
        """Non-blocking notice that a tilemap stamp/fill was refused (CI-red fix).

        The tilemap has no tileset bound yet, so gid 0 is the only brush
        available. Replaces a blocking ``QMessageBox.warning`` that hung a
        headless parallel test worker with nothing to dismiss it (worker
        crash, 2026-08-24); follows the ``_notify_layer_locked`` precedent.
        """
        self.statusBar().showMessage(
            self.tr("No tileset bound to this tilemap yet."),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_no_active_brush(self) -> None:
        """Non-blocking notice that a tilemap stamp/fill was refused (CI-red fix).

        A tileset is bound, but no tile is selected as the active brush.
        Distinct from :meth:`_notify_no_tileset_bound` so the message stays
        honest about which of the two refusal causes applies.
        """
        self.statusBar().showMessage(
            self.tr("Select a tile first."),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_no_document(self) -> None:
        """Non-blocking notice that a palette drop needs an open document (UI-005)."""
        self.statusBar().showMessage(
            self.tr("Open a document before loading a palette."),
            UI_NOTICE_DURATION_MS,
        )

    def _notify_import_error(self, path: str, exc: Exception) -> None:
        """Surface a caught import failure without crashing (UI-007)."""
        QMessageBox.warning(
            self,
            self.tr("Import Failed"),
            self.tr("Could not import %1:\n%2")
            .replace("%1", Path(path).name)
            .replace(
                "%2",
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            ),
        )

    def _notify_open_error(self, path: str, exc: Exception) -> None:
        """Surface a project that could not be opened, without crashing.

        Used by File > Open and by a dropped project file; dropped images and
        palettes keep :meth:`_notify_import_error`.
        """
        QMessageBox.warning(
            self,
            self.tr("Open Failed"),
            self.tr("Could not open %1:\n%2")
            .replace("%1", Path(path).name)
            .replace(
                "%2",
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            ),
        )

    # -- slots ------------------------------------------------------------

    def _end_gestures_before_leaving(self) -> None:
        """End a held gesture before the drawing it is on is left."""
        if self._active_view is not None:
            self._active_view.abandon_pending_click()
            self._active_view.finish_gesture()
        self._tilemap_canvas.finish_gesture()

    def _on_tab_changed(self, index: int) -> None:
        self._end_gestures_before_leaving()
        # Commit a live float on the view being left before switching (a float is
        # a transient edit state, committed on tool/tab switch — REQ-P2-UI-033).
        outgoing_scene: Optional[CanvasScene] = None
        if self._active_view is not None:
            self._active_view.commit_active_float()
            # Cancel the outgoing scene's off-thread warm — the transport rebinds
            # to the incoming scene below (D2, no cross-tab warm bleed).
            outgoing = self._active_view.scene()
            if isinstance(outgoing, CanvasScene):
                outgoing.cancel_prewarm()
                outgoing_scene = outgoing
        record = self.active_tab()
        if record is None:
            self._active_view = None
            # No tab is left to rebind to (the last/only tab just closed) —
            # unbind the timelapse controls explicitly so its existing
            # unconditional _on_stop() teardown (stop timer, release the
            # playback edit lock) still runs; _bind_visual_aids_to_active()
            # below is never reached in this branch, so nothing else stops
            # a still-active in-session playback for a document that no
            # longer has a tab.
            #
            # The closing tab's own scene is also unreachable via
            # active_tab() by this point, so its playback-overlay snapshot
            # (captured by CanvasScene._hide_edit_affordance_overlays) would
            # otherwise stay held forever with the edit-affordance overlays
            # left hidden. end_playback_frame() is idempotent and a no-op
            # when no snapshot is held, so calling it unconditionally on the
            # captured outgoing scene here restores that scene's exact
            # pre-playback overlay state on this teardown route too, without
            # touching the timer, the edit lock, or any Z value (2026-08-22).
            if outgoing_scene is not None:
                outgoing_scene.end_playback_frame()
            self._timelapse_controls.bind_undo_stack(None)
            self._update_cloud_status()
            self._refresh_registration_actions_ui()
            self._refresh_ingress_actions_ui()
            self._refresh_checkpoints_action()
            return
        self._active_view = record.view
        self._undo_group.setActiveStack(record.stack)
        # Rebind branch recording to the newly-active tab's document, exactly
        # as the undo stack is rebound on the line above (T-DRAW-01) — without
        # this, recording silently switches off the first time the user
        # changes tabs.
        record.view.set_recording(
            self._branching_session.record_traces, record.document
        )
        record.view.set_tool(self._tools[self._active_tool_id])
        record.view.set_active_color(self._active_color)
        record.view.set_active_index(self._active_index)
        self._bind_symmetry_panel(record)
        self._apply_modes_to(record)
        self._bind_palette_workflows(record)
        # Rebind the Phase-9 aids (preview/multi-view/timelapse) to this tab and
        # sync the Aids-menu checkmarks to this tab's overlay state.
        self._bind_visual_aids_to_active()
        # Lazy: defer the buffer scan unless the analytics dock is visible.
        self._analytics_view.request_refresh()
        self._update_cloud_status()
        self._refresh_registration_actions_ui()
        self._refresh_ingress_actions_ui()
        self._refresh_checkpoints_action()

    #: Incoming tool ids that discard the active selection on entry
    #: (REQ-IS-UI-029). Re-activating an already-active
    #: selection tool is included deliberately, so it doubles as a
    #: start-fresh gesture — an assumption, flagged and cheap to
    #: reverse. Every other incoming tool leaves the selection untouched, so
    #: mask-constrained drawing (REQ-P2-LOGIC-006) survives a tool switch.
    _SELECTION_ENTRY_TOOL_IDS: Final[frozenset[str]] = frozenset(
        {"select_rect", "select_lasso", "select_wand"}
    )

    def _on_tool_action(self) -> None:
        action = self.sender()
        if isinstance(action, QAction):
            if self._guard.refuses_command():
                # Qt has already checked the new button: put the old back.
                self._tool_actions[self._active_tool_id].setChecked(True)
                return
            record = self.active_tab()
            # Commit a live float before the tool changes (REQ-P2-UI-033).
            if record is not None:
                record.view.commit_active_float()
            self._active_tool_id = action.data()
            if record is not None:
                record.view.set_tool(self._tools[self._active_tool_id])
                # Discard the selection only when ENTERING a selection tool,
                # and only after the float above was committed (REQ-IS-UI-029).
                # No QUndoCommand is pushed here, matching _on_deselect.
                if self._active_tool_id in self._SELECTION_ENTRY_TOOL_IDS:
                    record.view.clear_selection()
                # (REQ-IS-UI-025/-026): raise the tool square for EVERY
                # tool change, whatever the source (shortcut, toolbar,
                # menu) — ``action`` is the one that fired regardless of
                # origin — suppressed for the life of a stroke. ``action.icon()``
                # is the exact theme-tinted glyph already mounted on the
                # toolbar (REQ-IS-UI-027's own "must also be" clause), never
                # re-resolved here.
                if not self._stroke_active and record.feedback_overlay is not None:
                    record.feedback_overlay.show_icon(action.icon())

    def _on_floating_state_changed(self, active: bool, copy: bool) -> None:
        """Update the copy-mode status hint from a view's float state (UI-032/-036)."""
        self._float_active = bool(active)
        self._float_copy = bool(copy)
        self._update_float_hint()

    def _update_float_hint(self) -> None:
        """Show the tr()-wrapped floating move/copy hint while a float is active."""
        if not self._float_active:
            self._float_hint.clear()
            self._float_hint.setVisible(False)
            return
        if self._float_copy:
            self._float_hint.setText(
                self.tr("Copying selection — release, Enter to commit, Esc to cancel")
            )
        else:
            self._float_hint.setText(
                self.tr(
                    "Moving selection — hold Ctrl to copy; "
                    "Enter to commit, Esc to cancel"
                )
            )
        self._float_hint.setVisible(True)

    def _on_palette_selected(self) -> None:
        # The palette panel drives paint-by-index: the selected row is the paint
        # index on an indexed buffer (REQ-P3-UI-014). Set the colour first, then
        # let the precise row index win over any index_of() duplicate match.
        color = self._palette_panel.selected_color()
        if color is not None:
            self._set_active_color(color)
        index = self._palette_panel.selected_index()
        if index is not None:
            self._set_active_index(index)

    def _on_color_picked(self, color: RGBA) -> None:
        self._set_active_color(color)
        self._palette_panel.select_color(color)

    def _set_active_color(self, color: RGBA) -> None:
        self._active_color = color
        record = self.active_tab()
        if record is not None:
            record.view.set_active_color(color)
            # Keep the paint-by-index value aligned when the colour is an exact
            # palette entry (e.g. a hub/ramp pick that matches, REQ-P3-UI-014).
            index = record.document.palette.index_of(color)
            if index is not None:
                self._set_active_index(index)
        self._palette_editor.set_active_color(color)
        self._ramp_picker.set_base_color(color)
        # (REQ-IS-UI-024/-026): raise the colour square for
        # EVERY caller of this method — the wheel, a middle-click, a hub pick,
        # a palette/ramp/favourite click all route through here — suppressed
        # for the life of a stroke. Deliberately NOT raised for the tab-
        # activation/tab-creation paths (``_on_tab_changed``, this method's own
        # 2246-area sibling) that push the existing colour into a newly-shown
        # view: those call ``record.view.set_active_color`` directly and never
        # reach ``_set_active_color`` at all, so nothing here can fire on a tab
        # switch or a session/document restore — no real colour CHANGE
        # occurred from the user's point of view, so none is drawn (that
        # distinction is structural, not a flag added here).
        if record is not None and not self._stroke_active:
            if record.feedback_overlay is not None:
                record.feedback_overlay.show_colour(color)

    def _set_active_index(self, index: int) -> None:
        """Set the paint-by-index value and push it to every view (P3-UI-014)."""
        self._active_index = int(index)
        for record in self._tabs_data:
            record.view.set_active_index(self._active_index)

    # -- layer panel (REQ-P4-UI-001, -009) -------------------------------

    def _on_active_node_changed(self, node: object) -> None:
        """Retarget paint at the active leaf when the layer panel selects a node.

        A leaf :class:`Layer` becomes the scene's paint/transform target; a group
        selection leaves the paint target unchanged (groups hold no pixels).
        """
        record = self.active_tab()
        if record is None:
            return
        if isinstance(node, Layer):
            record.scene.set_active_layer(node)

    def _on_mask_edit_toggled(self, enabled: bool, node: Optional[LayerNode]) -> None:
        """Route paint to the selected node's mask buffer when editing a mask.

        The canvas recomposites with the mask modulating alpha (REQ-P4-UI-009).
        """
        record = self.active_tab()
        if record is not None:
            record.scene.set_mask_edit(enabled, node)

    # -- palette workflows (REQ-P3-UI-001/-007..-013) --------------------

    def _on_palette_selected_rgba(self, color: RGBA) -> None:
        """Set the active colour from a pick in the editor list."""
        self._set_active_color(color)
        self._palette_panel.select_color(color)

    def _on_dither_mode_changed(self, _index: int) -> None:
        self._dither_tool.set_mode(self._dither_mode_combo.currentData())

    def _on_palette_edited(self) -> None:
        """Refresh every palette surface after an editor mutation / undo / redo."""
        record = self.active_tab()
        if record is None:
            return
        palette = record.document.palette
        self._show_palette(palette)
        record.scene.set_display_palette(palette.colors())

    def _show_palette(self, palette: Palette) -> None:
        """Fill the palette surfaces, the canvas apart, from ``palette``."""
        self._shown_palette, self._shown_colors = palette, palette.colors()
        self._palette_panel.set_palette(palette)
        self._cycling_panel.set_palette(palette)
        self._dither_tool.set_palette(palette)
        # Lazy: defer the buffer scan unless the analytics dock is visible.
        self._analytics_view.request_refresh()

    def _follow_palette_step(self, _index: int) -> None:
        """Bring the palette surfaces level after a step that changed the palette.

        An operation on pixels may add the transparent entry, and its Undo takes
        it away (REQ-P2-LOGIC-038). The scene follows by itself when it
        repaints. A step that left the palette alone costs one comparison. The
        picked swatch and the paint colour stay, as on a branch switch.
        """
        stack = self._undo_group.activeStack()
        if stack is None:
            return  # also while the stacks are torn down with the window
        record = self.active_tab()
        if record is None or record.stack is not stack:
            return
        palette = record.document.palette
        if palette is not self._shown_palette or palette.colors() == self._shown_colors:
            return  # another tab's palette is bound by the tab change itself
        swatches = cast(QListWidget, self._palette_panel.findChild(QListWidget))
        entries = cast(QListWidget, self._palette_editor.findChild(QListWidget))
        held = [(listing, _held_entry(listing)) for listing in (swatches, entries)]
        picked_row = held[0][1][1]
        with QSignalBlocker(swatches), QSignalBlocker(entries):
            self._show_palette(palette)
            self._palette_editor.refresh()
            for listing, entry in held:
                _restore_entry(listing, *entry)
            self._match_paint_index_to_palette(record, swatches, picked_row)

    def _on_ramp_picked(self, color: RGBA) -> None:
        """Apply a ramp swatch to the active colour (REQ-P3-UI-007)."""
        self._set_active_color(color)
        self._palette_panel.select_color(color)

    def _on_ramp_added(self, colors: List[RGBA]) -> None:
        """Append a whole ramp to the palette as one command (REQ-P3-UI-007)."""
        record = self.active_tab()
        if record is None:
            return
        self._palette_editor.replace_all(
            record.document.palette.colors() + list(colors), self.tr("Add Shade Ramp")
        )

    def _on_constrain(self, preset: str) -> None:
        """Constrain the buffer/selection onto a hardware palette (REQ-P3-UI-009)."""
        record = self.active_tab()
        if record is None or self._refuse_uneditable_target(record):
            return
        palette = preset_palette(preset)
        if palette is None:
            return
        buffer = record.scene.active_buffer()
        mask = record.view.active_selection()
        try:
            command = make_constraint_command(
                buffer, palette, mask=mask, target=self._edit_target(record, buffer)
            )
        except (QuantizeError, PaletteError) as exc:
            QMessageBox.warning(
                self,
                self.tr("Constrain to Palette"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        record.stack.push(
            LogicCommand(
                command,
                record.scene.refresh_all,
                self.tr("Constrain to Palette"),
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )

    def _on_cycle_preview(self, colors: List[RGBA]) -> None:
        """Show a cycled display palette without mutating pixels (REQ-P3-UI-012)."""
        record = self.active_tab()
        if record is not None:
            record.scene.set_display_palette(colors)

    def _on_cycle_apply(self, start: int, end: int, step: int) -> None:
        """Commit a colour-cycle state to the buffer as one command (REQ-P3-UI-012)."""
        record = self.active_tab()
        if record is None or self._refuse_uneditable_target(record):
            return
        buffer = record.scene.active_buffer()
        if buffer.mode is not ColorMode.INDEXED:
            QMessageBox.warning(
                self,
                self.tr("Colour Cycling"),
                self.tr("Colour cycling applies to indexed documents."),
            )
            return
        try:
            command = make_cycle_command(
                buffer, start, end, step, target=self._edit_target(record, buffer)
            )
        except PaletteError as exc:
            QMessageBox.warning(
                self,
                self.tr("Colour Cycling"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        record.stack.push(
            LogicCommand(
                command,
                record.scene.refresh_all,
                self.tr("Colour Cycle"),
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )
        record.scene.set_display_palette(record.document.palette.colors())

    def _on_extract_palette(self) -> None:
        """Extract a ≤N palette from an image into the editor (REQ-P3-UI-010)."""
        record = self.active_tab()
        if record is None:
            return
        dialog = Extract_Palette_Dialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        palette = dialog.result_palette()
        if palette is None:
            return
        self._palette_editor.replace_all(palette.colors(), self.tr("Extract Palette"))

    def _on_palette_swap(self) -> None:
        """Define + apply an index remap as one command (REQ-P3-UI-013)."""
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None or self._refuse_uneditable_target(record):
            return
        buffer = record.scene.active_buffer()
        if buffer.mode is not ColorMode.INDEXED:
            QMessageBox.warning(
                self,
                self.tr("Palette Swap"),
                self.tr("Palette swap applies to indexed documents."),
            )
            return
        dialog = Palette_Swap_Dialog(max(0, len(record.document.palette) - 1), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        mapping = dialog.mapping()
        if not mapping:
            return
        try:
            command = make_swap_command(
                buffer,
                mapping,
                record.view.active_selection(),
                target=self._edit_target(record, buffer),
            )
        except PaletteError as exc:
            QMessageBox.warning(
                self,
                self.tr("Palette Swap"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        record.stack.push(
            LogicCommand(
                command,
                record.scene.refresh_all,
                self.tr("Palette Swap"),
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )

    # -- lifted pixels (REQ-P2-UI-033, -037) ------------------------------

    def _put_down_lifted_pixels(self, record: "_DocTab") -> bool:
        """Put down a tab's lifted pixels before a command reads the drawing.

        Returns whether the command may go on: ``False`` when the user cancels
        the overwrite question, which leaves the pixels lifted.
        """
        record.view.commit_active_float()
        return not record.view.floating_controller().is_active()

    # -- indexed-mode conversion (REQ-P3-UI-014) --------------------------

    def _on_convert_to_indexed(self) -> None:
        """Convert the whole document RGBA→indexed as one undoable command.

        Colour mode is a document-wide authority (ADR-0008 D1/D5): the logic
        command flips every frame's buffer(s) **and** ``Document.mode`` together,
        collapsing each frame to a single indexed layer (D4 flatten-then-index).
        Exactly one command is pushed onto the tab's undo stack. A conversion
        that cannot keep transparency is refused: the user is told why and
        nothing changes.
        """
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None or not self._put_down_lifted_pixels(record):
            return
        palette = record.document.palette
        try:
            command = record.document.make_convert_to_indexed_command(palette)
        except TransparencyError as exc:
            failure_messages.log_failure(exc)
            # The reason picks the sentence; the exception's text is never shown.
            if exc.reason is TransparencyRefusal.NO_TRANSPARENT_ENTRY:
                message = self.tr(
                    "The document has fully transparent pixels, but the palette is "
                    "full and has no fully transparent colour. Remove one colour "
                    "from the palette, then convert again."
                )
            else:
                message = self.tr(
                    "The document has visible pixels, but the palette has no visible "
                    "colour. Add a colour that is not fully transparent to the "
                    "palette, then convert again."
                )
            QMessageBox.warning(self, self.tr("Convert to Indexed"), message)
            return
        except (DocumentError, IndexedModeError, PaletteError) as exc:
            QMessageBox.warning(
                self,
                self.tr("Convert to Indexed"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        checkpoint_id = self._take_checkpoint(
            record, LABEL_TO_INDEXED, self.tr("Convert to Indexed")
        )
        if checkpoint_id is None:
            return
        record.stack.push(
            LogicCommand(
                command,
                self._mode_switch_rebind(record),
                self.tr("Convert to Indexed"),
                record_trace=self._branching_session.record_traces,
                document=record.document,
                checkpoint_id=checkpoint_id,
            )
        )

    def _on_convert_to_rgba(self) -> None:
        """Convert the whole document indexed→RGBA as one undoable command.

        The inverse of :meth:`_on_convert_to_indexed`: the logic command flips
        every frame's single indexed layer to RGBA **and** ``Document.mode`` in one
        step (ADR-0008 D4). Exactly one command is pushed onto the undo stack.
        """
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None or not self._put_down_lifted_pixels(record):
            return
        palette = record.document.palette
        try:
            command = record.document.make_convert_to_rgba_command(palette)
        except (DocumentError, IndexedModeError, PaletteError) as exc:
            QMessageBox.warning(
                self,
                self.tr("Convert to RGBA"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        checkpoint_id = self._take_checkpoint(
            record, LABEL_TO_RGBA, self.tr("Convert to RGBA")
        )
        if checkpoint_id is None:
            return
        record.stack.push(
            LogicCommand(
                command,
                self._mode_switch_rebind(record),
                self.tr("Convert to RGBA"),
                record_trace=self._branching_session.record_traces,
                document=record.document,
                checkpoint_id=checkpoint_id,
            )
        )

    # -- mode-transition checkpoints (REQ-P6-LOGIC-035, -UI-037) ----------

    def _take_checkpoint(
        self, record: "_DocTab", label: str, title: str
    ) -> Optional[int]:
        """Keep the document as it is before a conversion is applied.

        Returns the checkpoint's id, or ``None`` when it cannot be made: the
        user is told under ``title``, the refused command's name, and the
        conversion must not be applied.
        """
        try:
            return self._checkpoint_session.take(
                record.stack, record.document, label, record.line
            )
        except (MemoryError, ValueError) as exc:
            failure_messages.log_failure(exc)
            QMessageBox.warning(
                self,
                title,
                self.tr(
                    "The document was not converted because a checkpoint could not "
                    "be created. Your document is unchanged."
                ),
            )
            return None

    def _jump_to_checkpoint(self, checkpoint_id: int, confirm: ConfirmCallback) -> bool:
        """Jump the active document back to a checkpoint; return whether it did.

        ``confirm`` asks the user when the jump needs it. A jump that cannot be
        made changes nothing and is reported here.
        """
        record = self.active_tab()
        if record is None:
            return False
        try:
            return self._checkpoint_session.jump(
                record.stack,
                record.document,
                checkpoint_id,
                self._jump_rebind(record),
                self.tr("Jump to Checkpoint"),
                confirm,
                self._timelapse_controls.steps_removed,
            )
        except (MemoryError, ValueError) as exc:
            QMessageBox.warning(
                self,
                self.tr("Checkpoints"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return False

    def _show_checkpoints(self) -> None:
        """Edit > Checkpoints…: list the active document's checkpoints."""
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None or not self._put_down_lifted_pixels(record):
            return
        dialog = Checkpoint_Dialog(
            self._checkpoint_session.checkpoints(record.stack, record.line),
            self._jump_to_checkpoint,
            self,
        )
        dialog.exec()
        dialog.deleteLater()

    def _can_list_checkpoints(self) -> bool:
        """Whether the active tab has a checkpoint that may be jumped to now.

        Only the checkpoints of the line on screen count. It may not while a
        timelapse playback holds the document or an automation runs.
        """
        record = self.active_tab()
        return (
            record is not None
            and not self._playback_locked
            and not self._automation_controller.is_busy()
            and bool(self._checkpoint_session.checkpoints(record.stack, record.line))
        )

    def _refresh_checkpoints_action(self) -> None:
        """Sync the enablement of Edit > Checkpoints…."""
        self._checkpoints_action.setEnabled(self._can_list_checkpoints())

    def _jump_rebind(self, record: "_DocTab") -> Callable[[], None]:
        """Rebind callback for a jump, its undo and its redo.

        The document object stays, but everything in it is another object, so
        every surface that holds a part of it is bound again. A frame, tileset
        or tilemap that is gone gives way to one the document has.
        """

        def rebind() -> None:
            document = record.document
            frame = min(record.scene.frame_index, len(document.frames) - 1)
            record.view.clear_selection()
            record.scene.set_document(document)
            record.scene.set_frame_index(frame)
            if record is not self.active_tab():
                return  # a tab change binds the panels
            if not any(held is self._active_tileset for held in document.tilesets):
                self._active_tileset = None
            if not any(held is self._active_tilemap for held in document.tilemaps):
                self._active_tilemap = None
            self._bind_symmetry_panel(record)
            self._bind_panels_to_branch_document(record)
            self._preview_window.set_document_ppi(document.ppi)
            self._analytics_view.request_refresh()
            self._refresh_registration_actions_ui()

        return rebind

    def _mode_switch_rebind(self, record: "_DocTab") -> Callable[[], None]:
        """Rebind callback for a whole-document colour-mode switch (ADR-0008 D4/D5).

        A mode conversion changes the document's **tree shape** (it collapses to a
        single indexed layer on →indexed, and undo restores the full multi-layer
        RGBA tree), so a narrow ``rebind_active()`` buffer re-point is not enough.
        This does a **full document re-bind + layer-panel repopulate**:

        - ``scene.set_document`` re-reads the tree, resets the active leaf and
          rebuilds the composite off ``Document.mode`` (now the single authority) —
          so on →indexed the RGBA-only compositor is not run over indexed buffers
          (the prior crash path is gone);
        - ``layer_panel.rebuild`` repopulates the tree so the panel collapses to one
          layer on →indexed and re-expands the multi-layer tree on undo→RGBA;
        - the selection is dropped (indices/structure changed) and the mode
          indicator + convert-action states refresh;
        - every palette surface is re-read, because a conversion may append a
          palette entry and its undo removes it.

        Runs on apply, undo and redo so the UI always mirrors ``Document.mode``.
        """

        def rebind() -> None:
            record.scene.set_document(record.document)
            self._layer_panel.rebuild()
            record.view.clear_selection()
            self._refresh_mode_ui()
            self._palette_editor.refresh()
            self._on_palette_edited()

        return rebind

    def _refresh_mode_ui(self) -> None:
        """Sync the mode indicator and the Convert commands to ``Document.mode``.

        Reads the document-level mode — the single colour-mode authority
        (ADR-0008 D5) — rather than a per-buffer ``active_buffer().mode``.
        A conversion runs this once its checkpoint is taken, so the Checkpoints
        command is synced here too.
        """
        self._refresh_checkpoints_action()
        self._refresh_convert_actions()
        record = self.active_tab()
        if record is not None:
            self._palette_panel.set_mode(record.document.mode)

    def _refresh_convert_actions(self) -> None:
        """Sync the enablement of the two Convert commands.

        Each is available for a document in the other colour mode, and neither
        while a timelapse playback holds it (REQ-P9-UI-016).
        """
        record = self.active_tab()
        mode = None
        if record is not None and not self._playback_locked:
            mode = record.document.mode
        self._to_indexed_action.setEnabled(mode is ColorMode.RGBA)
        self._to_rgba_action.setEnabled(mode is ColorMode.INDEXED)

    # -- asset-library registration reachability
    #    (REQ-P11-UI-012/-013/-017) ------------------------------------------

    def _refresh_registration_actions_ui(self) -> None:
        """Sync the two Library-menu registration actions' enablement.

        ``SC-P11-UI-017-1``: no open document disables both; no active
        selection additionally disables the selection action. Mirrors
        :meth:`_refresh_mode_ui`'s ``active_tab()``-driven ``setEnabled``
        idiom — no second enable/disable mechanism is minted. Called on every
        tab switch (:meth:`_on_tab_changed`) and right before the Library
        menu opens, since this window has no ``selectionChanged`` signal to
        bind to directly.
        """
        record = self.active_tab()
        self._register_active_document_action.setEnabled(record is not None)
        mask = record.view.active_selection() if record is not None else None
        self._register_selection_action.setEnabled(
            mask is not None and not mask.is_empty
        )

    def _on_register_active_document(self) -> None:
        """Register the document open in the active tab (REQ-P11-UI-012).

        Reads this tab's session-scoped
        ``registered_asset_id`` binding and passes it through as
        ``existing_asset_id`` so a second registration of a changed document
        appends a revision to the SAME catalog entry (REQ-P11-UI-020's
        reachability, SC-P11-INGRESS-E2E-1's re-registration step) instead of
        always minting a new one. The binding is cleared FIRST when the
        catalog no longer holds that id (this tab's entry was removed from
        the library since it was last registered) — a known-stale binding is
        never passed on; the session's own stale-id guard
        (``asset_library_actions.py``'s ``_register_via_prompt``) remains the
        last line of defence for a race and is left unweakened. On a non-
        ``None`` outcome the binding is written back to ``outcome.asset_id``
        (unchanged on a re-registration, freshly minted on a first one).
        """
        document = self.active_document()
        if document is None:
            return
        record = self.active_tab()
        existing_asset_id = record.registered_asset_id if record is not None else None
        if (
            record is not None
            and existing_asset_id is not None
            and self._asset_session.catalog().get(existing_asset_id) is None
        ):
            record.registered_asset_id = None
            existing_asset_id = None
        outcome = self._asset_session.register_active_document(
            document, parent=self, existing_asset_id=existing_asset_id
        )
        if record is not None and outcome is not None:
            record.registered_asset_id = outcome.asset_id

    def _on_register_selection(self) -> None:
        """Register the active selection's content (REQ-P11-UI-013).

        Builds the selection-only document from :func:`extract_masked`, so
        the payload is mask-exact rather than the tight bounding box of the
        mask — a non-rectangular selection registers only
        its selected pixels, transparent elsewhere. Passes ``None`` when
        there is no active selection so the session reports "nothing to
        register" rather than an implicit whole-document registration.
        """
        document: Optional[Document] = None
        record = self.active_tab()
        if record is not None:
            mask = record.view.active_selection()
            if mask is not None:
                layer = record.scene.active_layer()
                try:
                    extracted = extract_masked(layer.buffer, mask)
                    document = Document.from_buffer(extracted, name="Selection")
                except (PixelBufferError, DocumentError, SelectionError) as exc:
                    QMessageBox.warning(
                        self,
                        self.tr("Register Selection"),
                        failure_messages.failure_text(
                            failure_messages.logged_failure_kind(exc)
                        ),
                    )
                    return
        self._asset_session.register_selection(document, parent=self)

    # -- asset-library import/export reachability (WIRE follow-up,
    #    REQ-P11-UI-015/-016) -------------------------------

    def _refresh_ingress_actions_ui(self) -> None:
        """Sync the four import/export actions' enablement.

        The two import actions (library artifact, project bundle) need only
        the library session, which is bound once at construction — before
        ``_build_actions`` runs — so they stay enabled unconditionally, same
        reasoning as the always-available dock-toggle actions. The two
        export actions need something to export: library-artifact export
        needs a non-empty open catalog; project-bundle export needs an open
        document. Mirrors :meth:`_refresh_registration_actions_ui`'s
        ``active_tab()``-driven ``setEnabled`` idiom — no second enable/
        disable mechanism is minted. Called on every tab switch
        (:meth:`_on_tab_changed`) and right before the Library menu opens.
        """
        self._export_library_artifact_action.setEnabled(
            len(self._asset_session.catalog().entries()) > 0
        )
        self._export_project_bundle_action.setEnabled(
            self.active_document() is not None
        )

    def _on_import_library_artifact(self) -> None:
        """Import one library-artifact file into the open library.

        Delegates entirely to :meth:`Asset_Library_Session.import_library_artifact`
        — the file-open dialog, the ``ARTIFACT_SUFFIX`` filter, the atomic
        merge-and-commit, and both the success/failure/cancellation
        reporting (a ``QMessageBox`` on failure, silence on cancel) all live
        on the session, exactly as the registration actions already
        delegate their own reporting.
        """
        self._asset_session.import_library_artifact(parent=self)

    def _on_export_library_artifact(self) -> None:
        """Export the selected asset, or the whole catalog, as one artifact.

        :class:`Asset_Library_Panel` supports only a single current
        selection (:meth:`~Asset_Library_Panel.current_asset_id`); with
        nothing selected this exports every entry currently in the open
        catalog instead of prompting for a subset. Disclosed simplification:
        no multi-select affordance exists on the library panel to gather an
        arbitrary subset from, and building one is out of this WIRE task's
        scope.
        """
        selected = self._asset_library_panel.current_asset_id()
        if selected:
            asset_ids: List[str] = [selected]
        else:
            asset_ids = [d.asset_id for d in self._asset_session.catalog().entries()]
        if not asset_ids:
            return
        self._asset_session.export_library_subset(asset_ids, parent=self)

    def _on_export_project_bundle(self) -> None:
        """Export the active document plus its references as a project bundle.

        ``reference_ids`` is taken as every asset currently in the open
        library catalog. Disclosed simplification: no mechanism reachable
        from ``ui/`` derives "which assets does this open document
        reference" today — the Item-2 ``reference_key`` matching machinery
        (``logic/asset_edges.py``) derives edges for a *just-registered*
        asset against the catalog, not the inverse query this command would
        need, and authoring that query is domain logic outside a WIRE task.
        """
        document = self.active_document()
        if document is None:
            return
        reference_ids = [d.asset_id for d in self._asset_session.catalog().entries()]
        self._asset_session.export_project_bundle_to_file(
            document, reference_ids, parent=self
        )

    def _on_import_project_bundle(self) -> None:
        """Import a ``.pixbundle`` into a new project directory.

        The session's own file-open dialog (inside
        :meth:`Asset_Library_Session.import_project_bundle_from_file`)
        chooses *which* bundle; this handler chooses *where* the
        reconstructed project lands — a not-yet-existing directory, taken as
        given on the same "taken as given, never re-resolved" terms
        :meth:`~Asset_Library_Session.bind_root` takes its own root.
        """
        caption = self.tr("Choose a new folder for the imported project")
        path_str, _selected = QFileDialog.getSaveFileName(self, caption, "", "")
        if not path_str:
            return
        target_dir = Path(path_str)
        if target_dir.exists():
            QMessageBox.warning(
                self,
                caption,
                self.tr('"%1" already exists. Choose a name for a new folder.').replace(
                    "%1", str(target_dir)
                ),
            )
            return
        self._pending_bundle_import_dir = target_dir
        self._pending_bundle_removed_masks = []
        self._asset_session.import_project_bundle_from_file(
            target_dir,
            parent=self,
            removed_group_masks=self._pending_bundle_removed_masks,
        )

    def _on_project_bundle_imported(self, payload: object) -> None:
        """Open a reconstructed project into a new tab (``projectBundleImported``).

        ``payload`` is the session's ``(document, catalog)`` pair; the
        bundle's own catalog is never merged into the open library and is discarded
        here. If the import left out a group mask, the tab is marked modified and
        one notice names the groups.
        """
        document, _catalog = cast(Tuple[Document, object], payload)
        target_dir = self._pending_bundle_import_dir
        self._pending_bundle_import_dir = None
        removed_group_masks = self._pending_bundle_removed_masks
        self._pending_bundle_removed_masks = []
        title = (
            target_dir.name if target_dir is not None else self.tr("Imported Project")
        )
        self._add_document_tab(document, title)
        self._report_removed_group_masks(removed_group_masks)

    # -- colour hub (REQ-P3-UI-003/-004/-006) ----------------------------

    def _favourites_path(self) -> Path:
        """Return the app-level Favourites store path (QStandardPaths, ADR-0004).

        The app-config directory is resolved here in ``ui/`` and passed to the
        Qt-free ``data/favourites_io`` layer, keeping ``data/`` free of Qt.
        """
        base = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppConfigLocation
        )
        directory = Path(base) if base else Path.home() / ".pixelart_creator"
        directory.mkdir(parents=True, exist_ok=True)
        return directory / _FAVOURITES_FILE

    def _decision_journal_path(self) -> Path:
        """Return the app-level decision-journal path (ADR-0062).

        The app-config directory is resolved here in ``ui/`` — beside the
        Favourites store above, in the same style — and passed to the Qt-free
        ``data/asset_decision_journal`` layer, which resolves nothing itself
        (the caller passes a :class:`~pathlib.Path`).
        """
        base = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppConfigLocation
        )
        directory = Path(base) if base else Path.home() / ".pixelart_creator"
        directory.mkdir(parents=True, exist_ok=True)
        return directory / JOURNAL_FILENAME

    def _read_decision_journal_record(
        self, project_path: str
    ) -> Optional[Dict[str, Any]]:
        """Return ``project_path``'s journal record, or ``None`` if absent/unreadable.

        A malformed journal is treated the same as an absent record —
        the same safe-failure direction the module's own atomicity posture
        already chooses for a kill mid-write: the decision is lost and the
        user is asked again, rather than the application failing to open the
        project at all.
        """
        try:
            journal = load_journal(self._decision_journal_path())
        except AssetDecisionJournalError:
            return None
        return journal.get(project_path)

    def _write_decision_journal_record(self, record: "_DocTab") -> None:
        """Write ``record``'s current prefs + ledger to the journal.

        A no-op when ``record.file_path`` is ``None`` — a never-saved project
        writes no record; its decision lives on the tab only (the chosen behaviour).
        Only the admitted preference key
        (``ASSET_LIBRARY_EDIT.name``) is forwarded — the one
        ``data/asset_decision_journal.py`` accepts; every other explicitly-set
        preference on this project is out of this journal's scope. A write
        failure is tolerated and never raised to the caller: this is a
        best-effort durability buffer, not the file itself.
        """
        if record.file_path is None:
            return
        prefs_values = {
            ASSET_LIBRARY_EDIT.name: record.document.prefs.get(ASSET_LIBRARY_EDIT)
        }
        try:
            write_record(
                self._decision_journal_path(),
                record.file_path,
                prefs_values,
                record.decided_edits,
            )
        except AssetDecisionJournalError:
            pass

    def _asset_root(self) -> Path:
        """Return the app asset-store root (``QStandardPaths``, ADR-0051).

        Resolved here in ``ui/`` from ``AppLocalDataLocation`` — the
        non-roaming bulk-data home, deliberately NOT ``AppConfigLocation``
        (ADR-0051 diverges from the Favourites precedent because the CAS is a
        bulk blob store, not a small preference). Falls back to the Qt-free
        ``default_asset_root()`` when Qt names nothing. Side-effect-free: no
        ``mkdir`` here — ``LocalBlobBackend.put_blob`` creates the directory on
        first write, so launching the app never litters the disk.
        """
        base = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        )
        return Path(base) if base else default_asset_root()

    def _load_favourites(self):
        """Load the persisted Favourites (empty on first run or on error)."""
        try:
            return load_favourites(self._favourites_path())
        except FavouritesIOError, OSError:
            from pixelart_creator.logic.favourites import Favourites

            return Favourites()

    def _save_favourites(self) -> None:
        """Persist the Favourites model after an add / remove / reorder."""
        try:
            save_favourites(self._favourites_path(), self._favourites)
        except FavouritesIOError, OSError:
            pass  # a non-writable config dir must not crash the editor.

    def _open_colour_hub(self, x: int, y: int) -> None:
        """Seam hook: open/dismiss the hub anchored at buffer pixel ``(x, y)``.

        Anchoring off the buffer pixel (mapped through the active view) — rather
        than the mouse cursor — makes the hub open in the right place for BOTH a
        right-click and a keyboard Menu-key request (A11Y-COLHUB-1).

        The 2026-08-24 amendment: the anchor now SURVIVES for the life of
        the hub session — ``self._hub_anchor`` / ``self._hub_anchor_view`` —
        instead of being discarded once the popup position is computed, so a
        later completed pick (``_on_hub_color_committed``) can run the active
        tool at this same pixel. Also sets the pick-surface visibility
        (the wheel/value/numeric/harmony surface shows only for the
        five colour-consuming tools.

        **Re-fixed 2026-09-06 (see ADR-0066).** The original dismissal guard
        (``consume_just_closed``, a ``hideEvent``-set flag) is REMOVED: it
        was measured to never engage on the reproduction path — ``hideEvent``
        was never observed to fire at all, on either the offscreen platform
        or the real Windows platform, in an instrumented investigation of
        the actual right-click gesture — so this seam was always re-entered
        with the hub still visible and simply re-anchored it. This seam now
        does two things neither guard did, in order, before ever touching
        the anchor:

        1. Same-press identity: if this dispatch carries the ``timestamp()``
           of the exact press that JUST dismissed the hub — via
           ``Colour_Hub_Menu.consume_dismiss_timestamp``, see its docstring
           — this is a REPLAY of that same physical press (the case where
           the platform itself closes the popup and replays the press,
           rather than this widget's own filter closing it), not a new
           gesture; do nothing and return.
        2. An idempotent toggle: if the hub is (still) visible when this
           seam runs at all, hide it and return. In practice a mouse
           right-click while the hub is visible never reaches this far — the
           app-wide dismiss filter in ``Colour_Hub_Menu`` already hides it
           and consumes the press before ``Canvas_View`` ever sees it — so
           this branch is what actually implements the keyboard toggle's
           dismiss half (Menu key / Shift+F10 while open), independent of
           whichever native mechanism triggered ``contextMenuEvent``.

        Neither check depends on a timer, an elapsed-time guess, or an
        event-ordering assumption — the first is an equality check on an
        opaque identifier, the second a plain state read. See ADR-0066 for
        the full reasoning, including why a single ``isVisible()`` check
        alone was judged insufficient.
        """
        record = self.active_tab()
        press_ts = (
            record.view.pop_pending_right_press_timestamp()
            if record is not None
            else None
        )
        if self._colour_hub.consume_dismiss_timestamp(press_ts):
            return
        if self._colour_hub.isVisible():
            self._colour_hub.hide()
            return
        self._colour_hub.set_color(self._active_color)
        if record is not None:
            global_pos = record.view.scene_pixel_to_global(x, y)
            self._hub_anchor_view = record.view
        else:
            global_pos = QCursor.pos()
            self._hub_anchor_view = None
        self._hub_anchor = (x, y)
        self._colour_hub.set_pick_surface_visible(
            self._active_tool_id in _COLOUR_CONSUMING_TOOL_IDS
        )
        self._colour_hub.popup_at(global_pos)

    def _on_hub_color_applied(self, color: RGBA) -> None:
        """Apply a hub pick immediately to the active swatch (SC-U006-1, leg 1).

        Never refused — for any tool, on any layer, at any anchor (REQ-P3-UI-006
        clause 1/11): this leg runs even when :meth:`_on_hub_color_committed`
        below refuses the tool run.
        """
        self._set_active_color(color)
        self._palette_panel.select_color(color)

    def _on_hub_color_committed(self, color: RGBA) -> None:
        """Run the active tool at the hub anchor for a COMPLETED pick (leg 2).

        REQ-P3-UI-006 clause 2: the result is exactly what a left press-and-
        release at the anchor with the active tool would produce. Clause 7 /
        SC-U006-13: for the six tools that do not write the active colour to
        the buffer, the hub hides the pick surface and a Favourites activation
        there must run no tool — guarded here on ``_active_tool_id`` rather
        than trusting that no other path can reach this slot, since
        ``Colour_Hub_Menu`` emits ``colorCommitted`` uniformly for every
        completed pick (including a Favourites choice) regardless of which
        surfaces happen to be visible.

        The guard/refusal notices (locked / reference / smart layer, an
        out-of-document anchor, or a run that changed nothing) are
        ``Canvas_View.run_tool_at``'s own — reused, not reimplemented here
        (clause 5) — via the same rejection signals the left-click path
        already surfaces to the status bar.

        2026-08-31 fix: ``run_tool_at`` paints with the VIEW's own current
        ``active_color`` (``_make_context``), not with whatever this signal
        carries — and since the 2026-08-31 hub amendment a single Favourites
        or harmony/shade/tint swatch click emits ``colorCommitted`` WITHOUT a
        preceding ``colorApplied`` (leg 1 is skipped on purpose, "paints
        without adopting"), so the view's active colour can be genuinely
        stale here. The picked ``color`` is pushed onto the view for the
        span of this one run and then restored, so the tool paints with the
        colour the signal actually carries while the persisted active
        colour/swatch — never touched by ``_set_active_color`` here — stays
        exactly what leg 1 left it (unchanged, for this gesture). The wheel
        pad's own release still commits the colour ``colorApplied`` already
        pushed during the drag, so ``previous_color`` there already equals
        ``color`` and the restore is a no-op — that path is unaffected.
        """
        if self._active_tool_id not in _COLOUR_CONSUMING_TOOL_IDS:
            return  # SC-U006-13: favourites still set the colour only.
        if self._hub_anchor is None or self._hub_anchor_view is None:
            return
        x, y = self._hub_anchor
        view = self._hub_anchor_view
        previous_color = view.active_color()
        view.set_active_color(color)
        try:
            view.run_tool_at(x, y)
        finally:
            view.set_active_color(previous_color)

    def _on_open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.tr("Open Project"),
            "",
            self.tr("Pixel projects (*%1)").replace("%1", _open_suffix_patterns()),
        )
        if path:
            try:
                self.open_document(path)
            except ProjectIOError as exc:
                self._notify_open_error(path, exc)

    def _on_save(self) -> None:
        """File > Save: write the project's own file, or ask for a name.

        A name is asked when the project has no file, when its file holds
        another line than the one on screen, or when another tab has saved to
        it since.
        """
        record = self.active_tab()
        if record is not None:
            self._save_tab(record, ask_name=False)

    def _on_save_as(self) -> None:
        """File > Save As: ask for a name and save the project to it."""
        record = self.active_tab()
        if record is not None:
            self._save_tab(record, ask_name=True)

    # -- cloud (REQ-P10-UI-001..005; Phase-10 Slice A) -------------------

    def _prompt_cloud_project(self, title: str) -> Optional[str]:
        """Prompt for a cloud project name; ``None`` if cancelled/empty."""
        text, ok = QInputDialog.getText(self, title, self.tr("Cloud project name:"))
        if not ok:
            return None
        project_id = text.strip()
        if not project_id:
            QMessageBox.warning(self, title, self.tr("Enter a project name."))
            return None
        return project_id

    def _cloud_requires_connection(self, title: str) -> bool:
        """Return ``True`` if connected; otherwise show a graceful notice."""
        if self._cloud_session.is_connected():
            return True
        QMessageBox.information(
            self, title, self.tr("Connect to a cloud provider first.")
        )
        return False

    def _on_cloud_connect(self) -> None:
        """Connect through the provider-agnostic session (no provider named)."""
        self._cloud_session.connect_provider()

    def _on_cloud_disconnect(self) -> None:
        """Disconnect (release the port); cloud actions gate off connection state."""
        self._cloud_session.disconnect_provider()

    def _on_cloud_connection_changed(self, connected: bool) -> None:
        """Reflect connection state in the cloud action enablement."""
        self._cloud_connect_action.setEnabled(not connected)
        self._cloud_disconnect_action.setEnabled(connected)
        self._cloud_save_action.setEnabled(connected)
        self._cloud_open_action.setEnabled(connected)
        self._cloud_versions_action.setEnabled(connected)
        if not connected:
            self._cloud_last_versions = ()
        self._update_cloud_status()

    def _update_cloud_status(self) -> None:
        """Refresh the Cloud-menu status entry from ``compute_sync_state`` (D-13).

        Read-only: this widget performs no sync-state math, it only asks the
        Qt-free :func:`~pixelart_creator.logic.sync_state.compute_sync_state`
        for the active tab's ``local_version_id`` against the last cached remote
        version list, then displays the tr()-wrapped result. Recomputed on tab
        switch, connection change, and after every cloud save/open/restore.
        """
        record = self.active_tab()
        if record is None or not self._cloud_session.is_connected():
            self._cloud_status_action.setText(self.tr("Cloud status: —"))
            return
        state = compute_sync_state(record.local_version_id, self._cloud_last_versions)
        self._cloud_status_action.setText(self._cloud_status_text(state))

    def _cloud_status_text(self, state: SyncState) -> str:
        """Return the tr()-wrapped Cloud-menu label for a computed sync state."""
        if state is SyncState.UP_TO_DATE:
            return self.tr("Cloud status: Up to date")
        if state is SyncState.LOCAL_AHEAD:
            return self.tr("Cloud status: Not yet saved to cloud")
        if state is SyncState.REMOTE_AHEAD:
            return self.tr("Cloud status: Newer version in cloud")
        return self.tr("Cloud status: Diverged")

    # -- Phase-10 Slice C: real-time + branching (REQ-P10-UI-012/-013) ----

    def _on_realtime_connect(self) -> None:
        """Join the active document's real-time relay (member id prompted once)."""
        title = self.tr("Real-time")
        record = self.active_tab()
        if record is None:
            QMessageBox.information(self, title, self.tr("Open a document first."))
            return
        member_id, ok = QInputDialog.getText(self, title, self.tr("Your member id:"))
        member_id = member_id.strip()
        if not ok or not member_id:
            return
        self._realtime_member_id = member_id
        if record.live_cursors is not None:
            record.live_cursors.set_local_member(member_id)
        self._realtime_session.set_document(record.document)
        # The shared-document id is the active shared project when one is open, else a
        # local id derived from the tab (still hermetic over the loopback transport).
        document_id = self._collab_session.active_project_id() or "local"
        self._realtime_session.connect_realtime(document_id, member_id)

    def _on_realtime_disconnect(self) -> None:
        """Leave the real-time relay (reconnectable; clears the live cursors)."""
        self._realtime_session.disconnect_realtime()
        record = self.active_tab()
        if record is not None and record.live_cursors is not None:
            record.live_cursors.clear()

    def _on_realtime_connection_changed(self, connected: bool) -> None:
        """Reflect the real-time connection state in the action enablement."""
        self._realtime_connect_action.setEnabled(not connected)
        self._realtime_disconnect_action.setEnabled(connected)
        if connected:
            # Auto-show the live-cursor overlay on connect.
            self._live_cursors_action.setChecked(True)

    def _on_realtime_error(self, message: str, is_failure: bool = False) -> None:
        """Surface a rejected/failed real-time frame (never a crash — Article VII).

        A failure sentence is shown in the failure-only frame, whose lead-in ends as a
        sentence; any other message (the reason no transport is configured) keeps
        the ``Real-time: {msg}`` frame. The frame is chosen by the message's kind as
        the session tagged it, never by comparing the shown text (REQ-L10N-UI-020).
        """
        if is_failure:
            frame = self.tr("Real-time. {msg}")
        else:
            frame = self.tr("Real-time: {msg}")
        self.statusBar().showMessage(frame.format(msg=message))

    def _on_remote_update_applied(self, regions: object) -> None:
        """Repaint ONLY the tiles a remote CRDT update touched (dirty-rect redraw).

        The document was already mutated in place on the GUI thread by the session
        (:func:`~pixelart_creator.logic.realtime_apply.apply_remote`); here we repaint
        just the reported :class:`~pixelart_creator.logic.realtime_apply.DirtyRegion`
        rects on the active scene (Article VI, ADR-0027 §7 — never a full-scene redraw).
        """
        record = self.active_tab()
        if record is None or not isinstance(regions, (tuple, list)):
            return
        if not regions:
            record.scene.refresh_all()
            return
        for region in regions:
            rect = QRectF(region.x, region.y, region.width, region.height)
            # A received change writes to the project without a command, so nothing
            # else drops the stored group pictures: naming the written buffer drops
            # those that show it, and naming none drops all of the shown frame's.
            record.scene.refresh_rect(rect, self._region_buffer(record, region))

    @staticmethod
    def _region_buffer(record: "_DocTab", region: DirtyRegion) -> Optional[PixelBuffer]:
        """Return the pixel buffer of ``region``'s layer, if its frame is on screen.

        ``None`` for a frame that is not on screen, or a layer that is not found.
        """
        if region.frame_index != record.scene.frame_index:
            return None
        for layer in iter_layers(record.document.frames[region.frame_index].layers):
            if layer.layer_id == region.layer_id:
                return layer.buffer
        return None

    def _on_presence_received(self, payload: object) -> None:
        """Route an ephemeral presence payload to the active tab's cursor overlay."""
        record = self.active_tab()
        if record is None or record.live_cursors is None:
            return
        if isinstance(payload, dict):
            record.live_cursors.apply_presence(payload)

    def _on_live_cursors_toggled(self, enabled: bool) -> None:
        """Show/hide the active tab's live-cursor overlay (per-tab view state)."""
        record = self.active_tab()
        if record is not None and record.live_cursors is not None:
            record.live_cursors.setVisible(enabled)

    def _on_branch_document_switched(self, document: object) -> None:
        """Load a switched/merged branch document into the active tab (REQ-P10-UI-012).

        Branching composes whole Qt-free documents (no QUndoCommand, PL10-D13); the
        materialised/merged document is bound to the active scene + rebinds the
        real-time session so later remote updates apply to it.
        """
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None or not isinstance(document, Document):
            return
        record.document = document
        names = self._branching_session.branch_names()
        active = self._branching_session.active_branch()
        # A name that is gone, a merged one, loses its line.
        self._branch_lines = {
            name: mark for name, mark in self._branch_lines.items() if name in names
        }
        if names and active != names[0]:
            record.line = self._branch_lines.setdefault(active, object())
        else:
            record.line = record.main_line
        # A switch or a merge replaces the drawing and adds no undo step.
        self._checkpoint_session.branch_switched(record.stack)
        record.scene.set_document(document)
        record.scene.refresh_all()
        self._realtime_session.set_document(document)
        # Rebind branch recording to the just-switched/merged document (same
        # T-DRAW-01 seam as tab construction and tab switch) — the branch or
        # mainline document object changes here, so the recording sink must
        # follow it or the next stroke would record against the stale one.
        record.view.set_recording(self._branching_session.record_traces, document)
        self._bind_panels_to_branch_document(record)

    def _bind_panels_to_branch_document(self, record: "_DocTab") -> None:
        """Bind the panels to a switched or merged branch document.

        A panel holds the document it was bound to, so without this a command
        from it edits a document that is no longer on screen. What belongs to
        the user's hand and not to the project stays: the paint colour, the
        picked swatch and the palette editor's entry. In an indexed project the
        paint index means an entry of the palette on screen, so
        :meth:`_match_paint_index_to_palette` may move it, and with it the
        colour and the picked swatch. The two swatch lists stay silent
        meanwhile, so refilling or picking them picks no colour.
        """
        swatches = cast(QListWidget, self._palette_panel.findChild(QListWidget))
        entries = cast(QListWidget, self._palette_editor.findChild(QListWidget))
        held = [(listing, _held_entry(listing)) for listing in (swatches, entries)]
        picked_row = held[0][1][1]
        with QSignalBlocker(swatches), QSignalBlocker(entries):
            self._bind_palette_workflows(record)
            for listing, entry in held:
                _restore_entry(listing, *entry)
            self._match_paint_index_to_palette(record, swatches, picked_row)
        # Stopping the cycle preview hands the canvas the colours of the palette
        # it was bound to before, so give it the ones on screen.
        record.scene.set_display_palette(record.document.palette.colors())

    def _match_paint_index_to_palette(
        self, record: "_DocTab", swatches: QListWidget, picked_row: int
    ) -> None:
        """Keep an indexed paint index on an entry of the palette on screen.

        ``swatches`` is the refilled Palette list with its pick put back, and
        ``picked_row`` the row picked before the refill, -1 for none. A picked
        colour the palette holds keeps the paint colour, and the index follows
        it if it changed place. A picked colour the palette lacks, or an index
        past its end with nothing picked, takes the entry in the same place,
        else the last one: index, colour and picked swatch. Nothing changes in
        an RGBA project or with an empty palette, and no colour square is
        shown. The caller keeps ``swatches`` silent.
        """
        colours = record.document.palette.colors()
        if record.document.mode is not ColorMode.INDEXED or not colours:
            return
        picked = swatches.selectedItems()
        if picked:
            row = swatches.row(picked[0])
            if row == picked_row:
                return
            self._set_active_index(row)
        elif picked_row < 0 and self._active_index < len(colours):
            return
        else:
            index = min(self._active_index, len(colours) - 1)
            colour = colours[index]
            # Not _set_active_color: it shows the colour square, and it takes
            # the first entry holding the colour rather than this place.
            self._set_active_index(index)
            self._active_color = colour
            record.view.set_active_color(colour)
            self._palette_editor.set_active_color(colour)
            self._ramp_picker.set_base_color(colour)
            swatches.setCurrentRow(index)
            swatches.item(index).setSelected(True)
        # The tileset editor was handed the hand as it was, while being bound.
        self._tileset_editor.set_active_color(self._active_color)
        self._tileset_editor.set_active_index(self._active_index)

    def _on_open_diff_requested(self, name: str) -> None:
        """Build + show the modeless pre-merge diff dialog (REQ-P10-UI-014/-025/-026).

        The branching panel names the selected feature branch (``Branching_Panel.
        openDiffRequested``); only this window holds the active tab's live
        ``Document``, so it looks both branches up via
        ``Branching_Session.get_branch`` — the selected branch is the diff's
        *source*, the mainline (always ``branch_names()[0]``, ``Branching_Session``'s
        own documented ordering) is the *target* — and hands them to
        ``Branch_Diff_Dialog``, which computes the divergence and the
        supervision verdict itself, once, at construction. No domain maths happens
        here (Article I): this only looks up and supplies the arguments the pure
        functions/dialog need. The result is also retained on
        ``self._last_supervision`` (unchanged shape) for any other consumer.
        """
        record = self.active_tab()
        if record is None:
            return
        try:
            source_branch = self._branching_session.get_branch(name)
            mainline_name = self._branching_session.branch_names()[0]
            target_branch = self._branching_session.get_branch(mainline_name)
        except RealtimeError:
            return
        self._last_supervision = supervise(source_branch, record.document)
        dialog = Branch_Diff_Dialog(
            name,
            mainline_name,
            source_branch,
            target_branch,
            record.document,
            parent=self,
        )
        dialog.continueToMergeRequested.connect(self._on_branch_diff_continue_to_merge)
        self._branch_diff_dialog = dialog
        dialog.show()

    def _on_branch_diff_continue_to_merge(self, name: str) -> None:
        """Run the shipped merge path from the diff dialog (REQ-P10-UI-018/-019).

        `Branch_Diff_Dialog` performs no merge itself; it only announces which
        branch to merge. This calls the exact same
        ``Branching_Session.merge_to_mainline`` the panel's own Merge button uses
        (no second merge path), then closes the dialog — the merged document
        reaches the active tab via the already-connected ``documentSwitched`` ->
        ``_on_branch_document_switched`` signal, unchanged.
        """
        try:
            self._branching_session.merge_to_mainline(name)
        except RealtimeError as exc:
            QMessageBox.warning(
                self,
                self.tr("Merge"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        if self._branch_diff_dialog is not None:
            self._branch_diff_dialog.close()

    def _on_cloud_save(self) -> None:
        """Save the active document to the cloud as a new version (off-thread)."""
        title = self.tr("Save to Cloud")
        if not self._cloud_requires_connection(title):
            return
        record = self.active_tab()
        if record is None:
            QMessageBox.information(self, title, self.tr("Open a document first."))
            return
        project_id = self._prompt_cloud_project(title)
        if project_id is None:
            return
        port = self._cloud_session.port()
        if port is None:
            return
        self._cloud_project_id = project_id
        # Serialise + put run off the GUI thread; the stack is marked clean on the
        # succeeded slot (GUI thread), mirroring save_document's dirty-guard reset.
        self._cloud_controller.submit(
            "save", make_save_job(port, project_id, record.document)
        )

    def _on_cloud_open(self) -> None:
        """Open the latest cloud version of a named project into a new tab."""
        title = self.tr("Open from Cloud")
        if not self._cloud_requires_connection(title):
            return
        project_id = self._prompt_cloud_project(title)
        if project_id is None:
            return
        port = self._cloud_session.port()
        if port is None:
            return
        self._cloud_project_id = project_id
        # list_versions off-thread; the succeeded slot opens the version browser so
        # the user picks a version (the browser drives the actual restore).
        self._cloud_controller.submit(
            "open_list", make_list_versions_job(port, project_id)
        )

    def _on_cloud_versions(self) -> None:
        """Browse the version history of the last-used cloud project (off-thread)."""
        title = self.tr("Cloud Version History")
        if not self._cloud_requires_connection(title):
            return
        project_id = self._cloud_project_id
        if project_id is None:
            project_id = self._prompt_cloud_project(title)
            if project_id is None:
                return
            self._cloud_project_id = project_id
        port = self._cloud_session.port()
        if port is None:
            return
        self._cloud_controller.submit(
            "versions", make_list_versions_job(port, project_id)
        )

    def _on_autosave_tick(self) -> None:
        """Ask the pure autosave policy whether to write the recovery slot.

        Elapsed time is accumulated here and passed as an INPUT to the Qt-free
        :func:`~pixelart_creator.logic.autosave.should_autosave` (REQ-P10-LOGIC-002)
        — the policy reads no clock. On a positive decision the working document is
        written to the port's recovery slot off the GUI thread (distinct from the
        explicit version history, so the last explicit save is never clobbered,
        REQ-P10-DATA-004).
        """
        self._autosave_elapsed_ms += AUTOSAVE_INTERVAL_MS
        record = self.active_tab()
        if record is None:
            return
        dirty = not record.stack.isClean()
        if not should_autosave(
            dirty, self._autosave_elapsed_ms, self._autosave_last_marker
        ):
            return
        self._autosave_last_marker = self._autosave_elapsed_ms
        if not self._cloud_session.is_connected():
            return
        port = self._cloud_session.port()
        if port is None:
            return
        project_id = self._cloud_project_id or _RECOVERY_PROJECT_ID
        self._cloud_controller.submit(
            "autosave", make_autosave_job(port, project_id, record.document)
        )

    def _maybe_prompt_recovery(self) -> None:
        """On startup, offer to restore a discovered recovery slot (REQ-P10-UI-003).

        Only runs when connected and a recovery blob is present; the fetch + decode
        of the recovered document is submitted off the GUI thread on Recover, and
        the reconstructed document opens in a NEW tab (last explicit save intact).
        """
        if not self._cloud_session.is_connected():
            return
        port = self._cloud_session.port()
        if port is None:
            return
        project_id = self._cloud_project_id or _RECOVERY_PROJECT_ID
        try:
            recovery = port.get_recovery(project_id)
        except (
            Exception
        ):  # noqa: BLE001 - a broken recovery slot must not crash startup
            return
        if recovery is None:
            return
        prompt = Recovery_Prompt(self)
        prompt.exec()
        if not prompt.chose_recover():
            return
        # Re-open the autosaved working copy from the RECOVERY SLOT (read via
        # get_recovery, not a version fetch) with the same defensive decode.
        self._pending_cloud_removed_masks = []
        self._cloud_controller.submit(
            "recover",
            make_recover_job(
                port,
                project_id,
                removed_group_masks=self._pending_cloud_removed_masks,
            ),
        )

    def _on_cloud_succeeded(self, kind: str, result: object) -> None:
        """Consume an off-thread cloud result on the GUI thread (token-filtered)."""
        if kind == "save":
            record = self.active_tab()
            if record is not None:
                record.stack.setClean()
                if isinstance(result, CloudVersion):
                    # D-13: the just-saved version is both the local marker and,
                    # trivially, the whole known remote state — computing sync
                    # from it needs no extra fetch (compute_sync_state is pure).
                    record.local_version_id = result.version_id
                    self._cloud_last_versions = (result,)
            self.statusBar().showMessage(self.tr("Saved to cloud."), 4000)
            self._update_cloud_status()
        elif kind in ("open_list", "versions"):
            self._show_version_browser(result, restore_on_pick=(kind == "open_list"))
        elif kind in ("restore", "recover"):
            if isinstance(result, Document):
                title = (
                    self.tr("Cloud Project")
                    if kind == "restore"
                    else self.tr("Recovered")
                )
                self._add_document_tab(result, title)
                if kind == "restore":
                    restored = self.active_tab()
                    if restored is not None:
                        restored.local_version_id = self._pending_restore_version_id
                self._pending_restore_version_id = None
                self.statusBar().showMessage(self.tr("Restored from cloud."), 4000)
                self._update_cloud_status()
                # Taken before the notice: it runs its own event loop.
                removed_group_masks = self._pending_cloud_removed_masks
                self._pending_cloud_removed_masks = []
                self._report_removed_group_masks(removed_group_masks)

    def _show_version_browser(self, result: object, *, restore_on_pick: bool) -> None:
        """Open the version browser over an off-thread-fetched version list."""
        if not isinstance(result, (tuple, list)):
            return
        versions = tuple(result)
        self._cloud_last_versions = versions
        self._update_cloud_status()
        if not versions:
            QMessageBox.information(
                self,
                self.tr("Cloud Version History"),
                self.tr("No versions found for this project."),
            )
            return
        active = self.active_tab()
        local_version_id = active.local_version_id if active is not None else None
        browser = Version_History_Browser(
            versions, self, local_version_id=local_version_id
        )
        if browser.exec() != QDialog.DialogCode.Accepted:
            return
        chosen = browser.selected_version()
        if chosen is None:
            return
        port = self._cloud_session.port()
        project_id = self._cloud_project_id
        if port is None or project_id is None:
            return
        # Restore is a fresh off-thread get + defensive decode → NEW tab (current
        # unsaved state protected). restore_on_pick distinguishes the open flow's
        # implicit browse from an explicit version browse (both restore identically).
        self._pending_restore_version_id = chosen.version_id
        self._pending_cloud_removed_masks = []
        self._cloud_controller.submit(
            "restore",
            make_restore_job(
                port,
                project_id,
                chosen.version_id,
                removed_group_masks=self._pending_cloud_removed_masks,
            ),
        )

    def _on_cloud_failed(self, kind: str, message: str) -> None:
        """Surface a cloud-op failure to the user (never a crash)."""
        QMessageBox.warning(self, self.tr("Cloud"), message)

    def _on_zoom_in(self) -> None:
        record = self.active_tab()
        if record is not None:
            record.view.zoom_in()

    def _on_zoom_out(self) -> None:
        record = self.active_tab()
        if record is not None:
            record.view.zoom_out()

    def _on_fit(self) -> None:
        record = self.active_tab()
        if record is not None:
            record.view.fit()

    def _on_fit_content(self) -> None:
        """Run View > Fit to Content.

        REQ-IS-UI-018: the named, keyboard/screen-reader-reachable twin of
        the ``Shift``+middle-click gesture.
        """
        record = self.active_tab()
        if record is not None:
            record.view.fit_content()

    def _on_grid_toggled(self, enabled: bool) -> None:
        for record in self._tabs_data:
            record.view.set_grid_enabled(enabled)

    def _on_snap_toggled(self, enabled: bool) -> None:
        self._snap = bool(enabled)
        for record in self._tabs_data:
            record.view.set_snap_enabled(enabled)

    def _on_aa_off_toggled(self, enabled: bool) -> None:
        # The AA-off guarantee is locked on; refuse to disable it.
        if not enabled:
            self._aa_off_action.setChecked(True)
            return
        for record in self._tabs_data:
            record.view.reassert_no_antialiasing()

    def _on_filled_toggled(self, enabled: bool) -> None:
        self._rectangle_tool.set_filled(enabled)
        self._ellipse_tool.set_filled(enabled)

    def _on_pixel_perfect_toggled(self, enabled: bool) -> None:
        self._pixel_perfect = bool(enabled)
        for record in self._tabs_data:
            record.view.set_pixel_perfect(enabled)

    def _on_tiled_toggled(self, enabled: bool) -> None:
        self._tiled = bool(enabled)
        for record in self._tabs_data:
            set_tiled_mode(record.scene, record.view, enabled)

    def _on_tolerance_changed(self, value: int) -> None:
        self._wand_tool.set_tolerance(value)

    def _on_symmetry_axis_changed(self, axis: SymmetryAxis) -> None:
        self._symmetry_axis = axis
        for record in self._tabs_data:
            record.view.set_symmetry_axis(axis)

    def _on_symmetry_axis_position_changed(self, pos: object) -> None:
        """Feed the panel's mirror-centre override to every tab's view (D-28)."""
        self._symmetry_axis_pos = pos if isinstance(pos, tuple) else None
        for record in self._tabs_data:
            record.view.set_symmetry_pos(self._symmetry_axis_pos)

    # -- selection-op actions (REQ-P2-UI-008) ----------------------------

    def _on_select_all(self) -> None:
        record = self.active_tab()
        if record is None:
            return
        buffer = record.scene.active_buffer()
        mask = rect_mask(
            buffer.width, buffer.height, 0, 0, buffer.width - 1, buffer.height - 1
        )
        record.view.set_selection(mask)

    def _on_deselect(self) -> None:
        record = self.active_tab()
        if record is not None:
            record.view.clear_selection()

    def _on_invert_selection(self) -> None:
        record = self.active_tab()
        if record is None:
            return
        buffer = record.scene.active_buffer()
        current = record.view.active_selection()
        base = (
            current
            if current is not None
            else SelectionMask(buffer.width, buffer.height)
        )
        inverted = base.invert()
        record.view.set_selection(inverted if not inverted.is_empty else None)

    def _on_clear_selection(self) -> None:
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None or self._refuse_uneditable_target(record):
            return
        mask = record.view.active_selection()
        if mask is None or mask.is_empty:
            return
        buffer = record.scene.active_buffer()
        box = mask.bounds()
        if box is None:
            return
        x0, y0, x1, y1 = box
        label = self.tr("Clear Selection")
        command = clear_selection(
            buffer,
            mask,
            target=self._edit_target(record, buffer),
            palette=record.document.palette,
        )
        command.execute()  # PaintCommand takes an applied command
        dirty = QRectF(x0, y0, x1 - x0 + 1, y1 - y0 + 1)
        record.stack.push(
            PaintCommand(
                command,
                record.scene.refresh_rect,
                dirty,
                text=label,
                invalidate=record.scene.invalidate_group_caches,
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )

    # -- transform + RotSprite actions (REQ-P2-UI-009, -010) -------------

    def _apply_buffer_command(
        self, command: history.Command, dims_change: bool, text: str
    ) -> None:
        record = self.active_tab()
        if record is None:
            return
        if dims_change:

            def rebind() -> None:
                record.scene.rebind_active()
                record.view.clear_selection()

            record.stack.push(
                LogicCommand(
                    command,
                    rebind,
                    text,
                    record_trace=self._branching_session.record_traces,
                    document=record.document,
                )
            )
        else:
            record.stack.push(
                LogicCommand(
                    command,
                    record.scene.refresh_all,
                    text,
                    record_trace=self._branching_session.record_traces,
                    document=record.document,
                )
            )

    def _push_document_transform(
        self, record: _DocTab, command: history.Command, text: str
    ) -> None:
        """Push an unapplied whole-document transform command (REQ-CSD-UI-001/002).

        Mirrors ``_apply_buffer_command``'s dimension-changing branch: the
        scene re-reads every layer's (already-swapped) buffer and the
        document's (already-moved) geometry only after ``LogicCommand``
        invokes ``command``'s own ``execute``/``undo`` (REQ-CSD-UI-005 — the
        scene no longer writes the geometry itself).
        """

        def rebind() -> None:
            record.scene.rebind_active()
            record.view.clear_selection()

        record.stack.push(
            LogicCommand(
                command,
                rebind,
                text,
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )

    def _apply_transform(
        self,
        fn: Callable[[PixelBuffer], PixelBuffer],
        text: str,
        *,
        swap_dims: bool = False,
    ) -> None:
        record = self.active_tab()
        if record is None:
            return
        mask = record.view.active_selection()
        if mask is None:
            # REQ-CSD-UI-001/006/015: no active selection -> the operation is
            # whole-document, every layer and mask across every frame, run
            # through the shared runner (canvas-scale-defects). The masked
            # path below is untouched (REQ-CSD-UI-003, REQ-CSD-UI-007).
            document = record.document
            new_w, new_h = (
                (document.height, document.width)
                if swap_dims
                else (document.width, document.height)
            )
            command = run_document_transform(document, fn, new_w, new_h, text, self)
            if command is None:
                return  # declined or cancelled: nothing built, nothing pushed
            self._push_document_transform(record, command, text)
            return
        layer: Layer = record.scene.active_layer()
        command = transform.make_transform_command(
            layer,
            fn,
            mask,
            target=self._edit_target(record),
            palette=record.document.palette,
        )
        dims_change = isinstance(command, history.FunctionCommand)
        self._apply_buffer_command(command, dims_change, text)

    def _on_flip_horizontal(self) -> None:
        self._apply_transform(transform.flip_horizontal, self.tr("Flip Horizontal"))

    def _on_flip_vertical(self) -> None:
        self._apply_transform(transform.flip_vertical, self.tr("Flip Vertical"))

    def _on_rotate_cw(self) -> None:
        self._apply_transform(
            transform.rotate_90_cw, self.tr("Rotate 90° CW"), swap_dims=True
        )

    def _on_rotate_ccw(self) -> None:
        self._apply_transform(
            transform.rotate_90_ccw, self.tr("Rotate 90° CCW"), swap_dims=True
        )

    def _on_scale(self) -> None:
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        dialog = Scale_Dialog(record.document.width, record.document.height, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        new_w, new_h = dialog.target_size()
        mask = record.view.active_selection()

        def fn(buffer: PixelBuffer) -> PixelBuffer:
            return scale_nearest(buffer, new_w, new_h)

        if mask is None:
            # REQ-CSD-UI-001/002: whole-document scale, every layer and mask.
            document = record.document
            try:
                command = run_document_transform(
                    document, fn, new_w, new_h, self.tr("Scale Canvas"), self
                )
            except TransformError as exc:
                QMessageBox.warning(
                    self,
                    self.tr("Scale Canvas"),
                    failure_messages.failure_text(
                        failure_messages.logged_failure_kind(exc)
                    ),
                )
                return
            if command is None:
                return
            self._push_document_transform(record, command, self.tr("Scale Canvas"))
            return

        layer: Layer = record.scene.active_layer()
        try:
            command = transform.make_transform_command(
                layer,
                fn,
                mask,
                target=self._edit_target(record),
                palette=record.document.palette,
            )
        except TransformError as exc:
            QMessageBox.warning(
                self,
                self.tr("Scale Canvas"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        dims_change = isinstance(command, history.FunctionCommand)
        self._apply_buffer_command(command, dims_change, self.tr("Scale Canvas"))

    def _on_canvas_size(self) -> None:
        """Image > Canvas Size...: resize the whole document, every layer/frame.

        Unlike Scale (which resamples the active layer's pixels only), this
        changes the canvas dimensions themselves via
        ``Document.resize_canvas`` (Article I), which resizes every layer
        buffer and every layer and group mask in every frame. It is wrapped as
        one :class:`CanvasResizeCommand`, which restores all of them, so the
        whole document-wide resize undoes in a single step (F1/FIX-05).
        """
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        document = record.document
        dialog = Canvas_Size_Dialog(document.width, document.height, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        new_w, new_h = dialog.target_size()
        if (new_w, new_h) == (document.width, document.height):
            return

        def rebind() -> None:
            record.scene.on_document_resized(document.width, document.height)
            record.view.clear_selection()

        try:
            command = CanvasResizeCommand(
                document, new_w, new_h, rebind, self.tr("Canvas Size")
            )
        except PixelBufferError as exc:
            QMessageBox.warning(
                self,
                self.tr("Canvas Size"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        record.stack.push(command)

    def _on_rotsprite(self) -> None:
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        dialog = RotSprite_Dialog(self._rotsprite_preview, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        angle = dialog.angle()
        layer: Layer = record.scene.active_layer()
        mask = record.view.active_selection()
        command = make_rotsprite_command(
            layer,
            angle,
            mask,
            target=self._edit_target(record),
            palette=record.document.palette,
        )
        # Without a selection the whole buffer is exchanged and the canvas has
        # to be bound to the new one. The command's class cannot tell: it is
        # wrapped when the turn adds the transparent entry.
        dims_change = mask is None
        self._apply_buffer_command(command, dims_change, self.tr("Rotate (RotSprite)"))

    # -- RotSprite preview rendering (presentation of a logic result) ----

    def _rotsprite_preview(self, angle: float) -> Optional[QImage]:
        record = self.active_tab()
        if record is None:
            return None
        thumbnail = self._preview_thumbnail(record.scene.active_buffer())
        palette = record.document.palette
        # The corners as the result will have them, before any entry is added.
        fill = removed_value(thumbnail.mode, palette)
        rotated = rotsprite(thumbnail, angle, fill=fill)
        return self._buffer_to_qimage(rotated, display_colors(palette))

    @staticmethod
    def _preview_thumbnail(buffer: PixelBuffer) -> PixelBuffer:
        """Down-scale a buffer to a small preview thumbnail (nearest-neighbour)."""
        max_edge = _PREVIEW_MAX_EDGE_PX
        longest = max(buffer.width, buffer.height)
        if longest <= max_edge:
            return buffer
        factor = max_edge / longest
        tw = max(1, int(buffer.width * factor))
        th = max(1, int(buffer.height * factor))
        return scale_nearest(buffer, tw, th)

    @staticmethod
    def _buffer_to_qimage(buffer: PixelBuffer, palette_colors: List[RGBA]) -> QImage:
        """Convert a buffer to an owned RGBA :class:`QImage` for preview display."""
        if buffer.mode is ColorMode.RGBA:
            rgba = np.ascontiguousarray(buffer.data)
        else:
            lut = np.array(palette_colors or [(0, 0, 0, 255)], dtype=np.uint8)
            idx = np.clip(buffer.data, 0, len(lut) - 1)
            rgba = np.ascontiguousarray(lut[idx])
        image = QImage(
            rgba.data,
            buffer.width,
            buffer.height,
            rgba.strides[0],
            QImage.Format.Format_RGBA8888,
        )
        return image.copy()

    def _language_role_font(self) -> QFont:
        """Return the font the Language menu's chain is built from (its role primary).

        The menu's font before any chain is applied: the platform's font for
        menus in the platform-font mode, the Nifen Art base font in the
        pixel-font mode. It is never the menu's current font, whose family is the
        first family of the chain the application font module put on it.
        """
        return role_base_font(
            self._appearance.use_system_font,
            self._language_menu.metaObject().className(),
        )

    def _apply_language_entry_fonts(self) -> None:
        """Draw each Language entry in its own language's font chain.

        Re-applied when the font mode changes, after a style or mode switch
        re-applies the application font, and on every language change. The
        label and its chain do not depend on the active language: the base is the
        role's font before any chain, so the result is the same each time.
        """
        base = self._language_role_font()
        primary = base.family()
        holds_cjk = primary_holds_cjk(primary)
        for code, action in self._language_entry_actions:
            action.setFont(
                chain_font(base, font_chain.label_chain(primary, code, holds_cjk))
            )

    def _on_language_chains(self, _code: str) -> None:
        """Re-apply the family chains for the language now active.

        The application font (and each captured per-class font), the Language
        entries and the open guide page all carry the chain of the active
        language, so each is re-applied after a switch.
        """
        ensure_interface_font(self._app, self._appearance.use_system_font)
        self._apply_language_entry_fonts()
        if self._user_guide_dialog is not None:
            self._user_guide_dialog.refresh_page_font()

    def _on_language_dock_buttons(self, _code: str) -> None:
        """Name every dock's title-bar buttons in the active language.

        Runs on ``languageChanged``, once Qt's own catalogue for the new
        language is installed. The texts are not typed here: a fresh dock is
        built now and its two buttons' accessible names and descriptions are
        read, so they are exactly what Qt's catalogue gives for the active
        language (English for the source language). The docks are the window's
        ``QDockWidget`` children, found by walking them, so a dock added later
        is covered without a change here.

        The reference dock is destroyed before this returns, not queued for
        deletion: a queued deletion is only carried out by a running event loop,
        and until then the parentless top-level dock would stay alive.
        """
        reference = QDockWidget()
        try:
            texts = {
                button.objectName(): (
                    button.accessibleName(),
                    button.accessibleDescription(),
                )
                for button in reference.findChildren(QAbstractButton)
                if button.objectName() in _DOCK_TITLE_BUTTON_OBJECT_NAMES
            }
        finally:
            shiboken6.delete(reference)
        for dock in self.findChildren(QDockWidget):
            for button in dock.findChildren(QAbstractButton):
                shown = texts.get(button.objectName())
                if shown is not None:
                    button.setAccessibleName(shown[0])
                    button.setAccessibleDescription(shown[1])

    def _on_language_action(self) -> None:
        action = self.sender()
        if isinstance(action, QAction):
            self._language_manager.set_language(action.data())

    # -- theme ------------------------------------------------------------

    def _on_user_guide(self) -> None:
        """Open (or raise) the in-app User Guide (REQ-UG-UI-001/-002).

        The viewer is built lazily on first open and reused thereafter. It binds to
        the pure logic/data guide model + defensive reader and requests the active
        UI locale from the LanguageManager, so localised content follows the UI
        language (falling back to the default locale — REQ-UG-UI-011). It is
        parented to this window (disposed with it) and non-modal so the user can keep
        editing while reading.
        """
        if self._user_guide_dialog is None:
            self._user_guide_dialog = User_Guide_Dialog(
                self,
                locale_provider=self._language_manager.current_language,
                guide_pixel_font=self._appearance.guide_pixel_font,
                use_system_font=self._appearance.use_system_font,
            )
            self._user_guide_dialog.pixelFontChanged.connect(
                self._on_guide_pixel_font_changed
            )
        dialog = self._user_guide_dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def _on_guide_pixel_font_changed(self, enabled: bool) -> None:
        """Remember the guide's hidden pixel-font switch (REQ-VI-UI-017)."""
        if enabled != self._appearance.guide_pixel_font:
            self._remember(replace(self._appearance, guide_pixel_font=enabled))

    def _on_about(self) -> None:
        """Open the About dialog, built fresh on every trigger (REQ-AV-UI-003/-004).

        Shown with ``open()`` (window-modal, non-blocking), so it is safe to
        call from a headless test. Kept as ``self._about_dialog`` until it
        finishes, matching the ``_user_guide_dialog`` lifetime pattern above.
        """
        self._about_dialog = About_Dialog(self._theme, self, self._style)
        self._about_dialog.finished.connect(self._on_about_dialog_finished)
        self._about_dialog.open()

    def _on_about_dialog_finished(self, _result: int) -> None:
        """Drop the reference to the closed About dialog."""
        self._about_dialog = None

    def current_style(self) -> str:
        """Return the id of the active style."""
        return self._style

    def current_mode(self) -> str:
        """Return the active mode (``THEME_LIGHT`` or ``THEME_DARK``)."""
        return self._theme

    def use_system_font(self) -> bool:
        """Return the stored "Use system font" choice."""
        return self._appearance.use_system_font

    def pixel_perfect_interface(self) -> bool:
        """Return the stored "Pixel-perfect interface" choice."""
        return self._appearance.pixel_perfect

    def set_style(self, style_id: str) -> None:
        """Switch the style at once and remember it (REQ-VI-UI-001, -002)."""
        self._switch_appearance(style_id, self._theme)

    def set_mode(self, mode: str) -> None:
        """Switch Light/Dark at once and remember it (REQ-VI-UI-001, -002)."""
        self._switch_appearance(self._style, mode)

    def set_use_system_font(self, enabled: bool) -> None:
        """Store the "Use system font" choice and announce it.

        Only the setting is kept here; the listener that owns the font applies it.
        """
        enabled = bool(enabled)
        self._use_system_font_action.setChecked(enabled)
        if enabled == self._appearance.use_system_font:
            return
        self._remember(replace(self._appearance, use_system_font=enabled))
        self.useSystemFontChanged.emit(enabled)

    def _on_use_system_font_changed(self, enabled: bool) -> None:
        """Apply the "Use system font" choice at once (REQ-VI-UI-016)."""
        apply_interface_font(self._app, enabled)
        self._apply_language_entry_fonts()
        if self._user_guide_dialog is not None:
            self._user_guide_dialog.set_use_system_font(enabled)

    def set_pixel_perfect_interface(self, enabled: bool) -> None:
        """Store the "Pixel-perfect interface" choice (read at the next launch)."""
        enabled = bool(enabled)
        self._interface_pixel_perfect_action.setChecked(enabled)
        if enabled == self._appearance.pixel_perfect:
            return
        self._remember(replace(self._appearance, pixel_perfect=enabled))
        self.pixelPerfectInterfaceChanged.emit(enabled)
        # The scale is fixed before the application starts, so the new choice
        # cannot apply to this run (REQ-VI-UI-012).
        self.statusBar().showMessage(
            self.tr(
                "Pixel-perfect interface: the change applies the next time "
                "the application starts."
            ),
            UI_NOTICE_DURATION_MS,
        )

    def _remember(self, appearance: Appearance_Settings) -> None:
        """Keep ``appearance`` as the current choices and persist them."""
        self._appearance = appearance
        save_appearance(appearance)

    def set_theme(self, name: str) -> None:
        """Switch the mode at runtime and repaint canvas roles (025).

        Kept as the mode setter (compat); same as :meth:`set_mode`.
        """
        self.set_mode(name)

    def _switch_appearance(self, style_id: str, mode: str) -> None:
        """Apply ``(style_id, mode)`` to the one app stylesheet and every role user."""
        # Applies first: an unknown id raises here, before any state changes.
        apply_theme(self._app, mode, style_id)
        ensure_interface_font(self._app, self._appearance.use_system_font)
        self._apply_language_entry_fonts()
        self._style = style_id
        self._theme = mode
        self._style_actions[style_id].setChecked(True)
        self._theme_light_action.setChecked(mode == THEME_LIGHT)
        self._theme_dark_action.setChecked(mode == THEME_DARK)
        self._remember(replace(self._appearance, style=style_id, mode=mode))
        for record in self._tabs_data:
            self._apply_theme_to_scene(record.scene)
            self._apply_aid_theme(record)
        self._tilemap_canvas.set_theme_colors(*canvas_roles(self._theme, self._style))
        # The resolver bakes the tint into the QIcon at build time, so a
        # runtime theme switch must re-resolve every tool glyph or the
        # toolbar keeps the OLD theme's ink on the NEW theme's background.
        self._apply_tool_icons()
        if self._about_dialog is not None:
            self._about_dialog.set_appearance(mode, style_id)

    def _apply_tool_icons(self) -> None:
        """(Re)apply the eleven theme-tinted tool glyphs (`REQ-IS-UI-027`).

        Called once from `_build_actions` and again from every `set_theme`
        call, since `tool_icon` bakes the tint into the returned `QIcon` at
        build time (`ui/tool_icons.py`) rather than following the theme
        live. Text and accessible name are set/retranslated elsewhere
        (`_retranslate`) and are never touched here (Article V.1).
        """
        for tool_id, action in self._tool_actions.items():
            action.setIcon(tool_icon(tool_id, theme=self._theme, style=self._style))

    def _apply_theme_to_scene(self, scene: CanvasScene) -> None:
        checker_light, checker_dark, grid = canvas_roles(self._theme, self._style)
        scene.set_background_roles(checker_light, checker_dark, grid)
        workspace, border = canvas_surface_roles(self._theme, self._style)
        scene.set_surface_roles(workspace, border)

    # -- Phase-6 tilemap wiring (REQ-P6-UI-001..013) ---------------------

    def _bind_tilemap(self, record: "_DocTab") -> None:
        """Bind the tileset editor / layer panel / canvas to ``record``.

        The active tileset / tilemap are per-tab view state: kept if still
        attached to the document, else the first attached one (or ``None``). Each
        surface binds to this tab's undo stack so every stamp / layer op pushes
        onto the right :class:`QUndoStack` (state isolation, UI-014).
        """
        doc = record.document
        if self._active_tileset not in doc.tilesets:
            self._active_tileset = doc.tilesets[0] if doc.tilesets else None
        if self._active_tilemap not in doc.tilemaps:
            self._active_tilemap = doc.tilemaps[0] if doc.tilemaps else None
        self._tileset_editor.set_active_color(self._active_color)
        self._tileset_editor.set_active_index(self._active_index)
        self._tileset_editor.set_context(
            self._active_tileset, record.stack, self._refresh_tilemap_canvas
        )
        self._tilemap_layer_panel.set_context(
            self._active_tilemap, record.stack, self._refresh_tilemap_canvas
        )
        self._tilemap_canvas.set_context(self._active_tilemap, record.stack, None)
        self._tilemap_canvas.set_theme_colors(*canvas_roles(self._theme, self._style))
        gid = self._tileset_editor.active_gid()
        if gid is not None:
            self._tilemap_canvas.set_brush_gid(gid)

    def _rebind_active_tilemap(self) -> None:
        """Rebind the tilemap surfaces to the active tab (after a structural op)."""
        record = self.active_tab()
        if record is not None:
            self._bind_tilemap(record)

    def _refresh_tilemap_canvas(self) -> None:
        """Repaint the tilemap canvas (linked instances / layer changes)."""
        self._tilemap_canvas.refresh()

    def _on_tileset_tile_changed(self, gid: int) -> None:
        """Point the canvas brush at the tile selected in the tileset editor."""
        self._tilemap_canvas.set_brush_gid(gid)

    def _on_tilemap_layer_changed(self, index: int) -> None:
        """Route the active layer to the canvas + sync the auto-tile checkbox."""
        self._tilemap_canvas.set_active_layer(index)
        self._tilemap_layer_panel.set_autotile_checked(
            self._tilemap_canvas.is_autotile_enabled()
        )

    def _on_autotile_toggled(self, enabled: bool) -> None:
        """Switch Blob-47 auto-tiling on the active layer as one undo entry."""
        record = self.active_tab()
        if record is None:
            return
        command = self._tilemap_canvas.set_autotile_enabled(enabled)
        if command is None:
            return
        record.stack.push(
            TilemapCommand(
                command,
                self._tilemap_canvas.notify_autotile_changed,
                self._tilemap_canvas.autotile_label(),
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )

    def _on_tilemap_tool_action(self) -> None:
        """Switch the active tilemap stamping tool (stamp / erase / fill)."""
        action = self.sender()
        if isinstance(action, QAction):
            if self._guard.refuses_command():
                held = self._tilemap_canvas.active_tool()
                for other in self._tilemap_tool_group.actions():
                    other.setChecked(other.data() == held)
                return
            tool = action.data()
            if isinstance(tool, TilemapTool):
                self._tilemap_canvas.set_tool(tool)

    def _on_new_tileset_from_image(self) -> None:
        """Load an image, slice it into a tileset, attach it to the document."""
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        path, _selected = QFileDialog.getOpenFileName(
            self,
            self.tr("Open Tileset Image"),
            "",
            self.tr("Images (*.png *.jpg *.jpeg *.bmp *.gif)"),
        )
        if not path:
            return
        try:
            source = decode_image(path)
        except ImageImportError as exc:
            QMessageBox.warning(
                self,
                self.tr("Open Tileset Image"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        doc = record.document
        first_gid = 1
        for existing in doc.tilesets:
            first_gid = max(first_gid, existing.first_gid + existing.tile_count)
        try:
            tileset = Tileset(source, first_gid=first_gid, name=Path(path).stem)
        except TilesetError as exc:
            QMessageBox.warning(
                self,
                self.tr("New Tileset"),
                failure_messages.failure_text(
                    failure_messages.logged_failure_kind(exc)
                ),
            )
            return
        record.stack.push(
            TilesetCommand(
                doc.make_add_tileset_command(tileset),
                self._rebind_active_tilemap,
                self.tr("Add Tileset"),
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )
        if self._active_tilemap is not None:
            record.stack.push(
                TilemapCommand(
                    self._active_tilemap.make_attach_tileset_command(tileset),
                    self._refresh_tilemap_canvas,
                    self.tr("Attach Tileset"),
                    record_trace=self._branching_session.record_traces,
                    document=record.document,
                )
            )
        self._active_tileset = tileset
        self._bind_tilemap(record)

    def _on_new_tilemap(self) -> None:
        """Create an infinite tilemap (with one layer + attached tilesets)."""
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        tilemap = Tilemap(name=self.tr("Tilemap"))
        # Build the map's initial contents directly (construction, pre-attach); the
        # whole map is added to the document as one undoable command below.
        tilemap.make_add_layer_command(name=self.tr("Layer 1")).execute()
        for tileset in record.document.tilesets:
            tilemap.make_attach_tileset_command(tileset).execute()
        record.stack.push(
            TilemapCommand(
                record.document.make_add_tilemap_command(tilemap),
                self._rebind_active_tilemap,
                self.tr("Add Tilemap"),
                record_trace=self._branching_session.record_traces,
                document=record.document,
            )
        )
        self._active_tilemap = tilemap
        self._bind_tilemap(record)

    def _on_import_tiled(self) -> None:
        """Import a Tiled JSON map into the active document (defensive load)."""
        if self._guard.refuses_command():
            return
        record = self.active_tab()
        if record is None:
            return
        tilemap = import_tilemap_dialog(self)
        if tilemap is None:
            return
        # Native .pixproj references a tilemap's tilesets by index into the
        # document collection, so register the imported tilesets first. The
        # attach(es) and the tilemap add are one undo unit (CF-15): a single
        # undo removes the imported tilemap AND detaches the imported tilesets.
        label = self.tr("Import Tilemap")
        record.stack.beginMacro(label)
        try:
            for tileset in tilemap.tilesets:
                record.stack.push(
                    TilesetCommand(
                        record.document.make_add_tileset_command(tileset),
                        self._rebind_active_tilemap,
                        self.tr("Attach Tileset"),
                        record_trace=self._branching_session.record_traces,
                        document=record.document,
                    )
                )
            record.stack.push(
                TilemapCommand(
                    record.document.make_add_tilemap_command(tilemap),
                    self._rebind_active_tilemap,
                    label,
                    record_trace=self._branching_session.record_traces,
                    document=record.document,
                )
            )
        finally:
            record.stack.endMacro()
        self._active_tilemap = tilemap
        self._bind_tilemap(record)

    def _on_export_tiled(self) -> None:
        """Export the active tilemap to Tiled JSON (surfaces errors, no crash)."""
        if self._active_tilemap is None:
            QMessageBox.information(
                self,
                self.tr("Export Tiled Map"),
                self.tr("There is no tilemap to export."),
            )
            return
        export_tilemap_dialog(self, self._active_tilemap)

    # -- export (REQ-P7-UI-001, -005, -008, -009, -010) -------------------

    def _on_export(self) -> None:
        """Open the export dialog for the active document (non-destructive).

        Delegates to :func:`~pixelart_creator.ui.export_actions.run_export_dialog`,
        which submits one target to the off-thread export controller. Export is
        read-only — no ``QUndoCommand`` is pushed and ``ui/commands.py`` is
        untouched (REQ-P7-UI-009). The tracked active frame is forwarded so a
        PNG export honours it instead of always frame 0 (CF-18).
        """
        self._pending_export_registration = run_export_dialog(
            self,
            self.active_document(),
            self._export_controller,
            frame_index=self._active_frame,
        )

    def _on_export_busy(self, busy: bool) -> None:
        """Reset the per-run result accumulators when a run starts (busyChanged)."""
        if busy:
            self._export_run_failures = []
            self._export_run_ok = 0
            self.statusBar().showMessage(self.tr("Exporting…"))

    def _on_export_progress(self, done: int, total: int, _label: str) -> None:
        """Show non-blocking export progress in the status bar (UI-010)."""
        self.statusBar().showMessage(
            self.tr("Exporting %1 of %2…")
            .replace("%1", str(min(done + 1, total)))
            .replace("%2", str(total))
        )

    def _on_export_target_ok(self, _index: int, _result: object) -> None:
        """Count a successful export target (summarised at run end).

        Registration follows a **successful** export,
        never submission — ``run_export_dialog`` cannot register itself
        because export runs off-thread. A pending opt-in is consumed exactly
        once here and never re-applied to a later, unrelated run (the export
        controller's own token filter already drops a superseded run's
        signals before they reach this handler).
        """
        self._export_run_ok += 1
        pending = self._pending_export_registration
        if pending is not None:
            self._pending_export_registration = None
            self._asset_session.register_export_artifact(
                pending.document, pending.export_metadata, parent=self
            )

    def _on_export_target_failed(self, _index: int, message: str) -> None:
        """Collect a failed target's message (summarised at run end, UI-008).

        A failed export target is never registered — REQ-P11-UI-014's
        negative requires an un-opted-in (and, by the same logic, a failed)
        export to leave the catalog/store/revision history unchanged.
        """
        self._export_run_failures.append(message)
        self._pending_export_registration = None

    def _on_export_finished(self) -> None:
        """Summarise a finished export run: a QMessageBox on any failure (UI-008).

        A single user-facing dialog reports all failed targets (never one popup per
        target and never a crash); a clean run shows a non-blocking status message.
        """
        if self._export_run_failures:
            detail = "\n".join(self._export_run_failures)
            QMessageBox.warning(
                self,
                self.tr("Export Failed"),
                self.tr(
                    "%n export target(s) failed:\n%2",
                    "",
                    len(self._export_run_failures),
                ).replace("%2", detail),
            )
            self.statusBar().clearMessage()
        else:
            self.statusBar().showMessage(
                self.tr("Export complete (%n file(s)).", "", self._export_run_ok),
                UI_NOTICE_DURATION_MS,
            )

    # -- automation (REQ-P8-UI-001..011) ----------------------------------

    def _run_automation_ops(self, ops: List[Op], label: str) -> None:
        """Dispatch DSL ``ops`` on the active document off-thread (UI-004/-006/-007).

        The trusted engine runs on the worker; the resulting reversible command is
        marshalled back to :meth:`_on_automation_result`, which pushes it onto
        that document's undo stack as one :class:`AutomationCommand` (the observable
        mutation is strictly GUI-thread). The panels emit inert DSL ops — this
        window never interprets script/plugin content and performs **no**
        ``eval``/``exec`` (Article VII).
        """
        document = self.active_document()
        if document is None or not ops:
            return
        self._pending_automation_ops = list(ops)
        self._pending_automation_label = label
        self._automation_document = document
        self._automation_controller.submit(
            make_dispatch_job(document, list(ops), self._guard)
        )

    def _on_replay_requested(self, macro: Macro, label: str) -> None:
        """Replay ``macro`` on the active document as one undoable command (UI-002).

        A replay runs through the same trusted dispatcher and lands on the undo
        stack exactly like a script run; it is not itself re-recorded, so the
        pending-op capture is cleared.
        """
        document = self.active_document()
        if document is None:
            return
        self._pending_automation_ops = None
        self._pending_automation_label = label
        self._automation_document = document
        self._automation_controller.submit(
            make_replay_job(document, macro, self._guard)
        )

    def _tab_for_result(self, started_on: Optional[Document]) -> Optional[_DocTab]:
        """Return the tab a job's result goes to (REQ-P1-UI-027).

        The tab that holds ``started_on``, that very object, shown or not, and
        ``None`` when no tab holds it any more. With no drawing noted, the tab
        shown.
        """
        if started_on is None:
            return self.active_tab()
        return next((t for t in self._tabs_data if t.document is started_on), None)

    def _on_automation_result(self, command: Command) -> None:
        """Push a completed automation edit onto its drawing's undo stack (UI-009).

        The worker returns one **unapplied** reversible command with the document
        restored to its pre-run state; wrapping it in a single
        :class:`AutomationCommand` and pushing it applies it on the GUI thread as
        exactly one undoable step. If a recording is active and this run was a
        script / batch / procgen (not a replay), its DSL ops are captured into the
        recording (REQ-P8-LOGIC-004).

        A result whose drawing no tab holds any more is dropped, and one for a
        drawing that is not shown is not recorded on a branch (REQ-P1-UI-027).
        """
        if self._guard.refuses_command():
            self._pending_automation_ops = None  # dropped, and not recorded
            return
        record = self._tab_for_result(self._automation_document)
        if record is None or command is None:
            self._pending_automation_ops = None  # dropped, and not recorded
            return
        # The recorder writes into the active drawing, whichever it is given.
        shown = record is self.active_tab()
        label = self._pending_automation_label or self.tr("Automation")
        record.stack.push(
            AutomationCommand(
                command,
                record.scene.refresh_all,
                label,
                record_trace=(self._branching_session.record_traces if shown else None),
                document=record.document,
            )
        )
        if self._macro_controls.is_recording() and self._pending_automation_ops:
            self._macro_controls.add_recorded_ops(self._pending_automation_ops)
        self._pending_automation_ops = None

    def _on_automation_failed(self, message: str) -> None:
        """Surface a failed / denied / bounded automation run gracefully (UI-008).

        No command is pushed, so the document is left uncorrupted from the undo
        stack's perspective (the worker restores the document before returning; a
        failing dispatch returns no command). A malformed input never executes.
        """
        self._pending_automation_ops = None
        QMessageBox.warning(self, self.tr("Automation Error"), message)

    def _on_automation_busy(self, busy: bool) -> None:
        """Guard the undo stack + surface run status while an automation is live.

        Undo / redo are disabled during the brief off-thread run so the GUI thread
        cannot mutate the document concurrently with the worker; a non-blocking
        status message reflects the run. Also respects a live timelapse playback
        lock (``self._playback_locked``, REQ-P9-UI-016) so this handler can never
        re-enable undo/redo out from under it.
        """
        self._refresh_undo_redo_enabled()
        self._refresh_checkpoints_action()
        if busy:
            self.statusBar().showMessage(self.tr("Running automation…"))
        else:
            # A result is delivered before its run ends, so it has been read.
            self._automation_document = None
            self.statusBar().clearMessage()

    # -- Undo and Redo ----------------------------------------------------

    def _refresh_undo_redo_enabled(self, *_signal: object) -> None:
        """Decide whether Undo and Redo are enabled, for every cause.

        The group's history, a running automation and a timelapse playback
        are read together, so that no signal of the group takes a lock off.
        A held gesture disables nothing: the command is refused instead.
        """
        free = not (self._playback_locked or self._automation_controller.is_busy())
        self._undo_action.setEnabled(free and self._undo_group.canUndo())
        self._redo_action.setEnabled(free and self._undo_group.canRedo())

    def _on_undo(self) -> None:
        if self._guard.refuses_command():
            return
        self._undo_group.undo()

    def _on_redo(self) -> None:
        if self._guard.refuses_command():
            return
        self._undo_group.redo()

    def _bind_automation(self, record: "_DocTab") -> None:
        """Point the procgen / batch panels at the active document (view state)."""
        self._batch_recolour_panel.set_frame_count(len(record.document.frames))

    # -- AI assistant (REQ-P14-UI-001..004) -------------------------------

    def _assistant_backend(self) -> Optional[ChatBackend]:
        """Build the current assistant backend from the persisted config (or ``None``).

        Probed fresh by the dock on each send so a configuration change takes effect
        immediately. Returns a provider-agnostic ``data/llm`` adapter (an
        :class:`~pixelart_creator.logic.assistant.ChatBackend`) or ``None`` when no
        provider is configured — the dock degrades to a clear "not configured" state.
        No provider is named here and no key is handled: construction is cheap and the
        key is read lazily from the OS keyring inside ``data/llm`` at request time
        (REQ-P14-DATA-006/-007).
        """
        config = load_config()
        if config is None:
            return None
        return build_backend(config)

    def _on_assistant_edits(self, commands: object, label: str) -> None:
        """Push one assistant turn's edits onto its drawing's undo stack (UI-003).

        The worker restored the live document and marshalled back the turn's ordered
        **unapplied** commands; wrapping them in a single :class:`AssistantCommand` and
        pushing it applies them on the GUI thread as exactly one undoable step (the
        observable mutation is strictly GUI-thread). A chat-only turn produces no
        command and reaches here with an empty sequence (nothing is pushed).

        The edits go where the automation's go (REQ-P1-UI-027), by the drawing
        :meth:`Assistant_Dock.turn_document` names.
        """
        if self._guard.refuses_command():
            return
        record = self._tab_for_result(self._assistant_dock_widget.turn_document())
        if record is None or not commands:
            return
        shown = record is self.active_tab()
        text = label or self.tr("Assistant edit")
        turn_commands = tuple(cast(Sequence[Command], commands))
        record.stack.push(
            AssistantCommand(
                turn_commands,
                record.scene.refresh_all,
                text,
                record_trace=(self._branching_session.record_traces if shown else None),
                document=record.document,
            )
        )

    # -- i18n -------------------------------------------------------------

    def _apply_formatting_locale_to_spin_boxes(self) -> None:
        """Give every integer and decimal field of the window the formatting locale.

        Run once, right after the language is installed at startup: the panels
        are built before that point, so their fields read the manager's initial
        locale when they were made. Not connected to ``languageChanged``; a field
        keeps the locale it was given until it is built again.
        """
        locale = i18n.current_formatting_locale()
        for spin in self.findChildren(QSpinBox):
            spin.setLocale(locale)
        for dspin in self.findChildren(QDoubleSpinBox):
            dspin.setLocale(locale)

    def _retranslate_undo_redo(self) -> None:
        """Re-set Edit > Undo / Redo as translated prefix + command text."""
        undo_prefix = self.tr("&Undo")
        redo_prefix = self.tr("&Redo")
        undo_text = self._undo_group.undoText()
        redo_text = self._undo_group.redoText()
        self._undo_action.setText(
            f"{undo_prefix} {undo_text}" if undo_text else undo_prefix
        )
        self._redo_action.setText(
            f"{redo_prefix} {redo_text}" if redo_text else redo_prefix
        )

    def _retranslate(self) -> None:
        self.setWindowTitle(about_info.window_title(self.tr("PixelArt Creator")))
        self._retranslate_undo_redo()
        self._checkpoints_action.setText(self.tr("Checkpoints…"))
        self._toolbar.setWindowTitle(self.tr("Tools"))
        self._palette_dock.setWindowTitle(self.tr("Palette"))
        self._symmetry_dock.setWindowTitle(self.tr("Symmetry"))
        self._layer_dock.setWindowTitle(self.tr("Layers"))
        self._timeline_dock.setWindowTitle(self.tr("Timeline"))
        self._onion_dock.setWindowTitle(self.tr("Onion Skin"))
        self._tags_dock.setWindowTitle(self.tr("Frame Tags"))
        self._editor_dock.setWindowTitle(self.tr("Palette Editor"))
        self._constraint_dock.setWindowTitle(self.tr("Constraints"))
        self._ramp_dock.setWindowTitle(self.tr("Shade Ramps"))
        self._cycling_dock.setWindowTitle(self.tr("Colour Cycling"))
        self._analytics_dock.setWindowTitle(self.tr("Analytics"))
        self._tileset_dock.setWindowTitle(self.tr("Tileset Editor"))
        self._tilemap_layer_dock.setWindowTitle(self.tr("Tilemap Layers"))
        self._tilemap_dock.setWindowTitle(self.tr("Tilemap Canvas"))
        self._batch_dock.setWindowTitle(self.tr("Batch Export"))
        self._macro_dock.setWindowTitle(self.tr("Macros"))
        self._script_dock.setWindowTitle(self.tr("Script Runner"))
        self._plugin_dock.setWindowTitle(self.tr("Plugins"))
        self._batch_recolour_dock.setWindowTitle(self.tr("Batch Recolour"))
        self._procgen_dock.setWindowTitle(self.tr("Procedural Generation"))
        self._shared_dock.setWindowTitle(self.tr("Shared Projects"))
        self._comments_dock.setWindowTitle(self.tr("Comments"))
        self._presence_dock.setWindowTitle(self.tr("Presence"))
        self._branching_dock.setWindowTitle(self.tr("Branching"))
        self._asset_library_dock.setWindowTitle(self.tr("Asset Library"))
        self._asset_search_dock.setWindowTitle(self.tr("Asset Search"))
        self._asset_tagging_dock.setWindowTitle(self.tr("Asset Tagging"))
        self._dependency_dock.setWindowTitle(self.tr("Dependency Graph"))
        self._version_browser_dock.setWindowTitle(self.tr("Asset Versions"))
        self._reuse_dock.setWindowTitle(self.tr("Asset Reuse"))
        # Phase-9 aid docks: without a windowTitle their Aids-menu toggleViewAction
        # renders blank and never retranslates. Reuse each widget's own catalogue
        # title ("Real-Size Preview" / "Timelapse") so the toggles are labelled.
        self._preview_dock.setWindowTitle(self.tr("Real-Size Preview"))
        self._timelapse_dock.setWindowTitle(self.tr("Timelapse"))
        self._timelapse_frame_view_dock.setWindowTitle(self.tr("Reopened Recording"))
        self._tab_widget.setAccessibleName(self.tr("Open documents"))
        self._float_hint.setAccessibleName(self.tr("Floating selection status"))
        self._update_float_hint()

        labels = {
            PencilTool.tool_id: self.tr("Pencil"),
            EraserTool.tool_id: self.tr("Eraser"),
            FloodFillTool.tool_id: self.tr("Fill"),
            LineTool.tool_id: self.tr("Line"),
            PickerTool.tool_id: self.tr("Colour picker"),
            RectangleTool.tool_id: self.tr("Rectangle"),
            EllipseTool.tool_id: self.tr("Ellipse"),
            RectSelectTool.tool_id: self.tr("Rectangle select"),
            LassoTool.tool_id: self.tr("Lasso select"),
            MagicWandTool.tool_id: self.tr("Magic wand"),
            DitherTool.tool_id: self.tr("Dither"),
        }
        for tool_id, action in self._tool_actions.items():
            label = labels[tool_id]
            action.setText(label)
            # Surface the assigned key in the tooltip so it is discoverable.
            shortcut = action.shortcut().toString()
            action.setToolTip(f"{label} ({shortcut})" if shortcut else label)

        self._new_action.setText(self.tr("&New"))
        self._open_action.setText(self.tr("&Open…"))
        self._save_action.setText(self.tr("&Save"))
        self._save_as_action.setText(self.tr("Save &As…"))
        self._export_action.setText(self.tr("&Export…"))
        self._close_action.setText(self.tr("&Close"))

        self._cloud_connect_action.setText(self.tr("&Connect…"))
        self._cloud_disconnect_action.setText(self.tr("&Disconnect"))
        self._cloud_save_action.setText(self.tr("&Save to Cloud…"))
        self._cloud_open_action.setText(self.tr("&Open from Cloud…"))
        self._cloud_versions_action.setText(self.tr("&Version History…"))
        self._update_cloud_status()
        self._realtime_connect_action.setText(self.tr("Start &Real-time…"))
        self._realtime_disconnect_action.setText(self.tr("Stop Real-&time"))
        self._live_cursors_action.setText(self.tr("Show &Live Cursors"))
        self._zoom_in_action.setText(self.tr("Zoom &In"))
        self._zoom_out_action.setText(self.tr("Zoom &Out"))
        self._fit_action.setText(self.tr("&Fit to View"))
        self._fit_content_action.setText(self.tr("Fit to &Content"))
        self._grid_action.setText(self.tr("Show &Grid"))
        self._snap_action.setText(self.tr("&Snap to Grid"))
        self._aa_off_action.setText(self.tr("&Anti-aliasing Off"))
        self._tiled_action.setText(self.tr("&Tiled Mode"))
        self._theme_light_action.setText(self.tr("Light"))
        self._theme_dark_action.setText(self.tr("Dark"))
        self._retranslate_appearance()

        self._new_tileset_action.setText(self.tr("New Tileset from Image…"))
        self._new_tilemap_action.setText(self.tr("New Tilemap"))
        self._import_tiled_action.setText(self.tr("Import Tiled JSON…"))
        self._export_tiled_action.setText(self.tr("Export Tiled JSON…"))
        self._stamp_action.setText(self.tr("Stamp Tool"))
        self._stamp_action.setToolTip(self.tr("Place the selected tile"))
        self._erase_tile_action.setText(self.tr("Tile Eraser"))
        self._erase_tile_action.setToolTip(self.tr("Clear the target cell"))
        self._fill_tile_action.setText(self.tr("Rectangle Fill"))
        self._fill_tile_action.setToolTip(
            self.tr("Fill a dragged rectangle with the selected tile")
        )
        self._stamp_flip_h_action.setText(self.tr("Flip Stamp Horizontal"))
        self._stamp_flip_v_action.setText(self.tr("Flip Stamp Vertical"))
        self._stamp_rotate_action.setText(self.tr("Rotate Stamp 90° CW"))

        # Mnemonics make the drawing-mode toggles keyboard-reachable (A11Y-P2-1);
        # letters are disjoint from the other View-menu entries.
        self._filled_action.setText(self.tr("Fille&d Shapes"))
        self._pixel_perfect_action.setText(self.tr("&Pixel Perfect"))
        self._tolerance_label.setText(self.tr("Tolerance"))
        self._tolerance_spin.setAccessibleName(self.tr("Magic-wand tolerance"))
        self._dither_mode_label.setText(self.tr("Dither"))
        self._dither_mode_combo.setAccessibleName(self.tr("Dither mode"))
        self._dither_mode_combo.setItemText(0, self.tr("Ordered (Bayer)"))
        self._dither_mode_combo.setItemText(1, self.tr("Floyd–Steinberg"))
        self._extract_action.setText(self.tr("&Extract from Image…"))
        self._swap_action.setText(self.tr("Palette &Swap…"))
        # Mnemonics X / C are unique within the &Palette menu; no global shortcut.
        self._to_indexed_action.setText(self.tr("Convert to Inde&xed"))
        self._to_rgba_action.setText(self.tr("&Convert to RGBA"))

        self._select_all_action.setText(self.tr("Select &All"))
        self._deselect_action.setText(self.tr("&Deselect"))
        self._invert_action.setText(self.tr("&Invert Selection"))
        self._clear_action.setText(self.tr("&Clear Selection"))

        self._flip_h_action.setText(self.tr("Flip &Horizontal"))
        self._flip_v_action.setText(self.tr("Flip &Vertical"))
        self._rotate_cw_action.setText(self.tr("Rotate 90° C&W"))
        self._rotate_ccw_action.setText(self.tr("Rotate 90° &CCW"))
        self._scale_action.setText(self.tr("&Scale…"))
        self._canvas_size_action.setText(self.tr("Canvas S&ize…"))
        self._rotsprite_action.setText(self.tr("&Rotate (RotSprite)…"))

        self._guides_action.setText(self.tr("Guides && &Rulers"))
        self._iso_action.setText(self.tr("&Isometric Grid"))
        self._iso_config_action.setText(self.tr("&Configure Isometric Grid…"))
        self._perspective_action.setText(self.tr("&Perspective Grid"))
        self._perspective_config_action.setText(self.tr("Confi&gure Perspective…"))
        self._new_view_action.setText(self.tr("&New View"))
        self._reference_board_action.setText(self.tr("Reference &Board"))

        self._file_menu.setTitle(self.tr("&File"))
        self._edit_menu.setTitle(self.tr("&Edit"))
        self._select_menu.setTitle(self.tr("&Select"))
        self._image_menu.setTitle(self.tr("&Image"))
        self._view_menu.setTitle(self.tr("&View"))
        self._aids_menu.setTitle(self.tr("Visual Ai&ds"))
        self._palette_menu.setTitle(self.tr("&Palette"))
        self._tilemap_menu.setTitle(self.tr("Tile&map"))
        self._automation_menu.setTitle(self.tr("&Automation"))
        self._cloud_menu.setTitle(self.tr("&Cloud"))
        self._library_menu.setTitle(self.tr("&Library"))
        self._register_active_document_action.setText(
            self.tr("&Register Active Document…")
        )
        self._register_selection_action.setText(self.tr("Register &Selection…"))
        self._import_library_artifact_action.setText(self.tr("&Import Asset…"))
        self._export_library_artifact_action.setText(self.tr("&Export Asset…"))
        self._export_project_bundle_action.setText(self.tr("Export Project &Bundle…"))
        self._import_project_bundle_action.setText(self.tr("I&mport Project Bundle…"))
        self._theme_menu.setTitle(self.tr("&Theme"))
        self._language_menu.setTitle(self.tr("La&nguage"))
        self._help_menu.setTitle(self.tr("&Help"))
        self._user_guide_action.setText(self.tr("&User Guide"))
        self._about_action.setText(self.tr("&About PixelArt Creator"))

    def _style_label(self, style_id: str) -> str:
        """Return the translated menu text of a style (``&&`` is a literal ``&``)."""
        labels = {
            STYLE_WASHI_KINTSUGI: self.tr("Washi && Kintsugi"),
            STYLE_EDO_NIGHT: self.tr("Edo Night"),
            STYLE_ARCADE_KIKKO: self.tr("Arcade Kikko"),
        }
        return labels.get(style_id, style_id)

    def _retranslate_appearance(self) -> None:
        """Re-set the Theme menu's appearance controls (F5)."""
        self._style_menu.setTitle(self.tr("&Style"))
        self._style_menu.menuAction().setStatusTip(self.tr("Choose the visual style"))
        for style_id, style_action in self._style_actions.items():
            style_action.setText(self._style_label(style_id))
        self._use_system_font_action.setText(self.tr("Use system &font"))
        self._use_system_font_action.setStatusTip(
            self.tr("Use the operating system's interface font instead of Nifen Art")
        )
        self._interface_pixel_perfect_action.setText(
            self.tr("Pixel-perfect &interface")
        )
        self._interface_pixel_perfect_action.setStatusTip(
            self.tr("Scale the interface by whole numbers only (next launch)")
        )

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 (Qt override)
        """Re-translate the main-window strings on a language change (F5)."""
        if event.type() == QEvent.Type.LanguageChange:
            self._retranslate()
        super().changeEvent(event)
