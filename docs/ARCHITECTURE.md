# Architecture

The code as built: one program that loads the island as data and walks a body through it in two moments. The design is in [Design](DESIGN.md), the rules of the code (units, coordinates, colour, depth) in [Conventions](CONVENTIONS.md).

## Repository layout

| Path | Contents |
|---|---|
| `src/` | the game: `core`, `scene`, `render`, `app`, `main.cpp` |
| `shaders/` | HLSL, compiled at start |
| `config/` | `default.ini`, every tunable value |
| `data/` | `town.dlt`, the island as data, written by the map tool (not in git); `text_ja.tsv`, the Japanese lines; `test/`, the skinned test figure and its materials |
| `tests/` | the logic tests, one program per file |
| `tools/` | `dlmap.py` and `map/` (the map tool), `skin/` (the character and clip cookers), `art/` (the Blender scripts of the hand-made art), `font/`, `check.ps1`, `run_tests.py`, `affected_tests.py`, `harbour.ps1`, `blender.ps1`, `same.py`, `perf.ps1` |
| `art/` | the sources of the hand-made art, written by script |
| `third_party/` | `shinonome`, the 12-dot Japanese font the overlay's glyphs are baked from |

## One frame

```text
WinMain > RunApp
  once:  log, config, window, TownData::Load, Gpu::Init, TownSession (the solid of both moments, the body at the spawn)
  frame: TownSession::Run
         1. pump messages; recover a lost device; F5 reloads the config; resize
         2. mouse and keys
         3. SwitchMoment     Tab, through the LayerGuard (refused into something solid, or with the lantern left behind)
         4. MoveBody         Player::Update against the solid of the moment and the lantern's circle; E; falls and water
         5. UpdateGuidance   the embers' goal; what the map has seen
         6. BuildDrawTable   the things, the lantern, the traveller (skinned), the lamps
         7. Render           shadow map, the picture of one moment or the ripple between two, halos, rain (all into
                             the float picture), bloom and the grade onto the screen, overlay
  end:   Gpu::Shutdown (the debug layer reports leaks)
```

What is drawn and what is solid come from the same data in the same frame, so they cannot disagree.

## Modules

```text
main
 +- app      the game loop, the only reader of the keyboard          > render, scene, core
 +- render   the only code that talks to Direct3D                     > core, scene (data only)
 +- scene    world, body, rules; no Windows, no Direct3D              > standard library
 +- core     log, assert, config, window                              > standard library, Windows
```

A dependency only points down. Everything in `scene` and the pure parts of `render` (maths, settings) are tested without a window.

| Module | Job |
|---|---|
| `app/TownSession` | the frame loop, in steps of about 20 lines |
| `app/Gpu` | every GPU object, made and lost together |
| `scene/Town.h` | reads `data/town.dlt`; bakes the drawn polygons; builds the solid of each moment |
| `scene/TriMesh.h`, `TriMath.h` | triangles in a 4 m grid; pushing a ball out of them |
| `scene/Moments.h` | the solid of both moments combined with the lantern's circle |
| `scene/Player.h` | the walking body: three paces (walk, jog, sprint), jump, step up, clamber, grip, landing |
| `scene/Shove.h` | the hands on a thing pushed or pulled along the ground |
| `scene/Lamps.h` | the lamps of the town and the lantern as the renderer wants them; their halos |
| `scene/Things.h` | the causal rule: things opened, pushed, taken or given in A, with their trace in B; marks read; a thing there only after another is opened or while a big thing stands in B |
| `scene/Lantern.h` | the circle of A that the lantern keeps in B |
| `scene/Carry.h` | big things carried in both hands and put on slots; what stands on a slot in B, by the ledger (a seed that grew: its tree) |
| `scene/Ledger.h` | what twelve years do, as a table and one function |
| `scene/Notebook.h` | the pages of the questions and the lines read |
| `scene/Guidance.h`, `Flame.h` | the embers and H |
| `scene/LayerGuard.h`, `Prompts.h` | refusing a switch; the one key prompt |
| `scene/Words.h`, `core/Text.h` | the fixed words of the screen; every line said in Japanese from `data/text_ja.tsv` at draw time |
| `render/Models`, `Models*.cpp`, `StateGuard` | the draw passes: one class, one file per pass (`ModelsInternal.h` lists them); every state they change is put back by `StateGuard` |
| `render/Material`, `TextureCache`, `TextureKey.h` | a material (base colour texture and factor, cutout, two sides) read from an ini section; colour textures read once each |
| `render/Lights.h`, `ShadowMath.h` | choosing 32 lamps a frame; the shadow box |
| `render/Grade.h`, `BloomSettings.h` | the numbers of the last pass (exposure, shoulder, the style of each moment) and of the bloom |
| `render/SkinModel`, `SkinClip`, `ClipStates`, `FootIk` | a cooked character: its pose on the CPU, its clips and the speed blend, the states over them (ground, air, landing, clamber), the feet set on the ground |
| `render/Overlay`, `Hud.h`, `MapView.h` | everything drawn over the picture: prompt, notebook, map |
| `render/Font5x7.h`, `Font12.h`, `Glyphs12.h` | the two faces of the overlay: English capitals, and the 12-dot Japanese whose glyphs `tools/font/bake.py` bakes from `third_party/shinonome` |

