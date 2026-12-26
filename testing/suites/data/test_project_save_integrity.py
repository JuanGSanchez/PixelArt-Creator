"""Tests for how ``pixelart_creator.data.project_io`` writes a project file.

Proves that a save replaces the file whole or not at all, that a project the
loader would refuse is never written, and that the written file name keeps what
the user typed. Every fixture is built under ``tmp_path``; no real project file
is touched. No Qt import.
"""

from __future__ import annotations

import builtins
import errno
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import pytest

from pixelart_creator.data import json_text, project_io
from pixelart_creator.data.project_io import ProjectIOError, load_project, save_project
from pixelart_creator.logic.document import Document, Layer
from pixelart_creator.logic.pixel_buffer import PixelBuffer

#: Size of the file the previous good save left on disk, in every destructive test.
PREVIOUS_SIZE = 452

#: The English sentence shown when the save-time check refuses a project.
REFUSED_SENTENCE = (
    "The project could not be opened again in its current state, so it was not saved."
)

RED = (255, 0, 0, 255)

#: The repository root, so the child process imports the same product code.
PRODUCT_ROOT = Path(project_io.__file__).resolve().parents[2]


# --------------------------------------------------------------------------- #
# helpers                                                                      #
# --------------------------------------------------------------------------- #


def _previous_file(folder: Path, name: str = "art.pixproj") -> bytes:
    """Save a small project and pad it (JSON whitespace) to ``PREVIOUS_SIZE`` bytes."""
    path = save_project(Document(4, 4), folder / name)
    data = path.read_bytes()
    assert len(data) <= PREVIOUS_SIZE, "fixture project grew past the padded size"
    padded = data + b" " * (PREVIOUS_SIZE - len(data))
    path.write_bytes(padded)
    load_project(path)  # the fixture opens
    return padded


def _changed_document() -> Document:
    """A project that differs from the one on disk and is valid."""
    doc = Document(16, 16)
    doc.add_layer("Ink").buffer.set_pixel(1, 1, RED)
    return doc


def _refused_document() -> Document:
    """A project the loader refuses, made by means outside the editing commands."""
    doc = Document(8, 8)
    doc.frames[0].layers[0].buffer = PixelBuffer(2, 2)
    return doc


def _names(folder: Path) -> list:
    return sorted(entry.name for entry in folder.iterdir())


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

    def writelines(self, lines):
        lines = list(lines)
        self.write(type(lines[0])().join(lines))

    def __getattr__(self, name):
        return getattr(self._handle, name)

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self._handle.close()
        return False


def _save_with_failing_write(monkeypatch, document, target) -> BaseException:
    """Run ``save_project`` while every write stops half way; return what it raised.

    Covers a text or binary file object (by path or descriptor) and a raw
    ``os.write``, so it does not depend on how the writer opens its file.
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

    raised = None
    with monkeypatch.context() as patch:
        patch.setattr(io, "open", failing_open)
        patch.setattr(builtins, "open", failing_open)
        patch.setattr(os, "write", failing_os_write)
        try:
            save_project(document, target)
        except OSError as exc:
            raised = exc
    assert fired, "the simulated failure was never reached"
    assert raised is not None, "the failed write was not reported"
    return raised


def _save_refused_project(document, target):
    """Save a project the loader refuses; return the exception, or ``None``."""
    try:
        save_project(document, target)
    except Exception as exc:  # noqa: BLE001 - the type is asserted by the caller
        return exc
    return None


def _assert_is_check_error(raised) -> None:
    assert raised is not None, "the save reported no refusal"
    assert isinstance(raised, ProjectIOError), repr(raised)
    assert type(raised).__name__ == "ProjectSaveCheckError", repr(raised)
    assert str(raised) == REFUSED_SENTENCE


# --------------------------------------------------------------------------- #
# a save replaces the file whole or not at all                                 #
# --------------------------------------------------------------------------- #


def test_write_failing_part_way_leaves_previous_file_unchanged(tmp_path, monkeypatch):
    before = _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"

    raised = _save_with_failing_write(monkeypatch, _changed_document(), target)

    assert raised.errno == errno.ENOSPC
    assert len(target.read_bytes()) == PREVIOUS_SIZE
    assert target.read_bytes() == before
    load_project(target)


_CHILD = """
import io, builtins, os, sys
from pixelart_creator.data.project_io import save_project
from pixelart_creator.logic.document import Document

