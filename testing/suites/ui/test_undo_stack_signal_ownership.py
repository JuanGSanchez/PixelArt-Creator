"""Static ownership check: no ``ui/`` widget connects a bound method to a foreign undo stack.

The rule
========
For every module under ``pixelart_creator/ui/``, a call

    <owner>.<signal>.connect(<slot>)

fails when ALL of these hold:

* ``<signal>`` is one of ``indexChanged``, ``canUndoChanged``, ``canRedoChanged``,
  ``cleanChanged``, ``undoTextChanged``, ``redoTextChanged`` (the signals of
  ``QUndoStack`` and ``QUndoGroup``);
* ``<slot>`` is a BOUND METHOD: ``self.<m>`` or ``<widget>.<m>`` (an attribute
  access), alone or as the first argument of ``partial``.  A lambda, a bare function
  name and a bare name are not bound methods (the lambda shape is the measured-safe
  one: the ``lambda_slot`` case of ``test_undo_stack_teardown_hazard.py``);
* the same CLASS did not create ``<owner>`` as ``QUndoStack(self)`` or
  ``QUndoGroup(self)``.  The owner is established, in this order, from:
  ``self.<attr>`` where EVERY assignment to ``self.<attr>`` in the class is
  ``QUndoStack(self)``/``QUndoGroup(self)``; a local name every assignment to which
  in the enclosing function is such a construction (or ``= self.<attr>`` of an owned
  attribute).  When the owner cannot be established the site FAILS, with the reason
  "owner not established", unless it is on the in-test allow-list below with a stated
  reason.

Why the rule exists: ``Timelapse_Controls.bind_undo_stack`` connects a bound method of
itself to the ``indexChanged`` of a stack it does not own, and the widget's teardown
then crashes the process natively when it holds the stack's last reference (the
parentless-``QUndoStack`` teardown crash; ``test_undo_stack_teardown_hazard.py``
reproduces it).  Because this module runs in
the UI suite, every required ``quality-gate`` check runs it, which is what "fails the
build" means here.

This module is Qt-free: it imports only ``ast``, ``pathlib`` and ``pytest``, and it
overrides the suite's autouse ``theme`` fixture (which builds a ``QApplication``) with
a no-op, because the source text has no theme.

On the unhardened base it is RED at ``timelapse_controls.py:362`` and only there.  The
controls at the end of the module run the SAME ``scan_source`` function over synthetic
source (a positive and several negative shapes), so the detector's verdict on the
real tree is never the only evidence that it can see a violation or can pass one.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, FrozenSet, List, NamedTuple, Optional, Set, Tuple

import pytest

#: ``testing/suites/ui/<this file>`` -> repository root.
_REPO_ROOT = Path(__file__).resolve().parents[3]
_UI_ROOT = _REPO_ROOT / "pixelart_creator" / "ui"

#: The signals of ``QUndoStack`` / ``QUndoGroup`` that the rule covers.
UNDO_SIGNALS: FrozenSet[str] = frozenset(
    {
        "indexChanged",
        "canUndoChanged",
        "canRedoChanged",
        "cleanChanged",
        "undoTextChanged",
        "redoTextChanged",
    }
)
UNDO_CLASSES: FrozenSet[str] = frozenset({"QUndoStack", "QUndoGroup"})

#: A sanity floor: the ui package holds well over this many modules, so a scan that
#: finds fewer has not read the tree (the instrument must not pass on zero input).
_MIN_MODULES_SCANNED = 50

#: Sites the rule would fail but that are accepted, each WITH its reason.
#: Key: (module path relative to the ui folder, enclosing ``Class.method``, owner text).
#: EMPTY on purpose: the one site that needs hardening is hardened in
#: the widget itself, not allow-listed.  An entry needs a non-empty reason, and an entry
#: that matches no site on the tree is itself a failure (``test_allow_list_is_honest``).
ALLOW_LIST: Dict[Tuple[str, str, str], str] = {}


class Site(NamedTuple):
    """One ``<owner>.<signal>.connect(<slot>)`` call on an undo-stack signal."""

    module: str  # path relative to the ui folder, posix separators
    line: int
    scope: str  # enclosing "Class.method" (or "<module>")
    owner: str  # source text of <owner>
    signal: str
    slot: str  # source text of the first argument
    bound_method: bool
    owner_established: bool
    note: str  # why the owner was or was not established

    @property
    def violates(self) -> bool:
        """The rule: a bound method on an owner the class did not create."""
        return self.bound_method and not self.owner_established

    @property
    def key(self) -> Tuple[str, str, str]:
        """The allow-list key of the site."""
        return (self.module, self.scope, self.owner)

    def describe(self) -> str:
        """One line for a failure message, with the file and line of the call."""
        return (
            f"pixelart_creator/ui/{self.module}:{self.line}  in {self.scope}\n"
            f"    {self.owner}.{self.signal}.connect({self.slot})\n"
            f"    owner not established as QUndoStack(self)/QUndoGroup(self): {self.note}"
        )


# --------------------------------------------------------------------------- #
# The detector                                                                #
# --------------------------------------------------------------------------- #


def _undo_constructor_names(tree: ast.AST) -> Set[str]:
    """Names that ``QUndoStack`` / ``QUndoGroup`` go by in this module (import aliases)."""
    names = set(UNDO_CLASSES)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in UNDO_CLASSES and alias.asname:
                    names.add(alias.asname)
    return names


def _is_owned_construction(node: Optional[ast.AST], ctor_names: Set[str]) -> bool:
    """Whether ``node`` is ``QUndoStack(self)`` / ``QUndoGroup(self)`` (parent ``self``)."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    named = (isinstance(func, ast.Name) and func.id in ctor_names) or (
        isinstance(func, ast.Attribute) and func.attr in UNDO_CLASSES
    )
    if not named:
        return False
    parent: Optional[ast.AST] = None
    if node.args:
        parent = node.args[0]
    else:
        for keyword in node.keywords:
            if keyword.arg == "parent":
                parent = keyword.value
    return isinstance(parent, ast.Name) and parent.id == "self"


