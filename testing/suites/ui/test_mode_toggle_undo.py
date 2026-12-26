"""A mode switch is one undoable entry; a view or tool control is none.

``REQ-P6-UI-030``: operating a control that changes what a saved project holds
adds exactly one entry with a translated label, and Undo and Redo bring back
both the saved state and what the control shows. ``REQ-P6-UI-031``: the
**Auto-tile (Blob-47)** checkbox is such a control. ``REQ-P6-UI-035``: the view
and tool controls add no entry and change no saved field.

Every test drives a ``Main_Window`` through the control the user has (checkbox,
action, button, combo box, mouse click on the canvas) and reads the result from
the undo stack, the document as ``project_io.serialize`` would write it, and the
control itself. Headless; each test runs under the light and the dark theme. The
only files written are under ``tmp_path``.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox

from pixelart_creator.data import project_io
from pixelart_creator.logic.animation import PlaybackMode
from pixelart_creator.logic.autotile import BLOB_TILE_COUNT, AutotileRuleset
from pixelart_creator.logic.blend import BlendMode
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode
from pixelart_creator.ui.frame_tags_panel import Tag_Dialog
from pixelart_creator.ui.main_window import Main_Window
from testing.suites.ui._automation_helpers import write_manifest

TILE = 16

#: The frame ids of a ruleset made from the first tile of the atlas.
FRAMES_FROM_BRUSH = tuple(range(1, BLOB_TILE_COUNT + 1))

#: A frame order no brush produces, so a ruleset rebuilt from the brush instead
#: of restored cannot pass for the previous one.
FRAMES_REVERSED = tuple(range(BLOB_TILE_COUNT, 0, -1))

_PALETTE = [(0, 0, 0, 255), (255, 255, 255, 255), (230, 30, 30, 255)]

Ruleset = Optional[Tuple[int, Tuple[int, ...]]]


# --------------------------------------------------------------------------- #
# The window and the project files it opens                                    #
# --------------------------------------------------------------------------- #


@pytest.fixture
def window(qtbot, theme, mute_message_boxes) -> Main_Window:
    """A ``Main_Window`` in the theme under test; message boxes are recorded."""
    win = Main_Window()
    qtbot.addWidget(win)
    win.set_theme(theme)
    assert win._theme == theme
    return win


@pytest.fixture
def make_project(tmp_path, make_tilemap_setup, make_blob_setup):
    """Factory writing a project with one tilemap and returning its path.

    The atlas holds the 47 blob frames unless ``complete=False``. ``rulesets``
    maps a layer index to the frame ids of the auto-tile ruleset it starts with;
    ``painted`` lists ``(layer index, x, y)`` cells stamped under that ruleset.
    """

    def _make(
        *,
        layers: int = 1,
        frames: int = 1,
        complete: bool = True,
        rulesets: Optional[Dict[int, Tuple[int, ...]]] = None,
        painted: Tuple[Tuple[int, int, int], ...] = (),
    ):
        if complete:
            tileset, tilemap = make_blob_setup(tile=TILE, layers=layers)
        else:
            tileset, tilemap = make_tilemap_setup(
                cols=4, rows=2, tile=TILE, layers=layers
            )
        for index, frame_ids in (rulesets or {}).items():
            tilemap.layers[index].autotile = AutotileRuleset(1, frame_ids)
        for index, x, y in painted:
            tilemap.make_stamp_command(index, x, y, 1).execute()
        document = Document(64, 64, palette=Palette(_PALETTE))
        for _ in range(frames - 1):
            document.add_frame()
        document.make_add_tileset_command(tileset).execute()
        document.make_add_tilemap_command(tilemap).execute()
        path = tmp_path / "toggle.pixproj"
        project_io.save_project(document, path)
        return path

    return _make


def _open(window: Main_Window, path):
    """Open ``path`` in a new tab; its undo history is empty."""
    window.open_document(str(path))
    record = window.active_tab()
    assert record.stack.count() == 0
    return record


def _saved(record) -> Dict[str, Any]:
    """Everything a save of this tab's document would write."""
    return project_io.serialize(record.document)


