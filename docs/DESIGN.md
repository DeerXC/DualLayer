# Design

The target design of DualLayer: what the game is and why it is built this way. The code as built is in [Architecture](ARCHITECTURE.md), the build and the checks by eye in [Build](BUILD.md), the rules of the code in [Conventions](CONVENTIONS.md), and what is done and what is open in the [Changelog](../CHANGELOG.md). This document says only what the design is now; section numbers are stable and are quoted by the code.

## 0. How the work is done

This section binds every piece of work on the project, whoever does it and however much of the history they know. Work that does not follow it is not merged.

**Where to start.** To resume the work, read in this order: this section; the decisions (13); the frozen map (7.16, map v3); the puzzle cards (8, `tools/map/puzzle_cards.py`); the open items (14); the newest entry of the [Changelog](../CHANGELOG.md). What these say is the design; nothing else is (no chat, note or memory of an earlier discussion).

**Frozen.** The design is frozen since 2026-12-03: the one rule and the causal rule (2, 3.3), the story (1.1), the structure and the places of map v3 (7.16), the 26 puzzle cards and their places (8), the look (6.9, 6.10) and the order of work (12). A frozen item changes only like this:

1. a written proposal: what changes, why, and every section, place, card and test it touches;
2. the author's approval, before any code or data is changed;
3. the change, then the gates below;
4. the decision recorded in 13 and the change in the Changelog.

Nothing frozen is changed in passing ("while I was there"), and no idea is built to see whether it is liked: a picture or a paper check answers that first.

**Gates.** A change of the map, the puzzles or the code is pushed only when it has passed every gate, in order:

| Gate | Who | Passes when |
|---|---|---|
| Paper | the maker | `python tools/dlmap.py check` passes; a change of the plan or a card is drawn (`python tools/dlmap.py sheet`) and the author has seen the picture |
| Code | the maker | `python tools/dlmap.py check --full` and `python tools/run_tests.py` (or `tests\run_tests.ps1`) pass on the machine that pushes; `kWalkedA` (`tests/test_town.cpp`) never goes down |
| Game | the author | the part is walked in the game with the real body, in A and in B, and a screenshot pair is kept |
| Push | the author | the three gates above passed; the commit follows the Git standard of the project |

A report of a gate says which commands were run, where, and their result; "should pass" is not a result.

**Data, not code.** The numbers of the map live in data (the plan in `map_graph.py`, the cards in `puzzle_cards.py`; the frame of the town in `town_spec.py` when map v3 is built), never as literals in the generator ([Conventions](CONVENTIONS.md), map numbers). A scheme that is replaced is removed with its code, data, checks and words; nothing of it is kept "in case".

**One part at a time.** The town is made by vertical slices (12): one part made complete (blockout, puzzles, play, look) and accepted before the next starts.

## 1. The game

DualLayer is a third-person 3D exploration puzzle without combat, set in one walled harbour town on a hill, at two moments:

- **A, the past:** the last calm evening before a great storm. Dusk, the sun low over the western wall, the lamps lit, a flat sea, the town whole and its people standing about their business at the end of the autumn fair. The lantern holds this evening still, so it has no clock.
- **B, the present:** the same town twelve years after the storm. Ruins under a cold moon and a fine steady rain, a few people on the heights, and everything the evening left alone grown, rotted, silted or fallen.

The traveller carries a lantern. **Tab** moves the whole world between the two moments. What is done in the past is what twelve years make of it in the present, and never the other way. So the game asks one question everywhere: **what will twelve years make of this?** The way through the town is found by reading the present and changing the past (3.9).

The goal is in sight from the first frame: a signal mast with three dark lamps stands over the warning tower. The whole game in one line: **the storm cannot be stopped, but what the traveller does on this evening decides what is left of the town afterwards.** In each of three districts the keeper of one of the harbour's instruments is kept from his post by an ordinary trouble; the traveller removes it and he gives his key. With three keys the tower opens, and at its top the traveller gives the flame of the lantern to the lamps of the mast and rings the bell. Twelve years pass over the town in one sweep (5). On the way the traveller can do small favours for the people of the evening, and what they keep (a seed, a plank under a roof, a boat hauled up) is what the town has twelve years on (4).

### 1.1 The story

The story is told by the town and by short lines of its people, in Japanese and without exposition; the main route never needs it explained. It is as short as it can be, so that every obstacle, person and object has a reason an ordinary person would accept (principle 11). Only the lantern is not ordinary. There is no villain: the storm is weather, and what failed was an evening of small, ordinary troubles.

**The storm.** A great storm came out of the sea and nobody was warned, though the signs were there: a long swell under a clear sky, the birds gone from the cliff, the weather glass falling. But the last evening of the fair is not an evening for reading signs, and each of the three officers who read the signs for the harbour was kept from his instrument by a trouble of the fair. The sea, the wind and the rain arrived together at nightfall. People fled uphill and most lived. The harbour, the fleet and the lower town were lost; the aqueduct stayed down, the wells were fouled with salt, and most people left. Twelve years on a few households live on the heights on their own cisterns and terrace gardens.

| Height | What the storm did | What B shows |
|---|---|---|
| below 0 m: harbour, lower town, cistern | the sea came over the sea wall | silt and a tide line on the walls, wrecks in the streets |
| 0 to 14 m: market, bastion, lower locks | surge and spray; the aqueduct fell; rain took the west bridge | salt-stained stone, the fallen aqueduct, the bridge wrecked in the gorge |
| 14 to 30 m: the Rock, upper street, theatre | wind tore off roofs, scaffolds and the awning of the theatre | roofless houses, the fallen back wall of the theatre |
| 30 to 42 m: cliff and graveyard | rain loosened the cliff | a slide across the cliff way |

**The tower and its rule.** The warning tower on the Rock holds the bell and the signal mast, whose three lamps are lit only to give a warning. By the ordinance of the harbour the tower is kept locked with three locks, each opened by the key of one officer, because a false alarm sends a whole port out of its beds. Each officer reads a different sign on a different instrument, so a warning needs the water, the sea and the sky to agree.

| Keeper | Post | Reads | His trouble this evening | Emblem |
|---|---|---|---|---|
| Lockmaster (east) | water tower over the locks | water out of step with the tide | the fair's cargo barge is wedged in the third lock and holds the float of his tide board | box |
| Watch captain (north) | watch post on the cliff | long lines on a flat sea, the birds gone | the stage hands have hung the awning and scaffolds of the theatre across his view | column |
| Gate warden (west) | signal house of the bastion gate | the weather glass falling | carpenters hired for the stalls took the glass down to mend its frame and shut the house behind their scaffolds | sphere |

In an alarm each keeper must stay at his post, so each gives his key to the one person who is free: the traveller. He does so only when he has read his own instrument and seen his own sign; a stranger who speaks of a storm on a clear evening is a gossip. The traveller therefore never argues. The way to each keeper removes the trouble that keeps him from his instrument, and he decides for himself.

**The lantern, the one impossible thing.** An old harbour lantern whose flame was lit on that last evening and has kept it ever since. Whoever carries it can step into the evening (Tab) and out again (3.1), and the evening stands still while the flame burns in it. The evening can be changed; the present cannot change the evening. B at the start is the present in which nothing was done; after a way is solved, B is the present that follows from what was done. The traveller is a stranger who came by the land road long after the storm, so nobody in the evening knows the traveller. How the lantern came to the traveller is not told. Its flame is given away at the end (5.2).

**What the traveller can do.** The storm cannot be stopped and words do not work. The traveller does what any person could with one person's strength: push a crate, open a gate, lay a plank, lower a lift, plant a seed, hand a small thing to someone who will keep it. That is the whole verb set (3.6, 3.9).

**The people.** A is the last evening of the fair: stalls, bunting, a quiet crowd. People stand where they are (at their stalls, at their doors, at the quay) because that is what people do at the end of a fair day, so the player never chases anyone. A person is a thing of A (3.3): what is given to him shows at his place in B, where the same person, twelve years older, stands where he can.

**Favours.** Many households have a small trouble of their own this evening: a boat that should be above the tide line, a tool left in the rain, a wall that leans, a garden with no seed. A person keeps what he is given, and when the bell is rung the whole town goes uphill with what each household prepared. So the town twelve years on is made of what people kept, and no favour is needed to finish the game (4).

**The ending.** The traveller lights the three lamps of the mast with the flame of the lantern and rings the bell. In A everyone knows what the bell and the lamps mean: people go up and boats cast off. The storm comes anyway, and is shown once, when nobody is in its way. Then twelve years pass over the town in one sweep (5.3), and the traveller walks down a town that was kept, where the people who were helped remember the stranger of the fair (5.4). The loss is a port and a way of life; no death is shown. What the game repairs is that nobody had a reason to ring the bell.

## 2. Principles

Every change is judged against these. A change that breaks one is not made.

1. **One rule.** Everything comes from the two moments: the switch, the lantern and the causal rule are three sides of it, and the only thing that happens between the moments is twelve years (3.9).
2. **Time is the verb; favours are the puzzles.** Every puzzle asks what twelve years will make of something. Nothing is fetched across the town, collected or counted.
3. **Hard in the head, not in the hands.** No precise timing on the main path (limits in 11).
4. **Few actions per room.** One or two acts in A and one or two switches, at places the scene points to; the rest of the room is walked in one moment.
5. **Seen before reached.** Each place is seen first, then reached from an unexpected direction. No text guides the way.
6. **A goal in sight.** The player always sees what the game asks, and each district opens on something seen and not yet reached (10).
7. **Free order.** After the teaching ground the three districts are done in any order. None needs another, none teaches what another uses, and all reach the same ceiling of difficulty (7.4). Inside a district there is more than one way in (7.13).
8. **No forced backtracking.** No puzzle sends the player to another district. A way back to the start is offered only when it is worth walking: opened by the solution of its way, one way, through a building that was seen from afar all along, in 20 s at most, and either saving at least 40% of the walk back or holding a gift (7.4).
9. **Nothing that looks like a bug.** The body is never pushed out of a wall; a switch or pick-up into something solid is refused instead.
10. **Two states of one town, and a third.** Light and colour tell the moments apart at a glance; damage, materials and signs of use keep the difference readable without colour (6). Where the player has helped, B takes a third look that is neither A nor the ruin (6.4).
11. **Ordinary reasons.** Everything except the lantern has a reason an ordinary person would accept, and twelve years do only what twelve years really do: nothing is shut, broken or stuck only because a puzzle needs it.
12. **Kindness is shown by the town, not counted.** No counter, list or score: a household that kept something, seen twelve years on, is the record.
13. **Explained in person.** The core is hand-written C++ small enough to explain line by line. The ledger of twelve years is a table and one function.
14. **A wrong try costs a step back.** Every act can be undone by its opposite until the bell is rung, and a person offered what his trade does not want refuses it with a gesture and loses nothing.

## 3. Mechanics

### 3.1 The switch

Tab moves the whole world between A and B; both moments are complete and walked whole. A switch into anything solid, or into water, is refused: the ripple opens and turns back. A jump may start in one moment and land in the other (the switch in the air). Holding Tab on the ground shows the other moment in a circle in the middle of the view without going there (3.8).

### 3.2 The lantern

The switch moves the player between the moments; the lantern keeps a piece of one moment in the other.

- The lantern is **set down in A only**. From then on a circle round it stays A in both moments.
- In B the world is the ruin except the circle: a stretch of a bridge that is whole, a stair that still stands, a wall that still holds. **Inside the circle the ledger of 3.9 has not run.** The circle is warm light in the cold ruin, the image the game is recognised by, and a real light that lights what is near it in either moment (6.3).
- Picking the lantern up removes the circle. A pick-up that would leave the body inside something solid or standing on nothing is refused, like a switch.
- **In B the circle is dry:** inside is A, so no rain falls in it (6.11).
- **The circle is shown in A too:** a thin warm ring on the ground at its radius and a faint wall of light at its edge, so the player sees the area before the switch. It is a hint, not a second rule.
- **Dark places in A:** a cellar, a cistern, a tower stair. The lantern lights them. A dark place holds only what is optional, never a step of the main route.
- E sets the lantern down, takes it up, or acts on what is in reach; the prompt always names the one thing E does now (10.3).

