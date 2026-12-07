# Slice: a hand-made corner of the harbour

Decided 2026-12-07 (DESIGN 6.9). It changes how the town is made (DESIGN 6.9 to 6.12, 7.1); once the slice is judged, what is kept moves into DESIGN and ARCHITECTURE and this file is removed.

## Why

Six passes on the house generator (kit, prototype, grammar, ink, colour, arches) did not make the houses beautiful. What makes a harbour town beautiful (painted frames, every house a little different, flowers, awnings, soft wear) is what rules describe worst, and the renderer has no texture, no UV and no baked occlusion to carry it. The generator is good at what it was built for: the plan, the heights, the ways, the reach rules and the tests that prove the play. It stays for that, and for the far town.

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

- Photographs of Portofino are studied in the browser and listed below by link (none is copied into the repository); what each teaches is written beside it. The prototype and its stylisation are DESIGN 6.9 and 6.12; Procida was studied first and dropped.
- The kit's rules: a grid of 0.25 m, storeys of the plan's height (eave / storeys, about 3.0 m), walls 0.4 m, bevels of 3 to 8 cm with weighted normals, the pivot at the foot of the front face, metres, Blender's Z up (the cooker turns it to the game's Y up).
- First modules: a wall bay of one window (2.0 to 2.4 m) with its painted frame and band; a window with louvred shutters (B: shutters gone or hanging); the ground-floor round arch with its doors and an awning; a corner band; a low-pitched roof with its eave and cornice; a chimney; a balcony; window boxes.
- One trim sheet for the slice: the washes, painted frames and bands, stone, slate and terracotta, wood, iron, awning stripes.

References (Wikimedia Commons, studied 2026-12-07; links only):