def _ruleset(record, layer: int = 0) -> Ruleset:
    ruleset = record.document.tilemaps[0].layers[layer].autotile
    if ruleset is None:
        return None
    return (ruleset.terrain_gid, tuple(ruleset.frame_gids))


def _logical_plane(record, layer: int = 0) -> Dict[Tuple[int, int], int]:
    cells = record.document.tilemaps[0].layers[layer]
    return {(x, y): cells.get_logical(x, y) for x in range(-2, 8) for y in range(-2, 8)}


def _select_layer(window: Main_Window, index: int) -> None:
    """Select a tilemap layer in the panel (the list shows the top layer first)."""
    rows = window._tilemap_layer_panel._list
    rows.setCurrentRow(rows.count() - 1 - index)
    assert window._tilemap_layer_panel.active_layer() == index


def _box(window: Main_Window):
    return window._tilemap_layer_panel._autotile_check


def _click_box(window: Main_Window) -> None:
    assert _box(window).isEnabled()
    _box(window).click()


def _click_cell(qtbot, window: Main_Window, x: int, y: int) -> None:
    """Left-click the tilemap canvas in the middle of cell ``(x, y)``."""
    canvas = window._tilemap_canvas
    point = canvas.mapFromScene(QPointF((x + 0.5) * TILE, (y + 0.5) * TILE))
    qtbot.mouseClick(canvas.viewport(), Qt.MouseButton.LeftButton, pos=point)


def _undo(window: Main_Window) -> None:
    window._undo_action.trigger()


def _redo(window: Main_Window) -> None:
    window._redo_action.trigger()


def _label_in(window: Main_Window, language: str, operate: Callable[[], None]) -> str:
    """Run ``operate`` with the interface in ``language``; return the new label."""
    manager = window._language_manager
    stack = window.active_tab().stack
    before = stack.index()
    assert manager.set_language(language) is True
    try:
        operate()
        assert (
            stack.index() == before + 1
        ), f"expected one new undo entry, got {stack.index() - before}"
        return stack.undoText()
    finally:
        manager.set_language("en")


# --------------------------------------------------------------------------- #
# Auto-tile (REQ-P6-UI-031)                                                    #
# --------------------------------------------------------------------------- #


def test_req_p6_ui_031_switching_auto_tile_on_is_one_entry_with_undo_and_redo(
    window, make_project
):
    """REQ-P6-UI-031: one tick, one entry; Undo unticks and removes the ruleset."""
    record = _open(window, make_project())
    _select_layer(window, 0)
    window._tilemap_canvas.set_brush_gid(1)
    before = _saved(record)

    _click_box(window)

    assert _box(window).isChecked()
    assert _ruleset(record) == (1, FRAMES_FROM_BRUSH)
    assert record.stack.count() == 1, "ticking Auto-tile added no undo entry"
    assert record.stack.index() == 1
    switched_on = _saved(record)
    assert switched_on != before

    _undo(window)

    assert not _box(window).isChecked()
    assert _ruleset(record) is None
    assert _saved(record) == before
    assert record.stack.index() == 0

    _redo(window)

    assert _box(window).isChecked()
    assert _saved(record) == switched_on
    assert (record.stack.count(), record.stack.index()) == (1, 1)


def test_req_p6_ui_031_switching_auto_tile_off_is_one_entry_and_restores_exactly(
    window, make_project
):
    """REQ-P6-UI-031: one Undo brings back the previous ruleset and logical plane."""
    path = make_project(
        rulesets={0: FRAMES_REVERSED}, painted=((0, 1, 1), (0, 2, 1), (0, 2, 2))
    )
    record = _open(window, path)
    _select_layer(window, 0)
    window._tilemap_canvas.set_brush_gid(2)  # not the terrain tile of the ruleset
    before = _saved(record)
    plane = _logical_plane(record)
    assert _box(window).isChecked()
    assert sum(1 for gid in plane.values() if gid) == 3

    _click_box(window)

    assert not _box(window).isChecked()
    assert _ruleset(record) is None
    assert record.stack.count() == 1, "unticking Auto-tile added no undo entry"
    switched_off = _saved(record)

    _undo(window)

    assert _box(window).isChecked()
    assert _ruleset(record) == (1, FRAMES_REVERSED)
    assert _logical_plane(record) == plane
    assert _saved(record) == before
    assert record.stack.index() == 0

    _redo(window)

    assert not _box(window).isChecked()
    assert _ruleset(record) is None
    assert _saved(record) == switched_off


