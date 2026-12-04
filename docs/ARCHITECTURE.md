# Architecture

The code as built: one program that loads the town as data and walks a body through it in two moments. The design is [DESIGN.md](DESIGN.md); the rules of the code (units, coordinates, colour, depth) are in [CONVENTIONS.md](CONVENTIONS.md). An earlier prototype with hand-placed rooms and puzzles was removed on 2026-11-26 and stays in the git tag `m2-greybox`.

## Repository layout

| Path | Contents |
|---|---|
| `src/` | the game: `core`, `scene`, `render`, `app` and `main.cpp` (see Modules) |
| `shaders/` | HLSL, compiled by the game at start |
| `data/` | `town.dlt`, the town as data, and `town.source`, the hash of the map it was built from: both written by `python tools/dlmap.py build` and not in git |
| `config/` | `default.ini`, every tunable value |
| `tests/` | the logic tests, `check.h` (the shared check macro) and `run_tests.ps1` (MSVC) |
| `tools/` | `check.ps1` (the one-command check on Windows); `run_tests.py` (the same tests with g++ or clang++ on any system); `affected_tests.py` (which tests a change can reach); `dlmap.py` (the map tool) and `map/` (its modules, see The map tool) |
| `docs/` | design, build, architecture and conventions |

## One frame

```text
WinMain > RunApp
  once:  log file, config, window (DPI aware), the town (TownData::Load), Gpu::Init (Device, Models, Overlay;
         the polygons of the town baked into the static batch of each moment), TownSession: the solid of both moments,
         the body at the spawn point
  frame: TownSession::Run
         1. Window::PumpMessages
         2. lost device (or F9)   > RecoverDevice: every GPU object made again on a new Device; the town and the body stay
         3. F5                    > ReloadConfig
         4. resize                > Device::Resize
         5. LookWithMouse, ReadKeys, MapKeys   > the mouse turns the camera (not while the map is open); the edges of Space, E, R, H, M
         6. SwitchMoment          > Tab goes through the LayerGuard (a switch into something, or into the water of the other moment, is refused)
         7. UpdateCamera, Models::Update       > the camera keys; the ripple clock
         8. MoveBody (walking)    > WalkAndUse: Player::Update against the solid of the moment (Moments, with the circle of the lantern),
                                    E (HandleUse: a thing of the past, else the lantern); ReturnFromFall: water, falls, R;
                                    PlaceEye: the landing dip, the eased eye, the orbit camera pulled in by walls
            PushFlyingCamera (flying)         > Moments::PushOut on the camera ball
         9. UpdateGuidance        > the goal and the progress of the embers; what the body has seen (MapMemory)
        10. BuildDrawTable        > the sea round the eye, the lantern and its embers, the things and their traces,
                                    the avatar, the halos > Models::SetObjects; the moving lamps > Models::SetMovingLamps
        11. Render                > the shadow map and the picture of one moment, or the ripple; the overlay (HUD, and the map when open); Present;
                                    the GpuTimer brackets the frame and its parts
        12. UpdateTitle           > adapter, frame and GPU time of the parts, body, moment, place, falls
  end:   Gpu::Shutdown (the debug layer reports leaks), log closed
```

What is drawn and what is solid come from the same data in the same frame, so they cannot disagree.

## Modules

```text
main
 +- app      AppConfig, Gpu, Input, TownSession                                         > render, scene, core
 +- render   Device, Models, MeshData, LayerRipple, Projection, ShaderCompiler, GpuDebug, Overlay,
             OverlayBatch, Font5x7, StaticBatch, Hud, MapView, Lights, ShadowMath, LightingSettings,
             LineSettings, RainSettings, GpuTimer                                         > core, scene (data only)
 +- scene    Camera, EyeFollow, SceneData, TriMath, TriMesh, Moments, Player, TownPlayer, Figure, Avatar, Town,
             Lantern, LanternModel, Things, Notebook, Ledger, Guidance, Flame, Lamps, MapMemory, LayerGuard,
             Prompts, TownEffects                                                          > standard library only
 +- core     Log, Assert, Config, Window                                                  > standard library, Windows
```

A dependency only points down. `app` is the game loop and the only place that reads the keyboard; `render` is the only place that talks to Direct3D. Everything in `scene` and the pure parts of `core` and `render` have no Windows or Direct3D dependency and are tested without a window.

