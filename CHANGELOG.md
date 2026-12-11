# Changelog

What was made, by milestone, and the open problems. An entry is one line: what was made, its date and where it is described (a DESIGN section, a document, a file); why it was made is in that place and in the commit's body. Entries before 2026-12-08 were long and are kept whole in the history of this file (`git log -p CHANGELOG.md`).

## m2-layers (in progress, since 2026-11-17)

### Made

- **The switch and the lantern.** Two complete moments with a moment mask on every polygon; Tab with a ripple between two off-screen pictures; a refused switch into solids or water; the lantern's circle that keeps a sphere of A in B, for drawing and for collision.
- **The walking body.** Three balls against a triangle grid; step up of 0.45 m, the clamber onto ledges up to 2.0 m, coyote time and a jump buffer; the traveller, a VRoid character skinned on the GPU, moved by clips at three paces with states and foot IK.
- **Light and look.** Sun and moon shadows snapped to texels, 32 point lamps a frame, a hand-painted lighting style, a float picture graded in one last pass with bloom, lamp halos and glints on the water, rain in B placed in the world and sheltered by the moon's shadow map, a GPU timer.
- **The rules of the world.** Things that are opened, pushed, taken, given and read, with their trace in B; the ledger of twelve years as a table; the notebook; the embers and H as help; the map on two sheets of tracing paper; device-loss recovery.
- **The island.** One generator in Python (`tools/dlmap.py`): ground as a height field with terraces, ways drawn by hand, houses in lots, every district as floors at several heights (map v5), about 130 things to find. Questions 1 to 3 are built as acts in A, and the cellar of question 4.
- **Proof without a GPU.** 33 C++ logic tests and the Python tests of the map tool; a route solver that plays the island with two bodies at every stage; every stair walked by the real body; `tools/check.ps1` for tests, builds, a scripted play and a repository check.

