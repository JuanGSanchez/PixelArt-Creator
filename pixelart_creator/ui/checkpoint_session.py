# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Each tab's checkpoints, and the jump back to one of them.

``REQ-P6-LOGIC-035``, ``REQ-P6-UI-037`` (ADR-0054). A tab is known by its undo
stack, which it keeps for as long as it is open. A checkpoint also remembers the
line it was made on, as the caller's mark for it. The store, the rule on how many
jumps go, the snapshot format and the exchange of two documents all belong to
``logic/`` and ``data/``; this module puts them in order around the stack. It
shows nothing: the caller asks the user and reports a failure.
"""

from __future__ import annotations

import json
from typing import Callable

from PySide6.QtGui import QUndoStack

from pixelart_creator.data import snapshot_store
from pixelart_creator.logic.checkpoint import (
    Checkpoint,
    CheckpointStore,
    jumps_to_remove,
)
from pixelart_creator.logic.content_hash import canonical_json_bytes
from pixelart_creator.logic.document import Document
from pixelart_creator.ui.commands import (
    CheckpointJumpCommand,
    RebindCallback,
    drop_oldest_entries,
    entry_of,
)

#: Stable keys of the two transitions, stored as a checkpoint's ``label``. They
#: are not shown: whoever lists the checkpoints turns them into words.
LABEL_TO_INDEXED = "to_indexed"
LABEL_TO_RGBA = "to_rgba"

#: Asked before a jump that needs the user's word: whether edits made after the
#: checkpoint leave the drawing, and whether the oldest undo steps will go.
ConfirmCallback = Callable[[bool, bool], bool]


class Checkpoint_Session:
    """The checkpoints of every open tab, and the jumps made to them."""

    def __init__(self) -> None:
        """Start with no tab."""
        self._stores: dict[QUndoStack, CheckpointStore] = {}
        #: Checkpoint id -> mark of the line it was made on, for each tab.
        self._lines: dict[QUndoStack, dict[int, object]] = {}
        #: The tabs in which the line on screen has been replaced.
        self._switched: set[QUndoStack] = set()

    def checkpoints(self, stack: QUndoStack, line: object) -> tuple[Checkpoint, ...]:
        """Return the checkpoints a tab made on one line, oldest first.

        Args:
            stack: The tab's undo stack.
            line: The mark of the line; compared by identity.
        """
        store = self._stores.get(stack)
        if store is None:
            return ()
        lines = self._lines.get(stack, {})
        return tuple(
            record for record in store.checkpoints if lines.get(record.id) is line
        )

    def take(
        self, stack: QUndoStack, document: Document, label: str, line: object
    ) -> int:
        """Store ``document`` as it is now and return the checkpoint's id.

        Args:
            stack: The tab's undo stack.
            document: The document to keep; not changed.
            label: Stable key of the transition about to be made.
            line: The mark of the line on screen.

        Returns:
            The id of the new checkpoint.

        Raises:
            MemoryError: If there is no memory to make the checkpoint.
            ValueError: If the document cannot be written down.
        """
        snapshot, blobs = snapshot_store.snapshot_of(document)
        store = self._stores.get(stack) or CheckpointStore()
        record = store.add_transition(label, canonical_json_bytes(snapshot), blobs)
        self._stores[stack] = store
        self._lines.setdefault(stack, {})[record.id] = line
        return record.id

    def branch_switched(self, stack: QUndoStack) -> None:
        """Note that a tab's drawing was replaced by a branch switch or merge.

        From now on every jump of that tab asks first.
        """
        self._switched.add(stack)

    def discard(self, stack: QUndoStack) -> None:
        """Forget the checkpoints of a tab that is closed."""
        self._stores.pop(stack, None)
        self._lines.pop(stack, None)
        self._switched.discard(stack)

    def asks_about_edits(self, stack: QUndoStack, checkpoint_id: int) -> bool:
        """Whether the drawing holds edits made after the checkpoint.

        It holds none when the last applied step is the conversion that made the
        checkpoint or a jump to it, or when that conversion is the next step to
        redo. After a branch switch or merge the history no longer tells, so
        it is always taken to hold some.
        """
        if stack in self._switched:
            return True
        index = stack.index()
        if index > 0:
            last = entry_of(stack.command(index - 1))
            if getattr(last, "checkpoint_id", None) == checkpoint_id:
                return False
        if index < stack.count():
            following = entry_of(stack.command(index))
            if (
                not isinstance(following, CheckpointJumpCommand)
                and getattr(following, "checkpoint_id", None) == checkpoint_id
            ):
                return False
        return True

    def steps_to_remove(self, stack: QUndoStack, document: Document) -> int:
        """Return how many of the oldest undo steps the next jump will remove.

        Args:
            stack: The tab's undo stack.
            document: The document on screen, which the next jump would hold.

        Returns:
            The number of steps before the oldest jump that stays; 0 when every
            jump stays.
        """
        positions: list[int] = []
        sizes: list[int] = []
        for position in range(stack.index()):
            entry = entry_of(stack.command(position))
            if isinstance(entry, CheckpointJumpCommand):
                positions.append(position)
                sizes.append(entry.held_bytes())
        sizes.append(document.content_bytes())
        removed = jumps_to_remove(sizes)
        if not removed:
            return 0
        positions.append(stack.index())  # the new jump
        return positions[removed]

    def jump(
        self,
        stack: QUndoStack,
        document: Document,
        checkpoint_id: int,
        rebind: RebindCallback,
        text: str,
        confirm: ConfirmCallback,
        removed: Callable[[int], None],
    ) -> bool:
        """Jump back to a checkpoint as one undoable step.

        In this order: the steps that will go are counted; ``confirm`` is asked
        if there are any or if later edits would leave the drawing; the target
        is read; the jump is pushed; the oldest steps are removed and ``removed``
        is told at once. A failure to read the target changes nothing.

        Args:
            stack: The tab's undo stack.
            document: The document on screen.
            checkpoint_id: The id of a listed checkpoint of this tab.
            rebind: Binds every surface again after the exchange.
            text: The step's undo text, already translated.
            confirm: See :data:`ConfirmCallback`; ``False`` cancels.
            removed: Told how many steps were removed, when any were.

        Returns:
            Whether the jump was made.

        Raises:
            MemoryError: If there is no memory to read the target.
            ValueError: If the target is not held or cannot be read.
        """
        steps = self.steps_to_remove(stack, document)
        edits = self.asks_about_edits(stack, checkpoint_id)
        if (edits or steps) and not confirm(edits, bool(steps)):
            return False
        target = self._read(stack, checkpoint_id)
        stack.push(CheckpointJumpCommand(document, target, checkpoint_id, rebind, text))
        if steps:
            drop_oldest_entries(stack, steps)
            removed(steps)
        return True

    def _read(self, stack: QUndoStack, checkpoint_id: int) -> Document:
        """Decode one checkpoint into a document of its own."""
        store = self._stores.get(stack) or CheckpointStore()
        skeleton, blobs = store.read(checkpoint_id)
        return snapshot_store.document_of(json.loads(skeleton), blobs)
