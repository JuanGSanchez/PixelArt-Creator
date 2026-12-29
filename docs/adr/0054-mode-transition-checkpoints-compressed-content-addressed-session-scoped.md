# ADR-0054 — Mode-change checkpoints are compressed copies kept for the session, and a jump to one keeps the drawing's objects, within a limit

| Field | Value |
| --- | --- |
| Status | **Accepted** — by the project owner on 2026-12-27: "Yes, I accept ADR-0054"; the text on branches and on lifted pixels accepted on 2026-12-29: "I accept your recommendation for the rest of the points" |
| Date | 2026-12-27 |
| Author | Architecture |
| Feature | Checkpoints before colour-mode conversions, and jumps back to them (`REQ-P6-LOGIC-033`, `REQ-P6-LOGIC-034`, `REQ-P6-LOGIC-035`, `REQ-P6-UI-034`, `REQ-P6-UI-037`, `REQ-P6-DATA-030`) |
| Grounded by | `REQ-P6-LOGIC-033` (a checkpoint is a complete, independent copy); `REQ-P6-LOGIC-034` (its bounds and its lifetime); `REQ-P6-LOGIC-035` and `REQ-P6-UI-037` (one is taken before each conversion, a jump to it is one undoable action, and the history keeps a limited number of jumps); `REQ-P9-LOGIC-017` (recorded timelapse frames that can no longer be reached leave the recording); `REQ-P6-UI-034` (undo restores the checkpoint after a cleared history); `REQ-P6-DATA-030` (never in the project file); the project owner's rulings of 2026-12-20 on lifetime and bounds, of 2026-12-21 on a checkpoint that cannot be made, and of 2026-12-27 on the memory of a jump and on the limit on jumps; the measurements below |
| Supersedes | — |
| Superseded by | — |
| Relates to | ADR-0008 (the document's mode and its pixels change together), ADR-0052 (the form of a document copy), ADR-0056 (preferences are not document content), ADR-0075 (how failures are reported) |

## Context

Convert to Indexed and Convert to RGBA change the whole drawing. Each can be undone, but after many edits the way back is long. The project owner wants a checkpoint before each conversion and a way to jump to it in one action. A jump is itself one undo entry.

Three facts make this harder than it looks.

- **A drawing can be large.** One layer of 7680 by 4320 pixels is 132,710,400 bytes in RGBA. Whole copies cannot be kept freely.
- **The mode and the pixels must never disagree** (ADR-0008, D1 and D3). A jump crosses a mode change, so it has to set both at once.
- **An undo entry acts on the objects it was made with:** a certain frame, layer or pixel buffer. If a jump puts other objects in their place, even with equal content, the older entries change objects that are no longer in the drawing.

The third fact decides how a jump works. The first design kept the state before the jump as a compressed copy and read it back at each undo. In a prototype, that gave wrong drawings or errors in almost every history that went past a jump.

## Decision

**The product keeps a compressed copy of the whole drawing before each colour-mode conversion, in memory, until the drawing is closed. A jump reads its target once and then exchanges the drawing's objects with it, so that undo and redo bring back the same objects. The history always keeps the last two jumps, and older ones while all kept jumps together take at most 132,710,400 bytes.**

### D1 — The stored checkpoints

- A checkpoint has the form of ADR-0052: a description of the document, and its pixel data as compressed blobs named by their content. Checkpoints of one drawing share equal blobs.
- `logic/checkpoint.py` holds them and applies the bounds. It never reads their content. `ui/checkpoint_session.py` makes and reads them through `data/snapshot_store.py`, so `logic/` does not import `data/`.
- A checkpoint is taken after the conversion has been prepared and before it is applied. **If it cannot be made, the conversion is refused** and changes nothing. Pixels that were lifted are put down before the checkpoint is taken, as an undo step of their own, and that step stays.
- A fingerprint is checked before a checkpoint is used.
- **A checkpoint belongs to the branch it was made on.** The main line counts as a branch. The list shows only the checkpoints of the branch on screen; those of another branch come back when the user returns to it. The window's session remembers the branch; the stored checkpoint does not name it.

### D2 — Bounds and lifetime

- The checkpoints of one drawing take at most `MAX_CHECKPOINT_STORE_BYTES`, 132,710,400 bytes, and number at most `MAX_CHECKPOINTS_PER_DOCUMENT`, 314. The oldest go first. The checkpoints of all branches of the drawing count together, so one of a branch that is not on screen can be the oldest and go.
- **The newest is always kept**, also when it is larger than the limit by itself.
- They are discarded when the drawing is closed, and never written to the project file.

### D3 — One exchange sets everything

- One method of `Document` exchanges the content of two documents in one step, the mode included. It copies nothing. Calling it a second time puts everything back exactly.
- **The project's confirmation preferences are left out.** They are not document content and are not undoable (ADR-0056, decision 7). A "Don't ask again" answer stays as it is through a jump, its undo and a restore.
- After it, every panel that holds a part of the drawing is bound to it again.

### D4 — A jump keeps the objects

- A jump reads its checkpoint into a second document once, before the undo entry is made. The entry keeps that document. Jump, undo and redo each make the exchange of D3.
- **This memory is not counted in the limit of D2.** It belongs to the undo history and is released with the entry. It has a limit of its own, D5.
- If the target cannot be read, or memory runs out, there is no jump and nothing changes.
- **After a change of branch, every jump asks first,** for as long as the drawing is open. A merge counts as a change of branch.

### D5 — The limit on jumps

- **The last two jumps are always kept,** whatever their size. Older ones are kept only while all kept jumps together take at most `MAX_KEPT_JUMP_BYTES`, 132,710,400 bytes. This is the value of D2 used as a second limit; neither counts what the other holds.
- **What a jump takes** is the uncompressed size of what it holds: the pixels of every layer of every frame, the masks, and the tilemap cells. Nothing else is counted, the images of tilesets included.
- **When a new jump goes over the limit,** the oldest jump is removed, and so is every undo step before the oldest jump that stays. Only making a jump removes steps.
- **The user is told before he confirms the jump.** A jump that is cancelled, or that fails, removes nothing.
- **Checkpoints are not touched.** A jump to a checkpoint older than the removed steps works as before.
- **The "unsaved changes" mark stays right.** If the last save was made at a removed step, the drawing counts as unsaved until it is saved again.
- **The timelapse is told.** Recorded frames that can no longer be reached leave the recording, the user is told how many and why, and the rest still plays.

Qt cannot drop steps from the start of a filled history. The product clears the history and adds the steps that stay again, without running them. A group of steps that Qt keeps as one entry is taken apart first, because Qt deletes it when the history is cleared.

### D6 — Undo after a cleared history

A change that has to clear the undo history first takes one checkpoint of its own. It is never evicted, and the next such change replaces it. Undo on an empty history restores it with the exchange of D3 and uses it up. The restore also clears the entries that could still be redone: they belong to objects that have left the drawing.

When a jump removes undo steps, this checkpoint goes with them, and Undo stops at the end of the steps that stay.

## Alternatives Considered

| Alternative | Why it was not chosen |
| --- | --- |
| A jump that reads a compressed copy at each undo and redo | It needs less memory, but it breaks the undo entries around it (see the measurements) |
| Count the memory of jumps in the limit of D2 | One jump on a full-size layer would use the whole limit, and only the newest checkpoint would stay. The project owner chose not to count it |
| No limit on jumps | Memory grows with every jump: 4,296 MB after four rounds of "convert, then jump back" on a drawing of 796 MB |
| Keep one jump only | Least memory, 875 MB in the same test. But the second jump already removes every step before it |
| Keep two jumps, whatever their size | The same as the decision on large drawings. On small ones it removes undo steps and saves almost nothing: a jump on a 64 by 64 drawing holds 16 KB |
| Compress older jumps instead of removing them | No step is lost. But an Undo would have to unpack a drawing, and could fail for lack of memory |
| Share unchanged tiles between copies (copy on write) | It would need less memory. But pixel buffers here are flat arrays without tiles, so the pixel layer would have to be rewritten. It stays the option if memory becomes a problem |
| Remember only a place in the undo history and replay to it | It cannot work after the history is cleared, and a new edit after an undo can remove that place |
| Exchange the window's document object instead of its content | Every part of the window that holds the document would keep the old one |
| Keep checkpoints in the project file or beside it | The requirement forbids the first. The second needs rules for cleaning up and for outdated copies, which nobody asked for |

## Consequences

**Accepted costs.**
- **Old undo steps are lost.** On a large drawing the third jump removes every step before the second. Work that only a removed jump could bring back is gone, unless a checkpoint holds it.
- **How many jumps are kept depends on the size of the drawing.**
- **Two jumps can still hold two whole uncompressed drawings:** 132,710,400 bytes for each full-size RGBA layer of each frame, a quarter of that in indexed colour. While a jump over the limit is made, memory is higher for a moment: about 2.6 GB on the drawing of 796 MB (calculated).
- **A conversion takes longer,** because the copy is made first: 29 seconds for a drawing with six full-size layers (see the measurements). It is refused if the copy fails.
- **Other undo steps have no limit.** Six conversions of one full-size layer, without a jump, took the memory from 133 to 630 MB.
- With large drawings, fewer checkpoints fit than 314.
- Closing the drawing loses the checkpoints.

**What 314 rests on.** It is the byte limit divided by 421,695 bytes, taken from one recording of a drawing of 1280 by 720 pixels. A later recording gives 284 by the same division. Both figures come from whole recordings, not from one checkpoint. So 314 is not a precise figure. The byte limit holds whatever the number is.

**What was measured**, on 2026-12-27, with PySide6 6.11.1 on one Windows machine and a prototype of the jump, not the product's code.

| Random histories with at least one jump, every state compared | Read back each time | Objects kept |
| --- | --- | --- |
| the product's logic commands, 4 by 4 pixels, all undone and all redone | 0 of 1255 right | 1255 of 1255 right |
| on Qt's undo stack, 16 by 16 pixels, with masks, groups, smart layers, tilesets, tilemaps and auto-tile, undo and redo in between, new edits after an undo | 37 of 1669 right | 1669 of 1669 right |

| Layers of 7680 by 4320 pixels; one layer unless stated, one run unless stated | Making the copy | Size of the copy | Reading it back |
| --- | --- | --- | --- |
| blank | 0.27 s | 172,528 bytes | 0.35 s |
| random colours in blocks of 8 pixels | 0.37 s | 4,053,156 bytes | 0.36 s |
| random noise | 3.16 s | 177,001,528 bytes | 0.74 s |
| three colours at random in blocks of 8 pixels | **4.8 s** (5.1 s in a second run) | 2,037,592 bytes | 0.43 s |
| the same, three layers in two frames | **29 s** (30.5 s in a second run) | 12,214,040 bytes | 1.92 s |

The exchange itself took less than 0.1 ms. In the second row 32 copies fit in the limit; in the third not even one does, and the newest is kept alone. The time depends on the picture and not on the size of the copy, so 29 seconds is not a worst case.

| The limit on jumps, with prototypes | Result |
| --- | --- |
| random histories over the limit, with every kind of undo step a drawing can have (the canvas-size step in a corrected copy, because its redo has an older fault that needs no jump); at every state left, the drawing, the unsaved mark and the Undo command compared | 2186 of 2186 right |
| memory after four rounds of "convert, then jump back", 1280 by 720, 3 layers, 4 frames | 98 MB with two jumps kept; 238 MB without a limit. The decision keeps three at this size; that was not measured |
| the same, 7680 by 4320, 3 layers, 2 frames (796 MB) | 1,750 MB with two jumps kept; 4,296 MB without a limit |
| time to remove the old steps | at most 73 ms on the 796 MB drawing; 61 ms when 10,000 steps stay |
| the timelapse control, seven recorded steps, five of them removed | told of it: every picture right; not told: wrong pictures |

**What was not measured.**
- The product's window: its undo stack, its panels and the time to redraw them after a jump.
- The question before a jump, and the notice of the timelapse.
- A long session on a large drawing, and drawings larger than 796 MB.
- Linux and macOS.
- What live collaboration does with a jump. It reports no edit to it, as a conversion does today.
- A jump made on a branch is not recorded there: after a change of branch and back, the branch is as it was before the jump (measured in the window on 2026-12-29).

**What this enables.** One action goes back across a conversion, one Undo returns, and all undo entries that are kept go on working.

**What it constrains.**
- Whatever replaces the content of an open document while older undo entries exist must bring back the same objects on undo.
- **Whatever remembers a position in the undo history must be told when steps are removed.** Today only the timelapse does.
- **A new kind of undo step must survive being added again:** its undo and redo may not call Qt on the step itself.
- A new attribute of `Document` must be part of the exchange, unless it is no document content.
- A new panel that holds a part of the document must be bound again after a jump.
- ADR-0052 names this store as a planned user of its form that had not shipped. This record is where that changes; ADR-0052 is not edited.

## Compliance

The tests below are written before the code they check.

- `testing/suites/logic/test_checkpoint.py`: the bounds, the newest kept, the fingerprint, the number 314; what a jump takes, and which jumps go; the exchange covers every attribute except the preferences and gives the same objects back; edits before and after an exchange undo and redo exactly.
- `testing/suites/data/test_checkpoint_snapshot_roundtrip.py`: a copy read back equals the document; the project file gains nothing.
- `testing/suites/ui/test_checkpoint_dialog.py`: undo and redo past a jump through the window's own undo stack; every panel edits the drawing on screen afterwards; the refusals change nothing; what a removal takes and leaves, the unsaved mark, the question before it, and every kind of undo step added again.
- `testing/suites/logic/test_timelapse_steps_removed.py`, `testing/suites/ui/test_timelapse_jump_removal.py`: the frames that leave and stay, their pictures, and the notice.
- `scripts/check_layering.py`: `logic/checkpoint.py` imports neither `data/` nor Qt.
- **Not checked by any test:** the memory and the time of a jump on a drawing with several full-size layers. They are measured once, before the merge.