- **The switch belongs to the lantern** (2026-12-06)
- **Big things and slots** (2026-12-06)
- **P1, the planks** (2026-12-06)
- **P2, the olive** (2026-12-06)
- **P3, the box above the tide line** (2026-12-06)
- **A face for Japanese** (2026-12-06, KI-40 in part)
- **Japanese text** (2026-12-06, closes KI-40)
- **Nothing hangs in the air: a rule of the plan** (2026-12-06, DESIGN 7.10)
- **What floated in the harbour** (2026-12-06)
- **Lamps, the crane and the crates of the quay** (2026-12-06)
- **Foam at the shore** (2026-12-06, DESIGN 6.6)
- **Built pieces of parapet** (2026-12-06)
- **Cheeks that follow the stair** (2026-12-06)
- **Nets that hang** (2026-12-06)
- **Dressed stone on the quay and the mole** (2026-12-06)
- **Boats with hulls** (2026-12-06)
- **Nothing floats on the mole** (2026-12-06)
- **The open sea behind the harbour** (2026-12-06, DESIGN 7)
- **The long swell of A, the calm of B** (2026-12-06, DESIGN 6.6, 6.5)
- **The town in the water** (2026-12-06, DESIGN 6.6)
- **Soft banks instead of balls** (2026-12-06, DESIGN 6.3)
- **The sea mirrors the sky** (2026-12-06, DESIGN 6.6)
- **Cumulus and the Milky Way** (2026-12-06, DESIGN 6.3)
- **Clouds and stars** (2026-12-06, DESIGN 6.3)
- **The look of the two moments** (2026-12-06, DESIGN 6.4, 6.11)
- **The figure at the pier end** (2026-12-06)
- **Looks of every thing** (2026-12-06)
- **Looks and names of things** (2026-12-06)
- **The first minute** (2026-12-06, DESIGN 10.6)
- **The lantern rule in the solver** (2026-12-06, closes KI-50)
- **Portofino, stylised** (2026-12-07, DESIGN 6.9, 6.12)
- **A hand-made near town** (2026-12-07, DESIGN 6.9, ARCHITECTURE, Hand-made art)
- **One basin: a shorter pier, a gangway to the mole** (2026-12-07)
- **The harbour office by hand** (2026-12-07, DESIGN 8.1)
- **The heap is the corner house's fall** (2026-12-07, DESIGN 7.12)
- **Piers beside the arches** (2026-12-07, DESIGN 6.12)
- **A quay level to its edge** (2026-12-07)
- **The grip** (2026-12-07, DESIGN 3.7 and 7.4)
- **T2 on a landing** (2026-12-07, DESIGN 8.1)
- **One shape for the office** (2026-12-07, ARCHITECTURE, Hand-made art)
- **A parts library for the hand-made fronts** (2026-12-07, ARCHITECTURE, Hand-made art)
- **One map per piece** (2026-12-07, ARCHITECTURE, Hand-made art)
- **A measure of the town's cost** (2026-12-07)
- **The town's batch in squares** (2026-12-07)
- **A budget for the occlusion map** (2026-12-07, ARCHITECTURE, Hand-made art)
- **No copy of the batch on the CPU** (2026-12-07)
- **The second street in A and B** (2026-12-07, ARCHITECTURE, Hand-made art)
- **The art along the quay row** (2026-12-07, ARCHITECTURE, Hand-made art)
- **Occlusion and own normals for the art** (2026-12-07, ARCHITECTURE, Hand-made art)
- **The slice's art in the game** (2026-12-07, ARCHITECTURE, Hand-made art)
- **The quay row over its lanes** (2026-12-07, DESIGN 6.12)
- **Ink on silhouettes, a paler wash** (2026-12-07, DESIGN 6.10, 6.12)
- **The style frame: the quay row of Procida** (2026-12-07, DESIGN 6.12)
- **One prototype: Procida** (2026-12-07, DESIGN 6.9, 6.12)
- **A pier of timber** (2026-12-07)
- **Tie beams for the nests** (2026-12-07)
- **Crates pushed by hand** (2026-12-08, DESIGN 3.6, 8.3)
- **The sea gate by hand** (2026-12-08, DESIGN 8.1, Q1)
- **The quay row aged in B, the sea stair's lamp dark** (2026-12-08, DESIGN 6.12)
- **A bake in seconds** (2026-12-08)
- **passage_w square to its arch** (2026-12-08)
- **A frame for comparing pictures: --shot and `same.py frame`** (2026-12-09, src/main.cpp, tools/same.py)
- **Models in one file per pass** (2026-12-10, ARCHITECTURE, src/render/ModelsInternal.h)
- **StateGuard puts back every slot the passes use** (2026-12-10, src/render/StateGuard.h)
- **F5 compiles the shaders again** (2026-12-10, src/render/ModelsShaders.cpp, src/render/Overlay.cpp)
- **Shader numbers of the style in [lighting]** (2026-12-10, config/default.ini, shaders/frame.hlsli)
- **sRGB colour textures with mips, read once each** (2026-12-10, ARCHITECTURE Materials, src/render/TextureCache.h)
- **Materials: base colour, cutout, two sides, and --material-test** (2026-12-10, ARCHITECTURE Materials, src/render/Material.h)
- **A cooker of skinned characters (.vrm, .glb) into the game's own file, and a test figure** (2026-12-10, tools/skin/cook.py)
- **Skin file reader and the pose on the CPU: joints into skinning matrices** (2026-12-10, src/render/SkinModel.h)
- **GPU skinning: a joint palette in a constant buffer, skinned shadows, and --skin-test** (2026-12-10, ARCHITECTURE Skinned characters, src/render/ModelsSkinned.cpp)
- **Character light: the town's stepped sun on the texture, a rim of its own, the face lit as a sphere** (2026-12-10, DESIGN 6.7, ARCHITECTURE Skinned characters, shaders/models.hlsl PSCharacter)
- **--skin-file: a cooked character stands at rest in the place of the test figure** (2026-12-10, ARCHITECTURE Skinned characters, src/main.cpp)
- **--player-skin: a cooked VRoid character is the traveller, in a base pose with the arms down, at the body's feet and heading** (2026-12-10, ARCHITECTURE Skinned characters, src/app/Gpu.cpp)
- **The traveller made in VRoid; motion as clips under layers of code** (2026-12-10, DESIGN 6.7)
- **Clips for the traveller: Mixamo idle, walk and run retargeted offline, slerped, blended by speed, the cycle moved by the metres walked** (2026-12-10, ARCHITECTURE Skinned characters, tools/skin/clips.py, src/render/SkinClip.h)
- **Three paces: walk (Ctrl turns it on and off), jog, sprint (Shift); an optional sprint clip** (2026-12-10, docs/BUILD.md Keys, src/scene/Player.h, src/render/SkinClip.h)
- **The sprint clip; each pace shows its own clip (the blend anchored at the paces); sprint 6.0 m/s** (2026-12-10, ARCHITECTURE Skinned characters, config/default.ini)
- **The traveller's states (ground, air, landing, clamber) cross-faded over the clips, and two-bone foot IK on steps** (2026-12-10, ARCHITECTURE Skinned characters, src/render/ClipStates.h, src/render/FootIk.h)
- **The cooked traveller is the default ([player] skin), the test figure stands in when it is missing; the figure built on the CPU removed** (2026-12-10, ARCHITECTURE Skinned characters, src/app/Gpu.cpp)
- **Character light fitted to the town: muted texture colour, the sky's colour in the shade, a soft terminator, lamps without rings on the body** (2026-12-10, DESIGN 6.7, ARCHITECTURE Skinned characters, [lighting] character_*)
- **A contact shadow under the traveller's feet** (2026-12-10, DESIGN 6.7, ARCHITECTURE Skinned characters, [lighting] character_contact_*)
- **The town without ink lines; the style aims at air, light and colour** (2026-12-10, DESIGN 6.10, 6.12, 14, [lines] amount)
- **A float picture graded in one last pass** (2026-12-10, ARCHITECTURE "The last pass", DESIGN 14)
- **Bloom** (2026-12-10, ARCHITECTURE "Bloom", `[bloom]`, DESIGN 6.10)
- **The lantern's light: halos as glow in the air, a breathing flame** (2026-12-10, ARCHITECTURE "Halos", DESIGN 6.7)
- **Glints and lamp streaks on the water, a low moon for the sea of B** (2026-12-11, ARCHITECTURE "Glow on the water", DESIGN 6.6)
- **Documents brought up to date; the look to be changed from the root, the camera to frame views, the traveller drawn toward anime** (2026-12-11, DESIGN 3.7, 6.7, 6.10, 12, 14)
- **Scene colour from a palette of each moment: light and materials from the key frame, one warm accent, the grade without hue** (2026-12-11, DESIGN 6.4, 6.9, 6.10, `tools/map/island/palette.py`, town file version 15)
- **The sky as the main light: the shade lit by the sky's zenith, a denser navy sky in B, a darker horizon in A, the grade's white tints removed** (2026-12-11, DESIGN 6.3, 6.10, `render/LightingSettings.h` `SkyLightOf`, town file version 16)
- **Small sharp lamp reflections: pools at the lamp's foot, narrow broken images on water and wet stone** (2026-12-11, DESIGN 6.6, 6.10, `[lighting] lamp_pool`, `wet_lamps`)
- **The value plan in the light: a darker near town, a thick haze of distance and a low moonlit mist over the harbour, a weaker lantern on near stone** (2026-12-11, DESIGN 6.3, 6.10, `[lighting] mist_from`, `mist_depth`, `mist_light_a/b`, palette `fog`, `mist`)
- **The camera's rules chosen on mock framings:** follow camera 4.0 m, 55 degrees, slightly down, rising when pulled in; framed shots at overlooks, the opening and landmarks, eased, the mouse hands back (2026-12-11, DESIGN 3.7)
- **The follow camera: 4.0 m, 55 degrees, the head under the centre by a lifted orbit centre, swung up and widened toward 70 where a wall pulls it in** (2026-12-11, DESIGN 3.7, `scene/FollowCamera.h`, `[camera]`)
- **The lock keeper's hut by hand: its solids from spec.HUT (a true hip roof, a bed and a stove, a window by the door toward the pier), lime wash on rubble, a lived-in room that keeps P3's tide line** (2026-12-11, DESIGN 8.1, `island/solids/hut.py`, `art/harbour/hut.py`)
- **Documents cut to the decisions: buildings as plain volumes after the key frame, one palette a moment for every district, pieces judged in the game's picture, the open points as an ordered list** (2026-12-11, DESIGN 3.7, 6.5, 6.7-6.10, 6.12, 12, 14)
- **Blender's copy of the game's light removed: materials are one unlit colour, a piece is judged by its game shots in A and B (`harbour.ps1 -Shots`, `tools/shots.py`, `spec.ART` views)** (2026-12-11, DESIGN 6.9, 14, docs/BUILD.md)
- **The lock keeper's hut simplified to plain volumes: a smooth hip roof of a middle value, a warm wall, windows with a sill and a casing, flat muted shutters, a plain plinth; its outside storm line the row's 1.25 m** (2026-12-11, DESIGN 6.12, 8.1, `art/harbour/hut.py`)
- **The harbour office simplified: a smooth roof, trim a step lighter than the wall, grey teal doors and shutters as the one contrast of hue (palette role trim); one storm line for the harbour** (2026-12-11, DESIGN 6.12, `art/harbour/office.py`, `palette.py` chroma_of, `spec.ART harbour storm`)
- **The quay row simplified (the row, the houses on the arches, the walked houses and the sheds): trim of the wall's tone, one band, smooth roofs, each house its own contrast of hue, plain awnings; the office's window shared through the kit** (2026-12-11, DESIGN 6.12, 8.1, `art/harbour/look.py`, `second.py`, `kit.py`)
- **The look's item 3 closed: the hut gets quiet trim of the wall's tone and a grey blue at its shutters and door; B keeps the general chroma cap for trim (0.05 and 0.08 tried, a few levels at most); the corner ruin's storm line is the harbour's** (2026-12-11, DESIGN 6.12, 8.1, 14, `art/harbour/hut.py`, `second.py`)
- **The storm's line of B on every standing front of the second street: the walked house and the first shed of both moments, the standing end of the second shed's ruin; the ruins' band 0.9 to 1.25 m over the quay as on the row** (2026-12-11, DESIGN 6.12, `art/harbour/second.py` storm_line)
- **The harbour slice step 1: P1's planks apart, T3's lost end as the ledger leaves it (tarred bents stand), T2's grip with larger rings and the crate's stone, the ending of Q1 (the turn to B, a framed shot from the town file, version 17, and his south windows lit)** (2026-12-11, DESIGN 8.1, 8.2, 3.7, 14, `scene/FramedShot.h`)

