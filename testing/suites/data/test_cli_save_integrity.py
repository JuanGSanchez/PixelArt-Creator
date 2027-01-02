"""Tests for how the command-line tools report a failed save and a damaged input.

Runs ``pixelart_creator.data.automation_cli.main``,
``pixelart_creator.data.assistant_cli.main`` and
``pixelart_creator.data.export_cli.main`` in process. A failed save by the
automation or the assistant tool prints one line naming the output and the
reason, with no traceback, and exits 1. A group whose mask is removed on opening
is named once on the error stream by all three tools. The assistant is driven by
the fake adapter (no network, no keyring). All files live under ``tmp_path``. No
Qt import.
"""

from __future__ import annotations

import builtins
import errno
import io
import json
import os
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pixelart_creator.data import assistant_cli, automation_cli, export_cli
from pixelart_creator.data.llm.fake_adapter import FakeLLMAdapter
from pixelart_creator.data.macro_io import save_macro
from pixelart_creator.data.project_io import load_project, save_project, serialize
from pixelart_creator.logic.assistant import AssistantReply
from pixelart_creator.logic.document import Document, LayerGroup
from pixelart_creator.logic.macro import record
from pixelart_creator.logic.pixel_buffer import PixelBuffer

PREVIOUS_SIZE = 452

REFUSED_SENTENCE = (
    "The project could not be opened again in its current state, so it was not saved."
)
ONE_MASK_LINE = "The mask of this group did not match the canvas size and was removed:"
TWO_MASKS_LINE = (
    "The masks of these 2 groups did not match the canvas size and were removed:"
)

TOOLS = ("automation", "assistant")
PROGRAM = {"automation": "pixelart-run", "assistant": "pixelart-assistant"}


# --------------------------------------------------------------------------- #
# helpers                                                                      #
# --------------------------------------------------------------------------- #


def _run(tool: str, source: Path, output, folder: Path, capsys):
    """Run one tool; return ``(exit status, error stream text)``.

    An exception escaping ``main`` is what the user sees as a traceback.
    """
    argv = ["--input", str(source), "--output", str(output)]
    try:
        if tool == "automation":
            macro = save_macro(record([]), folder / "job.pixmacro")
            capsys.readouterr()
            status = automation_cli.main(argv + ["--macro", str(macro)])
            return status, capsys.readouterr().err
        errors = io.StringIO()
        status = assistant_cli.main(
            argv + ["--prompt", "do it"],
            backend=FakeLLMAdapter([AssistantReply.final("ok")], configured=True),
            stdin=io.StringIO(""),
            stdout=io.StringIO(),
            stderr=errors,
        )
        return status, errors.getvalue()
    except Exception as exc:  # noqa: BLE001 - that it escaped is the failure
        pytest.fail(f"{tool} tool ended with a traceback: {type(exc).__name__}: {exc}")


def _input_file(folder: Path, name: str = "in.pixproj") -> Path:
    """A valid project padded (JSON whitespace) to ``PREVIOUS_SIZE`` bytes."""
    path = save_project(Document(4, 4), folder / name)
    data = path.read_bytes()
    assert len(data) <= PREVIOUS_SIZE
    path.write_bytes(data + b" " * (PREVIOUS_SIZE - len(data)))
    return path


