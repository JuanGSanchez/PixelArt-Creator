# Copyright 2026 Juan Garcia Sanchez
# SPDX-License-Identifier: Apache-2.0
"""The notices and the prompt that keep a project openable, and one reason.

Each of these functions shows one message box, or asks one question, and decides
nothing about the project:

* :func:`show_last_leaf_refused` -- an edit would have left a frame with no
  layer that is not a group, so it was not made;
* :func:`show_save_failed` -- a save did not complete;
* :func:`ask_replace_file` -- a save would replace a file the user did not name;
* :func:`show_group_masks_removed` -- a project was opened without the mask of
  one or more groups;
* :func:`show_file_saved_again` -- the project's own file was gone and has been
  written again.

:func:`show_tiled_layer_limit` says that a Tiled map with too many tile layers
was not imported, in the words of :func:`tiled_layer_limit_reason`.

The texts are translated when they are used, so each follows the current
interface language. A file name or a group name is put into a text after it has
been translated and is never translated itself.
"""

from __future__ import annotations

from typing import Sequence

from PySide6.QtCore import QCoreApplication, QObject
from PySide6.QtWidgets import QMessageBox, QWidget

import pixelart_creator.ui.failure_messages as failure_messages
from pixelart_creator.data.project_io import (
    ProjectSaveCheckError,
    group_masks_removed_message,
)

# What Qt returns for one group when the current language has no translation of
# the plural source: the source itself, which reads wrongly for a count of one.
# The product loads no catalogue for English, so this is how one group is
# worded in English; the path goes only when the product loads an English one.
_UNTRANSLATED_ONE_GROUP = (
    "The masks of these 1 groups did not match the canvas size and were removed:\n%1"
)


def show_last_leaf_refused(parent: QWidget) -> None:
    """Say that an edit was not made because a frame would have lost its last layer.

    Args:
        parent: The widget the notice belongs to.
    """
    QMessageBox.warning(
        parent,
        QCoreApplication.translate("Integrity_Notices", "Last Layer in Frame"),
        QCoreApplication.translate(
            "Integrity_Notices",
            "Every frame needs at least one layer that is not a group, "
            "so this change was not made.",
        ),
    )


def show_save_failed(parent: QWidget, file_name: str, exc: Exception) -> None:
    """Say that saving ``file_name`` did not complete, and why.

    Call it from the ``except`` handler: the detail of ``exc`` is logged, and the
    user reads only a translated sentence.

    Args:
        parent: The widget the notice belongs to.
        file_name: The name, without folder, of the file that was to be written.
        exc: What the save raised.
    """
    kind = failure_messages.logged_failure_kind(exc)
    if isinstance(exc, ProjectSaveCheckError):
        reason = QCoreApplication.translate(
            "Integrity_Notices",
            "The project could not be opened again in its current state, "
            "so it was not saved.",
        )
    else:
        reason = failure_messages.failure_text(kind)
    text = failure_messages.failure_on_own_line(
        QCoreApplication.translate("Integrity_Notices", "Could not save %1:\n%2"),
        "%2",
        reason,
    ).replace("%1", file_name)
    QMessageBox.warning(
        parent,
        QCoreApplication.translate("Integrity_Notices", "Save Failed"),
        text,
    )


def ask_replace_file(parent: QWidget, file_name: str) -> bool:
    """Ask whether the existing file ``file_name`` may be replaced.

    "Cancel" is the default button, and Escape and the close control mean it too.

    Args:
        parent: The widget the prompt belongs to.
        file_name: The name, without folder, of the file that would be replaced.

    Returns:
        ``True`` only if the user chose "Replace".
    """
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(QCoreApplication.translate("Integrity_Notices", "Replace File?"))
    box.setText(
        QCoreApplication.translate(
            "Integrity_Notices",
            "The project will be saved as %1, which already exists. "
            "Do you want to replace it?",
        ).replace("%1", file_name)
    )
    replace_button = box.addButton(
        QCoreApplication.translate("Integrity_Notices", "Replace"),
        QMessageBox.ButtonRole.AcceptRole,
    )
    cancel_button = box.addButton(QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(cancel_button)
    box.setEscapeButton(cancel_button)
    box.exec()
    return box.clickedButton() is replace_button


class Integrity_Notices(QObject):
    """Words the notices whose sentence depends on a count.

    The name of this class is the context its translations are filed under.
    """

    def group_masks_removed_sentence(self, count: int) -> str:
        """Return the translated sentence for ``count`` groups without a mask.

        Args:
            count: The number of groups; it chooses the plural form.

        Returns:
            The sentence, with ``%1`` still standing for the group names.
        """
        return self.tr(
            "The masks of these %n groups did not match the canvas size "
            "and were removed:\n%1",
            "",
            count,
        )


def show_group_masks_removed(parent: QWidget, names: Sequence[str]) -> None:
    """Say which groups lost their mask when the project was opened.

    Args:
        parent: The widget the notice belongs to.
        names: The names the loader reported; not empty.
    """
    text = Integrity_Notices().group_masks_removed_sentence(len(names))
    if text == _UNTRANSLATED_ONE_GROUP:
        text = group_masks_removed_message(names)
    else:
        text = text.replace("%1", "\n".join(names))
    QMessageBox.information(
        parent,
        QCoreApplication.translate("Integrity_Notices", "Group Mask Removed"),
        text,
    )


def tiled_layer_limit_reason(count: int, limit: int) -> str:
    """Return why a Tiled map of ``count`` tile layers was not imported.

    Args:
        count: The number of tile layers in the map.
        limit: The most a tilemap may hold.

    Returns:
        The translated sentence, naming both numbers.
    """
    return (
        QCoreApplication.translate(
            "Integrity_Notices",
            "The map has %1 tile layers, more than the limit of %2.",
        )
        .replace("%1", str(count))
        .replace("%2", str(limit))
    )


def show_file_saved_again(parent: QWidget, file_name: str) -> None:
    """Say that the project's file was gone and has been written again.

    Args:
        parent: The widget the message belongs to.
        file_name: The name, without folder, of the file that was written.
    """
    text = QCoreApplication.translate(
        "Integrity_Notices",
        "%1 had been renamed, moved or deleted, so the project was saved again "
        "in the same folder.",
    ).replace("%1", file_name)
    QMessageBox.information(
        parent,
        QCoreApplication.translate("Integrity_Notices", "File Saved Again"),
        text,
    )


def show_tiled_layer_limit(parent: QWidget, count: int, limit: int) -> None:
    """Say that a Tiled map was not imported because of its tile layers.

    Args:
        parent: The widget the notice belongs to.
        count: The number of tile layers in the map.
        limit: The most a tilemap may hold.
    """
    QMessageBox.warning(
        parent,
        QCoreApplication.translate("tilemap_io", "Import Failed"),
        failure_messages.failure_on_own_line(
            QCoreApplication.translate("tilemap_io", "Could not import the map: %1"),
            "%1",
            tiled_layer_limit_reason(count, limit),
        ),
    )
