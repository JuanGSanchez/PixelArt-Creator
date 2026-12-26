"""The notice shown when a project cannot be opened, word for word.

A project file that cannot be opened is reported to the user in a message box.
What that box says is fixed, and it is the same whichever way the file reaches
the window:

* a file dropped on the window, and
* the File > Open action.

In English the box is titled exactly ``Open Failed``. Its text is ``Could not
open <name>:`` (the file's name with its extension and without its folder), a
line break, and the sentence for the kind of failure alone on the second line.
Nothing else is in the text. A dropped image or palette that cannot be imported
keeps its own notice, ``Import Failed`` / ``Could not import <name>:``; the kind
of file decides which of the two is shown, not the cause of the failure.

In each of the seven other languages (es, de, fr, ja, ko, ru, zh_CN) the same
box shows that language's translation of the title and of the text, with the
file's name and that language's failure sentence in place, the sentence alone on
its line. Every expected string is read from the language's compiled catalogue
(the ``.qm`` file the application itself loads), never written into this module.
A catalogue entry that is missing, left unfinished or still equal to its English
source is a failure of its own, named as such, and is shown to be one by planting
it in a scratch copy of a catalogue; no shipped catalogue is touched.

Each test below states one situation and what the user is shown in it. They run
headless, in the light and in the dark theme (the suite's autouse ``theme``
fixture). Every message box is replaced by a recorder, so nothing modal can
block the run. The files are written under pytest's ``tmp_path``; no file of the
user's own is touched.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, cast

import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QTranslator, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

import pixelart_creator
from pixelart_creator.data import project_io as pio
from pixelart_creator.logic.document import Document, Layer
from pixelart_creator.ui.i18n import LanguageManager
from pixelart_creator.ui.main_window import Main_Window

#: The one failure sentence a project that is not valid JSON is reported with.
_INVALID_VALUE_SENTENCE = "A value was not valid for this operation."

_OPEN_FAILED = "Open Failed"
_IMPORT_FAILED = "Import Failed"

_BROKEN_PROJECT = "broken.pixproj"
_BROKEN_IMAGE = "broken.png"
_BROKEN_PALETTE = "broken.gpl"

_RED = (200, 10, 10, 255)


# --------------------------------------------------------------------------- #
# Building the files                                                          #
# --------------------------------------------------------------------------- #


def _write_broken_project(directory: Path) -> Path:
    """A project file whose content is not valid JSON."""
    path = directory / _BROKEN_PROJECT
    path.write_text("{ not valid json", encoding="utf-8")
    return path


def _write_broken_image(directory: Path) -> Path:
    """An image file that is not a decodable image."""
    path = directory / _BROKEN_IMAGE
    path.write_bytes(b"\x89PNG\r\n\x1a\n not a real png \x00\x01\x02")
    return path


def _write_broken_palette(directory: Path) -> Path:
    """A palette file that is not a palette."""
    path = directory / _BROKEN_PALETTE
    path.write_text("NOT A GIMP PALETTE\ngarbage row\n", encoding="utf-8")
    return path


# --------------------------------------------------------------------------- #
# Recording what the user is shown                                            #
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class _Notice:
    """One error box: its window title and its whole text."""

    title: str
    text: str


@pytest.fixture
def notices(monkeypatch) -> List[_Notice]:
    """Replace every message box the window can raise by a recorder.

    Returns the boxes that report a problem (warning and critical), in the order
    they were raised. Nothing modal is left to block the run: the static helpers
    return at once, and a box built as an object has its ``exec`` answered
    immediately.
    """
    problems: List[_Notice] = []

    def _static(is_problem: bool) -> Any:
        def _call(parent, title, text, *args, **kwargs):
            if is_problem:
                problems.append(_Notice(title, text))
            return QMessageBox.StandardButton.Ok

        return staticmethod(_call)

    monkeypatch.setattr(QMessageBox, "warning", _static(True))
    monkeypatch.setattr(QMessageBox, "critical", _static(True))
    monkeypatch.setattr(QMessageBox, "information", _static(False))

    def _question(parent, title, text, *args, **kwargs):
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", staticmethod(_question))

    def _exec(self: QMessageBox) -> int:
        if self.icon() in (QMessageBox.Icon.Warning, QMessageBox.Icon.Critical):
            problems.append(_Notice(self.windowTitle(), self.text()))
        return int(QMessageBox.StandardButton.Cancel)

    monkeypatch.setattr(QMessageBox, "exec", _exec)
    return problems


# --------------------------------------------------------------------------- #
# Driving the window                                                          #
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class _WindowState:
    """What the open document looks like to a user, taken at one moment."""

    tab_titles: Tuple[str, ...]
    current_tab: int
    document: Document
    saved_form: str
    undo_stack_clean: bool


def _state_of(window: Main_Window) -> _WindowState:
    tab = window.active_tab()
    document = window.active_document()
    assert tab is not None and document is not None
    tabs = window._tab_widget
    return _WindowState(
        tab_titles=tuple(tabs.tabText(index) for index in range(tabs.count())),
        current_tab=tabs.currentIndex(),
        document=document,
        saved_form=json.dumps(pio.serialize(document), sort_keys=True),
        undo_stack_clean=tab.stack.isClean(),
    )


@pytest.fixture
def window(qtbot, english_on_a_spanish_system) -> Main_Window:
    """A fresh window, in English, whose one open document is not the blank default.

    A rectangle is painted straight onto the buffer, so the undo stack stays
    clean: the open document has no unsaved changes, and opening a project over
    it never raises the unsaved changes prompt, which would be a box of its own.
    """
    main_window = Main_Window()
    qtbot.addWidget(main_window)
    document = main_window.active_document()
    assert document is not None
    cast(Layer, document.frames[0].layers[0]).buffer.fill_rect(0, 0, 3, 3, _RED)
    return main_window


def _drop_on(window: Main_Window, paths: List[Path]) -> None:
    """Deliver a file-URL drop of ``paths`` to the window, as the system would.

    The mime data is held in a local for the whole call: the drop event only
    borrows it, so a dropped reference would leave the handler a dangling object.
    """
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
    event = QDropEvent(
        QPointF(10, 10),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    window.dropEvent(event)
    del event


def _choose_with_file_open(window: Main_Window, monkeypatch, path: Path) -> None:
    """Choose ``path`` in the File > Open dialog, as if the user had picked it."""
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *args, **kwargs: (str(path), "")),
    )
    window._open_action.trigger()


def _run(
    qtbot, notices: List[_Notice], action: Callable[[], None]
) -> Tuple[List[_Notice], List[BaseException]]:
    """Run ``action`` and return the notices it raised and the errors that escaped.

    A box shown without ``exec`` (shown or opened) is still on screen, so those
    are collected too. An error that leaves the handler is not a notice: it is
    returned apart, so a failing assertion can say what happened instead.
    """
    start = len(notices)
    escaped: List[BaseException] = []
    with qtbot.capture_exceptions() as caught:
        try:
            action()
        except Exception as exc:  # reported by the caller's assertion message
            escaped.append(exc)
    escaped.extend(value for _kind, value, _trace in caught)
    shown = list(notices[start:])
    for top in QApplication.topLevelWidgets():
        if isinstance(top, QMessageBox) and top.isVisible():
            shown.append(_Notice(top.windowTitle(), top.text()))
    return shown, escaped


def _expected_open_failed_text() -> str:
    return f"Could not open {_BROKEN_PROJECT}:\n{_INVALID_VALUE_SENTENCE}"


def _describe(shown: List[_Notice], escaped: List[BaseException]) -> str:
    return f"notices shown: {shown!r}; errors that left the handler: {escaped!r}"


# --------------------------------------------------------------------------- #
# The tests                                                                   #
# --------------------------------------------------------------------------- #


def test_the_broken_project_is_unreadable_and_the_recorder_sees_a_notice(
    qtbot, window: Main_Window, notices: List[_Notice], tmp_path: Path
):
    """Control: the file the other tests open is really unreadable, and a box is seen.

    If the project loaded, the other tests would be opening a file that is not
    broken. If the recorder saw nothing for a broken image, an empty list in the
    other tests would prove nothing about the product.
    """
    with pytest.raises(pio.ProjectIOError):
        pio.load_project(_write_broken_project(tmp_path))

    image = _write_broken_image(tmp_path)
    shown, escaped = _run(qtbot, notices, lambda: _drop_on(window, [image]))
    assert [notice.title for notice in shown] == [_IMPORT_FAILED], _describe(
        shown, escaped
    )


def test_a_dropped_project_that_cannot_be_opened_says_open_failed(
    qtbot, window: Main_Window, notices: List[_Notice], tmp_path: Path
):
    """Drop a project that is not valid JSON: one "Open Failed" box, no change."""
    path = _write_broken_project(tmp_path)
    before = _state_of(window)

    shown, escaped = _run(qtbot, notices, lambda: _drop_on(window, [path]))

    assert len(shown) == 1, f"expected exactly one notice; {_describe(shown, escaped)}"
    assert shown[0].title == _OPEN_FAILED
    assert shown[0].text == _expected_open_failed_text()
    assert not escaped, f"an error left the drop handler: {escaped!r}"
    assert _state_of(window) == before, "the failed drop changed the window"


def test_a_dropped_image_and_palette_keep_import_failed_beside_a_failed_project(
    qtbot, window: Main_Window, notices: List[_Notice], tmp_path: Path
):
    """Drop a broken image, palette and project together, in that order.

    Three boxes follow in that order. The image and the palette keep "Import
    Failed" / "Could not import <name>:"; only the project is "Open Failed" /
    "Could not open <name>:". The failure sentence of each is alone on the second
    line.
    """
    image = _write_broken_image(tmp_path)
    palette = _write_broken_palette(tmp_path)
    project = _write_broken_project(tmp_path)
    before = _state_of(window)

    shown, escaped = _run(
        qtbot, notices, lambda: _drop_on(window, [image, palette, project])
    )

    assert len(shown) == 3, f"expected three notices; {_describe(shown, escaped)}"
    assert [notice.title for notice in shown] == [
        _IMPORT_FAILED,
        _IMPORT_FAILED,
        _OPEN_FAILED,
    ]
    lines = [notice.text.split("\n") for notice in shown]
    assert [line[0] for line in lines] == [
        f"Could not import {_BROKEN_IMAGE}:",
        f"Could not import {_BROKEN_PALETTE}:",
        f"Could not open {_BROKEN_PROJECT}:",
    ]
    # Each file is a bad value for its importer, so each is reported with the same
    # sentence, alone on the line after the lead-in.
    assert all(line[1:] == [_INVALID_VALUE_SENTENCE] for line in lines), (
        "each text must be the lead-in line and the failure sentence alone on "
        f"a second line: {[notice.text for notice in shown]!r}"
    )
    assert not escaped, f"an error left the drop handler: {escaped!r}"
    assert _state_of(window) == before, "the failed drop changed the window"


def test_file_open_of_a_project_that_cannot_be_opened_says_open_failed(
    qtbot, window: Main_Window, notices: List[_Notice], monkeypatch, tmp_path: Path
):
    """Choose a project that is not valid JSON with File > Open: "Open Failed"."""
    path = _write_broken_project(tmp_path)
    before = _state_of(window)

    shown, escaped = _run(
        qtbot, notices, lambda: _choose_with_file_open(window, monkeypatch, path)
    )

    assert len(shown) == 1, f"expected exactly one notice; {_describe(shown, escaped)}"
    assert shown[0].title == _OPEN_FAILED
    assert shown[0].text == _expected_open_failed_text()
    assert not escaped, f"an error left the File > Open handler: {escaped!r}"
    assert _state_of(window) == before, "the failed open changed the window"


def test_file_open_and_a_drop_show_the_same_notice_in_english(
    qtbot, window: Main_Window, notices: List[_Notice], monkeypatch, tmp_path: Path
):
    """The same unreadable project, by File > Open and by a drop, is reported alike."""
    path = _write_broken_project(tmp_path)

    opened, open_escaped = _run(
        qtbot, notices, lambda: _choose_with_file_open(window, monkeypatch, path)
    )
    dropped, drop_escaped = _run(qtbot, notices, lambda: _drop_on(window, [path]))

    assert opened == dropped, (
        f"File > Open: {_describe(opened, open_escaped)}; "
        f"drop: {_describe(dropped, drop_escaped)}"
    )
    assert opened == [_Notice(_OPEN_FAILED, _expected_open_failed_text())]


# --------------------------------------------------------------------------- #
# The seven other languages                                                   #
# --------------------------------------------------------------------------- #

#: The languages the notice is examined in, besides English.
_LANGUAGES: Tuple[str, ...] = ("es", "de", "fr", "ja", "ko", "ru", "zh_CN")

_CATALOGUES = Path(pixelart_creator.__file__).parent / "i18n"

#: Where the message box's two strings and the failure sentence are translated.
_WINDOW_CONTEXT = "Main_Window"
_SENTENCE_CONTEXT = "Failure_Messages"
_LEAD_IN = "Could not open %1:\n%2"

#: The two ways a project reaches the window.
_WAYS = ("drop", "file open")


@dataclass(frozen=True)
class _Expected:
    """What a language's catalogue says the notice must show."""

    title: str
    text: str
    sentence: str


