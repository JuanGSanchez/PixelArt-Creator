# ADR-0083 — A branch merge settles the palette first, then joins the pixels, and is one step that Undo takes back

| Field | Value |
| --- | --- |
| Status | **Accepted** — by the project owner on 2026-12-31: "I accept ADR-0083" |
| Date | 2026-12-31 |
| Author | Architecture |
| Feature | Branches — how a branch is merged into the main line (`phase-10-branch-diff`) |
| Grounded by | The project owner's rulings of 2026-12-30 and 2026-12-31, quoted in the Context; `REQ-P10-LOGIC-010` to `-013`, `REQ-P10-UI-029` to `-032`, `REQ-P10-UI-036` to `-040`; `REQ-P1-LOGIC-005` (256 colours at most, and what "nearest colour" means); Article I (layering) and Article II (`MAX_PALETTE_SIZE` is defined once) |
| Supersedes | — |
| Superseded by | — |
| Relates to | ADR-0028 (Decisions 2 and 3, as amended on 2026-12-31), ADR-0052 (branches are not written to disk), ADR-0081 (its limit 2 is repaired here), ADR-0082 (a merge is a command like any other) |

## Context

**Terms.** The *main line* is what the Branching panel lists as "mainline". A *line* is the main line or one branch. The *start* of a branch is the drawing it was made from. A *square* is the 64 x 64 pixel unit in which painting on a branch is recorded.

**What a merge does today.** It takes a stored copy of the main line and puts the branch's recorded squares over it. Four things follow, all measured on 2026-12-30:

- Work done on the main line after the copy was made is lost.
- Where both sides painted in one square, one side's whole square goes. A drawing of 64 x 64 pixels or less is a single square.
- No record holds the palette, so a colour added on a branch is lost, and pixels that use it keep a number with no entry.
- If the main line was converted, or lost or reordered layers, the merge fails with an error that nobody sees.

**What makes this an architectural decision.** In an indexed drawing a pixel is only a number, and the number means something only together with one palette. Two sides with two palettes can hold the same number for two colours. So pixels cannot be compared before the palettes agree. The order of the two steps is part of the result, and every later kind of branch work has to fit into it.

**What the project owner ruled.**

| Point | His words, or the option he accepted | Date |
| --- | --- | --- |
| Both sides painted in one square | "Both, pixel by pixel. Where both changed the same pixel, the branch's stays, because he merged it by name." Answer: "I accept the recommendations on all six questions but the 6th one" | 2026-12-30 |
| The main line was converted, or lost or reordered layers or frames | "The merge is refused with a message that says why. Main line and branch both stay." The same answer. A changed canvas size was added on 2026-12-31: "I accept your recommendations for branches questions, 1 to 6" | 2026-12-30, 2026-12-31 |
| The palette of a branch | "I prefer a2, so that the palette is preserved" (a2: the palette becomes a recorded operation of a branch); "specific IDs from the branch and/or from the palette, so each branch has well identified its palette" | 2026-12-30 |
| How palettes merge | "the merges of the palettes are first addressed by exact colour (for example, same RGB in different positions of the palette is still the same colour, the ordering of the branch to merge is prioritized, removals are warned to the user so he can decide what to do with them, and additions or reordering are calculated so the final photo is a combined palette with all the colours [...] No colour gets orphan or wrongly associated to a fixed palette position)" | 2026-12-30 |
| Equal colours | "colours must match on all channels (they must be exactly the same to be considered equal)" | 2026-12-30 |
| More than 256 colours | "the merged palette over 256 colours is shown as warning to the user before merging to select colours to remove and how to associate orphan pixels to the resulting merged palette" | 2026-12-30 |
| Only the main line changed the order | "for 8, option B": then the main line's order stays | 2026-12-31 |
| The branch's palette was reordered and pixels look different | "for 9, option A": what he sees on the branch counts. Where he also painted that pixel on the main line, the main line's pixel stays: "I accept the recommendations in the four" | 2026-12-31 |
| Repeated colours | "for 10, I accept option B, but warning about all repeated colours and their positions in the final palette" (B: repeats stay) | 2026-12-31 |
| Removed colours | He settles them "in a preview before the merge, together with the over-256 choice" | 2026-12-31 |
| Undo after a merge | "The merge is one step. Undo gives back the main line and its palette as they were, and the branch is listed again." Accepted with "1 to 6" | 2026-12-31 |

## Decision

**A branch is merged by comparing three drawings, the start, the main line and the branch: first their palettes are joined into one, then their pixels are compared by the colour they show; the merge is made as one step of the main line's history, or it is not made at all.**

### D1 — The three drawings