| Module | Job |
|---|---|
| `app/TownSession.h` | the frame loop of the town, in steps of about 20 lines |
| `app/Gpu.h`, `AppConfig.h`, `Input.h` | the GPU objects made and lost together; the config of the program; the keyboard |
| `scene/Town.h` | reads `data/town.dlt` (version 8); bakes the drawn polygons; builds the solid of each moment; the things (push, take, give, read) with their items, lines and what comes after what |
| `scene/TriMath.h`, `TriMesh.h` | the closest point of a triangle; triangles filed in a grid of 4 m cells, each with its box, and the push-out of a ball |
| `scene/Moments.h` | the solid of both moments with the circle of the lantern; the push-out and the wall push |
| `scene/Lantern.h`, `LanternModel.h` | set down in A, a circle of A in B; the traces of things changed in A; the model of the lantern and its post |
| `scene/Things.h` | the things that change: opened, taken or given in A, a trace in B (the causal rule); a mark read in either moment (or in B inside the circle of the lantern, for a mark of A) and remembered as read; a thing that comes after another exists only once that one is open; a paper and a mark are drawn, never solid |
| `scene/Notebook.h` | the notebook: four pages (the questions), the lines of the marks read under their page, once each, and what has not been looked at |
| `scene/Ledger.h` | what twelve years do: B as a function of A, by a table of rules |
| `scene/Guidance.h`, `Flame.h` | the goal (the nearest unread mark, of the question read last), the progress of the player, the embers that drift toward it after 30 s without progress, the two steps of H |
| `scene/MapMemory.h`, `render/MapView.h` | what the player has seen and the markers; the map drawn on two sheets of tracing paper |
| `scene/Player.h`, `TownPlayer.h` | the walking body (walk, sprint, jump, step, clamber, landing; there is no wall climbing) and the camera clearance |
| `scene/Figure.h`, `Avatar.h` | the tools that make a figure out of triangles (closed shapes and two-faced sheets of cloth); the traveller: one mesh of about 6,500 triangles in eight batches made on the CPU every frame from a pose (gait from the speed with two-bone legs on an ankle path, the push-off and the reach of a jump, the landing, leans into a start, a stop and a turn, cloak and hood moved by wind, fall and turn), plus the lantern and its embers as objects |
| `scene/EyeFollow.h` | the height at which the camera holds its eye: it lags a jump, follows stairs closely, snaps to a teleport |
| `scene/LayerGuard.h`, `Prompts.h`, `TownEffects.h` | refuses a switch into something; the one key prompt; the sea round the eye and the ring of a return |
| `render/Hud.h` | the overlay of one frame: the prompt, the status, what the hands hold, the last line read or heard, the notebook page |
| `render/Lights.h`, `scene/Lamps.h` | the choice of the 32 point lights for a frame (moment, distance, flicker); the lamps of the town file, the lantern, the halos |
| `render/ShadowMath.h`, `LightingSettings.h` | the shadow box on the texel grid; every number of `[lighting]`, the looks of A and B and their registers |
| `render/LineSettings.h`, `RainSettings.h`, `GpuTimer.h` | the ink lines and the rain settings; the GPU time of the parts of a frame |

## The town

The map tool writes the town as data (`python tools/dlmap.py build` writes `data/town.dlt`; see The map tool). `scene/Town.h` reads it: the lights and materials of the two moments, the places and the ways of the plan, the lamps, the overlooks, the plan of the map, the things, and the polygons with their moment and kind (solid, terrain, overlay, water).