### Why

- An open island, not a road (2026-12-03): the first plans were a walled town with puzzles in series. An open island where every act is possible from the start makes knowledge the only key and exploration the game.
- Platforms and walls (map v5, 2026-12-04): the first blockout was corridors on a soft height field, walked through in half a minute. Heights that speak (step, ledge, wall) and roofs as a second street need floors and walls.
- Tests without a GPU: a single developer cannot play every corner after every change; a solver and the real body in tests catch what play would miss.

### Next

- [Design](docs/DESIGN.md) 12 and 14: the harbour slice first (the stations and the short ending of Q1, the people and their talk, the rooms of the rewards, the ground of the quay), then the rest of the look, the people, sounds, and an uncoached play of the slice.

### Risk

- The slice has been played only by the author; nobody has played it uncoached (DESIGN 10.6).
- The occlusion map grows by powers of two: about twelve more pieces the size of the quay row fit under its budget (`spec.ART_MAP`).

### Found on the way

- A check of the plan is not a check of the game: the plan held the logic of every way, yet 24 of 83 props floated or sank and four stairs stopped the real body. Tests that walk the real body on every stair (`tests/test_walk.cpp`) replaced trust in the plan.
- Two attempts to find floating pieces automatically (a ray down from each piece) gave thousands of false hits: a tower, a stair or a tunnel has nothing under it by design. Checks that hold what the code builds (a prop stands on a floor or hangs on a wall) replaced them.
- A slope measured per point of a way read 32 degrees at a bend that was really 50: points are closer together at a bend. Slopes are now measured on equal steps along the line.
- A lighthouse with a gallery hides its own lamp from the harbour below; the first-frame test aims at the shaft.
- A hash built from the sine of a large number differs between machines and with fused arithmetic, so the rain's hash is built from fractions instead.
- The route test was made three times faster (more than 8 minutes to about 3) by keeping the floors of each column, caching whether the body fits, and trying running jumps only where walking did not reach.

