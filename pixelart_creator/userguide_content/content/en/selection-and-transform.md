# Selection & floating move/copy

Selecting a region lets you work on just part of your artwork — and a **floating
selection** lets you pick up the colours inside an active selection and move — or
copy — them as a **live, non-destructive preview**. The pixels *underneath* the
floating selection are **not changed** until you commit, so a move is always safe to
re-position or abandon.

This is the behaviour you know from Aseprite, Pro Motion NG, Pixelorama and Krita:
lift, drag, drop.

> **Active layer only.** A floating move/copy operates on the **active layer** (see
> [the layer panel](layers.md)). On an indexed document that is the single indexed
> layer. Other layers are untouched.

## Making a selection

Use the selection tools to define the region you want to work on:

| Tool | What it selects |
| --- | --- |
| **Rectangle select** | A rectangular region you drag out. |
| **Lasso select** | A free-hand region you draw around. |
| **Magic wand** | A contiguous area of similar colour under the click. |

**Selection lifetime.** Switching to one of the three selection tools above
always **discards** the current selection and starts fresh — a new selection
never inherits the previous one's shape. Switching to any other tool (Pencil,
Eraser, Fill, …) instead **keeps** the current selection alive, so
mask-constrained drawing keeps working: your strokes stay clipped to the
selection while you paint with a different tool.

