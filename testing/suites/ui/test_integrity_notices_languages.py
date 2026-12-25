"""The notices that protect a project, in the seven languages besides English.

REQ-PSI-NFR-002, REQ-PSI-UI-004, REQ-PSI-UI-007, REQ-PSI-UI-008 and
REQ-PSI-UI-011. With the interface switched to es, de, fr, ja, ko, ru or zh_CN:

* each notice of ``ui/integrity_notices.py``, the replace prompt and the reason a
  refused Tiled import gives show that language's text, with the file name, the
  group names and the numbers filled in and no internal identifier; the group
  notice is shown for one group and for two, in the plural form of the number;
* each of the twenty-three places that show one of the eighteen title-case titles
  shows that language's title.

Every expected string is looked up in the compiled catalogue the product ships,
through a ``QTranslator`` of the test's own; none is written here. The English
texts below are the keys of those look-ups. The ``.ts`` file is read for what a
look-up cannot tell: whether an entry is finished, and which of its plural forms
was taken.

A notice is opened by the function of the product that shows it, and a title is
reached by the driver the English title test uses for that place; no main window
is built. Every message box is a real box, answered by a timer with a watchdog.
The tests run in the light and in the dark theme.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

import pytest
from PySide6.QtCore import QTranslator
from PySide6.QtGui import QAccessible
from PySide6.QtWidgets import QMessageBox, QWidget

import pixelart_creator
from pixelart_creator.data.project_io import ProjectSaveCheckError
from pixelart_creator.logic.constants import MAX_TILEMAP_LAYERS
from pixelart_creator.ui import integrity_notices, tilemap_io_actions
from pixelart_creator.ui.i18n import FALLBACK_LANGUAGE, LanguageManager
from pixelart_creator.ui.pixel_chrome import active_mode
from testing.suites.ui import test_integrity_refusal_notices as refusals
from testing.suites.ui import test_message_titles_title_case as titles
from testing.suites.ui import test_save_integrity_window as base

pytestmark = pytest.mark.timeout(120)

# The recorder that answers real message boxes.
boxes = base.boxes

_CATALOGUES = Path(pixelart_creator.__file__).parent / "i18n"

LANGUAGES: Tuple[str, ...] = ("es", "de", "fr", "ja", "ko", "ru", "zh_CN")

#: How many plural forms each language has, and which of them (counted from 0)
#: one group and two groups take.
_PLURAL_FORMS = {"es": 2, "de": 2, "fr": 2, "ja": 1, "ko": 1, "ru": 3, "zh_CN": 1}
_FORM_OF = {
    code: {1: 0, 2: 1 if forms > 1 else 0} for code, forms in _PLURAL_FORMS.items()
}

_Key = Tuple[str, str]  # (context, English source)

# --------------------------------------------------------------------------- #
# The strings, by the key they have in the catalogues                          #
# --------------------------------------------------------------------------- #

_NOTICES = "Integrity_Notices"

_SAVE_FAILED = (_NOTICES, "Save Failed")
_COULD_NOT_SAVE = (_NOTICES, "Could not save %1:\n%2")
_REFUSED = (
    _NOTICES,
    "The project could not be opened again in its current state, so it was not saved.",
)
_LAST_LAYER_TITLE = (_NOTICES, "Last Layer in Frame")
_LAST_LAYER_TEXT = (
    _NOTICES,
    "Every frame needs at least one layer that is not a group, "
    "so this change was not made.",
)
_REPLACE_TITLE = (_NOTICES, "Replace File?")
_REPLACE_TEXT = (
    _NOTICES,
    "The project will be saved as %1, which already exists. "
    "Do you want to replace it?",
)
_REPLACE_BUTTON = (_NOTICES, "Replace")
_TOO_MANY_LAYERS = (_NOTICES, "The map has %1 tile layers, more than the limit of %2.")
_MASK_TITLE = (_NOTICES, "Group Mask Removed")
_MASK_TEXT = (
    _NOTICES,
    "The masks of these %n groups did not match the canvas size and were removed:\n%1",
)
_AGAIN_TITLE = (_NOTICES, "File Saved Again")
_AGAIN_TEXT = (
    _NOTICES,
    "%1 had been renamed, moved or deleted, so the project was saved again "
    "in the same folder.",
)

_NOTICE_KEYS: Tuple[_Key, ...] = (
    _SAVE_FAILED,
    _COULD_NOT_SAVE,
    _REFUSED,
    _LAST_LAYER_TITLE,
    _LAST_LAYER_TEXT,
    _REPLACE_TITLE,
    _REPLACE_TEXT,
    _REPLACE_BUTTON,
    _TOO_MANY_LAYERS,
    _MASK_TITLE,
    _MASK_TEXT,
    _AGAIN_TITLE,
    _AGAIN_TEXT,
)

#: The translation context of the title each of the twenty-three places shows.
_TITLE_CONTEXT: Dict[str, str] = {
    "asset-import-bundle-chosen": "Asset_Library_Session",
    "asset-import-failure": "Asset_Library_Session",
    "asset-export-failure": "Asset_Library_Session",
    "bundle-export-failure": "Asset_Library_Session",
    "bundle-import-failure": "Asset_Library_Session",
    "asset-registration": "Asset_Library_Session",
    "version-inspect": "Asset_Version_Browser",
    "version-restore-fetch": "Asset_Version_Browser",
    "version-restore-record": "Asset_Version_Browser",
    "board-full": "Reference_Board",
    "board-bad-image": "Reference_Board",
    "board-save": "Reference_Board",
    "board-open": "Reference_Board",
    "tiled-export": "tilemap_io",
    "tiled-import": "tilemap_io",
    "recording-stopped": "Timelapse_Controls",
    "different-document": "Timelapse_Controls",
    "recording-save-unreconstructable": "Timelapse_Controls",
    "recording-save-too-large": "Timelapse_Controls",
    "recording-save-failure": "Timelapse_Controls",
    "cannot-play": "Timelapse_Controls",
    "playback-failed": "Timelapse_Controls",
    "recording-open": "Timelapse_Controls",
}

_TITLE_KEYS: Tuple[_Key, ...] = tuple(
    sorted({(_TITLE_CONTEXT[place], title) for place, _, _, title in titles._PLACES})
)

_FILE = "art.pixproj"
_GROUPS = ("G1", "G2")
_DETAIL = "zq_planted_detail"  # what the failed save raises; never to be shown

#: What an internal name looks like, and no text for a user does.
_IDENTIFIERS = (
    re.compile(r"%(\d|n)"),  # a placeholder left unfilled
    re.compile(r"[A-Za-z0-9]_[A-Za-z0-9]"),  # a context, key or variable name
    re.compile(r"[a-z][A-Z]"),  # a class or exception name
    re.compile(r"\b(?:REQ|SC|CL)-"),  # a document reference
)


# --------------------------------------------------------------------------- #
# The oracle: the compiled catalogue, and the .ts for the state of an entry    #
# --------------------------------------------------------------------------- #


class _Compiled:
    """One language's compiled catalogue, read without the product's translator."""

    def __init__(self, code: str) -> None:
        self.code = code
        self._translator = QTranslator()
        assert self._translator.load(
            f"pixelart_{code}", str(_CATALOGUES)
        ), f"{code}: no compiled catalogue in {_CATALOGUES}"

    def text(self, key: _Key, count: int = -1) -> str:
        """The translation of ``key``; fail if there is none or it is English."""
        context, source = key
        found = self._translator.translate(context, source, None, count)
        assert found, (
            f"{self.code}: the compiled catalogue has no translation of "
            f"{context} {source!r}"
        )
        assert found != source, (
            f"{self.code}: the compiled catalogue holds the English source for "
            f"{context} {source!r}"
        )
        return found


def _ts_entries(code: str) -> Dict[_Key, List[ET.Element]]:
    """The live entries of ``pixelart_<code>.ts`` by key."""
    entries: Dict[_Key, List[ET.Element]] = {}
    root = ET.parse(_CATALOGUES / f"pixelart_{code}.ts").getroot()
    for scope in root.iter("context"):
        context = scope.findtext("name") or ""
        for message in scope.iter("message"):
            translation = message.find("translation")
            if translation is not None and translation.get("type") in (
                "vanished",
                "obsolete",
            ):
                continue
            key = (context, message.findtext("source") or "")
            entries.setdefault(key, []).append(message)
    return entries


def _forms(message: ET.Element) -> List[str]:
    """The translated text, or every plural form, of one ``.ts`` entry."""
    translation = message.find("translation")
    if translation is None:
        return [""]
    if message.get("numerus") == "yes":
        return [form.text or "" for form in translation.findall("numerusform")]
    return [translation.text or ""]


# --------------------------------------------------------------------------- #
# Fixtures and helpers                                                         #
# --------------------------------------------------------------------------- #


@pytest.fixture
def switch(qapp) -> Iterator[Callable[[str], _Compiled]]:
    """Switch the interface through the product's manager; English afterwards."""
    manager = LanguageManager(qapp)

    def install(code: str) -> _Compiled:
        assert manager.set_language(code) is True, f"{code!r} did not load"
        assert manager.current_language() == code
        return _Compiled(code)

    try:
        yield install
    finally:
        manager.set_language(FALLBACK_LANGUAGE)


