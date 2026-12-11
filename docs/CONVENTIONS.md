# Conventions

Decided once, used everywhere. The code itself is described in [Architecture](ARCHITECTURE.md).

## Space and maths

| Item | Rule | Where |
|---|---|---|
| Units | metres; radians in code, degrees in the config (converted on load, marked `UNITS`) | `config/default.ini`, `Projection.h` |
| Coordinate system | **left-handed, +Y up, +X right, +Z forward** | DirectXMath `...LH` functions |
| Matrices | row vectors, `v' = v * M`; order `World * View * Projection` | `Models::DrawObjects` |
| HLSL matrices | `#pragma pack_matrix(row_major)` **and** `D3DCOMPILE_PACK_MATRIX_ROW_MAJOR`; `mul(v, M)`; **no transpose on the CPU** | `shaders/common.hlsli`, `ShaderCompiler.cpp` |
| Object transform | `Scale * RotationX(tilt) * RotationY(yaw) * Translation`; a shape is 1 m big before the scale | `scene/SceneData.h` |
| Rotation | `RotationY(+90°)` turns +Z into +X; `RotationX(+90°)` turns +Y into +Z | `Models::DrawObjects` |
| Right of a direction | right of a flat forward f is (f.z, 0, -f.x) | `Player::Update` |
| Normals | moved by the inverse transpose of the world matrix | `ObjectConstants.normalMatrix` |
| Winding | clockwise seen from outside is the front face (Direct3D default); outward normal `cross(v1 - v0, v2 - v0)` | `tests/test_mesh.cpp` |

## Rendering

| Item | Rule | Where |
|---|---|---|
| Feature level | 11_0 minimum, 11_1 when present | `Device` |
| Colour | all lighting in linear space; config colours are linear; the back buffer is written through an sRGB view of a flip-model swap chain | `Device::CreateBackBufferView` |
| Depth | `D32_FLOAT`, compare LESS, cleared to 1.0. Each depth texture is typeless with a depth view and a shader view, so passes can read it. Reverse-Z was not adopted: the scene is small; revisit if far objects flicker | `Device::BeginFrame` |
| Mesh vertex | position + normal, 24 bytes; with a UV 32 bytes (`TexturedVertex`); a skinned vertex 40 bytes; 32-bit indices | `MeshData.h`, `SkinModel.h` static_assert |
| Static batch | the island is baked into world-space vertices (64 bytes), one buffer per moment, plus one for still water | `StaticBatch.h`, `TownData::BakeLayer` |
| Moments | a bit mask on every polygon and object: **A = 1, B = 2, both = 3**; index 0 (A) or 1 (B) in code. Each moment is always drawn with its own theme; themes never mix | `scene/SceneData.h`, `[layer_a]`, `[layer_b]` |
| Ripple | during a switch each moment is drawn whole into its own float picture (`R16G16B16A16_FLOAT`) with its own depth; the ripple shader only chooses between them. The circle is measured in screen heights | `Models::DrawRipple` |
| Light | a lamp's colour times its strength (1 is the sun's light on a wall); falloff is inverse square times `saturate(1 - (d/r)^4)^2`; at most 32 lamps per moment | `lighting.hlsli`, `Lights.h` |
| Shadow map | 2048², an orthographic box of radius 60 m ahead of the camera, snapped to texels; 3 x 3 comparison taps, depth bias and normal offset | `ShadowMath.h` |
| Soft shoulder | exposure, then `SoftShoulder` (knee 0.78) bends colours above 1 toward 1 and keeps their hue, so the sRGB view never clips; applied in the last pass | `lighting.hlsli`, `post.hlsl` |
| Glow | `SceneObject::glow` adds albedo × glow: 0 ordinary, about 0.3 traces, about 1 lamps and the lantern | `models.hlsl` |
| Material codes | `checker`: 0 plain, 1 checker, 2 still water, 3 running water, 4 sea, 5 wet band, 6 foam, 7 halo. 2 to 6 are drawn in the water pass, where glow means opacity | `scene/SceneData.h` |
| Far plane | 300 m; the sea is sized by `town::kViewDistance`, which must not be smaller | `static_assert` in `TownSession.cpp` |
| Overlay | screen pixels, (0, 0) top left, +y down; sRGB colours with alpha; drawn last, no depth | `OverlayBatch.h` |

