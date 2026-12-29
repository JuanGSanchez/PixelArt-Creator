# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""The list of the active document's checkpoints, and the jump to one of them.

``REQ-P6-UI-036`` and ``REQ-P6-UI-037``. ``Checkpoint_Dialog`` is given the
checkpoints to list and one function that jumps. It knows no undo stack, no
document and no store. It asks the user before a jump when the function it
calls says that the jump needs it, with its own message.

The words for the title and for the two transitions are taken from the
``Main_Window`` context, where the window already uses them, so each word has
one translation source.
"""

from __future__ import annotations

from typing import Callable, Optional, Protocol, Sequence

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from pixelart_creator.ui.checkpoint_session import (
    LABEL_TO_INDEXED,
    LABEL_TO_RGBA,
    ConfirmCallback,
)


class Listed_Checkpoint(Protocol):
    """What the dialog reads of one checkpoint."""

    @property
    def id(self) -> int:
        """The id that names the checkpoint to the jump function."""
        ...

    @property
    def label(self) -> str:
        """The stable key of the transition the checkpoint was taken before."""
        ...


#: Jumps to the checkpoint of an id, asking through the callback when it has to,
#: and returns whether the jump was made.
JumpCallback = Callable[[int, ConfirmCallback], bool]


def _window_title() -> str:
    """Return the word the dialog, its list and its question are named by."""
    return QCoreApplication.translate("Main_Window", "Checkpoints")


def _transition_text(label: str) -> str:
    """Return the name of the command whose transition ``label`` keys."""
    texts = {
        LABEL_TO_INDEXED: QCoreApplication.translate(
            "Main_Window", "Convert to Indexed"
        ),
        LABEL_TO_RGBA: QCoreApplication.translate("Main_Window", "Convert to RGBA"),
    }
    return texts[label]


class Checkpoint_Dialog(QDialog):
    """Modal list of checkpoints, oldest first; OK or Return jumps.

    The dialog closes once a jump is made. A jump that is cancelled or fails
    leaves it open.
    """

    def __init__(
        self,
        checkpoints: Sequence[Listed_Checkpoint],
        jump: JumpCallback,
        parent: Optional[QWidget] = None,
    ) -> None:
        """List ``checkpoints`` in the order given, the last one current."""
        super().__init__(parent)
        self.setModal(True)
        self._jump = jump
        self._labels = [checkpoint.label for checkpoint in checkpoints]

        # The view's ``activated`` signal is left unconnected on purpose: with a
        # default button, one Return would then jump twice.
        self._list = QListWidget(self)
        self._list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for checkpoint in checkpoints:
            item = QListWidgetItem(self._list)
            item.setData(Qt.ItemDataRole.UserRole, checkpoint.id)
        self._list.setCurrentRow(self._list.count() - 1)
        self._list.itemDoubleClicked.connect(self._jump_to_current)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setDefault(True)
        self._buttons.accepted.connect(self._jump_to_current)
        self._buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self._list)
        layout.addWidget(self._buttons)

        self._list.setFocus()
        self._retranslate()

    def _jump_to_current(self) -> None:
        """Jump to the current row's checkpoint and close if the jump was made."""
        item = self._list.currentItem()
        if item is None:
            return
        if self._jump(item.data(Qt.ItemDataRole.UserRole), self._confirm):
            self.accept()

    def _confirm(self, edits_lost: bool, steps_go: bool) -> bool:
        """Ask before a jump; return whether the user goes on.

        Args:
            edits_lost: Edits made after the checkpoint will leave the drawing.
            steps_go: The oldest undo steps will be removed.
        """
        sentences = []
        if edits_lost:
            sentences.append(
                self.tr(
                    "The document will return to its state before that conversion. "
                    "You can undo this jump."
                )
            )
        if steps_go:
            sentences.append(
                self.tr(
                    "This jump removes your oldest undo steps. You will not be able "
                    "to undo them. Your checkpoints are not affected."
                )
            )
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(_window_title())
        box.setText("\n\n".join(sentences))
        box.setStandardButtons(
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel
        )
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        box.setEscapeButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        agreed = box.clickedButton() == box.button(QMessageBox.StandardButton.Ok)
        box.deleteLater()
        return agreed

    # -- i18n / a11y ------------------------------------------------------

    def _retranslate(self) -> None:
        title = _window_title()
        self.setWindowTitle(title)
        self.setAccessibleName(title)
        self._list.setAccessibleName(title)
        for row, label in enumerate(self._labels):
            self._list.item(row).setText(_transition_text(label))

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 (Qt override)
        """Re-translate the dialog's strings on a language change (F5)."""
        if event.type() == QEvent.Type.LanguageChange:
            self._retranslate()
        super().changeEvent(event)