## The two moments

Every polygon carries a moment mask (A = 1, B = 2, both = 3). `TownData::BakeLayer` bakes one static vertex buffer per moment; `TownData::BuildMesh` builds one collision mesh per moment.

**Squares of the batch.** The batch's triangles are sorted into squares of the ground (`SortIntoCells`, `[render] batch_cell`, 16 m), each with its range of indices and its box. A pass draws only the squares it can see (`render/Culling.h`): the camera's six planes, the shadow box's four sides (its raster does not clip depth), the lantern's sphere for the A drawn inside it in B. The picture draws them nearest first, so the depth test skips most hidden pixels; squares that follow each other in the buffer are one call. `test_town` proves on the real town that no triangle of a culled square can be seen from the views of `tools/perf.ps1`.

**The lantern's circle.** Set down in A, the lantern keeps a sphere of A (3.5 m) in B. For collision, `Moments::PushOut` in B uses a triangle of A when its nearest point lies inside the sphere and a triangle of B when outside. For drawing, B is drawn without the inside of the sphere, then A inside it (`LanternClip` in `shaders/models.hlsl`).

**The switch.** `LayerRipple` times it. During a ripple both moments are drawn into two off-screen pictures with their own depth, and one full-screen triangle (`shaders/ripple.hlsl`) picks each pixel from one or the other and draws the glowing ring.

**The things.** A thing from the town file has a verb (open, push, take, give, read), its moments and its boxes in each state. E at a thing in A changes it in A and B together; in B only marks are read. An opening that would close on the body is refused.

**Big things and slots.** The town file (version 9) lists slots (a place, a turn, its facts: soil, sun, roof, wall, sea; whether it spans a gap) and big things (stuff, size, home slot). `Carry` keeps which slot each big thing is on; a thing in B is what `ledger::Age` makes of its stuff on that slot's facts. Its boxes are a second group of extra solids in `Moments`, so they never overwrite those of the things. A rotted plank across a gap leaves two stubs at its ends, not a stain in the air.

## Collision and the walking body

`TriMesh::PushOut` moves a ball out of the triangles near it. Each grid cell stores the bounding box of its triangles in one row, so most triangles are rejected before the exact test; the answers are bit-for-bit those of a full search (`tests/test_trimesh.cpp`).

`Player` is three balls (feet, waist, eye). A frame is cut into steps shorter than the radius so nothing is jumped through. Each step: accelerate toward the keys, apply gravity (stronger falling), jump, move, push out. The push removes the speed that goes into what was hit, so a floor ends a fall and a steep slope turns it into a slide. A probe under the feet decides standing (up to about 53 degrees).

- **Step up** (`StepUp`): walking into a riser up to 0.45 m lifts the body onto the floor beyond it. The solid body rises in one step; the view eases after it in 0.07 s, so a stair looks like a ramp.
- **Clamber** (`TryClamber`): when a step up fails, look for a level top up to 2.0 m along the walk, check the body can pass over the edge, then carry it up in 0.6 s (`tests/test_clamber.cpp`).
- **Forgiveness:** coyote time and a jump buffer.

## Light

The model shader lights a surface with sky light, the sun or moon with its shadow, a highlight, its own glow and the lamps, then fog; the grade and the soft shoulder come in the last pass (below). The maths is in `shaders/lighting.hlsli`, written in the subset of HLSL that is also C++, so `tests/test_lighting.cpp` and `test_style.cpp` run it on the CPU.

- **Shadow:** one 2048² depth texture from the light, an orthographic box that follows the camera snapped to the texel grid so shadows do not crawl.
- **Lamps:** `SelectLamps` picks the 32 nearest that matter each frame, with flicker.
- **Style:** hard sun tones, cool fill, cloud shadows, rim, haze and a colour grade per moment; L cycles debug views.

