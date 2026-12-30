# Conventions

Rules that hold in every file.
The code itself is described in [Architecture](ARCHITECTURE.md).

## Space and maths

| Item | Rule | Where |
|---|---|---|
| Units | metres; radians in code, degrees in the config (converted on load, marked `UNITS`) | `config/default.ini`, `Projection.h` |
| Coordinate system | left-handed, +Y up, +X right, +Z forward | DirectXMath `...LH` functions |
| Matrices | row vectors, `v' = v * M`; order `World * View * Projection` | `Models::DrawObjects` |
| HLSL matrices | `#pragma pack_matrix(row_major)` and `D3DCOMPILE_PACK_MATRIX_ROW_MAJOR` both; `mul(v, M)`; the CPU uploads matrices untransposed | `shaders/common.hlsli`, `ShaderCompiler.cpp` |
| Object transform | `Scale * RotationX(tilt) * RotationY(yaw) * Translation`; a shape is 1 m big before the scale | `scene/SceneData.h` |
| Rotation | `RotationY(+90°)` turns +Z into +X; `RotationX(+90°)` turns +Y into +Z | `Models::DrawObjects` |
| Right of a direction | right of a flat forward f is (f.z, 0, -f.x) | `Player::Update` |
| Normals | moved by the inverse transpose of the world matrix | `ObjectConstants.normalMatrix` |
| Winding | clockwise seen from outside is the front face (Direct3D default); outward normal `cross(v1 - v0, v2 - v0)` | `tests/test_mesh.cpp` |

## Rendering

| Item | Rule | Where |
|---|---|---|
| Feature level | 11_0 minimum, 11_1 when present | `Device` |
| Colour | all lighting in linear space; the colours of the `[light.*]` sets are written sRGB and turned linear when read (`ReadLightingSet`), other config colours are linear; the back buffer is written through an sRGB view of a flip-model swap chain | `Device::CreateBackBufferView` |
| Depth | `D32_FLOAT`, compare LESS, cleared to 1.0, multisampled with its picture. Each depth texture is typeless with a depth view and a shader view, so passes can read it (at one sample: the nearest, `PSNearestDepth`). Rejected: reverse-Z, because the scene ends at 300 m | `Models::MakePicture`, `Models::Draw` |
| Mesh vertex | position + normal, 24 bytes; with a UV 32 bytes (`TexturedVertex`); a skinned vertex 56 bytes (a tangent and its sign after the normal); 32-bit indices | `MeshData.h`, `SkinModel.h` static_assert |
| Static batch | the island is baked into world-space vertices (80 bytes: the colour and glow before the storm and after it), one base buffer for all four prop states, one small buffer for the props of each prop state; the same triangles again by place alone (20 bytes) for the passes of depth | `StaticBatch.h`, `ModelsTown.cpp`, `TownData::Bake` |
| Plants | a prototype in metres with its foot at the origin (`PlantVertex`, 64 bytes, 40 in the town file) and a row for each plant (`PlantInstance`, 72 bytes), turned about Y as `XMMatrixRotationY` | `render/Plants.h`, `shaders/plants.hlsli` |
| Grass | a row for each tuft (`GrassTuft`, 28 bytes), its foot in the world; directions in the plan are turns from +x toward +z; the blades are made from `SV_VertexID` (blade = id / 7, corner = id % 7) | `render/Grass.h`, `shaders/grassblade.hlsli` |
| Prop states | four bits on every object and on each polygon, art mesh, plant, box, lamp and way of the town file: evening 1, storm night 2, noon 4, festival night 8, all 15; what has fewer is listed in [Architecture](ARCHITECTURE.md), One island. A polygon may have 16 or 32 in the place of 2: the storm night of a mended or of a broken aerial only (`IsPolygonMask`). A picture shows one state in one set of light, a `Scenery`; a moment of a `Day` becomes one only by `SceneryOf` | `scene/SceneData.h`, `scene/Scenery.h` |
| Ripple | during a switch each scenery is drawn into its own float picture (`R16G16B16A16_FLOAT`) with its own depth, shaded only on its own side of the circle (a mask in the depth); the ripple shader only chooses between them. The circle is measured in screen heights | `Models::DrawRipple` |
| Light | a lamp's colour times its strength (1 is the sun's light on a wall); falloff is `1 / (d^2 + 6)` times `saturate(1 - (d/r)^4)^2` and a gain (`LampAttenuation`); at most 64 lamps in a picture, the torch before the others | `lighting.hlsli`, `Lights.h` |
| Shadow map | two slices of 2048², orthographic boxes of radius 60 m and 20 m ahead of the camera, snapped to texels; a tent of 5 x 5 texels in 3 x 3 comparison samples, depth bias, normal offset and a slope bias in the raster | `ShadowMath.h`, `[lighting] shadow_radius`, `shadow_near` (`LightingSettings.h`) |
| Soft shoulder | exposure, then `SoftShoulder` (`[lighting] knee`) bends colours above 1 toward 1 and keeps their hue, so the sRGB view never clips; applied in the last pass | `lighting.hlsli`, `post.hlsl` |
| Glow | `SceneObject::glow` adds albedo × glow: 0 ordinary, about 1 lamps | `models.hlsl` |
| Material codes | `checker`: -1 the ground (its colour from the map of its kinds), 0 plain (a painted surface adds the number of its kind in sixteenths, `PaintCode`), 1 the glass of a window (0.6 to 1.4 by the height in the window, `GlassCode`; its shine strength is its draw, `WindowDraw`), 2 the glass of a lamp, 3 dry stone, 4 the sea (drawn after everything solid; glow means opacity), 7 a halo, 8 a halo that also dims what is behind it, 9 clear panes (its shine strength is how high the doors in them are). 5 and 6 are free | `scene/SceneData.h` |
| Far plane | 300 m; the sea is sized by `town::kViewDistance`, which must not be smaller | `kFarPlane` in `render/Planes.h`, `static_assert` in `TownSession.cpp` |
| Overlay | screen pixels, (0, 0) top left, +y down; sRGB colours with alpha; a picture's (0, 0) is its top left; drawn last, no depth | `OverlayBatch.h` |

