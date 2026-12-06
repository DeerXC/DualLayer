# Changelog

What was made, why, what is next and what is at risk, by milestone, and the open problems. The full daily record is in the git history of this file (`git log -p CHANGELOG.md`).

## m2-layers (in progress, since 2026-11-17)

### Made

- **The switch and the lantern.** Two complete moments with a moment mask on every polygon; Tab with a ripple between two off-screen pictures; a refused switch into solids or water; the lantern's circle that keeps a sphere of A in B, for drawing and for collision.
- **The walking body.** Three balls against a triangle grid; step up of 0.45 m, the clamber onto ledges up to 2.0 m, coyote time and a jump buffer; a cloaked figure of about 6,500 triangles built on the CPU each frame from a pose.
- **Light and look.** Sun and moon shadows snapped to texels, 32 point lamps a frame, a hand-painted lighting style, ink lines from depth, rain in B placed in the world and sheltered by the moon's shadow map, a GPU timer.
- **The rules of the world.** Things that are opened, pushed, taken, given and read, with their trace in B; the ledger of twelve years as a table; the notebook; the embers and H as help; the map on two sheets of tracing paper; device-loss recovery.
- **The island.** One generator in Python (`tools/dlmap.py`): ground as a height field with terraces, ways drawn by hand, houses in lots, every district as floors at several heights (map v5), about 130 things to find. Questions 1 to 3 are built as acts in A, and the cellar of question 4.
- **Proof without a GPU.** 29 C++ logic tests and the Python tests of the map tool; a route solver that plays the island with two bodies at every stage; every stair walked by the real body; `tools/check.ps1` for tests, builds, a scripted play and a repository check.