Example, the broken bridge: in A set the lantern down in the middle of the whole bridge. Walk back to the bridgehead and switch to B: the bridge has fallen, but its middle hangs in the circle. In B jump onto it and on to the far side, where the gate is open in ruin (in A it is locked). One switch; the thought is "the bridge of the past, the gate of the present".

The circle is a sphere of 3.5 m radius; there is one lantern, with no upgrades. It has three uses and no more: **hold** (the circle keeps a floor, a stair or a rope of A standing in B, T4), **one circle, two gaps** (B has two gaps and the lantern is one circle: it is put down at the one place that holds both, and the lens shows the second gap; asked only in the north, 8.0) and **light** (a dark place of A, which holds only what is optional).

### 3.3 The causal rule

**What is done in A is what twelve years make of it in B. Nothing done in B changes A.**

| Done in A | In B |
|---|---|
| a gate or a door opened | its ruin stands open, the iron rusted as it was left |
| a ballast crate pushed into a channel | its box has rotted and the stone lies where it stopped |
| a seed planted in soil in the sun | a tree |
| a plank tarred, or laid under a roof | the plank, grey and sound enough to hold; raw timber in the open is a stain |
| a timber prop swapped for stone | the lintel it held stands |
| a boat hauled above the tide line | the boat on its slip |
| a small thing given to a person | where he kept it, and he, twelve years older |

- **Local and readable:** a cause and its trace are in the same room or in sight of each other, so one switch shows the result.
- **A person is a thing of A.** What is given to him changes his stance in A; in B the same person stands at the same place and the change shows there. Nothing said or done in B reaches A.
- **B has its own things.** A beam moved in B stays moved in B and does not travel to A.
- **The body and what it carries** switch freely in both directions; the rule is about the world.

### 3.4 Puzzles start from the present

Every puzzle begins in B. The ruin shows a thing that has no cause: a bare planter, a stub of rotten timber, a gate rusted open, a bank of silt. The loop is: **look at the present, reason about the past, act in the past, come back to see it.** The "of course!" of a room is always the same sentence: that is why it looks like this now, because that is what twelve years do.

### 3.5 Traces

A trace is a result seen in B: a tree, a heap of stone, an open gate, a boat on its slip. A faint glow in the colour of the lantern marks one only when it would otherwise be missed (never gold: gold means use). Traces add up: from the cliff and the tower the player sees across the whole town what was changed, as feedback and story without a word.

### 3.6 Objects

Each object answers one question: what happens to it when the moment changes?

| Object | Rule |
|---|---|
| Wall or floor of one moment | exists in A (made by people: timber) or in B (left by the ruin: fallen masonry) |
| Ballast crate | timber bound with iron, full of stone; pushed in A, its box rots and its stone stays as a heap in B |
| Timber | raw (pale) rots in the open; tarred (black) or sheltered lasts |
| Rope, canvas, basket | rot in the open, keep under a roof |
| Water | in A only, fed by the aqueduct; not a floor for the body; leaves silt in B |
| Wheel, lever, sluice, winch | works in A; in B stuck as A left it |
| Seed | planted in A at soil in the sun; a tree in B |
| Lens | a tool of the player, not an object of the world: it shows the other moment (3.8) and moves nothing |
| Person | a thing of A; the same person, twelve years older, in B; keeps what he is given |
| Mark (a carving, a sign, a tally) | exists in both moments, weathered in B; the difference is a clue (8.2) |

Not used: free physics, throwing, timers on the main path, combat, an inventory beyond the lantern and one small thing in the free hand.

### 3.7 Player and camera

A third-person follow camera. The art of the character and lantern is in 6.7.

- **Movement with weight.** Walking is 4.4 m/s and Shift sprints at 6.7 m/s, without stamina; the main route never requires sprinting. Full speed comes after about 0.12 s and a stop takes 0.07 s; it neither slides nor sticks, the legs move at the speed of the body (the gait is drawn for these two speeds), the body leans into a start, back into a stop and into a turn at speed.
- **One jump, one height** (v0 = 2h / t, g = 2h / t^2, after the talk "Building a Better Jump"). The jump is 1.5 m high, the top comes after 0.33 s and the landing after 0.63 s, at about 10 m/s. The arc is round: the fall is only 1.25 times stronger than the rise and the change is eased in round the top, so there is no hinge and no float. Letting the key go changes nothing, and there is no small hop: a tall jump from a held key was judged unnecessary and the feel strange. Coyote time 0.08 s and a jump buffer of 0.12 s. The numbers are in `[player]` of the config and the feel is judged in play (BUILD.md, E-38).
- **Momentum.** In the air the body keeps the speed it left the ground with, up to 4.6 m/s: a walking jump keeps all of its speed and a sprint gives back what is more at take-off. The keys only bend it (a jump is committed), and keys let go do not stop it. This, with the 0.63 s of the jump, is what sets the furthest gap: 3.6 m from a sprint (measured). A landing keeps about four fifths of the speed after a hard fall and nearly all after a hop.
- **The figure leads the contact.** A jump begins with a push-off, the legs straight and the toes down, that is drawn up into the tuck in 0.14 s; the legs reach for the floor before it comes (the body knows how near the ground is); a landing bends the knees and dips the eye, and a fall of more than 2.6 m costs a short recovery.
- **Camera:** 3.8 m behind, pulled in when blocked. It does not follow a jump exactly, so the figure is seen to rise in the picture; stairs and ramps are followed closely.
- **No climb.** A ledge is jumped onto (1.2 m on the main path, 1.3 m on optional routes) or it is a wall. A pull-up was built and taken out: the design never asked for it, it made every 2 m wall a way round a puzzle (7.17), and it cost an animation, a camera rule and a place in the proof of the route.

### 3.8 The lens

Holding Tab looks into the other moment without going there. It turns trial and error into reasoning: the player may see what the other moment holds but still has to say what to do in A.

- **Hold** on the ground for 0.2 s opens a circle in the middle of the view in which the other moment is drawn; its rim is warm for A and cool for B. **Tap** switches at the release; in the air Tab switches at once and the lens is not available.
- It shows the other moment as it is now, with every trace and the lantern's circle; a place, never an answer. It closes when the body leaves the ground, sinks or is returned.
- It is made from the two pictures the ripple already draws, with a held circle instead of an opening one; no new pass.

### 3.9 What twelve years do

The present is what twelve years make of the past. **B is a function of A:** every time the moment changes, B is computed from the state of A by the rules below, and no history is kept. The rules are a short table in the town data. They are the same everywhere and each is something that really happens, so a player who knows how the world works can predict the present and one who does not can read it (3.4).

| Rule | In A | In B, twelve years on |
|---|---|---|
| Growth | a seed planted in soil that has sun | a tree of the seed's kind; a vine with no wall is a tangle that gives no way up |
| Rot | raw timber, rope, canvas or a basket in the open | gone: a stain, a stub, a line of rusted nails |
| Keeping | the same under a roof, or tarred timber | still there, grey, and sound enough to hold |
| Rust | an iron mechanism: gate, winch, lever, sluice | stuck as A left it: open stays open, shut stays shut |
| Prop | a stone held up by timber | the timber has rotted and the stone has fallen; a stone held up by stone stands |
| Silt | water held, led or let run | behind a dam that holds, a bank of silt as high as the dam; where it ran or the dam gave way, a deep dry bed |
| Sea | anything below 0 m, the line the storm's sea reached | salted ground, no seed grew; a boat left there is lost |
| Keeper of things | a small thing given to a person | kept in his own place by the rules above, and he stands there twelve years older |

There is no other rule. Nothing grows in the dark or in salt, nothing rots under a roof, and a thing never touched is the same. The table is data (`scene/Ledger.h`): a row says that this stuff, at a place with these facts, becomes this, and the first matching row decides. The facts of a place are five, set by the model and never worked out by the game: soil, sun, a roof, a wall at the foot and the sea. Every combination of the five is tested.

**Trees.** Three seeds, each with a bag that shows its tree. Every rise between two places to stand is at most 1.2 m, so a tree can be climbed from the ground; the table keeps to it and reads itself back for a tree that cannot be climbed.

| Seed | After twelve years | Used as |
|---|---|---|
| Olive | a stout tree of 2.4 m | a step |
| Fig | a spreading tree of 4 m with limbs at 1.2, 2.3 and 3.4 m | a stair of three |
| Vine | a vine on the wall at whose foot it was planted, footholds every 1.2 m up to 6 m | a ladder |

**Keeper of things.** Each person keeps what he is given in the place of his trade: the gardener plants seeds in his own garden, the carpenter lays timber in his dry shed, the fisherman hauls a boat above the tide line, the cooper stores in his cellar. He takes what his trade wants and refuses the rest with a gesture, so a wrong try costs nothing (principle 14). Giving a thing to a person lets the traveller act where the traveller cannot go, and is how a thing is put under a roof.

**Ballast crates, dams and props** are not rules of their own: a load stands when its support does. A crate is a heap of stone as high as the crate was; water held behind a dam of stone or crates leaves a bank of silt, and one dammed with raw timber leaves a bed (8.4).

**Held thing.** Besides the lantern the traveller carries one small thing at a time (a seed bag, a small tool, a letter), picked up and given in the same district. Heavy things are pushed or laid in place, never carried.

**What the ledger is not.** It is not a simulation: no timer and no growth to watch. B is seen only by switching or by the lens; the one time it is seen running, over the whole town, is the ending (5.3). A rule not in the table does not exist, and a new rule is added only after a puzzle that needs it has been tried with the ones that are there.

## 4. Progress and what the town keeps

- **The three keys and the tower.** Each district has one keeper with his post at the end of its way. His key is the reward of the way's last beat: the trouble is removed, he reads his instrument, sees his sign and gives his key. The tower door has three locks marked with the same three emblems and opens when all are turned. The emblems are the only progress mark and carry no words (10.5). Progress also shows in the town: a keeper who has given his key stands ready at his post in A, and his post is lit and manned in B.
- **Favours: seven.** A favour removes a household's small trouble with the verbs of 3.6; the household then prepares. It is a use of the ledger for someone's benefit, a small puzzle of its own, and its result is seen in B. There are seven: the woman of the lit window (T2) and three pairs, one in each way. **A pair wants one resource from one hand only** (a plank, a tarred plank, a canvas): one household gives a place (a dry shed, a footbridge, an awning that shelters the top row) and the other a person (a cellar, a lit window over a lock, a lit window in the tannery). The two gifts cannot be ranked, so the player chooses and does not hunt for the best; what was given can be taken back until the bell. A pair needs three keeper rows that the ledger does not have yet (a roofer takes tarred timber, a sailmaker and a tanner take canvas, 14).

| Where | Effect of a favour |
|---|---|
| A | the person's stance changes (he steps aside, nods, says a different line) and the household gets on with its preparation |
| B | the same person, twelve years older, stands at his place with what was kept; smoke, washing, a stall, a boat on its slip; his window is lit |
| The bell | the household goes uphill with what it prepared, and keeps it (5.3) |

- **No counter.** The town is the record: from the cliff and the tower the player sees which houses are dark and which are lived in. No favour is needed to finish the game; a run with many reaches a fuller ending.
- **The links to the Rock.** Each district ends in a link to the plaza of the Rock, opened by its last puzzle (7.4). A link is a connection, never a requirement, and the player takes the link of the district finished last, so the finale does not start with a long walk back.
- **Recovery.** A fall or R returns the body to the last safe standing point in both moments. There are no collectible checkpoints.

