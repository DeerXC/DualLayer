# Changelog

What was made, by milestone, and the open problems. An entry is one line: what was made, its date and where it is described (a DESIGN section, a document, a file); why it was made is in that place and in the commit's body. Entries before 2026-12-08 were long and are kept whole in the history of this file (`git log -p CHANGELOG.md`).
Entries before 2026-12-17 point to the sections of the design of two worlds, kept as the tag `design-v1` (`git show design-v1:docs/DESIGN.md`).

## m2-layers (in progress, since 2026-11-17)

### Made

- The switch and the lantern. Two moments with a mask on every polygon, Tab with a ripple, a refused switch, and the lantern's circle that keeps a sphere of A in B.
- The walking body. Three balls against a triangle grid with step up, clamber and forgiveness; the traveller, a VRoid character skinned on the GPU, moved by clips at three paces with states and foot IK.
- Light and look. Sun and moon shadows, 32 lamps a frame, a float picture graded in one last pass with bloom, halos and glints, and rain in B sheltered by the moon's shadow map.
- The rules of the world. Things opened, pushed, taken, given and read with their trace in B, the ledger, the notebook, help, the map and device-loss recovery.
- The island. One generator in Python (`tools/dlmap.py`) with every district as floors at several heights and about 130 things to find; questions 1 to 3 built as acts in A, and the cellar of question 4.
- Proof without a GPU. 33 C++ logic tests, the map tool's Python tests, a route solver with two bodies, every stair walked by the real body, and `tools/check.ps1`.

