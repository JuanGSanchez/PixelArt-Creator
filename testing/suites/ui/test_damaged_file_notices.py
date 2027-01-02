"""The window's notices for damaged files and for files nested too deeply.

REQ-PSI-UI-007, REQ-PSI-UI-008, REQ-PSI-UI-009 and REQ-PSI-DATA-010: a file that
cannot be decoded, or that is nested deeper than 24 levels, is reported by the
failure notice its entry point already shows, once, and changes nothing; content
nested deeper than 24 levels is not saved, and the save shows its own notice. A
file nested exactly 24 levels opens with no notice.

Every row drives the handler the user's action reaches (a panel's button, the
dialog action, or the window's menu action). The document, its undo history and
the open lists are checked in one window case for each notice. Every message box
is recorded and never shown, so nothing modal can block the run, and an error
that leaves a handler is collected and reported as a failure of its own.

Each row runs once, in the light theme; one row for each notice runs in the dark
theme too. Every file is written under pytest's ``tmp_path``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, List, Optional, Tuple

import pytest
from PySide6.QtGui import QUndoCommand, QUndoStack
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QWidget

from pixelart_creator.data import project_io as pio
from pixelart_creator.data.macro_io import load_macro, save_macro
from pixelart_creator.data.tiled_io import export_tilemap, write_tiled_json
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.macro import Macro, Op, record
from pixelart_creator.logic.tilemap import Tilemap
from pixelart_creator.ui import tilemap_io_actions
from pixelart_creator.ui.macro_controls import Macro_Controls
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.plugin_manager_panel import Plugin_Manager_Panel
from pixelart_creator.ui.theme import (
    DEFAULT_STYLE,
    THEME_DARK,
    THEME_LIGHT,
    apply_theme,
)
from pixelart_creator.ui.timelapse_controls import Timelapse_Controls
from testing.suites.ui._automation_helpers import procgen_op, write_manifest

pytestmark = pytest.mark.timeout(120)

# --------------------------------------------------------------------------- #
# The notices, as the product words them                                      #
# --------------------------------------------------------------------------- #

_INVALID = "A value was not valid for this operation."
_NOT_A_RECORDING = (
    "This file could not be opened. It is missing, unreadable, or not a valid "
    "timelapse recording."
)


@dataclass(frozen=True)
class _Notice:
    title: str
    text: str


_IMPORT_FAILED = _Notice("Import Failed", f"Could not import the map:\n{_INVALID}")
_LOAD_MACRO_FAILED = _Notice("Load Macro Failed", _INVALID)
_TIMELAPSE_OPEN_FAILED = _Notice("Open Failed", _NOT_A_RECORDING)
_INSTALL_FAILED = _Notice("Install Failed", _INVALID)
_SAVE_MACRO_FAILED = _Notice("Save Macro Failed", _INVALID)
_MACRO_ERROR = _Notice("Macro Error", _INVALID)
_EXPORT_FAILED = _Notice("Export Failed", f"Could not export the map:\n{_INVALID}")
_RECORDING_SAVE_FAILED = _Notice(
    "Save Failed",
    "This recording could not be saved. The file could not be written, or its "
    "data could not be encoded.",
)


def _project_open_failed(name: str) -> _Notice:
    return _Notice("Open Failed", f"Could not open {name}:\n{_INVALID}")


def _project_save_failed(name: str) -> _Notice:
    return _Notice(
        "Save Failed",
        f"Could not save {name}:\nThe project could not be opened again in its "
        "current state, so it was not saved.",
    )


# --------------------------------------------------------------------------- #
# Theme: each row once in light, one row of each notice in dark as well        #
# --------------------------------------------------------------------------- #


@pytest.fixture(autouse=True)
def theme(request: pytest.FixtureRequest, qapp) -> str:
    """Override the suite's both-theme fixture: light unless a row asks for dark."""
    name = getattr(request, "param", THEME_LIGHT)
    apply_theme(qapp, name, DEFAULT_STYLE)
    return name


_BOTH_THEMES = pytest.mark.parametrize(
    "theme", [THEME_LIGHT, THEME_DARK], indirect=True
)


def _rows(*rows: Tuple[str, Any]) -> List[Any]:
    """``(theme, value)`` cases: every row in light, the first in dark as well."""
    cases = [pytest.param(THEME_LIGHT, value, id=f"light-{n}") for n, value in rows]
    name, value = rows[0]
    cases.append(pytest.param(THEME_DARK, value, id=f"dark-{name}"))
    return cases


# --------------------------------------------------------------------------- #
# Recording what the user is shown, and what escapes                           #
# --------------------------------------------------------------------------- #