## Passes over the picture

The depth buffers have a depth view and a shader view, so full-screen passes can read depth without a copy.

- **Reflections** (`shaders/reflect.hlsli`, `MarchReflection` in `models.hlsl`): before the water, `Models::CopyForReflection` copies the picture and its depth (the water cannot read the target it draws into, nor the depth that tests it); each pixel of lying water walks its reflected ray through the copy in 24 growing steps, halves the last one five times, and adds the colour found to the water's own before the grade (the copy is of the float picture), so both are graded once. A miss keeps the sky. Timed as `water` in the title bar.

- **Glow on the water** (`WaterGlow` in `shaders/models.hlsl`; `GlintPath`, `GlintSpark`, `LampStreak`, `WaterLightDirection` in `shaders/reflect.hlsli`; `[lighting] glint_a`, `glint_b`, `water_lamps_a`, `water_lamps_b`, `water_moon`, `glint_spread`, sent as `waterGlow` of cbuffer Frame; DESIGN 6.6): the waves of the normal are only the long ones, and the water is also covered in ripples far smaller than a pixel, each a little mirror. `GlintPath` is how likely a ripple here is tilted so that it sends the sun (the moon) to the eye: the half vector against the wavy normal, exp(-tan^2 / spread), Beckmann's slope distribution without its normalisation (`glint_spread` is the slope variance, times the chop of the moment). A cell of the surface flashes while its hashed number is under that likelihood times a slow breath (`GlintSpark`), so about that share of cells flash; the cells drift with the chop and double in size where a pixel covers more than one, like the smaller mips of a texture, so a far spark stays about a pixel instead of flickering. A soft sheen of 12 % lies under the sparks so the path reads from far away; a spark is three times the light of the sun or the moon (`GLINT_BRIGHT`), so the bloom turns the path into a flare without a pass of its own. Lying water also loops over the lit lamps (`LampStreak`): a lamp's image is drawn out up and down, narrow across (0.035 rad) and long along (0.1 of the sine of the height, times 0.4 + chop), because a wave seen from a low eye swings the reflected ray up and down far more than sideways; a lamp more than four times its range away is skipped. The moon of B stands 53 degrees up, so its true path is at the viewer's feet: `water_moon` turns the light down to a sine of 0.15 for the water only, on the same bearing; the sky keeps its moon. The plain view (L) keeps the glitter where the light really is, with no streaks and no lowered moon. Under cloud there is no glitter (`RainGlint`). The streaks do not know walls: a lamp behind a wall within its reach still streaks the water. Measured at the first view: `water` 0.29 ms to 0.34 ms in B with the brightest variant, unchanged in A.

