# ADR-0081 — In an indexed drawing a removed pixel takes the palette's transparent entry, and an entry added for it is undone with the pixels

| Field | Value |
| --- | --- |
| Status | **Accepted** — by the project owner on 2026-12-30: "Okay, I accept" |
| Date | 2026-12-30 |
| Amended | 2026-12-30 — two known limits added by the project owner's ruling; D1 to D4 do not change (see the Amendment at the end) |
| Author | Architecture |
| Feature | Indexed drawings — what stays where pixels were removed (`REQ-P2-LOGIC-038`) |
| Grounded by | The project owner's rulings of 2026-12-29, quoted in the Context; `REQ-P2-LOGIC-038` (the rule), `REQ-P2-LOGIC-037` (what counts as content), `REQ-P1-UI-013` (the eraser), `REQ-P2-LOGIC-005`, `REQ-P2-LOGIC-010`, `REQ-P2-LOGIC-013`, `REQ-P2-UI-008` and `REQ-P2-UI-010` (Delete, transforms, RotSprite); ADR-0077 (how Convert to Indexed chooses and adds its transparent entry); Article I (layering) and Article II (`MAX_PALETTE_SIZE` is defined once) |
| Supersedes | Two records **in part**. **ADR-0009**, for indexed drawings: D6 (a move leaves index `0`), and the statements in D2, the Alternatives and the Consequences that a move is committed by `move_selection` unchanged. **ADR-0002**: pin 4, index `0` as the out-of-bounds fill, for the RotSprite **command**, with and without a selection. The default of the function `rotsprite` stays index `0`. The rest of both records stands |
| Superseded by | — |
| Relates to | ADR-0008 (one colour mode per document), ADR-0077 (transparency through Convert to Indexed) |

## Context

In an RGBA drawing, a removed pixel becomes transparent. In an indexed drawing a pixel holds only the number of a palette entry, so something has to say which number means "nothing here". The code says `0`. ADR-0009 D6 records that for a move, and ADR-0002 pin 4 for RotSprite.

Entry 0 is an ordinary colour. In the starter palette it is opaque black. When those two records were written, no rule gave an indexed drawing a transparent entry. ADR-0077 does: after Convert to Indexed, empty areas use a palette entry whose alpha is 0. The canvas shows them as empty, and a removed pixel beside them shows as black.

**What was measured** on 2026-12-29, on Windows, in an offscreen window, with the starter palette:

- The eraser, Delete (Clear Selection), the move of a selection, a 90-degree rotation of a selection that is not square, the scaling of a selection down, and RotSprite of a selection at 45 degrees all leave entry 0, opaque black. They do so whether or not the palette holds a transparent entry.
- Delete, the move, that rotation, the scaling and RotSprite also turn pixels black that were already empty inside the selection.
- A flip, and the rotation of a square selection, only exchange pixels. They leave no such place.
- Undo was exact in every case.

**What was measured** on 2026-12-30, on Windows, in an offscreen window, before the rule was built, on an indexed drawing of 16 by 16 pixels turned by 45 degrees:

- RotSprite with nothing selected turns the whole canvas of the active layer and fills the uncovered corners with index 0. The canvas shows them as opaque black, the colour of entry 0. This is so with a transparent entry in the palette, with none, and with a full palette that has none.

**What was only read in the code, and not run,** when this record was written:

- The canvas shows a pixel whose number is past the end of the palette as the palette's last colour. Converting such a drawing to RGBA raises an error.

**What the project owner ruled** on 2026-12-29. Each answer accepts the option that was recommended to him, so the option is quoted with it.

| Question | The option, word for word | His answer |
| --- | --- | --- |
| The palette has a transparent colour. What stays where moved pixels came from? | "Nothing: the place becomes transparent, as in a normal drawing. If the palette has several transparent colours, the first one is used, as Convert to Indexed does." | "I accept your recommendation for the rest of the points." |
| The palette has no transparent colour. What stays there? | "Transparent: the move adds one transparent colour at the end of the palette, as Convert to Indexed does, and one Undo removes both. If the palette is full (256 colours), colour 0 stays there as today. The program asks before covering any visible colour, colour 0 included." | The same sentence |
| Which operations? | Recorded as: every measured one, which are the eraser, Delete, the move, the rotation of a selection that is not square, scaling, and RotSprite | The same sentence |
| RotSprite with nothing selected: what do the empty corners hold? | "The same rule as with a selection: they are transparent." | "I accept your recommendation for the RotSprite point." |

**What makes this an architectural decision.** The rule lets an operation on pixels change the palette, which every layer and frame of the document shares. Until now an edit of pixels never did that. The two changes must not come apart: a pixel whose number has no entry shows a wrong colour, and an entry left behind after Undo is a change the user did not make.

## Decision

**In an indexed drawing, every operation that removes pixels takes the value they leave from one rule in `logic/`, and an entry that the rule adds to the palette belongs to that operation's own undo step.**

A "removed place" is a pixel an operation takes away without putting another in its place. A "transparent entry" is a palette entry whose alpha is 0.

### D1 — The value