@pytest.fixture
def notices(monkeypatch) -> List[_Notice]:
    """Record every message box instead of showing it."""
    seen: List[_Notice] = []

    def _static(answer: Any) -> Any:
        def _call(parent, title, text, *args, **kwargs):
            seen.append(_Notice(title, text))
            return answer

        return staticmethod(_call)

    for kind in ("warning", "critical", "information"):
        monkeypatch.setattr(QMessageBox, kind, _static(QMessageBox.StandardButton.Ok))
    monkeypatch.setattr(
        QMessageBox, "question", _static(QMessageBox.StandardButton.Yes)
    )

    def _exec(self: QMessageBox) -> int:
        seen.append(_Notice(self.windowTitle(), self.text()))
        return int(QMessageBox.StandardButton.Cancel)

    monkeypatch.setattr(QMessageBox, "exec", _exec)
    return seen


def _do(
    qtbot, notices: List[_Notice], action: Callable[[], Any]
) -> Tuple[List[_Notice], List[str], Any]:
    """Run ``action``; return its notices, the errors that escaped, and its result."""
    start = len(notices)
    escaped: List[BaseException] = []
    result: Any = None
    with qtbot.capture_exceptions() as caught:
        try:
            result = action()
        except Exception as exc:  # reported by the caller's assertion
            escaped.append(exc)
    escaped.extend(value for _kind, value, _trace in caught)
    shown = list(notices[start:])
    shown.extend(
        _Notice(top.windowTitle(), top.text())
        for top in QApplication.topLevelWidgets()
        if isinstance(top, QMessageBox) and top.isVisible()
    )
    return shown, [type(error).__name__ for error in escaped], result


