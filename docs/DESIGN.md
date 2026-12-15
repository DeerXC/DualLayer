# Design

What DualLayer is and why it is built this way. The code as built is in [Architecture](ARCHITECTURE.md), what is done and open in the [Changelog](../CHANGELOG.md). Section numbers are quoted by comments in the code and keep their meaning.

## 1. The game

A third-person 3D exploration puzzle without combat, on one small harbour island at two moments:

- **A, the past:** the last evening of the autumn fair, before a great storm. Low sun, a gold and violet sky, fair lights coming on, the people of the island at their stalls and doors.
- **B, the present:** the same island twelve years later. A clear night just after the rain, stars and moonlit clouds over ruins, wild gardens and a few lit windows. The game starts here.

**Tab** moves the whole world between the two moments. What is done in A is what twelve years make of it in B, never the other way.

**In one line: the present knows what happened; the past can still be changed.** B holds the answers (a diary, a carving, a rotted prop); A is where something can still be done. Nothing is locked by a key: every act is possible from the start, and only knowledge is missing.

**The goal is in sight from the first frame:** at the top of the island the lighthouse is dark, in both moments. Why was it dark on the night of the storm?

### 1.1 The story

Told by objects and short lines of the island's people, in Japanese, without exposition. There is no villain: the storm is weather, and what failed was an evening of small, ordinary troubles. Each is one question (8):

| Question | What went wrong | Why |
|---|---|---|
| Q1. Why did the Alba sink? | The boat Alba came home in the dark and found the sea gate shut. | The harbour was full of the fair's boats; the harbourmaster ordered the gate shut. The lock keeper did not know his daughter Mira had signed on that morning. |
| Q2. Why could nobody get up? | The stall stair from the market to the lanes was buried. | A cracked lintel was propped with timber for the fair; in the storm the prop gave way. |
| Q3. Why was the bell silent? | The storm bell was not rung. | Its rope had been lent to the fair to hang the bunting. |
| Q4. Why was the lighthouse dark? | The keeper was not at his lamp. | His child had hidden, afraid, in the crawl space under the bell stair; he went down to search. |

**The lantern** is the one impossible thing: lit on that evening, it has kept its flame. While it is the traveller's, carried or set down, the traveller can step between the moments. Given away, the switch ends (5.3).

**People change their minds only with proof** they can check in A (the crew list from his own office, his own rope). There are no dialogue choices.

## 2. Principles

1. **One rule.** Everything comes from the two moments; the only thing between them is twelve years (3.9).
2. **Knowledge is the only key.** Every act is possible from the start (3.4).
3. **What is seen can be reached, and nothing is drawn that is not built.** What cannot be reached reads so at a glance: a sheer cliff, open water, a tiled roof.
4. **Exploring pays.** Every corner gives a view, a story, a way or a clue (7.7).
5. **Hard in the head, not in the hands.** No precise timing (11).
6. **Hands busy, acts different.** Between the questions the player is always preparing something for the future (3.10); the big acts of the questions differ in kind (8.0).
7. **Seen before reached.** Each question's picture is seen from afar first.
8. **Free order, clues as a net.** Questions in any order; every answer is found in at least two places.
9. **Nothing is lost by trying.** A wrong offer is refused; a wrong act leaves a trace in B that teaches the rule (3.9).
10. **Ordinary reasons.** Everything but the lantern has a reason an ordinary person accepts. A person tells his trouble, never the remedy.
11. **Readable without colour.** Light tells the moments apart; damage and signs of use keep them apart in greyscale (6.4).
12. **Explained in person.** The core is hand-written C++ small enough to explain line by line.

## 3. Mechanics

### 3.1 The switch

Tab switches the whole world. **It works only while the lantern is in the hand or the traveller stands in its circle:** the switch belongs to the lantern. A switch into something solid or into water is refused: the ripple turns back and the flame dips. **It works only with the feet on the ground:** a switch in a jump would carry the body over a gap of the other moment, and every place that only B reaches would leak to a floor of A within a running jump of it.

Because a big thing takes both hands (3.6), the lantern is set down to carry it, and the traveller must come back to the lantern to see what twelve years made of the work. Going far in one moment is a choice with a way back to plan.

### 3.2 The lantern

- **Carried,** it lights a few metres round the traveller in both moments.
- **Set down in A,** a sphere of 3.5 m round it stays A in both moments: in B a floor, stair or wall of A still stands inside it. It is set down only in A.
- **Picked up** in A, or in B from inside its circle. A pick-up that would leave the body in something solid or over nothing is refused.
- **Given** in the finale (5.2): the switch ends.

E does the one thing the prompt names. There is one lantern, with no upgrades.

### 3.3 The causal rule

**What is done in A is what twelve years make of it in B. Nothing done in B changes A.**

| Done in A | In B |
|---|---|
| a gate opened | it stands open, rusted |
| a stone pushed under a lintel | the lintel stands; a timber prop would have rotted |
| a seed planted in sun | a tree |
| a thing given to a person | what that person did with it |

A cause and its trace are in sight of each other. The body and what it carries switch freely; the rule is about the world.

### 3.4 The knowledge lock

- **Everything is reachable from the start** in one moment or the other. Questions open shortcuts, never the only way.
- **The loop:** find a result with no cause in B; learn where its cause lies in A; act in A; switch and see B change. The "of course!" is always: that is why it looks like this now.
- **An act needs knowledge, not luck.** The proof is an ordinary object among many, and the person who needs it does not ask for it.

### 3.5 Traces

A trace is a result in B: a gate rusted open, a boat at her berth, a lit window. A faint glow marks one only where it would otherwise be missed. From the lighthouse gallery every change is seen together.

### 3.6 Objects

| Object | Rule |
|---|---|
| Wall or floor of one moment | made by people in A (timber, a plank), or left by the ruin in B (rubble, a fallen tree) |
| Crate, stone block | gripped with E in A by a face and moved by hand on the ground; it never turns and stays on level ground (never up a stair); B keeps its stone where A left it, not gripped in B; near its goal it settles onto it and the act is done (`scene/Shove.h`) |
| Timber, rope, paper | raw rots in the open; tarred or under a roof lasts |
| Gate, winch, lever | works in A; stuck in B as A left it |
| Person | a thing of A; takes the one thing his trouble needs, refuses the rest |
| Mark (carving, diary, chalk) | read, never changed |
| Held thing | one small thing in the free hand |
| Big thing (plank, pot, coil of tarred rope) | carried in both hands in A, so the lantern is set down first; put down only on a marked place (a slot), never anywhere |

Not used: free physics, throwing, timers, combat, dialogue choices, an inventory.

### 3.7 Player and camera

- **Weight, not float.** Three paces without stamina: a jog by default, a walk toggled on and off, a sprint while held; one jump height; coyote time and a jump buffer.
- **The clamber.** Walking into a ledge up to 2.0 m high with a top at least 0.5 m deep pulls the body up (about 0.6 s, no key). A jump adds nothing to it. No wall climbing.
- **The grip.** The one place a jump matters: a ledge whose edge is marked (pale worn stone, iron rings) is caught by jumping into it, up to 3.0 m over where the jump began. The body hangs a moment, then pulls itself up (about 1.1 s). An unmarked ledge over 2.0 m stays closed, to the jump as well; the mark is the promise, so it is only put where a way is meant.
- **Roofs.** Flat roofs and planks are walked; tiled roofs are not.
- **Stairs** are walked without a jump (steps up to 0.45 m); the view eases over them.
- **The camera.** It follows the practice of mature third-person and Japanese animated action games. The follow camera is 4.0 m behind at 55 degrees, a little above the head looking slightly down, the head a little under the middle of the frame; the pitch is the mouse's alone. Where a wall pulls it in, it swings up and widens toward 70 degrees, so the figure stays whole instead of being cut at the hips (`scene/FollowCamera.h`). At an overlook (7.6), at the opening (5.1) and when a landmark first comes into view (7.8) the camera frames a shot by itself, easing in and out over a second or two, and any turn of the mouse hands the view back at once; walking is never taken away. A shot is data of the town file, an eye and the point it looks at (`spec.SHOTS`); the first is the ending of Q1 (8.2, `scene/FramedShot.h`). The first frame shows the lighthouse's shaft; the whole tower is for the framed shot of the opening.

The numbers are in `[player]` and `[camera]` of `config/default.ini`.

### 3.8 The lens

Not used: seeing the other moment without going there would undo the walk back to the lantern (3.1).

### 3.9 What twelve years do

**B is a function of A,** computed from the state of A by a short table of real processes. No history is kept.

| Rule | In A | In B |
|---|---|---|
| Growth | a seed in soil with sun | a tree |
| Rot | raw timber, rope, canvas, paper in the open | gone: a stain, a stub, rusted nails |
| Keeping | the same under a roof, or tarred | still there, grey, sound |
| Rust | an iron mechanism | stuck as left |
| Prop | a stone held by timber / by stone | fallen / standing |
| Sea | anything below the storm's tide line | salted, carried off |
| Keeper of things | a thing given to a person | what that person did with it |

The table is data (`scene/Ledger.h`); the first matching row decides from five facts of a place (soil, sun, roof, wall, sea). A wrong try runs through the same table: apples pushed under the lintel are rotted slats in B and the lintel has fallen anyway, so the player learns the rule from the failure at no cost.

### 3.10 Preparing the future

The verb of the game between the questions. In A the player puts a big thing on a slot; Tab (back at the lantern) shows what twelve years made of it; the ledger decides. The puzzle is the prediction: which thing, on which slot, lasts and becomes a way, a step or a tree.

- **A slot** is a marked place with its facts (soil, sun, roof, wall, sea) and what it can join (a gap between roofs, a sill, a bed of earth). Slots and their facts are data of the map, never code.
- **Two or more candidates** compete at each puzzle: a pale raw plank and a black tarred one; a pot in the shade and the sunny step by a door; a shelf above the tide line and the quay below it. The world has already taught the difference (10.7).
- **A wrong choice is a trace, not a fail:** rusted nails and a stain where the raw plank was. The player picks the thing up again in A and tries again.
- **What it gives** is always something of the island: a way to a roof, a clue of a question, a story. Never a counter.
- **The knowledge lock holds:** every slot can be used from the start; only knowing the rule is missing.

### 3.11 People and talk

A person speaks when E is pressed at him; there are no choices, E only moves on (1.1).

- **What he says** is the first of his entries whose conditions hold: the moment, the acts done, the lines the notebook has, the thing in the hands. An entry is a few lines said in turn; its last is said again after that. The entries are data of the map, never code.
- **He tells his trouble, never the remedy** (2.10). The proof is shown by holding it while he is spoken to: the one thing his trouble needs is taken (the give of 3.6), anything else is refused in his own words, and nothing is lost.
- **On the screen** a card over his head: his name, the line written out letter by letter, E to finish it or to go on. The camera stays where it is and the body is free; walking away ends the talk.
- **Kept:** what a person said that bears on a question is written on his page of the notebook (4).

## 4. Progress and the notebook