- **Drawn:** `TownData::BakeLayer` gives one batch per moment, each polygon a fan of triangles with one normal, from both sides (the polygons of the town file have no fixed winding; terrain and water only from above). `BakeWater` gives the water of A for its own pass.
- **Solid:** `TownData::BuildMesh` gives a `TriMesh` per moment (solid and terrain polygons); `TriMesh::PushOut` moves a ball out of them. `Moments` holds both and the circle of the lantern. A query writes nothing, so any number may run on one mesh at the same time.
- **The lantern:** set down in A it keeps a sphere of A (3.5 m) in B. `Moments::PushOut` in B takes a triangle of A when its nearest point to the ball lies inside the sphere, of B when outside. Drawn: in B the static batch of B without the inside of the sphere, then the batch of A in A's light only inside it, with a warm rim (`LanternClip` in `shaders/models.hlsl`). The water of A is water inside the sphere in B.
- **Things that change** (`scene/Things.h`): from the town file (a verb, an item, a line, a handle and boxes, each in its moments and one state). E at a handle in A uses the thing in A and B at once: OPEN, PUSH (the boxes of its second state), TAKE (a paper into the hands, one at a time), GIVE (to a person: he needs the paper, and the thing opens; anything else is refused with his line and nothing is lost); in B a handle does nothing, except a mark (READ), which is read in the moment it stands in, or in B inside the circle of the lantern when it stands in A. An opening that would close on the body is refused. The boxes of the present state are extra solids, drawn as cubes.
- **The clamber** (`scene/Player.h`): walking into a ledge whose level top is more than a step and up to 2.0 m over the feet and at least 0.5 m deep, with room for the whole body along the way over the edge, carries the body up in 0.6 s; the height is measured from where the body stood, so a jump adds nothing. While it lasts `TownSession` ignores TAB.
- **The loop:** `TownSession` walks, switches, opens a thing or sets the lantern down, sinks in water, falls and returns to the last place the body stood still on (one where it stands in both moments without the circle, so a return never ends in a wall or the air).

## The ledger

`scene/Ledger.h` is the rules of `docs/DESIGN.md` 3.9 as data and one function. A `Subject` (a seed, a plank, a crate, an iron mechanism) at a place with some of five facts (soil, sun, roof, wall, sea) is looked up in a `Table`: a row says that this stuff at a place that has all of `need` and none of `forbid` becomes this, and the first matching row decides. A prop, a dam and what a person keeps are the same table. There is no state: the same question gives the same answer in any order, and B is computed from A each time. `Problems()` reads a table back for a row that can never match or a tree that cannot be climbed. The ledger is not wired into the game yet: the town file has no facts of places and B is not drawn from it. `tests/test_ledger.cpp` tests it on its own and `test_things.cpp` checks that the crates and iron things agree with it.

## Layers, the batch and water

Every object carries a layer mask (A = 1, B = 2, both = 3); a draw call and a collision skip an object whose mask does not hold the layer. Each layer has its own theme (light, sky, background, fog, stone tint), never mixed. The model shader gives the city the tint of the layer and fogs everything by distance. The renderer also draws a world-aligned sky before the opaque scene, using the full-screen triangle of the ripple.

`LayerRipple` keeps the timing of a switch. While none runs, one layer is drawn to the back buffer. During a ripple `Models::DrawRipple` draws the outer and inner layer into two off-screen pictures (sRGB colour and their own depth) and one screen-covering triangle (`shaders/ripple.hlsl`) takes each pixel from one or the other and draws a glowing ring. Tab during a ripple turns it round: only the radius changes.

The town is baked once into one vertex buffer per layer (`BakeLayer`, `StaticBatch`: world positions and normals, linear colour with a city flag, shader parameters), drawn with one call per layer; moving and changing objects are drawn one by one; the baked list is kept on the CPU so a new device after a loss bakes it again.

Water (the baked still water of A, the sea, objects of a water material) is drawn after everything opaque, sorted far to near, blended and without writing depth. A body in water sinks for a short time before it comes back, and the view is tinted. `TownData::Submerged` answers whether a point is under water in a moment, with the circle of the lantern.

## Light

The model shader (`shaders/models.hlsl`) lights a surface with five terms: sky light, the sun of A or moon of B (Lambert times the shadow), a highlight, the surface's own glow and the lamps of the moment. The sum is faded into the fog and goes through a soft shoulder (`Finish`). The maths that needs no texture or buffer is in `shaders/lighting.hlsli`, written in the part of HLSL that is also C++, so `tests/test_lighting.cpp` and `test_style.cpp` run it.

- **Shadow:** the casters of the moment are drawn first into one 32-bit depth texture from the light, with an orthographic box that follows the camera and moves on the texel grid (`FitSunShadow`); no pixel shader.
- **Lamps:** the town's lamps come from the file, moving ones every frame. `SelectLamps` takes the 32 that matter for the camera, fades them with distance and flickers them; they go to the `Lamps` constant buffer. **Halos** are soft additive spheres round the nearest lamps.
- **Style:** the pixel shader builds `StyleParams` from the eight registers that end the 480-byte frame buffer; each part is a function of `lighting.hlsli` run as C++ in `tests/test_style.cpp` (hard sun tones, cool fill, clouds, rim, lamp rings, painted stone, haze, grade).
- **Debug:** the key L cycles the debug view in the frame buffer: everything, no shadows, no lamps, only the shadow, only the lamps, plain.