def _pick(monkeypatch, path: Path) -> None:
    """Make the next file dialogs answer ``path``, as if the user chose it."""
    answer = staticmethod(lambda *args, **kwargs: (str(path), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", answer)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", answer)


# --------------------------------------------------------------------------- #
# Damaged and deep content                                                     #
# --------------------------------------------------------------------------- #

_NOT_UTF8 = b"\xff\xfe\x00 this is not UTF-8"
_DAMAGED: Tuple[Tuple[str, bytes], ...] = (
    ("not-utf8", _NOT_UTF8),
    ("nested-100000", b"[" * 100_000 + b"]" * 100_000),
    ("integer-4301-digits", b'{"x": ' + b"1" * 4301 + b"}"),
)
_NOT_JSON = b"{ not json"


def _depth(value: Any) -> int:
    """Count nesting over a parsed value, without the product's own counting."""
    deepest = 0
    pending: List[Tuple[Any, int]] = [(value, 1)]
    while pending:
        node, level = pending.pop()
        if isinstance(node, (dict, list)):
            deepest = max(deepest, level)
            children = node.values() if isinstance(node, dict) else node
            pending.extend((child, level + 1) for child in children)
    return deepest


def _nested_list(levels: int) -> List[Any]:
    """A list nested ``levels`` levels, the outermost list included."""
    value: List[Any] = []
    for _ in range(levels - 1):
        value = [value]
    return value


def _nest_file(path: Path, levels: int) -> Path:
    """Add a key ``x`` to the outermost object so the file is nested ``levels``."""
    text = path.read_text(encoding="utf-8").rstrip()
    assert text.endswith("}")
    extra = "[" * (levels - 1) + "]" * (levels - 1)
    text = f'{text[:-1]},"x":{extra}}}'
    assert _depth(json.loads(text)) == levels
    path.write_text(text, encoding="utf-8")
    return path


class _Noop(QUndoCommand):
    def redo(self) -> None:
        pass

    def undo(self) -> None:
        pass


# --------------------------------------------------------------------------- #
# Good files, written by the product                                           #
# --------------------------------------------------------------------------- #


@pytest.fixture
def make_map(make_tilemap_setup) -> Callable[[], Tilemap]:
    def _make() -> Tilemap:
        tileset, tilemap = make_tilemap_setup(cols=2, rows=2, tile=8)
        tilemap.make_stamp_command(0, 1, 1, tileset.first_gid).execute()
        return tilemap

    return _make


def _good_map_file(directory: Path, make_map) -> Path:
    path = directory / "deep.tmj"
    write_tiled_json(path, make_map())
    return path


def _macro(params: Optional[dict] = None) -> Macro:
    if params is None:
        return record([procgen_op()])
    return record([Op(name=procgen_op().name, params=params, seed=1)])


def _deep_params() -> dict:
    """Parameters that make the macro's file nested 25 levels."""
    return {"x": _nested_list(21)}


def _good_macro_file(directory: Path) -> Path:
    return save_macro(_macro(), directory / "deep.pixmacro")


def _good_project_file(directory: Path) -> Path:
    return pio.save_project(Document(8, 8), directory / "deep.pixproj")


@dataclass
class _Recorder:
    """Timelapse controls bound to a three-step history with one recorded frame."""

    controls: Timelapse_Controls
    stack: QUndoStack
    document: Document

    def state(self) -> Tuple[Any, ...]:
        return (
            self.controls.session(),
            self.controls.frame_count(),
            self.controls.is_reopened_recording(),
            self.stack.count(),
            self.stack.index(),
            json.dumps(pio.serialize(self.document), sort_keys=True),
        )


def _recorder(qtbot, document: Document) -> _Recorder:
    controls = Timelapse_Controls()
    qtbot.addWidget(controls)
    stack = QUndoStack()
    controls.bind_undo_stack(
        stack, document_getter=lambda: document, document_id=id(document)
    )
    controls._record_button.setChecked(True)
    stack.push(_Noop())
    controls._record_button.setChecked(False)
    stack.push(_Noop())
    stack.push(_Noop())
    assert controls.frame_count() == 1 and stack.count() == 3
    return _Recorder(controls, stack, document)


def _good_recording_file(qtbot, monkeypatch, directory: Path) -> Path:
    path = directory / "deep.pixtimelapse"
    source = _recorder(qtbot, Document(8, 8))
    _pick(monkeypatch, path)
    source.controls._save_button.click()
    assert path.exists()
    return path


# --------------------------------------------------------------------------- #
# The entry points, driven one row at a time                                   #
# --------------------------------------------------------------------------- #


@pytest.fixture
def parent_widget(qtbot) -> QWidget:
    widget = QWidget()
    qtbot.addWidget(widget)
    return widget


def _import_map(qtbot, monkeypatch, notices, parent: QWidget, path: Path):
    """The import's dialog action: what it returns is all the window adds."""
    _pick(monkeypatch, path)
    return _do(qtbot, notices, lambda: tilemap_io_actions.import_tilemap_dialog(parent))


def _macro_panel(qtbot) -> Macro_Controls:
    """The macro controls holding the macro "Outline" and nothing else."""
    panel = Macro_Controls()
    qtbot.addWidget(panel)
    panel._add_macro(_macro(), "Outline")
    return panel


def _macro_list(panel: Macro_Controls) -> List[str]:
    return [panel._list.item(i).text() for i in range(panel._list.count())]


def _load_macro_file(qtbot, monkeypatch, notices, panel, path: Path):
    _pick(monkeypatch, path)
    return _do(qtbot, notices, panel._load_button.click)


def _open_recording(qtbot, monkeypatch, notices, controls, path: Path):
    _pick(monkeypatch, path)
    return _do(qtbot, notices, controls._load_button.click)


def _plugin_state(panel: Plugin_Manager_Panel) -> Tuple[Any, ...]:
    return (
        [panel._list.item(i).text() for i in range(panel._list.count())],
        panel._list.currentRow(),
        panel._permissions.text(),
        sorted(panel._handles),
        panel._enable_button.isEnabled(),
        panel._disable_button.isEnabled(),
    )


def _add_manifest(qtbot, monkeypatch, notices, panel, path: Path):
    _pick(monkeypatch, path)
    return _do(qtbot, notices, panel._install_button.click)


@pytest.fixture
def outliner_panel(qtbot, monkeypatch, notices, tmp_path):
    """A plugin manager listing "Outliner", added from its manifest and enabled."""
    panel = Plugin_Manager_Panel()
    qtbot.addWidget(panel)
    manifest = write_manifest(tmp_path / "outliner.json", name="Outliner")
    _add_manifest(qtbot, monkeypatch, notices, panel, manifest)
    panel._enable_button.click()
    assert sorted(panel._handles) == ["Outliner"]
    notices.clear()
    yield panel
    panel._disable_button.click()


# --------------------------------------------------------------------------- #
# The window                                                                   #
# --------------------------------------------------------------------------- #


@pytest.fixture
def window(qtbot, english_on_a_spanish_system) -> Main_Window:
    """A window in English whose open document has an undo history of 3 steps."""
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    record_of_tab = main_window.active_tab()
    assert record_of_tab is not None
    for _ in range(3):
        record_of_tab.stack.push(_Noop())
    record_of_tab.stack.setClean()
    return main_window


def _window_state(window: Main_Window) -> Tuple[Any, ...]:
    tab = window.active_tab()
    document = window.active_document()
    assert tab is not None and document is not None
    macros = window._macro_controls
    plugins_panel = window._plugin_manager_panel
    timelapse = window._timelapse_controls
    return (
        window._tab_widget.count(),
        document,
        json.dumps(pio.serialize(document), sort_keys=True),
        len(document.tilesets),
        len(document.tilemaps),
        tab.stack.count(),
        tab.stack.index(),
        tab.stack.isClean(),
        _macro_list(macros),
        timelapse.session(),
        timelapse.frame_count(),
        [
            plugins_panel._list.item(i).text()
            for i in range(plugins_panel._list.count())
        ],
    )


# --------------------------------------------------------------------------- #
# Controls: each entry point shows its notice for a file that is not JSON      #
# --------------------------------------------------------------------------- #


def test_control_not_json_map_shows_the_import_notice_text(
    qtbot, monkeypatch, tmp_path, parent_widget, notices
):
    """Control: the recorder and the import's dialog action work together."""
    path = tmp_path / "broken.tmj"
    path.write_bytes(_NOT_JSON)
    shown, escaped, result = _import_map(
        qtbot, monkeypatch, notices, parent_widget, path
    )
    assert ([n.text for n in shown], escaped) == ([_IMPORT_FAILED.text], [])
    assert result is None


def test_control_not_json_macro_shows_load_macro_failed(
    qtbot, monkeypatch, tmp_path, notices
):
    """Control: the macro load's notice for a file that is not JSON."""
    path = tmp_path / "broken.pixmacro"
    path.write_bytes(_NOT_JSON)
    panel = _macro_panel(qtbot)
    shown, escaped, _ = _load_macro_file(qtbot, monkeypatch, notices, panel, path)
    assert (shown, escaped) == ([_LOAD_MACRO_FAILED], [])
    assert _macro_list(panel) == ["Outline"]


def test_control_not_json_manifest_shows_install_failed(
    qtbot, monkeypatch, tmp_path, notices, outliner_panel
):
    """Control: the plugin manager's notice for a manifest that is not JSON."""
    path = tmp_path / "broken.json"
    path.write_bytes(_NOT_JSON)
    before = _plugin_state(outliner_panel)
    shown, escaped, _ = _add_manifest(qtbot, monkeypatch, notices, outliner_panel, path)
    assert (shown, escaped) == ([_INSTALL_FAILED], [])
    assert _plugin_state(outliner_panel) == before


@pytest.mark.parametrize("entry", ["map", "macro", "manifest", "project"])
def test_control_window_state_is_unchanged_by_a_not_json_file(
    entry: str, qtbot, monkeypatch, tmp_path, window, notices
):
    """Control: the window comparison used below holds where a notice exists today."""
    path = tmp_path / "broken.file"
    path.write_bytes(_NOT_JSON)
    triggers = {
        "map": window._import_tiled_action.trigger,
        "macro": window._macro_controls._load_button.click,
        "manifest": window._plugin_manager_panel._install_button.click,
        "project": window._open_action.trigger,
    }
    before = _window_state(window)
    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, triggers[entry])
    assert (len(shown), escaped) == (1, [])
    assert _window_state(window) == before