| Drawing | What it is |
| --- | --- |
| The main line | The drawing as it is at the moment of the merge, not a stored copy |
| The branch | Its start plus everything recorded on it |
| The start | The latest drawing that both sides already contain: the branch's start plus those of its records that have already reached the main line |

For an ordinary branch the start is simply the drawing it was made from. The longer form is for a branch made from another branch. A record that has reached the main line once is never brought in again, and never comes back over newer work.

### D2 — First the palette

- Two entries are the same colour only if red, green, blue and alpha are all equal. Position plays no part.
- The merged palette holds every colour of both sides. The branch's order comes first and the main line's own colours follow. If only the main line changed the order, it is the other way round.
- A colour that one side holds several times stays as many times as on the side that has it more often. The first one of a side is the first one of the merged palette, the second is the second, and so on.
- Each side gets a table from its old numbers to the new ones. A pixel whose number had no entry counts as the last colour of its own palette, which is what the canvas shows.
- The same rules hold in an RGBA drawing, where no pixel depends on the palette.

### D3 — Then the pixels

A pixel is *changed* on a side when it shows another colour there than in the start. It is *edited* on the branch when its own value was changed there, and not only the palette.

| Changed on the main line | Changed on the branch | The merged drawing holds |
| --- | --- | --- |
| no | no | the main line's pixel, which is the same colour |
| yes | no | the main line's pixel |
| no | yes | the branch's pixel |
| yes | yes, and edited | the branch's pixel |
| yes | yes, but it only looks different | the main line's pixel |

Layer names, opacity, visibility, locks and project information follow the same table, item by item. The size of a square plays no part any more. Layers and frames are recognised by what they are and not by their number, so one that was added on the main line stays and moves nothing.

### D4 — A merge can be refused

The merge is refused, with the reason, when the main line compared with the start was converted, has another canvas size, has lost a layer or a frame, or has them in another order. A merge that fails for any other reason also shows a message. In both cases nothing has changed: the result is made completely before anything is put in its place.

### D5 — What the user decides, and when

He is asked before the merge, in one window, and only about colours: those that one side removed, those that must go when there are more than `MAX_PALETTE_SIZE` (256), and he is told there which colours are repeated. If he cancels, nothing is merged. He is never asked about pixels.

### D6 — One step of the main line's history

- Every line has its own history. A merge is one step of the main line's.
- The step holds the finished result and exchanges the whole content of the drawing, palette included. Undo exchanges it back. This is the way a jump to a checkpoint already works, so the steps before the merge still find the layers they were made on.
- Undo also lists the branch again, with its records, its drawing, its palette and its own history. Redo puts the same result back and asks nothing.

### D7 — The palette of a line

- A palette belongs to its line. It is identified by the line itself and not by a name, so a branch made later under an old name is not taken for the earlier one.
- A palette change on a branch is recorded as one operation that holds the whole list of colours after it. The latest one counts.
- For each branch, the palette of its start stays known until the branch is merged, because D2 needs it.
- Nothing of this is written to a file (ADR-0052).

## Points that go beyond the project owner's rulings

Each of these was needed to make the rule complete. None was put to him before in these words. His acceptance of this record includes them; any of them can be changed first.

1. **What a branch is, at a merge, is its record** (D1). Work of a kind that a branch does not record does not come in: layers and frames added or removed on the branch, groups, masks and the canvas size. That is so today, and this record does not repair it. The diff view says so before the merge; the Merge button alone does not. If he painted on a layer that he added on the branch, the merge fails and the general message is shown. Undo brings the branch back after any merge.
2. **Repeats of one colour are told apart** (D2, D3). If a palette holds red twice and he repaints a pixel from the first red to the second, that counts as a change, although it looks the same. Otherwise the pixel would not keep "its own one of the repeats".
3. **A pixel repainted in its starting colour is not changed** (D3), also when the branch's palette was reordered in between. If the main line changed that pixel, the main line's pixel stays.
4. **A pixel that nobody edited and that looks different on both sides**, because both palettes were reordered, shows what the main line shows (D3). This is recorded as a reading in the specification and he has not confirmed it by name.
5. **A layer that only the main line has, when the branch reordered the layers,** stays directly above the layer it stood on; if it was the lowest one, it stays the lowest. Without this rule a new background could end up on top.
6. **Redo after more work on the branch** (D6). If he undoes a merge, works on the branch again and then presses Redo, the merge comes back exactly as it was, and the branch stays listed with the later work. Nothing is lost, and that work can be merged afterwards.
7. **The line under the branch list** that says "Merged branch ..." is emptied by Undo and comes back with Redo. Otherwise it would report a merge that is no longer there.
8. **Memory** (D6). Each merge in the history keeps one more whole drawing in memory. A jump to a checkpoint can remove the oldest steps to stay within its limit; a merge does not, because earlier steps must stay undoable. There is no upper limit, and the size for a drawing of 7680 x 4320 pixels is not measured yet.
9. **Real-time sessions** (D7). The recorded palette change is for branches only. It is not sent to other people in a session, and the format of what is sent does not change.