def _compiled_catalogue(directory: Path, code: str) -> QTranslator:
    """Load ``pixelart_<code>.qm`` from ``directory``, as the application does."""
    translator = QTranslator()
    assert translator.load(
        f"pixelart_{code}", str(directory)
    ), f"pixelart_{code}.qm did not load from {directory}"
    return translator


def _expectation(
    translator: QTranslator, code: str
) -> Tuple[Optional[_Expected], List[str]]:
    """Read the notice's strings from a compiled catalogue and judge them.

    A string the catalogue does not translate (an unfinished entry is left out of
    the compiled file) and a string still equal to its English source are each a
    finding of their own, so a language that was not translated cannot pass by
    showing English. The expected text has the file's name and the failure
    sentence in place, and the sentence must come out alone on its line.
    """
    wanted = {
        "title": (_WINDOW_CONTEXT, _OPEN_FAILED),
        "lead-in": (_WINDOW_CONTEXT, _LEAD_IN),
        "sentence": (_SENTENCE_CONTEXT, _INVALID_VALUE_SENTENCE),
    }
    read: Dict[str, str] = {}
    findings: List[str] = []
    for label, (context, source) in wanted.items():
        translated: str = translator.translate(context, source) or ""
        read[label] = translated
        if not translated:
            findings.append(
                f"[{code}] the {label} {source!r} is not translated in the "
                "compiled catalogue (an unfinished or missing entry)"
            )
        elif translated == source:
            findings.append(
                f"[{code}] the {label} {source!r} is equal to its English source "
                "in the compiled catalogue"
            )
    if findings:
        return None, findings
    text = (
        read["lead-in"].replace("%1", _BROKEN_PROJECT).replace("%2", read["sentence"])
    )
    lines = text.split("\n")
    if len(lines) < 2 or lines[-1] != read["sentence"] or _BROKEN_PROJECT not in text:
        return None, [
            f"[{code}] the lead-in {read['lead-in']!r} does not put the sentence "
            f"alone on its own line with the file's name before it: {text!r}"
        ]
    return _Expected(read["title"], text, read["sentence"]), []


