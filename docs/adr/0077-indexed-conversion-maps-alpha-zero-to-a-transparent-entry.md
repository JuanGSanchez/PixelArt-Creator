# ADR-0077 — Convert to Indexed converts the picture the canvas shows, maps alpha 0 to a transparent palette entry and every other pixel to a visible one, and carries the palette in its undo

| Field | Value |
| --- | --- |
| Status | **Accepted** |
| Date | 2026-12-26, revised and accepted 2026-12-27 |
| Author | Architecture |
| Feature | Colour and palette — transparency through Convert to Indexed (`REQ-P3-LOGIC-018` to `REQ-P3-LOGIC-022`, `REQ-P3-UI-014`) |
| Grounded by | `REQ-P3-LOGIC-018` (an alpha-0 pixel stays transparent: reuse the lowest-index alpha-0 entry, else append one); `REQ-P3-LOGIC-019` (every other pixel goes to the nearest entry whose alpha is above 0; no dithering, no options dialog); `REQ-P3-LOGIC-020` (a conversion that cannot keep the rule is refused and changes nothing); `REQ-P3-LOGIC-021` (Undo restores the palette exactly); `REQ-P3-LOGIC-022` (transparency survives save, reopen and Convert to RGBA); `REQ-P3-LOGIC-017` (`apply ∘ undo = identity`); the project owner's rulings that only alpha 0 counts as transparent, and that a frame with one layer converts to what the canvas shows, also when that layer is hidden, partly see-through, masked or a smart layer; issue #76; Article I (layering) |
| Supersedes | ADR-0008, **in part**: the word "(unchanged)" in D3's delegation of pixel conversion to `palette_ops.to_indexed`; D3's list of what the conversion command moves together, which now includes the palette; and D4's limit to a multi-layer document, because its rule, flatten and then index, now covers every frame. The rest of ADR-0008 stands |
| Superseded by | — |
| Relates to | ADR-0008 (the single colour-mode authority, and conversion as one document command), ADR-0075 (the form of a failure message) |

## Context

