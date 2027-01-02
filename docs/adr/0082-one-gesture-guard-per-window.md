# ADR-0082 — Each window has one gesture guard, and every command asks it

| Field | Value |
| --- | --- |
| Status | **Accepted** — by the project owner on 2026-12-31: "I accept as written" |
| Date | 2026-12-30 |
| Author | Architecture |
| Feature | No command runs while a gesture is held (`REQ-P1-UI-027`) |
| Grounded by | The project owner's rulings of 2026-12-30, quoted in the Context; `REQ-P1-UI-027` (the rule), `REQ-P1-UI-010` (undo), `REQ-P2-UI-033` (when lifted pixels are put down), `REQ-P6-UI-005` to `REQ-P6-UI-007` (the tilemap tools), `REQ-P10-LOGIC-006` (shared drawings stay equal); Article I (layering) |
| Supersedes | — |
| Superseded by | — |
| Relates to | ADR-0081 (its known limit 1 is what this record repairs), ADR-0067 (the headless macOS CI has no native menu bar) |

## Context

A **gesture is held** from the moment the user presses the mouse button with a tool that works by dragging until he releases it. The two painting surfaces are the main canvas and the tilemap canvas.

Today nothing stops a command in that time. ADR-0081, limit 1, lists what was measured: Ctrl+Z or Delete during an eraser stroke can leave pixels whose number has no palette entry. The fault is older than the eraser's rule, and a pencil stroke has it too.

**What the project owner ruled** on 2026-12-30. Where he chose an option, the option is described beside his answer.

| Question | What he chose | His words |
| --- | --- | --- |
| A key pressed while a gesture is held | Ctrl+Z or Delete does nothing until the button is released | "2, A." |
| macOS | The same rule | "1, A, the following CI run will prove it in GitHub Actions' Mac machine." |
| The keyboard is in another place, such as a search field | The rule for keys holds only when the canvas has the keyboard | "2, B, this shouldn't block writing in a Search bar, for example." |
| A command that starts without a key | It does nothing, like a key | "3, B." |
| The tilemap canvas | The same rule | "4, A." |
| An automation or assistant job that writes into the drawing while he draws | The job waits until no gesture is held. While a job writes, a press on the canvas starts no gesture, and the status bar says so | "I choose option (A)" |
| Five readings of the rule, listed under D5 | Accepted | "I accept the readings" |
| Proof for the Mac's own menu bar | Wanted | "yes, the proof matters" |

**What was measured** on 2026-12-30, on Windows with Qt 6.11.1, in an offscreen window, in a prototype and in the present code:

- Undo chosen from the menu runs inside Qt and never reaches a Python override of the undo stack.
- An Undo action that was disabled is enabled again by the next step that is added.
- A dialog or a popup that opens while the button is held swallows the release. Afterwards Qt still reports the true state of the mouse button.
- An automation job writes into the live drawing on another thread and takes its changes back before it returns. With a job of 64 operations, 12 of 12 strokes lost pixels, with the guard of D1 to D4 in place. The guard alone does not repair this.

**What makes this an architectural decision.** Commands reach the drawing by many ways: 43 lines in 18 files add an undo step, and others add none. The rule must also hold for commands and tools that are not written yet.

## Decision

**Each window has one gesture guard. While a gesture is held on a painting surface, a command does not run and is not kept. The canvas that has the keyboard drops the key; each document's undo stack refuses a step that is not the gesture's own; and a command that adds no step, or changes the drawing before adding it, asks the guard first. The guard checks the real state of the mouse button, so a lost release ends the gesture instead of blocking the window. A new tool that works by dragging, and a new command, follow this without being named.**

**A job that writes into the drawing and a gesture never overlap: the job waits for the gesture's end, and a press while a job writes starts no gesture.**

### D1 — One object, three doors

The guard is a new module in `ui/`, `gesture_guard.py`. Both canvases tell it when a gesture begins and ends. No single place sees every command, so the guard stands at three:

| Door | Where | What it stops |
| --- | --- | --- |
| Keys | A filter on the events of each canvas widget | Every key press that reaches the canvas, except those in D2 |
| Steps | The undo stack of each open drawing | Any step that is not the gesture's own, and undo or redo called from the program |
| Entries | A check at the start of the command | Commands that add no step, or act before they add it: Undo and Redo from the menu, changes of frame or tool, Clear Selection, Canvas Size, conversions, Checkpoints, a branch switch or merge, and the result of a job |