def _open_the_broken_project(
    qtbot,
    notices: List[_Notice],
    window: Main_Window,
    monkeypatch,
    directory: Path,
    way: str,
) -> Tuple[List[_Notice], List[BaseException]]:
    """Open the unreadable project by ``way`` and return what the user was shown."""
    path = _write_broken_project(directory)
    if way == "drop":
        return _run(qtbot, notices, lambda: _drop_on(window, [path]))
    return _run(
        qtbot, notices, lambda: _choose_with_file_open(window, monkeypatch, path)
    )


def _examine(
    qtbot,
    notices: List[_Notice],
    window: Main_Window,
    monkeypatch,
    directory: Path,
    code: str,
    way: str,
    catalogues: Path,
) -> Tuple[List[str], List[_Notice]]:
    """Open the broken project by ``way`` in ``code`` and judge what is shown.

    The language must already be installed. Returns the findings (each naming the
    language and the way) and the notices shown. The expected strings come from
    the compiled catalogue in ``catalogues``.
    """
    expected, findings = _expectation(_compiled_catalogue(catalogues, code), code)
    before = _state_of(window)
    shown, escaped = _open_the_broken_project(
        qtbot, notices, window, monkeypatch, directory, way
    )
    if expected is not None:
        who = f"[{code}] {way}"
        if len(shown) != 1:
            findings.append(
                f"{who}: expected exactly one notice; {_describe(shown, escaped)}"
            )
        else:
            if shown[0].title != expected.title:
                findings.append(
                    f"{who}: title {shown[0].title!r}, the catalogue has "
                    f"{expected.title!r}"
                )
            if shown[0].text != expected.text:
                findings.append(
                    f"{who}: text {shown[0].text!r}, the catalogue has "
                    f"{expected.text!r}"
                )
            if shown[0].text.split("\n")[-1] != expected.sentence:
                findings.append(
                    f"{who}: the sentence {expected.sentence!r} is not alone on the "
                    f"last line of {shown[0].text!r}"
                )
        if escaped:
            findings.append(f"{who}: an error left the handler: {escaped!r}")
    if _state_of(window) != before:
        findings.append(f"[{code}] {way}: the failed open changed the window")
    return findings, shown