- **Ink lines** (`shaders/lines.hlsl`; off since 2026-12-10, `[lines] amount = 0`, DESIGN 6.10): an outline where a pixel stands in front of its neighbours by more than a plane explains; an inner edge where faces turn by about 30 degrees.
- **Sky** (`shaders/sky.hlsli`, read by `PSSky`): painted clouds on a plane 900 m up, lit by reading the noise again toward the light; low banks from 3D value noise read on the direction round the horizon (no seam), squashed upright and lit by reading the density again toward the light; stars from a hashed grid of cells on the ray, a falling star per hashed period and the Milky Way as a band along a great circle (B only). `SkyContent` in `models.hlsl` puts it together for the sky and for the sea, which reads it along the reflected ray. Pure functions, run as C++ by `test_style.cpp`.
- **Rain** (`shaders/rain_drops.hlsl`, `rain.hlsl`, B only): instanced quads made from vertex ids, fixed in the world; a second pass adds rings, rills and shelter read from the moon's shadow map.
- **The last pass** (`shaders/post.hlsl`, `render/ModelsPost.cpp`, `render/Grade.h`, DESIGN 6.10): every pass above draws into one float picture (`R16G16B16A16_FLOAT`, the two pictures of the ripple too) with its light as it is, a lamp several times 1; nothing is graded on the way. Alpha holds the moment whose grade a pixel takes (`gradeMoment` of cbuffer Frame: 0 A, 1 B), kept by every blended pass (the water, halos, lines and rain leave alpha alone), because the lantern's circle draws A inside B and the ripple shows both. One full-screen triangle then grades each pixel onto the screen: the exposure, the style's contrast, split tone, saturation, highlight-to-grey and vignette (`StyleGrade`), the soft shoulder, and an ordered dither against bands on eight bits; at the ripple's soft edge the two grades are mixed by alpha. Why: in eight bits a lamp and a sunlit wall are both near 1, so a bloom could not tell them apart, and the halos, reflections and rain were added to an already graded picture. Cost: twice the bytes of an eight-bit picture (about 11 MB at 1600 x 900) and one pass, timed as `post`. The halos changed with it: added before the shoulder they keep their hue (warmer orange in B, paler in A) instead of clipping toward yellow-white.
- **Bloom** (`PSBloomPrefilter`, `PSBloomDown`, `PSBloomUp` in `shaders/post.hlsl`, `Models::DrawBloom`, `render/BloomSettings.h`, `[bloom]`, DESIGN 6.10): before the grade, the float picture times the exposure is cut at a threshold of luminance with a soft quadratic start (`knee`) into half its size; the threshold is the moment's (`threshold_a`, `threshold_b`, chosen by the picture's alpha), because A is a bright picture and B a dark one, and it is luminance, not the brightest channel, so the peach sky of A, high in red alone, does not glow all over. The four taps of that first step are averaged with weights 1 / (1 + luminance) (Karis) so a lamp one texel wide does not flicker. Four more steps halve it (the dual filter of Kawase: the middle and four diagonal taps of the bilinear sampler), then each level is brought back up as a tent of eight taps and added to the one above times `radius`; the half level ends as the sum of all five, divided in the grade by 1 + r + ... + r^4 so the strength does not change with the radius. The grade adds `strength` of it, pulled by `tint` toward the hue of the moment's light (the sun of A, the moon of B, at a luminance of 1). Levels in `R11G11B10_FLOAT` (no alpha, no sign: 32 bits a texel), 800 x 450 down to 50 x 29 at 1600 x 900, about 2 MB. Off in the plain view (L). Measured with the default numbers: `post` 0.06 ms (bloom and grade).
- **Halos** (`HaloPS` in `shaders/models.hlsl`, `HaloScatter` in `shaders/lighting.hlsli`, `Models::DrawHalos`, `town::AddHalos`, `[lighting] halo_a`, `halo_b`, `halo_core`, DESIGN 6.7): after the water, a sphere round each of the 36 nearest lit lamps, only its back faces, so each pixel of it is drawn once whether the eye is outside or inside. The pass binds the picture without its depth buffer and reads that depth at t4: the depth cannot be read while it is bound for writing, and no depth test is needed, because the shader ends the glow at the first surface itself. For the ray of a pixel it sums the light the air scatters from the lamp, 1 / (core^2 + r^2), from the eye to the surface; the sum has a closed form (an arctangent), scaled so a ray straight through the lamp with nothing behind it gives 1, and the core is added to the distance so the lamp's own glass does not hide its heart. A post or a body in front of a lamp ends the sum before it reaches the lamp, so the glow is never drawn over it; the glow fades to 0 at the sphere's rim. The lantern's flicker (`kLanternFlicker` at `kLanternFlickerRate`, `scene/LanternModel.h`) moves its glass, its light and its halo together.
- **GPU time** (`render/GpuTimer.h`): timestamp queries in a ring of four frames, never waited on; shown in the title bar.

## Materials

A model drawn with a material is a textured shape (`TexturedVertex`: place, normal, uv; 32 bytes, its own layout and `VSTextured`), its material and its place (`MaterialModel`). The fields of a material are those of glTF, so the cooker of the characters can copy them.

