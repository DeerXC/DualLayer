# Design

The target design of DualLayer: what the game is and why it is built this way. The code as built is in [Architecture](ARCHITECTURE.md), the build and the checks by eye in [Build](BUILD.md), the rules of the code in [Conventions](CONVENTIONS.md), and what is done and what is open in the [Changelog](../CHANGELOG.md). This document says only what the design is now.

Section numbers of the mechanics (3), the look (6) and guidance (10) are kept from the earlier design because the code quotes them. Sections 4, 5, 7 and 8 were rewritten on 2026-12-03 for the island; a comment in the code that quotes one of them refers to the removed town and is corrected when its code is replaced (7.10).

## 0. How the work is done

This section binds every piece of work on the project. Work that does not follow it is not merged.

**Where to start.** Read in this order: this section; the decisions (13); the island (7); the four questions (8); the open items (14); the newest entry of the [Changelog](../CHANGELOG.md). What these say is the design; nothing else is (no chat, note or memory of an earlier discussion).

**Frozen.** Since 2026-12-03 these are frozen: the one rule and the causal rule (2, 3.3), the knowledge lock (3.4), the story (1.1), the island and its levels (7), the four questions and the finale (5, 8) and the look (6.9, 6.10). A frozen item changes only like this:

- a written proposal: what changes, why, and every section, place, question and test it touches;
- the author's approval, before any code or data is changed;
- the change, then the gates below;
- the decision recorded in 13 and the change in the Changelog.

Nothing frozen is changed in passing, and no idea is built to see whether it is liked: a picture or a paper check answers that first.

**Gates.** A change of the map, the questions or the code is pushed only when it has passed every gate, in order:

| Gate | Who | Passes when |
|---|---|---|
| Paper | the maker | the checks of the plan pass (11); a change of the plan is drawn and the author has seen the picture |
| Code | the maker | the full map check and the logic tests pass on the machine that pushes; no walked count goes down |
| Game | the author | the part is walked in the game with the real body, in A and in B, and a screenshot pair is kept |
| Push | the author | the three gates above passed; the commit follows the Git standard of the project |

A report of a gate says which commands were run, where, and their result; "should pass" is not a result.

**Data, not code.** The numbers of the map (places, heights, ways, clues, acts) live in the data of the plan, never as literals in the generator ([Conventions](CONVENTIONS.md), map numbers). A scheme that is replaced is removed with its code, data, checks and words; nothing of it is kept "in case".

**One part at a time.** The island is made by vertical slices (12): one part made complete (blockout, questions, play, look) and accepted before the next starts.

## 1. The game

DualLayer is a third-person 3D exploration puzzle without combat, set on one small harbour island at two moments:

- **A, the past:** the last calm evening before a great storm, the last evening of the autumn fair. Dusk, the sun low over the west, lamps lit, a flat sea with a long swell under it, the people of the island standing about their business. The lantern holds this evening still, so it has no clock.
- **B, the present:** the same island twelve years after the storm. Ruins under a cold moon and a fine steady rain, and everything the evening left alone grown, rotted or fallen.

The traveller carries a lantern. **Tab** moves the whole world between the two moments. What is done in the past is what twelve years make of it in the present, and never the other way.

**The game in one line: the present knows what happened; the past can still be changed.** B is the island that holds the answers (a diary, a carving, a wreck, a rotted stub). A is the island where something can still be done. The player reads the present, understands the evening, and acts in the past. Nothing is locked by a key or a door: every act of the game can be done in the first minute by a player who knows what to do (3.4). What the player gains is knowledge.

**The goal is in sight from the first frame:** over the harbour, at the top of the island, the lighthouse is dark, in B and in A. Every other lamp of the evening is lit. Why was the lighthouse dark on the night of the storm?

### 1.1 The story

The story is told by the island, by objects and by short lines of its people, in Japanese and without exposition. It is as short as it can be, so that every obstacle, person and object has a reason an ordinary person would accept (principle 11). Only the lantern is not ordinary. There is no villain: the storm is weather, and what failed was an evening of small, ordinary troubles.

**The island.** A rock in a bay, joined to the land by a causeway that is dry only at low tide. A harbour on its south side, the market above it, the lanes of houses on the shaded north side, the church and its bell tower on the west, and the lighthouse at the top. The traveller crossed the causeway at low tide, long after the storm.

**The night.** A great storm came out of the sea after nightfall. Four ordinary things went wrong, and each is one question of the game (8):

| Question | What went wrong | Why, in ordinary terms |
|---|---|---|
| Q1. Why did the Alba sink? | The fishing boat Alba came home in the dark and found the sea gate of the harbour shut. | The inner harbour was full of the fair's boats, and the harbourmaster had ordered the gate shut after dark. The lock keeper obeyed; he did not know his daughter Mira had signed on to the Alba that morning. |
| Q2. Why could nobody get up? | The stall stair from the market to the lanes was buried. | A cracked stone lintel over the stair had been propped with timber for the fair, to be mended after it. In the storm the prop gave way. |
| Q3. Why was the bell silent? | The church bell, the island's storm warning, was not rung. | Its rope had been lent to the fair to hang the bunting across the church square. The ringer was to have it back in the morning. |
| Q4. Why was the lighthouse dark? | The keeper was not at his lamp. | His child had gone to the fair and not come home. The child was hiding, afraid of the dark, in the crawl space under the bell stair; the keeper went down to search and left the lamp unlit. |

People fled uphill as best they could. The Alba and most of the harbour were lost; most people left the island. Twelve years on a few households live on the heights. No death is shown; what was lost is a boat, a harbour and a way of life.

**The lantern, the one impossible thing.** An old harbour lantern whose flame was lit on that last evening and has kept it ever since. Whoever carries it can step into the evening (Tab) and out again (3.1), and the evening stands still while the flame burns in it. B at the start is the present in which nothing was done; after an act, B is the present that follows from it. How the lantern came to the traveller is not told.

**The people of A.** Each stands where a person would stand at the end of a fair day: at a stall, a door, a post. The player never chases anyone. Each has one or two short lines and reacts to one thing that can be given (3.6). In B a few of them, twelve years older, stand where they can.

