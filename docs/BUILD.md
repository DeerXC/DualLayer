# Build

How to build, run and test the game, and the map tool that writes its island.

## Requirements

| Item | Version |
|---|---|
| Visual Studio 2026 | 18.12 or later (Community is enough), workload Desktop development with C++, toolset v145 |
| Windows SDK | 10.0.26100.0 (pinned by the project) |
| Graphics Tools | Windows optional feature, for the D3D11 debug layer of the Debug build; without it the game runs and the log says so |
| Python 3.11 or later | the map tool, the sounds, the characters and the checks: `python -m pip install -r tools/map/requirements.txt` |
| Blender 5.3 | only to change hand-made art: `$env:BLENDER`, else `D:\tools\blender-5.3.0-windows-x64\blender.exe`, always run through `tools/blender.ps1` |

## Build and run

1. Once after a clone: `python tools/dlmap.py build`. It writes `data/town.dlt`, the island of the game (about 5 s). The file is built and kept out of git; without it the game says so and stops.
   The sounds: `python tools/sound/make.py --if-missing` computes the WAV files of `data/sounds/` that are not there or are older than their numbers and recipes (about four minutes for all, with the packages of the map tool). They are kept out of git; without them the game runs, says which are missing in the log and is silent in their place. After a change of `tools/sound/sounds.toml`: `make.py NAME`. Those cut from recordings (`data/recorded`) are in git; only a change of `tools/sound/recorded.toml` needs the recordings (`third_party/recordings/SOURCE.txt`) and `python tools/sound/cut.py FOLDER`.
