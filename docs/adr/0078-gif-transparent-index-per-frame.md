# ADR-0078 — A GIF with transparent pixels gives them one transparent palette entry, and joins separately encoded frames under one header

| Field | Value |
| --- | --- |
| Status | **Accepted** |
| Date | 2026-12-27 |
| Author | Architecture |
| Feature | Export — transparency and exact colours in GIF files (`REQ-P7-LOGIC-014`, `REQ-P7-LOGIC-015`, `REQ-P7-LOGIC-004`) |
| Grounded by | `REQ-P7-LOGIC-014` (an indexed document exports, each visible pixel with its palette entry's colour); `REQ-P7-LOGIC-015` (a pixel of alpha 0 is written with the transparent index, no other pixel is, and no earlier frame shows through); `REQ-P7-LOGIC-004` (the same input gives the same bytes); the project owner's ruling of 2026-12-27 on how such a file is written; the GIF89a specification, section 23 (transparent index and disposal, both per frame); Pillow issue 10691 and the measurements below |
| Supersedes | ADR-0019, **in part**: for a GIF with transparent pixels, its GIF option set, which has Pillow write the whole animation in one call and gives the palette all 256 colours. For a GIF of an indexed document, its way of choosing the palette, when the colours fit. The rest of ADR-0019 stands, and it stands in full for a GIF of an RGBA document without transparent pixels |
| Superseded by | — |
| Relates to | ADR-0019 (encoder options and byte reproducibility), ADR-0077 (transparent palette entries in indexed documents) |

## Context

GIF export drops transparency. `encode_gif` reads only the red, green and blue of each pixel, so a transparent area is written as an opaque colour.

A GIF can mark one palette entry as transparent, frame by frame. The direct way is to pass that entry to Pillow and let it write the animation, as the product does today. **With Pillow 12.3.0, the pinned version, that can produce a broken file:** when a completely transparent frame follows one that is not, Pillow writes a second file header in the middle of the file. A blank frame is ordinary in an animation, for example in a blinking sprite. The fault is Pillow issue 10691. Pillow 13.0.0 has it too.

Three more facts shape the decision. All were measured.

- A frame's colours are looked up in a list of 256 palette entries, and today the unused ones are filled with black. If the transparent entry sits among them, a dark visible pixel can be matched to it and vanish.
- GIF files without transparent pixels have no such fault, so nothing about how they are written needs to change.
- The palette is chosen by splitting the pixels into groups and averaging each. It can merge colours although fewer than 256 are used: in drawings of 256 by 256 with 24 distinct colours, up to 17 % of the visible pixels came out in another colour, and with 255 colours up to 92 %. Pillow's colour lookup adds errors of its own between colours only one step apart. An indexed document must keep its colours, and it could not be exported at all before.

## Decision

**When any exported frame has a pixel of alpha 0, the product writes those pixels with one transparent palette entry, encodes each frame on its own with Pillow, and joins the parts under one header. In such a GIF, and in every GIF of an indexed document, the visible colours are kept exactly when they fit. A GIF of an RGBA document without transparent pixels is written exactly as before, byte for byte.**

### D1 — Which GIFs change

- A GIF in which at least one flattened frame has a pixel of alpha 0, from any document: D2 and D3 apply. A pixel of alpha 1 to 254 does not count: it is written opaque, as today.
- A GIF of an indexed document without such a pixel: only the exact palette of D2 applies. Pillow writes the animation, as for other GIFs. No earlier file changes, because the product could not write one.
- All others take the unchanged code.

### D2 — The palette and the transparent entry

- **If the distinct colours of the visible pixels of all frames fit, they are the palette**, in ascending order, and each pixel gets its own colour. They fit up to 255 with a transparent entry (`MAX_PALETTE_SIZE - 1`), and up to 256 without one.
- If they do not fit, the shared palette is built as before, from the pixels whose alpha is above 0, with at most that many colours, and each pixel gets a near one.
- The transparent entry is the next one. Every pixel of alpha 0, in every frame, is written with it.
- A visible pixel is matched against the visible colours only. The transparent entry and the unused ones are never candidates.
- If no frame has a visible pixel, the palette holds the transparent entry alone.

### D3 — One encoded part per frame, one header

- Pillow saves each frame alone, with the same palette, that frame's delay, the loop count, the transparent entry, disposal 2 (`GIF_FRAME_DISPOSAL`), `optimize=False` and `interlace=0`.
- The file is the header, palette and loop block of the first part, then the image blocks of every part in order, then one end marker.
- If a part's header differs from the first, or a part does not have the expected layout, the export fails with `ExportError`. It never writes a guess.
- A single frame takes the same path.

Disposal 2 clears each frame before the next, so no earlier frame shows through. `interlace=0` is set because Pillow interlaces a frame it saves alone, from 16 pixels up, and does not interlace an animation.

## Alternatives Considered

| Alternative | Why it was not chosen |
| --- | --- |
| Let Pillow write the animation | It writes the broken file described above |
| Let Pillow write it, then remove the extra header | It depends on the exact shape of a fault that Pillow has already corrected in its development version |
| Wait for a Pillow release with the correction | 13.0.0 still has the fault, and which release will correct it is not known |
| Keep GIF files opaque | The project owner wants transparency kept through export |
| Reserve the transparent entry in every GIF | It changes the bytes of every GIF, and takes a colour from those that need none |
| Write our own GIF encoder | Much more code to maintain. Only the joining is missing |
| Keep exact colours in every GIF | It changes the bytes of GIFs that users already export from RGBA documents |

## Consequences

**Accepted costs.**
- The product maintains code that reads the block structure of a GIF. It relies on how Pillow lays out a one-frame file. A Pillow upgrade can break it, and then the export fails with an error.
- A GIF with transparent pixels has at most 255 visible colours instead of 256.
- Equal frames in a row are all kept in such a GIF. In other GIFs Pillow still merges them into one with the added delays. Playback is the same; the number of frames in the file is not.
- Partly transparent pixels become opaque in a GIF, as today. The format has no partial transparency.
- A GIF of an RGBA document without transparent pixels can still show pixels in another colour, from about 16 to 24 colours up at 256 by 256 pixels, or with fewer when they are very close, as today. So can any GIF whose visible colours do not fit.

**What was measured**, on 2026-12-27, with Pillow 12.3.0 on one Windows machine. The two tables come from a prototype, not from the product's code.

| 340 sequences of 1 to 4 frames, at 8 by 8 and again at 32 by 32 pixels | Pillow writes the animation | Joined parts |
| --- | --- | --- |
| files with a second header, at each size | 162 | 0 |
| files with a wrong transparent area, colour or delay, where the frame count allowed the comparison | 0 | 0 |
| of 160 sequences at 32 by 32 without equal neighbours, those in which Qt's image reader found frames missing | 93 | 0 |

| File size in bytes, 16 frames | Pillow writes the animation | Joined parts |
| --- | --- | --- |
| 64 by 64, a small moving figure | 14,545 | 4,639 |
| 256 by 256, a small moving figure | 17,815 | 13,542 |
| 256 by 256, mostly one colour | 19,124 | 11,017 |
| 256 by 256, mostly noise | 508,343 | 500,301 |

- The time was the same both ways in these four cases, within 0.03 s.
- The same input gave the same bytes twice in one process and once in a second one.
- With black in the unused lookup entries, 45 near-black visible pixels of one 64 by 64 frame became transparent. With the rule of D2, none did.
- The product's code, before the exact palette was added: 1532 sequences, up to 257 by 129 pixels, read by Pillow and by Qt. No wrong transparent area, no wrong frame count, one header each. GIFs without transparent pixels had the bytes of the code before this change.
- The exact palette, as a prototype: 216 GIFs of indexed documents, 16 to 256 pixels a side, 4 to 255 colours, some only one step apart, with and without transparency, read by Pillow and by Qt. No wrong colour. 400 GIFs of RGBA documents without transparent pixels kept their bytes.

**What was not measured.**
- Any reader other than Pillow and Qt. Browsers, image editors and chat programs were not tried. The GIF specification leaves open what "clear to background" shows over a transparent background, so a reader could differ.
- Linux and macOS.
- File sizes beyond the four cases above. A case where the joined file is larger was not found, but it was not searched for either.
- Memory use and time of the exact palette on large canvases.

**What this enables.** An animation with blank frames and transparent areas exports as a valid GIF on the pinned Pillow version.

**What it constrains.**
- Going back to Pillow's own animation writer, once a release has the correction, changes the bytes and can change the number of frames. It needs a new record.
- Code that matches visible pixels to a palette with a transparent entry leaves that entry out of the candidates.

## Compliance

The tests below are written before the code they check.

- Logic tests in `testing/suites/logic/test_export_gif_transparency.py`: each decoded frame is transparent exactly where it must be; no earlier frame shows through; partial alpha stays opaque; one header, at the start, when a blank frame follows one that is not; a document with no visible pixel; more than 255 colours with near-black ones; the delay of each frame; the same bytes in two processes.
- Logic tests in the same module and in `testing/suites/logic/test_export_indexed.py`: when the colours fit, every visible pixel has its own colour, at the limits of 255 and 256 too.
- A regression test compares the GIF of an RGBA document without transparent pixels, byte for byte, with files recorded from the code before this change.
- `scripts/check_layering.py` and `scripts/check_cycles.py`: the change stays in `logic/export.py` and adds no Qt to `logic/`.
- **No detector:** nothing tests other GIF readers. That is left to a check by hand.
