"""The project extension is read without regard to letter case (REQ-PSI-DATA-011).

"art.PIXPROJ" and "art.PixProj", byte-for-byte copies of "art.pixproj", are read by
the project loaders and by ``pixelart_creator.data.automation_cli.main``,
``pixelart_creator.data.assistant_cli.main`` and
``pixelart_creator.data.export_cli.main`` (run in process) as "art.pixproj" is:
a good copy is accepted with the same result, a damaged one is refused with the
same message apart from the path. The assistant is driven by the fake adapter (no
network, no keyring). Each file has a folder of its own under ``tmp_path``. No Qt
import.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from pixelart_creator.data import assistant_cli, automation_cli, export_cli
from pixelart_creator.data.llm.fake_adapter import FakeLLMAdapter
from pixelart_creator.data.macro_io import save_macro
from pixelart_creator.data.project_io import (
    ProjectIOError,
    load_project,
    load_project_bundle,
    load_project_with_asset_refs,
    save_project,
    serialize,
)
from pixelart_creator.logic.assistant import AssistantReply
from pixelart_creator.logic.document import Document
from pixelart_creator.logic.macro import record

REFERENCE_NAME = "art.pixproj"
OTHER_CASE_NAMES = ("art.PIXPROJ", "art.PixProj")
DAMAGED_BYTES = b"this is not a project"

LOADERS = {
    "load_project": lambda path: load_project(path),
    "load_project_with_asset_refs": lambda path: load_project_with_asset_refs(path)[0],
    "load_project_bundle": lambda path: load_project_bundle(path)[0],
}
TOOLS = ("automation", "assistant", "export")


# --------------------------------------------------------------------------- #
# helpers                                                                      #
# --------------------------------------------------------------------------- #


def _good_bytes(folder: Path) -> bytes:
    """The bytes of a saved project with two painted layers."""
    document = Document(6, 6)
    document.add_layer("Ink")
    document.frames[0].layers[0].buffer.set_pixel(0, 0, (255, 0, 0, 255))
    document.frames[0].layers[1].buffer.set_pixel(5, 5, (0, 0, 255, 128))
    return save_project(document, folder / "source.pixproj").read_bytes()


def _copy(folder: Path, name: str, data: bytes) -> Path:
    """Write ``data`` as ``name``, alone in ``folder``."""
    folder.mkdir()
    path = folder / name
    path.write_bytes(data)
    # The directory entry must carry the casing under test.
    assert [entry.name for entry in folder.iterdir()] == [name]
    return path


def _assert_untouched(path: Path, data: bytes) -> None:
    assert [entry.name for entry in path.parent.iterdir()] == [path.name]
    assert path.read_bytes() == data


def _content(document: Document) -> str:
    """Everything a save would write, as comparable text."""
    return json.dumps(serialize(document), sort_keys=True)


def _run(tool: str, source: Path, work: Path, capsys):
    """Run one tool on ``source``; return ``(status, stdout, stderr, output)``.

    ``work`` receives the output file, so the input folder holds the input only.
    """
    work.mkdir()
    output = work / ("result.png" if tool == "export" else "result.pixproj")
    argv = ["--input", str(source), "--output", str(output)]
    if tool == "automation":
        macro = save_macro(record([]), work / "job.pixmacro")
        argv += ["--macro", str(macro)]
    capsys.readouterr()
    if tool == "assistant":
        out, errors = io.StringIO(), io.StringIO()
        status = assistant_cli.main(
            argv + ["--prompt", "do it"],
            backend=FakeLLMAdapter([AssistantReply.final("done")], configured=True),
            stdin=io.StringIO(""),
            stdout=out,
            stderr=errors,
        )
        process = capsys.readouterr()
        return (
            status,
            out.getvalue() + process.out,
            errors.getvalue() + process.err,
            output,
        )
    if tool == "automation":
        status = automation_cli.main(argv)
    else:
        status = export_cli.main(argv + ["--format", "png"])
    process = capsys.readouterr()
    return status, process.out, process.err, output


# --------------------------------------------------------------------------- #
# the project loaders                                                          #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("loader", list(LOADERS))
@pytest.mark.parametrize("name", OTHER_CASE_NAMES)
def test_loader_returns_an_equal_document_for_other_letter_case(tmp_path, name, loader):
    data = _good_bytes(tmp_path)
    reference = _copy(tmp_path / "reference", REFERENCE_NAME, data)
    other = _copy(tmp_path / "other", name, data)

    expected = LOADERS[loader](reference)
    actual = LOADERS[loader](other)

    assert _content(actual) == _content(expected)
    _assert_untouched(other, data)


@pytest.mark.parametrize("loader", list(LOADERS))
@pytest.mark.parametrize("name", OTHER_CASE_NAMES)
def test_loader_refuses_a_damaged_file_alike_in_other_letter_case(
    tmp_path, name, loader
):
    reference = _copy(tmp_path / "reference", REFERENCE_NAME, DAMAGED_BYTES)
    other = _copy(tmp_path / "other", name, DAMAGED_BYTES)

    with pytest.raises(ProjectIOError) as expected:
        LOADERS[loader](reference)
    with pytest.raises(ProjectIOError) as actual:
        LOADERS[loader](other)

    assert str(reference) in str(expected.value)
    assert str(other) in str(actual.value)
    assert type(actual.value) is type(expected.value)
    assert str(actual.value).replace(str(other), "<path>") == str(
        expected.value
    ).replace(str(reference), "<path>")
    _assert_untouched(other, DAMAGED_BYTES)


# --------------------------------------------------------------------------- #
# the command-line tools                                                       #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("tool", TOOLS)
@pytest.mark.parametrize("name", OTHER_CASE_NAMES)
def test_tool_gives_the_same_result_for_other_letter_case(tmp_path, capsys, name, tool):
    data = _good_bytes(tmp_path)
    reference = _copy(tmp_path / "reference", REFERENCE_NAME, data)
    other = _copy(tmp_path / "other", name, data)

    status, out, errors, output = _run(
        tool, reference, tmp_path / "reference-work", capsys
    )
    other_status, other_out, other_errors, other_output = _run(
        tool, other, tmp_path / "other-work", capsys
    )

    assert (status, errors) == (0, "")
    assert other_errors == ""
    assert other_status == status
    assert other_out == out
    assert other_output.read_bytes() == output.read_bytes()
    _assert_untouched(other, data)


@pytest.mark.parametrize("tool", TOOLS)
@pytest.mark.parametrize("name", OTHER_CASE_NAMES)
def test_tool_refuses_a_damaged_file_alike_in_other_letter_case(
    tmp_path, capsys, name, tool
):
    reference = _copy(tmp_path / "reference", REFERENCE_NAME, DAMAGED_BYTES)
    other = _copy(tmp_path / "other", name, DAMAGED_BYTES)

    status, out, errors, output = _run(
        tool, reference, tmp_path / "reference-work", capsys
    )
    other_status, other_out, other_errors, other_output = _run(
        tool, other, tmp_path / "other-work", capsys
    )

    assert status != 0
    assert other_status == status
    assert other_out == out
    assert len(errors.splitlines()) == 1 and str(reference) in errors
    assert len(other_errors.splitlines()) == 1 and str(other) in other_errors
    assert other_errors.replace(str(other), "<path>") == errors.replace(
        str(reference), "<path>"
    )
    assert not output.exists()
    assert not other_output.exists()
    _assert_untouched(other, DAMAGED_BYTES)