def test_req_p6_ui_031_stamps_under_auto_tile_stay_separate_entries(
    qtbot, window, make_project
):
    """REQ-P6-UI-031: enable, stamp, stamp is three entries; three Undos go back."""
    record = _open(window, make_project())
    _select_layer(window, 0)
    window._tilemap_canvas.set_brush_gid(1)
    before = _saved(record)
    layer = record.document.tilemaps[0].layers[0]

    _click_box(window)
    _click_cell(qtbot, window, 1, 1)
    _click_cell(qtbot, window, 2, 1)

    assert (layer.get_logical(1, 1), layer.get_logical(2, 1)) == (1, 1)
    assert record.stack.count() == 3, "expected the switch and two stamps"
    labels = [record.stack.text(i) for i in range(3)]
    assert labels[1] == labels[2] != labels[0]

    _undo(window)
    assert (layer.get_logical(1, 1), layer.get_logical(2, 1)) == (1, 0)
    assert _box(window).isChecked()

    _undo(window)
    assert (layer.get_logical(1, 1), layer.get_logical(2, 1)) == (0, 0)
    assert _box(window).isChecked()
    assert _ruleset(record) == (1, FRAMES_FROM_BRUSH)

    _undo(window)
    assert not _box(window).isChecked()
    assert _saved(record) == before
    assert record.stack.index() == 0


@pytest.mark.parametrize(
    "starts_on", [False, True], ids=["switched-on", "switched-off"]
)
def test_req_p6_ui_031_undoing_everything_then_saving_keeps_the_state_shown(
    window, make_project, tmp_path, starts_on
):
    """REQ-P6-UI-031: no auto-tile state is left behind the undo history."""
    frame_ids = FRAMES_REVERSED
    record = _open(window, make_project(rulesets={0: frame_ids} if starts_on else {}))
    _select_layer(window, 0)
    window._tilemap_canvas.set_brush_gid(1)
    expected = (1, frame_ids) if starts_on else None

    _click_box(window)
    assert _box(window).isChecked() is not starts_on
    for _ in range(10):  # everything the user can undo
        if not window._undo_action.isEnabled():
            break
        _undo(window)
    assert not window._undo_action.isEnabled()

    assert _box(window).isChecked() is starts_on, "the switch could not be undone"
    assert _ruleset(record) == expected

    saved_path = tmp_path / "after.pixproj"
    assert window.save_document(str(saved_path)) is True
    reopened = project_io.load_project(saved_path)
    ruleset = reopened.tilemaps[0].layers[0].autotile
    assert (
        None if ruleset is None else (ruleset.terrain_gid, tuple(ruleset.frame_gids))
    ) == expected


@pytest.mark.parametrize(
    "toggled_starts_on", [False, True], ids=["switched-on", "switched-off"]
)
def test_req_p6_ui_030_undo_from_another_layer_keeps_that_layers_checkbox(
    window, make_project, toggled_starts_on
):
    """REQ-P6-UI-030: Undo restores the switched layer; the box shows the selected."""
    other_on = not toggled_starts_on
    rulesets = {}
    if toggled_starts_on:
        rulesets[0] = FRAMES_REVERSED
    if other_on:
        rulesets[1] = FRAMES_REVERSED
    record = _open(window, make_project(layers=2, rulesets=rulesets))
    window._tilemap_canvas.set_brush_gid(1)
    before = _saved(record)
    other_ruleset = _ruleset(record, 1)

    _select_layer(window, 0)
    _click_box(window)
    assert record.stack.count() == 1, "the switch added no undo entry"
    switched = _saved(record)
    _select_layer(window, 1)
    assert _box(window).isChecked() is other_on

    _undo(window)

    assert _saved(record) == before
    assert _ruleset(record, 1) == other_ruleset
    assert _box(window).isChecked() is other_on

    _redo(window)

    assert _saved(record) == switched
    assert _box(window).isChecked() is other_on
    _select_layer(window, 0)
    assert _box(window).isChecked() is not toggled_starts_on