## Body and collision

| Item | Rule | Where |
|---|---|---|
| Body | three balls of radius 0.35 m at the feet, waist and eye (1.55 m); the camera orbits the head 4.0 m behind at 55 degrees, swung up and widened when a wall pulls it in (`[camera]`, `scene/FollowCamera.h`), or is the eye with `[player] third_person = false` | `scene/Player.h` |
| Feel | walk, sprint, jump, gravity, coyote time and the clamber are set in `[player]`; the code defaults are at the top of `Player.h`; the furthest jump is measured by `tests/test_player.cpp` and held by `tests/reach.h` | `config/default.ini` |
| Steps | a frame is cut into moves shorter than 0.7 of the radius, and a frame over 0.1 s counts as 0.1 s, so nothing is passed through | `Player::Update` |
| Standing | ground whose push points up by at least 0.6 (about 53°) is stood on; steeper is a slide | `Player::kGroundFacing` |
| Stairs | a step up to 0.45 m is walked; a stair is stood on as the ramp under its noses | `[player] step_height` |
| Solids | a solid exists only in its moment; during a ripple the opening moment counts | `scene/Moments.h` |
| Switch guard | a switch that would put the body inside a solid or under water is refused, never pushed through | `scene/LayerGuard.h` |
| Water | never solid; feet under it sink the body briefly, then return it | `TownData::Submerged` |
| Return | a fall, water or R returns to the last place the body stood still, standing in both moments | `TownSession::ReturnFromFall` |

## Code and data

| Item | Rule | Where |
|---|---|---|
| Naming | types and functions `PascalCase`, variables `camelCase`, members `m_`, constants `kPascalCase`, `enum class` | `.clang-format` |
| windows.h | it defines `min`, `max`, `near` and `far` as macros: define `NOMINMAX` before the first include, prefer `std::clamp`, never name a variable `near` or `far` | `GpuTimer.h`, `Projection.h` |
| Map numbers | places, heights, ways and the positions of the questions are data in `tools/map/island/` (`ways.py`, `spec.py`, `finds.py`); generators and checks read them and hold none of their own | `tools/map/island/` |
| Files | UTF-8 without BOM, LF line ends | `.gitattributes`, `.editorconfig` |
| Voice | documents, comments, docstrings and commit messages are a neutral record in the third person: they name who acts (the player, the traveller, the body, the author, the game) and never address the reader in the second person nor speak in the first person plural; the words a person of the island says in the game are speech and keep their own voice | every text file |

## Hand-made art

| Item | Rule | Where |
|---|---|---|
| Axes | metres, Blender's Z up; the cooker turns the file's (x, y, z) into the island's (x, -z, y) and turns each triangle's order, as the swap is a mirror | `town/art.py` |
| Kit | a grid of 0.25 m, storeys of about 3.0 m (the plan's eave over its storeys), walls 0.4 m, bevels of 3 to 8 cm with weighted normals, the pivot at the foot of the front face | `art/harbour/kit.py` |
| Moments | each object carries `moment` = `A`, `B` or `AB` (a collection of that name, and the node's glTF extras) | `tools/art/export.py` |
| Collision | none in the art: the plan's solids of what a piece replaces are the colliders; `COL_*` boxes only for a piece whose shape leaves the plan's | `spec.ART` |
| Sides | one side for a closed mesh; both (glTF doubleSided) for a sheet: cloth, an awning, the underside of an eave | `tools/art/export.py` |
| Colour | each material carries `albedo` (sRGB) in its extras; its role (plaster, roof, stone, shutter, trim, wood, iron, cloth, foliage, glass, lit) is the start of its name | `art/harbour/kit.py` |
| Occlusion | only the materials of `kit.MAPPED` (walls, eave undersides, steps, doors) take the map; small boxes are finer than its pixels | `kit.MAPPED` |
| Judged as the game shows it | a material is one colour (`kit.flat`), shown unlit in Blender; the game fits it to the palette of each moment (`tools/map/town/materials.py` `fit`) and lights it, so a piece is judged only in the game's picture: `harbour.ps1 -Only NAME -Shots` bakes it and shoots its views (`spec.ART` `views`) in A and B (DESIGN 6.9) | `tools/shots.py` |