@pytest.mark.parametrize("code", _LANGUAGES)
def test_a_dropped_project_that_cannot_be_opened_is_reported_in_each_language(
    code: str,
    qtbot,
    window: Main_Window,
    english_on_a_spanish_system: LanguageManager,
    notices: List[_Notice],
    monkeypatch,
    tmp_path: Path,
):
    """Drop the broken project with the interface in each language: its own notice."""
    assert english_on_a_spanish_system.set_language(code) is True, f"{code} not loaded"
    findings, _shown = _examine(
        qtbot, notices, window, monkeypatch, tmp_path, code, "drop", _CATALOGUES
    )
    assert not findings, "\n".join(findings)


@pytest.mark.parametrize("code", _LANGUAGES)
def test_file_open_of_a_project_that_cannot_be_opened_is_reported_in_each_language(
    code: str,
    qtbot,
    window: Main_Window,
    english_on_a_spanish_system: LanguageManager,
    notices: List[_Notice],
    monkeypatch,
    tmp_path: Path,
):
    """Choose the broken project in File > Open with the interface in each language."""
    assert english_on_a_spanish_system.set_language(code) is True, f"{code} not loaded"
    findings, _shown = _examine(
        qtbot, notices, window, monkeypatch, tmp_path, code, "file open", _CATALOGUES
    )
    assert not findings, "\n".join(findings)


