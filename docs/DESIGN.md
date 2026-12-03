# Design

The target design of DualLayer: what the game is and why it is built this way. The code as built is in [Architecture](ARCHITECTURE.md), the build and the checks by eye in [Build](BUILD.md), the rules of the code in [Conventions](CONVENTIONS.md), and what is done and what is open in the [Changelog](../CHANGELOG.md). This document says only what the design is now. The numbers of section 3 are stable and may be quoted by the code; the other sections were renumbered on 2026-12-03.

## 0. How the work is done

This section binds every piece of work on the project. Work that does not follow it is not merged.

**Where to start.** Read this section, the decisions (13), the map (7), the puzzles (8), the open items (14) and the newest entry of the [Changelog](../CHANGELOG.md). What these say is the design; nothing else is (no chat, note or memory of an earlier discussion).

**The compact town replaces the large town.** On 2026-12-03 the design of the large town (map v3: three districts, three keepers and their keys, a signal mast, 69 places and 26 puzzle cards) was replaced by the compact town of this document. Where an older text, picture, data file or test disagrees with this document, this document holds, and the older thing is replaced or deleted when the part it belongs to is rebuilt (12). The old design is kept only in the git history.

**Frozen.** The design is frozen since 2026-12-03: the rule (2, 3.3), the story (1.1), the structure of the town (7.2 to 7.6), the six puzzles and their places (8.2), the look (6) and the order of work (12). A frozen item changes only like this:

1. a written proposal: what changes, why, and every section, place, puzzle and test it touches;
2. the author's approval, before any code or data is changed;
3. the change, then the gates below;
4. the decision recorded in 13 and the change in the Changelog.

Nothing frozen is changed in passing, and no idea is built to see whether it is liked: a picture or a paper check answers that first.

**Gates.** A change of the map, the puzzles or the code is pushed only when it has passed every gate, in order:

| Gate | Who | Passes when |
|---|---|---|
| Paper | the maker | `python tools/dlmap.py check` passes; a change of the plan or a puzzle is drawn and the author has seen the picture |
| Code | the maker | `python tools/dlmap.py check --full` and the logic tests (`tests\run_tests.ps1` in a Developer PowerShell for VS, or `python tools/run_tests.py` with g++ or clang++) pass on the machine that pushes |
| Game | the author | the part is walked in the game with the real body, in A and in B, and a screenshot pair is kept |
| Push | the author | the three gates above passed; the commit follows the Git standard of the project |

A report of a gate says which commands were run, where, and their result; "should pass" is not a result.

**Data, not code.** The numbers of the map live in data (`tools/map/town_spec.py` when the compact town is built), never as literals in the generator. A scheme that is replaced is removed with its code, data, checks and words.

**One part at a time.** The town is made by vertical slices (12): one part made complete (blockout, puzzles, play, look) and accepted before the next starts.

## 1. The game

DualLayer is a third-person 3D exploration puzzle without combat, set in one small walled harbour town on a hill, at two moments:

- **A, the past:** the evening before a great storm. A low orange-gold sun, a bank of storm cloud on the horizon, a flat uneasy sea, the town whole and its people standing about their business.
- **B, the present:** the same town twelve years after the storm. An indigo night of fine steady rain, ruins, a few warm windows of the people who stayed. The game starts here, on the quay.

The traveller carries a lantern. **Tab** moves the whole world between the two moments. What is done in the past is what twelve years make of it in the present, and never the other way. The game asks one question everywhere: **what will twelve years make of this?**

The goal is in sight from the first frame: the bell tower on the rock at the top of the town, whole with a dark beacon in A, broken at the top in B. The whole game in one line: **the storm cannot be stopped, but what the traveller does on this evening decides what is left of the town afterwards.**

### 1.1 The story

The story is told by the town and by short lines of its people, in Japanese and without exposition; the main route never needs it explained. Only the lantern is not ordinary. There is no villain: the storm is weather, and what failed was an evening of small, ordinary troubles.