def test_control_not_json_recording_shows_its_text_and_changes_nothing(
    qtbot, monkeypatch, tmp_path, notices
):
    """Control: the timelapse comparison holds for a file that is not JSON."""
    path = tmp_path / "broken.pixtimelapse"
    path.write_bytes(_NOT_JSON)
    recorder = _recorder(qtbot, Document(8, 8))
    before = recorder.state()
    shown, escaped, _ = _open_recording(
        qtbot, monkeypatch, notices, recorder.controls, path
    )
    assert ([n.text for n in shown], escaped) == ([_NOT_A_RECORDING], [])
    assert recorder.state() == before


@pytest.mark.parametrize("kind", ["project", "recording", "macro", "map"])
def test_control_ordinary_content_saves_with_no_notice(
    kind: str,
    qtbot,
    monkeypatch,
    tmp_path,
    request,
    parent_widget,
    notices,
    make_map,
):
    """Control: each save path used below writes ordinary content with no notice."""
    suffixes = {
        "project": ".pixproj",
        "recording": ".pixtimelapse",
        "macro": ".pixmacro",
        "map": ".tmj",
    }
    path = tmp_path / f"ordinary{suffixes[kind]}"
    if kind == "project":
        save: Callable[[], Any] = request.getfixturevalue(
            "window"
        )._save_as_action.trigger
    elif kind == "recording":
        recorder = _recorder(qtbot, Document(8, 8))  # kept alive until the click
        save = recorder.controls._save_button.click
    elif kind == "macro":
        panel = _macro_panel(qtbot)
        save = panel._save_button.click
    else:

        def save() -> Any:
            return tilemap_io_actions.export_tilemap_dialog(parent_widget, make_map())

    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, save)
    assert (shown, escaped) == ([], [])
    assert path.stat().st_size > 0


# --------------------------------------------------------------------------- #
# SC-PSI-U007-1 the Tiled import                                               #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(("theme", "content"), _rows(*_DAMAGED), indirect=["theme"])
def test_sc_psi_u007_1_import_of_a_damaged_map(
    content: bytes, theme, qtbot, monkeypatch, tmp_path, parent_widget, notices
):
    """SC-PSI-U007-1: "Import Failed" once, and nothing to add."""
    path = tmp_path / "broken.tmj"
    path.write_bytes(content)
    shown, escaped, result = _import_map(
        qtbot, monkeypatch, notices, parent_widget, path
    )
    assert (shown, escaped) == ([_IMPORT_FAILED], [])
    assert result is None


