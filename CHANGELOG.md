# Changelog

Each entry says what was made, what was found on the way and what is not done. The daily entries before 2026-11-27 are condensed
into entries of a milestone's size; the full text of each is in the git history of this file.

## m2-layers (in progress)

### 2026-11-28: look development, S1 to S3: ink lines, far colours, low sun, a very bright light

- Added (engine): the ink lines. `shaders/lines.hlsl` is one full-screen pass over the depth of each finished picture (the screen and the two pictures of the ripple), blended with ONE, INV_SRC_ALPHA so that no copy of the picture is needed. The maths is in `lines.hlsli` (the outline as a ridge of 1 / z on the near side only, the inner edge as the turn between the four triangles at a pixel, from 30 degrees) and the numbers in `[lines]` (`LineSettings.h`). The depth buffers are typeless and readable. A pass that cannot be made is not an error: the log says `the ink lines are off`.
- Changed (look): the sun falls in three hard tones (`ToonRampEdge`, `toon_edge`). The sun of A is 14 degrees over the horizon (24 before; `A_SUN_ELEVATION` in `tools/layout/city_model.py`, export again; `check()` fails when flat ground leaves the middle tone of the sun). The far haze leans to a hue and keeps its brightness (`StyleHaze`), the far distance of A has more fog (`far_fog`), and the sky and the reflection of the sky in the water lean the same way (`StyleSky`, `StyleWaterSky`). The shade of A is darker (`ambient_a` 0.85, not below 0.8) and its lamps stronger (`lamps_a` 0.75). A light far over the knee of the soft shoulder goes toward grey (`highlight`: A 0.7, B 0.3). B: `sun_b` 0.70, `ambient_b` 1.2, contrast 1.06.
- Found: the first overview of A was one orange family (98% of the coloured pixels red-orange or orange-yellow, 0.1% cool; the cool shadow that the test computed was covered by fog and grade). A band of orange sky lay over a lavender far land because the sky did not take the haze, and the sea near the quay reflected the orange horizon of the model. The pool of light of the lantern on the paving was one flat orange: the soft shoulder bends the brightest channel and keeps the hue, so every light from 1.3 to 3.2 came out at 246 to 253 of 255 in red (a first `lamps_a` of 0.9 made it worse). Every title bar shows 5.6 ms because the frame rate is capped at about 180.
- Seen: after the steps the top of the overview of A has 0.3% orange sky (61.5% before), the far land is pale lavender, the sea meets the sky, the shadows are long, the lamps stand out, and the pool of the lantern is pale amber with an orange edge. The dashes along the streets are decals of the model, not lines.
- Changed (design): the lantern stays and is made visible in the dusk, and A is not made a sunless blue hour (`docs/DESIGN.md` 6.10, 3.2, 6.11).
- Tests: `tests/test_style.cpp` runs the shader maths as C++ and holds the numbers of the look against the model (`TestLook`); the lines are cast into a depth buffer that the test makes, and the pass is written again in C++ (`PassCoverage`). The copy of the sun of A in the test was once left at the old direction without a failure; the test now reads `A_SUN_ELEVATION` from the model and fails when they differ.
- Not done: A cooler by its numbers; the lantern in the hand in A; the plain view compared; the cost of the passes read (KI-21).

### 2026-11-30: S4a, the kit and the sea front, in the model

