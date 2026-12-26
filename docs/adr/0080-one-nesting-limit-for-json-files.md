# ADR-0080 — One nesting limit for JSON files: 24 levels, the same to create, save and open

| Field | Value |
|---|---|
| Status | **Proposed** |
| Date | 2026-12-22 |
| Author | Architecture |
| Feature | Project save integrity — one nesting limit (`REQ-PSI-DATA-009`) |
| Grounded by | `REQ-PSI-DATA-009` (one fixed nesting limit, the same whether content is created, handled, saved or opened); the maintainer's decision of 2026-12-22 ("There should be a fixed limit in the maximum nesting the product naturally can create and handle, and that goes in general (same limit to create, handle, save and open)"); the nesting measurements of 2026-12-22 (an internal measurement record outside this repository); Constitution Article II (a numeric value is defined once, in `logic/constants.py`, with its source) and Article VII (validated, bounds-checked load) |
| Supersedes | ADR-0014, **in part**: its statement that unmodelled content, group layers included, survives round-trip holds only for files within this limit. The rest of ADR-0014 stands |
| Superseded by | — |
| Relates to | ADR-0014 (Tiled map files), ADR-0022 (macro files and plugin manifests), ADR-0006 (layer groups in project files) |

## Context

The product reads and writes several kinds of JSON file. The **nesting** of such a file is the largest
number of `[` and `{` open at the same time anywhere in its text. The outermost bracket is level 1, and
brackets inside quoted text do not count. Nesting is not folders on disk and not layer groups: one layer
group in a project adds two levels.

**No limit of the product's own exists today.** What stops a deep file is the interpreter. Measured with
CPython 3.14.10 on Windows:

- The JSON parser fails at about 16,900 levels of nested lists and about 14,300 levels of nested objects.
  The figure moves by about ten levels between runs, because it is a guard on the C stack and not a count.
- A macro's step parameters load to about 493 levels and save to about 496, because a recursive check in
  Python reaches the recursion limit.
- A Tiled map can be read with about 7,750 nested groups and written back with about 5,800.

So the limit differs per file kind, differs between opening and saving, and depends on the machine. The
failure is a `RecursionError`. Only the project reader turns it into its ordinary "cannot be read"
failure; at the other readers it escapes.

**The product itself never needs that depth.** The deepest file each of its own writers makes:

| File | Deepest the product writes |
|---|---|
| Timelapse recording (`.pixtimelapse`) | **24** |
| Project (`.pixproj`) | 22 |
| Macro (`.pixmacro`), with the product's own steps | 7 |
| Tiled map, exported | 6 |
| Plugin manifest | none is written; a real one needs 2 |

**What the earlier records say.** Neither ADR-0014 nor ADR-0022 sets a limit on nesting.

- ADR-0014 lists what a Tiled import checks: geometry, layer sizes, tile ids, payload size, encoding,
  compression and orientation. Nesting is not in the list. It also says that fields the product does not
  model, "object/image/group layers" among them, are "**preserved verbatim**", and that "every foreign
  concept survives round-trip". It names `zstd` layers and external `.tsx` tilesets as what is refused.
  **That promise has no bound, and this record supersedes it in part.** It no longer holds for a file past
  the limit: such a map or linked tileset is refused at import, and content that an export would write past
  the limit is refused at export. Within the limit it holds as written. Everything else in ADR-0014 stands:
  its encodings, its handling of tile ids and flips, its embedded export, its import of external `.tsj`
  tilesets, its other checks, and its refusal of `zstd` and `.tsx`.
- ADR-0022 says a macro file is loaded with "every field type/bounds-checked", and bounds the number of
  steps (`MAX_MACRO_STEPS`). It sets no bound on how deeply a step's parameters nest.

## Decision

**We will apply one fixed nesting limit of 24 levels to every project, timelapse recording, macro, Tiled
map and plugin manifest, the same to create, save and open.** A file nested 24 levels is accepted; a file
nested 25 is refused.

- **Where 24 comes from.** It is the deepest file the product itself writes. In a project, a top-level
  layer or group sits at level 5; each of the 8 nested groups allowed adds 2, which gives 21; that layer's
  mask adds 1, which gives 22. A timelapse recording holds a whole project body two levels further in,
  which gives 24. A lower figure would refuse a recording the product makes itself. A higher one would
  accept files deeper than anything it creates.
- **Stated, not derived.** The figure is one constant, `MAX_JSON_NESTING_DEPTH = 24`, in
  `logic/constants.py`. It is not computed from `MAX_GROUP_NESTING_DEPTH` (8). A derived figure would move
  silently when the group limit changes. A stated one makes that change fail a test, so the limit is
  raised on purpose or not at all.