| Palette | What the removed place holds | The palette |
| --- | --- | --- |
| holds a transparent entry | that entry; if there are several, the one with the lowest index | does not change |
| holds none, and is not full | a new entry `(0, 0, 0, 0)`, added at the **end** | gains that one entry; the others keep their colours and numbers |
| holds none, and is full (`MAX_PALETTE_SIZE`, 256 entries) | entry 0, as before this record | does not change |

- The rule covers the eraser, Delete, the move of a selection, the 90-degree rotation and the scaling of a selection, and RotSprite, both of a selection and of the whole canvas.
- An operation that leaves no removed place adds no entry. A copy, a flip, a move by zero pixels and a RotSprite turn of 0 or 360 degrees are examples. The rulings do not say this in words; it is how `REQ-P2-LOGIC-038` reads them.
- RGBA drawings do not change.

### D2 — One rule, in one module

The rule lives in a new module without Qt, `logic/removed_pixels.py`. It is the only place that says which entry is the transparent one, and `palette_ops` takes that answer from it too. An indexed operation that needs the rule and is given no palette raises an error. It never falls back to 0.

### D3 — One undo step

An added entry and the pixels that use it are one command, which wraps the operation's own command:

- Do adds the entry, then changes the pixels. Undo restores the pixels, then puts the palette back exactly as it was. Redo brings both back.
- The palette's entries are set in place, so the palette object stays the same one, as in ADR-0077 D4.
- The wrapping command passes on the record of changed pixels that the inner command reports, so an edit on a branch is still recorded.
- An eraser stroke is one step however long it is. Its entry is added when the first pixel is erased, because a stroke writes to the drawing while it runs. It adds one entry at most.

### D4 — Lifted pixels

While a selection floats, neither the drawing nor the palette changes (ADR-0009 D1). The preview shows the place the pixels left as it will be after they are put down, using the number the new entry will have. The entry is added when the pixels are put down, so a cancelled move has nothing to restore.

The question before covering existing pixels follows the same definition of empty. A pixel is empty when its entry has alpha 0, whatever its number. Every other pixel is content, entry 0 included.

## Alternatives Considered

| Alternative | Why it was not chosen |
| --- | --- |
| Keep index 0 | It paints a visible colour where the user removed one. This is the fault the rulings end |
| Reserve index 0 for transparency | Every existing index moves by one, and drawings already saved use entry 0 as a colour. ADR-0077 rejected it for the same reason |
| Never add an entry: with no transparent colour in the palette, leave entry 0 | Offered to the project owner, who chose the added entry. The same action would erase in one drawing and paint black in another |
| Refuse the operation when the palette is full | The ruling keeps colour 0 there |
| Reuse or replace an entry of a full palette | It changes a colour the user chose, and every pixel that uses it |
| Let each operation choose its own value, as today | The literal 0 is repeated in each of them now. A new operation would have to remember the rule |
| Put the rule in `palette_ops` | `palette_ops` imports `selection`, and `selection` needs the rule: an import cycle |
| Two undo steps, one for the palette and one for the pixels | Against the ruling. Between the two, pixels could name an entry that does not exist |
| The existing `GroupCommand` for the pair | It reports no record of changed pixels, so an edit on a branch would no longer be recorded |
| Add the entry when pixels are lifted, and take it back on a cancel | The palette would change while nothing has been decided, and a cancel would need a restore. ADR-0009 D1 makes a cancel do nothing |
| Use 0 when a caller gives no palette | It would bring the fault back without a sign |

## Consequences

**Accepted costs.**

- An operation on pixels can now add a colour to the user's palette, with no question and no message. The palette panel shows it. Undo removes it.
- With a full palette that holds no transparent entry, the eraser, Delete and the others still leave colour 0, and nothing tells the user why.
- A drawing can already hold pixels whose number has no entry, because removing a colour in the palette editor leaves them behind. If the added entry takes that number, those pixels become transparent; until then they show the palette's last colour. Adding a colour by hand has the same effect today. The cause is that older fault, which this record does not repair.
- With a transparent entry in the palette, moving pixels onto empty ones no longer asks, and moving them onto entry 0 does.
- The canvas, the palette panel and the palette editor must follow a palette that an operation, its Undo or its Redo has changed. Without that, the new entry would show as the last colour.
- For the RotSprite command, ADR-0002's statement that the result holds no colour absent from the source has one exception: the transparent entry.

**Not established.**

- **Branches** *(amended 2026-12-30: now measured)*. The record of an edit on a branch names pixels and not palette entries. After leaving an indexed branch and coming back, an entry that an operation added there is gone, and its pixels show the palette's last colour. See limit 2 in the Amendment.
- RotSprite of the whole canvas was measured before the rule was built, and not with it. The Context marks what is only read.

**What this enables.**

- Removing pixels means the same in both colour modes, except with a full palette.
- A new operation that removes pixels gets the value, the palette entry and the undo step from one module.

**What it constrains.**

- No indexed operation named in D1 writes a literal 0 to mean "empty", and none adds a palette entry outside its own undo step.
- A widget does not choose the value of a removed pixel. That is a rule of the drawing, so it stays in `logic/`.
- Code that must know whether a command replaced the canvas's buffer cannot ask for the command's class, because the command may be wrapped.

