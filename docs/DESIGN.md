# Design

The target design of DualLayer: what the game is and why it is built this way. The code as built is in [Architecture](ARCHITECTURE.md), the build and the checks by eye in [Build](BUILD.md), the rules of the code in [Conventions](CONVENTIONS.md), and what is done and what is open in the [Changelog](../CHANGELOG.md). This document says only what the design is now.

The numbers of the sections on the mechanics (3), the look (6) and guidance (10) are quoted by the code and keep their meaning.

## 0. How the work is done

This section binds every piece of work on the project. Work that does not follow it is not merged.

**Where to start.** Read in this order: this section; the decisions (13); the island (7); the four questions (8); the open items (14); the newest entry of the [Changelog](../CHANGELOG.md). What these say is the design; nothing else is (no chat, note or memory of an earlier discussion).

**Frozen.** These are frozen: the one rule and the causal rule (2, 3.3), the knowledge lock (3.4), the story (1.1), the shape of the island and its districts (7.2), the four questions and the finale (5, 8) and the direction of the look (6.10). A frozen item changes only like this:

- a written proposal: what changes, why, and every section, place, question and test it touches;
- the author's approval, before any code or data is changed;
- the change, then the gates below;
- the decision recorded in 13 and the change in the Changelog.

Nothing frozen is changed in passing, and no idea is built to see whether it is liked: a picture or a paper check answers that first.

**Gates.** A change of the map, the questions or the code is pushed only when it has passed every gate, in order:

| Gate | Who | Passes when |
|---|---|---|
| Paper | the maker | the checks of the plan pass (7.10); a change of the plan is drawn and the author has seen the picture |
| Code | the maker | the full map check and the logic tests pass on the machine that pushes; no walked count goes down |
| Game | the author | the part is walked in the game with the real body, in A and in B, and a screenshot pair is kept |
| Push | the author | the three gates above passed; the commit follows the Git standard of the project |

A report of a gate says which commands were run, where, and their result; "should pass" is not a result. A picture made outside the game (a study, a plan) is evidence for the paper gate only; it never stands in for the game gate.

**Data, not code.** The numbers of the map (places, heights, ways, clues, acts, rewards) live in the data of the plan, never as literals in the generator ([Conventions](CONVENTIONS.md), map numbers). A scheme that is replaced is removed with its code, data, checks and words; nothing of it is kept "in case".

**The whole island first, then one question at a time.** The island is blocked out whole and coarse before anything is deepened (12): the ground, the net of ways, the shells of the houses, every place reached by the route solver and then by the body. The questions are then made one at a time, each accepted before the next starts, and the look comes last, except the first picture, which fixes it (6.8). The world never has a part that is drawn and not built (principle 3, 7.9).

**Pictures.** A concept painting shows only what the plan builds. One that shows more is marked "mood only", and nothing in it beyond the plan is copied into the plan.

**One fact in one place.** A number or rule is written once and referred to elsewhere: the feel of the body lives in `config/default.ini` and [Conventions](CONVENTIONS.md); this document gives the design reason and the limits (11).

## 1. The game

DualLayer is a third-person 3D exploration puzzle without combat, set on one small harbour island at two moments:

- **A, the past:** the last evening of the autumn fair, the evening before a great storm. The sun low in the west, a sky in bands of gold, rose and violet, lamps and strings of fair lights coming on, a calm sea with a long swell under it, and the people of the island about their business. The lantern holds this evening still, so it has no clock.
- **B, the present:** the same island twelve years after the storm. A night of passing showers under a deep blue sky and a bright moon: the rain thickens and thins, and between the showers the stars come out and the wet island holds their light. Ruins, gardens gone wild, and a few lit windows of the people who stayed. The game starts here, on the quay.

The traveller carries a lantern. **Tab** moves the whole world between the two moments. What is done in the past is what twelve years make of it in the present, and never the other way.

**The game in one line: the present knows what happened; the past can still be changed.** B holds the answers (a diary, a carving, a wreck, a rotted stub). A is where something can still be done. The player explores the present, understands the evening, and acts in the past. Nothing is locked by a key: every act can be done from the start by a player who knows what to do (3.4).

**The goal is in sight from the first frame:** at the top of the island the lighthouse is dark, in B and in A. Every other lamp of the evening is lit, and across the bay the lighthouse of the mainland turns. Why was this one dark on the night of the storm?

**The island is the game.** It is small and every part of it can be reached: the quay and the rooftops, the lanes and the gardens, the shore, the caves and the cliffs (7). Exploring is rewarded with views, stories, ways and clues (7.7), so the player goes everywhere because it is worth going, not because a route leads there.

### 1.1 The story

The story is told by the island, by objects and by short lines of its people, in Japanese and without exposition. A short opening and a short ending frame it (5). Every obstacle, person and object has a reason an ordinary person would accept (principle 11). Only the lantern is not ordinary. There is no villain: the storm is weather, and what failed was an evening of small, ordinary troubles.

**The island.** A rocky island in a bay. The harbour is on the sheltered south side, the market above it on the sunny south-east slope, the lanes of houses on the shaded north side, the church and its bell tower on the western headland facing the sunset, and the lighthouse on the crag at the top. The mainland lies across the bay, with a lighthouse of its own; the old causeway was cut by the storm and nothing of it is left, so the island is reached by boat.

**The night.** A great storm came out of the sea after nightfall. Four ordinary things went wrong, and each is one question of the game (8):

| Question | What went wrong | Why, in ordinary terms |
|---|---|---|
| Q1. Why did the Alba sink? | The fishing boat Alba came home in the dark and found the sea gate of the harbour shut. | The inner harbour was full of the fair's boats, and the harbourmaster had ordered the gate shut after dark. The lock keeper obeyed; he did not know his daughter Mira had signed on to the Alba that morning. |
| Q2. Why could nobody get up? | The stall stair from the market to the lanes was buried. | A cracked stone lintel over the stair had been propped with timber for the fair, to be mended after it. In the storm the prop gave way. |
| Q3. Why was the bell silent? | The church bell, the island's storm warning, was not rung. | Its rope had been lent to the fair to hang the bunting across the church square. The fair was ending and the rope was to go back in the morning. |
| Q4. Why was the lighthouse dark? | The keeper was not at his lamp. | His child had gone to the fair and not come home. The child was hiding, afraid of the dark, in the crawl space under the bell stair; the keeper went down to search and left the lamp unlit. |

People fled uphill as best they could. The Alba and most of the harbour were lost; most people left the island. Twelve years on a few households live on the heights. No death is shown; what was lost is a boat, a harbour and a way of life.

**The lantern, the one impossible thing.** An old harbour lantern whose flame was lit on that last evening and has kept it ever since. While the lantern is the traveller's, carried or set down by the traveller, the traveller can step into the evening and out again (3.1). Given away, it is no longer the traveller's, and the switch ends (5.3). B at the start is the present in which nothing was done; after an act, B is the present that follows from it. How the lantern came to the traveller is not told.

**The people of A.** Each stands where a person would stand at the end of a fair day: at a stall, a door, a post. The player never chases anyone. Each has one or two short lines and reacts to one thing that can be given (3.6). In B a few of them, twelve years older, live where they can, and their homes tell what became of them (9).

**Why the people listen.** The traveller never argues and has no dialogue choices. A person of the evening changes his mind only when he is given proof that he can check with his own eyes in A: the crew list from his own office, his own rope. The present tells the player what the proof is and where it lies; the act is to bring it to the right person.

**The ending.** The child is found and given the lantern; the keeper's lamp is lit; the storm comes, and the island keeps what the player's acts let it keep (5).

## 2. Principles

Every change is judged against these. A change that breaks one is not made.

1. **One rule.** Everything comes from the two moments: the switch, the lantern and the causal rule are three sides of it, and the only thing that happens between the moments is twelve years (3.9).
2. **Knowledge is the only key.** Every act can be done from the start; what is missing is understanding (3.4).
3. **What is seen can be reached.** Every surface that reads as walkable is reached by some way in some moment; what cannot be reached reads so at a glance (a sheer cliff, open water, a tiled roof, a wall over head height without a top) (7.1). The other half holds too: nothing is drawn that is not built. Beyond the net there is only the sky, the sea and the mainland across it (7.9); a door that is not entered is a flat panel in the wall, and one that is entered has a step and is open or lit.
4. **Exploring pays.** Every corner gives something: a view, a story, a way or a clue (7.7). Nothing is a collectible to count.
5. **Hard in the head, not in the hands.** No precise timing anywhere (limits in 11).
6. **Few acts per question.** One act in A, one or two switches; the rest is exploring and reading.
7. **Seen before reached.** The picture of each question is seen from afar before its answer is found.
8. **Free order.** The four questions are answered in any order. None needs another, and no act sends the player across the island to fetch a thing.
9. **Clues are a net, not a chain.** Every answer can be found in at least two places, so a missed clue never stops the game.
10. **Nothing that looks like a bug.** The body is never pushed out of a wall; a switch or pick-up into something solid is refused instead.
11. **Ordinary reasons.** Everything except the lantern has a reason an ordinary person would accept, and twelve years do only what twelve years really do.
12. **Two states of one island.** Light and colour tell the moments apart at a glance; damage, materials and signs of use keep the difference readable without colour (6).
13. **Nothing is lost by trying.** A person offered the wrong thing refuses it with a gesture; no act can make a question unanswerable. A wrong try with a thing is not wasted: B shows what twelve years made of it, so the failure teaches the rule (3.9). Acts are not undone: none of them is wrong to have done.
14. **The island is the record.** No counter, list or score: what was changed is seen in B, and what was found is written in the notebook.
15. **Explained in person.** The core is hand-written C++ small enough to explain line by line. The ledger of twelve years is a table and one function.
16. **A person tells his trouble, never the remedy.** He says what is wrong in the words an ordinary person would use; what to do about it is for the player to see. Help never points at an act either (10.3).
17. **No two questions are answered the same way.** The four acts differ in kind (8.0), so that the player thinks again at every question and cannot answer by habit.

## 3. Mechanics

### 3.1 The switch

Tab moves the whole world between A and B; both moments are complete and walked whole. The switch works while the lantern is the traveller's: in the hand or set down (3.2). A switch into anything solid, or into water, is refused: the ripple opens and turns back, the lantern's flame dips and a short sound is played. A jump may start in one moment and land in the other (the switch in the air). Holding Tab on the ground shows the other moment in a circle in the middle of the view without going there (3.8).

### 3.2 The lantern

The switch moves the player between the moments; the lantern keeps a piece of one moment in the other, and lights the dark.

- **Carried,** it lights a few metres round the traveller in both moments; set down, it lights its circle. Dark places of A and B (a cave, a crypt, a cellar) are explored by its light and hold optional stories (7.7).
- **Set down in A,** a circle round it stays A in both moments: in B the world is the ruin except the circle, where a floor, a stair or a wall of A still stands. Inside the circle the ledger of 3.9 has not run. The circle is a sphere of 3.5 m radius, dry and warm in the rain of B, and shown in A as a thin warm ring on the ground.
- **It is set down only in A.** In B there is nothing to hold, so E does not offer it.
- **Picked up** in A, or in B from inside its circle; the circle ends. A pick-up that would leave the body inside something solid or on nothing is refused, like a switch.
- **Given** (the finale, 5.2): it is no longer the traveller's, and there is no more switch.

E sets the lantern down, takes it up, or acts on what is in reach; the prompt names the one thing E does now (10.3). There is one lantern, with no upgrades.

### 3.3 The causal rule

**What is done in A is what twelve years make of it in B. Nothing done in B changes A.**

| Done in A | In B |
|---|---|
| a gate opened | it stands open, the iron rusted as it was left |
| a stone pushed under a lintel | the lintel stands; a timber prop would have rotted and let it fall |
| a seed planted in soil in the sun | a tree |
| a crate of ballast pushed down the slip | its box has rotted and the stone lies where it stopped |
| a thing given to a person | what the person did with it, twelve years on |