2. Open `DualLayer.slnx`, choose `Debug | x64`, press F5. Click into the window for mouse look. A start without options opens the title; `--moment evening` starts on the quay in the evening. The first start compiles every shader (about 20 s) and keeps them in `build/shadercache`; later starts load them. The folder may be deleted at any time.
3. `build\x64\<Config>\DualLayer.exe` also runs on its own: a post-build step copies `shaders\`, the SMAA shader, `config\` and, once `data\town.dlt` is built, `data\` next to it.
4. Only after changing hand-made art: see "Making a piece of the harbour" below. The pieces and their maps are committed, so building the town needs no Blender.
5. The traveller (optional; without it a test figure stands in, `data/test/figure.dls`). None of these files is committed.
   - Save the VRoid character in the repository root twice: `player.vrm` with the legwear as it is, `player_leg.vrm` with the socks hidden (bare legs, the export the game is cooked from).
   - `python tools/skin/cook.py player_leg.vrm build/skin/player.dls`, with `--tights build/skin/tights.png --tuck Bottoms --skirt --camera --look data/character/nagi.toml` for Nagi (the tights, the body drawn in under the skirt, the pleated skirt, the camera on its strap, her colours; ARCHITECTURE Skinned characters): the mask is made once by `python tools/skin/tights.py LEGWEAR.png BARE.png build/skin/tights.png` from the body texture (`N00_000_00_Body_00_SKIN`) of the two exports, `player.vrm`'s and `player_leg.vrm`'s.
     The legwear's colour is read as the most common changed colour, or given by `--colour R,G,B` (DESIGN 6.7)
   - `python tools/skin/keyed.py build/skin/player.dls data/motion/player.toml build/skin/player.dla` cooks her motion from its keys (under a minute: the weight of every motion is solved, in six processes); again after every change of the keys or of the character. Then `python tools/skin/review.py` plays the motion scenes with the Release exe and measures them against `data/motion/standard.toml` (DESIGN 6.7), and `--film OUT.gif --beside OLD.dls` films two versions beside each other.
   - The student on trial (DESIGN 6.7), her file with `[wear]` in the look: `jacket_cut.py -- VOLUME.glb build/skin/pieces.blend`, then `jacket_fit.py -- FIGURE.glb build/skin/pieces.blend build/skin/student_wear.npz`, both run by Blender (`tools/blender.ps1 -Script`); `cook.py FIGURE.glb build/skin/student.dls --tights build/skin/student_tights.png --camera --look data/character/nagi_student.toml`; her motion and the embrace by `keyed.py` as above, with `student` in place of `player`. The game shows her with `--player-skin build/skin/student.dls`.
   - Sora: `python tools/skin/cook.py SORA.vrm build/skin/sora.dls --skirt --look data/character/sora.toml`; her motion, standing and walking, is `data/motion/sora.toml`, cooked by `keyed.py` in the same way.
   - The others: `python tools/skin/cook.py NAME.vrm build/cast/NAME.dls --look data/character/NAME.toml` for teru, kochi, gou, suzu and crowd_a to crowd_d, each from a VRoid file of its own; then `python tools/skin/keyed.py build/cast/NAME.dls data/motion/NAME.toml build/cast/NAME.dla --also data/motion/player.toml walk,idle_l`. The crowd keys a stand of its own and takes its talk from others, by a second `--also data/motion/OTHER.toml talk`: a and c from suzu.toml, b from gou.toml, d from teru.toml. The captain is cooked from crowd_d's file with `--scale 1.08 --look data/character/captain.toml`, the files of gou and kochi beside it, and talks as gou. So are crowd_e to crowd_l: the file and the scale stand at the head of each `data/character/crowd_*.toml`; e, g and k talk as suzu, f, h and l as gou, i and j as teru. A look with a `[kin]` (a face mixed out of others) or a `[hair]` (the hair of another file) needs the files it names beside the VRoid file that is cooked: teru_v2 for teru, crowd_l2 for gou.
   - Suzu's stage dress: `python tools/skin/cook.py suzu.vrm build/cast/suzu_stage.dls --skirt --look data/character/suzu_stage.toml`, the files of crowd_a, crowd_h and crowd_k beside hers; then `python tools/skin/keyed.py build/cast/suzu_stage.dls data/motion/suzu_stage.toml build/cast/suzu_stage.dla --also data/motion/player.toml idle_l`. Her portraits in it: `python tools/skin/portraits.py suzu build/cast/suzu_stage.dls --out data/portraits/suzu_stage`. Without the files she wears the day's clothes everywhere.
   - The six put together from files that exist: `python tools/skin/person.py sawa masu hira haze ayu tobi --files FOLDER_OF_THE_VRM` writes `build/cast/NAME.dls`, its pictures and `NAME.dla`, about a minute each. The looks name the files and whose motions they have.
   - The embrace of the finale: `keyed.py build/skin/player.dls data/motion/embrace_nagi.toml build/skin/player_scenes.dla`, and for Sora `sora.dls`, `embrace_sora.toml`, `sora_scenes.dla`. Without the two files the sisters only stand.
6. A refactor that should change no output: `python tools/same.py save` before it, `python tools/same.py check` after (the town file byte for byte, each piece's art triangle for triangle, its maps and the marks of its plants).
7. A change of the renderer that should draw the same: `python tools/same.py frame save` before it, `frame check` after (the Release exe draws three views, from the pier, the lighthouse and the church, in the evening and in the storm night, compared pixel for pixel).

The options of the game, all optional:

| Option | Does |
|---|---|
| `--adapter N` | picks the N-th GPU listed in `logs/dual.log` |
| `--start X Y Z YAW [PITCH]` | starts with the feet at X Y Z (the game's axes, y up), turned YAW and PITCH (radians; left out, `[camera] pitch`): to look at a place, as the pictures shown for a gate are taken |
| `--moment evening\|noon\|night` | the moment of a developer view: the evening (also without the option), noon, or the storm night, which ripples in from the evening at the start |
| `--title` | the game from its title. A shown run with no option that places the start is one without it; a played run (`--play`) is one only with this option or the next |
| `--story` | past the title: the save goes on, or a new game starts at night on the lighthouse gallery (`[story] start`), with the key lessons and the save; with `--start` it begins there |
| `--save FILE` | the story's save in place of `%LOCALAPPDATA%\DualLayer\save.txt`; a played run reads and writes one only with it |
| `--light noon\|evening\|night\|clear` | draws every picture in that set of light (`[light.NAME]` of the config, `src/render/LightingSet.h`), whatever the moment: a developer view of the four lightings; with `--shot` too (a line of `--shots` or `--perf` names a scenery, which has its own light) |
| `--lights-out N` | the clear night with the lights of the island N of the way out, 0 .. 1 (`src/render/IslandLights.h`); in the list of `--shots` and in `tools/views.py` the lighting `clear=0.5`; `clear=1+0.6`: and the sail of the festival's stage up, lit by 0.6 |
| `--size WxH` | makes the window's client W by H pixels in place of `[window] width` and `height` |
| `--done NAME` | starts with that thing done, as by her hand before the storm |
| `--shot FILE [N]` | writes frame N (120) to FILE and quits, without showing the window |
| `--shots LIST` | writes the shots of a list file in one run, without showing the window (the lines at the top of `src/app/CommandLine.h`): each line names a scenery (noon, evening, night, clear, calm) with its own props and light, or `FROM>TO`, the ripple between two held part open |
| `--perf LIST OUT` | measures the views of a list file in one run, without showing the window (`tools/perf.ps1`) |
| `--play SCRIPT OUT` | plays the game hidden in fixed steps from a script of keys, resizes and reports (`src/app/Script.h`) and writes each report of the state to OUT: the game check of `tools/check.ps1` |
| `--from-eye` | with `--shot` or `--shots`: from her eye through the viewfinder's lens, no figure and no overlay |
| `--player-skin FILE` | makes a cooked character the traveller in place of `[player] skin`; `--no-outline` for anybody but Nagi |
| `--skin-test` | stands the skinned test figure beside the start; `--skin-file FILE` stands a cooked character in its place |
| `--skin-face NAME` | with `--skin-test`: the figure shows the expression NAME; the committed test figure has `surprised` and `nose`, a cooked character of `--skin-file` has VRoid's (`blink`, `happy` and the others) |
| `--skin-prop JOINT` | with `--skin-test`: the figure holds a test box under the joint JOINT (a VRM humanoid name such as `rightHand`, which a cooked character of `--skin-file` has and the committed test figure has not) |
| `--photo-test` | makes the photos' textures on a device of its own, grades two plain pictures and reads them back; quits with 0 when they look as `shaders/photo.hlsli` says |
| `--overlay-test` | draws a page of the overlay with pictures (`data/test/`, one missing) on a device of its own and again on a second, reads it back and writes `logs/overlay_test.png`; quits with 0 when the colours, the order and the plain card are right |
| `--sound-test` | runs every voice of `data/sounds.tsv` for 1.5 s (half a second a moment) with the master at 0 (silent) and quits with 0 when each played and the engine was not lost |
| `--crash-test` | writes to address 0 at once: the report of a crash must follow, a stack in `logs/dual.log` and `logs/crash_PID.dmp` (the game check of `tools/check.ps1`) |
| `--material-test` | puts a checker cube and a cut-out leaf ahead of the start |
| `--log FILE` | writes the log to FILE in place of `logs/dual.log`, so that two runs beside each other keep a log each |
| `--reset-key` | lets F9 make every GPU object again, as after a lost device (the game check of `tools/check.ps1` presses it) |

Pictures: `python tools/views.py "olive noon,evening 39 12.4 5.6 0.95 0" "pier clear" --out build/art/round` draws any number of views, `NAME LIGHTS [X Y Z YAW [PITCH]]` each, in one run of the Release game (`--shots`), or those of a file with `"@FILE"`; 12 pictures of 1920x1080 take about 24 s, where a run of `--shot` for each takes 35 s.
`python tools/walk.py NAME [--every 15]` draws every way of the island, a picture each 15 m in the evening and in the storm night, as sheets in `build/art/refit/walk_NAME`: what stands where it could not is found there (DESIGN 7.10).

Cost: `.\tools\perf.ps1 [-Build] [-Only first,church] [-Label NAME]` runs the Release game with its window hidden (`--perf`) at 1920x1080 (`--size`), at five fixed views in each of the four lightings and in the step into a photo (a switch held part open), or with `-Pairs` in the ripple from each state to each other one, and writes the GPU time per pass, draws, triangles and GPU memory to `build/perf.log` (about 9 s a view; the screen and focus stay free).
Each GPU time is said within the budget of [Design](DESIGN.md) 11 or over it, and a last line sums them up; a time over the budget does not fail the run. A view that was measured beside another program at work on the GPU is said to be disturbed, with the name of the program: it is measured again when the GPU is free.

A change of the renderer is judged by its numbers before and after; the frame rate in a window is the panel's.

## Tests

The logic tests need no window and no GPU; the shader maths runs on the CPU through `tests/hlsl_shim.h`.

| Command | Runs |
|---|---|
| `python tools/run_tests.py` | every test with g++ or clang++, on any system; `python tools/run_tests.py town` for one |
| `.\tests\run_tests.ps1` | the same tests with MSVC, from a plain PowerShell (it enters the Visual Studio environment itself); `-Only town` for one, `-Changed` for what the uncommitted changes can reach, `-Quiet` for one line per passing test, `-BuildOnly` to build and not run, `-Built` to run what was built. A test that takes no processor time for 60 s is stopped as failed, one still at work after 15 minutes as too slow |
| `python -m unittest discover -s tools/map/tests` | the Python tests of the map tool; the town file must be built (`python tools/dlmap.py build`) |
| `python -m unittest discover -s tools/tests` | the Python tests of the tools; for the check, faults made on purpose (a key taken out, a hang, an error of the debug layer), with a stand-in for the game |
| `python -m unittest discover -s tools/skin/tests` | the Python tests of the character cooker and the retarget |
| `.\tools\check.ps1` | everything before a milestone, as the steps of `tools/check.py`: the town file, the tests, a full Debug and Release build, the game played in a hidden window (the computer stays free), the map checks, the Python tests and a repository check. A step whose files have not changed since it passed is skipped, at a milestone too; `-Again` runs all of them, and is needed after an update of Visual Studio or of the graphics driver. The Debug build plays a short run and goes into a photo and back, for the debug layer and the asserts; the Release build walks the whole story once. A line comes as each step ends, then a table with the seconds of each, when it ran and the memory it held |
| `.\tools\check.ps1 -Quick` | only what a change can reach: the tests that see it, and the game when the code, the shaders, the config, the data, the map, its art or the scripts of the played runs changed |
| `.\tools\check.ps1 -Since origin/main` | the full check without the story's walk when no file changed since then can reach it |
| `.\tools\check.ps1 -Only aerial` | one part of the story with the exe that is there; `-Only "map test"` the steps whose names begin so. `-Commit` does not go with it |
| `python tools/playthrough.py` | the story's walk of the full check: the whole game in one run on a save of its own, from a new game to the title after the ending, and the menus in a second one. Each part of `tests/play_*.txt` has its marks in the save, the log and the reports. A line that has begun must have stood on the screen, and every line of a result must have done so in one of the runs. When a part fails, those after it are played again alone, so that one fault is told once; `--only stair` plays one part alone. `--pictures 180` lays sheets out in `build/check/playthrough` for a look with fresh eyes |
| `python tools/film.py` | a film of the game made by the game: the clips of `tools/film/cut.txt` played without a window and written as `build/film/film.mp4` (Blender encodes it); names of clips after it play only those again, `--cut` cuts and encodes the frames that are there, `--sheet` lays out a picture a second |
| `.\tools\package.ps1` | the game as a folder that starts on another computer without the repository (`build/package/DualLayer`, about 300 MB with all the people cooked), played once from another folder; `-Zip` for the archive, `-SkipBuild` for the Release exe as it is, `-Name new` for a folder of its own beside the one before |

`route` is the slowest test ([Architecture](ARCHITECTURE.md), Tests).

A step of the check ends in one of six ways, and the check passes when none is among the middle three:

| Result | Meaning |
|---|---|
| OK, WARN | every mark is there; or only one that warns is missing, or a file that the step reads was saved while it ran (`-Commit` refuses then, and a build has failed) |
| FAILED | a mark is missing, or the program stood still: no frame of the game, or neither output nor processor time, for 2 minutes (10 for the map checks and the Python tests of the characters, which may stand behind many compilers; 6 for the story's walk, which watches its own runs) |
| TOO SLOW | the program was still at work at its limit, so nothing is known |
| NOT RUN | what it needs did not pass or is not there |
| SKIPPED | an option left it out, or nothing that it reads has changed since it passed (a hash of the contents, kept in `build/check/green.json`; `-Again` skips nothing) |

What a step printed, its log and its reports stay in `build/check/NAME` until it runs again.

## Keys

| Key | Action |
|---|---|
| W A S D | walk |
| mouse, arrow keys | turn the camera |
| wheel | the camera nearer or farther (`[camera] near_distance` to `far_distance`) |
| Ctrl | walk or jog (press once to change; jog is the usual pace) |
| Shift | sprint |
| E | use what the prompt names (open, grab, take, give, read, untie, tie, hang up, talk, knock, go up and others); held, it winds the clockwork |
| right button (held) | raise the camera to the eye; in a menu, the notebook and with the photos in the hand: one step back |
| left button | the shutter: into a photo when it lines up with the world and the frame is warm; the camera down, a line that waits goes on (Space too) |
| Tab (held 1 s) | from a photo's moment back to the night |
| Q | the notebook at the page last read: A and D turn the pages, a click picks a tab or turns a photo over. In a talk: the photos in her hand; A and D or the wheel choose, Space turns one over, E shows it |
| M | the notebook's map: E places a marker, T picks its next shape, + and - or the wheel zoom, C or R bring the view back to the body, a held left button or the arrow keys move the view |
| R | back to the last way the body stood still on |
| Esc | the pause: resume, settings, back to the title, quit (arrows or W A S D, E or Enter, the mouse; a held arrow, a dragged bar and the wheel move a setting). Another window in front pauses too. In a developer view (`--start`, `--moment`): free the mouse; a second Esc quits |
| L | debug, outside the story: cycle the light (full, no shadow, no lamps, shadow only, lamps only, plain) |
| F / N | debug, outside the story: fly / fly without collision (Space and E up, Q down) |
| Z / X | debug, outside the story: wireframe / level of detail |
| F8 | debug, outside the story: a ripple from the evening to the storm night, or back |
| F5 | reload `config/default.ini` and read the shaders again, compiling those that changed (a shader that does not compile keeps the old one) |
| F9 | debug: rebuild every GPU object (with `--reset-key` or `[debug] device_reset_key = 1`) |

## Configuration

`config/default.ini` holds the tunable values, each with its unit and range in a comment beside it.
It is read at start and again on F5, except `[motion]` (but for `turn_rate_max` and `turn_rise_seconds`), `[window]`, `[player] skin`, `[render]` (but for `vsync`), `[models]`, `[story]`, `[sound] test_tones` and `[text] language` (ja or en), which are read at start only.
The light of each moment is one of its four sections `[light.noon]`, `[light.evening]`, `[light.night]` and `[light.clear]` (DESIGN 6.4); F5 reloads them with the rest, so a set is tuned by eye in the running game.

A missing or bad value falls back to the default in code. After tuning, copy the numbers into the matching `*Settings.h` so the code default agrees.

## Checked by eye

What the tests cannot see: played in Debug after a change that touches the row.
The rows are developer views, started with `--moment evening` (the evening) unless a row names another start; a start without options opens the title, and the story has no L key.

| No. | Area | Do | Expected |
|---|---|---|---|
| E-1 | First frame | start with `--moment evening`, look round; then with `--moment night` | the pier in the warm evening; with `--moment night` the ripple ends on the same island in the storm night: dark, with fog and rain |
| E-21 | Light | press L six times | the title bar names each light view; plain shows the light without the style |
| E-22 | Shadows | walk the quay in the evening, and in the storm night with `--moment night`, turn slowly | long low shadows in the evening, short steep ones at night; no crawling or shimmer |
| E-37 | Rain | with `--moment night` look at the sea, walk past walls | drops fixed in the world, dry under roofs, rain GPU time under 0.4 ms |
| E-38 | Body | walk, sprint, stop, run off a low wall and off a roof | weight without float; a long fall costs a short recovery |
| E-39 | Push | in the evening grip the crate of apples on the landing of the stall stair with E and push it in under the lintel | the hands stay on it as it slides; it settles under the lintel |
| E-42 | Notebook | with `--story`, once the photo N1 was entered: press Q, turn with A and D, click the tabs and a photo, press M | the list, the album with N1's picture, what she knows, the map; a photo shows its back; Q or Esc closes |
| E-48 | Japanese | play with `[text] language = ja`, then `en` | prompts, lines, the notebook and the map in Japanese, no box and no English left; with en the English capitals |
| E-49 | First minute | start with `--moment evening` and wait | no line shows and the corner is empty |
| E-51 | Looks of all | walk the quay and the market in the evening, and in the storm night with `--moment night`: the tablet by the hall's arch, the stone block | each is drawn as what it is: the tablet on the wall on the reader's side |

## The map tool

`python tools/dlmap.py COMMAND` from the project root. Its modules are in `tools/map/`. Exit code 0 when everything passed, 1 when a check failed, 2 when the command is wrong.

| Command | Does |
|---|---|
| `build [--if-stale] [--out FILE]` | writes `data/town.dlt` (or FILE) and reads it back by the rules of the game's parser; prints, by district, what moved since the build before |
| `moved` | lists what moved between the last two builds: each house, plant, find and prop added, removed or moved by 1 cm or more, and the 4 m cells drawn differently, by district (`tools/map/moved.py`, snapshots in `build/moved/`) |
| `check` | the checks of the plan (reach, joins, grades, sight lines, loops, dead ends), the lint, that the town file matches the plan, and the audit of `sense`; `check files`, `island`, `plan` or `sense` for one of them |
| `sense` | the audit of sense on the built town file: what stands on nothing, hangs on nothing or is no stair |
| `clash` | the audit of clashes on the built town file: what runs through a wall, a rock or the ground, and which windows look into one |
| `lint` | the code of the map tool that nothing reads |
| `play [--rebuild] [--exe EXE]` | builds the town if needed and starts the game on it (the Release exe, else the Debug one) |
| `shot [NAME ...] [--large]` | software-rendered pictures of the island from named places, into `build/dlmap/` (`shot list` names them; 800 x 450, or 1600 x 900 supersampled with `--large`) |
| `clean` | forgets the pictures and the island kept in `build/dlmap/` |
| `plan` | the net of ways as a picture, the closed ways faint |
| `numbers` | the measured sizes of the island and its net |
| `export-area NAME [X0 Y0 X1 Y1] [--out FILE]` | the blockout of an area (the island's axes; an area of `spec.ART` knows its own box) as glTF, `build/art/NAME_blockout.glb`, to model the hand-made town over in Blender ([Architecture](ARCHITECTURE.md), Hand-made art) |

A day of map work: edit the plan (`tools/map/island/ways.py`, `spec.py`, `lots.py`, `parts/`), then `dlmap build` (its last line says what moved, and where), `dlmap check`, `dlmap shot firstB`, `dlmap play`, and run the `route` test before a push.

## Making a piece of the harbour

A hand-made building or prop, from nothing to the game. Each gate is the author's; nothing after a gate is made before it is passed.

| Step | Do | Gate |
|---|---|---|
| 1. Paper | its numbers in `spec.py` (one dict for the building); its solids in `island/solids/NAME.py` from the parts (`solids/parts.py`); the generator emits them as colliders | `dlmap check` and `route` green; the paper plan (`dlmap plan`) read |
| 2. Picture | a first pass of the look script, seen in the game: `.\tools\harbour.ps1 -Only NAME -Shots` (the bake, then `tools/shots.py`: the piece's views of `spec.ART` `views` in the evening and in the storm night on one sheet, `build/art/NAME/shots.jpg`) | the author likes it |
| 3. Art | `art/harbour/NAME.py` on the same parts (`art/harbour/parts.py`); look with `-Shots` | the author likes both |
| 4. Bake | `.\tools\harbour.ps1 -Only NAME`: the blockout again if the plan is newer, the bake, the town file, `dlmap check`, the tests `route,town,things,slice,firstminute` | all green |
| 5. In the game | `dlmap play` or `--start X Y Z YAW PITCH --moment evening`; the cost with `.\tools\perf.ps1 -Only first` | the author has walked it |

The game draws only baked pieces, so `-Shots` bakes first (`git restore` the piece if it is not liked). The other switches and tools of this work:

- `-Preview` exports without occlusion into `build/art/preview` in seconds: a check that the script runs, and what `same.py check build/art/preview` compares.
- `python tools/shots.py NAME --start X Y Z YAW [PITCH]` shoots one other view.
- `.\tools\harbour.ps1 -Checks` runs step 4 without Blender, after a change of the plan alone.
- `-Area market` (or any area of `spec.ART`) makes a piece of that area: `art/AREA/look.py` into `art/AREA_baked`. A new area starts with `.\tools\blender.ps1 -Area AREA -Preview -Out art/AREA_baked`, since the town, and so its blockout, needs a piece of every area.
- A house of a court (`-Area courts -Only NAME`): its numbers are the row of its tag in `tools/map/island/directions.py`, its drawing the module of its court in `art/courts/`. The rules are DESIGN 6.12. After a bake `dlmap build` writes the panes of its windows anew (`data/doors.tsv`).
- After a change of the plan's ground in the market, its pieces `ground` and `rock` are baked together (`-Area market -Only ground,rock`): one without the other leaves a hole where they meet.
- The rock (DESIGN 7.13): `python art/rock/make.py` shapes and bakes it, then `dlmap build`. Run it after a change of the ground, a way, a house or a wall beside the rock; only the tiles whose ground changed are shaped again (about half a minute each), the joining, thinning and baking take some ten minutes. The numbers of the plan are `land.ROCK`.
- The plants (DESIGN 6.13): `python art/plants/leaves.py` draws the leaf picture, `.\tools\blender.ps1 -Script art\plants\look.py` models the prototypes, then `dlmap build`. Where they grow and how many, and the pots and planters of the squares: `PLANTS` in `tools/map/island/land.py`; the flowers and climbers and those placed by hand: `FLOWERS` there. A pot, a box or a wall of the art asks for its plant with `Builder.plant` (`art/harbour/kit.py`), so after a change of it the piece is baked again. The grass has no art: `GRASS` in the same file, then `dlmap build`.
- `tools/blender.ps1` clears the background Blenders that an earlier run of this copy of the repository left hanging, times out and shows only the scripts' lines (the full log is `build/art/blender.log`).

Conventions of the Blender side are in [Conventions](CONVENTIONS.md), Hand-made art.