@pytest.mark.parametrize("code", _LANGUAGES)
def test_file_open_and_a_drop_show_the_same_notice_in_each_language(
    code: str,
    qtbot,
    window: Main_Window,
    english_on_a_spanish_system: LanguageManager,
    notices: List[_Notice],
    monkeypatch,
    tmp_path: Path,
):
    """The same unreadable project, opened both ways, is reported identically."""
    assert english_on_a_spanish_system.set_language(code) is True, f"{code} not loaded"
    dropped, drop_escaped = _open_the_broken_project(
        qtbot, notices, window, monkeypatch, tmp_path, "drop"
    )
    opened, open_escaped = _open_the_broken_project(
        qtbot, notices, window, monkeypatch, tmp_path, "file open"
    )
    assert len(dropped) == 1 and not drop_escaped, _describe(dropped, drop_escaped)
    assert dropped == opened, (
        f"[{code}] drop: {_describe(dropped, drop_escaped)}; "
        f"File > Open: {_describe(opened, open_escaped)}"
    )


def test_the_languages_examined_are_the_shipped_languages_besides_english():
    """Control: a language that is shipped is never left out of the examination."""
    shipped = {
        path.stem.removeprefix("pixelart_")
        for path in _CATALOGUES.glob("pixelart_*.qm")
    }
    assert sorted(shipped - {"en"}) == sorted(_LANGUAGES)


