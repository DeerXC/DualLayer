# Architecture

The code as built: one program that loads the island as data and walks a body through it in the three moments of one day.
The design is in [Design](DESIGN.md); the rules of the code (units, coordinates, colour, depth) are in [Conventions](CONVENTIONS.md).

## Repository layout

| Path | Contents |
|---|---|
| `src/` | the game: `core`, `scene`, `render`, `sound`, `app`, `main.cpp` |
| `shaders/` | HLSL, read at start and again on F5, compiled when changed (Compiled shaders below) |
| `config/` | `default.ini`, the tunable values ([Build](BUILD.md), Configuration) |
| `data/` | `town.dlt`, the island as data; `town_ao.dds`, the art's occlusion map; `slice.csv`, the finds and the steep stairs for `test_route` and `test_slice`; `doors.tsv`, the doors and the lit panes of the homes; `town.source`, their hash (these five written by the map tool, not in git); `plants/leaves.png`, the leaf picture of the plants; `font.png`, the letters of the overlay, with `font.tsv`, their list; `portraits/`, the pictures of the portrait cards; `test/`, the skinned test figure and its materials |
| `data/*.tsv` | the tables of text: `text_ja.tsv` the Japanese lines, `talk.tsv` and `people.tsv` the talks, `beats.tsv` the opening and the ending, `opening.tsv` and `ending.tsv` the places and shots of the opening and of the finale with the ending, `sounds.tsv` the sounds, `soles.tsv` what each ground sounds like under a foot, `portraits.tsv` the faces of the portrait cards, `lost.tsv`, `facts.tsv` and `help.tsv` the notebook's lists and the help's clues, `clues.tsv` what shows a clue, `photos.tsv` the spots of the photos, `stands.tsv` where the people stand, `company.tsv` who of them stand together, `sora.tsv` where Sora walks at noon, `ties.tsv` the lines and their places, `links.tsv` the ways that are not walked, `clockwork.tsv` the moving parts of the lighthouse's clockwork, `sources.tsv` the point sounds, `cast.tsv` the models of the people, `outfits.tsv` who wears what where, `aims.tsv` what Nagi is about, `questions.tsv` the questions she keeps, `changed.tsv` the photos that change, `passing.tsv` what is said in passing, `homes.tsv` who lives in which house, `rounds.tsv` what the people do all day, `held.tsv` what they carry, `animals.tsv` the cats and gulls, `washing.tsv` the washing on the lines, `smoke.tsv` the smoke of the chimneys, `left.tsv` and `left_things.tsv` the things put down or lost and their parts, `shades.tsv` and `shade_parts.tsv` the figures at the windows of the saved homes, `mapnames.tsv` the names on the map page |
| `data/chapters/`, `data/character/`, `data/motion/` | the saves that the chapters of the title start from; the colours and painted shades of each figure (`nagi.toml` and one for each person); the keys of each, the motion graph of the traveller and the limits of the review (`player.toml` and one for each person, `player.graph`, `standard.toml`) |
| `tests/` | the logic tests, one program for each `test_*.cpp`, and the scripts of the played runs (Tests below) |
| `tools/` | `dlmap.py` and `map/` (the map tool), `skin/` (the character and clip cookers), `art/` (the exporter of the hand-made art), `font/` (the baked glyphs), `sound/` (the sounds computed from recipes), `film.py` with `film/` (a film cut from played runs), `check.ps1` with `check.py`, `steps.py` and `running.py` (the full check: its list of steps, their runner, one watched program), `quiet.ps1`, `run_tests.py`, `affected_tests.py`, `harbour.ps1`, `blender.ps1`, `same.py`, `shots.py`, `views.py`, `perf.ps1`, `walk.py` (every way in the game's picture), `package.ps1` (the game as a folder for another computer), `playthrough.py` (the whole game played once), `test_textures.py`, `tests/` |
| `art/` | `AREA/` the scripts of the hand-made art; `AREA_baked/` their .glb and occlusion maps |
| `third_party/` | `shinonome`, the 12-dot Japanese font the overlay's glyphs are baked from; `zenmarugothic`, the font of the smooth letters (Zen Maru Gothic Medium, `SOURCE.txt` says where it was taken); `smaa`, the reference SMAA shader and its two tables; `recordings`, the list of the recordings that `data/recorded` is cut from |

## One frame

```text
WinMain > RunApp
  once:  log, config, window, TownData::Load, Gpu::Init, TownSession (the solid of the island, the body at the spawn)
  frame: TownSession::Run
         1. pump messages; recover a lost device; F5 reloads the config (the four sets of light with it) and the
            shaders; resize; the seconds of the frame, 0.1 at most
         2. LookWithMouse, ReadKeys, MenuKeys, BookKeys (the map with it), PlaySounds
         3. UpdateCamera     the follow camera, or a framed shot over it
            PlayScene        the beats, the talks, the lines, the camera at the eye; the step into a photo and back
         4. MoveBody         Player::Update against the solid of the state the scenery goes to, or a push; Sora's
                             stop circle; falls and water; the eye
            LookOfSora       Sora's walk and her sight
            (3 and 4 are skipped while the map, the notebook or a menu is open, and the figure keeps its pose)
         5. BuildDrawTable   the sea, the pose of the traveller, the things, the lines, the people, the lamps and the halos
         6. Render           a photo that has to be drawn again; Models::Draw; SMAA; the viewfinder; the overlay
            Models::Draw     the step of the glowing sea; one picture, or the two of a ripple and their composite;
                             the resolve, the depth of field, the bloom and the grade
            a picture        (DrawObjects) the map of the cover, when it rains and its props changed; the shadow map;
                             the map of the sky; the town, the grass, the objects, the plants; the sky; the figures;
                             the copy for the reflections; the wet ground, the water, the halos, the rain
  end:   Gpu::Shutdown (the debug layer reports leaks)
```

The copy for the reflections is taken after everything opaque and before the first pass that reads it; nothing after it writes depth.
What is drawn and what is solid come from the same town file in the same frame; where hand-made art is drawn, the plan's colliders are what is solid.

## Modules

```text
main
 +- app      the game loop; the keys of the game                      > render, sound, scene, core
 +- render   the draw passes                                          > core, scene (data only)
 +- sound    the voices on XAudio2; its sums and tables are plain     > scene (Camera, Day, SceneData, Town, Tsv), render (GroundMap.h, ShoreMap.h), core
 +- scene    world, body, rules; no Windows, no Direct3D              > standard library, core (Config.h, Text.h), render (eight plain headers), sound (Mix.h)
 +- core     log, assert, crash, config, text, window (Esc and F5)    > standard library, Windows
```

A dependency only points down, with three exceptions: `scene` includes eight plain headers of `render` that hold no Direct3D (`Lights.h`, `IslandLights.h`, `LightingSet.h`, `StaticBatch.h`, `Grass.h`, `Plants.h`, `GroundMap.h`, `ShoreMap.h`), `scene/Menu.h` includes the volumes of `sound/Mix.h`, and `sound/Shore.h` the plain `GroundMap.h` and `ShoreMap.h` of `render`.
Only `render` makes Direct3D objects and draws; `app` hands the context on.
The window procedure of `core/Window.cpp` takes Esc and F5; `app` reads every other key.
Everything in `scene` and the pure parts of `render` (maths, settings) are tested without a window.

| Module | Job |
|---|---|
| `main.cpp` | the test of one part when an option asks for it, the town and the GPU objects, then a session for each start or each shot |
| `app/CommandLine`, `app/PerfLine` | the command line read once into one struct (`ParseOptions`, `Options`) and the lists of shots it names, without Windows, so `test_commandline` reads every kind; the line of a measured view, from the counters of Windows |
| `app/TownSession` | the frame loop, in named steps; `TownSessionInput.cpp` the keys, the mouse and the played run, `TownSessionPad.cpp` the controller, `TownSessionMap.cpp` the map and the notebook, `TownSessionScene.cpp` the step into a photo and back as `ScenePlay` decides it, `TownSessionPeople.cpp` everybody but Nagi as one list a frame, `TownSessionTalk.cpp` their talks, `TownSessionSight.cpp` Sora's sight, `TownSessionPhotos.cpp` the photos drawn again, `TownSessionSound.cpp` the sounds, `TownSessionDraw.cpp` the draw table, the render and the title bar, `TownSessionMenu.cpp` the start of a game, the title and the pause, `TownSessionBeats.cpp`, `TownSessionOpening.cpp` and `TownSessionEnding.cpp` the scenes that play by themselves |
| `app/Cast`, `app/CastPlay`, `scene/CastList.h` | the people drawn as models, by the rows of `data/cast.tsv`, and what they play (The people below) |
| `scene/LastPhoto.h` | the photos of the finale and the ending in time: the tin box's that turn white, the last one that comes up and is laid on the list |
| `app/GameStart.h` | the ways a session begins (title, a new game, the save, a chapter). A chapter is a save kept in `data/chapters/` and read as any other (`ChapterFile`), so it needs no code of its own and cannot say what a save cannot. A choice of the menu ends the session, whose end writes the save, and `main.cpp` makes a new one on the same GPU objects; rejected: a reset of the running session, about 200 members, where one forgotten shows only in the second game |
| `app/Script.h`, `PlayedRun.h`, `Input.h` | the keyboard as the game reads it; the script of a played run (`--play`), whose keys take its place; which of its steps are due in a frame, the way she is walked along and the eye of a film |
| `app/TownRules` | the rules the session calls: what E does, the one key prompt, whether the body fits in a moment, the follow camera's numbers |
| `app/Gpu` | every GPU object, made and lost together: `Init` makes the device, the town's batches, the test figure, the traveller with its motion and the people, in this order, a function for each; `GpuFigure.cpp` moves the traveller each frame |
| `scene/Town.h`, `TownTypes.h`, `TownFile.h`, `TownBake.h` | the town as data: its types; reads `data/town.dlt`, a function for each section, and refuses a file with a number that no town has; bakes the drawn polygons and builds the solid of the island |
| `scene/TriMesh.h`, `TriMath.h` | triangles in a 4 m grid; pushing a ball out of them |
| `scene/Moments.h` | the solid of the island, shared by the four prop states, with the solid props of each state and the things of each as they stand |
| `scene/Player.h`, `PlayerSteer.h`, `PlayerGround.h`, `PlayerStep.h` | the walking body: three paces (walk, jog, sprint), fall, landing; in `PlayerSteer.h` the speed from the keys, in `PlayerGround.h` the solid and the ground under it, in `PlayerStep.h` the step up onto a riser; `Carry` moves it with a thing its hands hold |
| `scene/FollowCamera.h`, `Boom.h`, `ViewTurn.h`, `InSight.h`, `FramedShot.h` | the follow camera, its distance before walls, the view that turns by itself in play, whether a thing is seen from where she stands, and the framed shots; the head sits low on the screen because the orbit centre is lifted over it, and the lens keeps its centre, as several passes rebuild their rays from a centred lens |
| `scene/SheetView.h` | from where the view reads a sheet or a mark (DESIGN 3.7): a flat sheet from over it, a mark on a wall from straight before it, at the distance where its box fills a set share of the picture |
| `scene/Shove.h`, `KnotWork.h`, `LanternWork.h`, `Swing.h` | the hands on a thing pushed or pulled along the ground; the seconds at a knot (DESIGN 3.6); the lantern taken from its stone to its hook, and how it swings from the hand (DESIGN 10.6) |
| `scene/Lamps.h` | the lamps of the town and the torch as the renderer wants them; their halos |
| `scene/Things.h`, `ThingBoxes.h`, `ThingLooks.h` | the causal rule: things opened, pushed, taken or given before the storm, with their trace in the storm night; marks read; a thing there only after another is opened; `ThingBoxes.h` the maths of one box (moved, swung, floor and room for it), `ThingLooks.h` how it is drawn |
| `scene/Ledger.h` | the engine of a table of rules (DESIGN 3.14): a row is a thing, the place facts it needs and excludes, and a result; the first matching row applies, and `Problems` reads a table back; the table of the day comes from `tools/map/island/rules.py` through the town file; `Apply` is called by `Storm` of `scene/Ties.h`, for the aerial and the things the favours save (`kKept`) |
| `scene/Prompts.h` | the one key prompt: that of the thing in reach (`Choose`), and which of all that ask for a key has the screen (`OnScreen`) |
| `scene/Talk.h` | what the people say: `data/people.tsv` and `data/talk.tsv` read and checked (every person, speaker, photo and condition), and the first entry whose conditions hold, asked of the `Day` (DESIGN 3.11) |
| `scene/Beats.h`, `Tsv.h` | the table of beats: `data/beats.tsv` read and checked, and a sequence (the opening, the ending) played frame by frame, each step waiting for a time, a place or a key and then doing one thing for the game to show (DESIGN 5, 12.1); `Tsv.h` reads the tables of text |
| `scene/BeatPlay.h` | a sequence of beats as the screen shows it: black, the time card, the line, the prompt with its place, the player stopped; the things and the shots go to `app/TownSessionBeats.cpp` |
| `scene/BeatPlaces.h` | where the opening and the ending happen: the places that set a beat off, the stands, the shots and the people by name, in metres (`data/opening.tsv`, `data/ending.tsv`). The steps come in order, so a place has a row for every way round it: one walked past would hold the scene for ever |
| `scene/Clues.h` | what shows a clue that no one tells (`data/clues.tsv`): a thing read, a photo entered or a thing come close to becomes a known fact, in one moment alone if the row names it |
| `sound/Sources.h` | which thing of the map each point sound comes from (`data/sources.tsv`), its reach, and the flag of the day that lets it be heard; `app/TownSessionSound.cpp` plays them, the ambience and the sounds of the frame |
| `sound/Sound`, `Mix.h`, `SoundList.h`, `Wav.h` | the sound on XAudio2: three buses (ambience, music, effects), a voice for every sound of `data/sounds.tsv` with its WAV (`tools/sound`), silent without one or with a test tone on request, the moments' ambience crossfaded at equal power, a point source by distance and direction, the ambience making room for what leads, the volumes of `[sound]` (DESIGN 10.8); without a sound device the game is silent and `Start` is tried again every few seconds; the sums are plain C++ and tested, `--sound-test` runs the voices silent |
| `sound/Steps.h`, `Shore.h`, `Timer.h` | which footstep sounds and how loud, on what the town draws under the feet; how far the nearest quay wall and rock are and on which side; the sounds that play by themselves, seconds after their moment is shown |
| `render/ModelsPhoto.cpp`, `PhotoTargets`, `PhotoLook.h`; `scene/PhotoQueue.h`; `app/TownSessionPhotos.cpp` | the photos (DESIGN 12.1): the scene drawn from a photo's spot into a picture of 512 x 512 with its own copies for the water, a kept sRGB texture for each photo, the grade of `shaders/photo.hlsl` (the moment's grade, then the look of `[photo]`), and the queue that redraws one changed photo a frame |
| `render/ViewfinderPass` | the camera at the eye over the finished picture: the dark, the frame lines, the grain and the photo (drawn through the same lens), one triangle blended premultiplied between the picture and the overlay |
| `render/Subtitle.h`; `scene/Portraits.h` | a line of a talk as film subtitles (DESIGN 3.11): the layout from the window's size (the name above the line, the portrait card left of it) drawn into the overlay; the portraits each named person has (`data/portraits.tsv`, four faces each), a placeholder card for one whose picture is missing |
| `scene/Stands.h`, `TalkPlay.h`, `TalkView.h` | where the people stand in each moment (`data/stands.tsv`, a flag choosing between two rows of one person, and a loop of their own after the idle, `sit:hear`) and how far a head turns to Nagi; a talk as it is played (DESIGN 3.11): whom E talks to, the line said now, the end noted on the `Day`, a talk walked away from; the view that steps aside to show both noted nowhere; a photo shown is answered at once and what it cut short is taken up again |
| `scene/Animals.h`; `render/AnimalBody.h`; `app/AnimalFigures` | the cats and gulls (DESIGN 6.5): the poses of an animal from its seconds, a gull that flies off from Nagi; the bodies of `data/animals` and a pose as their matrices; a figure for each row of `data/animals.tsv` |
| `scene/Wind.h` | the gusts of `shaders/wind.hlsli` on the processor (DESIGN 6.13), for the washing, the light things left lying and the bunting |
| `scene/Washing.h`; `render/WashingBody.h`; `app/WashingFigures` | the washing on the lines (DESIGN 6.5): the turns of the strips of a cloth from the seconds and the wind; each cloth with its stretch of the line as a skinned model; a figure for each cloth of `data/washing.tsv` |
| `scene/Smoke.h`; `render/SmokeBody.h`; `app/SmokeFigures` | the smoke of the chimneys and the steam of a pot (DESIGN 6.5): where the puffs are at a second and how large; the puffs as one skinned model; a figure for each row of `data/smoke.tsv` |
| `scene/LeftThings.h`; `render/LeftBody.h`; `app/LeftFigures` | the things put down or lost (DESIGN 6.5): where each lies, how it is turned and rocks in the wind; the things as skinned models of one joint; a figure for each row of `data/left.tsv` |
| `scene/Rounds.h`; `render/HeldThings.h` | the rounds of the people at work (DESIGN 6.5): `Round::At` gives place, heading, loop and thing in the hands from the seconds alone, `Round::Lies` what is laid down, `Rounds` keeps the seconds and stops who is met; the things as props on a joint of the figure that holds them (`data/held.tsv`) |
| `scene/Links.h` | the ways that are not walked (DESIGN 3.7): `Links` reads `data/links.tsv` and offers the way whose end she stands at and is turned to; `Passage` is one being taken: how black the picture is, the frame in which she is moved, and on a ladder where her feet are and how high; `View` how a ladder is seen |
| `scene/Walk.h` | where Sora walks at noon (DESIGN 3.15): the points of `data/sora.tsv`, a way for each photo she is met in. She waits at the first point until Nagi is near, walks at one speed, waits again while Nagi stands in her way, and stays at the last point, beside the ways Nagi needs. `TownSession::LookOfSora` moves her and asks `scene/Sight.h` from where she stands |
| `core/Gamepad.h` | the controller without Windows: dead zones, the keys its buttons stand for on each screen, the caps of the prompts (DESIGN 10.6) |
| `render/PaperInk.h`; `render/PromptTag.h` | what the interface is made of: the papers with their shadow, pencil, the red pencil, the cap of a key; the key prompt as a tag beside its thing, or as a strip at the bottom (DESIGN 10.6) |
| `render/PhotoFan.h` | the photos in her hand during a talk (DESIGN 3.11): a fan of the ten cards, one lifted out and turned over, and its way to the middle of the screen and back |
| `render/NotebookPage.h`; `scene/NotebookPages.h` | the four pages of the notebook (DESIGN 4): from a `Day`, the list of the lost by where last seen (`data/lost.tsv`, a saved name fading the next time the list is shown), the album of the ten photos, what she knows (`data/facts.tsv`) under the questions she keeps (`data/questions.tsv`) and the map's page, laid out from the window's size |
| `render/Book.h` | the notebook as the game holds it: open or shut, the pages turned, the photo turned over, help when stuck, the icon of a new line |
| `scene/Homes.h` | who lives in the houses of the list and what a knock brings (DESIGN 3.11), from `data/homes.tsv`; the flag of a household comes from `data/lost.tsv` |
| `scene/HomeDoors.h` | where those houses have their doors and windows (`data/doors.tsv`), and the panes lit once a household is saved |
| `scene/Shades.h`; `render/ShadeBody.h`; `app/ShadeFigures` | the shadows at the windows of the saved homes (DESIGN 3.11): who stands at which pane and the pose at a second; the flat figures as skinned models of two joints; a figure for each row of `data/shades.tsv` |
| `scene/Clockwork.h` | the clockwork of the lighthouse in the ending (DESIGN 5.4): E held winds it, and the beam as a row of glows, its lamps on the town, its marks for the water and its glare over the eye |
| `scene/ClockworkParts.h` | the moving parts of that clockwork as they are drawn (DESIGN 7.13): `ClockworkParts` reads `data/clockwork.tsv`; `AddDraw` places the crank, the drum, the weight and the rope by the angle of the crank and how far the weight is up |
| `scene/Aims.h` | what Nagi is about (DESIGN 10.1): the row of `data/aims.tsv` that fits the day, said once and then over the notebook's list |
| `scene/Passing.h` | what is said as Nagi comes past a place (DESIGN 10.1): the rows of `data/passing.tsv`, each a sequence of `data/beats.tsv` with its conditions and its metres, once in a game |
| `scene/MapNames.h` | which places have a name on the map page (DESIGN 10.4), `data/mapnames.tsv`; where they are comes from the town file or `data/ending.tsv`, and `render/MapView.h` DrawNames leaves out a name that would touch a weightier one |
| `scene/Help.h` | help when stuck (DESIGN 10.9): from a `Day` and the seconds without progress, the first unread clue of the earliest open thread (`data/help.tsv`, a clue read when its known fact is), its line at level 1 or 2 and the map's circle; the seconds start again when the `Day` gains a fact or a flag; asked by `render/Book.h`, its line shown by `app/TownSessionSight.cpp` |
| `scene/Day.h` | all the progress of a game (flags, known facts, talks by moment, photos entered, things moved) and its save, `key = value` text read back by `core/Config` (DESIGN 4, 12.1); a save that cannot be read is kept as `.bad` before a new one is written over it (`scene/ScenePlay.h`) |
| `scene/PhotoSpots.h`, `Viewfinder.h`, `ScenePlay.h` | from the night into a photo and back (DESIGN 3.1): the spots of `data/photos.tsv` read and checked; the camera raised, the photo shown by distance and turn, the match and the shutter; the `Day`, the moment she is in, the hold of Tab and the save. `ScenePlay` is told each frame what the keys and the body do and answers what to do; it also says which key is to be explained (DESIGN 10.6) |
| `scene/Ties.h` | a line untied and tied again (DESIGN 3.6, 8.8), candles changed for lamps the same way (8.6): the places of `data/ties.tsv`, what her hands hold, where a line hangs in each moment, asked of the `Day`; `Storm` puts what hung on the aerial and the things the favours save to the rules of the day on each return to the night and sets or clears the flags of the thread and the favours |
| `scene/Menu.h`; `render/MenuScreen.h` | the title menu (new game, continue, the chapters of DESIGN 4, settings, quit) and the pause menu (resume, the skip of the opening, settings, title, quit) as a machine of six keys and a pointer that says what the game must do; continue only with a save that loads; the volumes, the camera's distance, the mouse, the full screen and the size of the lines in `settings.ini` by the save; drawn into the overlay; `app/TownSessionMenu.cpp` reads the keys and the pointer for it |
| `scene/Sight.h` | Sora's sight (DESIGN 3.15): from Sora's place and facing, Nagi's place and a `Day`, whether Nagi is in the cone ahead of Sora, how far the photos fade and whether she stops by herself, lifted once three threads are done; `StopLine` says the line once each approach; `Watch` keeps what goes on from frame to frame: which step is taken back, the photo's eased fade, the time the line stays; numbers in `[sight]`. `app/TownSessionSight.cpp` calls it and takes a step into the stop circle back (`KeepFromSora`): a point pushed out to the circle may lie inside a wall |
| `scene/Words.h`, `core/Text.h` | the fixed words of the screen; every line said at draw time in the language of `[text] language` (Japanese by default, from `data/text_ja.tsv`; `en` shows English) |
| `render/Models`, `Models*.cpp`, `StateGuard` | the draw passes: one class, one file per pass; the states shared with the overlay are put back by `StateGuard` (the targets, the pipeline states and the low slots it lists; a pass that uses a higher slot binds it itself). `ModelsGpu.h` holds the records of what lies on the GPU (the shaders, the pictures, the meshes, the figures), `ModelsInternal.h` the constant buffers and what the passes of one picture share, `ModelsShaders.cpp` makes every shader and input layout as one `ShaderSet`, `ModelsMeshes.cpp` the shapes and the town's batches; the passes of a picture stand in `ModelsScene.cpp` (`DrawObjects`) in the order they are drawn |
| `render/SeaEnergy.h`, `SkyMap.h`, `Grass.h`, `Plants.h`, `Culling.h`, `GpuTimer` | the numbers and layouts of the passes below: the grid and the stamps of the glowing sea, the size of the map of the sky, the rows of the grass and the plants, the squares a view can see; the GPU time of the passes. All but `GpuTimer` are tested without a window |
| `render/BlockColour` | pictures of colour packed in BC7 blocks for the GPU, and the next mip of a picture; plain C++ |
| `render/Material`, `TextureCache`, `TextureKey.h` | a material (base colour texture and factor, cutout, two sides) read from an ini section; colour textures read once each, those of the people decoded side by side (`core/ParallelFor.h`) |
| `render/IslandLights.h` | how far the lights of the island are out, and the moment each goes out |
| `render/Lights.h`, `ShadowMath.h` | choosing the lamps of a frame; the two shadow boxes |
| `render/Grade.h`, `BloomSettings.h`, `DepthOfField.h` | the numbers of the last pass (exposure, shoulder, the style of each moment), of the bloom and of the depth of field |
| `render/Smaa`, `SmaaSettings.h` | SMAA 1x over the graded picture before the overlay (The last pass below) |
| `render/SkinModel`, `SkinClip`, `MotionGraph`, `ClipStates`, `Lean`, `HoldPose`, `ArmFollow`, `ArmSway`, `Attention`, `Footfalls`, `FootIk`, `LimbSolve`, `StepPlan` | a cooked character: its pose on the CPU, its clips and the speed blend, the states over them (ground, air, landing, start, stop, turn back), the back leaned into turns and changes of speed, the arms round what she carries, the look of the head and what a still body does, the moment a foot comes down, the feet set on the ground |
| `render/CharacterFace.h`, `CharacterGaze.h`, `CharacterProps.h`, `CharacterLook.h`, `Wet.h`, `SpringBones`, `Skirt`, `Sleeve`, `HandRoom`, `CameraReach`, `ModelsSkinned.cpp` | what a character does on top of its clips: the expressions and the blink, the eyes' look-at, a prop in the hand, the outline and the tights, the rain on them, the hair on springs, the skirt, wide sleeves and the hands kept off them, and their drawing (Skinned characters below) |
| `render/Overlay`, `OverlayTest.cpp`, `Hud.h`, `MapView.h`, `MapTypes.h`, `MapPaint.h`, `MapTerrain.h`, `MapMarks.h` | everything drawn over the picture: shapes, text and pictures (Pictures in the overlay below), its test `--overlay-test`; prompt, map (its data; the inks and `FillField`; the ink, cached; the markers and the things) |
| `render/Font5x7.h`, `Font12.h`, `Glyphs12.h` | the two faces of the overlay: English capitals, and the 12-dot Japanese whose glyphs `tools/font/bake.py` bakes from `third_party/shinonome`. With `data/font.png` (`tools/font/atlas.py`) its letters are drawn smooth in the same cells (Letters in the overlay below) |
| `app/AppConfig` | the config read outside the renderer: log, camera, body |
| `render/Device`, `ShaderCompiler`, `ShaderCache`, `GpuDebug.h` | the device and the swap chain; HLSL compiled at run time, the results kept on disk; the names and event markers of GPU objects |
| `render/Projection.h`, `Planes.h` | the one projection; its near and far plane, apart for the tests |
| `render/LightingSettings.h`, `LightingSet.h`, `RainSettings.h`, `QualitySettings.h`, `LayerRipple.h` | `[lighting]`, the four sets of light `[light.*]` and `[rain]`; what `[render] quality` leaves out (DESIGN 11); the timing of the switch's circle |
| `render/StaticBatch.h`, `SlimThings.h`, `MeshData`, `GroundMap.h`, `ShoreMap.h` | the batch's vertex and squares; shapes as lists of vertices and indices; the map of the kinds of ground; the distance of the sea from the coast |
| `render/Image`, `ArtMap.h`, `ByteReader.h`, `OverlayBatch.h` | a picture read through WIC; the occlusion map of the hand-made art read from its DDS file; the values of a cooked file; the overlay's triangles and the picture of each |
| `scene/Camera`, `EyeFollow.h`, `TownPlayer.h`, `WayBack.h`, `StairAhead.h`, `Crowd.h`, `Picture.h` | a position, two angles, `Vec3`; the lagging eye height of the follow camera; the camera kept out of walls; when a body in the water, out of the town or wedged is brought back, and to where; the stair a step ahead of her feet, for the stride and the pace; the people she does not walk through; whether a point is in the picture, asked before E is offered |
| `scene/SceneData.h`, `Scenery.h`, `TownEffects.h`, `Swell.h`, `MapMarkers.h` | an object drawn one by one; what a picture shows, a prop state and a set of light; the sea and a line of bunting; a point of a boat on the swell; the markers left on the map |