**Why the people listen.** The traveller never argues and has no dialogue choices. A person of the evening changes his mind only when he is given proof that he can check with his own eyes in A: the crew list from his own office, his own rope. The present tells the player what the proof is and where it lies; the act is to bring it to the right person.

**The ending.** The child is found and given the lantern; the keeper's lamp is lit; the storm comes, and the island keeps what the player's acts let it keep (5).

## 2. Principles

Every change is judged against these. A change that breaks one is not made.

1. **One rule.** Everything comes from the two moments: the switch, the lantern and the causal rule are three sides of it, and the only thing that happens between the moments is twelve years (3.9).
2. **Knowledge is the only key.** Every act can be done from the first minute; what is missing is understanding (3.4).
3. **Hard in the head, not in the hands.** No precise timing anywhere (limits in 11).
4. **Few acts per question.** One act in A, one or two switches; the rest is reading.
5. **Seen before reached.** The goal of each question is seen from afar before its answer is found.
6. **A goal in sight.** The dark lighthouse is in view from nearly everywhere.
7. **Free order.** The four questions are answered in any order. None needs another, and no act sends the player across the island to fetch a thing.
8. **Clues are a net, not a chain.** Every answer can be found in at least two places, so a missed clue never stops the game.
9. **Nothing that looks like a bug.** The body is never pushed out of a wall; a switch or pick-up into something solid is refused instead.
10. **Two states of one island.** Light and colour tell the moments apart at a glance; damage, materials and signs of use keep the difference readable without colour (6).
11. **Ordinary reasons.** Everything except the lantern has a reason an ordinary person would accept, and twelve years do only what twelve years really do.
12. **Explained in person.** The core is hand-written C++ small enough to explain line by line. The ledger of twelve years is a table and one function.
13. **A wrong try costs nothing.** A person offered the wrong thing refuses it with a gesture; every act can be undone until the finale.
14. **The island is the record.** No counter, list or score: what was changed is seen in B.

## 3. Mechanics

### 3.1 The switch

Tab moves the whole world between A and B; both moments are complete and walked whole. A switch into anything solid, or into water, is refused: the ripple opens and turns back. A jump may start in one moment and land in the other (the switch in the air). Holding Tab on the ground shows the other moment in a circle in the middle of the view without going there (3.8).

### 3.2 The lantern

The switch moves the player between the moments; the lantern keeps a piece of one moment in the other.

- The lantern is **set down in A only**. From then on a circle round it stays A in both moments: in B the world is the ruin except the circle, where a floor, a stair or a wall of A still stands. **Inside the circle the ledger of 3.9 has not run.**
- Picking the lantern up removes the circle. A pick-up that would leave the body inside something solid or on nothing is refused, like a switch.
- **In B the circle is dry** (6.11) and warm: the image the game is recognised by.
- **The circle is shown in A too:** a thin warm ring on the ground at its radius, so the player sees the area before the switch.
- E sets the lantern down, takes it up, or acts on what is in reach; the prompt names the one thing E does now (10.3).

The circle is a sphere of 3.5 m radius; there is one lantern, with no upgrades. It has three uses: **hold** (a floor of A kept standing in B: the pier end, the crawl space), **light** (a dark place of A, which holds only what is optional) and **gift** (the finale: it is given to the child, 5). After the gift there is no switch.

### 3.3 The causal rule

**What is done in A is what twelve years make of it in B. Nothing done in B changes A.**

| Done in A | In B |
|---|---|
| a gate opened | it stands open, the iron rusted as it was left |
| a stone pushed under a lintel | the lintel stands; a timber prop would have rotted and let it fall |
| a seed planted in soil in the sun | a tree |
| a crate of ballast pushed off the slip | its box has rotted and the stone lies where it stopped |
| a thing given to a person | what the person did with it, twelve years on |

- **Local and readable:** a cause and its trace are in the same place or in sight of each other.
- **A person is a thing of A.** What is given to him changes what he does in A; in B the result shows. Nothing said or done in B reaches A.
- **The body and what it carries** switch freely in both directions; the rule is about the world.

### 3.4 The knowledge lock

The island is locked by what the player knows, never by a key, a door or an item.

- **Everything can be reached from the start.** The spiral road (7.3) leads from the harbour to the lighthouse with no question answered, in either moment, switching only where the road itself asks it (the washing-line passage, 7.4); every act of the game is possible in the first minute.
- **The loop:** find a result with no cause in B; learn from B where and how the cause lies in A; act in A; switch and see B change. The "of course!" is always the same sentence: that is why it looks like this now.
- **An act needs knowledge, not luck.** An act is chosen so that a player who does not know cannot hit on it by trying things: the proof is an ordinary object among many, the person who needs it says nothing about it, the place is not marked. Anything given to the wrong person is refused at no cost, so trying is safe but slow.
- **Free order, no dependency.** No question needs another question solved. A question may give a clue to another (a reward), but every question has at least two clues that need nothing solved.

### 3.5 Traces

A trace is a result seen in B: a gate rusted open, a boat at her berth, a lintel that stands, a rope on a bell. A faint glow in the colour of the lantern marks one only when it would otherwise be missed (never gold: gold means use). From the lighthouse gallery the whole island is seen, so every change the player made is seen together.

### 3.6 Objects

Each object answers one question: what happens to it when the moment changes?

| Object | Rule |
|---|---|
| Wall or floor of one moment | exists in A (made by people: timber) or in B (left by the ruin: fallen masonry) |
| Ballast crate, stone block | pushed in A; a crate's box rots and its stone stays; a block stays |
| Timber | raw (pale) rots in the open; tarred (black) or sheltered lasts |
| Rope, canvas, paper | rot in the open, keep under a roof; tarred rope lasts |
| Wheel, lever, gate, winch | works in A; in B stuck as A left it |
| Seed | planted in A at soil in the sun; a tree in B |
| Person | a thing of A; takes the one thing his trouble asks for and refuses the rest |
| Mark (a carving, a sign, a tally, a diary) | the reading of the present: exists in B, sometimes also in A; never changes |
| Held thing | one small thing in the free hand (a paper, a coil of rope, a seed bag) |
| Lens | a tool of the player: it shows the other moment (3.8) and moves nothing |