## 5. The tower and the end of the evening

The finale says one thing from four sides: **the traveller has changed this town, and the town knows it.** The climb is the whole game once more in one place; the belfry shows the result before it is made; the evening ends in one sweep of twelve years; and the people who were helped walk out to meet the traveller.

### 5.1 The way in and the climb

The three links meet on the plaza of the Rock. The tower is entered by its door and climbed by its stairs; standing on a wall must not be a way to miss them (the first play-test reached only the wall, KI-09).

The climb has three floors and a last flight. Each floor puts one rule of the ledger into a larger space; no new rule is taught inside the tower.

| Part | Rule | Space |
|---|---|---|
| lowest floor (east) | silt and rust | the old cistern, full in A and a dry basin in B; its sluice stays as left, and a bank of silt is the step to the window ledge |
| middle floor (north) | prop | a gallery over a drop carried by timber props; in B it has fallen unless a ballast crate was pushed under its beam in A |
| top floor (west) | growth | an open well of light with earth at its foot; a vine planted in A is a ladder in B |
| last flight | the first lesson again | the stair ends 3 m under the belfry hatch: bolted from above in A, rotted open in B. One jump at the top of the stair with the switch in the air, the aerial switch of the lower street (7.12, T6), and under it the first thing the game taught: a way closed in one moment only (T1) |

Each floor ends at a window that shows its district as the player left it. A household that was helped may leave a small help on the stair (a rope, a board); it shortens a floor and never opens it.

### 5.2 The belfry

A ring of stone arches under the great bell with the signal mast above it: the one place from which every district is seen in both moments.

- **The result before the choice.** B is computed from A, so the present seen by switching here is exactly the present that will follow: kept households are lit, the others dark. The map shows kept households as warm dots. A player who sees dark windows can go back down and help; nothing tells the player to.
- **The last act is small.** E passes the flame of the lantern to the three lamps one after the other; at the rope E asks RING and is held for two seconds so it is never pressed by accident. Nothing needs timing.
- **The lantern gives its flame.** At the first toll the lantern's flame goes out and does not come back; Tab does nothing from then on. It is the one cost in the game, paid by the one thing the player has carried since the first frame, and the only place where E does something that cannot be undone.
- A save at the foot of the last flight lets a player who finds the town less kept than wished go back and help.

### 5.3 The storm and the twelve years

Staged, not played; about a minute, and a long press skips it.

1. **Uphill.** The bell tolls three times. People go up the stairs and lanes with what they prepared, the boats cast off, the streets empty. The scene is made from the list of households that kept something.
2. **The storm.** Shown once, when nobody is in its way: a wall of cloud, the swell, rain, the sea coming up to the tide line that B shows on the walls, the wind taking the awning of the theatre. The lamps of the mast burn through it. If it costs too much, the storm is cut.
3. **The sweep.** The ripple of the switch leaves the tower as a slow ring across the whole town, and the ledger is seen running at its front: inside, twelve years on; outside, the evening. Seeds become trees, raw timber falls to a stain, iron rusts as it was left, people age at their doors. The whole game in one image.
4. **The morning.** The camera cuts to the first frame of the game on the quay in the light of a clear morning. Three looks depending on how much the town kept: a few lived-in houses on the heights, about a quarter of the town lived in, a harbour at work. All are complete endings and none is behind a hidden thing.

### 5.4 The walk and what the town remembers

Control returns on the quay, in the town the player changed. Each person who kept something stands where they stood in the evening, twelve years older, and says one short line in Japanese that recalls the favour without explaining it. They know the traveller, who is exactly the age of that evening. The line is the whole reward of a favour. The first person on the quay is the woman of the first lit window (7.12, T0 and T2); the last is whoever the player helped last. The traveller may walk the whole present for as long as the player likes.

## 6. Art direction

### 6.1 Style and scope

**Simple forms, rich atmosphere.** A stylised harbour diorama, not a voxel world or a photographic reconstruction: irregular terrain, terraces, walls, rooflines and the bell tower, in low- to mid-poly geometry with clear silhouettes. Geometry is added where it changes the outline, explains function or helps navigation. Detail supports navigation and never replaces it. The look is drawn in ink and flat colour (6.10).

### 6.2 Materials and surface detail

Stone in broad uneven courses; wood with grain along the plank (raw timber pale, tarred timber black in both moments, 3.9); plaster with broad variation; terracotta tile in related variants; brass, iron and verdigris only for functional details. Lamp glass is the one clear material, and a lit lamp is the warmest thing in any view.

### 6.3 Light, sky and distance

One sun or moon with sky and ground fill, plus the lamps of the town. The numbers are in `[lighting]` of the config; these are the rules and the reasons.

- **The sun and the moon cast shadows; lamps do not.** Shadows take most of the direct light and none of the sky light, so a shadow is never black. The shadow box follows the camera on the texel grid, so shadows never crawl.
- **Every lit lamp of the model is a light**, and flickers a little with a phase of its own. In A the streets are in the sun's shade and the lamps read against it; in B they are the only light but the moon, and the lit ones along the main path read as a trail of pools.
- **What the player did is a light too.** The lantern lights its surroundings in both moments; the lamps of the mast, lit from the lantern, light the tower. The world answers with light.
- **No lamp is needed to read the route.** The route, the next landing and every interaction read in moonlight alone. A lamp helps the eye and never carries the game; gold means use.
- **The light has a style as well as a physics:** hard tones of the sun, cool sky light in the shade, drifting cloud shadows, rim light, lamps in soft rings, painted stone, light rays in the air, a haze that leans to the hue of the moment, and a grade. All are one master (`style`) and a plain view (L) shows the same light without them. The style never carries a rule: a landing, an edge and an interaction read in the plain view too.
- **Sky and distance:** a procedural gradient (muted blue-grey to pale gold in A, deep grey-blue to a misty cyan-grey in B) and restrained fog. Fog and shadows never conceal the next landing or an interaction.

### 6.4 The same town at two moments

| | A: the evening | B: the ruin | B: kept |
|---|---|---|---|
| Light | long amber sun, cool soft shade, golden haze | cool moonlight, deeper blue-grey shadow, low cold mist | the moon, with warm windows and smoke |
| Weather | still air, a flat sea, cloth that barely moves: the held evening has no clock | a fine steady rain, a drip at every eave, wet stone (6.11) | the same, and the dry circle of the lantern in it |
| Built surfaces | dry stone, whole doors and roofs, bunting, stalls | damp bases, grey wood, rust, selective roof damage | old stone with new timber and patches of new lime wash |
| Timber | pale (raw) and black (tarred) | pale: gone or a grey stub; black: standing | new timber beside the old |
| People, boats | at stalls, doors and posts; boats moored | a few, on the heights; wrecks | the same people twelve years older; boats drawn up |
| Marks of the storm | none | a tide line and silt on the walls | the line stays; the street is swept |

Changes follow drainage, exposure, damage and disuse, not a uniform filter. Enough geometry is shared to recognise the same place at once, and in greyscale the moment must still read through silhouette, value, damage or signs of use. The kept look is the warmest and smallest thing in a street; a trail of lit windows leads up the heights.

**The evidence of the storm in A.** Long swell under a clear sky, birds gone from the cliff and roofs, flags and washing stiffening near the water, a band of cloud on the horizon. None is a warning a stranger could act on; all of it is what the keepers read.

### 6.5 District identity and vegetation

Harbour: hoist, warehouse doors, mooring posts, boats. West, market and lamps: awnings in mustard and red, timber stalls, brass lamps. East, the locks: verdigris, sea-blue shutters, wet stone. North, theatre and cliff: slate, oxblood, a pale stage. Growth follows moisture, soil and shelter, and little stands in the middle of an intact route. Props and planting say where the player is or point to the next route; no door or platform that looks usable leads nowhere.

### 6.6 Water

One stylised language for sea, harbour, pools and channels: scrolling normals, stronger reflection at shallow angles, colour by depth, restrained foam. A is warmer and clearer, B deeper and cooler. In A the harbour breathes slightly out of step with the tide, one of the three signs the keepers read.

### 6.7 Character and lantern

The traveller is a slim hooded figure in a knee-long blue-grey cloak with an amber-ochre lining, a satchel and a strap, a lantern in the right hand, the same in both moments; the face is a dark void. The mesh is built on the CPU each frame from a pose, with no cloth solver and no clips: the foot under the body never slides, and the cloak moves with the wind of the run, a fall, a turn and the ripple of the switch.

The lantern is the strongest warm accent, so nothing else on the figure is amber. It is one model in both states: carried, it sways with the stride; set down, it hangs from a small iron post with its glass at the centre of the circle.

### 6.8 First playable art pass

Work on the quay to the sea gate first: a tight passage, a water edge and the view to the tower. Check paired A/B views from the same camera in colour, in greyscale and on both machines before extending the pass. The first frame must show the heap of wreck, the winch of the sea gate, black piles standing where pale posts are stubs, the three dark lamps of the mast and, across the harbour, one lit window (7.12).

### 6.9 One style for the whole town

The town reads as one town, not one orange, because palette, shapes and engine each have rules. References: the Ligurian coast (earth pigments in lime wash), Dubrovnik (one limestone, one tile family of several ages, plain houses made important by composition) and Kiki's Delivery Service (permission to combine a clock tower and a red-roof silhouette).

1. **One stone** family in hue, differing in value; **lime wash in eight earth pigments,** one colour per house and never the neighbour's; **one tile in four ages.**
2. **Accents on purpose:** shutters, awnings, balcony flowers; gold stays the one colour that means use.
3. **Value before colour:** in greyscale the roof is darker than the wall and the street darker than the lightest wall. A dominant warm family, a secondary cool one and a small accent.
4. **B is derived from A, not chosen,** per material class: weathered stone in the moon, not ice. The cold belongs to the light and the warmth to the stone, and the lamps stay amber as the one warm thing.
5. **Three tiers of detail:** silhouette from 50 m, the rhythm of a facade at 10 to 30 m, sills and lanterns under 5 m; tier 3 is spent on landmarks, doors that are entered and the route.
6. **The town is painted:** stone, plaster, tile and ground take blotches and rain stains from the style of the light.

The palette is the table of `tools/map/town_view.py` (`PAL`, B derived from A by `render3d.Look`).

### 6.10 Look development: painted, warm against cool

The look is a painted one: soft hand-painted surfaces, crisp architectural silhouettes, ornament where the eye rests (about 15 buildings of consequence; standard houses plain; far houses volumes), and a terrace or balustrade framing each reveal. An ink line is drawn only where it helps play: on silhouettes against the sky and on the edges of walkable ground. A study in the game passes at about 70 % of the concept paintings in composition, colour and silhouette, and at 100 % in readability (walkable ground, puzzle objects, the gold of use). References: Dubrovnik, Valletta, the Ligurian coast, Porto, Mont-Saint-Michel and Taormina for the town; Karnaca (Dishonored 2), Stormveil (Elden Ring), Zelda and Piltover (Arcane) for the way a town is painted and read. Banners carry the three emblems of the keepers (box, column, sphere), never borrowed heraldry.

**Colour.** The warm family is the lit side and the cool family is shadow and sky. In A the lit face is peach orange and the shadow lavender, with the distance cooler and paler by a hue shift, not a grey. In B the lit face is silver blue, the shadow indigo, and the only warm in the view is lamps and windows; a walkable surface stays readable in the moon alone.

**The lantern in the dusk.** The lantern stays: its rule does not depend on light, and what failed in A was that nothing showed it. The remedy is a low sun (14 degrees), lanes in cool shade with the warm pool of the lantern reading on it, and the ring that shows the circle before the switch (3.2).

**The traveller's cloak does not change with the layer.** A colour swap at the switch looked abrupt, so the ripple carries it, lifting the hem like a gust as its front crosses the body. At 64 px, in greyscale, in both moments, the figure must read as a hooded figure with a lantern.