### D2 — Keys

- While a gesture is held, every key is dropped except **Enter, Esc and Space**, which belong to the canvas.
- Ctrl, Shift and Alt keep their meaning in the tools, which read them from the mouse event.
- If a text field has the keyboard, the canvas never sees the key, so typing is not blocked.

### D3 — Begin and end

- A tool is taken to work by dragging unless it says otherwise. The flood fill, the colour picker and the Magic wand say otherwise.
- The gesture ends when its release has been handled and its own step is in. If the release opens a question, commands are still refused while the question is open.
- On the tilemap canvas only the release of the **left** button ends the gesture. Today any button does.
- If the guard is asked and the left button is up, the release was lost. The gesture then ends at its last point, as one normal release, and the key or command goes through.

### D4 — What is not stopped

- An edit received from another person on a shared drawing is applied at once. Dropping it would leave the two copies different.
- Playback goes on, but the frame under the stroke stays on screen until the release.
- Commands that change neither the drawing, its palette nor the frame shown still run when they are started without a key: selection commands, the plain wheel, the middle click, saving, and opening another drawing.

### D5 — The five readings the project owner accepted

1. Tab and Shift+Tab do nothing during a gesture on the canvas.
2. H, V and R do nothing during a gesture on the tilemap canvas.
3. Edits received from another person are not dropped.
4. A command such as Ctrl+Z is refused during a gesture also when a panel has the keyboard.
5. A change of tab is not refused. It ends the gesture first, as one step.

### D6 — Jobs that write

- An automation or assistant job writes, and takes back what it wrote, only while no gesture is held.
- While it writes, a press on the canvas starts no gesture, changes nothing, and shows a line in the status bar.
- The window never waits for a job. A waiting job can be cancelled, and it does not hold up closing the program.
- A job whose **result** arrives during a gesture is a command that starts without a key: the result is dropped.

## Alternatives Considered

| Alternative | Why it was not chosen |
| --- | --- |
| A check in the main canvas alone | It covers neither the tilemap canvas nor a command that starts without a key |
| Disable the actions while a gesture is held | The next step added enables Undo again, and the tilemap adds one for each cell. Job results and the wheel pass through no action |
| The undo stack alone | Undo from the menu never reaches it, and some commands change the drawing before they add a step |
| Override the canvases' own `event()` | Qt calls it before the canvas is fully built, and the window then fails to open |
| Use the existing filter on the whole application (`ui/shortcut_focus_guard.py`) | It sees every event of every widget, and would have to find out again who has the keyboard |
| Trust the guard's own flag, without asking for the real button | One lost release would block every command in the window |
| For jobs: the press waits for the job | Offered to the project owner. The window freezes while the job writes, and no limit is known for a large drawing |
| For jobs: leave it as it is | Offered to the project owner. Strokes go on losing pixels |

## Consequences

**Accepted costs.**

- A key or a command used during a gesture is lost, without a message. The user repeats it after the release.
- The result of a job that arrives during a gesture is lost too, without a message.
- A press on the canvas can do nothing for as long as a job writes.
- Nine shipped tests (17 cases) run a conversion or Checkpoints with the button held. They contradict the rule and change.
- An edit received from another person on the path of a stroke is taken away by Undo of that stroke. This was measured, and this record does not repair it.

**What this enables.**

- Tools and commands to come are covered by default, by the undo stack and by the tool's default in D3.
- A third painting surface needs three things: a way to end its gesture, the two calls that begin and end it, and the window's guard.

**What it constrains.**

- A new command that adds no step, or changes the drawing before it adds one, must ask the guard at its first statement. Nothing covers it otherwise.
- Only one gesture exists at a time in a window. Two at once, as with several fingers, would need a new decision.
- `logic/` and `data/` do not know the guard. It is a rule of the window.

## The Mac: what will be proved, and what stays unproven

**Part 1 — the normal tests on the Mac machine.** The tests of this rule run there in a pull request, because a push to the main line uses no Mac. They run without a screen and without a menu bar. They will show that on the Mac build:

- a Cmd+Z that **reaches the canvas** does nothing during a gesture;
- Undo started **as a menu item starts it**, by running its action, is refused during a gesture.

They will **not** show what the Mac's own menu bar does. Keys sent by Qt's test tools stay inside Qt and never reach that menu bar. A green result says nothing about it, even with a real Mac window.

