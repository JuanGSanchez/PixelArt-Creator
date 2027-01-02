"""Every count message is written so that the extraction takes it.

Covers REQ-PSI-NFR-002 and REQ-PSI-UI-006.

A count message is a text that holds ``%n``. The extraction tool takes it as a
count message, filed under the class that shows it, when it is the first argument
of ``self.tr(text, comment, count)`` inside that class. Written any other way it
reaches no catalogue, or reaches one without its plural forms or its context, and
a check of the catalogues cannot see a text that never got there.

This reads the source of every module under ``pixelart_creator/ui/``. It imports
no window and runs no tool.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Set, Tuple

import pytest

import pixelart_creator

pytestmark = pytest.mark.timeout(120)

_UI_ROOT = Path(pixelart_creator.__file__).parent / "ui"

#: The notice for the groups that lost their mask, and the class whose name is
#: the context its translations are filed under.
_GROUP_MASKS_TEXT = (
    "The masks of these %n groups did not match the canvas size and were removed:\n%1"
)
_GROUP_MASKS_CONTEXT = "Integrity_Notices"

#: The fewest well-written count messages a search of the real tree can find. It
#: keeps the test from passing on a search that found nothing.
_FEWEST_COUNT_MESSAGES = 21


@pytest.fixture
def theme() -> None:
    """Override the suite's autouse ``theme``: no window is opened here."""
    return None


class _Count_Message(NamedTuple):
    place: str
    class_name: str
    text: str


def _docstrings(tree: ast.Module) -> Set[ast.AST]:
    """Return the constant nodes that are docstrings."""
    owners = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    found: Set[ast.AST] = set()
    for node in ast.walk(tree):
        if not isinstance(node, owners) or not node.body:
            continue
        first = node.body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
            found.add(first.value)
    return found


def _enclosing_class(
    node: ast.AST, parents: Dict[ast.AST, ast.AST]
) -> Optional[ast.ClassDef]:
    current = parents.get(node)
    while current is not None and not isinstance(current, ast.ClassDef):
        current = parents.get(current)
    return current


def _is_self_tr_count_call(call: ast.AST, text: ast.AST) -> bool:
    """Tell whether ``call`` is ``self.tr(text, comment, count)``."""
    return (
        isinstance(call, ast.Call)
        and isinstance(call.func, ast.Attribute)
        and call.func.attr == "tr"
        and isinstance(call.func.value, ast.Name)
        and call.func.value.id == "self"
        and len(call.args) == 3
        and not any(isinstance(argument, ast.Starred) for argument in call.args)
        and not call.keywords
        and call.args[0] is text
    )


def _scan(source: str, name: str) -> Tuple[List[_Count_Message], List[str]]:
    """Return the well-written count messages of ``source`` and the other places."""
    tree = ast.parse(source)
    parents = {
        child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)
    }
    docstrings = _docstrings(tree)
    good: List[_Count_Message] = []
    problems: List[str] = []
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and "%n" in node.value
            and node not in docstrings
        ):
            continue
        place = f"{name}:{node.lineno}"
        holder = parents[node]
        owner = _enclosing_class(node, parents)
        if not _is_self_tr_count_call(holder, node):
            where = (
                f"in a call of {ast.unparse(holder.func)}"
                if isinstance(holder, ast.Call)
                else "not given to a call directly"
            )
            problems.append(
                f"{place}: not written as self.tr(text, comment, count), "
                f"but {where}: {node.value!r}"
            )
        elif owner is None:
            problems.append(f"{place}: self.tr outside a class: {node.value!r}")
        else:
            good.append(_Count_Message(place, owner.name, node.value))
    return good, problems


def test_every_count_message_is_written_so_the_extraction_takes_it() -> None:
    """REQ-PSI-UI-006, REQ-PSI-NFR-002: one form for every text that holds ``%n``."""
    good: List[_Count_Message] = []
    problems: List[str] = []
    for path in sorted(_UI_ROOT.rglob("*.py")):
        found, wrong = _scan(
            path.read_text(encoding="utf-8"), path.relative_to(_UI_ROOT).as_posix()
        )
        good.extend(found)
        problems.extend(wrong)

    assert not problems, (
        f"{len(good)} count messages are written so that the extraction takes "
        "them; these places are not:\n" + "\n".join(problems)
    )
    assert (_GROUP_MASKS_CONTEXT, _GROUP_MASKS_TEXT) in {
        (message.class_name, message.text) for message in good
    }, f"the group-mask notice is not a count message of {_GROUP_MASKS_CONTEXT}"
    assert len(good) >= _FEWEST_COUNT_MESSAGES, "\n".join(
        f"{message.place} {message.class_name}" for message in good
    )