**The kit.** A house is made of parts, never a bare box, and the part is the unit the ledger later changes (roof, balcony, awning, shutters, pots, lamp, heaps). A part in front of a wall is never between 1.2 m and 3.0 m high. Facade parts as flat decals were tried and judged rough (6.12).

**Order of work.** Each step ends with a pair of screenshots from the same camera and waits for approval: colour in steps; the painted surface and the line; sky, fog and grade; rain; a street in volumes; the quay in the game; the lower town; the traveller; vertex AO; the A and B pair against the acceptance list (near, middle and far read as three layers in colour, greyscale and thumbnail; the lantern is the warmest point; the route reads in B with lamps off; lines do not crawl; frame time within budget on both machines).

### 6.11 Rain in B

**Why,** in order of weight: (1) the two moments are told apart by more than hue: A is the held evening, warm and still; B is the present and it moves, cool and in motion, so the difference reads in greyscale and thumbnail (principle 10); (2) A has no clock, and rain is the weather of a world that went on; (3) the ledger gets a picture: the roof is one of the five facts of a place, and in rain the open is wet and a roofed place is dry. A is not made a sunless blue hour: that would remove the sun tones and long shadows the look of A stands on and make both moments blue.

**What it is.** Drops that live in the world and are drawn in the ink line: near ones few, short and thick, far ones many, long and faint, with rings where they land and on the sea. A screen-space version was built first and rebuilt, because every stroke had the same length whatever its distance and nothing moved against the town. B also gets a wet look and an overcast sky.

**The reading.** The rain falls the way the moonlight travels, so the shadow map of the moon is the shelter map of the rain with no new pass. Thin rills run downhill so the player sees where the town drains. The circle of the lantern is dry, a warm still bubble in the rain.

**What the rain never does** (principles 3, 9, 11): fill a dry bed, lift silt, rot timber or grow a seed (B comes from the table of 3.9 only); make stone slippery; become a storm to wait out (the storm is shown once, in the ending); put out a lamp; fall in A; or know what the traveller did. It stops in the ending, so the whole game is under rain and the ending is the first dry day.

### 6.12 Buildings as volumes

**Why.** The sea front was first dressed with decals: flat patches a few centimetres off a flat wall. A decal has no depth, casts no shadow and gives the ink line no edge, so the pictures were judged rough. A study of a street made of volumes was judged to be the right level, and it is the minimum level for the whole map.

**The rule of relief.** Relief of 8 cm or more is geometry; paint is for what is under it (fallen plaster, cracks, the stain of the sea). A window is an opening through a wall 0.5 m thick with a sloped sill, a lintel and set-back sashes; eaves stand out; roofs are laid in rows of tiles.

**Three classes of building**

| Class | Which | How it is made |
|---|---|---|
| Hero and landmark | about 15 | written by hand; landmarks with the most care: a silhouette of its own against the sky from where it is first seen, its own wear in each moment |
| Standard | the rest of the near town | a grammar of the facade: storeys, bays, window kinds, balcony, roof, cornice, ground-floor use and loss in B are parameters |
| Far | beyond about 30 m | a box with a roof, a cornice and a grid of windows |

The grammar is where the saving is: a hero building costs a function of its own, a standard one a few lines of parameters. Landmarks are chosen by the route: what is seen from places of decision and what stands at the entry of a way (the church and bell tower, the clock tower, the market hall, the water tower, the customs house, the gate towers, the theatre, the watch post, the lighthouse).

**Loss in B is an operation.** A house takes a damage level from 0 to 5, the number of kinds of loss it shows: structure taken away, fallen stone at the foot, overgrowth, broken fixtures, bare stone where plaster fell. A standard building takes the level as a parameter; a hero building has its loss written by hand too.

**Measured.** The hero house of the study costs about 4,800 triangles, a standard shop house about 3,300; the whole street scene about 10,000. The GPU cost and the look of the ink lines on these volumes in the game are not known yet (KI-25).

## 7. The map

### 7.1 The map tool

The town is made by the map tool (`tools/dlmap.py`, docs/BUILD.md): the plan of 7.16 as data, built in volumes in both moments, held to its checks and written as the town file of the game; the tests then walk the town with the real body and prove that no way leads round the first puzzle. The tool will also write what guidance, the map and the ledger need as the puzzles are built: the goals of the main path, the beacons, the favours and the ageing facts of every place.

### 7.2 One hill town

The town climbs from a closed harbour in tiers to a crag at the back (7.16, map v3).

| Tier | Ground (m) | What is there |
|---|---|---|
| Harbour | -6 | the start: quay, piers, boatyard, customs house, moles, sea gate |
| Lower town | 0 .. 4 | the lane, the trident square, the fish market, the fork; the teaching ground |
| Middle | 5 .. 17 | west: market hall, clock tower, gardens on the sea cliff, the cistern under the market; east: the locks |
| Upper | 20 .. 30 | the theatre facing the sea, the tannery, the gatehouse, the wall lane, the land gate |
| The Rock and the cliff | 34 .. 44 | the plaza, the church and the tower (the finale), the watch post, the night bell |

### 7.3 Rules

- **A hub, three ways and a rock.** Three stairs part at the lower town, one to each district, each marked by its emblem (10.5). Each way climbs, drops or crosses in its own manner and ends at its keeper with the tower in view. The ways are joined by the Rock, not by each other.
- **Equal ceilings.** The three ways have the same number of beats (three, then a keeper) and reach the same difficulty at the last beat, because any may be the player's first or last.
- **Seen first, reached from an unexpected direction.** The turns of the route come from the main path itself.
- **Three heights in every view:** streets on several levels, roofs and arches over the street, the cistern under the market.
- **Each district one idea:** west down, east up, north high, the Rock over all.
- **The moments change the route,** not only the look: bridges, the aqueduct and water in A; fallen bridges, dry beds and broken walls in B.
- **Narrow, then wide:** each district opens with a lane or tunnel and ends at a view, and opens with a framed view of the tower.
- **A town, not boxes:** houses turned to their streets, nothing floats, and in B the town has let go (grass through the paving, figs in roofless houses, reeds in the harbour).
- **Ways meet only at places.** A way is 2.4 to 3 m wide (a gate 3 m) and bends with the ground as far as it can without coming near another way; two ways come together only at a place of the plan (a junction), and where the plan crosses two ways at different heights it says how (a roof, the aqueduct, a drop). A place that lies on the line of another way is moved in the plan, not patched in the town (`dlmap check`, the row "ways").

### 7.4 The main path

| Stage | What the player does | Ends with |
|---|---|---|
| 1. Teaching ground (7.12) | the switch, the causal rule, the ledger, the lantern, the switch in the air | the three gates of the lower town open, the tower in view |
| 2. West way | the seed and the terrace; the scaffold that stands because it is sheltered; the gardener and the vine; the weather glass hung again (8.3) | the gate warden's key; link: the west bridge over the cleft (a wreck in B), the conduit, the lift |
| 3. East way | the ballast crate and the dry bed; the tarred plank between two roofs; the third lock and the barge (8.3) | the lockmaster's key; link: the east stair and bridge |
| 4. North way | the gatehouse crate and the aerial switch; the prop of the side arch; the theatre awning lowered (8.3) | the watch captain's key; link: the cliff way down to the Rock |
| 5. The Rock | the tower opens with three keys; three floors and the last flight; the belfry (5) | the bell, the sweep of twelve years, the walk (5.3, 5.4) |

- The three ways open together and are taken in any order. Each is complete from the lower town alone; nothing done in one changes what another asks.
- **The way home is worth walking.** A keeper's key opens one way down to the lower town, and it must be four things: opened by the solution of its way and never before; one way, and down; through the building that has been seen from afar all along (the beacon of the way) and has never been entered; and at most 20 s. And it must pay: it saves at least 40% of the walk back to the fish market, or it holds the second copy of what the pair of favours of its district wants and saves at least 10%. Measured on the plan (`puzzle_cards.py`, walking up counts 1.5 m for each metre and down 0.5): **west**, the stair down inside the signal house to the west exit, 31 s of walk back become 17 s (45%); **east**, a ride on the freed barge down the four locks (7.5 m/s), 32 s become 25 s (21%), with a keg of tarred planks at the foot of the water tower; **north**, the dark passage under the watch post (lit only by the lantern) to the garden terrace, 59 s become 48 s (18%), with a roll of canvas in a niche. The east and the north cannot save more: the locks already run straight downhill, and the north keeper is 116 m from the fish market in a straight line. A walking shortcut back to the theatre, as first planned for the north, was a way back that cost 8 s more than the walk.
- The optional connections between the ways (7.16) are never needed by a way.
- A link is a connection, not a key: opened early it may let the player enter another way from the plaza, never past a puzzle of it.

### 7.5 The town checked

The town is held to the plan's checks (`dlmap check`) and to the tests of the game: the route solver proves that nothing behind the sea gate is reached before it is opened, in both moments and with the best body the controller has, and the real body walks the quay, the gate and the stair behind it. Of the 92 ways of the plan the body walks 35 from end to end (`kWalkedA`, which never goes down: 0); the rest are lines between places that the town does not yet carry a walk along (KI-36). The three ways are not tested as three; that waits for their puzzles (section 11).

### 7.6 Compact and connected town

The complete town and its winding climb stay, made smaller (7.14) by shortening empty approaches, not by scaling slopes or jumps. A sprint of about 20 s without a decision, a discovery or a landmark is a candidate for compression.

- A branch that only duplicates the main route is shortened or removed; a local shortcut is useful when it changes the next choice or removes a repeat walk.
- Optional exploration starts with a visible spatial question (a grate, a broken bridge, an unreachable terrace) and ends with an answer (a connection, a view, a lit window). No collectible justifies a branch.
- One spatial rule is taught at a time, first safely, then in a less obvious form; new geometry adds no verb.

### 7.7 The fabric of the town: fronts, blocks and a reason for every place

A hill town is made of streets and what stands along them. Every house has a front (its door within 0.9 m of it), is two deep at most, and what lies behind is a yard, a garden or a terrace. Open ground has a use, every place that can be reached has a reason (a puzzle, a view, a story, a favour, or a connection that changes the next choice), and what looks reachable is reachable or reads as scenery. **No lane opens a way round a puzzle:** a new lane joins the town only inside one way, and the route test proves no handle is reached before its step. No house stands in the sight lines from the quay to the three lamps of the mast (10.1).

### 7.8 The street network: blocks, squares and dressed walls

References: hill towns of the Ligurian and Dalmatian coast, the lower town of Dubrovnik, and the way Stormveil and Kakariko tie every district to a loop, a landmark and a view; Kevin Lynch's five elements (paths, nodes, landmarks, districts, edges) are the checklist. Parallel lanes are 12 to 15 m apart, joined by passages every 12 to 17 m, and a lane that does not join another ends in a loop, a square or a view. Every district has a node, a landmark and an edge, and density falls from the hub to the rim. A blank wall is not a street: the walls of a corridor are the fronts of houses, flat on the wall so the puzzles of the corridors can rely on sheer walls.

### 7.9 Rooms, windows and puzzles in the world

**Rooms.** Six can be entered: the signal house, the water tower and the watch room (the way home of each keeper, 7.4; each holds the one spare copy of what the favour pair of its district wants, a bundle of boards, a keg of tarred planks, a roll of canvas), the customs house (teaching: the ledger of the last fair, and what he stamps in A is the mark in B), the weaver's room (a story: the cloth of A is the rag of B) and the cooper's room (a favour). Each tells one idea by objects and never by text, has one door and no second way out except the way home. A window frames something that differs between the moments and belongs to a way, and has bars, so it is never a way in or out. **What can be used is gold in A,** dull iron in B.

**Why each puzzle is where it is.** Every puzzle has a reason an ordinary person would accept, and the scene says it:

| Puzzle | The reason in the world | What says it |
|---|---|---|
| Sea gate | the customs shut the harbour at night | a chain from the winch to the portcullis, a lamp over the winch |
| Canal crate | part of the customs cargo loaded across the canal | crates along the quay, a crane arm, sledge marks pointing at the canal |
| Plank | roofers are repairing the roof across the yard | tiles and trestles on one roof, bare battens on the other |
| Gatehouse crate | goods are hoisted in through a loading door | a hoist beam and rope, the cart that brought the crate |
| The tower door | locked for the night by three officers | three locks marked with the three emblems |

### 7.10 Buildings, and an open town with thresholds

A library of building types (row, altana, shop, portico, cottage, palazzetto) writes houses from a frame and sizes; a house is never higher than 1.25 times its width, and landmarks are written by hand (6.12). Parts of a house that stand out of a wall between 1.2 m and 3.0 m are limited to 0.3 m, because such parts were found to be ways onto roofs.

**An open town with shut thresholds.** The town is built as a town first, and the puzzles are thresholds in it.

- **No street is a tunnel:** both sides of every street are real rows of houses with side passages and courtyards.
- **A district is closed by what a hill town is closed by** (the town wall, the cliff, the gorge, water, terrace walls of 4.5 m, the backs of rows), and the line that closes it has one crossing: the threshold.
- **A threshold is something a town has:** a gate, a bridge, a stair with a collapsed flight, a canal with a quay, a passage under a house, a gatehouse, a lift. The puzzle works on the threshold and nothing else; inside a district nothing leads round.
- **A route solver judges:** no handle is reached before its step, and each stage opens at least a quarter more ground than the one before.

### 7.11 The town as a place to play: reasons to go

The town is small, so it has to be dense, and what is in it has to be worth a detour.

- **R1. A landmark before the way to it:** every junction shows a landmark that cannot be reached yet, and every landmark is seen from three places before it is reached.
- **R2. A beat every 25 m:** a puzzle, a room, a court, a view, a favour, a vignette that differs between A and B, a shortcut or a secret. 25 m is the aim of the composition; the plan fails its check at 60 m without one (7.16, rule 18), because the places of the plan are not all the beats (a vignette or a court of a block is not a place).
- **R3. A dead end ends in something.** **R4. A loop in every district,** of 60 to 120 m. **R5. Three levels in every view.**
- **R6. Compression and release:** a lane of 2.4 to 3 m opens into a square, court or terrace every 40 m.
- **R7. A reason to switch:** every district has a pair of things that differ between A and B and are found by pressing Tab where nothing says so.
- **R8. A puzzle is a threshold, not a tunnel.**

What holds a player in the references: a route that doubles back with a shortcut that opens behind (Stormveil); a hub that is returned to; something new every 20 to 30 seconds (Breath of the Wild); what is locked is seen first and knowledge, not an item, opens it (Tunic); a story told by rooms (Obra Dinn). They are a method, not a source of numbers.

### 7.12 The teaching ground

The harbour and the lower town teach the game before the three ways open. The models are the Great Plateau of Breath of the Wild and the opening of Elden Ring: a bounded place where every basic verb is learned by play and never by text, a first view of the world as the reward, a lure seen long before it can be reached, and then an open world. Portal's rule holds: one idea at a time, taught where it is safe, then twisted.

