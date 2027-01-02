# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Replace a file whole or not at all (zero Qt, S11).

The data is written to a temporary file in the target's folder, flushed to disk,
optionally verified, and only then renamed over the target with
:func:`os.replace`. Until that rename the target is not touched, so a failed or
interrupted write leaves the previous file as it was (``REQ-PSI-DATA-001``).

A reported failure removes the temporary file. A process that is killed part way
may leave it beside the target, named after the target and ending in ``.tmp``.
The folder itself is not flushed after the rename.
"""

from __future__ import annotations

import errno
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Callable, Optional, Union

_TEMPORARY_SUFFIX = ".tmp"


def write_bytes_atomically(
    target: Union[str, Path],
    data: bytes,
    *,
    verify: Optional[Callable[[Path], None]] = None,
) -> Path:
    """Write ``data`` to ``target``, replacing the file whole or not at all.

    A target that is a symbolic link stays a link: the file it points to is
    replaced. An existing file keeps its permission bits, and its temporary file
    is private to its owner until they are copied onto it. A new file gets the
    mode that writing it directly with :func:`open` would give it. An existing
    file that may not be written is refused, although the folder would allow the
    rename.

    Args:
        target: File to create or replace.
        data: The whole content of the file.
        verify: Called with the temporary file, after it is on disk and before it
            replaces the target. Whatever it raises stops the write.

    Returns:
        The file that was written: ``target``, or what the link points to.

    Raises:
        PermissionError: If the existing file may not be written.
        OSError: If the file cannot be written, as raised by the operating
            system.
        ValueError: If the path cannot name a file.
    """
    path = Path(target)
    if path.is_symlink():
        path = Path(os.path.realpath(path))
    try:
        os.stat(path)
        exists = True
    except FileNotFoundError:
        exists = False
    if exists and not os.access(path, os.W_OK):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(path))

    source: Union[int, Path]
    if exists:
        # Private while it stands in; the target's bits are copied onto it below.
        source, name = tempfile.mkstemp(
            dir=path.parent, prefix=path.name, suffix=_TEMPORARY_SUFFIX
        )
        temporary, mode = Path(name), "wb"
    else:
        # Created as a direct write would create it, so it gets the usual mode.
        temporary = path.with_name(f"{path.name}{uuid.uuid4().hex}{_TEMPORARY_SUFFIX}")
        source, mode = temporary, "xb"
    # A name that was already taken is not this write's file to remove.
    created = exists
    try:
        with open(source, mode) as handle:
            created = True
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if verify is not None:
            verify(temporary)
        if exists:
            shutil.copymode(path, temporary)
        os.replace(temporary, path)
    except BaseException:
        if created:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass  # the failure that stopped the write is the one to report
        raise
    return path