- **Four questions and a finale,** in any order. The finale can be done at any time; what it leaves depends on the questions answered.
- **The notebook** (手帳) writes itself in Japanese: a page per question (observations, never answers), a page per person, and sketches from overlooks.
- **No counter, list or score.** B, the notebook and the view from the lighthouse are the record.
- **Saves** at overlooks and when a question gains a line. No fall damage; water or R returns the body to the last safe place.

## 5. The opening and the ending

Two short in-engine films, skippable.

### 5.1 The opening

About 15 s: black and a swell, one line (「十二年前、祭りの最後の夜に、嵐が来た。」); the evening as a memory, ending on the dark lighthouse; a boat brings the traveller to the quay in B; the camera rises to the lighthouse and control is given.

### 5.2 The finale: the act

The child hides in the crawl space under the bell stair, behind the fair's crates. Setting the lantern down there makes a small hand show and draw back (the clue). **The act:** facing the crates, hold E for two seconds to give the light. The game saves just before.

### 5.3 The cost

The lantern is no longer the traveller's: no more switch. It is the one act that cannot be undone. After the ending the save before the gift can be loaded.

### 5.4 The ending

About 90 s. The child runs home with the light, the keeper follows, the great lamp is lit. The storm is seen once from the gallery, and shows only what the answered questions saved:

| Answered | The storm shows |
|---|---|
| Q1 | the Alba steers in through the open gate |
| Q2 | people climb the stall stair from the market |
| Q3 | the bell rings; lanterns move up the island |
| none | the lighthouse alone over a dark island |

A slow ring spreads from the lighthouse with the ledger running at its front; control returns on the quay at sunrise.

### 5.5 The morning walk

The whole present is free to walk. Each person whose evening changed says one line; the grown child keeps the light and has the last line.

## 6. Art direction

### 6.1 Style and scope

**Simple forms, rich light.** Low- to mid-poly with clear silhouettes; the mood is carried by light, sky, air and water. Geometry is added where it changes the outline, explains function or guides.

### 6.2 Materials

Stone in uneven courses, pale raw timber and black tarred timber, lime wash, terracotta tile. Lamp glass is the warmest thing in any view. In B the rain darkens every wet surface.

### 6.3 Light, sky and distance

- Sun (A) and moon (B) cast shadows; lamps are point lights without shadows. Shadows take the sky's colour, never black: the shade is lit by the zenith of the sky as it is drawn, a part of its colour and brightness (6.10 step 3), so a change of the sky changes the shade with it.
- The dark lighthouse is the one unlit lamp of A. Its tower is grey weathered stone: a white one read pale, nearly lit, against the night sky of the first frame (chosen on a sheet of three stones, 2026-12-13).
- The route and every interaction read in moonlight alone (a ground in shade in B at about L* 19). **Gold means use.**
- One sky shader: bands of colour; a thin high layer of painted cloud; soft flat banks round the horizon with a billowing top, shaped by noise and lit softly from a bright top to a shaded foot with a rim toward the light (gold in A, silver in B), a far bank pale in the haze and a near one over it; in B the stars, a rare falling star and the Milky Way, a clumped band with a lane of dust (a small island has no town glow; the moon that would pale it is kept for reading the ground, a licence taken on purpose). Haze tints toward the light.

The colours of the light are the palette of each moment (6.10, `tools/map/island/palette.py`); the strengths are in `[lighting]` of the config.

### 6.4 The same island at two moments

| | A: the evening | B: the present |
|---|---|---|
| Light | low sun, pink-magenta light, violet shade (the key frame) | moonlight, silver-blue light, indigo shade |
| Sky | violet overhead, rose-pink at the horizon, gold only at the sun; sunset clouds | deep indigo, stars, tall clouds lit silver from the side |
| Weather | still air, long swell | just after the rain: wet stone mirroring lamps, a calm sea mirroring the sky, a rare light shower |
| Surfaces | dry stone, bunting, stalls | grey wood, rust, roof damage, tide line |
| People | at stalls and doors | a few on the heights, twelve years older |

The storm is foreshadowed in A only by signs a stranger cannot act on: a long swell, birds gone, a dark band on the horizon.

### 6.5 District identity

One palette a moment for the whole island (6.10); a district is told by its forms and props, never by a palette of its own: harbour (tarred piles, nets, boats), market (stalls, brass lamps), lanes (washing lines, pots), church (cypresses, warm stone), summit (bare rock, pines, the white lighthouse), shore (wet rock, driftwood).

### 6.6 Water

One stylised water for sea and puddles: depth colour, reflection at shallow angles, restrained foam. Warm and clear in A; dark, reflecting sky and lamps in B. The sea is a mirror of the whole sky of the picture, its clouds, banks, stars and Milky Way included. In A a long swell from the open sea runs under a fine chop that breaks the mirror into streaks; in B the sea is calm and keeps only a little chop, enough to draw the lamps out into streaks. Waves too short for the pixels they cover fade out, so the far sea does not flicker. All water mirrors what of the town, the boats and the people is on the screen and falls back to the sky elsewhere (screen-space reflections, [Architecture](ARCHITECTURE.md) "Passes over the picture"; chosen over a second drawing of the scene, too costly, and a reflection of the sea plane alone, which would not follow waves). The sea breaks into a thin line of foam where it is shallow: at the foot of a wall, on a beach, round a hull (`ShoreFoam`), with nothing drawn for it on the map. The light glitters on the water as a band of sparks over a soft sheen: the sun on the swell of A, the moon on the calm of B, lowered for the water alone so its silver path runs to the horizon as in a painted night; the lamps are drawn out into warm streaks, strong in B, faint in A (6.10 step 4). Reflection probes, for what is off the screen, come once the map is frozen.

### 6.7 Character and lantern

**The traveller.** A youth of about sixteen to twenty, left neither boy nor girl, who was a child on the island on the night of the storm and left after it; the boatman brings them back. This is never told, only worn: a mark of the island on the clothes (its knit pattern, the red band of the lighthouse) and the brass lantern of that evening's fair. The figure is a VRoid character drawn toward Japanese animation: clean shapes, a readable face and hair. Its clothes are to be designed with the author (14): arms and legs readable in every act, a back worth looking at (the camera sees it all game), muted colours of the island, nothing pure white or black, the lantern always the brightest thing on the figure; gentle and private, never a villain.

The people of the island are drawn in the same hand: simple forms that read at a distance, one colour to a garment, a silhouette that says what each does (the lock keeper's long coat and cap, the fisherman's apron, the child's short cloak).

**The model.** Made in VRoid; its humanoid skeleton and skin weights are kept and read as they are (`tools/skin/cook.py`), skinned on the GPU. What is added in Blender (the lantern, a garment) is bound to the bones it sits on. The people follow once the traveller's pipeline is settled.

**Lit as the island.** A character takes the town's light, its hue said by the moment and its shade the sky's colour, so it never looks pasted on ([Architecture](ARCHITECTURE.md), Skinned characters); a face shadow, a hair highlight and an outline are open (14).

**The lantern's light.** The lantern is the warm heart of every frame, drawn as light, never as a sticker: its glow is the light the air scatters toward the eye, summed along each ray up to the first surface, so what stands in front keeps its own colour and the glow has no edge; a small bright heart that the bloom spreads. The glass glows brighter than the walls it lights, and the flame breathes slowly: glass, light and glow rise and fall together. In A it should read as a small warm spark (14).

**Motion in layers.** A small set of clips from Mixamo (outside the repository), blended by speed; over them small functions worked out each frame (the feet on the step, the head toward a person, the hands on a thing). What a clip cannot know is always a layer, never a second clip. Hair and cloth on lagging bones are open (14).

### 6.8 First playable art pass

Not used.

### 6.9 One style for the whole island

**A Mediterranean harbour, stylised.** One unbroken row of tall narrow houses round the water under a green hill of pines and cypresses, a bell tower over the roofs, a church and a lighthouse on the heights. The real towns (Portofino first) are a starting point, never copied:

- **Edited:** nothing modern; fewer and larger parts than the real thing; shapes a little exaggerated (taller, narrower, verticals not ruled, ridges and eaves that sag a little), as in a picture book.
- **Colour from the light, not from the wall** (6.10): every material is fitted to the palette of its moment, keeping its value; walls differ from house to house by value more than by hue. Value before colour: walls lightest, stone and ground in the middle, openings and roofs darkest, darks never black. Only what shines keeps a strong colour, the warm accent.
- **Detail where the eye is:** doors, a lamp, a pot by a door, a net at eye level; plainer upward, plainest far away.
- One stone family (a warm grey), terracotta for the roofs; B derived from A per material.

**Hand-made near town.** The near town is modelled in Blender ([Architecture](ARCHITECTURE.md), Hand-made art; how a piece is made: [Build](BUILD.md)). A piece is judged in the game's own picture, both moments, not in Blender: Blender's copy of the game's light drifted from the shaders and showed neither the palette nor B.

### 6.10 Look development

The target is a dreamy, open feeling, the melancholic beauty (凄美) of Japanese animated films and painted game key art: plain forms that glow in air. **No ink lines:** forms part by value, by warm against cool and by the rim of the light behind them; the far land melts into the haze. **Readability is never traded for mood:** the L key shows the same light without the style; the route reads in moonlight alone (6.3). Over the picture: a soft bloom round bright lights, lamp halos as glow in the air, glints and lamp streaks on the water.

**The look from the root.** Grading finished frames was tried and rejected: a grade maps each pixel's colour and cannot make unrelated colours agree. The look is made where it starts, in steps, each chosen on a picture:

1. **A target key frame** of the pier and the cliff view, A and B (`build/art/concept/keyframe`, not in the repository): the reference for palette, values and light.
2. **Scene colour from one palette a moment:** A violet, pink and peach (pink-magenta light, violet shade); B indigo, cobalt and silver-blue; one small warm accent, the lamps and the lantern (the windows of B take no warm glow, decided by the author). Light and materials come from it together (`tools/map/island/palette.py`; how, in [Architecture](ARCHITECTURE.md) "The palette"); the grade moves no hue.
3. **The sky as the main light:** the shade is lit by the sky's zenith as drawn (`[lighting] sky_light_a`, `sky_light_b`), so its hue is the sky's; in B the sky turns to navy low and only the moonlit banks over the sea are a pale band.
4. **Small sharp lamp reflections:** a lamp's pool reaches only its foot (`lamp_pool`); its image on water and wet stone is narrow and broken by ripples into bands, dots far away (`wet_lamps`).
5. **The value plan in the light:** a dark near town against a bright horizon, the planes parted by a thick haze of distance and a low mist over the harbour, lit by the moon in B (`sun_a`, `sun_b`, palette `fog`, `mist`, `mist_from`, `mist_depth`); the lantern lights little of what is near it.

### 6.11 The weather of B

**After the rain.** B begins just after the rain, as the references wanted a starry night over a mirror sea: the sky has cleared, the stone is still wet and mirrors the lamps, and only a few drops of a passing shower fall (`[rain]`). The moon is never hidden long. Rain is sheltered by the moon's shadow map; the lantern's circle is dry. Weather never changes a solid or a rule.

### 6.12 Buildings as volumes

**Plain volumes, as in the key frame,** since more trim than the reference read busy and heavy. A building is:

- **A tall plain block,** 4 to 7 m wide and four to six storeys on the harbour row, sharing its side walls; heights change from house to house. Relief of 8 cm or more is geometry, flatter is painted, and little is painted.
- **Few openings, quiet trim:** windows on a loose grid with a sill and a plain frame; quoins, one band and a low cornice may stay, painted a step lighter than the wall, so they read near and melt into the block from afar (less contrast of value, not less detail); no striped awnings, no string course at every floor.
- **One contrast of hue:** the doors, shutters and a sign (and a shop's awning, of one colour), at the eye's height and about a tenth of the building, take a colour across from the wall (the office: grey teal on ochre; on the row a cool grey blue, sage or teal on a warm wall, a rust or ochre on a cool one); its value stays near the wall's, about 0.2 under it. Each house of a row may take its own wall and its own contrast hue; the row stays one family because the walls part by value and the hues come from a few. The palette lets this one role keep a little more chroma (`palette.py` `chroma_of` trim, A only). B keeps the general cap; B reads by value. Balconies and outside stairs where a way or a story needs them: a stair belongs to a house or a wall, never stands alone on a slope.
- **Roofs as soft shapes:** low-pitched terracotta read as one mass of a middle value, never the darkest thing in the frame; tiles only where the eye is close. A pitched roof is not walked (3.7).

Hero buildings (harbour office, sea gate, lighthouse) are made by hand; buildings of the questions get one hand-made feature. The trim's tone is the wall a fixed step toward white (`kit.lighter`), and the harbour's houses share one window (`kit.window`). The storm's line of B on their outer walls is one number for the harbour (`spec.ART harbour storm`, 1.25 m over the quay). Every building of the plan is drawn by art or by hand; the generator draws only their colliders (the older grammar, `parts/procida.py`, still decides the harbour row's terraces). The market's houses, its hall and the fallen house of the market are built in Blender from the same kit on the plan's footprint, eave and roof (`art/market/`). So are the fifteen plain houses of the hall lane, the north lanes, the mule road and the fill (`art/houses/`, the house's parts shared in `art/harbour/planhouse.py`): their look is a rule, not a hand list (the hand goes to the rooms of the clues): windows on a grid of bays with one bay for the door, a wash and a trim of the palette drawn by the house's seed, the plan's roof of each kind (gable along or across, hip, shed, flat behind a parapet); in B the two whose roofs fell (the plan's `ruined`) stand open to the sky on broken wall heads. They stand on the plan's plinth over the ground as it lies (`spec.ART houses plinth`), not on a cut, since their walls reach the lowest ground round them. The hall's solids are written once in `island/solids/hall.py`; its upper hall is the fair committee's room (a cupboard of ledgers, the trestle of the fair's bunting, a bench under the notices), the cupboard and the bench kept under the roof in B, the trestle gone with the fair. The keeper's cottage on the summit is the same (`island/solids/cottage.py`, `art/summit/`): lime walls on a rubble footing, sage shutters, the child's room behind them; in B its south slope has fallen inside while the stone gables stand, so the half of the room under the sky obeys the ledger (3.9: the iron bed rusts and stands, the desk rots to stubs, the chalk washes off the slate) and the half under the leaning north slope keeps the cloak and the tie beam the gulls nest on. The lighthouse is drawn there too (`art/summit/lighthouse.py`) over the generator's round tower, which stays its collider (a round thing is not made of the plan's boxes): every surface the body touches is drawn on the generator's own radii and stair line; its lantern's glass is told by its bars, not drawn, since the town's glass is a dark pane. The church (`island/solids/church.py`, `art/church/`) is the plan's house tagged 'church', drawn over its collider with its porch and the fair's steps: in A green garlands swag between its windows; in B, the night the island sheltered there, it is kept, every other window lit by a candle on its sill and a lamp by the open doors. The bell tower beside it (`island/solids/tower.py`, `art/church/tower.py`) is of warm dressed stone, the stone being what sets it apart from the lime nave; inside, oak steps and landings climb round the open well to the bell, which hangs with its clapper and no rope. Under the ground (`art/church/under.py`, over the generator's boxes): the crypt, ashlar under a low ribbed vault, the names of that night in charcoal on its north wall in B; and the bell stair's cellar, rubble under its grassed mound, the fair's crates across its back in A and in B the pit its floor fell into, board ends left along the walls.

