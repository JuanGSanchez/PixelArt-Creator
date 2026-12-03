#!/usr/bin/env python
# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Reachability gate: find production objects that only the tests reach.

PURPOSE
    Being covered by tests is not the same as being reached from
    production. A suite can build an object directly and stay green while
    no production code ever wires it: a signal nobody connects, a transport
    only the tests construct, a method nobody calls. This gate reads the
    source with ``ast`` (it never imports the code it scans) and reports
    those objects, one finding per object, in three legs.

    SIGNAL LEG -- ENFORCING -- kind ``signal-not-connected-in-production``.
        A class attribute ``x = Signal(...)`` declared in a scanned package
        with no ``.x.connect(`` call anywhere in production code.

    CLASS LEG -- ENFORCING -- kind ``class-instantiated-only-in-tests``.
        A class that is constructed or subclassed nowhere in production but
        is constructed or subclassed somewhere in test code. A class that is
        referenced nowhere at all is a separate ADVISORY kind,
        ``class-unreferenced``.

    CALLABLE LEG -- ADVISORY -- kind ``callable-not-referenced-in-production``.
        A public function or method with zero production references. This
        leg is reported every run and never fails the gate: dynamic dispatch
        makes its false positives likely, so it advises until its precision
        has been measured.

SCAN ROOTS (established from pyproject.toml, the packaging specs and the
deploy files of this repository; pinned by the suite of this script)
    Scanned packages, where a definition can be a finding
    (``PRODUCTION_ROOTS``):

    * ``pixelart_creator/`` -- the only package in the desktop wheel
      (``[tool.setuptools.packages.find] include = ["pixelart_creator*"]``)
      and the package the three installer specs freeze (``input_file =
      pixelart_creator/__main__.py`` in ``packaging/pysidedeploy-*.spec``).
    * ``sync_backend/`` -- left out of the wheel and the installers on
      purpose (the ``exclude`` list and ``--nofollow-import-to=sync_backend``)
      because it ships by another channel: it is the relay service, copied
      into the service image by ``deploy/Dockerfile`` and run by
      ``deploy/pixelart-sync.service``. It is production code.

    Production entry code, which reaches but defines nothing scanned
    (``PRODUCTION_ENTRY_ROOTS``): ``deploy/`` -- the relay's launcher, run by
    the image's ``CMD`` and by the service unit. Without it the relay's own
    server and store would read as unreached.

    Test code, which never counts as reach (``TEST_ROOTS``): ``testing/``
    (its suites, ``testpaths`` ``testing/suites``, with their helpers and
    fixtures) and ``web_viewer/tests/`` (the second ``testpaths`` entry).

    Neither scanned nor counted: ``web_viewer/`` outside its tests (left out
    of the wheel and the installers; its Python is a development server and
    its shipped part is static JavaScript, outside a Python-only scan), and
    ``scripts/``, ``packaging/`` and ``docs/`` (development tooling, not
    shipped). Every root this scan requires must exist under ``--root``; a
    missing one is an error, never "nothing to check".

WHAT COUNTS AS REACH
    Names are resolved through each module's imports, relative imports,
    package re-exports and module-level aliases, so ``a.b.Foo``,
    ``from a.b import Foo as F`` and a re-export through ``a/__init__.py``
    all name the same class. Code outside the roots above is not read.

    Signal leg: only a production call ``<expr>.x.connect(...)`` or
    ``<expr>.x[...].connect(...)``, matched by the attribute name ``x``.
    Emitting, connecting by a string, ``getattr`` or a name-based
    auto-connection is not reach.

    Class leg: a production call that resolves to the class; ``raise Foo``;
    a production call of a class or static method of the class whose body
    builds the class (``cls(...)`` or ``Foo(...)``); a production subclass;
    a ``[project.scripts]``-style entry point naming the class. A class
    built only inside its own body (it would need an instance first) is not
    reached by that. An enum class counts as constructed where it is
    referenced, because its members are built by the class statement.
    Imports, ``__all__``, annotations, ``isinstance``, decorators, strings
    and passing the class as a value are NOT construction; a class-leg
    finding carries ``production_references`` so a registry or factory
    pattern is easy to recognise for the allowlist. ``Protocol`` and
    ``TypedDict`` classes are type declarations and are not class-leg
    definitions. Only module-level and class-nested classes are defined;
    a class local to a function is not.

    Callable leg: any production reference -- for a method, any attribute
    of the same name in production (receivers are not typed); for a
    module-level function, a resolved name; for both, the string second
    argument of ``getattr``/``hasattr``/``setattr``/``delattr`` or
    ``invokeMethod``, and an entry point. A camelCase method of a class with
    a base outside the scanned packages is taken as a framework override
    (``paintEvent``, ``sizeHint``, ...) and counted in
    ``framework_overrides_assumed``. Names starting with ``_`` (private and
    dunder) are not public and are not defined; nested functions are not
    defined.

BASELINE (known findings the gate does not refuse)
    ``--baseline`` (default ``reachability-baseline.json`` at the repository
    root) is a JSON array of objects with the fields ``backlog``, ``file``,
    ``kind``, ``leg``, ``line`` and ``value``. Each entry is a KNOWN TRUE
    POSITIVE that the gate no longer refuses, and each one cites the
    product-backlog row that tracks it in ``backlog``, an id of the form
    ``M-`` plus three digits. Only enforcing kinds are baselined, because
    the advisory kinds never fail. An entry is matched by
    ``(kind, value, file)`` -- ``value`` is the module-qualified name -- and
    NEVER by line, so an edit above a definition does not churn the file and
    a second unreached ``Foo`` in another module is a new finding. A live
    enforcing finding with no entry is NEW and fails the gate. An entry that
    no longer matches a live finding is STALE and fails the gate too: delete
    it once the object is wired, or edit it after a rename. A missing
    baseline file means every enforcing finding is new; a path that exists
    but is not a regular file (a directory) is an error, not a missing file.
    An entry without a well-formed ``backlog`` id (the whole value, ASCII
    digits only), with an unknown field, an advisory kind or a leg that
    does not match its kind, or a duplicate key, is a schema error.
    ``--write-baseline`` regenerates the file from the live enforcing
    findings and keeps the ``backlog`` id of every entry that still matches;
    an entry it has no id for is written with an empty ``backlog`` and
    listed on stderr, so the file is refused until the id is filled in.
    The new file is written beside the old one and moved over it only once
    it is complete, so a write that fails at any point leaves the previous
    file, and its ids, exactly as they were. Never hand-edit the file's
    structure: regenerate, then fill the ids, then review the diff.

ALLOWLIST (reached-but-invisible objects, never merged with the baseline)
    ``--allowlist`` (default ``reachability-allowlist.json`` at the
    repository root) is a JSON array of ``{"type": <leg>, "value":
    <qualified name>, "reason": <why>}`` objects, ``<leg>`` being
    ``signal``, ``class`` or ``callable``. An entry names an object the AST
    cannot see being reached (dynamic dispatch, a name-based connection, a
    registry): a false positive, not a defect, so it carries a reason and no
    backlog id. Every entry needs a non-empty reason. An allowlisted finding
    never reaches the baseline comparison. A missing allowlist file is not
    an error (a path that exists but is not a regular file is): it is
    reported on stderr as zero entries every run, and the count of findings
    the allowlist actually suppressed is printed every run, even when it is
    zero.

CLI
    python scripts/check_reachability.py [--root .]
        [--allowlist reachability-allowlist.json]
        [--baseline reachability-baseline.json] [--write-baseline]

OUTPUT
    stdout: JSON ``{"findings", "scanned", "allowlist_entries",
    "allowlist_suppressed", "allowlist_suppressed_detail",
    "baseline_entries", "new_findings", "stale_baseline_entries",
    "likely_renames", "advisory_findings"}``. Each finding has ``kind``,
    ``leg``, ``enforcing``, ``file``, ``line``, ``value`` and ``baselined``.
    stderr: a human summary. ``--write-baseline`` prints no JSON.

EXIT CODES
    0 -- no new enforcing finding and no stale baseline entry.
    1 -- a new enforcing finding, or a stale baseline entry.
    2 -- usage, schema, parse or I/O error, including a folder the scan
    cannot list and a baseline it cannot write. ``--write-baseline`` exits
    0 on success and 2 on error.

RUNTIME
    Standard library only; no Qt and nothing from the scanned packages is
    imported. The source syntax is checked by the running interpreter, so
    run it with the Python version the product requires. Deterministic: no
    network, no clock, no randomness; findings are sorted by
    ``(kind, file, line, value)``.
"""

import argparse
import ast
import json
import os
import re
import sys
import tomllib
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterator

PRODUCTION_ROOTS: tuple[str, ...] = ("pixelart_creator", "sync_backend")
PRODUCTION_ENTRY_ROOTS: tuple[str, ...] = ("deploy",)
TEST_ROOTS: tuple[str, ...] = ("testing", "web_viewer/tests")

LEG_SIGNAL = "signal"
LEG_CLASS = "class"
LEG_CALLABLE = "callable"
LEGS: tuple[str, ...] = (LEG_SIGNAL, LEG_CLASS, LEG_CALLABLE)

KIND_SIGNAL = "signal-not-connected-in-production"
KIND_CLASS_TESTS_ONLY = "class-instantiated-only-in-tests"
KIND_CLASS_UNREFERENCED = "class-unreferenced"
KIND_CALLABLE = "callable-not-referenced-in-production"
KIND_LEG: dict[str, str] = {
    KIND_SIGNAL: LEG_SIGNAL,
    KIND_CLASS_TESTS_ONLY: LEG_CLASS,
    KIND_CLASS_UNREFERENCED: LEG_CLASS,
    KIND_CALLABLE: LEG_CALLABLE,
}
ENFORCING_KINDS = frozenset({KIND_SIGNAL, KIND_CLASS_TESTS_ONLY})

# The spelling is the specification's. It is applied with ``fullmatch`` and
# ``re.ASCII``: with ``match``, ``$`` also matches before a final newline
# (``"M-123\n"``), and without ``re.ASCII`` ``\d`` matches any Unicode digit.
BACKLOG_RE = re.compile(r"^M-\d{3}$", re.ASCII)
BASELINE_FIELDS = frozenset({"backlog", "file", "kind", "leg", "line", "value"})
BASELINE_REQUIRED = frozenset({"backlog", "file", "kind", "leg", "value"})
ALLOWLIST_FIELDS = frozenset({"type", "value", "reason"})

ROLE_PRODUCTION = "production"
ROLE_ENTRY = "entry"
ROLE_TEST = "test"

SIGNAL_FACTORY = "Signal"
ENUM_BASES = frozenset({"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag"})
TYPE_ONLY_BASES = frozenset({"Protocol", "TypedDict"})
FACTORY_DECORATORS = frozenset({"classmethod", "staticmethod"})
NAME_LOOKUP_CALLS = frozenset({"getattr", "hasattr", "setattr", "delattr"})
INVOKE_BY_NAME_CALLS = frozenset({"invokeMethod"})
FRAMEWORK_OVERRIDE_RE = re.compile(r"^[a-z][a-z0-9]*[A-Z][A-Za-z0-9]*$")
NESTED_BODY_FIELDS: tuple[str, ...] = ("body", "orelse", "finalbody", "handlers")
SKIP_DIRS = frozenset({"__pycache__"})
PROG = "check_reachability"


class GateError(Exception):
    """A usage, schema, parse or I/O problem: the scan exits 2."""


def _file_present(full: str, label: str) -> bool:
    """Return False when nothing exists at ``full``, True for a regular file.

    Anything else at the path (a directory, a broken link) is an error, not
    a missing file: a missing file has a meaning of its own (zero entries),
    and a wrong path must not be read as that meaning.
    """
    if not os.path.lexists(full):
        return False
    if not os.path.isfile(full):
        raise GateError("%s %s exists but is not a regular file" % (label, full))
    return True


# ---------------------------------------------------------------------------
# Source loading and name resolution.
# ---------------------------------------------------------------------------
@dataclass
class SourceModule:
    """One parsed source file and the names its code can resolve."""

    name: str
    rel: str
    role: str
    is_package: bool
    tree: ast.Module
    names: dict[str, str] = field(default_factory=dict)


def _walk_error(exc: OSError) -> None:
    """Raise for a folder ``os.walk`` cannot list, instead of skipping it."""
    raise GateError("cannot list %s: %r" % (exc.filename, exc)) from exc


def _iter_py_files(base: str) -> Iterator[str]:
    """Yield every ``.py`` file under ``base`` in a deterministic order.

    A folder that cannot be listed is an error: skipping it would hide its
    objects, or what they reach.
    """
    for dirpath, dirnames, filenames in os.walk(base, onerror=_walk_error):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")
        )
        for filename in sorted(filenames):
            if filename.endswith(".py"):
                yield os.path.join(dirpath, filename)


def _module_name(rel: str) -> tuple[str, bool]:
    """Return the dotted module name of a relative path.

    The second value is True when the path is a package ``__init__``.
    """
    parts = rel[: -len(".py")].split("/")
    if parts[-1] == "__init__":
        return ".".join(parts[:-1]), True
    return ".".join(parts), False


def load_modules(root: str) -> tuple[list[SourceModule], dict[str, int]]:
    """Parse every Python file under the declared roots.

    Raises GateError when a required root is missing or a file cannot be
    read or parsed: a scan that skipped a file would report its objects as
    unreached, or hide what reaches them.
    """
    groups = (
        (ROLE_PRODUCTION, PRODUCTION_ROOTS, True),
        (ROLE_ENTRY, PRODUCTION_ENTRY_ROOTS, False),
        (ROLE_TEST, TEST_ROOTS, True),
    )
    modules: list[SourceModule] = []
    counts: dict[str, int] = {ROLE_PRODUCTION: 0, ROLE_ENTRY: 0, ROLE_TEST: 0}
    for role, roots, required in groups:
        for sub in roots:
            base = os.path.join(root, *sub.split("/"))
            if not os.path.isdir(base):
                if required:
                    raise GateError("scan root %s/ not found under --root" % sub)
                continue
            for path in _iter_py_files(base):
                rel = os.path.relpath(path, root).replace("\\", "/")
                try:
                    with open(path, "r", encoding="utf-8") as fh:
                        source = fh.read()
                    tree = ast.parse(source, filename=rel)
                except (OSError, UnicodeDecodeError, SyntaxError) as exc:
                    raise GateError("%s: %r" % (rel, exc)) from exc
                name, is_package = _module_name(rel)
                modules.append(SourceModule(name, rel, role, is_package, tree))
                counts[role] += 1
    return modules, counts


def _module_level_statements(body: list[ast.stmt]) -> Iterator[ast.stmt]:
    """Yield the statements of a module or class body.

    It descends into ``if``/``try``/``with``/loop blocks but never into a
    function or a nested class.
    """
    for stmt in body:
        yield stmt
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for field_name in NESTED_BODY_FIELDS:
            for child in getattr(stmt, field_name, None) or []:
                if isinstance(child, ast.ExceptHandler):
                    yield from _module_level_statements(child.body)
                elif isinstance(child, ast.stmt):
                    yield from _module_level_statements([child])


def _import_base(module: SourceModule, level: int, target: str | None) -> str:
    """Resolve the module an ``import`` or ``from ... import`` refers to.

    Relative imports are resolved against the importing module's package.
    """
    if level == 0:
        return target or ""
    parts = module.name.split(".") if module.name else []
    if not module.is_package:
        parts = parts[:-1]
    if level > 1:
        parts = parts[: max(len(parts) - (level - 1), 0)]
    if target:
        parts = parts + target.split(".")
    return ".".join(parts)


def _import_bindings(module: SourceModule, node: ast.stmt) -> list[tuple[str, str]]:
    """Return ``(local name, dotted target)`` for each name an import binds."""
    bindings: list[tuple[str, str]] = []
    if isinstance(node, ast.Import):
        for alias in node.names:
            if alias.asname:
                bindings.append((alias.asname, alias.name))
            else:
                head = alias.name.split(".")[0]
                bindings.append((head, head))
    elif isinstance(node, ast.ImportFrom):
        base = _import_base(module, node.level, node.module)
        for alias in node.names:
            if alias.name == "*":
                continue
            target = "%s.%s" % (base, alias.name) if base else alias.name
            bindings.append((alias.asname or alias.name, target))
    return bindings


def _resolve(expr: ast.expr, names: dict[str, str]) -> str | None:
    """Resolve a ``Name`` or an attribute chain to a dotted name.

    Return None when the head of the chain is not a name the module binds.
    """
    if isinstance(expr, ast.Name):
        return names.get(expr.id)
    if isinstance(expr, ast.Attribute):
        base = _resolve(expr.value, names)
        return "%s.%s" % (base, expr.attr) if base else None
    return None


def canonical(dotted: str, aliases: dict[str, str]) -> str:
    """Follow re-exports and module-level aliases to the defining name."""
    seen: set[str] = set()
    while dotted not in seen:
        seen.add(dotted)
        parts = dotted.split(".")
        for i in range(len(parts), 0, -1):
            prefix = ".".join(parts[:i])
            target = aliases.get(prefix)
            if target is not None and target != prefix:
                dotted = ".".join([target, *parts[i:]])
                break
        else:
            return dotted
    return dotted


def build_name_tables(modules: list[SourceModule]) -> tuple[dict[str, str], int]:
    """Fill each module's name table and return the cross-module alias map.

    The map holds ``"pkg.Name" -> target`` for every module-level import and
    alias. The second value is the number of star imports in production
    code, which cannot be resolved.
    """
    aliases: dict[str, str] = {}
    star_imports = 0
    for module in modules:
        names: dict[str, str] = {}
        for stmt in _module_level_statements(module.tree.body):
            if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                for local, target in _import_bindings(module, stmt):
                    names[local] = target
                    qualified = "%s.%s" % (module.name, local)
                    if module.name and qualified != target:
                        aliases[qualified] = target
            elif isinstance(
                stmt, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                names[stmt.name] = "%s.%s" % (module.name, stmt.name)
        for node in ast.walk(module.tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for local, target in _import_bindings(module, node):
                    names.setdefault(local, target)
                if (
                    isinstance(node, ast.ImportFrom)
                    and any(a.name == "*" for a in node.names)
                    and module.role != ROLE_TEST
                ):
                    star_imports += 1
        for stmt in _module_level_statements(module.tree.body):
            if (
                isinstance(stmt, ast.Assign)
                and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)
                and isinstance(stmt.value, (ast.Name, ast.Attribute))
            ):
                alias_target = _resolve(stmt.value, names)
                local = stmt.targets[0].id
                if alias_target and alias_target != "%s.%s" % (module.name, local):
                    names[local] = alias_target
                    aliases["%s.%s" % (module.name, local)] = alias_target
        module.names = names
    return aliases, star_imports


# ---------------------------------------------------------------------------
# Definitions: what can be a finding (scanned packages only).
# ---------------------------------------------------------------------------
@dataclass
class Definition:
    """A signal, class or public callable declared in a scanned package."""

    leg: str
    ident: str
    name: str
    file: str
    line: int
    owner: str | None = None


@dataclass
class ClassInfo:
    """A class definition plus what the usage pass needs to know about it."""

    defn: Definition
    module: SourceModule
    node: ast.ClassDef
    base_ids: list[str | None]
    base_names: list[str]
    factories: set[str] = field(default_factory=set)
    is_enum: bool = False
    type_only: bool = False
    external_base: bool = False


@dataclass
class Definitions:
    """Every definition of the three legs, keyed by qualified name."""

    signals: dict[str, Definition] = field(default_factory=dict)
    classes: dict[str, ClassInfo] = field(default_factory=dict)
    callables: dict[str, Definition] = field(default_factory=dict)


def _base_expr(expr: ast.expr) -> ast.expr:
    """Strip a generic subscription: ``Base[T]`` -> ``Base``."""
    return expr.value if isinstance(expr, ast.Subscript) else expr


def _last_name(expr: ast.expr) -> str:
    """Return the last segment of a name or attribute chain, or ``""``."""
    if isinstance(expr, ast.Name):
        return expr.id
    if isinstance(expr, ast.Attribute):
        return expr.attr
    return ""


def _is_signal_call(value: ast.expr | None) -> bool:
    """Return True for ``Signal(...)`` or ``<module>.Signal(...)``."""
    return isinstance(value, ast.Call) and _last_name(value.func) == SIGNAL_FACTORY


def _decorator_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """Return the last name of each decorator (``@a.b(...)`` -> ``b``)."""
    out: set[str] = set()
    for dec in node.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        out.add(_last_name(target))
    return out


def collect_definitions(
    modules: list[SourceModule], aliases: dict[str, str]
) -> Definitions:
    """Collect the definitions of every production-package module."""
    defs = Definitions()

    def visit_body(
        module: SourceModule, body: list[ast.stmt], prefix: str, owner: str | None
    ) -> None:
        for stmt in _module_level_statements(body):
            if isinstance(stmt, ast.ClassDef):
                ident = "%s.%s" % (prefix, stmt.name)
                bases = [_base_expr(b) for b in stmt.bases]
                base_ids: list[str | None] = []
                for base in bases:
                    resolved = _resolve(base, module.names)
                    base_ids.append(canonical(resolved, aliases) if resolved else None)
                defn = Definition(
                    LEG_CLASS, ident, stmt.name, module.rel, stmt.lineno, owner
                )
                defs.classes.setdefault(
                    ident,
                    ClassInfo(
                        defn, module, stmt, base_ids, [_last_name(b) for b in bases]
                    ),
                )
                visit_body(module, stmt.body, ident, ident)
            elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not stmt.name.startswith("_"):
                    ident = "%s.%s" % (prefix, stmt.name)
                    defs.callables.setdefault(
                        ident,
                        Definition(
                            LEG_CALLABLE,
                            ident,
                            stmt.name,
                            module.rel,
                            stmt.lineno,
                            owner,
                        ),
                    )
            elif owner is not None and isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                if not _is_signal_call(stmt.value):
                    continue
                targets = (
                    stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                )
                for target in targets:
                    if isinstance(target, ast.Name):
                        ident = "%s.%s" % (owner, target.id)
                        defs.signals.setdefault(
                            ident,
                            Definition(
                                LEG_SIGNAL,
                                ident,
                                target.id,
                                module.rel,
                                stmt.lineno,
                                owner,
                            ),
                        )

    for module in modules:
        if module.role == ROLE_PRODUCTION:
            visit_body(module, module.tree.body, module.name, None)
    _classify_classes(defs, aliases)
    return defs


def _classify_classes(defs: Definitions, aliases: dict[str, str]) -> None:
    """Mark factory methods, enums, type-only classes and external bases.

    A class has an external base when one of its bases lies outside the
    scanned packages. Enum and external-base marks pass to subclasses.
    """
    classes = defs.classes
    for ident, info in classes.items():
        info.type_only = any(n in TYPE_ONLY_BASES for n in info.base_names)
        info.is_enum = any(n in ENUM_BASES for n in info.base_names)
        info.external_base = any(
            base_id not in classes and name != "object"
            for base_id, name in zip(info.base_ids, info.base_names)
        )
        for stmt in _module_level_statements(info.node.body):
            if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            decorators = _decorator_names(stmt)
            if not decorators & FACTORY_DECORATORS:
                continue
            for node in ast.walk(stmt):
                if not isinstance(node, ast.Call):
                    continue
                func = _base_expr(node.func)
                if isinstance(func, ast.Name) and func.id == "cls":
                    info.factories.add(stmt.name)
                    break
                resolved = _resolve(func, info.module.names)
                if resolved and canonical(resolved, aliases) == ident:
                    info.factories.add(stmt.name)
                    break
    changed = True
    while changed:
        changed = False
        for info in classes.values():
            for base_id in info.base_ids:
                parent = classes.get(base_id) if base_id else None
                if parent is None:
                    continue
                if parent.is_enum and not info.is_enum:
                    info.is_enum = changed = True
                if parent.external_base and not info.external_base:
                    info.external_base = changed = True


# ---------------------------------------------------------------------------
# Usage: what production code and test code reach.
# ---------------------------------------------------------------------------
@dataclass
class Usage:
    """Record what one side, production or test, reaches.

    That is what it constructs, subclasses, references and connects.
    """

    constructed: set[str] = field(default_factory=set)
    subclassed: set[str] = field(default_factory=set)
    refs: Counter[str] = field(default_factory=Counter)
    attrs: set[str] = field(default_factory=set)
    strings: set[str] = field(default_factory=set)
    connected: set[str] = field(default_factory=set)


class _UsageVisitor(ast.NodeVisitor):
    """Record the reach one module contributes to its side's Usage."""

    def __init__(
        self,
        module: SourceModule,
        aliases: dict[str, str],
        classes: dict[str, ClassInfo],
        usage: Usage,
    ) -> None:
        self.module = module
        self.aliases = aliases
        self.classes = classes
        self.usage = usage
        self.scope: list[str] = [module.name]
        self.enclosing: list[str] = []

    def _canon(self, expr: ast.expr) -> str | None:
        resolved = _resolve(_base_expr(expr), self.module.names)
        return canonical(resolved, self.aliases) if resolved else None

    def _construct(self, target: str | None) -> None:
        if target is None:
            return
        if target in self.classes:
            if target not in self.enclosing:
                self.usage.constructed.add(target)
            return
        owner, _sep, method = target.rpartition(".")
        info = self.classes.get(owner)
        if info is not None and method in info.factories:
            if owner not in self.enclosing:
                self.usage.constructed.add(owner)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for base in node.bases:
            target = self._canon(base)
            if target in self.classes:
                self.usage.subclassed.add(target)
        self.scope.append(node.name)
        ident = ".".join(self.scope)
        self.enclosing.append(ident)
        self.generic_visit(node)
        self.enclosing.pop()
        self.scope.pop()

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        self._construct(self._canon(func))
        if isinstance(func, ast.Attribute) and func.attr == "connect":
            signal = _base_expr(func.value)
            if isinstance(signal, ast.Attribute):
                self.usage.connected.add(signal.attr)
        by_name = (isinstance(func, ast.Name) and func.id in NAME_LOOKUP_CALLS) or (
            isinstance(func, ast.Attribute) and func.attr in INVOKE_BY_NAME_CALLS
        )
        if by_name and len(node.args) >= 2:
            arg = node.args[1]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                self.usage.strings.add(arg.value)
        self.generic_visit(node)

    def visit_Raise(self, node: ast.Raise) -> None:
        if node.exc is not None and not isinstance(node.exc, ast.Call):
            self._construct(self._canon(node.exc))
        self.generic_visit(node)

    def _reference(self, node: ast.expr) -> None:
        target = self._canon(node)
        if target is not None and target not in self.enclosing:
            self.usage.refs[target] += 1

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load):
            self._reference(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.usage.attrs.add(node.attr)
        self._reference(node)
        self.generic_visit(node)


def collect_usage(
    modules: list[SourceModule], aliases: dict[str, str], defs: Definitions
) -> tuple[Usage, Usage]:
    """Return (production usage, test usage).

    Production usage includes the production entry code. Test code is kept
    apart and never counts as reach.
    """
    production = Usage()
    tests = Usage()
    for module in modules:
        usage = tests if module.role == ROLE_TEST else production
        _UsageVisitor(module, aliases, defs.classes, usage).visit(module.tree)
    for ident, info in defs.classes.items():
        if info.is_enum:
            if production.refs[ident]:
                production.constructed.add(ident)
            if tests.refs[ident]:
                tests.constructed.add(ident)
    return production, tests


def load_entry_points(root: str, aliases: dict[str, str]) -> tuple[set[str], str]:
    """Return the qualified names ``pyproject.toml`` declares as entry points.

    The groups read are ``[project.scripts]``, ``[project.gui-scripts]`` and
    every ``[project.entry-points.*]`` group.
    """
    path = os.path.join(root, "pyproject.toml")
    if not _file_present(path, "pyproject.toml"):
        return set(), "pyproject.toml not found (0 entry points)"
    try:
        with open(path, "rb") as fh:
            data: dict[str, Any] = tomllib.load(fh)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise GateError("pyproject.toml: %r" % exc) from exc
    project = data.get("project")
    project = project if isinstance(project, dict) else {}
    groups: list[Any] = [project.get("scripts"), project.get("gui-scripts")]
    extra = project.get("entry-points")
    if isinstance(extra, dict):
        groups.extend(extra.values())
    found: set[str] = set()
    for group in groups:
        if not isinstance(group, dict):
            continue
        for value in group.values():
            if not isinstance(value, str):
                continue
            target = value.split("[", 1)[0].strip()
            module, _sep, attr = target.partition(":")
            dotted = "%s.%s" % (module.strip(), attr.strip()) if attr else target
            found.add(canonical(dotted, aliases))
    return found, "%d entry point(s)" % len(found)


# ---------------------------------------------------------------------------
# Findings.
# ---------------------------------------------------------------------------
def _finding(kind: str, defn: Definition, **extra: Any) -> dict[str, Any]:
    finding: dict[str, Any] = {
        "kind": kind,
        "leg": KIND_LEG[kind],
        "enforcing": kind in ENFORCING_KINDS,
        "file": defn.file,
        "line": defn.line,
        "value": defn.ident,
    }
    finding.update(extra)
    return finding


def compute_findings(
    defs: Definitions, production: Usage, tests: Usage, entry_points: set[str]
) -> tuple[list[dict[str, Any]], int]:
    """Apply the three legs.

    Return the findings and the number of framework overrides assumed
    reached.
    """
    findings: list[dict[str, Any]] = []
    for signal in defs.signals.values():
        if signal.name not in production.connected:
            findings.append(_finding(KIND_SIGNAL, signal))
    for ident, info in defs.classes.items():
        if info.type_only:
            continue
        if (
            ident in entry_points
            or ident in production.constructed
            or ident in production.subclassed
        ):
            continue
        if ident in tests.constructed or ident in tests.subclassed:
            findings.append(
                _finding(
                    KIND_CLASS_TESTS_ONLY,
                    info.defn,
                    production_references=production.refs[ident],
                )
            )
        elif not production.refs[ident] and not tests.refs[ident]:
            findings.append(_finding(KIND_CLASS_UNREFERENCED, info.defn))
    overrides = 0
    for ident, fn in defs.callables.items():
        reached = (
            ident in entry_points
            or production.refs[ident] > 0
            or fn.name in production.strings
        )
        if fn.owner is not None:
            reached = reached or fn.name in production.attrs
        if reached:
            continue
        owner = defs.classes.get(fn.owner) if fn.owner else None
        if (
            owner is not None
            and owner.external_base
            and FRAMEWORK_OVERRIDE_RE.fullmatch(fn.name)
        ):
            overrides += 1
            continue
        in_tests = tests.refs[ident] > 0 or (
            fn.owner is not None and fn.name in tests.attrs
        )
        findings.append(_finding(KIND_CALLABLE, fn, referenced_in_tests=in_tests))
    findings.sort(key=lambda f: (f["kind"], f["file"], f["line"], f["value"]))
    return findings, overrides


def scan(root: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run the whole scan under ``root``; return (findings, scanned)."""
    modules, counts = load_modules(root)
    aliases, star_imports = build_name_tables(modules)
    defs = collect_definitions(modules, aliases)
    production, tests = collect_usage(modules, aliases, defs)
    entry_points, entry_note = load_entry_points(root, aliases)
    findings, overrides = compute_findings(defs, production, tests, entry_points)
    scanned: dict[str, Any] = {
        "production_roots": list(PRODUCTION_ROOTS),
        "production_entry_roots": list(PRODUCTION_ENTRY_ROOTS),
        "test_roots": list(TEST_ROOTS),
        "files": counts,
        "definitions": {
            LEG_SIGNAL: len(defs.signals),
            LEG_CLASS: len(defs.classes),
            LEG_CALLABLE: len(defs.callables),
        },
        "entry_points": entry_note,
        "framework_overrides_assumed": overrides,
        "unresolved_star_imports": star_imports,
    }
    return findings, scanned


# ---------------------------------------------------------------------------
# Allowlist and baseline.
# ---------------------------------------------------------------------------
def _resolve_path(root: str, path: str) -> str:
    return path if os.path.isabs(path) else os.path.join(root, path)


def _read_json_array(full: str, label: str) -> list[Any]:
    try:
        with open(full, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise GateError("%s unreadable: %r" % (label, exc)) from exc
    if not isinstance(data, list):
        raise GateError("%s must be a JSON array" % label)
    return data


def load_allowlist(root: str, path: str) -> tuple[set[tuple[str, str]], str]:
    """Load the optional allowlist.

    A missing file is zero entries, reported. A malformed entry is a schema
    error, never a silent skip.
    """
    full = _resolve_path(root, path)
    if not _file_present(full, "allowlist"):
        return set(), "not found (0 entries) -- %s" % full
    allowed: set[tuple[str, str]] = set()
    for i, entry in enumerate(_read_json_array(full, "allowlist")):
        where = "allowlist entry %d" % i
        if not isinstance(entry, dict):
            raise GateError("%s is not an object" % where)
        unknown = set(entry) - ALLOWLIST_FIELDS
        if unknown:
            raise GateError("%s has unknown field(s) %s" % (where, sorted(unknown)))
        leg, value, reason = entry.get("type"), entry.get("value"), entry.get("reason")
        if leg not in LEGS:
            raise GateError("%s: type must be one of %s" % (where, list(LEGS)))
        if not isinstance(value, str) or not value:
            raise GateError("%s: value must be a non-empty string" % where)
        if not isinstance(reason, str) or not reason.strip():
            raise GateError("%s: a non-empty reason is required" % where)
        allowed.add((leg, value))
    return allowed, "%d entries" % len(allowed)


def finding_key(item: dict[str, Any]) -> tuple[Any, Any, Any]:
    """Return the identity of a finding or baseline entry: kind, value, file.

    The line is never part of it.
    """
    return (item.get("kind"), item.get("value"), item.get("file"))


def validate_baseline_entry(entry: Any, where: str) -> dict[str, Any]:
    """Return the entry if it satisfies the baseline schema, else raise."""
    if not isinstance(entry, dict):
        raise GateError("%s is not an object" % where)
    unknown = set(entry) - BASELINE_FIELDS
    if unknown:
        raise GateError("%s has unknown field(s) %s" % (where, sorted(unknown)))
    missing = BASELINE_REQUIRED - set(entry)
    if missing:
        raise GateError("%s lacks field(s) %s" % (where, sorted(missing)))
    kind = entry["kind"]
    if kind not in ENFORCING_KINDS:
        raise GateError(
            "%s: kind %r is not an enforcing kind (only %s are baselined)"
            % (where, kind, sorted(ENFORCING_KINDS))
        )
    if entry["leg"] != KIND_LEG[kind]:
        raise GateError(
            "%s: leg %r does not match kind %r" % (where, entry["leg"], kind)
        )
    for name in ("file", "value"):
        if not isinstance(entry[name], str) or not entry[name]:
            raise GateError("%s: %s must be a non-empty string" % (where, name))
    line = entry.get("line")
    if line is not None and (not isinstance(line, int) or isinstance(line, bool)):
        raise GateError("%s: line must be an integer" % where)
    backlog = entry["backlog"]
    if not isinstance(backlog, str) or not BACKLOG_RE.fullmatch(backlog):
        raise GateError(
            "%s: backlog %r must match %s" % (where, backlog, BACKLOG_RE.pattern)
        )
    return entry


def load_baseline(root: str, path: str) -> tuple[list[dict[str, Any]], str]:
    """Load and validate the baseline.

    A missing file is zero entries, so every enforcing finding is new. Any
    schema problem raises.
    """
    full = _resolve_path(root, path)
    if not _file_present(full, "baseline"):
        return [], "not found (0 entries) -- %s" % full
    entries: list[dict[str, Any]] = []
    seen: set[tuple[Any, Any, Any]] = set()
    for i, raw in enumerate(_read_json_array(full, "baseline")):
        entry = validate_baseline_entry(raw, "baseline entry %d" % i)
        key = finding_key(entry)
        if key in seen:
            raise GateError("baseline entry %d duplicates key %r" % (i, key))
        seen.add(key)
        entries.append(entry)
    return entries, "%d entries" % len(entries)


def _replace_file(full: str, data: bytes, label: str) -> None:
    """Write ``data`` to ``full`` so that a failure leaves ``full`` untouched.

    The bytes go to a temporary file in the same folder, named after the
    target (``.<name>.write-baseline.tmp``), which is flushed to disk and
    then moved over the target with ``os.replace``. Until that move the
    target is never opened for writing, so a write that fails at any point
    (a full disk, a failed flush or close, a denied replace) leaves the
    previous file byte for byte and its backlog ids with it. The move is
    atomic on POSIX; on Windows it is a single replacing rename, which fails
    rather than half-writes when the target is read-only or held open.

    The temporary name is fixed, not random, so a temporary file left by a
    run that was killed outright is overwritten and moved away by the next
    run instead of accumulating. Two writers of the same baseline at once
    are not supported. The temporary file is removed on every failure this
    process can still act on; if even that removal fails, the error names
    the file left behind. Something at the temporary name that cannot be
    opened for writing (a folder, a read-only file) was not made by this
    run, so it is named in the error and left alone. Nothing is written
    outside the target's folder.
    """
    folder, name = os.path.split(full)
    temp = os.path.join(folder, ".%s.write-baseline.tmp" % name)
    opened = False
    try:
        with open(temp, "wb") as fh:
            opened = True
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(temp, full)
    except BaseException as exc:
        note = ""
        if not opened:
            note = "; cannot create temporary file %s" % temp
        elif os.path.lexists(temp):
            try:
                os.remove(temp)
            except OSError as rm_exc:
                note = "; temporary file %s left behind: %r" % (temp, rm_exc)
        if isinstance(exc, OSError):
            raise GateError(
                "%s %s not written, previous file unchanged: %r%s"
                % (label, full, exc, note)
            ) from exc
        raise


def write_baseline(
    root: str, path: str, findings: list[dict[str, Any]]
) -> tuple[int, list[dict[str, Any]], int]:
    """Regenerate the baseline from the live enforcing findings.

    The backlog id of every existing entry that still matches is kept.

    Returns (entries written, entries written without an id, existing
    entries dropped because nothing live matches them). An unreadable
    existing file is an error rather than overwritten, because its ids
    would be lost. A failed write (a missing folder, a directory at the
    path, a denied write) is an error too, never a finding, and it leaves
    the existing file as it was (see ``_replace_file``).
    """
    full = _resolve_path(root, path)
    carried: dict[tuple[Any, Any, Any], str] = {}
    if _file_present(full, "baseline"):
        for entry in _read_json_array(full, "baseline"):
            if isinstance(entry, dict):
                backlog = entry.get("backlog")
                carried[finding_key(entry)] = (
                    backlog if isinstance(backlog, str) else ""
                )
    written: dict[tuple[Any, Any, Any], dict[str, Any]] = {}
    for f in findings:
        if not f["enforcing"]:
            continue
        key = finding_key(f)
        if key in written:
            continue
        written[key] = {
            "backlog": carried.get(key, ""),
            "file": f["file"],
            "kind": f["kind"],
            "leg": f["leg"],
            "line": f["line"],
            "value": f["value"],
        }
    entries = sorted(written.values(), key=lambda e: (e["kind"], e["value"], e["file"]))
    text = json.dumps(entries, indent=2, sort_keys=True) + "\n"
    _replace_file(full, text.encode("utf-8"), "baseline")
    without_id = [e for e in entries if not BACKLOG_RE.fullmatch(e["backlog"])]
    dropped = len(set(carried) - set(written))
    return len(entries), without_id, dropped


# ---------------------------------------------------------------------------
# Entry point.
# ---------------------------------------------------------------------------
def _err(message: str) -> None:
    sys.stderr.write("%s: %s\n" % (PROG, message))


def _report_failures(
    new_findings: list[dict[str, Any]],
    stale: list[dict[str, Any]],
    renames: list[dict[str, Any]],
) -> None:
    if renames:
        _err(
            "%d LIKELY RENAME/MOVE pair(s) -- a baselined object's name changed "
            "in the same file and kind. Fix: edit the existing entry's value "
            "(keep its backlog id); do not add a second entry." % len(renames)
        )
        for r in renames:
            _err(
                "  RENAME? kind=%s file=%s stale-value=%r new-value=%r"
                % (r["kind"], r["file"], r["stale_value"], r["new_value"])
            )
    if new_findings:
        _err(
            "%d NEW enforcing finding(s) not in the baseline. Each is either "
            "an object production never reaches: wire it, remove it, or record "
            "it as known debt with its backlog row; or reached in a way this "
            "scan cannot see: allowlist it with a reason." % len(new_findings)
        )
        for f in new_findings:
            _err(
                "  NEW  kind=%s file=%s:%d value=%s"
                % (f["kind"], f["file"], f["line"], f["value"])
            )
    if stale:
        _err(
            "%d STALE baseline entr%s -- no live finding matches. Delete the "
            "entry if the object is now reached or gone, or edit it after a "
            "rename. A stale entry fails the gate, because an unpruned "
            "baseline would quietly re-permit the same defect later."
            % (len(stale), "y" if len(stale) == 1 else "ies")
        )
        for e in stale:
            _err(
                "  STALE kind=%s file=%s value=%s (recorded at line %s)"
                % (e.get("kind"), e.get("file"), e.get("value"), e.get("line", "?"))
            )


def run(args: argparse.Namespace) -> int:
    """Run the gate for parsed arguments and return the exit code."""
    if not os.path.isdir(args.root):
        raise GateError("root not found: %s" % args.root)
    allowed, allow_note = load_allowlist(args.root, args.allowlist)
    _err("allowlist %s: %s" % (args.allowlist, allow_note))

    live, scanned = scan(args.root)
    suppressed = [f for f in live if (f["leg"], f["value"]) in allowed]
    findings = [f for f in live if (f["leg"], f["value"]) not in allowed]
    suppressed_detail = {
        leg: sorted({f["value"] for f in suppressed if f["leg"] == leg}) for leg in LEGS
    }

    if args.write_baseline:
        n, without_id, dropped = write_baseline(args.root, args.baseline, findings)
        _err(
            "--write-baseline wrote %d entr%s to %s (%d previous entr%s dropped)"
            % (
                n,
                "y" if n == 1 else "ies",
                args.baseline,
                dropped,
                "y" if dropped == 1 else "ies",
            )
        )
        if without_id:
            _err(
                "%d entr%s need a backlog id (M- plus three digits) before the "
                "gate accepts the file:"
                % (len(without_id), "y" if len(without_id) == 1 else "ies")
            )
            for e in without_id:
                _err(
                    "  NO-ID kind=%s file=%s value=%s"
                    % (e["kind"], e["file"], e["value"])
                )
        return 0

    baseline, baseline_note = load_baseline(args.root, args.baseline)
    _err("baseline %s: %s" % (args.baseline, baseline_note))
    baseline_keys = {finding_key(e) for e in baseline}
    enforcing = [f for f in findings if f["enforcing"]]
    live_keys = {finding_key(f) for f in enforcing}
    for f in findings:
        f["baselined"] = f["enforcing"] and finding_key(f) in baseline_keys
    new_findings = [f for f in enforcing if not f["baselined"]]
    stale = [e for e in baseline if finding_key(e) not in live_keys]
    renames = [
        {
            "kind": f["kind"],
            "file": e["file"],
            "stale_value": e["value"],
            "new_value": f["value"],
        }
        for e in stale
        for f in new_findings
        if f["kind"] == e["kind"] and f["file"] == e["file"]
    ]
    advisory = Counter(f["kind"] for f in findings if not f["enforcing"])

    print(
        json.dumps(
            {
                "findings": findings,
                "scanned": scanned,
                "allowlist_entries": len(allowed),
                "allowlist_suppressed": len(suppressed),
                "allowlist_suppressed_detail": suppressed_detail,
                "baseline_entries": len(baseline),
                "new_findings": new_findings,
                "stale_baseline_entries": stale,
                "likely_renames": renames,
                "advisory_findings": dict(sorted(advisory.items())),
            },
            indent=2,
            sort_keys=True,
        )
    )
    _err(
        "allowlist suppressed %d finding(s) (%s)"
        % (
            len(suppressed),
            ", ".join("%s=%d" % (leg, len(suppressed_detail[leg])) for leg in LEGS),
        )
    )
    _err(
        "%d enforcing finding(s), %d already baselined; advisory: %s"
        % (
            len(enforcing),
            len(enforcing) - len(new_findings),
            ", ".join("%s=%d" % kv for kv in sorted(advisory.items())) or "none",
        )
    )
    if not new_findings and not stale:
        _err("clean (baseline current).")
        return 0
    _report_failures(new_findings, stale, renames)
    return 1


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line interface, in the shape of the root gates."""
    parser = argparse.ArgumentParser(
        description=(
            "Reachability gate: report signals never connected in production, "
            "classes built only by tests (both enforcing) and public callables "
            "production never references (advisory)."
        )
    )
    parser.add_argument("--root", default=".")
    parser.add_argument("--allowlist", default="reachability-allowlist.json")
    parser.add_argument("--baseline", default="reachability-baseline.json")
    parser.add_argument(
        "--write-baseline",
        action="store_true",
        help=(
            "Regenerate --baseline from the live enforcing (post-allowlist) "
            "findings, keeping existing backlog ids, and exit without the "
            "ratchet comparison."
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, run the gate and map errors to exit code 2."""
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except GateError as exc:
        _err("error: %s" % exc)
        if not args.write_baseline:
            print(json.dumps({"error": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