**The storm.** The fishing fleet was out when the storm came. The beacon on the bell tower is lit only to call the boats home, and its keeper had locked the tower and gone down to the harbour to wait for the fleet. Nobody lit it. The sea came over the quay, the aqueduct fell into the gorge, the upper half of the tower came down, and most people left.

**The lantern.** An old harbour lantern whose flame was lit on that evening and has kept it ever since. Whoever carries it can step into the evening and out again. The evening can be changed; the present cannot change the evening. The traveller is a stranger who came long after the storm, so nobody in the evening knows the traveller. How the lantern came to the traveller is not told.

**The people.** People in A stand where they are (at a stall, a door, the quay), so the player never chases anyone. A person is a thing of A (3.3): what is said to or given to him shows at his place in B, where the same person, twelve years older, stands at a lit window. Helping people is never needed to finish the game.

**The ending.** At the top of the tower the traveller lights the beacon from the lantern. In A the boats turn for home. The flame of the lantern goes out and twelve years pass over the town in one sweep; the traveller walks down a present in which more windows are lit and boats lie on their slips (5).

## 2. Principles

Every change is judged against these. A change that breaks one is not made.

1. **One rule.** The only ability is the switch. Everything else comes from the two moments and the causal rule (3.3).
2. **Time is the verb.** Every puzzle asks what twelve years will make of something. Nothing is fetched across the town, collected or counted.
3. **Hard in the head, not in the hands.** No precise timing and no long jump chains on the main path. Level design carries the game, not jumping.
4. **One idea at a time.** A puzzle teaches or asks one idea, first where it is safe, then twisted (Portal). One or two acts in A and one or two switches per puzzle.
5. **Seen before reached.** Each goal is seen first, then reached from an unexpected direction. No text guides the way.
6. **The past is shut by people, the present by time.** Every obstacle in A is human (a bolt, a lock, a guard, a scaffold, a sluice); every obstacle in B is natural (a collapse, rot, silt, water). So a player who meets a human obstacle looks for its ruin in B, and one who meets a natural obstacle looks for the whole thing in A (7.5).
7. **No forced backtracking.** No puzzle sends the player to another part of the town for its answer. A way back is offered only when it is worth walking: it shows what the player changed (5.4) or holds a gift.
8. **Nothing that looks like a bug.** The body is never pushed out of a wall; a switch into something solid is refused instead (3.1).
9. **Two states of one town.** Light and colour tell the moments apart at a glance; damage, materials and signs of use keep the difference readable without colour (6).
10. **Ordinary reasons.** Everything except the lantern has a reason an ordinary person would accept, and twelve years do only what twelve years really do.
11. **Kindness is shown by the town, not counted.** No counter, list or score: a lit window is the record.
12. **Explained in person.** The core is hand-written C++ small enough to explain line by line.

## 3. Mechanics

### 3.1 The switch

Tab moves the whole world between A and B; both moments are complete and walked whole. A switch into anything solid, or into water, is refused: the ripple opens and turns back, the lantern's flame dips and a short sound is played. A jump may start in one moment and land in the other. Holding Tab on the ground shows the other moment in a circle in the middle of the view without going there (3.8).

### 3.2 The lantern

The lantern is the reason the switch exists, the light of dark places in A, and the flame that lights the beacon at the end. It is the warmest thing in every view. Whether it can also be set down to hold a circle of A in B is open (14): the code has it, the main path of the compact town does not ask for it.

### 3.3 The causal rule

**What is done in A is what twelve years make of it in B. Nothing done in B changes A.**

| Done in A | In B |
|---|---|
| a gate or a door opened | its ruin stands open, the iron rusted as it was left |
| a ballast crate pushed somewhere | its box has rotted and the stone lies where it stopped |
| a sluice shut | it is still shut; what it kept out never came in |
| a seed planted in soil in the sun | a tree |
| something said or given to a person | what he did with it, and he, twelve years older |

