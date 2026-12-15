# Build

How to build, run and test the game, and the map tool that writes its island.

## Requirements

| Item | Version |
|---|---|
| Visual Studio 2026 | workload Desktop development with C++, toolset v145 |
| Windows SDK | 10.0.26100.0 (pinned by the project) |
| Graphics Tools | Windows optional feature, for the D3D11 debug layer of the Debug build; without it the game runs and the log says so |
| Python 3 | the map tool: `python -m pip install -r tools/map/requirements.txt` |

## Build and run

1. Once after a clone: `python tools/dlmap.py build`. It writes `data/town.dlt`, the island of the game (about 5 s). The file is built, not kept in git; without it the game says so and stops.
2. Open `DualLayer.slnx`, choose `Debug | x64`, press F5. Click into the window for mouse look.
3. `build\x64\<Config>\DualLayer.exe` also runs on its own: a post-build step copies `shaders\` and `config\` next to it.
4. Only after changing hand-made art (Blender 5.3): see "Making a piece of the harbour" below. The pieces and their maps are committed, so building the town needs no Blender.
5. The traveller (optional; without it a test figure stands in, `data/test/figure.dls`): save the VRoid character as `player.vrm` in the repository root and the Mixamo clips (FBX, In Place, Without Skin, 30 fps) in `D:\tools\mixamo\`, then `python tools/skin/cook.py player.vrm build/skin/player.dls`, `.\tools\blender.ps1 -Script tools/skin/clipdump.py -ScriptArgs build/skin/clips,D:\tools\mixamo` and `python tools/skin/clips.py build/skin/player.dls build/skin/clips build/skin/player.dla`. None of these files is committed.
6. A refactor that should change no output: `python tools/same.py save` before it, `python tools/same.py check` after (the town file byte for byte, each piece's art triangle for triangle; `check build/art/preview` compares a preview export).

Command line: `--adapter N` picks the N-th GPU listed in `logs/dual.log`; `--start X Y Z YAW [PITCH]` starts with the feet at X Y Z (the game's axes, y up) turned YAW and PITCH (radians; left out, `[camera] pitch`), and `--layer A` starts in A: to look at a place, as the pictures shown for a gate are taken; `--shot FILE [N]` writes frame N (120) to FILE and quits, `--shots LIST` writes the shots of a list file in one run (the lines in the args comment of `src/main.cpp`; the moment S holds a switch part open), `--perf LIST OUT` measures the views of a list file in one run (`tools/perf.ps1`), none of them showing the window; `--player-skin FILE` makes a cooked character the traveller in place of `[player] skin`; `--skin-test` stands the skinned test figure beside the start, `--skin-file FILE` a cooked character in its place; `--material-test` a checker cube and a cut-out leaf ahead of the start; `--done NAME` starts with that thing done in A; `--reset-key` lets F9 make every GPU object again, as after a lost device (the game check of `tools/check.ps1` presses it); `--play SCRIPT OUT` plays the game hidden in fixed steps from a script of keys, resizes and reports (`src/app/Script.h`) and writes each report of the state to OUT: the game check of `tools/check.ps1`.

Cost: `.\tools\perf.ps1 [-Build] [-Only first,church] [-Label NAME]` runs the Release game once with its window hidden (`--perf`) at three fixed views in A, in B and in a switch held part open (S) and writes the GPU time per pass, draws, triangles and GPU memory to `build/perf.log` (about 9 s a view; the screen and the focus stay free). A change of the renderer is judged by its numbers before and after; the frame rate in a window is the panel's.

## Tests

The logic tests need no window and no GPU; the shader maths runs on the CPU through `tests/hlsl_shim.h`.

| Command | Runs |
|---|---|
| `python tools/run_tests.py` | every test with g++ or clang++, on any system; `python tools/run_tests.py town` for one |
| `.\tests\run_tests.ps1` | the same tests with MSVC, from a plain PowerShell (it enters the Visual Studio environment itself); `-Only town` for one, `-Changed` for what the uncommitted changes can reach, `-Quiet` for one line per passing test |
| `python -m unittest discover -s tools/map/tests` | the Python tests of the map tool |
| `python -m unittest discover -s tools/skin/tests` | the Python tests of the character cooker and the retarget |
| `.\tools\check.ps1` | everything before a milestone: the town file, the tests, a full Debug and Release build, a scripted play of the game in a hidden window (about 30 s; the computer stays free), the map checks and a repository check. `-Quick` runs only what a change can reach |

`route` is the slowest test: a solver plays the island with the step, the jump, the clamber and the switch, and reports any way round an act.

## Keys

| Key | Action |
|---|---|
| W A S D, mouse | walk, turn the camera |
| Ctrl | walk or jog (press once to change; jog is the usual pace) |
| Shift | sprint |
| Space | jump |
| Tab | switch between A (the past) and B (the present), with the lantern in the hand or inside its circle and the feet on the ground (DESIGN 3.1) |
| E | use what the prompt names: open, push, take, give, read, carry or place (a big thing, in A, on a slot); else set the lantern down (in A) or take it up. With `[lantern] recall = true`, E also calls a lantern back from 8 m or more |
| J | notebook |
| M | map (Tab turns the other sheet up, E places a marker) |
| H | ask the lantern for help |
| R | back to the last place the body stood still on |
| Esc | free the mouse; a second Esc quits |
| L | debug: cycle the light (full, no shadow, no lamps, shadow only, lamps only, plain) |
| F / N | debug: fly / fly without collision (Space and E up, Q down) |
| Z / X | debug: wireframe / level of detail |
| F5 | reload `config/default.ini` |
| F9 | debug: rebuild every GPU object (with `--reset-key` or `[debug] device_reset_key = 1`) |

## Configuration

`config/default.ini` holds the tunable values (a few debug keys and `[ripple]` are read when present), with its unit and range in a comment beside it. It is read at start and on F5 (`[motion]`, `[player] skin` and `[render] batch_cell` at start only); a missing or bad value falls back to the default in code. After tuning, copy the numbers into the matching `*Settings.h` so the code default agrees. `[text] language` (ja or en) is read at start only, not on F5.

## Checked by eye

What the tests cannot see: played in Debug after a change that touches the row.

| No. | Area | Do | Expected |
|---|---|---|---|
| E-1 | First frame | start, look round, Tab | B on the pier: the heap across the quay, the mast of the Alba, the dark lighthouse; Tab ripples into the warm evening of A |
| E-6 | Lantern | in A put the lantern down near the pier end, walk back, Tab | in B the lost end of the pier stands inside a warm circle |
| E-9 | Q1 | in A take the crew list from the office desk, give it to the lock keeper, Tab | the gate opens in A; in B it is rusted open and the Alba is at her berth |
| E-21 | Light | press L six times | the title bar names each light view; plain shows the light without the style |
| E-22 | Shadows | walk the quay in A and B, turn slowly | long low shadows in A, short steep ones in B; no crawling or shimmer |
| E-37 | Rain | in B look at the sea, walk past walls, Tab | drops fixed in the world, dry under roofs and in the lantern circle, rain GPU time under 0.4 ms |
| E-38 | Body | walk, sprint, stop, jump, drop off a roof | weight without float; one jump height; a long fall costs a short recovery |
| E-39 | T2 crate | in A push the crate along the quay to the front of the landing, Tab, climb in B | the stone left by the crate is the step up to the office's upper door |
| E-40 | Clamber | walk into ledges and walls of several heights | ledges up to 2.0 m are climbed; walls of 2.6 m or more and the heap are not |
| E-42 | Notebook | read a mark, press J | the line is added under its question once; J or Esc closes |
| E-43 | Lantern and Tab | in A put the lantern down, Tab inside its circle, Tab back, walk 10 m away, Tab | inside the circle Tab works; away from it the ripple turns back and THE LANTERN IS BACK THERE shows; taken up, Tab works anywhere |
| E-44 | Big things | in A, with the lantern in the hand, E at a big thing; walk to an empty slot, E; Tab beside the lantern | the lantern is set down first, CARRY then PLACE shows; off a slot NO PLACE FOR IT HERE; Tab is refused while carrying (PUT IT DOWN FIRST); in B the thing stands, or is gone, as the ledger says |
| E-45 | P1 planks | in A lay the pale plank across the first two roofs, Tab at the lantern, go up the east shed in B; then the black one | the pale one leaves two stubs and the gap; the black one is walked to the net loft and the letter; Tab in a jump says FEET ON THE GROUND FIRST |
| E-46 | P2 olive | in A carry the pot from the shaded step to the sunny step by her door, Tab at the lantern, climb the tree in B | in the shade nothing grows; in the sun an olive with a limb and a crown; her line is read in the crown |
| E-47 | P3 box | in A carry his box from the table in the hut to the high shelf, Tab at the lantern, look in the hut in B | the tide line on the inner walls; on the table a stain; on the shelf the box, his diary read in it |
| E-48 | Japanese | play with `[text] language = ja`, then `en` | prompts, lines, the notebook and the map in Japanese, no box and no English left; with en the English capitals |
| E-49 | First minute | start the game and wait | in B on the pier the boatman's line shows, the notebook mark appears; past the heap the hut's east window is lit |
| E-50 | Looks | in A look at the crate by the office, the crew list on its desk, the last bollard of the pier; stand at each | a crate of planks and battens, a written list tied with string beside an ink pot, a post with pale cut letters; the prompt names each over its key |
| E-51 | Looks of all | walk the slice in A and B: the chalk drawings, the names in the crypt, the gold wheel, the stone block, the planks and the olive pot carried | each is drawn as what it is: chalk lines on the wall on the reader's side, a wheel upright with spokes, planks with grain; a carried big thing keeps its look in hand, in its slot and in B |

## The map tool

`python tools/dlmap.py COMMAND` from the project root. Its modules are in `tools/map/`. Exit code 0 when everything passed, 1 when a check failed.

| Command | Does |
|---|---|
| `build [--if-stale]` | writes `data/town.dlt` and reads it back by the rules of the game's parser; prints, by district, what moved since the build before |
| `moved` | lists what moved between the last two builds: each house, plant, find and prop added, removed or moved by 1 cm or more, and the 4 m cells drawn differently, by district (`tools/map/moved.py`, snapshots in `build/moved/`) |
| `check` | the checks of the plan (reach, joins, grades, sight lines, loops, dead ends), the lint, and that the town file matches the plan |
| `play` | builds the town if needed and starts the game on it |
| `shot [NAME]` | software-rendered pictures of the island from named places, into `build/dlmap/` (`shot list` names them) |
| `plan` | the net of ways in A and B as a picture |
| `numbers` | the measured sizes of the island and its net |
| `export-area NAME [X0 Y0 X1 Y1]` | the blockout of an area (the island's axes; an area of `spec.ART` knows its own box) as glTF, `build/art/NAME_blockout.glb`, to model the hand-made town over in Blender ([Architecture](ARCHITECTURE.md), Hand-made art) |

A day of map work: edit the plan (`tools/map/island/ways.py`, `spec.py`, `lots.py`, `parts/`), then `dlmap build` (its last line says what moved, and where), `dlmap check`, `dlmap shot firstB`, `dlmap play`, and run the `route` test before a push.

## Making a piece of the harbour

A hand-made building or prop, from nothing to the game. Each gate is the author's; nothing after a gate is made before it is passed.

| Step | Do | Gate |
|---|---|---|
| 1. Paper | its numbers in `spec.py` (one dict for the building); its solids in `island/solids/NAME.py` from the parts (`solids/parts.py`); the generator emits them as colliders | `dlmap check` and `route` green; the paper plan (`dlmap plan`) read |
| 2. Picture | a first pass of the look script, seen in the game: `.\tools\harbour.ps1 -Only NAME -Shots` (the bake, then `tools/shots.py`: the piece's views of `spec.ART` `views` in A and B on one sheet, `build/art/NAME/shots.jpg`) | the author likes it |
| 3. Art | `art/harbour/NAME.py` on the same parts (`art/harbour/parts.py`), both moments; look with `-Shots` | the author likes A and B |
| 4. Bake | `.\tools\harbour.ps1 -Only NAME`: the blockout again if the plan is newer, the bake, the town file, `dlmap check`, the tests `route,town,things,slice,firstminute` | all green |
| 5. In the game | `dlmap play` or `--start X Y Z YAW PITCH --layer A`; the cost with `.\tools\perf.ps1 -Only first` | the author has walked it |

The game draws only baked pieces, so `-Shots` bakes first (`git restore` the piece if it is not liked). `-Preview` exports without occlusion into `build/art/preview` in seconds: a check that the script runs, and what `same.py check build/art/preview` compares. `python tools/shots.py NAME --start X Y Z YAW [PITCH]` shoots one other view. `.\tools\harbour.ps1 -Checks` runs step 4 without Blender, after a change of the plan alone. `-Area market` (or any area of `spec.ART`) makes a piece of that area: `art/AREA/look.py` into `art/AREA_baked`; a new area starts with `.\tools\blender.ps1 -Area AREA -Preview -Out art/AREA_baked`, since the town, and so its blockout, needs a piece of every area. `tools/blender.ps1` clears hung background Blenders, times out and shows only the scripts' lines (the full log is `build/art/blender.log`).

Conventions of the Blender side are in [Conventions](CONVENTIONS.md), Hand-made art.