## Passes over the picture

The depth buffer of `Device` and the two ripple depth textures are `R32_TYPELESS` with a `D32_FLOAT` depth view and an `R32_FLOAT` shader view, so a pass can read what the picture has drawn. The passes below use one full-screen triangle, bind the picture without its depth while they read it, and add their result with the blend ONE, INV_SRC_ALPHA so no copy of the picture is needed.

- **Ink lines** (`Models::DrawLines`, `shaders/lines.hlsl`, `[lines]`): after everything opaque and before the water, for the screen and each ripple picture. A pixel is on an outline where it stands in front of its neighbours by more than a plane can explain (a ridge of 1 / z), on the near side only, and on an inner edge where four triangles that meet at it turn by about 30 degrees or more.
- **Rain** (`Models::DrawRain`, `shaders/rain_drops.hlsl`, `rain.hlsl`, `[rain]`): after the water and halos, in B only, in two passes. The drops are one instanced draw of quads made from the vertex and instance ids (no vertex buffer), depth tested against the picture; each is a place in the world in three boxes round the camera. A second pass adds rings on faces that look up and on the sea, rills on slopes, and the shelter read from the moon's shadow map. In B the stone is darker with a sheen, the sky is overcast and the fog thicker; the circle of the lantern is drawn with A's frame and is dry.
- **GPU time** (`render/GpuTimer.h`): timestamp queries in a ring of four frames in flight, read some frames later and never waited for; the title bar shows the times or `gpu n/a`.

## Collision and the walking body

`TriMesh::PushOut` moves a ball out of the triangles near it. A cell of the grid holds the box of each of its triangles in one row of memory and a query reads the box first: in the route solver 99% of the triangles near a ball are out of reach and 87% of those under a ray are not under it. A triangle in several cells is met once, in the first cell of the query that holds it. The answers are bit-for-bit the same as a search of every triangle (`tests/test_trimesh.cpp`).

`Player` is three balls of the collision radius (feet, halfway, eye); the camera is the eye. A frame is cut into steps shorter than the radius. In each step: the ground speed moves toward the keys with an acceleration; the speed in the air (kept up to `airSpeedMax` and bent by the keys); gravity (a little stronger when falling, eased in round the top); the jump (one height); the move; the push-out. The push removes the part of the speed that goes into what was hit, so a floor ends a fall and a too-steep slope turns it into a slide. Walk is taken away only by contacts that are not ground (`Moments::WallPush` asks each triangle on its own, so a floor touched in the same step is never mixed into a wall). A probe below the feet decides whether the body stands (up to about 53 degrees); a body that stood and did not jump is kept on the ground when it drops up to 0.35 m in a step. A body that stood and walks into a step at most `stepHeight` (0.45 m) high goes up onto it without a jump (`StepUp`, as the step offset of the engines): rays down in front of the foot find a riser (a rise steeper than 45 degrees: a ramp is not a step, so a wall beside a ramp never lifts the body) and the nearest level floor past it, the body is lifted onto it if it fits there, one step at a time, and is held at that height on the lip (`HoldOnLip`) until its round foot is over the step. The solid body goes up in one simulation step; what is shown (`Feet`, `Eye`: the figure and the camera) eases after it with a time constant of 0.07 s (the step smoothing of the view in Source), so a stair of risers looks like a ramp; `SolidFeet` and the balls are the solid body. Coyote time and a jump buffer make timing forgiving. A landing records the fall (`LastDrop`): a long fall costs a short recovery, and every landing leaves a drawn `LandWeight`. There is no wall climbing (a ledge is clambered, below). A landing keeps most of the speed; `Launch` and `LandingSoon` tell the figure when the feet have just left the ground and when the floor is near. Numbers are in `[player]`.

The clamber (`Player::TryClamber`) is tried when a step up has failed and the body walks into the wall: it looks for a level top 0.1 m at a time along the walk, checks that the body can pass from the face to where it ends up (a ball inside even a thin wall meets its face on the way in), and then `StepClamber` carries the feet up the face and over the edge. `tests/test_clamber.cpp` holds it to ledges and walls made there.