- **Local and readable:** a cause and its trace are in the same place or in sight of each other.
- **A person is a thing of A.** What is given to him changes what he does in A; in B the result shows. Nothing said or done in B reaches A.
- **The body and what it carries** switch freely in both directions; the rule is about the world.

### 3.4 The knowledge lock

The island is locked by what the player knows, never by a key or an item.

- **Everything can be reached from the start,** in one moment or the other, with no question answered (7.10). The questions open more ways (shortcuts), never the only way. The one exception is what a question makes: the Alba at her berth exists only after Q1, and her deck holds only a reward.
- **The loop:** find a result with no cause in B; learn where and how the cause lies in A; act in A; switch and see B change. The "of course!" is always the same sentence: that is why it looks like this now.
- **An act needs knowledge, not luck.** The proof is an ordinary object among many, the person who needs it says nothing about it, the place is not marked. Anything given to the wrong person is refused at no cost, so trying is safe but slow.
- **Free order, no dependency.** No question needs another. A question may give a clue to another (a reward), but every question has at least two clues that need nothing solved.

### 3.5 Traces

A trace is a result seen in B: a gate rusted open, a boat at her berth, a lintel that stands, a rope on a bell, a lit window. A faint glow in the colour of the lantern marks one only when it would otherwise be missed (never gold: gold means use). From the lighthouse gallery the whole island is seen, so every change the player made is seen together.

### 3.6 Objects

Each object answers one question: what happens to it when the moment changes?

| Object | Rule |
|---|---|
| Wall or floor of one moment | exists in A (made by people: timber, scaffold, a plank between roofs) or in B (left by the ruin: fallen masonry, a fallen tree) |
| Ballast crate, stone block | pushed in A along the ground; a crate's box rots and its stone stays; a block stays |
| Timber | raw (pale) rots in the open; tarred (black) or sheltered lasts |
| Rope, canvas, paper | rot in the open, keep under a roof; tarred rope lasts |
| Wheel, lever, gate, winch | works in A; in B stuck as A left it |
| Seed | planted in A at soil in the sun; a tree in B |
| Person | a thing of A; takes the one thing his trouble asks for and refuses the rest |
| Mark (a carving, a sign, a tally, a diary, a chalk drawing) | read, never changed; exists in B, sometimes also in A |
| Held thing | one small thing in the free hand (a paper, a coil of rope, a seed bag) |
| Lens | a tool of the player: it shows the other moment (3.8) and moves nothing |

Not used: free physics, throwing, timers, combat, dialogue choices, an inventory beyond the lantern and one held thing.

### 3.7 Player and camera

A third-person follow camera; the art of the character is in 6.7, the numbers in `[player]` and `[camera]` of the config.

- **Movement with weight.** A walk, a sprint without stamina and nothing that needs it; the body leans into a start, back into a stop and into a turn at speed.
- **One jump, one height.** Letting the key go changes nothing; no hinge, no float. Coyote time and a jump buffer forgive the edge.
- **The clamber.** Walking or running into a ledge whose top is up to 2.0 m over the ground the body last stood on, the traveller pulls up onto it (about 0.6 s, no key, no stamina). A jump adds nothing to it, so a ledge that closes a way is closed whether the player jumps or not. It is what makes the island open: a garden wall, a quay edge, a low roof, a terrace, a stack of crates. It is not done from water or from a ledge too narrow to stand on (under 0.5 m), and Tab waits until it ends. There is no wall climbing.
- **Drops.** Any drop is landed; a high one dips the camera and costs a moment. A drop is a one-way way, and the map counts it as one (7.10).
- **Roofs.** A flat roof, a terrace or a plank is walked. A tiled roof is never stood on at any pitch: the body slides off its eaves. So the roofs that are a way are the flat ones, and a tiled roof reads at a glance as no way (principle 3).
- **Stairs are walked up without a jump** (a step of up to 0.45 m), and the view eases over them so a stair reads as a ramp.
- **Camera:** 3.8 m behind, pulled in when blocked; it lags a jump a little and follows stairs and the clamber closely.

### 3.8 The lens

Holding Tab looks into the other moment without going there: on the ground a hold of 0.2 s opens a circle in the middle of the view in which the other moment is drawn; a tap switches at the release; in the air Tab switches at once. It shows a place, never an answer, and is made from the two pictures the ripple already draws.

### 3.9 What twelve years do

**B is a function of A:** every time the moment changes, B is computed from the state of A by the rules below, and no history is kept. The rules are the same everywhere and each is something that really happens, so a player who knows how the world works can predict the present and one who does not can read it.

| Rule | In A | In B, twelve years on |
|---|---|---|
| Growth | a seed planted in soil that has sun | a tree of the seed's kind |
| Rot | raw timber, raw rope, canvas, paper or produce in the open | gone: a stain, a stub, a line of rusted nails; produce leaves nothing |
| Keeping | the same under a roof, or tarred | still there, grey, sound enough to hold |
| Rust | an iron mechanism: gate, winch, lever | stuck as A left it |
| Prop | a stone held up by timber | the timber has rotted and the stone has fallen; a stone held up by stone stands |
| Silt | water held or let run | a bank of silt behind a dam; a dry bed where it ran |
| Sea | anything below the line the storm's sea reached | salted ground; nothing grew; light things carried off |
| Keeper of things | a small thing given to a person | what the person did with it, at his place |

There is no other rule. The table is data (`scene/Ledger.h`): a row says that this stuff, at a place with these facts, becomes this, and the first matching row decides. The facts of a place are five, set by the map and never worked out by the game: soil, sun, a roof, a wall at the foot and the sea. Every combination is tested. A rule that no question uses is still the world's rule.

**What a wrong try leaves.** The ledger runs on whatever the player did, right or wrong. A crate of apples pushed under a cracked lintel is in B the rotted slats of the crate with their rusted nails and a dark stain on the ground, and the lintel has fallen all the same. The player reads the rule from the failure (principle 13), and it costs nothing; no new content is made for it, because the rows of the ledger already say what rot leaves.

**What the ledger is not.** It is not a simulation: no timer and no growth to watch. The one time it is seen running is the ending (5.4).

## 4. Progress and the notebook

- **Four questions and a finale.** The questions of 1.1 are answered in any order (8). The finale (5.2) can be done at any time by a player who knows where the child is; what it leaves behind depends on the questions answered.
- **The notebook** (手帳) writes itself, in the traveller's hand, in Japanese. It has three kinds of page:
  - **Questions:** each appears as a small drawing and one line when its picture is first seen in B (the dark lighthouse is the first). Under it the notebook keeps what the player has found, as short observations, never as an answer or an instruction.
  - **People:** a page for each person of the island, filled by the stories found in A and B (9.2).
  - **Sketches:** the view drawn at each overlook the traveller has sat at (7.6).
- **A question that has an unread clue in a district the player has visited carries a small mark:** there is more to find here. The notebook is a page of the map (10.4), opened with the same key.
- **No counter.** No percentage, no list of tasks, no score. B, the notebook and the view from the lighthouse are the record.
- **Rest and recovery.** Sitting at an overlook saves the game, and the game also saves when a question gains a line. There is no fall damage. Water or R returns the body to the last place it stood still on, standing in both moments.

## 5. The opening and the ending

The game is framed by two short films, staged in the engine with the light of the game (6), each skippable by a long press. They give the background a player needs to care, in pictures and a few lines, and are built after the map and the play (12).

### 5.1 The opening

About 15 s, four shots; nothing is explained that the island explains later. Skippable by a long press.

1. **Black, the sound of a long swell** (3 s). One line: 「十二年前、祭りの最後の夜に、嵐が来た。」
2. **The evening, as a memory** (6 s): one slow shot in the light of A, down from the bunting of the church square over the market to the harbour, where the Alba is leaving into the sunset; the keeper's child runs past the camera with a small paper lantern; it ends on the dark lighthouse against the gold sky, and goes white.
3. **The present** (4 s): B, rain easing under the moon. A small boat comes in from the lit lighthouse of the mainland and touches the quay; the traveller steps off; the boatman says 「あの島の灯台は、あれからずっと消えたままだ。」 and turns back.
4. **The first frame** (2 s): the camera rises past the traveller to the dark lighthouse and settles behind the traveller; control is given (10.6).

The storm itself is not shown here; it is seen once, in the ending (5.4). The opening is short on purpose: the game is the island, and the player is on it within 15 s.

### 5.2 The finale: the act

In A the child (about eight) is in the crawl space under the bell stair (C4), behind the fair's crates: not seen, not heard, and not reachable by the body. The child's own paper lantern has gone out; it lies beside the crates.

- **Setting the lantern down at the crates** is the clue of 8.5, not the act: the circle holds the floor of the crawl space in B, and in A a small hand shows between the crates and draws back. The child has seen the light.
- **The act: give the light.** With the lantern in hand, facing the crates, E is held for two seconds (灯を渡す). The child comes to the edge of the crates and takes it. It is never done by accident; the game saves just before it.

Nothing else draws the child out: there are no calls, the paper lantern given to the keeper is taken with a nod and changes nothing, and the lantern set down anywhere else is not seen from the crawl space.

### 5.3 The cost

From the gift on, the lantern is no longer the traveller's: Tab does nothing and the circle is gone. The held prompt says this once, before the gift. It is the one act that cannot be undone and the one cost of the game, paid by the one thing the player has carried since the first frame. After the ending the save before the gift can be loaded, so a player who gave the light early can go back and answer more questions.

### 5.4 The ending

About 90 s, staged.

- **The light goes up.** The child runs home up the lighthouse road with the lantern. The keeper, searching in the market, sees the small light climbing the island and follows it. The great lamp is lit: its beam sweeps the bay for the first time.
- **The storm.** Seen once from the lighthouse gallery: the swell, the wind, the rain, the sea up to the tide line that B shows on the walls. What happens depends only on the questions answered (Q4 is always answered by the finale):

| Answered | What the storm scene shows |
|---|---|
| Q1 | the Alba steers by the lighthouse and passes the open sea gate into the harbour |
| Q3 | the bell rings; lanterns move up the island |
| Q2 | the stall stair stands and the people climb it from the market |
| none | the lighthouse alone shines over a dark island |

- **The sweep.** The ripple of the switch leaves the lighthouse as a slow ring across the island, and the ledger is seen running at its front: inside, twelve years on; outside, the evening.
- **The morning.** Control returns on the quay at sunrise, in the present that follows from what was done. The showers have passed for good; the wet island shines in the low sun.

### 5.5 The morning walk

The player may walk the whole present for as long as wished. Each person whose evening was changed stands at his place twelve years older and says one short line in Japanese that recalls the stranger of the fair without explaining it; the people pages of the notebook gain their last line. At the top the keeper's child, now grown and the keeper of the light, stands at the lighthouse door. The last line of the game is the child's. The credits roll over the island seen from the sea, as in the opening, now lit.

## 6. Art direction

### 6.1 Style and scope

**Simple forms, rich light.** A stylised island: irregular rock, terraces, walls, rooflines, gardens, the bell tower and the lighthouse, in low- to mid-poly geometry with clear silhouettes. The atmosphere is carried by light, sky, air and water more than by detail (6.3, 6.10). Geometry is added where it changes the outline, explains function or helps navigation.

### 6.2 Materials and surface detail

Stone in broad uneven courses; wood with grain along the plank (raw timber pale, tarred timber black in both moments, 3.9); plaster with broad variation; terracotta tile in related variants; brass, iron and verdigris only for functional details. Lamp glass is the one clear material, and a lit lamp is the warmest thing in any view. In B every surface that the rain wets darkens and takes a sheen (6.11).

### 6.3 Light, sky and distance

One sun or moon with sky and ground fill, plus the lamps of the island. The numbers are in `[lighting]` of the config.