Not used: free physics, throwing, timers, combat, dialogue choices, an inventory beyond the lantern and one held thing.

### 3.7 Player and camera

A third-person follow camera. The art of the character and lantern is in 6.7.

- **Movement with weight.** Walking is 4.4 m/s and Shift sprints at 6.7 m/s, without stamina; nothing requires sprinting. Full speed comes after about 0.12 s and a stop takes 0.07 s; the body leans into a start, back into a stop and into a turn at speed.
- **One jump, one height.** 1.5 m high, the top after 0.33 s and the landing after 0.63 s; the fall is 1.25 times stronger than the rise and eased in round the top, so there is no hinge and no float. Letting the key go changes nothing. Coyote time 0.08 s, jump buffer 0.12 s. The numbers are in \[player\] of the config.
- **Momentum.** In the air the body keeps its speed up to 4.6 m/s; the keys only bend it. The furthest gap from a sprint is 3.6 m (measured).
- **The island asks little of the jump.** The spiral road and the stairs are walked; a jump is needed only for a step of at most 1.2 m and, on optional ways, a gap of at most 2.5 m. The game is about the island, not about jumping.
- **Stairs are walked up without a jump** (a step of up to 0.45 m), and the view eases over them so a stair reads as a ramp.
- **Camera:** 3.8 m behind, pulled in when blocked; it lags a jump a little and follows stairs closely.
- **No climb.** A ledge is jumped onto or it is a wall.

### 3.8 The lens

Holding Tab looks into the other moment without going there: on the ground a hold of 0.2 s opens a circle in the middle of the view in which the other moment is drawn; a tap switches at the release; in the air Tab switches at once. It shows a place, never an answer, and is made from the two pictures the ripple already draws.

### 3.9 What twelve years do

**B is a function of A:** every time the moment changes, B is computed from the state of A by the rules below, and no history is kept. The rules are the same everywhere and each is something that really happens, so a player who knows how the world works can predict the present and one who does not can read it.

| Rule | In A | In B, twelve years on |
|---|---|---|
| Growth | a seed planted in soil that has sun | a tree of the seed's kind |
| Rot | raw timber, rope, canvas or paper in the open | gone: a stain, a stub, a line of rusted nails |
| Keeping | the same under a roof, or tarred | still there, grey, sound enough to hold |
| Rust | an iron mechanism: gate, winch, lever | stuck as A left it |
| Prop | a stone held up by timber | the timber has rotted and the stone has fallen; a stone held up by stone stands |
| Silt | water held or let run | a bank of silt behind a dam; a dry bed where it ran |
| Sea | anything below the line the storm's sea reached | salted ground; nothing grew |
| Keeper of things | a small thing given to a person | what the person did with it, at his place |

There is no other rule. The table is data (scene/Ledger.h): a row says that this stuff, at a place with these facts, becomes this, and the first matching row decides. The facts of a place are five, set by the map and never worked out by the game: soil, sun, a roof, a wall at the foot and the sea. Every combination is tested. A rule that no question uses is still the world's rule (silt shows only as dressing in B).

**What the ledger is not.** It is not a simulation: no timer and no growth to watch. The one time it is seen running is the ending (5.3).

## 4. Progress and the notebook

- **Four questions and a finale.** The questions of 1.1 are answered in any order (8). The finale (5) can be done at any time by a player who knows where the child is; what it leaves behind depends on the questions answered.
- **The notebook** (手帳) writes itself. Each question appears as a small drawing and one line in Japanese when its picture is first seen in B (the dark lighthouse is the first). Under it the notebook keeps what the player has found, as short observations in the traveller's hand, never as an answer or an instruction. A question that has an unread clue in a level the player has visited carries a small mark: there is more to find here. It is a page of the map (10.4), opened with the same key.
- **No counter.** No percentage, no list of tasks, no score. B and the view from the lighthouse are the record.
- **Recovery.** A fall or R returns the body to the last safe standing point in both moments.

## 5. The finale

The finale is one act and one walk: the lantern, carried since the first frame, is given to the lost child, and the child's light is what lights the lighthouse.

### 5.1 The act

In A the child (about eight) is in the crawl space under the bell stair (C4), behind the fair's crates: not seen, not heard, and not reachable by the body. The child's own little lantern has gone out; it lies beside the crates. The act: **set the traveller's lantern down at the crates.** The child sees the light and comes to the edge of the crates. E is held for two seconds (GIVE THE LIGHT), so it is never done by accident; the game saves just before it.

Nothing else draws the child out: a call does nothing (there are no calls), the child's toy lantern given to the keeper is taken with a nod and changes nothing, and the lantern set down anywhere else is not seen from the crawl space.

### 5.2 The cost

From the gift on there is no switch: Tab does nothing and the lantern's circle is gone. The game says this once, in the held prompt, before the gift. It is the one act that cannot be undone and the one cost of the game, paid by the one thing the player has carried since the first frame. After the ending the save before the gift can be loaded, so a player who gave the light early can go back and answer more questions.

### 5.3 The night and the twelve years

Staged, not played; about a minute, and a long press skips it.

- **The light goes up.** The child runs home up the lighthouse stair with the lantern. The keeper, searching in the market, sees the small light climbing the island and follows it. The great lamp is lit. The player walks up behind them, or the camera follows.
- **The storm.** Seen once from the lighthouse gallery: the swell, the wind, the rain, the sea up to the tide line that B shows on the walls. What happens depends only on the questions answered (Q4 is always answered by the finale):

| Answered | What the storm scene shows |
|---|---|
| Q1 | the Alba steers by the lighthouse and passes the open sea gate into the harbour |
| Q3 | the bell rings; lanterns move up the island |
| Q2 | the stall stair stands and the people climb it from the market |
| none | the lighthouse alone shines over a dark island |

- **The sweep.** The ripple of the switch leaves the lighthouse as a slow ring across the island, and the ledger is seen running at its front: inside, twelve years on; outside, the evening.
- **The morning.** Control returns on the quay in the light of a clear morning, in the present that follows from what was done. The rain has stopped for the first time.

### 5.4 The walk