def test_req_p6_ui_031_a_refused_switch_adds_no_entry(
    window, make_project, mute_message_boxes
):
    """REQ-P6-UI-031: an atlas without the 47 frames is refused with a notice only."""
    record = _open(window, make_project(complete=False))
    _select_layer(window, 0)
    window._tilemap_canvas.set_brush_gid(1)
    before = _saved(record)

    _click_box(window)

    assert [kind for kind, _title, _text in mute_message_boxes] == ["warning"]
    assert not _box(window).isChecked()
    assert _ruleset(record) is None
    assert _saved(record) == before
    assert record.stack.count() == 0


def test_req_p6_ui_030_the_auto_tile_entry_has_a_translated_label(window, make_project):
    """REQ-P6-UI-030: the entry's label names auto-tile and follows the language."""
    record = _open(window, make_project())
    _select_layer(window, 0)
    window._tilemap_canvas.set_brush_gid(1)

    in_russian = _label_in(window, "ru", lambda: _click_box(window))
    _undo(window)
    in_english = _label_in(window, "en", lambda: _click_box(window))

    assert record.stack.count() == 1
    assert in_russian and in_english
    assert "tile" in in_english.lower()
    assert in_russian != in_english


# --------------------------------------------------------------------------- #
# The other switches that are saved with the project (REQ-P6-UI-030)           #
# --------------------------------------------------------------------------- #


def _layer_row(window: Main_Window):
    """The control row of the top layer (rebuilt by some operations)."""
    tree = window._layer_panel._tree
    return tree.itemWidget(tree.topLevelItem(0), 0)


def _choose_multiply(window: Main_Window) -> None:
    combo = _layer_row(window)._blend
    combo.setCurrentIndex(combo.findData(BlendMode.MULTIPLY))


#: name -> (the user's gesture, what the control shows, the saved attribute)
_LAYER_SWITCHES = {
    "visibility": (
        lambda w: _layer_row(w)._vis.click(),
        lambda w: _layer_row(w)._vis.isChecked(),
        "visible",
    ),
    "lock": (
        lambda w: _layer_row(w)._lock.click(),
        lambda w: _layer_row(w)._lock.isChecked(),
        "locked",
    ),
    "blend-mode": (
        _choose_multiply,
        lambda w: _layer_row(w)._blend.currentData(),
        "blend_mode",
    ),
    "reference": (
        lambda w: w._layer_panel._reference_action.trigger(),
        lambda w: w._layer_panel._reference_action.isChecked(),
        "reference",
    ),
}


@pytest.mark.parametrize("switch", sorted(_LAYER_SWITCHES))
def test_req_p6_ui_030_a_layer_switch_is_one_labelled_entry(window, switch):
    """REQ-P6-UI-030: one entry, a translated label, control and state round-trip."""
    operate, shown, attribute = _LAYER_SWITCHES[switch]
    window.new_document()
    record = window.active_tab()
    tree = window._layer_panel._tree
    tree.setCurrentItem(tree.topLevelItem(0))

    def value():
        return getattr(record.document.frames[0].layers[-1], attribute)

    before, first_value, first_shown = _saved(record), value(), shown(window)

    in_russian = _label_in(window, "ru", lambda: operate(window))

    changed, changed_value, changed_shown = _saved(record), value(), shown(window)
    assert changed != before
    assert changed_value != first_value
    assert changed_shown != first_shown

    _undo(window)
    assert (_saved(record), value(), shown(window)) == (
        before,
        first_value,
        first_shown,
    )

    _redo(window)
    assert (_saved(record), value(), shown(window)) == (
        changed,
        changed_value,
        changed_shown,
    )

    _undo(window)
    in_english = _label_in(window, "en", lambda: operate(window))
    assert in_russian and in_english and in_russian != in_english


