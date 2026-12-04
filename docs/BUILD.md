# Build

How to build, run and check the game, and the offline tools. Controls and checks apply to the current build; what the [Design](DESIGN.md) specifies and is not built yet (the island at its new size and the harbour rebuilt from it, questions 2 to 4, the people of the evening, the lens, the slide off tiled roofs, the rings of the map for the places a clue speaks of, the films and the finale) is not listed here.

## Requirements

1. Visual Studio 2026 with the workload **Desktop development with C++**, toolset v145.
2. **Windows SDK 10.0.26100.0** (the project pins this version; install it rather than retargeting).
3. For the GPU debug layer of the Debug build: Windows **Settings > System > Optional features > Graphics Tools**. Without it the game still runs and the log says the debug layer is not available.
4. Python 3 with NumPy, SciPy, Shapely, scikit-image, NetworkX, Pillow and Matplotlib (`python -m pip install -r tools/map/requirements.txt`; the preview renderer also needs Numba and OpenCV, which are in the same file) for the map tool, which writes the town of the game. `data/town.dlt` is built, not kept in git: run `python tools/dlmap.py build` once after a clone (about 5 s); `tools\check.ps1` builds it again whenever the map changed. `tests\run_tests.ps1 -Changed` and `tools\check.ps1 -Quick` ask it which tests a change can reach; without it every test runs.

## Build and run