- **Counted on the text, before parsing.** One function walks the JSON text once, without recursion, skips
  quoted text, and stops at the first bracket past the limit. The parser never sees a file that is too
  deep, so the result no longer depends on the interpreter's stack. A save is counted by the same function,
  on the text about to be written.
- **Opening.** A file past the limit is reported as a file of its kind that cannot be read, through the
  failure that reader already has, and nothing changes. A tileset file that a Tiled map links to is
  counted on its own, under the same limit.
- **Saving.** Content that would be written past the limit is refused before anything is written, as an
  ordinary failed save. A file already there stays byte-for-byte as it was. Plugin manifests have no save
  side, because the product only reads them.
- **Creating.** A macro recording that could only be saved past the limit does not become a macro when the
  recording stops. Layer groups keep their own limit of 8, which applies first.
- **One place.** The count, the reading and the writing live in one shared module of the data layer,
  `data/json_text.py`, which every reader and writer named here uses. The limit applies whoever calls
  them, the command-line tools included.

## Alternatives Considered

| Alternative | Why it was not chosen |
|---|---|
| Keep the interpreter's limits and only turn the `RecursionError` into the ordinary failure | The limit would still differ per file kind and per machine, and a file could be opened that can never be saved again. The maintainer asked for one limit, the same in both directions |
| Derive the figure from `MAX_GROUP_NESTING_DEPTH` | A change of the group limit would move the file limit without anyone deciding it. The formula would also need four more numbers that are facts of the file format, not tuning values |
| A higher figure, with spare room for other programs' files | It would accept files deeper than the product can create, which the decision excludes, and any figure above 24 would be a guess |
| A separate, higher limit for Tiled maps | It would admit more maps from other programs, but the limit would no longer be one figure for every file |
| Count after parsing, on the parsed content | The parser is the part that fails on a deep file, so the count would come too late |
| Widen the error handling at each reader | The same fault was found at several readers separately. Each would keep its own copy, and the count would still need a home |

## Consequences

**Accepted costs.**

- **Some valid Tiled maps are refused.** Tiled sets no bound on how deeply its groups nest, and such maps
  are imported today. Each group adds two levels, so the import stops here:

  | Tile layer inside the groups | Nested groups that still import | First refused |
  |---|---|---|
  | Infinite map, plain cell lists | 9 (24 levels) | 10 (26 levels) |
  | Infinite map, compressed cells | 9 (23 levels) | 10 (25 levels) |
  | Fixed-size map, plain cell list | 10 (24 levels) | 11 (26 levels) |

  Other nested content of a map, such as nested custom properties, counts in the same way. How many maps
  in use are that deep was not measured.
- **An imported map can be refused on export.** A linked tileset file with extra content at level 23 or 24
  is accepted, but an export writes that content two levels further in, which is past the limit.
- **Files past the limit that open today no longer open.** None holds only content the product creates. They
  are deep Tiled maps, exports of such maps included; a macro whose script gave a step parameters nested
  past the limit; and a plugin manifest with such content of its author's own.
- **There is no spare room.** The product's deepest file is exactly at the limit.
- **Every read and write counts first.** On synthetic text the count took 12 ms over 128 MB of pixel data,
  where parsing took 0.17 s, and 0.8 s over 235 MB of plain cell numbers, where parsing took 4.1 s.

**What this enables.** A file that can be opened is within the same limit as a file that can be saved. A
file of any depth, 100,000 levels included, ends in the ordinary failure of its kind instead of an escaped
error. The answer is the same on every platform.

**What it constrains.**

- **A change that makes the product write a deeper file must raise the limit in the same change.** This
  covers a new level in the project format, a higher group limit, and a recording that wraps the project
  body once more.
- A new JSON file format that belongs to these kinds reads and writes through `data/json_text.py`.
- The asset library, reference board, favourites, cloud and guide readers parse JSON on their own and are
  not covered by this record.

## Compliance

The tests ship with the change that implements this record:

- `testing/suites/data/test_json_nesting_limit.py`: the count itself, checked against an independent count;
  project files at 24, 25 and 100,000 levels; the deepest file the product writes.
- `testing/suites/data/test_macro_manifest_damaged.py` and
  `testing/suites/data/test_timelapse_tiled_damaged.py`: the same limit at the other readers and writers.
- `testing/suites/ui/test_damaged_file_notices.py`: the notice the window shows for each refusal.

**What has no detector.** Two things rest on review:

- No gate finds a new reader or writer that parses JSON without `data/json_text.py`.
- The deepest-file test fails only for structure its own document contains. A new nested field that the
  test's document does not use shows up as a refused save, not as a failing test, so whoever adds one
  extends that document.