def _self_attr(node: ast.AST) -> Optional[str]:
    """``self.<attr>`` -> ``attr``; anything else -> None."""
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "self"
    ):
        return node.attr
    return None


def _assignments(body_owner: ast.AST) -> List[Tuple[ast.AST, Optional[ast.AST]]]:
    """Every (target, value) assignment inside ``body_owner`` (Assign and AnnAssign)."""
    found: List[Tuple[ast.AST, Optional[ast.AST]]] = []
    for node in ast.walk(body_owner):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                found.append((target, node.value))
        elif isinstance(node, ast.AnnAssign):
            found.append((node.target, node.value))
        elif isinstance(node, (ast.AugAssign, ast.NamedExpr)):
            found.append((node.target, None))  # an unknown value: never "owned"
    return found


def _owned_self_attrs(cls: ast.ClassDef, ctor_names: Set[str]) -> Set[str]:
    """Attributes of ``self`` every assignment to which, in the class, is an owned stack."""
    by_attr: Dict[str, List[bool]] = {}
    for target, value in _assignments(cls):
        attr = _self_attr(target)
        if attr is not None:
            by_attr.setdefault(attr, []).append(
                _is_owned_construction(value, ctor_names)
            )
    return {attr for attr, verdicts in by_attr.items() if verdicts and all(verdicts)}


def _owned_locals(
    function: ast.AST, owned_attrs: Set[str], ctor_names: Set[str]
) -> Set[str]:
    """Local names every assignment to which, in the function, is owned (or an owned attr)."""
    by_name: Dict[str, List[bool]] = {}
    for target, value in _assignments(function):
        if isinstance(target, ast.Name):
            owned = _is_owned_construction(value, ctor_names)
            if not owned and value is not None:
                attr = _self_attr(value)
                owned = attr is not None and attr in owned_attrs
            by_name.setdefault(target.id, []).append(owned)
    return {name for name, verdicts in by_name.items() if verdicts and all(verdicts)}


def _is_bound_method_slot(arg: ast.AST) -> bool:
    """A bound method: ``self.m`` / ``w.m``, alone or as the first argument of ``partial``."""
    if isinstance(arg, ast.Attribute):
        return True
    if isinstance(arg, ast.Call):
        func = arg.func
        called = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
        if called == "partial" and arg.args:
            return _is_bound_method_slot(arg.args[0])
    return False