## One island

The island is one world in four prop states (DESIGN 12.1): every polygon, art mesh, box of a thing, lamp and way of the town file carries the mask of the states it is in ([Conventions](CONVENTIONS.md), Rendering).
What is in all four is the base: one static vertex buffer (`TownData::Bake(kBase)`) and one collision mesh (`TownData::BuildMesh(kBase)`), shared by all four.
The town's water polygons are not drawn (the sea round the eye is, `scene/TownEffects.h`): they only say where a body is in the water (`TownData::Submerged`).
What is in fewer is a prop of each of its states: a small batch for each state (`Bake(state)`, `Models::SetStateProps`) and a solid for each state (`TownData::BuildProps`, the extra solids of `Moments`).
A picture draws the base and the batch of its state, the shadow pass the same; during a ripple each side draws its own state's batch.
The map tool writes all four states on everything but:

- the boxes of the things, drawn one by one (`scene/Things.h`);
- the lamps, by the nights they are dark (`spec.LAMP_NIGHTS`), and the way of the stall stair, shut in the storm night;
- the ferry, which lies in one place at noon and in another in the festival night (`town/__init__.py ferries`, DESIGN 5.1);
- what moves of the sea gate, once for each height of its leaf (`town/__init__.py gate_places`, `spec.GATE_RAISED`, DESIGN 7.13);
- what `of_the_night` lists in the same file. Before the storm: the propped lintel of the stall stair, the stage with its sail in three looks (DESIGN 8.9; two bits of the mask, `scene::IsShown`), the whole awning of the fish shop, the pale trace in the home, the boats of the day. At noon and in the evening alone: the persons of the finds on the quay. In the storm night: the broken stage, the shelter and the flames in the church, Suzu's bag, the line of mud on the studio. In the festival and the storm night: the note in the home. By the aerial: the boats, the ropes of the festival's boats and the wreck (below).

So every state has a small batch and a small solid of its own.

There are two storm nights, one after a mended aerial and one after a broken one (DESIGN 8.8). A polygon that depends on it has a bit of its own for each in the place of the storm's (`kNightMended`, `kNightBroken`, town file 31; `town/__init__.py of_the_night`).
Such polygons are stored once, at the end of the base batch (`BatchMesh::parts`), in squares that carry their mask; a picture leaves out the squares that its state and its night do not have (`StateBits`), so the boats that lie in one place in three states and one night take one store, and the four called back to the quay, their ropes and the wreck of the other night take one each.
An art mesh may have such a mask as well (town file 37: the leaf of the sea gate, down in the night of a mended aerial alone) and lies in the part of its mask behind the polygons. A window may not, since the windows are counted in the base batch.
Which night it is follows from the pole of the night, straight or bent (`Things::Mended`): the renderer is told every frame (`Models::SetMended`), and `Things::ApplyTo` adds the solid of that night.
Rejected: a fifth prop state, because every mask, light and test of the four would have to name it; a copy of the boats in the batch of each state, 2 MB a state.
A material has two colours, one for the three states before the storm (`kIntact`) and one for the storm night after it; the island is the same. The code, the map tool and the title bar call the two sides A and B.

### Squares of the batch

The batch's triangles are sorted into squares of the ground (`SortIntoCells`, `[render] batch_cell`, 16 m), each with its range of indices and its box.
A pass draws only the squares it can see (`render/Culling.h`): the camera's six planes, the four sides of a shadow box (its raster does not clip depth). The shadow pass also leaves out what casts away from the picture (`CasterFrustum`): what lies outside a side of the camera's view that the light does not cross on its way in, 4 m beyond it for the places that ask beside themselves. The picture stays the same; at the photo shop in the evening it saves 1.2 ms of 7.7. An object drawn one by one is tested by the ball round it (`ObjectOutside`).
The picture draws them nearest first; squares that follow each other in the buffer are one call.
The passes of depth alone (both slices of the shadow map, the map of the cover, the first pass of the picture) read the shape of the town (`ShapeOf`): the same triangles from a list of places, each once, without normals and colours.
A polygon of the town is in the batch twice, once for each side. The shadow map takes both sides of everything, so it stops before the second ones, which lie at the end of each square (`BacksLast`): 21 of 100 triangles less, 0.07 to 0.10 ms.
The picture lays the depth of the town down first and then works out the light where the depth is equal (`render/ModelsTown.cpp`), so the long pixel shader runs for the surface that is seen and no other. What may hide the traveller writes its depth through `PSTownHole`, which leaves samples of a pixel out, so the light falls on what is behind.
Rejected: sorting the triangles of a square for each picture: houses that stand into one another have no order that is right for all of them.
`test_town` proves on the real town that no triangle of a culled square can be seen from the views of `tools/perf.ps1`.

### The switch

