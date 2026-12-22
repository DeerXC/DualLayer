# Architecture

The code as built: one program that loads the island as data and walks a body through it in two moments.
The design is in [Design](DESIGN.md); the rules of the code (units, coordinates, colour, depth) are in [Conventions](CONVENTIONS.md).

## Repository layout

| Path | Contents |
|---|---|
| `src/` | the game: `core`, `scene`, `render`, `sound`, `app`, `main.cpp` |
| `shaders/` | HLSL, compiled at start and again on F5 |
| `config/` | `default.ini`, the tunable values ([Build](BUILD.md), Configuration) |
| `data/` | `town.dlt`, the island as data; `town_ao.png`, the art's occlusion map; `slice.csv`, the finds for `test_route` and `test_slice`; `town.source`, their hash (these four written by the map tool, not in git); `test/`, the skinned test figure and its materials |
| `data/*.tsv` | the tables of text: `text_ja.tsv` the Japanese lines, `talk.tsv` and `people.tsv` the talks, `beats.tsv` the opening and the ending, `sounds.tsv` the sounds, `portraits.tsv` the faces of the portrait cards, `lost.tsv`, `facts.tsv` and `help.tsv` the notebook's lists and the help's clues |
| `tests/` | the logic tests, one program per file |
| `tools/` | `dlmap.py` and `map/` (the map tool), `skin/` (the character and clip cookers), `art/` (the Blender scripts of the hand-made art), `font/`, `check.ps1`, `run_tests.py`, `affected_tests.py`, `harbour.ps1`, `blender.ps1`, `same.py`, `shots.py`, `perf.ps1`, `walk.py` (every way in the game's picture), `test_textures.py` |
| `art/` | `AREA/` the scripts of the hand-made art; `AREA_baked/` their .glb and occlusion maps; `people/` a look test of the people as cards on one skeleton (`cards.py`) |
| `third_party/` | `shinonome`, the 12-dot Japanese font the overlay's glyphs are baked from; `smaa`, the reference SMAA shader and its two tables |

## One frame

```text
WinMain > RunApp
  once:  log, config, window, TownData::Load, Gpu::Init, TownSession (the solid of the island, the body at the spawn)
  frame: TownSession::Run
         1. pump messages; recover a lost device; F5 reloads the config (the four sets of light with it) and the
            shaders; resize
         2. mouse and keys; MapKeys, BookKeys
         3. PlayEnding       the framed shot of the first ending; UpdateCamera
         4. MoveBody         Player::Update against the solid of the moment; E; falls and water
            (3 and 4 are skipped while the map or the notebook is open)
         5. BuildDrawTable   the sea, the things, the return ring and the halos;
                             PlacePlayerSkin places the traveller for the skinned pass
         6. Render           shadow map, the picture of one moment or the ripple between two, halos, rain (all into
                             the float picture), bloom and the grade onto the screen, overlay
  end:   Gpu::Shutdown (the debug layer reports leaks)
```

What is drawn and what is solid come from the same town file in the same frame; where hand-made art is drawn, the plan's colliders are what is solid.

## Modules

```text
main
 +- app      the game loop; the keys of the game                      > render, scene, core
 +- render   the only code that talks to Direct3D                     > core, scene (data only)
 +- scene    world, body, rules; no Windows, no Direct3D              > standard library, render (three plain headers)
 +- core     log, assert, config, text, window (Esc and F5)           > standard library, Windows
```

A dependency only points down, with one exception: `scene` includes four plain headers of `render` that hold no Direct3D (`Lights.h`, `StaticBatch.h`, `GroundMap.h`, `ShoreMap.h`).
The window procedure of `core/Window.cpp` takes Esc and F5; `app` reads every other key.
Everything in `scene` and the pure parts of `render` (maths, settings) are tested without a window.

| Module | Job |
|---|---|
| `app/TownSession` | the frame loop, in named steps; `TownSessionMap.cpp` the map and the notebook, `TownSessionDraw.cpp` the draw table, the render and the title bar |
| `app/Script.h`, `Input.h` | the keyboard as the game reads it; the script of a played run (`--play`), whose keys take its place |
| `app/TownRules` | the rules the session calls: what E does, the one key prompt, whether the body fits in a moment, the follow camera's numbers |
| `app/Gpu` | every GPU object, made and lost together |
| `scene/Town.h`, `TownTypes.h`, `TownFile.h`, `TownBake.h` | the town as data: its types; reads `data/town.dlt`; bakes the drawn polygons and builds the solid of the island |
| `scene/TriMesh.h`, `TriMath.h` | triangles in a 4 m grid; pushing a ball out of them |
| `scene/Moments.h` | the solid of the island, shared by both moments, with the solid props of each moment's prop state, the things of each as they stand, and the marked grips |
| `scene/Player.h`, `PlayerLedges.h` | the walking body: three paces (walk, jog, sprint), jump, landing; at an edge: step up, clamber, grip |
| `scene/FollowCamera.h`, `FramedShot.h` | the follow camera and the framed shots; the head sits low on the screen because the orbit centre is lifted over it, and the lens keeps its centre, as several passes rebuild their rays from a centred lens |
| `scene/Shove.h` | the hands on a thing pushed or pulled along the ground |
| `scene/Lamps.h` | the lamps of the town and the torch as the renderer wants them; their halos |
| `scene/Things.h` | the causal rule: things opened, pushed, taken or given in A, with their trace in B; marks read; a thing there only after another is opened |
| `scene/Ledger.h` | the engine of a table of rules (DESIGN 3.14): a row is a thing, the place facts it needs and excludes, and a result; the first matching row applies, and `Problems` reads a table back; the table of the day comes from `tools/map/island/rules.py` through the town file; `Apply` not yet called by the game |
| `scene/Notebook.h` | the pages of the questions and the lines read |
| `scene/Prompts.h` | the one key prompt |
| `scene/Talk.h` | what the people say: `data/people.tsv` and `data/talk.tsv` read and checked (every person, speaker, photo and condition), and the first entry whose conditions hold, asked of the `Day` (DESIGN 3.11) |
| `scene/Beats.h`, `Tsv.h` | the table of beats: `data/beats.tsv` read and checked, and a sequence (the opening, the ending) played frame by frame, each step waiting for a time, a place or a key and then doing one thing for the game to show (DESIGN 5, 12.1); `Tsv.h` reads the tables of text |
| `sound/Sound`, `Mix.h`, `SoundList.h`, `Wav.h` | the sound on XAudio2: three buses (ambience, music, effects), a voice for every sound of `data/sounds.tsv` with its WAV or a test tone, the moments' ambience crossfaded at equal power, a point source by distance, the volumes of `[sound]` (DESIGN 10.8); the sums are plain C++ and tested, `--sound-test` runs the voices silent |
| `render/PhotoTargets`, `PhotoLook.h`; `scene/PhotoQueue.h` | the live photos (DESIGN 12.1): a shared float picture of 512 x 512 with its depth and its own copies for the water, a kept sRGB texture for each photo, the grade of `shaders/photo.hlsl` (the moment's grade, then the look of `[photo]`), and the queue that redraws one changed photo a frame; the scene is not drawn into it yet |
| `render/Subtitle.h`; `scene/Portraits.h` | a line of a talk as film subtitles (DESIGN 3.11): the layout from the window's size (the name above the line, the portrait card left of it) drawn into the overlay; the portraits each named person has (`data/portraits.tsv`, four faces each), a placeholder card until they are made and the overlay draws textures; not yet called by the session |
| `render/NotebookPage.h`; `scene/NotebookPages.h` | the four pages of the notebook (DESIGN 4): from a `Day`, the list of the lost by where last seen (`data/lost.tsv`, a saved name fading the next time the list is shown), the album of the ten photos, what she knows (`data/facts.tsv`) and the map's page, laid out from the window's size; not yet called by the session |
| `scene/Help.h` | help when stuck (DESIGN 10.9): from a `Day` and the seconds without progress, the first unread clue of the earliest open thread (`data/help.tsv`, a clue read when its known fact is), its line at level 1 or 2 and the map's circle; the seconds start again when the `Day` gains a fact or a flag; not yet called by the session |
| `scene/Day.h` | all the progress of a game (flags, known facts, talks by moment, photos entered, things moved) and its save, `key = value` text read back by `core/Config` (DESIGN 4, 12.1) |
| `scene/Menu.h`; `render/MenuScreen.h` | the title menu (new game, continue, the chapters of DESIGN 4, settings, quit) and the pause menu (resume, settings, title, quit) as a machine of four keys that says what the game must do; continue only with a save that loads; the volumes and the camera's distance in `settings.ini` by the save; drawn into the overlay; not yet called by the session |
| `scene/Sight.h` | Sora's sight (DESIGN 3.15): from Sora's place and facing, Nagi's place and a `Day`, whether Nagi is in the cone ahead of Sora, how far the photos fade and whether she stops by herself, lifted once three threads are done (DESIGN 3.15); `HoldOut` keeps her on the stop circle and `StopLine` says the line once each approach; numbers in `[sight]`; not yet called by the session |
| `scene/Words.h`, `core/Text.h` | the fixed words of the screen; every line said at draw time in the language of `[text] language` (Japanese by default, from `data/text_ja.tsv`; `en` shows English) |
| `render/Models`, `Models*.cpp`, `StateGuard` | the draw passes: one class, one file per pass; every state they change is put back by `StateGuard` |
| `render/Material`, `TextureCache`, `TextureKey.h` | a material (base colour texture and factor, cutout, two sides) read from an ini section; colour textures read once each |
| `render/Lights.h`, `ShadowMath.h` | choosing the lamps of a frame; the shadow box |
| `render/Grade.h`, `BloomSettings.h` | the numbers of the last pass (exposure, shoulder, the style of each moment) and of the bloom |
| `render/Smaa`, `SmaaSettings.h` | SMAA 1x over the graded picture before the overlay (The last pass below) |
| `render/SkinModel`, `SkinClip`, `ClipStates`, `Lean`, `FootIk` | a cooked character: its pose on the CPU, its clips and the speed blend, the states over them (ground, air, landing, clamber, start, stop, turn back), the back leaned into turns and changes of speed, the feet set on the ground |
| `render/CharacterFace.h`, `CharacterGaze.h`, `CharacterProps.h`, `CharacterLook.h`, `SpringBones`, `Cloth`, `ModelsSkinned.cpp`, `ModelsCloth.cpp` | what a character does on top of its clips: the expressions and the blink, the eyes' look-at, a prop in the hand, the outline and the tights, the hair on springs, the skirt as cloth, and their drawing (Skinned characters below) |
| `render/Overlay`, `Hud.h`, `MapView.h`, `MapTypes.h`, `MapPaint.h`, `MapTerrain.h`, `MapMarks.h` | everything drawn over the picture: prompt, notebook, map (its data; the inks and `FillField`; the ink, cached; the markers and the things) |
| `render/Font5x7.h`, `Font12.h`, `Glyphs12.h` | the two faces of the overlay: English capitals, and the 12-dot Japanese whose glyphs `tools/font/bake.py` bakes from `third_party/shinonome` |
| `app/AppConfig` | the config read outside the renderer: log, camera, body |
| `render/Device`, `ShaderCompiler`, `GpuDebug.h` | the device and the swap chain; HLSL compiled at run time; the names and event markers of GPU objects |
| `render/Projection.h`, `Planes.h` | the one projection; its near and far plane, apart for the tests |
| `render/LightingSettings.h`, `LightingSet.h`, `RainSettings.h`, `LayerRipple.h` | `[lighting]`, the four sets of light `[light.*]` and `[rain]`; the timing of the switch's circle |
| `render/StaticBatch.h`, `MeshData`, `GroundMap.h`, `ShoreMap.h` | the batch's vertex and squares; shapes as lists of vertices and indices; the map of the kinds of ground; the distance of the sea from the coast |
| `render/Image`, `ByteReader.h`, `OverlayBatch.h` | a picture read through WIC; the values of a cooked file; the overlay's triangles |
| `scene/Camera`, `EyeFollow.h`, `TownPlayer.h` | a position, two angles, `Vec3`; the lagging eye height of the follow camera; the camera kept out of walls |
| `scene/SceneData.h`, `TownEffects.h`, `MapMarkers.h` | an object drawn one by one; the sea and the return ring; the markers left on the map |

## One island

The island is one world in four prop states (DESIGN 12.1): every polygon, art mesh, box of a thing, lamp, grip and way of the town file carries the mask of the states it is in ([Conventions](CONVENTIONS.md), Rendering).
What is in all four is the base: one static vertex buffer (`TownData::Bake(kBase)`) and one collision mesh (`TownData::BuildMesh(kBase)`), shared by both moments.
The town's water polygons are not drawn (the sea round the eye is, `scene/TownEffects.h`): they only say where a body is in the water (`TownData::Submerged`).
What is in fewer is a prop of each of its states: a small batch for each state (`Bake(state)`, `Models::SetStateProps`) and a solid for each layer's state (`BuildMesh(state)`, the extra solids of `Moments`).
A picture draws the base and the batch of its state, the shadow pass the same; during a ripple each side draws its own state's batch.
The map tool writes all four states on everything but the boxes of the things (drawn one by one, `scene/Things.h`), so the batches and solids of the states are empty today, and the second moment index (B) is the storm state: the same island in the storm night's light, with its fog and rain, and the material colours of B.

### Squares of the batch

The batch's triangles are sorted into squares of the ground (`SortIntoCells`, `[render] batch_cell`, 16 m), each with its range of indices and its box.
A pass draws only the squares it can see (`render/Culling.h`): the camera's six planes, the shadow box's four sides (its raster does not clip depth).
The picture draws them nearest first, so the depth test skips most hidden pixels; squares that follow each other in the buffer are one call.
`test_town` proves on the real town that no triangle of a culled square can be seen from the views of `tools/perf.ps1`.

### The switch

The game opens in A and stays there; the switch runs only in the developer views of [Build](BUILD.md): `--layer B` (a ripple from A at the start) and the switch held part open (S) of `--shots` and `--perf`.
`LayerRipple` times it.
During a ripple both moments are drawn into two off-screen pictures with their own depth and samples, and one full-screen triangle (`shaders/ripple.hlsl`) picks each pixel from one or the other and draws the glowing ring.
Before each picture a mask (`MaskPS`) puts the near plane into its depth where that picture is not seen, past a margin for the ring's soft edge and bend.
The depth test then turns those pixels away before they are shaded, and the sky is drawn only where the mask leaves it, so each moment is shaded on its own side only.
The two pictures are made with the frame's own picture, and again when the window size changes.

### The things

A thing from the town file has a verb (open, push, take, give, read), its moments and its boxes in each state.
E at a thing in A changes it in A and B together; in B only marks are read.
An opening that would close on the body is refused.

## Collision and the walking body

`TriMesh::PushOut` moves a ball out of the triangles near it.
Each grid cell stores the bounding box of its triangles in one row, so most triangles are rejected before the exact test.
The answers are the same as those of a loop over every triangle (`tests/test_trimesh.cpp`).

`Player` is three balls (feet, waist, eye).
A frame is cut into steps shorter than the radius, so nothing is jumped through.
Each step: accelerate toward the keys, apply gravity (stronger falling), jump, move, push out.
The push removes the speed that goes into what was hit, so a floor ends a fall and a steep slope turns it into a slide.
A probe under the feet decides standing.
The length of a step, the steepest ground stood on and the highest step up are in [Conventions](CONVENTIONS.md), Body and collision.
Coyote time and a jump buffer forgive a late or early jump.

### Step up

Walking into a riser lifts the body onto the floor beyond it (`StepUp`).
The solid body rises in one step; the view eases after it in 0.07 s, so a stair looks like a ramp.

### Clamber

When a step up fails, `TryClamber` looks for a level top up to 2.0 m along the walk, checks that the body can pass over the edge, then carries it up in 0.6 s (`tests/test_clamber.cpp`).

### Grip

A ledge whose top edge is marked as a grip (`Player.h` Grip, `Moments::GripAt`) is caught by a body that jumps into it, up to 3.0 m over where the jump began; the body hangs a moment, then pulls itself up and over.

## Light

The model shader lights a surface with sky light, the sun or moon with its shadow, a highlight, its own glow and the lamps, then fog; the grade and the soft shoulder come in the last pass (below).
The maths is in `shaders/lighting.hlsli`, written in the subset of HLSL that is also C++, so `tests/test_lighting.cpp` and `test_style.cpp` run it on the CPU.
`shaders/models.hlsl` holds the entry points; its parts by job are `ground.hlsli` (the kinds of ground), `scenelight.hlsli` (the style, the shadow, the lamps read from the frame), `atmosphere.hlsli` (mist, shafts, sky, fog, halos), `seawaves.hlsli` (the waves of the sea) and `water.hlsli`.

### Four lightings

One island, four lightings (DESIGN 6.4): noon, the evening, the storm night and the clear night, each a `LightingSet` (`render/LightingSet.h`) read from its own section of the config, `[light.noon]`, `[light.evening]`, `[light.night]` and `[light.clear]`, and reloaded on F5.
A set holds every number that differs by moment: the sun or moon (direction, colour, strength), the sky and the shade it lights, the fog and the mist, the clouds and the shafts, the sea and its glints, the lamps and their halos, the grade of the moment (`look_*`), the bloom's threshold and the rain.
What is the same in every moment stays in `[lighting]` (`render/LightingSettings.h`).
`Models` holds the four sets; `MakeFrame`, the bloom, the grade, the rain and the ripple look up the set of each picture (`Models::LightingOf`) instead of testing the moment.
A picture of the game's layer 0 is drawn in the evening and one of layer 1 in the storm night (`LightingOfLayer`, the one place of that map); `--light NAME` ([Build](BUILD.md)) draws every picture in one set.
The colours are written as sRGB (`#RRGGBB` or three numbers) and kept linear.
Why in the config and not in the town file: a change of the light is tuned by eye and reloaded live, where the 39 MB town file would be built again for each.

### Lamps

`SelectLamps` picks the lamps that matter each frame, with flicker; how many is in [Conventions](CONVENTIONS.md), Rendering.
It chooses from two lists, each with its own scale: the fixed lamps of the town and the moving ones, today the torch at the traveller's hand (`town::TorchLamp`, B only, `[lighting] torch`; DESIGN 3.7); the fixed lamps take the `lamps` of the set.

### Style

Hard sun tones, cloud shadows, rim, haze and a grade per set of light (contrast, saturation, vignette; it moves no hue).
The shade is lit by the sky's zenith as drawn, times the set's `sky_light`, keeping `sky_light_hue` of its hue on an upright face and `sky_light_hue_flat` on one that looks up (`render/LightingSettings.h` `SkyLightOf`).
L cycles debug views.

### The palette

The colours are chosen before the game (`tools/map/island/palette.py`, `tools/map/town/materials.py` `fit`, `lit_colour`), where every colour of the generator, the things and the hand-made art becomes a material of the town file.
A colour is taken into OKLab, where lightness, chroma and hue are apart and equal steps look equal.
Its lightness is kept (in B a share of it), its hue is its own, and its chroma is capped (a role of `chroma_of` a little higher: the trim, DESIGN 6.2).
What shines keeps its lightness and takes the moment's one warm accent, as the lamps' light does.
The light is not in the palette: it is the sets of light of the config (above). The shade has no colour of its own: the game lights it with the zenith.
`TestLook` reads the light from the config and the materials from `data/town.dlt`; `tools/map/tests/test_palette.py` holds every material of the file to the palette.

## Passes over the picture

### Samples

`[render] msaa` (4; 1 off), `Models::SetSamples`, `Models::MakePicture`; DESIGN 12.1.
The frame's picture and the ripple's two are drawn with 4 samples a pixel, colour and depth, so outlines, hair and fine patterns do not shimmer.
The count is lowered to what the device can do for both formats (`CheckMultisampleQualityLevels`).
Whatever reads a picture reads it at one sample: before the water `CopyForReflection` resolves the colour (`ResolveColour`) and draws the depth's nearest sample with `PSNearestDepth` (`shaders/post.hlsl`), because a mean of a wall and the sky behind it is a depth where nothing stands.
After the scene each picture's colour is resolved for the ripple's composite, the bloom and the grade.
The colour's resolve is a full-screen pass (`PSResolveColour`) that weights each sample by 1 / (1 + its luminance after the exposure) before the mean (Karis 2014): the hardware's plain mean lets a bright lamp or sky carry the pixel against a dark roof, and the edge stays hard after the grade.
MSAA shades a pixel once and only gives the edges of triangles more samples, so a cut inside a pixel shader (the toon steps of the sun, the cloud's silhouette, lit side and rim, the overcast's steps, the end of a foam line or of the rain's sheen) is drawn one pixel wide by `AAStep` (`shaders/lighting.hlsli`): a smoothstep over the change of its input over one pixel (`fwidth`), taken where the neighbouring pixels run the same code (after the cloud march, not inside it).
Cut-out materials (`PSTextured`, alpha mode cutout) draw their edge by alpha-to-coverage (`Models::CoverageBlend`): the alpha, sharpened to one pixel round the cutoff (`CoverageOf`), is the share of the samples covered; the picture's alpha keeps the moment.
A skinned MToon material still clips.
The photos' pictures (`render/PhotoTargets`) have one sample.

### Reflections

`shaders/reflect.hlsli` and `MarchReflection` in `water.hlsli` reflect the picture in the water.
Before the water, `Models::CopyForReflection` copies the picture and its depth at one sample a pixel: the water cannot read the target it draws into, nor the depth that tests it.
The halos read the same depth; nothing after it writes depth.
Each pixel of lying water walks its reflected ray through the copy in 24 growing steps and halves the last one five times.
It adds the colour found to the water's own before the grade (the copy is of the float picture), so both are graded once.
A miss keeps the sky.
Timed as `water` in the title bar.

### Waves of the sea

`shaders/seawaves.hlsli`; `MakeSeaGrid` in `render/MeshData.h`; the set's `swell`, `sea`, `wind` and `sea_crests`; DESIGN 6.6.
The sea is a grid round the eye (`scene/TownEffects.h` `AddSea`) whose cells are 0.15 m in the middle and each ring 3.6 % wider, so a cell grows with the distance as a pixel's footprint does (255 x 255 vertices).
The grid ends at its square (720 m) and at the far plane; the sea goes on to the horizon in the sky's pass: a ray under the horizon meets the plane of the sea's level (`SeaFarDistance`), and where the grid does not hold that place (`SeaGridHolds`, 20 m inside both ends, more than the swell moves the grid) `PSSky` shades it with the grid's own `SeaShade` (`water.hlsli`), with no bed, no town and no depth written; elsewhere the grid draws over it. Both read the same functions, so where the grid ends they differ by under 1/255 in every set (measured with the grid left out).
`VSMain` moves its vertices by four Gerstner waves (`SeaMove`): the set's swell (height, length, bearing) and three smaller waves as parts of it; each point runs on a circle of the wave's height, omega = sqrt(g k), and a wave shorter than four cells is left out.
The pixel reads the waves at the place at rest (passed in `colourUv`): the analytic normal of the moved surface (`SeaSwellNormal`), the waves of the coast within 12 m of it, whose phase is k times the baked distance from the coast (`SeaCoastPhase`, the gradient of that distance their way in), and twelve short ripples that only turn the normal (`SeaRipples`).
The ripples run round the set's `wind`: a ripple at the angle phi from it has cos^4(phi) of the variance (`SeaSpread`, a directional spread with s = 2), so the slopes across the wind are a fifth of those along it, and the capillary roughness takes the same split; near the coast they are weaker, 0.3 of the set's at the coast and whole from 20 m out (`SeaShelter`, the lee of the quays).
Nothing on the CPU reads the moving height: the swells are at most 0.3 m (a test holds it), so the sea level of the town file stays the mean.
The foam of the crests (`SeaCrests`) is a band just past each crest of the swell and of the waves of the coast, the lines of one phase being the fronts, bent a little by a slow noise and cut into arcs by a noise along the front; pale, by day only within 8 m of the coast, beside the thin foam line that `ShoreFoam` reads from the depth behind the water. On the open sea of a set with `sea_crests` (the storm night) the broken water is read from the place and never from the swell's phase, so it lies in no rows: soft patches of two octaves of a turned, drifting noise, kept in clusters of a slower noise, each of its own brightness, faded out by 200 m from the eye and where a pixel is longer than half a patch (`SeaOpenCrests`).
The body of the sea (`SeaUp` in `shaders/reflect.hlsli`) is the set's `sea_shallow` seen steeply and `sea_deep` toward the horizon (`SeaBody`), with the bed of the copy of the picture showing through shallow water, absorbed per channel along the way down and back up (`SeaThrough`, Beer-Lambert); the sea is drawn whole, so over the ground, the bed and nothing past it it is one colour, and far away it fades into `sea_deep` instead of the haze, for a hard horizon.

### Light on the water

`WaterLights` in `shaders/water.hlsli`; `WaterSpecular`, `WaterLobe`, `GlintSteps`, `WaterFresnelRough` in `shaders/reflect.hlsli`; `SeaFootprint`, `SeaShown`, `SeaSlopeVariance`, `SeaMirrorLift` in `shaders/seawaves.hlsli`; the set's `glint`, `water_lamps`; DESIGN 6.6.
The sun, the moon and each lit lamp are mirrored by one microfacet model: a Beckmann distribution of the facets' normals with a slope variance on two axes, along the view and across it, Smith masking (Walter et al. 2007) and Schlick's Fresnel.
A pixel covers an ellipse of the water, its width across the view and that width over the sine of the view under the horizon along it (`SeaFootprint`); a wave is drawn as far as the ellipse, measured along the wave's own way, is under half its length (`SeaShown`, the Nyquist limit), and the variance it leaves out, s^2 / 2 beside a constant for the capillary waves, goes to the two axes by its direction (anisotropic LEAN mapping, Olano and Baker 2010; Bruneton et al. 2010).
A low eye so loses the waves running toward it first: the lobe grows long along the view, the shortest ripples still drawn cut a light's image into thin rows near the eye, and far away the same slopes make it a smooth path; a test keeps the drawn and the left-out variance the same sum on each axis.
The lobe gives a low eye a path long toward it and the lighthouse a pool; the sun's disc and a lamp's glass widen it a little.
The image is painted in two steps of the lobe's shape (`GlintSteps`: from 0.06 of its middle, which makes a low sun's path 1.5 times the sun's width across, a test measures it), its strength the physical light at the lobe's middle up to a limit.
The sky over the rough sea is mirrored with a roughness-aware Fresnel and at least two slope deviations along the view over the horizon (`SeaMirrorLift`).
The town's image (the walk through the copy of the picture) is mirrored by the normal of the swell and the coast's waves with 0.3 of the ripples' tilt: one ray a pixel turned by the whole ripples drew thin bars of the town as dark outlines, and without them a lit window was one unbroken stripe.
The plain view (L) keeps the image without the lamps; under cloud there is none (`RainGlint`).
The images do not know walls: a lamp behind a wall still lights the water.

### The glowing sea

`render/SeaEnergy.h`; `render/ModelsSeaGlow.cpp`; `shaders/seaenergy.hlsl`; `shaders/seaglow.hlsli`; `SeaGlowAt`, `SeaSpillAt` in `shaders/water.hlsli`; `render/ShoreMap.h`; the set's `sea_glow`, `sea_glow_colour`, `sea_glow_fade` and `sea_deep`; DESIGN 6.6.
The light of the clear night's sea is an energy on the water, held in a half-float texture that lies still over the map of the shore, two texels to each of the map's (0.25 m, `SeaEnergyGridOf`): every stamp falls near the coast, inside the map with open sea round it, so the energy has no edge that could be seen from anywhere.
Once a frame, before the pictures, `StepSeaGlow` draws one triangle over the other of two such textures (ping-pong): each texel reads the last energy back along a slow drift with the swell, mixes in a little of its neighbours, keeps exp(-dt / `sea_glow_fade`) of it and adds the stamps of the frame (`SeaStamps`, `SeaStir`).
The stamps: the waves of the coast break where they come nearer the coast than a line of breaking, read from the distance the map tool bakes into the town file (`tools/map/town` `shore_of`, version 25, t18); they come in sets with a moment of their own along the coast, a big wave breaks farther out and brighter, the smallest not at all, each crest breaks in pieces with gaps, and the light is strongest where it plunges and where it slaps the wall or the beach. The traveller's feet in the water stir it (a burst where they go in). Each stamp's brightness is log-normal (`SeaLuck`), and patches of plankton scale them all.
Rare pieces of the swell's crests break faintly on the open sea out to the horizon without a texture (`SeaCaps`): the energy a stamp would leave is written as a function of the seconds since the band of foam of the last crest reached the water (from the swell's phase), rising as it breaks and fading by `sea_glow_fade` behind it; each piece of each crest breaks in moments of its own by a draw whose share follows gusts of wind about 50 m across that drift over the sea, so the breaking crests gather in groups with dark sea between.
The sea's pixel reads the energy at its place at rest (t19) and turns it into light (`SeaGlowLight`): none under a small energy, then a ramp from a deep blue through cyan to the set's white-cyan core, which only a high energy reaches (about a fifth of the coast's lit water turns toward it, a twentieth is white); a grain of soft sparkles in two grids, drawn again seven times a second, multiplies the energy with a mean of 1; farther away its cells double by octaves (the two nearest mixed) so a sparkle stays a few pixels across, and its contrast falls an octave at a time (`SeaGrain`); the energy read under the surface along the view adds a soft blue glow that slides against the surface. Past 20 m from the eye the glow fades, to half 50 m farther (`SeaGlowAway`), so the far glow is fainter than the near and goes into the night's haze.
Where a crest of the swell has just passed something standing in the water (the depth behind the water is shallow: posts, hulls), it flashes and fades by the same `sea_glow_fade` (`SeaHit`, the time since the crest from the swell's phase).
The faces just over lit water (quay walls, posts, hulls) take its light, the water read 0.3 m in front of them with a quarter of the flash of a crest meeting them, at the waterline and falling by e over 0.18 m up (`SeaSpillAt`, in the scene's pixel); the bloom gives the halo. The plain view (L) has no glow.
Timed as `sea` in the title bar and in `tools/perf.ps1` (the step); the pixel's part is in `water`.

### Sky

`shaders/sky.hlsli`, read by `PSSky`, marches the ray through a layer of cumulus 1.2 to 2.4 km up (`SkyCloudMarch`): 12 samples find the first point inside a cloud and six halvings set it on the surface.
The shape (`SkyCloudShape`) reads two tiling 3D noise textures made at start-up (`render/CloudNoise.h`, 64^3 Perlin-Worley and Worley, 32^3 Worley detail): base, cumulus height gradient, coverage remap by a weather map, detail eroding the edge into billows.
The light there is the sun left after the cloud toward it (Beer-Lambert, `SkyCloudDepth`), with three octaves of multiple scattering (`SkyCloudLightShare`) and the powder term (`SkyCloudPowder`); `SkyCloudSteps` cuts it into the toon steps lit and shade; the march also returns how deep the ray goes into a cloud (the most of the shape over the samples, held at the skin), a field that runs on across the silhouette, so the silhouette too is cut one pixel wide (Samples).
Round a low sun the rim is a band three pixels wide inside the silhouette (the march's field over its change per pixel), where the base shape's gradient normal faces the sun across the ray and a two-lobe Henyey-Greenstein phase is strong; it takes the set's `sky_cloud_rim`, divided by the exposure.
The set's `sky_cloud_cover` is the coverage of the layer, grouped by the weather map; at 0 (the two nights) the march is skipped. The sea mirrors the layer with 6 samples.
Low banks come from 3D value noise read on the direction round the horizon (no seam), squashed upright and lit by reading the density again toward the light.
Stars come from a hashed grid of cells on the ray, each star drawn at its direction on the sphere with a hashed size and tint, with a falling star per hashed period, as strong as the lighting set's `stars` (the clear night).
A low sun gets rings of white, cream, peach and pink round it (`SkySunRings`); the overcast of the rain lays a slate deck in four steps over the whole sky (`SkyOvercastDeck`, 2D value noise on a plane 900 m up).
`SkyContent` in `atmosphere.hlsli` puts it together for the sky and for the sea, which reads it along the reflected ray.
Under the horizon `PSSky` draws the far sea past the sea's grid (Waves of the sea) and leaves the rest to the grid.
Pure functions, run as C++ by `test_style.cpp`.

### Rain

`shaders/rain_drops.hlsl` draws the rain of B: instanced quads made from vertex ids, fixed in the world, kept off by the shelter read from the moon's shadow map.

### The last pass

`shaders/post.hlsl`, `render/ModelsPost.cpp` and `render/Grade.h` grade the picture onto the screen.
Every pass above draws into one float picture (`R16G16B16A16_FLOAT`, the two pictures of the ripple too) with its light as it is, a lamp several times 1; nothing is graded on the way.
Alpha holds the moment whose grade a pixel takes (`gradeMoment` of cbuffer Frame: 0 A, 1 B), kept by every blended pass (the water, halos and rain leave alpha alone), because the ripple shows both.
One full-screen triangle then grades each pixel: the exposure, the style's contrast, saturation, highlight-to-grey and vignette (`StyleGrade`), the soft shoulder, and an ordered dither against bands on eight bits.
At the ripple's soft edge the two grades are mixed by alpha.
Why: in eight bits a lamp and a sunlit wall are both near 1, so a bloom could not tell them apart; the halos, added before the shoulder, also keep their hue.
One pass, timed as `post`.
With `[render] smaa` (1; 0 off, read at start) the grade goes into a picture of eight bits instead of the screen, and `render/Smaa.cpp` draws SMAA 1x (`shaders/smaa.hlsl` over `third_party/smaa`) from it onto the screen before the overlay: luma edges of the gamma bytes (R8G8), blend weights by the search and area tables (RGBA8), then each pixel mixed with its neighbours in linear light; timed as `smaa`. It catches the stairs of cuts whose input jumps between pixels (a cloud's rim against its body), which `AAStep` cannot widen; `--shot` reads the back buffer after it and after the overlay.

### Bloom

`PSBloomPrefilter`, `PSBloomDown`, `PSBloomUp` in `shaders/post.hlsl`, `Models::DrawBloom`, `render/BloomSettings.h`, `[bloom]`; DESIGN 6.3.
Before the grade, the float picture times the exposure is cut at a threshold of luminance with a soft quadratic start (`knee`) into half its size.
The threshold is the set's (`bloom_threshold`, chosen by the picture's alpha), because the evening is a bright picture and the night a dark one.
The threshold is of luminance, so the peach sky of A, high in red alone, does not glow all over.
The four taps of that first step are averaged with weights 1 / (1 + luminance) (Karis) so a lamp one texel wide does not flicker.
Four more steps halve it (the dual filter of Kawase: the middle and four diagonal taps of the bilinear sampler).
Then each level is brought back up as a tent of eight taps and added to the one above times `radius`.
The half level ends as the sum of all five, divided in the grade by 1 + r + ... + r^4 so the strength does not change with the radius.
The grade adds `strength` of it, pulled by `tint` toward the hue of the moment's light (the sun or moon of the picture's set, at a luminance of 1).
Levels in `R11G11B10_FLOAT` (no alpha, no sign: 32 bits a texel).
Off in the plain view (L).

### Halos

`HaloPS` in `shaders/atmosphere.hlsli`, `HaloScatter` in `shaders/lighting.hlsli`, `Models::DrawHalos`, `town::AddHalos`, the set's `halo`, `[lighting] halo_core`; DESIGN 6.3.
After the water, a sphere is drawn round each of the 36 nearest lit lamps, only its back faces, so each pixel of it is drawn once whether the eye is outside or inside.
The pass reads the depth at one sample of `CopyForReflection` at t4 and needs no depth test, because the shader ends the glow at the first surface itself.
For the ray of a pixel it sums the light the air scatters from the lamp, 1 / (core^2 + r^2), from the eye to the surface.
The sum has a closed form (an arctangent), scaled so a ray straight through the lamp with nothing behind it gives 1; the core is added to the distance so the lamp's own glass does not hide its heart.
A post or a body in front of a lamp ends the sum before it reaches the lamp, so the glow is never drawn over it; the glow fades to 0 at the sphere's rim.
A lamp that flickers moves its light and its halo together (`LampFlicker`).

### GPU time

`render/GpuTimer.h` keeps timestamp queries in a ring of four frames, never waited on; the times are shown in the title bar and read by `tools/perf.ps1` (`sky` is the sky's pass with the far sea).

## Materials

A model drawn with a material is a textured shape (`TexturedVertex`: place, normal, uv, with its own layout and `VSTextured`), its material and its place (`MaterialModel`).
The sizes of the vertices are in [Conventions](CONVENTIONS.md), Rendering.
The fields of a material are those of glTF, so the cooker of the characters can copy them.

### Colour textures

`render/TextureCache` reads each file once through WIC (the key folds slashes and case, as Windows does).
It uploads it as `R8G8B8A8_UNORM_SRGB` with a full chain of mips made by `GenerateMips`, which on an sRGB texture averages in linear light.
Sampled wrapped and anisotropic (t6, s3).
A material without a texture samples a white texel.

### The material pass

`ModelsMaterials.cpp` draws after the objects, material by material: its raster (culling off when two-sided), its cbuffer (b4: factor, cutoff, the face's sphere) and its texture are set once, then its models are drawn.
`PSTextured` multiplies the colour by the texture, draws a cutout texel's edge by alpha-to-coverage (Samples), turns the normal of a back face round, and shades as `PSMain`.
In the shadow pass an opaque material draws depth only; a cutout one runs `PSCutoutShadow`, so a leaf casts the shadow of the leaf.
A skinned MToon material is lit by `PSCharacter` (Skinned characters), every other material by `PSTextured`; the shading `face` lights it with the normals of the face's sphere.

### The material test

The flag `--material-test` ([Build](BUILD.md), Build and run) adds the test objects of `data/test/materials.ini`, with textures written by `tools/test_textures.py`.
Without it the town draws no test object, and `tools/same.py frame` proves the town unchanged.

## Skinned characters

The game reads no glTF.
A character (.vrm from VRoid, or .glb) is cooked offline by `tools/skin/cook.py` into the game's own file (`.dls`) and its colour textures; the format is written down in the cooker's header, and `render/SkinModel` reads it.

### The cook

The cooker reads every skinned mesh, skin, material and embedded image.
The joints of all skins go into one list, parents first, the nodes between them folded into each joint's place in its parent (`localBind`), with glTF's inverse bind matrices.
One mirror turns glTF (right-handed) into the game's space (left-handed): x for VRM 1.0 and plain glTF (the figure faces +Z, the game's forward), z for VRM 0.x (it faces -Z).
The mirror reverses the corners of each triangle, so the second and third are swapped to stay clockwise in front.
Four weights a vertex, as bytes that sum to exactly 255.
A figure outside 0.2 .. 3 m tall is refused (`--scale`).
Every material is a character's; one whose name has a word starting with `Face` or `Eye` (VRoid's names) is the face.
The file carries the face's sphere: the middle of the box round its vertices at rest and the joint that carries most of their weight.
Version 4 of the file holds what the character shader, the expressions, the springs, the gaze and the tights need: the MToon part of each material, normal maps, the tights' mask, each expression, the spring chains with their colliders, and the look-at; the game refuses any other version.
Tangents are worked out offline (Lengyel's method, made square to the normal), since derivatives on screen break along UV seams.
An expression is stored as the moves of its vertices (its morph targets times their weights, summed), one sum per expression for the game.
A spring joint carries the place of the next node of its chain, so the tail nodes, which no skin holds, need no joint.
`SkinModel` reads and keeps all of it; the drawing uses the MToon part, the tangents (The light of a character), the expressions (The face), the springs (The springs) and the look-at (The gaze). A file of another version is refused (the log says to cook it again).

### The pose on the CPU

`render/SkinModel.h` uses row vectors, as DirectXMath does: `global(j) = turn(j) * localBind(j) * global(parent)`, `skin(j) = inverseBind(j) * global(j)`; at rest every skin matrix is the identity.
All joints of the model are kept (up to 256); a pose turns the ones it names, the rest stay at rest.
A joint's own axes are not the model's (VRoid's hips lean, its thumbs are rolled), so a turn meant round a model axis is first said in the joint's axes by the turning rows of its inverseBind (`TurnInModelSpace`).
The base pose (`RelaxedPose`, for a character without clips) turns each upper arm 70 degrees from its T-pose line toward model -Y round the cross product of the two, and bends each forearm 12 degrees toward the front.
The bone's line comes from the rest places of two joints, so neither the side nor the joint's axes need be known.
`JointPlace` gives where a joint is in a pose (its rest place times its skin matrix).

### The skinned pass

`ModelsSkinned.cpp` draws after the material models, in the picture and in the shadow pass.
A model's joint palette goes into cbuffer Joints (b5: 256 `row_major float3x4`, 12 KB) and its world matrix into cbuffer Object.
Then each part is drawn with its material through the same `BindMaterial` as the material models, so a cutout part casts the shadow of its cut.
`VSSkinned` (`shaders/character_pass.hlsli`) blends the four matrices of a `SkinnedVertex` (position, normal, tangent and UV, joints `R8G8B8A8_UINT`, weights `R8G8B8A8_UNORM`), hands the moved vertex to `VSTextured` and turns the tangent by the blend and the world matrix.
The palette is a constant buffer: 12 KB fit easily in 64 KB, it needs no view and is written like every other cbuffer.
A structured buffer pays only past about 1300 joints or for many characters in one instanced draw.

### The face

`render/CharacterFace.h` keeps the weight of each expression of a character: the face set by name (`SetFace`, fading in as the one before fades out), and the blink.
The blink runs by itself every 2 to 6 seconds, from a small generator of the face's own, so the same seed gives the same blinks.
VRM 1.0's rules apply: a binary expression shows 0 or 1, and an expression that overrides the blink, the look-at or the mouth holds them at 0 or weakens them by its own weight.
When the weights change (a blink, a fade), `SumMoves` adds up the moves of the expressions that show, one float4 a vertex, and `Models::SetSkinnedMoves` sends them to the model's buffer at t13; `VSSkinned` adds a vertex's sum to its rest place before the skinning, found by `SV_VertexID` (the draws use no base vertex).
The sum on the CPU costs less than its upload while one or two expressions show at a time; a list of moves per vertex with the weights in a cbuffer would pay only for many mixed expressions, such as lip sync on every line.
`--skin-face NAME` shows an expression on the test figure.

### The springs

`render/SpringBones` swings the spring chains (hair, tie; a skirt whose springs the cloth took moves as cloth, below) on the CPU each frame by the formula of VRM 1.0, after the clips and the foot IK and before `SkinMatrices`, so their turns go to the GPU in the same joint palette.
Each tail is kept where it was the last two steps, in the space of its chain's centre joint (the spec's `center`; VRoid names the figure's root for every chain), so walking and turning give no inertia and only the body's animation swings hair and skirt; a chain with no centre keeps its tails in the world.
The step itself is made in the world: the next place is the last plus its motion less the drag, plus the pull back toward the bone's direction at rest (stiffness) and gravity, set back to the bone's length; the joint then turns by the shortest turn from its rest direction to the tail.
A collider keeps the tail out at the nearest point that also keeps the bone's length, where the bone's sphere meets the collider's; a capsule is the ball round the nearest point of its axis.
One push can leave the tail inside: a capsule further along its axis, or another ball that overlaps the first (the balls of an arm), so the pushes go round all the chain's colliders again, four rounds at most.
VRoid's hair joints hit at 0.1 to 1 cm while their strands lie 1 to 3 cm round the bone, so the cooker widens the hit radius to the strand's own thickness, never past the room at rest, and puts a ball in each ear for the hair (`tools/skin/cook.py` Hair): a swinging strand keeps its thickness off the head, the ears and the collar, and the hair at rest stays where VRoid put it.
The chains are swung parents first, each against the pose as the chains before it left it, so a chain hanging from another's joint follows its swing.
The springs step at a fixed 60 Hz, as many steps as a frame's time holds and the rest carried on: the inertia is a step's motion less the drag, so steps of another length would swing them otherwise (at 240 Hz a skirt settled twice as fast as at 60).
A frame is held to 1/30 s, and a frame of 0 s (a map open) takes no step.
A jump of more than 2 m in one frame, a pose that is not a number, or first person (the body not animated) sets the tails at rest instead of swinging them across the island.

### The skirt as cloth

`render/Cloth` moves the traveller's skirt as cloth in place of its six spring chains, whose gaps let the hands through (DESIGN 6.7).
At load `BuildSkirt` takes the part the springs called "Skirt" move (one run of vertices), welds its vertices by place into particles (381) and pins those the skirt's joints carry less than 2 % of (the waist band); `RemoveSprings` then takes those springs out.
Each frame, after the springs and `SkinMatrices`, the cloth steps by XPBD in substeps of 1/480 s (`[cloth] substeps` in 1/60 s), one iteration each, every substep reading the body blended from the last frame's to this one's at its time.
A substep predicts each free particle by its velocity and gravity, sets the pinned ones on the body, then solves.
Each link is solved once: stretch along every edge, bending between the far corners across every shared edge, a fold at every crease, a long-range attachment to the nearest pinned particle (no further than the path along the cloth at rest), a tether to the skinned place (`[cloth] max_distance` times the skirt weight), a backstop over the body, and the capsules of the thighs, forearms and hands.
The capsules come last so a hand always wins; the velocity is what the step did.
The compliance of a link makes it a spring whose stiffness does not depend on the step; one iteration a step keeps no lambda, as it is always 0 at the start of the only iteration.
The links are split into colours that share no particle (`ColourLinks`, greedy: 9 colours of stretch, 8 of bend).
A bend link keeps only the distance between two far corners, which a crease folded through itself keeps too: pressed by gravity, a pleat's narrow under-strip turned over and showed its back (about 20 triangles at the idle).
At each crease (the two triangles more than 45 degrees off flat; 171 on the skirt) a fold keeps the signed volume of the four corners, `((b - a) x (c - a)) . (d - a)`, at least 0: an inequality of compliance 0 whose gradients are the triple product's (`SolveFold`), in 5 colours of four particles each (`ColourFolds`). No triangle turns over since.
A soft pull to the skinned shape, and thigh capsules kept off the cloth at rest, were tried first and left the turned triangles (a pull stiff enough to hold them holds the whole skirt).
The skirt is skinned mostly to the hips and the body under it to the legs, so the idle's leg moved back pushed the buttock 3 to 4 mm through even the skinned skirt, above the top of the thigh's capsule: a dark mark on the back.
The backstop finds, once, under each free particle along its inward normal the outermost vertex of another part that faces the same way (144 of the skirt's particles), skins it with its normal each frame, and keeps the particle over its plane by `[cloth] thickness`, or by the gap at rest where the cloth sat closer.
A capsule big enough for the buttock would have pushed the whole skirt out; the body's own vertices have its shape.
The cloth lives in the figure's model space, as the springs keep the figure's root; `[cloth] inertia` of the body's move in the world is put back on the free particles each frame.
A drawn vertex takes its particle's place and the skinned normal turned by as much as the cloth turned the surface there (the turn between the sums of its triangles' normals on the body and on the cloth), so the hard and soft edges of the pleats stay and the waist band shows no seam; `VSSkinned` reads them from t15 for the run named after the palette in cbuffer Joints.

The GPU solves it (`[cloth] gpu 1`; `render/ModelsCloth.cpp`, `shaders/cloth.hlsl`): one dispatch of one group of 512 threads before the first pass that draws the figure, a thread a particle, the particles in groupshared memory for the frame, a group barrier between two colours, so the order is the CPU's.
The CPU works out the body (targets, capsules, the schedule, the skinned normals: `Cloth::Update` with `solveHere` false).
`[cloth] gpu 2` solves on both and starts the GPU from the CPU's state each frame, and logs the largest difference (7e-7 m of a place, 3e-4 of a normal); `gpu 0` solves on the CPU, `[cloth] on 0` keeps the springs.
The cost on the test machine: 0.31 ms a frame on the CPU alone; with the GPU, 0.04 ms on the CPU and 0.14 to 0.16 ms on the GPU (`GpuTimer::kCloth`, logged every 600 frames).
`tests/test_cloth.cpp` checks the build, the constraints, the capsules, the substeps at three frame rates, inertia, the resets and the schedule.

### The gaze

`render/CharacterGaze.h` turns the eyes toward a target (VRM 1.0 look-at of the type "bone"; VRoid writes no other).
The angle to the target is found from the look-at's offset in the head, in the head's frame as the pose has turned it, so a turned head or a turned figure with the target ahead of it turns no eye.
Each eye turns by the spec's range maps: the angle held to the map's input range and scaled to its output, by the inner map toward the nose and the outer map away from it, round the model's axes as they are in the eye at rest (`TurnInModelSpace`), after the springs and before `SkinMatrices`.
The look-at sets the eye's turn in place of the clip's, as VRM does; past 90 degrees to the side the turn fades, gone at 120, so the eyes come back ahead for a target behind the head instead of flipping from one side to the other.
The figure of `--skin-test` looks at the camera; its eyes turn only when it has `leftEye` and `rightEye` joints, as a cooked character given by `--skin-file` has and the committed test figure has not.
The traveller has no target yet.

### The props

`render/CharacterProps.h` gives a figure a rigid prop (a lantern in the hand, a bag on the hip): `AttachProp` adds the prop's mesh to the character's own after the model is read, every vertex held by one joint at full weight, with a part and a material of its own.
The GPU skinning then carries it with the joint, and the character's draw gives it the figure's light, shadow and outline; a draw of its own with the joint's matrix each frame would have needed a second path through `Models` for the same result.
The prop is placed by an offset in the model's axes at rest from where the joint is at rest, so a VRoid joint's own turned axes never enter it, and is taken into the space the mesh is bound in by the joint's inverse bind matrix, so a file bound in another pose still holds it at the joint.
`--skin-prop JOINT` hangs a test box under that joint of the figure of `--skin-test`.

### The light of a character

`PSCharacter` (DESIGN 6.7, `shaders/character_pass.hlsli`) lights an MToon material by the formulas of VRM 1.0 (`shaders/character.hlsli`, tested as C++ by `tests/test_mtoon.cpp`).
The cosine to the sun or the moon, moved by the shading shift, picks between the lit colour (the base colour) and the shade colour through a ramp as narrow as the toony factor makes it (`MToonShading`); the shadow map and the clouds turn a point to its shade colour.
The sky light is added on the lit colour, made even in every direction by the GI equalization, then the lamps in their smooth fall-off, the fog (`ThroughAir`) and the last grade.
VRoid's emission (the hair's highlight) is lit like the surface under it, so nothing glows at night away from a lamp; the matcap and the parametric rim are added times as much of the falling light as the rim mix says.
Every light keeps only `[character] light_hue` of its hue (`LightHue`): a figure is partly tinted by the moment, and the skin stays a skin colour.
The face and the body keep the same share, so no seam shows at the jaw.
The normal map bends the normal in the frame of the cooked tangents; the face is lit with the normals of its sphere instead, moved with the head (`FaceCentre`), so its shadow is one clean shape.
`render/CharacterLook.h` makes cbuffer Toon (b7) from the cooked values; the textures are t8 .. t12, the normal map and the outline's mask read as plain numbers, without the sRGB curve, through `TextureCache`.

The outline is drawn after each figure: the parts that `DrawsOutline` names are drawn again by `VSOutline`, pushed out along their normals by a width that grows with the depth, so that it stays `[character] outline_px` wide at 1080 lines near and far, times the G of VRoid's outline width texture.
The front faces are culled, so only the back of the larger copy shows round the figure (an inverted hull); its colour (`PSOutline`) is the lit colour under it times `outline_shade`.
The blended eyes, brows and lashes get no line, and of the face's materials only the one with VRoid's width mask, which keeps the line to the jaw.

The tights (DESIGN 6.7) are drawn by `CharacterTights` over the skin of a body whose material has their mask at t14; VRoid paints tights into the body texture, so the body is exported without them (bare legs) and the game draws them.
The mask is made by `tools/skin/tights.py` from two exports of the body texture, the legwear as it is and the socks hidden: where they are, VRoid lays the legwear's flat colour `C` over the skin by their opacity, so `legwear = bare + a (C - bare)` gives `a` by least squares over the channels, `C` being the most common colour where the two differ.
R is where they are at all, G how much thinner than their thickest they are (the stretch, painted further by hand), and `cook.py --tights` puts the mask on the body's material (`..._Body_..._SKIN`).
The skin is lit as skin and the tights as a figure is, their colour and its shade through the same ramp, mixed by an opacity that is `[tights] facing` where the leg faces the eye, thinned by the stretch, and closes toward the leg's edges as the slant path through a thin layer, 1 - (1 - opacity)^(1 / N.V), bent by a soft knee from 2 `edge` - 1 toward `[tights] edge`, short of 1 (`TightsOpacity`).
The knee leaves no corner, which drew a line down the leg's sides that followed the camera.
A sheen runs down the leg (`TightsSheen`): the threads, the texture's up, which VRoid lays along the leg, smear a highlight along them, so the leg shines as a polished cylinder does, in a line where the normal faces the half vector's part across the threads.
A weave moves the opacity a little around itself close up, its swing no larger than the room left under 1 (`TightsCover`, so it never passes 1 and the average stays the opacity; near `edge` it swings the rim a little under and up to 1).
It fades out once its finest stripes (the diagonals of its checkerboard, measured on the screen as the change of u + v and of u - v) are under 4 pixels, gone under 2, where they would only shimmer (`TightsWeave`, `TightsFootprint` from `ddx` and `ddy`).
Under them the sun's ramp is softer (`TightsToony`): the skin's toony 0.9, a ramp 0.2 wide in cosine, lowered by the mask's R toward `[tights] toony` (0.5, a ramp 1.0 wide), so a low sun no longer lays the step down the side of the round leg as a line that shows through them.
The lamps' ramps and the outline keep the material's toony, and the value rides in `toonEmissive.a`, a spare component of cbuffer Toon, so it keeps its nine float4.
The outline over them is the skin seen through them at that `edge`; the values are in `[tights]` and come back on F5 with `[character]`.

The contact shadow (`ContactShade` in `PSMain`, `character_contact_*`, the feet sent as `contact` of cbuffer Frame) darkens the ground round the feet by one amount, as the occlusion map does, so what is left is the sky's colour.
The shadow map is too coarse to show where a shoe meets the ground.
In first person no figure is drawn and the radius is 0.

### Clips

Clips (DESIGN 3.11) come from Mixamo (FBX, in place, 30 fps), kept outside the repository and never committed with `build/skin/player.dla` (Mixamo's terms).
Blender reads them (`tools/skin/clipdump.py`, which only writes the bones' world matrices), and plain Python retargets them (`tools/skin/clips.py`, the `.dla` format in its header).
The two skeletons rest in T-poses with different joint axes, so a local rotation cannot be copied.
What they share is the world turn from rest to the frame, `D = S0^T S(t)` (row vectors), put on the VRM joint's own rest, `G(t) = G0 D`, and said in its own axes as `turn = G G(parent)^T localBind^T`.
The hips' rise is scaled by the ratio of the two hips heights; the cooker measures the metres of a loop from the planted foot.
A faithful copy keeps a stance made for Mixamo's proportions, so a small table (`POSE_FIX`: clip, joint, one of the figure's axes at rest, degrees) puts a fixed turn on a joint in every frame, before its clip turn (`turn' = G0 R G0^T turn`); the idle's left leg comes in and both knees straighten.
The catwalk idle and walk are made for high heels (the planted foot 32 degrees steeper than at rest), so the same table turns both feet of those clips back, and the figure in flat shoes no longer stands on tiptoe.
The same clips hold the hands at the sides of the legs, sunk 5 to 8 cm into the VRM figure's fuller thighs, where the skirt's cloth was pushed both ways at once; the table turns the upper arms of the idle, walk and run 8 to 13 degrees out, so in the idle and walk the hands keep 1 to 3 cm from the thigh capsules (the run's hands still brush the thighs' fronts for a few frames).
The clips on the ground then get one shift of the hips' rise each, which puts the lowest foot of the whole clip (ankle or toes, over its height at rest) on the floor: no foot hangs over it or sinks into it.
The Character Arm-Space slider of Mixamo's download narrows the arms to the figure's body.
The sprint is Mixamo's Fast Run (a 24 degree lean from hips to head); the table stands its back 8 degrees up, near the run's 15, and takes the forearms out of the middle of the chest, so the change from the jog keeps one style.
After the correction the walk and run get a style (DESIGN 6.7; `STYLE_SCALE`, `STYLE_FIX`, `STYLE_SWAY`): a joint's swing kept at a share s of itself round the loop's mean quaternion m (`slerp(m, q, s)`), a few more fixed turns, and the hips rolled round the figure's ahead by `-A sin(2 pi (f - sync) / frames)` with the upper legs turned back by the same angle, the spine by 0.6 of it, and the hips lowered by what the roll lifts the higher foot; the loop's metres are measured after it, so the walk's loop is 0.77 m (1.02 before) and the run's 2.15 (2.77).
The feet of the walk, the run, the sprint and the start are then set on two lines (`TRACKS`, `tracks`): each ankle across at its line plus half of the clip's own motion across, never nearer the middle than half a sole and never with the toes over it, the foot turned round up so its toes point a few degrees out on the ground, and the leg solved as two bones with the knee bent the way the foot points.
Each character, by the name of its `.dls`, then has its own share of the sway and rows after `STYLE_FIX` (`CHARACTERS`, `style_of`); a character without a row gets the style alone.
The game (`render/SkinClip.h`, no Direct3D) slerps round the cycle and weighs the gaits by speed (`WeighGait`).
The body's paces differ from the clips' own speeds, so the weights are anchored at the paces (`ClipGait::SetPaces`) and each pace shows its own clip whole.
The gaits share one cycle, moved by the metres the body moved, so a planted foot stays put.
The cycle is sampled through `HeldCycle` (`[motion] gait_hold`, 0.3): `c - h / (8 pi) sin(8 pi c)` runs at 1 - h at the two strikes and the two passings and at up to 1 + h between, so the key poses hold a moment and the swing between them is quicker; the clip's planted foot then strays at most `loop h / (8 pi)` (2.6 cm in the run) from the even cycle's, inside the foot lock.
In the air the cycle stops, so a landing comes down in the stride it left with.

### States and inertialization

`render/ClipStates.h` (no Direct3D) holds seven states over the clips: four here, and the three moves below.
Ground is the speed blend.
Air is Mixamo's jump while rising and its falling idle (a loop) while falling, mixed by the vertical speed.
The jump (Jumping In Place) is played once from its take-off, which `tools/skin/clips.py` finds and writes as the sync frame: after the deepest crouch, the first frame the lower foot is 2 cm up; the crouch before it belongs to the ground.
When a clip of the air is not cooked, its pose is built in code (`BentPose`: a bone turned from its line at rest toward a direction in model space).
Landing is the ground's pose with the hips sunk by `Player::LandWeight` (`landing_dip`).
Keys going down from a stand add a push to that dip (`ClipStates::PushDip`, `push_dip` 0.025 m over `push_seconds` 0.2 as sin^2, no speed at either end); the foot IK keeps the feet, so the knees bend as the body sets off.
Clamber is a pose built in code.
A jump enters the air at once, a fall only after `air_delay`, so the lip of a step is no fall.
Every change is an inertialization: the new state's pose is shown at once, plus each joint's offset from it to what was shown at the change (a turn about one axis, and metres for the rise), and the offset dies out over `fade_seconds` (`land_fade_seconds` into a landing) along `InertialOffset`.
That curve is a polynomial of the fifth degree that starts at the offset with the speed it was changing at over the frame before and ends at 0 with no speed and no acceleration; an offset at rest dies out as 1 - smootherstep, a speed away from 0 is taken as none, and a fast one toward 0 ends it sooner so it never overshoots.
A change in the middle of a fade takes its offset from what was shown, so nothing jumps.
The first frame shown after a change is already one frame along that curve; begun at 0, it repeated the pose of the frame before and the figure stood still for a frame at every change.
It replaced a frozen pose slerped toward the new one: the freeze held the old motion still for 0.15 s (a stop began on a pose with no motion in it), and two live states sampled together would cost twice the work and stack when fades overlap; the offset needs one sample of the new state and an axis and two numbers a joint.
The numbers are in `[motion]`.

### Lean

`render/Lean.h` (no Direct3D) leans the back over the state's pose, before the foot IK.
From the body's speed v and the turn of its heading w, the pull toward the inside of a turn is v w and the push along is the change of speed; a body stands against an acceleration a when it leans by atan(a / g), so that angle, times a gain, clamped, is the wished lean (into a turn, forward when speeding up, back when braking).
A spring with damping (`x'' = w0^2 (target - x) - 2 zeta w0 x'`, semi-implicit Euler in steps of at most 1/120 s) follows it; a damping under 1 lets a stop sway a little past.
The lean is shared over the spine, chest and upper chest as a turn in model space (`turn' = G0 R G0^T turn`, as `POSE_FIX`), and the neck and head turn part of it back, so the eyes stay nearer level; the hips and legs are left to the clip and the foot IK.
Its weight is the foot IK's, so in the air it settles upright.
A lean written into the clips was rejected: a clip runs straight at one speed and cannot know the turn the player makes.
The numbers are `lean_*` in `[motion]`.

### Moves: start, stop, turn back

Three Mixamo clips with their root motion kept show the changes between paces: Idle To Sprint, Run To Stop and Running To Turn (Arm-Space 38).
The game moves the body by its own rules, so the cooker takes the clip's motion out of the pose and writes it per frame (`.dla` version 2): `travel`, the hips' metres ahead, never going back, and `heading`, the body's turn round up.
The heading is the mean of the line across the thighs and the line across the upper arms; the hips alone swing 30 degrees each way in a run, and the mean keeps only the turn of the whole body.
It is taken out of every bone's world turn (`S'(f) = S(f) turn(up, -heading)`), so every frame faces ahead.
The start keeps frames 6 to 24 (after its crouch), the turn 22 to 36 (the quick middle of its turn); `POSE_FIX` stands the start's back 16 degrees up and the stop's 15, as they lean 29 to 39 degrees (the run 9 to 17).
The body brakes in a fixed time (`[player] stop_seconds`, 0.24 s): the brake's deceleration is the speed it began with over that time, kept to the end, so the metres left are always `v^2 / (2a)` (`Player::BrakeLeft`; a jog stops in 0.53 m, a sprint in 0.72 m).
The stop is distance matching: each frame shows the clip's frame with as far to go to its end as the body has, so the planted foot stays where the clip plants it whatever the speed was; once the body is still the clip plays on by time and gives way to the idle.
A sprint's brake waits in the gaits until it has no further to go than the clip's 0.79 m.
The start's frame is found by the metres moved since the keys went down, so the stride follows the body's acceleration.
The turn plays by time when the keys point back above 3 m/s; its brake and run back (0.24 + 0.12 s) take a little less than the clip (0.47 s), which plays by time.
The clip turns 95 degrees in those frames, so its heading is stretched to half a circle, and the figure is drawn at the heading it had at the start plus that turn: `ExtraYaw`, the difference from the drawn heading (which turns at once toward the keys), turns the whole figure round up through the hips (`TurnFigure`, `turn' = turn G0 Y G0^-1`, after the pose).
Letting go of the keys cancels a start or a turn; keys again end a stop; every change is the usual inertialization.
The three clips are athletic, their hips sinking up to 0.25 m; the cooker keeps half of a move's drop under the rest height (`MOVE_CROUCH` in `tools/skin/clips.py`, header The crouch): the hips go up as far as both legs reach with 15 degrees of bend, on a curve smoothed under that reach, and each leg is solved as two bones so the ankles stay where the clip put them.
The sprint start's stance foot hangs 3 to 7 cm over the floor in its first frames and both feet leave it for two frames (13 cm), which read as a hop; the cooker lowers a move's hips in any frame where the lower foot is more than `FLIGHT_MAX` (1 cm) up, so a foot of hers is on the ground in every frame.
Motion matching (a search of a large database of motion each frame) was rejected for its size; three clips by distance and time keep each rule one line.
The numbers are in `[motion]` (`stop_from_speed`, `start_to_speed`, `start_still`, `turn_from_speed`).

### Look and idle

`render/Attention.h` comes after the lean and before the foot IK.
`HeadLook` turns the neck (40 %) and the head toward a point: the yaw and pitch that see it from the eyes (`LookAngles`), held to 60 and 23 degrees, eased with a time constant of 0.2 s, and nothing for a point more than 100 degrees round (the head comes back ahead); the eyes then finish the look (`CharacterGaze`, the VRM look-at ranges).
The point is the thing in reach, what E would use (`Things::Reachable`); with none, an idle glance.
`IdleLife` fades in after 0.5 s standing still with no key: the chest turns up 1 degree with a 4 s breath, and every 4 to 8 s (the author's choice) the weight goes over to the other foot (the pelvis moves 2.5 cm over it and tilts 3 degrees up on that side round that hip, the thighs turned back so the legs keep their angles, the back answers so the shoulders stay over the pelvis, the foot lock keeps the feet) or a 1.4 s glance goes to the camera (a third of them) or 46 degrees aside.
The draws come from a fixed linear congruential sequence, so a test and a recorded play repeat.

### Foot IK

`render/FootIk.h` is a layer over the clips.
After the state's pose, the floor under each ankle and toes is asked of the town (`Moments::FloorAt` in the collision moment).
Each foot is lifted or let down by how far that floor is from the body's feet (eased, at most `ik_reach_up` / `ik_reach_down`), and the hips go down by the lower foot's drop and by the landing's dip.
Then each leg (thigh, shin) is solved as two bones by the law of cosines (`SolveTwoBone`): in the triangle hip, knee, ankle with sides thigh, shin and the reach, cos A = (thigh^2 + reach^2 - shin^2) / (2 thigh reach) is the angle at the hip.
The knee bends the way the clip's thigh faces it (the thigh's front at rest, turned with it), so a leg nearly straight bends forward however its target lies.
The thigh and shin are turned onto the new knee and ankle (`TurnFromTo`, said back in each joint's own axes through `turn = global (localBind global(parent))^-1`), the foot keeping its turn in the model.
Its weight fades with the states (off in the air and a clamber); over `ik_swing_speed` only the planted foot is moved (the author's choice).
A foot fully planted in the clip is held where it was put down in the world, so the stride never slides when the clip's speed or turn differs from the body's (the gait cycle already runs by metres moved, which matches the stride to the speed; the lock takes out what is left, in a blend of two gaits and in a turn).
Planted is low and still: the clip's ankle under 5 cm over its rest height and moving under `ik_lock_speed` (0.5 m/s) in the world, its place a frame ago and now put in the world at the present heading so the figure's turn is no motion; held by height alone, the walk's low swing and its sliding heel strike were pinned and the knee bent or pulled straight until the release let it spring back, a twitch at every step.
It lets go when the clip lifts or moves the foot or its ankle is more than `ik_lock_release` (0.10 m) from the held place, and goes back to the clip's ankle in `ik_lock_return_seconds` (0.10 s, 1 - smootherstep), shown to its end before the foot is held again; a jump of the body past three times that (a respawn) lets go at once.
It also lets go before the held place stretches the leg (`Overreached`): the hip 5 mm further from it than from the clip's ankle, or further than the reach that keeps 10 degrees of knee bend, `sqrt(a^2 + b^2 + 2 a b cos 10)` for thigh a and shin b; the way back starts from the share of the held place the leg reaches, found by halving.
Nearly straight, a leg turns millimetres into degrees (a bend b shortens it by about b^2 / 8 of its length): 2 cm let the sprint's push-off be pulled 9 degrees straighter than the clip in one frame, 5 mm 3 degrees, with the feet held as long.
The hips go down further where a leg would still be straighter than that to reach its target (hips held over a lower floor), at once on the way down and eased by `hipsSeconds` back up.
A turn on the spot (under 0.5 m/s) makes the steps: a held foot also lets go once the figure has turned `ik_step_turn` (45 degrees) over it, and while the clip still plants it its way back is a step of `ik_step_seconds` (0.3 s) lifted 5 cm at its middle (`sin^2` of the time, at rest at both ends); a foot lets go by distance or turn only while the other is held, so the steps take turns and both feet are never up; under 45 degrees the feet stay and the body turns over them.
Checked in a played run (a jog, a stop, a walk, the knee of the clip and of the IK logged a frame at a time): the frames with a knee pulled under 4 degrees where the clip bends it over 10 went from 12 in the jog and 7 in the walk to none, and the IK's own kink in the knee's curve over the clip's (its second difference) from 25 and 23 degrees to 8 and 5.
The drawn heading turns toward the keys as `1 - exp(-22 dt)` of the error, capped at `[motion] turn_rate_max` (720 degrees a second, `TurnHeading`), so a key at a right angle or behind turns the figure over about 0.15 s instead of in two frames.

### The test figure

`tools/skin/figure.py` writes and cooks a small test figure (`data/test/figure.dls`), which `--skin-test` stands in the town; `--skin-file` puts a cooked character in its place ([Build](BUILD.md), Build and run).
`tools/skin/tests` (the cook and the retarget), `tests/test_skin.cpp`, `test_clip.cpp`, `test_clipstates.cpp`, `test_footik.cpp`, `test_face.cpp`, `test_gaze.cpp`, `test_spring.cpp`, `test_prop.cpp` and `test_cloth.cpp` check the maths.
Without the flag `tools/same.py frame` proves the town unchanged.

### The traveller

`[player] skin` (default `build/skin/player.dls`; `--player-skin FILE` overrides it) is the only traveller.
The model and its clips are never committed (the VRoid file is the author's), so a fresh clone reads the committed test figure in its place, logs one warning with the cook command ([Build](BUILD.md)) and runs either way.
`Gpu::Init` works out its base pose.
Every frame `AnimatePlayerSkin` poses it, and `PlacePlayerSkin` sets its world matrix from the feet and heading of the body (yaw 0 faces +Z).
Its height is the cooked one (the eyes at 1.55 m, the body's eye height, so nothing is scaled).
The torch shines from a fixed point ahead of the right shoulder.

## Device recovery

When `Present` reports a lost device, `TownSession::RecoverDevice` destroys the `Gpu` object and builds everything again on a new device, at most five times.
The static batches are baked again from the town then: `Models` keeps no copy of them on the CPU, only their squares.
The town, the body and the camera live outside it and survive.
The texture cache dies with `Models`; `Gpu::Init` adds the materials, the skinned test figure and the traveller again, and the files are read again from disk.
F9 runs the same path for testing when `--reset-key` or `[debug] device_reset_key` allows it ([Build](BUILD.md), Keys).

## Hand-made art

The generator is the blockout, the collision and the far town; the near town is modelled in Blender and cooked into the town file ([Build](BUILD.md), Making a piece of the harbour).
The art carries no collision, and its axes and winding are those of [Conventions](CONVENTIONS.md), Hand-made art; the plan's own solids of what a piece replaces stay as colliders, already proven by `route`.

```text
dlmap export-area AREA        the town as built, as .glb: the reference layer modelled over (town/area.py)
art/AREA/look.py              the source of every piece, written with bpy on the plan's numbers; no .blend is kept
tools/art/export.py           in Blender: checks the conventions, unwraps the mapped meshes, bakes occlusion, writes PIECE.glb + PIECE_ao.png
tools/shots.py                the piece as the game draws it: the Release exe's --shots from its views (spec.ART views), A and B, on one sheet
town/art.py                   without Blender: reads the pieces into the island's axes, packs the maps into the town's one map
dlt.py, scene/TownFile.h      the town file: the art meshes and the colliders
```

### One shape, two users

A hand-made building has its solids written once, in `tools/map/island/solids/`.
A module there turns spec's numbers into blocks (role, what, extent) and imports nothing but spec, so the generator (which emits them as `Kind::Collider`) and the look script (which draws stone and timber on them) read the same shape.
What recurs on fronts is a part: `solids/parts.py` for the blocks that are walked on or stop the body, `art/harbour/parts.py` for its drawing, both from one dict in spec.
B is a part's `age`: "fallen" leaves no solid and draws the scar, the stubs and the debris; `missing` is a share of small pieces gone.

### What the plan keeps

`spec.ART` names what each area's art replaces (houses by tag, arches, flights, pieces, bollards and lamps by x) and its box (`area`).
The plan keeps their footprint, ground cut, sight lines and reach rule; their solids become colliders.
Numbers that the generator computes and spec does not hold (the houses of a row, the arches) are copied in `art/AREA/plan.py`, which `test_art` holds to the plan.
An area may draw its own ground (`spec.ART` `ground`); the generator's ground in that area then becomes colliders, and `test_art_ground_is_the_plans` holds the art's ground to the plan's (DESIGN 7.13).

### Occlusion

Each piece has its own map, baked with Cycles at `spec.ART_MAP` `texel` (about 3 cm a pixel) or at the piece's own coarser `texel_of`.
The bake runs one pass per moment with only what stands in it visible, and grows each island 16 pixels so small mips do not mix in empty space.
The cooker packs the maps into one (`data/town_ao.png`, squares of powers of two in a quadtree), never more than 8192 a side (`spec.ART_MAP`).
The art's meshes share one material for each role and colour.

### In the game

The art meshes go into the static batch (no draw call of their own) with their own normals and their place in the map; every other vertex has -1 there.
The map is read through WIC (`render/Image.cpp`); `Models::CreateArtMap` compresses it to BC4 at load, with mips made on the CPU, sampled anisotropic (t5, s2).
Occlusion scales the sky light and the lamps; the sun takes 35% of it (`[lighting] occlusion_sun`).
Its value is first rounded to the nearest of three flat tones, 1 and `[lighting] occlusion_middle` and `occlusion_deep` (`lighting.hlsli` `OcclusionSteps`), so a face shows 2 to 3 steps.
Without a map a white 1x1 texel of `R8_UNORM` stands in.

### Proven unchanged

The `.glb` and maps are committed and hashed into `data/town.source` ([Build](BUILD.md), Build and run, has `tools/same.py`, which proves a refactor changed no piece).
`test_art` (Python) holds the pieces' roles, normals and box; `test_town` holds colliders solid and not drawn, art drawn and not solid.

## The map tool

`tools/dlmap.py` is the one entry; its commands are in [Build](BUILD.md), The map tool.
It is Python ([Build](BUILD.md), Requirements) and is not part of the game: the game only reads the files it writes.

| Module | Job |
|---|---|
| `island/spec.py`, `land.py`, `terrain.py` | shared numbers; the numbers of the ground; the ground as one height field, made in stages (the rock, the terraces, the sea bed) |
| `island/ways.py`, `carve.py`, `net.py` | the ways drawn by hand, cut into the ground; the net of the walked ways as a graph (reach in each moment over the ways open in its prop state, loops, dead ends); a closed way is kept as data for Part B |
| `island/lots.py`, `world.py`, `finds.py` | houses along the lanes; the island built once; the table of finds, each clue tagged with its thread and its district |
| `island/parts/` | what stands on the ground: houses, the tower, the lighthouse, the harbour (`harbour.py`: the quay, the shut sea gate, the office and the hut), the church square (`church.py`), the questions (`q2.py`, `q4.py`), roofs, props (`scenes.py`, with the marks that are read); `looks.py`: what a thing is drawn as and called on the screen |
| `island/ground.py`, `mesh.py`, `geo.py` | the ground's mesh (a restricted quadtree) and its control map of kinds; meshes of the solids; shared geometry |
| `island/solids/`, `drawn.py`, `sense.py` | solids written once for the generator and the art; the drawn faces a prop is mounted on; the audit of sense (nothing in the air, lines held, stairs) |
| `island/checks.py`, `sight.py` | the checks of the plan; rays over the ground and the buildings |
| `island/palette.py` | the colours of each moment |
| `island/numbers.py` | the measured sizes the design quotes (`dlmap numbers`) |
| `plan/` | the paper plan of platforms, its checks and drawings (`python tools/map/plan`) |
| `town/` | the island turned into the town of the game: materials fitted to the palette, places, the map plan |
| `dlt.py` | writes `data/town.dlt`, and reads it back with the rules of the game's parser |
| `moved.py` | what moved between two builds (`dlmap moved`) |
| `preview/` | a software renderer for studies of shape and sight (not the game) |
| `lint.py` | fails on code that nothing reads |
| `tests/` | the Python tests: island, parts, sense, paper plan, art and areas, palette, what moved |

## Tests

Each file in `tests/` is its own program, built from the command in its header; none needs a window or a GPU.
`tests/run_tests.ps1` runs them side by side, one step a core, the slow `route` first; the commands are in [Build](BUILD.md), Tests.
`test_route.cpp` plays the island with a solver: a flood over cells of one prop state that walks, jumps and clambers.
The evening is flooded from the start on the quay and the storm night from the lighthouse gallery; noon is checked as the evening's copy, and the photo spots that move between states are not in the data yet.
It plays in stages (the evening, the night, each thread with finds from the gallery to its clues and its act) with two bodies, the intended one and a maximal one, and reports any way round an act.

## Debugging

- Every GPU object is named and every pass is a `GpuEvent` (RenderDoc, PIX).
- Debug builds use the D3D11 and DXGI debug layers and report leaks at exit; under a debugger they break on an error.
- `logs/dual.log` records the town loaded, things used and falls.