def scan_source(source: str, module: str) -> List[Site]:
    """Return every ``<owner>.<undo signal>.connect(<slot>)`` site of ``source``.

    ``module`` is only a label (the path relative to the ui folder).  The function is
    pure: it reads no file.
    """
    tree = ast.parse(source, filename=module)
    ctor_names = _undo_constructor_names(tree)
    sites: List[Site] = []

    def visit(
        node: ast.AST, cls: Optional[ast.ClassDef], func: Optional[ast.AST]
    ) -> None:
        if isinstance(node, ast.ClassDef):
            cls, func = node, None
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            func = node
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "connect"
            and isinstance(node.func.value, ast.Attribute)
            and node.func.value.attr in UNDO_SIGNALS
            and node.args
        ):
            owner_node = node.func.value.value
            owned_attrs = (
                _owned_self_attrs(cls, ctor_names) if cls is not None else set()
            )
            owned_locals = (
                _owned_locals(func, owned_attrs, ctor_names)
                if func is not None
                else set()
            )
            attr = _self_attr(owner_node)
            if attr is not None and attr in owned_attrs:
                established, note = (
                    True,
                    f"self.{attr} is only ever QUndoStack/QUndoGroup(self)",
                )
            elif isinstance(owner_node, ast.Name) and owner_node.id in owned_locals:
                established, note = (
                    True,
                    f"local {owner_node.id} is only ever an owned stack",
                )
            elif attr is not None:
                established, note = False, (
                    f"self.{attr} is not assigned only from QUndoStack/QUndoGroup(self) "
                    f"in this class"
                )
            else:
                established, note = (
                    False,
                    "owner not established (not a self attribute or an owned local)",
                )
            scope = (
                f"{cls.name}.{getattr(func, 'name', '<class body>')}"
                if cls is not None
                else getattr(func, "name", "<module>")
            )
            sites.append(
                Site(
                    module=module,
                    line=node.lineno,
                    scope=scope,
                    owner=ast.unparse(owner_node),
                    signal=node.func.value.attr,
                    slot=ast.unparse(node.args[0]),
                    bound_method=_is_bound_method_slot(node.args[0]),
                    owner_established=established,
                    note=note,
                )
            )
        for child in ast.iter_child_nodes(node):
            visit(child, cls, func)

    visit(tree, None, None)
    return sites


def apply_allow_list(
    sites: List[Site], allow: Dict[Tuple[str, str, str], str]
) -> List[Site]:
    """The violating sites that are not on the allow-list WITH a non-empty reason."""
    return [
        site for site in sites if site.violates and not allow.get(site.key, "").strip()
    ]


def _scan_ui_tree() -> Tuple[List[str], List[Site]]:
    """Scan every ``*.py`` under the ui folder; return (modules, sites)."""
    modules: List[str] = []
    sites: List[Site] = []
    for path in sorted(_UI_ROOT.rglob("*.py")):
        relative = path.relative_to(_UI_ROOT).as_posix()
        modules.append(relative)
        sites.extend(scan_source(path.read_text(encoding="utf-8"), relative))
    return modules, sites


@pytest.fixture
def theme():  # noqa: D401 - overrides the autouse, parametrised conftest fixture
    """Override the suite's autouse ``theme``: this module is Qt-free and theme-free."""
    return None


# --------------------------------------------------------------------------- #
# The check on the real tree                                                  #
# --------------------------------------------------------------------------- #


def test_c_21_no_ui_module_connects_a_bound_method_to_a_foreign_undo_stack():
    """C-21: the rule above holds for every module under ``pixelart_creator/ui/``.

    RED on the unhardened base at ``timelapse_controls.py:362`` and only there: the
    failure message lists every violating site with its file and line.
    """
    modules, sites = _scan_ui_tree()
    assert (
        len(modules) >= _MIN_MODULES_SCANNED
    ), f"only {len(modules)} modules scanned under {_UI_ROOT}: the check read nothing"
    assert (
        sites
    ), "no <owner>.<undo signal>.connect(...) site found at all: the check is blind"
    violations = apply_allow_list(sites, ALLOW_LIST)
    assert not violations, (
        f"{len(violations)} violation(s) among {len(sites)} connect site(s) in "
        f"{len(modules)} modules:\n" + "\n".join(site.describe() for site in violations)
    )


def test_allow_list_is_honest():
    """Every allow-list entry carries a stated reason and matches a real site."""
    _, sites = _scan_ui_tree()
    real_keys = {site.key for site in sites if site.violates}
    for key, reason in ALLOW_LIST.items():
        assert reason.strip(), f"allow-list entry {key} has no stated reason"
        assert (
            key in real_keys
        ), f"allow-list entry {key} matches no violating site (stale)"