## 7. The map

### 7.1 Principles

The island is a place, not a road: streets, stairs, roofs, gardens and shore form a net, and the player goes where curiosity leads.

- **Many ways up,** some open in one moment only, so crossing the moments is part of finding a way.
- **Never lost:** the lighthouse above, the harbour below, the bell tower to the west.
- **The open sea behind:** from the quay and the pier, a turn of the head shows the open sea and the sky. The mole is low (its walk 0.6 m over the quay) and its parapet stands in pieces with the sea between them.
- **No walking without something to see** for more than about 30 m.
- **Small enough to build whole:** about 133 m by 85 m, rising to 40 m at the lighthouse.

References for exploration: Kakariko and Hateno (Zelda), Stormveil (Elden Ring), Outer Wilds.

### 7.2 The island and its districts

| District | Height (m) | What is there | Question |
|---|---|---|---|
| Harbour | 1 to 7 | the quay (start), the sea gate and lock keeper's hut, the harbour office, the pier, the boat sheds | Q1 |
| Market | 8 to 13 | the square and stalls, the market hall, the stall stair, olive terraces | Q2 |
| Lanes | 13 to 21 | two north lanes, the fallen house (a way of B only), the well court | Q4 clues |
| Church | 20 to 25 | the square, the church and crypt, the bell tower, the cemetery | Q3, Q4 |
| Summit | 26 to 40 | the lighthouse and the keeper's cottage | finale |
| Shore | 0 to 3 | the east cove, the north landing, the sea caves | stories |

The heights that the body reads (7.4) and the sizes of the question objects are not shrunk with the island.

### 7.3 Ways: the net

A way is a street, stair, ramp, path, shore, roof or cave. The ways are data in `tools/map/island/ways.py`; `python tools/dlmap.py numbers` prints them with their lengths and grades.

**What the moments give.** Only A has the net-loft passage, the stall stair, the keeper's timber stair and the north half of the arch lane. Only B has the east cove (low tide), the fallen houses as ramps of rubble, and the south half of the arch lane. The heap of wreck closes the quay in B only and teaches the switch. The arch lane is walked half in B and half in A.

### 7.4 Heights that speak

| Top over the ground below | Reads as | Used for |
|---|---|---|
| up to 0.45 m | a step | kerbs, stairs |
| 0.45 to 2.0 m | a ledge: climbed | garden walls, terraces, crates, low roofs |
| 2.0 to 2.6 m | not used | nothing is built here |
| 2.6 to 3.0 m, edge marked | a grip: jumped to | the few ledges a way is meant to climb (3.7) |
| over 2.6 m, or no top | a wall: closed | house walls, cliffs, the heap |

**What closes a way** is only what an island has on such an evening (a shut gate, nets hung across a passage, the high tide) or twelve years later (the heap, fallen houses, a buried stair, rotted timber).

### 7.5 The edges

The shore path, the sea caves (walked by lantern light), the flat roofs as a second street (planks in A, fallen roofs as ramps in B) and two cliff paths. The rest of the cliff is sheer and reads so.

### 7.6 Reveals and overlooks

An overlook is a bench or wall to sit at: the traveller sketches the view and the game saves. There are six, placed where rays over the model see most. The first frame, on the pier, sees the lighthouse, the bell tower, the heap and the Alba's mast.

### 7.7 Rewards of exploring

