<!-- surface-only: bundle — in-app orientation content; only lightly covered by the site's index.md framing prose, no dedicated site page by design -->
# Getting started & the workspace

![PixelArt Creator](pac-logo.png)

Welcome to **PixelArt Creator** — a desktop pixel-art studio with an 8K canvas, a
non-destructive layer system, an animation timeline, a tileset/tilemap editor, an
export pipeline, automation and scripting, visual aids, and cloud and collaboration tools.
This topic orients you to the workspace so the rest of the guide makes sense.

## The main window at a glance

- **Menu bar** (top) — the entry point to every command, grouped into menus such as
  **File**, **Edit**, **View**, **Cloud**, and **Help**. The in-app User Guide you
  are reading now is opened from **Help ▸ User Guide** (or by pressing **F1**).
- **Canvas** (centre) — the drawing surface. See
  [The canvas: zoom, pan & the grid](canvas-and-view.md).
- **Docks / panels** (sides) — the layer panel, the animation timeline, the Tileset Editor
  panel, and the cloud/collaboration panels. Most panels can be toggled on or off and
  arranged to suit your workflow.
- **Status bar** (bottom) — progress indicators for background
  work (exporting, playback preparation, cloud saves), and brief notices.

## Documents & tabs

Each open drawing is a **document** shown in its own **tab**. A document has a size,
a colour mode (**RGBA** or **Indexed**), a palette, a layer tree, and — if you
animate it — a list of frames. You can keep several documents open at once; see
[Multiple canvases (artboards)](multi-canvas.md). Documents are saved as
**`.pixproj`** project files, the validated, versioned save format the whole app
(and the cloud layer) uses.

A saved project's file name always ends in `.pixproj`, in lower case: the editor
adds or adjusts that ending if the name you give does not have it. If the file it
is then about to write is a different file from the one you named, and it already
exists, the editor asks **Replace File?** before writing anything. **Replace**
saves your project over that file. **Cancel** leaves the file as it was and does
not save your project; it is the default button, and pressing **Esc** or closing
the question does the same.

## Undo & redo

Almost every edit — painting, a layer change, a transform, a frame edit, an
automation run — is pushed onto the document's **undo stack** as **exactly one**
step. **Undo** reverses the last step and **Redo** re-applies it. Undo history is
**per tab**, so undoing in one document never reaches into another. A handful of
actions are intentionally *not* undoable because they are view state rather than
edits: selecting or scrubbing a frame, toggling onion skinning, adding a guide, and
opening the cloud/collaboration panels.

## Themes (style, light & dark)

Everything about the application's look lives in the **Theme** menu. Every choice
applies at once and is remembered the next time you start the application.

- **Style** — a submenu with three visual styles: **Washi & Kintsugi** (the
  default), **Edo Night** and **Arcade Kikko**. Each is a complete look for panels,
  dialogs, borders and the pattern areas of the window.
- **Light** / **Dark** — the colour mode, chosen independently of the style. Every
  panel, dialog, overlay, and this User Guide render correctly and stay legible in
  both. Colours are defined once by role, so the theme is consistent everywhere.
- **Use system font** — switch the interface from the bundled pixel typeface (Nifen
  Art) to your operating system's interface font.
- **Pixel-perfect interface** — on by default. It scales the interface by whole
  numbers only, so pixel art stays crisp on displays with a fractional scale (for
  example 125 % or 150 %). A change takes effect the next time you start the
  application.

## Version & About

The window title always reads **PixelArt Creator** followed by the running
version — the exact number your build is on — with no extra step needed to
find it. For the full picture, choose **Help ▸ About PixelArt Creator** (on
macOS: the application menu, next to Quit — the platform puts the entry
there). The About dialog shows the app's name, its version (selectable, so
you can copy it by hand), the licence, links to the source repository, the
documentation site and the releases page, and a **Copy** button that places
the version together with your operating system, Python and Qt/PySide6
versions on the clipboard in one line — ready to paste straight into a bug
report.