@_BOTH_THEMES
def test_sc_psi_u007_1_window_import_changes_nothing(
    theme, qtbot, monkeypatch, tmp_path, window, notices
):
    """SC-PSI-U007-1: the open document and its 3 undo steps stay as they were."""
    path = tmp_path / "broken.tmj"
    path.write_bytes(_NOT_UTF8)
    before = _window_state(window)
    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, window._import_tiled_action.trigger)
    assert (shown, escaped) == ([_IMPORT_FAILED], [])
    assert _window_state(window) == before


# --------------------------------------------------------------------------- #
# SC-PSI-U007-2 the macro load                                                 #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(("theme", "content"), _rows(*_DAMAGED), indirect=["theme"])
def test_sc_psi_u007_2_load_of_a_damaged_macro(
    content: bytes, theme, qtbot, monkeypatch, tmp_path, notices
):
    """SC-PSI-U007-2: "Load Macro Failed" once, and "Outline" alone in the list."""
    path = tmp_path / "broken.pixmacro"
    path.write_bytes(content)
    panel = _macro_panel(qtbot)
    shown, escaped, _ = _load_macro_file(qtbot, monkeypatch, notices, panel, path)
    assert (shown, escaped) == ([_LOAD_MACRO_FAILED], [])
    assert _macro_list(panel) == ["Outline"]


@_BOTH_THEMES
def test_sc_psi_u007_2_window_load_changes_nothing(
    theme, qtbot, monkeypatch, tmp_path, window, notices
):
    """SC-PSI-U007-2: the open document and its undo history are unchanged."""
    path = tmp_path / "broken.pixmacro"
    path.write_bytes(_NOT_UTF8)
    window._macro_controls._add_macro(_macro(), "Outline")
    before = _window_state(window)
    shown, escaped, _ = _load_macro_file(
        qtbot, monkeypatch, notices, window._macro_controls, path
    )
    assert (shown, escaped) == ([_LOAD_MACRO_FAILED], [])
    assert _window_state(window) == before


# --------------------------------------------------------------------------- #
# SC-PSI-U007-3 the timelapse open                                             #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(("theme", "content"), _rows(*_DAMAGED), indirect=["theme"])
def test_sc_psi_u007_3_open_of_a_damaged_recording(
    content: bytes, theme, qtbot, monkeypatch, tmp_path, notices
):
    """SC-PSI-U007-3: "Open Failed" once; recording and history unchanged."""
    path = tmp_path / "broken.pixtimelapse"
    path.write_bytes(content)
    recorder = _recorder(qtbot, Document(8, 8))
    before = recorder.state()
    shown, escaped, _ = _open_recording(
        qtbot, monkeypatch, notices, recorder.controls, path
    )
    assert (shown, escaped) == ([_TIMELAPSE_OPEN_FAILED], [])
    assert recorder.state() == before


# --------------------------------------------------------------------------- #
# SC-PSI-U007-4 a linked tileset file                                          #
# --------------------------------------------------------------------------- #


def _linked_map(directory: Path, make_map, link_name: str) -> Path:
    """A well-formed map with an embedded tileset and a link to a second one."""
    payload = export_tilemap(make_map())
    payload["tilesets"].append({"firstgid": 5, "source": link_name})
    path = directory / "linked.tmj"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _good_tileset_text(make_map) -> str:
    entry = dict(export_tilemap(make_map())["tilesets"][0])
    del entry["firstgid"]
    return json.dumps(entry)


def test_control_map_with_a_good_linked_tileset_imports(
    qtbot, monkeypatch, tmp_path, parent_widget, notices, make_map
):
    """Control: the linked map used by the rows below imports when its link is good."""
    (tmp_path / "tiles.tsj").write_text(_good_tileset_text(make_map), encoding="utf-8")
    path = _linked_map(tmp_path, make_map, "tiles.tsj")
    shown, escaped, result = _import_map(
        qtbot, monkeypatch, notices, parent_widget, path
    )
    assert (shown, escaped) == ([], [])
    assert result is not None and len(result.tilesets) == 2


_LINKS: Tuple[Tuple[str, Tuple[str, Optional[bytes]]], ...] = tuple(
    (name, ("tiles.tsj", content)) for name, content in _DAMAGED
) + (("null-character-in-name", ("tiles\x00.tsj", None)),)


@pytest.mark.parametrize(("theme", "link"), _rows(*_LINKS), indirect=["theme"])
def test_sc_psi_u007_4_import_with_a_damaged_linked_tileset(
    link, theme, qtbot, monkeypatch, tmp_path, parent_widget, notices, make_map
):
    """SC-PSI-U007-4: "Import Failed" once, and nothing to add."""
    link_name, content = link
    if content is not None:
        (tmp_path / link_name).write_bytes(content)
    path = _linked_map(tmp_path, make_map, link_name)
    shown, escaped, result = _import_map(
        qtbot, monkeypatch, notices, parent_widget, path
    )
    assert (shown, escaped) == ([_IMPORT_FAILED], [])
    assert result is None