- **Colour textures** (`render/TextureCache`): read through WIC once per file (the key folds slashes and case, as Windows does), uploaded as `R8G8B8A8_UNORM_SRGB` with a full chain of mips made by `GenerateMips`, which on an sRGB texture averages in linear light. Sampled wrapped and anisotropic (t6, s3). A material without a texture samples a white texel.
- **The pass** (`ModelsMaterials.cpp`): after the objects, material by material: its raster (culling off when two-sided), its cbuffer (b4: factor, cutoff, the face's sphere) and its texture are set once, then its models are drawn. `PSTextured` multiplies the colour by the texture, clips a cutout texel below the cutoff, turns the normal of a back face round, and shades as `PSMain`. In the shadow pass an opaque material draws depth only; a cutout one runs `PSCutoutShadow`, so a leaf casts the shadow of the leaf. A material's `shading` (town, character, face) picks the pixel shader of the picture: town is `PSTextured`, the other two `PSCharacter` (Skinned characters).
- **Test:** `--material-test` places a checker cube and a cut-out leaf in front of the start (`data/test/materials.ini`, textures from `tools/test_textures.py`); without it nothing is drawn with a material, and `tools/same.py frame` proves the town unchanged.

## Skinned characters

The game reads no glTF. A character (.vrm from VRoid, or .glb) is cooked offline by `tools/skin/cook.py` into the game's own file (`.dls`) and its colour textures; the format is written down in the cooker's header, and `render/SkinModel` reads it.

- **The cook:** every skinned mesh, skin, material and embedded image; the joints of all skins in one list, parents first, the nodes between them folded into each joint's place in its parent (`localBind`); glTF's inverse bind matrices. One mirror turns glTF (right-handed) into the game's space (left-handed): x for VRM 1.0 and plain glTF (the figure faces +Z, the game's forward), z for VRM 0.x (it faces -Z); the mirror reverses the corners of each triangle, so the second and third are swapped to stay clockwise in front. Four weights a vertex, as bytes that sum to exactly 255. A figure outside 0.2 .. 3 m tall is refused (`--scale`). Every material is a character's; one whose name has a word starting with `Face` or `Eye` (VRoid's names) is the face, and the file carries the face's sphere: the middle of the box round its vertices at rest and the joint that carries most of their weight. Morph targets, MToon and spring bones are not read yet.
- **The pose on the CPU** (`render/SkinModel.h`, row vectors as DirectXMath): `global(j) = turn(j) * localBind(j) * global(parent)`, `skin(j) = inverseBind(j) * global(j)`; at rest every skin matrix is the identity. All joints of the model are kept (up to 256); a pose turns the ones it names, the rest stay at rest. A joint's own axes are not the model's (VRoid's hips lean, its thumbs are rolled), so a turn meant round a model axis is first said in the joint's axes by the turning rows of its inverseBind (`TurnInModelSpace`). The base pose (`RelaxedPose`, for a character without clips): each upper arm turned 70 degrees from its T-pose line toward model -Y round the cross product of the two, each forearm bent 12 degrees toward the front; the bone's line comes from the rest places of two joints, so neither the side nor the joint's axes need be known. `JointPlace` gives where a joint is in a pose (its rest place times its skin matrix).
- **The pass** (`ModelsSkinned.cpp`): after the material models, in the picture and in the shadow pass. A model's joint palette goes into cbuffer Joints (b5: 256 `row_major float3x4`, 12 KB) and its world matrix into cbuffer Object, then each part is drawn with its material through the same `BindMaterial` as the material models, so a cutout part casts the shadow of its cut. `VSSkinned` blends the four matrices of a `SkinnedVertex` (40 bytes: `TexturedVertex`, joints `R8G8B8A8_UINT`, weights `R8G8B8A8_UNORM`) and hands the moved vertex to `VSTextured`. The palette is a constant buffer, not a structured buffer: 12 KB fit easily in 64 KB, it needs no view and is written like every other cbuffer; a structured buffer pays only past about 1300 joints or for many characters in one instanced draw.
- **The light** (`PSCharacter`, 6.7): the base colour times the light of the town (`StyleShade`: the sky light, the sun in the steps of `[lighting]` toon_low .. toon_middle with its shadow and the clouds, the lamps), then the fog (`ThroughAir`, shared with `PSMain`) and the grade of the last pass, so a figure stands in the island's painted light. Left out, as they belong to stone: the wet look of rain, the shine, the painted blotches and the town's rim, which a floor must not have; and the rings of a lamp's pool (`LampsAt` with rings 0), whose edges, next to the carried lantern, lay across the clothes as hard bands. Three changes fit the texture to the painted light (`[lighting]` character_*): the base colour is pulled toward its own grey (`CharacterAlbedo`, luminance + (colour - luminance) x keep), so the light's hue shows on a vivid garment; the cooled sky light of the shade is added once more, not multiplied by the colour (`CharacterSkyFill`, sky x fill x (1 - lit)), so a dark cloth in shade turns the colour of the town's shadows instead of black, the way ambient light from the sky fills a painted shadow; and the soft edge of a step of the sun is never narrower than a cosine of `character_terminator`, so the terminator is a band rather than the town's one-pixel edge. All three are amounts: the plain view (L) shows the texture as it is. In its place `CharacterRim`: a band `character_rim_width` deep (a cosine to the eye) along the outline, as strong as the sun falls on it, top of the head included. The face is lit with the normals of its sphere, whose centre the CPU moves with the head (`FaceCentre`: the centre times the head's skinning matrix, then the world matrix) and sends in cbuffer Material: the creases of a modelled face (nose, brows, sockets) would otherwise break the steps of the sun into blotches; on a sphere its shadow is one clean shape. Under the feet the town lies in the figure's contact shadow (`ContactShade` in `PSMain`): the ground within `character_contact_radius` of the feet, which the CPU sends in cbuffer Frame (`contact`, from `Gpu::PlacePlayerSkin`), loses up to `character_contact_strength` of its sun, sky light and lamps, by one amount, as the occlusion map takes them, so what is left is the sky's own colour and never black; its edge is a smoothstep over the outer `character_contact_softness` of the radius, only on what faces up, faded over `character_contact_fade` metres above or below the feet (a jump lifts it away); it can be stretched away from the sun or the moon (`character_contact_stretch`, an ellipse whose near end stays at the feet; 0, round, was chosen). The shadow map, one texel of several centimetres filtered soft, cannot show where a shoe meets the ground. In first person no figure is drawn and the radius is 0: the town is drawn as before. Not built (DESIGN 14): an SDF face shadow, hair highlights, a thin tinted outline of their own or none (the ink lines from depth are off, DESIGN 6.10).
- **Clips** (DESIGN 6.7, Motion in layers: the base layer). Mixamo's idle, walk, run and, when saved as `Sprint.fbx`, a sprint (FBX, in place, 30 fps, outside the repository) are read by Blender (`tools/skin/clipdump.py`, which only writes the bones' world matrices as numbers) and retargeted in plain Python (`tools/skin/clips.py`, the steps and the `.dla` format in its header) to the joints of one cooked character; the clips and `build/skin/player.dla` are never committed (Mixamo's terms). The retarget: the two skeletons rest in T-poses with different joint axes, so a local rotation cannot be copied; what they share is the world turn from rest to the frame, `D = S0^T S(t)` (row vectors), which is put on the VRM joint's own rest, `G(t) = G0 D`, and said in its own axes as `turn = G G(parent)^T localBind^T`. The hips' rise is scaled by the ratio of the two hips heights. On the VRM legs the cooker measures how fast the foot on the ground slides back (the speed the body would move) and writes the metres of a loop; a loop starts where the left foot is furthest forward. The game (`render/SkinClip.h`, no Direct3D) slerps between the two frames round the cycle, the last running into the first; `WeighGait` shows the idle when standing, brings the walk in up to the walk's own speed (1.37 m/s for the author's figure), then gives each gait way to the next between their own speeds (run 4.03 m/s, sprint 5.24 m/s); past the fastest it is all of it, turning faster. The body has three paces (`Player`): the walk (1.4 m/s, `stroll_speed`, Ctrl turns it on and off), the jog (4.4 m/s, the usual pace) and the sprint (6.0 m/s, Shift held, which wins over the walk). The jog lies between the run's and the sprint's own speeds and would show a third of the sprint, so the game anchors the weights at the paces instead (`ClipGait::SetPaces`, every frame from the body's settings): each pace shows its own clip whole, at 1.0, 1.09 and 1.15 times its own cadence. The gaits share one cycle, moved by the metres the body moved on the ground over the loop of the mixed gait, so a planted foot stays put; the idle runs on its own time. The rise goes into the place row of the hips' turn, said in their own axes through their inverseBind. In the air the cycle stops and the speed the gaits are weighed at is held, so a landing comes down in the stride it left with.
- **States and cross-fades** (`render/ClipStates.h`, no Direct3D): four states over the clips. Ground is the speed blend; Air is Mixamo's jump (Jumping In Place, played once from its take-off, which `tools/skin/clips.py` finds and writes as the sync frame: after the deepest crouch, the first frame the lower foot is 2 cm up; the crouch before it belongs to the ground) while rising and its falling idle (a loop) while falling, mixed by the vertical speed, each built in code (`BentPose`: a bone turned from its line at rest toward a direction in model space) while its clip is not cooked; Landing is the ground's pose with the hips sunk by `Player::LandWeight` (`landing_dip`); Clamber is a pose built in code (the hands on the edge are the next step's hand IK). A jump enters the air at once, a fall only after `air_delay`, so the lip of a step is no fall. Every change is a cross-fade: the pose shown at the change is frozen and the new state's pose is slerped in, eased (3t^2 - 2t^3), over `fade_seconds` (`land_fade_seconds` into a landing); a change in the middle of a fade freezes what was shown, so nothing jumps. A frozen pose was chosen over two live states (each sampled until the fade ends: twice the work and a stack when fades overlap) and over inertialisation (the offset decayed as a spring: smoother, but more maths to explain); the freeze costs a little motion during the 0.15 s. The numbers are in `[motion]`.
- **Foot IK** (`render/FootIk.h`, the first layer over the clips): after the state's pose, the floor under each ankle and toes is asked of the town (`Moments::FloorAt` in the collision moment) and each foot is lifted or let down by how far that floor is from the body's feet (eased, at most `ik_reach_up` / `ik_reach_down`); the hips go down by the lower foot's drop and by the landing's dip; then each leg (thigh, shin) is solved as two bones by the law of cosines (`SolveTwoBone`: in the triangle hip, knee, ankle with sides thigh, shin and the reach, cos A = (thigh^2 + reach^2 - shin^2) / (2 thigh reach) is the angle at the hip; the knee stays in the plane the clip bent it in, a straight leg bends forward), the thigh and shin turned onto the new knee and ankle (`TurnFromTo`, said back in each joint's own axes through `turn = global (localBind global(parent))^-1`), the foot keeping its turn in the model. Its weight fades with the states (off in the air and a clamber); over `ik_swing_speed` only the planted foot is moved (the author's choice). The grip of the lantern is read from the final pose.
- **Test:** `tools/skin/figure.py` writes a figure of six joints with three skinned meshes, a turned joint, humanoid names, an opaque and a cut-out two-sided material, a face material on a head of flat facets and a nose, and cooks it to `data/test/figure.dls`; `--skin-test` stands it on the pier just ahead of the start, swaying (`SwayPose`); `--skin-file FILE` stands a cooked character there instead, at rest (at rest in `RelaxedPose`; the traveller itself is moved by its clips). Python tests (`python -m unittest discover -s tools/skin/tests`: the cook and the retarget) and `tests/test_skin.cpp`, `tests/test_clip.cpp` (slerp, sampling, the speed blend, the cycle), `tests/test_clipstates.cpp` (the transitions, the fades, the poses built in code) and `tests/test_footik.cpp` (the two-bone solve, a step up, a step down, the swing, the dip on legs built in memory) check the maths; without the flag nothing is skinned and `tools/same.py frame` proves the town unchanged.
- **The traveller** (`[player] skin`, default `build/skin/player.dls`; `--player-skin FILE` overrides it): the only traveller. The model and its clips are never committed (the VRoid file is the author's, the clips fall under Mixamo's terms), so a fresh clone has neither: `Gpu::Init` then reads the committed test figure (`data/test/figure.dls`) in its place and logs one warning with the command that cooks the real one (`tools/skin/cook.py player.vrm build/skin/player.dls`, then the clips as under Clips above); the game runs either way. `Gpu::Init` reads it and its clips, works out its skin matrices in the base pose and the grip of its right hand (the knuckle of the middle finger, `rightMiddleProximal`); every frame `AnimatePlayerSkin` poses it in the clips and moves the grip with the hand, and `PlacePlayerSkin` sets its world matrix: the feet of the body and its heading (yaw 0 faces +Z, as the cooked model does), no layer when the camera is in first person. Its height is the cooked one (the author's VRoid model is 1.72 m and its eyes at 1.55 m, the body's eye height, so nothing is scaled). The lantern hangs from the grip, swaying a little and trailing back with the speed up to the sprint; the beam of H starts at a fixed place ahead of the right shoulder, and the carried thing keeps its own place.

## Device recovery

When `Present` reports a lost device, `TownSession::RecoverDevice` destroys the `Gpu` object and builds everything again on a new device, at most five times. The static batch is baked again from the town then: `Models` keeps no copy of it on the CPU, only its squares. The town, the body and the camera live outside it and survive. The texture cache dies with `Models`; `Gpu::Init` adds the materials, the skinned test figure and the traveller again and the files are read again from disk. F9 runs the same path for testing.

## Hand-made art

The generator is the blockout, the collision and the far town; the near town is modelled in Blender and cooked into the town file (DESIGN 6.9). The art never carries collision: the plan's own solids of what a piece replaces stay as colliders, already proven by `route`.

```text
dlmap export-area harbour     the town as built, as .glb: the reference layer modelled over (town/area.py)
art/harbour/look.py           the source of every piece, written with bpy on the plan's numbers; no .blend is kept
tools/art/export.py           in Blender: checks the conventions, unwraps the mapped meshes, bakes occlusion, writes PIECE.glb + PIECE_ao.png
town/art.py                   without Blender: reads the pieces, turns the axes and the winding, packs the maps into the town's one map
dlt.py, scene/Town.h          the town file (version 13): the art meshes and the colliders
```

- **One shape, two users.** A hand-made building has its solids written once, in `tools/map/island/solids/` (`office.py` first). A module there turns spec's numbers into blocks (role, what, extent) and imports nothing but spec, so the generator (which emits them as `Kind::Collider`) and the look script (which draws stone and timber on them) read the same shape. What recurs on fronts is a part (`solids/parts.py` for the blocks that are walked on or stop the body, `art/harbour/parts.py` for its drawing, both from one dict in spec). B is a part's `age`: "fallen" leaves no solid and draws the scar, the stubs and the debris; `missing` is a share of small pieces gone.
- **What the plan keeps.** `spec.ART` names what each area's art replaces (houses by tag, arches, flights, pieces, bollards and lamps by x) and its box (`area`). The plan keeps their footprint, ground cut, sight lines and reach rule; their solids become colliders. Numbers the generator computes rather than spec holds (the houses of the row, the arches, the heap) are copied in `art/harbour/plan.py`, which `test_art` holds to the plan, until those buildings move into `solids/`.
- **Occlusion.** Each piece has its own map, baked with Cycles at about 3 cm a pixel (`spec.ART_MAP texel`), one pass per moment with only what stands in it visible, grown 16 pixels so small mips do not mix in empty space. The cooker packs the maps into one (`data/town_ao.png`, squares of powers of two in a quadtree), never more than 8192 a side; the harbour fills 81% of 4096. Vertex colours were tried first: a wall of a few large triangles took the dark of its window corners over its whole face.
- **In the game.** The art meshes go into the static batch of their moments (no draw call of their own) with their own normals and their place in the map; every other vertex has -1 there. The map is read through WIC (`render/Image.cpp`), uploaded as `R8_UNORM` with mips, sampled anisotropic (t5, s2). Occlusion scales the sky light and the lamps; the sun takes 35% of it (`[lighting] occlusion_sun`). Without a map a white 1x1 stands in.
- **Proven unchanged.** The `.glb` and maps are committed and hashed into the town's source, so the town builds without Blender. `test_art` (Python) holds the pieces' moments, roles, normals and box; `test_town` holds colliders solid and not drawn, art drawn and not solid; `tools/same.py` proves a refactor changed neither the town file nor any piece.

Not built yet: the trim sheet (colour by a first UV set, through the colour textures of Materials).

## The map tool

`tools/dlmap.py` is the one entry. It is Python with NumPy and is not part of the game: the game only reads the file it writes.

| Module | Job |
|---|---|
| `island/spec.py`, `terrain.py` | shared numbers; the ground as one height field with terraces |
| `island/ways.py`, `carve.py`, `net.py` | the ways drawn by hand, cut into the ground; the net as a graph in two moments (reach, loops, dead ends) |
| `island/lots.py`, `world.py`, `finds.py` | houses along the lanes; the island built once; the table of finds |
| `island/parts/` | what stands on the ground: houses, the tower, the lighthouse, the harbour, the questions (`q1.py`, `q2.py`, `church.py`, `q4.py`), ruins, roofs, props; `looks.py`: what a thing is drawn as and called on the screen |
| `island/checks.py`, `sight.py` | the checks of the plan; rays over the ground and the buildings |
| `town/` | the island turned into the town of the game: materials, places, the map plan |
| `dlt.py` | writes `data/town.dlt`, and reads it back with the rules of the game's parser |
| `preview/` | a software renderer for studies of shape and sight (not the game) |
| `lint.py` | fails on code that nothing reads |

## Tests

Each file in `tests/` is its own program; `tests/run_tests.ps1` builds them with MSVC and `tools/run_tests.py` with g++ from the command in each file's header. None needs a window or a GPU. `test_route.cpp` plays the island with a solver (walk, jump, clamber, switch) in stages (nothing done, each act done) with two bodies, the intended one and a maximal one, and reports any way round an act.

## Debugging

- Every GPU object is named and every pass is a `GpuEvent` (RenderDoc, PIX).
- Debug builds use the D3D11 and DXGI debug layers, break on error and report leaks at exit.
- `logs/dual.log` records the town loaded, things used, refused switches and falls.