1. Once after a clone: `python tools/dlmap.py build` (the town of the game, `data/town.dlt`; without it the game says so and stops).
2. Open `DualLayer.slnx` (or `DualLayer.vcxproj`), choose `Debug | x64`, press **F5**. The debugger's working directory is the project folder, so `shaders/` and `config/` are found.
3. `build\x64\<Config>\DualLayer.exe` also runs from Explorer: a post-build step copies `shaders\` and `config\` next to it.
4. The logic tests alone: `.\tests\run_tests.ps1` in a Developer PowerShell for VS; one test: `-Only town`; only what the uncommitted changes can reach: `-Changed`. The longest is `route` (about half a minute alone and up to a minute beside the others: a flood of the harbour for each stage, the two bodies on two threads). None needs a window or a GPU. On any system with g++ or clang++, `python tools/run_tests.py` builds and runs all of them side by side (`--list`, `-j 4`, `--strict`, `--export` to write `data/town.dlt` first; one test: `python tools/run_tests.py town`). `town`, `route`, `things`, `map`, `firstminute` and `lighting` read `data/town.dlt`; if it is missing, `python tools/dlmap.py build` writes it.

## Keys

| Key | Action |
|---|---|
| Click / Esc | capture the mouse / give it back; a second Esc quits |
| W A S D | walk relative to the camera (flying: move) |
| Shift | sprint in the town; flying (F or N): four times faster |
| Mouse, arrow keys | turn |
| Space | jump (one height). Walking into a ledge up to 2.0 m with a level top pulls the body up onto it (the clamber, about 0.6 s; there is no wall climbing) |
| Tab | switch the moment (A the past, warm; B the present, cold); a switch into something solid or into water is refused and the ripple turns back |
| E | at a gold handle in A, use its thing (the prompt says OPEN, PUSH, TAKE or GIVE: a paper is taken into the hands, one thing at a time, and given to a person, who opens the way himself); at a mark, in either moment, READ it (its line goes on the screen and into the notebook); in B nothing else is done; else set the lantern down a step ahead, in A only (PUT DOWN), or take it up within reach (TAKE) |
| J | the notebook (a page over the view; the game stands still): one page for each question, its first line and the lines of the marks read, once each; `J NOTEBOOK *` shows while a line has not been looked at; J or Esc closes it |
| R | back to the last place the body stood still on |
| H | ask the lantern for more help: it is raised and a warm beam sweeps toward the nearest unread mark for 6 s; pressed again during the sweep after 90 s without progress, a frame shows round that mark. The embers over the lantern stand upright and calm until 30 s without progress, then drift toward the nearest unread mark (of the question read last), further and with more sparks after 90 s: a place to read, never an act |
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
| `[player]` | `walk` (true), `third_person`, `sprint`, `walk_speed` (4.4), `sprint_multiplier` (1.52), `ground_accel` (36), `ground_decel` (60), `air_accel` (12), `air_speed_max` (4.6), `gravity` (27.5), `fall_gravity_scale` (1.25), `jump_height` (1.5), `step_height` (0.45), `clamber_height` (2.0), `clamber_seconds` (0.6), `eye_height` (1.55) | the body (`docs/DESIGN.md` 3.7): one jump of 1.5 m in 0.63 s, the speed kept in the air up to `air_speed_max`, which with the jump sets the furthest gap (3.6 m); a step up to `step_height` is walked up without a jump, a ledge up to `clamber_height` with a level top at least 0.5 m deep is pulled up onto in `clamber_seconds` (0 = no clamber); `fall_gravity_scale` aims at 1.2 to 1.6 |
| `[collision]` | `enabled` (true), `radius` (0.35) | the body is solid; radius of its three balls |
| `[ripple]` | `seconds` (0.9), `width` (0.07), `distortion` (0.012), `center_x` / `center_y` (0.5) | the layer switch; `seconds = 0` is a cut |
| `[layer_a]`, `[layer_b]` | `clear_*`, `light_*`, `sky_*`, `fog_density`, `tint_*`, `weathering` | background and fog colour, light, sky, stone tint and unevenness of each layer |
| `[guidance]` | `enabled`, `lean_degrees` (18), `lean_idle_degrees` (40), `idle_seconds` (30), `sweep_seconds` (6), `ghost_after_seconds` (90), `ghost_seconds` (12) | the embers and H: upright until `idle_seconds` without progress, then drifting toward the nearest unread mark, further after `ghost_after_seconds`; the beam, the second press |
| `[map]` | `reveal_radius` (15) | metres round the body that the map shows |
| `[lighting]` | `shadows`, `shadow_size` (2048), `shadow_radius` (60), `shadow_strength` (0.85), `shadow_bias`, `shadow_normal`, `point_lights`, `lamps_a`, `lamps_b`, `lantern`, `sun_a`, `sun_b`, `ambient_a`, `ambient_b`, `style`, `toon`, `toon_edge`, `cool`, `rim`, `lamp_rings`, `clouds_*`, `wash`, `damp`, `haze`, `far_fog`, `highlight`, `shafts*`, `grade`, `saturation`, `contrast`, `vignette`, `exposure`, `knee`, `halos`, `halo_a`, `halo_b` | shadow map; lamp and sun strengths per moment; the hand-painted style of the light and its master `style` (0 is the plain light); the grade; exposure and the soft shoulder; halos (`docs/DESIGN.md` 6.3, 6.10) |
| `[lines]` | `amount` (1), `width` (2), `crease_width` (1.2), `silhouette`, `crease` (30), `fade_near` (40), `fade_far` (70), `far_alpha`, `local` | the ink lines: master (0 none), widths in pixels at 1080 high, the turn in degrees of an inner edge, fade distances in metres; none in plain |
| `[rain]` | `amount` (1) and `density`, `speed`, `length`, `width`, `alpha`, `slant` (0.5), `shelter`, `glow`, `glow_reach`, `rings`, `ring_reach`, `wet`, `overcast`, `fog`, `fade`, `thin_from`, `thin_to`, `thin_keep`, `rills` | the rain of B (`docs/DESIGN.md` 6.11); `amount` 0 is no rain and no wet look; `slant` 0 is straight down, 1 along the moonlight |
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
4. the game with a fresh `logs\dual.log`: it starts on the pier, walks along it (W and D together: the pier is 2.4 m wide), jumps, switches walking and flying and layers (also during a resize), turns collision off and on, closes, and reads the title bar and the log (no error, ripple and shadow pictures made, a normal end, no fall). It presses keys for about 35 seconds: the keyboard and mouse must stay untouched;
5. the map tool (`python tools/dlmap.py check`);
6. the repository: nothing that must not be uploaded (build output, logs, private files, `config/local.ini`, one-time scripts, files over 50 MB), and whether the hooks are on.

The table says `OK`, `WARN`, `SKIP` or `FAIL` per step. Switches: `-Quick`, `-Fast`, `-SkipBuild`, `-SkipSmoke`. To check and, only when everything passed, commit and push:

```powershell
.\tools\check.ps1 -Commit "feat(map): rebuild the harbour" -Push
```

The message must be `type(scope): subject`, at most 72 characters, without a final period or a double quote. `git add -A`, `git audit` (at most 90 s), `git commit` and `git push` run in turn and stop at the first failure. `--no-verify` is never used.

## Test and commit routine

One routine for every change, in a Developer PowerShell for VS opened in the repository folder (a new window needs `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` once).

| Step | Command | Expect |
|---|---|---|
| 1. Bring the change in | copy the files of the change over the repository (files sent whole, not a package: nothing is run), then `git status --short` | the changed files and nothing else (a file that was removed is removed by hand) |
| 2. Test what the change can reach | `.\tests\run_tests.ps1 -Changed` (one test: `-Only style`) | `all N test(s) passed`; N may be 0 |
| 3. Check and commit | `.\tools\check.ps1 -Quick -Commit "type(scope): subject"` | every row `OK` (or `SKIP` with its reason), then `git commit` `OK` |
| 4. Push | `git push` | the hosted runner runs every logic test (`tests.yml`) |

`-Quick` runs the tests a change can reach (`python tools/affected_tests.py --explain` says which and why), builds incrementally, runs the game only when `src/`, `shaders/`, `config/`, `data/` or the project file changed, then does the repository check, audit and hooks. A doubt runs everything. Use the full check before a milestone tag and after a change of `src/scene`, and after a long break.

## Helper scripts outside the repository

One small script lives in a private folder beside the commit hooks and the audit script, on the PATH, and is not part of the repository.

| Command | Does |
|---|---|
| `pack` | writes source files as `upload_part_NN.txt` in a folder beside the repository, so they can be attached to a message: every tracked and new file by default; `--changed`, `--since REV`, `--only PATH...`, `--add PATH`, `--skip GLOB`. It leaves out secrets, binary files and files over 2 MB |

## Checked by eye

What `check.ps1` cannot see. Run in Debug after a change that touches it; write a result as "E-3 ok" or "E-3 fails: what was seen". Row numbers are stable so the [Changelog](../CHANGELOG.md) can refer to them; rows of the old town (E-11 the canal, E-15 the air step) were removed with it and come back when their puzzles are built.

| No. | Area | Do | Expected |
|---|---|---|---|
| E-1 | The harbour | start; Tab, look round; Tab back | on the quay in B, the first frame holds the heap of wreck across the quay to the west, the mast of the Alba in the water beyond the sea gate and the dark lighthouse on the crag above the town; the sea stair rises behind the start and the mule road climbs to the east. Tab: one ripple into A, a warm dusk, the quay clear, the stalls of the fair, the boats of the cove and the lamps lit; the lighthouse is dark in both |
| E-6 | T3, the lantern | in A walk out the pier (south of the quay between the start and the harbour office), E (PUT DOWN) near its end, walk back, Tab | in B the last 4.6 m of the pier are gone but stand in a sphere of warm light with a glowing rim, and the last bollard stands in it |
| E-7 | T3, reading the carving | in B walk out onto the held stretch; E at the bollard; then from the pier before it E within reach of the lantern | at the bollard E reads the carving (a line on the screen, a line in the notebook); on the held floor E to take the lantern is refused (the body stands on what it keeps); from before it the lantern is taken |
| E-9 | Q1, the sea gate | in A, E at the winch with empty hands; then at the desk of the harbour office E (TAKE the crew list; HOLDING shows); walk west along the quay to the lock keeper, E (GIVE); Tab; in B walk onto the deck of the Alba and E | empty-handed: his line and nothing changes (the gate does not open); with the list: his line, the portcullis rises, he steps aside; in B the gate is rusted open, the mast outside is gone, the Alba lies in the cove with a deck that is walked on and a log to read |
| E-16 | The first minute | start, touch nothing for 3 s | the first frame of E-1; no marker, no arrow, no prompt but the offers of TAB after 8 s of walking and of M after 40 s; the embers over the lantern stand upright and calm |
| E-17 | The embers | walk about on the quay for a minute; then stand still for 35 s; then for another 60 s | while walking they stay upright and calm; after 30 s without moving to new ground they lean toward the nearest unread mark and throw some sparks; after 90 s further and more restless; walking to new ground puts them out again; with every mark read they never lean |
| E-18 | H | press H; wait; stand still for 95 s, then press H twice | the arm raises the lantern and a warm beam sweeps toward the nearest unread mark and settles on it; after the long wait the second press frames that mark with a line of motes from the lantern; neither points at an act, a person or a thing to give |
| E-20 | The map | press M at the start; walk to the sea stair; M, Tab, E with the pointer on the paper, M | blank paper but for a disc round the arrow; Tab turns the other sheet up (the world of the other moment); the plan clears as the body walks; E on the paper places a marker |
| E-21 | The light in parts | start and press L five times, then once more | the title bar says no shadow, no lamps, shadow, lamps, plain, then full again; in "shadow" everything leaves grey shadows that lie the same way |
| E-22 | The shadows | in A and in B walk along the quay and turn the camera slowly | A's shadows are long and low, B's short and steep; they do not crawl or shimmer; their edges are soft |
| E-23 | The lamps | in B walk along the quay and up through the sea gate; in A set the lantern down, Tab, walk 6 m away, call it back | lit lamps are warm pools about 14 m across with a soft glow; in A all lamps are lit and weaker; the lantern lights the stone round the traveller and flickers |
| E-24 | The exposure | stand with the sun of A in the picture, then in a lamp's light in B; edit `[lighting]` (`exposure`, `knee`, `lamps_b`, `shadows = false`), F5 | no wall is a flat white patch; a lamp's pool keeps its hue; edits take effect at once; note the frame time on the laptop |
| E-25 | The style | look along the quay in B, Tab to A, turn toward the sun; L to plain and back; edit `[lighting]` (`style`, `shafts`, `clouds_a`, `wash`, `grade`), F5 | in full the picture is hand-painted; in plain it is the same light without the style; a landing, an edge or an interaction reads in both |
| E-27 | The map | after `python tools/dlmap.py build`, M at once; Tab; DIFFERENCE and MAP; zoom, arrows, CENTER; T and E at several places in A and B | the sheets, the fog, the markers (each remembers its sheet) and the controls work as in the design (`docs/DESIGN.md` 10.4) |
| E-34 | The atmosphere | at the quay look from horizon to sky and down over the water; Tab, also while resizing; `town_atmosphere = false`, F5, compare | the sky stays tied to the world as the camera turns; each side of the ripple has its own sky |
| E-36 | Ink lines and far colours | start in B, Tab to A; look along the quay, up through the sea gate and from the air; L to plain and back; edit `[lines]` and `[lighting]` (`far_fog`, `haze`, `highlight`), F5 | a thin dark line round every outline and a finer one on inner edges, none in plain; the distance goes paler and cooler by hue; lines do not crawl when the camera moves |
| E-37 | The rain and the GPU time | start in B on the quay; look at the sea and sky; walk past a wall and the stalls; fly up; Tab to A and back; L to plain; set the lantern down in A, Tab, look at its circle; edit `[rain]` | drops are fixed in the world (parallax; near long, far faint); dry under roofs and arches and in the lantern's circle; rills on slopes; no rain in A or in plain; rain GPU time in the title bar well under 0.4 ms |
| E-38 | The body, the figure and the embers | on the quay, at the sea gate and in the lower town: walk, sprint, stop and turn; jump on the spot, from a walk and from a sprint (one height, whatever the key does); jump off the quay wall and off a roof (3 m or more); jump at a crate of 1.2 m; keys let go in the air; look at the figure from the front, side and back; press H; Tab and set the lantern down | the body has weight but no float: full speed in about 0.12 s, a stop in 0.07 s; the jump has a round arc (up in 0.33 s, down in 0.30 s) with no hinge at the top and no hang; a walking jump keeps its speed and a sprint gives some back at take-off; a landing keeps most of the speed; a fall of more than 2.6 m costs a short recovery; the figure pushes off with straight legs, tucks, reaches for the floor before it comes and bends its knees on it; it leans into a start, back into a stop and into a turn; the eye lags a jump a little and settles; the cloak streams at a run, the foot does not slide, the lantern follows the right hand; the embers read as embers, not dust. If heavy or floaty see KI-29 |
| E-39 | T2, the crate | in A at the foot of the harbour office go round to the crate at the head of the slip (east of the office), E (PUSH); Tab; in B walk to the east wall of the office, run at the stone | the crate slides down the slip and stops beside the upper door; in B its box is gone and a stone of 1.2 m stands there; the body pulls itself up onto the stone and then, walking at the wall, over the sill of the upper door (2.8 m) into the upper room, where the office copy of the crew list is read; with no push the same walk does not get up to the door |
| E-40 | The clamber | walk at the stack of ballast stones before the boat sheds (west of the start); at the east wall of the harbour; at the heap of wreck in B | the body pulls itself up onto a ledge up to 2.0 m (about 0.6 s, no key; TAB waits until it ends); a wall of 2.6 m or more, a wall with no top and the heap are not climbed |
| E-41 | The words | read the lock keeper's diary in B (E at his hut); take the crew list; give it; stand beside a mark that has been read and press E | each use writes one line on the screen for 7 s (the last second fades); HOLDING shows what is in the hands; the lines are capitals (the overlay font has no more); a mark that has been read is in the notebook and claims E no more (the lantern can be set down beside it); the Alba's log is not there until the gate has been opened |
| E-42 | The notebook | start; press J; read a mark; press J again; Esc | the notebook opens as a page over the view (the game stands still behind it): two pages (the Alba, the lighthouse) from the start, with their first line; the lines of the marks read are added under their question, once each; a mark `J NOTEBOOK *` shows while a line is unread and goes when it is read; J or Esc closes it |

Only when the device recovery is touched: `[debug] device_reset_key = 1`, F5, press F9 during a ripple. The picture goes on after a short flicker and the log says `recovered (1 of at most 5)`.

## The map tool

The map of the game is made by one tool: `python tools/dlmap.py COMMAND`, from the project root, with Python 3 (the packages are in `tools/map/requirements.txt`). Its modules are in `tools/map/` and are not run on their own. Exit code 0 when everything passed, 1 when a check failed, 2 when the command was wrong.

| Command | Does |
|---|---|
| `check` | one row each, about 10 s: the paper gate on the island (`island/checks.py`, 19 checks of `docs/DESIGN.md` 7.10: every way reached from the quay, every join declared and within a step, every way within its grade, no two ways crossing without a join, no way through the hall, the crag, the church or the cottage, no house on a way, every dead end with a reward, every loop with something of the layers, two ways to the lighthouse that share nothing, the first frame and the overlooks by rays, the stretch of a street without a tower in view; the ones that 14 lists as open are reported as `open` and do not fail), the lint, and that `data/town.dlt` was built from the island as it is |
| `plan` | the net of ways in A and in B over the ground, into `build/dlmap/net_AB.png` (matplotlib) |
| `numbers` | the numbers and the tables of ways and loops that `docs/DESIGN.md` quotes, measured on the built island |
| `build [--if-stale] [--out FILE]` | writes `data/town.dlt` and `data/town.source` (the hash of the plan it was built from), under a second, and reads the file back by the rules of the game's parser. `--if-stale`: only when the file is missing or the plan changed since (`tools/check.ps1` does this before the tests). Neither file is in git: the town is built from the plan as an exe is from its source; a release carries a built one |
| `play [--rebuild] [--exe FILE]` | builds the town when the plan changed and starts the game on it (`build/x64/Release/DualLayer.exe`, else Debug) |
| `shot [NAME ...] [--large]` | pictures of the island from named places (`shot list`: the first frame in B and A, the quay, the square, the lane, the overlooks, three aerials), made by the software renderer of `tools/map/preview/render.py` (a study of shapes, light and sight, not the game: no rain, no lamps, no ink from the game), into `build/dlmap/` |
| `lint` | code that nothing reads in the tool; part of `check` |
| (the Python tests) | `python -m unittest discover -s tools/map/tests`, about 15 s: the paper gate, that the same plan gives the same island, that no house stands on a way, that the moments share the ground and the houses, that no two ways cross without a join, that the level ground is merged, that the second street holds (the table of finds, the paper plan of the slice), that the town file is read back by the parser's rules |
| `clean` | forgets the pictures kept in `build/dlmap/` |

What the town file has: every triangle of the island (the ground as terrain cells of 0.5 m, the buildings, the things standing on the ground; what the body can stand on is solid or terrain, what is only drawn is overlay) with its moment, kind and material; the places and ways of the island (a way says in bits 2 and 3 of its kind which moments it is open in, and `tests/test_town.cpp` walks each one in each moment and fails when the body does not do what the plan says); the lamps; the overlooks of the map; the eight things of the first question; the plan of the map.

A day of map work: change the plan (`tools/map/island/ways.py` for the ways, `spec.py` for the numbers, `lots.py` for where houses stand) or a piece (`island/parts/`); `python tools/dlmap.py check`; `python tools/dlmap.py shot firstB` to look at it; `python tools/dlmap.py play` to walk it; `.\tools\check.ps1 -Quick -Commit "feat(map): ..."` (it builds the town file when needed).