The player may walk the whole present for as long as wished. Each person whose evening was changed stands at his place twelve years older and says one short line in Japanese that recalls the stranger of the fair without explaining it. At the top the keeper's child, now grown and the keeper of the light, stands at the lighthouse door. The last line of the game is the child's.

## 6. Art direction

### 6.1 Style and scope

**Simple forms, rich atmosphere.** A stylised island diorama: irregular rock, terraces, walls, rooflines, the bell tower and the lighthouse, in low- to mid-poly geometry with clear silhouettes. Geometry is added where it changes the outline, explains function or helps navigation.

### 6.2 Materials and surface detail

Stone in broad uneven courses; wood with grain along the plank (raw timber pale, tarred timber black in both moments, 3.9); plaster with broad variation; terracotta tile in related variants; brass, iron and verdigris only for functional details. Lamp glass is the one clear material, and a lit lamp is the warmest thing in any view.

### 6.3 Light, sky and distance

One sun or moon with sky and ground fill, plus the lamps of the island. The numbers are in \[lighting\] of the config.

- **The sun and the moon cast shadows; lamps do not.** A shadow is never black. The shadow box follows the camera on the texel grid, so shadows never crawl.
- **Every lit lamp is a light**, and flickers a little. In A the lanes are in the sun's shade and the lamps read against it; in B they are the only light but the moon.
- **The dark lighthouse is the one unlit lamp of A,** and its silhouette is held against the brightest sky in both moments.
- **No lamp is needed to read the route.** The route and every interaction read in moonlight alone; gold means use.
- **The light has a style as well as a physics:** hard tones of the sun, cool sky light in the shade, drifting cloud shadows, rim light, lamps in soft rings, painted stone, light rays, a haze that leans to the hue of the moment, and a grade. A plain view (L) shows the same light without them; the style never carries a rule.
- **Sky and distance:** a procedural gradient and restrained fog. The far shore and the sea beyond the bay are drawn on the sky, not modelled (7.8).

### 6.4 The same island at two moments

| | A: the evening | B: the ruin | B: changed by the player |
|---|---|---|---|
| Light | long amber sun, cool soft shade, golden haze | cool moonlight, deeper blue-grey shadow, low cold mist | the moon, with warm windows |
| Weather | still air, a flat sea with a long swell | a fine steady rain, a drip at every eave, wet stone | the same |
| Built surfaces | dry stone, whole doors and roofs, bunting, stalls | damp bases, grey wood, rust, selective roof damage | old stone with new timber and lime wash |
| People, boats | at stalls, doors and posts; boats moored | a few on the heights; the wreck of the Alba | the same people twelve years older; the Alba at her berth |
| Marks of the storm | none | a tide line and salt on the walls | the line stays |

Enough geometry is shared to recognise the same place at once, and in greyscale the moment must still read through silhouette, value, damage or signs of use.

**The signs of the storm in A.** A long swell under a clear sky, birds gone from the roofs, flags stiffening near the water, a band of cloud on the horizon. None is a warning a stranger could act on.

### 6.5 Level identity

Each level of the island has a language that houses, ground and planting follow: the harbour in fishermen's colours, tarred piles and nets; the market in mustard and red awnings, timber stalls and brass lamps; the lanes in pale lime wash and washing lines, cool and narrow; the church level in one warm stone; the summit in bare rock, grass and the white of the lighthouse. Growth follows moisture, soil and shelter. Nothing that looks usable leads nowhere.

### 6.6 Water

One stylised language for sea, harbour and pools: scrolling normals, stronger reflection at shallow angles, colour by depth, restrained foam. A is warmer and clearer, B deeper and cooler.

### 6.7 Character and lantern

The traveller is a slim hooded figure in a knee-long blue-grey cloak with an amber-ochre lining, a satchel and a strap, a lantern in the right hand, the same in both moments; the face is a dark void. The mesh is built on the CPU each frame from a pose, with no cloth solver and no clips. The lantern is the strongest warm accent, so nothing else on the figure is amber. Set down, it hangs from a small iron post with its glass at the centre of the circle. The child of the finale carries a small paper lantern of the same shape.

### 6.8 First playable art pass

The harbour first: the quay, the sea gate, the pier and the view up to the dark lighthouse. Paired A/B views from the same camera in colour and greyscale before the pass is extended.

### 6.9 One style for the whole island

References: the Ligurian coast (earth pigments in lime wash), Dubrovnik (one limestone, one tile family of several ages), Mont-Saint-Michel (one rock, one spiral, one summit) and Kiki's Delivery Service.

- **One stone** family in hue, differing in value; **lime wash in eight earth pigments,** one colour per house and never the neighbour's; **one tile in four ages.**
- **Accents on purpose:** shutters, awnings, balcony flowers; gold stays the one colour that means use.
- **Value before colour:** in greyscale the roof is darker than the wall and the street darker than the lightest wall.
- **B is derived from A, not chosen,** per material class; the lamps stay amber as the one warm thing.
- **Three tiers of detail:** silhouette from 50 m, the rhythm of a facade at 10 to 30 m, sills and lamps under 5 m; tier 3 is spent on the hero buildings and the places of the questions.

### 6.10 Look development: painted, warm against cool

The look is painted: soft hand-painted surfaces, crisp silhouettes, ornament where the eye rests (the hero buildings of 7.6; standard houses plain; far houses volumes). An ink line is drawn only on silhouettes against the sky and on the edges of walkable ground. A study passes at about 70 % of the concept paintings in composition, colour and silhouette and at 100 % in readability. References: Dubrovnik, Valletta, Porto, Mont-Saint-Michel and Taormina for the island; Karnaca (Dishonored 2), Stormveil (Elden Ring), Zelda and Piltover (Arcane) for the way a place is painted and read. Banners carry simple shapes (a box, a column, a sphere), never borrowed heraldry.

**Colour.** In A the lit face is peach orange and the shadow lavender, with the distance cooler and paler by a hue shift. In B the lit face is silver blue, the shadow indigo, and the only warm in the view is lamps and windows.

**The traveller's cloak does not change with the layer;** the ripple lifts the hem like a gust as its front crosses the body.

**The kit.** A house is made of parts (roof, balcony, awning, shutters, pots, lamp, heaps), and the part is the unit B changes. A part in front of a wall is never between 1.2 m and 3.0 m high.