- **The sun and the moon cast shadows; lamps do not.** A shadow is never black: it takes the colour of the sky (lavender in A, indigo in B). The shadow box follows the camera on the texel grid, so shadows never crawl.
- **Every lit lamp is a light**, and flickers a little. Strings of fair lights cross the streets of A.
- **The dark lighthouse is the one unlit lamp of A,** and its silhouette is held against the brightest part of the sky in both moments.
- **No lamp is needed to read the route.** The route and every interaction read in moonlight alone; gold means use.
- **The sky is a painting that moves** (6.10): a gradient in bands, the sun or the moon with a halo, layered clouds lit from the side of the light, stars in B. It is drawn by one sky shader; no skybox texture.
- **Distance:** aerial perspective tinted toward the light (warm toward the sun, cool away from it), so depth reads as layers of colour. The far shore and the sea beyond the bay are drawn on the sky, not modelled (7.9).

### 6.4 The same island at two moments

| | A: the evening | B: the present | B: changed by the player |
|---|---|---|---|
| Light | a low sun in the west, peach light, lavender shade, golden haze | moonlight, silver-blue light, indigo shade, low mist after the rain | the moon, with warm windows |
| Sky | bands of gold, rose and violet; clouds lit at their edges | deep ultramarine; showers moving across; between them stars and moonlit clouds | the same |
| Weather | still air, a calm sea with a long swell | showers that come and go; wet stone that mirrors the sky and the lamps | the same |
| Built surfaces | dry stone, whole doors and roofs, bunting, stalls | damp bases, grey wood, rust, selective roof damage | old stone with new timber and lime wash |
| People, boats | at stalls, doors and posts; boats moored | a few on the heights; the wreck of the Alba | the same people twelve years older; the Alba at her berth |
| Marks of the storm | none | a tide line and salt on the walls | the line stays |

Enough geometry is shared to recognise the same place at once, and in greyscale the moment must still read through silhouette, value, damage or signs of use.

**The signs of the storm in A.** A long swell under a clear sky, birds gone from the roofs, flags stiffening near the water, a dark band of cloud on the eastern horizon. None is a warning a stranger could act on.

### 6.5 District identity

Each district (7.2) has a language that houses, ground and planting follow: the harbour in fishermen's colours, tarred piles and nets; the market in mustard and red awnings, timber stalls and brass lamps; the lanes in pale lime wash and washing lines, cool and narrow; the church headland in one warm stone and cypresses; the summit in bare rock, wild grass, pines and the white of the lighthouse; the shore in wet rock, tide pools and driftwood. Growth follows moisture, soil and shelter. Nothing that looks usable leads nowhere.

### 6.6 Water

One stylised language for sea, harbour, pools and puddles: scrolling normals, stronger reflection at shallow angles, colour by depth, restrained foam. A is warmer and clearer, with a path of sunlight on the sea toward the sun. B is deeper and cooler; its wet ground and puddles reflect the sky, the moon and the lamps (6.11), and a sparkle of light catches the crests.

### 6.7 Character and lantern

The traveller is a slim hooded figure in a knee-long blue-grey cloak with an amber-ochre lining, a satchel and a strap, a lantern in the right hand, the same in both moments; the face is a dark void. The mesh is built on the CPU each frame from a pose, with no cloth solver and no clips. The lantern is the strongest warm accent, so nothing else on the figure is amber. The cloak and the hood take a rim of the light behind them (6.10). Set down, the lantern hangs from a small iron post with its glass at the centre of the circle. The child of the finale carries a small paper lantern of the same shape.

### 6.8 First playable art pass

Before the content grows (12), one picture is made to the final look: the quay in B at the first frame, with the heap, the mast of the Alba, the harbour office, the sea gate and the dark lighthouse above, in the light and air of 6.10. It fixes the look of the whole island, and it is the first page of the portfolio. Paired A/B views from the same camera, in colour and greyscale. The pass is then extended to the rest of the harbour after the harbour is accepted in play.

### 6.9 One style for the whole island

References for the island: Procida (a quay of tall lime-washed houses in many colours), Manarola (houses stepping down a spur to the water), Mont-Saint-Michel (one rock, one summit, houses on the sheltered side), Dubrovnik (one limestone, one tile family of several ages), and Kiki's Delivery Service.

- **One stone** family in hue, differing in value; **lime wash in eight earth pigments,** one colour per house and never the neighbour's; **one tile in four ages.**
- **Accents on purpose:** shutters, awnings, balcony flowers; gold stays the one colour that means use.
- **Value before colour:** in greyscale the roof is darker than the wall and the street darker than the lightest wall.
- **B is derived from A, not chosen,** per material class; the lamps stay amber as the one warm thing.
- **Three tiers of detail:** silhouette from 50 m, the rhythm of a facade at 10 to 30 m, sills and lamps under 5 m; tier 3 is spent on the hero buildings and the places of the questions.

### 6.10 Look development: dreamy light, painted world

The target is the light of Japanese animated films and the key art of story games: a world that is plain in form and glows. The author's reference stills (kept outside the repository) share these qualities, and the look is judged against them:

- **Backlight first.** The most beautiful views look toward the light: the low sun of A, the moon and the lamps of B. Figures and roofs against the light take a thin bright rim; the side toward the camera stays soft and coloured, never black.
- **Skies with depth.** A gradient in three or four bands (in A: gold at the horizon, rose, violet, a clear blue above; in B: a pale band at the horizon, ultramarine above), layered clouds with bright lit edges and darker bellies, in B stars and now and then a falling star.
- **Air that is seen.** Haze in layers tinted toward the light, light shafts through gaps (between houses, through clouds, from the lantern in a cave), mist on water and in B after the rain.
- **Glow.** Bright things bloom softly: the sun, the moon, lamps, the sea's path of light, wet highlights. A few drifting motes catch the light in A; in B small droplets glint.
- **Reflections.** In B the wet ground and still water mirror the sky and the lamps, with sparkles: the island at night looks like it stands in the sky.
- **Colour split.** Warm against cool in every view: in A the lit face peach-orange and the shade lavender; in B the lit face silver-blue, the shade indigo, and the only warm is lamps and windows.
- **Painted surfaces, crisp shapes.** Soft hand-painted surfaces, a light grain over the picture, and an ink line only on silhouettes against the sky and on the edges of walkable ground.
- **Readability is not traded for mood.** The glow, the haze and the grain never hide an edge, a way or a thing to use; a plain view (L) shows the same light without the style.

The pieces, all in the renderer of the game: an HDR picture with soft bloom; a tonemap and one colour grade per moment; the sky shader of 6.3; height fog with in-scatter toward the sun or moon; screen-space light shafts; a rim term in the lighting; reflections on wet ground and still water; a few particles; grain. Each has a quality level, so the game runs on the tested laptop of the [Readme](../README.md) as well as on a desktop.

A study passes when a paired A/B view of the harbour stands beside the references in composition, colour and light, and at 100 % in readability. Concept paintings of the island are made for the first art pass (6.8); a painting shows only what the plan builds, and one that shows more is marked mood only (0); the paintings of earlier maps are not references for the island.

**The traveller's cloak does not change with the layer;** the ripple lifts the hem like a gust as its front crosses the body.

**The kit.** A house is made of parts (roof, balcony, awning, shutters, pots, lamp, heaps), and the part is the unit B changes. The parts follow the heights of 7.4: a top between 0.45 m and 2.0 m is climbed, so it is placed only where it may be; no part has a top between 2.0 m and 2.6 m; awnings are cloth and slope, and are not stood on.

### 6.11 The weather of B

The two moments are told apart by more than hue: A is the held evening, warm and still; B is the present and it moves. B is a night of passing showers under a broken sky: the rain thickens and thins over a minute or two while clouds drift past the moon, which is never hidden long, so the light that reads the island does not change; between showers the stars come out over a wet island. Drops live in the world and are drawn in the ink line; the shadow map of the moon is the shelter map of the rain; the circle of the lantern is dry. The weather never changes a solid or a rule, never reaches A, and clears for good in the ending.

### 6.12 Buildings as volumes

Relief of 8 cm or more is geometry; paint is for what is under it. A window is an opening through a wall 0.5 m thick with a sloped sill, a lintel and set-back sashes; eaves stand out; roofs are laid in rows of tiles.