| Station | The one idea | What the player does |
|---|---|---|
| T0. The first frame | what the game asks, and the colour of what lasts | sees the three dark lamps of the mast, the heap of wreck, the winch, black piles standing where pale posts are stubs, and across the harbour one house with a lit window above the reach of the sea |
| T1. The switch | Tab | the heap closes the way west in B only; presses Tab, finds the quay alive in A with the heap not there |
| T2. The first seed | growth, and a favour | a woman by a pot of bare earth and a seed bag marked with an olive: plants it; switches: in B she is old at the door of the lit window and a stout olive stands beside it, a step to a shortcut. (The quay is under the sea's reach, so a seed planted there is salted and does not grow) |
| T3. The causal rule | what is done in A shows in B | turns the winch of the sea gate in A; in B the portcullis stands raised |
| T4. The lantern | the circle of A held in B | the last 4.6 m of the pier are gone in B (more than the sprint jump, 3.7 m); sets the lantern down in the middle of the last stretch in A, switches, crosses on the held floor |
| T5. The vista | where to go, and the lens | the top of the sea stair: the lower town opens with its lures, the ways that part, the tower with its three dark lamps |
| T6. The switch in the air | acting across the moments | stacks two crates in A at a barricade, jumps and switches at the top onto the fallen house of B |
| T7. The three gates | the choice | the three stairs open together, each with its emblem |

- T0 offers three things in any order (the heap, the woman across the harbour, the sea stair); nothing forces the seed.
- After the sea gate the lower town is a fabric, not a corridor: T6 is a threshold in it, with courts, rooms and favours at its sides, found in any order and none required.
- The pale stubs and black piles are the first lesson of what lasts. Nothing explains them; a player who asks why only some posts stand has the first reading of the ledger.
- The first sight of the storm is the sea itself: flat, with long lines running over it, and no birds. There is no enemy, and nothing chases the traveller.
- Safe failure everywhere: nothing in the teaching ground costs more than a wet step or a stair back.

### 7.13 Natural and free: how the map is composed

The town is composed like a place that grew, not a diagram of three corridors. Streets follow contours and districts sit on terraces. From the hub three landmarks stand apart, so each district opens on a visible lure and together they say "there is a choice". Each district has its main stair and a second way in found later, which joins local loops and never passes a puzzle. What a keeper's key opens is a shortcut to the next unseen view, never back to the start. The same wall is seen from below, walked along its top later and passed through its gate last. An optional passage is seen and not understood at first and paid with a view, a trace or a favour, never a collectible. Districts see and hear each other but depend on nothing in each other.

### 7.14 A smaller map that feels large

The map is made smaller and deeper: about five districts, each with a silhouette of its own, the whole town kept and no district depending on another. Work follows the number of buildings the player sees close, so the town is made smaller by having fewer places, not only shorter streets. It is made to feel large at no cost in area by four things: layers in height (several ways over the same ground); a far goal whose way exists in one moment only; two uses for every space (one in A, another in B); and buildings a little larger than the body asks.

### 7.15 Beyond the wall: the hills and the sea

What lies outside the town is drawn for what the player can see of it and nothing else: no collision, no route, no full terrain. Near is the town itself, middle is hills and coast across the bay as low-polygon forms in one draw, and far is ridges as silhouettes, each paler and nearer the colour of the sky. The hills take their colour from the fog so A and B share geometry, the sea is one plane with the water shader, and the outer layers take no shadow, ink line or rain. Each district has one thing in its outer view that is seen and not reached (a second tower, a ruin on a ridge): the cheapest way to draw the player outward.

### 7.16 The structure of the map

**Status: frozen (0).** The plan is `tools/map/map_graph.py` (69 places, 92 ways, 97 checks); the pictures are `town_map.py` (plan and levels) and `town_view.py` (the town in volumes in A and B, with the buildings of `landmarks.py`); `dlmap build` writes the town of the game. The game still has the town of 2026-12-02; map v3 below is the town that is built next, part by part (12).

| District | Idea | Keeper | Seen from afar |
|---|---|---|---|
| The sea front | the town shows itself: closed harbour, quay, gate, trident square, fish market | none (the start) | the mast, the lighthouse |
| The west | the market, down to the well and cistern, up by the garden terraces | gate warden | the clock tower, the market hall |
| The east | up by water: the locks to the water tower | lockmaster | the water tower |
| The north | the wall walk, upper street, theatre, tannery and cliff | watch captain | the theatre, the tannery chimney, the night bell tower |
| The Rock | the end seen from everywhere, a crag at the back of the town | none | the mast and the bell tower |

**Rules of the structure** (a break of one is a failed check).

1. **Not a line:** at least 12 independent loops in all and 9 in each moment (the plan has 24: 22 in A, 23 in B).
2. **A choice everywhere:** every district has at least three ways to others.
3. **A loop of 60 to 135 m in each part of the town, each with one thing the moments change,** from the table of 3.9 and no new row:

| Loop | The thing that the moments change (row of 3.9) |
|---|---|
| L1 lower town | the cooper's gate is shut in A; left open in A it stands open in B (rust) |
| L2 west roofs | a raw plank in A is gone in B; a heap of tiles is the step in B (rot) |
| L3 west underground | water in A, a way in B (silt) |
| L4 east mills | a tarred plank holds in both, a pale one in A only; basins water in A, silt in B (keeping) |
| L5 tanners | a wall of 3 m in A; a seed planted in A is a vine of 6 m in B (growth) |
| L6 north wall | an iron gate of the wall top in A; in B the top is fallen and a heap passes it (damage) |

4. **Two long loops, both optional:** round the town (about 590 m) and the aqueduct (about 280 m, A only). A player who never takes them loses nothing a way needs.
5. **The fork.** At the east exit of the sea front the player chooses: up the wall walk (high, long, the first great view) or along the flank lane (the locks). Both are complete, neither needs the other.
6. **Drops go down and never pass a puzzle:** three one-way drops that join places far apart (the wall lane to the garden terrace, the mill roof to the third lock, the aqueduct to the wall walk), and the three ways home of the keepers (7.4): the signal house to the west exit, the water tower to the first lock (a ride), the watch post to the garden terrace.
7. **Ways of one moment are found, not given:** B has the underground way (well, cistern, dry conduit, lift); A has the aqueduct catwalk and the church gallery (a view, and nothing more).
8. **A dead end gives something:** a view, a story, a shortcut or a favour.
9. **Landmarks are seen before they are reached,** and a place that promises one keeps its line clear (reserved lines, below).
10. **Three tiers** (low 0 to 14 m, middle 14 to 30, high 30 to 42), each with at least 8 places, and the ways between tiers are of more than one kind: stairs, a lift, the wall walk, a drop, a roof.
11. **Length:** the shortest run through the three keepers and the belfry is about 700 m. The game is larger than that run because of the loops, the views and the two moments, not because the walk is long.
12. **Rhythm: compression and release.** Every place is tight (a lane, a stair, an arch), open (a square, a court) or a vista. A main way is a run of tight places that opens: at least two releases, never three tight places in a row, and it ends on a view.
13. **The harbour is shut and is the only place outside the wall the player may go.** The quay is a platform between two walls of stone over the water, closed to the town by the sea wall; the sea gate is an arch in a block of that wall between two great towers with conical roofs, with a forecourt in front. At the two corners the ditch of the town wall is the sea, so a body that falls from the wall finds no ground. The mouth has a mole on each bank with a beacon and a gap that ships pass. The player may go on the quay, the piers and the stair to the water; everything else outside is seen and not reached.
14. **The quay is a working harbour, and the gate has a forecourt.** A port that is also a fortress (Dubrovnik, Valletta) has on its quay the buildings a port needs (warehouse, inn of the sailors, customs house), with the dwellings a terrace up, and its gate stands between two towers with an open square for carts, customs and a fountain.
15. **The wall is a cliff of masonry, and nothing leads out of the town.** From the inside the wall is a walk 5.5 m over the lane; from the ditch it is 21 to 26 m high, with a counterscarp that no jump climbs, and outside it the ground falls into a valley and rises in ridges. A check floods the whole walkable ground with the body of the game to prove nothing leads out.
16. **Reveals: compression, then release.** A reveal is a vista of the plan with a frame (a gate, a tower top, a balcony, a terrace) that shows at least two landmarks, where the tight place before it shows at most one. There are five: (1) the square behind the sea gate, after the lane; (2) a balcony on the first tower of the wall walk, 23 m up; (3) the terrace of the watch post on the cliff, the whole town in both moments with the sea behind; (4) the beacon at the end of the mole, the town from the sea; (5) the wall beside the land gate, the road out of the valley. The study holds each by rays against the study town, and judges each by a picture in A and B.
17. **Buildings of consequence.** A town of houses is not a place: the map has buildings known from afar and near, each made with its two moments.
18. **No way round a gate, and a beat every 60 m.** With every gate, roof link, link and lift shut, no keeper and not the belfry can be walked to from the fish market, in the past or in the present (the theatre led round the gatehouse in both moments, and the underground of B led into the bastion of the west, until `th`-`gh` and `wb`-`br` were made gates); and on every main way no stretch between two places that are more than a node is longer than 60 m (the west way had 106 m of bare approach until the west exit became a gate and the market stairs got a landing with the first look back over the harbour).

**The buildings of consequence** are drawn in A and B before they are modelled: on the quay the customs house, warehouse and hoist, two piers with a merchant ship and the sailors' inn; in the west the market hall (a way through), the clock tower and the weavers' chapel; in the east the water tower, the mill and the locks; in the north the theatre with its awning, the tannery stack and the night bell tower; the land gate; the church and tower of the Rock; the lighthouse. In B each takes the rules of 3.9.

**Districts have a language** in which houses, ground, gate banner and trees follow: the sea front in fishermen's colours with steep red tile and narrow tall houses; the west in terracotta and warm plaster with green terraces; the east in brick red and grey-green with dark low tile, mills and lock gates; the north in pale lime and slate, the tallest houses; the Rock in one stone.

**The ground inside the wall is terraces:** the ground of the plan cut along levels of 1.75 m, so the retaining walls follow the contours, as the terraces of a Ligurian hill do; a way is one surface with the ground and cuts its own level, a square is flat, a house stands on a level of its own (its lot breaks the run of a terrace wall, which is what keeps a long wall from reading as a ruler), a stair is one solid with a cheek wall of stone between two landings, and nothing hangs. A retaining wall is dressed with what stands no higher than the terrace over it (a coping flush with it or over the lower side), because a lip on a terrace or a way is a wall to the body; the hedges of the west stand behind it, in its gardens. (Until 2026-12-02 the steps were offset from block to block, in cells of 1.5 m: that made walls of every height between any two cells, and the ground was rebuilt.)

**The lower town** (the plan chosen from three clay plans): three terraces between the sea wall and the middle tier; behind the sea gate a ramp of stairs and a lane (the air step, T6), then the trident square with a fountain; three ways at once from the square (a stair on the axis to the fish market and the rim, a lane west and a lane east); four landmarks visible from the first place inside the gate and no stretch of the main way longer than 14 m without a beat. A landmark a place promises is a **reserved line of sight**: a house near the line may reach only its height less a margin, and a house that is too tall loses a storey at a time, then its roof, then its place.

**Map v3: the frozen layout.** The town is rebuilt after the concept overview of 6.10, taking its structure and not its drawing.

![Map v3: plan and section](images/map/map_v3.png)

- **The Rock is a crag at the back of the town,** rising out of the upper tier (Mont-Saint-Michel seen from the square); every tier is seen from the sea and the goal is behind the whole town. There is no water round it.
- **A river gorge runs outside the east wall,** from the mountains to the sea east of the harbour, with a waterfall; it is seen from the wall walk and never entered.
- **The water runs one way and every water has a source and an outfall:** the aqueduct takes water from the hills over the gorge to the water tower; the tower feeds the locks, the locks the customs canal, the canal the harbour by a culvert under the sea wall; a conduit from the tower feeds the cistern under the market hall, from which the great well draws.
- **The way of B only (L3)** is the well, the cistern, the dry conduit and the goods lift inside the Rock. It is dry in B because the aqueduct fell in the storm and the cistern was its tank; in A it is under water.
- **The west bridge** crosses the cleft at the foot of the Rock from the bastion; **the east bridge** crosses a narrow cleft between the theatre and the Rock; **the cliff way** comes down from the watch post. **The land gate** stays in the north-west over a dry ditch. **A sixth reveal** stands on wall tower 2: the gorge, the waterfall and the aqueduct.
- **The theatre faces the sea;** the watch post stands on the cliff above and behind it, so the awning cuts the captain's line to the sea (N4).

What the concept painting gets wrong and the town does not take:

| Fault | Map v3 |
|---|---|
| a dark spire in the middle | cut: the mast of the Rock is the one highest point |
| a lamp room on the summit tower | a belfry and the signal mast; the only lamp room is on the mole |
| the sea gate opens on water | it opens on a quay forecourt (rule 13) |
| the locks end at the sea wall | they run on by a culvert into the harbour |
| the aqueduct ends nowhere | it crosses the gorge and ends at the water tower |
| the theatre faces inland | it faces the sea |
| terrace walls as tall as the town wall | only the town wall is tall; tiers are held by retaining walls of 6 to 8 m crossed at stairs |
| the moles almost close the harbour | a mouth of at least 30 m with a beacon on each end |

**The places that move** (x, z, y in metres; every other place, every way, loop, gate and card stays). Checked on paper with these: the plan 97 of 97, the cards 121 of 121, no two places within 4 m at one level.

| Place | Where | x, z, y |
|---|---|---|
| `rp`, `chR`, `cg`, `tw`, `tt` | the plaza, church, gallery, tower door, belfry | -4, 54, 34; -5, 60, 34; -5, 60, 45; 2, 63, 34; 2, 63, 60 |
| `wb`, `br` | the west bastion, the west bridge | -44, 26, 17; -32, 34, 22 |
| `ci`, `gfw`, `lf` | the cistern, the dry conduit, the foot of the lift | -42, 14, 5; -30, 28, 10; -8, 46, 14 |
| `es`, `eb` | the east stair, the east bridge | 26, 4, 10; 2, 36, 24 |
| `th`, `uh`, `tn`, `ch` | the theatre, upper street, tanners, tannery chimney | 14, 28, 22; 32, 40, 26; 46, 36, 26; 42, 30, 26 |
| `gh`, `ghT`, `nw`, `ws`, `wd` | the gatehouse, its tower, the north wall, the wall stair, the north tower | 24, 52, 29; 34, 62, 33; 48, 62, 36; 58, 48, 30; 64, 58, 40 |
| `cs`, `wpo`, `nb`, `cw` | the cliff stair, the watch post, the night bell, the cliff way | 12, 64, 36; 6, 74, 42; 18, 86, 44; 2, 68, 38 |
| `wln`, `wle` | the wall lane, its west end | -18, 54, 30; -50, 46, 24 |

**What goes with the old scheme** when map v3 is built: the ring of water round the Rock, its drum and the bridges over the ring, the lift posts and the debris in the gorge, and every literal of the Rock and the gorge in `town_view.py`.

**The bar for the look of the map** is the street of 6.12, painted as 6.10 asks, warm in A and cool in B. Every place is drawn at that level by `town_view.py` before it is modelled.

### 7.17 The vertical map: the wall walk, the roofs and the tower

**Decided on paper, not yet studied in clay or in the model.**

1. **Three entries:** west by the market stairs, east by the flank lane crossed by the customs canal, north by the wall walk. The ways touch only at the Rock.
2. **The puzzles go home:** the canal crate to the flank lane, the plank to the mill lane, the air step to the lane behind the sea gate, the one choke every route passes.
3. **The wall walk:** a stair onto the town wall at the east end of the lower town, the wall top along the east wall as a graded walk (at most 20 degrees, with a parapet), and a stair down into the upper town. It takes about 25 s, so it has a beat every 25 m (the harbour below, passages with a vignette each, the locks and water tower, the first look at the upper town), and it is the first great view of the town and the sea.
4. **The roofs:** three declared levels (ground, middle, roof) and a roof outside a declared route stays out of reach. Roofs are two islands (the west roofs of the loop L2 and the mill roof of the east, each the place of a plank), never joined, with joints by a ledger link, a jump, a stair, a ladder or a switch in the air. At least two thirds of a roof route is walked, never more than two jumps in a row, none needing timing, and a miss costs a stair back. Where a hillside climb by jumps would pass a puzzle, the plan closes the ground with a wall, a cut or a steep face.
5. **There is no climb** (3.7).
6. **The tower has one way in, the door** (5.1). The broken wall and its breach were cut: the ending does not depend on them, and a second way in would have made the three keys optional.

### 7.18 Making and judging the map

**Three locks,** in this order; a change goes back to the earliest it touches: **paper** (the data in `map_graph.py` with its 97 checks, and pictures in volumes: a change is a line of data and a picture minutes later), **clay** (one district at a time: terraces, streets and lots as data, rays for what is seen, numbers for what is walked), and **the game** (the district into the town file by `dlmap build`, then the route solver and the tests, then the play).

**Three batches.** The frame (three entries, main way, keepers, wall walk, quay with customs house: still a line, only for proving the route); the loops (the loops, dead ends and their rewards, rooms, shortcuts home: no longer a line); the height (roof islands, wall ring, aqueduct, church gallery, piers). If time is short the third goes first (the aqueduct and the second roof island first).

**What saves work without taking from the player.** Built things are moved, not made new. B is never made by hand: it is derived from A by the table of 3.9. A loop costs proof, not geometry, so a loop is built where a place and a rule already stand. Houses are generated and about twenty buildings of consequence are drawn by hand.

Open items are in 14. Decided: the wall walk is the chain of the plan (the first tower, three more and the north tower, 100 m), the cliff way is the ladder up in A and the slope down in B, there are two roof islands, six rooms and no breach.

### 7.19 The coast and the reveals seen

The coast is what the player sees of the shore from the quay, the mole and the wall walk. It is seen and never reached: no collision, no route, no place in the plan (rule 13 of 7.16 holds). The bay has six sea stacks, foam along the moles, rocks at the waterline and ships far out, so the open sea is not an empty plane; the shore is wet rock and sand only in a cove. The west shore has the cove with a hamlet of fishermen's cottages (lit window in A, dark in B), a jetty and boats (afloat in A, wrecks in B): the one sign of people outside the wall, answering the lighthouse across the bay. The headland of the east bank has a path to the lighthouse and the keeper's house on its own ground. The road of the land gate is paved with cypresses so the embankment reads as a road.

The reveals have pictures in A and B (`python tools/dlmap.py view reveal_fm reveal_wa reveal_wpo reveal_mo reveal_lg`); every retaining wall a reveal looks at is dressed, and a camera behind merlons gets a balcony of its own.

## 8. Puzzles

Every way is made from the one ledger (3.9) and a few templates. Each puzzle is proven by the route solver (section 11) before it is kept.

### 8.0 The design language

The puzzles are written as cards (`tools/map/puzzle_cards.py`: 26 cards, 121 checks, held to the table of 3.9, to the body and to the plan), and their moments of understanding are drawn from the same data (`tools/map/puzzle_view.py`: the same place from the same camera in A, in B before the act and in B after it, for T2, T4, T5, W3, E3 and N3), so that the design is frozen as data and as pictures and not as taste. Its language is small.

- **One sentence.** In B there is a result with no cause; in A there is the cause; do it once and come back. The answer is always: that is why it looks like this now.
- **Three nouns.** A puzzle is about a *thing* (pushed, laid, turned), a *person* (given something to keep) or the *light* (the lantern). The teaching ground teaches each once (T3 the winch, T2 the woman and her olive, T4 the lantern across a gap), and then each way goes deep in one: the west in the person (what a person keeps, he puts where it grows), the east in the thing (water carries weight, and what it carries is what it leaves), the north in the light (a circle is a piece of the past that can be put down where it is needed). Each way has one act that only it asks (give, dam, place) and asks four different acts in its four beats, so no way is one puzzle four times.
- **The shape of a room.** The end is in view before the first act; the answer is in the room; at most two acts in A and two switches; one natural first plan that fails for a reason the table gives and costs a step back or gives the thing back.
- **The body decides the sizes.** A gap that the lantern holds is longer than the sprint jump crosses (3.68 m with the numbers of `[player]`) by half a metre and at most 5.0 m, so that one circle (7 m across) holds it with a metre at each end: the pier of T4 and the stair of N4 are 4.6 m. A rise that the lantern holds is more than the jump (1.5 m): the ladder of N3 is 2.1 m. A step is 1.2 m (a tree, a heap, a bank). The cards read the jump from `config/default.ini`, so a change of the jump is a change of the checks. **Everything that a card acts on is a thing of the table of 3.9** (the enum `Stuff` of `scene/Ledger.h`: a slab of stone is `Stone`, which no row touches), **and no place has two puzzles.**
- **Teach, twist, test, keeper.** Teach has no wrong plan. Twist is the same rule in a form where the obvious plan fails, and test joins it to something taught before in a larger space. Each way has one moment of understanding in its twist or its test (8.4). The keeper beat is the small last act that removes his trouble.
- **Seven favours, six rooms, three shortcuts home** (4, 7.9, 7.4).
- **The budget.** 31 in all: the 8 stations of the ground, the 12 beats of the three ways, 4 loops of their own (two loops are beats) and 7 favours. When time is short they go in this order: two pairs of favours, the aqueduct, the second roof island, the middle floor of the tower, the storm.

### 8.1 How a way is made

- **Three beats and a keeper.** Each way has three rooms: **teach** (the rule shown where nothing can go wrong, the answer in view), **twist** (the same rule in a less obvious form) and **test** (the rule combined with one idea taught before, in a larger space). The keeper closes the way: the last beat removes the trouble that keeps him from his instrument, and he gives his key. No way teaches a rule that another way needs.
- **The keeper's trouble is the goal of the way,** ordinary (1.1) and visible from far (10.2).
- **Favours, not errands.** Where a beat can be a favour done for a person, it is. Nothing is fetched across the town.
- **One idea per room, seen from the entrance:** the end of a room (the open gate, the tree to climb) is in view before the first act; the way to it is not.
- **The answer is in the room.** The ruin shows a thing with no cause (3.4); no clue is carried from another room.
- **A wrong try costs a step back,** and the solver lists any wrong plan that is not safe.
- **Hidden things pay the player who looked.** An optional room is entered by something seen and not yet understood.
- **A reason in the world** for every obstacle (principle 11).

**How to design a puzzle, backwards.**
1. Choose the picture in B: something the player wants to reach or pass (a tree to climb, a stair that stands, a heap to step on, a gate that is open, a boat on its slip).
2. Ask the ledger which rule in A makes it (a seed, a prop swapped for stone, a pushed crate, an opened gate, a boat hauled up).
3. Make the obvious plan fail for an ordinary reason the ruin shows: the nearest plank is pale and rots, the nearest soil is under a roof, the nearest person is of the wrong trade.
4. Put the evidence for the one plan that works in B: black piles stand and pale stubs do not.
5. Check what a wrong try costs, then hand it to the solver.

Borrowed from, without copying: the one-idea rooms of the Zelda shrines and the Elden Ring catacombs (the end seen first, the answer in the room, a hidden wall that rewards a player who looked) and the reading of a ruin backwards to its cause, as in Return of the Obra Dinn.

### 8.2 Templates

| Template | The thought | Rests on |
|---|---|---|
| Trace | "I did it there, so it is like this here" | 3.3; the base of all others |
| Grow | a seed planted in A is a tree in B; which seed, soil, sun | growth |
| Last | what lasts twelve years: black timber, stone, iron, a sheltered place | rot and keeping |
| Prop | a thing held up by timber falls when the timber rots; swap the prop for stone | prop |
| Silt | water leaves silt where it stood; a dam leaves a bank, a flow a bed | silt |
| Rust | an iron mechanism stays as A left it | rust |
| Entrust | give a small thing to the person whose trade keeps it | keeper of things |
| Lantern relay | a circle is carried across by hand, never by the switch | 3.2 |
| Held floor | a floor of A kept standing by the lantern is the one step in B | 3.2 |
| Aerial switch | the jump starts in one moment and ends in the other; never the only test of a room | 3.1 |
| Difference | a mark in both moments is worn differently in B, and the difference says what to do in A | 3.6, the DIFFERENCE view of the map |
| Favour | a person in A is hindered; clearing it shows in B | 3.3 |
| One circle, two gaps | B has two gaps; the lantern is one circle, put down at the one place that holds both (the lens shows the second); only in the north | 3.2, 3.8 |
| Hidden way | a wall of A that is a gap in B, shown by a draught or a light | 3.6 |

### 8.3 The ways

| Way | The keeper and his trouble | Teach, twist, test, keeper |
|---|---|---|
| Teaching ground | none | T0 the first frame; T1 the heap (the switch); T2 the woman's olive (growth: a seed on the quay is salted, one in her pot grows); T3 the sea gate (rust, the causal rule); T4 the end of the pier (the lantern holds the floor); T5 the vista; T6 the lane behind the sea gate (the switch in the air); T7 the three gates: see 7.12 |
| West: market and gate (the person) | **Gate warden:** the carpenters took his weather glass down and shut the house behind their scaffolds | **Teach:** a bare planter at the foot of a terrace wall of 3.4 m is seen in B; plant the fig in the sun and its limbs at 1.2, 2.3 and 3.4 m are a stair of three. **Twist:** the scaffold under the market shed stands in B and the one in the open is a stain: lay the raw plank on the sheltered one. **Test:** the gardener's walled garden behind the market hall: give him the vine seed and he plants it at the foot of the wall of the hall (planted by the traveller in the open without a wall it is a tangle); in B the vine is a ladder of footholds every 1.2 m to the ledge at the top of the wall. **Keeper:** fetch the weather glass from the carpenters' bench at the scaffold and hang it on its hook in the signal house |
| East: the locks (the thing) | **Lockmaster:** the fair's cargo barge is wedged in the third lock and holds the float of his tide board | **Teach:** a ballast crate pushed into the canal in A lies in the dry bed in B as a heap of stone, a step. **Twist:** the roofers' plank between two roofs of the mill lane: the tarred one stands in B and the pale one beside it is a stub. **Test:** the third lock: dam it with ballast crates across its chamber (a dam of boards is gone in B and leaves a bed); in B the silt that the water left behind the dam is a terrace as high as the dam, 1.2 m, up to the broken gate at the head of the chamber: the step over the 1.4 m of dry bed. **Keeper:** the valve wheel at the foot of the water tower, turned in A so that the third lock fills and the barge floats off, stays as it was left |
| North: theatre and cliff (the light) | **Watch captain:** the great awning and scaffolds of the theatre hang across his view, and his glass is out for mending | **Teach:** the gatehouse crate: a ballast crate pushed under the balcony in A, then a switch in the air onto its heap in B. **Twist:** a stone lintel over the side arch of the upper street is held by a timber prop; in B the prop has rotted and the lintel lies across the lane, unless a slab of stone was laid under it in A. **Test:** the stage house has lost its roof in B and the ladder to the fly gallery (2.1 m) and the catwalk over the stage (4.4 m of floor) are stubs: one circle, put down on the stage at the one place that holds both; this way over the back wall to the gatehouse is the second way round the gatehouse crate and is closed until then. **Keeper:** the awning's iron winch at the cliff stair stays as left, so an awning lowered in A is down in B, and the last 4.6 m of the cliff stair under his post are held by the circle |
| The Rock | none | the wreck of the west bridge (B); the lift lowered in A and climbed in B; the climb of three floors, the last flight and the belfry (5) |

### 8.4 The moment of understanding

The route solver proves that a way can be solved, not that solving it is interesting, so each way is built for one moment in which the first plan fails and the second is found by reading.

| Way | The first plan | What it shows in B | The second plan, found by reading |
|---|---|---|---|
| West | lay the nearest pale plank, or plant the seed in the shade | a stain; an empty spot | the black beam stands and the planter in the sun is the one with a ring: what lasts is black, and what grows needs sun |
| East | dam the lock with timber | the timber is gone and no step is left | the dam is made of ballast crates, whose stone stays |
| North (twist) | walk under the arch in A and leave it | the prop has rotted and the lintel lies across the lane | a slab of stone under the lintel keeps the arch open |
| North (test) | put the lantern down at the foot of the ladder, where the way starts | the ladder stands and the catwalk is out of the circle: the way stops 4.4 m short | the one place that holds both, on the stage under the middle of the catwalk: a circle is a piece of the past that can be put down where it is needed |

- Each way has one beat where the player is stuck for one to three minutes and then understands. The understanding is always the same sentence: that is why it looks like this now.
- **An uncoached test measures it.** A beat that is never stuck is too easy; one stuck for over five minutes lacks an answer in the room.
- **Three ways to read:** the ruin shows a thing with no cause; the colour of timber says what lasts; a person's trade says what he keeps. A player who has learned the three can predict B before switching.

## 9. Environmental storytelling

Main-route play does not depend on knowing the backstory, and story beats stay in places the player already explores, never in collectible-triggered scenes.

- **The last evening of the fair.** In A a wedding table in the court, nets drying, bunting up and stalls half packed; in B what survived, broke or was kept: a stub of the bunting pole, a bare planter, a stall counter with a lit window above it. Composition and props, never explanatory text.
- **Lit windows.** A lit window in B is the first light the player finds, and each belongs to a person the player may have met in A.
- **The three troubles are seen from far:** the scaffolds round the signal house, the barge in the lock, the awning across the cliff.
- **What lasts.** Black piles stand in B and pale posts are stubs, so the town explains its own ledger before anyone speaks of it.
- **The three signs** (the harbour out of step with the tide, the birds gone, the glass falling) are there for the player who looks; the keepers explain them only at the end of their ways.
- **Overlooks** frame a visible next destination.
- **Left untold:** where the lantern came from, the name of the town, who the traveller is.

## 10. Guidance and immersion

The player must always know what the game asks and where to look next without pressing a key. Help keys are for the player who wants more, not for the one who is lost. Nothing is written. The environment explains the next move before any marker is added: the destination is framed from the entrance, the next interaction has a recognisable silhouette, and A and B differ at the obstacle. One new idea is taught at a time and tried somewhere safe first.

### 10.1 Four layers of goal, and a fifth

| Layer | The player asks | The game answers with |
|---|---|---|
| Far | Where does this end? | the three lamps of the signal mast over the tower, in sight from the first frame, dark until lit in the belfry |
| Way | What is in this district? | the three gates of the lower town, each with its emblem; on entering a way, a beacon |
| Room | How do I get past this? | the room itself: the end in view, the ruin showing a thing with no cause |
| Favour | Who needs help here? | a person who stands wrong and looks at what troubles him; the lit window in B when it was done |
| Help | I am stuck | the flame of the lantern and H, the map, the lens |

### 10.2 Beacons

A beacon is a place the player can see and cannot yet reach, at the start of a way and of a room: the question, where the way to it is the puzzle. It is part of the town, never a marker. For each way it is the keeper's trouble seen from far: the signal house with the carpenters' scaffolds (west), the barge across the third lock under the water tower (east), the great awning of the theatre across the cliff (north).

**Why a mast.** The tower cannot be the far goal from the quay: the sea wall, 8 m in front of the start, hides it in both moments (measured by casting rays from the camera of the first frame). So the three lamps hang on a signal mast that stands over the tower and clears the wall.

### 10.3 The lantern as compass

Help is an object of the world, not a layer on the screen.

- **The embers drift (always on):** the lantern has ember sparks that rise and drift toward the goal (the first undone step of the main path, or the door of the tower when all keys are held). A flame that leaned was tried first and read as a thing on top of the lantern, so it was taken away.
- **It grows with need:** after 30 s without progress the lean grows and more embers come off.
- **H, first press:** the lantern is raised and a warm beam sweeps the place for a few seconds: it shows the place, not the act. **H, second press,** only after 90 s without progress so the player has tried first: a frame round the thing to use, joined to the lantern by a line of motes.
- The player escalates by pressing and by time without progress, never by distance to an answer. Guidance never points at a favour: a person who needs help shows it by his stance. Gold means use, and the lantern's colour is its flame.

### 10.4 The map: fog, memory and two moments

The map is an exploration reward, not a plan handed to the player. It is ink on tracing paper (A warm violet-gold, B cool teal-blue), not a satellite image.

- **Fog of the unknown:** the whole town is under fog from the first frame, so the player sees how large the place is and how little is known; walking clears it and overlooks reveal more.
- **Puzzle knowledge:** every puzzle still to be solved shows through the fog as a broad ring with a question mark, not a place or an instruction. Optional puzzles and secrets are never exposed.
- **Two moments:** the sheet of the current moment is shown, and DIFFERENCE keeps only what is not the same in A and B. Up to ten player marks in six shapes. No fast travel and no corner minimap.
- **What the player earned:** a household that kept something is drawn as a warm dot; one still to be helped is never drawn.

### 10.5 The glyph board

The quest system without words. Each way has an emblem readable at 64 px in both colours: a sphere for the west (gate warden), a column for the north (watch captain), a box for the east (lockmaster). It is carved on the stair gate of its way, on the post of its keeper, on its key and on its lock in the tower door; dark until the key is taken, then warm in both moments, and the post of a keeper who has given his key is lit and manned in B. The three emblems are the whole quest log: no list, no counter, no marker that names a task. The mast is not part of it: its lamps are the goal and are lit last.

### 10.6 The lantern's demonstration and the first minute

The lantern gets an early, safe demonstration in the harbour, before the first use that needs it (T4, 7.12). The game starts in B on the quay with the first frame fixed by the town file: the heap of wreck to the left, the winch of the sea gate left of the middle and the three dark lamps high in the sky right of the middle. A test keeps it so for several lenses and screens and proves with rays that nothing is in the way of any lamp in either moment. After 8 s without switching the prompt says TAB SWITCH WORLD; after 40 s, M MAP. The first minute is tested uncoached: does the player see the lamps, go to the sea gate without being told and say what the game asks?

### 10.7 The language of the world

| Sign | Means |
|---|---|
| a bare planter, a stub of pale timber, a gate rusted open, a bank of silt in B | something was done or is to be done in A, and the ledger says what |
| pale timber / black timber | raw, does not last / tarred, lasts |
| gold | it can be used |
| dark loose earth with a gold ring | a seed will grow here |
| a person who stands wrong and looks at something | a favour is asked, and where he looks is what troubles him |
| a lit window in B | something was kept; the person is there |
| the lean of the lantern's embers | the way, never the act |

### 10.8 Sound

Sound is a second cue. A: harbour activity, gulls, the murmur of a fair at its end, and under them a slow, long swell that is a little out of step. B: rain on stone, water and timber and none under a roof, wind, dripping, a few voices on the heights, no gulls, and a faint hearth sound near a household that kept something. The switch, a refusal and the placing of the lantern are told apart by sound. The bell is a deep, clear tone the whole town hears; hour bells are ambient and never a goal.

## 11. Limits and proof

The body walks at 4.4 m/s (6.7 sprinting) and jumps 1.5 m, one height, in 0.63 s; in the air it keeps its speed up to 4.6 m/s, so a walking jump covers about 2.75 m and the furthest gap from a sprint is 3.6 m, measured by `tests/test_player.cpp` and held by `tests/reach.h`; there is no climb (3.7). The table is what the main path asks; what the body can do is more, so a way round a puzzle is looked for with a maximal body in the route solver.

| Item | Main path | Optional routes |
|---|---|---|
| Horizontal gap | 1.8 m | 2.5 m |
| Step up | 1.2 m | 1.3 m |
| Switch in the air | most tried moments work | a few work |
| Landing | at least 2 x 2 m | at least 1 x 1 m |
| A miss costs | a stair back, or a wet step | the same |
| Slopes | streets 24 degrees, ramps 27, stairs 32 | - |

Proof is by tests that need no window and no GPU (`tests/`): the route solver plays both moments in order and lists any way round a puzzle; things and the causal rule; the lantern's circle; the town file and every street walked end to end; recovery places; the third-person body, camera and figure; the ledger against an oracle written another way on every combination of the five facts of a place (a seed in sun and soil grows, B is a function of A, every tree can be climbed in steps of 1.2 m); guidance; the map; the first minute; the maths of the light and the look run as C++. Planned: the three ways each solved on their own and in every order, the roof routes with the maximal body, the lens, and the tower (each floor solvable with its one rule only, the last flight not without the switch, the ending the same with no favours as with all).

## 12. Order of work and acceptance

1. **Movement:** third-person movement, sprint, a jump and a visible lantern, tuned against a tight alley, a raised ledge and a switch in the air.
2. **The map, paper first** (7.18): structure, reveals, coast, then the puzzles on paper as cards (8.0): the way beats, the teaching stations, the moment of understanding of each way, the favours and the shortcuts home. The picture of each moment of understanding is drawn before the game has it.
3. **The map in the game, by vertical slices (map v3):** first `town_spec.py` (the frame of the town as data) and the old scheme of the Rock taken out; then one slice at a time, each made complete and accepted at the four gates (0) before the next: (a) the quay, the sea gate, the trident square and the fish market with the teaching ground T0 to T7; (b) the west; (c) the east; (d) the north; (e) the Rock and the tower. Each slice: blockout walked by the body, puzzles in, played by the author, then the look of 6.10. Baked occlusion and light probes come on the frozen geometry of a slice.
4. **The ledger into the new map:** the facts of every place in the town file, B computed from A, growth, rot and keeping in the game, the held thing, the first seed, the lens.
5. **The three ways, then favours and people:** each way with three beats and a keeper, each tested uncoached; seven favours (the woman and three pairs); zero, some and all favours give the same route.
6. **The tower:** prototype the door, three floors, the last flight and the belfry, then the sweep (the ripple at slow speed, the ledger resolved in order of distance); verify the route in each of the six orders and all three looks of the ending.
7. **The storm, sound and text:** the evidence of the storm in A, the sound of 10.8, the lines of the people in Japanese.

Before the layout is changed broadly, the first district is reviewed with a new player: can the player find the route without coaching, explain why a trace appears in B and use the lantern unprompted at the first required obstacle?

## 13. Decisions

The decisions that hold now. How each came about is in the [Changelog](../CHANGELOG.md).

- **Two moments, one rule.** What is done in A is what twelve years make of it in B; nothing done in B changes A. B is computed from A by a short table (3.3, 3.9). Puzzles are designed backwards from a picture in B (8.1).
- **No villain, no counter.** The storm is weather; three keepers give their keys when an ordinary trouble is removed, so the traveller never argues; kindness is shown by the town, not counted (1.1, 4).
- **The finale:** a climb that puts three rules into larger spaces and ends in the first lesson; a belfry that shows the result before the bell; the flame given to the lamps; the storm shown once; twelve years in one sweep; a walk in which the town remembers (5).
- **The town:** one hill town that climbs from a closed harbour to a crag at the back (map v3, 7.16); the harbour and lower town are the teaching ground; three ways in any order, joined by the Rock and not by each other; an open town with shut thresholds; about five districts, felt as large through layers, a far goal, two uses of a space and slightly oversized buildings (7).
- **The map is data,** held to 97 checks: 24 independent loops, a fork at the east end of the sea front, a loop in each part with one thing the moments change, two optional long loops, six one-way ways (three drops and the three shortcuts home), ways of one moment that are found, a reward at every dead end, a rhythm of tight and open places, a closed harbour, a wall nothing leads out of, five reveals (7.16).
- **Guidance without words:** a goal in sight (the mast), beacons, the lantern's embers as a compass, H for more, the map, the lens and a small vocabulary of signs. No minimap, task list, compass bar or narration (10).
- **The first minute:** the sea wall hides the tower from the quay in both moments, so the far goal is a signal mast over it (10.2).
- **The look:** painted surfaces with crisp silhouettes and a line only on skylines and walkable edges, warm light against cool shadow; one palette; B derived from A as weathered stone in the moon; no lamp needed to read the route; a traveller whose cloak is the same in both moments (6).
- **The lantern stays:** its rule is independent of light; A is lit as a dusk with streets in shade; the circle is shown in A (3.2, 6.10).
- **Rain in B only:** so the moments differ in motion and sound as well as colour; ink-drawn, dry inside the lantern's circle, read as shelter through the moon's shadow map, never changing a solid or a rule (6.11).
- **Buildings are volumes:** relief of 8 cm or more is geometry; three classes of building; loss in B is an operation with a level (6.12).
- **The design language:** three nouns (thing, person, light), taught once on the ground and then deepened one to a way; every way four different acts and one act of its own; seven favours in pairs that cannot be ranked; six rooms; shortcuts home that are worth walking; written as cards that are checked against the table of 3.9 (8.0).
- **Proof:** nothing is kept that the route solver finds a way round (11).
- **How the work is done:** a frozen design changed only by an approved proposal, four gates before a push, map numbers in data, vertical slices (0).

## 14. Open

- **The ledger:** the five facts of every place and which objects carry a subject; tree sizes and the height of the heap to tune in play. Silt and prop are the least tried; growth is the most visible. A rule is added only after a puzzle that needs it has failed with the ones that are there.
- **The held thing:** which small things exist besides seeds, and whether the free hand is a rule the player feels or only a limit.
- **The favours:** the seven are decided (4); open are the gifts of each pair in the game and the thresholds of the three looks of the ending. **The ledger needs three keeper rows** (a roofer takes tarred timber, a sailmaker and a tanner take canvas) with their tests, before the pairs of the east and the north can be built.
- **The tower:** the order and layout of the floors, whether each needs the lantern, whether the last flight (one jump, one switch in the air, 3 m) is fair and a pleasure. A prototype decides.
- **The belfry and the ending:** whether giving the flame reads as a cost and not a punishment; the cost of the storm; the length of the sweep (25 to 40 s); whether a long press to skip is enough.
- **The lines of the people:** one short line each in Japanese.
- **The look:** the exact sun and lamps of A; whether B is still too grey or too blue; whether hatching is needed; the rain's slant, density and cost; the grammar and triangle budgets of the building classes and the GPU time of the quay in volumes (KI-25).
- **The map:** the exact line of the wall walk and of each roof route in clay, the line of the gorge and the waterfall, how far the view from the tower top reaches.
- **The gates in series:** the plan forces one gate on each way (west `sc`-`wb`, east `ef`-`l1`, north `uh`-`gh` or `th`-`gh`), so the teach and the twist of a way are forced by the route solver's proof of the ledger and not by the plan (KI-35). Before the model of a district its chain is made of three gates in series, in clay: the cut edges that every walk crosses are `lp`-`gE`, `gE`-`ef`, `l1`-`l2` in the east and `gh`-`cs`, `cs`-`wpo` in the north; the west has none before `sc`-`wb`, so `wp`-`sc` and the roofs of L2 need a gate each.
- **The story left untold:** where the lantern came from, the name of the town, who the traveller is, who lit the first window.
- **Tuning in play:** camera, sprint, ledge height and jump envelope on the reference route; the lean and timings of the guidance; the light against the moon of B and its cost on the laptop. If the tap on the ground feels late, the lens moves to the right mouse button (3.8).
- **The emblems of the gates:** a sphere, a column and a box are drawn in the study (T5, `puzzle_view.py`); their art in the game is open.
- **The pictures of 8.0:** The six moments of understanding of 8.0 are drawn (`puzzle_view.py`) and are open to the author's veto: T2 the olive of the woman of the lit window, T4 the end of the pier held by the circle, T5 the three emblems over the lower town, W3 the vine of the gardener, E3 the bank of silt behind the dam of the third lock, N3 the ladder and the catwalk of the stage house held by one circle.