### 6.11 Rain in B

The two moments are told apart by more than hue: A is the held evening, warm and still; B is the present and it moves. Drops live in the world and are drawn in the ink line; the shadow map of the moon is the shelter map of the rain; the circle of the lantern is dry. The rain never changes a solid or a rule, never falls in A, and stops in the ending, so the whole game is under rain and the ending is the first dry morning.

### 6.12 Buildings as volumes

Relief of 8 cm or more is geometry; paint is for what is under it. A window is an opening through a wall 0.5 m thick with a sloped sill, a lintel and set-back sashes; eaves stand out; roofs are laid in rows of tiles.

| Class | Which | How it is made |
|---|---|---|
| Hero | seven (7.6) | written by hand, with its own wear in each moment |
| Standard | the rest of the near island | a grammar of the facade: storeys, bays, windows, balcony, roof, ground-floor use and loss in B as parameters |
| Far | beyond about 30 m | a box with a roof, a cornice and a grid of windows |

Loss in B is an operation: a house takes a damage level from 0 to 5. The hero house of the earlier study cost about 4,800 triangles and a standard house about 3,300.

## 7. The map

### 7.1 One island, one spiral

[The island: plan](images/island/island_plan.png)

The island is a rock about 190 m by 150 m that rises to 42 m. One road winds up it in a spiral, about one and a quarter turns, from the harbour on the south to the lighthouse at the top. The model is Mont-Saint-Michel: the goal is the summit, the summit is seen from everywhere, and the way up is one road that every part of the island lies on.

- **Never lost.** Looking up, the lighthouse; looking down, the harbour. Direction is free.
- **Free and connected.** The spiral road is open from end to end from the start; once, in the lanes, it asks for a switch half way (7.4). Between its turns, short ways (stairs, a ladder, a slide of rubble, a sea cave) join the levels; some exist in one moment only and some open when a question is answered. Every level is a loop.
- **No doors as locks.** The only things that close a way are things an island has on such an evening or after such a storm (7.4).
- **Strong sight lines.** The island is small, so nearly every place sees a place of another question: the wreck from the market, the bell tower from the lanes, the harbour from the west balcony.

### 7.2 The levels

| Level | Ground (m) | Side | What is there | Question |
|---|---|---|---|---|
| Harbour | 0 to 4 | south | the quay (start), the sea gate and the lock keeper, the harbour office, the pier, the slipway, the warehouse lane; the causeway | Q1 |
| Market | 6 to 14 | east | the head of the sea stair, the market square and stalls, the market hall, the stall stair, the east bend | Q2 |
| Lanes | 16 to 24 | north | the north lane, the keeper's house, the well court, the washing-line passage, the terrace garden | (Q4 clues) |
| Church | 26 to 32 | west | the church square with the bunting, the church and its crypt, the bell tower and the ringer, the bell stair and its crawl space, the west balcony | Q3, Q4 |
| Summit | 36 to 42 | middle | the lighthouse, its lamp room and gallery | (Q4 clues, finale) |

The lanes are on the north side of the rock, so in A they are in cool shade under the low western sun, and the church and the west balcony face the sunset.

### 7.3 The places and the ways

The places of the plan (the figure of 7.1). A way is one of: **road** (the spiral, both moments, always open), **stair**, **short** (a way between levels with a condition).

| Id | Place | Note |
|---|---|---|
| H1 | the quay | the start, in B; first frame (10.6) |
| H2 | the sea gate | the gate of the inner harbour and the lock keeper's hut; Q1 |
| H3 | the harbour office | the crew list on the desk (A), its copy under the roof (B) |
| H4 | the pier end | the lantern taught (T3); a clue of Q1 |
| H5 | the slipway | the ballast crate (T2) |
| H6 | the warehouse lane | the road leaves the harbour eastward |
| K1 | the Alba's berth | in B after Q1: the moored Alba, her deck and the sea cave stair |
| M1 | the head of the sea stair | reveal 1 |
| M2 | the market square | the stalls; the keeper of the lighthouse searching (A) |
| M3 | the market hall | its arch on a stone pier (a clue of Q2) |
| M4 | the stall stair | Q2; the mason and his pile of stone blocks at its foot |
| M5 | the east bend | the open sea to the east; the road turns north |
| L1 | the north lane | the head of the stall stair |
| L2 | the keeper's house | the child's room (Q4 clues) |
| L3 | the well court | a dead end with the view down the north cliff (reveal 2) |
| L4 | the washing-line passage | a switch half way (7.4) |
| L5 | the terrace garden | the timber ladder (A) |
| C1 | the church square | the bunting (Q3) |
| C2 | the church and crypt | the end of the sea cave stair |
| C3 | the bell tower | the ringer (Q3) |
| C4 | the bell stair and crawl space | the child (Q4, the finale) |
| C5 | the west balcony | reveal 3 |
| S1 | the lighthouse | the lamp room, the keeper's log (B), the gallery (reveal 4) |

| Way | Kind | Moments |
|---|---|---|
| H1 to H5 to H6 to M2 to M3 to M4 to M5 to L1 to L2 to L3 to L4 to L5 to C1 to C2 to C5 to S1 | road (the spiral) | always open; at L4 half in A and half in B |
| H1 to M1 to M2 | the sea stair | both |
| H1 to H2, H1 to H3 to H4 | the quay and the pier | both (the pier end only by the lantern in B) |
| M4 to L1 | the stall stair | A always; B only after Q2 |
| M1 to H5 | a slide of rubble, one way down | B only |
| L5 to C1 | a timber ladder up the terrace wall | A only (rotted in B) |
| L3 to C4 | the fallen house: a ramp of rubble up to the bell stair | B only |
| C4 to C3 | the bell stair | both |
| K1 to C2 | the deck of the Alba, then the sea cave stair up to the crypt | B only, after Q1 |

The spiral road from the quay to the lighthouse is about 380 m (about 90 s of walking); the shortest way by the short ways is about 200 m. 23 places in all.

### 7.4 What closes a way

Only what an island has on the evening of a fair before a storm (A) or twelve years after it (B):

