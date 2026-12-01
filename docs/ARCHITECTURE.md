# Architecture

The code as built: one program that loads the town as data and walks a body through it in two moments. The design is
[DESIGN.md](DESIGN.md); the rules of the code (units, coordinates, colour, depth) are in [CONVENTIONS.md](CONVENTIONS.md).
An earlier prototype with hand-placed rooms and puzzles was removed on 2026-11-26; it is in the git tag `m2-greybox`.

## Repository layout

| Path | Contents |
|---|---|
| `src/` | the game: `core`, `scene`, `render`, `app` and `main.cpp` (see Modules) |
| `shaders/` | HLSL, compiled by the game at start |
| `data/` | `town.dlt`, the town as data, written by the layout model |
| `config/` | `default.ini`, every tunable value |
| `tests/` | the logic tests, `check.h` (the shared check macro) and `run_tests.ps1` (MSVC) |
| `tools/` | `check.ps1` (the one-command check on Windows); `run_tests.py` (the same logic tests with g++ or clang++, on any system); `layout/` is the layout model of the town in Python: `city_model.py` (the model and the export), `architecture.py` (the buildings and the kit), `quay.py` (the sea front of decals, superseded: `docs/DESIGN.md` 6.12), `town_style.py` (the palette), their checks (`architecture_check.py`, `quay_check.py`), the pictures (`quay_preview.py`), `study/` (a renderer, a study of a street in volumes, the map study of the lower town, the audit of the model, and their checks) and the review tools |
| `docs/` | design, build, architecture and conventions |

## One frame

```
WinMain > RunApp
  once:   log file, config, window (DPI aware), the town (TownData::Load), Gpu::Init (Device, Models, Overlay; the polygons of
          the town baked into the static batch of each moment), TownSession: the solid of both moments, the body at the spawn point
  frame:  TownSession::Run
          1. Window::PumpMessages
          2. lost device (or F9)   > RecoverDevice, Gpu::Recover: every GPU object made again on a new Device; the town and the body stay
          3. F5                    > ReloadConfig: the config, the themes of the moments, the lighting, the settings of the body and of the guidance
          4. resize                > Device::Resize
          5. LookWithMouse, ReadKeys   > the mouse turns the camera (not while the map is open); Z X N F toggles; the edges of Space, E, R and H
             MapKeys                > M opens and closes the map; inside it Tab turns the sheet, E marks, T changes the shape of the next mark, + - zoom, the arrow keys move, C centres; the game stands still
          6. SwitchMoment          > Tab goes through the LayerGuard (a switch into something, or into the water of the other
                                     moment, is refused)
          7. UpdateCamera, Models::Update   > the camera keys; the ripple clock
          8. MoveBody (walking)    > WalkAndUse: Player::Update against the solid of the moment (Moments, with the circle of the
                                     lantern), the ledge climb (TryTownMantle), E (HandleUse: a thing of the past, else the lantern)
                                     ReturnFromFall: water, falls, R: back to the last place the body stood still on
                                     PlaceEye: the landing dip, the eased eye, the orbit camera pulled in by walls
             PushFlyingCamera (flying)  > Moments::PushOut on the camera ball
          9. UpdateGuidance        > the goal and the progress of the flame (scene/Guidance.h); what the body has seen (MapMemory)
         10. BuildDrawTable        > the sea round the eye, the lamps of the signal mast, the lantern and its flame, the things and
                                     their traces, the ring of a return, the markers, the beam or the frame of H, the avatar, the halos of the lamps > Models::SetObjects;
                                     the lamps that move (scene/Lamps.h MovingLamps: the lantern, the lit lamps of the mast, the lamps of the bells rung) > Models::SetMovingLamps
         11. Render                > Device::BeginFrame, Models::Draw (the shadow map and the picture of one moment, or the ripple), Overlay::Draw (BuildHud: the
                                     prompt, the status line; BuildMap over it when the map is open), Device::EndFrame (Present); the GpuTimer brackets the frame and its parts
         12. UpdateTitle           > adapter, frame time, GPU time of the parts, body, moment, place, bells, steps, falls
  end:    Gpu::Shutdown (Models, Overlay, Device: the debug layer reports leaks), log closed
```

What is drawn and what is solid come from the same data in the same frame, so they cannot disagree.

## Modules

```
main
 +- app      AppConfig, Gpu, Input, TownSession                                                    > render, scene, core
 +- render   Device, Models, MeshData, LayerRipple, Projection, ShaderCompiler, GpuDebug,
             Overlay, OverlayBatch, Font5x7, StaticBatch, Hud, MapView, Lights, ShadowMath,
             LightingSettings, LineSettings, RainSettings, GpuTimer                                 > core, scene (data only)
 +- scene    Camera, EyeFollow, SceneData, TriMath, TriMesh, Moments, Player, TownPlayer, Figure, Avatar, Town,
             Lantern, LanternModel, Things, Ledger, Guidance, Flame, Emblems, Lamps, MapMemory, LayerGuard,
             Prompts, TownEffects                                                                     > standard library only
 +- core     Log, Assert, Config, Window                                                           > standard library, Windows
```

