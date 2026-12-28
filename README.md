# DualLayer

日本語：1980年ごろ、日本語が話される架空の小さな島に嵐が来る一日。ナギは亡き母のインスタントカメラを手に、妹ソラがその日に撮った写真の中へ入り、止まった三つの時刻（正午、夕方、嵐が過ぎた深夜）に戻ります。悪い人は誰もいません。あの夜の災害は、それぞれが知っていることの中で正しいと思った小さな判断が重なって起きました。深夜で結果を見て、写真を手がかりにその時刻へ戻り、一つの小さなことを変える。すべての行動は最初からでき、足りないのは「なぜ」を知ることだけです。戦闘のない三人称 3D 探索パズルで、C++20 と Direct3D 11 により、ゲームエンジンを使わずに制作しています。

DualLayer is a third-person 3D exploration puzzle without combat.
On a small invented island where Japanese is spoken, about 1980, on a day that ends in a storm, Nagi steps into the photos that her sister Sora took that day with their late mother's instant camera, and returns to three frozen moments: noon, evening and the night after the storm.
No one is to blame: everyone made small decisions that were reasonable with what they knew, and together they became a disaster.
The night shows what went wrong; a photo leads back to the moment where one small thing can be changed.
Every act can be done from the start; only knowing why is missing.
It is written in C++20 and Direct3D 11 without a game engine.

Status: the game can be played from the title to the ending: the opening, the four threads, the finale, the ending and the walk in the calm after it ([DESIGN](docs/DESIGN.md) 5 and 8).
Still missing: the voices (the crowd, the spoken warning and Suzu's song wait for recordings), a few sounds of things handled and the final text of many lines. The footsteps, the night's rain, the sea, the camera, the pencil, the knock, the horns and the two crashes of the opening are cut from recordings under CC0 (`third_party/recordings`); the other 27 sounds are computed by the project's own code (`tools/sound`).
What the core version lacks is listed in DESIGN 8.7, the open points in 14.

Demo video: not yet published.

## Highlights

- Own engine code: rendering, collision, the walking body, shadows, point lights, the map and device-loss recovery are written for this project on Direct3D 11 and DirectXMath, with no game engine; the third-party files are the fonts and the SMAA shader with its tables ([Architecture](docs/ARCHITECTURE.md)).
- One picture in floats: the scene is kept in a 16-bit float picture and graded in one last pass, with bloom, lamp halos, glints and reflections on the water marched in screen space.
- Photos as doors: raised at the spot where a photo was taken, the camera lays it over the view, and the shutter leads into its moment. A ripple composites two renders, each with its own props and light and shaded only on its own side of the circle (DESIGN 3.1).
- One table of rules: what is changed at noon shows in the evening and in the night after it, worked out from the facts of one saved day (DESIGN 3.3, 3.14).
- A map tool with one entry: `python tools/dlmap.py` holds the island as data (ground, ways, houses, finds), checks the plan (the net as a graph, grades, joins, sight lines, an audit of physical sense), writes the game's town file and starts the game on it. The file is read back by the same rules as the game's parser.
- Tests without a GPU: more than 80 logic tests run without a window, on Windows with MSVC and on any system with g++ or clang++ (`python tools/run_tests.py`). The shader maths is HLSL that also compiles as C++, so the tests run it on the CPU, and a route solver proves the island can be walked. The whole game is also played by scripts, from the title to the title again (`python tools/playthrough.py`).

## Build and run

Requirements, build steps, keys, configuration and tests are in [docs/BUILD.md](docs/BUILD.md).

## Tested on

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 8840HX |
| Memory | 15.2 GB |
| GPU | NVIDIA GeForce RTX 5060 Laptop GPU (driver 32.0.16.2124); AMD Radeon 610M is also present |
| Display | 2560 x 1600, 150% scaling |
| OS | Windows 11 Home |
| Toolchain | Visual Studio Community 2026 (18.12), as in [docs/BUILD.md](docs/BUILD.md) |

## Where to start reading

| Topic | Files |
|---|---|
| The causal rule | src/scene/Day.h, src/scene/Ties.h, src/scene/Things.h |
| Photos and the viewfinder | src/scene/PhotoSpots.h, src/scene/Viewfinder.h, src/render/ViewfinderPass.h |
| Collision and the walking body | src/scene/TriMesh.h, src/scene/Moments.h, src/scene/Player.h, src/scene/PlayerStep.h |
| The skinned character | src/render/SkinModel.h, src/render/ClipStates.h, src/render/FootIk.h, tools/skin/cook.py |
| Light and shadows | shaders/lighting.hlsli, shaders/scenelight.hlsli, src/render/ShadowMath.h, src/render/Lights.h |
| Route proof | tests/test_route.cpp |
| The map tool (Python) | tools/dlmap.py, tools/map/island/ (the island as data and as a world), tools/map/town/ and tools/map/dlt.py (the town file) |

## Documents

| Document | Contents |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | What the game is and why: story, mechanics, art, the map, the four threads, guidance, limits, the order of work, open points |
| [docs/BUILD.md](docs/BUILD.md) | How to build, run, test and check, and the map and art tools |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The code as built |
| [docs/CONVENTIONS.md](docs/CONVENTIONS.md) | Rules that hold in every file: space and maths, rendering, the body and collision, code and data, hand-made art |
| [CHANGELOG.md](CHANGELOG.md) | Milestone records and known issues |

## Role

Single developer: game design, level design, code, tests and documentation.

## License

No license has been chosen yet.
Until then the repository has no LICENSE file, which means all rights reserved: the code may be read but not reused.