## Alternatives Considered

| Alternative | Why it was not chosen |
| --- | --- |
| Record the main line's edits too, and join two lists of edits | Measured: it keeps four of the eight kinds of main-line work. Conversions, layers and frames have no record, and a long session on the main line reaches the limit of 4096 records |
| Keep joining by squares, latest edit wins (ADR-0028 as first written) | One pixel painted on a branch replaces up to 4095 pixels of the main line. The project owner chose pixel by pixel |
| Compare the pixels first, then the palettes | A number has no meaning before the palettes agree. Two different colours with the same number would count as equal |
| Compare numbers and not colours | A reordered palette would change nothing in the comparison, and what he sees on the branch would not be what is merged. He chose what he sees |
| Take the branch's drawing on screen in place of its record | It would bring in work that the diff view says will not be merged, without any rule for joining layers, frames or masks. That is a decision of its own, for a later job |
| Make the merge a list of single steps in the history | Undo would stop halfway, with pixels of one palette and the colours of another |
| Put the merged drawing in as a new drawing | The steps before the merge would act on a drawing that is no longer on screen. That is the fault found when a branch is left and entered again |
| Give a palette an identifier of its own, saved in the project file | A branch is not saved, so the identifier would name nothing after the project is opened again. The line already identifies its palette |

## Consequences

**Accepted costs.**

- A merge makes two drawings from records and compares them with a third. The time for 7680 x 4320 pixels is not measured. It is measured and reported when it is built.
- A merge can now ask, and can be refused. A palette with a deliberate repeat brings the window up at every merge. He was told this before he chose it.
- Numbers of main-line pixels can change at a merge, so that their colours do not.

**What this enables.** A branch can hold a palette without losing it. Kinds of branch work that are not recorded today, such as layers and frames, can be added later as further records and joined by the same comparison with the start. A project file that keeps its branches can hold the lines as D1 and D7 describe them.

**What it constrains.**

- A new kind of branch work needs a record, a way to join it against the start, and a line in the diff view.
- A command that changes pixel numbers and the palette together must report both changes, or a branch keeps only one of them.
- Everything that holds a pixel number and belongs to the drawing must be renumbered at a merge. Tilemaps are not concerned: they accept RGBA tiles only.
- The rule lives in `logic/` and knows nothing of windows. The window shows what the rule reports and hands back what the user chose.

## Compliance

- The scenarios `SC-L010-1` to `-11`, `SC-L011-1` and `-2`, `SC-L012-1` to `-8` and `SC-L013-1` to `-9` are tests of the rule without a window. Two of them are property tests over generated drawings.
- `SC-UI-029-1` to `-3`, `SC-UI-030-1` to `-3`, `SC-UI-031-5` to `-8`, `SC-UI-032-1` to `-3` and `SC-UI-036-1` to `SC-UI-040-2` run in the real window.
- `check_layering` and `check_cycles` hold the rule in `logic/`.
- Points 2, 3, 5, 6 and 7 of the section above have no scenario in the specification. Each gets a test named for its point.

## Not established

- Nothing of D2, D3, D6 or D7 is built. A prototype of the comparison by pixels, without palettes, kept both sides' work in one square.
- Memory and time for large drawings, as said above.
- Anything outside Windows.

## Amendment - 2026-12-31

**Accepted** by the project owner on 2026-12-31: "8, I accept all."

The decision and D1 to D7 stay as they are. Points 1 and 5 of "Points that go beyond the project owner's rulings" are made exact.

1. **Point 1, something added and deleted again.** A layer or a frame that was added on the branch and is no longer there when the branch is merged does not stop the merge, whatever was done on it. Nothing of it comes in. Other work on the branch comes in as always, also the move of another layer that was made while the added one was in the list. If the deletion is taken back with Undo, the merge fails as point 1 says.
2. **Point 1, changes that a branch does not record.** Five more kinds stay on the branch and do not come with a merge: a layer's blend mode, a smart layer's source, a frame's duration, the order of the frames, and a move of a layer into or out of a group. The diff view says so before the merge.
3. **Point 1, further kinds of the same sort.** The same holds for the order of the layers inside a group, the frame tags, the reference mark of a layer, a drawing moved or copied to another cell of the timeline, and tilesets and tilemaps.
4. **Point 5, a layer removed on the branch.** The removal of a layer that was there when the branch was made does not come with the merge. If the order of the other layers was changed on the branch, that layer stays directly above the layer it stands on in the main line; if it is the lowest there, it stays the lowest.
