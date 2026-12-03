# Build

How to build, run and check the game, and the offline tools. Controls and checks apply to the current build; what the [Design](DESIGN.md) specifies and is not built yet (the island, the four questions, the notebook, the people of the evening, the lens, the finale) is not listed here.

## Requirements

1. Visual Studio 2026 with the workload **Desktop development with C++**, toolset v145.
2. **Windows SDK 10.0.26100.0** (the project pins this version; install it rather than retargeting).
3. For the GPU debug layer of the Debug build: Windows **Settings > System > Optional features > Graphics Tools**. Without it the game still runs and the log says the debug layer is not available.
4. Python 3 with NumPy, Pillow and Matplotlib (`python -m pip install numpy pillow matplotlib`) for the map tool, which writes the town of the game. `data/town.dlt` is built, not kept in git: run `python tools/dlmap.py build` once after a clone (about 2 minutes); `tools\check.ps1` builds it again whenever the map changed. `tests\run_tests.ps1 -Changed` and `tools\check.ps1 -Quick` ask it which tests a change can reach; without it every test runs.

## Build and run

1. Once after a clone: `python tools/dlmap.py build` (the town of the game, `data/town.dlt`; without it the game says so and stops).
2. Open `DualLayer.slnx` (or `DualLayer.vcxproj`), choose `Debug | x64`, press **F5**. The debugger's working directory is the project folder, so `shaders/` and `config/` are found.
3. `build\x64\<Config>\DualLayer.exe` also runs from Explorer: a post-build step copies `shaders\` and `config\` next to it.
4. The logic tests alone: `.\tests\run_tests.ps1` in a Developer PowerShell for VS; one test: `-Only town`; only what the uncommitted changes can reach: `-Changed`. The longest is `route` (several minutes: two floods of the town for each step, one per body). None needs a window or a GPU. On any system with g++ or clang++, `python tools/run_tests.py` builds and runs all of them side by side (`--list`, `-j 4`, `--strict`, `--export` to write `data/town.dlt` first; one test: `python tools/run_tests.py town`). `town`, `route`, `things`, `map`, `firstminute` and `lighting` read `data/town.dlt`; if it is missing, `python tools/dlmap.py build` writes it.

## Keys

| Key | Action |
|---|---|
| Click / Esc | capture the mouse / give it back; a second Esc quits |
| W A S D | walk relative to the camera (flying: move) |
| Shift | sprint in the town; flying (F or N): four times faster |
| Mouse, arrow keys | turn |
| Space | jump (one height; there is no climb) |
| Tab | switch the moment (A the past, warm; B the present, cold); a switch into something solid or into water is refused and the ripple turns back |
| E | at a gold handle in A, open its thing (the prompt says OPEN; in B a handle does nothing); else set the lantern down a step ahead, in A only (PUT DOWN), or take it up within reach (TAKE) |
| R | back to the last place the body stood still on |
| H | ask the lantern for more help: it is raised and a warm beam sweeps the place for 6 s; pressed again during the sweep after 90 s without progress, a frame shows round the thing to use. The embers over the lantern always drift toward the next thing to do (further, and more of them, after 30 s without progress) |
| L | look at the light in parts (the title bar says which): everything, no shadows, no lamps, only the shadow, only the lamps, plain |
| M | open the map (two sheets of tracing paper, the past over the present; the game stands still). In the map: Tab turns the other sheet up, E puts or takes a marker, M or Esc closes |
| F / N | walking / flying; collision on / off (off also means flying) |
| Space / E, Q | flying: up / down |
| Z / X | wireframe / level of detail |
| F5 | reload `config/default.ini` |
| F9 | rebuild every GPU object (only with `[debug] device_reset_key = 1`): the test of the device recovery |

Command line: `--adapter N` chooses the N-th adapter listed in `logs/dual.log`. The overlay shows a key prompt at the bottom and the name of the place at the top left; the title bar shows the adapter, the frame time, the GPU time of the frame and its parts (shadow, scene, lines, rain, hud), the body, the moment, the place and the falls.

## Configuration

`config/default.ini` is read at start and on F5. Every key is optional; the code has a default for each, and values that make no sense are pulled into a working range. Defaults are in the code and in the file.

| Section | Keys (default) | Meaning |
|---|---|---|
| `[window]` | `width` (1600), `height` (900) | client size in physical pixels |
| `[render]` | `vsync` (true), `adapter` (-1), `town_atmosphere` (true) | -1: first hardware GPU in high-performance order; false restores the plain backdrop for comparison |
| `[log]` | `level` (info) | trace, info, warn or error |
| `[camera]` | `fov_deg` (70), `land_dip` (0.035), `land_dip_max` (0.15), `move_speed` (12), `turn_speed` (1.5) | vertical field of view; metres the eye dips per metre of fall and at most; flying speed and arrow-key turn speed |
| `[mouse]` | `sensitivity` (0.0022), `invert_y` (false) | radians per count |
| `[player]` | `walk` (true), `third_person`, `sprint`, `walk_speed` (4.4), `sprint_multiplier` (1.52), `ground_accel` (36), `ground_decel` (60), `air_accel` (12), `air_speed_max` (4.6), `gravity` (27.5), `fall_gravity_scale` (1.25), `jump_height` (1.5), `step_height` (0.45), `eye_height` (1.55) | the body (`docs/DESIGN.md` 3.7): one jump of 1.5 m in 0.63 s, the speed kept in the air up to `air_speed_max`, which with the jump sets the furthest gap (3.6 m); a step up to `step_height` is walked up without a jump; `fall_gravity_scale` aims at 1.2 to 1.6 |
| `[collision]` | `enabled` (true), `radius` (0.35) | the body is solid; radius of its three balls |
| `[ripple]` | `seconds` (0.9), `width` (0.07), `distortion` (0.012), `center_x` / `center_y` (0.5) | the layer switch; `seconds = 0` is a cut |
| `[layer_a]`, `[layer_b]` | `clear_*`, `light_*`, `sky_*`, `fog_density`, `tint_*`, `weathering` | background and fog colour, light, sky, stone tint and unevenness of each layer |
| `[guidance]` | `enabled`, `lean_degrees` (18), `lean_idle_degrees` (40), `idle_seconds` (30), `sweep_seconds` (6), `ghost_after_seconds` (90), `ghost_seconds` (12) | the embers and H: drift toward the goal, how far and after how long without progress they grow restless, the beam, the second press |
| `[map]` | `reveal_radius` (15) | metres round the body that the map shows |
| `[lighting]` | `shadows`, `shadow_size` (2048), `shadow_radius` (60), `shadow_strength` (0.85), `shadow_bias`, `shadow_normal`, `point_lights`, `lamps_a`, `lamps_b`, `lantern`, `sun_a`, `sun_b`, `ambient_a`, `ambient_b`, `style`, `toon`, `toon_edge`, `cool`, `rim`, `lamp_rings`, `clouds_*`, `wash`, `damp`, `haze`, `far_fog`, `highlight`, `shafts*`, `grade`, `saturation`, `contrast`, `vignette`, `exposure`, `knee`, `halos`, `halo_a`, `halo_b` | shadow map; lamp and sun strengths per moment; the hand-painted style of the light and its master `style` (0 is the plain light); the grade; exposure and the soft shoulder; halos (`docs/DESIGN.md` 6.2) |
| `[lines]` | `amount` (1), `width` (2), `crease_width` (1.2), `silhouette`, `crease` (30), `fade_near` (40), `fade_far` (70), `far_alpha`, `local` | the ink lines: master (0 none), widths in pixels at 1080 high, the turn in degrees of an inner edge, fade distances in metres; none in plain |
| `[rain]` | `amount` (1) and `density`, `speed`, `length`, `width`, `alpha`, `slant` (0.5), `shelter`, `glow`, `glow_reach`, `rings`, `ring_reach`, `wet`, `overcast`, `fog`, `fade`, `thin_from`, `thin_to`, `thin_keep`, `rills` | the rain of B (`docs/DESIGN.md` 6.3); `amount` 0 is no rain and no wet look; `slant` 0 is straight down, 1 along the moonlight |
| `[debug]` | `device_reset_key` (false) | F9 tests the device recovery |

The town is data made by the map tool (see The map tool). After tuning with F5, set the numbers in the matching `*Settings.h` and in `default.ini` together.

## One command

```powershell
.\tools\check.ps1
```

It starts from any PowerShell, finds the project and the Visual Studio build tools, and runs:

1. the town file: `data/town.dlt` is built again (`python tools/dlmap.py build --if-stale`) when the map changed since it was built;
2. the logic tests (`tests\run_tests.ps1`); a compiler warning in a test is reported as WARN;
3. a full rebuild of `Debug | x64` and `Release | x64` (Release treats warnings as errors), then a check that the exe was written by this build and is newer than every source file (an unzipped file can carry an old time stamp). `-Fast` builds incrementally;
4. the game with a fresh `logs\dual.log`: it starts on the quay, walks, jumps, switches walking and flying and layers (also during a resize), turns collision off and on, closes, and reads the title bar and the log (no error, ripple and shadow pictures made, a normal end, no fall). It presses keys for about 35 seconds: the keyboard and mouse must stay untouched;
5. the map tool (`python tools/dlmap.py check`);
6. the repository: nothing that must not be uploaded (build output, logs, private files, `config/local.ini`, one-time scripts, files over 50 MB), and whether the hooks are on.

The table says `OK`, `WARN`, `SKIP` or `FAIL` per step. Switches: `-Quick`, `-Fast`, `-SkipBuild`, `-SkipSmoke`. To check and, only when everything passed, commit and push:

```powershell
.\tools\check.ps1 -Commit "feat(stage): add the west wing" -Push
```

The message must be `type(scope): subject`, at most 72 characters, without a final period or a double quote. `git add -A`, `git audit` (at most 90 s), `git commit` and `git push` run in turn and stop at the first failure. `--no-verify` is never used.

## Test and commit routine

One routine for every change, in a Developer PowerShell for VS opened in the repository folder (a new window needs `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` once).

| Step | Command | Expect |
|---|---|---|
| 1. Bring the change in | copy or unpack the files (an update package: `dl-update`), then `git status --short` | the changed files and nothing else |
| 2. Test what the change can reach | `.\tests\run_tests.ps1 -Changed` (one test: `-Only style`) | `all N test(s) passed`; N may be 0 |
| 3. Check and commit | `.\tools\check.ps1 -Quick -Commit "type(scope): subject"` | every row `OK` (or `SKIP` with its reason), then `git commit` `OK` |
| 4. Push | `git push` | the hosted runner runs every logic test (`tests.yml`) |

`-Quick` runs the tests a change can reach (`python tools/affected_tests.py --explain` says which and why), builds incrementally, runs the game only when `src/`, `shaders/`, `config/`, `data/` or the project file changed, then does the repository check, audit and hooks. A doubt runs everything. Use the full check before a milestone tag and after a change of `src/scene`, and after a long break.

## Helper scripts outside the repository

Two small scripts live in a private folder beside the commit hooks and the audit script, on the PATH, and are not part of the repository.

| Command | Does |
|---|---|
| `dl-update` | puts an update package into the repository: takes the newest `DualLayer_Update_*.zip` of the Downloads folder (or the zip given; `--list` only shows what is inside), writes its files over the ones of the same name, runs the package's `_apply.py` once if there is one, and shows `git status --short`. It refuses a package that would write outside the repository and never commits or pushes |
| `pack` | writes source files as `upload_part_NN.txt` in a folder beside the repository, so they can be attached to a message: every tracked and new file by default; `--changed`, `--since REV`, `--only PATH...`, `--add PATH`, `--skip GLOB`. It leaves out secrets, binary files and files over 2 MB |

## Checked by eye

What `check.ps1` cannot see. Run in Debug after a change that touches it; write a result as "E-3 ok" or "E-3 fails: what was seen". Row numbers are stable so the [Changelog](../CHANGELOG.md) can refer to them; rows of the old town (E-11 the canal, E-15 the air step) were removed with it and come back when their puzzles are built.

| No. | Area | Do | Expected |
|---|---|---|---|
| E-1 | The town | start; Tab, look round; Tab back | on the quay: one ripple from warm dusk into the cold present; a heap of wreck across the quay to the west, the sea gate beyond it. A: the same town in warm dusk with the quay clear; B: cold moonlight, ruined roofs, a few lamps lit along the main path |
| E-6 | The lantern | in A walk to the end of the west pier (left of the quay), E (PUT DOWN) in the middle of its last stretch, walk back, Tab | in B the last 4.6 m of the pier are gone but stand in a sphere of warm light with a glowing rim (`docs/DESIGN.md` 3.2) |
| E-7 | The lantern | in B walk out onto the held stretch; E there; then from the pier before it E within reach of the lantern | on the held floor E is refused (the body stands on what it keeps); from before it the lantern is taken up and the stretch is gone in B |
| E-9 | The sea gate | in B the heap of wreck closes the quay between the start and the gate; Tab to A, walk to the gold winch east of the arch, E (OPEN); walk up through the arch; Tab | the portcullis rises; the stair goes up into the lane behind the gate; in B the rusted portcullis stands raised with a faint warm glow; in B at the winch E does nothing |
| E-16 | The first minute | start, touch nothing for 3 s | in B on the quay south-east of the sea gate: the heap of wreck to the left across the quay, the arch and the winch of the sea gate in the middle, three dark lamps on the yard of the mast high over the town; the traveller with the lantern in the hand |
| E-17 | The embers | walk about on the quay; stand still for 35 s; walk somewhere new | from every place the embers drift toward the winch of the sea gate; after 30 s without moving they grow restless; walking to new ground calms them; at the winch they rise straight |
| E-18 | H | press H; wait; stand still for 95 s, then press H twice | the arm raises the lantern and a warm beam settles toward the winch and ends by itself; after the long wait the second press shows a faint frame round the winch with a line of motes (12 s) |
| E-20 | The map | press M at the start; walk to the sea gate; M, Tab, E with the pointer on the paper, M | blank paper but for a disc round the arrow and the tower with three dark squares; Tab turns the other sheet up (the world does not switch); E plants a flag |
| E-21 | The light in parts | start and press L five times, then once more | the title bar says no shadow, no lamps, shadow, lamps, plain, then full again; in "shadow" everything leaves grey shadows that lie the same way |
| E-22 | The shadows | in A and in B walk along the quay and turn the camera slowly | A's shadows are long and low, B's short and steep; they do not crawl or shimmer; their edges are soft |
| E-23 | The lamps | in B walk along the quay and up through the sea gate; in A set the lantern down, Tab, walk 6 m away, call it back | lit lamps are warm pools about 14 m across with a soft glow; in A all lamps are lit and weaker; the lantern lights the stone round the traveller and flickers |
| E-24 | The exposure | stand with the sun of A in the picture, then in a lamp's light in B; edit `[lighting]` (`exposure`, `knee`, `lamps_b`, `shadows = false`), F5 | no wall is a flat white patch; a lamp's pool keeps its hue; edits take effect at once; note the frame time on the laptop |
| E-25 | The style | look along the quay in B, Tab to A, turn toward the sun; L to plain and back; edit `[lighting]` (`style`, `shafts`, `clouds_a`, `wash`, `grade`), F5 | in full the picture is hand-painted; in plain it is the same light without the style; a landing, an edge or an interaction reads in both |
| E-27 | The map | after `python tools/dlmap.py build`, M at once; Tab; DIFFERENCE and MAP; zoom, arrows, CENTER; T and E at several places in A and B | the sheets, the fog, the rings of puzzles, the markers (each remembers its sheet) and the controls work as in the design (`docs/DESIGN.md` 10.4) |
| E-34 | The atmosphere | at the quay look from horizon to sky and down over the water; Tab, also while resizing; `town_atmosphere = false`, F5, compare | the sky stays tied to the world as the camera turns; each side of the ripple has its own sky |
| E-36 | Ink lines and far colours | start in B, Tab to A; look along the quay, up through the sea gate and from the air; L to plain and back; edit `[lines]` and `[lighting]` (`far_fog`, `haze`, `highlight`), F5 | a thin dark line round every outline and a finer one on inner edges, none in plain; the distance goes paler and cooler by hue; lines do not crawl when the camera moves |
| E-37 | The rain and the GPU time | start in B on the quay; look at the sea and sky; walk past a wall and the stalls; fly up; Tab to A and back; L to plain; set the lantern down in A, Tab, look at its circle; edit `[rain]` | drops are fixed in the world (parallax; near long, far faint); dry under roofs and arches and in the lantern's circle; rills on slopes; no rain in A or in plain; rain GPU time in the title bar well under 0.4 ms |
| E-38 | The body, the figure and the embers | on the quay, at the sea gate and in the lower town: walk, sprint, stop and turn; jump on the spot, from a walk and from a sprint (one height, whatever the key does); jump off the quay wall and off a roof (3 m or more); jump at a crate of 1.2 m; keys let go in the air; look at the figure from the front, side and back; press H; Tab and set the lantern down | the body has weight but no float: full speed in about 0.12 s, a stop in 0.07 s; the jump has a round arc (up in 0.33 s, down in 0.30 s) with no hinge at the top and no hang; a walking jump keeps its speed and a sprint gives some back at take-off; a landing keeps most of the speed; a fall of more than 2.6 m costs a short recovery; the figure pushes off with straight legs, tucks, reaches for the floor before it comes and bends its knees on it; it leans into a start, back into a stop and into a turn; the eye lags a jump a little and settles; the cloak streams at a run, the foot does not slide, the lantern follows the right hand; the embers read as embers, not dust. If heavy or floaty see KI-29 |

Only when the device recovery is touched: `[debug] device_reset_key = 1`, F5, press F9 during a ripple. The picture goes on after a short flicker and the log says `recovered (1 of at most 5)`.

## The map tool

The map of the game is made by one tool: `python tools/dlmap.py COMMAND`, from the project root, with Python 3 and NumPy (Pillow for pictures, Matplotlib for the sheets: `python -m pip install numpy pillow matplotlib`). Its modules are in `tools/map/` and are not run on their own. Exit code 0 when everything passed, 1 when a check failed, 2 when the command was wrong.

| Command | Does |
|---|---|
| `check [--full]` | one row each, about 5 s: the island on paper, the plan, the cards, the street of houses, the lint, and that `data/town.dlt` was built from the map as it is. `--full` also builds the six puzzle scenes and the overview and holds them to their checks, writes the town file for both states of B and reads it back, and counts the faults of the geometry against their record (about 6 minutes). `tools/check.ps1` and the hosted runner run `check` |
| `build [--if-stale]` | writes `data/town.dlt` and `data/town.source` (the hash of the map it was built from), about 2 minutes, and reads the file back by the rules of the game's parser. `--if-stale`: only when the file is missing or the map changed since (`tools/check.ps1` does this before the tests). Neither file is in git: the town is built from the map as an exe is from its source; a release carries a built one |
| `play [--rebuild] [--at NODE] [--layer A\|B] [--state b0\|b1] [--exe FILE]` | builds the town when the map changed and starts the game on it (`build/x64/Release/DualLayer.exe`, else Debug; a Debug build bakes the town slowly). `--at` starts at a place of the plan (`fm` the fish market, `wb` the west bastion: the keys of `NODES` in `tools/map/map_graph.py`), `--layer A` in the past, `--state b1` with the puzzle scenes after their acts; such a town is for a look, and `build` must run again before a commit (the tool says so) |
| `island [--out DIR]` | the island on paper (`tools/map/island_spec.py`, `docs/DESIGN.md` 7, 8 and 12, step 1): its checks (a search over every state from the quay in B: every place, act and two clues of each question with no question answered, no question needing another, a reward only after its question, no state that loses the lighthouse; the spiral walked switching only at the washing-line passage, its length and stretches; why each way of one moment is missing in the other; a loop and a crossing of the moments on every level; the dead ends; the reveals and the first frame over the rock; the sizes against the jump of `config/default.ini`; the order of the harbour of slice a). A rule the design as written does not meet is printed as a finding for the author (`UNDER_REVIEW`) and does not fail; a reading of two disagreeing sentences of the design is printed as a reading (`READINGS`). Pictures: `docs/images/island/island_paper.png` and `island_harbour.png` |
| `plan` | the plan of the whole map, its loops and its checks (the large town, replaced in step 2 of `docs/DESIGN.md` 12) |
| `cards` | the puzzles as cards, the favours, the rooms and the ways home, with their checks (the large town, replaced in step 2 of `docs/DESIGN.md` 12); the rows of the ledger are read from `src/scene/Ledger.h` and the jump from `config/default.ini` |
| `street` | the street of houses in volumes and its checks (`docs/DESIGN.md` 6.6) |
| `sheet [--out DIR]` | the plan and the levels as two sheets into `docs/images/map/` |
| `view NAME ... [--out DIR] [--ss 1\|2] [--small] [--detail]` | pictures in A and in B into `docs/images/map/`. NAME is a puzzle scene (`t2 t4 t5 w3 e3 n3`: A, B before the act, B after it), a view of the town (`overview quay harbour market walk rock outside gate cove reveal_fm reveal_wa reveal_wpo reveal_mo reveal_lg`) or of the street (`street water`). About a minute each once the town is kept |
| `shots [KEY ...] [--before FILE] [--jobs N]` | the town seen from every place of the plan (or the places named) at the height of the eye, in A and in B, as one sheet: `build/dlmap/shots.png`, a row for each place with its name and the floor it stands on. `--before` puts the sheet of an earlier run on the left, to see what a change did. Each picture is a few seconds of one processor; the pictures are drawn by the processors less one |
| `geometry [--record]` | the faults of the geometry of the town of the game, counted in A and in B and placed (the largest clusters, each with the place of the plan nearest it): `hole` (a cell inside the wall with nothing over or under it: the sky seen through the ground), `floater` (a solid piece that touches nothing), `sunk` (a slab of a way with something solid standing through it), `raised` (a slab with its side clear of the ground: a plate in the air), `lip` (a rise on the middle of a way of more than the step, 0.45 m: a place a body must jump). About 3 minutes. `check --full` fails when a count is above the record in `tools/map/geometry_counts.json`; `--record` writes the counts as the new record (do it when a count goes down) |
| `lint` | code that nothing reads in the tool; part of `check` |
| `clean` | forgets the town kept in `build/dlmap/` |

What the town file has: every triangle of the town and of the six puzzle scenes, the places and ways of the plan, the lamps, the overlooks of the map, the three lamps of the signal mast, and one thing that changes: the sea gate on the quay (`docs/DESIGN.md` 8.3: the heap of wreck shuts the start off from the winch in B, the winch turned in A raises the portcullis in both moments). The other puzzles are drawn in their two states and not played yet. About 280,000 polygons, 12 MB, about 160 MB of vertices on the GPU.

A day of map work: change the plan or a module of `tools/map/`; `python tools/dlmap.py check`; `python tools/dlmap.py shots <the places> --before <the last sheet>` to judge it (and `geometry` for the counts); `python tools/dlmap.py play` to walk it; `.\tools\check.ps1 -Quick -Commit "feat(map): ..."` (it builds the town file when needed).