| Class | Which | How it is made |
|---|---|---|
| Hero | the three of 7.8 | written by hand, with its own wear in each moment |
| Placed | the four other buildings of the questions (7.8) | the standard grammar, with the one feature the question needs made by hand (the lintel, the bell and its wheel, the child's room) |
| Standard | about twenty, on the lanes the player walks | a grammar of the facade: storeys, bays, windows, balcony, roof, ground-floor use and loss in B as parameters, placed by hand on the plan, not scattered by a rule |
| Shell | the other twenty-five or so | a box with a roof, a cornice and a grid of windows, on a lane of the net; its door is a flat panel unless it is entered |

Houses follow how island towns grow: in rows along the streets and stairs with shared walls, each on its own height, the tallest on the quay; gardens, rock and trees between the rows; never a ring of equal terraces. Loss in B is an operation: a house takes a damage level from 0 to 5. A hero house is budgeted at about 5,000 triangles and a standard house at about 3,300. There are about fifty buildings in all (7.2).

## 7. The map

### 7.1 Principles

The island is small, open and deep. It is not a road with places on it: it is a place, like a real island town, where the streets, stairs, roofs, gardens and the shore form a net, and the player goes where curiosity leads.

- **What is seen can be reached** (principle 3). Every walkable-looking surface is on the net: the quay and the pier, rooftops that are flat or joined by planks, terraces, garden walls, the shore, the caves, the cliff paths. What is not reached reads so at a glance.
- **Many ways up.** From the quay to the lighthouse door there are two ways that share no stretch of the net, and the shortest is 94 m. The two stair ways of the market and the east stair give the harbour a loop of its own. Some ways exist in one moment only, so crossing the moments is part of finding a way (7.3).
- **Seen, then reached from an unexpected side.** Places are seen across the island long before they are reached, and the way there is often not the obvious one (a roof, a cave, a fallen house).
- **No walking without something to see.** No stretch of 30 m without a view, a story, a person, a way off or a clue.
- **Never lost.** Looking up, the lighthouse; looking down, the harbour; looking west, the bell tower against the sunset (A) or the moon (B). Measured on the model (7.10): from 62% of the sampled points of the net one of the two towers is in view, and the longest stretch of a street without one is 20 m. The north lanes have their houses on the sea side only, so the lighthouse stands over them along their whole length; where a tower is hidden, an opening, a lit window or the lantern's glow leads (10.2).
- **No doors as locks.** The only things that close a way are things an island has on such an evening or after such a storm (7.4).
- **Small enough to build whole.** The island is about 133 m by 85 m, 8,600 m², and rises to 37 m (7.2). Every surface that reads as ground is walked, and nothing is drawn and not built: beyond the net there is only the rock, the sea and the sky (7.9).
- **Every loop carries a layer.** A loop is a way round that returns to where it began. Each of the 10 loops of the net holds something of the two moments: a way open in one moment only, a dark place walked by the lantern, or a thing that differs (nets, washing lines, a well, chalk marks). A loop with nothing of the layers in it is a fault of the plan (7.10).
- **Sight lines are part of the model.** Where a view is promised (the first frame, the six overlooks) rays over the ground and the buildings decide whether it is seen, and the place of each overlook is chosen by them (7.6).

Prototypes: Procida and Corricella (the harbour front and its stairs), Manarola (a town on a spur with stairs to the water), Mont-Saint-Michel (one rock, one summit, a ring of ramparts and gardens), Hydra (stone stairs, no roads); for the way a small world is built to be explored: the Kakariko and Hateno villages of Zelda, Stormveil of Elden Ring (seen, then reached from the side), and Outer Wilds (every place has something to read).

### 7.2 The island and its districts

The island is a rock about 133 m by 85 m that rises to 37 m, with a sheltered harbour on the south, a gentle slope on the south-east, a steep shaded north side with cliffs, and a high headland on the west. It is small enough to be built whole (7.1). The numbers below are those of the blockout as built (2026-12-04, second plan); they are kept in the plan as data and held by the checks of 7.10.

The cultivated slopes are stepped in dry-stone terraces, as in the Cinque Terre: olives on the east slope, gardens on the north face between the lanes and the cliff, a vineyard under the cemetery, the keeper's gardens over the upper lane. The terraces are part of the ground: their walls read as walls and their treads carry the olives. Where the rock is too steep for terraces it carries macchia.

| District | Ground (m) | Side | What is there | Questions |
|---|---|---|---|---|
| Harbour | 1 to 7 | south | the quay (start), the sea gate and the lock keeper's hut, the inner harbour, the harbour office and the pier, the slipway, the boat sheds and their roofs, the warehouse lane; the quay is 69 m long in a curve | Q1 |
| Market | 8 to 13 | south-east | the head of the sea stair, the market square and stalls, the market hall, the hall lane behind it, the stall stair, the olive terraces | Q2 |
| Lanes | 13 to 21 | north | the lower and the upper north lane, houses on their sea side and gardens and dry-stone walls on their hill side; the steps of the well and the steps to the lighthouse between them; the fallen house (a way in B only); the well court, the north-west lookout, the washing lines; the cliff path down the terraced gardens to the north landing | (Q4 clues) |
| Church | 20 to 25 | west | the church square, the church and its crypt, the bell tower, the cemetery garden, the cliff stair to the sea caves | Q3, Q4 |
| Summit | 26 to 37 | middle | the lighthouse and the keeper's cottage on the crag, the lighthouse road round it, the keeper's timber stair | (Q4 clues, finale) |
| Shore | 0 to 3 | all round | the east cove, the north landing, the west sea caves | (clues, stories) |

The lanes are on the north side of the rock, so in A they are in cool shade under the low western sun, and the church and the west balcony face the sunset.

**Sizes** (as built in the blockout of 2026-12-04, from `data` and the checks of 7.10):

| | |
|---|---|
| The rock | about 133 m by 85 m, 8,600 m², rising to 37 m; the lighthouse top at about 55 m, the bell tower 18 m over its square |
| The harbour | the quay 69 m from the sea gate to the east stair; the start on the pier, 8 m out, 36 m from the gate; the mole closes the basin about 18 m beyond the quay face |
| The net | 43 ways (37 outside the plazas), about 840 m in all; 13 stairs, 3 ramps, 19 streets, 7 paths, 1 shore; every way within its grade (11), measured on equal steps of the line; 52 joins, the largest gap in height 0.22 m; no two ways cross without a join |
| Round the shore | about 455 m |
| Buildings | 39 built: 29 houses, 3 sheds, the warehouse, the office, the hut, the hall, the church, the tower and the cottage; the other 11 of the about 50 are not placed yet (6.12); no house stands on a way |

**What is not shrunk.** The heights that speak (7.4) and the sizes of the things of the questions: the step, the ledge, the wall, the quay (1 m), the tops of the sheds (4 m), the plateau (8 m), the stone (1.2 m), the heap (3 m), the gap of the pier (4.6 m), the circle of the lantern (3.5 m) and the jump (11). The same distance on the plan is therefore a steeper climb, and the island does not look smaller to the player: the narrow before the wide (7.6) makes the wide wider, the lighthouse and the bell tower tell the player where he is, and haze and a sky that is part of the picture (6.10) make the sea far.

### 7.3 Ways: the net

A way is one of: **street** (open in both moments unless said), **stair**, **ramp**, **path**, **shore** (rocks), **roof** (the flat tops of the sheds), **cave** (underground). The net below is the second blockout (2026-12-04): every way is drawn by hand in `tools/map/island/ways.py`, every join is declared and checked (7.10).

| Way | Kind | Length | Steepest | Moments |
|---|---|---|---|---|
| the west quay | street | 14 m | 0 degrees | both |
| the quay under the heap | street | 5 m | 0 degrees | A |
| the quay | street | 50 m | 0 degrees | both |
| the pier | street | 15 m | 0 degrees | both |
| the slipway | ramp | 2 m | 0 degrees | both |
| the market square | street | 20 m | 0 degrees | both |
| into the market hall | street | 4 m | 0 degrees | both |
| the church square | street | 9 m | 0 degrees | both |
| the church square, north side | street | 7 m | 0 degrees | both |
| the church inside | street | 7 m | 0 degrees | both |
| the warehouse lane | street | 56 m | 12 degrees | both |
| the sea stair | stair | 12 m | 30 degrees | both |
| the net-loft passage (its foot is under the heap in B) | stair | 11 m | 31 degrees | A |
| the east stair | stair | 12 m | 21 degrees | both |
| the roofs of the boat sheds | street | 13 m | 0 degrees | both |
| the little stair down to the shed roofs | stair | 5 m | 20 degrees | both |
| the hall lane, behind the market hall | street | 50 m | 19 degrees | both |
| the west steps | stair | 7 m | 25 degrees | both |
| the steps of the sheds | stair | 15 m | 23 degrees | both |
| the stall stair (buried in B until Q2) | stair | 10 m | 29 degrees | A |
| the fallen house of the market (it stands in A across its way) | path | 10 m | 30 degrees | B |
| the mule road | ramp | 43 m | 27 degrees | both |
| the church road | street | 15 m | 24 degrees | both |
| the lighthouse road | ramp | 50 m | 27 degrees | both |
| the keeper's path to the cottage | path | 5 m | 30 degrees | both |
| the olive terraces | path | 25 m | 25 degrees | both |
| the mason's wall | path | 5 m | 29 degrees | both |
| the lower north lane | street | 66 m | 24 degrees | both |
| the upper north lane | street | 60 m | 23 degrees | both |
| the steps of the well | stair | 9 m | 24 degrees | both |
| the steps to the lighthouse | stair | 10 m | 21 degrees | both |
| the fallen house (it stands in A) | path | 13 m | 30 degrees | B |
| the keeper's timber stair (rotted in B) | stair | 15 m | 17 degrees | A |
| the cliff path to the north landing | path | 28 m | 30 degrees | both |
| the cemetery garden path | street | 36 m | 24 degrees | both |
| the bell stair: down from the cemetery path to the cellar under the mound | stair | 3 m | 23 degrees | both |
| the cliff stair to the sea caves | path | 27 m | 30 degrees | both |
| the cave under the cliff (the high tide of A covers its mouth) | stair | 12 m | 10 degrees | B |
| the cave stair to the crypt | stair | 22 m | 26 degrees | B |
| the crypt | street | 3 m | 0 degrees | B |
| the arch lane, south half (nets in A) | street | 9 m | 7 degrees | B |
| the arch lane, north half (a fallen house in B) | street | 8 m | 24 degrees | A |
| the rocks of the east cove (under the tide in A) | shore | 43 m | 27 degrees | B |

**What the moments give.** Open in A only: the net-loft passage (its foot is under the heap in B), the stall stair (buried in B until Q2), the keeper's timber stair, the north half of the arch lane. Open in B only: the east cove, the south half of the arch lane, and the fallen house of the north lanes and the fallen house of the market: in A a house stands between the two north lanes, its door on the lower one; in B it has slid down the slope and its rubble is a ramp from the lower lane to the upper, the short way that only B has. The heap closes the quay toward the sea gate in B only, and teaches the switch. The arch lane is walked half in B and half in A: it is the one way between the church and the lanes that needs a switch in the middle. The two north lanes and their steps make a loop of either moment, and with the fallen house a second loop of B alone.

**What the net gives.** 66 places where ways meet or end, 32 of them with three or more ways. Every way is reached from the quay in one moment or the other with no question answered. There are 10 independent loops (A alone 6, B alone 6); every one carries a layer:

| Loop | Length | Walkable in | Layer in it |
|---|---|---|---|
| hall lane, behind the market hall, warehouse lane, fallen house of the market, west steps | 34 m | B only | warehouse lane; fallen house of the market |
| lower north lane, upper north lane, steps of the well, steps to the lighthouse | 57 m | either moment | lower north lane; upper north lane |
| fallen house, lower north lane, upper north lane, steps to the lighthouse | 60 m | B only | fallen house; lower north lane; upper north lane |
| hall lane, behind the market hall, warehouse lane, sea stair, market square, steps of the sheds, stall stair | 62 m | A only | warehouse lane; stall stair |
| quay under the heap, warehouse lane, net-loft passage, quay, sea stair | 68 m | A only | quay under the heap; warehouse lane; net-loft passage |
| hall lane, behind the market hall, warehouse lane, fallen house of the market, sea stair, market square, stall stair | 76 m | needs a switch | warehouse lane; fallen house of the market; stall stair |
| east stair, warehouse lane, quay, sea stair | 78 m | either moment | warehouse lane |
| rocks of the east cove, east stair, hall lane, behind the market hall, warehouse lane, olive terraces, quay, steps of the sheds | 92 m | B only | rocks of the east cove; warehouse lane |
| hall lane, behind the market hall, keeper's timber stair, lighthouse road, lower north lane, upper north lane, olive terraces, steps of the well | 156 m | A only | keeper's timber stair; lower north lane; upper north lane |
| church road, church square, church square, north side, hall lane, behind the market hall, keeper's timber stair, lighthouse road, warehouse lane, fallen house of the market, mule road, upper north lane, arch lane, north half, arch lane, south half | 188 m | needs a switch | keeper's timber stair; warehouse lane; fallen house of the market; upper north lane; arch lane, north half; arch lane, south half |

The shortest walk from the quay to the lighthouse door is 94 m and needs no switch; there are two such walks that share no stretch of the net. The lighthouse road ends at the door: no way leads from the summit back to the quay but the way up, and none is wanted, because after the finale the player does not walk the island again for a shortcut.

**The second street.** The roofs that are walked, the rooms, the crates, the ramps of rubble, the raft, the mole and the terraces of the orchard are floors of the plan too: they are built and measured in 7.12, from the table of finds, and are not in this table of ways (a way here is a street, a stair, a path or a shore of the island's net).

### 7.4 What closes a way, and what the clamber opens

**Heights speak.** Every height on the island says one thing, the same everywhere, so a player reads a wall before touching it:

| Height of a top over the ground below | Says | Used for |
|---|---|---|
| up to 0.45 m | a step: walked | kerbs, sills, stairs |
| 0.45 m to 2.0 m | a ledge: climbed (3.7) | garden walls, terraces, the quay edge, low roofs and sheds, crates; a way, placed on purpose |
| 2.0 m to 2.6 m | not used | nothing with a top is built at this height |
| over 2.6 m, or no top | a wall: closed | house walls, retaining walls that close, cliffs, the heap, the fallen house |

The clamber changes the island from a set of streets into a set of levels: a terrace wall of 1.5 m is a way, a wall of 3 m is not. The plan says for every wall which it is, and the paper checks hold it (7.10). Within a district most walls are ways; between districts the walls close and the ways are chosen: stairs, ramps, roofs, the clamber at a named place.

**What closes a way** is only what an island has on the evening of a fair before a storm (A) or twelve years after it (B), and it is closed against the clamber and the jump: higher than 2.6 m or without a top, or wider than the furthest jump by 0.5 m.

| Moment | Closed by |
|---|---|
| A, people | the sea gate shut for the night; nets hung to dry from wall to wall across a narrow passage; the fair's crates stacked to the roof of the crawl space |
| A, nature | the evening's high tide over the eastern rocks and the mouth of the sea caves |
| B | the heap of wreck across the quay (a tangle of masts and planks 3 m high with no top); fallen houses; the buried stall stair (a covered stair filled to its vault); rotted timber (stairs, planks); a pier end gone; a gate rusted shut |

**Every district has a place where the moments must be crossed:** the heap on the quay closes the way from the start to the sea gate in B and teaches the switch; the pier end needs the lantern; the washing-line passage is closed by nets in A at its west end and by a fallen house in B at its east end, so it is walked half in one moment and half in the other; the stall stair and the keeper's stair are each open in one moment only; the eastern rocks are under the tide in A; the crawl space is reached through the circle. Each of these is a place where the clamber cannot help.

### 7.5 The edges: coast, caves and roofs

The edges are where the island rewards the curious most.

- **The shore.** A path of rocks and small beaches runs round much of the island at sea level: tide pools, driftwood, the remains of boats. In A the evening's high tide covers the eastern rocks; in B the tide is low.
- **The caves.** The sea caves under the western headland are dark: they are walked by the light of the lantern, and their stair rises to the crypt.
- **The roofs.** The flat roofs and terraces of the lanes and the low roofs of the boat sheds are a second street, reached by the clamber. In A they are joined by planks; in B the planks have rotted and fallen roofs make new ramps. Tiled roofs are not walked (3.7).
- **The cliffs.** Cliff paths lead to the north landing and down the headland; the rest of the cliff is sheer and reads so.

### 7.6 Reveals and overlooks

An **overlook** is a place to sit: a bench, a wall, a step. Sitting there, the traveller draws the view in the notebook (4) and the game is saved. A **reveal** is a framed view after a tight place, showing at least two places of other questions; the first frame is the first reveal. The six overlooks of the first blockout are benches in the model, and **sight lines decide their places**: for each one the plan lists what it must show, rays over the ground and the buildings test every point of its stretch of way, and the bench goes where most is seen.

| Overlook | From | Placed by | Shows |
|---|---|---|---|
| 1 | the sea stair head, on the axis of the stair | rays: sees lighthouse, harbour, market hall clock | the harbour and the sea through the gap of the stair, the lighthouse above |
| 2 | the front edge of the shed roofs | rays: sees lighthouse, harbour | the whole harbour from above, the lighthouse; the crate and a coil of rope |
| 3 | the top of the lighthouse road, its north-west bend | rays: sees bell tower, lighthouse | the bell tower over the saddle, the north lanes below, the sea to the west; the harbour is behind the crag (it is the view of overlooks 1 and 2) |
| 4 | the north-west lookout, the west end of the upper lane | rays: sees bell tower, lighthouse; a line of sight to the lighthouse is kept clear of houses | the bell tower over the arch lane, the lighthouse along the lane, the north cliff and the sea (A: the band of cloud of the storm; B: the stars) |
| 5 | the cemetery wall, the west end | rays: sees lighthouse, bell tower | the bell tower and the lighthouse over the graves, the sea to the west |
| 6 | the north landing | rays: sees lighthouse | the north face of the island from below, and the sea; the keeper's boat |

The first frame is taken on the pier, 8 m out from the quay, turned back to the town: rays from there reach the lighthouse, the bell tower, the heap and the mast of the Alba, and the harbour. In the picture the pier leads in, the heap lies at the left, the sea stair opens at the right, the lit windows of the people who stayed are between them, and the lighthouse and the bell tower stand over the roofs.

### 7.7 Rewards of exploring

Every place off the obvious way gives something. Nothing is counted: what is found is written in the notebook and shown by the island.

| Reward | What it is | About how many |
|---|---|---|
| A view | an overlook: a sketch in the notebook and a save (7.6) | 6 |
| A story | a trace of a person's evening (A) or of the twelve years after (B): a letter, a toy, a mended thing, a grave; it fills the person's page (9.2) | about 10 |
| A way | a shortcut found by crossing the moments: the keeper's timber stair, the stall stair, the net-loft passage, the east cove, the shed roofs, the caves | 6 |
| A clue | a clue of a question (8); every clue is a reward of exploring | about 18: 14 free, 4 rewards |
| A dark place | the sea caves, the crypt and the crawl space: lit by the lantern, each with a story | 3 |
| A favour | a small trouble of a person of A, set right; seen in B as a lit window or a tree (8.6) | 3 |
| The child's marks | chalk drawings of the keeper's child on walls round the island, a trail for the curious that ends at the crawl space (8.5) | 5 |

**Dead ends always give something.** A dead end without a reward is a fault of the plan (7.10).

### 7.8 Landmarks and hero buildings

**Landmarks** are seen from far and tell the player where he is: the lighthouse (summit), the bell tower (west), the mast of the Alba (B) and the crane of the slipway (harbour), the market hall's clock (market), the washing lines across the lanes (north).

**Three hero buildings,** written by hand (6.12): the harbour office, the sea gate with the lock keeper's hut, and the lighthouse with the keeper's cottage. They are the three places the player is longest in the first hour and the three that the first picture shows. Each is drawn in A and B before it is modelled.

**Four placed buildings** carry a question with one hand-made feature each: the market hall (its arch, Q2), the stall stair (its lintel, Q2), the keeper's house (the child's room, Q4), the church with the bell tower (the bell and its wheel, Q3; the bell stair, Q4). The rest of each is the standard grammar.

### 7.9 What is beyond reach

The sky, the open sea to the horizon and, far across it, a faint silhouette of the mainland with its own lighthouse (lit in both moments) are all that is drawn and not walked. They are far and over water, and read so. Nothing that looks walkable is drawn and not built: no causeway, no bridge, no road on a cliff, no lane that is not on the net, no house on ground that is not. The far shore and the sky are one painted backdrop; the sea is one plane with the water shader.

### 7.10 Rules of the plan

The plan is data (the layout of the island, its ways with their heights and joins, its overlooks and its rewards, in `tools/map/`) and the checks run on it, not on a list: the net is a graph in two moments, the ground and the buildings are rays, the grades are measured on the carved ground. A failed check fails the paper gate:

- **a stair is climbed, and the ground beside a way is stood on (2026-12-05).** Every stair of the town is walked from its foot to its head by the real body in each moment it is open in (`tests/test_walk.cpp`): the checks of the plan hold the logic of a way, not whether a body of 0.7 m can climb it, and the sea stair, the keeper's stair, the net-loft passage and the cliff stair had each stopped the body. A body put on the ground at the middle or at the edge of a way, with no key held, stays: at most 3% of the 1.5 s tests slide (1.2% when it was written). The height of a way is interpolated between its points over the ground (a height taken from the nearest point alone made steps of 0.55 m in 0.5 m, which the body takes for walls); a stair that rises from the quay stands on a platform of the quay's own stone, not over it;
- **no solid thing stands on a way.** A bench, a trough, a barrel or a stall nearer to a way than half its width and 0.3 m is moved off it by the table of finds (the keeper's timber stair was closed by a bench across it, at the height of the chest); what is lower than a step (a pile of stones, a net, the rails of a cradle) is walked over, and a desk against the wall of a passage is where it should be;
- **a thing is held, and a wall meets the ground (2026-12-05, second pass).** The first pass put each prop on the floor under it, and things still floated: a niche, a row of hooks, a sign or a line of washing was given a place in the middle of a lane, 2 to 6 m from any wall, so that it hung in the air over a floor. A prop is now held in one of three ways (`scenes.MOUNT`): it stands on a floor, it hangs on the face of a wall (a building, a wall that holds a road, the cheek of a stair), its back against the face and turned out, or it spans between two faces on either side of its place; with nothing to hold it it is not made and the plan fails. The table of finds names the place of a niche on the wall that holds it, not in the lane. A wall meets the ground on all its sides (`houses.wall_foot`: under the lowest ground within 1.2 m, however deep: five houses hung over a drop of up to 4.8 m, which the old limit of 5.5 m under the floor made), the plinth of a front wall is a band that follows the ground and goes into it (`houses.plinth`: a box at the height of the floor hung in the air at 22 of 29 houses, up to 6 m, which is the thin box that the author saw on a wall), and a site over a tunnel is not built on (a wall that goes down to the ground beside a tunnel closed it);
- **every prop stands on a floor.** Each scene is put on the highest floor within 1.6 m under the height that the table gives it and 1.0 m over it, found in the built world (the ground, a way, a roof, a floor of a room), and a prop with none is not made and the plan fails: 24 of 83 had stood in the air or in the ground when their heights were written by hand;
- **no tiled roof is a stair.** The eave of a house is at least 2.2 m over the highest walkable ground within 1.2 m of it (a body steps 1.35 m and clambers 2.0 m), so that a roof that the uphill street meets is made higher on that side, as the houses of a hill town are. The flat roofs that are meant to be walked are the second street (7.5) and are marked; without this rule a body stepped from the mule road onto the roof of the first house and dropped 10 m to the west quay, which the heap of T1 shuts in B;
- **the ground is lit as a surface** (the render of the game, `Town.h` `SmoothNormals`): the normal of a vertex of the ground is the average of the faces that meet there within 55 degrees of its own, so that a hill is round and a cliff, a cutting and the edge of a terrace stay sharp. The ground that is neither walkable nor a cliff (28 to 55 degrees, which was half of the land) is stepped into terraces of 1.7 m, and the colour of rock and grass changes over metres, not cell by cell;
- every place and every walkable surface is reached from the quay, in some moment, with no question answered, except what a question makes (the Alba's deck after Q1);
- every act of 8 can be done with no question answered; no act makes another question unanswerable;
- every question has at least two clues reached with no question answered, in more than one district; no question needs another; a reward clue is reached only after its question;
- every district is joined to the rest of the island by at least two ways that share no stretch where the plan allows (the church by the mule road and the arch lane; the summit by two ways that share nothing), and the island has at least one loop with the layers in it and one place where the moments must be crossed (the arch lane); there are at least two ways from the quay to the summit that share no stretch (two in the blockout; a third is wanted);
- every dead end gives something (7.7); every stretch of 30 m has something;
- every reveal sees what it shows, and the first frame sees the dark lighthouse, the wreck and the heap in one view of the game's camera, in both moments (rays);
- nothing leads off the island;
- no part is drawn and not built: every lane, stair, terrace, roof and plank that is drawn is a way of the plan, every building stands on a lane of the net, and beyond the net there is only the sky, the sea and the mainland across it (7.9);
- the plan is held at its size (7.2): every way within its grade (11), and every join of two ways is declared in the data and its two heights differ by at most a step (0.45 m); no two places closer than 6 m on the plan but the named pairs (the sheds and their tops, the bell stair and its crawl space, the harbour office and the slip, the cave stair and the cemetery);
- every loop of the net carries something of the two moments: a way open in one moment only, a dark place, or a thing that differs (7.3); a loop without it fails the gate;
- sight lines: the first frame sees the lighthouse, the bell tower, the heap and the mast of the Alba by rays; every overlook sees what the plan lists for it; and no stretch of a street longer than 25 m, outside the cliff stair and the east cove, is without a tower in view or an opening that leads;
- the way of an act (8) uses a way of A that B has lost (a timber stair, a plank) in at least two of the four questions, so that the acts of A and the places of B are one net;
- every height follows 7.4: a wall marked as a way has a top between 0.45 and 2.0 m, a wall marked as closed is over 2.6 m or has no top, and nothing has a top between 2.0 and 2.6 m;
- the route solver walks the geometry, not the list of ways: with the step, the jump, the clamber and the drop (one way), in both moments, it finds every way the body has, and fails if one passes an obstacle of 7.4 or a hard question that the plan does not list.

### 7.11 How the island plays

What a player meets, in the order he meets it, and why it is built so. The numbers are measured on the blockout.

- **The first frame is the island in one picture.** On the pier he sees the way in the middle, the heap closing the west, the sea stair opening on the right, lit windows, and the lighthouse and the bell tower over the roofs. Two ways are open and one is closed: he is asked to choose, and to ask why the heap is closed.
- **The first choice is cheap and the first mistake costs nothing.** The sea stair is 14 m from the start and the east stair 34 m along the quay; the heap, which closes the west in B, is learned by walking into it and then switching.
- **Choices come often and are small.** 32 places have three or more ways meeting (most are a stair meeting a street), and the longest stretch between two places where ways meet or end is 44 m (muleroad).
- **Going up is a place, not a distance.** The island rises 37 m in about 85 m: the market square is 8 m up, the hall lane 12, the north lanes 15 to 21, the church square 25, the lighthouse door 33 or more. Every district is a level with its own view back to the harbour or out to the sea.
- **Loops, not corridors.** Of the 10 loops, 2 can be walked in either moment, 3 only in A, 3 only in B and 2 needs a switch in the middle: the player who goes round meets the layers on the way.
- **Dead ends are rewards.** Every dead end gives something: the lock keeper's hut, the pier end, the slip head, the market hall inside, the shed roofs, the north-west lookout, the north landing, and the lighthouse door at the end. No dead end is empty.
- **No wandering without sight.** From 62% of the sampled points of the net a tower is in view; the longest stretch of a street without one is 20 m; there the lantern's glow, an opening or a lit window leads (10.2). Lines of sight that the plan promises are kept clear of houses (`spec.VIEWS`).
- **No walk back for its own sake.** No way leads from the summit to the quay but the way up; the player is not made to run back, and the finale ends at the light.


### 7.12 The second street and the density of a district (map v5)

A district is not a street with houses along it. It is a set of floors at several heights, joined by the heights of 7.4, and every corner of it gives something to see or read in A and something different in B. The harbour and the market are built so (2026-12-04); the church, the summit and the north lanes are the next. What is built:

| Place | A: the evening of the fair | B: twelve years on |
|---|---|---|
| The pier end | the fair's boats rafted to the end of the pier: a step (0.2 m) from the deck, then a ledge (1.1 m) up to the mole; a fisherman mending his net | the last 4.6 m are gone; the lantern holds them (T3) |
| The mole | paper lanterns, a boy fishing, the harbour lamp lit; the whole town seen from it (an overlook) | gulls in the parapet, his line still tied to the ring; the Alba's name board thrown up by the sea (a clue of Q1); reached from the east cove |
| The corner house | a roof terrace level with the lane: a roof garden, washing on a line, an old man in his chair | its south half has fallen: a ramp of rubble from the quay to its first floor (4.3 m), a table laid for supper under the tide line, a lamp lit; its back wall stands 1.7 m over the floor and the lane is 1.35 m over that |
| The boat sheds | the fair's crates stacked from the quay to the roof of the first shed (1.5 m, 1.5 m, 1.3 m); on the roof the net loft, nets hung to dry and Mira's empty hook: the reward of the climb (Q1) | the crates are pale stubs; the east shed has fallen, a ramp of rubble from the quay to the roofs, a brazier of boat timber on them |
| The roof by the sea stair | a roof terrace level with the lane: a bench, planters, a view of the stair and the hall | the same bench, the planters wild |
| The lock keeper's hut | a room that is walked, a step at its door: his supper on the table, Mira's chair pulled out | his shelf of drowned things; his diary (Q1) |
| The harbour office | the ground floor open, the desk and the crew list; the upper door shuttered (8.1) | the upper room by the stone (T2): the office copy, the order book (a clue of Q1) |
| The warehouse lane | nets hung across it, to duck under; a trough, barrels | the rusted hooks and the tide line; a lamp on a doorstep: the net mender stayed; the child's first chalk mark (Q4) |
| The market square and the hall | stalls, the mason at the stall stair, the keeper searching for his child; the upper hall with its loggia 7.7 m over the square, by an outside stair from the hall lane (the reveal of Q2) | the arch on its pier, the stall stair filled to its vault, its prop a rotted stub (clues of Q2); pigeons in the rafters |
| The orchard | three terraces climbed from the warehouse lane, 1.4 to 1.7 m each, pickers' ladders and baskets | wild grass; the mason's wall standing, his mark on its cap (a reward of Q2) |
| The stall stair (Q2) | the stair climbs between two houses from the square to the hall lane, under a stone portal whose lintel is cracked and held by a timber prop; the mason with his pile of cut stone at its foot, a crate of the fair's apples beside it | the lintel has fallen and the portal is filled to its vault (a wall: over 2.6 m); the stub of the prop is a clue; the arch of the hall across the square stands on a stone pier |
| The olive pot (8.6) | the woman of the quay with a pot of earth in the shade and a seed from her mother's tree: pushed into the sun in front of her door, | an old olive stands by her lit door |
| The church square and the porch (Q3) | the porch before the church door has a flat roof 3.6 m up, with a gold cleat for the rope of the bell; the fair's timber steps (31 degrees, a ledge each) lead up its side; a note at their foot | the steps are four pale stubs and the roof has no way up; a thick tarred rope, which has lasted twelve years, hangs from the cleat and lies across the square to the door of the tower |
| The bell tower (Q3) | hollow, with a door on the square, a stair of ten flights of 1.3 m round the inside of its wall (a level landing in each corner) up to the belfry, the bell on its beam and, low on the wall of the ground room, the gold wheel; the ringer stands by it; his tally on the wall | the same, the ringer's chair where he left it; once the rope is on the wheel the church the island sheltered in has candles lit in the nave and a lamp at its door |
| Under the headland (Q3, a dark place) | the mouth of the sea caves is under the high tide | a cave in the cliff below the cemetery, a stair that climbs 11 m through the rock (a level landing of 4.4 m at every turn, so that a corner is a flat square and never a fold), and a crypt at its end where the island's names of that night are written on the wall by those who sheltered, the ringer's among them (a reward of Q3) |
| The lighthouse (Q4) | hollow: a door in the east face where the lighthouse road ends, a ground room (the keeper's oilskins on pegs, barrels of oil, his supper left on the table), a stair that winds round a central column, four turns of 4.6 m (24 degrees, 1.4 m wide), to the lamp room; the great lamp on the column, dark; a door in the glass to the gallery with its rail | the same, the oilskins stiff with salt, the barrels empty; the keeper's log on the floor of the lamp room (a clue of Q4); the lamp is dark in both moments until the finale |
| The keeper's cottage (Q4) | a room that is walked, by the keeper's path from the lighthouse road: the child's room with a bed and a desk, and on the wall a chalk map marked ひみつきち with the bell tower drawn (a clue); a table with two bowls, one hardly touched | the roof half down, gulls in the rafters; the bed made |
| The bell stair and its cellar (Q4, the crawl space) | steps down from the cemetery path into a trench, a landing, and across the doorway of a stone cellar under a mound the fair's crates stacked to the lintel; the child's paper lantern, gone out, at their foot; the child is behind them, not seen, not heard | the crates are rotted slats; the floor of the cellar is gone (1.4 m down); the lantern set down on the landing holds the floor of A in its circle: the body goes in, and finds the blanket, the chalk drawings of a lighthouse, the lantern with its candle burnt out (a reward of Q4); the last chalk mark on the wall of the stair |
| The north lanes | washing hung across the lower lane in the shade, a niche with a saint, a well court on the upper lane with a woman filling a jar, nets across the north half of the arch lane, a bench half way up the keeper's stair | the posts of the washing lines and chalk marks on the wall, a lamp on a doorstep, the well dry, the rubble of the fallen house with a toy boat on a stone, the keeper's boat as ribs at the north landing |
| The fallen house of the market | a house across the way from the lane to the hall lane | its rubble is the way (B only) |

**How it is built.** The heights are the heights of 7.4: nothing with a top between 2.0 m and 2.6 m. The roofs are flat and level with the lane they meet, and have a parapet (a ledge) on the sides that are not the lane. The ruins of B are ramps of rubble (at most 32 degrees) that start on the quay. The crate ladder, the loft and the terraces are blocks of 1.3 to 1.7 m: the clamber, not a jump, is the way up. A scene is made of props and has no text (9); the marks that are read are the clues of the questions and the child's marks (7.7), seven in the two districts (the table of finds is `tools/map/island/finds.py`, one row each).

**Measured.** The table of finds has 130 rows in the harbour, the market, the church, the summit and the north lanes: 76 storys, 16 views, 10 clues, 9 persons, 6 landmarks, 5 rewards, 5 marks, 3 ways; 35 of A only, 43 of B only, the rest in both; 24 are read (clues, rewards, marks of the child and the lines of the people). Every floor is reached from the start with no question answered, the ones behind an act once it is done (`tests/test_route.cpp`, with the intended body and with the maximal one: the stall stair, the bell and the cellar are in its stages); every find that is a floor is stood on by the real body in each moment it is in (`tests/test_slice.cpp`); the stair of the bell tower, the way under the headland and the stair of the lighthouse are walked from end to end by the real body in both moments. The plan of the slice on paper (`python tools/map/plan check`) holds the same net for the harbour, the market and the church: no floor farther than 12 m from a thing to find, every dead end with a reward, every loop with something of the two moments, three levels or more in each district.

**Not yet.** The finale (5.2, 5.3, 5.4): the act of holding E for two seconds to give the light to the child, its cost (the lantern is no longer the traveller's), the staged ending and the morning walk are game code and films, not map, and are not made; the child's hand that shows between the crates when the lantern is set down is not animated; the people are figures that stand and do not turn or speak; the small favours of the fisherman's boat and the weaver wait for their acts; the lines of the people are in capitals and in English until the Japanese font exists (KI-40); the paper plan covers the harbour, the market and the church only.


## 8. The four questions

Every question is written the same way: the picture in B that asks it, the clues (where and in which moment), the act in A, the first plan that fails and why, what B shows after, what it adds to the ending, and what the notebook writes. The lines are the Japanese of the game.

### 8.0 The design language

- **One sentence.** In B there is a result with no cause; B also says where the cause lies; in A it is acted on once. The answer is always: that is why it looks like this now.
- **Four kinds of act, one per question** (principle 17): bring proof to a person (Q1); apply a rule of twelve years to a place (Q2); put a thing back where it belongs, by a way that only A has (Q3); give the light (Q4). No question is another one again.
- **The act is small, the exploring is large.** One act in A; the rest of a question is finding and understanding, and its clues lie in more than one district so that exploring and answering are one thing.
- **The first plan fails for an ordinary reason** that B shows, and costs nothing.
- **A person tells his trouble, never the remedy** (principle 16): the lock keeper says the gate stays shut, the mason that the lintel is cracked, the ringer that the rope is lent. What to do is read from the island.
- **A wrong try leaves its mark** (3.9): where the first plan is a physical one, B shows the remains of the thing tried.
- **People made it, so twelve years take it.** What the fair and the harbour built of raw timber (a stair, a prop, a ladder, a plank) is rotted in B and the way is closed; this is the same sentence in every district, and it is why a sill hangs high or a roof has no way up.
- **Seen first.** The picture of each question is seen from a reveal before it is reached.

### 8.1 The opening: the harbour teaches the loop

The harbour teaches the game before the island opens, in any order, with nothing forced. One idea at a time, taught where it is safe, then turned.

| Station | The one idea | What the player does |
|---|---|---|
| T0. The first frame | what the game asks | in B on the quay, after the opening (5.1): the dark lighthouse at the top of the island, the mast of a wreck outside the sea gate, the heap of wreck across the quay toward it |
| T1. The switch | Tab | the heap closes the quay toward the sea gate in B only; in A the quay is clear and the fair is on |
| T2. The causal rule | an act in A shows in B | in A a crate of ballast stands at the head of the slipway beside the harbour office; pushed, it slides down the slip and stops against the old cradle, above the water line. The upper door of the office is shuttered in A, and there is no stair to it: a way into the upper room in A would let a switch inside it reach the office copy of B without the stone, and the lesson would be skipped (tests/test_slice.cpp, test_route.cpp hold it). In B the sill is 2.8 m over the quay, too high to climb. The stone of the crate (1.2 m) is the step from which the sill is then climbed (1.6 m); the ground floor is blocked by a fallen beam; inside, under the roof, the office copy of the Alba's crew list has kept (a clue of Q1) |
| T3. The lantern | the circle of A held in B | the pier runs out from the quay between the start and the office; its last 4.6 m are gone in B (more than any jump); the lantern set down in A holds them; at the end, a carving on the last bollard (a clue of Q1) |
| T4. The first question | read in B, act in A | Q1 is the first full loop, and the nearest |

The pale stubs and black piles of the harbour are the first lesson of what lasts; nothing explains them.

### 8.2 Q1. Why did the Alba sink?

| | |
|---|---|
| Picture in B | the mast of the Alba out of the water just outside the sea gate; the gate rusted shut |
| Clues | B, the lock keeper's hut: his diary, last page: 「あの晩、閘門は開けなかった。上の命令だった。ミラがあの船に乗っていたとは。」; B, the harbour office (by T2): the office copy of the Alba's crew list, kept under the roof, the last name added in a girl's hand: ミラ; B, the pier end (by T3): carved on the last bollard, 「父さんには内緒 ミラ」; A, the quay: the lock keeper, his hand on the winch, says 「上からの命令だ。今夜は誰が来ても開けん。」; reward of exploring: in A, Mira's sea boots and bag gone from the net loft above the boat sheds, her empty hook beside his |
| Act in A | go into the harbour office by its ground floor, take the crew list of the Alba from the desk and give it to the lock keeper; he reads it, says 「ミラ……？」, and opens the gate himself |
| First plan | turn the winch of the gate: the lock keeper stands at it and stops the traveller with a hand. Give him anything else: he waves it away |
| B after | the gate rusted open; the Alba at her berth in the inner harbour, her side stove in on the rocks but afloat; her deck leads to the sea cave stair and the crypt; in the lock keeper's window a lamp |
| Ending | the Alba comes in by the light (5.4) |
| Reward clue | the Alba's log on her deck: 「灯台が消えていた。岩場を手探りで戻った。」 (for Q4) |
| Notebook | アルバ号はなぜ沈んだ? / 閘門は閉まっていた / 番人の娘が乗っていた |

### 8.3 Q2. Why could nobody get up?

| | |
|---|---|
| Picture in B | the stall stair, a covered stair that climbs under the houses from the market to the lanes, filled to its vault where the stone lintel of its portal fell; beside it, the rotted stub of a timber post; seen first from the east bend of the market |
| Clues | B, at the stair: the stub of the prop under the lintel; B, across the square: the arch of the market hall, whose lintel rests on a stone pier, stands; A, at the stair: the mason says 「ひびが入っててな。祭りが終わったら直す。それまでは木で持たせる。」; A and B, the harbour: pale stubs and black piles (what lasts; the lesson, not a clue); reward of exploring: in B, in the olive terraces, a garden wall the mason built in stone, standing, his mark on its cap |
| Act in A | push a stone block from the mason's pile (on the square, 4 m from the foot of the stair) under the lintel, against the jamb beside the timber prop (the stair stays open beside it); it is the thing `lintel block` of the town file: in A the block stands there, in B the fill is gone and the lintel stands; the mason looks, taps the block and says 「……それなら持つな。」 |
| First plan | push a crate of the fair's apples under it: in B the crate is rotted slats with rusted nails and a dark stain on the ground, and the lintel has fallen all the same (3.9) |
| B after | the lintel stands and the stall stair is open in B: the short way from the market to the lanes; the market hall's lamp is lit |
| Ending | the people climb the stair from the market in the storm (5.4) |
| Notebook | なぜ誰も上に逃げられなかった? / 階段が埋まっていた / 木の支えは十二年もたない |

### 8.4 Q3. Why was the bell silent?

| | |
|---|---|
| Picture in B | the bell hangs whole in its tower with no rope, the ringer's chair beside it; seen first from the lanes against the sky |
| Clues | B, the church square: a thick tarred rope, which has lasted twelve years, hangs from a cleat at the edge of the porch roof and lies across the square (the cloth of the bunting is gone), and the roof has no way up (the fair's timber steps are rotted away); A, at the porch: the fair's timber steps up to the flat roof, and a note on the foot of the steps 「鐘の綱 拝借 祭りの間」; A, the tower: the ringer says 「綱を祭りに貸しちまってな。返ってくるのは明日だ。」; reward of exploring: in B, in the crypt, the island's names of that night written on the wall by those who sheltered there, the ringer's among them |
| Act in A | go up the fair's timber steps to the porch roof, untie the rope at the gold cleat (the bunting comes down; it was to come down at the end of the fair anyway), carry the coil through the tower door, a few steps across the square, and tie it to the gold wheel of the bell |
| First plan | look for a way to ring the bell oneself: without its rope it cannot be rung. Give the rope to the man of the fair: he ties it up again |
| B after | the rope on the bell wheel; the church was the island's shelter that night, and its people kept it: its roof mended, its door open, candles lit |
| Ending | the bell rings in the storm and lanterns move up the island (5.4) |
| Notebook | 鐘はなぜ鳴らなかった? / 鐘の綱は祭りの飾りに使われていた |

Nobody minds the rope taken early: the fair is ending and the rope was to go back in the morning. The ringer's tally on the tower wall and his chair are stories, not clues. If Q3 is cut for time (8.7), the bell hangs with its rope in both moments, the picture and the porch steps are not made, and the notebook has three questions.

### 8.5 Q4. Why was the lighthouse dark?

| | |
|---|---|
| Picture in B | the dark lighthouse, seen from the first frame |
| Clues | B, the lamp room: the keeper's log, last entry: 「子を探しに降りた。灯は点けずに。夜明け、鐘楼の階段の下で見つけた。」; B, the crawl space: reached in B over a floor held by the lantern set down in A at the crates: a small blanket, the child's chalk drawings, a paper lantern with its candle burned out; A, the keeper's house: the child's room, a chalk map on the wall marked 「ひみつきち」 with the bell tower drawn; A, the market: the keeper asks everyone 「うちの子を見なかったか。灯りを持たせたんだが。」; A, at the crates: the child's paper lantern, gone out, and a small hand that shows when the lantern is set down (5.2); reward of exploring: the child's chalk marks round the island (7.7), the last one at the bell stair; reward clue: the Alba's log (Q1) |
| Act in A | the finale (5.2): give the light to the child at the crates |
| First plan | look for the child in the open; give the keeper the paper lantern: he takes it with a nod and goes on searching |
| B after | the ending (5.4) |
| Notebook | 灯台はなぜ消えていた? / 灯台守は子を探しに降りた / 子は暗いところで灯りを失くした |

The crawl space (built as a stone cellar under a grassed mound at the foot of the bell stair, a flight of steps that goes down from the cemetery path behind the church; the child is behind the crates across its doorway) is the one place where a clue is read in B through the circle of the lantern set down in A: in B the floor of the crawl space has fallen into the cellar under the bell stair, and the circle holds it. The crates of A are rotted in B, so the body enters in B. The child is not there in B; the traces are.

### 8.6 Small favours

Optional, each in one place and seen in B, none needed: the woman on the quay with a pot of bare earth and an olive seed (growth; in B an old olive by her lit door); a fisherman's boat hauled above the tide line (in B the boat on its slip); the weaver's washing taken in under her roof (in B the cloth kept). They are made after the four questions are played and judged.

### 8.7 The budget

The opening stations, the four questions, the finale, about 18 clues, about 10 stories and up to three favours. **Order of making:** the opening stations and Q1, then Q2, then the finale (Q4), then Q3. **When time is short, cut in this order:** the favours; the variants of the storm scene (the sweep stays); the opening to its first frame and one line; Q3 (its row of 5.4 goes with it). Q1, Q2 and the finale are never cut: they are the least that is a game with a reason to switch, a place to act and an end.

## 9. Environmental storytelling

The island tells its story in layers, each placed where a person would have left it. Nothing is told by text but the lines of the people, the marks they made, and the notebook.

### 9.1 Three layers of time

- **The evening (A).** The last hour of the fair: bunting across the church square, stalls being packed, nets drying, fair lights coming on, children running, a lit lamp in every window but the lighthouse. And the first signs of the storm (6.4).
- **The night (B, its marks).** The storm's path is still on the island: a tide line on the walls, salt where nothing grew, the wreck of the Alba, roofs torn on the windward side, trees leaning from the sea, the heap of the harbour.
- **The twelve years (B, the people who stayed).** Gardens dug in the ruins, a roof mended with boat timber, a bench put back, a grave kept, lamps in a few windows. In B the present is not only a ruin: it is a place where people went on living.

### 9.2 People, each a thread across the moments

Each person of the island is a thread: what he was doing that evening (A), what the storm did to him (B, the marks), and what became of him (B, the people who stayed). The threads are found by exploring, fill the people pages of the notebook, and end in the morning walk (5.5).

| Person | That evening (A) | Twelve years on (B) |
|---|---|---|
| The lock keeper | at his winch, under orders | his hut, his diary, a lamp lit only after Q1 |
| Mira | gone to sea on the Alba; her empty hook in the net loft | her name on the crew list and the bollard; after Q1, her boots on the Alba's deck |
| The mason | at the stall stair, his stone pile | his walls round the island, the ones in stone still standing |
| The ringer | in the tower without a rope | his tally, his chair; after Q3 the bell and the candles |
| The keeper and his child | the keeper searching the market; the child hiding | the log, the crawl space, the chalk marks; after the finale, the grown child at the light |
| The woman with the seed, the fisherman, the weaver | their small troubles (8.6) | their doors, lit or dark |

### 9.3 What lasts

Black piles stand in B and pale posts are stubs; tarred rope lasts and raw rope is gone; paper keeps under a roof. The island explains its own ledger before anyone speaks of it.

### 9.4 Left untold

Where the lantern came from, the name of the island, who the traveller is.

## 10. Guidance and immersion

The player must always know what the game asks and where to look next, without a marker and without pressing a key. The island leads first, with landmarks, light and sound; help is a last layer and is asked for.

### 10.1 Layers of goal

| Layer | The player asks | The game answers with |
|---|---|---|
| Far | Where does this end? | the dark lighthouse, in sight from the first frame |
| Question | What happened here? | a picture in B with no cause, seen from a reveal (10.2) |
| Near | Where can I go from here? | the island's leading lines: lit stairs, the line of the fair lights, a gap of sky between houses, an open door (10.2) |
| Clue | Where do I learn more? | the notebook's mark: there is more to find here (4) |
| Help | I am stuck | the lantern's embers and H, the map, the lens (10.3) |

### 10.2 Landmarks, beacons and the light that leads

- **Landmarks** (7.8) are placed so one is in view from every open place.
- **A beacon** is a place seen and not understood, at the start of a question: the wreck's mast, the buried stair, the ropeless bell, the dark lighthouse. It is part of the island, never a marker.
- **Light leads.** The eye goes to the brightest, warmest thing in a view, so the light is placed with the way: in A the low sun lights the streets that face west and the fair lights hang along the ways that lead somewhere; in B the warm windows of the people who stayed, the lamps and their reflections on the wet ground draw the eye from one place to the next. A lit door is open.
- **Openings lead.** A gap of sky at the top of a stair, an arch with light beyond it, a plank across a roof: each says "this way" without a word.

### 10.3 The lantern as compass

- **The embers** drift toward the nearest unread clue of the question most recently written in the notebook. They show only after 30 s without progress, and grow after 90 s: they point to a place to read, never to an act.
- **H, first press:** a warm beam sweeps the place for a few seconds. **H, second press,** after 90 s without progress: a frame round the nearest unread clue.
- Help never points at an act, a person or a thing to give, and can be turned off in the settings.

### 10.4 The map and the notebook

The map is ink on tracing paper (A warm, B cool), under a fog of the unknown that walking clears and overlooks lift. A place that a clue speaks of is drawn as a ring with a question mark once the clue is read, as rumours are in Outer Wilds. The notebook (4) is its second page. No fast travel and no corner minimap.

### 10.5 Marks of use

Gold in A means it can be used (a handle, a cleat, a desk with a paper on it). It is not an answer: many things are gold.

### 10.6 The first minute

The game starts in B on the pier, 8 m out from the quay, with the first frame fixed by the map (7.6), at the end of the opening (5.1): the town in front, the heap of wreck across the quay at the left, the sea stair at the right, and the dark lighthouse and the bell tower over the roofs; the mast of the Alba is a turn of the head to the west. After 8 s without switching the prompt says TAB SWITCH WORLD; after 40 s, M MAP. The first minute is tested uncoached: does the player see the lighthouse, switch at the heap, and ask why the lighthouse is dark?

### 10.7 The language of the world

| Sign | Means |
|---|---|
| a result with no cause in B | something was done, or left undone, in A |
| pale timber / black timber | raw, does not last / tarred, lasts |
| gold | it can be used |
| a wall with a top, up to a little over head height | it can be climbed (3.7, 7.4) |
| a person who looks at something | what troubles him |
| a lit window in B | something was kept; someone lives here |
| a chalk drawing | the child was here |
| the drift of the embers | a place to read, never an act |

### 10.8 Sound

A: harbour activity, gulls, the murmur of the fair at its end, music from the square fading, and under them a slow, long swell. B: rain on stone, water and timber and none under a roof; between the showers, dripping, wind, the sea, and the silence of a starry night. The switch, a refusal and the placing of the lantern are told apart by sound. The bell is a deep, clear tone the whole island hears. Music is sparse and tied to places: a theme at each reveal, a quiet one in the morning walk.

## 11. Limits and proof

The body's numbers are in `config/default.ini` and [Conventions](CONVENTIONS.md); the furthest gap from a sprint is measured by `tests/test_player.cpp` and held by `tests/reach.h`.

| Item | Required | Optional ways |
|---|---|---|
| Horizontal gap | none | 2.5 m |
| Heights | a step up to 0.45 m; a clamber up to 2.0 m with a top at least 0.5 m deep; nothing with a top between 2.0 and 2.6 m (7.4) | the same |
| What closes a way | higher than 2.6 m or without a top, or wider than the furthest jump by 0.5 m | |
| Switch in the air | never required | a few |
| A miss costs | a stair back or a wet step | the same |
| Slopes | streets 24 degrees, ramps 27, stairs 32 | |

**Proof by tests without a window or a GPU:**

- the checks of the plan (7.10), on paper;
- the route solver, with the intended and the maximal body: from the quay, with no question answered, every place, every clue marked as free and every act is reached in both moments; a clue marked as a reward is reached only after its question; no question needs another; no state loses a question;
- the ledger against an oracle on every combination of the five facts of a place;
- the things and the causal rule, the lantern's circle, the clamber, recovery places, guidance, the map, the first minute, the notebook, the maths of the light run as C++.

## 12. Order of work and acceptance

Each step is accepted at the four gates (0) before the next starts.

1. **The island on paper, at its size:** the net of 7 as data at 150 m by 120 m, with the height of every wall (7.4), the checks of 7.10 and the figure; the questions of 8 and the rewards of 7.7 as data with their checks. Approved by the author before any code.
2. **The island, blocked out whole:** the ground as a height field cut along contours; every lane, stair, terrace, roof and plank of the net; the shells of the houses on their lanes; the heap, the gate, the pier and the other things of the harbour; the hero and placed buildings as blockouts only where a question needs them; the clamber and the slide off tiled roofs in the body, with their tests. No look, no people, no text. Every place is reached by the route solver and then by the real body, in A and in B.
3. **The first picture:** the quay in B at the look of 6.10 (6.8). It fixes the look before the content grows.
4. **The questions, one at a time:** Q1 first (the harbour has its things and its marks), then Q2, then the finale (Q4), then Q3. Each adds its things, clues, people (stand, one line, take one thing), notebook lines and Japanese lines to the whole island, and is accepted before the next starts.
5. **The look:** the light, sky, water and weather of 6.3, 6.10 and 6.11 on the accepted island, district by district: the three hero buildings, then the placed buildings, then the standard houses.
6. **The films and the ending,** then **sound and the favours.**

Before step 4 goes past Q1, the blocked-out island is played by a new player uncoached: does the player see the lighthouse, switch at the heap, find two clues of Q1 and open the gate without help, and go somewhere no one told him to?

**Grades.** Only the first is needed to hand in.

| Grade | What is done | Use |
|---|---|---|
| 1 | steps 1 to 4 for Q1, Q2 and the finale; the quay in the final look; the Japanese lines; a short ending in the engine (about 20 s); a build that runs from a download; a video of 90 s | to hand in |
| 2 | Q3; the notebook's sketches; the rest of the look; sound | stronger |
| 3 | the full films of 5, the variants of the storm, the weather, the other hero buildings, the favours | if there is time |

Each grade is playable from the first frame to an ending.

## 13. Decisions

The decisions that hold now. How each came about is in the [Changelog](../CHANGELOG.md).

- **Two moments, one rule.** What is done in A is what twelve years make of it in B; nothing done in B changes A; B is computed from A by a short table (3.3, 3.9).
- **The knowledge lock.** The island is open from the start; the only key is what the player knows (3.4). Puzzles are questions about one evening.
- **Proof, not argument.** People of A change their minds only when given proof they can check; there are no dialogue choices (1.1).
- **An open island, not a road** (2026-12-03). A small island of six districts joined by a net of streets, stairs, roofs, shore paths and caves; what is seen can be reached; exploring is rewarded with views, stories, ways and clues (7).
- **A small island, built whole** (2026-12-04). The island is 150 m by 120 m and rises to 38 m. Nothing is drawn and not built: beyond the net there is only the sky, the sea and the mainland across it (principle 3, 7.9), and a picture shows only what the plan builds (0). The island is blocked out whole first and deepened one question at a time (12).
- **Four questions and a finale,** answered in any order (8).
- **The ending: a gift, not a twist.** The lantern is given to the lost child, so the cost of the game is the switch itself; the traveller is not revealed to be the cause of the disaster, because a traveller who changes the past that made him would break the causal rule (5).
- **The switch belongs to the lantern's owner** (2026-12-03): it works while the lantern is carried or set down by the traveller and ends when it is given (3.1, 3.2).
- **The clamber and heights that speak** (2026-12-03): ledges up to 2.0 m with a top are climbed and nothing with a top is built between 2.0 and 2.6 m; tiled roofs are not walked; the island is open without wall climbing (3.7, 7.4).
- **The opening and the ending are films in the engine** (2026-12-03): the opening about 30 s, the ending about 90 s, both skippable, built after the play (5).
- **The look: dreamy light on a painted world** (2026-12-03): backlight and rims, skies with depth, visible air, glow, reflections in B, warm against cool; B a night of passing showers and stars; readability never traded for mood (6.10, 6.11).
- **Guidance by the island first:** landmarks, beacons, light and openings that lead; the notebook and the map with rumours; embers and H only when asked or stuck (10).
- **How the work is done:** a frozen design changed only by an approved proposal, four gates before a push, map numbers in data, the island built whole and then deepened, one fact in one place (0).
- **The north lanes are Manarola's** (2026-12-04): their houses stand on the sea side only and the hill side is gardens and dry-stone walls, so the lighthouse is over every lane and a lane is a balcony over the sea; two flights of steps join the lanes, and the fallen house makes a third way in B. The ways are drawn by hand, not traced from contours, so the plan says where each way runs and the net is the same on every machine (7.2, 7.3).
- **The island as built** (2026-12-04): 133 m by 85 m, 37 m high; terrain as one solid height field with dry-stone terraces; every way drawn by hand with declared joins (38 ways), houses in lots on the side of the lane the plan says; sight lines and loops measured on the model (7.2, 7.3, 7.6, 7.10).
- **Every loop carries a layer, every dead end a reward** (2026-12-04): measured on the net: 10 loops, each with a way open in one moment only or a thing that differs; the dead ends are listed with their rewards (7.3, 7.7, 7.11).
- **The first frame is taken on the pier** (2026-12-04): the one place where the lighthouse, the bell tower, the heap and the mast of the Alba are all in view over the quay row (7.6, 10.6).
- **The content is cut for one maker** (2026-12-04): about 18 clues, about 10 stories, 6 views, 6 shortcuts, 3 dark places, 3 hero buildings; Q3 is made last and may be cut (8.4, 8.7); three grades, and the first is enough to hand in (12).
- **The acts differ and people do not tell the remedy** (2026-12-04): four kinds of act; a wrong try leaves its mark in B; what people made of raw timber is gone in B (principles 16 and 17, 3.9, 8.0).
- **The opening is about 15 s** (2026-12-04) and the first picture is made before the content grows (5.1, 6.8).

## 14. Open

- **Map v5: the island as platforms and walls (approved by the author 2026-12-04; built for the whole island, 7.12, except the finale).**
  - *Why.* Played in the game, the first blockout was a net of corridors on a soft height field: a slope where a wall should be, one street level, no roof or room that is a way, nothing to climb, eight things to find in the whole island, so the harbour was walked through in half a minute. The rules of 7.4 and 7.5 (heights that speak, the clamber, the roofs as a second street) cannot be built on corridors.
  - *What it is.* A district is a set of floors with their heights and the moments they are in; every join is one of 7.4 or a thing. The harbour and the market have it (7.12): the roofs and the rooms, the ruins of B, the ladder of crates, the raft and the mole, the upper hall, the orchard terraces, the fallen house of the market, and 76 things to find (they were eight). The paper plan (tools/map/plan) is made from the numbers and shapes of the game and checked on paper; the game's tests stand a body on every floor and flood to every find.
  - *Found on the way.* A lighthouse with a gallery hides its own lantern from the harbour below: from the first frame (46 degrees up) the line to the tip of the roof passes through the glass and the rail, so the test of the first frame aims at the shaft; the lighthouse had to be taller (18.4 m of stair, four turns) to keep a tower in view along the hall lane; a cottage 1.6 m higher than before hid the lighthouse from the east end of the hall lane (the sight lines count it). The slope of a way was measured per 0.5 m of its points, which are closer than that at a bend: a path claimed 32 degrees and was 50 at its tightest turn (now equal steps of the line, and every way within its grade on them); a road pinned at both ends overshot its end and fell back (now it goes one way); the hairpin of the mule road was walked by the test only because the test had no things: with the things of the town on (as in the game) a hairpin of legs 3 m apart stopped the body (now a wide turn). The office of 8.1 and 8.2 had a timber stair of A to its upper door, which lets a switch inside the upper room skip T2 (corrected in 8.1 and 8.2). The market hall had two gaps of 0.85 m beside its arch, which nobody saw until a floor was put over them. A way cut after another undermined it with its shoulder; a stair that ended 0.2 m short of a wall left a trench that the body could not cross.
  - *Not yet.* The finale of 5.2 to 5.5 (the held act, its cost, the staged ending, the morning walk: game code and films); the people do not turn or speak; the small favours of the fisherman's boat and the weaver wait for their acts; the plan of the island as a whole is held on paper for three districts only.
- **The net in numbers:** the 52 joins are within 0.22 m in height and are held to a step (0.45 m) by the checks; the ledges of the garden walls and the clamber places are not yet marked on the ground; the roofs of the lanes and their planks (7.3) are not yet in the net; the 10 loops have layer content that is only partly in the model (nets, washing lines, the well, chalk marks).
- **The clamber:** its time, its animation and how the camera follows it; whether walking into a ledge is enough on a gamepad or a key is wanted; the slide off a tiled roof, which must read as the roof's and not as a fault.
- **The notebook:** its look on the page, how a line is written, the sketches of the overlooks, and how the mark "there is more to find here" is placed so it helps without pointing.
- **Japanese text in the game:** the bitmap font of the overlay has no Japanese; a font of the needed glyphs is to be made (lines, notebook, films: a few hundred characters).
- **The people of A:** how they stand and turn, how a refusal reads without words, and how the lock keeper opening the gate is shown.
- **The finale:** whether the gift reads as a cost and not a punishment; whether the child's run up the road is played or shown; the length of the sweep (25 to 40 s).
- **The crawl space:** the size of the floor held by the circle.
- **The look:** the cost of each piece of 6.10 on the laptop; the rhythm of the showers of B; whether the falling stars are too much; concept paintings of the island (each marked mood only where it shows more than the plan).
- **The films:** how much of the opening is in-engine views and how much is still pictures; the boatman.
- **The favours:** which of the three are made.
- **The north face:** terraced gardens between the lower lane and the cliff, a vineyard under the cemetery and macchia on the steeper rock (2026-12-04); whether the gardens are walked (a path along a terrace) or only seen is for the play to say (7.9).
- **B is thinner than A:** B has three ways of its own (the east cove, half of the arch lane, the fallen house) and two loops of its own, against four ways and four loops of A alone; the fallen roofs of the lanes (7.5) are the next places that only B has.
- **Sight in the lanes:** 38% of the sampled points of the net see neither tower, most of them on the warehouse lane and in the borgo between houses; whether the openings, the light and the washing lines are enough to lead there is for the play to say.
- **B from A by labels:** whether the blockout of B is built from the blockout of A by the material of each part (raw timber gone, iron rusted, plants grown, a tide line), with only the heap, the wreck, the fallen houses and the trees placed by hand; it halves the work of B and puts the ledger into the game (KI-19), and needs the parts to carry a material.
- **Names:** the island stays unnamed; the child's name is said only in the last line.