**What the source code says about the menu bar.** This was read in the source of Qt 6.11.1. It was not run, and Qt does not document it. A real Cmd+Z goes to the menu bar first. Before the menu item runs, Qt asks the widget that has the keyboard whether it wants the key. The guard's filter answers yes for the canvas, so the menu item should not run. If it runs all the same, it should start the same action, which door 3 refuses. In that case only a command stopped at the key alone, such as Select All, would run. It changes the selection and not the drawing.

**Part 2 — a proof through the real menu bar.** It needs a key event made by the system and not by Qt, sent to a visible window on a Mac. It also needs a control: the same key, sent the same way with no gesture held, must run Undo. Without the control, "nothing happened" proves nothing.

Whether GitHub's Mac machine allows this is not known. The machine is set up for sending such keys, but nobody has shown that a test program there becomes the active program with its menu bar in place. So a **probe job in CI comes first**. It is a consequence of this record and belongs to the owner of the CI workflows. It is not designed here.

| Outcome of the probe | What can then be said |
| --- | --- |
| The control runs Undo, and the key during a gesture does nothing | The menu-bar path is proved on that machine, for that macOS and Qt version and for the keys tried |
| The control runs Undo, and the key during a gesture runs it too | The design is wrong for the Mac at door 1 and at door 3, and this record is opened again |
| The control does not run Undo | Nothing is proved. The path rests on the reading above until someone tries it by hand on a real Mac |

**Unproven until then:** everything about the Mac's own menu bar. A physical keyboard, other keyboard layouts and other macOS versions stay unproven in every case.

## Not established

- No measurement was made on a visible window, on Linux or on a Mac.
- D6 was not in the prototype, nor were the checks on the palette swap, the tileset, Tiled and tilemap-tool commands and on the branch panel. They are designed and not tried.
- The assistant's own worker was not run. Only the automation worker was.
- Between the end of a job's writing and the arrival of its result there is a short moment in which a press can start a gesture. The result is then dropped, by D6. How often this happens was not measured.
- Keys that the operating system handles itself, such as those that close the program, were not tried during a gesture.

## Compliance

Nothing of this record is built, and the tests below do not exist yet. They are written before the code, and those for a case the present code gets wrong must fail on it first.

- Window tests on the main canvas, on the tilemap canvas and with a job that writes during a gesture, in both themes. They use real mouse events: when a test calls the mouse handlers directly, Qt reports no button down and the guard ends the gesture.
- A test that lists every place that builds an already applied command outside `ui/commands.py`, so that a new one is noticed.
- `scripts/check_layering.py` and `scripts/check_cycles.py`: the guard stays in `ui/` and closes no import cycle.
- **No detector:** nothing finds a new command that adds no step and forgets to ask the guard. That is left to review.

## Amendment — 2026-12-31

**Accepted** by the project owner on 2026-12-31: "I accept the three point of the ADR-0082 amendment you show me."

The decision and D1 to D6 stay as they are. Three points are made exact.

1. **D1, the door for keys, has a second place.** The guard also stands at every command of the window that has a shortcut. It stops the command when its key is pressed while a panel has the keyboard, as reading 4 of D5 asks. Select All and Save are stopped there too. Started without a key, they still run, as D4 says. Where the menu bar is the Mac's own, the guard also answers for the window when a panel has the keyboard.
2. **D4, "the middle click",** means the middle click without Ctrl. Ctrl and the middle click change the frame shown, so they do nothing during a gesture.
3. **The Mac, Select All.** The rule holds for Select All too when the Mac's menu bar takes its key. If the menu item ran all the same, that would be a fault and not an accepted case. The probe job tries Select All as well as Undo.

## Second amendment - 2026-12-31

**Accepted** by the project owner on 2026-12-31: "4, accept whole."

The decision and D1 to D6 stay as they are. Three points are made exact.

1. **The Mac, when the path counts as proved.** The first row of the table of outcomes asks for one thing more: the same key, sent the same way after the release, runs its command again. If the control works and that later key arrives but does not run its command, the rule is broken and this record is opened again.
2. **The Mac, damage without a recorded key.** If the control works and the drawing or the selection is changed by something other than the stroke while the button is held, the rule is broken, also when the key was not recorded as arriving. The report then says that the way the key took is not known.
3. **The door for keys, a text field.** "A panel" in the first amendment does not mean a text field, not even one that stands inside a panel. A key pressed in a text field does what it does today. A command that would change the drawing, its palette or the frame shown is still refused.