@pytest.fixture
def parent_widget(qtbot) -> QWidget:
    widget = QWidget()
    qtbot.addWidget(widget)
    return widget


def _answer_in(theme: str) -> Callable[[QMessageBox, Any], None]:
    """Look at the box while it is on screen, then close it."""

    def respond(box: QMessageBox, notice: Any) -> None:
        assert active_mode() == theme, f"the box is not in the {theme} theme"
        for button in box.buttons():
            interface = QAccessible.queryAccessibleInterface(button)
            assert interface is not None
            assert interface.text(QAccessible.Text.Name).strip(), "a button has no name"
        base._default_answer(box, notice)

    return respond


def _show(qtbot, boxes, theme: str, action: Callable[[], Any]) -> Tuple[Any, Any]:
    """Run ``action``; return the one box it showed and what it returned."""
    boxes.respond = _answer_in(theme)
    with qtbot.capture_exceptions() as caught:
        result = action()
    assert caught == []
    assert boxes.failures == []
    assert len(boxes.seen) == 1, f"{boxes.seen!r}"
    return boxes.seen[0], result


def _identifiers_in(shown: str, *data: str) -> List[str]:
    """The internal names in ``shown``, the data put into the text set aside."""
    for value in data:
        shown = shown.replace(value, "")
    return [hit.group(0) for rule in _IDENTIFIERS for hit in rule.finditer(shown)]


