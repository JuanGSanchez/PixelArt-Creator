"""D-05 locked-layer enforcement acceptance tests (REQ-P4-LOGIC-010, REQ-P4-UI-004).

One pytest-qt test per acceptance element of the D-05 ruling ("Forbid by default
mask edits on locked layers, check if there is an explicit path to unlock layers
if one wants to edit anyway ... implement it and test mask edits in locked and
unlocked layers through all the workflow" — the user's answer). The guard lives in
``ui/canvas_scene.py CanvasScene.is_active_editable()`` (paint path, consumed by
``ui/canvas_view.py Canvas_View.mousePressEvent``) and in
``ui/layer_panel.py Layer_Panel._on_toggle_mask()`` (attach/remove panel path);
both reject on ``node.locked`` before any command is built, so a rejection can
never push an undo entry. ``ui/main_window.py Main_Window._notify_layer_locked``
surfaces the "Layer is locked." status-bar notice via
``UI_NOTICE_DURATION_MS`` (never a literal, per the shipped
``_notify_unsupported``/``_notify_no_document`` sibling pattern).

Every test in this module also runs under **both** the light and dark theme via
the autouse ``theme`` fixture in ``conftest.py`` (parametrised automatically —
no per-test action needed), satisfying the "both themes" rule for every
UI-visible criterion.

Scope note: this module is UI/integration-only, mirroring
``test_layer_panel.py``'s ``layer_env`` fixture (duplicated here, not imported,
so this module stays self-contained and independently runnable for the
reversion proof in the QA report). The reversible-op maths themselves
(``document.set_layer_locked`` / ``make_attach_mask_command`` /
``make_detach_mask_command``) are the logic suite's logic-layer tests; here we assert
the *wiring*: a rejection on a locked layer touches no command, no undo entry,
and the correct signal + notice; an unlocked round-trip pushes exactly the
commands it should.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Dict, List, NamedTuple, Tuple

import numpy as np
import pytest
from PySide6.QtCore import QEvent, Qt, QTranslator
from PySide6.QtGui import QUndoStack
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from pixelart_creator.data import project_io as pio
from pixelart_creator.logic.constants import UI_NOTICE_DURATION_MS
from pixelart_creator.logic.document import Document, Layer, LayerGroup
from pixelart_creator.logic.palette import Palette
from pixelart_creator.logic.pixel_buffer import ColorMode, PixelBuffer
from pixelart_creator.ui.canvas_scene import CanvasScene
from pixelart_creator.ui.canvas_view import Canvas_View
from pixelart_creator.ui.layer_panel import Layer_Panel
from pixelart_creator.ui.main_window import Main_Window
from pixelart_creator.ui.palette_swap_dialog import Palette_Swap_Dialog
from pixelart_creator.ui.theme import DEFAULT_STYLE, apply_theme
from pixelart_creator.ui.tools import PencilTool
from testing.suites.ui._ui_helpers import (
    click_pixel,
    prepare_for_click,
    real_click_pixel,
)

STARTER = [
    (0, 0, 0, 255),
    (255, 255, 255, 255),
    (230, 30, 30, 255),
]
GREEN = (30, 190, 60, 255)
TRANSPARENT = (0, 0, 0, 0)


# --------------------------------------------------------------------------- #
# Fixtures / helpers                                                          #
# --------------------------------------------------------------------------- #


@pytest.fixture
def layer_env(qtbot, theme):
    """Factory wiring a ``Layer_Panel`` + ``CanvasScene`` + ``Canvas_View``.

    Mirrors ``Main_Window``'s per-tab wiring (the panel drives the scene's
    active layer + mask edit target and shares one ``QUndoStack``), duplicated
    from ``test_layer_panel.py`` so this module has no cross-file test
    dependency. Returns a namespace ``(doc, scene, stack, view, panel)``.
    """

    def _make(names=("Background", "Top"), width=64, height=64):
        doc = Document(width, height, mode=ColorMode.RGBA, palette=Palette(STARTER))
        doc.frames[0].layers[0].name = names[0]
        for extra in names[1:]:
            doc.add_layer(extra)
        scene = CanvasScene(doc)
        stack = QUndoStack()
        view = Canvas_View(scene, stack)
        qtbot.addWidget(view)
        prepare_for_click(view)
        view.set_tool(PencilTool())
        view.set_active_color(GREEN)
        panel = Layer_Panel()
        qtbot.addWidget(panel)

        def _on_active(node):
            if isinstance(node, Layer):
                scene.set_active_layer(node)

        panel.activeNodeChanged.connect(_on_active)
        panel.maskEditToggled.connect(scene.set_mask_edit)
        panel.set_context(
            doc,
            stack,
            scene.refresh_all,
            scene.refresh_visible,
            scene.refresh_visible_throttled,
        )
        return SimpleNamespace(
            doc=doc, scene=scene, stack=stack, view=view, panel=panel
        )

    return _make


@pytest.fixture
def win(qtbot):
    """A fresh :class:`Main_Window` (starts with one Untitled, unlocked tab)."""
    window = Main_Window()
    qtbot.addWidget(window)
    return window


def _row_for(panel: Layer_Panel, name: str):
    """Return the ``_Node_Row`` for the node named ``name``."""
    for row in panel._rows:
        if row.node().name == name:
            return row
    raise AssertionError(f"no row for layer {name!r}")


def _top_level(doc: Document):
    return doc.frames[0].layers


class _FakeTranslator(QTranslator):
    """Stand-in for a future localisation catalogue entry (out of this
    dispatch's scope).

    D-05's ``"Layer is locked."`` string has not yet been extracted into the
    shipped ``i18n/*.ts`` catalogues; this proves the RETRANSLATION MECHANISM —
    ``self.tr()`` re-resolved against the currently installed translator at
    call time — without depending on that separate catalogue work.
    """

    def translate(self, context, source_text, disambiguation=None, n=-1):  # noqa: N802
        if source_text == "Layer is locked.":
            return "Capa bloqueada."
        return ""


# --------------------------------------------------------------------------- #
# 1. Locked layer: mask ATTACH rejected — no mask, no undo entry              #
# --------------------------------------------------------------------------- #


def test_d05_mask_attach_rejected_on_locked_layer_no_undo_entry(layer_env, qtbot):
    """REQ-P4-LOGIC-010 (D-05): mask ATTACH on a locked layer is refused — no
    mask is created, no undo entry is pushed, ``Layer_Panel.lockedLayerEditRejected``
    fires."""
    env = layer_env(names=("Background", "Top"))
    top = _top_level(env.doc)[1]
    env.panel._select_path((1,))
    row = _row_for(env.panel, "Top")
    row._lock.setChecked(True)  # lock (1 undo entry: the lock command itself)
    assert top.locked is True
    before_count = env.stack.count()

    with qtbot.waitSignal(env.panel.lockedLayerEditRejected, timeout=1000):
        env.panel._on_toggle_mask()  # attach attempt

    assert top.mask is None
    assert env.stack.count() == before_count  # rejection pushed nothing


# --------------------------------------------------------------------------- #
# 2. Locked layer: mask REMOVE rejected — mask stays attached, no undo entry  #
# --------------------------------------------------------------------------- #


def test_d05_mask_remove_rejected_on_locked_layer_no_undo_entry(layer_env, qtbot):
    """REQ-P4-LOGIC-010 (D-05): mask REMOVE on a locked layer is refused — the
    mask stays attached, no undo entry is pushed, the signal fires."""
    env = layer_env(names=("Background", "Top"))
    top = _top_level(env.doc)[1]
    env.panel._select_path((1,))
    env.panel._on_toggle_mask()  # attach while unlocked (1 undo entry)
    assert top.mask is not None
    row = _row_for(env.panel, "Top")
    row._lock.setChecked(True)  # lock (2nd undo entry)
    assert top.locked is True
    before_count = env.stack.count()

    with qtbot.waitSignal(env.panel.lockedLayerEditRejected, timeout=1000):
        env.panel._on_toggle_mask()  # remove attempt

    assert top.mask is not None  # still attached, not removed
    assert env.stack.count() == before_count


# --------------------------------------------------------------------------- #
# 3. Locked layer: mask EDIT (paint on an existing mask) rejected             #
# --------------------------------------------------------------------------- #


def test_d05_mask_edit_paint_rejected_on_locked_layer_no_undo_entry(layer_env, qtbot):
    """REQ-P4-LOGIC-010 (D-05): a paint attempt routed to an existing mask on a
    locked layer is refused — the mask buffer AND the layer's own pixels stay
    unchanged, no undo entry is pushed, ``Canvas_View.lockedLayerEditRejected``
    fires."""
    env = layer_env(names=("Background", "Top"))
    top = _top_level(env.doc)[1]
    top.buffer.fill(GREEN)
    env.scene.set_active_layer(top)
    env.panel._select_path((1,))
    env.panel._on_toggle_mask()  # attach mask while unlocked
    assert top.mask is not None
    row = _row_for(env.panel, "Top")
    row._lock.setChecked(True)  # lock
    assert top.locked is True
    env.scene.set_mask_edit(True)
    assert env.scene.is_mask_edit() is True
    assert env.scene.is_active_editable() is False  # the guard under test
    mask_before = top.mask.copy()
    layer_before = top.buffer.copy()
    before_count = env.stack.count()
    env.view.set_active_color(TRANSPARENT)

    with qtbot.waitSignal(env.view.lockedLayerEditRejected, timeout=1000):
        click_pixel(env.view, 3, 3)

    assert top.mask == mask_before
    assert top.buffer == layer_before
    assert env.stack.count() == before_count


# --------------------------------------------------------------------------- #
# 4. Unlocked layer: attach/edit/remove round-trip, undo/redo intact          #
# --------------------------------------------------------------------------- #


def test_d05_unlocked_layer_mask_attach_edit_remove_round_trip(layer_env):
    """REQ-P4-LOGIC-010: on an UNLOCKED layer, mask attach/edit/remove all
    succeed — one undo entry each — and undo/redo restores every intermediate
    state exactly."""
    env = layer_env(names=("Background", "Top"))
    top = _top_level(env.doc)[1]
    top.buffer.fill(GREEN)
    env.scene.set_active_layer(top)
    env.panel._select_path((1,))
    assert top.locked is False

    # ATTACH
    env.panel._on_toggle_mask()
    assert top.mask is not None
    assert env.stack.count() == 1
    fill_before_edit = top.mask.get_pixel(3, 3)

    # EDIT (paint on the mask)
    env.scene.set_mask_edit(True)
    assert env.scene.is_active_editable() is True
    env.view.set_active_color(TRANSPARENT)
    click_pixel(env.view, 3, 3)
    assert top.mask.get_pixel(3, 3) == TRANSPARENT
    assert env.stack.count() == 2

    # REMOVE
    env.scene.set_mask_edit(False)
    env.panel._on_toggle_mask()
    assert top.mask is None
    assert env.stack.count() == 3

    # Undo round-trip: remove -> edit -> attach, each exactly reversed.
    env.stack.undo()  # undo REMOVE
    assert top.mask is not None
    assert top.mask.get_pixel(3, 3) == TRANSPARENT
    env.stack.undo()  # undo EDIT
    assert top.mask.get_pixel(3, 3) == fill_before_edit
    env.stack.undo()  # undo ATTACH
    assert top.mask is None

    # Redo round-trip restores the final (removed) state.
    env.stack.redo()
    env.stack.redo()
    env.stack.redo()
    assert top.mask is None


# --------------------------------------------------------------------------- #
# 5. Workflow: lock -> rejected edit -> unlock via the toggle -> edit succeeds#
# --------------------------------------------------------------------------- #


def test_d05_workflow_lock_reject_unlock_then_mask_attach_succeeds(layer_env, qtbot):
    """D-05 full workflow (REQ-P4-LOGIC-010 + REQ-P4-UI-004): a rejected mask
    attach becomes possible again the moment the SAME per-layer lock toggle
    that rejected it is switched off — no other path is needed (the UI layer's
    verdict: the toggle is never disabled by lock state, so it is reachable
    immediately from the rejection moment)."""
    env = layer_env(names=("Background", "Top"))
    top = _top_level(env.doc)[1]
    env.panel._select_path((1,))
    row = _row_for(env.panel, "Top")

    row._lock.setChecked(True)  # lock (1 undo entry)
    assert top.locked is True
    with qtbot.waitSignal(env.panel.lockedLayerEditRejected, timeout=1000):
        env.panel._on_toggle_mask()  # rejected
    assert top.mask is None
    assert env.stack.count() == 1  # only the lock command

    row._lock.setChecked(False)  # unlock via the SAME toggle (2nd undo entry)
    assert top.locked is False
    env.panel._on_toggle_mask()  # the SAME edit, now succeeds
    assert top.mask is not None
    assert env.stack.count() == 3  # lock + unlock + attach


def test_d05_workflow_lock_reject_unlock_then_mask_paint_succeeds(layer_env, qtbot):
    """D-05 full workflow: a mask-edit paint rejected while locked succeeds once
    the per-layer lock toggle (REQ-P4-UI-004) unlocks the layer — the same
    stroke, the same target pixel."""
    env = layer_env(names=("Background", "Top"))
    top = _top_level(env.doc)[1]
    env.scene.set_active_layer(top)
    env.panel._select_path((1,))
    env.panel._on_toggle_mask()  # attach mask while unlocked
    assert top.mask is not None
    row = _row_for(env.panel, "Top")

    row._lock.setChecked(True)  # lock
    env.scene.set_mask_edit(True)
    mask_before = top.mask.copy()
    env.view.set_active_color(TRANSPARENT)
    with qtbot.waitSignal(env.view.lockedLayerEditRejected, timeout=1000):
        click_pixel(env.view, 3, 3)
    assert top.mask == mask_before  # rejected, unchanged

    row._lock.setChecked(False)  # unlock via the SAME toggle
    click_pixel(env.view, 3, 3)  # the SAME edit, now succeeds
    assert top.mask.get_pixel(3, 3) == TRANSPARENT


# --------------------------------------------------------------------------- #
# 6. Notice: "Layer is locked." shown for UI_NOTICE_DURATION_MS (Main_Window) #
# --------------------------------------------------------------------------- #


def test_d05_notice_shows_for_ui_notice_duration_ms(win, qtbot, monkeypatch):
    """D-05: a rejected mask attach shows ``"Layer is locked."`` on the status
    bar for exactly ``UI_NOTICE_DURATION_MS`` — asserted against the shipped
    constant, never a literal (``main_window.py`` imports it from
    ``logic/constants.py``)."""
    record = win.active_tab()
    panel = win._layer_panel
    panel._select_topmost()
    leaf_name = record.document.frames[0].layers[0].name
    row = _row_for(panel, leaf_name)
    row._lock.setChecked(True)
    assert record.document.frames[0].layers[0].locked is True

    calls = []

    def _spy(text, timeout=0):
        calls.append((text, timeout))

    monkeypatch.setattr(win.statusBar(), "showMessage", _spy)

    with qtbot.waitSignal(panel.lockedLayerEditRejected, timeout=1000):
        panel._on_toggle_mask()

    assert calls, "statusBar().showMessage was never called"
    text, timeout = calls[-1]
    assert text == win.tr("Layer is locked.")
    assert timeout == UI_NOTICE_DURATION_MS


def test_d05_notice_also_fires_from_canvas_paint_rejection(win, qtbot, monkeypatch):
    """D-05: the SAME notice fires from the canvas-paint rejection path
    (``Canvas_View.lockedLayerEditRejected``), not only the panel path."""
    record = win.active_tab()
    panel = win._layer_panel
    panel._select_topmost()
    leaf_name = record.document.frames[0].layers[0].name
    row = _row_for(panel, leaf_name)
    row._lock.setChecked(True)

    calls = []
    monkeypatch.setattr(
        win.statusBar(),
        "showMessage",
        lambda text, timeout=0: calls.append((text, timeout)),
    )
    prepare_for_click(record.view)
    record.view.set_tool(PencilTool())
    record.view.set_active_color(GREEN)

    with qtbot.waitSignal(record.view.lockedLayerEditRejected, timeout=1000):
        click_pixel(record.view, 2, 2)

    assert calls, "statusBar().showMessage was never called"
    text, timeout = calls[-1]
    assert text == win.tr("Layer is locked.")
    assert timeout == UI_NOTICE_DURATION_MS


# --------------------------------------------------------------------------- #
# 7. Retranslation: the notice re-resolves tr() at call time (i18n NFR)       #
# --------------------------------------------------------------------------- #


def test_d05_notice_retranslates_on_language_change(win, qtbot):
    """i18n NFR: ``_notify_layer_locked()`` re-resolves ``tr()`` against the
    CURRENTLY installed translator at call time (no cached/stale string) — the
    same mechanism a real language switch relies on (install translator +
    ``LanguageChange`` event, F5/F6). The UI implementation's report: correctly not a
    persisted-label ``changeEvent`` re-set, because this is a transient
    status-bar message generated fresh on every emission, exactly like its
    ``_notify_unsupported``/``_notify_no_document`` siblings."""
    record = win.active_tab()
    panel = win._layer_panel
    panel._select_topmost()
    leaf_name = record.document.frames[0].layers[0].name
    row = _row_for(panel, leaf_name)
    row._lock.setChecked(True)

    with qtbot.waitSignal(panel.lockedLayerEditRejected, timeout=1000):
        panel._on_toggle_mask()
    assert win.statusBar().currentMessage() == win.tr("Layer is locked.")  # English

    translator = _FakeTranslator()
    app = QApplication.instance()
    app.installTranslator(translator)
    try:
        QApplication.sendEvent(win, QEvent(QEvent.Type.LanguageChange))
        # Still locked (never unlocked) -> a second attach attempt is rejected
        # again, regenerating the notice under the now-installed translator.
        with qtbot.waitSignal(panel.lockedLayerEditRejected, timeout=1000):
            panel._on_toggle_mask()
        assert win.statusBar().currentMessage() == "Capa bloqueada."
    finally:
        app.removeTranslator(translator)


# --------------------------------------------------------------------------- #
# 8. a11y: the recovery affordance (lock toggle) stays reachable when locked  #
# --------------------------------------------------------------------------- #


def test_d05_a11y_lock_toggle_reachable_and_named_when_locked(layer_env):
    """a11y (D-05, REQ-P4-UI-004): the per-layer lock toggle — the only
    affordance a user needs to discover from the rejection moment — stays
    enabled, keyboard-reachable (non-``NoFocus`` policy) and accessibly named
    on a LOCKED layer; no new affordance was added, so this pins the UI implementation's
    verdict rather than a fresh widget."""
    env = layer_env(names=("Background", "Top"))
    env.panel._select_path((1,))
    row = _row_for(env.panel, "Top")
    row._lock.setChecked(True)

    assert row._lock.isEnabled() is True
    assert row._lock.isChecked() is True
    assert row._lock.focusPolicy() != Qt.FocusPolicy.NoFocus
    assert row._lock.accessibleName() == "Lock"
    assert row._lock.toolTip() == "Lock layer against painting"


# --------------------------------------------------------------------------- #
# 9. The window's commands on a locked layer or group                         #
#    (REQ-P4-LOGIC-010, REQ-P4-LOGIC-016)                                     #
# --------------------------------------------------------------------------- #

# Colours that neither hardware palette holds, so a command that reaches a
# buffer changes it. The unlocked cases below are the proof that it does.
_OFF_PALETTE_PIXELS = (40, 90, 220, 255)
_OFF_PALETTE_MASK = (13, 77, 141, 255)
_SIDE = 16

#: Where each target sits in the project: the row's path and name.
_ROWS: Dict[str, Tuple[Tuple[int, ...], str]] = {
    "group-mask": ((1,), "G"),
    "layer-mask": ((1, 0), "L1"),
    "layer-pixels": ((1, 0), "L1"),
    "indexed-pixels": ((0,), "L1"),
}
_REFUSALS = [
    ("group-mask", "clear"),
    ("group-mask", "constrain"),
    ("layer-mask", "clear"),
    ("layer-mask", "constrain"),
    ("layer-pixels", "clear"),
    ("layer-pixels", "constrain"),
    ("indexed-pixels", "cycle"),
    ("indexed-pixels", "swap"),
]


class _Outcome(NamedTuple):
    """What one use of a command did."""

    changed: List[Tuple[str, int]]  # (buffer, number of pixels that differ)
    pushed: int
    locked_notices: List[Tuple[str, int]]
    swap_dialogs: int
    messages: List[str]  # every status-bar message, for a failure's report
    boxes: List[str]  # every warning box, for a failure's report


@pytest.fixture
def shell(qtbot, theme):
    """A shown :class:`Main_Window` in the theme under test.

    The window applies its stored theme while it is built, so the theme of the
    run is applied again afterwards.
    """
    window = Main_Window()
    qtbot.addWidget(window)
    apply_theme(QApplication.instance(), theme, DEFAULT_STYLE)
    window.resize(1280, 860)
    window.show()
    qtbot.waitExposed(window)
    return window


def _rgba_project() -> Document:
    """ "Other", and above it a group "G" holding "L1"; "L1" and "G" masked."""
    doc = Document(_SIDE, _SIDE, mode=ColorMode.RGBA, palette=Palette(STARTER))
    other = doc.frames[0].layers[0]
    other.name = "Other"
    other.buffer.fill(GREEN)
    inner = doc.add_layer("L1")
    inner.buffer.fill(_OFF_PALETTE_PIXELS)
    doc.make_group_command([1], name="G").execute()
    for node in (inner, doc.frames[0].layers[1]):
        node.mask = PixelBuffer(_SIDE, _SIDE, ColorMode.RGBA, fill=_OFF_PALETTE_MASK)
    return doc


def _indexed_project() -> Document:
    """One indexed layer "L1", every pixel on palette index 2."""
    doc = Document(_SIDE, _SIDE, mode=ColorMode.INDEXED, palette=Palette(STARTER))
    layer = doc.frames[0].layers[0]
    layer.name = "L1"
    layer.buffer.fill(2)
    return doc


def _buffers(doc: Document) -> Dict[str, np.ndarray]:
    """A copy of every layer's pixels and of every mask in the first frame."""
    found: Dict[str, np.ndarray] = {}

    def _walk(nodes: List[Any]) -> None:
        for node in nodes:
            if isinstance(node, LayerGroup):
                _walk(node.children)
            else:
                found[f"{node.name} pixels"] = node.buffer.data.copy()
            if node.mask is not None:
                found[f"{node.name} mask"] = node.mask.data.copy()

    _walk(doc.frames[0].layers)
    return found


def _changes(
    before: Dict[str, np.ndarray], after: Dict[str, np.ndarray]
) -> List[Tuple[str, int]]:
    """The buffers that are not byte for byte as before."""
    assert before.keys() == after.keys()
    changed = []
    for key, old in before.items():
        new = after[key]
        if old.tobytes() != new.tobytes():
            differs = (old != new).reshape(_SIDE, _SIDE, -1).any(axis=2)
            changed.append((key, int(np.count_nonzero(differs))))
    return changed


def _open_and_lock(window: Main_Window, tmp_path, target: str) -> str:
    """Open the target's project, aim at the target and lock its row.

    A mask target has "Edit Mask" on. Returns the key of the buffer a command
    would change.
    """
    indexed = target == "indexed-pixels"
    path = tmp_path / "locked.pixproj"
    pio.save_project(_indexed_project() if indexed else _rgba_project(), path)
    doc = window.open_document(str(path))
    assert window.active_document() is doc
    node_path, name = _ROWS[target]
    panel = window._layer_panel
    assert panel._select_path(node_path)
    node = panel._selected_node()
    assert node is not None and node.name == name

    is_mask = target.endswith("-mask")
    if is_mask:
        panel._mask_edit_action.trigger()
    _row_for(panel, name)._lock.click()

    scene = window.active_tab().scene
    assert node.locked is True
    assert scene.is_mask_edit() is is_mask
    assert scene.active_buffer() is (node.mask if is_mask else node.buffer)
    return f"{name} {'mask' if is_mask else 'pixels'}"


def _unlock(window: Main_Window, target: str) -> None:
    """Switch the same row's lock off again."""
    node_path, name = _ROWS[target]
    _row_for(window._layer_panel, name)._lock.click()
    node = window._layer_panel._selected_node()
    assert node is not None and node.name == name and node.locked is False


def _use_command(window: Main_Window, monkeypatch, command: str) -> _Outcome:
    """Use one command as a user does, and report what it did.

    No box and no dialog can block: both are answered by stand-ins. The swap
    dialog's stand-in fills in "2 to 1" through the dialog's own controls.
    """
    messages: List[Tuple[str, int]] = []
    boxes: List[str] = []
    dialogs: List[int] = []

    def _accept_swap(dialog):
        dialogs.append(1)
        dialog._from_spin.setValue(2)
        dialog._to_spin.setValue(1)
        dialog._add_button.click()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(
        window.statusBar(),
        "showMessage",
        lambda text, timeout=0: messages.append((text, timeout)),
    )
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        staticmethod(
            lambda _parent, title, text, *_a: boxes.append(f"{title}: {text}")
        ),
    )
    monkeypatch.setattr(Palette_Swap_Dialog, "exec", _accept_swap)

    doc = window.active_document()
    stack = window.active_tab().stack
    if command == "clear":
        window._select_all_action.trigger()
    before = _buffers(doc)
    count = stack.count()

    if command == "clear":
        window._clear_action.trigger()
    elif command == "constrain":
        window._constraint_panel._nes_button.click()
    elif command == "cycle":
        cycling = window._cycling_panel
        cycling._start_spin.setValue(1)
        cycling._end_spin.setValue(2)
        cycling._apply_button.click()
    else:
        assert command == "swap"
        window._swap_action.trigger()

    return _Outcome(
        changed=_changes(before, _buffers(doc)),
        pushed=stack.count() - count,
        locked_notices=[m for m in messages if m[0] == window.tr("Layer is locked.")],
        swap_dialogs=len(dialogs),
        messages=[text for text, _timeout in messages],
        boxes=boxes,
    )


def _assert_refused_then_works_unlocked(
    window: Main_Window, monkeypatch, tmp_path, target: str, command: str
) -> None:
    """Locked: nothing changes, nothing is pushed, the notice shows once.

    Then, on the same window, the unlocked command changes its buffer.
    """
    key = _open_and_lock(window, tmp_path, target)

    locked = _use_command(window, monkeypatch, command)

    assert (
        locked.changed,
        locked.pushed,
        locked.locked_notices,
        locked.swap_dialogs,
    ) == (
        [],
        0,
        [(window.tr("Layer is locked."), UI_NOTICE_DURATION_MS)],
        0,
    ), f"status messages {locked.messages}, warning boxes {locked.boxes}"

    _unlock(window, target)
    unlocked = _use_command(window, monkeypatch, command)
    assert [name for name, _count in unlocked.changed] == [key]
    assert unlocked.pushed == 1


@pytest.mark.parametrize("command", ["clear", "constrain"])
def test_req_p4_logic_016_locked_group_mask_refuses_the_command(
    shell, monkeypatch, tmp_path, command
):
    """REQ-P4-LOGIC-016 / -010: a locked group refuses a mask edit exactly as a
    locked layer does -- Clear Selection and Constrain to Palette included."""
    _assert_refused_then_works_unlocked(
        shell, monkeypatch, tmp_path, "group-mask", command
    )


@pytest.mark.parametrize("command", ["clear", "constrain"])
def test_req_p4_logic_010_locked_layer_mask_refuses_the_command(
    shell, monkeypatch, tmp_path, command
):
    """REQ-P4-LOGIC-010: Clear Selection and Constrain to Palette are refused on
    a locked layer's mask."""
    _assert_refused_then_works_unlocked(
        shell, monkeypatch, tmp_path, "layer-mask", command
    )


@pytest.mark.parametrize("command", ["clear", "constrain"])
def test_req_p4_logic_010_locked_layer_pixels_refuse_the_command(
    shell, monkeypatch, tmp_path, command
):
    """REQ-P4-LOGIC-010: Clear Selection and Constrain to Palette are refused on
    a locked layer's pixels."""
    _assert_refused_then_works_unlocked(
        shell, monkeypatch, tmp_path, "layer-pixels", command
    )


@pytest.mark.parametrize("command", ["cycle", "swap"])
def test_req_p4_logic_010_locked_indexed_layer_refuses_the_command(
    shell, monkeypatch, tmp_path, command
):
    """REQ-P4-LOGIC-010: the colour cycle's Apply and Palette Swap are refused
    on a locked indexed layer; Palette Swap opens no dialog."""
    _assert_refused_then_works_unlocked(
        shell, monkeypatch, tmp_path, "indexed-pixels", command
    )


@pytest.mark.parametrize(
    ("target", "command"),
    _REFUSALS,
    ids=[f"{target}-{command}" for target, command in _REFUSALS],
)
def test_req_p4_logic_010_after_unlocking_the_command_pushes_one_command(
    shell, monkeypatch, tmp_path, target, command
):
    """REQ-P4-LOGIC-010 (and -016 for the group's mask): once the lock is
    switched off again, the command changes its buffer and only that one,
    pushes one command and shows no locked notice."""
    key = _open_and_lock(shell, tmp_path, target)
    _unlock(shell, target)

    outcome = _use_command(shell, monkeypatch, command)

    assert [name for name, _count in outcome.changed] == [key]
    assert outcome.pushed == 1
    assert outcome.locked_notices == []
    assert outcome.swap_dialogs == (1 if command == "swap" else 0)


# --------------------------------------------------------------------------- #
# 10. The window's commands on the pixels of a reference or smart layer       #
#     (REQ-P4-LOGIC-013, REQ-P4-UI-010, REQ-P4-LOGIC-014, REQ-P4-UI-011)     #
# --------------------------------------------------------------------------- #

# Each case targets a layer's pixels with "Edit Mask" off. What the commands do
# to the mask of a reference or smart layer is deliberately not asserted here.

_NOT_EDITABLE = "This layer cannot be edited directly."
_FOUR_COMMANDS = ("clear", "constrain", "cycle", "swap")
#: The commands that change an ordinary layer's pixels, by colour mode. The
#: colour cycle and Palette Swap need an indexed project; Constrain to Palette
#: needs an RGBA one.
_APPLYING = {
    "rgba": ("clear", "constrain"),
    "indexed": ("clear", "cycle", "swap"),
}
_MODE_TARGET = {"rgba": "layer-pixels", "indexed": "indexed-pixels"}


class _Answer(NamedTuple):
    """What one command did, counted so that it can be taken back."""

    changed: List[Tuple[str, int]]  # (buffer, number of pixels that differ)
    pushed: int
    swap_dialogs: int
    boxes: List[str]  # every warning or information box
    messages: List[str]  # every status-bar message


def _open_kind(window: Main_Window, tmp_path, kind: str, mode: str) -> str:
    """Open the mode's project and aim at a reference or a smart layer in it.

    The reference layer is "L1" with the panel's Reference action switched on.
    The smart layer is the one the panel's Smart Layer action makes from "L1".
    Returns the target layer's name.
    """
    path = tmp_path / "kind.pixproj"
    project = _indexed_project() if mode == "indexed" else _rgba_project()
    pio.save_project(project, path)
    doc = window.open_document(str(path))
    assert window.active_document() is doc
    node_path, name = _ROWS[_MODE_TARGET[mode]]
    panel = window._layer_panel
    assert panel._select_path(node_path)
    node = panel._selected_node()
    assert node is not None and node.name == name

    if kind == "reference":
        panel._reference_action.trigger()
    else:
        assert kind == "smart"
        panel._smart_action.trigger()
        # The smart layer is inserted just above its source.
        assert panel._select_path(node_path[:-1] + (node_path[-1] + 1,))
        name = "Smart"

    node = panel._selected_node()
    scene = window.active_tab().scene
    assert node is not None and node.name == name
    assert bool(node.reference) is (kind == "reference")
    assert (node.smart_source is not None) is (kind == "smart")
    assert node.locked is False
    assert scene.is_mask_edit() is False
    assert scene.active_buffer() is node.buffer
    return name


def _answers(
    window: Main_Window, monkeypatch, commands: Tuple[str, ...]
) -> Dict[str, _Answer]:
    """Use each command in turn and take back what it did before the next one.

    Pushed commands are counted by the stack's index: once a command has been
    undone, the stack's count does not grow with the next push.
    """
    tab = window.active_tab()
    doc = window.active_document()
    target = tab.scene.active_buffer()
    found: Dict[str, _Answer] = {}
    for command in commands:
        assert tab.scene.active_buffer() is target
        before = _buffers(doc)
        index = tab.stack.index()
        information: List[str] = []
        monkeypatch.setattr(
            QMessageBox,
            "information",
            staticmethod(
                lambda _parent, title, text, *_a, _into=information: _into.append(
                    f"{title}: {text}"
                )
            ),
        )
        outcome = _use_command(window, monkeypatch, command)
        pushed = tab.stack.index() - index
        for _step in range(pushed):
            tab.stack.undo()
        assert _changes(before, _buffers(doc)) == [], f"{command}: not taken back"
        found[command] = _Answer(
            changed=outcome.changed,
            pushed=pushed,
            swap_dialogs=outcome.swap_dialogs,
            boxes=outcome.boxes + information,
            messages=outcome.messages,
        )
    return found


def _each_command(answers: Dict[str, _Answer]) -> str:
    """One line per command, for a failure's report."""
    return "".join(
        f"\n  {command}: changed={answer.changed} pushed={answer.pushed} "
        f"swap_dialogs={answer.swap_dialogs} boxes={answer.boxes} "
        f"said={answer.messages}"
        for command, answer in answers.items()
    )


def _refused_with(window: Main_Window, notice: str) -> Dict[str, _Answer]:
    """All four commands refused: nothing but the one notice, once."""
    refused = _Answer([], 0, 0, [], [window.tr(notice)])
    return {command: refused for command in _FOUR_COMMANDS}


def _applied(name: str, mode: str) -> Dict[str, _Answer]:
    """The mode's commands at work on an ordinary layer: every pixel, one command."""
    return {
        command: _Answer(
            [(f"{name} pixels", _SIDE * _SIDE)],
            1,
            1 if command == "swap" else 0,
            [],
            [],
        )
        for command in _APPLYING[mode]
    }


@pytest.mark.parametrize("mode", ["rgba", "indexed"])
def test_req_p4_logic_013_reference_layer_pixels_refuse_the_four_commands(
    shell, monkeypatch, tmp_path, mode
):
    """REQ-P4-LOGIC-013 / REQ-P4-UI-010: Clear Selection, Constrain to Palette,
    the colour cycle's Apply and Palette Swap leave a reference layer's pixels
    alone, push nothing, open nothing and say why once. With the reference flag
    cleared, the commands of the colour mode work again."""
    name = _open_kind(shell, tmp_path, "reference", mode)

    flagged = _answers(shell, monkeypatch, _FOUR_COMMANDS)

    panel = shell._layer_panel
    panel._reference_action.trigger()
    node = panel._selected_node()
    assert node is not None and node.name == name and node.reference is False
    cleared = _answers(shell, monkeypatch, _APPLYING[mode])

    # The control first: a failure below it then stands on commands that work.
    assert cleared == _applied(
        name, mode
    ), "reference flag cleared, the commands did not work:" + _each_command(cleared)
    assert flagged == _refused_with(
        shell, _NOT_EDITABLE
    ), f"reference layer, {mode}, not refused:" + _each_command(flagged)


@pytest.mark.parametrize("mode", ["rgba", "indexed"])
def test_req_p4_logic_014_smart_layer_pixels_refuse_the_four_commands(
    shell, monkeypatch, tmp_path, mode
):
    """REQ-P4-LOGIC-014 / REQ-P4-UI-011: the same four commands leave a smart
    layer's own pixels alone, push nothing (no empty undo step either), open
    nothing and say why once."""
    _open_kind(shell, tmp_path, "smart", mode)

    answers = _answers(shell, monkeypatch, _FOUR_COMMANDS)

    assert answers == _refused_with(
        shell, _NOT_EDITABLE
    ), f"smart layer, {mode}, not refused:" + _each_command(answers)


def test_req_p4_ui_010_locked_reference_layer_names_the_lock_first(
    shell, monkeypatch, tmp_path
):
    """REQ-P4-UI-010 with REQ-P4-LOGIC-010: a reference layer that is locked too
    is refused with "Layer is locked." and nothing else; once unlocked, with
    "This layer cannot be edited directly." and nothing else."""
    name = _open_kind(shell, tmp_path, "reference", "indexed")
    panel = shell._layer_panel
    _row_for(panel, name)._lock.click()
    node = panel._selected_node()
    assert node is not None and node.locked is True and node.reference is True

    locked = _answers(shell, monkeypatch, _FOUR_COMMANDS)

    _unlock(shell, "indexed-pixels")
    assert panel._selected_node().reference is True
    unlocked = _answers(shell, monkeypatch, _FOUR_COMMANDS)

    assert locked == _refused_with(
        shell, "Layer is locked."
    ), "locked reference layer:" + _each_command(locked)
    assert unlocked == _refused_with(
        shell, _NOT_EDITABLE
    ), "the same layer unlocked:" + _each_command(unlocked)


# --------------------------------------------------------------------------- #
# 11. The mask of a reference or smart layer can be edited                    #
#     (REQ-P4-LOGIC-012, -013, -014, REQ-P4-UI-009)                           #
# --------------------------------------------------------------------------- #

# The refusal of section 10 concerns a layer's own pixels. With "Edit Mask" on,
# the layer's mask is edited as an ordinary layer's is.

#: How many of the mask's pixels each edit changes: the stroke is one click.
_MASK_PIXELS = {"brush": 1, "clear": _SIDE * _SIDE, "constrain": _SIDE * _SIDE}


def _open_mask_of(window: Main_Window, tmp_path, kind: str) -> str:
    """Open the RGBA project and aim at the mask of a reference or smart layer.

    The reference layer keeps the mask it has in the file, whose colour no
    hardware palette holds. A new smart layer has no mask: the panel's Add Mask
    gives it one. Returns the layer's name.
    """
    name = _open_kind(window, tmp_path, kind, "rgba")
    panel = window._layer_panel
    if kind == "smart":
        panel._mask_action.trigger()
    panel._mask_edit_action.trigger()
    node = panel._selected_node()
    assert node is not None and node.name == name and node.mask is not None
    assert node.locked is False
    scene = window.active_tab().scene
    assert scene.is_mask_edit() is True
    assert scene.active_buffer() is node.mask
    return name


def _stroke(window: Main_Window, monkeypatch) -> _Answer:
    """Click the brush once on the canvas, report it as ``_answers`` does, undo.

    The mouse events are delivered to the canvas's viewport.
    """
    tab = window.active_tab()
    doc = window.active_document()
    said: List[str] = []
    boxes: List[str] = []
    monkeypatch.setattr(
        window.statusBar(),
        "showMessage",
        lambda text, timeout=0: said.append(text),
    )
    for kind_of_box in ("warning", "information"):
        monkeypatch.setattr(
            QMessageBox,
            kind_of_box,
            staticmethod(
                lambda _parent, title, text, *_a: boxes.append(f"{title}: {text}")
            ),
        )
    prepare_for_click(tab.view)
    tab.view.set_tool(PencilTool())
    tab.view.set_active_color(TRANSPARENT)
    before = _buffers(doc)
    index = tab.stack.index()

    real_click_pixel(tab.view, 3, 3)

    changed = _changes(before, _buffers(doc))
    pushed = tab.stack.index() - index
    for _step in range(pushed):
        tab.stack.undo()
    assert _changes(before, _buffers(doc)) == [], "brush: not taken back"
    return _Answer(changed, pushed, 0, boxes, said)


def _mask_edits(name: str, edits: Tuple[str, ...]) -> Dict[str, _Answer]:
    """Each edit changes the layer's mask and nothing else, as one command."""
    return {
        edit: _Answer([(f"{name} mask", _MASK_PIXELS[edit])], 1, 0, [], [])
        for edit in edits
    }


def test_req_p4_logic_013_reference_layer_mask_can_be_edited(
    shell, monkeypatch, tmp_path
):
    """REQ-P4-LOGIC-013 with REQ-P4-UI-009 and REQ-P4-LOGIC-012: with "Edit
    Mask" on, the brush, Clear Selection and Constrain to Palette each change a
    reference layer's mask, as one command and with no notice. An undo gives the
    mask back byte for byte; the layer's own pixels never change."""
    name = _open_mask_of(shell, tmp_path, "reference")

    answers = {"brush": _stroke(shell, monkeypatch)}
    answers.update(_answers(shell, monkeypatch, ("clear", "constrain")))

    assert answers == _mask_edits(
        name, ("brush", "clear", "constrain")
    ), "reference layer's mask:" + _each_command(answers)


def test_req_p4_logic_014_smart_layer_mask_can_be_edited(shell, monkeypatch, tmp_path):
    """REQ-P4-LOGIC-014 with REQ-P4-UI-009 and REQ-P4-LOGIC-012: with "Edit
    Mask" on, the brush and Clear Selection each change a smart layer's mask, as
    one command and with no notice. An undo gives the mask back byte for byte;
    the layer's own pixels never change."""
    name = _open_mask_of(shell, tmp_path, "smart")

    answers = {"brush": _stroke(shell, monkeypatch)}
    answers.update(_answers(shell, monkeypatch, ("clear",)))

    assert answers == _mask_edits(
        name, ("brush", "clear")
    ), "smart layer's mask:" + _each_command(answers)