- The lantern rule and preparing the future: the switch belongs to the lantern, big things and slots, P1 the planks, P2 the olive, P3 the box above the tide line, the lantern rule in the solver (2026-12-06, DESIGN 3.1, 3.10, 8.1; closes KI-50)
- Japanese: a face for Japanese and the Japanese text (2026-12-06, closes KI-40)
- Nothing hangs in the air: a rule of the plan (2026-12-06, DESIGN 7.10)
- Harbour dressing: what floated in the harbour, lamps, the crane and the crates of the quay, built pieces of parapet, cheeks that follow the stair, nets that hang, dressed stone on the quay and the mole, boats with hulls, nothing floats on the mole, the open sea behind the harbour (2026-12-06, DESIGN 7)
- Sky and sea: foam at the shore, the long swell of A and the calm of B, the town in the water, the sea mirrors the sky, soft banks instead of balls, cumulus, clouds, stars and the Milky Way (2026-12-06, DESIGN 6.3, 6.6)
- The look of the two moments (2026-12-06, DESIGN 6.4, 6.11)
- Looks: the figure at the pier end, looks and names of every thing (2026-12-06)
- The first minute (2026-12-06, DESIGN 10.6)
- Portofino, stylised (2026-12-07, DESIGN 6.9, 6.12)
- A hand-made near town (2026-12-07, DESIGN 6.9, ARCHITECTURE, Hand-made art)
- One basin: a shorter pier, a gangway to the mole (2026-12-07)
- The harbour office by hand (2026-12-07, DESIGN 8.1)
- The heap is the corner house's fall (2026-12-07, DESIGN 7.12)
- Piers beside the arches (2026-12-07, DESIGN 6.12)
- A quay level to its edge (2026-12-07)
- The grip (2026-12-07, DESIGN 3.7 and 7.4)
- T2 on a landing (2026-12-07, DESIGN 8.1)
- One shape for the office (2026-12-07, ARCHITECTURE, Hand-made art)
- A parts library for the hand-made fronts (2026-12-07, ARCHITECTURE, Hand-made art)
- One map per piece (2026-12-07, ARCHITECTURE, Hand-made art)
- A measure of the town's cost (2026-12-07)
- The town's batch in squares (2026-12-07)
- A budget for the occlusion map (2026-12-07, ARCHITECTURE, Hand-made art)
- No copy of the batch on the CPU (2026-12-07)
- The second street in A and B (2026-12-07, ARCHITECTURE, Hand-made art)
- The art along the quay row (2026-12-07, ARCHITECTURE, Hand-made art)
- Occlusion and own normals for the art (2026-12-07, ARCHITECTURE, Hand-made art)
- The slice's art in the game (2026-12-07, ARCHITECTURE, Hand-made art)
- The quay row over its lanes (2026-12-07, DESIGN 6.12)
- Ink on silhouettes, a paler wash (2026-12-07, replaced by the town without ink lines, 2026-12-10)
- The style frame: the quay row of Procida (2026-12-07, replaced by buildings as plain volumes, DESIGN 6.12)
- One prototype: Procida (2026-12-07, replaced by buildings as plain volumes, DESIGN 6.12)
- A pier of timber (2026-12-07)
- Tie beams for the nests (2026-12-07)
- Crates pushed by hand (2026-12-08, DESIGN 3.6, 8.3)
- The sea gate by hand (2026-12-08, DESIGN 8.1, Q1)
- The quay row aged in B, the sea stair's lamp dark (2026-12-08, DESIGN 6.12)
- A bake in seconds (2026-12-08)
- passage_w square to its arch (2026-12-08)
- A frame for comparing pictures: --shot and `same.py frame` (2026-12-09, src/main.cpp, tools/same.py)
- Models in one file per pass (2026-12-10, ARCHITECTURE, src/render/ModelsInternal.h)
- StateGuard puts back every slot the passes use (2026-12-10, src/render/StateGuard.h)
- F5 compiles the shaders again (2026-12-10, src/render/ModelsShaders.cpp, src/render/Overlay.cpp)
- Shader numbers of the style in [lighting] (2026-12-10, config/default.ini, shaders/frame.hlsli)
- sRGB colour textures with mips, read once each (2026-12-10, ARCHITECTURE Materials, src/render/TextureCache.h)
- Materials: base colour, cutout, two sides, and --material-test (2026-12-10, ARCHITECTURE Materials, src/render/Material.h)
- A cooker of skinned characters (.vrm, .glb) into the game's own file, and a test figure (2026-12-10, tools/skin/cook.py)
- Skin file reader and the pose on the CPU: joints into skinning matrices (2026-12-10, src/render/SkinModel.h)
- GPU skinning: a joint palette in a constant buffer, skinned shadows, and --skin-test (2026-12-10, ARCHITECTURE Skinned characters, src/render/ModelsSkinned.cpp)
- Character light: the town's stepped sun on the texture, a rim of its own, the face lit as a sphere (2026-12-10, DESIGN 6.7, ARCHITECTURE Skinned characters, shaders/models.hlsl PSCharacter)
- --skin-file: a cooked character stands at rest in the place of the test figure (2026-12-10, ARCHITECTURE Skinned characters, src/main.cpp)
- --player-skin: a cooked VRoid character is the traveller, in a base pose with the arms down, at the body's feet and heading (2026-12-10, ARCHITECTURE Skinned characters, src/app/Gpu.cpp)
- The traveller made in VRoid; motion as clips under layers of code (2026-12-10, DESIGN 6.7)
- Clips for the traveller: Mixamo idle, walk and run retargeted offline, slerped, blended by speed, the cycle moved by the metres walked (2026-12-10, ARCHITECTURE Skinned characters, tools/skin/clips.py, src/render/SkinClip.h)
- Three paces: walk (Ctrl turns it on and off), jog, sprint (Shift); an optional sprint clip (2026-12-10, docs/BUILD.md Keys, src/scene/Player.h, src/render/SkinClip.h)
- The sprint clip; each pace shows its own clip (the blend anchored at the paces); sprint 6.0 m/s (2026-12-10, ARCHITECTURE Skinned characters, config/default.ini)
- The traveller's states (ground, air, landing, clamber) cross-faded over the clips, and two-bone foot IK on steps (2026-12-10, ARCHITECTURE Skinned characters, src/render/ClipStates.h, src/render/FootIk.h)
- The cooked traveller is the default ([player] skin), the test figure stands in when it is missing; the figure built on the CPU removed (2026-12-10, ARCHITECTURE Skinned characters, src/app/Gpu.cpp)
- Character light fitted to the town: muted texture colour, the sky's colour in the shade, a soft terminator, lamps without rings on the body (2026-12-10, DESIGN 6.7, ARCHITECTURE Skinned characters, [lighting] character_*)
- A contact shadow under the traveller's feet (2026-12-10, DESIGN 6.7, ARCHITECTURE Skinned characters, [lighting] character_contact_*)
- The town without ink lines; the style aims at air, light and colour (2026-12-10, DESIGN 6.10, 6.12, 14, [lines] amount)
- A float picture graded in one last pass (2026-12-10, ARCHITECTURE "The last pass", DESIGN 14)
- Bloom (2026-12-10, ARCHITECTURE "Bloom", `[bloom]`, DESIGN 6.10)
- The lantern's light: halos as glow in the air, a breathing flame (2026-12-10, ARCHITECTURE "Halos", DESIGN 6.7)
- Glints and lamp streaks on the water, a low moon for the sea of B (2026-12-11, ARCHITECTURE "Glow on the water", DESIGN 6.6)
- Scene colour from a palette of each moment: light and materials from the key frame, one warm accent, the grade without hue (2026-12-11, DESIGN 6.4, 6.9, 6.10, `tools/map/island/palette.py`, town file version 15)
- The sky as the main light: the shade lit by the sky's zenith, a denser navy sky in B, a darker horizon in A, the grade's white tints removed (2026-12-11, DESIGN 6.3, 6.10, `render/LightingSettings.h` `SkyLightOf`, town file version 16)
- Small sharp lamp reflections: pools at the lamp's foot, narrow broken images on water and wet stone (2026-12-11, DESIGN 6.6, 6.10, `[lighting] lamp_pool`, `wet_lamps`)
- The value plan in the light: a darker near town, a thick haze of distance and a low moonlit mist over the harbour, a weaker lantern on near stone (2026-12-11, DESIGN 6.3, 6.10, `[lighting] mist_from`, `mist_depth`, `mist_light_a/b`, palette `fog`, `mist`)
- The camera: framed shots at overlooks, the opening and landmarks, chosen on mock framings; the follow camera, 4.0 m at 55 degrees, swung up and widened toward 70 where a wall pulls it in (2026-12-11, DESIGN 3.7, `scene/FollowCamera.h`, `[camera]`)
- The lock keeper's hut by hand: its solids from spec.HUT (a true hip roof, a bed and a stove, a window by the door toward the pier), lime wash on rubble, a lived-in room that keeps P3's tide line (2026-12-11, DESIGN 8.1, `island/solids/hut.py`, `art/harbour/hut.py`)
- Blender's copy of the game's light removed: materials are one unlit colour, a piece is judged by its game shots in A and B (`harbour.ps1 -Shots`, `tools/shots.py`, `spec.ART` views) (2026-12-11, DESIGN 6.9, 14, docs/BUILD.md)
- The lock keeper's hut simplified to plain volumes: a smooth hip roof, a warm wall, quiet trim of the wall's tone, a grey blue at its shutters and door; B keeps the general chroma cap for trim; the storm line outside, the corner ruin's too, the harbour's 1.25 m (2026-12-11, DESIGN 6.12, 8.1, `art/harbour/hut.py`, `second.py`)
- The harbour office simplified: a smooth roof, trim a step lighter than the wall, grey teal doors and shutters as the one contrast of hue (palette role trim); one storm line for the harbour (2026-12-11, DESIGN 6.12, `art/harbour/office.py`, `palette.py` chroma_of, `spec.ART harbour storm`)
- The quay row simplified (the row, the houses on the arches, the walked houses and the sheds): trim of the wall's tone, one band, smooth roofs, each house its own contrast of hue, plain awnings; the office's window shared through the kit (2026-12-11, DESIGN 6.12, 8.1, `art/harbour/look.py`, `second.py`, `kit.py`)
- The storm's line of B on every standing front of the second street: the walked house and the first shed of both moments, the standing end of the second shed's ruin; the ruins' band 0.9 to 1.25 m over the quay as on the row (2026-12-11, DESIGN 6.12, `art/harbour/second.py` storm_line)
- The harbour slice step 1: P1's planks apart, T3's lost end as the ledger leaves it (tarred bents stand), T2's grip with larger rings and the crate's stone, the ending of Q1 (the turn to B, a framed shot from the town file, version 17, and his south windows lit) (2026-12-11, DESIGN 8.1, 8.2, 3.7, 14, `scene/FramedShot.h`)
- The ground's numbers moved out of the code into `island/land.py`; the height field is made in three named stages; the town file is byte for byte the same (2026-12-11, DESIGN 7.13, 14)
- Gaps beside the harbour's road closed: the quay's ground level out under its coping (no saw-tooth at the sea edge), the slots that a house's cut left beside a way filled to just under it; the hall shrine on the lane wall that stays (2026-12-11, DESIGN 7.13, `island/land.py` QUAY_LEVEL, BESIDE)
- The ground's colour decided as a control map in the terrain's shader, with brush edges; paths, slow variation, terrace walls and plinths chosen on paper previews; the relief left open (2026-12-12, DESIGN 7.13, 14 The ground)
- The relief's direction chosen on paper previews: a hand-placed skeleton of ridge and gully lines, tiers, strata on the rock, exaggerated (2026-12-12, DESIGN 7.13, 14)
- The ground's control map: the kinds of ground at 0.25 m in the town file (version 18), drawn in the terrain's shader with brush edges, A and B colours per kind, scrub patches and greyer grass high; the per-cell colour noise and its materials removed (2026-12-12, DESIGN 7.13, `island/ground.py`, `render/GroundMap.h`)
- The relief: a skeleton of ridges and gullies on the capes, off the town, 5 m tiers and strata, exaggerated, with no noise; the town on the smoothed ground, the harbour slice held at its heights (2026-12-12, DESIGN 7.13, 14, `island/land.py`, `island/terrain.py`, `island/ways.py` SLICE_HINTS)
- The north lanes drawn again with their ground: one bowl to the north landing, ridges at both ends, the lanes on its lines of equal height; one random generator per lane side for the houses (2026-12-12, DESIGN 7.13, 14 The ground step 8, `island/land.py`, `island/ways.py`)
- The summit drawn again with its ground: a notch at the saddle, the summit 6 m higher by the crag (lighthouse floor 40 m, cottage 34.8 m), the road a bend longer round the east, the keeper's path outside it, the tower on a stone terrace wall, the notch without tiers; one random generator per fill zone (2026-12-12, DESIGN 7.13, 14 The ground step 8, `island/land.py`, `island/ways.py`)
- The church headland drawn again as a citadel rock: coves cut 14 m on three sides, the main ridge on the west cape only, the north-west spur gone; a view corridor from the square to the lighthouse; a wall of their own for the grave candles; one random generator per olive; each gate post on its own floor (2026-12-12, DESIGN 7.13, 14 The ground step 8, `island/land.py`, `island/spec.py`)
- Game shots in one run with the window hidden: --shots LIST, used by `tools/shots.py` and `same.py frame`; pictures equal to --shot pixel for pixel (2026-12-12, `src/main.cpp`, docs/BUILD.md)
- A body standing on a slope stays where it is: ground pushes a body on the ground straight up, by depth / n.y (2026-12-12, `src/scene/Player.h` ResolveBody, `tests/test_player.cpp` 12)
- Every random draw of the island seeded by what it makes: houses by their place, fill and plants by their grid cell, cypresses and rubble by name; one re-roll of house looks, falls in B and trees; a line of sight from o3 to the church (2026-12-12, DESIGN 7.10, `island/geo.py` seeded, `tests/test_island.py`)
- What moved: `dlmap build` keeps a snapshot of the island and prints, by district, what moved since the build before; `dlmap moved` lists every house, plant, find and prop added, removed or moved, and the 4 m cells drawn differently (2026-12-12, DESIGN 7.10, `tools/map/moved.py`)
- Every find stands on what holds it: the floor of the plan under its place, or a floor it names (a roof, the mole, the upper hall, the crypt); no height in the table of finds; 49 finds moved, 21 by 0.3 m or more, and the hall shrine 0.35 m (2026-12-12, DESIGN 7.10, `tools/map/island/finds.py` settle)
- A mesh that follows the ground: a restricted quadtree of squares merged within 2 cm on land and 0.3 m on the deep sea bed, edges stitched at their midpoints; no crack or T-junction (4,693 edges before), 66k triangles as before; a test that no edge inside the land is used once (2026-12-12, DESIGN 14 The ground step 4, `island/ground.py`, `island/land.py` MESH)
- The cost measured with the window hidden: --perf LIST OUT, used by `tools/perf.ps1`, one run for every view, paced to the panel; GPU times and memory equal to those of the shown window (2026-12-13, `src/main.cpp`, `tools/perf.ps1`, docs/BUILD.md)
- Terrace walls: the steps of the terraces built as dry-stone walls with a pale cap and a shaded foot, 363 m in 84 pieces, the ground's vertices of each step pulled into its wall; the capes' tiers stay rock (2026-12-13, DESIGN 7.13, 14 The ground step 5, `island/parts/terraces.py`, `island/land.py` TERRACE_WALL)
- Cliffs as rock faces of their own: 26 cliffs built from lines of equal height in beds of 1.1 m with a set-back seam, sharing every vertex with the ground; the strata leave the height field (2026-12-13, DESIGN 7.13, 14 The ground step 6, `island/parts/cliffs.py`, `island/land.py` CLIFF; closes KI-47: the ground 60.8k triangles and the faces 14.6k, measured at +0.03 to +0.05 ms of GPU)
- Plinths: the houses of the plan no longer cut the ground round them and stand on a stone plinth of 0.6 m all round, the 9 over a drop of more than 2.5 m on a foot of rock in beds; a check that every plinth meets the ground (2026-12-13, DESIGN 7.13, 14 The ground step 7, `island/parts/houses.py` plinth_line, `island/land.py` PLINTH)
- A lost device recovers again: every GPU object of the renderer is released before the device is made again, Draw puts back the ground's slots t7 and b6, a failed resize makes the device again; the game check presses F9 (`--reset-key`) (2026-12-13, ARCHITECTURE Device recovery, `tools/check.ps1`)
- The ink-line pass removed: its shaders, settings, pass, timer slot and tests; the depth view stays for the halos and the rain; the pictures equal pixel for pixel (2026-12-13, DESIGN 6.10)
- Faster checks: `dlmap check` 38 s to 10 s (a sorted search for what floats), the logic tests side by side 290 s to 156 s; dead renderer paths, themes and map keys removed; TownSession, Town.h and Player.h split by job (2026-12-13, docs/ARCHITECTURE.md, `tests/run_tests.ps1`)
- The lighthouse in grey weathered stone, so it reads unlit at night from the first frame (2026-12-13, DESIGN 6.3, `tools/map/island/parts/lighthouse.py`)
- The game check played hidden: `--play SCRIPT OUT` runs the game in a hidden window in fixed steps with the keys of a script and writes its reports of the state; `tools/check.ps1` no longer takes the focus or presses real keys (2026-12-13, `src/app/Script.h`, docs/BUILD.md)
- The market's look in Blender, first house: stall_w built from the harbour's kit on the plan's footprint, eave and roof (its solid the collider), A and B; the kit holds the palette and the fading of B; `harbour.ps1 -Area` (2026-12-13, DESIGN 6.12, 12, `art/market/look.py`)
- The market's buildings in Blender: stall_e, the market hall (arcade, loggia, roof, clock turret, outside stair) and the fallen house (A whole, B stumps and rubble), each on its plan solid as the collider; the market's occlusion at a coarser texel, the town's map stays 4096 (2026-12-13, DESIGN 6.12, `art/market/`)
- The market's ground in Blender: the square paved in limestone slabs with a pale band from the sea stair to the hall's arch, the orchard's terraces faced in dry stone (their solids the collider); B greyer, slabs gone and lifted, stones fallen (2026-12-13, DESIGN 7.13, `art/market/ground.py`)
- The market's things in Blender: the fair's four stalls in A (counter, striped awning, fruit, stock; the generator's counters the collider), a fallen pole and board at two of their places and weeds in the paving in B, grass on the orchard's terraces (2026-12-13, DESIGN 6.12, `art/market/props.py`)
- The art may draw an area's ground (spec.ART ground): the market's ground and rock are colliders, its gentle ground drawn by the art through the terrain's shader, its steep ground and rock faces as beds of limestone (2026-12-13, DESIGN 7.13, `art/market/terrain.py`)
- The market's rock in A: the ground the map of the kinds draws as rock is bedded rock too (it read as smooth slopes of the rock's colour), cut on the generator's beds, one bed leaning back and the next overhanging, flush where it meets the ground; 28,348 triangles a moment (was 33,616) (2026-12-13, DESIGN 7.13, `island/ground.py` drawn_as_rock, `art/market/terrain.py`)
- Rock in beds everywhere it is drawn: the cliffs' faces and the ground the map of the kinds draws as rock cut on beds thin or thick by chance, leaning back and overhanging in turn, bending with a slow wave, drawn over the plan's surface as collider (steep rock only); the market keeps its Blender rock, which read better there (2026-12-13, DESIGN 7.13, `island/parts/beds.py`)
- The detail of the slopes: a swell on the gentle open ground off the ways and houses, and boulders at the foot of the rock (2026-12-13, DESIGN 7.13, `terrain.detail`, `island/parts/boulders.py`)
- The mountain paths: no box walls on the hill ways but at a shrine, a kerb of dry stones where the ground falls, pebbles beside the tread (2026-12-13, DESIGN 7.13, `island/parts/edges.py` path_edges)
- The whole-map check of the terrain: the ground beside the ways and houses drawn by the shader, the beds growing out from 1 to 2.5 m off them; the market's ground baked again (2026-12-13, DESIGN 7.13 and 14, `beds.built_clear`)
- The harbour office's two rooms by hand: the ground floor of the crew list and the upper room of the office copy, A and B, their furniture as solids (2026-12-13, DESIGN 8.1, `art/harbour/office.py` rooms)
- The net loft of P1 by hand: tarred boards on the first shed's roof, nets on hooks, the mending bench and the basket of floats (colliders), the fair's nets across the door in A; in B the nets fallen round Mira's letter, the door half open; boards take the occlusion map; a place on the map (2026-12-14, DESIGN 8.1, 14, `art/harbour/loft.py`, `island/parts/roofs.py` loft)
- The market hall's solids in `island/solids/hall.py` (the town byte for byte as before), and its upper hall as the fair committee's room: cupboard of ledgers, trestle of bunting, bench under the notices (colliders), A and B; the gables closed inside (2026-12-14, DESIGN 6.12, `art/market/hall.py` room)
- The keeper's cottage on the summit by hand (new art area `summit`): its solids in `island/solids/cottage.py` (colliders), the child's room with the chalk map, A and B; in B the south slope fallen inside, the gables standing; the loft and the cottage at a coarser occlusion texel, the town's map back to 4096. 2026-12-14, DESIGN 6.12, 8.5
- The lighthouse by hand over the generator's tower (its collider): stone courses, the red band, corbels, oak treads with a rope rail, the lamp room's lens and lectern, a copper roof; in B rust, broken panes, the door fallen, gulls on the gallery. 2026-12-14, DESIGN 6.12, 14
- The church and its porch by hand (new art area `church`): the nave's walls and the porch in `island/solids/church.py` (the town byte for byte as before), lancets, the rose, a painted niche and trusses inside; A garlands, B candles in the windows and a lamp by the door. 2026-12-14, DESIGN 6.12
- The bell tower by hand: its walls in `island/solids/tower.py` (the town byte for byte as before), dressed stone, belfry arches, a tiled pyramid and cross; inside oak steps round the well, the bell on its headstock (A bronze, B green). 2026-12-14, DESIGN 6.12
- The crypt and the bell stair's cellar by hand over their boxes (their numbers moved into spec: `CRYPT_HALL`, `BELLSTAIR` wall; the town byte for byte): a ribbed vault and the names of B; the crates of A and the pit of B. 2026-12-14, DESIGN 6.12
- The fifteen plain houses in the kit (new art area `houses`: the hall lane, the north lanes, the mule road, the fill), their look by a rule, the market's house parts shared in `art/harbour/planhouse.py`; every building of the plan now drawn by art or by hand. 2026-12-14, DESIGN 6.12
- The town's occlusion map in BC4 (43 MB on the GPU, was 85 MB), its mips made on the CPU; the church's lamp of B by its door moved from a literal in the air into the art's lantern (`solids/church.py` DOOR_LAMP). 2026-12-14, DESIGN 14
- The audit of sense: three rules over the built town (stands, hangs, steps) and a walk of every way; 54 findings and 113 pictures, to be fixed at their source (2026-12-14, DESIGN 7.10, `tools/map/island/sense.py`, `tools/walk.py`)
- Lines and hooks on what is drawn: a mount finds the drawn wall by a ray (the art's included), a line's free end gets a post, the fair's lines are data; the audit's `stands` and `hangs` rules gate `dlmap check` in place of the one-neighbour rule (2026-12-14, DESIGN 7.10, `tools/map/island/drawn.py`, `spec.HANG`, `spec.FAIR_LINES`)
- Stairs a mason could build: equal risers from the ground's own climb, treads that share their edges round a curve, one width a flight; the audit's `steps` rule gates `dlmap check` (2026-12-14, DESIGN 7.10, `parts/blocks.py flight_treads`, `land.STAIR`)
- Roof terraces that read as floors, benches only on level ground: tile joints on the two walked terraces, an overlook's bench where the ground is level; the audit's `roof` rule gated, all four gated with none open (2026-12-14, DESIGN 7.10, `art/harbour/second.py`, `spec.BENCH`)
- Open windows on the lock keeper's hut in A: its south casements swung into the room (2026-12-14, DESIGN 7.13, `art/harbour/hut.py`, `kit.casement_ajar`)
- Broken windows on every house of B: a shutter leaf hanging askew, a hole without its glass, on the houses of the lanes and the market (2026-12-14, DESIGN 14, `art/harbour/planhouse.py`, `kit.window`)
- A fallen balcony on the harbour row in B: the pier house's lies broken under its scar, the store's still hangs (2026-12-14, DESIGN 14, `art/harbour/kit.py balcony_fallen`)
- The decay kit of B by value and shape: patches a share of the wall's value, weeds as blades, a shutter hanging askew, a hole without glass, on the harbour row (2026-12-14, DESIGN 14, `art/harbour/kit.py weather`)
- Lanterns at the doors of the church and the lighthouse: a pair on brackets from the drawn wall, lit in A, dark in B; what the refit left open is listed (2026-12-14, DESIGN 7.13 and 14, `spec.DOOR_LAMPS`)
- Plaster fallen at the foot of the harbour row in B: ragged patches of bare render with their rubble under them; the rest of the decay is open (2026-12-14, DESIGN 14, `art/harbour/kit.py weather`)
- Open windows on the office in A: glazed leaves swung into the room, the hole air (2026-12-14, DESIGN 7.13 note on windows, `art/harbour/kit.py window ajar`)
- A lamp in every room that is entered: five lamps on chains hung from the drawn ceiling, lit in A, dark in B but the sanctuary's (2026-12-14, DESIGN 7.13 note on rooms, `spec.ROOM_LAMPS`, `parts/scenes.py room_lamps`)
- The rock as a smooth mass with rocks of a kit set into it: the pushed beds and the look by noise (value by height, streaks, drift, contact shade, dark way edge) are removed (2026-12-14, DESIGN 7.13, `parts/beds.py`, `land.KIT`, `land.ROCKS`)
- The office's upper room furnished to its size: a chart table, tall racks on the piers and the west wall, a chest of chart drawers, rugs, three trusses (2026-12-15, DESIGN 8.1, `spec.OFFICE` `upper_room`).
- The office's ground floor, the hut and the cottage furnished by the same rule: a piece as tall as the door, tall on piers, low under sills, a rug at the table (2026-12-15, DESIGN 8.1, `spec.OFFICE`, `spec.HUT`, `spec.COTTAGE`).
- The market's upper hall furnished as a meeting room: a press, forms in rows, a stack of forms, bunting in A (2026-12-15, DESIGN 8.1, `spec.HALL_UPPER`).
- Pews in the nave: six rows across it that face the altar, in place of six short benches (2026-12-15, DESIGN 8.1, `spec.PEWS`).
- A switch shades each moment on its own side only: a mask in the depth before each picture of the ripple, the pictures made with the frame's own, and a held switch (S) in `perf.ps1`; a switch from 4.1-5.4 ms to 3.0-3.3 ms (2026-12-15, ARCHITECTURE "The switch").
- The design rebuilt as one day in three moments, entered through Sora's photos, in place of the two worlds and the lantern; `docs/DESIGN.md` rewritten in English from it, the old design kept as the tag `design-v1` (2026-12-17, DESIGN).
- The cooker reads all that VRoid exports in VRM 1.0: the MToon part of each material, normal maps with their tangents worked out, the expressions as moves of the vertices, the spring bones with their colliders, and the look-at, in `.dls` version 3 (2026-12-17, DESIGN 6.7, `tools/skin/cook.py`).
- The lantern and the switch deleted: the lantern, its circle of A in B, the Tab switch and its guard; the game opens in A, B stays a developer view (`--layer B`, the held switch S) until its world goes (2026-12-17, DESIGN 3.1, 12.1, `scene/Moments.h`).
- A character is lit by VRM 1.0 MToon (shade colour, shading shift and toony, the sky made even, matcap, rim, normal map; the hair's emission lit as a highlight; the light's hue kept in part) and outlined by the game, in place of the town's light with a rim of its own (2026-12-17, DESIGN 6.7, `shaders/character_pass.hlsli`).
- A character's face: the expressions of VRM 1.0 by name, with their overrides, and a blink every 2 to 6 seconds, moved on the GPU before the skinning (2026-12-17, DESIGN 6.7, `src/render/CharacterFace.h`).
- Spring bones: hair, skirt and tie swing after the body by the VRM 1.0 formula on the CPU, kept out of their colliders, in the same joint palette (2026-12-17, DESIGN 6.7, `src/render/SpringBones.cpp`).
- The eyes turn toward a target by the VRM 1.0 look-at and its range maps; a cooked character shown by `--skin-test --skin-file` looks at the camera (2026-12-17, DESIGN 6.7, `src/render/CharacterGaze.h`).
- A prop is held by a joint as part of the character's mesh, carried by the GPU skinning; `--skin-prop JOINT` hangs a test box on the character of `--skin-test` (2026-12-17, DESIGN 6.7, `src/render/CharacterProps.h`).
- Tights drawn over the skin of the legs in five parts (skin by view, thinning by stretch, skin underneath, sheen, weave), by a mask that `tools/skin/tights.py` makes from two exports of the body texture and `cook.py --tights` puts on the body; skin file version 4, `[tights]` in the config (2026-12-17, DESIGN 6.7, `shaders/character.hlsli`).
- `Day`, all the progress of a game in one class, and its save as text read back by the INI reader, with tests; not yet wired into the game (2026-12-17, DESIGN 12.1, `scene/Day.h`).
- Talk data: `data/people.tsv` and `data/talk.tsv` (the lines DESIGN 3.11 quotes) read and checked by `Talks`, the entry picked from the `Day`, the lines baked into the glyph atlas, with tests; not yet wired into the game (2026-12-17, DESIGN 3.11, `scene/Talk.h`).
- The table of beats: `data/beats.tsv` with the opening and the ending of DESIGN 5.1 and 5.4, read and checked by `Beats` and played by `BeatRun`, with tests; not yet wired into the game (2026-12-17, DESIGN 5, `scene/Beats.h`).
- Sound, the core version: XAudio2 with three buses, the list of the sounds DESIGN needs with test tones until files are chosen, the ambience crossfaded by moment, a point source by distance, the volumes in `[sound]`, a WAV reader, tests and a silent `--sound-test`; not yet wired into the game (2026-12-17, DESIGN 10.8, `sound/Sound.h`).
- The live photos' pieces: a 512 x 512 target with its own copies for the water, the instant photo's grade with its look in `[photo]`, the queue that redraws one changed photo a frame, tests and `--photo-test`; the scene is not drawn into it yet (2026-12-17, DESIGN 12.1, `render/PhotoTargets.h`).
- The subtitle line and the portrait card: film subtitles with the name above and an instant-photo card left of the line, switched by face, a placeholder card, the list of the portraits, tests; not yet drawn by the session (2026-12-17, DESIGN 3.11, `render/Subtitle.h`).
- One island: B's world, its static batch (674,493 triangles) and collision mesh, its own models and materials, and the map's two sheets deleted; the town file holds A's world in both moments (59.4 to 38.5 MB) and B is only a second light (2026-12-17, DESIGN 6.4, 12.1, ARCHITECTURE One island).
- The night's torch: a point light at the traveller's hand, in B only, chosen with the lamps of the town as a moving group with its own scale (2026-12-17, DESIGN 3.7, `scene/Lamps.h` TorchLamp).
- The map without fog: the whole island inked from the start; the seen cells, the overlooks' reveal (town file version 20) and the markers' posts of light deleted (2026-12-17, DESIGN 10.4, `scene/MapMarkers.h`).
- Help without a compass: the embers, the H key with its beam and frame, and the gold handles deleted; `Guidance` keeps the goal and the time without progress for the notebook (2026-12-17, DESIGN 10.5, 10.9, `scene/Guidance.h`).
- The old art rules retired: the hue pull and tinted darks of the palette, A's pink-magenta sun (now a gold-orange sunset), the thick fog (half at about 150 m), the weaker halos of A, the warm cloud rims away from the light, the swell's white crests and the lamps' rings (2026-12-17, DESIGN 6.2, 6.3, 6.6, 6.11).
- The notebook's pages: the list of the lost by where last seen with fading names, the album of the ten photos, what she knows with pencil dots and the map's page, worked out from a `Day` and laid out for the overlay, `data/lost.tsv` with the names left to write, tests; not yet drawn by the session (2026-12-17, DESIGN 4, `render/NotebookPage.h`).
- The preparation stations deleted: P1 the planks, P2 the olive, P3 the box above the tide line, T2's crate and the big things on slots with `Carry` (town file version 21) (2026-12-17, DESIGN 12.1).
- The places only B reached deleted: the sea cave, the cave stair, the crypt and the east shore, with their tunnels, tide water and finds; their old lines hold the headland's ground (2026-12-17, DESIGN 7.14, `tools/map/island/land.py` HOLDS).
- Help when stuck: the clue to read next for a `Day`, vague then exact after 180 s without progress, with the map's circle and the icon once; `data/help.tsv` with the threads' 20 clues and the lines left to write, tests; not yet called by the session (2026-12-17, DESIGN 10.9, `scene/Help.h`).
- The first question deleted: the crew list, the lock keeper's opening of the sea gate, the Alba, the carved bollard, Mira's letter, T1's heap and T3's lost pier end; the gate stays shut as stone and iron (2026-12-17, DESIGN 12.1, 8.8).
- The third question deleted: the bell rope, the cleat, the bell wheel, the fair's steps up the porch, the ringer and the question's page; the bell rings once at noon and the church keeps its porch and tower (2026-12-17, DESIGN 12.1, 3.12).
- The title and pause menus: new game, continue when the save loads, the four chapters, the volumes in steps kept in `settings.ini` beside the save, back to the title and quit, as a machine of four keys with its layout for the overlay, tests; not yet called by the session (2026-12-17, DESIGN 4, 10.8, `scene/Menu.h`).
- Sora's sight: the cone ahead of her with the photos' fade by distance, the stop near her with its line once each approach, lifted by the three threads for the finale, `[sight]` first guesses, tests; not yet called by the session (2026-12-17, DESIGN 3.15, `scene/Sight.h`).
- The twelve-year table emptied: its rows, trees and keepers deleted; the ledger keeps a first-match rule engine with names held as data, for the day's rules (2026-12-17, DESIGN 3.14, `scene/Ledger.h`; closes KI-19).
- Four lightings: one `LightingSet` for each of noon, evening, the storm night and the clear night in `config/default.ini` `[light.*]`, reloaded with F5; the town file's light block, the `_a`/`_b` keys and `StyleLookOf` merged in; `--light NAME` shows one (2026-12-17, DESIGN 6.4, 12.1, `render/LightingSet.h`).
- Four prop states: the town file (version 23) carries a mask of four bits for each prop; one base batch and solid hold what is in every state, and each state adds its own small batch and solid (2026-12-17, DESIGN 12.1, `scene/SceneData.h`).
- The paper gate holds reach in each moment (noon, evening, the night; the stall stair excepted at night) over the ways open in its prop state, and every thread's clues in two districts, with each clue tagged by thread and district (2026-12-17, DESIGN 7.10, `island/checks.py`).
- 4x MSAA: the frame's picture and the ripple's two have 4 samples (`[render] msaa`) and their own depth, resolved for the water's reflection and again before the passes over the picture, depth by its nearest sample; the town's cut-out materials use alpha-to-coverage (2026-12-17, DESIGN 12.1, `render/Models.cpp`).
- The rules of the day: 15 rows of wind, radio, load, rain and tide in `tools/map/island/rules.py`, cooked into the town file (version 24) and read into `TownData::rules`; `test_ledger` checks each rule and the causal rule on that table (2026-12-17, DESIGN 3.14, 3.3, `scene/Ledger.h`).
- perf.ps1 measures each lighting and the photo step at 1920x1080 and says each GPU time within or over the budget (6 ms in play, 9 ms stepping into a photo); `--size WxH`; a `--perf` or `--shots` line may name a lighting (2026-12-17, DESIGN 11, `tools/perf.ps1`).
- The traveller's clips from Mixamo's catwalk idle and walk and the running clip at Character Arm-Space 42 and 38, with a table of small turns after the copy that brings the idle's left leg in and straightens both knees (2026-12-17, ARCHITECTURE Clips, `tools/skin/clips.py` `POSE_FIX`).
- The walk (Ctrl) at 0.85 m/s, the catwalk clip's own pace, in place of 1.4 (2026-12-17, `config/default.ini` `stroll_speed`, `scene/Player.h`).
- The follow camera's distance set with the wheel from 1.5 to 5 m (3 m at the start), the lens narrowing to 45 degrees and the head rising in the frame closer than 3 m, and a settings row kept in settings.ini, the menu not yet called by the game (2026-12-17, DESIGN 3.7, `scene/FollowCamera.h`, `scene/Menu.h`).
- The traveller's feet flat in the catwalk idle and walk (made for high heels) and the lowest foot of every clip on the ground: no tiptoe (2026-12-17, ARCHITECTURE Clips, `tools/skin/clips.py` The heel, The ground).
- The traveller's hair kept off her head, ears and collar: the hair joints hit at their strands' thickness, and a ball in each ear (2026-12-17, ARCHITECTURE The springs, `tools/skin/cook.py` Hair).
- The sun's light and shade softer on the legs under the tights (`[tights] toony`), the cut kept on the body, clothes and face: no line down each leg (2026-12-17, DESIGN 6.7, `shaders/character.hlsli` TightsToony).
- The traveller's skirt as XPBD cloth in small steps, pushed by the thighs and the hands, solved on the GPU in one thread group (2026-12-17, ARCHITECTURE The skirt as cloth, `render/Cloth.h`, `shaders/cloth.hlsl`).
- The traveller's arms 8 to 13 degrees out in the idle, walk and run, the hands no longer inside the thighs or folding the skirt (2026-12-17, ARCHITECTURE Clips, `tools/skin/clips.py` The arms).
- The traveller's sprint a light fast run in the style of the jog: Mixamo's Fast Run stood 8 degrees up toward the run (2026-12-17, ARCHITECTURE Clips, `tools/skin/clips.py`).
- The traveller's back leans into turns, forward when speeding up and back when braking, by atan(a / g) and a damped spring (2026-12-17, ARCHITECTURE Lean, `render/Lean.h`).
- The skirt's creases kept on their side by a fold constraint on the signed volume of their four corners: no pleat turns inside out (2026-12-17, ARCHITECTURE The skirt as cloth, `render/Cloth.h` `ClothFold`).
- The skirt's cloth kept over the body under it by a backstop on the skinned body vertex beneath each particle: the hip no longer shows through the back of the skirt at the idle (2026-12-17, ARCHITECTURE The skirt as cloth, `render/Cloth.h`).
- The rain of the storm night without rings: the ground pass of rings and rills, the rings on the sea and the lamp images in wet stone are gone; the drops and the wet ground stay (2026-12-17, DESIGN 6.11, `render/RainSettings.h`).
- The stars of the clear night sparse and of mixed size, a few magenta and cyan (2026-12-17, DESIGN 6.11, `shaders/sky.hlsli` `SkyStars`).
- Rings round the low sun and clouds with a rim of its colour at sunset (2026-12-17, DESIGN 6.3, `shaders/sky.hlsli` `SkySunRings`).
- A slate overcast deck in four steps over the storm night, no stars, half the drops (2026-12-17, DESIGN 6.11, `shaders/sky.hlsli` `SkyOvercastDeck`).
- The lighting sets held to the light and sky rules in OKLab: noon sun at 55 degrees, a low-chroma violet evening zenith, a brighter clear night (2026-12-17, DESIGN 6.3 and 6.11, `config/default.ini`).
- The body brakes in a fixed 0.32 s from any speed (a jog stops in 0.70 m), so the metres left are known (2026-12-17, ARCHITECTURE Moves, `scene/Player.h` BrakeLeft, `[player] stop_seconds`).
- The traveller's start, stop and turn back by Mixamo clips with their root motion cooked as travel and heading (`.dla` version 2): the stop matched by distance, the start by the metres moved, the turn by time with its heading stretched to half a circle (2026-12-17, ARCHITECTURE Moves, `render/ClipStates.h`, `tools/skin/clips.py`).
- The noon held in OKLab: a stronger sun on walls brighter than the sky, a deep blue zenith turning cyan at the horizon, darker cast shadows, clouds with a harder edge and a darker shaded step (2026-12-17, DESIGN 6.3, `config/default.ini` [light.noon], `shaders/sky.hlsli`).
- The evening clouds a dark grey-violet under a rim of the rings' colour, the rings round the low sun as bands of cream, peach and pink in the harbour's view, the shaded side of a cloud set per moment (`sky_cloud_shade`) (2026-12-17, DESIGN 6.3, `shaders/sky.hlsli` `SkyRingColour`, `SkyCloudRim`).
- The storm night's overcast in four steps that can be told apart, each 1.6 times the light of the one under it; the moon's brighter cloud edge cannot be seen from the shot's camera and is left as it is (2026-12-17, DESIGN 6.11, `shaders/sky.hlsli` `SkyOvercastDeck`).
- The clear night's stars drawn at the size the test counts (the pixel of the sky shader one step across, `ddx`), most of them small; the Milky Way taken out, its band was the glow streak in the corner of the view (2026-12-17, DESIGN 6.11, `shaders/sky.hlsli` `SkyStars`, `shaders/models.hlsl` `PSSky`).
- The clear night's sky a saturated ultramarine: the chroma limit of DESIGN 6.11 raised from 0.09 to 0.12, the zenith at 0.11 and hue 257 (2026-12-17, DESIGN 6.11, `config/default.ini` [light.clear], `tests/test_style.cpp` TestLightingSets).
- Lit windows: the glass of the art cut into one mesh a window, a quarter of them lit amber on the clear night by a golden-ratio sequence over the town file's order, the church's glass and the harbour office's upper window glowing at the storm night, the glass mirroring the sky by day (2026-12-17, DESIGN 6.11, `scene/SceneData.h` `WindowDraw`, `shaders/models.hlsl`, `tools/map/town/art.py` `window_meshes`).
- Clouds as a ray march through a layer of 3D noise, lit toward the sun (Beer-Lambert, Henyey-Greenstein) and cut into lit, shade and rim steps; the 2D cloud noise and its rim band taken out, the storm night's deck kept (2026-12-18, DESIGN 6.3, `shaders/sky.hlsli` `SkyCloudMarch`, `[light.*] sky_cloud_cover`).
- The noon cumulus over about a third of the layer, white with a pale grey-blue underside (2026-12-18, DESIGN 6.3, `config/default.ini` [light.noon] `sky_cloud_cover`).
- The evening cumulus, grey-violet bodies darker than the sky under a peach rim on the sun's side; the rim still wider and paler than 6.3 asks (2026-12-18, DESIGN 6.3, `config/default.ini` [light.evening] `sky_cloud_cover`).
- The cumulus shaped from two tiling 3D noise textures made at start-up (Perlin-Worley base, Worley detail, a cumulus height gradient, a coverage remap by a weather map) in place of value noise summed per pixel (2026-12-18, DESIGN 6.3, `src/render/CloudNoise.h`, `shaders/sky.hlsli` `SkyCloudShape`).
- The light of the cumulus with three octaves of multiple scattering (thick clouds not black) and the powder term (darker folds where the ray grazes a heap) before the toon cut (2026-12-18, DESIGN 6.3, `shaders/sky.hlsli` `SkyCloudLightShare`, `SkyCloudPowder`).
- The rim of the evening cumulus a thin band of its own colour (`sky_cloud_rim`, a coral gold) inside the silhouette on the sun's side, kept off wisps and off the grey of the knee by an exposure of its own (2026-12-18, DESIGN 6.3, `shaders/sky.hlsli` `SkyCloudMarch`, `config/default.ini` [light.*] `sky_cloud_rim`).
- The cumulus cover for the textured shape, noon 0.6 and evening 0.55 (about a sixth of the open sky, in groups), and the rim band behind a body along the ray; the evening rim still patchy (2026-12-18, DESIGN 6.3, `config/default.ini` [light.noon], [light.evening] `sky_cloud_cover`).
- Analytic anti-aliasing: the cuts of the cumulus (silhouette, lit and shade, rim), the overcast's steps, the ends of foam lines and of the rain's sheen one pixel wide by `AAStep` over `fwidth` (2026-12-18, DESIGN 12.1, `shaders/lighting.hlsli` `AAStep`).
- The 4x MSAA picture resolved by a full-screen pass that weights each sample by 1 / (1 + luminance after the exposure) (Karis 2014) in place of the plain mean of `ResolveSubresource`, for the grade and the water's copy (2026-12-18, DESIGN 12.1, `shaders/post.hlsl` `PSResolveColour`).
- The reference SMAA (Jimenez et al. 2012, MIT) taken into `third_party/smaa`: its shader and its area and search tables (2026-12-18, DESIGN 12.1, `third_party/smaa/SOURCE.txt`).
- SMAA 1x over the graded picture before the overlay (luma edges, preset high), `[render] smaa` (1; 0 off), timed as `smaa` in the title bar and `tools/perf.ps1` (2026-12-18, DESIGN 12.1, `render/Smaa.cpp`, `shaders/smaa.hlsl`).
- The distance of the sea from the coast baked by the map tool into the town file (version 25), half a metre a texel (2026-12-18, DESIGN 6.6, `render/ShoreMap.h`, `tools/map/town` `shore_of`, `island/land.py` `SHORE`).
- The glowing sea of the clear night: the shore from the baked distance, the crests from the fold of four Gerstner waves, a faint parallax layer and rare sparkles, in three steps of `#A7F8FE` (`sea_glow`, `sea_glow_colour`), the bloom as its halo (2026-12-18, DESIGN 6.6, `shaders/seaglow.hlsli`, `shaders/water.hlsli` `SeaGlowAt`).
- The evening cumulus's rim as a band three pixels inside the silhouette, gated by the base shape's gradient normal toward the sun and a two-lobe Henyey-Greenstein phase (2026-12-18, DESIGN 6.3, `shaders/sky.hlsli` `SkyCloudRim`, `SkyCloudSteps`).
- The sea rebuilt: a grid round the eye moved by a Gerstner swell and three smaller waves of the set (`swell`), waves of the coast from the baked distance, crest foam as bent arcs past each crest (pale by day near the coast, the glow of the clear night), the sun, moon and lamp columns cut into dashes in two steps, the open sea's colour of a set (`sea_deep`, `sea_deep_mix`); `[lighting] glint_spread` and the sparks gone (2026-12-18, DESIGN 6.6, `shaders/seawaves.hlsli`, `shaders/water.hlsli`, `render/MeshData.h` `MakeSeaGrid`).
- The glowing sea's energy: a 512 x 512 half-float texture over 120 m of the sea round the eye, moved in whole texels, two textures in turn; each frame it fades by e over `sea_glow_fade` (0.6 s), drifts with the swell and spreads a little, timed as `sea` in the title bar and `tools/perf.ps1` (2026-12-18, DESIGN 6.6, `render/SeaEnergy.h`, `shaders/seaenergy.hlsl`, `render/ModelsSeaGlow.cpp`).
- The glowing sea's stamps: the waves of the coast break in sets (a big wave farther out and brighter, the smallest not at all, the line moving along the coast), rare pieces of the swell's crests break on the open sea, the traveller's feet stir the water; each stamp log-normal in brightness, in patches of plankton (2026-12-18, DESIGN 6.6, `shaders/seaglow.hlsli` `SeaStamps`, `render/SeaEnergy.h` `SeaStirEnergy`).
- The glowing sea's light from its energy: a ramp from deep blue through cyan to the white-cyan core only at a high energy, a grain of flickering sparkles in two grids that keeps the mean, a soft glow read under the surface, flashes where a crest meets a post or a hull, a little light on quay walls and hulls over lit water; the stepped shore band, crest arcs, parallax layer and sparkles removed (2026-12-18, DESIGN 6.6, `shaders/seaglow.hlsli` `SeaGlowLight`, `shaders/water.hlsli` `SeaGlowAt`).
- DESIGN 6.6's glowing sea: light only where the water is disturbed, a white-cyan core fading through blue to dark within about a second, the open sea mostly dark with few faint flashes, the sparkle grain part of a glow (2026-12-18, DESIGN 6.6, `tests/test_style.cpp` 14).
- The town's flat water square no longer drawn over the sea: the sea round the eye is the only water seen, the town's water polygons only say where a body is in it (2026-12-18, DESIGN 6.6, `scene/TownBake.h`, `render/ModelsWater.cpp`).
- The deep sea hides its bed: what lies behind the sea fades by e every 0.9 m of depth and the sky under the horizon takes its place, so the sea is one colour over the ground, the bed and nothing (2026-12-18, DESIGN 6.6, `shaders/reflect.hlsli` `SeaSeenThrough`, `shaders/water.hlsli`).
- The glowing sea's energy lies still over the map of the shore at 0.25 m, so no edge of a window round the eye cuts the coast's light (2026-12-18, DESIGN 6.6, `render/SeaEnergy.h`).
- The glowing sea's open-sea flashes drawn without history from the time since the crest passed, the same near and far out to the horizon (2026-12-18, DESIGN 6.6, `shaders/seaglow.hlsli` `SeaCaps`).
- The glowing sea's grain by distance: its sparkles grow by octaves to stay a few pixels across and soften, and the glow fades past 20 m into the haze (2026-12-18, DESIGN 6.6, `shaders/seaglow.hlsli` `SeaGrain`, `SeaGlowAway`).
- The glowing sea's white-cyan core: the ramp turns white sooner and the strongest breakers and the wash at the wall give more, so a fifth of the coast's lit water turns toward the core (2026-12-18, DESIGN 6.6, `shaders/seaglow.hlsli`).
- The glowing sea's light on wall stone, posts and hulls: at the waterline, fading within half a metre, with a little of the flash of each crest that meets them (2026-12-18, DESIGN 6.6, `shaders/water.hlsli` `SeaSpillAt`).
- The glowing sea's open-sea flashes gathered in drifting gusts of wind, and the far glow fades to half 70 m from the eye (2026-12-18, DESIGN 6.6, `shaders/seaglow.hlsli` `SeaCaps`, `SeaGlowAway`).
- The plain houses' roofs all pitched at about 40 degrees with a 0.45 m overhang: gables, hips and three mansards, low square chimneys on the ridge, dormers on the slopes over the front and the back, each roof slate blue-grey, brick red or red-brown by building (2026-12-18, DESIGN 6.12, `spec.PLAIN`, `parts/houses.py` `hipped`, `art/harbour/planhouse.py`).
- The plain houses' walls in six pale colours 0.05 of OKLab lightness apart, taken in turn so neighbours differ; a dark stone base course, a string course at each floor, quoins, a cornice along every eave; shutters on half of the houses, in clear colours; the roofs' chroma cap 0.10 (2026-12-18, DESIGN 6.12, 6.2, `spec.PLAIN`, `palette.py`, `art/harbour/planhouse.py` `bands`).
- The plain houses' windows of many panes in white bars on every face and floor, their rows of glass leaning a little more upward so they mirror the sky from the horizon up; stone sills, shutters on one house in three, a painted shadow band under every eave; the market's houses rebaked on the same parts (2026-12-18, DESIGN 6.12, `art/harbour/planhouse.py` `window`, `panes`, `art/houses/look.py`).
- The occlusion map of the hand-made town in three flat tones, each value rounded to the nearest of 1, 0.72 and 0.50 with cuts one AAStep wide (2026-12-18, DESIGN 6.12, `shaders/lighting.hlsli` `OcclusionSteps`, `[lighting] occlusion_middle`).
- The slate roofs of the plain houses greyer, OKLab chroma 0.025 at hue 248, and DESIGN 6.2's roof chroma names slate's own bound (2026-12-19, DESIGN 6.2, `spec.PLAIN roofs`).
- The shade keeps only `sky_light_hue` of the zenith's hue, and the nights' moon and bounce are less blue, so the six walls of the plain houses stay apart at noon and both nights; `TestHouseWalls` holds it (2026-12-19, DESIGN 6.2, 6.12, `render/LightingSettings.h` `SkyLightOf`, `[light.*]`).
- A face that looks up keeps `sky_light_hue_flat` of the zenith's hue (1 on the clear night), so the moonlit ground, the lighthouse platform and the pier take back the night's ultramarine while walls and pitched roofs keep theirs; `TestMoonlitGround` holds it (2026-12-19, DESIGN 6.11, `render/LightingSettings.h` `SkyLightOf`, `shaders/models.hlsl`).
- The quay's roofs that are not walked pitched at about 40 degrees in the plan: the row's gables along the front, a gable over each house on an arch, the office's 40 degrees and the hut's hip; the walked roofs of the corner house, the house by the sea stair and the sheds stay flat, and the terraces of the grammar's other houses go (2026-12-21, DESIGN 6.12, `spec.QUAY_LOOK`, `lots.terraces`, `procida.arch_roof`).

## m1-models (done, 2026-11-17)

- Made: a depth buffer, CPU meshes with a winding test, one shader and one light.
- Why: the smallest scene that proves the matrix, winding and depth conventions.

## m0-project-skeleton (done, 2026-11-10)

- Made: a hand-written Visual Studio 2026 project, log, assert and config with tests, a DPI-aware window, a D3D11 device with the debug layer, a flip-model swap chain with an sRGB view.
- Why: a base that builds the same way every time before any game code.

## Known issues

| ID | Symptom | Plan |
|---|---|---|
| KI-29, KI-17 | The feel of the body and the figure, and the shadows, lamps, first frame and map, are tuned from the author's play only. | Tune `[player]` and `[lighting]` after an uncoached play (E-38, E-1, E-21, E-22 in [Build](docs/BUILD.md)). |
| KI-23 | The storm's rain is drops in the air only since 2494ef0 removed its rings, rills and lamp images; DESIGN 6.11 wants it mostly on the ground (splashes and glints). | The author chooses in Part C: a new ground rain, or a new rule in 6.11. |
| KI-30 | The walker of `tests/test_town.cpp` hops once where a ground facet is too steep to walk. | Remove the hop when the ground there is rebuilt. |
| KI-43 | Tiled roofs can be stood on; the design says the body slides off. | A slide that reads the polygon's kind, with a test. |
| KI-45 | The map has no ring for places a clue speaks of. | Draw a ring once the clue is read, with a test in `tests/test_map.cpp`. |
| KI-51 | Three night-only story finds stand on upper floors the body does not reach in the storm night: the office press (office_upper), the corner supper and the corner lamp (corner_upper); likely left from B's deleted rooms. | Move them to a reached floor or delete them (the author's call); `tests/test_route.cpp` lists them as known. |
| KI-10 | A fall returns to the last place stood still, which may be just before a jump that keeps failing. | Decide from play. |
| KI-08 | `build.yml` (MSVC) has not run on a hosted runner. | Run it once on the release revision, then add a badge. |
| KI-07 | Most logic tests build without `/WX`. | Turn it on test by test. |
| KI-01 | Shaders are compiled at run time. | Precompile for the release build. |