def _assert_no_identifier(notice: Any, *data: str) -> None:
    for shown in (notice.title, notice.text, *notice.buttons):
        assert _identifiers_in(shown, *data) == [], f"in {shown!r}"


# --------------------------------------------------------------------------- #
# Controls                                                                     #
# --------------------------------------------------------------------------- #


def test_the_strings_examined_are_thirty_one_and_the_places_twenty_three():
    """REQ-PSI-NFR-002: thirteen notice strings and eighteen titles per language."""
    assert set(_TITLE_CONTEXT) == {place for place, *_ in titles._PLACES}
    assert len(titles._PLACES) == 23
    assert len(set(_NOTICE_KEYS)) == 13
    assert len(set(_TITLE_KEYS)) == 18
    assert len(set(_NOTICE_KEYS) | set(_TITLE_KEYS)) == 31
    assert set(LANGUAGES) == set(_PLURAL_FORMS) and len(LANGUAGES) == 7


@pytest.mark.parametrize(
    "shown",
    [
        "%1 fehlt",
        "Se guardaron %n grupos",
        "Integrity_Notices",
        "ProjectSaveCheckError",
        "REQ-X",
    ],
)
def test_the_identifier_check_rejects_a_planted_name(shown: str):
    """REQ-PSI-NFR-002: control for the check that no internal name is shown."""
    assert _identifiers_in(shown)
    assert _identifiers_in("Die Datei art.pixproj", "art.pixproj") == []