- **Local and readable:** a cause and its trace are in the same place or in sight of each other, so one switch shows the result.
- **B has its own things.** A thing moved in B stays moved in B and does not travel to A.
- **The body and what it carries** switch freely in both directions; the rule is about the world.

### 3.4 Puzzles start from the present

Every puzzle begins in B with a thing that has no cause: a stone heap in the water, a dry vault where a flooded one was expected, a stair that ends in air. The loop is: **look at the present, reason about the past, act in the past, come back to see it.** The "of course" of a puzzle is always the same sentence: that is why it looks like this now.

### 3.5 Traces

A trace is a result seen in B. Traces add up: from the tower the player sees across the town what was changed, as feedback and story without a word.

### 3.6 Objects

| Object | Rule |
|---|---|
| Wall or floor of one moment | exists in A (made by people) or in B (left by the ruin) |
| Ballast crate | timber bound with iron, full of stone; pushed in A, its stone stays as a heap in B |
| Timber, rope, canvas | rot in the open, keep under a roof |
| Iron mechanism (gate, sluice, winch) | works in A; in B stuck as A left it |
| Water | the sea, the aqueduct and its stream in A; in B the sea, rain and standing water where nothing drained it |
| Person | a thing of A; the same person, twelve years older, in B |

Not used: free physics, throwing, timers on the main path, combat, an inventory beyond the lantern and one small thing in the free hand.

### 3.7 Player and camera

A third-person follow camera; the art of the figure is in 6.4.

- **Movement with weight.** Walking 4.4 m/s, Shift sprints at 6.7 m/s without stamina; the main route never requires sprinting. No slide and no stick; the body leans into starts, stops and turns.
- **One jump, one height:** 1.5 m high, the landing after 0.63 s, a round arc with no float; letting the key go changes nothing. Coyote time 0.08 s, jump buffer 0.12 s. Numbers in `[player]` of the config.
- **Stairs are walked, not jumped:** a stair is a ramp to the body, and the figure and camera follow it smoothly with no snap.
- **No climb.** A ledge is jumped onto (1.2 m on the main path) or it is a wall.
- **Camera:** 3.8 m behind, pulled in when blocked; it does not follow a jump exactly.

### 3.8 The lens

Holding Tab on the ground for 0.2 s opens a circle in the middle of the view in which the other moment is drawn; its rim is warm for A and cool for B. A tap switches at the release. It shows a place, never an answer.

### 3.9 What twelve years do

**B is a function of A:** every time the moment changes, B is computed from the state of A by a short table (`scene/Ledger.h`) and no history is kept. The rules are the same everywhere and each is something that really happens.

| Rule | In A | In B, twelve years on |
|---|---|---|
| Growth | a seed planted in soil that has sun | a tree |
| Rot | raw timber, rope, canvas in the open | gone: a stain, a stub, rusted nails |
| Keeping | the same under a roof, or tarred timber | still there and sound enough to hold |
| Rust | an iron mechanism | stuck as A left it: open stays open, shut stays shut |
| Silt | water led or let in | where the storm's water came in, silt to the roof; where it was kept out, the place is clear |
| Sea | anything on the quay below the storm line | salted, wrecked or gone |
| Keeper of things | a small thing given to or a word said to a person | kept or done in his own place, and he stands there twelve years older |

A rule not in the table does not exist; a new rule is added only after a puzzle that needs it has been tried with the ones that are there.

## 4. Progress and what the town keeps

- **No keys and no counter.** Progress is where the player can now walk. The town opens by two hard gates (the sea gate and the tower, 7.4); between them the lower town is free.
- **Favours.** A few households have a small trouble this evening (the baker of 8.2 is the first). Removing it changes the person's stance in A and lights his window in B. Favours are optional and none is needed to finish.
- **Recovery.** A fall or R returns the body to the last safe standing point in both moments.

