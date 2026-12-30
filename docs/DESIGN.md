# Design

What DualLayer is and why it is built this way.
The code as built is in [Architecture](ARCHITECTURE.md); what is done and open is in the [Changelog](../CHANGELOG.md).
Code comments quote the section numbers, so a number keeps its meaning; the appendix lists the retired numbers. The headings without a number only divide a long section.
The chapters describe the full version; 8.7 lists what the core version, due on 2027-02-18, does more simply.

## 1. The game

A third-person 3D exploration puzzle without combat.
The place is Namima Island (ナミマ島), a small invented island where Japanese is spoken, about 1980, on a day that ends in a storm.
Nagi (ナギ) carries her late mother's instant camera and steps into the photos that her sister Sora (ソラ) took that day.
Each photo returns her to a frozen moment: noon, evening, or the night after the storm.
There she changes small decisions that were not wrong in themselves, and so she saves the town.
The game is planned at about 60 minutes; the length is no goal and follows what production finds.

### 1.1 The story

The core rule of the story: there is no villain.
That night everyone did what was reasonable with what they knew, and together it became a disaster.
What Nagi changes are these small decisions.

Nagi, about twenty, studies at a university on the mainland; since her mother died she has seldom come home.
On the day of the festival she hesitates to the last, takes the last ferry and tells no one at home.
That evening the storm comes more than three hours early.
The storm surge sweeps away the people watching the sea on the quay, the stair collapses, the lighthouse goes dark, the fishing boats strike the reef, and Sora is missing.
Late at night, on the lighthouse gallery, Nagi opens the tin box that Sora left for her: a pile of Sora's photos and their mother's instant camera.
The first photo was taken on that very spot, and it glows in her hand.

She steps into the photos, mends the aerial, persuades Suzu, holds up the stair, and at last finds Sora in their mother's old photo studio.
The moment Sora knows her sister has come back, the miracle ends, and Nagi stays in that day.
The storm comes, the islanders are all in the church, and the lighthouse burns all night.
In the calm after the storm the sisters take a last photo on the lighthouse gallery.
Only Nagi remembers the night in which everything was lost.
Her name, Nagi (凪, a calm), is that ending.

### 1.2 The world

- The island: Namima (from 波間, "between the waves"), about two hundred people, Japanese-speaking. From low to high: the harbour, the market, the lanes, the church and the bell tower halfway up, the lighthouse on the summit. The map is chapter 7.
- The time: about 1980. Instant cameras, radio and diesel generators; no mobile phones. A few ferries a day to the mainland.
- The harbour's rule: once a storm warning is received, the harbour master closes the harbour and the ferries stop, whatever hour the forecast gives for landfall (the real practice).
- The lighthouse: an old one, a kerosene lamp with a lens turned by clockwork. It is lit at sunset, and every few hours someone must wind the clockwork and trim the wick.
- The **Akari festival** (アカリ祭, from 明かり, "light"): every year at the end of August a warm current brings masses of sea sparkle, and the breaking waves glow blue. That night the whole island puts out its lights and gathers at the shore to watch the glowing sea, and Suzu sings on the quay. The noon bell opens the festival; the day is stalls and bunting.
- That year the swell before the storm stirs the water, the sea glows brighter than ever, and everyone gathers on the lowest quay.

### 1.3 The people

Six named people, and Katsu (カツ), the ferry captain, who stands at the foot of the pier on the festival night: he calls out a warning, and has two sentences for whoever talks to him. Before the wave he has sailed again (1.6).

| Person | Who and what they are like | Role in the story |
|---|---|---|
| Nagi | About twenty, studies at a university on the mainland and lives there. Cool outside and warm inside; says little and says it straight; bad at showing what she feels, and cares the most | Growth: from keeping it in to saying what is in her heart |
| Sora | The younger sister, about ten. Adores her sister, misses their mother | Took the photos of that day; the one to meet in the finale |
| Teru (テル) | The father, the lighthouse keeper. Few words, a heavy sense of duty | Leaves the lighthouse to look for Sora |
| Suzu (スズ) | A childhood friend. Bright, laughs easily, sings at the festival every year; holds a small grudge that Nagi "went away and grew cold" | Where she sings, the people go |
| Kochi (コチ) | The harbour master, alone at the radio for decades | Hears only noise; on a warning he follows the rules: closes the harbour, calls the boats back, tells the church to prepare a shelter |
| Gou (ゴウ) | The mason, skilled, rushed off his feet before the festival | The stair thread |

Yuu (ユウ), the mother, a photographer, has died; she appears only in photos and in the studio.
The crowd is twelve people (6.7). One of them, the student Haya (ハヤ), is alive in the church in every night and stands on no list.

### 1.4 Names

Each group of people has one theme.
A word split or cut short reads like a name of an invented world, and one day the player suddenly understands it.
The rule: two-beat katakana, half of one word, one theme per group.

| Name | From | Hidden meaning |
|---|---|---|
| Yuu | 夕 (evening) | The names of the lighthouse family make one sentence: 夕凪の空を照らす ("lighting the sky of the evening calm"). The mother named her first daughter and put herself in front: ユウ + ナギ = 夕凪 |
| Nagi | 凪 (a calm) | The calm after the storm, which is the ending |
| Sora | 空 (sky) | 夕凪の空 |
| Teru | 照る (to shine) | The one who lights this sky |
| Suzu | スズキ (sea bass) | A fish that changes its name as it grows: she changed in the years Nagi was away. It also sounds like 鈴 (a bell: her voice) |
| Kochi | コチ (flathead, a fish that lies flat on the sea bed all day) | Decades at the radio; it also sounds like こちら, the word that opens a radio call |
| Gou | カサゴ (scorpionfish, which lives in cracks in the rock) | A man who works with stone |
| Katsu | カツオ (bonito, which spends its life on the open sea) | A life back and forth over the sea |

The other islanders, 18 of the 21 names of the list among them, all have fish names cut short (アジ, タイ, ハモ, ...).
The people of the crowd are those of the list, one face and one name: the name stands over what they say, as Nagi grew up among them. Each has one small matter (an apple for a grandmother without teeth, clogs on the wrong feet, a chair with three legs), said in the evening and ended in the night once they are saved (`data/talk.tsv`), so a name on the board has a face before it is read. In the memory one name is called aloud before the stage.
Rejected: introductions, a longer talk for each, and portraits beside the names of the list, which would do the remembering for the player.
The game never states the sentence: it is written in the mother's hand on the back of the old photo of the family of four on the studio wall (5.2).

### 1.5 What happened that day

| Time | What happened | Moment |
|---|---|---|
| 12:00 | The bell opens the festival. The tallest pole on the quay is the harbour office's radio aerial, and people tie the bunting lines to it as the handiest pole. Sora waits on the lighthouse gallery for the day ferry; her sister is not on it. She takes the first photo (N1) and decides to photograph all of "the festival her sister did not see" | noon |
| Afternoon | Sora photographs all over the island and writes the time and one line on each back. Gou props the cracked lintel of the stair with timber, to hold it until the festival is over. The fishing boats go out as usual | noon |
| 17:30 | The mainland starts broadcasting the storm warning, "landfall around midnight", repeated every so often. Kochi hears only noise and takes it for the weather | evening (still repeating) |
| About 18:00 | The wind rises, and the bunting pulls the aerial askew. Sora photographs Suzu on the quay in her stage dress, the bent aerial pole and the studio's door | evening |
| 18:30 | The ferry leaves the mainland. Katsu hears the warning, but the island has not closed its harbour and the forecast says midnight, so he thinks it safe | not visited |
| 18:50 | Sunset. Teru lights the lighthouse on time. Sora takes her last photo (E3) | evening |
| 18:55 | Sora puts the photos and the camera into a tin biscuit box and leaves it on her sister's bed (おねえちゃんへ). With a key she kept in secret she opens their mother's old studio by the quay, locks the door from inside, looks at her mother's photos in the darkroom and falls asleep | the evening stops at about 19:00 |
| 19:15 | Sora does not come home for dinner. Teru leaves a note, 「ソラへ　うちにいなさい。父」, and goes out to look for her | not visited |
| 19:30 | The last ferry comes in with Nagi aboard. No one meets her on the quay | opening |
| 20:00 | The glow of the sea is at its brightest, and the island puts out its lights. Nagi comes home: Sora is gone, the note lies on the table, the tin box on the bed. Teru has been to the studio and found it locked; he does not know that Sora has a key | opening |
| 20:30 | The storm arrives more than three hours before the forecast. The surge floods the quay and sweeps away the people watching the sea, Suzu among them; the boats are in distress at sea; the studio's ground floor floods | opening |
| 20:45 | The people of the lower town flee uphill and crowd onto the stair; the timber prop breaks and the stair collapses. Nagi, below it, goes up again by the west steps | opening |
| 22:00 | The lighthouse's clockwork runs down, no one winds it, and the light goes out. The boats coming home strike the reef. Nagi sees the light go out and hurries to the lighthouse | opening |
| 23:30 | Nagi reaches the lighthouse, too late. On the gallery she opens the tin box | the start of the game |
| 00:30 | The storm has passed, the sea has drawn back, rain still falls. The night that is explored stops here | night |
| About 01:00 | The rain stops: the calm, seen only in the ending | ending |

Sora's fate on the original night is only hinted at: her name on the list, a small shoe washed up at the studio's door.

### 1.6 Checks of sense

One answer a line.

| Question | Answer |
|---|---|
| How did she come home in such a storm? | The ferry left at 18:30 while the island's harbour was open and the forecast said midnight; the storm came more than three hours early |
| Why did no one meet her? | She hesitated until the last moment before boarding and told no one at home |
| Whom is the note for? | For Sora, telling her to stay in once she is home; Nagi reads it and understands that her sister is missing |
| Why did the warning not get through? | The bunting pulled the aerial askew, and Kochi heard only noise. No one did anything wrong |
| The captain heard the warning; why did he sail? | The island had not closed its harbour, so he trusted the island's judgement |
| Once the aerial is mended, why must the ferry stop? | The harbour's rule: a warning closes the harbour |
| With the warning received, why do people still go to the quay? | The forecast said midnight, and Kochi only had the festival end by nine; the surge came at 20:30 |
| Why is everyone on the lowest quay? | Watching the glowing sea is the tradition of the year, the glow was unusually bright that night, and Suzu sang there |
| Why did the keeper let the light go out? | The clockwork needs winding every few hours, and he thought he would find his child soon |
| Why did Nagi not light it herself? | She tried; she was down at the market when the stair fell, and came too late |
| Why was Sora in the studio, and why did the adults not find her? | She missed her mother, kept a key in secret and locked herself in; her father did not know she had a key |
| Why did a child raised by the sea not get out? | Ordinary tides never reach the studio, a surge like this comes once in decades, and she was asleep in the darkroom |
| Why were the photos not destroyed? | They were in the tin box, on a bed in the house on the summit |
| Why can she go back no earlier than noon? | The first photo was taken at noon |
| Why not go to Sora at once? | Once Sora knows her sister is back, the miracle ends, and no one else can be saved |
| Why do the people who met Nagi at noon not tell Sora? | Nagi asks them to keep it secret, as a surprise for her sister |
| Why not send Teru to fetch Sora? | Sora would then know too; and Nagi wants to fetch her sister herself |
| Are there two Nagis? | No: the moment she steps into that day she becomes that day's Nagi (rule 4 of chapter 3) |
| Do the islanders at noon not find her odd? | She says she came back early on a fishing boat; the boat is no ferry, so Sora, who waits for the ferry, does not learn of it |
| Why not simply tell everyone that a storm comes tonight? | The sky is still clear, and no one would believe it. Only what the listener can check counts |
| How does she get round the wrecked night? | The sea has drawn back; the stair is down, and the west steps, no longer than it, are open (5.1, 7.3) |

## 2. Principles

1. One rule: everything comes from one day. Between noon, evening and night there is one table of rules (3.14).
2. Knowledge is the only key: every act can be done from the start; what is missing is knowing why (3.4).
3. No failure: a mistake shows its result in the night, which is how the rules are learned.
4. Ordinary reasons: apart from the one miracle of the camera, everything has a reason an ordinary person accepts. People speak of their own worries and never name a solution. Nagi does not either: she says what she feels, after the player has seen it, and never what to do or why it happened (10.1).
5. Evidence must be checkable: people believe only what they can check themselves.
6. Clues are a net: every answer can be found in at least two places (a photo, a trace in the night, a line someone says).
7. The difficulty is in thinking: no precise control is ever needed.

## 3. Mechanics

The rules of the miracle, which is the mother's instant camera.
The game never explains why it works; the rules are clear and stay the same.

1. Entering: at the spot where Sora took a photo, Nagi raises the camera and sees that moment laid over the viewfinder; the shutter takes her into it (3.1).
2. Three moments: the night (the base), noon and evening. Each photo belongs to noon or evening, and the photo decides where she appears; inside, she walks freely over the whole island. Time does not flow in a moment (3.12).
3. Going back: she can return to the night at any time; from noon or evening she can also step straight into another photo (3.1).
4. She becomes that day's self: once she steps into that day she is that day's Nagi, and the hesitating Nagi on the mainland no longer exists beside her. To the islanders she says she came back early on a fishing boat. There is only ever one of her.
5. Changes carry forward: what changes in an earlier moment appears in the later ones (3.3).
6. The end of the miracle: when Sora knows her sister is back, the miracle ends and all the photos fade to white. Being seen by Sora counts as knowing (3.15).
7. Keeping the secret: Nagi asks the people she meets by day not to tell Sora (3.11).

### 3.1 The switch

| Act | Key (provisional) | What it does |
|---|---|---|
| Raise the camera | hold the right button | a first-person viewfinder (frame lines, film grain); what it shows is below |
| Press the shutter | the left button, camera raised | at a photo's spot it enters that moment; with a photo laid over the view but not in line with it, Nagi says so (5.1); elsewhere it does nothing. The shutter has two uses only: entering a photo, and the last photo of the ending |
| Back to the night | hold Tab for about 1 s | from noon or evening back to the night |

- From far away the viewfinder shows only its frame and hints at nothing.
- Within about 20 m, facing roughly along the photo's view, the photo from the album is laid over the picture, half transparent, more opaque the closer the position and the direction.
- With the photo the sound of its moment comes: swell, gulls and the festival's drums of the noon, wind and bunting of the evening. While the photo is faint it is faint and dull, and the ambience makes room for it; it grows louder and clearer with the photo (`sound/Mix.h` PhotoHeard), so the ear too says warmer or colder. Without the raised camera, or out of reach of a photo, nothing is heard. The author chose it by ear beside the version before (2026-12-29). Rejected: a sound at the match alone, as it was, because it confirms and does not guide; a sound near a spot with the camera down, because it gives away where to look.
- At the right spot the photo and the world line up, the frame turns warm, and its sound opens fully, with the bell in a photo of the noon; only then does the shutter work.
- At a match the view settles onto the photo's exact spot, so what is near (a railing) lines up as well as the harbour behind it, and the shutter changes the moment without a jump. Rejected: a match of a few centimetres, because holding still on the spot is no puzzle.
- On the shutter the two pictures are composited in the shape of the viewfinder, and she steps into the moment: the square of the finder stands for seven tenths of a second as an instant print with its white paper, on whose wide foot the place and the hour are written, then comes nearer, ever faster, until it is the whole picture (the composite of 12.1, `render/LayerRipple.h` Shape::Print). On the way there (play test, 2026-12-29: the step was flat, though it is the core of the game) the shutter flashes, the picture comes up on the pale paper as an instant photo does, and the light of its day falls on the night round it; the night rushes past as it comes near and she takes a step; and the day is too bright for a moment to an eye out of the night (`shaders/ripple.hlsl`). The first step of a game takes 2.3 s and the view then goes round to her side, to see what she makes of it; every later one takes 1.4 s and stays behind her. Her own motion for it is not made yet. The way back to the night is the circle round her. Rejected (2026-12-27): the circle for both, because it has nothing to do with a photo, and the step in was over before it was understood; and a print without words, because in blind reviews of a filmed run nobody could say which photo had been chosen, and evening or noon is the choice.
- The overlay is the photo itself. Rejected: the moment rendered live in the viewfinder every frame, because it costs half a day more, doubles the GPU cost while the camera is raised, and looks little different.
- Going back, she returns to where she stands; if that place is under water or in ruins in the night (the check before a switch), she returns to where she entered the photo.
- A switch in the air is never needed (11).
- Rejected: the lantern as the device of the switch, because a photo is a door, a clue and evidence at once (3.13), one thing with three uses, and the story grows from it.

### 3.3 The causal rule

- What changes at noon appears in the evening and the night; what changes in the evening appears in the night; what is done in the night changes neither noon nor evening.
- A later moment is the earlier moment's state plus what the player did in that moment, derived by the table of rules (3.14). No history is stored.
- A photo is rendered live from its spot in the state of the world at its moment. Every photo follows a change of its own moment or an earlier one: once the bunting is tied to the lamp pole, N2 shows it there and the pole in E2 stands straight.
- A photo of the evening that has become another picture has a red pencil dot in the album until she has been in it again (`data/changed.tsv`, two of ten). No line says what is different: the second look at the same place is the player's own. Rejected: a line of Nagi's, because 「……スズの写真に、スズがいない」 was read as another accident; a word for every photo that is drawn again, because most differ in nothing that is seen; the evening's photo opened by itself, because it takes the finding away.

### 3.4 The knowledge lock

- The **knowledge lock**: every act can be done from the start (the bunting can be untied from the start); what is missing is knowing why.
- One loop takes about 5 to 10 minutes: a result seen in the night, a clue found in the night, the matching photo and its spot, entering, a change, and the return to the night to see the result.
- The moment of understanding always comes from this: the night is as it is because of one small thing at noon.
- Words said aloud are knowledge too: Nagi's line from the heart to Suzu appears only after she has read Suzu's letters in the night (8.9).

### 3.5 Traces

The results in the night are placed by flags.
A **flag** belongs to each thread and each favour and controls a set of props and people; no scenery is made for a combination of flags.
The ending reads the same flags (5.4).

| Flag | What changes in the night once it is set |
|---|---|
| Aerial | the result in the night of 8.8 |
| Stair | the result in the night of 8.10 |
| Sea watch | the result in the night of 8.9 |
| Favours, three | the results in the night of 8.6 |
| The lantern at the lighthouse door | it burns under the hood (10.6) |
| Teru's lamp | it stands beside him on the market square (8.11) |

For each person saved, that name is ringed in red in the notebook; the board at the church door is meant to follow, but its sheets are one fixed list so far.
Who of the saved has a figure is seen in the night: Suzu and the people who came to hear her, and Gou, stand in the church, and Kochi sits at his radio again.

### 3.6 Objects

| Act | What it is | Code |
|---|---|---|
| Push a heavy thing | E grabs and pushes. Gou's handcart with its stones and a crate of apples (8.10), on level ground only | `Shove` |
| Untie, tie | E, up to 1.6 m away: she steps up to the knot, turns to it, and the line changes once her hands are there. Rope, bunting, canvas: untied in one place and tied in another; let go of, or carried off past its length, at noon it is tied to its first place again by the festival people; the bunting let go of in the evening lies on the quay where it fell, and is picked up there (8.8) | `Ties`, `KnotWork`, `data/ties.tsv` |
| Change | E. A thing that is no rope goes the same way (8.6): the candles are changed for the lamps beside them, once | the same table, a line whose fixed end is `-` |
| Carry a small thing | the lantern at the lighthouse door, from its stone to its hook, once (10.6) | `LanternWork`, `data/ties.tsv` |