@pytest.mark.parametrize("code", LANGUAGES)
def test_every_entry_is_finished_and_compiled(code: str):
    """REQ-PSI-NFR-002: all thirty-one entries are finished and not left English."""
    entries = _ts_entries(code)
    problems: List[str] = []
    for key in (*_NOTICE_KEYS, *_TITLE_KEYS):
        found = entries.get(key, [])
        if len(found) != 1:
            problems.append(f"{key}: {len(found)} entries")
            continue
        translation = found[0].find("translation")
        state: Optional[str] = (
            "missing" if translation is None else translation.get("type")
        )
        if state is not None:
            problems.append(f"{key}: {state}")
        forms = _forms(found[0])
        wanted = _PLURAL_FORMS[code] if key == _MASK_TEXT else 1
        if len(forms) != wanted or not all(forms):
            problems.append(
                f"{key}: {len(forms)} forms, filled {list(map(bool, forms))}"
            )
        if key[1] in forms:
            problems.append(f"{key}: equal to the English source")
    assert problems == [], f"{code}: " + "; ".join(problems)

    catalogue = _Compiled(code)
    for key in (*_NOTICE_KEYS, *_TITLE_KEYS):
        catalogue.text(key, 1 if key == _MASK_TEXT else -1)


# --------------------------------------------------------------------------- #
# The notices and the prompt                                                   #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("code", LANGUAGES)
def test_the_save_failure_notice(
    code: str, qtbot, boxes, switch, parent_widget: QWidget, theme: str
):
    """REQ-PSI-NFR-002: title, frame and reason, with the file's name."""
    catalogue = switch(code)
    frame = catalogue.text(_COULD_NOT_SAVE)
    expected = frame.replace("%2", catalogue.text(_REFUSED)).replace("%1", _FILE)

    notice, _ = _show(
        qtbot,
        boxes,
        theme,
        lambda: integrity_notices.show_save_failed(
            parent_widget, _FILE, ProjectSaveCheckError(_DETAIL)
        ),
    )

    assert (notice.title, notice.text) == (catalogue.text(_SAVE_FAILED), expected)
    _assert_no_identifier(notice, _FILE)


@pytest.mark.parametrize("code", LANGUAGES)
def test_the_last_layer_notice(
    code: str, qtbot, boxes, switch, parent_widget: QWidget, theme: str
):
    """REQ-PSI-UI-004: the refused change is explained in the language."""
    catalogue = switch(code)

    notice, _ = _show(
        qtbot,
        boxes,
        theme,
        lambda: integrity_notices.show_last_leaf_refused(parent_widget),
    )

    assert (notice.title, notice.text) == (
        catalogue.text(_LAST_LAYER_TITLE),
        catalogue.text(_LAST_LAYER_TEXT),
    )
    _assert_no_identifier(notice)


@pytest.mark.parametrize("code", LANGUAGES)
def test_the_replace_prompt(
    code: str, qtbot, boxes, switch, parent_widget: QWidget, theme: str
):
    """REQ-PSI-NFR-002: title, question and "Replace" button; Cancel is the default."""
    catalogue = switch(code)
    question = catalogue.text(_REPLACE_TEXT).replace("%1", _FILE)
    replace = catalogue.text(_REPLACE_BUTTON).replace("&", "")

    notice, replaced = _show(
        qtbot,
        boxes,
        theme,
        lambda: integrity_notices.ask_replace_file(parent_widget, _FILE),
    )

    assert (notice.title, notice.text) == (catalogue.text(_REPLACE_TITLE), question)
    assert len(notice.buttons) == 2 and replace in notice.buttons, notice.buttons
    assert notice.default is not None and notice.default != replace
    assert replaced is False
    _assert_no_identifier(notice, _FILE)


@pytest.mark.parametrize("code", LANGUAGES)
def test_the_tiled_import_over_the_layer_limit(
    code: str,
    qtbot,
    boxes,
    switch,
    monkeypatch,
    parent_widget: QWidget,
    theme: str,
    tmp_path: Path,
):
    """REQ-PSI-UI-004, REQ-PSI-UI-007: the failure names both numbers."""
    count = MAX_TILEMAP_LAYERS + 1
    source = refusals._tiled_map(tmp_path / "too-many.tmj", count)
    refusals._choose_for_opening(monkeypatch, source)
    catalogue = switch(code)
    reason = (
        catalogue.text(_TOO_MANY_LAYERS)
        .replace("%1", str(count))
        .replace("%2", str(MAX_TILEMAP_LAYERS))
    )
    lead, _, tail = catalogue.text(
        ("tilemap_io", "Could not import the map: %1")
    ).partition("%1")

    notice, imported = _show(
        qtbot,
        boxes,
        theme,
        lambda: tilemap_io_actions.import_tilemap_dialog(parent_widget),
    )

    assert imported is None
    assert notice.title == catalogue.text(("tilemap_io", "Import Failed"))
    after = [tail.strip()] if tail.strip() else []
    assert notice.text.split("\n") == [lead.rstrip(), reason, *after]
    _assert_no_identifier(notice)