## 5. The tower and the end of the evening

### 5.1 The way in and the climb

In A the tower door is locked by its keeper (human, principle 6). In B the base has a breach where the storm brought the upper floors down. The traveller enters by the breach in B and climbs; where the stair of B ends in air under the fallen floors, the traveller switches to A, where the stair is whole, and climbs on to the beacon platform. The breach does not make anything optional: the tower is the last place, reached only through the upper tier (7.4).

### 5.2 The beacon

The last act is small: E passes the flame of the lantern to the beacon, held for two seconds so it is never pressed by accident. At once the lantern's flame goes out and does not come back; Tab does nothing from then on. It is the one cost in the game and the only act that cannot be undone. From the platform, before the act, the player can look down on both moments of the whole town.

### 5.3 The sweep

Staged, not played; about a minute, and a long press skips it. The beacon burns; in A the boats turn for the harbour and are drawn up; the storm is shown once, when nobody is in its way. Then the ripple of the switch leaves the tower as a slow ring across the town and the ledger is seen running at its front: inside, twelve years on; outside, the evening.

### 5.4 The walk down

Control returns on the beacon platform in B. The way down is the one-way slide of the upper tier (7.4) and the streets of the town, now with more windows lit and the boats of the fleet on their slips. Each person who was helped stands at a lit window and says one short line in Japanese. The walk down is worth walking because it shows what the player changed; it is never needed for anything else.

## 6. Art direction

### 6.1 Style

