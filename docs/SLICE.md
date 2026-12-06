# Slice: a hand-made corner of the harbour

Decided 2026-12-07 (DESIGN 6.9). It changes how the town is made (DESIGN 6.9 to 6.12, 7.1); once the slice is judged, what is kept moves into DESIGN and ARCHITECTURE and this file is removed.

## Why

Six passes on the house generator (kit, prototype, grammar, ink, colour, arches) did not make the houses beautiful. What Procida looks like (walls rounded by hand, uneven lime wash, every window a little different, laundry, pots, bougainvillea, stains) is what rules describe worst, and the renderer has no texture, no UV and no baked occlusion to carry it. The generator is good at what it was built for: the plan, the heights, the ways, the reach rules and the tests that prove the play. It stays for that, and for the far town.

The new split: **the generator is the blockout and the collision; the near town is modelled by hand in Blender and cooked into the town file.**

## The question the slice answers

Does a corner modelled in Blender, cooked into the game and lit by its shaders, look like the town the author wants, while the route, walk and town tests hold the play unchanged? If not, the pipeline is not built further.

## Scope

The west end of the quay row, as the first frame sees it from the pier end:

- the house at x -20.5 .. -15.0 and the warehouse at -14.6 .. -9.6 (`lots.QUAY_ROW`), the shared wall between them;
- the arch over `passage_w` and the stair of the passage under it, up to the lower lane;
- the quay edge in front of them and its props (bollards, a lamp, pots, a line of laundry).

Left out on purpose: the corner house (its ruin is the way of B), the office (the act of question 1). Both have play bound to their shape; they follow once the pipeline is proven.

## Phases

### 0. Reference and kit (no code)

- Photographs of Marina Corricella are studied in the browser and listed below by link (none is copied into the repository); what each teaches is written beside it.
- The kit's rules: a grid of 0.25 m, storeys of the plan's height (eave / storeys, about 3.0 m), walls 0.4 m, bevels of 3 to 8 cm with weighted normals, the pivot at the foot of the front face, metres, Blender's Z up (the cooker turns it to the game's Y up).
- First modules: wall panels of 1 m and 0.5 m with the base band; a rounded corner; a window (reveal, white surround, sill, shutters; B variant without them); the tall ground-floor arch with its doors; a loggia arch; parapet and coping (straight, corner); terrace slab; the lane arch; an outside stair flight and landing; a balcony; a chimney.
- One trim sheet for the slice: lime wash in bands of colour, white surround, stone tread, wood, iron.

References (Wikimedia Commons, studied 2026-12-07; links only):