def test_req_p6_ui_030_colour_mode_conversion_is_one_labelled_entry(window):
    """REQ-P6-UI-030: each conversion is one entry and the two commands follow it."""
    window.new_document()
    record = window.active_tab()
    window._layer_panel._add_action.trigger()  # an entry that must stay

    def shown():
        return (
            window._to_indexed_action.isEnabled(),
            window._to_rgba_action.isEnabled(),
        )

    entries = record.stack.index()
    before = _saved(record)
    assert shown() == (True, False)

    in_russian = _label_in(window, "ru", window._to_indexed_action.trigger)
    indexed = _saved(record)
    assert record.document.mode is ColorMode.INDEXED
    assert shown() == (False, True)

    _undo(window)
    assert (_saved(record), shown()) == (before, (True, False))
    _redo(window)
    assert (_saved(record), shown()) == (indexed, (False, True))

    window._to_rgba_action.trigger()
    assert record.stack.index() == entries + 2
    assert (record.document.mode, shown()) == (ColorMode.RGBA, (True, False))
    _undo(window)
    assert (_saved(record), shown()) == (indexed, (False, True))

    _undo(window)
    in_english = _label_in(window, "en", window._to_indexed_action.trigger)
    assert in_russian and in_english and in_russian != in_english


def test_req_p6_ui_030_a_tag_playback_mode_change_is_one_labelled_entry(
    window, monkeypatch
):
    """REQ-P6-UI-030: Edit Tag with another playback mode is one entry."""
    window.new_document()
    record = window.active_tab()
    record.document.make_add_tag_command("walk", 0, 0).execute()
    panel = window._frame_tags_panel
    panel.rebuild()

    def choose_ping_pong(dialog):
        combo = dialog._mode_combo
        combo.setCurrentIndex(combo.findData(PlaybackMode.PING_PONG))
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(Tag_Dialog, "exec", choose_ping_pong)

    def operate():
        panel._list.setCurrentRow(0)
        panel._edit_action.trigger()

    def state():
        return (
            _saved(record),
            record.document.frame_tags[0].mode,
            panel._list.item(0).text(),
        )

    first = state()
    in_russian = _label_in(window, "ru", operate)
    changed = state()
    assert changed[1] is PlaybackMode.PING_PONG
    assert changed[0] != first[0]
    assert changed[2] != first[2]

    _undo(window)
    assert state() == first
    _redo(window)
    assert state() == changed

    _undo(window)
    in_english = _label_in(window, "en", operate)
    assert in_russian and in_english and in_russian != in_english


# --------------------------------------------------------------------------- #
# View and tool controls (REQ-P6-UI-035)                                       #
# --------------------------------------------------------------------------- #

Gestures = Tuple[Callable[[], Any], List[Callable[[], None]]]


def _twice(read: Callable[[], Any], gesture: Callable[[], None]) -> Gestures:
    """A two-state control: switch it, then switch it back."""
    return read, [gesture, gesture]


def _action(action) -> Gestures:
    return _twice(action.isChecked, action.trigger)


def _other_tool(window: Main_Window) -> Gestures:
    first = window._active_tool_id
    other = next(tool for tool in window._tool_actions if tool != first)
    canvas = window._tilemap_canvas
    return (
        lambda: (window._active_tool_id, canvas._tool),
        [
            window._tool_actions[other].trigger,
            window._erase_tile_action.trigger,
        ],
    )


def _mask_edit(window: Main_Window) -> Gestures:
    scene = window.active_tab().scene
    return _twice(scene.is_mask_edit, window._layer_panel._mask_edit_action.trigger)


def _playback(window: Main_Window) -> Gestures:
    controls = window._playback_controls
    return controls.is_playing, [controls._play_button.click, controls.stop]