**Not covered.** The erase of the tile editor, the unselected part of an extracted selection, and the blank pixels made by a new layer, a new frame or a change of canvas size keep what they do today. No ruling covers them.

## Compliance

When this record was written, the rule was not built and the tests below did not exist. They are written before the code they cover, and those for a case the present code gets wrong must fail on it first.

- Logic tests of the rule, in a new module `test_removed_pixels.py`: no, one and several transparent entries; 255 and 256 entries; an empty palette; no palette given; pixels and palette after Do, Undo and Redo; and the same record of changed pixels as the inner command.
- Logic tests for the move, its preview, the question before covering pixels, Delete, the transforms, and RotSprite with and without a selection.
- Window tests for each operation, which read what the canvas paints and what the palette panel shows after Do, Undo and Redo.
- Three existing tests state the old value and change with this record: `test_sc_l032_5_indexed_move_vacates_index_zero`, `test_sc_l005_5_move_indexed_vacates_index_zero` and `test_eraser_value_indexed_is_zero`.
- `scripts/check_layering.py` and `scripts/check_cycles.py`: the new module adds no Qt to `logic/` and closes no import cycle.
- **No detector:** nothing stops a new operation from writing a literal 0 for a removed pixel. That is left to review.

## Amendment — 2026-12-30: two known limits

**The ruling.** The rule was built and verified, and the verification found two faults. On 2026-12-30 the project owner accepted this option: "commit the slice locally now, without pushing, with the branch reservation (R-2) and the eraser key reservation (R-1) written into the commit message and the ADR as known limits". His words: "About the question on the slice's commit, yes, I accept option 2." "The slice" is the change that builds this record. R-1 is limit 1 below, and R-2 is limit 2.

**What this amendment changes.** D1 to D4 stay as accepted. In the two cases below the program does not yet do what D1 and D3 say. Under "Not established", the bullet on branches is replaced. Its second sentence read: "What an indexed branch shows after leaving it and coming back, when an operation added an entry there, was not measured."

**Where the facts come from.** The verification of the built rule and the diagnosis after it, both of 2026-12-30. They are internal records, outside this repository. Everything was measured on Windows in an offscreen window, on indexed drawings of 6 colours with no transparent entry. Linux, macOS and a visible window were not measured.

### Limit 1 — a command during a held eraser stroke

If a command runs while the mouse button is held in an eraser stroke, the added entry and the pixels that use it can come apart.

| While the stroke is held | What was measured |
| --- | --- |
| Ctrl+Z after pixels were erased, then the button is released | The palette is back at 6 entries. The 3 erased pixels keep the number 6, which has no entry, and show the last colour. Redo does not repair it |
| Ctrl+Z, then more erasing | One Undo leaves the added colour in the palette, with no pixel that uses it |
| Delete | After one Undo, the 9 pixels that Delete removed have no entry |
| A rotation of a selection, or RotSprite of a selection, started by the test and not by a key | After one Undo, 4 and 3 pixels have no entry |

- The two Ctrl+Z cases and the Delete case were the same in a plain, a pixel-perfect and a tiled stroke.
- **Cause, read in the code:** nothing stops a command while the button is held, and the stroke compares with the palette as it was when the button was pressed.
- Before the rule was built, the eraser was clean in all these cases. The missing guard is older: a pencil stroke in a colour just added by hand, with Ctrl+Z during it, leaves pixels without an entry with and without the rule.
- **Where it is repaired:** `REQ-P1-UI-027`, "No command runs while a gesture is held". It is not built yet.

### Limit 2 — an edit on a side branch

If an operation adds the transparent entry on a side branch, the entry is lost when the user leaves the branch and comes back, or merges it. The project was opened from a file.

| Step | What was measured |
| --- | --- |
| Delete, the eraser or a move on the branch; switch to the main line and back | The palette is back at 6 entries. The 9, 3 and 9 removed pixels keep the number 6, which has no entry, and show the last colour. The main line keeps its own palette and pixels |
| Merge the branch into the main line, after a Delete | The main line gets the 9 pixels with the number 6, and not the entry |
| Convert to RGBA, after coming back from a Delete | Refused with "A value was not valid for this operation." The drawing stays indexed |
| Save and open again, after coming back from a Delete | Both work, and the palette still has 6 entries |

- Before the rule was built, Delete, the eraser and the move came back intact on a branch, with colour 0. So this is a change for the worse in these three operations.
- **Cause, read in the code:** a branch is rebuilt from a copy of the drawing and a list of recorded edits, and no kind of record holds the palette. That is older than the rule: a colour added by hand on a branch is lost in the same way with and without it.
- The check before a merge does not report the loss.
- **Where it is repaired:** the project owner ruled on 2026-12-30 that the palette becomes a recorded operation of a branch, "so that the palette is preserved". It is not built yet. The merge rule for the palette is designed together with the merge rule for pixels in the repair of a separate, older fault, DEF-06, which loses work done on the main line. The repair of DEF-06 comes first. DEF-06 is not the cause of this limit.