A dependency only points down. `app` is the game loop and the only place that reads the keyboard; `render` is the only place
that talks to Direct3D. Everything in `scene` and the pure parts of `core` and `render` (`MeshData`, `LayerRipple`,
`OverlayBatch`, `Font5x7`, `StaticBatch`, `Hud`, `MapView`) have no Windows or Direct3D dependency and are tested without a window.

| Module | Job |
|---|---|
| `app/TownSession.h` | the frame loop of the town, in small steps (see One frame) |
| `app/Gpu.h`, `app/AppConfig.h`, `app/Input.h` | the GPU objects made and lost together; the config of the program; the keyboard |
| `scene/Town.h` | reads `data/town.dlt`; bakes the drawn polygons; builds the solid of each moment; the steps of the main path |
| `scene/TriMath.h`, `scene/TriMesh.h` | the closest point of a triangle; triangles filed in a grid of 4 m cells, each with its box, and the push-out of a ball |
| `scene/Moments.h` | the solid of both moments with the circle of the lantern; the push-out and the wall push |
| `scene/Lantern.h`, `scene/LanternModel.h` | the lantern: set down in A, a circle of A in B; the traces of things changed in A; the model of the lantern and of the post it hangs from when it is set down (also what the traveller carries) |
| `scene/Things.h` | the things that change: opened in A, a trace in B (the causal rule) |
| `scene/Ledger.h` | what twelve years do: B as a function of A, by a table of rules (growth, rot and keeping, rust, a ballast crate, a prop, a dam, the sea, the people who keep things) |
| `scene/Guidance.h`, `scene/Flame.h` | the goal (the first step of the main path not done), the progress of the player, the flame of the lantern that leans toward the goal, the two steps of H |
| `scene/Emblems.h` | the three lamps of the signal mast, dark until the bell of their district is rung |
| `scene/MapMemory.h`, `render/MapView.h` | what the player has seen and the markers they left; the map drawn on two sheets of tracing paper |
| `scene/Player.h`, `scene/TownPlayer.h` | the walking body (walk, sprint, jump, landing; there is no climb) and the camera clearance |
| `scene/Figure.h` | the tools that make a figure out of triangles: closed shapes (tubes, capsules, ellipsoids) and sheets of cloth with two faces and a rim, with smooth normals and the winding turned outwards |
| `scene/Avatar.h` | the traveller: one mesh of about 6,500 triangles in eight batches (cloak, lining, hood, tunic, leather, boots, the shadow of the face, brass), made on the CPU every frame from a pose: the gait (the length of a cycle and the stance from the speed, two-bone legs put on a path of the ankle), the poses of the air and the landing, the arms, the cloak and the hood as cloth moved by the wind, the lift of a fall, the lag of a turn; the lantern and its embers as objects; and the smoothed state behind them (`AvatarMotionState`) |
| `scene/EyeFollow.h` | the height at which the third-person camera holds its eye: it lags a jump, follows stairs closely and snaps to a teleport |
| `scene/LayerGuard.h` | refuses a switch that would put the body inside something |
| `scene/Prompts.h` | the one key prompt, chosen from the state of the game |
| `scene/TownEffects.h` | the sea round the eye and the ring of a return |
| `render/Hud.h` | the overlay of one frame |
| `render/Lights.h`, `scene/Lamps.h` | the point lights: the choice of the 32 for a frame (the moment, the distance, the flicker); the lamps of the town file, the lantern, the lamps that bells light, and the halos |
| `render/ShadowMath.h`, `render/LightingSettings.h` | the matrix of the shadow box on the texel grid; every number of `[lighting]`, the looks of A and B (`StyleLookOf`) and their registers (`MakeStyle`) |
| `render/LineSettings.h`, `render/RainSettings.h`, `render/GpuTimer.h` | the keys, registers and numbers of the ink lines and of the rain (`MakeLines`, `MakeRain`, `MakeWet`); the GPU time of the parts of a frame (see Passes over the picture) |

## The town

The layout model `tools/layout/city_model.py` writes the town as data: `python tools/layout/city_model.py export` checks the
model and writes `data/town.dlt` (the format is in the docstring of its `export`). `scene/Town.h` reads it: the lights of the
two moments, the materials (an sRGB colour in A and in B, and whether it shines), the stations of the main path, the middle
lines of the streets, the lamps, and the polygons of the town with their moment and their kind (solid, terrain, overlay, water).

- Drawn: `TownData::BakeLayer` gives one batch per moment, each polygon as a fan of triangles with one normal (Newell's), from
  both sides because the model's polygons have no fixed winding (the terrain and a surface of water only from above). The
  colours are the model's own (`color.a` 0: no stone tint). `BakeWater` gives the water of A, drawn by
  `Models::SetStaticWater` in the water pass. The looks of the two moments come from the model's lights (`ApplyTownThemes`
  in `app/Gpu.cpp`).
- Solid: `TownData::BuildMesh` gives a `TriMesh` per moment (its solid and terrain polygons), triangles filed in a grid of 4 m
  cells; `TriMesh::PushOut` moves a ball out of them as the ground does. `Moments` holds both and the circle of the
  lantern; the walking body takes it with `Player::SetTown`. A query writes nothing, so any number of them may run on one
  mesh at the same time (see Collision).
