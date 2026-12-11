# DualLayer

日本語：小さな港の島の「過去」（大嵐の前夜、祭りの最後の夕暮れ）と「現在」（その12年後、にわか雨と星の夜の廃墟）を切り替えて探索する、戦闘のない 3D 探索パズル。島は小さく、見える場所にはどこへでも行けます。現在で日記や刻み跡や朽ちた支柱を見つけ、あの夜に何が起きたかを理解し、過去で一つだけ行動する。過去で行ったことは12年後の姿として現在に現れ、その逆は起きません。鍵はなく、すべての行動は最初から可能で、足りないのは知識だけです。C++20 と Direct3D 11 で、ゲームエンジンを使わずに制作しています。

DualLayer is a 3D exploration puzzle without combat, set on one small harbour island at two moments: A, the last evening of a fair before a great storm, and B, the same island twelve years later, a ruin under passing showers and stars. The island is small and open: what is seen can be reached, and exploring is rewarded. The present holds the answers; the past can still be changed. The player finds traces in the present (a diary, a carving, a rotted prop), understands what went wrong on that evening, and acts once in the past. What is done in the past is what twelve years make of it in the present; nothing done in the present changes the past. There are no keys: every act can be done from the start, and only knowledge is missing. It is written in C++20 and Direct3D 11 without a game engine.

**Status:** prototype in progress (milestone m2-layers). The engine, the switch, the lantern, light, rain, collision, the walking body and the rules of things are built and tested; the island is built whole with questions 1 to 3 as acts in the past. The harbour is modelled by hand in Blender and cooked into the game; the lantern rule, big things on slots, crates moved by hand and the first minute are playable there. The traveller is a VRoid character skinned on the GPU and moved by clips with foot IK; the picture is kept in floats with bloom, lamp halos and glints on the water. Built and timed with MSVC on the machine below; next is the look changed from the root (a key frame, scene colour from a palette, the sky, sharp reflections), then the people of the island, sounds and the short ending of the first question ([DESIGN](docs/DESIGN.md) 12).

**Demo video:** not yet published.

## Highlights

- **One rule, two worlds.** The only mechanic is switching between A and B. What is done in A changes what is found in B; the reverse never happens. A short table of what twelve years do (growth, rot, rust, a prop that fails) is built and tested; computing the whole of B from it is designed for the island.
- **A knowledge lock (first question built).** The island is open from the start. Each of four questions (why the boat sank, why the stair was blocked, why the bell was silent, why the lighthouse was dark) is answered by exploring the present and acting once in the past; the first three are built on the island and the fourth is built up to its finale.
- **Own engine code.** Rendering, collision, the walking body, shadows, point lights, the map and device-loss recovery are written for this project on Direct3D 11 and DirectXMath. No game engine and no other third-party library.
- **Hand-painted light.** The sun of A and the moon of B cast shadows. Lamps are point lights. Hard sun tones, cool shadows, drifting cloud shadows and light shafts give a painted look; one key shows the plain light for comparison. The picture is kept in floats and graded in one last pass, with a soft bloom, lamp halos as glow in the air and glints on the water. In the present a fine rain falls as streaks placed in the world, sheltered by the moon's shadow map; forms part by light and haze, with no ink lines.
- **A map tool with one entry.** python tools/dlmap.py holds the island (ground, ways, houses, the first question) as data, checks the plan (the net as a graph in two moments, grades, joins, sight lines), draws it in both moments, writes the map file of the game and starts the game on it. The file is read back by the same rules as the game's parser.
- **Tests without a GPU.** Thirty-three logic tests run without a window, on Windows with MSVC and on any system with g++ or clang++ (python tools/run\_tests.py). The shader maths is plain C++-compatible HLSL, so the tests run it on the CPU. A route solver plays the harbour, walking, jumping, clambering and switching, and reports any way round an act. One command (tools/check.ps1) runs the tests, a full Debug and Release build, a short play of the game and a repository check.

## Build and run

- Build the map once (Python 3 with NumPy, SciPy, Shapely, scikit-image, Pillow and Matplotlib: python -m pip install -r tools/map/requirements.txt; about 5 s): python tools/dlmap.py build.
- Open DualLayer.slnx in Visual Studio 2026 (workload: Desktop development with C++, toolset v145, Windows SDK 10.0.26100.0).
- Choose Debug \| x64 and press F5. Click into the window for mouse look.

Requirements, keys, configuration and the check command are in [docs/BUILD.md](docs/BUILD.md).

## Tested on

| Item | Value |
|---|---|
| CPU | AMD Ryzen 7 8840HX |
| Memory | 15.2 GB |
| GPU | NVIDIA GeForce RTX 5060 Laptop GPU (driver 32.0.16.1742); AMD Radeon 610M is also present |
| Display | 2560 x 1600, 150% scaling |
| OS | Windows 11 Home |
| Toolchain | Visual Studio Community 2026 (18.10), toolset v145, Windows SDK 10.0.26100.0 |

## Where to start reading

| Topic | Files |
|---|---|
| The causal rule | src/scene/Things.h, src/scene/Lantern.h, src/scene/Ledger.h |
| Collision and the walking body | src/scene/TriMesh.h, src/scene/Moments.h, src/scene/Player.h |
| The skinned traveller | src/render/SkinModel.h, src/render/ClipStates.h, src/render/FootIk.h, tools/skin/cook.py |
| Light and shadows | shaders/lighting.hlsli, src/render/ShadowMath.h, src/render/Lights.h |
| Route proof | tests/test\_route.cpp |
| The map tool (Python) | tools/dlmap.py, tools/map/island/ (the island as data and as a world), tools/map/town/ (the map file) |

## Documents

| Document | Contents |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | The game and the reasons behind it: story, principles, mechanics, the island, the four questions, guidance, art, scope and open problems |
| [docs/BUILD.md](docs/BUILD.md) | Requirements, build, keys, configuration, the one-command check, the map tool, making a piece of the harbour |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The code as built: one frame, modules, the town, the ledger, layers, light, collision and the clamber, the hand-made art pipeline, materials, skinned characters, the map tool |
| [docs/CONVENTIONS.md](docs/CONVENTIONS.md) | Coordinate system, matrices, colour, depth, layers, the numbers of the body, collision, naming |
| [CHANGELOG.md](CHANGELOG.md) | Milestone records and known issues |

## Role

Single developer: game design, level design, code, tests and documentation.

## License

No license has been chosen yet. Until then the repository has no LICENSE file, which means all rights reserved: the code may be read but not reused.