real_open = io.open
real_os_write = os.write


class HalfThenExit:
    def __init__(self, handle):
        self._handle = handle

    def write(self, data):
        self._handle.write(data[: len(data) // 2])
        self._handle.flush()
        os._exit(9)

    def __getattr__(self, name):
        return getattr(self._handle, name)

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self._handle.close()
        return False


def exiting_open(file, mode="r", *args, **kwargs):
    handle = real_open(file, mode, *args, **kwargs)
    return HalfThenExit(handle) if set(mode) & set("wxa+") else handle


def exiting_os_write(fd, data):
    if fd <= 2:
        return real_os_write(fd, data)
    real_os_write(fd, bytes(data)[: len(data) // 2])
    os._exit(9)


document = Document(16, 16)
document.add_layer("Ink")
io.open = exiting_open
builtins.open = exiting_open
os.write = exiting_os_write
save_project(document, sys.argv[1])
os._exit(0)
"""


def test_process_ending_part_way_leaves_previous_file_unchanged(tmp_path):
    before = _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"
    env = dict(os.environ, PYTHONPATH=str(PRODUCT_ROOT))

    child = subprocess.run(
        [sys.executable, "-B", "-c", _CHILD, str(target)],
        cwd=str(PRODUCT_ROOT),
        env=env,
        capture_output=True,
        timeout=60,
    )

    assert child.returncode == 9, child.stderr.decode(errors="replace")
    assert len(target.read_bytes()) == PREVIOUS_SIZE
    assert target.read_bytes() == before
    load_project(target)


def test_reported_failure_leaves_no_new_file_in_the_folder(tmp_path, monkeypatch):
    _previous_file(tmp_path)

    _save_with_failing_write(monkeypatch, _changed_document(), tmp_path / "art.pixproj")

    assert _names(tmp_path) == ["art.pixproj"]


def test_first_save_failing_part_way_creates_no_file(tmp_path, monkeypatch):
    target = tmp_path / "new.pixproj"

    _save_with_failing_write(monkeypatch, _changed_document(), target)

    assert not target.exists(), f"half a project was left: {target.stat().st_size} B"
    assert _names(tmp_path) == []


def test_read_only_target_raises_permission_error_and_is_unchanged(tmp_path):
    before = _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"
    os.chmod(target, stat.S_IREAD)
    try:
        with pytest.raises(PermissionError):
            save_project(_changed_document(), target)
        assert target.read_bytes() == before
        assert _names(tmp_path) == ["art.pixproj"]
    finally:
        os.chmod(target, stat.S_IREAD | stat.S_IWRITE)


def test_existing_file_permission_bits_survive_a_save(tmp_path):
    _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"
    os.chmod(target, 0o640)
    mode_before = stat.S_IMODE(target.stat().st_mode)

    save_project(_changed_document(), target)

    assert stat.S_IMODE(target.stat().st_mode) == mode_before


# --------------------------------------------------------------------------- #
# a save never writes a project the product could not open                     #
# --------------------------------------------------------------------------- #


def test_project_the_loader_refuses_is_not_written_over_the_file(tmp_path):
    before = _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"

    raised = _save_refused_project(_refused_document(), target)

    assert target.read_bytes() == before, "the previous file was overwritten"
    assert _names(tmp_path) == ["art.pixproj"]
    _assert_is_check_error(raised)


def test_refused_first_save_creates_no_file(tmp_path):
    target = tmp_path / "new.pixproj"

    raised = _save_refused_project(_refused_document(), target)

    assert not target.exists(), "a project the loader refuses was written"
    assert _names(tmp_path) == []
    _assert_is_check_error(raised)


def test_valid_project_is_saved_and_opens_as_the_same_project(tmp_path):
    doc = Document(64, 64)
    doc.add_layer("Two")
    doc.add_layer("Three")
    for _ in range(3):
        doc.make_duplicate_frame_command(0).execute()
    doc.frames[2].layers[1].buffer.set_pixel(5, 7, RED)

    written = save_project(doc, tmp_path / "art.pixproj")

    opened = load_project(written)
    assert (opened.width, opened.height, len(opened.frames)) == (64, 64, 4)
    for saved_frame, opened_frame in zip(doc.frames, opened.frames):
        assert [n.name for n in opened_frame.layers] == [
            n.name for n in saved_frame.layers
        ]
        for saved, loaded in zip(saved_frame.layers, opened_frame.layers):
            assert loaded.buffer == saved.buffer
    assert _names(tmp_path) == ["art.pixproj"]


# --------------------------------------------------------------------------- #
# the written file name keeps what the user typed                              #
# --------------------------------------------------------------------------- #


def test_typed_name_with_another_extension_gets_the_suffix_appended(tmp_path):
    before = _previous_file(tmp_path, "name.pixproj")

    written = save_project(_changed_document(), tmp_path / "name.v2")

    assert (tmp_path / "name.pixproj").read_bytes() == before
    assert written.name == "name.v2.pixproj"
    assert load_project(written).width == 16
    assert _names(tmp_path) == ["name.pixproj", "name.v2.pixproj"]


def test_typed_name_ending_in_the_suffix_is_used_as_given(tmp_path):
    written = save_project(_changed_document(), tmp_path / "name.pixproj")

    assert written.name == "name.pixproj"
    assert _names(tmp_path) == ["name.pixproj"]


def test_suffix_in_other_letter_case_is_written_in_lower_case(tmp_path):
    written = save_project(_changed_document(), tmp_path / "name.PIXPROJ")

    assert written.name == "name.pixproj"
    assert _names(tmp_path) == ["name.pixproj"]


@pytest.mark.parametrize(
    "typed, expected",
    [
        ("name", "name.pixproj"),
        ("name.v2", "name.v2.pixproj"),
        ("name.pixproj", "name.pixproj"),
        ("name.PIXPROJ", "name.pixproj"),
        ("name.pixproj.bak", "name.pixproj.bak.pixproj"),
    ],
)
def test_project_file_path_names_the_file_that_will_be_written(
    tmp_path, typed, expected
):
    project_file_path = getattr(project_io, "project_file_path", None)
    assert project_file_path is not None, "project_io has no project_file_path"

    assert project_file_path(tmp_path / typed) == tmp_path / expected
    assert project_file_path(str(tmp_path / typed)) == tmp_path / expected


# --------------------------------------------------------------------------- #
# the mode of a new file, and of the file that stands in while one is saved     #
# --------------------------------------------------------------------------- #

_GROUP_AND_OTHER = stat.S_IRWXG | stat.S_IRWXO
_GROUP_AND_OTHER_READ = stat.S_IRGRP | stat.S_IROTH


def _record_creations(patch) -> list:
    """Wrap ``os.open``; return the ``(path, mode)`` of every call that may create."""
    created: list = []
    real_open = os.open

    def recording_open(path, flags, *args, **kwargs):
        if flags & os.O_CREAT:
            default = stat.S_IRWXU | stat.S_IRWXG | stat.S_IRWXO
            mode = args[0] if args else kwargs.get("mode", default)
            created.append((os.fspath(path), mode))
        return real_open(path, flags, *args, **kwargs)

    patch.setattr(os, "open", recording_open)
    return created


def test_first_save_asks_for_no_mode_without_group_and_other_read(
    tmp_path, monkeypatch
):
    """REQ-PSI-DATA-001: a first save does not ask for a private file.

    Proves, on every system, what is asked of ``os.open``. It does not see a
    file created by the built-in ``open``, which does not go through
    ``os.open``, and it says nothing about the mode the file ends up with.
    """
    target = tmp_path / "new.pixproj"

    with monkeypatch.context() as patch:
        created = _record_creations(patch)
        save_project(_changed_document(), target)

    assert target.exists()
    narrowed = [
        (path, oct(mode))
        for path, mode in created
        if mode & _GROUP_AND_OTHER_READ != _GROUP_AND_OTHER_READ
    ]
    assert not narrowed, f"a file was created private: {narrowed}"


_MODE_CHILD = """
import json, os, stat, sys
from pathlib import Path
from pixelart_creator.data.project_io import save_project
from pixelart_creator.logic.document import Document


def forbidden_umask(mask):
    raise AssertionError("the writer called os.umask")


def mode(path):
    return stat.S_IMODE(path.stat().st_mode)


folder = Path(sys.argv[1])
os.umask(stat.S_IWGRP | stat.S_IRWXO)
os.umask = forbidden_umask

saved = save_project(Document(4, 4), folder / "art.pixproj")
first = mode(saved)
control = folder / "control.txt"
with open(control, "w", encoding="utf-8") as handle:
    handle.write("control")
save_project(Document(8, 8), saved)
print(json.dumps({"first": first, "control": mode(control), "second": mode(saved)}))
"""


def test_first_save_has_the_mode_of_a_directly_written_file(tmp_path):
    """REQ-PSI-DATA-001: a new project gets the mode a direct write gives.

    Under a umask that removes group write and all other access, a first save,
    a file made with ``open(path, "w")`` beside it and a second save have the
    same permission bits, and the writer never calls ``os.umask``.

    Windows keeps no group or other permission bits, so there this test passes
    whatever the writer asks for and proves nothing about the mode (it still
    proves that ``os.umask`` is not called). It is evidence about the mode on
    Linux and macOS only, where it also requires the control file to be
    readable by its group, so that two private files cannot pass.
    """
    env = dict(os.environ, PYTHONPATH=str(PRODUCT_ROOT))

    child = subprocess.run(
        [sys.executable, "-B", "-c", _MODE_CHILD, str(tmp_path)],
        cwd=str(PRODUCT_ROOT),
        env=env,
        capture_output=True,
        timeout=60,
    )

    assert child.returncode == 0, child.stderr.decode(errors="replace")
    modes = json.loads(child.stdout)
    assert modes["first"] == modes["control"], modes
    assert modes["second"] == modes["first"], modes
    if os.name == "posix":
        assert modes["control"] & stat.S_IRGRP, modes


def test_save_over_a_file_asks_for_a_private_temporary_file(tmp_path, monkeypatch):
    """REQ-PSI-DATA-001: while a file is replaced, its stand-in is private.

    Proves what is asked of ``os.open`` on every system. Windows does not keep
    the bits asked for, so it does not show who can read the file there.
    """
    _previous_file(tmp_path)

    with monkeypatch.context() as patch:
        created = _record_creations(patch)
        save_project(_changed_document(), tmp_path / "art.pixproj")

    assert created, "no file was created through os.open"
    assert [mode & _GROUP_AND_OTHER for _, mode in created] == [0] * len(created)


# --------------------------------------------------------------------------- #
# how the file is replaced                                                     #
# --------------------------------------------------------------------------- #


def _record_replace(patch) -> list:
    """Wrap ``os.fsync``, ``os.chmod`` and ``os.replace``; return their events."""
    events: list = []
    real_fsync, real_chmod, real_replace = os.fsync, os.chmod, os.replace

    def recording_fsync(descriptor):
        events.append(("fsync", os.fstat(descriptor).st_size))
        return real_fsync(descriptor)

    def recording_chmod(path, mode, *args, **kwargs):
        events.append(("chmod", os.fspath(path), stat.S_IMODE(mode)))
        return real_chmod(path, mode, *args, **kwargs)

    def recording_replace(source, destination, *args, **kwargs):
        events.append(
            ("replace", Path(source), Path(destination), os.stat(source).st_size)
        )
        return real_replace(source, destination, *args, **kwargs)

    patch.setattr(os, "fsync", recording_fsync)
    patch.setattr(os, "chmod", recording_chmod)
    patch.setattr(os, "replace", recording_replace)
    return events


def _the_replace(events: list) -> tuple:
    replaces = [event for event in events if event[0] == "replace"]
    assert len(replaces) == 1, f"expected one os.replace, saw {events}"
    return replaces[0]


@pytest.mark.parametrize("existing", [False, True], ids=["first-save", "overwrite"])
def test_whole_temporary_file_is_synced_before_it_replaces(
    tmp_path, monkeypatch, existing
):
    if existing:
        _previous_file(tmp_path)

    with monkeypatch.context() as patch:
        events = _record_replace(patch)
        save_project(_changed_document(), tmp_path / "art.pixproj")

    size = _the_replace(events)[3]
    before_replace = events[: events.index(_the_replace(events))]
    assert ("fsync", size) in before_replace, events


@pytest.mark.parametrize("existing", [False, True], ids=["first-save", "overwrite"])
def test_temporary_file_is_made_in_the_target_folder(tmp_path, monkeypatch, existing):
    folder = tmp_path / "project"
    folder.mkdir()
    elsewhere = tmp_path / "system-temp"
    elsewhere.mkdir()
    if existing:
        _previous_file(folder)

    with monkeypatch.context() as patch:
        patch.setattr(tempfile, "tempdir", str(elsewhere))
        events = _record_replace(patch)
        save_project(_changed_document(), folder / "art.pixproj")

    _, source, destination, _ = _the_replace(events)
    assert destination == folder / "art.pixproj"
    assert source.parent == folder
    assert source.name.startswith("art.pixproj") and source.name.endswith(".tmp")


def test_temporary_file_is_given_the_targets_bits_before_it_replaces(
    tmp_path, monkeypatch
):
    """REQ-PSI-DATA-001: an existing file keeps its permission bits.

    Proves on every system that the stand-in is given the target's bits before
    it replaces it. Whether bits other than "read only" are then kept can be
    seen on disk on Linux and macOS only.
    """
    _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"
    expected = stat.S_IMODE(target.stat().st_mode)

    with monkeypatch.context() as patch:
        events = _record_replace(patch)
        save_project(_changed_document(), target)

    replace = _the_replace(events)
    wanted = ("chmod", str(replace[1]), expected)
    assert wanted in events[: events.index(replace)], events


def test_link_stays_and_the_file_it_points_to_is_replaced(tmp_path, monkeypatch):
    """REQ-PSI-DATA-001: a save through a symbolic link writes the linked file.

    A real link is made where the system allows it. Where it does not (Windows
    without the privilege), an ordinary file stands in for the link and the
    system's two answers about it (is it a link, where does it lead) are
    supplied; that proves the writer acts on those answers, not how the system
    treats a real link.
    """
    real_folder = tmp_path / "real"
    link_folder = tmp_path / "link"
    real_folder.mkdir()
    link_folder.mkdir()
    before = _previous_file(real_folder)
    real = real_folder / "art.pixproj"
    link = link_folder / "art.pixproj"

    with monkeypatch.context() as patch:
        try:
            os.symlink(real, link)
            is_real_link = True
        except OSError:
            is_real_link = False
            link.write_bytes(b"stand-in")
            real_islink, real_realpath = os.path.islink, os.path.realpath
            real_is_symlink = Path.is_symlink
            patch.setattr(
                os.path,
                "islink",
                lambda path: Path(path) == link or real_islink(path),
            )
            patch.setattr(
                Path,
                "is_symlink",
                lambda self: self == link or real_is_symlink(self),
            )
            patch.setattr(
                os.path,
                "realpath",
                lambda path, **kwargs: (
                    str(real) if Path(path) == link else real_realpath(path, **kwargs)
                ),
            )
        save_project(_changed_document(), link)

    assert real.read_bytes() != before, "the linked file was not written"
    assert load_project(real).width == 16
    if is_real_link:
        assert link.is_symlink(), "the link was replaced by a file"
    else:
        assert link.read_bytes() == b"stand-in", "the link itself was replaced"
    assert _names(real_folder) == ["art.pixproj"]
    assert _names(link_folder) == ["art.pixproj"]


def test_first_save_leaves_a_file_that_holds_its_temporary_name(tmp_path, monkeypatch):
    """REQ-PSI-DATA-001: a first save does not take over or remove another file.

    The random part of the temporary name is fixed, so that a file can be put
    there before the save.
    """
    taken_id = uuid.UUID(int=1)
    target = tmp_path / "new.pixproj"
    taken = tmp_path / f"new.pixproj{taken_id.hex}.tmp"
    taken.write_bytes(b"not this save's file")

    with monkeypatch.context() as patch:
        patch.setattr(uuid, "uuid4", lambda: taken_id)
        with pytest.raises(OSError):
            save_project(_changed_document(), target)

    assert taken.is_file(), "the file holding the name was removed"
    assert taken.read_bytes() == b"not this save's file"
    assert not target.exists()
    assert _names(tmp_path) == [taken.name]


def test_refused_replace_is_reported_and_leaves_the_file(tmp_path, monkeypatch):
    """A locked target, as the system reports it: the rename is refused."""
    before = _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"
    refusal = PermissionError(errno.EACCES, "in use by another process")

    def refusing_replace(source, destination, *args, **kwargs):
        raise refusal

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", refusing_replace)
        with pytest.raises(PermissionError) as info:
            save_project(_changed_document(), target)

    assert info.value is refusal
    assert target.read_bytes() == before
    assert _names(tmp_path) == ["art.pixproj"]


def test_target_held_open_by_another_handle(tmp_path):
    """A file another handle holds open is left whole.

    Windows refuses the rename, so the save must report it and change nothing.
    Linux and macOS do not lock an open file, so there the save succeeds and
    the old handle must still read the whole previous file.
    """
    before = _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"

    with open(target, "rb") as holder:
        if os.name == "nt":
            with pytest.raises(PermissionError):
                save_project(_changed_document(), target)
            assert target.read_bytes() == before
        else:
            save_project(_changed_document(), target)
            assert holder.read() == before
            assert load_project(target).width == 16

    assert _names(tmp_path) == ["art.pixproj"]


# --------------------------------------------------------------------------- #
# which failure a save reports, and where the check is made                    #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "failure",
    [OSError(errno.EIO, "Input/output error"), MemoryError()],
    ids=["oserror", "memoryerror"],
)
def test_read_back_that_cannot_run_is_not_reported_as_a_refusal(
    tmp_path, monkeypatch, failure
):
    before = _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"
    fired: list = []

    def failing_read(path):
        fired.append(path)
        raise failure

    with monkeypatch.context() as patch:
        patch.setattr(project_io, "read_json_file", failing_read)
        with pytest.raises(type(failure)) as info:
            save_project(_changed_document(), target)

    assert fired, "the read-back was never reached"
    assert info.value is failure
    assert target.read_bytes() == before
    assert _names(tmp_path) == ["art.pixproj"]


def test_content_that_cannot_be_encoded_raises_project_io_error(tmp_path):
    before = _previous_file(tmp_path)
    target = tmp_path / "art.pixproj"
    document = _changed_document()
    document.metadata["extra"] = {1, 2}

    with pytest.raises(ValueError) as info:
        save_project(document, target)

    assert type(info.value) is ProjectIOError, repr(info.value)
    assert isinstance(info.value.__cause__, json_text.JsonTextError)
    assert target.read_bytes() == before
    assert _names(tmp_path) == ["art.pixproj"]


def test_serialising_and_deserialising_pay_for_no_check(monkeypatch):
    """Snapshots use these two: neither counts nesting nor encodes nor refuses."""
    deep: list = []
    for _ in range(40):
        deep = [deep]
    document = _changed_document()
    document.metadata["extra"] = deep
    calls: list = []

    with monkeypatch.context() as patch:
        for module, name in (
            (json_text, "nesting_exceeds"),
            (json_text, "encode_json"),
            (project_io, "encode_json"),
            (json, "dumps"),
        ):
            patch.setattr(module, name, lambda *a, _name=name, **k: calls.append(_name))
        payload = project_io.serialize(document)
        project_io.deserialize(payload)
        project_io.serialize(_refused_document())

    assert calls == []


# --------------------------------------------------------------------------- #
# after a save the folder shows the name written                               #
# --------------------------------------------------------------------------- #
#
# Some file systems keep a file's old spelling when it is replaced under another
# one; others take the new one, or hold two files. To put the first kind under
# the save wherever the tests run, ``os.stat``, ``os.access`` and ``os.replace``
# are made to act on the name the folder lists. Listing, renaming and writing
# stay real. Some pairs of names used here differ in the ending only, others in
# the rest of the name as well.


def _project_under_name(folder: Path, name: str) -> bytes:
    """Make a project the folder lists as ``name``; return its bytes."""
    before = _previous_file(folder, "art.pixproj")
    os.rename(folder / "art.pixproj", folder / name)
    assert _names(folder) == [name], "set-up: the folder does not list the name"
    return before


def _keep_old_spelling(patch, folder: Path) -> list:
    """Make ``folder`` keep a file's spelling when another letter case is asked.

    Return the ``(asked name, name used)`` of every replace that was redirected.
    """
    real_listdir, real_stat = os.listdir, os.stat
    real_access, real_replace = os.access, os.replace
    redirected: list = []

    def as_listed(path):
        if isinstance(path, int):
            return path
        asked = Path(os.fsdecode(path))
        if asked.parent != folder:
            return path
        names = real_listdir(folder)
        if asked.name in names:
            return path
        for name in names:
            if name.casefold() == asked.name.casefold():
                return folder / name
        return path

    def stat_as_listed(path, *args, **kwargs):
        return real_stat(as_listed(path), *args, **kwargs)

    def access_as_listed(path, *args, **kwargs):
        return real_access(as_listed(path), *args, **kwargs)

    def replace_as_listed(source, destination, *args, **kwargs):
        used = as_listed(destination)
        if used is not destination:
            redirected.append((Path(destination).name, used.name))
        return real_replace(as_listed(source), used, *args, **kwargs)

    patch.setattr(os, "stat", stat_as_listed)
    patch.setattr(os, "access", access_as_listed)
    patch.setattr(os, "replace", replace_as_listed)
    return redirected


def _record_renames(patch) -> list:
    """Wrap ``os.rename``; return the ``(from name, to name)`` of every call."""
    renames: list = []
    real_rename = os.rename

    def recording_rename(source, destination, *args, **kwargs):
        renames.append((Path(source).name, Path(destination).name))
        return real_rename(source, destination, *args, **kwargs)

    patch.setattr(os, "rename", recording_rename)
    return renames


def _assert_opens_as_saved(path: Path, document: Document) -> None:
    opened = load_project(path)
    assert (opened.width, opened.height) == (document.width, document.height)
    saved_layers = document.frames[0].layers
    opened_layers = opened.frames[0].layers
    assert [n.name for n in opened_layers] == [n.name for n in saved_layers]
    for saved, loaded in zip(saved_layers, opened_layers):
        assert isinstance(saved, Layer) and isinstance(loaded, Layer)
        assert loaded.buffer == saved.buffer


@pytest.mark.parametrize("old_name", ["art.PIXPROJ", "art.PixProj"])
def test_folder_shows_the_suffix_in_lower_case_after_a_save(
    tmp_path, monkeypatch, old_name
):
    """REQ-PSI-DATA-006: the folder shows the name that was written."""
    _project_under_name(tmp_path, old_name)
    document = _changed_document()

    with monkeypatch.context() as patch:
        redirected = _keep_old_spelling(patch, tmp_path)
        written = save_project(document, tmp_path / old_name)

    assert redirected == [("art.pixproj", old_name)], "the simulation was not used"
    assert written == tmp_path / "art.pixproj"
    assert written.name == "art.pixproj"
    assert _names(tmp_path) == ["art.pixproj"]
    _assert_opens_as_saved(written, document)


def test_simulated_folder_keeps_the_old_spelling_on_a_plain_replace(
    tmp_path, monkeypatch
):
    """Control for the simulation: without a change of name the old one stays."""
    folder = tmp_path / "project"
    folder.mkdir()
    (folder / "art.PIXPROJ").write_bytes(b"old")
    incoming = tmp_path / "incoming.tmp"
    incoming.write_bytes(b"new")

    with monkeypatch.context() as patch:
        redirected = _keep_old_spelling(patch, folder)
        os.replace(incoming, folder / "art.pixproj")

    assert redirected == [("art.pixproj", "art.PIXPROJ")]
    assert _names(folder) == ["art.PIXPROJ"]
    assert (folder / "art.PIXPROJ").read_bytes() == b"new"


@pytest.mark.parametrize(
    "module, call",
    [(os, "rename"), (os, "listdir"), (os.path, "samefile")],
    ids=["rename", "listdir", "samefile"],
)
def test_save_completes_where_only_the_change_of_name_fails(
    tmp_path, monkeypatch, module, call
):
    """REQ-PSI-DATA-006: a name that cannot be changed is no failed save."""
    _project_under_name(tmp_path, "art.PIXPROJ")
    document = _changed_document()

    def refusing(*args, **kwargs):
        raise PermissionError(errno.EACCES, "refused")

    with monkeypatch.context() as patch:
        _keep_old_spelling(patch, tmp_path)
        patch.setattr(module, call, refusing)
        written = save_project(document, tmp_path / "art.PIXPROJ")

    assert written == tmp_path / "art.pixproj"
    assert written.name == "art.pixproj"
    assert _names(tmp_path) == ["art.PIXPROJ"]
    _assert_opens_as_saved(tmp_path / "art.PIXPROJ", document)


def test_failed_save_keeps_the_file_and_its_earlier_name(tmp_path, monkeypatch):
    """REQ-PSI-DATA-001, -006: no name is changed for a save that fails."""
    before = _project_under_name(tmp_path, "art.PIXPROJ")
    refusal = PermissionError(errno.EACCES, "in use by another process")

    def refusing_replace(source, destination, *args, **kwargs):
        raise refusal

    with monkeypatch.context() as patch:
        _keep_old_spelling(patch, tmp_path)
        patch.setattr(os, "replace", refusing_replace)
        renames = _record_renames(patch)
        with pytest.raises(PermissionError) as info:
            save_project(_changed_document(), tmp_path / "art.PIXPROJ")

    assert info.value is refusal
    assert renames == []
    assert _names(tmp_path) == ["art.PIXPROJ"]
    assert (tmp_path / "art.PIXPROJ").read_bytes() == before


def test_no_name_is_changed_where_the_folder_holds_both_names(
    tmp_path, monkeypatch, record_property
):
    """REQ-PSI-DATA-006: the name written is there already, beside the other one.

    Two hard links are made where the folder can hold both names. Where it cannot,
    the listing that names both is supplied, which shows only that the writer acts
    on the listing.
    """
    before = _project_under_name(tmp_path, "art.PIXPROJ")
    other, named = tmp_path / "art.PIXPROJ", tmp_path / "art.pixproj"
    document = _changed_document()
    try:
        os.link(other, named)
        real_links = True
    except OSError:
        real_links = False
    record_property("both_names", "hard links" if real_links else "given listing")

    with monkeypatch.context() as patch:
        if not real_links:
            real_listdir = os.listdir

            def listing_both(path="."):
                if Path(path) == tmp_path:
                    return [other.name, named.name]
                return real_listdir(path)

            patch.setattr(os, "listdir", listing_both)
        renames = _record_renames(patch)
        written = save_project(document, named)

    assert renames == []
    assert written == named
    _assert_opens_as_saved(named, document)
    if real_links:
        assert _names(tmp_path) == [other.name, named.name]
        assert other.read_bytes() == before


@pytest.mark.parametrize(
    "old_name, asked_name, written_name",
    [
        ("art.pixproj", "ART.pixproj", "ART.pixproj"),
        ("Art.PIXPROJ", "aRT.PixProj", "aRT.pixproj"),
    ],
    ids=["name", "name-and-ending"],
)
def test_folder_shows_the_whole_name_written_after_a_save(
    tmp_path, monkeypatch, old_name, asked_name, written_name
):
    """REQ-PSI-DATA-006: the folder shows the whole name that was written."""
    _project_under_name(tmp_path, old_name)
    document = _changed_document()

    with monkeypatch.context() as patch:
        redirected = _keep_old_spelling(patch, tmp_path)
        written = save_project(document, tmp_path / asked_name)

    assert redirected == [(written_name, old_name)], "the simulation was not used"
    assert written == tmp_path / written_name
    assert written.name == written_name
    assert _names(tmp_path) == [written_name]
    _assert_opens_as_saved(written, document)


def test_another_file_equal_but_for_letter_case_is_not_renamed(tmp_path, monkeypatch):
    """REQ-PSI-DATA-006: a listed name that is another file keeps its name.

    No real folder lists the other letter case and not the name just written for
    two different files, so both the listing and the answer of
    ``os.path.samefile`` that the two are different files are supplied. The test
    shows only that the answer is obeyed.
    """
    document = _changed_document()
    real_listdir = os.listdir

    def listing_the_other(path="."):
        if Path(path) == tmp_path:
            return ["art.pixproj"]
        return real_listdir(path)

    with monkeypatch.context() as patch:
        patch.setattr(os, "listdir", listing_the_other)
        patch.setattr(os.path, "samefile", lambda first, second: False)
        renames = _record_renames(patch)
        written = save_project(document, tmp_path / "ART.pixproj")

    assert renames == []
    assert written == tmp_path / "ART.pixproj"
    assert _names(tmp_path) == ["ART.pixproj"]
    _assert_opens_as_saved(written, document)
