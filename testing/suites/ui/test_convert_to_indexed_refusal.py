"""Convert to Indexed: the refusal message and the palette panel (REQ-P3-UI-014).

Behaviours driven through :class:`Main_Window` and its menu action, in the light
and the dark mode:

* A refused conversion shows one message box that explains the refusal in
  translatable text, in the form ADR-0075 sets for failure messages, and leaves
  the canvas, the palette, the colour mode and the undo history as they were.
  Both reasons for a refusal are driven: a full, fully opaque palette with a
  fully transparent pixel, and a visible pixel with no palette colour whose alpha
  is above 0 (a palette of transparent colours only, and one with no colours).
* Each of the two reasons for a refusal gets its own message, and the refusal is
  written to the log, as ADR-0075 sets.
* After a successful conversion the palette panel and the palette editor list the
  appended transparent entry; after Undo they no longer do, and after Redo they
  do again.

No whole English sentence is asserted: the two reasons are told apart by one
short phrase of each source text. Translatability is observed with a translator
that brackets every source string: a letter outside the brackets is text that no
catalogue can translate, an exception's text included.
"""

from __future__ import annotations

import logging
from typing import Any, Iterator, List, Optional, Tuple

import pytest
from PySide6.QtCore import QCoreApplication, Qt, QTranslator
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QListWidget, QMessageBox, QWidget

import pixelart_creator.ui.failure_messages as failure_messages
from pixelart_creator.data import project_io
from pixelart_creator.logic.constants import MAX_PALETTE_SIZE
from pixelart_creator.logic.palette_ops import TransparencyError, TransparencyRefusal
from pixelart_creator.logic.pixel_buffer import ColorMode
from pixelart_creator.ui.main_window import Main_Window, _DocTab
from testing.suites.ui._ui_helpers import prepare_for_click
from testing.suites.ui.conftest import RED, STARTER, TRANSPARENT

_OPEN = "\u27e6"
_CLOSE = "\u27e7"

#: As many opaque colours as a palette can hold: no free slot, no entry of alpha 0.
_FULL_OPAQUE = [(level, level, level, 255) for level in range(MAX_PALETTE_SIZE)]

#: One palette for each way a conversion is refused. Every document of this
#: module has one visible pixel and every other pixel fully transparent.
_REFUSED_PALETTES = [
    pytest.param(_FULL_OPAQUE, id="full-opaque"),
    pytest.param([TRANSPARENT, (255, 255, 255, 0)], id="only-transparent"),
    pytest.param([], id="no-colours"),
]

Shown = List[Tuple[str, str]]


class _BracketingTranslator(QTranslator):
    """Translate every source string to itself inside a pair of brackets."""

    def isEmpty(self) -> bool:  # noqa: N802 (Qt override)
        return False

    def translate(  # noqa: N802 (Qt override)
        self,
        context: str,
        source_text: str,
        disambiguation: Optional[str] = None,
        n: int = -1,
    ) -> str:
        return f"{_OPEN}{source_text}{_CLOSE}"


def _untranslated_letters(text: str) -> str:
    """Return the letters of ``text`` that stand outside every bracket pair."""
    depth = 0
    letters: List[str] = []
    for char in text:
        if char == _OPEN:
            depth += 1
        elif char == _CLOSE:
            depth -= 1
        elif depth == 0 and char.isalpha():
            letters.append(char)
    return "".join(letters)


@pytest.fixture
def win(qtbot, theme: str) -> Main_Window:
    """A shell in the parametrised mode.

    The window applies the remembered mode when it is built, so the mode under
    test is set on the window afterwards.
    """
    window = Main_Window()
    qtbot.addWidget(window)
    window.set_theme(theme)
    assert window._theme_dark_action.isChecked() is (theme == "dark")
    return window


@pytest.fixture
def pseudo_language(win: Main_Window) -> Iterator[None]:
    """Install the bracketing translator for one test."""
    translator = _BracketingTranslator()
    QCoreApplication.installTranslator(translator)
    try:
        # Controls: the translator is in effect, and unbracketed text is seen.
        probe = failure_messages.failure_text(failure_messages.FailureKind.GENERIC)
        assert probe.startswith(_OPEN) and not _untranslated_letters(probe)
        assert _untranslated_letters(f"raw {probe}") == "raw"
        yield
    finally:
        QCoreApplication.removeTranslator(translator)