The **place facts** (open sky, under the eaves, below the tide line, bearing a load, tied down, the aerial's line) are named in `tools/map/island/rules.py` and given to each place of `data/ties.tsv`, and the table of rules reads them.
Not made: free physics, throwing, an inventory, timers.

### 3.7 Player and camera

#### Movement

- Movement has weight: a start answers the keys at once with about half the speed, and the first step pushes the rest. Three paces without stamina: a jog by default, a walk toggled on and off, a sprint while held. An edge is walked off: the body keeps its speed, falls and lands with bent knees.
- There is no jump (author, 2026-12-24). A step of up to 0.45 m is walked and anything higher is a wall. A jump of 1.5 m was built and removed: with it turned off the solver of the ways still reached every find of every thread once a few stairs were set right, the walk to talks and photos asks nothing of it, and nine of the fourteen motions keyed by hand served it alone.
- There is no climbing. Rejected (2026-12-23): pulling the body up onto ledges of up to 2 m and catching marked ones in a jump. The solver of the ways reached the same places with both turned off, and neither the hands nor the skirt looked right in it.
- Flat roofs and planks are walked; tiled roofs are not: a body that falls on one slides off (7.4).
- Stairs are walked (steps up to 0.45 m), and the view eases over them.
- The height of the lighthouse is not walked (author, 2026-12-25): E inside the tower's door, turned to the way up, fades to black for about a second, and she stands in the keeper's room beside a trap in its floor; E before the trap or on it brings her down the same way. From there a ladder goes up to the lamp room and the gallery, and that climb is seen: E at its foot, the eye goes over to a view from under the ceiling (the row `view`), she climbs 1.25 m, and as her head comes to the hatch the picture goes black as at a door; after about 8 s she stands on the floor over it. Rejected (2026-12-28): a second view from the lamp room behind another cut, because in play the picture is no longer cut. One height moves both her body and her motion, so no hand slides on its rung. Down the ladder goes the fade: rejected was the climb played backwards, because it begins at the edge of the hatch, and no motion turns her round there. Rejected for the view: the camera behind her, which the ceiling and the edge of the hatch push into her back. Once she has gone up the ladder, the door leads to the gallery at once, and E at the west door of the lamp room back down; a loaded save has forgotten it. The links are rows of `data/links.tsv` (`scene/Links.h`), and the solver of the ways takes them as she does. Rejected: the winding stair of 18.4 m, because it was a long climb made again on each way to and from the gallery; a fade straight to the gallery from the start, because the keeper's room and its ladder would then be passed unseen.
- No fall damage. Falling into the water, or pressing R, returns her to the last way she stood on. Every way leads back to the quay on foot; a garden under a terrace wall, into which she can fall, need not.

#### The camera

- The follow camera starts 3 m behind at 55 degrees, a little above the head and looking slightly down, the head a little under the middle of the frame; the pitch is the mouse's alone.
- The wheel (or a settings row) sets its distance from 1.5 to 5 m; closer than 3 m the lens narrows toward 45 degrees and the head rises in the frame, so a close view does not stretch her. Where a wall pulls it in, it swings up and widens toward 70 degrees, so the figure stays whole instead of being cut at the hips (`scene/FollowCamera.h`). The swing turns the view by at most 57 degrees a second, two thirds of the pace of a look; as she raises the camera it is gone within the 0.4 s of the act, so that she aims where the player looks.
- A person who stands between the camera and Nagi is drawn as an even veil, one of the four samples of every pixel left, and whole again as she walks on (`scene/CastList.h` SeenShare, the sample mask in `render/ModelsSkinned.cpp`); the shadow stays. Rejected (author, 2026-12-30): a pattern of holes, because it was seen as a grid of dots; the mask written by the shader, because that turns off the alpha-to-coverage of the cut-out clothes and fills them with black. The copy of the depth leaves that sample out (`shaders/post.hlsl` PSNearestDepth), or a lamp behind the veil lost its glow. At two samples the veil is half solid; at one the pattern remains. The share falls with the distance from the line and over a third of a second, so that whoever she runs past fades and does not blink, and the slim things below do the same over an eighth. Rejected: pulling the camera in as before a wall, because it would jump at everybody she walks past.
- In a room the camera comes no nearer than 1.2 m, whatever stands behind her (`scene/Boom.h`). What then lies between it and the inner face of the wall is cut away by the near plane of the projection, as the open side of a doll's house is, so she is always whole in the picture (`Boom::Cut`; the water reads its depth with the same plane, `lens` in `shaders/frame.hlsli`). In a room with a side or a ceiling under 5 m it stays within 2.3 m, so that a turn of the view has less to pull in. In and out it moves on a critically damped spring, about 0.3 s in and 0.8 s out, and out only when the way has been free for 0.2 s. WHY (play test, 2026-12-29: walls and rooms are unpleasant): the camera went as near as the wall was, in one frame. Measured in the seven rooms of the test `rooms`, she was not drawn in 12 to 24 of 100 directions, and one round of the view moved the camera 1.7 to 2.4 m in and out; along the ways of the played runs she was gone for 84 of 841 s. Rejected: rays ahead of her and beside the view that pull the camera in before the wall comes, because on the same ways they changed little and pulled it in where no wall came; the camera slid along the wall, because then it is no longer behind her and the hand on the mouse feels it.
- What is a room the plan says, one answer for the whole of it (`tools/map/town/indoors.py` `rooms_walked`, in the town file; `Town.h` `RoomAt`): twelve rooms with the height of their ceilings, a doorway counts to its room. WHY: a room was a place with a ceiling less than 3.2 m over her head, which 8 of 183 places of the radio room were, 29 of 204 of the nave and none of the lamp room; there the view swung to straight above her as she came in, and changed again a few steps on. Rejected: a higher limit alone, because arches and eaves come with it.
- Under an awning, an arch or low eaves outdoors a wall is cut as in a room, but the camera keeps its distance. WHY: the view has nowhere to go up to. Tried without it, and she was gone from the picture for moments on the landing of the harbour office.
- With the wall goes what stands and hangs before it: the cut grows to 0.5 m more than the wall needs (`Boom::kThings`), never into her (measured from her body and not from the point the camera turns round, which trails her: stepping back she lost her face), and what is left on her outline is drawn as glass (`SEE_CUT_BEFORE` in `shaders/seethrough.hlsli`). WHY: cut at the face of the wall, a coat on its hook, a cupboard or the leaf of a door stood in halves before her. Rejected: all that is nearer than her drawn as glass, because the shader cannot tell a cupboard from the wall beside it, and the street would be seen through that.
- Under the open sky nothing is cut: the camera stays before the wall, about 0.12 s behind the free way at most, and with less than 1.6 m of it the view swings on, down to 63 degrees, until there is room over her head (`town::RiseFor`). Where there is none, because she stands with her back to the wall, the eye goes up along the wall on a circle of 1.2 m about her head, no higher than where the picture still holds her (`Boom::Over`). Under eaves, and for the moment in which the view still swings down, she turns to a veil from 0.80 m on and is not drawn under 0.32 m. Before, the view that had swung down looked past her at bare ground while she was not drawn: of 13152 views along the played ways, half of them with her back to what stands beside the way, that were 466 and are 127; as a veil 1582 and 269. Rejected: a veil nearer than 0.32 m, because the eye is in her hair there and the whole picture is hair; the view turned to her chest by itself, because the way ahead goes from the picture and the player's look is taken over. WHY (author, 2026-12-30): behind a wall of the terraces lies the hollow inside of the hill, and the cut showed it. In a model of the played ways, with the view to four sides, the camera was behind something for 63 of 638 s outside and is for 9.5, all of it on the way in; she is not drawn for 17, before the cut for 51. Rejected: a cut along the wall's own plane, because the walls beside it stay hollow; down to 77 degrees, because it is a view from straight above and the sea is gone from it.
- A wall stops the camera; a post with room on both sides does not (`scene/TownPlayer.h`): the camera stays where it is, so it does not jump as she runs past a row of stalls. What stands between the camera and her (a post, a lamp, a branch, a beam under a roof) is seen through, as an even veil, one sample of a pixel's four kept so that it does not seem gone (`shaders/seethrough.hlsli`): a slim thing goes whole, found from the triangles at load as a line and a radius (`render/SlimThings.h`), because a hole cut in a post leaves strips and stumps; the arms and the head of a lamp go with its post, unless a wall or a branch reaches in among them; a wide one gets a hole of her shape with a clear outline. Rejected: a wide soft edge drawn with noise, because it stood round her as mist. The ground, the things drawn one by one and what hides no more than her legs stay whole, and so does everything in a view framed for something else (a letter on a desk). Rejected: a collider for each of them, because the camera would jump in at every post; moving them out of the way, because a town needs low lamps and leaves.
- In a room every solid stops the camera, the pier between two windows too, and it does not leave over a window's sill; by a door or an arch it may. The test `rooms` looks from every free place of seven rooms in 48 directions. Rejected: a pier is no post only where a sill or a lintel lies beside it, because the camera still left the church in 1150 of 31,776 views.
- In play the camera only turns. What a return shows (10.1), a line in passing, a hint or a scene of the night names is looked at from where the player's own view stands: yaw and pitch go there, and the eye goes on following her (`scene/ViewTurn.h`). The pace is that of a lift: each frame the speed wanted is the greatest from which the rest of the angle is still enough to stop, sqrt(2 a s), at most 86 degrees a second, so both ends are soft and a long turn takes longer than a short one: 90 degrees 1.7 s, 180 degrees 2.8 s. The view of a talk turns at the same pace.
- The player keeps the control. She walks on, and a held key keeps its way over the ground while the picture turns above it (`HeldWay`), or she would walk a curve nobody steered. The first turn of the mouse stops the view where it is, the rest of its speed gone in 0.12 s, and it does not swing back; the other looks of that scene are then left out. After a look the view returns only if neither a key nor the mouse was used. None begins while the hand turns the mouse, and none begins or goes on toward what she walks away from (`TownSession::WalksFrom`): the view followed a lantern she ran past until she ran toward the player.
- What a wall hides is not shown. A look needs a free line from her to the target and at most twice the distance it was framed from (`scene/InSight.h`); any other waits, and she glances there once when she comes to where it is seen, in the same moment and while nothing else is said; one that is in the picture by itself is left out. What she says of a result waits with its picture (10.1).
- The eye leaves her only for what is looked at from close, a step or two away: a sheet she reads, from above, a mark on a wall, from straight before it, whole (`scene/SheetView.h`), the work of her hands, the photo she shows (3.11). It goes there from the picture of now and back (`scene/FramedShot.h`), no faster than the view turns and at most 8 m/s; a step or the mouse ends it. In a look from close her body goes from the picture while she stands in its view (`FramedShot::HidesHer`), and stays out of it if the next shot follows at once; the pictures of the scenes keep her, as they are framed with her in them (`KeepHer`). Under a framed shot she is not drawn while the camera is in her head: she goes at 0.72 m and comes back at 0.90, each in one frame. She fades only as the camera goes to her eye and back.
- Cuts stay inside the scenes of chapter 5 that stop her. Such a scene begins from the view of now: it flies to its first picture when the way is free (Suzu's stage), else it turns there while the picture goes black (the step `turn` of `data/beats.tsv`). Before she may walk again the picture is with her: it flies back (the glowing quay), or opens on her own view while she is still stopped. The black at a door, at the hatch of the ladder and after a fall into the water stays, because there she is moved, and the camera has nothing to follow.
- Rejected (author, 2026-12-28, after a play test): a picture that cuts to its target between two short blacks of 0.3 s where a wall hides it or it is far off, and goes there in a straight flight within 7 m, because the view was taken from the player's hand. Rejected before: a flight to every target, because the straight way leads through houses and the lighthouse; a turn over a fixed time, because half a round then passes 300 degrees a second.
- The test `viewturn` holds the pace, the handing over and the held way; `camera` the same of the flights; `beatplaces` reads the table for a cut between play and a scene. A played run reports every frame in which the view turns by itself faster than that (`TownSession::WatchTurn`), so the whole game is checked by `tools/playthrough.py`.
- The shots of the overlooks (7.6) and of a landmark first seen (7.8) are not built.
- What the view turns round trails her by up to 0.4 m on the level (`scene/EyeFollow.h` GroundFollow), so a start, a stop and a turn on the spot reach the picture softened. Rejected: a spring with overshoot, because it swings at every stop.
- Raising the camera switches to the first-person viewfinder (3.1). Her right hand goes to the camera on her back first, and the view leaves for her eye when it has it; the whole act is 0.4 s, runs backward when the key is let go, and never stops her walk ([Architecture](ARCHITECTURE.md), The camera on its strap).

#### The torch

- The light of the night is a torch from home with a small beam: what it lights is what is seen. Rejected: lightning and the far lights of the church alone, because too little could be seen and play became tiring.

The numbers are in `[player]` and `[camera]` of `config/default.ini`.

### 3.11 People and talk

#### Meeting, talking, showing a photo

- E talks, to a person the picture shows: who is within reach but outside it is not offered, nor is a thing. Where a thing to push stands beside a person, E goes to the one nearer to the middle of the picture; rejected: to the nearer one, because a crate at her side then took the key while she faced Gou. There are no choices: E only goes on, and walking away ends the talk. The player's choice is which photo to show.
- E is one key. Of a person and a thing not read or used yet, both in reach, the one nearer to the middle of the picture has it; a door has it when nothing else does.
- The people are bodies: her step ends at 0.55 m from the middle of one and slides past (`scene/Crowd.h`). Nobody holds her fast: who appears where she stands stops only the steps that come nearer, and in a way too narrow to pass he gives way after 0.6 s. Rejected: the people among the solids of the town, because the solver would throw her out of one who appears around her, and the camera would jump at everybody it passes.
- Coming near, a person may call out a few words by himself; what he has to say begins with E, so nothing is missed in passing (the captain and Suzu in the opening, `opening.*` of `data/talk.tsv`). The portrait comes up beside the line in 0.45 s.
- Showing a photo: during a talk, Q raises the instant photos in Nagi's hand from the bottom of the screen as a fan of cards. The chosen one lifts and can be turned over to read its back. The wheel or A and D choose, Space turns the photo over, E or the left button shows it, Q, Esc or the right button puts them away; she stands still meanwhile. A line that the photo cuts short is said again after the answer.
- On showing, the photo flies to the middle of the screen, the camera moves briefly to a two-shot, from the view of now and back (`FramedShot`), and the other person looks down at the photo (the look at the player, given another target), pauses a beat, then speaks.
- A wrong photo falls back into her hand, and the other person only says 「……この写真が、どうかした？」: no failure and no dead end.
- Rejected: the notebook's album page opened inside a talk, because it breaks the picture of the talk and the photo no longer feels held.
- Keeping the secret: when a person first meets Nagi and that first meeting is at noon or in the evening, one exchange is added by itself (「私が帰ったこと、ソラには内緒にしてて」「……わかった。ソラには言わないよ」); never for Sora herself, nor at a first meeting at night, when Sora is missing. The exchange is said in full to the first person of the game; those close to her (Suzu, Gou, Kochi, Haya) greet her in words of their own, she asks it in half a sentence (Gou promises it unasked), and their talk goes on at once (`short.*`). The others are not asked: the town has passed it on, and one of them says so. Rejected: her line at every first meeting, because the same sentence twelve times over made the people a list to be ticked off, and three times over a reader still took it for a machine's.
- A second talk in the same moment has a word of its own (`again.*` in `data/talk.tsv`, the condition `again`): one short line that shows the person, takes their small matter a step further, or gives the player a reason to look once more. What holds a clue stands before it, so a clue is never lost to it. Rejected: the first line said again, because a person who repeats a sentence is a sign and no longer a person; a list of lines taken in turn, because nobody asks a third time.
- Belief moves through disbelief, doubt, belief and action, each step by a condition. Only Suzu goes all four steps; the others have lines of disbelief only (Kochi acts by himself once the aerial is mended, and the player pushes the block).

| Ability | What the player sees | How |
|---|---|---|
| Looks at the player | turns the head toward her as she comes near and keeps looking while they talk; when she leaves, turns slowly back (Suzu to the sea, Gou to the lintel) | the head and eye bones turn to the target, at most 45 degrees to the side and 30 up or down, smoothly (`SkinModel` `TurnInModelSpace`); 60 looked wrung on the slim necks. The body turns only in a talk, and only of who stands: turning on the spot slides the feet |
| Knows the time | at noon happy and busy; in the evening speaks of the wind; at night speaks of the lost | the moment as a condition of a line |
| Knows what she showed and did | speaks to the photo; mentions what she did; remembers in the evening what was said at noon (「昼間の話、ずっと考えてた」) | conditions: the photo shown, flags, known facts, whom she talked with in which moment |
| Doubts and can be persuaded | told of a storm tonight, each disbelieves in their own way; shown something checkable, they doubt, believe and act | belief |
| Passes word on | in a later moment someone talks about it (「スズちゃん、今年は教会の前で歌うんだとよ」「港が閉まったそうだ」) | conditions of other people's lines, read from the flags |

#### Talk as data

- A talk that Nagi walks away from is not noted: no flag, no known fact, and a first meeting stays a first meeting. Rejected: noting it at its first line, because she would then know a clue nobody told her.
- Talk is data. An entry holds who speaks, in which moment, its conditions (flags, the photo shown, known facts, a first meeting or not), a few lines (speaker, the portrait's expression, the text), and the effect when it is done (a flag set, a known fact added). The first entry whose conditions hold is used. A line that a scene says by itself teaches with a row `learn` beside it (`data/beats.tsv`): where a place is named only once and in passing, the notebook keeps it, and the place has the name that the map writes.
- The data is in `data/talk.tsv`, outside the code (12.1). Word passed on, remembered words and belief are all the same conditions.

#### How talk looks

- The interface is made of three materials only: instant-photo paper, notebook paper and Nagi's handwriting (the handwriting is not built, 8.7).
- Text is drawn from a glyph atlas baked from an open-source font; the 12-dot bitmap font is only the spare for a missing atlas. Rejected: the bitmap font for everything, because its dots clash with the portraits and the photos. The atlas holds distances from the outline, one size for all (`tools/font/atlas.py`). Rejected: an atlas of plain coverage, because it is right only near the size it was drawn for, and the letters go from 16 pixels to 216. Lines break by the Japanese rules, and a test holds that every character is baked.
- A talk looks like film subtitles: a dark gradient along the bottom, strong enough for white words over the pale paving at noon, no frame. Once a line is whole and has stood for a third of a second, the cap of E stands after its last sign, so nobody waits for a line that waits for them. The camera stays the player's (walking away ends the talk). As a talk begins it turns by itself to stand beside the two, 40 degrees off their line and round the middle between them, at the nearest place from which nothing covers either head (where walls leave no room at 40 degrees, on to 90 on both sides, first with 2 m behind the two and then with 1.4 m; behind the other only when that fails too); the first turn of the mouse ends that. The other person turns to look at her, and one who stands turns the whole body. Rejected: the view left as it was, because she is walked up to a person and then hides them; a fixed two-shot for the whole talk, because the player would lose the view.
- A line of a talk comes letter by letter, 16 characters a second (`[talk] letters_per_second`) times the pace of its speaker (`data/people.tsv`: the father 0.75, Suzu 1.25, a child 1.3), with a breath of 0.12 s at a comma or an ellipsis and 0.25 s at the end of a sentence (`text::Spoken`). There are no voices, so the pace is the voice: who is slow, who is in a hurry, and where one hesitates is seen before the sense is read. E while a line comes shows the rest of it, E again goes on. The rows are broken for the whole line beforehand, so no word jumps to the next row. Rejected: the whole line at once, because 「……」 was then only a sign; a line that cannot be hurried, because reading is at the player's own speed. A line in a scene goes on by itself and is there at once: it stays as long as it takes to read, four characters a second for a long one, the measure of Japanese film subtitles (`text::ReadSeconds`).
- The portrait is an instant photo: a half-length figure on white-bordered paper, 0.17 of the window's height, left of the subtitle, with the name in pencil on its foot; a change of expression is a change of photo. One without a portrait has the name on a strip of the same paper above the line. Rejected: 0.12 of the height, because a face was then 80 pixels wide at 1080 rows and its change was not seen; a gold name on a black box, because it was a fourth material. It stands at the same place whatever the length of the line, and only a caption without a speaker is centred; rejected: each line centred, because the portrait then jumped to and fro in a talk. Its photo is taken at noon and shown in the light of the hour (`render/Subtitle.h` PortraitLight), figure and sky together, red in the darkroom: a blue noon sky beside a line in the storm belonged to another day. Rejected: another ground behind the cut-out figure, because hair, ties and jackets have the blue of the sky and were cut out with it; a set of photos for each hour, because it triples the files that are taken again with every change of a figure. Rejected: large portraits standing at both sides, because they cover half the picture.
- The main characters have portraits, four each: neutral, smile, surprise, sorrow. The game takes them itself of its own figures (`tools/skin/portraits.py`). Suzu has four more in her stage dress, for the places where she wears it. Rejected: pictures taken in VRoid, because their light, hair and cloth are other than the game's. The crowd has names only. No voices.
- The faces in the engine blink and change expression with the line (6.7). No gestures for single lines: a talking idle stands in. The idles are keyed like the rest of the motion (6.7), for each of the main characters their own, `data/motion/<person>.toml`: how one stands tells who it is before a word is read. Teru stands on both feet with his arms hanging, and one hand and a nod are all his talk; Suzu keeps her hands behind her back and her weight never long on one leg, and a hand opens as she speaks; Kochi bends over his set, and on his feet holds a stiff back; Gou stands wide with his fists on his hips and looks up at the work. Rejected: one set of idles for everyone, because at the distance of a talk the posture is most of what is seen. Over the idle each has two small acts of their own, 4 to 5 s long: Teru sets his tie straight, Kochi kneads his back or pushes the glasses up, Gou wipes his brow, the old woman draws down her sleeve and claps quietly before the stage. An act is a hand, a look or a change of the leg, and the body is still again after it: no swaying. Two who stand together turn to each other, one asks and the other answers a second later (`data/company.tsv`): the woman at the stall holds a hand up over the fruit, the old woman laughs behind hers. Before the stage they clap almost together. On the market people do something every few seconds, elsewhere less often, and all of them leave it when Nagi comes near. The loops of listening, talking, eating, drinking, mending and waiting have two each as well (`<loop>_1`, `<loop>_2`), so that nobody holds one posture longer than about 12 s.
- People who are together in one view stand in a triangle, one of them nearer and lower, and each does something of their own: of one group at most one has the hands on the hips. What they do stands beside their place (`data/stands.tsv`, `data/ending.tsv`: `stand:saved`, `sit:hear`).
- The amount of text as planned: 6 main characters, 3 moments, about 3 groups of about 3 lines make about 160; the crowd about 60, the opening and the ending about 40; about 260 lines in all. The author edits the Japanese.
- The talk system is `scene/Talk.h` and `scene/TalkPlay.h`. The interface (`OverlayBatch`) draws colour blocks, text and pictures ([Architecture](ARCHITECTURE.md), Pictures in the overlay).

#### The houses of the names

- The houses of the names. The people on the list who are never met live in 12 houses, and Nagi can knock at their doors (E). At noon a voice answers from inside, of one who is not out in the town at that hour, and where all are out nobody does; in the evening the house is empty, and in the storm night nobody answers until the household is saved; from then on its windows are lit, and somebody answers, unless they are still in the church or on the quay: then they say there what became of their small matter. So a name on the list has a place in the town, and what a return has changed is seen from the street. Who lives where and the lines (drafts) are `data/homes.tsv`, the doors and the panes `data/doors.tsv` (`scene/Homes.h`, `scene/HomeDoors.h`). Rejected: a figure at each door, which needs 17 more faces, and a mask of the town file for each household, since the masks hold a few states of the whole town.
- Behind a lit pane of a saved home the shadow of who lives there is seen, and it does what the line at the door says: one ties another's sash (`data/shades.tsv`, `scene/Shades.h`). The others are lit and show nobody: they sleep, or are still out. The shadows are flat shapes of a body and a head that sway and nod (`data/shade_parts.tsv`), dark before the light and in profile, a hand clear of the body, as in shadow theatre. Rejected: figures of the cast in rooms behind the walls, because the houses have no rooms and only the outline is read from the street; one who laughs, since an outline that shakes was read as arguing; one who eats, since the hand at the mouth was read as thinking or smoking.

### 3.12 The three moments

| | Night (00:30, after the storm) | Noon (the festival's opening to the afternoon) | Evening (about an hour before sunset, 6.11) |
|---|---|---|---|
| Weather and light | rain; no street lamps, only the torch and lightning; wreckage and a mud line where the water drew back | clear, hard sunlight, bunting | the gold and violet of sunset, far clouds pressing in, the wind rattling the bunting |
| People | few: the survivors in the church, Teru searching the lower town | the most: the market, the committee, Gou at the stair, Suzu practising, Sora photographing | people getting ready to watch the sea; Kochi at the office's door; Sora already locked in the studio |
| Role | the base: results seen, clues found, the walk to the next photo spot | most of the small wrong decisions (the bunting, the prop, Suzu) | the changes of noon checked; the warning repeating; the finale |
| Mood | loss, quiet, searching | bustle, happiness that does not know | unease, a countdown |

Why the moments stand still: each moment has one state, so no flow of time and no countdown is simulated, and the player is never stuck for having missed a time.
For the program the three moments are lightings and prop sets of one world model (6.4).
A few small loops remain: Sora (at noon only) walks away to her next place, her back to Nagi; the warning repeats every so often; the bell rings once on entering noon.

### 3.13 The photos

The tin box holds all 10 photos from the start, 6 of noon and 4 of evening, each with the time and one line of Sora's on the back.

| No. | Moment and place | In the photo | Back | Used in |
|---|---|---|---|---|
| N1 | noon, the lighthouse gallery | the harbour, the day ferry coming alongside the outer side of the mole | ここから船が見える | teaching: the first entry |
| N2 | noon, the quay | bunting, one end tied to the aerial pole | おまつり はじまった！ | aerial |
| N3 | noon, the gallery of the market hall | Suzu in everyday clothes, practising | スズちゃん れんしゅう | sea watch |
| N4 | noon, the stair | Gou pushing timber under the cracked lintel | ゴウさん いそがしい | stair |
| N5 | noon, the fish shop, from the quay | an awning held up by one wooden pole | おさかな いっぱい | favour (wind) |
| N6 | noon, the square before the church | the sea seen from high up | ここからも うみが見える | sea watch (shown to Suzu, it is the new place) |
| E1 | evening, the quay | Suzu in the stage dress that no one has seen yet | スズちゃん きれい | sea watch (evidence) |
| E2 | evening, the harbour office | the aerial pole pulled askew by the wind | かぜ つよい | aerial (the second clue) |
| E3 | evening, below the lighthouse | Teru, who has just lit the lighthouse | パパ あかり つけた | family |
| E4 | evening, the studio's door | the studio's door | ママのへや、ひみつ | family (finale) |

- A photo is a door, a clue and evidence. As a door it enters its moment at its spot; as a clue it shows a small wrong decision; as evidence it shows what others do not know yet and can check themselves.
- Finding the spot is a small puzzle. A photo shows one angle, and the player compares it with the island; near the spot the viewfinder's picture slowly lines up with the world and confirms it. That the same pole stands in another photo is for the player to notice: the notebook keeps it as her question (`data/aims.tsv` boats_early), and nothing is shown beside it. Rejected: the photo itself laid beside her line at the pole, because a player who sees the two together has been given the answer. Rejected: the spot marked on the map, because then nothing is left to find. The marks on the map: 10.4.
- The photos are kept in the notebook's album (4); a photo is shown from the pile in the hand (3.11). Taking a photo uses up no resource.
- The data: 10 spots (position, direction, moment, the text of the back) in `data/photos.tsv`.

### 3.14 The rules of the day

One table of data: the state of a later moment is derived from the state of the earlier moment plus what the player did in it; no history is stored.
Noon gives the evening, the evening gives the night.
The program: 12.1.
Rejected: the changes of twelve years (growth, rot, rust), because twelve years of decay read as ordinary on screen, while a cause and its effect a few hours apart can be seen by the player.

| Rule | State at noon or evening | After the storm (night) | Where the player learns it |
|---|---|---|---|
| Wind | light things not tied down (canvas, bunting, empty crates, paper) | blown away, caught somewhere else, or smashing something | the opening: bunting and awnings flying everywhere |
| Tide | things and people below the surge line | flooded or washed away | the marks of old storms on the walls; the mud line in the night |
| Load | propped by timber, or propped by stone (with the weight on it) | broken, or standing | the opening: the stair collapses under the crowd; the night: the stone-pillared arch of the market hall still stands |
| Rain | fire and paper in the open, or under glass and under the eaves | out and soaked, or still lit and whole | the first photo: the lantern at the lighthouse door, dark in the open and burning once it hangs under the hood (10.6) |
| Radio | the aerial straight, or something hanging on it | received, or only noise | the night: the log paper in the radio room, noise only |
| People | what they learned or were given | what they do afterwards changes | every thread |

### 3.15 Sora's sight

- Sora appears at noon only, near the photo Nagi entered by (N1, N2, N3 and N6; she is not met in N4 and N5): she has just pressed the shutter and walks away to her next place, her back to Nagi. In the evening she is already locked in the studio and is not seen.
- Her sight is a cone ahead of her, of a set angle and distance. As soon as Nagi steps into it the photos start to fade; stepping back restores them; coming closer, Nagi stops by herself (「今はまだ……」). The photo she is in rises at the lower right and its picture goes down to the bare paper, so the danger is read from the picture alone.
- She walks along the points of `data/sora.tsv`, one way for each of those four photos; she sets off when Nagi is near and stays at the end of it, beside the ways Nagi needs. Rejected: a Sora who stands still (4 m round her close a hill street of 4 m), and one who vanishes at the end (Nagi may be 4 m behind her).
- At noon she stops for good: a meeting there would end the miracle with nothing after it. Once the player has found where Sora is (5.2) she says where they will meet instead: the studio's door in the evening, which opens once the three threads (aerial, sea watch, stair) are done.
- The reason: once Sora knows her sister is back the miracle ends and no one else can be saved, so Nagi saves the others first and meets her sister last. She says so the first time she is within reach of Sora's sight at noon (`near_sora` in `data/beats.tsv`). It waits until Sora can be seen, and the view turns to her with the first word; it is said without that once a third of the photo is gone, so that nobody loses it unexplained. Until then she stands, a few steps from where she took the photo; as the view leaves her she walks on. She stands only while Nagi can see her or is farther than 6.5 m, and she waits only for a Nagi who is straight before her: in the first version she stood unseen behind the wall by the door of the market hall, the only one, where Nagi was then stopped for good (N3), and on the quay (N2) the two waited for each other. `test_route` jogs out of each of the four photos to every other spot of the noon with her in it. The view stops a little short of her, since what the camera looks at straight lies behind Nagi's head. Rejected: the word at the stop alone, because whoever kept away never heard why (three reviews of the whole game); the word by the distance alone, because with nobody in the picture a first reader did not know whom she keeps away from.

## 4. Progress and the notebook

| Part | Content | Length |
|---|---|---|
| Opening | 23:30 on the lighthouse gallery: the tin box and the camera (5.1) | about half a minute |
| The first photo (teaching) | the lighthouse gallery at noon: entering a photo, Sora seen far off (fading), "don't tell Sora", the lantern, the return to the night (10.6) | about 2 min |
| The evening remembered | from the ferry at 19:30 to the boats on the reef: four disasters (5.1) | under 2 min |
| Aerial (the teaching thread) | the noise on the log paper in the night, N2, the bunting tied elsewhere, then the night: the boats in harbour, names gone from the list (8.8) | about 10 min |
| Free part | the sea watch (8.9) and the stair (8.10) in any order, each independent of the other; favours (8.6) optional | about 25 min |
| Finale | after the three threads: E4, the studio's door (5.2) | about 3 to 5 min |
| Ending | the church, the storm, the calm, the glowing sea, the photo on the lighthouse (5.4) | about 5 min |

The opening and the first thread teach the core of the play within 25 minutes.

The **list** is the notebook's first page, "lost that night".
The first time Nagi comes back from noon to the night she goes to the church; the survivors have written the missing on a board at the door, and she copies them into her notebook.
So the list has an ordinary source.
Every person on it has a name (a fish name cut short); names disappearing one by one weigh more than a number.
For the program it is a table: each name belongs to a flag.

| Cause | People | Saved by |
|---|---|---|
| The fishing boats | 4 | aerial |
| Watching the sea on the quay | 9, and Suzu | sea watch |
| The stair (Gou at his prop, and three fleeing up from the lower town after the surge) | 4 | stair |
| Favours | 2 | the awning, the candles |
| Sora | 1 | the finale |

- The notebook (Q) is a book with paper tabs on its edge and four pages: the list, the album, what she knows, the map. Q opens it at the page last read; M turns straight to the map. The paper casts a shadow and rises the last bit to its place as the book opens; opening, closing and turning are heard as a page, a photo turned over as a photo shown. The paper is ruled, all rows stand on its rules, and the keys of the open page are on one strip under it. Each thing she knows begins with a pencil dash, a new one with a red dot.
- The list is grouped by where each person was last seen (the boats, the quay, the stair, ...), in Nagi's hand as she copied it. A saved name gets a red ring and stays, so the page is also the tally of what was done. Rejected (2026-12-27): a name that fades to nothing, because whoever has not learned the names by heart sees an emptier page and no deed; and a name struck through, because two blind reviews of a filmed run both read it as a death. The names stand in columns beside their headings; the long heading of a single name takes the first columns of its row, so the page has room for the last photo at 0.4 of the window's height or more. Rejected: a smaller photo, because it is the last picture of the game.
- The album holds 5 by 2 instant photos, drawn the same way as the photos shown in the hand; a click turns one over to its back. Under a photo stands its hour, and once she has been in it its place before that, as 「灯台・昼」; the place is not written from the start because finding where Sora stood is the player's part.
- What she knows: three parts under headings, the questions that are open, what was found out, and the questions that are answered, struck through. One **known fact** per line, recorded by itself and read as a condition of talk, in the font of the rest; Nagi's handwriting, a second open-source font baked with the glyph atlas of 3.11, is of the full version (8.7).
- Rejected: a map on a screen of its own, because one key and one book make one interface less. No score and no counter.
- A clue that is only looked at (the bent pole, the awning, the candles, the mason's block) is noted after she has stood within 4 m with it in the middle of the view for 1.2 s (`scene/Clues.h` Looks): the notebook keeps what the player has seen and never tells it first. Rejected: nearness alone, by which two of two first readers had the answer before the look.
- When a line is added, a slip of the notebook's paper appears in the upper right corner for 3 s: a pencil writes two rows too small to read, with its sound, a red dot stands beside them, and under them the key of the notebook, which then opens at the page of what is new. It waits while somebody speaks, she reads or her hands are at work, and all that is new at once has one slip. For a minute after a slip further clues have none as long as the notebook was not looked at: five in 40 s by the stair were no longer heeded by a reader of a played run. Another aim begins the count anew: what Aji says of Suzu comes seconds after it and tells where to go. What Nagi is about, once it is another (10.1), has its slip too, with one large line over a stroke as on the list, and the notebook opens there; it comes in the night only, since in the noon it would tell that something has worked. Without it a reader of a played run did not notice after the boats were home that the question was now Suzu. The new line keeps a red dot until the player has seen it. Rejected: the line itself on the slip, as it was until 2026-12-29, because it told that the pole leans toward the flags before the player had looked up at it, and after a talk it said the same words again (two first readers of a played run); the whole line in the middle of the screen, because it interrupts the picture.
- Saving: one slot, saved by itself on each return to the night, and as the game is closed after the first photo was entered: the flags of the threads and favours, the known facts, whom she talked with in which moment, the photos entered and where the things she moved were left. Scenes that are shown once, the evening remembered and the two of a try in vain (the slack rope, the crushed crate), leave a flag as well. As a save is read, the storm is worked out anew from it, so it calls nothing saved that the next return would undo. The moments stand still, so no time of day is saved. The format: 12.1.
- The game left from the menu or by its window is saved too, from the first photo entered on. Inside a photo the storm is worked out first, as a return does, because a save goes on in the night; the results that the night has not shown yet are kept in it and shown as the game goes on.
- The chapter menu, for the portfolio: the title screen jumps straight to the opening, the first thread, the free part or the finale. An interviewer usually plays 10 to 20 minutes. A chapter is a save written by hand (`data/chapters/`) and is played without saving, so a look at one leaves the player's own save alone. The finale's begins on the west quay where E4 was taken, with the words on its back and the two keys of the camera: from the lighthouse a visitor would first have to find the spot.
- Esc opens the pause over the frozen game: pencil on a ruled sheet of the notebook, the chosen row underlined in red. The keys of the game stand beside it on a white sheet, each as the cap of its key; those of the camera once she has it. Rejected: light words on a darkened picture, because over a noon sky they were not read however dark the picture was made short of hiding it.
- One rule for the mouse: where the game stands still, the left button goes on or chooses and the right one goes one step back (out of the settings, the chapters, the pause, the notebook, the photos in the hand); in play they stay the shutter and the camera. A line that waits for the player goes on by E, the left button or Space, since nothing else can be meant there. A right button still down from a way back raises no camera until it has come up. In play the left button opens and unties nothing: rejected, because such a click would be spent by accident, and what is untied in a photo changes the night.
- A held arrow moves the cursor or a bar on, a bar follows the hand that holds it, and the wheel turns the bar under the pointer. On the map the wheel zooms onto the place under the pointer and a held left button moves the paper. Another window in front opens the pause, because the lines of a scene run by the clock and were missed; the click that brings the window back chooses nothing.
- The settings are on the same ruled sheet: the volumes, the camera's distance, the speed of the mouse and its way up and down, the full screen (F11 and Alt + Enter as well) and the size of the lines. They are kept in `settings.ini` beside the save. The full screen is a window without a frame over the whole monitor. Rejected: the exclusive mode of the swap chain, because it goes black on every change of the window and a flip-model swap chain gains nothing by it.
- The title comes out of black, its name and its rows after it; a choice that begins or leaves a game goes through black, 0.5 s there and 0.6 s back. The chosen row is warm; a choice sounds as a photo shown, a way back as a page turned.

## 5. The opening and the ending

Everything is played live in the engine and written as a table of beats in data (12.1).
The player can walk except in the beats marked "no control"; key pictures use the framing camera (`FramedShot`).
A jump in time is a fade to black, a time card and a fade in.
A **time card** is a black screen with the time in one line of white (「21:00」) and a few words in small type below, held about 2 s: 20:30 and 01:00 in the ending. In the opening 23:30 and 19:30 stand over a picture (`caption`), the same one of the harbour and the lighthouse each time (5.1).
Cards for the first time noon and evening are entered (「12:00　祭りの日」) are not built.
No voices; the lines are the subtitles of a talk (3.11).
No physics simulation: each disaster is a swap of props with effects and sound.
The evening remembered in the opening can be skipped: a row of the pause, offered while it plays; the night goes on as at its end.
Rejected: illustrated stills, because a live scene is the same picture as the game, and it is something to explain in an interview.

### 5.1 The opening

The game begins at 23:30 on the lighthouse gallery, when all is lost, with the box and the camera: the first photo can be entered within half a minute. She hangs the lantern in the noon, finds it burning in the night, walks down to the one light left, the church, and copies the names on its board. Only over the names does she remember the evening (beats 0 to 7, about 80 s, most of it watched), and the night goes on where she stood. The numbers of the beats follow the hours of the story; the table stands in the order played.
So the first thing the player learns is the one rule, what is changed at noon is seen in the night, and the disaster is then shown to somebody who knows that it can be changed.
WHY over the names, and no longer at the first return (play test, 2026-12-29, agreed with the author): 23:30, noon, 23:30, 19:30 and 23:30 came within three minutes, and the changes made the player dizzy. Now the first night holds still for a walk between the photo and the memory; the memory has a cause that is in the picture, the list; and the people of the evening are met as those whose names were just read, with 「……四時間前は、みんな、あそこにいた」 said over them.

Rejected (2026-12-27):
- The order of the hours, 19:30 first, 2 min to the gallery: three blind reviews of a filmed run named the climb as the place to leave, and the camera, the one idea of the game, came after all that is lost.
- The same evening kept short before the gallery: whatever its length, the player is told of a loss before he has a means against it.
- The camera raised on the quay at 19:30 with an ordinary photo: it teaches the key and not the rule, and she has no camera before the box.
- The times on black: said, and not seen. The harbour from the place of the title, with everything lit and with everything gone, tells what was lost without a word, and before the first photo the player knows it.
- The memory before the lantern, straight from the noon: the evening then stands between the act and its result.
- The memory left out, or told in pieces by the people of the night: the festival with all its lights is the picture that the whole game is about, and it has to be seen once.

| # | Time, place | What happens | Player | Camera, clue planted |
|---|---|---|---|---|
| 8 | 23:30, the lighthouse gallery | the picture of the title from the same place, as the storm has left it: the lights out, nobody there, 23:30 and 「……間に合わなかった」 over it. Then the gallery: the lamp is dark, and Teru is not there. She asks Sora's pardon and opens the tin box: photos and her mother's instant camera. She says whose camera it is, and reads the first back, ここから船が見える: it was taken right here. She is turned to the harbour, 20 degrees over the photo's view, so that the photo shows as the camera goes up | open the box (E) | close-up |
| 9 | the lighthouse gallery | prompt: the right button raises the camera. In the viewfinder the sunlight of noon lies over the downpour. Prompt: the left button | raise, shutter | the viewfinder's composite |
| 10 | noon, the lighthouse gallery | white light, the bell, a clear sky, the noise of the festival. On the path below the gallery a small figure with a camera walks toward the town: Sora | the teaching starts | Sora seen; the rule of fading |
| | noon, the lighthouse door, then the night | the lantern hung under the eaves, and the return that finds it burning (10.6) | the first act | the rule of rain |
| | the night, the way down, the church | the light in the church, and the names copied from its board (10.6) | walks | the list |
| 0 | the night, then black | as the notebook is shut: from the board to the harbour of the title's picture in wind and rain, dark but for a window or two: 「……四時間前は、みんな、あそこにいた」. A short black, and in the same picture the festival is there with all its lights: 19:30, 「四時間前」 | none | the memory is announced: a place, an hour and whose it is |
| 1 | 19:30, the quay | Nagi steps off the ferry, and no one meets her. The captain on the pier calls 「足もと、気をつけてな」, and says with E: 「ちょっと揺れたな。祭り、楽しんでこいよ」. People gather on the quay; the sea glows blue | can walk | the framing camera on the glowing sea and the quay (the first picture is the signature picture, 6.10) |
| 2 | the quay | Suzu calls from the stage: 「ナギ！？帰ってたの？」. E, and she says who has waited: Sora, at the lighthouse, the whole day; 「……あとで聴きに来てよね」. Nagi: 「……うん」 | E, once | Suzu alive, and a slightly awkward distance between them; the aim: home to Sora; the letters she means to give Nagi after singing (learned only in the night) |
| 3 | up the hill | cut: Gou at his timber prop under the lintel, one line: 「ひびが入っててな。祭りが終わるまでは木でもたせる」 | none | the cause of the stair |
| 4 | the house on the summit | cut: Teru's note to Sora (「ソラへ　うちにいなさい。父」), the tin box on the bed (おねえちゃんへ), both told as lines: Sora is missing. Nagi picks it up unopened: 「この箱は、ソラと一緒に開けよう」 | pick up the box (E) | the box that the player has seen her open alone, with a word of pardon |
| 5 | the harbour from afar, the market | the island puts out its lights (one switch) and the glow of the sea rises, in the very picture of beat 0; the sail of the stage alone stays lit, and Suzu's song comes up from the quay. As soon as the last light on the quay is out, the cut to Suzu herself: 「……スズの歌だ」, over the heads of those who listen; over nine seconds the wind and the rain come up; then, over the boats to the open sea, the wave stands up behind her: those in the boats see it first, one after the other, and the song breaks off in the word as she looks round; it takes the boats and the stage, and under a short black the picture is that of beat 1, where the surge floods the quay, white where the sea glowed, the sail is dark, and the stage and the crowd are gone; as it ends she is on the market place and can walk | none until the surge has passed, then the run to the stair | the loveliest moment just before the worst; the sea watch thread |
| 6 | the foot of the stair | people fleeing the lower town crowd onto the stair, the prop breaks, and the stair falls before her eyes. She looks up to the lighthouse, where her father is, and it goes dark; a boat's horn, the lights of four boats before the reef, then a crash, and they go out one by one: 「……間に合って」 | set off at the foot of the stair; no control | dust and rubble; the stair, aerial and family threads |
| 7 | the same place, then the night | black, and she stands before the names where the memory began. With the lantern hung: 「……ひとつは、間に合った。まだ、間に合う」; without it: 「写真の中は、まだ昼だった。……まだ、間に合う」 | none | the answer to the first words of the game |

| Disaster | How |
|---|---|
| The surge floods the quay | a bank of water 2.6 m over the sea runs in with three crests and foam (`Models::SetSurge`, the seconds since it began; at the quay's edge after 3.4 s of its own time, which runs at 0.55 until the cut to the quay, so that the wave is seen for 2 s longer; then one paper lantern of the stage comes up on the flood, still burning); the harbour's boats ride it, and who is aboard with them: the singer on her stage and the five in the boats of the public (`TownData::BoatAt`, `RideWithBoat` in `shaders/character_pass.hlsli`: the turn and the lift of the boat's own vertices, so neither slides on the other). It covers the people, who are gone as it does: the captain on the pier's foot at 2.3 s, the people of the festival at 3.8 s. Its water is as murky along the view as it is downwards, so the wave hides the ferry behind it, and the foam hangs from its lip in threads that narrow to a point (`SurgeFoam`). The ground it covers is drawn without its light (`SurgeHides`): the flooded quay costs 5.8 ms of the 6, 6.1 before. The stage is the broken one from the stair's fall on, with the rest of the storm's props |
| The stair collapses | the collapsed version swaps in (the night needs it anyway), with dust particles and rubble; the people who came up from the lower town are on the flight above the prop, past it as it breaks, Gou is at the prop, and all four are gone with the blink |
| The lighthouse goes dark | its light is turned off (`town::AddLantern`); behind the title, and in the memory until beat 6, it burns |
| A boat strikes the reef | four far boat lights go out one after the other (`town::AddBoatLights(out, ...)` in `scene/Lamps.h`, moved from 0 to 1); sound only, and the boat is not animated. The view looks out to sea from the horn on. The wreck before the quay (8.8) is not shown before the crash |

- The Day of the game stands still during the memory (`TownSession::StartOpening`, `EndOpening`): nothing is found, kept or changed in it, and the notebook and the camera are away. It ends under black where it began. The flag `remembered` keeps it from coming twice, and a game closed in the middle of it plays it again from its beginning. Whoever does not go to the church first loses nothing: no thread asks for the memory, and it comes when the names are read. Who comes back without having hung the lantern has the memory too, with the other line.
- What is said at 19:30 does not know the end: only 「この箱は、ソラと一緒に開けよう」 leans on what the player has seen. Kochi and his radio are left out of the evening; the shelter's radio (8.8) tells the same in the night.
- She has no camera before the tin box: the camera and its strap are one part of her model, left undrawn until the box is open, and the blouse has a second picture without the shade painted under them. Rejected: a second model without it, two files to keep alike; no painted shade at all, because the strap would float on the cloth for the rest of the game.
- The storm comes up during the song (`Models::SetStormNear`): a set of light is a list of numbers, and for nine seconds each moves in a straight line from the clear night's to the storm's. The direction of the light, the swell's length and the bearings stay until the surge is in the picture and then change at once, because a wavelength that slides sends every crest running. Rejected: the two jumps of before, a black with 20:30 on it and one with 22:00, because each time she stood somewhere else and nobody knew why; and a cut to the storm without them, because the most beautiful moment and the worst one then have nothing between them.
- The way up is not cut off by the stair's fall: the west steps are open, and by them it is 95 m from the foot of the stair to the house, by the stair about 104 m (measured by `test_route`). So she says that the stair is gone and never that there is no way.
- During the song she is put on her place in the market, turned to the stair, while the view is over the quay: she is not on the stair as it falls.
- The notebook and the camera are shut until the tin box is open. Until the first photo is entered Nagi does not leave the lighthouse: E at the way down makes her say why, for the box 「……ソラの箱を、置いていけない」, with a look back at it, and for the photo 「……待って。ソラの写真、ここから撮ったんだ」 (drafts, 2026-12-29; `TownSession::StaysUp`). A play test asked what happens to whoever goes down at once: she walked the whole island without a camera and with no word of help, and with the box open but the names copied first the evening was never remembered. Rejected: a barrier or no prompt at the ladder, because a way that is shut without a word reads as a fault; the box found again anywhere, because the first photo belongs to this one place.
- Until the stair falls the props are the festival night's, in the light of the storm from the surge on; the fall is the change to the storm's props, under a blink of 0.1 s.
- The ferry of 19:30 lies outside the mole, behind the end of the pier, for as long as the festival night's props stand: her windows lit, two lines on bollards, a brow to the mole and a gangway from there to the pier (`spec.LAST_FERRY`). The basin is 14 m deep where the ship is 22 m long, so she cannot turn in it. Both ends of the gangway are roped off, so the way leads along the pier. Her windows are glowing glass and no lamps, since the shader's places are taken. Rejected: the ship beside the pier in the basin, because she would hide the boats and the quay in the framing camera's picture.
- The ferry is the カモメ丸, a wooden coaster 22 m long: a wheelhouse of upright boards, a long saloon under an open deck with benches and an awning, one funnel in the colours of the line. Her name stands on both bows and on the stern in strokes of the mesh (`island/parts/ferry.py`, `fleet.py` FERRY). Both her places show the same ship, by day under way and at 19:30 with her windows lit. Rejected: names as pictures of text, a texture more for a dozen words that a few strokes write.
- The people of the festival night on the quay are the rows of `data/opening.tsv`, which leave as the surge comes.
- The lantern of the lighthouse burns or is dark by one call, `town::AddLantern(lit, ...)` (`scene/Lamps.h`), said every frame. It burns while the title or a beat has it lit, and in the evening, whose keeper has just lit it (photo E3); at noon and in the night that is explored it is dark (`town::LanternBurns`). It is light on the lens, and for an eye outside a glow in the air and, from afar, light in the panes (7.13). It is no lamp of the shader, whose places are taken, and no prop state, since it goes out in the middle of the storm night's.
- The shutter pressed beside a photo's view gives a line (`missed` in `data/beats.tsv`); until the first return to the night any press that misses does, so that a new player's press never does nothing.
- The way back to the night is taught after 25 s in the first photo (`ScenePlay::kLookAround`), or as soon as the lantern hangs, since she says then that she goes back to see it burn. Rejected: at once, because the only key on the screen then says go back, and she has seen nothing.
- Each boat called back has a lamp on its mast: lit one after the other as the night first shows them, and burning from then on (`town::MastLamp`). Rejected: names alone as the reward, because the night stayed as grey as before.
- The work at a knot is seen from the side, 2.3 m from it: from behind her the post stood between the eye and her hands. To untie, it is the side that looks on to the next post for the line, and who stands there before the eye is drawn in part, as behind her (`scene/CastList.h` SeenShare); the view afterwards draws back along the same way: two angles in place of three.
- The propped stair, its fall and the boats need the eye in its own place, so they open under a short black, and so do Gou, the note and the song, between which her way is left out. How play goes over into the scenes and back stands in 3.7.
- The places and shots are `data/opening.tsv`. What stands in for a thing not made yet is told by a warning in the log.

### 5.2 The finale

About 3 minutes.

| # | What happens | Player |
|---|---|---|
| 1 | Evening, the studio's door, locked from inside. Nagi knocks: 「ソラ」 | walk to the door, press E |
| 2 | The door opens. Sora: 「……おねえちゃん？」. Nagi holds her. The photos in the tin box fade to white one by one | none |
| 3 | Under the red light of the darkroom Sora says she wanted to photograph the festival for her sister and to see their mother's photos. On the wall the old photo of the family of four; on its back 夕凪の空を照らす | none |
| 4 | Nagi says what is in her heart: 「ひとりにして、ごめん……今夜は一緒に、灯台で見よう」 | none |

**Where she is, is the player's answer.** In the night after the three threads, once Nagi knows two of the three things that tell of the studio (the empty hook, the drawing, her father's word, 8.11), she asks herself 「……ソラは、どこにいる？」 and the ten photos come up in her hand as they do in a talk (3.11). A wrong photo is answered with its own reason (nobody is there, or somebody there would have seen her) and the question comes again; E4 ends it, and only then does her aim name the door (`scene/Where.h`, `where.*` in `data/talk.tsv`).
Put away, the photos wait until something new is found or the night is entered anew. How many clues it takes is `[finale] clues`. The door itself asks for the three threads alone: whoever goes there unasked has answered the question by going.
Why: the last deduction was told by an aim, 「母さんの写真館。……夕方の、あの扉だ」, so the finale was the carrying out of an instruction.
Rejected: the answer only taken away from the aim, because whoever does not find it walks the island without an end; two proofs picked from the notebook, because a new way of using it would be taught for one use; a wrong answer that costs something, because trying is how the photos are thought through.

The studio is the ground floor of the west house of the quay row (`spec.STUDIO`): a red door of one leaf, as in Sora's drawing (8.11), between two shop windows, and behind it a hall that is dark, so what opens is a door into the dark. The leaf is hung on its west side: from the west, where she knocks and where E4 was taken, the eye goes past it into the house, where a leaf hung on the other side filled the hole and looked shut. The house stays solid from wall to wall, and nobody walks in.
The front is that of an old shop that has been closed for some years: framed portraits and views in the show window, the curtain of the other window drawn, a pot of dry stalks, over them the board of the shop's name and an old camera as a sign on an iron arm, square to the front so that both ways along the quay see it. The board is blank: its words are the author's (`spec.STUDIO` board, middle at game x -17.96, y 3.58, z -22.30). The faces of the portraits have no features, as no one is meant.
In the storm night the sea has forced the door (8.11): the leaf leans on one hinge, its lock broken out, silt up to one line along the wall, water inside, mud, weed and two planks on the sill, and one child's shoe before it. When the door is opened from inside, all of it goes but the silt on the wall and the mud on the sill, which the surge leaves in either night.
The darkroom (`spec.DARKROOM`) is a closed room of 3.2 by 2.6 m in the back of the same house, seen only by fixed cameras: the bench with its trays, prints on a line, one red lamp, and the framed photo of the family on the north wall. No door joins it to the hall. The red lamp burns in the storm's prop state alone: the evening's lamps already take every place that the shader has (6.3), so a scene there is drawn with `scenery=calm`, in which all the island's lamps are out and this one is not. It is the one lamp that keeps its own hue on a wall (`shaders/lighting.hlsli LampIsRed`), and the paints of the room are reds, as the light of the night sky, which no wall holds back, would show on any other as blue. The paints of the room take twice its light, and a figure takes a third of it on the side toward the lamp and a tenth on the other (`LAMP_RED_ROOM`, `character_pass.hlsli RED_STRENGTH`, `RED_SHADE`). Rejected: one strength for the whole figure, because both of her sides glowed in one orange before a brown wall, with no form left in the face.
A figure within the room of that lamp takes its red and neither the moon nor the sky (`shaders/lighting.hlsli InRedRoom`): with the part of a light's hue that a figure keeps elsewhere (6.7) Nagi had a white shirt and a blue skirt in a red room. The two stand face to face, and each looks at the other (`TownSession::EndingFacing`).
The words on the back of the family's photo are a line under the picture of its front, as the back is not made. Rejected: a page of the notebook, because the game stands still behind the open book.
Rejected: a moving light that the session hands over each frame, as the lamp of the lighthouse is, because it would push out a street lamp in the evening and take the torch's height and strength.
Rejected: a function that draws the open door, as the lantern of the lighthouse has one, because the leaf is a thing with two states and a thing of the town file already has them; the arch of the old shop front with its two leaves, because one of them had to stand open behind the other and the seam between them read as a bar of light.

### 5.3 The cost

The miracle ends: the photos fade to white, and she can never cross again.
She stays in this day; she was this day's Nagi all along.
Only she remembers the night in which everything was lost.

### 5.4 The ending

About 5 minutes.

| # | Time | What happens | Player, camera |
|---|---|---|---|
| 1 | evening to 20:30 | no more switches. A few fixed shots with fades and time cards between: the boats in harbour, people on their way into the church, Suzu trying her voice in the church | no control; the existing lightings, no time-lapse |
| 2 | 20:30 | the storm strikes the lit lighthouse. In the lamp room Nagi winds the clockwork, with Teru and Sora beside her: the weight rises, then the beam goes round over the town, the boats in the harbour and the sea | hold E until the weight is up; the framing camera |
| 3 | in the storm | the church by candlelight: Suzu sings, and everyone listens | no control; the framing camera |
| 4 | about 01:00, the calm | the storm has passed, the sea lies flat and glows as never before. The people stand on the square before the church and watch the sea | can walk (5.5) |
| 5 | the lighthouse gallery | Sora is waiting at the rail beside the place of the photo, in the picture as Nagi comes round to her. Prompt: raise the camera. The player presses the last shutter: the two sisters and the glowing sea | raise, shutter |
| 6 | the close | the instant photo slowly develops and makes way for the page of the list; the last red ring is drawn round ソラ, and after two seconds the photo comes to lie beside the names. A monologue: 「あの夜を覚えているのは、私だけ」 | the photo fills the screen; the credits |

- The ending places people by the flags, as the night does (3.5). The three threads are the condition of the finale, so the people they save are all there. A favour left undone leaves the name on the list, and Kochi then does not say that everyone is safe; the photo covers no name. Rejected: the photo laid over the middle of the list, because it hid the ring round ソラ, which the whole game is about (three reviews of the whole game).
- The winding is the last thing the player does for the island, and the lamp that went dark at 22:00 in the other night burns on. It takes four turns of the crank, about 6 s of holding E; let go, the turn is ended and the ratchet holds the weight, so it can be waited with and never failed. The crank keeps the times of her hands: it waits for the fist, gathers speed under it and runs out before it opens. Rejected: Teru winds and the player looks on (the lamp is then lit by somebody else), and a rhythm to press in (a test in the middle of the ending). The crank, the rope and the weight are plain shapes until the lamp room has meshes of its own (`scene/Clockwork.h`).
- The beam is one sweep over the sea, the town and the eye (`scene/Clockwork.h`). The shot looks down from behind the tower, so that the town which is kept lies in the picture. The renderer has point lights only: a few lamps light the walls, each where the line of sight through its piece of the beam comes down to the roofs, so the church is lit as the beam is seen to cross it. Rejected: lamps straight under the beam, because it passes 20 m over the roofs, and seen from above the church lit up two seconds too early. The sea is lit as by a cone (`shaders/water.hlsli` WaterBeam), found from two marks on the beam, and right under it, and shows it on its foam. The beam is thrown nearly flat, to the horizon. Rejected: 10 degrees down, onto the sea at 270 m, where it seemed to die in the air. As the beam goes over the eye the lens is white and a warm veil fills the picture for a moment; the glow round the lamp has a white heart, a yellow and a far dark orange, and no rim (`scene/Lamps.h` StormGlow). No boat's light is at sea in this shot, since all boats are in the harbour by then.
- The opening and the ending answer each other. The opening opens the tin box in the storm, on the lighthouse gallery, beside the dark lamp; the ending presses the shutter in the calm, on the same gallery, beside the lit lamp.
- The places, shots and people are `data/ending.tsv`, but for the people of the calm, who are rows of `data/stands.tsv`. The photo is the picture on the screen as the shutter is pressed, cut to a square and kept beside the save as `last_photo.png`: it is the player's own. Rejected: a picture made beforehand, the same for everyone.
- The save is written as the finale ends, and goes on with the ending from its beginning: no evening is left to go back to. Rejected: a save that goes on in the storm night, where nothing is left to do. What Sora says in the darkroom, the lines of the calm but Suzu's (5.5), and the credits are drafts for the author to correct, marked so in the data.
- The first picture of the evening remembered is the glowing sea and the crowd that does not know; the last picture that can be walked is the glowing sea and the crowd that lived. Both use the same lighting (6.4).

### 5.5 The walk in the calm

From the lighthouse to the square before the church, with everyone saved there.
Each main character says one line (Suzu: 「聴いてくれた？」); the others are there and silent.
Rejected: one of the crowd met on the way, on the bench that the storm has carried off, because everyone saved stands together here.
Rejected: one line for everyone, because 21 names already weigh enough through the board and the notebook, and it saves about 2 days.
Back on the gallery she takes the last photo (5.4, beat 5).

## 6. Art direction

### 6.1 Style and scope

- Anime style, after one main reference: a European harbour town, a lighthouse and an island, a festival, rain and storm, a night of stars, a soft glow, and characters drawn as refined anime girls.
- The main reference rules. Other references fill in only where it is silent: the night, the clouds and the sea, the sunset. The glowing sea has no reference and is made from nothing.
- Beauty is the aim, and AAA precision is no aim. The picture follows animation; games are looked at only for how real-time rendering gets there.
- Six rules, each answering one question: buildings (6.12), colour (6.2), light (6.3), the night (6.11), sky and sea (6.3, 6.6), people and scenes (6.7, 6.5).
- The reference pictures are in `build/art/style/chosen/`, outside git; a note there says which rule quotes which picture.
- Not made: four-pointed star glints, fireflies and dust particles, coloured streaks and ghosts of lenses, chromatic aberration, obvious light shafts (6.3).

### 6.2 Materials and colour

Rule 2: the light gives the moment; the buildings give the colour.

| Item | Rule |
|---|---|
| Buildings | each has one clear hue, no longer pulled toward the moment's colour. Chroma by role: walls 0.02 to 0.06 (pale), roofs 0.06 to 0.10 (dark and saturated) except slate at about 0.025 (a blue-grey: more reads as blue under the evening and the night), one accent colour for doors and windows per building at about 0.12 (OKLab); wood (planks, doors, crates, boats) a warm brown up to 0.065 that the clear night leaves brown; at the storm night 0.045 with its hue turned 20 degrees toward yellow, because the blue light of that night takes about half of it and draws it toward violet: what is seen is a grey brown of about 0.025. Neighbours differ by 45 degrees of hue or more, or by 0.12 of lightness or more |
| Plants | leaves up to chroma 0.09, flowers up to 0.15 (geraniums, bougainvillea): green and pink are the colours the pale town lacks. At the storm night 0.036 and 0.06, the same ratio to the other materials but wood |
| The light of each moment | noon near white and a little warm; a neutral surface stays under chroma 0.02. Evening gold and violet: a gold-orange sunset light, violet kept in the zenith and the shadows, a neutral surface at chroma about 0.04, so the colours of the buildings still show |
| Shadows | cool (blue-grey at noon, blue-violet in the evening), half the chroma, lightness 0.6 to 0.7 of the lit side. The ground in the shade of a lane takes a share of the light that the sunlit walls throw back (`sky_light_bounce_flat`): with the sky alone it was nearly black beside a wall that had half of that light |
| Black level | lifted a little and almost untinted (chroma under 0.015, toward blue): the darkest at noon about L 0.25, the darkest of the evening's foreground about L 0.18 |

Walls are pale plaster, clean, with only large stains of low frequency. A plaster near violet or blue keeps a part of its chroma (`palette.ALBEDO` cool), because the blue light of the shade adds to it: at its full chroma the pale lilac of the arches was the loudest wall of the harbour.
Plaster, stone, wood, tile, enamel and iron are painted by the shader, two sizes of marks in flat tones round the surface's own colour (`shaders/paintwork.hlsli`): the sweeps of a brush, a speckle, the grain, the courses of a roof. The grain of wood and enamel runs along the longest side of the board, which the bake finds (`scene/TownBake.h` Boards); plaster has no shine. Two thirds of a wall keep its own colour, the rest is a few patches about 2.2 m wide; the strokes of the brush move the noise of the patches by a little, so they show at the edges alone and the inside stays flat (`PaintWash`). Where the occlusion map darkens upward, under a ledge, the plaster is cooler with a few rain runs; where it darkens downward, at a foot, a ragged warm band stands. Rejected: small marks inside the patches, which read as clouds on a wall that fills the picture, and round bare patches, which read as stains without a cause. Each mark goes out by its own size before it is as small as a pixel, and a triangle has one kind of paint or none. Rock, ground, floors of stone, boats and what a hand moves keep one flat colour.
Stone walls, rough stone and earth roads are drawn finer than walls.
The rain darkens every wet surface of the night; on level stone a film of water stands, a dark mirror in which a low eye sees the sky, the houses and the streaks of the lamps, soft and drawn out downward, strongest in the puddles. Under a roof and in the rooms the stone is dry.

### 6.3 Light, sky and distance

Rule 3, with the sky from rule 5.
H is the height of the picture.

| Item | Rule |
|---|---|
| Value and air | bright places are truly bright (a sunlit wall about L 0.8). The near and middle distance are clear; only beyond about 100 m does the picture lighten toward the sky at the horizon, still with colour. The clear night is the exception: its air is blue from about 30 m on |
| The sky's brightness | the noon sky is a saturated middle blue, darker than a sunlit white wall, smoothly lighter and more cyan from zenith to horizon (`#136af3` to `#a0ebfc`); the brightest is the pale haze at the horizon. In the evening the sun's side is brightest |
| The evening sky | rings receding from the sun (white, cream, peach, pink, as in the sunset reference); the zenith a violet of low chroma (the cloud reference) |
| Clouds | two flat steps, painted as the cloud reference paints them. At noon brighter than the sky, edges fairly hard, no warm rim, the shaded side toward cyan. At sunset darker than the sky, slate-violet bodies with a coral or gold rim on the sun's side. In the storm a few huge rounded heaps of slate grey over the whole sky, one behind the other down to the sea, in 3 to 4 close steps; the corners between billows are rounded, and an opening to the sky is lit from within (rejected: the bare outline of the discs, whose openings had thorns and a hard pale edge and read as torn paper; no outline, which was a smear before the cloud) |
| Cast shadows | hard and clean (an edge within 0.01H), their depth by 6.2. Two maps of one size, one 60 m round the camera and one 20 m (`shadow_radius`, `shadow_near`), each read under a tent of 5 x 5 texels: from close by the edge of the wide one was a stair of 6 cm |
| Glow | lamps about 0.1 to 0.15H, more saturated from white through yellow to orange, in the lamp's own colour (`tint` 0); bright windows and the sunset sky have a soft glow; dark parts stay clean |
| Light shafts | a trace only, seen against the light (`shafts` 0.2 or less by day): a strong one is a veil over the dark things before the sun, with the grain of its samples; at night left to the torch and the rain |
| Rim light | by moment: wide and soft by day and at sunset, thin and hard at night |

The air is one fog, thick at the sea and thin on the heights, with a clear stretch before the eye and a limit to what it takes; its colour is the sky at the horizon behind the thing seen (ARCHITECTURE, The fog).
Rejected: an even fog with a low mist and a third fog for the distance, because three curves with a colour formula of their own veiled the middle distance and left the harbour clear from above; a rate of loss per colour channel, because over 200 m of island it is six numbers for a difference hardly seen; the fog over the open sea, because it takes the hard horizon of 6.6.
On the clear night the air is part of the picture: the back rows, the tower and the cliff step back into blue one behind the other, which the dim light, with few shadows and one hue, does not show by itself. So its fog begins at 30 m and takes up to 0.56 of a far point's light, reaches over the heights (e times thinner in 120 m, for the tower stands at 40 m) and takes its colour from the deep sky a little over the pale horizon. It fades out on a ray that looks down, whole at the level and none from 30 degrees on: over the dark roofs under the lighthouse the same blue is a pale veil that greys them. The start, the height and the height of its colour are numbers of each set of light, and the other three keep the rule above. Rejected: a fog twice as dense, because from the breakwater the middle and the back rows ran together into one grey blue; and a thinner one, because the tower and the crag stood as if cut out.
Rejected: the clear night's air for all four, because it veils the noon and the evening; a still denser one from 18 m, because it dyed the near house fronts blue and paled the boats across the basin; a bluer light in place of the air, because it turns the near walls as blue as the far ones.
The black level of 6.2 is a number of the grade: the clear air before the eye lifts nothing.

### 6.4 The same island, four lightings

One world model, one copy of the geometry; between moments only the lighting and a small set of props change.

| Lighting | Used for | Section of `config/default.ini` |
|---|---|---|
| Noon | the noon moment | `[light.noon]` |
| Evening (about an hour before sunset, 6.11; gold and violet) | the evening moment | `[light.evening]` |
| Clear night, the sea glowing | the opening from 19:30 to 20:30 (before the storm); the calm of the ending (after it); it is the target picture (6.10) | `[light.clear]` |
| Storm night | the opening's storm; the night that is explored, with lighter rain | `[light.night]` |

The evening's shade is half of what a walker sees, since the low sun reaches the roofs, the towers and the quay and few of the streets. Its sky is not even: an upright face on the sun's side gets 0.7 more of the sky's light, leaning to the coral of the horizon, one turned away gets about a third less, leaning to the violet of the zenith, and the level ground takes the whole sky, with less than half of its violet (`sky_light_hue_flat`; with seven the earth was a mauve like the walls), so grass, earth and paving keep their own hues (`sky_side`, `shaders/lighting.hlsli SkySide`). So a wall parts from its neighbour, and a tread from its riser, where no sun falls.
Rejected: a stronger sun alone, which made the bell tower orange, drew the six walls into one hue (`TestLook` holds them apart, and the sun is as gold as it allows) and left the market, the sea stair and the olive path as they were; more light of the sky alone, which lifts the shade and leaves its planes alike.
Rejected: three lightings, because 19:30 is already the blue hour after sunset (6.11), a light unlike the evening's gold and violet.
The prop states are four too (12.1).

### 6.5 Districts and life at eye height

Rule 6, the scenes.

- A district is known by its forms and props, without a palette of its own: the harbour (bollards, nets, boats), the market (stalls, copper lamps), the lanes (washing lines, flower pots), the church.
- Detail goes along the house fronts and the quay: boxes of pink geraniums, awnings, flags, crates and barrels, green cast-iron street lamps, small boats. Squares and open places get some too, in groups and off the lines of the ways: the player turns the camera, so the game cannot hide empty places the way animation does.
- The things of the quay stand in a few groups before the houses whose trade they belong to (`spec.QUAY_THINGS`), with bare stone between the groups. A crate, a heap of net, a coil of rope and a barrel are each made once (`parts/goods.py`, `fair.crate_stack`), and data gives place, size and turn. The lamps stand on the side of the water, none before the sea stair (`spec.QUAY_LAMPS`). The sign on an iron arm over a door shows the trade by its shape alone: a cup, a boat, an anchor (`art/harbour/kit.py` SIGNS).
- The cemetery is known by a few pale stones and crosses on the grass beside its path, two of them with fresh flowers (`spec.GRAVES`). Sixteen plain boxes behind its wall were not seen from any way.
- Japanese signs (the fish shop, the studio, the harbour office) on European buildings make the invented Japanese-speaking island read at a glance, at the cost of a few textures.
- A stall sells one thing, told in a second by one full heap under one awning (`parts/stalls.py`, `spec.FAIR_STALL`): fish on ice, nets and glass floats, fried fish, fruit, bread, vegetables with flowers, cloth. The goods lean toward the buyer in trays, in the clear colours the caps leave to flowers and trim (6.2); boards, cloth and rope are drawn piece by piece (`parts/goods.py`). What stops a body stays two plain boxes. Rejected: many boxes of goods in the greys of wood and stone, because near the eye they are primitives; stalls baked by hand, because a second scheme stood beside the generator's on the quay; a row of paper lanterns along each awning, because seven stalls then sold lanterns.
- The inside of a place that is entered has a floor of boards, a painted dado, the goods of its use and one small light: in the upper hall the fair's lanterns hang from the beams and only those over the committee's table burn. The table's own lamp is too weak for a halo (`src/scene/Lamps.h`), which hid the table in its glow. Rejected: patches of evening sun on the floor, because the tall house to the west stands before the low sun and no ray reaches a window.
- A house of work carries one mark in the sky and one at the door: the harbour office a lookout over the front eave with its signal lamp and the anchor on a blue shield, the fish shop a wooden fish as long as a man and an awning on one pole over its ice, the net loft a hoist with a pennant and the painted floats of its nets. Rejected: lettering, which cannot be read across the basin and whose words are the author's.
- The people of the town are at work at noon: a man carries a crate of the catch between the boats and the stall, a boy brings lanterns to the stage, an old woman sweeps, a fisherman mends a net, a woman goes from stall to stall with a basket. In the evening they are free: one eats on the bench of the public, one strolls between the stalls and the stage, one looks at the floats, until the first song. Each goes a round of a few places for ever, one row a place in `data/rounds.tsv` (`src/scene/Rounds.h`): where, which loop, how long, what is carried on, by which points. A round is a function of its seconds, so nothing drifts, and the test walks each to its end. A thing laid down stays where it lies until the same hands take it up. Who leaves a place turns round there with small steps and then sets off; turned as they went, they slid over their feet. Who is walked into stands still until the way is free, and so does one who is talked to: anybody on a round can be, where they stand. While the story frames a picture nobody walks in close before its eye: they wait at the edge, and one who is in it already walks out (`rounds::Sight`; tests/test_rounds.cpp asks it of every shot). The places of work are more than 2.6 m from the knots, whose shot may have its eye on any side. One who passes within 1.1 m of the following camera is drawn faint, as one between it and Nagi is. Each has a walk of their own by age and dress. Rejected: a search for ways with wishes chosen at run time, because what a passer-by sees is the same and no row could be checked before the game runs; figures standing in numbers, because one that works says more about the town than ten that wait.
- Three of them greet Nagi as she comes near before them, each in a way of their own: the fisherman lifts the hand from his net, the young man on the road to the church waves, the woman in the dark yukata breaks off her word and bows (the move `<loop>_greet` of their motion files, `src/app/CastPlay.h`). It is played once from 6 m on and again only after she was 14 m away; nobody greets in the storm night. Rejected: a greeting from all, because a town where everyone waves at a stranger is a stage; one from the fruit stall, whose trays hide the hands.
- Cats and gulls live on the quay and the market (`data/animals.tsv`, `src/scene/Animals.h`). A cat sits beside the stall that the crate of fish goes to, one has the bench of the public, one the bench of the market. Each has its own way to rest and its own habit: the red one sits and licks a paw, and lifts that paw to Nagi when she stops beside it; the black one is a loaf that dozes, its head sinks and comes up again, and it opens its eyes to her; the grey one lies with its paws out, looks after everything, and puts its head aside at her. A cat turns its head to her when she is near, the eyes first and the head after them; when she is beside it, the end of its tail comes up and beats, and it blinks slowly; when she only stands there it looks elsewhere for a while. The eyes are balls that turn in the head behind lids that close from below, so the look is a pose as the rest is; an upper lid was tried twice, and half down it looked cross. Rejected: one sitting body for the three with other seeds for the same moves, because a seed changes when a thing is done and never what, and eyes painted on the head, which stare. The breath, the lean after the head and the weight over the leg that stands are one shear from the ground up: a turn of the body pushed the paws 5 mm into the floor. A gull stands on a bollard. It draws itself up and turns its side to her as she comes, one eye on her; when she is too close it opens its wings, bends its legs and flies to its other place, and it comes back when she has gone. The folded wings and the open ones are two pairs, because feathers slide over each other and a wing of two stiff parts cannot: one pair draws in while the other grows out from the size of the folded one. Others circle over the basin. In the storm night there are none. A body is one skin over its masses (`art/animals`): how an animal sits, lies and holds its wing is measured on photographs (the cats have a head as wide as the body and short legs), each mass is a field of distances, and a smooth minimum joins them, so a haunch runs into the back without a seam. `tools/art/animals.py` turns the field into triangles (marching cubes), cuts them along the edges of the coat, takes away those that carry little form (quadric error), gives each point to the joints near it, and writes the skin file that the people have too. The coat is flat colours without a texture, so a stripe has an edge as clean as the outline. A gull leans when it stands and lies level when it flies; a pose is a function of the seconds, and what makes it an animal is that it holds still and then moves at once. Rejected: separate plain shapes on the joints, which read as a toy with seams at neck and haunch as soon as Nagi stands beside it; a sculpted model, because a mass in a row of numbers can be set against the photograph again; flocks that steer round each other, because three circles of different size and pace never look alike.
- The face of a cat begins from photographs measured in shares of the head's width: an eye 0.17 to 0.19 wide, one and a half of its widths between the two, the muzzle 0.43. Seen from ahead and without its ears the head of a shorthair is 1.0 to 1.15 times as wide as it is high; these have 1.23 to 1.29, with the fur of the cheeks. Rejected: 1.7 with a level crown, which looked pressed flat. The forehead is a dome over the bridge of the nose, the ears stand upright before a round back of the skull, and one line runs from the ear over the temple to the cheek. The eyes are drawn larger than that, the rest is kept: almonds with a low inner corner, a dark line that is broad along the upper lid, a muzzle of two round pads with a small chin under them and a groove from the nose down. The mouth is two shallow cups that hold the pads from below, each end a little higher than the foot of the groove. In profile one easy line runs from the nose over the lip to the chin. The nose has broad wings and a stem, and each side has three whiskers. Rejected: one line up over both cheeks, which read as a drawn smile; two that only fall, which looked stern. Each has a face by its own shares (`art/animals/cat.py` BROAD, EVEN, SLIM): the red one broad cheeks and short ears, the grey one the even shares, the black one a narrow head, high ears and eyes that slant; the irises are yellow-green, amber and gold. The grey one alone has a white blaze up the nose. The eye is an opening cut in the skin, and its edge and the nose are finer pieces laid on the head, as the skin of the whole is too coarse for them; the muzzle is the same surface cut once more with a step of 1.6 mm, which brings a cat to about 11,500 triangles (at most 12,000). The lid is the skin that is missing in the opening, with the slit drawn on it from corner to corner, and turns up from under the cheek. Rejected: a half ball as the lid, because it stood out over the face like goggles and its dark edge read as a brow. Rejected: round eyes wide open with the mouth turned up, because the cat looked startled and drawn on; one face in three coats.
- Washing hangs across the narrow lanes on the way home and moves in the wind (`data/washing.tsv`, `src/scene/Washing.h`): the passage from the quay, the mule road, the lane behind the market hall, the stall stair. In the evening part of it is taken in. In the storm night a sheet and a shirt were forgotten, and beat in the gusts, which are those of the grass and the flags (6.13). A cloth is four stiff strips hinged below one another, and the turns run down it; four such columns stand side by side, each later than its neighbour, so the hem goes in waves. The two lines of the passage hang over the sight through its arch, which leads the eye up to the shop and the tower. Rejected: a line over the sea stair, because it hides the front of the market hall that the stair looks at; a cloth of springs, because nobody touches it and four hinges look the same from the street.
- The way up from the quay is lived in though most are down at the fair: in the evening two sit on the bench of the lighthouse road over the sea, one eats and looks out for his boat; a cat and a gull have the wall of the road, and one line of pennants of the fair crosses its bend between the high walls, over the eye (a row of `data/washing.tsv`); three of them are left in the storm night. More pennants lead there from the market, on hooks along the wall and the rock of the climb, so that the fair does not end behind the last stall. Rejected: a line on poles along the low wall of the climb, because it crossed the church tower that the climb looks at.
- The way into the upper hall, a stair down from the lane behind it, was taken for a low wall. The committee of the fair has set a gate over its head (`fairgate` in `data/left_things.tsv`): two posts wound in the colours of the pennants, a bar with a lantern at each end, and on each post a board with a painted lantern that points down the stair and is read from both ends of the lane. The pennants of the fair run to it over the lane and along the hall. In the storm night the gate stands with one lantern left and a few pennants over the lane; no lamp is lit there (10.2). Rejected: a board with words, because nothing in the town is written and a pointing board says the same; the gate alone, because from the west its posts stand one behind the other and a fresh eye walked past.
- The twelve fishing boats are of three kinds, built plank by plank from one table of hulls (`island/parts/boats.py`, `fleet.py` KINDS and LOOKS): seven that carry a slanting yard or its bare mast, three with a little wheelhouse and a derrick, two low skiffs with lamps over the stern for the squid. Each has its own colours, load and tyres, and a line from the bow holds it, but for the two at the pier; the ten larger ones have a name on the bow: ハマ丸, ナミ丸, オキ丸, イソ丸, ツバメ丸, ミサキ丸, シオ丸, マツ丸, ハト丸, ミナト丸. Rejected: one hull in twelve colours, because from the quay a row of like masts reads as a pattern.
- The boats at their moorings heave and roll with the swell under them (`shaders/surge.hlsli` SwellRide): each is turned as one body about the middle of its waterline, by the function that carries it in the surge of the opening. The town file says how much of it each takes: the stage and the boats of its public none, as people stand and sit in them, the two close to the pier half, and in the storm night less the more water a hull has in it (`spec.STAGE_STORM`, `spec.WRECK`); the raft and the boards of the stage float each for itself. A rope lies still on the stone and goes with its boat from the edge on, and the lamp on a mast is carried by the same sum on the CPU (`scene/Swell.h`). Rejected: a circle round the stage in which the shader stills every boat, because in the storm night the boats called back and the wrecks lie in it and stood like stone in the highest swell; and every boat as a thing of its own with a matrix, because the vertices of the town carry the middle of their boat already.
- The market in the evening has one group: a man and a girl at a rack of paper windmills by the wall, and a pot that steams over a fire across the lane; the other stalls are left as they are, their people at the stage. Each windmill turns with the wind at its own pace (rows of `data/left.tsv`). Rejected: a seller at every stall, because there are twelve faces and the stage needs them.
- Chimneys smoke where somebody is at home (`data/smoke.tsv`, `src/scene/Smoke.h`): the house beside the net-loft passage at noon and in the evening, the kitchen over the fried fish at noon, two houses of fishermen in the evening; none in the storm night. Its smoke is a row of firm puffs, in the light and shade of the clouds. The steam of a pot is six thin wisps that rise and are gone, in a duller colour, as the puffs of a chimney seen from near were foam. Rejected: soft pictures that fade, because they need a pass that mixes, and everything else in the sky has a hard edge.
- What somebody put down or lost tells of people who are not in the picture (`data/left.tsv`, `src/scene/LeftThings.h`). On the way up from the quay at noon and in the evening: flowerpots and a bucket, a basket of washing, tea on a stool, a bicycle, a broom, sandals at two doors. On the first landing over the market somebody who carries apples up in the evening sat down on the crate for tea. Higher up, under the pennants of the lighthouse road, stand the ladder of whoever hung them, a coat over a rung, the last line half let down into its basket, and a crate of paper lanterns that wait. From there to the church the way is long and has few people, so work and rest stand on it: the keeper's handcart with two drums of oil, stopped before the lighthouse, fish on trays and squid on a line in the wind of the sea, a board game half played on a bench under the trees, a hat on one cushion to keep the place. In the court of the lighthouse the keeper was called away: his oilskin dries on the wall, the book of the watch open beside a mug, a lamp and its cloth on a stool; two pots of tomatoes on stakes in the lee of the wall, lower than its top so that the oilskin stays clear, and the can beside them say that he lives there. At the door of the store beside the stall stair somebody shells beans at noon: a stool with the bowl, the basket of pods, the shoes at the sill, a broom at the wall and the heap it swept; in the evening the bowl and the shoes are gone and the basket is full of empty pods (no shoe of a child there, which would answer the one at the studio's door). In the storm night on the way to the church: sandals, a fan, a lantern, a basket of fruit tipped over, a bundle, a suitcase burst open, a handcart, a bicycle and an open umbrella that rocks in the wind, as people ran there, and before them on the north lane another lantern, a bundle and a fan; on the road down from the lighthouse, a suitcase lies burst open with a sandal beside it, an umbrella and two lanterns further on, and on the square a line of pennants is torn down; three wet umbrellas lean at the door. Before the doors of the names lies what was put out by day, as it was left: a stool on its side, a broom, a sandal here and one there, a suitcase open, the boots nobody took in; the paper windmill of the child still turns. At noon and in the evening each door of the names has what its line in `data/homes.tsv` speaks of: a lunch tied in a cloth, boots put out to dry, a chair short of a leg, a small clog turned over beside large ones, a paper windmill that turns. Nagi goes round the cart and the bicycles as round a person (`scene/Crowd.h`). The things are made of the rods, balls and boxes of the things in the hands (`data/left_things.tsv`). Rejected: a place in the map's data, because every move of a broom would build the town anew.
- What they carry and use is told in rods, boxes, balls and cords (`data/held.tsv`, `src/render/HeldThings.h`) and hangs on a joint of the figure, so the picture and the shadow need no second path. What both hands carry stays level half way between them. Rejected: a crate held by the chest, because it tipped with the back and the fish would have fallen out. A thing of a loop (the fruit of `choose`, the two sticks of `drum`) is had by whoever does that loop in `data/rounds.tsv` or `data/opening.tsv`, so the tables say who holds what. Rejected: the name of the drummer in the code.

### 6.6 Water

Rule 5, the sea.

- The sea by day is flat colour, light near and deep far (`#70dfed` to `#43abdf`), seen from the quay and from the lighthouse alike, with a hard horizon. No long white wave lines: only short pale dashes and dots, gathered toward the light; the noon sun's path is soft. Foam only as a thin line at the shore and at the foot of the quay, broken along its length; in the storm it is grey. White crests stay away from the open sea by day; on the storm night short bent crests of pale grey broken water, lying in no rows along the fronts of the swell, give the sea seen from above its form and its scale, fading into the haze. They break where a squall lies on the water: the squalls run down the way of the swell at 10 m/s and the crests at 4, so a crest whitens as the squall comes over it and dies behind it, and from the lighthouse the wind is seen crossing the sea. Some clusters break with no squall over them, so the sea is never bare in a lull. Between the crests a squall draws a thin veil of spray in bent streaks, seen farther out than they are. Rejected: crests that grow and die nearly in place, by which the storm sea looked like a still plane with blinking spots.
- One model gives every light on the water its image: the sun, the moon and the lamps are mirrored by the same small facets, so a low eye sees a path toward it and a high eye a pool, and the image is painted in two steps. Rejected: a column drawn for a low eye and cut by hand, because each view from above needed a rule of its own.
- The ripples are raised by the wind: they run round its way, so the slopes across the wind are a fifth of those along it, and the water in the lee of the quays is calmer than the open sea. A lamp seen along the wind is a narrow column; seen across it, wider. The town's image in the water takes a part of the ripples, so a lit window breaks up and the noon mirror stays.
- The images of the lamps are drawn with no test of what stands between, so a lamp in a room has none: the orange of the office's radio stayed on the water before the quay after the lights had gone out. The map tool marks each lamp that hangs inside the walls of a house (`world.in_a_room`: the rooms of the buildings made by hand, the outline of the others), and the town file carries the mark. The lit window is mirrored as the rest of the town. Rejected: a ray toward every lamp, because it costs up to 32 marches a pixel; the lamps that burn through the storm as the sign of a room, because two lamps of the office go out with the island.
- At sunset a vertical column of light lies under the sun, about 1.5 times the sun's width, breaking downward into short horizontal dashes; elsewhere the sea is a dusk blue. Rejected: a rose grey-violet, because the shaded walls, the rock and the ground took the same hue and the evening had no layers. The reflections of lamps break into short horizontal dashes too, and so does the glow of the sea: flat pieces of the water between the ripples hold the light, a few pixels high near and far, with dark gaps between them. The glow's are thin patches of water, about three times as long across the view as along it, holding the light of the gaps round them too: perspective squeezes a level patch by the eye's height over its distance, so each stands as a level dash at every bearing. A tenth of the water is in them, and a slow noise takes them away in places, so that they stand in groups with dark water between. Rejected: strokes as long as a lamp's, because perspective drew them out a second time and they were long tilted bars that merged; round patches, because those near the eye stayed round blobs, and smaller ones were grain; groups made by adding patches, because they ran together into sheets; a stronger glow in place of the gathered one, because the water between the dashes lit up with them.
- The glowing sea: the sea glows only where the water is disturbed: breakers on the shore, at the mole and at the quay's foot, hits on posts and hulls, wakes and steps. Each glow has a white-cyan core (about `#a7f8fe`) fading through blue to dark and dies within about a second. Between two breakers the water lapping at the foot of a wall keeps a thin line lit there, swelling and thinning in pieces, so the quay's edge is drawn by light at any moment. The waves running in spill light in bent bands along the coast, strong near it and thinning out over about 20 m, so the island seen from its heights has an edge of light. The open sea is a dark ultramarine and stays mostly dark, with few faint long arcs where crests spill, in no rows. A fine sparkle grain is part of a glow, never scattered points on calm water; the stars leave no points on it either, for the ripples spread them too thin to see. The light is in the water; it lights the foot of a quay or a hull only a little. With the island's lights out the same stirred water gives more light: the glow grows wider and fainter crests show, and its brightest keeps its colour.
- The glow is that of 6.3; the picture is in 6.10. Rejected: scattered points of light, because drawn they look like shards; crests of the open sea cut into pieces of one length on straight fronts, because from the lighthouse they were a grid of even dots.

### 6.7 Characters

Rule 6, the people.

#### Line, shading and light

- Outline: on Nagi alone, who is found by it at once; the other people and the scenery have none. Rejected: a line round everybody (seen in play, 2026-12-25). Back faces pushed out and compensated for distance, about 1.5 to 2 pixels at 1080 lines. The line's colour is the base colour times about 0.55 and follows the light and the moment's colour; the inner lines (face, strands of hair) come from VRoid's textures.
- Shading reads the MToon settings that VRoid exports (shade colour and shade texture, the shading shift and toony factor, matcap, rim light, the normal map), so what VRoid shows is what the game shows, under the game's four lightings and the torch.
- The shading rules are set in VRoid and measured by tests: two hard steps; skin shadow toward rose, about 0.7 of the lit side; hair in three steps with a band of highlight; a natural skin colour; characters no brighter or more saturated than the scene.
- The hair highlight that VRoid makes with emission becomes a highlight that follows the light, so clothes and hair do not glow by themselves at night. Each light shows it in its way: the sun and the moon a short band in their colour that goes round the head with the hour, a lamp one in its own, the sky alone (clouds, shade) a wide weak one; a low sun behind the head comes warm through the thin edge. Rejected: one band for all of them, which told the hour only by its brightness. The outline is the game's own, with VRoid's outline width texture as a factor.
- Rejected: the colour texture alone, because the shade colours, highlights and normals tuned in VRoid would be lost, and the game would no longer look like the work in VRoid.
- At sunset a character is tinted only in part, and the face keeps its natural skin colour. The main reference tints the face too; the game departs from it on purpose.
- The light on a figure belongs to the moment (2026-12-25): brightest at noon; warm on the lit side with a violet shade in the evening; in the storm the darkest, flat and slate blue, with the torch and the lamps as the only warm light; in the clear night cool, with the moon as a line along one side. Each `[light.NAME]` says it in five numbers (`figure_light`, `figure_lamps`, `figure_hue`, `figure_tint`, `figure_rim`), tuned with F5. Rejected: one limit and one share of hue for every moment. Every light strong enough reached the same limit, so a white blouse was as bright in the storm as at noon; and the lamps had no limit, so her own torch lit her front to white.
- Depth of field: in close views only (talk, cut scenes, the close-ups of the opening and the ending, a character about 40% of the picture's height or more). It is off while exploring, so the picture stays clear. What lies behind the one in focus softens with the distance, as behind a thin lens; the two of a talk are both sharp, and a framed shot takes it by how near its subject is (`render/DepthOfField.h`, `[focus]`). Rejected: a blur of what is nearer than the focus as well, because a shoulder at the edge of the picture would run over the face; and the levels of the bloom as the blur, because they hold only what glows.

#### The cast

- The cast: 6 VRoid characters. The crowd is twelve: four VRoid models of their own and eight figures made over the files of the cast (below), each with a stand of their own, not walking. Sora walks near her photo spots, and in the opening four of the crowd flee up the stair.
- The clothes of the crowd have a low chroma (sage green, slate, brown, wine red, grey-violet).
- Everything that moves reads VRoid's data: spring bones (hair and ribbons swing, with colliders), the skirt lifted by the legs under it, expressions (blinking at idle, an expression for each line in talk, the mouth moving while speaking), the gaze (the eyes look at the player).
- What hangs on Nagi feels the way her body goes. The springs run in the space of her feet, so that a jog does not blow the hair flat, and for that reason a start or a stop never reached them. Each chain is given the acceleration of the body with the sign turned, as a rider feels a car that brakes, and the push of the air against it, still or a breeze (`src/render/SpringBones.h`, `src/render/Breeze.h`, `[motion] swing_carried`). Rejected: the chains kept in the world, because the trail in a jog is then 66 degrees.
- The edge of the jacket and the back of the bob hang on a ring of short bones laid in at cooking (`tools/skin/hang.py`, `[[hang]]` of the look). VRoid gives a jacket no spring and turns only the last 4 to 7 cm of a lock. Each bone is stopped by a ball of its own, 30 cm in radius: off a small one the end slid sideways into the neck. Rejected: a cloth simulation, because a short stiff jacket swings as one bell. The crowd has neither.
- The student's camera swings about a point 7 cm over its edge, and the end of the strap goes with it, less the further from the camera (`tools/skin/carry.py`, `lever` of the look). Turned about its own rings it moved 6 pixels at the most. The rest of the strap is under load and lies still on the cloth.

#### Motion

- How a character moves is keyed by hand, pose by pose, for that character (author, 2026-12-23). Captured clips retargeted and corrected in tables were tried from 2026-12-10 to 2026-12-23: every correction (a shorter stride, feet on two lines, a shallower crouch, held poses) moved a fault to another place, the poses stayed another person's, and a motion that was missing could not be made. Keys cost more work and each pose is judged by eye; in return a pose can be told apart and explained. The gaits are drawn motion and not measured walking: tuned to the gait of real people, they looked wide and swayed from side to side in play, and the author rejected them (2026-12-24). A gait is compact above and long below: the head stays over the line of the feet, the hands stay near the waist, and a leg pushes off straight, trails, folds and swings through without a stop. The knees and the toes point ahead or a little in, never out, and the forearms stay close. A start, a stop and a leap keep their weight, solved from the keys when they are cooked (ARCHITECTURE, Skinned characters); a simulation of her body in the game was rejected, since it takes the pose out of the author's hands. Nagi is cool and brisk: quiet standing and walking, with the weight on one leg and small movements; a clear pose and a quick rhythm in the run, the stop and the turn, and no large twists. A stop takes two steps, whatever foot was down when the keys were let go: the next foot lands ahead and she stays on it, the other comes up beside it and the hips give once more; a start is a low quick step onto which the weight sinks, then a long one; a turn back is made over two planted feet, the head last to leave and first to arrive; standing long, she changes legs. The body answers the keys at once and the clip follows the body. The keys are in `data/motion/player.toml`, and what leads from one motion to another in `data/motion/player.graph` (ARCHITECTURE, Clips and The motion graph).
- The standard of her motion, so that a change cannot make it worse unseen (author, 2026-12-24). Its numbers are limits in `data/motion/standard.toml`, taken from measured footage of stylised girls of her kind and from what the author accepted in play. In words:
  - Quiet, not still. The head keeps its line and the feet theirs; between them the pelvis, the back and the shoulders always give a little. With the pelvis on a rail and a back that never bent, the run passed every still and read as a doll.
  - One part after the other: hips, back, shoulders, upper arm, forearm, hand. Parts that turn in one frame read as a machine.
  - Poses are held and the way between them is quick. The feet pass fast; the open stride and the ends of the arms' swing last.
  - No snap: a joint goes into a change with the speed it had. A start drops into the first step at once; a stop settles once, and nothing shifts after it.
  - Her temper decides between two right poses: small, near the body, upright, no gesture toward a viewer. The walk is where she is seen most, slower than a lively girl's (1.23 s a cycle): the hips are lowest as a foot lands and highest over a standing leg nearly straight, the steps long and the trunk a little back; the run has the common quick beat.
  - Turning is one movement: the head goes first, the chest after it, the hips last, and the first step already lands in the new way. Rejected: the same start for every direction with the figure turned under it, which slid the feet round.
  - On a stair every foot stands whole on a tread: one tread a step walking, two running. The body leans a little into the way up and stays upright going down.
  - Standing, she breathes unevenly and now and then does one small thing: changes legs, looks aside, takes the strap, steadies the camera. Between them she is left alone for some seconds.
- Motion is judged in motion. `tools/skin/review.py` plays every scene in the game, traces the joints as shown and measures them against the limits; then the old and the new are watched beside each other at the game's speed, and the author's word in play is last. Rejected: checks of the cooked clips and of single pictures, which passed while the game showed a snap at every change.

#### The look of each person

- What VRoid does not make well, such as hats, is made in Blender and hung on the bones of the hand and the head. The camera and its strap are the exception, built by `tools/skin/carry.py`: a strap has to follow the body it lies on, so it is computed from it and is right again after every change of the clothes.
- The looks of the others were decided on 2026-12-16; Nagi's is open again (14). At the end of August everyone wears summer clothes.
- Nagi is a university student (author, 2026-12-26) and is made anew in VRoid from an adult base, face and body included; nothing is carried over from the earlier model. Her clothes, hair and colours are not decided (14).
- On trial for her (2026-12-27): a short blue-grey jacket with one broad pale lapel on her left, a slanted zip and hem, a fitted dark top, high-waisted shorts and lace-up boots. VRoid has no jacket of this cut, so it is made as pieces, as a tailor would, over a volume from an image-to-mesh model (`tools/skin/jacket_cut.py`, the pattern in `data/character/student_jacket.toml`). `jacket_fit.py` binds them to her bones: on the seam of the armhole the trunk and the sleeve have the same weights, so it cannot open, and under the arm the share of each bone is solved from seven poses. Ten poses are then checked: one in which skin comes through the cloth stops the run; one of them is the hand behind the back, as it takes the camera. Rejected: the generated mesh worn as it was, because its sleeve had no elbow to bend, and a jacket built from formulas alone, which had no volume.
- Which figure she is hangs on one name, `[player] skin` or `--player-skin`: the figure of her in the ending and, where `data/portraits/` has a folder of that name, her portraits follow it.
- Until the new model is cooked, the earlier one stands in for her in the game. What this section says of her colours, face, skirt and tights describes that model and goes with it.
- Nagi's one accent is the camera strap worn across the body (brick red), the instant camera slid round to the small of her back, as one wears it to run: from behind, where the player sees her, it is the first thing seen, and it hangs clear of the skirt and of the arms' swing. The camera is her mother's: a navy case with cut corners, its lower half in worn brown leather, a pale face, brass fittings; the strap is broad webbing with a navy pad on the shoulder. Brown and brass are neighbours of the red, so the set adds no new colour family beside the navy.
- Nagi's colours over her VRoid file are in `data/character/nagi.toml`, because VRoid's defaults fail in a low sun, where her front is mostly in the shade: hair without a shade tone was one flat black shape, and the blue shade turned the warm off-white to lavender. The hair is a blue-black with a cool band of light; the brows show faintly through the fringe, as they are drawn by hand.
- Her look at rest is level and a little tired: the lids slightly down, the iris a slate dark under the lid and lighter below, one small catchlight. VRoid's clear blue eyes, wide open, read as lively, which she is not. Rejected: lids lower still, which glared from the side.
- What a painter puts there in any light is painted in: the fringe on the brow, the chin on the neck, the folds of the blouse, the hem on the thighs. The shade of her face is drawn too, for each side the light comes from: a clean jaw, the side of the nose, one lit triangle under the far eye. Rejected: the face lit by its own form, whose nose and lids broke the shadow into patches.
- Her skirt has 24 real knife pleats, which open over a raised thigh and close again. Rejected: pleats painted on a smooth cone, which stretched like rubber over a raised thigh; and the pleats as simulated cloth, which twitched where the leg, the waist and the length of the cloth disagreed and wrapped the thigh as a sack. A pressed pleat keeps its shape and turns about the waistband, so that is what it does.
- Sora is made by the author in VRoid, saved from Nagi's project: the skin, blue eyes, near-black hair and shading are her sister's. 1.28 m and six heads tall (2026-12-25): at five heads the head was too large beside Nagi's. Their mother's instant camera hangs on her chest (a Blender prop).
- Sora wears one dress of sage green to the knee, with a round cream collar, three buttons and one cream stripe at the hem, white socks and black strap shoes. VRoid's dress is the pattern; its skirt and its collar are made anew at the cook, since the skirt stood up as a spike over each raised thigh and the collar was paint on a tube round the neck. Her skirt moves as Nagi's does, with 16 wider pleats.
- The others of the island are VRoid's templates with colours of their own (`data/character/<person>.toml`): Teru in a white shirt with navy tie and trousers, Kochi in a moss green knit with glasses, Gou in a white shirt, khaki and boots, Suzu in a white blouse tied over a coral dress, the one warm red among them. The four of the crowd with a file of their own: an old woman in an indigo kimono, a student in a knit vest, a woman in a cream shirt and a long tweed skirt, a man in a sand jacket.
- Every person has a face of their own, the crowd too. The six and four of the crowd have a VRoid file each, with hair and clothes used once. Katsu and the eight others of the crowd stand on such a file a second time: the face is mixed out of others (`tools/skin/kin.py`), and the colours, the height, the age and the stand are their own, with the cut of the clothes the file's. Seven of the eight have a cut of hair of their own; the woman with the grey bob shares it with the one in the cream shirt. Katsu has a moustache and the captain's cap (`tools/skin/cap.py`) besides. The eight are seen before the stage and on the stair, mostly from behind. The people are few and seen from near, so a face met twice is noticed. Rejected: three of the crowd as other colours over the bodies of Gou, Suzu and Teru, and one face under several hairdos.
- Teru and Gou keep their bodies, clothes and motions and have a new face each (2026-12-28): the features are moved one by one (`[face]` of the look, `features.py`) and the hair is that of another file of the crowd (`[hair]`, `tools/skin/wig.py`). Teru's half shut eyes between two curtains of hair looked sly; now the eyes are open under level brows and the hair is swept back, its line brought down along the skull with a recess at the temples, since as the file had it the line was an even arch like a hair band. Gou's drooping brows looked sorry; now they are level over long eyes, on a broader jaw, with short brown hair whose locks are cut over the brow: each lock goes only the first part of its way and is as wide as before at each share of it, so it still ends in a point. The normals of the hair of both lie for the most part as those of one round head, so the light runs over it as one band; with a normal for each lock it broke into grey blocks. Rejected: the ends of the locks pressed up to one height, which left them ragged; a parting cut short for Teru, which kept the old look.
- Six more of the list of the lost have a figure (author, 2026-12-28): Sawa, Masu, Hira, Haze, Ayu and Tobi. With them the townspeople are nine men and nine women, four of them under twenty, six under forty, four under sixty and four above. Meba, the small child of Shira, is a name on the list and a voice at her door and is not seen, so that Sora and Tobi are the only children in the picture. Rejected: figures for three small children, because there were too many of them and their large heads looked wrong beside the others; Tobi has the proportions of Sora, 5.7 heads.
- Each of the six is put together (`tools/skin/person.py`, `data/character/NAME.toml`): the body and clothes of one VRoid file, the hair of another, the face mixed and then moved feature by feature (`features.py`), the build by a length and a girth for each limb (`build.py`), prints, freckles or a beard painted by the place on the figure (`painted.py`), a head band or an apron laid round it (`bands.py`). The cut of the clothes stays VRoid's. Two faces count as different by the measured proportions of the features, without hair and colour. Rejected: a VRoid file for each, because the ready bodies, clothes and hair were there, and the sliders give no child's build; and a figure made smaller as a whole, which is a small adult. Their motions are those of the crowd, solved for the new body. Hira has a stand of his own for the bad back, and Masu a talk and a thanks of his own, because hands laid before a slim body are inside his.
- Clothes other than Nagi's and Sora's skirts keep the cut VRoid gives them. Suzu's dress is VRoid's, narrowed by its slider until a hanging hand stands clear of it. Rejected: the pleated skirt of the cook on it, which looked foreign to the dress and cut through it.
- Suzu's stage dress is a marigold kimono top with wide sleeves and a pattern of arrow feathers, a red sash, a dark blue band tied in a bow over its lower half, a long blue skirt of 20 pleats with two cream lines of waves at the hem, and ankle boots, as a singer of the 1910s wore them. Top, sash and boots come from two files of the crowd (`tools/skin/dress.py`); the skirt is the cook's, as Nagi's, cut to the shin, since a skirt with no seam between the legs is what was worn with such a top. Rejected: the skirt of her day's dress let down on its spring bones, a smooth cone that bent like a pipe over the knee. The sleeves are flat bags, as a kimono's are, and hang from the arm by their weight: a hand may turn as it likes, and the sleeve only swings. Rejected: VRoid's round sleeve on two spring bones, which turned with the forearm like a board and went through the skirt. The feathers stand in columns 3.6 cm wide, every other one the other way up, counted from the middle of the body out along the sleeve and hanging as the cloth hangs, for a kimono is sewn of straight widths. Rejected: the feathers on VRoid's own layout of the picture, whose strip for a sleeve drew them out into patches. The sash is a band of its own mesh with its turns drawn. The bow is to one side, clear of the hands, and its two ends swing on bones of their own. In the dress she stands with the right hand over the left below the sash, the elbows in and the toes a little in; when the right hand goes to her hair the left one holds that sleeve, where the hands behind her back of the day's clothes left two empty sleeves in front, as if she had none. The hands lie on the cloth and never in it, since the arms make room for the sash and the skirt. When she turns, the hem of the long skirt follows the hips late and is thrown out a little: each ring of it is a spring about the plumb line, the lower the slower (`render/Skirt.cpp`), since a pleat that only swings in its own plane turned with the hips and left the skirt a rigid cone. Sleeves, skirt, bow and hair feel the wind of the scene, the one the plants and the sea have, up to 8 m/s, and none under a roof (`render/Breeze.h`). Rejected: the whole storm on them, which laid a sleeve over her hands. The blue is a bright one: she sings before a sail that is dark violet in the evening, and with the first draft's indigo the skirt went under in it. The rule for where she wears it is one sentence: at noon she has the day's clothes, everywhere else the stage dress. Noon is before the festival, when she practises and nobody has seen the dress yet; every other place is the evening she sings in or the same night after it, and in it she is known at once as the singer, before the church, inside it by candlelight and on its square before dawn. `data/outfits.tsv` holds a row for each place, and `tests/test_cast.cpp` keeps the rule.
- VRoid's grown faces are smooth, so age is drawn on them as a painter would: thin arcs at the cheeks, under the eyes, at their corners and on the brow, each running out to a point (`[[cast]]` folds). Rejected: a shaved shade on the chin, which looked like a mask with an edge; lines painted in VRoid, because there they cannot be changed by a number.
- Sora's walk is a child's: 0.70 s for two steps, 1.2 m/s, a spring in it, the arms long and loose. Rejected: Nagi's walk on her body, which was a calm girl's walk made small.

#### Clothes

- Clothes for every character use VRoid's templates, the look made by sliders, colours and patterns painted on the texture. A look of two layers is painted on one template, or templates are stacked in one item.
- Clothes are shortened by sliders. A cut by transparency alone leaves black under the cut, which becomes a dark edge at a distance.
- White is a warm off-white (about `#EDE6D8`) in place of pure white. One small accent of saturated colour at most. No fine stripes, which shimmer at a distance, and no print. Suzu's stage dress alone has one, as it is a costume and worn to be looked at: broad feathers in two tones of one yellow.
- How each model is made and exported is in `build/art/characters/` (`sora_vroid.md`, outside git): VRM 1.0, materials not merged so that the names "Face" and "Eye" survive, two exports for the tights.
- Rejected: freely drawn concept outfits (an open jacket, a buckled raincoat, a cable sweater), because VRoid has no template for them and the author could not build them.

#### The tights

- The tights are sheer: where the leg faces the eye the skin shows through, and toward its edges, where the eye looks slantwise through the layer, they close softly to near black, with no bright rim. They are closest at the ankle and thinnest on the front of the thigh, and a bent knee draws them thinner. The thread changes too: paler and greyer where it is drawn tight, deeper where it is slack (`TightsDye`).
- The skin seen through them keeps only a part of its hue, because the grade deepens a dark colour: with all of it the leg was bronze in the evening and by the lamps.
- Sheen: a soft anisotropic band along the leg, stronger and narrower where the cloth is tight. Fibre: a fine weave close up that fades with distance, against moiré.
- Every light gives the tights its own line: the sun or the moon, each lamp and the torch, in its colour, by its strength and distance. All of them together stay under what one light gives at the moment's most, so several lamps never add up to a white stripe.
- Their material is fixed: one set of numbers in every light, in `[tights]` of the config, held by `tests/test_mtoon.cpp`; the light and the wet change how they look, nothing else. A thread near black, about a fifth of the skin's light through it at the ankle and nearly half on the front of the thigh, with a soft narrow sheen where the cloth is taut. Rejected: thinner (a bare leg at noon), thick and matt (a flat black at night), and satin (a hard stripe in the evening).
- The sheen of the tights moves with the leg: over a bent knee the cloth is drawn tight and its line is narrow and bright, on a straight leg it is slack and the sheen wide and dull; slight waves of the knit break the line up as the leg turns. Rejected: tight and slack places painted once, whose highlight lay still in every step.
- The outline over the tights is the skin seen through them at the cap, so the leg keeps its line without a black ring. Under the tights the sun's light and shade turn softer by their mask, so a low sun leaves no line down the leg; the body, clothes and face keep their cut.
- VRoid paints tights into the body texture, so the game's model has none. The shape (length, top, lace) is chosen in VRoid and exported once with the tights as they are, then once without; the game uses the second, with real skin on the legs.
- A small tool in `tools/skin/` compares the two body textures and writes the mask: R where the tights are, G their thinning by stretch, which can be painted further by hand. Colour, thickness, sheen and weave are in the game's config and come back with F5.
- Rejected: tights painted into the colour texture only, because the skin would not show through by view and the legs would look flat.

#### Rain on a figure

- Rain on a figure, Nagi and everybody else alike: one number, how wet they are, taken up in some ten seconds in the open storm and given back in about a minute under a roof. It shows in this order: the gloss of a film (strong on shoes and the camera's leather, faint on cloth), beads near by, and last a slight darkening. The tights change in the order wet nylon does: first patches of darker thread with soft borders, up from the ankle, a little duller than dry; then, wet through, an even dark leg whose sheen is about half as wide and stronger, broken where the film is; dry again from the thigh down. Few beads stand on them. Wet hair is darker and its band splits lock by lock. Rejected: runs down the legs, whose dark line read as a ladder in the tights. No cloth turns more see-through by the wet, and the face stays dry.
- The wet belongs to its moment: a figure seen in another one is as if they had stood there all along. Rejected: wet clothes that dry in the next moment, since nothing but what is known is carried between moments.

### 6.9 One style for the whole island

The present forms of a European (Mediterranean) harbour town stay, made into a tidied and beautified Europe, as in the main reference.
The anime look comes mostly from the palette, the roofs in two steps, the clean walls, the window openings and the detail at eye height; no remodelling is needed.
Rejected: a Japanese seaside town (tiled roofs, timber houses), because the whole island would be rebuilt, which cannot be done before 18 February.

#### One measure of detail

What stands beside a way is seen from 1 to 6 m, and there a fine wall, a smooth rock and a bare slab side by side read as three hands. The ruler is the lane of the bakery (`northlow`, 28 m along it), where wall, paving and houses carry the same detail. Colours are 6.2, houses 6.12, the making of rock and walls 7.13; this is what holds between them.

| Between | Rule |
|---|---|
| Plain faces | within 6 m of a way no rock or bank shows a plane wider than about 1.5 m without a joint, a ledge or a plant; a house wall longer than 4 m has an opening, a base course, quoins, a pipe or a plant |
| Stones | laid and painted walls have one stone: courses 0.17 to 0.27 m high (0.19 where they are painted), stones 0.3 to 0.6 m long, joints 12 to 25 mm. Rejected for the painted ones: courses of 0.23 m, big blocks on a high wall close by. Larger ones are for piers, corners, the quay and the breakwater |
| Kinds of stone | one kind of wall stone in a district; it changes at a corner, a pier or a flight, never along a face |
| Steep ground | ground steeper than about 50 degrees beside a way is rock or a wall, never grass or earth painted on a slope |
| Rock and wall | a wall ends in a pier, in a return of its own, or runs at least 0.3 m into the rock; no sky between them |
| Wall and ground | the foot has a course that stands out, grass or stones; the top has a coping of slabs |
| Walls | a wall holds a bank, guards a drop or bounds a garden, or it is left out |
| Distance | under 6 m the joints are cut, from 6 to 25 m they are painted, beyond that only forms and tones |

Rejected: more detail everywhere, because the eye needs calm faces between the busy ones; the rule sets how fine a mark is, and 6.5 where marks stand.

#### One set of furniture

A chair, a stool, a table, a cupboard, a shelf, a bed, a rug, a lamp, a stove and a row of books have one form each on the whole island (`tools/map/island/furniture.py`). Size, wood and turn are data, so a child's table and a clerk's desk are one drawing. The rooms made in Blender and those of the generator draw it through the same frame (`art/harbour/furnish.py`), so the form stands once in the code.

- Forms are large and few: posts one can count, one rounded edge, two tones for a piece of wood. What is small stands together in one place of a room, on the table or on one board, and the rest of the board is left empty.
- What a body cannot walk through is the box of the room's data (`spec.py`), and the drawing is fitted to that box.
- Rejected: furniture of its own for each room, because five chairs by five hands read as five islands, and each had to be mended alone; one model placed as it is, because a room then cannot say who sits there.

### 6.10 Look development

- A picture comes first, then code: one picture answers whether it is liked.
- The target pictures are chosen (`build/art/target/chosen/`, outside git): the clear night, which is the opening's first picture (the quay at 19:30, the sea glowing); the way the sea is painted; the mood of the storm night. The last two were made on the old map of the storm night and are read for the sea and the mood only.
- Where a picture and the six rules disagree, the rules win. The target picture still has flat roofs on the middle and far houses (6.12), a sky brighter and more saturated than rule 4 (6.11), too many lit windows (6.11), and too small a glow round the lamps (6.3).
- The rules are built into the game after the picture, compared before and after, then spread over the island and the four lightings.
- The rules are numbers in tests: `tools/map/tests/test_palette.py` and `TestLook` (`tests/test_look.cpp`) measure the difference of hue or lightness between neighbours, roofs darker than walls, the chroma of a neutral surface in each moment, the ratio of shadow to lit side, the lightness of the darkest place. They can be pointed at in an interview.

### 6.11 The night

Rule 4.

| | Clear night (the first half of the opening, the calm of the ending) | Storm night (the opening's storm, the night that is explored) |
|---|---|---|
| Base colour | a bright ultramarine, hue 250 to 265, chroma 0.06 to 0.12, middle tones about L 0.38, the darkest about 0.20; the sky brighter than the land and more saturated, chroma 0.12 to 0.18; what stands far off goes into blue air (6.3) | a deep blue that leans to green in the darks, chroma 0.025 to 0.045, middle tones about L 0.30 to 0.40, the darkest about 0.18; the sky a clear step darker than the ground in the moon, so the town and the way stand out against it; the open ground never under L* 28, its shadows never under 15 (TestLook) |
| Stars and moon | sparse stars (about 6 to 10 in 100 by 100 pixels) of mixed size (2 to 5 pixels), in loose groups with gaps between, with a little soft glow, mostly white, a few magenta or cyan | no stars; the moon only a brighter edge of cloud |
| Warm colour | about a quarter of the windows lit (amber); bright warm colour on 1% to 2% of the picture | the torch only (under 1%), a warm white of its own and none of the peach of the street lamps, so no wall looks lit by a lamp that is out; most windows dark, the church lit |
| Lamplight | falls off smoothly on walls and ground, without rings, to a tenth within about 0.1 to 0.14H; on a surface it is a peach softer than the amber of the glass, so a wall keeps its hue | the same |
| Rain | none | drawn mostly on the ground (splashes and glints), with few streaks; no white rings of rain |

A drop that hits level ground under the open sky throws up a small crown: two or three flat ticks, about 7 cm high, that rise, open and fade within 0.2 s, in the pale colour of the drops. They are seen near the walker only and fade out between 6 and 10 m, before one is a dot; none lies under a roof.
Rejected: rings on the ground, because they read as white rings; splashes to the far end of the quay, because at a few pixels they are specks on the dark stone.

The ultramarine of the clear night on bare stone is the eye's own: in dim light it sees with its rods, which tell no colours apart, and what they see reads as blue. The light of a surface that is dim and nearly grey turns toward one blue at its own brightness; what has a colour (a painted wall, a flower) or light (the pool of a lamp) keeps it. Whether a thing has a colour is asked of its material and not of its light: brown wood under a blue sky sends out a grey, and the planks of the pier would turn as blue as the stone (`OwnColour`); lying flat they also take the sky's light a wall has, not the deeper blue of the moonlit ground. Near a lamp the eye is used to its light and sees with its cones, so the stone of the lit quay is nearly grey and the tower and the cliff, away from the lamps, are the bluest. By day there is none.
Rejected: a night colour for each material, because it is a second palette to keep for one light; a bluer light of the sky alone, because it dyes the six walls one hue before the grey tower turns blue (6.12); a blue veil over the whole picture, because the lamps' pools go cold; the turn made in the grade, from the colour of a pixel alone, because the quay wall and the cliff are alike in brightness and colour and only the lamps near one of them tell them apart.
From 19:30 to 20:00 in the opening about a quarter of the windows are lit.
Three of the six street lamps of the quay are out in that half hour (`spec.LAMP_NIGHTS` `festival_dark`), so the glowing sea at the quay's foot is seen beside darker stone. The one in the middle of the opening's first picture burns: it is what the eye goes to there, and it was one of the dark ones at first. Those left, the strings of the fair and the doors keep the way.
The moon stands where the hour puts it over an island at about 33 degrees north at the end of August: twelve days old (93% lit, round in the sky's soft halo), 28 degrees up in the south-east (bearing 141) at 20:00, the middle of the opening's hour, and 31 degrees up in the south-south-west (213) at 00:30, behind the storm's cloud. A full moon was rejected: at 20:00 it stands 15 degrees up in the east-south-east, and the town would lie in long shadow through the opening.
The sun stands where the hour puts it over the same island on the same day: at 12:00, the noon's bell, 66 degrees up toward 167, nearly south; for the evening at 17:45, 13 degrees up in the west (273), the hour of the evening (17:30 to 18:55, 1.5) whose sun keeps flat ground in the middle tone of the light's steps and the sky's rings of a low sun. It sets at 18:50 toward 282. The sun of 18:45 was rejected: 0.3 degrees up, it leaves the town flat and dim and the rings faint.
After the island puts out its lights at 20:00 (5.1, beat 5), and in the ending, only the church and the windows of what was saved are lit (10.2, 10.7).
The lights go out from the summit down to the quay, one by one within a quarter, and the windows with the lamps; the glow of the sea rises with it. All of it follows one number, 0 on to 1 out, that the scene moves (ARCHITECTURE, Lamps). In the storm no lamp burns but the dial of the radio (10.6) and those inside the church, whose windows they light. The church is the one warm place of that night: candles on the altar, in the painted niche with its gold stars, on the walls and by the door, where the people who shelter have put a crate, blankets and a bedroll; its windows are dark from inside. In the other states the candles stand unlit.
Rejected for the storm: a near-grey night with sky and land as bright, because over ten minutes of play it was one grey with nothing for the eye to go to; rays of light in the air as strong as by day (`shafts`), which laid a pale veil over the whole sky on the moon's side; street lamps that burn, because the power is out. The torch is a small bright pool: a wide one turned every wall near her into one flat brown.
Rejected: a light set of its own for 20:00, because the step between two sets is one cut and the lights go out one after the other; a clock that runs by itself, because the beat is set off by a place (5.1).

### 6.12 Buildings

Rule 1.

| Item | Rule |
|---|---|
| Roofs | all pitched, hipped, gabled or a mansard, about 40 degrees; slate blue-grey, brick red and red-brown, by building; dormers and low square chimneys. The two flat roofs of the quay that are walked stay (the route uses them) |
| Walls and mouldings | six pale wall colours (cream, pale yellow, mint green, pale blue-grey, pale lilac, ochre), their values spread apart; a string course at each floor, a simple cornice, quoins, stone sills; arches only on the quay's ground-floor arcade and on key buildings, loggias removed; a base course of light warm stone, about as light as the walls' middle and never the darkest thing of the front (OKLab L 0.6 to 0.8) |
| Windows | white frames of many panes. By day a pane shows the dark room behind it, on six of ten a curtain in its upper part, and a fifth of the sky, more in a slanted shine that slides as the walker passes (`GlassMirror`, `GlassBand`, `GlassCurtain`); a pane of sky alone read as a hole through the house. At night some glow warm yellow. Shutters on some buildings only, in clear colours. The windows of a room that is entered (the keeper's cottage, the harbour office, the fish shop) are holes through the wall whose panes face the street alone: from the room the eye looks out over the town (`planhouse.panes` clear). A wall that holds a bank has none: the back of the harbour office stands in the earth under the lane, and its six windows there looked into the hill, so shelves of ledgers took their place (`spec.OFFICE` shelves). The church's lights stay leaded glass |
| Shading | 2 to 3 steps on each face, a soft shadow under the eaves, no outline |

What looks into a room is made of the same few things in every building: walls under a pale warm wash that keeps a part of the wall's own colour, and wood of a warmer brown (`town/indoors.py`, `spec.INDOORS`; the roles `limewash` and `wood_in`). The generator asks for the place, a point just before the face within the walls of a room (`solids/rooms.py`), so it holds for art and for generated furniture alike. Before it the rain runs and bare patches of outdoor plaster, which stand where the occlusion map is dark, lay on every wall of a room as smoke. The sky's light on such a wall keeps its strength and loses three quarters of its hue (`surface.hlsli` RoomLight), as light does that goes from wall to wall; with the sky's own hue on each side, one wall of an evening's room was pink and the next violet. The passage under the hall and the round rooms of the lighthouse count as rooms. The wash has a paint of its own (`PAINT_LIMEWASH`), wide and faint, since a wall is what the things of a room stand before; and it takes only 0.4 of the shade of the bake, which counts the light of the sky and not what pale walls throw on to each other. Rejected: new names of materials in every building, because each would have to be baked again; the speckle of stone for the wash, because every wall was restless.
The room at the foot of the bell tower is limed inside too, over the ochre dado of the nave and round into the doorway, and its oak is lighter than outdoors (`art/church/tower.py` limed). The tower is of dressed stone, which no rule turns into plaster: walls, floor and stair were one dark brown, violet in the evening, and the rope that the eye should meet first was lost in it. Behind its west wall the corner stones, the plinth and the eave of the church came into the room; the lime hides the first, the other two end within the wall, and `test_indoors.py` holds every room free of its neighbours.

A blank end that stands free over a lower neighbour is a front too when a square or a stair looks at it: the cafe's end over the sea stair, the end of the market hall (`spec.PLAIN["free_ends"]`, `kit.free_end`). It has the string courses of its front, one true window or blind arches in the shade of its own wall, one large calm stain, and a climber (6.13). The colours of the quay's houses are data (`spec.QUAY_LOOK`): the largest blank end takes the palest wall.
Rejected: rows of windows on these ends, because the neighbours' roofs and the stack in the upper hall stand against them; many small cracks and stains, which read as noise at the game's size.

The bare walls along the lanes, 40 square metres and more of plaster, have at most two shuttered windows each at the height of a floor, by a table (`spec.STREETSIDE`, `parts/streetside.py`), put on the wall that is drawn by a ray. Rejected: more stains and patches on the plaster, because a wall without an opening stays a wall of nobody. The arch at the foot of the east stair has one of them on its inner wall; a lantern was rejected there, because one hangs in the arch already.
What stands in a street belongs to somebody and touches something: a line hangs from wall to wall, a shrine is a small house of stone on a wall or a pier, a closed way has a wall and a gate. Rejected: free poles with nets, lines and boards on them, which from the lanes read as scaffolding left over.

The two buildings that are seen from everywhere, the lighthouse and the church's front with its tower, carry their style in a few large pieces of stone, each deep enough to throw a shadow of its own at noon: the flat steps of the light fall on forms, and a plain wall between them stays plain.
- The lighthouse is a white shaft of lime, drawn round with four sides to each of the 18 of its collider, on a foot of masonry with a stair on tall arches (7.13): the dark of the arches and the pale parapet of the stair over them are what is read of it from the harbour. The shaft narrows on one curve from 8.4 m at the foot to 5.7 m, slender stone brackets carry the gallery, the lantern stands on it under a ribbed dome of copper, half a ball (its proportions: 7.13), and a frame of dressed stone with a fan of glass stands round the door, a lean-to of copper over it. String courses over the door, under the keeper's room and along the stair keep the shaft from being a blank wall to a walker beside it. The outside is drawn by the plan (`parts/lighthouse.py`, `parts/beacon.py`), its stair, flags and copings stone by stone (`parts/beacon_steps.py`) with the tools of the other stairs of the island (7.13, Flights): as plain sheets they had no edge to catch the light where she walks on them; the body still walks a slope, the rooms are hand-made (`art/summit/lighthouse.py`). Rejected: the grey tower with a red band and trim of coursed blocks on a round terrace wall, because from far it was one closed column and its foot led nowhere.
- The front of the church has a string course at the eave, a raking cornice, three blind arches and a cross. Its porch has arches and a gable of tiles over a field in the blue of the niche inside, with gold stars: the sign of the door from the square. The south light of the front begins over that roof outside and is whole inside.
- The bell tower has a row of small arches under each course, quoins without gaps, pinnacles on its cornice and a flared roof with a dormer on each side.
- A few ragged patches of bare stone show in the plain walls; the shaft of the lighthouse has none.
- The solids are unchanged: the trim reaches at most 0.35 m out of them where a body walks, and the arches stay over a head (`test_art`).

Rejected for the two: more sides for the collider too, because the stair, the window's reveals and the way in are built and tested on 18; joints over the whole shaft, because at the size of the game a grid of lines takes the calm of the wall; a stained texture, because the stone has flat colours and no map; a pediment as the porch's solid roof, because the camera and the body are tested on the flat one.

The houses of the courts are gallery houses (7.2, `art/courts`): narrow, high gabled fronts with timber galleries on curved brackets, open below for work and glazed above for the light. These rules hold for all of them:
- The group comes first: the houses of a court stand turned to each other, one high and one broad, their eaves at least 0.4 m apart in height, and the skyline steps down to the sea.
- A calm pale wall, few windows, and one deep opening a house. The walls and the joinery of a court are one family of colours.
- The door is a place: a leaf that is seen, one broad step, a cover, a light, stone flags before it, all at the height of the court. The wall stands on one row of large light stones.
- The roof is seen from below, so it has an edge: round tiles at the eave and the verge, caps on the ridge.
- One sign of who lives there, made of the house itself and shown as work in progress: the lanterns that dry in Sayo's gallery, the paper flowers in Ana's window. No sign on a roof.
- Mouldings go by rank: string courses and quoins belong to the quay and the key buildings; a house of a court has a plain band under its rafters and a light frame round its windows.

The eave, the pitch, the door and the boxes that stop a body are data, a row for each house in `island/directions.py`. A gallery over 2.4 m needs no box. The plan lifts an eave that could be reached from the hill beside the house (`lots.clear_roofs`).

Rejected for the courts (2026-12-25), after three forms of the east court were built and compared from the same places: plastered volumes stacked down the hill, and big roofs that come down low over porches. The gallery house fits the fronts of the quay best and has the most depth; a low roof also puts the door under it in the dark.

Rejected: a dark stone base course (a share of 0.4 of the stone's colour), because at night it was a black stripe under every house, and the target picture stands its houses on pale stone.
Pitch, colours, mansards and dormers are data (`land.LOT_ROOFS`, `spec.PLAIN` roof and dormer).

### 6.13 Plants

A full system of plants: trees, shrubs, flowers and grass that moves in the wind, drawn by GPU instancing and placed by map data; about 5 days.
Rejected: a few hand-made trees, because green is what the picture lacks most.
Their look (the colours, clumps painted as masses) follows the target picture (6.10).
Made: the trees, the shrubs, the grass, the flowers and the climbers, in the wind.

#### Crowns and leaves

- A crown is a few round masses, as a painter blocks it in, under cards of leaves. A closed core in each mass hides what lies behind; the cards give the outline its leaves. A card is lit with the normals of the masses, so a hundred cards take the light as one round thing, in the same flat steps as the walls (6.10).
- Rejected: smooth closed crowns without cards (clay: the first trees of the island were that and read as cut stones); cards with their own normals (every card its own light: noise).
- Two or three shapes for each kind (umbrella pine, olive, cypress, shrub), turned, sized and tinted plant by plant. Every plant is a copy of one of them on the GPU ([Architecture](ARCHITECTURE.md), Plants). Rejected: every plant's own triangles in the static batch, some 40 KB a plant and no wind later.
- A little of the sun comes through the leaves, so a crown has a shaded side and never a black one.
- Against a low sun a crown keeps two bands. The sky over the horizon toward the sun is the brightest part of the sky and lights that side of a crown, in the open or in the shadow of the hill; and light comes through the outline, where the way to the sun through the round mass is short. The middle stays dark, so the crown is still seen against the light. A cypress, whose sides the high sun of noon only grazes, takes that light from the side at noon too. Rejected: more light on the whole crown, which lifts the dark with it. The amounts are at the head of `shaders/plants.hlsli`.

#### The wind

- The wind (`shaders/wind.hlsli`) is a function of the place and the time and keeps nothing from frame to frame. Gusts are a field of noise that travels down the wind at 7 m/s, so one gust takes the trees of a slope one after the other. A plant leans and swings about its lean as an arc of constant length on a foot that stays; a tall one swings slower. The masses of its crown swing by a few centimetres after one another, and the leaves near the eye tremble. In the storm each bough swings farther and in its own time, and takes the wind of its own place, so a gust goes through a crown from side to side; the closed core draws well back under the pressed leaves, or it would lie bare. In a light wind the swing of a crown grows faster than the wind (`WindLively`), so the trees of noon still stir in the calm between two gusts. In the storm a card of leaves goes and turns as one stiff piece about its middle (`WindCard`) and keeps its size; one that is swung nearly edge on turns a little toward the eye (`WindShown`), or it is a comb of lines before the sky. Rejected: a stronger swing of the whole, by which a crown slides over the street as one lump; the wind asked at each corner of a card, which the press of the crown draws out to 1.7 of its length, and its leaves to threads. Rejected: a shift that grows with the height (a tall plant is stretched); springs with a state for each plant (the shadow, the tests and a lost device would each need that state).
- The strength is the light set's `wind_strength`, and the direction its `wind`, the same as the ripples on the sea. Noon 0.35, light air: leaves and thin tops move. Evening 0.36: the wind that rises at about 18:00, a lull and the first gusts that pull at the bunting. The storm 1: every crown leans, also between the gusts. The clear night 0.12: almost still. The lean goes with the square of the strength, as the push of the air does, so the storm is far from the light air of noon.
- A gust is there to be seen passing. It comes at once and dies away slowly, its front is bowed. A light wind falls to a quarter of its strength between two gusts and stands a third over it in one, so its mean stays the strength of the set; a storm falls to three quarters. Rejected: gusts a quarter deep in every wind, in which the noon only trembled; a stronger noon, because the calm between is what shows the gust, and the sea and the clothes take the same number.
- Everything in the open answers that one field: trees, grass, the flags, awnings, lanterns and signs of the town (`shaders/hanging.hlsli`), the bunting on the aerial, the washing, the paper windmills. `src/scene/Wind.h` is the same field for what the processor poses, and `test_plants.cpp` holds the two together. The smoke of the chimneys goes to the same side. Rejected: a gust of its own for the washing, as it was: it blew at another time and to another side than the grass under it. The breeze in hair and skirts stays apart (`render/Breeze.h`): one figure in one place shows no passing gust, and her motion is judged by itself. Rejected too: petals and leaves torn loose by a gust; the flags, the hems and the grass show it already, and loose bits would need the ground under each.
- What hangs is a part of the town's one mesh. The generator says of each such triangle how it hangs and how far its corners are from what holds it (`Mesh.hung`), and the vertex shader moves them, so the held edge stays by construction and the shadow moves with the picture. A cloth turns about its line down the wind with a wave running to its hem and along it, so a long hem does not flap as one board; the light keeps its normal of still air, as a crown's does, or the stripes of an awning would go white in the sun with each gust; the cloth before a counter lifts to its free side only; a lantern swings by a few degrees under its cord, and the light it gives stays where it is; the slack sail of the evening fills to a belly between its yard and its two tied corners and falls slack in the lull, and its folds are pulled smooth in the light as it fills, the one cloth whose light changes, since a belly seen from the front has no other sign; its free edge from the peak to the clew billows with it; the full sail stirs at its free edges. In the storm night the awnings of the stalls that the wave threw down fill from below between the posts and their wet hem on the stones. The washing on the front of the quay's row and the hem of its awning stand in the model as flat squares; the generator takes them out and hangs them in rows small enough to bend (`spec.ART_CLOTH`). That washing, in the lee of its wall, takes the square of the wind, as the plants do: it stirs at noon and flies in the storm, where a cloth that takes the wind as it is swings at noon half as far as in the storm. The cloth of the stalls keeps that livelier noon. The flag and the hem of the awning of the ferry hang in the same way, as polygons of the town beside her made hull; in the upper hall the flags of the line behind the loggia stir a little less than in the open and the line farther in hangs still. Rejected: a skinned figure for each flag, some hundreds of them; the roof of an awning that heaves, whose posts and side hems would have to follow.

#### Where they grow

- Where they grow is a rule on the ground (`land.PLANTS`, `parts/planting.py`): olives on the terraces, pines on the shoulder, cypresses at the church, shrubs at the foot of rock and walls and beside the ways, and a few places by hand where a walker looks. A tree stands on the lowest ground under its foot (`terrain.footing`), in the orchard on the top of its terrace, and none grows on ground steeper than 45° (`land.STEEP`); boulders and the loose stones of the paths keep the same rule (`test_island.py`). No trunk stands in a way, a wall, a terrace wall or over a find, and no crown grows into a line of sight that the first frame or an overlook promises (7.10). The crown of a tree hangs at least 2 m over a way or stays off it and off the wall of its stair (`land.PLANTS` head, beside): with the trunk alone held off, an olive grew through the wall of the steps of the sheds.
- About 50 trees and 60 shrubs (author, 2026-12-23; `test_island.py` holds the counts), from 25 and 4 clumps: most on the olive terraces and the shoulder, since the quay, the streets and the squares are paved and take none.
- On the paving of the market and at the church a plant stands in a holder (`land.PLANTS` tubs, `parts/tubs.py`): clay pots with small cypresses to each side of the arch of the market hall and of the door of the bell tower, planters of boards against blank walls and at the edge over the quay, and one pine in a pit in an empty corner of each square, its crown above the heads. They are eleven and all by hand: a holder belongs to a door, a corner or an edge, which no rule on the ground knows. They are solid, and `test_island.py` keeps them on level paving, off the walls and out of the middle of the ways. Rejected: an olive in the pit of the market, whose crown begins at a walker's head and hid the arch; more of them in the open middle, where people walk and trade.
- The pots of the scenes (the gardens on the roofs) hold small shrubs of the same prototypes. The balls of leaves with boxes for flowers that stood in them are gone.
- Their trunks do not stop the body.

#### Grass

- The grass is tufts of eight tapered blades, about 10,400 of them (`land.GRASS`, `parts/grass.py`; `test_grass.py` and `test_grass.cpp` hold 5000 to 16000). They stand in clumps, high in the middle and lower at the rim, thicker at the foot of rock and walls and along the edges of the green, with calm ground between them; a few tufts carry ears of seed. Rejected: tufts spread evenly, which read as noise near the eye and as a lawn from the terrace above; a cone for each blade in the art, the first grass of the orchard, which read as thorns.
- A blade has the colour and the light of the ground at its root (`SurfaceShade`), and its tip is lighter and a little yellower. So grass and ground are one mass, dry where the ground is dry, and the lift of the tips fades as a blade gets thinner on the picture: from the lighthouse the ground keeps its calm fields. The lift follows the light: the moon, which is blue, gives a third of it and none of the yellow, and in the shade a tip is lifted more, since dark blades before a pale wall read as a comb. Rejected: a green of its own, whose tufts would stand on the ground as stickers.
- Along an earth path the roots go a little over the edge of the green and the blades lean out over it, so grass breaks the drawn line. Nothing grows on paving, stairs, before a door or round a find.
- Nothing grows between the slabs of the market square in any state. Rejected: tufts in its joints in the storm night, a sign that no one sweeps, because the storm is three hours old and not three months.
- Grass bends in the same wind as the trees, and pressed over by a gust it shows its flat side and is a little lighter, so the gust is a band that runs up a slope. Most of a slope is ground without blades, which end at 32 m, so the ground's grass takes the same light (`shaders/ground.hlsli` GrassGust), more of it far from the eye, where no blade is seen to bend; before, a gust was seen on the verges only. On grass a gust runs in streaks some 10 m apart, never evenly (`WindStreaks`), and the blades bend with each: a gust is wider than most meadows and would light a whole one at once, as the edge of a cloud does. Rejected: blades that bend farther, which changes nothing where there are none. Grass lies down round the legs of the walker. It casts no shadow: a texel of the map is wider than a blade.

#### Flowers and climbers

- The flowers and the climbers (`land.FLOWERS`) are made as the crowns are, a core under cards: a bougainvillea on a wall and one that falls over an edge, boxes and pots of geraniums, ivy on a wall and ivy that hangs from a pot. Round patches on the sunny side of the masses are in flower, card and core alike, so a plant is three to five masses of colour. Rejected: a ball for each leaf and each flower, the first flowers of the island, which read as beads and took 48,000 triangles.
- On a wall the normals of the masses turn a third of the way to the open, so a climber takes the light of its wall with a few lumps in it.
- Three kinds join the houses and the rocks to the ground (`land.FLOWERS`): a curtain that falls over the top of a terrace wall; spires, upright spikes of flowers; a carpet that spreads from the foot of a rock. Their flowers are small heads of cards without a core, so the green shows between them. Rejected for them: the round patches of the bougainvillea, which on a low plant near the eye read as cut stones. Rejected too: a tall creeper for the blank walls, tried as round masses, as one closed sheet and as fingers of leaves, because from the squares each read as a shrub standing before the wall; a blank wall has courses, an arch and a window (6.12).
- The spires and the carpets stand in borders along lines drawn by hand (`land.FLOWERS` borders): the rock beside the church square, the foot of the lighthouse, the bank beside the stall stair. The curtains follow a rule (falls): the top of a terrace wall within 5 m of a way, about every second place 2 m apart, never longer than the wall is high. None stands in a way, before a door or at a find. Rejected: a rule for the borders too, because the foot of every rock in flower would make none of them a place.
- The lower mass of every crown is darker and warmer (`shaders/plants.hlsli` LEAF_LOW), and olives and shrubs are a step deeper in colour: at noon they were a pale mint that did not part from the pale stone behind them.
- The colours: the magenta of the bougainvillea stays a step under what 6.2 allows, since it is the strongest colour of the quay; the geraniums are pink, rose or coral, one for a house front. Ivy has no flowers and stands where a wall is bare: over the steps of the market, by the stair of the quay and at the foot of the church.
- They grow where the art has made the pot, the box or the wall for them, clear of doors, windows and signs; the few by hand each stand against a drawn wall, and none comes within 0.15 m of a thing that is read (`test_island.py`).

#### After the storm

- The storm has torn them: after it one card of leaves in ten is gone, and half of the petals show the green under them. The crowns of the trees lose the same leaves.
- In the storm a crown leans down the wind all the time and swings about that lean. A gust bends it 15 degrees farther, presses the half that faces the wind flat, draws the lee half out, and turns leaves of the olives over: their undersides are pale, so a gust is seen as silver that goes through the grove. All of it follows the strength of the wind alone and begins over a half of the storm's, so the calm of the ending stands straight. Rejected: torn leaves on the ground, which would need the height of the ground under each and float on every slope without it. The leaves are darker and those that look up mirror a little of the sky. No model of its own: a broken tree would have to be broken in the calm of the ending too.

#### Near the eye, and cost

- The camera behind the walker backs into crowns, and a leaf there would cover half the picture. So while the camera follows her, 3 m behind, the leaves fade from 2.6 m to 1.4 m, and those between it and her open from her head to her shins; a table or a low wall may still hide her legs. In a set view they fade from 1.8 m to 0.8 m, so a picture keeps the leaves it was composed with. The core and the boughs under them go farther out, or they would stand bare. Once the eye is in a crown all its wood is gone; the trunk of a tree the walker only passes stays. The shadow does not fade.
- For a slow GPU `grass_quality` in the config draws a part of the tufts, wider and nearer to the eye. The trees and the flowers keep to one quality, because they hold the picture together.
- The leaf picture is drawn by a script (`art/plants/leaves.py`) and may be painted over by hand; its colour is a value only, the green comes from the plant.

### 6.14 Things seen from close by

The story stops at a few things and shows them large: the father's note and the supper beside it, the tin box, the log papers of the radio room, the notice at its door, Suzu's bag with her letters, the plaque of the hall's arch.
- Their shapes are made in metres by a script (`art/close/things.py`): turned, drawn along a line, laid; every edge is round as a real one is. `bake.py` writes them into `data/close.dlc`, one mesh for each colour, and the town file names a mesh as it names a cube (`island/parts/pieces.py`, `src/render/ClosePieces.h`). A colour each and no picture, as everything of the town; a thing costs 1 to 26 draws within 30 m of the eye.
- What is written on them can be read, and is the text the game says beside it (`data/text_ja.tsv`), in the words of the one who wrote it. A letter is the font's, thinned to the line of a pen and drawn again as a ribbon (`art/close/writing.py`); each hand has its own size, lean, pressure and unrest: Teru's, Sora's, Suzu's, the clerk's, the brush of the notice, the mason's chisel.
- As one is read, it is shown in the upper 0.71 of the picture, since the words said to it stand under that (`scene/SheetView.h`): the eye and what it looks at go down together. Rejected: the eye tilted down, because a plaque straight ahead then becomes a trapezium; the words moved to the top for these views, because a line has one place in the whole game.
- Rejected: bars in place of words, which say from close by that nothing is written; the font as it is, whose letters are too even for a hand; a texture for each paper, which is sharp at one distance only.
- Paper and the cloth of a table are painted at about 0.7 and not white: under a lamp they reach white, and a white one is burnt out and takes the lamp's colour.

## 7. The map

The ground, the streets, the stairs and the places of the buildings do not move.
There is one world for all moments; the places that the story needs use existing buildings where they can (7.14).

### 7.1 Principles

The island is a place to wander: streets, stairs, roofs and gardens form a net, and the player goes where curiosity leads.

- Many ways up. Almost all are open in all three moments; the one exception is the stall stair, down in the night until the stair thread is done.
- Never lost: the lighthouse above, the harbour below, the bell tower to the west.
- The open sea behind: from the quay and the pier a turn of the head shows the open sea and the sky. The mole is low (its walk 0.6 m over the quay), and its parapet stands in pieces with the sea between them.
- No walk of more than about 30 m without something to see.
- Small enough to build whole: about 133 m by 85 m, rising to 40 m at the lighthouse.

### 7.2 The island and its districts

| District | Height (m) | What is there | Threads |
|---|---|---|---|
| Harbour | 1 to 7 | the quay (the stage of the sea watch), the harbour office (the radio room upstairs) and the aerial pole, the photo studio, the fish shop (the old lock keeper's hut), the net loft, the boat sheds, the stone of the lock (scenery only) | aerial, sea watch, family, favours |
| Market | 8 to 13 | the square and stalls, the market hall (Suzu's bag on its gallery), the stall stair | stair, sea watch |
| Lanes | 13 to 21 | two north lanes, the well court | clues |
| Church | 20 to 25 | the square, the church (the shelter, the board at the door), the bell tower, the cemetery | sea watch, favours |
| Summit | 26 to 40 | the lighthouse, the keeper's cottage (Nagi's home) | the start of the game, the ending, family |
| Shore | 0 to 3 | the north landing | none |

The heights that the body reads (7.4) and the sizes of the things of the threads are not shrunk with the island.

The homes stand round courts (`land.COURTS`), level places where the land makes a shoulder or a hollow. Every home has its door on its court, at the court's height, and a tree stands in each. The houses are gallery houses (6.12); the two houses beside the stall stair belong to the east court, their backs over the market. A knock and the lit windows of a home (3.11) follow from the same plan and from the glass of its art (`tools/map/town/homes_tsv.py`).

| Court | Height (m) | Homes | What it looks at |
|---|---|---|---|
| west, under the lighthouse | 11.5 | Aji, Buri | the harbour, through a gap between the houses |
| east, at the head of the stall stair | 13.2 | Sayo, Ana | the olive slope and the sea |
| on the mule road | 13.8 | Iwa, Masu | the harbour far below |
| north-west, on the lower north lane | 13.6 | Tobi, Hamo | the open sea |
| north-east, on the lower north lane | 13.2 | Shira | the lane and the north landing |

Rejected: rows of houses drawn by chance along the lanes, because their doors led nowhere and no row had a reason to stand where it did. Rejected: courts as squares on a grid, because the land does not make them.

### 7.3 Ways: the net

A way is a street, stair, ramp, path or roof.
The ways are data in `tools/map/island/ways.py`; `python tools/dlmap.py numbers` prints them with their lengths and grades.
A way on the new form follows a line of equal height or goes straight down a stair. Where it needs to, it names the heights it passes (`heights`), with an even grade between two of them, so that ways and courts meet at one height.

| Way (`ways.py`) | State | Planned |
|---|---|---|
| most ways (the quay, the squares, the lanes, the church road, the lighthouse road, the net-loft passage `passage_w`, the keeper's timber stair `keeperstair`, ...) | open in all three moments | |
| the stall stair (`stallstair`) | open at noon and in the evening; down in the night, filled to its vault, until the stair thread is done | |
| the arch lane | the north half (`upperarch_n`) open and a dead end; the south half (`upperarch_s`) closed by a wall with a shut gate (`spec.LANE_GATE`) | open whole in all three moments: the arch lane becomes one way |
| the path of the market ruin (`m_ruin`) | closed (a house across it) | removed |

With the stair down, the west and east steps (`st_west`, `st_east`) and the mule road (`muleroad`) still lead from the market up to the lanes, so nobody is held below in the night: from the foot of the stair to the house it is 95 m by the west steps and about 104 m by the stair.
The head of the net-loft passage is a crossing (`land.COURTS` loft, `spec.WEST_STEPS`, `spec.LANE_SWING`): the fishermen carry nets up from the quay and dry them across the lane, mules drink at the trough before they take the mule road, and the houses of the west court go down here to the boats. Rain runs off the lane down the treads to the quay. Every wall there holds one thing: the two low ones the lane beside the last treads, the high one behind the trough the house `aji`, the one along the steps the court, the one round their turn the hall lane. The outer walls of the steps rise over the treads and are their parapet, so the flight has no cheek of its own there (`alone`): two copings on one line ran into each other. The hall lane's wall goes on to the lane's own parapet, and leaves a gutter before the house across the market path.
Who climbs the passage has the next flight straight ahead, and at its first turn a niche with a candle, lit in the evening; the lane passes between the two flights over flags. Until 2026-12-28 the passage ended before bare rock, the lane left it at a right angle and the west steps began 6 m away behind a pillar, so an open way was taken for a dead end. Three grey models were compared: a second arm of the old steps along the rock, a wider yard before the rock, and the steps carried on in the line of the passage. A judge who had not worked on them chose the third; in the first the way showed only from the top treads, and in the second not at all.
Rejected: the steps doubling back over themselves, because at the turn the upper leg stood in the lower one and left less than half a metre to walk.
The stone stair hung on the wall of the harbour office stands in all three moments and leads to the radio room upstairs.
By day it is locked: a chained gate at its foot and a screen beside it, and the upper door shut. In the storm night the wind has blown the gate and the door open, so the radio room is reached at night and only then.
Rejected: the old way up, pushing the ballast crate under a 4 m platform to climb it, because the way to the radio room should be no puzzle of its own.

### 7.4 Heights that speak

| Top over the ground below | Reads as | Used for |
|---|---|---|
| up to 0.45 m | a step | kerbs, stairs |
| over 0.45 m | a wall: closed going up, a drop going down | garden walls, parapets, crates, house walls, terraces, cliffs |

Goods and furniture are never a step: a crate, a bench, a pew, a bed, a planter or a trough that is drawn 0.45 m high or lower stops the body with a collider 1 m high (`spec.BLOCK`, `parts/blocks.py` stop), measured from the highest ground round it where it stands on a slope. Kerbs, treads, low walls, a heap of stones and what the storm has broken are walked over; `StopTest` asks it of every solid of the island and names those kinds. Rejected: higher drawings, because a seat is 0.45 m high; a flag on the triangle that turns the step off, because the player, the people and the solver of the ways would each have to read it.

A pitched roof of tiles is no floor, whatever its pitch (over 14 degrees; about 40 as a rule, 6.12). A body on it slides down the fall line and over the eave; the keys push it across or down, never up, and the slide is no faster than a body in the air may be, so an eave is left no farther than any other edge. In a trough between a roof and a wall, where nothing leads down, the keys take it along the trough; held still there for a second, it goes back to the last way it stood on, as after a fall into the water. Plaster and paving of the same slope, and flat roofs, are walked.

The kind comes from the material of the solid (`roof`) and is set once, when the town is loaded (`src/scene/TownBake.h` BuildMesh). Rejected: a lower slope limit for everything, since banks and ramps are as steep as the roofs; colliders with steeper roofs than the drawn ones, since the body would stand off the tiles and the camera would stop in the air.

What closes a way is only what the island has on that one day (a shut gate, nets hung across a passage) and the stall stair, down in the night.

### 7.5 The edges

The flat roofs beside the lanes are a second street: the terraces of the corner house and of the house beside the sea stair, level with the lane, and the roofs of the boat sheds, reached by a little stair (`rooflink`).
Two cliff paths lead down; the rest of the cliff is sheer and reads so.

### 7.6 Reveals and overlooks

An overlook is a place to sit and look; there are six, placed where rays over the model see most.
The places and their benches are built; sitting down and the memories are of the full version (8.7).
Sitting down (E), the camera frames the view with `FramedShot`, and Nagi says one memory (of the island, her mother or Sora), one line for each overlook, said and not recorded.
An overlook neither saves (saving happens on the return to the night, 4) nor reveals the map (10.4).
Rejected: a sketch page in the notebook, because it costs 1.5 days.

### 7.7 Rewards of exploring

| Reward | About how many |
|---|---|
| A view (an overlook: sit down, Nagi says one memory, 7.6) | 6 |
| A photo's moment (its spot found and entered) | 10 |
| A clue (8.8 to 8.11; about 5 for each thread, 7 of them photos) | about 20 |
| A small story (Suzu's letters, the chalk drawings in Sora's room, the family photo and the words on its back, Teru's log, the small shoe at the studio's door) | 5 |
| A favour (8.6) | 3 |
| A person's words (the crowd of twelve, a line or two in each moment, changing with the moment and the flags) | about 45 |
| Sora's chalk drawings (in dead ends and corners: a cat, the lighthouse, a camera, Mum, ...; the last near the studio, answering the drawings on her room's wall) | 5 |
| A second way up (the stall stair, after the stair thread; no shorter than the west steps, its worth is the four people) | 1 |

A dead end always gives something: a chalk drawing, a view or a person who speaks.
The chalk drawings outside (`parts/chalk.py`): a cat beside the door of the fish shop, the lighthouse in the lane over the market, a camera on the church's south wall, Mum on the bell tower's north side, and beside the studio a small figure at a red door. Their words are the author's; nothing reads them yet.
The dark places of the old design (caves, crypt, crawl space) are gone.

### 7.8 Landmarks

The lighthouse, the bell tower, the clock of the market hall, the washing lines of the lanes, and the radio aerial, the tallest pole on the quay.

### 7.9 Beyond reach

Only the sky, the open sea and the far mainland with its own lit lighthouse (the mainland is not built yet).
No causeway, road or lane is drawn that is not walked.

### 7.10 Rules of the plan

The plan is data in `tools/map/`; `python tools/dlmap.py check` (`tools/map/island/checks.py`) and the C++ tests hold it.

#### What the plan holds

- Every place is reached from the quay in each of the three moments that can be played, the stall stair in the night excepted.
- Every act is possible from the start, and none makes another thread impossible.
- Every thread has two or more clues in more than one district. A clue carries two tags, its thread and its district (`finds.clues`), and the check counts them for each of the four threads.
- Every join between ways is within a step, and every way within its grade.
- Every height follows 7.4.
- Every loop of the net holds something to see (a view, a clue, a small story, a chalk drawing or a person who speaks); every dead end gives something.
- Every photo spot stands on walkable ground (`tests/test_walk.cpp`) and is reached in the night from the lighthouse gallery (`tests/test_route.cpp`). That it sees what it is meant to show is judged by eye: `data/photos.tsv` names no subject that a ray could be drawn to.
- The first frame and the overlooks see what they promise (rays).
- Every stair is walked by the real body, and the body stands on every way without sliding (`tests/test_walk.cpp`).
- Every prop stands on a floor or hangs on a wall; no solid prop stands on a way.
- Every find stands on what holds it (`finds.settle`): the floor of the house its place is in, else the way it is on, else the drawn ground. A row can name another floor with `on` (a roof, one way where two cross, a floor of `spec.FLOORS`) and a thing on a table with `over`.
- A prop is put on the drawn floor within `spec.FIND_REACH` (0.3 m) of that height, or the build stops. So a ground or a way drawn again takes its finds with it (`test_island.py`). A shrine on a pier of its own keeps that height, and its pier goes down to the lowest ground under its corners (`scenes.shrine`).

#### The audit of sense

- The audit of sense (`python tools/dlmap.py sense`, `island/sense.py`) reads the town file as the game draws it, the art's meshes included, and holds seven rules. A finding of a gated rule fails `python tools/dlmap.py check` (`sense.GATE`); a walk of pictures along every way (`tools/walk.py`) finds what a rule does not see.
- Stands: every drawn piece is carried, through what it touches (0.15 m), down to the ground or the water. Nothing loose of wood, cloth or leaves stands on a roof that the plan does not name as a floor.
- Borne (`island/borne.py`): what is heavy does not reach out over nothing. Stands asks for one touch, and a cottage passed it with its front half in the air over the cliff, for its back lay on the rock. This rule cuts each piece into columns of 0.2 m and measures how far the weight goes sideways to a column with drawn ground or rock under it. A mass may reach out 0.55 m and a ledge 1.3 m. A span of up to 7 m between two feet passes, and so does a corbel, whose underside sinks at least as far as it goes in. No name is excepted. Rejected: the overhang of the outline over the ground, because an arch and a vault would fail it.
- Seen: nothing loose lies wholly inside the walls of a house of the plan, which has no room inside.
- Hangs: a line is held at both ends and clears a head (1.8 m) over a way.
- View: nothing small hangs 1.0 to 2.6 m over a way (`sense.py` view), where it comes between a walking body and the camera behind it: the camera's ray is stopped by colliders, and what is only drawn has none. The rule lists and does not fail yet, for the house lamps of the lanes are lower. Rejected: a collider for every lamp and net, because the camera would jump in at each of them.
- The audit of clashes (`python tools/dlmap.py clash`, `island/clash.py`) asks what sense does not: which plant, cloth or loose thing runs more than 0.12 m into a wall, a rock, a roof or the ground, which is drawn and wholly hidden, and which window has a mass within 0.45 m before it. A point lies in a mass when a line from it leaves more faces than it enters. Rejected: odd and even crossings, because a point inside two walls that run through each other counts as outside. It lists and does not fail the check; what is meant to reach in stands in `clash.MEANT` with its reason.
- Floors: over the floor of a room (`solids/rooms.py`) nothing of the building or of the ground is drawn higher than a flag (0.05 m) and lower than a step (0.4 m); furniture may stand there.
- Steps: the risers of a flight are equal (0.15 to 0.19 m) and its goings within what a foot takes (0.20 to 0.65 m, or a landing). On a curve its treads meet edge to edge and keep 0.15 m at their narrow side; its sides are lines, and it lies in no house.
- The walls beside a flight stand in pieces of 1.2 m that share their corners at every turn, cut at half its angle (`edges.mitred`); so do their solids (`test_island.py`). Rejected: a stone post at each turn, because a flight with a turn every 1.2 m would become a row of posts.
- A thing on a wall asks the drawn triangles where the wall is (`island/drawn.py`: a ray to the first face, the generator's and the baked art's) and sits on the face it finds. A line's end with no wall within reach stands on a post from the floor. What finds neither is not made and fails the check (`spec.HANG`). The festival's lines are data (`spec.FAIR_LINES`, `spec.FAIR`).
- The market square has a few large shapes instead of many small ones, and nothing hangs over it: from its west end the eye goes over the paving in the sun to the house with the red roof at its end. The crown of the pine at the entrance is the dark edge over the picture. The hill at the west end, which was one bare face of rock in full sun and the brightest thing there, stands in two walls with a bed of low green between them (`land.CUT_WALL` placed, `land.PLANTS` beds). Rejected: four lines of pennants, which crossed that house; two sheets of canvas from the hall to the warehouse, because from the tree and from the west they were two slanting strips that nobody could name; one level sheet over the same place, because the wall of the warehouse holds it so low that it hid half of the red roof and of the sky; poles that would hold it higher, which stand before the sea.
- From the pier the sea stair is the one bright way up: its treads are of the pale stone of the quay, the walls beside them of a darker one (`land.STAIR_KIND`, `land.STAIR_WALL` seastair), and no pennants cross it. At the start of the quay the awning of the shop reaches 3.2 m out, held from the wall alone, and gives the picture its dark upper edge and the front its shade. Rejected there: a sheet of canvas on poles, which cut the view of the quay and stood before the stair; the stage's boat in a light colour and dressed with flags, which was judged weaker than the dark hull on the bright water.
- The church square is entered out of shade: the pine in its pit at the mouth of the church road (`land.PLANTS` tubs) is as tall as a tree of a court, so that its crown frames the porch and its shade lies over the first slabs. No pennants hang there (`spec.FAIR_LINES`): their pole stood before the sea, they crossed the rose window, and their shadows lay over the paving like cracks. Rejected: the pine at 1.35 of its size, because its crown left the picture and its trunk stood there as a post.
- From the bench on the upper north lane the way on is the keeper's stair: its timber is bleached (`land.STAIR_KIND` keeperstair), a light slope between the dark bank and the wall in shade. The wall itself stands in two steps with a bed of low green between them, the lower one as high as a chest: as one face of 3 to 4 m it filled half of the picture without a line in it, and by night the torch lit nothing else. The upper step holds the shelf of the father's bench. Rejected: a flowering climber on that wall, because it drew the eye off the stair and its dark strands looked torn from the stone; the harbour side of the mole in pale stone, so that the stage ship would stand out from it, because in shade it turned blue and the dark band behind the ship stayed.
- The road of the lighthouse climbs round a hollow that lay 2 m under it, under the court of the tower: bare rock at the bottom, a parapet before it that hid the turn of the road. It is filled to a bank that rises from the edge of the road (`land.HOLLOWS`, `carve.fill_hollows`), so no parapet is asked for there; a pine and shrubs stand on it, and the lit road lies beside one dark mass.
- The wide doors of the boat store on the west quay are a dark blue (`art/harbour/look.py` STORE_DOORS). In the trim of the house they were the largest strong colour there and stood before the studio and the fish stall.
- Rejected for the mounts: the collider's walls moved onto the art's, because the walk and the route are tuned on them; a table of mount points by hand, because the next change of a facade would break it silently.

#### Stairs and benches

- The treads of a stair are drawn on the ramp that the body walks (`parts/blocks.py flight_treads`, `land.STAIR`). A tread's edge is where the ground along the line crosses a whole number of risers, so every riser is equal and a level stretch comes out as a landing. On a curve the treads are wedges that meet, and a flight is as narrow as its narrowest place within 1.5 m, so its sides are lines. Between two landings the treads lie square to their flight and the landing takes the turn; without one the turn is shared by as few treads as the narrow side allows. Until 2026-12-29 it was averaged over the whole flight: the treads of the cliff stair lay askew to their walls, and the ramp under the feet stood up to 0.37 m over or under them.
- Rejected for the stairs: straight flights with level landings at every turn, because they need new ways and new ground under them (a turn sharper than a right angle has one, `carve.turn_landings`); treads level with their upper edge, because the feet on the ramp would sink half a riser into each.
- The cliff stair is three long flights and a short one, 1.8 m wide, with a landing at each sharp turn as long as its two flights cover each other. On its first line, five sharp turns 2.4 m wide, both flights climbed where they overlapped: the inner edge lay up to 2 m under the flight above, and the treads, laid along the rounded line, twisted into a fan of spikes. Rejected: landings on that line, because the rest of the climb would be steeper than 32 degrees.
- A bench stands only where the ground under its legs and seat is level (`spec.BENCH`). One block is its body, as for the benches and the crates of the quay (`spec.QUAY_THINGS`: the art draws the benches, the generator the rest and every body). The lookouts o3 to o6 lie on slopes, so a shelf of 3.2 by 2 m is made level for each beside its way (`land.LOOKOUT`, `world.lookout_shelves`). Lookout o5 is at the head of the cliff stair: along the cemetery path there is no room without a cut of 3 m, or a house stands before the sea.
- The father's bench has a shelf of its own beside the keeper's stair (`land.STAIR_SEAT`), level with the tread there, and the wall of the stair opens before it. It had been moved off the stair with the height of the tread and hung 1.5 m over the bank; the paper gate now asks of every bench on the ground that all its legs stand within 0.15 m of it.

#### The route solver and the generator

- The route solver walks the geometry with the step and the fall, and fails on any way round an act (`tests/test_route.cpp`). A tiled roof is no floor to it: from one it goes across or down, and it counts no place there as reached (7.4). It floods two states, each on its own: the evening from the quay, and the night from the lighthouse gallery, with the stair down and with the stair standing. Noon is the evening's grid, and the test holds the two equal but for named things. It does not move between states, because a photo is entered only at its spot (3.1).
- The solver's stages are the four threads: each starts on the lighthouse gallery in the night and walks to its clues, its spot and the place of its act.
- Every random draw of the generator is seeded by what it makes (`geo.seeded`): a house by its place, a row of lots by its lane and side, a cell by the cell, a find by its id, a piece by its name. An index in a list, or a generator shared with other things, is never used. So a change of the ground or of one house moves only what it touches (`test_island.py`).
- `dlmap build` compares the island with the one built before it and reports what was added, removed or moved by 1 cm or more, by district (`tools/map/moved.py`; `dlmap moved` for the list).
- Rules of the plan that are not met yet are listed in `checks.py` KNOWN_OPEN, each with the detail it fails with; such a failure is reported and does not fail the check. On 2026-12-26 they are the clues of the four threads (counted in the table of finds alone, while clues that came with the threads are in `data/clues.tsv`), the dead ends `cliffstair_w` and `upperarch_n`, and a second separate route to the lighthouse.

### 7.11 How the island plays

The first frame shows more than one way to go.
Choices come often: many places where three or more ways meet.
Every district is a level with its own view back to the harbour.
The net is made of loops, without corridors.

### 7.12 Districts as floors

A district is a set of floors at several heights, joined by the heights of 7.4.
There is one world: between the moments only the lighting and a small set of props differ (9).
The content is the table of finds, `tools/map/island/finds.py`; its letters, A before the storm and B after it, become a mask of the four prop states in the town file (`MOMENT` in `tools/map/town/__init__.py`, 12.1).

### 7.13 The ground

The ground is made for its look; its triangle count is no goal (84,000 triangles; 61,000 of them cost about 0.2 ms of the GPU).
Every way and place that the plan and the tests hold stays where it is.
The numbers of the ground are data in `tools/map/island/land.py`; `terrain.py` makes the height field from them in three stages: the rock, the terraces, the sea bed.

#### The relief

- The relief is a skeleton of lines placed by hand and exaggerated (`land.py`). One main ridge runs from the west cape over the church headland, the saddle and the summit to the north-east cape; spurs run down to the sea between the districts, and V-shaped gullies between them end in coves.
- Each line of the skeleton has a lift (a ridge) or a cut (a gully) and a width; the lifts are about 6 to 15 m, with a crag on the summit as the island's landmark.
- Rejected: real elevation data, because it fits neither the plan's ways nor so small an island; an eroded or a rounded relief, because both read as one lump at the scale of a model.
- The town lies on smoothed ground. The skeleton fades out 2.5 to 8 m from a way (the tiers 4 to 10 m), so the relief covers about a quarter of the land, and the ridges stop where the town begins.
- Rejected: today's ground kept near every way, because the relief was left on 9% of the land and still read as one lump; the relief leading, because on 62% of the land it gave spikes, embankments and a busy town.
- A way follows the smoothed ground under its line. Hints in `ways.py` hold some ways at the heights they were built and tested on, and the ways drawn on the skeleton (`land.WITH_SKELETON`) at their fixed points.
- The middle of the island, from the mule road to the olive cape and from the market to the north coast, is one drawn form (`land.FORM`, `land.FORM_AT`, `island/form.py`). It is given by lines with heights, drawn by hand: a ridge that carries the lighthouse, spurs, and valleys that run to the harbour and to the north landing, with a gentle foot and a steep head.
- The surface between the lines is a thin plate spline: of all surfaces through the drawn points it is the one that bends least, so no bump stands without a line that asks for it. It is mixed into the old ground over the 3 m inside its edge.
- The courts are cut level into the form and eased into the slope round them, once before the ways are cut and once after, because the shoulder of a stair had lowered the ground before a door.
- Rejected for the middle: the skeleton with one gully for the north lanes and a notch at the saddle, because the smoothed ground between them kept one even slope with no reason for a place to be where it was.
- The crag raises the summit 6 m: the lighthouse's floor is at 40 m, the cottage at 34.8 m. The white shaft goes down into the rock on its own foot, with a walled court before the door. The ground is levelled for the court and for the ground room; past the court it is only cut down. The court behind its wall is laid with flags in rings round the shaft; before the door the earth of the road goes on to the sill, as flags on its slope lay like loose tiles. There is a strip of flowers at the foot of its wall; the keeper's oil and rope stand by the bench (`spec.BEACON` `paved`, `oil`, `rope`; `parts/floors.py`). Half grass and half bare rock, as it was, the bench stood alone on it.
- Where the rock ends behind the outer wall of a building and a way runs under the cliff, piers carry the wall (`parts/underpin.py`, `spec.UNDERPIN`): masonry whose underside rakes back to the rock, with arches between, of the family of the arches under the lighthouse's stair. They stand under the cottage toward the sea and under the west corner of the church. Rejected: the rock brought out to the wall, because it would hang over the road under it as the footing did.
- The church headland is a citadel rock: its square is at 24.6 m, and the rock round it is cut 14 m deep on three sides by coves (`land.COVES`).
- Fewer, larger forms: one broad blur, detail on the rock and a little on the gentle slopes. Away from the ways and the terrace fields the hillside is a few big level tops with steep risers about 5 m apart. The capes' tiers are not walled and read as rock: a built wall of 5 m would read as a fortification.
- The slopes get a swell of smooth noise once the ways are cut and the houses stand (`terrain.detail`, `land.DETAIL`): 0.15 m over 2.5 m and 0.35 m over 5 m, faded out near ways, houses, terraces, areas of art and steep ground, so every way, square and house keeps its height.
- Boulders of 0.25 to 0.65 m lie on the grass at the foot of the rock (`island/parts/boulders.py`, `land.BOULDERS`), within 1.4 m of it, so rock and grass do not meet in a bare line; shapes of the kit of the rocks below, solid. Farther out the slopes stay calm.
- Beside the ways the foot of the rock has a finer grain, because the stairs there are drawn stone by stone: a strip of grass of uneven width comes back between bare earth and rock (`ground.grass_at_foot`, `land.GROUND` foot), and small stones lie in heaps against the rock, in its colour (`boulders.scree`, `land.SCREE`), drawn and not solid.
- A cliff is a rock face of its own (`island/parts/cliffs.py`, `land.CLIFF`): a group of cells steeper than 53 degrees, where the body cannot stand, grown over the ground steeper than 35 degrees round it, that falls 2 m or more. It keeps 0.5 m off a way and 1.4 m off a house, and off the terraces and the sea.
- Ground that a square, a way or a house cut or filled by more than 0.5 m belongs to no terrace any more (`land.TERRACE_CUT`), so what is steep there becomes a face of rock. The market square's cut through the hillside had kept the name of terrace, got no face and was drawn in cells of 0.5 m: a row of spikes over the first climb.
- Where the ground itself stands steeper than 52 degrees beside a way, and neither a wall of a cut nor the rock has room before it, its face is drawn as laid stone and its brim gets a coping (`island/parts/banks.py`, `land.BANKS`); most of these banks lie between two ways of different height that run side by side, for which the rule of the cut walls finds one common edge and no step. The map of the kinds of ground is laid on from above, so a sheer face lies in one line of it, and one texel of grass was drawn down its whole height as a stripe. Only a face that is nearly upright and nearly plane becomes one: on a slope and round a boulder the courses bent with the folds. The harbour, whose walls are placed by hand, is left out (`leave`). Laid stone stands only where it holds something or joins something: a face with no house and no wall of a cut within `held` m is drawn as bare rock without a coping (`banks.walled`). The heights, the ways and the colliders stay. Rejected: the same on the foot of the cliffs, because the courses followed the folds of the rock like paper; a finer map, because a sheer face stays one line at any size of texel.

#### How the rock is drawn

- The height field keeps the cliffs, since the map, the finds and the tests read it; the drawn ground leaves their cells out, and a face fills the hole. Lines of equal height at each bed's foot cut the cells into bands, and each band is triangulated with its lines as edges (a constrained Delaunay triangulation).
- The ground's cells beside a cliff share every vertex with the face, so no T-junction opens (`test_the_ground_has_no_crack`). The faces are colliders of the role rock.
- The rock is one mesh over the steep ground (`island/parts/sculpted.py`, `land.ROCK`), shaped and baked by `python art/rock/make.py`, drawn before the plan's surface, which stays behind it in the rock's colour, so a gap shows rock and never a hole. The mesh is also what stops the body and the camera.
- It breaks along its beds (`art/rock/plan.py`): eight beds of 1.0 to 2.7 m, over and over, all rising the same way by 5 cm a metre. Each bed is followed along its line of height wherever the ground is steep and cut into blocks one to two times as long as it is thick; a block stands out as far as the ways and the houses let it, by chance a little back or aside. The blocks beside the keeper's stair are set by hand (`art/rock/placed.tsv`). Rejected: blocks as sets of planes with sharp edges on a lattice of 0.3 m, painted by the shader alone. A cliff of them read as a stack of boxes, and close by a front was one plane with stripes, however the numbers were set.
- The stone is shaped as a field of distances on a lattice of 5 cm (`art/rock/field.py`): the blocks are joined a little, broken in facets of 2 m, 1 m and, along the edges only, 0.4 m, and worn where the field lies over its own mean, which is where an edge is. Then its mesh is cut into planes (`art/rock/tile.py`): each normal takes the mean of the neighbours that look nearly the same way, so faces grow flat and the turns between them sharp. Rejected: the worn field alone, which looked like clay; more noise on it, which looked like foam.
- The island is shaped in tiles of 12 m, each by itself with 2 m of its neighbours, and noise and chance come from the place, so two tiles agree at the seam. A tile whose ground, ways and blocks have not changed is kept (`tile.key_of`): after a change of one wall only the tiles round it are made again. No piece of rock hangs (`test_no_rock_hangs`).
- Where a cliff stands within half a metre of a way, the rock, which keeps 0.3 m off the way, has no place before it, and the bare ground was seen from a step away as sheets 3 to 10 m wide. There the hill is cut back by up to 1.5 m, also under a house on its brim, and the rock stands in that room (`island/parts/setback.py`, `land.SETBACK`). It is done only over the way and only on a face higher than 6 m; a lower one is a wall of laid stone (above). At the end of a wall of a cut the rock closes up to the wall, and for 1.2 m past it stands behind the plane of its face, or it hides the corner of the wall. Rejected: the same wherever steep ground lies near a way, because it took the low banks that are walls already and more bare ground came out than went; and a cut below the way, because the bank that bears the road went with it.
- Over the head of a walker the rock goes back: from 2.5 m over a way it keeps 0.7 m off it, from 4.5 m 1.1 m (`land.ROCK` clear, higher), so a cliff beside a stair rises in steps with ledges. With one distance at all heights a face stood straight up from the parapet as a blank slab or a black box. Rejected: 1.0 and 1.8 m, because a tenth more of the steep ground came out bare.
- What that room leaves of a block is rock only where a ball of 0.28 m fits in it (`art/rock/field.py` waste, a morphological opening with the ground counted as stone): posts, fins and discs beside a wall go, and so does a piece that hangs on nothing. A patch of cover that lies by itself and stands nowhere 0.25 m over the ground goes too (`shreds`); its torn rim read as spikes, and the shader paints the ground under it. Rejected: the bad blocks taken away one by one, because each new wall made others.
- The fine mesh has some ten million triangles. It is thinned to 46 a square metre within 6 m of a way and 16 beyond, about 260,000 in all, and unfolded into one map of 4096 x 4096 texels in which the rock within 3 m of a way has more than three times as many texels to a metre as the farthest (`art/rock/low.py`). `art/rock/bake.py` reads the lost detail back from the fields into two maps (`data/rock`): the normals, and the paint with the share of the sky that each texel sees.
- The paint holds what a brush would: a wide face stays calm, flat strokes stand where the stone turns, a worn edge is pale and a hollow dark (`paint_at`). It has no light in it; the sun and the lamps are the engine's, as on everything else. Rejected: strokes in drifts over the wide faces and near-black hollows, because beside the calm walls the rock looked as if another hand had painted it. In the shader the paint is a tone round the stone's own colour (`rockface.hlsli` SculptedPaint), the side away from the light a little lighter and warmer. The strokes stay faint: at twice the strength they stood on every sunny face near a way as the same slanting stripes. The steps of the sun are drawn at least `SCULPTED_EDGE` wide on the rock (`shaders/rockface.hlsli`): their width comes from the coarse mesh, their place from the map of normals, and without the least width they ran along its texels as saw teeth.
- The bare rock of the ground itself, where a cliff leaves no room for the mesh, is painted by the shader (`shaders/rockface.hlsli`): the lines of thin beds with the dip of the blocks, upright cracks, both broken off in places, slabs that differ a little in tone, runs of rain and lichen. A crack is a dark line with a pale lip under it. Each bed also leans its own way to the light, and layers of three beds differ in tone, which is what shows in the shade, and the edges at a line look up or down (`Paint` up, side): only the normal changes. Before, a front had one normal and so one light, and no tone laid on it hid that. On the side turned from the sun or the moon the same tones are drawn with wider steps, a little lighter and warmer (`RockShade`): the light there is about a third, and a third of a faint step is none, so in the evening a cliff by the road was one black mass. Rejected: wider steps and leans in the light too, since a leaning bed crossed a hard step of the sun and drew a bright stripe; a lift for the faces that the light grazes, which glowed beside the lit ones. Rejected: a lean for each slab within a bed, which read as panels stuck on; this detail as geometry, because it is what made the rock restless from afar; plain planes, because close by a block was a blank wall.
- Where a way is cut into the hill, a built wall of dry stone holds the bank (`parts/cutwalls.py`, `land.CUT_WALL`): the body of the terrace walls, a few straight faces that lean back a little under a pale cap, 0.75 m past the edge of the way. It stands where the ground rises 1.2 m or more within 1.6 m, at most 4.2 m high; the ground is made level with the way before it and level with its top on a ledge of 1 m behind it, and the rock goes on over that. The banks that this rule does not find have a wall set by hand (`placed`), among them the one that holds the church square over the mule road. Such a line may turn (`by`): under the look-out on the upper north way the wall goes round its corner and up beside the keeper's stair, and the wall further along that way ends in the rock, because an end cut off 4 m high read as unfinished. Shira's house stands over the north cliff, and its foot was bare for 4.6 m on the sea side; a wall round that side holds a shelf that leaves 1.5 m of it, so from the lane the house stands on a terrace. Rejected: the house moved inland, because the lane before its door leaves it 0.4 m. An end that stands free, away from any house, stair or other wall, goes round a corner and on into the bank until the ground is as high as its top, 2.4 m at most (`cutwalls.winged`), as a wing wall does: cut off square, some 20 ends of the island showed their thickness and the bare bank behind. The turn is built and drawn only; the line of the wall, and the ground fitted to it, stay as planned. On the upper north way beside the keeper's stair two walls 5 m apart are made one: the rock between them had no room and stood there as a wedged block with a dark foot.
- The line of such a wall is a line of equal distance from the ways, taken from a blurred field and drawn straight within 0.3 m. Rejected: the courses of dry stone drawn on the triangles of the ground itself. It needed no geometry, but the ground bends from cell to cell, and the wall hung like a printed curtain, also after the banks were made upright; and the plain ground, a sheet ribbed by the grid.
- The hill is cut off the terrace wall of the lighthouse down to the ways that pass under it (`world.bare_drum`), so the tower stands on its round stone base (`lighthouse.terrace`).
- What the thinning of the mesh pushed into a way is laid down or left out, and so is rock before the face of a wall of a cut (`bake.in_the_way`). A piece of less than 4 m2 is left out.
- The rock keeps clear of the ways, the houses, the finds, the benches, the plants put by hand and the round of the lighthouse (`island/parts/clearance.py`), but only of those whose ground lies under it: rock fills the cliff right below a house or a road. Rejected: one distance in plan for every height, because it left the 16 m under the keeper's house as bare ground. A steep bank less than 1.8 m high gets none and stays grass: a few blocks alone read as rubble.
- Shrubs and low flowers grow on the ledges (`planting.ledges`, `land.FLOWERS` ledges). Only ledges within 10 m of a way have plants. Rejected: plants on every cliff, because most stood where no way comes near, and leaving out 115 of 542 plants took 0.2 to 0.5 ms off a frame from the quay and the church (GPU, laptop): each kind and shape is a draw in every cell, and again in the shadow maps.
- Loose boulders on the grass are shapes of a kit (`parts/beds.py`, `land.KIT`): a box that has lost some edges and corners, twelve of them, laid nearly level and along a joint of the rock, so they read as pieces of it.
- Rejected for the rock: rocks of a kit set one by one into a smooth mass, because they stood out of the plain face as loose slabs and were not allowed near the houses, so there the rock was one bare slope; beds pushed out of the face each by itself and baked in Blender, because the market's cliff read as pale stripes with black gaps; vertical joints before the beds, because the cliff became a row of columns; cuts in all directions, because close by the rock looked like crumpled paper.

#### The lighthouse

- No boulder, rock or grass stands in what the lighthouse takes (`beacon.taken`, `beacon.stands`): the tower is no house of the plan, so what is scattered did not know it, and a boulder lay on its floor with a rock of the crag through the wall. The rock of the crag keeps off it as off a way. The stone slab of the gallery ends within the wall and a sill closes the foot of the lantern's glass: the slab showed through the lime inside, and the sky under the glass. Rejected: the tower as a house of the plan, because a house also gets a plinth, a roof and a margin that would move the ways and the finds on the summit.
- The lighthouse has three rooms over one another: a plain ground room behind the door, the keeper's room 14.8 m over it, and the lamp room at 18.4 m (`spec.LIGHT`, `spec.KEEPER`). Between the first two nothing is built, and the climb is a fade: it ends at a shut trap in the keeper's floor, with an iron rail on three sides of it to show that a way comes up there. From the keeper's room an upright ladder of 3.6 m goes through a hatch of 0.8 m, with a rail round it, into the lamp room. The keeper's room holds few large things: the bed, the table, the two windows to the west and the south, the casing that the clock's weight runs down in, and the ladder (9, The rooms). Rejected: the stair that wound round a column up the whole tower, because four turns between two blank walls showed the player nothing.
- From the court a stone stair of 30 steps goes down round the west side of the tower on arches, 5.1 m to a landing with the shut door of the oil store (its wall is 0.95 m high, and its end is free of the tower, so that the camera has room behind her; `spec.BEACON`, `solids/beacon.py`): a place to look at the sea and to take pictures. It is a way of the plan (`beaconstair`) that takes no ground, since it lies up to 16 m over the lighthouse road. Its flight is 92 degrees long, because the slope of a way ends at 32; its outer face is 5.95 m from the axis, because the road passes under it; its piers stand on the crag, whose foot is the wall of the road and the island's own rock, and only in the west, where the road leaves no room, on a body made for them (`beacon.shoulder`); under the walk the shaft is masonry in the stone of the arches a third darker, closed against the lime by a string course that follows the stair (`lighthouse.seam`), because white lime behind the arches read as sky and a brown of another family cut the tower in two.
- The lens stands on an open iron stand 1.2 m high, so that the weight of its clockwork is seen going down 0.85 m through the stand and into the floor (`spec.LAMP`). The crank with its ratchet wheel, the drum, the weight of iron discs and the rope are parts that the game moves by two numbers (`data/clockwork.tsv`, `scene/ClockworkParts.h`), left out of the baked tower. The rope is a row of short pieces in two tones that go in behind the drum, because one stretched cylinder would show its tones growing. Rejected: the lens at its old height of 0.25 m, because the weight had no way to go.
- The outline of the lighthouse follows the masonry towers of the middle of the 19th century, by ratios measured on nine of them. The shaft is one slope that eases upward (`spec.LIGHT` shaft), at its foot at most 0.11 out for 1 up: at 0.14 the sides toward the sun of noon crossed into the next step of the light, and a pale square stood on the foot; at the top it is two thirds as wide as at the foot, narrower than most, because the taper is what makes it slender from the quay. The lantern from its floor to its ball is 0.45 of the shaft, where the towers lie round a quarter and small ones above it: at 0.41 two of three who were asked liked the head with the castle's arches better, since the lantern looked sunk behind its rail. The gallery goes out by a sixth of the width under it. These two are set by the look up from the town, 45 degrees from the mole and 55 from the market: over the edge of the gallery at least half of the height of the glass has to show, since the lit glass is what the island knows its lighthouse by, and of the dome two thirds from the quay and the mole. A line of sight at the angle e touches a dome of the rise h over the radius r where its slope is that of the line, at the share sin(atan(h / (r tan e))) of its rise, so two thirds at 47 degrees ask for half a ball or a little more. The glass is 4.4 m across, 0.78 of the top of the shaft and a little over the widest of the nine (0.76), because the crank, the hatch and three people of the ending need the floor; the top of the shaft is held at 5.7 m by the keeper's room inside it. Rejected, after five outlines were compared in black and in grey from the same places: a deep ring of arches under the gallery, because it is the head of a castle's tower; a lantern half as high as the shaft with a dome that swells out over it, because it read as a helmet and made the shaft short; a low dome of 1.4 m, because from the town it was a green line and the head looked cut off; mouldings alone under the gallery, because from below it was a plain plate; a roof as a cone, because it read as a kiosk; thin iron brackets, because close by the head was a greenhouse.
- The gallery rests on twelve slender stone brackets between a band of stone that closes the head of the shaft and a moulded edge (`spec.LANTERN` cornice and brackets, `beacon.gallery_edge`). The band lies over the windows of the keeper's room; a string course under them parts the plain lime once, since the shaft without it looked empty from the town. The gaps between them are over three times as wide as a bracket, so the shaft is seen to go on up behind them; sixteen thinner ones ran together into a grey rim from the quay.
- The lens is a beehive of ten rings of glass between rings of brass (`spec.LAMP` rings): a smooth belt of three in the middle, the widest, two rings of prisms under it, and five over it that lean in to a third of its width. One table gives the drawn glass, the drum that stops the body and, checked against it, the light in each ring (`town::kLens`). Rejected: a barrel of seven equal bands with a crown of prisms set on it, because the two read as buckets in a stack.
- The head of the lighthouse is read in one order: the great lens first, the frame of the lantern second, the rail last (`beacon.lantern_house`, `beacon.gallery_rail`). The frame is a low wall of stone, eight thin posts and two rings in a dark teal under a gutter, so the glass stands in three rows, the lowest the highest, as panes of that time did; the dome of copper has a rib on each post, a vent, a ball and a rod, and from the gallery its ribbed lining is seen. The rail is pale and slender, eighteen posts with two thin bars, and what stops the body is a closed ring. Rejected: one ring and wide panes, because the empty glass read as a greenhouse; eighteen black bars with three rings behind a rail of forty-eight black bars, because all of them were one tangle in front of the lens; a flat ceiling, because it was the largest shape in the picture from the gallery.
- The panes of the lantern are clear glass that mirrors a little of the sky, more in slanted bands and toward the rim of the ring (`scene::kMatPane`, `town::AddPanes`, `PanePS` in `shaders/atmosphere.hlsli`). They are blended over the picture in the pass of the halos: the ray of sight meets the ring at two roots of one quadratic equation, so the far glass is laid down before the near one with nothing to sort. Rejected: the town's own glass, because it is a dark and whole surface that hides the lens; the shine alone as pale strips of the town, because in the evening and at night they were boards hung in the air.
- The lamp that burns is seen as its lens from near and as a lantern full of light from the town (`town::AddLantern`, `LanternFar`). Near it the belt of the lens is the brightest, the prisms over and under it are weaker and deeper in colour, the panes are clear, and the glow in the air is small. Between 9 m and 30 m from the eye the light goes over into the panes and into a wide glow, because the low wall and the gallery hide the lens from below. Rejected: one cylinder of light as wide as the lantern at every distance, because from the gallery it was a white drum that hid the lens; a glow that hides the sky before it is bright itself (`HALO_COVER` 3), because it left a brown ring; a tenth of the light in the panes near the lamp, because it was a yellow fog over the stars of the ending.

#### Colour and the kinds of ground

- The painted blotches of the stone (`lighting.hlsli` PaintAlbedo) change its value and hardly its hue (`PAINT_HUE`): with a strong lean to warm and cool, the same wall of the upper north way was a warm grey at one end and a cold one at the other.
- The rock and the ground carry no look made by noise: a large surface shows its form and the light on it, and value is not painted on it by a procedure. Rejected after a try: steps of value by height, streaks, a damp foot, a drift of value, shade read from the map of the kinds, dark edges along paths, because at the game's size they read as rings, wobbly lines and the lattice of the noise.
- The colour of the ground is broad flat fields, as the masses of a painted background: one colour for each kind of ground (grass, scrub, rock, terrace wall, sand, paving), changing only slowly with height and district. Rejected: colour noise from cell to cell, because it read as a patchwork that hid the paths.
- The kinds of ground are a control map read by the terrain's shader (`island/ground.py`, `render/GroundMap.h`, `shaders/ground.hlsli` GroundAlbedo). The generator writes the kind of each 0.25 m texel from the ways, the squares, the quay, the terraces, the slope and the height; the shader draws each kind's colour and cuts the edges, so the colour no longer depends on the mesh.
- On bare earth and sand the shader paints what lies there (`shaders/groundmarks.hlsli`): trodden patches in flat tones, small stones in drifts, each with a shade under it, and a damp rim beside the grass. The patches have edges broken by strokes and a flat inside, as those of the plaster. The middle of a way that is no stair is worn a tone lighter, its edge broken too (`land.GROUND` worn, `ground.worn`): the generator marks it in the high bit of the texel's brush. Rejected: a kind of ground of its own, because earth, paving and lane would each need a worn colour and a sound. Every other ground has the patches at half strength, so no wide floor is one flat colour. Rejected: small stones as geometry, because one of 4 cm is under a pixel a few metres off and shimmers; a painted stone goes out by its own size.
- Within 1.5 m of a way only ground that is steep itself is rock (`land.GROUND` verge). By the slope smoothed over metres the gentle foot of a cliff was rock too, and its triangles lay as teeth along the edge of the path.
- The shader reads the four texels round a point and weighs the kinds itself, since a filtered kind number would be a third kind. Rejected: a colour per triangle, because every edge between two kinds became the staircase of the 0.5 m cells.

#### Paving

- The harbour is laid stone by stone, as the stairs are (`parts/quayside.py`, data `spec.QUAYSIDE`): flags in courses along the bend of the quay's face, a coping of worn slabs with iron cramps, the face in blocks that are dark and green under the line of the weed, rings, ladders, fender posts, and steps down to the water. The mole, the planks of the pier, the walked roofs of the sheds and the hand crane are made the same way. What stops a body stays a plain solid (`parts/harbour.py`). Reason: the quay is the largest level floor beside the walker and the first one seen, and without an edge on each stone neither its size nor its direction can be read. Rejected: joints drawn by the shader, which was the first way. They cost no triangles, but the lines stayed flat in a low sun, and the coping, the face and the steps could not be made so.
- The sea gate at the west end of the quay is made the same way (`parts/seagate.py`, numbers in `spec.SEA_GATE` and `spec.GATE_WORK`) and shows how it is raised: a leaf of planks in an iron frame, in guides between two stone piers, and on each pier one axle with two wheels. The leaf hangs from the large wheel, the counterweight from the small one, and Kochi, the harbour master, turns both from a winch at the foot of the quay's pier, beside the hut that was the lock keeper's: the island has no lock keeper any more. It is what small harbours on an open coast have against the swell: open as a rule, and let down before a storm. So its place follows the day (`spec.GATE_RAISED`). At noon the leaf is up and the way to the sea open. From the evening on it is let down by two metres, its foot 2.9 m over the water: the wind has risen, and a boat still out has to come under it with her mast laid down. It hangs so in the night of a bent aerial too, since no warning came and nobody closed the harbour; in the night of a mended one the warning has closed the harbour (8.8) and the leaf is on its sill. The leaf is no higher than the parapet of the mole, so the surge goes over both. From the quay the boats that came home hide the leaf, so a post on the quay's pier says it from afar: three lamps one over the other, red in the night of a mended aerial and dark in every other moment, the sign of a harbour nobody may enter or leave (`spec.GATE_WORK` signal). They are glass that shines and take no lamp of the shader's; their red is their own, since in the warm accent of what shines they read as three more lanterns. The planks are of pale wood, lighter than the piers, or in the evening's shade leaf and stone were one purple. The day ferry and the last one, too long for the basin, lie outside the mole. Rejected: a grille, which was the first leaf, because water runs through it and it read as the gate of a castle; the gate shut as a rule and raised for each boat, because the harbour's mouth was then a wall on a calm day; the leaf down in both nights, because in one of them the boats are still at sea and Kochi has heard nothing. It has no part in the wreck of the boats. The rope of its drum goes over the edge of the cap to the axle and from there across to the other one, so both sides rise as one. The two radii are a lever: the leaf rises 5.6 m, so a fishing boat goes under it with its mast up, while the weight falls 3.6 m and stops over the mole (`tests/test_seagate.py`). The large wheel turns beside the plane of the leaf, and two bow girders stand on either side of it, so nothing is in its way up. The iron that carries is painted green, what turns is black. Before, the girder hung 0.8 m over the piers, the chains ended at their pulleys, the piers were plain blocks of a colder stone than the mole, and the roof of an older mole light stuck out of one of them. Rejected: a boarded loft with a tiled roof over the two piers, because it was the largest roof on the water, took the eye from the church and the lighthouse, and hid the wheels; lattice girders, whose bars crossed those of the wheels and read as a scribble against the sky; wheels of one size, with which the weight would have gone through the mole.
- A pixel shows the share of its footprint that lies in a joint, worked out exactly (a box filter), so a joint finer than a pixel is a fainter line and far paving has its mean tone, without moire from the lighthouse. In the rain a joint holds a full film of water. Rejected: a texture of the paving, one more file and sampler for lines that two divisions give; a joint of at least a pixel, because far lines would close up to a dark field.
- The flags of the quay have four flat tones and a second stone, and over them lie larger shapes: a pale course at the water, a darker one at the houses, mended patches. With one tone the lower third of every picture along the quay was empty.
- The market square, whose slabs are art (`art/market/ground.py`), has a border of long dark grey slabs with a gutter inside it, open where the pale band from the sea stair to the arch of the hall goes through. Without it the floor ran evenly to every wall. Rejected: a brown border, which read as a strip of bare sand. The tones of the slabs are one hue, 0.04 apart; wider apart the noon made them a board of cream and lilac.
- A second exception: the church square (`shaders/squarepaving.hlsli`), which was one bare field 15 m wide and read as sand. Four rings of wedge-shaped slabs lie round a wind rose of eight points, a dark band of two rows of small stones closes them, and one way of lighter slabs between two rows of the band's stones leads from the road over the rose to the door. A slab keeps one of four flat tones, one in eight has sunk and is darker; all of it is a radius and an angle, with the joints of the quay's box filter, and fades to its mean once a pixel holds a slab. The slabs are a pale limestone (`SquareStone`), of the family of the church's walls: the ways' sandy stone read as sand at noon and as mud in the evening's shade (rejected: more violet in the light on level ground, which turned the earth mauve before it helped the stone). Tufts stand in clumps along its rim (`land.GRASS` rim_of) and leave gaps, so the edge is not a drawn circle. Rejected: a path that is only worn lighter, with soft edges, because no picture showed it; the courses of the quay here too, because two places with one pattern read as one place; stains and moss by noise, for the reason above.
- What people left on that square on the day of the festival: under its tree the bench where the garlands are made, two done, the last begun, its loose end on the paving, and a hat that holds the place; the finished ones hang on the ends of the pews in the church (`parts/scenes.py` garland_bench, pew_garlands). It is gone in the storm night. It answers no question of the four threads and nothing on it is read. Rejected: chalk on the slabs, because a chalk drawing is a trace of Sora; folded blankets for the evening, because those belong to the shelter of the night. The long garlands on the walls of the nave (`art/church/nave.py` swag) are a cord with sprigs of leaves and flowers; a round green rope read as a pipe.

#### Edges and paths

- Edges are drawn like a brush: a crisp line along the map's filtered edge, moved by a little noise in world space, about 0.3 m on an earth path, less on paving and least on a stair or the quay. The brush of a texel is the smallest of the kinds near it.
- Paths: sand in the lanes of the town, paving on its squares and the quay; outside the town a way of earth, a little narrower than the way and looser at its edge; stairs of stone.
- Slow variation only: the grass warm low and greyer high, with patches of scrub of about 10 m. Each kind has one colour in each lighting from the palette (`palette.py`), and their values step evenly (scrub, grass, earth, paving), so they part even without colour.

#### Walls and houses

- The dry walls show their stones (role masonry, `shaders/masonry.hlsli`): the terrace walls, the walls and cheeks of the lanes and stairs, the plinths. The wall is cut into rows of about 0.48 m, a row into bays of about 0.95 m; a short bay is one tall stone by chance, any other two courses, and a long course two stones. Every cut leaves two parts that are long enough, so no stone is a splinter. The place along the wall is read on the nearest of four level axes, so the stones run on round a gentle bend and begin anew at a corner. The joint is a deeper, warmer colour of the wall, faint here and there; the brow of a stone is painted lighter and its foot darker, and from far the wall is its mean tone.
- The edges of the stones lean out for the lamps alone (`Surface.relief`). For the sun, whose three tones have hard borders, they made a shining frame round every stone of a wall that stood near such a border.
- The cap of a built wall is of slabs about 0.85 m long, laid a little uneven, their edges broken (`terraces.lay_cap`, `land.TERRACE_WALL`).
- Reason: a wall of one flat colour reads as a box, since nothing on it tells its size. Rejected: a picture laid along the wall, because a polygon of the town file has no place on the wall and the picture would break at each bend; and cells in space that the wall cuts, because a cell cut near its corner is a splinter.
- A terrace's riser is a dry-stone wall on a line of equal height (`island/parts/terraces.py`, `land.TERRACE_WALL`): a face battered 10%, a shaded foot, a pale cap 0.1 m over the upper tread. The body stands on the cap; the riser itself is a wall (7.4). A riser where no wall stands, beside a way that cut it, is a bank of grass, eased over about 2 m (`terraces.ease`): in the wall's grey it was a dark ribbon beside the olive path, and one cell wide it was bare rock at both ends of the wall. The narrow terraces of the steep hillside and the cliffs keep their edge.
- The ground's vertices within 0.75 m of a terrace wall are pulled to its face or its back, so the 0.6 m wall holds the whole step. Where a tread is narrower than about 0.7 m no wall is built, and the step stays a riser of the ground.
- A house of the plan stands on a stone plinth and leaves the ground as it is (`island/parts/houses.py` plinth_line, `land.PLINTH`). The plinth is a face 0.12 m outside the walls, from under the lowest ground near it up to 0.6 m over the floor, and in level courses of 0.6 m over that where the ground beside it is higher, in a stone darker than the paving. Inside the house the hill is cut down to the floor (`world.clear_fronts`): the door stands back in the wall, and the slope lay in the doorway. Rejected: a top that follows the ground, because it cut the wall in a curve.
- A hand-made house has the same plinth, up to its floor. It was missing there, so the plain wall of such a house went down to the ground on the north lanes and the keeper's path.
- A house that is cut into the hill (the row of the quay, the market hall) has a foot of laid stone where the ground beside a wall lies 1.5 m or more over the floor inside (`houses.hill_feet`, `land.PLINTH`). Its top is one straight line for each wall, at least 0.5 m over the ground. A ray on the drawn wall keeps it off doors, arches and windows. Rejected: level courses, as on the plinth, because beside a flight they stood as a row of loose slabs.
- The floor of the market hall is the ground, so its flags are laid on it like those of the courts, squared, in rows, and of a warmer stone (`land.HALL_FLOOR`, `floors.hall_flags`). Rejected: beaten earth, which between inside walls read as a yard with a roof, and the greys of the courts, which beside the warm walls were blue.
- The walls of a fill house stand square to its front (`lots.fill_house`), as its art draws them. Its solid ran along the street and on a bend was turned up to 13 degrees from the drawn walls, so the body stopped up to 0.6 m off them or stood in them.
- Where the ground lies more than 2.5 m under the floor, the house stands on a foot of rock battered 8%, with the plinth on it. The foot is of the masonry of the plinth, a little darker (`houses.foot`). Rejected: large loose stones before a dark core, because beside walls of drawn masonry they looked stuck on; a plain mass of one brown, because it read as a slab pushed under the masonry; bands of two tones, because they read as strata painted on a wall. The check of the plan holds that every plinth goes into the ground all round. None of it is drawn on a way or in the wall beside one (`houses.ways_walled`).
- Rejected for the houses: a cut that eases the ground to the floor round a house, because two thirds of that ring were wedges steeper than 35 degrees, up to 16 m high.
- The ground meets built edges cleanly. Under the quay's coping of 1 m the ground is level, so the cells that fall to the sea lie behind its stone. Where a way passes a house closer than its margin, the strip between is filled to 0.2 m under the way, never nearer than 1.5 m to the eave, and a drop deeper than 3 m is kept for a wall or a foot of its own. Beside a house on a plinth on the drawn form nothing is filled, since that house dug no slot. The points of the ground at a step beside a way are pulled to the way's edge (`carve.way_slide`, `land.WAY_SLIDE`): the grid crosses a slanting way in teeth of half a metre.
- A court has a floor (`land.COURT_FLOORS`, `parts/floors.py`). Its data are the middle lines of its ways, from every way in to every door; one rule lays them (`land.FLAGGED`): flags 0.5 to 0.9 m long, 1.6 m wide in all, a grey little lighter than the sand, each lying as the ground lies, its corners worn round and its top almost level with the earth: paler and higher they looked stuck on. A stone is left out where the ground leaves the level of the court, where most of it lies outside, and where fewer than four lie together. Round the tree lie two courses of wedges, 1.2 m wide, and its pit has a kerb 0.45 m high to sit on. Grass grows only in a strip of 0.4 m at the foot of the houses. Before, a court was one bare field of the colour of the paving, and the worn flags of a road that ran through it broke off as scraps. Rejected: the whole court flagged, because it would read as a square of the town and hide which way leads where.
- The courts and the lanes that run through them (`land.GROUND lanes`) are a kind of their own, `lane`, a calm sand; the squares, the quay and the other ways keep theirs. Its colour is nearly grey in the palette, because the noon multiplies red more than blue and pushes the colour, while red already reaches the shoulder: an ochre sand came out as orange as a roof, and a darker one more orange still. The earth of the ways outside the town keeps its ochre hue at half the share of colour for the same reason: at the full share the noon burnt it to one orange sheet, in which none of the painted marks of 7.13 showed. The road on to the church, the upper north way and the ways at the graves are of the same earth: as paving with no stone on it they met the roads in a hard line across the way. The ground beside the steps of a stair is the same sand. In the storm both keep the colour of a paving (`palette.GROUND_B`).
- A court of the drawn form reaches the edge of a stair cut into it, and the wall beside the stair goes on to its end where the ground stands over the treads (`form.hold_courts`, `edges.banks`). The level cut beside a flight had left a wedge of earth there.
- No slot holds a fallen body. Behind the west house of the quay, two sheds and the market hall the ground is filled to 0.2 m under the bank along the whole back wall, or under a flat roof's edge (`land.BEHIND`, `carve.fill_behind`), with an apron over the seam at the wall, in the stone of the lanes' walls. A gap of at most 1 m between two buildings of the quay row is closed by a shared wall 1.2 m behind the fronts, so the joint stays a line of shadow (`lots.arches`). `test_walk` drops bodies along these places.
- Where the fill behind the west houses of the quay ends, at the corner of the west house and in the gap beside the store, a dry-stone wall with a parapet holds the mule road over the drop of 6 to 7 m (`land.HOLDING_WALLS`).
- Rejected for the slots: the fill of every narrow strip beside a way, because where it filled a part of a slot it was a dam, and the rest a pit without a way out.

#### Flights

- Every stair is laid stone by stone by the generator (`island/parts/flights.py`, the stones in `stonework.py`), in a kind that belongs to its place (`land.FLIGHTS`, `STAIR_KIND`, `STAIR_WALL`): `public` for the wide stairs between the squares (long slabs with a rounded nose, a gutter at the left side), `quay` for the passage under the net loft (worn slabs from house to house, no wall between), `cobble` in the lanes (a kerb of stone, cobbles behind it, a band of bricks on edge down the middle), `rock` on the cliffs, `garden` for the short ones between terraces, `timber` for the keeper's stair, `plain` for the small one to the shed roofs. A slab has its own tone, height and wear: the middle, where people walk, is dished, a few corners are broken, a few slabs are newer. The former look, one pattern of grey strips with a light edge between two walls of smooth blocks for all sixteen, showed neither a stone nor a joint. The joints of the walls beside a stair are 8 to 12 mm wide between edges broken by as much and are filled with a pale mortar: wide and dark, they were the first thing seen of the wall.
- Where two walls of a side meet, in a sharp turn or at a step in their height, one post stands and both end in it (`flights.jointed`); a wall that ends without a post, before a house or over the steps of a bend, has its courses go round its end. Before it each wall went on through the other, and a thin box over the last stones cut through them.
- Beside a wall near such a corner the drawn ground lies no higher than half a metre straight out from the face (`flights.bank_low`, `land.BANK_STRIP`): the bank between the two legs of a sharp turn is as steep as the wall and crossed its face at a slant, so stones stood out of the grass as splinters. At the rim the rule gives the ground's own height, so no seam opens; the ramp stays the collider. Rejected: leaving out each stone that is more than half in the bank, because the next one was cut the same way.
- One list of treads (`flights.laid`) is read by the drawing, the planting of the feet, the cut of the ground and the audit of `sense`: the edges are where the ramp of the way crosses whole risers (`blocks.flight_treads`), then drawn out to the faces of the walls and the houses beside them. On a bend that makes winders: the treads share the length of the wall between them, no two edges nearer there than 0.25 m along it, and square to an edge both ends of the next lie ahead of it (`flights.in_order`), so that no tread crosses the one before it round the end of a wall. Before it a strip of earth lay between the treads and the wall.
- The open side of a step 0.42 m or more over the ground is laid in courses (`flights.laid_up`, `land.STEP_SIDE`), at the same heights on every step, so that they run on from one to the next.
- The body of a wall beside a flight is a plain solid; what is drawn on it is courses of blocks, a coping in slabs that follows the slope, and a post at each end. The courses go with the slope of the coping, in dressed and in rough walls: a player mostly looks along the stair, and there perspective turns level joints into slanting stripes. Rejected for that reason: level courses. Walls that hold a bank, the feet of houses and walls on level ground keep level courses. Where a wall beside a stair comes to a landing of 2 m or more, a post stands at the turn, so that no course bends in the middle of a face; at the shorter landings the courses follow the coping, because two posts within a metre and a half crowd the stair. Where a post would stand before a house or in the flight, the wall ends in its own last stones. The lowest steps go on round the posts, each wider than the one over it.
- The light in the corners is computed for each corner of each stone from a relief of the ground, the treads, the houses and the walls (`stonework.seen`: 28 rays spread by the cosine, up to 1.2 m), and stored as a place on a ramp of greys, as the rock's is. Rejected: stairs modelled and baked as the houses are, because each change of a way's line or of the ground would ask for a new bake and a room in the occlusion map.
- A long flight has a level stretch where its line has metres to spare (the lanes' two stairs, the east stair, the upper turn of the north cliff path). Rejected: a landing halfway up the great stair, because its way climbs in one slope between two fixed ends and a level stretch would make the rest steeper.
- A flight is cut level 0.7 m past its edges, the diagonal of a cell of the grid (`land.WAY_CUT` flight), also over the shoulder of a lane beside it, and no later cut of a house takes that ground. Between a point of the grid on the flight and a lower one beside it the ground is a slope, so the edge of a flight fell by up to 1.5 m under its treads. The steps to the lighthouse leave their two lanes square and run midway between them, because along a lane there is no such room.
- The walls beside a flight go down into the ground wherever a bank falls away beside them (`edges.plan_stairs_walls`); a foot at one depth under the treads hung up to 1 m over the bank west of the stall stair.
- The warehouse lane crosses the sea stair while the stair still climbs. Beside the flight the lane falls to the height of the treads over 1.5 m (`land.CROSSING`, `carve.ease_crossings`). Rejected: a landing as deep as the lane, because the rest of the climb would be steeper than a stair may be (32 degrees).

#### Earth ways and roads

- A lane of the town has a parapet only over a drop of 1 m or more (`edges.parapets`, `land.PARAPET`), and its top slopes with the lane. Before, each 1.5 m of a lane was judged alone, and where the ground rose beside it a box of its own height stood up to 1.7 m before the bank: they met neither each other nor the rock behind and held nothing, so they read as broken walls. Of seven such runs on the island five went, two before the rock on the upper north way, one on the lower, one on the road to the church and one on the closed path of the market.
- The earth ways outside the town have no walls of boxes (`island/parts/edges.py` path_edges, `land.PATH_EDGE`): the uphill side is the ground's own cut. Where the ground falls 1 m or more within 2 m of the edge, a kerb of dry stones lines the way (solid, about a dozen left beside the low walls of the next point); elsewhere a pebble lies by chance beside the way (drawn only, about 40).
- The two roads that lead somewhere, to the lighthouse and up the mule road, show where they go (`land.ROAD_WALL`, `ROAD_FLAGS`; `edges.road_walls`, `road_flags`): where the ground falls 0.5 m or more within 2 m of the edge, a low wall with a pale coping in slabs slopes with the road, so its line is seen from below and from its own bends, and what is left of an old paving lies down its middle in beds with bare earth between them. A bed is one floor broken into cells (a Voronoi diagram), large in the middle and small at the ragged rim; some are cracked in two, some are gone, and the earth banks up to each. Rejected: two even rows of large flags, because each read as a card laid on the earth; stones laid one by one, because they read as tiles strewn on it; one spacing for all the cells, which made a honeycomb. The wall ends in a pier where it ends in the open. Rejected: a paler band in the map of the ground, because it read as a brush stroke; signs, because the town has none.
- Rejected for the paths: the walls of the lanes along them, because they read as a row of slabs with a sawtooth edge.

#### The mesh and the ground of the art

- The mesh follows the ground (`island/ground.py`, `land.MESH`): a restricted quadtree. A square of 2 to 32 cells is kept whole if its two triangles lie within 2 cm of every point of the grid in it (0.3 m on the sea bed deeper than 1 m); no square lies beside one less than half its size; a square beside smaller ones is a fan from its centre, so no crack and no T-junction opens.
- The ground of the whole island is drawn by the generator, also under the hand-made art (only the mound of the cellar is modelled); where a house of the art stands on rock, the rock inside its walls is a collider only. On the market (`spec.ART` ground) the slopes get none of the smooth noise above. Rejected: a copy of the market's ground baked with the art, because it had to equal the plan's to the millimetre and every change of the ground asked for a new bake.
- Under the treads of every flight the drawn ground is cut along their outline and lies 0.28 m under the ramp and the tread, more than a riser, so none of it shows at the foot of a worn step (`island/ground.py` under_flights, `land.STAIR` under), in the town file: a tread is level with the ramp at its middle, so the ramp came through the back half of every tread, most where a flight turns. The ramp stays as a collider, the cut has walls of the same ground, seen where the bank beside a flight is higher than its treads, and a tread shows its side of stone where it is lower. The row of slabs at the head is cut free in the same way; uncut, the sand of a court ran over the stone. The flags before the lowest step lie as the ground falls: level ones hung in the air at a lower corner; where it turns by more than `apron_fall` the row is left out. `test_art` holds it. Rejected: treads level with the ramp's highest point, because the feet would sink half a riser into them.
- The larger rooms that are entered (the upper rooms of the office and of the hall, the nave and the sanctuary, the keeper's room) have a lamp on a chain (`spec.ROOM_LAMPS`, `parts/scenes.py room_lamps`), hung from the drawn ceiling over its place (a ray up, as the mounts of 7.10), 2.7 m over the floor so a head passes. A room with no ceiling there fails the check of props. The renderer lights a pixel from the nearest lamps of the moment (`render/Lights.h`).
- Rejected for the rooms: a lamp on a stand, because it takes the floor of small rooms; a brighter ambient, because the rooms would lose their dark.
- The windows of a room that is entered stand open by day (`art/harbour/kit.py window(ajar=True)`): the two glazed leaves swing into the room, each by its own angle (`AJAR`), and the hole is air, so the room is seen from the street and the street from the room. This needs the wall's hole cut through (the office, the fish shop); an open window is a sign of people. No window uses it at present: those of the quay lost it when they took the look of the plain houses (2026-12-21).
- A key building is told by its light: the church's door and the lighthouse's door each have a pair of lanterns on brackets (`spec.DOOR_LAMPS`), mounted by a ray on the drawn wall beside the door. At dusk the eye is led to the door by the only warm thing near it.

### 7.14 Places the new story needs

| Place | Made from | What it has |
|---|---|---|
| The harbour office, the radio room upstairs | the office (`office`) | a radio set and the log paper on the table of the upper room; the upper door reached by the stair (`parts/radio_room.py`) |
| The aerial pole and the street lamp pole | the quay beside the office | the aerial pole; two places to tie the bunting line (`parts/aerial.py`) |
| The stage of the sea watch | the quay | the stage of the evening, and the broken stage of the storm night (`parts/stage.py`) |
| The photo studio | a house of the quay's row beside the fish shop (the ground is low, and the surge reaches it) | read at a glance from outside (photos in the window, a sign); the darkroom: a red light, a line of drying photos, the old family photo (`art/harbour/studio.py`, `parts/studio.py`) |
| The fish shop and its awning | the lock keeper's hut (`hut`) | an awning on a wooden pole, an iron ring on the wall (`parts/fish_shop.py`); the old man inside is only told of (`data/lost.tsv`) |
| The church | the church, the square before it | the board at the door (the list), candles and a lamp under glass; the pews full in the night. Planned: in the changed evening, the lamps on the square set out for Suzu |
| Nagi's home | the keeper's cottage on the summit (`cottage`) | the bed, the note on the table, the hooks of keys, Sora's chalk drawings (`parts/home.py`) |
| The lighthouse | the lighthouse | the gallery (the start of the game, the ending) with the tin box; the clockwork that is wound; Teru's log in the lamp room (`parts/lighthouse.py`) |
| Suzu's bag | the gallery of the market hall (above the surge line) | a bag with letters never sent (`parts/sea_watch.py`); no room of Suzu's home, no family for her |
| The photo spots | 10 spots | `data/photos.tsv` |

## 8. The four threads

A **thread** is one chain of cause and effect from a result in the night back to a small decision.
Each thread states the picture in the night, the clues (at least two), the act, the first tries that fail, and the result in the night.

### 8.0 The design language

- In one line: a result in the night and where its cause hides; an act at noon or in the evening.
- Four kinds of act: moving one thing (the aerial); persuading, with a photo as evidence and a word from the heart (the sea watch); pushing a heavy thing by a rule (the stair); finding a person and meeting her (the family).
- The threads have one natural link. Once the aerial is mended, the warning alone does not persuade people (the forecast says midnight, and Kochi only has the festival end by nine), so Suzu is still needed.
- The stair and the sea watch are independent of each other. Rejected: a chain between them, because the crowd went uphill while the weather was still fine, people walking under the lintel add no load, and the prop would have no reason to break then.

### 8.6 Small favours

Preparing for the storm.
Favours are done for people in passing at noon and in the evening, with the same table of rules, and their results are seen in the night.
They teach wind and rain first; the stair then uses load.
Each is only a place and a rule, driven by data; they are optional, and the first to go when time is short (8.7).
A favour that saves a name is the question of her notebook between the sea watch and the stair, once she has seen why the name is on the list (`data/aims.tsv` haze, hira). Rejected: only after the three threads, because she then knew where Sora was and went to look after a fish shop.

| Favour | Rule | Photo | Result in the night |
|---|---|---|---|
| The fish shop's awning stands on a wooden pole only: tie it to the old pile toward the water, the side the storm comes from | wind | N5, and an evening photo for the wind | the awning did not smash the window, and the old man inside is safe (one name fewer on the list) |
| The candles at the church door: replace them with a lamp under glass | rain | none | the people in the shelter can see the way in the night (one name fewer on the list) |

On the map each is a thing with a shut state, the result of doing nothing, and an open one (`parts/favours.py`, `parts/fish_shop.py`). Nagi changes it by hand, as a line of `data/ties.tsv` (`scene/Ties.h`).
Untied, the pole of the awning lies through the shop's window and its cloth hangs in rags; tied, it stands with a rope to the post. The ring hangs dark on a pale board with a rim in the awning's blue, so the two are seen to belong together from across the quay, in the shade too. It is in the middle of the 0.8 m between the bench and the steps, where a body stands square to it.

The awning takes two photos, and the second gives knowledge: noon is where the rope can be tied, the evening is where the wind can be seen.

- Two places: a ring on the wall, near and plain to see, on the lee side; and toward the water, to windward, an old pile like those of the pier. The rope goes to either. On the wall it goes slack, and the night has the awning down all the same, with the rope over the stones from the ring; Nagi says only what she sees (`awning_rope_lee` in `data/beats.tsv`). She can go back and tie it anew.
- The wind: a red strip of cloth over the wooden fish, in sight of both places, hangs at noon and is held out toward the hill in the evening, along the bearing of that moment's wind (`fish_shop.wind_cloth_thing`); looked at there, it is noted. Rejected: the cloth on the pile itself, a flag on the right answer. In the night only its hem is left, so the evening is the place to look.
- In the table of the storm the ring has the fact "on the lee side" (`rules.py`). Nothing asks for the evening first: who reasons it out or guesses right is not stopped.
- Rejected: the knot refused until the wind is known, because a try with no result teaches nothing; a photo that shows two hours, because a photo is one moment at one place (3.1).
The candles stand on two blocks before the porch, under the open sky, and two lamps under glass wait in the porch.
Rejected: a third favour, a keg of bait carried from the quay to the roof of the net loft (built and taken out, 2026-12-27): it was the same gesture a third time, untying one thing and putting it elsewhere, it saved nobody on the list, and nothing asked for it. The rule of tide is learned from the lines of old water on the walls, and is used by the sea watch (8.9).

### 8.7 The budget and cuts

The cost, in days of one person, as estimated on 2026-12-17; what was built since is in the sections themselves (the crowd: 6.7):

| Part | Content | Days |
|---|---|---|
| One world, its lightings | the ruined world of twelve years later, the lantern's circle and the old `Ledger` table removed; four lightings and four prop states (6.4, 12.1) | 6 |
| The photo system | the photo data, the viewfinder's overlay, entering, the return to the night, the album | 5 |
| Live photos | the spot and the state of the world; a changed photo marked dirty, one drawn again each frame (12.1) | 2 |
| The logic of the threads | flags, the table of rules, tying and the cart, the states of the night | 4 |
| The talk system | data and conditions 1.5, subtitles and instant-photo portraits 1, photos in the hand 1.5, the two-shot on showing 0.5, tests 0.5 (the lines apart) | 5 |
| Textures and text of the interface | a texture path in `OverlayBatch` 0.5 (the portraits and the photos need it); an open-source font baked into a glyph atlas 1 | 1.5 |
| Characters | 6 VRoid characters imported, idle animations, Sora's walk, the look at the player | 8 |
| Portraits | expressions taken in the game | 0.5 |
| The crowd | 4 models with other colours and hair, fixed poses | 2 |
| Character shading | VRoid's MToon read whole: shade colour and shade texture, the shading shift, matcap, rim light, normal maps and tangents, emission made a lit highlight, the outline width texture, sorting of transparent parts (6.7) | 3 |
| Tights | skin by view, thinning by stretch, skin underneath, sheen, fibre; the mask read by `cook.py` (6.7) | 1.5 |
| Props on bones | the camera and hats on the bones of the hand and the head | 0.5 |
| Spring bones | VRM springs and colliders read, a Verlet simulation on the CPU (6.7) | 2 |
| Expressions | morph targets: blinking, an expression for each line, the mouth while speaking (6.7) | 1.5 |
| The gaze | the eyes look at the player (VRM lookAt) | 0.5 |
| The glowing sea | the water shader: crests and shore foam glowing from inside, the open sea a dark ultramarine (6.6) | 2 |
| The opening | the event sequence, framing shots, time cards, four disasters | 5 |
| The finale and the ending | the darkroom, the lighthouse in the storm, the church by candlelight, the calm, the last photo | 3 |
| The notebook and the map | the list, the album, known facts, the church's board 2; four tabbed pages, fading names, handwriting 0.5; the notice of a new line 0.25; the map folded into the notebook as a festival guide map, the fog and the marker posts removed 0.75; memories at overlooks 0.25 | 3.75 |
| The photo studio | the five steps of `docs/BUILD.md` | 4 |
| Other props | the aerial pole, the radio, the stage, the handcart, the awning, the candles, the letters, the chalk drawings, the tin box | 4 |
| Guidance | the lead on the first return to the night (a line to herself, the notebook turning to the list, a line of a person in the shelter, the light of the radio) 0.5; help when stuck 0.75; Sora's chalk drawings at 5 places 0.25; the gold removed 0 | 1.5 |
| Performance | `perf.ps1` in the four states 0.25; a low-quality switch 0.5 (11) | 0.75 |
| Anti-aliasing | 4×MSAA: the picture and depth multisampled and resolved before post-processing and the water's reflection; alpha-to-coverage for cut-out transparency (hair, lashes, plants) (12.1) | 1.5 |
| Picture technique | screen-space reflections on wet ground 1.5; stylised PBR highlights 1.5; a filmic tone curve and auto exposure 1.25 (12.1) | 4.25 |
| Checks and tests | `checks.py` 0.5; the route solver rewritten 1.5; the other tests moved from the two layers to states 1 (7.10, 12.1) | 3 |
| Art | the table below | 15.5 |
| Sound | a small XAudio2 system 1.5, X3DAudio 0.5, footsteps 0.5, about 35 sounds 1, the data of the sources 0.5, Suzu's song (the score 0.25, singing synthesis with its learning 1) (10.8) | 5.25 |
| Menu, saving, chapters | | 2 |
| Tests and polish | | 5 |
| Replacing the docs | | 2 |
| Cut already | of ten cuts made earlier, the parts that come off the rows above | −4.5 |
| Total | | about 101 (the core about 75.5, the full version about 25.5 more) |

64 days are available: every day from 12-17 to 2-18, with no buffer.
The core is estimated at about 75.5 days, about 11.5 more; no content is cut, and each Sunday's reckoning compares the plan with the real pace (12.2).
Re-estimated row by row, the whole comes to about 101 days, split into the two versions below.

Art takes 15.5 days at most; the core makes 12.25, and half the plants, the hard spots of light and the film grain are in the full version.

| Item | Days |
|---|---|
| The game compared with the target picture (6.10) | 0.5 |
| Buildings (6.12) | 3 |
| Characters kept from being tinted whole by the night, the outline (the shadow's hue from VRoid's data, 6.7) | 0.5 |
| The grading of the night and the evening (6.2, 6.11) | 0.5 |
| Hard spots of light at noon (shadows of leaves and window bars falling on characters) | 0.5 |
| Film grain | 0.25 |
| The sky (the noon sky, clouds by moment, the rings of sunset) | 1.5 |
| The lighting of the clear night (6.4) | 0.5 |
| Plants (6.13) | 5 |
| Height fog, the sea's sparkles and reflections, rim light by moment | 1 |
| The new parts of rules 2 to 6 (colour 0.5, light 0.6, night 0.6, depth of field 0.5) | 2.2 |
| Total | about 15.5 |

There are two versions.
The **core version** is handed in on 18 February; it can still be updated afterwards, and the **full version** replaces it before interviews.
The other chapters describe the full version; what the core leaves out first is listed here.

The core version takes about 75.5 days:

- the base: replacing the docs 2; one world 6; anti-aliasing 1.5; checks and tests 1.5;
- the photos and the threads: the photo system 3.5; the fixed photo pictures 0.5 (two for E2: the aerial bent and straight); the logic of the threads 2.5; talk 3.5 (showing opens the album page); the texture path 0.5 (the bitmap text stays);
- the characters: characters 4 (Nagi, Sora, Teru, Suzu); the VRoid crowd 2 (4 models with other colours and hair, fixed poses); portraits 0.5; character shading 3; tights 1.5; props on bones 0.5; spring bones 2; expressions 1.5; the gaze 0.5;
- the scenes: the glowing sea 2; the opening 4; the finale and the ending 2; the notebook and the map 2.5; the photo studio 2.5 (an existing house refitted: a sign, photos in the window, a small darkroom); other props 3; guidance 1.25;
- the rest: performance 0.25; art 12.25; sound 4.25 (without X3DAudio and footsteps); menu, saving, chapters 2; tests and polish 2.5.

- Two things of the full version were built early: Kochi is a VRoid figure of his own, and the stair thread is played with Gou. So the finale needs all three threads (`scene/Sight.h` kFinaleThreads).
- The core's one favour is tying the awning. It is built: a second line in `data/ties.tsv`, asked for by the same table of the storm as the aerial (`scene/Ties.h` kKept). The candles of the full version are built the same way.

Of the core these are missing (2026-12-25):

- the voices and Suzu's song, and a few sounds of the hands: the rows of `data/sounds.tsv` without a file (10.8);
- the author's words: many lines are drafts, those of the crowd at noon and in the evening too (9); the names on the list but Suzu's and Sora's, the darkroom, the calm and the credits are drafts for the author to correct (5.4);
- the uncoached play (10.6) and the polish after it.

The full version follows after 18 February, in this order, the technical highlights first (about 25.5 days as estimated, less what is built):

1. Picture technique: stylised PBR highlights 1.5, a filmic tone curve and auto exposure 1.25 (12.1). Built: screen-space reflections on wet ground.
2. Built: the smooth glyph atlas; live photos; the fan of photos in the hand.
3. The art made later: hard spots of light at noon 0.5, film grain 0.25. Built: the plants, both halves (6.13).
4. Polish 2.
5. The rest: handwriting, memories at overlooks; the festival guide map 0.5. Built: the footsteps' sounds and the direction of the point sounds (10.8), the chalk drawings at 5 places (7.7), the favours of the barrel and the candles, without the fisherman's line; the two-shot on showing, fading names, the low-quality switch, the photo studio by `docs/BUILD.md`, the walk in the calm, the route solver.

When behind, a reckoning each Sunday moves items to the full version in this order:

1. Tests and polish from 2.5 to 1.
2. Tying the awning, the last favour, 0.5.
3. The studio gets only its front, and the darkroom uses an existing room, 1.
4. Help when stuck keeps only its first level, 0.25.

Art comes first in the schedule, because a good picture keeps the work going, so art is not touched when behind.
If the gap grows further, the full version fills in what the core lacks.

Never cut: the opening, the aerial (teaching), the sea watch, the finale, the passage into a photo, the glowing sea.

### 8.8 The aerial

The teaching thread.

| Part | Content |
|---|---|
| The night | the harbour is empty; a wrecked boat lies sunk by its stern before the quay, where the boats lie in the other night. Fishermen's names are on the list |
| Clues | night: the log paper in the radio room holds only a run of noise (ザー). Night: the bent aerial pole on the quay, wound with torn bunting (as long as she has not untied it in the evening). N2: the bunting tied to the aerial pole. E2: the pole pulled askew by the wind. Kochi in the evening: 「昼すぎからザーザーうるさくてな。天気のせいだろ」 |
| The act | at noon, untie the bunting line from the aerial pole and tie it to the street lamp pole beside it |
| First tries that fail | 1: telling people a storm comes tonight; the sky is clear, and no one believes it (built: Nagi tells Kochi at their first meeting, `storm.noon` and `storm.dusk` in `data/talk.tsv`; rejected: a word to every person, because it lies over what each has to say). 2: untying without tying it elsewhere; festival people find the bunting on the ground and tie it again to the nearest tall pole, which is the aerial. 3: untying in the evening; the aerial is already bent, and untying it brings no signal back |
| Result in the night | all the boats in harbour, the sea gate down on its sill and three red lamps over it (7.13), the fishermen's names gone; the log paper holds a clear warning; "harbour closed" posted at the office's door; the last ferry did not sail; candles burn in the church, and people shelter there |
| What it teaches | entering, changing, coming back to see the result; the fault lies in an earlier moment; people put things back where they were |

As the line comes loose at the pole, the view goes back behind her turned just so far that the next post for it is in the picture (`scene/Ties.h` NextKnot): the lamp stood outside of it, and two readers of two had to guess. Rejected: a mark on the lamp, because the picture says it.
The pole stands on the quay before the office, 9 m high in bands of cream and red, its line tied at the height of a hand; the other end hangs from a ring on the corner house.
In the evening the wind has bent it toward that ring. A mended one stands straight and clean.
In the storm night a bent pole is wound with torn bunting when the line was on it as the night came: never untied, or untied at noon and tied on again by somebody. Untied by her in the evening, tied to the lamp or still in her hands as she leaves, it is not: the pole is bent, with no flags and no end of rope, because what she did in the evening stays done, and the bent pole alone then says that the evening was too late (`scene/Ties.h` FlagsLeft; the bunting is a thing of its own, `aerial flags`).
Nobody ties it on again in the evening: the pole is bent by then, and no one hangs more on it. The line hangs from its ring down the wall of the corner house, its flags with it, and its end lies on the quay (`data/ties.tsv`, the row `loose`; `town::AddFallen`), as often as she comes back to that evening. At noon it is still tied on again, because that is what the thread teaches. Rejected: tied on again in the evening as well, because she then found undone what she had done, and the night, which has no flags, said the opposite. Rejected: the torn flags on every bent pole, because the night then took her act back without a word.
In that night the twelve fishing boats lie in the harbour, four of them called back to the quay in a row, each on two ropes to the bollards (`spec.py` BERTHS); in the night of a bent pole the harbour is empty. Every other state is the same either way.
The row lies 2.4 to 3 m off the stone: nearer, the edge of the quay hides the hulls from who stands on it. Rejected: the row in every moment, because N1 shows where the boats lay at noon.
A return after a try that did not help shows the pole bent, and she says only what it is to her: 「……ほどいたのに。旗が、また」 (untied at noon and left loose), 「……だめだ。まだ、曲がってる」 (whatever she did in the evening) (`data/beats.tsv` `bunting_line_*`). The first has the flags in the picture and the second has none, so what is seen differs as the reasons do, and the notebook notes that the pole was askew by the evening already. The reason is the player's to find. Rejected: the reason said by her, because the player then carried out the next step in place of thinking of it (the author's play test, 28 December 2026). Rejected: silence, because the player then cannot tell a wrong idea from a game that did not notice.
A return that finds the pole straight where it was bent before shows it for about 3 s from the place from which a try in vain shows it bent, so that the two can be laid side by side, and nobody says that it is straight; then the boats in a second view of the same length and those they brought home, one of whom speaks. Rejected: no such view, because the pole can be out of sight where she comes back, and nothing would tell that the act has worked; a view along the quay, because the pole was thin and far in it and two reviewers could not tell whether the try had worked.
What puts the player on the way to the cause is a word that does not fit: Kochi says the noise is the weather, Haya that the sky was still clear as it began.
The wreck is one of those boats, built by the same functions and larger, heeled, with a hole in its planks and its mast snapped, the torn sail turned to the quay (`island/parts/wreck.py`, `spec.py` WRECK). The boats of the stage and of its public, and the hulls these lose to the storm (8.9), are of the same make.
It almost came home: it went down a few metres from the bollards.
Rejected: the beach west of the sea gate, because she never looks that way on her first walk; a reef under the lighthouse, because no sea lies there.
The notice hangs beside the ground floor's door, on the side from which the quay comes.

### 8.9 The sea watch

Suzu's thread.

| Part | Content |
|---|---|
| The night | the stage on the quay is smashed, with only a few posts left. The list has the most names here, Suzu's among them |
| Clues | night: the marks of past storms' water on the harbour wall (tide). Night: Suzu's bag on the gallery of the market hall, with letters to Nagi never sent (Nagi has hardly written since she left); Suzu changed into her stage dress there and meant to give Nagi the letters after singing. N3: Suzu practising. N6: the sea seen from the church square too. E1: Suzu in her stage dress |
| The act | talk to Suzu at noon. 1: show E1, the stage dress she made in secret and has shown no one: 「……なんで知ってるの？」 2: only after reading the letters can Nagi say what is in her heart: 「スズがいなくなるのは、もう嫌だ」 Suzu does not give in: 「……いなくなったのは、ナギのほうでしょ」, and she will sing where the sea is seen (the fact `suzu_sea`). 3: show N6, the square before the church, on whose back Sora wrote that the sea is seen from here too; Suzu: 「……今年は、教会の前で歌う」. The player puts it together: the quay is no place to stand (the wave of the opening, the marks over a head), and what Suzu wants is to be had higher up. Rejected: 「今夜、岸壁で歌わないで」 said by Nagi and an answer at once (built, 27 to 28 December 2026), because the cause and the cure were then in her mouth and Suzu had no will of her own. Which photo to show is said by Suzu herself as she practises: nobody has seen the dress. Where she sings, the people go |
| First tries that fail | 1: a storm tonight, without evidence; she laughs at such a clear sky. 2: the warning, once the aerial is mended; she says the forecast says midnight and they will be done singing before nine. 3: the dress, without knowing of the letters; she believes, and only says uneasily that she will think about it |
| Result in the night | no one on the quay; everyone in the church. The song that the wave broke off in the opening is heard at the return; Suzu is seen before those she sang to once the player comes into the church (10.1). Rejected (2026-12-27): the picture of the church alone, because the largest rescue, of the one person who was met, said nothing |
| Nagi's growth | for the first time in the game Nagi says what is in her heart. There are no choices, and the line appears only once she knows |

Rejected: Suzu telling in the evening that she has something to give Nagi, because the letters are then announced and no longer found.
The marks of old water are on the corner house's pier beside the way along the quay (`island/parts/sea_watch.py`, `spec.py` WATER_LINES): four lines, the highest over a head, each with the sign of a water level and a date that no longer reads. They stand there in every state and are read in the storm night.
The bag stands on a form of the hall, in sight from its door, her school clothes folded beside it (SUZU_BAG).
The stage floats before the quay, west of the pier: two workboats side by side, a floor of planks 1.42 m over the water on the inner one, and behind it the old lug sail of the outer one, which the lamps behind it make the one large light of the harbour (`island/parts/stage.py`, `spec.py` STAGE). A gangway leads onto it, so the place before the singer is reached on foot; the public has the quay, and two small boats that nobody needs to reach. While she sings the festival's drum stands before its player's seat (`spec.py` STAGE `drum`), its near skin turned up to him; the seats of the guitar and the accordion are empty. The lanterns on the boats of the public shine with the sail, their paper a little dimmer than the stage's, and one lamp between the two boats lights the faces for all of them.

- The two boats and those of the public are built by the functions of the fishing boats (6.5), larger, with thicker timbers and twice the strakes (`stage.big_hull`, `fleet.py` LOST). Rejected: planks laid over a closed hull, which gave the outside but left the inside an empty tub, and that is what the picture of the song looks down into.
- The sail has three looks (`scene/SceneData.h` Sail): half hoisted and unlit while the stage is made ready (18:00, and 19:40 in the opening), up and lit with the public before it (20:30), lowered on its yard at noon and on the evening on which Suzu sings at the church.
- The cloth is sewn of eleven widths with bands and patches (`spec.py` SAIL_CLOTH): what the lamp shows through it is the light of the place times what the cloth lets through there (`weave`), so a seam is a dark line only where light comes. Its seams have cells of their own, since a line drawn by the colour of whole cells is a row of steps.
- Its light is none of the island's: `Models::SetSailLight`, a share of its own beside `SetLightsOut`. As the island goes dark the sail burns on, low and warm, so that the glowing sea stays the brightest thing; the surge puts it out. The brightest place of the cloth lies behind the singer for who comes from the pier.
- The water mirrors the lit cloth as one broad light (`shaders/water.hlsli` SailImage). The mirror ray of a pixel meets the plane of the cloth, the place there is held inside the lit rectangle, and that point is mirrored as a lamp is: the representative point of an area light. The image lies where a mirror would have it, as wide as the cloth, and breaks into the strokes of 6.6, close in its middle and thin at its rim. The rectangle comes from the plan as three named places (`stage.lit_place`). Rejected: a lamp with a wider glass, whose image is round and has no edge where the cloth ends; the reflection found on the screen alone (SeaTownImage), because the cloth is no brighter there than a wall and most of it lies behind the boat.
- From the hoisting of the sail to the wave eleven people of the town, each with a face of their own, are there for the song (`data/opening.tsv`), and no figure more (author, 2026-12-27). Those whom the wave finds by the water are the names of the quay on the list of the lost (`data/lost.tsv`): Hamo, Isa and Iwa in the public's boats, Nishi at the drum behind her, Sayo with Ayu, Tobi and Shira on the quay; Meba, the small child of Shira, is not seen (6.7). Ana, Rei and Tai, who are lost on the stair, stand behind them while the sail is seen whole (the group `leaving`) and are gone once the camera, which glides to her, is past them; as the stair falls they are on it. On the quay Ayu is beside Sayo, who is of her house, Tobi alone before the others, with the sight from the camera to the boats and to the singer free. Rejected: 33 still figures more, on the quay and in the boats, because the list of the lost has 20 names and the wave would have taken twice as many in sight, because none of them had a face, and because those who are saved later were not found among them; twelve chosen by the picture alone, because Rei and Tai sat in a boat as the wave came and were lost on the stair a moment later.
- Three sit in the public's boats (the group `afloat`), on the seats nearest the camera while she sings: Hamo and Isa side by side in the near boat, Iwa alone in the far one, bent ahead, who forgets to move (the loop `boat` of their motion files). Nishi strikes the festival's drum before him (the loop `drum`, 84 beats a minute); he is a group of his own, `player`, since she is on the stage from the start and he comes with the sail. A person moves who is within 25 m of Nagi or of the camera of a picture (`scene/CastList.h` Lives); by her alone, who is on the hill then, the whole song was a still picture. The boats stay still until the wave.
- The four and she see the surge before it is there (`props afloat=brace`, `stage=brace` and `player=brace` in `data/beats.tsv`, the loop `brace` of their motion files): from 0.6 s after it began, within 0.6 s of one another, Hamo and Isa look round and take the rail, Iwa starts up and grips the seat; at 0.9 s she looks round, at 1.5 s the song is off, and Nishi stops a stroke later. A player on the hill has to read in one look that they are all in the boats and that the wave is coming, so the picture stays with them until it has the stage. What is gone afterwards is taken away under the black between the two pictures. Rejected: the picture of the empty quay during the whole surge, because nothing in it says who was on the water.
- Three more have loops of their own for this evening (`data/motion/crowd_e.toml`, `crowd_k.toml`, `crowd_f.toml`): Hamo and Isa side by side on one thwart, and Nishi at the drum (84 beats a minute, eight a round, the strokes in turn). As the surge comes the two look round, the body leans, and only then the outer hand comes down on the rail of her own side, the palm on its top and the fingers over its edge; Both keep the back long and the face to the wave; Hamo, on the side of the sea, stays upright and Isa bends low to her own rail, so from the camera of the song their outlines stay apart. Rejected: both heads down over the rail, which read as weeping there. Nishi leaves a stroke unfinished, looks round over the shoulder and shrinks from the wave, the sticks before his breast. The places of the hands are solved from the hull's section and from the skin of the drum. Rejected: a stroke drawn back along the way the skin faces, which is the shortest way and reads as poking.
- With the island's lights the night itself sinks: at the number 1 the sky, its light, the moon's and the sea's own colour keep `out_dim` of theirs (`[light.clear]`), at 0 the clear night is as it was. The glow of the sea is left out of it.
- The storm night has what is left of it, whatever was changed: the outer boat against the mole with the torn sail hanging from its mast, the inner one sunk by the stern, one of the public's boats thrown on the quay, still full of the wave up to her low rail, a tub and a broken oar in it (`spec.py` STAGE_STORM). The view over the boats that came home stays free of it.
- The looks are two bits in the mask of a polygon, read as those of the two nights are (8.8), and the squares of the town follow them. Rejected: a prop state for each look, since a state is a whole island with its solids, and only the cloth and the public change.
- Rejected: a stage that depends on the flag `sea_watch`, because the town file would need a third storm night, and the sea takes the stage whether anyone stood on it or not.

### 8.10 The stair

| Part | Content |
|---|---|
| The night | the stall stair has collapsed, the rubble up to its vault, a broken timber prop beside it. One of the two ways from the market up the hill is gone, and four people with it: Gou, who held the prop to the last, and the three who fled up |
| Clues | night: the broken prop. Night: the arch of the market hall stands on stone pillars and has not fallen (the rule in plain view). N4: the lintel's crack and the prop. Gou at noon: 「ひびが入っててな。祭りが終わるまでは木でもたせる」. Gou's handcart on the stair's landing, with a block of stone on it |
| The act | at noon or in the evening, push the handcart with the block under the lintel |
| First try that fails | propping it with a crate of apples: in the night the crate is crushed, apples roll everywhere, and the stair fell anyway (load: timber breaks). Nagi says what she sees as she comes to it, from 6 m before the foot of the stair on: 「……りんごの箱まで」. That timber breaks is seen in the crate; the arch of the hall, which stood through the same storm, is the question of her notebook |
| How it is seen | while she holds the cart the view is from beside her (as at a knot, 3.7); as it slides into its place the view goes down to the cart and her hands for 1.3 s, with the top of the stack over its upper edge, and the mason lays his last stone there unseen (`scene/Things.h` Closing); then it goes back behind her, where the stone, the beam and its crack are in one picture; the keys go on by the view beneath it. Rejected: the stone sliding in in sight, because a block taller than his chest came down with no hand on it; the mason's back before it, because the stone lies over his head; a black; the camera itself turned aside, because the thing goes where the keys point and would leave its line |
| Result in the night | the stair stands, and the four people who were at it are alive; it is said once she sees it (10.1), as is Gou in the church (before, the picture was of an empty stair); as a way it saves nothing (5.1) |

The portal and what is pushed are `island/parts/lintel.py`, their sizes `spec.py` STALL, CART, SLIDE and CRUSHED.
The cart waits on the landing with three stones, clearly lower than the lintel, so that only the timber is seen to hold it. Under the lintel the mason sets one more stone and a plate, which close the stack to it: a single block left two metres of air over it, and nothing showed why the stair would stand.
A cart that was not used lies on its side before the fill in the storm night, thrown over by the fall of the portal beside it: a wheel is off, two stones lie by the bed and the third has rolled toward the square (`THROWN`). It fell toward the house, so the way to the stub of the prop stays free.
What fell is made stone by stone (`art/close/slide.py`, numbers in `spec.SLIDE`): blocks of the walls, treads, rubble and gravel, the lintel in its two halves, the prop in two with splintered ends. The halves of the lintel come down while the heap is still low and the last stones lie round them, so both have a bed under them. A stone is a convex body cut by planes, first its dressed faces, then the planes of its breaks, which are lighter than the weathered skin. The heap is laid on a map of heights: a stone is let down in many turns and places, stays only where its middle lies over the ground between the points it touches, and the lowest and closest of these places is taken, so no large stone is in another and none hangs. Broken stones half sunk in the dirt fill what is left between them (`bedded`). The shade of a stone is the share of the sky a face sees past the other stones; the faces are then put into 15 colours for each side, a draw each. What stops a body is the plain box as before. Rejected: about forty plain blocks in place by hand, the first way, which stood in one another and read as cartons; a simulation of falling bodies, one more tool for a heap that is made once; blocks laid as flat as they go, which gave a dry stone wall.
Rejected: the cart gone, because its stone is the clue that something heavy stood there (`handcart_stone`).
The lintel is one dressed stone on jambs of dressed blocks. Its ends lie on the jambs, and in the night of the fallen stair they still do: the lintel broke at its crack and at the edges of the opening, and took the corner of each jamb with it (`slide.seat`, `spec.SLIDE` seat), so what is left above shows where the stones in the heap came from. The two upper courses of a jamb are therefore no part of the mesh of every state: before the storm they are with the lintel, in the night looks of the thing's boxes. One break runs through the courses and the stone behind them, as all are cut by the same planes. Rejected: a break laid over whole jambs, because a corner that is gone cannot be added. The crack of the lintel is an open gap through the front of the stone, 7 cm wide at the top and 2 cm at the foot, with a dark ground and chipped edges, and it goes on along the underside (`lintel.lintel_look`). Rejected: a dark line on the face, because it read as a drawing on raw concrete.
The lintel and the prop are a mesh of the states before the storm. The fallen stair (two meshes of `data/close.dlc`, 6.14) and the lintel that was held are looks of the thing's boxes, as the town file has no mask for the night of a mended stair.
Rejected: such a mask, a new state in every reader of the town file for one portal.
What the mason set, his last stone and the plate, is new stone, a step paler than the old (`CART` new); nothing of the mended stair glows (10.5). The stub of the prop is there to read only while the stair is down.
Rejected: a warm glow on what the day changed, because it is a marker, and the stones read as gold.
Rejected: a lamp of the hall that burns once the stair stands, because at night there are no street lamps (10.2).
The cart, the crate and the fill stand on the drawn paving, 0.11 m over the ground that carries the body.
The square reaches the end wall of the west house (`land.py` LEVEL stall_front): the bank of rock that lay between them buried the store's door, and its lantern hung in front of the rock. The quay is carried on to the door of the lock keeper's hut in the same way (hut_front), where the foot of the hill lay on its step.
The bank on the right of the stair is grass (`land.py` GROUND banks): single steep cells of it were drawn as beds of rock, dark plates with spikes.

### 8.11 The family

The finale.

| Part | Content |
|---|---|
| The night | the lighthouse is dark. Teru's log in the lamp room: 「ソラを探しに降りた」. Sora is the last line of the list |
| Clues | night: an empty place on the hook of keys at home; the studio's spare key went missing long ago (Sora took it and kept it). Night: chalk drawings on the wall of Sora's room, of Mum and of the studio. Several photo backs speak of Mum. Teru, searching the lower town at night: 「嵐の前に、写真館も見た。鍵がかかってた」, and the spare key is not on its hook at home, so whoever only hears of the locked door has somewhere to look. E4: the studio's door, ママのへや、ひみつ |
| The act | in the evening, walk to the studio's door, knock, and call her sister's name (5.2) |
| When it can be done | at noon Nagi stops whenever she comes near Sora (3.15); once the other three threads are done, the studio's door in the evening |
| Result in the night | there is no night: the miracle ends, and the ending follows |
| Restraint | the studio in the night: the door forced open by the sea, mud and water inside, a small shoe outside the door. Nothing more is shown |

The two clues at home are in the cottage on the summit (`island/parts/home.py`, `spec.py` HOME).
The hooks are on a board beside the door: the hook of the largest bunch, the studio's, is empty in every state, as the key went missing long ago, and the pale shape of the bunch is left on the board. It is read in the storm night.
The drawing is on the wall over the bed, in coloured chalk, without writing: Mum with her camera, a small one at her hand, the studio with a sign in the shape of a camera. It is there in every state, as a wall does not change with the story, and is read in the storm night alone.
Teru's note to Sora (5.1, beat 4) lies on the table from the festival night on.
Rejected: a bare hook with no trace, because one empty hook of five reads as a spare one.
In the evening E3, shown to Teru, has him take a lamp along when he goes to look for Sora. In the night it stands beside him on the market square, the one warm light of the lower town (`town::AddGroundLamp`). Why: every photo that is entered should change something that can be seen, and E3 alone changed nothing; it also leads to the one who knows that the studio is locked. He is asked for the sake of the dark and nothing is said of a storm. Rejected: the lighthouse wound in the evening so that it burns through the night, because that is the last act of the ending (5.4).
He greets her once in the night and once more by day, whichever came first: a day meeting that kept silent because she had met him in the other night was too cold for a father. In the finale Sora says that she had kept the key and fell asleep over the photos, and that the words on the back are their mother's hand; Nagi says only that the sea comes into this room at night.
Teru's log is the words of the table and nothing after them: what became of Sora is left unsaid (9).
Rejected: a trail of chalk marks through the lanes to the cellar of the bell stair, with a map of a hideout and a child's lantern: it tells of a child found there, and Sora is in the studio.

## 9. Environmental storytelling

Three layers of time: noon (the festival at its busiest, happiness that does not know), evening (the wind rising, people getting ready to watch the sea, unease) and night (what the storm left).
No destroyed version of the map is made; the night tells what happened in four layers.

| Layer | How | Estimate (days) |
|---|---|---|
| The traces of the water | the night's shading: walls and ground below the surge level darker and wet, with a film of mud. The water line is one height parameter, so the whole lower town reads as flooded at once | 1 |
| The festival blown apart | noon's bunting, stalls, lanterns and crates change place and pose in the night: overturned, caught elsewhere, scattered (the wind rule); existing models | 1 |
| Four disasters | the smashed stage on the quay, the collapsed stall stair, the dark lighthouse, the wrecked boat before the quay (8.8) | 1 |
| People and lights | most windows dark; the church lit, with people inside; Teru searching the lower town | in 3.11 |

The four disasters and the people are built. Of the first two rows only single things are: the mud at the studio (5.2), the torn bunting of a bent aerial (8.8), the fish shop's awning and the candles (8.6). The stalls of the quay and its barrels too: in the storm night each stall lies thrown against its house, its trays in a line where the water left them (`stalls.thrown`). Rejected: the noon's stalls left standing in the night, because dry fish lay on ice beside a boat thrown ashore. A line of mud over the lower town, and the festival's lanterns and crates thrown about, are not.

Each person is a line through the three moments.

| Person | Noon | Evening | Night |
|---|---|---|---|
| Sora | has just taken a photo and walks away (cannot be talked to) | locked in the studio | absent |
| Teru | at the market: 「ナギ？　……帰ってたのか」, then 「……飯は、食ったか」 | below the lighthouse, having just lit it | searching the lower town for Sora |
| Suzu | practising on the gallery of the market hall | on the stage on the quay, in her stage dress; before the church once the sea watch is done | on the list (in the church once the sea watch is done) |
| Kochi | at the desk of the harbour office | outside the office's ground floor door, near the leaning aerial pole (the stair to the radio is locked by day) | at the radio upstairs (once the aerial is done) or in the church |
| Gou | at the stair, pushing in the prop | at the stair | on the list, or in the church once the stair is done |
| The crowd (twelve) | four of them: the market, the crossing of the ways and the quay, a line each | ten before the stage and two by the sea, a line each; eight before the church once Suzu sings there | four in the church once the sea watch is done; before it Haya alone |

The small stories are listed in 7.7.
Left unsaid: why the camera can cross; what became of Sora on the original night, which is only hinted at.

### The rooms

A room is entered for a few seconds, so it says one thing. Four lines are written for each before anything is made: who lives or works there, what the eye meets first from the door, what has just been done, what the room does not hold. The thing met first stands in the light, a window or a lamp, and is the strongest contrast of the picture when its colours are taken away; the wall beside the way out stays calm, so the way out is found without a search. The last pass only takes away. The people are told by what is one too many or one too few.

| Room | Who | Met first | Just done | Not there |
|---|---|---|---|---|
| The cottage | a father who is up in the tower, and his small daughter | the supper table under the window, with its lamp | soup for two, untouched; the note leans on it | the elder: the third chair is pushed in, two of the four pegs are bare |
| The tower's ground room | the keeper, who mends his lamps here | the ladder up, and the work bench beside it | a hand lamp lies in pieces beside a lit one; the board of the watches is pegged as far as the last one; his oilskins are wet, his boots under them | the middle of the floor is free |
| The keeper's room | a man who sleeps beside his work | the table at the west window; going round, the bed | the logbook lies open beside two cups, the smaller one a child's; a book lies on the blanket | one chair: he eats at the cottage |
| The office, below | the clerk of the harbour | the desk under its lamp, the chart of the harbour on the wall behind | the ledger of the day is open; the flags of the signals are folded, one being mended hangs over the table | the back wall holds the chart and one press |
| The office, above | who listens to the sea | the table with the radio | the chart of the day lies under its rule, the chair is pushed back | nothing stands on the wall behind the radio, and the radio is cream, since the door beside it is teal |
| The lock keeper's hut | an old man alone at his work | the supper on the table under the lamp | he got up from it; the kettle is on; the crank of the sea gate is back on its peg | no second bed: the second chair is a guest's |
| The passage of the market | the clerk of the market | the shut blue door at its end, the counter with the scales beside it | the ledger lies open, three apples are being weighed; on the board of the stalls across from it the numbers of the let ones hang, three pegs are bare | no stock: the stalls are on the square |
| The upper hall | the committee of the fair | the table under the lit lanterns at the west end | supper among the accounts; the second line of bunting is half hung, its end lies on the table | the lanterns of the other half are still dark |
| The nave | the town | the niche of stars over the altar, up the runner | the garlands of the fair hang on the walls and the pews | no picture on a wall |
| The tower's foot | the ringer | the rope of the bell with its striped grip, in the light of the well | his coat hangs on its peg, his strokes are on the wall | nothing else stands on the floor |
| The darkroom | the mother who developed her photos here | the photo of the family | a print still lies in its bath | no window |

Rejected: more things for more life, because in the first rooms every wall was filled with equal weight and nothing was looked at; one plan for all rooms, because a wall of cupboards then says the same of a father and of a clerk.

## 10. Guidance

No markers.
The player always knows what the game asks and where to look; the island leads first, and help comes only when the player asks for it.

### 10.1 Layers of goal

| The player asks | The game answers |
|---|---|
| Where does this end? | the list, with Sora on its last line; the dark lighthouse in the night, seen from everywhere |
| What happened here? | a result in the night with no cause in sight |
| What am I doing? | a question of Nagi's, the first line of the notebook (`data/aims.tsv`) |
| Where next? | the photos and their backs; the known facts; the open questions |
| Where can I go? | light (10.2) |
| Stuck | what Nagi cannot let go of, in the notebook (10.9) |

- The aim: the first line of the notebook is what Nagi is about, as a question of hers (「船は、なぜ戻れなかったんだろう」). It is never said aloud, and it names neither the next step nor the answer. It follows from the day (`scene/Aims.h`) and from the player: of the open threads it is the one whose clue was found last (`Clues::Followed`), as the three threads are free in their order (4) and an aim that spoke of the boats to somebody who had just read Suzu's letters read as the game's wish against the player's. What a deed at noon changes in it stands there in the night, with the names and the view of the result. At the studio in the evening, before the three threads are done, she says once that it is not yet time: without a word the right door would seem a wrong one. Rejected: the fixed order of the table; a choice of the aim in the notebook, because a list of tasks is what the player then follows. Rejected: the aim said as it changes and a hint said after a minute, with the photo or the place shown beside it (built, and removed on 28 December 2026): of her 58 lines in a play-through 19 were ahead of what the player had seen, and the author, playing, did as she said and felt he was only finishing tasks.
- What she says: after the player has seen, and only what it is to her. The cause lies between the words of two others that do not fit together. Who has been saved brings the next loss: the fisherman heard the song break off that Suzu had practised in the hall at noon, so whoever does not know where to look for her has heard the place, Gou counted the steps on the stair and missed the small ones, Suzu keeps a seat in the first row for Sora. Long ways stay silent.
- The questions: Nagi keeps what is still open among the known facts, and strikes a question through as it is answered (`data/questions.tsv`). What was found out about a thread that is done goes down to the answered questions, in fainter pencil: six lines about boats that had come home stood over the one about Suzu, and a first reader went on with the boats. The first line of the list and of the clues is in larger letters over a stroke of pencil, since in the letters of the title it was read as a caption. Rejected: red, which on the list rings who came home.
- The result: on the return after a thread or a favour the names it saved stand on a strip of paper at the top under the words that they came home, and a pencil rings them one by one, with its sound (`render/SavedNames.h`, `data/beats.tsv` `*_saved`). What changed is seen first and then said: names, sounds and lamps come at once and wait for no picture, but each picture of a result, with its line, waits until she stands where it can be seen (`scene/InSight.h`: at most twice the distance it was framed from, and never less than 10 m, nothing solid on the line). Her view turns to it, and the words begin once it is there. The pictures come in the order she meets them; one that she turned away from is not turned to again and is said when she looks there herself; those not met are left out as she leaves the night. No clue, aim or rescue hangs on them, and the two tries in vain are noted at the return. The rows of a part begin with `seen` in `data/beats.tsv`, and a part may have no line. `tests/test_seen.cpp` holds each to a place where it is seen. Rejected: all of it told in a row at the return, because the words spoke of things on the other side of the island. Whoever a deed saved is seen among the living, for three seconds or more: after the boats the four stand on the quay, and one of them speaks; after the stair the three stand behind ゴウ in the church, ヒラ is before his shop and ハゼ under the porch of the church. Rejected: the changed thing alone with the names, because nobody understood whom it had saved (three reviews of the whole game). The corner tells what was found and never a question of the notebook: a question read out unasked thinks in the player's place (`render/Book.h`).
- On the way: some ways are walked again and again. At the end of the upper north lane, at the bend of the road to the lighthouse, over the market and on the mended stair something is said as she comes past, once in a game, and it differs before and after a rescue: the harbour without a boat, later with all twelve, in the very view that showed its lights in the opening (`data/passing.tsv`, `scene/Passing.h`). The mother's picture and the bench are spoken of only once the boats are back, so the first night is quiet. At noon she remembers the father's bench by the timber stair, where her feet did not reach the ground; in the storm night she finds it on the lane, blown down; once the sea watch is back, Tobi is heard there counting the seconds after the thunder. Rejected: a word at every view, because she would then talk all the way and the few that matter would be lost.
- Rejected: a mark in the world or at the screen's edge, because the player then follows the mark and no longer looks at the town. Rejected: a counter of the saved, because names weigh more than a number.

### 10.2 Light leads

The eye goes first to the brightest, warmest thing.
At noon, bunting hangs along the way to somewhere.
In the evening, lanterns line the way to the stage on the quay; once Suzu sings at the church instead, they are to lead to the church square (7.14; not built yet).
A lantern stands where the evening has something to say or a way turns, and nowhere else: on the prop under the cracked lintel, hung there by the mason (8.10), on the boards where Suzu tries her songs, at the head of the net-loft passage and at the head of the sea stair (`spec.STREETSIDE`, `STREET_LANTERN`, `STAGE` practice). The light falls on the thing and says nothing of it. Rejected: a lamp at the store door beside the stair, which drew the eye past the prop.
On the quay the studio has the one red door (`spec.QUAY_LOOK`): the stores beside it, whose gates are three times as large, were as red.
At night there are no street lamps; the only lights are the church's windows, the glow of the radio dial in the upper window of the harbour office (10.6), which also falls on the wall, the stair and the wet stones under it, so that who comes out of the lane from the church has one warm place to go to, what the torch lights, and lightning (only its thunder is built, as a sound). What Nagi has done may add one of its own: the lantern under the eaves, the father's lamp (8.11).
A lit window means that something was saved (10.7).

### 10.4 The map and the notebook

One page of map, with no fast travel and no minimap.
A photo's spot is marked only after the player has entered the photo there once: finding it is the puzzle, and the mark is for coming back.
The map is a page of the notebook (4), drawn as a printed guide map of the festival with Nagi's pencil marks: the photo spots entered, and the player's own marks (`MapMarkers`, six shapes).
The names of the places the lines speak of are printed on it (`data/mapnames.tsv`), on their place or, where a photo, the arrow or a weightier name has it, under or over it; one with no room shows only when the map is zoomed.
The window shows the land with 5 m of sea round it (`LandOf`, `render/MapView.h`) and is as wide as the page allows. Rejected: a square window over the whole plan, because the plan goes on over the sea and the island was a third of the page.
An entered spot is a little instant photo with its hour. Rejected: a pencil ring, because a fresh reader took the rings for places to go to.
What can be changed on the island (the knots, the cart, the awning) is not on the map. Rejected: a small red mark on each, because a fresh reader took them for goals or for a fault, and whoever understood them was told where to act before having looked; a legend, because a map drawn by somebody who lives here explains nothing.
The buttons beside it are slips of paper with the cap of the key that does the same. Rejected: buttons and a second row for their keys, because the page then said everything twice.
No fog: she grew up here and knows the whole island from the start.
No marker posts in the world.
The vector drawing, zoom and pan stay.

### 10.5 Marks of use

No gold.
Few things can be changed (the bunting's knot, the cart, the crate of apples, the awning's rope, the candles, the lantern at the lighthouse door), and each looks like itself; coming near and facing one shows the prompt for E on a paper tag beside it (10.6).
Rejected: the gold kept, because in the picture of a photo from 1980 it stands out and looks unnatural.
Rejected: an outline that glows on approach, because with so few things it is not needed.

### 10.6 The first minute

The key prompts (`Prompts`) are shown only when the act is possible. A scene that has stopped her and waits for E shows its key too: without it the picture stands still and the game seems to hang (a play test of 2026-12-29, at Suzu's call in beat 2). One for a thing, a person, a door or a way is a paper tag beside it in the picture (`render/PromptTag.h`): its name, the key as its cap and the verb, with a pencil line to the point it is for, or to the nearest part of the thing that no wall or pillar hides. The tag stands on the side away from the middle and never over the column where she is seen from behind; it comes in 0.12 s, and the cap is filled while the key is down. Rejected: a row at the bottom of the screen for all of them, because of two things close together it was not seen which one E takes, and the eye had to leave the thing. A key that is for no one place (the camera, the notebook, walking) is a strip of notebook paper at the bottom centre, in the margin under her feet, which is also the one under the subtitle. Rejected: a tenth of the height above the edge, because the row covered her legs.
The right button, the mouse, the left button, holding Tab and Q are each explained once, the first time they are needed; after that only the prompt for E remains, in context (「E ほどく」), and a faint offer of M until the map has been opened once.
Holding Tab shows a ring of progress.
The whole game can be played with a controller (`src/core/Gamepad.h`): the left stick walks, pushed lightly at her slow pace, the right one turns the view, A is E, Y the notebook, the left trigger the camera, the right one the shutter, B held the way back. Its buttons are turned into the keys they stand for, so no rule of play knows of it. Rejected: a second set of questions beside the keyboard's, because every new action would have to be written twice. The prompts name the buttons of what was touched last. On the map a mark is set where she stands, since there is no pointer.
Beat 9 of the opening prompts the right button to raise the camera, then the mouse for as long as the photo shows beside the view, and the left button once it lies on it. Off the spot the keys that walk are prompted before the mouse. The first photo was put before her and the second has to be found, so near the spots of the aerial the raise and the lining up are prompted once more until a second photo is entered (`ScenePlay::Teaching`); before, nothing after the lighthouse said that the camera can be raised here. Rejected: nothing said between the two, because the photo already looks nearly right, the shutter does not work, and the first act of the game stands still.
Beat 10 is the first picture that can be played: the lighthouse gallery at noon, with Sora's back far off.
The teaching photo teaches entering a photo, the fading when Sora is seen, "don't tell Sora", and holding Tab to return to the night.

The first photo has a result of its own.
At noon a lantern without panes stands on a stone in the open beside the lighthouse door, and E hangs it under the hood over the door (`parts/favours.py` lantern_thing, `door_lantern` in `data/ties.tsv`).
She does it with her own hands (`src/scene/LanternWork.h`): she steps up to the stone and takes the lantern, carries it past the door to the hook on the other side, turns to the wall and hangs it; the change, its sound and the save come as the ring lies on the hook.
The hook is as high as she reaches, 1.55 m over her feet, so it is on an iron arm of half a metre from the wall, under the end of the hood, and it hangs beside the door: nobody walks into it (`spec.DOOR_LANTERN`).
The lantern swings a little behind her hand, about 5 degrees in the turns, and once more as it is left on the hook (`src/scene/Swing.h`, a damped pendulum of 1.1 s).
Stopped on the way, by a fall or by the way back, the lantern is on its stone again.
Rejected: the stone and the hook on one side of the door, because the way between them was one step and the carrying was not seen; the hook over the door, because she would throw the lantern up or stand on something.
In the night it stood there dark, soaked by the rain; now it burns under the hood and lights the first metres of the way down.
It is the rule of rain (3.14) in one minute, a few steps from where the photo leads, before anybody's fate hangs on a rule; no name on the list goes with it.
The return that finds it burning shows it once, with a line (`lantern_saved` in `data/beats.tsv`), and before the light in the church: her own change is the rule of the game. She hangs it to see whether it burns until the night, and as it does she says 「……ついてる」 and no more: the picture has the rule. Rejected: the rule in her words, because the first thing the player finds out was then told; the church first, because it drew the eye away from the lamp.
After that line, on the way down, the church's light is shown.
Whether it burns is asked of the table of rules like the favours (8.6), and its light is a moving lamp (`town::DoorLantern`), because the lamps of the town file do not change.
Once hung it cannot be taken down.
Rejected: a way back, because a second press of E would undo the first result of the game; two places to carry it between, because the first act is then two; a lamp under glass, because it burns in the open too and the place would teach nothing.

The first return to the night:

1. In the dark town only the church is lit, and nobody says anything. From the gallery it is in sight at once; from the lighthouse's door it comes in sight on the steps that go down round it, where every way to the town passes. The view turns to it as soon as she can see it (`first_return`), so the first lead of the game needs no luck.
2. At the board at the church door, under the porch beside the door with its face to the square, a lantern on it, on the first reading, Nagi copies the names into her notebook; the notebook turns to the list by itself, and Q is prompted. As it is shut she says 「スズまで……」 and remembers the evening (5.1).
3. Haya (ハヤ), the student of the crossing, sits in the shelter; Nagi calls him by name, and he says 「船が、戻らないんだ。港の無線も、夕方にはもう、雑音ばっかりで……」, which becomes a known fact. Rejected: a stranger without a name, because the first voice of the night then belonged to nobody the player had met at noon.
4. The glow of the radio dial shows in the upper window of the harbour office, and the noise leaks into the street (10.8); light and sound lead the player to the log paper. The window faces the sea and is not seen on the way from the church, so the look down on the broken boats goes on to it: the one lit window of the quay, with the bent pole and the stair before it. The noise is heard before the end of the net loft lane. The way passes the bent aerial and the torn bunting (8.8).

Rejected: Teru meeting her on the lighthouse road and sending her to the church, because he would need a place and a talk of his own on the first return (a quarter day more), while the church's light and the line in the shelter already lead.
Rejected: light alone, because an interviewer might get lost here.
Uncoached play stays the test: whether a new player finds the way alone.

### 10.7 The language of the world

| Sign | Meaning |
|---|---|
| a result in the night with no cause in sight | something was done or left undone at noon or in the evening |
| propped by timber, or propped by stone | breaks, or stands |
| marks of the water on a wall, the mud line of the night | the surge reaches here |
| a lamp under the eaves or under glass | rain does not put it out |
| a lit window at night | someone is there; something was saved |
| the words on a photo's back | what Sora was thinking and where she went |
| Sora's chalk drawings | Sora was here (7.7) |

### 10.8 Sound

The engine's part is built (`src/sound`, [Architecture](ARCHITECTURE.md)): XAudio2, the buses, the WAV reader, the moments' crossfade and point sources by distance, and it runs in the game; a sound with no WAV yet is silent there, or a test tone with `[sound] test_tones`. The voices, Suzu's song, the cart, a keg taken up or put down, and the clockwork have none yet.

| Kind | Content |
|---|---|
| Ambience (one loop for each moment, cross-faded on a change of moment) | noon: voices, gulls, swell; evening: wind, rattling bunting, swell, voices on the quay; night: rain on stone and wood, wind, far thunder, breaking waves |
| Point sources (3D) | what the town left standing: gulls over the drying fish, the pot that simmers and the paper windmills of the evening market; the radio in the harbour office (in the evening the repeated warning and noise; at night noise or the clear warning, by the aerial's flag, 10.6), festival music from the square's loudspeaker (noon) and from one on the quay (the opening's festival night), Suzu's song, voices in the church at night, the sea at the quay, the opening bell (rung once at noon, heard over the island) |
| One-shots | the shutter, stepping into a photo, holding Tab back to the night, the chime and the bell when the viewfinder lines up (3.1), the notebook's pages and pencil (4), the photos in the hand and showing one (3.11), untying and tying, the cart, the four disasters (the surge, the stair's fall, the lighthouse going dark, the boat's horn and crash), thunder |
| Footsteps | a loafer with a thick sole and a low heel, walked and run, on stone, wood, grass, a trodden path, sand; in the rain on wet stone, wet boards and mud |

- The system: XAudio2, WAV loading, one-shots and loops, three submixes (ambience, effects, voices and music); a point source grows quieter with the distance (`sound/Mix.h` DistanceGain).
- Direction and distance: a point source is louder in the ear on its side, at the same power everywhere, and loses its highs far off and behind (`BearingOf`, `EarsOf`, `PointCutoff`). Left and right are those of the view, because the player turns the view to look for a sound; the distance is Nagi's, so the camera's boom changes nothing. The sea's side is the mean of the ways to the points of the coast, each by its power, since the nearest point jumps. Rejected: X3DAudio, which hides these few sums; Doppler, since nothing here moves fast; walls that dull a sound, not made yet.
- What leads comes first: while a point sound of the music's bus is heard (the radio, a song) the ambience goes down by up to 5 dB (`RoomGain`). The night's rain comes in sheets with drips from the eaves in front of it; as an even hiss it was heard as noise and covered the radio on the mule road. The sources are data (`data/sources.tsv`: the thing of the map or of `data/left.tsv`, the two radii, the flag condition), kept out of the code.
- The sounds: 27 are computed by the project's own code (`tools/sound`): noise with a drawn spectrum, struck bodies, many small grains and the echo of a place, with every number in `sounds.toml`. A loop is made of parts that repeat by themselves, so it has no seam. `make.py --check` measures the loudness, the peaks, the spectrum and the seam. The files stay out of git, since the same numbers make the same bytes ([Build](BUILD.md)). They are a first version, not yet judged by ear. Rejected: libraries for all of them, because their loudness, length and place differ from file to file and each has terms of its own; a sound is recorded where the computed one is heard as false. No sound effects made by generative models.
- The footsteps, the night's rain and the sea at the quay and on the rocks are cut from recordings (`data/recorded`, in git; `third_party/recordings/SOURCE.txt`; 2026-12-29). Rejected: the computed ones, whose steps and drops were heard as false beside the recordings in play. `tools/sound/cut.py` finds the footfalls by their weight, takes the 8 most alike of them, lowers the hiss, closes the loops and brings each file to its loudness. Made and not recorded: every run, out of its walk; the wet boards, out of dry boards and the splash of wet stone; the dry grass, out of wet grass with its highs lowered. The eight steps differ in loudness as they were recorded, by 3 LU at most; all at one level, a walk is even like a machine.
- Cut from recordings too, each heard beside the computed one first (2026-12-29): the shutter, the pencil, the ferry's and the boat's horn, the fall of the stair, the boat on the rocks; and the knock, which had no sound. No recording of a stone stair was found: a wooden house falls, and the computed fall of the blocks lies under it. Rejected there: the recording alone, which is all wood.
- Voices cannot be computed well: the crowd of noon and evening, the spoken warning on the radio and the church at night wait for recordings, from free libraries whose terms allow their use in a game or by the author's own; those that ask for credit go into the credits.
- The sea at the shore is heard from the nearest quay wall and the nearest rock, because a coast is a line and a point with a radius would be silent a few steps along it. Under a roof the ambience is 6 dB lower and loses its highs.
- A footstep sounds when a foot comes down in the pose shown (`render/Footfalls.h`), on what the town draws under her (`sound/Steps.h` Floors): the map of the ground tells the terrain alone, which goes on as sand under the slabs of the quay and as grass under those of the market. Which material sounds as which ground is data (`data/soles.tsv`), and one without a row fails a test. The bell, the gulls, the ferry's horn and the thunder play by themselves, by the seconds in `data/sounds.tsv`.
- The music is only music inside the picture: the festival music from the square's loudspeaker at noon, and Suzu's song; the ending is Suzu's song and the sea. No score plays behind the game; the quiet of the night is the mood itself. Rejected: free background music, because it sounds like stock music.
- Suzu's song: the melody is an old seaside song of the Taishō era whose copyright has expired, so nothing is composed, and an island of 1980 would sing it.
- Until it is sung, `song_quay` stands in for it in the opening: a hummed tune made for the file (`tools/sound/sounds.toml`), so that nobody takes it for the old song with its notes wrong. It is a point sound beside the stage with a name of its own, as a sound with a row in `data/sources.tsv` is silent far from its place, which the church is.
- Nishi's drum under the song is a sound of its own (`song_drum`), begun in the same frame, at the place where he stands, and low: it carries the beat and does not cover the voice. As he looks round at the surge his stick stops in the air and the drum is silent, while she sings on for about a second: the gap is the first warning. Rejected: the drum mixed into the song's file, because the song will be replaced by a sung one and could not go on without it.
- Not made yet: the song is to be sung, for now, by singing synthesis with a neural voice bank: melody and words are first written as a score (MusicXML), imported into the synthesiser, then pitch and vibrato are tuned. The credits may name the synthesiser and the voice bank.

### 10.9 Help when stuck

Help points only to something to read; it never names an act.

- At the top of the notebook's page of known facts there is always one line that Nagi cannot let go of. It points to the next place to read: the first unread clue of the thread whose clue was found last, and before any clue the first of the table.
- It has two levels. At first it is vague (「港のほうで、何か聞こえた気がする」); after 90 seconds without progress (`[help] exact_seconds`), the longest that a player should stand without an idea, it names the exact place (「港務所の二階、無線室をまだ見ていない」), a pencil circle marks the place on the map, and the slip shows once in the corner, for 10 s. Progress returns it to the first level. The minutes count from the moment the names are in the notebook: before it the player is on the way to the church, and the exact line led away from it.
- Whoever goes on from a save finds the question of the hour as the first line of the notebook (10.1). It is not said.
- The data: one place and two lines for each clue, about 20 places and 40 lines, edited by the author.
- The code: `scene/Help.h` chooses the clue from the `Day` alone and keeps its own timer of no progress, so it can be tested without a town.
- Rejected: reusing the target and the timer of `Guidance`, which were tied to the town file and to where the body stands; and a key H that makes Nagi say it, because help belongs in the notebook, read only when wanted.

## 11. Limits

| Item | Value |
|---|---|
| Required horizontal gap | none |
| Closed gap | wider than a run off its higher edge carries, plus 0.5 m (heights: 7.4) |
| Switch | never needed in the air; entering a photo only at its spot, the return to the night anywhere (3.1) |
| A miss costs | a stair back or a wet step |
| Slopes | streets 24 degrees, ramps 27, stairs 32 |

The body's numbers are in `config/default.ini`; how far a run off an edge carries is measured by `tests/test_player.cpp` and held by `tests/reach.h`.

Performance, on the author's computer (a laptop with an RTX 5060, plugged in) at 1920×1080 in high quality: while the game is being made, a steady 60 frames a second, at most 16.7 ms a frame, in play and in the step into a photo. The closing phase optimises everything together, towards 6 ms of GPU time a frame in play and 9 ms in the second of stepping into a photo, which gives about 60 fps on a mid-range desktop card.
`tools/perf.ps1` measures a few fixed views at 1920×1080 in each of the four lightings and in the step into a photo, and says each time within the budget or over it.
A low-quality switch (`[render] quality = low`, `render/QualitySettings.h`) serves weak computers: half of the pixels, enlarged as they are graded, MSAA down to 2× or off, half of the grass, no town mirrored in the wet ground, whose film keeps the sky, no drops of rain on the figures and no depth of field. The interface is drawn at the window's own size. Rejected: half the width and half the height, because a quarter of the pixels blurs the faces. On the laptop at 1920×1080 the mean of the 20 views in play falls from 4.5 to 3.1 ms (2026-12-27).
Measured on 2026-12-27 with all the people in their places and the stairs laid stone by stone, on the commit "the shadow map draws a polygon once": all 25 views are within the closing phase's numbers, each by the least of three runs: 20 in play (4.2 ms in the mean, the dearest the church in the storm with 5.9) and 5 in the step into a photo (4.4 to 8.5 ms, the church the dearest). The quay after the surge of the opening, which the tool does not visit, takes 5.8 ms. The church in the storm has 0.1 ms left, so a new thing in that view has to be measured with it. How the time was won is told in `docs/ARCHITECTURE.md` (Squares of the batch, The switch, the people's pictures, the springs).
Another program on the laptop can double a view's time: the GPU and the processor share one limit of power, and a second game that draws at the same moment puts its own work into the longest pass, the town (1.8 ms read as 3.9). So a view is judged by the least of a few runs, a pass that doubles alone is measured again, and two programs are compared by running them in turn.
The people take 0.2 to 1.3 ms of a frame. A measurement counts only with the cooked people in `build/skin` and `build/cast`: without them the game draws placeholders and the frame is shorter by what the people take.
Measured and not done:

- A coarser model for people far off. The twelve of the audience cost 0.3 ms in one flat colour, so their triangles have little to save; the light of their pixels was the cost, and a figure now asks only the lamps that reach it.
- Other marks on the ground. Left out altogether they save less than 0.05 ms.
- Two rays in place of three for each pixel of the wet ground. It saves 0.2 ms at the church in the storm, but the image of a railing grows fainter and that in a puddle breaks up. The three rays are 0.7 ms of that view, more than the whole sea in it.
- The town's light at the church, 1.8 ms: each part of it was left out by itself (the shadow, the contact shadow, the paint, the film, the lamps, the shafts, the kinds of ground), and none gives more than 0.2 ms.
- The stones of the stairs that nobody can see, 40,000 of 322,000 triangles, found by rays from each. Without them no view changed by more than the noise and 6 MB were saved, so the map tool does not look for them.

Known and left: the audience of the opening is 214 draws and 1.2 ms of the processor's time. The processor is not over its share, so the draws are not joined.

## 12. Order of work

Each step is judged on a picture or checked on paper before its code.

### 12.1 What to build and what to delete

The world and the rendering:

- One world, four **prop states**: noon, evening, the festival night (only the opening's 19:30 to 20:30) and the night after the storm (the night explored, the opening's storm, the ending).
- The ground and the buildings merge into one static base batch. Props carry a mask of four bits, and each state merges into one more small batch. Things that change with the day (the aerial, the cart, the fallen stair, the favours) are drawn one by one (`scene/Things.h`). The stage, the propped lintel and the boats are polygons with the masks of their states (ARCHITECTURE, One island). Each frame draws the base and the current state's batch.
- The mask is in the town file. Collision follows it: one mesh for the base, plus the props of the current state.
- Rejected: a whole batch for each state, because the houses would be stored four times, about 500 MB of video memory.
- Lighting: one `LightingSet` struct, four sets (6.4). Every value is in `config/default.ini` under `[light.noon]`, `[light.evening]`, `[light.night]` and `[light.clear]`, reloaded live with F5 and tuned by eye.
- `MakeFrame` looks up the current set in place of a test of the moment.
- Rejected: the lighting in the map data, because each change would rebuild the 80 MB town file and could not be reloaded live.
- The picture: HDR exists ([Architecture](ARCHITECTURE.md), Passes over the picture). The picture and its depth have 4 samples a pixel and the town's cut-out materials use alpha-to-coverage (Samples), and so do the hair and the clothes cut out by their alpha, while the lashes and the brows blend. The multisampled picture is resolved before the copy for the water's reflection and before post-processing (depth takes the nearest sample). SMAA 1x runs over the graded picture before the overlay (The last pass).
- Screen-space reflections on wet ground (built): a pass after the opaque one reuses the water's walk and takes the place and the normal from the depth; the houses, the torch and the church's windows are mirrored in puddles and paving on the storm night (ARCHITECTURE, Wet ground).
- Not built, of the full version: stylised PBR highlights (on wet stone, glass and metal only: GGX with a roughness for each material, quantised to a hard edge), a filmic tone curve (of the AgX kind) and auto exposure (entering the church or the darkroom).
- Rejected: the whole scene in PBR, because the picture would turn realistic and part from the target picture and from the toon-shaded characters.
- Stepping into a photo keeps the composite of the ripple (two full renders of the scene and a mask), each side with its own lighting and prop batch.
- Live photos: an offscreen target of 512², with its own copy for reflections, drawn by the passes of the frame with the lighting of the photo's moment and the current prop state, then a shader that grades it as an instant photo (`render/ModelsPhoto.cpp`, `render/PhotoTargets.h`, `shaders/photo.hlsl`; the look in `[photo]`). The people of the moment are in it, Nagi and Sora are not. Rejected: pictures made beforehand, which a change of the island, of the light or of the aerial made wrong.
- On the return to the night the photos whose state changed are marked dirty, and one is drawn again each frame (about 1 ms at 512² and four samples). Drawn while she is still in the photo it could catch a thing half way to its new place, so the queue moves in the night only. The album, the photos in the hand and the viewfinder's overlay use these textures. Rejected: drawing all of them when the album opens, because it would stall about 30 ms. The queue: `scene/PhotoQueue.h`.
- Characters: skinning is on the GPU already ([Architecture](ARCHITECTURE.md), Skinned characters). `tools/skin/cook.py` reads everything of a VRoid export (VRM 1.0): MToon's parameters and textures, normal maps (with tangents computed), expressions (morph targets), spring bones and colliders, the gaze; the tights' mask is an image beside it.
- In the game a character shader follows the MToon formula of VRM 1.0, lit by the four lightings and the torch. Expressions add morphs in the GPU's skinning; spring bones are simulated each frame on the CPU and uploaded with the animation's bones; props are drawn by a bone's matrix (6.7).

The logic and the data:

- `Day` holds all progress in one struct: the flags (each thread, each favour), the known facts, whom she talked with in which moment, the photos entered, the things moved (the cart, where the bunting line is tied). The props shown, the conditions of talk, the list, help (10.9) and the ending ask only `Day`.
- The rules of the day (3.14) keep `Ledger`'s engine: a rule is a row of a thing, the place facts it needs, the place facts it excludes, and a result; the first matching row applies, and no history is stored.
- The table's content: things (a light thing, the bunting line, the awning, the aerial, the timber prop, the block, a crate of apples, a candle, a lamp under glass, paper, a person), place facts (open sky, under the eaves, below the tide line, bearing a load, the aerial's line, tied down), results (blown away, smashes something, flooded, broken, standing, out, lit, soaked, whole, received, noise).
- The table is `tools/map/island/rules.py`, baked into the town file, so C++ and Python read one copy. `tests/test_ledger.cpp` holds the table.
- Talk data (3.11): `data/talk.tsv`, one row for each line (its columns and conditions: `scene/Talk.h`), the people who speak in `data/people.tsv`, read by the game at run time and again with F5. Checks: every name in a condition exists, and every character is baked into the glyph atlas. The subtitle and its portrait card: `render/Subtitle.h`; who has a portrait, by face: `data/portraits.tsv`.
- Rejected: talk in the map data, because one changed line would rebuild the 80 MB town file.
- Saving (4): `Day` written as text of `key = value` with a version number, read back with the existing INI reader (`core/Config`), kept under `%LOCALAPPDATA%`. The chapter menu is a few preset `Day`s in the data.
- Rejected: a binary save, because it cannot be opened and read, a new version could not read an old one, and a save is small anyway.
- The event sequence (5) is one table of beats in data (`data/beats.tsv`, `scene/Beats.h`). A beat is what it waits for (a time, a place reached, a key) and what it does (a time card, a fade, `FramedShot`, a swap of props, a sound, a line, the player locked or freed).
- The opening, the finale, the ending and the first return to the night (10.6) share the table of beats.
- Rejected: a C++ state machine for each scene, because a changed beat would need a rebuild.

The checks and the tests:

- The map's checks and the route solver: 7.10.
- Rejected: the route solver dropped for a plain check of connection, because the game would lose the test that proves it can be finished.

The order and the structure:

- The old was deleted first, one commit at a time with the tests green after each, then the four states, the photos, `Day` and the rest were built.
- Rejected: deleting while building, because two systems would be kept up at once, the tests would double, and remnants would be left behind.
- One class for each system: `Day`, talk, the table of beats, sound and the photo renderer are each a class with its own tests. `TownSession` only wires them together.
- Rejected: splitting `TownSession` before the work starts, because it costs 1 day more.

The known items to delete are gone; the last was the look test of generated townspeople, whose place the VRoid crowd has taken.

Kept from the old Q2: the stall stair, the mason, the block and the crate of apples.

### 12.2 Schedule

The old deleted first (12.1); art first (8.7); then one playable vertical slice before the rest; at any time there is a version that can be handed in.
The days are the core's (8.7).

| Dates (plan of 2026-12-17) | Phase | Content | Days |
|---|---|---|---|
| 12/17 to 12/18 | Docs | `docs/DESIGN.md` rewritten in English, reviewed; the repository's docs replaced | 2 |
| 12/19 to 12/28 | Delete the old, one world | the known items of 12.1 removed; the base and four small batches; `LightingSet` with four sets; 4×MSAA; `checks.py`; tests moved to prop states; `perf.ps1` by state | 9.25 |
| 12/28 to 1/11 | Art, the glowing sea | 6.12 buildings, grading, sky, the clear night, half the plants, height fog and sea, the new parts of rules 2 to 6; the glowing sea (the art's half day for the characters goes with the characters) | 13.75 |
| 1/11 | Checkpoint 1 | the target picture in the game (6.10): the quay on the clear night with the glowing sea; the looks of noon, evening and night | |
| 1/11 to 1/26 | Vertical slice | photos (the viewfinder's overlay, entering, the return to the night, the album, their pictures), the texture path, `Day` and the table of rules, talk (subtitles, instant-photo portraits, showing from the album page), the notebook and the map, the lead on the first return to the night, help when stuck, the aerial's props | 15.25 |
| 1/26 | Checkpoint 2 | the teaching photo, the aerial, the return to the night with names gone: playable from start to end; an uncoached play by someone found for it (10.6) | |
| 1/26 to 2/17 | People and the sea watch | character shading (MToon read whole, tights, props on bones, spring bones, expressions, the gaze), 4 VRoid characters, the VRoid crowd, portraits, the characters' art (6.7), the props of the sea watch and the awning, the sound system and Suzu's song | 22.25 |
| 2/17 | Checkpoint 3 | the sea watch playable; the characters look under the three lights as they do in VRoid | |
| 2/17 to 2/27 | The end and the beginning | the photo studio (refitted), the finale and the ending, the opening (the table of beats, four disasters), menu, saving, chapters | 10.5 |
| 2/27 | Checkpoint 4 | playable from the title to the ending | |
| 2/28 to 3/2 | Polish, hand in | | 2.5 |

The work runs ahead of the table: on 2026-12-25 the game is played from the title to the ending (checkpoint 4), with the three threads and all the figures. What the core still lacks is listed in 8.7.
On the estimate of 2026-12-17 the plan reached 2 March, about 11.5 days after 18 February.
No content is cut.
A reckoning each Sunday compares what is done with the table, and when behind, items move in the order of 8.7.
After 18 February the work follows the order of the full version in 8.7.

## 14. Open

Decided points live in their sections; this list holds only what is still to decide or to build.

The game:

- Nagi's new look (6.7): face, hair, clothes and colours of the university student, from VRoid's templates, chosen on a picture first. With it the portraits, `data/character/nagi.toml` and the fit of the camera's strap are made again, and the motion is judged on the new body.
- Suzu's singing voice: singing synthesis for now (10.8). Whether a schoolmate can sing it is the author's to ask; decided by mid-January at the latest.
- The looks of Teru, Suzu, Kochi, Gou, Katsu and the twelve of the crowd (6.7): the author has not judged them yet. Open with them: Teru's cap and keys, Gou's towel, Kochi's moustache and a low bun or a kerchief for the old woman, which no template has.
- Yuu's grave (about a quarter day): a headstone in the cemetery, visited at noon or at night, where Nagi says one line. Not decided.
- The words: the placeholders in `data/*.tsv` are marked there, and the names on the list wait for the author (4).
- The project's name: DualLayer (two layers) now has three moments; whether the name still fits is not decided.
- The passage into a photo: a print that comes nearer since 2026-12-27 (3.1); the author has not judged it yet.

The map, the ground and the buildings:

- The relief through the rest of the town, drawn with the net: each remaining district's ridges, gullies and ways drawn again together, the way a hill town grows on its ground (the town in a gully, the lanes along lines of equal height, the stairs down the fall line, the ridges between the districts). A paper sheet for each district before code.
- The cliffs: the outline of a face on a smooth line instead of the cells; on a picture.
- The kerb of the hill paths reads less clean than the old walls did. The two roads have worn flags (7.13); a worn tread and ruts on the other paths are not built.
- The ground's mesh: the edges of the stairs `cliffpath_n` and `stallstair` still fall by up to 1.6 m where a lane or a house is close; scree at the feet of cliffs.
- Tall things on the square and the summit (the bell tower, the lighthouse) cannot be framed whole from a body's view near them, since the camera's tilt is limited; they are judged from far.
- The plain houses in the narrow lanes (fill3, the hall lane's, muleroad2, northlow5) have no view from a way that frames them whole, and their roofs are judged from above on the north lanes. From the street their pitched roofs shrink to an eave line; a deeper eave would be the art's answer, a lower house the plan's.
- The key buildings stand out by their door lanterns only (7.13); their trim and silhouette by hand are not done.
- Lamps in the belfry and the bell cellar are not done. The cottage's windows are cut through and seen through from the room, but stay shut; those of the hall are recesses with no hole through the wall.

## Appendix: retired numbers

A number is kept when its title still describes the new content.
A title that names the old design (the lantern, twelve years, preparing the future, the harbour slice, Q1 to Q4, the lantern compass) is retired, and its heading is gone.
The retired numbers are 3.2, 3.8, 3.9, 3.10, 6.8, 8.1 to 8.5, 10.3 and 13; none is used again.
No code quotes them; older entries of the changelog do, and this table reads those entries.

| Number | Was | Replaced by |
|---|---|---|
| 3.10 | preparing the future | 3.6 objects (place facts); 8.6 small favours |
| 8.1 | the harbour slice | 8.8 the aerial (the teaching thread); the chapter menu of 4 |
| 8.2 | Q1, why the Alba sank | 8.8 the aerial (the boats) |
| 8.3 | Q2, why nobody could get up | 8.10 the stair |
| 8.5 | Q4, why the lighthouse was dark | 8.11 the family |

New numbers: 1.2 to 1.6, 3.12 to 3.15, 6.13, 7.14, 8.8 to 8.11, 10.9, 12.1, 12.2.
Numbers kept whose content changed much: 3.1, 5.2, 6.11, 7.3, 7.12, 9, 10.6 and chapter 8.
An entry of the changelog from before 2026-12-17 that quotes one of them means the old content.