- Seen: the quay as the model draws it, from the first frame and from the sea (`tools/layout/quay_preview.py`): a stone slab 7.5 m high with a gate in it, two tower blocks, a customs house in one plane with the wall behind it, and two timber work bays in front of the doors. It is the plain-blocks look that the play-test of 2026-11-28 named.
- Added (tools): the kit in `architecture.py`: `KIT` (16 parts, 20 states, each with a tier and what it writes in A and in B), `part()` (counts the polygons of a part by moment into `PART_LOG`, with the area of what only A or only B has), `tilt_beam`, and the parts `crown` (a roof over a front: whole, broken, gone), `balcony_part`, `awning_part`, `hoist`, `tide_line`, `vine`, `plaster_loss`, `breach`, `shutters`, `pot`, `lamp`, `bunting`, `washing`, `heap`, `crack`, `bollard`. `quay.py` dresses the sea wall, the gate and the customs house with them and `quay_preview.py` draws the pairs; `docs/images/quay/` has 14 pictures. `quay.build(POLYS)` is a function of the list of polygons, ready to be called by the model.
- Added (checks): `architecture_check.py` builds every state of every part (692 checks; 198 are new) and `quay_check.py` builds the sea front on a stand-in for the wall (205 checks, about 5 s). They hold: every state is what the table says in A and in B and within its budget; a decal lies between 4 mm and 45 cm in front of its wall; no upward face of a solid between 1.2 m and 3.0 m in front of a wall; the faces that replace the front of a panel lie in its plane, cover its area and tile its height in both moments; the work bays go and no wall face goes with them; nothing solid beyond z -69.5 or within 1.5 m of the stair to the gate; every point that the sample adds is under the lines of sight to the lamps of the mast; the fronts are marked by wear in B over 12% of their surface at least (22% built), three kinds of roof in B, four heaps. Sixteen broken copies of the sample and the kit are each caught; two that were not at first (a heap whose height nothing asked to be cut, and rafters that could be drawn in A) led to a clamp in `heap` and two checks of `crown`.
- Found: (1) the roof of the first house stood on the line of sight from the first frame to the three lamps of the mast, which `city_model.sight_cap` allows 1.4 m over the sea level of the model there: the wall itself is already at 1.7 m, and at the panels 8 and 9 the cap is under the wall top. The first house is two panels, the panels east of it are a warehouse with no roof, and the chimney is at the far end (a chimney in the line was the worst point: -0.16 m at the first try, +0.19 m now). (2) The customs house front and the wall front are one plane over 10 m (z -64.5 and -64.5 to -64.6): the two faces fight. The customs house has a front of its own, 0.45 m deep, and its cornice is a band, because a solid 0.34 m nearer the camera costs 0.3 m of margin. (3) The two timber work bays of `build_harbour_frontage` stand in front of the doors (the third house's door is behind one); they are taken out. (4) The table of the kit said a whole balcony is the same in A and in B; `balcony()` puts its flowers in A only, and the check said so. (5) The renderer of the model paints back to front by the middle of a polygon, so a decal is painted under its wall and a front of 10 m sorts wrongly against its neighbours: the preview patches the decals as `architecture_preview.py` does and the customs front is four solids. The game has a depth buffer. (6) A decal 12 mm in front of its wall (the tide line, the patches of bare stone) is near the limit of a 32-bit depth buffer far away: by calculation about 140 m for a near plane of 0.1 m and a far plane of 300 m (the planes of the game were not in the files that were sent, so this is for those two numbers), and it may flicker from there.
- Not done: the export, the route proof, the first frame and the frame time in the game (S4b, KI-24); the steps and the parapet of the sea stair; the arcade of the customs house (a new place to walk); the pictures are of the model's own renderer (flat colour, an outline on every edge, no ink lines, no hard steps of the sun, no shadows) and show what stands where, not the look of the game.

### 2026-11-29: the glint off, and A cooler by its numbers

- Seen: the pictures after the third pass of the rain (the sea from over the quay, the gorge floor, the quay at the lantern). The big white blobs of the sea are gone (17 before, 1 after) and the sea is a calm grey; 834 small bright marks are still on it, 75% of them long and thin (a median axis ratio of 5.8) and lying in a few directions, with a repeating pattern: they are not the rings of the rain, which are round, but the glint of the moon, of which 0.16 was left by `RainGlint(0.6)` (0.47 at its strongest). The rain costs 0.02 to 0.13 ms.
- Changed (engine): `RainGlint` is 0 from an overcast of 0.4 (it was 0.8): none in the rain of B (0.6), the whole of it in A and in the plain view (0). The sky of B has no moon disc there, so the water has no reflection of one.
- Changed (look, S3): A is cooler by its numbers (`StyleLookOf(0)`): the cool fill 0.72, 0.95, 1.50 (0.84, 0.97, 1.26), the darks 0.88, 0.97, 1.28 at 0.80 (0.92, 0.98, 1.18 at 0.70). Chosen from five tries on the flat faces of `TestLook`: the blue over red of a wall in the shade goes from 0.98 to 1.49, its lightness from L\* 37.8 to 37.2 (not below 36) and a roof in the shade from 17.7 to 16.5 (not below 15); the sunny wall (80.6) and the ground (70.7 to 70.5) are not changed, and neither are the far distance, the sky and the sea. A further try at 1.82 was left out: it came near the blue of B. The sun, `ambient_a` and the lamps are as they were.
- Added (tests): `TestLook` holds the shadow of A to a blue over red of 1.3 to 2.0 and the sunny wall and the ground to their lightness and warmth, and the table of looks holds the cool fill and the darks of A to a range and to be bluer than those of B. 431 checks in the sandbox (428 + 3, with the ink lines not in it; the full run should say 494). Six broken copies are each caught; the first run missed one (the darks of A put back), so the test of the table of looks was added.
- Not done: the line of drops along an eave, which waits for the map and the buildings (it needs the eaves from the model); the new rain, sea and shade have not been seen in the game; the sound of rain.

### 2026-11-29: the rain, third pass: the sea, the halos and running water

- Seen: the pictures from over the sea and the town at 2560 x 1494. The thinning from the air works: a dozen long strokes where the quay had hundreds. The sea is not calm: 17 white blobs of about 25 px (half filled) and about 300 small dots over it (measured on the picture).
- Found: the blobs are not the moon in the water, as the entry of the height of the camera guessed. They are the crests of `WaterPS` (`smoothstep(0.55, 0.95, h)` on four waves): patches of about 7 m on 5% of the sea (computed from the waves), which are 56 px wide from 80 m up. The dots are the glint of the moon (`pow(dot(r, l), 260) * 3`), which the sky of B in the rain (an overcast of 0.6, no moon disc) does not have.
- Changed (engine): `RainGlint` takes the glint to 0.16 at the overcast of B in the rain (to 0 in the next entry); `RainSeaCrest` takes the white of the crests, from 12 m to 70 m away, to 0.16 of it (a crest adds 0.33 of white at 5 m and 0.05 at 80 m in the rain, and 0.33 at any distance in A); both in `WaterPS`. `RainHaloBoost` makes the halos 30% stronger in the wet (`HaloPS`; the plan of 6.11 said x1.3). None of the three has a key: they follow `overcast` and `wet`, and A and the plain view are as they were.
- Added (engine): running water. `rain.hlsl` (not in the pack that was sent; written whole again from the version of 2026-11-28) turns the normal that it reads from the depth into the world and lays thin rills on every slope of 3 to 40 degrees, running downhill at 0.8 m/s in segments of 0.7 m in lanes of 0.3 m, fixed to the world; `rills` of `[rain]` scales them (1; `ringLook.z`, no register added). None on level ground, on a wall, under a roof, in the circle of the lantern or beyond `ring_reach`. 3.4% of a slope is under a rill.
- Not built: the line of drops along an eave. It needs the eaves, which the town file does not have. The edge of the shadow of the moon was considered and is not that line: it lies a few metres off the eave, by the height of the roof times the slope of the light.
- Added (tests): 47 checks (`TestRainWater`: the sea under cloud, the halos, the slopes that carry a rill, the way the water runs, the normal in the world through three cameras, the pattern: it runs downhill, it is the same in any direction of flow, thin across and one segment long; the key, the file and the register). Twenty-four broken copies of the new code are each caught. 425 checks ran in the sandbox at -O0, -O2, with fused arithmetic and with the undefined-behaviour check; the file has 63 more, the ink lines, whose headers were not sent, so the full run should say 488.
- Checked: the shaders type-check with another front end than the compiler of the game (not fxc), with a stand-in for `InverseViewDepth` of the ink lines. The new `rain.hlsl` has not been compiled with fxc, and nothing of the three has been seen in the game (KI-23).

### 2026-11-28: the height of the camera over the sea

- Seen: the third pictures of the rain (quay and market of B, the sea and the town from the air at 2560 x 1494): the lamps warm only the drops near them, far rain is a fog, the market is light; from the air there are only a dozen long strokes. The GPU time of the rain is 0.02 to 0.07 ms; the lines cost 0.37 ms at 1600 x 900 and 1.01 ms at 2560 x 1494 (in proportion to the pixels), the frame 3.3 ms of the capped 5.6 ms.
- Found (code): `Moments::FloorAt`, read from the file now, finds the highest floor between two heights and returns false when there is none. The height of the camera used it alone, so over open sea (no floor) the rain was never thinned, and over the sea with a seabed it was measured from the bed and not from the water that the rain falls on. `RainClearance` (`RainSettings.h`) is the one rule: the floor, or the sea where that is higher or where there is no floor, never negative, 0 when nothing is known; `TownSession::BuildDrawTable` calls it. 11 checks (441); four broken copies are each caught.
- Found (look): the white patches on the sea from the air (17 of about 25 px, half filled, and a few hundred small ones) are not rain rings, which are outlines a pixel or two thick at that distance. A pale patch over the sea at the lower right was already in a picture of B before there was any rain. They look like the reflection of the moon in the water (`WaterPS`); this was not tested (set `amount` of `[rain]` to 0 and compare). Nothing was changed.
- Not done: the height has not been tested in the game over the sea and over land (BUILD.md E-37); the reflection of the moon on the sea from the air.

### 2026-11-28: the rain, second pass: light, distance and height

- Seen: the rain in the world in the game (quay of B, the market, the overview of the town; 1600 x 900): it compiled and ran, and the GPU time of the drops is 0.02 to 0.07 ms (the frame 1.5 to 2.2 ms). The parallax, the hiding behind walls and the dry places under arches read well. Three faults: on the quay every drop is warm, even in the sky far from the lamps, so the rain looks like sparks (measured on the overview: the colour of the drops is red over blue 0.84 against 0.81 of the background and 1% of the pixels warm, so the warm comes from the lamps); the rain is as regular near as in the middle and has no fade into the fog; from the overview the strokes cross the whole town and cover the ink lines.
- Changed (engine): `RainLampLight` lights a drop within `glow_reach` metres of a lamp (4.5; a lamp reaches 13 m and more, and with its strength of 18 the old glow of a drop within 4 m was, by calculation, about three times the colour of the rain), as a hue and a share that never passes 1, and the rain turns toward that hue and is not added to (`RainLampHue`, `RainLampShare`, `RainLampMix`). `RainDistanceFade` and `RainFogMix` take a drop into the fog by its distance (`fade`, 1 / m). `RainKeep` and `RainThinShare` thin the rain by the height of the camera over the ground (`thin_from` 8 m, `thin_to` 45 m, `thin_keep` 0.12), by a number that each drop has, so that the kept share is exactly the share, the same drops go first and none pops. `Models::SetCameraClearance` takes the height, which `TownSession::BuildDrawTable` reads from `Moments::FloorAt`. New keys in `[rain]`: `glow_reach`, `fade`, `thin_from`, `thin_to`, `thin_keep`, each with a value that gives the rain as it was (14, 0, and a `thin_keep` of 1). `RainLampGlow` is removed; the register `spare` of the drops pass is `more`, and the cbuffer in `rain_drops.hlsl` has its eleventh register.
- Added (tests): `tests/test_style.cpp` has 430 checks (381 before): the light of a lamp (a sphere of `glow_reach`, never wider than the lamp, falling, the hue of a lamp of any strength, the share, the mix, warm near a lamp and untouched at 20 m), the fade (1 at 0, e^(-rate d) near, falling, the far box a veil, the mix into the colour of the fog), the keep (every drop at a share of 1 and none at 0, nested, soft, the mean of 20,000 drops equal to the share, independent of the height of a drop in its box), the thinning of a camera, the new keys (defaults, nonsense, the file) and the registers, with the way back. Seventeen broken copies of the new code are each caught.
- Checked: all the shaders type-check with another front end than the compiler of the game (not fxc), the test builds without a warning under g++ with strict warnings, and passes at -O0, -O2, with fused arithmetic and with the undefined-behaviour check. The C++ of `Models.cpp`, `Models.h` and `TownSession.cpp` is three added lines each and has not been compiled.
- Not done: the thinning from the air has not been seen to work (see the next entry); a pale patch at the lower right of the overview of B, over the sea, is not identified (it is not rain: the same patch is in a picture without it).

### 2026-11-28: the rain in the world

- Seen: the first pictures of the rain (quay of B, quay of A, overview of B at 1600 x 900), with the GPU timer: the frame is 1.5 to 2.0 ms of the capped 5.6 ms; the lines cost 0.37 ms, the rain 0.10 ms on the quay of B and 0.06 ms on the overview, the shadow pass 0.12 to 0.21 ms. The verdict was that the rain is a screen effect, and the pictures agree: three layers of strokes fixed to the screen, all of one slant and thickness at every distance (the overview of the town from above has the strokes of the quay), moving with the camera, hidden by nothing, unlit, and none on the sea.
- Changed (engine): the rain is drops that live in the world (`docs/DESIGN.md` 6.11, `docs/ARCHITECTURE.md`). `shaders/rain_drops.hlsl` draws about 11,000 instanced quads depth tested: three boxes of 10, 30 and 80 m round the camera (near drops short and thick, far ones long, thin and faint; a stroke under a pixel is a pixel wide and fainter), each drop fixed in the world while it falls, the lamps lighting the drops near them, none inside the circle of the lantern, none where the shadow map of the moon says that a roof or a wall stands over them, and flat rings on the sea. `rain.hlsl` keeps only the rings on the ground, now also kept off by the shelter. New keys in `[rain]`: `slant` (0.5), `shelter`, `glow`; `rings` also scales the rings on the sea.
- Changed (engine): `shaders/frame.hlsli` declares cbuffer Frame, cbuffer Lamps and the shadow map for `models.hlsl` and the rain, with `MoonReach`; `Models::SetSeaLevel` gives the level of the sea (the water is not in the depth). `DrawRain` writes the frame buffer of B again before it. Removed: the screen layers (`RainStreak` and the functions that served them) and their tests.
- Added (tests): `tests/test_style.cpp` has 381 checks: the number of a drop (flat, independent channels, a box of its own), `RainAxis` (in the box, fixed in the world, periodic, falling), a box of drops made as the vertex shader makes it (even in space, falling at its own speed), the size on the screen (thinner and then fainter with the distance, a pixel at least), the lens, the sea and the box edge, the light of a lamp, the shape of a streak and a ring, the shelter, the fall from the moonlight and the slant, and the registers of both passes for A, B and plain. Seventeen broken copies of the new code (no camera in the axis, a wrong pixel size, no cap, no shelter, no range to a lamp, no fade, one channel, no slant, rain in A or in plain, rings on the sea without a sea, far drops brighter than near, and others) are each caught.
- Checked: all the shaders parse and type-check with another front end than the compiler of the game (not fxc); the maths was run on a synthetic frame (a quay, a sea, a wall, a canopy) with the real functions and registers, and looked at (perspective fan, sizes by distance, ellipses on the sea). The new C++ of `Models.cpp`, `Models.h` and `Gpu.cpp` was read twice and has not been compiled.
- Not done: the rain has not been seen in the game and the passes were not run through MSVC and fxc (KI-23); the line of drops along an eave, the halos and the shafts in rain, running water, sound, the covered ground as data (R3 to R5); the GPU time of the new passes is not known.

### 2026-11-28: the rain of B (R1) and the GPU timer

- Added (engine): the rain of B (`docs/DESIGN.md` 6.11): `shaders/rain.hlsl`, `rain.hlsli`, `RainSettings.h` and `[rain]`. Three layers of ink streaks fixed to the screen (replaced in the next entry), rings on the ground, a dry circle round the lantern, wet stone, an overcast sky and thicker fog, in B only and not in the plain view.
- Added (tools): `GpuTimer` gives the GPU time of the frame and of the shadow pass, the scene, the lines, the rain and the HUD from timestamp queries, read some frames later without a stall. The title bar shows it (`gpu n/a` when the device gives none).
- Found: a hash made of the sine of a big number differs between machines and with fused arithmetic, so the hash of the rain is made of fractions and products. A reflection of 30% of the sky light lifted a roof in shade from L\* 18 to 44 (now 5%). On MSVC: `GpuTimer.h` pulled in `<windows.h>` before `NOMINMAX` (23 errors; it sets it itself now), and a test of the rain sampled points on the edge of a pattern cell and failed on MSVC rounding only (rewritten to sample inside the cells).
- Verified: tests without a GPU, with broken copies of the new code each caught; the timer against a mock of the Direct3D calls that it uses; Debug and Release build on MSVC with 0 errors and 0 warnings, and the daily check (`check.ps1 -Quick`) passes with the game started and no error in the log.
- Not done: R2 to R5 (shelter from the shadow map of the moon, light in rain and running water, sound, the covered ground as data); the rain has not been seen and the GPU times have not been read (KI-23).

### 2026-11-28: the test and commit routine

- Added (tools): `tools/affected_tests.py`, `tests\run_tests.ps1 -Changed` and `tools\check.ps1 -Quick` run only the tests that a change can reach and build incrementally; a doubt runs everything. `docs/BUILD.md` has the routine and the two helper scripts outside the repository (`dl-update`, `pack`).

### 2026-11-28: the first run on a hosted runner

- Found (tests): the first run of `tests.yml` on a hosted Linux runner failed one test of 21, `map` (2 of 454 checks, in `TestThings`: the crate drawn at 30 m, 45 m). The other 20 passed, the route proof in 129 s. The same program passed on the development machine with g++.
- Cause: the middle of the crate, turned 0.6 rad, lies on the diagonal that its two triangles share, and `ColourAt` took a point as covered only for barycentric weights of exactly 0 to 1. Whether the point falls in one triangle or a hair outside both depends on the last bit of the arithmetic, and a machine that fuses a multiply and an add (ARM, or g++ with `-march=native`) rounds it the other way. Built with `-march=native`, the old test fails at the neighbouring turns 0.619 and 0.638 (the same lines 903 and 911 as on the runner); 96 of 6,283 turns from 0 to 2 pi fail with fused arithmetic and none without. The code of the map was not at fault, and the runner's own processor was not recorded.
- Fixed (tests): `ColourAt` in `tests/test_map.cpp` takes a hair beyond an edge (1e-4 of a triangle, a thousandth of a pixel) as inside. `tools/run_tests.py` builds with `-ffp-contract=off`, so g++ gives the unfused result that MSVC gives on every machine. `tests/test_map.cpp` has the same 454 checks, `map` and `things` pass, and the old test with a hair of tolerance passes at both turns that failed it.
- Changed (tools): `.github/workflows/tests.yml` prints the machine type and the g++ version before the tests, so a difference that shows only on the runner can be read from its log.
- Not done: a green run of `tests.yml` on the revision that holds this fix has not been seen (KI-08).

### 2026-11-28: the ledger of twelve years

- Added (engine): `src/scene/Ledger.h`, the table of `docs/DESIGN.md` 3.9 as data and one function: what was left in A, at a place with some of five facts (soil, sun, a roof, a wall, the sea), is what stands in B. Growth (a vine with no wall is a tangle), rot and keeping, rust, a ballast crate, the sea, and, as the same table seen through one more question, a prop, a dam and what a person keeps. There is no state: the same question has the same answer in any order. The trees, the keepers and the numbers that tie the rules to section 11 are in the table, and `Problems()` reads a table back for rows that can never match, trees that cannot be climbed and the like. Not wired into the town: the town file has no facts of places yet (KI-19).
- Added (test): `tests/test_ledger.cpp` (139 checks, no town file needed): every rule on all 32 combinations of the five facts against an oracle written another way, the properties of the whole (a roof never hurts plant stuff, the sea never helps a seed, any order), the trees, the table as data (changing, adding or taking out a row changes the answer and no code) and 18 kinds of wrong table, each found by name. Twenty-three broken copies of the header (a rule dropped, a flag swapped, a trade ignored, a check taken out) were each caught. `tests/test_things.cpp` has a new section (60 checks): the crates of the town are as high in B as the ledger's heap, and the iron things stay as A left them.
- Found by writing the table (five places where the design and its numbers did not agree; each is changed in `DESIGN.md`): the fig had limbs 2.0 m apart and the vine footholds 1.8 m apart, more than the 1.2 m step of section 11 (now 1.2, 2.3, 3.4 and every 1.2 m); a heap of 80% of a crate would have made the built crates 0.96 m high where the route proof stands on 1.2 m, so a heap is as high as the crate; the sea of the storm covers everything below 0 m (1.1), so the first olive, planted on the quay, would have been salted (a Sea rule is added, and the house of the lit window stands above 0 m); a lock dammed with timber leaves "no step" (8.4) where silt "as high as the dam" (3.9) would stay (the bank stays while the dam holds); and a vine with no wall had no outcome (a tangle).
- Changed (tools): `tests/run_tests.ps1` and `tools/run_tests.py` have the new test (22 logic tests).

### 2026-11-28: the engine and the tools

- Changed (engine): `scene/TriMesh.h`. A cell of the grid holds the boxes of its triangles in one row of memory and a query reads the box before the triangle: in the queries of the route solver, of the triangles in the cells round a ball 99% are out of reach and of those under a ray down 87% are not under it. A triangle filed in several cells used to be met once by a stamp that every query wrote into the mesh; now it is met once in the first cell of the query that holds it, which is found from the triangle, so a query writes nothing and the mesh may be asked from several threads at once. `PushOut` is 1.8 to 2.1 times as fast and `HighestBelow` 1.5 times, in a benchmark over 400,000 points of the real town; one pass of the route solver went from 17 s to 8.7 s. The memory of the two meshes of the town is 27 MB (3.7 to 3.9 filings per triangle, 36 bytes each). `Moments.h` asks the new `ForEachNearBall`, which gives the box test the squared limit of the closest contact so far.
- Checked (engine): the old and the new mesh were run side by side on the town file, 11.1 million queries on 163,656 triangles and 0.9 million through `Moments` with the circle of the lantern (`PushOut`, `WallPush`, `FloorAt`, `HighestBelow`, the order of `ForEachNear`): 0 differences, bit for bit. The 20 logic tests give the same output as before, line by line, the route proof included (`route`: 12 checks, 223 s against 450 s). `tests/test_trimesh.cpp` is new (19 checks): random triangles, small and large, and a floor of shared edges are compared with a search of every triangle; a triangle is met once and every triangle in range is met; the box test never throws away a real contact; four threads on one mesh get what one thread gets. Three broken copies of the mesh (a margin that is too narrow for a ball and for a ray, a wrong first cell) each fail it.
- Changed (engine): `TownData::Load` reads the town file with one read and not with an iterator over the stream: 0.98 s became 0.09 s with the standard library of g++ in a plain build, and 1.3 s became 0.1 s with its checked mode; a Debug build of MSVC checks every step of an iterator in the same way.
- Added (tools): `tools/run_tests.py` builds and runs the logic tests with g++ or clang++ on any system, side by side (`--list`, `-j`, `--strict`, `--export`), and reads the g++ line in the header of each test for its sources, so there is no second list. `.github/workflows/tests.yml` runs it on a hosted Linux runner at every push (unverified there: the steps were run by hand with the same commands). `tests/run_tests.ps1` has the new test.
- Found by the strict warnings (`-Wsign-conversion -Wdouble-promotion -Wold-style-cast -Wuseless-cast -Wnull-dereference` on every test): 18 sign conversions in `render/MapView.h`, 1 in `tests/test_route.cpp` and 3 float to double promotions in `tests/test_mesh.cpp`; no other file that the tests include has one. They are not changed: MSVC at /W4 does not report them, and each would be a change to the code of the map.

### 2026-11-28: time is the verb, and a new finale

- Changed (design): the story is simplified (`docs/DESIGN.md` 1.1). The disaster is a great storm that nobody was warned of, and there is no villain. A is the last calm evening of the autumn fair, held still by the traveller's lantern; B is the same town twelve years later. The storm damages every height of the town (surge below, flood and wind above, a slide on the cliff), which is why the town was left. This replaces two stories written on 2026-11-27: a storm surge under a clear sky (it flooded only below about 3 m in a town that rises to 42 m, so it could not explain why a whole town was left) and the Night and the Lamp-Eater (seven or eight inventions to explain three districts, and a lamp rule that was a second game beside the first). The lantern is the one thing that is not ordinary. The tower is locked by three officers who each read one sign on one instrument; each is kept from it by an ordinary trouble of the fair (a barge in a lock, the awning of the theatre across a lookout, a weather glass taken down by the carpenters) and gives his key when the trouble is removed, so the traveller is never believed and never argues.
- Changed (design): time is the verb. B is what twelve years make of A, computed from A by a short table of rules (3.9): growth, rot and keeping, rust, prop, silt and the keeper of things. Every puzzle is designed backwards from a picture in B (8.1), the three ways are built on the ledger (8.3) and the moment of understanding of each way is specified (8.4). The positive effect of the player is what people keep: a household that is helped prepares, takes its preparation uphill at the bell, is lived in in B and remembers the traveller (4, 5.4).
- Changed (design): the finale is rewritten (5). A climb of three floors that put silt, prop and growth into larger spaces and a last flight that is the first lesson of the game again; a belfry from which the player sees the result before the bell; the flame of the lantern given to the lamps of the mast, after which the evening is over; the storm shown once, when everyone is safe; twelve years passing in one sweep of the ripple from the tower; and a walk in which the people who were helped remember the traveller. This replaces the lamp room with the black lantern. The teaching ground follows the Great Plateau of Breath of the Wild and the opening of Elden Ring (7.12); the map is composed as a place that grew (7.13); the open town with shut thresholds is adopted (7.10). None of it is built (KI-09, KI-19).
- Removed (design): the Night, the Lamp-Eater, the black lantern and the lamp room; lamps as favours and the LIGHT verb; the bells as goals and the lamps lit by bells; the boats that escape, the sail-cloth clues and the one-to-one lamp-to-boat mapping; the three ending views and their inputs; anchor lamps and collectible lamps; memory fragments; the nine lights; the west gallery and the latch of B; the orb and the pickable objects of the greybox; the history of each pass of the town and of each decision (it is in this file). The section numbers of `docs/DESIGN.md` did not change, so the references in code comments stay valid; 3.9 and 5.4 are new.
- Checked (documents): `docs/DESIGN.md`, `CHANGELOG.md` and `README.md` have one H1 each, no skipped heading level, well-formed tables, UTF-8 with LF and no trailing space, no second person and no tool name; every reference of `DESIGN.md` to one of its own sections resolves. No code was changed.

### 2026-11-27: the documents

- Changed (documents): `README.md` is rewritten for a reader who does not know the project (what it is, highlights, build, tested on,
  where to start reading). This file is condensed. `docs/ARCHITECTURE.md`, `docs/BUILD.md` and `docs/CONVENTIONS.md` named things that
  no longer exist (`RunTown`, `Collision.h`, `kScene`, the keys of the greybox map) and put work of `TownSession` and `Gpu` in
  `main.cpp`; `ARCHITECTURE.md` also gave the frame buffer as 256 bytes where it is 464. All corrected. The two play-test sections of
  `BUILD.md` are the rows E-34 and E-35 of its table of checks by eye. `ARCHITECTURE.md` has a repository layout and a section on the
  tests.
- Changed (code, comments only): the file headers of 36 files in `src/` and 16 tests had been cut into pieces by a comment reflow (a
  few words alone on a line between two full lines). They are wrapped again, the comments that named `main.cpp` for work that
  `TownSession` and `Gpu` do were corrected, and `.clang-format` no longer reflows comments. With the comments stripped, the code of
  `src/` and `shaders/` is the same as before.
- Changed (tests): `tests/check.h` holds the `CHECK` macro and its two counters, which 19 of the 20 tests had each defined.
  `tests/test_lighting.cpp` checks for at least nine lamps of the kind "memory" and not exactly nine: the model has two sources of them,
  the ring of nine on the tower and the lamp of the fountain in the court.
- Checked: the 14 logic tests that need no town file (core 25 checks, camera 31, mesh, batch 11, trimath 15, ripple 42, player 103,
  layer_guard 12, effects 23, guidance 59, style 95, town_player 80, overlay 220, lantern 56) build with g++ (`-Wall -Wextra -Wshadow`)
  without a warning and give the numbers they gave before the change. The other six (town, route, things, map, firstminute, lighting)
  read `data/town.dlt` and were only compiled. The MSVC build and the checks by eye are not done.
- Checked (documents): `README.md`, `CHANGELOG.md` and `docs/DESIGN.md` have one H1 each, no skipped heading level, a blank line round
  every heading, well-formed tables, UTF-8 with LF and no trailing space, no second person, no tool name and no personal path, and every
  reference of `DESIGN.md` to one of its own sections resolves. No code was changed by the rewrite of the design.

### 2026-11-26: the town as a place to play (passes 1 to 6)

- Added (streets): the fabric of the lower town in `tools/layout/city_model.py` (`docs/DESIGN.md` 7.7 to 7.11). Houses stand on fronts
  only, so every door is within 0.9 m of a street, a lane, a lock quay or the plaza (`check()` fails otherwise; the old rule left 92 of
  115 houses more than 8 m from any street), and a house is kept out of the sight lines from the quay to the lamps of the mast
  (`sight_cap()`). New lanes: the garden lane (42 m, 24 degrees at most, with a cistern and a terrace), the mill lane, the cooper lane
  with four passages (net, fish, cask, rope) and the fish market, the weaver lane, the vine lane (a loop with the garden lane, with a
  chapel), the tanner loop and the wall lane. Every dead end ends at a terrace with a bench, a cypress and an overlook of the map. Yards,
  door props, orchards and net racks fill the rest. Pass 2 took the town from 55 to 115 houses and from 12 to 21 streets.
- Found by the tests: a net lane from the market stairs to the south-west opened a way round the barricade of the air step
  (`tests/test_things.cpp`, `TestAirStep`, caught it; `tests/test_route.cpp` did not), so it was removed. With the gentle bank beside the
  garden lane the route solver walked from the lane to the upper street, the theatre and the graveyard before the day bell; a district
  wall now closes that way.
- Added (rooms): ten houses and a chapel that can be entered. Each room has a door of 1.3 m, a ceiling at 3.4 m, a lamp and one idea told
  by objects (an interrupted dinner, barrels, a loom, a telescope, a child's bed). A has a roof and a lit window; B is open to the sky.
  Two rooms have a barred window cut only where rays are clear in both moments. `tests/test_town.cpp` walks from the street through the
  door to the middle of every room in A and in B. A room is not put at a pier of an arch (the first run did, and the walker could not
  enter it).
- Added (puzzles in the world): in A everything that can be used has a gold cap, grip or ring, dull iron in B. Each puzzle has a reason in
  the world (customs cargo and a crane at the canal, roofers at the plank, a hoist at the gatehouse), all of it flat on a wall, at a side
  or over 3.5 m, so that nothing stands on a way that a puzzle uses. Washing lines, a boat yard, a rope walk, a garden and a memory court
  off the lower street (a fountain with water in A, a dry basin with a lamp in B) make the town lived in.
- Added (buildings): `tools/layout/architecture.py`, a library of buildings (six house types, five landmarks, `plan_row()`; a house is
  never higher than 1.25 times its width) with `architecture_check.py` (494 checks). The check found a balcony corbel at 2.95 m (a crate
  and a jump reach 2.85 m) and a cottage eave at 2.6 m that was a way onto its roof. The model builds its houses and landmarks from the
  library; the facades of the corridors are decals or above the top of the wall, so that nothing can be stood on. Roofs, chimneys and
  balconies at 7.4 m (out of reach) crown the corridors.
- Added (style): `tools/layout/town_style.py`, the one palette of the town (43 materials, eight lime washes, four ages of tile, B derived
  from A) with `audit_palette()` (20 rules) and `audit_town()`. B is weathered stone in the light of the moon, not ice. The ground has
  smooth edges between grass, field, sand and rock.
- Fixed (engine): `TownData::Painted` gave every polygon alpha 0, so `PaintAlbedo` of the style of the light had been written, tested and
  never reached the town. 70% (A) and 78% (B) of the drawn vertices are painted now.
- Changed (test): `tests/test_map.cpp` accepts 5000 to 8000 cells that differ between the plans of A and B (it was 6000 to 8000; the
  town had 6109, 109 from failing, and now has 5726). The check is for the same thing as before: the two sheets are not the same, and
  they are not different everywhere.
- Not done: the market hall cannot be entered (its hillside rises 12 m under it); the corridors are not shortened and no puzzle is moved
  to a threshold; the east has no loop; the nine lights; the theatre front and the town wall; two dead ends still end in nothing
  (`docs/DESIGN.md` 7.11).
- Checked: the check of the model, `architecture_check.py`, the palette audit and the logic tests (town 49, town_player 80, firstminute
  40, guidance 59, things 46, lantern 56, effects 23, map 454, overlay 220, camera 31, style 95, route 12) against the new
  `data/town.dlt`. The Windows build and the eye checks E-28 to E-33 were not done on that day.

### 2026-11-26: light, traveller, guidance and map

- Added (light): the sun of A and the moon of B cast shadows (one map of 2048 x 2048 texels over 60 m round a point ahead of the camera,
  moved on the texel grid so that nothing crawls). Every lamp the model builds is a point light (the 32 that matter are chosen each
  frame, faded with distance and flickered); the lantern of the traveller is a light too. A soft shoulder keeps a bright lamp from
  cutting a wall to white; lamps have halos. `[lighting]` in `config/default.ini` holds the numbers (F5 reloads), and the key L looks
  at the light in parts.
- Added (style of the light): the light is hand-painted, not photographic. The sun falls in three soft bands, shadows lean cool, clouds
  drift soft shadows, an edge facing the light has a rim, a lamp lights its pool in four rings, the stone is painted with blotches and
  is damper near the water, the far haze leans to a colour, the picture is graded, and rays of light are found by sampling the shadow
  map along the ray of sight. The key L ends its round with "plain", the same light without any of it. The frame buffer of the model
  shader grew from 256 to 464 bytes.
- Added (tests of the light): `tests/test_lighting.cpp` (92 checks) and `tests/test_style.cpp` (95) run the maths of
  `shaders/lighting.hlsli` as C++ through a stand-in for the vector types. The shadow chain is checked on a toy scene: of 13,895 points
  of ground 265 are in the shadow of a box and none is speckled; without the bias 13,610 are speckled, so the test does see acne. The
  shaders compile with an HLSL front end offline; the game compiles them at start, so an error shows in the log.
- Added (traveller): a stylised figure of 45 parts, 1.72 m tall (a test measures it in every step of a stride), posed with two bones
  per limb, and a lantern model of 12 parts used in both states: in the hand, and set down on the arm of a small iron post.
- Added (guidance and the first minute): the lantern is the compass. Its flame leans 18 degrees toward the next step of the main path
  and 40 degrees, with sparks, after 30 s without progress; H raises the lantern and sweeps a beam, and a second press after 90 s shows
  a frame round the thing to use. The main path is data now (`steps` in the town file), and the game guides along the steps that
  `tests/test_route.cpp` plays. Rays cast by `tests/test_firstminute.cpp` showed that the sea wall hides the bell tower from the quay in
  both moments, so the goal is a signal mast with three lamps at 61 m; the same test fixed the first frame (yaw -0.55, pitch +0.29)
  so that the lamps, the winch and the heap of the quay are in the picture for lenses of 60, 70 and 90 degrees and for 16:9, 16:10
  and 4:3. The prompts TAB (after 8 s of walking) and M (after 40 s) are offered to a player who has not yet used the key.
- Added (map): M opens two sheets of tracing paper, the past over the present, over the frozen game. The plan is sampled every 0.5 m
  and drawn as smooth shapes; unseen space is vellum fog; every puzzle still to solve shows through the fog as a ring with a question
  mark; zoom from 1 x to 4 x, panning, centring and ten markers in six shapes, each remembering its sheet; the things that change are
  drawn as they are now. A `MapCache` makes the ink and the fog again only when what they show changes. `tests/test_map.cpp` has 454
  checks, `tests/test_overlay.cpp` 220.
- Added (camera): a flying camera (key F, noclip key N) that rises with Space, goes four times faster with Shift and moves at 12 m/s.
- Fixed (found by the tests): an invisible floor in the town (the demo scene of the first prototype was the fallback of
  `Player::SetScene`; its floor of 24 x 24 m at y -1 was solid over the gorge), and a wall touched together with a floor that was taken
  for ground in every other frame (the walk speed alternated between 1.58 and 0 m/s; `Moments::WallPush` now asks each triangle on its
  own). Two variables named `far` and `near` compiled for the tests and not for Windows, where `windows.h` defines both as macros; the
  compile of every source for Windows with clang found them before the commit.
- Removed: the greybox prototype that the town replaced (the hand-placed rooms, the block, orb and canal puzzles, the seals, the bells,
  the endings and the ground of the old map: 23 headers and 9 tests, `tools/maze_search.cpp`; it stays in the git tag `m2-greybox`), and
  the demo scene, the object table and the height field of the first prototype (7 files, 1,610 lines). `main.cpp` shrank from 856 to
  112 lines; the frame loop is `app/TownSession` (steps of about 20 lines each), the GPU objects are `app/Gpu`, the config is
  `app/AppConfig` and the keyboard is `app/Input.h`. Every C++ file is formatted with the repository's `.clang-format`.
- Changed (documents): `docs/DESIGN.md` is rewritten where play showed it was wrong: a player who did not press H did not know what to
  do. The game asks one thing from the first frame (the tower with its three dark lamps), the harbour and the lower town are the
  teaching ground, and three ways (west, east, north) follow in any order, each of three beats and a bell, joined by the rock and not
  by each other (7.3, 7.4, 8). Guidance is layered (10). A minimap, a task list and a compass bar were considered and not adopted.
- Checked: all logic tests build with g++ (`-Wall -Wextra -Wshadow -Wconversion`) without a warning and pass. Every source of the game
  compiled for Windows with clang against a stand-in for DirectXMath. MSVC, the Visual Studio build and a run of the game were not done
  on that day (E-16 to E-27 of `docs/BUILD.md`).

### 2026-11-25: the town on the model, the harbour, the route proof

- Added (town player): the traveller walks and sprints, climbs a ledge when support, clearance and water allow it, and carries a visible
  lantern; the third-person camera retracts round walls. Per-moment gradient skies, a sun or moon halo, ground bounce and near-ground
  mist (`[render] town_atmosphere` switches them off for comparison). Matched A/B review cameras (`tools/layout/review_town.py`) and a
  preview of the west loop (`tools/layout/west_loop_preview.py`).
- Added (things that change): `scene/Things.h`. A thing has a handle and boxes, each in its moments and in one state; E at the handle in
  A opens it in A and in B at once, in B E does nothing, and an opening that would close on the body is refused. The harbour teaches
  the switch (the heap of wreck that closes the way west in B only), the causal rule (the portcullis of the sea gate, raised by its winch
  in A) and the switch in the air (the barricade of the lower street in A, the fallen house in B). Then the canal (a crate pushed in
  A floats to the far quay), the scaffold (the lantern on it in A, climbed in B), the plank between two roofs, the gatehouse (a crate
  under its balcony in A, a jump with a switch at its top onto the heap of B), the three bells, and the centre: the west bridge that
  falls whole in B, the lift of the rock, the walls between the districts.
- Added (route proof): `tests/test_route.cpp`, a solver over both moments of the whole town (walk, a jump onto a ledge of 1.65 m, the
  switch where the body stands, the switch in the air, the lantern as a circle) that plays the things in the order of the main path and
  lists any way round a puzzle. It found a way round the canal past the end of a terrace wall, two ways round the lantern, a walk
  along the street walls past the plank, a yard climbed to a neighbour's roof and a step of 1.66 m to a balcony. All closed. It takes a
  few minutes.
- Decided: the harbour teaches the switch, the causal rule and the switch in the air; the lantern is met first in the shaft of the west,
  where it is the only answer.
- Not done on that day: the finale. The route proof ends at the night bell (KI-09).

### 2026-11-24: the lantern, the town of the model in the game, the design revised

- Added (lantern): `scene/Lantern.h`. E sets it down in A only, standing; it keeps a sphere of A (radius 3.5 m) in B. In B the solid and
  the picture inside the sphere are A's, with a warm rim; the water of A is water inside it. Taking it up is refused when it would leave
  the body inside something or without the floor it stands on. Changes made in A come up in B as a faint glow (`Traces`).
  `tests/test_lantern.cpp` (56 checks now) uses a small town of its own, so that it does not depend on the exported town.
- Added (town): the layout model is the map. `python tools/layout/city_model.py export` checks the model and writes `data/town.dlt`;
  `scene/Town.h` reads it, bakes one batch per moment and builds a solid of triangles (`scene/TriMesh.h`, a grid of 4 m cells). The
  model was fixed where the walking test found stairs running into towers and parapets.
- Decided: A is the past and B the present; what is done in A leaves a trace in B and never the other way; a lantern set down in A
  keeps a circle of A in B; puzzles start from the present; the greybox rooms are not kept and the whole town is rebuilt on the layout
  model; puzzles that depend on another district and shortcuts back to finished places are dropped. `docs/DESIGN.md` is the one design
  document; it replaced `docs/LEVEL_DESIGN.md`.

### 2026-11-17 to 23: layers, the walking body and a first city (since removed)

- Made: a layer mask on every object and the Tab key, a theme per layer and the ripple (both layers drawn off-screen, a circle that opens
  and turns round); the walking body (three balls, gravity, a jump of exactly its height, coyote time, a jump buffer, a cut jump,
  acceleration); device recovery; water drawn after everything opaque, blended and sorted; `tools/check.ps1` (tests, both builds, a game
  run, the repository check, the commit). The first prototype was a city of hand-placed rooms with block, orb and canal puzzles, tested
  by a search for skips (`tests/test_reach.cpp`, whose first runs found five ways round the map). It is replaced by the town of the model
  and stays in the git tag `m2-greybox`.
- Fixed: `std::min` and `std::max` broken by `windows.h` (C2589); `tools/check.ps1` tested an old exe (now a full rebuild and a time
  check); a shader compile function was copied in two files (`ShaderCompiler`); the stack of a test overflowed under MSVC.

## m1-models (built and run together with m2, 2026-11-17)

- Made: a depth buffer in `Device` (D32_FLOAT, cleared to 1.0, made again on resize); `render/MeshData` (cube, sphere, cylinder and torus
  on the CPU, no Windows in it) with `tests/test_mesh.cpp`; `render/Models` (vertex and index buffers, one shader, one directional
  light, a checkered floor); `render/Projection.h` (one lens for every pass).
- Checked: compiled and run on Windows together with the m2 code; checks M1-1 to M1-7 passed on 2026-11-17.

## m0-project-skeleton (2026-11-10)

- Made: repository files, a hand-written Visual Studio 2026 project (SDK pinned), `Log`, `Assert` and `Config` with tests, a window with
  DPI awareness, a D3D11 device with an adapter list and the debug layer, GPU names and events, a flip-model swap chain with an sRGB
  view, a test triangle.
- Checked: the project builds and runs on the laptop (first confirmed on 2026-11-17); checks M0-1 to M0-8 passed.

## Known issues

| ID | Symptom | Reproduce | Cause (if known) | Impact | Plan |
|---|---|---|---|---|---|
| KI-01 | Shaders are compiled at run time from `shaders/` | start the exe from a folder without `shaders/` | by design (hot reload comes in a later milestone); the post-build step copies `shaders\` next to the exe | log error, no picture | accepted for now; precompile for the delivery build |
| KI-09 | The finale is not built: the tower cannot be entered, and the end of the route stands at its wall | follow the main route to the night bell and go to the tower | the finale of `docs/DESIGN.md` 5 (the tower opens with three keys; a climb of three floors and a last flight; the belfry; the flame given to the lamps of the mast; the bell; the storm; the sweep of twelve years; the walk) is specified only | the game cannot be finished | prototype the door, the three floors, the last flight and the belfry, then the sweep of the ending, then build the tower and the keys (DESIGN 5, 12) |
| KI-23 | The rain of B runs and has been seen three times; the second pass (the lamps, the fade, the thinning) read well on 2026-11-28; the third pass (the sea in the rain, the halos, the rills) is built and has not been seen, and `rain.hlsl` was written whole again without the ink-line header | start the game in B; `docs/BUILD.md` E-37 | built on 2026-11-29 without a Windows run | a compile error in `rain.hlsl`; rills that are too many, too faint or that move with the camera; rills on a level quay or under a roof; the sea too flat or the glint gone where the sky still has a moon; a halo too large | read E-37; tune `[rain]` with F5 (`rills`, `overcast`, `wet`), then set the numbers in `RainSettings.h` and `default.ini` together; close when the pictures are read |
| KI-24 | The sea front of S4a (the kit, three houses, a warehouse, the customs house and the gate dressed) is built in the model and is not in the game | `python tools/layout/quay_preview.py` draws it; start the game on the quay | `city_model.py` does not call `quay.build` yet, and `data/town.dlt` is the old one | the game still has the plain wall, the customs house in one plane with it and the two work bays; `tests/test_route.cpp`, `test_things.cpp`, `test_firstminute.cpp` and `test_town.cpp` have not run on the sea front | S4b: call `quay.build(POLYS)` at the end of `build_suffix()`, export, run the four tests, read the first frame, the frame time and the lamps of the mast in the game; then S5 |
| KI-21 | The look is seen in part and not tuned: the plain view is not compared, the cost of the lines is not read, and the shade and the lamps of A were chosen from a model | start the game, press L until `plain` and compare; set `amount` of `[lines]` to 0 and back with F5 and read the GPU time of the lines in the title bar | the frame rate is capped at about 180, so only the GPU time of the title bar says what a pass costs | a shade or a lamp that is too dark, too bright or too orange; a pass that costs more than expected on the laptop or the desktop | tune `[lines]`, `far_fog`, `haze`, `ambient_a` and `lamps_a` with F5, then set the numbers in `LightingSettings.h` and `default.ini` together; close when the pictures are read and the cost is known |
| KI-19 | The ledger of twelve years (`docs/DESIGN.md` 3.9) is built as data and rules (`scene/Ledger.h`, `tests/test_ledger.cpp`) but is not in the game: the town file has no facts of places (soil, sun, a roof, a wall, the sea), the exporter sets none, B is not drawn from it, and there is no seed, held thing or favour | play the quay and the lower town | the table is tested on its own; the town and the model do not use it yet | the game still opens the tower with three bells and three lamps (KI-09), and the story is not in the game | write the facts and the subjects of the town into the model and the town file (`ageing`, format 7), draw B from the ledger and prove the three crates and the plank again; then the seed and the woman of the first window, then the three ways (DESIGN 12, step 2) |
| KI-18 | The main route has no moment of being stuck and then understanding | play the main route (play-test of 2026-11-27) | - | the route is solved without a moment of surprise | rework the puzzles with a reveal in each way, mechanisms that link the two moments and objects that both moments share (DESIGN 8.4) |
| KI-16 | The main route is one line (west, rock, east, north) in the model, in `steps` and in `tests/test_route.cpp`; the three ways of DESIGN 7.4 are not modelled | read `steps`; the locks start from the rock, the upper street from the top lock | the order was fixed before the town was linear in play | the districts cannot be done in any order | model the stairs from the lower town, the links to the plaza, `goals`, and the tests of DESIGN 11 (step 3) |
| KI-15 | The guidance is built in part: the lamps, the flame, H (two steps), the first frame and the map; not built: a beacon at the start of a way, the lens (holding Tab), the glyphs on the gates, the flame upright in the lower town (the third press of H is dropped from the design: the lens replaces it) | read `docs/DESIGN.md` 10 | the three ways and their gates are not modelled (KI-16) | the player is guided to the next step but not yet shown a choice between three ways | build with the three ways (DESIGN 12, steps 2 and 3) |
| KI-13 | The lamps of the mast, the flame, H, the map and the first frame have not been recorded as seen in the game | play E-16 to E-20 | built on 2026-11-26 without a Windows run | the lamps may be too small, too dim or lost in the fog or the sky of B; the flame may lean too little to see; the beam and the frame may cross walls; the map may be crowded | tune `[guidance]`, `Emblems.h` (size in the model, glow) and `MapView.h` after a play-test |
| KI-17 | The light (the shadows, the lamps, the shoulder, the halos) has not been recorded as seen in the game | play E-21 to E-24 | built on 2026-11-26 without a Windows run or a GPU | the shadows may speckle or float off their objects; the lamps and the lantern may be too strong or too weak against the moon of B; a halo may hide its lamp; the picture may be darker than before (the moon at 0.8, the shoulder); the shadow pass may cost frames on the laptop | tune `[lighting]` (`shadow_bias`, `shadow_normal`, `lamps_b`, `lantern`, `sun_b`, `exposure`, `halo_b`, `shadow_size`), then fix what the numbers cannot |
| KI-14 | The lantern has no safe early demonstration before the scaffold of the west (`docs/DESIGN.md` 10, 12) | play the harbour | not built | the first required use of the lantern is the scaffold | a small demonstration in the harbour, with its own proof in the route test |
| KI-10 | In the town a fall comes back to the last place the body stood still on, which may be just before a jump that keeps failing | jump short of a gap and fall | by design: anchor lamps were dropped from the design on 2026-11-27; R and the last safe standing point are the rule (`docs/DESIGN.md` 4) | a player may need R | decide from play whether a fall needs more |
| KI-08 | The workflow `.github/workflows/build.yml` (MSVC, by hand only) has not been run on a hosted runner, and `tests.yml` (g++ on Linux, at every push) has not yet been seen to pass there: its first run failed `map` (fixed, 2026-11-28) | run the workflows | the hosted runner may lack Visual Studio 2026 and the pinned SDK, so `build.yml` overrides both | a past successful run would not verify the current revision | read a green run of `tests.yml` on the revision of the fix; run `build.yml` once on the intended release revision, then add the push trigger and a status badge |
| KI-07 | Most logic tests build without `/WX` | `tests/run_tests.ps1` | only `core` and `camera` have `/WX` | a new warning in a test is reported as WARN, not as a failure | turn `/WX` on test by test once a run shows no warning |

## Closed issues

| ID | Symptom | Closed | How |
|---|---|---|---|
| KI-22 | `check.ps1 -Quick` and `run_tests.ps1 -Changed` had not been run | 2026-11-28 | run on real changes: they pick the tests that a change reaches, and the daily check passes |
| KI-20 | The numbers of the look of S1 were computed in `tests/test_style.cpp` and not measured on the screen | 2026-11-28 | the pictures were read against them; the differences (fog and grade covering the cool shadow, an orange sky, a flat orange light) were fixed in S3 (see the entry of look development) |
| KI-11 | `RunTown` in `main.cpp` was one loop of about 390 lines | 2026-11-26 | `app/TownSession`: the loop in steps of about 20 lines |
| KI-12 | Code that only the removed greybox used was still in the renderer and the body (night theme, object table, height field) | 2026-11-26 | removed; the invisible floor it caused is closed with it |
| KI-06 | Comments in the code pointed to sections of `docs/LEVEL_DESIGN.md`, which `docs/DESIGN.md` replaced | 2026-11-26 | the greybox code that carried most of them was removed and the rest of the comments were rewritten |
| KI-03 | The Release build treats warnings as errors; the M1 and M2 files had not been compiled with MSVC | 2026-11-17 | `Release \| x64` was the configuration of the first real build; after the `min` / `max` fix it ran. The rule stays: a new file must build in Release (check Q-9, done by `tools/check.ps1`) |
| KI-02 | A lost device ended the program | 2026-11-17 | `Gpu::Recover` builds device, triangle and models again (checks K-2, K-3 passed). Only the `F9` test path was run; a real device loss (driver reset, GPU switched off) has not been tried |
| KI-05 | The GPU used by default on the dual-GPU laptop was not confirmed | 2026-11-17 | the code picks the high-performance adapter and exports the two driver hints; check K-1 passed (NVIDIA RTX 5060) |
| KI-04 | Reverse-Z was undecided: depth is the plain `D32_FLOAT`, LESS, clear 1.0 | 2026-11-18 | decided to **keep** it: the scene is small (floor 24 m, near 0.1 m, far 100 m), no flicker has been seen, and the two ripple depth buffers use the same convention. Revisit only if far objects flicker (it would change `Projection.h`, `Device::BeginFrame`, `Models::CreateStates`, the ripple depth buffers and the depth state of `Triangle`) |