- **The switch belongs to the lantern** (2026-12-06): Tab works only with the lantern in the hand or inside its circle (`Lantern::LetsSwitch`, `tests/test_lantern.cpp`); a refusal says THE LANTERN IS BACK THERE. Calling the lantern back from afar is off by default (`[lantern] recall`).
- **Big things and slots** (2026-12-06): slots and big things in the town file (version 9), carried in both hands in A and put only on a slot (`scene/Carry.h`, `tests/test_carry.cpp`); what stands in B is decided by the ledger from the stuff and the slot's facts, the first part of KI-19. The island has no slots yet; the planks of P1 come next.
- **P1, the planks** (2026-12-06): two planks on the quay and a slot across the roofs of the first two sheds; in A the fair's rack of nets shuts the first roof off, in B the second roof has fallen in and only the tarred plank spans the gap to the net loft and Mira's letter. The route test proves the loft is not reached before. The switch now needs the feet on the ground: with a switch in a jump, every place only B reaches leaked to a floor of A nearby.
- **P2, the olive** (2026-12-06): the woman's pot is a big thing on a step in the shade; on the sunny step by her door the seed is an olive in B, drawn by `Carry` from the tree of the ledger (a limb at 1.2 m, a crown at 2.4 m), with her line in the crown. It replaces the pushed pot of the small favour.
- **P3, the box above the tide line** (2026-12-06): his box of papers lies on his table in the hut, under the line the storm's sea left inside; on the high shelf over that line it keeps his diary in B. The ledger now lets the sea undo a roof for plant stuff (§3.9 said so; the table did not). A thing may come after a big thing (`Things.h`, told by `Carry::Tell`): the diary, and her line in the olive, are there only while what they lie in stands in B. The route solver now puts a big thing only from a floor of A it has reached.
- **A face for Japanese** (2026-12-06, KI-40 in part): the Shinonome 12-dot fonts (public domain) in `third_party/shinonome`; `tools/font/bake.py` bakes only the glyphs the game shows into `render/Glyphs12.h`, and the overlay draws them as it draws the 5 x 7 face, from UTF-8, with Japanese line breaking.
- **Japanese text** (2026-12-06, closes KI-40): the game keeps every line in English and says it at draw time through `text::Say` (`core/Text.h`), from `data/text_ja.tsv` (English line, tab, Japanese). The English line is the key, so a missing row shows English, never a blank; `tests/test_text.cpp` holds the table to every line of the town file, the notebook, the prompts and `scene/Words.h`, and every character to a baked glyph. `[text] language = en` keeps the 5 x 7 English face.
- **Foam at the shore** (2026-12-06, DESIGN 6.6): the sea met the quay, the mole and the hulls with a hard edge. The water reads the copy of the depth that the reflections already make: the distance from the water to what lies under it, turned into metres straight down, is how deep the sea is there, and where it is shallower than 0.6 m a line of foam forms, crossed by lines that run in and broken by a noise of the place (`ShoreFoam` in `shaders/reflect.hlsli`, held by `test_style`). Nothing is drawn for it on the map, so every wall, beach and boat has it; B's calm sea has a thinner line.
- **Built pieces of parapet** (2026-12-06): the pieces of the mole's parapet were plain boxes. Each is now a wall under a coping a hand wider and lighter, with a pier at each end (`harbour.parapet_piece`, `MOLE_WALL` cap and pier); the coping is inside the wall's 0.9 m, so what the body climbs is unchanged.
- **Cheeks that follow the stair** (2026-12-06): the walls beside a flight were a box each 1.2 m, each 0.85 m over the higher of its ends, so they rose in square blocks against the line of the stair. Each piece is now a solid whose top slopes from one end to the other at the height of the flight there, under a coping drawn a little wider and lighter (`edges.cheek`); the pieces meet, so a cheek reads as one wall. The route and walk tests are unchanged.
- **Nets that hang** (2026-12-06): the poles round the net loft were a black slab and the fair's rack an orange plank wall, both solids of P1. The solids stay as they were (same place and height: the route test caught a body over them when they were 0.25 m lower), now in the colour of nets packed close; round tarred poles, a rope that sags between them with cork floats, and nets hung in strips that end at their own heights stand in front of them and behind them (`roofs.hung_net`, `spec.NETS`). In B a strip in four is gone and the rest are torn short; the rack stands on trestles of raw timber.
- **Dressed stone on the quay and the mole** (2026-12-06): the quay's face was the stepped edge of the ground's half-metre cells and the mole a row of plain boxes. Both faces are now courses of stone blocks (`harbour.courses`, `spec.QUAY_STONE`): each course's joints halfway along the blocks under it, each block its own tone, small gaps for the joints, darker and greener under the weed line; the quay has a coping over its stepped edge. Drawn, not solid: what is walked is unchanged.
- **Boats with hulls** (2026-12-06): the boats of the harbour were slabs with a stick. They are now lofted hulls (`island/parts/boats.py`): eleven sections from a transom to a pointed bow, the gunwale rising toward both ends, a painted strake over a dark bottom, the inside and a rail; the moored boats of A carry a mast and a sail furled on its boom, every second one a wheelhouse; the wrecks of B are sunk and heeled with a broken mast; the boatman's skiff and the fair's boats on the raft use the same hull.
- **Nothing floats on the mole** (2026-12-06): the fair's paper lanterns were lit boxes hanging in the air. They are now round lanterns on short strings from a rope that sags between poles on the harbour side of the mole (`spec.MOLE_LANTERNS`). The gulls' nest of B sat over the middle of the walk at the height of the parapet; it is moved onto a piece of the parapet.
- **The open sea behind the harbour** (2026-12-06, DESIGN 7): the mole hid the sea from the quay and the pier: its walk was 2.3 m and its parapet 3.05 m, over the eye on the pier (2.6 m). Its walk is now 1.6 m and its parapet stands in pieces (3 of every 7 segments), so the open sea and the sky are seen over it and between the pieces. 1.5 m was tried first: 0.50 m over the rocks of the east cove, neither a step (0.45) nor a clamber, so B lost its way onto the mole; at 1.6 m it is a clear clamber. Its height, width and parapet live in `spec.py`; the finds on it follow `MOLE_TOP`.
- **The long swell of A, the calm of B** (2026-12-06, DESIGN 6.6, 6.5): A and B had the same sea, against the design (a long swell before the storm, a calm after the rain). The sea is now its own wave field: two long waves of 31 and 19 m from the open sea and four short ones across them, each running at the pace of a deep-water wave of its length, faded out where it is shorter than eight pixels; `[lighting] sea_a` and `sea_b` set how much of it each moment has. White crests only on the high swell.
- **The town in the water** (2026-12-06, DESIGN 6.6): a second drawing of the scene for the reflection cost too much, and the sky alone read as cheap. The water now walks its reflected ray through a copy of the picture and its depth (screen-space reflections, `shaders/reflect.hlsli`): the town, the boats and the mole show in the sea, the canal and the pools, moved by their waves, with the sky where the ray leaves the screen. Chosen over a reflection of the sea plane alone, which would not hold for waves or for water at other heights. The march costs about 0.08 ms at 1578 x 884 (the water pass 0.38 ms without it, 0.46 ms with it, the copy included). `test_style` holds its planes to `Projection.h` and its walk to the fog's reach.
- **Soft banks instead of balls** (2026-12-06, DESIGN 6.3): played, the puffs of the banks read as a heap of heavy balls. The banks are now shaped by 3D value noise read round the horizon, flattened, denser lower and fading at a wandering top, so that their edge billows by itself as in the backgrounds of the references, and lit softly from a bright top to a shaded foot. The puffs, their ring noise and `atan2` in the test shim are gone.
- **The sea mirrors the sky** (2026-12-06, DESIGN 6.6): the references want a mirror sea. The sea now reads the whole sky along the reflected ray (`SkyContent`, shared with the sky pass), with its clouds, banks, stars and the Milky Way, and its swell tilts it a quarter as much as before (`SEA_SWELL`). Stars in it keep the size of a pixel of the view, which a flat mirror keeps. Only the sky is mirrored; the town and the boats are not.
- **Cumulus and the Milky Way** (2026-12-06, DESIGN 6.3): played, the painted layer read as plain, without the dream of the references. The horizon now carries banks of cumulus drawn as a painter draws them, round puffs on one outline with a few towers, each lit as a ball in two steps with a rim, a far bank in the haze and a near one; the high layer is kept thinner. The night of B gets the Milky Way, hidden by the banks with the stars. `test_style` holds the banks to the foot of the sky and the band to its great circle.
- **Clouds and stars** (2026-12-06, DESIGN 6.3): the sky has painted clouds in both moments, banked toward the horizon and lit by the sun of A or the moon of B, and stars with a rare falling star in B (`shaders/sky.hlsli`, `[lighting] stars_b`, `sky_clouds_a`, `sky_clouds_b`). The octaves of the noise are turned against each other so that the cells of value noise do not show as blocks.
- **The look of the two moments** (2026-12-06, DESIGN 6.4, 6.11): the direction agreed from reference pictures: dreamlike light carried by sky, sea and air, the forms simple. A gets a deep blue zenith over pink and gold; B begins after the rain, a cleared indigo sky with a few drops. Only colours and amounts so far; clouds, stars and the mirror sea are next.
- **The figure at the pier end** (2026-12-06): played, the child was not drawn at the start. The looks of the whole island (503 objects) filled the table of objects drawn one by one (512) before the figure was put in it. A thing is now drawn as its look only within 30 m of the camera (`kLookDistance`), else as its box; the table holds 1024 and warns once when full; a test keeps the things to half of it from beside any thing.
- **Looks of every thing** (2026-12-06): the looks of the sample extended to all things and to the big things carried (town file version 11: parts per big thing). A mark read on a wall (chalk drawings, the names in the crypt, the plaque of the arch) is drawn on the face of the nearest wall within 2.5 m, on the side the reader stands; chalk 3 moved 2 m to have a wall in reach. The preview draws a tilted cylinder along its turned axis and tilts a box with the game's sign.
- **Looks and names of things** (2026-12-06): played, a thing drawn as its box could not be told for what it is. A box of a thing may now carry a look, parts drawn in its place (town file version 10, `island/parts/looks.py`), while the box stays what is solid and reached; the crate, the crew list and the carving are the first. The prompt names the thing over its key (`ThingDef::label`, in Japanese from the table).
- **The first minute** (2026-12-06, DESIGN 10.6): the boatman stands in his skiff beside the pier in B; his line is heard at the start (`Things::Hear`), wherever the body is, and written on the page of the lighthouse, so the notebook opens with an unread mark. Heard, it counts as read, so the embers do not lead to him. The windows of the lock keeper's hut are lit in B and seen past the heap from the first frame (`tests/test_firstminute.cpp`).
- **The lantern rule in the solver** (2026-12-06, closes KI-50): each cell of the route flood is reached with the lantern in the hand or set down at the spot of the stage. In the hand the body switches anywhere it stands; set down, only with the feet inside its circle (`Lantern::LetsSwitch`); it is set down within reach of the spot in A and taken up within reach, never into a fall. Every stage still holds for both bodies, so the island is solved under the rule of the game; the test takes about 120 s instead of 70 s.