| Photograph | What it teaches |
|---|---|
| [Houses in Corricella](https://commons.wikimedia.org/wiki/File:Houses_in_Corricella.jpg) | The row from above: flat roofs at every height, each with a parapet, rails, pots and an awning; outside stairs run diagonally up the faces behind a sloped solid parapet; an arcade of low round arches at the quay; the quay is grey stone with a dark wet foot |
| [Marina di Corricella 66](https://commons.wikimedia.org/wiki/File:Marina_di_Corricella_-_66.jpg) | Colour is saturated, not pale: rose pink, mustard yellow, burgundy red, white, cream, one strong colour to a house; green or brown shutters; the town climbs as a single mass to the walls at the top |
| [Marina di Corricella 72](https://commons.wikimedia.org/wiki/File:Marina_di_Corricella_-_72.jpg) | A lane under a house: a low elliptical arch, a blue door at its back, stone steps climbing beside it between walls; grey retaining walls streaked by rain; a pergola of cane mats on timber over a door |
| [Marina di Corricella 55](https://commons.wikimedia.org/wiki/File:Marina_di_Corricella_-_55.jpg), [62](https://commons.wikimedia.org/wiki/File:Marina_di_Corricella_-_62.jpg) | The pink house: thin white bands on its corners and along its roof line, white surrounds to the windows, round-headed windows on the ground floor, a raised block on the roof; heaps of red and orange nets, carts, crates on the quay |
| [Corricella 2016 (6)](https://commons.wikimedia.org/wiki/File:Corricella_2016,_Procida_(6).jpg) | The whole marina: houses only a few metres wide, the row unbroken along the quay, heights stepping every house |
| [Strasse zur Marina 01](https://commons.wikimedia.org/wiki/File:Stra%C3%9Fe_zur_Marina_di_Corricella_-_01.jpg) | Roofs from above: shallow vaults whose backs show as rounded humps, flat terraces with low parapets, walls of bare tuff where the plaster is gone |
| [Marina di Corricella 34](https://commons.wikimedia.org/wiki/File:Marina_di_Corricella_-_34.jpg) | A thin edge of terracotta tiles along each roof line; laundry on lines and rails; deep balconies on brackets; awnings of timber and cane |

Rules taken from them for the kit:

- **Saturated washes, one per house** (rose, mustard, orange, burgundy, white, cream, pale blue), white trim on corners, roof lines and openings. The pale wash of the generator's last pass is undone in the art, not copied.
- **Narrow houses** (3.5 to 6 m of front), each a different height; the row reads as one wall broken by steps of height, never by gaps.
- **Openings:** rectangular windows of about 0.9 x 1.3 m with louvred shutters, white surrounds 0.12 m; round-headed windows and arches on the ground floor; low elliptical arches over lanes, not tall half circles.
- **Roof line:** a parapet 0.6 to 0.9 m with a thin terracotta edge; vault backs as humps; a raised block or a pergola on some roofs.
- **Wear:** rain streaks under every sill and coping, a dark damp foot, patches of bare tuff. Painted in the trim sheet and the baked occlusion, not modelled.
- **What lives on it:** laundry, pots, nets, crates, awnings of cane. Satellite dishes and air conditioners are left out (the island's time is not ours).

### 1. Look test in Blender (no engine code)

- `dlmap export-area NAME x0 y0 x1 y1` (built 2026-12-07, `town/area.py`, `tests/test_area.py`): writes the blockout of an area as `.glb`: the triangles of the town as built (by kind and moment), the ways as ribbons, and the camera at the eye of the first frame. The slice is `harbour_west -24 -26 -2 -6`. It is a locked reference layer in Blender, so the modules fit the plan.
- The three pieces are modelled on it and the first frame is rendered in Eevee with the sun of A.
- **Gate:** the author likes the render. Otherwise the kit or the reference changes, not the code.

### 2. Pipeline

Blender conventions:

| What | Rule |
|---|---|
| Moments | each object lies in a collection `A`, `B` or `AB` |
| Collision | objects named `COL_*`: boxes and simple prisms, never drawn (as Unreal's UCX) |
| Drawn | every other mesh, transforms applied, modifiers applied at export |
| Colour | the trim sheet by UV; baked ambient occlusion in the colour attribute (Cycles bake to vertex colour) |

Tools:

- `tools/art/export.py`, run as `blender -b art/harbour_west.blend --python tools/art/export.py`: checks the conventions and writes `art/harbour_west.glb` with Blender's own glTF exporter.
- `tools/map/island/art.py` (pure Python, NumPy and the JSON of glTF, no Blender): reads the `.glb`, turns axes and units, splits collision from drawn meshes, and hands both to `dlmap build`.
- `spec.ART`: which planned buildings an art piece replaces. The plan keeps them (footprint, ground cut, sight lines, the reach rule); the generator no longer draws them, and their solids come from the `COL_*` objects.
- `dlmap check` gains: every collider of an art piece lies inside the footprint it replaces (within 0.3 m), so the plan's facts stay true; no drawn art triangle floats (`afloat.py` already covers it).

The `.glb` and the cooked town file are committed; CI cooks from the `.glb` without Blender, as it builds the town today. The `.blend` is committed with Git LFS (to decide: LFS or kept outside the repository).

### 3. Engine

- Town file version 12 (`Town.h`, `dlt.py` reader and writer kept in step):
  - `Kind::Collider` (4): solid in `BuildMesh`, left out of `BakeLayer`;
  - a section of art meshes: indexed triangles with position, normal, UV, colour (the baked occlusion), a material and the moments.
- Textures: PNG loaded through WIC (part of Windows, no third party), uploaded as `R8G8B8A8_UNORM_SRGB` with generated mipmaps, an anisotropic sampler.
- A vertex for art meshes with UV (64 bytes); the art batch drawn with the same light, shadow, fog and line passes as the town. The texture replaces the flat colour, and the painted blotches are turned off for it (a flag in `params`).
- Their own normals are kept (no recomputed flat normals), so bevels read as soft.

### 4. Tests

- Python: a cube `.glb` fixture in `tools/map/tests/` (made once, committed): cooked counts, axes, unit normals, UV in range, colliders as kind 4.
- C++: `test_town` reads version 12; a collider is in the collision mesh and not in the drawn batch; the art section's indices are in range.
- Unchanged results expected: `route` (places and finds at every stage), `walk`, `town`, `slice`, `firstminute`.

### 5. Judgement

- Screenshots of A and B from the first frame, before and after; GPU time on the laptop (now about 2.7 ms for the scene); triangle count of the slice.
- The author's verdict decides the roll-out: hand-made hero places, the kit placed on the generator's lots for the middle town, the generator's houses for the far town. That roll-out is planned after the slice, not here.

## Division of work (decided)

- **The author:** the verdict at each gate, and the direction (what is liked, what is not).
- **Code and modelling (with assistance):** the references, the kit and the modelling in Blender (scripted with `bpy`, each piece designed and placed by hand, rendered and looked at before it is kept), the trim sheet, `export-area`, the export script, the cooker, version 12, textures, the art batch, the checks and tests.
- **Props** may come from CC0 sets (Quaternius, Kenney, Poly Haven) where their style fits, listed in `third_party/` with their licences.

## What this shows in an interview

An offline asset pipeline (DCC export, cooking into a versioned binary with a strict parser and a mirrored reader), collision proxies apart from render meshes, texture loading with sRGB and mipmaps, and tests that keep the play proven while the art changes.