# --------------------------------------------------------------------------- #
# SC-PSI-U008-1 and -2: opening at 25 and at 24 levels                         #
# --------------------------------------------------------------------------- #


@_BOTH_THEMES
def test_sc_psi_u008_1_open_project_of_25_levels(
    theme, qtbot, monkeypatch, tmp_path, window, notices
):
    """SC-PSI-U008-1: File > Open shows "Open Failed" and changes nothing."""
    path = _nest_file(_good_project_file(tmp_path), 25)
    before = _window_state(window)
    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, window._open_action.trigger)
    assert (shown, escaped) == ([_project_open_failed("deep.pixproj")], [])
    assert _window_state(window) == before


def test_sc_psi_u008_1_import_map_of_25_levels(
    qtbot, monkeypatch, tmp_path, parent_widget, notices, make_map
):
    """SC-PSI-U008-1: the Tiled import shows "Import Failed"."""
    path = _nest_file(_good_map_file(tmp_path, make_map), 25)
    shown, escaped, result = _import_map(
        qtbot, monkeypatch, notices, parent_widget, path
    )
    assert (shown, escaped) == ([_IMPORT_FAILED], [])
    assert result is None


def test_sc_psi_u008_1_load_macro_of_25_levels(qtbot, monkeypatch, tmp_path, notices):
    """SC-PSI-U008-1: the macro load shows "Load Macro Failed"."""
    path = _nest_file(_good_macro_file(tmp_path), 25)
    panel = _macro_panel(qtbot)
    shown, escaped, _ = _load_macro_file(qtbot, monkeypatch, notices, panel, path)
    assert (shown, escaped) == ([_LOAD_MACRO_FAILED], [])
    assert _macro_list(panel) == ["Outline"]


def test_sc_psi_u008_1_open_recording_of_25_levels(
    qtbot, monkeypatch, tmp_path, notices
):
    """SC-PSI-U008-1: the timelapse open shows "Open Failed"."""
    path = _nest_file(_good_recording_file(qtbot, monkeypatch, tmp_path), 25)
    recorder = _recorder(qtbot, Document(8, 8))
    before = recorder.state()
    shown, escaped, _ = _open_recording(
        qtbot, monkeypatch, notices, recorder.controls, path
    )
    assert (shown, escaped) == ([_TIMELAPSE_OPEN_FAILED], [])
    assert recorder.state() == before


def test_sc_psi_u008_2_open_project_of_24_levels(
    qtbot, monkeypatch, tmp_path, window, notices
):
    """SC-PSI-U008-2: a project nested 24 levels opens with no notice."""
    path = _nest_file(_good_project_file(tmp_path), 24)
    tabs = window._tab_widget.count()
    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, window._open_action.trigger)
    assert (shown, escaped) == ([], [])
    tab = window.active_tab()
    assert tab is not None and Path(tab.file_path).name == "deep.pixproj"
    assert window._tab_widget.count() >= tabs


def test_sc_psi_u008_2_import_map_of_24_levels(
    qtbot, monkeypatch, tmp_path, parent_widget, notices, make_map
):
    """SC-PSI-U008-2: a map nested 24 levels imports with no notice."""
    path = _nest_file(_good_map_file(tmp_path, make_map), 24)
    shown, escaped, result = _import_map(
        qtbot, monkeypatch, notices, parent_widget, path
    )
    assert (shown, escaped) == ([], [])
    assert result is not None and len(result.tilesets) == 1


def test_sc_psi_u008_2_load_macro_of_24_levels(qtbot, monkeypatch, tmp_path, notices):
    """SC-PSI-U008-2: a macro nested 24 levels loads with no notice."""
    path = _nest_file(_good_macro_file(tmp_path), 24)
    panel = _macro_panel(qtbot)
    shown, escaped, _ = _load_macro_file(qtbot, monkeypatch, notices, panel, path)
    assert (shown, escaped) == ([], [])
    assert _macro_list(panel) == ["Outline", "deep.pixmacro"]


def test_sc_psi_u008_2_open_recording_of_24_levels(
    qtbot, monkeypatch, tmp_path, notices
):
    """SC-PSI-U008-2: a recording nested 24 levels opens with no notice."""
    path = _nest_file(_good_recording_file(qtbot, monkeypatch, tmp_path), 24)
    controls = Timelapse_Controls()
    qtbot.addWidget(controls)
    shown, escaped, _ = _open_recording(qtbot, monkeypatch, notices, controls, path)
    assert (shown, escaped) == ([], [])
    assert controls.is_reopened_recording() and controls.frame_count() == 1


# --------------------------------------------------------------------------- #
# SC-PSI-U008-3 and -4: macros                                                 #
# --------------------------------------------------------------------------- #