@pytest.fixture
def shown(monkeypatch) -> Shown:
    """Record ``(title, body)`` of every message box instead of blocking on it."""
    calls: Shown = []

    def _static(parent: Any, title: str, text: str, *args: Any, **kwargs: Any):
        calls.append((title, text))
        return QMessageBox.StandardButton.Ok

    def _exec(box: QMessageBox) -> int:
        body = "\n".join(t for t in (box.text(), box.informativeText()) if t)
        calls.append((box.windowTitle(), body))
        return QMessageBox.StandardButton.Ok.value

    for name in ("warning", "information", "critical"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(_static))
    monkeypatch.setattr(QMessageBox, "exec", _exec)
    return calls


def _record(win: Main_Window) -> _DocTab:
    """The active document tab."""
    record = win.active_tab()
    assert record is not None
    return record


def _listed(panel: QWidget) -> List[Tuple[int, ...]]:
    """The colours the swatch list of ``panel`` shows, in order."""
    listing = panel.findChild(QListWidget)
    assert isinstance(listing, QListWidget)
    return [
        tuple(listing.item(row).data(Qt.ItemDataRole.UserRole))
        for row in range(listing.count())
    ]


def _swatches(win: Main_Window) -> List[Tuple[int, ...]]:
    """The colours the palette panel lists, in order."""
    return _listed(win._palette_panel)


def _canvas(win: Main_Window) -> QImage:
    """What the active tab's canvas viewport currently draws."""
    return _record(win).view.viewport().grab().toImage()


def _prepare(win: Main_Window, colours: list) -> None:
    """Give the active document ``colours`` and one visible pixel.

    Every other pixel of the new document stays fully transparent.
    """
    record = _record(win)
    record.document.palette.replace(colours)
    win._on_palette_edited()
    prepare_for_click(record.view)
    blank = _canvas(win)
    record.scene.active_layer().buffer.set_pixel(3, 3, RED)
    record.scene.refresh_all()
    # Control: the grabbed image does change when a document pixel changes.
    assert _canvas(win) != blank
    assert record.document.mode is ColorMode.RGBA
    assert _swatches(win) == list(colours)


def _state(win: Main_Window) -> dict:
    """Everything a refused conversion has to leave as it was."""
    record = _record(win)
    return {
        "document": project_io.serialize(record.document),
        "palette": record.document.palette.colors(),
        "mode": record.document.mode,
        "history": (
            record.stack.count(),
            record.stack.index(),
            record.stack.canUndo(),
            record.stack.isClean(),
        ),
        "canvas": _canvas(win),
        "swatches": _swatches(win),
        "mode_label": win._palette_panel._mode_label.text(),
        "actions": (
            win._to_indexed_action.isEnabled(),
            win._to_rgba_action.isEnabled(),
        ),
    }


@pytest.mark.parametrize("colours", _REFUSED_PALETTES)
def test_req_p3_ui_014_refused_convert_shows_a_translatable_explanation(
    win: Main_Window, shown: Shown, pseudo_language: None, colours: list
) -> None:
    """REQ-P3-UI-014: each reason for a refusal is explained to the user."""
    _prepare(win, colours)

    win._to_indexed_action.trigger()

    assert len(shown) == 1, f"expected one refusal message box, got {shown!r}"
    title, body = shown[0]
    assert _untranslated_letters(title) == "", f"untranslatable title: {title!r}"
    assert any(c.isalpha() for c in body), f"the message says nothing: {body!r}"
    assert _untranslated_letters(body) == "", f"untranslatable text in: {body!r}"
    # A sentence for a kind of failure does not say why the conversion was refused.
    for kind in failure_messages.FailureKind:
        generic = failure_messages.failure_text(kind).strip(_OPEN + _CLOSE)
        assert generic not in body, f"only the {kind.value} failure sentence: {body!r}"


#: One phrase of the source text of each reason's message.
_FULL_PHRASE = "palette is full"
_BLANK_PHRASE = "no visible colour"

_REASONS = [
    pytest.param(
        _FULL_OPAQUE,
        TransparencyRefusal.NO_TRANSPARENT_ENTRY,
        _FULL_PHRASE,
        _BLANK_PHRASE,
        id="full-opaque",
    ),
    pytest.param(
        [TRANSPARENT, (255, 255, 255, 0)],
        TransparencyRefusal.NO_VISIBLE_ENTRY,
        _BLANK_PHRASE,
        _FULL_PHRASE,
        id="only-transparent",
    ),
    pytest.param(
        [],
        TransparencyRefusal.NO_VISIBLE_ENTRY,
        _BLANK_PHRASE,
        _FULL_PHRASE,
        id="no-colours",
    ),
]


