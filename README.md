![PixelArt Creator](pixelart_creator/icons/app/app-icon-256.png)

# PixelArt Creator

[![CI](https://github.com/JuanGSanchez/PixelArt-Creator/actions/workflows/ci.yml/badge.svg)](https://github.com/JuanGSanchez/PixelArt-Creator/actions/workflows/ci.yml)
[![Docs](https://github.com/JuanGSanchez/PixelArt-Creator/actions/workflows/docs-pages.yml/badge.svg)](https://github.com/JuanGSanchez/PixelArt-Creator/actions/workflows/docs-pages.yml)
[![Build installers](https://github.com/JuanGSanchez/PixelArt-Creator/actions/workflows/build-installers.yml/badge.svg)](https://github.com/JuanGSanchez/PixelArt-Creator/actions/workflows/build-installers.yml)
[![License](https://img.shields.io/github/license/JuanGSanchez/PixelArt-Creator)](https://github.com/JuanGSanchez/PixelArt-Creator/blob/main/LICENSE)
[![Latest release](https://img.shields.io/github/v/release/JuanGSanchez/PixelArt-Creator)](https://github.com/JuanGSanchez/PixelArt-Creator/releases)
[![Downloads](https://img.shields.io/github/downloads/JuanGSanchez/PixelArt-Creator/total)](https://github.com/JuanGSanchez/PixelArt-Creator/releases)
[![Last commit](https://img.shields.io/github/last-commit/JuanGSanchez/PixelArt-Creator)](https://github.com/JuanGSanchez/PixelArt-Creator/commits/main)
![Python](https://img.shields.io/badge/python-3.14%2B-blue)
![UI](https://img.shields.io/badge/UI-PySide6%20%2F%20Qt6-41CD52)
![Platforms](https://img.shields.io/badge/platform-windows%20%7C%20macos%20%7C%20linux-lightgrey)

*[Leer en español](README.es.md)*

**PixelArt Creator** is a cross-platform pixel-art creation platform built on Python and
PySide6 (Qt 6). It pairs a large, 8K-capable editable canvas with a non-destructive layer
model and a fast, region-scoped compositor, and grows outward into animation, tilemaps, a
byte-reproducible export pipeline, automation and scripting, non-destructive visual aids,
an in-session cloud and collaboration layer, and a studio-level team & asset-management layer — all
documented from inside the app by a comprehensive, offline User Guide.

Its architecture is a strict three-layer split: `ui/` (PySide6), `logic/` (pure Python, no
Qt), and `data/` (I/O, no Qt). Domain behaviour lives in the pure layers and is fully
unit-testable headless; Qt is confined to the UI layer.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/screenshots/main-canvas-layers-dark.png">
  <img src="docs/images/screenshots/main-canvas-layers.png" alt="PixelArt Creator's main canvas and layer panel, editing a layered pixel-art scene." width="960">
</picture>

*PixelArt Creator's main canvas and layer panel (dark theme shown above on GitHub's dark
mode; light theme in the fallback image) — see the [Gallery](#gallery) below for more.*

## Key features

The platform has been built in phases; the capabilities below are **shipped**.

- **Canvas & drawing** — a large 8K-capable editable grid with zoom, pan, a pixel grid and
  snapping, nearest-neighbour rendering, and left-click paint / right-click contextual menu.
- **Colour** — a contextual right-click colour hub with a persisted favourites list, an RGB
  colour wheel, and live colour-theory harmonies (complementary, analogous, triadic,
  split-complementary, plus shade/tint ramps).
- **Layers** — a non-destructive layer system with groups, opacity, visibility, locks,
  masks, reference and smart layers, twelve blend modes, and RGBA/indexed colour modes.
- **Selection & transform** — rectangle / lasso / magic-wand selections and a floating
  move/copy preview with add/subtract gestures, commit and cancel.
- **Animation** — a frame timeline with per-frame duration, playback modes
  (loop / once / ping-pong / reverse), onion skinning, and named frame tags.
- **Tilemaps & level design** — slice an image into a tileset, paint a multi-layer infinite
  tilemap with stamp / erase / fill, resolve borders with Blob-47 auto-tiling, and
  import/export Tiled-compatible JSON.
- **Export pipeline** — export as PNG, animated GIF, sprite sheet or packed texture atlas
  with Aseprite-style JSON metadata and Unity / Godot engine presets; batch export; and a
  headless command-line exporter. Output is byte-reproducible for a fixed input.
- **Automation & scripting** — record and replay deterministic macros, run a bounded,
  allow-listed command DSL (no `eval`/`exec`), batch-recolour many targets at once,
  generate content procedurally, and run any automation headlessly from the command line.
- **Visual aids** — a live real-size preview, guides & rulers with snapping, isometric and
  perspective grids, a PureRef-style reference board, multiple synced views of one document,
  and reproducible timelapse recording — all non-destructive.
- **Cloud & collaboration** — in this release everything here runs in memory. Save and open
  projects through a provider-agnostic cloud interface, with version history and an autosave
  copy: **Cloud ▸ Connect…** uses a built-in in-memory adapter, so history and the autosave
  copy last only until you close the app and do not survive a crash or restart. Share a
  project with a member roster (owner / editor / viewer), threaded comments and presence;
  these also live in memory, inside one app window, so another window or another machine
  does not see them. Git-like art branching with conflict-free merge is a local, in-session
  feature. Not available in this release: the Google Drive, OneDrive and Dropbox providers
  exist in the storage layer but cannot be selected from the Cloud menu, and real-time
  co-editing with live cursors is built but **Start Real-time…** cannot connect.
- **Team & asset management** — catalog sprites, animations, tilesets, tilemaps and palettes
  as named, tagged, searchable assets stored once by content (de-duplicated); a queryable
  dependency graph with a passive break indicator; an append-only per-asset version history;
  reference-not-copy reuse across projects; and export/import of a project's referenced
  assets. The library is always local: an optional cloud-backed blob store exists in the
  storage layer but is not connected in this release.
- **AI assistant** — an in-app, **model-agnostic** chat dock that drives the editor in plain
  language over the same safe, `eval`-free automation layer, opened from **Help ▸ AI Assistant**.
  You supply any **OpenAI-compatible** or **Anthropic** provider (**Endpoint URL**, **Model** and **API key** — a
  key must be stored even for a local model server); the assistant is optional, and your key
  is stored in the **OS keyring**, never in the project file. Actions are tiered for safety —
  reversible edits apply automatically and stay undoable, while destructive actions ask for
  confirmation first.
- **In-app User Guide** — a complete, offline, searchable guide covering every functionality
  area, opened from **Help ▸ User Guide** or **F1**.

## Gallery

<table>
<tr>
<td width="50%"><img src="docs/images/art/character-sprite.gif" alt="Animated GIF of the pixel-art adventurer character's 8-frame walk cycle, looping." width="100%"><br><sub>Character animation — 8-frame walk cycle</sub></td>
<td width="50%"><img src="docs/images/art/layered-scene.png" alt="Pixel-art scene with a dithered sky, shaded hills, a tree and a house, built from 5 layers in PixelArt Creator." width="100%"><br><sub>Layered scene — 5 non-destructive layers</sub></td>
</tr>
<tr>
<td><img src="docs/images/art/tilemap-level.png" alt="Top-down pixel-art tilemap level with a grass base, a pond, a stone border and a Blob-47 auto-tiled dirt path." width="100%"><br><sub>Tilemap level — Blob-47 auto-tiling</sub></td>
<td><img src="docs/images/art/procgen-contact-sheet.png" alt="Contact sheet of 5 procedurally generated textures (value noise, gradient noise, OpenSimplex, cellular automata, dithered gradient) curated onto one shared palette." width="100%"><br><sub>Procedural generation & automation</sub></td>
</tr>
<tr>
<td><img src="docs/images/screenshots/animation-timeline.png" alt="PixelArt Creator's animation timeline dock showing the 10-frame adventurer sprite with idle and walk frame tags." width="100%"><br><sub>Animation timeline</sub></td>
<td><img src="docs/images/screenshots/tilemap-editor.png" alt="PixelArt Creator's tilemap editor with the Ground and auto-tiled Path layers and the Blob-47 auto-tile control." width="100%"><br><sub>Tilemap editor</sub></td>
</tr>
<tr>
<td><img src="docs/images/screenshots/colour-hub.png" alt="PixelArt Creator's Colour Hub popup with an active teal colour selected." width="100%"><br><sub>Colour Hub</sub></td>
<td><img src="docs/images/screenshots/user-guide.png" alt="PixelArt Creator's in-app User Guide dialog, English content." width="100%"><br><sub>In-app User Guide</sub></td>
</tr>
</table>

Every example image above was created with PixelArt Creator itself, and can be regenerated
from the committed product state with [`scripts/showcase/`](scripts/showcase/README.md).

## Deploy / Install / Launch

### Requirements

- **Python 3.14 or newer** (`requires-python = ">=3.14"`) — that is the install floor.
  The project itself develops and tests against an exact pinned interpreter, **3.14.10**
  (`.python-version`), which is what CI and the deployment image run; a newer 3.14.x (or
  later) satisfies the floor for running the application.
- Runtime dependencies are declared in `pyproject.toml` and installed automatically:
  PySide6 (Qt 6), NumPy, Pillow, and the collaboration libraries `pycrdt` and `websockets`.

### Install

Install from a source checkout with pip:

```sh
pip install .
```

The distributed package name is **`pixelart-creator`**.

An optional extra enables live cloud-provider credential access:

```sh
pip install ".[cloud_live]"
```

The `cloud_live` extra adds OS-keyring support (`keyring`) used by the real Google Drive /
OneDrive / Dropbox provider adapters in the storage layer. It is **not** required for offline
use, for the in-memory collaboration paths, or for the rest of the platform. This release has
no Cloud menu command that selects one of those providers, so the extra does not by itself
enable live cloud storage in the desktop app.

Developers can install the test/lint toolchain with the `dev` extra:

```sh
pip install ".[dev]"
```

### Command-line entry points

Installing the package provides three console commands (declared in
`pyproject.toml` under `[project.scripts]`):

- **`pixelart-export`** — the headless export pipeline (PNG / GIF / sprite sheet / atlas,
  metadata and engine presets, batch export).
- **`pixelart-run`** — the headless automation runner (macros and DSL scripts), producing
  results identical to running the same automation in the GUI.
- **`pixelart-assistant`** — the headless AI assistant: runs the same model-agnostic
  assistant as the in-app dock over a project non-interactively, e.g.
  `pixelart-assistant --input in.pixproj --output out.pixproj --prompt "..."`
  (`--provider` / `--base-url` / `--model` select the provider; the API key is read from
  the **OS keyring**, never passed on the command line). It uses the same tiered safety —
  reversible edits apply automatically, while **destructive actions are declined unless you
  opt in with `--approve-destructive` (alias `--yes`)**.

Run any with `--help` to see its options:

```sh
pixelart-export --help
pixelart-run --help
pixelart-assistant --help
```

### Launching the desktop app

Launch the desktop editor with either canonical command:

```sh
# From a source checkout or any environment with the package installed
python -m pixelart_creator

# After `pip install .` — the installed GUI launch command
pixelart-creator
```

Both start the same application: the `Main_Window` Qt window
(`pixelart_creator.ui.main_window`), brought up by the launcher in
`pixelart_creator.ui.app` (which get-or-creates the `QApplication`, applies the theme
and font fallbacks, then runs the Qt event loop). `python -m pixelart_creator` is the
module entry point; `pixelart-creator` is the installed GUI console command (declared in
`pyproject.toml` under `[project.gui-scripts]`), available after `pip install .`.

The application runs on Windows, Linux and macOS wherever PySide6 (Qt 6) and Python 3.14+
are available.

### Troubleshooting: blank window

The canvas renders with a plain **raster** viewport by default. On a small number of
Windows GPU/driver combinations, a `QOpenGLWidget`-composited top-level window fails to
present — the widgets still paint underneath, but nothing reaches the screen but a blank
title bar. Raster avoids that failure and is the shipped default; GPU rendering remains
available as an **opt-in**, by setting the environment variable `PIXELART_OPENGL_VIEWPORT`
to `1` before launching:

```sh
# Windows (PowerShell)
$env:PIXELART_OPENGL_VIEWPORT = "1"; python -m pixelart_creator

# Windows (cmd.exe)
set PIXELART_OPENGL_VIEWPORT=1 && python -m pixelart_creator

# macOS / Linux
PIXELART_OPENGL_VIEWPORT=1 python -m pixelart_creator
```

### Native installers

For users without a Python environment, PixelArt Creator is also distributed as **native
installers** built by the CI build matrix (triggered on a build/tag run) and downloadable
from the build artifacts:

- **Windows** — an `.exe` installer with the required Qt plugins bundled; install and
  launch it like any desktop application.
- **Linux** — a self-contained, distro-agnostic **AppImage**; make it executable
  (`chmod +x`) and run it directly, with no system Python or distro package required.
- **macOS** — a `.app` wrapped in a `.dmg`. The current build is **unsigned**, so on first
  launch macOS Gatekeeper blocks it: **right-click the app ▸ Open** and confirm, or clear
  the quarantine flag with
  `xattr -dr com.apple.quarantine "/path/to/PixelArt Creator.app"`. Developer-ID signing
  and notarization are a planned, credential-gated step and are not required to run the app.

### Hosting the real-time sync backend

The desktop app has no real-time connection configured in this release (**Cloud ▸ Start
Real-time…** reports "no real-time transport configured"), so none of the options below can be
joined from the app yet; they describe where the relay itself can run. The relay needs no
hosting setup to run locally: the relay's own default bind is the loopback interface
(`127.0.0.1`), which is what the automated tests use, whereas the VPS launcher
`deploy/run_sync_backend.py` binds `0.0.0.0` unless `PIXELART_SYNC_HOST` says otherwise.
Hosting it elsewhere is **optional**, and no one option is required or recommended over the
others: the relay can run **locally/loopback**, behind the **cloud provider-adapter** path, or
be **self-hosted on a VPS**. Adopting any option requires **no change** to the app or the
backend code.

For VPS self-hosting, the committed `deploy/` directory carries the artifacts to run the
(unchanged) `sync_backend/` relay on your own server, each with inline setup instructions:

- **`deploy/Dockerfile`** — a slim, Qt-free container image
  (`docker build -f deploy/Dockerfile`; run with `--ulimit nofile=65535:65535 -p 8765:8765`).
- **`deploy/pixelart-sync.service`** — a systemd unit (`LimitNOFILE=65535`).
- **`deploy/nginx-sync.conf`** — an Nginx reverse proxy that terminates TLS and proxies
  WSS → WS (with WebSocket-friendly timeouts).

The launcher `deploy/run_sync_backend.py` binds via `PIXELART_SYNC_HOST` (default `0.0.0.0`)
and `PIXELART_SYNC_PORT` (default `8765`). The three hosting options are described on the
[hosting page](docs/site/pages/en/usage/hosting.md); the connection-ceiling notes (the
file-descriptor limit) are in the comments of `deploy/Dockerfile` and
`deploy/pixelart-sync.service`, and `deploy/nginx-sync.conf` explains the localhost
acceptance run (a self-signed loopback certificate is enough).

### Web companion viewer

A shared project can also be opened in a **browser** — on a phone or a desktop — through a
short-lived, **signed share link**. The viewer is **view + light interaction only** (layer
toggle, frame navigation, pan/zoom); it never edits the project. It is a vanilla
HTML/CSS/JS client (no build step, no new dependency) served by the same sync backend + Nginx
stack: the client loads from an Nginx `/viewer/` static location and connects back over the
existing WSS relay, presenting the signed token. The token is short-lived, view-scoped, and
verified-never-stored, so a link only ever grants a read-only window onto one project.

The desktop app has no command that creates a share link in this release; link generation is
implemented in `web_viewer/dev_server.py`, and the viewer connects to a relay you run yourself.

The client lives in `web_viewer/` and the production serving block in
`deploy/nginx-sync.conf`. The wire format and the signed-token contract are specified in
[ADR-0036](docs/adr/0036-web-viewer-wire-and-signed-token-contract.md); share-link
generation and the token/security posture are implemented in `web_viewer/dev_server.py`
(see the inline docstrings and `web_viewer/tests/test_share_token.py`), and the
cross-browser pixel-fidelity check lives in `web_viewer/tests/test_render_fidelity.py`.
A single consolidated operator walkthrough tying these together does not currently
exist as one document.

## Documentation

- **In-app User Guide** — the primary user documentation, available offline from
  **Help ▸ User Guide** (or **F1**). It covers every functionality area with step-by-step
  workflows and is searchable from within the app.
- The same User Guide is also published online, in English and Spanish, at
  **https://juangsanchez.github.io/PixelArt-Creator/**.
- Project documentation (changelog, usage pages and design records) is maintained alongside
  the source and kept current as features ship.

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup
and workflow, [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for community standards, and
[SECURITY.md](SECURITY.md) to report a vulnerability privately.

## License

PixelArt Creator is released under the **Apache License 2.0**. See the [LICENSE](LICENSE)
and [NOTICE](NOTICE) files for the full terms.