### Why

- An open island, not a road (2026-12-03): the first plans were a walled town with puzzles in series. An open island where every act is possible from the start makes knowledge the only key and exploration the game.
- Platforms and walls (map v5, 2026-12-04): the first blockout was corridors on a soft height field, walked through in half a minute. Heights that speak (step, ledge, wall) and roofs as a second street need floors and walls.
- Tests without a GPU: a single developer cannot play every corner after every change; a solver and the real body in tests catch what play would miss.

### Next

- The harbour slice ([Design](docs/DESIGN.md) 8.1, 12): the switch tied to the lantern, big things on slots, the ledger in the game (KI-19), the first minute, feedback, a short ending of Q1.
- A build with MSVC, played on the tested laptop, and a first video.

### Risk

- Most of the code has been compiled with g++ only; it has not been built with MSVC, played or timed on a GPU (KI-29, KI-23, KI-17).
- The island is checked thoroughly, but there is little play yet.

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
| KI-29 | The feel of the body and the figure have not been played or built with MSVC; they may feel heavy or floaty or cost frame time. | Play E-38 in [Build](docs/BUILD.md) and tune `[player]`. |
| KI-23 | The rain's last pass (sea, halos, rills) has not been seen; `rain.hlsl` has not been compiled with fxc. | Play E-37 and tune `[rain]`. |
| KI-17 | Shadows, lamps, the first frame and the map have not been seen in the game. | Play E-1, E-21, E-22 and tune `[lighting]`. |
| KI-19 | B is written by hand in the town file instead of computed by the ledger. | Big things on slots now follow the ledger (`Carry`); the props and things of B are still written by hand. Move them to slots where a puzzle needs it. |
| KI-30 | The walker of `tests/test_town.cpp` hops once where a ground facet is too steep to walk. | Remove the hop when the ground there is rebuilt. |
| KI-43 | Tiled roofs can be stood on; the design says the body slides off. | A slide that reads the polygon's kind, with a test. |
| KI-45 | The map has no ring for places a clue speaks of. | Draw a ring once the clue is read, with a test in `tests/test_map.cpp`. |
| KI-47 | The ground is about 75,000 triangles; each moment's batch about 130,000. | Merge nearly flat cells away from the ways; read the GPU time at the quay. |
| KI-49 | In A at the stall stair portal, Tab can put the body inside the fill of B: `PushOut` only moves a ball out of a surface it touches. | A test for a point inside a closed solid in the layer guard. |
| KI-10 | A fall returns to the last place stood still, which may be just before a jump that keeps failing. | Decide from play. |
| KI-08 | `build.yml` (MSVC) has not run on a hosted runner. | Run it once on the release revision, then add a badge. |
| KI-07 | Most logic tests build without `/WX`. | Turn it on test by test. |
| KI-01 | Shaders are compiled at run time. | Precompile for the release build. |