# -- the examination fails on a catalogue that was not translated ------------ #


def _lrelease() -> str:
    """Return the path of Qt's catalogue compiler, or fail naming where it looked."""
    found = shutil.which("pyside6-lrelease")
    if found:
        return found
    import PySide6

    folder = Path(PySide6.__file__).resolve().parent
    for candidate in (
        folder / "lrelease.exe",
        folder / "lrelease",
        folder / "Qt" / "libexec" / "lrelease",
    ):
        if candidate.is_file():
            return str(candidate)
    raise AssertionError(
        f"pyside6-lrelease is not on PATH and PySide6 ships none in {folder}: "
        "the scratch catalogue cannot be compiled"
    )


def _scratch_catalogue(directory: Path, code: str, label: str, mode: str) -> Path:
    """Copy a language's ``.ts`` into ``directory``, spoil one entry, and compile it.

    ``label`` is ``title`` or ``lead-in``; ``mode`` is ``unfinished`` (the entry
    is left unfinished, so the compiled file leaves it out), ``english`` (its
    translation is its English source) or ``intact`` (nothing is spoiled).

    The entry spoiled is the one the message box uses: the one with the wanted
    source in the window's context, and there must be exactly one there. The
    same source may stand under other contexts too; those entries are left as
    they are. Outside the one entry the scratch ``.ts`` is byte for byte the
    shipped one, which is checked on the file as written. The shipped catalogue
    is only read.
    """
    directory.mkdir(parents=True)
    shipped = (_CATALOGUES / f"pixelart_{code}.ts").read_bytes()
    text = shipped.decode("utf-8")
    # The shipped bytes before and after what is replaced, and the replacement.
    head, replacement, tail = shipped, b"", b""
    if mode != "intact":
        source = {"title": _OPEN_FAILED, "lead-in": _LEAD_IN}[label]
        context = re.compile(
            r"<context>\s*<name>" + re.escape(_WINDOW_CONTEXT) + r"</name>"
            r".*?</context>",
            re.DOTALL,
        )
        entry = re.compile(
            r"(<source>" + re.escape(source) + r"</source>\s*)"
            r"<translation[^>]*>.*?</translation>",
            re.DOTALL,
        )
        found = [
            (block.start() + match.start(), block.start() + match.end(), match[1])
            for block in context.finditer(text)
            for match in entry.finditer(block[0])
        ]
        assert len(found) == 1, (
            f"{len(found)} entries of {source!r} in the context {_WINDOW_CONTEXT} "
            f"of pixelart_{code}.ts"
        )
        start, end, kept = found[0]
        assert "</message>" not in text[start:end], "the match runs past its entry"
        spoiled = (
            '<translation type="unfinished"></translation>'
            if mode == "unfinished"
            else f"<translation>{source}</translation>"
        )
        head = text[:start].encode("utf-8")
        replacement = (kept + spoiled).encode("utf-8")
        tail = text[end:].encode("utf-8")
        text = text[:start] + kept + spoiled + text[end:]
    ts = directory / f"pixelart_{code}.ts"
    ts.write_bytes(text.encode("utf-8"))
    assert (
        ts.read_bytes() == head + replacement + tail
    ), f"the scratch pixelart_{code}.ts differs from the shipped one elsewhere"
    done = subprocess.run(
        [_lrelease(), str(ts), "-qm", str(directory / f"pixelart_{code}.qm")],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert (
        directory / f"pixelart_{code}.qm"
    ).is_file(), f"lrelease exited {done.returncode}: {done.stdout}{done.stderr}"
    return directory


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("way", _WAYS)
@pytest.mark.parametrize(
    ("label", "mode"),
    [
        ("title", "unfinished"),
        ("lead-in", "unfinished"),
        ("title", "english"),
        ("lead-in", "english"),
    ],
)
def test_a_catalogue_entry_left_unfinished_or_in_english_fails_the_examination(
    label: str,
    mode: str,
    way: str,
    qtbot,
    qapp,
    window: Main_Window,
    notices: List[_Notice],
    monkeypatch,
    tmp_path: Path,
):
    """Plant the fault in a scratch copy of the German catalogue: it is named.

    The application is switched to the scratch catalogue, so the user is shown
    English where the entry is spoiled: the fault is real in what is shown, not
    only in the file. The examination, which is the one the language tests run,
    reports the entry (and only that entry) by what is wrong with it. The shipped
    catalogue is read-only here: its two files are unchanged afterwards.
    """
    shipped = [_CATALOGUES / "pixelart_de.ts", _CATALOGUES / "pixelart_de.qm"]
    before = [_digest(path) for path in shipped]
    scratch = _scratch_catalogue(tmp_path / "scratch", "de", label, mode)
    manager = LanguageManager(qapp, translations_dir=scratch)
    try:
        assert manager.set_language("de") is True
        findings, shown = _examine(
            qtbot, notices, window, monkeypatch, tmp_path, "de", way, scratch
        )
    finally:
        manager.set_language("en")
    source = _OPEN_FAILED if label == "title" else _LEAD_IN
    wording = "is not translated" if mode == "unfinished" else "is equal to its English"
    assert len(findings) == 1, f"expected one finding, got {findings!r}"
    assert f"the {label} {source!r}" in findings[0] and wording in findings[0], findings
    assert len(shown) == 1, f"expected exactly one notice; {shown!r}"
    english_part = shown[0].title if label == "title" else shown[0].text.split("\n")[0]
    english_source = (
        _OPEN_FAILED if label == "title" else f"Could not open {_BROKEN_PROJECT}:"
    )
    assert (
        english_part == english_source
    ), f"the user was not shown the English fallback: {shown!r}"
    assert [_digest(path) for path in shipped] == before, "a shipped catalogue changed"


@pytest.mark.parametrize("way", _WAYS)
def test_an_unspoiled_scratch_copy_of_a_catalogue_passes_the_examination(
    way: str,
    qtbot,
    qapp,
    window: Main_Window,
    notices: List[_Notice],
    monkeypatch,
    tmp_path: Path,
):
    """Control: the scratch route itself is sound, so the faults above are the plant."""
    scratch = _scratch_catalogue(tmp_path / "scratch", "de", "title", "intact")
    manager = LanguageManager(qapp, translations_dir=scratch)
    try:
        assert manager.set_language("de") is True
        findings, shown = _examine(
            qtbot, notices, window, monkeypatch, tmp_path, "de", way, scratch
        )
    finally:
        manager.set_language("en")
    assert not findings, "\n".join(findings)
    assert len(shown) == 1 and shown[0].title != _OPEN_FAILED