`TownSession::PlaceEye` keeps the eye in `EyeFollow`: it follows a rising body slowly and a falling one faster, settles on the ground, and follows a teleport at once, so the figure is seen to rise in the picture.

## Guidance

`scene/Guidance.h` is the lantern as compass (`scene/Flame.h`, `docs/DESIGN.md` 10.3). Its goal is the nearest mark that exists and has not been read, of the question the player read last while one is left of it (`Things::LastRead`), else of any question; it stays the goal until it is read. Nothing is "the next thing to do" (3.4): the help points at a place to read, never at an act. The embers stand upright and calm until 30 s without progress (a new cell of ground, or a new closest approach), then lean toward the goal with some sparks, and after 90 s further and with more. H raises the lantern and sweeps a beam toward the goal, and, after 90 s without progress, a second press frames the mark. With every mark read the goal is -1 and nothing is shown. Marks are the clues of the town file (`Verb::Read`); the map does not show them.

## The first frame

The first frame is set by the town file (`spawnYaw`, `spawnPitch`) and by the place of the start: the heap of wreck across the quay, the mast of the Alba outside the sea gate and the dark lighthouse above the town are in the picture for the lens of the game on 16:9 and 16:10 and for a wide lens on 4:3 as well, and nothing of the town stands in the way of their rays (`tests/test_firstminute.cpp`; `tools/map/island/sight.py` holds the same on paper).

## The map

The map tool writes the plan of both moments (cells of 1 m, a class each: water, cliff, building, street; the highest surface of a cell decides) and the overlooks. `MapMemory` marks the cells the body has been near or has looked over from an overlook, and holds the markers. `MapView` draws two sheets of tracing paper into the overlay batch (neutral ink for both moments, warm for A, cool for B) as smooth shapes (2 x 2 averages cut along a level), the fog over what is not seen, the things that change in their present state (not the papers and the marks, and not what is not there yet), the player, the lantern and the markers; nothing shows through the fog; it needs no pass of its own. Ink and fog are kept in a `MapCache` and made again only when what they show changes. While it is open `TownSession` stands still and the pointer is free.

## The overlay

`OverlayBatch` collects what is drawn over the picture in one frame as triangles in screen pixels: rectangles, frames and text in `Font5x7`, a bitmap font written for the project. `Overlay` copies the batch into one dynamic vertex buffer and draws it last with alpha blending and no depth. `Hud` fills the batch; `Prompts` decides which prompt from a small `Input` that `TownSession` fills, so the rule is tested without a window.

## Device recovery

`Present` reports a removed or reset device; `Device` only sets `Lost()`. `TownSession::RecoverDevice` then shuts down the `Gpu` object (every GPU object in one place), makes a new `Device` and initialises everything again (`Gpu::Recover`), at most five times per run. The town, the body and the camera live outside it and are kept. F9 runs the same path for testing.

## The map tool

`tools/dlmap.py` is the one entry (check, island, build, play, view, lint, clean); its modules are in `tools/map/`, Python 3 with NumPy (Pillow for pictures, Matplotlib for the plan). It is not part of the game: the game reads only the file it writes.

