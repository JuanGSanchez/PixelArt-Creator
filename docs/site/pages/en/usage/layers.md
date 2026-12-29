# Layer panel

The **layer panel** lists the active document's layers and groups for the
current frame and exposes every per-layer control. It is the primary surface for
non-destructive editing.

## Reading the list

- Layers are shown **top-to-bottom in z-order**: the row at the **top of the
  list is the top of the stack** (drawn last / in front).
- Exactly one row is the **active layer** — it is the target of the paint tools.
- **Groups** appear as expandable / collapsible nodes containing their children.

## Per-layer controls

Each layer row exposes:

| Control | What it does |
| --- | --- |
| **Opacity slider** | Sets the layer's opacity from **0–100 %** (mapped to `Layer.opacity` 0.0–1.0). Applies to every blend mode, not just Normal. |
| **Visibility toggle** | Shows or hides the layer. A hidden layer contributes nothing to the composite. |
| **Lock toggle** | Guards the layer against **pixel** mutation. A locked layer's paint / fill / clear become no-ops; its opacity, visibility, blend mode and order can still change. |
| **Blend-mode dropdown** | Chooses one of the twelve [blend modes](blend-modes.md). |

!!! tip "Lock guards pixels only"
    You can still focus a locked layer, change its opacity, hide/show it, and
    reorder it. Locking only stops painting into its pixels.

## Managing layers

- **Add Layer** — inserts a new empty layer above the active layer.
- **Remove Layer** — deletes the active layer. Removing the **last** layer of a frame
  is refused.
- **Duplicate Layer** — inserts a pixel-for-pixel copy, with copied attributes, above
  the source.
- **Drag-to-reorder** — drag a row to a new position to change z-order; the
  canvas recomposites in the new order. Dragging into or out of a group
  re-parents the layer.

## Groups

- **Group** wraps the selected top-level layers in a new group node.
- **Ungroup** dissolves a group, promoting its children into the parent at the
  group's position.

A group **composites its children first**, then blends that single flattened
result over the stack using the **group's own** opacity and blend mode. A group
with default attributes (Normal, 100 %) composites identically to its ungrouped
children. Hiding a group hides its whole subtree. Group nesting is bounded by
`MAX_GROUP_NESTING_DEPTH`.

## Masks

Attach a **mask** to a layer to modulate its alpha non-destructively:

1. Choose **Add Mask** for the selected layer.
2. Turn on **Edit Mask** to make the mask the paint target — painting now edits the mask
   buffer, not the layer's pixels.
3. Where the mask is 0 the layer is hidden; where it is at maximum the layer is
   fully shown; intermediate values are proportional.

An all-maximum mask is equivalent to no mask, and editing a mask never alters
the layer's own pixels. Attaching / removing a mask is undoable.

## Reference layers

Turn on **Reference** to mark a layer as a **reference** layer to trace over it: it stays visible in the
composite but **rejects painting** (paint tools are no-ops on it), like a
purpose-declared permanent lock. The flag is reversible.

## Smart layers

Use **Smart Layer** to create a **smart layer** from a selected source layer. The smart layer is a
non-destructive instance that **mirrors the source's pixels** (read-only) while
carrying its own opacity, visibility and blend mode. Editing the source updates
every smart instance on the next recomposite; the smart layer has no
independently editable pixels. (Advanced smart-object behaviour — live filters,
procedural / transform objects, external links — is a later-phase feature.)

## Everything is one undo step

Every layer operation surfaced by the panel — set opacity / visibility / lock /
blend mode, add / remove / duplicate / reorder, group / ungroup, attach / remove
mask, set reference / smart — is pushed as **exactly one** undo command. Undo
restores the exact prior state of the layer tree.

## Colour mode and indexed documents

The layer stack and blend modes apply to **RGBA** documents. **Indexed**
documents are single-layer by design — the compositor is RGBA-only.

- Converting a **multi-layer RGBA** document to indexed (**Palette ▸ Convert to Indexed**) **flattens the composite
  into a single indexed layer** (per frame). This is undoable: undo restores the
  full multi-layer RGBA tree — groups, masks, opacity, blend modes, references
  and smart links — exactly.
- Converting back to RGBA turns the single indexed layer into one RGBA layer.

The document's colour mode is the single source of truth, so what the canvas
shows, what is saved to `.pixproj`, and the mode indicator always agree.

**Checkpoints.** Each time you run **Convert to Indexed** or **Convert to RGBA**, the
program first keeps a **checkpoint**: the whole document as it was immediately before
that conversion. If the checkpoint cannot be created, the document is not converted
and a message tells you so.

To go back, choose **Edit ▸ Checkpoints…**, next to Undo and Redo. The
**Checkpoints** list has one row for each checkpoint, named after the conversion it
was taken before, with the oldest at the top and the newest selected. Select a row and
click **OK** (or press **Enter** / **Return**, or double-click the row). The whole
document returns to that state, its colour mode included, in one step, however much
you have done since.

The program asks you to confirm before a jump only when there is something to tell
you; otherwise it jumps at once. **Cancel** in that question changes nothing.

- If the document has changes made after that checkpoint, the question says: *"The
  document will return to its state before that conversion. You can undo this jump."*
- If the jump will remove your oldest undo steps (see below), it says: *"This jump
  removes your oldest undo steps. You will not be able to undo them. Your checkpoints
  are not affected."* When both apply, one question says both.
- After you switch or merge a branch, **every** jump asks first, for as long as the
  document stays open, and the question has the first of these sentences.

A jump is one undo step. **Undo Jump to Checkpoint** brings the document back to how
it was just before the jump, and **Redo Jump to Checkpoint** makes the jump again.
Jumping, undoing and redoing add no checkpoint and remove none.

So that a jump can be undone, the program keeps what the jump replaced, and that takes
memory. Your last two jumps are always kept. Older jumps are kept only while all kept
jumps together take at most about 133 MB. When a new jump goes over that limit, the
oldest jumps are dropped, together with every undo step before the oldest jump that
stays. A timelapse recording then also loses the frames that can no longer be reached,
and the program tells you how many.

Checkpoints last for the current session only: they are not saved in the project file,
and closing the document discards them. They have a memory limit of their own, and the
oldest are dropped first when it is reached. The list shows only the checkpoints made
on the branch on screen (the mainline counts as a branch); those of another branch are
listed again when you switch back to it.

**Checkpoints…** is greyed out when the branch on screen has no checkpoint, while a
timelapse playback holds the document, and while an automation is running. If a
floating selection has not been committed when you choose it, or when you run either
Convert command, the selection is committed first; if that changes any pixels, it is
an undo step of its own. If the program asks **Overwrite Existing Pixels?** and you
answer **Cancel**, the command stops there.
