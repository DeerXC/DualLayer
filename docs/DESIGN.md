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

Tab switches the whole world. **It works only while the lantern is in the hand or the traveller stands in its circle:** the switch belongs to the lantern. A switch into something solid or into water is refused: the ripple turns back and the flame dips. **It works only with the feet on the ground** (decided 2026-12-06): a switch in a jump would carry the body over a gap of the other moment, and every place that only B reaches would leak to a floor of A within a running jump of it.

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
| Crate, stone block | gripped with E in A by a face and moved by hand any way on the ground, the body keeping its hold and facing (quickest pushed ahead, slower sideways or pulled); it never turns; heavy: it gathers speed, and stays on level ground (a tread or an edge stops it: never up a stair); what B keeps of it (a crate's stone; a box rots) stands wherever A left it, and is not gripped in B; near its goal it settles onto it and the act is done, pulled off it undone; a pull gets it out of any corner (`scene/Shove.h`) |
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
- **Camera (target, decided 2026-12-11):** a flexible, natural camera in the manner of large third-person games: it follows behind the traveller and, where the place asks for it, frames the shot by itself and eases to it: an overlook (7.6), a landmark coming into view, the opening (5.1), so the player feels inside a film without losing the controls.
- **Camera rules (decided with the author 2026-12-11, on mock framings of the pier and the cliff view):** the camera follows the practice of mature third-person and Japanese animated action games, not the painted key frames (those are views, not a follow camera: from a low far eye the figure is a few pixels and every crate hides it). The follow camera is 4.0 m behind, 55 degrees vertical (70 bent the near boats and rocks and made the figure crowd the frame), at about head height looking slightly down, with the head a little below the centre of the frame. Where a wall pulls it in, it rises and widens toward the old 70 degrees so the figure stays whole instead of being cut at the hips. It frames a shot by itself at an overlook (7.6), at the opening (5.1) and when a landmark first comes into view (7.8), not in lanes; it eases in and out over about a second or two, and any turn of the mouse hands the view back at once (walking on is never taken away). **The follow camera as built (2026-12-11, `scene/FollowCamera.h`):** the head sits under the centre because the orbit centre is lifted over it, by the height that puts it 6 % of the frame lower at the camera's distance; a projection with a shifted centre would frame the same, but the one projection is read by every pass and several rebuild their rays from a centred lens. A wall's pull is measured along the player's own view, and it swings the camera up (up to 0.55 rad) and opens the lens toward 70 degrees, eased over about 0.3 s; measured along the swung view, the swing would change the measure that made it. The pitch stays the mouse's (no easing back to the rest pitch, decided by the author); in the narrower lens the first frame shows the lighthouse's shaft under the top edge and not its lamp room (a steeper first pitch, 0.45, brought the tower in but sank the camera behind the deck and hid the figure's legs): the whole tower is for the framed shot of the opening.

The numbers are in `[player]` and `[camera]` of `config/default.ini`.

### 3.8 The lens

Removed 2026-12-08. A circle that showed the other moment without going there would undo the walk back to the lantern (3.1), which is the switch's tension; the lantern's circle already shows A inside B.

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
- **Two or more candidates** compete at each puzzle: a pale raw plank and a black tarred one; a pot in the shade and the sunny step by a door; a shelf above the tide line and the quay below it. The world has already taught the difference (9.3).
- **A wrong choice is a trace, not a fail:** rusted nails and a stain where the raw plank was. The player picks the thing up again in A and tries again.
- **What it gives** is always something of the island: a way to a roof, a clue of a question, a story. Never a counter.
- **The knowledge lock holds:** every slot can be used from the start; only knowing the rule is missing.

### 3.11 People and talk