@pytest.mark.parametrize("colours, reason, own, other", _REASONS)
def test_req_p3_ui_014_each_refusal_reason_has_its_own_message(
    win: Main_Window,
    shown: Shown,
    colours: list,
    reason: TransparencyRefusal,
    own: str,
    other: str,
) -> None:
    """REQ-P3-UI-014: the message gives the reason of this refusal, not the other."""
    _prepare(win, colours)

    win._to_indexed_action.trigger()

    assert len(shown) == 1, f"expected one refusal message box, got {shown!r}"
    body = shown[0][1]
    assert own in body, f"{reason.value}: wrong explanation: {body!r}"
    assert other not in body, f"{reason.value}: the other reason is given: {body!r}"


@pytest.mark.parametrize("colours, reason, own, other", _REASONS)
def test_req_p3_ui_014_a_refused_convert_is_written_to_the_log(
    win: Main_Window,
    shown: Shown,
    caplog: pytest.LogCaptureFixture,
    colours: list,
    reason: TransparencyRefusal,
    own: str,
    other: str,
) -> None:
    """REQ-P3-UI-014: the detail the message does not show is logged (ADR-0075)."""
    del own, other
    _prepare(win, colours)
    caplog.set_level(logging.WARNING, logger=failure_messages.__name__)

    win._to_indexed_action.trigger()

    logged = [
        record.exc_info[1]
        for record in caplog.records
        if record.name == failure_messages.__name__ and record.exc_info
    ]
    assert len(logged) == 1, f"the refusal was not logged once: {logged!r}"
    assert isinstance(logged[0], TransparencyError)
    assert logged[0].reason is reason


@pytest.mark.parametrize("colours", _REFUSED_PALETTES)
def test_req_p3_ui_014_refused_convert_changes_nothing(
    win: Main_Window, shown: Shown, colours: list
) -> None:
    """REQ-P3-UI-014: canvas, palette, mode and history survive a refusal."""
    _prepare(win, colours)
    before = _state(win)

    win._to_indexed_action.trigger()

    after = _state(win)
    changed = [key for key in before if before[key] != after[key]]
    assert changed == [], f"a refused conversion changed: {changed}"


def test_req_p3_ui_014_palette_panel_follows_the_appended_entry(
    qtbot, win: Main_Window, shown: Shown
) -> None:
    """REQ-P3-UI-014: the panel lists the transparent entry until Undo."""
    _prepare(win, STARTER)
    record = _record(win)
    appended = [*STARTER, TRANSPARENT]

    with qtbot.waitSignal(record.stack.indexChanged, timeout=1000):
        win._to_indexed_action.trigger()

    assert shown == []
    assert record.document.mode is ColorMode.INDEXED
    assert _swatches(win) == appended, "the panel does not list the appended entry"

    with qtbot.waitSignal(record.stack.indexChanged, timeout=1000):
        record.stack.undo()

    assert record.document.mode is ColorMode.RGBA
    assert _swatches(win) == STARTER, "the panel still lists the entry after Undo"

    with qtbot.waitSignal(record.stack.indexChanged, timeout=1000):
        record.stack.redo()

    assert _swatches(win) == appended, "the panel does not list the entry after Redo"


def test_req_p3_ui_014_palette_editor_follows_the_appended_entry(
    qtbot, win: Main_Window, shown: Shown
) -> None:
    """REQ-P3-UI-014: the editor lists the transparent entry until Undo."""
    _prepare(win, STARTER)
    record = _record(win)
    appended = [*STARTER, TRANSPARENT]
    # The set-up changed the palette from outside the editor, so read it again.
    win._palette_editor.refresh()
    assert _listed(win._palette_editor) == STARTER

    with qtbot.waitSignal(record.stack.indexChanged, timeout=1000):
        win._to_indexed_action.trigger()

    assert shown == []
    assert record.document.mode is ColorMode.INDEXED
    listed = _listed(win._palette_editor)
    assert listed == appended, "the editor does not list the appended entry"

    with qtbot.waitSignal(record.stack.indexChanged, timeout=1000):
        record.stack.undo()

    assert record.document.mode is ColorMode.RGBA
    listed = _listed(win._palette_editor)
    assert listed == STARTER, "the editor still lists the entry after Undo"

    with qtbot.waitSignal(record.stack.indexChanged, timeout=1000):
        record.stack.redo()

    listed = _listed(win._palette_editor)
    assert listed == appended, "the editor does not list the entry after Redo"