## m1-models (done, 2026-11-17)

- Made: a depth buffer, CPU meshes with a winding test, one shader and one light.
- Why: the smallest scene that proves the matrix, winding and depth conventions.

## m0-project-skeleton (done, 2026-11-10)

- Made: a hand-written Visual Studio 2026 project, log, assert and config with tests, a DPI-aware window, a D3D11 device with the debug layer, a flip-model swap chain with an sRGB view.
- Why: a base that builds the same way every time before any game code.

## Known issues

| ID | Symptom | Plan |
|---|---|---|
| KI-29 | The feel of the body and the figure are tuned from the author's play only. | Tune `[player]` after an uncoached play (E-38 in [Build](docs/BUILD.md)). |
| KI-23 | The rain's last pass (sea, rills) has not been judged by eye since B became the clear night after the rain. | Play E-37 and tune `[rain]`. |
| KI-17 | Shadows, lamps, the first frame and the map are tuned from the author's play only. | Play E-1, E-21, E-22 in an uncoached play and tune `[lighting]`. |
| KI-19 | B is written by hand in the town file instead of computed by the ledger. | Big things on slots now follow the ledger (`Carry`); the lost end of the pier (T3) is drawn by the stuff of its parts and held to the ledger by a test of the map tool; the other props and things of B are still written by hand. Move them where a puzzle needs it. |
| KI-30 | The walker of `tests/test_town.cpp` hops once where a ground facet is too steep to walk. | Remove the hop when the ground there is rebuilt. |
| KI-43 | Tiled roofs can be stood on; the design says the body slides off. | A slide that reads the polygon's kind, with a test. |
| KI-45 | The map has no ring for places a clue speaks of. | Draw a ring once the clue is read, with a test in `tests/test_map.cpp`. |
| KI-47 | The ground is about 75,000 triangles; each moment's batch about 130,000. | Merge nearly flat cells away from the ways; read the GPU time at the quay. |
| KI-49 | In A at the stall stair portal, Tab can put the body inside the fill of B: `PushOut` only moves a ball out of a surface it touches. | A test for a point inside a closed solid in the layer guard. |
| KI-10 | A fall returns to the last place stood still, which may be just before a jump that keeps failing. | Decide from play. |
| KI-08 | `build.yml` (MSVC) has not run on a hosted runner. | Run it once on the release revision, then add a badge. |
| KI-07 | Most logic tests build without `/WX`. | Turn it on test by test. |
| KI-01 | Shaders are compiled at run time. | Precompile for the release build. |
