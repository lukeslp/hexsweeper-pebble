# Hexsweeper for Pebble

Version **0.8.0** offers **Classic, Infinite, and 3D** in one app on every
current Pebble: Time 2, Round 2, Time and Time Steel, Time Round, Pebble 2 and
Pebble 2 Duo. Version 0.8.0 is staged and awaiting approval. The published
0.7.1 release is on the Rebble store as
[Minesweeper Hex](https://apps.repebble.com/94e4d9abfb8e44488f419862)
with a [publication receipt](store/0.7.1/publication.json). Historical emulator
evidence remains under `release/<version>/`; PBWs and source ZIPs are generated
locally rather than tracked.

This native, offline watchapp targets all six current platforms listed below.
It uses no phone JavaScript, network, account, microphone, or health
permissions.

## Modes

| Mode | Board and objective |
| --- | --- |
| Classic | 37 cells, six mines. Reveal all 31 safe cells to win. |
| Infinite | Explore a deterministic field and increase the safe-cell count. No final board or win screen. |
| 3D | 42 cells, seven mines. Reveal all 35 safe cells to win. |

Each mode keeps its own board. Every launch opens the mode picker with the last
mode highlighted, and selecting a mode resumes its saved board. Choose Game
modes from the pause menu to switch, or Save and exit from the picker to return
to the watch.

All modes protect the first dig and its neighbors and support chording. With Dig
active, select an open clue: matching neighboring flags open the other neighbors.
Incorrect flags can lose the game. Flags have an amber fill and black pennant.

Classic uses Up/Down to move focus, Select to dig or chord, and hold Select to flag.
Touch aims without digging. Infinite adds drag panning, Up for six-direction
button exploration, and Down to switch Dig/Flag. Back opens the pause menu.

Infinite retains up to 64 explored 8-by-8 chunks. Discovered cells are never
recycled. At the history limit, a message explains that new areas cannot be
saved; existing areas remain playable. Removing the last flag from an otherwise
untouched chunk frees its slot. Two checksummed snapshots retain position, flags,
revealed cells and pending flood expansion across interrupted saves.

## Playing 3D

3D is a small sphere of 42 cells, with seven hidden mines. Drag it to turn it in
your hand, or travel around it using the watch buttons.

The 30 hexagons and 12 pentagons form one connected sphere. Numbers count mines
in adjacent cells; pentagons have five neighbors, hexagons six. The first dig
and its neighbors are safe. Clear all 35 safe cells to win. Flags are optional
and protect a cell from digging and flood opening.

With Dig selected, activate an open clue to chord: if its neighboring flag count
matches the clue, its unflagged neighbors open. Incorrect flags can detonate a
mine. This works on both pentagons and hexagons.

| Control | During play |
| --- | --- |
| Drag | Rotate the sphere; never dig |
| Tap | Center a cell; Select then applies the current tool |
| Select | Dig, or flag when the Flag tool is selected |
| Hold Select | Toggle a flag without digging |
| Down | Switch between Dig and Flag |
| Up | Enter Explore |
| Back | Open the pause menu |

Explore supports a complete game with buttons alone. Up and Down cycle through
the centered cell's neighbors in clockwise order. Select moves to the highlighted
neighbor and centers it. Back returns to play, where Select applies the tool.
The cyan and white outline marks the target; numbers and flag symbols convey cell
state without relying on color.

Choose **Touch: direct** in the pause menu to make taps apply the current tool.
Rim taps still only center a cell so a narrow edge cannot accidentally reveal it.
A tap lasts at most 350 ms. Movement beyond eight pixels becomes a drag, even
when the finger returns to its starting point. There is no inertia or pinch zoom.
Touch requires firmware **4.33.2 or later**; on older firmware the app uses
button controls and explains the touch requirement in Controls.

The watch saves the board, orientation, selected cell, tool, and touch preference.
New Game asks whether to replace the current board and defaults to keeping it.
Save & Exit returns to the watch. A failed write leaves the app open with a
message; an invalid or incompatible save starts a fresh board and shows controls.

## Watches and screens

Each watch has a layout drawn for its screen rather than a scaled copy. All
screen geometry comes from one table, `src/c/layout.c`, which `test/layout.c`
checks on the host.

| Watch | Platform | Screen | Layout |
| --- | --- | --- | --- |
| Time 2 | `emery` | 200 × 228, color, touch | Unchanged from 0.7. |
| Round 2 | `gabbro` | 260 × 260 round, color, touch | Unchanged from 0.7. |
| Time, Time Steel | `basalt` | 144 × 168, color | Small rectangle. |
| Pebble 2 | `diorite` | 144 × 168, black and white | Small rectangle, black-and-white tiles. |
| Pebble 2 Duo | `flint` | 144 × 168, black and white | Small rectangle, black-and-white tiles. |
| Time Round | `chalk` | 180 × 180 round, color | Small round. |

On 144 × 168 screens, Classic keeps all 37 cells with 20-pixel spacing between a
Gothic 18 readout at each edge. Infinite shows seven rows, with the position
beside the Dig or Flag tool at the bottom. The sphere has a 66-pixel radius
between opaque readouts. Menus show four 32-pixel rows of Gothic 24 under a
Gothic 24 title and follow the selected row. Help uses Gothic 18 so each page
fits without truncation.

On the 180 × 180 Time Round, the hexagonal Classic board and the sphere both sit
centered in the circle, uniformly scaled, with all 37 cells inside the bezel.
Readouts use short forms that fit the display's chord at their height: the
sphere shows `12/35 · 2 flags` above and the tool below, Classic shows safe
cells above and flags below, and Infinite shows safe cells and position above.
Menus show three 34-pixel rows and follow the selected row.

The Pebble 2 and Pebble 2 Duo draw every tile state with its own shape, never
color alone: covered cells are black with a white edge and dots, open cells are
white with black clues, flags are a white pennant on black, mines after a loss
are a spiked glyph on white, and the mine that was hit is inverted. Focus is a
double outline. The About portrait on these watches is a line-art copy of the
same portrait; the 144 and 180 pixel screens use a 72-pixel portrait.

Only the Time 2 and Round 2 have touchscreens. On the other four watches the
3D pause menu omits the touch row, help pages and About use button-only wording,
and the touch handler is not compiled. The firmware check still precedes every
touch call on Time 2 and Round 2.

## Saves and earlier apps

The combined app keeps the existing 3D UUID and save format. The old standalone
Classic app has separate storage that this app cannot import. The separate old
Classic listing was not recreated; Classic remains available inside the combined
app. Older entries under Version history and Validation describe the earlier
standalone 3D app.

## Build and verify

Validated toolchain: Pebble SDK **4.33.1**, pebble-tool **5.0.39**. Install the SDK
through the rePebble tools, select that SDK, and run from this directory:

```sh
export HEXSWEEPER_GEOMETRY=/path/to/hexsweeper/sphere/hexasphere.js
sh test/core.sh
pebble build
# Use the Python interpreter belonging to the installed pebble-tool environment:
for p in basalt chalk diorite emery flint gabbro; do
  python test/emulator.py $p
  python test/combined.py $p
done
python3 tools/package.py
python3 tools/store_media.py
```

The generated `src/c/geometry.h` is checked in, so `pebble build` has no Node or
Python art dependency beyond the SDK itself. Geometry verification needs Node;
`tools/geometry.cjs` exports the same 42-cell topology as the web game's
`sphere/hexasphere.js`. Regenerate it with `node tools/geometry.cjs` if that
canonical topology changes. Set `HEXSWEEPER_GEOMETRY` to that file in an existing
web-game checkout. Tests and packaging use the same setting; there is no required
parent directory layout. In a generated source ZIP, the included
`sphere/hexasphere.js` is the default, so the setting can be left unset.
The optional launcher-mark generator uses Pillow.

`test/core.sh` runs the production rules, projection and controller with address
and undefined-behavior sanitizers. It checks 42,000 seeded boards, first-dig
safety, flood fill, flags, wins/losses, every cell's button reachability, gesture
arbitration, horizon clipping and damaged saves. Its layout check confirms, for
every display, that Time 2 and Round 2 keep their 0.7 geometry, that all 37
Classic cells and every drawn Infinite cell sit on the display and clear of the
readouts, that the sphere stays a centered circle, and that menu rows, help and
About fit; on the Time Round it also checks the widest measured readouts against
the display's chord.

`test/emulator.py` installs the actual PBW into a fresh isolated emulator profile,
injects physical-button events and, on Time 2 and Round 2, QMP absolute-pointer
touch events, plays a button-only win, checks a loss, verifies persistence and
both touch styles, and captures native screenshots and logs. It only stops the
processes it owns. It uses SDK emulator internals and is pinned to the toolchain
above.

`tools/package.py` requires passing reports for all six targets that match the
exact PBW hash. It stages the PBW, portable source ZIP, screenshots, reports and
checksums under `release/<version>/`. The ZIP retains the repository-relative
geometry input and this repository's MIT license; unzip it and enter
`hexsweeper-source/hexsweeper`
to build. `tools/store_media.py` then copies five unmodified captures per watch
from that release's evidence into `store/<version>/` as `<platform>_<shot>.png`,
with checksums and an unpublished listing record. Nothing is uploaded.

## Implementation

- `game.c`: bounded rules over the generated adjacency graph.
- `sphere.c`: normalized quaternion rotation, orthographic projection, front
  hemisphere clipping and polygon hit testing.
- `controller.c`: shared button/touch state machine and versioned checksummed save.
- `main.c`: native GPath rendering, fonts, touch subscription, physical clicks,
  focus cancellation and local persistence.

Rendering is event driven with drag redraw requests capped at 20 Hz. There is
no idle animation. Cell labels remain upright and disappear on the narrow rim.
The frontmost cell becomes the selection after a drag. The app retains the
firmware's default opt-out from system touch navigation, so the firmware does
not also turn a drag into a button action. It does not call the new bridge API
to retain that default.

## Validation

Version 0.8.0 passes the sanitizer suite, the layout check, and both native
suites on all six emulators against the exact staged PBW (firmware 4.3.0 on
`basalt`, `chalk` and `diorite`; 4.33.2 on `emery`, `flint` and `gabbro`). On
the four watches without a touchscreen the suites play a complete button-only
win, a loss, relaunch persistence, mode switching, About in every mode and
focus on all 37 Classic cells, using buttons alone. On Time 2 and Round 2, an
in-place upgrade from the published 0.7.1 keeps every saved board, and the
help pages, boards after digs, flags and a loss, pause menus, confirmations
and picker are pixel-identical before and after; About differs only in its
version number. RAM footprint is 34,027 bytes on Time, 34,091 on Time Round,
34,335 on Pebble 2 and Pebble 2 Duo, 37,609 on Time 2 and 37,665 on Round 2;
the 64 KB watches keep at least 31,201 bytes of heap free. Physical-watch
validation has not been performed on any of the six watches.

Under heavy host load the emulators can drop an injected button press. The
suites now wait up to 10 seconds for each response, capture the screen if none
arrives, resend that press once and record it as `inputRetries`; a silent app
still fails. Only the Time Round combined run needed resends (four, each
answered at once). The suites also wait for an Infinite flood fill to finish
before comparing totals.

The native emulator proves software behavior and screenshots at both display
sizes. It does **not** prove physical touch accuracy, finger occlusion, outdoor
readability, tactile controls, battery life or the target of 15 fps while dragging.
Those checks remain open on a physical Time 2 and a physical Round 2.

Version 0.7.1 is public, and its Store download matches the frozen PBW. Both
target media panels contain updated native captures. See the
[publication receipt](store/0.7.1/publication.json).

Version 0.6.0 opens the mode picker on every launch, highlights the last mode,
and resumes that mode only after selection. Combined-mode and full 3D native
suites pass on both targets against the new PBW, including saved-board
preservation through the launch picker.

Version 0.5.0 passes both the full 3D gameplay suite and combined-mode suite on
both targets, with reports matching the exact PBW. Checks cover mode switching,
independent flags/boards, distant Infinite exploration and exact last-mode
resume. Core tests cover chording in every mode, signed coordinate seams, history
exhaustion and interrupted snapshot recovery.

Supplemental 0.5.0 native checks pass on both targets: underflag no-op, correct
and incorrect chording in all three modes, rotated 3D navigation, Infinite
panning in all directions, 64-chunk capacity refusal, exact full-history resume,
retained old flags and reclamation of empty flag-only chunks. Reports and
captures are in `store/0.5.0/validation/`; these checks install the immutable
release PBW using `test/native_chords.py`.

To rerun these historical checks, supply the archived `hexsweeper-0.5.0.pbw`
with `--pbw`; a current build does not reproduce this version's behavior.
The PBW is no longer tracked at HEAD. If the local Git history includes it,
recover it from a revision that still contains
`hexsweeper/release/0.5.0/hexsweeper-0.5.0.pbw`. From this app directory:

```sh
git show a9db6ba:hexsweeper/release/0.5.0/hexsweeper-0.5.0.pbw > /tmp/hexsweeper-0.5.0.pbw
shasum -a 256 /tmp/hexsweeper-0.5.0.pbw
# Use pebble-tool's Python and set HEXSWEEPER_GEOMETRY as described above:
python test/native_chords.py emery --pbw /tmp/hexsweeper-0.5.0.pbw
python test/native_chords.py gabbro --pbw /tmp/hexsweeper-0.5.0.pbw
```

Before running, confirm the SHA-256 is
`947fd9fffd916b63a11352e950c3f628e6868a3e07a15223d6be8376792e2178`,
as recorded in `release/0.5.0/manifest.json`. Without that artifact, these
historical emulator checks cannot run.

Version 0.4.0 retains the 0.2 rules and saved-board format. Its graphics changes
are checked with the same native interaction suite and captures on both display
shapes. Physical discrimination of tile states remains a watch test.

Version 0.2.0 passed the sanitizer suite and all 16 native interaction checks on
both targets using firmware 4.33.2. These checks install and launch the exact
packaged PBW in isolated emulators; they do not establish why installation
failed through the physical phone/watch.

Version 0.1.1 passed the sanitizer suite, firmware-boundary checks and all 16
native interaction checks on both SDK 4.33.1 emulators (firmware 4.33.2) on
September 9, 2026. RAM footprint is 19,516 bytes on Time 2 and 19,520 on Round 2.
The older-firmware guard is unit tested; launch on an older physical firmware
has not been verified. The older SDK emulator probes did not finish booting,
so they provide no app compatibility evidence.

Version 0.1.0 passed the sanitizer suite and all 16 native interaction checks on
both emulators on September 9, 2026. The final RAM footprint is 19,048 bytes on
Time 2 and 19,052 bytes on Round 2, leaving more than 112 KB free on each target.
The SDK linker emits its RWX load-segment warning; application C compilation
has no warnings. Exact PBW hashes and native captures accompany the staged bundle.

## Version history

**0.8.0** adds four watches: Time and Time Steel, Time Round, Pebble 2 and
Pebble 2 Duo, each with a layout drawn for its screen. Time 2 and Round 2 keep
their 0.7 layout pixel for pixel. Rendering now keeps large frames off the
shared drawing path. In the 0.7 code a Classic or Infinite dig rendered beneath
the sphere's 400-byte frame and stopped responding on the smaller watches; the
sphere, menu and picker now draw in their own frames, and text buffers are
static. Rules, save formats and the UUID are unchanged.

**0.7.1** adds About to each mode’s pause menu, with the author’s portrait and
the app version. Tap, Select or Back returns to the same menu selection without
changing the board. The portrait is loaded only while About is open.

**0.7.0** enlarges the boards and text. Classic keeps all 37 cells on screen
with 26-pixel spacing on Time 2 and 32-pixel spacing on Round 2. Classic and
Infinite clues use Gothic 24 Bold. The sphere is larger, with opaque readouts
that keep text clear of moving cells. Menus use 38-pixel rows and Gothic 24 Bold;
short readouts never use a font smaller than Gothic 18 Bold. The longer menus
follow the selected row, and swipes move through their choices without activating
them. Open cells are white with black clues, covered cells have gray fill and
dots, and flags retain their amber fill and black pennant. The boards, controls,
UUID and saved progress keep their existing meanings. Tap timing now uses a
350-millisecond timer in every mode, so phone clock corrections cannot discard
an otherwise valid tap.

**0.6.1** keeps Infinite-mode save recovery off the small watch stack. The
previous save frame used 1,632 bytes before calling persistence; it now uses
56 bytes. Sphere-render sorting arrays also use fixed scratch storage. Native
builds reject application frames larger than 512 bytes. The world format, UUID
and game rules are unchanged. Physical-watch validation remains separate from
emulator and compiler checks.

**0.6.0** opens the mode picker on every launch.

**0.5.0** combines Classic, Infinite and 3D in one app with independent saves.

**0.4.0** gives flagged cells a solid amber fill and a larger black flag. The
fill stays visible as a cell rotates toward the rim. A cyan outline over a white
border marks focus independently of flags. Saved boards and game rules are
unchanged.

**0.3.0** adds inset outlines and sparse dots to covered front-facing cells, with
flat white open cells and black numbers. Fills no longer change with depth, so
rotation does not change their state cue. Flags and the selected-cell outline
remain distinct.

Testing build **0.2.0** advances the watch-visible major/minor version and
removes general-purpose math-library calls from projection and rendering. The
UUID and saved-board format stay unchanged. The reported phone installation
failure remains unverified on hardware.

**0.1.1** checks the firmware before subscribing to touch and removes the
unconditional touch-bridge call from startup. On older firmware the app uses
button controls and explains the touch requirement in Controls. The UUID and
save format are unchanged from 0.1.0. This addresses a launch compatibility
risk; the reported physical Time 2 crash has not yet been reproduced or
confirmed fixed on that watch.

## License

MIT; see [LICENSE](../LICENSE). Source packages retain the external geometry
input's upstream notice identifying its Rind hexasphere lineage.
