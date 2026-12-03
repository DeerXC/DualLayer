# DualLayer

日本語：小さな港の島の「過去」（大嵐の前夜、祭りの最後の夕暮れ）と「現在」（その12年後、雨の廃墟）を切り替えて探索する、戦闘のない 3D 探索パズル。現在には答えが残り、過去はまだ変えられます。現在で日記や刻み跡や朽ちた支柱を読み、あの夜に何が起きたかを理解し、過去で一つだけ行動する。過去で行ったことは12年後の姿として現在に現れ、その逆は起きません。鍵も扉もなく、最初の1分ですべての行動が可能で、足りないのは知識だけです。C++20 と Direct3D 11 で、ゲームエンジンを使わずに制作しています。

DualLayer is a 3D exploration puzzle without combat, set on one small harbour island at two moments: A, the last calm evening before a great storm, and B, the same island twelve years later, a ruin in the rain. The present holds the answers; the past can still be changed. The player reads the present (a diary, a carving, a rotted prop), understands what went wrong on that evening, and acts once in the past. What is done in the past is what twelve years make of it in the present; nothing done in the present changes the past. There are no keys and no locked doors: every act can be done in the first minute, and only knowledge is missing. It is written in C++20 and Direct3D 11 without a game engine.

**Status:** playable prototype (milestone m2-layers, in progress). The design was rebuilt on 2026-12-03 around a smaller island and four questions ([docs/DESIGN.md](docs/DESIGN.md)); it is on paper. The game still loads the walled town of the earlier design with its first puzzle (the sea gate) until the first slice of the island replaces it. Known issues are listed in [CHANGELOG.md](CHANGELOG.md).

**Demo video:** not yet published.

## Highlights

- **One rule, two worlds.** The only mechanic is switching between A and B. What is done in A changes what is found in B; the reverse never happens. B is computed from A by a short table of what twelve years do (growth, rot, rust, a prop that fails).
- **A knowledge lock.** The island is open from the start. Each of four questions (why the boat sank, why the stair was blocked, why the bell was silent, why the lighthouse was dark) is answered by reading the present and acting once in the past.
- **Own engine code.** Rendering, collision, the walking body, shadows, point lights, the map and device-loss recovery are written for this project on Direct3D 11 and DirectXMath. No game engine and no other third-party library.
- **Hand-painted light.** The sun of A and the moon of B cast shadows. Lamps are point lights. Hard sun tones, cool shadows, drifting cloud shadows and light shafts give a painted look; one key shows the plain light for comparison. Ink lines (found from the depth buffer) and, in the present, a fine rain are full-screen passes over the picture.
- **A map tool with one entry.** python tools/dlmap.py holds the plan of the map and its puzzles as data to automatic checks, draws any place in both moments, writes the map file of the game and starts the game on it. The file is read back by the same rules as the game's parser.
- **Tests without a GPU.** Twenty-three logic tests run without a window, on Windows with MSVC and on any system with g++ or clang++ (python tools/run\_tests.py). The shader maths is plain C++-compatible HLSL, so the tests run it on the CPU. A route solver plays the main path step by step and reports any way round a puzzle. One command (tools/check.ps1) runs the tests, a full Debug and Release build, a short play of the game and a repository check.

## Build and run

- Build the map once (Python 3 with NumPy, Pillow and Matplotlib; about 2 minutes): python tools/dlmap.py build.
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
| Light and shadows | shaders/lighting.hlsli, src/render/ShadowMath.h, src/render/Lights.h |
| Route proof | tests/test\_route.cpp |
| The map tool (Python) | tools/dlmap.py, tools/map/town\_export.py (the map file) |

## Documents

| Document | Contents |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | How the work is done (start here, section 0), the game and the reasons behind it: story, principles, the switch, the causal rule, the knowledge lock, the four questions, the finale, art, the island, guidance, limits and proof |
| [docs/BUILD.md](docs/BUILD.md) | Requirements, build, keys, configuration, the one-command check, the map tool |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The code as built: one frame, modules, the town, the ledger, layers, light, collision, the map tool |
| [docs/CONVENTIONS.md](docs/CONVENTIONS.md) | Coordinate system, matrices, colour, depth, layers, naming |
| [CHANGELOG.md](CHANGELOG.md) | Milestone records and known issues |

## Role

Single developer: game design, level design, code, tests and documentation.

## License

No license has been chosen yet. Until then the repository has no LICENSE file, which means all rights reserved: the code may be read but not reused.