@_BOTH_THEMES
def test_sc_psi_u008_3_save_of_a_macro_of_25_levels(
    theme, qtbot, monkeypatch, tmp_path, notices
):
    """SC-PSI-U008-3: "Save Macro Failed", no file, the macro stays listed."""
    panel = Macro_Controls()
    qtbot.addWidget(panel)
    panel._add_macro(_macro(_deep_params()), "Deep")
    path = tmp_path / "deep.pixmacro"
    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, panel._save_button.click)
    assert (shown, escaped) == ([_SAVE_MACRO_FAILED], [])
    assert not path.exists()
    assert _macro_list(panel) == ["Deep"]


def test_the_deep_macro_would_be_nested_25_levels(tmp_path):
    """Control: the parameters used above give a macro file of 25 levels."""
    file_form = {"ops": [{"params": _deep_params()}]}
    assert _depth(file_form) == 25


@_BOTH_THEMES
def test_sc_psi_u008_4_recording_too_deep_is_not_banked(theme, qtbot, window, notices):
    """SC-PSI-U008-4: "Macro Error", no macro added, the edits made are kept."""
    panel = window._macro_controls
    tab = window.active_tab()
    assert tab is not None
    panel._record_button.setChecked(True)
    tab.stack.push(_Noop())  # an edit made while recording
    panel.add_recorded_ops([Op(name=procgen_op().name, params=_deep_params(), seed=1)])
    before = _window_state(window)

    shown, escaped, _ = _do(
        qtbot, notices, lambda: panel._record_button.setChecked(False)
    )

    assert (shown, escaped) == ([_MACRO_ERROR], [])
    assert _macro_list(panel) == []
    assert _window_state(window) == before
    assert tab.stack.count() == 4


def _record_one_step(qtbot, notices: List[_Notice], panel: Macro_Controls, step: Op):
    """Record ``step`` with the record button; return what stopping showed."""
    panel._record_button.click()
    assert panel.is_recording()
    panel.add_recorded_ops([step])
    return _do(qtbot, notices, panel._record_button.click)


def _save_current_macro(
    qtbot, monkeypatch, notices: List[_Notice], panel: Macro_Controls, path: Path
) -> Macro:
    """Save the macro just banked with the panel's button and read the file back."""
    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, panel._save_button.click)
    assert (shown, escaped) == ([], [])
    return load_macro(path)


@_BOTH_THEMES
def test_a_recording_after_a_refused_one_is_banked(
    theme, qtbot, monkeypatch, tmp_path, notices
):
    """A refusal leaves recording as it was: the next savable one is banked."""
    panel = Macro_Controls()
    qtbot.addWidget(panel)
    too_deep = Op(name=procgen_op().name, params=_deep_params(), seed=1)
    shown, escaped, _ = _record_one_step(qtbot, notices, panel, too_deep)
    assert (shown, escaped) == ([_MACRO_ERROR], [])
    assert _macro_list(panel) == []

    shown, escaped, _ = _record_one_step(qtbot, notices, panel, procgen_op())

    assert (shown, escaped) == ([], [])
    assert not panel.is_recording()
    assert len(_macro_list(panel)) == 1
    saved = _save_current_macro(
        qtbot, monkeypatch, notices, panel, tmp_path / "next.pixmacro"
    )
    assert saved == record([procgen_op()])  # nothing of the refused recording


@_BOTH_THEMES
def test_a_recording_exactly_at_the_limit_is_banked(
    theme, qtbot, monkeypatch, tmp_path, notices
):
    """A recording whose macro file is nested 24 levels is banked and saves."""
    panel = Macro_Controls()
    qtbot.addWidget(panel)
    params = {"x": _nested_list(20)}
    step = Op(name=procgen_op().name, params=params, seed=1)

    shown, escaped, _ = _record_one_step(qtbot, notices, panel, step)

    assert (shown, escaped) == ([], [])
    assert len(_macro_list(panel)) == 1
    path = tmp_path / "limit.pixmacro"
    saved = _save_current_macro(qtbot, monkeypatch, notices, panel, path)
    assert _depth(json.loads(path.read_text(encoding="utf-8"))) == 24
    assert saved == record([step])


# --------------------------------------------------------------------------- #
# SC-PSI-U008-5: the other saves past the limit                                #
# --------------------------------------------------------------------------- #


def _make_deep(document: Document) -> None:
    """Give a document content that makes its file nested 25 levels or more.

    No editing command does this; the metadata is read back as text, so a file
    holding it opens today and only the nesting limit refuses it.
    """
    document.metadata["x"] = _nested_list(23)  # type: ignore[assignment]
    assert _depth(pio.serialize(document)) == 25