## Language

The interface is fully translatable. When you change the active language, every menu,
label, and message re-translates live — you do not need to restart. This User Guide's
chrome (its title, section labels, search box, and navigation) follows the active
language; guide content is shown in your language when a localised version is bundled,
otherwise it falls back to the default (English) text.

## Keyboard shortcuts

This is the complete table of the application's keyboard shortcuts — every tool
key, both toggles, the two ways to clear a selection, and the core file/edit/help
actions. Every other page in this guide that mentions a keyboard shortcut links
back to this table rather than repeating it.

| Shortcut | Action |
| --- | --- |
| **A** | Pencil tool — freehand pixel painting. |
| **Shift+A** | Colour picker tool — pick up a colour from the canvas. |
| **Q** | Eraser tool. |
| **S** | Rectangle tool. |
| **W** | Line tool. |
| **Shift+W** | Ellipse tool. |
| **D** | Rectangle select tool. |
| **F** | Fill tool. |
| **Shift+F** | Dither tool. |
| **E** | Lasso select tool (free-hand). |
| **Shift+E** | Magic wand tool (contiguous colour). |
| **Shift+S** | Toggle **Filled Shapes**, shared by the rectangle and ellipse tools. |
| **Shift+R** | Toggle **Pixel Perfect** on every open tab's canvas view. |
| **Shift+Q** | Clear the selection contents. |
| **Delete** | Clear the selection contents (a second shortcut for the same action). |
| **Ctrl+N** | New document. |
| **Ctrl+O** | Open an existing project. |
| **Ctrl+S** | Save the active project. |
| **Ctrl+Z** | Undo the last reversible operation. |
| **Ctrl+Y** | Redo the last undone operation. |
| **F1** | Open this User Guide. |

The eleven tool keys above sit on the home row and its neighbours by design, so
your hand never has to leave typing position while you draw. **Shift+Q** and
**Delete** do the same thing — clearing a selection's contents — so whichever one
your hand is already near works.

A few more shortcuts live on the page they belong to, because they only make
sense once you know the feature: **Ctrl+Shift+E** opens Export, see
[Export & pipeline integration](export-and-pipeline.md); **Ctrl++** / **Ctrl+-**
zoom the canvas, and the pointer gestures that pan, zoom and pick colours by
wheel or middle-click, see [The canvas](canvas-and-view.md); **Ctrl+A** /
**Ctrl+I** / **Ctrl+Shift+A** / **Shift+H** / **Shift+V** and the selection-drag
gestures, see [Selection & floating move/copy](selection-and-transform.md);
**Ctrl+wheel**, **Ctrl+middle-click**, **Ctrl+left-click** and
**Ctrl+right-click** on the timeline, see [The animation timeline](animation-timeline.md).
**Space** toggles animation play/pause and is not a menu shortcut at all — it
only works while a document with more than one frame is open. **Esc** cancels
and **Enter** commits whatever in-progress action is active (most often a
floating selection move) — see
[Selection & floating move/copy](selection-and-transform.md) for exactly what
that covers.

## Where to go next

- Draw on the [canvas](canvas-and-view.md) and pick colours from the
  [colour hub](colour-hub.md).
- Organise your art with [layers](layers.md) and [blend modes](blend-modes.md).
- [Select and move](selection-and-transform.md) regions of your artwork.
- Animate with the [timeline](animation-timeline.md), build levels with the
  [tileset & tilemap editor](tileset-and-tilemap.md), and ship assets through
  [export](export-and-pipeline.md).
- Speed up repetitive work with [automation & scripting](automation-and-scripting.md),
  draw more precisely with [visual aids](visual-aids.md), and try the in-session
  [cloud](cloud-and-collaboration.md) and [collaboration](collaboration.md) tools (in this
  release they run in memory inside a single app window and do not connect you to other
  windows or other people).