| Photograph | What it teaches |
|---|---|
| [Portofino harbour 2016](https://commons.wikimedia.org/wiki/File:Portofino_-_2016-06-02_-_Harbor.jpg) | The row from the water: houses of four to six storeys, about six metres wide, each a colour; windows on a strict grid with green shutters; the ground floor a run of shops under awnings |
| [Pastel colours in Portofino](https://commons.wikimedia.org/wiki/File:PASTEL_COLORS_IN_PORTOFINO.%D7%A6%D7%91%D7%A2%D7%99_%D7%A4%D7%A1%D7%98%D7%9C_%D7%91%D7%A4%D7%95%D7%A8%D7%98%D7%95%D7%A4%D7%99%D7%A0%D7%95.jpg) | Close: painted frames round every window, painted corner bands and string courses in a second colour, round arches at the quay, striped awnings, the slipway of grey stone into the water |
| [Portofino 02](https://commons.wikimedia.org/wiki/File:Portofino_02.jpg) | The whole: the row round the water under a hill of olives, umbrella pines and cypresses; a bell tower over the roofs; villas on the slope |
| [Portofino harbor](https://commons.wikimedia.org/wiki/File:Portofino_harbor.jpg) | From above: low-pitched roofs of slate and tile with deep eaves, a few roof terraces; the piazzetta opens where the row turns |

Rules taken from them for the kit (the stylisation of DESIGN 6.9 applied):

- **Width and height:** fronts of 5 to 7 m, four to five storeys of about 3 m, each house a different height (steps of half a storey or more); exaggerated a little toward tall and narrow.
- **The grid of a front:** two or three bays of windows, about 0.9 x 1.5 m, on a strict grid; each with green louvred shutters and a painted frame (white or a second colour) with a cornice over it; a painted band at each floor and on each corner.
- **The ground floor:** round arches of 2.4 to 3.0 m (shop fronts, boat stores) with dark doors, under striped awnings; the base of the wall a darker band.
- **The roof:** low pitch (about 20 degrees), slate or terracotta, an eave of 0.5 m over a painted cornice; ridges not quite straight.
- **Wear:** soft, painted in the trim sheet and the baked occlusion: a damp foot, a stain under each sill; never the worn plaster and bare stone of Procida.
- **What lives on it:** geraniums in boxes, bougainvillea on a corner, laundry on one or two houses, awnings, lamps on brackets.

### 1. Look test in Blender (no engine code)

- `dlmap export-area NAME x0 y0 x1 y1` (built 2026-12-07, `town/area.py`, `tests/test_area.py`): writes the blockout of an area as `.glb`: the triangles of the town as built (by kind and moment), the ways as ribbons, and the camera at the eye of the first frame. The slice was `harbour_west -24 -31 -2 -6` (to the quay's face and the water before it); the harbour is now `harbour -24 -34 52 -6`, the whole quay row. It is a locked reference layer in Blender, so the modules fit the plan.
- The three pieces are modelled on it and the first frame is rendered in Eevee with the sun of A.
- `art/harbour/look.py` (run by `blender -b --python art/harbour/look.py -- BLOCKOUT OUT.png [A|B [OUT.blend]]`, one moment at a time; it was `art/harbour_west/`) builds the house of the west end in the blockout and renders the first frame and a near view; it is the source of the house, the `.blend` is made from it. First pass 2026-12-07: one house (ochre, two bays, four floors over an arch, green shutters, painted frames and bands, a low tiled roof, an awning, geraniums). Second pass: the parts moved to `kit.py` (lime wash mottled and streaked in the colour only, half-round tiles, a stepped cornice, quoins, louvred shutters set a little off the wall, panelled doors, a downpipe, bougainvillea, laundry), and every material ends in `gamelight.py`, which does in Eevee what the town's pixel shader does in A (the three tones of the sun, the cool shade, the rim, the fog and the mist, the grade, the shoulder) with Freestyle for the ink; so a colour is judged as the game will show it. Colours are mixed paler than they show: the grade of A pushes saturation. Third pass: one `House` record for each building of the row; the warehouse became a boat store (a red wash, a wide arch of plank doors, a small door with pots, one balcony across its first floor, a storey lower than the west house), the west house went pale yellow. Under the low warm sun every warm wash leans orange, so neighbours are told apart by value as much as by hue. Heights: the plan's eaves as built, which `lots.clear_roofs` already raises over the walkable slope behind (west 14.47 m, store 11.70 m over the quay); a house's storey is what that eave leaves over its ground floor, so a modelled roof is never lower than the plan's and never in reach from the slope. The town is not raised as a whole: its heights carry play (roof terraces level with lanes, the reach rule, the towers seen over the roofs). Two houses meet as one mass: the lower one's bands, cornice and roof run to the other's wall, quoins only where a corner is free, a downpipe on the joint. Fourth pass: the house on the arch over `passage_w`, at the plan's numbers (`lots.arches`: the gap, a depth of 2 m, the springing 3.4 m over the lane, the top out of reach of the corner house's terrace), a pale sage wash, a painted ring, a parapet with pots, a lantern in the vault; and the stair of the passage in grey stone, its treads on the plan's slope (the collision stays the plan's ramp). The arch is of A only: it leans on the corner house, which falls in B. Fifth pass: the props of the quay. The bollards and the two lamps where the plan puts them (cast iron, a mooring line from the middle bollard to the water, a coil of rope), and within 1.5 m of the fronts, out of the way along the quay, a bench, fish crates and a heap of net with its floats; the blockout's bollards and lamps are taken out under them. Sixth pass (the roll-out along the quay): the plan's numbers the script copies moved to `art/harbour/plan.py`, which `test_art` checks against the plan; the two houses of the row with no play on them got tags (`quay_pier`, `quay_east`) and a `House` each, a pale blue cafe by the pier (an awning, a balcony across its top floor) and a pink boat store by the slipway; the houses on the arches over `seastair` (both moments) and `eaststair` (A only: it leans on the east shed, which falls in B) are the passage arch made general (a parapet and quoins on each side whose neighbour is lower than the top); every bollard and lamp of the quay is the art's. Seventh pass (the second street, `art/harbour/second.py`): the buildings whose roofs are walked, in both moments. The corner house (a warm sand wash, a fanlight door at the back of the plan's arch) and the sea-roof house (pale sea green, doors onto a balcony, bougainvillea) carry the plan's terrace to the centimetre: cotto tiles at its height, the parapet on the line of the walls (0.7 m, now `spec.PROCIDA` walk_parapet), a round coping, none on the lane side. The three boat sheds (ochre, grey green, rose) have a wide arch of plank doors with a stone ring and a stone band along the roof's edge, flush with it: the roof is walked from shed to shed. In B the corner house, the second and the third shed are their ruins (`ruins.py`), drawn over the plan's solids, whose numbers moved to `spec.RUINS` so the art copies them: slopes of rubble on the plan's slope with stones and beams a few centimetres over it, broken wall heads never over the solid by more than 0.3 m (a walked one, the corner's back wall, stays level), joist stubs, a slab hanging from the second shed's broken roof, the storm's line round the corner house's room, a shutter, a piece of parapet and a door leaf thrown down. The plan's solids of both forms are colliders (`world.objects`), so `route` is unchanged.
- **Gate:** the author likes the render. Otherwise the kit or the reference changes, not the code.

### 2. Pipeline

Built 2026-12-07: the meshes with their own normals and baked occlusion; the trim sheet (colour by UV) is not built yet.

Blender conventions:

| What | Rule |
|---|---|
| Moments | each object carries `moment` = `A`, `B` or `AB` (the exporter puts it in a collection of that name and in the node's glTF extras) |
| Collision | none in the art: the plan's own solids of what a piece replaces stay as colliders (below) |
| Drawn | every mesh that renders, its modifiers applied and its transform baked into the vertices at export; the boolean cutters are left out |
| Sides | one side (Blender's backface culling on, the kit's default) for a closed mesh, both (culling off: glTF doubleSided) for a sheet: cloth, an awning, the underside of an eave |
| Colour | each material carries `albedo` (sRGB) in its extras; its role (plaster, roof, stone, shutter, wood, iron, cloth, foliage, glass, lit) comes from the start of its name in the kit. Planned: the trim sheet by UV |
| Occlusion | the materials of `kit.MAPPED` (walls, the undersides of the eaves, steps, doors) take the occlusion map; the many small boxes (tiles, frames, sills, louvres, leaves, iron) are finer than its pixels and would fill it with the margins of their islands |

Tools:

- `tools/art/export.py`, run as `blender -b --python tools/art/export.py -- art/harbour/look.py art/harbour_baked build/art/harbour_blockout.glb [--only office,quay] [--preview]` (the blockout from `dlmap export-area`; about 40 s for all five pieces, 15 s for the office alone, about 7 s for a preview without occlusion; run through `tools/blender.ps1`): runs the look script's `build_art()` into an empty scene, every piece (each occludes the others), checks the conventions, and for each piece asked for unwraps its mapped meshes into one UV space (smart projection, every island brought to one scale, packed with 2-pixel gaps), bakes the ambient occlusion of the scene with Cycles on the GPU (each moment's meshes of the piece joined into one copy for the bake: Cycles bakes the selected objects one by one, each over the whole map) (1.5 m, 128 rays, the blockout's ground and solids occluding too) into the piece's own map (`art/harbour_baked/PIECE_ao.png`, a power of two a side from its surface at about 3 cm a pixel), one pass for each moment with only what stands in it visible (a ruin of B and the house of A it replaces fill the same space and would black each other out; what is in both moments sees only what is in both, so its one map is right in either), without Blender's margin, which would spill one pass over another's islands (one grey channel written by `tools/map/town/png.py`, the cooker's own writer, linear, islands grown 16 pixels afterwards in NumPy so the small mips do not mix in the empty space; the game keeps it as an R8 texture, 21 MB with its mips), and writes the piece's `.glb` with Blender's own glTF exporter. The look script is the source; no `.blend` is kept.
- `tools/map/town/art.py` (NumPy and the JSON of glTF, no Blender): reads the pieces of an area (`art.baked`: each `.glb` and its map; refusing a moved node, a mesh without moments or normals, a material without colour or role, coordinates outside the map) into indexed meshes, turns the axes (the file's (x, y, z) is the island's (x, -z, y)) and `town.art_of` writes them into the town file's art section, wound for the game (the swap of y and z into the game's axes is a mirror, so each triangle's order is turned), and packs the pieces' maps into the town's one map (`art.atlas`: squares of powers of two in a quadtree, each mesh's coordinates moved into its square; `data/town_ao.png`), so a change to one building rebakes only its square.
- `spec.ART`: which planned pieces an art file replaces (houses by tag, the arch and stair of `passage_w`, the bollards and lamps by x) and the folder of its pieces (`baked`). The plan keeps them (footprint, ground cut, sight lines, the reach rule, the map); the generator draws their solids as `Kind::Collider` (`Mesh.collider()`), so the walk and the route meet exactly the shapes they met before.

Collision deviates from the first plan, which had hand-made `COL_*` boxes: the plan's solids are already proven by `route`, cost no modelling, and cannot drift from the plan; the price is that the art must stay within them, which the look script does by building on the plan's numbers. `COL_*` stays the way for a piece whose shape leaves the plan's.

One shape, two users: a building made by hand from here on has its solids written once, in `tools/map/island/solids/` (the office first: `solids/office.py`). A module there turns spec's numbers into blocks (`Block`: role, what, extent) and imports nothing but spec, so both the generator (`q1.office` emits them as the colliders) and the look script in Blender (`art/harbour/office.py` draws its stones and timbers on them) read the same shape; there is no copy in `plan.py` and nothing for `test_art` to compare. The rest of `plan.py` (the houses of the row, the arches, the heap) is computed by the generator rather than written in spec and stays a checked copy until those buildings move here. Moving the office changed neither the town file (byte for byte) nor the office's art (triangle for triangle).

The parts library: what recurs on the fronts of the hand-made buildings is a part, written once for each reader from one dict of numbers in the building's spec (`spec.OFFICE` landing, stair, rail, gate, hood). `island/solids/parts.py` turns a part into blocks on a face (a wall's outer plane, one of the four sides of the compass: a turned wall needs a block with a yaw, not built until a building needs it), only those that are walked on or stop the body; `art/harbour/parts.py` draws the same part on the same blocks. B is a part's `age`, not a drawing: "fallen" leaves no solid and draws the scar, the stubs from `keep_from` and the debris (placed by the building where it has placed them, the office's five slabs, else scattered from the building's random generator), and `missing` is a share of small pieces gone. Numbers that a solid has live in spec; numbers of what is only drawn (the steps of a corbel, the radius of a bar) are the art part's. The office's landing, corbels, stair, rail, gate and hood are the first users: the town file came out the same byte for byte and the office's art the same triangle for triangle (the railings are drawn in the order they were, since the export splits each cap of a tube into triangles by the order of the mesh). The next parts, as the next building needs them: the arch, the door with its surround, the bands, quoins and cornice, the balcony.

Occlusion deviates from the first plan too, which baked it into vertex colours: tried on the slice, a wall of a few large triangles took the dark of its window corners over its whole face, and splitting every edge to 0.5 m gave 308,000 triangles (from 40,000) and still blotched. A map over a second UV set is the way engines bake light for static meshes, and it is the texture path the trim sheet needs anyway.

The `.glb` and the map are committed (about 4.5 MB each) and hashed into the town's source (`dlmap.py source_hash`); the town file is built from them without Blender, locally and in CI. The town has one occlusion map, the pieces' maps packed into it (`art.atlas`), and a budget for it in `spec.ART_MAP`, read by the export and the cooker: a piece is baked at about 3 cm a pixel (`texel`; `texel_of` gives a piece its own, for a house of the middle town that needs less), and the town's map is never more than 8192 a side (85 MB with its mips as R8); past it the build stops, since the next power of two is four times the memory. Every build prints the map's side, how full it is and its megabytes; the harbour fills 81% of 4096. At 3 cm about twelve more pieces the size of the row fit under the budget; past that, a coarser texel for the middle town or a compressed map (BC4, half a byte a texel).

### 3. Engine

- Town file version 13 (`Town.h`, `dlt.py` reader and writer kept in step):
  - `Kind::Collider` (4, version 12): solid in `BuildMesh`, left out of `BakeLayer`;
  - the art meshes (version 13): each a moment, its flags (both sides; takes the map), a material, and indexed vertices of position, normal and place in the map. `BakeLayer` adds them to the static batch of their moments, so they are in every pass (the shadow, the light, the lines, the lantern's circle) with no draw call of their own; their colour and painting are those of a polygon of their material.
- `BatchVertex` grows by the place in the map (64 bytes); every other vertex has -1 there, read by the shader as no occlusion.
- The map: read through WIC (`render/Image.cpp`, part of Windows, no third party) into RGBA, its red channel uploaded as `R8_UNORM` (one byte a texel, a quarter of RGBA; not `_SRGB`: it holds values, not colours) with a full chain of mipmaps made by `GenerateMips`, sampled anisotropic (t5, s2). Without it (missing, or no mapped mesh) a white 1x1 map stands in.
- Shading (`models.hlsl`): occlusion is how much sky a point sees, so it scales the sky light and the lamps; the sun, which a reveal does not hide, takes 35% of it (`ART_OCCLUSION_SUN`), so a painted corner reads a little dark in the sun as a painter would draw it.
- Their own normals are kept (no recomputed flat normals), so bevels read as soft; a closed mesh is one-sided (the back is culled), a sheet adds its back with turned normals.
- Planned with the trim sheet: the colour texture (`_SRGB`) on a first UV set, the painted blotches turned off where it lies.

### 4. Tests

- Python (`tools/map/tests/test_art.py`): the committed `.glb` cooks to known moments and roles, within the slice's box; normals are unit and, with the cooker's winding in the game's axes, face the side Direct3D draws over 99% of the area; the walls take the map and the leaves do not; an unknown role is refused; the collider mode keeps solids as kind 4 and drops drawn-only triangles.
- C++ (`test_town`): a collider is in the collision mesh and not in the drawn batch; an art mesh is drawn in its moments only, never solid, with its normals and map coordinates, a sheet from both sides; the real town's art faces its normals (103 of 100,498 slivers lean in A, at most 1% allowed). `test_batch`: the vertex is 64 bytes.
- Unchanged results: `route` (40062 and 47154 cells, places and finds at every stage), `walk`, `town`, `slice`, `firstminute`.

### 5. Judgement

- Screenshots of A and B from the first frame, before and after; GPU time on the laptop (now about 2.7 ms for the scene); triangle count of the slice.
- The author's verdict decides the roll-out: hand-made hero places, the kit placed on the generator's lots for the middle town, the generator's houses for the far town. That roll-out is planned after the slice, not here.

## Division of work (decided)

- **The author:** the verdict at each gate, and the direction (what is liked, what is not).
- **Code and modelling (with assistance):** the references, the kit and the modelling in Blender (scripted with `bpy`, each piece designed and placed by hand, rendered and looked at before it is kept), the trim sheet, `export-area`, the export script, the cooker, version 12, textures, the art batch, the checks and tests.
- **Props** may come from CC0 sets (Quaternius, Kenney, Poly Haven) where their style fits, listed in `third_party/` with their licences.

## What this shows in an interview

An offline asset pipeline (DCC export, cooking into a versioned binary with a strict parser and a mirrored reader), collision proxies apart from render meshes, texture loading with sRGB and mipmaps, and tests that keep the play proven while the art changes.