The switch is the step into a photo and the way back (`TownSession::PlayScene`, a ripple of `RippleSeconds`); the opening, the ending and the start of a game change the scenery by a cut.
The developer views of [Build](BUILD.md) run it as well: `--moment night` (a ripple from the evening at the start), F8, and the ripple between any two sceneries held part open (`FROM>TO`) in `--shots` and `--perf`.
What a picture shows is a `Scenery` (`scene/Scenery.h`): a prop state and a set of light, two numbers because the props and the light change apart (the calm of the ending is the storm's props under the clear night).
`Models::GoTo` goes from the scenery on the screen (`OnScreen`) to any other (`Target`), by a ripple or by a cut with 0 seconds; a second change is refused while a ripple runs (`LayerRipple` times it).
The body meets the solids of the scenery it goes to (`Target().state`) from the first frame of the change; a place to return to is one where it stands in all four states.
Rejected: a ripple that turns round, because the scenery asked for next need not be the one it came from.
During a ripple both sceneries are drawn into two off-screen pictures with their own depth and samples, and one full-screen triangle (`shaders/ripple.hlsl`) picks each pixel from one or the other and draws the glowing ring, or on the way into a photo the white edge of the print.
Before each picture a mask (`MaskPS`) puts the near plane into its depth where that picture is not seen, past a margin for the ring's soft edge and bend.
The depth test then turns those pixels away before they are shaded, and the sky is drawn only where the mask leaves it, so each moment is shaded on its own side only.
Each of the two pictures needs the shadows of its own light, so there are two shadow maps, and a frame of a ripple draws one of them, by turns; the other is that of the frame before, read with the boxes it was drawn with (`ShadowMapFor` in `render/ModelsShadow.cpp`). A frame keeps one map at most: two kept together would be drawn together in the next frame, which would cost as much as before.
The two pictures are made with the frame's own picture, and again when the window size changes.

### The things

A thing from the town file has a verb (open, push, take, give, read), its states and its boxes in each.
E at a thing before the storm changes it in every state; in the storm night only marks are read.
The mark of a changed thing is one for all states, so a thing opened in the evening is open at noon too: `Things` holds what is changed now, and the moment a change was made in belongs to `Day`.
An opening that would close on the body is refused.
A thing with no line of text is used by no hand: a condition of the day sets it (`Things::Set`). The aerial (DESIGN 8.8, `island/parts/aerial.py`) is two of them, one for the evening and one for the storm night: shut is bent, open is straight.
The gate of the office's stair, its upper door and the radio's dial are such things as well (`island/parts/radio_room.py`): each has a box for the days and one for the storm night, so the way up is open in one state with no state on a mesh.
A name after `!` in `after` is there while the other thing is shut: the log paper with the noise gives way to the one with the warning when the aerial of the night stands straight.
The tin box on the lighthouse gallery (`parts/lighthouse.py tin_things`, DESIGN 5.1) is there in the storm night only, shut until `Things::Set("tin box", true, moments)`; it is a mark, so it stops no foot. The door of the photo studio (`parts/studio.py door_things`, DESIGN 5.2) is a thing of the same kind: shut it is locked before the storm and forced open in the storm night, open it stands wide in every state. The finale swings it open (`Things::Swing`); the ending sets it open at once (`Things::Set`), since the save does not hold the doors of the town. The board at the church door is of the town in every state (`parts/church.py`), and its lists of names are a mark of the storm night.
Rejected: a baked piece for each shape, because the static batches are made once for each prop state and could follow a condition only by a batch of their own.

A thing to push is gripped and moved a little each frame (`scene/Shove.h`, `Things::Slide`), and the body goes with it on the ground (`Player::Carry`).
On its goal it is open; a push that a save says is done stands there with its solid and its handle, and is not gripped again.

The bunting (DESIGN 3.6) is no thing of the town file: `TownSession::AddLines` draws each line one by one with `town::AddBunting` and `town::AddKnot`, for noon and for the evening, each with its own state, because during a ripple both are on the screen.
The end in her hand is taken after the pose of the frame, so the line hangs from the hand that is drawn.

### The finale and the ending

`app/TownSessionEnding.cpp`; DESIGN 5.2 to 5.5; the steps are rows of `data/beats.tsv`, their places, shots and people rows of `data/ending.tsv`.
At the door of the studio, in the evening and once three threads are done, `TownSession::AtStudio` offers E and `StartEnding` plays the sequence. It is not offered while a line is in her hands or on the aerial again: the finale works the night out as a return does, and that night would undo the rescue of the boats.
`DoEnding` carries out what a step names: the place of Nagi, the people, the scenery, the photos that turn white, the lamp of the lighthouse.
The last photo is the square of the back buffer that the finder frames, written beside the save as `last_photo.png` before the overlay is drawn (`TakeLastPhoto`) and shown from that file.

## Collision and the walking body

`TriMesh::PushOut` moves a ball out of the triangles near it.
Each grid cell stores the bounding box of its triangles in one row, so most triangles are rejected before the exact test.
The answers are the same as those of a loop over every triangle (`tests/test_trimesh.cpp`).

`Player` is three balls (feet, waist, eye).
A frame is cut into steps shorter than the radius, so nothing is passed through.
Each step (`Player::Step`): accelerate toward the keys, apply gravity, move, push out, step up, find the ground, land.
The push removes the speed that goes into what was hit, so a floor ends a fall and a steep slope turns it into a slide.
A probe under the feet decides standing.
The length of a step, the steepest ground stood on and the highest step up are in [Conventions](CONVENTIONS.md), Body and collision.

### Step up

Walking into a riser lifts the body onto the floor beyond it (`StepUp`).
The solid body rises in one step; the view eases after it in 0.07 s, so a stair looks like a ramp.
A ball that overlaps two triangles of one slope is pushed by the edge of the next one as by a wall; ground under the ball (`IsGroundUnder`) is therefore no wall to it. Without that rule the walk up a flight stopped dead at a seam of the terrain.
A body that walks down a slope is set on it each step (`SnapToGround`), its height found by halving between two steps of the search: whole steps of 2.5 cm showed as a jitter of the hips.

## Light

The model shader lights a surface with sky light, the sun or moon with its shadow, a highlight, its own glow and the lamps, then fog; the grade and the soft shoulder come in the last pass (below).
The maths is in `shaders/lighting.hlsli`, written in the subset of HLSL that is also C++, so the tests run it on the CPU: `tests/test_lighting.cpp` the lamps, the shadow and the tones, `test_style.cpp` the style and the last pass, `test_look.cpp` the sets of light on the town's materials, `test_rain.cpp`, `test_sky.cpp` and `test_sea.cpp` what their names say (`tests/style_fixture.h` is what they share).
`shaders/models.hlsl` holds the entry points; its parts by job are `ground.hlsli` (the kinds of ground; `groundmarks.hlsli`: the marks of bare earth; `squarepaving.hlsli`: the paving of the church square, with the joints of `joints.hlsli`), `masonry.hlsli` (the stones of the dry walls), `rockface.hlsli` (the beds and cracks of the rock), `paintwork.hlsli` (the paint of plaster, stone, wood, tile, enamel and iron), `seethrough.hlsli` (the hole in what hides the traveller from the camera; the squares of the town that reach between them are given their depth by `PSTownHole`), `scenelight.hlsli` (the style, the shadow, the lamps read from the frame), `atmosphere.hlsli` (shafts, sky, fog, halos), `seawaves.hlsli` (the waves of the sea), `water.hlsli`, `surface.hlsli` and `wetground.hlsli`.
`SurfaceShade` in `surface.hlsli` is the light of one point from all of these but the air, a function for each part (`ContactLeft`, `SunLeft`, `GlassShade`, `FilmShade`); the town, the terrain (`GroundSurface`) and what grows on the terrain call it, so they cannot take two lights.

### Four lightings

One island, four lightings (DESIGN 6.4): noon, the evening, the storm night and the clear night, each a `LightingSet` (`render/LightingSet.h`) read from its own section of the config, `[light.noon]`, `[light.evening]`, `[light.night]` and `[light.clear]`, and reloaded on F5.
A set holds every number that differs by moment: the sun or moon (direction, colour, strength), the sky and the shade it lights, the fog, the clouds and the shafts, the sea and its glints, the lamps and their halos, the grade of the moment (`look_*`), the bloom's threshold and the rain.
What is the same in every moment stays in `[lighting]` (`render/LightingSettings.h`).
`Models` holds the four sets; `MakeFrame`, the bloom, the grade, the rain and the ripple look up the set of each picture (`Models::LightingOf`) instead of testing the moment.
The set of a picture is the `light` of its `Scenery` (`SceneryOf` names it for each moment of a `Day`); `--light NAME` ([Build](BUILD.md)) draws every picture in one set.
The colours are written as sRGB (`#RRGGBB` or three numbers) and kept linear.
Why in the config and not in the town file: a change of the light is tuned by eye and reloaded live, where the whole town file would be built again for each.

### Lamps

`SelectLamps` picks the lamps that matter each frame, with flicker, and `LampsNear` those of them that reach one figure, which is drawn with these alone; how many is in [Conventions](CONVENTIONS.md), Rendering.
It chooses from two lists, each with its own scale: the fixed lamps of the town and the moving ones, the torch at the traveller's hand (`town::TorchLamp`, the storm night only, `[lighting] torch`; DESIGN 3.7), the lantern at the lighthouse door (`town::DoorLantern`), the lamp of the father on the ground (`town::GroundLampLight`) and in the finale and the ending the lamp of the lighthouse, which take their places first; the fixed lamps take the `lamps` of the set. For the town the torch stands 2 m over the hand and shines `torch_pool` times as bright (`LampsAt`), a beam held at the ground: its pool is wide and even, and the figure takes only the light of the hand.
The lights of the clear night go out by one number, `Models::SetLightsOut` (0 on .. 1 out; DESIGN 5.1 beat 4), which the caller moves over some seconds; no clock runs. The sail of the festival's stage and its lanterns have a number of their own, `SetSailLight` (`LampLeft`). What is left of a lamp stands beside its colour in the buffer: its image in the water, far brighter than the screen's white, takes the square of it more, or it would stand whole until the lamp is dark.
Each light has a moment on that number (`OutMoment` in `render/IslandLights.h`): from its height, the summit at 0.1 and the quay last at 1, spread by a draw of its own, and it fades over 0.06 before it (`LightLeft`, in C++ for the lamps and, as each picture is drawn, for their halos (`HaloGlow`), in `shaders/lighting.hlsli` for the glass).
`TimeLights` (`scene/Lamps.h`) writes the moment into the vertices of the baked town once: a lamp's glass takes that of the nearest lamp, a window that of its own height, those of the church and of the radio room never. The prop states of a lamp in the town file say the rest (`spec.LAMP_NIGHTS`): one without the storm bit is dark in the storm, one without the festival bit from the start of the clear night.
The candles of the church (`spec.CHURCH_CANDLES`, `island/parts/church.py`) are lights with the storm bit alone, and their flames polygons of that state in the town's own batch: no draw is added, and the evening keeps its 32 lamps. The lanterns of the stage are the 32nd: the string of the fair beside a street lamp gives them its place in the evening (`spec.LAMP_NIGHTS` `strings_dark`).
A light of intensity 5 or more has a glow in the air (`kHaloStrength`), so only the groups on ledges have one; a wall candle is read against the dark plate behind it.
One light has no flame: under the lantern over the pews, it is what the lime walls throw back, since a point light has no bounce.
The windows have two panes: the outer glows amber in the storm, the inner, a pane of the plan, is never lit and mirrors the sky, so from the room the night is outside.
Rejected: a wider range for the two lanterns, because a lamp has one range for every state and the evening's church would change; amber panes on both sides, because from inside they were the brightest thing in the room.
The lantern of the lighthouse burns in the finale: `LighthouseLamp` adds a moving lamp of 9 m that lights the room and the gallery (DESIGN 5.2).
`town::AddLantern` (the lens with its glow in the air) and `town::AddBoatLights` (the lamps of the boats at sea) are called each frame by `TownSession::BuildDrawTable`: the lantern lit or dark as the beat says, the boats in the opening (DESIGN 5.1).
Rejected: a list of lamps changed at run time, because the glass and the windows are baked and would need the town uploaded again.
A pixel leaves a lamp out of its reach on the square of the distance alone, before any root or falloff (`LampsAt`): the fourteen lights of the church cost 0.6 ms at its door and 1.1 ms from the lighthouse without it, for nothing in the picture.
Rejected: the church's lights left out of the sea's loop by a mark in the town file, because it saves 0.06 ms; the mark of a lamp in a room (DESIGN 6.6) is there for the picture, which had images of lamps that no water sees.
On a surface the light falls with the square of the distance, softened by 6 m^2 (`LampAttenuation`, `LAMP_SOFT`), as from a lantern and no point: a wall a metre from a lamp has 2.5 times the light of the ground 3.4 m under it. It has the hue of `[lighting] lamp_light`, a peach (the torch keeps its warm white, a red lamp its red), paler on a surface that is more green than red (`LampOnSurface`: the whole peach turned a mint wall lemon); the glass, the glow in the air and the image on the water keep the amber of the palette. An amber with hardly any blue, multiplied channel by channel with a mint wall, makes it lemon.

### Style

Hard sun tones, cloud shadows, rim and a grade per set of light (contrast, saturation, vignette, black level); only the blue of the night (`NightBlue`, in `SurfaceShade`) moves a hue: a dim, nearly grey surface goes toward `night_blue` at its own brightness, by the set's `look_night_blue` (0 but on the clear night) and the less the nearer a lit lamp stands (`LampUsed`) or the more saturated its material is (`OwnColour`, which tells brown wood from grey stone; DESIGN 6.11).
The shade is lit by the sky's zenith as drawn, times the set's `sky_light`, keeping `sky_light_hue` of its hue on an upright face and `sky_light_hue_flat` on one that looks up (`render/LightingSettings.h` `SkyLightOf`).
The shade of the clouds (`CloudCover`) is two sizes of value noise whose cells agree on the corners they share (`Hash21Exact`): with the fast hash a straight step of 7 % lay on the noon quay along a cell's side. The other patterns on `CloudNoise` keep the fast hash; they are finer or broken up, and no step is seen in them.
L cycles debug views.

### The fog

`FogAir`, `FogAmount` in `shaders/lighting.hlsli`; `SceneFog`, `FogColour`, `ThroughAir` in `shaders/atmosphere.hlsli`; the set's `fog`, `fog_height`, `fog_start`, `fog_most` and `fog_sky`; DESIGN 6.3.
The density of the air is one curve for the town, the ground, the plants, the grass, the figures and the halos: the set's `fog` at the sea, e times less every `fog_height` (12 m; 120 m on the clear night) higher.
The air on a straight ray is the integral of that curve, which has a closed form (`FogAir`; a level ray, where it is 0 / 0, takes the series), and a test holds it to a sum over 20000 pieces.
The first `fog_start` (55 m; 30 m on the clear night) of a ray count for nothing, the rest takes 1 - exp(-density x air) of the light (Beer-Lambert), and never more than `fog_most`, so the farthest land keeps some of its colour.
A ray along the quays runs its whole length in the thick air and loses 0.25 to 0.4 at 100 m; one from the lighthouse meets it for the last metres only and loses about 0.15 at the harbour; one between two heights loses under 0.1. In the storm the horizon is about as bright as the harbour (DESIGN 6.11), so the same fog hardly shows there.
The colour is the sky at the horizon in the bearing of sight, read from the map of the sky (Sky) at a level that averages 0.2 radians: the clouds, the rings of a low sun and the overcast are in it without a second formula.
The clear night reads it `fog_sky` higher (the tangent of the height, 0 in the other three sets), in the deep blue over the pale band, and its fog fades on a ray that looks down (`FogUnderSky`); an unlit window mirrors the sky from the same height.
The open sea has none of it: `sea_deep` is its colour on the screen, and past the near water it goes there by a distance of its own (`SeaFar`, e per 200 m), which also ends the bright band the mirrored horizon laid on the middle distance.

### The palette

The colours are chosen before the game (`tools/map/island/palette.py`, `tools/map/town/materials.py` `fit`, `lit_colour`), where every colour of the generator, the things and the hand-made art becomes a material of the town file.
A colour is taken into OKLab, where lightness, chroma and hue are apart and equal steps look equal.
Its lightness is kept (in the storm night a share of it), its hue is its own, and its chroma is capped (a role of `chroma_of` a little higher: the trim, DESIGN 6.2).
What shines keeps its lightness and takes the moment's one warm accent, as the lamps' light does.
The light is not in the palette: it is the sets of light of the config (above). The shade has no colour of its own: the game lights it with the zenith.
`TestLook` (`tests/test_look.cpp`) reads the light from the config and the materials from `data/town.dlt`; `tools/map/tests/test_palette.py` holds every material of the file to the palette.

## Passes over the picture

### Samples

`[render] msaa` (4; 1 off), `Models::SetSamples`, `Models::MakePicture`; DESIGN 12.1.
The frame's picture and the ripple's two are drawn with 4 samples a pixel, colour and depth, so outlines, hair and fine patterns do not shimmer.
The count is lowered to what the device can do for both formats (`CheckMultisampleQualityLevels`).
Whatever reads a picture reads it at one sample: before the water `CopyForReflection` resolves the colour (`ResolveColour`) and draws the depth's nearest sample with `PSNearestDepth` (`shaders/post.hlsl`), because a mean of a wall and the sky behind it is a depth where nothing stands.
After the scene each picture's colour is resolved for the ripple's composite, the bloom and the grade.
The colour's resolve is a full-screen pass (`PSResolveColour`) that weights each sample by 1 / (1 + its luminance after the exposure) before the mean (Karis 2014): the hardware's plain mean lets a bright lamp or sky carry the pixel against a dark roof, and the edge stays hard after the grade.
MSAA shades a pixel once and only gives the edges of triangles more samples, so a cut inside a pixel shader (the toon steps of the sun, the cloud's silhouette, lit side and rim, the overcast's steps, the end of a foam line or of the rain's sheen) is drawn one pixel wide by `AAStep` (`shaders/lighting.hlsli`): a smoothstep over the change of its input over one pixel (`fwidth`), taken where the neighbouring pixels run the same code (after the cloud march, not inside it).
Cut-out materials (`PSTextured`, alpha mode cutout) draw their edge by alpha-to-coverage (the blend is made in `src/render/ModelsTargets.cpp`): the alpha, sharpened to one pixel round the cutoff (`CoverageOf`), is the share of the samples covered; the picture's alpha keeps the moment.
A skinned MToon material still clips.
A photo's picture (`render/ModelsPhoto.cpp`) has the same samples as the frame's.

### Reflections

`shaders/reflect.hlsli` and `MarchReflection` in `water.hlsli` reflect the picture in the water.
Before the water, `Models::CopyForReflection` copies the picture and its depth at one sample a pixel: the water cannot read the target it draws into, nor the depth that tests it.
The halos read the same depth; nothing after it writes depth.
Each pixel of lying water walks its reflected ray through the copy in 56 steps, each a tenth longer than the last, and halves the last one five times (`MarchHit`, `RefineHit`; Light on the water, below).
A ray stops where it leaves the box round the island (`LeavesIsland`): one from the open sea that never crosses it takes no step.
It adds the colour found to the water's own before the grade (the copy is of the float picture), so both are graded once.
A miss keeps the sky.
Timed as `water` by `tools/perf.ps1`.

### Waves of the sea

`shaders/seawaves.hlsli`; `MakeSeaGrid` in `render/MeshData.h`; the set's `swell`, `sea`, `wind` and `sea_crests`; DESIGN 6.6.
The sea is a grid round the eye (`scene/TownEffects.h` `AddSea`) whose cells are 0.15 m in the middle and each ring 3.6 % wider, so a cell grows with the distance as a pixel's footprint does (255 x 255 vertices).
The grid ends at its square (720 m) and at the far plane; the sea goes on to the horizon in the sky's pass: a ray under the horizon meets the plane of the sea's level (`SeaFarDistance`), and where the grid does not hold that place (`SeaGridHolds`, 20 m inside both ends, more than the swell moves the grid) `PSSky` shades it with the grid's own `SeaShade` (`water.hlsli`), with no bed, no town and no depth written; elsewhere the grid draws over it. Both read the same functions, so where the grid ends they differ by under 1/255 in every set (measured with the grid left out).
`VSMain` moves its vertices by four Gerstner waves (`SeaMove`): the set's swell (height, length, bearing) and three smaller waves as parts of it; each point runs on a circle of the wave's height, omega = sqrt(g k), and a wave shorter than four cells is left out.
The pixel reads the waves at the place at rest (passed in `colourUv`): the analytic normal of the moved surface (`SeaSwellNormal`), the waves of the coast within 12 m of it, whose phase is k times the baked distance from the coast (`SeaCoastPhase`, the gradient of that distance their way in), and twelve short ripples that only turn the normal (`SeaRipples`).
The ripples run round the set's `wind`: a ripple at the angle phi from it has cos^4(phi) of the variance (`SeaSpread`, a directional spread with s = 2), so the slopes across the wind are a fifth of those along it, and the capillary roughness takes the same split; near the coast they are weaker, 0.3 of the set's at the coast and whole from 20 m out (`SeaShelter`, the lee of the quays).
Each ripple comes and goes in groups with short bent crests (`SeaGroups`: a slow noise that runs with the wind swells it, stills it and moves its crests; the variance stays the same). A plain sum of sines drew a comb or a net of straight crests wherever a pixel shows only two or three of the twelve. Rejected: fading the ripples out earlier, because the sea turns flat nearer the eye.
Nothing on the CPU reads the moving height: the swells are at most 0.3 m (a test holds it), so the sea level of the town file stays the mean.
The foam of the crests (`SeaCrests`) is a band just past each crest of the swell and of the waves of the coast, the lines of one phase being the fronts, bent a little by a slow noise and cut into arcs by a noise along the front.
It is pale and drawn within 8 m of the island where the set has `sea_crests` (the storm); by day its hard cut flashed up as white patches on the calm harbour (its distance without the mole: `IslandDistances` in `render/ShoreMap.h`, the map's second channel), beside the thin foam line that `ShoreFoam` reads from the depth behind the water, which comes and goes along a wall or a hull; the set's `sea_foam` is its brightness.
In the storm both are torn into froth by a noise of three sizes that drifts (`ShoreFroth`): the floor of a swamped boat lies level just under the water, all of it as near to the surface as a shore, and carried the foam as white plates with hard edges.
On the open sea of a set with `sea_crests` (the storm night) the broken water is read from the place and never from the swell's phase, so it lies in no rows (`SeaOpenCrests`): short bent crests across the way of the swell, cut from a noise longer across than along, with thinner foam behind them, kept in clusters of a slower noise.
A crest is at least three pixels high on the screen: farther off the noise is taken twice as large, and so on, the two nearest sizes mixed, as the strokes of a light are; its cut rises and falls once in 14 s, at a phase of its own place, so that a crest grows and dies; so they are drawn to the haze (700 m), and the sea seen from the lighthouse has a scale.
The body of the sea (`SeaUp` in `shaders/reflect.hlsli`) is the set's `sea_shallow` seen steeply and `sea_deep` toward the horizon (`SeaBody`), with the bed of the copy of the picture showing through shallow water, absorbed per channel along the way down and back up (`SeaThrough`, Beer-Lambert); the sea is drawn whole, so over the ground, the bed and nothing past it it is one colour, and far away it is `sea_deep` alone, for a hard horizon (The fog, above).

### The surge

`shaders/surge.hlsli`, `Models::SetSurge`; DESIGN 5.1, beat 5.
A bank of water runs over the quay: the height at a place is a smoothstep of how far the place lies behind a front that moves toward the houses at 9.5 m/s, with three crests 15 m apart on its flat top.
One number, the seconds since it began (0: none, `Models::SetSurge`), reaches the shaders in `seaEnergy.z`; the opening sets it (`TownSessionOpening.cpp`). `VSMain` lifts the sea's grid by `SurgeHeight`, the pixel tilts its normal by `SurgeSlope` (differences of the same function) and lays `SurgeFoam` on the lip of each crest.
The bank ends before the terrace, at both sides and out to sea, so the far sea, drawn on the plane of the sea's level, shows no edge. The line of foam of the old coast is taken away where the water stands over it.
Where the surge stands its water lets less light through than the sea's (`SurgeMurk`): in the clear water of the harbour the pale coping under it stood out as a band with hard edges.
What stands on the quay does not move with the water: the props are baked. Its foam hides their going under.
The boats ride it. The town file names each boat's middle and polygons (`TownData::afloat`, version 32, from `harbour.day_boats`), and `Bake` writes the middle into the vertices in the place of `uv`, which a polygon has no other use for (`kRidesFrom`). Since version 39 it also names the share of the everyday swell the boat takes, and a rope as a run of its own with its end on the stone and its end on the boat: the share grows from none at the one to the boat's at the other (`Afloat::ShareAt`), and lies in `uv.x` too, in 32 steps of 1000 (`RideAt`, in the shader `RideShare`).
What hangs in the wind is told the same way (`TownData::hangs`, version 36, from `Mesh.hung`): `Bake` writes how it hangs, how far each corner is from what holds it, and the way it faces (`StaticBatch.h` Hangs), and `MoveTown` in `shaders/models.hlsl` moves it in the picture and in the shadow alike. The stage's lanterns do both, first the wind, then the water, and so do the rags of her sail in the storm: the kinds are counted once more for what hangs on the stage and twice more for what hangs on its outer boat as the storm left her (`HangsAboard`), whose middles the shader knows (`surge.hlsli`).
`VSBatched` lifts such a vertex by the water round the boat's middle and turns it onto the slope there, 22 degrees at most (`SurgeRide`): one answer a boat, so none is bent, and no way along, so none comes onto the quay. Their ropes stay with the piles, under the water.
Without a surge that is one comparison a vertex. The squares of the batch are higher where a boat is in them (`kRideHigh`), or a lifted boat could be left out of a picture.
A boat's triangles have a kind of their own in the town file (`Kind::Shell`, version 35): drawn from the outer side alone, lit round with a crease of 47 degrees (`TownData::SmoothNormals`), and welded in the bake, so that equal corners are one vertex (`Weld`). Any other polygon is drawn from both sides with a face normal and shares no corner.
Measured on one boat of 5,760 triangles: 0.8 MB, against about 2.9 MB as an overlay. Rejected: one mesh for each kind drawn as instances, because the boats differ in load, colour and name, and the vertices of the batch carry the middle of their boat already.
Rejected: the boats as objects drawn one by one, 12 draws in every picture of the harbour for some seconds of the opening; a buffer of matrices with a boat's number in each vertex, a slot more for what two spare floats hold.
Rejected: the sea's level raised as a whole, which from above is a flat plate coming out of the ground.

### Light on the water

`WaterLights` in `shaders/water.hlsli`; `WaterSpecular`, `WaterLobe`, `GlintSteps`, `GlintSoft`, `WaterFresnelRough` in `shaders/reflect.hlsli`; `SeaFootprint`, `SeaShown`, `SeaSlopeVariance`, `SeaMirrorLift`, `SeaMirrorSpread` in `shaders/seawaves.hlsli`; the set's `glint`, `water_lamps`; DESIGN 6.6.
The sun, the moon and each lit lamp are mirrored by one microfacet model: a Beckmann distribution of the facets' normals with a slope variance on two axes, along the view and across it, Smith masking (Walter et al. 2007) and Schlick's Fresnel.
A pixel covers an ellipse of the water, its width across the view and that width over the sine of the view under the horizon along it (`SeaFootprint`); a wave is drawn as far as the ellipse, measured along the wave's own way, is under a third of its length, whole from a sixth (`SeaShown`; near the Nyquist limit of a half the last ripples crossed in a net), and the variance it leaves out, s^2 / 2 beside a constant for the capillary waves, goes to the two axes by its direction (anisotropic LEAN mapping, Olano and Baker 2010; Bruneton et al. 2010).
A low eye so loses the waves running toward it first: the lobe grows long along the view, the shortest ripples still drawn cut a light's image into thin rows near the eye, and far away the same slopes make it a smooth path; a test keeps the drawn and the left-out variance the same sum on each axis.
The lobe gives a low eye a path long toward it and the lighthouse a pool; the sun's disc and a lamp's glass widen it a little.
The image is painted in two steps of the lobe's shape (`GlintSteps`: from 0.06 of its middle, which makes a low sun's path 1.5 times the sun's width across, a test measures it), its strength the physical light at the lobe's middle up to a limit; the steps' soft edge widens with the pixel's footprint past 3 cm (`GlintSoft`), so the far image grades from step to step and the near one keeps hard dashes.
A lamp's image is then kept only in the strokes of the water (`SeaStrokes` in `shaders/seawaves.hlsli`): value noise fixed to the water and cut at one value, long across the view (a layer for each axis, mixed by the way the eye looks), bent, lifted and lowered by a slower noise so that lengths and gaps differ, its cells doubling with the footprint so that a stroke stays a few pixels high. The energy of the sea's glow is kept in patches of their own (`SeaDashes` in `shaders/seaglow.hlsli`), cut from two sizes of cells about three times as long across the view as along it, in a layer for every 30 degrees of the way the eye looks; the squeeze of the view makes thin level dashes of them, and a slow noise takes them away in places, so that they stand in groups with dark water between.
The sky over the rough sea is mirrored with a roughness-aware Fresnel and at least two slope deviations along the view over the horizon (`SeaMirrorLift`); the sky itself is one read of the map of the sky (Sky) at the level whose texels are as wide as the rays are spread across the view by the ripples the pixel leaves out (`SkyMapAt`). Near, every ripple is drawn and the clouds keep their cuts; far, the clouds' hard cuts are soft before they are mirrored (one ray a pixel mirrored them as upright blocks).
The town's image (the walk through the copy of the picture) is mirrored by the normal of the swell and the coast's waves with 0.3 of the ripples' tilt: one ray a pixel turned by the whole ripples drew thin bars of the town as dark outlines, and without them a lit window was one unbroken stripe.
Of the ripples it takes those a pixel twice as wide would draw: shorter ones break a hanging lantern into crumbs.
The steps of the walk (`MarchHit`) are so short that one is shorter than a lantern as far as the quay's are seen; what the halvings find counts only when the ray is really inside it (`SsrInside`), or a ray that passes behind a lantern drew its outline three times too tall, in fine lines.
A rope or a post hides a piece of the way: the walk remembers the last point in front of everything and meets the wall behind the rope from there, without a line of sky in the wall's image.
The plain view (L) keeps the image without the lamps; under cloud there is none (`RainGlint`).
The images do not know walls: a lamp behind a wall still lights the water.

### The glowing sea

`render/SeaEnergy.h`; `render/ModelsSeaGlow.cpp`; `shaders/seaenergy.hlsl`; `shaders/seaglow.hlsli`; `SeaGlowAt`, `SeaSpillAt` in `shaders/water.hlsli`; `render/ShoreMap.h`; the set's `sea_glow`, `sea_glow_dark` (what the energy counts for once the island's lights are out), `sea_glow_colour`, `sea_glow_fade` and `sea_deep`; DESIGN 6.6.
The light of the clear night's sea is an energy on the water, held in a half-float texture that lies still over the map of the shore, two texels to each of the map's (0.25 m, `SeaEnergyGridOf`): every stamp falls near the coast, inside the map with open sea round it, so the energy has no edge that could be seen from anywhere.
Once a frame, before the pictures, `StepSeaGlow` draws one triangle over the other of two such textures (ping-pong): each texel reads the last energy back along a slow drift with the swell, mixes in a little of its neighbours, keeps exp(-dt / `sea_glow_fade`) of it and adds the stamps of the frame (`SeaStamps`, `SeaStir`).
The stamps: the waves of the coast break where they come nearer the coast than a line of breaking, read from the distance the map tool bakes into the town file (`tools/map/town` `shore_of`, version 25, t18); they come in sets with a moment of their own along the coast, a big wave breaks farther out and brighter, the smallest not at all, each crest breaks in pieces with gaps, and the light is strongest where it plunges and where it slaps the wall or the beach. At the foot of the coast the water laps between the breakers (`SeaLap`), a thin line in pieces. The traveller's feet in the water stir it (a burst where they go in). Each stamp's brightness is log-normal (`SeaLuck`), and patches of plankton scale them all.
The crests that spill farther out need no texture: the energy a stamp would leave is written as a function of the seconds since the band of foam of the last crest reached the water (`SeaSince`, `SeaTrail`), so a lit band lies behind each crest and fades by `sea_glow_fade`. Near the coast they are the waves of the coast (`SeaRollers`, from the shore map's distance, out to 24 m; for a low eye about two thirds of their light is left, since it sees the bands close over each other, and mostly by their mean light, which `SeaDashes` cuts into dashes), on the open sea those of the swell, faint and out to the horizon (`SeaCaps`). A slow noise bends the crests; where along a crest and when it spills is one noise, smooth in both (`SeaNoise`, whose hash is exact in whole numbers: neighbouring cells agree on their corners at any distance), so an arc is long and thins out at its ends; gusts of wind about 50 m across drift over the sea and lower its cut, so the arcs gather in groups with dark sea between. A pixel too large for a wave takes the mean of its light.
The sea's pixel reads the energy at its place at rest (t19) and turns it into light (`SeaGlowLight`): none under a small energy, then a ramp from a deep blue through cyan to the set's white-cyan core, which only a high energy reaches, its light bent toward a limit so that a strong breaker keeps its colours (`SeaGlowLimit`; about a fifth of the coast's lit water turns toward it, a twentieth is white); a grain of soft sparkles in two grids, drawn again seven times a second, multiplies the energy with a mean of 1; farther away its cells double by octaves (the two nearest mixed) so a sparkle stays a few pixels across, and its contrast falls an octave at a time (`SeaGrain`); the energy read under the surface along the view adds a soft blue glow that slides against the surface. Past 20 m from the eye the glow fades, to half 50 m farther (`SeaGlowAway`), so the far glow is fainter than the near and goes into the night's haze. An eye high over the water (`SeaFromAbove`, 8 to 35 m) looks into it past the gaps between the ripples: the bands are whole for it, without the strokes, and fade four times farther out.
Where a crest of the swell has just passed something standing in the water (the depth behind the water is shallow: posts, hulls), it flashes and fades by the same `sea_glow_fade` (`SeaHit`, the time since the crest from the swell's phase).
The faces just over lit water (quay walls, posts, hulls) take its light, the water read 0.3 m in front of them with a quarter of the flash of a crest meeting them, at the waterline and falling by e over 0.18 m up (`SeaSpillAt`, in the scene's pixel); the bloom gives the halo. The plain view (L) has no glow.
Timed as `sea` by `tools/perf.ps1` (the step); the pixel's part is in `water`.

### Sky

`shaders/sky.hlsli`, read by `PSSky`, draws the clouds of the noon and the evening as heaps of cumulus in two flat tones, in three rows one behind the other (`SkyHeap`, `SkyHeapPaint`).
A ray is laid on Mercator's map of the sky (`SkyHeapPlace`: the bearing across, ln((1 + sin h) / cos h) of the height h up), which keeps the shape of small things, so a billow is round at any height.
A row is a ring of equal cells round the horizon (7, 11 and 19 of them), each with one heap or none, whole inside its cell: no pixel asks a neighbouring cell for a heap, and an empty one costs three hashes.
A heap is a union of discs, one place in each square of a finer grid; a disc stands there if its middle lies under a roof of two round bumps. The greatest r^2 - distance^2 of the discs, pushed by smaller billows, is above 0 inside.
The lit part is a second union: the discs near the roof, moved a quarter of a square toward the sun, so the line between the tones is a row of arcs too. Both numbers are worked out for the pixel itself and change evenly, so each line is cut one pixel wide by its own derivative.
The shade is the light of the sky: near the horizon's cyan by day, the zenith's violet round a low sun (`SkyHeapShade`). Round a low sun a rim three pixels wide lies inside the outline where the billow faces the sun; it takes the set's `sky_cloud_rim`, divided by the exposure.
The set's `sky_cloud_cover` thins the rows; at 0 (the two nights) none is worked out.
Rejected: a march through a layer of 3D noise (12 samples and a search of the surface). Its outline is the greatest density over a set of planes: at a coverage that leaves open sky it drew flat wisps and torn edges, no heap with a top and a foot could be asked for, and it cost 0.4 ms more in the sky and 0.13 in its map.
Low banks come from 3D value noise read on the direction round the horizon (no seam), squashed upright and lit by reading the density again toward the light; their two tones are mixed with the bare sky of the same ray, so a bank melts into the haze. Only the clear night has them.
Stars come from a hashed grid of rows and cells round the sky (`SkyStars`), each star whole inside its cell with a hashed place, size and tint, more of them where a slow noise is high, with a falling star per hashed period, as strong as the lighting set's `stars` (the clear night).
A low sun gets rings of white, cream, peach and pink round it (`SkySunRings`).
The overcast of the storm is three layers of heaps drawn on a plane (`SkyStormHeaps`), painted in four steps of slate, each 1.6 times the one under it (`SkyStormClouds`): the near heaps, the middle ones, the far ones, the open sky.
A heap is a union of discs, one place in each cell of a grid, and a disc stands there if a slow noise is high enough at its centre (`SkyBillows`): the greatest r^2 - distance^2 of the discs is above 0 inside, and its line at 0 is a row of arcs that bulge out.
That number is worked out for the pixel itself and changes evenly over the picture, so the outline is cut one pixel wide with its own screen derivative. A layer behind the inside of a nearer one is not worked out, and a cell too far off to matter is left before its noise is read, which halves the cost.
Two arcs meet in a sharp corner; there a second field, the smooth union of the same discs, is still above 0, and the light between them fades out (`SkyJoin`).
The same heaps read again a little toward the moon say which side of a billow is lit. The plane is met at 1 / (sin(height) + 0.6) and not at 1 / sin(height) (`SkyStormPlace`), so the far clouds keep their round shape down to the sea.
Behind them the moon has neither disc nor glow of its own (`RainMoonCore`, `RainMoonGlow`): the gaps near it and the edges of the heaps toward it are lighter.
Rejected: value noise on a plane cut into four values, whose contours are ragged stripes; and outlines cut from the smooth union itself, whose billows melted into blobs.
Rejected as well: a march through 3D noise with a large cover, because its outline steps from one plane of samples to the next (teeth of 2 to 5 pixels at 64 samples, smooth only at 256 and more), and its flat floor drew ruled edges.
`SkyContent` in `atmosphere.hlsli` puts it together for the sky and for the map of the sky.
The map (`render/ModelsSkyMap.cpp`, `render/SkyMap.h`, `PSSkyMap`) is what the sea mirrors: the sky over the horizon drawn once a picture into a texture of half floats, 1024 texels round the horizon and 256 from it up, and averaged down into its mip chain by `GenerateMips`, a prefiltered environment map.
Across lies the bearing (the sampler wraps, so there is no seam) and down the root of the angle over the horizon (`SkyMapUv`), so the rows lie closest at the horizon. The sun's and the moon's disc is left out of it: `WaterLights` draws their image. The stars are left out too: the finest ripples spread the light of a star over some hundreds of times its area, so the sea shows none.
It is measured in angles, so a resize keeps it and a lost device makes it again. Timed as `skymap` by `tools/perf.ps1`.
Under the horizon `PSSky` draws the far sea past the sea's grid (Waves of the sea) and leaves the rest to the grid.
Pure functions, run as C++ by `test_sky.cpp`.

### Rain

On level stone in the rain stands a film of water (`RainFilm`, `RainFilmMirror` in `shaders/rain.hlsli`, `SurfaceShade`): the stone under it darker, over it the map of the sky at a coarse level and each lamp in a long narrow lobe (`FilmLamps`, the sea's `WaterLobe`) in the peach the lamps have on a surface, its brightness limited (`RainFilmLimit`), broken by the grain of the stone, each size of it gone before it is finer than a pixel (`RainFilmGrain`).
The moon behind the cloud leaves no bright spot either: the peak of the sheen is bent (`RainSheenLimit`), so a bend of a path that leans toward it is no patch of chalk.
What of the town stands behind it is laid over it by a pass of its own (Wet ground).
`shaders/rain_drops.hlsl` draws the rain of the storm night: instanced quads made from vertex ids, fixed in the world, kept off by the shelter read from the moon's shadow map.
A second draw of the same file (`VSSplash`, `PSSplash`; `Splash...` in `shaders/rain.hlsli`) sets the splashes on the ground: one upright quad for each cell of 0.45 m in a square of 36 by 36 cells before the camera.
Nothing is kept from frame to frame: the hash of the cell and the clock give the moment, the place and the shape of its splash, and a cell between two drops gives no quad.
The vertex shader reads the height of the place in the map of the cover, which holds the highest thing over it, so a splash lies where the rain meets the town and never under a roof; where four heights round the place differ by 0.1 m (an edge, a cord, a pitched roof) there is none.
Rejected: a pass over the screen that finds the ground in the depth, which pays for every pixel; particles on the CPU, a state to keep for what place and time give.

### Wet ground

`PSWetGround` in `shaders/wetground.hlsli`, `Wet...` in `shaders/rain.hlsli`, `Models::DrawWetGround`; `RainOpen` in `shaders/surface.hlsli`, `Models::DrawCoverMap`; DESIGN 6.2, 12.1.
In the storm night the houses, the church's lit windows and the torch lie on the wet ground, and in every moment, fainter, in floors that are worn smooth or oiled.
The pass is one triangle over the picture after everything opaque, reading the copies made for the water; it is timed as `water`; at low quality it is left out (DESIGN 11).
For each pixel the place comes back from the depth, and the normal from the places of the pixels beside it.
Level ground sends three rays through the copy, by the walk of the water (`MarchHit`) in 36 steps in place of its 56 (`WET_STEPS`: 0.2 to 0.3 ms less; the image is drawn out, so the coarser steps do not show; with 28, small pale holes did), tilted a little apart, and mixes what they meet by the film's own mirror (`RainFilmMirror`); a miss keeps the sky that the film shows.
A dry floor takes the image by its gloss (`PAINT_KINDS` in `shaders/paintwork.hlsli`) and `PolishMirror`, without the film's waves, which made it look wet. The opaque pass leaves the gloss in the alpha of the picture, under 0 or over 1 (`GlossAlpha`, `GlossOfAlpha`): the last pass reads the alpha as the side of the ripple, 0 or 1 after `saturate`, so the number travels at no cost.
Around each hit the picture is averaged up and down over the lobe of the wet grain (`WetSpread`): nothing at the foot of a wall, long for what stands far behind the ground.
The image is strong in puddles and weak on the stone between them (`WetPuddle`).
The patterns are fixed in the world and fade where a pixel grows coarser than they are (`WetDetail`), so they hold still under a walking eye; toward the top of the screen the image fades, since the walls go on past it.
Ground under a roof is dry: the map of the cover is the town drawn from straight above into a depth texture of 2048 x 2048, again only when the props of the picture are others than those it holds, and a point is in the rain when nothing in the map is higher (`RainOpen`).
Four places are asked and one open one is enough, so a cord or a lamp post keeps nothing dry.
The film, the sheen and the images end there, and the moon lights that ground less, or it would shine beside the wet.
Rejected: a stencil bit for the ground, because the town is one batch and a wall and the floor at its foot are one draw; a target of normals and gloss, 32 MB at four samples for one pass.
Rejected for the shelter: the moon's shadow map, because the moon is low and the lee of every house would be dry.

### The last pass

`shaders/post.hlsl`, `render/ModelsPost.cpp` and `render/Grade.h` grade the picture onto the screen.
Every pass above draws into one float picture (`R16G16B16A16_FLOAT`, the two pictures of the ripple too) with its light as it is, a lamp several times 1; nothing is graded on the way.
Alpha holds which grade a pixel takes (`gradeMoment` of cbuffer Frame: 0 the scenery on the screen, 1 the one behind the ripple; the same when none runs), kept by every blended pass (the water, halos and rain leave alpha alone), because the ripple shows both.
The colours after the storm go by the prop state instead (`StormLook` in `shaders/frame.hlsli`).
One full-screen triangle then grades each pixel: the exposure, the style's contrast, saturation, highlight-to-grey, vignette and black level (`look_black`, a neutral light the darkest place keeps, DESIGN 6.2; `StyleGrade`), the soft shoulder, and an ordered dither against bands on eight bits.
At the ripple's soft edge the two grades are mixed by alpha.
Why: in eight bits a lamp and a sunlit wall are both near 1, so a bloom could not tell them apart; the halos, added before the shoulder, also keep their hue.
One pass, timed as `post`.
With `[render] smaa` (1; 0 off, read at start) the grade goes into a picture of eight bits instead of the screen, and `render/Smaa.cpp` draws SMAA 1x (`shaders/smaa.hlsl` over `third_party/smaa`) from it onto the screen before the overlay: luma edges of the gamma bytes (R8G8), blend weights by the search and area tables (RGBA8), then each pixel mixed with its neighbours in linear light; timed as `smaa`. It catches the stairs of cuts whose input jumps between pixels (a cloud's rim against its body), which `AAStep` cannot widen; `--shot` reads the back buffer after it and after the overlay.

### Letters in the overlay

`data/font.png` is one grey picture of 32 cells in a row, 64 x 64 texels each, in the order of `Glyphs12.h`: a distance field, 0.5 on the outline of the letter, with 8 texels round an em of 48 (`tools/font/atlas.py` says why a field and why 48).
A glyph is one rectangle with its cell; `PSText` of `shaders/overlay.hlsl` makes the distance into an edge one screen pixel wide, or into the soft dark round a subtitle (`OverlayBatch::AddTextShadow`).
Cell 0 is full and is what every shape reads, so shapes and text stay one draw call.
Kana and kanji keep the whole em of the dots; a Latin letter has the advance of its font, because in half an em each a narrow l stands adrift. `OverlayBatch::Advance` is the one source of it for what is measured and what is drawn, and the cells that lines are broken by are rounded up.
`data/font.tsv`, written with the atlas, lists its glyphs and advances. The program compares the list with `Glyphs12.h` as it starts: a text baked again without the atlas gives the dots and a warning, never wrong letters, and fails `test_text`.
Without the files the letters are dots. `tools/font/bake.py --check` fails when the atlas is of other texts, another font, another `atlas.py` or another list than the ones named there.

### Pictures in the overlay

`OverlayBatch::AddPicture`, `render/Overlay`, `shaders/overlay.hlsl`; the photos, the portraits and the album (DESIGN 3.11, 3.13).
The calls a screen needs:

```cpp
overlay.SetPicture("photo:E1", photos.Photo(6));  // a texture of the game by a name; again after a lost device

batch.AddRect(card.x, card.y, card.w, card.h, paper);                                // the border is a rectangle under it
batch.AddPicture(photo.x, photo.y, photo.w, photo.h, "data/portraits/a.png");          // a file ...
batch.AddPicture(photo.x, photo.y, photo.w, photo.h, "photo:E1", {1, 1, 1, alpha});  // ... or the name; the tint's alpha fades it
batch.AddPicture(x, y, w, h, "photo:E1", {}, {0.0f, 0.1f, 1.0f, 0.9f});              // a part of it: left, top, right, bottom of 0 .. 1
batch.AddText(...);                                                                  // over it, because it is added later
```

The batch keeps the name of a picture and no texture, so it stays free of Direct3D, is tested without a window, and a layer kept over a lost device names nothing that is gone.
Rejected: a pointer to the texture in the batch, which a lost device would leave pointing at a dead object.
The list is cut into runs of one picture (`Runs`) and each run is one draw call in the order of the list, since a later thing covers an earlier one; sorting by picture would save calls and break that order.
Shapes and text have a pixel shader of their own (above); a run chooses the shader with its texture.
A picture's view and the back buffer's are both sRGB: the shader works in linear light and a picture with a white tint keeps the bytes of its file.
A photo of 512 pixels shown at 80 is read from its mips, between two levels (trilinear).
A picture that is partly clear needs its clear pixels in the colour of its edge, because the filter mixes colour and alpha apart; photos and portraits are opaque.
A file is read at its first draw and kept; `Overlay::ForgetPicture` has it read again once it was written anew.
A file that cannot be read is a plain grey card, and the log says so once.

### Depth of field

`PSFocusTake`, `PSFocusBlur`, `PSFocusLay` in `shaders/post.hlsl`, `Models::DrawFocus`, `TownSession::FocusNow`, `render/DepthOfField.h`, `[focus]`; DESIGN 6.7.
It runs in close views only, between the resolve of the samples and the bloom, so that a lamp out of focus glows as the disc it has become.
The first pass brings the picture to half its size as colour times circle, with the circle in the alpha: a sharp pixel weighs nothing and cannot bleed into the town behind.
The second gathers 32 points on a spiral of the golden angle; a point counts when its own circle reaches the pixel, and one farther away with the pixel's circle at most, or the far shore would run over a post before it.
The third lays the result over the sharp picture, whole where the circle is two pixels wide.
The depth is the copy at one sample that the water made before it was drawn, so the sea takes the depth of its floor, and during a switch, when that copy belongs to one of two pictures, there is no depth of field.

### Bloom

`PSBloomPrefilter`, `PSBloomDown`, `PSBloomUp` in `shaders/post.hlsl`, `Models::DrawBloom`, `render/BloomSettings.h`, `[bloom]`; DESIGN 6.3.
Before the grade, the float picture times the exposure is cut at a threshold of luminance with a soft quadratic start (`knee`) into half its size.
The threshold is the set's (`bloom_threshold`, chosen by the picture's alpha), because the evening is a bright picture and the night a dark one.
The threshold is of luminance, so the peach sky of the evening, high in red alone, does not glow all over.
The four taps of that first step are averaged with weights 1 / (1 + luminance) (Karis) so a lamp one texel wide does not flicker.
Four more steps halve it (the dual filter of Kawase: the middle and four diagonal taps of the bilinear sampler).
Then each level is brought back up as a tent of eight taps and added to the one above times `radius`.
The half level ends as the sum of all five, divided in the grade by 1 + r + ... + r^4 so the strength does not change with the radius.
The grade adds `strength` of it, pulled by `tint` toward the hue of the moment's light (the sun or moon of the picture's set, at a luminance of 1).
Levels in `R11G11B10_FLOAT` (no alpha, no sign: 32 bits a texel).
Off in the plain view (L).

### Halos

`HaloPS` in `shaders/atmosphere.hlsli`, `HaloScatter` in `shaders/lighting.hlsli`, `Models::DrawHalos`, `town::AddHalos` (`HaloNear`: gone for an eye that stands in the sphere), the set's `halo`, `[lighting] halo_core`; DESIGN 6.3.
After the water, a sphere is drawn round each of the 36 nearest lit lamps, only its back faces, so each pixel of it is drawn once whether the eye is outside or inside.
The pass reads the depth at one sample of `CopyForReflection` at t4 and needs no depth test, because the shader ends the glow at the first surface itself.
For the ray of a pixel it sums the light the air scatters from the lamp, 1 / (core^2 + r^2), from the eye to the surface.
The sum has a closed form (an arctangent), scaled so a ray straight through the lamp with nothing behind it gives 1; the core is added to the distance so the lamp's own glass does not hide its heart.
A post or a body in front of a lamp ends the sum before it reaches the lamp, so the glow is never drawn over it; the glow fades to 0 at the sphere's rim.
A lamp that flickers moves its light and its halo together (`LampFlicker`).
The glow of a street lamp is only added to the picture. The lighthouse's (`kMatHaloOver`, made by `AddLantern` only) also dims the sky behind the lamp by its alpha (blend state ONE, INV_SRC_ALPHA), because its orange added to the deep blue of the clear night is violet; what stands before the lamp, its own panes among them, is not dimmed.
The clear panes of the lighthouse's lantern (`kMatPane`, `PanePS`) go through the same pass, before its glow: they read the same depth and are blended by the same state, and no strength of a set of light touches them.
Covering the ground behind street lamps too was tried and rejected: dirty yellow discs with dark rings.

### GPU time

`render/GpuTimer.h` keeps timestamp queries in a ring of four frames, never waited on, and `core/CostMeter.h` the parts of the frame on the CPU. Each time is the median of the last 240 frames: a mean carries a frame that waited for another program for a second, and showed 14 ms for a view of 6.
A timestamp cannot tell whose work lies between it and the next. A second program that waits for the same panel comes in at the same place of every frame, which no median drops: beside another game the people of one view took 2.4 ms in place of 0.24 and the frame 7 in place of 3.3. So `--perf` reads how busy other programs keep the engine (`GpuOthers`), and `tools/perf.ps1` calls such a view disturbed. Rejected: the least time in place of the median, since the disturbance is there in nearly every frame.
`tools/perf.ps1` prints a table of each (`sky` is the sky's pass with the far sea; `towncast` and `plantcast` are parts of `shadow`); the title bar shows the whole of the GPU alone.

## Materials

A model drawn with a material is a textured shape (`TexturedVertex`: place, normal, uv, with its own layout and `VSTextured`), its material and its place (`MaterialModel`).
The sizes of the vertices are in [Conventions](CONVENTIONS.md), Rendering.
The fields of a material are those of glTF, so the cooker of the characters can copy them.

### Colour textures

`render/TextureCache` reads each file once through WIC (the key folds slashes and case, as Windows does).
It uploads it as `R8G8B8A8_UNORM_SRGB` with a full chain of mips made by `GenerateMips`, which on an sRGB texture averages in linear light.
The colour pictures of a figure are packed on the way in blocks of 4 x 4 pixels (`render/BlockColour`, BC7 mode 6), a quarter of the memory; their mips are then made on the processor, as the GPU cannot draw into blocks.
Of the drawn shade of a face the shader reads the red alone, so it goes up in one channel (`Texels::Red`): 25 MB in place of 101, measured with 19 faces. The body's mask keeps its four channels, as the tights and the neck read three of them.
A picture that loses more than 46 dB allow (the irises), the normal maps and the masks stay as they are.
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
The file (version 6) holds what the character shader, the expressions, the springs, the gaze, the tights and the skirt need: the MToon part and the finish of each material, normal maps, a mask (the tights' on the body, the drawn shade's on the face), the skirt's cage, each expression, the spring chains with their colliders, and the look-at; the game refuses any other version, and the log says to cook it again.
Tangents are worked out offline (Lengyel's method, made square to the normal), since derivatives on screen break along UV seams.
An expression is stored as the moves of its vertices (its morph targets times their weights, summed), one sum per expression for the game.
A spring joint carries the place of the next node of its chain, so the tail nodes, which no skin holds, need no joint.
`SkinModel` reads and keeps all of it; the drawing uses the MToon part, the tangents (The light of a character), the expressions (The face), the springs (The springs) and the look-at (The gaze).

### The pose on the CPU

`render/SkinModel.h` uses row vectors, as DirectXMath does: `global(j) = turn(j) * localBind(j) * global(parent)`, `skin(j) = inverseBind(j) * global(j)`; at rest every skin matrix is the identity.
All joints of the model are kept (up to 256); a pose turns the ones it names, the rest stay at rest.
A joint's own axes are not the model's (VRoid's hips lean, its thumbs are rolled), so a turn meant round a model axis is first said in the joint's axes by the turning rows of its inverseBind (`TurnInModelSpace`).
The base pose (`RelaxedPose`, for a character without clips) turns each upper arm 70 degrees from its T-pose line toward model -Y round the cross product of the two, and bends each forearm 12 degrees toward the front.
The bone's line comes from the rest places of two joints, so neither the side nor the joint's axes need be known.
`JointPlace` gives where a joint is in a pose (its rest place times its skin matrix).

### The skinned pass

`ModelsSkinned.cpp` draws after the material models, in the picture and in the shadow pass.
A model's joint palette goes into cbuffer Joints (b5: 256 `row_major float3x4`, 12 KB) and its world matrix into cbuffer Object; the middle of the boat it is on stands behind the palette.
Then each part is drawn with its material through the same `BindMaterial` as the material models, so a cutout part casts the shadow of its cut.
VRoid exports nearly every material as cut out, the face and the body too; the cooker writes one as opaque when no texel under its triangles is clear (`cook.close_uncut`: 9 become 3 for Nagi, 12 become 3 for Sora), so its shadow needs no pixel shader.
The shadow pass draws coarser triangles (`render/ShadowShape.h`): when the model is read, the corners of a part that lie in one cube of 2.5 cm at rest become one of them, and the triangles that shrink to a line are left out. They name the same vertices, so the pose, the cloth and the face move them too.
A figure that a view cannot see is left out of it (`FigureOutside` in `render/Culling.h`): by the camera for the picture, by the box of the light for each slice of the shadow map.
`VSSkinned` (`shaders/character_pass.hlsli`) blends the four matrices of a `SkinnedVertex` (position, normal, tangent and UV, joints `R8G8B8A8_UINT`, weights `R8G8B8A8_UNORM`), hands the moved vertex to `VSTextured` and turns the tangent by the blend and the world matrix.
The palette is a constant buffer: 12 KB fit easily in 64 KB, it needs no view and is written like every other cbuffer.
A structured buffer pays only past about 1300 joints or for many characters in one instanced draw.

### The people

Who has a model is a row of `data/cast.tsv`: a name and a cooked file, its clips the .dla beside it. A person whose file is not there is the coloured placeholder, so the models come one by one and need no code. Of somebody with more than one set of clothes (`data/outfits.tsv`) one set without its model is an error in the log, for the other is worn in its place and looks right; `tools/package.ps1` stops when some of the people are cooked and others are not.
What a person wears where is a row of `data/outfits.tsv`: the place and another row of `data/cast.tsv`. The name stays the person's, so the talk, the song and the company know nothing of it; `Cast::Clothe` puts the figure into `Placed::wears`, and the portrait follows it.
Of the models of one person only the worn one is in the video memory: `Models::PutAwaySkinnedModel` lets go of its buffers and of the pictures that nobody else wears, and `TakeOutSkinnedModel` brings them back within the frame from what stays in the main memory (the vertices, the outline's ways, the shadow's triangles, the packed pictures). In a ripple between two places with different clothes both are on the screen, and both are held until it has passed. A photo that shows the other clothes holds them until 60 frames have passed with no such photo (`cast::ClothesLeave`): after a change several are drawn, one a frame, and each took the same clothes up and down again, 4 to 13 ms a time.
The third column says how much a line of talk shows on the face (`quiet` or `open`); two more, which may be left out, name the smile a person wears while Suzu sings and how much of it.
Who watches is data: the idle `watch` of `data/stands.tsv`, and the group `audience` of the opening. The group `song` of `data/ending.tsv` (the idle `listen`) looks at her with a calm face. `cast::WatchStage` gives them their faces; `cast::HeardBy` turns eyes and heads to her within 8 m, and whoever watches turns to Nagi when she comes close (who listens does not).
Where everybody stands in a frame is one list (`TownSession::PeopleNow`); `app/Cast` draws those who have a model and `AddPlaceholders` the rest. Figures with the same file share one model on the GPU, three of them at a time.
A scene keyed for its figures has clips of its own, in a second file beside the model (`player_scenes.dla`, `sora_scenes.dla`): a figure of the group `embrace` in `data/ending.tsv` plays `embrace_in` once and then the loop `embrace`, and its feet move on by the metres of the steps in the clip. The two begin in the same frame, so their hands meet by the keys alone; rejected: moving the hands onto the other body while the game runs, which would hide a wrong key and needs both poses at once. While a scene has a figure of Nagi, the steered one is not drawn.
A person stands in the three moments at once, each in its own prop state, and a photo may show a fourth pose. So a model has three seats in the world and one for the photos: they share vertices, indices and materials (`Models::CopySkinnedModel`), and each has its own pose, springs, skirt and face. A seat is found again by the nearest place, and a jump of more than 0.6 m starts its springs anew.
A person's loop (`stand`, `sit`, `talk`) is 5 to 12 s long and holds one change of the weight and its way back. Over it `app/CastPlay` plays small acts: clips `stand_1`, `stand_2` .., keyed as moves that leave the loop at its phase 0 and come back to it there. An act may begin anywhere in the loop and is blended in over 0.8 s, its end needs no blend. `cast::ActClock` says when and which, a small generator seeded by the name, so two people never keep the same time and a played run repeats.
Who stands with whom, and how many seconds lie between two acts, is a row of `data/company.tsv`. For two in a row every second act is the loop's `_ask` (`stand_ask`, `talk_ask`), but not for those who came to watch or to listen; the other one turns the head and a share of the chest to them at once (`HeadLook`, the same that looks at Nagi) and plays the `_answer` of its own loop a second later. Who stands before Suzu, up to 8 m away, keeps the head on her and has `listen_1` ..; the first to begin one draws the others after them, each 0.1 to 0.5 s later by their name. Whoever has none stands and listens: their own acts belong to their day (Gou looks round at his work). A clip that is not there is left out, so one of two may have none.
Nobody but a listener begins an act while Nagi is within 3.5 m over the ground, where a head is half turned to her and a talk may still go on, or while they talk: an act on its way is blended back to the loop. The people of a scene of the ending are posed wherever Nagi is, as the camera is there for them.
Rejected: acts only at the end of a round of the loop, whose answers would come up to twelve seconds late; pairs found by the distance between two people, because some who stand close look at the stage; loops of half a minute with the acts inside them, which would repeat in one order.
The skirt is made from the model's own joints and cage as Nagi's is, one object a seat: nothing of it is written for one person.
A figure in motion costs the CPU 0.6 ms with a skirt of 16 pleats and 1.2 ms with one of 24 (Release, laptop), so a figure farther than 25 m from Nagi, or of a moment that is not on the screen, keeps its pose.
Rejected: one seat that moves to where the picture is, because a switch shows two moments in one frame; a tint for each crowd figure in the shader, because the cook writes another colour as another file.

### The face

`render/CharacterFace.h` keeps the weight of each expression of a character: the face set by name (`SetFace`, fading in as the one before fades out), and the blink.
The blink runs by itself every 2 to 6 seconds, from a small generator of the face's own, so the same seed gives the same blinks.
VRM 1.0's rules apply: a binary expression shows 0 or 1, and an expression that overrides the blink, the look-at or the mouth holds them at 0 or weakens them by its own weight.
When the weights change (a blink, a fade), `SumMoves` adds up the moves of the expressions that show, one float4 a vertex, and `Models::SetSkinnedMoves` sends them to the model's buffer at t13; `VSSkinned` adds a vertex's sum to its rest place before the skinning, found by `SV_VertexID` (the draws use no base vertex).
The sum on the CPU costs less than its upload while one or two expressions show at a time; a list of moves per vertex with the weights in a cbuffer would pay only for many mixed expressions, such as lip sync on every line.
`--skin-face NAME` shows an expression on the test figure.

### The springs

`render/SpringBones` swings the spring chains (hair, tie; the skirt moves on its own, below) on the CPU each frame by the formula of VRM 1.0, after the clips and the foot IK and before `SkinMatrices`, so their turns go to the GPU in the same joint palette.
Each tail is kept where it was the last two steps, in the space of its chain's centre joint (the spec's `center`; VRoid names the figure's root for every chain), so walking and turning give no inertia and only the body's animation swings the hair; a chain with no centre keeps its tails in the world.
The step itself is made in the world: the next place is the last plus its motion less the drag, plus the pull back toward the bone's direction at rest (stiffness) and gravity, set back to the bone's length; the joint then turns by the shortest turn from its rest direction to the tail.
A collider keeps the tail out at the nearest point that also keeps the bone's length, where the bone's sphere meets the collider's; a capsule is the ball round the nearest point of its axis.
One push can leave the tail inside: a capsule further along its axis, or another ball that overlaps the first (the balls of an arm), so the pushes go round all the chain's colliders again, four rounds at most.
VRoid's hair joints hit at 0.1 to 1 cm while their strands lie 1 to 3 cm round the bone, so the cooker widens the hit radius to the strand's own thickness, never past the room at rest, and puts a ball in each ear for the hair (`tools/skin/cook.py` Hair): a swinging strand keeps its thickness off the head, the ears and the collar, and the hair at rest stays where VRoid put it.
The chains are swung parents first, each against the pose as the chains before it left it, so a chain hanging from another's joint follows its swing.
A joint of the hair stays within `[motion] hair_swing` of its rest, a cone as VRM's extension VRMC_springBone_limit has it: without it a fall gathered the locks to a knot or laid them over the face. Up to 0.6 of the cone the bone is free, then it nears the edge more and more slowly (`InCone`); the tip has a wider cone (`hair_swing_tip`) and the camera one of its own (`camera_swing`).
The springs step at a fixed 60 Hz, as many steps as a frame's time holds and the rest carried on: the inertia is a step's motion less the drag, so steps of another length would swing them otherwise (at 240 Hz a skirt settled twice as fast as at 60).
A frame is held to 1/30 s, and a frame of 0 s takes no step.
A jump of more than 2 m in one frame, a pose that is not a number, or first person (the body not animated) sets the tails at rest instead of swinging them across the island.

### Wide sleeves

`render/Sleeve` hangs the sleeves of a kimono from the arms. The cook lays VRoid's round sleeve out as a flat bag that lies behind the arm at rest (`dress.py` `sleeves`), and each side gets a spring named `SleeveLeft` or `SleeveRight`: no spring is swung, the game knows the sleeves by the names and how free a vertex is by the weight of that joint.
What is simulated is one sheet in the middle of each bag, 9 points along the arm by 8 down, its top row held on the axis of the arm. The two layers that are drawn lie on both sides of it at their own thickness, through a smooth surface over the points, so they cannot cross and a fold of the one is a fold of the other. The forearm's turn about itself is not in the sheet at all.
The points go by their inertia in fixed steps of 1/120 s, then ten rounds put the lengths right: down the cloth the length is kept, along the arm it may gather to 45 % and not stretch, the diagonals keep it from closing like a lattice, and a small share of each bend is taken out. That share is small for a reason: from 0.1 on the sleeve of a bent arm spread flat in the plane of the arm and did not hang. The rounds go to and fro, as in one direction the cloth drifted to that side.
The body is a table: how far out the trunk, the sash and the skirt's cage reach, at 56 heights and to 48 sides, measured anew each frame. A point is pushed out of it along the way from the middle of the figure, and so is each drawn vertex at the end, since the bag round an arm laid on the waist is pressed flat on that side.
The motions were made for clothes that lie close, and over a sash and a full skirt a hand at the waist was 3 cm deep in them. So before the sleeves each upper arm is turned until the whole forearm is out of the table. A hand that a fade takes from the back to the front through the middle of the body goes round by its own side.
Long hair lies on the sleeves: at the end each lock that hangs down to them is turned outward, away from the middle of the figure, until its end is outside of the cloth, and comes to lie there within a tenth of a second. A sleeve that gave way to the hair was tried first: it let the hair through or leapt, since the arm holds the cloth from the other side.
The order of a frame is the legs, the skirt over them, the arms on the skirt, the sleeves over them, the hair over all. The GPU reads both cloths as one run (`JoinCloth`).
`tests/test_sleeve.cpp` checks the build, a level arm, a turned forearm, hands in the trunk, the drawn cloth against it, a sweep at three frame rates, the resets and the hair.

### The skirt

`render/Skirt` moves the traveller's skirt in place of its six spring chains, whose gaps let the legs through (DESIGN 6.7).
VRoid's skirt is a smooth cone with its pleats painted on, so `tools/skin/skirt.py` (`cook.py --skirt`, by `[skirt]` of the look) puts a new one in its place: for Nagi 24 knife pleats of 1680 vertices, fitted to her waist and hips and flared to the hem, with the stripes and the shade of each fold in one picture. A face and the fold under it are a few millimetres apart, so both are cut along diagonals of one direction and bend alike; cut against each other they crossed at every row where the cloth twisted.
Under the pleats is a cage, a closed grid of 13 rows by 48 columns that the cooker lays along the creases and writes after the figure's vertices; no part draws it. At load `BuildSkirt` binds each drawn vertex to the nearest triangle of the cage by three shares and an offset in the frame of the surface there (`BindToCage`), and `RemoveSprings` takes the skirt's springs out.
A pressed pleat keeps its shape and turns about the waistband. So what the legs do to a link of a column of the cage is one number, the angle it is lifted by, in an upright plane through the waistband that turns with the hips.
Each frame every vertex of the hips and the thighs within 6.6 cm of the plane is seen from the point the column hangs at: its angle from straight down, less the angle of the pleat at rest at the same distance, is what it asks for. A link takes the most that is asked at its own distance from the waistband or further on; past the last place the leg asks for, the cloth bends down over it and hangs.
One angle for the whole column let a side that the hip touched under the waistband stand out like a board.
Close to the waistband, in the fold of the hip, that angle says little, so nothing nearer than 9 cm asks and what is further asks for all of it from 16 cm; and no column is lifted further than a thigh is raised toward its side.
`Spread` then takes the lift round the ring. A pleat has cloth folded away, so it opens and lets the one beside it hang: a lifted column takes along those near it by half a wave, six columns wide or as many as keep the fall under 0.30 radians a column, and the sides hang while the front lies on a raised thigh. Spread wider, the whole ring went up with one leg. Then the mean over three columns is taken; the mean of what is level over its whole width is not lower, so the smoothing puts no leg through.
Each link of a column has a damped spring toward its angle at rest, moved by the body's change of speed (`[skirt] inertia`) and by the air she runs into (`[skirt] air`), and stops at the lifted one. The springs by the waist are the faster ones and those of the hem the slower (`[skirt] trail`), so a pleat let go bends on its way down; with one rate for all of it, it came down flat.
Every column is drawn toward the mean of the two on each side (`[skirt] even`): one that the leg let go a moment after the next stood out of the hem as a point.
The air is what lays the front on the thighs: without it the swing of the cloth is slower than a run's stride, and the front stood open like an umbrella over a leg that had long gone down. The spring is linear, so a frame takes its exact solution: no substeps, and the same fall at every frame rate. A leg that comes up takes the skirt along; one that goes down leaves it to swing after.
A drawn vertex takes the place its shares give plus its offset, and its normal in the frame of the surface; `VSSkinned` reads both from t15 for the run named after the palette in cbuffer Joints.
In the picture the body between the skirt's hem and its top is written 4.5 cm further from the eye in depth alone (`VSSkinned`, `clothSpan`), so where a bent hip comes through between two columns the skirt is what is seen; and the cooker takes out the body's triangles from the top of the thighs to the waistband (`skirt.py` `hide`), as in the fold of a raised hip the skin comes up as high as the band and no skirt is outside it.
The motion has its part in it: a thigh raised level with the hips pitched far ahead stands over the waistband, so the sprint leans from the back (`player.toml`).
The skirt was cloth before: 624 particles solved by XPBD in eight substeps on the GPU, with capsules for the legs, a backstop on the body, a tether to the skinned place and a ceiling at the waist. The length of the cloth, the leg and the waist each moved a particle their own way in every step, so where they disagreed it twitched, and it hung on a raised thigh as a sack. Tried on the way: the angle of each link as a string drawn over the leg, which has no twitch but the same sack.
`render/HandRoom` then turns the upper arms out so far that wrist, knuckles and finger tips have 2.5 cm to the skirt's nearest link: the skirt hangs by the legs alone, so the arms can follow it. It is measured on the pose before it, so it does not feed on itself.
The hands were cleared by keys before; the next motion, or a fade between two, had one in the cloth again.
Under a skirt whose hem lies below the knee the shins ask as the thighs do, and a column may be lifted as far as the ankle stands from straight under the hip: in a step the leg left behind draws the back of the cloth out.
The cost on the test machine is logged every 600 frames ("skirt: ... ms a frame on the CPU").
`tests/test_skirt.cpp` checks the build, the pose at rest, a raised thigh, a swing, the fall, three frame rates, inertia, the air, the hands and the resets.

### The gaze

`render/CharacterGaze.h` turns the eyes toward a target (VRM 1.0 look-at of the type "bone"; VRoid writes no other).
The angle to the target is found from the look-at's offset in the head, in the head's frame as the pose has turned it, so a turned head or a turned figure with the target ahead of it turns no eye.
Each eye turns by the spec's range maps: the angle held to the map's input range and scaled to its output, by the inner map toward the nose and the outer map away from it, round the model's axes as they are in the eye at rest (`TurnInModelSpace`), after the pose and before `SkinMatrices`; no spring hangs on an eye, so the springs may come after it.
The look-at sets the eye's turn in place of the clip's, as VRM does; past 90 degrees to the side the turn fades, gone at 120, so the eyes come back ahead for a target behind the head instead of flipping from one side to the other.
The figure of `--skin-test` looks at the camera; its eyes turn only when it has `leftEye` and `rightEye` joints, as a cooked character given by `--skin-file` has and the committed test figure has not.
The traveller's target is that of her head (Look and idle, below).

### The props

`render/CharacterProps.h` gives a figure a rigid prop: `AttachProp` adds the prop's mesh to the character's own after the model is read, every vertex held by one joint at full weight, with a part and a material of its own.
The GPU skinning then carries it with the joint, and the character's draw gives it the figure's light, shadow and outline; a draw of its own with the joint's matrix each frame would have needed a second path through `Models` for the same result.
The prop is placed by an offset in the model's axes at rest from where the joint is at rest, so a VRoid joint's own turned axes never enter it, and is taken into the space the mesh is bound in by the joint's inverse bind matrix, so a file bound in another pose still holds it at the joint.
`--skin-prop JOINT` hangs a test box under that joint of the figure of `--skin-test`.

### The camera on its strap

`tools/skin/carry.py` adds them to the figure as it is cooked (`cook.py --camera`), as one part with one material whose colours are tiles of a small picture; a tile has the weave of the webbing, the seam of the pad or the grain of the leather in it.
The strap lies in the plane through the left shoulder and the right hip. In each of 720 directions round the body the outermost cloth is found by a ray, and a line over these heights is averaged with its neighbours again and again and never let under the cloth (`draped`): the number of times is the strap's stiffness. Rejected: the convex hull of the section, which is what a taut string does; it touched the shoulder, the chest and the hip and stood off everything between them, so the strap looked like a hoop and the camera like a sticker.
Across it is a flat ribbon of one width, square to its way and to the body's normal under it, over the highest layer of cloth there. Every point has the joint weights of the nearest cloth, averaged along the strap. What a texture makes clear is no cloth: VRoid's blouse carries the skirt of a coat that is not worn.
The camera hangs in the strap: turned 44 degrees toward its slope, the upper ring in the strap's plane, so that the shoulder, the ring and the camera are one line; its back is on the blouse. The light that does not get in between is painted on the blouse (`[[cast]]` in `data/character/nagi.toml`), last of all shades: the picture before it is kept as `NAME_bare.png`, and `Models::HideSkinnedPart` draws with that one.
It is held by a joint of its own, a spring of one bone like those of the hair, so it swings a little late and settles after a stop. The joint belongs to the bone that moves the cloth under it, the chest. On the lower back's bone, as it was, the strap bent by 36 degrees above the camera in the run and went into the collar in the air. The strap goes over from the camera's way of moving to the body's within 55 mm above, below the collar, and 100 mm at the hip.
Its shapes are rings of points joined (`Mesh.loft`), with normals averaged round each edge, so its edges are lit as round ones; only the large parts have an outline.
A strap made by hand in Blender was rejected: it would be wrong after every change of the clothes.
Until the tin box is open the camera is left out of her draws (`Gpu::WearCamera`, `Models::HideSkinnedPart`); the ending keeps it on.

`render/CameraReach` takes it from her back. One number, the share of the raise done, gives the whole pose on top of the clip, the springs and the walk, so the act turns round anywhere and there is no state to keep.
The hand meets the camera where the strap and the spring have it at that moment; from then on the camera's joint is led and the arm follows it, solved as two bones. The wrist bends 70 degrees at most, and the arm is solved a second time for the palm, which is what has to stay on the camera.
The elbow is given a side for each part of the act. Where that side lay along the arm it was none, and the elbow went from one side to the other within a frame.
She is drawn up to two thirds of the act: past that the view is at her shoulder. Rejected: a keyed clip, because the camera is at another place in every phase of the walk.

### The light of a character

`PSCharacter` (DESIGN 6.7, `shaders/character_pass.hlsli`) lights an MToon material by the formulas of VRM 1.0 (`shaders/character.hlsli`, tested as C++ by `tests/test_mtoon.cpp`).
The cosine to the sun or the moon, moved by the shading shift, picks between the lit colour (the base colour) and the shade colour through a ramp as narrow as the toony factor makes it (`MToonShading`); the shadow map and the clouds turn a point to its shade colour.
The sky light is added on the lit colour, made even in every direction by the GI equalization, then the lamps in their smooth fall-off, the fog (`ThroughAir`) and the last grade.
VRoid's emission (the hair's highlight) is lit by the light that falls there, the sky's too, so nothing glows at night away from a lamp; the matcap and the parametric rim are added times as much of the falling light as the rim mix says.
Every light keeps only the moment's `figure_hue` of its hue (`LightHue`): a figure is partly tinted by the moment, and the skin stays a skin colour.
The face and the body keep the same share, so no seam shows at the jaw.
The normal map bends the normal in the frame of the cooked tangents; the face takes the drawn shade below instead, and the normals of its sphere, moved with the head (`FaceCentre`), for how much of each lamp reaches it.
`render/CharacterLook.h` makes cbuffer Toon (b7) from the cooked values; the textures are t8 .. t12, the normal map and the outline's mask read as plain numbers, without the sRGB curve, through `TextureCache`.

The eyes and the brows blend (glTF BLEND) and are drawn after the opaque parts, in the file's order, tested against the depth with less-or-equal and without writing it: VRoid lays the catchlight on the very triangles of the iris, and with less it was never seen.
Cut out at their alpha instead, as they were before, the lash line and the iris had stepped edges.
The brows are then drawn once more at 0.4 of their opacity, pulled 6 cm toward the eye (`VSThroughHair`): more than the fringe stands off the brow, less than the head is deep, so they show through the hair and never from behind; a stencil of the hair would do the same and needs another depth format.
The cut-out parts (hair, clothes) take alpha-to-coverage, as the leaves do.
`cook.py --look` puts the colours of `data/character/nagi.toml` over the file's and changes the eyes: the lids a little lower at rest (`rest_face`), the iris toned down from the lid to its foot (`paint_ramp`), and the catchlight painted anew (`paint_catchlight`), whose dot in VRoid's picture lies under the lash.
The same file says what is made anew from the cloth, in metres on the figure at rest, so a second person is a second file (`data/character/sora.toml`) and no code:
`[skirt]` the measures, colours, pleats and lines of waves of the skirt (`skirt.py`, Cut). With `waist` a dress is cut through there (`parting.py`): each triangle the height crosses is cut along it, its new corners taking every value from the edge's two ends, so the surface stays; the bodice stays VRoid's and the skirt is sewn on. The waistband then goes with the bodice's joints alone and the rows under it with the skirt's springs alone, by which the game tells them apart.
`[[part]]` cuts a part in two in the same way for a material of its own: Sora's socks, painted on her skin, took its colour.
`[collar]` a round collar and buttons (`collar.py`): the tube of cloth on the neck is cut off, the painted collar dyed as the dress, and a sheet laid out from the neckline by the length of the cloth. The dress under it is found by rays from inside the chest; asked for from above, the back, which stands upright, was not found and the collar sank in it.
`[kin]` a face mixed out of others (`kin.py`): all faces of VRoid are one mesh, so each point goes a share of the way to the same point of another file's face, or away from it; the irises, the brows and the hair, whose points differ from file to file, go with the skin beside them.
`[dress]` clothes of other files on this figure (`dress.py`): a vertex goes from its joints as its own file binds them to the joints of the same names here, by its own weights, so a garment fits another body without a hand on it. Parts come off or are taken over, a sash gets a mesh of its own, a level band outside of what lies under it, with the turns it is wound in painted on, a round sleeve is laid out as a flat bag (Wide sleeves), and a picture is painted by the place of each texel on the figure, so a line runs on across the seams; its drawn folds become a normal map, and silk gets a lit sphere of its own (MToon's matcap).
`[cap]` a peaked cap on the head's joint (`cap.py`), with the hair pressed in under its band.
The parts are cut before the skirt is made: the cage is known by the number of its first vertex.
The locks keep VRoid's cut and are laid out each on a strip of its own picture (`paint_hair`), where the band of light is found from each texel's place on the head (`light_band`), so it goes round as one shape; by the length of each lock it hung at another height on every one.
`--tuck` draws the body in by 8 mm under the skirt, which it showed through with the weight on one leg.
The face at rest is baked from the file's own expressions (`[rest]`, `rest_face`): a share of "blink" lowers the lids and a share of "sad" lifts their inner ends; each expression keeps what is left of its way, so a blink still closes the eye and no further.
The ears are laid against the head (`[ears]`, `flatten_ears`): their tips came through the locks as specks of skin.

The shade of the face is drawn, as a face lit by its normals has a nose, lids and cheeks that all break the shadow's edge.
`tools/skin/faceshade.py` holds the shape of the shade for a light at nine turns round the head, from ahead to behind, as lines and polygons in metres on the face: the jaw, the side of the nose, the lit triangle under the far eye.
It joins them into one picture: between two shapes each texel gets the turn at which the edge passes it, from its distances to both (signed distance fields), so the edge travels smoothly.
The game compares that turn with the sun's own round the head (`FaceTurn`), the picture mirrored for a sun on the other side, and gives the difference to the same ramp as every other surface (`FaceCosine`, `FigureCosine`).
A sun nearly ahead is taken as standing at least 68 degrees aside, since a sun straight ahead leaves no shape, and the light of the sky and the lamps keeps a faint shape of its own (`FaceForm`), as she mostly stands with the sun behind her.
The lamps are one light to the face, from the mean of their directions by strength, through the same drawn shade: each with an edge of its own they cut the face into strips.
From 80 to 144 degrees round the head the edge would run over the middle of the face and split it into two skins; the turn shown (`FaceTurnShown`) passes over them while the light goes 18 degrees.
Where the sun crosses the middle the first fades out and the second lies half on each side, so the change of side is no jump.
The neck is lit with the face: the blue of the body's mask says where it is (`faceshade.py` `neck`), and there the light is the one that falls 14 cm before it, on a sheet that looks where the head does (`NeckAt`).
Lit by its own round it had a stripe down each side, the head's shadow from the town's map broke off in steps, and with the shadow painted under the chin three colours met on it, worst at night.
What is left is one painted shape, everything over a line round the neck that goes along the jaw a little lower (`cast.under`). Thrown by the chin and the locks themselves the shape was a row of scallops with a lit hole under the jaw.

`tools/skin/cast.py` paints into the textures the shade that is there in every light, as `[[cast]]` of the same file lists it.
A shadow of one part on another is found at rest by a small shadow map of its own: the thrower drawn from the light's side into a grid of 0.8 mm cells, each texel of the receiver taken to its place on the surface and compared.
The town's shadow map cannot do it, as a texel of it is wider than a lock of hair, and with the sun behind her it says nothing about her brow.
Folds are strokes given in metres on the figure seen from the front or from behind, wide where the cloth is held and pointed at the end, with one hard edge.
Rejected: a pass in the game that draws the hair again, moved along the light, as a stencil over the face; it follows the head's turn to the sun, but costs a pass, and the sun of this game stands low and mostly behind her.

`FigureExposure` caps the light of the sun and the sky together on a figure at the moment's `figure_light`, and that of the lamps and the torch at its `figure_lamps`: a knee at 0.7 of the cap, under it all of the light, over it less and less. At noon the town gets 2.2 times what a white blouse can show, and at arm's length the torch gives more still.
`figure_tint` turns the hue of the sun and the sky on a figure; it is divided by its luminance on the CPU, so a tint changes no brightness and the two can be tuned apart. The lamps are left out of it and stay warm, and among standing lamps the tint goes (not for the torch, which is always with her): with it a figure in the candle-lit church was cut out in lavender. A warm colour takes less of it (`TintTaken`), read from the colour itself, since the face and the neck are of two materials: whole, it made arms in the shade blue.
The five values go into cbuffer Toon with each material, from the set of the picture that is drawn, so a ripple between two moments lights her in each by its own; the pixel shader gets a few more multiplications and no further texture.
`FigureRim` lays a band of one strength along the outline on the light's side, not on the face (its sphere would ring the cheeks) and not on the hair (each strand had one, a tangle of grey threads).
`SkinEdge` reddens the skin where it turns from light to shade; `HairBand` lets the painted band of light on the hair fade as the hair turns from the eye, which painted alone was an even ring (its pieces and teeth are the cooker's, `light_band`), and `HairBandLift` keeps it seen in the evening. `HairLight` adds the light on the hair up light by light. The painted band lies toward the eye: all of it in the light of the lamps, a fifth in that of the sun, the moon and the sky.
The sun or the moon has a short band of its own where it stands (`HairStrand` within `HairBand`), and the sky a wide, weak, cool one; the back of the head has neither, since the locks lie flat there and it read as a stripe.
Wet hair has the lights' band shorter, stronger and split lock by lock, and nearly none of the sky's; a low sun behind her comes through the thin edge of the hair, warm.

The outline is drawn after Nagi's figure and no other (`Models::SetSkinnedOutline`): the parts that `DrawsOutline` names are drawn again by `VSOutline`, pushed out by a width that grows with the depth, so that it stays `[character] outline_px` wide at 1080 lines near and far, times the G of VRoid's outline width texture.
The way of the push is a second vertex stream (`render/OutlineHull.h`), one way for all vertices of a part at one place: a lock of hair is a flat closed shell whose rim has two normals at each place, and pushed along those the shell tore open into single pixels along every tip. The lighting keeps the normals.
The front faces are culled, so only the back of the larger copy shows round the figure (an inverted hull); its colour (`PSOutline`) is the lit colour under it times `outline_shade`.
The eyes, brows and lashes get no line, and of the face's materials only the one with VRoid's width mask, which keeps the line to the jaw.

The tights (DESIGN 6.7) are drawn by `CharacterTights` over the skin of a body whose material has their mask at t14; VRoid paints tights into the body texture, so the body is exported without them (bare legs) and the game draws them.
The mask is made by `tools/skin/tights.py` from two exports of the body texture, the legwear as it is and the socks hidden: where they are, VRoid lays the legwear's flat colour `C` over the skin by their opacity, so `legwear = bare + a (C - bare)` gives `a` by least squares over the channels, `C` being the most common colour where the two differ.
R is where they are at all, B is free (the neck, above), G how much thinner than their thickest they are (the stretch, painted further by hand), and `cook.py --tights` puts the mask on the body's material (`..._Body_..._SKIN`).
The mask is read two mip levels finer than the picture asks for (`TightsMask`): ten texels beside the seam of a leg the texture holds bare skin of another part, and from the third level on it ran in as a dashed line of skin down the shin.
The tights are lit as a figure is, their colour and its shade through the same ramp, and lie over the lit skin by an opacity (`TightsOpacity`): `[tights] facing` where the leg faces the eye, less `stretch` of it where the cloth is drawn, closing toward `edge` along the slant path 1 / N.V.
The skin's light passes by `TightsThrough`, the share left open taken to a power for each channel (`absorb`), after `LightHue` has left it `hue` of its colour; both ride in `toonTightsAbsorb` of cbuffer Toon. The thread fills what does not pass, and the sheen is as strong as the cover.
A sheen runs down the leg (`TightsSheen`): the threads, the texture's up, which VRoid lays along the leg, smear a highlight along them, so the leg shines as a polished cylinder does, in a line where the normal faces the half vector's part across the threads.
The sun or the moon gives one such line and every lamp in reach another (`TightsLampSheen`), each with its own direction, colour and falloff; their sum is bent under one light's sheen at the moment's most light (`SheenTogether`).
A weave moves the dye and the opacity a little around themselves close up (`TightsWeave`); its average is 1.
It fades out once its finest stripes (the diagonals of its checkerboard, measured on the screen as the change of u + v and of u - v) are under 4 pixels, gone under 2, where they would only shimmer (`TightsWeave`, `TightsFootprint` from `ddx` and `ddy`).
Under them the sun's ramp is softer (`TightsToony`): the skin's toony 0.9, a ramp 0.2 wide in cosine, lowered by the mask's R toward `[tights] toony` (0.5, a ramp 1.0 wide), so a low sun no longer lays the step down the side of the round leg as a line that shows through them.
The lamps' ramps and the outline keep the material's toony, and the value rides in `toonEmissive.a`, a spare component of cbuffer Toon.
The outline over them is the skin seen through them at that `edge`; the values are in `[tights]` and come back on F5 with `[character]`.

The rain on a figure (`render/Wet.h`, `[wet]`): `TownSession::SoakFigures` moves each figure's wet, 0 to 1, toward the rain of the moment's set of light, or toward 0 where `RoofOver` finds something over their head, and `Models::SetSkinnedWet` sends it in the free part of cbuffer Joints.
A material says what the wet does to it by its finish (cloth, skin, hair, leather), which `cook.py` takes from VRoid's names and writes 8 bits above the shading.
`WetLight` adds the gloss of the film and the points of light in the drops for the sun or the moon, each lamp and the sky, both under `SheenTogether`; a dry figure skips it by a branch.
VRoid paints the collar's flap and the neckerchief on the blouse, which cannot swing without the body. `tools/skin/loose.py` (`[[loose]]` of the look) lays each as a thin sheet of its own over its place, with joints that the springs `Collar` and `Scarf` move, held by `[motion] collar_swing` and `scarf_swing`; the blouse under it is painted plain.
The tights' sheen knows the knees (`render/LegBend.h`): the turn left between the skinning matrices of thigh and shin goes into cbuffer Joints as `knees`, and `TightsDrawn` tightens or slackens the painted mask round the knee by it; the sheen, the dye of the cloth (`TightsDye`) and the opacity read the result.
`TightsWetAt` gives the tights a wet of their own at each place, in patches over the place at rest, and `TightsWet` what it does there to their colour, their sheen and its width.
The drops (`shaders/wet.hlsli`) are a height: beads cut from small balls strewn in the model's space at rest, so no step slides the cloth from under them. `DropNormal` reads their slope from the screen's derivatives, and they fade where a small bead is under a pixel; low quality has none.

The contact shadow (`ContactLeft` in `surface.hlsli`, `character_contact_*`, Nagi's feet sent as `contact` of cbuffer Frame, those of the ten other people nearest to the eye as `contactOthers`) darkens the ground round the feet by one amount, as the occlusion map does, so the ground keeps its hue.
The shadow map is too coarse to show where a shoe meets the ground.
In first person no figure is drawn and the radius is 0.

### Clips

The figure's motion is keyed by hand (DESIGN 6.7): `data/motion/player.toml` holds the poses that tell a motion apart as controls of a rig, and `tools/skin/keyed.py` cooks them into `build/skin/player.dla` at 60 frames a second (the formats are in its header and in `tools/skin/rig.py`).
In a gait a leg at its full reach pulls the hips down and lets go of them in the frame its foot leaves the ground, a dip and a hop of 4 cm at every push; `steady_hips` spreads that pull over the three frames before and after, never less than the leg needs, so the hips move on one smooth curve.
The rig (`rig.py`) turns some forty controls in the figure's own axes (across, up, ahead) into the turns of all joints, so a key says what is seen, "the pelvis 5 cm over the left foot", and not what an axis of a VRoid joint does.
The arms and the back are turned joint by joint; the legs are placed by the foot and solved as two bones, because a planted foot is a place.
A hand that rests on something (a hip, the back, another person) is a place too: such an arm is solved from the wrist, keyed in metres from the chest or the hips (`Rig.put_hand`), and a move takes the hand there from where it hung by a share that goes from 0 to 1.
Thigh and shin are turned with the knee's hinge (`clips.turn_of_frames`): the shortest rotation to the new direction would do for a step, but from a bowed pelvis to a knee at the chest it passes half a turn and leaves the thigh twisted back to front.
The legs are solved from the feet, and a smooth path of a foot does not make a smooth thigh: near a straight leg a few centimetres of the foot are tens of degrees of the knee, and the thigh of the sprint snapped forward in one frame. `settle_legs` therefore smooths the turns of the leg joints over the whole clip by least squares on their change of speed (`settled`), exact while the foot stands and free while it is in the air; the fastest thigh fell from 1842 to about 1000 degrees a second.
One pitch rolls the foot over its ball or its heel with the lowest point of the sole at the keyed height, so the heel strike, the flat foot and the push-off are one curve; a foot keyed further than the leg is long brings the pelvis down, on a curve without a corner.
A loop or a gait is a closed cubic spline through its keys (even second derivative, also over the seam); a gait keys one limb by the phase of its own stride and the other side reads it half a loop later, with keys of its own where the sides should differ.
The foot on the ground goes back under the body at exactly the gait's speed, so it does not slide by construction.
Keys say what a pose looks like and nothing of what a body can do: a start, a stop or a landing drawn through its keys is carried by nothing while no foot is down. `tools/skin/dynamics.py` therefore takes the keys of a move as the intention and finds the motion next to it that has weight (spacetime constraints, Witkin and Kass 1988).
With the centre of mass c of fifteen segments, the push of the ground on each kilogram is f = c'' + g. Asked for are f = 0 while no foot is down, never a pull, no push aside past friction, an even course of f, a spin that only the push changes, a leg that pushes off as long as keyed, and controls near their keys with little bend; all are residuals of one least-squares problem over the controls of every frame, solved by Gauss-Newton with a sparse matrix in seven rounds.
A planted foot, the frames of the motions a move joins and the lean of the body (its line is the pose) are held or nearly so.
The gaits are cooked as keyed: solved, a run rose and fell twice as far and lost the pose it holds in the air, and a gait is style first (DESIGN 6.7).
The legs of a gait are thought of as angles of thigh and knee at ten phases of the stride and turned into places of the foot, since a foot keyed near the hip throws the thigh up. The back's roll in a gait is the one that keeps the head over the feet and the shoulders level: a twist of a back that leans ahead tips the shoulders, and that read as swaying.
A move (start, stop, turn, shift of weight, landing) names the loop or gait and the phase it comes from and goes to: the pose and its speed there are its first and last key, so it joins both without a corner even after either is changed.
Its feet are keyed in the world of its start, where two equal keys are a foot that stands, while the body goes along its `path`.
A name in `_l` gives its mirror in `_r`, so every move exists for both feet.
The file (`.dla` version 3) holds per frame the joints' turns, the hips' metres up and across, the metres ahead and the heading of the body.
The game (`render/SkinClip.h`, no Direct3D) slerps round the cycle and weighs the gaits by speed (`WeighGait`).
The body's paces differ a little from the clips' own speeds, so the weights are anchored at the paces (`ClipGait::SetPaces`) and each pace shows its own clip whole.
The gaits share one cycle, moved by the metres the body moved, so a planted foot stays put.
While the body stands, the cycle waits at the middle of the standing leg's stride, so the free foot steps first.

### The motion graph and inertialization

What may be shown and what leads from one to another is a table, `data/motion/player.graph`, read by `render/MotionGraph.h` (no Direct3D, no clips).
A node is a motion: its clip, the clock that finds the clip's frame, whether the foot IK works, the leg stood on afterwards and the phase of the gait it ends at.
An edge goes from some nodes to one with a fade and conditions on named numbers of the body (speed, what the keys ask for, the metres left to brake, the foot landing next); every frame the first edge of the file that holds is taken, so the order of the lines is the precedence.
It replaced a switch of seven states in which a second stop would have meant a change in five places; as a table it is one line for the node and one for each way in.
`render/ClipStates.h` walks the graph and runs the clocks; `ground` is the speed blend and `landing`, for a body that comes down with the keys held, the same with the hips sunk by `Player::LandWeight` (`landing_dip`); the back folds over the hips by `landing_fold` through the spring of `Lean`, so it comes a little later and swings past upright, and the arms open by `landing_open`, clear of the skirt over the bent thighs.
Which foot is where decides the variant: two stops and two turns back by the foot that lands next, two starts by the leg stood on, and two falls by the foot that was coming down next, which is ahead in the fall and which the gait goes on from.
A landing at rest is a clip (`land`, `land_deep` from a drop of 2.5 m): the knees take the weight, the chest goes over them, the arms come after. Keys cut it short at once. Rejected for it: the sunk hips alone, which bend the knees but tell no weight.
A clip played by the metres is over in the frame whose metres go past its end, and the gait begins as far on as the body is past it; held on its last frame, the figure stood still for two frames at a run.
A move that ends with a foot landing hands that phase to the gait's cycle (`ClipStates::TakePhase`, `ClipGait::SetCycle`); left before its end, the cycle is put as many metres before that phase as the body would still have moved.
The air shows a loop (`fall_l`, `fall_r`) after 0.04 s off the ground: `Player` sets the body down on a step at once, so more than that is a drop. After 0.12 s, as it was, a drop of 1.7 m was half over and the run's stride stood still in the air.
Every change is an inertialization: the new node's pose is shown at once, plus each joint's offset from it to what was shown at the change (a turn as a vector: its axis, as long as its angle; metres for the hips' place), and the offset dies out over the edge's fade along `InertialOffset`.
That curve is a polynomial of the fifth degree that starts at the offset with the speed it was changing at over the frame before and ends at 0 with no speed and no acceleration; an offset at rest dies out as 1 - smootherstep, and the speed goes on beside it and dies out in the same time, so an offset may first grow by a fifth of speed times fade.
The published curve takes a speed away from 0 as none and keeps the speed along the offset's own axis alone: a leg that swung ahead as the keys turned back stopped within one frame.
The new clip moves by itself, so what dies out is the difference of the two speeds: its own speed, measured one frame later, is taken off along the same curve. Added to it, a leg that swung ahead in both clips went twice as fast for the first frames.
A change in the middle of a fade takes its offset from what was shown, so nothing snaps.
The first frame shown after a change is already one frame along that curve; begun at 0, it repeated the pose of the frame before and the figure stood still for a frame at every change.
It replaced a frozen pose slerped toward the new one: the freeze held the old motion still for 0.15 s (a stop began on a pose with no motion in it), and two live states sampled together would cost twice the work and stack when fades overlap; the offset needs one sample of the new state and two vectors a joint.

### Lean

`render/Lean.h` (no Direct3D) leans the back over the state's pose, before the foot IK.
From the body's speed v and the turn of its heading w, the pull toward the inside of a turn is v w and the push along is the change of speed; a body stands against an acceleration a when it leans by atan(a / g), so that angle, times a gain, clamped, is the wished lean (into a turn, forward when speeding up, back when braking).
A spring with damping (`x'' = w0^2 (target - x) - 2 zeta w0 x'`, semi-implicit Euler in steps of at most 1/120 s) follows it; a damping under 1 lets a stop sway a little past.
The lean is shared over the spine, chest and upper chest as a turn in model space (`turn' = G0 R G0^T turn`), and the neck and head turn part of it back, so the eyes stay nearer level; the hips and legs are left to the clip and the foot IK.
Its weight is the foot IK's, so in the air it settles upright.
A lean written into the clips was rejected: a clip runs straight at one speed and cannot know the turn the player makes.
A node with `lean=0` has its lean keyed (the stops and the turns back): in a turn the layer's bank, a spring late, toppled her sideways after the turn was over.
A turn on the run goes through the body from above: the head and the chest are ahead of the hips by a share (`[motion] turn_ahead`) of what is left to turn, at most 23 degrees.
The numbers are `lean_*` in `[motion]`.
After it `render/HoldPose` puts the arms round what she carries (`Gpu::PlayerMotion::holds`: a line's end in one hand, in both while it is passed, or a lamp by its ring beside the right thigh): the clips `hold_keg`, `hold_rope_l`/`_r` and `hold_lamp` give the arms from the shoulder to the fingers, in 0.25 s, and hips, legs and head stay the gait's.
At a knot the clip has the hands, and a line that ends behind her is drawn along by the hand at her side: from the chest it went through her. Rejected: every gait keyed again for every thing carried.
Then `render/ArmFollow` draws each joint of the arms to the pose by a spring, the upper arm 0.015 s late, the forearm 0.03 s, the hand 0.05 s: the elbow comes after the shoulder and the hand after the elbow, and each swings a little past.
Behind a pose that moves evenly a spring is 2 zeta / w0 late, so the setting is a time. Upper arm and forearm follow their turn against the bone before them, so the elbow stays a hinge; the hand follows its turn against the shoulder and trails the whole arm.
The pose is moved on through the frame in the spring's small steps: followed at its end, the arm was the less late the longer the frame. Rejected: late keys in every motion, because a change in the middle of one has none.
Last, `render/ArmSway` gives the arms weight: each is a rod hung from a shoulder, so an acceleration a of the shoulder in the world turns it by (u x -a) d / k^2, and a spring draws it back to the pose. A fall lifts the arms, a landing throws them down and a brake swings them ahead, by what the body really did.
`render/Footfalls` tells when a foot comes down (`Fell`, `Speed`), for the footsteps (DESIGN 10.8). It reads the pose shown, before the feet are set on the floor: the keys put the sole of a standing foot on the ground exactly, so a foot has come down when its lower end, after 2.5 cm or more, is under 0.8 cm again. Marks in the clip file were rejected, as two clips are mixed at every change and only one could be asked.
The gain is about a third of a free rod's (`[motion] arm_sway`): at the whole of it the hands flew before her face.

### Moves: start, stop, turn back

The game moves the body by its own rules, and each move's clip is shown at the frame that fits the body (the `clock` of its node).
The body brakes in a fixed time (`[player] stop_seconds`, 0.24 s): the brake's deceleration is the speed it began with over that time, kept to the end, so the metres left are always `v^2 / (2a)` (`Player::BrakeLeft`; a jog stops in 0.53 m, a sprint in 0.72 m).
The stop is distance matching: each frame shows the clip's frame with as far to go to its end as the body has, so the planted foot stays where the clip plants it whatever the speed was; once the body is still the clip plays on by time and gives way to the idle.
A sprint's brake waits in the gaits until it has no further to go than the clip's 0.53 m.
The start's frame is found by the metres moved since the keys went down, so the stride follows the body's acceleration.
Only the foot that lands next can be put where a clip wants it. Rejected: a second pair of stops and turns for a foot just landing, which held that foot at a place of the clip's own; it was down elsewhere by then and slid up to 33 cm over the ground (`feet_drag` in `tools/skin/review.py` measures this at every phase of the stride).
The turn plays by time when the keys point back at 2 m/s or more, and the body stands for `turn_hold_seconds` (0.04 s) between its brake and its way back, over both feet.
At a crank and on a ladder the game gives the phase of the loop (the clock `drive`: turns of the crank, height over the foot of the ladder by 0.48 m, two rungs), so the hands stay on what moves, at rest and backwards too. Rejected: a loop by time, whose hands leave the handle as soon as the player lets go. What she does is asked for by `render/Deeds.h`.
A body that sets off has `start_share` (0.55) of its speed at `ground_accel` and the rest at `drive_accel` (`Player::Drive`), so that the first step has something to push.
The figure is drawn at the heading it had at the start plus the clip's turn of half a circle: `ExtraYaw`, the difference from the drawn heading (which turns at once toward the keys), turns the whole figure round up through the hips (`TurnFigure`, `turn' = turn G0 Y G0^-1`, after the pose).
A start to the side or back from a stand has clips of its own (`start_out`, `start_in` for a quarter turn toward the free or the standing leg, `start_back_out`, `start_back_in` for half a circle, each with its mirror). The graph picks one by `turn`, the degrees left to the heading the keys ask for, and `ClipStates` scales the clip's turn to that angle, so 70 and 110 degrees use one clip and end where they should.
Behind her she sets off slower (`[player] back_share`), so the turn is seen before the way: at the full share she slid backwards while she turned.
Moving, the way of the body and the heading bend together at `turn_rate` (480 degrees a second); a way that changed at once under a heading that followed drew the legs across it.
Rejected: 300 for a heavier turn, since an arc of 0.8 m at the jog missed the top of the winding stair that the lighthouse had; the head and chest that go ahead (`turn_ahead`) carry the weight, and `test_route` jogs the ways of the played runs.
Along a wall she faces the way the body slides and not the keys (`Player::Facing`); more or less straight into one she faces it.
Letting go of the keys cancels a start or a turn; keys again end a stop; every change is the usual inertialization.
Motion matching (a search of a large database of motion each frame) was rejected: it needs hours of captured motion, and keyed moves chosen by the foot and shown by distance and time keep each rule one line.

### Look and idle

`render/Attention.h` comes after the lean and before the foot IK.
`HeadLook` turns the neck (40 %) and the head toward a point: the yaw and pitch that see it from the eyes (`LookAngles`), held to 60 and 23 degrees, eased with a time constant of 0.2 s, and nothing for a point more than 100 degrees round (the head comes back ahead); the eyes then finish the look (`CharacterGaze`, the VRM look-at ranges).
The point is the person she talks with, else the thing in reach, what E would use (`Things::Reachable`); with none, the camera of the view in an idle glance.
`IdleLife` begins after 0.5 s standing still with no key: after every 4 to 8 s of plain idle comes one act, never the same twice in a row. The weight goes over to the other leg (`shift_l`, `shift_r`), she looks aside (`look_l`, `look_r`), the hand goes to the strap (`strap_on_l`, `strap_on_r`) or steadies the camera at her back (`camera_on_l`, `camera_on_r`), all keyed moves of the graph chosen by the value `act`; or a 1.6 s glance goes to the camera of the view. A key ends each of them at once. Other acts are the game's to ask for, by the same value `act` (`Gpu::PlayerMotion::deed`, `render/Deeds.h`).
Both hands go to a knot 1.4 m over her feet (`tie_l`, `tie_r`): `src/scene/KnotWork.h` puts her before it and changes the line at the pull 1.14 s in.
The lantern of the lighthouse door has `take_lamp` and `hang`, with the walk between them in `src/scene/LanternWork.h`.
The crank and the ladder are asked for as long as they last (Moves, above).
The strap and the camera lie on one side of her, so those two moves are no mirror of each other (`twin = false` in the key file): each standing leg has its own, with the same hand.
The draws come from a fixed linear congruential sequence, so a test and a recorded play repeat.

### Foot IK

`render/FootIk.h` is a layer over the clips.
After the state's pose, the floor under each ankle and toes is asked of the town (`Moments::FloorAt` in the collision moment).
Each foot is lifted or let down by how far that floor is from the body's feet (eased, at most `ik_reach_up` / `ik_reach_down`), and the hips go down by the lower foot's drop and by the landing's dip.
Then each leg (thigh, shin) is solved as two bones by the law of cosines (`render/LimbSolve.h` SolveTwoBone): in the triangle hip, knee, ankle with sides thigh, shin and the reach, cos A = (thigh^2 + reach^2 - shin^2) / (2 thigh reach) is the angle at the hip.
The knee bends the way the clip's thigh faces it (the thigh's front at rest, turned with it), so a leg nearly straight bends forward however its target lies.
The thigh and shin are turned onto the new knee and ankle (`TurnFromTo`, said back in each joint's own axes through `turn = global (localBind global(parent))^-1`), the foot keeping its turn in the model.
Its weight fades with the states (off in the air); over `ik_swing_speed` only the planted foot is moved (the author's choice).
A foot fully planted in the clip is held where it was put down in the world, so the stride never slides when the clip's speed or turn differs from the body's (the gait cycle already runs by metres moved, which matches the stride to the speed; the lock takes out what is left, in a blend of two gaits and in a turn).
It is held by its ball (the toe joint): a pushing foot stands on that while its heel rises, and held by the ankle the toe slid (a stop's slide went from 6.2 to 3.6 cm).
Planted is low and still: the ball under 2.5 cm over its rest height and moving under `ik_lock_speed` (1 m/s) in the world, its place a frame ago and now put in the world at the present heading so the figure's turn is no motion; held by height alone, the walk's low swing and its sliding heel strike were pinned and the knee bent or pulled straight until the release let it spring back, a twitch at every step.
It lets go when the clip lifts or moves the foot or its ankle is more than `ik_lock_release` (0.10 m) from the held place, and goes back to the clip's ankle in `ik_lock_return_seconds` (0.10 s, 1 - smootherstep), shown to its end before the foot is held again; a jump of the body past three times that (a respawn) lets go at once.
It also lets go before the held place stretches the leg (`Overreached`): the hip 5 mm further from it than from the clip's ankle, or further than the reach that keeps 10 degrees of knee bend, `sqrt(a^2 + b^2 + 2 a b cos 10)` for thigh a and shin b; the way back starts from the share of the held place the leg reaches, found by halving.
Nearly straight, a leg turns millimetres into degrees (a bend b shortens it by about b^2 / 8 of its length): 2 cm let the sprint's push-off be pulled 9 degrees straighter than the clip in one frame, 5 mm 3 degrees, with the feet held as long.
The hips go down further where a leg would still be straighter than that to reach its target (hips held over a lower floor), at once on the way down and eased by `hipsSeconds` back up.
A turn on the spot (under 0.5 m/s) makes the steps: a held foot also lets go once the figure has turned `ik_step_turn` (45 degrees) over it, and while the clip still plants it its way back is a step of `ik_step_seconds` (0.3 s) lifted 5 cm at its middle (`sin^2` of the time, at rest at both ends; less for a way under `ik_lock_release`, or a foot 2 cm off its place stamped); a foot lets go by distance or turn only while the other is held, so the steps take turns and both feet are never up; under 45 degrees the feet stay and the body turns over them.
Checked in a played run (a jog, a stop, a walk, the knee of the clip and of the IK logged a frame at a time): the frames with a knee pulled under 4 degrees where the clip bends it over 10 went from 12 in the jog and 7 in the walk to none, and the IK's own kink in the knee's curve over the clip's (its second difference) from 25 and 23 degrees to 8 and 5.
The drawn heading turns toward the keys as `1 - exp(-22 dt)` of the error, capped at `[motion] turn_rate_max` (720 degrees a second, `TurnHeading`), so a key at a right angle or behind turns the figure over about 0.15 s instead of in two frames. That rate is reached over `turn_rise_seconds` (0.05 s): at once, it swung a foot trailing half a metre behind 10 cm aside in one frame.

### Stairs

The body walks the ramp under a flight and the feet stand on its treads, which are triangles of their own in the town file (kind `footing`, neither drawn nor solid; `Moments::TreadAt`).
Set on the ramp, a foot hung over the front of each tread and sank into its back by up to half a riser.
Four gaits are keyed on a ramp of 0.53 metres a metre (`walk_up`, `walk_down`, `run_up`, `run_down`; `grade` in the key file): the feet's heights are keyed over that ramp and the game adds what each tread differs from it. A walk takes one tread a step, a run two; a sprint uses the run's steps up to 1.2 times quicker, because three treads a step threw the knee to the chest.
The step is as long as whole treads (`StairStretch`, from the going of the flight), and the pace on a stair is what that step gives (`ClipGait::StairSpeed`), so the cadence stays the clip's.
`TownSession::LookForStair` finds the nearest tread ahead, 0.35 m and 0.2 s of the speed away, and blends stride and pace to the stair's before it is reached. Found at the first tread only, the last long stride of the run landed two treads up with the thigh above level, and going down the hips fell to 0.44 m to reach it.
`render/StepPlan.h` chooses where each foot lands as it leaves the ground: the place the stride would take it to, moved along to the nearest one that carries the whole foot (`Support`: heel, ball and tip on one height). In the air the foot goes over from its last offset to the next along 1 - smootherstep; on the ground it stands still in the world, or slides along its tread where she moves aside.
How far the landings lie ahead of the stride is given back to the gait (`HoldBack`), so after a few steps the rhythm fits the treads and the plan has little to add; at most half the way of a frame, for the cycle must not run backwards.
A landing is at most two treads from the foot that stands (`StepPlanSettings::climb`): a sprint that met the flight late in its stride went for the third, with the thigh over level and the hips 13 cm down.
A foot in the air lands as its cycle comes round and no sooner. In a stop the run gives way to the walk, whose foot stands for longer, and by the phase alone a foot just lifted stood again, on its next tread, in one frame.
With a key to the side a standing foot more than 0.12 m beside its hip slides along its own tread; over 0.24 m, or out of the leg's reach, the plan gives it up to the foot IK until its next swing. Held where they had landed, the feet were left up to 0.63 m beside her.
A foot in the air as she turns gets a new landing and keeps the time of its swing. Begun anew in every frame of the turn, the swing went nowhere and the foot dropped up to 0.8 m in the frame it landed.
A landing is a place the foot gets to in the time left, across at twice the body's pace and up or down at its pace; a lower tread chosen in the last frames of a turn took the foot and the hips down up to 20 cm in one.
A foot up to 12 cm short of its landing as it lands goes the rest in the next frames, at the same pace; given up for it, it was lost for a whole stance.
The body is followed to its next landing no further than the ramp can be walked (0.2 m of rise in 0.1 m is a wall), for the top of the wall beside a flight was taken for its next tread.
The body's lowest point hangs over the ramp (a round foot touches a slope beside it), so heights ahead are taken as the ramp's rise from here added to the body's own height.
The hips go by the mean of what the two feet differ from the ramp; standing with both feet higher than the body they rise (at most 10 cm), or the knees stayed bent.
What a leg still lacks to reach its tread lowers them with the same easing (`hipsSeconds`) where a foot has a floor of its own (a stair, the edge of a flight), at once on level ground; a foot that the plan gave up is in the air and does not lower them.
She stops wherever the key is let go. A foot that then has its floor more than 0.2 m from the other's (`restRise`, one tread), or none, steps to the nearest place where it stands flat within that of the other; the clip's own place left her in a lunge with the hips 25 cm down.
The floor under a held foot is looked for where it is held, some centimetres off the clip's place: at the edge of a tread it stood 17 cm in the air.
Starts, stops and turns keyed on level ground are not used on a stair (`stair` in the graph); the gait is faded in and out there.
Rejected: gaits keyed foot by foot for one stair, since the flights of the town have goings from 0.27 to 0.59 m; and the foot IK alone, which finds a floor for a foot but does not move a landing off the edge of a tread.

### The test figure

`tools/skin/figure.py` writes and cooks a small test figure (`data/test/figure.dls`), which `--skin-test` stands in the town; `--skin-file` puts a cooked character in its place ([Build](BUILD.md), Build and run).
`tools/skin/tests` (the cook, the looks, the cloth, the rig and the keyed motion), `tests/test_skin.cpp`, `test_clip.cpp`, `test_clipstates.cpp`, `test_motiongraph.cpp`, `test_footik.cpp`, `test_stepplan.cpp`, `test_stairahead.cpp`, `test_footfalls.cpp`, `test_face.cpp`, `test_gaze.cpp`, `test_spring.cpp`, `test_prop.cpp`, `test_skirt.cpp`, `test_sleeve.cpp`, `test_lean.cpp`, `test_holdpose.cpp`, `test_armfollow.cpp`, `test_armsway.cpp`, `test_attention.cpp`, `test_reach.cpp`, `test_cast.cpp`, `test_castplay.cpp` and `test_mtoon.cpp` check the maths.
Without the flag `tools/same.py frame` proves the town unchanged.

### The traveller

`[player] skin` (default `build/skin/player.dls`; `--player-skin FILE` overrides it) is the only traveller.
The model and its clips are never committed (the VRoid file is the author's), so a fresh clone reads the committed test figure in its place, logs one warning with the cook command ([Build](BUILD.md)) and runs either way.
A file that is there and cannot be read, as one of another version, is logged as an error, so the full check fails on it.
`Gpu::LoadTraveller` works out its base pose.
Every frame `AnimatePlayerSkin` poses it, and `PlacePlayerSkin` sets its world matrix from the feet and heading of the body (yaw 0 faces +Z).
Its height is the cooked one (the eyes at 1.55 m, the body's eye height, so nothing is scaled).
The torch shines from a fixed point ahead of the right shoulder.

## Compiled shaders

`render/ShaderCache.h`, `render/ShaderCompiler.cpp`; the folder `build/shadercache`, out of git, made by the game.
Every shader is asked for by a key: a 64-bit hash of its text, of every file it includes, the entry point, the target, the flags and the file version of the compiler's DLL.
A file of that name holds the bytecode: it is loaded, and nothing is compiled. Without one the shader is compiled and the file written, under a name of the process first and then renamed, so two games at once never read half a file.
The key is of contents, so nothing is ever out of date: an edit asks for another key, and an edit taken back finds the old entry again. The compiler is given the texts that were hashed, so a file saved in between cannot put new bytecode under an old key.
An entry carries a checksum; a damaged one counts as missing. A warning is an error (`D3DCOMPILE_WARNINGS_ARE_ERRORS`), and a shader with an error is never kept, so what is in the folder compiled clean. Rejected: a warning in the log alone, because a shader that read its own variable before it was set was no more than that (X3206), and its vertices, placed by whatever the register held, hung the GPU at the first frame.
Over 64 MB the oldest entries go, down to half. The log says how many shaders came from the cache, how many were compiled, and the time.
Rejected: bytecode compiled by the build into the exe or beside it, which would need every entry point listed in the project file and a build for each edit that F5 now takes; dates of files as the key, which a checkout or an unzipped file sets wrong.

## Device recovery

Windows takes the device away when a command holds the GPU for two seconds. A vertex that is no number can do that, so a pose or a cloth with one, or with one beyond 1,000 km, is not taken over (`core/Finite.h`, `Models::SetSkinnedPose`, `Models::SetSkinnedCloth`): the figure is drawn as in the frame before, and the log has an error, once a figure, which fails the game check. The constants of an object or of the picture with such a value are not drawn at all (`Models::Fit`).
The world's pace after a step through a photo is 0 or at least 0.01 (`LayerRipple::TargetPace`): cloth and bones divide by the step to have a speed.

When `Present` reports a lost device, `TownSession::RecoverDevice` calls `Gpu::Recover`: the `Gpu` object stays, shuts down, and builds everything again on a new `Device`, at most five times in one session.
The log says what the last frame was (`Models::LogLastFrame`: how far a step through a photo had come, the sceneries, the pace of the world) and how much video memory was in use (`Device::LogMemory`), as Direct3D 11 does not tell where the GPU stood.
The static batches are baked again from the town then: `Models` keeps no copy of them on the CPU, only their squares.
The town, the body and the camera live outside it and survive.
The overlay's pictures read from files are read again at their next draw; a texture named by `Overlay::SetPicture` is given again by its owner.
The texture cache dies with `Models`; `Gpu::Init` adds the materials, the skinned test figure, the traveller and the people again, and the files are read again from disk. `StartPhotos` has every photo drawn again.
F9 runs the same path for testing when `--reset-key` or `[debug] device_reset_key` allows it ([Build](BUILD.md), Keys).

Every new device waits once, after its first `Present`, for an event query (`Device::WaitForFirstPresent`).
The first `Present` makes the NVIDIA driver (seen with 32.0.16.2124) start an object on a thread of its own and publish the pointer to it before its lock is made; a second `Present` within that moment crashes inside `nvwgf2umx.dll`.
A program of one window and one clear a frame crashes at the same address, so the fault is the driver's; it showed in long `--shots` runs because they make a device for every shot.
Rejected: `D3D11_CREATE_DEVICE_PREVENT_INTERNAL_THREADING_OPTIMIZATIONS` (closes the gap, but takes the driver's threads from every frame); one device kept for all shots (the first shot, and every normal start, would still be at risk).

## Plants

The trees, the shrubs, the flowers and the climbers (DESIGN 6.13) are instances: a prototype is one mesh, and a plant is one row of 72 bytes (its foot and turn, its green and size before the storm, its green after it and its prop states, the colour of its flowers before and after).

- Made: `art/plants/look.py` (Blender) writes the prototypes into `art/plants_baked/plants.glb` at the sizes of `land.PLANTS` and `land.FLOWERS`; `parts/planting.py` places the plants as rows, those of the squares in the holders of `parts/tubs.py`; `town/plants.py` writes both into the town file.
- Flowers: what the art stands in a pot or a box or on a wall is no mesh in its piece but a node without one, whose extras name the kind, the place and the size (`Builder.plant` in `art/harbour/kit.py`, `marks` in `town/art.py`); `planting.flowers` makes the rows and gives one colour of flowers to a front. The corners say what they are in one number (`PlantVertex` leaf: 0 wood, from 1 leaves, from 2 petals), and the part after the point is the draw by which the storm tears a card. A climber is `tied`: it swings a little and does not lean.
- Drawn: `ModelsPlants.cpp` binds the prototype at slot 0 and the rows at slot 1, stepped once an instance, and draws a run of plants with one `DrawIndexedInstanced`. `VSPlant` (`shaders/plants.hlsli`) turns, sizes and moves the corner.
- Moved: `VSPlant` puts a corner through `shaders/wind.hlsli` (DESIGN 6.13), in the picture and in the shadow map alike, with the time, the eye and the wind of the frame, so a shadow moves with its crown. The file is written in the subset of HLSL that is also C++, and `TestWind` in `tests/test_plants.cpp` runs it. The tremble of the leaves ends 30 m from the eye, where it would be less than a pixel and only shimmer.
- Culled: the plants of a prototype are sorted into the squares of the static batch's size (`SortPlants`), so `VisibleCells` and `DrawRuns` of `render/Culling.h` serve them with ranges of plants in place of indices. The box of a square is wider than its plants by the most the wind can move them (`SwayOf` in `render/Plants.h`).
- Order: the solid parts of every prototype first (wood and core), then the cards, so the depth of the cores turns away what is behind them.
- Edges: the alpha of the leaf picture by alpha-to-coverage (Materials); the leaves of a card seen edge on shrink to nothing. The mips are made by `LeafMips`: the mean of a level loses thin leaves, so its alpha is scaled until each tile has the share of leaf of the picture itself.
- Near: the wood and the cores of the squares within 2.5 m of the eye, or between it and the traveller, are drawn by `PSPlantNear`, which gives their share of the samples as a card does; the others keep the plain shader and the early depth test.
- Shadow: both parts are drawn into the map, the cards cut by the picture. A pixel of a card looks the map up `PLANT_CLEAR` metres out of the crown, or the leaves beside it would speckle it.
- Tested: `tests/test_plants.cpp`; the counts, the crowns and the lines of sight in `tools/map/tests/test_island.py`.

### Grass

The grass (DESIGN 6.13) has no mesh: a tuft is one row of 28 bytes (`GrassTuft` in `render/Grass.h`), and `VSGrass` (`shaders/grass.hlsli`) makes the 8 blades of 7 corners from the row and `SV_VertexID`.

- Made: `parts/grass.py` places the tufts on the map of the kinds of ground, `town/tufts.py` writes the rows, square by square of 8 m, into the town file. Every number is drawn for the whole grid, kept or not, so a change of the ground moves only the tufts near it.
- Drawn: `ModelsGrass.cpp` sends each square in the frustum, nearest first, as a range of rows of one `DrawIndexedInstanced`; from 13 m on a blade is one triangle.
- Thinned: the rows of a square are in an order whose every beginning is spread over the square. Far off only the first part is sent (`GrassCount`) and each blade is wider by as much, so as much ground is covered; a tuft that goes sinks into the ground first (`GrassAlive`). All of it ends at 32 m, where a blade would be a pixel or two of the ground's own colour and only flicker. `[render] grass_quality` lowers the share and the distances together (`SetGrassQuality`).
- Lit: in the vertex shader, once for a blade, by the function that lights the ground (Light, above), so the shadow map and the map of the kinds are bound to that stage too. The pixel shader adds only the air.
- Bent: a blade is an arc of constant length (`WindArc`); its own lean, the wind and the walker's legs are angles that are added. `shaders/grassblade.hlsli` is also C++ and `tests/test_grass.cpp` runs it.
- Edges: opaque blades and the four samples of the picture, no blade under 1.7 pixels wide. No alpha, so no order and no discarded pixels.
- Tested: `tests/test_grass.cpp`; the placement in `tools/map/tests/test_grass.py`.

## Hand-made art

The generator is the blockout, the collision and the far town; the near town is modelled in Blender and cooked into the town file ([Build](BUILD.md), Making a piece of the harbour).
The art carries no collision, and its axes and winding are those of [Conventions](CONVENTIONS.md), Hand-made art; the plan's own solids of what a piece replaces stay as colliders, already proven by `route`.

```text
dlmap export-area AREA        the town as built, as .glb: the reference layer modelled over (town/area.py)
art/AREA/look.py              the source of every piece, written with bpy on the plan's numbers; no .blend is kept
tools/art/animals.py          the cats and the gull of art/animals made into data/animals/NAME.dls
art/close/bake.py             the things seen from close by (DESIGN 6.14) made into data/close.dlc, read by src/render/ClosePieces.h
tools/art/export.py           in Blender: checks the conventions, unwraps the mapped meshes, bakes occlusion, writes PIECE.glb + PIECE_ao.png
tools/shots.py                the piece as the game draws it: the Release exe's --shots from its views (spec.ART views), evening and storm night, on one sheet
town/art.py                   without Blender: reads the pieces into the island's axes, packs the maps into the town's one map
dlt.py, scene/TownFile.h      the town file: the art meshes and the colliders
```

### One shape, two users

A hand-made building has its solids written once, in `tools/map/island/solids/`.
A module there turns spec's numbers into blocks (role, what, extent) and imports nothing but spec, so the generator (which emits them as `Kind::Collider`) and the look script (which draws stone and timber on them) read the same shape.
What recurs on fronts is a part: `solids/parts.py` for the blocks that are walked on or stop the body, `art/harbour/parts.py` for its drawing, both from one dict in spec.
In the storm night a share of a part's small pieces is gone (`missing`).

### What the plan keeps

`spec.ART` names what each area's art replaces (houses by tag, arches, flights, pieces, bollards and lamps by x) and its box (`area`).
The plan keeps their footprint, ground cut, sight lines and reach rule; their solids become colliders.
Numbers that the generator computes and spec does not hold (the houses of a row, the arches) are copied in `art/AREA/plan.py` where an area needs them (harbour, houses, market, courts), which `test_art` holds to the plan.
The area `courts` holds the homes of the five courts and the two houses of the stall stair, one module for each court (`art/courts/look.py`).
Their eaves, roofs, doors and the boxes that stop a body are data of the plan (`island/directions.py`), so the collider and the drawing follow one row.
The ground is the generator's everywhere but on the mound of the cellar, a mesh of role grass that the town adds as terrain (DESIGN 7.13).

### Occlusion

Each piece has its own map, baked with Cycles at `spec.ART_MAP` `texel` (about 3 cm a pixel) or at the piece's own coarser `texel_of`.
The bake sees every piece of the area, and grows each island 16 pixels so small mips do not mix in empty space.
A material marked `alone` is baked a second time with the ground, the solids of the town and the other pieces hidden (`tools/art/export.py` `bake_occlusion`): the parapets of the roof terraces, 0.7 m high.
The game paints weathered plaster where the map darkens toward a foot (`paintwork.hlsli` `PaintSide`), and where the lane or the arch house met one end of a parapet that band covered a part of it. Rejected: a skin without the map over that end, which left a seam and a flat face.
The cooker packs the maps into one (`data/town_ao.dds`, squares of powers of two in a quadtree), never more than 8192 a side (`spec.ART_MAP`); the lower half is left out when it stays empty.
It first takes out the grain of the bake (128 rays a pixel leave about 0.02 to 0.04 of noise) with a bilateral filter (`town/art.py` `ungrain`, `spec.ART_MAP` `grain`): a mean of the texels near by, each weighed by its distance and by how close its value is.
Noise is small steps and averages away; a contact, or the next island two texels off, is a big step, has almost no weight and keeps its edge.
The art's meshes share one material for each role and colour.

### In the game

The art meshes go into the static batch (no draw call of their own) with their own normals and their place in the map; every other vertex has -1 there.
The map tool writes the map compressed to BC4 with every mip (`town/dds.py`); the game checks the file (`render/ArtMap.h`) and hands its bytes to Direct3D as they are, sampled anisotropic (t5, s2). Rejected: a PNG that the game decodes and compresses at every load, which took 0.41 s against 0.05 (2026-12-25) and 256 MB of memory for the picture. The price is the file: 22 MB on the disk today; at the size of that measurement 43 MB in place of 13, 18 zipped.
Occlusion scales the sky light and the lamps; the sun takes 35% of it (`[lighting] occlusion_sun`).
Its value is first rounded to the nearest of three flat tones, 1 and `[lighting] occlusion_middle` and `occlusion_deep` (`lighting.hlsli` `OcclusionSteps`), so a face shows 2 to 3 steps.
The cut between two tones is `occlusion_edge` wide (0.16 of the map's value). A cut turns noise as large as itself into a torn outline: at 0.04 over the raw map every edge of shade was ragged. Wide cuts over a clean map leave soft edges with flat tones between them.
Rejected: more rays in Blender (the noise falls only with their square root, so a quarter of it costs 16 times the bake of every piece), and a plain blur (it carries the dark of a hidden texel or of the next island onto a lit wall).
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
| `island/ways.py`, `carve.py`, `net.py` | the ways drawn by hand, cut into the ground; the net of the walked ways as a graph (reach in each moment over the ways open in its prop state, loops, dead ends); a way marked `closed` is cut into the ground and is not walked |
| `island/lots.py`, `world.py`, `finds.py`, `furniture.py` | houses along the lanes; the island built once; the table of finds, each clue tagged with its thread and its district; the one set of furniture of the rooms (DESIGN 6.9) |
| `island/parts/` | what stands on the ground: houses, the tower, the lighthouse, the harbour (`harbour.py`: the quay, the sea gate, the office and the hut), the church square (`church.py`), the market hall (`landmarks.py`), the stall stair (`lintel.py`), the cottage and the cellar of the bell stair (`headland.py`), the home, the radio room, the aerial, the studio, the stage, the fair with its stalls and goods (`fair.py`, `stalls.py`, `goods.py`), the fish shop, the ferry, the boats and the wreck, Suzu's bag and the old water lines (`sea_watch.py`), the lantern of the lighthouse door, the candles and the line of old storms (`favours.py`), Sora's chalk drawings (`chalk.py`), the stairs' treads and the walls of the lanes and the terraces (`edges.py`, `terraces.py`), the rock of the slopes and the coast (`beds.py`, `cliffs.py`, `boulders.py`), the grass, the plants and their holders (`planting.py`, `tubs.py`), roofs, props (`scenes.py`, with the marks that are read); `looks.py`: what a thing is drawn as and called on the screen |
| `island/ground.py`, `mesh.py`, `geo.py` | the ground's mesh (a restricted quadtree) and its control map of kinds; meshes of the solids; shared geometry |
| `island/solids/`, `drawn.py`, `sense.py`, `borne.py`, `clash.py` | solids written once for the generator and the art; the drawn faces a prop is mounted on; the audit of sense (nothing in the air, lines held, stairs); the audit of clashes (what runs into what) |
| `island/checks.py`, `sight.py` | the checks of the plan; rays over the ground, the buildings and the crowns |
| `island/palette.py` | the colours of each moment |
| `island/rules.py` | the table of rules of the day that the town file carries (`scene/Ledger.h`) |
| `island/numbers.py` | the measured sizes the design quotes (`dlmap numbers`) |
| `plan/` | the paper plan of platforms, its checks and drawings (`python tools/map/plan`) |
| `town/` | the island turned into the town of the game: materials fitted to the palette, places, the map plan, the art and the blockouts of its areas, the plants, the rows of the grass, the finds for the tests (`slice_csv.py`), the doors and panes of the homes (`homes_tsv.py`) |
| `dlt.py` | writes `data/town.dlt`, and reads it back with the rules of the game's parser |
| `moved.py` | what moved between two builds (`dlmap moved`) |
| `preview/` | a software renderer for studies of shape and sight (not the game) |
| `lint.py` | fails on code that nothing reads |
| `tests/` | the Python tests: island, parts, sense, paper plan, art and areas, the occlusion map's file, grass, palette, stalls, chalk drawings, what moved |

## Tests

Each `test_*.cpp` in `tests/` is its own program, built from the command in its header; none needs a window or a GPU.
The `play_*.txt` beside them are runs that the game plays itself (`--play`, `app/Script.h`), started by `tools/playthrough.py` (the story), `tools/package.ps1` and `tools/check.py` (the short ones) ([Build](BUILD.md), Tests). The ways they walk are the rows of `ways.tsv`: `test_route` finds each on the map as it is, so a change of the map needs no new script; three short ones are written by hand (`way_*.txt`).
`tools/package.ps1` plays the folder it made from another working folder, and any error in the log fails it.
`tests/run_tests.ps1` runs them side by side, one step a core, the slow `route` first; the commands are in [Build](BUILD.md), Tests.
`test_route.cpp` plays the island with a solver: a flood over cells of one prop state that walks and falls, and counts a find only when a way leads back from it.
The evening is flooded from the start on the quay and the storm night from the lighthouse gallery; noon is checked as the evening's copy but for the aerial, which moves no way, and the day ferry, which nobody reaches.
The solver does not walk to the photo spots; `test_walk` stands the body on each of them.
It plays in stages (the evening, the night, each thread with finds from the gallery to its clues and its act) with two bodies, the intended one and a maximal one, and reports any way round an act.

### The full check

`tools/check.py` holds the check as a list: a step has a program, the steps it needs, the marks it must leave (a pattern in what it printed, in the log or in a report of the state, a file, an exit code) and the memory it takes.
`tools/steps.py` runs the list. A step begins when what it needs has passed, no other step of its lane is at work and its memory is free at that moment (what is free now, less what those at work will still take): the story, the short runs of the game and the longest of them are three lanes, and each run has a log of its own (`--log`). While a step waits for memory, those behind it in the list wait too, or the small ones would keep taking it.
What only compiles waits for nothing: both builds and the logic tests are compiled while the town file is still made, and the tests run when it is there.
The island is built once: `tools/map/kept.py` keeps the one the town file was made of, under the hash of everything that decides it, and every map test and map table reads its own copy. One test builds it again and holds the two against each other.
No step runs below normal priority: on a processor with fast and slow cores Windows kept such a step on the slow ones, idle or not, and it took twice as long.
The table at the end tells when each step ran and the most memory it held; the figures in the list are taken from there.
A step names the files that it reads and makes; while a hash of their contents and of its command is the one it passed with, it is skipped (`-Again` after a change of the compiler or the driver, which no file shows). A file saved while its step runs leaves the answer in doubt: a warning, a failure for the two builds, and `-Commit` refuses. Rejected: dates of files, as for the shaders above.
`tools/running.py` watches one program. The game lives by its frames (a line in the log every 60), any other program by its output and its processor time; one that stands still is stopped. Each program runs in a job object of Windows, so all that it started ends with it.
`tools/tests/test_check.py` makes the faults on purpose, with `stand_in.py` in place of the game.

## Debugging

- Every GPU object is named and every pass is a `GpuEvent` (RenderDoc, PIX).
- Debug builds use the D3D11 and DXGI debug layers and report leaks at exit; under a debugger they break on an error. Every kind of error and warning of the D3D11 layer goes into the log once (`Device::LogDebugMessages`), so the game check counts it.
- `logs/dual.log` records the town loaded, things used and falls: `DL_LOG_INFO`, `DL_LOG_WARN` and `DL_LOG_ERROR` (`core/Log.h`) write a line with its area. `DL_ASSERT` (`core/Assert.h`) checks what a caller must hold; a file that is missing or a lost device is no assert.
- A crash writes its address, registers and stack into `logs/dual.log` and a minidump to `logs/crash_PID.dmp`, which Visual Studio opens (`core/CrashReport.h`). A line of a driver has no function name, only the offset in its module; the same offset twice is the same fault. The .pdb beside the exe names the game's own lines.