## Body and collision

| Item | Rule | Where |
|---|---|---|
| Body | three balls of radius 0.35 m at the feet, waist and eye (1.55 m); the camera follows behind (`[camera]`, `scene/FollowCamera.h`), or is the eye with `[player] third_person = false` | `scene/Player.h` |
| Feel | walk, stroll, sprint and gravity are set in `[player]`; the code defaults are at the top of `Player.h` | `config/default.ini` |
| Steps | a frame is cut into moves shorter than 0.7 of the radius, and a frame over 0.1 s counts as 0.1 s for the whole game, so nothing is passed through, a thing pushed along included | `Player::Update`, `TownSession::NextFrameSeconds` |
| Standing | ground whose push points up by at least 0.6 (about 53°) is stood on; steeper is a slide, and so is a tiled roof | `Player::kGroundFacing`, `Player::SlideOnTiles` |
| Stairs | a step up to 0.45 m is walked; a stair is stood on as the ramp under its noses | `[player] step_height` |
| Solids | the island is one solid in all four prop states; a solid prop and a box of a thing exist only in their states, and during a ripple the state it goes to counts | `scene/Moments.h` |
| Water | never solid; feet under it sink the body briefly, then return it | `TownData::Submerged` |
| Return | a fall, water or R returns to the last place on a way where the body stood still, standing in all four prop states | `TownSession::ReturnFromFall` |

## Code and data

| Item | Rule | Where |
|---|---|---|
| Naming | types and functions `PascalCase`, variables `camelCase`, members `m_`, constants `kPascalCase`, `enum class` | `.clang-format` |
| windows.h | it defines `min`, `max`, `near` and `far` as macros: define `NOMINMAX` before the first include, prefer `std::clamp`, never name a variable `near` or `far` | `GpuTimer.h`, `Projection.h` |
| Map numbers | the ground, places, heights, ways and the places of the finds are data in `tools/map/island/` (`land.py`, `ways.py`, `spec.py`, `finds.py`); generators and checks read them and hold none of their own | `tools/map/island/` |
| One place | each fact, number and shape has one place, and what nothing reads is removed with its data, tests and words; `dlmap lint` holds the map tool to it | `tools/map/lint.py` |
| Files | UTF-8 without BOM, LF line ends | `.gitattributes`, `.editorconfig` |
| Third party | the files under `third_party/` keep their own text (encoding, line length, style); only their line ends are LF, and `SOURCE.txt` says where each came from and what was changed | `third_party/*/SOURCE.txt` |
| Voice | documents, comments, docstrings and commit messages are a neutral record in the third person: they name who acts (the player, Nagi, the body, the author, the game) and never address the reader in the second person nor speak in the first person plural; the words a person of the island says in the game are speech and keep their own voice | every text file |

## Hand-made art

| Item | Rule | Where |
|---|---|---|
| Axes | metres, Blender's Z up; the cooker turns the file's (x, y, z) into the island's (x, -z, y), a rotation; the swap of y and z into the game's axes is a mirror, so each triangle's order is reversed there | `tools/map/town/art.py` TURN, `tools/map/town/__init__.py` |
| Kit | a grid of 0.25 m, storeys of about 3.0 m (the plan's eave over its storeys), walls 0.4 m, bevels of 3 to 8 cm with weighted normals, the pivot at the foot of the front face | `art/harbour/kit.py` |
| Moments | the made buildings have one state: the cooker writes each node for all four prop states, so what changes with the storm is a thing or a prop of the map tool | `tools/art/export.py`, `tools/map/town/art.py` |
| Collision | none in the art: the plan's solids of what a piece replaces are the colliders | `spec.ART` |
| Sides | one side for a closed mesh; both (glTF doubleSided) for a sheet: cloth, an awning, the underside of an eave | `tools/art/export.py` |
| Colour | each material carries `albedo` (sRGB) in its extras; its role (plaster, roof, stone, shutter, trim, wood, iron, cloth, foliage, flower, glass, lit, and grass and rock for an area's own ground) follows from the start of its name (`ROLE_OF`) | `tools/map/town/art.py` |
| Occlusion | only the materials of `kit.MAPPED` (walls, eave undersides, steps, doors, rubble, terrace, boards) take the map; small boxes are finer than its pixels | `art/harbour/kit.py` |
| Judged as the game shows it | one unlit colour (`kit.flat`), fitted by `materials.py` `fit` (DESIGN 6.2) | `tools/shots.py` |