| Moment | Closed by |
|---|---|
| A | the sea gate shut for the night; nets hung to dry across a passage; crates and stalls of the fair; the high tide over the causeway and the sea cave |
| B | the heap of wreck on the quay; fallen houses; the buried stall stair; a rotted ladder; a pier end gone |

**Every level has a place where the moments must be crossed.** The washing-line passage (L4) is closed by nets in A at its west end and by a fallen house in B at its east end, so it is walked half in one moment and half in the other; the heap on the quay (B) teaches the switch; the pier end needs the lantern; the stall stair and the ladder are each open in one moment only.

### 7.5 Reveals

A reveal is a framed view after a tight place, showing at least two places of other questions.

| Reveal | From | Shows |
|---|---|---|
| 1 | the head of the sea stair (M1) | the harbour, the wreck of the Alba (B) or the empty sea (A), the dark lighthouse above |
| 2 | the well court (L3) | the open sea to the north, the band of cloud of the storm (A) |
| 3 | the west balcony (C5) | the harbour, the market and the bell tower, in the sunset (A) |
| 4 | the lighthouse gallery (S1) | the whole island in both moments: every change the player made |

### 7.6 Hero buildings

Seven, written by hand (6.12): the sea gate with the lock keeper's hut, the harbour office, the market hall, the stall stair under its lintel, the keeper's house, the church with the bell tower, the lighthouse. Every other house is standard or far. Each hero building is drawn in A and B before it is modelled.

### 7.7 Dead ends