@pytest.mark.parametrize("count", [1, 2], ids=["one-group", "two-groups"])
@pytest.mark.parametrize("code", LANGUAGES)
def test_the_group_mask_notice_takes_the_plural_form_of_the_number(
    code: str,
    count: int,
    qtbot,
    boxes,
    switch,
    record_property,
    parent_widget: QWidget,
    theme: str,
):
    """REQ-PSI-NFR-002: one group and two, each in the language's form for it."""
    catalogue = switch(code)
    names = list(_GROUPS[:count])
    (entry,) = _ts_entries(code)[_MASK_TEXT]
    forms = _forms(entry)
    index = _FORM_OF[code][count]
    sentence = catalogue.text(_MASK_TEXT, count)
    assert len(forms) == _PLURAL_FORMS[code]
    assert sentence == forms[index], f"{code}: {count} took another form: {sentence!r}"
    if len(forms) > 1:
        assert catalogue.text(_MASK_TEXT, 1) != catalogue.text(_MASK_TEXT, 2)

    notice, _ = _show(
        qtbot,
        boxes,
        theme,
        lambda: integrity_notices.show_group_masks_removed(parent_widget, names),
    )

    record_property("plural_form", f"{index + 1} of {len(forms)}")
    record_property("shown_text", notice.text)
    assert (notice.title, notice.text) == (
        catalogue.text(_MASK_TITLE),
        sentence.replace("%n", str(count)).replace("%1", "\n".join(names)),
    )
    _assert_no_identifier(notice, *names)


@pytest.mark.parametrize("code", LANGUAGES)
def test_the_file_saved_again_message(
    code: str, qtbot, boxes, switch, parent_widget: QWidget, theme: str
):
    """REQ-PSI-UI-011: the message and its title, with the file's name."""
    catalogue = switch(code)
    expected = catalogue.text(_AGAIN_TEXT).replace("%1", _FILE)

    notice, _ = _show(
        qtbot,
        boxes,
        theme,
        lambda: integrity_notices.show_file_saved_again(parent_widget, _FILE),
    )

    assert (notice.title, notice.text) == (catalogue.text(_AGAIN_TITLE), expected)
    _assert_no_identifier(notice, _FILE)


# --------------------------------------------------------------------------- #
# The eighteen titles at their twenty-three places                             #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("code", LANGUAGES)
def test_the_message_titles(
    code: str,
    qtbot,
    boxes,
    switch,
    monkeypatch,
    parent_widget: QWidget,
    make_document,
    theme: str,
    tmp_path: Path,
):
    """REQ-PSI-UI-007, REQ-PSI-NFR-002: every place shows the language's title."""
    catalogue = switch(code)
    boxes.respond = _answer_in(theme)
    problems: List[str] = []
    examined: List[str] = []
    for place, driver, _kind, source in titles._PLACES:
        expected = catalogue.text((_TITLE_CONTEXT[place], source))
        folder = tmp_path / place
        folder.mkdir()
        start = len(boxes.seen)
        with monkeypatch.context() as patch, qtbot.capture_exceptions() as caught:
            driver(
                titles._Context(
                    qtbot, patch, folder, parent_widget, make_document, keep=[]
                )
            )
        assert caught == [], place
        shown = boxes.seen[start:]
        if len(shown) != 1:
            problems.append(f"{place}: {len(shown)} boxes")
            continue
        examined.append(place)
        if shown[0].title != expected:
            problems.append(
                f"{place}: shows {shown[0].title!r}, the catalogue has {expected!r}"
            )
        if _identifiers_in(shown[0].title):
            problems.append(f"{place}: an internal name in {shown[0].title!r}")

    assert boxes.failures == []
    assert problems == [], f"{code}: " + "; ".join(problems)
    assert examined == [place for place, *_ in titles._PLACES]