| Module | Job |
|---|---|
| `island/spec.py`, `geo.py`, `terrain.py` | facts used by more than one part (landmarks, levels, grades, the numbers of the first question, the overlooks, the lines of sight kept clear, the rewards of dead ends: a number is written once); helpers on polylines; the ground as one height field (the coast, the shelves, rock from noise, the dry-stone terraces, a level sea bed) and the levelling of squares and pads |
| `island/ways.py`, `carve.py`, `net.py` | the net as data, drawn by hand (kind, width, line, the moments it is open in, pinned heights, declared joins), the keep-outs and the check for ways that cross without a join; each way given a profile with its ends pinned and its grade held, and cut into the ground without undermining a way cut before; the joins and the net as a graph in two moments (NetworkX: reach, loops, dead ends, the routes that share nothing) |
| `island/lots.py`, `world.py`, `finds.py`, `numbers.py` | the named buildings and houses in lots along the lanes, on the side the plan says (the north lanes on the sea side only), never on a way or across a line of sight; the island built once (`build_world`) and the things of each moment (`objects`: each part has its own seeded generator); the table of finds (what there is to find, one row each: its place, its moments, its scene or its line); the numbers and tables that DESIGN quotes |
| `island/mesh.py`, `ground.py`, `sight.py`, `checks.py` | the triangle soup (a role and a solid flag for each triangle) and the palette of A; the colour and material of every cell of the ground and its triangles (level cells of one material merged into rectangles); rays over the ground and the houses; the paper gate (19 checks) |
| `island/parts/` | what stands on the ground, by kind: `houses.py` (a house, the church shell), `tower.py` (the bell tower: a hollow shell, a stair of landings, the belfry floor, the bell), `landmarks.py` (the lighthouse, the market hall with its upper hall and outside stair), `harbour.py`, `fair.py` (A only), `planting.py` (trees, shrubs, olives), `edges.py` (stairs, walls, the cemetery, benches, what closes a way in the other moment, the fallen houses), `q1.py` (the first question: the heap, the office, the hut as a room, the crate, the gate, the Alba, the marks, and the marks of the table of finds), `q2.py` (the second question: the portal of the stall stair, the lintel block, the apple crate, and the olive pot), `church.py` (the third question: the porch, the fair's steps, the rope and the gold wheel), `lighthouse.py` (the hollow lighthouse: shell, the stair round the newel, the lamp room and gallery, the keeper's log), `q4.py` (the fourth question: the keeper's cottage as a room, the cellar under the bell stair, the child's lantern), `underground.py` (the way under the headland: the cave, its stair of landings and the crypt, cut out of the ground), `blocks.py` (the frame of a building, solids swept along a line), `ruins.py` (the corner house and the east shed after the storm: B only), `roofs.py` (the crate ladder, the net loft, the raft, the orchard terraces), `scenes.py` (the props of a scene, from the table of finds) |
| `town/` | the island as the town of the game: `materials.py` (a material per role and colour, B from A), `places.py` (places and streets), `plan.py` (the plan of the map), `__init__.py` (the triangles of A and B merged, the sea, the things, `make_town`); `slice_csv.py` (data/slice.csv, the table of finds for the C++ tests) |
| `plan/` | the slice of the harbour, the market and the church as platforms on paper (made from the numbers and shapes of the game and the ways and the tunnel of the built island): the model (floors, joins, acts), the checks (the net, the heights of 7.4, the finds), the drawings; `python tools/map/plan check` and `draw` |
| `preview/` | a software renderer (a NumPy z-buffer with a shadow map, three hard steps of light, an ink line from depth and normals), the named pictures and the plan drawing: they judge shapes, light and sight, and are no test of the game |
| `dlt.py` | the writer of `data/town.dlt` and a reader with the rules of `TownData::Parse`; the light of the two moments (`LIGHT`, read by `tests/test_style.cpp`) |
| `lint.py`, `checks.py` | code that nothing reads (a dead function, an unused import or local, a dead branch, a name defined twice) fails `dlmap check`; `Report` is the one way the tool counts checks |

The town builds in under a second. `data/town.source` holds the hash of the plan that `data/town.dlt` was built from: `dlmap check` fails when the file is missing or older than the plan, and `tools/check.ps1` builds it again.

## Tests

Each file in `tests/` is a program of its own: `tests/run_tests.ps1` builds and runs them with MSVC, and the header of each file gives its g++ command, which `tools/run_tests.py` reads, so there is one list of sources. All but `test_mesh.cpp` share `tests/check.h`. None needs a window or a GPU: the shader maths runs through `tests/hlsl_shim.h`, and `test_route.cpp` plays the harbour with a solver (it walks, jumps, clambers and switches) in four stages (nothing done, the crate pushed, the gate opened, the lantern set down) and reports any way round an act. The solver has two bodies: the intended one and a maximal one (the whole jump and a running jump by the rule of `tests/reach.h`, which `test_player.cpp` holds to the real controller), so a way round that only the better body finds is seen too.

## Debugging

- Every GPU object is named `<System>.<Resource>`; every pass is a `GpuEvent` (RenderDoc, PIX, the VS graphics debugger).
- Debug builds: the D3D11 and DXGI debug layers, a break on error under a debugger, a leak report at exit.
- `logs/dual.log`: the town loaded, things opened, the lantern, refused switches, falls, jump heights.