class _HalfWriter:
    """A real, already truncated file that takes half of the data and then fails."""

    def __init__(self, handle, fired: list) -> None:
        self._handle = handle
        self._fired = fired

    def write(self, data):
        self._fired.append(True)
        self._handle.write(data[: len(data) // 2])
        self._handle.flush()
        raise OSError(errno.ENOSPC, "No space left on device")

    def __getattr__(self, name):
        return getattr(self._handle, name)

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self._handle.close()
        return False


def _make_project_writes_fail(monkeypatch) -> list:
    """Stop every write of the project file half way, and only of that file.

    The patch is installed when the tool starts saving (the tools' own macro
    fixture is written before it), by wrapping each tool's save function.
    """
    fired: list = []
    real_open = io.open
    real_os_write = os.write

    def failing_open(file, mode="r", *args, **kwargs):
        handle = real_open(file, mode, *args, **kwargs)
        if set(mode) & set("wxa+"):
            return _HalfWriter(handle, fired)
        return handle

    def failing_os_write(fd, data):
        if fd <= 2:
            return real_os_write(fd, data)
        fired.append(True)
        real_os_write(fd, bytes(data)[: len(data) // 2])
        raise OSError(errno.ENOSPC, "No space left on device")

    def wrap(real_save):
        def save_while_failing(*args, **kwargs):
            with monkeypatch.context() as patch:
                patch.setattr(io, "open", failing_open)
                patch.setattr(builtins, "open", failing_open)
                patch.setattr(os, "write", failing_os_write)
                return real_save(*args, **kwargs)

        return save_while_failing

    monkeypatch.setattr(
        automation_cli, "save_project", wrap(automation_cli.save_project)
    )
    # The assistant tool binds its saver as a keyword default.
    defaults = dict(assistant_cli.main.__kwdefaults__)
    defaults["save_document"] = wrap(defaults["save_document"])
    monkeypatch.setattr(assistant_cli.main, "__kwdefaults__", defaults)
    return fired


def _corrupt(document: Document) -> None:
    """Bring a project into a state the loader refuses, outside the commands."""
    document.frames[0].layers[0].buffer = PixelBuffer(2, 2)


def _make_tools_leave_a_refused_project(monkeypatch) -> None:
    real_replay = automation_cli.replay
    real_turn = assistant_cli.run_turn

    def replay(document, macro):
        real_replay(document, macro)
        _corrupt(document)

    def run_turn(document, *args, **kwargs):
        result = real_turn(document, *args, **kwargs)
        _corrupt(document)
        return result

    monkeypatch.setattr(automation_cli, "replay", replay)
    monkeypatch.setattr(assistant_cli, "run_turn", run_turn)


def _assert_one_line(tool: str, errors: str) -> str:
    assert "Traceback" not in errors, errors
    lines = errors.strip().splitlines()
    assert len(lines) == 1, errors
    assert lines[0].startswith(PROGRAM[tool] + ":"), errors
    return lines[0]


def _damaged_input(path: Path, *, nested: bool = False) -> Path:
    """A 4 x 3 project whose group masks still have the old 8 x 6 size."""
    doc = Document(4, 3)
    doc.add_layer("L1")
    doc.make_group_command([1], name="G2" if nested else "G").execute()
    if nested:
        doc.make_group_command([1], name="G1").execute()
    node = doc.frames[0].layers[1]
    while isinstance(node, LayerGroup):
        node.mask = PixelBuffer(8, 6)
        node = node.children[0]
    path.write_text(json.dumps(serialize(doc)), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- #
# a failed save                                                                #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("tool", TOOLS)
def test_write_failing_over_the_input_keeps_it_and_prints_one_line(
    tmp_path, monkeypatch, capsys, tool
):
    source = _input_file(tmp_path)
    before = source.read_bytes()
    fired = _make_project_writes_fail(monkeypatch)

    status, errors = _run(tool, source, source, tmp_path, capsys)

    assert fired, "the simulated failure was never reached"
    assert len(source.read_bytes()) == PREVIOUS_SIZE
    assert source.read_bytes() == before
    line = _assert_one_line(tool, errors)
    assert "in.pixproj" in line
    assert "No space left on device" in line
    assert status == 1


@pytest.mark.parametrize("tool", TOOLS)
def test_refused_save_writes_nothing_and_prints_the_reason(
    tmp_path, monkeypatch, capsys, tool
):
    source = _input_file(tmp_path)
    target = tmp_path / "out.pixproj"
    _make_tools_leave_a_refused_project(monkeypatch)

    status, errors = _run(tool, source, target, tmp_path, capsys)

    assert not target.exists(), "a project the loader refuses was written"
    line = _assert_one_line(tool, errors)
    assert "out.pixproj" in line
    assert REFUSED_SENTENCE in line
    assert status == 1


@pytest.mark.parametrize("tool", TOOLS)
def test_refused_save_leaves_an_existing_output_unchanged(
    tmp_path, monkeypatch, capsys, tool
):
    source = _input_file(tmp_path)
    target = _input_file(tmp_path, "out.pixproj")
    before = target.read_bytes()
    _make_tools_leave_a_refused_project(monkeypatch)

    status, _errors = _run(tool, source, target, tmp_path, capsys)

    assert target.read_bytes() == before
    assert status == 1


@pytest.mark.parametrize("tool", TOOLS)
def test_empty_output_path_prints_one_line(tmp_path, capsys, tool):
    source = _input_file(tmp_path)

    status, errors = _run(tool, source, "", tmp_path, capsys)

    _assert_one_line(tool, errors)
    assert status == 1


@pytest.mark.parametrize("tool", TOOLS)
def test_output_name_with_another_extension_gets_the_suffix_appended(
    tmp_path, capsys, tool
):
    source = _input_file(tmp_path)
    other = _input_file(tmp_path, "out.pixproj")
    before = other.read_bytes()

    status, _errors = _run(tool, source, tmp_path / "out.v2", tmp_path, capsys)

    assert status == 0
    assert other.read_bytes() == before
    load_project(tmp_path / "out.v2.pixproj")


# --------------------------------------------------------------------------- #
# a damaged input                                                              #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("tool", TOOLS)
@pytest.mark.parametrize(
    "nested, message",
    [
        (False, f"{ONE_MASK_LINE}\nG\n"),
        (True, f"{TWO_MASKS_LINE}\nG1\nG2\n"),
    ],
    ids=["one_group", "two_groups"],
)
def test_removed_group_masks_are_named_once_and_the_run_goes_on(
    tmp_path, capsys, tool, nested, message
):
    source = _damaged_input(tmp_path / "art.pixproj", nested=nested)
    target = tmp_path / "out.pixproj"

    status, errors = _run(tool, source, target, tmp_path, capsys)

    assert status == 0, errors
    assert "Traceback" not in errors
    assert errors.count(message) == 1, errors
    names: list = []
    opened = load_project(target, removed_group_masks=names)
    assert names == []
    group = opened.frames[0].layers[1]
    assert group.mask is None
    assert all(child.mask is None for child in group.children)


# --------------------------------------------------------------------------- #
# any failure of the save, and a removed mask before a failure                 #
# --------------------------------------------------------------------------- #


def _make_save_raise(monkeypatch, error: BaseException) -> None:
    """Make each tool's save call, and only that call, raise ``error``."""

    def failing_save(*args, **kwargs):
        raise error

    monkeypatch.setattr(automation_cli, "save_project", failing_save)
    defaults = dict(assistant_cli.main.__kwdefaults__)
    defaults["save_document"] = failing_save
    monkeypatch.setattr(assistant_cli.main, "__kwdefaults__", defaults)


@pytest.mark.parametrize("tool", TOOLS)
@pytest.mark.parametrize(
    "error_type", [RuntimeError, TypeError, KeyError, MemoryError, RecursionError]
)
def test_save_failing_for_any_reason_prints_one_line(
    tmp_path, monkeypatch, capsys, tool, error_type
):
    """REQ-PSI-CLI-001: "fails for any reason"."""
    source = _input_file(tmp_path)
    _make_save_raise(monkeypatch, error_type("the drive went away"))

    status, errors = _run(tool, source, tmp_path / "out.pixproj", tmp_path, capsys)

    line = _assert_one_line(tool, errors)
    assert "out.pixproj" in line
    assert "the drive went away" in line
    assert status == 1


@pytest.mark.parametrize("tool", TOOLS)
def test_save_failure_without_a_message_still_names_a_reason(
    tmp_path, monkeypatch, capsys, tool
):
    """REQ-PSI-CLI-001: with no text, the reason is the failure's class name."""
    source = _input_file(tmp_path)
    _make_save_raise(monkeypatch, MemoryError())

    status, errors = _run(tool, source, "out.pixproj", tmp_path, capsys)

    assert errors == f'{PROGRAM[tool]}: write error: "out.pixproj": MemoryError\n'
    assert status == 1


@pytest.mark.parametrize("tool", TOOLS)
def test_reason_holding_line_breaks_is_printed_on_one_line(
    tmp_path, monkeypatch, capsys, tool
):
    """REQ-PSI-CLI-001: one line."""
    source = _input_file(tmp_path)
    _make_save_raise(monkeypatch, OSError("first part\nsecond part\r\nthird part"))

    status, errors = _run(tool, source, tmp_path / "out.pixproj", tmp_path, capsys)

    line = _assert_one_line(tool, errors)
    for part in ("first part", "second part", "third part"):
        assert part in line
    assert status == 1


@pytest.mark.parametrize("tool", TOOLS)
def test_removed_mask_is_named_before_the_line_of_a_failed_save(
    tmp_path, monkeypatch, capsys, tool
):
    """REQ-PSI-CLI-002: printed on opening, once, whatever happens next."""
    source = _damaged_input(tmp_path / "art.pixproj")
    _make_save_raise(monkeypatch, OSError("the drive went away"))

    status, errors = _run(tool, source, tmp_path / "out.pixproj", tmp_path, capsys)

    message = f"{ONE_MASK_LINE}\nG\n"
    assert errors.count(message) == 1, errors
    assert errors.startswith(message), errors
    _assert_one_line(tool, errors[len(message) :])
    assert status == 1


def _fail_the_save(monkeypatch, argv: list) -> None:
    _make_save_raise(monkeypatch, OSError("the drive went away"))


def _fail_the_run(monkeypatch, argv: list) -> None:
    def replay(*args, **kwargs):
        raise automation_cli.MacroError("the step cannot be applied")

    def run_turn(*args, **kwargs):
        raise assistant_cli.LLMError("the provider is gone")

    monkeypatch.setattr(automation_cli, "replay", replay)
    monkeypatch.setattr(assistant_cli, "run_turn", run_turn)


def _lose_the_macro(monkeypatch, argv: list) -> None:
    argv[argv.index("--macro") + 1] += ".missing"


def _status_of(tool: str, source: Path, folder: Path, later_failure, monkeypatch):
    """Exit status and error stream of one run that fails after opening."""
    argv = ["--input", str(source), "--output", str(folder / "out.pixproj")]
    errors = io.StringIO()
    with monkeypatch.context() as patch:
        if tool == "automation":
            macro = save_macro(record([]), folder / "job.pixmacro")
            argv += ["--macro", str(macro)]
            later_failure(patch, argv)
            patch.setattr("sys.stderr", errors)
            status = automation_cli.main(argv)
        else:
            later_failure(patch, argv)
            status = assistant_cli.main(
                argv + ["--prompt", "do it"],
                backend=FakeLLMAdapter([AssistantReply.final("ok")], configured=True),
                stdin=io.StringIO(""),
                stdout=io.StringIO(),
                stderr=errors,
            )
    return status, errors.getvalue()


@pytest.mark.parametrize(
    "tool, later_failure",
    [
        ("automation", _fail_the_save),
        ("automation", _fail_the_run),
        ("automation", _lose_the_macro),
        ("assistant", _fail_the_save),
        ("assistant", _fail_the_run),
    ],
    ids=[
        "automation-save",
        "automation-run",
        "automation-macro",
        "assistant-save",
        "assistant-run",
    ],
)
def test_removed_mask_does_not_change_the_status_of_a_later_failure(
    tmp_path, monkeypatch, tool, later_failure
):
    """REQ-PSI-CLI-002, SC-PSI-C002-1: the status is what the run alone gives."""
    clean = _input_file(tmp_path)
    damaged = _damaged_input(tmp_path / "art.pixproj")

    alone, _ = _status_of(tool, clean, tmp_path, later_failure, monkeypatch)
    status, errors = _status_of(tool, damaged, tmp_path, later_failure, monkeypatch)

    assert alone != 0, "the later failure was never reached"
    assert status == alone
    assert errors.count(f"{ONE_MASK_LINE}\nG\n") == 1, errors


# --------------------------------------------------------------------------- #
# the export tool and a removed group mask                                     #
# --------------------------------------------------------------------------- #

PAINT = (200, 40, 10, 255)


def _export_input(
    path: Path,
    *,
    size: tuple = (4, 3),
    groups: tuple = ("G",),
    group_mask: tuple | None = (8, 6),
    layer_mask: tuple | None = None,
) -> Path:
    """A project with a painted "L1" inside ``groups`` (outermost first).

    ``group_mask`` is the size of every group's mask and ``layer_mask`` of
    "L1"'s own; ``None`` means no mask.
    """
    doc = Document(*size)
    doc.add_layer("L1")
    doc.frames[0].layers[1].buffer.fill(PAINT)
    for name in reversed(groups):
        doc.make_group_command([1], name=name).execute()
    node = doc.frames[0].layers[1]
    while isinstance(node, LayerGroup):
        if group_mask is not None:
            node.mask = PixelBuffer(*group_mask)
        node = node.children[0]
    if layer_mask is not None:
        node.mask = PixelBuffer(*layer_mask)
    path.write_text(json.dumps(serialize(doc)), encoding="utf-8")
    return path


def _export(source: Path, output: Path, capsys, *extra: str):
    """Run the export tool; return ``(exit status, error stream text)``."""
    argv = ["--input", str(source), "--format", "png", "--output", str(output)]
    capsys.readouterr()
    try:
        status = export_cli.main(argv + list(extra))
    except Exception as exc:  # noqa: BLE001 - that it escaped is the failure
        pytest.fail(f"export tool ended with a traceback: {type(exc).__name__}: {exc}")
    return status, capsys.readouterr().err


def _pixels(path: Path):
    with Image.open(path) as picture:
        return np.asarray(picture.convert("RGBA")).copy()


def test_export_names_the_group_whose_mask_was_removed(tmp_path, capsys):
    """REQ-PSI-CLI-002, SC-PSI-C002-2: the line, once, and nothing else."""
    source = _export_input(tmp_path / "art.pixproj")

    _status, errors = _export(source, tmp_path / "out.png", capsys)

    assert "Traceback" not in errors, errors
    assert errors == f"{ONE_MASK_LINE}\nG\n"


def test_export_of_a_removed_group_mask_gives_the_control_status_and_picture(
    tmp_path, capsys
):
    """SC-PSI-C002-2: the removal alone changes neither status nor picture."""
    control = _export_input(tmp_path / "control.pixproj", group_mask=None)
    source = _export_input(tmp_path / "art.pixproj")

    alone, _ = _export(control, tmp_path / "control.png", capsys)
    status, errors = _export(source, tmp_path / "out.png", capsys)

    assert "Traceback" not in errors, errors
    assert status == alone == 0
    expected = _pixels(tmp_path / "control.png")
    assert np.array_equal(expected, np.full((3, 4, 4), PAINT, dtype=np.uint8))
    assert np.array_equal(_pixels(tmp_path / "out.png"), expected)


def test_export_names_both_nested_groups_once(tmp_path, capsys):
    """REQ-PSI-CLI-002, SC-PSI-D007-2: the two-group text, "G1", "G2"."""
    source = _export_input(tmp_path / "art.pixproj", size=(16, 12), groups=("G1", "G2"))

    status, errors = _export(source, tmp_path / "out.png", capsys)

    assert status == 0, errors
    assert errors == f"{TWO_MASKS_LINE}\nG1\nG2\n"


@pytest.mark.parametrize("failure", ["frame_out_of_range", "output_is_a_folder"])
def test_export_names_the_removed_mask_before_the_line_of_a_later_failure(
    tmp_path, capsys, failure
):
    """REQ-PSI-CLI-002: printed on opening, whatever happens next."""
    control = _export_input(tmp_path / "control.pixproj", group_mask=None)
    source = _export_input(tmp_path / "art.pixproj")
    target = tmp_path / "out.png"
    extra: tuple = ()
    if failure == "frame_out_of_range":
        extra = ("--frame", "9")
    else:
        target.mkdir()

    alone, alone_errors = _export(control, target, capsys, *extra)
    status, errors = _export(source, target, capsys, *extra)

    assert alone != 0, "the later failure was never reached"
    assert alone_errors.startswith("pixelart-export:"), alone_errors
    assert status == alone
    assert errors == f"{ONE_MASK_LINE}\nG\n" + alone_errors


def test_export_of_group_masks_that_fit_prints_no_mask_line(tmp_path, capsys):
    """REQ-PSI-CLI-002: nothing removed, nothing printed."""
    source = _export_input(tmp_path / "art.pixproj", group_mask=(4, 3))

    status, errors = _export(source, tmp_path / "out.png", capsys)

    assert status == 0, errors
    assert errors == ""


def test_export_refuses_a_wrong_size_layer_mask_with_no_mask_line(tmp_path, capsys):
    """SC-PSI-D007-4: a layer's own mask of the wrong size is still refused."""
    source = _export_input(
        tmp_path / "art.pixproj", groups=(), group_mask=None, layer_mask=(8, 6)
    )
    target = tmp_path / "out.png"

    status, errors = _export(source, target, capsys)

    assert status == 2, errors
    assert not target.exists()
    assert errors.startswith("pixelart-export: input error:"), errors
    assert len(errors.splitlines()) == 1, errors
    assert "192 bytes" in errors, errors
    assert "removed" not in errors, errors