A hand-painted, thick brushwork look after the approved concept paintings (the A/B three-way square, the market, the locks, the theatre, the bird's-eye town; `docs/images`), applied to the compact town. Simple forms, rich atmosphere: irregular terrain, terraces, walls and rooflines with clear silhouettes. Ornament is spent on about 15 buildings of consequence; other houses are plain, far houses are volumes. An ink line is drawn only on skylines and the edges of walkable ground. The volume street study is the minimum level for the whole town (6.6).

### 6.2 Colour and light

- **A** is warm: an orange-gold low sun (about 14 degrees), lavender shade, a band of storm cloud on the horizon.
- **B** is cool: indigo night and silver-blue moonlight, fine rain, and warm windows and lamps as the only warm colour.
- The sun and the moon cast shadows; lamps do not. No lamp is needed to read the route: the route, the next landing and every interaction read in moonlight alone. Gold means use.
- In greyscale each moment still reads through silhouette, value, damage or signs of use.
- References: Dubrovnik, Valletta, Genoa, Porto, Mont-Saint-Michel, Taormina; Karnaca of Dishonored 2, Stormveil Castle, Kakariko of Zelda, Arcane.

### 6.3 The same town at two moments

| | A: the evening | B: the present |
|---|---|---|
| Light | long amber sun, cool shade | moonlight, indigo shadow, warm windows |
| Weather | still air, a heavy swell, storm cloud on the horizon | fine steady rain, drips, wet stone; rain falls only in B |
| Surfaces | dry stone, whole roofs and doors | damp bases, grey wood, rust, roof damage, a tide line on the lower walls |
| People, boats | at stalls, doors and the quay; boats out | a few at lit windows; wrecks, or boats on slips if the fleet came home |
| Landmarks | the tower whole with a dark beacon; the aqueduct whole | the tower broken at the top; the aqueduct only piers |

### 6.4 Character and lantern

The traveller is a slim hooded figure in a long blue-grey cloak with an amber lining, a satchel and a lantern in the right hand, the same in both moments; the face is a dark void. The lantern is the strongest warm accent, so nothing else on the figure is amber. The cloak does not change colour at the switch; the ripple carries it like a gust.

### 6.5 Water

One stylised language for sea, harbour, stream and standing water. A is warmer and clearer; B deeper and cooler, with rings of rain.

### 6.6 Buildings as volumes

Relief of 8 cm or more is geometry; paint is for what is under it. A window is an opening through a 0.5 m wall with a sill and a lintel; roofs are laid in rows of tiles.

| Class | Which | How it is made |
|---|---|---|
| Landmark | about 15 (7.7) | by hand, with its own wear in each moment |
| Standard | the rest of the near town | a facade grammar: storeys, bays, windows, balcony, roof, loss in B as parameters |
| Far | beyond about 30 m | a box with a roof, a cornice and a grid of windows |

Loss in B is an operation with a level from 0 to 5. Parts that stand out of a wall between 1.2 m and 3.0 m are limited to 0.3 m, so they never become a way onto a roof.

## 7. The map

![The town in section](images/map/town_section.png)

![The town in plan](images/map/town_plan.png)

### 7.1 Why the town is small

The town is a whole town, not a slice, made small so that every place is designed and the work stays in reach. It feels large through height, not area (Stormveil, Elden Ring): four tiers stacked on a hill, a tower seen from everywhere, ways of one moment only, and views over places not yet reached. No part depends on another far away, so the player never runs long distances.

### 7.2 Four tiers: contours are streets, stairs are shortcuts

As in real hill towns, the main street of each tier follows the contour (easy for carts), and stairs cut straight across the contours (steep but short). Each tier has one cross street; tiers are joined by two or three stairs. The network of loops follows from this rule, not from added corridors.

| Tier | Height (target) | Place | Reference |
|---|---|---|---|
| 0 | 1 m | the harbour and the sea gate: the start | Porto's river front, the old harbour of Dubrovnik |
| 1 | 3 to 10 m | the market street, climbing diagonally to the east fork | the Stradun of Dubrovnik with its side stairs |
| 2 | 16 m | the garden terrace and cistern square over the gorge | the Upper Barrakka of Valletta, cisterns under the walls |
| 3 | 30 m | the rock citadel and the bell tower (top about 55 m) | Mont-Saint-Michel, the belvederes of Taormina |

The gorge runs along the east side of the town from the hills down to the sea. Its floor (about 2 m) has a stream in A and is dry in B, because the aqueduct that fed the stream fell. The gorge lies outside the east wall but is closed by sheer walls, a waterfall cliff at its head and a grated culvert at the sea, so its floor is part of the town the player can reach and leads nowhere else. The foot of the cliff ladder stands on a rock shelf above the stream, so a switch to A there is never into water.

### 7.3 Ways

| Way | Tiers | Moments | Kind |
|---|---|---|---|
| Sea gate | 0 to 1 | both, after puzzle 1 | the first hard gate |
| Stair alleys (two) | 1 to 2 | both | stairs |
| East lane | 1 to 2, from the east fork | both | lane and stair through houses |
| Wall walk | 1 to 2, from the east fork | B then A (puzzle 2) | the town wall, ending in a one-way drop onto the garden terrace |
| Well, cistern, drain | 2 to the gorge floor | B, after puzzle 4 | underground |
| Cliff path | gorge floor to 3 | A only: a ladder (rotted in B) | up |
| Landslide | 3 to 2 | B only: the slope of a collapse | one-way down |
| Aqueduct catwalk | 2 to the far rim of the gorge | A only | a view; built last (12) |
| Tower | 3 to the beacon | B breach, then A stair (puzzle 5) | the second hard gate |

### 7.4 The structure

- **Two hard gates:** the sea gate (tier 0 to 1) and the tower. Between them the lower town (tiers 1 and 2) is free: puzzles 2 and 3 are taken in any order or not at all.
- **The main chain:** puzzle 1, the free lower town, puzzle 4 (the way down to the gorge), the cliff path up in A, puzzles 5 and 6.
- **The east fork:** at the east end of the market street the player chooses the wall walk (high, the first great view, puzzle 2) or the east lane. Both reach the garden terrace; neither needs the other.
- **Three loops, each with one thing the moments change:**

| Loop | Route | What the moments change |
|---|---|---|
| Lower | market street, stair alley, garden terrace, the other stair alley | the cellar of the bakery (puzzle 3) |
| East | east fork, wall walk, drop, garden terrace, east lane | the wall: guarded in A, broken in B (puzzle 2) |
| Gorge | well, cistern, gorge floor, cliff path, upper tier, landslide | B down, A up, B down again (puzzle 4 and the two one-way ways) |

- **The way back is worth walking:** the landslide is the way down from the upper tier, opened by the storm, and it is walked again after the ending, through a town that now has more windows lit (5.4). There is no shortcut that only returns to the start.
- **No way out of the town:** the wall stands at least 5 m over the lane inside and at least 15 m over the ground outside; the gorge is closed (7.2); the harbour is the only place outside the wall the player may go. A check floods the walkable ground with the body to prove it.

### 7.5 The rule of obstacles

Principle 6 is a rule of the map: every obstacle is marked in the plan data with its moment and its cause, human in A or natural in B, and the check fails on any other. The obstacles of the town:

| Obstacle | Moment | Cause |
|---|---|---|
| the quay flooded at the sea stair | B | the storm took the quay wall |
| the sea gate | A | the portcullis is down for the night |
| the wall walk gate | A | a guard |
| the wall walk mid-span | B | collapsed |
| the cistern | B | silted, unless shut in A |
| the cliff ladder | B | rotted |
| the landslide way | A | houses stand where the slope came down in B |
| the tower door | A | locked by its keeper |
| the tower stair | B | fallen with the upper floors |

### 7.6 Reveals

A reveal is a framed view after a tight place that shows at least two landmarks.

| Reveal | Where | What is seen |
|---|---|---|
| R1 | the quay, the first frame | the tower over the whole town, the broken aqueduct over the gorge |
| R2 | the mouth of a narrow alley onto the garden terrace | the terrace, the gorge, the sea; the piers of the aqueduct in B |
| R3 | the gorge floor | the piers of the aqueduct standing over the player, the tower above |
| R4 | the beacon platform | the whole town in both moments, the sea and the fleet |

Every view a reveal promises is a reserved line of sight: no house is built into it.

### 7.7 Dead ends and landmarks

Every dead end gives something (a view, a story, a person, a shortcut); no collectible justifies one.

| Dead end | Reward |
|---|---|
| the bakery cellar | puzzle 3 and its family's story, told by objects |
| the wall lookout tower | the first view of the gorge and the aqueduct (between R1 and R2) |
| the depths of the cistern (B) | the shut sluice seen from inside: why the vault is dry |
| the ledge of the cliff path | the apprentice of the tower keeper in A, whose line tells where the tower stair broke |

**Landmarks** (the buildings of consequence of 6.6): the bell tower, the sea gate and its towers, the customs house, the warehouse of the quay, the bakery, the market arcade, the wall lookout tower, the well house, the garden pergola, the aqueduct, the citadel gate. Each is seen before it is reached, and the tower is seen from every tier.

### 7.8 Making and judging the map

Three locks, in this order; a change goes back to the earliest it touches: **paper** (the plan as data and its checks, and pictures in A and B), **clay** (one slice at a time: terraces, streets and lots, rays for what is seen, numbers for what is walked) and **the game** (the slice in the town file, the route solver and the tests, then play). B is never made by hand: it is derived from A by the table of 3.9.

## 8. Puzzles

### 8.1 The design language

- **Five acts, one each where it is taught:** *splice* (walk part of a way in one moment and the rest in the other), *leave* (what is left in A is there in B), *water* (what is let in or kept out), *tell* (a person of A acts on it), *light* (the lantern).
- **The shape of a puzzle.** The goal is in view before the first act; the answer is in the place; one natural first plan fails for a reason the table of 3.9 gives and costs only a step back.
- **Teach, then twist.** An act is first asked where nothing can go wrong, then in a form where the obvious plan fails.
- **One moment of understanding per puzzle,** always the same sentence: that is why it looks like this now. A puzzle never stuck is too easy; one stuck for over five minutes lacks an answer in the place.

### 8.2 The six puzzles

| No. | Place | Act | In B | In A | The understanding |
|---|---|---|---|---|---|
| 1 | the quay and the sea gate | splice, then leave | the quay is flooded at the sea stair; the gate stands open in ruin, but its ramp has fallen and left a wall of 2.4 m | the quay is dry and the ramp whole, but the portcullis is down. Teach: switch to A to cross the flooded stretch. Then push a cargo crate of the quay to the foot of the ramp in A; in B its stone is a heap of 1.2 m, the step up to the open gate | the past holds the floor, the present holds the open gate |
| 2 | the wall walk | splice | no guard; the wall is broken mid-span | a guard stands at the wall gate; the wall is whole | pass the guard in B, cross the break in A |
| 3 | the bakery (optional) | tell | the cellar is drowned, the baker's window dark | the baker is worried about the storm; told to shut the cellar hatch, he does | the cellar is dry and his window lit; the cellar holds the family's story |
| 4 | the well and the cistern | water | the cistern under the square is silted to the roof | the inlet sluice from the aqueduct is open; shut it | the storm's mud never came in: the vault and its drain are a way down to the gorge floor |
| 5 | the tower | splice | the breach at the base; the stair ends in air | the door is locked; the stair is whole | enter in B, climb on in A |
| 6 | the beacon | light | a dark town | the beacon is dark; the fleet is out | light it: the boats come home, and the town twelve years on is fuller (5) |

Each puzzle has one reason in the world, said by the scene: the portcullis has its winch and lamp; the guard has a brazier and a chair; the baker stands at the hatch and looks at the sky; the sluice wheel is under the aqueduct's outlet; the tower door has the keeper's lock.

### 8.3 What is built from the old puzzles

The pushed crate (puzzle 1) and the sluice (puzzle 4) take the place of the crate of the old courtyard and the sluice of the old tower; both follow the causal rule. The sea gate of the current game (the winch in A raises the portcullis in both moments) stays as the code of the first hard gate until slice (a) of 12 rebuilds it.

## 9. Environmental storytelling

Main-route play never depends on the story. In A the town prepares for a festival under a strange sky: the swell, birds gone from the roofs, nets drying, a stall half packed. In B what survived, broke or was kept: a tide line on the lower walls, a bare planter, a lit window over a stall. The tower is the story in one image: whole and dark in A, broken in B. Composition and props, never explanatory text. Left untold: where the lantern came from, the name of the town, who the traveller is.

## 10. Guidance and immersion

The player must always know what the game asks and where to look next without pressing a key. Nothing is written.

### 10.1 Layers of goal

| Layer | The player asks | The game answers with |
|---|---|---|
| Far | where does this end? | the bell tower, from the first frame |
| Place | how do I get past this? | the place itself: the goal in view, the ruin showing a thing with no cause |
| Person | who needs help here? | a person who stands wrong and looks at what troubles him |
| Help | I am stuck | the embers of the lantern, H, the map, the lens |

### 10.2 Frames and narrow-to-wide

Each tier opens with a narrow alley or tunnel and ends at a view framed by an arch, a parapet or a pergola (7.6).

### 10.3 The lantern as compass

Embers of the lantern drift toward the next undone step of the main path, more after 30 s without progress. H once: the lantern is raised and a warm beam sweeps the place. H twice, only after 90 s without progress: a frame round the thing to use. Guidance never points at a favour.

### 10.4 The map

An exploration reward, not a plan: ink on tracing paper, under fog until walked, with a sheet for each moment and a view of what differs. No fast travel and no corner minimap.

### 10.5 Language of the world

| Sign | Means |
|---|---|
| a human obstacle in A | look for its ruin in B |
| a natural obstacle in B | look for the whole thing in A |
| gold | it can be used |
| a person who stands wrong and looks at something | a favour, and what troubles him |
| a lit window in B | something was kept; the person is there |

### 10.6 Sound

A: the harbour, gulls, a festival winding down, a slow heavy swell. B: rain on stone, water and timber (none under a roof), wind, a few voices. The switch, a refusal and the beacon are told apart by sound.

## 11. Limits and proof

| Item | Main path | Optional |
|---|---|---|
| Horizontal gap | 1.8 m | 2.5 m |
| Step up | 1.2 m | 1.3 m |
| Switch in the air | never required | allowed |
| Landing | at least 2 x 2 m | at least 1 x 1 m |
| A miss costs | a stair back, or a wet step | the same |
| Slopes | streets 24 degrees, ramps 27, stairs 32 | - |

Proof is by tests that need no window and no GPU (`tests/`): the route solver plays both moments in order and lists any way round a puzzle or a hard gate; the causal rule and the ledger against an oracle; the town walked end to end; nothing leads out of the town; recovery places.

## 12. Order of work and acceptance

1. **Design** (this document), frozen.
2. **The plan on paper:** `tools/map/town_spec.py` holds the tiers, places, ways, obstacles (7.5), reveals and puzzles of 7 and 8 as data with their checks; the section and plan pictures are drawn from it. The data, checks, pictures and tests of the large town (map v3, its plan and puzzle cards, the signal mast, the keepers) are removed in the same step.
3. **The town in the game, by vertical slices,** each made complete and accepted at the four gates (0) before the next: (a) the harbour, the sea gate and puzzle 1; (b) the market street, the bakery and the stair alleys; (c) the east fork, the wall walk and the east lane; (d) the garden terrace, the cistern and the gorge floor; (e) the cliff path, the upper tier and the landslide; (f) the tower and the beacon. Each slice: blockout walked by the body, puzzles in, played by the author, then the look of 6.
4. **Baked occlusion and light probes** on the frozen geometry of each slice.
5. **The ledger into the new town:** the facts of every place in the town file, B computed from A.
6. **The ending:** the beacon, the sweep, the walk down.
7. **People, favours, sound and the lines in Japanese.** The aqueduct catwalk is built last and is the first thing cut if time is short.

## 13. Decisions

The decisions that hold now. How each came about is in the [Changelog](../CHANGELOG.md).

- **The compact town replaces the large town** (2026-12-03): a whole town made small, four tiers on a hill, felt as large through height (7.1).
- **Two moments, one rule:** what is done in A is what twelve years make of it in B; nothing done in B changes A (3.3, 3.9).
- **The past is shut by people, the present by time** (principle 6, 7.5).
- **Contours are streets, stairs are shortcuts;** three loops, each with one thing the moments change; an east fork; two hard gates and a free lower town (7.2 to 7.4).
- **Six puzzles in five acts** (8.2); no keys, no counter.
- **The ending:** the beacon lit from the lantern, the fleet called home, the lantern's flame given, twelve years in one sweep, the walk down the landslide (5).
- **No push-out:** a switch into something solid is refused (3.1).
- **The look:** hand-painted, warm A against cool rainy B, ink only on skylines and walkable edges, about 15 landmarks (6).
- **How the work is done:** a frozen design changed only by an approved proposal, four gates before a push, map numbers in data, vertical slices (0).

## 14. Open

- **The lantern circle** (3.2): kept as an optional puzzle of one place, or removed with its code. Decided before slice (d).
- **Sizes:** the footprint of the town inside the wall, the tier heights and the length of each way, set in `town_spec.py` and judged in clay.
- **Favours:** which households besides the baker, and their lines.
- **The tower:** the layout of the climb and where exactly the B stair ends.
- **The ending:** the length of the sweep (25 to 40 s); whether the storm is shown or cut.
- **Tests of the large town** (`firstminute` and its three lamps of the mast, the plan and the cards): replaced in step 2 of 12.