# --------------------------------------------------------------------------- #
# Controls: the same detector over synthetic source                           #
# --------------------------------------------------------------------------- #

_UNOWNED_BOUND_METHOD = """
class Widget(QWidget):
    def __init__(self):
        super().__init__()
        self._stack = None

    def bind(self, stack):
        self._stack = stack
        stack.indexChanged.connect(self._on_changed)
"""

_OWNED_ATTRIBUTE = """
class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self._undo_group = QUndoGroup(self)
        self._undo_group.undoTextChanged.connect(self._retranslate)
        self._stack = QUndoStack(self)

    def later(self):
        self._stack.cleanChanged.connect(self._on_clean)
"""

_OWNED_LOCAL = """
class Window(QMainWindow):
    def make(self):
        stack = QUndoStack(self)
        stack.indexChanged.connect(self._on_index)
        return stack
"""


def test_control_positive_a_bound_method_on_a_foreign_stack_is_found():
    """The detector fails the Timelapse_Controls shape (the positive control)."""
    sites = scan_source(_UNOWNED_BOUND_METHOD, "widget.py")
    assert [(s.line, s.violates) for s in sites] == [(9, True)]
    assert apply_allow_list(sites, {}) == sites


def test_control_negative_owned_stacks_are_not_flagged():
    """``QUndoStack(self)`` / ``QUndoGroup(self)`` owners pass, as attribute and as local."""
    for source in (_OWNED_ATTRIBUTE, _OWNED_LOCAL):
        sites = scan_source(source, "window.py")
        assert sites and not any(s.violates for s in sites), [
            s.describe() for s in sites
        ]


def test_control_negative_a_lambda_slot_on_a_foreign_stack_is_not_flagged():
    """The measured-safe shape (a lambda) is not a bound method."""
    source = _UNOWNED_BOUND_METHOD.replace(
        "self._on_changed", "lambda i: self._on_changed(i)"
    )
    sites = scan_source(source, "widget.py")
    assert sites and not any(s.violates for s in sites)


def test_control_positive_a_parentless_or_reassigned_attribute_is_not_owned():
    """``QUndoStack()`` without ``self``, or an attribute also assigned elsewhere, is foreign."""
    parentless = _OWNED_ATTRIBUTE.replace("QUndoStack(self)", "QUndoStack()")
    reassigned = _OWNED_ATTRIBUTE.replace(
        "    def later(self):",
        "    def swap(self, other):\n        self._stack = other\n\n    def later(self):",
    )
    for source in (parentless, reassigned):
        flagged = [s for s in scan_source(source, "window.py") if s.violates]
        assert [s.signal for s in flagged] == ["cleanChanged"], [
            s.describe() for s in flagged
        ]


def test_control_positive_an_import_alias_and_a_partial_are_followed():
    """``QUndoStack as QS`` counts as the owned constructor; ``partial(self.m)`` is bound."""
    aliased = (
        "from PySide6.QtGui import QUndoStack as QS\n"
        "class W:\n"
        "    def __init__(self):\n"
        "        self._s = QS(self)\n"
        "        self._s.indexChanged.connect(self._m)\n"
    )
    assert not any(s.violates for s in scan_source(aliased, "w.py"))
    partial = (
        "class W:\n"
        "    def bind(self, stack):\n"
        "        stack.indexChanged.connect(partial(self._m, 1))\n"
    )
    assert [s.violates for s in scan_source(partial, "w.py")] == [True]


def test_control_other_signals_and_disconnect_are_not_sites():
    """A ``destroyed`` connect and a ``disconnect`` are outside the rule."""
    source = (
        "class W:\n"
        "    def bind(self, stack):\n"
        "        stack.destroyed.connect(self._m)\n"
        "        stack.indexChanged.disconnect(self._m)\n"
    )
    assert scan_source(source, "w.py") == []


def test_control_allow_list_needs_a_stated_reason():
    """A violating site is accepted only by an allow-list entry with a non-empty reason."""
    sites = scan_source(_UNOWNED_BOUND_METHOD, "widget.py")
    key = sites[0].key
    assert apply_allow_list(sites, {key: "a stated reason"}) == []
    assert apply_allow_list(sites, {key: ""}) == sites
    assert apply_allow_list(sites, {key: "   "}) == sites