Every dead end gives something: a view (the well court), a clue (the pier end, the crypt), or a story (the child's room).

### 7.8 What is drawn and not reached

The bay, the far shore with its hills and a second lighthouse across the water, the open sea and the causeway beyond the harbour are drawn for what the player sees of them: no collision, no route. The far shore and the sky are one painted backdrop; the sea is one plane with the water shader. In B rain and fog close the distance; in A the low sun puts the far shore in silhouette. This keeps the cost of the view low.

### 7.9 Rules of the plan

The plan is data, held to checks that fail the paper gate:

- the spiral road is walked end to end by the real body with no question answered (switching only at L4), and every place is reached from the quay with no question answered;
- every act of 8 can be done with no question answered;
- every question has at least two clues reached with no question answered;
- no question needs another;
- every level has at least one loop and one place where the moments must be crossed;
- every dead end gives something;
- every reveal sees what it shows, and the first frame sees the dark lighthouse in both moments (rays);
- no stretch of road longer than 40 m without a place, a view or a clue;
- nothing leads off the island: the causeway is walked only to its first bend, where the tide ends it in A and a washed-out span in B.

### 7.10 The town still in the game

Until the island is built, the game loads the walled town of 2026-12-02 (its sea gate, heap and lamps of a signal mast) made by the map tool from the plan of the old design. That plan, its 26 puzzle cards, its three keepers and keys, the signal mast and the Rock are removed from the design. Their code and data (tools/map/map\_graph.py, puzzle\_cards.py, puzzle\_view.py, landmarks.py, the town of town\_view.py, scene/Emblems.h and the tests that hold the old town's numbers) are removed together when the first slice of the island replaces them (12), not before, so that the game always has a town to load.

## 8. The four questions

Every question is written the same way: the picture in B that asks it, the clues (where and in which moment), the act in A, the first plan that fails and why, what B shows after, what it adds to the ending, and what the notebook writes. The lines are the Japanese of the game.

### 8.0 The design language

- **One sentence.** In B there is a result with no cause; B also says where the cause lies; in A it is acted on once. The answer is always: that is why it looks like this now.
- **Four kinds of act, one per question:** bring proof to a person (Q1), apply a rule of twelve years (Q2), give back what was lent (Q3), give the light (Q4). No question is another one again.
- **The act is small, the reading is large.** One act in A; the rest of a question is finding and understanding.
- **The first plan fails for an ordinary reason** that B shows, and costs nothing.
- **Seen first.** The picture of each question is seen from a reveal before it is reached.

### 8.1 The opening: the harbour teaches the loop

The harbour teaches the game before the questions widen, in any order, with nothing forced. Portal's rule holds: one idea at a time, taught where it is safe, then turned.

| Station | The one idea | What the player does |
|---|---|---|
| T0. The first frame | what the game asks | in B on the quay: the dark lighthouse at the top of the island, the mast of a wreck in the harbour, the heap of wreck across the quay |
| T1. The switch | Tab | the heap closes the quay in B only; in A the quay is clear and the fair is on |
| T2. The causal rule | an act in A shows in B | in A a crate of ballast on the slipway is pushed into the shallows; in B its stone is a step up to the upper door of the harbour office, whose ground floor is blocked by a fallen beam; inside, under the roof, the office copy of the Alba's crew list has kept (a clue of Q1) |
| T3. The lantern | the circle of A held in B | the last 4.6 m of the pier are gone in B (more than the sprint jump); the lantern set down in A holds them; at the end, a carving on the last bollard (a clue of Q1) |
| T4. The first question | read in B, act in A | Q1 is the first full loop, and the nearest |

The pale stubs and black piles of the harbour are the first lesson of what lasts; nothing explains them.

### 8.2 Q1. Why did the Alba sink?

| | |
|---|---|
| Picture in B | the mast of the Alba out of the water just outside the sea gate; the gate rusted shut |
| Clues | B, the lock keeper's hut (H2): his diary, last page: 「あの晩、閘門は開けなかった。上の命令だった。ミラがあの船に乗っていたとは。」; B, the harbour office (H3, by T2): the office copy of the Alba's crew list, kept under the roof, the last name added in a girl's hand: ミラ; B, the pier end (H4, by T3): carved on the last bollard, 「父さんには内緒 ミラ」; A, the quay: the lock keeper says 「上からの命令だ。今夜は誰が来ても開けん。」 |
| Act in A | take the crew list of the Alba from the harbour office desk and give it to the lock keeper; he reads it, says 「ミラ……？」, and opens the gate himself |
| First plan | turn the winch of the gate: it is chained and locked with his key. Give him anything else: he waves it away |
| B after | the gate rusted open; the Alba at her berth in the inner harbour, her side stove in on the rocks but afloat; her deck leads to the sea cave stair (K1 to C2) |
| Ending | the Alba comes in by the light (5.3) |
| Reward clue | the Alba's log on her deck: 「灯台が消えていた。岩場を手探りで戻った。」 (for Q4) |
| Notebook | アルバ号はなぜ沈んだ? / 閘門は閉まっていた / 番人の娘が乗っていた |

### 8.3 Q2. Why could nobody get up?

| | |
|---|---|
| Picture in B | the stall stair (M4) buried under a fallen stone lintel; beside it, the rotted stub of a timber post |
| Clues | B, at the stair: the stub of the prop under the lintel; B, across the square: the arch of the market hall, whose lintel rests on a stone pier, stands; A, at the stair: the mason says 「ひびが入っててな。祭りが終わったら直す。それまでは木で持たせる。」; A and B, the harbour: pale stubs and black piles (what lasts) |
| Act in A | push a stone block from the mason's pile at the foot of the stair under the lintel, beside the timber prop |
| First plan | push a crate of the fair's apples under it: in B the crate has rotted away and the lintel has fallen all the same |
| B after | the lintel stands and the stall stair is open in B: the short way from the market to the lanes |
| Ending | the people climb the stair from the market in the storm (5.3) |
| Notebook | なぜ誰も上に逃げられなかった? / 階段が埋まっていた / 木の支えは十二年もたない |

### 8.4 Q3. Why was the bell silent?

| | |
|---|---|
| Picture in B | the bell hangs whole in its tower with no rope; the ringer's chair beside it |
| Clues | B, the church square (C1): across the square, among the rags of the bunting, a thick tarred rope that has lasted twelve years (tarred rope keeps); B, the tower (C3): the ringer's tally on the wall, the last mark the day before the storm; A, the bunting post: a note of the fair 「鐘の綱 拝借 祭りの間」; A, the tower: the ringer says 「綱を祭りに貸しちまってな。返ってくるのは明日だ。」 |
| Act in A | untie the rope at the gold cleat of the bunting post (the bunting comes down) and give the coil to the ringer |
| First plan | look for a way to ring the bell oneself: without its rope it cannot be rung. Give the rope to the man of the fair: he ties it up again |
| B after | the rope on the bell; the church was the island's shelter that night, and its people kept it: its roof mended, its door open, candles lit |
| Ending | the bell rings in the storm and lanterns move up the island (5.3) |
| Notebook | 鐘はなぜ鳴らなかった? / 鐘の綱は祭りの飾りに使われていた |

### 8.5 Q4. Why was the lighthouse dark?

| | |
|---|---|
| Picture in B | the dark lighthouse, seen from the first frame |
| Clues | B, the lamp room (S1): the keeper's log, last entry: 「子を探しに降りた。灯は点けずに。夜明け、鐘楼の階段の下で見つけた。」; B, the crawl space (C4): reached in B over a floor held by the lantern set down in A at the crates: a small blanket, the child's chalk drawings, a paper lantern with its candle burned out; A, the keeper's house (L2): the child's room, a chalk map on the wall marked 「ひみつきち」 with the bell tower drawn; A, the market (M2): the keeper asks everyone 「うちの子を見なかったか。灯りを持たせたんだが。」; A, at the crates: the child's paper lantern, gone out; reward: the Alba's log (Q1) |
| Act in A | the finale (5.1): set the lantern down at the crates under the bell stair and give it to the child |
| First plan | look for the child in the open; tell the keeper (there is nothing to say); give the keeper the paper lantern: he takes it with a nod and goes on searching |
| B after | the finale (5.3) |
| Notebook | 灯台はなぜ消えていた? / 灯台守は子を探しに降りた / 子は暗いところで灯りを失くした |

The crawl space is the one place where a clue is read in B through the circle of the lantern set down in A: the floor of the crawl space fell into the cistern below in B, and the circle holds it. The crates of A are rotted in B, so the body enters in B. The child is not there in B; the traces are.

### 8.6 Small favours

Optional, each in one place and seen in B, none needed: the woman on the quay with a pot of bare earth and an olive seed (growth; in B an old olive by her lit door); a fisherman's boat hauled above the tide line (in B the boat on its slip); the weaver's washing taken in under her roof (in B the cloth kept). They are made only after the four questions are played and judged.

### 8.7 The budget

The opening (5 stations), four questions, the finale and up to three favours. About 15 clues in all. When time is short: the favours go first, then the storm scene of 5.3 (the sweep stays).

## 9. Environmental storytelling

- **The last evening of the fair.** In A bunting across the church square, stalls in the market, nets drying, a lit lamp in every window but the lighthouse; in B what survived, broke or was kept.
- **The questions are seen from far:** the wreck from the sea stair, the buried stair from the east bend, the ropeless bell from the lanes, the dark lighthouse from everywhere.
- **What lasts.** Black piles stand in B and pale posts are stubs, so the island explains its own ledger before anyone speaks of it.
- **Left untold:** where the lantern came from, the name of the island, who the traveller is.

## 10. Guidance and immersion

The player must always know what the game asks and where to look next without pressing a key. Nothing is written but the lines of the people and the notebook. The environment explains before any help is added.

### 10.1 Layers of goal

| Layer | The player asks | The game answers with |
|---|---|---|
| Far | Where does this end? | the dark lighthouse, in sight from the first frame |
| Question | What happened here? | a picture in B with no cause, seen from a reveal |
| Clue | Where do I learn more? | the notebook's mark: there is more to find here |
| Help | I am stuck | the lantern's embers and H, the map, the lens |

### 10.2 Beacons

A beacon is a place seen and not understood, at the start of a question: the wreck's mast, the buried stair, the ropeless bell, the dark lighthouse. It is part of the island, never a marker.

### 10.3 The lantern as compass

- **The embers drift (always on)** toward the nearest unread clue of the question most recently written in the notebook: they point to a place to read, never to an act.
- After 30 s without progress the drift grows.
- **H, first press:** a warm beam sweeps the place for a few seconds. **H, second press,** after 90 s without progress: a frame round the nearest unread clue.
- Help never points at an act, a person or a thing to give.

### 10.4 The map and the notebook

The map is ink on tracing paper (A warm, B cool), under a fog of the unknown that walking clears and reveals lift. A place that a clue speaks of (the harbour office, the crawl space) is drawn as a ring with a question mark once the clue is read, as rumours are in Outer Wilds. The notebook (4) is its second page. No fast travel and no corner minimap.

### 10.5 Marks of use

Gold in A means it can be used (a handle, a cleat, a desk with a paper on it). It is not an answer: many things are gold.

### 10.6 The first minute

The game starts in B on the quay with the first frame fixed by the map: the heap of wreck across the quay, the mast of the Alba in the harbour and the dark lighthouse at the top of the island. After 8 s without switching the prompt says TAB SWITCH WORLD; after 40 s, M MAP. The first minute is tested uncoached: does the player see the lighthouse, switch at the heap, and ask why the lighthouse is dark?

### 10.7 The language of the world

| Sign | Means |
|---|---|
| a result with no cause in B | something was done, or left undone, in A |
| pale timber / black timber | raw, does not last / tarred, lasts |
| gold | it can be used |
| a person who looks at something | what troubles him |
| a lit window in B | something was kept |
| the drift of the embers | a place to read, never an act |

### 10.8 Sound

A: harbour activity, gulls, the murmur of the fair at its end, and under them a slow, long swell. B: rain on stone, water and timber and none under a roof, wind, dripping, no gulls. The switch, a refusal and the placing of the lantern are told apart by sound. The bell is a deep, clear tone the whole island hears.

## 11. Limits and proof

The body walks at 4.4 m/s (6.7 sprinting) and jumps 1.5 m in 0.63 s; the furthest gap from a sprint is 3.6 m, measured by tests/test\_player.cpp and held by tests/reach.h; there is no climb (3.7).

| Item | Required | Optional ways |
|---|---|---|
| Horizontal gap | none | 2.5 m |
| Step up | 1.2 m | 1.3 m |
| Switch in the air | never required | a few |
| A miss costs | a stair back or a wet step | the same |
| Slopes | roads 24 degrees, ramps 27, stairs 32 | |

**Proof by tests without a window or a GPU:**

- the checks of the plan (7.9), on paper;
- the route solver, with the intended and the maximal body: from the quay, with no question answered, every place, every clue marked as free and every act is reached in both moments; a clue marked as a reward is reached only after its question; no question needs another;
- the ledger against an oracle on every combination of the five facts of a place;
- the things and the causal rule, the lantern's circle, recovery places, guidance, the map, the first minute, the maths of the light run as C++.

## 12. Order of work and acceptance

1. **The island on paper:** the plan of 7 as data with the checks of 7.9 and the figure; the questions of 8 as data (places, clues, acts, results) with their checks. Approved by the author before any code.
2. **Slice a, the harbour:** blockout walked by the body; the old town and its code removed (7.10); T0 to T3 and Q1 in the game, with the people of A (stand, one line, take one thing), the held thing and the notebook's first page; played; then the look of 6.10.
3. **Slice b, the market and the lanes:** Q2 and the clues of Q4 in the lanes.
4. **Slice c, the church and the summit:** Q3, the crawl space, the lighthouse and the finale.
5. **The ending:** the storm scene, the sweep, the morning walk.
6. **Sound, text and favours:** the sound of 10.8, the lines in Japanese, up to three favours.

Each slice is accepted at the four gates (0) before the next starts. Before slice b, the harbour is played by a new player uncoached: does the player switch at the heap, find two clues of Q1 and open the gate without help?

## 13. Decisions

The decisions that hold now. How each came about is in the [Changelog](../CHANGELOG.md).

- **Two moments, one rule.** What is done in A is what twelve years make of it in B; nothing done in B changes A; B is computed from A by a short table (3.3, 3.9).
- **The knowledge lock** (2026-12-03). The island is open from the start; every act can be done in the first minute; the only key is what the player knows (3.4). Puzzles are questions about one evening.
- **Proof, not argument** (2026-12-03). People of A change their minds only when given proof they can check; there are no dialogue choices (1.1).
- **The island** (2026-12-03). A small island of five levels on one spiral road, about a quarter of the size of the walled town it replaces: 23 places and seven hero buildings instead of 69 places and about fifteen (7).
- **Four questions and a finale** (2026-12-03), answered in any order (8); the keepers, keys, signal mast, Rock and tower of the earlier design are removed.
- **The ending: a gift, not a twist** (2026-12-03). The lantern is given to the lost child, so the cost of the game is the switch itself; the traveller is not revealed to be the cause of the disaster, because a traveller who changes the past that made him would break the causal rule and the clarity of the game (5).
- **Guidance without words:** a goal in sight (the dark lighthouse), beacons, the embers pointing to places to read, H, the map with rumours, the notebook, the lens (10).
- **The look:** painted surfaces with crisp silhouettes and a line only on skylines and walkable edges, warm light against cool shadow; B derived from A; rain in B only (6).
- **How the work is done:** a frozen design changed only by an approved proposal, four gates before a push, map numbers in data, vertical slices (0).

## 14. Open

- **The notebook:** its look on the page, how a line is written, and how the mark "there is more to find here" is placed so it helps without pointing.
- **Japanese text in the game:** the bitmap font of the overlay has no Japanese; a font of the needed glyphs is to be made (the lines and the notebook are a few hundred characters).
- **The people of A:** how they stand and turn, how a refusal reads without words, and how the lock keeper opening the gate is shown.
- **The finale:** whether the gift reads as a cost and not a punishment; whether the child's run up the stair is played or shown; the length of the sweep (25 to 40 s).
- **The crawl space:** the size of the floor held by the circle and whether the lantern set down for the clue in B is confused with the act of the finale in A (the held prompt is the guard).
- **Sizes in play:** the island's dimensions, the spiral's grade and the length of each short way, tuned on the blockout.
- **The favours:** which of the three are made.
- **The look:** the exact sun and lamps of A; whether B is too grey or too blue; the cost of the rain; the budget of the hero buildings.
- **The ledger needs rows** for rope (tarred keeps, raw rots), paper (keeps under a roof) and a crate of produce (rots away, leaves nothing), with their tests, before Q1 to Q3 are built.
- **Names:** the island stays unnamed; the child's name is said only in the last line.