**Palette > Convert to Indexed** turns a blank, fully transparent document solid black (issue #76). ADR-0008 made the conversion one reversible document command and left the pixel mapping as it was. That mapping has no rule for transparency.

**What the code does today.** Each point was read in `logic/palette_ops.py` or measured on 2026-12-26 by running the conversion on small documents.

- `to_indexed` sends every pixel to the nearest palette entry, whatever its alpha. A new document's starter palette is six opaque colours with black first. A blank document over a palette of opaque black and opaque white gets index 0 everywhere, and reads back as `(0, 0, 0, 255)`.
- A transparent entry in the palette is not enough. With the default squared RGBA distance, a pixel `(255, 255, 255, 0)` over opaque white and `(0, 0, 0, 0)` goes to opaque white.
- A visible pixel can become transparent. With the default distance, a black pixel of alpha 1 or 100 goes to `(0, 0, 0, 0)` when the palette also holds opaque black. With the perceptual metric (`ciede2000`), a fully opaque black pixel does so too when the transparent entry comes first: for black, that metric does not tell the two entries apart.
- A frame with one layer is not flattened. The conversion indexes that layer's own buffer and ignores its visibility, opacity, mask and smart source. A hidden white layer shows an empty canvas and converts to white. A smart layer whose source layer was deleted still shows the source's picture, but its own buffer is blank, so the picture is lost. The docstring credits this path to D3 and D4 of ADR-0008; D4 describes flattening and names only multi-layer documents.
- Undo does not restore the palette. An entry appended after the conversion was applied was still there after its Undo. A conversion that adds an entry would therefore leave it behind.

**What already works.** The converted layer is a new one that takes only the name of the old one, and Undo puts the old layer objects back. `to_rgba` returns each entry's own alpha. An indexed document using an alpha-0 entry kept its indices and its palette through serialising and reading back. The canvas display of such an entry was not measured for this record.

**What makes this a decision.** All frames of a document share one palette, so whether to add an entry cannot be decided frame by frame. A palette holds at most 256 entries (`MAX_PALETTE_SIZE`), so there may be no room for one. The palette panel is also given the document's palette object and keeps it, so replacing that object would leave the panel showing an old one.

## Decision

**Convert to Indexed converts the picture the canvas shows for each frame. It gives every alpha-0 pixel a transparent palette entry and every other pixel a visible one, refuses when it cannot, and moves the palette together with the layers and the mode.**

"Transparent entry" means a palette entry whose alpha is 0, and "visible entry" one whose alpha is above 0. A pixel's alpha is its alpha in the image the conversion indexes, which is the flattened frame (D5).

### D1 — The mapping

| Pixel | Palette | Result |
| --- | --- | --- |
| alpha 0 | holds a transparent entry | the transparent entry with the **lowest index**; nothing is appended |
| alpha 0 | holds none, and has room | one entry `(0, 0, 0, 0)` is **appended at the end** and used |
| alpha 1 to 255 | holds a visible entry | the **nearest visible entry**; a transparent entry is never a candidate |

- The distance and the tie rule do not change: ties go to the lower index. Both metrics follow the rule, because the candidates are restricted before any distance is computed.
- With no transparent entry in the palette, every pixel of alpha above 0 keeps the index it gets today, except in the one-layer frames D5 names.
- With no alpha-0 pixel in the document, nothing is appended.
- The appended value is the existing constant `TRANSPARENT` in `logic/color.py`.

### D2 — One palette decision for the document, completed after the last frame

`Document.make_convert_to_indexed_command` prepares the conversion in one pass over the frames:

1. **Before the first frame** it chooses the palette to index against. If the document's palette holds no transparent entry and has room, that is a working copy with `TRANSPARENT` added at its end. Otherwise it is the palette as it stands.
2. **For each frame in turn** it flattens the frame (D5), indexes the result, notes whether any pixel has alpha 0, and releases the flattened image before it flattens the next frame.
3. **After the last frame** the added entry is kept only if some frame had an alpha-0 pixel. If none had, the palette stays as it was.

The entry can be added first and dropped later because a transparent entry is never a candidate for a visible pixel (D1). It changes no visible pixel's index, and when it is dropped no index refers to it.

Each frame is flattened once, and only one flattened image is in memory at a time, however many frames the document has. The document's own palette is not touched while the conversion is prepared.

That covers the flattened frames. It does not cover the pictures the compositor keeps of layer groups. `blend.composite_stack` stores the last picture it made of each group on the group itself, and reuses it while the group is unchanged. That picture is one compositing tile at most, 1024 by 1024 pixels or 4 MiB. A document with layer groups therefore needs up to 4 MiB more for each group in each frame, and this part does grow with the number of frames. The conversion did the same before this record, and this record does not change it.

`to_indexed` keeps its signature, applies D1 to the palette it is given, and never changes that palette. Given a pixel that has no entry it may use, it raises the error of D3. It never falls back to the nearest colour. Called directly with an empty palette, it keeps the `PaletteError` it gives today. The document command never makes that call, because its working copy of an empty palette already holds the added entry.

### D3 — Two refusals

The conversion is refused when:

1. the palette is full, holds no transparent entry, and at least one pixel has alpha 0; or
2. the palette holds no visible entry, and at least one pixel has alpha above 0.

A refusal is a typed error derived from `IndexedModeError`. It carries its reason as a value. It is raised while the conversion is being prepared, at the first frame that cannot keep the rule, so some frames may already have been indexed. Those results are discarded. The document changes only when the finished command runs, so after a refusal its pixels, palette, mode and undo history are as they were. The interface picks a translated message from the reason and shows it in the form ADR-0075 sets. It never shows the error's own text.

An **empty** palette has no rule of its own. If every pixel has alpha 0, the one entry is appended (D1) and the document converts. If a pixel is visible, refusal 2 applies. Today the conversion raises `PaletteError` in both cases (measured).

### D4 — The palette joins the command's atomic set

The conversion command moves the layer buffers, `Document.mode` **and the palette's entries** in one `FunctionCommand`. Undo restores all three and Redo applies all three again. The entries are set in place through `Palette.replace`, so the palette object stays the same one. Convert to RGBA records the palette in the same way, although it does not change it.

### D5 — Every frame is flattened first, a frame with one layer too

Each frame goes through `blend.composite_stack`, the function the canvas uses, and the result is indexed. The separate path for a single layer is removed.

- **What changes.** A single layer that is hidden or at opacity 0 converts to transparent, and so does every pixel its mask hides fully. A single layer that is partly see-through, or masked in part, is matched by its flattened colour and alpha. A single smart layer converts to the picture it shows. The refusals of D3 are judged on the same flattened pixels.
- **What does not change.** For a single layer that is visible, at full opacity, unmasked and not a smart layer, flattening returns every visible pixel byte for byte, so its index is the one it gets today. This was measured on 2026-12-27 over every pair of channel value and alpha (256 by 256) in each of the 12 blend modes, and on one random image larger than a compositing tile: no visible pixel differed. An alpha-0 pixel comes back as `(0, 0, 0, 0)`, which D1 maps in the same way whatever its hidden colour.
- **What the converted layer keeps.** Only its name. As today, it is a new layer that is visible, at full opacity, in normal blend mode, unlocked, without mask, reference flag or smart source. What those attributes did is already in its pixels, so the canvas cannot apply them a second time. Undo puts back the original layer with all of them.

## Alternatives Considered

| Alternative | Why it was not chosen |
| --- | --- |
| An alpha threshold: below some value, a pixel becomes transparent | The project owner ruled that only alpha 0 counts. No source gives a threshold value, and a faint pixel would disappear without the user asking |
| Dithering partly transparent pixels, or a dialog with options | Out of the requirement. It would also change the index of pixels that convert correctly today |
| Reserve index 0 for transparency | Every existing index moves by one, so opaque pixels would no longer get the index they get today |
| Decide inside `to_indexed`, one buffer at a time | The frames share one palette. Two frames could each append an entry |
| Flatten every frame, decide, then index | The same result, but one full picture per frame stays in memory until the end: 4 bytes per pixel, about 133 MB for each 7680 by 4320 frame. A long animation that converts today could run out of memory |
| Go through the frames twice, once to decide and once to index | About the same memory as one pass, but every frame is flattened twice. In the measurement under Consequences, 16 frames of three layers took 16.35 s instead of 8.56 s |
| Fall back to the nearest opaque colour when the palette is full | It is the defect this record removes, and it would happen without a word to the user |
| Replace or merge a palette entry to make room | It changes a colour the user chose, and the pixels that use it |
| Add an opaque colour when only transparent entries exist | No source says which colour, so one would have to be invented |
| Keep transparency in a separate mask beside the indices | It changes the project file's schema and ADR-0008 D2. An alpha-0 entry already survives a save |
| Put a new palette object in the document | The palette panel would keep showing the old one |
| Keep indexing a single layer's own buffer | An empty-looking canvas could still turn solid, a smart layer would lose its picture, and adding an empty layer would change the result. The project owner ruled against it |
| Flatten a single layer only when it is hidden, see-through, masked or smart | It keeps two paths and a list of cases to maintain. The measurement in D5 shows the direct path protects nothing |

## Consequences

**Accepted costs.**
- A conversion can add one entry to the user's palette. Undo removes it.
- A user with a full palette and no transparent entry must free a place before converting a document that has transparent pixels.
- The colour hidden under an alpha-0 pixel is lost on the way to indexed and back to RGBA: the pixel takes the entry's value. Undo restores the original bytes.
- A partly transparent pixel takes the alpha of the entry it maps to, which for an opaque entry means it becomes opaque. It never becomes fully transparent.
- A palette that already holds a transparent entry can give a visible pixel a different index than before. That is the correction, not a regression.
- A single layer that is hidden, see-through, masked or smart can convert to other colours than before. How often a partly see-through one does is not established.
- The hidden or masked pixels of a single layer are not kept in the converted document, as with several layers today. Undo brings them back.
- **A document whose frames have one layer takes longer to convert, and needs more memory while it converts, than before.** In the largest case measured, three frames of 7680 by 4320 pixels, the time went from 2.49 s to 9.36 s and the peak memory from 1107 MiB to 1720 MiB. This is the price of D5: such a frame was not flattened before, and now it is, as a frame with several layers always was. A document with several layers costs about what it did. The window waits while a conversion is prepared, as it did before. No requirement sets a limit on the time or memory of a conversion.
- **A document with layer groups keeps up to 4 MiB for each group in each frame, as before** (D2). The memory stays in use after the conversion, until the group changes or is discarded. With one group per frame, 16 frames of 1024 by 1024 pixels keep 64 MiB in this way, and three frames of 7680 by 4320 keep 1.3 MiB. Both figures are the same before and after this change.

| Document | Measure | Before | One pass (D2, D5) |
| --- | --- | --- | --- |
| 1 layer, 7680 by 4320, 3 frames | time | 2.49 s | 9.36 s |
| the same | peak memory | 1107 MiB | 1720 MiB |
| 1 layer, 7680 by 4320, 1 frame | peak memory | 1044 MiB | 1635 MiB |
| 1 layer, 1024 by 1024, 16 frames | peak memory | 48 MiB | 217 MiB |
| 3 layers, 1024 by 1024, 16 frames | time | 8.15 s | 8.56 s |
| the same | peak memory | 225 MiB | 221 MiB |

These figures were taken on 2026-12-27 on scratch copies of the code, on one Windows machine, with a palette of two colours and the default distance. "One pass" was a prototype, not the product's code. The peak is that of the conversion alone, as Python's memory tracing reports it, not that of the whole application. The times are indicative, because other work was running: a separate timing of a single one-layer frame of 7680 by 4320 put the flattening at 0.68 s of a conversion of 1.50 s, which is nearer twice the earlier time than four times. The figures for layer groups were taken later the same day on the same machine, on the code from before this change and on the product's code with it. The perceptual metric, Linux and macOS were not measured.

**What this enables.**
- One rule covers every frame: the same picture gives the same result however many layers it has.
- A blank document stays blank, and transparent areas survive Convert to Indexed, save, reopen and Convert to RGBA with no change to the file format.
- An export that needs a transparent index can take it from the palette.

**What it constrains.**
- Any new way of indexing a document flattens each frame first, keeps no more than one flattened frame in memory, takes the D2 decision once per document and carries the palette in its undo.
- Any new metric restricts its candidates to visible entries before it measures.
- `Palette.nearest_index` and `perceptual.nearest_index_perceptual` are general lookups and do not know this rule. Code that converts pixels goes through `to_indexed`.

## Compliance

When this record was first written, the rule was not built and the tests below did not exist. They are written before the code they cover, and the first must fail on the code from before this change.

- Logic tests for D1 to D4: a blank document, a mixed document, reuse at the lowest index, no needless entry, partial alpha under both metrics, both refusals with the document compared byte for byte, an empty palette with and without a visible pixel, and Undo and Redo of palette, layers and mode.
- Logic tests for D5: a single layer that is hidden, at opacity 0, partly see-through, masked, or smart. Each result is compared with that of the same document with an empty layer added. Undo brings back the mask and the smart source, and a hidden or masked single layer can cause a refusal.
- A logic test for D2, on a document without layer groups: the memory the conversion needs beyond its finished index buffers does not grow with the number of frames.
- A regression test compares each visible pixel's index with the index the conversion gave before this change, for palettes without a transparent entry and for a plain single layer in every blend mode.
- A data test covers save, reopen and Convert to RGBA.
- An interface test covers the refusal message, and the palette panel after a conversion and after its Undo.
- `scripts/check_layering.py` and `scripts/check_cycles.py`: the change stays in modules that exist, and adds no Qt to `logic/`.
- Four existing tests state the old behaviour and change with it. Three are in `testing/suites/logic/test_palette_ops_indexed.py`: `test_to_indexed_distance_includes_alpha`, `test_property_round_trip_colours_subset_of_palette` and `test_property_to_indexed_matches_nearest_index`. One is in `testing/suites/logic/test_document_convert.py`: `test_convert_to_indexed_empty_palette_raises_at_build`. A throwaway prototype of D1 to D5, run on 2026-12-27 against the eleven existing test modules that name the conversion, failed these four and passed the other 338. Without the prototype all 342 pass.
- **No detector:** nothing stops new code from calling `Palette.nearest_index` directly to convert pixels. That is left to review.
- **No detector:** the memory test for D2 allows room for two flattened frames, so it fails when one is kept for every frame and passes when two are held instead of one. A second one costs the same however many frames there are. That is left to review too.