Decided 2026-12-08. A person speaks when E is pressed at him; there are no choices, E only moves on (1.1).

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
- The dark lighthouse is the one unlit lamp of A.
- The route and every interaction read in moonlight alone (decided with the author 2026-12-11: a ground in a house's shadow in B at L* 22 or more, though the key frame's darks are 15; lowered to about 19 with the value plan of 6.10 step 5, to balance a darker moon; the sky light of B is far stronger than its dark navy would give, a licence like the moon's). **Gold means use.**
- One sky shader: bands of colour; a thin high layer of painted cloud; soft flat banks round the horizon with a billowing top, shaped by noise and lit softly from a bright top to a shaded foot with a rim toward the light (gold in A, silver in B), a far bank pale in the haze and a near one over it (round puffs lit as balls were tried and read as heavy and strange); in B the stars, a rare falling star and the Milky Way, a clumped band with a lane of dust (a small island has no town glow; the moon that would pale it is kept for reading the ground, a licence taken on purpose). Haze tints toward the light.

The colours of the light are the palette of each moment (6.10, `tools/map/island/palette.py`); the strengths are in `[lighting]` of the config.

### 6.4 The same island at two moments

| | A: the evening | B: the present |
|---|---|---|
| Light | low sun, pink-magenta light, violet shade (the key frame, 2026-12-11) | moonlight, silver-blue light, indigo shade |
| Sky | violet overhead, rose-pink at the horizon, gold only at the sun; sunset clouds | deep indigo, stars, tall clouds lit silver from the side |
| Weather | still air, long swell | just after the rain: wet stone mirroring lamps, a calm sea mirroring the sky, a rare light shower |
| Surfaces | dry stone, bunting, stalls | grey wood, rust, roof damage, tide line |
| People | at stalls and doors | a few on the heights, twelve years older |

The storm is foreshadowed in A only by signs a stranger cannot act on: a long swell, birds gone, a dark band on the horizon.

### 6.5 District identity

Each district has its own palette and props: harbour (fishing colours, tarred piles, nets), market (awnings, stalls, brass lamps), lanes (pale lime wash, washing lines), church (warm stone, cypresses), summit (bare rock, pines, the white lighthouse), shore (wet rock, driftwood).

### 6.6 Water

One stylised water for sea and puddles: depth colour, reflection at shallow angles, restrained foam. Warm and clear in A; dark, reflecting sky and lamps in B. The sea is a mirror of the whole sky of the picture, its clouds, banks, stars and Milky Way included. In A a long swell from the open sea runs under a fine chop that breaks the mirror into streaks; in B the sea is calm and keeps only a little chop, enough to draw the lamps out into streaks. Waves too short for the pixels they cover fade out, so the far sea does not flicker. All water mirrors what of the town, the boats and the people is on the screen (screen-space reflections: a ray from each pixel of the water, walked through a copy of the picture and its depth), and falls back to the sky where the ray leaves the screen. Chosen over a second drawing of the scene (too costly) and over a reflection of the sea plane alone (it would not follow waves or water at other heights). The same copy of the depth tells how deep the sea is under each pixel, and the sea breaks into a thin line of foam where it is shallow: at the foot of a wall, on a beach, round a hull (`ShoreFoam`), with nothing drawn for it on the map. The light glitters on the water as a band of sparks over a soft sheen, not a single disc: the sun on the swell of A, the moon on the calm of B, where the moon is lowered for the water alone so its silver path runs to the horizon as in a painted night; the lamps are drawn out into warm streaks, strong in B, faint in A where the sun leads (chosen on a picture, 2026-12-11; `WaterGlow`), narrow and broken by the ripples into bands, dots far away (6.10 step 4). Reflection probes, for what is off the screen, come once the map is frozen.

### 6.7 Character and lantern

**The traveller (decided 2026-12-08; look 2026-12-11).** A youth of about sixteen to twenty, left neither boy nor girl, who was a child on the island on the night of the storm and left after it; the boatman brings them back. This is never told, only worn: a mark of the island on the clothes (its knit pattern, the red band of the lighthouse) and the brass lantern of that evening's fair. The figure is a VRoid character, and its drawing leans toward Japanese animation (2026-12-11): clean shapes, a readable face and hair, the light of the island on it (below). The clothes are still to be designed with the author (14): they keep the legs and arms readable in every act (a push, a carry, a give, a clamber) and the back, which the camera sees all game, worth looking at; muted colours that belong to the island, nothing pure white or black, the lantern always the brightest thing on the figure. The figure reads as gentle and private, never as a villain (no sharp points, no glowing eyes). (The short cloak with a round hood of 2026-12-08 is set aside: VRoid has none, and the figure is a character rather than a hooded silhouette.)

The people of the island are drawn in the same hand: simple forms that read at a distance, one colour to a garment, faces of a few planes, a silhouette that says what each does (the lock keeper's long coat and cap, the fisherman's apron, the child's short cloak).

**The skeleton of the model (decided 2026-12-10).** The traveller is made in VRoid and keeps VRoid's humanoid skeleton and its own skin weights; the cooker reads them as they are (tools/skin/cook.py), and the game skins them on the GPU. It moves in the game (2026-12-10); its clothes and restyle are open (14). What is added in Blender (the lantern, a garment) is bound to the bones of the body it sits on. The people of the island follow once the traveller's pipeline is settled. The cards of about sixteen bones built by script (2026-12-08) were set aside: side by side under the game's light, their faces and hair did not read as people.

**Lit as the island (decided 2026-12-10).** A character takes the painted light of the town: the sun in the same steps, the same sky, lamps, fog and grade, so a person never looks pasted onto the backdrop. What belongs to stone is left out (the wet sheen of rain, the painted blotches); a thin light rim on the side toward the sun keeps the figure apart from the wall behind it, on the head and shoulders too. The face is lit as a ball, so its shadow is one soft shape that moves with the light and never breaks into blotches round the nose. Played with a dressed VRoid figure (2026-12-10), the texture's own colours won over the light (a vivid jacket that stayed the same blue at sunset and under the moon, trousers near black in shade): so a character's colours are muted toward their own grey, letting the light of the moment say the hue; its shade takes the sky's colour whatever the garment, as the town's shadows do, instead of a darker copy of the cloth; the edge between light and shade is a soft band; and a lamp lights a body smoothly, as the painted rings of a pool belong to the ground. Without a dark under its shoes, where the shadow map is too coarse to reach, the figure seemed to float, so a small soft round shadow lies on the ground at its feet (2026-12-10); it takes away light, so the ground under it keeps the sky's colour as every shadow does (6.3). Hair highlights wait until a real character is seen in the game; a character may get a thin outline of its own, tinted with its own colour and thinner on the lit side as in the references, never black, tried on a picture first (6.10: the town has none) ([Architecture](ARCHITECTURE.md), Skinned characters).

**The lantern's light (decided 2026-12-10).** The lantern is the warm heart of every frame, so its light is drawn as light, never as a sticker. Played, the glow round it and round every lamp was a flat disc laid over the picture: it covered the post in front of a lamp and the legs beside the lantern. Now the glow is the light the air scatters toward the eye, summed along each ray only up to the first surface, so what stands in front of a lamp keeps its own colour and the glow has no edge; it has a small bright heart that the bloom spreads (the soft glow of the halo's variants, chosen on a picture). The glass glows brighter than the walls it lights, and the flame breathes slowly and a little: the glass, the light it casts and the glow in the air rise and fall together. In A the lantern should read as a small warm spark; it does not yet (14).

**Motion in layers (decided 2026-12-10).** The base layer is a small set of clips (stand, walk, jog, sprint, jump, fall), retargeted offline to the humanoid bones and cooked with the model; the game samples them and blends them by speed, each pace of the body (3.7) showing its own clip, so the body has the weight and follow-through of real motion, which code alone reaches only after long tuning. Over the base, layers worked out each frame, each a small function that can be read alone: the feet set on the step or slope beneath them (two-bone IK), the head that turns to a person near, the lean into a turn, the hands on a thing carried or pushed, a gesture. Hair and loose cloth are to hang on a few bones of their own that lag and swing (not built: VRoid's spring bones are not read yet). What a clip cannot know (where the stair is, where the handle is) is always a layer, never a second clip. The clips come from Mixamo; its files stay outside the repository.

### 6.8 First playable art pass

One picture at the final look before content grows: the quay in B at the first frame. It fixes the look and is the first page of the portfolio.

### 6.9 One style for the whole island

**One prototype: Portofino, stylised (decided 2026-12-07).** The harbour is built as Portofino's is: a single row of tall narrow houses round the water, unbroken, each a different height and colour, under a green hill with umbrella pines and cypresses, a bell tower over the roofs and a church and a lighthouse on the heights. Procida was the prototype before it; the author found both its photographs and the houses made from them plain and worn, and its flat terraces needed a rule of their own to stay out of reach. Portofino's beauty is mostly painted on flat walls, which suits a town of simple geometry and painted textures (6.12).

**Stylised, not copied.** The real town is the starting point; the game's town is edited from it:

- **Edited:** nothing modern (air conditioners, dishes, cars, plastic chairs, signs); fewer and larger parts than the real thing.
- **Shapes a little exaggerated:** houses a little taller and narrower than real ones, verticals not ruled, corners softened, ridges and eaves that sag a little, as in a picture book.
- **Colour:** washes of ochre, terracotta red, salmon, peach, pale green and cream, one to a house, chosen together for the light of A; painted frames, string courses and corner bands in white or a second colour; green shutters on most houses; colour also in boats and awnings. Every colour is then fitted to the palette of its moment (6.10): it keeps its value and, a little nearer the moment's few hues, its hue, and its chroma is capped, so a green shutter or a red boat still reads as one but agrees with the light; only lamp glass keeps a strong colour, the warm accent. Value before colour: walls lightest, stone and ground in the middle, openings and roofs darkest. A wall is a little darker at its foot than at its top, as in a painted backdrop.
- **Detail where the eye is:** doors, shutters, flower boxes, lamps and awnings at eye level; plainer upward.
- **Life:** geraniums in window boxes, bougainvillea, laundry, striped awnings, nets and boats.
- One stone family (a warm grey), slate and terracotta for the roofs, B derived from A per material.

**Hand-made near town (decided 2026-12-07).** Six passes on the house generator did not make the houses beautiful. The generator stays the blockout, the collision and the far town; the near town is modelled in Blender and cooked into the town file ([Architecture](ARCHITECTURE.md), Hand-made art; how a piece is made: [Build](BUILD.md)). The first slice, the west end of the quay row, was judged in Blender and in the game and rolled out to the whole row, the office, the sea gate and the heap.

References (Wikimedia Commons, studied 2026-12-07; links only, nothing copied into the repository):

| Photograph | What it teaches |
|---|---|
| [Portofino harbour 2016](https://commons.wikimedia.org/wiki/File:Portofino_-_2016-06-02_-_Harbor.jpg) | the row from the water: four to six storeys, about six metres wide, each a colour; windows on a strict grid; the ground floor shops under awnings |
| [Pastel colours in Portofino](https://commons.wikimedia.org/wiki/File:PASTEL_COLORS_IN_PORTOFINO.%D7%A6%D7%91%D7%A2%D7%99_%D7%A4%D7%A1%D7%98%D7%9C_%D7%91%D7%A4%D7%95%D7%A8%D7%98%D7%95%D7%A4%D7%99%D7%A0%D7%95.jpg) | painted frames, corner bands and string courses in a second colour, round arches at the quay, the stone slipway |
| [Portofino 02](https://commons.wikimedia.org/wiki/File:Portofino_02.jpg) | the whole: the row round the water under olives, pines and cypresses; a bell tower over the roofs |
| [Portofino harbor](https://commons.wikimedia.org/wiki/File:Portofino_harbor.jpg) | from above: low-pitched roofs with deep eaves, a few roof terraces; the piazzetta where the row turns |

Under the low warm sun of A every warm wash leans orange, so neighbours are told apart by value as much as by hue. Wear is soft (a damp foot, a stain under each sill), never the bare stone of Procida.

### 6.10 Look development

The target is a dreamy, open feeling, the melancholic beauty (凄美) of Japanese animated films and painted game key art: plain forms that glow in air. **No ink lines on the town (decided 2026-12-10).** In the author's references the scenery has no outline at all; forms part by value, by warm against cool and by the rim of the light behind them, and the far land melts into the haze of the sky's colour. Each moment has one ruling family of hue (A violet, pink and peach; B indigo, cobalt and silver-blue) and a small warm accent where the eye should go, the lamps and the lantern above all. Darks are never black: the deepest shade of B stays a deep blue. Backlight and rims, skies in bands with painted clouds, visible haze and light shafts, wet reflections in B. Over the finished picture: a soft bloom round every bright light, glints and lamp streaks on the water (built 2026-12-10/11), a little softness far away and a fine grain (14). The ink lines of the first look (`[lines]`, found from depth) read as a comic rather than as air, and are off. **Readability is never traded for mood:** the L key shows the same light without the style.

**From the root, not from the grade (decided 2026-12-11).** With all of the above the frames still read as ordinary. Compared with the references: the sky is small and flat, the figure big and central with the camera close, the values flat (no dark foreground against a bright horizon), no layered haze, local colours saturated and unrelated (a red boat, green shutters, orange blocks), lamp reflections soft pools that smear together. Mocks that only graded the frames (desaturated, crushed, split-toned, a pulled-back camera) were rejected: a grade maps each pixel's colour and cannot make unrelated colours agree, so it reads either too vivid or too dark. The look is changed where it is made, in this order, each step judged on a picture first:

1. **A target key frame** of the pier and the cliff view, in A and B, painted or generated: it fixes the palette, the value plan and the light before any code.
2. **Scene colour from a palette of the moment:** the colours of materials and the light are chosen together, few hues to a moment, one warm accent; no saturated local colour pulled down afterwards. Built 2026-12-11 (chosen with the author: one palette a moment, not a district; A taken all the way to the key frame's pink and violet; local colours keep their hue, muted): `tools/map/island/palette.py` holds the light (a key-frame colour over a reference wall, at a brightness of its own) and how a material is fitted (OKLab: value kept, hue pulled toward the moment's hues, chroma capped, darks turned to deep blue-violet, what shines turned to the accent), applied where every colour becomes a material of the town file, so no source of colour is written twice. The grade moves no hue any more.
3. **The sky as the big lit shape** and the main light of the frame: half the frame or more at the views that matter, lit clouds in A, a dense sky in B. Built 2026-12-11 (with the author: values as the key frame, the camera not moved; the moonlit route lifted, 6.3): the shade is lit by the sky's zenith as drawn, times a strength of each moment (`[lighting] sky_light_a`, `sky_light_b`; `render/LightingSettings.h` `SkyLightOf`), so the shade's hue is the sky's and no fill or grade tint gives it one (the white tints went). The zenith and not the horizon, because the key frame's shade is the violet of the upper sky: a quarter of A's pink horizon took that violet away. The sky of B turns to its navy low (`sky_band_b`) and its high clouds take little of the moon (`sky_cloud_light_b`), so they are dark streaks and only the moonlit banks over the sea are a pale band; the horizon of A is the key frame's pink a little darker, so after the grade's contrast it is not white. A wet stone mirrors the sky as drawn, not the lifted sky light.
4. **Small, sharp lamp reflections** on wet stone and water instead of soft pools. Built 2026-12-11 (with the author: pools down to the lamp's foot, images on water and on wet stone, the lantern by the same rule): a lamp's pool of light reaches a part of its range (`[lighting] lamp_pool`), so neighbouring pools no longer run into one band; its glass, halo and images keep the whole range. A lamp's image is narrow and broken by ripples into bands across the view, a few pixels deep far away, so a distant one is a column of dots (`StreakBreak`); on the wet flat stone of B a shorter, fainter image of the same kind (`[lighting] wet_lamps`; A is dry).
5. **The value plan in the light:** a dark foreground against a bright horizon, and layered haze or mist between the planes. Built 2026-12-11 (with the author: the near town of A toward the key frame's darks, a thick haze, by distance and by height): the sun, the moon and the sky light are lower (`[lighting] sun_a`, `sun_b`, `sky_light_a`, `sky_light_b`; a sunny wall of A L* 49, its shade 16, the shaded ground of B 19), and the fog does the rest, as air does: what is near keeps its dark value and what is far takes more of the bright horizon, so the planes part by value without a grade. The fog of distance is about four times thicker (palette `fog`), and the mist low over the harbour is whole up to `[lighting] mist_from` over the sea and gone `mist_depth` above it, so the low town goes pale and the heights stay clear; in B the mist is lit by the moon (`mist_light_b`), a grey-blue and not the dark navy of the horizon. The lantern lights less of what is near it (`[lighting] lantern`): at full strength it made the near stone of the cliff view the brightest thing in the frame (the salmon stone of B, found to be its light).
6. **The camera** that frames the views (3.7). Designed 2026-12-11 on pictures (rules in 3.7). The follow camera is built (2026-12-11, accepted by the author on the pier and the cliff view: 4.0 m, 55 degrees, the head at 56 % from the top, swung up and widened where a wall pulls it in); the framed shots are not built yet.

### 6.11 The weather of B

**After the rain (decided 2026-12-06).** The references wanted a starry night over a mirror sea, and the rain hid both. B now begins just after the rain: the sky has cleared, the stone is still wet and mirrors the lamps, and only a few drops of a passing shower fall (`[rain]`: density 0.15, overcast 0.1). The moon is never hidden long. Rain is sheltered by the moon's shadow map; the lantern's circle is dry. Weather never changes a solid or a rule.

### 6.12 Buildings as volumes

Relief of 8 cm or more is geometry; everything flatter is painted (frames, string courses, corner bands, stains). Hero buildings (harbour office, sea gate, lighthouse) are made by hand; buildings of the questions get one hand-made feature; the rest follow the prototype (6.9):

- A house of the harbour row is 4 to 7 m wide and four to six storeys tall, sharing its side walls with its neighbours; heights and colours change from house to house.
- The ground floor opens in round arches (shops, boat stores) under striped awnings; the floors above have windows on a regular grid, each with green louvred shutters and a painted frame, and a painted band at each floor.
- Roofs are low-pitched, of slate or terracotta, with a deep eave over a painted cornice; a roof terrace or a small loggia on a few. A pitched roof is not walked (3.7).
- Outside stairs climb the walls to the upper floors: a stair belongs to a house or a wall, never stands alone on a slope.
- No ink line (6.10): a volume is told from the one behind it by its value, its colour and the haze between them.

The generator's houses still follow the Procida grammar (`parts/procida.py`, `spec.PROCIDA`, `lots.terraces`, `lots.arches`): they are the blockout of the houses beyond the harbour, and the colliders under the hand-made quay row. The grammar goes as those houses move into `island/solids/` (Architecture, Hand-made art).

## 7. The map

### 7.1 Principles

The island is a place, not a road: streets, stairs, roofs, gardens and shore form a net, and the player goes where curiosity leads.

- **Many ways up,** some open in one moment only, so crossing the moments is part of finding a way.
- **Never lost:** the lighthouse above, the harbour below, the bell tower to the west.
- **The open sea behind:** from the quay and the pier, a turn of the head shows the open sea and the sky. The mole is low (its walk 0.6 m over the quay) and its parapet stands in pieces with the sea between them.
- **No walking without something to see** for more than about 30 m.
- **Small enough to build whole:** about 133 m by 85 m, rising to 37 m.

References for exploration: Kakariko and Hateno (Zelda), Stormveil (Elden Ring), Outer Wilds.

### 7.2 The island and its districts

| District | Height (m) | What is there | Question |
|---|---|---|---|
| Harbour | 1 to 7 | the quay (start), the sea gate and lock keeper's hut, the harbour office, the pier, the boat sheds | Q1 |
| Market | 8 to 13 | the square and stalls, the market hall, the stall stair, olive terraces | Q2 |
| Lanes | 13 to 21 | two north lanes, the fallen house (a way of B only), the well court | Q4 clues |
| Church | 20 to 25 | the square, the church and crypt, the bell tower, the cemetery | Q3, Q4 |
| Summit | 26 to 37 | the lighthouse and the keeper's cottage | finale |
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
- nothing drawn hangs in the air: every piece that is only drawn is within 0.15 m of something else, passes through it, or lies in the water (`island/afloat.py`);
- the route solver walks the geometry with the step, the jump, the clamber and the switch, and fails on any way round an act (`tests/test_route.cpp`).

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
| T2 | the rule (taught) | the office's upper door is on a landing 4.0 m up; in A its hanging stone stair is shut by a gate, in B the stair has fallen and the door stands open. Push the crate of ballast along the quay in A to the front of the landing; in B its box has rotted and its stone is the step from which a jump catches the landing's marked edge (3.7) | the office copy of the crew list (Q1) |
| T3 | the lantern circle | the lost pier end stands in B inside the circle of the lantern set down in A | the carving on the last bollard (Q1) |
| P1 | prepare: what lasts | two planks on the quay in A, one pale, one black; a slot across the roofs of the first two sheds. In A the rack of nets shuts the first roof off; in B the second roof has fallen in (4 m, more than a jump). Carrying one means setting the lantern down. In B only the tarred one still spans the gap | the net loft in B: Mira's letter, never opened (Q1) |
| P2 | prepare: growth | the woman of the quay's pot with an olive seed on a stone step in the shade at the end of her house; another step in the sun by her door. In B, from the sunny step, an old olive: a low limb and a crown (2.4 m), climbed from the quay. One idea only: sun; the sea is P3's | her line in the crown (Q1: the Alba's horn outside the shut gate) and a look over the harbour; an optional kindness, no way depends on it |
| P3 | prepare: the sea | the lock keeper's box of papers on his table in the hut; a high shelf on its north wall (1.4 m over the floor). Both under the roof; in B the storm's line runs round the inner walls 1.0 m over the floor, over the table and under the shelf. On the shelf the box has kept his diary; on the table the sea took it. One idea only: the sea, the roof being the same | the lock keeper's diary (Q1) |
| Q1 | the first question | bring proof to a person (8.2) | the gate, the Alba, the short ending |

Each P station uses a rule the island has already shown: pale stubs and black piles stand all over the quay (what lasts), the tide line is on every wall (the sea), and the woman says her mother's tree grew by a sunny door (growth). Q1 has more clues than it needs (T2, T3, P1, P3 and the people of A), so a player who misses a station still finds the answer.

**The first minute** (10.6): the boatman's line, the first notebook page, the heap that closes the quay, and the lit window of the lock keeper's hut are the four things that say what to do without a marker.

**The lock keeper's hut (made by hand 2026-12-11, `island/solids/hut.py`, `art/harbour/hut.py`):** lime wash on a rubble plinth under a terracotta hip roof, the quay row's family made plainer, so that it reads as a dwelling and not as part of the gate. The window by the door in the east wall faces the pier: it is the lit window of the first minute (the south windows face the gate, away from the first frame). Inside, a room lived in (bed, stove, tide table, rope, oilskin), each thing kept or lost by P3's own line: what hung over it is still there in B, what stood or hung under it is gone or stained, so the room teaches the sea's rule before the box is moved. Outside the line is drawn at the same height as inside (the sea at the harbour mouth stood higher than along the quay).

### 8.2 Q1. Why did the Alba sink?

| | |
|---|---|
| Picture in B | the Alba's mast outside the sea gate, rusted shut |
| Clues | the lock keeper's diary (B, by P3); the office copy of the crew list with Mira's name (B, by T2); 「父さんには内緒 ミラ」 carved on the last bollard (B, by T3); Mira's letter in the net loft, never opened (B, by P1); the lock keeper at his winch: 「上からの命令だ。」 (A) |
| Act in A | take the crew list from the office desk and give it to the lock keeper; he reads 「ミラ……？」 and opens the gate |
| First plan | turn the winch: he stops the traveller |
| B after | the gate rusted open, the Alba at her berth, a lamp in his window |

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

Optional, each in one place: a boat hauled above the tide line, washing taken in under a roof. Made after the four questions. The olive seed became station P2 of the harbour slice (8.1).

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
| Step / clamber | 0.45 m / 2.0 m with a top 0.5 m deep |
| Closed | over 2.6 m or no top, or wider than the furthest jump plus 0.5 m |
| Switch in the air | never required |
| A miss costs | a stair back or a wet step |
| Slopes | streets 24 degrees, ramps 27, stairs 32 |

The body's numbers are in `config/default.ini`; the furthest jump is measured by `tests/test_player.cpp` and held by `tests/reach.h`.

## 12. Order of work

Done: the island on paper with its checks, blocked out whole with every place reached by the solver and the real body; the switch tied to the lantern, big things on slots and the ledger in the game with P1 to P3, the first minute and Japanese text (2026-12-06); the hand-made harbour: the quay row, the office, the sea gate and the heap (2026-12-07), the lock keeper's hut (2026-12-11); crates gripped and moved by hand; Debug and Release builds with MSVC, timed on the tested laptop (2026-12-08); the traveller as a VRoid character skinned on the GPU with clips, states and foot IK, its light and contact shadow; the float picture with one last grade, bloom, lamp halos and glints on the water (2026-12-10/11).

Next (decided 2026-12-11), the look first, then the harbour slice (8.1), each step judged on a picture or played before the next:

1. **The look from the root** (6.10): the key frame, scene colour from a palette, the sky, sharp reflections, the value plan; then the camera that frames the views (3.7).
2. **The people** (6.7, 9): the traveller's clothes and calmer motion; the people of the island modelled and moving, turning, gesturing and speaking in their own voice; the push pose.
3. **Sounds** (10.8): the switch, a refusal, a placed thing, a found clue.
4. **The short ending of Q1**, and the first picture at the final look (6.8) on the quay.

Then a new player plays the slice uncoached, and only then: Q2 (the market by hand), the finale, Q3, the look of the other districts, the films.

| Grade | What is done | Use |
|---|---|---|
| 1 | the harbour slice playable for 10 to 15 minutes with a short ending; the quay in the final look; Japanese lines; a downloadable build; a 90 s video | to hand in |
| 2 | Q2 and the finale | stronger |
| 3 | Q3, the full films, storm variants, favours | if there is time |

## 13. (removed)

The section number is kept so that references to 14 stay right.

## 14. Open

- **Play (decided 2026-12-06).** Played, the island had four faults: no idea what to do on arrival, nothing to do with the hands (about seven acts in the whole island, most finds only looked at), a switch with no tension, and places that feel empty. The answer: the harbour slice first (8.1), preparing the future as the verb between the questions (3.10), and the switch tied to the lantern (3.1). Played 2026-12-06 (step 1, E-43): walking back to the lantern feels like planning, as intended. Still to learn: how many P stations the slice needs.
- **The finale:** the held act, its cost, the ending and the morning walk are not built.
- **The people (6.7, 3.11):** the traveller is built: VRoid on its humanoid skeleton, skinned on the GPU, moved by clips under layers of code (states, foot IK). Open: its clothes, designed with the author, the drawing leaning toward Japanese animation (2026-12-11); calmer motion; hair and cloth on lagging bones. Not built yet: the people still stand still as baked figures with one line each; talk by entries with conditions and a card over the head.
- **Things read as boxes (played 2026-12-06).** A thing was drawn as its box, so the player could not tell a crate from a wall or a mark from a button. Decided: a thing is drawn as its look (parts in the frame of its box, `island/parts/looks.py`) and named over its prompt; the crate, the crew list and the carving were the sample; every thing and big thing now has one, and a mark read on a wall is drawn on the wall in chalk or cut letters. Still to do: the look of the town itself.
- **Character shading (2026-12-10, 6.7):** a face shadow from a painted SDF map instead of the sphere, a hair highlight band, a thin tinted outline of the character's own (inverted hull) or none; each decided on a picture, now that a VRoid character stands in the game, together with its clothes.
- **The glow over the picture (2026-12-10, 6.10):** a soft bloom round bright lights, glints and a light flare on the water, a little softness far away, a fine grain; each tried on a picture and measured on the tested laptop. Decided first: the picture is kept in floats and graded in one last pass, so a lamp stays brighter than a pale wall until the end (in eight bits both were near 1); the halos then keep their hue instead of clipping toward yellow-white. The bloom is built (the medium of three variants, chosen on a picture), and the halos of the lamps are the glow of the air up to the first surface (6.7); the glints and lamp streaks on the water are built (6.6), the bloom makes their flare; far softness and grain are still to come, after the look from the root (6.10). Open: the stars and the Milky Way are not dimmed near the moon, so the sky of B has three bright things at once; how moon, stars and the Milky Way share the night is to be tried on a picture. The ink-line pass is off (`[lines] amount = 0`); its code goes once the look without it is settled.
- **Japanese text:** every line has a Japanese draft (`data/text_ja.tsv`); the author still corrects the wording.
- **B from A:** B is still written by hand in the town file instead of computed by the ledger (KI-19).
- **The clamber and the tiled roofs:** how the clamber looks and feels; tiled roofs can still be stood on (KI-43).
- **The switch effect:** played, the ripple feels abrupt and ordinary; it is the one effect seen a hundred times, so it should be the most striking. Ideas: a sphere that grows in the world from the lantern (by depth, not a flat ring on the screen), the twelve years seen at its front (timber greying, plants growing), a flare of the flame, a short sound. The sweep of the ending (5.4) is the same effect at a larger scale.
- **The lantern in A (2026-12-10, 6.7):** at sunset the lantern does not yet read as the small warm spark the author asked for; a brighter glass and a stronger halo in A changed nothing visible at the stair. To try: a larger heart in A only, or a warm rim it casts on the hand and the sleeve.
- **The look from the root (2026-12-11, 6.10):** the steps of 6.10 in order, from the target key frame; steps 1 to 5 are done. Left for the steps after them: at the cliff view the bottom of the frame is the low town pale in the mist, where the key frame has near dark rock (the follow camera does not copy the key frames, 3.7; a framed shot of that overlook may); the windows of B get no warm glow (decided by the author 2026-12-11); the figure's bright blue is the brightest mass near the eye (its clothes, under "The people"); the Milky Way is the palest thing in the sky of B at the pier (how it shares the night with the moon is the open point under "The glow over the picture"); at the cliff view of A the sun in the frame keeps the horizon at L* 82, above the key frame's value. Also: the cost of each effect on the tested laptop.
- **The camera (2026-12-11, 3.7):** the rules are decided (3.7); the follow camera is built (3.7); to build: the framed shots with their ease and hand-back, after the map is finished (decided by the author 2026-12-11: the places that get a shot depend on it). Open: which overlooks and landmarks get a shot, chosen place by place on a picture.
- **B is thinner than A:** fewer ways and loops of its own.