| Reward | About how many |
|---|---|
| A view (overlook) | 6 |
| A story (a person's evening, or the twelve years after) | 10 |
| A way (a shortcut across the moments) | 6 |
| A clue | 18 |
| A dark place (caves, crypt, crawl space) | 3 |
| A small favour (8.6) | 3 |
| The child's chalk marks, leading to the crawl space | 5 |

A dead end always gives something.

### 7.8 Landmarks

The lighthouse, the bell tower, the Alba's mast (B), the market hall clock, the washing lines of the lanes.

### 7.9 Beyond reach

Only the sky, the open sea and the far mainland with its own lit lighthouse. No causeway, road or lane is drawn that is not walked.

### 7.10 Rules of the plan

The plan is data in `tools/map/`; `python tools/dlmap.py check` and the C++ tests hold it:

- every place is reached from the quay in some moment with no question answered;
- every act is possible from the start, and none makes another question unanswerable;
- every question has two or more free clues in more than one district;
- every join between ways is within a step, and every way within its grade;
- every height follows 7.4;
- every loop of the net holds something of the two moments; every dead end gives something;
- the first frame and the overlooks see what they promise (rays);
- every stair is walked by the real body, and the body stands on every way without sliding (`tests/test_walk.cpp`);
- every prop stands on a floor or hangs on a wall; no solid prop stands on a way;
- every find stands on what holds it, not at a height of its own (`finds.settle`): the floor of the house its place is in, else the way it is on, else the drawn ground, or a floor that the row names with `on` (the roof of a house, one way where two cross, a floor of `spec.FLOORS`: the mole, the upper hall, the crypt, the belfry), with `over` for a thing on a table; a prop is put on the drawn floor within `spec.FIND_REACH` (0.3 m) of that height, or the build stops. So a ground or a way drawn again takes its finds with it (`test_island.py`). Until 2026-12-12 every row gave a height of its own and a prop looked for a floor from 1.6 m under it to 1.0 m over it: 21 of 137 heights had drifted 0.3 to 0.9 m as the ground was drawn again (the upper hall was 15.6 m in the table and 16.0 m built), a stale height could put a prop on the floor above or below, and the lights of the scenes, the overlooks and `data/slice.csv` used those heights as written. Anchoring them moved only finds, and one prop: the hall shrine, 0.35 m up onto the lane it hangs over;
- **the audit of sense** (2026-12-14, `python tools/dlmap.py sense`, `island/sense.py`; the walk, `tools/walk.py`): the author's review of the finished buildings and ground found things that could not exist (crooked stairs, a bench on a roof, bunting in the air). Each piece had been judged alone in its own views, and the checks above hold the route and the copies of the plan, not physical sense: the rule before this one (`island/afloat.py`, removed with its check) asked each drawn piece of the generator for one neighbour within 0.15 m, so a line and its flags held each other; it never saw the art; and it counted a collider, which is not drawn, as a wall. The audit reads the town file as the game draws it, the art's meshes included, and holds it to three rules. *Stands:* every drawn piece is carried, through what it touches (0.15 m), down to the ground or the water, and no loose thing of wood, cloth or leaves stands on a house's roof, but on one the plan names as a floor. *Hangs:* a line is held at both ends and clears a head (1.8 m) over a way. *Steps:* the risers of a flight are equal (0.15 to 0.19 m) and its goings within what a foot takes (0.20 to 0.65 m, or a landing), on a curve its treads meet edge to edge and keep 0.15 m at their narrow side, its sides are lines (it narrows to pass a house, it does not zigzag) and it lies in no house. The first run found 54 things: the fair's bunting (seven pairs of end points written as numbers) and the quay's wire of bulbs with free ends, nets and hooks on walls only the collider has, kerb stones over a drop, and all 15 flights, whose treads took their height from the nearest 0.5 m cell of the ground (risers from 0 to 0.65 m in one flight) and turned with the way's curve. A walk of every way (a picture every 15 m, both moments, 113 pictures, each asked only what could not exist or be used) added what a rule does not see: rock through walls and stair sides, doors over a slope, sills at the path, pipes that end in the air. The rules join the checks as the findings are fixed at their source (`sense.GATE`: `python tools/dlmap.py check` fails on a finding of a gated rule, and names the open ones). *Lines and hooks* (2026-12-14): the cause was one, a prop set against the plan's outline of a house, which is the collider's wall, while the art draws its wall 0.2 to 0.5 m behind it. A mount now asks the drawn triangles (`island/drawn.py`, a ray to the first face: the generator's own and the baked art's, which `world.objects` is given) and sits on the face it finds; a line's end with no wall within reach stands on a post from the floor, a shrine or candles with none on a stone pier, and what finds neither is not made and fails the check (`spec.HANG`). The fair's lines are data (`spec.FAIR_LINES`, `spec.FAIR`: each end a hook on a drawn wall or a pole; the bunting of the market square, which hung from four points in the air over it, runs from the hall's front to five poles), the quay's bulbs hang on arms from the facades with wire only between neighbours, a kerb stone lies on the ground at the way's edge or is not laid, and a headstone stands only where the ground under both its ends is level. *Stairs* (2026-12-14, `parts/blocks.py flight_treads`, `land.STAIR`): the body walks a ramp and the treads are only drawn on it, so the ways, the ground and the walk stay and only the drawing changed. A tread's edge is where the ground along the line (read between the cells, its pitch evened over 1 m) crosses a whole number of risers: every riser is the same by construction, the going follows the slope, and a level stretch comes out as one long tread, a landing. Each edge is square to the line where it crosses it and two neighbours share it, so on a curve the treads are wedges that meet (winders, as a cliff path is built), the line's corners are rounded over 2 m, a turn sharper than the narrow side allows is spread over the treads beside it, and where that is not enough the flight is narrower (to 1.2 m: the cliff stair); a flight is as narrow as its narrowest place within 1.5 m, so its sides are lines beside the cheek walls, which stay where they were (they are solid: moved in to one width for the whole flight, they left no room to push the mason's block up the stall stair, `test_things`). The audit measures the treads that are drawn (one function gives them to both), and the rule `steps` is gated. Rejected: straight flights with level landings at every turn (new ways and new ground under them: the walk and the route are measured on these), and treads level with their upper edge (the feet, which stand on the ramp, would sink half a riser into each). *Roofs and benches* (2026-12-14): the bench and the planters "on a roof" stand on the two roof terraces of the plan (the second street), which have parapets and are entered level from the lane behind; they read as a roof because their floor was one plain face, so the terraces' cotto has its joints drawn (`art/harbour/second.py TILE`), and the rule knows the plan's roof floors. A bench stood at every overlook at the overlook's own height: on the screed of the shed roofs, and on four slopes with its legs in the air or in the ground. It now stands only where the ground under its legs and seat is level (`spec.BENCH`), which today is the sea stair's head alone; the others come back with a level place at their overlook, which is the ground's work (7.13). Rejected for the mounts: moving the collider's walls onto the art's (the walk and the route are tuned on them), and a table of mount points written by hand (the next change of a facade breaks it silently; the ray follows the facade).
- the route solver walks the geometry with the step, the jump, the clamber and the switch, and fails on any way round an act (`tests/test_route.cpp`);
- every random draw of the generator is seeded by what it makes (`geo.seeded`): a house by its place, a row of lots by its lane and side, a cell of the fill or of a grid of plants by the cell, a find by its id, a piece by its name; never by its index in a list or from a generator shared with other things. So a change of the ground or of one house moves only what it touches (`test_island.py`). Until 2026-12-12 the looks of the houses were seeded by their index, and the pines, cypresses and shrubs drew from one generator over a shuffle of the ground: a house fewer, or ground drawn again anywhere, gave every later house a new look and moved every tree. The one re-roll that followed put a fill house, a cypress and a pine in front of the church as seen from overlook o3 (game shots), so that line of sight is kept clear too (`spec.VIEWS`), and the pines keep off the lines of sight as the houses and the cypresses do. That a change moved only what it touches is read after each build: `dlmap build` compares the island with the one built before it and says, by the district of the nearest find, what was added, removed or moved by 1 cm or more and which 4 m cells were drawn differently (`tools/map/moved.py`, `dlmap moved` for the list); moving the east fill zone 4 m changed only the cells from x 36 to 56.

### 7.11 How the island plays

The first frame shows two open ways and one closed; the first mistake (the heap) costs nothing. Choices come often: many places where three or more ways meet. Every district is a level with its own view back to the harbour. Loops, not corridors.

### 7.12 Districts as floors

A district is a set of floors at several heights joined by the heights of 7.4, and every corner differs between A and B. The content is the table of finds, `tools/map/island/finds.py` (about 130 rows). Examples:

| Place | A | B |
|---|---|---|
| The pier end | the fair's boats moored alongside | the last 4.6 m gone; the lantern holds them |
| The east end of the quay | the fair's timber gangway to the mole | two stubs in the water; the mole is reached over the rocks of the cove |
| The boat sheds | crates stacked to the second roof; the fair's rack of nets shuts the first roof and its loft off | crates as stubs; the east shed a ramp; the second fallen in, its gap crossed only by a plank that lasted (P1) |
| The harbour office | the crew list on the desk | the office copy kept under the roof, reached over the crate's stone |
| The stall stair | a cracked lintel on a timber prop | filled to its vault, the prop a stub |
| The church porch | the fair's timber steps to the roof; the rope tied to the cleat | the steps rotted; the tarred rope still hangs |
| The bell stair cellar | the crates stacked in the doorway; the child hidden | the floor fallen; the lantern's circle holds it |

### 7.13 The ground

Decided with the author 2026-12-11, after a survey of the ground in game shots: the ground is upgraded for its look; the triangle count is not a goal (the ground's 61,000 triangles cost about 0.2 ms of the GPU), and every way and place that the plan and the tests hold stays where it is (their heights too in the harbour slice; elsewhere the ways follow the relief, below).

- **Cliffs are rock faces of their own,** built from lines of equal height, with smooth tops; the height field keeps only the walkable ground and the gentle slopes. A cliff drawn in a grid of 0.5 m cells is a sheet of thin stretched triangles with a saw-tooth top.
  - **The rock faces, as built** (2026-12-13, `island/parts/cliffs.py`, the numbers in `land.CLIFF`): a cliff is a group of cells steeper than 53 degrees (where the body cannot stand and the map draws a cliff), grown over the ground steeper than 35 degrees round it (where the ground's map draws rock), that falls 2 m or more; it keeps 0.5 m off a way, 1.4 m off a house (step 7), off the terraces, the sea and the cave's cut. 26 cliffs, 1,444 m² in plan, from 0.2 to 43 m, the capes' 5 m tiers among them. The height field keeps the cliffs (the map, the finds and the tests read it); the drawn ground leaves their cells out, and a face fills the hole: the lines of equal height of each bed's foot cut the cells into bands, each band is triangulated with its lines as edges (a constrained Delaunay triangulation), and every point takes the ground's height where it lies; on the grid each such point lies on an edge of a cell, where the ground is a straight line, so the face meets the ground exactly. The ground's cells beside a cliff are drawn one by one and their triangles are split at the face's points on their edges, so the two share every vertex (no T-junction; `test_the_ground_has_no_crack` welds both). A level triangle across a bend of a line is split at its middle, so the face gives the body no shelf to clamber onto. The lines are the levels of the beds (below). The saw-tooth strata of the height field are gone. The faces are colliders of role rock in both moments, read on the map as the ground under them; they are drawn as the ground is, and the rocks set into them are below.
  - **The rock: a smooth mass, and rocks of a kit set into it** (2026-12-14, `island/parts/beds.py`, the numbers in `land.KIT` and `land.ROCKS`; the author's review: the mountain and the ground showed odd diamonds and rings, the rock was to be modelled at the precision of the houses, and, after a first try, by copying mature practice). A critic of full-size game shots named the diamonds: the rock was drawn flat-shaded on the plan's own triangles, which are the ground's quadtree (squares up to 16 m) and the long triangles of the cliffs' faces, each cut on the levels of the beds and pushed out, so a face read as facets and rhombi of metres with dark seams fanning across them. Now the plan's surface of the rock (the ground's triangles and the cliffs' faces) is drawn as the ground is, by the terrain's shader with smooth normals in the rock's colour of the map of the kinds (a cliff's cells are rock in the map whatever lies at their top, and on ground steeper than 45 degrees the brush moves an edge 3 cm at most: moved in plan, an edge ran metres up a face as a wedge of the path's colour): one clean mass. The form is modelled the way the cliffs of stylised games are assembled, from a small kit of rocks set large into the mass and into each other: a shape of the kit is a box cut by planes (some of its edges, some of its corners, three large cuts, every plane out of true), so it has a few large chiselled faces of many sizes, none parallel; twelve shapes. A rock is placed on rock steeper than about 40 degrees, turned to the face with its length along the beds and then out of true, in three tiers (anchors of 5 to 8.5 m, 1.6 to 3.6 m, chips of 0.4 to 0.9 m; one in five a pillar, taller than long), the long ones first, each keeping a third of the two lengths from its neighbours so they run into each other, 62% of its depth in the face. Each rock has one of three tones, and each of its faces is toned by where it looks, from 0.72 for one that looks straight down to 1.12 for one that looks up, in five steps: in the shade, where the sun tells no two faces apart, a rock of one tone lost its form. The rocks are solid: they stand out by metres, so the body and the camera are stopped by them, as by the boulders. A rock's length is at most 1.4 times its distance to the nearest way (those underground too) or house, less a metre: a rock that goes as deep into the face as it stands out reached the bell cellar and stood on the steps of the well (the route and the walk tests). Judged on full-size game shots, old against new from the same stations of the walk. Tried first and rejected by the author ("chocolate stuck on a wall"): chamfered blocks laid flat in the beds, 0.2 m proud of the collider; a relief of that depth has no volume and no silhouette, whatever its joints. Rejected: the rock as art baked in Blender (the island's 7,800 m² of rock would need a place in the occlusion map); noise in the shader (below).
- **The colour of the ground is broad flat fields:** one colour for each kind of ground (grass, scrub, rock, terrace wall, sand, paving), changing only slowly with the height and the district, as the flat masses of a painted background. Colour noise from cell to cell read as a patchwork that hid the paths.
- **The kinds of ground are a control map read by the terrain's shader** (decided with the author 2026-12-12 on a paper preview of the olive path and the east stair, edges hard, brush and soft side by side): a colour per triangle made every edge between two kinds the staircase of the 0.5 m cells. The generator writes a map of the kinds over the island, 0.25 m a texel, from the ways, the squares, the quay, the terraces, the slope and the height; the shader draws each kind's colour and cuts the edges, so the colour no longer depends on the mesh.
  - **Edges like a brush:** a crisp line (a few centimetres of blend) along the map's filtered edge, moved by a little noise in world space: about 0.3 m on an earth path, less on paving and least on a stair or the quay. A hard 0.5 m edge read as blocks, a 0.5 m soft blend as smeared.
  - **Paths:** paving in the town and on the quay; outside the town a way of earth, a little narrower than the way and looser at its edge (the olive path, the shore, the mule and lighthouse roads); stairs of stone.
  - **Slow variation only:** the grass warm low and greyer high (by the height), with patches of scrub of about 10 m; no variation from cell to cell. Each kind has one colour in A and one in B from the palette (`palette.py`), and their values step evenly (scrub, grass, earth, paving) so that they part in B without colour; a scrub a small step under the grass did not show at all under the light of either moment (judged on game shots 2026-12-12).
  - **How it is drawn** (built 2026-12-12, `island/ground.py`, `render/GroundMap.h`, `shaders/ground.hlsli` GroundAlbedo): each texel holds its kind and the brush allowed there. The shader reads the four texels round a point and weighs the kinds itself, because a filtered kind number would be a third kind; the edge is where the two heaviest weigh the same. The brush of a texel is the smallest of the kinds near it, written by the generator: taken in the shader from the kind under the point, the grass beside a stair would reach 0.3 m into it and the stair only 4 cm into the grass.
- **Built edges of the ground:** a terrace's riser is a dry-stone wall that follows a line of equal height, with a pale cap and a shaded foot; a house stands on a stone plinth of about 0.6 m, in place of the wedges of rock that the cut left (both kept by the author 2026-12-12 on the same previews).
  - **The terrace walls, as built** (2026-12-13, `island/parts/terraces.py`, the numbers in `land.TERRACE_WALL`): the height field keeps level treads and a hard step on a line of equal height of the blurred ground (before, a riser 0.35 m wide in plan); each line becomes a wall where the step is a ledge of 0.45 m to one rise, no way's cut or house's cut has eased it, and it is 1 m clear of a way and 0.5 m of a house or the orchard. The wall is a solid: a face battered 10%, its foot 0.3 m in the lower tread and shaded, a pale cap 0.1 m over the upper tread with 5 cm of overhang; the body stands on the cap and climbs the wall as a ledge (7.4). On a grid of 0.5 m the step lies anywhere within a cell's diagonal (0.71 m) of its line, so a wall that hid it would be 1.4 m thick; instead the ground's vertices of the step within 0.75 m of a wall are pulled in plan to its face or its back (0.3 m from the line), so the 0.6 m wall holds the whole step, and on a level tread the pull changes no height that is seen. Where a tread is narrower than about 0.7 m (two steps within one cell, on the vineyard's and the hillside's steepest ground) no wall is built and the step stays a riser of the ground, drawn as the wall kind of the control map. Olives keep 0.8 m from a wall's line.
  - **The plinths, as built** (2026-12-13, `island/parts/houses.py` plinth_line, the numbers in `land.PLINTH`): a house of the plan (not the buildings built by hand, the church and its tower, or the houses drawn by an area of art modelled on the cut ground, `world.on_plinth`) no longer cuts the ground: the cut eased the ground to the floor over 1.4 m round it, and two thirds of that ring were wedges steeper than 35 degrees, up to 16 m high where the house stood over a drop. The ground keeps its own shape, through the footprint too (unseen inside the walls; a level floor under them would leave the wedge in the cells that cross the wall), and the plinth is what meets it: a face 0.12 m outside the walls from their foot (under the lowest ground within 1.2 m, so it always goes into the ground) up to 0.6 m over the floor or over the highest ground beside it, with a ledge back to the wall, stopped at the floor in front of the door; stone of a darker grey-brown than the paving (at the paving's tone it read as the plaster). Where the ground lies more than 2.5 m under the floor (the seaward houses of the north lanes, 10 to 11.5 m; two fill houses of the west, 10 and 19 m; and a few of 3 to 5 m) the house stands on a foot of rock up to 2.5 m under its floor, battered 8% out to at most 1 m and laid in the cliffs' beds, the plinth on it (chosen on game shots against the plinth all the way down, which read as blank towers, and a lower house with windows, which read best but cut its windows on the slope; the author left the choice to the work, 2026-12-13). The check of the plan holds that every plinth goes under the ground and stands over it all round. The plinths are drawn, not stood on: the walls behind them are solid.
  - **The tiers of the capes are not walled** (decided 2026-12-13, outside the author's previews): their 5 m risers are part of the relief, rock on a wild cape, where a built wall of 5 m would read as a fortification; they become rock faces with the cliffs.
- **The relief: a hand-placed skeleton, exaggerated** (decided with the author 2026-12-12 on paper previews: today's ground, a skeleton, the skeleton with tiers and strata, and the same exaggerated; chosen the exaggerated one). Today's rise and fall, a stylised version (smooth grass, rock as flat facets) and eroded versions (droplets, spurs and gullies) had read false: the big shapes as one lump, the scale as a model, the cliffs not as rock. Real elevation data was refused (too far from the plan's ways and puzzles), and real Mediterranean coasts did not fit a small island either; the island may be exaggerated, as a stylised world that mixes the drawn and the real (in the manner of *A Short Hike*).
  - **A skeleton of lines as data** in `land.py`: one main ridge from the west cape over the church headland, the saddle and the summit to the north-east cape (built only off the town, below); spurs that run down to the sea between the districts (north, south-west of the harbour, the olive cape, north-west); V-shaped gullies between them that end in coves. Each line has a lift (a ridge) or a cut (a gully) and a width; the height field is raised along the ridges and cut along the gullies, strongly (lifts of about 8 to 15 m), with a crag on the summit as the island's landmark.
  - **Fewer, larger forms:** one broad blur, and detail only on the rock; then (2026-12-13, terrain step 3, the author finding the slopes too smooth to read true) a little detail on the gentle slopes and stones at the foot of the rock, below.
  - **The detail of the slopes** (2026-12-13, `terrain.detail`, `island/parts/boulders.py`, the numbers in `land.DETAIL` and `land.BOULDERS`): once the ways are cut and the houses stand, a swell of smooth noise (0.15 m over 2.5 m and 0.35 m over 5 m, one standard deviation) is added to the ground, faded in from 0.5 to 2.5 m off a way's cells, 1 to 2 m off a house, 1 m off a field of terraces (the treads keep their level), 2 m off an area of art and 2 to 4 m off a way underground, and out from 20 to 32 degrees of slope. So every way, square and house keeps its height, and the finds are placed on the ground afterwards. On steeper ground the swell made new rock, whose cells the beds cut into facets, and knobs of rock through the grass stood beside the ways as slabs (game shots): both were taken out. Since almost all the open ground is steep or near a way, the swell reaches only a few per cent of the land (the capes' level tops and the gentle fields). Fallen stones lie on the grass at the foot of the rock: about 60 boulders of 0.25 to 0.65 m, more and larger near the rock, where the grass lies at least 0.15 m under it, their own size and 1.5 m off a way (at 1 m one stood at the keeper's path as a slab), each an icosahedron drawn out of true, flattened, turned and sunk 40% of its height, a solid of role rock. Judged in three rounds of game shots: partly; the swells barely show, the stones are small at the views' distances. The ground cover (tufts, low scrub) that the survey found missing everywhere is not part of the relief: the author's to decide (14).
  - **The mountain paths** (2026-12-13, `island/parts/edges.py` path_edges, the numbers in `land.PATH_EDGE`): the earth ways outside the town (the olive path, the fallen house's, the east shore's, the mule road, the lighthouse road, the north cliff path and the keeper's path) keep their line and height but lose the box walls of the lanes, which stood up to 1.7 m every 1.5 m on both sides and read as a row of slabs and a sawtooth edge; a piece is kept within 2.5 m of a shrine set in the way (the mule road's turn). The uphill side is the ground's own cut, drawn in beds where it is steep. Where the ground falls 1 m or more within 2 m of the edge, a kerb of dry stones on the way's level, 0.08 to 0.26 m, spaced 0.3 to 1.2 m with one in about two left out (solid, about 70); elsewhere a pebble by chance beside the way, clear of its tread (drawn only, about 110). Each is the boulders' broken stone in the rock's tone. Judged in three rounds of game shots: the walls and the sawtooth are gone (better); boxes read as crates, an even row of stones as a chain of beads, and the kerb still reads less clean than the walls did (about the same). The gaps and the tone were widened after the third round and are judged in the whole-map check. Not built: a worn tread and ruts in the way's surface (the way's colour is the map of kinds); the cliff path's stair keeps its walls.
  - **Tiers:** away from the ways and the terrace fields the hillside is a few big level tops with steep risers, about 5 m apart.
  - **Cliffs read as rock:** beds that dip a little to the east, lighter and darker, on all the steep rock; the cliffs are rock faces of their own with rocks set into them, as above.
  - **A smooth town, the harbour slice pinned** (chosen with the author 2026-12-12 on a paper sheet of three balances, built the same day): keeping today's ground near every way and house left the relief on 9% of the land and read as today's lump; letting the relief lead (62%) gave spikes, road embankments and a busy town. So the skeleton fades out 2.5 to 8 m from a way (the tiers 4 to 10 m: the relief on a quarter of the land), and the town lies on the smoothed ground:
    - the harbour slice keeps the heights it was built and tested on: its two lanes and the market ruin's path are held by hints in `ways.py` (within 0.12 m, and within 1 mm where a way or a hand-made arch meets them), and the eaves of the hand-made quay houses are the art's;
    - every other way follows the smoothed ground under its line (up to 2.1 m from before), the props on them stand on the new floor, and the houses of the lots are placed again on it (10 of 38 moved); a way end that came out too steep is held (the mason's wall), a mark whose wall went is put on the nearest wall of its place (chalk 3, on the bell tower over the church square);
    - the ridges stop where the town begins (decided with the author 2026-12-12 on game shots): between the church square and the north lanes no ground is more than about 10 m from a way, and a ridge of 8 to 15 m there stood beside the lanes as one blank wall that hid the lighthouse (lowered at the saddle alone, it still did); the main ridge runs on the west cape and the church headland and again from past the north lanes to the north-east cape, and over the town the summit is the crag on the old rise;
    - **the north lanes, drawn again with their ground** (option A chosen by the author 2026-12-12 on paper against a spur between two gullies and two shelves, built the same day): the lanes lie in one bowl, a gully that runs down to the north landing (its floor the cliff path), with a low ridge at each end of the district, past the lookout at the west end and over the lower lane's col at the east. The lanes run along the bowl's lines of equal height, the upper at 20.3 m and the lower at 13.8 m, found once on the ground and kept as fixed points in `ways.py`; the skeleton is not faded under these ways (`land.WITH_SKELETON`), since they are drawn on it. The town test found what paper did not: on the bowl's west side the lanes are 4 m apart for 6.5 m of height, too close for a way between them, so the east stair turns once to meet the upper lane square, and the fallen house's way of B climbs the west ridge's flank from the end of the lower lane. The houses of the district stand on walls of at most 9.6 m (11.7 m before). Each side of a lane, and the fill, places its houses with a random generator of its own: with one for all, a lane drawn again moved every house placed after it on the island (the bell tower left the first frame on paper);
    - **the summit, drawn again with its ground** (option C chosen by the author 2026-12-12 on paper, built the same day): a notch 16 m deep cut into the saddle west of the lighthouse road (a gully in `land.GULLIES`), the houses of the saddle kept off it, and the summit raised 6 m by the crag alone (`land.CRAG`: lift 18 m over 14 m), the lighthouse floor at 40 m and the cottage raised 3 m to 34.8 m; the road and the keeper's path are drawn on the skeleton. The road goes one bend round the east of the summit and turns in to the door from there. The town test found what paper did not: the keeper's path drawn on paper lay on the road's east leg and passed 3.5 m under its last leg, so it leaves the road at the east leg and runs down outside it to the cottage's door; and the level pad of the lighthouse eased up over the road below it, so the pad keeps the ground of the ways. Then the road passes 1 m from the tower's foot and 18 m under it, and the pad stood there as a bare drum of rock (game shots): the tower stands on a round terrace wall of battered stone (`spec.LIGHT` pad_r, base), and past the wall the ground is cut down, never filled. Also chosen by the author on the shots: the notch reaches 13 m from its line, so its flank runs down to the road (at 10 m a fin of rock stood between them), and it has no tiers (`land.TIER_FREE`: its 5 m tiers read as boxes and blades); each fill zone places its houses with a random generator of its own, as the lane sides do. Overlook o3 moves with the road and still sees the bell tower; 65% of the net sees a tower;
    - **the church headland, a citadel rock** (option B chosen by the author 2026-12-12 on paper, built the same day): the church square stays at 24.6 m and the rock round it is cut 14 m deep on three sides, by a cove from the north sea toward the cemetery's north wall, a cove from the south-west sea under the church's west end and a deeper west cove under the cave stair (`land.COVES`, plain V's with no tiers); the main ridge stops on the west cape, the north-west spur is gone and the south-west spur starts below the mule road's hairpin; the cemetery path, the cliff stair and the arch lane are drawn on the skeleton. The finds that stand on the cemetery's ground rise with it (0.66 m). The grave candles and the child's fourth chalk mark stood on the bank wall of the cemetery path, which the new ground no longer needs, so they have a piece of the cemetery wall of their own at the path's turn below overlook o5 (`spec.GRAVE_WALL`): its top stays under the view to the sea, and it is off the camera's arm there (set 2.4 m behind the bench, it filled a quarter of the frame at o5). A corridor from the square to the lighthouse is kept free of houses and of the cypresses round the church (`spec.VIEWS`). The olives draw from a random generator per place of their grid, so a change of the ground no longer moves every olive. Found when built, not on paper: the piece that the check found hanging on the olive terraces was not an olive but the orchard gate, whose east post stood 0.66 m over the orchard's top at the terrace's edge, held until then only by an olive that happened to touch it; each post of a gate now stands on the floor under itself;
    - checked when built: the bell tower still shows over the saddle from overlook o3; no spike on the crag; beside the ways no new trench or bank of more than about 1 m; the steps of the height field (terrace risers) leave a few one-cell bumps of 0.3 to 1 m, which the terrace walls (above) now hold.
- **The ground meets the built edges cleanly** (the author's gaps beside the harbour's road, 2026-12-11): the quay's ground is level out under its 1 m coping, so the half-metre cells that fall to the sea lie under the coping and behind its stone (they showed as a saw-tooth inland of it); the cut of a house no longer leaves a slot beside a way that passes closer than its margin: the strip is filled to 0.2 m under the way (the treads of a stair stay clear), never nearer than 1.5 m to the house's eave (a roof is never made a floor), and a drop deeper than 3 m is kept for a wall or a foot of its own.
- **The mesh follows the ground** (2026-12-12, `island/ground.py`, the numbers in `land.MESH`; chosen by the author on a measurement): a restricted quadtree, where a square of 2 to 32 cells is kept whole if its two triangles lie within 2 cm of every point of the grid in it (0.3 m on the sea bed deeper than 1 m, seen only through the water), no square lies beside one less than half its size, and a square beside smaller ones is a fan from its centre over the midpoints of those sides, so no crack and no T-junction opens between sizes. The ground is rough at the scale of a cell outside the level cells, so the saving came only when the cliffs left the height field (66k to 61k triangles).
- **An area of hand-made art may draw its ground** (the author's call 2026-12-13, first in the market: `spec.ART` ground): the generator's ground triangles and rock faces whose middle lies in the area become colliders, so what the body walks on and is stopped by stays the plan's; the art takes them from the blockout and draws the gentle ground as it is, added back as terrain so the shader and the map of the kinds draw it as everywhere else (`town art_ground`), (`town art_ground`), and, with the rock faces, as beds of limestone the ground the map of the kinds draws as rock (`island/ground.py` drawn_as_rock), cut on even beds of 1.1 m (land.CLIFF), one bed leaning back and the next overhanging so that side by side they take the light differently, flush with the ground where they meet it (`art/market/terrain.py`); the generator's beds leave the area's rock to the art. When the generator drew the rock of the whole island in beds (above), the market's were judged against them on game shots and kept: on the market's low banks the generator's read as faceted lumps, the art's as clear ledges (2026-12-13). `test_art` holds the art's gentle ground to the plan's within 1 mm, which also keeps the seam at the area's edge closed.
- **A room that is entered has a lamp** (2026-12-14, the author's review: "the rooms have no lamp, which is strange"). Measured first: the office's upper room, the hall, the nave, the sanctuary and the lighthouse's foot stood 5 to 18 m from the nearest light. Each now has a lamp on a chain (`spec.ROOM_LAMPS`, `parts/scenes.py room_lamps`): the chain is hung from the ceiling that is drawn over its place (a ray up through the drawn faces, as the wall mounts of 7.10), the lamp 2.7 m over the floor so a head passes; a room with no ceiling over the place fails the check of props instead of getting a lamp in the air. It burns in A; in B it hangs dark where the ceiling still stands (only the sanctuary's burns in both: someone tends it, as the doorstep lamps say someone stayed). The renderer lights a pixel from the nearest lamps of the moment (`render/Lights.h`), so five more cost nothing measurable (first frame 2.03 / 2.42 ms). Rejected: a lamp on a stand (it takes the floor of small rooms and the walk's width); lighting the rooms by a brighter ambient (the rooms would lose the dark that the hand lantern is for).
- **The windows of a room that is entered stand open in A** (2026-12-14, the author's review). `art/harbour/kit.py window(ajar=True)`: the two glazed leaves are swung into the room on their hinges, each by its own angle (`AJAR`), and the hole is air, so the room is seen from the street and the street from the room. Only where the wall's hole is cut through: the office and the lock keeper's hut (its south windows; `kit.casement_ajar` is shared); the hall's upper windows and the summit cottage's are recesses in a block and keep their glass until their walls are cut. B keeps glass, shut leaves or none: an open window is a sign of people, which is what B lacks.
- **A key building is told by its light** (2026-12-14, the author's review: key buildings may be beautified and stand out, within the colour design). The design gives a moment one palette and one warm accent, and says lamp glass is the warmest thing in a view (6.2), so a landmark gets no colour of its own: the church's door and the lighthouse's door each have a pair of lanterns on brackets (`spec.DOOR_LAMPS`, `parts/scenes.py room_lamps`), mounted by a ray on the wall drawn beside the door, lit in A and dark in B. The eye is led to the door at dusk by the only warm thing near it. Open: the hall and the office have their own lamps already; a richer trim or silhouette of the four landmarks is art work by hand and is not done (14).
- **No look by noise on the rock or the ground** (2026-12-14). Tried the same day and taken out after the author's review of it ("odd diamonds and rings"): the rock's value in six steps by its height in the relief, streaks, a damp foot and grass lapping in the shader, a slow drift of value over the ground, a shade round rock and walls read from the map of the kinds, and a dark edge along an earth way. At the game's size the steps were rings round every hill, the dark edge two wobbly lines along every way, and the drift showed the lattice of its noise. What a large surface shows is its form and the light on it (6.1); value is not painted on it by a procedure. The rock's form is the rocks of the kit (above).
- **The numbers of the ground** are data in `tools/map/island/land.py`; `terrain.py` makes the height field from them in three stages: the rock, the terraces, the sea bed.

## 8. The four questions

Each question: the picture in B that asks it, its clues, the act in A, the first plan that fails, and what B shows after.

### 8.0 The design language

- **One sentence:** in B a result with no cause, and where the cause lies; in A one act.
- **Four kinds of act:** bring proof to a person (Q1); apply a rule of twelve years (Q2); put a thing back by a way only A has (Q3); give the light (Q4).
- **The first plan fails for an ordinary reason,** and costs nothing.
- **What people made of raw timber is gone in B:** the same sentence in every district.

### 8.1 The harbour slice

The harbour is the first thing made to be played and the portfolio build: 10 to 15 minutes from the first frame to a short ending, with every idea of the game in it. One idea at a time, taught where it is safe, then turned. Nothing is forced; the stations are met in any order after T1.

| Station | Idea | What happens | What it gives |
|---|---|---|---|
| T0 | the goal | B on the pier: the boatman's line about the dark lighthouse; the dark lighthouse, the Alba's mast, the heap; the first notebook page opens by itself | the question of the game |
| T1 | the switch | the heap closes the quay in B only; in A the quay is clear and the fair is on | the quay |
| T2 | the rule (taught) | the office's upper door is on a landing 4.0 m up; in A its hanging stone stair is shut by a gate, in B the stair has fallen and the door stands open. Push the crate of ballast along the quay in A to the front of the landing; in B its box has rotted and its stone, packed in the crate's shape inside its two rusted bands, is the step from which a jump catches the landing's marked edge (3.7: a worn pale band 0.3 m deep, an iron ring every 0.7 m) | the office copy of the crew list (Q1) |
| T3 | the lantern circle | the lost pier end stands in B inside the circle of the lantern set down in A; outside it B keeps of that end what the ledger keeps: the tarred bents stand in the water, the raw deck and its beams are gone (`spec.PIER_STUFF`, held to `Ledger.h` by the map tool's test), so the pier reads broken, not short | the carving on the last bollard (Q1) |
| P1 | prepare: what lasts | two planks on the quay in A, one pale, one black, 0.6 m of quay between them; a slot across the roofs of the first two sheds. In A the rack of nets shuts the first roof off; in B the second roof has fallen in (4 m, more than a jump). Carrying one means setting the lantern down. In B only the tarred one still spans the gap | the net loft in B: Mira's letter, never opened (Q1) |
| P2 | prepare: growth | the woman of the quay's pot with an olive seed on a stone step in the shade at the end of her house; another step in the sun by her door. In B, from the sunny step, an old olive: a low limb and a crown (2.4 m), climbed from the quay. One idea only: sun; the sea is P3's | her line in the crown (Q1: the Alba's horn outside the shut gate) and a look over the harbour; an optional kindness, no way depends on it |
| P3 | prepare: the sea | the lock keeper's box of papers on his table in the hut; a high shelf on its north wall (1.4 m over the floor). Both under the roof; in B the storm's line runs round the inner walls 1.0 m over the floor, over the table and under the shelf. On the shelf the box has kept his diary; on the table the sea took it. One idea only: the sea, the roof being the same | the lock keeper's diary (Q1) |
| Q1 | the first question | bring proof to a person (8.2) | the gate, the Alba, the short ending |

Each P station uses a rule the island has already shown: pale stubs and black piles stand all over the quay (what lasts), the tide line is on every wall (the sea), and the woman says her mother's tree grew by a sunny door (growth). Q1 has more clues than it needs (T2, T3, P1, P3 and the people of A), so a player who misses a station still finds the answer.

**The quay row** (6.12, `art/harbour/look.py`, `art/harbour/second.py`): what the stations use stands where the plan has it, the walked roofs and their parapets, the sheds' roofs and the ramps of B.

**The lock keeper's hut** (`island/solids/hut.py`, `art/harbour/hut.py`): one room on a rubble plinth under a hip roof. The window by the door in the east wall faces the pier: it is the lit window of the first minute (10.6). Inside, a room lived in (bed, stove, tide table, rope, oilskin), each thing kept or lost by P3's own line: what hung over it is still there in B, what stood under it is gone or stained, so the room teaches the sea's rule before the box is moved. Inside, the storm's line of B stands 1.0 m over the floor, which is 0.6 m over the quay: the line that P3 is about.

**The harbour office** (`island/solids/office.py`, `art/harbour/office.py`): two rooms, each a small scene around its clue, with one warm lamp. The ground floor is entered from the quay in A: the desk with the crew list under the lit lamp, the stove with its kettle, the chart of the harbour, a tall shelf of ledgers, a lifebelt. In B its door lies fallen across the doorway; the storm's sea stood in the room, so the line runs round its four walls, the stove has rusted, the kettle and what stood on the low boards of the shelf are gone, the chair lies thrown over, and only the high boards keep their ledgers. The upper room is over the line and under the roof (3.9): what is in it is kept, grey and sound. It is furnished to its size (2026-12-15; the author's review: the rooms looked empty, the furniture small in large rooms; measured, the room is 65 m2 with walls of 4.6 m and its furniture covered 5% of the floor, none of it higher than 1.9 m). The way of a stylised interior is followed, not a true inventory: large pieces hold the walls and reach over a head (a press and a rack of rolled charts of 2.4 m on the piers between the north windows, a rack of ledgers of 2.6 m along the west wall), one piece is the focus (the chart table of 2.4 m by the door, with the office copy and a lamp that someone still lights), rugs make two places of the floor (the table, the order book's stand in front of the press), a chest of chart drawers stands under the east windows with a globe and a chart on the pier over it, chests of records by the west wall, and the roof is three trusses with spars and a furled sail laid on them. A smaller room was the rejected alternative: the office's walls are the plan's and the play's (the landing, the door, the grip). The same rule furnishes the other rooms that are lived in (2026-12-15; measured in the same pass): a room has one piece as tall as its door, tall pieces stand on the piers between windows and low ones under the sills, and a rug gathers the table. The ground floor has a bench for those who wait under the east windows, a board of notices over it, a tall cupboard on the north wall, and in A a rug, oilskins on pegs and a coal box. The lock keeper's hut has his cupboard on the west wall past the bed and his sea chest under a south window; the child's room of the summit's cottage has in A a wardrobe and a shelf of books and toys (raw wood, gone in B as the ledger has it, 3.9). What stays in B is heavy and stood in the sea: it is dark with it. The upper hall of the market (13 m long) is furnished as the meeting room it is: a tall press on the west end wall behind the committee's table, two forms in rows before the table, the spare forms stacked on the east end wall, and in A the fair's bunting along the hall (`spec.HALL_UPPER` `furniture`); the way from its door to the loggia stays free. The nave (14 m by 7 m) had six short benches along its aisle; it has pews now, six rows across it that face the altar on both sides of an aisle on the door's line (`spec.PEWS`), some pushed askew in B. The small rooms were measured and left as they are: the net loft, the crypt, the bell cellar and the foot of the lighthouse have furniture on 12 to 23% of a floor of 8 to 20 m2, or are a stair round a newel; what the review named was furniture lost in large rooms. Only the boards inside the door that stood open twelve years have rotted, where the rain came in. The stove, the shelf, the table, the press, the racks, the drawers and the chests stop the body (`spec.OFFICE` `ground_room`, `upper_room`); the way from each door to its clue stays clear.

### 8.2 Q1. Why did the Alba sink?

| | |
|---|---|
| Picture in B | the Alba's mast outside the sea gate, rusted shut |
| Clues | the lock keeper's diary (B, by P3); the office copy of the crew list with Mira's name (B, by T2); 「父さんには内緒 ミラ」 carved on the last bollard (B, by T3); Mira's letter in the net loft, never opened (B, by P1); the lock keeper at his winch: 「上からの命令だ。」 (A) |
| Act in A | take the crew list from the office desk and give it to the lock keeper; he reads 「ミラ……？」 and opens the gate |
| First plan | turn the winch: he stops the traveller |
| B after | the gate rusted open, the Alba at her berth, the two south windows of his hut lit beside the east one (lit from the start, 10.6): he is at home |
| The ending | a second after his line (`[camera] ending_wait`) the world turns to B by itself, the one switch the lantern does not give (as the sweep of 5.4), and a framed shot (3.7) eases out over the basin to the gate, the Alba and the hut, holds and hands back: about 8 s (`shot_ease`, `ending_hold`); a turn of the mouse ends it, walking is never taken away |

### 8.3 Q2. Why could nobody get up?

| | |
|---|---|
| Picture in B | the stall stair filled to its vault, a rotted timber stub beside it |
| Clues | the stub (B); the market hall's arch on a stone pier, standing (B); the mason: 「ひびが入っててな。それまでは木で持たせる。」 (A) |
| Act in A | push the mason's stone block, set down on the stair's landing, under the lintel |
| First plan | push a crate of apples under it: in B rotted slats, and the lintel fell anyway |
| B after | the lintel stands; the stair is the short way to the lanes |

### 8.4 Q3. Why was the bell silent?

| | |
|---|---|
| Picture in B | the bell whole, with no rope |
| Clues | a tarred rope hanging from the porch roof with no way up (B); the fair's timber steps and a note 「鐘の綱 拝借 祭りの間」 (A); the ringer: 「綱を祭りに貸しちまってな。」 (A) |
| Act in A | climb the fair's steps, untie the rope, carry it into the tower and tie it to the bell wheel |
| First plan | ring the bell without a rope; give the rope to the fair's man: he ties it up again |
| B after | the rope on the wheel; the church kept as the island's shelter, candles lit |

Q3 is made last and is the first question to cut (8.7).

### 8.5 Q4. Why was the lighthouse dark?

| | |
|---|---|
| Picture in B | the dark lighthouse, from the first frame |
| Clues | the keeper's log: 「子を探しに降りた。灯は点けずに。」 (B); the child's room with a chalk map marked 「ひみつきち」 (A); the keeper asking everyone (A); the crawl space floor held by the lantern (B); the child's chalk marks round the island |
| Act in A | the finale (5.2): give the light to the child |
| First plan | search in the open; give the keeper the child's paper lantern |
| B after | the ending (5.4) |

### 8.6 Small favours

Optional, each in one place: a boat hauled above the tide line, washing taken in under a roof. Made after the four questions.

### 8.7 The budget

Order of making: the harbour slice (8.1, 12), Q2, the finale, Q3. Cut in this order when time is short: the favours, the storm variants, the opening, Q3. Q1, Q2 and the finale are never cut.

## 9. Environmental storytelling

Three layers of time: the evening (A: the last hour of the fair), the night (B: the storm's marks, a tide line, the wreck), and the twelve years (B: gardens dug in ruins, a roof mended with boat timber, a few lit windows). Each person is a thread across them:

| Person | A | B |
|---|---|---|
| Lock keeper | at his winch, under orders | his hut and diary; a lamp after Q1 |
| Mira | gone to sea | her name on the crew list and the bollard; her letter in the loft |
| Mason | at the stall stair | his stone walls still standing |
| Ringer | in the tower without a rope | his tally and chair |
| Keeper and child | searching / hiding | the log, the crawl space; the grown child at the light |

Left untold: where the lantern came from, the name of the island. Who the traveller is is hinted by what they wear (6.7), never said.

## 10. Guidance

The player always knows what the game asks and where to look, without markers. The island leads first; help is asked for.

### 10.1 Layers of goal

| The player asks | The game answers with |
|---|---|
| Where does this end? | the dark lighthouse, always in sight |
| What happened here? | a picture in B with no cause |
| Where can I go? | lit stairs, fair lights along ways, gaps of sky, open doors |
| Where do I learn more? | the notebook's mark: more to find here |
| I am stuck | the lantern's embers and H |

### 10.2 Light leads

The eye goes to the brightest, warmest thing: fair lights hang along ways that lead somewhere (A), warm windows and their reflections lead from place to place (B). A lit door is open.

### 10.3 The lantern as compass

The embers drift toward the nearest unread clue after 30 s without progress, more after 90 s. H sweeps a beam; a second press after 90 s frames the clue. Help points at a place to read, never at an act.

### 10.4 The map and the notebook

The map is ink on tracing paper (A warm, B cool) under a fog that walking clears. A place a clue speaks of gets a ring with a question mark. No fast travel, no minimap.

### 10.5 Marks of use

Gold means it can be used. Many things are gold, so it is not an answer.

### 10.6 The first minute

Start in B on the pier with the first frame. The boatman says the island's lighthouse has been dark ever since, and the first notebook page writes itself. The heap across the quay and the lit window of the lock keeper's hut are the two things in view that invite a first walk. After 8 s without switching the prompt offers TAB; after 40 s, M. Tested uncoached: does the player see the lighthouse, switch at the heap, and ask why it is dark?

### 10.7 The language of the world

| Sign | Means |
|---|---|
| a result with no cause in B | something was done or left undone in A |
| pale / black timber | does not last / lasts |
| gold | can be used |
| a wall with a top under head height | can be climbed |
| a lit window in B | someone lives here; something was kept |
| a chalk drawing | the child was here |

### 10.8 Sound

A: the fair ending, gulls, music fading, a long swell. B: rain on stone and timber, silence between showers. The switch, a refusal and the lantern set down each have their own sound. The bell is heard across the island.

## 11. Limits

| Item | Value |
|---|---|
| Required horizontal gap | none (optional ways up to 2.5 m) |
| Closed gap | wider than the furthest jump plus 0.5 m (heights: 7.4) |
| Switch in the air | never required |
| A miss costs | a stair back or a wet step |
| Slopes | streets 24 degrees, ramps 27, stairs 32 |

The body's numbers are in `config/default.ini`; the furthest jump is measured by `tests/test_player.cpp` and held by `tests/reach.h`.

## 12. Order of work

Next, each step judged on a picture or played before the next (what is done: [Changelog](../CHANGELOG.md)):

1. **The harbour slice** (8.1), in the order of 14.
2. **The look** (6.10), in the order of 14.
3. **The people** (6.7, 9): the traveller's clothes and calmer motion; the people of the island modelled and moving, turning, gesturing and speaking in their own voice; the push pose.
4. **Sounds** (10.8): the switch, a refusal, a placed thing, a found clue.
5. **The first picture at the final look on the quay:** the quay in B at the first frame, the first page of the portfolio.

Then a new player plays the slice uncoached, and only then: Q2 (the market by hand), the finale, Q3, the look of the other districts, the films. The market's look was moved forward (2026-12-13) as the trial of the look made in Blender: the generator keeps the plan (ways, floors, colliders, finds, the route), the art draws the look from the harbour's kit; if it is better for the time spent, the other districts follow.

| Grade | What is done | Use |
|---|---|---|
| 1 | the harbour slice playable for 10 to 15 minutes with a short ending; the quay in the final look; Japanese lines; a downloadable build; a 90 s video | to hand in |
| 2 | Q2 and the finale | stronger |
| 3 | Q3, the full films, storm variants, favours | if there is time |

## 13. (removed)

The section number is kept so that references to 14 stay right.

## 14. Open

Decided points live in their sections; this list holds only what is still to decide or to build.

**The harbour slice, in this order** (before the rest of the look; each step a session of its own, judged on a picture or a paper check before code):

1. **The stations read and Q1 ends:** built. Found by a walk of game shots without markers and left open: the lighthouse of the first frame reads pale, not dark; the Alba's mast is not read from the quay or the gate (the author's call); the gate raised still reads as shut (its bars come down to the water); the lock keeper reads as a statue and the woman of P2 is faint (step 2); the hut's room not judged from inside (step 3); the line of A stays on the screen into the ending's B.
2. **The people of the slice and their talk** (3.11, 6.7): the lock keeper, the woman of the quay and the boatman; talk by entries with conditions and a card over the head, in place of one baked line each.
3. **The rooms of the rewards:** the office (its ground floor and the upper room of T2) and the net loft of P1 made by hand as small scenes, each clue the focus of its room; the hut's room is the model. Both are built (8.1). The loft stands in the first shed's frame, off the island's axes, so it is no module of `island/solids`: the generator keeps its walls, roof, bench and basket as the collider and the art copies their numbers (`art/harbour/plan.py` LOFT, checked by `test_art`). Left: in B the traveller's lantern fills the small dark room with its glow (the look, on a picture).
4. **The ground of the quay:** paving laid by hand where the eye is (worn paths, kerbs, bollards, a gutter), puddles and the storm's wrack in B; fewer ground triangles away from the ways.

**The decay of B, open** (2026-12-14, the author's review: "the ruin of the old world is still ordinary"). The finding that rules it: B's palette keeps almost no chroma (`palette.ALBEDO` B: 0.02, two hues), so nothing in B can be told by a hue. A green creeper is grey, and a bare render chosen by its colour came out at the wall's own value (0.49 against 0.53) and was not seen. Decay in B is told by value against the wall and by shape. Built on the harbour row (`art/harbour/kit.py weather`, `WEATHER`, `window` states): plaster fallen in ragged patches seated on the base band, their value a share of the wall's own, with the lumps of what fell on the ground under them and a tuft of pointed blades in the crack (3.9 rot and growth); a shutter leaf hanging askew from its upper hinge and a window's hole without its glass (3.9: timber in the open). The judge found these clean but faint at the distance of a walk, so one large sign was added: the balcony of the pier house has fallen (`kit.balcony_fallen`, `look.FALLEN_BALCONY`; 3.9 rust: its iron brackets went), leaving a scar and two stubs on the wall, and lies broken under where it hung with its railing across the pieces, while the store's balcony beside it still hangs, so the two are read together. What lies on the ground looks at the sky and is lit more than a wall, so its value is set lower (`WEATHER fallen`). Tried and withdrawn, each on game shots: decay as noise in the shader over every wall (camouflage: noise does not know where decay has a cause); stains under sill ends, as boxes and then as tapered shapes in four strengths (always bars; they also ran into arches); a creeper of flat leaves (grey polygons). What the next try needs: more large signs that read from 20 m (a roof's hole, a heap that blocks half a door) before more small ones; a body for what lies on the ground (the fallen balcony is drawn only: it is walked through); the foot patches on the houses of the sloping streets (the broken windows are on every plan house of `art/houses` and `art/market`; the patches were tried there and taken off: a plan house knows one foot, not the ground along its wall, so a patch hung in the wall and its rubble lay under the street: it needs the ground's height along each face); a true before-and-after of the row (the sheets of this try compared against an earlier try, not against the row before any decay).

**The refit of 2026-12-14, left open:** the key buildings stand out by door lanterns only (7.13): their trim and silhouette by hand are not done, and no shot yet shows a door with both its lanterns (the camera of a shot is the body, which falls to the ground; three framings missed). The rooms: lamps hang in five rooms and the office's windows open (7.13); a furniture kit, lamps in the crypt, the belfry and the bell cellar, and open windows on the cottage and the hall (their window holes must first be cut through) are not done. The ground's mesh: level places at overlooks o3 to o6 (their benches), the cross fall under the stairs st_lanes_w, st_east and cliffstair_w, the cliff stair's last bend, scree at cliff feet. Seen by judges in passing and not looked into: the hall's floor blown out in B, a hard-edged patch of light on the floor at the lighthouse's foot in B, a pure black slab in the nave.

**The look, in this order** (each point a step of its own, judged on a picture of the game before it is built):

1. **The night sky:** the stars and the Milky Way are not dimmed near the moon, so B has three bright things at once; how they share the night, on a picture.
2. **Far softness and a fine grain** over the picture, each measured on the tested laptop.
3. **The lantern in A** does not yet read as a small warm spark (6.7).
4. **The switch effect:** played, the ripple feels abrupt and ordinary, though it is seen a hundred times. Ideas: a sphere growing in the world from the lantern, the twelve years seen at its front, a flare of the flame, a short sound; the sweep of the ending (5.4) is the same effect larger.
5. **The traveller** (6.7): its clothes with the author, then its face, hair, outline and motion on a picture.
6. **The framed shots** (3.7), after the map is finished (the code is built with the ending of Q1): which overlooks and landmarks get one, chosen place by place on a picture. The pale low town at the bottom of the cliff view belongs to that shot.

Left of the look and measured, not yet a step: the cliff view of A keeps the horizon at L* 82 with the sun in frame, above the key frame; the cost of each effect on the tested laptop.

**The ground** (7.13, decided with the author 2026-12-11; each change of the look judged on game shots old against new before it is committed). Built: its numbers in `land.py`, the control map, the relief, the mesh, the terrace walls, the cliffs, the plinths, and the north lanes, the summit and the church headland drawn again with their ground (7.13; one CHANGELOG line each). Left:

- **The relief through the rest of the town, drawn with the net** (decided with the author 2026-12-12): outside the harbour slice each remaining district's ridges, gullies and ways drawn again together, the way a hill town grows on its ground (the town in a gully, the lanes along the lines of equal height, the stairs down the fall line, the ridges between the districts); a paper sheet per district before code. Seen from the sea the island's big forms still read much as before.
- **The terrace walls' faces** read as boxes rather than dry stone: a texture of coursed stone, with the look of the art.
- **The cliffs:** the outline of a face on a smooth line instead of the cells; on a picture.
- **The rock and the paths after the whole-map terrain job** (steps 2 to 5, 2026-12-13, 7.13; judged on game shots old against new). Left, each on a picture:
  - the rock after the kit (2026-12-14): a rock has one tone and no occlusion where it meets its neighbours; the stones at the foot of the rock are still icosahedra (`parts/boulders.py`), not shapes of the kit; the courses of the rock feet under the houses (`parts/houses.py`) keep the old bands; the tall walls under the houses of the north lanes and the keeper's path are plain; a dark ribbon of the rock's colour lies beside the olive path where its bank is steep;
  - the rocks are drawn from both sides as every solid of the town; one side would save part of their cost but needs a flag of the town file;
  - the kerb of the hill paths reads as scattered stones but less clean than the walls did; a worn tread and ruts were not built;
  - the ground cover (tufts, low scrub) that the survey found missing everywhere: the author's to decide;
  - seen in the check and not made by the terrain: in the hut's near view the body stands level with the top of the lantern post; in the market (stall_w) rock spikes through the plinth under the lamp and a mound over the stall stair's treads, and the hall view starts with the camera in a plank and the body in the water.

*The gaps beside the harbour's road* (built 2026-12-11, 7.13). Left: the deep drop between the mule road and the back of the west quay house (neither the slot nor a slope looked right to the author: a wall or a foot, on a picture); at the head of the sea stair the warehouse lane crosses while the stair still climbs, so the lane stands up to 0.4 m over the treads beside them (a landing, or the lane at the square's height: a change of the net).

**The buildings of the whole map** (handed over 2026-12-13; each a room of a clue first, judged on game shots): built the office, the net loft, the hall's upper room, the keeper's cottage, the lighthouse, the church with its porch, the bell tower, the crypt and the bell stair's cellar, and the fifteen plain houses in the kit; every building of the plan is now drawn by art or by hand (2026-12-14). Left:

- **The occlusion map at load:** 8192 a side, compressed to BC4 when the game loads it (`render/ModelsMeshes.cpp` CreateArtMap; 43 MB on the GPU, 0.36 s of the Release load with the PNG's reading); a map the tools write compressed would take that time off the load.
- **The bell wheel's result in B:** its candles stand in the nave at a metre with nothing under them, and the art draws the church's candles and door lamp in B before the rope is given: the puzzle's after and the art's B should be one decision (the author's: is the kept church B's state, or the puzzle's reward).
- **Rooms of B lit by the lantern** wash out where they are small (the loft, the cottage): the glow's reach in a room.
- **The lighthouse's stair windows** are drawn on its wall, not cut through it: the 'stair view' looks at glass.
- **Tall things on the square and the summit** (the bell tower, the lighthouse) cannot be framed whole from a body's view near them (the camera's tilt is limited): they are judged from far, and from inside the bell tower's well is near black in B outside the lantern's circle.
- **The plain houses in the narrow lanes** (fill3, the hall lane's, muleroad2, northlow5) have no view from a way that frames them whole (a point 10 m off on a way is under them or behind a mass, `spec.ART houses views` picked by sight line and tilt): their roofs are judged where they are seen, from above on the north lanes. From the street their pitched roofs shrink to an eave line (tall narrow houses, the plan's pitch); a deeper eave would be the art's answer, a lower house the plan's.

**The game:**

- **Play:** how many P stations the slice needs, from an uncoached play.
- **The finale:** the held act, its cost, the ending and the morning walk are not built.
- **Japanese text:** every line has a Japanese draft (`data/text_ja.tsv`); the author still corrects the wording.
- **B from A:** KI-19.
- **The clamber and the tiled roofs:** how the clamber looks and feels; tiled roofs (KI-43).
- **B is thinner than A:** fewer ways and loops of its own.