@_BOTH_THEMES
def test_sc_psi_u008_5_save_of_a_project_past_the_limit(
    theme, qtbot, monkeypatch, tmp_path, window, notices
):
    """SC-PSI-U008-5: "Save Failed" once; the existing file is left as it was."""
    path = pio.save_project(Document(8, 8), tmp_path / "art.pixproj")
    good = path.read_bytes()
    document = window.active_document()
    assert document is not None
    _make_deep(document)
    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, window._save_as_action.trigger)
    assert (shown, escaped) == ([_project_save_failed("art.pixproj")], [])
    assert path.read_bytes() == good
    assert sorted(tmp_path.glob("*.pixproj*")) == [path]


@_BOTH_THEMES
def test_sc_psi_u008_5_save_of_a_recording_past_the_limit(
    theme, qtbot, monkeypatch, tmp_path, notices
):
    """SC-PSI-U008-5: "Save Failed" once; the existing file is left as it was."""
    path = _good_recording_file(qtbot, monkeypatch, tmp_path)
    good = path.read_bytes()
    document = Document(8, 8)
    _make_deep(document)
    recorder = _recorder(qtbot, document)
    _pick(monkeypatch, path)
    shown, escaped, _ = _do(qtbot, notices, recorder.controls._save_button.click)
    assert (shown, escaped) == ([_RECORDING_SAVE_FAILED], [])
    assert path.read_bytes() == good


@_BOTH_THEMES
def test_sc_psi_u008_5_export_of_a_tilemap_past_the_limit(
    theme, qtbot, monkeypatch, tmp_path, parent_widget, notices, make_map
):
    """SC-PSI-U008-5: "Export Failed" once; the existing file is left as it was."""
    path = _good_map_file(tmp_path, make_map)
    good = path.read_bytes()
    tilemap = make_map()
    tilemap.tiled_passthrough = {"map_extra": {"x": _nested_list(24)}}
    assert _depth(export_tilemap(tilemap)) == 25
    _pick(monkeypatch, path)
    shown, escaped, result = _do(
        qtbot,
        notices,
        lambda: tilemap_io_actions.export_tilemap_dialog(parent_widget, tilemap),
    )
    assert (shown, escaped) == ([_EXPORT_FAILED], [])
    assert result is None
    assert path.read_bytes() == good


# --------------------------------------------------------------------------- #
# SC-PSI-U009-1 and SC-PSI-D010-3: the plugin manifest                         #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(("theme", "content"), _rows(*_DAMAGED), indirect=["theme"])
def test_sc_psi_u009_1_add_of_a_damaged_manifest(
    content: bytes, theme, qtbot, monkeypatch, tmp_path, notices, outliner_panel
):
    """SC-PSI-U009-1: "Install Failed" once; "Outliner" listed and enabled."""
    path = tmp_path / "broken.json"
    path.write_bytes(content)
    before = _plugin_state(outliner_panel)
    shown, escaped, _ = _add_manifest(qtbot, monkeypatch, notices, outliner_panel, path)
    assert (shown, escaped) == ([_INSTALL_FAILED], [])
    assert _plugin_state(outliner_panel) == before


@_BOTH_THEMES
def test_sc_psi_u009_1_window_add_changes_nothing(
    theme, qtbot, monkeypatch, tmp_path, window, notices
):
    """SC-PSI-U009-1: the open project and its 3 undo steps are unchanged."""
    path = tmp_path / "broken.json"
    path.write_bytes(_NOT_UTF8)
    before = _window_state(window)
    shown, escaped, _ = _add_manifest(
        qtbot, monkeypatch, notices, window._plugin_manager_panel, path
    )
    assert (shown, escaped) == ([_INSTALL_FAILED], [])
    assert _window_state(window) == before


@pytest.mark.parametrize("levels", [24, 25])
def test_sc_psi_d010_3_manifest_at_and_past_the_limit(
    levels: int, qtbot, monkeypatch, tmp_path, notices
):
    """SC-PSI-D010-3: 24 levels is added as the good manifest is; 25 is refused."""
    good = write_manifest(tmp_path / "good.json", name="Outliner")
    deep = tmp_path / "deep.json"
    deep.write_bytes(good.read_bytes())
    _nest_file(deep, levels)

    reference = Plugin_Manager_Panel()
    qtbot.addWidget(reference)
    empty = _plugin_state(reference)
    _add_manifest(qtbot, monkeypatch, notices, reference, good)
    added = [reference._list.item(i).text() for i in range(reference._list.count())]
    permissions = reference._permissions.text()

    panel = Plugin_Manager_Panel()
    qtbot.addWidget(panel)
    shown, escaped, _ = _add_manifest(qtbot, monkeypatch, notices, panel, deep)

    if levels == 24:
        assert (shown, escaped) == ([], [])
        assert [panel._list.item(i).text() for i in range(panel._list.count())] == added
        assert panel._permissions.text() == permissions
    else:
        assert (shown, escaped) == ([_INSTALL_FAILED], [])
        assert _plugin_state(panel) == empty