While one of the three selection tools above is active, **Shift** and **Alt**
mean something different than everywhere else on the canvas — see
[Panning vs. building a selection](#panning-vs-building-a-selection) below:

| Modifier | Result while a selection tool is active |
| --- | --- |
| **Shift**+drag | **Add** to the current selection. |
| **Alt**+drag | **Subtract** from the current selection. |

### Panning vs. building a selection

| Gesture | Result |
| --- | --- |
| **Shift+left-drag** | Pans the canvas — **except** while a selection tool is active, where it still **adds** to the selection instead, exactly as the table above describes. |

### Selecting the whole canvas, inverting, and clearing

| Shortcut | Action |
| --- | --- |
| **Ctrl+A** | Select the entire canvas. |
| **Ctrl+I** | Invert the current selection. |
| **Ctrl+Shift+A** | Deselect (clear the current selection). |

Clearing the selection's **contents** (rather than the selection itself) is a
separate action with its own shortcuts, **Shift+Q** and **Delete** — see the
[Application Basics](app-basics.md) table.

## Lift and move (drag)

With Rectangle select or Lasso select active, the float lifts the selection that is
already active — it does **not** create a new selection shape, it reuses the mask you
already have. A **Magic wand** selection cannot be lifted or moved: pressing with the
Magic wand makes a new selection, and choosing Rectangle select or Lasso select
discards the current one.

1. With Rectangle select or Lasso select active, **press inside** the active selection. The
   masked pixels lift into a floating preview.
2. **Drag.** The floated colours follow the cursor; the origin region reads as
   **cleared to transparent** in the live preview.
3. The underlying pixels are **not yet modified** — only the preview changes.

Pressing **outside** the active selection does **not** lift; it starts a new selection
as usual.

## Copy instead of move: hold Ctrl

Hold **Ctrl** while dragging to switch the float to **COPY**:

- the **origin stays intact** (nothing is vacated), and
- a **copy** of the colours floats to the cursor.

A copy-mode cursor / affordance signals that you are copying. You can toggle between
move and copy **during** the drag by pressing or releasing Ctrl.

> **Ctrl is the only copy modifier — not Alt.** Copy is **Ctrl only**. **Alt is not a
> copy modifier**: an interior Alt-drag is the selection-build **subtract** gesture,
> and it keeps that meaning. Holding **Ctrl+Alt** on an interior drag resolves to
> Alt-subtract, not copy — use plain **Ctrl** to copy.

| Interior drag | Result |
| --- | --- |
| *no modifier* | Lift / **move** the selection (origin vacated on commit) |
| **Ctrl** | **Copy** the selection (origin kept) |
| **Alt** | **Subtract** from the selection (build gesture) |
| **Shift** | **Add** to the selection (build gesture) — outside an active selection tool, **Shift+left-drag** pans instead of adding; see [Panning vs. building a selection](#panning-vs-building-a-selection) above. |

## Commit or cancel

The float **commits** on any of:

- **releasing** the mouse button,
- pressing **Enter / Return**, or
- **switching tools** (or switching canvas tab).

On commit the change is applied as **exactly one undoable step**:

- **Move** — the origin is written transparent and the
  colours are stamped at the destination.
- **Copy** — the colours are stamped at the destination and the origin is left
  unchanged.

In an **indexed** drawing, the place a move takes pixels from becomes
transparent, in the live preview and after the commit. If the palette has no
transparent colour, one is added when you commit, and one **Undo** removes both
the move and that colour. If the palette is full (256 colours) and has none,
colour 0 stays there. The eraser and **Delete** do the same with the pixels they
remove.

After a commit the selection mask **follows to the destination**.

Press **Esc** to **cancel**. Because the float never wrote to the buffer, cancel
restores the pre-move canvas **exactly** and records **no** undo entry; the selection
mask returns to its pre-lift position.

> **A click without a drag costs nothing.** Committing at a zero offset (a click inside
> the selection with no move) is a no-op — it creates no undo step.

If the destination already has pixels on it, an **Overwrite Existing Pixels?** dialog
asks first: **Continue** applies the commit as usual, **Cancel** applies nothing and
leaves the float active at its current offset. Ticking **"Don't ask again for this
project"** only records the suppression once you actually accept — ticking it and
cancelling records nothing.

## Off-canvas edges

You can drag a float **partly or fully off the canvas**. On commit the off-canvas
pixels are **discarded** (never wrapped), so you can push art right to the edge without
error. For a move, the whole in-bounds origin is still vacated regardless of how far you
dragged.

## Undo, redo and rendering

- A committed move or copy is **one** undo step: **undo** restores the pre-move buffer
  exactly; **redo** re-applies it.
- The floating preview renders **nearest-neighbour with anti-aliasing off** at any
  zoom, and is legible in both the **light** and **dark** themes.
- The live drag preview updates only the region the float touches, so it stays within
  the 16 ms / 60 fps frame budget even on an 8K canvas.

## Whole-document transforms

**Image ▸ Scale…**, the two quarter-turn rotations and the two flip actions all act
on the **whole document** — every layer and mask, across every frame — whenever
nothing is selected. With an active selection, these same actions still transform
only the active layer's masked region, exactly as before.

| Shortcut | Action |
| --- | --- |
| **Shift+H** | Flip the selection (or the whole document) horizontally. |
| **Shift+V** | Flip the selection (or the whole document) vertically. |

RotSprite is the one exception: it always transforms only the active layer, with or
without a selection, because its rotation never changes the buffer's dimensions and
never needed the wider scope.

> **Large transforms ask first.** When the resampled result plus the buffers kept
> for undo together would exceed 506.25 MiB (four full 8K canvases' worth of RGBA
> data), a **Confirm Large Transform** dialog states the exact projected memory
> before anything runs. **Cancel** is the default button, so pressing Return does
> **not** start the transform — you have to click **Proceed** deliberately.
> Declining leaves the document completely untouched and pushes nothing onto the
> undo stack. Below that threshold, no dialog appears at all.

Once a whole-document transform is running, a **Transforming Document** progress
dialog tracks it buffer by buffer and can be cancelled at any point — the Cancel
button, Escape, or the window's own close control all work. Cancelling is atomic:
the document is left exactly as it was and nothing reaches the undo stack, no
matter how many buffers had already resampled.

## What is not covered

- **Rotating or scaling** the selection *while it floats* — commit the move first, then
  use the transform tools.
- A **move-all-layers** variant — the float is active-layer only.
- **Cross-document** drag of a float, or saving a float into a `.pixproj` — a float is
  a transient editing state, always committed or cancelled first.
