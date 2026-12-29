# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""Bounded store of colour-mode checkpoints, and the limit on jumps (ADR-0054).

A checkpoint is an opaque *skeleton* plus named text blobs. This module never
decodes either: the caller makes and reads them, so ``logic/`` needs nothing from
``data/``. Equal blobs of one document are kept once. Nothing here is written to
a file, and everything goes with the document (REQ-P6-LOGIC-033, -034, -035;
REQ-P6-DATA-030). Zero Qt (S11).

:func:`jumps_to_remove` is the rule on sizes alone that says how many of the
oldest jumps leave the undo history.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from pixelart_creator.logic.constants import (
    MAX_CHECKPOINT_STORE_BYTES,
    MAX_CHECKPOINTS_PER_DOCUMENT,
    MAX_KEPT_JUMP_BYTES,
    MIN_KEPT_JUMPS,
)
from pixelart_creator.logic.content_hash import canonical_json_bytes, content_hash

__all__ = [
    "CheckpointError",
    "Checkpoint",
    "CheckpointStore",
    "jumps_to_remove",
]

_KIND_TRANSITION = "transition"
_KIND_CLASS_I = "class_i"


class CheckpointError(ValueError):
    """Raised when a checkpoint is not held or no longer matches its fingerprint."""


@dataclass(frozen=True)
class Checkpoint:
    """One stored checkpoint.

    Attributes:
        id: 1 or more; a store never uses one twice.
        label: Stable key of the transition that made it, not translated.
        kind: ``"transition"`` (listed) or ``"class_i"`` (the single slot).
        skeleton: The snapshot without its blobs, opaque.
        blob_keys: Keys of the blobs given, in their order.
        fingerprint: Hash of the skeleton and the blobs, made by the store.
    """

    id: int
    label: str
    kind: str
    skeleton: bytes
    blob_keys: tuple[str, ...]
    fingerprint: str


def _fingerprint(
    skeleton: bytes, blob_keys: tuple[str, ...], blobs: Mapping[str, str]
) -> str:
    """Hash the skeleton with every blob under its key, in order."""
    hashed = [[key, content_hash(blobs[key].encode("utf-8"))] for key in blob_keys]
    return content_hash(canonical_json_bytes([content_hash(skeleton), hashed]))


