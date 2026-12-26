# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Shared JSON decoding and encoding under one nesting limit (zero Qt, S11).

The nesting of a JSON text is the largest number of ``[`` and ``{`` open at the
same time anywhere in it; brackets inside quoted text are text. The count is made
on the text, before parsing, so a file that is too deep never reaches the parser
and the answer does not depend on the interpreter's stack
(``REQ-PSI-DATA-009``, ADR-0080).

Each reader and writer keeps its own failure type and message: it catches
:class:`JsonTextError` and converts it (``raise ... from exc``). An
:class:`OSError` from reading a file is passed on unchanged.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pixelart_creator.logic.constants import MAX_JSON_NESTING_DEPTH

#: The only characters the count has to stop at outside quoted text.
_STRUCTURE = re.compile(r'[\[\]{}"]')


class JsonTextError(ValueError):
    """The text cannot be read as JSON, or the content cannot be written as JSON."""


class JsonNestingError(JsonTextError):
    """The JSON is nested deeper than the limit."""


def _end_of_string(text: str, start: int) -> int:
    """Return the index after the quote closing a string whose body is at ``start``.

    A quote is escaped, and so does not close the string, when an odd number of
    backslashes stands before it. A string that is never closed ends the text.
    """
    quote = text.find('"', start)
    while quote != -1:
        first = quote
        while first > start and text[first - 1] == "\\":
            first -= 1
        if (quote - first) % 2 == 0:
            return quote + 1
        quote = text.find('"', quote + 1)
    return len(text)


def nesting_exceeds(text: str, limit: int = MAX_JSON_NESTING_DEPTH) -> bool:
    """Whether more than ``limit`` brackets are ever open at once.

    Walks the text once, without recursion, and stops at the first excess.
    Brackets inside quoted text are not counted. The text is not validated: for
    text that is not JSON the parser reports the fault.

    Args:
        text: JSON text.
        limit: Largest number of brackets that may be open at once.

    Returns:
        ``True`` if the text is nested deeper than ``limit``.
    """
    depth = 0
    position = 0
    while True:
        found = _STRUCTURE.search(text, position)
        if found is None:
            return False
        character = found.group()
        position = found.end()
        if character == '"':
            position = _end_of_string(text, position)
        elif character in "[{":
            depth += 1
            if depth > limit:
                return True
        else:
            depth -= 1


def _too_deep() -> JsonNestingError:
    """Build the one error for content past the nesting limit."""
    return JsonNestingError(f"nested deeper than {MAX_JSON_NESTING_DEPTH} levels")


def read_json_file(path: Path) -> Any:
    """Read a UTF-8 file, count its nesting, then parse it.

    Args:
        path: File to read.

    Returns:
        The parsed content.

    Raises:
        OSError: If the file cannot be read, as raised by the operating system.
        JsonNestingError: If the file is nested deeper than the limit.
        JsonTextError: For every other fault: bytes that are not UTF-8, a file
            name that cannot exist, an over-long integer, text that is not JSON.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except ValueError as exc:  # undecodable bytes, or an impossible file name
        raise JsonTextError(str(exc)) from exc
    if nesting_exceeds(text):
        raise _too_deep()
    try:
        return json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise JsonTextError(f"not valid JSON: {exc}") from exc


def encode_json(payload: Any) -> str:
    """Encode ``payload`` as JSON text and count the nesting of the result.

    Args:
        payload: JSON-ready content.

    Returns:
        The JSON text.

    Raises:
        JsonNestingError: If the text would be nested deeper than the limit,
            including content too deep for the encoder itself.
        JsonTextError: If the content cannot be encoded for another reason.
    """
    try:
        text = json.dumps(payload)
    except RecursionError as exc:
        raise _too_deep() from exc
    except (TypeError, ValueError) as exc:
        raise JsonTextError(f"cannot be written as JSON: {exc}") from exc
    if nesting_exceeds(text):
        raise _too_deep()
    return text