def _theme_switch(window: Main_Window) -> Gestures:
    actions = [window._theme_light_action, window._theme_dark_action]
    if window._theme == "light":
        actions.reverse()
    return lambda: window._theme, [action.trigger for action in actions]


def _combo(read: Callable[[], Any], combo) -> Gestures:
    return read, [
        lambda: combo.setCurrentIndex(1),
        lambda: combo.setCurrentIndex(0),
    ]


#: The view and tool controls, each with what shows that it did something.
_VIEW_CONTROLS: Dict[str, Callable[[Main_Window], Gestures]] = {
    "grid": lambda w: _action(w._grid_action),
    "snap": lambda w: _twice(lambda: w._snap, w._snap_action.trigger),
    "filled-shape": lambda w: _action(w._filled_action),
    "pixel-perfect": lambda w: _twice(
        lambda: w._pixel_perfect, w._pixel_perfect_action.trigger
    ),
    "tiled-preview": lambda w: _twice(lambda: w._tiled, w._tiled_action.trigger),
    "mask-edit": _mask_edit,
    "onion-skin": lambda w: _twice(
        lambda: w._onion_controls.settings().enabled,
        w._onion_controls._enable_check.click,
    ),
    "guides": lambda w: _action(w._guides_action),
    "isometric-grid": lambda w: _action(w._iso_action),
    "perspective-grid": lambda w: _action(w._perspective_action),
    "live-cursors": lambda w: _action(w._live_cursors_action),
    "symmetry": lambda w: _combo(lambda: w._symmetry_axis, w._symmetry_panel._combo),
    "dither-mode": lambda w: _combo(lambda: w._dither_tool._mode, w._dither_mode_combo),
    "tool-selection": _other_tool,
    "playback": _playback,
    "colour-cycling": lambda w: _twice(
        lambda: w._cycling_panel._timer.isActive(),
        w._cycling_panel._play_button.click,
    ),
    "macro-record": lambda w: _twice(
        w._macro_controls.is_recording, w._macro_controls._record_button.click
    ),
    "timelapse-record": lambda w: _twice(
        w._timelapse_controls.is_recording,
        w._timelapse_controls._record_button.click,
    ),
    "plugin-enable": lambda w: (
        lambda: sorted(w._plugin_manager_panel._handles),
        [
            w._plugin_manager_panel._enable_button.click,
            w._plugin_manager_panel._disable_button.click,
        ],
    ),
    "theme": _theme_switch,
}


@pytest.mark.parametrize("control", list(_VIEW_CONTROLS))
def test_req_p6_ui_035_a_view_or_tool_control_touches_no_history_and_no_file(
    window, make_project, monkeypatch, tmp_path, plugin_isolation, control
):
    """REQ-P6-UI-035: the control works, the history and the saved fields do not."""
    record = _open(window, make_project(frames=2))
    _select_layer(window, 0)
    tree = window._layer_panel._tree
    tree.setCurrentItem(tree.topLevelItem(0))
    window._layer_panel._add_action.trigger()  # a known history: one entry ...
    assert record.stack.count() == 1
    if control == "mask-edit":  # ... or two, when there must be a mask to edit
        window._layer_panel._mask_action.trigger()
        assert record.stack.count() == 2
    if control == "plugin-enable":
        manifest = write_manifest(tmp_path / "plugin.json", name="view-only-plugin")
        monkeypatch.setattr(
            QFileDialog,
            "getOpenFileName",
            staticmethod(lambda *a, **k: (str(manifest), "")),
        )
        monkeypatch.setattr(
            QMessageBox,
            "question",
            staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes),
        )
        window._plugin_manager_panel._install_button.click()

    read, gestures = _VIEW_CONTROLS[control](window)
    history = (record.stack.count(), record.stack.index())
    before = _saved(record)

    for gesture in gestures:
        shown = read()
        gesture()
        assert read() != shown, f"the {control} control did nothing"
        assert (record.stack.count(), record.stack.index()) == history
        assert _saved(record) == before