class CheckpointStore:
    """The checkpoints of one document, within their byte and count limits.

    Listed (transition) checkpoints are evicted oldest first; the newest listed
    one and the class-I slot are never evicted. A call that raises leaves the
    store as it was.
    """

    def __init__(self) -> None:
        """Create an empty store."""
        self._listed: list[Checkpoint] = []
        self._class_i: Checkpoint | None = None
        self._blobs: dict[str, str] = {}
        self._last_id = 0

    @property
    def checkpoints(self) -> tuple[Checkpoint, ...]:
        """The listed checkpoints, oldest first; never the class-I one."""
        return tuple(self._listed)

    @property
    def class_i(self) -> Checkpoint | None:
        """The class-I checkpoint, or ``None``."""
        return self._class_i

    @property
    def charged_bytes(self) -> int:
        """Bytes of the unique blobs plus the bytes of every skeleton."""
        records = list(self._listed)
        if self._class_i is not None:
            records.append(self._class_i)
        return sum(len(blob) for blob in self._blobs.values()) + sum(
            len(record.skeleton) for record in records
        )

    def add_transition(
        self, label: str, skeleton: bytes, blobs: Mapping[str, str]
    ) -> Checkpoint:
        """Store a listed checkpoint, then evict what passes the limits.

        Args:
            label: Stable key of the transition.
            skeleton: The snapshot without its blobs.
            blobs: The blobs by key. A key already held keeps the held text.

        Returns:
            The new record.
        """
        record, held = self._make(_KIND_TRANSITION, label, skeleton, blobs)
        self._blobs.update(held)
        self._listed.append(record)
        self._trim()
        return record

    def set_class_i(
        self, label: str, skeleton: bytes, blobs: Mapping[str, str]
    ) -> Checkpoint:
        """Fill the class-I slot, replacing what it held, then evict.

        Args:
            label: Stable key of the transition.
            skeleton: The snapshot without its blobs.
            blobs: The blobs by key. A key already held keeps the held text.

        Returns:
            The new record.
        """
        record, held = self._make(_KIND_CLASS_I, label, skeleton, blobs)
        self._blobs.update(held)
        self._class_i = record
        self._trim()
        return record

    def read(self, checkpoint_id: int) -> tuple[bytes, dict[str, str]]:
        """Return the skeleton and the blobs of one checkpoint; change nothing.

        Args:
            checkpoint_id: The ``id`` of a listed or of the class-I checkpoint.

        Returns:
            ``(skeleton, blobs_by_key)``.

        Raises:
            CheckpointError: If the store does not hold that id, or the record no
                longer matches its fingerprint.
        """
        for record in (*self._listed, self._class_i):
            if record is not None and record.id == checkpoint_id:
                break
        else:
            raise CheckpointError(f"no checkpoint with id {checkpoint_id}")
        if (
            _fingerprint(record.skeleton, record.blob_keys, self._blobs)
            != record.fingerprint
        ):
            raise CheckpointError(f"checkpoint {checkpoint_id} is damaged")
        return record.skeleton, {key: self._blobs[key] for key in record.blob_keys}

    def discard_class_i(self) -> None:
        """Empty the class-I slot; do nothing when it is empty."""
        self._class_i = None
        self._drop_unused_blobs()

    def clear(self) -> None:
        """Discard everything, as when the document is closed. Ids keep counting."""
        self._listed.clear()
        self._class_i = None
        self._blobs.clear()

    def _make(
        self, kind: str, label: str, skeleton: bytes, blobs: Mapping[str, str]
    ) -> tuple[Checkpoint, dict[str, str]]:
        """Build a record and the blob texts to hold, without touching the store.

        Everything that can raise on the caller's input happens here.
        """
        held = {key: self._blobs.get(key, blobs[key]) for key in blobs}
        keys = tuple(held)
        record = Checkpoint(
            id=self._last_id + 1,
            label=label,
            kind=kind,
            skeleton=skeleton,
            blob_keys=keys,
            fingerprint=_fingerprint(skeleton, keys, held),
        )
        self._last_id = record.id
        return record, held

    def _trim(self) -> None:
        """Drop unused blobs, then the oldest listed records over a limit."""
        self._drop_unused_blobs()
        while len(self._listed) > 1 and (
            self.charged_bytes > MAX_CHECKPOINT_STORE_BYTES
            or len(self._listed) > MAX_CHECKPOINTS_PER_DOCUMENT
        ):
            del self._listed[0]
            self._drop_unused_blobs()

    def _drop_unused_blobs(self) -> None:
        """Keep only the blobs that a held record still uses."""
        records = list(self._listed)
        if self._class_i is not None:
            records.append(self._class_i)
        used = {key for record in records for key in record.blob_keys}
        self._blobs = {key: blob for key, blob in self._blobs.items() if key in used}


def jumps_to_remove(sizes: Sequence[int]) -> int:
    """Return how many of the oldest jumps leave the undo history.

    The newest :data:`~pixelart_creator.logic.constants.MIN_KEPT_JUMPS` always
    stay; older ones stay only while all kept jumps together take at most
    :data:`~pixelart_creator.logic.constants.MAX_KEPT_JUMP_BYTES`.

    Args:
        sizes: Bytes each jump holds, oldest first, the new jump last. Not changed.

    Returns:
        The number of jumps to remove from the start of ``sizes``.
    """
    total = sum(sizes)
    removed = 0
    while len(sizes) - removed > MIN_KEPT_JUMPS and total > MAX_KEPT_JUMP_BYTES:
        total -= sizes[removed]
        removed += 1
    return removed