- The lantern (`scene/Lantern.h`): set down in A, it keeps a sphere of A (radius 3.5 m) in B. Solid: `Moments::PushOut`
  in B takes a triangle of A when the point of it nearest to the ball lies inside the sphere, a triangle of B when that point
  lies outside, so a floor of A ends under the centre of the ball at the edge, where its picture ends. Drawn:
  `Models::SetLantern`; in B the static batch of B is drawn without the inside of the sphere, then the batch of A, in the
  light of A, only inside it, with a warm rim (`lanternMode` in `cbuffer Frame`, `LanternClip` in `shaders/models.hlsl`); the
  same for the still water. The water of A is water inside the sphere in B (`TownData::Submerged` with a circle).
  `Traces` keeps the traces of things changed in A.
- The things that change (`scene/Things.h`): from the model (`TownData::things`: a verb (what the prompt says: OPEN,
  PUSH, LAY ACROSS, RING, LOWER), a handle and boxes, each in its moments
  and in one state, shut or open). E at a handle in A opens the thing in A and B at once (the causal rule); in B it does
  nothing; an opening that would close on the body is refused. The boxes of the state now are extra solids of their
  moments (`Moments::SetExtra`, the same rule with the circle as the town's triangles), drawn as cubes in the table of
  objects each frame; the boxes of B of an opened thing carry its trace; the handle of a shut thing glows gold in A.
- The loop: `TownSession` (`app/TownSession.h`, with `HandleUse` for E and `ChoosePrompt`) walks, switches (refused into a
  surface or into the water of the other moment, with the circle), opens a thing at its handle or else sets the lantern down and
  takes it up (E), sinks in water, falls, and comes back to the last place the body stood still on (also R); that place is one
  where the body stands in both moments without the circle, so a return never ends in a wall or in the air. It draws the sea
  round the eye and the ring of a return (`scene/TownEffects.h`), the lantern, the things and the guidance; the town is in the
  static batch. The game starts in the moment the file gives (B).

## The kit and the sea front (model, no game)

`architecture.py` has, besides the houses and the landmarks, a kit of parts (`docs/DESIGN.md` 6.10): `KIT` gives each part a tier and says what each state writes in A and in B, and a part is built under `architecture.part(name, state)`, which passes its polygons on to the emitter and counts them by moment (`PART_LOG`: the polygons that only A has, that only B has, that both have, and the area of the first two). `architecture_check.py` builds every state and holds it to the table. `quay.py` dresses the sea wall, the gate and the customs house with the parts: `restyle_wall` takes the front face of each panel of the wall out of the list of polygons and puts quads of the same plane back (the plinth, the lime wash and, in B, the damp stone and the band of salt), `remove_work_bays` takes out two timber sheds, and the parts are made into the same list. It is a function of that list (`quay.build(POLYS)`) and is to be called at the end of `city_model.build_suffix()` (it was to be called by S4b, which is cancelled: `docs/DESIGN.md` 6.12; the exported town has none of it). `quay_check.py` holds it to what keeps the route: no new solid that a body can stand on, nothing on the road or the stair, every point under the lines of sight to the mast.

## The study of buildings as volumes (offline, no game)

`tools/layout/study/` is a study of how a street of the town is built so that it reads in flat colour and ink (`docs/DESIGN.md` 6.12). It has three files and needs NumPy and Pillow only.

- `render3d.py` is a software renderer. A `Scene` collects triangles, each with a material and a moment (`both`, `A` or `B`), and has the solids that a building needs: a box, a prism over a polygon (`extrude`, `prism_x`, `prism_z`; the polygon is cut into triangles by ear clipping), a cylinder or a cone, a flat polygon, and `rot` and `shift` for what was added since a mark. `render` draws one moment through a `Cam`: a z-buffer (`raster`, with the near plane clipped), a shadow map from the sun of A or the moon of B (the box of `shadow_box` casts and receives shadow, outside it everything is lit), the sun in three hard steps, paint made from noise by kind of material (`texture`: plaster, stone in courses, tile, cobbles, wood, leaves; in B the stain under the tide line and a band of salt), a little fog, and an ink line from the depth and the normals (an outline where a pixel stands out from its neighbours, an inner edge where the faces turn, a fainter line where the material changes, its strength varied by a slow hand). The picture is drawn twice as large in each direction and averaged down.
- `house_study.py` is the scene: the wall with its openings (`wall`), the parts (`sill`, `lintel`, `voussoirs`, `frame_rect`, `frame_arch`, `shutter_leaf`, `balcony_rail`, `pot_plant`, `vine`, `roof_gable`, `chimney`, `barrel`, `crate`), three houses (`house_main`, `house_left`, `house_right`), the street and the town behind (`street`, `far_town`). `build()` makes it from nothing and `GROUPS` says which triangles belong to which part; `FRONT_Z` is the plane of the front of each house. The command draws the pictures of two views, in both moments, into `docs/images/study/`.
- `study_check.py` holds the scene to the rules of 6.12 without drawing anything: the same scene each time, finite, in the palette; the budget of each house in each moment; no foothold; the reveals; and the difference between A and B, with the damage level of each house.

It is not part of the game and not part of the model: the study of a street (`house_study.py`) does not import `city_model.py` and the model does not import it. Its palette (`PAL`) is its own and its scene is triangles. S4c is the conversion to the convex polygons, the kinds and the palette of the model (`town_style.py`), and the placing of the buildings on the quay under the line of sight to the mast.

The map study of the lower town (`layout_study.py` and the files that follow; `docs/DESIGN.md` 7.16, the plan V1G) is in the same folder and does read the model. The plan of the whole map is data and does not (`map_graph.py`, `town_map.py`, `landmarks.py`, `town_view.py`).

- `layout_study.py`: the box of the study (the lower town between the sea wall and the gorge), the three terraces, the lots made along a front (`fill_front`: a polyline, a side, a terrace, a seed; refused where a lot would stand on a street, a square, a stair or another lot), the lowering of a lot under the reserved lines of sight (`fit_to_caps`, `line_cap`: the rule of `city_model.sight_cap` for any line), the yards (`infill`), the clay scene (`build_scene`, `add_context`), the model round the study (`ensure_state`: the built model in a pickle in `build/`; `load_context` takes the polygons inside the box out, since the plans put their own there) and the rays (`TriSet`, which keeps the box of each triangle so that a ray meets only the few it crosses; `visible`).
- `layout_plans.py`: the three plans as data (squares, streets, stairs, hand-placed lots, the places and the landmarks that each promises, the graph of the ways, the main way as points, the beats, the cameras).
- `layout_run.py`: `populate` makes the lots of a plan, `measure` the numbers of 7.16 (the views in A and in B, the lengths and ways of the graph, the shut and wide stretches along the main way, the beats, the work), `plan_figure` the plan as a picture, `render_plan` and `make_sheets` the clay pictures and the sheets that put the model and the three plans side by side.
- `layout_check.py`: 85 checks of the plans (about 30 s).
- `map_audit.py`: the same rays and measures for the model as it is.
- `map_graph.py`: the structure of the whole map as data (the places, the ways, the six loops and two long loops, the shortcuts home, the rhythm of the main ways, the rewards of the dead ends, the sights) and `check_plan` (80 checks, no model, about a second; exit code 1 when one fails). The sheets and the views are made from it.
- `town_map.py`: the plan and the levels of the whole map drawn from that data (`town_plan.png`, `town_levels.png`): NumPy and matplotlib, no model.
- `landmarks.py`: the buildings of consequence that are not houses, each in A and in B: on the quay the customs house, the warehouse, the cranes, the stalls, the net racks, the carts and the hull on the slip; in the town the tavern, the fish hall, the market hall with its scaffold, the chapel, the mill, the tannery and the stage house of the theatre (box buildings in a frame of their own, listed in `BUILDERS`), and the clock tower with a way through its foot, the water tower, the bell tower, the church, the tower and the lighthouse (towers made in the world).
- `town_view.py`: the plan built as a town in volumes and drawn in A and in B (`docs/DESIGN.md` 7.16, 6.12). `WallModel` is the wall as data (a sample every 1.5 m: its walk, the floor of its ditch, what is seen of it) and `Terrain` the land outside it (the ditch and its counterscarp, a valley, foothills in ridges, mountains, the banks of the bay); the ground inside the wall takes its height from the ways and is terraces (flat cells with a wall of stone between them); the ways are paved slabs and stairs as solids; the houses are made in the language of their district (`STYLE`) on levels of their own, under the reserved lines of the reveals; the buildings of `landmarks.py` stand at their sites (the quay line holds only the warehouse, the inn and the customs house). The wall has a plinth, a string course, a corbelled head, a breast with merlons, round towers and the land gate; the harbour is closed (the sea gate between two towers with a forecourt, the quay between two walls with a bastion each, two piers, ten boats and a ship, a mole on each bank, the lighthouse). `analyse` builds the grids that the checks read (where a body can stand, what stands in the way of the eye), `reach` floods them from the quay, `sees` casts a ray to a landmark. `check` holds a built town to its checks. It does not read the model.
- `lure_search.py`: the lowest point over the ground in the north of the town that the square, the fish market and the rim of plan V1 can all see, in A and in B (a binary search of the height at each place of a grid).

A lot of a plan may be grown (`organic` in `layout_study.fill_front`: set-back, skew, wide plots, yards, tent roofs, gable ends to the street; seeded, so the same each time), and a plan is `layout_plans.v1` (straight) or `v1g` (grown): the same ways and the same promises, a different geometry.

## The ledger

`scene/Ledger.h` is the rules of `docs/DESIGN.md` 3.9 as data and one function. A `Subject` (what was left in A: a seed, a plank, a crate, an iron mechanism) at a place with some of five facts (`kSoil`, `kSun`, `kRoof`, `kWall`, `kSea`) is looked up in a `Table`: a row says that this stuff, at a place that has all of `need` and none of `forbid`, becomes this, and the first row that matches decides. `Age` answers for one subject; a prop (`AgeProp`), a dam (`AgeDam`) and what a person keeps (`Entrust`) are the same table seen through one more question (does the support stand? does the dam hold? what is his place like?). What no row touches is as it was, so stone is not in the table.

There is no state: the same question gives the same answer, in any order, and B is computed from A each time and never kept. The trees, the keepers and the numbers that tie the table to section 11 (`maxRise`, the height of a heap, the reach of the sea) are in the table, and `Problems()` reads a table back for a row that can never match, a tree that cannot be climbed and the like, for the exporter and for the tests. The lantern's circle is not the ledger's business: inside it `Moments` swaps the triangles of B for those of A and nothing is asked.

Not wired yet: the town file has no facts of places, and the exporter does not write them; the game does not draw B from the ledger. `tests/test_ledger.cpp` tests the table on its own, and `tests/test_things.cpp` checks that the crates and the iron things of the town agree with it.

## Layers and the ripple

Every object carries a layer mask (A = 1, B = 2, both = 3); a draw call and a collision skip an object whose mask does not
hold the layer. Each layer has its own theme (light, sky, background, fog, and the stone of the city), never mixed: A is
the past, the whole city in a warm evening, B the present, the same city after a storm, cold and foggy, its stone dark and mossy. The model shader
gives the city (objects of both layers that do not glow) the tint and the weathering of the layer, and fogs everything by
its distance into the background colour; glowing things are seen through more of the fog. In the town, the renderer
also draws a world-aligned sky before the opaque scene, using the same full-screen triangle vertex shader as the
ripple. Each ripple target gets its own sky; the local lantern pass changes only geometry and water. The frame
buffer (480 bytes: see Light) carries the camera axes, sky colour and low-mist parameters, the matrix of the shadow box, the
exposure and the registers of the style. Opaque objects and water share the same distance and height haze.

`LayerRipple` keeps the timing of a switch. While no ripple runs, one layer is drawn straight to the back buffer. During a
ripple, `Models::DrawRipple` draws the outer layer and the inner layer into two off-screen pictures (sRGB colour and their
own depth), then one screen-covering triangle (`shaders/ripple.hlsl`) takes each pixel from one picture or the other and
draws a glowing ring. Tab during a ripple turns it round: only the radius changes, so nothing jumps. `StateGuard` puts back
every pipeline state the ripple changes.

## The static batch

The town (every polygon of both moments, and any box that does not move) is baked once into one vertex buffer per layer by
`TownData::BakeLayer` and `StaticBatch`: world positions and normals, the linear colour with the city flag, and the shader
parameters per vertex. `Models` draws it with one call per layer (`VSBatched`), then the moving and changing objects one by
one (`VSMain`); both feed the same pixel shader. The baked list is kept on the CPU, so a new device after a lost one bakes it
again.

## Water

The still water of A is baked by `TownData::BakeWater` and drawn in its own pass; the sea and the objects of a water material
(`scene::IsWaterMaterial`) are drawn after everything opaque, sorted far to near, blended and without writing the depth, so that
what is under a surface shows through it and one surface never hides another. The pixel shader gives each material its life
(waves, the sky, the sun, streaks, foam). A body that goes into water sinks for `kSinkSeconds` before it comes back, and the view
is tinted under the surface (`BuildHud`). `TownData::Submerged` answers whether a point is under the water of a moment, with the
circle of the lantern.

## Light

The model shader (`shaders/models.hlsl`) lights a surface with five terms: the sky light (a hemisphere, lighter above than below), the sun of A or the moon of B (Lambert, times the shadow), a highlight, the glow of the surface itself, and the lamps of the moment. The sum is faded into the fog and goes through the soft shoulder (`Finish`: the exposure, then `SoftShoulder` of `shaders/lighting.hlsli`). The maths that needs no texture and no buffer is in `lighting.hlsli`, written in the part of HLSL that is also C++, so that `tests/test_lighting.cpp` runs it.

- Shadow: `Models::DrawObjects` first draws the casters of the moment into one depth texture (`CreateShadowMap`: 32 bit, a depth view and a shader view) with the same two vertex shaders as the picture and no pixel shader, seen from the light with the matrix of `FitSunShadow` (`render/ShadowMath.h`: an orthographic box that follows the camera and moves on the texel grid). The pass draws both sides, is not clipped by the near plane of the box, and puts back the render target and the viewport it found. The picture then reads the map (t0, a comparison sampler, 3 x 3 taps of a hardware 2 x 2 comparison) after a move of the surface along its normal; the shadow fades out over the last tenth of the map. In the circle of the lantern (the part of B that shows A) there is no shadow. A map that cannot be made switches the shadows off (the log says so) and nothing else changes.
- Lamps: the town's lamps come from the file (`TownData::lamps`; the model writes one for each lantern it builds, `city_model.py lamp`), the moving ones from `MovingLamps` every frame. `SelectLamps` (`render/Lights.h`) takes for each moment the 32 that light the surroundings of the camera most (strength, distance, range), fades a lamp out with distance and gives it its flicker; they go to the constant buffer `Lamps` (b2) and the shader adds `LampShade` for each: a diffuse term and a highlight, falling with the inverse square and ending exactly at the range of the lamp.
- Halos: `AddHalos` makes a soft sphere (`kMatHalo`) for each of the nearest lamps; `Models` draws them after the water, added to the picture (an additive blend, depth tested and not written, both sides), and the shader gives them a strength that falls to 0 at their rim and into the fog.
- The haze: the fog colour gets the light of the sun scattered toward the sun (`SunScatter`).
- Style: the pixel shader builds a `StyleParams` (`lighting.hlsli`, "the style of the light") from the eight registers that end the frame buffer (`gradeParams2`, `styleCool`, `styleLow`, `styleHigh`, `styleLight`, `styleFar`, `styleMisc`, `styleMore`; 480 bytes in all) and every part is a function of that file that `tests/test_style.cpp` runs as C++: `ToonRamp`, `CloudShade`, `RimTerm`, `LampShadeStyled` (`LampRings`, `LampWarmth`), `PaintAlbedo`, `StyleShade` (the plain sum with the cool fill and the rim), `StyleHaze` and `StyleFarFog` (a hue and extra fog far away), `StyleSky` and `StyleWaterSky` (the sky and its reflection lean the same way), `StyleGrade` (`StyleContrast`, the tones, the saturation, a very bright light toward grey, the dark corner; it comes before `SoftShoulder` in `Finish`) and `ShaftPhase`. The one part that needs the shadow map is `LightShafts` in `models.hlsl`: it walks the ray of sight from the eye to the surface (to 48 m) in `shaft_steps` samples, moved by a noise per pixel, and adds the light that the map lets through, thicker near the sea; the sky pass does the same along the ray into the sky. `render/LightingSettings.h` turns `[lighting]` into those registers (`MakeStyle`; the colours of the cool fill, the tones and the haze of A and B are `StyleLookOf`), and `Models::DrawObjects` copies them into the frame buffer. All of it is 0 in the view "plain".
- Debug: the key L cycles the debug view of `gradeParams.z` in the frame buffer: everything, no shadows, no lamps, only the shadow, only the lamps, plain (the style left out: `MakeStyle` with `plain` true gives all zeros).

## Passes over the picture

The depth buffer of `Device` and the two depth textures of the ripple are `R32_TYPELESS`, with a `D32_FLOAT` depth view and an `R32_FLOAT` shader view (`Models::DepthViewOf`), so that a pass can read what the picture has drawn. Both passes below are one full-screen triangle made from `SV_VertexID` (the vertex shader of `ripple.hlsl`), bind the picture without its depth while they read it, put the pipeline back with `BindScenePipeline`, and add their result with the blend ONE, INV_SRC_ALPHA, so that no copy of the picture is needed. A pass that cannot be made is not an error: the log says so and the picture goes without it. Both are 0 in the view "plain".

- Ink lines (`Models::DrawLines`, `shaders/lines.hlsl`, maths in `lines.hlsli`, numbers in `[lines]` through `LineSettings.h`): after everything opaque and before the water, for the screen and for each ripple picture. A pixel is on an outline where it stands in front of its neighbours by more than a plane can explain (a ridge of 1 / z: zero on any plane at any distance and slant), on the near side only, and on an inner edge where the four triangles that meet at it turn by 30 degrees or more (full 15 degrees later). The width is in pixels and scales with the height of the screen; the inner edges fade out between `fade_near` and `fade_far`, the outlines thin beyond. `lines_blend.hlsli` gives `LineComposite` as a blend. Limits: the water, the halos and the sky are not in the depth, and terrain facets that turn by 30 degrees or more draw inner edges up to the fade distance.
- Rain (`Models::DrawRain`, `shaders/rain_drops.hlsl` and `rain.hlsl`, maths in `rain.hlsli`, numbers in `[rain]` through `RainSettings.h`): after the water and the halos, in the picture of B only, in two passes. The drops are one instanced draw of quads made from `SV_VertexID` and `SV_InstanceID` (no vertex buffer; 1,500 near, 3,500 middle, 4,500 far and 1,800 on the sea at a density of 1; constants `RainDropConstants`, 176 bytes, in b3), depth tested against the picture and not written. A drop is a place in the world that its number gives (`RainIndexHash`): its place relative to the camera is `RainAxis`, a box that follows the camera, so the drop is fixed in the world while it falls and comes in on the far side when it leaves. The vertex shader projects the head and the tail of the streak, makes the quad as wide in pixels as the drop is thick in the world (one pixel at least, fainter when thinner: `RainStreakCoverage`), fades it at the edge of its box, at the lens and under the sea, turns it toward the colour of the lamps of cbuffer Lamps within `glow_reach` metres (`RainLampLight`, a soft sphere; `RainLampHue`, `RainLampShare`, `RainLampMix`: a hue, and a share that never passes 1), takes it into the fog by its distance (`RainDistanceFade`, `RainFogMix`), drops it when its number is over the share that the height of the camera keeps (`RainKeep`; `Models::SetCameraClearance`, set every frame by `TownSession::BuildDrawTable` through `RainClearance`: the camera over the floor below it from `Moments::FloorAt`, or over the sea where that is higher or where there is no floor) and puts it out inside the circle of the lantern. The pixel shader gives it its shape and asks the shadow map (`MoonReach` of `frame.hlsli`): where the moon does not reach, under a roof, there is no rain. Rings on the sea are flat quads at the level of the sea (`Models::SetSeaLevel`, the town's `sea`: the water is not in the depth), seen in perspective. The rings on the ground are a pass over the depth (`rain.hlsl`, `RainRingConstants`, 176 bytes, in b3): the normal comes from the depth, they grow and fade on faces that look up up to `ring_reach`, and they are kept off by the same shelter. The same pass lays the rills: the normal from the depth is turned into the world with the axes of the camera (`RainNormalToWorld`), a face that is neither level nor a wall (`RainRillSlope`: 3 to 40 degrees) carries thin segments that run along the horizontal part of its normal, downhill (`RainFlowX`, `RainFlowZ`, `RainRill`), made in the frame of the flow from the world position so that they are fixed to the world; `rills` of `[rain]` scales them (`ringLook.z`: no register and no byte was added). `DrawRain` writes the frame buffer of B again before it (the circle of the lantern may have left that of A in it), and the shaders read b0 (Frame), b2 (Lamps), t0 and s0 (the shadow map) as the scene left them: `frame.hlsli` declares them for `models.hlsl` and for the rain, so that they cannot disagree. The hash is made of fractions and products, so that a CPU, a GPU and fused arithmetic agree.
- Wet look (`models.hlsl`, `styleMore.z` and `.w`; no register was added): in B the stone is darker, has a sheen and reflects a twentieth of the sky light; the sky, the haze of the far land and the sky in the water lean to the same overcast, and `MakeWet` makes the fog thicker. The circle of the lantern in B is drawn with the frame of A and is dry. The water in B under that cloud has no glint of the moon and fewer white crests far away (`RainGlint` and `RainSeaCrest` in `WaterPS`: A has an overcast of 0 and is as it was), and the halos are 30% stronger in the wet (`RainHaloBoost` in `HaloPS`); none of the three has a key of its own, they follow `overcast` and `wet` of `[rain]`.
- GPU time (`render/GpuTimer.h`): timestamp queries in a ring of four frames in flight, at most 48 timestamps each, read some frames later and never waited for. `Gpu` owns the timer and `Models` borrows it; `TownSession::Render` times the frame and the HUD, `Models` the shadow pass, the scene, the lines and the rain (`GpuScope`; a part begun several times in a frame adds up). A frame whose clock jumped is dropped. The title bar shows `gpu` and the times, or `gpu n/a` when the device gives none.

## Collision and the walking body

`TriMesh::PushOut` moves a ball out of the triangles near it: the closest point on each triangle (`scene/TriMath.h`), a few rounds.
`Moments::PushOut` does the same over the solid of a moment, the things that are open now and the circle of the lantern. They
only move the ball; speed is the job of the body.

How a query is kept cheap: a cell of the grid holds, in one row of memory, the box of each of its triangles, and a query reads
the box first. In the queries of the route solver, of the triangles in the cells round a ball 99% are farther away than the ball can
reach, and of those under a ray down 87% are not under it, so the closest point (or the barycentric coordinates) is worked out for the few that remain. A
triangle that is filed in several cells is met once, in the first cell of the query that holds it, which is found from the first
cell of the triangle: nothing is written during a query. The answers are the same, bit for bit, as those of a search of every
triangle (`tests/test_trimesh.cpp`); `PushOut` is about twice as fast and `HighestBelow` about one and a half times, and a pass
of the route solver (`tests/test_route.cpp`) takes half the time.

`Player` is three balls of the collision radius (feet, halfway, eye); the camera is the eye. A frame is cut into steps
shorter than the radius. In each step: the ground speed moves toward the keys with an acceleration (45 m/s^2 on the ground, 14 in
the air, where a body that is slower than its wish builds speed twice as fast as it bends: a jump is committed but a jump from
a stand gets somewhere); gravity (50 m/s^2 while rising, growing to 1.8 times that over the last 3.5 m/s of the rise, and 1.8 times while falling: a full jump of 1.8 m has its top after 0.25 s and is over after 0.45 s);
the jump (its rise is cut when Space is let go); the move; the push-out. The push removes the part of the speed
that goes into what was hit, so a floor ends a fall and a too steep slope turns it into a slide. The walk is taken away only
by contacts that are not ground: `Moments::WallPush` asks each triangle on its own (a floor touched in the same step is never
mixed into a wall: the sum of the two can point up), so a ramp keeps the walk and a wall stops it. A probe below the feet
decides whether the body stands (up to about 53 degrees). A body that stood and did not jump is kept on the ground when the
ground drops by up to 0.35 m in one step (`SnapToGround`), so it walks down ramps and low steps without small hops. Coyote
time (0.08 s) and a jump buffer (0.12 s) make the timing forgiving. A landing records how far the body fell, from the highest
point of the flight (`LastDrop`): a fall of more than 2.6 m costs a recovery of 0.1 to 0.4 s in which the body walks at 45% and
does not sprint, and every landing leaves a `LandWeight` that dies away in 0.3 s and is only drawn. There is no climb: a ledge is
jumped onto or it is a wall (docs/DESIGN.md 3.7).

`TownSession::PlaceEye` keeps the eye of the camera in `EyeFollow`: while the body rises the eye follows slowly (at most 0.5 m
behind), while it falls faster (at most 0.8 m ahead), on the ground it settles in about 0.3 s, a change of more than 5 m is a
teleport and is followed at once. The figure is therefore seen to rise in the picture, and a jump has height. The eye also dips
on a landing, by the length of the fall.

## Guidance

`scene/Guidance.h` follows the main path (`TownData::steps`, written by the model in the order the path is played). The goal is
the first step that is not done: a thing open, or the lantern set down at its spot; when every step is done, the signal mast. The
help is the lantern as compass (`scene/Flame.h`): its flame, in the hand and set down, leans toward the goal (18 degrees; 40 and
with sparks after 30 s without progress, where progress is a step done, a new 6 m cell of ground or a new closest approach by 4 m;
upright within 2 m of the goal). H asks for more in two steps: the lantern is raised and a beam sweeps for 6 s; a second press, only
after 90 s without progress, shows a frame round the thing to use and a line to it. `TownSession` also offers the prompts TAB (after
8 s of walking, to a player who has not switched) and M (after 40 s, to one who has not opened the map) (`Prompts.h`).

## The signal mast and the first frame

The sea wall hides the bell tower from the quay in both moments (`tests/test_firstminute.cpp` casts the rays), so the far goal is a
signal mast over it with three lamps (`TownData::emblems`, drawn by `scene/Emblems.h`): dark until the thing named in the file (the
bell of their district) is open, then warm and glowing in both moments. The first frame is set by the town file (`spawnYaw`,
`spawnPitch`): the heap of the quay, the winch of the sea gate and the lamps are in the picture for every lens and screen.

## The map

The model writes the plan of both moments (`TownData::plan`, cells of 0.5 m, a class each: water, cliff, building, street) and the
overlooks. `MapMemory` marks the cells the body has been near (15 m), has looked over from an overlook or has lit by solving a puzzle,
and holds the markers (ten at most, six shapes, the moment each was set in). `MapView` draws two sheets of tracing paper into the
overlay batch (neutral ink for what is in both moments, warm for A only, cool for B only, the sheet on top over the other) as smooth
shapes (`FillField`: 2 x 2 averages cut along a level, whole cells joined into rectangles), the fog over what is not seen, the rings of
the puzzles to solve, the things that change in their present state (`MapScene::thingOpen`), the player, the lantern, the tower with its
lamps and the markers; it needs no pass of its own. The ink and the
fog are kept in a `MapCache` (a second `OverlayBatch`) and made again only when the cells seen, the sheet, the mode or the window change.
The batch holds 240000 vertices; the largest map (the whole town seen, every zoom) uses about 150000. While it is open `TownSession` stands still, the pointer is free (`Window::CursorClient`, `SetCaptureAllowed`) and
Esc closes it (`SetEscapeQuits`, `ConsumeEscape`).

## The overlay

`OverlayBatch` collects what is drawn over the picture in one frame as triangles in screen pixels: rectangles, frames and
text in `Font5x7`, a bitmap font written for the project (each row of lit pixels of a glyph is one rectangle). `Overlay`
copies the batch into one dynamic vertex buffer (pixels to clip space, sRGB to linear) and draws it last, with alpha
blending and without depth. `Hud` fills the batch; `Prompts` decides which prompt it shows from a small `Input` that
`TownSession` fills from the game (`ChoosePrompt`), so the rule is tested without a window.

## Device recovery

`Present` reports a removed or reset device; `Device` only sets `Lost()`. `TownSession::RecoverDevice` then shuts down the
`Gpu` object (`app/Gpu.h`: every GPU object in one place), makes a new `Device` and initialises everything again (`Gpu::Recover`),
at most five times per run (`kMaxRecoveries`). The town, the body and the camera live outside it and are kept. F9 runs the same
path for testing.

## Tests

Each file in `tests/` is a program of its own: `tests/run_tests.ps1` builds and runs them with MSVC, and the header of each
file gives the g++ command, which `tools/run_tests.py` reads, so there is one list of sources and nothing to keep in step. All but
`test_mesh.cpp` share `tests/check.h`. None needs a window or a GPU: the shader maths of `shaders/lighting.hlsli`
is written in the part of HLSL that is also C++ and runs through `tests/hlsl_shim.h`, and `test_route.cpp` plays the main path
of the whole town with a solver and reports any way round a puzzle. The solver has two bodies: the intended one (the step and the
jump that the main path is made for) and a maximal one (the whole jump of 1.8 m and a running jump by the rule of `tests/reach.h`, which
`test_player.cpp` holds to the real controller), so that a way round that only the better body finds is seen too.

## Debugging

- Every GPU object is named `<System>.<Resource>`; every pass is a `GpuEvent` (RenderDoc, PIX, the VS graphics debugger).
- Debug builds: the D3D11 and DXGI debug layers, a break on error under a debugger, a leak report at exit.
- `logs/dual.log`: the town loaded, things opened, the lantern, refused switches, falls, jump heights.
